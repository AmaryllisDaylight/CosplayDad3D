#!/usr/bin/env python3
"""
V8 WORLD-GENRES GRIP-SAFE LAB — ROUND 1 (6 COMPLETELY NON-GOTHIC, PALM-SAFE COSPLAY WORLDS!)
============================================================================================
Breaks completely out of the Gothic Cathedral echo chamber AND enforces our brand-new hard
**GRIP-SAFE Ergonomics & Con-Safety Gate** (`EMBERCORE_STAFF_TAXONOMY.md` Section 5):
  - MAX OD <= 66.5 mm for all static grip shafts (<= 69.5 mm for V8_02's flush camera-lens dial!)
  - ZERO upward spikes, ZERO obelisk needles, ZERO downward V-blade cheese-graters, ZERO snag hooks!
  - Leaves V4, V5, V6, AND V7 100% UNTOUCHED -> writes to `05_Final_STL_Under500k/V8_WorldGenres_GripSafe_Lab/`.

  V8_01 (`FAM-F`) — Japanese Mythic Shrine (`Ø63.5 mm`, GRIP-SAFE):
      Lacquered bamboo-node ribs + Asanoha 6-pt hemp-leaf lattice + overlapping Seigaiha sacred ocean
      waves + smooth woven Shimenawa rope collars!
  V8_02 (`FAM-G`) — Arcane Hextech / Art Deco Piltover Spin-Dial (`Ø68.8 mm` flush dial / `Ø63 mm` barrel, PIP `isl=2`):
      Stepped Gatsby sunbursts + elongated hex energy cells + twin smooth brass conduit flutes +
      PALM-SAFE FLUSH `240`-SEG COIN-KNURLED `360-DEG` SPINNING HEXTECH DIAL (ZERO protruding fins!)
  V8_03 (`FAM-H`) — Art Nouveau / Alphonse Mucha Tiffany Iris (`Ø63.2 mm`, GRIP-SAFE):
      Silky S-whiplash botanical stems (`repousse_dome` smooth rounded profiles!) + stylized Art Nouveau
      calla-lily / iris petals + flush-set oval pearl cabochons + scalloped floral collars!
  V8_04 (`FAM-I`) — Moroccan Mashrabiya / Alhambra Sacred Geometry (`Ø62.6 mm`, GRIP-SAFE):
      Exact mathematical 8-fold Islamic Girih / Khatam interlocking geometric star-tile screen (`4x5` periodic
      cells weaving over/under!) + carved lotus & chevron collars -> museum shadow casting!
  V8_05 (`FAM-J`) — Deep-Sea Atlantis / Bioluminescent Zora (`Ø65.8 mm`, GRIP-SAFE, OpenVDB Smooth!):
      Smooth flowing sea-kelp ribbons + logarithmic Nautilus spiral medallions + rounded sea-fan coral pores
      melted via Blender 5.2 OpenVDB (`0.40 mm` silky sea-tumbled polish, ZERO sharp edges!)
  V8_06 (`FAM-K`) — Mesoamerican / Aztec Sun-Temple (`Ø63.6 mm`, GRIP-SAFE):
      Iconic interlocking Aztec stepped-fret spiral meanders (`Xicalcoliuhqui`) + stepped pyramid terraces +
      carved equatorial Mayan Sun-Stone medallions + temple-lintel collars!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np
from scipy.spatial import Voronoi
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v43_ab_living_bronze as v43
import build_mw42_v5_round2_breakthroughs as v5r2
import build_mw42_v6_round2_legendary as v6r2
import build_mw42_v7_nextfrontier_lab as v7r1
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H = v4.SHAFT_H_V4


# ==============================================================================
# BESPOKE NON-GOTHIC PALM-SAFE `23 MM` COLLARS (`<= Ø64.5 mm`, ROUNDED EDGES!)
# ==============================================================================
def build_smooth_genre_collars(style: str = "shrine_lacquer", segs: int = 160) -> mf.Manifold:
    """Silky palm-safe `23 mm` turned collar profiles tailored to each non-Gothic World Genre (`<= Ø63.5 mm`!)."""
    r_in = 22.80
    r0 = 26.80
    sc = 0.78

    if style == "art_deco":
        # Crisp Gatsby / Piltover stepped architectural brass tiers (chamfered, palm-smooth!)
        yz = [
            (0.0, 2.30), (1.0, 3.20), (2.4, 4.10), (4.6, 4.10),
            (5.4, 3.30), (8.0, 3.30), (8.8, 3.85), (14.2, 3.85),
            (15.0, 3.30), (17.2, 3.30), (18.2, 4.25), (21.0, 4.25),
            (22.2, 3.55), (23.0, 2.55),
        ]
    elif style == "aztec_step":
        # Bold Mesoamerican stepped temple-lintel collar
        yz = [
            (0.0, 2.35), (1.0, 3.30), (2.0, 4.35), (5.5, 4.35),
            (6.4, 3.20), (16.4, 3.20), (17.3, 4.35), (20.8, 4.35),
            (22.0, 3.55), (23.0, 2.60),
        ]
    else:  # "shrine_lacquer" / "art_nouveau" / "alhambra" / "ocean"
        # Smooth organic rolled-bead drum collar (ultra-comfortable in bare palm!)
        yz = [
            (0.0, 2.30), (1.0, 3.20), (2.6, 4.15), (4.8, 4.05),
            (6.2, 3.05), (16.2, 3.05), (17.6, 4.15), (20.6, 4.25),
            (22.2, 3.45), (23.0, 2.55),
        ]

    bot_rz = [(r_in, 0.0)] + [(r0 + zv * sc, yv) for (yv, zv) in yz] + [(r_in, 23.0)]
    top_outer = [(r0 + zv * sc, SHAFT_H - yv) for (yv, zv) in reversed(yz)]
    top_rz = [(r_in, SHAFT_H - 25.8), (25.60, SHAFT_H - 25.8)] + top_outer + [(r_in, SHAFT_H)]
    return staff_kit.revolve_rz(bot_rz, segs=segs) + staff_kit.revolve_rz(top_rz, segs=segs)


def collar_relief_shimenawa_rope() -> mf.Manifold:
    """Smooth Japanese Shimenawa sacred twisted rope band nestled inside the lacquer collar!"""
    return fp.build_flatbacked_3strand_rope_bar((-10.0, 11.2), (TILE_W + 10.0, 11.2), rope_r=2.85, pitch=14.0, z_top=4.85, z_bot=2.40)


def collar_relief_art_deco_flutes() -> mf.Manifold:
    """Clean Gatsby / Piltover Art Deco vertical fluted brass ribs + flush hex rivets."""
    parts: list[mf.Manifold] = []
    n_fl = 32
    pitch = TILE_W / n_fl
    for k in range(-2, n_fl + 3):
        xc = k * pitch
        if k % 4 == 0:
            # Flush chamfered brass hex stud
            parts.append(mf.Manifold.cylinder(1.55, 2.4, 1.75, 6).translate([xc, 11.5, 3.15]))
        else:
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, 6.2], [xc, 16.8]]), half_w=0.95, height_z=4.25,
                profile_kind="repousse_dome", z_bot=2.40, cap_round_ends=True, name="deco_fl"
            ))
    return cp.batch_add(parts)


def collar_relief_art_nouveau_pearls() -> mf.Manifold:
    """Silky Art Nouveau scalloped lily-wave ribbon + smooth cabochon pearl beads."""
    parts: list[mf.Manifold] = []
    xs = np.linspace(-10.0, TILE_W + 10.0, 180)
    p8 = TILE_W / 8.0
    for ph in (0.0, math.pi):
        ys = 11.2 + 3.4 * np.sin((xs / p8) * 2.0 * math.pi + ph)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs, ys]), half_w=1.35, height_z=4.45,
            profile_kind="repousse_dome", z_bot=2.30, cap_round_ends=False, name="an_cwave"
        ))
    for k in range(-1, 10):
        xc = (k + 0.5) * p8
        parts.append(mf.Manifold.sphere(2.35, 16).scale([1.15, 0.90, 0.55]).translate([xc, 11.2, 4.05]))
    return cp.batch_add(parts)


def collar_relief_alhambra_chevrons() -> mf.Manifold:
    """Crisp Moroccan / Egyptian repeating geometric chevron & diamond lotus frieze!"""
    parts: list[mf.Manifold] = []
    n_c = 16
    p = TILE_W / n_c
    for k in range(-2, n_c + 3):
        x0, xm, x1 = k * p, (k + 0.5) * p, (k + 1) * p
        pts = np.array([[x0, 7.2], [xm, 15.2], [x1, 7.2]])
        parts.append(fp.sweep_openwork_bar(pts, half_w=1.25, height_z=4.40, profile_kind="molded_tracery", z_bot=2.30, cap_round_ends=True, name="alh_ch"))
        parts.append(mf.Manifold.sphere(1.65, 12).scale([1.0, 1.0, 0.58]).translate([xm, 9.6, 3.35]))
    return cp.batch_add(parts)


def collar_relief_aztec_frets() -> mf.Manifold:
    """Bold Mesoamerican carved temple block-fret & sun-disc collar frieze!"""
    parts: list[mf.Manifold] = []
    n_f = 10
    p = TILE_W / n_f
    for k in range(-1, n_f + 2):
        x0 = k * p
        # Classic stepped-square block tooth meander
        pts = np.array([
            [x0, 7.4], [x0 + 0.25 * p, 7.4], [x0 + 0.25 * p, 14.8],
            [x0 + 0.75 * p, 14.8], [x0 + 0.75 * p, 7.4], [x0 + p, 7.4]
        ])
        parts.append(fp.sweep_openwork_bar(pts, half_w=1.35, height_z=4.55, profile_kind="molded_tracery", z_bot=2.30, cap_round_ends=True, name="az_col"))
        parts.append(mf.Manifold.cylinder(1.55, 2.2, 1.7, 16).translate([x0 + 0.50 * p, 10.6, 3.05]))
    return cp.batch_add(parts)


# ==============================================================================
# V8_01 (`FAM-F`): JAPANESE MYTHIC SHRINE — SEIGAIHA WAVES & ASANOHA LATTICE!
# ==============================================================================
def build_v8_01_japanese_shrine_flat() -> mf.Manifold:
    """
    100% NON-GOTHIC, 100% GRIP-SAFE (`Ø63.5 mm`):
      - 4 Smooth Lacquered Bamboo-Node Vertical Ribs (`0, 90, 180, 270 deg`) w/ rounded bamboo joint rings
      - Lower & Upper Zones (`y = 3..68` & `138..203`): Classic Japanese **ASANOHA** (6-pointed hemp-leaf
        sacred star screen!) built with silky rounded `repousse_dome` profiles (`0` sharp edges!)
      - Hero Center Zone (`y = 68..138`): Staggered overlapping **SEIGAIHA** (concentric Japanese sacred
        ocean-wave arcs!) framed by smooth Torii horizontal cross-rails!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    p4 = TILE_W / 4.0  # 40.0 mm

    # 1. 4 Smooth Lacquered Bamboo-Node Vertical Ribs + Torii Zone Divider Rails (`y = 68 & 138`)!
    ys_v = np.linspace(0.5, 205.5, 120)
    for k in range(-1, 6):
        xc = k * p4
        # Smooth organic bamboo internode swell (slightly pinched mid-internode, gently ringed at nodes `y=34, 68, 103, 138, 172`)
        node_bump = sum(0.85 * np.exp(-((ys_v - yn) / 2.6) ** 2) for yn in (35.0, 68.0, 103.0, 138.0, 171.0))
        hw_b = 2.60 + 0.55 * node_bump
        hz_b = 4.95 + 0.95 * node_bump
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([np.full_like(ys_v, xc), ys_v]), half_w=hw_b, height_z=hz_b,
            profile_kind="repousse_dome", z_bot=-0.45, cap_round_ends=False, name="jp_bamboo"
        ))
    # Twin smooth rounded Torii cross-lintel rails separating Asanoha zones from Hero Seigaiha Wave center!
    for y_tr in (68.0, 138.0):
        parts.append(fp.sweep_openwork_bar(
            np.array([[-12.0, y_tr], [TILE_W + 12.0, y_tr]]), half_w=2.45, height_z=5.15,
            profile_kind="repousse_dome", z_bot=-0.44, cap_round_ends=False, name="jp_torii"
        ))

    # 2. LOWER & UPPER ASANOHA (TRADITIONAL JAPANESE HEMP-LEAF SACRED GEOMETRY — 4x2 cells per zone!)
    #    Each Asanoha diamond (`20 mm` wide × `32.5 mm` tall) has outer kite boundary + 3 internal converging star spokes!
    pw_a = TILE_W / 8.0  # 20.0 mm half-pitch -> 8 diamonds around 360 deg!
    for y_zone_bot in (3.0, 138.0):
        h_cell = 32.5
        for row in range(2):
            y0 = y_zone_bot + row * h_cell
            ym = y0 + 0.5 * h_cell
            y1 = y0 + h_cell
            x_shift = 0.5 * pw_a if (row % 2 == 1) else 0.0
            for k in range(-2, 11):
                xc = k * pw_a + x_shift
                xl, xr = xc - 0.5 * pw_a, xc + 0.5 * pw_a
                # Outer smooth Asanoha diamond border + 6 converging internal hemp-leaf star ribs!
                segs_a = [
                    ((xc, y0), (xr, ym)), ((xr, ym), (xc, y1)), ((xc, y1), (xl, ym)), ((xl, ym), (xc, y0)),
                    # Internal Asanoha star-spoke rays meeting at the glowing hemp-leaf center!
                    ((xc, y0), (xc, y1)),
                    ((xl, ym), (xc, ym)), ((xr, ym), (xc, ym)),
                    ((xc, ym), (0.5 * (xc + xr), 0.5 * (y0 + ym))),
                    ((xc, ym), (0.5 * (xc + xl), 0.5 * (y0 + ym))),
                    ((xc, ym), (0.5 * (xc + xr), 0.5 * (y1 + ym))),
                    ((xc, ym), (0.5 * (xc + xl), 0.5 * (y1 + ym))),
                ]
                for idx_s, (p_a, p_b) in enumerate(segs_a):
                    hw_s = 1.45 if idx_s < 4 else 1.05
                    hz_s = 4.15 if idx_s < 4 else 3.35
                    parts.append(fp.sweep_openwork_bar(
                        np.array([p_a, p_b]), half_w=hw_s, height_z=hz_s,
                        profile_kind="repousse_dome", z_bot=-0.42 if idx_s < 4 else -0.38, cap_round_ends=True, name="asanoha"
                    ))

    # 3. HERO CENTER ZONE (`y = 68..138`): STAGGERED OVERLAPPING SEIGAIHA (JAPANESE SACRED OCEAN WAVES!)
    #    4 rows of staggered overlapping concentric semicircular wave fans + recessed `3.1 mm` radial fan tie-ribs
    #    so every concentric wave ripple is 100% monolithic openwork (`isl=1`) and spans cleanly `y=68..138`!
    pw_w = TILE_W / 6.0  # 26.667 mm wave diameter -> 6 graceful ocean waves around 360 deg!
    r_outer = 0.56 * pw_w  # 14.93 mm (generous overlap between neighboring waves!)
    for row in range(4):
        yc_w = 68.5 + row * 17.5  # 68.5, 86.0, 103.5, 121.0 -> top wave crest hits 135.9 + tie reaches 138.0!
        x_off = 0.5 * pw_w if (row % 2 == 1) else 0.0
        for k in range(-1, 8):
            xc_w = k * pw_w + x_off
            # 3 Concentric smooth rounded Seigaiha wave-crest arcs (outer proud `4.75 mm`, inner ripples stepped down!)
            for r_fac, hw_w, hz_w in [(1.00, 1.85, 4.75), (0.67, 1.35, 3.85), (0.35, 1.15, 3.30)]:
                rr = r_outer * r_fac
                angs = np.linspace(math.radians(-4.0), math.radians(184.0), 24)
                arc_pts = np.column_stack([xc_w + rr * np.cos(angs), yc_w + rr * np.sin(angs)])
                arc_pts[:, 1] = np.clip(arc_pts[:, 1], 67.5, 138.5)
                parts.append(fp.sweep_openwork_bar(
                    arc_pts, half_w=hw_w, height_z=hz_w,
                    profile_kind="repousse_dome", z_bot=-0.42, cap_round_ends=True, name="seigaiha"
                ))
            # Recessed (`3.10 mm`) Japanese Ocean-Fan radial tie-rays locking all 3 concentric ripples monolithically!
            for ang_d in (42.0, 90.0, 138.0):
                ar = math.radians(ang_d)
                p_in = np.array([xc_w + (0.30 * r_outer) * math.cos(ar), max(67.5, yc_w + (0.30 * r_outer) * math.sin(ar))])
                r_reach = r_outer * (1.28 if (row == 3 and ang_d == 90.0) else 1.04)
                p_out = np.array([xc_w + r_reach * math.cos(ar), min(138.5, yc_w + r_reach * math.sin(ar))])
                parts.append(fp.sweep_openwork_bar(
                    np.array([p_in, p_out]), half_w=1.10, height_z=3.10,
                    profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="seigaiha_tie"
                ))
            # Subtle base-line ocean-swell connector locking inner ripple feet to outer feet & lower wave crest!
            y_base = max(67.5, yc_w)
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc_w - r_outer, y_base], [xc_w + r_outer, y_base]]), half_w=1.15, height_z=3.15,
                profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="seigaiha_base"
            ))

    return cp.batch_add(parts)


# ==============================================================================
# V8_02 (`FAM-G`): ARCANE HEXTECH / ART DECO PILTOVER SPIN-DIAL (`Ø68.8 mm` PIP!)
# ==============================================================================
def build_v8_02_arcane_hextech_cyl(collars: mf.Manifold) -> tuple[mf.Manifold, mf.Manifold]:
    """
    100% NON-GOTHIC, PALM-SAFE (`Ø63.0 mm` Grip Barrel + FLUSH `Ø68.8 mm` Camera-Lens Spinning Dial!):
      - Upper & Lower Bays: Crisp Gatsby / Piltover Art Deco stepped sunburst chevrons + elongated
        hexagonal Hextech energy cells + 6 smooth rounded brass conduit pipes (`Ø3.6 mm`)!
      - Center (`Z = 113..137 mm`): REAL PRINT-IN-PLACE `360-DEG` CAPTIVE SPINNING HEXTECH DIAL (`isl=2`, `pip=0.0`)
        with **36 smooth rounded coin-edge lens-grip flutes** & **6 flush chamfered glowing hex ports**
        (ZERO protruding fins or sharp edges — feels like turning a precision Leica lens ring!!)!
    """
    p6 = TILE_W / 6.0  # 26.667 mm
    inner_p: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.40)
    ys_b = np.linspace(0.5, 89.0, 48)
    ys_t = np.linspace(117.0, 205.5, 48)

    for k in range(-1, 7):
        xl, xr = k * p6, (k + 1) * p6
        xc = 0.5 * (xl + xr)
        # 1. Twin Smooth Rounded Brass Hextech Conduit Pipes flanking every bay boundary!
        for ys_seg in (ys_b, ys_t):
            for dx_p in (-1.75, +1.75):
                inner_p.append(fp.sweep_openwork_bar(
                    np.column_stack([np.full_like(ys_seg, xl + dx_p), ys_seg]),
                    half_w=1.35, height_z=4.35, profile_kind="repousse_dome", z_bot=-0.44, cap_round_ends=False, name="hex_pipe"
                ))
        # 2. Elongated Hexagonal Hextech Energy-Cell Frames + Art Deco Stepped Sunburst Chevrons (`lower` & `upper` bays!)
        for yb, yt, is_up in [(3.0, 88.0, False), (118.0, 203.0, True)]:
            ym = 0.5 * (yb + yt)
            # Crisp Elongated Hexagonal Hextech Frame (`18 mm` wide × `52 mm` tall!)
            hx_w, hx_h1, hx_h2 = 8.4, 15.0, 28.0
            hex_pts = np.array([
                [xc, ym - hx_h2], [xc + hx_w, ym - hx_h1], [xc + hx_w, ym + hx_h1],
                [xc, ym + hx_h2], [xc - hx_w, ym + hx_h1], [xc - hx_w, ym - hx_h1],
            ])
            inner_p.append(fp.sweep_openwork_bar(
                hex_pts, half_w=1.85, height_z=4.45, profile_kind="molded_tracery",
                z_bot=-0.44, cap_round_ends=False, closed_loop=True, name="hex_cell"
            ))
            # Inner concentric recessed brass hex core ring (`+0.9 mm` stepped depth!) + horizontal cross-struts anchoring it!
            hex_in = np.array([xc, ym]) + 0.58 * (hex_pts - np.array([xc, ym]))
            inner_p.append(fp.sweep_openwork_bar(
                hex_in,
                half_w=1.15, height_z=3.15, profile_kind="molded_tracery",
                z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="hex_sub"
            ))
            # 4 radial hex-core bridge tabs tying inner brass hex cleanly into outer Hextech cell frame (`isl=1`)!
            for p_out, p_in in zip(hex_pts, hex_in):
                inner_p.append(fp.sweep_openwork_bar(
                    np.array([p_in, p_out]), half_w=1.05, height_z=3.15,
                    profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=True, name="hex_tab"
                ))
            # Art Deco Gatsby Sunburst Chevron Struts anchoring hex cell cleanly to conduit pipes & collars!
            for sy in (-1.0, +1.0):
                y_end = yt if sy > 0 else yb
                inner_p.append(fp.sweep_openwork_bar(
                    np.array([[xc, ym + sy * hx_h2], [xc, y_end]]), half_w=1.95, height_z=4.40,
                    profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=True, name="deco_sp"
                ))
                for sx in (-1.0, +1.0):
                    # Stepped Art Deco diagonal sunburst ray (`45 deg`!)
                    inner_p.append(fp.sweep_openwork_bar(
                        np.array([[xc + sx * hx_w, ym + sy * hx_h1], [xc + sx * 0.5 * p6, ym + sy * (hx_h1 + 10.0)]]),
                        half_w=1.55, height_z=3.95, profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=True, name="deco_ray"
                    ))
                    inner_p.append(fp.sweep_openwork_bar(
                        np.array([[xc + sx * 0.5 * hx_w, ym + sy * (0.5 * (hx_h1 + hx_h2))], [xc + sx * 0.5 * p6, y_end]]),
                        half_w=1.40, height_z=3.65, profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=True, name="deco_ray2"
                    ))

    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_p), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.88, max_edge=1.65, flip_y=False,
    )

    # 3. PALM-SAFE FLUSH `Ø68.8 mm` CAMERA-LENS PRINT-IN-PLACE SPINNING HEXTECH DIAL (`ZERO` SPIKES!)
    z_mid = 125.0
    z_sh = z_mid - 6.0  # Z = 119.0
    stator_rz = [
        (23.2, z_mid - 15.0), (26.6, z_mid - 15.0),
        (32.2, z_sh - 1.2), (32.2, z_sh),               # Sleek compact lower bearing shelf (`r=32.2`)
        (27.8, z_sh),                                   # Smooth inner journal (`r=27.8`)
        (27.8, z_mid + 0.6),
        (30.9, z_mid + 4.0), (30.9, z_mid + 5.6),       # `42-deg` upper captive retention lip (`+3.1 mm` interlock!)
        (30.0, z_mid + 6.6),
        (26.6, z_mid + 15.0), (23.2, z_mid + 15.0),
    ]
    stator_ring = staff_kit.revolve_rz(stator_rz, segs=240)
    # 6 Elongated Hexagonal Hextech Light Ports cut cleanly through stator journal!
    st_cuts = []
    for k in range(6):
        a = k * 60.0 + 30.0
        hp = [(0.0, 2.5), (-3.8, 1.2), (-3.8, -1.2), (0.0, -2.5), (3.8, -1.2), (3.8, 1.2)]
        st_cuts.append(cp.build_lofted_solid([
            np.array([[22.0, y, z_mid - 2.4 + z] for y, z in hp]),
            np.array([[31.0, y * 1.1, z_mid - 2.4 + z * 1.1] for y, z in hp]),
        ], cap_ends=True, name="hst_p").rotate([0.0, 0.0, a]))
    stator = stator_ring - cp.batch_add(st_cuts)

    # Flush `Ø68.8 mm` Camera-Lens Spinning Rotor (`0.55 mm` radial clearance, `0.32 mm` Z breakaway!)
    z_rb = z_sh + 0.32
    rotor_rz = [
        (28.35, z_rb), (33.0, z_rb),
        (34.0, z_rb + 1.2), (34.0, z_mid + 4.4),        # Sleek `Ø68.0 mm` flush cylindrical lens dial!
        (33.0, z_mid + 5.8), (31.55, z_mid + 5.8),      # Clear of upper stator by `0.65 mm` radially!
        (31.55, z_mid + 3.8),                           # Parallel `42-deg` captive bearing race (`0.55 mm` gap!)
        (28.35, z_mid + 0.2),
    ]
    rotor_base = staff_kit.revolve_rz(rotor_rz, segs=240)
    # 6 Flush Chamfered Hexagonal Hextech Light Windows pulsing electric cyan as you spin the lens ring!
    rot_cuts = []
    for k in range(6):
        a = k * 60.0 + 30.0
        hp = [(0.0, 2.2), (-3.8, 1.1), (-3.8, -1.1), (0.0, -2.2), (3.8, -1.1), (3.8, 1.1)]
        rot_cuts.append(cp.build_lofted_solid([
            np.array([[27.0, y, z_mid - 2.3 + z] for y, z in hp]),
            np.array([[32.8, y, z_mid - 2.3 + z] for y, z in hp]),
            np.array([[35.5, y * 1.22, z_mid - 2.3 + z * 1.22] for y, z in hp]),
        ], cap_ends=True, name="hrot_p").rotate([0.0, 0.0, a]))
    rotor_p = rotor_base - cp.batch_add(rot_cuts)

    # 36 Smooth Rounded Coin-Edge Lens-Grip Flutes (`+0.42 mm` tactile ridges, ZERO sharp corners!) strictly between ports!
    knurls = [rotor_p]
    for k in range(36):
        ang = k * 10.0
        # Skip flutes that fall directly over the 6 hex light ports (`30, 90, 150, 210, 270, 330 deg +- 10 deg`)!
        if min(abs(((ang - (30.0 + 60.0 * j) + 180.0) % 360.0) - 180.0) for j in range(6)) < 12.0:
            continue
        knurls.append(
            mf.Manifold.cylinder(9.6, 0.72, 0.72, 10).translate([34.0, 0.0, z_rb + 1.1]).rotate([0.0, 0.0, ang])
        )
    rotor = cp.batch_add(knurls)
    body = cp.batch_add([collars, m_inner, stator])
    assert max(0.0, (body ^ rotor).volume()) == 0.0, "Hextech dial interference!"
    return body, rotor


# ==============================================================================
# V8_03 (`FAM-H`): ART NOUVEAU / ALPHONSE MUCHA TIFFANY IRIS (`Ø63.2 mm`, GRIP-SAFE!)
# ==============================================================================
def build_v8_03_art_nouveau_tiffany_flat() -> mf.Manifold:
    """
    100% NON-GOTHIC, SILKY PALM-SAFE (`Ø63.2 mm`):
      - 3 Pairs of Continuous Sweeping Art Nouveau S-Whiplash Stems (`repousse_dome` velvety rounded curves,
        ZERO sharp gothic ridges, ZERO thorns!) crossing cleanly in graceful figure-8 botanical loops!
      - Stylized Alphonse Mucha Calla-Lily / Iris Blossoms opening smoothly inside every teardrop loop
      - Smooth Flush-Set Oval Cabochon Pearl Medallions nestled at stem intersections!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    p3 = TILE_W / 3.0  # 53.333 mm -> 3 grand Art Nouveau botanical bays!
    ys = np.linspace(0.5, 205.5, 220)
    u = (ys - 3.0) / 200.0

    for k in range(-2, 6):
        xc = (k + 0.5) * p3
        # 1. Twin Counter-Swinging Art Nouveau Figure-8 Whiplash Stems (`sin(2*pi*u)` smooth calligraphy!)
        for sgn in (-1.0, +1.0):
            xs_w = xc + sgn * 18.5 * np.sin(2.0 * math.pi * u) + sgn * 3.8 * np.sin(4.0 * math.pi * u)
            # Living smooth calligraphic taper (swells softly through curves, sleekly tucks at crossings!)
            swell = np.sin(2.0 * math.pi * u) ** 2
            hw_s = 2.05 + 1.45 * swell
            hz_s = 4.15 + 1.35 * swell
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_w, ys]), half_w=hw_s, height_z=hz_s,
                profile_kind="repousse_dome", z_bot=-0.45 if sgn > 0 else -0.41, cap_round_ends=False, name="an_whip"
            ))

        # 2. Flowing Side Framing Tiffany Vine Rib tying neighboring figure-8 bays seamlessly (`k * p3`)
        xs_side = k * p3 + 5.2 * np.sin(3.0 * math.pi * u)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_side, ys]), half_w=2.15 + 0.55 * np.sin(3.0 * math.pi * u) ** 2,
            height_z=4.45 + 0.65 * np.sin(3.0 * math.pi * u) ** 2,
            profile_kind="repousse_dome", z_bot=-0.43, cap_round_ends=False, name="an_side"
        ))

        # 3. Stylized Art Nouveau Calla-Lily / Iris Blossoms nestled inside BOTH figure-8 teardrop bays (`y = 53` & `y = 153`)!
        for cy_b, sy_dir in [(53.0, +1.0), (153.0, -1.0)]:
            # Smooth central curved stamen stem springing from waist crossing (`y = 103`) into teardrop blossom heart!
            st_pts = cp.sample_cubic_bezier((xc, 103.0), (xc + 3.5, 103.0 - sy_dir * 16.0), (xc - 3.0, cy_b + sy_dir * 16.0), (xc, cy_b - sy_dir * 16.0), n=34)
            hw_st, hz_st = v43._living_bronze_wave(len(st_pts), 1.65, 2.35, 1.15, 3.85, 4.95, 3.40, 0.45, 0.45)
            parts.append(fp.sweep_openwork_bar(st_pts, half_w=hw_st, height_z=hz_st, profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="an_stem"))

            # Twin graceful rounded Tiffany Iris Petals flaring smoothly out & looping back to outer whiplash stems!
            for sx in (-1.0, +1.0):
                pet = cp.sample_cubic_bezier(
                    (xc, cy_b - sy_dir * 12.0),
                    (xc + sx * 12.5, cy_b - sy_dir * 20.0),
                    (xc + sx * 16.5, cy_b + sy_dir * 12.0),
                    (xc + sx * 6.5, cy_b + sy_dir * 26.0), n=32
                )
                hw_p, hz_p = v43._living_bronze_wave(len(pet), 1.35, 2.20, 1.15, 3.35, 4.65, 3.25, 0.42, 0.45)
                parts.append(fp.sweep_openwork_bar(pet, half_w=hw_p, height_z=hz_p, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="an_petal"))

                # Secondary graceful lower Art Nouveau teardrop tendril bridging smoothly to outer whiplash frame!
                tnd = cp.sample_cubic_bezier(
                    (xc + sx * 14.5, cy_b + sy_dir * 2.0),
                    (xc + sx * 21.0, cy_b - sy_dir * 8.0),
                    (xc + sx * 18.0, cy_b - sy_dir * 26.0),
                    (xc + sx * 8.0, cy_b - sy_dir * 38.0), n=26
                )
                parts.append(fp.sweep_openwork_bar(tnd, half_w=1.45, height_z=3.75, profile_kind="repousse_dome", z_bot=-0.38, cap_round_ends=True, name="an_tend"))

            # Smooth Flush-Set Oval Pearl Cabochon Jewel nestled in the iris blossom chalice!
            parts.append(mf.Manifold.sphere(4.6, 20).scale([0.85, 1.35, 0.48]).translate([xc, cy_b, 2.75]))

        # Smooth Oval Pearl Escutcheon unifying the figure-8 waist crossing (`y = 103`)!
        parts.append(mf.Manifold.sphere(6.2, 20).scale([0.92, 1.40, 0.50]).translate([xc, 103.0, 2.95]))

    return cp.batch_add(parts)


# ==============================================================================
# V8_04 (`FAM-I`): MOROCCAN MASHRABIYA / ALHAMBRA 8-FOLD SACRED GEOMETRY (`Ø62.6 mm`!)
# ==============================================================================
def build_v8_04_moroccan_mashrabiya_flat() -> mf.Manifold:
    """
    EXACT MATHEMATICAL 8-FOLD ISLAMIC GIRIH / KHATAM STAR-AND-CROSS TESSELLATION (`Ø62.6 mm`, GRIP-SAFE!):
      - `4 × 5` seamless periodic `40.0 × 40.0 mm` Alhambra tiles wrapping `360 deg` with ZERO seams!
      - Every unit cell centers a true 8-pointed Khatam Star (interlocked `0 deg` + `45 deg` squares)
        whose extended tangent rays form elongated hexagonal Moorish petals & 4-pointed cross-rosettes!
      - Gentle over/under subtle geometric relief (`z = 3.6..4.7 mm`) -> silky palm grip + dramatic wall shadows!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    cell = 40.0  # 160 / 4 = 40.0 mm exact periodic width; 5 rows = 200.0 mm (`y = 3..203`)!
    r_star = 12.6  # Radius of the central 8-point Khatam star vertices

    for row in range(5):
        cy = 3.0 + (row + 0.5) * cell
        for col in range(-1, 5):
            cx = (col + 0.5) * cell

            # 1. Central 8-Pointed Khatam Star = Two Interlocked Squares (`0 deg` & `45 deg`)!
            for rot_sq, zb in [(0.0, -0.44), (45.0, -0.40)]:
                sq_pts = []
                for j in range(4):
                    a = math.radians(rot_sq + j * 90.0 + 45.0)
                    sq_pts.append([cx + r_star * math.cos(a), cy + r_star * math.sin(a)])
                parts.append(fp.sweep_openwork_bar(
                    np.array(sq_pts), half_w=1.42, height_z=4.55 if rot_sq == 0 else 4.25,
                    profile_kind="molded_tracery", z_bot=zb, cap_round_ends=False, closed_loop=True, name="khatam_sq"
                ))

            # 2. 8 Extended Geometric Strapwork Petals radiating from the Khatam Star into the 4 cell edges & 4 corners!
            #    Cardinal elongated hexagonal Moorish petals (`0, 90, 180, 270 deg`) bridging smoothly into adjacent cells!
            for j in range(4):
                a = j * (0.5 * math.pi)
                ca, sa = math.cos(a), math.sin(a)
                nx, ny = -sa, ca
                # Petal flanks bridging from star outer vertex (`r_star`) -> hexagonal waist (`15.6 mm`) -> neighbor border (`20.0 mm`)!
                p_tip = np.array([cx + (r_star * 0.78) * ca, cy + (r_star * 0.78) * sa])
                p_mid_l = np.array([cx + 14.8 * ca + 5.2 * nx, cy + 14.8 * sa + 5.2 * ny])
                p_mid_r = np.array([cx + 14.8 * ca - 5.2 * nx, cy + 14.8 * sa - 5.2 * ny])
                p_edg = np.array([cx + 20.0 * ca, cy + 20.0 * sa])
                parts.append(fp.sweep_openwork_bar(np.array([p_tip, p_mid_l, p_edg]), half_w=1.30, height_z=4.10, profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=True, name="m_pet_l"))
                parts.append(fp.sweep_openwork_bar(np.array([p_tip, p_mid_r, p_edg]), half_w=1.30, height_z=4.10, profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=True, name="m_pet_r"))

            # 3. Diagonal Corner Octagon-Cross Connectors (`45, 135, 225, 315 deg`) forming classic Alhambra cross-rosettes!
            for j in range(4):
                a = j * (0.5 * math.pi) + math.pi / 4.0
                ca, sa = math.cos(a), math.sin(a)
                nx, ny = -sa, ca
                p0 = np.array([cx + r_star * ca, cy + r_star * sa])
                p1 = np.array([cx + 20.0 * math.sqrt(2.0) * ca, cy + 20.0 * math.sqrt(2.0) * sa])
                # Paired diamond kite rails bridging into cell corner!
                pm_l = 0.5 * (p0 + p1) + 4.2 * np.array([nx, ny])
                pm_r = 0.5 * (p0 + p1) - 4.2 * np.array([nx, ny])
                parts.append(fp.sweep_openwork_bar(np.array([p0, pm_l, p1]), half_w=1.25, height_z=3.85, profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=True, name="m_diag_l"))
                parts.append(fp.sweep_openwork_bar(np.array([p0, pm_r, p1]), half_w=1.25, height_z=3.85, profile_kind="molded_tracery", z_bot=-0.36, cap_round_ends=True, name="m_diag_r"))

            # 4. Crisp recessed central geometric rosette ring inside each Khatam star (`Ø10.4 mm`) + 8 star-spokes locking it!
            th_c = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([cx + 5.2 * np.cos(th_c), cy + 5.2 * np.sin(th_c)]),
                half_w=1.05, height_z=3.65, profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=False, closed_loop=True, name="m_hub"
            ))
            for j in range(8):
                a_s = j * (math.pi / 4.0)
                parts.append(fp.sweep_openwork_bar(
                    np.array([[cx + 4.8 * math.cos(a_s), cy + 4.8 * math.sin(a_s)],
                              [cx + 10.6 * math.cos(a_s), cy + 10.6 * math.sin(a_s)]]),
                    half_w=0.95, height_z=3.45, profile_kind="molded_tracery", z_bot=-0.38, cap_round_ends=True, name="m_spoke"
                ))

    return cp.batch_add(parts)


# ==============================================================================
# V8_05 (`FAM-J`): DEEP-SEA ATLANTIS / BIOLUMINESCENT CORAL (`Ø65.8 mm`, OpenVDB!)
# ==============================================================================
def build_v8_05_atlantis_coral_vdb_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    100% NON-GOTHIC, SEA-TUMBLED SILKY PALM-SAFE (`Ø65.8 mm`, Blender 5.2 OpenVDB Smooth Sculpt!):
      - 3 Flowing Sea-Kelp Ribbons spiraling gently (`180 deg` ocean-current sway!) around 3 Sculpted
        Logarithmic Nautilus Spiral Medallions + Organic Rounded Voronoi Sea-Fan Coral Pores!
      - Melted via Headless Blender 5.2 OpenVDB (`0.40 mm` + `16`-iter silky sea-tumbled smoothing, ZERO noise!)
        so every surface feels like smooth polished pearl-shell & living ocean coral!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.80)
    p3 = TILE_W / 3.0  # 53.333 mm

    # 1. Organic Sea-Fan Coral Voronoi Background Web (`72` smooth rounded biconcave coral cells, `z = 3.5 mm`)
    rng = np.random.default_rng(805)
    pts_base = []
    for r_i, y_row in enumerate(np.linspace(14.0, 192.0, 9)):
        n_c = 8
        for c_i in range(n_c):
            x_c = (c_i + 0.5 * (r_i % 2) + rng.uniform(-0.26, 0.26)) * (TILE_W / n_c)
            y_c = y_row + rng.uniform(-5.5, 5.5)
            pts_base.append([x_c % TILE_W, np.clip(y_c, 6.0, 200.0)])
    pts_base = np.array(pts_base)
    # Periodic 3-copy tiling in X + mirrored top/bottom ghosts
    tiled = np.vstack([
        pts_base, pts_base + [TILE_W, 0.0], pts_base - [TILE_W, 0.0],
        np.column_stack([pts_base[:, 0], -pts_base[:, 1]]),
        np.column_stack([pts_base[:, 0], 412.0 - pts_base[:, 1]]),
    ])
    vor = Voronoi(tiled)
    drawn = set()
    for vp in vor.ridge_vertices:
        if -1 in vp:
            continue
        i0, i1 = int(vp[0]), int(vp[1])
        key = (min(i0, i1), max(i0, i1))
        if key in drawn:
            continue
        p0, p1 = vor.vertices[i0], vor.vertices[i1]
        if max(p0[0], p1[0]) < -12.0 or min(p0[0], p1[0]) > TILE_W + 12.0:
            continue
        if max(p0[1], p1[1]) < 0.0 or min(p0[1], p1[1]) > 206.0:
            continue
        if float(np.linalg.norm(p1 - p0)) < 1.5:
            continue
        drawn.add(key)
        ts = np.linspace(0.0, 1.0, 10)
        pts_e = p0[None, :] + ts[:, None] * (p1 - p0)[None, :]
        hw_e = 1.95 - 0.45 * np.sin(ts * math.pi)
        parts.append(fp.sweep_openwork_bar(
            pts_e, half_w=hw_e, height_z=3.65, profile_kind="repousse_dome",
            z_bot=-0.42, cap_round_ends=True, name="coral_rib"
        ))

    # 2. 3 Flowing Sea-Kelp Ribbons sweeping gently across `360 deg` (`z = 5.4 mm` proud smooth ocean ribbons!)
    ys = np.linspace(0.0, 206.0, 180)
    u = (ys - 3.0) / 200.0
    for k in range(-2, 6):
        xs_k = k * p3 + 80.0 * u + 11.5 * np.sin(2.5 * math.pi * u + k * 0.8)
        hw_k = 3.10 + 1.05 * np.sin(3.0 * math.pi * u + k) ** 2
        hz_k = 5.20 + 0.95 * np.sin(3.0 * math.pi * u + k) ** 2
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_k, ys]), half_w=hw_k, height_z=hz_k,
            profile_kind="repousse_dome", z_bot=-0.45, cap_round_ends=False, name="kelp_rib"
        ))

    # 3. 3 Sculpted Logarithmic Nautilus Spiral Shell Medallions centered at `y = 103` (`z = 5.8 mm`, smooth pearly spiral!)
    for k in range(-1, 4):
        cx = (k + 0.5) * p3
        cy = 103.0
        # 2.2-turn logarithmic Nautilus spiral (`r = 2.8 * exp(0.145 * th)`)
        th_n = np.linspace(0.0, 2.15 * 2.0 * math.pi, 90)
        r_n = 2.6 * np.exp(0.155 * th_n)
        pts_n = np.column_stack([cx + r_n * np.cos(th_n), cy + r_n * np.sin(th_n)])
        hw_n = 1.25 + 1.45 * (th_n / th_n[-1])
        hz_n = 3.80 + 2.05 * (th_n / th_n[-1])
        parts.append(fp.sweep_openwork_bar(
            pts_n, half_w=hw_n, height_z=hz_n, profile_kind="repousse_dome",
            z_bot=-0.44, cap_round_ends=True, name="nautilus"
        ))
        # Smooth pearl nucleus at spiral heart
        parts.append(mf.Manifold.sphere(3.8, 16).scale([1.0, 1.0, 0.58]).translate([cx, cy, 2.95]))

    m_flat = cp.batch_add(parts)
    m_org = wrap3.wrap_periodic_360(m_flat, 0.0, 206.0, 20.0, 230.0, 23.88, 0.86, max_edge=2.0, flip_y=False)

    # Smooth ocean pearl-bezel collars blended cleanly via OpenVDB!
    col_shell = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.6, 0.0), (29.8, 1.4), (30.4, 18.0), (28.6, 23.0), (22.8, 23.0)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 23.0), (28.6, SHAFT_H - 23.0), (30.4, SHAFT_H - 18.0), (29.8, SHAFT_H - 1.4), (28.6, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    pearls = []
    for z_p in (11.5, 238.5):
        for kk in range(14):
            ak = math.radians(kk * (360.0 / 14.0))
            pearls.append(mf.Manifold.sphere(2.85, 14).scale([0.65, 1.0, 1.0]).translate([30.2 * math.cos(ak), 30.2 * math.sin(ak), z_p]))

    raw_atl = (m_org + col_shell + cp.batch_add(pearls)) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)

    with tempfile.TemporaryDirectory() as td:
        raw_p = Path(td) / "v805_raw.stl"
        vdb_p = Path(td) / "v805_vdb.stl"
        qa.write_binary_stl(raw_atl, raw_p, header_text="V805 Atlantis raw")
        v6r2.run_blender_openvdb_silky_sculpt(raw_p, vdb_p, voxel_size=0.40, smooth_iters=16)
        m_vdb = wrap3.load_stl_as_manifold(vdb_p)

    end_bevels = (
        staff_kit.revolve_rz([(22.8, 0.0), (28.6, 0.0), (29.8, 1.4), (29.8, 4.5), (27.2, 6.5), (22.8, 6.5)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 6.5), (27.2, SHAFT_H - 6.5), (29.8, SHAFT_H - 4.5), (29.8, SHAFT_H - 1.4), (28.6, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    return (m_vdb + end_bevels) ^ staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)


# ==============================================================================
# V8_06 (`FAM-K`): MESOAMERICAN / AZTEC SUN-TEMPLE (`Ø63.6 mm`, GRIP-SAFE!)
# ==============================================================================
def build_v8_06_aztec_suntemple_flat() -> mf.Manifold:
    """
    100% NON-GOTHIC, BOLD CARVED-STONE PALM-SAFE (`Ø63.6 mm`):
      - Iconic interlocking **Aztec Stepped-Fret Spiral Meanders (`Xicalcoliuhqui`)** & stepped pyramid
        terrace blocks marching cleanly in 4 cardinal columns (`40.0 mm` periodic pitch!)
      - 4 Carved Equatorial **Aztec Sun-Stone Medallions** (`y = 103`, concentric stepped solar rings +
        8 blunt trapezoidal cardinal sun-rays, ZERO sharp needles!)
      - Gently chamfered `molded_tracery` stone-carving bevels -> indestructible & ultra-grippable!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.80)
    p4 = TILE_W / 4.0  # 40.0 mm -> 4 bold Mesoamerican carved temple panels!

    # 1. 4 Carved Stepped Temple Pilasters (`k * 40 mm`) + Horizontal Temple Lintel Beams (`y = 66 & 140`)!
    for k in range(-1, 6):
        xc = k * p4
        parts.append(fp.sweep_openwork_bar(
            np.array([[xc, 0.5], [xc, 205.5]]), half_w=3.20, height_z=5.00,
            profile_kind="molded_tracery", z_bot=-0.45, cap_round_ends=False, name="az_pil"
        ))
        # Carved Mesoamerican stepped glyph notches along each pilaster!
        for yn in np.linspace(18.0, 188.0, 8):
            parts.append(mf.Manifold.cube([5.2, 5.2, 1.4], center=True).translate([xc, yn, 4.95]))

    for y_lt in (66.0, 140.0):
        parts.append(fp.sweep_openwork_bar(
            np.array([[-12.0, y_lt], [TILE_W + 12.0, y_lt]]), half_w=2.85, height_z=5.05,
            profile_kind="molded_tracery", z_bot=-0.44, cap_round_ends=False, name="az_lintel"
        ))

    # 2. ICONIC AZTEC STEPPED-FRET SPIRAL MEANDERS (`Xicalcoliuhqui`) IN LOWER (`y = 3..66`) & UPPER (`y = 140..203`) BAYS!
    for k in range(-1, 5):
        xl, xr = k * p4, (k + 1) * p4
        xc = 0.5 * (xl + xr)
        for yb, yt, flip_y in [(3.0, 66.0, False), (140.0, 203.0, True)]:
            ym = 0.5 * (yb + yt)
            # Twin mirrored interlocking Aztec rectangular-spiral fret glyphs!
            for sx in (-1.0, +1.0):
                # Continuous orthogonal stepped-fret Greek/Aztec spiral anchored solidly to pilaster & lintel!
                # Points in local `(dx, dy)` relative to `(xc, ym)`
                fret_loc = [
                    (sx * 19.5, -26.0),
                    (sx * 14.5, -26.0),
                    (sx * 14.5, +24.0),
                    (sx * 3.0,  +24.0),
                    (sx * 3.0,  -15.0),
                    (sx * 9.5,  -15.0),
                    (sx * 9.5,  +14.0),
                    (sx * 6.2,  +14.0),
                ]
                if flip_y:
                    fret_loc = [(dx, -dy) for dx, dy in fret_loc]
                pts_f = np.array([[xc + dx, ym + dy] for dx, dy in fret_loc])
                parts.append(fp.sweep_openwork_bar(
                    pts_f, half_w=1.85, height_z=4.55, profile_kind="molded_tracery",
                    z_bot=-0.42, cap_round_ends=True, name="az_fret"
                ))
            # Central Stepped Pyramid Terrace Key connecting left & right frets + anchoring to top/bottom lintels!
            for y_step, hw_s in [(yb + 6.0, 9.5), (yb + 13.0, 6.5), (yt - 6.0, 9.5), (yt - 13.0, 6.5)]:
                parts.append(fp.sweep_openwork_bar(
                    np.array([[xc - hw_s, y_step], [xc + hw_s, y_step]]), half_w=1.80, height_z=4.40,
                    profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=True, name="az_step"
                ))
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, yb], [xc, yt]]), half_w=1.75, height_z=4.20,
                profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=False, name="az_mid"
            ))

        # 3. HERO EQUATORIAL AZTEC SUN-STONE MEDALLION (`y = 66..140`, centered at `y = 103`!)
        cy = 103.0
        # Outer carved Sun-Stone calendar ring (`r = 15.8 mm`) + inner solar disc ring (`r = 8.4 mm`)!
        for r_s, hw_s, hz_s in [(15.8, 2.25, 5.05), (8.4, 1.75, 4.45)]:
            th_s = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xc + r_s * np.cos(th_s), cy + r_s * np.sin(th_s)]),
                half_w=hw_s, height_z=hz_s, profile_kind="molded_tracery",
                z_bot=-0.44, cap_round_ends=False, closed_loop=True, name="az_sunr"
            ))
        # 8 Carved Blunt Trapezoidal Aztec Solar Rays radiating cleanly from inner ring -> ALL 4 lintels & pilasters!
        for j in range(8):
            a = j * (math.pi / 4.0)
            if j in (2, 6):
                r_end = 37.5  # Locks straight into horizontal temple lintels (`y = 66 & 140`)!
            elif j in (0, 4):
                r_end = 21.5  # Locks straight into vertical temple pilasters (`xc +- 20`)!
            else:
                r_end = 28.5  # Diagonal rays lock cleanly into bay corners!
            pts_r = np.array([[xc + 3.8 * math.cos(a), cy + 3.8 * math.sin(a)], [xc + r_end * math.cos(a), cy + r_end * math.sin(a)]])
            parts.append(fp.sweep_openwork_bar(
                pts_r, half_w=2.00 if (j % 2 == 0) else 1.55, height_z=4.55 if (j % 2 == 0) else 4.00,
                profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=True, name="az_ray"
            ))
        # Central carved stepped Aztec face/sun-disc boss (smooth flat beveled octagon, zero spikes!)
        parts.append(mf.Manifold.cylinder(4.85, 4.8, 3.4, 8).translate([xc, cy, -0.40]))

    return cp.batch_add(parts)


# ==============================================================================
# MASTER V8 BUILDER + HARD GRIP-SAFE ERGONOMICS & CON-SAFETY GATE!
# ==============================================================================
def build_v8_prototype(
    spec: dict,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    lab_dir: Path,
    round_tag: str = "R1",
) -> dict:
    ts = time.perf_counter()
    slug = f"{spec['stem']}_{round_tag}.stl"
    title = spec["title"]
    expected_isl = spec.get("expected_isl", 1)
    max_allowed_od = spec.get("max_grip_od", 66.5)

    collars = build_smooth_genre_collars(style=spec.get("collar_style", "shrine_lacquer"), segs=160)
    col_rel_fn = spec.get("collar_relief_fn")
    if col_rel_fn is not None:
        m_cr = col_rel_fn()
        cr_bot = wrap3.wrap_periodic_360(m_cr, 0.0, 23.0, 0.0, 23.0, 26.80, 0.78, max_edge=1.65, flip_y=False)
        cr_top = wrap3.wrap_periodic_360(m_cr, 0.0, 23.0, SHAFT_H - 23.0, SHAFT_H, 26.80, 0.78, max_edge=1.65, flip_y=True)
        collars = collars + cr_bot + cr_top

    z_clip = staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)
    if spec.get("direct_cyl", False):
        res = spec["cyl_fn"](collars)
        if isinstance(res, tuple):
            body, rotor = res
            body_cut = qa.ground_manifold((body ^ z_clip) - cutter, center_xy=False)
            rotor_cut = rotor ^ z_clip
            pip_coll = round(max(0.0, (body_cut ^ rotor_cut).volume()), 4)
            m_shaft = body_cut + rotor_cut
        else:
            pip_coll = 0.0
            m_shaft = qa.ground_manifold((res ^ z_clip) - cutter, center_xy=False)
    else:
        pip_coll = 0.0
        m_fil = spec["fil_fn"]()
        fil_cyl = wrap3.wrap_periodic_360(
            m_fil, y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
            r_zero=23.88, z_scale=spec.get("z_scale", 0.86),
            max_edge=spec.get("fil_max_edge", 1.70), flip_y=False,
        )
        m_shaft = qa.ground_manifold(((collars + fil_cyl) ^ z_clip) - cutter, center_xy=False)

    comps = m_shaft.decompose()
    real_comps = [c for c in comps if c.volume() > 1.0]
    if len(real_comps) != len(comps) and real_comps:
        m_shaft = staff_kit.batch_add(real_comps)

    out_p = lab_dir / slug
    qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V8 Grip-Safe {round_tag} {title}")
    tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_p, expected_isl)
    rep = v4.msu.audit_stl_watertight(out_p)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_p)
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_p, expected_isl)
        except Exception as exc:
            print(f"    [WARN] seal fallback on {slug}: {exc}")
            qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V8 Grip-Safe {round_tag} {title}")
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_p, expected_isl)
            rep = v4.msu.audit_stl_watertight(out_p)

    try:
        m_final = wrap3.load_stl_as_manifold(out_p)
    except Exception:
        m_final = m_shaft
    mf_isl = len(m_final.decompose())

    colls = {k: round(max(0.0, (m_final ^ s).volume()), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_p)
    tm_sh = trimesh.load(str(out_p), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    od_mm = round(float(max(bb[0], bb[1])), 2)
    grip_ok = (od_mm <= max_allowed_od)
    pla_g = round(m_final.volume() * 0.00124, 1)
    ok = (
        rep["is_closed_manifold"]
        and grip_ok
        and (mf_isl == expected_isl)
        and (tm_isl == expected_isl)
        and (pip_coll == 0.0)
        and all(v == 0.0 for v in colls.values())
    )

    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:46s} | {rep['triangles']:>7,} tris | "
        f"OD {od_mm:5.2f}({'GRIP-OK' if grip_ok else 'TOO-WIDE!'}) | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={mf_isl}/{tm_isl} | "
        f"min_x={struct['min_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} pip={pip_coll} | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": spec["idx"], "family": spec["family"], "round": round_tag, "slug": slug, "title": title,
        "tris": int(rep["triangles"]), "od_mm": od_mm, "max_grip_od": max_allowed_od, "grip_safe": grip_ok,
        "h_mm": round(float(bb[2]), 2), "pla_g": pla_g,
        "watertight": rep, "mf_islands": mf_isl, "tm_islands": tm_isl, "expected_islands": expected_isl,
        "pip_interference_mm3": pip_coll, "collisions_mm3": colls,
        "structural_and_light": struct, "ok": ok,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific V8 indices (1..6)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V8_WorldGenres_GripSafe_Lab"
    lab_dir.mkdir(parents=True, exist_ok=True)
    (lab_dir / "Pictures").mkdir(parents=True, exist_ok=True)

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    specs = [
        dict(idx=1, family="FAM-F", stem="V8_01_Japanese_Shrine_Waves",
             title="V8 01: Japanese Mythic Shrine (Seigaiha Waves & Asanoha Lattice)",
             fil_fn=build_v8_01_japanese_shrine_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="shrine_lacquer", collar_relief_fn=collar_relief_shimenawa_rope),
        dict(idx=2, family="FAM-G", stem="V8_02_Arcane_Hextech_SpinDial",
             title="V8 02: Arcane Hextech Piltover (Flush Ø68.8mm Camera-Lens Spin Dial!)",
             direct_cyl=True, cyl_fn=build_v8_02_arcane_hextech_cyl, max_grip_od=69.5, expected_isl=2,
             collar_style="art_deco", collar_relief_fn=collar_relief_art_deco_flutes),
        dict(idx=3, family="FAM-H", stem="V8_03_ArtNouveau_Tiffany_Iris",
             title="V8 03: Art Nouveau Alphonse Mucha Tiffany Iris Whiplash",
             fil_fn=build_v8_03_art_nouveau_tiffany_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="art_nouveau", collar_relief_fn=collar_relief_art_nouveau_pearls),
        dict(idx=4, family="FAM-I", stem="V8_04_Moroccan_Mashrabiya_Star",
             title="V8 04: Moroccan Mashrabiya Alhambra 8-Fold Sacred Star Screen",
             fil_fn=build_v8_04_moroccan_mashrabiya_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="alhambra", collar_relief_fn=collar_relief_alhambra_chevrons),
        dict(idx=5, family="FAM-J", stem="V8_05_Atlantis_Biolum_CoralVDB",
             title="V8 05: Deep-Sea Atlantis Bioluminescent Coral & Nautilus (OpenVDB Smooth!)",
             direct_cyl=True, cyl_fn=build_v8_05_atlantis_coral_vdb_cyl, max_grip_od=66.5, expected_isl=1,
             collar_style="ocean", collar_relief_fn=None),
        dict(idx=6, family="FAM-K", stem="V8_06_Aztec_SunTemple_Meander",
             title="V8 06: Mesoamerican Aztec Sun-Temple Stepped-Fret Meander",
             fil_fn=build_v8_06_aztec_suntemple_flat, max_grip_od=66.5, expected_isl=1,
             collar_style="aztec_step", collar_relief_fn=collar_relief_aztec_frets),
    ]

    qa_path = lab_dir / "v8_lab_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    print("=== V8 WORLD-GENRES GRIP-SAFE LAB — ROUND 1 (ZERO GOTHIC, ZERO SPIKES!) ===")
    for sp in specs:
        if only_set is not None and sp["idx"] not in only_set:
            continue
        rec = build_v8_prototype(sp, cutter, coll_solids, lab_dir, round_tag="R1")
        existing[sp["idx"]] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 6)
    print(f"\nV8 LAB ROUND 1 COMPLETE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
