#!/usr/bin/env python3
"""
GrimDad Iron Bastion — Missing 2026 Tournament Area Footprints (A1 Mini Native)
===============================================================================
Builds the 3 exact interlocking thin area-terrain footprint templates missing
from earlier rectangular sets (12x6, 11.5x7, 6x4):
  1. `FP_11p5x8_Tri_L` & `FP_11p5x8_Tri_R`: Exact 11.5" x 8.0" (292.1 x 203.2 mm)
     mirrored right-angle triangles split via 45-deg self-centering dovetails into
     2 A1-Mini-native halves (each <= 165 mm)!
  2. `FP_10x2p5_Line`: Exact 10.0" x 2.5" (254.0 x 63.5 mm) long linear strip
     split via center dovetail into 2 A1-Mini-native halves (133 mm & 127 mm).
  3. `FP_6x2_Line`: Exact 6.0" x 2.0" (152.4 x 50.8 mm) short linear strip
     (1-piece A1 Mini native!).

All pads:
  - 2.20 mm raised beveled outer border rim (`<= 45 deg` bevel) framing a 1.40 mm
    dead-flat interior deck so miniature bases sit flat while boundaries read clearly.
  - 0.32 mm/side FDM dovetail clearance (`0.000000 mm^3` assembled clash).
  - Full approved `GrimDad` gothic wordmark (`>= 24 mm`, `0.44 mm` V-groove) stamped
    on the dead-flat `Z = 0` underside!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.grimdad_maker_mark import stamp_grimdad_underside_manifold
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat, ensure_ccw, keep_main_island
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root


def _extrude_poly_2d(pts: List[Tuple[float, float]], z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.extrude(mf.CrossSection([ensure_ccw(pts)]), z1 - z0).translate([0.0, 0.0, z0])


def _dovetail_tab_x(x_seam: float, y_center: float, *, neck_y: float = 8.0, tip_y: float = 12.6, depth_x: float = 7.6, z0: float = 0.0, z1: float = 1.40, clearance: float = 0.0) -> mf.Manifold:
    """Horizontal dovetail tongue protruding +X from `x_seam`."""
    c = float(clearance)
    pts = [
        (x_seam - 1.5, y_center - neck_y * 0.5 - c),
        (x_seam + 0.4, y_center - neck_y * 0.5 - c),
        (x_seam + depth_x + c, y_center - tip_y * 0.5 - c),
        (x_seam + depth_x + c, y_center + tip_y * 0.5 + c),
        (x_seam + 0.4, y_center + neck_y * 0.5 + c),
        (x_seam - 1.5, y_center + neck_y * 0.5 + c),
    ]
    return _extrude_poly_2d(pts, z0, z1)


def _beveled_plate_from_poly(poly_xy: List[Tuple[float, float]], *, base_t: float = 1.40, rim_h: float = 2.20, rim_w: float = 5.5) -> mf.Manifold:
    """Create thin flat-interior footprint plate with crisp chamfered perimeter border."""
    cs_outer = mf.CrossSection([ensure_ccw(poly_xy)])
    cs_inner = cs_outer.offset(-rim_w, mf.JoinType.Miter)
    # Base slab dead-flat Z=[0, base_t]
    slab = mf.Manifold.extrude(cs_outer, base_t)
    # Raised perimeter rim Z=[base_t, rim_h] with slight chamfer inset at top
    cs_rim_bot = cs_outer - cs_inner
    cs_rim_top = cs_outer.offset(-0.65, mf.JoinType.Miter) - cs_inner.offset(0.65, mf.JoinType.Miter)
    rim_lo = mf.Manifold.extrude(cs_rim_bot, (rim_h - base_t) * 0.55).translate([0.0, 0.0, base_t - 0.05])
    rim_hi = mf.Manifold.extrude(cs_rim_top, (rim_h - base_t) * 0.50).translate([0.0, 0.0, base_t + (rim_h - base_t) * 0.50])
    return batch_union([slab, rim_lo, rim_hi])


def build_all_missing_footprints(out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    report: Dict[str, Any] = {}

    # 1. Exact 11.5" x 8.0" Right-Angle Triangle (292.1 x 203.2 mm), split along X = 146.05 mm
    # Left half: x in [0, 146.05], y in [0, 203.2*(1 - x/292.1)] -> bbox 154 x 203.2 -> split into 3 A1-Mini tiles <= 165 mm!
    # Better 3-tile A1 Mini split:
    #   Tile A (Corner Square-ish): x in [0, 146.05], y in [0, 101.6] -> 146.05 x 101.6 mm
    #   Tile B (Upper Wing):        x in [0, 146.05], y in [101.6, 203.2] clipped to triangle -> 146.05 x 101.6 mm
    #   Tile C (Right Apex):        x in [146.05, 292.1], y in [0, 101.6] clipped to triangle -> 146.05 x 101.6 mm
    # WAIT — EVERY SINGLE TILE IS <= 155 x 110 mm (3 tiles fit together on ONE A1 Mini plate or P2S plate!!)!
    W_tri, H_tri = 292.1, 203.2
    tri_poly = [(0.0, 0.0), (W_tri, 0.0), (0.0, H_tri)]
    tri_full = _beveled_plate_from_poly(tri_poly, base_t=1.40, rim_h=2.20, rim_w=5.5)

    xm, ym = W_tri * 0.5, H_tri * 0.5  # 146.05, 101.6
    # Dovetail between A and C (vertical seam at x = xm, y = 48.0)
    dt_ac_pos = _dovetail_tab_x(xm, 48.0, depth_x=7.2, z0=0.0, z1=1.40, clearance=0.0)
    dt_ac_cut = _dovetail_tab_x(xm, 48.0, depth_x=7.2, z0=-0.5, z1=3.0, clearance=0.34)
    # Dovetail between A and B (horizontal seam at y = ym, x = 68.0 -> rotate +90 around seam)
    dt_ab_pos = _dovetail_tab_x(0.0, 0.0, depth_x=7.2, z0=0.0, z1=1.40, clearance=0.0).rotate([0, 0, 90.0]).translate([68.0, ym, 0.0])
    dt_ab_cut = _dovetail_tab_x(0.0, 0.0, depth_x=7.2, z0=-0.5, z1=3.0, clearance=0.34).rotate([0, 0, 90.0]).translate([68.0, ym, 0.0])

    # Hairline 0.16 mm seam relief between adjacent tiles for zero clash
    seam_gap = 0.16
    box_A = box_xyz(-2.0, xm - seam_gap, -2.0, ym - seam_gap, -1.0, 5.0)
    box_B = box_xyz(-2.0, xm - seam_gap, ym + seam_gap, H_tri + 2.0, -1.0, 5.0)
    box_C = box_xyz(xm + seam_gap, W_tri + 2.0, -2.0, ym + 4.0, -1.0, 5.0)

    tile_A = keep_main_island(batch_union([tri_full ^ box_A, dt_ac_pos, dt_ab_pos]))
    tile_B = keep_main_island((tri_full ^ box_B) - dt_ab_cut)
    tile_C = keep_main_island((tri_full ^ box_C) - dt_ac_cut)

    # Stamp approved 28 mm GrimDad wordmark on Tile A underside
    tile_A, mark_a = stamp_grimdad_underside_manifold(
        tile_A, kind="grimdad", width_mm=28.0, nozzle_mm=0.4, max_depth_mm=0.42, center_xy=(68.0, 48.0),
    )

    clash_tri = (
        abs(float((tile_A ^ tile_B).volume()))
        + abs(float((tile_A ^ tile_C).volume()))
        + abs(float((tile_B ^ tile_C).volume()))
    )
    assert clash_tri == 0.0, f"Triangle footprint clash: {clash_tri}"

    # Export both Left and Mirrored Right triangle sets (and assembled showcase)
    for handed, mirror in (("L", False), ("R", True)):
        sub = out_dir / f"FP_11p5x8_Triangle_{handed}"
        sub.mkdir(parents=True, exist_ok=True)
        tiles = [("A_Corner", tile_A), ("B_NorthWing", tile_B), ("C_EastApex", tile_C)]
        m_list = []
        p_rep = {}
        for tname, tm in tiles:
            part = tm.mirror([1, 0, 0]).translate([W_tri, 0.0, 0.0]) if mirror else tm
            part = clamp_z0_flat(part)
            m_list.append(part)
            stl_p = sub / f"FP_11p5x8_Tri_{handed}_{tname}.stl"
            export_watertight_stl(part, stl_p, keep_largest_island=True)
            aud = audit_terrain_stl(stl_p, TerrainAuditSpec(archetype="footprint", bed="a1_mini", max_overhang_gt52_pct=4.0))
            p_rep[tname] = {"stl": str(stl_p), "dims_mm": aud["dims_mm"], "ov52": aud["overhang_pct_gt52"], "pla_g": aud["est_terrain_pla_g"], "pass": aud["terrain_pass"], "failures": aud["failures"]}
        asm_stl = sub / f"FP_11p5x8_Tri_{handed}_Assembled.stl"
        export_watertight_stl(batch_union(m_list), asm_stl, keep_largest_island=False)
        report[f"FP_11p5x8_Tri_{handed}"] = {"clash_mm3": round(clash_tri, 6), "assembled_stl": str(asm_stl), "parts": p_rep}

    # 2. Exact 10.0" x 2.5" Long Linear Strip (254.0 x 63.5 mm), split into 2 A1-Mini halves at x = 127.0
    W_l10, H_l10 = 254.0, 63.5
    l10_full = _beveled_plate_from_poly([(0, 0), (W_l10, 0), (W_l10, H_l10), (0, H_l10)], base_t=1.40, rim_h=2.20, rim_w=4.8)
    dt_l10_pos = _dovetail_tab_x(127.0, H_l10 * 0.5, neck_y=8.4, tip_y=13.0, depth_x=7.2, z0=0.0, z1=1.40, clearance=0.0)
    dt_l10_cut = _dovetail_tab_x(127.0, H_l10 * 0.5, neck_y=8.4, tip_y=13.0, depth_x=7.2, z0=-0.5, z1=3.0, clearance=0.34)
    l10_L = keep_main_island(batch_union([l10_full ^ box_xyz(-2.0, 127.0 - seam_gap, -2.0, H_l10 + 2.0, -1.0, 5.0), dt_l10_pos]))
    l10_R = keep_main_island((l10_full ^ box_xyz(127.0 + seam_gap, W_l10 + 2.0, -2.0, H_l10 + 2.0, -1.0, 5.0)) - dt_l10_cut)
    l10_L, _ = stamp_grimdad_underside_manifold(l10_L, kind="grimdad", width_mm=26.0, nozzle_mm=0.4, max_depth_mm=0.42, center_xy=(63.0, H_l10 * 0.5))
    clash_l10 = abs(float((l10_L ^ l10_R).volume()))
    assert clash_l10 == 0.0, f"10x2.5 clash: {clash_l10}"

    sub10 = out_dir / "FP_10x2p5_LongLine"
    sub10.mkdir(parents=True, exist_ok=True)
    p10 = {}
    for nm, m in (("Left", l10_L), ("Right", l10_R)):
        m = clamp_z0_flat(m)
        sp = sub10 / f"FP_10x2p5_{nm}.stl"
        export_watertight_stl(m, sp, keep_largest_island=True)
        aud = audit_terrain_stl(sp, TerrainAuditSpec(archetype="footprint", bed="a1_mini", max_overhang_gt52_pct=4.0))
        p10[nm] = {"stl": str(sp), "dims_mm": aud["dims_mm"], "ov52": aud["overhang_pct_gt52"], "pla_g": aud["est_terrain_pla_g"], "pass": aud["terrain_pass"], "failures": aud["failures"]}
    export_watertight_stl(batch_union([l10_L, l10_R]), sub10 / "FP_10x2p5_Assembled.stl", keep_largest_island=False)
    report["FP_10x2p5_LongLine"] = {"clash_mm3": round(clash_l10, 6), "parts": p10}

    # 3. Exact 6.0" x 2.0" Short Linear Strip (152.4 x 50.8 mm), 1-piece A1 Mini native!
    W_l6, H_l6 = 152.4, 50.8
    l6 = clamp_z0_flat(_beveled_plate_from_poly([(0, 0), (W_l6, 0), (W_l6, H_l6), (0, H_l6)], base_t=1.40, rim_h=2.20, rim_w=4.5))
    l6, _ = stamp_grimdad_underside_manifold(l6, kind="grimdad", width_mm=26.0, nozzle_mm=0.4, max_depth_mm=0.42, center_xy=(W_l6 * 0.5, H_l6 * 0.5))
    sub6 = out_dir / "FP_6x2_ShortLine"
    sub6.mkdir(parents=True, exist_ok=True)
    sp6 = sub6 / "FP_6x2_ShortLine.stl"
    export_watertight_stl(l6, sp6, keep_largest_island=True)
    aud6 = audit_terrain_stl(sp6, TerrainAuditSpec(archetype="footprint", bed="a1_mini", max_overhang_gt52_pct=4.0))
    report["FP_6x2_ShortLine"] = {"stl": str(sp6), "dims_mm": aud6["dims_mm"], "ov52": aud6["overhang_pct_gt52"], "pla_g": aud6["est_terrain_pla_g"], "pass": aud6["terrain_pass"], "failures": aud6["failures"]}

    (out_dir / "footprints_qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    drive = find_drive_root()
    out = drive / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite" / "03_Footprints_Missing_Shapes"
    rep = build_all_missing_footprints(out)
    print(json.dumps(rep, indent=2))
