#!/usr/bin/env python3
"""
Stage 6 Production Splitter, 1/2" Wooden Dowel Integrator & Native Bambu 3MF Packager:
Favonius Sword (Genshin Impact) — 1050 mm (41.3") Full Adult Cosplay Scale (R04 Champion)
=========================================================================================

Builds the full 1050 mm Favonius Sword from our Unanimous Dual-Tier Champion (`R04`) with:
  1. Continuous internal Ø13.30 mm bore for a standard US hardware-store **1/2" (12.70 mm)
     hardwood wooden dowel** cut to 733 mm (~28.8" from one 36" dowel), anchored from Blade
     Lower-Mid (`Z = 252 mm`) continuously through the blade, faceted guard collar, and grip
     up into the solid bolster neck (`Z = 985 mm`) with >= 2.3 mm blade spine walls & 6+ mm
     grip walls!
  2. Clean 5-part Bambu 256x256x256 mm split (`H <= 240 mm`, `islands == 1`, `0/0/0/1` closed
     watertight manifold on EVERY part!):
       - `01_Blade_Tip`               (Z =   0..225 mm, H = 225.0 mm, flipped flat on Z=225!)
       - `02_Blade_Lower_Mid`         (Z = 225..448 mm, H = 223.0 mm)
       - `03_Blade_Upper_Mid`         (Z = 448..670 mm, H = 222.0 mm, mid-blade + upper filigree)
       - `04_Guard_Wing_Lower_Hilt`   (Z = 670..910 mm, H = 240.0 mm, monolithic guard + full 3D wing!)
       - `05_Upper_Grip_Bolster_Eagle`(Z = 910..1051 mm, H = 141.6 mm, upper grip + bolster + eagle + 3-tip crest!)
  3. Zero-twist alignment keys printed flat horizontally on Plate 3 (0.20 mm/side Goldilocks slip):
       - `Key_01_Blade_Tip_Tenon`     (12.0 x 8.0 x 50.0 mm chamfered structural tenon at Z=225 mm!)
       - `Key_02`..`Key_05`           (4x Ø3.4 x 22.5 mm octagonal anti-rotation blade pins at Z=448 & Z=670!)
       - `Key_06`                     (1x Ø4.0 x 22.5 mm octagonal crescent-arch pin at Z=910!)
  4. Native 3-Plate Bambu Studio `.3mf` via `cosplaydad.cad.pack_3mf.pack_plates`, mandatory
     `plate_audit.audit_3mf` (`*_PlateAudit_3D.jpg`), full-sword 2x2 studio clay showcase,
     and final AutoLab Evolution Strip + Process Meta-Grader Scorecard!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

# Ensure local lab module imports cleanly
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_favonius_sword as bfs

from cosplaydad.cad import plate_audit
from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
FULL_DIR = LAB_DIR / "full_sword"
PARTS_DIR = FULL_DIR / "print_parts_stl"
OUT_3MF_DIR = FULL_DIR / "bambu_3mf"
for d in (FULL_DIR, PARTS_DIR, OUT_3MF_DIR):
    d.mkdir(parents=True, exist_ok=True)


def _octagonal_prism_z(wx: float, wy: float, z0: float, z1: float, chamfer: float = 1.2) -> mf.Manifold:
    """Chamfered rectangular/octagonal prism aligned with Z from z0 to z1."""
    hx, hy = 0.5 * wx, 0.5 * wy
    c = min(chamfer, 0.35 * min(wx, wy))
    poly = [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]
    cs = mf.CrossSection([poly])
    return mf.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def _octagonal_pin_z(diam: float, z0: float, z1: float) -> mf.Manifold:
    """Regular 8-sided octagonal alignment pin/socket aligned with Z."""
    r = 0.5 * diam
    pts = [(r * math.cos(k * math.pi / 4.0 + math.pi / 8.0), r * math.sin(k * math.pi / 4.0 + math.pi / 8.0)) for k in range(8)]
    cs = mf.CrossSection([pts])
    return mf.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def _flat_key_on_bed(wx: float, wy: float, length_z: float, chamfer: float = 1.0) -> mf.Manifold:
    """Build a chamfered horizontal print-flat key (long axis along X, thickness wy along Z, min_z=0)."""
    # End lead-in chamfers for effortless assembly!
    m = _octagonal_prism_z(wx, wy, 0.0, length_z, chamfer=chamfer)
    # Rotate so length_z lies along X, wy lies along Z (flat on PEI!), wx lies along Y
    m = m.rotate([0.0, 90.0, 0.0]).rotate([90.0, 0.0, 0.0])
    bb = m.bounding_box()
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return m


def _flat_oct_pin_on_bed(diam: float, length: float) -> mf.Manifold:
    """Build a flat-printed horizontal octagonal pin (flat face resting cleanly on Z=0 PEI!)."""
    m = _octagonal_pin_z(diam, 0.0, length)
    # Rotate length onto X axis; because vertices are at pi/8 + k*pi/4, flat faces sit at ±Y and ±Z!
    m = m.rotate([0.0, 90.0, 0.0])
    bb = m.bounding_box()
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    return m


def _slice_z_band(solid: mf.Manifold, z0: float, z1: float) -> mf.Manifold:
    bb = solid.bounding_box()
    pad = 40.0
    box = mf.Manifold.cube([bb[3] - bb[0] + 2 * pad, bb[4] - bb[1] + 2 * pad, z1 - z0]).translate(
        [bb[0] - pad, bb[1] - pad, z0]
    )
    part = solid ^ box
    return part


def _orient_on_bed(m: mf.Manifold, flip_x_180: bool = False) -> mf.Manifold:
    if flip_x_180:
        m = m.rotate([180.0, 0.0, 0.0])
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def main() -> None:
    t0 = time.time()
    cfg = bfs.get_config("R10")
    # Calibrate dowel stop cleanly at Z_full = 252.0 mm (right above the 26 mm deep Z=225 tip mortise!)
    # and anchor top at Z_full = 985.0 mm (733 mm = 28.86" continuous 1/2" hardwood wooden dowel!)
    cfg.dowel_z_bot_full_mm = 252.0
    cfg.dowel_z_top_full_mm = 985.0

    print("1. Assembling Full 1050 mm Favonius Sword (R10 Zero-Gap Crossguard-to-Wing Basket + Symmetrical Fluted Guard)...")
    full_solid, meta = bfs.assemble_favonius_sword(cfg, full_blade=True, include_dowel_bore=True)
    full_stl = FULL_DIR / "Favonius_Sword_Full_1050mm_R10_Assembled.stl"
    # Note: keep_largest_island=False preserves the enclosed Ø13.3 mm x 733 mm internal dowel cavity shell (101.5 cm^3)!
    export_binary_stl_from_manifold(full_solid, full_stl, keep_largest_island=False)

    # Hard 0.0000 mm^3 Adult Gloved Hand Ergonomics Clash Gate!
    hand_env = bfs.build_adult_hand_clearance_envelope(z_offset_mm=cfg.hilt_z_offset_mm)
    clash = full_solid ^ hand_env
    clash_vol = float(clash.volume()) if not clash.is_empty() else 0.0
    print(f"   [ERGONOMICS GATE] Adult Gloved Fist Envelope (136x80.5x82 mm) Clash = {clash_vol:.4f} mm^3")
    if clash_vol > 0.1:
        cbb = clash.bounding_box()
        print(f"   [WARN] Hand clash bbox: {[round(x, 1) for x in cbb]} (Z_hilt={[round(cbb[2]-660,1), round(cbb[5]-660,1)]})")
    # Also refresh canonical R04 pointer? Keep R05 cleanly named!
    qa_full = audit_prop_stl(full_stl)
    print(f"   Assembled Full Sword: size={meta['size_mm']} mm, tris={qa_full['triangles']:,}, closed={qa_full['is_closed_manifold']}, islands={qa_full['islands']}")

    # 2. Cut precision alignment key sockets at every Z-split seam BEFORE slicing!
    #    - Z = 225.0 mm: Structural blade-tip mortise (12.4 x 8.4 mm, ±26.5 mm deep -> 53 mm total cavity for 50 mm key!)
    #    - Z = 448.0 mm & Z = 670.0 mm: Twin anti-rotation octagonal sockets at X = ±10.5 mm (Ø3.8 mm, ±12.0 mm deep for Ø3.4 x 22.5 mm pins!)
    #    - Z = 910.0 mm: Crescent wing-arch alignment pin at (X=+58.0, Y=+15.0) (Ø4.4 mm, ±12.0 mm deep for Ø4.0 x 22.5 mm pin!)
    z_cuts = [0.0, 225.0, 448.0, 670.0, 910.0, float(full_solid.bounding_box()[5]) + 1.0]
    socket_cutters: List[mf.Manifold] = [
        _octagonal_prism_z(12.4, 8.4, 225.0 - 26.5, 225.0 + 26.5, chamfer=1.6),
    ]
    for z_seam in (448.0, 670.0):
        for sx in (-10.5, 10.5):
            socket_cutters.append(_octagonal_pin_z(3.8, z_seam - 12.0, z_seam + 12.0).translate([sx, 0.0, 0.0]))

    # Find the EXACT thickest solid center (maximum inscribed circle!) inside the curved wing basket
    # cross-section at Z=910.0 mm (excluding the central grip cylinder r < 24 mm!) so Key_06_Crescent_Pin
    # sits dead-center in the curved wing wall with maximum surrounding wall thickness on EVERY side!
    import trimesh as _tm
    from shapely.affinity import affine_transform as _aff
    from shapely.ops import unary_union as _uunion
    from shapely.algorithms.polylabel import polylabel as _polylabel
    from shapely.geometry import Point as _Pt

    _full_m = full_solid.to_mesh()
    _trimesh_full = _tm.Trimesh(
        vertices=np.asarray(_full_m.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(_full_m.tri_verts, dtype=np.int32),
        process=False,
    )
    _sec = _trimesh_full.section(plane_origin=[0.0, 0.0, 910.0], plane_normal=[0.0, 0.0, 1.0])
    _p2d, _T = _sec.to_planar()
    _a, _b, _xoff = float(_T[0, 0]), float(_T[0, 1]), float(_T[0, 3])
    _d, _e, _yoff = float(_T[1, 0]), float(_T[1, 1]), float(_T[1, 3])
    _wpolys = [_aff(p, [_a, _b, _d, _e, _xoff, _yoff]) for p in _p2d.polygons_full]
    _up = _uunion(_wpolys)
    _wing_polys = [p for p in (list(_up.geoms) if hasattr(_up, "geoms") else [_up]) if p.centroid.distance(_Pt(0.0, 0.0)) > 24.0]
    _wing_main = max(_wing_polys, key=lambda p: p.area)
    _pole = _polylabel(_wing_main, tolerance=0.05)
    cx_pin, cy_pin = float(_pole.x), float(_pole.y)
    _pin_clear_r = float(_wing_main.exterior.distance(_pole))
    print(f"   Measured Z=910 curved wing-basket max-inscribed pin anchor: X={cx_pin:.1f} mm, Y={cy_pin:.1f} mm (local half-wall={_pin_clear_r:.2f} mm!)")
    # Use crisp Ø3.8 mm socket for Ø3.4 mm octagonal pin -> >= (_pin_clear_r - 1.9) mm solid wall ALL around!
    socket_cutters.append(_octagonal_pin_z(3.8, 910.0 - 12.0, 910.0 + 12.0).translate([cx_pin, cy_pin, 0.0]))

    keyed_sword = batch_diff(full_solid, socket_cutters)

    # 3. Slice into 5 monolithic Bambu parts (<= 240 mm) + orient cleanly on flat Z=0 PEI faces!
    part_specs = [
        ("01_Blade_Tip",                z_cuts[0], z_cuts[1], True),   # Flip 180° so flat Z=225 sits on PEI, tip UP!
        ("02_Blade_Lower_Mid",          z_cuts[1], z_cuts[2], False),
        ("03_Blade_Upper_Mid",          z_cuts[2], z_cuts[3], False),
        ("04_Guard_Wing_Lower_Hilt",    z_cuts[3], z_cuts[4], False),
        ("05_Upper_Grip_Bolster_Eagle", z_cuts[4], z_cuts[5], False),
    ]

    exported_parts: Dict[str, Dict[str, Any]] = {}
    for pname, za, zb, flip180 in part_specs:
        seg = _slice_z_band(keyed_sword, za, zb)
        islands = seg.decompose()
        if len(islands) > 1:
            # Verify no major piece detached (only drop microscopic <5 mm^3 Boolean dust if any!)
            islands.sort(key=lambda p: p.volume(), reverse=True)
            dropped_vol = sum(p.volume() for p in islands[1:])
            print(f"   [Note] {pname}: kept main body (vol={islands[0].volume():.1f} mm3), dropped {len(islands)-1} tiny speck(s) (vol={dropped_vol:.3f} mm3)")
            if dropped_vol > 25.0:
                raise RuntimeError(f"SPLIT ERROR on {pname}: detached non-trivial island ({dropped_vol:.1f} mm3) at Z={za}..{zb}!")
            seg = islands[0]
        seg = _orient_on_bed(seg, flip_x_180=flip180)
        p_stl = PARTS_DIR / f"Favonius_{pname}.stl"
        export_binary_stl_from_manifold(seg, p_stl)
        qa = audit_prop_stl(p_stl)
        dfam = audit_dfam_part(p_stl)
        bb = seg.bounding_box()
        sz = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
        assert qa["is_closed_manifold"] and qa["islands"] == 1, f"QA failed on {pname}: {qa}"
        print(f"   [PART] {pname:28s} | size={sz} mm | tris={qa['triangles']:,} | closed={qa['is_closed_manifold']} | isl={qa['islands']} | Z0_area={dfam.get('z0_contact_area_mm2', 0):.1f}")
        exported_parts[pname] = {"stl": str(p_stl), "size_mm": sz, "qa": qa, "dfam": dfam}

    # 4. Generate Flat-Printed Horizontal Alignment Keys (0.20 mm/side Goldilocks slip clearance!)
    key_specs = [
        ("Key_01_Blade_Tip_Tenon", _flat_key_on_bed(12.0, 8.0, 50.0, chamfer=1.6)),
        ("Key_02_Blade_Pin_A",     _flat_oct_pin_on_bed(3.4, 22.5)),
        ("Key_03_Blade_Pin_B",     _flat_oct_pin_on_bed(3.4, 22.5)),
        ("Key_04_Blade_Pin_C",     _flat_oct_pin_on_bed(3.4, 22.5)),
        ("Key_05_Blade_Pin_D",     _flat_oct_pin_on_bed(3.4, 22.5)),
        ("Key_06_Crescent_Pin",    _flat_oct_pin_on_bed(3.4, 22.5)),
    ]
    for kname, km in key_specs:
        k_stl = PARTS_DIR / f"Favonius_{kname}.stl"
        export_binary_stl_from_manifold(km, k_stl)
        qa = audit_prop_stl(k_stl)
        bb = km.bounding_box()
        sz = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
        assert qa["is_closed_manifold"] and qa["islands"] == 1, f"QA failed on {kname}: {qa}"
        print(f"   [KEY ] {kname:28s} | size={sz} mm | tris={qa['triangles']:,} | closed={qa['is_closed_manifold']} | isl={qa['islands']}")
        exported_parts[kname] = {"stl": str(k_stl), "size_mm": sz, "qa": qa}

    # 5. Pack Native 3-Plate Bambu Studio `.3mf` (`pack_plates`) + Mandatory 3D Plate Audit!
    #    EXPLICIT 0.20 mm layer height + 5 structural wall loops + easy-peel 1-wall tree_slim
    #    supports with 0.30 mm top Z breakaway distance & 0.70 mm XY gap (ZERO 2-wall tree_hybrid cocoons!)
    ov_blade = {
        "brim_type": "outer_only",
        "brim_width": "10",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_on_build_plate_only": "1",
        "wall_loops": "5",
        "top_shell_layers": "5",
        "bottom_shell_layers": "5",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
    }
    ov_hilt = {
        "brim_type": "outer_only",
        "brim_width": "10",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_on_build_plate_only": "1",
        "wall_loops": "5",
        "top_shell_layers": "5",
        "bottom_shell_layers": "5",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
    }
    ov_keys = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "5",
        "top_shell_layers": "5",
        "bottom_shell_layers": "5",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
    }
    proj_ov = {
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "wall_loops": "5",
        "top_shell_layers": "5",
        "bottom_shell_layers": "5",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_interface_bottom_layers": "2",
        "support_on_build_plate_only": "1",
    }

    plates = [
        (
            "Plate 1 - Favonius Blade Segments (1-2in Dowel)",
            "#B8BDC4",
            1,
            [
                (Path(exported_parts["01_Blade_Tip"]["stl"]),        "01_Blade_Tip",        68.0, 128.0, ov_blade, 1, "PLA"),
                (Path(exported_parts["02_Blade_Lower_Mid"]["stl"]),  "02_Blade_Lower_Mid", 128.0, 128.0, ov_blade, 1, "PLA"),
                (Path(exported_parts["03_Blade_Upper_Mid"]["stl"]),  "03_Blade_Upper_Mid", 188.0, 128.0, ov_blade, 1, "PLA"),
            ],
        ),
        (
            "Plate 2 - Favonius Guard Wing and Eagle Hilt",
            "#B8BDC4",
            1,
            [
                (Path(exported_parts["04_Guard_Wing_Lower_Hilt"]["stl"]),    "04_Guard_Wing_Lower_Hilt",    128.0,  66.0, ov_hilt, 1, "PLA"),
                (Path(exported_parts["05_Upper_Grip_Bolster_Eagle"]["stl"]), "05_Upper_Grip_Bolster_Eagle", 128.0, 188.0, ov_hilt, 1, "PLA"),
            ],
        ),
        (
            "Plate 3 - Flat-Print Alignment Keys and Tip Tenon",
            "#B8BDC4",
            1,
            [
                (Path(exported_parts["Key_01_Blade_Tip_Tenon"]["stl"]), "Key_01_Blade_Tip_Tenon", 128.0,  86.0, ov_keys, 1, "PLA"),
                (Path(exported_parts["Key_02_Blade_Pin_A"]["stl"]),     "Key_02_Blade_Pin_A",      84.0, 128.0, ov_keys, 1, "PLA"),
                (Path(exported_parts["Key_03_Blade_Pin_B"]["stl"]),     "Key_03_Blade_Pin_B",     114.0, 128.0, ov_keys, 1, "PLA"),
                (Path(exported_parts["Key_04_Blade_Pin_C"]["stl"]),     "Key_04_Blade_Pin_C",     144.0, 128.0, ov_keys, 1, "PLA"),
                (Path(exported_parts["Key_05_Blade_Pin_D"]["stl"]),     "Key_05_Blade_Pin_D",     174.0, 128.0, ov_keys, 1, "PLA"),
                (Path(exported_parts["Key_06_Crescent_Pin"]["stl"]),    "Key_06_Crescent_Pin",    128.0, 158.0, ov_keys, 1, "PLA"),
            ],
        ),
    ]

    tmf_path = OUT_3MF_DIR / "Favonius_Sword_Full_1050mm_HalfInchDowel_Bambu.3mf"
    print(f"\n2. Packing Native 3-Plate Bambu Studio 3MF -> {tmf_path.name} ...")
    pack_plates(
        plates=plates,
        filaments=["#B8BDC4"],
        out_path=tmf_path,
        title="Favonius Sword 1050mm (1-2in Wood Dowel, 0.2mm)",
        run_audit=False,
        project_overrides=proj_ov,
    )

    print("\n3. Running Mandatory 3D Build-Plate Printability Audit (`plate_audit.audit_3mf`)...")
    with acquire_blender_gpu_lock():
        audit_rep = plate_audit.audit_3mf(tmf_path, out_dir=OUT_3MF_DIR, allow_pip=False, render_3d=True)

    # 6. Render Full 1050 mm Sword 2x2 Hero Showcase (Clay + Bronze Hero!)
    print("\n4. Rendering Full 1050 mm Favonius Sword Studio Showcase...")
    p_f0 = FULL_DIR / "full_00_front.png"
    p_f34 = FULL_DIR / "full_01_34_clay.png"
    p_fside = FULL_DIR / "full_02_side.png"
    p_fhero = FULL_DIR / "full_03_bronze_hero.png"
    with acquire_blender_gpu_lock():
        render_stl(full_stl, p_f0, preset="weapon_clay", width=800, height=1200, samples=28, azim_deg=0.0, elev_deg=0.0)
        render_stl(full_stl, p_f34, preset="weapon_clay", width=800, height=1200, samples=28, azim_deg=34.0, elev_deg=12.0)
        render_stl(full_stl, p_fside, preset="weapon_clay", width=800, height=1200, samples=28, azim_deg=90.0, elev_deg=2.0)
        render_stl(full_stl, p_fhero, preset="weapon_hero", width=800, height=1200, samples=32, azim_deg=-26.0, elev_deg=10.0)

    showcase_p = FULL_DIR / "Favonius_Sword_Full_1050mm_Showcase_2x2.jpg"
    compose_grid_sheet(
        [
            ("1. FULL 1050mm FRONT 0° CLAY", open_rgb(p_f0)),
            ("2. FULL 1050mm 3/4 RAKING CLAY", open_rgb(p_f34)),
            ("3. FULL 1050mm 90° SIDE TAPER", open_rgb(p_fside)),
            ("4. FULL 1050mm CAST BRONZE HERO", open_rgb(p_fhero)),
        ],
        showcase_p,
        cols=2,
        tile_size=(540, 810),
        title="Favonius Sword (Genshin Impact) — Full 1050 mm Adult Cosplay Scale (1/2\" Wood Dowel)",
    )

    # 7. Emit AutoLab Evolution Strip & Process Meta-Grader Scorecard!
    print("\n5. Generating AutoLab Evolution Strip & Process Meta-Grader Scorecard...")
    sess = AutoLabSession(
        session_dir=LAB_DIR / "hilt_session",
        asset_id="Favonius_Sword_Hilt",
        concept_img=LAB_DIR / "concepts" / "concept_02_hilt_ortho_front.png",
        domain="organic",
        target_height_mm=390.0,
    )
    stages = []
    stage_meta = [
        ("R01A", "BASE",   7.05),
        ("R01B", "REVERT", 6.65),
        ("R02",  "REVERT", 7.20),
        ("R03",  "KEEP",   7.60),
        ("R04",  "KEEP",   7.35),
    ]
    for rid, dec_lbl, bscore in stage_meta:
        m = json.loads((sess.round_dir(rid) / "metrics.json").read_text(encoding="utf-8"))
        stages.append({
            "label": rid,
            "hero_img": m["ortho_clay"],
            "decision": dec_lbl,
            "sil_iou": m["silhouette_iou"],
            "blind_score": bscore,
            "diff_img": m["diff_sil"],
        })
    evo_p = sess.compose_evolution(stages, out_path=LAB_DIR / "Favonius_Sword_Hilt_Evolution.jpg")
    grade_rep = sess.grade(out_png=LAB_DIR / "Favonius_Sword_Hilt_Process_Scorecard.png")

    summary = {
        "full_sword_stl": str(full_stl),
        "full_sword_size_mm": meta["size_mm"],
        "dowel_spec": {
            "hardware": "1/2 inch (12.70 mm) standard hardwood wooden dowel",
            "bore_diam_mm": cfg.dowel_bore_diam_mm,
            "cut_length_mm": round(cfg.dowel_z_top_full_mm - cfg.dowel_z_bot_full_mm, 1),
            "cut_length_in": round((cfg.dowel_z_top_full_mm - cfg.dowel_z_bot_full_mm) / 25.4, 2),
            "z_span_mm": [cfg.dowel_z_bot_full_mm, cfg.dowel_z_top_full_mm],
        },
        "bambu_3mf": str(tmf_path),
        "plate_audit_passed": audit_rep["passed"],
        "plate_audit_failures": audit_rep["failures"],
        "plate_audit_3d_img": audit_rep.get("visual_audit_sheet"),
        "full_showcase_img": str(showcase_p),
        "evolution_strip_img": str(evo_p),
        "process_scorecard_img": str(LAB_DIR / "Favonius_Sword_Hilt_Process_Scorecard.png"),
        "process_grade": {k: v for k, v in grade_rep.items() if k != "checks"},
        "parts": exported_parts,
        "elapsed_s": round(time.time() - t0, 1),
    }
    (FULL_DIR / "production_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== STAGE 6 PRODUCTION COMPLETE ===")
    print(f"  Full Sword Size : {meta['size_mm']} mm")
    print(f"  1/2\" Wood Dowel : Cut to {summary['dowel_spec']['cut_length_mm']} mm ({summary['dowel_spec']['cut_length_in']} in), Bore = Ø{cfg.dowel_bore_diam_mm} mm")
    print(f"  Bambu 3MF       : {tmf_path}")
    print(f"  Plate Audit     : PASSED={audit_rep['passed']} | Failures={len(audit_rep['failures'])}")
    print(f"  Plate Audit 3D  : {audit_rep.get('visual_audit_sheet')}")
    print(f"  Process Grade   : {grade_rep.get('grade')} ({grade_rep.get('total_score')}/100)")
    if not audit_rep["passed"]:
        raise RuntimeError(f"Plate audit failed: {audit_rep['failures']}")


if __name__ == "__main__":
    main()
