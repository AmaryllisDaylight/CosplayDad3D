#!/usr/bin/env python3
"""
Expo FoldForge Kit `E05` — Foldable Gantry Overpass Bridge (Industrial) — Cycle 5
=================================================================================
Cycle 5 Museum-Grade Pre-Ship Polish & Final Zero-Blocker Refinement:
  1. 100% WALL-ENTOMBED HIDDEN INTERIOR HINGES (ZERO PROTRUSION UNDER ARCH!):
       - Thickened abutment pier side walls to `11.0 mm` (`Y = ±31.20 .. ±42.20`) and
         buried ALL FOUR 5-knuckle PLA Tough+ PIP hinges (`knuckle_wall = 1.590 mm >= 1.48 mm`,
         `30.5 deg` cones) completely inside the wall core at `HX = ±79.40, HY = ±35.60`
         (`HY + R_SHAFT = ±31.35`, strictly `0.15 mm` INSIDE `Y_INT = ±31.20`!).
       - Eliminates C4's protruding hinge knuckle under the rear-right arch springline in
         Panels 1, 2, 3, and 5 -> 100% spotless open under-arch silhouette with `0.000 mm^3`
         10-angle fold clash!
  2. COMPLETE FLAT-PACK TRAVEL STATE IN PANEL 4 (`folded_m` / `vs_concept` Panel 3):
       - Presents the COMPLETE flat-pack travel kit together in one cohesive compact layout:
         BOTH folded bi-fold U-piers (`28.4 mm` thin w/ shutters captive inside) + the full
         central crenellated girder bridge deck & pylons lying flat (`29.4 mm` low!) + BOTH
         curved steel arch trusses laid flat (`6.0 mm` ultra-thin!) right in front!
  3. BOLD GROUNDED MULTI-TIERED CHAMFERED STONE PLINTH FEET (NO BOTTOM UNDERCUT!):
       - Replaced undercut `beveled_y_plate` bottoms with true vertical-sided massive stone
         pedestal feet (`Z = 0.0 .. 6.4 mm`, dead-flat full footprint on `Z = 0` PEI, flaring
         `4.0 mm` proud around all pier corners!) crowned by crisp `40 deg` water-table
         chamfer collars (`Z = 6.4 .. 10.6 mm`)!
  4. CRISP FACETED BATTLEFORGE CHIPS + RAZOR-TIGHT CAMOUFLAGED SEAMS:
       - Eliminated ragged/blobby corner gouges in Panel 5 by protecting all vertical edge
         armor-strips, rivets & fold seams and applying crisp, shallow faceted masonry spalls
         cleanly centered on solid ferrocrete bays!
       - Tightened offset-jog fold seam to `0.44 mm` (`SEAM_HALF_GAP = 0.22`) camouflaged
         directly behind the outer corner buttress shadow step!
  5. CRISP TRANSVERSE DECK PLATE SEAMS & 4-SIDED BEVELED MERLON CAPS:
       - Bold `0.62 mm` bevel-edged transverse steel roadway expansion joints + flanked micro-
         rivet strips across the `57.6 mm` dead-flat roadway + crisp 4-sided beveled coping
         caps overhanging `0.50 mm` (`40 deg` underside bevel!) on every crenellated merlon!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    ShellCraterSpec,
    apply_macro_battle_damage,
)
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
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    support_free_hex_bolt,
)

from expo_12_common import (
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_hidden_interior_pip_hinge,
    clean_nonempty_islands,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    pointed_arch_2d,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E05"
SLUG = "e05_gantry_overpass_bridge"
TITLE = "Foldable Gantry Overpass Bridge"
GENRE = "Industrial"
COLOR_HEX = "#65707A"
BATTLE_PRESET = "cast_ferrocrete"

# ==============================================================================
# Global Dimensional & Kinematic Constants (11.0 mm Entombed-Hinge Bastion Walls!)
# ==============================================================================
X_EXT = -92.00                 # Left Pier End Wall outer core (-X), w/ 4.1mm plinth -> 192.2 mm span!
X_INT = -85.00                 # Left Pier End Wall inner core (+X), 7.0 mm core!
Y_EXT = -42.20                 # Massive Abutment Pier Front outer core (-Y), w/ 4.0mm plinth -> 92.4 mm width!
Y_INT = -31.20                 # Massive Abutment Pier Front inner core (+Y), 11.0 mm thick bastion walls!
Y_REAR_INT = +31.20            # Rear Side Wall inner core (-Y)
Y_REAR_EXT = +42.20            # Rear Side Wall outer core (+Y)

PIER_INNER_X = -51.00          # Inner pier face (clear open underpass = 102.0 mm wide!)
X_SEAM = -79.40                # Camouflaged exactly behind outer battered corner buttress step!
SEAM_HALF_GAP = 0.22           # Tight 0.44 mm vertical expansion shadow reveal (>0.40 mm FDM nozzle safe!)

WALL_H_DECK = 76.20            # Golden 3.0" elevated roadway top
DECK_ROAD_Z = 8.80             # Chunky girder bridge slab thickness (Z_world = 67.40 .. 76.20)
DECK_SEAT_GAP = 0.05           # Exact numerical clearance at dz=0 -> 0.000000 mm^3!
LEDGE_Z = WALL_H_DECK - DECK_ROAD_Z - DECK_SEAT_GAP  # 67.35 mm flat pier & truss seat cornice
PYLON_TOP_Z = 96.80            # Monolithic raised bridgehead pylon cap peak (~97 mm)
PARAPET_TOP_Z = 91.00          # Crisp beveled merlon cap peak (+14.8 mm above roadway)

# 100% Wall-Entombed Offset-Jog PIP Hinges (ZERO protrusion past Y_INT = ±31.20 into underpass!)
# Knuckle wall = 1.590 mm >= 1.48 mm, cone = 30.5 deg <= 40 deg, 5 beefy knuckles!
HX_L = X_SEAM                  # -79.40 mm (7.82 mm solid stone clear of X_EXT = -92.0!)
HY_LF = -35.60                 # -35.60 + 4.25 = -31.35 -> 0.15 mm STRICTLY INSIDE Y_INT = -31.20!
HY_LR = -HY_LF                 # +35.60 mm (exact Y-mirror!)
R_SHAFT = 4.25
R_BAND = 4.48
R_PIN_BASE = 2.08
R_PIN_TIP = 0.55
CONE_H = 2.60
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_SHAFT + RADIAL_CLR + 0.03  # 4.78 mm bore sleeve clearance (leaves 1.82 mm wall + 3.6 mm buttress!)
HINGE_H = 65.80                # With 1.25 mm top cap -> Z = 67.05 mm < 67.40 mm deck bottom!

# Drop-Lock v2 Bosses Mounted Directly ON TOP of the 11.0 mm Side Walls (ZERO interior corbels!)
BOSS_L_X = -65.00              # Centered cleanly on moving pier side wall
BOSS_L_Y_F = -36.80            # Centered cleanly inside the 11.0 mm side wall (`-42.2 .. -31.2`)!

# Narrowed Bridge Deck & Smooth Curved Steel Arches (`12.8 mm` plinth / `8.8 mm` wall step per side!)
DECK_Y_ROAD = 28.80            # 57.60 mm roadway span between parapets (`>= 54.0 mm` flat playable base!)
DECK_Y_PAR_OUT = 33.40         # 66.80 mm crenellated parapet width (8.8 mm inset per side from ±42.2 piers!)
DECK_Y_GIRDER = 32.00          # Lower girder beam aligns flush right over the curved steel arch rib!
ARCH_SPRING_Z = 25.50
ARCH_CROWN_Z = 58.60           # Sweeping low circular viaduct arch right up to girder crown!
TRUSS_Y_CENTER = 33.40         # Inset boldly inside ±42.2 piers, aligned right under bridge parapet!
TRUSS_THICK = 6.00             # Bold 6.00 mm outer curved I-beam arch flange (`ov52 = 0.00%` print-flat!)
TRUSS_SLOT_CLR = 0.42          # PLA Tough+ horizontal slide-tenon clearance per side
TRUSS_TENON_LEN = 3.20         # Tenon depth inside 38-deg sloped-roof pier wall sockets

# Ground-Floor Gothic Arch Shutter Opening on Pier End Wall (natural rise = half_w * 2.2464)
ARCH_Z0 = 9.00
ARCH_HALF_W = 11.80            # 23.60 mm clear opening width
ARCH_SPRING_H = 18.60          # Spring at Z = 27.6
ARCH_APEX_H = 45.11            # Natural pointed Gothic apex at Z = 54.11 (cleanly below Z=62.4 cornice!)
SHUTTER_CLR = 0.42
SHUTTER_DEPTH = 5.40


# ==============================================================================
# Grounded Multi-Tiered Stone Plinth Foot & Battered Buttress Primitives!
# ==============================================================================
def _grounded_plinth_x(
    y0: float,
    y1: float,
    x_wall: float,
    outward_sign: float,
    d_foot: float,
    h_vert: float = 5.8,
    h_top: float = 9.6,
    ch_side: float = 1.2,
) -> mf.Manifold:
    """
    True grounded vertical-base chamfered stone plinth footing on an X-normal wall:
      - Dead-flat full-width vertical stone foot from Z = 0.0 .. h_vert (ZERO Z=0 bottom undercut!)
      - Crisp 40-deg angled water-table chamfer sloping inward from Z = h_vert .. h_top!
    """
    s = float(outward_sign)
    x_emb = x_wall - s * 1.6
    x_out = x_wall + s * d_foot
    x_step = x_wall + s * max(0.4, d_foot - (h_top - h_vert) * 0.72)
    r0 = np.asarray([[x_emb, y0, 0.0], [x_out, y0 + ch_side, 0.0], [x_out, y1 - ch_side, 0.0], [x_emb, y1, 0.0]], dtype=np.float64)
    r1 = np.asarray([[x_emb, y0, h_vert], [x_out, y0 + ch_side, h_vert], [x_out, y1 - ch_side, h_vert], [x_emb, y1, h_vert]], dtype=np.float64)
    r2 = np.asarray([[x_emb, y0 + 0.4, h_top], [x_step, y0 + ch_side + 0.8, h_top], [x_step, y1 - ch_side - 0.8, h_top], [x_emb, y1 - 0.4, h_top]], dtype=np.float64)
    if s < 0:
        r0, r1, r2 = r0[::-1], r1[::-1], r2[::-1]
    return loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)


def _grounded_plinth_y(
    x0: float,
    x1: float,
    y_wall: float,
    outward_sign: float,
    d_foot: float,
    h_vert: float = 5.8,
    h_top: float = 9.6,
    ch_side: float = 1.2,
) -> mf.Manifold:
    """
    True grounded vertical-base chamfered stone plinth footing on a Y-normal wall:
      - Dead-flat full-width vertical stone foot from Z = 0.0 .. h_vert (ZERO Z=0 bottom undercut!)
      - Crisp 40-deg angled water-table chamfer sloping inward from Z = h_vert .. h_top!
    """
    s = float(outward_sign)
    y_emb = y_wall - s * 1.6
    y_out = y_wall + s * d_foot
    y_step = y_wall + s * max(0.4, d_foot - (h_top - h_vert) * 0.72)
    r0 = np.asarray([[x0, y_emb, 0.0], [x1, y_emb, 0.0], [x1 - ch_side, y_out, 0.0], [x0 + ch_side, y_out, 0.0]], dtype=np.float64)
    r1 = np.asarray([[x0, y_emb, h_vert], [x1, y_emb, h_vert], [x1 - ch_side, y_out, h_vert], [x0 + ch_side, y_out, h_vert]], dtype=np.float64)
    r2 = np.asarray([[x0 + 0.4, y_emb, h_top], [x1 - 0.4, y_emb, h_top], [x1 - ch_side - 0.8, y_step, h_top], [x0 + ch_side + 0.8, y_step, h_top]], dtype=np.float64)
    if s < 0:
        r0, r1, r2 = r0[::-1], r1[::-1], r2[::-1]
    return loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)


def _build_battered_buttress_x(
    cy: float,
    x_wall: float,
    outward_sign: float,
    z_top: float,
    w_bot: float = 19.2,
    d_bot: float = 3.55,
    with_lower_louver: bool = True,
    with_edge_rivets: bool = True,
) -> mf.Manifold:
    """Grounded multi-tiered battered Gothic-industrial buttress on an X-normal pier wall!"""
    s = float(outward_sign)
    parts: List[mf.Manifold] = [
        # Tier 0A: Bold grounded vertical-sided lower stone plinth foot (`Z = 0 .. 5.8`, `4.25 mm` proud!)
        _grounded_plinth_x(cy - (w_bot + 3.4) * 0.5, cy + (w_bot + 3.4) * 0.5, x_wall, s, d_bot + 0.70, h_vert=5.6, h_top=8.8, ch_side=1.1),
        # Tier 0B: Second grounded stepped chamfered stone pedestal collar (`Z = 0 .. 11.0`, `3.85 mm` proud!)
        _grounded_plinth_x(cy - (w_bot + 1.6) * 0.5, cy + (w_bot + 1.6) * 0.5, x_wall, s, d_bot + 0.30, h_vert=8.4, h_top=11.4, ch_side=0.9),
    ]

    # Tier 1: sharp battered lower pier haunch starting cleanly inside Tier 0B (`Z = 6.0 .. 32.0`)
    hw1 = w_bot * 0.5
    hw2 = w_bot * 0.42
    d1 = d_bot
    d2 = d_bot * 0.62
    x_emb = x_wall - s * 1.6
    r0 = np.asarray([[x_emb, cy - hw1, 6.0], [x_wall + s * d1, cy - hw1, 6.0], [x_wall + s * d1, cy + hw1, 6.0], [x_emb, cy + hw1, 6.0]], dtype=np.float64)
    r1 = np.asarray([[x_emb, cy - hw1 * 0.96, 25.4], [x_wall + s * d1, cy - hw1 * 0.96, 25.4], [x_wall + s * d1, cy + hw1 * 0.96, 25.4], [x_emb, cy + hw1 * 0.96, 25.4]], dtype=np.float64)
    r2 = np.asarray([[x_emb, cy - hw2, 32.0], [x_wall + s * d2, cy - hw2, 32.0], [x_wall + s * d2, cy + hw2, 32.0], [x_emb, cy + hw2, 32.0]], dtype=np.float64)
    if s < 0:
        r0, r1, r2 = r0[::-1], r1[::-1], r2[::-1]
    parts.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))

    # Corner armor rivet-plates reinforcing lower battered buttress flanks!
    for dy_c in (-hw1 * 0.78, +hw1 * 0.78):
        parts.append(beveled_x_plate(cy + dy_c - 1.35, cy + dy_c + 1.35, 10.8, 25.0, x_wall + s * d1, 0.50, outward_sign=s, anchor_mm=1.0))

    # Tier 2: stepped mid pier shaft (`Z = 30.6 .. z_top`) with proud beveled corner armor-plate trim!
    w_mid = w_bot * 0.80
    d_mid = d_bot * 0.62
    parts.append(beveled_x_plate(cy - w_mid * 0.5, cy + w_mid * 0.5, 30.6, z_top, x_wall, d_mid, outward_sign=s, anchor_mm=1.6))
    for dy_e in (-w_mid * 0.39, +w_mid * 0.39):
        parts.append(beveled_x_plate(cy + dy_e - 1.15, cy + dy_e + 1.15, 35.8, min(z_top - 2.0, 56.0), x_wall + s * d_mid, 0.55, outward_sign=s, anchor_mm=1.0))

    res = batch_union(parts)

    if with_lower_louver:
        lp_out = pointed_arch_2d(3.8, 6.8, 15.2, n_arc=8)
        lp_in = pointed_arch_2d(3.1, 6.6, 13.6, n_arc=8)
        x_cham = x_wall + s * (d_bot - 0.55)
        x_back = x_wall + s * (d_bot - 1.75)
        x_out = x_wall + s * (d_bot + 1.50)
        niche_outer = extrude_yz_profile([(y + cy, z + 11.0) for y, z in lp_out], min(x_cham, x_out), max(x_cham, x_out))
        niche_inner = extrude_yz_profile([(y + cy, z + 11.6) for y, z in lp_in], min(x_back, x_out), max(x_back, x_out))
        res = batch_diff(res, [niche_outer, niche_inner])
        slats: List[mf.Manifold] = []
        for sz in (13.2, 15.1, 17.0, 18.9, 20.8):
            sl_hw = 2.8 if sz < 19.2 else 2.0
            slats.append(beveled_x_plate(cy - sl_hw, cy + sl_hw, sz - 0.56, sz + 0.56, x_back, 1.35, outward_sign=s, anchor_mm=1.1))
        res = batch_union([res, *slats])

    if with_edge_rivets:
        ax = "-X" if s < 0 else "+X"
        rivs: List[mf.Manifold] = []
        for rz in (13.0, 18.0, 23.0):
            for dy_r in (-hw1 * 0.78, +hw1 * 0.78):
                rivs.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.40, axis=ax, anchor_mm=0.9).translate([x_wall + s * (d1 + 0.45), cy + dy_r, rz]))
        for rz in (38.8, 45.8, 52.8):
            for dy_r in (-w_mid * 0.39, +w_mid * 0.39):
                rivs.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.40, axis=ax, anchor_mm=0.9).translate([x_wall + s * (d_mid + 0.50), cy + dy_r, rz]))
        res = batch_union([res, *rivs])
    return res


def _build_battered_buttress_y(
    cx: float,
    y_wall: float,
    outward_sign: float,
    z_top: float,
    w_bot: float = 15.4,
    d_bot: float = 3.45,
    with_lower_louver: bool = True,
    with_upper_louver: bool = True,
    with_edge_rivets: bool = True,
) -> mf.Manifold:
    """Grounded multi-tiered battered Gothic-industrial buttress on a Y-normal pier wall!"""
    s = float(outward_sign)
    parts: List[mf.Manifold] = [
        # Tier 0A: Bold grounded vertical-sided lower stone plinth foot (`Z = 0 .. 5.6`, `4.10 mm` proud!)
        _grounded_plinth_y(cx - (w_bot + 3.0) * 0.5, cx + (w_bot + 3.0) * 0.5, y_wall, s, d_bot + 0.65, h_vert=5.6, h_top=8.8, ch_side=1.0),
        # Tier 0B: Second grounded stepped chamfered stone pedestal collar (`Z = 0 .. 11.4`, `3.70 mm` proud!)
        _grounded_plinth_y(cx - (w_bot + 1.4) * 0.5, cx + (w_bot + 1.4) * 0.5, y_wall, s, d_bot + 0.25, h_vert=8.4, h_top=11.4, ch_side=0.8),
    ]

    hw1 = w_bot * 0.5
    hw2 = w_bot * 0.42
    d1 = d_bot
    d2 = d_bot * 0.62
    y_emb = y_wall - s * 1.6
    r0 = np.asarray([[cx - hw1, y_emb, 6.0], [cx + hw1, y_emb, 6.0], [cx + hw1, y_wall + s * d1, 6.0], [cx - hw1, y_wall + s * d1, 6.0]], dtype=np.float64)
    r1 = np.asarray([[cx - hw1 * 0.96, y_emb, 25.4], [cx + hw1 * 0.96, y_emb, 25.4], [cx + hw1 * 0.96, y_wall + s * d1, 25.4], [cx - hw1 * 0.96, y_wall + s * d1, 25.4]], dtype=np.float64)
    r2 = np.asarray([[cx - hw2, y_emb, 32.0], [cx + hw2, y_emb, 32.0], [cx + hw2, y_wall + s * d2, 32.0], [cx - hw2, y_wall + s * d2, 32.0]], dtype=np.float64)
    if s < 0:
        r0, r1, r2 = r0[::-1], r1[::-1], r2[::-1]
    parts.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))

    for dx_c in (-hw1 * 0.76, +hw1 * 0.76):
        parts.append(beveled_y_plate(cx + dx_c - 1.25, cx + dx_c + 1.25, 10.8, 25.0, y_wall + s * d1, 0.50, outward_sign=s, anchor_mm=1.0))

    w_mid = w_bot * 0.80
    d_mid = d_bot * 0.62
    parts.append(beveled_y_plate(cx - w_mid * 0.5, cx + w_mid * 0.5, 30.6, z_top, y_wall, d_mid, outward_sign=s, anchor_mm=1.6))
    for dx_e in (-w_mid * 0.39, +w_mid * 0.39):
        parts.append(beveled_y_plate(cx + dx_e - 1.05, cx + dx_e + 1.05, 35.8, min(z_top - 2.0, 56.0), y_wall + s * d_mid, 0.55, outward_sign=s, anchor_mm=1.0))

    res = batch_union(parts)
    cuts: List[mf.Manifold] = []
    slats: List[mf.Manifold] = []

    if with_lower_louver:
        lp_o = pointed_arch_2d(3.4, 6.2, 13.8, n_arc=8)
        lp_i = pointed_arch_2d(2.8, 6.0, 12.3, n_arc=8)
        y_ch = y_wall + s * (d_bot - 0.55)
        ya = y_wall + s * (d_bot - 1.70)
        yb = y_wall + s * (d_bot + 1.50)
        cuts.append(extrude_xz_profile([(x + cx, z + 11.2) for x, z in lp_o], min(y_ch, yb), max(y_ch, yb)))
        cuts.append(extrude_xz_profile([(x + cx, z + 11.7) for x, z in lp_i], min(ya, yb), max(ya, yb)))
        for sz in (13.3, 15.1, 16.9, 18.7, 20.5):
            hw = 2.5 if sz < 19.0 else 1.8
            slats.append(beveled_y_plate(cx - hw, cx + hw, sz - 0.54, sz + 0.54, ya, 1.30, outward_sign=s, anchor_mm=1.1))

    if with_upper_louver:
        lp2_o = pointed_arch_2d(3.5, 8.6, 16.5, n_arc=8)
        lp2_i = pointed_arch_2d(2.8, 8.4, 14.7, n_arc=8)
        y_ch2 = y_wall + s * (d_mid - 0.50)
        ya2 = y_wall + s * (d_mid - 1.60)
        yb2 = y_wall + s * (d_mid + 1.40)
        cuts.append(extrude_xz_profile([(x + cx, z + 38.6) for x, z in lp2_o], min(y_ch2, yb2), max(y_ch2, yb2)))
        cuts.append(extrude_xz_profile([(x + cx, z + 39.2) for x, z in lp2_i], min(ya2, yb2), max(ya2, yb2)))
        for sz in (41.0, 43.0, 45.0, 47.0, 49.0, 51.0):
            hw = 2.5 if sz < 47.5 else (2.0 if sz < 49.5 else 1.4)
            slats.append(beveled_y_plate(cx - hw, cx + hw, sz - 0.55, sz + 0.55, ya2, 1.25, outward_sign=s, anchor_mm=1.1))

    if cuts:
        res = batch_diff(res, cuts)
    if slats:
        res = batch_union([res, *slats])

    if with_edge_rivets:
        ax = "-Y" if s < 0 else "+Y"
        rivs: List[mf.Manifold] = []
        for rz in (13.0, 18.0, 23.0):
            for dx_r in (-hw1 * 0.76, +hw1 * 0.76):
                rivs.append(support_free_hex_bolt(r_base=0.60, proud_mm=0.38, axis=ax, anchor_mm=0.9).translate([cx + dx_r, y_wall + s * (d1 + 0.45), rz]))
        for rz in (38.8, 45.8, 52.8):
            for dx_r in (-w_mid * 0.39, +w_mid * 0.39):
                rivs.append(support_free_hex_bolt(r_base=0.58, proud_mm=0.38, axis=ax, anchor_mm=0.9).translate([cx + dx_r, y_wall + s * (d_mid + 0.50), rz]))
        res = batch_union([res, *rivs])
    return res


def _build_vertical_conduit_pipe_y(
    cx: float,
    y_wall: float,
    outward_sign: float,
    z_bot: float = 12.6,
    z_top: float = 58.8,
    pipe_r: float = 1.60,
) -> mf.Manifold:
    """Crisp support-free vertical clamped industrial steel conduit pipe with flanged collars & twin-bolt saddle clamps!"""
    s = float(outward_sign)
    y_center = y_wall + s * (pipe_r + 0.65)
    parts: List[mf.Manifold] = []
    parts.append(mf.Manifold.cylinder(z_top - z_bot, pipe_r, pipe_r, 24).translate([cx, y_center, z_bot]))
    el_h = (pipe_r * 2.0 + 1.20) * 1.18
    if s < 0:
        yz_bot = [(y_wall + 1.4, z_bot - el_h), (y_wall, z_bot - el_h), (y_center - pipe_r, z_bot), (y_center - pipe_r, z_bot + 1.8), (y_wall + 1.4, z_bot + 1.8)]
        yz_top = [(y_wall + 1.4, z_top - 1.8), (y_center - pipe_r, z_top - 1.8), (y_center - pipe_r, z_top), (y_wall, z_top + el_h * 0.72), (y_wall + 1.4, z_top + el_h * 0.72)]
    else:
        yz_bot = [(y_wall - 1.4, z_bot - el_h), (y_wall - 1.4, z_bot + 1.8), (y_center + pipe_r, z_bot + 1.8), (y_center + pipe_r, z_bot), (y_wall, z_bot - el_h)]
        yz_top = [(y_wall - 1.4, z_top - 1.8), (y_wall - 1.4, z_top + el_h * 0.72), (y_wall, z_top + el_h * 0.72), (y_center + pipe_r, z_top), (y_center + pipe_r, z_top - 1.8)]
    parts.append(extrude_yz_profile(yz_bot, cx - pipe_r * 0.94, cx + pipe_r * 0.94))
    parts.append(extrude_yz_profile(yz_top, cx - pipe_r * 0.94, cx + pipe_r * 0.94))

    ax = "-Y" if s < 0 else "+Y"
    for cz in (z_bot + 5.0, z_bot + 17.5, z_bot + 30.0, z_top - 5.2):
        parts.append(beveled_y_plate(cx - pipe_r - 2.1, cx + pipe_r + 2.1, cz - 1.50, cz + 1.50, y_wall, pipe_r * 1.45, outward_sign=s, anchor_mm=1.2))
        parts.append(beveled_y_plate(cx - pipe_r - 0.55, cx + pipe_r + 0.55, cz - 1.20, cz + 1.20, y_wall, pipe_r * 2.0 + 1.20, outward_sign=s, anchor_mm=1.2))
        r_fl = pipe_r + 0.48
        parts.append(mf.Manifold.cylinder(0.65, pipe_r, r_fl, 24).translate([cx, y_center, cz - 1.50]))
        parts.append(mf.Manifold.cylinder(1.70, r_fl, r_fl, 24).translate([cx, y_center, cz - 0.85]))
        parts.append(mf.Manifold.cylinder(0.55, r_fl, pipe_r, 24).translate([cx, y_center, cz + 0.85]))
        for bx in (cx - pipe_r - 1.25, cx + pipe_r + 1.25):
            parts.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.42, axis=ax, anchor_mm=0.9).translate([bx, y_wall + s * (pipe_r * 1.45), cz]))
    return batch_union(parts)


def _build_roundel_vent_x(cy: float, cz: float, x_wall: float, outward_sign: float, r_outer: float = 3.55) -> mf.Manifold:
    """Signature circular louvered roundel vent in the Gothic arch spandrel (support-free <= 40 deg!)."""
    s = float(outward_sign)
    rim_out = support_free_hex_bolt(r_base=r_outer, proud_mm=1.40, axis=("-X" if s < 0 else "+X"), anchor_mm=1.4, sides=16).translate([x_wall, cy, cz])
    r_in = r_outer - 1.05
    pts_in = [(cy + r_in * math.cos(2.0 * math.pi * i / 12.0), cz + r_in * math.sin(2.0 * math.pi * i / 12.0)) for i in range(12)]
    xa = x_wall + s * 0.25
    xb = x_wall + s * 2.4
    bore = extrude_yz_profile(ensure_ccw(pts_in), min(xa, xb), max(xa, xb))
    collar = rim_out - bore
    slats = [
        beveled_x_plate(cy - r_in * 0.88, cy + r_in * 0.88, cz + dz - 0.46, cz + dz + 0.46, x_wall + s * 0.15, 0.98, outward_sign=s, anchor_mm=0.9)
        for dz in (-1.28, 0.0, +1.28)
    ]
    return batch_union([collar, *slats])


def _build_riveted_girdle_band_x(y0: float, y1: float, z0: float, z1: float, x_wall: float, outward_sign: float, proud_mm: float = 2.5, n_bolts: int = 8) -> mf.Manifold:
    s = float(outward_sign)
    parts = [beveled_x_plate(y0, y1, z0, z1, x_wall, proud_mm, outward_sign=s, anchor_mm=1.4)]
    ax = "-X" if s < 0 else "+X"
    zc = 0.5 * (z0 + z1)
    for by in np.linspace(y0 + 3.0, y1 - 3.0, n_bolts):
        parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.45, axis=ax, anchor_mm=0.9).translate([x_wall + s * proud_mm, float(by), zc]))
    return batch_union(parts)


def _build_riveted_girdle_band_y(x0: float, x1: float, z0: float, z1: float, y_wall: float, outward_sign: float, proud_mm: float = 2.5, n_bolts: int = 6) -> mf.Manifold:
    s = float(outward_sign)
    parts = [beveled_y_plate(x0, x1, z0, z1, y_wall, proud_mm, outward_sign=s, anchor_mm=1.4)]
    ax = "-Y" if s < 0 else "+Y"
    zc = 0.5 * (z0 + z1)
    for bx in np.linspace(x0 + 2.8, x1 - 2.8, n_bolts):
        parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.45, axis=ax, anchor_mm=0.9).translate([float(bx), y_wall + s * proud_mm, zc]))
    return batch_union(parts)


# ==============================================================================
# 1. Custom Removable Print-Flat Riveted Inspection-Grate + Gothic Louver Shutter
# ==============================================================================
def build_inspection_grate_shutter(
    clear_half_w: float = ARCH_HALF_W,
    spring_h: float = ARCH_SPRING_H,
    apex_h: float = ARCH_APEX_H,
    plug_depth: float = SHUTTER_DEPTH,
    clearance: float = SHUTTER_CLR,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Print-flat (`ov52 = 0.00%`) Ground-Floor Pier Portcullis Inspection-Grate + Gothic Louver Shutter."""
    hw = clear_half_w - clearance
    spr = spring_h - clearance * 0.6
    apex = apex_h - 2.0 * clearance
    pd = float(plug_depth)

    arch_poly = pointed_arch_2d(hw, spr, apex, n_arc=12)
    base_m = mf.Manifold.extrude(mf.CrossSection([arch_poly]), pd)

    gx0, gx1 = -(hw - 2.2), +(hw - 2.2)
    gy0, gy1 = 2.4, 20.6
    grate_pocket = box_xyz(gx0, gx1, gy0, gy1, pd - 2.00, pd + 2.0)

    u_hw = max(3.5, hw - 4.2)
    u_nat = u_hw * 2.2464
    u_spr = max(1.8, (apex - 26.8) - u_nat)
    u_poly = pointed_arch_2d(u_hw, u_spr, u_spr + u_nat, n_arc=10)
    u_poly_shift = [(px, py + 24.2) for px, py in u_poly]
    tymp_pocket = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(u_poly_shift)]), 3.8).translate([0.0, 0.0, pd - 1.75])

    body = batch_diff(base_m, [grate_pocket, tymp_pocket])

    adds: List[mf.Manifold] = []
    bar_z0 = pd - 2.10
    bar_h = 2.25
    for vx in np.linspace(gx0 + 2.5, gx1 - 2.5, 4):
        adds.append(chamfered_z_prism(1.28, gy1 - gy0 + 0.8, bar_h, ch_xy=0.24, ch_top=0.32).translate([float(vx), 0.5 * (gy0 + gy1), bar_z0]))
    for hy in np.linspace(gy0 + 2.1, gy1 - 2.1, 5):
        adds.append(chamfered_z_prism(gx1 - gx0 + 0.8, 1.28, bar_h, ch_xy=0.24, ch_top=0.32).translate([0.0, float(hy), bar_z0]))

    adds.append(chamfered_z_prism(hw * 1.92, 2.9, 1.85, ch_xy=0.34, ch_top=0.38).translate([0.0, 22.2, pd - 0.65]))
    for bx in (-hw * 0.70, -hw * 0.24, +hw * 0.24, +hw * 0.70):
        adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.46, axis="+Z", anchor_mm=0.8).translate([float(bx), 22.2, pd + 1.15]))

    for by in (4.8, 11.5, 18.2):
        for sx in (-1.0, +1.0):
            adds.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.42, axis="+Z", anchor_mm=0.8).translate([sx * (hw - 1.15), by, pd - 0.05]))

    for ly in (26.0, 28.2, 30.4, 32.6, 34.8, 37.0):
        frac = max(0.0, (ly - 24.2) / max(1.0, (u_spr + u_nat)))
        sl_w = max(2.2, 2.0 * u_hw * (1.0 - 0.78 * frac))
        if sl_w >= 2.4:
            adds.append(chamfered_z_prism(sl_w, 1.15, 1.75, ch_xy=0.20, ch_top=0.30).translate([0.0, ly, pd - 1.80]))

    clip_cyl = mf.Manifold.extrude(mf.CrossSection([arch_poly]), pd + 4.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([body, batch_union(adds) ^ clip_cyl])

    thru_cuts: List[mf.Manifold] = [
        box_xyz(-3.0, +3.0, -0.8, 2.0, pd - 0.90, pd + 3.0),
    ]
    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.15)
        thru_cuts.append(box_xyz(kx - 0.42, kx + 0.42, 3.8, 16.2, -0.5, pd + 3.0))
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_x = flat_m.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, -90.0]).translate([pd, 0.0, 0.0])
    return flat_centered, upright_x


# ==============================================================================
# 2. Silky-Smooth 88-Segment Full-Span Curved Steel Arch Truss (`ov52 = 0.00%`!)
# ==============================================================================
def build_continuous_arch_truss() -> Tuple[mf.Manifold, mf.Manifold]:
    """Full-span silky-smooth 88-segment curved steel arch truss with recessed flanged radial struts & gussets!"""
    half_span = abs(PIER_INNER_X)          # 51.00 mm
    z_bot = ARCH_SPRING_Z                  # 25.50 mm
    z_crown = ARCH_CROWN_Z                 # 58.60 mm
    z_top = LEDGE_Z                        # 67.35 mm
    rise = z_crown - z_bot                 # 33.10 mm
    R = (half_span * half_span + rise * rise) / (2.0 * rise)  # 55.84 mm
    z_center = z_crown - R                 # +2.76 mm

    def _arch_z(x: float) -> float:
        dx = min(abs(x), half_span)
        return z_center + math.sqrt(max(0.0, R * R - dx * dx))

    H = z_top - z_bot                      # 41.85 mm
    t_web = 2.40
    t_strut = 4.25
    t_tot = TRUSS_THICK                    # 6.00 mm bold outer curved arch flange
    flange_h = 4.10
    top_flange_h = 3.50

    n_arc = 88
    xs_arc = np.linspace(-half_span, +half_span, n_arc + 1)
    arc_lo_uv = [(float(x), _arch_z(float(x)) - z_bot) for x in xs_arc]
    arc_hi_uv: List[Tuple[float, float]] = []
    for x in xs_arc:
        az = _arch_z(float(x))
        nx, nz = float(x) / R, (az - z_center) / R
        arc_hi_uv.append((float(x) + nx * flange_h, min(H - top_flange_h + 0.5, (az - z_bot) + nz * flange_h)))

    ten_w = TRUSS_TENON_LEN - TRUSS_SLOT_CLR
    ten_x = half_span + ten_w
    spandrel_clean: List[Tuple[float, float]] = [(-ten_x, 0.12), (-half_span, 0.12)]
    for pt in arc_lo_uv:
        spandrel_clean.append(pt)
    spandrel_clean.extend([(+half_span, 0.12), (+ten_x, 0.12), (+ten_x, H), (-ten_x, H)])
    web_m = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(spandrel_clean)]), t_web)

    ten_L = box_xyz(-ten_x, -half_span + 0.8, 0.12, H, 0.0, t_tot)
    ten_R = box_xyz(+half_span - 0.8, +ten_x, 0.12, H, 0.0, t_tot)

    lower_flange_poly = ensure_ccw(arc_lo_uv + list(reversed(arc_hi_uv)))
    cs_lf = mf.CrossSection([lower_flange_poly])
    lower_flange = batch_union([
        mf.Manifold.extrude(cs_lf, t_tot - 0.65),
        mf.Manifold.extrude(cs_lf.offset(-0.48), 0.70).translate([0.0, 0.0, t_tot - 0.70]),
    ])
    lower_inner_lip = mf.Manifold.extrude(cs_lf.offset(0.55), t_strut + 0.45)

    up_flange = chamfered_z_prism(2.0 * half_span + 1.0, top_flange_h, t_tot, ch_xy=0.25, ch_top=0.48).translate([0.0, H - top_flange_h * 0.5, 0.0])

    k_v_bot = (_arch_z(7.5) - z_bot) + flange_h * 0.45
    ks_poly = ensure_ccw([(-8.0, H), (-5.2, k_v_bot), (+5.2, k_v_bot), (+8.0, H)])
    keystone = mf.Manifold.extrude(mf.CrossSection([ks_poly]), t_strut + 0.90)

    v_top_bay = H - top_flange_h - 0.50
    strut_angles_deg = [14.0, 29.0, 45.0]
    bay_cuts: List[mf.Manifold] = []
    strut_ribs: List[mf.Manifold] = []

    def _ray_pt(ang_deg: float, sign: float, r_off: float) -> Tuple[float, float]:
        rad = math.radians(ang_deg)
        rr = R + r_off
        return (sign * rr * math.sin(rad), (z_center - z_bot) + rr * math.cos(rad))

    def _ray_top_x(ang_deg: float, sign: float, v_target: float) -> float:
        rad = math.radians(ang_deg)
        dv = v_target - (z_center - z_bot)
        return sign * dv * math.tan(rad)

    def _make_bar_poly(p0: Tuple[float, float], p1: Tuple[float, float], half_w: float) -> List[Tuple[float, float]]:
        dx, dv = p1[0] - p0[0], p1[1] - p0[1]
        L = max(1e-5, math.hypot(dx, dv))
        nx, nv = -dv / L * half_w, dx / L * half_w
        return ensure_ccw([
            (p0[0] - nx, p0[1] - nv), (p0[0] + nx, p0[1] + nv),
            (p1[0] + nx, p1[1] + nv), (p1[0] - nx, p1[1] - nv),
        ])

    for sign in (-1.0, +1.0):
        s_pts: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
        for ang in strut_angles_deg:
            pb = _ray_pt(ang, sign, flange_h * 0.55)
            xt = _ray_top_x(ang, sign, H - top_flange_h * 0.5)
            xt = max(-(half_span - 3.0), min(+(half_span - 3.0), xt))
            pt = (xt, H - top_flange_h * 0.45)
            s_pts.append((pb, pt))

        def _cut_trap_bay(x_bot_a: float, x_bot_b: float, x_top_a: float, x_top_b: float) -> None:
            xa_b, xb_b = min(x_bot_a, x_bot_b), max(x_bot_a, x_bot_b)
            xa_t, xb_t = min(x_top_a, x_top_b), max(x_top_a, x_top_b)
            if (xb_t - xa_t) < 2.4 or (xb_b - xa_b) < 2.4:
                return
            xs_s = np.linspace(xa_b, xb_b, 8)
            pts_c: List[Tuple[float, float]] = []
            for x in xs_s:
                az = _arch_z(float(x))
                nz = (az - z_center) / R
                vb = (az - z_bot) + nz * (flange_h + 0.85)
                pts_c.append((float(x), min(v_top_bay - 1.5, vb)))
            if max(v_top_bay - p[1] for p in pts_c) < 2.2:
                return
            pts_c.extend([(xb_t, v_top_bay), (xa_t, v_top_bay)])
            bay_cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(pts_c)]), t_tot + 4.0).translate([0.0, 0.0, -1.0]))

        hw_cut = 1.65
        _cut_trap_bay(s_pts[0][0][0] + sign * hw_cut, s_pts[1][0][0] - sign * hw_cut, s_pts[0][1][0] + sign * hw_cut, s_pts[1][1][0] - sign * hw_cut)
        _cut_trap_bay(s_pts[1][0][0] + sign * hw_cut, s_pts[2][0][0] - sign * hw_cut, s_pts[1][1][0] + sign * hw_cut, s_pts[2][1][0] - sign * hw_cut)
        _cut_trap_bay(s_pts[2][0][0] + sign * hw_cut, sign * (half_span - 1.6), s_pts[2][1][0] + sign * hw_cut, sign * (half_span - 1.6))

        for pb, pt in s_pts:
            strut_ribs.append(mf.Manifold.extrude(mf.CrossSection([_make_bar_poly(pb, pt, 1.35)]), t_strut - 0.40))
            strut_ribs.append(mf.Manifold.extrude(mf.CrossSection([_make_bar_poly(pb, pt, 0.85)]), t_strut))
            gx_c = pt[0]
            gus_poly = ensure_ccw([(gx_c - 3.2, H - top_flange_h + 0.4), (gx_c + 3.2, H - top_flange_h + 0.4), (gx_c, H - top_flange_h - 3.6)])
            strut_ribs.append(mf.Manifold.extrude(mf.CrossSection([gus_poly]), t_strut + 0.25))
            strut_ribs.append(support_free_hex_bolt(r_base=0.60, proud_mm=0.38, axis="+Z", anchor_mm=0.8).translate([gx_c, H - top_flange_h * 0.5, t_tot - 0.05]))

        p_d0 = s_pts[2][0]
        p_d1 = (sign * (half_span - 1.2), H - top_flange_h * 0.5)
        strut_ribs.append(mf.Manifold.extrude(mf.CrossSection([_make_bar_poly(p_d0, p_d1, 0.95)]), t_strut - 0.55))

    rivs: List[mf.Manifold] = []
    for rx in np.linspace(-46.5, +46.5, 17):
        az = _arch_z(float(rx))
        nx, nz = float(rx) / R, (az - z_center) / R
        rivs.append(
            support_free_hex_bolt(r_base=0.62, proud_mm=0.40, axis="+Z", anchor_mm=0.8)
            .translate([float(rx) + nx * (flange_h * 0.50), (az - z_bot) + nz * (flange_h * 0.50), t_tot - 0.05])
        )
    for kx in (-3.2, 0.0, +3.2):
        rivs.append(support_free_hex_bolt(r_base=0.60, proud_mm=0.38, axis="+Z", anchor_mm=0.8).translate([kx, H - top_flange_h * 0.5, t_tot - 0.05]))
        rivs.append(support_free_hex_bolt(r_base=0.56, proud_mm=0.36, axis="+Z", anchor_mm=0.8).translate([kx, H - top_flange_h - 1.6, t_strut + 0.85]))

    clip_sil = mf.Manifold.extrude(mf.CrossSection([ensure_ccw(spandrel_clean)]), t_tot + 4.0).translate([0.0, 0.0, -0.5])
    web_pierced = batch_diff(web_m, bay_cuts)
    detail_union = batch_union([ten_L, ten_R, lower_inner_lip, lower_flange, up_flange, keystone, *strut_ribs, *rivs]) ^ clip_sil
    flat_m = keep_main_island(clamp_z0_flat(batch_union([web_pierced, detail_union])))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_front = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, -TRUSS_Y_CENTER + t_tot * 0.5, z_bot])
    return flat_centered, upright_front


# ==============================================================================
# 3. 100% Wall-Entombed-Hinge Bi-Fold 3-Panel U-Piers (`Z = 0 .. 67.35 mm`)
# ==============================================================================
def _build_pier_side_wing_raw(battle_seed: int, mirror_damage: bool = False) -> mf.Manifold:
    """
    Build ONE massive `11.0 mm` thick Front Side Wing (`Y = -42.20 .. -31.20`, `X = X_SEAM .. -51.00`):
      - Hinge (`HY = -35.60, R = 4.25`) sits 100% ENTOMBED inside the `11.0 mm` wall core
        (`-31.35 < -31.20`) -> ZERO visible hinge knuckle protruding into the underpass!
      - Grounded vertical-base stepped chamfered stone plinth footings (ZERO Z=0 undercut!)
      - Crisp faceted BattleForge spalls placed cleanly on solid masonry clear of rivets & seams!
    """
    x0_wing = X_SEAM - 1.5
    x1_wing = PIER_INNER_X  # -51.00 mm
    parts: List[mf.Manifold] = [
        # Massive 11.0 mm thick fortress side wall (`Y = -42.20 .. -31.20`) completely housing the hinge!
        box_xyz(x0_wing, x1_wing, Y_EXT, Y_INT, 0.0, LEDGE_Z),
    ]

    # Monumental grounded multi-tiered battered inner buttress (`X = -59.0`)
    parts.append(_build_battered_buttress_y(-59.0, Y_EXT, outward_sign=-1.0, z_top=LEDGE_Z - 3.6, w_bot=15.2, d_bot=3.45, with_lower_louver=True, with_upper_louver=True, with_edge_rivets=True))
    # Continuous grounded vertical-base stone plinth footing across the pipe bay (`Z = 0..10.6`, ZERO Z=0 undercut!)
    parts.append(_grounded_plinth_y(x0_wing, -66.0, Y_EXT, outward_sign=-1.0, d_foot=2.95, h_vert=5.6, h_top=8.8, ch_side=0.6))
    parts.append(_grounded_plinth_y(x0_wing, -66.0, Y_EXT, outward_sign=-1.0, d_foot=2.20, h_vert=8.4, h_top=11.0, ch_side=0.5))

    # Crisp vertical clamped industrial conduit pipe (`X = -72.6`)
    parts.append(_build_vertical_conduit_pipe_y(-72.6, Y_EXT, outward_sign=-1.0, z_bot=12.6, z_top=58.8, pipe_r=1.60))

    # Riveted horizontal iron girdle straps + bold upper abutment cornice belt (`Z = 62.4..67.35`)!
    parts.append(_build_riveted_girdle_band_y(x0_wing, x1_wing, 31.8, 35.6, Y_EXT, outward_sign=-1.0, proud_mm=2.55, n_bolts=6))
    parts.append(_build_riveted_girdle_band_y(x0_wing, x1_wing, 56.2, 60.0, Y_EXT, outward_sign=-1.0, proud_mm=2.20, n_bolts=6))
    parts.append(_build_riveted_girdle_band_y(x0_wing, x1_wing, 62.4, LEDGE_Z, Y_EXT, outward_sign=-1.0, proud_mm=2.15, n_bolts=6))

    # Crisp grounded inner plinth collar + riveted arch spring corbel shoe at `X = -51.0`!
    parts.append(_grounded_plinth_x(-42.2, -31.2, PIER_INNER_X, outward_sign=+1.0, d_foot=1.40, h_vert=5.6, h_top=8.6, ch_side=0.6))
    parts.append(beveled_x_plate(-36.6, -30.4, 20.0, ARCH_SPRING_Z - 0.15, PIER_INNER_X, 1.85, outward_sign=+1.0, anchor_mm=1.4))

    wing = batch_union(parts)

    # Horizontal slide-in arch truss tenon socket (`X = -54.2 .. -51.0`, `Z = 25.45 .. 67.35`, 38-deg sloped top!)
    slot_hw = TRUSS_THICK * 0.5 + TRUSS_SLOT_CLR  # 3.42 mm -> 6.84 mm wide slot centered at Y = -TRUSS_Y_CENTER (-33.4)
    slot_x0 = PIER_INNER_X - TRUSS_TENON_LEN      # -54.20 mm
    slot_yc = -TRUSS_Y_CENTER                     # -33.40 mm
    slot_xz = ensure_ccw([
        (slot_x0, ARCH_SPRING_Z - 0.05),
        (PIER_INNER_X + 2.5, ARCH_SPRING_Z - 0.05),
        (PIER_INNER_X + 2.5, LEDGE_Z + 0.4 + (PIER_INNER_X + 2.5 - slot_x0) * 1.28),
        (slot_x0, LEDGE_Z + 0.4),
    ])
    slot_cut = extrude_xz_profile(slot_xz, slot_yc - slot_hw, slot_yc + slot_hw)
    wing = wing - slot_cut

    # Crisp faceted BattleForge masonry spalling strictly on clean mid-wall panels (ALL louvers, pipes, rivets & seams protected!)
    dz_v = 2.6 if mirror_damage else 0.0
    wing, _ = run_battleforge_panel(
        wing,
        preset=BATTLE_PRESET,
        intensity=0.72,
        craters=[
            ShellCraterSpec(center=(-67.0, Y_EXT - 0.3, 44.5 + dz_v), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.2, depth_mm=1.45, n_cracks=2, crack_len_mm=7.5, seed=battle_seed + 41),
            ShellCraterSpec(center=(-67.2, Y_EXT - 0.3, 21.5 - dz_v * 0.5), inward_normal=(0.0, +1.0, 0.0), radius_mm=2.9, depth_mm=1.35, n_cracks=2, crack_len_mm=6.5, seed=battle_seed + 42),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-67.8, Y_EXT - 0.3, 16.5), end=(-65.6, Y_EXT - 0.3, 25.0), inward_normal=(0.0, +1.0, 0.0), count=3, radius_mm=1.20, depth_mm=1.05, seed=battle_seed + 44),
        ],
        exclude_boxes=(
            (X_SEAM - 3.0, X_SEAM + 6.5, Y_EXT - 5.5, Y_INT + 2.0, 0.0, LEDGE_Z + 2.0),          # Protect hinge & seam!
            (-76.8, -68.8, Y_EXT - 5.5, Y_INT + 2.0, 9.0, 62.0),                                  # Protect vertical pipe & clamps!
            (-65.5, -52.5, Y_EXT - 5.5, Y_INT + 2.0, 0.0, LEDGE_Z + 2.0),                         # Keep inner buttress, rivets & louvers razor crisp!
            (slot_x0 - 1.5, PIER_INNER_X + 3.0, Y_EXT - 5.5, Y_INT + 2.0, 0.0, LEDGE_Z + 2.0),    # Protect arch slot & spring shoe!
        ),
        y_ext_limit=Y_EXT - 4.25,
        y_int_limit=Y_INT - 0.01,
        edge_chip_depth_mm=1.15,
        surface_relief_mm=0.08,
        protect_z_planes=(0.0, LEDGE_Z),
        target_tris=72_000,
        seed=battle_seed + 3,
    )
    wing = (wing ^ box_xyz(x0_wing, PIER_INNER_X + 1.90, Y_EXT - 4.25, Y_INT - 0.01, 0.0, LEDGE_Z)) - slot_cut
    # Clip strictly <= PIER_INNER_X except for the grounded inner plinth (`Z <= 8.6`) & arch spring shoe (`Z <= 25.38`)!
    wing = batch_diff(wing, [
        box_xyz(PIER_INNER_X + 0.01, PIER_INNER_X + 4.0, Y_EXT - 6.0, Y_INT + 6.0, 8.7, 19.9),
        box_xyz(PIER_INNER_X + 0.01, PIER_INNER_X + 4.0, Y_EXT - 6.0, Y_INT + 6.0, ARCH_SPRING_Z - 0.12, LEDGE_Z + 2.0),
    ])

    boss = build_drop_lock_v2_boss(
        base_len_mm=9.0, base_wid_mm=2.6, top_len_mm=6.6, top_wid_mm=1.2, height_mm=3.2, embed_mm=0.80,
    ).translate([BOSS_L_X, BOSS_L_Y_F, LEDGE_Z])
    return batch_union([wing, boss])


def _build_pier_end_wall_with_monolithic_corners(battle_seed: int, mirror_damage: bool = False) -> mf.Manifold:
    """
    Build the Left Pier End Wall (`X = -92.0 .. -85.0`, `Y = -42.2 .. +42.2`, `Z = 0 .. 67.35 mm`)
    WITH BOTH 90-DEG OUTER CORNERS MONOLITHICALLY FUSED OUT TO `X = -79.62`:
      - Outer corner stub spans `Y = ±42.20 .. ±35.85` (6.35 mm solid monolithic outer wall!)
        leaving `Y in (-35.85, +35.85)` at `X <= X_INT = -85.00` so the buried `11.0 mm` moving
        side walls fold `+90/-90 deg` with `1.20 mm` clearance & ZERO visible hinge!
      - Grounded vertical-base stepped chamfered stone plinth footings wrapping ALL 4 corners!
      - Crisp faceted masonry chips centered cleanly on solid ferrocrete bays (ZERO blobby rivet gouges!).
    """
    x_stub_end = X_SEAM - SEAM_HALF_GAP  # -79.62 mm (camouflaged exactly at rear edge of corner buttress!)
    y_stub_in = abs(HY_LF) + 0.25        # 35.85 mm (leaves inner half clear for folded 11mm wall sweep!)
    parts: List[mf.Manifold] = [
        # Main End Wall (`X = -92.0 .. -85.0`, `Y = -42.2 .. +42.2`)
        box_xyz(X_EXT, X_INT, Y_EXT, Y_REAR_EXT, 0.0, LEDGE_Z),
        # Monolithic Front-Left & Rear-Left Outer Corner Bastion Stubs (`X = -92.0 .. -79.62`, outer 6.35 mm!)
        box_xyz(X_EXT, x_stub_end, Y_EXT, -y_stub_in, 0.0, LEDGE_Z),
        box_xyz(X_EXT, x_stub_end, +y_stub_in, Y_REAR_EXT, 0.0, LEDGE_Z),
    ]

    # Grounded multi-tiered battered corner buttresses on `-X` outer End Face (`Y = ±31.8`)
    parts.append(_build_battered_buttress_x(-31.8, X_EXT, outward_sign=-1.0, z_top=LEDGE_Z - 3.6, w_bot=19.4, d_bot=3.55, with_lower_louver=True, with_edge_rivets=True))
    parts.append(_build_battered_buttress_x(+31.8, X_EXT, outward_sign=-1.0, z_top=LEDGE_Z - 3.6, w_bot=19.4, d_bot=3.55, with_lower_louver=True, with_edge_rivets=True))

    # Matching Monolithic Wrap-Around Corner Buttresses on `-Y` (Front) and `+Y` (Rear) Corner Stubs (`X = -86.0`)
    # Outer width (`w_bot = 12.2`) runs `X = -92.1 .. -79.9` — ending RIGHT AT `X_SEAM = -79.4` to camouflage the seam!
    parts.append(_build_battered_buttress_y(-86.0, Y_EXT, outward_sign=-1.0, z_top=LEDGE_Z - 3.6, w_bot=12.0, d_bot=3.45, with_lower_louver=False, with_upper_louver=True, with_edge_rivets=True))
    parts.append(_build_battered_buttress_y(-86.0, Y_REAR_EXT, outward_sign=+1.0, z_top=LEDGE_Z - 3.6, w_bot=12.0, d_bot=3.45, with_lower_louver=False, with_upper_louver=True, with_edge_rivets=True))

    # Continuous grounded vertical-base stone plinth foot across central End Wall below Gothic arch!
    parts.append(_grounded_plinth_x(-23.0, +23.0, X_EXT, outward_sign=-1.0, d_foot=3.00, h_vert=5.6, h_top=8.8, ch_side=0.6))
    parts.append(_grounded_plinth_x(-23.0, +23.0, X_EXT, outward_sign=-1.0, d_foot=2.20, h_vert=7.4, h_top=9.2, ch_side=0.5))

    # Monumental Riveted Pointed Gothic Arch Hood Moulding around central ground-floor portal!
    hood_out_p = pointed_arch_2d(15.8, 19.6, 55.0, n_arc=12)
    hood_in_p = pointed_arch_2d(13.4, 19.0, 49.1, n_arc=12)
    hood_out_m = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in hood_out_p], X_EXT - 2.25, X_EXT + 1.2)
    hood_in_cut = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in hood_in_p], X_EXT - 3.9, X_EXT + 1.5)
    parts.append(hood_out_m - hood_in_cut)

    arch2_out = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in pointed_arch_2d(13.4, 19.0, 49.1, n_arc=12)], X_EXT - 1.25, X_EXT + 1.2)
    arch2_in = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in pointed_arch_2d(ARCH_HALF_W, ARCH_SPRING_H, ARCH_APEX_H, n_arc=12)], X_EXT - 3.9, X_EXT + 1.5)
    parts.append(arch2_out - arch2_in)

    for ry, rz in ((-14.6, 14.0), (-14.6, 21.5), (-13.8, 29.2), (-11.0, 38.0), (-6.3, 47.2), (0.0, 58.9), (+6.3, 47.2), (+11.0, 38.0), (+13.8, 29.2), (+14.6, 21.5), (+14.6, 14.0)):
        parts.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.40, axis="-X", anchor_mm=0.9).translate([X_EXT - 2.20, ry, rz]))

    parts.append(_build_roundel_vent_x(-17.2, 56.0, X_EXT, outward_sign=-1.0, r_outer=3.55))
    parts.append(_build_roundel_vent_x(+17.2, 56.0, X_EXT, outward_sign=-1.0, r_outer=3.55))

    for y_lo, y_hi in ((-42.0, -21.2), (+21.2, +42.0)):
        parts.append(_build_riveted_girdle_band_x(y_lo, y_hi, 31.8, 35.6, X_EXT, outward_sign=-1.0, proud_mm=2.60, n_bolts=4))
        parts.append(_build_riveted_girdle_band_x(y_lo, y_hi, 56.2, 60.0, X_EXT, outward_sign=-1.0, proud_mm=2.25, n_bolts=4))
    parts.append(_build_riveted_girdle_band_x(-42.2, +42.2, 62.4, LEDGE_Z, X_EXT, outward_sign=-1.0, proud_mm=2.15, n_bolts=12))

    for sy_w, y_face in ((-1.0, Y_EXT), (+1.0, Y_REAR_EXT)):
        parts.append(_build_riveted_girdle_band_y(X_EXT, x_stub_end, 31.8, 35.6, y_face, outward_sign=sy_w, proud_mm=2.55, n_bolts=2))
        parts.append(_build_riveted_girdle_band_y(X_EXT, x_stub_end, 56.2, 60.0, y_face, outward_sign=sy_w, proud_mm=2.20, n_bolts=2))
        parts.append(_build_riveted_girdle_band_y(X_EXT, x_stub_end, 62.4, LEDGE_Z, y_face, outward_sign=sy_w, proud_mm=2.15, n_bolts=2))

    end_wall = batch_union(parts)

    arch_thru_poly = pointed_arch_2d(ARCH_HALF_W, ARCH_SPRING_H, ARCH_APEX_H, n_arc=12)
    arch_thru_cut = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in arch_thru_poly], X_EXT - 6.0, X_INT + 4.0)

    in_cuts: List[mf.Manifold] = [arch_thru_cut]
    in_arch_out = extrude_yz_profile([(y, z + ARCH_Z0 - 0.5) for y, z in pointed_arch_2d(15.0, 19.2, 52.9, n_arc=12)], X_INT - 0.95, X_INT + 2.0)
    in_arch_in = extrude_yz_profile([(y, z + ARCH_Z0) for y, z in pointed_arch_2d(12.6, 18.8, 47.1, n_arc=12)], X_INT - 2.0, X_INT + 3.0)
    in_cuts.append(in_arch_out - in_arch_in)
    vp_x = [(-0.44, 0.24), (0.0, -0.64), (0.44, 0.24)]
    for gz in (18.0, 34.0, 50.0):
        in_cuts.append(extrude_xz_profile(vp_x, -30.5, +30.5).rotate([0.0, 90.0, 0.0]).translate([X_INT, 0.0, gz]))
    end_wall = batch_diff(end_wall, in_cuts)

    # CRISP FACETED BATTLEFORGE MASONRY CHIPS (ZERO blobby/ragged corner-strip gouges under 12-deg grazing!)
    # Every impact sits cleanly centered on flat solid masonry BETWEEN vertical edge armor-strips & rivets!
    dz_v = 2.4 if mirror_damage else 0.0
    end_wall, _ = run_battleforge_panel(
        end_wall,
        preset=BATTLE_PRESET,
        intensity=0.72,
        craters=[
            # Crisp faceted shell spall centered cleanly inside solid lower corner buttress face (clear of corner armor-plates!)
            ShellCraterSpec(center=(-86.0, Y_EXT - 3.3, 18.0 + dz_v), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.1, depth_mm=1.45, n_cracks=2, crack_len_mm=6.5, seed=battle_seed + 11),
            ShellCraterSpec(center=(-86.0, Y_REAR_EXT + 3.3, 18.8 - dz_v * 0.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.0, depth_mm=1.40, n_cracks=2, crack_len_mm=6.5, seed=battle_seed + 16),
            # Crisp small faceted concrete impact strictly centered inside `-X` mid buttress shafts (between vertical rivet strips!)
            ShellCraterSpec(center=(X_EXT - 2.1, +31.8, 45.0 - dz_v), inward_normal=(+1.0, 0.0, 0.0), radius_mm=2.9, depth_mm=1.35, n_cracks=2, crack_len_mm=6.0, seed=battle_seed + 13),
            ShellCraterSpec(center=(X_EXT - 2.1, -31.8, 42.8 + dz_v), inward_normal=(+1.0, 0.0, 0.0), radius_mm=2.7, depth_mm=1.30, n_cracks=2, crack_len_mm=5.5, seed=battle_seed + 17),
        ],
        bursts=[
            AutocannonBurstSpec(start=(X_EXT - 2.1, -31.8, 48.0), end=(X_EXT - 2.1, -31.8, 52.5), inward_normal=(+1.0, 0.0, 0.0), count=2, radius_mm=1.15, depth_mm=1.00, seed=battle_seed + 14),
        ],
        exclude_boxes=(
            (X_EXT - 5.5, X_INT + 3.0, -21.5, +21.5, 6.0, 62.5),                                        # Protect Gothic arch, rivets & roundels!
            (X_EXT - 5.5, X_INT + 3.0, -37.5, -26.0, 9.5, 27.0),                                        # Protect lower left louver!
            (X_EXT - 5.5, X_INT + 3.0, +26.0, +37.5, 9.5, 27.0),                                        # Protect lower right louver!
            (X_EXT - 5.5, X_INT + 3.0, -43.0, -36.5, 0.0, LEDGE_Z + 2.0),                               # Protect outer corner rivet edge-strips!
            (X_EXT - 5.5, X_INT + 3.0, +36.5, +43.0, 0.0, LEDGE_Z + 2.0),                               # Protect outer corner rivet edge-strips!
            (X_EXT - 5.5, X_INT + 3.0, -27.5, -23.0, 30.0, 60.0),                                       # Protect inner vertical buttress rivet strip!
            (X_EXT - 5.5, X_INT + 3.0, +23.0, +27.5, 30.0, 60.0),                                       # Protect inner vertical buttress rivet strip!
            (X_SEAM - 3.8, x_stub_end + 2.0, Y_EXT - 5.5, Y_REAR_EXT + 5.5, 0.0, LEDGE_Z + 2.0),       # Protect fold seam & outer edge rivets!
            (X_EXT - 4.5, x_stub_end + 1.0, Y_EXT - 5.5, Y_INT + 1.0, 37.5, 57.0),                      # Protect stub front upper louver!
            (X_EXT - 4.5, x_stub_end + 1.0, Y_REAR_INT - 1.0, Y_REAR_EXT + 5.5, 37.5, 57.0),            # Protect stub rear upper louver!
        ),
        x_ext_limit=X_EXT - 4.35,
        x_int_limit=x_stub_end - 0.01,
        edge_chip_depth_mm=1.15,
        surface_relief_mm=0.08,
        protect_z_planes=(0.0, LEDGE_Z),
        target_tris=90_000,
        seed=battle_seed + 1,
    )
    end_wall = (end_wall ^ box_xyz(X_EXT - 4.35, x_stub_end, Y_EXT - 4.25, Y_REAR_EXT + 4.25, 0.0, LEDGE_Z)) - arch_thru_cut
    # Enforce clean inner sweep recess (`X <= X_INT` across `Y = -35.85 .. +35.85`) so 11mm folded walls clear 1.20 mm!
    end_wall = end_wall - box_xyz(X_INT + 0.01, x_stub_end + 4.0, -y_stub_in + 0.02, +y_stub_in - 0.02, -1.0, LEDGE_Z + 5.0)
    return end_wall


def build_bifold_u_pier_pip(battle_seed: int = 6500, mirror_x: bool = False) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Assemble ONE complete 100% Wall-Entombed-Hinge 3-Panel Bi-Fold U-Pier (`Z = 0 .. 67.35 mm`):
      Returns `(pier_pip_union, end_wall_core, front_wing, rear_wing)` in world coordinates!
    """
    raw_end = _build_pier_end_wall_with_monolithic_corners(battle_seed=battle_seed, mirror_damage=mirror_x)
    raw_front = _build_pier_side_wing_raw(battle_seed=battle_seed + 10, mirror_damage=mirror_x)
    raw_rear = _build_pier_side_wing_raw(battle_seed=battle_seed + 25, mirror_damage=(not mirror_x)).mirror([0.0, 1.0, 0.0])

    end_plane = (X_SEAM - SEAM_HALF_GAP, 0.0, -1.0, 0.0)
    wing_plane = (X_SEAM + SEAM_HALF_GAP, 0.0, +1.0, 0.0)
    raw_end = clip_halfplane_2d(raw_end, *end_plane)
    raw_front = clip_halfplane_2d(raw_front, *wing_plane)
    raw_rear = clip_halfplane_2d(raw_rear, *wing_plane)

    # Bore BOTH entombed interior hinge sleeves (`HY = ±35.60`, 100% INSIDE the 11.0 mm bastion wall!)
    cyl_F = mf.Manifold.cylinder(HINGE_H + 4.0, R_CLR, R_CLR, 36).translate([HX_L, HY_LF, -1.5])
    cyl_R = mf.Manifold.cylinder(HINGE_H + 4.0, R_CLR, R_CLR, 36).translate([HX_L, HY_LR, -1.5])
    raw_end = batch_diff(raw_end, [cyl_F, cyl_R])
    raw_front = raw_front - cyl_F
    raw_rear = raw_rear - cyl_R

    # 5-Knuckle Beefy Entombed PIP Hinge (`knuckle_wall = 1.590 mm`, `30.5 deg` cones, ZERO under-arch protrusion!)
    hF_end, hF_wing = build_hidden_interior_pip_hinge(
        HX_L,
        HY_LF,
        total_h_mm=HINGE_H,
        n_knuckles=5,
        r_shaft_mm=R_SHAFT,
        r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE,
        r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H,
        radial_clear_mm=RADIAL_CLR,
        axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-150.0,
        even_arm_len_mm=9.5,
        even_arm_half_w_mm=3.0,
        even_clip_planes=[end_plane, (0.0, Y_EXT + 1.5, 0.0, +1.0), (0.0, HY_LF - 0.25, 0.0, -1.0)],
        odd_arm_angle_deg=-25.0,
        odd_arm_len_mm=9.5,
        odd_arm_half_w_mm=3.0,
        odd_clip_planes=[wing_plane, (0.0, Y_EXT + 1.5, 0.0, +1.0), (0.0, Y_INT - 0.15, 0.0, -1.0), (X_SEAM + 8.5, 0.0, -1.0, 0.0)],
        style="industrial",
        top_cap=True,
    )
    hR_end = hF_end.mirror([0.0, 1.0, 0.0])
    hR_wing = hF_wing.mirror([0.0, 1.0, 0.0])

    wall_end = keep_main_island(clamp_z0_flat(batch_union([raw_end, hF_end, hR_end])))
    wall_front = keep_main_island(clamp_z0_flat(batch_union([raw_front, hF_wing])))
    wall_rear = keep_main_island(clamp_z0_flat(batch_union([raw_rear, hR_wing])))

    if mirror_x:
        wall_end = keep_main_island(clamp_z0_flat(wall_end.mirror([1.0, 0.0, 0.0])))
        wall_front = keep_main_island(clamp_z0_flat(wall_front.mirror([1.0, 0.0, 0.0])))
        wall_rear = keep_main_island(clamp_z0_flat(wall_rear.mirror([1.0, 0.0, 0.0])))

    pier_pip = clean_nonempty_islands(batch_union([wall_end, wall_front, wall_rear]), min_vol=1.0)
    return pier_pip, wall_end, wall_front, wall_rear


# ==============================================================================
# 4. Drop-Lock v2 Bridge Deck + Beveled Merlon Caps & Transverse Deck Seams!
# ==============================================================================
def build_bridge_deck_dropin() -> mf.Manifold:
    """
    Build the monumental dead-flat `Z=0` Drop-Lock v2 Crenellated Girder Bridge Deck WITH
    ALL 4 MONOLITHIC BRIDGEHEAD PYLONS, 4-SIDED BEVELED MERLON CAPS & BOLD TRANSVERSE DECK SEAMS!
    """
    t = DECK_ROAD_Z                     # 8.80 mm roadway top (`Z_world = 76.20 mm`)
    x_end = abs(X_EXT)                  # 92.00 mm -> 184.0 mm total length!
    x_pier = abs(PIER_INNER_X)          # 51.00 mm
    y_road = DECK_Y_ROAD                # 28.80 mm
    y_par_out = DECK_Y_PAR_OUT          # 33.40 mm -> 66.80 mm sleek parapet width!
    y_girder = DECK_Y_GIRDER            # 32.00 mm
    y_pylon_in = 29.20
    y_pylon_out = abs(Y_EXT)            # 42.20 mm -> flush with massive 84.4 mm abutment piers!
    pylon_loc_h = PYLON_TOP_Z - (LEDGE_Z + DECK_SEAT_GAP)  # 29.40 mm local Z -> 96.80 mm world Z!

    # 1. Dead-flat Z=0 main roadway + girder + 4 Bridgehead Pylon footprint slab
    poly_deck = ensure_ccw([
        (-x_end, -y_pylon_out),
        (-x_pier, -y_pylon_out),
        (-x_pier, -y_girder),
        (+x_pier, -y_girder),
        (+x_pier, -y_pylon_out),
        (+x_end, -y_pylon_out),
        (+x_end, +y_pylon_out),
        (+x_pier, +y_pylon_out),
        (+x_pier, +y_girder),
        (-x_pier, +y_girder),
        (-x_pier, +y_pylon_out),
        (-x_end, +y_pylon_out),
    ])
    cs_d = mf.CrossSection([poly_deck])
    slab = batch_union([
        mf.Manifold.extrude(cs_d, t - 0.45),
        mf.Manifold.extrude(cs_d.offset(-0.40), 0.50).translate([0.0, 0.0, t - 0.50]),
    ])

    parapet_adds: List[mf.Manifold] = []
    pylon_adds: List[mf.Manifold] = []
    curb_adds: List[mf.Manifold] = []

    # 2. Central Span (`X = -51.0 .. +51.0`) 2-Tier Stepped Cornice, 9 Finer Riveted Corbel Brackets,
    #    & 8 Narrower Merlons WITH CRISP 4-SIDED BEVELED COPING CAPS!
    par_h_base = 7.6
    merlon_h = 14.8
    n_merlons = 8
    span_len = 2.0 * x_pier
    pitch_m = span_len / float(n_merlons)
    merlon_w = 8.10

    for sy in (-1.0, +1.0):
        ax = "-Y" if sy < 0 else "+Y"
        ax_in = "+Y" if sy < 0 else "-Y"
        y_g = sy * y_girder
        y_p = sy * y_par_out
        y_in_p = sy * y_road
        y_lo_p, y_hi_p = min(y_in_p, y_p), max(y_in_p, y_p)
        y_mid_p = 0.5 * (y_lo_p + y_hi_p)
        t_par = y_hi_p - y_lo_p

        y_step1 = sy * (y_girder + 0.70)
        y_corn_lip = sy * (y_par_out + 0.65)
        if sy < 0:
            yz_corn = [
                (y_in_p, 4.2), (y_g, 4.2), (y_step1, 5.4), (y_step1, 6.4),
                (y_corn_lip, 7.6), (y_corn_lip, t + 0.8), (y_p, t + 1.4), (y_in_p, t + 1.4),
            ]
        else:
            yz_corn = [
                (y_in_p, 4.2), (y_in_p, t + 1.4), (y_p, t + 1.4),
                (y_corn_lip, t + 0.8), (y_corn_lip, 7.6), (y_step1, 6.4), (y_step1, 5.4), (y_g, 4.2),
            ]
        parapet_adds.append(extrude_yz_profile(ensure_ccw(yz_corn), -x_pier, +x_pier))

        parapet_adds.append(beveled_y_plate(-x_pier + 0.2, +x_pier - 0.2, 0.0, 2.1, y_g, 1.05, outward_sign=sy, anchor_mm=1.4))
        parapet_adds.append(beveled_y_plate(-x_pier + 0.2, +x_pier - 0.2, t + 0.6, t + 2.8, y_p, 0.72, outward_sign=sy, anchor_mm=1.2))
        parapet_adds.append(beveled_y_plate(-x_pier + 0.3, +x_pier - 0.3, t + 0.5, t + 2.4, y_in_p, 0.45, outward_sign=-sy, anchor_mm=1.0))
        parapet_adds.append(box_xyz(-x_pier, +x_pier, y_lo_p, y_hi_p, t - 0.4, t + par_h_base))

        for i in range(n_merlons):
            mcx = -x_pier + (i + 0.5) * pitch_m
            m_poly = ensure_ccw([
                (mcx - merlon_w * 0.5 - 0.85, t + par_h_base - 0.4),
                (mcx + merlon_w * 0.5 + 0.85, t + par_h_base - 0.4),
                (mcx + merlon_w * 0.5 - 0.35, t + merlon_h - 1.5),
                (mcx - merlon_w * 0.5 + 0.35, t + merlon_h - 1.5),
            ])
            parapet_adds.append(extrude_xz_profile(m_poly, y_lo_p, y_hi_p))
            # CRISP 4-SIDED BEVELED MERLON COPING CAP (`0.52 mm` 40-deg flared stone cap on all 4 sides!)
            parapet_adds.append(
                chamfered_z_prism(merlon_w + 0.35, t_par + 1.05, 2.25, ch_xy=0.45, ch_bot=0.75, ch_top=0.58)
                .translate([mcx, y_mid_p, t + merlon_h - 2.25])
            )
            # Outer & Inner parapet stringcourse rivets
            for rx_m in (mcx - 2.4, mcx + 2.4):
                parapet_adds.append(support_free_hex_bolt(r_base=0.52, proud_mm=0.34, axis=ax, anchor_mm=0.8).translate([rx_m, y_p + sy * 0.70, t + 1.7]))
                parapet_adds.append(support_free_hex_bolt(r_base=0.48, proud_mm=0.30, axis=ax_in, anchor_mm=0.8).translate([rx_m, y_in_p - sy * 0.42, t + 1.5]))

        for j in range(n_merlons + 1):
            sx = max(-x_pier + 1.2, min(+x_pier - 1.2, -x_pier + j * pitch_m))
            y_br_bot = y_g + sy * 0.85
            y_br_out = y_p + sy * 1.25
            if sy < 0:
                yz_br = [
                    (y_in_p, 0.0), (y_br_bot, 0.0), (y_br_bot, 2.0),
                    (y_br_out, 6.2), (y_br_out, t + par_h_base - 0.25),
                    (y_p - sy * 0.4, t + par_h_base - 0.25), (y_in_p, t + 1.8),
                ]
            else:
                yz_br = [
                    (y_in_p, 0.0), (y_in_p, t + 1.8),
                    (y_p - sy * 0.4, t + par_h_base - 0.25), (y_br_out, t + par_h_base - 0.25),
                    (y_br_out, 6.2), (y_br_bot, 2.0), (y_br_bot, 0.0),
                ]
            parapet_adds.append(extrude_yz_profile(ensure_ccw(yz_br), sx - 0.92, sx + 0.92))
            for bz, y_r in ((1.1, y_br_bot), (t + 1.7, y_br_out), (t + par_h_base * 0.72, y_br_out)):
                parapet_adds.append(support_free_hex_bolt(r_base=0.54, proud_mm=0.34, axis=ax, anchor_mm=0.8).translate([sx, y_r, bz]))

        # Raised bolted industrial steel roadway curb border (`Y = ±26.9 .. ±28.8`, height `0.78 mm < 1.0 mm`!)
        curb_adds.append(
            chamfered_z_prism(2.0 * x_end - 1.2, 1.90, 0.84, ch_xy=0.32, ch_top=0.34)
            .translate([0.0, sy * 27.85, t - 0.12])
        )
        for bx_c in np.linspace(-84.5, +84.5, 12):
            curb_adds.append(
                chamfered_z_prism(3.2, 2.05, 0.22, ch_xy=0.25, ch_top=0.14)
                .translate([float(bx_c), sy * 27.85, t + 0.56])
            )
            curb_adds.append(
                support_free_hex_bolt(r_base=0.56, proud_mm=0.22, axis="+Z", anchor_mm=0.6)
                .translate([float(bx_c), sy * 27.90, t + 0.70])
            )

    # 3. 4 MONOLITHIC BRIDGEHEAD PYLON TOWERS WITH DETAILED RECESSED ARMOR HATCH ROOFS!
    for sx_s in (-1.0, +1.0):
        px0 = min(sx_s * x_pier, sx_s * x_end)
        px1 = max(sx_s * x_pier, sx_s * x_end)
        x_outer_end = sx_s * x_end
        for sy_s in (-1.0, +1.0):
            py0 = min(sy_s * y_pylon_in, sy_s * y_pylon_out)
            py1 = max(sy_s * y_pylon_in, sy_s * y_pylon_out)
            y_outer = sy_s * y_pylon_out
            y_inner = sy_s * y_pylon_in
            cx_p, cy_p = 0.5 * (px0 + px1), 0.5 * (py0 + py1)
            lx_p, ly_p = (px1 - px0), (py1 - py0)

            p_blk = box_xyz(px0, px1, py0, py1, 0.0, pylon_loc_h - 1.8)
            p_cap = (
                chamfered_z_prism(lx_p + 1.4, ly_p + 1.4, 4.0, ch_xy=0.75, ch_bot=1.15, ch_top=0.85)
                .translate([cx_p, cy_p, pylon_loc_h - 4.0])
            )
            sh_y1 = beveled_y_plate(sx_s * 59.0 - 5.2, sx_s * 59.0 + 5.2, 0.0, pylon_loc_h - 3.6, y_outer, 1.55, outward_sign=sy_s, anchor_mm=1.4)
            sh_y2 = beveled_y_plate(sx_s * 86.0 - 4.2, sx_s * 86.0 + 4.2, 0.0, pylon_loc_h - 3.6, y_outer, 1.55, outward_sign=sy_s, anchor_mm=1.4)
            sh_x = beveled_x_plate(sy_s * 35.5 - 5.4, sy_s * 35.5 + 5.4, 0.0, pylon_loc_h - 3.6, x_outer_end, 1.55, outward_sign=sx_s, anchor_mm=1.4)
            band_y = _build_riveted_girdle_band_y(px0 + 0.5, px1 - 0.5, 10.2, 13.8, y_outer, outward_sign=sy_s, proud_mm=1.45, n_bolts=6)
            band_x = _build_riveted_girdle_band_x(py0 + 0.5, py1 - 0.5, 10.2, 13.8, x_outer_end, outward_sign=sx_s, proud_mm=1.45, n_bolts=3)
            # Crisp stepped architectural base cornice meeting the pier cornice belt tightly (`Z = 0 .. 3.0`)!
            base_y = beveled_y_plate(px0 + 0.2, px1 - 0.2, 0.0, 3.0, y_outer, 1.35, outward_sign=sy_s, anchor_mm=1.4)
            base_x = beveled_x_plate(py0 + 0.2, py1 - 0.2, 0.0, 3.0, x_outer_end, 1.35, outward_sign=sx_s, anchor_mm=1.4)

            pylon_raw = batch_union([p_blk, p_cap, sh_y1, sh_y2, sh_x, band_y, band_x, base_y, base_x])

            cof_cuts: List[mf.Manifold] = []
            for x0c, x1c, yc0, yc1, z0c, z1c, s_o in (
                (px0 + 9.5, px1 - 9.5, y_outer - (1.5 if sy_s < 0 else -0.85), y_outer + (0.85 if sy_s < 0 else 1.5), 15.2, 23.2, sy_s),
                (px0 + 6.0, px1 - 6.0, y_inner - (0.85 if sy_s < 0 else 1.5), y_inner + (1.5 if sy_s < 0 else 0.85), 12.2, 23.2, -sy_s),
            ):
                ya_c, yb_c = min(yc0, yc1), max(yc0, yc1)
                dz_c = (yb_c - ya_c) * 1.28
                if s_o < 0:
                    yz_c = [(ya_c, z0c), (yb_c, z0c), (yb_c, z1c - 1.0), (ya_c, z1c - 1.0 + dz_c)]
                else:
                    yz_c = [(ya_c, z0c), (yb_c, z0c), (yb_c, z1c - 1.0 + dz_c), (ya_c, z1c - 1.0)]
                cof_cuts.append(extrude_yz_profile(ensure_ccw(yz_c), x0c, x1c))

            roof_well = box_xyz(px0 + 2.6, px1 - 2.6, py0 + 2.4, py1 - 2.4, pylon_loc_h - 1.05, pylon_loc_h + 2.0)
            cof_cuts.append(roof_well)
            pylon_carved = batch_diff(pylon_raw, cof_cuts)

            roof_details: List[mf.Manifold] = [pylon_carved]
            for dx_h in (-lx_p * 0.21, +lx_p * 0.21):
                hx_c = cx_p + dx_h
                roof_details.append(
                    chamfered_z_prism(lx_p * 0.36, ly_p - 5.8, 0.75, ch_xy=0.35, ch_top=0.30)
                    .translate([hx_c, cy_p, pylon_loc_h - 1.10])
                )
                for rx_t in (-4.2, 0.0, +4.2):
                    roof_details.append(
                        chamfered_z_prism(1.10, ly_p - 7.2, 0.35, ch_xy=0.20, ch_top=0.18)
                        .translate([hx_c + rx_t, cy_p, pylon_loc_h - 0.45])
                    )
                for bx_h in (-lx_p * 0.14, +lx_p * 0.14):
                    for by_h in (-ly_p * 0.18, +ly_p * 0.18):
                        roof_details.append(
                            support_free_hex_bolt(r_base=0.52, proud_mm=0.28, axis="+Z", anchor_mm=0.6)
                            .translate([hx_c + bx_h, cy_p + by_h, pylon_loc_h - 0.40])
                        )
            ax_po = "-Y" if sy_s < 0 else "+Y"
            roof_details.append(beveled_y_plate(px0 + 11.2, px1 - 11.2, 16.4, 21.2, y_outer - sy_s * 0.82, 0.55, outward_sign=sy_s, anchor_mm=0.9))
            for bx_p in (px0 + 13.0, px1 - 13.0):
                for bz_p in (17.4, 20.2):
                    roof_details.append(support_free_hex_bolt(r_base=0.50, proud_mm=0.30, axis=ax_po, anchor_mm=0.8).translate([bx_p, y_outer - sy_s * 0.28, bz_p]))

            pylon_adds.append(batch_union(roof_details))

    # 4. Crisp Faceted Concrete Impacts STRICTLY on Outer Parapet Merlons (ZERO ragged pylon corner gouges!)
    walls_upper = batch_union(parapet_adds + pylon_adds)
    walls_scarred, _ = apply_macro_battle_damage(
        walls_upper,
        craters=[
            ShellCraterSpec(center=(-25.5, -y_par_out - 0.25, t + 9.2), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.2, depth_mm=1.5, n_cracks=2, crack_len_mm=6.5, seed=6571),
            ShellCraterSpec(center=(+12.8, -y_par_out - 0.25, t + 8.8), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.4, depth_mm=1.6, n_cracks=2, crack_len_mm=7.5, seed=6572),
            ShellCraterSpec(center=(+25.5, +y_par_out + 0.25, t + 9.2), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.2, depth_mm=1.5, n_cracks=2, crack_len_mm=6.5, seed=6573),
            ShellCraterSpec(center=(-13.0, +y_par_out + 0.25, t + 8.8), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.1, depth_mm=1.45, n_cracks=2, crack_len_mm=6.5, seed=6576),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-6.5, -y_par_out - 0.1, t + 10.2), end=(+5.0, -y_par_out - 0.1, t + 8.2), inward_normal=(0.0, +1.0, 0.0), count=3, radius_mm=1.25, depth_mm=1.05, seed=6574),
            AutocannonBurstSpec(start=(+4.5, +y_par_out + 0.1, t + 10.0), end=(-6.0, +y_par_out + 0.1, t + 8.4), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.20, depth_mm=1.00, seed=6577),
        ],
    )

    # 5. CRISP BOLD TRANSVERSE DECK-PLATE SEAMS & FRAMED TREAD-PLATE PANELS (Concept Art Match!)
    road_cuts: List[mf.Manifold] = []
    vp_maj = [(-0.56, 0.24), (0.0, -0.62), (0.56, 0.24)]
    vp_pan = [(-0.36, 0.20), (0.0, -0.44), (0.36, 0.20)]

    # 9 bold transverse bridge-deck steel expansion seams cleanly spaced every ~18.5 mm across the entire roadway!
    deck_bays_x = [-91.5, -72.0, -51.0, -34.0, -17.0, 0.0, +17.0, +34.0, +51.0, +72.0, +91.5]
    for gx in deck_bays_x[1:-1]:
        road_cuts.append(extrude_xz_profile(vp_maj, -26.8, +26.8).translate([gx, 0.0, t]))
    for gy in (-24.8, 0.0, +24.8):
        road_cuts.append(extrude_yz_profile(vp_maj, -x_end + 1.0, +x_end - 1.0).translate([0.0, gy, t]))
    for bi in range(len(deck_bays_x) - 1):
        xa, xb = deck_bays_x[bi] + 2.2, deck_bays_x[bi + 1] - 2.2
        if (xb - xa) < 8.0:
            continue
        for sy_l in (-1.0, +1.0):
            ya, yb = (2.4, 22.2) if sy_l > 0 else (-22.2, -2.4)
            road_cuts.append(extrude_xz_profile(vp_pan, ya, yb).translate([xa, 0.0, t]))
            road_cuts.append(extrude_xz_profile(vp_pan, ya, yb).translate([xb, 0.0, t]))
            road_cuts.append(extrude_yz_profile(vp_pan, xa, xb).translate([0.0, ya, t]))
            road_cuts.append(extrude_yz_profile(vp_pan, xa, xb).translate([0.0, yb, t]))
        cx_b = 0.5 * (xa + xb)
        for sy_g in (-1.0, +1.0):
            for dx_g in (-2.8, 0.0, +2.8):
                road_cuts.append(extrude_xz_profile(vp_pan, sy_g * 25.1, sy_g * 26.5).translate([cx_b + dx_g, 0.0, t]))

    slab_grooved = batch_diff(slab, road_cuts)
    deck_joined = batch_union([slab_grooved, walls_scarred, *curb_adds])

    # 6. 4 Symmetric Drafted Drop-Lock v2 Sockets Centered Under the 4 Bridgehead Pylons (`X = ±65.0, Y = ±36.8`)!
    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=9.0,
        base_wid_mm=2.6,
        top_len_mm=6.6,
        top_wid_mm=1.2,
        height_mm=3.2,
        clearance_mm=0.48,
        lead_in_mm=0.40,
        extra_top_mm=0.55,
    )
    bot_cuts: List[mf.Manifold] = []
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            bot_cuts.append(sock_p.translate([sx * abs(BOSS_L_X), sy * abs(BOSS_L_Y_F), 0.0]))

    # 7. 2 Completely Hidden Interior-Soffit `38 deg` Pyramidal Finger-Lift Grips (`X = 0, Y = ±23.0`)!
    def _blind_soffit_grip(w_x: float = 24.0, w_y: float = 5.4, h_z: float = 3.6) -> mf.Manifold:
        hx, hy = w_x * 0.5, w_y * 0.5
        tx, ty = max(1.0, hx - h_z * 0.85), max(0.4, hy - h_z * 0.85)
        r_sub = np.asarray([[-hx, -hy, -0.4], [hx, -hy, -0.4], [hx, hy, -0.4], [-hx, hy, -0.4]], dtype=np.float64)
        r_z0 = np.asarray([[-hx, -hy, 0.02], [hx, -hy, 0.02], [hx, hy, 0.02], [-hx, hy, 0.02]], dtype=np.float64)
        r_top = np.asarray([[-tx, -ty, h_z], [tx, -ty, h_z], [tx, ty, h_z], [-tx, ty, h_z]], dtype=np.float64)
        return loft_rings_manifold([r_sub, r_z0, r_top], cap_start=True, cap_end=True)

    bot_cuts.append(_blind_soffit_grip().translate([0.0, -23.0, 0.0]))
    bot_cuts.append(_blind_soffit_grip().translate([0.0, +23.0, 0.0]))

    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_joined, bot_cuts)))

    # 8. Upright 26.0 mm `COSPLAY / DAD 3D` Armorer's Shield on dead-flat Z=0 underside!
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, 0.0, 26.0, 0.92)))
    return deck


# ==============================================================================
# 5. Master Expo Kit Assembly & Mandatory Kinematic Verification
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build BOTH 100% Wall-Entombed-Hinge 3-Panel Bi-Fold U-Piers (`Z = 0 .. 67.35 mm`)!
    pier_L_pip, wall_L_end, wall_L_front, wall_L_rear = build_bifold_u_pier_pip(battle_seed=6500, mirror_x=False)
    pier_R_pip, wall_R_end, wall_R_front, wall_R_rear = build_bifold_u_pier_pip(battle_seed=6540, mirror_x=True)
    both_piers = batch_union([pier_L_pip, pier_R_pip])

    # 2. Build BOTH Silky-Smooth 88-Segment Continuous Full-Span Curved Steel Arch Trusses!
    arch_flat, arch_front_seat = build_continuous_arch_truss()
    arch_rear_seat = arch_front_seat.rotate([0.0, 0.0, 180.0])
    both_arches_seat = batch_union([arch_front_seat, arch_rear_seat])

    # 3. Build Drop-Lock v2 Crenellated Girder Bridge Deck + 4 Detailed Monolithic Bridgehead Pylons!
    deck = build_bridge_deck_dropin()
    deck_seated = deck.translate([0.0, 0.0, LEDGE_Z + DECK_SEAT_GAP])

    # 4. Build 2 Removable Print-Flat Riveted Inspection-Grate + Gothic Louver Shutters!
    sh_flat, sh_up_x = build_inspection_grate_shutter()
    sh_L_seat = sh_up_x.translate([X_EXT + 0.90, 0.0, ARCH_Z0 + SHUTTER_CLR])
    sh_R_seat = sh_up_x.rotate([0.0, 0.0, 180.0]).translate([-X_EXT - 0.90, 0.0, ARCH_Z0 + SHUTTER_CLR])

    # 5. MANDATORY 10-ANGLE BI-FOLD COLLISION SWEEP FOR BOTH 3-PANEL U-PIERS (WITH SHUTTERS CAPTIVE!)
    angles_10 = [0.0, 10.0, 20.0, 30.0, 45.0, 60.0, 75.0, 82.0, 86.0, 90.0]
    wall_L_end_sh = batch_union([wall_L_end, sh_L_seat])
    wall_R_end_sh = batch_union([wall_R_end, sh_R_seat])

    max_clash_L, sweep_L = verify_multi_part_sweep(
        lambda ang: [
            wall_L_end_sh,
            rotate_around_z(wall_L_front, HX_L, HY_LF, +ang),
            rotate_around_z(wall_L_rear, HX_L, HY_LR, -ang),
        ],
        angles_10,
        label_prefix="deg",
    )
    max_clash_R, sweep_R = verify_multi_part_sweep(
        lambda ang: [
            wall_R_end_sh,
            rotate_around_z(wall_R_front, -HX_L, HY_LF, -ang),
            rotate_around_z(wall_R_rear, -HX_L, HY_LR, +ang),
        ],
        angles_10,
        label_prefix="deg",
    )
    max_fold_clash = max(max_clash_L, max_clash_R)
    fold_sweep = {k: round(max(sweep_L[k], sweep_R[k]), 6) for k in sweep_L}

    # 6. MANDATORY 25-STEP CONTINUOUS +Z EXTRACTION SWEEP (Bridge Deck against Piers + Seated Arches!)
    substructure = batch_union([both_piers, both_arches_seat])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, substructure, max_dz_mm=160.0)
    arch_horz_clash = max(
        0.0 if (both_arches_seat ^ batch_union([pier_L_pip.translate([-dx, 0.0, 0.0]), pier_R_pip.translate([+dx, 0.0, 0.0])])).is_empty()
        else abs(float((both_arches_seat ^ batch_union([pier_L_pip.translate([-dx, 0.0, 0.0]), pier_R_pip.translate([+dx, 0.0, 0.0])])).volume()))
        for dx in (0.0, 0.5, 1.5, 3.0, 6.0)
    )
    if arch_horz_clash > 1e-4:
        ext_pass = False
        max_ext_clash = round(max(max_ext_clash, arch_horz_clash), 6)

    # 7. MANDATORY SHUTTER SEATED CLASH CHECK!
    sh_clash = sum(
        0.0 if (sm ^ both_piers).is_empty() else abs(float((sm ^ both_piers).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )

    # 8. COMPLETE FLAT-PACK TRAVEL STATE (Panel 4 / vs_concept Panel 3):
    #    Includes BOTH folded bi-fold U-piers (w/ shutters captive inside, 28.4 mm thin!)
    #    + the full central Crenellated Girder Bridge Deck & Pylons (`29.4 mm` flat height!)
    #    + BOTH flat Curved Steel Arch Trusses (`6.0 mm` ultra-thin!) neatly nested together!
    pier_L_folded = batch_union([
        wall_L_end, sh_L_seat,
        rotate_around_z(wall_L_front, HX_L, HY_LF, +90.0),
        rotate_around_z(wall_L_rear, HX_L, HY_LR, -90.0),
    ])
    pier_R_folded = batch_union([
        wall_R_end, sh_R_seat,
        rotate_around_z(wall_R_front, -HX_L, HY_LF, -90.0),
        rotate_around_z(wall_R_rear, -HX_L, HY_LR, +90.0),
    ])

    def _center_flat_pier(m: mf.Manifold, rot_z: float) -> mf.Manifold:
        mr = m.rotate([0.0, 0.0, rot_z])
        bb = mr.bounding_box()
        return clamp_z0_flat(mr.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), 0.0]))

    fL_c = _center_flat_pier(pier_L_folded, +90.0)
    fR_c = _center_flat_pier(pier_R_folded, -90.0)
    bb_fL = fL_c.bounding_box()
    w_fL = float(bb_fL[3] - bb_fL[0])
    folded_thick = round(float(bb_fL[4] - bb_fL[1]), 2)  # Exact folded pier thickness (~28.4 mm!)

    # Arrange complete flat-pack travel kit cleanly on Z=0:
    # Back row (Y = +44): Folded Left Pier + Folded Right Pier side-by-side (`28.4 mm` thin!)
    # Front row (Y = -24): Full Drop-Lock Crenellated Girder Bridge Deck lying dead-flat (`29.4 mm` low!)
    # Foreground (Y = -98): Both Curved Steel Arch Trusses lying dead-flat side-by-side (`6.0 mm` thin!)
    folded_m = batch_union([
        fL_c.translate([-(w_fL * 0.5 + 4.5), +46.0, 0.0]),
        fR_c.translate([+(w_fL * 0.5 + 4.5), +46.0, 0.0]),
        clamp_z0_flat(deck).translate([0.0, -24.0, 0.0]),
        arch_flat.translate([-58.0, -96.0, 0.0]),
        arch_flat.translate([+58.0, -96.0, 0.0]),
    ])

    # 9. SHOWCASE (Shutters IN) & OPEN SHUTTERS (Popped out neatly flat on Z=0 in foreground!)
    showcase_m = batch_union([both_piers, both_arches_seat, deck_seated, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        both_piers,
        both_arches_seat,
        deck_seated,
        sh_flat.rotate([0.0, 0.0, -90.0]).translate([-122.0, -8.0, 0.0]),
        sh_flat.translate([-14.0, -72.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": WALL_H_DECK,
        "hero_azim_deg": -40.0,
        "rear_azim_deg": 162.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e05_pier_left_pip": pier_L_pip,
            "e05_pier_right_pip": pier_R_pip,
            "e05_bridge_deck_dropin": deck,
            "e05_arch_truss_front": arch_flat,
            "e05_arch_truss_rear": arch_flat,
            "e05_shutter_pierL": sh_flat,
            "e05_shutter_pierR": sh_flat,
        },
        "pip_keys": ("e05_pier_left_pip", "e05_pier_right_pip"),
        "floor_keys": ("e05_bridge_deck_dropin",),
        "shutter_keys": ("e05_shutter_pierL", "e05_shutter_pierR"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(sh_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
        },
    }
