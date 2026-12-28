#!/usr/bin/env python3
"""
Expo FoldForge Kit `E02` — Foldable Abbey Cloister Walk (Cycle 5: Open U-Courtyard Cloister Polish & Final Pre-Ship Refinement)
===============================================================================================================================
100% original, IP-safe, MakerWorld-Exclusive-ready Print-In-Place (PIP) 3-Panel 90-deg
U-Shaped Monastic Abbey Cloister Walk (~150 x 108 x 121 mm) with:
  1. TRUE OPEN-COURTYARD U-SHAPED MONASTIC CLOISTER WALKWAY (matching Concept Art!):
       - Central roof span carved boldly open (`64 mm` wide x `36 mm` deep open sky-lit U-courtyard!),
         leaving true perimeter cloister walkways (`56.6 mm` rear terrace -> `>= 54.0 mm` hard base gate
         for 50 mm bases + twin `30.6 mm`-wide forward-projecting flanking cloister walks!) framed by
         discrete beveled stone courtyard parapet coping blocks, deep molded 3-course Gothic architrave
         entablature, carved stone dentil corbel frieze, and vaulted corner spandrel haunches!
       - Extended grounded L-shaped Front Cloister Gallery Return Ends (`e02_front_return_left/right`)
         carry **twin open pointed Gothic inner-courtyard cloister arcades** along `x = ±32.0` (`y = -92..-64.4`,
         `Z = 0..64.9 mm`), visibly opening the shaded abbey cloister gallery into the courtyard!
       - Tightened `0.16 mm` hairline vertical mating seam between Front Returns and Side Wings with
         flush-matched exterior stepped buttresses (eliminating the Panel 1 front-right seam gap!).
  2. 100% CONCEALED HIDDEN INTERIOR HINGES + ASHLAR-COURSED GOTHIC COLONNETTE SHROUDING:
       - Offset-Jog Hidden Interior `H_L` uses `+44 deg` backward-outward scarf miter (`phi_0 = 136 deg`)
         so folded Left Wing seals dead-flush to `x' = -71.6 mm` (ZERO hinge visible in Panel 4 or Panel 5!).
       - Interior Corner `H_R` (`+59.80, -8.00`) is tucked behind twin tight-wrapped full-height Gothic
         corner piers (`u = 15.0..20.5` & `x = +45.5..+50.5`) AND styled as a smooth ashlar-coursed
         octagonal Gothic stone corner colonnette (eliminating dark pipe grooves; `1.546 mm` knuckle wall,
         `32.7 deg` cones, `0.000000 mm^3` clash across 10 fold steps & 25 vertical deck lift steps!).
  3. CHUNKY 4-TIER STEPPED GOTHIC BUTTRESSES (`+3.15 mm` proud!) & CRISP STEPPED-STONE RUINED GABLES:
       - Deepened all bay and corner buttresses to chunky 4-tier stepped Gothic masonry with sloped
         `39 deg` drip-weatherings & bold corner quoins matching the concept silhouette.
       - Protected ruined clerestory arch rings & front-right arch jambs from jagged BattleForge slivers,
         carving crisp stepped-stone fractures & deeper weathered flagstone bevels (`0.82 mm`) on the deck!
  4. 5x MATCHED REMOVABLE PRINT-FLAT ANGLED-LOUVER GOTHIC SHUTTERS WITH TREFOIL HEADERS (`0.0%` ov52!).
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
    MissingStoneSpec,
    ShellCraterSpec,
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
from cosplaydad.cad.parts.terrain_primitives import beveled_x_plate, beveled_y_plate

from expo_12_common import (
    SnapShutterSpec,
    build_corbel_with_boss,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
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

KIT_ID = "E02"
SLUG = "e02_abbey_cloister_walk"
TITLE = "Foldable Abbey Cloister Walk"
GENRE = "Gothic"
COLOR_HEX = "#7D8085"
EXPECTED_BALCONY_Z_MM = 76.2

# ==============================================================================
# 1. Master Dimensions & Hidden-Hinge Kinematic Envelope
# ==============================================================================
HW_CENTER = 72.0         # Center wall core X in [-72, +72] (+3.15 chunky buttress -> ~150.3 mm!)
WING_LEN = 96.0          # Side wings run u in [0, 96] (world Y in [-91.80, +4.20])!
V_EXT_CORE = +4.20       # Local +Y exterior wall masonry plane
V_EXT_MAX = +7.45        # Local +Y max exterior relief (+3.25 mm chunky 4-tier stepped Gothic buttresses!)
V_INT_CORE = -4.20       # Local -Y interior wall masonry plane (8.40 mm solid stone core!)
V_INT_FLAT = -5.05       # Local -Y max interior relief (-0.85 mm engaged interior pilasters & archivolts!)

FRONT_RET_Y_IN = -91.96  # Ultra-tight 0.16 mm hairline stone joint against wing front ends (-91.80)!
FRONT_RET_Y_OUT = -100.36  # 8.40 mm matching wall thickness for Front Cloister Gallery Return Ends!
FRONT_RET_X_IN = 32.00   # Open U-courtyard entrance spans X in [-32.0, +32.0] (64 mm wide!)
FRONT_COURTYARD_Y = -64.40  # Deep 36.0 mm open sky-lit U-courtyard cutout revealing twin inner arcades!

DECK_TOP_Z = 76.20       # Exact 3.00-inch vantage roof-walk deck!
DECK_THICK = 11.20       # Heavy vaulted medieval stone deck slab + 3-course molded Gothic entablature!
DECK_SEAT_Z = DECK_TOP_Z - DECK_THICK   # 65.00 mm
CORBEL_TOP_Z = 64.90     # 0.10 mm non-coplanar showcase seat gap
DECK_EDGE_V = -5.65      # +0.60 mm strictly clear inward of V_INT_FLAT (-5.05)!
CORBEL_TIP_V = -10.20    # Sculpted Drop-Lock v2 Gothic corbel shelf & interior vault pier depth
BOSS_V = -9.00           # 3.35 mm inward of deck edge -> 1.62 mm solid Z=0 mortise rim!

# PLA Tough+ Smooth Ashlar-Coursed Engaged Gothic Colonnette PIP Hinges (`Z = 0..63.0 mm`, BELOW deck!)
HINGE_H = 63.0           # Terminates 2.00 mm BELOW deck seat -> zero corner notches in deck!
HINGE_N_KNUCKLES = 5     # 3 even (Center+Stub) + 2 odd (Moving Wing), kh = 12.60 mm (2x ashlar course!)
R_SHAFT = 4.52
R_BAND = 4.68
R_PIN_BASE = 2.38
R_PIN_TIP = 0.55
CONE_H = 2.85
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_BORE = R_BAND + RADIAL_CLR + 0.05  # 5.23 mm

# Hidden Interior Hinge World Axes:
HX_R, HY_R = +59.80, -8.00    # Exact 45-deg miter to rear-right corner (+72.0, +4.20)!
HX_L, HY_L = -59.80, -26.35   # Offset-jog 30.55 mm down Left Wing w/ +44 deg box-sealing scarf miter!
SCARF_NORTH_DEG_L = 44.0      # Folded Left Wing exterior wraps dead-flush to x' = -71.6 mm in Panel 4!
SCARF_G = 0.19
MITER_G = 0.22


# ==============================================================================
# 2. Smooth Ashlar-Coursed Engaged Gothic Colonnette PIP Hinge (ZERO dark pipe bands!)
# ==============================================================================
def _build_gothic_colonnette_pip_hinge(
    hx: float,
    hy: float,
    *,
    even_arm_angle_deg: float,
    even_arm_len_mm: float,
    even_clip_planes: Sequence[Tuple[float, float, float, float]],
    odd_arm_angle_deg: float,
    odd_arm_len_mm: float,
    odd_clip_planes: Sequence[Tuple[float, float, float, float]],
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Cycle 5 Sleek Ashlar-Coursed Octagonal Gothic Corner Colonnette PIP Hinge (`1.546 mm` wall):
      - Clean uninterrupted 8-sided chamfered stone shaft (eliminates chunky dark ribbed-pipe bands!)
        so the `0.48 mm` horizontal knuckle gaps read cleanly as standard ashlar masonry block joints!
      - Molded 3-tier octagonal Gothic plinth base on `k = 0` & flared `<= 39 deg` Gothic bell capital on `k = 4`.
    """
    kh = HINGE_H / float(HINGE_N_KNUCKLES)
    slope_k = (R_PIN_BASE - R_PIN_TIP) / CONE_H
    dr_sock = RADIAL_CLR * math.sqrt(1.0 + slope_k * slope_k)
    r_sb = R_PIN_BASE + dr_sock
    h_sock_apex = r_sb / slope_k

    even_parts: List[mf.Manifold] = []
    odd_parts: List[mf.Manifold] = []

    def _oct(h: float, r0: float, r1: float, z0: float) -> mf.Manifold:
        return mf.Manifold.cylinder(h, r0, r1, 8).rotate([0.0, 0.0, 22.5]).translate([0.0, 0.0, z0])

    def _make_barrel(k: int, zb: float, zt: float) -> mf.Manifold:
        h = zt - zb
        r_oct = R_SHAFT / math.cos(math.pi / 8.0)
        shaft = _oct(h, r_oct, r_oct, zb) ^ mf.Manifold.cylinder(h + 0.4, R_BAND, R_BAND, 24).translate([0.0, 0.0, zb - 0.2])
        parts: List[mf.Manifold] = [shaft]

        if k == 0:
            # Grounded 3-tier octagonal Gothic column plinth base (strictly < R_BORE!)
            parts.append(_oct(4.6, 5.08, 5.08, 0.0))
            parts.append(_oct(1.2, 5.08, 4.86, 4.55))
            parts.append(_oct(3.2, 4.86, 4.86, 5.70))
            parts.append(_oct(1.1, 4.86, R_SHAFT, 8.85))

        if k == HINGE_N_KNUCKLES - 1:
            # Flared <= 39 deg Gothic bell capital + octagonal abacus carrying roof vault!
            z_cap0 = zt - 7.8
            parts.append(_oct(0.75, R_SHAFT, R_BAND + 0.08, z_cap0))
            parts.append(_oct(0.70, R_BAND + 0.08, R_BAND + 0.08, z_cap0 + 0.72))
            parts.append(_oct(2.90, R_SHAFT + 0.06, 5.10, z_cap0 + 1.40))
            parts.append(_oct(2.40, 5.10, 5.10, z_cap0 + 4.25))
            parts.append(_oct(1.15, 5.10, 4.35, z_cap0 + 6.60))

        res = batch_union(parts)
        if k > 0:
            # Subtle hairline 0.45 mm bottom chamfer (eliminates heavy dark segmented shadow grooves!)
            bv = 0.45
            clip = batch_union([
                mf.Manifold.cylinder(bv + 0.04, R_SHAFT - 0.38, R_BAND + 0.20, 28).translate([0.0, 0.0, zb]),
                mf.Manifold.cylinder(h - bv + 0.6, R_BORE - 0.06, R_BORE - 0.06, 28).translate([0.0, 0.0, zb + bv]),
            ])
            res = res ^ clip
        else:
            ef = 0.45
            clip = batch_union([
                mf.Manifold.cylinder(ef + 0.04, 5.08 - 0.40, 5.16, 28).translate([0.0, 0.0, zb]),
                mf.Manifold.cylinder(h - ef + 0.6, R_BORE - 0.06, R_BORE - 0.06, 28).translate([0.0, 0.0, zb + ef]),
            ])
            res = res ^ clip
        return res.translate([hx, hy, 0.0])

    def _make_arm(ang_deg: float, arm_len: float, hw: float, planes: Sequence[Tuple[float, float, float, float]], zb: float, zt: float, is_upper: bool) -> mf.Manifold:
        arm_z0 = zb + (0.72 if is_upper else 0.0)
        arm_z1 = zt - (0.18 if zt < HINGE_H - 0.1 else 0.0)
        raw = box_xyz(0.0, arm_len, -hw, hw, arm_z0, arm_z1)
        if is_upper:
            xz_bv = [(R_SHAFT * 0.55, arm_z0), (arm_len, zb), (arm_len, arm_z0 + 0.5), (R_SHAFT * 0.55, arm_z0 + 0.5)]
            raw = batch_union([raw, extrude_xz_profile(xz_bv, -hw, hw)])
        arm_w = raw.rotate([0.0, 0.0, ang_deg]).translate([hx, hy, 0.0])
        arm_outer = arm_w - mf.Manifold.cylinder(zt - zb + 4.0, R_SHAFT - 0.45, R_SHAFT - 0.45, 28).translate([hx, hy, zb - 2.0])
        for px, py, nx, ny in planes:
            arm_outer = clip_halfplane_2d(arm_outer, px, py, nx, ny, z_lo=zb - 2.0, z_hi=zt + 2.0)
        return arm_outer

    for k in range(HINGE_N_KNUCKLES):
        zb = 0.0 if k == 0 else k * kh
        zt = (k + 1) * kh - (AXIAL_CLR if k < HINGE_N_KNUCKLES - 1 else 0.0)
        barrel = _make_barrel(k, zb, zt)
        if k < HINGE_N_KNUCKLES - 1:
            pin_base = mf.Manifold.cylinder(0.85, R_PIN_BASE, R_PIN_BASE, 28).translate([hx, hy, zt - 0.85])
            pin_cone = mf.Manifold.cylinder(CONE_H, R_PIN_BASE, R_PIN_TIP, 28).translate([hx, hy, zt - 0.05])
            barrel = batch_union([barrel, pin_base, pin_cone])

        if k % 2 == 0:
            arm = _make_arm(even_arm_angle_deg, even_arm_len_mm, 3.5, even_clip_planes, zb, zt, is_upper=(k > 0))
            kn = batch_union([barrel, arm])
        else:
            arm = _make_arm(odd_arm_angle_deg, odd_arm_len_mm, 3.5, odd_clip_planes, zb, zt, is_upper=(k > 0))
            kn = batch_union([barrel, arm])

        if k > 0:
            sock = mf.Manifold.cylinder(h_sock_apex + 0.35, r_sb + 0.25 * slope_k, 0.02, 28).translate([hx, hy, zb - 0.25])
            kn = kn - sock

        if k % 2 == 0:
            even_parts.append(kn)
        else:
            odd_parts.append(kn)

    return batch_union(even_parts), batch_union(odd_parts)


# ==============================================================================
# 3. Print-Flat Overlapping Angled-Louver Gothic Cloister Shutters (`0.0%` ov52!)
# ==============================================================================
def _build_gothic_louver_shutter(spec: SnapShutterSpec) -> Tuple[mf.Manifold, mf.Manifold]:
    """Overlapping angled-louver Gothic abbey shutter with trefoil tympanum & double-sided grooves."""
    clr = float(spec.clearance_mm)
    pw = max(8.0, float(spec.plug_width_mm) - 2.0 * clr)
    ph = max(14.0, float(spec.plug_height_mm) - 2.0 * clr)
    pd = max(3.6, float(spec.plug_depth_mm))
    spr_h = ph * float(spec.spring_z_deg if spec.spring_z_deg > 0.1 else 0.56)

    plug_poly = pointed_arch_2d(pw * 0.5, spr_h, ph, n_arc=12)
    inner_poly = pointed_arch_2d(max(2.0, pw * 0.5 - 1.95), max(4.0, spr_h - 0.5), max(8.0, ph - 2.2), n_arc=12)

    frame_outer = mf.Manifold.extrude(mf.CrossSection([plug_poly]), pd)
    frame_bevel_lip = mf.Manifold.extrude(mf.CrossSection([plug_poly]).offset(-0.45), 1.15).translate([0.0, 0.0, pd - 0.15])
    inner_recess_cut = mf.Manifold.extrude(mf.CrossSection([inner_poly]), 2.6).translate([0.0, 0.0, pd - 0.55])
    inner_recess_cut = inner_recess_cut ^ box_xyz(-pw, pw, 2.2, ph, pd - 1.0, pd + 3.0)
    base_body = batch_union([frame_outer, frame_bevel_lip]) - inner_recess_cut

    louv_y0 = 2.8
    louv_y1 = spr_h + (ph - spr_h) * 0.36
    n_louv = max(9, int(spec.n_slats))
    pitch = (louv_y1 - louv_y0) / float(n_louv)
    adds: List[mf.Manifold] = []
    for i in range(n_louv):
        ya = louv_y0 + i * pitch
        yb = ya + pitch * 0.88
        l_yz = ensure_ccw([
            (ya, pd - 0.90),
            (yb, pd - 0.90),
            (yb, pd + 0.05),
            (ya + pitch * 0.20, pd + 1.08),
            (ya, pd + 0.72),
        ])
        adds.append(extrude_yz_profile(l_yz, -pw * 0.5, +pw * 0.5))

    adds.append(chamfered_z_prism(1.45, (louv_y1 - louv_y0) + 1.0, 1.65, ch_xy=0.25, ch_top=0.35).translate([0.0, 0.5 * (louv_y0 + louv_y1), pd - 0.85]))
    adds.append(chamfered_z_prism(pw * 0.86, 1.85, 1.85, ch_xy=0.30, ch_top=0.38).translate([0.0, louv_y1 + 0.5, pd - 0.85]))

    tymp_y = louv_y1 + (ph - 2.4 - louv_y1) * 0.46
    r_pet = min(2.3, (ph - 2.4 - louv_y1) * 0.24)
    if r_pet >= 1.1:
        for dx_p, dy_p in ((0.0, r_pet * 0.95), (-r_pet * 0.88, -r_pet * 0.45), (+r_pet * 0.88, -r_pet * 0.45)):
            ring_o = mf.Manifold.cylinder(1.70, r_pet * 0.95, r_pet * 0.72, 16).translate([dx_p, tymp_y + dy_p, pd - 0.85])
            ring_i = mf.Manifold.cylinder(2.0, r_pet * 0.46, r_pet * 0.46, 16).translate([dx_p, tymp_y + dy_p, pd - 0.45])
            adds.append(ring_o - ring_i)
        adds.append(mf.Manifold.cylinder(1.80, r_pet * 0.52, r_pet * 0.26, 8).translate([0.0, tymp_y, pd - 0.85]))

    clip_inner = mf.Manifold.extrude(mf.CrossSection([plug_poly]).offset(-0.25), pd + 3.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([base_body, batch_union(adds) ^ clip_inner])

    cuts: List[mf.Manifold] = []
    back_vp = ensure_ccw([(-0.42, -0.10), (0.42, -0.10), (0.0, +0.46)])
    for i in range(n_louv):
        yg = louv_y0 + (i + 0.5) * pitch
        cuts.append(extrude_yz_profile(back_vp, -pw * 0.36, +pw * 0.36).translate([0.0, yg, 0.0]))
    cuts.append(box_xyz(-2.8, +2.8, -0.5, 2.0, pd - 0.35, pd + 2.5))
    slot_h = min(13.5, ph * 0.36)
    for sx in (-1.0, +1.0):
        kx = sx * (pw * 0.5 - 1.35)
        cuts.append(box_xyz(kx - 0.42, kx + 0.42, 3.2, 3.2 + slot_h, -0.5, pd + 2.5))

    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, cuts)))
    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# 4. Support-Free <= 41 deg Gothic Cloister Architectural Primitives
# ==============================================================================
def _ornate_quatrefoil_xz(cx: float, cz: float, rx: float = 3.55, rz: float = 4.65) -> List[Tuple[float, float]]:
    """True `<= 40.5 deg` wide 4-lobe Gothic quatrefoil piercing polygon in XZ."""
    s_x = rx / 3.55
    s_z = rz / 4.85
    half_pts = [
        (0.00, -4.55),
        (2.05, -2.55),
        (1.48, -1.85),
        (3.55, -0.10),
        (1.48, +2.38),
        (1.96, +2.86),
        (0.00, +5.18),
    ]
    pts: List[Tuple[float, float]] = [(cx + x * s_x, cz + z * s_z) for x, z in half_pts]
    for x, z in reversed(half_pts[1:-1]):
        pts.append((cx - x * s_x, cz + z * s_z))
    return ensure_ccw(pts)


def _sculpted_quatrefoil_rosette_relief(
    fx: float,
    fz: float,
    y_panel_back: float,
    outward_sign: float,
    *,
    rx: float,
    rz: float,
    proud_mm: float = 1.05,
) -> mf.Manifold:
    """True 3D Sculpted 4-Petal Gothic Stone Quatrefoil Medallion Rosette (`<= 41 deg`, 0% ov!)."""
    s = float(outward_sign)
    parts: List[mf.Manifold] = []
    r_b = min(rx, rz) * 0.72
    r_t = max(0.70, r_b - proud_mm * 0.92)
    off_x = rx * 0.62
    off_z = rz * 0.60
    for dx_p, dz_p in ((0.0, +off_z), (0.0, -off_z), (-off_x, 0.0), (+off_x, 0.0)):
        r0 = mf.Manifold.cylinder(0.8, r_b, r_b, 12)
        r1 = mf.Manifold.cylinder(proud_mm, r_b, r_t, 12).translate([0.0, 0.0, 0.78])
        lobe = batch_union([r0, r1])
        if s > 0:
            lobe = lobe.rotate([-90.0, 0.0, 0.0]).translate([fx + dx_p, y_panel_back - 0.78, fz + dz_p])
        else:
            lobe = lobe.rotate([+90.0, 0.0, 0.0]).translate([fx + dx_p, y_panel_back + 0.78, fz + dz_p])
        parts.append(lobe)
    for sx in (-1.0, +1.0):
        for sz in (-1.0, +1.0):
            cx_c = fx + sx * (rx * 0.86)
            cz_c = fz + sz * (rz * 0.76)
            parts.append(
                beveled_y_plate(cx_c - 1.15, cx_c + 1.15, cz_c - 1.15, cz_c + 1.15, y_panel_back, proud_mm=proud_mm * 0.82, outward_sign=s, anchor_mm=0.9)
            )
    return batch_union(parts)


def _splayed_gothic_arch_cutter(
    cx: float,
    sill_z: float,
    half_w: float,
    spring_rel: float,
    apex_rel: float,
    *,
    splay1_ext: float = 1.65,
    splay2_ext: float = 3.25,
    splay1_int: float = 1.35,
    n_arc: int = 12,
) -> mf.Manifold:
    """Deep 2-tier stepped splayed Gothic pointed cloister arch cutout on exterior + splayed interior!"""
    p_in = pointed_arch_2d(half_w, spring_rel, apex_rel, n_arc=n_arc)
    p_e1 = pointed_arch_2d(half_w + splay1_ext, spring_rel, apex_rel + splay1_ext * 1.18, n_arc=n_arc)
    p_e2 = pointed_arch_2d(half_w + splay2_ext, spring_rel, apex_rel + splay2_ext * 1.18, n_arc=n_arc)
    p_i1 = pointed_arch_2d(half_w + splay1_int, spring_rel, apex_rel + splay1_int * 1.18, n_arc=n_arc)

    thru = extrude_xz_profile(p_in, V_INT_FLAT - 4.0, V_EXT_MAX + 4.0)
    rev_e1 = extrude_xz_profile(p_e1, V_EXT_CORE - 2.65, V_EXT_MAX + 4.0)
    rev_e2 = extrude_xz_profile(p_e2, V_EXT_CORE - 1.30, V_EXT_MAX + 4.0)
    rev_i1 = extrude_xz_profile(p_i1, V_INT_FLAT - 4.0, V_INT_CORE + 1.60)
    return batch_union([thru, rev_e1, rev_e2, rev_i1]).translate([cx, 0.0, sill_z])


def _gothic_arch_hood_molding(
    cx: float,
    sill_z: float,
    half_w: float,
    spring_rel: float,
    apex_rel: float,
    *,
    y_surf: float,
    outward_sign: float,
    proud_mm: float = 1.80,
    band_w: float = 2.35,
    splay_off: float = 3.20,
    with_keystone: bool = True,
) -> mf.Manifold:
    """Support-free (<= 40 deg!) stepped Gothic drip-hood archivolt + label stops + keystone!"""
    s = float(outward_sign)
    hw_i = half_w + splay_off
    ap_i = apex_rel + splay_off * 1.18
    hw_o = hw_i + band_w
    ap_o = ap_i + band_w * 1.20

    p_out_wall = pointed_arch_2d(hw_o, spring_rel, ap_o, n_arc=12)
    p_in_wall = pointed_arch_2d(hw_i - 0.10, spring_rel, ap_i - 0.10, n_arc=12)
    p_out_face = pointed_arch_2d(hw_o - proud_mm * 0.42, spring_rel, ap_o - proud_mm * 0.50, n_arc=12)
    p_in_face = pointed_arch_2d(hw_i + proud_mm * 0.35, spring_rel, ap_i + proud_mm * 1.22, n_arc=12)

    y_emb = y_surf - s * 1.6
    y_out = y_surf + s * proud_mm

    def _loft_arch(p_b: List[Tuple[float, float]], p_t: List[Tuple[float, float]]) -> mf.Manifold:
        r0 = np.asarray([(x, y_emb, z) for x, z in p_b], dtype=np.float64)
        r1 = np.asarray([(x, y_surf, z) for x, z in p_b], dtype=np.float64)
        r2 = np.asarray([(x, y_out, z) for x, z in p_t], dtype=np.float64)
        return loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)

    outer_solid = _loft_arch(p_out_wall, p_out_face)
    inner_cut = _loft_arch(p_in_wall, p_in_face)
    r_in_tip = np.asarray([(x, y_out, z) for x, z in p_in_face], dtype=np.float64)
    r_in_ext = np.asarray([(x, y_out + s * 1.4, z) for x, z in p_in_face], dtype=np.float64)
    inner_cut = batch_union([inner_cut, loft_rings_manifold([r_in_tip, r_in_ext], cap_start=True, cap_end=True)])
    parts: List[mf.Manifold] = [outer_solid - inner_cut]

    parts.append(beveled_y_plate(-hw_o - 0.9, hw_o + 0.9, -3.2, 0.3, y_surf, proud_mm=proud_mm + 0.25, outward_sign=s, anchor_mm=1.8))
    for side in (-1.0, +1.0):
        lx = side * (hw_o - 0.3)
        parts.append(beveled_y_plate(lx - 1.5, lx + 1.5, spring_rel - 1.7, spring_rel + 1.7, y_surf, proud_mm=proud_mm + 0.28, outward_sign=s, anchor_mm=1.6))

    if with_keystone:
        parts.append(beveled_y_plate(-2.2, +2.2, ap_i - 0.5, ap_o + 2.4, y_surf, proud_mm=proud_mm + 0.45, outward_sign=s, anchor_mm=1.8))

    return batch_union(parts).translate([cx, 0.0, sill_z])


def _open_cloister_y_tracery(
    cx: float,
    sill_z: float,
    half_w: float,
    spring_rel: float,
    apex_rel: float,
    y_lo: float = -2.3,
    y_hi: float = +2.3,
) -> mf.Manifold:
    """Support-free (`<= 38 deg`) High-Gothic cloister double-lancet Y-tracery + pointed oculus."""
    parts: List[mf.Manifold] = []
    fork_z = spring_rel - 1.5
    parts.append(
        chamfered_z_prism(2.25, y_hi - y_lo, fork_z + 2.0, ch_xy=0.45)
        .translate([0.0, 0.5 * (y_lo + y_hi), -0.8])
    )
    for side in (-1.0, +1.0):
        reach_x = half_w * 0.96
        rise_z = reach_x * 1.32
        z_end = min(apex_rel + 1.5, fork_z + rise_z)
        arm_poly = ensure_ccw([
            (0.0, fork_z - 1.2),
            (side * 1.20, fork_z - 1.2),
            (side * (reach_x + 1.2), z_end - 0.4),
            (side * (reach_x + 1.2), z_end + 2.2),
            (0.0, fork_z + 1.9),
        ])
        parts.append(extrude_xz_profile(arm_poly, y_lo, y_hi))

    arm_h = apex_rel - fork_z
    oc_cz = fork_z + arm_h * 0.56
    oc_hw = max(2.6, half_w * 0.34)
    oc_hh = oc_hw * 1.35
    oc_out = ensure_ccw([(0.0, oc_cz - oc_hh), (oc_hw, oc_cz), (0.0, oc_cz + oc_hh), (-oc_hw, oc_cz)])
    oc_in = ensure_ccw([(0.0, oc_cz - oc_hh + 2.2), (max(0.8, oc_hw - 1.6), oc_cz), (0.0, oc_cz + oc_hh - 2.2), (-max(0.8, oc_hw - 1.6), oc_cz)])
    parts.append(extrude_xz_profile(oc_out, y_lo, y_hi) - extrude_xz_profile(oc_in, y_lo - 1.0, y_hi + 1.0))

    clip_arch = extrude_xz_profile(pointed_arch_2d(half_w + 1.2, spring_rel, apex_rel + 1.4, n_arc=12), y_lo - 0.2, y_hi + 0.2)
    return (batch_union(parts) ^ clip_arch).translate([cx, 0.0, sill_z])


def _build_gothic_buttress_pier(
    cx: float,
    height_z: float,
    *,
    width_w: float = 10.6,
    depth_ext: float = 3.15,
    with_interior_pilaster: bool = True,
    with_merlon_cap: bool = True,
    with_quoins: bool = True,
    broken_top: bool = False,
) -> mf.Manifold:
    """
    Cycle 5 Chunky 4-Tier Stepped Gothic Abbey Buttress Pier (`+3.15 mm` proud, matches concept art!):
      - Deep tiered buttress setbacks with crisp sloped 39-deg drip-weathering stone caps
      - Alternating beveled ashlar corner quoins + raised crenellated Gothic parapet pinnacle cap!
    """
    parts: List[mf.Manifold] = []
    roof_z = min(height_z, 75.8)

    tiers = [
        (0.0, min(14.5, roof_z), width_w + 2.0, depth_ext),
        (13.0, min(39.0, roof_z), width_w, depth_ext * 0.86),
        (37.6, min(61.0, roof_z), width_w * 0.88, depth_ext * 0.70),
        (59.6, roof_z, width_w * 0.80, depth_ext * 0.54),
    ]
    for z0, z1, w, d in tiers:
        if z1 > z0 + 1.0:
            parts.append(beveled_y_plate(cx - w * 0.5, cx + w * 0.5, z0, z1, V_EXT_CORE, proud_mm=d, outward_sign=+1.0, anchor_mm=2.2))

    # Crisp sloped drip-weathering stone ledges crowning every setback!
    for wz, ww, wd in (
        (14.2, width_w + 1.8, depth_ext),
        (38.6, width_w + 0.5, depth_ext * 0.88),
        (60.6, width_w * 0.92, depth_ext * 0.72),
    ):
        if roof_z > wz + 2.0:
            parts.append(
                beveled_y_plate(cx - ww * 0.5, cx + ww * 0.5, wz - 2.0, wz + 1.1, V_EXT_CORE, proud_mm=min(V_EXT_MAX - V_EXT_CORE, wd + 0.10), outward_sign=+1.0, anchor_mm=1.8)
            )

    if with_quoins and roof_z > 22.0:
        qz = 15.5
        row = 0
        while qz < min(58.0, roof_z - 5.0):
            qw = (width_w * 0.96) if (row % 2 == 0) else (width_w * 0.82)
            qd = depth_ext * (0.88 if qz < 37.5 else 0.71) + (0.24 if row % 2 == 0 else 0.0)
            parts.append(
                beveled_y_plate(cx - qw * 0.5, cx + qw * 0.5, qz, qz + 4.8, V_EXT_CORE, proud_mm=min(V_EXT_MAX - V_EXT_CORE, qd), outward_sign=+1.0, anchor_mm=1.8)
            )
            qz += 6.8
            row += 1

    if with_interior_pilaster:
        iw = width_w * 0.62
        parts.append(beveled_y_plate(cx - iw * 0.5 - 0.5, cx + iw * 0.5 + 0.5, 0.0, 11.0, V_INT_CORE, proud_mm=0.82, outward_sign=-1.0, anchor_mm=1.6))
        parts.append(beveled_y_plate(cx - iw * 0.5, cx + iw * 0.5, 10.2, min(height_z, 93.0), V_INT_CORE, proud_mm=0.72, outward_sign=-1.0, anchor_mm=1.6))

    if height_z > 76.5:
        pw = width_w * 0.84
        pier_top = box_xyz(cx - pw * 0.5, cx + pw * 0.5, V_INT_CORE, V_EXT_CORE + 1.25, 75.0, height_z)
        parts.append(pier_top)
        parts.append(beveled_y_plate(cx - pw * 0.44, cx + pw * 0.44, 76.2, height_z - 2.2, V_EXT_CORE + 1.25, proud_mm=0.90, outward_sign=+1.0, anchor_mm=1.6))
        if with_merlon_cap and not broken_top:
            cap_z0 = height_z - 2.8
            cap = chamfered_z_prism(pw + 1.8, (V_EXT_CORE + 2.2 - V_INT_CORE), 3.0, ch_xy=0.75, ch_bot=1.05, ch_top=0.85)
            cap_w = cap.translate([cx, 0.5 * (V_INT_CORE + V_EXT_CORE + 1.40), cap_z0])
            cap_w = cap_w ^ box_xyz(cx - pw - 1.5, cx + pw + 1.5, V_INT_FLAT + 0.08, V_EXT_MAX, cap_z0 - 1.0, height_z + 3.0)
            parts.append(cap_w)

    res = batch_union(parts)
    if broken_top and height_z > 78.0:
        step_cut = box_xyz(cx - width_w * 0.05, cx + width_w, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, height_z - 4.2, height_z + 8.0)
        res = res - step_cut
    return res


def _build_quatrefoil_parapet_span(
    x0: float,
    x1: float,
    *,
    z_base: float = 75.8,
    z_top: float = 92.6,
    n_foils: int = 2,
    dip_frac: float = 0.0,
) -> Tuple[mf.Manifold, List[mf.Manifold]]:
    """Ornate Pierced & 3D-Sculpted Quatrefoil Balustrade Parapet Span!"""
    span = x1 - x0
    if span < 9.0:
        return mf.Manifold(), []

    adds: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    par_wall = box_xyz(x0, x1, V_INT_CORE, V_EXT_CORE, z_base, z_top)
    adds.append(par_wall)

    adds.append(beveled_y_plate(x0 - 0.5, x1 + 0.5, z_top - 3.0, z_top + 0.5, V_EXT_CORE, proud_mm=1.55, outward_sign=+1.0, anchor_mm=2.0))
    adds.append(beveled_y_plate(x0 - 0.3, x1 + 0.3, z_top - 2.6, z_top + 0.3, V_INT_CORE, proud_mm=0.70, outward_sign=-1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(x0 - 0.3, x1 + 0.3, z_base, z_base + 2.4, V_EXT_CORE, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.8))

    rosette_adds: List[mf.Manifold] = []
    pierce_cuts: List[mf.Manifold] = []
    if n_foils > 0 and span >= 11.0:
        cell_w = span / float(n_foils)
        foil_cz = 0.5 * (z_base + 2.2 + z_top - 2.8)
        avail_h = (z_top - 2.8) - (z_base + 2.2)
        rx = min(3.75, (cell_w - 4.2) * 0.44)
        rz = min(4.65, avail_h * 0.43)
        if rx >= 2.1 and rz >= 2.8:
            for i in range(n_foils):
                fx = x0 + (i + 0.5) * cell_w
                if i > 0:
                    bx = x0 + i * cell_w
                    adds.append(beveled_y_plate(bx - 1.15, bx + 1.15, z_base + 1.8, z_top - 2.2, V_EXT_CORE, proud_mm=1.10, outward_sign=+1.0, anchor_mm=1.6))
                    adds.append(beveled_y_plate(bx - 0.90, bx + 0.90, z_base + 1.8, z_top - 2.2, V_INT_CORE, proud_mm=0.58, outward_sign=-1.0, anchor_mm=1.4))

                p_hw = min(cell_w * 0.41, rx + 2.05)
                p_hh = min(avail_h * 0.47, rz + 0.90)
                rec_d = 1.65
                y_out_rec = V_EXT_CORE + 0.55
                soff_e = (y_out_rec - (V_EXT_CORE - rec_d)) * 1.24
                r_in_e = np.asarray([
                    [fx - p_hw, V_EXT_CORE - rec_d, foil_cz - p_hh],
                    [fx + p_hw, V_EXT_CORE - rec_d, foil_cz - p_hh],
                    [fx + p_hw, V_EXT_CORE - rec_d, foil_cz + p_hh - soff_e],
                    [fx - p_hw, V_EXT_CORE - rec_d, foil_cz + p_hh - soff_e],
                ], dtype=np.float64)
                r_out_e = np.asarray([
                    [fx - p_hw - 0.3, y_out_rec, foil_cz - p_hh],
                    [fx + p_hw + 0.3, y_out_rec, foil_cz - p_hh],
                    [fx + p_hw + 0.3, y_out_rec, foil_cz + p_hh],
                    [fx - p_hw - 0.3, y_out_rec, foil_cz + p_hh],
                ], dtype=np.float64)
                cuts.append(loft_rings_manifold([r_in_e, r_out_e], cap_start=True, cap_end=True))

                rec_di = 1.25
                y_out_i = V_INT_CORE - 0.50
                soff_i = abs((V_INT_CORE + rec_di) - y_out_i) * 1.24
                r_in_i = np.asarray([
                    [fx - p_hw + 0.2, V_INT_CORE + rec_di, foil_cz - p_hh + 0.2],
                    [fx + p_hw - 0.2, V_INT_CORE + rec_di, foil_cz - p_hh + 0.2],
                    [fx + p_hw - 0.2, V_INT_CORE + rec_di, foil_cz + p_hh - 0.2 - soff_i],
                    [fx - p_hw + 0.2, V_INT_CORE + rec_di, foil_cz + p_hh - 0.2 - soff_i],
                ], dtype=np.float64)
                r_out_i = np.asarray([
                    [fx - p_hw - 0.2, y_out_i, foil_cz - p_hh + 0.2],
                    [fx + p_hw + 0.2, y_out_i, foil_cz - p_hh + 0.2],
                    [fx + p_hw + 0.2, y_out_i, foil_cz + p_hh - 0.2],
                    [fx - p_hw - 0.2, y_out_i, foil_cz + p_hh - 0.2],
                ], dtype=np.float64)
                cuts.append(loft_rings_manifold([r_out_i, r_in_i], cap_start=True, cap_end=True))

                rosette_adds.append(_sculpted_quatrefoil_rosette_relief(fx, foil_cz, V_EXT_CORE - rec_d, +1.0, rx=rx, rz=rz, proud_mm=1.15))
                rosette_adds.append(_sculpted_quatrefoil_rosette_relief(fx, foil_cz, V_INT_CORE + rec_di, -1.0, rx=rx * 0.92, rz=rz * 0.92, proud_mm=0.85))

                q_poly = _ornate_quatrefoil_xz(fx, foil_cz, rx=rx * 0.86, rz=rz * 0.86)
                pierce_cuts.append(extrude_xz_profile(q_poly, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0))

    if dip_frac > 0.05:
        mx = 0.5 * (x0 + x1)
        bw = span * 0.22
        bd = (z_top - z_base) * dip_frac
        pierce_cuts.append(box_xyz(mx - bw * 0.5, mx + bw * 0.5, V_INT_FLAT - 3.0, V_EXT_MAX + 3.0, z_top - bd, z_top + 4.0))

    par_carved = batch_diff(batch_union(adds), cuts)
    if rosette_adds:
        par_carved = batch_union([par_carved, *rosette_adds])
    return par_carved, pierce_cuts


def _carve_ashlar_courses(
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    *,
    course_h: float = 6.3,
    block_w: float = 14.5,
    seed: int = 101,
) -> List[mf.Manifold]:
    """Crisp `<= 38 deg` support-free running-bond ashlar mortar V-grooves aligned with 12.6 mm knuckle pitch!"""
    rng = np.random.default_rng(seed)
    cuts: List[mf.Manifold] = []
    v_ext = [(V_EXT_CORE + 0.28, -0.34), (V_EXT_CORE - 0.44, 0.0), (V_EXT_CORE + 0.28, +0.92)]
    v_int = [(V_INT_CORE - 0.28, -0.32), (V_INT_CORE + 0.42, 0.0), (V_INT_CORE - 0.28, +0.90)]
    z = z0 + course_h
    row = 0
    while z < z1 - 1.5:
        cuts.append(extrude_yz_profile(v_ext, x0, x1).translate([0.0, 0.0, z]))
        cuts.append(extrude_yz_profile(v_int, x0, x1).translate([0.0, 0.0, z]))
        zb = z - course_h
        vx = x0 + (block_w * 0.50 if row % 2 == 1 else 0.0) + float(rng.uniform(2.0, 5.0))
        while vx < x1 - 3.0:
            v_ve = [(vx - 0.40, V_EXT_CORE + 0.35), (vx, V_EXT_CORE - 0.55), (vx + 0.40, V_EXT_CORE + 0.35)]
            v_vi = [(vx - 0.38, V_INT_CORE - 0.35), (vx, V_INT_CORE + 0.50), (vx + 0.38, V_INT_CORE - 0.35)]
            cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_ve)]), course_h + 0.1).translate([0.0, 0.0, zb]))
            cuts.append(mf.Manifold.extrude(mf.CrossSection([ensure_ccw(v_vi)]), course_h + 0.1).translate([0.0, 0.0, zb]))
            vx += block_w * float(rng.uniform(0.84, 1.16))
        z += course_h
        row += 1
    return cuts


def _build_complete_ruined_clerestory_gable(
    x0: float,
    x1: float,
    *,
    peak_on_left: bool,
    z_base: float = 90.0,
    peak_z: float = 121.0,
    arch_cx: float,
    arch_half_w: float = 4.6,
    arch_sill_z: float = 91.5,
    arch_apex_z: float = 107.5,
    with_y_tracery_stub: bool = True,
) -> mf.Manifold:
    """
    Cycle 5 Crisp Stepped-Stone Ruined Gothic Clerestory Arch Gable (ZERO jagged BattleForge slivers!):
      - Protected from aggressive vertex noise while featuring deliberate, clean stepped-ashlar stone
        fracture ledges (`>= 4.8 mm` solid stone over the arch crown) & crisp beveled missing stone blocks!
    """
    crown_z = max(arch_apex_z + 5.2, peak_z - 5.4)
    arch_l = arch_cx - arch_half_w - 3.6
    arch_r = arch_cx + arch_half_w + 3.6

    if peak_on_left:
        sky_xz = ensure_ccw([
            (x0, z_base), (x1, z_base),
            (x1, z_base + 7.2),
            (min(x1 - 2.0, arch_r + 1.4), z_base + 7.2),
            (min(x1 - 2.0, arch_r + 1.4), crown_z),
            (x0 + 11.2, crown_z),
            (x0 + 11.2, peak_z - 3.2),
            (x0 + 7.2, peak_z - 3.2),
            (x0 + 7.2, peak_z),
            (x0, peak_z),
        ])
        pier_x0, pier_x1 = x0, x0 + 9.6
    else:
        sky_xz = ensure_ccw([
            (x0, z_base), (x1, z_base),
            (x1, peak_z),
            (x1 - 7.2, peak_z),
            (x1 - 7.2, peak_z - 3.2),
            (x1 - 11.2, peak_z - 3.2),
            (x1 - 11.2, crown_z),
            (max(x0 + 2.0, arch_l - 1.4), crown_z),
            (max(x0 + 2.0, arch_l - 1.4), z_base + 7.2),
            (x0, z_base + 7.2),
        ])
        pier_x0, pier_x1 = x1 - 9.6, x1

    slab = extrude_xz_profile(sky_xz, V_INT_CORE, V_EXT_CORE)
    ext_pier = beveled_y_plate(pier_x0, pier_x1, z_base, peak_z - 0.6, V_EXT_CORE, proud_mm=1.80, outward_sign=+1.0, anchor_mm=2.0)
    int_pier = beveled_y_plate(pier_x0 + 0.6, pier_x1 - 0.6, z_base, peak_z - 1.0, V_INT_CORE, proud_mm=0.68, outward_sign=-1.0, anchor_mm=1.6)
    cap_top = beveled_y_plate(pier_x0 - 0.3, pier_x1 - 1.5 if peak_on_left else pier_x1 + 0.3, peak_z - 2.4, peak_z + 0.4, V_EXT_CORE, proud_mm=1.95, outward_sign=+1.0, anchor_mm=2.0)

    ap_rel = arch_apex_z - arch_sill_z
    spr_rel = ap_rel * 0.54
    hood_e = _gothic_arch_hood_molding(
        arch_cx, arch_sill_z, arch_half_w, spr_rel, ap_rel,
        y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.40, band_w=2.2, splay_off=1.10, with_keystone=True,
    )
    hood_i = _gothic_arch_hood_molding(
        arch_cx, arch_sill_z, arch_half_w, spr_rel, ap_rel,
        y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.62, band_w=1.9, splay_off=0.90, with_keystone=False,
    )

    sky_env = extrude_xz_profile(sky_xz, V_INT_FLAT, V_EXT_MAX)
    body = batch_union([slab, ext_pier, int_pier, cap_top, (batch_union([hood_e, hood_i]) ^ sky_env)])

    cut_arch = _splayed_gothic_arch_cutter(
        arch_cx, arch_sill_z, arch_half_w, spr_rel, ap_rel,
        splay1_ext=1.10, splay2_ext=1.10, splay1_int=0.90, n_arc=10,
    )
    gable_courses = _carve_ashlar_courses(x0 + 0.5, x1 - 0.5, z_base + 1.0, peak_z - 1.0, course_h=5.2, block_w=10.5, seed=315)
    # Crisp stepped-stone weather fracture notch on outer stepped shoulder (clean blunt horizontal stone block step!)
    step_notch = box_xyz(
        (x1 - 4.2) if peak_on_left else x0,
        x1 if peak_on_left else (x0 + 4.2),
        V_INT_FLAT - 2.0, V_EXT_MAX + 2.0,
        z_base + 4.4, z_base + 9.0,
    )
    body = batch_diff(body, [cut_arch, step_notch, *gable_courses])

    # Substantial `>= 2.6 mm` broken Gothic tracery mullion stub (zero spiky fragile shards!)
    stubs: List[mf.Manifold] = [
        chamfered_z_prism(2.6, 5.0, 5.8, ch_xy=0.45, ch_top=0.8).translate([arch_cx, 0.0, arch_sill_z - 0.6])
    ]
    if with_y_tracery_stub:
        side = -1.0 if peak_on_left else +1.0
        sh_poly = ensure_ccw([
            (arch_cx, arch_sill_z + 4.4),
            (arch_cx + side * 1.3, arch_sill_z + 4.4),
            (arch_cx + side * (arch_half_w + 0.6), arch_sill_z + 4.4 + (arch_half_w * 1.32)),
            (arch_cx + side * (arch_half_w + 0.6), arch_sill_z + 6.8 + (arch_half_w * 1.32)),
            (arch_cx, arch_sill_z + 6.8),
        ])
        stubs.append(extrude_xz_profile(sh_poly, -2.4, +2.4) ^ extrude_xz_profile(pointed_arch_2d(arch_half_w + 1.0, spr_rel, ap_rel + 1.0, n_arc=10), -2.5, +2.5).translate([arch_cx, 0.0, arch_sill_z]))
    return batch_union([body, *stubs])


def _build_base_wall_moldings(x0: float, x1: float) -> List[mf.Manifold]:
    """Heavy 3-tier exterior water-table plinth + spandrel molding + carved cornice frieze dentil blocks!"""
    parts: List[mf.Manifold] = [
        beveled_y_plate(x0, x1, 0.0, 5.8, V_EXT_CORE, proud_mm=2.65, outward_sign=+1.0, anchor_mm=2.2),
        beveled_y_plate(x0, x1, 5.0, 10.2, V_EXT_CORE, proud_mm=1.80, outward_sign=+1.0, anchor_mm=2.0),
        beveled_y_plate(x0, x1, 9.4, 13.8, V_EXT_CORE, proud_mm=1.05, outward_sign=+1.0, anchor_mm=1.8),
        beveled_y_plate(x0, x1, 0.0, 7.6, V_INT_CORE, proud_mm=0.75, outward_sign=-1.0, anchor_mm=1.8),
        beveled_y_plate(x0, x1, 58.0, 61.8, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.8),
        beveled_y_plate(x0, x1, 71.8, 76.4, V_EXT_CORE, proud_mm=2.25, outward_sign=+1.0, anchor_mm=2.2),
    ]
    dx_cur = x0 + 5.0
    while dx_cur <= x1 - 5.0:
        parts.append(
            beveled_y_plate(dx_cur - 1.60, dx_cur + 1.60, 68.2, 72.3, V_EXT_CORE, proud_mm=1.55, outward_sign=+1.0, anchor_mm=1.6)
        )
        dx_cur += 6.8
    return parts


def _build_full_height_interior_vault_pier(u0: float, u1: float) -> mf.Manifold:
    """Full-Height Engaged Interior Gothic Cloister Vault Support Pier (`Z = 0..64.90 mm`)."""
    v_shaft = CORBEL_TIP_V + 1.55
    return batch_union([
        beveled_y_plate(u0 - 0.4, u1 + 0.4, 0.0, 5.2, V_INT_CORE, proud_mm=abs(CORBEL_TIP_V - V_INT_CORE), outward_sign=-1.0, anchor_mm=2.0),
        beveled_y_plate(u0 - 0.1, u1 + 0.1, 4.6, 9.6, V_INT_CORE, proud_mm=abs(v_shaft - V_INT_CORE) + 0.75, outward_sign=-1.0, anchor_mm=2.0),
        beveled_y_plate(u0 + 0.3, u1 - 0.3, 8.8, 56.0, V_INT_CORE, proud_mm=abs(v_shaft - V_INT_CORE), outward_sign=-1.0, anchor_mm=2.0),
        extrude_yz_profile(
            [
                (CORBEL_TIP_V, CORBEL_TOP_Z - 2.4),
                (v_shaft, CORBEL_TOP_Z - 2.4 - abs(CORBEL_TIP_V - v_shaft) * 1.24),
                (V_INT_CORE + 1.8, CORBEL_TOP_Z - 2.4 - abs(CORBEL_TIP_V - v_shaft) * 1.24),
                (V_INT_CORE + 1.8, CORBEL_TOP_Z),
                (CORBEL_TIP_V, CORBEL_TOP_Z),
            ],
            u0 - 0.3, u1 + 0.3,
        ),
    ])


# ==============================================================================
# 5. Three Hinged Cloister Panels + Extended Inner-Arcade Front Cloister Return Ends!
# ==============================================================================
def _build_center_cloister_panel() -> Tuple[mf.Manifold, SnapShutterSpec, mf.Manifold]:
    """Center Cloister Wall (`X in [-72, +72]`) with chunky 4-tier buttresses & clean asymmetric ruined gables!"""
    core = box_xyz(-HW_CENTER, +HW_CENTER, V_INT_CORE, V_EXT_CORE, 0.0, 76.2)
    adds: List[mf.Manifold] = [core, *_build_base_wall_moldings(-HW_CENTER, +HW_CENTER)]
    cuts: List[mf.Manifold] = []

    c_sill, c_hw, c_apex = 8.4, 11.2, 53.8
    c_ap_rel = c_apex - c_sill
    c_spr_rel = c_ap_rel * 0.56
    sh_c_spec = SnapShutterSpec(
        name="e02_shutter_center",
        style="gothic_lancet",
        plug_width_mm=2.0 * c_hw,
        plug_height_mm=c_ap_rel,
        plug_depth_mm=4.4,
        flange_pad_mm=0.0,
        clearance_mm=0.44,
        spring_z_deg=0.56,
        n_slats=11,
        seed=201,
    )
    cuts.append(_splayed_gothic_arch_cutter(0.0, c_sill, c_hw, c_spr_rel, c_ap_rel))
    sh_c_clean_cut = extrude_xz_profile(pointed_arch_2d(c_hw + 0.04, c_spr_rel, c_ap_rel + 0.04, n_arc=12), V_INT_FLAT - 4.0, V_EXT_MAX + 4.0).translate([0.0, 0.0, c_sill])
    adds.append(_gothic_arch_hood_molding(0.0, c_sill, c_hw, c_spr_rel, c_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.85, splay_off=3.20))
    adds.append(_gothic_arch_hood_molding(0.0, c_sill, c_hw, c_spr_rel, c_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.72, splay_off=1.35))

    f_sill, f_hw, f_apex = 8.4, 9.4, 53.4
    f_ap_rel = f_apex - f_sill
    f_spr_rel = f_ap_rel * 0.56
    for fx in (-40.5, +40.5):
        cuts.append(_splayed_gothic_arch_cutter(fx, f_sill, f_hw, f_spr_rel, f_ap_rel))
        adds.append(_gothic_arch_hood_molding(fx, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.75, splay_off=3.20))
        adds.append(_gothic_arch_hood_molding(fx, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.35))

    # Chunky 4-Tier Stepped Gothic Buttresses (`+3.15 mm` proud!)
    adds.append(_build_gothic_buttress_pier(-66.6, 96.5, width_w=10.8, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=False))
    adds.append(_build_gothic_buttress_pier(-21.8, 98.0, width_w=10.4, depth_ext=3.05, with_merlon_cap=True))
    adds.append(_build_gothic_buttress_pier(+21.8, 97.0, width_w=10.4, depth_ext=3.05, with_merlon_cap=True, broken_top=True))
    adds.append(_build_gothic_buttress_pier(+66.6, 97.5, width_w=10.8, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=False))

    for xa, xb, nf, dip in (
        (-61.2, -27.2, 2, 0.0),
        (-16.6, +16.6, 2, 0.14),
        (+27.2, +61.2, 2, 0.0),
    ):
        p_add, p_cuts = _build_quatrefoil_parapet_span(xa, xb, z_base=75.8, z_top=92.6, n_foils=nf, dip_frac=dip)
        adds.append(p_add)
        cuts.extend(p_cuts)

    # Compact Back-Left Broken Lancet Gable (`peak = 111.0 mm`)
    adds.append(
        _build_complete_ruined_clerestory_gable(
            -HW_CENTER, -49.0,
            peak_on_left=True, z_base=90.0, peak_z=111.0,
            arch_cx=-59.0, arch_half_w=3.8, arch_sill_z=91.5, arch_apex_z=102.5,
            with_y_tracery_stub=False,
        )
    )
    # Commanding Back-Right Twin-Arch Ruined Gothic Tracery Gable (`peak = 121.0 mm`)
    adds.append(
        _build_complete_ruined_clerestory_gable(
            +44.0, +HW_CENTER,
            peak_on_left=False, z_base=90.0, peak_z=121.0,
            arch_cx=+55.5, arch_half_w=4.5, arch_sill_z=91.5, arch_apex_z=107.8,
            with_y_tracery_stub=True,
        )
    )

    cuts.extend(_carve_ashlar_courses(-HW_CENTER + 1.0, +HW_CENTER - 1.0, 12.6, 68.0, seed=202))
    panel = batch_diff(batch_union(adds), cuts)
    panel = batch_union([
        panel,
        _open_cloister_y_tracery(-40.5, f_sill, f_hw, f_spr_rel, f_ap_rel),
        _open_cloister_y_tracery(+40.5, f_sill, f_hw, f_spr_rel, f_ap_rel),
    ])
    return panel, sh_c_spec, sh_c_clean_cut


def _build_left_wing_local() -> Tuple[mf.Manifold, SnapShutterSpec, mf.Manifold]:
    """Left Cloister Wing (`u in [0, 96]`, chunky 4-tier buttresses, +44 deg box-sealing scarf miter!)."""
    core = box_xyz(0.0, WING_LEN, V_INT_CORE, V_EXT_CORE, 0.0, 76.2)
    adds: List[mf.Manifold] = [core, *_build_base_wall_moldings(0.0, WING_LEN)]
    cuts: List[mf.Manifold] = []

    # 1. Hero Mid Cloister Arcade (`u = 48.0`, Removable Angled-Louver Shutter #2!)
    m_sill, m_hw, m_apex = 8.4, 9.6, 53.6
    m_ap_rel = m_apex - m_sill
    m_spr_rel = m_ap_rel * 0.56
    sh_l_spec = SnapShutterSpec(
        name="e02_shutter_left",
        style="gothic_lancet",
        plug_width_mm=2.0 * m_hw,
        plug_height_mm=m_ap_rel,
        plug_depth_mm=4.4,
        flange_pad_mm=0.0,
        clearance_mm=0.44,
        spring_z_deg=0.56,
        n_slats=11,
        seed=202,
    )
    cuts.append(_splayed_gothic_arch_cutter(48.0, m_sill, m_hw, m_spr_rel, m_ap_rel))
    sh_l_clean_cut = extrude_xz_profile(pointed_arch_2d(m_hw + 0.04, m_spr_rel, m_ap_rel + 0.04, n_arc=12), V_INT_FLAT - 4.0, V_EXT_MAX + 4.0).translate([48.0, 0.0, m_sill])
    adds.append(_gothic_arch_hood_molding(48.0, m_sill, m_hw, m_spr_rel, m_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.80, splay_off=3.10))
    adds.append(_gothic_arch_hood_molding(48.0, m_sill, m_hw, m_spr_rel, m_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.35))

    # 2. Front-Mid Cloister Arcade (`u = 77.5`, Open Pointed Gothic Y-Tracery!)
    f_sill, f_hw, f_apex = 8.4, 9.4, 53.4
    f_ap_rel = f_apex - f_sill
    f_spr_rel = f_ap_rel * 0.56
    cuts.append(_splayed_gothic_arch_cutter(77.5, f_sill, f_hw, f_spr_rel, f_ap_rel))
    adds.append(_gothic_arch_hood_molding(77.5, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.75, splay_off=3.10))
    adds.append(_gothic_arch_hood_molding(77.5, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.35))

    # 3. Exterior recessed Gothic blind lancet niche on back-left stub (`u = 12.0`)
    bl_poly = pointed_arch_2d(3.4, 18.0, 32.0, n_arc=10)
    cuts.append(extrude_xz_profile(bl_poly, V_EXT_CORE - 1.4, V_EXT_MAX + 2.0).translate([12.0, 0.0, 14.0]))
    adds.append(_gothic_arch_hood_molding(12.0, 14.0, 3.4, 18.0, 32.0, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.25, splay_off=0.6))

    # Chunky 4-Tier Stepped Gothic Buttress Piers (`+3.15 mm` proud!)
    adds.append(_build_gothic_buttress_pier(5.0, 96.5, width_w=10.2, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=False))
    adds.append(_build_gothic_buttress_pier(24.0, 98.0, width_w=12.0, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=True))
    adds.append(_build_gothic_buttress_pier(62.8, 97.5, width_w=10.0, depth_ext=3.05, with_merlon_cap=True))
    adds.append(_build_gothic_buttress_pier(91.5, 97.0, width_w=9.0, depth_ext=3.15, with_merlon_cap=True, broken_top=True))

    for ua, ub, nf, dip in (
        (30.2, 57.6, 2, 0.0),
        (68.0, 87.0, 1, 0.14),
    ):
        p_add, p_cuts = _build_quatrefoil_parapet_span(ua, ub, z_base=75.8, z_top=92.6, n_foils=nf, dip_frac=dip)
        adds.append(p_add)
        cuts.extend(p_cuts)

    # Compact Back-Left Stepped Ruined Gable Return (`u in [0, 17.0]`, blunt stepped ashlar -> `111.0 mm`!)
    bl_sky = ensure_ccw([
        (0.0, 90.0), (17.0, 90.0), (17.0, 96.5),
        (11.5, 96.5), (11.5, 103.5), (8.0, 103.5),
        (8.0, 111.0), (0.0, 111.0),
    ])
    adds.append(extrude_xz_profile(bl_sky, V_INT_CORE, V_EXT_CORE))
    adds.append(beveled_y_plate(0.0, 9.2, 90.0, 110.6, V_EXT_CORE, proud_mm=1.80, outward_sign=+1.0, anchor_mm=2.0))

    cuts.extend(_carve_ashlar_courses(1.0, WING_LEN - 1.0, 12.6, 68.0, seed=203))
    panel = batch_diff(batch_union(adds), cuts)
    panel = batch_union([panel, _open_cloister_y_tracery(77.5, f_sill, f_hw, f_spr_rel, f_ap_rel)])
    return panel, sh_l_spec, sh_l_clean_cut


def _build_right_wing_local() -> Tuple[mf.Manifold, SnapShutterSpec, mf.Manifold]:
    """Right Cloister Wing (`u in [0, 96]`, chunky 4-tier buttresses & commanding Back-Right ruined gable!)."""
    core = box_xyz(0.0, WING_LEN, V_INT_CORE, V_EXT_CORE, 0.0, 76.2)
    adds: List[mf.Manifold] = [core, *_build_base_wall_moldings(0.0, WING_LEN)]
    cuts: List[mf.Manifold] = []

    bl_poly = pointed_arch_2d(4.0, 20.0, 36.0, n_arc=10)
    cuts.append(extrude_xz_profile(bl_poly, V_EXT_CORE - 1.5, V_EXT_MAX + 2.0).translate([14.5, 0.0, 13.0]))
    adds.append(_gothic_arch_hood_molding(14.5, 13.0, 4.0, 20.0, 36.0, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.40, splay_off=0.6))

    m_sill, m_hw, m_apex = 8.4, 10.0, 53.6
    m_ap_rel = m_apex - m_sill
    m_spr_rel = m_ap_rel * 0.56
    sh_r_spec = SnapShutterSpec(
        name="e02_shutter_right",
        style="gothic_lancet",
        plug_width_mm=2.0 * m_hw,
        plug_height_mm=m_ap_rel,
        plug_depth_mm=4.4,
        flange_pad_mm=0.0,
        clearance_mm=0.44,
        spring_z_deg=0.56,
        n_slats=11,
        seed=204,
    )
    cuts.append(_splayed_gothic_arch_cutter(43.5, m_sill, m_hw, m_spr_rel, m_ap_rel))
    sh_r_clean_cut = extrude_xz_profile(pointed_arch_2d(m_hw + 0.04, m_spr_rel, m_ap_rel + 0.04, n_arc=12), V_INT_FLAT - 4.0, V_EXT_MAX + 4.0).translate([43.5, 0.0, m_sill])
    adds.append(_gothic_arch_hood_molding(43.5, m_sill, m_hw, m_spr_rel, m_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.80, splay_off=3.20))
    adds.append(_gothic_arch_hood_molding(43.5, m_sill, m_hw, m_spr_rel, m_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.35))

    f_sill, f_hw, f_apex = 8.4, 9.8, 53.4
    f_ap_rel = f_apex - f_sill
    f_spr_rel = f_ap_rel * 0.56
    cuts.append(_splayed_gothic_arch_cutter(75.5, f_sill, f_hw, f_spr_rel, f_ap_rel))
    adds.append(_gothic_arch_hood_molding(75.5, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.75, splay_off=3.20))
    adds.append(_gothic_arch_hood_molding(75.5, f_sill, f_hw, f_spr_rel, f_ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.35))

    adds.append(_build_gothic_buttress_pier(5.0, 97.5, width_w=10.4, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=False))
    adds.append(_build_gothic_buttress_pier(26.0, 98.0, width_w=10.0, depth_ext=3.05, with_merlon_cap=True))
    adds.append(_build_gothic_buttress_pier(59.8, 97.0, width_w=10.2, depth_ext=3.05, with_merlon_cap=True, broken_top=True))
    adds.append(_build_gothic_buttress_pier(91.5, 97.5, width_w=9.0, depth_ext=3.15, with_merlon_cap=True))

    for ua, ub, nf, dip in (
        (31.2, 54.6, 2, 0.0),
        (65.0, 86.8, 2, 0.12),
    ):
        p_add, p_cuts = _build_quatrefoil_parapet_span(ua, ub, z_base=75.8, z_top=92.6, n_foils=nf, dip_frac=dip)
        adds.append(p_add)
        cuts.extend(p_cuts)

    # Larger Commanding Back-Right Twin-Arch Ruined Gothic Tracery Gable arm (`u in [0, 27.5]`, `peak = 121.0 mm`!)
    adds.append(
        _build_complete_ruined_clerestory_gable(
            0.0, 27.5,
            peak_on_left=True, z_base=90.0, peak_z=121.0,
            arch_cx=16.2, arch_half_w=4.5, arch_sill_z=91.5, arch_apex_z=107.8,
            with_y_tracery_stub=True,
        )
    )

    cuts.extend(_carve_ashlar_courses(1.0, WING_LEN - 1.0, 12.6, 68.0, seed=204))
    panel = batch_diff(batch_union(adds), cuts)
    panel = batch_union([panel, _open_cloister_y_tracery(75.5, f_sill, f_hw, f_spr_rel, f_ap_rel)])
    return panel, sh_r_spec, sh_r_clean_cut


def _build_front_cloister_return_local(side_name: str, seed_base: int) -> Tuple[mf.Manifold, SnapShutterSpec, mf.Manifold]:
    """
    Cycle 5 Extended Inner-Arcade L-Shaped Drop-Lock Front Cloister Gallery Return End (`44 x 36 x 97 mm`):
      - Front exterior wall (`x in [-20, +20]`, `y in [-4.2, +4.2]`): chunky 4-tier corner buttresses
        matching side-wing buttresses dead-flush across the tightened `0.16 mm` vertical joint, hero
        shuttered Gothic arch (clean jamb protection — ZERO BattleForge slivers!), and pierced quatrefoil parapet!
      - Extended **Inner Courtyard Cloister Arcade Wall (`x in [+12.4, +20.0]`, `y in [-31.8, -4.2]`, `Z = 0..64.90 mm`)**:
        Reaches all the way back to `FRONT_COURTYARD_Y = -64.40` with **TWIN open pointed Gothic courtyard
        cloister arches** + central stepped courtyard pier directly supporting the U-shaped roof-walk deck!
    """
    hw_r = 20.0
    ret_y_back = -(abs(FRONT_RET_Y_IN - FRONT_COURTYARD_Y) + 4.20)  # -(27.56 + 4.20) = -31.76 mm!
    core = box_xyz(-hw_r, +hw_r, V_INT_CORE, V_EXT_CORE, 0.0, 76.2)
    adds: List[mf.Manifold] = [core, *_build_base_wall_moldings(-hw_r, +hw_r)]
    cuts: List[mf.Manifold] = []

    # 1. Front Hero Cloister Arcade Arch (`x = 0.0`, Removable Angled-Louver Shutter #3 / #4!)
    sill, hw_a, apex = 8.4, 9.2, 53.4
    ap_rel = apex - sill
    spr_rel = ap_rel * 0.56
    sh_spec = SnapShutterSpec(
        name=f"e02_shutter_{side_name}",
        style="gothic_lancet",
        plug_width_mm=2.0 * hw_a,
        plug_height_mm=ap_rel,
        plug_depth_mm=4.4,
        flange_pad_mm=0.0,
        clearance_mm=0.44,
        spring_z_deg=0.56,
        n_slats=11,
        seed=seed_base,
    )
    cuts.append(_splayed_gothic_arch_cutter(0.0, sill, hw_a, spr_rel, ap_rel, splay1_ext=1.5, splay2_ext=2.9, splay1_int=1.2))
    sh_clean_cut = extrude_xz_profile(pointed_arch_2d(hw_a + 0.04, spr_rel, ap_rel + 0.04, n_arc=12), V_INT_FLAT - 4.0, V_EXT_MAX + 4.0).translate([0.0, 0.0, sill])
    adds.append(_gothic_arch_hood_molding(0.0, sill, hw_a, spr_rel, ap_rel, y_surf=V_EXT_CORE, outward_sign=+1.0, proud_mm=1.75, splay_off=2.90))
    adds.append(_gothic_arch_hood_molding(0.0, sill, hw_a, spr_rel, ap_rel, y_surf=V_INT_CORE, outward_sign=-1.0, proud_mm=0.68, splay_off=1.20))

    # 2. Chunky 4-Tier Stepped Gothic Corner Buttresses + Flush-Matched Outer Side Cheek (`+3.15 mm`!)
    adds.append(_build_gothic_buttress_pier(-15.8, 97.5, width_w=8.4, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=True))
    adds.append(_build_gothic_buttress_pier(+15.8, 97.0, width_w=8.4, depth_ext=3.15, with_interior_pilaster=False, with_merlon_cap=True, broken_top=(side_name == "front_left")))

    # Outer side stepped buttress cheek at `x = -20.0` matching the adjacent side-wing buttress DEAD FLUSH (`+3.15 mm`)!
    adds.append(beveled_x_plate(V_INT_CORE, V_EXT_CORE + 2.4, 0.0, 14.5, -hw_r, proud_mm=3.15, outward_sign=-1.0, anchor_mm=2.2))
    adds.append(beveled_x_plate(V_INT_CORE + 0.1, V_EXT_CORE + 1.7, 13.0, 39.0, -hw_r, proud_mm=2.70, outward_sign=-1.0, anchor_mm=2.2))
    adds.append(beveled_x_plate(V_INT_CORE + 0.2, V_EXT_CORE + 1.2, 37.6, 61.0, -hw_r, proud_mm=2.20, outward_sign=-1.0, anchor_mm=2.2))
    adds.append(beveled_x_plate(V_INT_CORE + 0.3, V_EXT_CORE + 0.8, 59.6, 75.8, -hw_r, proud_mm=1.70, outward_sign=-1.0, anchor_mm=2.2))
    adds.append(beveled_x_plate(V_INT_CORE, V_EXT_CORE + 2.0, 71.8, 76.4, -hw_r, proud_mm=2.25, outward_sign=-1.0, anchor_mm=2.2))

    # 3. Pierced 3D Quatrefoil Crenellated Stone Parapet wrapping across Front Cloister End!
    p_add, p_cuts = _build_quatrefoil_parapet_span(-11.8, +11.8, z_base=75.8, z_top=92.6, n_foils=2, dip_frac=0.0)
    adds.append(p_add)
    cuts.extend(p_cuts)

    # 4. Extended Inner Courtyard Cloister Arcade Wall (`x in [+12.4, +20.0]`, `y in [ret_y_back, -4.2]`, `Z = 0..64.90 mm`)!
    #    Features TWIN open pointed Gothic cloister arches revealing the shaded interior cloister walk!
    ret_wall = box_xyz(+12.4, +20.0, ret_y_back, V_INT_CORE + 1.5, 0.0, CORBEL_TOP_Z)
    ret_pl1 = beveled_x_plate(ret_y_back, V_EXT_CORE, 0.0, 5.8, +hw_r, proud_mm=1.95, outward_sign=+1.0, anchor_mm=2.0)
    ret_pl2 = beveled_x_plate(ret_y_back + 0.2, V_EXT_CORE, 5.0, 10.6, +hw_r, proud_mm=1.15, outward_sign=+1.0, anchor_mm=2.0)
    ret_corn = beveled_x_plate(ret_y_back, V_INT_CORE, CORBEL_TOP_Z - 4.4, CORBEL_TOP_Z, +hw_r, proud_mm=1.45, outward_sign=+1.0, anchor_mm=2.0)
    # Stepped central pier & back corner pier along the inner courtyard arcade!
    y_mid_ret = 0.5 * (ret_y_back + V_INT_CORE)  # ~ -18.0 mm
    ret_mid_pier = beveled_x_plate(y_mid_ret - 2.3, y_mid_ret + 2.3, 0.0, CORBEL_TOP_Z, +hw_r, proud_mm=1.55, outward_sign=+1.0, anchor_mm=2.0)
    ret_end_pier = beveled_x_plate(ret_y_back, ret_y_back + 4.4, 0.0, CORBEL_TOP_Z, +hw_r, proud_mm=1.65, outward_sign=+1.0, anchor_mm=2.0)
    ret_back_cap = beveled_y_plate(+12.2, +20.2, 0.0, 10.5, ret_y_back, proud_mm=1.25, outward_sign=-1.0, anchor_mm=1.8)
    adds.extend([ret_wall, ret_pl1, ret_pl2, ret_corn, ret_mid_pier, ret_end_pier, ret_back_cap])

    # Carve TWIN open pointed Gothic courtyard cloister archways through the extended inner arcade!
    for y_arch in (y_mid_ret - 6.6, y_mid_ret + 6.8):
        arch_poly = pointed_arch_2d(3.8, 30.5, 50.5, n_arc=10)
        arch_splay = pointed_arch_2d(4.8, 30.5, 51.7, n_arc=10)
        cuts.append(extrude_yz_profile(arch_poly, +10.0, +23.5).translate([0.0, y_arch, 0.0]))
        cuts.append(extrude_yz_profile(arch_splay, +18.6, +23.5).translate([0.0, y_arch, 0.0]))

    cuts.extend(_carve_ashlar_courses(-hw_r + 1.0, +hw_r - 1.0, 12.6, 68.0, seed=seed_base + 5))
    panel = batch_diff(batch_union(adds), cuts)

    # Clean, disciplined Cycle 5 BattleForge v5 weathering (front-right arch jamb strictly protected — ZERO slivers!)
    panel, _ = run_battleforge_panel(
        panel,
        preset="gothic_stone",
        intensity=0.88,
        craters=[
            ShellCraterSpec(center=(-16.2, V_EXT_CORE + 1.8, 22.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.8, depth_mm=1.9, n_cracks=2, crack_len_mm=8.5, seed=seed_base + 11),
        ],
        explicit_cracks=[
            CrackSpec(start=(+16.4, V_EXT_CORE + 1.2, 64.0), end=(+15.6, V_EXT_CORE + 1.2, 54.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.7, depth_mm=1.6, branches=1, seed=seed_base + 21),
        ],
        exclude_boxes=(
            (-14.2, +14.2, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.5),       # Full arch jamb & archivolt protection!
            (-13.2, +13.2, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 77.5, 89.2),      # Protect pierced quatrefoils!
            (+10.0, +23.5, ret_y_back - 3.0, -2.0, 0.0, 68.0),                  # Protect twin inner courtyard arches!
            (-hw_r - 4.0, -17.5, V_INT_CORE - 1.0, V_EXT_MAX + 2.0, 0.0, 98.0), # Keep outer wing-mating seam razor flush!
        ),
        y_int_limit=V_EXT_MAX - 0.02,
        y_ext_limit=ret_y_back - 2.0,
        edge_chip_depth_mm=1.45,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.14,
        sculpt_edge_mm=1.10,
        max_pre_sculpt_tris=220_000,
        target_tris=52_000,
        seed=seed_base + 31,
    )
    panel = panel ^ box_xyz(-hw_r - 3.3, +hw_r + 2.2, ret_y_back - 1.6, V_EXT_MAX - 0.02, 0.0, 100.0)
    # Keep outer wing-mating edge strictly flush behind `V_INT_CORE` so `0.16 mm` seam has ZERO clash!
    panel = panel - box_xyz(-hw_r - 4.0, -9.5, ret_y_back - 3.0, V_INT_CORE - 0.01, -1.0, 102.0)
    panel = panel - sh_clean_cut

    corb = build_corbel_with_boss(-6.5, +6.5, V_INT_CORE, CORBEL_TIP_V, CORBEL_TOP_Z, 0.0, BOSS_V, lip_h=2.0, slope_ratio=1.22, boss_len=8.6, boss_wid=2.0)
    panel = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([panel, corb]), 0.0)))
    return panel, sh_spec, sh_clean_cut


def _hinge_bore_with_40deg_cap(hx: float, hy: float, r_bore: float, z_top: float) -> mf.Manifold:
    """Vertical cylindrical hinge sleeve terminating cleanly below deck with a <= 40 deg conical roof cap!"""
    cyl = mf.Manifold.cylinder(z_top + 2.0, r_bore, r_bore, 36).translate([hx, hy, -2.0])
    cap_h = r_bore * 1.20
    cone = mf.Manifold.cylinder(cap_h, r_bore, 0.05, 36).translate([hx, hy, z_top - 0.05])
    return batch_union([cyl, cone])


# ==============================================================================
# 6. True Open-Courtyard U-Shaped Cloister Roof-Walk Deck (`Z = 76.20 mm`, `>= 54 mm` base!)
# ==============================================================================
def _build_cloister_roof_walk_deck() -> mf.Manifold:
    """
    Cycle 5 True Open-Courtyard U-Shaped Monastic Cloister Perimeter Roof-Walk Deck (`Z_top = 76.20 mm`):
      - Deep 36.0 mm open sky-lit front U-courtyard cutout (`X in [-31.5, +31.5], Y in [-90.5, -64.4]`),
        leaving true perimeter cloister walkways (`56.6 mm` rear terrace -> `~56.0 mm` inscribed base >= 54.0 mm
        + twin `30.6 mm`-wide, `26.1 mm`-long forward-projecting flanking cloister walkways resting directly
        over the extended twin-arch inner courtyard cloister arcades!).
      - Deeply molded 3-course Gothic architrave entablature + rhythmic carved stone corbel frieze +
        vaulted corner spandrel haunches along ALL 3 inner courtyard edges (ZERO raw flat deck edge!).
      - Raised beveled stone courtyard parapet curb (`+1.85 mm`) with carved stone coping block mortar
        joints every `10 mm` + 2 carved inner corner balustrade bollards!
      - Deeper weathered flagstone bevels (`0.60 mm` half-w, `0.82 mm` deep V-grooves!) + perimeter
        battle-fissure cracks, 6 Drop-Lock v2 drafted sockets, `40 deg` finger-lift cove, and upright
        `26 mm` `COSPLAY / DAD 3D` Armorer's Shield on dead-flat `Z = 0` PEI underside!
    """
    x_side = (HW_CENTER - V_EXT_CORE) + DECK_EDGE_V       # 67.80 - 5.65 = 62.15 mm!
    y_back = DECK_EDGE_V                                   # -5.65 mm!
    y_wing_front = FRONT_RET_Y_IN + 1.45                   # -90.51 mm (+0.60 mm clear of Front Return interior flat!)
    y_mid_front = FRONT_COURTYARD_Y                        # -64.40 mm (deep 36 mm open U-courtyard!)
    x_court = FRONT_RET_X_IN - 0.50                        # 31.50 mm (sits directly over twin-arch courtyard piers!)

    def _u_poly(court_inset: float) -> List[Tuple[float, float]]:
        d = float(court_inset)
        return ensure_ccw([
            (-x_side + 1.6, y_back),
            (-x_side, y_back - 1.6),
            (-x_side, y_wing_front),
            (-x_court - d, y_wing_front),
            (-x_court - d, y_mid_front + d),
            (+x_court + d, y_mid_front + d),
            (+x_court + d, y_wing_front),
            (+x_side, y_wing_front),
            (+x_side, y_back - 1.6),
            (+x_side - 1.6, y_back),
        ])

    # Deeply Molded 3-Course Gothic Stone Entablature around the entire U-Courtyard Rim (`<= 39 deg`!)
    # Tier 1: Lower architrave soffit (`Z = 0..2.8`, inset `2.65 mm`)
    fascia: List[mf.Manifold] = [mf.Manifold.extrude(mf.CrossSection([_u_poly(2.65)]), 2.85)]
    # Tier 1->2 flare (`Z = 2.75 -> 4.35`, inset `2.65 -> 1.45`)
    for kf in range(4):
        tf = (kf + 1) / 4.0
        za = 2.75 + 1.60 * (kf / 4.0)
        zb = 2.75 + 1.60 * tf + 0.05
        fascia.append(mf.Manifold.extrude(mf.CrossSection([_u_poly(2.65 - 1.20 * tf)]), zb - za).translate([0.0, 0.0, za]))
    # Tier 2: Recessed carved corbel frieze channel (`Z = 4.30 -> 7.45`, inset `1.45`)
    fascia.append(mf.Manifold.extrude(mf.CrossSection([_u_poly(1.45)]), 3.20).translate([0.0, 0.0, 4.30]))
    # Tier 2->3 upper Gothic cornice overhang (`Z = 7.40 -> 9.30`, inset `1.45 -> 0.00`)
    for kf in range(4):
        tf = (kf + 1) / 4.0
        za = 7.40 + 1.90 * (kf / 4.0)
        zb = 7.40 + 1.90 * tf + 0.05
        fascia.append(mf.Manifold.extrude(mf.CrossSection([_u_poly(1.45 * (1.0 - tf))]), zb - za).translate([0.0, 0.0, za]))
    # Tier 3: Top coping deck rim (`Z = 9.25 -> 11.20`) with crisp `0.60 mm` top bevel!
    cs_top = mf.CrossSection([_u_poly(0.0)])
    fascia.append(mf.Manifold.extrude(cs_top, DECK_THICK - 0.60 - 9.25).translate([0.0, 0.0, 9.25]))
    fascia.append(mf.Manifold.extrude(cs_top.offset(-0.60), 0.65).translate([0.0, 0.0, DECK_THICK - 0.65]))

    # Rhythmic Carved Gothic Stone Dentil Corbel Brackets + Vaulted Corner Spandrel Haunches along U-rim!
    corb_adds: List[mf.Manifold] = []
    for cx_d in (-25.0, -17.0, -8.5, 0.0, +8.5, +17.0, +25.0):
        yz_d = ensure_ccw([
            (y_mid_front + 3.2, 2.0), (y_mid_front + 2.5, 2.0),
            (y_mid_front + 0.05, 8.2), (y_mid_front + 0.05, 10.3),
            (y_mid_front + 3.2, 10.3),
        ])
        corb_adds.append(extrude_yz_profile(yz_d, cx_d - 1.55, cx_d + 1.55))
    for sx in (-1.0, +1.0):
        for cy_d in (-70.0, -77.5, -85.0):
            if sx < 0:
                xz_d = ensure_ccw([
                    (-x_court - 3.2, 2.0), (-x_court - 2.5, 2.0),
                    (-x_court - 0.05, 8.2), (-x_court - 0.05, 10.3),
                    (-x_court - 3.2, 10.3),
                ])
            else:
                xz_d = ensure_ccw([
                    (x_court + 2.5, 2.0), (x_court + 3.2, 2.0),
                    (x_court + 3.2, 10.3), (x_court + 0.05, 10.3),
                    (x_court + 0.05, 8.2),
                ])
            corb_adds.append(extrude_xz_profile(xz_d, cy_d - 1.55, cy_d + 1.55))

    # Raised Beveled Stone Inner Courtyard Parapet Curb (`+1.95 mm`, `2.15 mm` wide -> rear flat = 56.6 mm!)
    curb_w = 2.15
    curb_h = 1.95
    curb_adds: List[mf.Manifold] = [
        chamfered_z_prism(2.0 * x_court + 2.0 * curb_w, curb_w, curb_h + 0.6, ch_xy=0.4, ch_top=0.50).translate([0.0, y_mid_front + curb_w * 0.5, DECK_THICK - 0.6]),
        chamfered_z_prism(curb_w, abs(y_wing_front - y_mid_front) + curb_w, curb_h + 0.6, ch_xy=0.4, ch_top=0.50).translate([-x_court - curb_w * 0.5, 0.5 * (y_wing_front + y_mid_front) + curb_w * 0.5, DECK_THICK - 0.6]),
        chamfered_z_prism(curb_w, abs(y_wing_front - y_mid_front) + curb_w, curb_h + 0.6, ch_xy=0.4, ch_top=0.50).translate([+x_court + curb_w * 0.5, 0.5 * (y_wing_front + y_mid_front) + curb_w * 0.5, DECK_THICK - 0.6]),
    ]
    # 2 Stepped Gothic Inner Courtyard Corner Balustrade Piers!
    for bx, by in ((-x_court - 1.15, y_mid_front + 1.15), (+x_court + 1.15, y_mid_front + 1.15)):
        curb_adds.append(chamfered_z_prism(4.0, 4.0, 3.8, ch_xy=0.60, ch_top=0.75).translate([bx, by, DECK_THICK - 0.6]))

    balc = batch_union([*fascia, *corb_adds, *curb_adds])

    # Cycle 5 Deeper Weathered Medieval Flagstone Bevels (`0.58 mm` half-w, `0.82 mm` deep V-grooves!)
    # + Carved Mortar Joints along the Inner Stone Courtyard Coping Curb!
    v_cuts: List[mf.Manifold] = []
    vp = [(-0.58, 0.28), (0.0, -0.82), (0.58, 0.28)]
    y_rows = [-90.5, -77.5, -64.4, -52.5, -40.5, -28.5, -17.0, -5.65]
    for gy in y_rows[1:-1]:
        v_cuts.append(extrude_yz_profile(vp, -x_side - 2.0, x_side + 2.0).translate([0.0, float(gy), DECK_THICK]))
    rng_f = np.random.default_rng(6055)
    for r_idx in range(len(y_rows) - 1):
        ya, yb = float(y_rows[r_idx]), float(y_rows[r_idx + 1])
        gx = -55.0 + (7.8 if r_idx % 2 == 1 else 0.0)
        while gx < 55.0:
            v_cuts.append(extrude_xz_profile(vp, ya - 0.3, yb + 0.3).translate([gx, 0.0, DECK_THICK]))
            gx += float(rng_f.uniform(13.5, 19.5))

    # Crisp stone coping block mortar joints slicing cleanly across the raised courtyard curb every ~10 mm!
    curb_vp = [(-0.38, 0.25), (0.0, -0.68), (0.38, 0.25)]
    for cx_j in (-22.0, -11.0, 0.0, +11.0, +22.0):
        v_cuts.append(extrude_xz_profile(curb_vp, y_mid_front - 0.5, y_mid_front + curb_w + 0.5).translate([cx_j, 0.0, DECK_THICK + curb_h]))
    for cy_j in (-73.0, -82.0):
        v_cuts.append(extrude_yz_profile(curb_vp, -x_court - curb_w - 0.5, -x_court + 0.5).translate([0.0, cy_j, DECK_THICK + curb_h]))
        v_cuts.append(extrude_yz_profile(curb_vp, +x_court - 0.5, +x_court + curb_w + 0.5).translate([0.0, cy_j, DECK_THICK + curb_h]))

    # Weathered medieval flagstone fracture fissures along flanks & wing walks (keeps 56 mm pad crisp!)
    fp = [(-0.62, 0.28), (0.0, -0.92), (0.62, 0.28)]
    for (x0, y0), (x1, y1) in [
        ((-57.0, -18.0), (-41.0, -34.0)),
        ((+41.0, -16.0), (+57.0, -34.0)),
        ((-56.0, -68.0), (-39.0, -84.0)),
        ((+39.0, -68.0), (+56.0, -84.0)),
        ((-52.0, -44.0), (-37.0, -56.0)),
        ((+37.0, -44.0), (+52.0, -56.0)),
    ]:
        ln = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        v_cuts.append(extrude_yz_profile(fp, -ln * 0.5, ln * 0.5).rotate([0.0, 0.0, ang]).translate([0.5 * (x0 + x1), 0.5 * (y0 + y1), DECK_THICK]))

    # 6 Drop-Lock v2 Drafted Sockets (Center x2, Left, Right, Front-Left & Front-Right Returns!)
    sock_proto = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.0, top_len_mm=6.4, top_wid_mm=1.0,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.25, extra_top_mm=0.55,
    )
    v_cuts.append(sock_proto.translate([-42.0, BOSS_V, 0.0]))
    v_cuts.append(sock_proto.translate([+35.5, BOSS_V, 0.0]))
    v_cuts.append(sock_proto.rotate([0.0, 0.0, 90.0]).translate([-(HW_CENTER - V_EXT_CORE) - BOSS_V, V_EXT_CORE - 66.0, 0.0]))
    v_cuts.append(sock_proto.rotate([0.0, 0.0, -90.0]).translate([+(HW_CENTER - V_EXT_CORE) + BOSS_V, V_EXT_CORE - 66.0, 0.0]))
    y_f_boss = FRONT_RET_Y_IN + (abs(BOSS_V) - abs(V_INT_CORE))  # -91.96 + 4.80 = -87.16!
    v_cuts.append(sock_proto.translate([-52.0, y_f_boss, 0.0]))
    v_cuts.append(sock_proto.translate([+52.0, y_f_boss, 0.0]))

    # Disguised 40-deg underside finger-lift cove centered at the inner courtyard beam (`y = y_mid_front + 2.65`)!
    v_cuts.append(
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.6)
        .rotate([0.0, 0.0, 180.0])
        .translate([0.0, y_mid_front + 2.65, 0.0])
    )

    balc = keep_main_island(clamp_z0_flat(batch_diff(balc, v_cuts)))
    balc = keep_main_island(clamp_z0_flat(ensure_shield_upright(balc, 0.0, -35.0, 26.0, 0.90)))
    return balc


# ==============================================================================
# 7. Master Expo FoldForge Kit Builder (`build_expo_kit`)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build 3 main articulated cloister panels + 2 Extended Inner-Arcade Front Cloister Return Ends!
    raw_center, sh_c_spec, sh_c_clean_cut = _build_center_cloister_panel()
    raw_left_loc, sh_l_spec, sh_l_clean_cut = _build_left_wing_local()
    raw_right_loc, sh_r_spec, sh_r_clean_cut = _build_right_wing_local()

    fl_local, sh_fl_spec, _ = _build_front_cloister_return_local("front_left", seed_base=6560)
    fr_local, sh_fr_spec, _ = _build_front_cloister_return_local("front_right", seed_base=6580)

    y_fr_mid = 0.5 * (FRONT_RET_Y_IN + FRONT_RET_Y_OUT)  # -96.16 mm!
    front_return_L = fl_local.mirror([0.0, 1.0, 0.0]).translate([-52.0, y_fr_mid, 0.0])
    front_return_R = fr_local.rotate([0.0, 0.0, 180.0]).translate([+52.0, y_fr_mid, 0.0])

    # 2. Cycle 5 Refined BattleForge v5 Sculpt Pass:
    #    Crisp planar stonework chipping & craters strictly on solid buttresses & piers,
    #    protecting ruined gable arch rings, tracery stubs, shutter bays & pierced quatrefoils (ZERO jagged slivers!).
    raw_center, _ = run_battleforge_panel(
        raw_center,
        preset="gothic_stone",
        intensity=0.92,
        craters=[
            ShellCraterSpec(center=(-21.8, V_EXT_CORE + 1.5, 44.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=5.0, depth_mm=2.4, n_cracks=3, crack_len_mm=12.5, seed=6501),
            ShellCraterSpec(center=(+21.8, V_EXT_CORE + 1.5, 28.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.3, n_cracks=2, crack_len_mm=11.5, seed=6502),
            ShellCraterSpec(center=(-21.8, V_INT_CORE - 0.5, 42.0), inward_normal=(0.0, +1.0, 0.0), radius_mm=4.2, depth_mm=1.9, n_cracks=2, crack_len_mm=10.5, seed=6504),
        ],
        bursts=[
            AutocannonBurstSpec(start=(+19.2, V_EXT_CORE + 1.5, 54.0), end=(+24.8, V_EXT_CORE + 1.5, 38.0), inward_normal=(0.0, -1.0, 0.0), count=4, radius_mm=1.9, depth_mm=1.6, seed=6511),
            AutocannonBurstSpec(start=(-24.0, V_INT_CORE - 0.5, 24.0), end=(-19.5, V_INT_CORE - 0.5, 36.0), inward_normal=(0.0, +1.0, 0.0), count=3, radius_mm=1.7, depth_mm=1.4, seed=6512),
        ],
        missing_stones=[
            MissingStoneSpec(center=(-21.8, V_EXT_CORE + 0.6, 18.0), inward_normal=(0.0, -1.0, 0.0), width_mm=7.4, height_mm=4.6, depth_mm=2.2, seed=6515),
            MissingStoneSpec(center=(+66.0, V_EXT_CORE + 0.8, 46.0), inward_normal=(0.0, -1.0, 0.0), width_mm=7.0, height_mm=4.4, depth_mm=2.1, seed=6516),
        ],
        explicit_cracks=[
            CrackSpec(start=(-21.8, V_EXT_CORE + 0.8, 36.0), end=(-20.2, V_EXT_CORE + 0.8, 14.0), inward_normal=(0.0, -1.0, 0.0), width_mm=2.0, depth_mm=1.9, branches=2, seed=6521),
            CrackSpec(start=(+21.8, V_INT_CORE - 0.4, 52.0), end=(+20.5, V_INT_CORE - 0.4, 24.0), inward_normal=(0.0, +1.0, 0.0), width_mm=1.9, depth_mm=1.8, branches=1, seed=6522),
        ],
        exclude_boxes=(
            (-16.0, +16.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),
            (-54.0, -27.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),
            (+27.0, +54.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),
            (-HW_CENTER - 2.0, +HW_CENTER + 2.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 77.5, 89.2),
            (+43.0, +HW_CENTER + 2.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 89.5, 124.0),  # Keep ruined gable arches & stepped stone crisp!
            (-HW_CENTER - 2.0, -48.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 89.5, 116.0),  # Keep back-left gable arch & stepped stone crisp!
            (+58.0, +HW_CENTER + 2.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 92.0),
            (-HW_CENTER - 2.0, -61.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 92.0),
        ),
        y_int_limit=V_EXT_MAX - 0.02,
        y_ext_limit=V_INT_FLAT + 0.02,
        edge_chip_depth_mm=1.85,
        edge_chip_cell_mm=10.8,
        surface_relief_mm=0.14,
        sculpt_edge_mm=1.08,
        max_pre_sculpt_tris=400_000,
        target_tris=98_000,
        seed=6500,
    )
    raw_center = raw_center ^ box_xyz(-HW_CENTER - 3.3, +HW_CENTER + 3.3, V_INT_FLAT + 0.02, V_EXT_MAX - 0.02, 0.0, 125.0)
    raw_center = raw_center - sh_c_clean_cut

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc,
        preset="gothic_stone",
        intensity=0.92,
        craters=[
            ShellCraterSpec(center=(62.8, V_EXT_CORE + 1.5, 36.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.3, n_cracks=2, crack_len_mm=11.5, seed=6531),
        ],
        bursts=[
            AutocannonBurstSpec(start=(60.5, V_EXT_CORE + 1.5, 52.0), end=(65.2, V_EXT_CORE + 1.5, 40.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.8, depth_mm=1.5, seed=6535),
        ],
        explicit_cracks=[
            CrackSpec(start=(62.8, V_EXT_CORE + 0.8, 29.0), end=(61.4, V_EXT_CORE + 0.8, 12.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.9, depth_mm=1.8, branches=1, seed=6538),
        ],
        exclude_boxes=(
            (0.0, 32.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 118.0),         # Protect scarf seam, H_L & back-left gable!
            (35.0, 60.5, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),         # Protect Left shutter bay!
            (65.0, 90.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),         # Protect Front Y-tracery!
            (0.0, WING_LEN + 3.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 77.5, 89.2),
            (WING_LEN - 4.5, WING_LEN + 2.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 98.0),  # Keep front-return joint crisp!
        ),
        y_int_limit=V_EXT_MAX - 0.02,
        y_ext_limit=V_INT_FLAT + 0.02,
        edge_chip_depth_mm=1.80,
        edge_chip_cell_mm=10.8,
        surface_relief_mm=0.14,
        sculpt_edge_mm=1.08,
        max_pre_sculpt_tris=380_000,
        target_tris=85_000,
        seed=6530,
    )
    raw_left_loc = raw_left_loc ^ box_xyz(-2.0, WING_LEN + 0.02, V_INT_FLAT + 0.02, V_EXT_MAX - 0.02, 0.0, 118.0)
    raw_left_loc = raw_left_loc - sh_l_clean_cut

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc,
        preset="gothic_stone",
        intensity=0.92,
        craters=[
            ShellCraterSpec(center=(59.8, V_EXT_CORE + 1.5, 38.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.8, depth_mm=2.3, n_cracks=2, crack_len_mm=11.5, seed=6551),
            ShellCraterSpec(center=(26.0, V_EXT_CORE + 1.5, 50.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.4, depth_mm=2.1, n_cracks=2, crack_len_mm=10.5, seed=6552),
        ],
        bursts=[
            AutocannonBurstSpec(start=(57.8, V_EXT_CORE + 1.5, 24.0), end=(62.5, V_EXT_CORE + 1.5, 14.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.8, depth_mm=1.5, seed=6555),
        ],
        explicit_cracks=[
            CrackSpec(start=(59.8, V_EXT_CORE + 0.8, 30.0), end=(61.2, V_EXT_CORE + 0.8, 13.0), inward_normal=(0.0, -1.0, 0.0), width_mm=1.9, depth_mm=1.8, branches=1, seed=6558),
        ],
        exclude_boxes=(
            (0.0, 29.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 89.5, 125.0),        # Keep back-right ruined gable arch & stone steps crisp!
            (0.0, 22.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 92.0),          # Protect H_R corner!
            (30.5, 56.5, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),         # Protect Right shutter bay!
            (62.5, 88.5, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 6.0, 58.0),         # Protect Front Y-tracery!
            (0.0, WING_LEN + 3.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 77.5, 89.2),
            (WING_LEN - 4.5, WING_LEN + 2.0, V_INT_FLAT - 2.0, V_EXT_MAX + 2.0, 0.0, 98.0),  # Keep front-return joint crisp!
        ),
        y_int_limit=V_EXT_MAX - 0.02,
        y_ext_limit=V_INT_FLAT + 0.02,
        edge_chip_depth_mm=1.80,
        edge_chip_cell_mm=10.8,
        surface_relief_mm=0.14,
        sculpt_edge_mm=1.08,
        max_pre_sculpt_tris=380_000,
        target_tris=85_000,
        seed=6550,
    )
    raw_right_loc = raw_right_loc ^ box_xyz(-2.0, WING_LEN + 0.02, V_INT_FLAT + 0.02, V_EXT_MAX - 0.02, 0.0, 125.0)
    raw_right_loc = raw_right_loc - sh_r_clean_cut

    # 3. Attach 4 Drop-Lock v2 Corbel Piers + Tight-Wrapped Full-Height H_R & H_L Screening Corner Piers!
    #    Verify exact lateral fold disjointness (`x' = 72.0 - u` for Right Wing):
    #      Center Wall: Drop-Lock [-51..-33] (boss -42), Courtyard Pier [-26.8..-21.2], Courtyard Pier [+20.2..+25.8],
    #                   Drop-Lock [+28.0..+42.5] (boss +35.5), H_R-Screen Pier [+45.5..+50.5]!
    #      Right Wing : Tight H_R-Screen Pier [15.0..20.5] (x'=[+51.5..+57.0]!), Drop-Lock [58..74] (boss 66, x'=[-2..+14]!)
    #      Left Wing  : Tight H_L-Screen Pier [32.2..37.2], Drop-Lock [58..74] (boss 66)!
    raw_center = batch_union([
        raw_center,
        build_corbel_with_boss(-51.0, -33.0, V_INT_CORE, CORBEL_TIP_V, CORBEL_TOP_Z, -42.0, BOSS_V, lip_h=2.0, slope_ratio=1.22, boss_len=8.8, boss_wid=2.0),
        build_corbel_with_boss(+28.0, +42.5, V_INT_CORE, CORBEL_TIP_V, CORBEL_TOP_Z, +35.5, BOSS_V, lip_h=2.0, slope_ratio=1.22, boss_len=8.8, boss_wid=2.0),
        _build_full_height_interior_vault_pier(-26.8, -21.2),
        _build_full_height_interior_vault_pier(+20.2, +25.8),
        _build_full_height_interior_vault_pier(+45.5, +50.5),  # Tightly wraps H_R pocket on Center Wall side!
    ])
    raw_left_loc = batch_union([
        raw_left_loc,
        _build_full_height_interior_vault_pier(32.2, 37.2),    # Tightly wraps H_L pocket (clear of Shutter #2 u>=38.4)!
        build_corbel_with_boss(58.0, 74.0, V_INT_CORE, CORBEL_TIP_V, CORBEL_TOP_Z, 66.0, BOSS_V, lip_h=2.0, slope_ratio=1.22, boss_len=8.8, boss_wid=2.0),
    ])
    raw_right_loc = batch_union([
        raw_right_loc,
        _build_full_height_interior_vault_pier(15.0, 20.5),    # Hugs directly against H_R bore shrouding Panel 1 corner!
        build_corbel_with_boss(58.0, 74.0, V_INT_CORE, CORBEL_TIP_V, CORBEL_TOP_Z, 66.0, BOSS_V, lip_h=2.0, slope_ratio=1.22, boss_len=8.8, boss_wid=2.0),
    ])

    # 4. Transform Left & Right Wings into Deployed 90-deg U-Bay
    raw_left = raw_left_loc.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate([-(HW_CENTER - V_EXT_CORE), V_EXT_CORE, 0.0])
    raw_right = raw_right_loc.rotate([0.0, 0.0, -90.0]).translate([+(HW_CENTER - V_EXT_CORE), V_EXT_CORE, 0.0])

    # 5. OFFSET-JOG HIDDEN INTERIOR H_L (+44-DEG BOX-SEALING SCARF MITER!) + INTERIOR CORNER H_R!
    a_sc = math.radians(SCARF_NORTH_DEG_L)
    sn_x, sn_y = +math.sin(a_sc), +math.cos(a_sc)
    stub_miter_L = (HX_L + sn_x * SCARF_G, HY_L + sn_y * SCARF_G, sn_x, sn_y)
    wing_miter_L = (HX_L - sn_x * SCARF_G, HY_L - sn_y * SCARF_G, -sn_x, -sn_y)

    left_stub = clip_halfplane_2d(raw_left, *stub_miter_L)
    raw_left_moving = clip_halfplane_2d(raw_left, *wing_miter_L)
    rl_corner_fill = box_xyz(-HW_CENTER, -(HW_CENTER - 8.4), -4.2, V_EXT_CORE, 0.0, 111.0)
    raw_center_L = batch_union([raw_center, left_stub, rl_corner_fill])

    s2 = math.sqrt(0.5)
    c_miter_R = (HX_R - s2 * MITER_G, HY_R + s2 * MITER_G, -s2, +s2)
    r_miter_R = (HX_R + s2 * MITER_G, HY_R - s2 * MITER_G, +s2, -s2)
    raw_center_cut = clip_halfplane_2d(raw_center_L, *c_miter_R)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_miter_R)

    bore_L = _hinge_bore_with_40deg_cap(HX_L, HY_L, R_BORE, HINGE_H + 0.60)
    bore_R = _hinge_bore_with_40deg_cap(HX_R, HY_R, R_BORE, HINGE_H + 0.60)
    raw_center_cut = batch_diff(raw_center_cut, [bore_L, bore_R])
    raw_left_moving = raw_left_moving - bore_L
    raw_right_cut = raw_right_cut - bore_R

    hLc, hLw = _build_gothic_colonnette_pip_hinge(
        HX_L, HY_L,
        even_arm_angle_deg=+118.0, even_arm_len_mm=12.0,
        even_clip_planes=[stub_miter_L, (-HW_CENTER + 2.0, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=+195.0, odd_arm_len_mm=11.0,
        odd_clip_planes=[wing_miter_L, (-HW_CENTER + 2.0, 0.0, +1.0, 0.0)],
    )
    hRc, hRw = _build_gothic_colonnette_pip_hinge(
        HX_R, HY_R,
        even_arm_angle_deg=+90.0, even_arm_len_mm=11.0,
        even_clip_planes=[c_miter_R, (0.0, V_EXT_CORE - 1.8, 0.0, -1.0), (0.0, HY_R + 0.35, 0.0, +1.0), (54.5, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=0.0, odd_arm_len_mm=11.0,
        odd_clip_planes=[r_miter_R, (HW_CENTER - 1.8, 0.0, -1.0, 0.0), (HX_R + 0.35, 0.0, +1.0, 0.0)],
    )

    center_wall = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_center_cut, hLc, hRc]), 0.0)))
    left_wing = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_left_moving, hLw]), 0.0)))
    right_wing = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([raw_right_cut, hRw]), 0.0)))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]), min_vol=1.0)
    all_deployed_walls = batch_union([walls_pip, front_return_L, front_return_R])

    # 6. Build True Open-Courtyard U-Shaped Cloister Roof-Walk Deck!
    roof_deck = _build_cloister_roof_walk_deck()

    # 7. Build ALL 5 Matched Removable Print-Flat Angled-Louver Gothic Shutters with Trefoil Headers!
    sh_c_flat, sh_c_up = _build_gothic_louver_shutter(sh_c_spec)
    sh_l_flat, sh_l_up = _build_gothic_louver_shutter(sh_l_spec)
    sh_r_flat, sh_r_up = _build_gothic_louver_shutter(sh_r_spec)
    sh_fl_flat, sh_fl_up = _build_gothic_louver_shutter(sh_fl_spec)
    sh_fr_flat, sh_fr_up = _build_gothic_louver_shutter(sh_fr_spec)

    sh_c_seat = sh_c_up.translate([0.0, V_INT_CORE + 1.35, 8.4 + 0.55])
    sh_l_seat = (
        sh_l_up.rotate([0.0, 0.0, 180.0])
        .translate([48.0, V_EXT_CORE - 1.35, 8.4 + 0.55])
        .mirror([1.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
        .translate([-(HW_CENTER - V_EXT_CORE), V_EXT_CORE, 0.0])
    )
    sh_r_seat = (
        sh_r_up.translate([43.5, V_INT_CORE + 1.35, 8.4 + 0.55])
        .rotate([0.0, 0.0, -90.0])
        .translate([+(HW_CENTER - V_EXT_CORE), V_EXT_CORE, 0.0])
    )
    sh_fl_seat = sh_fl_up.translate([-52.0, FRONT_RET_Y_OUT + 1.35, 8.4 + 0.55])
    sh_fr_seat = sh_fr_up.translate([+52.0, FRONT_RET_Y_OUT + 1.35, 8.4 + 0.55])

    # 8. Mandatory Triple Kinematic Verification!
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, HX_L, HY_L, +90.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, HX_R, HY_R, -90.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    deck_seated = roof_deck.translate([0.0, 0.0, DECK_SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, all_deployed_walls, max_dz_mm=160.0)

    ret_clash = sum(
        0.0 if (rm ^ walls_pip).is_empty() else abs(float((rm ^ walls_pip).volume()))
        for rm in (front_return_L, front_return_R)
    )
    sh_clash = ret_clash + sum(
        0.0 if (sm ^ all_deployed_walls).is_empty() else abs(float((sm ^ all_deployed_walls).volume()))
        for sm in (sh_c_seat, sh_l_seat, sh_r_seat, sh_fl_seat, sh_fr_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_wing, HX_L, HY_L, +90.0),
        center_wall,
        rotate_around_z(right_wing, HX_R, HY_R, -90.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([all_deployed_walls, deck_seated, sh_c_seat, sh_l_seat, sh_r_seat, sh_fl_seat, sh_fr_seat])
    open_shutters_m = batch_union([
        all_deployed_walls,
        deck_seated,
        sh_fl_flat.translate([-48.0, -132.0, 0.0]),
        sh_l_flat.translate([-24.0, -132.0, 0.0]),
        sh_c_flat.translate([0.0, -132.0, 0.0]),
        sh_r_flat.translate([+24.0, -132.0, 0.0]),
        sh_fr_flat.translate([+48.0, -132.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": EXPECTED_BALCONY_Z_MM,
        "hero_azim_deg": -38.0,
        "rear_azim_deg": 142.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e02_hinged_walls": walls_pip,
            "e02_roof_walk_deck": roof_deck,
            "e02_front_return_left": front_return_L,
            "e02_front_return_right": front_return_R,
            "e02_shutter_center": sh_c_flat,
            "e02_shutter_left": sh_l_flat,
            "e02_shutter_right": sh_r_flat,
            "e02_shutter_front_left": sh_fl_flat,
            "e02_shutter_front_right": sh_fr_flat,
        },
        "pip_keys": ("e02_hinged_walls",),
        "floor_keys": ("e02_roof_walk_deck",),
        "shutter_keys": (
            "e02_shutter_center",
            "e02_shutter_left",
            "e02_shutter_right",
            "e02_shutter_front_left",
            "e02_shutter_front_right",
        ),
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
