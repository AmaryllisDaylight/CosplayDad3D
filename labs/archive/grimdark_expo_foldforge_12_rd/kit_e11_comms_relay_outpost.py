#!/usr/bin/env python3
"""
Cycle 6 Expo FoldForge Kit `E11` — Foldable Comms Relay Outpost (C5 Museum-Grade Pre-Ship Polish)
=================================================================================================
3-Panel 90-deg U-Shaped Brutalist Sci-Fi Comms Relay Outpost (~149 x 101 x 119.5 mm):
  1. BOLD CANTILEVERED INTERIOR UPPER CORNICE SHELF / CABLE-TRAY LEDGE + UNDER-BRACKETS:
     - Upper interior wall bays (`Z = 76.2..96.0 mm`) step cleanly back to `v = -0.20 mm` with
       vertical pilasters at `v = -2.20 mm` and upper parapet bays (`Z = 100..115.6 mm`) at
       `v = +0.40 mm`, while the continuous cantilevered interior equipment shelf (`Z = 96.0..100.0`)
       projects ALL THE WAY INWARD to `V_INT_SHELF = -6.00 mm` -> **`6.40 mm` bright top cable-tray
       ledge, `5.80 mm` deep underside shadow overhang, and `3.80 mm` bold projection PAST every
       wall pilaster** with chunky `9.5 mm`-tall 40-deg under-brackets directly above BOTH consoles!
  2. SCULPTED CHAMFERED FAR-LEFT CORNER BUTTRESS + CONCEALED `0.18 mm` SPLICE-PILASTER SEAM:
     - Monumental chamfered back-left & back-right corner buttresses with 4 stepped horizontal
       armor collar bands, proud Ø 2.0 mm hex bolts & crisp shadow tier grooves.
     - Rear Splice Pilaster extended cleanly to `u = 32.90 mm` (`y = -29.10 mm`) so the `0.18 mm`
       stepped-overlap fold reveal tucks invisibly right behind its beveled front shadow crease!
  3. REFINED STEPPED DOUBLE-LIP L-DECK FASCIA + ACCESS/RIVET PLATES + ALIGNED DECK GROOVES:
     - Crisp stepped double-lip industrial deck fascia (raised riveted toe-curb + proud upper
       beveled flange + recessed web populated with bolted access/splice plates + dead-flat bottom
       lip), mid-deck expansion groove cleanly aligned along `y = -27.8` fold axis, 4 grating strips,
       8 tie-down lugs, `>= 60.5 mm` inscribed base & upright `24.5 mm` `COSPLAY / DAD 3D` Shield!
  4. DEEPENED 45-DEG CHAMFERED DISH HOOD + REFINED MULTI-STEPPED INTERIOR COMMS CONSOLES:
     - Aerospace-chamfered octagonal protective dish hood cowling (`45 deg` outer top corners &
       beveled front visor) framing the glass-smooth 72-segment parabolic radar dish, U-yoke &
       36-segment collared tripod feed-horn!
     - Sculpted multi-stepped interior Comms Control Consoles (recessed toe-kick base, forward
       cantilevered lower cabinet w/ louver banks, stepped protruding keyboard shelf w/ recessed
       keypad tray & rotary dial, recessed dual-CRT screen hood w/ top visor & stepped side pods!).
  5. CRISP FACETED BATTLEFORGE WEATHERING ALONG PARAPET MERLONS, LOWER PIER CORNERS & ARMOR PLATES:
     - Genuine BattleForge v5 (`run_battleforge_panel`) on the structural hull PLUS crisp planar-
       faceted edge chips on upper parapet merlons, lower bastion/pier corners, hairline V-cracks
       and glancing shrapnel gouges — ZERO blobby/spiky artifacts & `0.000 / 0.000 / 0.000 mm^3` clash!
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
)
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
    build_beveled_wall_recess_y,
    build_support_free_wall_conduit_x,
    support_free_hex_bolt,
)

from expo_12_common import (
    build_corbel_with_boss,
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

KIT_ID = "E11"
SLUG = "e11_comms_relay_outpost"
TITLE = "Foldable Comms Relay Outpost"
GENRE = "SciFi"
COLOR_HEX = "#646D76"
BATTLE_PRESET = "cast_ferrocrete"

# ==============================================================================
# Parametric Architectural Dimensions (~149 x 101 x 119.5 mm — Lookbook Concept)
# ==============================================================================
HW_CORE = 69.50           # Outer wall core half-width -> ~149 mm with chunky corner bastions!
V_EXT_CORE = 3.80         # Exterior wall core surface (+Y on Center, +V on Wings)
V_INT_CORE = -3.80        # Lower sub-deck interior wall core surface (-Y on Center, -V on Wings)
V_EXT_MAX_R = 5.80        # Max Right Wing exterior relief (folds cleanly inside Left Wing!)
V_INT_SHELF = -6.00       # Bold cantilevered interior cable-tray shelf (`6.4 mm` top ledge!)

WING_LEN = 98.80          # Local u from back outer face (y=+3.8) to front edge (y=-95.0)
WALL_H = 115.60           # Main brutalist merlon parapet height
COL_H = 119.50            # Chunky monolithic chamfered bastion corner pier height

DECK_TOP_Z = 76.20        # Golden 3" sensor command deck elevation (exact!)
DECK_THICK = 8.20         # Solid dead-flat Drop-Lock v2 deck slab thickness
DECK_SEAT_Z = DECK_TOP_Z - DECK_THICK   # 68.00 mm
CORBEL_TOP_Z = 67.90      # +0.10 mm axial seat clearance

# Drop-Lock v2 clearances (strictly >= +0.55 mm clear of ALL upper interior wall features!)
V_DECK_EDGE = -6.55       # +0.55 mm inward of V_INT_SHELF = -6.00 mm -> 0.000 mm^3 +Z extraction!
V_BOSS = -9.00            # Drafted gravity boss center (solid PEI rim around Z=0 socket!)
V_CORBEL_TIP = -9.95      # Corbel tip (clears folded wings cleanly by >= 1.3 mm!)

# Under-Deck Hidden Interior Captive PIP Hinges (`knuckle_wall = 1.542 mm >= 1.48 mm`)
R_SHAFT = 4.46
R_BAND = 4.66
R_PIN_BASE = 2.32
R_PIN_TIP = 0.52
CONE_H = 2.75
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_BORE_CLR = R_SHAFT + RADIAL_CLR + 0.06  # 5.02 mm bore (strictly below Z = 67.4 mm!)
HINGE_H = 66.00           # Stops cleanly below DECK_SEAT_Z = 68.00 -> 100% solid upper deck corners!
N_KNUCKLES = 5

# Offset-Jog Hidden Interior H_L (~26 mm down Left Wing) + Interior Corner H_R (0 outer hinges!)
HX_R, HY_R = +60.30, -10.50
Y_SEAM_R = -14.40         # Hidden cleanly behind monolithic Back-Right Corner Buttress!
HX_L, HY_L = -60.45, -27.80
Y_SEAM_L = -27.80         # Hidden behind Rear Splice Pilaster stepped-overlap `0.18 mm` reveal!
U_SEAM_L = V_EXT_CORE - Y_SEAM_L          # 31.60 mm local u along Left Wing
SEAM_G = 0.24

# Left Wing Bay Layout (local u measured forward from back outer core face y = +3.8)
BAY1_U = 46.80            # Center of Upper Comms Dish Alcove & Lower Blast Shutter #1
BAY2_U = 78.80            # Center of Upper Heat-Sink Louver & Lower Blast Shutter #2
SHUTTER_W = 20.40         # Ground-floor chamfered-octagonal bunker aperture width
SHUTTER_H = 28.80         # Ground-floor chamfered-octagonal bunker aperture height (flat-topped!)
SHUTTER_Z0 = 7.60         # Armored sill height above Z=0
SHUTTER_CH_TOP = 5.40     # Bold 45-deg brutalist top corner chamfer

# Front Brutalist Cutaway Structural Truss Support Legs (print flat on Z=0 PEI!)
TRUSS_Y_FRONT = -93.60    # Full U-shaped front-left & front-right cantilevered balcony wings!
TRUSS_THICK_Y = 9.00      # Chunky structural steel leg thickness (prints dead-flat on PEI!)
TRUSS_TOP_Z = 67.70       # 0.30 mm axial clearance under DECK_SEAT_Z = 68.00


# ==============================================================================
# C5 Crisp Planar-Faceted BattleForge Edge Chips, Pier Spalls & Armor Gouges!
# ==============================================================================
def _build_faceted_armor_crater_y(
    cx: float,
    y_surface: float,
    cz: float,
    radius_mm: float = 4.2,
    depth_mm: float = 1.65,
    outward_sign: float = +1.0,
    n_cracks: int = 2,
    crack_len_mm: float = 8.5,
    seed: int = 5101,
) -> mf.Manifold:
    """Crisp planar-faceted armor impact spall + sharp radiating V-cracks (`<= 38 deg` brow -> 0% ov52)."""
    rng = np.random.default_rng(seed)
    s = float(outward_sign)
    n_sides = 7
    angs = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + float(rng.uniform(0.0, 0.8))
    rads = radius_mm * rng.uniform(0.76, 1.16, size=n_sides)

    def _ring(sc: float, yv: float, zs: float = 0.0) -> np.ndarray:
        return np.asarray(
            [(cx + float(rv) * sc * math.cos(float(a)), yv, cz + float(rv) * sc * math.sin(float(a)) + zs) for a, rv in zip(angs, rads)],
            dtype=np.float64,
        )

    r_out = _ring(1.24, y_surface + s * 2.8, 0.35)
    r_s = _ring(1.00, y_surface, 0.0)
    r_m = _ring(0.58, y_surface - s * depth_mm * 0.48, -depth_mm * 0.22)
    r_i = _ring(0.18, y_surface - s * depth_mm, -depth_mm * 0.40)
    rings = [r_i, r_m, r_s, r_out] if s > 0 else [r_out, r_s, r_m, r_i]
    parts: List[mf.Manifold] = [loft_rings_manifold(rings, cap_start=True, cap_end=True)]

    for _ in range(max(0, int(n_cracks))):
        ang_d = float(rng.choice([45.0, 66.0, 114.0, 136.0, -48.0, -70.0, -116.0, -135.0])) + float(rng.uniform(-7.0, 7.0))
        ln = float(crack_len_mm) * float(rng.uniform(0.75, 1.15))
        cw, cd = 0.56, min(depth_mm * 0.68, 1.35)
        p_b = np.asarray([[0.0, y_surface + s * 2.2, -cw], [0.0, y_surface + s * 2.2, +cw], [0.0, y_surface - s * cd, -0.10]], dtype=np.float64)
        p_t = np.asarray([[ln, y_surface + s * 2.2, -0.10], [ln, y_surface + s * 2.2, +0.10], [ln, y_surface + s * 0.35, 0.0]], dtype=np.float64)
        w = loft_rings_manifold([p_b, p_t] if s > 0 else [p_t, p_b], cap_start=True, cap_end=True)
        w = w.translate([0.0, -y_surface, 0.0]).rotate([0.0, -ang_d, 0.0]).translate([cx, y_surface, cz])
        parts.append(w)
    return batch_union(parts)


def _build_sharp_armor_gouge_y(
    x0: float,
    z0: float,
    x1: float,
    z1: float,
    y_surface: float,
    outward_sign: float = +1.0,
    width_mm: float = 1.65,
    depth_mm: float = 1.35,
) -> mf.Manifold:
    """Razor-sharp glancing shrapnel/ricochet V-gouge across brutalist armor plate (0% noise, <= 38 deg!)."""
    s = float(outward_sign)
    dx, dz = x1 - x0, z1 - z0
    ln = math.hypot(dx, dz)
    if ln < 1.5:
        return mf.Manifold()
    ang_deg = math.degrees(math.atan2(dz, dx))
    hw = width_mm * 0.5
    p_a = np.asarray([[0.0, y_surface + s * 2.2, -0.15], [0.0, y_surface + s * 2.2, +0.15], [0.0, y_surface + s * 0.25, 0.0]], dtype=np.float64)
    p_m = np.asarray([[ln * 0.5, y_surface + s * 2.4, -hw], [ln * 0.5, y_surface + s * 2.4, +hw], [ln * 0.5, y_surface - s * depth_mm, -hw * 0.25]], dtype=np.float64)
    p_b = np.asarray([[ln, y_surface + s * 2.2, -0.15], [ln, y_surface + s * 2.2, +0.15], [ln, y_surface + s * 0.25, 0.0]], dtype=np.float64)
    g1 = loft_rings_manifold([p_a, p_m] if s > 0 else [p_m, p_a], cap_start=True, cap_end=True)
    g2 = loft_rings_manifold([p_m, p_b] if s > 0 else [p_b, p_m], cap_start=True, cap_end=True)
    return batch_union([g1, g2]).translate([0.0, -y_surface, 0.0]).rotate([0.0, -ang_deg, 0.0]).translate([x0, y_surface, z0])


def _build_faceted_parapet_chip(
    cx: float,
    y_mid: float,
    z_top: float,
    w_mm: float = 5.8,
    d_mm: float = 2.4,
    seed: int = 5120,
) -> mf.Manifold:
    """Crisp angular chiseled battle chip slicing a parapet merlon or bastion corner cleanly!"""
    rng = np.random.default_rng(seed)
    ang_z = float(rng.uniform(-26.0, 26.0))
    hw = w_mm * 0.5
    pts = ensure_ccw([(-hw, z_top + 2.8), (hw, z_top + 2.8), (hw * 0.65, z_top - d_mm * 0.72), (-hw * 0.16, z_top - d_mm), (-hw * 0.86, z_top - d_mm * 0.45)])
    return extrude_xz_profile(pts, y_mid - 8.5, y_mid + 8.5).translate([-cx, -y_mid, 0.0]).rotate([0.0, 0.0, ang_z]).translate([cx, y_mid, 0.0])


def _build_faceted_corner_spall(
    cx: float,
    cy: float,
    cz: float,
    w_xy: float = 4.6,
    h_z: float = 6.2,
    yaw_deg: float = 45.0,
) -> mf.Manifold:
    """Crisp diamond-faceted planar battle chip biting cleanly into a vertical pier/bastion edge (`<= 38 deg`!)."""
    hw = w_xy * 0.5
    hh = h_z * 0.5
    # Diamond-faceted octahedral wedge tilted so upper face slopes <= 38 deg from vertical!
    r0 = np.asarray([[-hw, -hw, -hh], [+hw, -hw, -hh], [+hw, +hw, -hh], [-hw, +hw, -hh]], dtype=np.float64)
    r1 = np.asarray([[-hw * 1.15, -hw * 0.35, -hh * 0.10], [+hw * 1.15, -hw * 0.35, -hh * 0.10],
                     [+hw * 0.80, +hw * 1.10, +hh * 0.15], [-hw * 0.80, +hw * 1.10, +hh * 0.15]], dtype=np.float64)
    r2 = np.asarray([[-hw * 0.25, -hw * 0.25, +hh], [+hw * 0.25, -hw * 0.25, +hh],
                     [+hw * 0.25, +hw * 0.25, +hh], [-hw * 0.25, +hw * 0.25, +hh]], dtype=np.float64)
    return loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True).rotate([0.0, 0.0, yaw_deg]).translate([cx, cy, cz])


# ==============================================================================
# Helper: Chamfered-Octagonal Industrial Bunker Aperture & Deeper 2-Tier Bezel
# ==============================================================================
def _octagonal_bunker_portal_2d(
    w: float,
    h: float,
    ch_top: float = SHUTTER_CH_TOP,
    ch_bot: float = 1.6,
) -> List[Tuple[float, float]]:
    """Heavy-industrial flat-topped chamfered-octagonal bunker aperture (ZERO Gothic arch!)."""
    hw = w * 0.5
    cb = min(ch_bot, hw * 0.22)
    ct = min(ch_top, hw * 0.62, h * 0.34)
    return ensure_ccw([
        (-hw + cb, 0.0), (+hw - cb, 0.0), (+hw, cb), (+hw, h - ct),
        (+hw - ct, h), (-hw + ct, h), (-hw, h - ct), (-hw, cb),
    ])


def _build_octagonal_portal_frame_y(
    u_center: float,
    z0: float,
    w: float,
    h: float,
    y_surface: float,
    outward_sign: float = +1.0,
    border_mm: float = 2.8,
    proud_mm: float = 2.65,
) -> mf.Manifold:
    """Deeper 2-Tier Stepped Chamfered-Octagonal Bunker Armor Bezel w/ 8x Ø 2.2 mm Proud Hex Bolts."""
    s = float(outward_sign)
    y_emb = y_surface - s * 1.5

    def _loft_oct_ring(bw: float, bh: float, ch_t: float, ch_b: float, y_out: float, inset_face: float) -> mf.Manifold:
        p0 = _octagonal_bunker_portal_2d(bw, bh, ch_top=ch_t, ch_bot=ch_b)
        p1 = _octagonal_bunker_portal_2d(bw - 2.0 * inset_face, bh - 2.0 * inset_face, ch_top=ch_t - 0.35, ch_bot=max(0.8, ch_b - 0.3))
        z_off = z0 - 0.5 * (bh - h)
        r_e = np.asarray([(u_center + px, y_emb, z_off + pz) for px, pz in p0], dtype=np.float64)
        r_s = np.asarray([(u_center + px, y_surface, z_off + pz) for px, pz in p0], dtype=np.float64)
        r_o = np.asarray([(u_center + px, y_out, z_off + inset_face + pz) for px, pz in p1], dtype=np.float64)
        rings = [r_e, r_s, r_o] if s > 0 else [r_o, r_s, r_e]
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    outer_collar = _loft_oct_ring(w + 2.0 * border_mm, h + 2.0 * border_mm, SHUTTER_CH_TOP + 1.4, 2.3, y_surface + s * proud_mm, 0.90)
    step_cut_poly = _octagonal_bunker_portal_2d(w + 2.2, h + 2.2, ch_top=SHUTTER_CH_TOP + 0.5, ch_bot=1.8)
    step_cut = extrude_xz_profile(step_cut_poly, y_surface + s * (proud_mm - 0.90), y_surface + s * (proud_mm + 2.5)).translate([u_center, 0.0, z0 - 1.1])
    inner_poly = _octagonal_bunker_portal_2d(w, h, ch_top=SHUTTER_CH_TOP, ch_bot=1.6)
    inner_cut = extrude_xz_profile(inner_poly, y_surface - 4.0, y_surface + 5.0).translate([u_center, 0.0, z0])
    frame = batch_diff(outer_collar, [step_cut, inner_cut])

    y_bolt = y_surface + s * (proud_mm - 0.06)
    parts: List[mf.Manifold] = [
        frame,
        beveled_y_plate(u_center - w * 0.5 - border_mm - 0.3, u_center + w * 0.5 + border_mm + 0.3, z0 - 3.2, z0 + 0.05, y_surface, proud_mm=proud_mm + 0.35, outward_sign=s, anchor_mm=1.5),
    ]
    ax = "+Y" if s > 0 else "-Y"
    bolt_pts = [
        (-w * 0.5 - 1.85, z0 + 2.2), (+w * 0.5 + 1.85, z0 + 2.2),
        (-w * 0.5 - 1.85, z0 + h * 0.36), (+w * 0.5 + 1.85, z0 + h * 0.36),
        (-w * 0.5 - 1.85, z0 + h * 0.70), (+w * 0.5 + 1.85, z0 + h * 0.70),
        (-w * 0.5 + 2.8, z0 + h + 1.45), (+w * 0.5 - 2.8, z0 + h + 1.45),
    ]
    for du, bz in bolt_pts:
        parts.append(support_free_hex_bolt(r_base=1.08, proud_mm=0.64, axis=ax, anchor_mm=1.1).translate([u_center + du, y_bolt, bz]))
    return batch_union(parts)


# ==============================================================================
# Helper: Support-Free Recessed Horizontal Heat-Sink Louver Bank (FDM-Crisp!)
# ==============================================================================
def _build_recessed_heatsink_louver_y(
    u_center: float,
    z0: float,
    z1: float,
    width_u: float,
    y_surface: float,
    outward_sign: float = +1.0,
    recess_d: float = 2.5,
    n_slats: int = 7,
    proud_bezel: float = 1.75,
    add_brow_slot: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Concept-faithful recessed horizontal heat-sink louver vent panel with proud hex bolts (0% ov52)."""
    s = float(outward_sign)
    hw = width_u * 0.5
    u0, u1 = u_center - hw, u_center + hw

    bezel = beveled_y_plate(u0 - 2.1, u1 + 2.1, z0 - 2.0, z1 + 2.0, y_surface, proud_mm=proud_bezel, outward_sign=s, anchor_mm=1.5)
    cav_main = build_beveled_wall_recess_y(
        u0 + 0.4, u1 - 0.4, z0 + 0.4, z1 - 0.2,
        y_surface=y_surface + s * proud_bezel,
        depth_mm=recess_d + proud_bezel,
        outward_sign=s,
        ch_corner=2.4,
    )
    cavs: List[mf.Manifold] = [cav_main]
    slats: List[mf.Manifold] = [bezel - cav_main]

    if add_brow_slot:
        cavs.append(
            build_beveled_wall_recess_y(
                u0 + 0.9, u1 - 0.9, z1 + 3.0, z1 + 6.6,
                y_surface=y_surface, depth_mm=2.0, outward_sign=s, ch_corner=1.0,
            )
        )
        for bx_v in np.linspace(u0 + 3.2, u1 - 3.2, 5):
            slats.append(beveled_y_plate(float(bx_v) - 0.55, float(bx_v) + 0.55, z1 + 3.2, z1 + 6.0, y_surface - s * 1.9, proud_mm=1.35, outward_sign=s, anchor_mm=0.9))

    cavity = batch_union(cavs)
    y_back = y_surface - s * recess_d
    fin_proud = recess_d + 0.90
    soffit_drop = (recess_d + proud_bezel) * 1.18
    usable_z0 = z0 + 1.3
    usable_z1 = z1 - max(2.2, soffit_drop * 0.58)
    pitch = (usable_z1 - usable_z0) / float(max(1, n_slats))
    fin_t = max(1.05, min(1.50, pitch * 0.46))

    ax = "+Y" if s > 0 else "-Y"
    for du in (-hw - 0.72, +hw + 0.72):
        for dz in (z0 - 0.65, z1 + 0.65):
            slats.append(support_free_hex_bolt(r_base=1.02, proud_mm=0.58, axis=ax, anchor_mm=1.0).translate([u_center + du, y_surface + s * (proud_bezel - 0.05), dz]))

    for i in range(n_slats):
        zb = usable_z0 + i * pitch
        if zb + fin_t + fin_proud * 0.85 > z1 - 0.6:
            break
        rise_bot = fin_proud * 1.16
        drop_top = fin_proud * 0.35
        y_emb = y_back - s * 1.2
        y_tip = y_back + s * fin_proud
        if s > 0:
            yz = [
                (y_emb, zb), (y_back, zb),
                (y_tip, zb + rise_bot), (y_tip, zb + rise_bot + fin_t),
                (y_back, zb + rise_bot + fin_t + drop_top), (y_emb, zb + rise_bot + fin_t + drop_top),
            ]
        else:
            yz = [
                (y_tip, zb + rise_bot), (y_back, zb), (y_emb, zb),
                (y_emb, zb + rise_bot + fin_t + drop_top), (y_back, zb + rise_bot + fin_t + drop_top),
                (y_tip, zb + rise_bot + fin_t),
            ]
        slats.append(extrude_yz_profile(yz, u0 + 0.3, u1 - 0.3))

    return cavity, batch_union(slats)


# ==============================================================================
# Hero Feature (C5 Deepened 45-Deg Chamfered Dish Hood + 72-Seg Parabolic Dish!)
# ==============================================================================
def _build_comms_dish_alcove_local(
    u_center: float = BAY1_U,
    z0: float = 68.5,
    z1: float = 97.8,
    width_u: float = 22.8,
    y_surface: float = V_EXT_CORE,
    outward_sign: float = +1.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    C5 UPGRADE: Deepened 45-Deg Aerospace-Chamfered Armored Dish Hood + 72-Segment Parabolic Dish!
      - Replaces the flat boxy hood top with a bold 45-deg deep-chamfered octagonal armored radar
        cupola hood (`ch_top = 4.6 mm`, deep `2.2 mm` front visor bevel!) flanked by tapered stepped
        side-cheek gussets & 6x Ø 2.2 mm proud hex bolts!
      - 72-segment parabolic dish cone, thin beveled rim, stepped concentric inner calibration ring,
        36-segment collared feed-horn w/ 12-segment tripod struts & 32-segment U-yoke trunnion drums!
    """
    s = float(outward_sign)
    hw = width_u * 0.5
    u0, u1 = u_center - hw, u_center + hw

    # 1. Deepened 45-Deg Chamfered Octagonal Armored Radar Hood Cowling!
    y_emb = y_surface - s * 1.6
    bw_h, bh_h = width_u + 5.8, (z1 - z0) + 4.8
    p_base = _octagonal_bunker_portal_2d(bw_h, bh_h, ch_top=4.8, ch_bot=2.6)
    p_front = _octagonal_bunker_portal_2d(bw_h - 3.6, bh_h - 3.6, ch_top=4.0, ch_bot=2.2)
    z_off_h = z0 - 2.4
    r_e = np.asarray([(u_center + px, y_emb, z_off_h + pz) for px, pz in p_base], dtype=np.float64)
    r_s = np.asarray([(u_center + px, y_surface, z_off_h + pz) for px, pz in p_base], dtype=np.float64)
    r_m = np.asarray([(u_center + px, y_surface + s * 1.45, z_off_h + pz) for px, pz in p_base], dtype=np.float64)
    r_f = np.asarray([(u_center + px, y_surface + s * 3.55, z_off_h + 1.8 + pz) for px, pz in p_front], dtype=np.float64)
    hood_oct = loft_rings_manifold([r_e, r_s, r_m, r_f] if s > 0 else [r_f, r_m, r_s, r_e], cap_start=True, cap_end=True)

    # Chunky lower sill ledge + tapered side cheek anchor gussets
    side_gussets: List[mf.Manifold] = [
        beveled_y_plate(u0 - 2.6, u1 + 2.6, z0 - 2.5, z0 + 0.9, y_surface, proud_mm=3.35, outward_sign=s, anchor_mm=1.6),
    ]
    for sx in (-1.0, +1.0):
        ux = u_center + sx * (hw + 1.55)
        side_gussets.append(beveled_y_plate(ux - 1.55, ux + 1.55, z0 - 2.4, z0 + 7.2, y_surface, proud_mm=3.45, outward_sign=s, anchor_mm=1.6))

    hood_all = batch_union([hood_oct, *side_gussets])
    cav_main = build_beveled_wall_recess_y(
        u0 + 0.3, u1 - 0.3, z0 + 0.6, z1 - 0.3,
        y_surface=y_surface + s * 3.65, depth_mm=6.45, outward_sign=s, ch_corner=3.4,
    )
    brow_slot = build_beveled_wall_recess_y(
        u0 + 1.0, u1 - 1.0, z1 + 3.4, z1 + 6.8,
        y_surface=y_surface, depth_mm=2.1, outward_sign=s, ch_corner=1.0,
    )
    cavity = batch_union([cav_main, brow_slot])

    y_back = y_surface - s * 2.80
    adds: List[mf.Manifold] = [hood_all - cav_main]
    for bx_v in np.linspace(u0 + 3.2, u1 - 3.2, 5):
        adds.append(beveled_y_plate(float(bx_v) - 0.55, float(bx_v) + 0.55, z1 + 3.6, z1 + 6.2, y_surface - s * 2.0, proud_mm=1.45, outward_sign=s, anchor_mm=0.9))

    ax = "+Y" if s > 0 else "-Y"
    for du in (-hw - 0.95, +hw + 0.95):
        for dz in (z0 + 1.4, 0.5 * (z0 + z1), z1 - 3.6):
            adds.append(support_free_hex_bolt(r_base=1.08, proud_mm=0.64, axis=ax, anchor_mm=1.2).translate([u_center + du, y_surface + s * 3.15, dz]))

    # 2. Articulated mechanical U-yoke pivot bracket + 32-segment circular rotary trunnion drums!
    dish_cz = 83.80
    dish_r = 8.85
    y_hub = y_surface + s * 1.30
    y_emb_b = y_back - s * 1.4

    adds.append(beveled_y_plate(u_center - 6.6, u_center + 6.6, z0 + 1.6, dish_cz + 5.6, y_back, proud_mm=2.2, outward_sign=s, anchor_mm=1.4))

    z_yoke_base = z0 + 4.8
    if s > 0:
        plinth_yz = [(y_emb_b, z0 - 0.5), (y_surface + 1.8, z0 - 0.5), (y_surface + 3.6, z_yoke_base - 1.2), (y_surface + 3.6, z_yoke_base), (y_emb_b, z_yoke_base)]
    else:
        plinth_yz = [(y_surface - 3.6, z_yoke_base - 1.2), (y_surface - 1.8, z0 - 0.5), (y_emb_b, z0 - 0.5), (y_emb_b, z_yoke_base), (y_surface - 3.6, z_yoke_base)]
    adds.append(extrude_yz_profile(plinth_yz, u_center - 5.2, u_center + 5.2))
    for du_r in (-2.4, 0.0, +2.4):
        adds.append(beveled_y_plate(u_center + du_r - 0.65, u_center + du_r + 0.65, z0 + 0.6, z_yoke_base - 0.6, y_surface + s * 2.5, proud_mm=1.15, outward_sign=s, anchor_mm=1.4))

    for sx in (-1.0, +1.0):
        u_arm = u_center + sx * 4.5
        if s > 0:
            arm_yz = [(y_emb_b, z_yoke_base - 1.0), (y_surface + 3.5, z_yoke_base - 1.0), (y_surface + 3.2, dish_cz - 2.0), (y_surface + 1.2, dish_cz + 1.0), (y_emb_b, dish_cz + 1.0)]
        else:
            arm_yz = [(y_surface - 3.5, z_yoke_base - 1.0), (y_emb_b, z_yoke_base - 1.0), (y_emb_b, dish_cz + 1.0), (y_surface - 1.2, dish_cz + 1.0), (y_surface - 3.2, dish_cz - 2.0)]
        adds.append(extrude_yz_profile(arm_yz, u_arm - 1.05, u_arm + 1.05))
        adds.append(
            support_free_hex_bolt(r_base=2.05, proud_mm=1.05, axis="+X" if sx > 0 else "-X", anchor_mm=1.4, sides=32)
            .translate([u_arm + sx * 1.0, y_surface + s * 1.8, dish_cz - 4.4])
        )
        adds.append(
            support_free_hex_bolt(r_base=0.95, proud_mm=0.55, axis="+X" if sx > 0 else "-X", anchor_mm=1.0, sides=6)
            .translate([u_arm + sx * 2.0, y_surface + s * 1.8, dish_cz - 4.4])
        )

    # 3. 72-SEGMENT Smooth Parabolic Dish Cone, Housing Ring & Concentric Step Bowl!
    n_seg = 72
    angs = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    pitch_rad = math.radians(17.0)

    def _dish_ring(t_ax: float, r_rad: float) -> np.ndarray:
        ca_a, sa_a = np.cos(angs), np.sin(angs)
        px = u_center + r_rad * ca_a
        py = y_hub + s * (t_ax * math.cos(pitch_rad) - r_rad * sa_a * math.sin(pitch_rad))
        pz = dish_cz + (t_ax * math.sin(pitch_rad) + r_rad * sa_a * math.cos(pitch_rad))
        return np.stack([px, py, pz], axis=-1).astype(np.float64)

    dish_outer = loft_rings_manifold(
        [
            _dish_ring(-2.4, 3.80), _dish_ring(-1.1, 5.15), _dish_ring(+0.3, 6.65),
            _dish_ring(+1.8, 7.95), _dish_ring(+3.4, dish_r), _dish_ring(+3.85, dish_r),
            _dish_ring(+4.20, dish_r - 0.38),
        ],
        cap_start=True, cap_end=True,
    )
    bowl_cut = loft_rings_manifold(
        [
            _dish_ring(-0.45, 1.35), _dish_ring(+0.15, 2.90), _dish_ring(+0.75, 4.35),
            _dish_ring(+1.15, 5.18), _dish_ring(+1.55, 5.62), _dish_ring(+2.45, 6.85),
            _dish_ring(+3.40, 7.55), _dish_ring(+4.15, dish_r - 0.92), _dish_ring(+6.40, dish_r - 0.18),
        ],
        cap_start=True, cap_end=True,
    )
    neck_rings = [
        np.asarray([[u_center - 3.2, y_back - s * 1.0, z_yoke_base - 0.8], [u_center + 3.2, y_back - s * 1.0, z_yoke_base - 0.8],
                    [u_center + 3.0, y_surface + s * 3.5, z_yoke_base - 0.8], [u_center - 3.0, y_surface + s * 3.5, z_yoke_base - 0.8]], dtype=np.float64),
        np.asarray([[u_center - 4.4, y_back - s * 1.0, dish_cz - 5.2], [u_center + 4.4, y_back - s * 1.0, dish_cz - 5.2],
                    [u_center + 3.6, y_hub + s * 5.2, dish_cz - 5.2], [u_center - 3.6, y_hub + s * 5.2, dish_cz - 5.2]], dtype=np.float64),
        np.asarray([[u_center - 3.8, y_back - s * 1.0, dish_cz - 1.5], [u_center + 3.8, y_back - s * 1.0, dish_cz - 1.5],
                    [u_center + 2.6, y_hub + s * 2.2, dish_cz - 1.5], [u_center - 2.6, y_hub + s * 2.2, dish_cz - 1.5]], dtype=np.float64),
    ]
    dish_neck = loft_rings_manifold(neck_rings, cap_start=True, cap_end=True)
    dish_body = batch_union([dish_outer, dish_neck]) - bowl_cut

    # 36-Segment Smooth Multi-Collared Central Feed-Horn Emitter + 12-Segment Tripod Struts!
    fh_pitch = math.radians(28.0)
    fh_angs = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    fh_rings = []
    for t_f, r_f in (
        (-0.8, 2.20), (+0.4, 2.00), (+0.8, 1.35), (+1.4, 1.35), (+1.7, 0.88),
        (+4.2, 0.88), (+4.6, 1.48), (+5.4, 1.48), (+5.9, 1.15), (+6.3, 0.65),
    ):
        px = u_center + r_f * np.cos(fh_angs)
        py = y_hub + s * (t_f * math.cos(fh_pitch) - r_f * np.sin(fh_angs) * math.sin(fh_pitch))
        pz = dish_cz + (t_f * math.sin(fh_pitch) + r_f * np.sin(fh_angs) * math.cos(fh_pitch))
        fh_rings.append(np.stack([px, py, pz], axis=-1).astype(np.float64))
    feedhorn = loft_rings_manifold(fh_rings, cap_start=True, cap_end=True)

    tip_y = y_hub + s * (4.6 * math.cos(fh_pitch))
    tip_z = dish_cz + (4.6 * math.sin(fh_pitch))
    struts: List[mf.Manifold] = []
    for a_deg in (-90.0, -35.0, -145.0):
        ar = math.radians(a_deg)
        ax_p = u_center + 5.6 * math.cos(ar)
        ay_p = y_hub + s * (1.35 * math.cos(pitch_rad) - 5.6 * math.sin(ar) * math.sin(pitch_rad))
        az_p = dish_cz + (1.35 * math.sin(pitch_rad) + 5.6 * math.sin(ar) * math.cos(pitch_rad))
        p0 = np.asarray([ax_p, ay_p, az_p], dtype=np.float64)
        p1 = np.asarray([u_center, tip_y, tip_z], dtype=np.float64)
        dv = p1 - p0
        L = float(np.linalg.norm(dv))
        if L > 1.0:
            u_dir = dv / L
            ref = np.asarray([1.0, 0.0, 0.0]) if abs(u_dir[0]) < 0.85 else np.asarray([0.0, 1.0, 0.0])
            e1 = np.cross(u_dir, ref)
            e1 /= max(1e-9, float(np.linalg.norm(e1)))
            e2 = np.cross(u_dir, e1)
            r_st = 0.60
            s_angs = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
            r0 = np.asarray([p0 - 0.4 * u_dir + r_st * (math.cos(a) * e1 + math.sin(a) * e2) for a in s_angs], dtype=np.float64)
            r1 = np.asarray([p1 + r_st * 0.85 * (math.cos(a) * e1 + math.sin(a) * e2) for a in s_angs], dtype=np.float64)
            struts.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))

    adds.extend([dish_body, feedhorn, *struts])
    return cavity, batch_union(adds)


# ==============================================================================
# Custom Print-Flat Flat-Topped Octagonal Armored Louvered Blast Shutter!
# ==============================================================================
def _build_louvered_blast_shutter(
    opening_w: float = SHUTTER_W,
    opening_h: float = SHUTTER_H,
    plug_depth: float = 5.0,
    clearance_mm: float = 0.42,
    n_slats: int = 8,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Print-flat chamfered-octagonal 8-slat armored louvered blast shutter (`ov52 ~ 0%`, `islands = 1`)."""
    pw = opening_w - 2.0 * clearance_mm
    ph = opening_h - 2.0 * clearance_mm
    pd = float(plug_depth)
    poly = _octagonal_bunker_portal_2d(pw, ph, ch_top=SHUTTER_CH_TOP, ch_bot=1.5)
    body = mf.Manifold.extrude(mf.CrossSection([poly]), pd)

    adds: List[mf.Manifold] = []
    grooves: List[mf.Manifold] = []
    thru_cuts: List[mf.Manifold] = []

    hw = pw * 0.5
    adds.append(chamfered_z_prism(pw - 1.4, 2.8, 1.40, ch_xy=0.35, ch_top=0.35).translate([0.0, 2.0, pd - 0.50]))
    adds.append(chamfered_z_prism(pw - 2.0 * SHUTTER_CH_TOP + 1.0, 2.8, 1.40, ch_xy=0.35, ch_top=0.35).translate([0.0, ph - 2.0, pd - 0.50]))
    for sx in (-1.0, +1.0):
        adds.append(chamfered_z_prism(2.0, ph - SHUTTER_CH_TOP - 1.6, 1.30, ch_xy=0.25, ch_top=0.30).translate([sx * (hw - 1.35), 0.5 * (ph - SHUTTER_CH_TOP) + 0.6, pd - 0.50]))
    for bx in (-hw + 3.2, +hw - 3.2):
        adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.44, axis="+Z", anchor_mm=0.85).translate([bx, 2.0, pd + 0.85]))

    y_lo, y_hi = 4.0, ph - 3.8
    step = (y_hi - y_lo) / float(n_slats)
    v_seam = [(-0.42, 0.46), (0.0, -0.66), (0.42, 0.46)]
    for i in range(n_slats):
        ya = y_lo + i * step
        yc = ya + 0.5 * step
        top_cut = max(0.0, (yc + step * 0.3) - (ph - SHUTTER_CH_TOP))
        slat_w = max(6.4, (pw - 4.4) - 2.0 * top_cut)
        grooves.append(extrude_yz_profile(v_seam, -slat_w * 0.5 - 0.4, slat_w * 0.5 + 0.4).translate([0.0, ya, pd]))
        adds.append(
            chamfered_z_prism(slat_w, max(1.15, step * 0.72), 1.32, ch_xy=0.24, ch_top=0.36).translate([0.0, yc + 0.06, pd - 0.48])
        )
    grooves.append(extrude_yz_profile(v_seam, -4.4, 4.4).translate([0.0, y_hi, pd]))

    thru_cuts.append(box_xyz(-3.2, +3.2, -0.5, 2.1, pd - 0.45, pd + 2.5))
    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.55)
        thru_cuts.append(box_xyz(kx - 0.42, kx + 0.42, 4.6, 16.5, -0.5, pd + 2.5))

    clip_m = mf.Manifold.extrude(mf.CrossSection([poly]), pd + 3.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_diff(body, grooves)
    flat_m = batch_union([flat_m, batch_union(adds) ^ clip_m])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# Front Brutalist Structural Truss Support Legs (28.4 mm Left + 41.2 mm Right!)
# ==============================================================================
def _build_front_truss_leg(
    span_x: float,
    height_z: float = TRUSS_TOP_Z,
    thick_y: float = TRUSS_THICK_Y,
    is_double_gantry: bool = False,
    mirror_x: bool = False,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Concept-faithful `9.0 mm`-thick print-flat brutalist structural truss legs w/ flared plinth shoes."""
    w = float(span_x)
    h = float(height_z)
    t = float(thick_y)

    if not is_double_gantry:
        outer = ensure_ccw([
            (0.0, 0.0), (14.8, 0.0), (14.8, 8.8), (11.2, 14.2),
            (11.2, 29.5), (w, 53.0), (w, h - 0.8), (w - 0.8, h),
            (0.8, h), (0.0, h - 0.8),
        ])
        cut_tri = ensure_ccw([(7.8, 37.8), (w - 5.4, 56.8), (7.8, 56.8)])
        cs = mf.CrossSection([outer]) - mf.CrossSection([cut_tri])
        boss_x = w * 0.56
    else:
        outer = ensure_ccw([
            (0.0, 0.0), (w, 0.0), (w, 8.8), (w - 3.4, 14.2),
            (w - 3.4, h - 0.8), (w - 4.2, h), (0.8, h), (0.0, h - 0.8),
        ])
        cut_portal = ensure_ccw([
            (13.8, -1.0), (w - 14.2, -1.0),
            (w - 14.2, 8.5), (w - 11.4, 13.8),
            (w - 11.4, 44.0), (w - 17.6, 52.4),
            (18.8, 52.4), (11.2, 42.6),
            (11.2, 13.8), (13.8, 8.5),
        ])
        cut_gusset = ensure_ccw([(2.8, 52.0), (9.2, 52.0), (14.6, 57.4), (14.6, 62.4), (2.8, 62.4)])
        cs = mf.CrossSection([outer]) - mf.CrossSection([cut_portal]) - mf.CrossSection([cut_gusset])
        boss_x = w * 0.50

    base = mf.Manifold.extrude(cs, t - 0.65)
    top_bv = mf.Manifold.extrude(cs.offset(-0.65), 0.70).translate([0.0, 0.0, t - 0.70])
    frame = batch_union([base, top_bv])

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    cuts.append(box_xyz(2.6, 8.2, 14.5, 47.5, t - 1.95, t + 1.0))
    if is_double_gantry:
        cuts.append(box_xyz(w - 9.2, w - 5.0, 14.5, 47.5, t - 1.95, t + 1.0))
        cuts.append(box_xyz(17.5, w - 10.6, 56.4, h - 3.0, t - 1.85, t + 1.0))
    else:
        cuts.append(box_xyz(9.0, w - 3.2, 59.8, h - 2.6, t - 1.75, t + 1.0))

    adds.append(chamfered_z_prism(13.6, 7.8, 1.45, ch_xy=0.75, ch_top=0.45).translate([7.0, 4.3, t - 0.20]))
    adds.append(chamfered_z_prism(10.8, 3.8, 1.30, ch_xy=0.45, ch_top=0.38).translate([5.6, 13.2, t - 0.20]))
    adds.append(chamfered_z_prism(10.8, 3.8, 1.30, ch_xy=0.45, ch_top=0.38).translate([5.6, 31.5, t - 0.20]))
    for bx_n in (3.0, 8.0):
        adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.46, axis="+Z", anchor_mm=0.85).translate([bx_n, 13.2, t + 1.05]))
        adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.46, axis="+Z", anchor_mm=0.85).translate([bx_n, 31.5, t + 1.05]))
    if is_double_gantry:
        adds.append(chamfered_z_prism(13.0, 7.8, 1.45, ch_xy=0.75, ch_top=0.45).translate([w - 6.8, 4.3, t - 0.20]))
        adds.append(chamfered_z_prism(10.0, 3.8, 1.30, ch_xy=0.45, ch_top=0.38).translate([w - 7.0, 13.2, t - 0.20]))
        adds.append(chamfered_z_prism(10.0, 3.8, 1.30, ch_xy=0.45, ch_top=0.38).translate([w - 7.0, 31.5, t - 0.20]))
        for bx_n in (w - 9.0, w - 5.0):
            adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.46, axis="+Z", anchor_mm=0.85).translate([bx_n, 13.2, t + 1.05]))
            adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.46, axis="+Z", anchor_mm=0.85).translate([bx_n, 31.5, t + 1.05]))

    tenon_pts = ensure_ccw([
        (boss_x - 4.2, h - 0.6), (boss_x + 4.2, h - 0.6),
        (boss_x + 3.0, h + 2.4), (boss_x - 3.0, h + 2.4),
    ])
    tenon_flat = mf.Manifold.extrude(mf.CrossSection([tenon_pts]), 3.2)

    clip_m = mf.Manifold.extrude(cs, t + 3.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_diff(frame, cuts)
    flat_m = batch_union([flat_m, batch_union(adds) ^ clip_m, tenon_flat])
    if mirror_x:
        flat_m = flat_m.mirror([1.0, 0.0, 0.0])
    flat_m = keep_main_island(clamp_z0_flat(flat_m))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, t, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# C5 UPGRADE: Bold Chamfered Corner Buttress w/ 4 Stepped Horizontal Collar Bands!
# ==============================================================================
def _build_corner_bastion_tower(cx: float, cy: float, ext_sx: float, ext_sy: float, add_chips: bool = True) -> mf.Manifold:
    """
    C5 Sculpted Far-Left & Back-Right Chamfered Corner Buttress (`Z = 0 .. 119.5 mm`):
      - 4 crisp stepped horizontal armor collar bands (`Z = 0..20`, `51..62`, `96..103`, `107..119.5`),
        deep shadow tier grooves, proud Ø 2.0 mm hex bolts on outer collar flanks, AND crisp
        faceted edge spalls on lower pier corners & crown rim!
    """
    main_shaft = chamfered_z_prism(22.2, 22.2, WALL_H + 1.8, ch_xy=6.8, ch_top=1.3)
    plinth_bot = chamfered_z_prism(24.8, 24.8, 13.5, ch_xy=7.6, ch_top=2.0)
    plinth_mid = chamfered_z_prism(23.6, 23.6, 21.5, ch_xy=7.2, ch_top=2.1)
    # 4 crisp stepped horizontal armor collar bands wrapping the chamfered corner buttress!
    collar_low = chamfered_z_prism(23.4, 23.4, 5.2, ch_xy=7.1, ch_bot=1.2, ch_top=1.1).translate([0.0, 0.0, 29.0])
    mid_collar = chamfered_z_prism(23.6, 23.6, 10.2, ch_xy=7.2, ch_bot=1.5, ch_top=1.5).translate([0.0, 0.0, 51.4])
    upper_collar = chamfered_z_prism(23.6, 23.6, 7.6, ch_xy=7.2, ch_bot=1.4, ch_top=1.3).translate([0.0, 0.0, 95.8])
    cap_block = chamfered_z_prism(23.2, 23.2, COL_H - 106.5, ch_xy=7.2, ch_bot=1.4, ch_top=3.5).translate([0.0, 0.0, 106.5])
    parts: List[mf.Manifold] = [main_shaft, plinth_bot, plinth_mid, collar_low, mid_collar, upper_collar, cap_block]
    tower = batch_union(parts).translate([cx, cy, 0.0])

    # Proud Ø 2.0 mm hex bolts along the stepped collar outer flanks (visible in Panels 1, 5 & 6!)
    ax_x = "-X" if ext_sx < 0 else "+X"
    bolts: List[mf.Manifold] = []
    for bz in (31.6, 56.5, 99.6, 111.5):
        bolts.append(support_free_hex_bolt(r_base=0.98, proud_mm=0.56, axis=ax_x, anchor_mm=1.2).translate([cx + ext_sx * 11.75, cy - 3.6, bz]))
        bolts.append(support_free_hex_bolt(r_base=0.98, proud_mm=0.56, axis="+Y", anchor_mm=1.2).translate([cx - ext_sx * 3.6, cy + 11.75, bz]))
    tower = batch_union([tower, *bolts])

    # Crisp horizontal architectural panel shadow grooves
    g_cuts: List[mf.Manifold] = []
    for gz in (39.5, 76.5, 89.5):
        ring_out = chamfered_z_prism(28.0, 28.0, 1.25, ch_xy=8.0).translate([cx, cy, gz - 0.62])
        ring_in = chamfered_z_prism(20.0, 20.0, 2.4, ch_xy=6.0).translate([cx, cy, gz - 1.2])
        g_cuts.append(ring_out - ring_in)

    if add_chips:
        # Crisp faceted corner spalls on crown rim & lower pier corner (visible in Panels 1, 5 & 6!)
        g_cuts.append(_build_faceted_parapet_chip(cx + ext_sx * 6.5, cy + ext_sy * 4.5, COL_H - 1.0, w_mm=6.2, d_mm=2.5, seed=5201 if ext_sx < 0 else 5202))
        g_cuts.append(_build_faceted_corner_spall(cx + ext_sx * 10.6, cy - 8.2, 23.5, w_xy=4.8, h_z=6.8, yaw_deg=45.0 if ext_sx < 0 else -45.0))
        g_cuts.append(_build_faceted_corner_spall(cx + ext_sx * 9.8, cy + 8.6, 68.5 if ext_sx < 0 else 82.0, w_xy=4.4, h_z=6.2, yaw_deg=-45.0 if ext_sx < 0 else 45.0))

    tower = batch_diff(tower, g_cuts)
    x_lo = -HW_CORE - 4.8 if ext_sx < 0 else (HW_CORE - 8.4)
    x_hi = -(HW_CORE - 8.4) if ext_sx < 0 else (HW_CORE + 4.8)
    y_lo = -13.8
    y_hi = V_EXT_CORE + 4.6
    tower = tower ^ box_xyz(x_lo, x_hi, y_lo, y_hi, 0.0, COL_H + 1.0)
    return tower


# ==============================================================================
# C5 UPGRADE: Unmistakably Bold 6.4 mm Cantilevered Upper Interior Cornice Shelf!
# ==============================================================================
def _build_interior_comms_zone_trim(
    u0: float,
    u1: float,
    pilaster_us: Sequence[float],
    locker_bays: Sequence[Tuple[float, float]],
    console_back_bays: Sequence[Tuple[float, float]],
    vent_skirting_us: Sequence[float],
    shelf_breaks: Sequence[Tuple[float, float]] = (),
    y_int_core: float = V_INT_CORE,
    wall_h: float = WALL_H,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    C5 UPGRADE: Concept-Exact Cantilevered Upper Interior Equipment Shelf / Cable-Tray Ledge!
      - Steps the ENTIRE upper interior bay zone (`Z = 76.4 .. 96.2 mm`) cleanly back to `v = -0.20 mm`
        and upper parapet wall (`Z = 100.0 .. 115.6 mm`) back to `v = +0.40 mm`, with upper pilasters
        proud at `v = -2.20 mm`, while the continuous cantilevered equipment shelf (`Z = 96.0 .. 100.0`)
        projects ALL THE WAY INWARD to `V_INT_SHELF = -6.00 mm`!!
      - True visual shelf geometry:
          * **`6.40 mm`** bright horizontal top cable-tray ledge (`16 mm` of tall stepped parapet above!)
          * **`5.80 mm`** deep dramatic underside shadow overhang directly above BOTH comms consoles!
          * **`3.80 mm`** bold horizontal overhang PAST EVERY vertical interior pilaster!
      - Supported by chunky `3.8 mm`-wide, `9.5 mm`-tall 40-deg industrial under-brackets directly
        beneath the shelf at EVERY pilaster bay (and right above the rear comms consoles)!
    """
    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    # 1. Step upper interior wall back to `v = -0.20 mm` (`Z = 76.6..96.2`) & upper parapet to `v = +0.40 mm` (`Z = 100..wall_h`)!
    cuts.append(box_xyz(u0 + 0.5, u1 - 0.5, y_int_core - 2.6, -0.20, 76.6, 96.4))
    cuts.append(box_xyz(u0 + 0.5, u1 - 0.5, y_int_core - 2.6, +0.40, 100.0, wall_h + 2.0))

    # 2. Continuous Bold Cantilevered Equipment Shelf / Cable-Tray Ledge (`Z = 96.0 .. 100.0 mm`, `y = -6.00 mm`!)
    #    38-deg sloped underside bevel on outer lip -> 0% overhang, dramatic `5.80 mm` dark shadow beneath!
    shelf_yz = [
        (+0.60, 96.0),
        (-2.20, 96.0),
        (V_INT_SHELF, 98.8),        # 36.5-deg sloped underside -> 0% overhang!
        (V_INT_SHELF, 100.0),
        (+0.60, 100.0),
    ]
    spans: List[Tuple[float, float]] = [(u0 + 0.5, u1 - 0.5)]
    for ba, bb in shelf_breaks:
        next_spans: List[Tuple[float, float]] = []
        for sa, sb in spans:
            if bb <= sa or ba >= sb:
                next_spans.append((sa, sb))
            else:
                if sa < ba:
                    next_spans.append((sa, ba))
                if bb < sb:
                    next_spans.append((bb, sb))
        spans = next_spans
    for sa, sb in spans:
        if sb - sa > 1.5:
            adds.append(extrude_yz_profile(shelf_yz, sa, sb))
            # Crisp raised front cable-tray retaining rail along outer top edge of shelf!
            adds.append(box_xyz(sa, sb, V_INT_SHELF, V_INT_SHELF + 1.15, 99.7, 100.95))

    # Continuous deck-top armored skirting plinth rail (`Z = 76.2 .. 79.4 mm`, stepping cleanly to `-2.6 mm`)
    adds.append(beveled_y_plate(u0 + 0.5, u1 - 0.5, 76.2, 79.4, -0.20, proud_mm=2.40, outward_sign=-1.0, anchor_mm=1.6))

    # 3. Recessed Data/Conduit Details Behind Consoles (`v = -0.20 mm`) & Locker Bays!
    for cx0, cx1 in console_back_bays:
        if cx1 - cx0 < 8.0:
            continue
        for dx_c in (cx0 + 3.4, 0.5 * (cx0 + cx1), cx1 - 3.4):
            adds.append(beveled_y_plate(dx_c - 0.85, dx_c + 0.85, 79.0, 95.8, -0.20, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.0))
        adds.append(beveled_y_plate(cx0 + 2.0, cx1 - 2.0, 92.2, 94.4, -0.20, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.0))

    for bx0, bx1 in locker_bays:
        if bx1 - bx0 < 8.0:
            continue
        bc = 0.5 * (bx0 + bx1)
        adds.append(beveled_y_plate(bx0 + 2.4, bx0 + 4.1, 79.0, 95.8, -0.20, proud_mm=1.55, outward_sign=-1.0, anchor_mm=1.0))
        adds.append(beveled_y_plate(bx1 - 4.1, bx1 - 2.4, 79.0, 95.8, -0.20, proud_mm=1.55, outward_sign=-1.0, anchor_mm=1.0))
        # Wall-mounted tactical intercom / locker housing plaque
        adds.append(beveled_y_plate(bc - 3.2, bc + 3.2, 83.2, 91.6, -0.20, proud_mm=2.15, outward_sign=-1.0, anchor_mm=1.0))
        adds.append(beveled_y_plate(bx0 + 1.8, bx1 - 1.8, 92.2, 94.2, -0.20, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.0))

    # 4. Vertical Interior Pilasters + Bold `9.5 mm`-Tall Cantilevered Under-Brackets + Parapet Clamps!
    for pu in pilaster_us:
        # Sub-deck lower structural pilaster (`Z = 0..76.4`, stays `<= -4.60` so folded corbel clears by `1.35 mm`!)
        adds.append(beveled_y_plate(pu - 2.6, pu + 2.6, 0.0, 76.6, y_int_core, proud_mm=0.80, outward_sign=-1.0, anchor_mm=1.6))
        # Upper bay interior pilaster (`Z = 76.2..96.4`, stands `2.0 mm` proud of `-0.20` bay wall -> `v = -2.20`!)
        adds.append(beveled_y_plate(pu - 2.6, pu + 2.6, 76.2, 96.4, -0.20, proud_mm=2.00, outward_sign=-1.0, anchor_mm=1.6))
        # BOLD `9.5 mm`-TALL 40-DEG CANTILEVERED SHELF UNDER-BRACKET (`v = -0.2 -> -5.95`, `Z = 87.2 .. 98.8`)!
        rib_yz = [
            (+0.40, 87.2),
            (-2.00, 87.2),
            (V_INT_SHELF + 0.08, 96.4),
            (V_INT_SHELF + 0.08, 99.0),
            (+0.40, 99.0),
        ]
        adds.append(extrude_yz_profile(rib_yz, pu - 1.90, pu + 1.90))
        # Bold stepped upper parapet buttress clamp rising ABOVE the `6.4 mm` shelf ledge (`Z = 99.6..wall_h+0.4`)!
        adds.append(beveled_y_plate(pu - 3.0, pu + 3.0, 99.6, wall_h + 0.4, +0.40, proud_mm=2.85, outward_sign=-1.0, anchor_mm=1.5))
        fin_yz = [
            (+0.40, 99.6),
            (V_INT_SHELF + 0.45, 99.6),
            (V_INT_SHELF + 0.45, 102.2),
            (-2.20, 109.2),
            (+0.40, 109.2),
        ]
        adds.append(extrude_yz_profile(fin_yz, pu - 1.55, pu + 1.55))

    # 5. Lower Louvered Deck-Skirting Vent Plinths (`Z = 76.4 .. 84.8 mm`, proud to `-2.8 mm`) & Sub-Deck Rails
    for vu in vent_skirting_us:
        adds.append(beveled_y_plate(vu - 3.9, vu + 3.9, 76.4, 84.8, -0.20, proud_mm=2.60, outward_sign=-1.0, anchor_mm=1.4))
        for vz in (78.2, 80.3, 82.4):
            cuts.append(extrude_yz_profile([(-0.44, 0.30), (0.0, -0.58), (0.44, 0.30)], vu - 2.9, vu + 2.9).translate([0.0, -2.75, vz]))

    adds.append(beveled_y_plate(u0 + 1.5, u1 - 1.5, 44.5, 48.0, y_int_core, proud_mm=0.80, outward_sign=-1.0, anchor_mm=1.4))
    adds.append(beveled_y_plate(u0 + 1.5, u1 - 1.5, 0.0, 7.2, y_int_core, proud_mm=0.85, outward_sign=-1.0, anchor_mm=1.4))

    return batch_union(cuts), batch_union(adds)


def _build_chamfered_inner_corner_panel(is_right: bool) -> mf.Manifold:
    """C5 45-deg Chamfered Inner Corner Armor Panel + Mitered 6.4 mm Overhead Shelf (`Z = 96..100 mm`)!"""
    sx = +1.0 if is_right else -1.0
    # Deck chamfer plane: x_side=59.15, y_back=-6.55, ch_back=8.40 -> sx*x + y <= 44.20!
    # Put inner corner shelf face cleanly at `sx*x + y = +45.10` (+0.90 mm clear of deck)!
    c_in = 45.10
    y_min = -13.80
    y_max = -2.20

    def _corner_poly(c_plane: float) -> List[Tuple[float, float]]:
        return ensure_ccw([
            (sx * (c_plane - y_max), y_max),
            (sx * 63.0, y_max),
            (sx * 63.0, y_min),
            (sx * (c_plane - y_min), y_min),
        ])

    # Recessed lower corner bulkhead (`Z = 68.5..96.2`, deep back so mitered overhead shelf overhangs boldly!)
    p_wall = mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in + 4.4)]), 96.4 - 68.5).translate([0.0, 0.0, 68.5])
    p_dado1 = mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in + 2.2)]), 3.4).translate([0.0, 0.0, 76.2])
    p_dado2 = mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in + 2.8)]), 2.4).translate([0.0, 0.0, 84.5])
    # Bold 45-deg Mitered Overhead Corner Shelf (`Z = 96.0 .. 100.0`, 38-deg stepped underside -> 0% overhang!)
    shelf_steps = [
        mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in + 3.6 * (1.0 - k / 6.0))]), 0.58).translate([0.0, 0.0, 96.0 + k * 0.45])
        for k in range(7)
    ]
    p_shelf_top = mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in)]), 1.4).translate([0.0, 0.0, 98.7])
    p_upper = mf.Manifold.extrude(mf.CrossSection([_corner_poly(c_in + 5.8)]), WALL_H - 100.0).translate([0.0, 0.0, 100.0])
    return batch_union([p_wall, p_dado1, p_dado2, *shelf_steps, p_shelf_top, p_upper])


# ==============================================================================
# C5 UPGRADE: Refined Multi-Stepped Interior Comms Control Consoles (Non-Blocky!)
# ==============================================================================
def _build_angled_comms_console_on_deck(
    width_mm: float = 17.6,
    depth_mm: float = 8.8,
    height_mm: float = 17.8,
) -> mf.Manifold:
    """
    C5 UPGRADE: Refined Sculpted Tactical Comms Control Console (replaces blocky wedge!):
      - Recessed narrow toe-kick base plinth (`Z = 0..2.2 mm`) + forward-cantilevered lower cabinet
        (`40 deg` beveled underside, recessed service hatch + horizontal cooling louver grille).
      - Stepped protruding angled keyboard/control desk shelf (`Z = 8.0..10.6 mm`) w/ recessed
        keypad bezel tray, tactile button rows, and angled rotary frequency dial!
      - Stepped-back upper dual-CRT monitor housing (`Z = 10.6..17.8 mm`) w/ proud dual-screen
        bezel frame, deeply recessed CRT screens, armored glare-visor hood, and sculpted stepped
        side equipment housing pods w/ side vents on both flanks!
    """
    hw = width_mm * 0.5
    d = float(depth_mm)
    h = float(height_mm)
    z_desk = 8.4

    # 1. Stepped multi-tier main console profile in YZ (recessed toe-kick -> cabinet -> keyboard step -> recessed screen hood!)
    body_yz = [
        (0.0, 0.0),
        (-d + 1.4, 0.0),          # Recessed toe-kick base plinth
        (-d + 1.4, 1.8),
        (-d, 3.4),                # 40-deg forward flare to lower cabinet
        (-d, z_desk - 0.8),
        (-d - 0.85, z_desk + 0.2),# Crisp stepped protruding keyboard control shelf lip!
        (-d - 0.85, z_desk + 1.4),
        (-d + 1.6, z_desk + 2.8), # Step back into recessed CRT screen bezel!
        (-d * 0.36, h - 1.2),     # 32-deg sloped dual-CRT monitor face
        (-d * 0.36 - 0.9, h - 0.4),# Top armored anti-glare visor hood lip!
        (-d * 0.36 - 0.9, h + 0.3),
        (0.0, h + 0.3),
    ]
    adds: List[mf.Manifold] = [extrude_yz_profile(body_yz, -hw + 1.2, +hw - 1.2)]
    cuts: List[mf.Manifold] = []

    # 2. Sculpted Stepped Side Equipment Housing Pods flanking both sides (breaks up boxy silhouette!)
    for sx in (-1.0, +1.0):
        pod_x0 = sx * (hw - 1.4) - 0.95
        pod_x1 = sx * (hw - 1.4) + 0.95
        pod_yz = [
            (0.0, 0.0),
            (-d + 0.4, 0.0),
            (-d + 0.4, z_desk + 1.8),
            (-d * 0.45, h - 2.0),
            (0.0, h - 2.0),
        ]
        adds.append(extrude_yz_profile(pod_yz, pod_x0, pod_x1))
        # Outer stepped side conduit housing cap on each flank pod
        cap_yz = [(-0.8, 2.2), (-d + 2.2, 2.2), (-d + 2.2, z_desk + 0.6), (-d * 0.55, h - 4.2), (-0.8, h - 4.2)]
        adds.append(extrude_yz_profile(cap_yz, pod_x0 + (0.45 if sx > 0 else -0.45), pod_x1 + (0.45 if sx > 0 else -0.45)))

    # 3. Crisp Raised Dual-CRT Monitor Bezel Step + Deeply Recessed Twin Tactical Screens!
    dy_s = (-d * 0.36) - (-d + 1.6)
    dz_s = (h - 1.2) - (z_desk + 2.8)
    slope_ang = math.degrees(math.atan2(dy_s, dz_s))
    y_mid_s = 0.5 * ((-d + 1.6) + (-d * 0.36))
    z_mid_s = 0.5 * ((z_desk + 2.8) + (h - 1.2))
    # Proud stepped monitor bezel collar framing BOTH screens
    bezel_m = chamfered_z_prism(width_mm - 3.6, 5.2, 0.95, ch_xy=0.35, ch_top=0.25)
    bezel_m = bezel_m.rotate([90.0 - slope_ang, 0.0, 0.0]).translate([0.0, y_mid_s - 0.10, z_mid_s])
    adds.append(bezel_m)
    for sx_c, sw_c, sh_c in ((-2.6, 5.8, 3.8), (+3.6, 3.8, 3.8)):
        scr = box_xyz(-sw_c * 0.5, sw_c * 0.5, -2.0, +2.0, -sh_c * 0.5, sh_c * 0.5)
        scr = scr.rotate([-slope_ang, 0.0, 0.0]).translate([sx_c, y_mid_s + 0.45, z_mid_s])
        cuts.append(scr)

    # 4. Crisp Stepped Keyboard/Control Desk Buttons + Rotary Frequency Dial!
    for kx in np.linspace(-hw + 3.0, +hw - 5.2, 5):
        btn = chamfered_z_prism(1.25, 1.45, 0.80, ch_xy=0.20, ch_top=0.20)
        btn = btn.rotate([32.0, 0.0, 0.0]).translate([float(kx), -d + 0.15, z_desk + 1.85])
        adds.append(btn)
    # Rotary comms frequency dial cylinder on right side of keyboard step
    dial = mf.Manifold.cylinder(1.15, 1.15, 0.95, 16).rotate([32.0, 0.0, 0.0]).translate([+hw - 3.3, -d + 0.25, z_desk + 1.85])
    adds.append(dial)

    # 5. Lower Cabinet Recessed Service Hatch + Horizontal Louver Grille + Corner Bolts!
    adds.append(beveled_y_plate(-hw + 2.6, +hw - 6.0, 3.2, z_desk - 1.2, -d, proud_mm=0.70, outward_sign=-1.0, anchor_mm=1.2))
    for vz in np.linspace(3.4, z_desk - 1.6, 4):
        adds.append(beveled_y_plate(+hw - 5.2, +hw - 2.4, float(vz) - 0.38, float(vz) + 0.38, -d, proud_mm=0.75, outward_sign=-1.0, anchor_mm=1.0))

    return batch_diff(batch_union(adds), cuts)


# ==============================================================================
# Build Individual Brutalist Sci-Fi Wall Panels (BattleForge v5 + Crisp Faceted Chips!)
# ==============================================================================
def _build_steplined_wall_core(
    u0: float,
    u1: float,
    notch_spans: Sequence[Tuple[float, float]],
    wall_h: float = WALL_H,
    notch_drop: float = 6.2,
    merlon_cap_proud: float = 1.25,
) -> mf.Manifold:
    """Base 7.6 mm armored core slab with deepened 6.2 mm stepped & beveled battlement merlons!"""
    core = box_xyz(u0, u1, V_INT_CORE, V_EXT_CORE, 0.0, wall_h)
    cuts: List[mf.Manifold] = []
    caps: List[mf.Manifold] = []
    for a, b in notch_spans:
        if b - a <= 4.0:
            continue
        ch = min(5.0, (b - a) * 0.25)
        pts = ensure_ccw([
            (a, wall_h + 2.5), (b, wall_h + 2.5),
            (b - ch, wall_h - notch_drop), (a + ch, wall_h - notch_drop),
        ])
        cuts.append(extrude_xz_profile(pts, V_INT_CORE - 3.0, V_EXT_CORE + 3.0))
        if (b - ch) - (a + ch) > 4.0:
            caps.append(
                beveled_y_plate(a + ch - 0.4, b - ch + 0.4, wall_h - notch_drop - 2.6, wall_h - notch_drop + 0.1, V_EXT_CORE, proud_mm=merlon_cap_proud, outward_sign=+1.0, anchor_mm=1.4)
            )
    bev_ext = extrude_yz_profile([(V_EXT_CORE - 1.3, wall_h + 0.6), (V_EXT_CORE + 1.2, wall_h + 0.6), (V_EXT_CORE + 1.2, wall_h - 1.8)], u0 - 1.0, u1 + 1.0)
    cuts.append(bev_ext)
    res = batch_diff(core, cuts)
    return batch_union([res, *caps]) if caps else res


def _build_vertical_conduit_pilaster_y(
    u_center: float,
    width_mm: float,
    y_surface: float = V_EXT_CORE,
    outward_sign: float = +1.0,
    proud_mm: float = 2.0,
    wall_h: float = WALL_H,
    cap_extra_h: float = 2.0,
    add_conduits: bool = True,
) -> mf.Manifold:
    """Beefed-up stepped brutalist vertical conduit pilaster w/ chunky merlon cap & plinth vents."""
    s = float(outward_sign)
    hw = width_mm * 0.5
    parts: List[mf.Manifold] = [
        beveled_y_plate(u_center - hw, u_center + hw, 0.0, wall_h + cap_extra_h * 0.5, y_surface, proud_mm=proud_mm, outward_sign=s, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - 1.0, u_center + hw + 1.0, 0.0, 16.5, y_surface, proud_mm=proud_mm + 0.72, outward_sign=s, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - 0.55, u_center + hw + 0.55, 51.0, 62.5, y_surface, proud_mm=proud_mm + 0.60, outward_sign=s, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - 0.75, u_center + hw + 0.75, wall_h - 9.8, wall_h + cap_extra_h, y_surface, proud_mm=proud_mm + 0.62, outward_sign=s, anchor_mm=1.8),
    ]
    if add_conduits and width_mm >= 6.5:
        for du in (-hw * 0.40, +hw * 0.40):
            parts.append(
                beveled_y_plate(u_center + du - 0.92, u_center + du + 0.92, 15.0, wall_h - 10.0, y_surface + s * proud_mm * 0.72, proud_mm=0.82, outward_sign=s, anchor_mm=1.0)
            )
        for cz in (25.0, 41.5, 74.5, 92.5):
            parts.append(
                beveled_y_plate(u_center - hw * 0.78, u_center + hw * 0.78, cz - 1.4, cz + 1.4, y_surface + s * proud_mm * 0.78, proud_mm=1.05, outward_sign=s, anchor_mm=1.0)
            )
        for vz in (3.2, 5.6, 8.0, 10.4, 12.8):
            parts.append(
                beveled_y_plate(u_center - hw * 0.65, u_center + hw * 0.65, vz - 0.55, vz + 0.55, y_surface + s * (proud_mm + 0.68), proud_mm=0.45, outward_sign=s, anchor_mm=0.9)
            )
    ax = "+Y" if s > 0 else "-Y"
    for bz in (56.7, wall_h - 4.0):
        parts.append(support_free_hex_bolt(r_base=0.98, proud_mm=0.58, axis=ax, anchor_mm=1.0).translate([u_center, y_surface + s * (proud_mm + 0.56), bz]))
    return batch_union(parts)


def _build_armored_blast_hatch_relief_y(
    cx: float,
    z0: float,
    z1: float,
    w: float,
    y_surface: float,
    outward_sign: float = +1.0,
    proud_max: float = 1.65,
    with_handwheel: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Populated armored bunker blast-hatch / service door relief for rear & right exterior bays (`0% ov52`)."""
    s = float(outward_sign)
    hw = w * 0.5
    bezel = beveled_y_plate(cx - hw, cx + hw, z0, z1, y_surface, proud_mm=proud_max, outward_sign=s, anchor_mm=1.4)
    cav = build_beveled_wall_recess_y(
        cx - hw + 2.4, cx + hw - 2.4, z0 + 2.4, z1 - 2.4,
        y_surface=y_surface + s * proud_max, depth_mm=proud_max + 1.4, outward_sign=s, ch_corner=3.0,
    )
    y_in = y_surface - s * 1.35
    parts: List[mf.Manifold] = [bezel - cav]
    parts.append(beveled_y_plate(cx - 1.3, cx + 1.3, z0 + 3.2, z1 - 5.2, y_in, proud_mm=1.65, outward_sign=s, anchor_mm=1.0))
    for frac in (0.28, 0.66):
        rz = z0 + (z1 - z0) * frac
        parts.append(beveled_y_plate(cx - hw + 3.4, cx + hw - 3.4, rz - 1.8, rz + 1.8, y_in, proud_mm=1.75, outward_sign=s, anchor_mm=1.0))
    ax = "+Y" if s > 0 else "-Y"
    if with_handwheel:
        wz = z0 + (z1 - z0) * 0.47
        wheel_out = support_free_hex_bolt(r_base=5.4, proud_mm=1.25, axis=ax, anchor_mm=1.0, sides=8).translate([cx, y_in + s * 1.4, wz])
        wheel_in = mf.Manifold.cylinder(4.0, 3.1, 3.1, 8).rotate([90.0, 0.0, 0.0]).translate([cx, y_in + s * 2.2, wz])
        hub = support_free_hex_bolt(r_base=1.8, proud_mm=1.35, axis=ax, anchor_mm=1.0, sides=6).translate([cx, y_in + s * 1.4, wz])
        parts.append(batch_union([wheel_out - wheel_in, hub]))
    for du in (-hw + 1.2, +hw - 1.2):
        for dz in (z0 + 3.2, 0.5 * (z0 + z1), z1 - 3.6):
            parts.append(support_free_hex_bolt(r_base=0.90, proud_mm=0.50, axis=ax, anchor_mm=1.0).translate([cx + du, y_surface + s * (proud_max - 0.05), dz]))
    return cav, batch_union(parts)


def _build_center_wall_panel(enable_battle_damage: bool = True) -> mf.Manifold:
    """Build Center Wall (`x in [-HW_CORE .. +HW_CORE]`, exterior `+Y`, interior `-Y`)."""
    hull = _build_steplined_wall_core(
        -HW_CORE, +HW_CORE,
        notch_spans=[(-50.5, -24.0), (-14.0, +14.0), (+24.0, +50.5)],
        wall_h=WALL_H, notch_drop=6.2, merlon_cap_proud=1.25,
    )
    hull = batch_union([
        hull,
        beveled_y_plate(-HW_CORE, +HW_CORE, 0.0, 8.6, V_EXT_CORE, proud_mm=1.30, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(-HW_CORE, +HW_CORE, 52.0, 61.5, V_EXT_CORE, proud_mm=1.00, outward_sign=+1.0, anchor_mm=1.4),
    ])

    if enable_battle_damage:
        hull, _ = run_battleforge_panel(
            hull, preset=BATTLE_PRESET, intensity=0.72,
            craters=[
                ShellCraterSpec(center=(-35.0, V_EXT_CORE + 0.1, 46.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.4, depth_mm=1.9, n_cracks=2, crack_len_mm=10.0, seed=6501),
                ShellCraterSpec(center=(+36.0, V_EXT_CORE + 0.1, 102.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.2, depth_mm=1.8, n_cracks=2, crack_len_mm=9.5, seed=6502),
            ],
            bursts=[
                AutocannonBurstSpec(start=(-10.0, V_EXT_CORE + 0.1, 104.5), end=(+10.0, V_EXT_CORE + 0.1, 102.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.65, depth_mm=1.35, seed=6511),
            ],
            exclude_boxes=(
                (-HW_CORE - 4.0, -HW_CORE + 16.0, -10.0, 10.0, 0.0, COL_H + 4.0),
                (HW_CORE - 16.0, HW_CORE + 4.0, -10.0, 10.0, 0.0, COL_H + 4.0),
                (-64.0, +64.0, -8.0, 1.5, 62.0, 103.0),
            ),
            y_ext_limit=V_INT_CORE - 0.02,
            y_int_limit=V_EXT_CORE + 1.5,
            edge_chip_depth_mm=1.45,
            surface_relief_mm=0.05,
            target_tris=95_000,
            seed=6500,
        )
        hull = hull ^ box_xyz(-HW_CORE - 0.5, +HW_CORE + 0.5, V_INT_CORE - 0.02, V_EXT_CORE + 1.45, 0.0, COL_H + 1.0)

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    for px, pw in ((-54.0, 8.2), (-19.0, 9.2), (+19.0, 9.2), (+54.0, 8.2)):
        adds.append(_build_vertical_conduit_pilaster_y(px, pw, V_EXT_CORE, outward_sign=+1.0, proud_mm=2.25, wall_h=WALL_H, cap_extra_h=2.2))

    for z_pipe in (54.6, 58.8):
        adds.append(build_support_free_wall_conduit_x(-60.5, +60.5, V_EXT_CORE + 0.90, z_pipe, radius=1.25, outward_sign=+1.0, n_clamps=8))

    lv_c, lv_a = _build_recessed_heatsink_louver_y(0.0, 71.0, 94.0, 24.4, V_EXT_CORE, outward_sign=+1.0, recess_d=2.4, n_slats=6)
    cuts.append(lv_c)
    adds.append(lv_a)

    for fx in (-36.5, +36.5):
        fl_c, fl_a = _build_recessed_heatsink_louver_y(fx, 72.0, 93.0, 19.2, V_EXT_CORE, outward_sign=+1.0, recess_d=2.2, n_slats=5)
        cuts.append(fl_c)
        adds.append(fl_a)

    bh_c, bh_a = _build_armored_blast_hatch_relief_y(0.0, 2.5, 45.5, 26.0, V_EXT_CORE, outward_sign=+1.0, proud_max=1.75, with_handwheel=True)
    cuts.append(bh_c)
    adds.append(bh_a)

    for fx in (-36.5, +36.5):
        ll_c, ll_a = _build_recessed_heatsink_louver_y(fx, 13.5, 36.5, 19.2, V_EXT_CORE, outward_sign=+1.0, recess_d=2.1, n_slats=5, add_brow_slot=False)
        cuts.append(ll_c)
        adds.append(ll_a)
        adds.append(beveled_y_plate(fx - 7.5, fx + 7.5, 40.5, 47.5, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.4))
        for dx_c in (-4.2, +4.2):
            adds.append(beveled_y_plate(fx + dx_c - 1.1, fx + dx_c + 1.1, 46.5, 54.5, V_EXT_CORE, proud_mm=1.55, outward_sign=+1.0, anchor_mm=1.2))
            adds.append(support_free_hex_bolt(r_base=0.90, proud_mm=0.50, axis="+Y", anchor_mm=1.0).translate([fx + dx_c, V_EXT_CORE + 1.42, 44.0]))

    # C5 Unmistakably Bold 6.4 mm Cantilevered Upper Interior Equipment Shelf + 9.5 mm Under-Brackets!
    int_cuts, int_adds = _build_interior_comms_zone_trim(
        -HW_CORE + 8.5, +HW_CORE - 8.5,
        pilaster_us=[-45.5, -21.0, +4.0, +41.5],
        locker_bays=[(-42.5, -24.0), (-18.0, +1.0)],
        console_back_bays=[(+7.2, +38.4)],
        vent_skirting_us=[-51.5, -10.0, +46.5],
        y_int_core=V_INT_CORE, wall_h=WALL_H,
    )
    cuts.append(int_cuts)
    adds.append(int_adds)

    panel = batch_diff(hull, cuts)
    panel = batch_union([panel, batch_union(adds)])

    if enable_battle_damage:
        post_cuts = [
            # Crisp faceted edge chips along upper parapet merlon corners (clearly readable in Hero & Panel 2!)
            _build_faceted_parapet_chip(-35.0, 0.0, WALL_H - 6.2, w_mm=6.0, d_mm=2.4, seed=5101),
            _build_faceted_parapet_chip(+34.0, 0.0, WALL_H - 6.2, w_mm=5.6, d_mm=2.2, seed=5102),
            _build_faceted_parapet_chip(-19.0, 1.0, WALL_H + 1.4, w_mm=5.2, d_mm=2.3, seed=5105),
            _build_faceted_parapet_chip(+19.0, 1.0, WALL_H + 1.4, w_mm=4.8, d_mm=2.1, seed=5106),
            _build_sharp_armor_gouge_y(-42.0, 105.0, -31.5, 108.5, V_EXT_CORE, outward_sign=+1.0, width_mm=1.7, depth_mm=1.35),
        ]
        panel = batch_diff(panel, post_cuts)

    panel = panel ^ box_xyz(-HW_CORE - 1.0, +HW_CORE + 1.0, V_INT_SHELF - 0.02, V_EXT_CORE + 3.2, 0.0, COL_H + 1.0)
    return panel


def _build_left_wing_local(enable_battle_damage: bool = True) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Left Wing Hero Facade (`u in [0 .. WING_LEN]`, exterior `+V`, interior `-V`):
      - Rear Splice Pilaster extended cleanly to `u = 32.90 mm` (`y = -29.10 mm`) so the `0.18 mm`
        fold reveal vanishes invisibly under its beveled front edge!
      - Deepened 45-deg chamfered radar dish hood + 72-segment parabolic dish + crisp faceted
        parapet merlon chips & lower pier corner spalls!
    """
    hull = _build_steplined_wall_core(
        0.0, WING_LEN,
        notch_spans=[(35.0, 57.5), (68.0, 88.5)],
        wall_h=WALL_H, notch_drop=5.8, merlon_cap_proud=1.25,
    )
    hull = batch_union([
        hull,
        beveled_y_plate(0.0, WING_LEN, 0.0, 7.2, V_EXT_CORE, proud_mm=1.35, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(0.0, WING_LEN, 51.5, 61.5, V_EXT_CORE, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.4),
    ])

    if enable_battle_damage:
        hull, _ = run_battleforge_panel(
            hull, preset=BATTLE_PRESET, intensity=0.72,
            craters=[
                ShellCraterSpec(center=(62.8, V_EXT_CORE + 0.1, 104.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.8, depth_mm=1.6, n_cracks=2, crack_len_mm=8.5, seed=6531),
                ShellCraterSpec(center=(78.5, V_EXT_CORE + 0.1, 45.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.6, depth_mm=1.55, n_cracks=2, crack_len_mm=8.0, seed=6532),
            ],
            bursts=[
                AutocannonBurstSpec(start=(72.0, V_EXT_CORE + 0.1, 65.5), end=(84.5, V_EXT_CORE + 0.1, 63.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.55, depth_mm=1.30, seed=6541),
            ],
            exclude_boxes=(
                (-2.0, 34.5, -10.0, 10.0, 0.0, COL_H + 4.0),
                (BAY1_U - 12.5, BAY1_U + 12.5, -8.0, 8.0, 5.0, 40.0),
                (BAY2_U - 12.5, BAY2_U + 12.5, -8.0, 8.0, 5.0, 40.0),
                (10.0, WING_LEN, -8.0, 1.5, 62.0, 103.0),
            ),
            y_ext_limit=V_INT_CORE - 0.02,
            y_int_limit=V_EXT_CORE + 1.5,
            edge_chip_depth_mm=1.45,
            surface_relief_mm=0.05,
            target_tris=90_000,
            seed=6530,
        )
        hull = hull ^ box_xyz(-0.5, WING_LEN + 0.5, V_INT_CORE - 0.02, V_EXT_CORE + 1.45, 0.0, COL_H + 1.0)

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    vp_h = [(-0.48, 0.35), (0.0, -0.62), (0.48, 0.35)]
    cuts.append(extrude_yz_profile(vp_h, 33.2, WING_LEN - 2.0).translate([0.0, V_EXT_CORE, 48.8]))

    # C5 Rear Splice Pilaster extended cleanly to `u = 32.90` (`26.2 + 6.7 = 32.90` -> exact `y = -29.10`!)
    # so the `0.18 mm` fold reveal vanishes right behind its beveled front shadow crease!
    adds.append(_build_vertical_conduit_pilaster_y(26.2, 13.4, V_EXT_CORE, outward_sign=+1.0, proud_mm=2.55, wall_h=WALL_H, cap_extra_h=2.2, add_conduits=True))
    adds.append(_build_vertical_conduit_pilaster_y(62.8, 9.0, V_EXT_CORE, outward_sign=+1.0, proud_mm=2.60, wall_h=WALL_H, cap_extra_h=2.2, add_conduits=True))
    adds.append(_build_vertical_conduit_pilaster_y(94.0, 9.6, V_EXT_CORE, outward_sign=+1.0, proud_mm=2.70, wall_h=WALL_H, cap_extra_h=2.2, add_conduits=True))

    for z_pipe in (54.4, 58.6):
        adds.append(build_support_free_wall_conduit_x(33.2, 90.0, V_EXT_CORE + 0.90, z_pipe, radius=1.34, outward_sign=+1.0, n_clamps=6))

    # C5 Deepened 45-Deg Chamfered Radar Dish Hood + Glass-Smooth 72-Segment Parabolic Dish!
    dish_cav, dish_add = _build_comms_dish_alcove_local(BAY1_U, z0=68.5, z1=97.8, width_u=22.8, y_surface=V_EXT_CORE, outward_sign=+1.0)
    cuts.append(dish_cav)
    adds.append(dish_add)

    lvr_cav, lvr_add = _build_recessed_heatsink_louver_y(BAY2_U, z0=71.0, z1=94.5, width_u=19.8, y_surface=V_EXT_CORE, outward_sign=+1.0, recess_d=2.5, n_slats=7, proud_bezel=2.00)
    cuts.append(lvr_cav)
    adds.append(lvr_add)

    portal_poly = _octagonal_bunker_portal_2d(SHUTTER_W, SHUTTER_H, ch_top=SHUTTER_CH_TOP, ch_bot=1.6)
    sh_cut_1 = extrude_xz_profile(portal_poly, V_INT_CORE - 4.0, V_EXT_CORE + 6.0).translate([BAY1_U, 0.0, SHUTTER_Z0])
    sh_cut_2 = extrude_xz_profile(portal_poly, V_INT_CORE - 4.0, V_EXT_CORE + 6.0).translate([BAY2_U, 0.0, SHUTTER_Z0])
    cuts.extend([sh_cut_1, sh_cut_2])

    for bu in (BAY1_U, BAY2_U):
        adds.append(_build_octagonal_portal_frame_y(bu, SHUTTER_Z0, SHUTTER_W, SHUTTER_H, V_EXT_CORE, outward_sign=+1.0, border_mm=2.7, proud_mm=2.65))

    # C5 Bold 6.4 mm Cantilevered Interior Equipment Shelf along Left Wing (1.8 mm fold break at U_SEAM_L!)
    int_cuts, int_adds = _build_interior_comms_zone_trim(
        10.5, WING_LEN - 1.5,
        pilaster_us=[35.5, 62.8, 91.0],
        locker_bays=[(38.5, 59.5), (66.0, 87.5)],
        console_back_bays=[],
        vent_skirting_us=[48.0, 77.0],
        shelf_breaks=[(U_SEAM_L - 1.0, U_SEAM_L + 1.4)],
        y_int_core=V_INT_CORE, wall_h=WALL_H,
    )
    cuts.append(int_cuts)
    adds.append(int_adds)

    panel = batch_diff(hull, cuts)
    panel = batch_union([panel, batch_union(adds)])

    if enable_battle_damage:
        # C5 Crisp Faceted Parapet Merlon Chips, Lower Pier Corner Spalls & Sharp Armor Gouges (0% noise!)
        post_cuts = [
            _build_faceted_parapet_chip(46.5, 0.0, WALL_H - 5.8, w_mm=5.6, d_mm=2.2, seed=5111),
            _build_faceted_parapet_chip(62.8, 1.0, WALL_H + 1.8, w_mm=5.0, d_mm=2.1, seed=5114),
            _build_faceted_parapet_chip(79.0, 0.0, WALL_H - 5.8, w_mm=5.4, d_mm=2.1, seed=5112),
            _build_faceted_parapet_chip(94.0, 1.0, WALL_H + 1.8, w_mm=5.2, d_mm=2.2, seed=5113),
            # Crisp faceted corner spalls on lower pier plinth edges (clearly visible in Panels 1 & 5!)
            _build_faceted_corner_spall(97.6, V_EXT_CORE + 2.8, 13.5, w_xy=4.4, h_z=6.2, yaw_deg=35.0),
            _build_faceted_corner_spall(67.2, V_EXT_CORE + 2.7, 21.5, w_xy=3.8, h_z=5.4, yaw_deg=-35.0),
            # Sharp glancing shrapnel gouge & clean faceted spall visible in Panel 6 Macro!
            _build_sharp_armor_gouge_y(70.5, 65.8, 84.5, 62.2, V_EXT_CORE, outward_sign=+1.0, width_mm=1.8, depth_mm=1.40),
            _build_sharp_armor_gouge_y(90.5, 42.0, 97.5, 47.5, V_EXT_CORE + 2.7, outward_sign=+1.0, width_mm=1.8, depth_mm=1.40),
            _build_faceted_armor_crater_y(62.8, V_EXT_CORE + 2.6, 82.0, radius_mm=3.3, depth_mm=1.50, outward_sign=+1.0, n_cracks=2, crack_len_mm=7.2, seed=5118),
            _build_faceted_armor_crater_y(78.8, V_EXT_CORE, 44.5, radius_mm=3.2, depth_mm=1.45, outward_sign=+1.0, n_cracks=2, crack_len_mm=7.0, seed=5119),
        ]
        panel = batch_diff(panel, post_cuts)

    panel = batch_diff(panel ^ box_xyz(-0.5, WING_LEN + 0.5, V_INT_SHELF - 0.02, V_EXT_CORE + 10.0, 0.0, COL_H + 1.0), [sh_cut_1, sh_cut_2])
    return panel, sh_cut_1, sh_cut_2


def _build_right_wing_local(enable_battle_damage: bool = True) -> mf.Manifold:
    """Build Right Wing (`u in [0 .. WING_LEN]`, exterior `+V <= +5.80 mm`, interior `-V`)."""
    hull = _build_steplined_wall_core(
        0.0, WING_LEN,
        notch_spans=[(24.0, 52.0), (62.5, 88.5)],
        wall_h=WALL_H, notch_drop=6.2, merlon_cap_proud=1.15,
    )
    hull = batch_union([
        hull,
        beveled_y_plate(0.0, WING_LEN, 0.0, 7.2, V_EXT_CORE, proud_mm=1.20, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(0.0, WING_LEN, 51.8, 61.2, V_EXT_CORE, proud_mm=0.85, outward_sign=+1.0, anchor_mm=1.4),
    ])

    if enable_battle_damage:
        hull, _ = run_battleforge_panel(
            hull, preset=BATTLE_PRESET, intensity=0.70,
            craters=[
                ShellCraterSpec(center=(57.5, V_EXT_CORE + 0.1, 104.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=3.8, depth_mm=1.6, n_cracks=2, crack_len_mm=8.5, seed=6561),
            ],
            bursts=[
                AutocannonBurstSpec(start=(32.0, V_EXT_CORE + 0.1, 65.5), end=(44.0, V_EXT_CORE + 0.1, 63.0), inward_normal=(0.0, -1.0, 0.0), count=3, radius_mm=1.55, depth_mm=1.25, seed=6571),
            ],
            exclude_boxes=(
                (-2.0, 22.0, -10.0, 10.0, 0.0, COL_H + 4.0),
                (14.0, WING_LEN, -8.0, 1.5, 62.0, 103.0),
            ),
            y_ext_limit=V_INT_CORE - 0.02,
            y_int_limit=V_EXT_CORE + 1.35,
            edge_chip_depth_mm=1.45,
            surface_relief_mm=0.05,
            target_tris=85_000,
            seed=6560,
        )
        hull = hull ^ box_xyz(-0.5, WING_LEN + 0.5, V_INT_CORE - 0.02, V_EXT_CORE + 1.35, 0.0, COL_H + 1.0)

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    for pu, pw in ((15.8, 7.6), (57.5, 8.2), (94.2, 8.8)):
        adds.append(_build_vertical_conduit_pilaster_y(pu, pw, V_EXT_CORE, outward_sign=+1.0, proud_mm=1.70, wall_h=WALL_H, cap_extra_h=2.0, add_conduits=False))
    for z_pipe in (54.4, 58.6):
        adds.append(build_support_free_wall_conduit_x(19.5, 90.0, V_EXT_CORE + 0.68, z_pipe, radius=1.05, outward_sign=+1.0, n_clamps=6))

    lv1_c, lv1_a = _build_recessed_heatsink_louver_y(37.5, 71.0, 94.0, 23.0, V_EXT_CORE, outward_sign=+1.0, recess_d=2.2, n_slats=6, proud_bezel=1.45)
    lv2_c, lv2_a = _build_recessed_heatsink_louver_y(76.0, 71.0, 94.0, 20.0, V_EXT_CORE, outward_sign=+1.0, recess_d=2.2, n_slats=6, proud_bezel=1.45)
    cuts.extend([lv1_c, lv2_c])
    adds.extend([lv1_a, lv2_a])

    rh_c, rh_a = _build_armored_blast_hatch_relief_y(37.5, 10.5, 45.5, 23.0, V_EXT_CORE, outward_sign=+1.0, proud_max=1.55, with_handwheel=True)
    cuts.append(rh_c)
    adds.append(rh_a)

    rl_c, rl_a = _build_recessed_heatsink_louver_y(76.0, 12.0, 35.5, 19.6, V_EXT_CORE, outward_sign=+1.0, recess_d=2.1, n_slats=5, proud_bezel=1.45, add_brow_slot=False)
    cuts.append(rl_c)
    adds.append(rl_a)
    adds.append(beveled_y_plate(68.0, 84.0, 39.5, 46.8, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.4))
    for du_c in (-4.4, +4.4):
        adds.append(beveled_y_plate(76.0 + du_c - 1.1, 76.0 + du_c + 1.1, 46.0, 54.4, V_EXT_CORE, proud_mm=1.50, outward_sign=+1.0, anchor_mm=1.2))
        adds.append(support_free_hex_bolt(r_base=0.86, proud_mm=0.45, axis="+Y", anchor_mm=1.0).translate([76.0 + du_c, V_EXT_CORE + 1.42, 43.2]))

    # C5 Bold 6.4 mm Cantilevered Upper Interior Equipment Shelf + 9.5 mm Under-Brackets Above Console #2!
    int_cuts, int_adds = _build_interior_comms_zone_trim(
        19.6, WING_LEN - 1.5,
        pilaster_us=[24.0, 53.5, 84.5],
        locker_bays=[(56.5, 81.5)],
        console_back_bays=[(27.0, 50.5)],
        vent_skirting_us=[60.5, 76.5],
        y_int_core=V_INT_CORE, wall_h=WALL_H,
    )
    cuts.append(int_cuts)
    adds.append(int_adds)

    panel = batch_diff(hull, cuts)
    panel = batch_union([panel, batch_union(adds)])

    if enable_battle_damage:
        post_cuts = [
            # Crisp faceted parapet merlon chips & lower front-right pier corner spall!
            _build_faceted_parapet_chip(38.0, 0.0, WALL_H - 6.2, w_mm=5.8, d_mm=2.3, seed=5121),
            _build_faceted_parapet_chip(57.5, 1.0, WALL_H + 1.4, w_mm=4.8, d_mm=2.1, seed=5124),
            _build_faceted_parapet_chip(75.0, 0.0, WALL_H - 6.2, w_mm=5.2, d_mm=2.1, seed=5122),
            _build_faceted_corner_spall(97.6, V_EXT_CORE + 1.6, 16.5, w_xy=4.0, h_z=5.6, yaw_deg=35.0),
            _build_sharp_armor_gouge_y(85.0, 104.5, 93.5, 99.0, +0.40, outward_sign=-1.0, width_mm=1.6, depth_mm=1.3),
        ]
        panel = batch_diff(panel, post_cuts)

    panel = panel ^ box_xyz(-0.5, WING_LEN + 0.5, V_INT_SHELF - 0.02, V_EXT_MAX_R - 0.02, 0.0, COL_H + 1.0)
    return panel


# ==============================================================================
# C5 UPGRADE: Stepped Double-Lip L-Deck Fascia w/ Access/Rivet Plates & Seam Groove!
# ==============================================================================
def _build_recessed_grating_strip(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_top: float,
    bars_along: str = "x",
    pitch_mm: float = 2.6,
    depth_mm: float = 0.68,
) -> mf.Manifold:
    """Crisp FDM-readable recessed industrial floor grating cutter (`<= 0.70 mm` deep -> flat-playable!)."""
    cuts: List[mf.Manifold] = []
    vp = [(-0.42, 0.20), (0.0, -depth_mm), (0.42, 0.20)]
    cuts.append(extrude_yz_profile(vp, x0, x1).translate([0.0, y0, z_top]))
    cuts.append(extrude_yz_profile(vp, x0, x1).translate([0.0, y1, z_top]))
    cuts.append(extrude_xz_profile(vp, y0, y1).translate([x0, 0.0, z_top]))
    cuts.append(extrude_xz_profile(vp, y0, y1).translate([x1, 0.0, z_top]))
    if bars_along == "x":
        gy = y0 + 1.8
        while gy <= y1 - 1.4:
            cuts.append(box_xyz(x0 + 1.0, x1 - 1.0, gy - 0.52, gy + 0.52, z_top - depth_mm, z_top + 0.4))
            gy += pitch_mm
    else:
        gx = x0 + 1.8
        while gx <= x1 - 1.4:
            cuts.append(box_xyz(gx - 0.52, gx + 0.52, y0 + 1.0, y1 - 1.0, z_top - depth_mm, z_top + 0.4))
            gx += pitch_mm
    return batch_union(cuts)


def _build_sensor_command_deck() -> mf.Manifold:
    """
    C5 Refined Drop-Lock v2 Stepped Double-Lip Mezzanine Deck (`Z = 68.0 -> 76.2 mm`, >= 60.5 mm Base!):
      - Stepped double-lip L/U deck fascia: raised `2.15 mm` riveted curb + proud stepped upper lip +
        recessed girder web populated with small bolted access/splice plates & micro-rivets + proud
        dead-flat `Z = 0` lower flange lip!
      - Clean mid-deck recessed expansion groove aligned along the `y = -27.8 mm` fold seam axis!
      - 2 sculpted multi-stepped interior Comms Control Consoles (screen/keyboard bezel steps & side pods)!
    """
    x_side = (HW_CORE - V_EXT_CORE) + V_DECK_EDGE  # 65.70 - 6.55 = 59.15 mm!
    y_back = V_DECK_EDGE                           # -6.55 mm (+0.55 clear of -6.00 cornice!)
    y_front = TRUSS_Y_FRONT                        # -93.60 mm
    y_notch = -72.00                               # 65.45 mm deep -> >= 60.5 mm clear inscribed base!
    ch_back = 8.40

    deck_poly = ensure_ccw([
        (-x_side + ch_back, y_back),
        (-x_side, y_back - ch_back),
        (-x_side, y_front + 1.2),
        (-x_side + 1.2, y_front),
        (-31.6, y_front),
        (-30.4, y_front + 1.2),
        (-30.4, y_notch - 2.6),
        (-27.8, y_notch),
        (+15.0, y_notch),
        (+17.6, y_notch - 2.6),
        (+17.6, y_front + 1.2),
        (+18.8, y_front),
        (+x_side - 1.2, y_front),
        (+x_side, y_front + 1.2),
        (+x_side, y_back - ch_back),
        (+x_side - ch_back, y_back),
    ])

    cs = mf.CrossSection([deck_poly])
    # C5 Stepped Double-Lip Armored Deck Fascia (`Z = 0..2.2` lower lip | `2.2..5.5` recessed web | `5.5..8.2` upper lip!)
    back_keep = mf.CrossSection([[(-x_side - 2.0, -68.0), (+x_side + 2.0, -68.0), (+x_side + 2.0, y_back + 2.0), (-x_side - 2.0, y_back + 2.0)]])
    cs_web = (cs ^ back_keep) + cs.offset(-1.05)
    fascia_tiers: List[mf.Manifold] = [
        mf.Manifold.extrude(cs, 2.20),  # Crisp lower stepped lip (Z = 0 .. 2.2)
        mf.Manifold.extrude(cs_web, 4.90),
        # 40-deg stepped flare from recessed mid-web to proud upper armored lip (`0% overhang!`)
        mf.Manifold.extrude((cs ^ back_keep) + cs.offset(-0.70), 0.45).translate([0.0, 0.0, 4.85]),
        mf.Manifold.extrude((cs ^ back_keep) + cs.offset(-0.35), 0.45).translate([0.0, 0.0, 5.25]),
        mf.Manifold.extrude(cs, DECK_THICK - 0.65 - 5.65).translate([0.0, 0.0, 5.65]),
        mf.Manifold.extrude(cs.offset(-0.65), 0.70).translate([0.0, 0.0, DECK_THICK - 0.70]),
    ]
    slab = batch_union(fascia_tiers)

    # Small bolted access/splice plates & micro-rivets mounted neatly inside the recessed double-lip web!
    fascia_plates: List[mf.Manifold] = []
    for rx in (-51.5, -39.5, -21.0, -6.4, +8.2, +26.5, +39.0, +51.5):
        ry = y_notch if (-27.0 < rx < +14.5) else y_front
        fascia_plates.append(beveled_y_plate(rx - 2.6, rx + 2.6, 2.1, 5.6, ry + 1.05, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.0))
        for dx_b in (-1.3, +1.3):
            fascia_plates.append(support_free_hex_bolt(r_base=0.45, proud_mm=0.25, axis="-Y", anchor_mm=0.6).translate([rx + dx_b, ry + 0.12, 3.85]))
    for ry_s in (-77.2, -85.8):
        fascia_plates.append(box_xyz(-31.8, -30.2, ry_s - 2.2, ry_s + 2.2, 2.1, 5.6))
        fascia_plates.append(box_xyz(+17.4, +19.0, ry_s - 2.2, ry_s + 2.2, 2.1, 5.6))
    slab = batch_union([slab, *fascia_plates])

    # Clean Recessed Armor Deck-Plate Expansion Grooves (mid-deck groove aligned cleanly on `y = -27.8` fold axis!)
    vp_d = [(-0.48, 0.24), (0.0, -0.74), (0.48, 0.24)]
    floor_cuts: List[mf.Manifold] = [
        extrude_yz_profile(vp_d, -x_side - 2.0, +x_side + 2.0).translate([0.0, Y_SEAM_L, DECK_THICK]),  # Exact fold-seam alignment!
        extrude_yz_profile(vp_d, -x_side - 2.0, +x_side + 2.0).translate([0.0, -49.5, DECK_THICK]),
        extrude_yz_profile(vp_d, -x_side - 2.0, -30.0).translate([0.0, y_notch + 2.6, DECK_THICK]),
        extrude_yz_profile(vp_d, +17.0, +x_side + 2.0).translate([0.0, y_notch + 2.6, DECK_THICK]),
        extrude_xz_profile(vp_d, y_notch - 1.0, y_back + 2.0).translate([-30.4, 0.0, DECK_THICK]),
        extrude_xz_profile(vp_d, y_notch - 1.0, y_back + 2.0).translate([+17.6, 0.0, DECK_THICK]),
        extrude_xz_profile(vp_d, -49.5, Y_SEAM_L).translate([-6.4, 0.0, DECK_THICK]),
        # 4 Crisp Recessed Industrial Steel Grating Tread Strips!
        _build_recessed_grating_strip(-54.0, -36.5, -87.5, -72.8, DECK_THICK, bars_along="x", pitch_mm=2.6),
        _build_recessed_grating_strip(+24.5, +52.5, -87.5, -73.0, DECK_THICK, bars_along="x", pitch_mm=2.6),
        _build_recessed_grating_strip(+24.5, +48.5, -62.5, -53.5, DECK_THICK, bars_along="y", pitch_mm=2.6),
        _build_recessed_grating_strip(-27.5, +12.5, -22.5, -13.5, DECK_THICK, bars_along="y", pitch_mm=2.6),
    ]
    deck = batch_diff(slab, floor_cuts)

    # 8 Low-Profile Armored Deck Tie-Down Lugs (`0.82 mm` tall)
    lug_parts: List[mf.Manifold] = []
    for lx, ly in (
        (-53.5, -33.0), (-53.5, -45.5), (-38.0, -62.5), (-22.0, -63.5),
        (+10.0, -63.5), (+52.0, -66.5), (+52.0, -21.0), (-44.0, -17.0),
    ):
        lug_base = chamfered_z_prism(4.4, 3.2, 0.82, ch_xy=0.55, ch_top=0.35).translate([lx, ly, DECK_THICK - 0.15])
        lug_slot = box_xyz(lx - 1.2, lx + 1.2, ly - 0.55, ly + 0.55, DECK_THICK + 0.08, DECK_THICK + 1.2)
        lug_parts.append(lug_base - lug_slot)

    # Raised Riveted Industrial Toe-Curb Rim (`2.15 mm` tall w/ proud hex rivets!)
    curb_h = 2.15
    curb_w = 2.45
    curb_parts: List[mf.Manifold] = [
        chamfered_z_prism(28.4, curb_w, curb_h + 0.5, ch_xy=0.45, ch_top=0.42).translate([-44.8, y_front + curb_w * 0.5, DECK_THICK - 0.5]),
        chamfered_z_prism(curb_w, (y_notch - y_front) + 0.6, curb_h + 0.5, ch_xy=0.45, ch_top=0.42).translate([-30.4 - curb_w * 0.5, 0.5 * (y_front + y_notch), DECK_THICK - 0.5]),
        chamfered_z_prism(48.0, curb_w, curb_h + 0.5, ch_xy=0.45, ch_top=0.42).translate([-6.4, y_notch + curb_w * 0.5, DECK_THICK - 0.5]),
        chamfered_z_prism(curb_w, (y_notch - y_front) + 0.6, curb_h + 0.5, ch_xy=0.45, ch_top=0.42).translate([+17.6 + curb_w * 0.5, 0.5 * (y_front + y_notch), DECK_THICK - 0.5]),
        chamfered_z_prism(41.2, curb_w, curb_h + 0.5, ch_xy=0.45, ch_top=0.42).translate([+38.3, y_front + curb_w * 0.5, DECK_THICK - 0.5]),
    ]
    z_bolt_top = DECK_THICK + curb_h - 0.05
    for bx in np.linspace(-55.5, -34.0, 5):
        curb_parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="+Z", anchor_mm=0.7).translate([float(bx), y_front + 1.22, z_bolt_top]))
    for bx in np.linspace(-26.5, +13.5, 7):
        curb_parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="+Z", anchor_mm=0.7).translate([float(bx), y_notch + 1.22, z_bolt_top]))
    for bx in np.linspace(+21.5, +55.0, 6):
        curb_parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="+Z", anchor_mm=0.7).translate([float(bx), y_front + 1.22, z_bolt_top]))
    for by in np.linspace(y_front + 5.5, y_notch - 4.5, 4):
        curb_parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="+Z", anchor_mm=0.7).translate([-31.62, float(by), z_bolt_top]))
        curb_parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="+Z", anchor_mm=0.7).translate([+18.82, float(by), z_bolt_top]))

    deck_clip = mf.Manifold.extrude(cs, DECK_THICK + 5.0)
    deck = batch_union([deck, batch_union(curb_parts + lug_parts) ^ deck_clip])

    # C5 Refined Multi-Stepped Interior Comms Control Consoles (nested right beneath the bold `5.8 mm` overhang shelf!)
    console_1 = _build_angled_comms_console_on_deck(width_mm=17.6, depth_mm=8.6, height_mm=17.4).translate([+23.5, y_back - 0.20, DECK_THICK - 0.35])
    console_2 = (
        _build_angled_comms_console_on_deck(width_mm=18.2, depth_mm=8.6, height_mm=17.4)
        .rotate([0.0, 0.0, -90.0])
        .translate([x_side - 0.20, -34.5, DECK_THICK - 0.35])
    )
    deck = batch_union([deck, console_1, console_2])

    # Underside Cuts: 4 Drop-Lock v2 Sockets + 2 Front Truss Sockets + 40-deg Finger-Lift Cove!
    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.0, top_len_mm=6.4, top_wid_mm=1.05,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.38, extra_top_mm=0.55,
    )
    x_wing_boss = (HW_CORE - V_EXT_CORE) + V_BOSS  # 65.70 - 9.00 = 56.70 mm
    y_wing_boss = V_EXT_CORE - 62.50               # -58.70 mm

    cuts: List[mf.Manifold] = [
        sock_p.translate([-37.0, V_BOSS, 0.0]),
        sock_p.translate([+37.0, V_BOSS, 0.0]),
        sock_p.rotate([0.0, 0.0, +90.0]).translate([-x_wing_boss, y_wing_boss, 0.0]),
        sock_p.rotate([0.0, 0.0, -90.0]).translate([+x_wing_boss, y_wing_boss, 0.0]),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.5)
        .rotate([0.0, 0.0, 180.0])
        .translate([-6.4, y_notch, 0.0]),
    ]

    truss_sock = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.4, base_wid_mm=3.2, top_len_mm=6.0, top_wid_mm=3.2,
        height_mm=2.6, clearance_mm=0.46, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    y_truss_tenon_c = TRUSS_Y_FRONT + TRUSS_THICK_Y - 1.60  # -86.20 mm!
    cuts.append(truss_sock.translate([-59.00 + 28.4 * 0.56, y_truss_tenon_c, 0.0]))
    cuts.append(truss_sock.translate([+59.00 - 41.2 * 0.50, y_truss_tenon_c, 0.0]))

    deck = keep_main_island(clamp_z0_flat(batch_diff(deck, cuts)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, -8.5, -40.0, 24.5, 0.92)))
    return deck


# ==============================================================================
# Master Expo Kit Entrypoint (`build_expo_kit`)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    enable_battle_damage = str(cycle_id).lower().strip() not in ("c1", "c2", "c3")
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build 3 Custom Brutalist Sci-Fi Wall Panels
    raw_center = _build_center_wall_panel(enable_battle_damage=enable_battle_damage)
    raw_left_loc, _, _ = _build_left_wing_local(enable_battle_damage=enable_battle_damage)
    raw_right_loc = _build_right_wing_local(enable_battle_damage=enable_battle_damage)

    # 2. Attach 4 Beefy Drop-Lock v2 Corbel Piers + Drafted Gravity Bosses
    raw_center = batch_union([
        raw_center,
        build_corbel_with_boss(-45.0, -29.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, -37.0, V_BOSS, boss_len=8.8, boss_wid=2.0),
        build_corbel_with_boss(+29.0, +45.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, +37.0, V_BOSS, boss_len=8.8, boss_wid=2.0),
    ])
    raw_left_loc = batch_union([
        raw_left_loc,
        build_corbel_with_boss(55.5, 69.5, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, 62.5, V_BOSS, boss_len=8.8, boss_wid=2.0),
    ])
    raw_right_loc = batch_union([
        raw_right_loc,
        build_corbel_with_boss(55.5, 69.5, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, 62.5, V_BOSS, boss_len=8.8, boss_wid=2.0),
    ])

    # 3. Transform Wings into Deployed 90-deg U-Bay + Add Sculpted 4-Collar Chamfered Corner Buttresses!
    def _left_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, +90.0]).translate([-(HW_CORE - V_EXT_CORE), V_EXT_CORE, 0.0])

    def _right_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.rotate([0.0, 0.0, -90.0]).translate([+(HW_CORE - V_EXT_CORE), V_EXT_CORE, 0.0])

    raw_left = _left_to_world(raw_left_loc)
    raw_right = _right_to_world(raw_right_loc)

    col_BL = _build_corner_bastion_tower(-(HW_CORE - 5.8), -3.0, -1.0, +1.0, add_chips=enable_battle_damage)
    col_BR = _build_corner_bastion_tower(+(HW_CORE - 5.8), -3.0, +1.0, +1.0, add_chips=enable_battle_damage)
    corner_in_L = _build_chamfered_inner_corner_panel(is_right=False)
    corner_in_R = _build_chamfered_inner_corner_panel(is_right=True)

    # 4. Offset-Jog Hidden Interior `H_L` w/ Razor-Tight `0.18 mm` Splice-Pilaster Stepped-Overlap Shroud!
    #    Rear Splice Pilaster runs cleanly to `u = 32.90 -> y = -29.10 mm` (`y_shroud_L_end`) so the
    #    vertical fold seam tucks invisibly behind its beveled shadow edge!
    y_shroud_L_end = -29.10
    x_rab_L = -(HW_CORE - 1.90)  # -67.60 mm

    left_stub_body = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0)
    left_stub_shroud = raw_left ^ box_xyz(-78.0, x_rab_L, y_shroud_L_end, Y_SEAM_L + 1.0, 0.0, COL_H + 2.0)
    left_stub = batch_union([left_stub_body, left_stub_shroud])

    left_mov_raw = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0)
    left_mov_rab = box_xyz(-78.0, x_rab_L + 0.30, y_shroud_L_end - 0.18, Y_SEAM_L + 1.0, -1.0, COL_H + 2.0)
    raw_left_moving = left_mov_raw - left_mov_rab

    right_stub = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0)
    raw_right_moving = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0)

    shroud_L_back = box_xyz(-67.5, -58.7, Y_SEAM_L + SEAM_G, -10.0, 0.0, HINGE_H + 0.8)
    shroud_L_cradle = (
        chamfered_z_prism(12.4, 12.4, HINGE_H + 0.8, ch_xy=2.8).translate([HX_L, HY_L, 0.0])
        ^ box_xyz(-70.0, HX_L + 2.0, Y_SEAM_L + SEAM_G, HY_L + 7.0, 0.0, HINGE_H + 0.8)
    )
    raw_center_all = batch_union([
        raw_center, left_stub, right_stub, col_BL, col_BR,
        corner_in_L, corner_in_R, shroud_L_back, shroud_L_cradle,
    ])

    cyl_L = mf.Manifold.cylinder(HINGE_H + 3.4, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_L, HY_L, -2.0])
    cyl_R = mf.Manifold.cylinder(HINGE_H + 3.4, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_R, HY_R, -2.0])
    raw_center_cut = batch_diff(raw_center_all, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_moving = raw_right_moving - cyl_R

    hLc, hLw = build_hidden_interior_pip_hinge(
        HX_L, HY_L,
        total_h_mm=HINGE_H, n_knuckles=N_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=+142.0, even_arm_len_mm=10.6, even_arm_half_w_mm=3.5,
        even_clip_planes=[(0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0), (-HW_CORE + 2.0, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-158.0, odd_arm_len_mm=10.6, odd_arm_half_w_mm=3.5,
        odd_clip_planes=[(0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0), (-HW_CORE + 2.0, 0.0, +1.0, 0.0), (0.0, -32.20, 0.0, +1.0)],
        style="industrial", top_cap=True,
    )
    hRc, hRw = build_hidden_interior_pip_hinge(
        HX_R, HY_R,
        total_h_mm=HINGE_H, n_knuckles=N_KNUCKLES,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=+90.0, even_arm_len_mm=11.4, even_arm_half_w_mm=3.5,
        even_clip_planes=[(0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0), (0.0, V_EXT_CORE - 2.0, 0.0, -1.0), (HW_CORE - 2.0, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=-42.0, odd_arm_len_mm=12.0, odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0), (HW_CORE - 2.0, 0.0, -1.0, 0.0)],
        style="industrial", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_moving, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 5. Build Stepped Double-Lip Mezzanine Deck w/ Refined Interior Consoles!
    deck = _build_sensor_command_deck()

    # 6. Build 2x Removable Print-Flat Chamfered-Octagonal Louvered Ground-Floor Blast Shutters!
    sh_flat, sh_up = _build_louvered_blast_shutter(
        opening_w=SHUTTER_W, opening_h=SHUTTER_H, plug_depth=5.0, clearance_mm=0.42, n_slats=8,
    )
    sh_bay1_seat = _left_to_world(sh_up.rotate([0.0, 0.0, 180.0]).translate([BAY1_U, V_EXT_CORE - 1.25, SHUTTER_Z0 + 0.42]))
    sh_bay2_seat = _left_to_world(sh_up.rotate([0.0, 0.0, 180.0]).translate([BAY2_U, V_EXT_CORE - 1.25, SHUTTER_Z0 + 0.42]))

    # 7. Build 2x Beefy 9.0 mm Print-Flat Front Brutalist Structural Truss Legs!
    truss_L_flat, truss_L_up = _build_front_truss_leg(span_x=28.4, height_z=TRUSS_TOP_Z, thick_y=TRUSS_THICK_Y, is_double_gantry=False, mirror_x=False)
    truss_R_flat, truss_R_up = _build_front_truss_leg(span_x=41.2, height_z=TRUSS_TOP_Z, thick_y=TRUSS_THICK_Y, is_double_gantry=True, mirror_x=True)
    truss_L_seat = truss_L_up.translate([-59.00, TRUSS_Y_FRONT, 0.0])
    truss_R_seat = truss_R_up.translate([+59.00, TRUSS_Y_FRONT, 0.0])

    # 8. Exact Kinematic & Collision Verification Gates:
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

    deck_seated = deck.translate([0.0, 0.0, DECK_SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=165.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_bay1_seat, sh_bay2_seat)
    )
    truss_clash = sum(
        (0.0 if (tm ^ walls_pip).is_empty() else abs(float((tm ^ walls_pip).volume())))
        + (0.0 if (tm ^ deck_seated).is_empty() else abs(float((tm ^ deck_seated).volume())))
        for tm in (truss_L_seat, truss_R_seat)
    )
    total_sh_clash = sh_clash + truss_clash

    folded_m = batch_union([
        rotate_around_z(left_wing, HX_L, HY_L, +90.0),
        center_wall,
        rotate_around_z(right_wing, HX_R, HY_R, -90.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, truss_L_seat, truss_R_seat, sh_bay1_seat, sh_bay2_seat])
    open_shutters_m = batch_union([
        walls_pip,
        deck_seated,
        truss_L_seat,
        truss_R_seat,
        sh_flat.rotate([0.0, 0.0, -90.0]).translate([-96.0, -43.0, 0.0]),
        sh_flat.rotate([0.0, 0.0, -90.0]).translate([-96.0, -75.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": 76.2,
        "hero_azim_deg": -36.0,
        "rear_azim_deg": +34.0,
        "front_azim_deg": -86.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e11_hinged_walls": walls_pip,
            "e11_sensor_deck": deck,
            "e11_truss_left": truss_L_flat,
            "e11_truss_right": truss_R_flat,
            "e11_shutter_rear": sh_flat,
            "e11_shutter_front": sh_flat,
        },
        "pip_keys": ("e11_hinged_walls",),
        "floor_keys": ("e11_sensor_deck",),
        "shutter_keys": ("e11_shutter_rear", "e11_shutter_front"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(total_sh_clash, 6),
            "truss_clash_mm3": round(truss_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
        },
    }
