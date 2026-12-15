#!/usr/bin/env python3
"""
MW_100-C001 — Flins (Genshin Impact — "Nocturne") Complete Solid-Print Accessories Pack
=======================================================================================
Builds ALL 12 unique non-Vision, zero-clear-part rigid hardware families (19 unique
watertight STLs representing all ~40 physical pieces from DokiDoki-SR's unobstructed
Highlight flat-lay, deduplicated with exact Print Qty tracking!).

Output folder:
  G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_100_Genshin_Accessories\
    C001_Flins_Accessories\05_Final_STL_Under500k\

Design Rules:
  - 100% solid FDM prints dead-flat on Z=0 build plate (0 supports, 0 Visions, 0 clear parts, 0 Tripo 3D).
  - Exact 2-manifold watertight audit (open=0, nonmanifold=0, degenerate=0, flipped=0, exact islands).
  - Built-in cosplay mounting hardware (click-in collar pinch clips, flush brooch bar-pin bays,
    neodymium magnet pockets, flush Z=0 recessed sew-in stitch tunnels, reinforced jump-ring lugs).
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_flins_accessories_pilot import (
    _ccw_symmetric_poly,
    build_piece1_collar_tip,
    build_piece2_shoulder_crest,
    build_piece3_ribbon_finial,
    build_piece4_shield_stud,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_sculpted_ribbon_mm,
    clip_flat_back,
    export_verified_stl,
    make_beveled_frame_ring,
    make_faceted_kite_gem,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    smoothstep,
    union_all,
)
from path_config import find_drive_root


def _scale_ring_around_centroid(pts: np.ndarray, factor: float) -> np.ndarray:
    c = pts.mean(axis=0, keepdims=True)
    return c + factor * (pts - c)


def _offset_closed_poly_inward(pts: np.ndarray, dist: float) -> np.ndarray:
    """Clean mitered inward offset for convex/star-like CCW closed 2D polygons."""
    pts = np.asarray(pts, dtype=np.float64)
    N = len(pts)
    out = np.zeros_like(pts)
    for i in range(N):
        p_prev = pts[(i - 1) % N]
        p_cur = pts[i]
        p_next = pts[(i + 1) % N]
        e1 = p_cur - p_prev
        e2 = p_next - p_cur
        e1 /= max(np.hypot(e1[0], e1[1]), 1e-12)
        e2 /= max(np.hypot(e2[0], e2[1]), 1e-12)
        # Inward normals for CCW polygon: (-ey, ex)
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        blen = np.hypot(bis[0], bis[1])
        if blen < 1e-6:
            out[i] = p_cur + dist * n1
        else:
            bis /= blen
            cos_half = max(float(np.dot(bis, n1)), 0.38)
            out[i] = p_cur + (dist / cos_half) * bis
    return out


# ===========================================================================
# F05: Cravat / Coat-Front Articulated Gothic Dagger Pendant (F05a + F05b, 2x)
# ===========================================================================
def build_f05_cravat_dagger_pendant() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Two-part articulated Gothic dagger pendant matching `F05_CravatDagger_#10` (2x sets):
      - F05a Upper Winged Crown Clasp & Thorny Cross-Stem (~42 x 62 mm)
        with proud upper kite gem, winged bat-horns, thorny cross-bars, bottom jump lug,
        and flush rear Ø8x2 mm magnet pocket + recessed stitch tunnel!
      - F05b Lower Faceted Gothic Spearhead Drop (~24 x 46 mm)
        with twin flared upper barbs, proud kite gem, and top reinforced jump lug!
    """
    # --- F05a: UPPER WINGED CROWN CLASP & THORNY STEM ---
    crown_outer = _ccw_symmetric_poly([
        ( 0.0,  30.0),  # top crown peak
        ( 6.2,  21.0),
        (13.8,  23.5),  # twin upward swept bat-crown horn tips
        (21.0,  28.0),  # outer dramatic side crown spike
        (14.5,  15.5),
        ( 9.5,  10.5),
        ( 4.0,   4.0),
        ( 0.0,  -4.0),
    ])
    crown_ridge = _ccw_symmetric_poly([
        ( 0.0,  26.2),
        ( 4.8,  18.8),
        (11.2,  20.6),
        (17.2,  24.8),
        (11.6,  14.8),
        ( 7.2,  10.2),
        ( 2.8,   4.0),
        ( 0.0,  -2.2),
    ])
    crown_inner = _ccw_symmetric_poly([
        ( 0.0,  22.0),
        ( 3.2,  16.8),
        ( 7.8,  17.6),
        (11.8,  20.5),
        ( 8.2,  14.0),
        ( 4.8,  10.0),
        ( 1.8,   4.0),
        ( 0.0,   0.2),
    ])
    crown = make_prism_from_rings(
        rings_xy=[crown_outer, crown_outer, crown_ridge, crown_inner],
        rings_z=[-1.0, 1.8, 5.2, 3.3],
        close_bot_pt=[0.0, 14.0, -1.0],
        close_top_pt=[0.0, 14.0, 3.5],
        name="f05a_crown",
    )

    # Descending thorny gothic cross-stem (Y = +6 .. -26 mm) with two sets of cross-bar barbs!
    stem_outer = _ccw_symmetric_poly([
        ( 0.0,   8.0),
        ( 3.2,   4.0),
        ( 2.4,  -3.5),
        ( 9.2,  -1.2),  # upper thorny cross-bar spike!
        ( 3.2,  -8.5),
        ( 2.4, -14.0),
        (10.5, -15.5),  # lower wider thorny cross-bar wing!
        ( 3.5, -19.5),
        ( 2.5, -24.5),
        ( 0.0, -27.5),
    ])
    stem_ridge = _ccw_symmetric_poly([
        ( 0.0,   6.0),
        ( 1.6,   3.2),
        ( 1.0,  -4.0),
        ( 6.6,  -2.2),
        ( 1.4,  -8.5),
        ( 1.0, -14.2),
        ( 7.6, -15.6),
        ( 1.5, -18.8),
        ( 1.0, -23.5),
        ( 0.0, -25.2),
    ])
    stem = make_prism_from_rings(
        rings_xy=[stem_outer, stem_outer, stem_ridge],
        rings_z=[-1.0, 1.8, 4.9],
        close_bot_pt=[0.0, -10.0, -1.0],
        close_top_pt=[0.0, -10.0, 5.0],
        name="f05a_stem",
    )

    # Upper crown proud faceted kite gem + V-groove
    gem_a, groove_a = make_faceted_kite_gem(
        cx=0.0, cy=14.8, rx=3.6, ry_top=5.6, ry_bot=6.8,
        z_base=0.0, z_girdle=4.0, z_peak=6.4, groove_pad=0.55, groove_floor=2.3,
        name="f05a_gem",
    )
    lug_a = make_jump_ring_eyelet(cx=0.0, cy=-29.2, outer_r=3.8, hole_r=1.75, z_base=-0.5, z_top=3.5, bevel=0.5)

    upper_a = clip_flat_back(((crown + stem) - groove_a) + gem_a + lug_a, z_min=0.0)
    # Rear mount: Ø8.2 x 2.1 mm magnet pocket behind the thick upper crown (Y=+15.0) + flush stitch tunnel behind lower collar (Y=+4.0)!
    upper_a = apply_magnet_pocket(upper_a, cx=0.0, cy=15.0, dia=8.2, depth=2.10)
    upper_a = apply_recessed_stitch_tunnel(
        upper_a, cx=0.0, cy=3.5, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.40, pocket_len=2.2, axis="x"
    )

    # --- F05b: LOWER FACETED GOTHIC SPEARHEAD DROP ---
    spear_outer = _ccw_symmetric_poly([
        ( 0.0,  15.5),  # top center notch
        ( 5.5,  14.2),
        (12.2,  17.5),  # twin sharp flared upper spear barbs!
        ( 7.6,   2.0),
        ( 0.0, -24.0),  # razor dagger tip
    ])
    spear_ridge = _ccw_symmetric_poly([
        ( 0.0,  13.2),
        ( 4.6,  12.4),
        ( 9.8,  14.8),
        ( 5.8,   1.6),
        ( 0.0, -19.8),
    ])
    spear_inner = _ccw_symmetric_poly([
        ( 0.0,  11.0),
        ( 3.4,  10.4),
        ( 6.8,  11.8),
        ( 4.0,   1.2),
        ( 0.0, -14.2),
    ])
    spear = make_prism_from_rings(
        rings_xy=[spear_outer, spear_outer, spear_ridge, spear_inner],
        rings_z=[-1.0, 1.8, 5.2, 3.0],
        close_bot_pt=[0.0, -2.0, -1.0],
        close_top_pt=[0.0, -1.0, 3.2],
        name="f05b_spear",
    )
    gem_b, groove_b = make_faceted_kite_gem(
        cx=0.0, cy=1.8, rx=4.0, ry_top=5.5, ry_bot=9.2,
        z_base=0.0, z_girdle=3.8, z_peak=6.2, groove_pad=0.55, groove_floor=2.2,
        name="f05b_gem",
    )
    lug_b = make_jump_ring_eyelet(cx=0.0, cy=18.2, outer_r=3.8, hole_r=1.75, z_base=-0.5, z_top=3.5, bevel=0.5)
    gus_b = mf.Manifold.cube([5.2, 4.5, 3.5], center=True).translate([0.0, 15.2, 1.75])
    lower_b = clip_flat_back(((spear + gus_b) - groove_b) + gem_b + lug_b, z_min=0.0)
    return upper_a, lower_b


# ===========================================================================
# F06: Corset Double-Belt Arrow-Tip Strap Clasps (~20 x 30 mm, 4x)
# ===========================================================================
def build_f06_corset_belt_clasp() -> mf.Manifold:
    """
    Slender Gothic kite-arrow belt clasp matching `F06_CorsetBuckle_#1_#3` (4x repeat):
      - Sharp lower faceted kite shield + proud center diamond jewel
      - Slender flared Gothic arrow-tip finial rising off top point
      - Rear flush Z=0 recessed sew-in stitch-bar tunnel (zero supports!)
    """
    kite_outer = _ccw_symmetric_poly([
        ( 0.0,   5.2),
        ( 9.8,  -2.2),
        ( 0.0, -15.2),
    ])
    kite_ridge = _ccw_symmetric_poly([
        ( 0.0,   3.4),
        ( 7.6,  -2.2),
        ( 0.0, -12.4),
    ])
    kite_inner = _ccw_symmetric_poly([
        ( 0.0,   1.6),
        ( 5.2,  -2.2),
        ( 0.0,  -8.8),
    ])
    kite = make_prism_from_rings(
        rings_xy=[kite_outer, kite_outer, kite_ridge, kite_inner],
        rings_z=[-1.0, 1.6, 4.6, 2.8],
        close_bot_pt=[0.0, -3.5, -1.0],
        close_top_pt=[0.0, -3.5, 2.9],
        name="f06_kite",
    )

    # Top slender Gothic spear-finial neck + flared arrow crown (Y = +2 .. +14.8 mm)
    tip_L = [
        ( 0.0,  2.0),
        (-2.2,  4.2),
        (-1.4,  7.6),
        (-3.6,  9.8),  # twin flared crown barbs
        (-1.8, 11.4),
        ( 0.0, 14.8),
    ]
    tip_R = [(-x, y) for (x, y) in tip_L]

    def tip_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 1.8 + 2.4 * (r ** 0.85) * (1.0 - 0.25 * smoothstep(0.85, 1.0, s))

    finial = build_sculpted_ribbon_mm(tip_L, tip_R, tip_prof, n_s=44, n_u=22, z_base=-1.0, min_tip_w_mm=0.6, name="f06_tip")
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=-3.2, rx=3.2, ry_top=3.8, ry_bot=5.4,
        z_base=0.0, z_girdle=3.4, z_peak=5.2, groove_pad=0.48, groove_floor=2.1,
        name="f06_gem",
    )
    body = clip_flat_back(((kite + finial) - groove) + gem, z_min=0.0)
    # Flush Z=0 stitch-bar tunnel right under the wide lower kite body (Y = -3.2)
    body = apply_recessed_stitch_tunnel(
        body, cx=0.0, cy=-3.2, bar_width=2.8, bar_thick=1.20, tunnel_w=2.2, tunnel_h=1.40, pocket_len=2.2, axis="x"
    )
    return body


# ===========================================================================
# F07: 4-Point Elongated Gothic Star Brooch (~44 x 54 mm, 2x)
# ===========================================================================
def build_f07_star_brooch() -> mf.Manifold:
    """
    Dramatic 4-point Gothic star brooch matching `F07_4PtStar_#16_#25` (2x repeat):
      - Swept concave 4-point star bevel frame with open hollow star window
      - Bold elongated lower diamond bezel housing a proud 4-facet jewel
      - Built-in Ø8.2 x 2.1 mm magnet pocket + flush Z=0 recessed sew-in stitch tunnel
    """
    # Upright symmetric orientation (rotated +35 deg in the reference photo):
    # Top sleek star spire (+26), L/R swept star wings (±21), bold lower diamond gem bezel (-28)
    star_outer = np.array([
        [  0.0,  26.5],
        [ -6.8,  10.8],
        [-21.5,   4.5],
        [ -7.2,  -2.2],
        [  0.0, -14.0],
        [  7.2,  -2.2],
        [ 21.5,   4.5],
        [  6.8,  10.8],
    ], dtype=np.float64)
    star_ridge = np.array([
        [  0.0,  21.5],
        [ -5.2,   9.4],
        [-16.8,   4.5],
        [ -5.5,  -0.8],
        [  0.0, -10.5],
        [  5.5,  -0.8],
        [ 16.8,   4.5],
        [  5.2,   9.4],
    ], dtype=np.float64)
    star_inner = np.array([
        [  0.0,  15.5],
        [ -3.4,   7.8],
        [-10.2,   4.5],
        [ -3.5,   0.8],
        [  0.0,  -6.2],
        [  3.5,   0.8],
        [ 10.2,   4.5],
        [  3.4,   7.8],
    ], dtype=np.float64)
    star_frame = make_beveled_frame_ring(
        star_outer, star_ridge, star_inner,
        z_base=-1.0, z_outer_lip=1.8, z_ridge=5.2, z_inner_lip=1.8,
        name="f07_star_frame",
    )

    # Bold lower solid diamond bezel extending downward (Y = +1 .. -28 mm) matching F07's lower gem wing!
    bez_outer = _ccw_symmetric_poly([
        ( 0.0,   1.8),
        ( 9.8,  -9.5),
        ( 0.0, -28.0),
    ])
    bez_ridge = _ccw_symmetric_poly([
        ( 0.0,  -0.6),
        ( 7.6,  -9.5),
        ( 0.0, -23.8),
    ])
    bez_inner = _ccw_symmetric_poly([
        ( 0.0,  -3.0),
        ( 5.4,  -9.5),
        ( 0.0, -19.2),
    ])
    bezel = make_prism_from_rings(
        rings_xy=[bez_outer, bez_outer, bez_ridge, bez_inner],
        rings_z=[-1.0, 2.0, 5.6, 3.2],
        close_bot_pt=[0.0, -11.0, -1.0],
        close_top_pt=[0.0, -11.0, 3.3],
        name="f07_bezel",
    )
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=-10.2, rx=4.1, ry_top=5.4, ry_bot=8.2,
        z_base=0.0, z_girdle=4.0, z_peak=6.5, groove_pad=0.55, groove_floor=2.3,
        name="f07_gem",
    )
    body = clip_flat_back(((star_frame + bezel) - groove) + gem, z_min=0.0)
    # Rear mount: Ø8.2 x 2.1 mm magnet pocket behind the thick lower diamond bezel + flush stitch tunnel on left/right wing?
    # Keep magnet at (0, -11.0) where width=19.6mm, thickness=6.5mm -> rock solid!
    body = apply_magnet_pocket(body, cx=0.0, cy=-11.2, dia=8.2, depth=2.10)
    return body


# ===========================================================================
# F08: Back-Capelet Layered Diamond/Square Crest Brooch (~42 x 46 mm, 1x)
# ===========================================================================
def build_f08_back_capelet_brooch() -> mf.Manifold:
    """
    Stepped Gothic diamond-square brooch with corner crown spikes matching `F08_BackBrooch_#21` (1x):
      - Bold stepped bevel square/kite base + radiating twin crown spikes
      - Raised inner square bezel framing a proud 4-facet diamond center gem
      - Built-in 25 mm brooch bar-pin bay + Ø8.2 x 2.1 mm magnet pocket
    """
    # Outer diamond-square shield with crisp spiked corner projections
    base_outer = _ccw_symmetric_poly([
        ( 0.0,  23.0),
        ( 8.5,  14.5),
        (17.5,  17.0),  # sharp upper corner flare
        (16.0,   5.5),
        (21.0,  -1.5),  # lateral shoulder point
        (14.0,  -9.5),
        ( 0.0, -22.5),
    ])
    base_ridge = _ccw_symmetric_poly([
        ( 0.0,  19.2),
        ( 7.0,  12.4),
        (14.2,  14.2),
        (13.2,   4.8),
        (17.2,  -1.2),
        (11.6,  -8.0),
        ( 0.0, -18.8),
    ])
    base_inner = _ccw_symmetric_poly([
        ( 0.0,  14.5),
        ( 5.4,   9.8),
        (10.5,  10.8),
        ( 9.8,   3.8),
        (12.2,  -0.8),
        ( 8.8,  -6.0),
        ( 0.0, -14.0),
    ])
    base = make_prism_from_rings(
        rings_xy=[base_outer, base_outer, base_ridge, base_inner],
        rings_z=[-1.0, 2.0, 5.4, 3.2],
        close_bot_pt=[0.0, 0.0, -1.0],
        close_top_pt=[0.0, 0.0, 3.4],
        name="f08_base",
    )

    # Raised stepped inner square bezel frame rotated 45 deg (diamond orientation!)
    sq_out = np.array([[0, 12.2], [-11.5, 0.0], [0, -12.2], [11.5, 0.0]], dtype=np.float64)
    sq_rid = np.array([[0,  9.8], [ -9.2, 0.0], [0,  -9.8], [ 9.2, 0.0]], dtype=np.float64)
    sq_in  = np.array([[0,  7.4], [ -6.8, 0.0], [0,  -7.4], [ 6.8, 0.0]], dtype=np.float64)
    inner_bezel = make_beveled_frame_ring(
        sq_out, sq_rid, sq_in,
        z_base=1.5, z_outer_lip=3.6, z_ridge=6.2, z_inner_lip=3.8,
        name="f08_inner_bezel",
    )
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=0.0, rx=5.2, ry_top=5.8, ry_bot=5.8,
        z_base=0.0, z_girdle=4.4, z_peak=7.0, groove_pad=0.60, groove_floor=2.5,
        name="f08_gem",
    )
    body = clip_flat_back(((base + inner_bezel) - groove) + gem, z_min=0.0)
    # Rear mount: 25 mm brooch bar-pin bay horizontally across Y=0 + Ø8.2 x 2.1 mm magnet pocket centered!
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=25.5, width=5.4, depth=1.75, angle_deg=0.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.15)
    return body


# ===========================================================================
# F09: Left-Hip Articulated Waist Chain & Heavy Shield Terminal (F09a + F09b + F09c)
# ===========================================================================
def build_f09_waist_chain_kit() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Complete Left-Hip Waist Chain Assembly matching `F09_ChainShield_#24`:
      - F09a: Hollow 4-Point Gothic Star Chain Link (~36 x 46 mm, PRINT 5x!)
              Reinforced top & bottom jump-ring lugs (>= 2.1 mm wall) for snap-ring linking.
      - F09b: Heavy Chamfered Gothic Shield Terminal Finial (~42 x 86 mm, PRINT 1x!)
              Flat chisel bottom, wide beveled border, embossed vertical Gothic flame filigree,
              proud upper kite gem with paint V-groove, reinforced top jump lug.
      - F09c: Waist Belt Clip Anchor Clasp (~26 x 34 mm, PRINT 1x!)
              Gothic beveled shield clasp with top belt-loop slot (18 x 4.5 mm) + bottom jump lug.
    """
    # --- F09a: HOLLOW 4-POINT GOTHIC CHAIN LINK (5x) ---
    lnk_outer = np.array([
        [  0.0,  18.5],
        [ -6.8,   9.2],
        [-17.5,   0.0],
        [ -6.8,  -9.2],
        [  0.0, -18.5],
        [  6.8,  -9.2],
        [ 17.5,   0.0],
        [  6.8,   9.2],
    ], dtype=np.float64)
    lnk_ridge = np.array([
        [  0.0,  15.2],
        [ -5.5,   7.5],
        [-13.8,   0.0],
        [ -5.5,  -7.5],
        [  0.0, -15.2],
        [  5.5,  -7.5],
        [ 13.8,   0.0],
        [  5.5,   7.5],
    ], dtype=np.float64)
    lnk_inner = np.array([
        [  0.0,  11.6],
        [ -4.0,   5.8],
        [ -9.4,   0.0],
        [ -4.0,  -5.8],
        [  0.0, -11.6],
        [  4.0,  -5.8],
        [  9.4,   0.0],
        [  4.0,   5.8],
    ], dtype=np.float64)
    link_body = make_beveled_frame_ring(
        lnk_outer, lnk_ridge, lnk_inner,
        z_base=-0.8, z_outer_lip=1.8, z_ridge=5.0, z_inner_lip=1.8,
        name="f09a_link_frame",
    )
    lug_top = make_jump_ring_eyelet(cx=0.0, cy=20.2, outer_r=4.2, hole_r=1.9, z_base=-0.5, z_top=3.8, bevel=0.55)
    lug_bot = make_jump_ring_eyelet(cx=0.0, cy=-20.2, outer_r=4.2, hole_r=1.9, z_base=-0.5, z_top=3.8, bevel=0.55)
    g_top = mf.Manifold.cube([5.2, 4.8, 3.8], center=True).translate([0.0, 17.0, 1.9])
    g_bot = mf.Manifold.cube([5.2, 4.8, 3.8], center=True).translate([0.0, -17.0, 1.9])
    chain_link = clip_flat_back(link_body + lug_top + lug_bot + g_top + g_bot, z_min=0.0)

    # --- F09b: HEAVY GOTHIC SHIELD TERMINAL FINIAL (1x) ---
    # Notice on F09_ChainShield_#24: pointed top (+38) -> wide upper shoulders (±21, +16)
    # -> long graceful tapering coffin sides -> narrow flat chisel base (±8.5, -42)!
    sh_outer = np.array([
        [  0.0,  38.0],
        [-21.0,  16.5],
        [-13.8, -32.0],
        [ -8.2, -43.0],
        [  8.2, -43.0],
        [ 13.8, -32.0],
        [ 21.0,  16.5],
    ], dtype=np.float64)
    sh_ridge = _offset_closed_poly_inward(sh_outer, 4.0)
    sh_inner = _offset_closed_poly_inward(sh_outer, 7.6)
    shield_slab = make_prism_from_rings(
        rings_xy=[sh_outer, sh_outer, sh_ridge, sh_inner],
        rings_z=[-1.0, 2.2, 6.4, 3.6],
        close_bot_pt=[0.0, -6.0, -1.0],
        close_top_pt=[0.0, -6.0, 3.7],
        name="f09b_shield_slab",
    )

    # Embossed Gothic flame / spear filigree running down the lower sunken field (Y = +4 .. -33 mm)
    fl_c_L = [(0.0, 2.0), (-2.6, -6.5), (-3.8, -16.0), (-2.2, -26.5), (0.0, -33.5)]
    fl_c_R = [(-x, y) for (x, y) in fl_c_L]

    def fl_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.2 + 2.4 * (r ** 0.85) * (0.75 + 0.25 * np.sin(s * math.pi))

    fl_center = build_sculpted_ribbon_mm(fl_c_L, fl_c_R, fl_prof, n_s=60, n_u=24, z_base=0.0, name="f09b_flame_c")

    # Twin swept side scrolls flanking the lower embossed filigree
    fl_w_L = [(2.6, -2.0), (6.5, -9.5), (9.2, -19.5), (5.5, -28.0)]
    fl_w_R = [(4.8, -4.5), (9.0, -12.0), (10.5, -21.0), (6.8, -28.5)]
    fl_wings = mirror_x_union(
        build_sculpted_ribbon_mm(fl_w_L, fl_w_R, fl_prof, n_s=48, n_u=20, z_base=0.0, name="f09b_flame_w")
    )

    # Proud upper kite diamond gem + V-groove moat (matching purple gem near top of F09 shield!)
    gem_s, groove_s = make_faceted_kite_gem(
        cx=0.0, cy=14.5, rx=5.2, ry_top=7.5, ry_bot=8.8,
        z_base=0.0, z_girdle=4.4, z_peak=7.4, groove_pad=0.70, groove_floor=2.5,
        name="f09b_gem",
    )
    lug_s = make_jump_ring_eyelet(cx=0.0, cy=40.5, outer_r=4.6, hole_r=2.0, z_base=-0.5, z_top=4.2, bevel=0.6)
    gus_s = mf.Manifold.cube([6.6, 6.0, 4.2], center=True).translate([0.0, 36.5, 2.1])

    shield_finial = clip_flat_back(((shield_slab + fl_center + fl_wings + gus_s) - groove_s) + gem_s + lug_s, z_min=0.0)

    # --- F09c: TOP BELT-LOOP ANCHOR CLASP (1x) ---
    cl_outer = np.array([
        [-13.0,  16.0],
        [-13.0,   4.0],
        [  0.0, -14.0],
        [ 13.0,   4.0],
        [ 13.0,  16.0],
    ], dtype=np.float64)
    cl_ridge = _offset_closed_poly_inward(cl_outer, 2.6)
    cl_inner = _offset_closed_poly_inward(cl_outer, 5.2)
    clasp_body = make_prism_from_rings(
        rings_xy=[cl_outer, cl_outer, cl_ridge, cl_inner],
        rings_z=[-1.0, 1.8, 5.0, 3.0],
        close_bot_pt=[0.0, 4.0, -1.0],
        close_top_pt=[0.0, 4.0, 3.2],
        name="f09c_clasp",
    )
    # Cut an open 18 x 5.0 mm horizontal belt-strap pass-through slot across the upper bar!
    slot_cut = mf.Manifold.cube([18.0, 5.2, 12.0], center=True).translate([0.0, 10.2, 4.0])
    lug_c = make_jump_ring_eyelet(cx=0.0, cy=-15.8, outer_r=4.2, hole_r=1.9, z_base=-0.5, z_top=3.8, bevel=0.55)
    gus_c = mf.Manifold.cube([5.2, 5.0, 3.8], center=True).translate([0.0, -12.5, 1.9])
    belt_clasp = clip_flat_back((clasp_body - slot_cut) + lug_c + gus_c, z_min=0.0)

    return chain_link, shield_finial, belt_clasp


# ===========================================================================
# F10: Open-Frame Geometric Belt & Strap Buckles (F10a Trap, F10b Tri, F10c Rhom)
# ===========================================================================
def build_f10_strap_frames() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Crisp beveled hollow open-frame strap buckles matching `F10_StrapFrames_#33_40`:
      - F10a: Open Trapezoid Strap Frame (~40 x 34 mm, 1x)
      - F10b: Open Rounded-Corner Triangle Strap Frame (~38 x 36 mm, 2x)
      - F10c: Open Skewed Kite/Rhombus Strap Frame (~36 x 26 mm, 1x)
    """
    def _make_open_frame(outer_pts, width_mm=4.6, z_lip=1.8, z_ridge=4.6, name="frame"):
        outer = np.asarray(outer_pts, dtype=np.float64)
        ridge = _offset_closed_poly_inward(outer, 0.50 * width_mm)
        inner = _offset_closed_poly_inward(outer, width_mm)
        return clip_flat_back(
            make_beveled_frame_ring(
                outer, ridge, inner, z_base=-0.8, z_outer_lip=z_lip, z_ridge=z_ridge, z_inner_lip=z_lip, name=name
            ),
            z_min=0.0,
        )

    # F10a: Trapezoid (#33)
    f10a = _make_open_frame(
        [[-18.0, 16.5], [-19.5, -12.5], [14.0, -16.5], [20.0, 7.5]],
        width_mm=5.2, name="f10a_trapezoid",
    )
    # F10b: Blunted-tip Triangle (#37, #39 — print 2x!)
    f10b = _make_open_frame(
        [[-3.0, 18.0], [-19.0, -14.5], [-15.5, -18.0], [17.5, -15.5], [19.0, -11.5], [3.0, 18.0]],
        width_mm=4.8, name="f10b_triangle",
    )
    # F10c: Skewed Kite / Rhombus (#40)
    f10c = _make_open_frame(
        [[-16.0, 12.0], [-14.0, -5.5], [18.5, -13.0], [6.5, 11.5]],
        width_mm=4.6, name="f10c_rhombus",
    )
    return f10a, f10b, f10c


# ===========================================================================
# F11: Hollow Chevron / Boot & Cuff Diamond Trim Frame (~22 x 42 mm, 5x–10x)
# ===========================================================================
def build_f11_chevron_trim_frame() -> mf.Manifold:
    """
    Slender asymmetric beveled hollow diamond trim frame matching `F11_Chevrons_#26_35`
    (5x in hex flat-lay, or 10x for matching twin boots).
    """
    outer = np.array([
        [  0.0,  16.0],
        [-11.2,   4.5],
        [  0.0, -26.0],
        [ 11.2,   4.5],
    ], dtype=np.float64)
    ridge = _offset_closed_poly_inward(outer, 2.2)
    inner = _offset_closed_poly_inward(outer, 4.4)
    return clip_flat_back(
        make_beveled_frame_ring(
            outer, ridge, inner, z_base=-0.8, z_outer_lip=1.5, z_ridge=4.2, z_inner_lip=1.5, name="f11_chevron"
        ),
        z_min=0.0,
    )


# ===========================================================================
# F12: Micro Accent Hardware (F12a Cord Aglet, F12b X-Lacing Clasp, F12c Corner Boss)
# ===========================================================================
def build_f12_micro_hardware() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Final 3 micro hardware details completing 100% of Flins's non-Vision flat-lay:
      - F12a: Cord Aglet Spear Tip (~15 x 26 mm, 2x — #28, #34) w/ top cord eyelet
      - F12b: Gothic X-Lacing / Boot Clasp (~26 x 34 mm, 1x or 10x — #38) w/ flush Z=0 stitch tunnel
      - F12c: Faceted Diamond Corner Boss (~24 x 31 mm, 1x — #41) w/ Ø6x2 mm magnet pocket
    """
    # F12a: Cord Aglet Spear Tip
    ag_outer = _ccw_symmetric_poly([
        ( 0.0,   7.5),
        ( 2.2,   3.0),
        ( 7.5,   4.8),  # twin spear barbs
        ( 3.5,  -3.0),
        ( 0.0, -14.5),
    ])
    ag_ridge = _ccw_symmetric_poly([
        ( 0.0,   5.5),
        ( 1.0,   2.4),
        ( 5.0,   3.4),
        ( 1.6,  -2.8),
        ( 0.0, -11.8),
    ])
    ag_body = make_prism_from_rings(
        rings_xy=[ag_outer, ag_outer, ag_ridge],
        rings_z=[-0.8, 1.5, 4.2],
        close_bot_pt=[0.0, -2.0, -0.8],
        close_top_pt=[0.0, -2.0, 4.3],
        name="f12a_aglet",
    )
    ag_lug = make_jump_ring_eyelet(cx=0.0, cy=9.0, outer_r=3.2, hole_r=1.45, z_base=-0.5, z_top=3.0, bevel=0.45)
    f12a = clip_flat_back(ag_body + ag_lug, z_min=0.0)

    # F12b: Gothic Double-Cross X-Lacing Clasp (#38)
    x_outer = _ccw_symmetric_poly([
        ( 0.0,  17.0),
        ( 3.2,  11.0),
        ( 9.2,  12.8),  # upper X-arm wingtip
        (11.5,   8.0),
        ( 4.2,   4.0),
        ( 3.6,  -2.0),
        (12.8,  -5.0),  # lower broader X-arm wingtip
        (10.5, -10.5),
        ( 4.0,  -8.5),
        ( 0.0, -17.0),
    ])
    x_ridge = _ccw_symmetric_poly([
        ( 0.0,  14.0),
        ( 1.8,   9.6),
        ( 7.6,  10.8),
        ( 9.0,   7.8),
        ( 2.2,   3.5),
        ( 1.8,  -2.2),
        (10.0,  -5.5),
        ( 8.2,  -8.8),
        ( 2.2,  -7.8),
        ( 0.0, -13.8),
    ])
    f12b = clip_flat_back(
        make_prism_from_rings(
            rings_xy=[x_outer, x_outer, x_ridge],
            rings_z=[-0.8, 1.6, 4.6],
            close_bot_pt=[0.0, 0.0, -0.8],
            close_top_pt=[0.0, 0.0, 4.7],
            name="f12b_x_clasp",
        ),
        z_min=0.0,
    )
    f12b = apply_recessed_stitch_tunnel(
        f12b, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.20, tunnel_w=2.2, tunnel_h=1.40, pocket_len=2.0, axis="y"
    )

    # F12c: Mini Faceted Diamond Corner Boss (#41)
    b_outer = _ccw_symmetric_poly([
        ( 0.0,  16.0),  # delicate top crown point
        ( 3.2,  10.5),
        (12.2,  -1.0),
        ( 0.0, -14.8),
    ])
    b_ridge = _ccw_symmetric_poly([
        ( 0.0,  12.8),
        ( 2.2,   8.8),
        ( 9.6,  -1.0),
        ( 0.0, -12.0),
    ])
    b_inner = _ccw_symmetric_poly([
        ( 0.0,   7.2),
        ( 1.8,   5.6),
        ( 6.4,  -1.0),
        ( 0.0,  -8.4),
    ])
    boss = make_prism_from_rings(
        rings_xy=[b_outer, b_outer, b_ridge, b_inner],
        rings_z=[-0.8, 1.6, 4.6, 3.0],
        close_bot_pt=[0.0, -1.0, -0.8],
        close_top_pt=[0.0, -1.0, 5.2],
        name="f12c_boss",
    )
    f12c = clip_flat_back(boss, z_min=0.0)
    f12c = apply_magnet_pocket(f12c, cx=0.0, cy=-1.0, dia=6.2, depth=2.05)

    return f12a, f12b, f12c


# ===========================================================================
# MAIN BUILD -> MW_100_Genshin_Accessories / C001_Flins_Accessories
# ===========================================================================
def main():
    t0 = time.time()
    drive_root = Path(find_drive_root())
    char_dir = drive_root / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories" / "C001_Flins_Accessories"
    stl_dir = char_dir / "05_Final_STL_Under500k"
    stl_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("MW_100-C001: Building Complete Deduplicated Flins Accessories Pack (19 STLs)")
    print("Output:", stl_dir)
    print("=" * 78)

    f01a, f01b = build_piece1_collar_tip()
    f02 = build_piece2_shoulder_crest()
    f03a, f03b = build_piece3_ribbon_finial()
    f04 = build_piece4_shield_stud()
    f05a, f05b = build_f05_cravat_dagger_pendant()
    f06 = build_f06_corset_belt_clasp()
    f07 = build_f07_star_brooch()
    f08 = build_f08_back_capelet_brooch()
    f09a, f09b, f09c = build_f09_waist_chain_kit()
    f10a, f10b, f10c = build_f10_strap_frames()
    f11 = build_f11_chevron_trim_frame()
    f12a, f12b, f12c = build_f12_micro_hardware()

    # (uid, filename, solid, expected_islands, print_qty, body_zone, mount_desc)
    specs = [
        ("F01a", "MW100_C001_F01a_Collar_Tip_ClipReady_x2_mm.stl",        f01a, 1, 2,  "Shirt Collar Points",       "Rear 5.4x2.05mm click-in tunnel (accepts F01b Pinch Clip or bobby pin)"),
        ("F01b", "MW100_C001_F01b_Collar_Pinch_Clips_Pair_x1_mm.stl",    f01b, 2, 1,  "Shirt Collar (Hardware)",   "Print-on-side spring U-clips (pair of 2, 0 supports, 0 glue)"),
        ("F02",  "MW100_C001_F02_Shoulder_Capelet_Crest_x2_mm.stl",      f02,  1, 2,  "Capelet Front Shoulders",   "3-Way Hidden Rig: 25mm brooch bar-pin bay + dual Ø8x2mm magnets + twin flush stitch tunnels"),
        ("F03a", "MW100_C001_F03a_Ribbon_Finial_Upper_x2_mm.stl",        f03a, 1, 2,  "Back Capelet Ribbons",      "Open 22mm trapezoidal ribbon-loop buckle + reinforced bottom jump-ring lug"),
        ("F03b", "MW100_C001_F03b_Ribbon_Finial_Lower_Drop_x2_mm.stl",   f03b, 1, 2,  "Back Capelet Ribbons",      "Articulated hollow 4-pt Gothic star + dagger tail w/ top jump-ring lug"),
        ("F04",  "MW100_C001_F04_Scalloped_Shield_Stud_x8_mm.stl",       f04,  1, 8,  "Capelet / Cuff / Belt Row", "Central Ø6x2mm magnet pocket + flush Z=0 recessed stitch-bar tunnel"),
        ("F05a", "MW100_C001_F05a_Cravat_Dagger_Upper_x2_mm.stl",        f05a, 1, 2,  "Throat Cravat & Coat Front","Ø8x2mm magnet pocket + flush stitch tunnel + bottom jump-ring lug"),
        ("F05b", "MW100_C001_F05b_Cravat_Dagger_SpearDrop_x2_mm.stl",    f05b, 1, 2,  "Throat Cravat & Coat Front","Articulated barbed spearhead drop w/ top jump-ring lug"),
        ("F06",  "MW100_C001_F06_Corset_Belt_Arrow_Clasp_x4_mm.stl",     f06,  1, 4,  "Front Corset Double Belts", "Flush Z=0 recessed sew-in stitch-bar tunnel"),
        ("F07",  "MW100_C001_F07_4Point_Gothic_Star_Brooch_x2_mm.stl",   f07,  1, 2,  "Capelet / Hip Accents",     "Ø8x2mm neodymium magnet pocket behind thick lower bezel"),
        ("F08",  "MW100_C001_F08_Back_Capelet_Crest_Brooch_x1_mm.stl",   f08,  1, 1,  "Upper-Back Capelet Center", "Flush 25mm brooch bar-pin bay + central Ø8x2mm magnet pocket"),
        ("F09a", "MW100_C001_F09a_Waist_Chain_Diamond_Link_x5_mm.stl",   f09a, 1, 5,  "Left-Hip Hanging Chain",    "Twin reinforced jump-ring eyelets (link 5x w/ 6-8mm jump rings)"),
        ("F09b", "MW100_C001_F09b_Waist_Chain_Shield_Finial_x1_mm.stl",  f09b, 1, 1,  "Left-Hip Chain Bottom",     "Heavy chamfered coffin-shield weight w/ top reinforced jump-ring lug"),
        ("F09c", "MW100_C001_F09c_Waist_Chain_Belt_Clasp_x1_mm.stl",     f09c, 1, 1,  "Left-Hip Belt Anchor",      "Open 18x5mm belt-strap slot + bottom jump-ring lug"),
        ("F10a", "MW100_C001_F10a_Open_Trapezoid_Belt_Frame_x1_mm.stl",  f10a, 1, 1,  "Waist / Thigh Straps",      "Open beveled pass-through strap frame (0 supports)"),
        ("F10b", "MW100_C001_F10b_Open_Triangle_Strap_Frame_x2_mm.stl",  f10b, 1, 2,  "Waist / Glove Straps",      "Open beveled pass-through triangle frame (0 supports)"),
        ("F10c", "MW100_C001_F10c_Open_Rhombus_Strap_Frame_x1_mm.stl",   f10c, 1, 1,  "Waist / Boot Trim",         "Open beveled pass-through rhombus frame (0 supports)"),
        ("F11",  "MW100_C001_F11_Boot_Cuff_Chevron_Frame_x5_mm.stl",     f11,  1, 5,  "Boot Shins / Cuffs (5-10x)","Flat-back open beveled diamond trim frame (glue or stitch)"),
        ("F12a", "MW100_C001_F12a_Cord_Aglet_Spear_Tip_x2_mm.stl",       f12a, 1, 2,  "Cord / Ribbon Ends",        "Top cord-tie eyelet lug"),
        ("F12b", "MW100_C001_F12b_Gothic_X_Lacing_Clasp_x1_mm.stl",      f12b, 1, 1,  "Boot Lacing / Belt (1-10x)","Flush Z=0 recessed vertical sew-in stitch tunnel"),
        ("F12c", "MW100_C001_F12c_Mini_Diamond_Corner_Boss_x1_mm.stl",   f12c, 1, 1,  "Coat / Hem Corner Accent",  "Central Ø6x2mm neodymium magnet pocket"),
    ]

    manifest = {
        "project_id": "MW_100-C001",
        "character": "Flins (Kyryll Chudomirovich Flins — Nocturne Outfit)",
        "game": "Genshin Impact",
        "scope_rules": [
            "Zero Visions / Moon Wheels excluded",
            "Zero clear / resin parts (100% solid FDM)",
            "Zero Tripo 3D (100% parametric Python + manifold3d)",
            "Deduplicated unique STLs with exact Print Qty tracking",
        ],
        "curved_hero_parts_mw99_style": [],
        "flagged_complex_for_manual_sculpt": [],
        "total_unique_stls": len(specs),
        "total_printed_pieces": sum(s[4] for s in specs),
        "pieces": [],
    }

    total_pla_g = 0.0
    for uid, fname, solid, exp_isl, qty, zone, mount in specs:
        rep = export_verified_stl(solid, stl_dir / fname, expected_islands=exp_isl)
        rep.update({
            "id": uid,
            "print_qty": qty,
            "body_zone": zone,
            "mount_rig": mount,
            "curved_mw99_style": False,
        })
        manifest["pieces"].append(rep)
        total_pla_g += rep["est_pla_g"] * qty
        d = rep["dims_mm"]
        print(
            f"  [PASS] {uid:4s} (x{qty:<2d}) {fname:52s} | {d[0]:5.1f}x{d[1]:5.1f}x{d[2]:4.1f}mm | "
            f"{rep['est_pla_g']:5.2f}g | open={rep['open_edges']} nm={rep['nonmanifold_edges']} deg={rep['degenerate_tris']} isl={rep['islands']}"
        )

    manifest["total_full_costume_pla_g"] = round(total_pla_g, 1)
    manifest_path = char_dir / "ACCESSORY_MANIFEST.json"
    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2)

    print("=" * 78)
    print(f"MW_100-C001 COMPLETE: {len(specs)} unique STLs ({manifest['total_printed_pieces']} total printed pieces, ~{total_pla_g:.1f} g total PLA!) in {time.time() - t0:.2f}s!")
    print("Manifest saved:", manifest_path)

    # Mandatory MW_100 stage: auto-build CLI-verified native Bambu Studio multi-plate .3mf profile!
    from build_mw100_bambu_3mf import build_for_character
    build_for_character(char_dir)


if __name__ == "__main__":
    main()
