#!/usr/bin/env python3
"""
Flins (Genshin Impact — "Nocturne") Solid-Print Cosplay Accessories Pilot Builder
=================================================================================
Builds 4 iconic, 100% solid FDM-printable Flins accessories (zero Visions, zero
clear/resin parts!) directly calibrated to DokiDoki-SR's unobstructed flat-lay
reference pack using `genshin_hardware_primitives.py` + `manifold3d`:

  1. `01a_Flins_Collar_Tip_ClipAndMagnet_mm.stl`  (2x L/R symmetric, ~36 x 27 mm)
     + `01b_Flins_Collar_Pinch_Clip_2x_mm.stl`    (flat print-on-side spring U-clips!)
  2. `02_Flins_Shoulder_Capelet_Crest_mm.stl`     (2x symmetric, ~92 x 58 mm)
     - Built-in 3-way hidden rear rig: 25 mm brooch pin bay + dual Ø8x2 magnet pockets + stitch tunnels
  3. `03a_Flins_Ribbon_Finial_Upper_mm.stl`       (2x, ~66 x 34 mm — open 22 mm ribbon slot + jump lug)
     + `03b_Flins_Ribbon_Finial_Lower_Drop_mm.stl`(2x, ~50 x 28 mm — hollow 4-pt star spearhead drop)
  4. `04_Flins_Scalloped_Shield_Stud_mm.stl`      (8x repeat, ~30 x 27 mm)
     - Built-in Ø6x2 mm magnet pocket + flush Z=0 recessed sew-in stitch-bar tunnel

Every exported STL is strictly audited for:
  `open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`,
  `flipped_edges == 0`, dead-flat `Z = 0` back, and exact island count.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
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


def _ccw_symmetric_poly(right_pts_top_to_bot: list[tuple[float, float]]) -> np.ndarray:
    """
    Build a strictly CCW closed 2D polygon symmetric across X=0 from a list of
    points starting on X=0 at the top, sweeping down the +X side, and ending on
    X=0 at the bottom.
    """
    pts = []
    # Top centerline -> +X side -> bottom centerline gives CW, so walk top -> -X -> bottom -> +X for CCW!
    top = right_pts_top_to_bot[0]
    bot = right_pts_top_to_bot[-1]
    mid = right_pts_top_to_bot[1:-1]
    pts.append((0.0, top[1]))
    for x, y in mid:
        pts.append((-abs(x), y))
    pts.append((0.0, bot[1]))
    for x, y in reversed(mid):
        pts.append((abs(x), y))
    return np.asarray(pts, dtype=np.float64)


# ===========================================================================
# PIECE 1: Flins 3-Pronged Gothic Collar Tip (~36 x 27 mm, 2x)
# ===========================================================================
def build_piece1_collar_tip() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Sharp 3-pronged Gothic spearhead collar tip matching `1A_CollarTip_Closeup`
    with:
      - Wide faceted triangular shield body + crisp stepped recessed inner chevron
      - Raised central spine ridge flowing seamlessly up into the flared fleur/T-hilt finial
      - Dead-flat `Z = 0` back featuring a hidden click-in collar-clip tunnel (`6.6 x 2.3 mm`)
        compatible with our companion flat-printed Spring Pinch Clip (or bobby pin!)
    """
    # 1. Outer triangular shield body (beveled perimeter + recessed inner valley)
    outer_shield = _ccw_symmetric_poly([
        (0.0,  2.2),   # upper notch center
        (4.2,  1.2),   # concave shoulder valley
        (13.5, 4.4),   # sharp upper-outer barb tip
        (8.8, -5.8),   # lower flank midpoint
        (0.0, -17.5),  # razor lower collar point
    ])
    ridge_shield = _ccw_symmetric_poly([
        (0.0,  1.2),
        (3.8,  0.4),
        (11.3, 3.0),
        (7.2, -5.4),
        (0.0, -14.8),
    ])
    inner_recess = _ccw_symmetric_poly([
        (0.0,  0.0),
        (3.0, -0.5),
        (8.4,  1.2),
        (5.1, -5.2),
        (0.0, -11.4),
    ])
    inner_core = _ccw_symmetric_poly([
        (0.0, -1.2),
        (2.0, -1.5),
        (5.5, -0.2),
        (3.2, -5.0),
        (0.0, -8.5),
    ])

    shield = make_prism_from_rings(
        rings_xy=[outer_shield, outer_shield, ridge_shield, inner_recess, inner_core],
        rings_z=[-1.0, 1.8, 4.4, 2.9, 3.3],
        close_bot_pt=[0.0, -5.0, -1.0],
        close_top_pt=[0.0, -4.5, 3.8],
        name="collar_shield",
    )

    # 2. Central raised beveled lance spine + upper flared Gothic fleur-pommel finial
    #    Tightened stalk proportion (+15.8 mm) matching `1A_CollarTip_Closeup` to the mm!
    spine_L = [
        ( 0.0, -16.8),
        (-2.4,  -9.5),
        (-3.6,  -2.2),
        (-2.2,   2.6),
        (-1.4,   6.8),
        (-1.6,  10.4),
        (-3.6,  13.2),  # flared fleur-hilt side wing
        (-1.8,  14.4),
        ( 0.0,  15.8),  # crisp top pommel point
    ]
    spine_R = [(-x, y) for (x, y) in spine_L]

    def spine_profile(s, u, w):
        # Sharp triangular/peaked metallic keel ridge along u=0.5
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        base_h = 2.0 + 1.1 * (1.0 - smoothstep(0.45, 0.85, s))
        peak_add = 2.4 * (1.0 - 0.30 * smoothstep(0.42, 0.90, s))
        tip_taper = smoothstep(0.0, 0.06, s) * (1.0 - 0.35 * smoothstep(0.92, 1.0, s))
        return base_h + peak_add * (ridge ** 0.85) * tip_taper

    spine = build_sculpted_ribbon_mm(
        spine_L, spine_R, spine_profile, n_s=90, n_u=32, z_base=-1.0, min_tip_w_mm=0.65, name="collar_spine"
    )

    # Small side bevel guards flanking the upper notch base (seen clearly in 1A closeup!)
    guard_r_L = [(1.2, 0.8), (3.8, 1.4), (7.6, 2.5)]
    guard_r_R = [(1.2, -1.6), (4.4, -1.2), (8.2, 0.5)]

    def guard_prof(s, u, w):
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 2.6 + 1.9 * (ridge ** 0.9) * (1.0 - 0.35 * s)

    guard_r = build_sculpted_ribbon_mm(
        guard_r_L, guard_r_R, guard_prof, n_s=40, n_u=24, z_base=-1.0, name="collar_guard_r"
    )
    guards = mirror_x_union(guard_r)

    body = clip_flat_back(shield + spine + guards, z_min=0.0)

    # 3. Rear Mount Rig:
    #    - Hidden click-in clip tunnel centered cleanly inside the widest, thickest upper-middle
    #      region of the triangular shield (Y = -6.8 .. +1.7 mm; width 5.4 mm inside 15-27 mm shield;
    #      z_floor=1.10, tang_h=2.05 -> roof peaks at Z=3.15 mm well under 4.6-5.4 mm ridge!).
    body_mounted = apply_click_in_clip_slot(
        body,
        cx=0.0,
        cy=-6.8,
        tang_w=5.4,
        tang_h=2.05,
        slot_depth_y=8.5,
        z_floor=1.10,
        open_dir="+y",
    )

    # Companion paired flat-printed Spring Collar Pinch Clips (2x on one mini plate)
    c1 = build_click_in_collar_pinch_clip(tang_w=5.0, tang_thick=1.75, tang_len=8.2, total_len=19.5, fabric_gap=1.45)
    c2 = c1.translate([0.0, 9.5, 0.0])
    clips_pair = c1 + c2
    return body_mounted, clips_pair


# ===========================================================================
# PIECE 2: Flins Ornate Shoulder / Capelet Horned Crest (~92 x 58 mm, 2x)
# ===========================================================================
def build_piece2_shoulder_crest() -> mf.Manifold:
    """
    Faithful Gothic layered crest matching `2_Shoulder_Plaque_#14` (upright in flat-lay):
      1. Top hollow inverted-V Gothic spear spire frame (open triangular window!)
      2. Twin diagonal swept battle-horns flaring to X = ±29 mm
      3. Proud sculpted Gothic arched bat-wing brow bridge + twin top curling ram-horn scrolls
      4. Concave swept lower heraldic shield wings flaring to X = ±25 mm -> sharp spear tip Y = -46 mm
      5. Proud central sculpted lance-sword ridge + sunken recessed lower diamond window frame
      6. Built-in 3-Way Hidden Rear Mount Rig on dead-flat Z=0 back:
         - Horizontal 26.5 mm brooch bar-pin flush bay (fits standard 25 mm metal brooch pin)
         - Dual Ø8.2 x 2.15 mm neodymium magnet pockets (top brow + lower lance = zero twist!)
         - Twin recessed Z=0 sew-in stitch-bar tunnels on the left & right lower wing cheeks
    """
    parts = []

    # 1. Top Open-Frame Gothic Spire Crown (Y = +16 .. +46 mm, open triangle window inside!)
    spire_outer = np.array([
        [0.0,  46.0],
        [-12.8, 17.0],
        [0.0,  19.5],
        [12.8, 17.0],
    ], dtype=np.float64)
    spire_ridge = np.array([
        [0.0,  42.2],
        [-10.2, 18.8],
        [0.0,  21.0],
        [10.2, 18.8],
    ], dtype=np.float64)
    spire_inner = np.array([
        [0.0,  37.8],
        [-6.6, 21.8],
        [0.0,  23.2],
        [6.6,  21.8],
    ], dtype=np.float64)
    parts.append(
        make_beveled_frame_ring(
            spire_outer, spire_ridge, spire_inner,
            z_base=-1.0, z_outer_lip=1.8, z_ridge=5.4, z_inner_lip=1.6,
            name="crest_top_spire",
        )
    )

    # 2. Twin Outward Swept Diagonal Battle Horns (X = ±8 -> ±29 mm, Y = +14 -> +30 mm)
    horn_L = [
        ( 6.0, 19.5),
        (13.5, 22.8),
        (21.5, 26.5),
        (29.0, 30.2),
    ]
    horn_R = [
        ( 8.5, 13.0),
        (16.0, 17.5),
        (22.8, 22.8),
        (29.0, 30.2),
    ]

    def horn_prof(s, u, w):
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 1.8 + 3.8 * (ridge ** 0.85) * (1.0 - 0.35 * s)

    horn_r = build_sculpted_ribbon_mm(horn_L, horn_R, horn_prof, n_s=64, n_u=28, z_base=-1.0, min_tip_w_mm=0.75, name="horn_r")
    parts.append(mirror_x_union(horn_r))

    # 3. Main Sweeping Lower Heraldic Shield & Concave Waist Flanks (Y = -46 .. +20 mm)
    shield_outer = _ccw_symmetric_poly([
        ( 0.0,  23.0),
        (14.5,  19.0),
        (15.2,  10.5),
        (11.4,   2.5),  # graceful concave waist pinch
        (16.5,  -6.5),
        (25.2, -16.5),  # bold swept lower heraldic wing tips
        (15.0, -25.5),
        ( 0.0, -46.0),  # razor bottom spear point
    ])
    shield_ridge = _ccw_symmetric_poly([
        ( 0.0,  20.5),
        (12.2,  16.8),
        (12.8,   9.5),
        ( 9.4,   2.5),
        (13.6,  -6.2),
        (21.0, -15.6),
        (12.5, -24.2),
        ( 0.0, -41.5),
    ])
    shield_inner = _ccw_symmetric_poly([
        ( 0.0,  17.5),
        ( 9.5,  14.0),
        ( 9.6,   8.2),
        ( 6.8,   2.2),
        (10.0,  -5.8),
        (15.2, -14.5),
        ( 9.2, -22.2),
        ( 0.0, -35.8),
    ])
    shield_base = make_prism_from_rings(
        rings_xy=[shield_outer, shield_outer, shield_ridge, shield_inner],
        rings_z=[-1.0, 2.0, 5.8, 3.6],
        close_bot_pt=[0.0, -8.0, -1.0],
        close_top_pt=[0.0, -8.0, 3.55],
        name="crest_shield_body",
    )
    parts.append(shield_base)

    # 4. Proud Sculpted Gothic Arched Bat-Wing Brow Bridge (sweeps across upper chest of plaque!)
    brow_L = [
        (-0.20, 24.5),
        ( 6.0, 24.0),
        (12.5, 21.8),
        (18.5, 16.5),
        (23.2,  7.8),  # sharper downward hooked outer brow claw matching reference!
    ]
    brow_R = [
        (-0.20, 15.5),
        ( 4.8, 16.5),
        ( 9.8, 15.0),
        (14.5, 10.6),
        (23.2,  7.8),
    ]

    def brow_prof(s, u, w):
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        arch = 1.0 - 0.25 * smoothstep(0.6, 1.0, s)
        return 3.0 + 4.4 * (ridge ** 0.8) * arch

    brow_r = build_sculpted_ribbon_mm(brow_L, brow_R, brow_prof, n_s=72, n_u=32, z_base=-1.0, min_tip_w_mm=0.8, name="brow_r")
    parts.append(mirror_x_union(brow_r))

    # Twin top curling ram-horn crown volutes right above the brow center (Y = +22 .. +28.5 mm)
    curl_L = [
        (-0.20, 24.8),
        ( 3.2, 28.4),
        ( 7.6, 28.6),
        (10.6, 25.8),
        ( 9.0, 22.8),
    ]
    curl_R = [
        (-0.20, 21.8),
        ( 2.8, 25.2),
        ( 6.4, 25.6),
        ( 8.2, 24.2),
        ( 8.2, 22.5),
    ]

    def curl_prof(s, u, w):
        dome = np.sin(u * math.pi)
        return 3.8 + 3.4 * (dome ** 0.75) * (1.0 - 0.25 * s)

    curl_r = build_sculpted_ribbon_mm(curl_L, curl_R, curl_prof, n_s=48, n_u=24, z_base=-1.0, name="curl_r")
    parts.append(mirror_x_union(curl_r))

    # 5. Sweeping Twin Inner Wing Ribs descending along the waist to flared claw tips
    rib_L = [
        ( 4.0,  16.0),
        ( 6.5,   6.0),
        (10.5,  -4.5),
        (17.5, -14.8),
        (11.0, -21.5),
    ]
    rib_R = [
        ( 1.2,  14.0),
        ( 2.8,   5.5),
        ( 6.0,  -4.2),
        (11.8, -14.2),
        ( 8.8, -19.8),
    ]

    def rib_prof(s, u, w):
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.0 + 3.8 * (ridge ** 0.85) * (0.85 + 0.15 * np.sin(s * math.pi))

    rib_r = build_sculpted_ribbon_mm(rib_L, rib_R, rib_prof, n_s=64, n_u=28, z_base=-1.0, name="inner_rib_r")
    parts.append(mirror_x_union(rib_r))

    # 6. Central Sculpted Gothic Lance / Sword-Hilt Spine (Y = -20.2 .. +19.5 mm)
    lance_L = [
        ( 0.0,  19.5),
        (-3.6,  12.5),
        (-2.2,   4.0),
        (-2.4,  -6.5),
        (-5.8, -12.0),  # ornate sword cross-guard wings!
        (-2.2, -15.0),
        ( 0.0, -20.2),
    ]
    lance_R = [(-x, y) for (x, y) in lance_L]

    def lance_prof(s, u, w):
        ridge = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.1 + 4.7 * (ridge ** 0.8) * (1.0 - 0.25 * smoothstep(0.82, 1.0, s))

    parts.append(
        build_sculpted_ribbon_mm(lance_L, lance_R, lance_prof, n_s=80, n_u=32, z_base=-1.0, min_tip_w_mm=0.7, name="central_lance")
    )

    body = union_all(parts)

    # 7. Crisp Sunken Recessed Gothic Diamond Jewel Window at Lower Tip (Y = -20.6 .. -37.2 mm)
    #    Matches the dark recessed diamond accent framed inside the bright lower V-spear tip!
    cut_outer = np.array([
        [0.0, -20.6],
        [-6.4, -27.6],
        [0.0, -37.2],
        [6.4, -27.6],
    ], dtype=np.float64)
    cut_floor = np.array([
        [0.0, -22.4],
        [-4.5, -27.6],
        [0.0, -35.0],
        [4.5, -27.6],
    ], dtype=np.float64)
    diamond_recess_cutter = make_prism_from_rings(
        rings_xy=[cut_floor, cut_outer, cut_outer],
        rings_z=[2.1, 6.0, 9.0],
        close_bot_pt=[0.0, -27.6, 2.1],
        close_top_pt=[0.0, -27.6, 9.0],
        name="lower_diamond_recess",
    )
    body = body - diamond_recess_cutter

    # Add a crisp raised faceted diamond center jewel right inside that recessed lower window
    lower_gem, lower_groove = make_faceted_kite_gem(
        cx=0.0, cy=-27.6, rx=3.3, ry_top=4.6, ry_bot=5.4,
        z_base=0.0, z_girdle=3.4, z_peak=5.6, groove_pad=0.55, groove_floor=2.0,
        name="crest_lower_gem",
    )
    body = (body - lower_groove) + lower_gem

    # Dead-flat Z=0 build plate clip
    body = clip_flat_back(body, z_min=0.0)

    # 8. Standardized 3-Way Hidden Rear Cosplay Mount Rig (ZERO front marks, ZERO supports!)
    #    a) Flush horizontal 26.5 mm metal brooch bar-pin channel at Y = -6.0 (depth 1.8 mm; front >= 5.0 mm)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-6.0, length=26.5, width=5.6, depth=1.80, angle_deg=0.0)
    #    b) Dual flush Ø8.2 x 2.15 mm neodymium magnet pockets (top brow Y=+16.5 & lower body Y=-15.5)
    body = apply_magnet_pocket(body, cx=0.0, cy=16.5, dia=8.2, depth=2.15)
    body = apply_magnet_pocket(body, cx=0.0, cy=-15.5, dia=8.2, depth=2.15)
    #    c) Twin recessed Z=0 sew-in stitch-bar tunnels under the thick lower wing bevels (X=±13.5, Y=-14.5)
    body = apply_recessed_stitch_tunnel(
        body, cx=13.5, cy=-14.5, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.6, axis="y"
    )
    body = apply_recessed_stitch_tunnel(
        body, cx=-13.5, cy=-14.5, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.6, axis="y"
    )
    return body


# ===========================================================================
# PIECE 3: Flins Capelet Back-Ribbon Weighted Finial (Upper 3A + Lower Drop 3B)
# ===========================================================================
def build_piece3_ribbon_finial() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Two-part articulated capelet ribbon-end weight matching `3A_RibbonFinial_Upright`
    & `3B_RibbonFinial_HexRot` (100% flat face-UP prints, 0 supports!):
      - Part 3A (Upper ~66 x 34 mm):
          * Top open beveled trapezoidal ribbon-loop buckle (22 x 6.5 mm clear strap window!)
          * Bold chamfered Gothic coffin-shield frame + sunken inner panel
          * Raised Gothic flame/fleur crest relief inside upper panel
          * Proud solid 4-facet kite diamond gem + V-groove border at lower center
          * Reinforced bottom jump-ring eyelet (Ø3.7 mm hole, >= 2.1 mm wall)
      - Part 3B (Lower Drop ~50 x 28 mm):
          * Top reinforced jump-ring eyelet linking cleanly to 3A via standard 6-8 mm jump ring
          * Crisp 4-point concave-sided Gothic hollow star/diamond bevel frame
          * Faceted elongated dagger-tip finial tail dropping straight down
    """
    # --- PART 3A: UPPER STRAP-END HOUSING ---
    # 1. Top Trapezoidal Open Ribbon-Slot Frame (Y = +18 .. +34 mm)
    loop_outer = np.array([
        [-11.5, 34.0],
        [-17.2, 26.5],
        [-11.2, 18.0],
        [ 11.2, 18.0],
        [ 17.2, 26.5],
        [ 11.5, 34.0],
    ], dtype=np.float64)
    loop_ridge = np.array([
        [-10.6, 32.3],
        [-15.2, 26.5],
        [-10.2, 19.6],
        [ 10.2, 19.6],
        [ 15.2, 26.5],
        [ 10.6, 32.3],
    ], dtype=np.float64)
    loop_inner = np.array([
        [-9.2, 30.2],
        [-12.4, 26.5],
        [-9.0, 21.8],
        [ 9.0, 21.8],
        [12.4, 26.5],
        [ 9.2, 30.2],
    ], dtype=np.float64)
    ribbon_loop = make_beveled_frame_ring(
        loop_outer, loop_ridge, loop_inner,
        z_base=-1.0, z_outer_lip=1.8, z_ridge=4.6, z_inner_lip=1.8,
        name="finial_ribbon_loop",
    )

    # 2. Main Faceted Coffin / Kite Shield Frame (Y = -27.5 .. +21.5 mm)
    body_outer = np.array([
        [-10.8,  21.5],
        [-16.8,  -6.5],
        [  0.0, -27.5],
        [ 16.8,  -6.5],
        [ 10.8,  21.5],
    ], dtype=np.float64)
    body_ridge = np.array([
        [ -8.2,  18.8],
        [-13.4,  -5.6],
        [  0.0, -23.2],
        [ 13.4,  -5.6],
        [  8.2,  18.8],
    ], dtype=np.float64)
    body_inner = np.array([
        [ -5.8,  16.0],
        [-10.0,  -4.8],
        [  0.0, -18.8],
        [ 10.0,  -4.8],
        [  5.8,  16.0],
    ], dtype=np.float64)
    coffin_shield = make_prism_from_rings(
        rings_xy=[body_outer, body_outer, body_ridge, body_inner],
        rings_z=[-1.0, 2.0, 5.5, 3.1],
        close_bot_pt=[0.0, -2.0, -1.0],
        close_top_pt=[0.0, -1.5, 3.2],
        name="finial_coffin_shield",
    )

    # 3. Inner Embossed Gothic Flame / Crown Filigree inside upper panel (Y = +1 .. +15 mm)
    flame_c_L = [(0.0, 15.2), (-2.0, 9.5), (-3.2, 4.5), (-1.4, 0.5)]
    flame_c_R = [(-x, y) for (x, y) in flame_c_L]

    def flame_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.0 + 2.0 * (r ** 0.85) * (0.65 + 0.35 * np.sin(s * math.pi))

    flame_center = build_sculpted_ribbon_mm(flame_c_L, flame_c_R, flame_prof, n_s=44, n_u=24, z_base=0.0, name="flame_c")

    wing_L = [(2.2, 1.5), (5.5, 6.2), (7.6, 12.2)]
    wing_R = [(4.2, 0.2), (7.4, 4.6), (7.6, 12.2)]
    flame_wings = mirror_x_union(
        build_sculpted_ribbon_mm(wing_L, wing_R, flame_prof, n_s=36, n_u=20, z_base=0.0, name="flame_w")
    )

    # 4. Lower-Center Proud 4-Facet Solid Kite Diamond Gem + crisp V-groove border
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=-6.8, rx=4.7, ry_top=6.6, ry_bot=7.8,
        z_base=0.0, z_girdle=4.0, z_peak=6.6, groove_pad=0.65, groove_floor=2.2,
        name="finial_gem",
    )

    # 5. Lower Reinforced Jump-Ring Clevis Lug (centered at Y = -29.2 mm so it merges solidly!)
    lug_bot = make_jump_ring_eyelet(cx=0.0, cy=-29.0, outer_r=4.2, hole_r=1.85, z_base=-0.5, z_top=3.6, bevel=0.55)
    # Collar gusset bridging lug into lower point seamlessly
    gusset = mf.Manifold.cube([5.8, 5.5, 3.6], center=True).translate([0.0, -25.2, 1.8])

    upper_3a = ((ribbon_loop + coffin_shield + flame_center + flame_wings + gusset) - groove) + gem + lug_bot
    upper_3a = clip_flat_back(upper_3a, z_min=0.0)

    # --- PART 3B: LOWER ARTICULATED 4-POINT HOLLOW STAR-SPEAR DROP ---
    # 1. Top reinforced jump-ring eyelet (Y = +21.5 mm)
    lug_top = make_jump_ring_eyelet(cx=0.0, cy=21.5, outer_r=4.0, hole_r=1.85, z_base=-0.5, z_top=3.6, bevel=0.55)

    # 2. Concave-sided 4-Point Hollow Gothic Star / Kite Frame (Y = -11 .. +19 mm, X = ±14.5 mm)
    #    8 vertices CCW: Top -> upper-left concave waist -> Left tip -> lower-left concave -> Bot -> ...
    star_outer = np.array([
        [  0.0,  19.2],
        [ -5.8,   9.6],
        [-14.5,   4.2],
        [ -5.4,  -1.8],
        [  0.0, -11.5],
        [  5.4,  -1.8],
        [ 14.5,   4.2],
        [  5.8,   9.6],
    ], dtype=np.float64)
    star_ridge = np.array([
        [  0.0,  16.0],
        [ -4.8,   8.3],
        [-11.2,   4.2],
        [ -4.5,  -0.6],
        [  0.0,  -8.4],
        [  4.5,  -0.6],
        [ 11.2,   4.2],
        [  4.8,   8.3],
    ], dtype=np.float64)
    star_inner = np.array([
        [  0.0,  12.4],
        [ -3.4,   7.0],
        [ -7.2,   4.2],
        [ -3.2,   0.7],
        [  0.0,  -5.0],
        [  3.2,   0.7],
        [  7.2,   4.2],
        [  3.4,   7.0],
    ], dtype=np.float64)
    star_frame = make_beveled_frame_ring(
        star_outer, star_ridge, star_inner,
        z_base=-1.0, z_outer_lip=1.6, z_ridge=4.9, z_inner_lip=1.6,
        name="drop_star_frame",
    )

    # 3. Lower Faceted Dagger Finial Tail (Y = -8.5 down to -26.5 mm)
    tail_outer = np.array([
        [ 0.0,  -7.5],
        [-2.7, -11.5],
        [-2.1, -22.5],
        [ 0.0, -26.8],
        [ 2.1, -22.5],
        [ 2.7, -11.5],
    ], dtype=np.float64)
    tail_ridge = np.array([
        [ 0.0,  -9.0],
        [-0.5, -12.0],
        [-0.4, -22.0],
        [ 0.0, -25.2],
        [ 0.4, -22.0],
        [ 0.5, -12.0],
    ], dtype=np.float64)
    dagger_tail = make_prism_from_rings(
        rings_xy=[tail_outer, tail_outer, tail_ridge],
        rings_z=[-1.0, 2.0, 5.1],
        close_bot_pt=[0.0, -17.0, -1.0],
        close_top_pt=[0.0, -17.0, 5.1],
        name="drop_dagger_tail",
    )

    # Small gusset joining top eyelet cleanly to upper star point
    top_gusset = mf.Manifold.cube([4.4, 5.0, 3.6], center=True).translate([0.0, 18.0, 1.8])
    lower_3b = clip_flat_back(lug_top + top_gusset + star_frame + dagger_tail, z_min=0.0)

    return upper_3a, lower_3b


# ===========================================================================
# PIECE 4: Flins Scalloped Shield Trim Stud (~30 x 27 mm, 8x repeat)
# ===========================================================================
def build_piece4_shield_stud() -> mf.Manifold:
    """
    Heraldic scalloped Gothic shield trim stud matching `4_ShieldStud_#13_#6` (`8x` repeat):
      - Faceted crown peak + concave upper cheek sweeps -> sharp lateral wing tips (±13.5 mm)
        -> bold 42-degree faceted V-shield lower bevels
      - Wide gleaming chamfered outer frame + stepped sunken inner dark recess
      - Proud 4-facet solid diamond jewel + V-groove border at center
      - Hidden Dead-Flat `Z = 0` Dual Rear Mount Rig:
          * Central Ø6.2 x 2.1 mm neodymium magnet pocket
          * Flush Z=0 recessed sew-in stitch-bar tunnel at lower shield cheek (zero supports!)
    """
    outer = _ccw_symmetric_poly([
        ( 0.0,  15.2),  # top crown peak
        ( 5.4,  12.0),  # upper shoulder bevel corner
        ( 6.2,   4.6),  # tighter concave gothic cheek pinch matching #13 / #6
        (14.2,  -2.2),  # sharper flared lateral wing tip
        ( 7.6,  -8.8),  # crisp lower flank
        ( 0.0, -15.2),  # razor lower shield point
    ])
    ridge = _ccw_symmetric_poly([
        ( 0.0,  12.4),
        ( 4.3,   9.8),
        ( 4.9,   4.1),
        (11.0,  -1.6),
        ( 5.8,  -7.2),
        ( 0.0, -12.0),
    ])
    inner = _ccw_symmetric_poly([
        ( 0.0,   9.2),
        ( 3.2,   7.2),
        ( 3.8,   3.1),
        ( 7.4,  -1.0),
        ( 4.0,  -5.2),
        ( 0.0,  -8.8),
    ])
    shield = make_prism_from_rings(
        rings_xy=[outer, outer, ridge, inner],
        rings_z=[-1.0, 1.8, 4.9, 3.0],
        close_bot_pt=[0.0, 0.0, -1.0],
        close_top_pt=[0.0, 0.5, 3.1],
        name="stud_shield",
    )

    # Raised crown accent bar at very top edge (seen clearly on #13 / #6)
    crown_L = [(0.20, 14.5), (-4.4, 11.4)]
    crown_R = [(0.20, 11.0), (-3.4,  8.8)]

    def crown_prof(s, u, w):
        r = 1.0 - np.abs(2.0 * u - 1.0)
        return 3.2 + 2.2 * (r ** 0.85) * (1.0 - 0.3 * s)

    crown = mirror_x_union(
        build_sculpted_ribbon_mm(crown_L, crown_R, crown_prof, n_s=28, n_u=20, z_base=0.0, name="stud_crown")
    )

    # Proud 4-facet solid center diamond jewel + V-groove channel
    gem, groove = make_faceted_kite_gem(
        cx=0.0, cy=1.2, rx=3.8, ry_top=5.0, ry_bot=5.8,
        z_base=0.0, z_girdle=3.6, z_peak=5.7, groove_pad=0.55, groove_floor=2.2,
        name="stud_gem",
    )

    body = clip_flat_back(((shield + crown) - groove) + gem, z_min=0.0)

    # Hidden Rear Mounts (0 supports, dead-flat Z=0 back!):
    #   a) Central Ø6.2 x 2.1 mm magnet pocket right behind the thick 5.7 mm gem!
    body = apply_magnet_pocket(body, cx=0.0, cy=1.5, dia=6.2, depth=2.10)
    #   b) Recessed Z=0 sew-in stitch-bar tunnel tucked cleanly under the thick lower V-ridge (Y = -6.8)
    body = apply_recessed_stitch_tunnel(
        body, cx=0.0, cy=-6.8, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.4, axis="x"
    )
    return body


# ===========================================================================
# MAIN BUILD & WATERTIGHT QA AUDIT
# ===========================================================================
def main():
    t0 = time.time()
    drive_root = Path(find_drive_root())
    out_dir = drive_root / "05_Concept_Vault_And_Lookbooks" / "09_Genshin_Accessories_References" / "Flins" / "Pilot_STLs"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("Building Flins Solid-Print Cosplay Accessories Pilot (Zero Visions / Zero Clear Parts)")
    print("Output directory:", out_dir)
    print("=" * 72)

    p1_tip, p1_clips = build_piece1_collar_tip()
    p2_crest = build_piece2_shoulder_crest()
    p3_upper, p3_lower = build_piece3_ribbon_finial()
    p4_stud = build_piece4_shield_stud()

    exports = [
        ("01a_Flins_Collar_Tip_ClipReady_mm.stl", p1_tip, 1),
        ("01b_Flins_Collar_Pinch_Clip_2x_mm.stl", p1_clips, 2),
        ("02_Flins_Shoulder_Capelet_Crest_mm.stl", p2_crest, 1),
        ("03a_Flins_Ribbon_Finial_Upper_mm.stl", p3_upper, 1),
        ("03b_Flins_Ribbon_Finial_Lower_Drop_mm.stl", p3_lower, 1),
        ("04_Flins_Scalloped_Shield_Stud_mm.stl", p4_stud, 1),
    ]

    reports = []
    for fname, solid, exp_islands in exports:
        rep = export_verified_stl(solid, out_dir / fname, expected_islands=exp_islands)
        reports.append(rep)
        d = rep["dims_mm"]
        print(
            f"  [PASS] {fname:44s} | {d[0]:5.1f} x {d[1]:5.1f} x {d[2]:4.1f} mm | "
            f"{rep['triangles']:6d} tris | {rep['est_pla_g']:5.2f} g PLA | "
            f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} deg={rep['degenerate_tris']} isl={rep['islands']}"
        )

    manifest_path = out_dir / "pilot_qa_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(reports, fp, indent=2)

    print(f"\nALL {len(reports)} STLs PASSED STRICT 2-MANIFOLD QA in {time.time() - t0:.2f}s!")
    print("Manifest:", manifest_path)


if __name__ == "__main__":
    main()
