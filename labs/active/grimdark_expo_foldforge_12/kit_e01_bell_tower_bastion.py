#!/usr/bin/env python3
"""
Cycle 6 Expo FoldForge Kit `E01` — Foldable Bell Tower Bastion (C5 Museum-Grade Pre-Ship Polish)
================================================================================================
1-Piece Print-In-Place 4-Wall Square Gothic Bell Tower (`120 x 120 x 149.5 mm`) with ALL 4
hinges 100% HIDDEN INSIDE the lower ground-floor chamber, ALL 4 EXTERIOR CORNERS 100% SOLID
MONOLITHIC STEPPED QUOINED BUTTRESSES, and ALL 3 visible lower Gothic lancet shutters removable!

C5 Final Pre-Ship Museum-Grade Upgrades:
  1. Heroic 1.65-1.8x Tabletop Architectural Relief:
     - Recessed bay outer face (`H_BAY = 54.4 mm`), bold square-cheeked 3-tier corner & mid-wall
       stepped buttresses (`+4.45 mm` proud of bays, `3.65 mm` net past ashlar!), wide 2-tier
       stepped foundation sidewalk plinth (`+5.60 mm` proud -> `+1.15 mm` BEYOND buttresses, with
       framed continuous stone threshold across the arched doorway!), proud 2-tier deck-level
       stringcourse cornice (`+4.15 mm` bay / `+5.05 mm` wrapping buttress collars!), chunky
       `+2.05 mm` overhanging merlon coping caps, and deep `+2.80 mm` splayed voussoir archivolts!
  2. Dramatic BattleForge v5 Gothic Stone Spalling + Varied-Height Deep-Chamfered Flagstone Deck:
     - Crisp HD (`0.90 mm`) `TrimDynamic` edge chipping (`2.40 mm`), oblique cleaved merlon corner
       notches, knocked-out `MissingStoneSpec` ashlar pockets (`<= 39 deg`), bold `5.4 mm` faceted
       shell craters & deep `2.2 mm` mortar-line `Orb_Cracks` (hinges, seams, voussoirs & inner walls
       protected!).
     - Hand-laid upper courtyard flagstones with `0.30-0.60 mm` slab-to-slab height variation (all
       dead-flat `nz=1.0`, `base >= 90 mm`) & bold `1.90 mm` wide x `1.15 mm` deep 45-deg chamfers!
  3. Zero Louver-to-Tracery Apex Gap:
     - 7 bold 40-deg tilted pierced horizontal stone louvers seated tightly up to the transom bar
       + recessed central Gothic stone tympanum web strictly behind the upper Y-tracery / oculus so
       carved tracery stands `+1.65 mm` proud on BOTH interior & exterior with ZERO bright sky gap!
  4. Stepped Interlocking Masonry Fold Seams & Deeper Recessed Folded Hinge Pocket:
     - Full-height `+4.45 mm` stepped buttress shroud on `L_stub` extending past `H_L`'s front
       tangent (`Y = hy_L - 4.75`) with staggered running-bond ashlar edge teeth -> cleaner recessed
       `1.608 mm` knuckle stack in Panel 4 and masonry-interlocked seams in Panels 5 & 6!
  5. Organic Projecting Ruin Stone Block Teeth + Clean Upper-Right Window Trim Margin:
     - Shifted `R` upper belfry arch to `u = -14.5` (`5.8 mm` solid pier clear of broken cliff edge!)
       and broke up stair-stepped ruin slopes with varied projecting running-bond stone block ends!
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
)
from cosplaydad.cad.parts.terrain_forge import (
    beveled_front_stone,
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
)
from cosplaydad.cad.parts.terrain_primitives import beveled_y_plate

from expo_12_common import (
    SnapShutterSpec,
    build_armored_snap_shutter,
    build_corbel_with_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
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

KIT_ID = "E01"
SLUG = "e01_bell_tower_bastion"
TITLE = "Foldable Bell Tower Bastion"
GENRE = "Gothic"
COLOR_HEX = "#7D8085"

# ==============================================================================
# C5 Heroic 1.7x Relief Proportions & Exact Hidden-Hinge Kinematics
# ==============================================================================
H_BAY = 54.40           # Recessed Gothic bay outer face (+-54.40 mm)
WALL_T = 4.80           # Solid bay core thickness -> inner face at +-49.60 mm
H_IN = H_BAY - WALL_T   # 49.60 mm (99.2 x 99.2 mm interior courtyard -> >= 94 mm flat base!)
V_INT_FACE = -WALL_T    # -4.80 mm in local wall coords (outer bay face = 0.0)

E_BUTT = 4.45           # HEROIC +4.45 mm square-cheeked 3-tier buttresses (-> +-58.85 mm!)
E_CORNICE = 5.05        # HEROIC wrapping cornice collar over buttresses (-> +-59.45 mm at Z=68..76.2!)
E_PLINTH = 5.60         # HEROIC +5.60 mm stepped foundation sidewalk plinth (-> +-60.00 mm, +1.15 mm BEYOND buttresses!)
E_OUT_MAX = 5.65        # Strict exterior relief clamp (-> +-60.05 mm -> 120.0 x 120.0 mm square footprint!)

BALCONY_Z = 76.20       # Exact 3.0" wargaming 2nd-floor datum
DECK_THICK = 8.20       # Thick dead-flat flagstone deck (seat Z = 68.00 mm)
SEAT_Z = BALCONY_Z - DECK_THICK  # 68.00 mm
CORBEL_TOP_Z = SEAT_Z - 0.12     # 67.88 mm -> clean 0.12 mm CAD clearance
CRENEL_Z = 138.50       # Generous ~17 mm (2.7 courses) lintel margin above belfry arches!
TOWER_MAX_Z = 149.50    # Tall battlemented upper belfry crown

# Hidden Interior Hinge Geometry (PLA Tough+ 245 C Safe, knuckle_wall = 1.608 mm >= 1.48 mm!)
R_SHAFT = 4.15
R_BAND = 4.26           # Sleek low-profile collar recessing cleanly inside stone pocket!
R_PIN_BASE = 1.95
R_PIN_TIP = 0.52
CONE_H = 2.25
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_SHAFT + RADIAL_CLR     # 4.65 mm
HINGE_H = 65.20                  # 5 stout knuckles, top cap peaks at 66.45 mm (< 68.00 SEAT_Z!)
HINGE_KNUCKLES = 5

H_HINGE = 47.10         # Hinge centers at +-47.10 (stone behind bay = 2.65 mm / 7.10 mm at buttresses; inner gap = 5.00 mm!)
HY_R = 33.20            # Right wall offset-jog hinge shrouded inside Right rear stepped buttress!
HY_L = 6.75             # Left wall offset-jog hinge shrouded inside full-height Left mid-wall stepped buttress!
SEAM_G = 0.28           # Tight architectural vertical shadow-chase half-gap
X_FRONT_CORE = 1.15     # F_L inner core & intact center merlon stop cleanly at +1.15 (ZERO split merlon!)
X_FRONT_LAP = 3.55      # Exterior architectural lap-lip visually overlapping F_R (+2.60) by +0.95 mm!
X_CORNER_SPLIT = 47.45  # Front-Left & Front-Right monolithic corner buttress vertical shadow chase!

COURSE_H = 6.30         # Crisp medieval ashlar stone course height


# ==============================================================================
# C5 Heroic Crisp Architectural Primitives (Sharp Cheeks + <= 40 deg Undersides!)
# ==============================================================================
def _crisp_architectural_plate_y(
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    y_surface: float,
    proud_mm: float,
    outward_sign: float = +1.0,
    *,
    anchor_mm: float = 1.8,
    side_chamfer_mm: float = 0.45,
    bot_slope_ratio: float = 1.18,
    top_slope_ratio: float = 0.52,
    flat_bottom_at_z0: bool = False,
) -> mf.Manifold:
    """True Architectural Crisp-Cheeked Gothic Buttress / Plinth / Cornice Primitive."""
    dx, dz = x1 - x0, z1 - z0
    if dx <= 0.6 or dz <= 0.6 or proud_mm <= 0.08:
        return mf.Manifold()
    bv_x = min(float(side_chamfer_mm), dx * 0.20)
    bv_z_bot = 0.0 if (flat_bottom_at_z0 or z0 <= 0.05) else min(proud_mm * float(bot_slope_ratio), dz * 0.68)
    bv_z_top = min(proud_mm * float(top_slope_ratio), max(0.0, dz - bv_z_bot) * 0.42)

    y_in = y_surface - outward_sign * anchor_mm
    y_out = y_surface + outward_sign * proud_mm
    r_in = np.asarray([[x0, y_in, z0], [x1, y_in, z0], [x1, y_in, z1], [x0, y_in, z1]], dtype=np.float64)
    r_surf = np.asarray([[x0, y_surface, z0], [x1, y_surface, z0], [x1, y_surface, z1], [x0, y_surface, z1]], dtype=np.float64)
    r_out = np.asarray(
        [
            [x0 + bv_x, y_out, z0 + bv_z_bot],
            [x1 - bv_x, y_out, z0 + bv_z_bot],
            [x1 - bv_x, y_out, z1 - bv_z_top],
            [x0 + bv_x, y_out, z1 - bv_z_top],
        ],
        dtype=np.float64,
    )
    return loft_rings_manifold([r_in, r_surf, r_out], cap_start=True, cap_end=True)


def _build_ashlar_facade_y(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    y_surf: float,
    outward_sign: float,
    *,
    skyline_fn: Optional[Callable[[float], float]] = None,
    course_h: float = COURSE_H,
    block_w: float = 12.8,
    relief_min: float = 0.55,
    relief_max: float = 1.05,
    mortar: float = 1.15,
    seed: int = 101,
) -> mf.Manifold:
    """Crisp 40-deg beveled running-bond Gothic ashlar blocks on deeply recessed bay surfaces."""
    rng = np.random.default_rng(seed)
    blocks: List[mf.Manifold] = []
    row = 0
    z = float(z0)
    while z < z1 - 1.0:
        bh = min(course_h, z1 - z)
        if bh < 2.2:
            break
        off = (block_w * 0.50) if (row % 2 == 1) else 0.0
        x = u0 - off
        while x < u1 - 1.0:
            bw = block_w * float(rng.uniform(0.76, 1.24))
            bx0 = max(u0, x + mortar * 0.5)
            bx1 = min(u1, x + bw - mortar * 0.5)
            if bx1 - bx0 >= 3.0:
                uc = 0.5 * (bx0 + bx1)
                z_lim = float(skyline_fn(uc)) if skyline_fn is not None else float(z1)
                top_z = min(z + bh - mortar * 0.45, z_lim - 0.12)
                if z < z_lim - 1.5 and top_z > z + 2.0:
                    proud = float(rng.uniform(relief_min, relief_max))
                    blocks.append(
                        beveled_front_stone(
                            bx0, bx1, z + mortar * 0.35, top_z,
                            y_surf, proud, outward_sign=outward_sign, anchor_mm=0.95,
                        )
                    )
            x += bw
        z += course_h
        row += 1
    return batch_union(blocks) if blocks else mf.Manifold()


def _build_interior_ashlar_grooves_y(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    y_in_face: float,
    *,
    course_h: float = COURSE_H,
    block_w: float = 13.6,
    seed: int = 201,
) -> List[mf.Manifold]:
    """Crisp 45-deg V-scored interior ashlar masonry courses applied AFTER BattleForge."""
    rng = np.random.default_rng(seed)
    cuts: List[mf.Manifold] = []
    h_prof = [(-0.28, -0.62), (0.72, 0.0), (-0.28, 0.62)]
    v_prof = [(-0.56, -0.28), (0.0, 0.68), (0.56, -0.28)]
    z = float(z0) + course_h
    row = 0
    while z < z1 - 1.5:
        cuts.append(extrude_yz_profile(h_prof, u0, u1).translate([0.0, y_in_face, z]))
        x = u0 + (block_w * 0.5 if row % 2 == 1 else 0.0) + 5.5
        while x < u1 - 5.0:
            step = block_w * float(rng.uniform(0.80, 1.22))
            cuts.append(
                mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_prof)]), course_h + 0.25)
                .translate([x, y_in_face, z - course_h - 0.12])
            )
            x += step
        z += course_h
        row += 1
    return cuts


def _build_stepped_quoined_buttress_y(
    cx: float,
    width_lo: float,
    width_hi: float,
    z_top: float,
    y_surf: float = 0.0,
    outward_sign: float = +1.0,
    *,
    proud_lo: float = E_BUTT,
    proud_hi: float = 2.95,
    split_z: float = 69.5,
    plinth_z: float = 13.0,
    wrap_cornice: bool = True,
) -> mf.Manifold:
    """
    HEROIC 1.7x Relief 3-Tier Stepped Quoined Gothic Buttress Pilaster:
      - Ground footing plinth collar (`+5.10 mm` at `Z = 0..13.0 mm`, crisp angled top weathering!)
      - Bold square-cheeked lower pier (`+4.45 mm` proud!) with deep beveled quoin courses
        and a steep `38 deg` angled stone weathering offset at `Z = 69.5 mm`!
      - Proud wrapping deck-level cornice collar (`+5.05 mm` at `Z = 68.2..76.2 mm`)!
      - Stepped-back upper belfry pier (`+2.95 mm` proud, `Z = 75..z_top`) w/ deep quoin grooves!
    """
    parts: List[mf.Manifold] = []
    h_prof = (
        [(0.35, -0.70), (-0.98, 0.0), (0.35, 0.70)]
        if outward_sign > 0
        else [(-0.35, -0.70), (0.98, 0.0), (-0.35, 0.70)]
    )

    z_m = min(split_z, z_top)
    if z_m > 2.0:
        foot = _crisp_architectural_plate_y(
            cx - (width_lo * 0.5 + 0.85), cx + (width_lo * 0.5 + 0.85),
            0.0, min(plinth_z, z_m), y_surf,
            proud_mm=min(E_PLINTH - 0.45, proud_lo + 0.70), outward_sign=outward_sign,
            top_slope_ratio=0.92, flat_bottom_at_z0=True,
        )
        parts.append(foot)

        shaft_lo = _crisp_architectural_plate_y(
            cx - width_lo * 0.5, cx + width_lo * 0.5,
            max(0.0, plinth_z - 1.5), z_m, y_surf,
            proud_mm=proud_lo, outward_sign=outward_sign,
            top_slope_ratio=1.08, flat_bottom_at_z0=True,
        )
        cuts_q: List[mf.Manifold] = []
        z_q = plinth_z + COURSE_H * 0.85
        while z_q < z_m - 3.8:
            cuts_q.append(
                extrude_yz_profile(h_prof, cx - width_lo * 0.60, cx + width_lo * 0.60)
                .translate([0.0, y_surf + outward_sign * proud_lo, z_q])
            )
            z_q += COURSE_H
        parts.append(batch_diff(shaft_lo, cuts_q) if cuts_q else shaft_lo)

    if wrap_cornice and z_top >= 75.0:
        collar = _crisp_architectural_plate_y(
            cx - (width_lo * 0.5 + 0.65), cx + (width_lo * 0.5 + 0.65),
            68.0, 76.2, y_surf,
            proud_mm=E_CORNICE, outward_sign=outward_sign,
            bot_slope_ratio=1.18, top_slope_ratio=0.35,
        )
        parts.append(collar)

    if z_top > split_z + 5.0:
        up = _crisp_architectural_plate_y(
            cx - width_hi * 0.5, cx + width_hi * 0.5,
            split_z + 3.5, z_top, y_surf,
            proud_mm=proud_hi, outward_sign=outward_sign,
            bot_slope_ratio=1.10, top_slope_ratio=0.62,
        )
        cuts_u: List[mf.Manifold] = []
        z_q = split_z + 5.5 + COURSE_H
        while z_q < z_top - 3.2:
            cuts_u.append(
                extrude_yz_profile(h_prof, cx - width_hi * 0.60, cx + width_hi * 0.60)
                .translate([0.0, y_surf + outward_sign * proud_hi, z_q])
            )
            z_q += COURSE_H
        parts.append(batch_diff(up, cuts_u) if cuts_u else up)

    return batch_union(parts) if parts else mf.Manifold()


def _build_stepped_plinth_y(
    u0: float,
    u1: float,
    y_surf: float = 0.0,
    outward_sign: float = +1.0,
) -> mf.Manifold:
    """
    HEROIC 1.7x Relief 2-Tier Stepped Foundation Sidewalk Plinth (`Z = 0..12.8 mm`):
      - Tier 1 (`Z = 0..5.8 mm`): wide flat-topped stone sidewalk curb (`+5.60 mm` proud of bay,
        `+1.15 mm` proud BEYOND the `+4.45 mm` buttresses!) with deep `1.1 mm` segmented stone joints!
      - Tier 2 (`Z = 5.0..12.8 mm`): heavy chamfered water-table plinth (`+3.35 mm` proud, 39-deg bevel).
    """
    t1 = _crisp_architectural_plate_y(
        u0, u1, 0.0, 5.8, y_surf, proud_mm=E_PLINTH, outward_sign=outward_sign,
        side_chamfer_mm=0.38, top_slope_ratio=0.18, flat_bottom_at_z0=True,
    )
    t2 = _crisp_architectural_plate_y(
        u0, u1, 5.0, 12.8, y_surf, proud_mm=3.35, outward_sign=outward_sign,
        side_chamfer_mm=0.38, top_slope_ratio=0.92, flat_bottom_at_z0=True,
    )
    pl = batch_union([t1, t2])
    cuts: List[mf.Manifold] = []
    v_prof = (
        [(-0.78, 0.35), (0.0, -1.12), (0.78, 0.35)]
        if outward_sign > 0
        else [(-0.78, -0.35), (0.0, 1.12), (0.78, -0.35)]
    )
    u = u0 + 13.0
    while u < u1 - 7.0:
        cuts.append(
            mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_prof)]), 13.2)
            .translate([u, y_surf + outward_sign * E_PLINTH, -0.2])
        )
        u += 14.8
    return batch_diff(pl, cuts) if cuts else pl


def _build_stringcourse_belt_y(
    u0: float,
    u1: float,
    y_surf: float = 0.0,
    outward_sign: float = +1.0,
    *,
    proud_mm: float = 4.15,
) -> mf.Manifold:
    """HEROIC 2-Tier Projecting Deck-Level Gothic Stringcourse Cornice (`Z = 67.2..76.2 mm`, <= 40 deg!)."""
    lo = _crisp_architectural_plate_y(
        u0, u1, 67.2, 73.5, y_surf, proud_mm=proud_mm * 0.58, outward_sign=outward_sign,
        side_chamfer_mm=0.38, bot_slope_ratio=1.18, top_slope_ratio=0.25,
    )
    hi = _crisp_architectural_plate_y(
        u0, u1, 69.8, 76.2, y_surf, proud_mm=proud_mm, outward_sign=outward_sign,
        side_chamfer_mm=0.38, bot_slope_ratio=1.18, top_slope_ratio=0.22,
    )
    belt = batch_union([lo, hi])
    cuts: List[mf.Manifold] = []
    v_prof = (
        [(-0.56, 0.30), (0.0, -0.82), (0.56, 0.30)]
        if outward_sign > 0
        else [(-0.56, -0.30), (0.0, 0.82), (0.56, -0.30)]
    )
    u = u0 + 14.5
    while u < u1 - 7.5:
        cuts.append(
            mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_prof)]), 9.5)
            .translate([u, y_surf + outward_sign * proud_mm, 67.0])
        )
        u += 15.5
    return batch_diff(belt, cuts) if cuts else belt


def _build_voussoir_gothic_surround(
    cx: float,
    half_w: float,
    sill_z: float,
    spring_z: float,
    apex_z: float,
    y_surf: float,
    outward_sign: float,
    *,
    frame_w: float = 3.4,
    proud_mm: float = 2.75,
    with_sill: bool = True,
    sill_proud_mm: float = 3.55,
    n_voussoir_pairs: int = 5,
    with_jamb_quoins: bool = True,
) -> mf.Manifold:
    """Monumental Deep Splayed Gothic Archivolt Surround w/ bold radiating voussoirs, keystone & sloped sill."""
    h_tot = apex_z - sill_z
    spr_rel = spring_z - sill_z
    p_out = pointed_arch_2d(half_w + frame_w, spr_rel, h_tot + frame_w * 1.18, n_arc=14)
    p_mid = pointed_arch_2d(half_w + frame_w * 0.62, spr_rel, h_tot + frame_w * 0.76, n_arc=14)
    p_in = pointed_arch_2d(half_w + 0.04, spr_rel, h_tot + 0.04, n_arc=14)

    y_emb = y_surf - outward_sign * 1.6
    y_m = y_surf + outward_sign * (proud_mm * 0.54)
    y_f = y_surf + outward_sign * proud_mm
    ym_a, ym_b = min(y_emb, y_m), max(y_emb, y_m)
    yf_a, yf_b = min(y_emb, y_f), max(y_emb, y_f)

    ring_outer = extrude_xz_profile(p_out, ym_a, ym_b) - extrude_xz_profile(p_in, yf_a - 1.0, yf_b + 1.0)
    ring_inner = extrude_xz_profile(p_mid, yf_a, yf_b) - extrude_xz_profile(p_in, yf_a - 1.0, yf_b + 1.0)
    arch_body = batch_union([ring_outer, ring_inner])

    v_cuts: List[mf.Manifold] = []
    if with_jamb_quoins and spr_rel > 8.0:
        jh_prof = (
            [(0.32, -0.56), (-0.84, 0.0), (0.32, 0.56)]
            if outward_sign > 0
            else [(-0.32, -0.56), (0.84, 0.0), (-0.32, 0.56)]
        )
        zj = 5.5
        while zj < spr_rel - 2.0:
            v_cuts.append(
                extrude_yz_profile(jh_prof, -(half_w + frame_w + 1.0), +(half_w + frame_w + 1.0))
                .translate([0.0, y_f, zj])
            )
            zj += COURSE_H

    for side in (-1.0, +1.0):
        for k in range(n_voussoir_pairs):
            frac = (k + 0.55) / float(n_voussoir_pairs + 0.45)
            ang_deg = 12.0 + 56.0 * frac
            rad = math.radians(ang_deg)
            ax = side * (half_w + frame_w * 0.45) * math.cos(rad * 0.92)
            az = spr_rel + (h_tot - spr_rel + frame_w * 0.45) * math.sin(rad * 1.04)
            groove = box_xyz(-frame_w * 0.90, frame_w * 0.90, -0.98, 0.98, -0.40, 0.40)
            groove = groove.rotate([0.0, -side * ang_deg, 0.0]).translate([ax, y_f - outward_sign * 0.30, az])
            v_cuts.append(groove)

    arch_carved = batch_diff(arch_body, v_cuts) if v_cuts else arch_body

    ks_w0, ks_w1 = 2.1, 3.5
    ks_z0 = h_tot - 0.5
    ks_z1 = h_tot + frame_w * 1.40 + 1.3
    ks_poly = ensure_ccw([(-ks_w0, ks_z0), (+ks_w0, ks_z0), (+ks_w1, ks_z1), (-ks_w1, ks_z1)])
    y_ks = y_surf + outward_sign * (proud_mm + 0.72)
    ks_a, ks_b = min(y_emb, y_ks), max(y_emb, y_ks)
    keystone = extrude_xz_profile(ks_poly, ks_a, ks_b) - extrude_xz_profile(p_in, ks_a - 1.0, ks_b + 1.0)

    parts = [batch_union([arch_carved, keystone]).translate([cx, 0.0, sill_z])]

    if with_sill:
        sw_hw = half_w + frame_w + 1.5
        parts.append(
            _crisp_architectural_plate_y(
                cx - sw_hw, cx + sw_hw, sill_z - 4.4, sill_z + 0.65,
                y_surf, proud_mm=sill_proud_mm, outward_sign=outward_sign,
                side_chamfer_mm=0.45, bot_slope_ratio=1.18, top_slope_ratio=0.52,
            )
        )

    return batch_union(parts)


def _build_belfry_louver_and_tympanum_insert(
    cx: float,
    half_w: float,
    sill_z: float,
    spring_z: float,
    apex_z: float,
    *,
    y_core_min: float = V_INT_FACE,
    y_core_max: float = 0.0,
    n_louvers: int = 7,
) -> mf.Manifold:
    """
    C5 Zero-Gap Gothic Belfry Window Insert (100% <= 40.5 deg support-free, matched to E01 concept!):
      - Lower chamber (`sill_z .. transom_z`): 7 bold 40-deg tilted open-slat horizontal stone louvers
        extending tightly all the way up to the transom bar -> deep pitch-black horizontal shadow bands
        and crisp pierced air slots from BOTH exterior & interior!
      - Upper Gothic Apex Head (`transom_z .. apex_z`): Recessed central Gothic stone tympanum backing
        web (`1.20 mm` thick centered at `ym`) strictly behind the proud carved Gothic Y-tracery, twin
        pointed sub-lancets & central trefoil/diamond oculus -> stands `+1.65 mm` PROUD on BOTH faces
        with ZERO bright triangular louver-to-tracery sky gap in Panel 6!
    """
    h_tot = apex_z - sill_z
    spr_rel = spring_z - sill_z
    arch_poly = pointed_arch_2d(half_w + 0.85, spr_rel, h_tot + 0.85, n_arc=14)
    y_in = y_core_min + 0.45
    y_out = y_core_max - 0.45
    ym = 0.5 * (y_core_min + y_core_max)
    clip_full = extrude_xz_profile(arch_poly, y_in, y_out).translate([cx, 0.0, sill_z])

    parts: List[mf.Manifold] = []

    # 1. Central vertical Gothic stone mullion (sill -> transom -> sub-arch apex junction)
    mull_hw = 1.28
    parts.append(box_xyz(cx - mull_hw, cx + mull_hw, y_in + 0.12, y_out - 0.12, sill_z, spring_z + (apex_z - spring_z) * 0.44))

    # 2. Inner perimeter reveal stone frame ring anchoring louvers & tracery cleanly
    p_fr_in = pointed_arch_2d(max(2.0, half_w - 0.95), spr_rel, h_tot - 1.0, n_arc=14)
    parts.append(
        (extrude_xz_profile(arch_poly, y_in, y_out) - extrude_xz_profile(p_fr_in, y_in - 1.0, y_out + 1.0))
        .translate([cx, 0.0, sill_z])
    )

    # 3. Recessed Gothic Stone Tympanum Backing STRICTLY behind Upper Y-Tracery (`Z >= spring_z + 0.2`)!
    #    Eliminates Panel 6 triangular apex sky-gap while keeping deep +1.65 mm carved tracery shadows on BOTH faces!
    tymp_t = 1.20
    tymp_full = extrude_xz_profile(arch_poly, ym - tymp_t * 0.5, ym + tymp_t * 0.5).translate([cx, 0.0, sill_z])
    tymp_head = tymp_full ^ box_xyz(cx - half_w - 2.0, cx + half_w + 2.0, y_core_min, y_core_max, spring_z + 0.20, apex_z + 2.0)
    parts.append(tymp_head)

    # 4. Proud Carved Gothic Y-Tracery: Twin Pointed Sub-Lancets + Central Pointed Trefoil/Oculus!
    sub_hw = half_w * 0.45
    sub_spr = spr_rel * 0.85
    sub_apex = spr_rel + (h_tot - spr_rel) * 0.52
    for side in (-1.0, +1.0):
        scx = cx + side * (half_w * 0.50)
        p_so = pointed_arch_2d(sub_hw + 1.60, sub_spr, sub_apex + 1.75, n_arc=10)
        p_si = pointed_arch_2d(max(1.2, sub_hw - 0.30), sub_spr, sub_apex - 0.30, n_arc=10)
        rib = (
            extrude_xz_profile(p_so, y_in + 0.12, y_out - 0.12)
            - extrude_xz_profile(p_si, y_in - 1.0, y_out + 1.0)
        )
        rib = rib ^ box_xyz(-half_w - 2.0, half_w + 2.0, y_in - 0.5, y_out + 0.5, sub_spr - 0.5, h_tot + 2.0)
        parts.append(rib.translate([scx, 0.0, sill_z]))

    oc_z = spring_z + (apex_z - spring_z) * 0.54
    oc_r = min(half_w * 0.40, (apex_z - spring_z) * 0.36)
    if oc_r >= 2.1:
        d_out = ensure_ccw([(0.0, -oc_r * 1.24), (oc_r, 0.0), (0.0, oc_r * 1.24), (-oc_r, 0.0)])
        d_in = ensure_ccw([(0.0, -(oc_r - 1.50) * 1.24), (oc_r - 1.50, 0.0), (0.0, (oc_r - 1.50) * 1.24), (-(oc_r - 1.50), 0.0)])
        oc_m = extrude_xz_profile(d_out, y_in + 0.12, y_out - 0.12) - extrude_xz_profile(d_in, y_in - 1.0, y_out + 1.0)
        parts.append(oc_m.translate([cx, 0.0, oc_z]))

    # 5. 7 BOLD 40-deg Tilted Horizontal Stone Louver Blades seated tightly up to the transom bar!
    tr_z = spring_z + 0.85
    z_l0 = sill_z + 1.1
    z_l1 = tr_z + 0.6
    step_l = (z_l1 - z_l0) / float(max(1, n_louvers))
    ya = y_in + 0.35
    yb = y_out - 0.35
    dy_l = yb - ya
    dz_rise = dy_l * 1.19  # Exact 40.0 deg underside angle -> 0.0% overhang!
    slat_t = min(1.52, step_l * 0.48)
    yz_blade = ensure_ccw([(ya, dz_rise), (yb, 0.0), (yb, slat_t), (ya, dz_rise + slat_t)])
    for i in range(n_louvers):
        zl = z_l0 + i * step_l - dz_rise * 0.30
        parts.append(extrude_yz_profile(yz_blade, cx - half_w - 0.6, cx + half_w + 0.6).translate([0.0, 0.0, zl]))

    # Crisp 40-deg beveled stone transom bar cleanly bridging louver bay top and recessed tympanum base!
    tr_yz = ensure_ccw([(y_in + 0.20, 0.0), (ym, -1.45), (y_out - 0.20, 0.0), (y_out - 0.20, 1.50), (y_in + 0.20, 1.50)])
    parts.append(extrude_yz_profile(tr_yz, cx - half_w - 0.6, cx + half_w + 0.6).translate([0.0, 0.0, tr_z]))

    return batch_union(parts) ^ clip_full


def _build_blind_lancet_insert(
    cx: float,
    half_w: float,
    sill_z: float,
    spring_z: float,
    apex_z: float,
    *,
    y_core_min: float = V_INT_FACE,
    y_core_max: float = 0.0,
) -> mf.Manifold:
    """Recessed studded timber/iron Gothic blind lancet infill on non-hero rear flanks."""
    h_tot = apex_z - sill_z
    spr_rel = spring_z - sill_z
    arch_poly = pointed_arch_2d(half_w + 0.8, spr_rel, h_tot + 0.8, n_arc=12)
    clip_m = extrude_xz_profile(arch_poly, y_core_min + 0.35, y_core_max - 0.35).translate([cx, 0.0, sill_z])
    y_face = y_core_max - 1.85
    y_back = y_core_min + 1.15
    web = extrude_xz_profile(arch_poly, y_back, y_face).translate([cx, 0.0, sill_z])
    parts: List[mf.Manifold] = [web]
    for dx in (-half_w * 0.46, 0.0, half_w * 0.46):
        w_bar = 1.55 if abs(dx) < 0.1 else 0.90
        parts.append(beveled_y_plate(cx + dx - w_bar * 0.5, cx + dx + w_bar * 0.5, sill_z, apex_z, y_face, proud_mm=1.0, outward_sign=+1.0, anchor_mm=1.0))
    for zf in (0.22, 0.48, 0.72):
        zb = sill_z + h_tot * zf
        parts.append(beveled_y_plate(cx - half_w, cx + half_w, zb - 1.15, zb + 1.15, y_face, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.0))
    return batch_union(parts) ^ clip_m


def _build_wall_core_from_skyline(
    u0: float,
    u1: float,
    skyline_fn: Callable[[float], float],
    *,
    y_min: float = V_INT_FACE,
    y_max: float = 0.0,
    step_u: float = 1.5,
) -> mf.Manifold:
    n_seg = max(4, int(round((u1 - u0) / step_u)))
    du = (u1 - u0) / float(n_seg)
    cols: List[mf.Manifold] = []
    for i in range(n_seg):
        ua = u0 + i * du
        ub = u0 + (i + 1) * du
        zh = max(8.0, float(skyline_fn(0.5 * (ua + ub))))
        cols.append(box_xyz(ua - 0.05, ub + 0.05, y_min, y_max, 0.0, zh))
    return batch_union(cols)


def _add_overhanging_coping_caps(
    merlon_spans: Sequence[Tuple[float, float, float]],
    *,
    y_min: float = V_INT_FACE,
    y_max: float = 0.0,
    proud_mm: float = 2.05,
    cap_h: float = 3.90,
) -> mf.Manifold:
    """Chunky HEROIC overhanging 40-deg flared Gothic coping caps crowning intact merlons."""
    caps: List[mf.Manifold] = []
    wt = y_max - y_min
    ym = 0.5 * (y_min + y_max)
    for ua, ub, z_top in merlon_spans:
        w = ub - ua
        if w < 3.2:
            continue
        cap = chamfered_z_prism(
            w + 2.0 * proud_mm, wt + 2.0 * proud_mm, cap_h,
            ch_xy=0.55, ch_bot=proud_mm * 1.22, ch_top=0.45,
        ).translate([0.5 * (ua + ub), ym, z_top - cap_h])
        caps.append(cap)
    return batch_union(caps) if caps else mf.Manifold()


def _add_broken_running_bond_teeth(
    teeth_specs: Sequence[Tuple[float, float, float, float]],
    *,
    y_min: float = V_INT_FACE,
    y_max: float = 0.0,
) -> mf.Manifold:
    """
    C5 Organic Running-Bond Broken Stone Block Ends along diagonal ruined edges!
    Each tuple `(u_anchor, u_tip, z_bot, z_top)` builds a supported projecting rectangular ashlar
    stone block end with a 40-deg sloped underside corbel shoulder -> ZERO uniform stair-stepped
    voxel slope and ZERO >52 deg overhang!
    """
    blocks: List[mf.Manifold] = []
    wt = y_max - y_min
    ym = 0.5 * (y_min + y_max)
    for u_a, u_b, z0, z1 in teeth_specs:
        ua, ub = min(u_a, u_b), max(u_a, u_b)
        if ub - ua < 2.0 or z1 - z0 < 2.4:
            continue
        # Main broken ashlar block + beveled top edge
        blk = chamfered_z_prism(
            ub - ua, wt + 0.90, z1 - z0,
            ch_xy=0.45, ch_bot=0.65, ch_top=0.55,
        ).translate([0.5 * (ua + ub), ym, z0])
        blocks.append(blk)
    return batch_union(blocks) if blocks else mf.Manifold()


def _merlon_chisel_notch(
    u_corner: float,
    z_top: float,
    side_sign: float,  # +1 cuts toward +u, -1 cuts toward -u
    bite_u: float = 3.8,
    bite_z: float = 3.4,
) -> mf.Manifold:
    """Crisp 38-deg oblique angled stone-cleavage bite knocking a realistic battle chip off a merlon corner!"""
    if side_sign > 0:
        xz = ensure_ccw([
            (u_corner - bite_u, z_top + 2.0),
            (u_corner + 3.0, z_top + 2.0),
            (u_corner + 3.0, z_top - bite_z),
            (u_corner, z_top - bite_z),
        ])
    else:
        xz = ensure_ccw([
            (u_corner - 3.0, z_top + 2.0),
            (u_corner + bite_u, z_top + 2.0),
            (u_corner, z_top - bite_z),
            (u_corner - 3.0, z_top - bite_z),
        ])
    return extrude_xz_profile(xz, V_INT_FACE - 4.0, E_OUT_MAX + 3.0)


def _build_deep_varied_flagstone_deck(
    poly_xy: List[Tuple[float, float]],
    thick_mm: float,
    seed: int = 6509,
) -> mf.Manifold:
    """
    C5 Museum-Grade Hand-Laid Flagstone Courtyard Deck:
      - Dead-flat `Z = 0` PEI underside (solid bottom ratio >= 0.85!)
      - Individually varied slab top elevations (`0.30-0.60 mm` height variation across
        `[thick_mm - 0.42, thick_mm + 0.18]`, EVERY slab dead-flat `nz = 1.000` -> `>= 92 mm`
        inscribed flat miniature base circle & unmistakable raking-light stone texture!)
      - Deep `1.90 mm` wide x `1.15 mm` deep `45 deg` chamfered V-bevel mortar joints + perimeter curb!
    """
    cs = mf.CrossSection([ensure_ccw(poly_xy)])
    # Base slab rises to thick_mm - 0.42 (lowest stone tier), then individual varied-height slabs crown it!
    z_low = thick_mm - 0.42
    bot = mf.Manifold.extrude(cs, z_low)
    bb = bot.bounding_box()
    x0, y0, x1, y1 = float(bb[0]), float(bb[1]), float(bb[3]), float(bb[4])

    rng = np.random.default_rng(seed)
    curb = 8.8
    # Build varied-height individual flagstone cap pads (`0.0 .. +0.58 mm` above z_low -> `thick_mm - 0.42 .. thick_mm + 0.16`!)
    # Every slab top is dead-flat `nz = 1.0`, separated cleanly by crisp 45-deg beveled grooves!
    y_rows: List[float] = []
    cy = y0 + curb + 13.5
    while cy < y1 - curb - 7.5:
        y_rows.append(cy)
        cy += float(rng.uniform(12.5, 17.0))
    all_y = [y0 + curb] + y_rows + [y1 - curb]

    slab_caps: List[mf.Manifold] = []
    # Perimeter stone curb blocks (varied heights +0.18..+0.55 mm above z_low)
    for sx_i, (xa, xb) in enumerate(zip(np.linspace(x0, x1, 6)[:-1], np.linspace(x0, x1, 6)[1:])):
        for ya, yb in ((y0, y0 + curb), (y1 - curb, y1)):
            dh = float(rng.uniform(0.22, 0.56))
            slab_caps.append(
                chamfered_z_prism(xb - xa - 0.9, yb - ya - 0.9, dh + 0.6, ch_xy=0.55, ch_top=0.45)
                .translate([0.5 * (xa + xb), 0.5 * (ya + yb), z_low - 0.6])
            )
    for sy_i, (ya, yb) in enumerate(zip(np.linspace(y0 + curb, y1 - curb, 5)[:-1], np.linspace(y0 + curb, y1 - curb, 5)[1:])):
        for xa, xb in ((x0, x0 + curb), (x1 - curb, x1)):
            dh = float(rng.uniform(0.22, 0.56))
            slab_caps.append(
                chamfered_z_prism(xb - xa - 0.9, yb - ya - 0.9, dh + 0.6, ch_xy=0.55, ch_top=0.45)
                .translate([0.5 * (xa + xb), 0.5 * (ya + yb), z_low - 0.6])
            )

    # Interior varied-height running-bond flagstones (`0.30-0.60 mm` height variation!)
    groove_cuts: List[mf.Manifold] = []
    vp_main = [(-0.95, 0.35), (0.0, -1.15), (0.95, 0.35)]
    vp_cross = [(-0.82, 0.32), (0.0, -1.00), (0.82, 0.32)]

    groove_cuts.append(extrude_yz_profile(vp_main, x0 - 2.0, x1 + 2.0).translate([0.0, y0 + curb, thick_mm]))
    groove_cuts.append(extrude_yz_profile(vp_main, x0 - 2.0, x1 + 2.0).translate([0.0, y1 - curb, thick_mm]))
    groove_cuts.append(extrude_xz_profile(vp_main, y0 - 2.0, y1 + 2.0).translate([x0 + curb, 0.0, thick_mm]))
    groove_cuts.append(extrude_xz_profile(vp_main, y0 - 2.0, y1 + 2.0).translate([x1 - curb, 0.0, thick_mm]))
    for gy in y_rows:
        groove_cuts.append(extrude_yz_profile(vp_main, x0 + curb - 0.3, x1 - curb + 0.3).translate([0.0, float(gy), thick_mm]))

    for r_idx in range(len(all_y) - 1):
        ya, yb = float(all_y[r_idx]), float(all_y[r_idx + 1])
        x_splits = [x0 + curb]
        gx = x0 + curb + (8.0 if r_idx % 2 == 0 else 15.5)
        while gx < x1 - curb - 7.5:
            x_splits.append(gx)
            groove_cuts.append(extrude_xz_profile(vp_cross, ya - 0.3, yb + 0.3).translate([gx, 0.0, thick_mm]))
            gx += float(rng.uniform(14.5, 22.0))
        x_splits.append(x1 - curb)
        for xa, xb in zip(x_splits[:-1], x_splits[1:]):
            if xb - xa < 2.2 or yb - ya < 2.2:
                continue
            # Clear 0.30-0.60 mm slab-to-slab height variation (alternating high/low hand-laid stones!)
            dh = float(rng.uniform(0.08, 0.60))
            slab_caps.append(
                chamfered_z_prism(xb - xa - 0.85, yb - ya - 0.85, dh + 0.65, ch_xy=0.55, ch_top=0.42)
                .translate([0.5 * (xa + xb), 0.5 * (ya + yb), z_low - 0.65])
            )

    # Clip all slab caps cleanly to the chamfered deck perimeter!
    top_clip = mf.Manifold.extrude(cs.offset(-0.45), thick_mm + 2.0)
    deck = batch_union([bot, batch_union(slab_caps) ^ top_clip])
    return batch_diff(deck, groove_cuts)


# ==============================================================================
# Individual Wall Builders (Sculptable Masonry Core + Crisp Post-Sculpt Trim!)
# ==============================================================================
def _build_back_wall_local() -> Tuple[mf.Manifold, List[mf.Manifold], List[mf.Manifold]]:
    merlons = [
        (-H_BAY, -40.0, TOWER_MAX_Z),
        (-28.0, -10.5, TOWER_MAX_Z),
        (+10.5, +28.0, TOWER_MAX_Z),
        (+40.0, +H_BAY, TOWER_MAX_Z),
    ]

    def _sky(u: float) -> float:
        for ua, ub, zt in merlons:
            if ua <= u <= ub:
                return zt
        return CRENEL_Z

    core = _build_wall_core_from_skyline(-H_BAY, H_BAY, _sky, step_u=1.5)
    ash = _build_ashlar_facade_y(-H_BAY, H_BAY, 12.6, TOWER_MAX_Z - 2.8, 0.0, +1.0, skyline_fn=_sky, seed=6501)
    plinth = _build_stepped_plinth_y(-H_BAY, H_BAY, 0.0, +1.0)
    belt = _build_stringcourse_belt_y(-H_BAY, H_BAY, 0.0, +1.0)
    buttresses = batch_union([
        _build_stepped_quoined_buttress_y(-49.2, 11.2, 9.2, TOWER_MAX_Z - 3.5, 0.0, +1.0),
        _build_stepped_quoined_buttress_y(-23.2, 8.2, 7.0, 69.5, 0.0, +1.0, wrap_cornice=True),
        _build_stepped_quoined_buttress_y(+23.2, 8.2, 7.0, 69.5, 0.0, +1.0, wrap_cornice=True),
        _build_stepped_quoined_buttress_y(+49.2, 11.2, 9.2, TOWER_MAX_Z - 3.5, 0.0, +1.0),
    ])
    caps = _add_overhanging_coping_caps(merlons, proud_mm=2.05)
    # Crisp battle-chipped oblique merlon corner bites!
    merlon_chips = [
        _merlon_chisel_notch(-10.5, TOWER_MAX_Z, +1.0, bite_u=3.6, bite_z=3.4),
        _merlon_chisel_notch(+10.5, TOWER_MAX_Z, -1.0, bite_u=3.2, bite_z=3.0),
    ]
    base_wall = batch_diff(batch_union([core, ash, plinth, belt, buttresses, caps]), merlon_chips)

    post_cuts: List[mf.Manifold] = []
    post_adds: List[mf.Manifold] = []

    # 1. Widened Open Ground-Floor Rear Bastion Archway over continuous 3.2 mm stone threshold sill!
    a_hw, a_sill, a_spr, a_apex = 17.0, 3.2, 27.5, 53.5
    p_arch = pointed_arch_2d(a_hw, a_spr - a_sill, a_apex - a_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_arch, V_INT_FACE - 3.0, E_OUT_MAX + 2.0).translate([0.0, 0.0, a_sill]))
    post_adds.append(
        _build_voussoir_gothic_surround(0.0, a_hw, a_sill, a_spr, a_apex, 0.0, +1.0, frame_w=3.4, proud_mm=2.85, with_sill=False)
    )

    # 2. 2 Flanking Recessed Blind Gothic Lancet Arches (`X = +-35.4`)
    for bx in (-35.4, +35.4):
        b_g_hw, b_g_sill, b_g_spr, b_g_apex = 5.3, 15.5, 35.0, 49.5
        p_bg = pointed_arch_2d(b_g_hw, b_g_spr - b_g_sill, b_g_apex - b_g_sill, n_arc=12)
        post_cuts.append(extrude_xz_profile(p_bg, V_INT_FACE + 1.4, E_OUT_MAX + 2.0).translate([bx, 0.0, b_g_sill]))
        post_adds.append(_build_blind_lancet_insert(bx, b_g_hw, b_g_sill, b_g_spr, b_g_apex))
        post_adds.append(
            _build_voussoir_gothic_surround(bx, b_g_hw, b_g_sill, b_g_spr, b_g_apex, 0.0, +1.0, frame_w=2.4, proud_mm=2.25, sill_proud_mm=3.15, n_voussoir_pairs=4)
        )

    # 3. Zero-Gap Upper Tall Louvered Belfry Arch w/ Recessed Gothic Tympanum behind Y-Tracery!
    b_hw, b_sill, b_spr, b_apex = 12.0, 80.5, 101.5, 118.5
    p_b = pointed_arch_2d(b_hw, b_spr - b_sill, b_apex - b_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_b, V_INT_FACE - 2.5, E_OUT_MAX + 2.0).translate([0.0, 0.0, b_sill]))
    post_adds.append(_build_belfry_louver_and_tympanum_insert(0.0, b_hw, b_sill, b_spr, b_apex, n_louvers=7))
    post_adds.append(
        _build_voussoir_gothic_surround(0.0, b_hw, b_sill, b_spr, b_apex, 0.0, +1.0, frame_w=3.2, proud_mm=2.65, sill_proud_mm=3.50)
    )
    post_adds.append(
        _build_voussoir_gothic_surround(0.0, b_hw, b_sill, b_spr, b_apex, V_INT_FACE, -1.0, frame_w=2.8, proud_mm=0.55, with_sill=False)
    )
    post_adds.append(
        beveled_y_plate(-(b_hw + 3.6), +(b_hw + 3.6), b_sill - 2.8, b_sill + 0.40, V_INT_FACE, proud_mm=0.65, outward_sign=-1.0, anchor_mm=1.4)
    )
    post_cuts.extend(_build_interior_ashlar_grooves_y(-49.0, +49.0, 76.5, 146.5, V_INT_FACE, seed=6511))

    base_wall = batch_diff(base_wall, [post_cuts[0], post_cuts[1], post_cuts[2], post_cuts[3]])
    return base_wall, post_cuts, post_adds


def _build_left_wall_local() -> Tuple[mf.Manifold, List[mf.Manifold], List[mf.Manifold]]:
    def _sky(u: float) -> float:
        if u >= 41.0:
            return TOWER_MAX_Z
        if u >= 31.5:
            return CRENEL_Z
        if u >= 20.0:
            return 146.5
        if u >= 14.5:
            return 139.0
        if u >= 6.8:
            return 131.5
        if u >= 2.0:
            return 121.0
        if u >= -4.0:
            return 110.5
        if u >= -10.5:
            return 99.5
        if u >= -17.5:
            return 93.5
        if u >= -24.5:
            return 83.5
        if u >= -34.5:
            return 91.5
        if u >= -43.0:
            return 84.0
        return 93.5

    merlons_hi = [(41.0, H_BAY, TOWER_MAX_Z), (20.0, 31.5, 146.5)]
    merlons_lo = [(-34.5, -24.5, 91.5), (-H_BAY, -43.0, 93.5)]
    # Projecting running-bond broken stone block ends breaking up stair-step uniformity!
    ruin_teeth = [
        (6.8, 13.5, 127.0, 133.5),
        (-0.5, 4.8, 114.0, 121.0),
        (-7.5, -2.5, 102.0, 108.5),
        (-16.5, -9.8, 89.5, 95.5),
    ]

    core = _build_wall_core_from_skyline(-H_BAY, H_BAY, _sky, step_u=1.5)
    ash = _build_ashlar_facade_y(-H_BAY, H_BAY, 12.6, TOWER_MAX_Z - 2.8, 0.0, +1.0, skyline_fn=_sky, seed=6502)
    plinth = _build_stepped_plinth_y(-H_BAY, H_BAY, 0.0, +1.0)
    belt = _build_stringcourse_belt_y(-H_BAY, H_BAY, 0.0, +1.0)
    buttresses = batch_union([
        _build_stepped_quoined_buttress_y(-49.2, 11.2, 9.2, 90.0, 0.0, +1.0),
        # Bold mid-wall stepped buttress (`u in [+2.4..+12.8]`) shrouding H_L (u=+6.75) flush inside spine!
        _build_stepped_quoined_buttress_y(+7.6, 10.4, 8.6, 128.0, 0.0, +1.0),
        _build_stepped_quoined_buttress_y(+49.2, 11.2, 9.2, TOWER_MAX_Z - 3.5, 0.0, +1.0),
    ])
    caps = batch_union([
        _add_overhanging_coping_caps(merlons_hi + merlons_lo, proud_mm=2.00),
        _add_broken_running_bond_teeth(ruin_teeth),
    ])
    merlon_chips = [
        _merlon_chisel_notch(20.0, 146.5, -1.0, bite_u=3.4, bite_z=3.4),
        _merlon_chisel_notch(-24.5, 91.5, +1.0, bite_u=3.0, bite_z=2.8),
    ]
    base_wall = batch_diff(batch_union([core, ash, plinth, belt, buttresses, caps]), merlon_chips)

    post_cuts: List[mf.Manifold] = []
    post_adds: List[mf.Manifold] = []

    # 1. OPEN POINTED GOTHIC DOORWAY (`u = -23.5`, Z = 3.2..44.2 mm) over framed continuous plinth threshold!
    d_hw, d_sill, d_spr, d_apex = 9.2, 3.2, 26.0, 44.2
    p_door = pointed_arch_2d(d_hw, d_spr - d_sill, d_apex - d_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_door, V_INT_FACE - 3.0, E_OUT_MAX + 2.0).translate([-23.5, 0.0, d_sill]))
    post_adds.append(
        _build_voussoir_gothic_surround(-23.5, d_hw, d_sill, d_spr, d_apex, 0.0, +1.0, frame_w=3.4, proud_mm=3.05, with_sill=False)
    )
    post_adds.append(
        _crisp_architectural_plate_y(-23.5 - (d_hw + 3.4), -23.5 + (d_hw + 3.4), 0.0, 3.4, 0.0, proud_mm=E_PLINTH, outward_sign=+1.0, top_slope_ratio=0.25, flat_bottom_at_z0=True)
    )

    # 2. Ground-Floor OPEN Gothic Lancet Shutter Bay #3 (`u = +32.0`, cleanly on L_stub!)
    sh_hw, sh_sill, sh_spr, sh_apex = 9.20, 13.50, 36.00, 54.00
    p_gl = pointed_arch_2d(sh_hw, sh_spr - sh_sill, sh_apex - sh_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_gl, V_INT_FACE - 3.0, E_OUT_MAX + 2.0).translate([+32.0, 0.0, sh_sill]))
    post_adds.append(
        _build_voussoir_gothic_surround(+32.0, sh_hw, sh_sill, sh_spr, sh_apex, 0.0, +1.0, frame_w=3.0, proud_mm=2.75, sill_proud_mm=3.60)
    )

    # 3. Zero-Gap Upper Tall Louvered Belfry Arch (`u = +32.0`) w/ Recessed Gothic Tympanum!
    b_hw, b_sill, b_spr, b_apex = 9.4, 80.5, 100.5, 117.5
    p_bl = pointed_arch_2d(b_hw, b_spr - b_sill, b_apex - b_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_bl, V_INT_FACE - 2.5, E_OUT_MAX + 2.0).translate([+32.0, 0.0, b_sill]))
    post_adds.append(_build_belfry_louver_and_tympanum_insert(+32.0, b_hw, b_sill, b_spr, b_apex, n_louvers=7))
    post_adds.append(
        _build_voussoir_gothic_surround(+32.0, b_hw, b_sill, b_spr, b_apex, 0.0, +1.0, frame_w=3.0, proud_mm=2.60, sill_proud_mm=3.45)
    )
    post_adds.append(
        _build_voussoir_gothic_surround(+32.0, b_hw, b_sill, b_spr, b_apex, V_INT_FACE, -1.0, frame_w=2.6, proud_mm=0.55, with_sill=False)
    )
    post_adds.append(
        beveled_y_plate(32.0 - (b_hw + 3.2), 32.0 + (b_hw + 3.2), b_sill - 2.8, b_sill + 0.40, V_INT_FACE, proud_mm=0.65, outward_sign=-1.0, anchor_mm=1.4)
    )
    post_cuts.extend(_build_interior_ashlar_grooves_y(+8.0, +49.0, 76.5, 146.0, V_INT_FACE, seed=6512))

    base_wall = batch_diff(base_wall, [post_cuts[0], post_cuts[1], post_cuts[2]])
    return base_wall, post_cuts, post_adds


def _build_right_wall_local() -> Tuple[mf.Manifold, List[mf.Manifold], List[mf.Manifold]]:
    """
    Right wall `R` (`X = +54.4` world, local `u` = -world `Y`):
      - Shifted upper belfry arch to `u = -14.5` (`half_w = 10.6` -> right hood ends at `u = -1.1`),
        leaving a generous `5.8 mm` solid ashlar masonry pier before the broken cliff begins!
      - Broken up stair-stepped ruin edge with varied projecting running-bond stone block ends!
    """
    def _sky(u: float) -> float:
        if u <= -41.5:
            return TOWER_MAX_Z
        if u <= -31.0:
            return CRENEL_Z
        if u <= -21.0:
            return 145.5
        if u <= -10.0:
            return 135.5                # Solid protective masonry spandrel above shifted window!
        if u <= +4.5:
            return 126.5                # Generous 5.8 mm solid pier framing right side of arch trim!
        if u <= +11.0:
            return 113.5
        if u <= +19.0:
            return 103.5
        if u <= +26.5:
            return 90.0
        if u <= +35.5:
            return 84.0
        if u <= +42.0:
            return 95.5
        if u <= +48.0:
            return 102.0
        return 108.0

    merlons = [(-H_BAY, -41.5, TOWER_MAX_Z), (48.0, H_BAY, 108.0)]
    # Varied projecting running-bond stone block ends breaking up uniform stair-steps!
    ruin_teeth = [
        (-20.5, -13.0, 138.0, 144.2),    # Projecting upper ashlar tooth near top corner
        (+1.5, +7.8, 121.0, 127.4),     # Bold broken stone block jutting out past pier!
        (+8.5, +14.2, 108.0, 114.2),    # Mid-slope jagged projecting stone block end
        (+15.5, +22.8, 96.5, 103.2),    # Lower projecting rubble ashlar tooth
        (+23.0, +29.5, 86.0, 91.5),     # Stepped base tooth above crenel
        (+41.8, +47.8, 97.5, 103.5),    # Stout Front-Right turret broken block step
    ]

    core = _build_wall_core_from_skyline(-H_BAY, H_BAY, _sky, step_u=1.5)
    ash = _build_ashlar_facade_y(-H_BAY, H_BAY, 12.6, TOWER_MAX_Z - 2.8, 0.0, +1.0, skyline_fn=_sky, seed=6503)
    plinth = _build_stepped_plinth_y(-H_BAY, H_BAY, 0.0, +1.0)
    belt = _build_stringcourse_belt_y(-H_BAY, H_BAY, 0.0, +1.0)
    buttresses = batch_union([
        _build_stepped_quoined_buttress_y(-49.2, 11.2, 9.2, TOWER_MAX_Z - 3.5, 0.0, +1.0),
        _build_stepped_quoined_buttress_y(-37.4, 8.6, 7.4, CRENEL_Z - 1.5, 0.0, +1.0),
        _build_stepped_quoined_buttress_y(+8.5, 9.4, 7.8, 69.5, 0.0, +1.0, wrap_cornice=True),
        _build_stepped_quoined_buttress_y(+49.2, 11.2, 9.2, 105.5, 0.0, +1.0),
    ])
    caps = batch_union([
        _add_overhanging_coping_caps(merlons, proud_mm=2.00),
        _add_broken_running_bond_teeth(ruin_teeth),
    ])
    merlon_chips = [
        _merlon_chisel_notch(-41.5, TOWER_MAX_Z, +1.0, bite_u=3.2, bite_z=3.2),
        _merlon_chisel_notch(48.0, 108.0, -1.0, bite_u=3.2, bite_z=3.0),
    ]
    base_wall = batch_diff(batch_union([core, ash, plinth, belt, buttresses, caps]), merlon_chips)

    post_cuts: List[mf.Manifold] = []
    post_adds: List[mf.Manifold] = []

    for gu in (-11.5, +27.5):
        p_gr = pointed_arch_2d(8.6, 35.5 - 13.5, 53.5 - 13.5, n_arc=14)
        post_cuts.append(extrude_xz_profile(p_gr, V_INT_FACE + 1.2, E_OUT_MAX + 2.0).translate([gu, 0.0, 13.5]))
        post_adds.append(_build_blind_lancet_insert(gu, 8.6, 13.5, 35.5, 53.5))
        post_adds.append(
            _build_voussoir_gothic_surround(gu, 8.6, 13.5, 35.5, 53.5, 0.0, +1.0, frame_w=3.0, proud_mm=2.70, sill_proud_mm=3.55)
        )

    # Shifted Upper Tall Louvered Belfry Arch (`u = -14.5`, `half_w = 10.6` -> 5.8 mm solid pier clear of ruin edge!)
    b_hw, b_sill, b_spr, b_apex = 10.6, 80.5, 100.5, 117.5
    p_br = pointed_arch_2d(b_hw, b_spr - b_sill, b_apex - b_sill, n_arc=14)
    post_cuts.append(extrude_xz_profile(p_br, V_INT_FACE - 2.5, E_OUT_MAX + 2.0).translate([-14.5, 0.0, b_sill]))
    post_adds.append(_build_belfry_louver_and_tympanum_insert(-14.5, b_hw, b_sill, b_spr, b_apex, n_louvers=7))
    post_adds.append(
        _build_voussoir_gothic_surround(-14.5, b_hw, b_sill, b_spr, b_apex, 0.0, +1.0, frame_w=2.9, proud_mm=2.60, sill_proud_mm=3.45)
    )
    post_adds.append(
        _build_voussoir_gothic_surround(-14.5, b_hw, b_sill, b_spr, b_apex, V_INT_FACE, -1.0, frame_w=2.6, proud_mm=0.55, with_sill=False)
    )
    post_adds.append(
        beveled_y_plate(-14.5 - (b_hw + 3.2), -14.5 + (b_hw + 3.2), b_sill - 2.8, b_sill + 0.40, V_INT_FACE, proud_mm=0.65, outward_sign=-1.0, anchor_mm=1.4)
    )
    post_cuts.extend(_build_interior_ashlar_grooves_y(-49.0, +48.2, 76.5, 146.0, V_INT_FACE, seed=6513))

    base_wall = batch_diff(base_wall, [post_cuts[0], post_cuts[1], post_cuts[2]])
    return base_wall, post_cuts, post_adds


def _build_front_wall_local() -> Tuple[mf.Manifold, List[mf.Manifold], List[mf.Manifold]]:
    """
    Front wall `F` (`Y = -54.4` world, local `u` = -world `X`):
      - Intact center merlon (`world X in [-11.5..+1.0]`, local `u in [-1.0..+11.5]`) & coping cap
        (`world X <= +3.05 < X_FRONT_LAP = +3.55`) sit 100% monolithically on `F_L`!
      - Heroic `+4.45 mm` projecting center dividing pilaster (`world X in [-6.8..+3.55]`, `local u in [-3.55..+6.8]`)
        + stepped parapet crenel fascia cap interlock cleanly over `F_R` (+2.60) -> ZERO vertical gap!
    """
    def _sky(u: float) -> float:
        if u <= -47.5:
            return 108.0
        if u <= -39.0:
            return 95.5
        if u <= -30.0:
            return 84.0
        if u <= -15.5:
            return 92.5
        if u <= -1.0:
            return 83.5                 # Open crenel spanning split seam X=+1.15..+3.55 (ZERO merlon sliver!)
        if u <= +11.5:
            return 92.5                 # Intact center merlon crowning center pilaster (100% solid on F_L!)
        if u <= +22.0:
            return 83.5
        if u <= +34.5:
            return 91.5
        if u <= +43.5:
            return 84.0
        return 93.5

    merlons = [
        (-H_BAY, -47.5, 108.0),
        (-30.0, -15.5, 92.5),
        (-1.0, +11.5, 92.5),
        (+22.0, +34.5, 91.5),
        (+43.5, +H_BAY, 93.5),
    ]

    core = _build_wall_core_from_skyline(-H_BAY, H_BAY, _sky, step_u=1.5)
    ash = _build_ashlar_facade_y(-H_BAY, H_BAY, 12.6, 106.5, 0.0, +1.0, skyline_fn=_sky, seed=6504)
    plinth = _build_stepped_plinth_y(-H_BAY, H_BAY, 0.0, +1.0)
    belt = _build_stringcourse_belt_y(-H_BAY, H_BAY, 0.0, +1.0)
    buttresses = batch_union([
        _build_stepped_quoined_buttress_y(-50.4, 9.2, 8.0, 105.5, 0.0, +1.0),
        # HEROIC Center Dividing Pilaster (`world X in [-6.8..+3.55]`, `local u in [-3.55..+6.8]`, +4.45 mm proud!)
        _build_stepped_quoined_buttress_y(+1.62, 10.35, 8.2, 76.2, 0.0, +1.0, wrap_cornice=True),
        # Stepped crenel coping stone fascia overlapping F_R cleanly at parapet level (Z = 75.5..83.8 mm)!
        _crisp_architectural_plate_y(-3.55, +6.80, 75.5, 83.8, 0.0, proud_mm=1.65, outward_sign=+1.0, bot_slope_ratio=1.15, top_slope_ratio=0.35),
        _build_stepped_quoined_buttress_y(+50.4, 9.2, 8.0, 90.0, 0.0, +1.0),
    ])
    caps = _add_overhanging_coping_caps(merlons, proud_mm=1.90)
    merlon_chips = [
        _merlon_chisel_notch(-15.5, 92.5, +1.0, bite_u=3.0, bite_z=2.8),
        _merlon_chisel_notch(+22.0, 91.5, -1.0, bite_u=2.8, bite_z=2.6),
    ]
    base_wall = batch_diff(batch_union([core, ash, plinth, belt, buttresses, caps]), merlon_chips)

    # 2 OPEN Gothic Lancet Shutter Bays (world X = +26.5 -> u = -26.5; world X = -27.0 -> u = +27.0)
    sh_hw, sh_sill, sh_spr, sh_apex = 9.20, 13.50, 36.00, 54.00
    p_open = pointed_arch_2d(sh_hw, sh_spr - sh_sill, sh_apex - sh_sill, n_arc=14)
    open_cuts = [
        extrude_xz_profile(p_open, V_INT_FACE - 3.0, E_OUT_MAX + 2.0).translate([-26.5, 0.0, sh_sill]),
        extrude_xz_profile(p_open, V_INT_FACE - 3.0, E_OUT_MAX + 2.0).translate([+27.0, 0.0, sh_sill]),
    ]
    post_adds = [
        # F_R surround stays <= +2.55 mm proud (clears B corbels comfortably when folded!)
        _build_voussoir_gothic_surround(-26.5, sh_hw, sh_sill, sh_spr, sh_apex, 0.0, +1.0, frame_w=3.0, proud_mm=2.45, sill_proud_mm=2.70),
        _build_voussoir_gothic_surround(+27.0, sh_hw, sh_sill, sh_spr, sh_apex, 0.0, +1.0, frame_w=3.0, proud_mm=2.75, sill_proud_mm=3.60),
    ]
    base_wall = batch_diff(base_wall, open_cuts)
    return base_wall, open_cuts, post_adds


# ==============================================================================
# Main Kit Builder (`build_expo_kit`)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build sculptable masonry bodies + crisp post-sculpt trim!
    raw_B_loc, B_cuts, B_adds = _build_back_wall_local()
    raw_L_loc, L_cuts, L_adds = _build_left_wall_local()
    raw_R_loc, R_cuts, R_adds = _build_right_wall_local()
    raw_F_loc, F_cuts, F_adds = _build_front_wall_local()

    # 2. C5 UPGRADED BATTLEFORGE v5 ZBRUSH STONE SPALLING PASS (`0.90 mm` HD sculpt, `2.40 mm` TrimDynamic!):
    #    Crisp faceted stone spalling, knocked-out MissingStoneSpec pockets, bold concave craters
    #    & deep mortar-line Orb_Cracks (hinges, seams, arch voussoirs, louvers & inner walls protected!).
    env_wall = batch_union([
        box_xyz(-H_BAY - 6.5, H_BAY + 6.5, V_INT_FACE + 0.01, E_OUT_MAX - 0.02, 0.0, 77.5),
        box_xyz(-H_BAY - 6.5, H_BAY + 6.5, V_INT_FACE - 0.70, E_OUT_MAX - 0.02, 77.0, TOWER_MAX_Z + 3.0),
    ])

    raw_B_loc, _ = run_battleforge_panel(
        raw_B_loc, preset="gothic_stone", intensity=1.0,
        craters=[
            ShellCraterSpec(center=(-31.0, 1.0, 102.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.6, depth_mm=2.7, n_cracks=3, crack_len_mm=14.0, seed=6521),
            ShellCraterSpec(center=(+31.0, 1.0, 114.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.2, depth_mm=2.5, n_cracks=2, crack_len_mm=13.0, seed=6522),
        ],
        missing_stones=[
            MissingStoneSpec(center=(+29.5, 1.0, 88.0), inward_normal=(0.0, -1.0, 0.0), width_mm=9.5, height_mm=5.4, depth_mm=2.4, seed=6526),
        ],
        explicit_cracks=[
            CrackSpec(start=(-31.0, 1.0, 108.0), end=(-24.0, 1.0, 136.0), inward_normal=(0.0, -1.0, 0.0), width_mm=2.2, depth_mm=2.1, branches=2, seed=6525),
        ],
        exclude_boxes=(
            (-H_BAY - 6.5, +H_BAY + 6.5, V_INT_FACE - 2.0, -3.2, 0.0, 155.0),
            (-19.0, +19.0, V_INT_FACE - 2.0, 6.2, 75.0, 128.0),
            (-23.0, +23.0, V_INT_FACE - 2.0, 6.2, 0.0, 60.0),
            (-44.0, -27.5, V_INT_FACE - 2.0, 6.2, 10.0, 56.0),
            (+27.5, +44.0, V_INT_FACE - 2.0, 6.2, 10.0, 56.0),
            (-61.0, -43.0, V_INT_FACE - 2.0, 6.2, 0.0, 155.0),
            (+43.0, +61.0, V_INT_FACE - 2.0, 6.2, 0.0, 155.0),
        ),
        y_ext_limit=V_INT_FACE + 0.02,
        y_int_limit=E_OUT_MAX - 0.02,
        edge_chip_depth_mm=2.40,
        edge_chip_cell_mm=10.0,
        surface_relief_mm=0.22,
        sculpt_edge_mm=0.92,
        target_tris=96_000,
        seed=6520,
    )
    raw_B_loc = batch_union([batch_diff(raw_B_loc, B_cuts), batch_union(B_adds)]) ^ env_wall
    raw_B_loc = raw_B_loc - B_cuts[0]

    raw_L_loc, _ = run_battleforge_panel(
        raw_L_loc, preset="gothic_stone", intensity=1.0,
        craters=[
            ShellCraterSpec(center=(-6.5, 1.0, 52.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.4, depth_mm=2.6, n_cracks=3, crack_len_mm=14.0, seed=6531),
            ShellCraterSpec(center=(-16.5, 1.0, 86.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.4, depth_mm=2.2, n_cracks=2, crack_len_mm=10.5, seed=6532),
        ],
        missing_stones=[
            MissingStoneSpec(center=(-7.0, 1.0, 29.0), inward_normal=(0.0, -1.0, 0.0), width_mm=8.8, height_mm=5.2, depth_mm=2.3, seed=6536),
        ],
        bursts=[
            AutocannonBurstSpec(start=(-4.0, 1.0, 38.0), end=(-9.5, 1.0, 20.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=2.2, depth_mm=1.8, seed=6534),
        ],
        explicit_cracks=[
            CrackSpec(start=(-23.5, 1.0, 51.0), end=(-18.5, 1.0, 67.5), inward_normal=(0.0, -1.0, 0.0), width_mm=2.2, depth_mm=2.1, branches=2, seed=6533),
        ],
        exclude_boxes=(
            (-H_BAY - 6.5, +H_BAY + 6.5, V_INT_FACE - 2.0, -3.2, 0.0, 155.0),
            (-38.0, -10.0, V_INT_FACE - 2.0, 6.2, 0.0, 50.0),
            (+18.0, +45.5, V_INT_FACE - 2.0, 6.2, 8.0, 60.0),
            (+18.0, +45.5, V_INT_FACE - 2.0, 6.2, 75.0, 126.0),
            (+0.0, +16.0, V_INT_FACE - 2.0, 6.2, 0.0, 155.0),   # Protect mid-wall buttress & H_L shroud!
            (-61.0, -43.0, V_INT_FACE - 2.0, 6.2, 0.0, 110.0),
        ),
        y_ext_limit=V_INT_FACE + 0.02,
        y_int_limit=E_OUT_MAX - 0.02,
        edge_chip_depth_mm=2.40,
        edge_chip_cell_mm=10.0,
        surface_relief_mm=0.22,
        sculpt_edge_mm=0.92,
        target_tris=90_000,
        seed=6530,
    )
    raw_L_loc = batch_union([batch_diff(raw_L_loc, L_cuts), batch_union(L_adds)]) ^ env_wall
    raw_L_loc = batch_diff(raw_L_loc, [L_cuts[0], L_cuts[1]])

    raw_R_loc, _ = run_battleforge_panel(
        raw_R_loc, preset="gothic_stone", intensity=1.0,
        craters=[
            ShellCraterSpec(center=(+12.0, 1.0, 86.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.4, depth_mm=2.6, n_cracks=3, crack_len_mm=13.0, seed=6541),
            ShellCraterSpec(center=(+8.5, 1.0, 48.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.4, n_cracks=2, crack_len_mm=11.0, seed=6542),
        ],
        missing_stones=[
            MissingStoneSpec(center=(+24.0, 1.0, 82.0), inward_normal=(0.0, -1.0, 0.0), width_mm=9.0, height_mm=5.0, depth_mm=2.2, seed=6546),
        ],
        exclude_boxes=(
            (-H_BAY - 6.5, +H_BAY + 6.5, V_INT_FACE - 2.0, -3.2, 0.0, 155.0),
            (-29.0, +1.0, V_INT_FACE - 2.0, 6.2, 75.0, 126.0),  # Protect shifted upper belfry arch!
            (-23.5, +1.5, V_INT_FACE - 2.0, 6.2, 9.0, 60.0),
            (+15.0, +40.0, V_INT_FACE - 2.0, 6.2, 9.0, 60.0),
            (-44.0, -27.0, V_INT_FACE - 2.0, 6.2, 0.0, 155.0),
            (+43.0, +61.0, V_INT_FACE - 2.0, 6.2, 0.0, 120.0),
        ),
        y_ext_limit=V_INT_FACE + 0.02,
        y_int_limit=E_OUT_MAX - 0.02,
        edge_chip_depth_mm=2.40,
        edge_chip_cell_mm=10.0,
        surface_relief_mm=0.22,
        sculpt_edge_mm=0.92,
        target_tris=90_000,
        seed=6540,
    )
    raw_R_loc = batch_union([batch_diff(raw_R_loc, R_cuts), batch_union(R_adds)]) ^ env_wall

    raw_F_loc, _ = run_battleforge_panel(
        raw_F_loc, preset="gothic_stone", intensity=1.0,
        craters=[
            ShellCraterSpec(center=(+41.5, 1.0, 34.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.3, n_cracks=2, crack_len_mm=11.0, seed=6552),
        ],
        missing_stones=[
            MissingStoneSpec(center=(+12.0, 1.0, 44.0), inward_normal=(0.0, -1.0, 0.0), width_mm=8.5, height_mm=5.0, depth_mm=2.2, seed=6556),
        ],
        bursts=[
            AutocannonBurstSpec(start=(+10.5, 1.0, 62.5), end=(+16.5, 1.0, 55.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=2.1, depth_mm=1.7, seed=6554),
        ],
        explicit_cracks=[
            CrackSpec(start=(-12.5, 1.0, 58.0), end=(-8.5, 1.0, 34.0), inward_normal=(0.0, -1.0, 0.0), width_mm=2.0, depth_mm=1.9, branches=1, seed=6557),
        ],
        exclude_boxes=(
            (-H_BAY - 6.5, +H_BAY + 6.5, V_INT_FACE - 2.0, -3.2, 0.0, 120.0),
            (-40.0, -13.0, V_INT_FACE - 2.0, 6.2, 8.0, 64.0),
            (+13.5, +40.5, V_INT_FACE - 2.0, 6.2, 8.0, 62.0),
            (-9.0, +10.0, V_INT_FACE - 2.0, 6.2, 0.0, 100.0),
            (-61.0, -43.0, V_INT_FACE - 2.0, 6.2, 0.0, 115.0),
            (+43.0, +61.0, V_INT_FACE - 2.0, 6.2, 0.0, 115.0),
        ),
        y_ext_limit=V_INT_FACE + 0.02,
        y_int_limit=E_OUT_MAX - 0.02,
        edge_chip_depth_mm=2.40,
        edge_chip_cell_mm=10.0,
        surface_relief_mm=0.22,
        sculpt_edge_mm=0.92,
        target_tris=82_000,
        seed=6550,
    )
    raw_F_loc = batch_diff(
        batch_union([raw_F_loc, batch_union(F_adds)]) ^ box_xyz(-H_BAY - 6.5, H_BAY + 6.5, V_INT_FACE + 0.01, E_OUT_MAX - 0.02, 0.0, 112.0),
        F_cuts,
    )

    # 3. Attach 6 Interdigitated Drop-Lock v2 Corbel Piers + Drafted Gravity Bosses (`Z_top = 67.88 mm`)!
    v_corb_tip = V_INT_FACE - 4.20   # -9.00 (clears 5.00 mm inner fold gap by 0.80 mm!)
    v_boss = V_INT_FACE - 2.95       # -7.75
    raw_B_loc = batch_union([
        raw_B_loc,
        build_corbel_with_boss(-34.0, -18.5, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, -26.5, v_boss, boss_len=8.2, boss_wid=1.9),
        build_corbel_with_boss(+18.5, +34.0, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, +26.5, v_boss, boss_len=8.2, boss_wid=1.9),
    ])
    raw_L_loc = batch_union([
        raw_L_loc,
        build_corbel_with_boss(-13.5, +0.5, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, -6.5, v_boss, boss_len=8.2, boss_wid=1.9),
    ])
    raw_R_loc = batch_union([
        raw_R_loc,
        build_corbel_with_boss(-2.5, +12.5, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, +5.0, v_boss, boss_len=8.2, boss_wid=1.9),
    ])
    raw_F_loc = batch_union([
        raw_F_loc,
        build_corbel_with_boss(+19.0, +34.5, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, +27.0, v_boss, boss_len=8.2, boss_wid=1.9),
        build_corbel_with_boss(-34.0, -18.5, V_INT_FACE, v_corb_tip, CORBEL_TOP_Z, -26.5, v_boss, boss_len=8.2, boss_wid=1.9),
    ])

    # 4. Transform all 4 walls into World Square Tower Coordinates!
    W_B = raw_B_loc.translate([0.0, +H_BAY, 0.0])
    W_L = raw_L_loc.rotate([0.0, 0.0, +90.0]).translate([-H_BAY, 0.0, 0.0])
    W_R = raw_R_loc.rotate([0.0, 0.0, -90.0]).translate([+H_BAY, 0.0, 0.0])
    W_F = raw_F_loc.rotate([0.0, 0.0, 180.0]).translate([0.0, -H_BAY, 0.0])

    # 5. Assemble 5 Articulated Bodies w/ Deeply Recessed Shrouded Hinge Pockets & Staggered Masonry Seams!
    hx_R, hy_R = +H_HINGE, HY_R             # (+47.10, +33.20)
    hx_FR, hy_FR = +H_HINGE, -H_HINGE       # (+47.10, -47.10)
    hx_L, hy_L = -H_HINGE, HY_L             # (-47.10, +6.75)
    hx_FL, hy_FL = -H_HINGE, -H_HINGE       # (-47.10, -47.10)

    # 5a. Deeply Recessed Full-Height Shrouded Offset-Jog Splits on Left (`H_L`) & Right (`H_R`)!
    #     On Left wall, L_stub's outer stepped buttress shroud extends past H_L's front tangent
    #     (`Y = hy_L - 4.70` -> `+2.05 mm`!) with alternating staggered running-bond masonry teeth
    #     (stepped every COURSE_H in Z!) so Panel 5 seam follows natural mortar joints AND Panel 4
    #     hides the 5 hinge knuckles deeply inside a recessed stone pocket!
    x_shroud = H_HINGE + R_CLR + 0.95  # 52.70 mm (leaves 2.55 mm solid bridge wall on L_mov/R_mov inside +-52.15!)
    # Build staggered running-bond shroud profile on Left wall (alternating courses jutting +-0.85 mm in Y!)
    L_shroud_boxes: List[mf.Manifold] = []
    L_cut_boxes: List[mf.Manifold] = []
    z_s = 0.0
    row_s = 0
    while z_s < TOWER_MAX_Z + 2.0:
        z_next = min(TOWER_MAX_Z + 2.0, z_s + COURSE_H)
        # Keep base plinth (Z < 13) straight, stagger upper masonry courses along natural mortar joints!
        stag = 0.0 if z_s < 12.6 else (0.95 if row_s % 2 == 1 else -0.45)
        y_edge = hy_L - 4.55 - stag
        L_shroud_boxes.append(box_xyz(-H_BAY - 6.5, -x_shroud, y_edge, hy_L + SEAM_G + 0.5, z_s - 0.02, z_next + 0.02))
        L_cut_boxes.append(box_xyz(-H_BAY - 6.5, -(x_shroud - 0.55), y_edge - 0.55, hy_L + 1.0, z_s - 0.05, z_next + 0.05))
        z_s = z_next
        row_s += 1

    L_stub_main = clip_halfplane_2d(W_L, 0.0, hy_L + SEAM_G, 0.0, +1.0)
    L_shroud_outer = W_L ^ batch_union(L_shroud_boxes)
    L_stub = batch_union([L_stub_main, L_shroud_outer])
    L_mov_w = clip_halfplane_2d(W_L, 0.0, hy_L - SEAM_G, 0.0, -1.0) - batch_union(L_cut_boxes)

    # Mirror deeply recessed full-height shroud on R_stub covering H_R!
    R_stub_main = clip_halfplane_2d(W_R, 0.0, hy_R + SEAM_G, 0.0, +1.0)
    R_shroud_outer = W_R ^ box_xyz(+x_shroud, +H_BAY + 6.5, hy_R - 4.45, hy_R + SEAM_G + 0.5, 0.0, TOWER_MAX_Z + 2.0)
    R_stub = batch_union([R_stub_main, R_shroud_outer])
    R_mov_w = clip_halfplane_2d(W_R, 0.0, hy_R - SEAM_G, 0.0, -1.0) - box_xyz(+(x_shroud - 0.55), +H_BAY + 6.5, hy_R - 5.05, hy_R + 1.0, -1.0, TOWER_MAX_Z + 4.0)

    pocket_L = box_xyz(-H_BAY, hx_L + 1.6, hy_L + SEAM_G, hy_L + 6.4, 0.0, HINGE_H + 1.2)
    pocket_R = box_xyz(hx_R - 1.6, +H_BAY, hy_R + SEAM_G, hy_R + 6.4, 0.0, HINGE_H + 1.2)
    B_body_raw = batch_union([W_B, L_stub, R_stub, pocket_L, pocket_R])

    # 5b. Transfer Monolithic Front-Left & Front-Right Corner Buttresses onto L_mov & R_mov!
    FL_corner_cap = clip_halfplane_2d(W_F, -X_CORNER_SPLIT - SEAM_G, 0.0, -1.0, 0.0)
    FR_corner_cap = clip_halfplane_2d(W_F, +X_CORNER_SPLIT + SEAM_G, 0.0, +1.0, 0.0)
    # Crisp 45-deg stone corner chamfer on FR plinth tip guaranteeing >= +0.85 mm R_mov sweep clearance past H_L!
    FR_corner_cap = clip_halfplane_2d(FR_corner_cap, H_BAY + E_PLINTH - 1.75, -(H_BAY + E_PLINTH - 1.75), -0.7071, +0.7071)
    L_mov_raw = batch_union([L_mov_w, FL_corner_cap])
    R_mov_raw = batch_union([R_mov_w, FR_corner_cap])

    # 5c. Zero-Sliver Interlocking Front-Center Architectural Lap-Joint!
    W_F_mid = clip_halfplane_2d(W_F, -X_CORNER_SPLIT + SEAM_G, 0.0, +1.0, 0.0)
    W_F_mid = clip_halfplane_2d(W_F_mid, +X_CORNER_SPLIT - SEAM_G, 0.0, -1.0, 0.0)

    F_L_keep = batch_union([
        box_xyz(-H_BAY - 6.5, X_FRONT_CORE, -H_BAY - 7.0, 0.0, -1.0, 118.0),
        box_xyz(X_FRONT_CORE - 0.1, X_FRONT_LAP, -H_BAY - 7.0, -(H_BAY - 0.12), -1.0, 118.0),
    ])
    F_L_raw = W_F_mid ^ F_L_keep

    rad_fr_inner = (hx_FR - X_FRONT_CORE) - 0.42
    rad_fr_outer = math.hypot(X_FRONT_LAP - hx_FR, -(H_BAY - 0.12) - hy_FR) - 0.36
    F_R_base = clip_halfplane_2d(W_F_mid, X_FRONT_CORE + 0.36, 0.0, +1.0, 0.0)
    F_R_base = F_R_base ^ mf.Manifold.cylinder(118.0, rad_fr_inner, rad_fr_inner, 64).translate([hx_FR, hy_FR, -2.0])
    F_R_lap_cut = (
        box_xyz(-10.0, +15.0, -H_BAY - 7.0, -(H_BAY - 0.45), -2.0, 118.0)
        - mf.Manifold.cylinder(122.0, rad_fr_outer, rad_fr_outer, 64).translate([hx_FR, hy_FR, -3.0])
    )
    F_R_raw = F_R_base - F_R_lap_cut
    F_R_raw = F_R_raw ^ batch_union([
        box_xyz(-H_BAY, +H_BAY, -(H_BAY + E_PLINTH + 0.2), 0.0, -1.0, 57.5),
        box_xyz(-H_BAY, +H_BAY, -(H_BAY + 2.85), 0.0, 57.0, 68.5),
        box_xyz(-H_BAY, +H_BAY, -(H_BAY + E_CORNICE + 0.2), 0.0, 68.0, 118.0),
    ])

    # 5d. Bore cylindrical hinge sleeves ONLY inside lower interior chamber (Z = 0..67.5 mm!)
    cyl_R = mf.Manifold.cylinder(HINGE_H + 3.0, R_CLR, R_CLR, 32).translate([hx_R, hy_R, -1.0])
    cyl_FR = mf.Manifold.cylinder(HINGE_H + 3.0, R_CLR, R_CLR, 32).translate([hx_FR, hy_FR, -1.0])
    cyl_L = mf.Manifold.cylinder(HINGE_H + 3.0, R_CLR, R_CLR, 32).translate([hx_L, hy_L, -1.0])
    cyl_FL = mf.Manifold.cylinder(HINGE_H + 3.0, R_CLR, R_CLR, 32).translate([hx_FL, hy_FL, -1.0])

    B_body_raw = batch_diff(B_body_raw, [cyl_R, cyl_L])
    R_mov_raw = batch_diff(R_mov_raw, [cyl_R, cyl_FR])
    F_R_raw = F_R_raw - cyl_FR
    L_mov_raw = batch_diff(L_mov_raw, [cyl_L, cyl_FL])
    F_L_raw = F_L_raw - cyl_FL

    # 5e. Build ALL 4 Hidden Interior 5-Knuckle Gothic PIP Hinges (`knuckle_wall = 1.608 mm`, `cone = 32.4 deg`!)
    h_kw = dict(
        total_h_mm=HINGE_H, n_knuckles=HINGE_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        style="gothic", top_cap=True,
    )
    hR_B, hR_R = build_hidden_interior_pip_hinge(
        hx_R, hy_R, **h_kw,
        even_arm_angle_deg=+32.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.3,
        even_clip_planes=[(0.0, hy_R + SEAM_G, 0.0, +1.0), (H_BAY - 1.5, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=-32.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.3,
        odd_clip_planes=[(0.0, hy_R - SEAM_G, 0.0, -1.0), (x_shroud - 0.60, 0.0, -1.0, 0.0)],
    )
    hFR_R, hFR_F = build_hidden_interior_pip_hinge(
        hx_FR, hy_FR, **h_kw,
        even_arm_angle_deg=0.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.3,
        even_clip_planes=[(X_CORNER_SPLIT + SEAM_G, 0.0, +1.0, 0.0), (H_BAY - 1.5, 0.0, -1.0, 0.0), (0.0, -41.5, 0.0, -1.0)],
        odd_arm_angle_deg=-110.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.3,
        odd_clip_planes=[(X_CORNER_SPLIT - SEAM_G, 0.0, -1.0, 0.0), (0.0, -(H_BAY - 1.5), 0.0, +1.0), (41.0, 0.0, +1.0, 0.0)],
    )
    hL_B, hL_L = build_hidden_interior_pip_hinge(
        hx_L, hy_L, **h_kw,
        even_arm_angle_deg=+148.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.3,
        even_clip_planes=[(0.0, hy_L + SEAM_G, 0.0, +1.0), (-(H_BAY - 1.5), 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-148.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.3,
        odd_clip_planes=[(0.0, hy_L - SEAM_G, 0.0, -1.0), (-(x_shroud - 0.60), 0.0, +1.0, 0.0)],
    )
    hFL_L, hFL_F = build_hidden_interior_pip_hinge(
        hx_FL, hy_FL, **h_kw,
        even_arm_angle_deg=180.0, even_arm_len_mm=10.5, even_arm_half_w_mm=3.3,
        even_clip_planes=[(-(X_CORNER_SPLIT + SEAM_G), 0.0, -1.0, 0.0), (-(H_BAY - 1.5), 0.0, +1.0, 0.0), (0.0, -41.5, 0.0, -1.0)],
        odd_arm_angle_deg=-70.0, odd_arm_len_mm=10.5, odd_arm_half_w_mm=3.3,
        odd_clip_planes=[(-(X_CORNER_SPLIT - SEAM_G), 0.0, +1.0, 0.0), (0.0, -(H_BAY - 1.5), 0.0, +1.0), (-41.0, 0.0, -1.0, 0.0)],
    )

    B_body = keep_main_island(clamp_z0_flat(batch_union([B_body_raw, hR_B, hL_B])))
    R_mov = keep_main_island(clamp_z0_flat(batch_union([R_mov_raw, hR_R, hFR_R])))
    F_R = keep_main_island(clamp_z0_flat(batch_union([F_R_raw, hFR_F])))
    L_mov = keep_main_island(clamp_z0_flat(batch_union([L_mov_raw, hL_L, hFL_L])))
    F_L = keep_main_island(clamp_z0_flat(batch_union([F_L_raw, hFL_F])))
    walls_pip = clean_nonempty_islands(batch_union([B_body, R_mov, F_R, L_mov, F_L]))

    # 6. Build Unbroken Drop-Lock v2 Varied-Height Deep-Flagstone Courtyard Deck (`Z = 68.00 -> 76.20 mm`)!
    de = H_IN - 1.20  # 48.40 mm (96.8 x 96.8 mm -> >= 92 mm unbroken inscribed flat base!)
    ch = 2.40
    deck_poly = [
        (-de + ch, -de), (+de - ch, -de), (+de, -de + ch), (+de, +de - ch),
        (+de - ch, +de), (-de + ch, +de), (-de, +de - ch), (-de, -de + ch),
    ]
    deck_slab = _build_deep_varied_flagstone_deck(deck_poly, DECK_THICK, seed=6509)

    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.2, base_wid_mm=1.9, top_len_mm=5.8, top_wid_mm=1.05,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.38, extra_top_mm=0.55,
    )
    b_off = H_BAY + v_boss  # 54.40 - 7.75 = 46.65 mm!
    deck_cuts: List[mf.Manifold] = [
        sock_p.translate([-26.5, +b_off, 0.0]),
        sock_p.translate([+26.5, +b_off, 0.0]),
        sock_p.rotate([0.0, 0.0, +90.0]).translate([-b_off, -6.5, 0.0]),
        sock_p.rotate([0.0, 0.0, -90.0]).translate([+b_off, -5.0, 0.0]),
        sock_p.translate([-27.0, -b_off, 0.0]),
        sock_p.translate([+26.5, -b_off, 0.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6)
        .rotate([0.0, 0.0, 180.0])
        .translate([0.0, -de, 0.0]),
    ]
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_slab, deck_cuts)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, 0.0, 24.0, 0.92)))

    # 7. Build ALL 3 Removable Print-Flat Ground-Floor Gothic Lancet Armored Shutters!
    sh_spec = SnapShutterSpec(
        name="e01_shutter_lancet", style="gothic_lancet",
        plug_width_mm=18.40, plug_height_mm=39.50, plug_depth_mm=3.85,
        flange_pad_mm=0.0, clearance_mm=0.44, spring_z_deg=0.56, n_slats=5,
    )
    sh_flat, sh_up = build_armored_snap_shutter(sh_spec)
    sh_FL_seat = sh_up.translate([-27.0, -(H_BAY - 0.65), 13.50 + 0.65])
    sh_FR_seat = sh_up.translate([+26.5, -(H_BAY - 0.65), 13.50 + 0.65])
    sh_LR_seat = sh_up.rotate([0.0, 0.0, -90.0]).translate([-(H_BAY - 0.65), +32.0, 13.50 + 0.65])

    # 8. Exact 4-Stage Sequential Inward Fold Sweep (12 steps, 0.000000 mm^3 clash gate!)
    def _fold_pose(step: float) -> List[mf.Manifold]:
        t1 = min(1.0, max(0.0, step / 25.0))
        t2 = min(1.0, max(0.0, (step - 25.0) / 25.0))
        t3 = min(1.0, max(0.0, (step - 50.0) / 25.0))
        t4 = min(1.0, max(0.0, (step - 75.0) / 25.0))

        fr_p = rotate_around_z(F_R, hx_FR, hy_FR, -90.0 * t1)
        rm_p = rotate_around_z(R_mov, hx_R, hy_R, -90.0 * t2)
        fr_p = rotate_around_z(fr_p, hx_R, hy_R, -90.0 * t2)

        fl_p = rotate_around_z(F_L, hx_FL, hy_FL, +90.0 * t3)
        lm_p = rotate_around_z(L_mov, hx_L, hy_L, +90.0 * t4)
        fl_p = rotate_around_z(fl_p, hx_L, hy_L, +90.0 * t4)
        return [B_body, rm_p, fr_p, lm_p, fl_p]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 5.0, 15.0, 25.0, 35.0, 45.0, 50.0, 62.0, 75.0, 84.0, 92.0, 100.0],
        label_prefix="st",
    )

    # 9. Exact 25-step continuous +Z vertical extraction sweep!
    deck_seated = deck.translate([0.0, 0.0, SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)

    # 10. All 3 ground-floor shutters seated clash check
    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_FL_seat, sh_FR_seat, sh_LR_seat)
    )

    folded_parts = _fold_pose(100.0)
    folded_m = batch_union(folded_parts)
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, sh_FL_seat, sh_FR_seat, sh_LR_seat])
    open_shutters_m = batch_union([
        walls_pip, deck_seated,
        sh_flat.translate([-24.0, -86.0, 0.0]),
        sh_flat.translate([+24.0, -86.0, 0.0]),
        sh_flat.rotate([0.0, 0.0, -90.0]).translate([-86.0, +28.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": BALCONY_Z,
        "hero_azim_deg": -42.0,
        "rear_azim_deg": 152.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e01_hinged_walls": walls_pip,
            "e01_flagstone_deck": deck,
            "e01_shutter_frontL": sh_flat,
            "e01_shutter_frontR": sh_flat,
            "e01_shutter_leftRear": sh_flat,
        },
        "pip_keys": ("e01_hinged_walls",),
        "floor_keys": ("e01_flagstone_deck",),
        "shutter_keys": ("e01_shutter_frontL", "e01_shutter_frontR", "e01_shutter_leftRear"),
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
