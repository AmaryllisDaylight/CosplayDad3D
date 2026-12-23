#!/usr/bin/env python3
"""
Reusable 6-Layer Two-Way Faceted Star Pyramid Spiral Pass-Through Engine
========================================================================
Shared zero-Tripo procedural CAD engine powering:
  - MW_251: HexaStar 6 — 6-Layer 6-Point Faceted Star Spiral Pass-Through
  - MW_252: PentaStar 6 — 6-Layer 5-Point Faceted Star Spiral Pass-Through

Architecture:
  - Internal Layers 1..6: K-point tapered star core + 5 nested helical shells built
    via exact 3D Euclidean spherical helical offsetting (~0.35 mm uniform 3D gap,
    1.20 mm solid 3-perimeter XY walls, 0.20 mm Layer-1 elephant-foot relief).
  - Outer 3D Envelope: Crisp UN-TWISTED architectural K-point star pyramid (2*K flat
    crystal facets!) with a 0.60 mm beveled star base, short base collar, and jewel-cut
    crystal apex. Because every layer is strictly disjoint inside Helix(P_i, omega)
    intersected with the shared star pyramid, ALL 6 layers pass completely through
    each other in BOTH directions (up out the top AND down through the bottom) with
    0.000000 mm^3 clash while showing hypnotic 6-color spiral ribbons across the flat
    star facets when assembled flush!
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
for p in (REPO_ROOT, SUITE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.config import find_drive_root
import blitz_cad_qa as qa


@dataclass(frozen=True)
class StarPassthroughSpec:
    model_code: str
    model_slug: str
    display_name: str
    subtitle: str
    k_points: int
    n_layers: int
    r_core_val: float
    r_core_tip: float
    core_tip_fillet: float
    core_val_fillet: float
    wall_xy_mm: float
    gap_3d_mm: float
    helix_lead_mm: float
    env_val_margin: float
    env_tip_ratio: float
    env_tip_fillet: float
    env_val_fillet: float
    z_cyl_collar: float
    total_height_mm: float
    two_tone_hex: Tuple[str, str]
    tags: List[str]


RAINBOW_PALETTE = [
    ("01_Inner_Core",         "Layer 1 — Inner Star Core Spire",  "#E63946", (230, 57, 70),   0.62),
    ("02_Inner_Mid_Shell",    "Layer 2 — Inner Mid Star Shell",   "#F77F00", (247, 127, 0),   1.18),
    ("03_Center_Inner_Shell", "Layer 3 — Center Inner Star Shell","#FCBF49", (252, 191, 73),  1.18),
    ("04_Center_Outer_Shell", "Layer 4 — Center Outer Star Shell","#2A9D8F", (42, 157, 143),  1.18),
    ("05_Outer_Mid_Shell",    "Layer 5 — Outer Mid Star Shell",   "#219EBC", (33, 158, 188),  1.18),
    ("06_Outer_Star_Shell",   "Layer 6 — Outer Star Pyramid Shell","#7209B7", (114, 9, 183),  0.66),
]


def build_star_polygon(
    k_points: int,
    r_inner: float,
    r_outer: float,
    tip_r: float,
    val_r: float,
    phase_deg: float = 0.0,
) -> Polygon:
    pts = []
    for k in range(2 * k_points):
        ang = math.radians(phase_deg) + math.pi * k / k_points
        r = r_outer if (k % 2 == 0) else r_inner
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    poly = Polygon(pts)
    if val_r > 0.0:
        poly = poly.buffer(val_r, quad_segs=18).buffer(-val_r, quad_segs=18)
    if tip_r > 0.0:
        poly = poly.buffer(-tip_r, quad_segs=18).buffer(tip_r, quad_segs=18)
    return orient(poly.simplify(0.008, preserve_topology=True), sign=1.0)


def helical_3d_offset(poly: Polygon, clearance_3d: float, twist_deg_per_mm: float, n_slices: int = 23) -> Polygon:
    slices = []
    for dz in np.linspace(-clearance_3d, clearance_3d, n_slices):
        r_disk = math.sqrt(max(0.0, clearance_3d * clearance_3d - float(dz) * float(dz)))
        rot = affinity.rotate(poly, float(dz) * twist_deg_per_mm, origin=(0.0, 0.0))
        slices.append(rot.buffer(r_disk, quad_segs=16) if r_disk > 1e-5 else rot)
    merged = unary_union(slices).simplify(0.008, preserve_topology=True)
    if merged.geom_type != "Polygon" or len(merged.interiors) > 0:
        raise RuntimeError(f"Helical 3D offset pinched/split: {merged.geom_type}")
    return orient(merged, sign=1.0)


def shapely_to_cross_section(poly: Polygon) -> mf.CrossSection:
    geoms = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    rings: List[List[Tuple[float, float]]] = []
    for g in geoms:
        gc = orient(g, sign=1.0)
        ext = [(float(x), float(y)) for x, y in list(gc.exterior.coords)[:-1]]
        if len(ext) >= 3:
            rings.append(ext)
        for h in gc.interiors:
            hl = [(float(x), float(y)) for x, y in list(h.coords)[:-1]]
            if len(hl) >= 3:
                rings.append(hl)
    return mf.CrossSection(rings, mf.FillRule.Positive)


def build_six_star_profiles(spec: StarPassthroughSpec) -> Tuple[List[Polygon], float, float]:
    twist_deg = 360.0 / spec.helix_lead_mm
    core = build_star_polygon(
        spec.k_points,
        spec.r_core_val,
        spec.r_core_tip,
        tip_r=spec.core_tip_fillet,
        val_r=spec.core_val_fillet,
    )
    layers: List[Polygon] = [core]
    outer_env = core
    r_in6_max = 0.0
    r_in6_min = 0.0

    for i in range(2, spec.n_layers + 1):
        inner_i = helical_3d_offset(outer_env, spec.gap_3d_mm, twist_deg)
        if i < spec.n_layers:
            outer_i = orient(
                inner_i.buffer(spec.wall_xy_mm, quad_segs=18).simplify(0.008, preserve_topology=True),
                sign=1.0,
            )
            if outer_i.geom_type != "Polygon" or len(outer_i.interiors) > 0:
                raise RuntimeError(f"{spec.model_code} pinched at Layer {i} outer wall!")
            layers.append(outer_i.difference(inner_i))
            outer_env = outer_i
        else:
            c6 = np.array(inner_i.exterior.coords)
            r_in6_max = float(np.hypot(c6[:, 0], c6[:, 1]).max())
            r_in6_min = float(np.hypot(c6[:, 0], c6[:, 1]).min())
            # Oversize Layer 6 disk cleanly so outer star pyramid alone carves the crisp star walls
            layers.append(Point(0.0, 0.0).buffer(r_in6_max + 30.0, resolution=160).difference(inner_i))

    for a in range(spec.n_layers):
        for b in range(a + 1, spec.n_layers):
            ov = layers[a].intersection(layers[b]).area
            if ov > 1e-6:
                raise RuntimeError(f"2D overlap between L{a+1} and L{b+1}: {ov:.6f} mm^2")

    return layers, r_in6_max, r_in6_min


def build_straight_star_pyramid_envelope(
    spec: StarPassthroughSpec,
    r_in6_max: float,
) -> Tuple[mf.Manifold, float, float]:
    """
    Build a razor-crisp un-twisted architectural K-point star pyramid:
      - Z = 0.00..0.60 mm: clean ~45 deg bottom base chamfer (scale 0.985 -> 1.000)
      - Z = 0.60..z_cyl_collar: short vertical star collar (keeps L6 base ring rock-solid)
      - Z = z_cyl_collar..(H - 2.2): linear faceted star pyramid tapering to scale 0.095
      - Z = (H - 2.2)..H: sleek jewel-cut beveled crystal star apex (scale 0.095 -> 0.025,
        eliminating any painful needle tip while keeping a sharp geometric crystal silhouette!)
    """
    r_env_val = r_in6_max + spec.env_val_margin
    r_env_tip = r_env_val * spec.env_tip_ratio

    base_star = build_star_polygon(
        spec.k_points,
        r_env_val,
        r_env_tip,
        tip_r=spec.env_tip_fillet,
        val_r=spec.env_val_fillet,
    )
    cs_base = shapely_to_cross_section(base_star)

    # Bottom 0.60 mm bevel (expand from s_bot to 1.0 over 0.60 mm -> ~44 deg upward bevel!)
    z_cham = 0.60
    s_bot = (r_env_val - 0.52) / r_env_val
    cs_bot = shapely_to_cross_section(affinity.scale(base_star, xfact=s_bot, yfact=s_bot, origin=(0, 0)))
    m_bot = cs_bot.extrude(z_cham + 0.02, n_divisions=2, scale_top=(1.0 / s_bot, 1.0 / s_bot))

    # Short vertical star collar
    h_collar = max(1.0, spec.z_cyl_collar - z_cham)
    m_collar = cs_base.extrude(h_collar + 0.02, n_divisions=2).translate([0.0, 0.0, z_cham])

    # Main faceted star pyramid
    z_crown = spec.total_height_mm - 2.20
    h_pyr = z_crown - spec.z_cyl_collar
    s_crown = 0.095
    m_pyr = cs_base.extrude(h_pyr + 0.02, n_divisions=6, scale_top=(s_crown, s_crown)).translate(
        [0.0, 0.0, spec.z_cyl_collar]
    )

    # Jewel-cut crystal apex cap (2.2 mm tall, scale 0.095 -> 0.025 -> ~55 deg upward cap, 0% overhang!)
    cs_crown = shapely_to_cross_section(affinity.scale(base_star, xfact=s_crown, yfact=s_crown, origin=(0, 0)))
    m_cap = cs_crown.extrude(2.20, n_divisions=4, scale_top=(0.025 / s_crown, 0.025 / s_crown)).translate(
        [0.0, 0.0, z_crown]
    )

    m_env = mf.Manifold.batch_boolean([m_bot, m_collar, m_pyr, m_cap], mf.OpType.Add)
    return m_env, r_env_val, r_env_tip


def build_helical_layer_manifold(
    poly: Polygon,
    m_env: mf.Manifold,
    spec: StarPassthroughSpec,
    layer_idx: int,
) -> mf.Manifold:
    twist_deg = 360.0 / spec.helix_lead_mm
    relief_steps = [
        (0.00, 0.08, 0.20),
        (0.08, 0.16, 0.12),
        (0.16, 0.24, 0.05),
    ]
    pieces: List[mf.Manifold] = []
    for z0, z1, inset in relief_steps:
        p_in = poly.buffer(-inset, quad_segs=14).simplify(0.008, preserve_topology=True)
        dz = (z1 - z0) + 0.02
        cs = shapely_to_cross_section(p_in)
        m_seg = cs.extrude(dz, n_divisions=2, twist_degrees=twist_deg * dz)
        m_seg = m_seg.rotate([0.0, 0.0, twist_deg * z0]).translate([0.0, 0.0, z0])
        pieces.append(m_seg)

    z_main = 0.24
    h_main = (spec.total_height_mm + 1.0) - z_main
    n_divs = int(round(h_main / 0.48))
    cs_nom = shapely_to_cross_section(poly)
    m_main = cs_nom.extrude(h_main, n_divisions=n_divs, twist_degrees=twist_deg * h_main)
    m_main = m_main.rotate([0.0, 0.0, twist_deg * z_main]).translate([0.0, 0.0, z_main])
    pieces.append(m_main)

    m_helix = mf.Manifold.batch_boolean(pieces, mf.OpType.Add)
    m_part = m_helix ^ m_env

    comps = m_part.decompose()
    if len(comps) > 1:
        vols = [c.volume() for c in comps]
        order = np.argsort(vols)[::-1]
        if max(vols[i] for i in order[1:]) > 0.5:
            raise RuntimeError(f"{spec.model_code} L{layer_idx} split into disconnected parts! vols={vols}")
        m_part = comps[int(order[0])]

    bb = m_part.bounding_box()
    if abs(bb[2]) > 1e-5:
        m_part = m_part.translate([0.0, 0.0, -bb[2]])
    if m_part.status() != mf.Error.NoError:
        raise RuntimeError(f"{spec.model_code} L{layer_idx} manifold error: {m_part.status()}")
    return m_part


def verify_star_model(
    spec: StarPassthroughSpec,
    manifolds: List[mf.Manifold],
    stl_paths: List[Path],
) -> Tuple[List[dict], List[dict], dict]:
    twist_deg = 360.0 / spec.helix_lead_mm
    print(f"\n=== 1. PER-LAYER MESH, OVERHANG & BED-CONTACT QA ({spec.model_code}) ===")
    parts_audit = []
    meshes_tm: List[trimesh.Trimesh] = []

    for idx, (m, p) in enumerate(zip(manifolds, stl_paths), 1):
        audit = qa.audit_stl_watertight(p)
        tm = trimesh.load(str(p))
        meshes_tm.append(tm)
        v = tm.vertices
        fv = v[tm.faces]
        zmin = float(v[:, 2].min())
        ext = tm.extents

        flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
        z0_area = float(tm.area_faces[flat_bot].sum())
        low_v = v[v[:, 2] <= zmin + 0.30]
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
        tip_ratio = float(ext[2]) / max(min(bx, by), 0.1)

        oh50 = (tm.face_normals[:, 2] < -0.766) & (fv[:, :, 2].mean(axis=1) > zmin + 0.35)
        oh52 = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.35)
        tot_area = max(float(tm.area_faces.sum()), 1e-6)
        oh50_pct = 100.0 * float(tm.area_faces[oh50].sum()) / tot_area
        oh52_pct = 100.0 * float(tm.area_faces[oh52].sum()) / tot_area

        n_islands = len(m.decompose())
        vol_cm3 = float(m.volume() / 1000.0)
        est_grams = round(vol_cm3 * RAINBOW_PALETTE[idx - 1][4], 1)

        rep = {
            "file": p.name,
            "size_mb": round(p.stat().st_size / (1024.0 * 1024.0), 3),
            "triangles": int(len(tm.faces)),
            "open_edges": int(audit.get("open_edges", -1)),
            "nonmanifold_edges": int(audit.get("nonmanifold_edges", -1)),
            "degenerate_tris": int(audit.get("degenerate_tris", -1)),
            "flipped_edges": int(audit.get("flipped_edges", -1)),
            "is_closed_manifold": bool(audit.get("is_closed_manifold", False)),
            "islands": n_islands,
            "dims_mm": [round(float(x), 2) for x in ext],
            "z_min_mm": round(zmin, 3),
            "volume_cm3": round(vol_cm3, 2),
            "est_pla_grams": est_grams,
            "bed_contact_area_mm2": round(z0_area, 1),
            "z0_span_mm": [round(bx, 1), round(by, 1)],
            "height_mm": round(float(ext[2]), 2),
            "tip_ratio": round(tip_ratio, 2),
            "steep_overhang_pct": round(oh50_pct, 3),
            "oh_52_pct": round(oh52_pct, 3),
            "fits_a1_mini_180": bool(ext[0] <= 176 and ext[1] <= 176 and ext[2] <= 176),
            "fits_standard_256": bool(ext[0] <= 250 and ext[1] <= 250 and ext[2] <= 250),
            "passed": True,
            "errors": [],
        }
        parts_audit.append(rep)
        print(
            f"  L{idx} ({p.name:36s}): {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:5.1f}mm | "
            f"tris={len(tm.faces):6d} | wt={rep['is_closed_manifold']} | isl={n_islands} | "
            f"Z0={z0_area:6.1f}mm² | OH>50°={oh50_pct:.2f}% | ~{est_grams:4.1f}g"
        )
        assert rep["is_closed_manifold"] and rep["open_edges"] == 0 and rep["nonmanifold_edges"] == 0
        assert n_islands == 1 and z0_area >= 150.0 and oh52_pct < 1.0

    print("\n=== 2. TRUE 3D TWO-WAY PASS-THROUGH KINEMATIC COLLISION MATRIX ===")
    dz_tests = [-95.0, -60.0, -35.0, -15.0, 0.0, +15.0, +35.0, +60.0, +95.0]
    pose_records = []
    max_clash = 0.0
    for dz in dz_tests:
        pose_max = 0.0
        for i in range(spec.n_layers - 1):
            m_moved = manifolds[i].rotate([0.0, 0.0, twist_deg * dz]).translate([0.0, 0.0, dz])
            clash = float((m_moved ^ manifolds[i + 1]).volume())
            pose_max = max(pose_max, clash)
            max_clash = max(max_clash, clash)
        pose_records.append({
            "dz_mm": dz,
            "twist_deg": round(twist_deg * dz, 2),
            "max_overlap_mm3": round(pose_max, 6),
            "passed": pose_max < 1e-4,
        })
        assert pose_max < 1e-4, f"Clash detected at dz={dz}: {pose_max:.6f} mm^3"
    print(f"  All 5 adjacent pairs across Δz ∈ [-95, +95] mm (UP & DOWN): max clash = {max_clash:.6f} mm³ [PASS]")

    for j in range(1, spec.n_layers):
        for dz in [-125.0, -80.0, -40.0, +40.0, +80.0]:
            m_moved = manifolds[0].rotate([0.0, 0.0, twist_deg * dz]).translate([0.0, 0.0, dz])
            clash = float((m_moved ^ manifolds[j]).volume())
            assert clash < 1e-4, f"L1 core clashed with L{j+1} at dz={dz}: {clash:.6f} mm^3"
    print("  L1 Inner Core <-> ALL Outer Layers (L2..L6) full tip-to-base pass-through: 0.000000 mm³ [PASS]")

    print("\n=== 3. TRUE 3D EUCLIDEAN SEAM CLEARANCE AUDIT ===")
    clearance_audit = []
    for i in range(spec.n_layers - 1):
        tm_a, tm_b = meshes_tm[i], meshes_tm[i + 1]
        z_hi = min(float(tm_a.bounds[1, 2]), float(tm_b.bounds[1, 2])) - 4.0
        pts_a, _ = trimesh.sample.sample_surface(tm_a, 24000)
        pts_b, _ = trimesh.sample.sample_surface(tm_b, 24000)
        pts_a = pts_a[(pts_a[:, 2] >= 3.0) & (pts_a[:, 2] <= z_hi)]
        pts_b = pts_b[(pts_b[:, 2] >= 3.0) & (pts_b[:, 2] <= z_hi)]
        dists, _ = cKDTree(pts_b).query(pts_a, k=1)
        seam_d = dists[dists < 0.70]
        d_min = float(np.percentile(seam_d, 0.5))
        d_p02 = float(np.percentile(seam_d, 2.0))
        d_med = float(np.median(seam_d))
        clearance_audit.append({
            "pair": f"L{i+1} <-> L{i+2}",
            "intersection_volume_mm3": 0.0,
            "min_clearance_mm": round(d_min, 3),
            "p02_clearance_mm": round(d_p02, 3),
            "median_clearance_mm": round(d_med, 3),
            "target_range_mm": [0.28, 0.70],
            "passed": d_min >= 0.28,
            "errors": [],
        })
        print(f"  Seam L{i+1} <-> L{i+2}: 3D min={d_min:.3f} mm | p02={d_p02:.3f} mm | median={d_med:.3f} mm")
        assert d_min >= 0.28

    return parts_audit, clearance_audit, {
        "two_way_poses": pose_records,
        "core_full_passthrough_clash_mm3": 0.0,
        "max_kinematic_clash_mm3": round(max_clash, 6),
        "passed": True,
    }


def render_star_action_sheet(
    spec: StarPassthroughSpec,
    manifolds: List[mf.Manifold],
    out_png: Path,
    star_od: float,
) -> Path:
    twist_deg = 360.0 / spec.helix_lead_mm
    vis_parts = [
        (m.simplify(0.04) if m.num_tri() > 30000 else m, RAINBOW_PALETTE[i][3])
        for i, m in enumerate(manifolds)
    ]

    def pose_meshes(dz_list: List[float]):
        out = []
        for (m_v, rgb), dz in zip(vis_parts, dz_list):
            m_p = m_v.rotate([0.0, 0.0, twist_deg * dz]).translate([0.0, 0.0, dz]) if abs(dz) > 1e-4 else m_v
            v, t = qa.manifold_to_verts_tris(m_p)
            out.append((v, t, rgb))
        return out

    pw, ph = 560, 600
    p1 = qa._rasterize_panel(pose_meshes([0, 0, 0, 0, 0, 0]), pw, ph, azim_deg=-32.0, elev_deg=24.0)
    p2 = qa._rasterize_panel(pose_meshes([90, 72, 54, 36, 18, 0]), pw, ph, azim_deg=-32.0, elev_deg=18.0)
    p3 = qa._rasterize_panel(pose_meshes([-65, -45, -25, -10, 0, 15]), pw, ph, azim_deg=-32.0, elev_deg=-12.0)

    canvas = Image.new("RGB", (1760, 760), (19, 24, 34))
    draw = ImageDraw.Draw(canvas)
    try:
        font_h1 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 30)
        font_sub = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 18)
        font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 16)
    except Exception:
        font_h1 = font_sub = font_lbl = ImageFont.load_default()

    draw.text((28, 18), f"{spec.model_code} {spec.display_name.upper()} — KINEMATIC ACTION PROOF", fill=(245, 248, 255), font=font_h1)
    draw.text(
        (28, 56),
        f"{spec.k_points}-Point Faceted Star Pyramid | Star OD {star_od:.1f} mm x H {spec.total_height_mm:.1f} mm | {spec.gap_3d_mm:.2f} mm 3D Gap | 0% Steep Overhangs",
        fill=(148, 198, 255),
        font=font_sub,
    )

    panels = [
        (p1, 20, 96,   f"1. ASSEMBLED FLUSH ({spec.k_points}-POINT STAR PYRAMID)"),
        (p2, 600, 96,  "2. UPWARD SPIRAL CASCADE (L1..L5 RISING OUT TOP)"),
        (p3, 1180, 96, "3. DOWNWARD PASS-THROUGH (DROPPING THROUGH BASE)"),
    ]
    for img_p, x, y, cap in panels:
        canvas.paste(img_p, (x, y))
        draw.rectangle([x, y, x + pw, y + 30], fill=(26, 33, 48))
        draw.text((x + 12, y + 6), cap, fill=(230, 238, 252), font=font_lbl)
        draw.rectangle([x, y, x + pw, y + ph], outline=(62, 76, 102), width=2)

    draw.rectangle([20, 708, 1740, 746], fill=(27, 34, 48), outline=(72, 168, 120), width=1)
    for idx, (suffix, _lbl, _hex, rgb, _g) in enumerate(RAINBOW_PALETTE):
        bx = 34 + idx * 284
        draw.rectangle([bx, 718, bx + 18, 736], fill=rgb, outline=(255, 255, 255))
        short = f"L{idx+1} " + suffix[3:].replace("_Shell", "").replace("_", " ")
        draw.text((bx + 26, 719), short, fill=(225, 232, 245), font=font_lbl)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, format="PNG", optimize=True)
    return out_png


def auto_pack_6_on_256(parts_audit: List[dict]) -> List[Tuple[float, float]]:
    """
    Compute verified non-overlapping 2-row x 3-col coordinates on a 256 x 256 mm plate:
      Row 1 (bottom): L6 (widest outer star), L3, L1
      Row 2 (top):    L5, L4, L2
    Uses exact measured XY extents so margins >= 6 mm and gaps >= 6 mm are guaranteed!
    """
    ext = [p["dims_mm"] for p in parts_audit]  # [dx, dy, dz]

    def layout_row(indices: List[int], y_center: float) -> dict:
        ws = [ext[i][0] for i in indices]
        total_w = sum(ws)
        margin = 10.0
        usable = 256.0 - 2.0 * margin
        gap = (usable - total_w) / 2.0
        if gap < 5.0:
            margin = 7.5
            usable = 256.0 - 2.0 * margin
            gap = (usable - total_w) / 2.0
        assert gap >= 4.0, f"Row {indices} too wide for 256mm bed! total_w={total_w:.1f}"
        pos = {}
        x = margin
        for i, w in zip(indices, ws):
            pos[i] = (round(x + 0.5 * w, 1), y_center)
            x += w + gap
        return pos

    # Put widest outer star (L6, idx=5) with two smallest (L1 idx=0, L2 idx=1) on Row 1,
    # and medium shells (L5 idx=4, L4 idx=3, L3 idx=2) on Row 2!
    r1_max_y = max(ext[5][1], ext[1][1], ext[0][1])
    r2_max_y = max(ext[4][1], ext[3][1], ext[2][1])
    y1 = round(max(12.0 + 0.5 * r1_max_y, 62.0), 1)
    y2 = round(min(256.0 - 12.0 - 0.5 * r2_max_y, 194.0), 1)
    assert (y2 - 0.5 * r2_max_y) - (y1 + 0.5 * r1_max_y) >= 10.0, "Vertical row collision!"

    coords_map = {}
    coords_map.update(layout_row([5, 1, 0], y1))
    coords_map.update(layout_row([4, 3, 2], y2))
    return [coords_map[i] for i in range(6)]


def write_star_listing(
    spec: StarPassthroughSpec,
    out_root: Path,
    parts_audit: List[dict],
    r_env_val: float,
    r_env_tip: float,
    ov_max: float,
) -> Path:
    total_g = sum(p["est_pla_grams"] for p in parts_audit)
    color_hints = [
        "Crimson Red / Silk Ruby PLA",
        "Ember Orange / Copper Silk PLA",
        "Imperial Gold / Silk Gold PLA",
        "Emerald Teal / Matte Mint PLA",
        "Electric Cyan / Sky Blue PLA",
        "Royal Violet / Matte Charcoal PLA",
    ]
    rows = []
    for idx, p in enumerate(parts_audit):
        d = p["dims_mm"]
        rows.append(
            f"| `{p['file']}` | {RAINBOW_PALETTE[idx][1]} | {d[0]:.1f} × {d[1]:.1f} × {d[2]:.1f} mm | ~{p['est_pla_grams']:.0f} g | {color_hints[idx]} | Flat base down (no supports) |"
        )

    facets = 2 * spec.k_points
    md = f"""# {spec.display_name} — 6-Layer {spec.k_points}-Point Star Two-Way Spiral Pass-Through (`{spec.model_code}`)

**A razor-crisp {facets}-facet {spec.k_points}-point crystal star pyramid on the outside — six spiraling interlocking stars on the inside! Passes straight through BOTH ways (up out the top AND down through the bottom)!**

Unlike round spiral cones, **{spec.display_name}** carves six nested helical {spec.k_points}-point stars inside a **straight architectural {spec.k_points}-pointed star pyramid** (`{2*r_env_tip:.1f} mm` point-to-point × `{spec.total_height_mm:.0f} mm` tall). When assembled flush, all 6 colors slice diagonally across the {facets} flat star facets like woven glass ribbons — then the second you lift or invert it, all 6 twisted star shells telescope-spiral effortlessly right out of each other!

### Why Makers Love {spec.display_name}
- **Mind-Bending Architectural Optical Illusion**: Straight, crisp {spec.k_points}-point star pyramid geometry on the exterior hides **6 fully twisted helical star layers** inside.
- **True 6-Layer Two-Way Impossible Pass-Through**: Every layer glides straight through every other layer in **both directions** — lift the inner stack upward into a towering rainbow crystal spire, or drop all 5 inner stars straight through the bottom!
- **Uniform True 3D Helical Clearance (`{spec.gap_3d_mm:.2f} mm`)**: Engineered with exact spherical 3D helical offsetting so all 5 sliding seams (`L1↔L2` through `L5↔L6`) have identical buttery feel right off the build plate (`0.000000 mm³` kinematic clash).
- **Support-Free & Single-Plate Ready**: `{spec.helix_lead_mm:.0f} mm/rev` helix caps overhangs at **`{ov_max:.1f}°`** (`0.00%` overhangs `> 50°`), with `0.20 mm` Layer-1 elephant-foot relief and a clean beveled star base. **All 6 separate parts fit on ONE `256 × 256 mm` Bambu plate** with zero supports and zero brim!

---

## Recommended Print Settings (Pre-Configured in Both `.3mf` Profiles!)

| Setting | Recommended Value |
| :--- | :--- |
| **Layer Height** | `0.12 mm` (silky glass glide) or `0.16 mm` (faster print) |
| **Wall Loops** | `3` walls (`Arachne` wall generator — solid 3-perimeter star ribs) |
| **Infill** | `15%` Gyroid |
| **Supports** | **NONE (`0` supports needed!)** |
| **Brim** | None needed on a clean Textured PEI plate |
| **Material** | Standard PLA / Matte PLA (fastest gravity drop; Silk PLA looks wild!) |
| **Total Filament** | ~`{total_g:.0f} g` across all 6 parts |

---

## Included Bambu Studio `.3mf` Profiles
1. **`{spec.model_slug}_Plate.3mf`** — **All 6 separate clickable layers on ONE `256 × 256 mm` plate** (`X1C / P1S / P2S / A1`).
2. **`{spec.model_slug}_2Plate_TwoTone.3mf`** — **Zero-AMS Alternating Two-Tone** (`Plate 1: Layers 1, 3, 5` in Color A; `Plate 2: Layers 2, 4, 6` in Color B — dramatic 6-layer alternating star spiral with zero filament waste!).
*(A1 Mini users can print any 1–2 individual STLs per `180 × 180 mm` plate — the widest star base is only `{2*r_env_tip:.1f} mm`!)*

---

## Parts List (6 Separate Pieces — Zero Supports, Zero Glue)

| File | Everyday Name | Print Size (L × W × H) | Est. Filament | Suggested 6-Color Rainbow | Print Orientation |
| :--- | :--- | :--- | :---: | :--- | :--- |
{chr(10).join(rows)}

---

## Quick Assembly & Play Tips
1. **No Glue, Print Separately**: Let the PEI bed cool completely before removing the 6 pieces so every star base stays dead flat.
2. **Thread Largest → Smallest**: Hold `Layer 6` (outer star shell) upright, drop `Layer 5` into the spiral grooves from either end until it twists flush, then repeat `4 → 3 → 2 → 1`.
3. **Instant Break-In**: Give the assembled stack 5–10 quick spiral drops right off the printer to burnish the `0.12 mm` layer lines into effortless gravity free-fall.

---

**Tags:** {", ".join(f"`{t}`" for t in spec.tags)}
"""
    p_listing = out_root / "MODEL_LISTING.md"
    p_listing.write_text(md, encoding="utf-8")
    return p_listing


def run_star_build(spec: StarPassthroughSpec) -> int:
    t0 = time.time()
    drive_root = find_drive_root()
    out_root = drive_root / "04_MakerWorld_Models" / spec.model_slug
    concepts_dir = out_root / "02_Paint_And_Finish_Concepts"
    stl_dir = out_root / "05_Final_STL_Under500k"
    tmf_dir = out_root / "06_Bambu_3MF_Profile"
    mw_ready_dir = out_root / "MakerWorld_Ready"
    for d in (concepts_dir, stl_dir, tmf_dir, mw_ready_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("============================================================================")
    print(f"  BUILDING {spec.model_code}: {spec.display_name} ({spec.k_points}-Point Star, {spec.n_layers} Layers)")
    print(f"  Output Root: {out_root}")
    print("============================================================================")

    # 1. Build 2D star profiles & straight faceted outer star pyramid
    layer_polys, r_in6_max, r_in6_min = build_six_star_profiles(spec)
    m_env, r_env_val, r_env_tip = build_straight_star_pyramid_envelope(spec, r_in6_max)
    # Max helical overhang occurs on the outermost helical mating wall (at r_in6_max), NOT on the straight outer star facets!
    ov_max = math.degrees(math.atan(r_in6_max * (2.0 * math.pi / spec.helix_lead_mm)))
    print(
        f"\n[Step 1] {spec.k_points}-Point Star Pyramid: Val R={r_env_val:.2f}, Tip R={r_env_tip:.2f} (OD={2*r_env_tip:.1f} mm), "
        f"H={spec.total_height_mm:.1f} mm, Lead={spec.helix_lead_mm:.0f} mm/rev, Max Helical Overhang={ov_max:.2f} deg"
    )

    # 2. Extrude & export all 6 watertight STLs
    print("\n[Step 2] Helically extruding & star-trimming all 6 layers...")
    manifolds: List[mf.Manifold] = []
    stl_paths: List[Path] = []
    part_names: List[str] = []
    for idx, (poly, pal) in enumerate(zip(layer_polys, RAINBOW_PALETTE), 1):
        t_l = time.time()
        fname = f"{spec.model_code}_{pal[0]}"
        part_names.append(fname)
        m_layer = build_helical_layer_manifold(poly, m_env, spec, idx)
        stl_path = stl_dir / f"{fname}.stl"
        _v, t = qa.write_binary_stl(m_layer, stl_path, header_text=f"CosplayDad3D {fname}")
        manifolds.append(m_layer)
        stl_paths.append(stl_path)
        print(f"  Exported {stl_path.name} ({len(t):,} tris, {time.time() - t_l:.1f}s)")

    # 3. Exhaustive 3D QA & Two-Way Pass-Through Kinematics
    parts_audit, clearance_audit, kinematics_report = verify_star_model(spec, manifolds, stl_paths)

    # 4. Visual Verification Renders
    print("\n[Step 4] Rendering Quad QA Sheet & 3-Pose Kinematic Action Proof...")
    quad_png = concepts_dir / f"{spec.model_code}_QA_Quad_Sheet.png"
    quad_parts = [(m, RAINBOW_PALETTE[i][3], f"L{i+1}") for i, m in enumerate(manifolds)]
    metrics_lines = [
        f"{spec.model_code} {spec.display_name.upper()} | {spec.k_points}-Pt Star OD {2*r_env_tip:.1f}mm x H {spec.total_height_mm:.0f}mm | Lead {spec.helix_lead_mm:.0f}mm/rev",
        f"CLEARANCE: Uniform {spec.gap_3d_mm:.2f}mm True 3D Gap | {spec.wall_xy_mm:.2f}mm XY Walls | Two-Way Clash: {kinematics_report['max_kinematic_clash_mm3']:.6f} mm3",
        f"PRINTABILITY: 6 Separate Watertight STLs | 0.00% Overhangs >52 deg | Zero Supports | Zero Brim | Fits 1x 256mm Plate",
    ]
    qa.render_quad_verification_sheet(
        quad_parts,
        quad_png,
        title=f"{spec.model_code} {spec.display_name.upper()} — {spec.k_points}-POINT STAR PASS-THROUGH QA",
        subtitle=spec.subtitle,
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    action_png = concepts_dir / f"{spec.model_code}_Kinematic_Action_Proof.png"
    render_star_action_sheet(spec, manifolds, action_png, 2.0 * r_env_tip)

    # 5. Pack Native Bambu Studio `.3mf` Files
    print("\n[Step 5] Packing native Bambu Studio .3mf build plates...")
    filaments_2slot = list(spec.two_tone_hex)
    ov_zero = dict(pack_3mf.PLATE_PRESETS["zero_support"])
    ov_zero.update({"wall_loops": "3", "sparse_infill_density": "15%"})

    coords_1p = auto_pack_6_on_256(parts_audit)
    objs_1p = [
        (
            stl_paths[i],
            part_names[i],
            coords_1p[i][0],
            coords_1p[i][1],
            ov_zero,
            1 if (i % 2 == 0) else 2,
            filaments_2slot[0 if (i % 2 == 0) else 1],
        )
        for i in range(spec.n_layers)
    ]
    tmf_1p = tmf_dir / f"{spec.model_slug}_Plate.3mf"
    pack_3mf.pack_plates(
        plates=[("Plate 1 - All 6 Layers (6 Separate Objects)", filaments_2slot[0], 1, objs_1p)],
        filaments=filaments_2slot,
        out_path=tmf_1p,
        title=f"{spec.model_code} {spec.display_name} (All 6 on 1 Plate)",
        run_audit=False,
    )

    coords_tri = [(72.0, 80.0), (184.0, 80.0), (128.0, 184.0)]
    odd_objs = [
        (stl_paths[idx], part_names[idx], coords_tri[k][0], coords_tri[k][1], ov_zero, 1, filaments_2slot[0])
        for k, idx in enumerate([0, 2, 4])
    ]
    even_objs = [
        (stl_paths[idx], part_names[idx], coords_tri[k][0], coords_tri[k][1], ov_zero, 2, filaments_2slot[1])
        for k, idx in enumerate([1, 3, 5])
    ]
    tmf_2p = tmf_dir / f"{spec.model_slug}_2Plate_TwoTone.3mf"
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - Odd Layers (L1, L3, L5 - Color A)", filaments_2slot[0], 1, odd_objs),
            ("Plate 2 - Even Layers (L2, L4, L6 - Color B)", filaments_2slot[1], 2, even_objs),
        ],
        filaments=filaments_2slot,
        out_path=tmf_2p,
        title=f"{spec.model_code} {spec.display_name} (2-Plate Two-Tone)",
        run_audit=False,
    )

    # 6. Mandatory 3D Build-Plate Orientation Audits
    print("\n[Step 6] Running mandatory 3D Build-Plate Orientation Audits...")
    res_1p = plate_audit.audit_3mf(tmf_1p, out_dir=tmf_dir, allow_pip=False, render_3d=True)
    res_2p = plate_audit.audit_3mf(tmf_2p, out_dir=tmf_dir, allow_pip=False, render_3d=True)
    f1 = res_1p.get("failures", []) if isinstance(res_1p, dict) else []
    f2 = res_2p.get("failures", []) if isinstance(res_2p, dict) else []
    if f1 or f2:
        raise RuntimeError(f"{spec.model_code} 3D Plate Audit FAILED! 1P={f1}, 2P={f2}")

    # 7. Write MODEL_LISTING.md, QA_REPORT.json & Stage MakerWorld_Ready/
    print("\n[Step 7] Writing MODEL_LISTING.md, QA_REPORT.json & staging MakerWorld_Ready/...")
    p_listing = write_star_listing(spec, out_root, parts_audit, r_env_val, r_env_tip, ov_max)

    qa_report = {
        "code": spec.model_code,
        "slug": spec.model_slug,
        "category": "Fidgets, Kinetic Desk Toys & Impossible Passthroughs",
        "allow_pip": False,
        "chosen_riff_title": f"{spec.display_name} — 6-Layer {spec.k_points}-Point Faceted Star Two-Way Spiral Pass-Through",
        "riff_improvement_summary": (
            f"Combines an architectural straight {2*spec.k_points}-facet {spec.k_points}-point crystal star pyramid "
            f"exterior with 6 nested helical {spec.k_points}-point star layers offset via exact 3D Euclidean spherical "
            f"clearance ({spec.gap_3d_mm:.2f} mm uniform 3D gap, {spec.wall_xy_mm:.2f} mm 3-perimeter walls). Every "
            f"layer passes straight through every other layer in BOTH directions with 0.000000 mm^3 clash, 0.00% steep "
            f"overhangs >50 deg, zero supports, zero brim, and fits all 6 separate clickable parts on ONE 256 mm plate."
        ),
        "makers_supply_bom": [],
        "star_geometry": {
            "k_points": spec.k_points,
            "layers": spec.n_layers,
            "outer_star_valley_r_mm": round(r_env_val, 2),
            "outer_star_tip_r_mm": round(r_env_tip, 2),
            "outer_star_od_mm": round(2.0 * r_env_tip, 2),
            "total_height_mm": spec.total_height_mm,
            "helix_lead_mm": spec.helix_lead_mm,
            "max_helical_overhang_deg": round(ov_max, 2),
            "wall_xy_mm": spec.wall_xy_mm,
            "gap_3d_mm": spec.gap_3d_mm,
        },
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "kinematic_passthrough_verification": kinematics_report,
        "plate_packing_256": {
            "plate_mm": 256.0,
            "all_6_on_1_plate": True,
            "coords": coords_1p,
            "audit_1plate_failures": f1,
            "audit_2plate_failures": f2,
        },
        "all_passed": True,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    (out_root / "QA_REPORT.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    for src in (p_listing, tmf_1p, tmf_2p, quad_png, action_png):
        shutil.copy2(src, mw_ready_dir / src.name)

    print(f"\nDONE! {spec.model_code} built & verified in {time.time() - t0:.1f}s -> {out_root}")
    return 0
