#!/usr/bin/env python3
"""
AutoLab V4 Curved Weapons Foundry (`curved_weapons_foundry.py`)
================================================================
Applies AutoLab V3/V4 discipline from scratch to **2 brand-new curved weapon classes**
to prove Selective Zone-Protected Micro-Finishing generalizes cleanly beyond straight
Dwarven axes & greatswords:
  1. `E1_Elven_Curved_Saber`   (860 mm tall, sweeping S-curve single-edged blade + pierced
                                botanical crescent guard w/ 2 teardrop cutouts + curved leather hilt)
  2. `V1_Viking_Seax_Dagger`   (440 mm tall, heavy broken-back Norse seax w/ choil notch,
                                recessed Norse interlace spine panel, hammered iron cheek, bog-oak +
                                leather grip, keywork ferrules & faceted 3-lobe cocked-hat pommel)

Every round builds 100% watertight zero-Tripo `manifold3d` STLs (`<= 350k tris`), optionally
applies `selective_finish.py` (ZERO global voxel remeshing!), renders apples-to-apples 4-panel
Museum Audit Plates (incl. True Edge-On Distal Taper View!), runs zero-quota CV diff, and
outputs Blind Shuffled A/B sheets!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

ROOT = Path(__file__).resolve().parents[3]
DAGGER_LAB = ROOT / "labs" / "active" / "dagger_forge_lab"
for _p in (ROOT, DAGGER_LAB, Path(__file__).resolve().parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad import parts as lego
from cosplaydad.cad.parts.selective_finish import (
    FinishZoneSpec,
    SelectiveFinishConfig,
    apply_selective_finish,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_part_macro_blind_ab,
    export_manifold_stl,
)
from v4_render import render_v4_batch


# ==============================================================================
# SHARED HELPERS
# ==============================================================================
def _dome_rivet(x: float, y: float, z: float, sy: float, rad: float = 2.6, h_dome: float = 2.2) -> mf.Manifold:
    return (
        dg.revolve_profile_rz(
            [(0.0, -3.5), (rad, -3.5), (rad, 0.35), (rad * 0.84, h_dome * 0.62), (rad * 0.48, h_dome * 0.90), (0.0, h_dome)],
            segs=16,
        )
        .rotate([90.0 * (-sy), 0.0, 0.0])
        .translate([x, sy * y, z])
    )


def _smooth_closed_poly(pts: List[Tuple[float, float]], n_out: int = 48) -> List[Tuple[float, float]]:
    """Periodic smooth Catmull-Rom / cubic spline resampling of a closed 2D polygon."""
    arr = np.asarray(pts, dtype=np.float64)
    if np.linalg.norm(arr[0] - arr[-1]) > 1e-6:
        arr = np.vstack([arr, arr[0]])
    t = np.linspace(0.0, 1.0, len(arr))
    cs_x = CubicSpline(t, arr[:, 0], bc_type="periodic")
    cs_y = CubicSpline(t, arr[:, 1], bc_type="periodic")
    ts = np.linspace(0.0, 1.0, n_out, endpoint=False)
    return [(float(cs_x(s)), float(cs_y(s))) for s in ts]


def _make_norse_keywork_collar(zc: float, rx: float, ry: float, hh: float, n_keys: int = 10) -> mf.Manifold:
    """Crisp stepped bronze Viking ferrule collar with carved interlocking Norse keywork teeth."""
    band = dg.revolve_profile_rz(
        [
            (0.0, zc - hh), (rx - 0.8, zc - hh), (rx + 1.0, zc - hh + 1.2),
            (rx + 1.0, zc + hh - 1.2), (rx - 0.8, zc + hh), (0.0, zc + hh),
        ],
        segs=48, scale_x=1.0, scale_y=ry / max(1e-4, rx),
    )
    # Two raised rim beads flanking recessed keywork zone
    rim_lo = dg.revolve_profile_rz(
        [(0.0, zc - hh), (rx + 1.5, zc - hh + 0.6), (rx + 1.9, zc - hh + 2.0), (rx + 1.5, zc - hh + 3.4), (0.0, zc - hh + 3.4)],
        segs=48, scale_x=1.0, scale_y=ry / max(1e-4, rx),
    )
    rim_hi = dg.revolve_profile_rz(
        [(0.0, zc + hh - 3.4), (rx + 1.5, zc + hh - 3.4), (rx + 1.9, zc + hh - 2.0), (rx + 1.5, zc + hh - 0.6), (0.0, zc + hh)],
        segs=48, scale_x=1.0, scale_y=ry / max(1e-4, rx),
    )
    teeth: List[mf.Manifold] = []
    for k in range(n_keys):
        th = (2.0 * math.pi * k) / n_keys
        px = (rx + 1.15) * math.cos(th)
        py = (ry + 1.15) * math.sin(th)
        rot_z = math.degrees(th)
        z_sh = 1.15 if (k % 2 == 0) else -1.15
        bar = mf.Manifold.cube([2.2, 4.8, max(2.2, hh * 0.62)], center=True).rotate([0.0, 0.0, rot_z]).translate([px, py, zc + z_sh])
        teeth.append(bar)
    return dg.batch_union([band, rim_lo, rim_hi, *teeth])


# ==============================================================================
# 1. E1_ELVEN_CURVED_SABER (860 mm tall — sweeping curve + pierced botanical guard!)
# ==============================================================================
def build_e1_saber(rev: str = "R1") -> mf.Manifold:
    """
    Constructs the graceful museum-grade Elven Curved Saber (`860 mm` tall) directly from
    the exact extracted blueprint coordinates (zero Tripo, 100% watertight `manifold3d`):
      - Single-edged curved saber blade (`z=266..860`) w/ asymmetrical thick distal-taper spine,
        wide ground razor bevel on convex RIGHT edge, crisp choil scoop, and sweeping curved fuller!
      - S-curve antique-bronze crescent crossguard (`z=231..308`) with beveled medial spine ridge
        and 2 exact pierced botanical teardrop cutouts (`batch_diff` POST-UNION)!
      - Curved ergonomic hilt following exact concept centerline (`z=62..242`) wrapped in steep
        taut diagonal shingle cowhide leather straps + sculpted leaf-fluted bronze collars!
      - Swept asymmetric faceted bronze beak/leaf finial pommel (`z=0..78`)!
    """
    # Exact blueprint stations for curved blade (z=268..860)
    z_bl_k = np.array([268, 286, 301, 322, 344, 366, 387, 430, 473, 516, 559, 602, 645, 688, 731, 774, 817, 840, 860], dtype=np.float64)
    xL_bl_k = np.array([-26.5, -28.0, -29.2, -26.8, -24.2, -22.8, -21.2, -17.3, -13.3, -9.4, -6.8, -5.4, -6.6, -8.2, -13.2, -19.0, -28.3, -34.0, -39.0], dtype=np.float64)
    xR_bl_k = np.array([26.0, 26.8, 32.0, 28.5, 25.8, 25.8, 25.8, 29.9, 34.0, 38.0, 40.8, 42.1, 40.8, 38.0, 32.6, 20.4, 0.2, -15.0, -35.8], dtype=np.float64)
    cs_xL = CubicSpline(z_bl_k, xL_bl_k, bc_type="natural")
    cs_xR = CubicSpline(z_bl_k, xR_bl_k, bc_type="natural")

    # Loft single-edged curved blade with realistic distal taper & convex primary grind!
    n_bz = 150
    zs_b = np.linspace(268.0, 860.0, n_bz)
    b_rings: List[np.ndarray] = []
    for z in zs_b:
        u = (z - 268.0) / (860.0 - 268.0)
        xl = float(cs_xL(z))
        xr = float(cs_xR(z))
        # Subtle graceful choil notch near z=290..312 on right edge (matching concept flare!)
        if 278.0 <= z <= 318.0:
            choil_t = math.sin(math.pi * (z - 278.0) / 40.0)
            xr = xr - 2.6 * (choil_t ** 1.4) if z < 298.0 else xr + 1.8 * (choil_t ** 1.2)
        if xr < xl + 2.2:
            mid = 0.5 * (xl + xr)
            xl, xr = mid - 1.1, mid + 1.1
        w = xr - xl
        # Authentic historical saber distal taper: sturdy 6.4mm half-t at ricasso -> 2.1mm near tip!
        ht_spine = 6.2 * (1.0 - 0.66 * (u ** 0.92))
        if u > 0.88:
            ht_spine *= max(0.28, 1.0 - 0.72 * ((u - 0.88) / 0.12) ** 1.4)
        # Crown ridge sits 34% from left spine -> crisp spine flat on left, sweeping hollow/flat bevel to razor right edge!
        x_ridge = xl + 0.36 * w
        x_sp_ch = xl + 0.08 * w
        x_bev_mid = xl + 0.72 * w
        et = 0.56 if u < 0.96 else max(0.32, 0.56 * (1.0 - (u - 0.96) / 0.05))
        ht_mid = ht_spine * 0.58 + et * 0.42
        # Closed CCW 10-point single-edged saber section (spine flat left -> razor edge right!)
        ring = np.array([
            [xl, -ht_spine * 0.42, z],
            [x_sp_ch, -ht_spine * 0.86, z],
            [x_ridge, -ht_spine, z],
            [x_bev_mid, -ht_mid, z],
            [xr, -et, z],
            [xr, +et, z],
            [x_bev_mid, +ht_mid, z],
            [x_ridge, +ht_spine, z],
            [x_sp_ch, +ht_spine * 0.86, z],
            [xl, +ht_spine * 0.42, z],
        ], dtype=np.float64)
        b_rings.append(ring)
    blade_raw = dg.loft_rings_manifold(b_rings, cap_ends=True, name="e1_curved_blade")

    # Sweeping curved ball-end fuller cutter on BOTH ±Y faces (follows exact spine curve z=302..758!)
    f_rings: List[np.ndarray] = []
    n_fz = 72
    z_f0, z_f1 = 298.0, 758.0
    for i in range(n_fz):
        sf = i / (n_fz - 1)
        z = z_f0 + sf * (z_f1 - z_f0)
        u = (z - 268.0) / (860.0 - 268.0)
        xl, xr = float(cs_xL(z)), float(cs_xR(z))
        w = max(8.0, xr - xl)
        xc_f = xl + 0.30 * w
        end_s = 1.0
        if z < z_f0 + 18.0:
            end_s = max(0.14, math.sin(0.5 * math.pi * (z - z_f0) / 18.0))
        elif z > z_f1 - 28.0:
            end_s = max(0.12, math.sin(0.5 * math.pi * (z_f1 - z) / 28.0))
        hw_f = (0.145 * w) * end_s
        ht_spine = 6.2 * (1.0 - 0.66 * (u ** 0.92))
        depth_f = min(ht_spine * 0.42, 2.25) * (0.3 + 0.7 * end_s)
        y_bot = max(1.6, ht_spine - depth_f)
        y_top = ht_spine + 5.5
        th_u = np.linspace(0.0, math.pi, 11)
        xs_u = xc_f + hw_f * np.cos(th_u)
        ys_u = y_bot + (ht_spine - y_bot) * (1.0 - np.sin(th_u) ** 0.7)
        ring = np.vstack([
            np.column_stack([xs_u, ys_u, np.full_like(xs_u, z)]),
            np.array([[xc_f - hw_f * 1.08, y_top, z], [xc_f + hw_f * 1.08, y_top, z]]),
        ])
        f_rings.append(ring)
    fuller_p = dg.loft_rings_manifold(f_rings, cap_ends=True, name="e1_curved_fuller")
    blade = dg.batch_diff(blade_raw, [fuller_p, dg.mirror_y(fuller_p)])

    # 2. SCULPTED S-CURVE ELVEN CRESCENT CROSSGUARD WITH 2 EXACT PIERCED TEARDROP CUTOUTS!
    # Smooth outer botanical arc polygon tracing exact concept contour (z=228..312)
    guard_raw_pts = [
        (-28.0, 232.0), (-5.0, 238.0), (19.0, 231.0),
        (36.0, 237.0), (58.0, 241.0), (77.0, 249.0), (95.0, 263.0), (102.0, 275.0), (97.5, 290.5),
        (85.0, 283.0), (63.0, 279.0), (49.0, 265.0), (30.5, 261.0),
        (27.0, 280.0), (30.5, 304.0), (17.0, 286.0), (0.0, 314.0), (-16.0, 286.0), (-29.5, 302.0),
        (-29.5, 272.0), (-54.0, 269.0), (-73.0, 264.0), (-90.0, 253.0), (-101.8, 239.0), (-101.0, 231.0),
        (-74.0, 232.0), (-55.0, 236.0), (-41.0, 247.0), (-30.5, 242.0),
    ]
    guard_body = dg.make_beveled_xz_cutter(guard_raw_pts, half_depth_y=12.6, bevel_out=-3.2, bevel_y=4.2)

    # Raised sculpted central Elven botanical leaf-chevron langet (clean continuous bevel — zero crease artifact!)
    langet_pts = _smooth_closed_poly(
        [(-29.5, 248.0), (0.0, 236.0), (28.0, 250.0), (21.0, 278.0), (0.0, 314.0), (-22.0, 278.0)], n_out=32
    )
    langet = dg.make_beveled_xz_cutter(langet_pts, half_depth_y=16.0, bevel_out=-6.0, bevel_y=6.5)

    # Raised graceful S-curve sweeping quillon spine ridges (3D sculpted arms!)
    q_r_pts = np.array([[10.0, 0.0, 258.0], [42.0, 0.0, 252.0], [72.0, 0.0, 255.0], [98.0, 0.0, 284.0]])
    q_l_pts = np.array([[-10.0, 0.0, 258.0], [-42.0, 0.0, 257.0], [-72.0, 0.0, 252.0], [-98.0, 0.0, 234.0]])
    qr_w = np.array([10.5, 8.2, 6.4, 3.2])
    qr_h = np.array([13.2, 11.4, 9.8, 5.2])
    spine_r = dg.sweep_3d_sculpted_arm(q_r_pts, qr_w, qr_h, profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))
    spine_l = dg.sweep_3d_sculpted_arm(q_l_pts, qr_w, qr_h, profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))

    # Exact beveled teardrop negative-space cutout cutters (POST-UNION so zero ribs plug them!)
    void_r_poly = _smooth_closed_poly([(59.5, 259.5), (65.5, 270.0), (77.5, 276.2), (90.5, 276.5), (85.5, 264.5), (71.5, 258.5)], n_out=32)
    void_l_poly = _smooth_closed_poly([(-57.5, 255.5), (-68.5, 257.8), (-82.8, 251.0), (-87.5, 240.5), (-72.0, 239.2), (-61.5, 247.0)], n_out=32)
    vcut_r = dg.make_beveled_xz_cutter(void_r_poly, half_depth_y=36.0, bevel_out=2.6, bevel_y=4.2)
    vcut_l = dg.make_beveled_xz_cutter(void_l_poly, half_depth_y=36.0, bevel_out=2.6, bevel_y=4.2)

    guard = dg.batch_diff(dg.batch_union([guard_body, langet, spine_r, spine_l]), [vcut_r, vcut_l])

    # 3. CURVED ERGONOMIC HILT WITH TAUT OVERLAPPING DIAGONAL LEATHER WRAPS (`z=62..242`)!
    z_h_k = np.array([62.0, 86.0, 108.0, 130.0, 152.0, 174.0, 196.0, 218.0, 240.0], dtype=np.float64)
    cx_h_k = np.array([9.6, 4.0, -0.8, -4.6, -7.2, -8.2, -8.0, -6.2, -4.0], dtype=np.float64)
    rx_h_k = np.array([20.6, 20.4, 21.0, 21.0, 21.0, 21.8, 22.4, 23.0, 24.4], dtype=np.float64)
    cs_cx = CubicSpline(z_h_k, cx_h_k, bc_type="natural")
    cs_rx = CubicSpline(z_h_k, rx_h_k, bc_type="natural")

    # Loft curved taut diagonal shingle leather grip directly along `cs_cx(z)`!
    z_g0, z_g1 = 76.0, 224.0
    n_gz, n_gt = 160, 144
    zs_g = np.linspace(z_g0, z_g1, n_gz)
    ths_g = np.linspace(0.0, 2.0 * math.pi, n_gt, endpoint=False)
    u_fr = ths_g / (2.0 * math.pi)
    g_rings: List[np.ndarray] = []
    n_turns = 8.2 if rev == "R1" else 9.0
    for z in zs_g:
        s = (z - z_g0) / (z_g1 - z_g0)
        cx_z = float(cs_cx(z))
        rx_z = float(cs_rx(z)) * (0.985 + 0.03 * math.sin(math.pi * s))
        ry_z = rx_z * 0.72
        end_env = min(1.0, s / 0.04) * min(1.0, (1.0 - s) / 0.04)
        # Taut diagonal overlapping shingle straps (steep flat ramp, crisp overlap shadow lip!)
        p = (n_turns * s + 0.35 * u_fr + 0.02 * np.sin(2.0 * ths_g + 4.0 * s)) % 1.0
        ramp = np.where(
            p < 0.09,
            -0.85 - 0.75 * np.sin(math.pi * p / 0.09),
            np.where(p < 0.92, -0.85 + 1.85 * ((p - 0.09) / 0.83), -0.85 + 1.85 * (1.0 - (p - 0.92) / 0.08)),
        )
        # Subtle cord tension crease right along leather edge
        crease = -0.20 * np.exp(-(((p - 0.83) / 0.022) ** 2))
        off = (ramp + crease) * end_env
        ring = np.column_stack([
            cx_z + (rx_z + off) * np.cos(ths_g),
            (ry_z + off * 0.85) * np.sin(ths_g),
            np.full(n_gt, z),
        ])
        g_rings.append(ring)
    grip = dg.loft_rings_manifold(g_rings, cap_ends=True, name="e1_curved_leather_grip")

    # Sculpted curved fluted leaf upper collar (z=214..246) & curved V-chevron lower ferrule (z=56..88)!
    def _curved_fluted_collar(za: float, zb: float, extra_r: float = 2.6, n_flutes: int = 12) -> mf.Manifold:
        zs_c = np.linspace(za, zb, 24)
        ths_c = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
        rings_c: List[np.ndarray] = []
        for z in zs_c:
            sc = (z - za) / max(1e-3, zb - za)
            cx_z = float(cs_cx(min(240.0, max(62.0, z))))
            rx_z = float(cs_rx(min(240.0, max(62.0, z)))) + extra_r * (0.45 + 0.55 * math.sin(math.pi * sc))
            ry_z = rx_z * 0.74
            flute = 0.72 * np.abs(np.cos(n_flutes * 0.5 * ths_c)) * math.sin(math.pi * sc)
            # Subtle V-scallop border on top/bottom edges
            zv = z + (2.6 * np.cos(2.0 * ths_c) if sc < 0.25 else np.zeros_like(ths_c))
            rings_c.append(np.column_stack([cx_z + (rx_z + flute) * np.cos(ths_c), (ry_z + flute * 0.75) * np.sin(ths_c), zv]))
        return dg.loft_rings_manifold(rings_c, cap_ends=True, name="e1_fluted_collar")

    col_top = _curved_fluted_collar(214.0, 244.0, extra_r=3.4, n_flutes=14)
    col_bot = _curved_fluted_collar(62.0, 86.0, extra_r=2.8, n_flutes=10)

    # 4. SWEPT ASYMMETRIC FACETED BRONZE BEAK/LEAF FINIAL POMMEL (`z=0..76`)!
    pom_poly = [
        (-4.5, 0.0), (14.5, 0.5), (36.5, 11.5), (49.2, 32.0), (45.0, 46.5),
        (32.5, 62.0), (29.8, 76.0), (-11.5, 76.0), (-6.8, 52.0), (-3.8, 28.0),
    ]
    pom_body = dg.make_beveled_xz_cutter(pom_poly, half_depth_y=15.8, bevel_out=-5.6, bevel_y=7.2)
    # Sculpted curved ridge spine sweeping into beak tip
    p_sp = np.array([[10.0, 0.0, 74.0], [18.0, 0.0, 46.0], [28.0, 0.0, 24.0], [10.0, 0.0, 4.0]])
    pom_ridge = dg.sweep_3d_sculpted_arm(p_sp, [9.5, 11.2, 8.8, 3.6], [17.8, 19.6, 15.8, 7.2], profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0))
    # Subtle stepped chevron collar wrapping pommel-to-grip seam!
    pom_lip = dg.make_beveled_xz_cutter(
        [(-14.0, 68.0), (10.5, 86.0), (33.5, 66.0), (31.5, 60.0), (10.0, 76.0), (-12.5, 62.0)],
        half_depth_y=18.2, bevel_out=-2.2, bevel_y=2.6,
    )
    pom = dg.batch_union([pom_body, pom_ridge, pom_lip])

    # Assemble all pieces into single solid watertight manifold!
    # Tiny internal overlap tang joins pom->grip->col_top->guard->blade cleanly
    return dg.batch_union([pom, col_bot, grip, col_top, guard, blade])


# ==============================================================================
# 2. V1_VIKING_SEAX_DAGGER (440 mm tall — broken-back Norse seax + interlace spine!)
# ==============================================================================
def build_v1_seax(rev: str = "R1") -> mf.Manifold:
    """
    Constructs the museum-grade Viking Broken-Back Seax Dagger (`440 mm` tall) directly from
    exact extracted blueprint coordinates (zero Tripo, 100% watertight `manifold3d`):
      - Iconic straight-right cutting edge w/ crisp semicircular choil notch (`z=193.5`) +
        dramatic clipped broken-back left spine snapping at `z=340` to tip `(+21.8, 440)`!
      - Scandinavian single-bevel asymmetric blade cross-section (`half_t=7.4 -> 3.4 mm` distal taper).
      - Deeply recessed spine panel housing crisp chunky raised 2-strand chiseled Norse interlace
        strapwork + twin engraved V-groove border fuller lines tracing the clipped shoulder!
      - Heavy riveted stepped bronze bolster guard + bog-oak organic grip + twin keywork ferrules +
        triple-molded divider rings + taut diagonal central leather wrap + faceted 3-lobe pommel!
    """
    # 1. HEAVY BROKEN-BACK NORSE SEAX BLADE (`z=182..440`) — broad smooth planar bevel (zero zebra banding!)
    n_bz = 48
    zs_b = np.linspace(182.0, 440.0, n_bz)
    b_rings: List[np.ndarray] = []
    for z in zs_b:
        u = (z - 182.0) / (440.0 - 182.0)
        if z <= 340.0:
            xl = -28.8
            xr = 29.2
        else:
            tc = (z - 340.0) / 100.0
            xl = -28.8 * (1.0 - tc) + 20.6 * tc
            xr = 29.2 * (1.0 - tc) + 23.0 * tc
        w = max(1.8, xr - xl)
        # Authentic hefty Seax spine distal taper: 7.4mm half-t -> 3.2mm at clip -> 1.4mm tip!
        ht_spine = 7.4 * (1.0 - 0.52 * (u ** 0.95))
        if z > 340.0:
            tc = (z - 340.0) / 100.0
            ht_spine *= (1.0 - 0.55 * (tc ** 1.1))
        # Wide flat forged iron cheek from xl -> bevel shoulder (~58% width), then crisp grind bevel to razor edge!
        x_sh = xl + (0.64 if z <= 340.0 else max(0.32, 0.64 - 0.30 * ((z - 340.0) / 100.0))) * w
        et = 0.52 if z < 430.0 else max(0.32, 0.52 * (1.0 - (z - 430.0) / 14.0))
        x_sp_ch = xl + min(2.2, 0.08 * w)
        ring = np.array([
            [xl, -ht_spine * 0.72, z],
            [x_sp_ch, -ht_spine, z],
            [x_sh, -ht_spine * 0.92, z],
            [xr, -et, z],
            [xr, +et, z],
            [x_sh, +ht_spine * 0.92, z],
            [x_sp_ch, +ht_spine, z],
            [xl, +ht_spine * 0.72, z],
        ], dtype=np.float64)
        b_rings.append(ring)
    blade_raw = dg.loft_rings_manifold(b_rings, cap_ends=True, name="v1_seax_blade")

    # Crisp semicircular choil notch on right cutting edge right above bolster (z=193.5)!
    choil_cut = mf.Manifold.cylinder(30.0, 4.7, 4.7, circular_segments=28).rotate([90.0, 0.0, 0.0]).translate([29.8, 15.0, 193.5])

    # Recessed Norse spine interlace panel pocket (x = -24.5 .. -10.5, z = 190 .. 340 + clipped corner!)
    panel_poly = [(-24.6, 190.0), (-9.6, 190.0), (-9.6, 355.0), (-24.6, 336.0)]
    pkt_cut = (
        mf.Manifold.extrude(mf.CrossSection([panel_poly]), 4.2)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, 9.2, 0.0])
    )
    # Crisp twin engraved parallel V-groove border fuller lines tracing spine -> clipped angle!
    fline_pts1 = np.array([[-7.2, 0.0, 190.0], [-7.2, 0.0, 352.0], [12.0, 0.0, 405.0]])
    fline_pts2 = np.array([[-4.4, 0.0, 190.0], [-4.4, 0.0, 349.0], [14.2, 0.0, 400.0]])
    fl_cut_a = dg.sweep_3d_sculpted_arm(fline_pts1, [0.95, 0.90, 0.55], [2.4, 2.2, 1.4], profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)).translate([0.0, 6.2, 0.0])
    fl_cut_b = dg.sweep_3d_sculpted_arm(fline_pts2, [0.85, 0.80, 0.50], [2.2, 2.0, 1.2], profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)).translate([0.0, 5.8, 0.0])

    # Crisp chunky raised 3-strand Norse interlace plait seated inside the deeply recessed spine panel!
    interlace_parts: List[mf.Manifold] = []
    for sy in (+1.0, -1.0):
        # Tapered upper section stops cleanly below z=335 so never protrudes out the clipped spine!
        interlace_parts.append(
            lego.build_chiseled_dwarven_plait_panel(
                -22.8, -11.4, z_center=264.0, half_h=70.0, y_base=6.0, sy=sy,
                n_strands=2 if rev == "R1" else 3, n_cycles=4.5, weave_amp_mm=1.05,
                ribbon_w=2.3 if rev == "R1" else 2.05, ribbon_thk=2.45,
                profile="beveled_bar", orientation="vertical", add_frame_and_rivets=False,
            )
        )
        # Crisp beveled border frame tracing the exact Norse spine panel perimeter!
        fpts = np.array([
            [-24.4, sy * 6.9, 190.5], [-9.8, sy * 6.9, 190.5],
            [-9.8, sy * 6.4, 353.5], [-24.4, sy * 6.4, 336.0], [-24.4, sy * 6.9, 190.5],
        ])
        interlace_parts.append(dg.sweep_3d_sculpted_arm(fpts, 1.65, 2.2, profile="cnc_hex", ref_normal=(0.0, sy, 0.0)))

    # Hand-forged hammered iron flat plate inside the cheek bay — recessed cleanly away from satin grind bevel (eliminates zebra stripes!)
    cheek_poly = [(-5.0, 190.0), (6.5, 190.0), (12.0, 385.0), (8.2, 385.0), (-5.0, 344.0)]
    cheek_peen = [
        lego.build_forged_hammer_peen_plate(
            cheek_poly, y_back=1.5, y_front=6.65 if rev == "R2" else 6.35, sy=sy,
            dimple_depth_mm=0.44, cell_mm=7.4, step_mm=1.35, seed=81 if sy > 0 else 83,
        )
        for sy in (+1.0, -1.0)
    ]
    # Note: subtract choil & fullers AFTER unioning interlace + blade!
    blade = dg.batch_diff(
        dg.batch_union([dg.batch_diff(blade_raw, [pkt_cut, dg.mirror_y(pkt_cut)]), *interlace_parts, *cheek_peen]),
        [choil_cut, fl_cut_a, dg.mirror_y(fl_cut_a), fl_cut_b, dg.mirror_y(fl_cut_b)],
    )

    # 2. HEAVY SOLID CONTINUOUS CAST-BRONZE BOLSTER GUARD (zero overhang shadow gap in edge-on view!)
    b_raw = dg.make_beveled_xz_cutter(
        [(-36.5, 159.5), (36.5, 159.5), (36.5, 186.0), (-36.5, 186.0)],
        half_depth_y=15.0, bevel_out=-2.8, bevel_y=3.2,
    )
    b_core = mf.Manifold.cube([68.0, 26.8, 28.0], center=True).translate([0.0, 0.0, 173.0])
    bolster_rivets = [
        _dome_rivet(sx * 19.0, 14.8, 173.0, sy, rad=3.2, h_dome=2.8)
        for sx in (-1.0, +1.0)
        for sy in (+1.0, -1.0)
    ]
    bolster = dg.batch_union([b_raw, b_core, *bolster_rivets])

    # 3. CARVED BOG-OAK GRIP + KEYWORK FERRULES + DIVIDERS + TAUT DIAGONAL LEATHER WRAP!
    core_haft = dg.revolve_profile_rz(
        [(0.0, 36.0), (18.2, 36.0), (19.0, 56.0), (21.6, 102.0), (19.2, 146.0), (19.4, 162.0), (0.0, 162.0)],
        segs=56, scale_x=1.0, scale_y=0.76,
    )
    fer_lo = _make_norse_keywork_collar(48.0, rx=19.8, ry=15.0, hh=7.6, n_keys=10)
    fer_hi = _make_norse_keywork_collar(152.0, rx=20.0, ry=15.2, hh=7.8, n_keys=10)

    # Organic non-periodic bog-oak upper & lower wood sections
    wood_lo = lego.build_organic_oak_wood_shaft(53.0, 79.0, rx=20.8, ry=15.8, grain_depth_mm=0.78, n_theta=160, n_z=36, seed=31)
    wood_hi = lego.build_organic_oak_wood_shaft(125.0, 147.0, rx=20.6, ry=15.6, grain_depth_mm=0.78, n_theta=160, n_z=36, seed=37)

    # Twin triple-molded beveled bronze divider rings flanking central leather grip!
    div_lo = dg.revolve_profile_rz(
        [(0.0, 74.0), (21.2, 74.0), (23.2, 76.2), (23.2, 78.8), (22.0, 80.0), (23.0, 81.8), (21.2, 83.2), (0.0, 83.2)],
        segs=56, scale_x=1.0, scale_y=0.76,
    )
    div_hi = dg.revolve_profile_rz(
        [(0.0, 121.0), (21.2, 121.0), (23.0, 122.4), (22.0, 124.2), (23.2, 125.4), (23.2, 128.0), (21.2, 130.2), (0.0, 130.2)],
        segs=56, scale_x=1.0, scale_y=0.76,
    )
    # Central taut diagonal shingle cowhide leather cord wrap (`z=81..123`)
    leather = lego.build_taut_diagonal_leather_wrap(81.0, 123.0, rx=22.4, ry=17.0, n_turns=3.8, step_mm=1.65, stitch=True, seed=55)

    # 4. SOLID CONTINUOUS VIKING FACETED 3-LOBE COCKED-HAT BRONZE POMMEL (`z=0..42`, zero edge-on gaps!)
    p_bar = dg.make_beveled_xz_cutter(
        [(-33.4, 26.5), (33.4, 26.5), (33.4, 34.8), (-33.4, 34.8)],
        half_depth_y=15.0, bevel_out=-2.6, bevel_y=3.0,
    )
    p_neck = dg.make_beveled_xz_cutter(
        [(-25.0, 32.0), (25.0, 32.0), (21.0, 42.0), (-21.0, 42.0)],
        half_depth_y=13.8, bevel_out=-2.0, bevel_y=2.2,
    )
    hat_poly = [(-32.8, 28.5), (-27.0, 16.5), (-15.0, 8.8), (0.0, 4.5), (15.0, 8.8), (27.0, 16.5), (32.8, 28.5)]
    hat_core = dg.make_beveled_xz_cutter(hat_poly, half_depth_y=14.8, bevel_out=-4.4, bevel_y=6.2)
    lobe_ribs: List[mf.Manifold] = []
    for ang_deg, w_r, len_r in [(-44.0, 4.4, 22.0), (0.0, 5.6, 23.0), (+44.0, 4.4, 22.0)]:
        ar = math.radians(ang_deg)
        p0 = np.array([0.0, 0.0, 29.0])
        p1 = np.array([math.sin(ar) * len_r, 0.0, 29.0 - math.cos(ar) * len_r])
        lobe_ribs.append(dg.sweep_3d_sculpted_arm(np.array([p0, 0.5*(p0+p1), p1]), [w_r, w_r * 1.15, w_r * 0.65], [16.8, 17.4, 11.8], profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0)))
    peen_dome = dg.revolve_profile_rz(
        [(0.0, 0.0), (3.8, 0.5), (7.0, 3.2), (7.0, 8.5), (0.0, 8.5)],
        segs=24, scale_x=1.0, scale_y=0.82,
    )
    # Solid internal tang fusion core so Edge-On view shows ZERO gap slot between cocked-hat & bar!
    p_tang = mf.Manifold.cube([36.0, 24.0, 24.0], center=True).translate([0.0, 0.0, 24.0])
    pommel = dg.batch_union([p_bar, p_neck, p_tang, hat_core, *lobe_ribs, peen_dome])

    return dg.batch_union([pommel, core_haft, fer_lo, fer_hi, wood_lo, wood_hi, div_lo, div_hi, leather, bolster, blade])


# ==============================================================================
# SELECTIVE ZONE-PROTECTED MICRO-FINISHING CONFIGS (CURVED SABER & SEAX!)
# ==============================================================================
def get_e1_finish_config(mask_png: Path, strength: float = 1.0) -> SelectiveFinishConfig:
    zones = [
        FinishZoneSpec("pommel", "cast_metal", (0.0, 82.0), priority=10),
        FinishZoneSpec("pom_crest", "protect_crest", (8.0, 74.0), y_abs_min=11.0, priority=18),
        FinishZoneSpec("leather_grip", "leather", (82.0, 218.0), priority=12),
        FinishZoneSpec("col_bot", "cast_metal", (60.0, 86.0), priority=14),
        FinishZoneSpec("col_top", "cast_metal", (214.0, 246.0), priority=14),
        FinishZoneSpec("guard", "cast_metal", (228.0, 316.0), priority=10),
        FinishZoneSpec("guard_crest", "protect_crest", (236.0, 310.0), y_abs_min=11.0, priority=19),
        # Sweeping curved blade: forged spine flat + AUTO thin-wedge protection locks entire convex razor edge!
        FinishZoneSpec("blade_forged", "forged_metal", (290.0, 862.0), priority=11),
        FinishZoneSpec("saber_tip", "protect_edge", (790.0, 862.0), priority=28),
    ]
    return SelectiveFinishConfig(
        max_tris=335_000,
        subdivide_passes=5,
        subdivide_min_edge_forged_mm=2.5,
        subdivide_min_edge_organic_mm=2.2,
        subdivide_min_edge_seam_mm=2.2,
        subdivide_min_edge_cast_mm=2.8,
        edge_thickness_protect_mm=5.8,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=29.0,
        protect_falloff_rings=2,
        concave_crease_deg=20.0,
        fillet_iters=6,
        fillet_push_mm=0.28 * strength,
        fillet_max_disp_mm=0.42 * strength,
        shoulder_min_deg=28.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=3,
        shoulder_max_disp_mm=0.20 * strength,
        forged_peen_depth_mm=0.26 * strength,
        forged_peen_cell_mm=10.5,
        forged_scale_mm=0.055 * strength,
        cast_grain_mm=0.048 * strength,
        wood_fiber_depth_mm=0.20 * strength,
        leather_pebble_mm=0.09 * strength,
        seam_band_mm=3.0,
        seam_tuck_mm=0.26 * strength,
        seam_collar_ease_mm=0.14 * strength,
        seed=613,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def get_v1_finish_config(mask_png: Path, strength: float = 1.0) -> SelectiveFinishConfig:
    zones = [
        FinishZoneSpec("pommel", "cast_metal", (0.0, 42.0), priority=10),
        FinishZoneSpec("pom_crest", "protect_crest", (4.0, 32.0), y_abs_min=10.0, priority=18),
        FinishZoneSpec("fer_lo", "cast_metal", (40.0, 56.0), priority=14),
        FinishZoneSpec("wood_lo", "wood", (54.0, 76.0), priority=12),
        FinishZoneSpec("div_lo", "cast_metal", (73.0, 84.0), priority=14),
        FinishZoneSpec("leather_mid", "leather", (82.0, 122.0), priority=12),
        FinishZoneSpec("div_hi", "cast_metal", (120.0, 131.0), priority=14),
        FinishZoneSpec("wood_hi", "wood", (129.0, 146.0), priority=12),
        FinishZoneSpec("fer_hi", "cast_metal", (144.0, 161.0), priority=14),
        FinishZoneSpec("bolster", "cast_metal", (159.0, 187.0), priority=10),
        # Broken-back Seax blade: hammered iron flat + protected Norse interlace crests + razor right edge!
        FinishZoneSpec("blade_forged", "forged_metal", (186.0, 441.0), priority=11),
        FinishZoneSpec("norse_crests", "protect_crest", (190.0, 354.0), x_range=(-30.0, -8.0), y_abs_min=4.5, priority=24),
        # Lock ENTIRE ground satin cutting bevel flat (x >= 7mm) dead-smooth -> zero zebra normal banding!
        FinishZoneSpec("razor_edge", "protect_edge", (186.0, 360.0), x_range=(7.0, 34.0), priority=28),
        FinishZoneSpec("clip_tip", "protect_edge", (392.0, 442.0), priority=28),
    ]
    return SelectiveFinishConfig(
        max_tris=330_000,
        subdivide_passes=5,
        subdivide_min_edge_forged_mm=2.0,
        subdivide_min_edge_organic_mm=1.8,
        subdivide_min_edge_seam_mm=1.8,
        subdivide_min_edge_cast_mm=2.4,
        edge_thickness_protect_mm=4.6,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=29.0,
        protect_falloff_rings=2,
        concave_crease_deg=20.0,
        fillet_iters=5,
        fillet_push_mm=0.22 * strength,
        fillet_max_disp_mm=0.36 * strength,
        shoulder_min_deg=28.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=2,
        shoulder_max_disp_mm=0.18 * strength,
        forged_peen_depth_mm=0.28 * strength,
        forged_peen_cell_mm=8.4,
        forged_scale_mm=0.055 * strength,
        cast_grain_mm=0.045 * strength,
        wood_fiber_depth_mm=0.20 * strength,
        leather_pebble_mm=0.085 * strength,
        seam_band_mm=2.6,
        seam_tuck_mm=0.22 * strength,
        seam_collar_ease_mm=0.12 * strength,
        seed=719,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="R1")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--strength", type=float, default=1.0)
    args = ap.parse_args()

    drive = find_drive_root()
    v4 = drive / "06_Parametric_Suites" / "12_AutoLab_V4_Finish_9Plus"
    cdir = v4 / "00_Concepts"
    wroot = v4 / "02_New_Curved_Weapons"
    abroot = v4 / "03_Blind_Before_After"

    specs = {
        "E1_Elven_Curved_Saber": {
            "build": lambda: build_e1_saber(args.rev),
            "concept": cdir / "E1_Elven_Curved_Saber.jpg",
            "fin_cfg": get_e1_finish_config,
            "qa_bounds": ((780.0, 940.0), 260.0, 14.0),
            "macro_z": (0.04, 0.42),
            "part_zoom": ("Curved_Guard_Cutouts_Grip_Macro", (0.02, 0.44)),
        },
        "V1_Viking_Seax_Dagger": {
            "build": lambda: build_v1_seax(args.rev),
            "concept": cdir / "V1_Viking_Seax_Dagger.jpg",
            "fin_cfg": get_v1_finish_config,
            "qa_bounds": ((390.0, 500.0), 120.0, 14.0),
            "macro_z": (0.12, 0.72),
            "part_zoom": ("Bolster_InterlaceSpine_Choil_Macro", (0.10, 0.78)),
        },
    }

    targets = args.only if args.only else list(specs.keys())
    render_jobs: List[Dict[str, Any]] = []
    meta_all: Dict[str, Any] = {}

    for aid in targets:
        sp = specs[aid]
        rdir = wroot / aid / f"{args.rev}_RAW"
        fdir = wroot / aid / f"{args.rev}_FIN"
        rdir.mkdir(parents=True, exist_ok=True)
        fdir.mkdir(parents=True, exist_ok=True)

        raw_stl = rdir / f"{aid}_{args.rev}_RAW.stl"
        fin_stl = fdir / f"{aid}_{args.rev}_FIN.stl"
        mask_png = fdir / f"{aid}_{args.rev}_FIN_zone_mask.png"

        t0 = time.perf_counter()
        m = sp["build"]()
        export_manifold_stl(m, raw_stl, keep_largest_island=True, max_tris=280_000)
        qa_r = audit_prop_stl(raw_stl, height_range_mm=sp["qa_bounds"][0], max_width_mm=sp["qa_bounds"][1], min_depth_mm=sp["qa_bounds"][2])
        print(f"  [{aid}/{args.rev}_RAW] {time.perf_counter()-t0:.1f}s | {qa_r['dims_mm']} | {qa_r['triangles']:,} tris | open={qa_r['open_edges']} nm={qa_r['nonmanifold_edges']} isl={qa_r['islands']} | pass={qa_r['qa_pass']}")

        tel = apply_selective_finish(raw_stl, fin_stl, sp["fin_cfg"](mask_png, args.strength), fdir / f"{aid}_{args.rev}_FIN_telemetry.json")
        qa_f = audit_prop_stl(fin_stl, height_range_mm=sp["qa_bounds"][0], max_width_mm=sp["qa_bounds"][1], min_depth_mm=sp["qa_bounds"][2])
        print(
            f"  [{aid}/{args.rev}_FIN] {tel['runtime_s']}s | {qa_f['triangles']:,} tris | "
            f"edge_max_disp={tel['max_disp_edge_core_mm']}mm | prot_edge={tel['pct_protected_edge']}% | "
            f"prot_crest={tel['pct_protected_crest']}% | forged={tel['pct_forged_wear']}% | "
            f"fillets={tel['pct_concave_fillets']}% | pass={qa_f['qa_pass']}"
        )

        ra, rh = rdir / f"{aid}_{args.rev}_RAW_Audit4P.png", rdir / f"{aid}_{args.rev}_RAW_Hero.png"
        fa, fh = fdir / f"{aid}_{args.rev}_FIN_Audit4P.png", fdir / f"{aid}_{args.rev}_FIN_Hero.png"
        render_jobs.extend([
            {"stl": str(raw_stl), "out": str(ra), "mode": "audit4", "macro_z_frac": sp["macro_z"], "width": 2160, "height": 860, "samples": args.samples},
            {"stl": str(raw_stl), "out": str(rh), "mode": "hero", "width": 720, "height": 960, "samples": args.samples},
            {"stl": str(fin_stl), "out": str(fa), "mode": "audit4", "macro_z_frac": sp["macro_z"], "width": 2160, "height": 860, "samples": args.samples},
            {"stl": str(fin_stl), "out": str(fh), "mode": "hero", "width": 720, "height": 960, "samples": args.samples},
        ])
        meta_all[aid] = {
            "raw_stl": str(raw_stl), "fin_stl": str(fin_stl), "raw_aud": str(ra), "fin_aud": str(fa),
            "raw_hero": str(rh), "fin_hero": str(fh), "rdir": str(rdir), "fdir": str(fdir),
            "mask_png": str(mask_png), "qa_raw": qa_r, "qa_fin": qa_f, "telemetry": tel,
            "concept": str(sp["concept"]), "part_zoom": sp["part_zoom"],
        }

    tr = time.perf_counter()
    print(f"[Cycles OPTIX] Rendering {len(render_jobs)} curved-weapon views (samples={min(44, args.samples)})...")
    render_v4_batch(render_jobs, samples=min(44, args.samples))
    print(f"[Cycles OPTIX] Done in {time.perf_counter()-tr:.1f}s")

    for idx, (aid, info) in enumerate(meta_all.items()):
        cp = Path(info["concept"])
        rd = Path(info["rdir"]) / f"{aid}_{args.rev}_RAW_diff.jpg"
        fd = Path(info["fdir"]) / f"{aid}_{args.rev}_FIN_diff.jpg"
        cv_r = compare_stl_to_concept(Path(info["raw_stl"]), cp, out_diff_img=rd, title=f"RAW {aid} {args.rev}", allow_mirror_x=False)
        cv_f = compare_stl_to_concept(Path(info["fin_stl"]), cp, out_diff_img=fd, title=f"FIN {aid} {args.rev}", allow_mirror_x=False)
        info["cv_raw"], info["cv_fin"] = cv_r, cv_f
        print(
            f"  [CV {aid}] RAW IoU={cv_r['silhouette_iou']:.2f}% Void={cv_r['void_match_score']:.1f}% Ch={cv_r['chamfer_dist_pct']:.2f}% "
            f"-> FIN IoU={cv_f['silhouette_iou']:.2f}% Void={cv_f['void_match_score']:.1f}% Ch={cv_f['chamfer_dist_pct']:.2f}%"
        )
        # Blind Before vs After A/B
        ab_f = abroot / f"{aid}_{args.rev}_BeforeAfter_Full_BlindAB.jpg"
        kf = compose_blind_ab_sheet(
            Path(info["raw_aud"]), Path(info["fin_aud"]), cp, ab_f,
            prev_diff_img=rd, curr_diff_img=fd, seed=7100 + idx * 41,
            key_out_path=abroot / f"{aid}_{args.rev}_BeforeAfter_Full_key.json",
        )
        kf["prev_label"], kf["curr_label"] = f"{aid}_{args.rev}_RAW", f"{aid}_{args.rev}_FIN"
        (abroot / f"{aid}_{args.rev}_BeforeAfter_Full_key.json").write_text(json.dumps(kf, indent=2), encoding="utf-8")

        pname, zr = info["part_zoom"]
        ab_m = abroot / f"{aid}_{args.rev}_BeforeAfter_Macro_BlindAB.jpg"
        km = compose_part_macro_blind_ab(
            pname, Path(info["raw_aud"]), Path(info["fin_aud"]), cp, zr, ab_m,
            seed=7500 + idx * 41, key_out_path=abroot / f"{aid}_{args.rev}_BeforeAfter_Macro_key.json",
        )
        km["prev_label"], km["curr_label"] = f"{aid}_{args.rev}_RAW", f"{aid}_{args.rev}_FIN"
        (abroot / f"{aid}_{args.rev}_BeforeAfter_Macro_key.json").write_text(json.dumps(km, indent=2), encoding="utf-8")
        (Path(info["fdir"]) / f"{aid}_{args.rev}_FIN_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    print("[DONE] Curved weapons foundry complete!")


if __name__ == "__main__":
    main()
