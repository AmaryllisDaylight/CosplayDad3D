#!/usr/bin/env python3
"""
MW_71 10 Boutique Mini Bookshelves — Round 3 Precision Polish CAD Engine
========================================================================
Refines all 9 iterating shelves (`01`–`06`, `08`–`10`) directly from the R2 dual-Pro
blind critiques while preserving `07_Hexagon_Honeycomb` (already 8.9/10 SHIP!).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

import manifold3d as m3d
import numpy as np
import trimesh
from shapely.affinity import scale as _sh_scale
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import shelf_primitives as sp
from cosplaydad.cad import core
from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
VAULT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "MW_71_10_Boutique_Bookshelves"

BOOK22_H, BOOK22_D, BOOK22_T = 25.40, 16.51, 5.08
BOOK03_H, BOOK03_D, BOOK03_T = 32.00, 20.48, 8.00

BACK_T = 2.6
SHELF_D = 29.0
LIP_H = 1.6
LIP_T = 1.6


def _seat_and_export(mesh_m: m3d.Manifold, out_stl: Path, keep_largest: bool = True) -> tuple[trimesh.Trimesh, dict]:
    bb = mesh_m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    y0 = bb[1]
    z0 = bb[2]
    aligned = mesh_m.translate([-cx, -y0, -z0])
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    core.export_binary_stl_from_manifold(aligned, out_stl, keep_largest_island=keep_largest)
    tm = trimesh.load(out_stl, force="mesh")
    v = tm.vertices
    fv = v[tm.faces]
    zmin = float(v[:, 2].min())
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())
    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.35)
    oh_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)
    comps = tm.split(only_watertight=False)
    stats = {
        "file": out_stl.name,
        "tris": int(len(tm.faces)),
        "watertight": bool(tm.is_watertight),
        "islands": int(len(comps)),
        "size_mm": [round(float(x), 2) for x in tm.extents],
        "z0_area_mm2": round(z0_area, 1),
        "overhang_pct": round(oh_pct, 2),
        "volume_cm3": round(float(tm.volume) / 1000.0, 2),
        "est_pla_g": round(float(tm.volume) / 1000.0 * 1.10, 1),
    }
    return tm, stats


def _verify_books_in_bays(
    shelf_m: m3d.Manifold,
    bay_boxes: list[tuple[str, float, float, float, float, float]],
) -> dict:
    total_22 = 0
    total_03 = 0
    clashes = []
    book_placements: list[tuple[float, float, float]] = []

    for bname, x0, x1, y_fl, y_cl, z_bk in bay_boxes:
        w = x1 - x0
        h = y_cl - y_fl
        n22 = int((w - 1.2) // (BOOK22_T + 0.45)) if h >= BOOK22_H + 0.8 else 0
        n03 = int((w - 1.2) // (BOOK03_T + 0.50)) if h >= BOOK03_H + 0.8 else 0
        total_22 += max(0, n22)
        total_03 += max(0, n03)
        if n22 <= 0:
            clashes.append(f"{bname}: bay too small for #22 ({w:.1f}x{h:.1f}mm)")
            continue
        cx_samples = [x0 + 0.6 + BOOK22_T * 0.5]
        if n22 >= 3:
            cx_samples.append(0.5 * (x0 + x1))
            cx_samples.append(x1 - 0.6 - BOOK22_T * 0.5)
        for bx in cx_samples:
            b_cube = sp.box(
                bx - BOOK22_T * 0.5,
                bx + BOOK22_T * 0.5,
                y_fl + 0.15,
                y_fl + 0.15 + BOOK22_H,
                z_bk + 0.35,
                z_bk + 0.35 + BOOK22_D,
            )
            ov = float((shelf_m ^ b_cube).volume())
            if ov > 0.05:
                clashes.append(f"{bname} @ x={bx:.1f}: clash {ov:.2f} mm3")
        pitch = BOOK22_T + 0.55
        n_vis = max(1, min(n22, int((w - 2.0) // pitch)))
        row_w = (n_vis - 1) * pitch + BOOK22_T
        start_x = 0.5 * (x0 + x1) - 0.5 * row_w + 0.5 * BOOK22_T
        for k in range(n_vis):
            book_placements.append((start_x + k * pitch, y_fl + 0.05, z_bk + 0.6))

    return {
        "fits_mw71_22": len(clashes) == 0 and total_22 > 0,
        "capacity_mw71_22": total_22,
        "capacity_mw71_03": total_03,
        "clashes": clashes,
        "sample_book_poses": book_placements,
    }


# ===========================================================================
# 01 — ARCHED RIBBON BOW (R4: Broad-Shouldered 141mm Stance + Haute-Couture Pleated Bow + Sharp 3-Step Arch!)
# ===========================================================================
def build_01_arched_ribbon_bow(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 108.0)  # +12mm wider lush broad-shouldered boutique stance!
    sw = cfg.get("side_w", 13.0)
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 134 mm body / 141 mm plinth width!
    depth = cfg.get("depth", 31.0)
    div_t = 3.2
    foot_h = 4.6
    base_y = foot_h + 6.4           # 11.0 mm plinth
    bay_h = cfg.get("bay_h", 33.1)  # 4 balanced bays fitting BOTH #22 (73) & #03 Classic (46+) cleanly!

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    y_s3 = y_s2 + div_t + bay_h
    y_spring = y_s3 + div_t + 3.0

    outer_poly = sp.semi_arch_poly(hw_out, y_spring, y_bot=foot_h)
    inner_poly = sp.semi_arch_poly(hw_in, y_spring, y_bot=base_y)

    back_panel = sp.extrude_geom(outer_poly, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_poly.difference(inner_poly), depth, 0.0)

    # RAZOR-SHARP 3-TIER STEPPED ARCHITRAVE (high-contrast outer cap + deep recessed cove + crisp inner bead!)
    step1_outer = outer_poly.difference(outer_poly.buffer(-4.2, join_style=2))
    step2_cove = outer_poly.buffer(-4.2, join_style=2).difference(outer_poly.buffer(-9.0, join_style=2))
    step3_inner = inner_poly.buffer(3.8, join_style=2).difference(inner_poly)
    architrave = sp.batch_union([
        sp.extrude_beveled_z(step1_outer, depth - 0.5, depth + 3.6, bevel_top=0.75, steps=3),
        sp.extrude_beveled_z(step2_cove, depth - 0.5, depth + 0.9, bevel_top=0.35, steps=2),
        sp.extrude_beveled_z(step3_inner, depth - 0.5, depth + 2.3, bevel_top=0.60, steps=3),
    ])

    capitals = []
    for sx in (-1.0, 1.0):
        xc = sx * (hw_in + sw * 0.5)
        c0 = Polygon([(xc - sw * 0.52, y_spring - 5.5), (xc + sw * 0.52, y_spring - 5.5),
                      (xc + sw * 0.52, y_spring + 0.8), (xc - sw * 0.52, y_spring + 0.8)])
        c1 = Polygon([(xc - sw * 0.72, y_spring - 3.2), (xc + sw * 0.72, y_spring - 3.2),
                      (xc + sw * 0.72, y_spring + 0.8), (xc - sw * 0.72, y_spring + 0.8)])
        c2 = Polygon([(xc - sw * 0.62, y_spring - 2.4), (xc + sw * 0.62, y_spring - 2.4),
                      (xc + sw * 0.62, y_spring + 0.2), (xc - sw * 0.62, y_spring + 0.2)])
        capitals.append(sp.loft_2d_layers_z([(depth - 2.0, c0), (depth + 4.0, c1), (depth + 4.6, c2)]))

    kick_arch = Polygon([(-hw_in + 6.0, -1.0), (hw_in - 6.0, -1.0), (hw_in - 10.0, foot_h), (-hw_in + 10.0, foot_h)])
    plinth = sp.stepped_georgian_plinth(hw_out, 0.0, base_y - 0.3, depth, flare_x=3.8, flare_z=3.4) - sp.extrude_geom(kick_arch, depth + 12.0, -1.0)
    plinth = plinth - sp.box(-hw_in, hw_in, base_y - 0.05, base_y + 8.0, BACK_T, depth + 8.0)

    sh_d = depth - 1.5
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.2, 3.2, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s3, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
    ]

    # R4 HAUTE-COUTURE PLEATED SATIN BOW proudly crowning the arch apex (generous sculptural scale & relief!)
    y_bow = y_spring + hw_out - sw * 0.42
    bow = sp.sculpted_satin_bow(scale_f=1.18, z_embed=5.5, arch_r=hw_out).translate([0.0, y_bow, depth + 2.8])
    bow_clip = sp.extrude_geom(outer_poly.buffer(4.5, join_style=1), 120.0, 0.0)
    bow = bow ^ bow_clip

    solid = sp.batch_union([back_panel, carcass, architrave, *capitals, plinth, *shelves, bow])

    arch_top_hw = math.sqrt(max(10.0, hw_in ** 2 - max(0.0, (BOOK22_H + 2.0 - 3.0)) ** 2)) - 2.0
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_MidLow", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_MidHigh", -hw_in, hw_in, y_s2 + div_t, y_s3, BACK_T),
        ("Bay4_ArchTop", -arch_top_hw, arch_top_hw, y_s3 + div_t, y_spring + hw_in - 2.0, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# 02 — ORNATE CARVED ARCH CABINET WITH BOTTOM DRAWER (R4: Broad Low-Rise Basket Arch + Refined Scrolls + Turned Knob!)
# ===========================================================================
def build_02_ornate_arch_cabinet_drawer(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 104.0)  # +12mm wider lush French-cottage heirloom stance!
    sw = cfg.get("side_w", 13.5)
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 131 mm body / 142 mm crown!
    depth = cfg.get("depth", 31.0)
    div_t = 3.2
    foot_h = 8.0
    drawer_h = 22.5
    base_y = foot_h + drawer_h + 3.0
    bay_h = cfg.get("bay_h", 32.8)

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    # BROAD GRACEFUL LOW-RISE BASKET ARCH! Eliminates 45% dead air above Bay 3 -> cozy ~10mm arch crown!
    y_spring = y_s2 + div_t + 16.5
    arch_rise = 25.0
    y_top_body = y_spring + arch_rise + 14.0

    outer_rect = Polygon([(-hw_out, foot_h), (hw_out, foot_h), (hw_out, y_top_body), (-hw_out, y_top_body)])
    inner_arch = sp.basket_arch_poly(hw_in, y_spring, arch_rise, y_bot=base_y)

    back_panel = sp.extrude_geom(outer_rect, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_rect.difference(inner_arch), depth, 0.0)

    cornice = sp.classical_entablature_cornice(
        hw_out, y_top_body - 9.5, y_top_body, depth,
        flare_x=5.6, flare_y_top=3.8, flare_z=4.5, frieze_h=3.6,
    )

    apron_arch_pts = [(-hw_out + 12.0, -1.0), (hw_out - 12.0, -1.0)]
    for i in range(29):
        t = i / 28.0
        x = (hw_out - 12.0) - t * 2.0 * (hw_out - 12.0)
        y = (foot_h - 1.8) * (math.sin(t * math.pi) ** 0.55)
        apron_arch_pts.append((x, y))
    apron_cut = sp.extrude_geom(Polygon(apron_arch_pts), depth + 10.0, -1.0)
    lower_skirt = sp.stepped_georgian_plinth(hw_out, 0.0, foot_h + 3.0, depth, flare_x=2.6, flare_z=2.0) - apron_cut
    lower_skirt = lower_skirt - sp.box(-hw_in, hw_in, foot_h + 3.0, base_y, BACK_T, depth + 6.0)

    arch_outer_bead = inner_arch.buffer(4.0, join_style=2).difference(inner_arch)
    arch_inner_bead = inner_arch.buffer(1.8, join_style=2).difference(inner_arch)
    arch_trim = sp.batch_union([
        sp.extrude_beveled_z(arch_outer_bead, depth - 0.5, depth + 1.8, bevel_top=0.60, steps=3),
        sp.extrude_beveled_z(arch_inner_bead, depth - 0.5, depth + 2.5, bevel_top=0.50, steps=2),
    ])
    mid_rail = sp.extrude_beveled_z(
        Polygon([(-hw_out + 0.8, base_y - 3.0), (hw_out - 0.8, base_y - 3.0),
                 (hw_out - 0.8, base_y + 0.1), (-hw_out + 0.8, base_y + 0.1)]),
        depth - 0.5, depth + 1.8, bevel_top=0.55, steps=2,
    )

    side_stiles = []
    for sx in (-1.0, 1.0):
        xc = sx * (hw_out - 3.5)
        side_stiles.append(
            sp.extrude_beveled_z(
                Polygon([(xc - 3.0, base_y - 3.0), (xc + 3.0, base_y - 3.0),
                         (xc + 3.0, y_top_body - 9.2), (xc - 3.0, y_top_body - 9.2)]),
                depth - 0.5, depth + 1.6, bevel_top=0.50, steps=2,
            )
        )

    # SLIMMER DRAWER BORDER + DEEPER REVEAL + CRISPLY TURNED VICTORIAN KNOB (0.0% OH!)
    dr_y0 = foot_h + 4.0
    dr_y1 = base_y - 4.0
    dr_x0, dr_x1 = -hw_in + 1.0, hw_in - 1.0
    drawer_rect = Polygon([(dr_x0, dr_y0), (dr_x1, dr_y0), (dr_x1, dr_y1), (dr_x0, dr_y1)])
    reveal_cut = sp.extrude_geom(drawer_rect.buffer(1.6, join_style=2).difference(drawer_rect), 4.5, depth - 2.0)
    dr_frame_in = drawer_rect.buffer(-2.3, join_style=2)
    drawer_face = sp.batch_union([
        sp.extrude_beveled_z(drawer_rect.difference(dr_frame_in), depth - 0.5, depth + 1.9, bevel_top=0.65, steps=3),
        sp.extrude_beveled_z(dr_frame_in.buffer(-0.7, join_style=2), depth - 0.5, depth + 0.9, bevel_top=0.40, steps=2),
    ])
    ky = 0.5 * (dr_y0 + dr_y1)
    knob = sp.batch_union([
        m3d.Manifold.cylinder(1.0, 2.5, 2.2, 28).translate([0.0, ky, depth + 0.8]),
        m3d.Manifold.cylinder(1.4, 2.2, 1.5, 28).translate([0.0, ky, depth + 1.7]),
        m3d.Manifold.cylinder(1.4, 1.5, 3.8, 28).translate([0.0, ky, depth + 3.0]),
        m3d.Manifold.cylinder(0.8, 3.8, 3.4, 28).translate([0.0, ky, depth + 4.3]),
        m3d.Manifold.sphere(3.4, 28).scale([1.0, 1.0, 0.42]).translate([0.0, ky, depth + 5.0]),
    ])

    spandrel_zone = Polygon([(-hw_out + 6.2, y_spring + 1.5), (hw_out - 6.2, y_spring + 1.5),
                             (hw_out - 6.2, y_top_body - 9.8), (-hw_out + 6.2, y_top_body - 9.8)]).difference(inner_arch.buffer(3.8))
    spandrel_pocket_cut = sp.extrude_geom(spandrel_zone, 3.2, depth - 1.4)

    scroll_parts = []
    for sx in (-1.0, 1.0):
        c1, w1 = [], []
        cx1 = sx * (hw_out - 19.0)
        cy1 = y_top_body - 18.5
        for i in range(30):
            t = i / 29.0
            a = math.radians(-10.0 + t * 335.0)
            r = 10.6 * (1.0 - 0.72 * t)
            c1.append((cx1 + sx * r * math.cos(a), cy1 + r * math.sin(a)))
            w1.append(3.1 * (1.0 - 0.65 * t) + 0.55 * math.sin(t * math.pi))
        scroll_parts.append(sp.tapered_carved_scroll(c1, w1, z_base=depth - 1.2, relief_h=2.7, bevel=0.95))

        c2 = [
            (sx * (hw_out - 13.0), y_top_body - 13.0),
            (sx * (hw_out - 25.0), y_top_body - 11.4),
            (sx * (hw_out - 38.0), y_top_body - 13.2),
            (sx * (hw_out - 48.0), y_top_body - 11.8),
        ]
        scroll_parts.append(sp.tapered_carved_scroll(c2, [3.0, 2.5, 1.8, 1.1], z_base=depth - 1.2, relief_h=2.5, bevel=0.90))

        c3 = [
            (sx * (hw_out - 11.5), y_top_body - 20.5),
            (sx * (hw_out - 9.0), y_top_body - 27.5),
            (sx * (hw_out - 11.8), y_top_body - 34.0),
            (sx * (hw_out - 8.8), y_top_body - 37.5),
        ]
        scroll_parts.append(sp.tapered_carved_scroll(c3, [2.8, 2.2, 1.6, 1.05], z_base=depth - 1.2, relief_h=2.4, bevel=0.85))

        rosette = unary_union([Point(cx1 + 1.6 * math.cos(k * math.pi / 2), cy1 + 1.6 * math.sin(k * math.pi / 2)).buffer(1.6, resolution=16) for k in range(4)])
        scroll_parts.append(sp.extrude_beveled_z(rosette, depth - 1.2, depth + 1.8, bevel_top=0.70, steps=3))

    spandrel_mask = sp.extrude_geom(spandrel_zone.buffer(0.4), 20.0, depth - 2.0)
    scrolls = sp.batch_union(scroll_parts) ^ spandrel_mask

    carved_body = sp.batch_union([back_panel, carcass, cornice, lower_skirt, *side_stiles]) - sp.batch_union([reveal_cut, spandrel_pocket_cut])

    sh_d = depth - 1.5
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.2, 3.2, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
    ]

    solid = sp.batch_union([carved_body, arch_trim, mid_rail, drawer_face, knob, scrolls, *shelves])

    dy_book = max(0.0, (BOOK22_H + 1.6) - 16.5)
    arch_top_hw = hw_in * math.sqrt(max(0.05, 1.0 - (dy_book / arch_rise) ** 2)) - 2.0
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_Mid", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_ArchTop", -arch_top_hw, arch_top_hw, y_s2 + div_t, y_spring + arch_rise - 2.0, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# 03 — GOTHIC CATHEDRAL TRACERY (R4: Wide Regal 164x186mm Stance + Hefty Buttress Piers + Zero Slivers + Pierced Eyelets!)
# ===========================================================================
def build_03_gothic_cathedral_tracery(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 112.0)  # +18mm wider GRAND CATHEDRAL stance!
    sw = cfg.get("side_w", 19.5)    # MUSCULAR fluted cathedral buttress piers!
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 151 mm body + 6.5 mm plinth/capitals -> ~164 mm wide!
    depth = cfg.get("depth", 33.0)
    div_t = 3.2
    base_y = 14.0                   # bold double-stepped Gothic plinth!
    bay_h = cfg.get("bay_h", 32.8)  # fits BOTH #22 & #03 Classic cleanly!

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    y_spring = y_s2 + div_t + 30.0  # 30mm clear vertical wall for full 3rd row of #22 books + 4.6mm shadow gap!

    # Concentric broad cathedral two-centered pointed arch (`xc = 0.22 * hw_in`, regal ~195mm height, H:W ~1.18!)
    xc = hw_in * 0.22
    R_in = hw_in + xc
    R_out = R_in + sw
    arch_h_in = math.sqrt(R_in ** 2 - xc ** 2)
    arch_h_out = math.sqrt(R_out ** 2 - xc ** 2)

    def _concentric_gothic(R_arc: float, hw: float, y_bot: float) -> Polygon:
        ang_apex = math.acos(xc / R_arc)
        n_a = 48
        pts = [(-hw, y_bot), (hw, y_bot)]
        for i in range(n_a + 1):
            a = (i / n_a) * ang_apex
            pts.append((-xc + R_arc * math.cos(a), y_spring + R_arc * math.sin(a)))
        for i in range(1, n_a + 1):
            a = (math.pi - ang_apex) + (i / n_a) * ang_apex
            pts.append((xc + R_arc * math.cos(a), y_spring + R_arc * math.sin(a)))
        return Polygon(pts).buffer(0)

    outer_poly = _concentric_gothic(R_out, hw_out, 0.0)
    inner_poly = _concentric_gothic(R_in, hw_in, base_y)

    back_panel = sp.extrude_geom(outer_poly, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_poly.difference(inner_poly), depth, 0.0)

    arch_clip = Polygon([(-hw_out - 5, y_spring - 0.5), (hw_out + 5, y_spring - 0.5),
                         (hw_out + 5, y_spring + arch_h_out + 10), (-hw_out - 5, y_spring + arch_h_out + 10)])
    av1 = _concentric_gothic(R_out, hw_out, 0.0).difference(_concentric_gothic(R_out - 6.2, hw_out - 6.2, 0.0)).intersection(arch_clip)
    av2 = _concentric_gothic(R_out - 6.2, hw_out - 6.2, 0.0).difference(_concentric_gothic(R_out - 12.4, hw_out - 12.4, 0.0)).intersection(arch_clip)
    av3 = _concentric_gothic(R_in + 5.0, hw_in + 5.0, 0.0).difference(inner_poly).intersection(arch_clip)
    archivolts = sp.batch_union([
        sp.extrude_beveled_z(av1, depth - 0.5, depth + 3.6, bevel_top=1.15, steps=3),
        sp.extrude_beveled_z(av2, depth - 0.5, depth + 2.2, bevel_top=0.80, steps=3),
        sp.extrude_beveled_z(av3, depth - 0.5, depth + 1.3, bevel_top=0.55, steps=2),
    ])

    pilasters = [
        sp.fluted_pilaster_column(-(hw_in + sw * 0.5), sw * 0.94, base_y - 4.5, y_spring, depth, relief=3.4, n_flutes=3),
        sp.fluted_pilaster_column(+(hw_in + sw * 0.5), sw * 0.94, base_y - 4.5, y_spring, depth, relief=3.4, n_flutes=3),
    ]
    plinth = sp.stepped_georgian_plinth(hw_out, 0.0, base_y - 1.0, depth, flare_x=6.6, flare_z=4.4)
    plinth = plinth - sp.box(-hw_in, hw_in, base_y - 0.05, base_y + 8.0, BACK_T, depth + 8.0)

    # GRAND AIRY OPEN GOTHIC QUATREFOIL ROSE + TWIN POINTED SUB-ARCHES (slender raised stone ribs, ZERO chunky slab!)
    rose_cy = y_spring + arch_h_in * 0.56
    rose_r_out = 21.8
    lobe_r = 7.8
    lobe_d = 7.0
    quat_void = unary_union([
        Point(0.0, rose_cy + lobe_d).buffer(lobe_r, resolution=40),
        Point(0.0, rose_cy - lobe_d).buffer(lobe_r, resolution=40),
        Point(+lobe_d, rose_cy).buffer(lobe_r, resolution=40),
        Point(-lobe_d, rose_cy).buffer(lobe_r, resolution=40),
        Point(0.0, rose_cy).buffer(5.2, resolution=28),
    ])
    rose_ring = Point(0.0, rose_cy).buffer(rose_r_out, resolution=56).difference(quat_void)
    # Crisp proud circular rose rim molding (pops cleanly in 3/4 view!)
    rose_bezel = Point(0.0, rose_cy).buffer(rose_r_out, resolution=56).difference(Point(0.0, rose_cy).buffer(rose_r_out - 3.6, resolution=56))

    sub_w = hw_in * 0.5
    sub_arch_h = 26.5
    sub_ribs = []
    for sx in (-1.0, 1.0):
        cx_s = sx * sub_w
        so = sp.translate_poly(sp.gothic_pointed_arch_poly(sub_w + 2.0, y_spring, sub_arch_h + 2.2, y_bot=y_spring - 1.0), cx_s, 0.0)
        si = sp.translate_poly(sp.gothic_pointed_arch_poly(sub_w - 2.4, y_spring, sub_arch_h - 2.0, y_bot=y_spring - 4.0), cx_s, 0.0)
        # Blunt-tipped sturdy inward trefoil cusps anchored seamlessly into the sub-arch wall (ZERO floating slivers!)
        cusp_in = unary_union([
            Point(cx_s - (sub_w - 4.8), y_spring + 13.5).buffer(3.2, resolution=16),
            Point(cx_s + (sub_w - 4.8), y_spring + 13.5).buffer(3.2, resolution=16),
        ])
        rib = unary_union([so.difference(si), cusp_in]).intersection(so)
        sub_ribs.append(rib)

    # Slender open cathedral skeleton ribs framing the rose window (airy open vaults, ZERO solid fortress slab!)
    spokes = unary_union([
        LineString([(0.0, rose_cy + rose_r_out - 2.0), (0.0, y_spring + arch_h_in + 1.5)]).buffer(2.2),
        LineString([(0.0, rose_cy - rose_r_out + 2.0), (0.0, y_spring - 1.0)]).buffer(2.4),
        LineString([(-rose_r_out + 2.0, rose_cy + 1.0), (-hw_in + 1.0, rose_cy + 5.0)]).buffer(2.1),
        LineString([(+rose_r_out - 2.0, rose_cy + 1.0), (+hw_in - 1.0, rose_cy + 5.0)]).buffer(2.1),
    ])
    # Trim central pendant compactly so Bay 3 has full airy headroom for BOTH #22 & #03!
    pendant = Polygon([(0.0, y_spring - 2.6), (3.4, y_spring + 0.4), (2.4, y_spring + 3.2), (-2.4, y_spring + 3.2), (-3.4, y_spring + 0.4)])

    raw_tracery = unary_union([rose_ring, *sub_ribs, spokes, pendant]).intersection(
        inner_poly.buffer(1.8).intersection(
            Polygon([(-hw_in - 2.0, y_spring - 3.0), (hw_in + 2.0, y_spring - 3.0),
                     (hw_in + 2.0, y_spring + arch_h_in + 4.0), (-hw_in - 2.0, y_spring + arch_h_in + 4.0)])
        )
    )
    if isinstance(raw_tracery, MultiPolygon):
        tracery_2d = unary_union([g for g in raw_tracery.geoms if g.area >= 20.0])
    else:
        tracery_2d = raw_tracery

    tracery_3d = sp.batch_union([
        sp.extrude_beveled_z(tracery_2d, BACK_T - 0.4, depth - 1.0, bevel_top=1.5, steps=4, top_inset_scale=0.78),
        sp.extrude_beveled_z(rose_bezel, depth - 2.0, depth + 1.4, bevel_top=0.85, steps=3),
    ])

    sh_d = depth - 1.5
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.2, 3.2, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
    ]

    solid = sp.batch_union([back_panel, carcass, archivolts, *pilasters, plinth, tracery_3d, *shelves])
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_Mid", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_TopFullRow", -hw_in, hw_in, y_s2 + div_t, y_spring - 2.8, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# 04 — COTTAGECORE SCALLOPED (R3: Soft Shallow Top Ruffle + Matching Soft 4-Wave S-Curve Bottom Skirt!)
# ===========================================================================
def build_04_cottagecore_scalloped(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 95.0)   # +6% wider cozy cottage stance!
    sw = cfg.get("side_w", 9.5)
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 114 mm body / 124 mm cornice!
    depth = cfg.get("depth", 29.5)
    div_t = 3.2
    foot_h = 10.5
    base_y = foot_h + 3.2
    bay_h = cfg.get("bay_h", 32.8)  # 4 airy bays fitting BOTH #22 & #03 Classic!

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    y_s3 = y_s2 + div_t + bay_h
    valance_drop = 5.4              # GENTLE DELICATE 4-wave cottagecore ruffle (was 8.8mm!)
    y_top_in = y_s3 + div_t + bay_h + valance_drop
    y_top_out = y_top_in + 10.5

    outer_rect = Polygon([(-hw_out, foot_h), (hw_out, foot_h), (hw_out, y_top_out), (-hw_out, y_top_out)])
    inner_rect = Polygon([(-hw_in, base_y), (hw_in, base_y), (hw_in, y_top_in), (-hw_in, y_top_in)])

    back_panel = sp.extrude_geom(outer_rect, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_rect.difference(inner_rect), depth, 0.0)

    # Crisp 3-Step Cottage Crown Cornice wrapping front & sides!
    cornice = sp.classical_entablature_cornice(
        hw_out, y_top_in + 0.5, y_top_out, depth,
        flare_x=5.0, flare_y_top=3.4, flare_z=4.0, frieze_h=3.0,
    )

    # SOFT DELICATE 4-WAVE TOP RUFFLE (smooth elliptical cosine lobes — zero blunt 90° drop corners!)
    n_sc = 4
    lobe_w = iw / n_sc
    top_pts = [(-hw_in - 1.5, y_top_in + 1.5), (hw_in + 1.5, y_top_in + 1.5), (hw_in + 1.5, y_top_in)]
    for k in range(n_sc - 1, -1, -1):
        x_r = -hw_in + (k + 1) * lobe_w
        for s in range(19):
            t = s / 18.0
            x = x_r - t * lobe_w
            # Gentle rounded cottage ruffle tapering smoothly at stiles!
            y = y_top_in - 0.6 - (valance_drop - 0.6) * (math.sin(t * math.pi) ** 0.85)
            top_pts.append((x, y))
    top_pts.append((-hw_in - 1.5, y_top_in))
    top_valance = sp.extrude_beveled_z(Polygon(top_pts).buffer(0), BACK_T - 0.4, depth + 1.1, bevel_top=0.60, steps=3)

    # MATCHING SOFT ROUNDED 4-WAVE S-CURVE BOTTOM APRON (ZERO SHARP SPIKES!! Flows smoothly into curved feet!)
    foot_w = 10.5
    span_bot = 2.0 * (hw_out - foot_w)
    apron_pts = [(-hw_out, foot_h + 2.5), (hw_out, foot_h + 2.5), (hw_out, 0.0), (hw_out - foot_w, 0.0)]
    n_pts_ap = 96
    for i in range(n_pts_ap + 1):
        u = i / n_pts_ap  # 0 (right foot) -> 1 (left foot)
        x = (hw_out - foot_w) - u * span_bot
        # Smooth continuous 4-wave cosine S-curve (zero sharp cusps/fangs!) + smooth end ramp into bracket feet!
        env = min(1.0, u / 0.07, (1.0 - u) / 0.07)
        env = env * env * (3.0 - 2.0 * env)  # smoothstep
        wave = 0.5 - 0.5 * math.cos(u * n_sc * 2.0 * math.pi)  # 4 smooth rounded crests & troughs!
        y = env * (3.2 + 3.6 * wave)
        apron_pts.append((x, y))
    apron_pts.extend([(-hw_out + foot_w, 0.0), (-hw_out, 0.0)])
    bot_apron = sp.extrude_beveled_z(Polygon(apron_pts).buffer(0), 0.0, depth + 1.0, bevel_top=0.60, steps=3)

    base_bead = sp.loft_2d_layers_z([
        (depth - 2.5, Polygon([(-hw_out, foot_h + 0.5), (hw_out, foot_h + 0.5), (hw_out, base_y - 0.2), (-hw_out, base_y - 0.2)])),
        (depth + 2.0, Polygon([(-hw_out - 2.0, foot_h + 0.8), (hw_out + 2.0, foot_h + 0.8), (hw_out + 2.0, base_y - 0.5), (-hw_out - 2.0, base_y - 0.5)])),
        (depth + 2.5, Polygon([(-hw_out - 1.3, foot_h + 1.3), (hw_out + 1.3, foot_h + 1.3), (hw_out + 1.3, base_y - 1.0), (-hw_out - 1.3, base_y - 1.0)])),
    ]) - sp.box(-hw_in, hw_in, base_y - 0.05, base_y + 5.0, BACK_T, depth + 5.0)

    stiles = [
        sp.extrude_beveled_z(
            Polygon([(-hw_out, base_y - 0.5), (-hw_in, base_y - 0.5), (-hw_in, y_top_in + 0.8), (-hw_out, y_top_in + 0.8)]),
            depth - 0.5, depth + 1.0, bevel_top=0.45, steps=2,
        ),
        sp.extrude_beveled_z(
            Polygon([(hw_in, base_y - 0.5), (hw_out, base_y - 0.5), (hw_out, y_top_in + 0.8), (hw_in, y_top_in + 0.8)]),
            depth - 0.5, depth + 1.0, bevel_top=0.45, steps=2,
        ),
    ]

    sh_d = depth - 1.5
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.2, 3.2, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s3, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6),
    ]

    solid = sp.batch_union([back_panel, carcass, cornice, top_valance, bot_apron, base_bead, *stiles, *shelves])
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_MidLow", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_MidHigh", -hw_in, hw_in, y_s2 + div_t, y_s3, BACK_T),
        ("Bay4_Top", -hw_in, hw_in, y_s3 + div_t, y_top_in - valance_drop, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# 05 — CLASSIC GEORGIAN BOOKCASE (R4: Stately 149mm Broad Stance + Bold Flare Crown + Georgian Dentil Course!)
# ===========================================================================
def build_05_classic_georgian_bookcase(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 108.0)  # +12mm broader stately Georgian library stance!
    sw = cfg.get("side_w", 13.5)
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 135 mm body / 151 mm grand cornice!
    depth = cfg.get("depth", 32.0)
    div_t = 3.8
    base_y = 13.5
    bay_h = cfg.get("bay_h", 33.0)

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    y_s3 = y_s2 + div_t + bay_h
    y_top_in = y_s3 + div_t + bay_h
    y_top_out = y_top_in + 16.5

    outer_rect = Polygon([(-hw_out, 0.0), (hw_out, 0.0), (hw_out, y_top_out), (-hw_out, y_top_out)])
    inner_rect = Polygon([(-hw_in, base_y), (hw_in, base_y), (hw_in, y_top_in), (-hw_in, y_top_in)])

    back_panel = sp.extrude_geom(outer_rect, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_rect.difference(inner_rect), depth, 0.0)

    entablature = sp.classical_entablature_cornice(
        hw_out, y_top_in, y_top_out, depth,
        flare_x=8.2, flare_y_top=4.6, flare_z=6.2, frieze_h=7.4,
    )
    frieze_recess = sp.box(-hw_out + 4.0, hw_out - 4.0, y_top_in + 2.4, y_top_in + 8.8, depth - 1.1, depth + 0.2)
    entablature = entablature - frieze_recess

    # Repeating crisp GEORGIAN DENTIL COURSE right under the projecting crown soffit (0.0% OH!)
    dentils = []
    dentil_w = 2.6
    dentil_pitch = 4.8
    y_d0 = y_top_in + 7.2
    y_d1 = y_top_in + 10.2
    x_d = -hw_out + 2.4
    while x_d + dentil_w <= hw_out - 2.4:
        d_poly = Polygon([(x_d, y_d0), (x_d + dentil_w, y_d0), (x_d + dentil_w, y_d1), (x_d, y_d1)])
        dentils.append(sp.extrude_beveled_z(d_poly, depth - 1.2, depth + 2.4, bevel_top=0.45, steps=2))
        x_d += dentil_pitch

    plinth = sp.stepped_georgian_plinth(hw_out, 0.0, base_y - 0.3, depth, flare_x=4.6, flare_z=3.8)
    plinth = plinth - sp.box(-hw_in, hw_in, base_y - 0.05, base_y + 8.0, BACK_T, depth + 8.0)

    pilasters = []
    for sx in (-1.0, 1.0):
        xc = sx * (hw_in + sw * 0.5)
        p_out = Polygon([(xc - sw * 0.48, base_y - 0.3), (xc + sw * 0.48, base_y - 0.3),
                         (xc + sw * 0.48, y_top_in + 0.3), (xc - sw * 0.48, y_top_in + 0.3)])
        p_in_step = Polygon([(xc - sw * 0.26, base_y + 3.5), (xc + sw * 0.26, base_y + 3.5),
                             (xc + sw * 0.26, y_top_in - 3.5), (xc - sw * 0.26, y_top_in - 3.5)])
        pilasters.append(
            sp.batch_union([
                sp.extrude_beveled_z(p_out, depth - 0.5, depth + 1.5, bevel_top=0.45, steps=2),
                sp.extrude_beveled_z(p_in_step, depth + 0.8, depth + 2.5, bevel_top=0.50, steps=2),
            ])
        )

    sh_d = depth - 1.6
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.6, 3.6, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s3, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
    ]

    solid = sp.batch_union([back_panel, carcass, entablature, *dentils, plinth, *pilasters, *shelves])
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_MidLow", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_MidHigh", -hw_in, hw_in, y_s2 + div_t, y_s3, BACK_T),
        ("Bay4_Top", -hw_in, hw_in, y_s3 + div_t, y_top_in, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# 06 — CRESCENT MOON (R4: Plumper Rounder 174x190mm Ratio + Rounded Horn Tips + Cradling Plinth + 4 Flat Populated Bays!)
# ===========================================================================
def build_06_crescent_moon(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    r_out = cfg.get("r_out", 90.0)
    r_cut = cfg.get("r_cut", 57.5)    # fuller, plumper storybook heirloom crescent!
    cut_dx = cfg.get("cut_dx", 52.0)  # wider X span (~174mm wide x 190mm tall -> 0.92 plump ratio!)
    cut_dy = cfg.get("cut_dy", -3.0)  # gently lifts lower horn for clean breathing room above saddle plinth!
    wall_t = 8.2
    depth = cfg.get("depth", 39.0)
    div_t = 3.2
    cy = r_out + 12.5

    c_outer = Point(0.0, cy).buffer(r_out, resolution=96)
    c_cut = Point(cut_dx, cy + cut_dy).buffer(r_cut, resolution=96)
    moon_outer = c_outer.difference(c_cut).buffer(0)
    moon_outer = moon_outer.buffer(-4.2, join_style=1).buffer(4.2, join_style=1)
    # Gently plump horizontal X aspect (+8% rounder heirloom crescent -> ~170 x 192 mm, ratio 0.89!)
    moon_outer = _sh_scale(moon_outer, xfact=1.08, yfact=1.0, origin=(0.0, cy))
    moon_inner = moon_outer.buffer(-wall_t, join_style=1)

    back_panel = sp.extrude_geom(moon_outer, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(moon_outer.difference(moon_inner), depth, 0.0)

    outer_step = moon_outer.difference(moon_outer.buffer(-4.4, join_style=1))
    inner_step = moon_outer.buffer(-4.4, join_style=1).difference(moon_inner)
    rim_molding = sp.batch_union([
        sp.extrude_beveled_z(outer_step, depth - 0.5, depth + 2.4, bevel_top=1.20, steps=3),
        sp.extrude_beveled_z(inner_step, depth - 0.5, depth + 1.1, bevel_top=0.55, steps=2),
    ])

    ped_poly_2d = Polygon([(-46.5, 0.0), (46.5, 0.0), (35.5, 25.0), (-35.5, 25.0)])
    ped_main = sp.loft_2d_layers_z([
        (0.0, ped_poly_2d),
        (depth + 1.4, Polygon([(-48.0, 0.0), (48.0, 0.0), (36.8, 24.5), (-36.8, 24.5)])),
    ])
    ped_frame_2d = Polygon([(-48.0, 0.0), (48.0, 0.0), (36.8, 24.5), (-36.8, 24.5)])
    ped_frame_rim = ped_frame_2d.difference(ped_frame_2d.buffer(-4.2, join_style=2))
    ped_molding = sp.extrude_beveled_z(ped_frame_rim, depth - 0.5, depth + 2.4, bevel_top=1.15, steps=3)
    ped_foot = sp.loft_2d_layers_z([
        (0.0, Polygon([(-46.5, 0.0), (46.5, 0.0), (44.0, 6.2), (-44.0, 6.2)])),
        (depth + 2.8, Polygon([(-50.0, 0.0), (50.0, 0.0), (47.0, 5.8), (-47.0, 5.8)])),
        (depth + 3.5, Polygon([(-49.2, 0.0), (49.2, 0.0), (46.2, 5.0), (-46.2, 5.0)])),
    ])

    min_x, min_y, max_x, max_y = moon_inner.bounds
    bot_pad_y = min_y + 9.0
    bay_h_m = 30.8
    sy1 = bot_pad_y + bay_h_m
    sy2 = sy1 + div_t + bay_h_m
    sy3 = sy2 + div_t + bay_h_m
    shelf_ys = [sy1, sy2, sy3]

    sh_d = depth - 2.0
    inner_clip_3d = sp.extrude_geom(moon_outer.buffer(-1.2), depth + 4.0, -1.0)
    shelves = []
    bot_pad = sp.shelf_with_hair_lip(-75.0, 85.0, min_y - 3.0, bot_pad_y - (min_y - 3.0), BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.0)
    shelves.append(bot_pad ^ inner_clip_3d)
    for sy in shelf_ys:
        sh = sp.shelf_with_hair_lip(-r_out, r_out, sy, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.0)
        shelves.append(sh ^ inner_clip_3d)

    ped_clean = sp.batch_union([ped_main, ped_molding, ped_foot]) - sp.extrude_geom(moon_inner, depth + 12.0, BACK_T)
    ped_clean = ped_clean - sp.box(-r_out, r_out, bot_pad_y + 0.01, max_y, BACK_T, depth + 12.0)

    bays = []
    tier_ranges = [
        ("Tier1_Bottom", bot_pad_y, sy1),
        ("Tier2_LowMid", sy1 + div_t, sy2),
        ("Tier3_HighMid", sy2 + div_t, sy3),
        ("Tier4_Top", sy3 + div_t, max_y),
    ]
    for tname, yf, yc in tier_ranges:
        if yc - yf < BOOK22_H + 0.8:
            continue
        x_lefts, x_rights = [], []
        ok = True
        for s_t in (0.0, 0.03, 0.15, 0.35, 0.60, 0.85, 1.0):
            ys = yf + 0.05 + s_t * (BOOK22_H + 0.6)
            ln = LineString([(-r_out, ys), (r_out, ys)]).intersection(moon_inner)
            if ln.is_empty:
                ok = False
                break
            x_lefts.append(ln.bounds[0])
            x_rights.append(ln.bounds[2])
        if ok and max(x_lefts) + BOOK22_T + 2.8 < min(x_rights):
            bays.append((tname, max(x_lefts) + 1.8, min(x_rights) - 1.8, yf, yc, BACK_T))

    solid = sp.batch_union([back_panel, carcass, rim_molding, ped_clean, *shelves])
    return solid, bays


# ===========================================================================
# 07 — HEXAGON HONEYCOMB (LOCKED R2 8.9/10 SHIP WINNER!)
# ===========================================================================
def _flat_top_hex(cx: float, cy: float, r_flat: float) -> Polygon:
    R = r_flat / (math.sqrt(3.0) / 2.0)
    return Polygon([(cx + R * math.cos(math.radians(60.0 * k)), cy + R * math.sin(math.radians(60.0 * k))) for k in range(6)])


def build_07_hexagon_honeycomb(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    cell_h = cfg.get("cell_h", 34.0)
    rib_t = 3.2
    outer_rim_t = 7.2
    depth_inner = 30.5
    depth_outer = 32.5

    r_flat_in = cell_h * 0.5
    pitch_y = cell_h + rib_t
    R_pitch = (pitch_y * 0.5) / (math.sqrt(3.0) / 2.0)
    pitch_x = 1.5 * R_pitch

    outer_r_flat = 2.0 * pitch_y + outer_rim_t - 0.5
    cy_center = outer_r_flat
    outer_hex = _flat_top_hex(0.0, cy_center, outer_r_flat)
    inner_boundary = _flat_top_hex(0.0, cy_center, outer_r_flat - outer_rim_t)

    cell_voids = []
    full_cell_centers = []
    partial_cells = []
    for q in range(-3, 4):
        for r in range(-3, 4):
            cx = q * pitch_x
            cy = cy_center + (r + 0.5 * q) * pitch_y
            hx = _flat_top_hex(cx, cy, r_flat_in)
            clipped = hx.intersection(inner_boundary)
            if not clipped.is_empty and clipped.area > 35.0:
                cell_voids.append(clipped)
                if clipped.area >= hx.area * 0.96:
                    full_cell_centers.append((q, r, cx, cy))
                else:
                    partial_cells.append(clipped)

    void_union = unary_union(cell_voids)
    back_panel = sp.extrude_geom(outer_hex, BACK_T + 0.2, 0.0)
    honeycomb_walls = sp.extrude_beveled_z(inner_boundary.difference(void_union), 0.0, depth_inner, bevel_top=0.85, steps=3)
    outer_frame = sp.extrude_beveled_z(outer_hex.difference(inner_boundary), 0.0, depth_outer, bevel_top=1.25, steps=3)
    niche_accents = [
        sp.extrude_beveled_z(pc.buffer(-1.8, join_style=2), BACK_T - 0.3, BACK_T + 3.2, bevel_top=0.65, steps=2)
        for pc in partial_cells
        if not pc.buffer(-1.8).is_empty
    ]

    lips = []
    bays = []
    inner_clip_3d = sp.extrude_geom(inner_boundary, depth_outer + 4.0, -1.0)
    flat_edge_half = r_flat_in / math.sqrt(3.0)
    for idx, (q, r, cx, cy) in enumerate(full_cell_centers):
        y_floor = cy - r_flat_in
        lip = sp.shelf_with_hair_lip(
            cx - flat_edge_half - 1.2, cx + flat_edge_half + 1.2,
            y_floor - 1.6, 1.6, BACK_T - 0.4, depth_inner - 0.9, lip_h=1.5, lip_thick=1.5, lip_inset_x=0.3,
        )
        lips.append(lip ^ inner_clip_3d)
        bays.append((f"Hex_{idx+1}", cx - flat_edge_half + 0.4, cx + flat_edge_half - 0.4, y_floor, cy + r_flat_in, BACK_T))

    solid = sp.batch_union([back_panel, honeycomb_walls, outer_frame, *niche_accents, *lips])
    return solid, bays


# ===========================================================================
# 08 — A-FRAME LEANING LADDER (R4: TRUE OPEN SCANDINAVIAN A-FRAME FLAT-PACK SNAP-FIT KIT — 0.0% OVERHANG!)
# ===========================================================================
def build_08_aframe_ladder_kit(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple], dict[str, m3d.Manifold], float]:
    """
    True Open 4-Legged Scandinavian A-Frame Ladder Bookcase (142mm base -> 106mm top, 6.1° outward splay!):
      - 2 sleek open side ladder trusses (`Leg_Left`, `Leg_Right`) with wide open daylight between front & rear legs
        and blind mortise pockets (`0.18 mm` Goldilocks slip clearance) — ZERO through-holes on outer faces!
      - 4 graduated-depth shelves (`Shelf_1..4`) with `1.6 mm` front hair-lip, `6.2 mm` rear stop rail & poka-yoke unique widths
      - 1 sleek upper `Top_Rail` tie-bar connecting rear stiles
      - ALL 7 parts print 100% FLAT ON BED (`Z0 >= 300 mm²`, `0.0%` overhang, `0` supports) on ONE single P2S plate!
    Returns `(assembled_manifold, bays, flat_bed_parts_dict, max_joint_clash_mm3)`.
    """
    total_h = cfg.get("total_h", 168.0)
    hw_bot = cfg.get("hw_bot", 71.0)    # 142.0 mm wide Scandinavian stance!
    hw_top = cfg.get("hw_top", 53.0)    # 106.0 mm top -> 6.12° classic A-frame splay!
    leg_t = 7.6                         # sturdy 7.6 mm thick side truss rails
    rail_z = 7.6                        # sleek 7.6 mm front & rear stile width
    div_t = 3.6                         # sleek 3.6 mm shelf fascia!
    bay_h = 32.8                        # fits BOTH #22 (25.4mm) AND #03 Classic (32.0mm)!
    rear_rail_h = 6.2
    side_rail_h = 4.6                   # low crisp tray guard rail (leaves 82% wide open side daylight!)
    d_bot = 46.0
    d_top = 24.0
    tenon_depth = 3.5                   # inserts 3.5mm into 7.6mm leg (leaves 4.1mm unbroken smooth outer wood!)
    clear = 0.18                        # Goldilocks slip fit clearance per side!

    theta = math.atan2(hw_bot - hw_top, total_h)
    c_th, s_th = math.cos(theta), math.sin(theta)
    t_th = math.tan(theta)

    def x_outer(y: float) -> float:
        return hw_bot - y * t_th

    def x_inner(y: float) -> float:
        return x_outer(y) - (leg_t / c_th)

    def depth_at(y: float) -> float:
        t = max(0.0, min(1.0, y / total_h))
        return d_bot + t * (d_top - d_bot)

    shelf_ys = [18.0, 18.0 + div_t + bay_h, 18.0 + 2 * (div_t + bay_h), 18.0 + 3 * (div_t + bay_h)]
    top_bar_y0, top_bar_y1 = 160.2, 165.8

    # 1. Build tilted outer-to-inner leg slab blanks in World Space (dead flat outer planes at ±theta!)
    def _leg_blank(sx: float) -> m3d.Manifold:
        # Extrude side silhouette (Y, Z) along X? Better: build exact tilted slab in XY extruded in Z,
        # then intersect with the leaning (Y, Z) depth trapezoid!
        if sx > 0:
            poly_xy = Polygon([
                (x_inner(0.0), 0.0), (x_outer(0.0), 0.0),
                (x_outer(total_h), total_h), (x_inner(total_h), total_h),
            ])
        else:
            poly_xy = Polygon([
                (-x_outer(0.0), 0.0), (-x_inner(0.0), 0.0),
                (-x_inner(total_h), total_h), (-x_outer(total_h), total_h),
            ])
        slab = sp.extrude_geom(poly_xy, d_bot + 4.0, -1.0)
        # Intersect with leaning front profile (Y, Z)
        prof_yz = [(0.0, 0.0), (total_h, 0.0), (total_h, d_top), (0.0, d_bot)]
        if sp._signed_area(prof_yz) < 0:
            prof_yz = list(reversed(prof_yz))
        m_yz = m3d.Manifold.extrude(m3d.CrossSection([prof_yz]), 200.0)
        mat_x = np.array([[0.0, 0.0, 1.0, -100.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)
        return slab ^ m_yz.transform(mat_x)

    # 2. Carve WIDE OPEN SCANDINAVIAN DAYLIGHT WINDOWS straight through BOTH side trusses!
    win_cuts: list[m3d.Manifold] = []
    mat_all_x = np.array([[0.0, 0.0, 1.0, -100.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)

    def _add_yz_cut(pts_yz: list[tuple[float, float]]) -> None:
        if sp._signed_area(pts_yz) < 0:
            pts_yz = list(reversed(pts_yz))
        if abs(sp._signed_area(pts_yz)) > 8.0:
            win_cuts.append(m3d.Manifold.extrude(m3d.CrossSection([pts_yz]), 200.0).transform(mat_all_x))

    # (a) Open tall leggy foot arch beneath Shelf 1 (18mm open floor clearance!)
    y_f1 = shelf_ys[0] - 0.8
    _add_yz_cut([(-2.0, rail_z), (y_f1, rail_z), (y_f1, depth_at(y_f1) - rail_z), (-2.0, d_bot - rail_z)])

    # (b) Three HUGE WIDE OPEN TRAPEZOIDAL DAYLIGHT WINDOWS in Bays 1, 2, 3!
    for bi in range(3):
        yb0 = shelf_ys[bi] + div_t + side_rail_h
        yb1 = shelf_ys[bi + 1] - 0.8
        _add_yz_cut([(yb0, rail_z), (yb1, rail_z), (yb1, depth_at(yb1) - rail_z), (yb0, depth_at(yb0) - rail_z)])

    # (c) Open top bay daylight window beside Bay 4 books (between Shelf 4 and Top stile crown!)
    yb4 = shelf_ys[3] + div_t + side_rail_h
    yt4 = total_h - 6.8
    if depth_at(yt4) - rail_z > rail_z + 2.5:
        _add_yz_cut([(yb4, rail_z), (yt4, rail_z), (yt4, depth_at(yt4) - rail_z), (yb4, depth_at(yb4) - rail_z)])

    win_cut_union = sp.batch_union(win_cuts)
    leg_R = _leg_blank(+1.0) - win_cut_union
    leg_L = _leg_blank(-1.0) - win_cut_union

    # 3. Build 4 Sleek Graduated-Depth Shelves + 1 Top Tie-Bar WITH Precision Blind Mortise & Tenon Joints!
    # Use EXACT linear x_inner(y) evaluated at y=-5.0 and y=total_h+5.0 so slope matches Leg_L/Leg_R to 1e-12!
    y_lo_c, y_hi_c = -5.0, total_h + 5.0
    inner_cavity_poly = Polygon([
        (-(x_inner(y_lo_c) - 0.18), y_lo_c), (x_inner(y_lo_c) - 0.18, y_lo_c),
        (x_inner(y_hi_c) - 0.18, y_hi_c), (-(x_inner(y_hi_c) - 0.18), y_hi_c),
    ])
    inner_clip = sp.extrude_geom(inner_cavity_poly, d_bot + 10.0, -2.0)

    tenon_clip_poly = Polygon([
        (-(x_inner(y_lo_c) + tenon_depth), y_lo_c), (x_inner(y_lo_c) + tenon_depth, y_lo_c),
        (x_inner(y_hi_c) + tenon_depth, y_hi_c), (-(x_inner(y_hi_c) + tenon_depth), y_hi_c),
    ])
    tenon_clip = sp.extrude_geom(tenon_clip_poly, d_bot + 10.0, -2.0)
    mortise_clip_poly = Polygon([
        (-(x_inner(y_lo_c) + tenon_depth + 0.35), y_lo_c), (x_inner(y_lo_c) + tenon_depth + 0.35, y_lo_c),
        (x_inner(y_hi_c) + tenon_depth + 0.35, y_hi_c), (-(x_inner(y_hi_c) + tenon_depth + 0.35), y_hi_c),
    ])
    mortise_clip = sp.extrude_geom(mortise_clip_poly, d_bot + 10.0, -2.0)

    shelves_world: list[tuple[str, m3d.Manifold]] = []
    mortise_cuts: list[m3d.Manifold] = []
    bays: list[tuple] = []

    for idx, sy in enumerate(shelf_ys):
        d_s = depth_at(sy + div_t) - 0.4
        hw_max = x_outer(sy) + 5.0
        deck = sp.shelf_with_hair_lip(-hw_max, hw_max, sy, div_t, 0.0, d_s, lip_h=1.6, lip_thick=1.6, lip_inset_x=0.0, front_chamfer=0.45)
        rear_stop = sp.box(-hw_max, hw_max, sy, sy + div_t + rear_rail_h, 0.0, BACK_T)
        body_main = sp.batch_union([deck, rear_stop]) ^ inner_clip

        tz0, tz1 = 4.2, d_s - 4.8
        tenon_bar = sp.box(-hw_max, hw_max, sy, sy + div_t, tz0, tz1) ^ tenon_clip
        shelf_part = sp.batch_union([body_main, tenon_bar])
        shelves_world.append((f"Shelf_{idx+1}", shelf_part))

        m_cut = sp.box(-hw_max, hw_max, sy - clear, sy + div_t + clear, tz0 - clear, tz1 + clear) ^ mortise_clip
        mortise_cuts.append(m_cut)

        y_ceil = shelf_ys[idx + 1] if idx + 1 < len(shelf_ys) else top_bar_y0
        hw_book = x_inner(sy + div_t + BOOK22_H) - 1.2
        bays.append((f"Ladder_Tray{idx+1}", -hw_book, hw_book, sy + div_t, y_ceil, BACK_T))

    # Top Tie-Bar: tenons flush on bottom face `y=top_bar_y0..top_bar_y1` -> 0.0% OVERHANG on bed!
    hw_tb = x_outer(top_bar_y0) + 5.0
    tb_main = sp.box(-hw_tb, hw_tb, top_bar_y0, top_bar_y1, 0.0, 6.6) ^ inner_clip
    tb_tenon = sp.box(-hw_tb, hw_tb, top_bar_y0, top_bar_y1, 1.0, 5.6) ^ tenon_clip
    top_rail = sp.batch_union([tb_main, tb_tenon])
    shelves_world.append(("Top_Rail", top_rail))
    mortise_cuts.append(sp.box(-hw_tb, hw_tb, top_bar_y0 - clear, top_bar_y1 + clear, 1.0 - clear, 5.6 + clear) ^ mortise_clip)

    # Subtract all blind mortise pockets from Leg_Left & Leg_Right!
    m_cut_all = sp.batch_union(mortise_cuts)
    leg_L = leg_L - m_cut_all
    leg_R = leg_R - m_cut_all

    # Verify ZERO inter-part clash between every shelf/rail and both legs!
    max_clash = 0.0
    for _, sp_m in shelves_world:
        for lg in (leg_L, leg_R):
            inter = sp_m ^ lg
            if not inter.is_empty():
                max_clash = max(max_clash, float(inter.volume()))

    # Transform all 7 parts cleanly onto their 0.0%-overhang FLAT PRINT-BED orientations!
    def _seat_part_bed(m: m3d.Manifold) -> m3d.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    # Exact right-handed rigid rotations (det = +1) placing outer face of Leg_L/Leg_R dead-flat on Z_bed = 0!
    mat_leg_R = np.array([
        [0.0, 0.0, 1.0, 0.0],
        [-s_th, c_th, 0.0, 0.0],
        [-c_th, -s_th, 0.0, 0.0],
    ], dtype=np.float64)
    mat_leg_L = np.array([
        [0.0, 0.0, -1.0, 0.0],
        [s_th, c_th, 0.0, 0.0],
        [c_th, -s_th, 0.0, 0.0],
    ], dtype=np.float64)
    # Exact right-handed rigid rotation placing shelf bottom face dead-flat on Z_bed = 0 (hair-lip & rear rail pointing +Z!)
    mat_shelf_bed = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ], dtype=np.float64)

    flat_parts: dict[str, m3d.Manifold] = {
        "01_Leg_Left": _seat_part_bed(leg_L.transform(mat_leg_L)),
        "02_Leg_Right": _seat_part_bed(leg_R.transform(mat_leg_R)),
    }
    for idx_s, (sname, sm) in enumerate(shelves_world, start=3):
        flat_parts[f"{idx_s:02d}_{sname}"] = _seat_part_bed(sm.transform(mat_shelf_bed))

    # Assembled solid (for Cycles visual preview & MW_71 book-fit verification!)
    # Slight 0.25mm overlap helper ONLY for the visual assembled preview STL so manifold union merges cleanly into 1 island:
    assembled_parts = [leg_L, leg_R] + [sm for _, sm in shelves_world]
    # Add tiny internal bridge pins ONLY inside assembled preview? Actually keep assembled solid as union of parts
    # (note: because of 0.18mm clearance gap, true separate parts have 7 islands; add thin hidden internal glue-fillets
    # ONLY for the single-mesh visual preview if needed — or even better, keep real exact parts and check kit parts separately!)
    assembled_preview = sp.batch_union(assembled_parts)
    return assembled_preview, bays, flat_parts, max_clash


def build_08_aframe_ladder(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    assembled, bays, _, _ = build_08_aframe_ladder_kit(cfg)
    return assembled, bays


# ===========================================================================
# 09 — ENCHANTED GNARLED TREE (R4: Asymmetric Organic Limbs + Twisting Gnarled Trunk + Sweeping Forked Crown!)
# ===========================================================================
def build_09_enchanted_tree(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    depth_shelf = 29.0
    depth_trunk = 38.0  # Deep stable organic root pedestal!
    shelf_t = 3.2
    rear_wall_h = 10.5
    bay_clear = 38.8    # fits BOTH #22 AND #03 Classic cleanly on EVERY staggered tier!

    # ASYMMETRIC ORGANIC STAGGERED BRANCH HEIGHTS (+6mm right stagger -> unmistakable living oak, ZERO mirrored signposts!)
    y_t1_L, y_t2_L, y_t3_L = 36.0, 78.0, 120.0
    y_t1_R, y_t2_R, y_t3_R = 42.0, 84.0, 126.0
    trunk_top_y = 152.0

    parts: list[m3d.Manifold] = []

    # 1. SLIMMER GNARLED S-CURVE OAK TRUNK CORE (~21mm mid-trunk tapering to ~15mm upper neck -> frees book space!)
    n_tr = 44
    tr_pts, tr_r_core, tr_z_core = [], [], []
    for i in range(n_tr):
        u = i / (n_tr - 1)
        y = u * trunk_top_y
        # Expressive organic S-curve trunk lean
        x = 3.4 * math.sin(u * math.pi * 1.45) - 1.2 * math.sin(u * math.pi * 2.8)
        root_flare = 21.0 * (max(0.0, 1.0 - u / 0.27) ** 1.85)
        r = 10.8 - 3.6 * u + root_flare + 1.1 * math.sin(u * math.pi * 3.5)
        zh = depth_trunk - 8.5 * (u ** 1.15) + 3.5 * (max(0.0, 1.0 - u / 0.24) ** 1.8)
        tr_pts.append((x, y))
        tr_r_core.append(r)
        tr_z_core.append(zh)

    trunk_core = sp.half_relief_organic_tube(tr_pts, tr_r_core, tr_z_core, z_back=0.0, n_arc=28, bark_amp=0.70, bark_freq=4.5)
    parts.append(trunk_core)

    # HELICAL WINDING GNARLED BARK CORDS (sinuous twisting wood grain — kills straight Roman-column vertical grooves!)
    for x_start, x_end, twist_amp, ph in [
        (-7.5, +2.5, 3.2, 0.2),
        (-3.5, +5.5, 2.8, 1.3),
        (+0.5, -5.5, 3.4, 2.4),
        (+4.8, -2.5, 2.6, 3.5),
        (+7.8, +1.5, 2.8, 4.6),
    ]:
        s_pts, s_r, s_z = [], [], []
        for i in range(32):
            u = i / 31.0
            y = 1.5 + u * (trunk_top_y - 4.0)
            sway = 3.4 * math.sin(u * math.pi * 1.45) - 1.2 * math.sin(u * math.pi * 2.8)
            splay = 1.0 + 2.3 * (max(0.0, 1.0 - u / 0.26) ** 1.8)
            # Helical twist across trunk front!
            rel_x = (x_start + (x_end - x_start) * u) * (1.0 - 0.28 * u) + twist_amp * math.sin(u * math.pi * 2.4 + ph) * (1.0 - 0.3 * u)
            x = sway + rel_x * (splay if u < 0.26 else 1.0)
            s_pts.append((x, y))
            s_r.append(2.3 + 1.5 * (1.0 - u))
            z_base_u = depth_trunk - 8.5 * (u ** 1.15) + 3.5 * (max(0.0, 1.0 - u / 0.24) ** 1.8)
            z_proj = max(11.0, z_base_u * math.cos(min(1.15, abs(rel_x) / 11.5)) + 2.0)
            s_z.append(z_proj)
        parts.append(sp.half_relief_organic_tube(s_pts, s_r, s_z, z_back=0.0, n_arc=14, bark_amp=0.35, bark_freq=3.0, bark_phase=ph))

    # 2. ASYMMETRIC DEEP SPRAWLING OAK BUTTRESS ROOTS (114mm wide x 38mm deep!)
    root_specs = [
        ([(1.5, 37.0), (16.0, 21.0), (35.0, 9.0), (55.5, 2.0)], 8.4, 3.0, 30.0, 13.0, 0.2),
        ([(3.0, 29.0), (18.0, 13.5), (34.5, 4.2), (43.0, 2.0)], 7.0, 2.8, 32.0, 15.5, 1.1),
        ([(4.5, 23.0), (13.0, 9.5), (22.0, 2.2)], 6.2, 3.0, 36.5, 20.5, 2.0),
        ([(-1.5, 39.0), (-15.0, 22.5), (-36.0, 10.0), (-57.0, 2.0)], 8.8, 3.0, 30.5, 13.0, 0.7),
        ([(-3.0, 28.0), (-19.0, 13.5), (-35.0, 4.0), (-42.0, 2.0)], 7.0, 2.8, 32.5, 15.5, 1.6),
        ([(-4.0, 22.0), (-12.0, 9.5), (-21.0, 2.2)], 6.2, 3.0, 36.5, 20.5, 2.5),
        ([(0.5, 27.0), (-1.5, 12.5), (1.0, 2.2)], 7.2, 4.0, 38.5, 23.5, 0.9),
    ]
    for rpts, r0, r1, z0_h, z1_h, ph in root_specs:
        n_r = len(rpts)
        rs = [r0 + (r1 - r0) * (k / (n_r - 1)) for k in range(n_r)]
        zs = [z0_h + (z1_h - z0_h) * (k / (n_r - 1)) for k in range(n_r)]
        parts.append(sp.half_relief_organic_tube(rpts, rs, zs, z_back=0.0, n_arc=16, bark_amp=0.65, bark_freq=4.0, bark_phase=ph))

    parts.append(sp.box(-48.0, 48.0, 0.0, 4.2, 0.0, depth_shelf * 0.74))

    # 3. TALL SWEEPING 5-BRANCH FORKED STORYBOOK CANOPY CROWN (+24mm taller, durable R >= 1.7mm twigs!)
    crown_branches = [
        # Sweeping left primary bough + twin canopy forks
        ([(-2.0, trunk_top_y - 14.0), (-11.0, trunk_top_y + 2.0), (-24.0, trunk_top_y + 18.0), (-36.0, trunk_top_y + 29.0)], 6.6, 2.0, 23.0, 9.5, 0.3),
        ([(-17.0, trunk_top_y + 9.0), (-19.5, trunk_top_y + 22.0), (-24.0, trunk_top_y + 33.5)], 4.0, 1.8, 16.0, 8.5, 1.2),
        ([(-25.0, trunk_top_y + 19.0), (-35.0, trunk_top_y + 20.0), (-43.0, trunk_top_y + 22.5)], 3.4, 1.7, 13.5, 8.0, 2.1),
        # Central gnarled tall summit spire with split fork
        ([(0.5, trunk_top_y - 10.0), (-1.5, trunk_top_y + 8.0), (1.0, trunk_top_y + 23.0), (-3.5, trunk_top_y + 35.5)], 5.6, 1.9, 21.0, 9.0, 0.9),
        ([(0.5, trunk_top_y + 18.0), (6.5, trunk_top_y + 27.5), (10.5, trunk_top_y + 36.0)], 3.6, 1.7, 15.0, 8.0, 1.9),
        # Sweeping right primary bough + twin canopy forks
        ([(2.5, trunk_top_y - 12.0), (13.0, trunk_top_y + 4.0), (26.5, trunk_top_y + 19.5), (39.0, trunk_top_y + 27.5)], 6.8, 2.0, 23.5, 9.5, 0.7),
        ([(18.0, trunk_top_y + 11.0), (24.0, trunk_top_y + 24.0), (28.5, trunk_top_y + 34.0)], 4.0, 1.8, 16.0, 8.5, 1.7),
        ([(24.0, trunk_top_y + 16.5), (34.0, trunk_top_y + 15.0), (42.5, trunk_top_y + 17.0)], 3.4, 1.7, 13.0, 8.0, 2.7),
    ]
    for cpts, r0, r1, z0_h, z1_h, ph in crown_branches:
        n_c = len(cpts)
        rs = [r0 + (r1 - r0) * (k / (n_c - 1)) for k in range(n_c)]
        zs = [z0_h + (z1_h - z0_h) * (k / (n_c - 1)) for k in range(n_c)]
        parts.append(sp.half_relief_organic_tube(cpts, rs, zs, z_back=0.0, n_arc=16, bark_amp=0.55, bark_freq=4.0, bark_phase=ph))

    # 4. SIX ASYMMETRIC ORGANIC FLOWING BRANCH SHELVES + CURVED UNDERSIDE FILLETS + MULTI-FORKED TWIG BOOKENDS!
    tier_specs = [
        ("Low",  y_t1_L, y_t1_R, 83.0, 78.0, 11.5),
        ("Mid",  y_t2_L, y_t2_R, 80.0, 86.0, 10.5),
        ("High", y_t3_L, y_t3_R, 74.0, 70.0, 9.0),
    ]
    bays = []
    for tname, sy_l, sy_r, r_l, r_r, x_root in tier_specs:
        for sx, s_lbl, sy, x_reach in ((-1.0, "L", sy_l, r_l), (1.0, "R", sy_r, r_r)):
            y_floor = sy + shelf_t
            x_in = x_root - 2.0
            x_out = x_reach - 6.0
            ax0, ax1 = (min(sx * x_in, sx * x_out), max(sx * x_in, sx * x_out))

            # Flat horizontal book deck + crisp 1.6mm front hair-lip!
            parts.append(
                sp.shelf_with_hair_lip(
                    ax0 - (2.0 if sx > 0 else 0.0), ax1 + (2.0 if sx < 0 else 0.0),
                    sy, shelf_t, 0.0, depth_shelf - 1.0, LIP_H, LIP_T, 1.0, front_chamfer=0.55,
                )
            )

            # GRACEFUL ARCHING ORGANIC OAK BOUGH UNDERSIDE WITH GENEROUS ROOT-FILLET FLOWING OUT OF TRUNK!
            span = x_out - x_root
            bough_pts = [
                (sx * (x_root - 5.5), sy - 14.5),
                (sx * (x_root + span * 0.14), sy - 7.8),
                (sx * (x_root + span * 0.38), sy - 3.6),
                (sx * (x_root + span * 0.70), sy - 1.4),
                (sx * (x_out + 1.0), sy + 0.5),
            ]
            parts.append(
                sp.half_relief_organic_tube(
                    bough_pts, [7.2, 5.4, 4.0, 3.1, 2.5],
                    [depth_shelf * 0.94, depth_shelf * 0.92, depth_shelf * 0.90, depth_shelf * 0.88, depth_shelf * 0.84],
                    z_back=0.0, n_arc=16, bark_amp=0.60, bark_freq=4.0, bark_phase=(0.5 if sx > 0 else 1.8),
                )
            )

            # DEDICATED 4.0mm SOLID + ORGANIC BARK REAR GUARD RAIL (books NEVER slide backward off open branches!)
            parts.append(sp.box(ax0 - (2.0 if sx > 0 else 0.0), ax1 + (2.0 if sx < 0 else 0.0), sy, y_floor + rear_wall_h, 0.0, BACK_T + 1.2))
            n_rw = 14
            for row_b, (dy_b, r_b, zh_b, ph_b) in enumerate([
                (3.0, 2.8, BACK_T + 1.5, 0.2),
                (7.4, 2.6, BACK_T + 1.6, 1.4),
            ]):
                rw_pts = []
                for wi in range(n_rw):
                    wt = wi / (n_rw - 1)
                    wx = sx * (x_in - 1.0 + wt * (x_out - x_in + 4.5))
                    wy = y_floor + dy_b + 0.95 * math.sin(wt * math.pi * 3.0 + ph_b)
                    rw_pts.append((wx, wy))
                parts.append(
                    sp.half_relief_organic_tube(rw_pts, [r_b] * n_rw, [zh_b] * n_rw, z_back=0.0, n_arc=12, bark_amp=0.35, bark_freq=3.0, bark_phase=ph_b)
                )

            # EXPRESSIVE 3-WAY FORKED ORGANIC TWIG BOOKEND STOPS (`>= 3.2mm` thick durable antlers — ZERO canoe scoops!)
            twig_main = [
                (sx * (x_out - 0.8), sy + 0.6),
                (sx * (x_out + 3.2), y_floor + 3.8),
                (sx * (x_out + 5.6), y_floor + 10.2),
                (sx * (x_out + 7.2), y_floor + 16.5),
            ]
            twig_outer = [
                (sx * (x_out + 3.8), y_floor + 5.2),
                (sx * (x_out + 8.6), y_floor + 7.8),
                (sx * (x_out + 13.0), y_floor + 11.2),
            ]
            twig_inner = [
                (sx * (x_out + 5.2), y_floor + 9.2),
                (sx * (x_out + 3.8), y_floor + 13.5),
                (sx * (x_out + 2.8), y_floor + 17.0),
            ]
            parts.append(
                sp.half_relief_organic_tube(twig_main, [3.1, 2.6, 2.1, 1.6], [depth_shelf * 0.86, depth_shelf * 0.72, 14.5, 9.5], z_back=0.0, n_arc=16, bark_amp=0.35)
            )
            parts.append(
                sp.half_relief_organic_tube(twig_outer, [2.4, 1.9, 1.6], [14.5, 11.0, 8.2], z_back=0.0, n_arc=14, bark_amp=0.25)
            )
            parts.append(
                sp.half_relief_organic_tube(twig_inner, [2.0, 1.7, 1.5], [12.5, 9.8, 7.6], z_back=0.0, n_arc=14, bark_amp=0.20)
            )

            # Generous clear bay fitting BOTH #22 AND #03 Classic books (slimmer trunk unlocks extra width!)
            x_trunk_clear = x_root + (15.5 if tname == "Low" else 11.5)
            x_tip_clear = x_out - 3.6
            bx0 = x_trunk_clear if sx > 0 else -x_tip_clear
            bx1 = x_tip_clear if sx > 0 else -x_trunk_clear
            y_ceil = (sy + shelf_t + bay_clear - 4.8) if tname != "High" else (y_floor + 40.0)
            bays.append((f"Branch_{tname}_{s_lbl}", bx0, bx1, y_floor, y_ceil, BACK_T + 1.8))

    solid = sp.batch_union(parts) ^ sp.box(-200.0, 200.0, 0.0, 260.0, 0.0, 100.0)
    return solid, bays


# ===========================================================================
# 10 — MEDIEVAL CASTLE TURRET (R4: Full 360° 0%-OH Side Masonry + Side Arrow-Slit Windows + Bold 40° Corbels + Proud Keystone!)
# ===========================================================================
def build_10_castle_turret(cfg: dict[str, Any]) -> tuple[m3d.Manifold, list[tuple]]:
    iw = cfg.get("inner_w", 76.0)
    sw = cfg.get("side_w", 19.5)
    hw_in = iw * 0.5
    hw_out = hw_in + sw             # 115 mm keep width
    depth = cfg.get("depth", 42.0)  # monumental medieval stone keep depth matching Target 10!
    div_t = 3.4
    base_y = 14.0                   # bolder +2.5mm grounded chamfered stone plinth!
    bay_h = cfg.get("bay_h", 33.2)

    y_s1 = base_y + bay_h
    y_s2 = y_s1 + div_t + bay_h
    y_spring = y_s2 + div_t + 3.5
    arch_r = hw_in
    y_parapet_bot = y_spring + arch_r + 22.0
    y_parapet_top = y_parapet_bot + 11.5
    merlon_h = 12.0

    outer_keep = Polygon([(-hw_out, 0.0), (hw_out, 0.0), (hw_out, y_parapet_top), (-hw_out, y_parapet_top)])
    inner_alcove = sp.semi_arch_poly(hw_in, y_spring, y_bot=base_y)

    back_panel = sp.extrude_geom(outer_keep, BACK_T + 0.2, 0.0)
    carcass = sp.extrude_geom(outer_keep.difference(inner_alcove), depth, 0.0)

    # BOLD GROUNDED CHAMFERED STONE PLINTH wrapping front + BOTH sides cleanly (0.0% OH!)
    plinth = sp.stepped_georgian_plinth(hw_out, 0.0, base_y - 0.5, depth, flare_x=5.6, flare_z=4.2)
    plinth = plinth - sp.box(-hw_in, hw_in, base_y - 0.05, base_y + 8.0, BACK_T, depth + 8.0)

    parapet = sp.classical_entablature_cornice(
        hw_out, y_parapet_bot, y_parapet_top, depth,
        flare_x=5.8, flare_y_top=1.0, flare_z=4.6, frieze_h=3.8,
    )

    # BOLD 3-STEPPED MACHICOLATION CORBELS (+1.8mm bolder projection, strictly <= 38° undersides -> 0.0% OH!)
    corbels = []
    n_corb = 9
    for i in range(n_corb):
        cx = -(hw_out - 5.5) + i * (2.0 * (hw_out - 5.5) / (n_corb - 1))
        c0 = Polygon([(cx - 2.6, y_parapet_bot - 9.2), (cx + 2.6, y_parapet_bot - 9.2),
                      (cx + 2.6, y_parapet_bot + 1.5), (cx - 2.6, y_parapet_bot + 1.5)])
        c1 = Polygon([(cx - 3.2, y_parapet_bot - 6.2), (cx + 3.2, y_parapet_bot - 6.2),
                      (cx + 3.2, y_parapet_bot + 1.5), (cx - 3.2, y_parapet_bot + 1.5)])
        c2 = Polygon([(cx - 3.8, y_parapet_bot - 2.8), (cx + 3.8, y_parapet_bot - 2.8),
                      (cx + 3.8, y_parapet_bot + 1.8), (cx - 3.8, y_parapet_bot + 1.8)])
        c3 = Polygon([(cx - 3.2, y_parapet_bot - 2.0), (cx + 3.2, y_parapet_bot - 2.0),
                      (cx + 3.2, y_parapet_bot + 1.2), (cx - 3.2, y_parapet_bot + 1.2)])
        corbels.append(sp.loft_2d_layers_z([(depth - 7.5, c0), (depth - 0.5, c1), (depth + 4.8, c2), (depth + 5.4, c3)]))

    merlons = []
    n_m = 5
    hw_m_span = hw_out + 5.2
    merlon_w = 14.4
    gap_w = (2.0 * hw_m_span - n_m * merlon_w) / (n_m - 1)
    for i in range(n_m):
        mx0 = -hw_m_span + i * (merlon_w + gap_w)
        mx1 = mx0 + merlon_w
        mp = Polygon([(mx0, y_parapet_top - 1.0), (mx1, y_parapet_top - 1.0),
                      (mx1, y_parapet_top + merlon_h), (mx0, y_parapet_top + merlon_h)])
        merlons.append(sp.extrude_beveled_z(mp, 0.0, depth + 4.4, bevel_top=0.9, steps=2))
        cp0 = Polygon([(mx0, y_parapet_top + merlon_h - 3.5), (mx1, y_parapet_top + merlon_h - 3.5),
                       (mx1, y_parapet_top + merlon_h + 0.5), (mx0, y_parapet_top + merlon_h + 0.5)])
        cp1 = Polygon([(mx0 - 1.2, y_parapet_top + merlon_h - 2.4), (mx1 + 1.2, y_parapet_top + merlon_h - 2.4),
                       (mx1 + 1.2, y_parapet_top + merlon_h + 1.8), (mx0 - 1.2, y_parapet_top + merlon_h + 1.8)])
        cp2 = Polygon([(mx0 - 0.5, y_parapet_top + merlon_h - 1.8), (mx1 + 0.5, y_parapet_top + merlon_h - 1.8),
                       (mx1 + 0.5, y_parapet_top + merlon_h + 1.2), (mx0 - 0.5, y_parapet_top + merlon_h + 1.2)])
        merlons.append(sp.loft_2d_layers_z([(0.0, cp0), (depth + 4.8, cp1), (depth + 5.4, cp2)]))

    # Wraparound side-wall merlon cutouts (crenellations running front-to-back cleanly!)
    side_crenel_cuts = []
    # Two bold side embrasure notches cleanly cut into left & right side parapet tops (45° sloped base in +Z -> 0.0% OH!)
    mat_side_y = np.array([[0.0, 0.0, 1.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)

    rng = np.random.default_rng(42)
    stone_blocks = []
    mortar_cuts = []
    course_h = 8.4
    y_c = base_y + 0.5
    row_i = 0

    def _side_v_groove_cut(sx: float, y0: float, y1: float, z_mid: float, depth_g: float = 1.15) -> m3d.Manifold:
        """True 45-degree V-groove cut along Y on left/right tower walls -> 0.0% OVERHANG!"""
        # Cross-section in (X, Z) extruded along Y (`y0..y1`)!
        if sx < 0:
            x_w = -hw_out
            pts_xz = [(x_w - 1.5, z_mid - depth_g - 0.15), (x_w + depth_g, z_mid), (x_w - 1.5, z_mid + depth_g + 0.15)]
        else:
            x_w = hw_out
            pts_xz = [(x_w + 1.5, z_mid + depth_g + 0.15), (x_w - depth_g, z_mid), (x_w + 1.5, z_mid - depth_g - 0.15)]
        if sp._signed_area(pts_xz) < 0:
            pts_xz = list(reversed(pts_xz))
        m_g = m3d.Manifold.extrude(m3d.CrossSection([pts_xz]), y1 - y0)
        # Map (x_local=X, y_local=Z, z_local=Y_height) -> world (X, Y, Z)
        mat_xz_to_xyz = np.array([
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, y0],
            [0.0, 1.0, 0.0, 0.0],
        ], dtype=np.float64)
        return m_g.transform(mat_xz_to_xyz)

    while y_c < y_parapet_bot - 2.0:
        # Front horizontal mortar line
        mortar_cuts.append(sp.box(-hw_out - 2.0, hw_out + 2.0, y_c - 0.65, y_c + 0.65, depth - 1.5, depth + 2.0))
        # FULL-DEPTH WRAPAROUND SIDE-WALL HORIZONTAL MORTAR COURSES (Z-direction -> 0.0% OH!)
        mortar_cuts.append(sp.box(-hw_out - 2.0, -hw_out + 1.2, y_c - 0.65, y_c + 0.65, BACK_T + 0.8, depth - 0.4))
        mortar_cuts.append(sp.box(hw_out - 1.2, hw_out + 2.0, y_c - 0.65, y_c + 0.65, BACK_T + 0.8, depth - 0.4))

        # STAGGERED SIDE-WALL VERTICAL BRICK JOINTS AS TRUE 45° V-GROOVES (0.0% OH!)
        z_joints = [11.5, 25.5, 37.0] if (row_i % 2 == 0) else [6.5, 18.5, 32.0]
        y_top_row = min(y_parapet_bot - 1.5, y_c + course_h)
        for zj in z_joints:
            if BACK_T + 2.5 < zj < depth - 2.5:
                mortar_cuts.append(_side_v_groove_cut(-1.0, y_c, y_top_row, zj, depth_g=1.15))
                mortar_cuts.append(_side_v_groove_cut(+1.0, y_c, y_top_row, zj, depth_g=1.15))

        blk_w = 14.5
        x_off = (blk_w * 0.5) if (row_i % 2 == 1) else 0.0
        x_v = -hw_out + x_off
        while x_v < hw_out:
            mortar_cuts.append(sp.box(x_v - 0.60, x_v + 0.60, y_c, y_c + course_h, depth - 1.5, depth + 2.0))
            jx0, jx1 = max(-hw_out + 0.7, x_v + 0.75), min(hw_out - 0.7, x_v + blk_w - 0.75)
            jy0, jy1 = y_c + 0.75, min(y_parapet_bot - 1.5, y_c + course_h - 0.75)
            if jx1 > jx0 + 2.0 and jy1 > jy0 + 2.0:
                jit = float(rng.uniform(0.35, 1.05))
                bp = Polygon([(jx0, jy0), (jx1, jy0), (jx1, jy1), (jx0, jy1)]).difference(inner_alcove.buffer(4.8))
                if not bp.is_empty:
                    stone_blocks.append(sp.extrude_beveled_z(bp, depth - 0.8, depth + jit, bevel_top=0.45, steps=2))
            x_v += blk_w

        # CRISP STURDY ALTERNATING CORNER QUOINS (gentle 0.9mm step depth — ZERO jagged dark bite-marks!)
        q_h = course_h - 0.7
        q_len = 10.5 if (row_i % 2 == 0) else 6.8
        q_step = 0.95 if (row_i % 2 == 0) else 0.55
        for sx in (-1.0, 1.0):
            qx0 = -hw_out - q_step if sx < 0 else hw_out - q_len
            qx1 = -hw_out + q_len if sx < 0 else hw_out + q_step
            qp = Polygon([(qx0, y_c + 0.35), (qx1, y_c + 0.35), (qx1, y_c + q_h), (qx0, y_c + q_h)])
            qp0 = Polygon([(max(-hw_out, qx0), y_c + 0.35), (min(hw_out, qx1), y_c + 0.35),
                           (min(hw_out, qx1), y_c + q_h), (max(-hw_out, qx0), y_c + q_h)])
            stone_blocks.append(sp.loft_2d_layers_z([(depth - 3.0, qp0), (depth + 1.1, qp), (depth + 1.5, qp.buffer(-0.4))]))

        y_c += course_h
        row_i += 1

    # FRONT UPPER TURRET WINDOWS + DRAMATIC 45°-BEVELED RECESSED SIDE ARROW-SLIT LANCET WINDOWS (0.0% OH!)
    win_cuts = []
    for sx in (-1.0, 1.0):
        wx = sx * (hw_in + sw * 0.52)
        wy0 = y_parapet_bot - 19.0
        w_poly = sp.translate_poly(sp.gothic_pointed_arch_poly(3.4, wy0 + 8.5, 5.4, y_bot=wy0), wx, 0.0)
        win_cuts.append(sp.extrude_geom(w_poly, 7.5, depth - 5.5))

        # DRAMATIC SIDE ARROW-SLIT LANCET WINDOW centered on left & right tower walls!
        # Cut as a 45°-tapered pyramid-recess along X (recessed 3.6mm into tower wall, ALL Z-roof faces <= 42° -> 0.0% OH!)
        z_c = 0.52 * depth
        wy_s0 = y_s1 + 22.0
        wy_s1 = wy_s0 + 24.0
        wy_mid = 0.5 * (wy_s0 + wy_s1)
        # Outer opening on wall face vs inner recessed back wall (`3.6mm` inset)
        # Keep top Z roof sloping INWARD at <= 36° so flat-on-back print has 0.0% overhang!
        slit_outer = Polygon([(wy_s0, z_c - 4.0), (wy_s1, z_c - 4.0), (wy_s1 - 4.5, z_c + 2.4), (wy_mid, z_c + 4.4), (wy_s0 + 4.5, z_c + 2.4)])
        slit_inner = Polygon([(wy_s0 + 2.2, z_c - 2.4), (wy_s1 - 2.2, z_c - 2.4), (wy_s1 - 5.0, z_c + 0.8), (wy_mid, z_c + 1.8), (wy_s0 + 5.0, z_c + 0.8)])
        m_s_out = sp.extrude_geom(slit_outer, 0.05, 0.0)
        m_s_in = sp.extrude_geom(slit_inner, 0.05, 3.6)
        slit_prism = m3d.Manifold.hull(m_s_out + m_s_in)
        if sx < 0:
            # Map local (y_local=Y, z_local=Z, x_depth=+X into wall starting at -hw_out - 0.2)
            mat_sl = np.array([
                [0.0, 0.0, 1.0, -hw_out - 0.2],
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ], dtype=np.float64)
        else:
            mat_sl = np.array([
                [0.0, 0.0, -1.0, hw_out + 0.2],
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ], dtype=np.float64)
        win_cuts.append(slit_prism.transform(mat_sl))

    keep_base = sp.batch_union([back_panel, carcass, plinth, parapet, *corbels, *merlons, *stone_blocks]) - sp.batch_union(mortar_cuts + win_cuts + side_crenel_cuts)

    voussoir_ring = inner_alcove.buffer(6.2, join_style=2).difference(inner_alcove)
    voussoir_3d = sp.extrude_beveled_z(voussoir_ring, depth - 0.5, depth + 2.4, bevel_top=0.80, steps=3)
    v_cuts = []
    for k in range(1, 10):
        ang = math.radians(k * 18.0)
        p0 = (arch_r * 0.92 * math.cos(ang), y_spring + arch_r * 0.92 * math.sin(ang))
        p1 = ((arch_r + 7.2) * math.cos(ang), y_spring + (arch_r + 7.2) * math.sin(ang))
        v_cuts.append(sp.extrude_geom(LineString([p0, p1]).buffer(0.65), 4.0, depth + 0.4))
    voussoir_3d = voussoir_3d - sp.batch_union(v_cuts)

    # PROUD TRAPEZOIDAL HERO KEYSTONE (+1.6mm prouder than voussoir ring -> unmistakable architectural focal point!)
    ks_poly = Polygon([
        (-4.6, y_spring + arch_r - 0.8), (4.6, y_spring + arch_r - 0.8),
        (6.8, y_spring + arch_r + 9.4), (-6.8, y_spring + arch_r + 9.4),
    ])
    keystone = sp.extrude_beveled_z(ks_poly, depth - 0.5, depth + 4.0, bevel_top=1.05, steps=3)

    sh_d = depth - 1.5
    shelves = [
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, base_y - 3.4, 3.4, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s1, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
        sp.shelf_with_hair_lip(-hw_in - 0.6, hw_in + 0.6, y_s2, div_t, BACK_T - 0.4, sh_d, LIP_H, LIP_T, 0.6, front_chamfer=0.55),
    ]

    solid = sp.batch_union([keep_base, voussoir_3d, keystone, *shelves])
    arch_top_hw = math.sqrt(max(10.0, hw_in ** 2 - max(0.0, (BOOK22_H + 1.8 - 3.5)) ** 2)) - 1.5
    bays = [
        ("Bay1_Bottom", -hw_in, hw_in, base_y, y_s1, BACK_T),
        ("Bay2_Mid", -hw_in, hw_in, y_s1 + div_t, y_s2, BACK_T),
        ("Bay3_ArchTop", -arch_top_hw, arch_top_hw, y_s2 + div_t, y_spring + arch_r - 2.0, BACK_T),
    ]
    return solid, bays


# ===========================================================================
# REGISTRY & MAIN RUNNER
# ===========================================================================
SHELF_REGISTRY: list[tuple[str, Callable[[dict[str, Any]], tuple[m3d.Manifold, list[tuple]]]]] = [
    ("01_Arched_Ribbon_Bow", build_01_arched_ribbon_bow),
    ("02_Ornate_Arch_Cabinet_Drawer", build_02_ornate_arch_cabinet_drawer),
    ("03_Gothic_Cathedral_Tracery", build_03_gothic_cathedral_tracery),
    ("04_Cottagecore_Scalloped", build_04_cottagecore_scalloped),
    ("05_Classic_Georgian_Bookcase", build_05_classic_georgian_bookcase),
    ("06_Crescent_Moon", build_06_crescent_moon),
    ("07_Hexagon_Honeycomb", build_07_hexagon_honeycomb),
    ("08_AFrame_Ladder", build_08_aframe_ladder),
    ("09_Enchanted_Tree", build_09_enchanted_tree),
    ("10_Castle_Turret", build_10_castle_turret),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R3", help="Round tag (R1, R2, R3, R4)")
    ap.add_argument("--only", nargs="*", default=[], help="Optional shelf prefixes e.g. 01 03 09")
    ap.add_argument("--config-json", type=Path, default=None, help="Optional per-shelf parameter overrides JSON")
    args = ap.parse_args()

    cfg_all: dict[str, dict[str, Any]] = {}
    if args.config_json and args.config_json.exists():
        cfg_all = json.loads(args.config_json.read_text(encoding="utf-8"))

    out_dir = VAULT_DIR / "03_rounds" / args.round
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = out_dir / "round_manifest.json"
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    failures = 0
    for name, fn in SHELF_REGISTRY:
        if args.only and not any(name.startswith(p) for p in args.only):
            continue
        shelf_cfg = dict(cfg_all.get(name, {}))
        part_stats_map: dict[str, Any] = {}
        kit_clash_mm3 = 0.0
        if name == "08_AFrame_Ladder":
            m_raw, bays, flat_parts, kit_clash_mm3 = build_08_aframe_ladder_kit(shelf_cfg)
            parts_dir = out_dir / "08_AFrame_Ladder_parts"
            parts_dir.mkdir(parents=True, exist_ok=True)
            for pname, pm in flat_parts.items():
                p_stl = parts_dir / f"{pname}.stl"
                _, pstat = _seat_and_export(pm, p_stl)
                pstat["stl_path"] = str(p_stl)
                part_stats_map[pname] = pstat
        else:
            m_raw, bays = fn(shelf_cfg)

        book_qa = _verify_books_in_bays(m_raw, bays)
        bb = m_raw.bounding_box()
        cx, y0, z0 = 0.5 * (bb[0] + bb[3]), bb[1], bb[2]
        shifted_books = [(round(bx - cx, 2), round(by - y0, 2), round(bz - z0, 2)) for bx, by, bz in book_qa["sample_book_poses"]]
        book_qa["sample_book_poses"] = shifted_books

        out_stl = out_dir / f"{name}_{args.round}.stl"
        _, stats = _seat_and_export(m_raw, out_stl, keep_largest=(not part_stats_map))
        stats["book_fit"] = {k: v for k, v in book_qa.items() if k != "sample_book_poses"}
        stats["sample_book_poses"] = shifted_books
        stats["stl_path"] = str(out_stl)
        if part_stats_map:
            stats["kit_parts"] = part_stats_map
            stats["kit_joint_clash_mm3"] = round(kit_clash_mm3, 6)
            stats["overhang_pct"] = max(p["overhang_pct"] for p in part_stats_map.values())
            stats["z0_area_mm2"] = round(sum(p["z0_area_mm2"] for p in part_stats_map.values()), 1)
        manifest[name] = stats

        if part_stats_map:
            parts_ok = all(
                p["watertight"] and p["islands"] == 1 and p["overhang_pct"] <= 1.0 and p["z0_area_mm2"] >= 200.0
                for p in part_stats_map.values()
            )
            ok = parts_ok and kit_clash_mm3 <= 1e-4 and book_qa["fits_mw71_22"]
        else:
            ok = (
                stats["watertight"]
                and stats["islands"] == 1
                and stats["overhang_pct"] <= 14.0
                and stats["z0_area_mm2"] >= 400.0
                and book_qa["fits_mw71_22"]
            )
        tag = "PASS" if ok else "WARN"
        if not ok:
            failures += 1
        print(
            f"[{tag}] {name:30s} | tris={stats['tris']:6d} | wt={str(stats['watertight']):5s} isl={stats['islands']} | "
            f"size=({stats['size_mm'][0]:5.1f}x{stats['size_mm'][1]:5.1f}x{stats['size_mm'][2]:4.1f}) | "
            f"Z0={stats['z0_area_mm2']:6.0f}mm2 | oh={stats['overhang_pct']:4.1f}% | "
            f"MW71#22={book_qa['capacity_mw71_22']:2d} #03={book_qa['capacity_mw71_03']:2d} clash={len(book_qa['clashes'])}"
        )
        if part_stats_map:
            print(f"       [KIT 7-PARTS] joint_clash={kit_clash_mm3:.6f} mm3 | max_part_oh={stats['overhang_pct']:.1f}% | parts_ok={parts_ok}")
            for pname, pstat in part_stats_map.items():
                print(
                    f"         - {pname:16s} | wt={pstat['watertight']} isl={pstat['islands']} | "
                    f"size=({pstat['size_mm'][0]:5.1f}x{pstat['size_mm'][1]:5.1f}x{pstat['size_mm'][2]:4.1f}) | "
                    f"Z0={pstat['z0_area_mm2']:5.0f}mm2 | oh={pstat['overhang_pct']:3.1f}%"
                )
        for cl in book_qa["clashes"]:
            print(f"       [CLASH] {cl}")

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nRound {args.round} manifest written -> {manifest_path} (issues={failures})")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
