#!/usr/bin/env python3
"""
EmberCore Flat Openwork Filigree Studies — V3 Museum-Grade "Fuck That Is Cool" Edition
======================================================================================
All 7 flat openwork bronze filigree panels (`160.0 x 100.0 x ~5.5 mm`, `open=0`, `nm=0`,
`islands=1`, ZERO supports) refined through dual macro visual audits:
  - ZERO volcano smokestack clasps (`height_z` strictly absolute above `Z=0`!)
  - ZERO coplanar `Z=0` boolean skins (`z_bot = -0.35..-0.45` sliced cleanly at `Z=0`!)
  - ZERO jagged pinecone/dino-spike leaves (silky botanical leaves + smooth Gothic/Celtic ribbons!)
  - ZERO `D`-ring crescent mouth chords (fixed 1-sign-flip horn strut angle!)
  - ZERO star-tip needle poke-throughs (`r_card` & `r_diag` hard-clamped inside rings!)
  - ZERO `|||` radiator clamps on `Fil05` (replaced with concave dragon claw-horns!)
  - ZERO jagged rose-wheel rim wedges on `Fil06` (continuous 8-petal trefoil ribbons!)
  - Clean beveled vertical framing stiles closing left/right borders on flat test prints!
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

W = fp.PANEL_W  # 160.0 mm
H = fp.PANEL_H  # 100.0 mm


def _calligraphic_taper(n: int, root_w: float, belly_w: float, tip_w: float, belly_pos: float = 0.38) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)
    b = np.exp(-((t - belly_pos) / 0.25) ** 2)
    return tip_w + (root_w - tip_w) * (1.0 - t) + (belly_w - 0.5 * (root_w + tip_w)) * b


# ==============================================================================
# FILIGREE 01 (V6): ASYMMETRIC PHASE-SHIFTED ELVEN BRIAR VINE
# (ZERO `<X> <X>` Symmetric Diamonds! Organic 115°-Phase Intertwined Boughs +
#  Tangent-Peeling Botanical Tendrils + 28° Forward-Flowing Leaf Sprays + Briar Thorns!)
# ==============================================================================
def build_fil01_armored_elven_briar_vine(with_side_stiles: bool = True) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=8.0, z_top=4.95, style="beaded", with_side_stiles=with_side_stiles, stile_w=3.2)
    ]
    for k in range(5):
        xr = k * 40.0 + 20.0
        for yr in (4.0, H - 4.0):
            parts.append(mf.Manifold.sphere(1.25, 14).scale([1.0, 1.0, 0.72]).translate([xr, yr, 4.50]))

    # TIER 1: TWO ASYMMETRIC, PHASE-SHIFTED (`+118°` — NOT mirrored!) ORGANIC ELVEN BRIAR BOUGHS!
    # Eliminates symmetric `< > < >` diamond-kite framing completely; creates lush flowing Rivendell S-ribbons!
    xs = np.linspace(-22.0, W + 22.0, 460)
    th = (xs / 160.0) * 2.0 * math.pi

    def b1_y(x_arr):
        t = (x_arr / 160.0) * 2.0 * math.pi
        return 50.0 + 32.5 * np.sin(t) + 6.2 * np.cos(2.0 * t - 0.45)

    def b2_y(x_arr):
        t = (x_arr / 160.0) * 2.0 * math.pi
        return 50.0 + 31.5 * np.sin(t + 2.08) - 5.4 * np.sin(2.0 * t + 0.30)

    def b3_y(x_arr):
        # Slender graceful 3rd counter-undulating companion vine weaving organically across the open middle river!
        t = (x_arr / 160.0) * 2.0 * math.pi
        return 50.0 - 24.5 * np.cos(t - 0.65) + 4.8 * np.sin(2.0 * t + 0.90)

    def b_tan_deg(fn, x_val: float, forward: float = 1.0) -> float:
        dx = 0.25
        dy = float(fn(x_val + dx) - fn(x_val - dx))
        return math.degrees(math.atan2(forward * dy, forward * (2.0 * dx)))

    y1 = b1_y(xs)
    z1 = 4.65 + 0.75 * np.sin(th + 0.8)
    hw1 = 2.45 + 0.45 * np.cos(th - 0.3)

    y2 = b2_y(xs)
    z2 = 4.45 - 0.75 * np.sin(th + 0.8)
    hw2 = 2.15 + 0.38 * np.sin(th + 0.5)

    y3 = b3_y(xs)
    z3 = 3.55 + 0.45 * np.cos(2.0 * th)
    hw3 = 1.48 + 0.25 * np.sin(th - 0.4)

    parts.append(fp.sweep_openwork_bar(
        np.column_stack([xs, y1]), half_w=hw1, height_z=z1,
        profile_kind="bark_vine", z_bot=-0.38, cap_round_ends=False, name="bough_1"
    ))
    parts.append(fp.sweep_openwork_bar(
        np.column_stack([xs, y2]), half_w=hw2, height_z=z2,
        profile_kind="bark_vine", z_bot=-0.36, cap_round_ends=False, name="bough_2"
    ))
    parts.append(fp.sweep_openwork_bar(
        np.column_stack([xs, y3]), half_w=hw3, height_z=z3,
        profile_kind="repousse_dome", z_bot=-0.34, cap_round_ends=False, name="bough_3"
    ))

    # Helper: spawn a sleek curved botanical leaf growing at an organic `26°-34°` forward angle directly OFF a vine!
    def add_vine_leaf(fn, x_val: float, dir_x: float, side_deg: float, length: float, max_hw: float, bend: float):
        y_val = float(fn(x_val))
        ang_v = b_tan_deg(fn, x_val, forward=dir_x)
        ang_l = math.radians(ang_v + side_deg)
        p0 = np.array([x_val, y_val], dtype=np.float64)
        u = np.array([math.cos(ang_l), math.sin(ang_l)], dtype=np.float64)
        # Sleek 2.2 mm curved petiole stem (ZERO clunky cylinder collar!)
        p_stem_end = p0 + 2.2 * u
        p_tip = p0 + length * u
        parts.append(fp.sweep_openwork_bar(
            np.vstack([p0, p_stem_end]), half_w=0.58, height_z=2.55,
            profile_kind="forged_gothic", z_bot=-0.30, cap_round_ends=False, name="petiole"
        ))
        parts.append(fp.build_smooth_botanical_leaf(
            tuple(p_stem_end), tuple(p_tip), max_hw=max_hw, height_z=2.85, curve_bend=bend
        ))

    # Helper: spawn a sharp swept rose-briar thorn (`4.8-5.6 mm`, `0.16 mm` razor point) directly OFF a primary bough!
    def add_vine_thorn(fn, x_val: float, dir_x: float, side_deg: float, length: float = 5.4):
        y_val = float(fn(x_val))
        ang_v = b_tan_deg(fn, x_val, forward=dir_x)
        ang_t = math.radians(ang_v + side_deg)
        p0 = (x_val, y_val)
        p_tip = (x_val + length * math.cos(ang_t), y_val + length * math.sin(ang_t))
        bend_sgn = -1.0 if side_deg > 0 else 1.0
        parts.append(fp.build_sharp_batwing_cusp(
            p0, p_tip, root_hw=1.50, tip_hw=0.16,
            height_z=3.45, tip_z=0.70, curve_bend=bend_sgn * 1.6, n_pts=22
        ))

    # TIER 2 & 3: PERIODIC (`160 mm`) ASYMMETRIC ORGANIC SPIRAL TENDRILS, BOTANICAL LEAF SPRAYS & BRIAR THORNS
    # Every single tendril, leaf, and thorn grows mathematically OFF `b1_y`, `b2_y`, or `b3_y` -> ZERO floaters!
    for tile_k in (-1, 0, 1):
        xo = tile_k * 160.0

        # A. 14 GRACEFUL ASYMMETRIC TANGENT-PEELING CALLIGRAPHIC SPIRAL TENDRILS (`tip_hw=0.34 mm` silky curl!)
        #    Distributed across EVERY upper, middle, and lower amber bay for organic Rivendell flow (`~44%` glow)!
        tendril_specs = [
            # (vine_fn, x_local, dir_x, deg_off, arc_len, turn_deg, sign, root_hw)
            (b1_y,  18.0, +1.0, -18.0, 46.0, 315.0, -1.0, 1.55),
            (b1_y,  48.0, +1.0, +20.0, 40.0, 300.0, +1.0, 1.45),
            (b1_y,  66.0, -1.0, -16.0, 44.0, 310.0, -1.0, 1.50),
            (b1_y,  98.0, +1.0, -22.0, 46.0, 315.0, -1.0, 1.50),
            (b1_y, 126.0, +1.0, +18.0, 42.0, 305.0, +1.0, 1.45),
            (b1_y, 146.0, -1.0, +18.0, 42.0, 300.0, +1.0, 1.42),
            (b2_y,  12.0, +1.0, +18.0, 44.0, 310.0, +1.0, 1.45),
            (b2_y,  34.0, -1.0, +20.0, 42.0, 305.0, +1.0, 1.42),
            (b2_y,  60.0, +1.0, -18.0, 48.0, 320.0, -1.0, 1.50),
            (b2_y,  88.0, +1.0, +18.0, 44.0, 310.0, +1.0, 1.45),
            (b2_y, 114.0, -1.0, -20.0, 46.0, 315.0, -1.0, 1.48),
            (b2_y, 140.0, +1.0, -18.0, 44.0, 310.0, -1.0, 1.45),
            (b3_y,  38.0, +1.0, +22.0, 38.0, 295.0, +1.0, 1.32),
            (b3_y, 118.0, -1.0, -24.0, 32.0, 285.0, -1.0, 1.30),  # Shortened 6mm -> clears upper-right leaf edge cleanly!
            # V7 Lake-Fillers: sweeping tendrils right into the `left-center` (`x=25..58, y=42..72`) lake!
            (b1_y,  34.0, +1.0, -32.0, 52.0, 320.0, -1.0, 1.52),
            (b2_y,  46.0, +1.0, +38.0, 48.0, 310.0, +1.0, 1.48),
        ]
        for fn_t, xl, dx_t, d_off, alen, tdeg, sgn_t, rhw in tendril_specs:
            xv = xo + xl
            yv = float(fn_t(xv))
            th0 = b_tan_deg(fn_t, xv, forward=dx_t) + d_off
            parts.append(fp.build_scroll_volute_bar(
                (xv, yv), theta0_deg=th0, arc_len=alen, total_turn_deg=tdeg, curv_pow=1.42, sign=sgn_t,
                root_hw=rhw, tip_hw=0.34, z_root=3.45, z_tip=2.05, profile_kind="repousse_dome", n=64
            ))

        # B. RAIL-TIED ORGANIC CORNER TENDRILS (fills `top-left` & `bottom-center` rail pockets + ties boughs solidly!)
        for xr_tie, y_r, th_r, al_r, sgn_r in [
            ( 10.0, 91.8,  -38.0, 36.0, -1.0),
            ( 26.0, 91.8,  -20.0, 42.0, -1.0),  # Fills `top-left` corner lake (`x=20..46, y=78..91`)!
            ( 86.0, 91.8, -138.0, 36.0, +1.0),
            ( 66.0,  8.2,  +42.0, 36.0, +1.0),
            ( 88.0,  8.2,  +28.0, 36.0, +1.0),  # Fills lower-center pocket (`x=84..108, y=10..24`)!
            (142.0,  8.2, +138.0, 36.0, -1.0),
        ]:
            parts.append(fp.build_scroll_volute_bar(
                (xo + xr_tie, y_r), theta0_deg=th_r, arc_len=al_r, total_turn_deg=280.0, curv_pow=1.38, sign=sgn_r,
                root_hw=1.45, tip_hw=0.36, z_root=3.40, z_tip=2.05, profile_kind="repousse_dome", n=48
            ))

        # C. 24 FORWARD-FLOWING (`25°-34°`) LANCEOLATE ELVEN BOTANICAL LEAVES IN ASYMMETRIC SPRAYS!
        #    ZERO `90°` perpendicular airplane wings! Every leaf sweeps gracefully along the direction of vine growth!
        leaf_jobs = [
            (b1_y,  10.0, +1.0, +28.0, 14.0, 3.0, +1.7),
            (b1_y,  22.0, +1.0, +24.0, 14.5, 3.0, +1.6),  # Top-left upper-crest leaf filling `top-left` pocket!
            (b1_y,  28.0, +1.0, -28.0, 14.5, 3.1, -1.8),
            (b1_y,  42.0, +1.0, -30.0, 14.5, 3.1, -1.7),  # Left-center lake upper leaf
            (b1_y,  58.0, +1.0, +30.0, 14.0, 3.0, +1.7),
            (b1_y,  78.0, +1.0, -28.0, 14.5, 3.1, -1.7),
            (b1_y, 108.0, +1.0, +28.0, 14.0, 3.0, +1.7),
            (b1_y, 134.0, +1.0, -28.0, 13.5, 2.9, -1.6),
            (b1_y, 152.0, +1.0, +28.0, 14.0, 3.0, +1.6),
            (b2_y,  22.0, +1.0, -30.0, 13.5, 2.9, -1.6),
            (b2_y,  34.0, +1.0, +32.0, 14.5, 3.1, +1.8),  # Left-center lake lower companion leaf!
            (b2_y,  46.0, +1.0, +28.0, 14.0, 3.0, +1.6),
            (b2_y,  72.0, +1.0, +30.0, 13.5, 2.9, +1.6),
            (b2_y,  86.0, +1.0, -24.0, 13.5, 2.9, -1.5),  # Bottom-center pocket leaf!
            (b2_y,  96.0, +1.0, -28.0, 14.0, 3.0, -1.7),
            (b2_y, 122.0, +1.0, +28.0, 14.0, 3.0, +1.6),
            (b2_y, 148.0, +1.0, -30.0, 13.5, 2.9, -1.6),
            (b3_y,  16.0, +1.0, +26.0, 12.5, 2.7, +1.4),
            (b3_y,  36.0, +1.0, +32.0, 14.0, 3.0, +1.6),  # Left-center lake river leaf!
            (b3_y,  54.0, +1.0, -26.0, 12.5, 2.7, -1.4),
            (b3_y,  84.0, +1.0, +26.0, 13.0, 2.8, +1.5),
            (b3_y,  98.0, +1.0, +24.0, 12.5, 2.7, +1.4),  # Shifted cleanly clear of upper-right spiral tip!
            (b3_y, 130.0, +1.0, +26.0, 12.5, 2.7, +1.4),
            (b3_y, 156.0, +1.0, -26.0, 12.5, 2.7, -1.4),
        ]
        for fn_l, xl, dx_l, sdeg, llen, lhw, lbend in leaf_jobs:
            add_vine_leaf(fn_l, xo + xl, dx_l, sdeg, llen, lhw, lbend)

        # D. 12 UNMISTAKABLE RAZOR-SWEPT ROSE-BRIAR THORNS (`5.4 mm`, `24°` sweep, `0.16 mm` razor point!)
        thorn_jobs = [
            (b1_y,  22.0, +1.0, +42.0, 5.6),
            (b1_y,  52.0, +1.0, -40.0, 5.4),
            (b1_y,  84.0, +1.0, +42.0, 5.6),
            (b1_y, 116.0, +1.0, -42.0, 5.4),
            (b1_y, 142.0, +1.0, +40.0, 5.4),
            (b2_y,  16.0, +1.0, -42.0, 5.4),
            (b2_y,  40.0, +1.0, +40.0, 5.4),
            (b2_y,  66.0, +1.0, -42.0, 5.6),
            (b2_y, 102.0, +1.0, +42.0, 5.4),
            (b2_y, 128.0, +1.0, -40.0, 5.4),
            (b3_y,  30.0, +1.0, -42.0, 4.8),
            (b3_y, 112.0, +1.0, +42.0, 4.8),
        ]
        for fn_th, xl, dx_th, sdeg, tlen in thorn_jobs:
            add_vine_thorn(fn_th, xo + xl, dx_th, sdeg, tlen)

    return cp.batch_add(parts)


# ==============================================================================
# FILIGREE 02 (V5): DRAGON-FLAME BAROQUE SCROLLS & KNIGHTLY FLEUR-DE-LIS
# (Clean Fluted Gothic Pedestal Stem + Uncluttered Royal Spandrels + Tangent Flame Spurs!)
# ==============================================================================
def build_fil02_dragon_flame_fleur(with_side_stiles: bool = True) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=7.5, z_top=4.95, style="beaded", with_side_stiles=with_side_stiles, stile_w=3.0)
    ]
    n_bays = 3
    p_bay = W / n_bays  # 53.333 mm

    def ogee_y(x_val: float, sgn: float) -> float:
        s_val = math.sin((x_val / p_bay) * math.pi)
        return 50.0 + sgn * 44.2 * (1.0 if s_val >= 0 else -1.0) * (abs(s_val) ** 0.80)

    xs = np.linspace(-18.0, W + 18.0, 420)
    th = (xs / p_bay) * math.pi
    for sgn in (+1.0, -1.0):
        s_val = np.sin(th)
        ys = 50.0 + sgn * 44.2 * np.sign(s_val) * (np.abs(s_val) ** 0.80)
        zs = 4.65 + sgn * 0.52 * np.cos(th)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs, ys]), half_w=2.45, height_z=zs,
            profile_kind="forged_gothic", z_bot=-0.38, cap_round_ends=False, name="flame_ogee"
        ))

    for k in range(-1, n_bays + 1):
        xc = (k + 0.5) * p_bay
        x_cr = k * p_bay

        for y_cl in (8.6, H - 8.6):
            parts.append(fp.build_3rib_curved_collar(xc=xc, yc=y_cl, half_len=5.8, z_top=5.25, vertical=False))
        # LOW-PROFILE Concave Cushion Clasp (`Z_max = 5.6 mm` — ZERO volcano chimney!)
        parts.append(fp.build_concave_cushion_clasp(x_cr, 50.0, half_span=5.8, waist_in=1.15, z_top=5.35, rivet_r=1.35))

        # Hero Fleur-de-Lis!
        parts.append(fp.build_openwork_fleur_de_lis_v2(
            xc=xc, yc=50.0, span_h=72.0, span_w=50.0, z_t1=5.00, z_t2=3.75
        ))
        # Top fleur crown tie
        parts.append(fp.sweep_openwork_bar(
            np.array([[xc, 82.0], [xc, 93.0]]), half_w=np.array([1.75, 1.35]), height_z=3.95,
            profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="fdl_top_seat"
        ))
        # V5 CLEAN TAPERED FLUTED GOTHIC PEDESTAL LOWER STEM (ZERO bullseye `( | )` donut!)
        # Flaring gracefully from a `4.8 mm` wide triangular Gothic foot on bottom collar -> `2.4 mm` waist -> calyx!
        ys_st = np.linspace(7.0, 32.0, 32)
        ts_st = np.linspace(0.0, 1.0, 32)
        hw_st = 2.40 * ((1.0 - ts_st) ** 1.45) + 1.15 + 0.70 * (ts_st ** 2.2)
        hz_st = 4.35 - 0.35 * np.sin(ts_st * math.pi)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_st, xc), ys_st]), half_w=hw_st, height_z=hz_st,
            profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="fdl_pedestal_stem"
        ))

        # V5 UNCLUTTERED ROYAL SPANDRELS (ZERO pretzel circle/leaf collisions!):
        # ONLY 2 clean bold tapered open C-scrolls (`255°`) flanking 1 centered forged Gothic flame-spear (`10 mm`)!
        for y_sp, sy in [(H - 8.5, +1.0), (8.5, -1.0)]:
            parts.append(fp.build_3rib_curved_collar(xc=x_cr, yc=y_sp, half_len=4.4, z_top=4.75, vertical=True))
            # 1. Centered vertical Gothic flame-blade spear rising solidly from the spandrel collar!
            parts.append(fp.build_sharp_batwing_cusp(
                (x_cr, 50.0 + sy * 41.5), (x_cr, 50.0 + sy * 29.8),
                root_hw=2.05, tip_hw=0.44, height_z=4.05, tip_z=1.55, curve_bend=0.0, n_pts=24
            ))
            for sx in (-1.0, +1.0):
                # 2. Clean bold open calligraphic C-scroll (`255°`, ZERO closed donut, ZERO intersecting leaves!)
                th0_sp = (180.0 if sx < 0 else 0.0) + sx * sy * (-10.0)
                parts.append(fp.build_scroll_volute_bar(
                    (x_cr + sx * 1.6, 50.0 + sy * 40.8), theta0_deg=th0_sp,
                    arc_len=36.0, total_turn_deg=255.0, curv_pow=1.35, sign=-sx * sy,
                    root_hw=1.80, tip_hw=0.48, z_root=3.70, z_tip=2.55, profile_kind="forged_gothic", n=54
                ))
                # 3. Clean outer tangent flame-acanthus spur anchored ON the lower ogee curve (strictly clear of spandrel C-scroll!)
                x_anc = x_cr + sx * 6.5
                sgn_arm = sy * (1.0 if (k % 2 == 0) else -1.0) * sx
                y_anc = ogee_y(x_anc, sgn_arm)
                p_tip_flame = (x_cr + sx * 3.8, 50.0 + sy * 26.8)
                parts.append(fp.build_sharp_batwing_cusp(
                    (x_anc, y_anc), p_tip_flame, root_hw=1.45, tip_hw=0.18,
                    height_z=3.15, tip_z=0.80, curve_bend=-sx * sy * 1.6, n_pts=22
                ))

    return cp.batch_add(parts)


# ==============================================================================
# FILIGREE 03 (V3): BRAIDED ROPE DIAMOND LATTICE + LOW CUSHION CLASPS + S-SCROLLS
# ==============================================================================
def build_fil03_braided_rope_3tier(with_side_stiles: bool = True) -> mf.Manifold:
    pitch = W / 3.0  # 53.333 mm!
    y_bot, y_top = 9.0, 91.0  # 82.0 mm aperture -> 3 full uncut royal diamonds centered at X = 26.67, 80.0, 133.33!

    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=9.0, z_top=4.95, style="beaded", with_side_stiles=with_side_stiles, stile_w=3.2)
    ]
    for k in range(-2, 5):
        x0 = (k - 0.5) * pitch
        parts.append(fp.build_flatbacked_3strand_rope_bar(
            (x0 - 3.0, y_bot - 4.6), (x0 + pitch + 3.0, y_top + 4.6), rope_r=2.55, pitch=11.5, z_top=5.05
        ))
        parts.append(fp.build_flatbacked_3strand_rope_bar(
            (x0 - 3.0, y_top + 4.6), (x0 + pitch + 3.0, y_bot - 4.6), rope_r=2.55, pitch=11.5, z_top=5.05
        ))
    for k in range(-1, 5):
        # Crossings now at `x = k * pitch` (Y = 50) and `x = (k + 0.5) * pitch` (Y = 9, 91)!
        parts.append(fp.build_concave_cushion_clasp(k * pitch, 50.0, half_span=6.8, waist_in=1.40, z_top=5.45, rivet_r=1.60))
        parts.append(fp.build_concave_cushion_clasp((k + 0.5) * pitch, y_bot, half_span=5.8, waist_in=1.15, z_top=5.35, rivet_r=1.35))
        parts.append(fp.build_concave_cushion_clasp((k + 0.5) * pitch, y_top, half_span=5.8, waist_in=1.15, z_top=5.35, rivet_r=1.35))

    # 3 FULL GRAND ROYAL DIAMONDS centered at X = 26.67, 80.0, 133.33 (53 x 82 mm open glowing windows!)
    for k in range(-1, 4):
        cx = (k + 0.5) * pitch
        cy = 50.0
        # Central Tier 2 delicate pierced quatrefoil jewel hub (`R = 4.6 mm`)!
        parts.append(fp.build_pierced_quatrefoil_medallion(cx, cy, outer_r=4.6, z_outer=3.55, z_foils=2.75))

        # Vertical & Horizontal tapered knightly fleur-lance struts tying hub cleanly to all 4 cushion clasps!
        for sy in (+1.0, -1.0):
            parts.append(fp.build_tapered_fleur_finial(
                (cx, cy + sy * 4.4), (cx, cy + sy * 36.0), max_hw=2.15, height_z=3.20
            ))
            # Dramatic upper & lower paired Baroque double-volute S-scrolls curling cleanly into diamond corners!
            for sx in (-1.0, +1.0):
                # Outer grand S-scroll sweeping from hub out to kiss diagonal rope & curling into upper/lower crown!
                s1 = cp.sample_cubic_bezier(
                    (cx + sx * 4.2, cy + sy * 2.0), (cx + sx * 16.5, cy + sy * 8.0),
                    (cx + sx * 15.0, cy + sy * 23.0), (cx + sx * 7.2, cy + sy * 26.0), n=26
                )
                s2 = cp.sample_cubic_bezier(
                    (cx + sx * 7.2, cy + sy * 26.0), (cx + sx * 2.5, cy + sy * 27.5),
                    (cx + sx * 3.0, cy + sy * 18.5), (cx + sx * 7.0, cy + sy * 19.5), n=16
                )
                sf = np.vstack([s1[:-1], s2])
                hw_s = _calligraphic_taper(len(sf), root_w=1.35, belly_w=1.70, tip_w=0.78, belly_pos=0.36)
                parts.append(fp.sweep_openwork_bar(
                    sf, half_w=hw_s, height_z=3.25, profile_kind="repousse_dome",
                    z_bot=-0.32, cap_round_ends=True, name="dia_sscroll"
                ))
                # Inner secondary volute scroll framing the horizontal axis cleanly!
                in_c = cp.sample_cubic_bezier(
                    (cx + sx * 13.5, cy + sy * 12.0), (cx + sx * 21.5, cy + sy * 8.0),
                    (cx + sx * 20.0, cy + sy * 1.5), (cx + sx * 13.0, cy + sy * 3.2), n=20
                )
                parts.append(fp.sweep_openwork_bar(
                    in_c, half_w=_calligraphic_taper(len(in_c), 1.25, 1.45, 0.72), height_z=2.95,
                    profile_kind="repousse_dome", z_bot=-0.30, cap_round_ends=True, name="dia_inner_c"
                ))
        for sx in (+1.0, -1.0):
            parts.append(fp.build_tapered_fleur_finial(
                (cx + sx * 4.4, cy), (cx + sx * 21.5, cy), max_hw=1.95, height_z=3.15
            ))

    # POPULATE ALL TOP & BOTTOM HALF-DIAMONDS (`X = 0, 53.33, 106.67, 160`) with matching Baroque half-scrolls!
    for k in range(0, 4):
        cx = k * pitch
        for y_rail, sgn in [(y_bot, +1.0), (y_top, -1.0)]:
            parts.append(fp.build_tapered_fleur_finial(
                (cx, y_rail), (cx, y_rail + sgn * 35.0), max_hw=2.10, height_z=3.15
            ))
            for sx in (-1.0, +1.0):
                hc1 = cp.sample_cubic_bezier(
                    (cx, y_rail + sgn * 2.5), (cx + sx * 7.5, y_rail + sgn * 18.0),
                    (cx + sx * 19.5, y_rail + sgn * 17.5), (cx + sx * 14.5, y_rail + sgn * 7.5), n=24
                )
                hc2 = cp.sample_cubic_bezier(
                    (cx + sx * 14.5, y_rail + sgn * 7.5), (cx + sx * 10.5, y_rail + sgn * 3.5),
                    (cx + sx * 8.0, y_rail + sgn * 9.5), (cx + sx * 11.2, y_rail + sgn * 10.8), n=14
                )
                hf = np.vstack([hc1[:-1], hc2])
                parts.append(fp.sweep_openwork_bar(
                    hf, half_w=_calligraphic_taper(len(hf), 1.35, 1.65, 0.78), height_z=3.15,
                    profile_kind="repousse_dome", z_bot=-0.32, cap_round_ends=True, name="half_dia_scroll"
                ))

    return cp.batch_add(parts)


# ==============================================================================
# FILIGREE 04 (V5): CLEAN 2-STREAM CELTIC INTERLACE + S-CURVED OCTAGON STRAPS
# (ZERO `###` 3-Bundle U-Bend Collisions + Graceful R>=14mm Curved Octagon Weave!)
# ==============================================================================
def build_fil04_celtic_knotwork_octagonal(with_side_stiles: bool = True) -> mf.Manifold:
    rail_solid = fp.build_openwork_frame_rails(tile_h=H, rail_h=9.5, z_top=4.95, style="pearled", with_side_stiles=with_side_stiles, stile_w=3.2)
    n_bays = 3
    p_bay = W / n_bays  # 53.333 mm

    knot_parts: list[mf.Manifold] = []
    xs = np.linspace(-18.0, W + 18.0, 440)
    th = (xs / p_bay) * math.pi

    # 1. Primary Interlaced Triple-Ribbed Celtic Figure-8 Waves (`ΔZ = 2.10 mm` strict over/under!)
    for sgn in (+1.0, -1.0):
        ys = 50.0 + sgn * 37.5 * np.sin(th)
        zs = 4.20 + sgn * 1.05 * np.cos(th)
        knot_parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs, ys]), half_w=2.48, height_z=zs,
            profile_kind="triple_celtic", z_bot=-0.38, cap_round_ends=False, name="celtic_outer"
        ))

    # 2. Phase-Locked Counter-Weave Celtic Hug Waves (`ΔZ = 1.90 mm` strictly alternating OVER/UNDER outer waves!)
    for sy in (+1.0, -1.0):
        ys_hug = 50.0 + sy * (26.2 + 14.8 * np.cos(2.0 * th))
        zs_hug = 4.20 - sy * 1.05 * np.sin(2.0 * th)
        knot_parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs, ys_hug]), half_w=2.22, height_z=zs_hug,
            profile_kind="triple_celtic", z_bot=-0.36, cap_round_ends=False, name="celtic_hug"
        ))

    # 3. CLEAN 2-STREAM UPPER/LOWER ARCH INTERLACE (Deleted 3rd overlapping `diamond_tie` -> ZERO `###` U-bend shreds!)
    #    + GRACEFUL S-CURVED (`R >= 14 mm`) OCTAGON STRAPS WEAVING CLEANLY UNDER THE OCTAGON BEZEL!
    for k in range(-1, n_bays + 1):
        x_cr = k * p_bay
        xc = (k + 0.5) * p_bay

        for sy in (+1.0, -1.0):
            # Single clean bold counter-crossing Celtic figure-8 knot arch bridging left/right primary waves!
            for sx_arm in (-1.0, +1.0):
                s_arm = cp.sample_cubic_bezier(
                    (x_cr - sx_arm * 15.2, 50.0 + sy * 29.0),
                    (x_cr - sx_arm * 6.0,  50.0 + sy * 15.5),
                    (x_cr + sx_arm * 6.0,  50.0 + sy * 15.5),
                    (x_cr + sx_arm * 15.2, 50.0 + sy * 29.0), n=40
                )
                # Offset vertically slightly so the two arms cross cleanly in a crisp X right below the U-arch!
                s_arm[:, 1] += sy * sx_arm * 2.4 * np.sin(np.linspace(0.0, math.pi, len(s_arm)))
                ts_a = np.linspace(0.0, 1.0, len(s_arm))
                # Strict `ΔZ = 2.00 mm` over/under at centerline X crossing (`5.20` over vs `3.20` under)!
                zs_a = 4.20 + 0.05 * sx_arm + sx_arm * 1.00 * np.sin(ts_a * math.pi)
                knot_parts.append(fp.sweep_openwork_bar(
                    s_arm, half_w=1.95, height_z=zs_a, profile_kind="triple_celtic",
                    z_bot=-0.33 + 0.02 * sx_arm, cap_round_ends=True, name="celtic_bay_braid"
                ))

        # 4. GRACEFUL S-CURVED (`R >= 14 mm`) CELTIC OCTAGON STRAPS WEAVING CLEANLY UNDER THE OCTAGON BEZEL!
        #    (ZERO stiff dead-straight wagon-wheel spokes!)
        for sx_d in (-1.0, +1.0):
            for sy_d in (-1.0, +1.0):
                p_out = (xc + sx_d * 24.5, 50.0 + sy_d * 21.5)
                # Smooth flowing S-curve sweeping tangentially off the outer wave into the octagon corner!
                p_c1  = (xc + sx_d * 20.5, 50.0 + sy_d * 11.0)
                p_c2  = (xc + sx_d * 11.5, 50.0 + sy_d * 15.5)
                p_in  = (xc + sx_d * 6.5,  50.0 + sy_d * 6.5)
                diag_pts = cp.sample_cubic_bezier(p_out, p_c1, p_c2, p_in, n=32)
                ts_d = np.linspace(0.0, 1.0, len(diag_pts))
                # Weaves OVER outer wave (`4.95`) then dips cleanly UNDER (`3.15`) the `4.85 mm` beveled octagon rim!
                zs_d = 4.95 - 1.80 * (0.5 - 0.5 * np.cos(ts_d * math.pi))
                knot_parts.append(fp.sweep_openwork_bar(
                    diag_pts, half_w=1.92, height_z=zs_d, profile_kind="triple_celtic",
                    z_bot=-0.35 + 0.015 * sx_d + 0.01 * sy_d, cap_round_ends=True, name="oct_scurve_strap"
                ))

    knot_merged = cp.batch_add(knot_parts)
    oct_frames: list[mf.Manifold] = []
    oct_clears: list[mf.Manifold] = []
    for k in range(-1, n_bays + 1):
        xc = (k + 0.5) * p_bay
        # Crisp beveled architectural octagon bezel (`wall_w = 2.6 mm`, `z_top = 4.85 mm`) sitting cleanly OVER S-straps!
        fr, clr = fp.build_open_octagonal_portal(xc=xc, yc=50.0, outer_flat_od=24.6, wall_w=2.6, z_top=4.85)
        oct_frames.append(fr)
        oct_clears.append(clr)

    knot_cleared = knot_merged - cp.batch_add(oct_clears)
    return cp.batch_add([rail_solid, knot_cleared] + oct_frames)


# ==============================================================================
# FILIGREE 05 (V5): DRACONIC GOTHIC CLAW-RIBS & RAZOR DRAGON TALONS
# (192-Seg Silky Miter Arches + Pyramidal Razor Talons + Seamless Tapered Arch Join!)
# ==============================================================================
def build_fil05_draconic_claw_spine(with_side_stiles: bool = True) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=8.5, z_top=4.95, style="armor_chamfer", with_side_stiles=with_side_stiles, stile_w=3.6)
    ]
    n_bays = 4
    p_bay = W / n_bays  # 40.0 mm

    parts.append(fp.sweep_openwork_bar(
        np.array([[-8.0, 50.0], [W / 2.0, 50.0], [W + 8.0, 50.0]]),
        half_w=2.20, height_z=4.70, profile_kind="molded_tracery",
        z_bot=-0.38, cap_round_ends=False, name="dragon_spine"
    ))

    # SILKY 256-SEGMENT MITER-APEX GOTHIC DRAGON-WING ARCHES (ZERO polygon flat chords even in 5x macro!)
    for k in range(-2, n_bays + 2):
        x_base = k * p_bay
        x_right = x_base + 2.0 * p_bay
        x_pk = x_base + p_bay
        for sy in (+1.0, -1.0):
            parts.append(fp.build_pointed_openwork_arch(
                x_left=x_base, x_right=x_right, y_spring=50.0, y_apex=50.0 + sy * 43.0,
                p1_xy=(x_base + 5.2, 50.0 + sy * 25.5),
                p2_xy=(x_pk - 14.5, 50.0 + sy * 40.2),
                half_w=2.15, height_z=4.90, profile_kind="molded_tracery",
                z_bot=-0.38, n_half=128, name="wing_arch"
            ))

    for k in range(-1, n_bays + 1):
        xc = (k + 0.5) * p_bay
        x_nd = k * p_bay

        # Razor-sharp 4-pt pyramidal draconic star bosses (`Z = 5.65 mm`)!
        parts.append(fp.build_faceted_4pt_star_boss(xc=xc, yc=50.0, r_card=9.8, r_in=3.6, z_peak=5.65, z_edge=3.35))
        parts.append(fp.build_faceted_4pt_star_boss(xc=x_nd, yc=50.0, r_card=6.4, r_in=2.7, z_peak=5.25, z_edge=3.20))

        for sy in (+1.0, -1.0):
            # SEAMLESS TAPERED DIAMOND-SECTION DRAGON-DAGGER VERTICAL SPEAR BLADE!
            td = np.linspace(0.0, 1.0, 48)
            yd = (50.0 + sy * 2.5) + sy * 40.5 * td
            hwd = 2.45 * ((1.0 - td) ** 1.15) + 0.55
            hzd = 5.20 - 1.75 * (td ** 0.90)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([np.full_like(yd, xc), yd]), half_w=hwd, height_z=hzd,
                profile_kind="forged_gothic", z_bot=-0.36, cap_round_ends=False, name="dagger_blade"
            ))

            for sx in (-1.0, +1.0):
                # 1. 4 FIERCE OUTWARD-FLARING S-CURVED RAZOR DRAGON TALONS (pyramidal `0.16 mm` needle tip!)
                parts.append(fp.build_sharp_batwing_cusp(
                    (xc + sx * 3.0, 50.0 + sy * 2.6),
                    (xc + sx * 12.6, 50.0 + sy * 18.2),
                    root_hw=1.85, tip_hw=0.16, height_z=4.55, tip_z=0.75,
                    curve_bend=-sx * sy * 3.4, n_pts=32
                ))

                # 2. High-res (`n = 80`) swept dragon-wing bracing rib tapering smoothly INTO the top rail!
                claw = cp.sample_cubic_bezier(
                    (xc + sx * 1.8, 50.0 + sy * 14.5),
                    (xc + sx * 9.8, 50.0 + sy * 19.0),
                    (xc + sx * 16.5, 50.0 + sy * 31.5),
                    (xc + sx * 12.8, 50.0 + sy * 43.2), n=80
                )
                hw_cl = _calligraphic_taper(len(claw), root_w=1.80, belly_w=2.00, tip_w=0.95, belly_pos=0.35)
                parts.append(fp.sweep_openwork_bar(
                    claw, half_w=hw_cl, height_z=3.65, profile_kind="forged_gothic",
                    z_bot=-0.34, cap_round_ends=False, name="claw_wing"
                ))

                # 3. Scalloped concave batwing membrane rib + RAZOR PYRAMIDAL BATWING CUSPS (ZERO blunt rectangular pegs!)
                web1 = cp.sample_cubic_bezier(
                    (xc + sx * 1.4, 50.0 + sy * 24.0), (xc + sx * 6.5, 50.0 + sy * 28.5),
                    (xc + sx * 10.0, 50.0 + sy * 25.5), (xc + sx * 13.5, 50.0 + sy * 31.5), n=40
                )
                parts.append(fp.sweep_openwork_bar(
                    web1, half_w=1.10, height_z=2.95, profile_kind="forged_gothic",
                    z_bot=-0.30, cap_round_ends=False, name="batwing_web"
                ))
                # Razor triangular inward batwing cusp (fat root buried solidly INSIDE `claw_wing` at `xc ± 14.4`!)
                parts.append(fp.build_sharp_batwing_cusp(
                    (xc + sx * 14.4, 50.0 + sy * 34.0),
                    (xc + sx * 7.0,  50.0 + sy * 36.2),
                    root_hw=1.35, tip_hw=0.14, height_z=3.10, tip_z=0.65,
                    curve_bend=sx * sy * 1.4, n_pts=24
                ))
                # Upper center-dagger flaring razor dragon-barb (fat root buried INSIDE `dagger_blade` at `xc`!)
                parts.append(fp.build_sharp_batwing_cusp(
                    (xc + sx * 0.4, 50.0 + sy * 34.8),
                    (xc + sx * 7.2, 50.0 + sy * 39.6),
                    root_hw=1.25, tip_hw=0.14, height_z=3.05, tip_z=0.65,
                    curve_bend=-sx * sy * 1.4, n_pts=24
                ))
                # V6 FIXED ARCH-SPRING DRAGON FANG: root buried 100% INSIDE `wing_arch` (`x_nd ± 8.0, y=50±23.2`),
                # razor `0.14 mm` needle point sweeping cleanly INWARD into the open yellow kite void (ZERO blunt peg!)
                parts.append(fp.build_sharp_batwing_cusp(
                    (x_nd + sx * 8.0, 50.0 + sy * 23.2),
                    (x_nd + sx * 1.4, 50.0 + sy * 26.8),
                    root_hw=1.35, tip_hw=0.14, height_z=3.15, tip_z=0.65,
                    curve_bend=sx * sy * 1.5, n_pts=24
                ))

    return cp.batch_add(parts)


# ==============================================================================
# FILIGREE 06 (V4): ZERO-ARTIFACT HIGH-GOTHIC 8-PETAL ROSE & MITER OGEE TRACERY
# (Miter-Clipped Pointed Arches + Zero-Hairpin Rose Petals -> 0.0 mm² Z=0 Skins!)
# ==============================================================================
def build_fil06_cathedral_rose_ogee(with_side_stiles: bool = True) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=9.0, z_top=5.15, style="cathedral_stepped", with_side_stiles=with_side_stiles, stile_w=3.2)
    ]
    bay_w = 40.0

    for k in range(-1, 6):
        xp = k * bay_w
        parts.append(fp.sweep_openwork_bar(
            np.array([[xp, 8.2], [xp, 79.0]]), half_w=1.95, height_z=4.95,
            profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=False, name="cath_pier"
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xp - 2.8, 54.0], [xp + 2.8, 54.0]]), half_w=1.05, height_z=5.15,
            profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=True, name="pier_cap"
        ))
        parts.append(fp.build_pierced_quatrefoil_medallion(
            xc=xp, yc=84.4, outer_r=5.2, z_outer=3.85, z_foils=2.85
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xp, 89.2], [xp, 91.5]]), half_w=1.25, height_z=3.85,
            profile_kind="forged_gothic", z_bot=-0.32, cap_round_ends=False, name="sp_top_tie"
        ))

    for bay_idx in range(-1, 5):
        x0 = bay_idx * bay_w
        x1 = x0 + bay_w
        xc = 0.5 * (x0 + x1)

        # V4 ZERO-FOLD MITER-CLIPPED HOOD ARCH (eliminates apex self-intersection completely!)
        parts.append(fp.build_pointed_openwork_arch(
            x_left=x0, x_right=x1, y_spring=53.5, y_apex=91.4,
            p1_xy=(x0 + 1.5, 75.0), p2_xy=(xc - 10.0, 86.0),
            half_w=1.80, height_z=4.90, profile_kind="molded_tracery",
            z_bot=-0.38, n_half=42, name="hood_arch"
        ))

        if bay_idx % 2 == 1:
            # V4 ZERO-HAIRPIN, WEDGE-FREE 8-PETAL TREFOIL CATHEDRAL ROSE WINDOW!
            y_rose = 58.0
            r_rose = 18.0
            parts.append(fp.build_cusped_8petal_rose_window(
                xc=xc, yc=y_rose, outer_r=r_rose, z_t1=4.95, z_t2=3.55, z_t3=2.75
            ))
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, 8.5], [xc, y_rose - r_rose + 1.2]]), half_w=1.20, height_z=3.60,
                profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="rose_mullion"
            ))
            for sub_x0, sub_x1 in [(x0, xc), (xc, x1)]:
                sxc = 0.5 * (sub_x0 + sub_x1)
                parts.append(fp.build_pointed_openwork_arch(
                    x_left=sub_x0, x_right=sub_x1, y_spring=26.0, y_apex=42.0,
                    p1_xy=(sub_x0 + 1.0, 35.5), p2_xy=(sxc - 4.0, 38.8),
                    half_w=1.05, height_z=3.40, profile_kind="forged_gothic",
                    z_bot=-0.32, n_half=28, name="rose_subarch"
                ))
                for sgn in (-1.0, +1.0):
                    cf = cp.sample_cubic_bezier(
                        (sxc + sgn * 8.4, 28.5), (sxc + sgn * 5.6, 30.2),
                        (sxc + sgn * 5.6, 35.2), (sxc + sgn * 6.8, 37.8), n=18
                    )
                    parts.append(fp.sweep_openwork_bar(
                        cf, half_w=0.72, height_z=2.60, profile_kind="forged_gothic",
                        z_bot=-0.30, cap_round_ends=True, name="rose_sub_cusp"
                    ))
        else:
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, 8.5], [xc, 68.5]]), half_w=1.18, height_z=3.60,
                profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="lancet_mullion"
            ))
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, 84.0], [xc, 91.2]]), half_w=1.18, height_z=3.60,
                profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="oculus_finial"
            ))
            for sub_x0, sub_x1 in [(x0, xc), (xc, x1)]:
                sxc = 0.5 * (sub_x0 + sub_x1)
                parts.append(fp.build_pointed_openwork_arch(
                    x_left=sub_x0, x_right=sub_x1, y_spring=51.0, y_apex=68.6,
                    p1_xy=(sub_x0 + 1.0, 61.5), p2_xy=(sxc - 3.8, 65.8),
                    half_w=1.08, height_z=3.55, profile_kind="forged_gothic",
                    z_bot=-0.32, n_half=30, name="sub_lancet"
                ))
                for sgn in (-1.0, +1.0):
                    cf = cp.sample_cubic_bezier(
                        (sxc + sgn * 8.4, 53.5), (sxc + sgn * 5.8, 55.2),
                        (sxc + sgn * 5.8, 61.2), (sxc + sgn * 6.8, 64.2), n=18
                    )
                    parts.append(fp.sweep_openwork_bar(
                        cf, half_w=0.74, height_z=2.65, profile_kind="forged_gothic",
                        z_bot=-0.30, cap_round_ends=True, name="lancet_cusp"
                    ))
                parts.append(fp.sweep_openwork_bar(
                    np.array([[sub_x0, 31.0], [sub_x1, 31.0]]), half_w=0.85, height_z=2.85,
                    profile_kind="forged_gothic", z_bot=-0.30, cap_round_ends=False, name="lancet_transom"
                ))
                parts.append(fp.build_pointed_openwork_arch(
                    x_left=sub_x0, x_right=sub_x1, y_spring=21.0, y_apex=31.0,
                    p1_xy=(sub_x0 + 1.2, 27.5), p2_xy=(sxc - 3.5, 29.8),
                    half_w=0.78, height_z=2.65, profile_kind="forged_gothic",
                    z_bot=-0.30, n_half=22, name="transom_arch"
                ))

            parts.append(fp.build_pierced_quatrefoil_medallion(
                xc=xc, yc=76.4, outer_r=8.4, z_outer=3.75, z_foils=2.80
            ))

    return cp.batch_add(parts)


# ==============================================================================
# FILIGREE 07 (V4): CELESTIAL ASTROLABE — FLUSH RING-DOCKED STARS & CONTAINED ORBITS!
# ==============================================================================
def build_fil07_celestial_astrolabe_armillary(with_side_stiles: bool = True) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        fp.build_openwork_frame_rails(tile_h=H, rail_h=9.0, z_top=4.85, style="astrolabe_vernier", with_side_stiles=with_side_stiles, stile_w=3.5)
    ]
    p_bay = 80.0
    yc = 50.0
    th_a = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)

    for k in range(-1, 3):
        x_star = (k + 0.5) * p_bay  # 40, 120
        x_moon = k * p_bay          # 0, 80, 160

        # ---- (A) ARMILLARY COMPASS ROSE STAR (`X = 40, 120`) ----
        r_arm = 25.0
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([x_star + r_arm * np.cos(th_a), yc + r_arm * np.sin(th_a)]),
            half_w=1.85, height_z=4.95, profile_kind="molded_tracery",
            z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="arm_ring"
        ))
        for qk in range(4):
            a = qk * (0.5 * math.pi)
            parts.append(mf.Manifold.sphere(1.35, 16).scale([1.0, 1.0, 0.72]).translate(
                [x_star + r_arm * math.cos(a), yc + r_arm * math.sin(a), 4.80]
            ))
        # EXACT CENTERLINE-DOCKED 8-Point Compass Star (`r_card=24.8` inside `25.0±1.85`; `r_diag=12.9` inside `13.0±1.20`!)
        # ZERO overshoot outside rings AND ZERO floating gap!
        parts.append(cp.build_faceted_8pt_starburst(
            x_center=x_star, y_center=yc, z_floor=0.0,
            r_card=24.8, r_diag=12.9, r_in=4.8, peak_h=5.35, edge_h=2.65
        ))
        # Inner tie ring (`R = 13.0`) cleanly cradling all 4 diagonal star tips!
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([x_star + 13.0 * np.cos(th_a), yc + 13.0 * np.sin(th_a)]),
            half_w=1.20, height_z=3.65, profile_kind="molded_tracery",
            z_bot=-0.34, cap_round_ends=False, closed_loop=True, name="arm_inner"
        ))
        # V4 CONTAINED ARMILLARY ORBITAL MERIDIAN RINGS (`rx = 24.8 <= 25.0` -> 100% INSIDE outer equatorial bezel!)
        # Zero protruding orbital tips at 2:00 / 5:30 / 8:00!
        for deg_tilt, ry_orb, z_orb, hw_orb in [(+28.0, 10.6, 3.85, 1.15), (-28.0, 16.4, 3.10, 0.92)]:
            rot = math.radians(deg_tilt)
            ex = 24.8 * np.cos(th_a)
            ey = ry_orb * np.sin(th_a)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([x_star + ex * math.cos(rot) - ey * math.sin(rot),
                                 yc + ex * math.sin(rot) + ey * math.cos(rot)]),
                half_w=hw_orb, height_z=z_orb, profile_kind="molded_tracery",
                z_bot=-0.34, cap_round_ends=False, closed_loop=True, name="arm_orbit"
            ))

        for sy in (+1.0, -1.0):
            parts.append(fp.sweep_openwork_bar(
                np.array([[x_star, yc + sy * 24.5], [x_star, yc + sy * 42.5]]),
                half_w=1.60, height_z=4.20, profile_kind="molded_tracery",
                z_bot=-0.34, cap_round_ends=False, name="arm_post"
            ))
            parts.append(fp.build_3rib_curved_collar(xc=x_star, yc=yc + sy * 34.5, half_len=4.2, z_top=4.65, vertical=False))
            for sx in (-1.0, +1.0):
                # True curled Renaissance astrolabe volute scroll (tapered `1.75 -> 0.55 mm` curled eye!)
                th0_v = (180.0 if sx < 0 else 0.0) + sx * sy * 16.0
                parts.append(fp.build_scroll_volute_bar(
                    (x_star + sx * 1.8, yc + sy * 35.0), theta0_deg=th0_v,
                    arc_len=48.0, total_turn_deg=355.0, curv_pow=1.36, sign=-sx * sy,
                    root_hw=1.70, tip_hw=0.55, z_root=3.55, z_tip=2.65, profile_kind="repousse_dome", n=56
                ))
                # Replaced out-of-place botanical leaves with crisp brass Renaissance 4-pt celestial star pips!
                parts.append(cp.build_faceted_diamond_pip(
                    x_center=x_star + sx * 15.2, y_center=yc + sy * 39.2, z_floor=0.0,
                    rx=3.2, ry=1.9, h=3.65
                ))

        # ---- (B) 100% FREE-FLOATING RAZOR-HORNED CRESCENT MOON & POLARIS STAR BAY (`X = 0, 80, 160`) ----
        r_mhoop = 17.5
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([x_moon + r_mhoop * np.cos(th_a), yc + r_mhoop * np.sin(th_a)]),
            half_w=1.55, height_z=4.35, profile_kind="molded_tracery",
            z_bot=-0.36, cap_round_ends=False, closed_loop=True, name="moon_hoop"
        ))
        # V5 RAZOR-HORNED SYMMETRIC OPEN C-CRESCENT (`ZERO` tip pins! Both razor `0.22 mm` horns float 100% FREE
        # with >= 3.2 mm symmetric amber halo; anchored strictly from thick rear belly at 180° & ±132°!)
        angs_m = np.linspace(math.pi - math.radians(120), math.pi + math.radians(120), 72)
        tm = np.linspace(-1.0, 1.0, len(angs_m))
        belly = np.cos(tm * 0.5 * math.pi)
        r_m = 10.0 + 0.95 * (1.0 - belly)
        mx = (x_moon + 1.5) + r_m * np.cos(angs_m)
        my = yc + r_m * np.sin(angs_m)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([mx, my]),
            half_w=0.22 + 2.35 * (belly ** 1.25),
            height_z=1.10 + 3.65 * (belly ** 0.72),
            profile_kind="repousse_dome", z_bot=-0.36, cap_round_ends=False, name="ast_moon"
        ))
        # Rock-solid radial rear-belly anchor bridge at 180° + subtle twin back-belly ties at ±138° (ZERO horn clutter!)
        parts.append(fp.sweep_openwork_bar(
            np.array([[x_moon - r_mhoop, yc], [x_moon - 8.2, yc]]), half_w=0.95, height_z=3.35,
            profile_kind="forged_gothic", z_bot=-0.32, cap_round_ends=False, name="moon_pin_l"
        ))
        for sy in (+1.0, -1.0):
            ang_bk = math.pi - sy * math.radians(42.0)  # Rear thick belly (`138°` & `222°`)!
            p_bk = np.array([x_moon + 1.5 + 10.2 * math.cos(ang_bk), yc + 10.2 * math.sin(ang_bk)])
            p_hp = np.array([x_moon + r_mhoop * math.cos(ang_bk), yc + r_mhoop * math.sin(ang_bk)])
            parts.append(fp.sweep_openwork_bar(
                np.vstack([p_bk, 0.5 * (p_bk + p_hp), p_hp]),
                half_w=0.75, height_z=3.05, profile_kind="forged_gothic",
                z_bot=-0.30, cap_round_ends=False, name="moon_back_tie"
            ))

        # Flush outer-edge Polaris vertical struts (`yc ± r_mhoop` EXACT -> ZERO `12 o'clock` inner-ring nib!)
        parts.append(fp.sweep_openwork_bar(
            np.array([[x_moon, 8.0], [x_moon, yc - r_mhoop]]), half_w=1.30, height_z=3.45,
            profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="pol_bot"
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[x_moon, yc + r_mhoop], [x_moon, 92.0]]), half_w=1.30, height_z=3.45,
            profile_kind="forged_gothic", z_bot=-0.34, cap_round_ends=False, name="pol_top"
        ))
        for y_pol in (21.5, 78.5):
            parts.append(cp.build_faceted_8pt_starburst(
                x_center=x_moon, y_center=y_pol, z_floor=0.0,
                r_card=7.6, r_diag=4.8, r_in=2.1, peak_h=4.75, edge_h=2.40
            ))
            sy = 1.0 if y_pol > 50 else -1.0
            for sx in (-1.0, +1.0):
                # Smoothly tapered scroll arms docking directly into Polaris star center (`x_moon + sx*2.5` -> outer astrolabe scroll!)
                sc_p = cp.sample_cubic_bezier(
                    (x_moon + sx * 2.5,  y_pol),
                    (x_moon + sx * 12.5, y_pol + sy * 4.5),
                    (x_moon + sx * 20.5, yc + sy * 34.5),
                    (x_moon + sx * 21.5, yc + sy * 27.5), n=28
                )
                hw_p = _calligraphic_taper(len(sc_p), root_w=0.65, belly_w=1.45, tip_w=0.72, belly_pos=0.52)
                parts.append(fp.sweep_openwork_bar(
                    sc_p, half_w=hw_p, height_z=3.20, profile_kind="repousse_dome",
                    z_bot=-0.30, cap_round_ends=True, name="pol_scroll"
                ))

    return cp.batch_add(parts)


def main() -> int:
    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    out_root = drive_root / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System" / "04_Blender_Working" / "Flat_Filigree_Studies"
    out_root.mkdir(parents=True, exist_ok=True)

    studies = [
        ("FlatFil_01_Armored_Elven_Briar_Vine_mm.stl",     build_fil01_armored_elven_briar_vine),
        ("FlatFil_02_Dragon_Flame_Fleur_de_Lis_mm.stl",    build_fil02_dragon_flame_fleur),
        ("FlatFil_03_Braided_Rope_3Tier_Lattice_mm.stl",   build_fil03_braided_rope_3tier),
        ("FlatFil_04_Celtic_Knotwork_Octagonal_mm.stl",    build_fil04_celtic_knotwork_octagonal),
        ("FlatFil_05_Draconic_Claw_Keeled_Spine_mm.stl",   build_fil05_draconic_claw_spine),
        ("FlatFil_06_Cathedral_Rose_Ogee_Tracery_mm.stl",  build_fil06_cathedral_rose_ogee),
        ("FlatFil_07_Celestial_Astrolabe_Armillary_mm.stl",build_fil07_celestial_astrolabe_armillary),
    ]
    all_pass = True
    for fn, fn_build in studies:
        ts = time.perf_counter()
        raw = fn_build()
        m, n_real = fp.clip_openwork_panel(raw, tile_w=W, tile_h=H)
        out_p = out_root / fn
        qa.write_binary_stl(m, out_p, header_text="@cosplaydad3d Flat Openwork Filigree Study V3")
        rep = qa.audit_part_stl(
            out_p,
            expected_islands=1,
            min_tris=2000,
            max_tris=495000,
            min_unique_normals=100,
            max_dim_xy=250.0,
            max_dim_z=250.0,
            min_bed_area_mm2=1000.0,
        )
        open_pct = fp.estimate_open_aperture_pct(out_p, W, H)
        ok = rep["passed"] and (n_real == 1)
        all_pass = all_pass and ok
        print(
            f"  [{'PASS' if ok else 'FAIL'}] {fn:50s} | {rep['triangles']:7,d} tris | "
            f"{rep['dims_mm'][0]:5.1f}x{rep['dims_mm'][1]:5.1f}x{rep['dims_mm'][2]:4.1f}mm | "
            f"glow={open_pct:4.1f}% | {rep['est_pla_grams']:4.1f}g | open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={rep['islands']}(raw={n_real}) | {time.perf_counter()-ts:.1f}s"
        )
    print(f"Done in {time.perf_counter() - t0:.1f}s -> {out_root}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
