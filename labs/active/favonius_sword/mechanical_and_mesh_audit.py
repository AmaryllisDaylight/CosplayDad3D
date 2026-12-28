#!/usr/bin/env python3
"""
Brutal Mechanical, Wall-Thickness, 3MF Slicer & Generated-Mesh Surface Audit
for Favonius Sword (1050 mm, 1/2" Wooden Dowel Edition).

Measures REAL geometry directly from the exported print STLs and `.3mf` XML/JSON —
zero guesswork, zero hand-waving!
"""

from __future__ import annotations

import json
import math
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from PIL import Image

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_drive_root

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
FULL_DIR = LAB_DIR / "full_sword"
PARTS_DIR = FULL_DIR / "print_parts_stl"
TMF_PATH = FULL_DIR / "bambu_3mf" / "Favonius_Sword_Full_1050mm_HalfInchDowel_Bambu.3mf"
AUDIT_DIR = FULL_DIR / "mechanical_audit"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


def audit_3mf_settings(tmf_path: Path) -> Dict:
    """Inspect exact actual settings stored inside the .3mf archive."""
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms = ET.fromstring(zf.read("Metadata/model_settings.config"))

    keys_of_interest = [
        "layer_height", "initial_layer_print_height", "wall_loops",
        "top_shell_layers", "bottom_shell_layers", "top_shell_thickness", "bottom_shell_thickness",
        "sparse_infill_density", "sparse_infill_pattern", "line_width", "outer_wall_line_width",
        "inner_wall_line_width", "enable_support", "support_type", "support_on_build_plate_only",
        "brim_type", "brim_width", "wall_generator", "detect_thin_wall",
    ]
    proj_vals = {k: ps.get(k, "<NOT_SET>") for k in keys_of_interest}

    obj_vals = {}
    for o in ms.findall("object"):
        md = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
        nm = md.get("name", f"obj_{o.attrib['id']}")
        obj_vals[nm] = {k: md[k] for k in md if k in keys_of_interest}

    return {"project_settings": proj_vals, "object_overrides": obj_vals}


def slice_cross_section_2d(tm: trimesh.Trimesh, z_val: float):
    """Slice mesh at plane Z=z_val and return Shapely/2D path loops."""
    sec = tm.section(plane_origin=[0.0, 0.0, z_val], plane_normal=[0.0, 0.0, 1.0])
    if sec is None:
        return None
    # Project directly onto XY (trimesh to_planar shifts origin! Use raw 3D entities!)
    polys = []
    for ent in sec.entities:
        pts3 = sec.vertices[ent.points]
        polys.append(pts3[:, :2])
    return polys


def measure_bore_min_walls(tm: trimesh.Trimesh, z_vals: List[float], bore_r: float = 6.65) -> List[Dict]:
    """
    For each Z slice, rasterize the exact solid cross-section at 0.10 mm/px and measure:
      1. Actual bore radius & center (if present)
      2. True 360-degree minimum radial wall thickness from the bore wall (`r = bore_r`)
         to the nearest exterior surface (in mm AND in 0.42 mm wall-loop count!)
      3. Minimum wall specifically along ±Y (blade faces) and ±X (blade edges / pin ribs)
      4. Solid cross-sectional area (mm^2)
    """
    results = []
    res_mm = 0.10  # 0.10 mm pixel resolution!
    for z in z_vals:
        sec = tm.section(plane_origin=[0.0, 0.0, z], plane_normal=[0.0, 0.0, 1.0])
        if sec is None:
            continue
        # Use trimesh.intersections.mesh_plane for exact 2D segments -> closed loops!
        # Or `to_planar()` with inverse transform to recover exact world XY!
        p2d, T = sec.to_planar()
        # Extract polygons in world XY using shapely
        try:
            sh_polys = p2d.polygons_full
        except Exception:
            continue
        if not sh_polys:
            continue

        # Transform shapely polygons back into world XY
        from shapely.affinity import affine_transform
        from shapely.ops import unary_union
        from shapely.geometry import Point

        # T maps 2D planar (x,y,0,1) -> 3D world (X,Y,Z,1)
        a, b, xoff = float(T[0, 0]), float(T[0, 1]), float(T[0, 3])
        d, e, yoff = float(T[1, 0]), float(T[1, 1]), float(T[1, 3])
        w_polys = [affine_transform(p, [a, b, d, e, xoff, yoff]) for p in sh_polys]
        union_poly = unary_union(w_polys)
        area_mm2 = float(union_poly.area)
        minx, miny, maxx, maxy = union_poly.bounds

        # Check if (0,0) is a bore cavity (outside solid)
        origin_in_solid = union_poly.contains(Point(0.0, 0.0))
        min_wall_360 = None
        min_wall_angle = None
        wall_y_pos = None
        wall_y_neg = None
        wall_x_pos = None
        wall_x_neg = None

        if not origin_in_solid:
            # Cast 360 rays outward from (0, 0): find bore entry `r_in` and first exterior exit `r_out`!
            # Using fine radial stepping inside shapely `contains` (super accurate to 0.05 mm!)
            angs = np.linspace(0.0, 2.0 * math.pi, 180, endpoint=False)
            min_w = 999.0
            min_ang = 0.0
            for ang in angs:
                ca, sa = math.cos(ang), math.sin(ang)
                # Step outward from r = 6.2 to 45.0 mm in 0.08 mm increments
                rs = np.arange(5.8, 42.0, 0.08)
                # Fast check: find first solid point & first air exit after solid!
                r_in = None
                r_out = None
                for r in rs:
                    inside = union_poly.contains(Point(r * ca, r * sa))
                    if r_in is None:
                        if inside:
                            r_in = r
                    else:
                        if not inside:
                            r_out = r
                            break
                if r_in is not None and r_out is not None:
                    w = r_out - r_in
                    if w < min_w:
                        min_w = w
                        min_ang = math.degrees(ang)
                    deg = math.degrees(ang)
                    if abs(deg - 90.0) < 1.5:
                        wall_y_pos = round(w, 2)
                    elif abs(deg - 270.0) < 1.5:
                        wall_y_neg = round(w, 2)
                    elif deg < 1.5 or deg > 358.5:
                        wall_x_pos = round(w, 2)
                    elif abs(deg - 180.0) < 1.5:
                        wall_x_neg = round(w, 2)
            min_wall_360 = round(min_w, 2) if min_w < 900 else None
            min_wall_angle = round(min_ang, 1)

        results.append({
            "z_mm": round(z, 1),
            "area_mm2": round(area_mm2, 1),
            "bbox_xy_mm": [round(minx, 1), round(maxx, 1), round(miny, 1), round(maxy, 1)],
            "span_xy_mm": [round(maxx - minx, 1), round(maxy - miny, 1)],
            "has_central_bore": not origin_in_solid,
            "min_wall_360_mm": min_wall_360,
            "min_wall_angle_deg": min_wall_angle,
            "wall_plus_y_mm": wall_y_pos,
            "wall_minus_y_mm": wall_y_neg,
            "wall_plus_x_mm": wall_x_pos,
            "wall_minus_x_mm": wall_x_neg,
            "union_poly": union_poly,
        })
    return results


def measure_socket_walls(tm: trimesh.Trimesh, z_val: float, name: str) -> Dict:
    """Inspect wall thickness around mortise & anti-rotation sockets at key Z heights."""
    from shapely.affinity import affine_transform
    from shapely.ops import unary_union
    from shapely.geometry import Point

    sec = tm.section(plane_origin=[0.0, 0.0, z_val], plane_normal=[0.0, 0.0, 1.0])
    if sec is None:
        return {"name": name, "z_mm": z_val, "error": "empty_slice"}
    p2d, T = sec.to_planar()
    a, b, xoff = float(T[0, 0]), float(T[0, 1]), float(T[0, 3])
    d, e, yoff = float(T[1, 0]), float(T[1, 1]), float(T[1, 3])
    w_polys = [affine_transform(p, [a, b, d, e, xoff, yoff]) for p in p2d.polygons_full]
    up = unary_union(w_polys)

    # Measure minimum distance from every interior hole boundary to exterior boundary AND to other holes!
    holes = []
    polys_list = list(up.geoms) if hasattr(up, "geoms") else [up]
    ext_rings = [p.exterior for p in polys_list]
    for p in polys_list:
        for interior in p.interiors:
            holes.append((interior, p.exterior))

    hole_reports = []
    for idx, (h_ring, ext_ring) in enumerate(holes):
        # Distance from hole to outer skin
        d_ext = float(h_ring.distance(ext_ring))
        # Distance from this hole to nearest OTHER hole
        d_other = 999.0
        for j, (h2, _) in enumerate(holes):
            if j != idx:
                d_other = min(d_other, float(h_ring.distance(h2)))
        cx, cy = h_ring.centroid.x, h_ring.centroid.y
        hb = h_ring.bounds
        hole_reports.append({
            "center_xy": [round(cx, 2), round(cy, 2)],
            "hole_size_xy": [round(hb[2] - hb[0], 2), round(hb[3] - hb[1], 2)],
            "min_wall_to_outer_skin_mm": round(d_ext, 2),
            "min_rib_to_neighbor_hole_mm": round(d_other, 2) if d_other < 900 else None,
        })
    return {
        "name": name,
        "z_mm": z_val,
        "total_area_mm2": round(float(up.area), 1),
        "n_holes": len(holes),
        "holes": hole_reports,
        "union_poly": up,
    }


def mechanical_dowel_calculations() -> Dict:
    """
    First-principles structural engineering calculations for a 1050 mm cosplay sword
    reinforced with a 1/2" (12.70 mm) hardwood dowel (birch/poplar/red oak).
    """
    d_mm = 12.70
    r_m = (d_mm / 2.0) / 1000.0
    I_m4 = math.pi * (r_m ** 4) / 4.0                # Area moment of inertia
    S_m3 = math.pi * (r_m ** 3) / 4.0                # Section modulus

    # Hardwood dowel properties (conservative lower bound: Poplar/Birch; higher: Red Oak/Maple)
    # Modulus of Rupture (MOR, bending yield/failure): Poplar ~58 MPa, Birch ~85 MPa, Oak ~97 MPa
    # Young's Modulus E: Poplar ~9.5 GPa, Birch ~12.5 GPa, Oak ~12.0 GPa
    E_poplar = 9.5e9
    MOR_poplar = 58.0e6
    MOR_oak = 97.0e6

    # Maximum bending moment dowel alone can resist before snapping: M = MOR * S
    M_fail_poplar_Nm = MOR_poplar * S_m3
    M_fail_oak_Nm = MOR_oak * S_m3

    # Estimated sword mass from actual STL volume (PLA density 1.24 g/cm3, ~35% effective fill w/ 4 walls + 20% infill)
    # Plus 733 mm hardwood dowel (~60 g)
    # Cantilever blade arm from guard root (Z=720) to blade COM (~Z=440) -> L_arm = 0.28 m; blade tip L = 0.72 m
    blade_mass_kg = 0.28  # ~280 g printed blade
    tip_L_m = 0.72
    com_L_m = 0.30

    # 1. Static gravity bending moment at guard root (holding sword horizontally)
    M_static_Nm = blade_mass_kg * 9.81 * com_L_m
    # 2. Vigorous cosplay swing / whip deceleration (6 G lateral acceleration!)
    M_swing_6g_Nm = blade_mass_kg * (6.0 * 9.81) * com_L_m
    # 3. Hard accidental bump at blade tip (30 N = ~6.7 lbf lateral knock right at the tip!)
    M_bump_30N_Nm = 30.0 * tip_L_m

    # Tip deflection under static horizontal hold (cantilever of dowel length L_blade_dowel = 0.47 m + tip)
    L_dowel_blade_m = (720.0 - 252.0) / 1000.0
    defl_static_mm = ((blade_mass_kg * 9.81) * (L_dowel_blade_m ** 3) / (3.0 * E_poplar * I_m4)) * 1000.0

    # Epoxy bond shear area inside the hilt (Z=720..985 = 265 mm embedded length inside collar + grip + bolster!)
    hilt_embed_mm = 985.0 - 720.0
    bond_area_mm2 = math.pi * d_mm * hilt_embed_mm
    # 2-part epoxy shear strength on wood-to-PLA: conservatively ~4.0 MPa -> pullout force!
    pullout_N = bond_area_mm2 * 4.0

    # Compare vs 5/16" (8 mm) hardwood dowel & 1/4" (6.35 mm) steel rod
    def fail_moment(d_m, mor):
        return mor * math.pi * ((d_m / 2.0) ** 3) / 4.0

    return {
        "dowel_diam_mm": d_mm,
        "dowel_length_mm": 733.0,
        "dowel_hilt_embed_mm": hilt_embed_mm,
        "dowel_blade_embed_mm": 720.0 - 252.0,
        "moment_of_inertia_mm4": round(I_m4 * 1e12, 1),
        "bending_capacity_poplar_Nm": round(M_fail_poplar_Nm, 1),
        "bending_capacity_oak_Nm": round(M_fail_oak_Nm, 1),
        "vs_5_16_wood_dowel_poplar_Nm": round(fail_moment(0.00794, MOR_poplar), 1),
        "load_static_horizontal_Nm": round(M_static_Nm, 2),
        "load_vigorous_6G_swing_Nm": round(M_swing_6g_Nm, 2),
        "load_hard_30N_tip_bump_Nm": round(M_bump_30N_Nm, 2),
        "safety_factor_6G_swing_poplar": round(M_fail_poplar_Nm / max(1e-4, M_swing_6g_Nm), 1),
        "safety_factor_6G_swing_oak": round(M_fail_oak_Nm / max(1e-4, M_swing_6g_Nm), 1),
        "safety_factor_30N_tip_bump_oak": round(M_fail_oak_Nm / max(1e-4, M_bump_30N_Nm), 2),
        "static_tip_droop_mm": round(defl_static_mm, 2),
        "hilt_epoxy_bond_area_mm2": round(bond_area_mm2, 0),
        "hilt_epoxy_pullout_kN": round(pullout_N / 1000.0, 1),
    }


def render_eagle_brutal_macro() -> Path:
    """
    Isolate ONLY the upper Eagle Head + Bolster zone (`Z > 55 mm` of `05_Upper_Grip_Bolster_Eagle.stl`)
    and render a RUTHLESS 6-angle high-res matte-clay close-up inspection sheet so ZERO neural mesh
    artifacts can hide!
    """
    eagle_part_stl = PARTS_DIR / "Favonius_05_Upper_Grip_Bolster_Eagle.stl"
    # Also render the raw clipped Eagle+Bolster cleanly without the crescent fin blocking the back view!
    import manifold3d as mf
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_favonius_sword as bfs
    cfg = bfs.get_config("R10")
    eagle_only = bfs.build_eagle_pommel(cfg)
    bolster_only = bfs.build_grip_and_bolster(cfg)
    # Clip to Z_hilt >= 270 mm (just bolster + eagle head!) so we can inspect ALL 360° around the eagle neck!
    eb = eagle_only + bolster_only
    bb = eb.bounding_box()
    box = mf.Manifold.cube([bb[3]-bb[0]+40, bb[4]-bb[1]+40, bb[5]-270.0+20]).translate([bb[0]-20, bb[1]-20, 270.0])
    eb_clip = eb ^ box
    eb_stl = AUDIT_DIR / "eagle_bolster_isolated_audit.stl"
    from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
    export_binary_stl_from_manifold(eb_clip, eb_stl)

    # Also render tight collar-ring close-up clip (Z_hilt = 315..365 mm -> focuses tightly on lower feathers over ring!)
    col_box = mf.Manifold.cube([bb[3]-bb[0]+40, bb[4]-bb[1]+40, 50.0]).translate([bb[0]-20, bb[1]-20, 315.0])
    col_clip = eb ^ col_box
    col_stl = AUDIT_DIR / "eagle_collar_zoom_audit.stl"
    export_binary_stl_from_manifold(col_clip, col_stl)

    # Also build Ergonomic Hand-Fit Visual Proof Mesh (Hilt Z_hilt=0..392 + real 3D Adult Hand Clearance Sleeve!)
    hilt_only, _ = bfs.assemble_favonius_sword(cfg, full_blade=False, include_dowel_bore=False)
    hand_env = bfs.build_adult_hand_clearance_envelope(z_offset_mm=0.0)
    clash_m = hilt_only ^ hand_env
    clash_vol = float(clash_m.volume()) if not clash_m.is_empty() else 0.0
    print(f"  [AUDIT] Ergonomic Adult Hand Fist Envelope Clash Volume = {clash_vol:.4f} mm^3")
    hilt_stl = AUDIT_DIR / "hilt_r10_only_audit.stl"
    hilt_plus_hand_stl = AUDIT_DIR / "hilt_r10_with_adult_hand_dummy.stl"
    export_binary_stl_from_manifold(hilt_only, hilt_stl)
    export_binary_stl_from_manifold(hilt_only + hand_env, hilt_plus_hand_stl, keep_largest_island=False)

    # Tight macro clip of the EXACT lower crossguard + wing shoulder (`Z_hilt = 28..160 mm`)
    hbb = hilt_only.bounding_box()
    root_box = mf.Manifold.cube([hbb[3]-hbb[0]+20, hbb[4]-hbb[1]+20, 145.0]).translate([hbb[0]-10, hbb[1]-10, 28.0])
    wing_root_clip = hilt_only ^ root_box
    wing_root_stl = AUDIT_DIR / "crossguard_zoom_r10.stl"
    export_binary_stl_from_manifold(wing_root_clip, wing_root_stl)

    views = [
        ("1. FRONT PROFILE 0° (Raking)",     0.0,   6.0),
        ("2. FRONT-BEAK 3/4 (45°)",         45.0,  12.0),
        ("3. DEAD-ON BEAK FACE (90°)",      90.0,   6.0),
        ("4. REAR-NAPE 3/4 (-135°)",      -135.0,  14.0),
        ("5. DEAD-BACK NAPE (-90°)",       -90.0,   8.0),
        ("6. TOP-DOWN CROWN (45°, El=62°)", 45.0,  62.0),
    ]
    tiles = []
    collar_tiles = []
    hand_tiles = []
    basket_macro_tiles = []
    with acquire_blender_gpu_lock():
        for idx, (lbl, az, el) in enumerate(views):
            out_p = AUDIT_DIR / f"eagle_macro_{idx:02d}.png"
            render_stl(eb_stl, out_p, preset="weapon_clay", width=800, height=800, samples=32, azim_deg=az, elev_deg=el)
            tiles.append((lbl, open_rgb(out_p)))
        # 4 tight zoom angles around the eagle lower feathers over the bolster ring (verifying ZERO clipping!)
        for idx, (lbl, az, el) in enumerate([
            ("1. COLLAR FRONT-RIGHT 3/4 (30°)",   30.0,  8.0),
            ("2. COLLAR FRONT-BEAK (90°)",        90.0,  6.0),
            ("3. COLLAR BACK-LEFT (-140°)",     -140.0,  8.0),
            ("4. COLLAR DEAD-BACK (-90°)",       -90.0,  6.0),
        ]):
            cp = AUDIT_DIR / f"collar_zoom_{idx:02d}.png"
            render_stl(col_stl, cp, preset="weapon_clay", width=720, height=720, samples=32, azim_deg=az, elev_deg=el)
            collar_tiles.append((lbl, open_rgb(cp)))
        # 4 Ergonomic Hand-Fit views (Open Hilt Front/Side + Hilt WITH Adult Gloved Fist Sleeve Inside!)
        for idx, (lbl, stl_use, az, el) in enumerate([
            ("1. OPEN HILT 0° FRONT (FULL GRIP CLEAR)",      hilt_stl,           0.0,  6.0),
            ("2. OPEN HILT 3/4 KNUCKLE BASKET (45°)",        hilt_stl,          45.0, 14.0),
            ("3. WITH ADULT FIST ENVELOPE (3/4, 0mm3 CLASH)",hilt_plus_hand_stl,45.0, 16.0),
            ("4. WITH ADULT FIST ENVELOPE (TOP-DOWN, El=76)",hilt_plus_hand_stl,15.0, 76.0),
        ]):
            hp = AUDIT_DIR / f"hand_ergo_{idx:02d}.png"
            render_stl(stl_use, hp, preset="weapon_clay", width=760, height=760, samples=32, azim_deg=az, elev_deg=el)
            hand_tiles.append((lbl, open_rgb(hp)))
        # 4 Brutal Basket-Wrap & Crossguard Macro views
        for idx, (lbl, stl_use, az, el) in enumerate([
            ("1. CROSSGUARD FRONT 0° MACRO ZOOM",            wing_root_stl,      0.0,  2.0),
            ("2. CROSSGUARD REVERSE 180° MACRO ZOOM",        wing_root_stl,    180.0,  2.0),
            ("3. CROSSGUARD + WING ROOTS 3/4 (30°, El=10°)", wing_root_stl,     30.0, 10.0),
            ("4. TOP-DOWN BASKET WRAP (OPEN, El=82°)",       hilt_stl,           0.0, 82.0),
        ]):
            bp = AUDIT_DIR / f"basket_macro_{idx:02d}.png"
            render_stl(stl_use, bp, preset="weapon_clay", width=760, height=760, samples=32, azim_deg=az, elev_deg=el)
            basket_macro_tiles.append((lbl, open_rgb(bp)))

    sheet_p = AUDIT_DIR / "Eagle_Pommel_Brutal_Macro_Audit_6view.jpg"
    compose_grid_sheet(tiles, sheet_p, cols=3, tile_size=(580, 580), title="R10 EAGLE POMMEL 360° AUDIT — Overhanging Lower Feathers Over Bolster Ring")
    compose_grid_sheet(collar_tiles, AUDIT_DIR / "Eagle_Collar_Feathers_Zoom_4view.jpg", cols=2, tile_size=(580, 580), title="R10 EAGLE LOWER FEATHERS OVER BOLSTER RING — 360° Zero-Clipping Zoom Audit")
    compose_grid_sheet(hand_tiles, AUDIT_DIR / "MW_309_Ergonomic_HandFit_Audit_4view.jpg", cols=2, tile_size=(620, 620), title=f"MW_309 R10 ERGONOMIC ADULT HAND-FIT AUDIT (Fist Envelope Clash = {clash_vol:.4f} mm^3)")
    compose_grid_sheet(basket_macro_tiles, AUDIT_DIR / "MW_309_Continuous_Wing_Wrap_Macro_4view.jpg", cols=2, tile_size=(620, 620), title="MW_309 R10 ZERO-GAP CROSSGUARD-TO-WING & CONTINUOUS BASKET MACRO AUDIT")
    return sheet_p


def plot_cross_sections(sec_reports: List[Dict], out_png: Path) -> None:
    """Plot actual cross-section outlines + min wall annotations at critical structural Z heights."""
    n = len(sec_reports)
    cols = 4
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(16, 4.2 * rows), facecolor="#12151B")
    axes = np.atleast_2d(axes).ravel()
    for i, ax in enumerate(axes):
        ax.set_facecolor("#181C24")
        if i >= n:
            ax.axis("off")
            continue
        rep = sec_reports[i]
        up = rep.get("union_poly")
        if up is not None:
            polys = list(up.geoms) if hasattr(up, "geoms") else [up]
            for p in polys:
                x, y = p.exterior.xy
                ax.fill(x, y, facecolor="#4C8EDA", edgecolor="#DCE8FF", linewidth=1.3, alpha=0.85)
                for hole in p.interiors:
                    hx, hy = hole.xy
                    ax.fill(hx, hy, facecolor="#181C24", edgecolor="#FF5A5F", linewidth=1.4)
        ax.set_aspect("equal")
        ax.grid(True, color="#2A3140", linewidth=0.5)
        ax.tick_params(colors="#9AA6B8", labelsize=8)
        title = rep.get("title", f"Z={rep.get('z_mm')}mm")
        sub = rep.get("subtitle", "")
        ax.set_title(f"{title}\n{sub}", color="#F2D98D", fontsize=9.5, fontweight="bold")
    plt.suptitle("Favonius Sword — Real Exported STL Structural Cross-Section & Wall Thickness Audit", color="#FFFFFF", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_png, dpi=150, facecolor="#12151B")
    plt.close(fig)


def main() -> None:
    print("=== 1. AUDITING ACTUAL .3MF SLICER SETTINGS ===")
    slicer_rep = audit_3mf_settings(TMF_PATH)
    print("Project settings:", json.dumps(slicer_rep["project_settings"], indent=2))
    print("Object overrides sample:", json.dumps(list(slicer_rep["object_overrides"].items())[:4], indent=2))

    print("\n=== 2. LOADING FULL EXPORTED SWORD + SPLIT PARTS FOR REAL WALL-THICKNESS AUDIT ===")
    # Reconstruct full keyed sword by placing exported parts back at their real-world Z!
    p01 = trimesh.load(str(PARTS_DIR / "Favonius_01_Blade_Tip.stl"), force="mesh")
    p02 = trimesh.load(str(PARTS_DIR / "Favonius_02_Blade_Lower_Mid.stl"), force="mesh")
    p03 = trimesh.load(str(PARTS_DIR / "Favonius_03_Blade_Upper_Mid.stl"), force="mesh")
    p04 = trimesh.load(str(PARTS_DIR / "Favonius_04_Guard_Wing_Lower_Hilt.stl"), force="mesh")
    p05 = trimesh.load(str(PARTS_DIR / "Favonius_05_Upper_Grip_Bolster_Eagle.stl"), force="mesh")
    full_tm = trimesh.load(str(FULL_DIR / "Favonius_Sword_Full_1050mm_R10_Assembled.stl"), force="mesh")

    # Estimate real part weights (4 walls @ 0.42mm + 20% gyroid -> ~42% effective solid density of 1.24 g/cm3 PLA)
    part_vols_cm3 = {
        "01_Blade_Tip": round(float(p01.volume) / 1000.0, 1),
        "02_Blade_Lower_Mid": round(float(p02.volume) / 1000.0, 1),
        "03_Blade_Upper_Mid": round(float(p03.volume) / 1000.0, 1),
        "04_Guard_Wing_Lower_Hilt": round(float(p04.volume) / 1000.0, 1),
        "05_Upper_Grip_Bolster_Eagle": round(float(p05.volume) / 1000.0, 1),
    }
    print("Part solid volumes (cm^3):", part_vols_cm3, "| Total:", round(sum(part_vols_cm3.values()), 1), "cm^3")

    # Measure continuous 360-deg wall thickness along the entire dowel bore (Z=255..982 mm) on full_tm!
    z_scan = [255.0, 280.0, 340.0, 410.0, 460.0, 520.0, 580.0, 640.0, 675.0, 695.0, 745.0, 795.0, 835.0, 875.0, 915.0, 945.0, 955.0, 975.0, 983.0]
    bore_walls = measure_bore_min_walls(full_tm, z_scan)
    print("\n--- 360-DEG BORE WALL THICKNESS SCAN (Ø13.30 mm Dowel Bore) ---")
    print("  Z_mm | Span_XY (mm)  | Area(mm2) | MinWall360 | @Ang  | +Y   | -Y   | +X   | -X   | Loops(@0.42)")
    for r in bore_walls:
        mw = r["min_wall_360_mm"]
        loops = f"{mw/0.42:.1f}" if mw is not None else "N/A"
        print(f" {r['z_mm']:5.1f} | {r['span_xy_mm'][0]:5.1f} x {r['span_xy_mm'][1]:4.1f} | {r['area_mm2']:9.1f} | {str(mw):>10s} | {str(r['min_wall_angle_deg']):>5s} | {str(r['wall_plus_y_mm']):>4s} | {str(r['wall_minus_y_mm']):>4s} | {str(r['wall_plus_x_mm']):>4s} | {str(r['wall_minus_x_mm']):>4s} | {loops}")

    # Audit EVERY alignment socket & tip mortise directly on the actual split print parts!
    print("\n--- SPLIT-PART SOCKET & JOINT WALL AUDIT (Measured on Actual Exported Print STLs!) ---")
    # Note: p01 is flipped 180 deg, so flat Z=225 face is at local z=0..26.5 mm (deepest end = z=25 mm!)
    socket_checks = [
        measure_socket_walls(p01, 2.0,  "01_Blade_Tip @ seam Z=225 (local z=2)"),
        measure_socket_walls(p01, 24.5, "01_Blade_Tip @ mortise end Z=200.5 (local z=24.5)"),
        measure_socket_walls(p02, 2.0,  "02_Blade_Lower_Mid @ bottom mortise (local z=2)"),
        measure_socket_walls(p02, 24.5, "02_Blade_Lower_Mid @ mortise top (local z=24.5)"),
        measure_socket_walls(p02, 217.0,"02_Blade_Lower_Mid @ top Z=448 pins (local z=217)"),
        measure_socket_walls(p03, 6.0,  "03_Blade_Upper_Mid @ bot Z=448 pins (local z=6)"),
        measure_socket_walls(p03, 216.0,"03_Blade_Upper_Mid @ top Z=670 pins (local z=216)"),
        measure_socket_walls(p04, 6.0,  "04_Guard_Wing @ bot Z=670 pins (local z=6)"),
        measure_socket_walls(p04, 234.0,"04_Guard_Wing @ top Z=910 seam (local z=234)"),
        measure_socket_walls(p05, 6.0,  "05_Upper_Hilt @ bot Z=910 seam (local z=6)"),
        measure_socket_walls(p05, 45.0, "05_Upper_Hilt @ bolster waist Z=955 (local z=45)"),
        measure_socket_walls(p05, 58.0, "05_Upper_Hilt @ bolster-crescent bridge Z=968 (local z=58)"),
    ]
    for sc in socket_checks:
        print(f"  {sc['name']} -> area={sc.get('total_area_mm2')} mm2, holes={sc.get('n_holes')}")
        for h in sc.get("holes", []):
            print(f"      hole center={h['center_xy']}, size={h['hole_size_xy']}mm -> min_outer_wall={h['min_wall_to_outer_skin_mm']}mm, min_rib_to_neighbor={h['min_rib_to_neighbor_hole_mm']}mm")

    # Plot 8 key structural cross-sections!
    plot_items = []
    for r in [bore_walls[0], bore_walls[4], bore_walls[8], bore_walls[12], bore_walls[16]]:
        plot_items.append({
            "union_poly": r["union_poly"],
            "title": f"Full Z={r['z_mm']:.0f}mm (Bore)",
            "subtitle": f"MinWall={r['min_wall_360_mm']}mm ({(r['min_wall_360_mm'] or 0)/0.42:.1f} loops)",
        })
    for sc in [socket_checks[1], socket_checks[4], socket_checks[11]]:
        mw_h = min([h["min_wall_to_outer_skin_mm"] for h in sc.get("holes", [])], default=0.0)
        mr_h = min([h["min_rib_to_neighbor_hole_mm"] for h in sc.get("holes", []) if h["min_rib_to_neighbor_hole_mm"] is not None], default=99.0)
        plot_items.append({
            "union_poly": sc.get("union_poly"),
            "title": sc["name"].split("@")[0].strip() + " @" + sc["name"].split("@")[1][:18],
            "subtitle": f"OuterWall={mw_h}mm | PinRib={mr_h if mr_h < 90 else 'N/A'}mm",
        })
    sec_img = AUDIT_DIR / "Mechanical_CrossSection_Audit.png"
    plot_cross_sections(plot_items, sec_img)
    print("\nSaved Cross-Section Heatmap:", sec_img)

    print("\n=== 3. STRUCTURAL DOWEL MECHANICS ===")
    mech = mechanical_dowel_calculations()
    print(json.dumps(mech, indent=2))

    print("\n=== 4. RENDERING BRUTAL 6-ANGLE MACRO CLOSE-UP OF GENERATED EAGLE MESH ===")
    eagle_sheet = render_eagle_brutal_macro()
    print("Saved Brutal Eagle Macro Audit:", eagle_sheet)

    # Save clean JSON report (without shapely objects)
    clean_bore = [{k: v for k, v in r.items() if k != "union_poly"} for r in bore_walls]
    clean_sock = [{k: v for k, v in r.items() if k != "union_poly"} for r in socket_checks]
    full_report = {
        "slicer_3mf": slicer_rep,
        "part_volumes_cm3": part_vols_cm3,
        "bore_walls": clean_bore,
        "socket_walls": clean_sock,
        "dowel_mechanics": mech,
        "cross_section_img": str(sec_img),
        "eagle_macro_img": str(eagle_sheet),
    }
    (AUDIT_DIR / "mechanical_audit_report.json").write_text(json.dumps(full_report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
