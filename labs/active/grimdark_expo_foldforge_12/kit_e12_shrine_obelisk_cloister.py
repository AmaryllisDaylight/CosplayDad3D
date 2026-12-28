#!/usr/bin/env python3
"""
Expo FoldForge Kit `E12` — Foldable Shrine Obelisk Cloister (Cycle 5 — Final Pre-Ship Museum Polish)
====================================================================================================
Cycle 5 Museum-Grade Polish & Artifact Cleanup:
  1. [Monumental Obelisk Centerpiece & Thicker Flanking Tapered Pylons]:
       - Deepened central obelisk forward projection (`Y = -15.00` plinth, `-14.50 -> -12.20` shaft,
         bold `1.35 mm` chamfered vertical arrises, deeper `3.05 mm` recessed relief field with
         `2.80 mm` proud crisp geometric chevrons & faceted diamond-lozenge medallion + tall
         17.3 mm faceted 4-sided pyramidion spire to `Z = 131.5 mm`!).
       - Thickened the upper taper of both flanking chamfered-square broken obelisk pylons
         (`width 11.7 -> 9.3 mm`, front `Y = -13.4 -> -9.6 mm`) for monumental centerpiece presence!
  2. [Hairline Pilaster-Masked Seams & 100% Flush Beak-Free Folded Spine (Panels 2, 4 & 6)]:
       - Tightened fold seam clearance to a hairline `SEAM_GAP = 0.17 mm` (`0.34 mm` stone joint!)
         and aligned both interior & exterior seam exits flush against stepped vertical pilaster
         shadow edges (masking rear hinge seams in Panel 2 & interior seams in Panel 6!).
       - Trimmed/blunted the sharp acute scarf beaks on Left Wing's exterior plinth, mid belt, and
         upper cornice at `u <= -13.0 mm` so the `+50.6 deg` box-sealing folded travel block in
         Panel 4 is 100% dead-flush with ZERO protruding edge tabs, ZERO bottom-left lip, and
         ZERO exposed hinge cylinders (`0.000000 mm^3` clash across all 10 fold steps & 25 +Z lifts)!
  3. [Crisp Faceted Stone-Spall BattleForge Cleanup (ZERO Dark Stair Pits or Jagged Patches!)]:
       - Removed soft concave crater dimples & the dark stair-riser pit from C4; replaced them
         with razor-crisp geometric 6-facet angular stone-spall bevels (`<= 39 deg` upper brow),
         clean tread-edge 45-deg nosing spalls, diagonal masonry fracture cracks, and crisp
         BattleForge stone edge wear (`intensity = 0.56`)!
  4. [Deeper Side-Wing Doorway Lintels, Deep Alcove Reveals, Stepped Pier Capitals & Segmented Coping]:
       - Deepened overhanging doorway lintel entablatures (`+2.52 mm` proud, `37 deg` corbel) and
         recessed vertical stone-slat louver doors `3.90 mm` deep inside double-stepped jambs!
       - Upgraded both front wing terminal piers with **3-tier stepped monumental temple capitals**
         (necking collar + corbeled echinus flare + chamfered abacus) and segmented upper wall
         coping into distinct individually beveled ashlar capstones!
  5. [Sharpened Stair Cheek Cap Stones, Accentuated Plinth Step & Deepened Flagstone Grooves]:
       - Sharpened every stair cheek stringer capstone with crisp `+0.70 mm` double-beveled lips,
         accentuated the bottom dais ground plinth step (`+5.6 mm` flared base!), and deepened all
         Z=52.0 flagstone paving & curb grooves (`0.78 mm` deep) for effortless tabletop wash/drybrush!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import CrackSpec
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_y_plate,
)

from expo_12_common import (
    build_drop_lock_v2_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    clean_nonempty_islands,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E12"
SLUG = "e12_shrine_obelisk_cloister"
TITLE = "Foldable Shrine Obelisk Cloister"
GENRE = "Sanctuary"
COLOR_HEX = "#7B776F"
BATTLE_PRESET = "gothic_stone"
EXPECTED_BALCONY_Z_MM = 52.0

# ==============================================================================
# 1. Master Dimensions & Hidden-Hinge Kinematic Envelope
# ==============================================================================
CENTER_HALF_W = 48.0          # 96.0 mm wide monolithic sanctuary back wall
WING_LEN = 79.0               # 120-deg angled wings (~176 mm overall width, 1plate=True!)
V_EXT_CORE = +4.20            # Exterior flat stone back plane
V_EXT_MAX = +6.65             # Heavy 3-tier exterior horizontal plinth & bold exterior cornices
V_INT_CORE = -4.20            # Interior flat stone sanctuary plane (8.40 mm solid core!)
V_INT_WING_MIN = -6.75        # Deep `+2.52 mm` overhanging portal doorway lintel cornice!
V_EXT_REF = V_EXT_CORE        # Reference plane for 120-deg miter bisectors

WING_WALL_H = 98.5            # Side wing segmented coping height
PIER_TOP_H = 100.4            # Front terminal piers w/ 3-tier stepped capitals (flush folded top!)
CENTER_WALL_H = 100.5         # Center wall main cornice height
OBELISK_TOP_H = 131.5         # Tall dramatic faceted 4-sided pyramidion apex!

# Ground-Level Drop-Lock v2 Foundation Pads & Raised Ritual Altar Dais (`Z = 52.0 mm`)
LEDGE_Z = 2.80
DECK_SEAT_GAP = 0.05
DECK_SEAT_Z = LEDGE_Z + DECK_SEAT_GAP  # 2.85 mm
DAIS_TOP_Z = 52.00
DAIS_LOCAL_H = DAIS_TOP_Z - DECK_SEAT_Z  # 49.15 mm

V_DAIS_EDGE = -7.20           # Dais inner perimeter (+0.45 mm clear of ALL bold lintels on +Z lift!)
V_CORBEL_TIP = -10.30         # Ground foundation corbel pad inward reach
V_BOSS = -9.05                # Drafted Drop-Lock v2 boss center (`1.85 mm` solid Z=0 rim!)

# Flanking Wall Deep Double-Stepped Rectangular Stepped-Lintel Shrine Portals (`|u| = 49.0 mm`)
ALCOVE_U_ABS = 49.0
ALCOVE_HALF_W = 10.60         # 21.2 mm clear opening
ALCOVE_Z0 = 52.40
ALCOVE_TOP_Z = 83.40          # 31.0 mm clear height
ALCOVE_CORNER_CHAMFER = 2.20

# Concealed Under-Dais 5-Knuckle PLA Tough+ PIP Hinges (`Z = 0 .. 40.5 mm`, 100% UNDER Z=52 Dais!)
R_SHAFT = 4.68
R_BAND = 4.86
R_PIN_BASE = 2.48
R_PIN_TIP = 0.55
CONE_H = 2.75
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_BAND + RADIAL_CLR + 0.06  # 5.42 mm bore clearance
HINGE_H = 40.50               # 5 knuckles (kh = 8.10 mm), top cap @ 41.75 mm -> hidden inside dais dome!
HINGE_N_KNUCKLES = 5

# Hairline Pilaster-Masked Seams & Flush Beak-Free Box-Sealing Folded Spine!
U_CUT_L = -32.20
V_HL = -11.40
U_SCARF_L_EXT = -13.20        # Scarf crosses v=+4.20 at -13.20; flush vertical trim at u=-13.0 eliminates beaks!
U_FLUSH_L_MOV = -13.00        # Flush vertical spine stop plane on folded Left Wing (ZERO protruding tabs/lip!)
HY_R = -12.80
U_SEAM_R_EXT = +9.20          # Aligned cleanly along stepped exterior corner pilaster edge!
SEAM_GAP = 0.17               # Tight 0.34 mm hairline stone masonry joint!

# Front Dais & Integrated Two-Flight Altar Staircase
Y_STAIR_TOP = -76.00          # Preserves >= 60 mm inscribed flat base even with deeper obelisk!
Y_STAIR_MID = -85.60
Y_STAIR_BOT = -98.00
STAIR_HALF_W = 24.50


# ==============================================================================
# 2. Masonry, Crisp Faceted Stone-Spall Bevels, Monumental Obelisk & Thick Pylons
# ==============================================================================
def _carve_ashlar_courses(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    *,
    v_ext: float = V_EXT_CORE,
    v_int: float = V_INT_CORE,
    course_h: float = 6.6,
    block_w: float = 14.0,
    do_ext: bool = True,
    do_int: bool = True,
    seed: int = 1201,
) -> List[mf.Manifold]:
    """Crisp `<= 38 deg` support-free running-bond ashlar mortar V-grooves."""
    rng = np.random.default_rng(seed)
    cuts: List[mf.Manifold] = []
    vp_e = [(v_ext + 0.30, -0.34), (v_ext - 0.58, 0.0), (v_ext + 0.30, +0.98)]
    vp_i = [(v_int - 0.30, -0.34), (v_int + 0.58, 0.0), (v_int - 0.30, +0.98)]

    z = z0 + course_h
    row = 0
    while z < z1 - 1.2:
        if do_ext:
            cuts.append(extrude_yz_profile(vp_e, u0, u1).translate([0.0, 0.0, z]))
        if do_int:
            cuts.append(extrude_yz_profile(vp_i, u0, u1).translate([0.0, 0.0, z]))
        zb = z - course_h
        vx = u0 + (block_w * 0.48 if row % 2 == 1 else 0.0) + float(rng.uniform(2.5, 5.5))
        while vx < u1 - 2.8:
            if do_ext:
                v_ve = [(vx - 0.46, v_ext + 0.38), (vx, v_ext - 0.64), (vx + 0.46, v_ext + 0.38)]
                cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_ve)]), course_h + 0.1).translate([0.0, 0.0, zb]))
            if do_int:
                v_vi = [(vx - 0.46, v_int - 0.38), (vx, v_int + 0.64), (vx + 0.46, v_int - 0.38)]
                cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_vi)]), course_h + 0.1).translate([0.0, 0.0, zb]))
            vx += block_w * float(rng.uniform(0.84, 1.16))
        z += course_h
        row += 1
    return cuts


def _build_angular_edge_chip(
    u_c: float,
    v_edge: float,
    z_top: float,
    w_mm: float = 5.4,
    drop_z_mm: float = 2.2,
    depth_v_mm: float = 2.6,
    v_inward_sign: float = +1.0,
) -> mf.Manifold:
    """Crisp faceted angular stone edge chisel chip (open-top -> 0.0% overhang!)."""
    hw = w_mm * 0.5
    s = float(v_inward_sign)
    r0 = np.asarray([
        [u_c - hw, v_edge - s * 3.5, z_top - drop_z_mm * 0.85],
        [u_c - hw * 0.12, v_edge - s * 3.5, z_top - drop_z_mm * 1.15],
        [u_c + hw, v_edge - s * 3.5, z_top - drop_z_mm * 0.55],
        [u_c + hw, v_edge - s * 3.5, z_top + 4.0],
        [u_c - hw, v_edge - s * 3.5, z_top + 4.0],
    ], dtype=np.float64)
    r1 = np.asarray([
        [u_c - hw * 0.55, v_edge + s * depth_v_mm, z_top + 0.25],
        [u_c - hw * 0.08, v_edge + s * depth_v_mm, z_top - drop_z_mm * 0.22],
        [u_c + hw * 0.52, v_edge + s * depth_v_mm, z_top + 0.30],
        [u_c + hw * 0.52, v_edge + s * depth_v_mm, z_top + 4.0],
        [u_c - hw * 0.55, v_edge + s * depth_v_mm, z_top + 4.0],
    ], dtype=np.float64)
    return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)


def _build_faceted_stone_spall_y(
    u_center: float,
    z_center: float,
    v_surface: float,
    inward_sign: float = -1.0,
    w_mm: float = 5.4,
    h_mm: float = 4.0,
    depth_mm: float = 1.45,
    seed: int = 1,
) -> mf.Manifold:
    """
    Cycle 5 Crisp Faceted 6-Plane Cleaved Stone Spall Bevel (`<= 38 deg` upper brow -> 0% ov!):
    Replaces soft vertex-displaced circular craters with museum-clean sharp angular stone cleavage!
    """
    rng = np.random.default_rng(seed)
    n_pts = 6
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + rng.uniform(-0.22, 0.22, size=n_pts)
    radii = rng.uniform(0.76, 1.10, size=n_pts)
    s = float(inward_sign)

    def _poly_ring(v_off: float, scale: float, z_drop_top: float, u_bias: float = 0.0) -> np.ndarray:
        pts = []
        for a, r in zip(angs, radii):
            du = 0.5 * w_mm * scale * r * math.cos(a) + u_bias
            dz = 0.5 * h_mm * scale * r * math.sin(a)
            if dz > 0.0:
                dz = max(0.15, dz - z_drop_top * (dz / max(0.5, 0.5 * h_mm)))
            pts.append([u_center + du, v_surface + s * v_off, z_center + dz])
        return np.asarray(pts, dtype=np.float64)

    ub = float(rng.uniform(-0.4, 0.4))
    r_out = _poly_ring(-2.6, 1.12, 0.0, 0.0)
    r_lip = _poly_ring(-0.04, 1.00, 0.06, 0.0)
    r_mid = _poly_ring(depth_mm * 0.52, 0.62, depth_mm * 0.62, ub * 0.5)
    r_in = _poly_ring(depth_mm, 0.25, depth_mm * 1.18, ub)
    return loft_rings_manifold([r_out, r_lip, r_mid, r_in], cap_start=True, cap_end=True)


def _build_arris_flank_chip(
    x_edge: float,
    y_edge: float,
    z_center: float,
    x_sign: float = +1.0,
    w_mm: float = 2.4,
    h_mm: float = 5.4,
    d_mm: float = 2.0,
) -> mf.Manifold:
    """Crisp angular vertical stone arris corner spall chip (`<= 38 deg` upper brow -> 0% ov!)."""
    x_in = x_edge - x_sign * w_mm * 0.55
    x_out = x_edge + x_sign * w_mm * 1.40
    r0 = np.asarray([
        [x_out, y_edge - 3.6, z_center - h_mm * 0.50],
        [x_out, y_edge - 3.6, z_center + h_mm * 0.50],
        [x_out, y_edge + d_mm + 1.0, z_center + h_mm * 0.50],
        [x_out, y_edge + d_mm + 1.0, z_center - h_mm * 0.50],
    ], dtype=np.float64)
    r1 = np.asarray([
        [x_in, y_edge + d_mm * 0.2, z_center - h_mm * 0.34],
        [x_in, y_edge + d_mm * 0.2, z_center + h_mm * 0.12],
        [x_in, y_edge + d_mm * 0.9, z_center + h_mm * 0.28],
        [x_in, y_edge + d_mm * 0.9, z_center - h_mm * 0.34],
    ], dtype=np.float64)
    return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)


def _build_segmented_coping_blocks(
    u0: float,
    u1: float,
    z_base: float,
    z_top: float,
    *,
    y_lo: float,
    y_hi: float,
    seed: int = 1290,
) -> mf.Manifold:
    """
    Cycle 5 Individually Beveled & Segmented Upper Wall Coping Stone Blocks (matching Concept Art!):
    Distinct chamfered coping capstones (`9.2 .. 13.0 mm` wide) separated by crisp `0.60 mm` shadow
    gaps with subtle `±0.25 mm` organic stone relief variation!
    """
    rng = np.random.default_rng(seed)
    blocks: List[mf.Manifold] = []
    # Continuous thin inner stone core under the coping gaps so zero see-through slits occur!
    blocks.append(box_xyz(u0, u1, V_INT_CORE, V_EXT_CORE, z_base - 0.5, z_top - 0.95))
    u = u0 + 0.35
    while u < u1 - 3.5:
        bw = min(u1 - u - 0.35, float(rng.uniform(9.2, 12.8)))
        if u1 - (u + bw) < 5.0:
            bw = u1 - u - 0.35
        dh = float(rng.uniform(-0.22, +0.18))
        dy_i = float(rng.uniform(-0.15, +0.15))
        dy_e = float(rng.uniform(-0.15, +0.15))
        ylo = y_lo + dy_i
        yhi = y_hi + dy_e
        blk = chamfered_z_prism(
            bw - 0.58,
            yhi - ylo,
            (z_top + dh) - z_base,
            ch_xy=0.58, ch_bot=0.72, ch_top=0.68,
        ).translate([u + bw * 0.5, 0.5 * (ylo + yhi), z_base])
        blocks.append(blk)
        u += bw
    return batch_union(blocks)


def _build_wall_base_moldings(
    u0: float,
    u1: float,
    wall_h: float,
    *,
    u_ext_start: Optional[float] = None,
    u_ext_end: Optional[float] = None,
) -> List[mf.Manifold]:
    """
    Heavy 3-Tier Stepped Exterior Base Plinth (`Z = 0 .. 16.8 mm`) + Bold Upper Wall Cornices.
    Optional `(u_ext_start, u_ext_end)` trims proud exterior moldings cleanly short of Left Wing's
    scarf spine so Panel 4 shows ZERO protruding edge tabs or bottom-left plinth beak!
    """
    ue0 = u0 if u_ext_start is None else u_ext_start
    ue1 = u1 if u_ext_end is None else u_ext_end
    return [
        # 3-Tier Heavy Stepped Exterior Horizontal Base Plinth
        beveled_y_plate(ue0, ue1, 0.0, 5.6, V_EXT_CORE, proud_mm=2.40, outward_sign=+1.0, anchor_mm=2.2),
        beveled_y_plate(ue0, ue1, 4.8, 11.4, V_EXT_CORE, proud_mm=1.60, outward_sign=+1.0, anchor_mm=2.2),
        beveled_y_plate(ue0, ue1, 10.6, 16.8, V_EXT_CORE, proud_mm=0.90, outward_sign=+1.0, anchor_mm=2.0),
        # Exterior dais elevation belt string-course + lower cornice fascia
        beveled_y_plate(ue0, ue1, 49.4, 53.6, V_EXT_CORE, proud_mm=1.25, outward_sign=+1.0, anchor_mm=2.0),
        beveled_y_plate(ue0, ue1, wall_h - 6.8, wall_h - 4.0, V_EXT_CORE, proud_mm=1.05, outward_sign=+1.0, anchor_mm=2.0),
        # Interior lower cornice string-course beneath the segmented coping blocks!
        beveled_y_plate(u0, u1, wall_h - 7.4, wall_h - 4.2, V_INT_CORE, proud_mm=1.15, outward_sign=-1.0, anchor_mm=2.0),
    ]


def _obelisk_front_y(z: float) -> float:
    """Cycle 5 Deeper Monumental Forward Projection Y(z) of Central Obelisk (`-14.50 -> -12.20 mm`!)."""
    t = max(0.0, min(1.0, (float(z) - 56.5) / (114.2 - 56.5)))
    return -14.50 + (-12.20 - (-14.50)) * t


def _build_obelisk_beveled_rib(
    x0: float,
    z0: float,
    x1: float,
    z1: float,
    half_w: float = 1.24,
    proud_mm: float = 2.82,
    y_base_off: float = +3.05,
) -> mf.Manifold:
    """Cycle 5 Ultra-Deep High-Relief Chamfered Stone Rune Rib (`2.82 mm` proud out of `3.05 mm` bed!)."""
    dx = x1 - x0
    dz = z1 - z0
    ln = math.hypot(dx, dz)
    if ln < 0.2:
        return mf.Manifold()
    nx, nz = -dz / ln, +dx / ln
    tx, tz = dx / ln, dz / ln
    ext = half_w * 0.45
    ax, az = x0 - tx * ext, z0 - tz * ext
    bx, bz = x1 + tx * ext, z1 + tz * ext

    def _ring(w_scale: float, dy: float) -> np.ndarray:
        pts = []
        for px, pz, sn in ((ax, az, -1.0), (bx, bz, -1.0), (bx, bz, +1.0), (ax, az, +1.0)):
            qx = px + nx * (half_w * w_scale) * sn
            qz = pz + nz * (half_w * w_scale) * sn
            pts.append([qx, _obelisk_front_y(qz) + dy, qz])
        return np.asarray(pts, dtype=np.float64)

    r_anc = _ring(1.04, y_base_off + 1.80)
    r_base = _ring(1.00, y_base_off)
    r_tip = _ring(0.48, y_base_off - proud_mm)
    return loft_rings_manifold([r_anc, r_base, r_tip], cap_start=True, cap_end=True)


def _build_hero_carved_obelisk() -> mf.Manifold:
    """
    Cycle 5 Hero Centerpiece Monolithic Stone Obelisk (`Z = 0 .. 131.5 mm`, `-15.00 mm` Forward Presence!):
      - Massive forward projection (`10.8 mm` proud off the `-4.20` wall!) with bold `1.35 mm`
        chamfered vertical arrises and 2-tier stepped beveled plinth (`24.0 mm` wide base!)
      - Deepened `3.05 mm` recessed geometric rune field with `2.82 mm` proud flat-crested
        chamfered chevrons, faceted central diamond-lozenge medallion & vertical fluted spine!
      - Tall dramatic 17.3 mm faceted 4-sided pyramidion crown (`Z = 114.2 .. 131.5 mm`)!
    """
    y_anc = +1.80

    def _plinth_ring(hw: float, yf: float, ch: float, z: float) -> np.ndarray:
        return np.asarray([
            [-hw, y_anc, z],
            [+hw, y_anc, z],
            [+hw, yf + ch, z],
            [+hw - ch, yf, z],
            [-hw + ch, yf, z],
            [-hw, yf + ch, z],
        ], dtype=np.float64)

    plinth = loft_rings_manifold([
        _plinth_ring(12.0, -15.00, 1.05, 0.0),
        _plinth_ring(12.0, -15.00, 1.05, 53.8),
        _plinth_ring(11.1, -14.75, 1.15, 55.0),
        _plinth_ring(11.1, -14.75, 1.15, 55.7),
        _plinth_ring(10.3, -14.50, 1.35, 56.5),
    ], cap_start=True, cap_end=True)

    def _shaft_ring(z: float, inset: float = 0.0, dy: float = 0.0) -> np.ndarray:
        t = max(0.0, min(1.0, (z - 56.5) / (114.2 - 56.5)))
        hw = (10.3 + (8.65 - 10.3) * t) - inset
        yf = _obelisk_front_y(z) + dy
        ch = max(0.6, 1.35 - inset * 0.25)
        return np.asarray([
            [-hw, y_anc, z],
            [+hw, y_anc, z],
            [+hw, yf + ch, z],
            [+hw - ch, yf, z],
            [-hw + ch, yf, z],
            [-hw, yf + ch, z],
        ], dtype=np.float64)

    shaft = loft_rings_manifold([
        _shaft_ring(56.0),
        _shaft_ring(85.0),
        _shaft_ring(114.2),
    ], cap_start=True, cap_end=True)

    # Deepened `3.05 mm` Recessed Geometric Rune Field with Bold Chamfered Framing Border!
    field_d = 3.05
    def _field_ring(z_lo: float, z_hi: float, hw_lo: float, hw_hi: float, dy: float) -> np.ndarray:
        return np.asarray([
            [-hw_lo, _obelisk_front_y(z_lo) + dy, z_lo],
            [+hw_lo, _obelisk_front_y(z_lo) + dy, z_lo],
            [+hw_hi, _obelisk_front_y(z_hi) + dy, z_hi],
            [0.0, _obelisk_front_y(z_hi + hw_hi * 1.18) + dy, z_hi + hw_hi * 1.18],
            [-hw_hi, _obelisk_front_y(z_hi) + dy, z_hi],
        ], dtype=np.float64)

    field_cut = loft_rings_manifold([
        _field_ring(57.8, 105.0, 7.90, 6.40, -2.2),
        _field_ring(57.8, 105.0, 7.90, 6.40, -0.05),
        _field_ring(59.4, 103.4, 6.45, 5.15, +field_d),
    ], cap_start=True, cap_end=True)

    ribs: List[mf.Manifold] = []

    def _sym_rib(x0: float, z0: float, x1: float, z1: float, hw: float = 1.24, pr: float = 2.82) -> None:
        ribs.append(_build_obelisk_beveled_rib(x0, z0, x1, z1, half_w=hw, proud_mm=pr, y_base_off=field_d))
        if abs(x0) > 0.05 or abs(x1) > 0.05:
            ribs.append(_build_obelisk_beveled_rib(-x0, z0, -x1, z1, half_w=hw, proud_mm=pr, y_base_off=field_d))

    # (A) Upper Crown Deep Nested V-Chevrons + Dagger Spine (`Z = 93 .. 111`)
    _sym_rib(0.0, 100.2, 5.2, 106.8, hw=1.26, pr=2.88)
    _sym_rib(0.0, 93.2, 5.4, 100.0, hw=1.22, pr=2.80)
    _sym_rib(0.0, 102.8, 0.0, 111.0, hw=1.10, pr=2.76)

    # (B) Mid-Shaft Deep Faceted Diamond-Lozenge Rune Medallion + Flanking Vertical Pillars (`Z = 75 .. 93`)
    _sym_rib(5.2, 60.0, 5.2, 97.5, hw=1.08, pr=2.62)
    d_cz = 84.0
    d_hw, d_hh = 3.25, 6.20
    r_d_anc = np.asarray([
        [0.0, _obelisk_front_y(d_cz - d_hh) + field_d + 1.8, d_cz - d_hh],
        [+d_hw, _obelisk_front_y(d_cz) + field_d + 1.8, d_cz],
        [0.0, _obelisk_front_y(d_cz + d_hh) + field_d + 1.8, d_cz + d_hh],
        [-d_hw, _obelisk_front_y(d_cz) + field_d + 1.8, d_cz],
    ], dtype=np.float64)
    r_d_base = np.asarray([
        [0.0, _obelisk_front_y(d_cz - d_hh) + field_d, d_cz - d_hh],
        [+d_hw, _obelisk_front_y(d_cz) + field_d, d_cz],
        [0.0, _obelisk_front_y(d_cz + d_hh) + field_d, d_cz + d_hh],
        [-d_hw, _obelisk_front_y(d_cz) + field_d, d_cz],
    ], dtype=np.float64)
    r_d_tip = np.asarray([
        [0.0, _obelisk_front_y(d_cz - d_hh * 0.56) + field_d - 3.05, d_cz - d_hh * 0.56],
        [+d_hw * 0.50, _obelisk_front_y(d_cz) + field_d - 3.05, d_cz],
        [0.0, _obelisk_front_y(d_cz + d_hh * 0.56) + field_d - 3.05, d_cz + d_hh * 0.56],
        [-d_hw * 0.50, _obelisk_front_y(d_cz) + field_d - 3.05, d_cz],
    ], dtype=np.float64)
    diamond_boss = loft_rings_manifold([r_d_anc, r_d_base, r_d_tip], cap_start=True, cap_end=True)
    r_e_out = np.asarray([
        [0.0, _obelisk_front_y(d_cz - 3.2) - 2.2, d_cz - 3.2],
        [+1.45, _obelisk_front_y(d_cz) - 2.2, d_cz],
        [0.0, _obelisk_front_y(d_cz + 3.2) - 2.2, d_cz + 3.2],
        [-1.45, _obelisk_front_y(d_cz) - 2.2, d_cz],
    ], dtype=np.float64)
    r_e_in = np.asarray([
        [0.0, _obelisk_front_y(d_cz - 1.4) + field_d - 0.35, d_cz - 1.4],
        [+0.55, _obelisk_front_y(d_cz) + field_d - 0.35, d_cz],
        [0.0, _obelisk_front_y(d_cz + 1.4) + field_d - 0.35, d_cz + 1.4],
        [-0.55, _obelisk_front_y(d_cz) + field_d - 0.35, d_cz],
    ], dtype=np.float64)
    ribs.append(diamond_boss - loft_rings_manifold([r_e_out, r_e_in], cap_start=True, cap_end=True))

    # (C) Lower Shaft Bold Nested Downward V-Chevrons + Central Spine (`Z = 59 .. 77`)
    _sym_rib(0.0, 70.5, 5.2, 77.2, hw=1.26, pr=2.86)
    _sym_rib(0.0, 62.8, 5.2, 69.5, hw=1.22, pr=2.80)
    _sym_rib(0.0, 59.4, 0.0, 77.2, hw=1.16, pr=2.88)

    # Tall Dramatic Faceted 4-Sided Pyramidion Crown (`Z = 114.2 .. 131.5 mm`, forward-balanced apex!)
    y_pyr_back = +2.80
    y_pyr_front = _obelisk_front_y(114.2)  # -12.20 mm!
    y_pyr_mid = 0.5 * (y_pyr_back + y_pyr_front)
    hw_pyr = 8.65
    pyramid = loft_rings_manifold([
        np.asarray([
            [-hw_pyr, y_pyr_back, 113.8],
            [+hw_pyr, y_pyr_back, 113.8],
            [+hw_pyr, y_pyr_front + 1.15, 113.8],
            [+hw_pyr - 1.15, y_pyr_front, 113.8],
            [-hw_pyr + 1.15, y_pyr_front, 113.8],
            [-hw_pyr, y_pyr_front + 1.15, 113.8],
        ], dtype=np.float64),
        np.asarray([
            [-hw_pyr * 0.52, y_pyr_mid + (y_pyr_back - y_pyr_mid) * 0.52, 122.8],
            [+hw_pyr * 0.52, y_pyr_mid + (y_pyr_back - y_pyr_mid) * 0.52, 122.8],
            [+hw_pyr * 0.52, y_pyr_mid + (y_pyr_front - y_pyr_mid) * 0.52 + 0.45, 122.8],
            [+hw_pyr * 0.52 - 0.45, y_pyr_mid + (y_pyr_front - y_pyr_mid) * 0.52, 122.8],
            [-hw_pyr * 0.52 + 0.45, y_pyr_mid + (y_pyr_front - y_pyr_mid) * 0.52, 122.8],
            [-hw_pyr * 0.52, y_pyr_mid + (y_pyr_front - y_pyr_mid) * 0.52 + 0.45, 122.8],
        ], dtype=np.float64),
        np.asarray([
            [-0.38, y_pyr_mid + 0.38, OBELISK_TOP_H],
            [+0.38, y_pyr_mid + 0.38, OBELISK_TOP_H],
            [+0.38, y_pyr_mid - 0.14, OBELISK_TOP_H],
            [+0.20, y_pyr_mid - 0.38, OBELISK_TOP_H],
            [-0.20, y_pyr_mid - 0.38, OBELISK_TOP_H],
            [-0.38, y_pyr_mid - 0.14, OBELISK_TOP_H],
        ], dtype=np.float64),
    ], cap_start=True, cap_end=True)

    inner_rib_clip = loft_rings_manifold([
        _field_ring(58.6, 104.2, 7.05, 5.75, -2.5),
        _field_ring(58.6, 104.2, 7.05, 5.75, +field_d + 2.0),
    ], cap_start=True, cap_end=True)

    obelisk = batch_union([plinth, (shaft - field_cut), (batch_union(ribs) ^ inner_rib_clip), pyramid])

    nick_pyr = _build_angular_edge_chip(+6.8, -12.4, 115.6, w_mm=4.6, drop_z_mm=2.6, depth_v_mm=2.8, v_inward_sign=+1.0)
    nick_l = _build_arris_flank_chip(-9.2, -13.1, 94.0, x_sign=-1.0, w_mm=2.4, h_mm=5.6, d_mm=2.0)
    nick_r = _build_arris_flank_chip(+9.8, -13.8, 70.5, x_sign=+1.0, w_mm=2.2, h_mm=5.0, d_mm=1.8)
    p_gr = extrude_yz_profile([(-16.0, -0.36), (-14.1, 0.0), (-16.0, +0.78)], -12.5, +12.5).translate([0.0, 0.0, 55.0])
    return batch_diff(obelisk, [nick_pyr, nick_l, nick_r, p_gr])


def _build_broken_square_obelisk_pylon(cx: float, crack_side: float = +1.0) -> mf.Manifold:
    """
    Cycle 5 Thicker, Monumental Tapered Chamfered-Square Flanking Pylon (`X = ±25.2 mm`, `Z = 0 .. 93.2 mm`):
      - Thickened upper taper (`width 11.7 -> 9.3 mm`, front `Y = -13.4 -> -9.6 mm`) matching
        the bold architectural mass of the concept art's flanking pylons!
      - Bold 2-tier stepped pedestal base above `Z = 52.0 mm` (`Z = 52 .. 58.2 mm`) + crisp deep
        diagonal weathered stone fracture cleft & chamfered arris spalls!
    """
    y_anc = +1.60

    def _ring(hw: float, yf: float, ch: float, z: float) -> np.ndarray:
        return np.asarray([
            [cx - hw, y_anc, z],
            [cx + hw, y_anc, z],
            [cx + hw, yf + ch, z],
            [cx + hw - ch, yf, z],
            [cx - hw + ch, yf, z],
            [cx - hw, yf + ch, z],
        ], dtype=np.float64)

    plinth = loft_rings_manifold([
        _ring(6.70, -13.60, 0.72, 0.0),
        _ring(6.70, -13.60, 0.72, 54.4),
        _ring(6.20, -13.30, 0.75, 55.6),
        _ring(6.20, -13.30, 0.75, 57.0),
        _ring(5.85, -13.00, 0.80, 58.2),
    ], cap_start=True, cap_end=True)

    # Thicker monumental upper taper (`hw: 5.85 -> 4.65`, `Y: -13.00 -> -9.60`, crisp `0.80 mm` arrises!)
    shaft = loft_rings_manifold([
        _ring(5.85, -13.00, 0.80, 58.0),
        _ring(4.65, -9.60, 0.75, 92.2),
        _ring(4.25, -9.95, 0.75, 93.2),
    ], cap_start=True, cap_end=True)

    pylon = batch_union([plinth, shaft])

    v_f = -11.3
    crack_v = extrude_xz_profile(
        ensure_ccw([(-6.8, -0.58), (+6.8, -0.58), (+6.8, +0.58), (-6.8, +0.58)]),
        v_f - 4.4, v_f + 1.25,
    ).rotate([0.0, crack_side * 37.0, 0.0]).translate([cx, 0.0, 71.0])
    crack_hi = extrude_xz_profile(
        ensure_ccw([(-4.8, -0.36), (+4.8, -0.36), (+4.8, +0.36), (-4.8, +0.36)]),
        -10.2 - 3.2, -10.2 + 0.70,
    ).rotate([0.0, -crack_side * 34.0, 0.0]).translate([cx, 0.0, 82.8])

    seam_top = extrude_yz_profile([(-14.5, -0.36), (-10.2, 0.0), (-14.5, +0.86)], cx - 7.0, cx + 7.0).translate([0.0, 0.0, 88.8])
    seam_pl = extrude_yz_profile([(-14.8, -0.36), (-12.8, 0.0), (-14.8, +0.86)], cx - 7.2, cx + 7.2).translate([0.0, 0.0, 55.6])
    top_chip = _build_angular_edge_chip(cx + crack_side * 2.4, -9.6, 93.2, w_mm=4.8, drop_z_mm=2.5, depth_v_mm=2.8, v_inward_sign=+1.0)
    arris_chip = _build_arris_flank_chip(cx - crack_side * 5.2, -11.4, 74.5, x_sign=-crack_side, w_mm=2.5, h_mm=5.6, d_mm=2.1)
    return batch_diff(pylon, [crack_v, crack_hi, seam_top, seam_pl, top_chip, arris_chip])


def _build_ruined_ashlar_cresting() -> mf.Manifold:
    """Varied Asymmetric Beveled Ashlar Ruined Parapet Cresting (`Z = 98.5 .. 115.2 mm`)."""
    blocks: List[mf.Manifold] = []
    mortar_web_poly = ensure_ccw([
        (-48.0, 98.5), (+48.0, 98.5),
        (+48.0, 107.0), (+39.2, 107.0), (+39.2, 100.6), (+32.0, 100.6),
        (+32.0, 104.4), (+24.4, 104.4), (+24.4, 108.6), (+16.0, 108.6),
        (+16.0, 113.2), (+8.0, 113.2), (+8.0, 110.2), (-8.0, 110.2),
        (-8.0, 113.8), (-17.0, 113.8), (-17.0, 108.8), (-26.2, 108.8),
        (-26.2, 105.0), (-34.0, 105.0), (-34.0, 101.0), (-39.5, 101.0),
        (-39.5, 108.0), (-48.0, 108.0),
    ])
    blocks.append(extrude_xz_profile(mortar_web_poly, V_INT_CORE + 0.60, V_EXT_CORE - 0.60))

    stone_spec = [
        (-47.8, -39.6, 99.0, 104.8, -0.82, +0.82),
        (-38.9, -34.2, 99.0, 101.8, -0.15, +0.15),
        (-33.5, -21.5, 99.0, 104.7, -0.38, +0.35),
        (-20.8, -15.0, 99.0, 104.5, +0.15, -0.10),
        (-14.3, -7.4,  99.0, 104.8, -0.25, +0.25),
        (+7.4,  +17.8, 99.0, 104.6, -0.20, +0.28),
        (+18.5, +24.6, 99.0, 104.4, +0.12, -0.12),
        (+25.3, +33.4, 99.0, 104.7, -0.35, +0.30),
        (+34.1, +39.0, 99.0, 101.6, -0.12, +0.12),
        (+39.7, +47.8, 99.0, 104.5, -0.78, +0.78),

        (-47.8, -40.0, 104.4, 109.4, -1.02, +0.92),
        (-32.2, -26.8, 104.4, 107.2, -0.48, +0.38),
        (-26.0, -15.6, 104.4, 109.8, -0.22, +0.26),
        (-14.8, -7.8,  104.4, 109.6, +0.14, -0.08),
        (+7.8,  +15.0, 104.4, 109.6, -0.32, +0.30),
        (+15.8, +25.8, 104.4, 109.1, +0.10, -0.10),
        (+26.6, +31.4, 104.4, 106.5, -0.40, +0.32),
        (+39.5, +47.8, 104.2, 108.2, -0.96, +0.86),

        (-18.4, -13.8, 109.4, 113.2, -0.45, +0.38),
        (-13.1, -7.8,  109.4, 114.9, -0.18, +0.22),
        (+7.8,  +14.6, 109.4, 114.4, -0.36, +0.30),
        (+15.4, +19.8, 109.4, 111.6, +0.12, -0.10),
    ]

    for xa, xb, zb, zt, dy_i, dy_e in stone_spec:
        w = xb - xa
        xc = 0.5 * (xa + xb)
        y_lo = V_INT_CORE + dy_i
        y_hi = V_EXT_CORE + dy_e
        d = y_hi - y_lo
        yc = 0.5 * (y_lo + y_hi)
        blocks.append(chamfered_z_prism(w, d, zt - zb, ch_xy=0.62, ch_top=0.78).translate([xc, yc, zb]))

    crest = batch_union(blocks)
    chips = [
        _build_angular_edge_chip(-41.6, V_INT_CORE - 1.0, 109.4, w_mm=5.0, drop_z_mm=2.5, depth_v_mm=3.0, v_inward_sign=+1.0),
        _build_angular_edge_chip(-28.8, V_INT_CORE - 0.5, 107.2, w_mm=4.4, drop_z_mm=2.2, depth_v_mm=2.8, v_inward_sign=+1.0),
        _build_angular_edge_chip(-19.8, V_INT_CORE - 0.2, 109.8, w_mm=5.2, drop_z_mm=2.3, depth_v_mm=2.8, v_inward_sign=+1.0),
        _build_angular_edge_chip(+17.4, V_INT_CORE - 0.1, 111.6, w_mm=4.6, drop_z_mm=2.4, depth_v_mm=2.8, v_inward_sign=+1.0),
        _build_angular_edge_chip(+42.4, V_INT_CORE - 0.9, 108.2, w_mm=4.8, drop_z_mm=2.3, depth_v_mm=3.0, v_inward_sign=+1.0),
    ]
    return batch_diff(crest, chips)


# ==============================================================================
# 3. Deeper Overhanging Side-Wing Doorway Lintels & Deep Recessed Louver Shutters
# ==============================================================================
def _rect_haunched_portal_2d(half_w: float, height_h: float, corner_ch: float = ALCOVE_CORNER_CHAMFER) -> List[Tuple[float, float]]:
    ch = min(corner_ch, half_w * 0.30, height_h * 0.22)
    return ensure_ccw([
        (-half_w, 0.0),
        (+half_w, 0.0),
        (+half_w, height_h - ch),
        (+half_w - ch * 0.85, height_h),
        (-half_w + ch * 0.85, height_h),
        (-half_w, height_h - ch),
    ])


def _build_alcove_portal_surround(u_center: float) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Cycle 5 Deeper Overhanging Side-Wing Doorway Lintels & Deeply Recessed Alcove Reveals:
      - Overhanging 3-tier rectangular cornice entablature projects boldly `+2.52 mm` on interior
        (`-6.72 mm`, within `V_INT_WING_MIN = -6.75`!) & `+2.35 mm` on exterior (`+6.55 mm`!).
      - Shutter seated `1.35 mm` deeper into the wall (`v_sh_front = -2.85 mm`), creating a rich
        `3.90 mm` total double-stepped architectural doorway shadow reveal!
    """
    hw = ALCOVE_HALF_W
    h_open = ALCOVE_TOP_Z - ALCOVE_Z0  # 31.0 mm
    v_sh_front = V_INT_CORE + 1.35     # -2.85 mm (deeply recessed temple doorway alcove!)

    rev_pad = 1.90
    rev_poly = _rect_haunched_portal_2d(hw + rev_pad, h_open + rev_pad * 0.85, corner_ch=1.6)
    cut_reveal = extrude_xz_profile(rev_poly, -14.0, v_sh_front + 0.10).translate([u_center, 0.0, ALCOVE_Z0])

    fl_pad = 0.80
    outer_poly = _rect_haunched_portal_2d(hw + fl_pad, h_open + fl_pad)
    cut_outer = extrude_xz_profile(outer_poly, v_sh_front - 0.50, v_sh_front + 1.45).translate([u_center, 0.0, ALCOVE_Z0])

    mid_poly = _rect_haunched_portal_2d(hw, h_open)
    cut_mid = extrude_xz_profile(mid_poly, v_sh_front + 1.00, v_sh_front + 5.75).translate([u_center, 0.0, ALCOVE_Z0])

    in_pad = 1.15
    inner_poly = _rect_haunched_portal_2d(hw - in_pad, h_open - in_pad)
    cut_inner = extrude_xz_profile(inner_poly, v_sh_front + 5.40, V_EXT_MAX + 6.0).translate([u_center, 0.0, ALCOVE_Z0 + 0.65])
    portal_cut = batch_union([cut_reveal, cut_outer, cut_mid, cut_inner])

    adds: List[mf.Manifold] = []
    jamb_in_int = hw + rev_pad + 0.05
    jamb_w = 3.45
    z_ent_bot = ALCOVE_TOP_Z + rev_pad * 0.85 + 0.15  # ~ 85.15 mm

    for y_face, out_sgn, pr_j1, pr_j2, pr_cap in (
        (V_INT_CORE, -1.0, 1.05, 1.70, 2.52),   # Interior: `-4.20 - 2.52 = -6.72`!
        (V_EXT_CORE, +1.0, 0.92, 1.55, 2.35),   # Exterior: `+4.20 + 2.35 = +6.55`!
    ):
        jin = jamb_in_int if out_sgn < 0 else (hw - in_pad + 0.15)
        for sgn in (-1.0, +1.0):
            ua0 = u_center + sgn * jin
            ub0 = u_center + sgn * (jin + 1.30)
            adds.append(beveled_y_plate(min(ua0, ub0), max(ua0, ub0), ALCOVE_Z0 - 0.5, z_ent_bot + 0.6, y_face, proud_mm=pr_j1, outward_sign=out_sgn, anchor_mm=2.2))
            ua1 = u_center + sgn * (jin + 1.15)
            ub1 = u_center + sgn * (jin + jamb_w)
            u0, u1 = min(ua1, ub1), max(ua1, ub1)
            adds.append(beveled_y_plate(u0, u1, ALCOVE_Z0 - 0.5, z_ent_bot + 0.8, y_face, proud_mm=pr_j2, outward_sign=out_sgn, anchor_mm=2.2))
            adds.append(beveled_y_plate(u0 - 0.38, u1 + 0.38, ALCOVE_Z0 - 0.5, ALCOVE_Z0 + 3.8, y_face, proud_mm=pr_j2 + 0.36, outward_sign=out_sgn, anchor_mm=2.2))
            adds.append(beveled_y_plate(u0 - 0.38, u1 + 0.38, z_ent_bot - 2.6, z_ent_bot + 0.6, y_face, proud_mm=pr_j2 + 0.36, outward_sign=out_sgn, anchor_mm=2.2))

        # Bold 3-Tier Overhanging Temple Doorway Lintel & Cornice Entablature (`37 deg` support-free!)
        hw_ent = jin + jamb_w + 1.95
        adds.append(beveled_y_plate(u_center - hw_ent + 1.4, u_center + hw_ent - 1.4, z_ent_bot - 0.4, z_ent_bot + 2.6, y_face, proud_mm=pr_j2 + 0.18, outward_sign=out_sgn, anchor_mm=2.4))
        adds.append(beveled_y_plate(u_center - hw_ent + 0.3, u_center + hw_ent - 0.3, z_ent_bot + 2.2, z_ent_bot + 4.8, y_face, proud_mm=pr_j2 + 0.48, outward_sign=out_sgn, anchor_mm=2.4))
        adds.append(beveled_y_plate(u_center - hw_ent - 1.0, u_center + hw_ent + 1.0, z_ent_bot + 4.2, z_ent_bot + 7.8, y_face, proud_mm=pr_cap, outward_sign=out_sgn, anchor_mm=2.4))

    return batch_union(adds), portal_cut


def _build_vertical_louver_stone_shutter(
    half_w: float = ALCOVE_HALF_W,
    height_h: float = ALCOVE_TOP_Z - ALCOVE_Z0,
    plug_depth: float = 5.2,
    clearance: float = 0.42,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Print-Flat Double-Leaf Vertical Stone-Slat Louver Temple Door (`ov52 <= 0.45%`, `islands = 1`)."""
    hw_plug = half_w - clearance
    h_plug = height_h - 2.0 * clearance
    ch_plug = ALCOVE_CORNER_CHAMFER

    fl_flare = 0.80
    hw_face = hw_plug + fl_flare
    h_face = h_plug + fl_flare

    def _ring(hw: float, hh: float, ch: float, z: float) -> np.ndarray:
        c = min(ch, hw * 0.28, hh * 0.20)
        return np.asarray([
            [-hw, 0.0, z],
            [+hw, 0.0, z],
            [+hw, hh - c, z],
            [+hw - c * 0.85, hh, z],
            [-hw + c * 0.85, hh, z],
            [-hw, hh - c, z],
        ], dtype=np.float64)

    z_fl_bot = plug_depth - 1.25
    z_face_top = plug_depth + 0.45
    body = loft_rings_manifold([
        _ring(hw_plug, h_plug, ch_plug, 0.0),
        _ring(hw_plug, h_plug, ch_plug, z_fl_bot),
        _ring(hw_face, h_face, ch_plug, plug_depth),
        _ring(hw_face - 0.30, h_face - 0.30, ch_plug, z_face_top),
    ], cap_start=True, cap_end=True)

    bay_y0, bay_y1 = 3.8, h_face - 4.0
    bay_h = bay_y1 - bay_y0
    grooves: List[mf.Manifold] = [
        extrude_xz_profile([(-0.48, 0.40), (0.0, -1.05), (+0.48, 0.40)], 0.5, h_face - 0.8).translate([0.0, 0.0, z_face_top]),
    ]
    for sgn in (-1.0, +1.0):
        xa = sgn * 1.95
        xb = sgn * (hw_face - 2.35)
        grooves.append(box_xyz(min(xa, xb), max(xa, xb), bay_y0, bay_y1, z_face_top - 0.95, z_face_top + 1.0))

    adds: List[mf.Manifold] = []
    n_vslats = 4
    for sgn in (-1.0, +1.0):
        xa = sgn * 2.15
        xb = sgn * (hw_face - 2.55)
        x0, x1 = min(xa, xb), max(xa, xb)
        pitch_x = (x1 - x0) / float(n_vslats)
        for k in range(n_vslats):
            xc = x0 + (k + 0.5) * pitch_x
            adds.append(
                chamfered_z_prism(pitch_x * 0.68, bay_h + 0.6, 1.55, ch_xy=0.22, ch_top=0.35)
                .translate([xc, 0.5 * (bay_y0 + bay_y1), z_face_top - 1.05])
            )

    adds.append(chamfered_z_prism(hw_face * 1.84, 3.2, 1.58, ch_xy=0.32, ch_top=0.38).translate([0.0, 1.9, z_face_top - 0.55]))
    adds.append(chamfered_z_prism(hw_face * 1.68, 3.0, 1.58, ch_xy=0.32, ch_top=0.38).translate([0.0, h_face - 2.4, z_face_top - 0.55]))
    for sx in (-hw_face + 1.55, +hw_face - 1.55):
        adds.append(chamfered_z_prism(2.15, h_face * 0.92, 1.58, ch_xy=0.30, ch_top=0.36).translate([sx, h_face * 0.48, z_face_top - 0.55]))
    for sx in (-1.12, +1.12):
        adds.append(chamfered_z_prism(1.42, h_face * 0.92, 1.66, ch_xy=0.25, ch_top=0.32).translate([sx, h_face * 0.48, z_face_top - 0.55]))

    back_cuts: List[mf.Manifold] = [
        extrude_xz_profile([(-0.46, -0.15), (+0.46, -0.15), (0.0, +0.52)], 2.4, h_plug - 2.4).translate([vx, 0.0, 0.0])
        for vx in (-6.8, -4.4, -2.0, 0.0, +2.0, +4.4, +6.8)
    ]

    def _gabled_kerf(xc: float, hw_k: float = 0.40, y0: float = 5.0, y1: float = 17.5, z_wall: float = z_fl_bot - 0.35) -> mf.Manifold:
        z_pk = z_wall + hw_k * 1.25
        xz = [(xc - hw_k, -0.5), (xc + hw_k, -0.5), (xc + hw_k, z_wall), (xc, z_pk), (xc - hw_k, z_wall)]
        return extrude_xz_profile(xz, y0, y1)

    thru_cuts = [
        box_xyz(-3.0, +3.0, -0.6, 1.8, z_face_top - 0.78, z_face_top + 2.5),
        _gabled_kerf(-hw_plug + 1.38),
        _gabled_kerf(+hw_plug - 1.38),
        *back_cuts,
    ]

    face_poly = _rect_haunched_portal_2d(hw_face - 0.12, h_face - 0.12, ch_plug)
    clip = mf.Manifold.extrude(mf.CrossSection([face_poly]), z_face_top + 4.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([batch_diff(body, grooves), batch_union(adds) ^ clip])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, plug_depth, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# 4. Panel Builders (Center Shrine Wall, Left Wing, Right Wing)
# ==============================================================================
def _build_center_panel_raw() -> mf.Manifold:
    """Center Monolithic Obelisk Shrine Wall (`u in [-48.0..+48.0]`, `Z = 0 .. 131.5 mm`)."""
    u0, u1 = -CENTER_HALF_W - 8.0, +CENTER_HALF_W + 8.0
    core = box_xyz(u0, u1, V_INT_CORE, V_EXT_CORE, 0.0, CENTER_WALL_H - 4.0)

    moldings = _build_wall_base_moldings(u0, u1, CENTER_WALL_H)
    coping = _build_segmented_coping_blocks(
        -CENTER_HALF_W, +CENTER_HALF_W, CENTER_WALL_H - 4.4, CENTER_WALL_H,
        y_lo=V_INT_CORE - 1.95, y_hi=V_EXT_CORE + 1.90, seed=1291,
    )
    rear_buttresses = [
        beveled_y_plate(bx - 4.5, bx + 4.5, 0.0, 96.0, V_EXT_CORE, proud_mm=1.85, outward_sign=+1.0, anchor_mm=2.2)
        for bx in (-34.0, 0.0, +34.0)
    ]
    # Crisp clean rectangular stepped interior corner pilasters at BOTH 120-deg junctions!
    corner_pilasters = [
        beveled_y_plate(-48.0, -39.4, 0.0, CENTER_WALL_H + 0.4, V_INT_CORE, proud_mm=1.90, outward_sign=-1.0, anchor_mm=2.2),
        beveled_y_plate(+39.4, +48.0, 0.0, CENTER_WALL_H + 0.4, V_INT_CORE, proud_mm=1.90, outward_sign=-1.0, anchor_mm=2.2),
    ]

    ashlar_cuts = _carve_ashlar_courses(u0 + 0.5, u1 - 0.5, 16.8, CENTER_WALL_H - 4.8, course_h=6.6, block_w=13.8, seed=1201)
    # Crisp faceted stone-spall bevels on rear ashlar masonry (ZERO soft concave dimples!)
    spalls = [
        _build_faceted_stone_spall_y(-18.5, 68.0, V_EXT_CORE, inward_sign=-1.0, w_mm=5.6, h_mm=4.2, depth_mm=1.55, seed=1501),
        _build_faceted_stone_spall_y(+20.0, 34.0, V_EXT_CORE, inward_sign=-1.0, w_mm=5.2, h_mm=3.8, depth_mm=1.45, seed=1502),
        _build_faceted_stone_spall_y(-16.0, 84.0, V_INT_CORE, inward_sign=+1.0, w_mm=4.2, h_mm=3.4, depth_mm=1.25, seed=1503),
    ]

    base_wall = batch_diff(batch_union([core, *moldings, coping, *rear_buttresses, *corner_pilasters]), [*ashlar_cuts, *spalls])

    cresting = _build_ruined_ashlar_cresting()
    obelisk = _build_hero_carved_obelisk()
    pylon_L = _build_broken_square_obelisk_pylon(-25.2, crack_side=-1.0)
    pylon_R = _build_broken_square_obelisk_pylon(+25.2, crack_side=+1.0)

    return batch_union([base_wall, cresting, obelisk, pylon_L, pylon_R])


def _build_wing_panel_raw(side: str) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Cycle 5 Flanking Sanctuary Wall (`u in [-79.0..0]` or `[0..+79.0]`):
      - Segmented individually beveled upper wall coping blocks!
      - Multi-tier 3-step monumental capitals on front terminal square piers!
      - Pilaster-masked hairline fold seams (Panel 2 & Panel 6!) & flush beak-free Left Wing scarf!
      - Crisp faceted angular stone-spall bevels (ZERO jagged craters in Panel 4!).
    """
    sgn = -1.0 if side == "left" else +1.0

    def _u(d: float) -> float:
        return sgn * float(d)

    u_lo = min(_u(-8.5), _u(WING_LEN))
    u_hi = max(_u(-8.5), _u(WING_LEN))

    core = box_xyz(u_lo, u_hi, V_INT_CORE, V_EXT_CORE, 0.0, WING_WALL_H - 4.0)

    # On Left Wing, run exterior moldings cleanly through `U_FLUSH_L_MOV` so the single flush vertical clip
    # at `u <= U_FLUSH_L_MOV` produces ONE razor-straight continuous corner edge from Z=0 to Z=98.5 in Panel 4!
    if side == "left":
        moldings = _build_wall_base_moldings(u_lo, u_hi, WING_WALL_H)
        coping = _build_segmented_coping_blocks(-68.0, 0.0, WING_WALL_H - 4.4, WING_WALL_H, y_lo=V_INT_CORE - 1.95, y_hi=V_EXT_CORE + 1.90, seed=1293)
    else:
        moldings = _build_wall_base_moldings(u_lo, u_hi, WING_WALL_H)
        coping = _build_segmented_coping_blocks(0.0, 68.0, WING_WALL_H - 4.4, WING_WALL_H, y_lo=V_INT_CORE - 1.95, y_hi=V_EXT_CORE + 1.90, seed=1294)

    # Front Terminal Square Wing Pier (`|u| in [68.0..79.0]`) with 3-TIER STEPPED MONUMENTAL TEMPLE CAPITAL!
    p_u0, p_u1 = min(_u(68.0), _u(WING_LEN)), max(_u(68.0), _u(WING_LEN))
    p_uc = 0.5 * (p_u0 + p_u1)
    p_w = p_u1 - p_u0
    pier_core = box_xyz(p_u0, p_u1, V_INT_CORE - 1.95, V_EXT_CORE + 1.95, 0.0, PIER_TOP_H - 5.2)
    # 3-Tier Stepped Capital (Tier 1: necking collar; Tier 2: corbeled echinus; Tier 3: overhanging beveled abacus!)
    cap_t1 = chamfered_z_prism(p_w + 0.7, (V_EXT_CORE + 2.15) - (V_INT_CORE - 2.15), 2.2, ch_xy=0.65, ch_bot=0.65, ch_top=0.45).translate([p_uc, 0.0, PIER_TOP_H - 7.0])
    cap_t2 = chamfered_z_prism(p_w + 1.3, (V_EXT_CORE + 2.38) - (V_INT_CORE - 2.38), 2.4, ch_xy=0.72, ch_bot=0.80, ch_top=0.45).translate([p_uc, 0.0, PIER_TOP_H - 5.0])
    cap_t3 = chamfered_z_prism(p_w + 1.9, (V_EXT_MAX - V_INT_WING_MIN) - 0.1, 2.8, ch_xy=0.80, ch_bot=0.88, ch_top=0.78).translate([p_uc, 0.0, PIER_TOP_H - 2.8])
    pier_cap = batch_union([cap_t1, cap_t2, cap_t3]) ^ box_xyz(p_u0 - 1.4, p_u1 + 1.4, V_INT_WING_MIN + 0.05, V_EXT_MAX, PIER_TOP_H - 7.5, PIER_TOP_H + 1.0)

    # 3-Tier Stepped Plinth Base wrapping around the terminal pier!
    pier_pl1 = chamfered_z_prism(p_w + 1.6, (V_EXT_MAX - V_INT_WING_MIN), 5.6, ch_xy=0.70, ch_top=0.85).translate([p_uc, 0.0, 0.0])
    pier_pl2 = chamfered_z_prism(p_w + 0.9, (V_EXT_MAX - V_INT_WING_MIN) - 1.2, 11.4, ch_xy=0.65, ch_top=0.85).translate([p_uc, 0.0, 0.0])
    pier_pl = batch_union([pier_pl1, pier_pl2]) ^ box_xyz(p_u0 - 1.4, p_u1 + 1.4, V_INT_WING_MIN + 0.05, V_EXT_MAX, 0.0, 12.2)

    # Clean Rectangular Interior Corner Pilasters + Pilaster-Masked Hairline Seam Ribs (Panels 2 & 6!)
    b_u0, b_u1 = min(_u(0.0), _u(11.4)), max(_u(0.0), _u(11.4))
    back_pil = beveled_y_plate(b_u0, b_u1, 0.0, WING_WALL_H + 0.4, V_INT_CORE, proud_mm=1.88, outward_sign=-1.0, anchor_mm=2.2)

    if side == "right":
        # Exterior corner pilaster terminates EXACTLY at U_SEAM_R_EXT so Panel 2 rear seam is 100% masked!
        ext_seam_pil = beveled_y_plate(0.0, U_SEAM_R_EXT - 0.12, 0.0, WING_WALL_H - 4.2, V_EXT_CORE, proud_mm=1.85, outward_sign=+1.0, anchor_mm=2.2)
        ext_but2 = beveled_y_plate(21.5, 29.0, 0.0, WING_WALL_H - 4.2, V_EXT_CORE, proud_mm=1.55, outward_sign=+1.0, anchor_mm=2.2)
        int_seam_rib = mf.Manifold()
        spalls = [
            _build_faceted_stone_spall_y(+25.0, 62.0, V_EXT_CORE, inward_sign=-1.0, w_mm=5.2, h_mm=3.8, depth_mm=1.40, seed=1551),
            _build_faceted_stone_spall_y(+52.0, 34.0, V_EXT_CORE, inward_sign=-1.0, w_mm=4.8, h_mm=3.6, depth_mm=1.35, seed=1552),
            _build_faceted_stone_spall_y(+23.0, 74.0, V_INT_CORE, inward_sign=+1.0, w_mm=4.0, h_mm=3.2, depth_mm=1.20, seed=1553),
        ]
        cop_chips = [
            _build_angular_edge_chip(+25.5, V_INT_CORE - 1.9, WING_WALL_H, w_mm=4.8, drop_z_mm=1.9, depth_v_mm=2.6, v_inward_sign=+1.0),
            _build_angular_edge_chip(+62.5, V_INT_CORE - 1.9, WING_WALL_H, w_mm=4.4, drop_z_mm=1.8, depth_v_mm=2.4, v_inward_sign=+1.0),
        ]
    else:
        # Exterior corner pilaster terminates cleanly at `U_SCARF_L_EXT`, masking Panel 2 seam!
        ext_seam_pil = beveled_y_plate(U_SCARF_L_EXT + 0.12, 0.0, 0.0, WING_WALL_H - 4.2, V_EXT_CORE, proud_mm=1.85, outward_sign=+1.0, anchor_mm=2.2)
        ext_but2 = beveled_y_plate(-29.0, -21.5, 0.0, WING_WALL_H - 4.2, V_EXT_CORE, proud_mm=1.55, outward_sign=+1.0, anchor_mm=2.2)
        # Subtle interior shadow pilaster ending cleanly at the interior scarf exit (`u = -23.4`) masking Panel 6 seam!
        int_seam_rib = beveled_y_plate(-23.2, -16.2, 50.0, WING_WALL_H - 4.2, V_INT_CORE, proud_mm=1.10, outward_sign=-1.0, anchor_mm=1.8)
        spalls = [
            _build_faceted_stone_spall_y(-49.0, 32.0, V_EXT_CORE, inward_sign=-1.0, w_mm=5.0, h_mm=3.6, depth_mm=1.35, seed=1531),
            _build_faceted_stone_spall_y(-21.5, 64.0, V_EXT_CORE, inward_sign=-1.0, w_mm=4.6, h_mm=3.4, depth_mm=1.30, seed=1532),
            _build_faceted_stone_spall_y(-26.5, 72.0, V_INT_CORE, inward_sign=+1.0, w_mm=3.8, h_mm=3.0, depth_mm=1.15, seed=1533),
        ]
        cop_chips = [
            _build_angular_edge_chip(-19.5, V_INT_CORE - 1.9, WING_WALL_H, w_mm=4.6, drop_z_mm=1.9, depth_v_mm=2.6, v_inward_sign=+1.0),
            _build_angular_edge_chip(-63.5, V_INT_CORE - 1.9, WING_WALL_H, w_mm=4.4, drop_z_mm=1.8, depth_v_mm=2.4, v_inward_sign=+1.0),
        ]

    ashlar_cuts = _carve_ashlar_courses(u_lo + 0.5, u_hi - 0.5, 16.8, WING_WALL_H - 4.8, course_h=6.6, block_w=13.6, seed=(1231 if side == "left" else 1251))

    pier_quoin_cuts: List[mf.Manifold] = []
    for qz in (18.0, 34.5, 52.0, 68.0, 84.0):
        pier_quoin_cuts.append(
            extrude_yz_profile([(V_INT_WING_MIN - 0.5, -0.36), (V_INT_CORE - 0.8, 0.0), (V_INT_WING_MIN - 0.5, +0.86)], p_u0 - 1.5, p_u1 + 1.5)
            .translate([0.0, 0.0, qz])
        )
        pier_quoin_cuts.append(
            extrude_yz_profile([(V_EXT_MAX + 0.5, -0.36), (V_EXT_CORE + 0.8, 0.0), (V_EXT_MAX + 0.5, +0.86)], p_u0 - 1.5, p_u1 + 1.5)
            .translate([0.0, 0.0, qz])
        )

    alc_adds, alc_cut = _build_alcove_portal_surround(_u(ALCOVE_U_ABS))

    wall = batch_union([core, *moldings, coping, pier_core, pier_cap, pier_pl, back_pil, ext_seam_pil, ext_but2, int_seam_rib, alc_adds])
    wall = batch_diff(wall, [*ashlar_cuts, *pier_quoin_cuts, *cop_chips, *spalls, alc_cut])
    return wall, alc_cut


# ==============================================================================
# 5. Monumental Drop-Lock v2 Stepped Altar Dais + Sharpened Cheeks + Deep Grooves!
# ==============================================================================
def _build_altar_dais_raw(
    hx_L: float,
    hy_L: float,
    hx_R: float,
    hy_R: float,
    lw_to_world,
    rw_to_world,
) -> Tuple[mf.Manifold, List[mf.Manifold]]:
    """
    Cycle 5 Museum-Polish Stepped Ritual Stone Altar Dais (`Z_local = 0 .. 49.15 mm` -> World `Z = 52.00 mm`):
      - Accentuated wider lower ground plinth step (`+5.6 mm` base -> `+3.6 mm` -> `+1.9 mm`!)
      - Sharpened stair cheek-wall stepped cap stones (`+0.70 mm` double-beveled overhanging caps!)
      - Clean exact tread-edge 45-deg stone nosing spalls (ZERO awkward dark stair-riser pits!)
      - Deepened `0.78 mm` beveled flagstone deck mortar grooves for crisp wash/drybrush definition!
      - 100% concealed `40 deg` underside domes over BOTH hidden hinges `H_L` & `H_R`!
    """
    c30 = math.cos(math.radians(30.0))
    v_dais = V_DAIS_EDGE  # -7.20 mm
    dv_in = v_dais - V_EXT_REF

    u_corner = dv_in / (2.0 * c30)
    x_back_L = -CENTER_HALF_W + 0.5 * u_corner - c30 * dv_in
    x_back_R = -x_back_L

    u_front = 67.2
    x_front_L = -CENTER_HALF_W + 0.5 * (-u_front) - c30 * dv_in
    y_front_wing = V_EXT_REF + c30 * (-u_front) + 0.5 * dv_in
    x_front_R = -x_front_L

    x_sh_L = -30.8
    x_sh_R = +30.8
    y_sh = Y_STAIR_TOP  # -76.00 mm

    def _front_offset_poly(off: float) -> List[Tuple[float, float]]:
        dx_f = x_sh_L - x_front_L
        dy_f = y_sh - y_front_wing
        ln_f = math.hypot(dx_f, dy_f)
        nl_x, nl_y = dy_f / ln_f, -dx_f / ln_f

        d_proj = (-0.5) * nl_x + (-c30) * nl_y
        ds_w = off / max(0.35, d_proj)
        p_fL = (x_front_L - 0.5 * ds_w, y_front_wing - c30 * ds_w)
        p_fR = (-p_fL[0], p_fL[1])

        t_sh = -off * (1.0 + nl_y) / dy_f
        p_sL = (x_sh_L + nl_x * off + t_sh * dx_f, y_sh - off)
        p_sR = (-p_sL[0], p_sL[1])

        return ensure_ccw([
            (x_back_L, v_dais),
            p_fL,
            p_sL,
            p_sR,
            p_fR,
            (x_back_R, v_dais),
        ])

    def _ring_at(off: float, z: float) -> np.ndarray:
        poly = _front_offset_poly(off)
        return np.asarray([(px, py, z) for px, py in poly], dtype=np.float64)

    # Accentuated Lower Ground Base Plinth Step (`+5.6 mm` flared step!) + Stepped Terraced Podium!
    podium = loft_rings_manifold([
        _ring_at(5.6, 0.0),     # Bold accentuated lower ground dais plinth step!
        _ring_at(5.6, 5.2),
        _ring_at(3.6, 7.0),     # Sharp 42-deg plinth water-table shadow bevel!
        _ring_at(3.6, 11.4),    # Tier 2 stepped foundation course
        _ring_at(1.9, 13.2),
        _ring_at(1.9, 17.0),    # Tier 3 upper plinth curb
        _ring_at(0.5, 18.6),
        _ring_at(0.5, 38.4),    # Main recessed horizontal paneled podium wall
        _ring_at(1.9, 40.2),
        _ring_at(1.9, 42.6),
        _ring_at(3.5, 44.6),    # Deep corbeled upper dais cornice
        _ring_at(3.5, 48.45),
        _ring_at(2.7, DAIS_LOCAL_H),
    ], cap_start=True, cap_end=True)

    podium_adds: List[mf.Manifold] = []
    podium_cuts: List[mf.Manifold] = []
    dx_f = x_sh_L - x_front_L
    dy_f = y_sh - y_front_wing
    ln_f = math.hypot(dx_f, dy_f)
    nl_x, nl_y = dy_f / ln_f, -dx_f / ln_f

    for side in (-1.0, +1.0):
        ax, ay = (x_front_L, y_front_wing) if side < 0 else (x_front_R, y_front_wing)
        bx, by = (x_sh_L, y_sh) if side < 0 else (x_sh_R, y_sh)
        ang = math.degrees(math.atan2(by - ay, bx - ax))
        nx_o = nl_x if side < 0 else -nl_x
        ny_o = nl_y
        mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)

        for frac in (0.16, 0.93):
            px = ax + (bx - ax) * frac
            py = ay + (by - ay) * frac
            rib_b = chamfered_z_prism(7.6, 6.4, 13.0, ch_xy=0.68, ch_top=0.92)
            rib_m = chamfered_z_prism(6.4, 4.8, 18.4, ch_xy=0.62, ch_top=0.82)
            rib_u = chamfered_z_prism(5.6, 3.8, DAIS_LOCAL_H - 0.8, ch_xy=0.58, ch_top=0.58)
            podium_adds.append(batch_union([rib_b, rib_m, rib_u]).rotate([0.0, 0.0, ang]).translate([px + nx_o * 1.15, py + ny_o * 1.15, 0.0]))

        pan_u0, pan_u1 = -ln_f * 0.28, +ln_f * 0.34
        if side > 0:
            pan_u0, pan_u1 = -pan_u1, -pan_u0
        rec_d = 1.65
        for z_pa, z_pb in ((20.2, 27.4), (30.0, 36.8)):
            soff = (rec_d + 1.5) * 1.22
            if side < 0:
                p_yz = [(-3.5, z_pa), (+rec_d - 0.4, z_pa), (+rec_d - 0.4, max(z_pa + 2.5, z_pb - soff)), (-0.5, z_pb), (-3.5, z_pb + 3.5 * 1.22)]
            else:
                p_yz = [(+3.5, z_pa), (-rec_d + 0.4, z_pa), (-rec_d + 0.4, max(z_pa + 2.5, z_pb - soff)), (+0.5, z_pb), (+3.5, z_pb + 3.5 * 1.22)]
            podium_cuts.append(extrude_yz_profile(p_yz, pan_u0, pan_u1).rotate([0.0, 0.0, ang]).translate([mx, my, 0.0]))

        for gz in (9.0, 15.0, 28.6):
            gr = extrude_yz_profile([(-5.8, -0.38), (+0.92, 0.0), (-5.8, +0.96)], -ln_f * 0.48, +ln_f * 0.48)
            if side > 0:
                gr = gr.rotate([0.0, 0.0, 180.0])
            podium_cuts.append(gr.rotate([0.0, 0.0, ang]).translate([mx, my, gz]))

        for row_i, (za, zb) in enumerate(((20.2, 27.4), (30.0, 36.8))):
            for vj in (-0.18, +0.02, +0.22):
                u_j = (vj + (0.08 if row_i % 2 == 1 else 0.0)) * ln_f
                v_gr = extrude_xz_profile([(-0.44, -3.0), (+0.44, -3.0), (0.0, +rec_d + 0.30)], za, zb)
                if side > 0:
                    v_gr = v_gr.rotate([0.0, 0.0, 180.0])
                podium_cuts.append(
                    v_gr.rotate([0.0, 0.0, ang]).translate([mx + (bx - ax) * (u_j / ln_f), my + (by - ay) * (u_j / ln_f), 0.0])
                )

    # Thickened Chamfered Front Octagonal Parapet Capstones + Chunky 3-Tier Corner Piers!
    bal_h = 5.10
    post_h = 7.20
    bal_parts: List[mf.Manifold] = []
    bal_cuts: List[mf.Manifold] = []
    fp_bal = _front_offset_poly(2.5)
    b_fL, b_sL, b_sR, b_fR = fp_bal[1], fp_bal[2], fp_bal[3], fp_bal[4]

    for side_i, (p0, p1) in enumerate(((b_fL, b_sL), (b_sR, b_fR))):
        dx_b, dy_b = p1[0] - p0[0], p1[1] - p0[1]
        ln_b = math.hypot(dx_b, dy_b)
        ang_b = math.degrees(math.atan2(dy_b, dx_b))
        nx_b, ny_b = dy_b / ln_b, -dx_b / ln_b
        if ny_b > 0:
            nx_b, ny_b = -nx_b, -ny_b
        cx_b = 0.5 * (p0[0] + p1[0]) - nx_b * 2.5
        cy_b = 0.5 * (p0[1] + p1[1]) - ny_b * 2.5

        b_base = chamfered_z_prism(ln_b - 2.0, 4.8, 1.6, ch_xy=0.50, ch_top=0.50)
        b_wall = chamfered_z_prism(ln_b - 2.2, 3.8, bal_h + 0.5, ch_xy=0.50, ch_top=0.55)
        b_cap = chamfered_z_prism(ln_b - 1.2, 5.7, 2.40, ch_xy=0.65, ch_bot=0.78, ch_top=0.82).translate([0.0, 0.0, bal_h - 1.55])
        bal_parts.append(batch_union([b_base, b_wall, b_cap]).rotate([0.0, 0.0, ang_b]).translate([cx_b, cy_b, DAIS_LOCAL_H - 0.6]))

        for jf in (-0.22, 0.0, +0.22):
            j_cut = extrude_xz_profile([(-0.48, 0.28), (0.0, -0.95), (+0.48, 0.28)], -3.8, +3.8).translate([jf * ln_b, 0.0, bal_h + 0.25])
            bal_cuts.append(j_cut.rotate([0.0, 0.0, ang_b]).translate([cx_b, cy_b, DAIS_LOCAL_H]))

        for frac in (0.16, 0.93):
            px_p = p0[0] + dx_b * frac - nx_b * 2.8
            py_p = p0[1] + dy_b * frac - ny_b * 2.8
            p_base = chamfered_z_prism(8.4, 8.4, 2.2, ch_xy=0.65, ch_top=0.60)
            p_shaft = chamfered_z_prism(7.0, 7.0, post_h + 0.3, ch_xy=0.62, ch_top=0.55)
            p_c1 = chamfered_z_prism(8.6, 8.6, 1.85, ch_xy=0.72, ch_bot=0.75, ch_top=0.50).translate([0.0, 0.0, post_h - 1.8])
            p_c2 = chamfered_z_prism(7.2, 7.2, 1.35, ch_xy=0.65, ch_top=0.72).translate([0.0, 0.0, post_h - 0.15])
            bal_parts.append(batch_union([p_base, p_shaft, p_c1, p_c2]).rotate([0.0, 0.0, ang_b]).translate([px_p, py_p, DAIS_LOCAL_H - 0.6]))

    # Twin Prominent Small Square Ritual Stone Pedestal Blocks directly in front of the flanking pylons!
    for sx in (-1.0, +1.0):
        ax_b, ay_b = sx * 26.8, -21.0
        a_foot = chamfered_z_prism(8.2, 8.2, 2.2, ch_xy=0.58, ch_top=0.60).translate([ax_b, ay_b, DAIS_LOCAL_H - 0.5])
        a_mid = loft_rings_manifold([
            np.asarray([[ax_b - 3.3, ay_b - 3.3, DAIS_LOCAL_H + 1.5], [ax_b + 3.3, ay_b - 3.3, DAIS_LOCAL_H + 1.5], [ax_b + 3.3, ay_b + 3.3, DAIS_LOCAL_H + 1.5], [ax_b - 3.3, ay_b + 3.3, DAIS_LOCAL_H + 1.5]], dtype=np.float64),
            np.asarray([[ax_b - 2.7, ay_b - 2.7, DAIS_LOCAL_H + 5.8], [ax_b + 2.7, ay_b - 2.7, DAIS_LOCAL_H + 5.8], [ax_b + 2.7, ay_b + 2.7, DAIS_LOCAL_H + 5.8], [ax_b - 2.7, ay_b + 2.7, DAIS_LOCAL_H + 5.8]], dtype=np.float64),
        ], cap_start=True, cap_end=True)
        a_cap = chamfered_z_prism(6.6, 6.6, 1.75, ch_xy=0.55, ch_bot=0.62, ch_top=0.60).translate([ax_b, ay_b, DAIS_LOCAL_H + 5.4])
        bal_parts.extend([a_foot, a_mid, a_cap])

    # Monumental 2-Flight Carved Front Altar Staircase with Jointed Stone Slabs & Clean Tread-Edge Spalls!
    stair_parts: List[mf.Manifold] = []
    stair_cuts: List[mf.Manifold] = []
    vp_tread = [(-0.48, 0.28), (0.0, -0.82), (+0.48, 0.28)]
    vp_riser = [(-0.44, -0.20), (+0.44, -0.20), (0.0, +0.70)]

    def _add_jointed_flight(n_steps: int, y_start: float, y_end: float, z_top_f: float, z_bot_f: float, half_w_f: float, seed_off: int, spall_step_idx: int, spall_x: float) -> None:
        run = (y_start - y_end) / float(n_steps)
        rise = (z_top_f - z_bot_f) / float(n_steps)
        for k in range(n_steps):
            ya = y_start - k * run
            yb = y_start - (k + 1) * run
            zt = z_top_f - k * rise
            zb_step = zt - rise
            st_yz = ensure_ccw([
                (yb, 0.0), (ya + 1.8, 0.0), (ya + 1.8, zt),
                (yb + 0.22, zt), (yb - 0.52, zt - 0.58), (yb - 0.52, zt - 1.38), (yb, zt - 2.02),
            ])
            stair_parts.append(extrude_yz_profile(st_yz, -half_w_f, +half_w_f))
            offsets = (-16.2, -6.4, +4.2, +14.8) if ((k + seed_off) % 2 == 0) else (-13.5, -2.5, +8.8, +18.2)
            for sx_j in offsets:
                if abs(sx_j) < half_w_f - 2.2:
                    stair_cuts.append(extrude_xz_profile(vp_tread, yb - 0.7, ya + 0.2).translate([sx_j, 0.0, zt]))
                    stair_cuts.append(
                        mf.Manifold.extrude(mf.CrossSection([ensure_ccw(vp_riser)]), rise + 0.6)
                        .translate([sx_j, yb - 0.35, max(0.0, zb_step - 0.2)])
                    )
            # Crisp, exact open-top 45-deg stone nosing edge spall strictly aligned to `(yb, zt)` — ZERO dark pit!
            if k == spall_step_idx:
                stair_cuts.append(
                    _build_angular_edge_chip(spall_x, yb - 0.40, zt, w_mm=4.4, drop_z_mm=1.25, depth_v_mm=1.65, v_inward_sign=+1.0)
                )

    _add_jointed_flight(5, -74.4, Y_STAIR_MID, DAIS_LOCAL_H, 24.5, STAIR_HALF_W, seed_off=0, spall_step_idx=2, spall_x=+9.8)
    _add_jointed_flight(5, Y_STAIR_MID, Y_STAIR_BOT, 24.5, 4.0, STAIR_HALF_W + 1.5, seed_off=1, spall_step_idx=2, spall_x=-10.2)

    # Sharpened Stepped Masonry Cheek Stringer Cap Stones + 3-Tier Capped Mid-Landing & Bottom Newel Piers!
    up_y0, up_y1 = -74.4, Y_STAIR_MID
    up_z_bot = 24.5
    lo_hw = STAIR_HALF_W + 1.5
    for sgn in (-1.0, +1.0):
        cx_u = sgn * (STAIR_HALF_W + 2.3)
        for sk in range(3):
            ya_s = up_y0 + 1.2 - sk * 3.8
            yb_s = ya_s - 4.2
            zh_s = (DAIS_LOCAL_H + 1.2) - sk * 6.0
            stair_parts.append(box_xyz(cx_u - 2.3, cx_u + 2.3, yb_s, ya_s + 0.8, 0.0, zh_s - 1.2))
            # Crisp sharpened overhanging double-beveled masonry stringer capstone (`+0.70 mm` proud lip!)
            stair_parts.append(
                chamfered_z_prism(6.0, (ya_s - yb_s) + 0.6, 2.35, ch_xy=0.45, ch_bot=0.80, ch_top=0.45)
                .translate([cx_u, 0.5 * (ya_s + yb_s), zh_s - 1.6])
            )

        cx_l = sgn * (lo_hw + 2.3)
        mid_plinth = chamfered_z_prism(8.2, 8.4, 5.4, ch_xy=0.62, ch_top=0.78).translate([cx_l, up_y1 - 0.6, 0.0])
        mid_pier = chamfered_z_prism(6.2, 6.4, up_z_bot + 8.6, ch_xy=0.52, ch_top=0.50).translate([cx_l, up_y1 - 0.6, 0.0])
        mid_c1 = chamfered_z_prism(7.8, 8.0, 1.9, ch_xy=0.58, ch_bot=0.78, ch_top=0.42).translate([cx_l, up_y1 - 0.6, up_z_bot + 7.2])
        mid_c2 = chamfered_z_prism(6.5, 6.7, 1.3, ch_xy=0.48, ch_top=0.55).translate([cx_l, up_y1 - 0.6, up_z_bot + 8.8])
        stair_parts.extend([mid_plinth, mid_pier, mid_c1, mid_c2])

        for sk in range(3):
            ya_s = up_y1 - 1.6 - sk * 3.5
            yb_s = ya_s - 3.9
            zh_s = (up_z_bot + 4.4) - sk * 5.2
            stair_parts.append(box_xyz(cx_l - 2.5, cx_l + 2.5, yb_s, ya_s + 1.0, 0.0, zh_s - 1.2))
            stair_parts.append(
                chamfered_z_prism(6.4, (ya_s - yb_s) + 0.6, 2.25, ch_xy=0.45, ch_bot=0.78, ch_top=0.45)
                .translate([cx_l, 0.5 * (ya_s + yb_s), zh_s - 1.5])
            )

        l_plinth1 = chamfered_z_prism(8.6, (up_y1 + 1.8) - (Y_STAIR_BOT - 1.8), 5.0, ch_xy=0.65, ch_top=0.80).translate([cx_l, 0.5 * (up_y1 + 1.8 + Y_STAIR_BOT - 1.8), 0.0])
        newel_base = chamfered_z_prism(7.0, 7.0, 10.8, ch_xy=0.56, ch_top=0.50).translate([cx_l, Y_STAIR_BOT + 1.6, 0.0])
        newel_c1 = chamfered_z_prism(8.4, 8.4, 1.9, ch_xy=0.60, ch_bot=0.78, ch_top=0.42).translate([cx_l, Y_STAIR_BOT + 1.6, 9.6])
        newel_c2 = chamfered_z_prism(6.9, 6.9, 1.3, ch_xy=0.50, ch_top=0.58).translate([cx_l, Y_STAIR_BOT + 1.6, 11.2])
        stair_parts.extend([l_plinth1, newel_base, newel_c1, newel_c2])

        x_out = cx_l + sgn * 2.60
        fl_rec = box_xyz(min(x_out - sgn * 0.9, x_out + sgn * 2.0), max(x_out - sgn * 0.9, x_out + sgn * 2.0), Y_STAIR_BOT + 5.2, up_y1 - 3.2, 5.4, 11.4)
        stair_cuts.append(fl_rec)

    dais_body = batch_diff(batch_union([podium, *podium_adds, *bal_parts, *stair_parts]), [*podium_cuts, *bal_cuts, *stair_cuts])

    # Clip entire dais strictly inside the 3 wall clearance planes (`+0.45 mm` clear of ALL bold upper lintels!)
    dais_body = clip_halfplane_2d(dais_body, 0.0, v_dais, 0.0, -1.0, z_lo=-2.0, z_hi=90.0)
    dais_body = clip_halfplane_2d(dais_body, x_back_L, v_dais, +c30, -0.5, z_lo=-2.0, z_hi=90.0)
    dais_body = clip_halfplane_2d(dais_body, x_back_R, v_dais, -c30, -0.5, z_lo=-2.0, z_hi=90.0)

    # Deepened `0.78 mm` Beveled Temple Flagstone Paving & Perimeter Curb Mortar Grooves on `Z = 52.0 mm` Deck!
    vp_fl = [(-0.48, 0.30), (0.0, -0.78), (+0.48, 0.30)]
    floor_cuts: List[mf.Manifold] = []
    y_rows = [-18.0, -31.5, -45.5, -59.5, -70.8]
    for gy in y_rows:
        floor_cuts.append(extrude_yz_profile(vp_fl, -69.0, +69.0).translate([0.0, gy, DAIS_LOCAL_H]))

    rng_fl = np.random.default_rng(1212)
    all_yr = [-6.5] + y_rows + [-76.5]
    for r_idx in range(len(all_yr) - 1):
        ya, yb = all_yr[r_idx], all_yr[r_idx + 1]
        gx = -56.0 + (9.5 if r_idx % 2 == 1 else 0.0)
        while gx < 56.0:
            floor_cuts.append(extrude_xz_profile(vp_fl, yb - 0.2, ya + 0.2).translate([gx, 0.0, DAIS_LOCAL_H]))
            gx += float(rng_fl.uniform(17.0, 23.0))

    for (p0, p1) in ((b_fL, b_sL), (b_sR, b_fR)):
        dx_b, dy_b = p1[0] - p0[0], p1[1] - p0[1]
        ln_b = math.hypot(dx_b, dy_b)
        ang_b = math.degrees(math.atan2(dy_b, dx_b))
        nx_b, ny_b = dy_b / ln_b, -dx_b / ln_b
        if ny_b > 0:
            nx_b, ny_b = -nx_b, -ny_b
        cx_c = 0.5 * (p0[0] + p1[0]) - nx_b * 8.2
        cy_c = 0.5 * (p0[1] + p1[1]) - ny_b * 8.2
        floor_cuts.append(extrude_yz_profile(vp_fl, -ln_b * 0.52, +ln_b * 0.52).rotate([0.0, 0.0, ang_b]).translate([cx_c, cy_c, DAIS_LOCAL_H]))

    # Clean XY Clearance Pockets wrapping around the Deeper Obelisk (`-15.0`) & Thick Pylon Bases (`-13.6`)!
    obelisk_clr = box_xyz(-12.60, +12.60, -15.65, +2.0, -1.0, DAIS_LOCAL_H + 14.0)
    pylon_L_clr = box_xyz(-25.2 - 7.35, -25.2 + 7.35, -14.25, +2.0, -1.0, DAIS_LOCAL_H + 14.0)
    pylon_R_clr = box_xyz(+25.2 - 7.35, +25.2 + 7.35, -14.25, +2.0, -1.0, DAIS_LOCAL_H + 14.0)

    # 100% CONCEALED 40-DEG CONICAL UNDERSIDE HINGE DOMES FOR H_L & H_R (`Z_local = 0 .. 46.85 mm`!)
    r_dom = R_BAND + 1.10  # 5.96 mm
    z_hinge_clr = (HINGE_H + 1.40 - DECK_SEAT_Z) + 0.90   # 39.95 mm local
    z_arm_clr = (HINGE_H - DECK_SEAT_Z) + 0.90            # 38.55 mm local

    def _hinge_dome_cutter(hx: float, hy: float) -> mf.Manifold:
        cyl = mf.Manifold.cylinder(z_hinge_clr + 1.0, r_dom, r_dom, 32).translate([hx, hy, -1.0])
        cone = mf.Manifold.cylinder(r_dom * 1.16, r_dom, 0.15, 32).translate([hx, hy, z_hinge_clr - 0.05])
        return batch_union([cyl, cone])

    def _arm_slot_yz(v_h: float) -> List[Tuple[float, float]]:
        v_wall = -4.2
        span = abs(v_wall - (v_h - 1.2))
        z_top_wall = min(DAIS_LOCAL_H - 1.8, z_arm_clr + span * 1.15)
        return [
            (v_h - 1.2, -1.0),
            (v_wall + 1.2, -1.0),
            (v_wall + 1.2, z_top_wall),
            (v_h - 1.2, z_arm_clr),
        ]

    dome_L = _hinge_dome_cutter(hx_L, hy_L)
    arm_slot_L = lw_to_world(extrude_yz_profile(_arm_slot_yz(V_HL), U_CUT_L - 10.5, U_CUT_L + 16.5))

    dome_R = _hinge_dome_cutter(hx_R, hy_R)
    arm_slot_Rc = extrude_yz_profile(_arm_slot_yz(HY_R), hx_R - 10.5, hx_R + 13.0)
    arm_slot_Rr = rw_to_world(extrude_yz_profile(_arm_slot_yz(HY_R), -4.0, +20.0))

    dais_clean = batch_diff(dais_body, [*floor_cuts, obelisk_clr, pylon_L_clr, pylon_R_clr])
    return dais_clean, [dome_L, arm_slot_L, dome_R, arm_slot_Rc, arm_slot_Rr]


# ==============================================================================
# 6. Complete Kit Assembly & Mandatory Kinematics Verification
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    c30 = math.cos(math.radians(30.0))
    p_ref_L = (-CENTER_HALF_W, V_EXT_REF)
    p_ref_R = (+CENTER_HALF_W, V_EXT_REF)

    # 1. Build Cycle 5 museum-polish panels
    raw_center = _build_center_panel_raw()
    raw_left_loc, alc_cut_L = _build_wing_panel_raw("left")
    raw_right_loc, alc_cut_R = _build_wing_panel_raw("right")

    # 2. Cycle 5 Ultra-Clean BattleForge Stone Edge Wear & Structural Masonry Cracks
    #    (ZERO soft circular crater blobs; crisp faceted geometric spalls handle impact damage!)
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=0.56,
        craters=(), bursts=(),
        explicit_cracks=[
            CrackSpec(start=(-16.0, V_INT_CORE - 0.3, 93.0), end=(-14.2, V_INT_CORE - 0.3, 73.0), inward_normal=(0.0, +1.0, 0.0), width_mm=1.6, depth_mm=1.4, branches=1, seed=1245),
            CrackSpec(start=(+16.5, V_EXT_CORE + 0.4, 91.0), end=(+18.2, V_EXT_CORE + 0.4, 68.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.7, depth_mm=1.5, branches=1, seed=1246),
        ],
        exclude_boxes=(
            (-13.0, +13.0, -16.5, +3.5, 50.0, 132.5),  # Protect deep carved obelisk relief & pyramidion!
            (-32.8, -17.6, -15.0, +3.0, 50.0, 95.0),   # Protect Left thick tapered broken pylon!
            (+17.6, +32.8, -15.0, +3.0, 50.0, 95.0),   # Protect Right thick tapered broken pylon!
            (-56.0, +56.0, -16.5, +8.0, 0.0, 17.5),    # Protect crisp 3-tier exterior base plinth & Z=0!
            (+32.5, +56.0, -16.5, +8.0, 0.0, 112.0),   # Protect right corner pilaster!
            (-56.0, -36.0, -16.5, +8.0, 0.0, 112.0),   # Protect left corner pilaster!
            (-48.5, +48.5, -7.0, +7.5, 95.0, 116.5),   # Protect segmented coping & ruined cresting!
        ),
        y_ext_limit=-15.20,
        y_int_limit=V_EXT_MAX,
        edge_chip_depth_mm=1.05,
        edge_chip_cell_mm=10.6,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.90,
        target_tris=120_000,
        seed=1215,
    )

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=0.56,
        craters=(), bursts=(),
        explicit_cracks=[
            CrackSpec(start=(-64.0, V_EXT_CORE + 0.4, 86.0), end=(-61.5, V_EXT_CORE + 0.4, 62.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.6, depth_mm=1.4, branches=1, seed=1264),
        ],
        exclude_boxes=(
            (-66.5, -32.5, -8.5, +8.0, 48.0, 95.0),    # Protect deeper double-stepped portal & shutter bore!
            (-36.0, -8.0, -13.0, +8.0, 0.0, 102.0),    # Protect flush beak-free scarf spine & H_L zone!
            (-80.5, -66.0, -8.5, +8.0, 0.0, 104.0),    # Protect terminal pier & 3-tier stepped capital!
            (-80.5, +10.0, -8.5, +8.0, 0.0, 17.5),     # Protect crisp 3-tier base plinth & Z=0!
            (-80.5, +10.0, -8.5, +8.0, 93.5, 102.0),   # Protect segmented upper coping blocks!
        ),
        y_ext_limit=V_INT_WING_MIN,
        y_int_limit=V_EXT_MAX,
        edge_chip_depth_mm=1.02,
        edge_chip_cell_mm=10.6,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.90,
        target_tris=108_000,
        seed=1235,
    )
    raw_left_loc = raw_left_loc - alc_cut_L

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=0.56,
        craters=(), bursts=(),
        explicit_cracks=[
            CrackSpec(start=(+64.0, V_EXT_CORE + 0.4, 84.0), end=(+61.5, V_EXT_CORE + 0.4, 60.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.6, depth_mm=1.4, branches=1, seed=1274),
        ],
        exclude_boxes=(
            (+32.5, +66.5, -8.5, +8.0, 48.0, 95.0),    # Protect deeper double-stepped portal & shutter bore!
            (-10.0, +16.0, -13.0, +8.0, 0.0, 105.0),   # Protect clean pilaster-masked H_R seam!
            (+66.0, +80.5, -8.5, +8.0, 0.0, 104.0),    # Protect terminal pier & 3-tier stepped capital!
            (-10.0, +80.5, -8.5, +8.0, 0.0, 17.5),     # Protect crisp 3-tier base plinth & Z=0!
            (-10.0, +80.5, -8.5, +8.0, 93.5, 102.0),   # Protect segmented upper coping blocks!
        ),
        y_ext_limit=V_INT_WING_MIN,
        y_int_limit=V_EXT_MAX,
        edge_chip_depth_mm=1.02,
        edge_chip_cell_mm=10.6,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.90,
        target_tris=108_000,
        seed=1255,
    )
    raw_right_loc = raw_right_loc - alc_cut_R

    raw_left_loc = raw_left_loc ^ box_xyz(-WING_LEN - 4.0, +10.0, V_INT_WING_MIN, V_EXT_MAX, 0.0, PIER_TOP_H + 2.0)
    raw_right_loc = raw_right_loc ^ box_xyz(-10.0, +WING_LEN + 4.0, V_INT_WING_MIN, V_EXT_MAX, 0.0, PIER_TOP_H + 2.0)

    # 3. Ground-Level Drop-Lock v2 Foundation Pads & Drafted Gravity Bosses (`Z = 0 .. 2.80 mm`)
    def _pad(u0: float, u1: float, bu: float) -> mf.Manifold:
        pad = box_xyz(u0, u1, V_CORBEL_TIP, V_INT_CORE + 1.8, 0.0, LEDGE_Z)
        boss = build_drop_lock_v2_boss(
            base_len_mm=8.4, base_wid_mm=2.4, top_len_mm=6.0, top_wid_mm=1.1,
            height_mm=2.8, embed_mm=0.80,
        ).translate([bu, V_BOSS, LEDGE_Z])
        return batch_union([pad, boss])

    raw_center = batch_union([raw_center, _pad(-18.0, -12.6, -15.3), _pad(+12.6, +18.0, +15.3)])
    raw_left_loc = batch_union([raw_left_loc, _pad(-64.5, -53.5, -59.0)])
    raw_right_loc = batch_union([raw_right_loc, _pad(+53.5, +64.5, +59.0)])

    # 4. Assemble 3-Panel 120-deg Shrine Cloister with FLUSH BEAK-FREE SCARF H_L + PILASTER-MASKED H_R!
    def _lw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_REF, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ref_L[0], p_ref_L[1], 0.0])

    def _rw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_REF, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ref_R[0], p_ref_R[1], 0.0])

    a_p60 = math.radians(+60.0)
    hx_L = p_ref_L[0] + U_CUT_L * math.cos(a_p60) - (V_HL - V_EXT_REF) * math.sin(a_p60)
    hy_L = p_ref_L[1] + U_CUT_L * math.sin(a_p60) + (V_HL - V_EXT_REF) * math.cos(a_p60)

    d_bis_R = (V_EXT_REF - HY_R) / c30
    hx_R = p_ref_R[0] - 0.5 * d_bis_R
    hy_R = HY_R

    # +50.6 deg Box-Sealing Scarf Cut through H_L (`(-32.2, -11.40) -> (-13.2, +4.20)`) + Flush Stop `u <= U_FLUSH_L_MOV`!
    # Clips base plinth, mid belt, wall & coping cleanly on ONE razor-straight vertical corner plane in Panel 4!
    rx_L, ry_L = (U_SCARF_L_EXT - U_CUT_L), (V_EXT_CORE - V_HL)
    l_rL = math.hypot(rx_L, ry_L)
    nx_Ls, ny_Ls = +ry_L / l_rL, -rx_L / l_rL
    raw_left_stub_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L + nx_Ls * SEAM_GAP, V_HL + ny_Ls * SEAM_GAP, nx_Ls, ny_Ls)
    raw_left_mov_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L - nx_Ls * SEAM_GAP, V_HL - ny_Ls * SEAM_GAP, -nx_Ls, -ny_Ls)
    # Flush trim plane perpendicular to folded Left Wing spine (`u <= U_FLUSH_L_MOV = -13.00`)!
    raw_left_mov_loc = clip_halfplane_2d(raw_left_mov_loc, U_FLUSH_L_MOV, 0.0, -1.0, 0.0)

    raw_left_stub = _lw_to_world(raw_left_stub_loc)
    raw_left_moving = _lw_to_world(raw_left_mov_loc)
    raw_right = _rw_to_world(raw_right_loc)

    # Seamless 120-deg Exterior Corners
    ov_m = 0.35
    c_miter_L = (p_ref_L[0] - c30 * ov_m, p_ref_L[1] - 0.5 * ov_m, +c30, +0.5)
    l_miter_L = (p_ref_L[0] + c30 * ov_m, p_ref_L[1] + 0.5 * ov_m, -c30, -0.5)
    c_miter_R_fus = (p_ref_R[0] + c30 * ov_m, p_ref_R[1] - 0.5 * ov_m, -c30, +0.5)
    r_miter_R_fus = (p_ref_R[0] - c30 * ov_m, p_ref_R[1] + 0.5 * ov_m, +c30, -0.5)

    dv_ext = V_EXT_CORE - V_EXT_REF  # 0.0 -> exits cleanly right along the pilaster edge at U_SEAM_R_EXT!
    qx_R = p_ref_R[0] + 0.5 * U_SEAM_R_EXT + c30 * dv_ext
    qy_R = p_ref_R[1] - c30 * U_SEAM_R_EXT + 0.5 * dv_ext
    rx_R, ry_R = qx_R - hx_R, qy_R - hy_R
    l_rR = math.hypot(rx_R, ry_R)
    rx_u, ry_u = rx_R / l_rR, ry_R / l_rR
    nx_Rc, ny_Rc = -ry_u, +rx_u
    nx_Rw, ny_Rw = +ry_u, -rx_u

    c_ray_R = (hx_R + nx_Rc * SEAM_GAP, hy_R + ny_Rc * SEAM_GAP, nx_Rc, ny_Rc)
    r_ray_R = (hx_R + nx_Rw * SEAM_GAP, hy_R + ny_Rw * SEAM_GAP, nx_Rw, ny_Rw)

    center_main = clip_halfplane_2d(clip_halfplane_2d(raw_center, *c_miter_L), *c_miter_R_fus)
    left_stub_clean = clip_halfplane_2d(raw_left_stub, *l_miter_L)
    right_corner_stub = clip_halfplane_2d(clip_halfplane_2d(raw_right, *r_miter_R_fus), *c_ray_R)

    raw_center_cut = clip_halfplane_2d(batch_union([center_main, left_stub_clean, right_corner_stub]), *c_ray_R)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_ray_R)

    def _recessed_hinge_well(hx: float, hy: float) -> mf.Manifold:
        z_wt = HINGE_H + 1.80
        cyl = mf.Manifold.cylinder(z_wt + 2.0, R_CLR, R_CLR, 36).translate([hx, hy, -2.0])
        cone = mf.Manifold.cylinder(R_CLR * 1.15, R_CLR, 0.15, 36).translate([hx, hy, z_wt - 0.05])
        return batch_union([cyl, cone])

    well_L = _recessed_hinge_well(hx_L, hy_L)
    well_R = _recessed_hinge_well(hx_R, hy_R)
    raw_center_cut = batch_diff(raw_center_cut, [well_L, well_R])
    raw_left_moving = raw_left_moving - well_L
    raw_right_cut = raw_right_cut - well_R

    # Build BOTH Concealed Under-Dais 5-Knuckle PLA Tough+ PIP Hinges (`Z = 0 .. 40.5 mm`)!
    hLc_loc, hLw_loc = build_hidden_interior_pip_hinge(
        U_CUT_L, V_HL,
        total_h_mm=HINGE_H, n_knuckles=HINGE_N_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=+32.0, even_arm_len_mm=17.0, even_arm_half_w_mm=3.1,
        even_clip_planes=[
            (U_CUT_L + nx_Ls * SEAM_GAP, V_HL + ny_Ls * SEAM_GAP, nx_Ls, ny_Ls),
            (0.0, V_EXT_CORE - 1.8, 0.0, -1.0),
        ],
        odd_arm_angle_deg=+102.0, odd_arm_len_mm=14.5, odd_arm_half_w_mm=3.1,
        odd_clip_planes=[
            (U_CUT_L - nx_Ls * SEAM_GAP, V_HL - ny_Ls * SEAM_GAP, -nx_Ls, -ny_Ls),
            (0.0, V_EXT_CORE - 1.8, 0.0, -1.0),
            (-(ALCOVE_U_ABS - ALCOVE_HALF_W - 1.8), 0.0, +1.0, 0.0),
        ],
        style="gothic", top_cap=True,
    )
    hLc, hLw = _lw_to_world(hLc_loc), _lw_to_world(hLw_loc)

    dv_clip_r = (V_EXT_CORE - 1.8) - V_EXT_REF
    rw_back_pt = (p_ref_R[0] + c30 * dv_clip_r, p_ref_R[1] + 0.5 * dv_clip_r)
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=HINGE_H, n_knuckles=HINGE_N_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=+102.0, even_arm_len_mm=15.5, even_arm_half_w_mm=3.1,
        even_clip_planes=[
            c_ray_R,
            (0.0, V_EXT_CORE - 1.8, 0.0, -1.0),
            (0.0, hy_R + 0.35, 0.0, +1.0),
        ],
        odd_arm_angle_deg=+6.0, odd_arm_len_mm=17.0, odd_arm_half_w_mm=3.1,
        odd_clip_planes=[
            r_ray_R,
            (rw_back_pt[0], rw_back_pt[1], -c30, -0.5),
        ],
        style="gothic", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 5. Build Dead-Flat Z=0 Drop-Lock v2 Stepped Ritual Stone Altar Dais!
    dais_raw, dome_cuts = _build_altar_dais_raw(
        hx_L, hy_L, hx_R, hy_R, _lw_to_world, _rw_to_world,
    )

    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.4, base_wid_mm=2.4, top_len_mm=6.0, top_wid_mm=1.1,
        height_mm=2.8, clearance_mm=0.48, lead_in_mm=0.70, extra_top_mm=0.50,
    )
    cuts_d = [
        sock_p.translate([-15.3, V_BOSS, 0.0]),
        sock_p.translate([+15.3, V_BOSS, 0.0]),
        _lw_to_world(sock_p.translate([-59.0, V_BOSS, 0.0])),
        _rw_to_world(sock_p.translate([+59.0, V_BOSS, 0.0])),
        *dome_cuts,
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.4, height_z_mm=3.2)
        .rotate([0.0, 0.0, 180.0])
        .translate([0.0, Y_STAIR_BOT, 0.0]),
    ]
    dais = keep_main_island(clamp_z0_flat(batch_diff(dais_raw, cuts_d)))
    dais = keep_main_island(clamp_z0_flat(ensure_shield_upright(dais, 0.0, -46.0, 26.0, 0.92)))

    # 6. Build 2x Removable Print-Flat Vertical Stone-Slat Louver Doors (recessed deeply inside alcove reveals!)
    sh_flat, sh_up = _build_vertical_louver_stone_shutter(plug_depth=5.2, clearance=0.42)
    v_sh_front = V_INT_CORE + 1.35  # -2.85 mm (deep 3.90 mm shadow alcove reveal!)
    sh_L_seat = _lw_to_world(sh_up.translate([-ALCOVE_U_ABS, v_sh_front, ALCOVE_Z0 + 0.42]))
    sh_R_seat = _rw_to_world(sh_up.translate([+ALCOVE_U_ABS, v_sh_front, ALCOVE_Z0 + 0.42]))

    # 7. MANDATORY KINEMATIC VERIFICATION GATES
    left_with_sh = batch_union([left_wing, sh_L_seat])
    right_with_sh = batch_union([right_wing, sh_R_seat])

    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_with_sh, hx_L, hy_L, +120.0 * t_l),
            center_wall,
            rotate_around_z(right_with_sh, hx_R, hy_R, -120.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    dais_seated = dais.translate([0.0, 0.0, DECK_SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(dais_seated, walls_pip, max_dz_mm=160.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_with_sh, hx_L, hy_L, +120.0),
        center_wall,
        rotate_around_z(right_with_sh, hx_R, hy_R, -120.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, dais_seated, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        walls_pip,
        dais_seated,
        sh_flat.translate([-22.0, Y_STAIR_BOT - 24.0, 0.0]),
        sh_flat.translate([+22.0, Y_STAIR_BOT - 24.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": EXPECTED_BALCONY_Z_MM,
        "hero_azim_deg": -15.0,
        "rear_azim_deg": +166.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e12_hinged_walls": walls_pip,
            "e12_altar_dais": dais,
            "e12_shutter_left": sh_flat,
            "e12_shutter_right": sh_flat,
        },
        "pip_keys": ("e12_hinged_walls",),
        "floor_keys": ("e12_altar_dais",),
        "shutter_keys": ("e12_shutter_left", "e12_shutter_right"),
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
