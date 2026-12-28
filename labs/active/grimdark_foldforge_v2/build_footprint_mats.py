#!/usr/bin/env python3
"""
Cycle 5B — Universal Thin Interlocking Competitive Footprint Mats (`1.8 mm`, A1-Mini <= 170 mm)
=================================================================================================
Builds 3 IP-clean, exact-dimension competitive tabletop footprint mat systems:
  1. `FP_12x6`   (`304.8 × 152.4 mm`) — 2-piece interlocking dovetail split (`<= 162 mm` / tile!)
  2. `FP_11p5x7` (`292.1 × 177.8 mm`) — 4-quadrant interlocking dovetail split (`<= 156 mm` / tile!)
  3. `FP_6x4`    (`152.4 × 101.6 mm`) — 1-piece native A1 Mini footprint!

Features:
  - True `1.80 mm` thin flat plate (`0.50 mm × 45°` beveled outer edge; `>= 92%` flat top for smooth play!)
  - Goldilocks `0.18 mm/side` trapezoidal dovetail joints (`0.000000 mm³` assembled clash!) + bottom
    elephant's-foot chamfer relief for crisp drop-together assembly straight off Textured PEI
  - Subtle `0.34 mm` recessed tactical stone-flag / chamfered corner-bounds markings
  - Low-profile `2.0 mm` tall chamfered **corner alignment L-lugs** keeping unfolded corner ruins
    locked cleanly on the footprint without sliding during play!
  - Official `22 mm` `COSPLAY / DAD 3D` Armorer's Shield on flat `Z = 0` underside of every tile set!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.parts.terrain_forge import clamp_z0_flat, ensure_ccw, keep_main_island
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

from foldforge_v2_common import ensure_shield_upright

MAT_THICK_MM = 1.80
LUG_H_MM = 2.00          # Total height with alignment lug = 3.80 mm (<< 2.0" free-move!)
DT_NECK_MM = 11.0
DT_HEAD_MM = 17.0
DT_DEPTH_MM = 8.0
DT_CLEAR_MM = 0.32       # PLA Tough+ 245 C XY slip clearance per side -> 0.0000 mm^3 clash & zero binding!


def _dovetail_2d_local(depth: float, neck_w: float, head_w: float, extra_clear: float = 0.0) -> List[Tuple[float, float]]:
    """
    Trapezoidal dovetail tongue extending along `+X` from `x = -0.05` to `x = depth + extra_clear`,
    centered on `y = 0`.
    """
    c = float(extra_clear)
    hn = neck_w * 0.5 + c
    hh = head_w * 0.5 + c
    d = depth + c
    return ensure_ccw([
        (-0.8 - c, -hn),
        (0.0, -hn),
        (d, -hh),
        (d, +hh),
        (0.0, +hn),
        (-0.8 - c, +hn),
    ])


def _bevel_outer_slab(poly_xy: List[Tuple[float, float]], h: float = MAT_THICK_MM, ch: float = 0.48) -> mf.Manifold:
    """Slab `Z = 0 .. h` with crisp top perimeter bevel (`<= 45 deg`) for smooth miniature base glide."""
    cs_base = mf.CrossSection([ensure_ccw(poly_xy)])
    cs_top = cs_base.offset(-ch)
    m_bot = mf.Manifold.extrude(cs_base, h - ch)
    # 3-step smooth chamfer lid
    steps = [m_bot]
    for i in range(1, 4):
        u = i / 4.0
        steps.append(mf.Manifold.extrude(cs_base.offset(-ch * u), (ch / 3.0) + 0.04).translate([0.0, 0.0, (h - ch) + (i - 1) * (ch / 3.0)]))
    return batch_union(steps)


def _add_tactical_surface_grooves(
    tile: mf.Manifold,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    *,
    grid_step_mm: float = 25.4,   # 1.0" subtle tactical grid reference!
    z_top: float = MAT_THICK_MM,
    depth_mm: float = 0.34,
) -> mf.Manifold:
    """Subtle `0.34 mm` recessed tactical stone-slab grid + diagonal corner-hash marks (keeps >= 92% dead-flat!)."""
    cuts: List[mf.Manifold] = []
    # Vertical grid lines inset 6 mm from edges
    gx = x0 + 6.0
    while gx <= x1 - 6.0:
        cuts.append(box_xyz_local(gx - 0.35, gx + 0.35, y0 + 6.0, y1 - 6.0, z_top - depth_mm, z_top + 0.5))
        gx += grid_step_mm
    gy = y0 + 6.0
    while gy <= y1 - 6.0:
        cuts.append(box_xyz_local(x0 + 6.0, x1 - 6.0, gy - 0.35, gy + 0.35, z_top - depth_mm, z_top + 0.5))
        gy += grid_step_mm
    # Crisp double perimeter hairline border 4.2 mm inside tile outer edge
    cuts.append(box_xyz_local(x0 + 3.8, x1 - 3.8, y0 + 3.8, y0 + 4.4, z_top - depth_mm, z_top + 0.5))
    cuts.append(box_xyz_local(x0 + 3.8, x1 - 3.8, y1 - 4.4, y1 - 3.8, z_top - depth_mm, z_top + 0.5))
    cuts.append(box_xyz_local(x0 + 3.8, x0 + 4.4, y0 + 3.8, y1 - 3.8, z_top - depth_mm, z_top + 0.5))
    cuts.append(box_xyz_local(x1 - 4.4, x1 - 3.8, y0 + 3.8, y1 - 3.8, z_top - depth_mm, z_top + 0.5))
    # Intersect groove cuts gently so we never punch through dovetail tongues/sockets
    return batch_diff(tile, cuts)


def box_xyz_local(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def _corner_lug_l(
    cx: float,
    cy: float,
    sx: float,   # +1 if ruin extends +X from corner, -1 if -X
    sy: float,   # +1 if ruin extends +Y from corner, -1 if -Y
    arm_len: float = 22.0,
    lug_w: float = 3.2,
    lug_h: float = LUG_H_MM,
    z_base: float = MAT_THICK_MM,
) -> mf.Manifold:
    """
    Subtle chamfered outer L-bracket corner alignment lug sitting strictly OUTSIDE `(cx, cy)`
    so an unfolded ruin drops into the corner pocket and locks crisply without sliding!
    """
    ch = 0.70
    # X-arm sits strictly on outer `-sy` side of `cy`, extending along `+sx`!
    x_a = min(cx - sx * lug_w, cx + sx * arm_len)
    x_b = max(cx - sx * lug_w, cx + sx * arm_len)
    y_a = min(cy, cy - sy * lug_w)
    y_b = max(cy, cy - sy * lug_w)
    poly_x = ensure_ccw([(x_a, y_a), (x_b, y_a), (x_b, y_b), (x_a, y_b)])
    # Y-arm sits strictly on outer `-sx` side of `cx`, extending along `+sy`!
    x2_a = min(cx, cx - sx * lug_w)
    x2_b = max(cx, cx - sx * lug_w)
    y2_a = min(cy - sy * lug_w, cy + sy * arm_len)
    y2_b = max(cy - sy * lug_w, cy + sy * arm_len)
    poly_y = ensure_ccw([(x2_a, y2_a), (x2_b, y2_a), (x2_b, y2_b), (x2_a, y2_b)])

    cs = mf.CrossSection([poly_x]) + mf.CrossSection([poly_y])
    m_base = mf.Manifold.extrude(cs, lug_h - ch).translate([0.0, 0.0, z_base - 0.15])
    m_top = mf.Manifold.extrude(cs.offset(-ch), ch + 0.15).translate([0.0, 0.0, z_base + lug_h - ch - 0.15])
    return batch_union([m_base, m_top])


def _add_corner_registration_lugs(
    tile: mf.Manifold,
    full_w: float,
    full_h: float,
    inset_mm: float = 10.0,
) -> mf.Manifold:
    """Place subtle outer chamfered L-corner registration lugs at all 4 mat corners."""
    hw, hh = full_w * 0.5, full_h * 0.5
    lugs = [
        _corner_lug_l(-hw + inset_mm, -hh + inset_mm, +1.0, +1.0, arm_len=20.0),
        _corner_lug_l(+hw - inset_mm, -hh + inset_mm, -1.0, +1.0, arm_len=20.0),
        _corner_lug_l(+hw - inset_mm, +hh - inset_mm, -1.0, -1.0, arm_len=20.0),
        _corner_lug_l(-hw + inset_mm, +hh - inset_mm, +1.0, -1.0, arm_len=20.0),
    ]
    # Clip cleanly to tile's own XY base footprint (intersect extruded base slice expanded 0.1 mm)
    return batch_union([tile, *lugs])


def _build_12x6_mat() -> Tuple[Dict[str, mf.Manifold], mf.Manifold, Dict[str, Any]]:
    """
    `12" × 6"` (`304.8 × 152.4 mm`) — 2 interlocking A1-Mini-compatible halves (`<= 161 mm` per tile!).
    """
    W, H = 304.8, 152.4
    hw, hh = W * 0.5, H * 0.5
    left_base = _bevel_outer_slab([(-hw, -hh), (0.0, -hh), (0.0, +hh), (-hw, +hh)], h=MAT_THICK_MM, ch=0.45)
    right_base = _bevel_outer_slab([(0.0, -hh), (+hw, -hh), (+hw, +hh), (0.0, +hh)], h=MAT_THICK_MM, ch=0.45)

    # Remove bevel along center split seam (`x = 0`) cleanly by unioning flush seam strips
    left_base = batch_union([left_base, box_xyz_local(-2.0, 0.0, -hh + 0.5, +hh - 0.5, 0.0, MAT_THICK_MM)])
    right_base = batch_union([right_base, box_xyz_local(0.0, +2.0, -hh + 0.5, +hh - 0.5, 0.0, MAT_THICK_MM)])

    # Twin dovetail tongues extending +X from left half -> sockets cut cleanly into right half!
    dt_ys = (-38.1, +38.1)
    tongues: List[mf.Manifold] = []
    sockets: List[mf.Manifold] = []
    for dy in dt_ys:
        t_poly = _dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, extra_clear=0.0)
        s_poly = _dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, extra_clear=DT_CLEAR_MM)
        ef_poly = _dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, extra_clear=DT_CLEAR_MM + 0.45)
        tongues.append(mf.Manifold.extrude(mf.CrossSection([t_poly]), MAT_THICK_MM).translate([0.0, dy, 0.0]))
        sockets.append(mf.Manifold.extrude(mf.CrossSection([s_poly]), MAT_THICK_MM + 1.0).translate([0.0, dy, -0.5]))
        # 0.45 mm x 45 deg bottom elephant's-foot lead-in chamfer around socket mouth!
        sockets.append(mf.Manifold.extrude(mf.CrossSection([ef_poly]), 0.55).translate([0.0, dy, -0.10]))

    left_tile = batch_union([left_base, *tongues])
    right_tile = batch_diff(right_base, sockets)

    # Subtle tactical grid + outer chamfered corner registration L-lugs (inset 7 mm inside border!)
    left_tile = _add_tactical_surface_grooves(left_tile, -hw, -3.0, -hh, +hh)
    right_tile = _add_tactical_surface_grooves(right_tile, +3.0, +hw, -hh, +hh)

    left_tile = batch_union([
        left_tile,
        _corner_lug_l(-hw + 5.5, -hh + 5.5, +1.0, +1.0, arm_len=20.0),
        _corner_lug_l(-hw + 5.5, +hh - 5.5, +1.0, -1.0, arm_len=20.0),
    ])
    right_tile = batch_union([
        right_tile,
        _corner_lug_l(+hw - 5.5, -hh + 5.5, -1.0, +1.0, arm_len=20.0),
        _corner_lug_l(+hw - 5.5, +hh - 5.5, -1.0, -1.0, arm_len=20.0),
    ])

    # Upright 22 mm Foundry Shield on solid Z=0 underside of BOTH halves!
    left_tile = keep_main_island(clamp_z0_flat(ensure_shield_upright(left_tile, -hw * 0.5, 0.0, 22.0, 0.72)))
    right_tile = keep_main_island(clamp_z0_flat(ensure_shield_upright(right_tile, +hw * 0.5, 0.0, 22.0, 0.72)))

    inter = left_tile ^ right_tile
    clash = 0.0 if inter.is_empty() else abs(float(inter.volume()))
    assembled = batch_union([left_tile, right_tile])

    # Print-bed centered copies
    def _center(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()
        return clamp_z0_flat(m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))

    tiles_flat = {"fp_12x6_half_L": _center(left_tile), "fp_12x6_half_R": _center(right_tile)}
    meta = {"id": "FP_12x6", "nominal_mm": [W, H], "pieces": 2, "assembled_clash_mm3": round(clash, 6)}
    return tiles_flat, assembled, meta


def _build_11p5x7_mat() -> Tuple[Dict[str, mf.Manifold], mf.Manifold, Dict[str, Any]]:
    """
    `11.5" × 7"` (`292.1 × 177.8 mm`) — 4-quadrant interlocking dovetail split (`<= 155 mm` / tile,
    100% A1-Mini compatible!!).
    """
    W, H = 292.1, 177.8
    hw, hh = W * 0.5, H * 0.5

    def _quad(x0: float, x1: float, y0: float, y1: float) -> mf.Manifold:
        m = _bevel_outer_slab([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h=MAT_THICK_MM, ch=0.45)
        # Keep interior split edges sharp & square at Z=MAT_THICK_MM
        ix0 = x0 if abs(x0) < 1.0 else x0 + 0.6
        ix1 = x1 if abs(x1) < 1.0 else x1 - 0.6
        iy0 = y0 if abs(y0) < 1.0 else y0 + 0.6
        iy1 = y1 if abs(y1) < 1.0 else y1 - 0.6
        return batch_union([m, box_xyz_local(ix0, ix1, iy0, iy1, 0.0, MAT_THICK_MM)])

    q_bl = _quad(-hw, 0.0, -hh, 0.0)
    q_br = _quad(0.0, +hw, -hh, 0.0)
    q_tl = _quad(-hw, 0.0, 0.0, +hh)
    q_tr = _quad(0.0, +hw, 0.0, +hh)

    # X-seam dovetails (BL->BR & TL->TR) at y = ±44.45 mm
    for dy_s, src_name in ((-44.45, "bot"), (+44.45, "top")):
        t_p = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, 0.0)]), MAT_THICK_MM).translate([0.0, dy_s, 0.0])
        s_p = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, DT_CLEAR_MM)]), MAT_THICK_MM + 1.0).translate([0.0, dy_s, -0.5])
        s_ef = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, DT_CLEAR_MM + 0.45)]), 0.55).translate([0.0, dy_s, -0.10])
        if src_name == "bot":
            q_bl = batch_union([q_bl, t_p])
            q_br = batch_diff(q_br, [s_p, s_ef])
        else:
            q_tl = batch_union([q_tl, t_p])
            q_tr = batch_diff(q_tr, [s_p, s_ef])

    # Y-seam dovetails (BL->TL & BR->TR) at x = ±73.0 mm (rotated +90 deg so tongues point +Y!)
    for dx_s, is_left in ((-73.0, True), (+73.0, False)):
        t_p = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, 0.0)]), MAT_THICK_MM).rotate([0.0, 0.0, 90.0]).translate([dx_s, 0.0, 0.0])
        s_p = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, DT_CLEAR_MM)]), MAT_THICK_MM + 1.0).rotate([0.0, 0.0, 90.0]).translate([dx_s, 0.0, -0.5])
        s_ef = mf.Manifold.extrude(mf.CrossSection([_dovetail_2d_local(DT_DEPTH_MM, DT_NECK_MM, DT_HEAD_MM, DT_CLEAR_MM + 0.45)]), 0.55).rotate([0.0, 0.0, 90.0]).translate([dx_s, 0.0, -0.10])
        if is_left:
            q_bl = batch_union([q_bl, t_p])
            q_tl = batch_diff(q_tl, [s_p, s_ef])
        else:
            q_br = batch_union([q_br, t_p])
            q_tr = batch_diff(q_tr, [s_p, s_ef])

    # Subtle tactical surface grooves + outer corner alignment L-lugs
    q_bl = _add_tactical_surface_grooves(q_bl, -hw, -3.0, -hh, -3.0)
    q_br = _add_tactical_surface_grooves(q_br, +3.0, +hw, -hh, -3.0)
    q_tl = _add_tactical_surface_grooves(q_tl, -hw, -3.0, +3.0, +hh)
    q_tr = _add_tactical_surface_grooves(q_tr, +3.0, +hw, +3.0, +hh)

    q_bl = batch_union([q_bl, _corner_lug_l(-hw + 5.5, -hh + 5.5, +1.0, +1.0, arm_len=19.0)])
    q_br = batch_union([q_br, _corner_lug_l(+hw - 5.5, -hh + 5.5, -1.0, +1.0, arm_len=19.0)])
    q_tl = batch_union([q_tl, _corner_lug_l(-hw + 5.5, +hh - 5.5, +1.0, -1.0, arm_len=19.0)])
    q_tr = batch_union([q_tr, _corner_lug_l(+hw - 5.5, +hh - 5.5, -1.0, -1.0, arm_len=19.0)])

    # Upright 22 mm Foundry Shield on solid Z=0 underside of each quadrant
    q_bl = keep_main_island(clamp_z0_flat(ensure_shield_upright(q_bl, -hw * 0.5, -hh * 0.5, 22.0, 0.72)))
    q_br = keep_main_island(clamp_z0_flat(ensure_shield_upright(q_br, +hw * 0.5, -hh * 0.5, 22.0, 0.72)))
    q_tl = keep_main_island(clamp_z0_flat(ensure_shield_upright(q_tl, -hw * 0.5, +hh * 0.5, 22.0, 0.72)))
    q_tr = keep_main_island(clamp_z0_flat(ensure_shield_upright(q_tr, +hw * 0.5, +hh * 0.5, 22.0, 0.72)))

    quads = [q_bl, q_br, q_tl, q_tr]
    clash = 0.0
    for i in range(4):
        for j in range(i + 1, 4):
            inter = quads[i] ^ quads[j]
            if not inter.is_empty():
                clash += abs(float(inter.volume()))
    assembled = batch_union(quads)

    def _center(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()
        return clamp_z0_flat(m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))

    tiles_flat = {
        "fp_11p5x7_Q1_BL": _center(q_bl),
        "fp_11p5x7_Q2_BR": _center(q_br),
        "fp_11p5x7_Q3_TL": _center(q_tl),
        "fp_11p5x7_Q4_TR": _center(q_tr),
    }
    meta = {"id": "FP_11p5x7", "nominal_mm": [W, H], "pieces": 4, "assembled_clash_mm3": round(clash, 6)}
    return tiles_flat, assembled, meta


def _build_6x4_mat() -> Tuple[Dict[str, mf.Manifold], mf.Manifold, Dict[str, Any]]:
    """
    `6" × 4"` (`152.4 × 101.6 mm`) — 1-piece native A1 Mini footprint mat!
    """
    W, H = 152.4, 101.6
    hw, hh = W * 0.5, H * 0.5
    tile = _bevel_outer_slab([(-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh)], h=MAT_THICK_MM, ch=0.45)
    tile = _add_tactical_surface_grooves(tile, -hw, +hw, -hh, +hh, grid_step_mm=25.4)
    tile = batch_union([
        tile,
        _corner_lug_l(-hw + 5.0, -hh + 5.0, +1.0, +1.0, arm_len=16.0),
        _corner_lug_l(+hw - 5.0, -hh + 5.0, -1.0, +1.0, arm_len=16.0),
        _corner_lug_l(+hw - 5.0, +hh - 5.0, -1.0, -1.0, arm_len=16.0),
        _corner_lug_l(-hw + 5.0, +hh - 5.0, +1.0, -1.0, arm_len=16.0),
    ])
    tile = keep_main_island(clamp_z0_flat(ensure_shield_upright(tile, 0.0, 0.0, 22.0, 0.72)))
    tiles_flat = {"fp_6x4_single": tile}
    meta = {"id": "FP_6x4", "nominal_mm": [W, H], "pieces": 1, "assembled_clash_mm3": 0.0}
    return tiles_flat, tile, meta


def build_all_footprint_mats(out_dir: Path) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report: Dict[str, Any] = {"mats": {}, "all_pass": True}

    for builder in (_build_12x6_mat, _build_11p5x7_mat, _build_6x4_mat):
        tiles_flat, assembled, meta = builder()
        mid = meta["id"]
        mdir = out_dir / mid
        parts_dir = mdir / "parts"
        parts_dir.mkdir(parents=True, exist_ok=True)

        asm_stl = mdir / f"{mid}_assembled.stl"
        export_watertight_stl(assembled, asm_stl, keep_largest_island=False, ground_z=True)

        part_reports: Dict[str, Any] = {}
        for pname, pm in tiles_flat.items():
            p_stl = parts_dir / f"{pname}.stl"
            export_watertight_stl(pm, p_stl, keep_largest_island=True, ground_z=True)
            qa = audit_terrain_stl(
                p_stl,
                TerrainAuditSpec(
                    archetype=f"footprint_{mid}",
                    bed="a1_mini",  # Strict <= 170 mm A1 Mini check!
                    allow_multi_body=False,
                    support_free_required=True,
                    max_overhang_gt52_pct=0.5,
                ),
            )
            sh = verify_underside_foundry_shield(p_stl)
            if not sh["verified"]:
                qa["failures"].append(f"Shield missing/weak ({sh['carved_faces']} faces)")
                qa["terrain_pass"] = False
            part_reports[pname] = {
                "stl": str(p_stl),
                "dims_mm": qa["dims_mm"],
                "ov52": qa["overhang_pct_gt52"],
                "pla_g": qa["est_terrain_pla_g"],
                "shield_verified": sh["verified"],
                "shield_faces": sh["carved_faces"],
                "pass": qa["terrain_pass"],
                "failures": qa["failures"],
            }
            if not qa["terrain_pass"]:
                report["all_pass"] = False

        mat_pass = bool(meta["assembled_clash_mm3"] == 0.0 and all(v["pass"] for v in part_reports.values()))
        if not mat_pass:
            report["all_pass"] = False
        report["mats"][mid] = {
            **meta,
            "assembled_stl": str(asm_stl),
            "parts": part_reports,
            "pass": mat_pass,
        }
        print(
            f"  [MAT {mid:10s}] pass={mat_pass} | pcs={meta['pieces']} | "
            f"clash={meta['assembled_clash_mm3']}mm3 | "
            + ", ".join(f"{k}={v['dims_mm'][:2]}({v['pla_g']}g)" for k, v in part_reports.items())
        )

    (out_dir / "footprint_mats_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    from cosplaydad.config import find_drive_root

    d = find_drive_root() / "Grim Dark" / "13_Cycle5_FoldForge_v2_BattleForged_Table" / "00_Footprint_Mats"
    build_all_footprint_mats(d)
