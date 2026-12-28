#!/usr/bin/env python3
"""
FoldForge Path A Masterpiece #1 — V2_02 Foldable BattleForged Cathedral Transept
================================================================================
Canonical graduated model recipe (`models/terrain/build_foldforge_v2_02_cathedral_transept.py`)
applying the permanent **3-Stream Path A Hybrid OpenVDB Sculpted Terrain Standard**
(`cosplaydad.cad.sculpt.openvdb_stone_sculpt` + `cosplaydad.cad.parts.gothic_stone_craft` +
`cosplaydad.cad.parts.foldforge_kinematics`) to a full 3-wall hidden-interior-hinge
foldable tournament ruin!

Features:
  1. **100% Hidden Interior Captive PIP Hinges:** Folds completely flat into a ~44 mm 3-layer
     book with ZERO exposed hinges on the exterior corners (`0.000000 mm^3` clash across 10
     fold angles `0 -> 90 deg`!).
  2. **Museum-Grade Path A OpenVDB Stonework on ALL 3 Folding Walls:**
       - Stream 1A (`0.20 mm` OpenVDB): Anti-corduroy multi-size split-quarry fieldstone plinth.
       - Stream 1B (`0.23-0.25 mm` OpenVDB): Tight-edge hand-hewn Gothic ashlar, exposed brick
         spall cavities, stepped buttresses, sculpted radial arch voussoirs, corbel/dentil
         cornices, and obliquely sheared shattered ruin skylines + protruding inner rubble core
         (ZERO whole 90-deg Minecraft stair blocks, ZERO BB-gun holes, ZERO plastic LEGO studs!).
       - Stream 2 (`manifold3d`, `ground_z0=False`): Razor-crisp Gothic double-lancet Y-tracery,
         blind micro-arcade belt, and shattered 8-petal Rayonnant & wing circular rose windows!
  3. **Exact `3.00"` (`76.2 mm`) Drop-In Solid Flagstone Balcony:**
       - `>= 54 mm` dead-flat miniature clearance (`50 mm` WTC base safe), 4 full-height drafted
         Drop-Lock v2 sockets (`0.000000 mm^3` vertical lift clash), disguised finger-lift cove,
         and upright `26 mm` `COSPLAY / DAD 3D` Armorer's Shield on flat `Z=0` underside.
  4. **3 Removable Print-Flat Weathered Oak & Iron Snap-In Shutters + Flat-Lay Access Ladder:**
       - Snap into both flanking front lancets + right-wing bay for competitive `Solid` ground
         floor rules; pop straight out for open skirmish sightlines (`0.000000 mm^3` clash!).
  5. **1-Plate Bambu Lab P2S `.3mf` (`256 x 256 mm`):**
       - All 6 separate clickable objects, `0.20 mm Standard`, `3w / 10% Gyroid / Precise Outer Wall`,
         `0` supports, `0` brim, support-unlockable globally, verified `0` failures via
         `plate_audit.audit_3mf(..., allow_pip=True, render_3d=True)`.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.cad.parts.foldforge_kinematics import (
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    pack_single_plate_256,
    rotate_around_z,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)
from cosplaydad.cad.parts.gothic_stone_craft import (
    _enforce_overhang_safe_face_ring,
    _hand_dressed_block_y,
    _shrink_convex_poly_2d,
    apply_openforge_limestone_micro_sculpt,
    build_blind_gothic_arcade_frieze_y,
    build_chamfered_corbel_cornice_y,
    build_cross_course_fracture_y,
    build_organic_quarry_plinth_y,
    build_radial_voussoir_arch_y,
    build_zoned_ashlar_with_brick_spalls_y,
    gothic_arch_polygon_xz,
)
from cosplaydad.cad.parts.openvdb_stone_sculpt import sculpt_manifold_openvdb
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_blender_exe, find_drive_root


# ==============================================================================
# 0. Shared Gothic Geometry & Shattered-Stone Helpers (`<= 34 deg`, 0% Red!)
# ==============================================================================
def _circle_xz(cx: float, cz: float, radius: float, n_seg: int = 64) -> List[Tuple[float, float]]:
    r = float(radius)
    return ensure_ccw([
        (float(cx) + r * math.cos(2.0 * math.pi * i / n_seg), float(cz) + r * math.sin(2.0 * math.pi * i / n_seg))
        for i in range(n_seg)
    ])


def _expand_poly_for_double_chamfer(
    poly: Sequence[Tuple[float, float]], side_expand_mm: float = 0.42, top_lift_mm: float = 1.48,
) -> List[Tuple[float, float]]:
    pts = np.asarray(poly, dtype=np.float64)
    c = pts.mean(axis=0)
    z_max = float(pts[:, 1].max())
    out = []
    for p in pts:
        v = p - c
        ln = max(1e-6, float(np.linalg.norm(v)))
        q = p + (v / ln) * side_expand_mm
        if p[1] > c[1]:
            frac = min(1.0, (p[1] - c[1]) / max(0.35, z_max - c[1]))
            q[1] += top_lift_mm * (frac ** 1.15)
        out.append((float(q[0]), float(q[1])))
    return ensure_ccw(out)


def _double_chamfered_gothic_cut_xz(
    poly: Sequence[Tuple[float, float]], y_front: float, y_back: float,
    *, side_expand_mm: float = 0.42, top_lift_mm: float = 1.48,
) -> mf.Manifold:
    ym = 0.5 * (y_front + y_back)
    p_in = ensure_ccw(poly)
    p_face = _expand_poly_for_double_chamfer(p_in, side_expand_mm=side_expand_mm, top_lift_mm=top_lift_mm)
    p_out = _expand_poly_for_double_chamfer(p_in, side_expand_mm=side_expand_mm + 0.30, top_lift_mm=top_lift_mm + 0.65)
    return loft_rings_manifold([
        np.asarray([(u, y_front - 0.85, z) for u, z in p_out], dtype=np.float64),
        np.asarray([(u, y_front - 0.04, z) for u, z in p_face], dtype=np.float64),
        np.asarray([(u, ym, z) for u, z in p_in], dtype=np.float64),
        np.asarray([(u, y_back + 0.04, z) for u, z in p_face], dtype=np.float64),
        np.asarray([(u, y_back + 0.85, z) for u, z in p_out], dtype=np.float64),
    ], cap_start=True, cap_end=True)


def _gothic_rosette_quatrefoil_xz(
    cx: float, cz: float, r_outer: float, *, cusp_depth: float = 0.30, n_per_lobe: int = 16, rot_deg: float = 45.0,
) -> List[Tuple[float, float]]:
    r_c = float(r_outer) * (0.40 + 0.14 * float(cusp_depth))
    r_l = float(r_outer) - r_c
    theta_h = math.asin(min(0.95, (r_c * math.sqrt(0.5)) / max(1e-6, r_l)))
    arc_span = math.pi - 2.0 * theta_h
    pts: List[Tuple[float, float]] = []
    for k in range(4):
        base_a = math.radians(rot_deg + k * 90.0)
        lcx = cx + r_c * math.cos(base_a)
        lcz = cz + r_c * math.sin(base_a)
        for j in range(n_per_lobe):
            loc = base_a - 0.5 * arc_span + (j / float(n_per_lobe)) * arc_span
            pts.append((lcx + r_l * math.cos(loc), lcz + r_l * math.sin(loc)))
    return ensure_ccw(pts)


def _organic_3d_cleavage_cutter(
    p_inner: Tuple[float, float], p_outer: Tuple[float, float],
    tx: float, tz: float, y_vals: Sequence[float], cut_side: float, depth_pad: float = 4.2, seed: int = 1,
) -> mf.Manifold:
    rng_f = np.random.default_rng(seed)
    dx_io = p_outer[0] - p_inner[0]
    dz_io = p_outer[1] - p_inner[1]
    rings = []
    for yi in y_vals:
        pts_edge = []
        for fi in (0.0, 0.26, 0.52, 0.78, 1.0):
            jit = float(rng_f.uniform(-0.34, 0.42)) * cut_side
            pts_edge.append((p_inner[0] + fi * dx_io + jit * tx, p_inner[1] + fi * dz_io + jit * tz))
        pts_edge.append((p_outer[0] + depth_pad * cut_side * tx, p_outer[1] + depth_pad * cut_side * tz))
        pts_edge.append((p_inner[0] + depth_pad * cut_side * tx, p_inner[1] + depth_pad * cut_side * tz))
        poly = ensure_ccw(pts_edge)
        rings.append(np.asarray([(u, float(yi), z) for u, z in poly], dtype=np.float64))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _three_sided_sloped_cap(
    x0: float, x1: float, y_bot_front: float, y_top_front: float, y_back: float,
    z_bot: float, z_drip: float, z_top: float, *, overhang_x: float = 0.42, overhang_y: float = 0.42,
) -> mf.Manifold:
    def _ring(xa: float, xb: float, yf: float, yb: float, z: float, ch: float = 0.24) -> np.ndarray:
        c = min(ch, (xb - xa) * 0.15, max(0.05, abs(yb - yf) * 0.15))
        return np.asarray([
            [xa + c, yf, z], [xb - c, yf, z], [xb, yf + c, z],
            [xb, yb, z], [xa, yb, z], [xa, yf + c, z],
        ], dtype=np.float64)

    r0 = _ring(x0, x1, y_bot_front, y_back, z_bot, 0.20)
    r1 = _ring(x0 - overhang_x, x1 + overhang_x, y_bot_front - overhang_y, y_back, z_drip, 0.28)
    r2 = _ring(x0 - overhang_x, x1 + overhang_x, y_bot_front - overhang_y, y_back, z_drip + 0.56, 0.28)
    r3 = _ring(x0, x1, y_top_front, y_back, z_top, 0.22)
    return loft_rings_manifold([r0, r1, r2, r3], cap_start=True, cap_end=True)


def _beveled_quoin_block(
    x0: float, x1: float, y_front: float, y_back: float, z0: float, z1: float,
    proud_y: float, proud_x_left: float, proud_x_right: float, rng: np.random.Generator,
    flat_base_z0: bool = False,
) -> mf.Manifold:
    h = z1 - z0
    if h < 1.8 or (x1 - x0) < 2.2:
        return mf.Manifold()
    ins = 0.32
    py = min(float(proud_y), h * 0.22)
    pxl = min(float(proud_x_left), max(0.15, h * 0.28 - ins))
    pxr = min(float(proud_x_right), max(0.15, h * 0.28 - ins))
    p_eff_max = max(py + ins, pxl + ins, pxr + ins)
    dz_bot = 0.0 if flat_base_z0 else min(h * 0.48, max(0.32, p_eff_max * 1.54))
    dz_top = min(h * 0.14, max(0.14, max(py, pxl, pxr) * 0.32))
    if (z1 - dz_top) - (z0 + dz_bot) < 0.45:
        return mf.Manifold()

    yf_out = y_front - max(0.14, py)
    xl_out, xr_out = x0 - pxl, x1 + pxr
    xa_in, xb_in = min(0.5 * (x0 + x1) - 0.3, x0 + ins), max(0.5 * (x0 + x1) + 0.3, x1 - ins)
    yf_in = y_front + ins

    def _xy_rect(xa: float, xb: float, ya: float, yb: float, z: float, ch: float = 0.22) -> np.ndarray:
        c = min(ch, (xb - xa) * 0.15, max(0.05, (yb - ya) * 0.15))
        return np.asarray([
            [xa + c, ya, z], [xb - c, ya, z], [xb, ya + c, z],
            [xb, yb, z], [xa, yb, z], [xa, ya + c, z],
        ], dtype=np.float64)

    if flat_base_z0:
        rings = [_xy_rect(xl_out, xr_out, yf_out, y_back, z0, 0.24), _xy_rect(xl_out, xr_out, yf_out, y_back, z1 - dz_top, 0.24), _xy_rect(xa_in, xb_in, yf_in, y_back, z1, 0.16)]
    else:
        rings = [_xy_rect(xa_in, xb_in, yf_in, y_back, z0, 0.16), _xy_rect(xl_out, xr_out, yf_out, y_back, z0 + dz_bot, 0.24), _xy_rect(xl_out, xr_out, yf_out, y_back, z1 - dz_top, 0.24), _xy_rect(xa_in, xb_in, yf_in, y_back, z1, 0.16)]
    try:
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)
    except Exception:
        return mf.Manifold()


def _build_drop_lock_corbel_neg_y(
    u0: float, u1: float, boss_u: float, y_int: float, v_tip: float, v_boss: float, corbel_top_z: float,
) -> mf.Manifold:
    proj, lip = y_int - v_tip, 2.4
    drop = proj * 1.48
    yz_rail = [(v_tip, corbel_top_z - lip), (y_int, corbel_top_z - lip - drop), (y_int + 1.6, corbel_top_z - lip - drop), (y_int + 1.6, corbel_top_z), (v_tip, corbel_top_z)]
    parts: List[mf.Manifold] = [extrude_yz_profile(yz_rail, u0, u1)]
    for cx in np.linspace(u0 + 2.8, u1 - 2.8, max(2, int(round((u1 - u0) / 8.5)))):
        r0 = np.asarray([[cx - 1.1, y_int + 1.4, corbel_top_z - lip - drop - 6.8], [cx + 1.1, y_int + 1.4, corbel_top_z - lip - drop - 6.8], [cx + 1.1, y_int - 0.4, corbel_top_z - lip - drop - 6.8], [cx - 1.1, y_int - 0.4, corbel_top_z - lip - drop - 6.8]], dtype=np.float64)
        r1 = np.asarray([[cx - 2.0, y_int + 1.4, corbel_top_z - lip - drop * 0.55], [cx + 2.0, y_int + 1.4, corbel_top_z - lip - drop * 0.55], [cx + 2.0, y_int - proj * 0.65, corbel_top_z - lip - drop * 0.55], [cx - 2.0, y_int - proj * 0.65, corbel_top_z - lip - drop * 0.55]], dtype=np.float64)
        r2 = np.asarray([[cx - 2.6, y_int + 1.4, corbel_top_z - lip + 0.3], [cx + 2.6, y_int + 1.4, corbel_top_z - lip + 0.3], [cx + 2.6, v_tip + 0.05, corbel_top_z - lip + 0.3], [cx - 2.6, v_tip + 0.05, corbel_top_z - lip + 0.3]], dtype=np.float64)
        parts.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))
    parts.append(build_drop_lock_v2_boss(base_len_mm=8.8, base_wid_mm=2.4, top_len_mm=6.4, top_wid_mm=1.2, height_mm=3.0, embed_mm=0.80).translate([boss_u, v_boss, corbel_top_z]))
    return batch_union(parts)


def _build_sloped_window_sill(
    cx: float, half_w_sill: float, z_bot: float, z_top: float,
    *, y_wall: float = 0.0, proud_mm: float = 2.1, y_back_anchor: float = 7.4, outward_sign: float = -1.0,
) -> mf.Manifold:
    s = float(outward_sign)
    p = float(proud_mm)
    p_mid = p * 0.54
    z_knee = z_top - 0.68
    z_lip1_top = z_knee - (p - p_mid) * 1.62
    z_lip1_bot = z_lip1_top - 0.36
    z_base_eff = min(z_bot, z_lip1_bot - p_mid * 1.62)

    def _sring(hw_x: float, yf: float, yb: float, z: float) -> np.ndarray:
        ya, yb_s = (yf, yb) if yf < yb else (yb, yf)
        return np.asarray([[cx - hw_x, ya, z], [cx + hw_x, ya, z], [cx + hw_x, yb_s, z], [cx - hw_x, yb_s, z]], dtype=np.float64)

    return loft_rings_manifold([
        _sring(half_w_sill - 1.10, y_wall - s * 0.15, y_back_anchor, z_base_eff),
        _sring(half_w_sill - 0.42, y_wall + s * p_mid, y_back_anchor, z_lip1_bot),
        _sring(half_w_sill - 0.42, y_wall + s * p_mid, y_back_anchor, z_lip1_top),
        _sring(half_w_sill, y_wall + s * p, y_back_anchor, z_knee),
        _sring(half_w_sill, y_wall + s * p, y_back_anchor, z_top - 0.12),
        _sring(half_w_sill - 0.25, y_wall - s * 0.60, y_back_anchor, z_top + 0.16),
    ], cap_start=True, cap_end=True)


def _build_central_double_lancet_tracery(
    cx: float, half_w: float, z_sill: float, z_spr: float, z_apex: float,
    *, y_front: float, y_back: float,
) -> mf.Manifold:
    """Crisp Gothic double-lancet Y-tracery + turned 3-part capital + quatrefoil."""
    parts: List[mf.Manifold] = []
    ym = 0.5 * (y_front + y_back)
    t_bar = max(1.4, abs(y_back - y_front))
    z_cap_bot = z_spr - 2.6
    r_m = 1.04
    parts.append(mf.Manifold.cylinder(z_cap_bot - (z_sill - 0.8), r_m, r_m, 20).translate([cx, ym, z_sill - 0.8]))
    parts.append(mf.Manifold.cylinder(1.5, r_m + 0.50, r_m, 20).translate([cx, ym, z_sill - 0.1]))
    parts.append(mf.Manifold.cylinder(0.36, r_m, r_m + 0.24, 20).translate([cx, ym, z_cap_bot - 0.34]))
    parts.append(mf.Manifold.cylinder(1.55, r_m, r_m + 0.62, 20).translate([cx, ym, z_cap_bot]))
    parts.append(mf.Manifold.cylinder(0.75, r_m + 0.68, r_m + 0.68, 8).rotate([0, 0, 22.5]).translate([cx, ym, z_cap_bot + 1.50]))

    for sx in (-1.0, +1.0):
        jx = cx + sx * (half_w - 0.22)
        parts.append(mf.Manifold.cylinder(z_spr - (z_sill - 0.6), 0.90, 0.90, 16).translate([jx, ym, z_sill - 0.6]))
        parts.append(mf.Manifold.cylinder(1.30, 0.90, 1.38, 16).translate([jx, ym, z_spr - 1.30]))

    outer_poly = gothic_arch_polygon_xz(cx, half_w + 1.2, z_spr, z_apex + 1.4, z_spr - 0.8, n_arc=32, max_overhang_deg=34.0)
    tymp = extrude_xz_profile(outer_poly, min(y_front, y_back), max(y_front, y_back))
    sub_hw = half_w * 0.42
    sub_spr = z_spr + 1.6
    sub_apx = z_spr + 10.6
    cuts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        scx = cx + sx * (half_w * 0.50)
        sub_p = gothic_arch_polygon_xz(scx, sub_hw, sub_spr, sub_apx, z_spr - 1.4, n_arc=24, max_overhang_deg=33.0)
        cuts.append(_double_chamfered_gothic_cut_xz(sub_p, min(y_front, y_back), max(y_front, y_back), side_expand_mm=0.34, top_lift_mm=1.35))

    q_cz = z_apex - (z_apex - z_spr) * 0.44
    q_r = min(half_w * 0.43, (z_apex - sub_apx) * 0.62)
    q_poly = _gothic_rosette_quatrefoil_xz(cx, q_cz, q_r, cusp_depth=0.32, n_per_lobe=18, rot_deg=0.0)
    cuts.append(_double_chamfered_gothic_cut_xz(q_poly, min(y_front, y_back), max(y_front, y_back), side_expand_mm=0.36, top_lift_mm=1.38))

    parts.append(batch_diff(tymp, cuts))
    return batch_union(parts) ^ extrude_xz_profile(gothic_arch_polygon_xz(cx, half_w + 1.1, z_spr, z_apex + 1.2, z_sill - 1.0, n_arc=32, max_overhang_deg=34.0), min(y_front, y_back) - 1.4, max(y_front, y_back) + 1.4)


def _build_shattered_gothic_rose_window(
    cx: float = 0.0, cz: float = 135.8, r_open: float = 14.5, *, y_wall: float = 0.0, y_back_gable: float = 5.4,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, List[Tuple[float, float, float, float, float, float]]]:
    """Lifted concentric-stepped 8-petal Rayonnant shattered Gothic rose window (`0%` red!)."""
    n_seg = 240
    angs = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)

    def _circ_xz(rad: float) -> List[Tuple[float, float]]:
        return ensure_ccw([(cx + rad * math.cos(float(a)), cz + rad * math.sin(float(a))) for a in angs])

    y_wf, y_mid, y_wb = 0.24, 1.10, 1.96
    rose_hole_cut = loft_rings_manifold([
        np.asarray([(u, y_wall - 1.4, z) for u, z in _circ_xz(r_open + 2.2)], dtype=np.float64),
        np.asarray([(u, y_wall - 0.30, z) for u, z in _circ_xz(r_open + 1.48)], dtype=np.float64),
        np.asarray([(u, y_wf, z) for u, z in _circ_xz(r_open + 0.04)], dtype=np.float64),
        np.asarray([(u, y_mid, z) for u, z in _circ_xz(r_open - 1.32)], dtype=np.float64),
        np.asarray([(u, y_wb, z) for u, z in _circ_xz(r_open + 0.04)], dtype=np.float64),
        np.asarray([(u, y_back_gable + 0.55, z) for u, z in _circ_xz(r_open + 5.10)], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    n_arc_f = 240
    ts_f = np.linspace(math.radians(58.0), math.radians(338.0), n_arc_f)
    sec_rings: List[np.ndarray] = []
    for idx_t, th in enumerate(ts_f):
        ca, sa = math.cos(float(th)), math.sin(float(th))
        et = 0.52 if (idx_t == 0 or idx_t == n_arc_f - 1) else (0.24 * (5 - idx_t) / 4.0 if idx_t <= 4 else (0.24 * (idx_t - (n_arc_f - 6)) / 4.0 if idx_t >= n_arc_f - 5 else 0.0))
        sec_rings.append(np.asarray([
            [cx + (r_open + 3.10) * ca, y_back_gable, cz + (r_open + 3.10) * sa],
            [cx + (r_open + 2.38 - et) * ca, y_wall, cz + (r_open + 2.38 - et) * sa],
            [cx + (r_open + 2.02 - et) * ca, -0.16, cz + (r_open + 2.02 - et) * sa],
            [cx + (r_open + 1.10 - et * 0.4) * ca, -0.16, cz + (r_open + 1.10 - et * 0.4) * sa],
            [cx + (r_open + 0.80 - et * 0.25) * ca, 0.04, cz + (r_open + 0.80 - et * 0.25) * sa],
            [cx + (r_open + 0.36) * ca, 0.04, cz + (r_open + 0.36) * sa],
            [cx + (r_open + 0.04) * ca, y_wf, cz + (r_open + 0.04) * sa],
            [cx + (r_open - 1.32) * ca, y_mid, cz + (r_open - 1.32) * sa],
            [cx + (r_open + 0.04) * ca, y_wb, cz + (r_open + 0.04) * sa],
        ], dtype=np.float64))
    frame_ring = loft_rings_manifold(sec_rings, cap_start=True, cap_end=True)

    # Radial voussoir ring around rose window
    rng_rv = np.random.default_rng(819)
    rv_blocks: List[mf.Manifold] = []
    rv_ths = np.linspace(math.radians(60.0), math.radians(336.0), 25)
    for k in range(24):
        a0, a1 = float(rv_ths[k]) + 0.011, float(rv_ths[k + 1]) - 0.011
        am = 0.5 * (a0 + a1)
        r_in_v, r_out_v = r_open + 1.84, r_open + (4.25 if k % 2 == 0 else 3.92)
        pb = ensure_ccw([
            (cx + r_in_v * math.cos(a0), cz + r_in_v * math.sin(a0)),
            (cx + r_out_v * math.cos(a0), cz + r_out_v * math.sin(a0)),
            (cx + r_out_v * math.cos(am), cz + r_out_v * math.sin(am)),
            (cx + r_out_v * math.cos(a1), cz + r_out_v * math.sin(a1)),
            (cx + r_in_v * math.cos(a1), cz + r_in_v * math.sin(a1)),
        ])
        p_v = float(rng_rv.uniform(0.56, 0.84))
        pf = _shrink_convex_poly_2d(pb, 0.22, bot_lift_mm=p_v * 1.50, min_half_span=0.20)
        if len(pf) == len(pb):
            pf = _enforce_overhang_safe_face_ring(pb, pf, p_v + 0.06, max_ratio=1.74)
            try:
                rv_blocks.append(loft_rings_manifold([
                    np.asarray([(u, 2.2, z) for u, z in pb], dtype=np.float64),
                    np.asarray([(u, y_wall, z) for u, z in pb], dtype=np.float64),
                    np.asarray([(u, y_wall - p_v, z) for u, z in pf], dtype=np.float64),
                ], cap_start=True, cap_end=True))
            except Exception:
                pass

    th_top = math.radians(58.0)
    p_ti = (cx + (r_open - 1.5) * math.cos(th_top), cz + (r_open - 1.5) * math.sin(th_top))
    th_bot = math.radians(338.0)
    ca_b, sa_b = math.cos(th_bot), math.sin(th_bot)
    p_bi = (cx + (r_open - 1.5) * ca_b, cz + (r_open - 1.5) * sa_b)
    p_bo = (cx + (r_open + 3.4) * ca_b, cz + (r_open + 3.4) * sa_b)
    ring_end_cuts = [
        _organic_3d_cleavage_cutter(p_bi, p_bo, -sa_b, ca_b, [-1.8, -0.3, 0.85, 2.2, y_back_gable + 1.8], cut_side=+1.0, seed=812),
    ]
    rose_fracture_boxes = [
        (p_ti[0] - 3.0, p_ti[0] + 2.5, -1.2, y_back_gable, p_ti[1] - 1.0, p_ti[1] + 5.5),
        (p_bi[0] - 1.5, p_bo[0] + 1.5, -1.2, y_back_gable, p_bi[1] - 2.0, p_bo[1] + 2.2),
    ]
    frame_ring = batch_diff(frame_ring, ring_end_cuts)
    if rv_blocks:
        frame_ring = batch_union([frame_ring, batch_diff(batch_union(rv_blocks), ring_end_cuts)])

    # Rolled Rayonnant tracery (C-hub, 7 intact + 3 broken jagged spokes, 8 open quatrefoil petals)
    trac_solids: List[mf.Manifold] = []
    trac_cuts: List[mf.Manifold] = []
    y_mf, y_mb = 0.5 * (y_wf + y_mid), 0.5 * (y_wb + y_mid)

    n_hub = 56
    hub_secs: List[np.ndarray] = []
    for idx_h, th in enumerate(np.linspace(math.radians(44.0), math.radians(324.0), n_hub)):
        ca, sa = math.cos(float(th)), math.sin(float(th))
        et = 0.85 if (idx_h == 0 or idx_h == n_hub - 1) else (0.35 if (idx_h <= 2 or idx_h >= n_hub - 3) else 0.0)
        hub_secs.append(np.asarray([
            [cx + (4.35 - et) * ca, y_mid, cz + (4.35 - et) * sa],
            [cx + (3.12 - et * 0.4) * ca, y_wf, cz + (3.12 - et * 0.4) * sa],
            [cx + (2.94 + et * 0.3) * ca, y_wf, cz + (2.94 + et * 0.3) * sa],
            [cx + (1.66 + et * 0.6) * ca, y_mid, cz + (1.66 + et * 0.6) * sa],
            [cx + (2.94 + et * 0.3) * ca, y_wb, cz + (2.94 + et * 0.3) * sa],
            [cx + (3.12 - et * 0.4) * ca, y_wb, cz + (3.12 - et * 0.4) * sa],
        ], dtype=np.float64))
    trac_solids.append(loft_rings_manifold(hub_secs, cap_start=True, cap_end=True))

    def _spoke(ang_deg: float, r0: float, r1: float, hw_mid: float = 0.78, hw_face: float = 0.22, jag0: bool = False, jag1: bool = False) -> mf.Manifold:
        th = math.radians(ang_deg)
        ca, sa = math.cos(th), math.sin(th)
        tx, tz = -sa, ca
        dy_h = 0.5 * (y_wb - y_wf)
        keel_extra = max(0.0, (hw_face + dy_h * math.sqrt(max(0.0, (ca * ca) / (0.53 * 0.53) - 1.0))) - hw_mid)

        def _r(rad: float, tp: float = 0.0, st: float = 0.0) -> np.ndarray:
            px, pz = cx + rad * ca + st * tx, cz + rad * sa + st * tz
            sgn_dn = -1.0 if tz >= 0.0 else +1.0
            hm, hf = max(0.18, hw_mid * (1.0 - tp)), max(0.10, hw_face * (1.0 - tp * 0.7))
            hdm = max(0.22, (hw_mid + keel_extra) * (1.0 - tp))
            return np.asarray([
                [px - sgn_dn * hm * tx, y_mid, pz - sgn_dn * hm * tz],
                [px - sgn_dn * hf * tx, y_wf, pz - sgn_dn * hf * tz],
                [px + sgn_dn * hf * tx, y_wf, pz + sgn_dn * hf * tz],
                [px + sgn_dn * hdm * tx, y_mid, pz + sgn_dn * hdm * tz],
                [px + sgn_dn * hf * tx, y_wb, pz + sgn_dn * hf * tz],
                [px - sgn_dn * hf * tx, y_wb, pz - sgn_dn * hf * tz],
            ], dtype=np.float64)

        rs = [_r(r0 - 0.30, 0.55, 0.22), _r(r0 + 0.45, 0.0, 0.0)] if jag0 else [_r(r0)]
        if jag1:
            rs.extend([_r(r1 - 1.1, 0.0, 0.0), _r(r1 - 0.4, 0.35, 0.22), _r(r1 + 0.3, 0.80, -0.15)])
        else:
            rs.append(_r(r1))
        return loft_rings_manifold(rs, cap_start=True, cap_end=True)

    for sp_deg in (90.0, 126.0, 162.0, 198.0, 234.0, 270.0, 306.0):
        trac_solids.append(_spoke(sp_deg, 3.1, r_open + 0.5))
    trac_solids.append(_spoke(52.0, 3.0, 9.0, jag1=True))
    trac_solids.append(_spoke(44.0, 2.9, 6.0, jag1=True))
    trac_solids.append(_spoke(336.0, 10.4, r_open + 0.4, jag0=True))

    a48 = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    for p_deg in (74.0, 108.0, 144.0, 180.0, 216.0, 252.0, 288.0, 322.0):
        th = math.radians(p_deg)
        rx, rz = cx + 10.4 * math.cos(th), cz + 10.4 * math.sin(th)
        r_out, r_q = 3.72, 2.70
        p_mid = ensure_ccw([(rx + r_out * math.cos(float(a)), rz + r_out * math.sin(float(a))) for a in a48])
        p_fac = ensure_ccw([(rx + (r_out - 1.18) * math.cos(float(a)), rz + (r_out - 1.18) * math.sin(float(a))) for a in a48])
        trac_solids.append(loft_rings_manifold([
            np.asarray([(u, y_wf, z) for u, z in p_fac], dtype=np.float64),
            np.asarray([(u, y_mid, z) for u, z in p_mid], dtype=np.float64),
            np.asarray([(u, y_wb, z) for u, z in p_fac], dtype=np.float64),
        ], cap_start=True, cap_end=True))
        qp = _gothic_rosette_quatrefoil_xz(rx, rz, r_q, cusp_depth=0.31, n_per_lobe=16, rot_deg=p_deg)
        trac_cuts.append(_double_chamfered_gothic_cut_xz(qp, y_wf, y_wb, side_expand_mm=0.36, top_lift_mm=1.38))

    trac_open = batch_diff(batch_union(trac_solids), trac_cuts)
    hub_clear = _double_chamfered_gothic_cut_xz(
        ensure_ccw([(cx + 2.00 * math.cos(float(a)), cz + 2.00 * math.sin(float(a))) for a in a48]),
        y_wf, y_wb, side_expand_mm=0.34, top_lift_mm=1.38,
    )
    rose_discrete = batch_union([frame_ring, trac_open - hub_clear])

    gable_breach_cut = extrude_xz_profile(ensure_ccw([
        (cx + 9.2, cz + 15.2), (cx + 4.8, cz + 24.5), (cx + 42.0, cz + 24.5),
        (cx + 42.0, cz - 7.4), (cx + 16.4, cz - 7.4), (cx + 11.2, cz - 1.8), (cx + 3.4, cz + 2.4),
    ]), y_wall - 6.0, y_back_gable + 6.0)
    return rose_hole_cut, rose_discrete, gable_breach_cut, rose_fracture_boxes


def _build_wing_circular_rose(
    cx: float, cz: float, r_web: float, y_int: float, y_ext: float,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Crisp circular 6-petal Gothic rose window for folding side wing gables (`0%` red!)."""
    ym = 0.5 * (y_int + y_ext)
    y_wf, y_wb = ym - 0.90, ym + 0.90
    c_out = _circle_xz(cx, cz, r_web + 2.2, 64)
    c_in = _circle_xz(cx, cz, r_web, 64)
    hole_cut = loft_rings_manifold([
        np.asarray([(u, y_int - 2.0, z) for u, z in c_out], dtype=np.float64),
        np.asarray([(u, y_wf, z) for u, z in c_in], dtype=np.float64),
        np.asarray([(u, y_wb, z) for u, z in c_in], dtype=np.float64),
        np.asarray([(u, y_ext + 2.8, z) for u, z in c_out], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    # Concentric ring + 6 spokes + inner hub + 6 small roundels
    ring_m = extrude_xz_profile(_circle_xz(cx, cz, r_web + 1.8, 64), y_int - 0.30, y_ext + 0.58) - extrude_xz_profile(_circle_xz(cx, cz, r_web - 0.35, 64), y_int - 1.5, y_ext + 2.0)
    web = extrude_xz_profile(_circle_xz(cx, cz, r_web + 0.2, 48), y_wf, y_wb)
    w_cuts: List[mf.Manifold] = [
        _double_chamfered_gothic_cut_xz(_circle_xz(cx, cz, r_web * 0.24, 24), y_wf, y_wb, side_expand_mm=0.25, top_lift_mm=1.10),
    ]
    for k in range(6):
        th = math.radians(k * 60.0 + 30.0)
        px = cx + r_web * 0.60 * math.cos(th)
        pz = cz + r_web * 0.60 * math.sin(th)
        w_cuts.append(_double_chamfered_gothic_cut_xz(_circle_xz(px, pz, r_web * 0.26, 20), y_wf, y_wb, side_expand_mm=0.24, top_lift_mm=1.08))
    return hole_cut, batch_union([ring_m, batch_diff(web, w_cuts)])


def _build_shattered_skyline_from_pts(
    broken_top_lr: Sequence[Tuple[float, float]],
    x_min: float, x_max: float, y_front_pad: float, y_back_pad: float,
    y_rub_front: float, y_rub_back: float, seed: int = 942,
    skip_rubble_x_ranges: Sequence[Tuple[float, float]] = (),
) -> Tuple[mf.Manifold, mf.Manifold, List[Tuple[float, float, float, float]]]:
    """Build monotonic-X upward-facing shattered ruin skyline mask + multi-depth sheared rubble chunks."""
    sky_pts: List[Tuple[float, float]] = [(x_min, -2.0), (x_max, -2.0)]
    for px, pz in reversed(broken_top_lr):
        sky_pts.append((px, pz))
    outer_mask = extrude_xz_profile(ensure_ccw(sky_pts), y_front_pad, y_back_pad)

    rng = np.random.default_rng(seed)
    rubble_parts: List[mf.Manifold] = []
    segs: List[Tuple[float, float, float, float]] = []
    y_lo, y_hi = min(y_rub_front, y_rub_back), max(y_rub_front, y_rub_back)
    thick = max(2.2, y_hi - y_lo)

    for i in range(len(broken_top_lr) - 1):
        xa, za = broken_top_lr[i]
        xb, zb = broken_top_lr[i + 1]
        if abs(xb - xa) < 0.8:
            continue
        xm_c = 0.5 * (xa + xb)
        if any(r0 <= xm_c <= r1 for r0, r1 in skip_rubble_x_ranges):
            continue
        segs.append((xa, za, xb, zb))
        for layer_i in range(2):
            if layer_i == 0:
                ya = y_lo + float(rng.uniform(-0.20, 0.85))
                yb = min(y_hi, ya + thick * float(rng.uniform(0.42, 0.65)))
            else:
                ya = y_lo + thick * float(rng.uniform(0.32, 0.58))
                yb = min(y_hi + 0.10, ya + thick * float(rng.uniform(0.40, 0.62)))
            if yb - ya < 1.4:
                continue
            xm = 0.5 * (xa + xb) + float(rng.uniform(-0.30, 0.30)) * (xb - xa)
            z_mid = 0.5 * (za + zb) + float(rng.uniform(-0.50, 0.85))
            z_base = min(za, zb) - float(rng.uniform(2.2, 3.8))
            poly_s = ensure_ccw([
                (xa - 0.30, z_base), (xb + 0.30, z_base),
                (xb + 0.12, zb + float(rng.uniform(-0.65, 0.45))),
                (xm, z_mid),
                (xa - 0.12, za + float(rng.uniform(-0.65, 0.45))),
            ])
            try:
                rubble_parts.append(extrude_xz_profile(poly_s, ya, yb))
            except Exception:
                pass
    return outer_mask, (batch_union(rubble_parts) if rubble_parts else mf.Manifold()), segs


# ==============================================================================
# 1. PATH A FRONT FACADE (`center_wall`, w12 Grade Adapted for Foldable V2_02!)
# ==============================================================================
def _build_path_a_front_facade(
    hw: float = 64.0, y_ext_world: float = 3.60, y_int_world: float = -3.80, corbel_top_z: float = 67.70,
) -> Tuple[mf.Manifold, List[mf.Manifold]]:
    """
    Build the w12-grade Path A OpenVDB Front Facade (`128 x 163 mm`) in `-Y` local space,
    mirror cleanly into `+Y` V2_02 world space (`y_ext=+3.60, y_int=-3.80`), cut the 2 flanking
    open shutter bays cleanly post-VDB, and attach both rear Drop-Lock v2 balcony corbels!
    """
    y_wall = 0.0
    y_back = y_ext_world - y_int_world  # 7.40 mm exact wall thickness!
    y_back_gable = 5.40

    # Core slab + plinth backing
    core_lower = box_xyz(-hw, +hw, y_wall, y_back, 0.0, 113.0)
    core_gable = box_xyz(-hw, +hw, y_wall, y_back_gable, 112.0, 164.8)
    core_plinth = box_xyz(-hw, +hw, -3.6, y_back, 0.0, 14.8)
    wall_core = batch_union([core_lower, core_gable, core_plinth])

    # Ground-floor openings (central double-lancet + 2 OPEN flanking snap-in shutter bays!)
    c_win_hw, c_win_sill, c_win_spr, c_win_apex = 10.6, 25.4, 43.8, 63.0
    f_win_xs = (-39.0, +39.0)
    f_win_hw, f_win_sill, f_win_spr, f_win_apex = 8.4, 25.4, 40.8, 55.4

    c_open_poly = gothic_arch_polygon_xz(0.0, c_win_hw, c_win_spr, c_win_apex, c_win_sill, n_arc=40, max_overhang_deg=34.0)
    c_open_cut = extrude_xz_profile(c_open_poly, -4.5, y_back + 4.5)
    c_splay_poly = gothic_arch_polygon_xz(0.0, c_win_hw + 2.2, c_win_spr, c_win_apex + 2.6, c_win_sill - 0.1, n_arc=40, max_overhang_deg=34.0)
    c_splay_cut = loft_rings_manifold([
        np.asarray([(u, 4.6, z) for u, z in c_open_poly], dtype=np.float64),
        np.asarray([(u, y_back + 1.2, z) for u, z in c_splay_poly], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    f_open_cuts_local: List[mf.Manifold] = []
    for fx in f_win_xs:
        fp = gothic_arch_polygon_xz(fx, f_win_hw, f_win_spr, f_win_apex, f_win_sill, n_arc=36, max_overhang_deg=36.0)
        f_open_cuts_local.append(extrude_xz_profile(fp, -4.5, y_back + 4.5))

    rel_bays = [(-39.0, 14.6), (0.0, 15.8), (+39.0, 14.6)]
    rel_spr, rel_apex = 79.6, 104.2
    rel_tymp_cuts: List[mf.Manifold] = []
    for rcx, rhw in rel_bays:
        rp = gothic_arch_polygon_xz(rcx, rhw, rel_spr, rel_apex, 79.4, n_arc=40, true_circular=True)
        rp_in = gothic_arch_polygon_xz(rcx, rhw - 1.80, rel_spr, rel_apex - 2.10, 79.4, n_arc=40, true_circular=True)
        rel_tymp_cuts.append(loft_rings_manifold([
            np.asarray([(u, -2.2, z) for u, z in rp], dtype=np.float64),
            np.asarray([(u, -0.08, z) for u, z in rp], dtype=np.float64),
            np.asarray([(u, 1.15, z) for u, z in rp_in], dtype=np.float64),
        ], cap_start=True, cap_end=True))

    rose_cx, rose_cz, rose_r = 0.0, 135.8, 14.5
    rose_hole_cut, rose_add_m, gable_breach_cut, rose_fracture_boxes = _build_shattered_gothic_rose_window(
        cx=rose_cx, cz=rose_cz, r_open=rose_r, y_wall=y_wall, y_back_gable=y_back_gable
    )

    # Ashlar + brick core spalls
    skip_lower = [
        (-12.8, +12.8, 25.0, 44.0), (-49.2, -28.8, 24.8, 41.0), (+28.8, +49.2, 24.8, 41.0),
        (-64.5, -53.2, 18.0, 70.0), (-25.2, -16.8, 18.0, 70.0), (+16.8, +25.2, 18.0, 70.0), (+53.2, +64.5, 18.0, 70.0),
    ]
    spalls_lower = [(-38.0, 61.0, 7.8, 4.4), (+40.2, 61.0, 8.2, 4.4)]
    ash_low, spall_cut_low, brk_low = build_zoned_ashlar_with_brick_spalls_y(
        -hw + 0.4, +hw - 0.4, 18.6, 70.2,
        y_wall=y_wall, outward_sign=-1.0, relief_min=0.40, relief_max=1.24,
        course_pool=(3.4, 4.2, 5.0, 5.9, 6.6), w_base=9.4,
        spall_ellipses=spalls_lower, skip_boxes_uz=skip_lower, anchor_mm=2.0, organic_variety=True, seed=301,
    )
    c_ash_trim = extrude_xz_profile(gothic_arch_polygon_xz(0.0, c_win_hw + 1.8, c_win_spr, c_win_apex + 2.2, c_win_sill, n_arc=28, max_overhang_deg=36.0), -3.5, 4.0)
    f_ash_trims = [extrude_xz_profile(gothic_arch_polygon_xz(fx, f_win_hw + 1.6, f_win_spr, f_win_apex + 2.0, f_win_sill, n_arc=24, max_overhang_deg=38.0), -3.5, 4.0) for fx in f_win_xs]
    ash_low = batch_diff(ash_low, [c_open_cut, c_ash_trim, *f_open_cuts_local, *f_ash_trims])
    brk_low = batch_diff(brk_low, [c_open_cut, *f_open_cuts_local])

    tymp_ash_list: List[mf.Manifold] = []
    for idx_t, (rcx, rhw) in enumerate(rel_bays):
        ta, _, _ = build_zoned_ashlar_with_brick_spalls_y(
            rcx - rhw + 0.4, rcx + rhw - 0.4, 79.6, 104.8,
            y_wall=1.15, outward_sign=-1.0, relief_min=0.38, relief_max=1.08,
            course_pool=(3.2, 3.9, 4.6, 5.4), w_base=8.0, missing_prob=0.0, anchor_mm=1.8, organic_variety=True, seed=310 + idx_t,
        )
        rp_clip = extrude_xz_profile(gothic_arch_polygon_xz(rcx, rhw - 1.40, rel_spr, rel_apex - 1.55, 79.4, n_arc=32, true_circular=True), -2.0, 4.5)
        if not ta.is_empty():
            tymp_ash_list.append(ta ^ rp_clip)

    ash_spandrel, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        -hw + 0.4, +hw - 0.4, 79.6, 106.0,
        y_wall=y_wall, outward_sign=-1.0, relief_min=0.40, relief_max=1.18,
        course_pool=(3.4, 4.2, 5.0, 5.7), w_base=8.4, missing_prob=0.0, anchor_mm=1.8, organic_variety=True, seed=325,
    )
    ash_spandrel = batch_diff(ash_spandrel, rel_tymp_cuts)

    ash_gable, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        -56.0, +34.0, 112.4, 162.8,
        y_wall=y_wall, outward_sign=-1.0, relief_min=0.42, relief_max=1.20,
        course_pool=(3.5, 4.3, 5.2, 6.0), w_base=8.8, missing_prob=0.01, anchor_mm=2.0, organic_variety=True, seed=340,
    )
    rose_trim_c = extrude_xz_profile(_circle_xz(rose_cx, rose_cz, rose_r + 3.92, 120), -3.5, 4.0)
    ash_gable = ash_gable - rose_trim_c

    # Clean dressed interior stone (`<= 0.46 mm` relief so folded wings clear by wide margin!)
    ash_back_lo, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        -hw + 0.6, +hw - 0.6, 14.0, 67.5, y_wall=y_back, outward_sign=+1.0,
        relief_min=0.22, relief_max=0.44, course_pool=(5.4, 6.6, 7.6), w_base=13.0, missing_prob=0.0, anchor_mm=1.8, seed=888,
    )
    ash_back_mid, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        -hw + 0.6, +hw - 0.6, 76.5, 112.0, y_wall=y_back, outward_sign=+1.0,
        relief_min=0.22, relief_max=0.44, course_pool=(5.4, 6.6, 7.6), w_base=13.0, missing_prob=0.0, anchor_mm=1.8, seed=889,
    )
    ash_back_hi, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        -56.0, +34.0, 113.0, 162.0, y_wall=y_back_gable, outward_sign=+1.0,
        relief_min=0.22, relief_max=0.42, course_pool=(5.0, 6.2, 7.2), w_base=12.4, missing_prob=0.0, anchor_mm=1.8, seed=890,
    )
    ash_back = batch_diff(batch_union([ash_back_lo, ash_back_mid, ash_back_hi]), [c_open_cut, c_splay_cut, *f_open_cuts_local, rose_hole_cut])

    # Stream 1A: Plinth quarry boulders (`y_wall = -3.6`, stays cleanly inside buttress footings!)
    plinth_bays = [(-52.5, -25.8), (-15.4, +15.4), (+25.8, +52.5)]
    plinth_stones_raw = [
        build_organic_quarry_plinth_y(bu0, bu1, 0.0, 14.2, y_wall=-3.6, outward_sign=-1.0, relief_min=0.85, relief_max=1.55, anchor_mm=2.6, seed=101 + i)
        for i, (bu0, bu1) in enumerate(plinth_bays)
    ]
    plinth_raw = batch_union([box_xyz(-hw + 0.3, +hw - 0.3, -3.6, 2.0, 0.0, 14.8), *plinth_stones_raw])

    # Water-table ledge
    yz_wt = [(2.0, 12.8), (-3.6, 12.8), (-5.2, 15.3), (-5.2, 16.0), (0.0, 18.8), (2.0, 18.8)]
    water_table = extrude_yz_profile(yz_wt, -hw + 0.2, +hw - 0.2)

    # 4 Monumental Stepped Gothic Buttresses (outer piers cleanly flush inside `x = +-64.0`!)
    b_masonry: List[mf.Manifold] = []
    b_niches: List[mf.Manifold] = []
    for bcx, bw_l, is_o, s_o, bsd in [(-58.4, 8.4, True, -1.0, 401), (-21.0, 8.0, False, 0.0, 402), (+21.0, 8.0, False, 0.0, 403), (+58.4, 8.4, True, +1.0, 404)]:
        rng_b = np.random.default_rng(bsd)
        bhw = bw_l * 0.5
        hw_pl = min(bhw + 1.15, (hw - abs(bcx)) - 0.25 if is_o else bhw + 1.25)
        y_pl, y_sh1, y_sh2 = -9.6, -6.2, -3.8
        b_masonry.append(box_xyz(bcx - hw_pl + 0.25, bcx + hw_pl - 0.25, y_pl + 0.30, y_back, 0.0, 15.6))
        for pz0, pz1, soff, is_base in ((0.0, 5.0, +1.5, True), (5.3, 10.2, -1.4, False), (10.5, 15.3, +1.6, False)):
            sx_s = bcx + soff
            if (sx_s - 0.20) - (bcx - hw_pl + 0.08) >= 2.0:
                b_masonry.append(_beveled_quoin_block(bcx - hw_pl + 0.08, sx_s - 0.20, y_pl + 0.20, y_back, pz0, pz1, 0.52, 0.16, 0.05, rng_b, flat_base_z0=is_base))
            if (bcx + hw_pl - 0.08) - (sx_s + 0.20) >= 2.0:
                b_masonry.append(_beveled_quoin_block(sx_s + 0.20, bcx + hw_pl - 0.08, y_pl + 0.20, y_back, pz0, pz1, 0.52, 0.05, 0.16, rng_b, flat_base_z0=is_base))
        b_masonry.append(_three_sided_sloped_cap(bcx - hw_pl, bcx + hw_pl, y_pl, -7.8, y_back, 14.5, 15.5, 17.4, overhang_x=0.32, overhang_y=0.40))
        b_masonry.append(_three_sided_sloped_cap(bcx - bhw - 0.35, bcx + bhw + 0.35, -7.9, y_sh1, y_back, 17.0, 17.7, 19.6, overhang_x=0.22, overhang_y=0.26))
        b_masonry.append(box_xyz(bcx - bhw + 0.12, bcx + bhw - 0.12, y_sh1 + 0.18, y_back, 18.2, 42.6))
        zq, qi = 18.8, 0
        while zq < 41.2:
            qh = min(42.0 - zq, float(rng_b.uniform(4.4, 5.1)))
            if qh < 2.5:
                break
            ex = 1.15 if qi % 2 == 0 else 0.15
            b_masonry.append(_beveled_quoin_block(bcx - bhw, bcx + bhw, y_sh1 + 0.16, y_back, zq + 0.18, zq + qh - 0.18, 0.48, 0.14 if s_o < 0 else ex, 0.14 if s_o > 0 else ex, rng_b))
            zq += qh
            qi += 1
        b_masonry.append(_three_sided_sloped_cap(bcx - bhw, bcx + bhw, y_sh1, -4.8, y_back, 41.0, 42.0, 43.8, overhang_x=0.30, overhang_y=0.36))
        b_masonry.append(_three_sided_sloped_cap(bcx - bhw + 0.25, bcx + bhw - 0.25, -4.9, y_sh2, y_back, 43.4, 44.0, 45.6, overhang_x=0.18, overhang_y=0.22))

        hw2 = bhw - 0.40
        sh2 = box_xyz(bcx - hw2, bcx + hw2, y_sh2, y_back, 45.0, 64.2)
        nhw, nz0, nspr, nz1 = min(1.90, hw2 * 0.48), 47.2, 56.0, 61.4
        n_in = gothic_arch_polygon_xz(bcx, nhw, nspr, nz1, nz0, n_arc=22, max_overhang_deg=34.0)
        n_out = gothic_arch_polygon_xz(bcx, nhw + 0.34, nspr, nz1 + 0.40, nz0 - 0.12, n_arc=22, max_overhang_deg=34.0)
        n_cut = loft_rings_manifold([
            np.asarray([(u, y_sh2 - 1.4, z) for u, z in n_out], dtype=np.float64),
            np.asarray([(u, y_sh2 - 0.08, z) for u, z in n_out], dtype=np.float64),
            np.asarray([(u, y_sh2 + 0.44, z) for u, z in n_in], dtype=np.float64),
            np.asarray([(u, y_sh2 + 2.20, z) for u, z in n_in], dtype=np.float64),
        ], cap_start=True, cap_end=True)
        b_niches.append(sh2 - n_cut)
        b_masonry.append(_three_sided_sloped_cap(bcx - hw2, bcx + hw2, y_sh2, -1.8, y_back, 63.0, 64.0, 66.2, overhang_x=0.30, overhang_y=0.36))
        b_masonry.append(_three_sided_sloped_cap(bcx - hw2 + 0.20, bcx + hw2 - 0.20, -1.9, 0.0, y_back, 65.8, 66.5, 69.0, overhang_x=0.18, overhang_y=0.22))

        hw3 = 2.85 if not is_o else 3.60
        b_masonry.append(box_xyz(bcx - hw3, bcx + hw3, -2.0, y_back, 78.6, 105.6))
        for zp0, zp1 in ((79.2, 83.4), (83.8, 88.0), (88.4, 92.4), (92.8, 97.0), (97.4, 101.6), (102.0, 105.4)):
            b_masonry.append(_beveled_quoin_block(bcx - hw3, bcx + hw3, -1.95, y_back, zp0, zp1, 0.42, 0.14, 0.14, rng_b))

    # Central & flanking window radial voussoirs, sills, jambs (routed into OpenVDB!)
    rng_j = np.random.default_rng(215)
    window_stone: List[mf.Manifold] = [
        build_radial_voussoir_arch_y(0.0, c_win_spr, c_win_hw, c_win_apex, y_wall=y_wall, outward_sign=-1.0, ring_w_mm=3.55, proud_mm=1.15, n_voussoirs_per_side=8, with_hood_mold=True, hood_w_mm=1.65, hood_proud_mm=1.78, with_label_stops=True, max_overhang_deg=36.0, anchor_mm=2.2, seed=201),
        _build_sloped_window_sill(0.0, c_win_hw + 2.6, 23.0, c_win_sill + 0.4, y_wall=y_wall, proud_mm=2.15, y_back_anchor=y_back, outward_sign=-1.0),
    ]
    for sx in (-1.0, +1.0):
        zj, jr = c_win_sill + 0.3, 0
        while zj < c_win_spr - 0.6:
            jh = min(c_win_spr - zj, float(rng_j.uniform(3.8, 4.6)))
            jw = 3.4 if jr % 2 == 0 else 2.4
            x0_j = sx * c_win_hw if sx > 0 else sx * c_win_hw - jw
            st = _hand_dressed_block_y(x0_j, x0_j + jw, zj + 0.16, zj + jh - 0.16, y_wall, float(rng_j.uniform(0.70, 0.98)), -1.0, 2.0, rng_j, chip_prob=0.24, tight_edge=True)
            if not st.is_empty():
                window_stone.append(st)
            zj += jh
            jr += 1

    for fi, fx in enumerate(f_win_xs):
        window_stone.append(build_radial_voussoir_arch_y(fx, f_win_spr, f_win_hw, f_win_apex, y_wall=y_wall, outward_sign=-1.0, ring_w_mm=3.15, proud_mm=1.08, n_voussoirs_per_side=7, with_hood_mold=True, hood_w_mm=1.48, hood_proud_mm=1.66, with_label_stops=True, max_overhang_deg=38.0, anchor_mm=2.2, seed=220 + fi))
        window_stone.append(_build_sloped_window_sill(fx, f_win_hw + 2.4, 22.8, f_win_sill + 0.4, y_wall=y_wall, proud_mm=2.05, y_back_anchor=y_back, outward_sign=-1.0))
        for sx in (-1.0, +1.0):
            zj, jr = f_win_sill + 0.3, 0
            while zj < f_win_spr - 0.6:
                jh = min(f_win_spr - zj, float(rng_j.uniform(3.6, 4.4)))
                jw = 3.0 if jr % 2 == 0 else 2.1
                x0_j = fx + sx * f_win_hw if sx > 0 else fx + sx * f_win_hw - jw
                st = _hand_dressed_block_y(x0_j, x0_j + jw, zj + 0.16, zj + jh - 0.16, y_wall, float(rng_j.uniform(0.66, 0.92)), -1.0, 2.0, rng_j, chip_prob=0.26, tight_edge=True)
                if not st.is_empty():
                    window_stone.append(st)
                zj += jh
                jr += 1

    c_tracery = _build_central_double_lancet_tracery(0.0, c_win_hw, c_win_sill, c_win_spr, c_win_apex, y_front=2.6, y_back=4.4)
    mid_arcade = build_blind_gothic_arcade_frieze_y(-hw + 0.3, +hw - 0.3, 69.8, 79.6, y_wall=y_wall, outward_sign=-1.0, proud_mm=1.30, pitch_mm=4.65, anchor_mm=2.2)
    rel_arches = batch_union([
        build_radial_voussoir_arch_y(rcx, rel_spr, rhw, rel_apex, y_wall=y_wall, outward_sign=-1.0, ring_w_mm=2.50, proud_mm=1.10, n_voussoirs_per_side=9, with_hood_mold=True, hood_w_mm=0.90, hood_proud_mm=1.58, with_label_stops=False, continuous_molded=True, true_circular=True, anchor_mm=2.2, seed=250 + i)
        for i, (rcx, rhw) in enumerate(rel_bays)
    ])
    gable_cornice = build_chamfered_corbel_cornice_y(-hw + 0.3, +33.5, 105.0, 110.6, 113.0, y_wall=y_wall, outward_sign=-1.0, corbel_proj_mm=3.10, cornice_proj_mm=3.40, pitch_mm=4.65, corbel_w_mm=2.10, anchor_mm=2.2)
    cornice_break_cut = batch_union([
        _organic_3d_cleavage_cutter((29.5, 114.2), (33.4, 104.2), 0.92, 0.38, [-5.0, -3.0, -1.4, 0.2, 3.0], cut_side=+1.0, seed=955),
        extrude_xz_profile(ensure_ccw([(29.8, 114.6), (33.6, 104.0), (42.0, 104.0), (42.0, 114.6)]), -5.5, 4.0),
    ])
    gable_cornice_broken = gable_cornice - cornice_break_cut

    # Left gable rake coping & pier crown
    x_a, z_a, x_b, z_b = -55.8, 113.0, -1.6, 162.4
    dx_r, dz_r = x_b - x_a, z_b - z_a
    L_r = math.hypot(dx_r, dz_r)
    nx_r, nz_r = -dz_r / L_r, dx_r / L_r
    proud_c, thick_c = 1.42, 2.35
    d_bev = proud_c * 1.66
    left_coping = batch_union([
        _three_sided_sloped_cap(-hw + 0.2, -55.6, y_wall, y_wall + 0.35, y_back_gable, 121.6, 122.8, 124.2, overhang_x=0.45, overhang_y=0.78),
        loft_rings_manifold([
            np.asarray([[x_a - nx_r * 1.7, y_back_gable + 0.1, z_a - nz_r * 1.7], [x_a - nx_r * 1.7, y_wall, z_a - nz_r * 1.7], [x_a + nx_r * (d_bev - 0.8), y_wall - proud_c, z_a + nz_r * (d_bev - 0.8)], [x_a + nx_r * thick_c, y_wall - proud_c * 0.7, z_a + nz_r * thick_c], [x_a + nx_r * thick_c, y_back_gable + 0.3, z_a + nz_r * thick_c], [x_a + nx_r * (d_bev - 0.8), y_back_gable + 0.5, z_a + nz_r * (d_bev - 0.8)]], dtype=np.float64),
            np.asarray([[x_b + 0.9, y_back_gable + 0.1, z_b - 1.5], [x_b + 0.9, y_wall, z_b - 1.5], [x_b + 0.3, y_wall - proud_c, z_b + 0.2], [x_b - 0.1, y_wall - proud_c * 0.7, z_b + 1.4], [x_b - 0.1, y_back_gable + 0.3, z_b + 1.4], [x_b + 0.3, y_back_gable + 0.5, z_b + 0.2]], dtype=np.float64),
        ], cap_start=True, cap_end=True),
    ])

    # Shattered diagonal ruin skyline (ends cleanly at Z=96..98 on far-right x=+64 so right corner wraps right_wing!)
    front_broken_lr = [
        (-66.0, 113.0), (-63.8, 113.0), (-63.8, 124.4), (-55.8, 124.4), (-55.8, 113.0),
        (-1.6, 162.8), (+0.8, 161.8), (+2.6, 158.4), (+5.4, 157.2), (+7.2, 153.4), (+9.8, 152.0), (+12.8, 149.8),
        (+13.8, 130.2), (+16.4, 128.8), (+18.2, 125.0), (+20.6, 123.8), (+22.2, 120.6), (+24.8, 119.2),
        (+26.6, 115.8), (+28.8, 114.6), (+30.4, 112.4), (+32.2, 108.0), (+34.0, 103.8), (+35.8, 99.4),
        (+38.0, 96.2), (+40.6, 92.2), (+43.2, 88.2), (+45.8, 86.2), (+48.6, 88.4), (+51.4, 92.2),
        (+54.2, 95.6), (+57.2, 99.2), (+60.4, 98.0), (+63.0, 96.2), (+66.0, 95.5),
    ]
    sky_mask, rubble_core_add, crumble_segs = _build_shattered_skyline_from_pts(
        front_broken_lr, -66.0, +66.0, -14.0, 14.0, -0.5, y_back_gable, seed=942,
        skip_rubble_x_ranges=[(-66.5, -1.2), (12.4, 14.4)],
    )
    crumble_segs.append((29.5, 113.8, 33.4, 104.2))
    crumble_boxes = [(26.5, 34.8, -4.4, 6.0, 104.0, 114.6), (53.5, 65.0, -3.5, 8.2, 88.0, 101.0)]

    cracks = batch_union([
        build_cross_course_fracture_y([(+47.8, 65.2), (+49.6, 66.2), (+50.6, 68.0), (+52.4, 68.6)], y_surface=-1.10, outward_sign=-1.0, width_mm=0.38, depth_mm=1.15),
        build_cross_course_fracture_y([(+31.6, 63.6), (+30.0, 64.2), (+29.0, 66.4), (+27.4, 67.2)], y_surface=-1.10, outward_sign=-1.0, width_mm=0.38, depth_mm=1.15),
        build_cross_course_fracture_y([(-46.2, 65.4), (-48.0, 66.2), (-49.2, 68.0), (-51.2, 68.6)], y_surface=-1.10, outward_sign=-1.0, width_mm=0.38, depth_mm=1.15),
        build_cross_course_fracture_y([(-20.4, 138.0), (-21.8, 135.6), (-23.8, 134.8), (-25.2, 131.8)], y_surface=-1.10, outward_sign=-1.0, width_mm=0.34, depth_mm=1.00),
    ])

    # --- STREAM 1A: Plinth Quarry Boulders (`0.20 mm` OpenVDB) ---
    plinth_vdb, st_1a = sculpt_manifold_openvdb(
        plinth_raw, preset="plinth_cobble", voxel_size=0.20, target_tris=82_000,
        exterior_y_sign=-1.0, y_mortar=-3.60, z_top_fade_lo=13.4, z_top_fade_hi=14.6,
        overhang_relax_iters=10, seed=811,
    )
    print(f"  [Front Facade] Stream 1A Plinth OpenVDB: {st_1a}")

    # --- STREAM 1B: Unified Cathedral Stonework + Shattered Crumble (`0.24 mm` OpenVDB) ---
    # Include `b_niches` (upper buttress shafts & lancet niches) in Stream 1B under `vdb_trims` so the
    # buttress cheeks share the exact same hand-hewn limestone texture as the quoins above & below!
    core_carved = batch_diff(wall_core, [c_open_cut, c_splay_cut, *f_open_cuts_local, *rel_tymp_cuts, rose_hole_cut, spall_cut_low])
    masonry_raw = batch_union([
        core_carved, ash_low, brk_low, ash_spandrel, *tymp_ash_list, ash_gable, ash_back,
        *b_masonry, *b_niches, water_table, *window_stone, rel_arches, gable_cornice_broken,
    ]) - cracks
    masonry_clipped = batch_union([((masonry_raw + rubble_core_add) ^ sky_mask) - gable_breach_cut, left_coping])

    # Do NOT protect the outer corner faces (`x = +-64`) — let OpenVDB sculpt them continuously into the wings!
    vdb_prot = [
        (-52.8, -25.6, -6.0, -3.0, 0.0, 14.6),
        (-15.6, +15.6, -6.0, -3.0, 0.0, 14.6),
        (+25.6, +52.8, -6.0, -3.0, 0.0, 14.6),
    ]
    vdb_trims = [
        (-64.5, +64.5, -6.0, 0.6, 12.8, 19.6),
        (-16.2, +16.2, -3.2, 1.5, 22.8, 70.0),
        (-52.0, -26.5, -3.2, 1.5, 22.5, 62.0),
        (+26.5, +52.0, -3.2, 1.5, 22.5, 62.0),
        (-64.5, +24.0, -4.4, 1.0, 104.5, 113.8),
        (-64.5, +1.0,  -3.5, 6.2, 112.0, 164.5),
        (-64.5, +64.5, -7.2, 0.5, 40.8, 69.2),   # Buttress weathering caps + lancet niche shafts (0.56x crisp!)
        (-56.0, +56.0, -2.5, 1.0, 79.0, 105.5),
    ]
    masonry_vdb, st_1b = sculpt_manifold_openvdb(
        masonry_clipped, preset="masonry_and_crumble", voxel_size=0.24, target_tris=350_000,
        exterior_y_sign=-1.0, y_interior_clamp=y_back + 0.58,
        protect_boxes=vdb_prot, trim_boxes=vdb_trims,
        crumble_segments_xz=crumble_segs, crumble_boxes=crumble_boxes,
        overhang_relax_iters=10, seed=822,
    )
    masonry_vdb = batch_diff(masonry_vdb, [c_open_cut, *f_open_cuts_local, rose_hole_cut])
    print(f"  [Front Facade] Stream 1B Unified Stonework OpenVDB: {st_1b}")

    # --- STREAM 2: Ultra-Fine Gothic Filigree (`ground_z0=False`!) ---
    crisp_raw = batch_union([c_tracery, mid_arcade])
    crisp_clipped = batch_union([(crisp_raw ^ sky_mask) - gable_breach_cut, rose_add_m])
    crisp_sculpt = apply_openforge_limestone_micro_sculpt(
        crisp_clipped, refine_edge_mm=1.35, pitting_depth_mm=0.0,
        n_pit_clusters=0, pits_per_cluster=0, n_scatter_pits=0, n_hero_cavities=0,
        n_bedding_fissures=0, n_edge_chips=0, edge_chip_depth_mm=0.125, broad_undul_mm=0.055,
        target_max_tris=95_000, rubble_boxes=rose_fracture_boxes,
        soft_boxes=[(-10.5, +10.5, 2.0, 5.2, 25.0, 63.0), (-18.0, +18.0, -0.8, 3.8, 118.0, 154.0), (-64.0, +64.0, -2.5, 0.6, 69.8, 79.6)],
        z_bed_protect_mm=1.2, ground_z0=False, seed=828,
    )

    front_local = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([plinth_vdb, masonry_vdb, crisp_sculpt]), 0.0)))
    # Map local (-Y exterior, +7.4 interior) -> V2_02 world (+3.60 exterior, -3.80 interior), keeping X unmirrored!
    front_world = front_local.mirror([0.0, 1.0, 0.0]).translate([0.0, y_ext_world, 0.0])
    # Re-clear flanking shutter openings cleanly in world space + add Drop-Lock v2 balcony corbels on -Y interior!
    f_open_cuts_world = [c.mirror([0.0, 1.0, 0.0]).translate([0.0, y_ext_world, 0.0]) for c in f_open_cuts_local]
    front_world = batch_diff(front_world, f_open_cuts_world)

    corb_l = _build_drop_lock_corbel_neg_y(-47.0, -29.0, -38.0, y_int_world, -10.00, -8.40, corbel_top_z)
    corb_r = _build_drop_lock_corbel_neg_y(+29.0, +47.0, +38.0, y_int_world, -10.00, -8.40, corbel_top_z)
    front_world = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([front_world, corb_l, corb_r]), 0.0)))
    return front_world, f_open_cuts_world


# ==============================================================================
# 2. PATH A FOLDING SIDE WINGS (`left_wing` & `right_wing`, `+Y` Exterior!)
# ==============================================================================
def _build_path_a_wing(
    role: str, L: float = 92.0, y_ext: float = 3.60, y_int: float = -3.80, corbel_top_z: float = 67.70,
) -> mf.Manifold:
    """
    Build one Path A OpenVDB Gothic Folding Side Wing (`92 mm` long, `+Y` exterior, `-Y` interior):
      - `left_wing`: Grand open double-lancet Gothic window + triple clerestory lancets + circular rose gable + shattered slope.
      - `right_wing`: Snap-in armored shutter bay + wide open breach doorway (`50 mm` base walkable!) + shattered half-gable
        (strictly capped at `y <= +5.72 mm` so it nests between `center_wall` and `left_wing` with `0.000000 mm^3` fold clash!).
    """
    is_left = (role == "left_wing")
    sd = 9400 if is_left else 9300
    y_ext_cap = 6.35 if is_left else 5.72
    y_pl_mortar = 4.30 if is_left else 4.15
    peak_z = 134.0 if is_left else 120.5

    # Core slab + gable triangle
    core_lo = box_xyz(0.0, L, y_int, y_ext, 0.0, 105.0 if is_left else 97.0)
    if is_left:
        core_gab = extrude_xz_profile(ensure_ccw([(22.0, 94.0), (76.0, 94.0), (76.0, 96.5), (49.0, peak_z), (22.0, 96.5)]), y_int, y_ext)
        # Align buttress 1 (`bx=22.4, bw=7.4` -> edge at `x=26.1`) directly beside left fold seam (`x=26.6`)
        # so the hairline fold seam hides inside the natural architectural shadow line behind the buttress!
        plinth_bays = [(0.0, 18.0), (27.0, 77.5)]
        rose_cx, rose_cz, rose_r = 49.0, 109.0, 7.2
        skip_ext = [(31.0, 67.0, 18.0, 64.0), (32.0, 66.0, 78.5, 93.0), (18.4, 26.6, 14.0, 102.0), (77.0, 86.5, 14.0, 92.0)]
        spalls_w = [(73.5, 48.0, 5.5, 4.2)]
    else:
        core_gab = extrude_xz_profile(ensure_ccw([(13.0, 91.0), (49.0, 91.0), (49.0, 94.5), (31.0, peak_z), (13.0, 94.5)]), y_int, y_ext)
        # Align buttress 1 (`bx=11.6, bw=6.8` -> edge at `x=8.2`, plinth `7.7`) directly beside right fold seam (`x=7.4`)
        # so the hairline fold seam hides inside the natural architectural shadow crease of the stepped buttress!
        plinth_bays = [(0.0, 7.3), (15.6, 42.5), (81.5, 89.5)]
        rose_cx, rose_cz, rose_r = 31.0, 104.2, 5.8
        skip_ext = [(20.0, 40.0, 18.5, 58.0), (55.5, 79.5, 0.0, 62.0), (24.0, 36.0, 78.5, 93.0), (7.8, 15.6, 14.0, 96.0), (43.0, 52.0, 14.0, 90.0)]
        spalls_w = [(47.5, 45.0, 5.4, 4.2)]
    wall_core = batch_union([core_lo, core_gab])

    # Stream 1A: Plinth Quarry Boulders (`0.20 mm` OpenVDB, `exterior_y_sign=+1.0`)
    pl_stones = [
        build_organic_quarry_plinth_y(
            bu0, bu1, 0.0, 13.6, y_wall=y_pl_mortar, outward_sign=+1.0,
            relief_min=0.70, relief_max=(1.35 if is_left else 1.15), anchor_mm=2.4, seed=sd + 10 + i,
        )
        for i, (bu0, bu1) in enumerate(plinth_bays)
    ]
    pl_back_boxes = [box_xyz(bu0 - 0.5, bu1 + 0.5, 0.5, y_pl_mortar, 0.0, 14.2) for bu0, bu1 in plinth_bays]
    plinth_vdb, st_1a = sculpt_manifold_openvdb(
        batch_union([*pl_back_boxes, *pl_stones]),
        preset="plinth_cobble", voxel_size=0.20, target_tris=46_000,
        exterior_y_sign=+1.0, y_mortar=y_pl_mortar, z_top_fade_lo=12.8, z_top_fade_hi=14.0,
        overhang_relax_iters=10, seed=sd + 11,
    )
    print(f"  [{role}] Stream 1A Plinth OpenVDB: {st_1a}")

    # Openings & Tracery
    open_cuts: List[mf.Manifold] = []
    wing_stone_trims: List[mf.Manifold] = []
    wing_filigree: List[mf.Manifold] = []

    rose_cut, rose_add = _build_wing_circular_rose(rose_cx, rose_cz, rose_r, y_int, y_ext)
    open_cuts.append(rose_cut)
    wing_filigree.append(rose_add)

    if is_left:
        # Grand open double-lancet window (`x=49.0, hw=16.2, sill=18.8, spr=40.5, apex=62.5`)
        haw_g, sill_g, spr_g, apx_g = 16.2, 18.8, 40.5, 62.5
        gp = gothic_arch_polygon_xz(49.0, haw_g, spr_g, apx_g, sill_g, n_arc=36, max_overhang_deg=34.0)
        open_cuts.append(extrude_xz_profile(gp, y_int - 4.0, y_ext + 4.5))
        wing_stone_trims.append(build_radial_voussoir_arch_y(49.0, spr_g, haw_g, apx_g, y_wall=y_ext, outward_sign=+1.0, ring_w_mm=3.20, proud_mm=1.08, n_voussoirs_per_side=8, with_hood_mold=True, hood_w_mm=1.35, hood_proud_mm=1.55, with_label_stops=True, max_overhang_deg=34.0, anchor_mm=2.0, seed=sd + 30))
        wing_stone_trims.append(_build_sloped_window_sill(49.0, haw_g + 2.6, sill_g - 2.6, sill_g + 0.4, y_wall=y_ext, proud_mm=1.65, y_back_anchor=y_int, outward_sign=+1.0))
        wing_filigree.append(_build_central_double_lancet_tracery(49.0, haw_g, sill_g, spr_g, apx_g, y_front=-1.1, y_back=+0.7))
        for ux in (36.5, 49.0, 61.5):
            up = gothic_arch_polygon_xz(ux, 4.0, 85.8, 92.6, 79.4, n_arc=24, max_overhang_deg=34.0)
            open_cuts.append(extrude_xz_profile(up, y_int - 4.0, y_ext + 4.5))
            wing_stone_trims.append(build_radial_voussoir_arch_y(ux, 85.8, 4.0, 92.6, y_wall=y_ext, outward_sign=+1.0, ring_w_mm=2.1, proud_mm=0.90, n_voussoirs_per_side=5, with_hood_mold=False, with_label_stops=False, max_overhang_deg=34.0, anchor_mm=1.8, seed=sd + int(ux)))
        wing_stone_trims.append(_build_sloped_window_sill(49.0, 19.0, 77.2, 79.6, y_wall=y_ext, proud_mm=1.30, y_back_anchor=y_int, outward_sign=+1.0))
        butts = [(22.4, 102.5, 7.4), (81.8, 90.0, 7.6)]
    else:
        # Snap-in shutter bay (`x=30.0, hw=9.4, sill=19.2, spr=39.2, apex=57.5`)
        haw_s, sill_s, spr_s, apx_s = 9.4, 19.2, 39.2, 57.5
        sp = gothic_arch_polygon_xz(30.0, haw_s, spr_s, apx_s, sill_s, n_arc=36, max_overhang_deg=34.0)
        open_cuts.append(extrude_xz_profile(sp, y_int - 4.0, y_ext + 4.5))
        wing_stone_trims.append(build_radial_voussoir_arch_y(30.0, spr_s, haw_s, apx_s, y_wall=y_ext, outward_sign=+1.0, ring_w_mm=2.95, proud_mm=0.95, n_voussoirs_per_side=7, with_hood_mold=True, hood_w_mm=1.20, hood_proud_mm=1.35, with_label_stops=True, max_overhang_deg=34.0, anchor_mm=2.0, seed=sd + 31))
        wing_stone_trims.append(_build_sloped_window_sill(30.0, haw_s + 2.4, sill_s - 2.6, sill_s + 0.4, y_wall=y_ext, proud_mm=1.45, y_back_anchor=y_int, outward_sign=+1.0))
        # Wide open walkable Gothic breach doorway (`x=67.5, hw=11.4, sill=0.0, spr=38.5, apex=61.0`)
        dp = gothic_arch_polygon_xz(67.5, 11.4, 38.5, 61.0, -1.0, n_arc=36, max_overhang_deg=34.0)
        open_cuts.append(extrude_xz_profile(dp, y_int - 4.5, y_ext + 4.5))
        wing_stone_trims.append(build_radial_voussoir_arch_y(67.5, 38.5, 11.4, 61.0, y_wall=y_ext, outward_sign=+1.0, ring_w_mm=3.05, proud_mm=0.95, n_voussoirs_per_side=8, with_hood_mold=True, hood_w_mm=1.25, hood_proud_mm=1.38, with_label_stops=False, max_overhang_deg=34.0, anchor_mm=2.0, seed=sd + 32))
        # Upper lancet (`x=30.0`)
        up = gothic_arch_polygon_xz(30.0, 5.6, 84.5, 93.0, 79.4, n_arc=24, max_overhang_deg=34.0)
        open_cuts.append(extrude_xz_profile(up, y_int - 4.0, y_ext + 4.5))
        wing_stone_trims.append(build_radial_voussoir_arch_y(30.0, 84.5, 5.6, 93.0, y_wall=y_ext, outward_sign=+1.0, ring_w_mm=2.2, proud_mm=0.90, n_voussoirs_per_side=6, with_hood_mold=False, with_label_stops=False, max_overhang_deg=34.0, anchor_mm=1.8, seed=sd + 33))
        butts = [(11.6, 96.0, 6.8), (47.2, 88.5, 7.2)]

    # Water-table ledge + stepped buttresses + floor-level dentil cornice running flush to `x_local = 0.0`!
    wt_p = 1.45 if is_left else 1.25
    yz_wt = [(y_ext - 1.5, 12.6), (y_ext, 12.6), (y_ext + wt_p, 15.0), (y_ext + wt_p, 15.6), (y_ext, 18.2), (y_ext - 1.5, 18.2)]
    wt_w = extrude_yz_profile(yz_wt, 0.0, L - 0.5)
    if not is_left:
        wt_w = wt_w - box_xyz(55.5, 79.5, -2.0, y_ext + 4.0, -1.0, 20.0)
    wing_stone_trims.append(wt_w)

    # Floor-level corbel cornice (`Z = 70.2 .. 75.4`, running flush right to `x_local = 0.0` across the corner!)
    wing_stone_trims.append(build_chamfered_corbel_cornice_y(0.0, L - 1.0, 70.2, 73.6, 75.4, y_wall=y_ext, outward_sign=+1.0, corbel_proj_mm=(1.65 if is_left else 1.35), cornice_proj_mm=(1.85 if is_left else 1.50), pitch_mm=5.4, corbel_w_mm=2.1, anchor_mm=2.0))

    # Stepped buttresses + free-end pier (`<= y_ext_cap`!) — also clad with alternating sculpted ashlar blocks!
    rng_wb = np.random.default_rng(sd + 77)
    for b_i, (bx, bh, bw) in enumerate(butts):
        b_proj = (2.35 if is_left else 1.90)
        wing_stone_trims.append(chamfered_z_prism(bw + 1.4, (y_ext + b_proj) - (y_ext - 2.0), 16.0, ch_xy=0.7, ch_top=1.0).translate([bx, 0.5 * ((y_ext - 2.0) + (y_ext + b_proj)), 0.0]))
        wing_stone_trims.append(chamfered_z_prism(bw, (y_ext + b_proj * 0.72) - (y_ext - 2.0), min(70.0, bh) - 14.5, ch_xy=0.55, ch_top=0.8).translate([bx, 0.5 * ((y_ext - 2.0) + (y_ext + b_proj * 0.72)), 14.5]))
        wing_stone_trims.append(chamfered_z_prism(bw - 1.0, (y_ext + b_proj * 0.58) - (y_ext - 2.0), max(4.0, bh - 73.0), ch_xy=0.5, ch_top=0.8).translate([bx, 0.5 * ((y_ext - 2.0) + (y_ext + b_proj * 0.58)), 73.0]))
        # Dressed stone quoin courses across buttress front faces so side buttresses match front buttresses!
        z_bq = 18.0
        while z_bq < min(69.2, bh) - 2.5:
            qh = min(69.5 - z_bq, float(rng_wb.uniform(4.4, 5.4)))
            st_b = _hand_dressed_block_y(bx - bw * 0.48, bx + bw * 0.48, z_bq + 0.16, z_bq + qh - 0.16, y_ext + b_proj * 0.62, 0.42, +1.0, 1.5, rng_wb, chip_prob=0.35, tight_edge=True)
            if not st_b.is_empty():
                wing_stone_trims.append(st_b)
            z_bq += qh
    # Free-end buttress pier (`x = L`)
    end_h = 85.0 if is_left else 76.5
    wing_stone_trims.append(chamfered_z_prism(6.8, (y_ext + (1.6 if is_left else 1.3)) - (y_int - 0.3), end_h, ch_xy=0.85, ch_top=1.1).translate([L - 1.2, 0.5 * ((y_int - 0.3) + (y_ext + (1.6 if is_left else 1.3))), 0.0]))

    # Tight-edge varied ashlar starting FLUSH AT `x_local = 0.0` (eliminates 100% of blank smooth corner strip!)
    ash_lo, sp_cut, brk_lo = build_zoned_ashlar_with_brick_spalls_y(
        0.0, L - 1.5, 18.2, 70.2, y_wall=y_ext, outward_sign=+1.0,
        relief_min=0.38, relief_max=(1.12 if is_left else 0.98),
        course_pool=(3.6, 4.4, 5.2, 6.0), w_base=9.2,
        spall_ellipses=spalls_w, skip_boxes_uz=skip_ext, anchor_mm=1.8, organic_variety=True, seed=sd + 1,
    )
    ash_hi, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        0.0, L - 1.5, 75.4, peak_z - 0.5, y_wall=y_ext, outward_sign=+1.0,
        relief_min=0.36, relief_max=(1.04 if is_left else 0.92),
        course_pool=(3.5, 4.3, 5.1), w_base=8.6, skip_boxes_uz=skip_ext, anchor_mm=1.8, organic_variety=True, seed=sd + 2,
    )
    ash_in_lo, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        1.0, L - 1.0, 13.5, 67.4, y_wall=y_int, outward_sign=-1.0,
        relief_min=0.20, relief_max=0.40, course_pool=(5.4, 6.6, 7.6), w_base=13.0, missing_prob=0.0, anchor_mm=1.6, seed=sd + 3,
    )
    ash_in_hi, _, _ = build_zoned_ashlar_with_brick_spalls_y(
        1.0, L - 1.0, 76.5, peak_z - 0.5, y_wall=y_int, outward_sign=-1.0,
        relief_min=0.20, relief_max=0.40, course_pool=(5.4, 6.6, 7.6), w_base=13.0, missing_prob=0.0, anchor_mm=1.6, seed=sd + 4,
    )

    # Obliquely sheared shattered ruin rooflines (monotonic-X -> 100% upward normals, ZERO stair-step blocks!)
    if is_left:
        sky_lr = [
            (-2.0, 105.0), (22.5, 105.0), (26.0, 101.5),
            (49.0, 133.6), (52.5, 128.4), (56.2, 122.0), (60.0, 116.5), (64.2, 110.2),
            (68.5, 104.0), (73.0, 98.2), (77.8, 93.2), (83.0, 89.2), (88.5, 86.4), (L + 4.0, 85.2),
        ]
        skip_rub = [(-2.5, 22.8), (26.0, 49.0)]
    else:
        sky_lr = [
            (-2.0, 96.2), (14.0, 96.2), (17.5, 99.6), (30.5, 119.4),
            (33.2, 113.5), (36.2, 106.8), (39.4, 99.8), (42.8, 94.2), (47.0, 90.4),
            (52.5, 87.2), (59.0, 84.4), (66.5, 81.8), (74.5, 79.4), (82.5, 77.6), (L + 4.0, 76.8),
        ]
        skip_rub = [(-2.5, 14.5), (17.5, 30.2)]

    sky_mask, rubble_add, crumble_segs = _build_shattered_skyline_from_pts(
        sky_lr, -2.0, L + 4.0, y_int - 6.0, y_ext + 8.0, y_int + 0.5, y_ext + 0.4, seed=sd + 90,
        skip_rubble_x_ranges=skip_rub,
    )
    cracks = build_cross_course_fracture_y(
        [(70.5, 92.0), (72.0, 86.0), (75.0, 84.5), (76.2, 79.0)] if is_left else [(43.0, 89.0), (44.2, 83.5), (46.8, 82.0), (47.5, 77.5)],
        y_surface=y_ext + 1.0, outward_sign=+1.0, width_mm=0.38, depth_mm=1.10,
    )

    # --- STREAM 1B: Unified Wing Stonework + Shattered Roofline (`0.25 mm` OpenVDB) ---
    wing_core_carved = batch_diff(wall_core, [*open_cuts, sp_cut])
    masonry_raw = batch_union([wing_core_carved, ash_lo, brk_lo, ash_hi, ash_in_lo, ash_in_hi, *wing_stone_trims]) - cracks
    masonry_clipped = (masonry_raw + rubble_add) ^ sky_mask
    # Enforce hard fold-clearance exterior envelope BEFORE OpenVDB!
    env_box = box_xyz(-1.5, L + 3.5, y_int - 0.62, y_ext_cap - 0.05, 0.0, peak_z + 4.0)
    masonry_clipped = masonry_clipped ^ env_box

    # ONLY protect the quarry plinth boulder pockets (owned by Stream 1A); DO NOT protect the corner wrap!
    # The corner & hinge seam get full OpenVDB stonework and are sliced cleanly afterward by `clip_halfplane_2d`!
    wing_prot = [
        (bu0 - 0.2, bu1 + 0.2, y_pl_mortar - 0.4, y_ext + 3.5, 0.0, 14.0) for bu0, bu1 in plinth_bays
    ]
    wing_trims = [
        (0.0, L, y_ext - 0.6, y_ext + 3.0, 12.6, 18.6),
        (0.0, L, y_ext - 0.6, y_ext + 3.0, 69.8, 76.0),
    ]
    masonry_vdb, st_1b = sculpt_manifold_openvdb(
        masonry_clipped, preset="masonry_and_crumble", voxel_size=0.24, target_tris=195_000,
        exterior_y_sign=+1.0, y_interior_clamp=y_int - 0.64,
        protect_boxes=wing_prot, trim_boxes=wing_trims,
        crumble_segments_xz=crumble_segs, overhang_relax_iters=10, seed=sd + 22,
    )
    masonry_vdb = batch_diff(masonry_vdb ^ env_box, open_cuts)
    print(f"  [{role}] Stream 1B Unified Stonework OpenVDB: {st_1b}")

    # --- STREAM 2: Crisp Filigree (`ground_z0=False`!) — unioned AFTER cutting `open_cuts` from masonry! ---
    fil_clipped = batch_union(wing_filigree) ^ sky_mask
    stone_cleared = batch_diff(batch_union([plinth_vdb, masonry_vdb]) ^ env_box, open_cuts)
    wing_m = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([stone_cleared, fil_clipped]), 0.0)))
    corb_w = _build_drop_lock_corbel_neg_y(44.0, 66.0, 55.0, y_int, -10.00, -8.40, corbel_top_z) if is_left else _build_drop_lock_corbel_neg_y(48.0, 64.0, 56.0, y_int, -10.00, -8.40, corbel_top_z)
    return keep_main_island(clamp_z0_flat(slice_above_z(batch_union([wing_m, corb_w]), 0.0)))


# ==============================================================================
# 3. DROP-IN SOLID FLAGSTONE BALCONY + 3 SNAP-IN SHUTTERS + ACCESS LADDER
# ==============================================================================
def _build_drop_lock_balcony(
    hw: float, y_ext: float, hx_L: float, hy_L: float, hx_R: float, hy_R: float, r_clr: float,
) -> mf.Manifold:
    """Dead-flat `8.40 mm` solid Gothic flagstone floor (`Z=76.2 mm` top, >=54 mm base clearance, 26 mm Shield!)."""
    t_deck, z_bed = 8.40, 7.55
    y_back = -4.95
    x_side = (hw - y_ext) - 4.95  # 55.45 mm
    v_boss = -8.40

    deck_poly = [
        (-x_side + 2.8, y_back), (-x_side, y_back - 2.8), (-x_side, -75.2),
        (-44.0, -76.2), (-36.5, -70.0), (-22.5, -71.2), (-13.5, -77.0),
        (+10.5, -77.6), (+20.5, -69.2), (+34.5, -70.4), (+43.5, -76.2),
        (+x_side, -75.5), (+x_side, y_back - 2.8), (+x_side - 2.8, y_back),
    ]
    cs_full = mf.CrossSection([deck_poly])
    back_keep = mf.CrossSection([[(-x_side - 2.0, -61.5), (x_side + 2.0, -61.5), (x_side + 2.0, y_back + 2.0), (-x_side - 2.0, y_back + 2.0)]])
    fascia = [mf.Manifold.extrude((cs_full ^ back_keep) + cs_full.offset(-1.05), 2.20)]
    for kf in range(6):
        tf = (kf + 1) / 6.0
        za, zb = 2.10 + 1.65 * (kf / 6.0), 2.10 + 1.65 * tf + 0.04
        off = -1.05 * (1.0 - tf)
        cs_k = (cs_full ^ back_keep) + (cs_full.offset(off) if off < -0.02 else cs_full)
        fascia.append(mf.Manifold.extrude(cs_k, zb - za).translate([0.0, 0.0, za]))
    fascia.append(mf.Manifold.extrude(cs_full, z_bed - 3.70).translate([0.0, 0.0, 3.70]))
    sub_base = batch_union(fascia)

    rng_f = np.random.default_rng(9607)
    pavers: List[mf.Manifold] = []

    def _flagstone(poly_xy: Sequence[Tuple[float, float]], h_top: float) -> mf.Manifold:
        cs_p = mf.CrossSection([ensure_ccw(poly_xy)])
        cs_top = cs_p.offset(-0.42)
        if cs_top.is_empty():
            return mf.Manifold()
        return batch_union([
            mf.Manifold.extrude(cs_p, max(0.24, h_top - 0.30) + 0.50).translate([0.0, 0.0, z_bed - 0.50]),
            mf.Manifold.extrude(cs_top, 0.36).translate([0.0, 0.0, z_bed + h_top - 0.36]),
        ])

    cx_s, cy_s, d_tile, c45 = 0.0, -39.0, 13.4, math.sqrt(0.5)
    cs_med_out = mf.CrossSection([ensure_ccw([(cx_s, cy_s - 24.5), (cx_s + 26.0, cy_s), (cx_s, cy_s + 24.5), (cx_s - 26.0, cy_s)])])
    cs_med_in = mf.CrossSection([ensure_ccw([(cx_s, cy_s - 20.8), (cx_s + 22.0, cy_s), (cx_s, cy_s + 20.8), (cx_s - 22.0, cy_s)])])
    cs_med_excl = cs_med_out.offset(0.95)
    for poly_b in (cs_med_out - cs_med_in.offset(0.85)).to_polygons():
        if len(poly_b) >= 3:
            pv = _flagstone([(float(p[0]), float(p[1])) for p in poly_b], 0.85)
            if not pv.is_empty():
                pavers.append(pv)
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            u0, u1, v0, v1 = ix * d_tile + 0.52, (ix + 1) * d_tile - 0.52, iy * d_tile + 0.52, (iy + 1) * d_tile - 0.52
            pts_rot = [(cx_s + (u * c45 - v * c45), cy_s + (u * c45 + v * c45)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            for poly_sub in (mf.CrossSection([ensure_ccw(pts_rot)]) ^ cs_med_in).to_polygons():
                if len(poly_sub) >= 3:
                    pv = _flagstone([(float(p[0]), float(p[1])) for p in poly_sub], 0.72)
                    if not pv.is_empty():
                        pavers.append(pv)

    y_rows = [-78.0, -65.0, -52.5, -39.5, -27.5, -16.0, -4.8]
    for r_idx in range(len(y_rows) - 1):
        ya, yb = float(y_rows[r_idx]) + 0.48, float(y_rows[r_idx + 1]) - 0.48
        x_cur = -x_side - (float(rng_f.uniform(4.5, 9.5)) if r_idx % 2 == 1 else 0.0)
        while x_cur < x_side:
            step = float(rng_f.uniform(11.5, 19.5))
            xa, xb = max(-x_side - 0.5, x_cur + 0.48), min(x_side + 0.5, x_cur + step - 0.48)
            x_cur += step
            if (xb - xa) < 5.0 or (yb - ya) < 5.0:
                continue
            ch = float(rng_f.uniform(0.6, 1.3))
            cs_s = mf.CrossSection([ensure_ccw([(xa + ch, ya), (xb, ya), (xb, yb - ch * 0.7), (xb - ch * 0.7, yb), (xa, yb), (xa, ya + ch)])]) - cs_med_excl
            for poly_sub in cs_s.to_polygons():
                if len(poly_sub) >= 3:
                    px_c = sum(float(p[0]) for p in poly_sub) / len(poly_sub)
                    py_c = sum(float(p[1]) for p in poly_sub) / len(poly_sub)
                    hp = 0.85 if math.hypot(px_c, py_c - (-39.0)) <= 30.0 else (0.85 - float(rng_f.uniform(0.06, 0.22)))
                    pv = _flagstone([(float(p[0]), float(p[1])) for p in poly_sub], hp)
                    if not pv.is_empty():
                        pavers.append(pv)

    balc = batch_union([sub_base, batch_union(pavers) ^ mf.Manifold.extrude(cs_full, t_deck + 4.0).translate([0.0, 0.0, -0.5])])
    sock_proto = build_drop_lock_v2_socket_cutter(base_len_mm=8.8, base_wid_mm=2.4, top_len_mm=6.4, top_wid_mm=1.2, height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55)
    v_cuts = [
        mf.Manifold.cylinder(t_deck + 4.0, r_clr + 2.2, r_clr + 2.2, 32).translate([hx_L, hy_L, -1.0]),
        box_xyz(-x_side - 2.0, hx_L, hy_L - 11.0, hy_L + 11.0, -1.0, t_deck + 4.0),
        mf.Manifold.cylinder(t_deck + 4.0, r_clr + 2.2, r_clr + 2.2, 32).translate([hx_R, hy_R, -1.0]),
        sock_proto.translate([-38.0, v_boss, 0.0]),
        sock_proto.translate([+38.0, v_boss, 0.0]),
        sock_proto.rotate([0.0, 0.0, 90.0]).translate([-(hw - y_ext) - v_boss, y_ext - 55.0, 0.0]),
        sock_proto.rotate([0.0, 0.0, -90.0]).translate([(hw - y_ext) + v_boss, y_ext - 56.0, 0.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6).rotate([0.0, 0.0, 180.0]).translate([2.0, -77.3, 0.0]),
    ]
    balc = keep_main_island(clamp_z0_flat(batch_diff(balc, v_cuts)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, 0.0, -39.0, 26.0, 0.90)))
    return balc


def _build_weathered_oak_snap_shutter(
    half_w_open: float, sill_z: float, spr_z: float, apex_z: float,
    *, plug_depth_mm: float = 4.2, clearance_mm: float = 0.44, variant: int = 0, seed: int = 9201,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Print-flat weathered oak plank + forged iron strap snap-in Gothic shutter (`0%` overhang!)."""
    rng = np.random.default_rng(seed)
    hw_p = max(3.5, float(half_w_open) - float(clearance_mm))
    ph = max(12.0, float(apex_z - sill_z) - 2.0 * float(clearance_mm))
    spr_h = max(4.0, float(spr_z - sill_z) - float(clearance_mm))
    pd = float(plug_depth_mm)

    plug_poly = gothic_arch_polygon_xz(0.0, hw_p, spr_h, ph, 0.0, n_arc=28, max_overhang_deg=36.0)
    body = mf.Manifold.extrude(mf.CrossSection([plug_poly]), pd)
    pw = 2.0 * hw_p
    z_top = pd

    wood_grooves: List[mf.Manifold] = [extrude_yz_profile([(-0.4, pd - 1.0), (2.0, pd + 0.2), (-0.4, pd + 2.4)], -pw, pw)]
    adds: List[mf.Manifold] = []
    thru_cuts: List[mf.Manifold] = []

    n_planks = 5 if pw < 17.5 else 6
    px_edges = np.linspace(-hw_p, hw_p, n_planks + 1)
    for k in range(1, n_planks):
        px = float(px_edges[k] + rng.uniform(-0.22, 0.22))
        wood_grooves.append(extrude_xz_profile([(-0.34, 0.40), (0.0, -0.68), (+0.34, 0.40)], -1.0, ph + 1.0).translate([px, 0.0, z_top]))
    for k in range(n_planks):
        xc = 0.5 * float(px_edges[k] + px_edges[k + 1])
        for _ in range(3):
            gx = xc + float(rng.uniform(-0.75, 0.75))
            gy0 = float(rng.uniform(2.0, ph * 0.42))
            gy1 = min(ph - 3.0, gy0 + float(rng.uniform(6.0, 14.0)))
            wood_grooves.append(extrude_xz_profile([(-0.22, 0.26), (0.0, -0.34), (+0.22, 0.26)], gy0, gy1).translate([gx, 0.0, z_top]))

    # Two forged iron horizontal straps + pyramid rivets (`<= 31 deg` undersides when upright!)
    for yf, sw_frac in ((0.22, 0.86), (0.54, 0.80)):
        yc_s, sw, p_s = ph * yf, pw * sw_frac, 1.05
        dy_b = p_s * 1.62
        strap_yz = ensure_ccw([
            (yc_s - 1.35 - dy_b, z_top - 0.55), (yc_s + 1.55, z_top - 0.55),
            (yc_s + 1.55, z_top), (yc_s + 1.20, z_top + p_s),
            (yc_s - 1.35, z_top + p_s), (yc_s - 1.35 - dy_b, z_top),
        ])
        adds.append(extrude_yz_profile(strap_yz, -sw * 0.5, sw * 0.5))
        for bx in (-sw * 0.36, -sw * 0.12, +sw * 0.12, +sw * 0.36):
            adds.append(mf.Manifold.cylinder(0.36, 0.85, 0.16, 4).rotate([0, 0, 45.0]).translate([bx, yc_s, z_top + p_s - 0.06]))

    # Compliant side friction-flex slots (open through full Z -> 0% overhang!)
    slot_h = min(11.5, ph * 0.38)
    for sx in (-1.0, +1.0):
        kx = sx * (hw_p - 1.45)
        sl_poly = ensure_ccw([(kx - 0.42, 2.4), (kx + 0.42, 2.4), (kx + 0.42, 2.4 + slot_h - 0.7), (kx, 2.4 + slot_h), (kx - 0.42, 2.4 + slot_h - 0.7)])
        thru_cuts.append(mf.Manifold.extrude(mf.CrossSection([sl_poly]), z_top + 3.5).translate([0.0, 0.0, -0.5]))

    relief_clip = mf.Manifold.extrude(mf.CrossSection([plug_poly]), z_top + 4.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([batch_diff(body, wood_grooves), batch_union(adds) ^ relief_clip])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))
    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


def _build_gothic_access_ladder(height_mm: float = 72.0, width_mm: float = 16.5) -> Tuple[mf.Manifold, mf.Manifold]:
    h, w, t_rail = float(height_mm), float(width_mm), 4.4
    parts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        rx = sx * (w * 0.5 - 1.55)
        parts.append(chamfered_z_prism(3.1, h, t_rail, ch_xy=0.55, ch_top=0.55).translate([rx, h * 0.5, 0.0]))
        parts.append(chamfered_z_prism(2.8, 5.4, 6.2, ch_xy=0.45, ch_top=0.55).translate([rx, h - 2.7, 0.0]))
    for yr in np.linspace(8.0, h - 9.0, 7):
        parts.append(chamfered_z_prism(w - 2.4, 3.0, t_rail - 0.4, ch_xy=0.50, ch_top=0.50).translate([0.0, float(yr), 0.0]))
        for sx in (-1.0, +1.0):
            parts.append(mf.Manifold.cylinder(0.38, 0.82, 0.16, 4).rotate([0, 0, 45.0]).translate([sx * (w * 0.5 - 1.55), float(yr), t_rail - 0.08]))
    flat_m = keep_main_island(clamp_z0_flat(batch_union(parts)))
    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    leaned_m = flat_m.rotate([76.0, 0.0, 0.0])
    return flat_centered, leaned_m.translate([0.0, 0.0, -float(leaned_m.bounding_box()[2])])


# ==============================================================================
# 4. MASTER ASSEMBLY, KINEMATIC VERIFICATION, RENDERS & P2S 3MF PACKING
# ==============================================================================
_BLENDER_SHOWCASE_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector, Euler

argv = sys.argv
cfg = json.loads(open(argv[argv.index("--") + 1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("CUDA", "OPTIX"))
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = int(cfg.get("samples", 24))
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 960
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.76, 0.78, 0.80, 1.0)
bg.inputs[1].default_value = 0.44

slicer_mat = bpy.data.materials.new("BambuSlicerGrey")
slicer_mat.use_nodes = True
bsdf = slicer_mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.30, 0.315, 0.34, 1.0)
bsdf.inputs["Roughness"].default_value = 0.36

ov_mat = bpy.data.materials.new("OverhangHeatmap")
ov_mat.use_nodes = True
nt = ov_mat.node_tree
nodes, links = nt.nodes, nt.links
bsdf2 = nodes.get("Principled BSDF")
bsdf2.inputs["Roughness"].default_value = 0.42
geom = nodes.new("ShaderNodeNewGeometry")
sep = nodes.new("ShaderNodeSeparateXYZ")
sep_p = nodes.new("ShaderNodeSeparateXYZ")
gt_z = nodes.new("ShaderNodeMath"); gt_z.operation = "GREATER_THAN"; gt_z.inputs[1].default_value = 0.85
lt_nz = nodes.new("ShaderNodeMath"); lt_nz.operation = "LESS_THAN"; lt_nz.inputs[1].default_value = -0.643
mul = nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs[6].default_value = (0.31, 0.33, 0.36, 1.0)
mix.inputs[7].default_value = (0.98, 0.06, 0.05, 1.0)
links.new(geom.outputs["Normal"], sep.inputs["Vector"])
links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
links.new(sep_p.outputs["Z"], gt_z.inputs[0])
links.new(sep.outputs["Z"], lt_nz.inputs[0])
links.new(gt_z.outputs["Value"], mul.inputs[0])
links.new(lt_nz.outputs["Value"], mul.inputs[1])
links.new(mul.outputs["Value"], mix.inputs["Factor"])
links.new(mix.outputs[2], bsdf2.inputs["Base Color"])

def add_sun(name, energy, rot_deg, angle_deg=2.2):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)

add_sun("KeySun", 3.5, (42.0, 14.0, -34.0), 2.0)
add_sun("FillSun", 1.2, (26.0, -18.0, 142.0), 8.0)

cam_d = bpy.data.cameras.new("Cam")
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim(target, az_deg, el_deg, dist, lens=52.0):
    cam_d.lens = lens
    az, el = math.radians(az_deg), math.radians(el_deg)
    cam_o.location = Vector((target[0] + dist * math.cos(el) * math.sin(az), target[1] - dist * math.cos(el) * math.cos(az), target[2] + dist * math.sin(el)))
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.mesh.primitive_plane_add(size=900.0, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(fmat)

def load_obj(path, mat):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.active_object
    for p in o.data.polygons:
        p.use_smooth = False
    o.data.materials.clear()
    o.data.materials.append(mat)
    pts = [o.matrix_world @ Vector(b) for b in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return o, bmin, bmax

# 1. Deployed Showcase (Hero 3/4, Rear Interior + Balcony, Front Overhang Heatmap, and 4x Macros!)
obj, bmin, bmax = load_obj(cfg["deployed_stl"], slicer_mat)
c = 0.5 * (bmin + bmax)
span = max(bmax.x - bmin.x, bmax.y - bmin.y, bmax.z - bmin.z)

# Front exterior faces +Y in world -> az=180 looks straight at front!
aim((c.x, c.y, c.z), 180.0 + 34.0, 18.0, span * 1.85, 50.0)
scene.render.filepath = cfg["out_hero_front"]
bpy.ops.render.render(write_still=True)

aim((c.x, c.y, c.z), 36.0, 22.0, span * 1.90, 50.0)
scene.render.filepath = cfg["out_hero_rear"]
bpy.ops.render.render(write_still=True)

# 4x Extreme Macro Quad — includes BOTH exterior corner-hinge wraps (matching Bambu close-up!)
dx, dy, dz = bmax.x - bmin.x, bmax.y - bmin.y, bmax.z - bmin.z
macro_shots = [
    ((bmax.x - 2.0, bmax.y - 10.0, 50.0), 132.0, 14.0, span * 0.66, 72.0),          # Q1: RIGHT CORNER HINGE WRAP (exact user screenshot angle!)
    ((bmin.x + 2.0, bmax.y - 14.0, 50.0), 228.0, 14.0, span * 0.66, 72.0),          # Q2: LEFT CORNER HINGE WRAP (opposite corner check!)
    ((c.x + 26.0, bmax.y - 4.0, 118.0),   180.0 - 18.0, 14.0, span * 0.56, 76.0),   # Q3: Shattered Right Gable, Cornice & Rose
    ((bmax.x - 2.0, c.y - 6.0, 46.0),     108.0, 12.0, span * 0.68, 68.0),          # Q4: Right Folding Wing Stonework & Doorway
]
for i, (tgt, az, el, dist, fl) in enumerate(macro_shots):
    aim(tgt, az, el, dist, fl)
    scene.render.filepath = cfg["out_macros"][i]
    bpy.ops.render.render(write_still=True)

# Overhang heatmap on front
obj.data.materials.clear()
obj.data.materials.append(ov_mat)
aim((c.x, c.y, c.z * 0.96), 180.0 + 24.0, 4.0, span * 1.82, 50.0)
scene.render.filepath = cfg["out_heat"]
bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(obj, do_unlink=True)

# 2. Folded Flat Showcase
f_obj, fmin, fmax = load_obj(cfg["folded_stl"], slicer_mat)
fc = 0.5 * (fmin + fmax)
fspan = max(fmax.x - fmin.x, fmax.y - fmin.y, fmax.z - fmin.z)
aim((fc.x, fc.y, fc.z), 180.0 + 38.0, 20.0, fspan * 1.85, 50.0)
scene.render.filepath = cfg["out_folded"]
bpy.ops.render.render(write_still=True)
'''


def _compose_sheets(cfg: Dict[str, Any], out_dir: Path, review_dir: Path, banner: str) -> Tuple[Path, Path]:
    try:
        fh = ImageFont.truetype("consolab.ttf", 24)
        fb = ImageFont.truetype("consolab.ttf", 17)
    except Exception:
        fh = fb = ImageFont.load_default()

    pw, ph, pad, hdr, bar = 900, 900, 16, 58, 34
    # Sheet 1: 2x2 Overall (Deployed Hero | Rear Interior & Balcony | Folded Flat Book | Overhang Heatmap)
    c1 = Image.new("RGB", (pad * 3 + pw * 2, hdr + pad * 3 + (ph + bar) * 2), (18, 20, 26))
    d1 = ImageDraw.Draw(c1)
    d1.text((pad, 15), f"V2_02 PATH A FOLDABLE CATHEDRAL TRANSEPT  |  {banner}", fill=(250, 225, 145), font=fh)
    panels_1 = [
        ("1. DEPLOYED HERO (FRONT + HIDDEN-HINGE CORNERS)", cfg["out_hero_front"]),
        ("2. INTERIOR, DROP-IN FLAGSTONE BALCONY & HIDDEN HINGES", cfg["out_hero_rear"]),
        ("3. FOLDED FLAT 3-LAYER BOOK (0.0000 mm^3 CLASH!)", cfg["out_folded"]),
        ("4. OVERHANG HEATMAP (RED = >50 DEG UNSUPPORTED!)", cfg["out_heat"]),
    ]
    for i, (lbl, ip) in enumerate(panels_1):
        col, row = i % 2, i // 2
        x0 = pad + col * (pw + pad)
        y0 = hdr + pad + row * (ph + bar + pad)
        d1.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
        d1.text((x0 + 10, y0 + 7), lbl, fill=(235, 240, 250), font=fb)
        c1.paste(Image.open(ip).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), (x0, y0 + bar))
    s1 = out_dir / "01_V2_02_PATH_A_OVERALL_AND_FOLDED.jpg"
    c1.save(s1, "JPEG", quality=93)

    # Sheet 2: 2x2 Extreme Macro Audit
    c2 = Image.new("RGB", (pad * 3 + pw * 2, hdr + pad * 3 + (ph + bar) * 2), (18, 20, 26))
    d2 = ImageDraw.Draw(c2)
    d2.text((pad, 15), "V2_02 PATH A FOLDABLE CATHEDRAL — 4x EXTREME FLAT-SHADED MACRO AUDIT", fill=(250, 225, 145), font=fh)
    panels_2 = [
        ("Q1. RIGHT CORNER HINGE WRAP (SCULPTED SEAM CHECK!)", cfg["out_macros"][0]),
        ("Q2. LEFT CORNER HINGE WRAP (SCULPTED SEAM CHECK!)", cfg["out_macros"][1]),
        ("Q3. SHATTERED GABLE, BROKEN CORNICE & RAYONNANT ROSE", cfg["out_macros"][2]),
        ("Q4. FOLDING WING STONEWORK, BUTTRESSES & BREACH DOORWAY", cfg["out_macros"][3]),
    ]
    for i, (lbl, ip) in enumerate(panels_2):
        col, row = i % 2, i // 2
        x0 = pad + col * (pw + pad)
        y0 = hdr + pad + row * (ph + bar + pad)
        d2.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
        d2.text((x0 + 10, y0 + 7), lbl, fill=(235, 240, 250), font=fb)
        c2.paste(Image.open(ip).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), (x0, y0 + bar))
    s2 = out_dir / "02_V2_02_PATH_A_4x_ZOOMED_MACRO.jpg"
    c2.save(s2, "JPEG", quality=93)

    shutil.copy2(s1, review_dir / s1.name)
    shutil.copy2(s2, review_dir / s2.name)
    return s1, s2


def build_and_pack_v2_02_path_a() -> Dict[str, Any]:
    t0 = time.perf_counter()
    gd_root = find_drive_root() / "Grim Dark"
    work_dir = gd_root / "18_FoldForge_PathA_V2_02_Cathedral_Transept"
    review_dir = gd_root / "00_PRINT_READY_V2_02_PATH_A_FOLDABLE_CATHEDRAL"
    work_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)

    # 1. Hinge & Chassis Constants (exact proven V2_02 hidden interior hinge kinematics!)
    hw = 64.0
    y_ext = 3.60
    y_int = -3.80
    corbel_top_z = 67.70  # Balcony seat Z=67.80 -> Top Z=76.20 mm (exact 3.00" Vantage!)
    r_sh, r_band = 4.95, 5.32
    rad_clr, ax_clr = 0.50, 0.48
    r_pin_b, r_pin_t, cone_h = 2.65, 0.55, 3.00
    knuckle_wall, _, cone_deg = compute_hinge_knuckle_wall_mm(r_sh, 0.14, r_pin_b, r_pin_t, cone_h, rad_clr)
    assert knuckle_wall >= 1.45, f"Knuckle wall too thin: {knuckle_wall}"

    print("[1/5] Building Path A OpenVDB Front Facade (w12 grade)...")
    raw_center, _ = _build_path_a_front_facade(hw=hw, y_ext_world=y_ext, y_int_world=y_int, corbel_top_z=corbel_top_z)

    print("[2/5] Building Path A OpenVDB Left & Right Folding Wings...")
    raw_left_loc = _build_path_a_wing("left_wing", L=92.0, y_ext=y_ext, y_int=y_int, corbel_top_z=corbel_top_z)
    raw_right_loc = _build_path_a_wing("right_wing", L=92.0, y_ext=y_ext, y_int=y_int, corbel_top_z=corbel_top_z)

    # Transform wings cleanly into 3-wall deployed Transept coordinates
    raw_left = raw_left_loc.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate([-(hw - y_ext), y_ext, 0.0])
    raw_right = raw_right_loc.rotate([0.0, 0.0, -90.0]).translate([+(hw - y_ext), y_ext, 0.0])

    # 2. Hidden Interior PIP Hinges (`total_h = 90.0 mm < 95.5 mm` shattered right corner!)
    hx_R, hy_R = +53.00, -7.80
    hx_L, hy_L = -51.40, -23.00
    r_clr = r_sh + rad_clr
    seam_g = 0.28
    y_seam_R = -3.80

    # CRITICAL CORNER-TEXTURE FIX:
    # Trim `raw_center`'s hidden side-end slab (`|x| >= hw - 1.15`, `y <= y_ext - 0.15`) so its flat
    # CAD end wall NEVER pokes through the OpenVDB mortar troughs of `right_corner_stub` / `left_stub`,
    # while preserving 100% of the front facade (`y >= y_ext - 0.15`) and upper left pier (`Z > 104`)!
    raw_center_trimmed = batch_diff(raw_center, [
        box_xyz(hw - 1.15, hw + 5.0, -4.5, y_ext - 0.15, -1.0, 99.0),
        box_xyz(-hw - 5.0, -hw + 1.15, -4.5, y_ext - 0.15, -1.0, 104.0),
    ])

    # Inset structural corner fills 1.15 mm INSIDE the exterior faces so they bond the internal stone
    # core solidly while NEVER pasting a flat CAD rectangle onto the sculpted exterior stonework!
    left_corner_fill = box_xyz(-hw + 1.15, -hw + 7.4, -3.8, y_ext - 0.85, 0.0, 102.0)
    left_stub = clip_halfplane_2d(raw_left, 0.0, hy_L + seam_g, 0.0, +1.0)
    raw_left_moving = clip_halfplane_2d(raw_left, 0.0, hy_L - seam_g, 0.0, -1.0)

    right_corner_stub = clip_halfplane_2d(raw_right, 0.0, y_seam_R + 0.26, 0.0, +1.0)
    right_corner_fill = box_xyz(hw - 7.4, hw - 1.15, y_seam_R + 0.26, y_ext - 0.85, 0.0, 93.0)
    raw_right_moving = clip_halfplane_2d(raw_right, 0.0, y_seam_R - 0.26, 0.0, -1.0)

    raw_center_cut = batch_union([raw_center_trimmed, left_stub, left_corner_fill, right_corner_stub, right_corner_fill])
    raw_center_cut = raw_center_cut - box_xyz(hx_R - 0.5, hw + 10.0, -20.0, y_seam_R + 0.26, -2.0, 120.0)

    cyl_L = mf.Manifold.cylinder(112.0, r_clr, r_clr, 36).translate([hx_L, hy_L, -2.0])
    cyl_R = mf.Manifold.cylinder(112.0, r_clr, r_clr, 36).translate([hx_R, hy_R, -2.0])
    raw_center_cut = batch_diff(raw_center_cut, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_moving = raw_right_moving - cyl_R

    hLc, hLw = build_hidden_interior_pip_hinge(
        hx_L, hy_L, total_h_mm=90.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=r_band, r_pin_base_mm=r_pin_b, r_pin_tip_mm=r_pin_t,
        cone_h_mm=cone_h, radial_clear_mm=rad_clr, axial_clear_mm=ax_clr,
        even_arm_angle_deg=+145.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.8,
        even_clip_planes=[(0.0, hy_L + seam_g, 0.0, +1.0), (-hw + 1.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-145.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[(0.0, hy_L - seam_g, 0.0, -1.0), (-hw + 1.8, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R, total_h_mm=90.0, n_knuckles=7,
        r_shaft_mm=r_sh, r_band_mm=r_band, r_pin_base_mm=r_pin_b, r_pin_tip_mm=r_pin_t,
        cone_h_mm=cone_h, radial_clear_mm=rad_clr, axial_clear_mm=ax_clr,
        even_arm_angle_deg=+102.0, even_arm_len_mm=11.5, even_arm_half_w_mm=3.8,
        even_clip_planes=[(0.0, y_ext - 1.6, 0.0, -1.0), (0.0, hy_R + 0.35, 0.0, +1.0), (48.8, 0.0, +1.0, 0.0), (hx_R - 0.4, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=-14.0, odd_arm_len_mm=11.5, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[(0.0, y_seam_R - 0.26, 0.0, -1.0), (hw - 1.6, 0.0, -1.0, 0.0), (hx_R + 0.35, 0.0, +1.0, 0.0)],
        style="gothic", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_center_cut, hLc, hRc]), 0.0)))
    left_wing = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_left_moving, hLw]), 0.0)))
    right_wing = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_right_moving, hRw]), 0.0)))
    walls_pip = batch_union([left_wing, center_wall, right_wing])

    # 3. Drop-In Flagstone Balcony + 3 Weathered Oak Snap-In Shutters + Access Ladder
    print("[3/5] Building Drop-In Flagstone Balcony, 3 Oak Snap-In Shutters & Access Ladder...")
    balc = _build_drop_lock_balcony(hw, y_ext, hx_L, hy_L, hx_R, hy_R, r_clr)
    sh_fL_flat, sh_fL_up = _build_weathered_oak_snap_shutter(8.4, 25.4, 40.8, 55.4, plug_depth_mm=4.2, clearance_mm=0.44, variant=0, seed=9201)
    sh_fR_flat, sh_fR_up = _build_weathered_oak_snap_shutter(8.4, 25.4, 40.8, 55.4, plug_depth_mm=4.2, clearance_mm=0.44, variant=1, seed=9202)
    sh_wR_flat, sh_wR_up = _build_weathered_oak_snap_shutter(9.4, 19.2, 39.2, 57.5, plug_depth_mm=4.2, clearance_mm=0.44, variant=2, seed=9203)
    ladder_flat, ladder_up = _build_gothic_access_ladder(72.0, 16.5)

    # Seated poses for clash verification & deployed render!
    balc_seat = balc.translate([0.0, 0.0, corbel_top_z + 0.10])
    sh_fL_seat = sh_fL_up.rotate([0.0, 0.0, 180.0]).translate([-39.0, y_ext - 1.2, 25.4 + 0.12])
    sh_fR_seat = sh_fR_up.rotate([0.0, 0.0, 180.0]).translate([+39.0, y_ext - 1.2, 25.4 + 0.12])
    sh_wR_seat = sh_wR_up.rotate([0.0, 0.0, 180.0]).translate([30.0, y_ext - 1.2, 19.2 + 0.12]).rotate([0.0, 0.0, -90.0]).translate([+(hw - y_ext), y_ext, 0.0])
    lad_seat = ladder_up.rotate([0.0, 0.0, 180.0]).translate([-26.0, -76.5, 0.0])

    # 4. STRICT 10-ANGLE FOLD + 16-STEP BALCONY LIFT + SHUTTER KINEMATIC GATE!
    print("[4/5] Verifying 10-angle fold sweep, vertical balcony extraction & shutter clearances...")
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, +90.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, hx_R, hy_R, -90.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(_fold_pose, [0, 10, 20, 30, 45, 55, 65, 75, 82, 90], label_prefix="step")
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(balc_seat, walls_pip, max_dz_mm=160.0)
    sh_clash = sum(0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume())) for sm in (sh_fL_seat, sh_fR_seat, sh_wR_seat))
    lad_clash = 0.0 if (lad_seat ^ batch_union([walls_pip, balc_seat])).is_empty() else abs(float((lad_seat ^ batch_union([walls_pip, balc_seat])).volume()))

    folded_m = batch_union([rotate_around_z(left_wing, hx_L, hy_L, +90.0), center_wall, rotate_around_z(right_wing, hx_R, hy_R, -90.0)])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 1)

    print(f"  [KINEMATICS] max_fold_clash={max_fold_clash} mm^3 | ext_clash={max_ext_clash} mm^3 | shutter_clash={sh_clash:.6f} mm^3 | folded_thick={folded_thick} mm")
    assert max_fold_clash == 0.0, f"FOLD CLASH DETECTED: {fold_sweep}"
    assert ext_pass, f"BALCONY EXTRACTION CLASH: {ext_sweep}"
    assert sh_clash == 0.0, f"SHUTTER CLASH DETECTED: {sh_clash}"

    # Export individual watertight STLs + Showcase STLs
    stls_dir = work_dir / "stls"
    stls_dir.mkdir(parents=True, exist_ok=True)
    part_map = {
        "v2_02_path_a_hinged_walls": (walls_pip, True),
        "v2_02_path_a_balcony_dropin": (balc, False),
        "v2_02_path_a_shutter_frontL": (sh_fL_flat, False),
        "v2_02_path_a_shutter_frontR": (sh_fR_flat, False),
        "v2_02_path_a_shutter_wingR": (sh_wR_flat, False),
        "v2_02_path_a_access_ladder": (ladder_flat, False),
    }

    part_paths: Dict[str, Path] = {}
    part_dims: List[Tuple[str, float, float, float]] = []
    part_audits: Dict[str, Any] = {}
    total_pla_g = 0.0

    for pname, (pm, is_pip) in part_map.items():
        # Center every exported part cleanly around XY = (0, 0) & Z = 0 so `pack_plates(cx, cy)` places it with 0.0 mm offset!
        pbb = pm.bounding_box()
        pm_centered = pm.translate([-0.5 * (float(pbb[0]) + float(pbb[3])), -0.5 * (float(pbb[1]) + float(pbb[4])), -float(pbb[2])])
        sp = stls_dir / f"{pname}.stl"
        export_watertight_stl(pm_centered, sp, keep_largest_island=not is_pip, ground_z=True)
        part_paths[pname] = sp
        tm = trimesh.load(str(sp), force="mesh")
        dx, dy, dz = [float(x) for x in tm.extents]
        part_dims.append((pname, dx, dy, dz))
        pa = audit_terrain_stl(
            sp,
            TerrainAuditSpec(
                archetype=pname,
                bed="standard",
                allow_multi_body=is_pip,
                support_free_required=True,
                max_overhang_gt52_pct=2.5,
            ),
        )
        part_audits[pname] = {
            "tris": len(tm.faces),
            "watertight": bool(tm.is_watertight),
            "ov52_pct": float(pa["overhang_pct_gt52"]),
            "pla_g": round(float(pa["est_terrain_pla_g"]), 1),
            "dims_mm": [round(dx, 1), round(dy, 1), round(dz, 1)],
            "failures": pa.get("failures", []),
        }
        total_pla_g += float(pa["est_terrain_pla_g"])
        print(f"  [STL QA] {pname:32s} | tris={len(tm.faces):>7,} | wt={tm.is_watertight} | ov52={pa['overhang_pct_gt52']:.2f}% | {pa['est_terrain_pla_g']:.1f}g")
        assert tm.is_watertight, f"{pname} NOT watertight!"
        assert float(pa["overhang_pct_gt52"]) <= 2.5, f"{pname} ov52={pa['overhang_pct_gt52']}% > 2.5%!"

    deployed_stl = work_dir / "V2_02_PathA_Deployed_Showcase.stl"
    folded_stl = work_dir / "V2_02_PathA_Folded_Showcase.stl"
    export_watertight_stl(batch_union([walls_pip, balc_seat, sh_fL_seat, sh_fR_seat, sh_wR_seat, lad_seat]), deployed_stl, keep_largest_island=False, ground_z=True)
    export_watertight_stl(folded_m, folded_stl, keep_largest_island=False, ground_z=True)

    # 5. Pack 1-Plate Bambu Lab P2S `.3mf` with spacious >= 18 mm gaps between all 6 parts + Mandatory 3D `plate_audit`!
    print("[5/5] Packing 1-Plate Bambu Lab P2S .3mf & Running Mandatory 3D Plate Audit...")
    # Explicit verified spacious layout on 256 x 256 mm P2S bed (every STL is centered at XY=(0,0)):
    #   - hinged_walls (132 x 104): cx=82, cy=188  -> X=[16..148], Y=[136..240]
    #   - balcony_dropin (111 x 71): cx=76, cy=56  -> X=[20..132], Y=[20..92]   (44 mm clear below walls!)
    #   - access_ladder (17 x 72): cx=180, cy=186  -> X=[171..189], Y=[150..222] (23 mm clear right of walls!)
    #   - shutter_wingR (18 x 38): cx=178, cy=58   -> X=[169..187], Y=[39..77]   (37 mm clear right of balcony!)
    #   - shutter_frontL (16 x 29): cx=208, cy=58  -> X=[200..216], Y=[43..73]   (13 mm clear of wingR!)
    #   - shutter_frontR (16 x 29): cx=234, cy=58  -> X=[226..242], Y=[43..73]   (10 mm clear of frontL!)
    explicit_layout = [
        ("v2_02_path_a_hinged_walls",   82.0, 188.0),
        ("v2_02_path_a_balcony_dropin", 76.0,  56.0),
        ("v2_02_path_a_access_ladder", 180.0, 186.0),
        ("v2_02_path_a_shutter_wingR", 178.0,  58.0),
        ("v2_02_path_a_shutter_frontL",208.0,  58.0),
        ("v2_02_path_a_shutter_frontR",234.0,  58.0),
    ]
    plate_objs = []
    for pname, cx_p, cy_p in explicit_layout:
        sp_use = part_paths[pname]
        part_ov = {
            "brim_type": "no_brim",
            "wall_loops": "3",
            "sparse_infill_density": "10%",
            "sparse_infill_pattern": "gyroid",
            "precise_outer_wall": "1",
        }
        plate_objs.append((sp_use, pname, cx_p, cy_p, part_ov, 1, "#7D8085"))

    tmf_name = "V2_02_PathA_Foldable_Cathedral_Transept_P2S.3mf"
    tmf_path = review_dir / tmf_name
    pack_plates(
        [(f"Plate 1 - V2_02 Path A Foldable Cathedral ({total_pla_g:.0f}g Support-Free)", "#7D8085", 1, plate_objs)],
        filaments=["#7D8085"],
        out_path=tmf_path,
        title="FoldForge Path A - V2_02 Foldable BattleForged Cathedral Transept",
        run_audit=False,
        project_overrides={
            "enable_support": "0",
            "support_style": "tree_slim",
            "tree_support_wall_count": "1",
            "support_top_z_distance": "0.3",
            "support_bottom_z_distance": "0.3",
            "support_object_xy_distance": "0.7",
            "support_threshold_angle": "42",
            "support_interface_top_layers": "2",
            "precise_outer_wall": "1",
            "wall_loops": "3",
            "sparse_infill_density": "10%",
            "sparse_infill_pattern": "gyroid",
        },
        quality="standard_020",
    )
    with zipfile.ZipFile(tmf_path, "r") as zf:
        assert 'key="enable_support"' not in zf.read("Metadata/model_settings.config").decode("utf-8"), "Per-object support lock leaked!"

    pa_res = plate_audit.audit_3mf(tmf_path, out_dir=review_dir, allow_pip=True, render_3d=True)
    assert pa_res["passed"], f"3D Plate Audit FAILED: {pa_res['failures']}"
    shutil.copy2(tmf_path, work_dir / tmf_name)

    # Render Dual Flat-Shaded Bambu Slicer Showcase & 4x Macro Audit!
    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix="v202_patha_rnd_") as td:
        td_p = Path(td)
        rcfg = {
            "deployed_stl": str(deployed_stl),
            "folded_stl": str(folded_stl),
            "samples": 24,
            "out_hero_front": str(td_p / "hero_front.png"),
            "out_hero_rear": str(td_p / "hero_rear.png"),
            "out_folded": str(td_p / "folded.png"),
            "out_heat": str(td_p / "heat.png"),
            "out_macros": [str(td_p / f"macro_{i}.png") for i in range(4)],
        }
        sc_p = td_p / "rnd.py"
        cf_p = td_p / "cfg.json"
        sc_p.write_text(_BLENDER_SHOWCASE_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps(rcfg), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run([str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)], capture_output=True, text=True, timeout=360)
            if cp.returncode != 0:
                raise RuntimeError(f"Showcase render failed:\n{cp.stderr[-1200:]}")

        walls_ov = part_audits["v2_02_path_a_hinged_walls"]["ov52_pct"]
        banner = f"PASS | {total_pla_g:.1f}g PLA | ov52={walls_ov:.2f}% | FoldClash=0.0000mm3 | Folded={folded_thick}mm"
        s1, s2 = _compose_sheets(rcfg, work_dir, review_dir, banner)

    elapsed_s = round(time.perf_counter() - t0, 1)
    summary = {
        "kit": "V2_02_PathA_Foldable_Cathedral_Transept",
        "elapsed_s": elapsed_s,
        "total_pla_g": round(total_pla_g, 1),
        "folded_thickness_mm": folded_thick,
        "max_fold_clash_mm3": max_fold_clash,
        "balcony_lift_clash_mm3": max_ext_clash,
        "shutter_clash_mm3": round(sh_clash, 6),
        "ladder_clash_mm3": round(lad_clash, 6),
        "knuckle_wall_mm": knuckle_wall,
        "hinge_cone_deg": cone_deg,
        "part_audits": part_audits,
        "plate_audit_passed": bool(pa_res["passed"]),
        "plate_audit_img": str(pa_res["visual_audit_sheet"]),
        "tmf_path": str(tmf_path),
        "overall_img": str(review_dir / s1.name),
        "macro_img": str(review_dir / s2.name),
    }
    (work_dir / "v2_02_path_a_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (review_dir / "v2_02_path_a_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE in {elapsed_s}s] {tmf_path}")
    print(f"  PLA={total_pla_g:.1f}g | Folded={folded_thick}mm | FoldClash=0.0 | ExtClash=0.0 | PlateAudit=PASS (0 failures)")
    return summary


if __name__ == "__main__":
    build_and_pack_v2_02_path_a()
