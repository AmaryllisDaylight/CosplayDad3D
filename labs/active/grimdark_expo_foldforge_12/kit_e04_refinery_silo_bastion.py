#!/usr/bin/env python3
"""
Expo FoldForge Kit `E04` — Foldable Refinery Silo Bastion (Industrial) — Cycle 5
================================================================================
3-Panel 120-deg Squat Armored Industrial Refinery Silo Bastion (~173 x 84 x 95 mm):
  - ZERO exposed exterior hinges, ZERO hinge barrels poking above deck, AND ZERO
    corner-bisecting miter seam on EITHER front 120-deg buttress pier or parapet cap:
      * Reinforced ULTRA-DURABLE FDM hidden interior PIP hinges: `knuckle_wall_mm = 2.499 mm`
        (`>= 2.40 mm` / 6 solid PLA Tough+ perimeters! `R_SHAFT=5.55`, `radial=0.50`,
        `axial=0.48`, `33.7 deg` self-supporting cones, terminating cleanly under deck at
        `Z = 68.05 mm` with 40-deg conical concealed wall wells!).
      * Both 120-deg front corners fused monolithically onto Center Wall; radial-ray fold
        seam (`U_SEAM_R=+8.5 mm`) and offset-jog seam (`U_CUT_L=-32.8 mm`) disguised cleanly
        inside stepped interlocking cornice/buttress shadow-reveal corbel flanges!
      * `0.000000 mm^3` clash across all 10 sequential fold steps WITH both thick bolted
        armored vault blast hatches cleanly seated/captive!
  - Cycle 5 Museum-Grade Pre-Ship Polish Upgrades:
      1. True Open Sightlines & Deep Interior Doorway Framing: widened/tall blast-port portals
         (`15.4 x 20.2 mm`) punched 100% open through walls, framed with beveled interior
         armored bulkhead jamb surrounds, shutters seated with a crisp `1.70 mm` interior recess
         (`plug_depth=4.4 mm`), and Left Wing steel access ladder relocated squarely onto the
         solid outer pier (`u_L=-68.5`) directly beneath the ladder landing cleat!
      2. Museum-Grade BattleForge v5 Damage: replaced sparse jagged parapet chips with crisp
         chiseled concave bevel craters & scored impact gouges cleanly distributed across Center,
         both Wings, plus subtle hard-surface chiseled shrapnel notches on silo collar bands and
         pipe clamp brackets (zero jagged exclude-edge clipping!).
      3. Ultra-Smooth 64-Segment High-Res Silos & Sharpened Conduit Standoffs: upgraded all 3
         silo barrels, bolted collar bands, pedestals & domes to `64` angular segments x `18`
         dome rings (32 segs on pipes/gauges, 20 segs on conduits) + crisp mid-span conduit
         standoff saddle clips & hex gland nuts!
      4. Stepped Interlocking Cornice Seam Corbels + `2.499 mm` Reinforced FDM Hinges!
      5. 6-Point Positive-Locating Deck Support: tightened interior deck edge clearance to
         `0.55 mm` (`v_deck_in=+3.95`), added positive-locating rear landing cleats + drafted
         Drop-Lock v2 sockets at BOTH the Left Wing access ladder landing (`u_L=-68.5`) and the
         Right Wing opposite outer wall (`u_R=+73.0`) while preserving `0.000 mm^3` fold & +Z
         extraction clearance and `>= 60 mm` flat playable miniature base!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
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
    build_support_free_wall_conduit_x,
    support_free_hex_bolt,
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

KIT_ID = "E04"
SLUG = "e04_refinery_silo_bastion"
TITLE = "Foldable Refinery Silo Bastion"
GENRE = "Industrial"
COLOR_HEX = "#65707A"
BATTLE_PRESET = "cast_ferrocrete"

# ==============================================================================
# Squat Armored Concept Dimensions & Kinematic Constants (Center Exterior = -Y)
# ==============================================================================
CENTER_HALF_W = 41.5          # Center exterior width = 83.0 mm
WING_LEN = 79.5               # Angled wings @ 120 deg interior -> total width ~173 mm
V_EXT_CORE = -3.80            # Main lower exterior ferrocrete wall face (-Y in local panel)
V_EXT_PARAPET = -4.65         # Thickened 8.05 mm armored upper battlement exterior face!
V_INT_CORE = +3.40            # Dead-flush interior wall face (+Y in local panel)
WALL_H_DECK = 76.20           # Golden 3.0" playable treadplate deck elevation
DECK_THICK = 7.60             # Stout Z=0 drop-in treadplate deck
DECK_SEAT_GAP = 0.05          # Exact numerical clearance above corbel ledge -> 0.000000 @ dz=0!
LEDGE_Z = WALL_H_DECK - DECK_THICK - DECK_SEAT_GAP  # 68.55 mm corbel seat

# Unified Disciplined Fortress Roofline
CORNICE_Z = 75.8              # Bold continuous riveted horizontal cornice belt below battlements
EMBRASURE_SILL_Z = 83.6       # Crisp chamfered firing embrasure sill above deck
PARAPET_TOP_Z = 92.4          # Thickened squat armored chest-high parapet merlons
PIER_PEAK_Z = 94.6            # Disciplined +2.2 mm beveled armored pier caps

# Reinforced Heavy-Duty FDM Hidden Interior PIP Hinges (`knuckle_wall = 2.499 mm` >= 2.40 mm!)
R_SHAFT = 5.55
R_BAND = 5.88
R_PIN_BASE = 2.45
R_PIN_TIP = 0.55
CONE_H = 2.85
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_SHAFT + RADIAL_CLR  # 6.05 mm
HINGE_H = 66.8                # Terminates cleanly at Z=68.05 mm UNDERNEATH deck (ZERO poke-through!)

# Hidden Shadow-Line Seam & Hinge Positions (ZERO corner-bisecting seams!)
U_CUT_L = -32.8               # Disguised right inside Left Wing Mid-Buttress stepped cornice corbel reveal!
U_SEAM_R = +8.5               # Radial ray from H_R right BEHIND monolithic Right 120-deg Corner Buttress!
V_HL = +7.35                  # Tucked inside Left Wing interior (+5.1 mm solid exterior concrete cover!)
HY_R = +7.35                  # Tucked inside Right 120-deg corner (+5.1 mm solid exterior concrete cover!)
SEAM_GAP = 0.24               # Tight 0.48 mm disguised vertical shadow-line fold seam!

# Widened/Tall True Open-Sightline Blast-Hatch Doorways (Symmetric on Left & Right Wings!)
PORT_D0 = 11.8                # >= 0.61 mm solid jamb margin from H_R cylinder & 3.3 mm pier from U_SEAM_R!
PORT_D1 = 27.2                # 15.4 mm clear opening width
PORT_Z0 = 4.2
PORT_Z1 = 24.4                # 20.2 mm clear opening height

# 6-Point Interdigitated Deck Support Corbel & Landing Cleat Geometry
V_CORBEL_TIP = +7.85
V_BOSS = +5.90
V_CLEAT_TIP = +7.35
V_CLEAT_BOSS = +5.55


# ==============================================================================
# Custom Thick Bolted Industrial Blast-Hatch Shutter (Prints Flat Z=0, 0% ov52!)
# ==============================================================================
def _build_refinery_blast_hatch_shutter(
    clear_w: float,
    clear_h: float,
    plug_depth: float = 4.4,
    clearance: float = 0.42,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Thick bolted industrial vault blast-hatch shutter (`ov52 = 0.0%`, `islands = 1`, `Z0 > 260 mm^2`)."""
    pw = max(8.0, clear_w - 2.0 * clearance)
    ph = max(8.0, clear_h - 2.0 * clearance)
    pd = float(plug_depth)
    ch = 1.05
    hw = pw * 0.5

    poly = ensure_ccw([
        (-hw + ch, 0.0), (hw - ch, 0.0), (hw, ch), (hw, ph - ch),
        (hw - ch, ph), (-hw + ch, ph), (-hw, ph - ch), (-hw, ch),
    ])
    body = mf.Manifold.extrude(mf.CrossSection([poly]), pd)

    grooves: List[mf.Manifold] = [
        extrude_xz_profile([(-0.44, 0.40), (0.0, -0.58), (0.44, 0.40)], 1.6, ph - 1.6).translate([0.0, 0.0, pd]),
    ]
    for gy in (ph * 0.28, ph * 0.50, ph * 0.72):
        grooves.append(extrude_yz_profile([(-0.42, 0.40), (0.0, -0.55), (0.42, 0.40)], -hw + 1.6, hw - 1.6).translate([0.0, gy, pd]))
    body = batch_diff(body, grooves)

    adds: List[mf.Manifold] = []
    fw = 1.80
    adds.append(chamfered_z_prism(pw - 1.0, fw, 1.60, ch_xy=0.35, ch_top=0.40).translate([0.0, fw * 0.5 + 0.50, pd - 0.55]))
    adds.append(chamfered_z_prism(pw - 1.0, fw, 1.60, ch_xy=0.35, ch_top=0.40).translate([0.0, ph - fw * 0.5 - 0.50, pd - 0.55]))
    adds.append(chamfered_z_prism(fw, ph - 1.2, 1.60, ch_xy=0.35, ch_top=0.40).translate([-hw + fw * 0.5 + 0.50, ph * 0.5, pd - 0.55]))
    adds.append(chamfered_z_prism(fw, ph - 1.2, 1.60, ch_xy=0.35, ch_top=0.40).translate([+hw - fw * 0.5 - 0.50, ph * 0.5, pd - 0.55]))

    for ry in (ph * 0.25, ph * 0.50, ph * 0.75):
        adds.append(chamfered_z_prism(pw - 2.4, 2.20, 1.70, ch_xy=0.32, ch_top=0.40).translate([0.0, ry, pd - 0.55]))

    adds.append(chamfered_z_prism(3.5, 5.0, 1.95, ch_xy=0.45, ch_top=0.42).translate([0.0, ph * 0.50, pd - 0.55]))
    for bx in (-hw + 1.48, +hw - 1.48):
        for by in (2.2, ph * 0.50, ph - 2.2):
            adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.42, axis="+Z", anchor_mm=0.85).translate([bx, by, pd + 0.96]))
    for bx in (-hw * 0.45, +hw * 0.45):
        for by in (ph * 0.25, ph * 0.75):
            adds.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.40, axis="+Z", anchor_mm=0.85).translate([bx, by, pd + 1.04]))

    clip_m = mf.Manifold.extrude(mf.CrossSection([poly]), pd + 3.8).translate([0.0, 0.0, -0.4])
    flat_m = batch_union([body, batch_union(adds) ^ clip_m])

    cuts: List[mf.Manifold] = [
        box_xyz(-2.6, 2.6, -0.6, 1.8, pd - 0.45, pd + 3.2),
    ]
    slot_h = min(11.5, ph * 0.48)
    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.25)
        cuts.append(box_xyz(kx - 0.40, kx + 0.40, ph * 0.26, ph * 0.26 + slot_h, -0.5, pd + 3.2))
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# High-Resolution (64-Seg!) Industrial Architectural Primitives (<= 41 deg!)
# ==============================================================================
def _build_chiseled_armor_scar_cutter(
    x: float,
    y: float,
    z: float,
    length: float = 5.2,
    depth: float = 1.45,
    roll_deg: float = 28.0,
) -> mf.Manifold:
    """Support-free 40-deg chiseled V-wedge shrapnel impact gouge cutter for metal silo collars & pipe clamps!"""
    # Cross-section in YZ: 40-deg upper slope (`dz = 1.2 * depth`), sharp lower lip -> 0% overhang!
    yz = ensure_ccw([
        (-2.5, -depth * 0.65),
        (0.0, -depth * 0.55),
        (+depth, 0.0),
        (0.0, +depth * 1.20),
        (-2.5, +depth * 1.35),
    ])
    gouge = extrude_yz_profile(yz, -length * 0.5, length * 0.5)
    return gouge.rotate([0.0, roll_deg, 0.0]).translate([x, y, z])


def _build_pressure_half_silo(
    cx: float,
    v_wall: float,
    *,
    r_body: float = 10.2,
    v_center_offset: float = 2.05,
    z_cyl_top: float = 67.2,
    dome_h: float = 11.4,
    ring_zs: Sequence[float] = (16.5, 32.5, 48.5, 64.0, 67.2),
    n_seg: int = 64,
    add_collar_scar: bool = True,
    scar_sign: float = +1.0,
) -> mf.Manifold:
    """
    Cycle 5 Silky-Smooth 64-Segment High-Relief Refinery Pressure-Tank Half-Silo:
      - `n_seg = 64` circular segments & `18` spherical dome elevation rings (zero faceting at 2.2x macro!)
      - Beefed-up 2-tier flared bolted base pedestal + radial triangular anchor gussets
      - 5 thick bolted collar bands + crisp chiseled hard-surface shrapnel gouge on 1 collar ring!
    """
    vc = v_wall + v_center_offset
    parts: List[mf.Manifold] = []

    # 1. Beefed-up 2-tier flared bolted circular base pedestal + radial triangular anchor gussets (Z = 0..10.6 mm!)
    r_p0 = r_body + 2.45
    r_p1 = r_body + 1.65
    parts.append(mf.Manifold.cylinder(4.8, r_p0, r_p0, n_seg).translate([cx, vc, 0.0]))
    parts.append(mf.Manifold.cylinder(1.5, r_p0, r_p1, n_seg).translate([cx, vc, 4.75]))
    parts.append(mf.Manifold.cylinder(2.6, r_p1, r_p1, n_seg).translate([cx, vc, 6.20]))
    parts.append(mf.Manifold.cylinder(1.4, r_p1, r_body, n_seg).translate([cx, vc, 8.75]))
    for deg in (-66.0, -44.0, -22.0, 0.0, +22.0, +44.0, +66.0):
        rad = math.radians(deg)
        rx = cx + r_p0 * math.sin(rad)
        ry = vc - r_p0 * math.cos(rad)
        parts.append(support_free_hex_bolt(r_base=0.92, proud_mm=0.52, axis="-Y", anchor_mm=1.1).rotate([0, 0, deg]).translate([rx, ry, 2.5]))
        if abs(deg) in (0.0, 44.0):
            g_yz = [(-(r_body - 0.6), 4.4), (-(r_p0 - 0.15), 4.4), (-(r_p0 - 0.35), 6.2), (-(r_body - 0.1), 11.4), (-(r_body - 0.6), 11.4)]
            parts.append(extrude_yz_profile(g_yz, -0.85, +0.85).rotate([0.0, 0.0, deg]).translate([cx, vc, 0.0]))

    # 2. Silky 64-segment cylindrical pressure tank barrel
    parts.append(mf.Manifold.cylinder(z_cyl_top, r_body, r_body, n_seg).translate([cx, vc, 0.0]))

    # 3. 5 Thick 64-segment bolted horizontal flange collar bands + 9 crisp radial hex rivets each!
    for rz in ring_zs:
        is_crown = (abs(rz - z_cyl_top) < 1.0)
        band_h = 2.4 if is_crown else 2.9
        rr = r_body + (1.10 if is_crown else 1.28)
        bh_u = (rr - r_body) * 1.22
        parts.append(mf.Manifold.cylinder(bh_u, r_body - 0.15, rr, n_seg).translate([cx, vc, rz - band_h * 0.5 - bh_u]))
        parts.append(mf.Manifold.cylinder(band_h, rr, rr, n_seg).translate([cx, vc, rz - band_h * 0.5]))
        parts.append(mf.Manifold.cylinder(bh_u * 0.72, rr, r_body - 0.15, n_seg).translate([cx, vc, rz + band_h * 0.5 - 0.02]))
        for deg in (-74.0, -56.0, -38.0, -19.0, 0.0, 19.0, 38.0, 56.0, 74.0):
            rad = math.radians(deg)
            rx = cx + rr * math.sin(rad)
            ry = vc - rr * math.cos(rad)
            bolt = support_free_hex_bolt(r_base=0.90, proud_mm=0.52, axis="-Y", anchor_mm=1.0, sides=6)
            parts.append(bolt.rotate([0.0, 0.0, deg]).translate([rx, ry, rz]))

    # 4. Crisp vertical flanged armor seam ribs flanking tank barrel
    for deg in (-42.0, +42.0):
        rad = math.radians(deg)
        sx = cx + (r_body - 0.25) * math.sin(rad)
        sy = vc - (r_body - 0.25) * math.cos(rad)
        parts.append(chamfered_z_prism(1.55, 1.30, z_cyl_top - 8.0, ch_xy=0.30, ch_top=0.45).rotate([0, 0, deg]).translate([sx, sy, 7.5]))

    # 5. Ultra-smooth 64-seg x 18-ring hemispherical pressure dome cap (0% overhang, zero faceting!)
    dome_rings: List[np.ndarray] = []
    angs = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(angs), np.sin(angs)
    n_el = 18
    for k in range(n_el):
        t = k / float(n_el - 1)
        phi = t * (math.pi * 0.496)
        rk = max(0.30, r_body * math.cos(phi))
        zk = z_cyl_top - 0.2 + dome_h * math.sin(phi)
        dome_rings.append(np.stack([cx + rk * ca, vc + rk * sa, np.full(n_seg, zk)], axis=-1))
    parts.append(loft_rings_manifold(dome_rings, cap_start=True, cap_end=True))

    # 6. Bold 32-segment top circular pressure-relief cap & hex crown nut
    z_apex = z_cyl_top - 0.2 + dome_h
    parts.append(mf.Manifold.cylinder(1.5, 4.1, 3.3, 32).translate([cx, vc, z_apex - 0.95]))
    parts.append(mf.Manifold.cylinder(1.3, 2.1, 1.5, 6).translate([cx, vc, z_apex + 0.45]))

    raw = batch_union(parts)
    # Subtle crisp chiseled shrapnel ricochet gouge across one collar band + barrel flank!
    if add_collar_scar:
        ang_s = math.radians(scar_sign * 26.0)
        sx_sc = cx + (r_body + 1.0) * math.sin(ang_s)
        sy_sc = vc - (r_body + 1.0) * math.cos(ang_s)
        scar1 = _build_chiseled_armor_scar_cutter(0.0, 0.0, 0.0, length=5.4, depth=1.35, roll_deg=scar_sign * 24.0)
        scar1 = scar1.rotate([0.0, 0.0, scar_sign * 26.0]).translate([sx_sc, sy_sc, 48.5])
        scar2 = _build_chiseled_armor_scar_cutter(0.0, 0.0, 0.0, length=4.2, depth=1.10, roll_deg=-scar_sign * 32.0)
        scar2 = scar2.rotate([0.0, 0.0, -scar_sign * 18.0]).translate([cx - (r_body + 0.9) * math.sin(math.radians(18.0)) * scar_sign, vc - (r_body + 0.9) * math.cos(math.radians(18.0)), 32.5])
        raw = batch_diff(raw, [scar1, scar2])

    clip = box_xyz(cx - r_p0 - 3.0, cx + r_p0 + 3.0, v_wall - r_p0 - 4.0, v_wall + 4.8, 0.0, z_apex + 4.0)
    return raw ^ clip


def _build_twin_pipe_manifold(
    x_pipe1: float,
    x_pipe2: float,
    v_wall: float,
    *,
    z_bot: float = 16.5,
    z_top: float = 68.5,
    r_pipe: float = 2.20,
    clamp_zs: Sequence[float] = (26.0, 44.0, 60.0),
    add_pipe_scar: bool = True,
) -> mf.Manifold:
    """High-res 32-seg twin vertical flanged pipe risers with 2-tier stepped brackets, union nuts & battle scar!"""
    parts: List[mf.Manifold] = []
    cy = v_wall - r_pipe * 1.15
    r_fl = r_pipe + 0.85
    bv = 0.85 * 1.22
    n_p = 32

    def _elbow_socket(px: float, z_joint: float, is_top: bool) -> mf.Manifold:
        ep: List[mf.Manifold] = []
        fl_z = z_joint + (r_pipe * 0.95 if is_top else -r_pipe * 0.95)
        ep.append(support_free_hex_bolt(r_base=r_pipe + 1.45, proud_mm=1.25, axis="-Y", anchor_mm=1.6, sides=16).translate([px, v_wall, fl_z]))
        for dx_b, dz_b in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
            ep.append(support_free_hex_bolt(r_base=0.58, proud_mm=0.38, axis="-Y", anchor_mm=0.9).translate([px + dx_b * (r_pipe + 0.72), v_wall - 1.05, fl_z + dz_b * (r_pipe + 0.72)]))
        if not is_top:
            el_h = (v_wall - (cy - r_pipe)) * 1.20
            r0 = np.asarray([[px - r_pipe * 0.88, v_wall + 1.4, z_joint - el_h],
                             [px + r_pipe * 0.88, v_wall + 1.4, z_joint - el_h],
                             [px + r_pipe * 0.88, v_wall - 0.2, z_joint - el_h],
                             [px - r_pipe * 0.88, v_wall - 0.2, z_joint - el_h]], dtype=np.float64)
            r1 = np.asarray([[px - r_pipe * 0.98, v_wall + 1.4, z_joint],
                             [px + r_pipe * 0.98, v_wall + 1.4, z_joint],
                             [px + r_pipe * 0.98, cy - r_pipe, z_joint],
                             [px - r_pipe * 0.98, cy - r_pipe, z_joint]], dtype=np.float64)
            r2 = np.asarray([[px - r_pipe * 0.98, v_wall + 1.4, z_joint + 2.0],
                             [px + r_pipe * 0.98, v_wall + 1.4, z_joint + 2.0],
                             [px + r_pipe * 0.98, cy - r_pipe, z_joint + 2.0],
                             [px - r_pipe * 0.98, cy - r_pipe, z_joint + 2.0]], dtype=np.float64)
            ep.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))
            ep.append(mf.Manifold.cylinder(2.2, r_fl + 0.22, r_fl + 0.22, 8).rotate([0, 0, 22.5]).translate([px, cy, z_joint + 0.8]))
        else:
            r0 = np.asarray([[px - r_pipe * 0.98, v_wall + 1.4, z_joint - 1.6],
                             [px + r_pipe * 0.98, v_wall + 1.4, z_joint - 1.6],
                             [px + r_pipe * 0.98, cy - r_pipe, z_joint - 1.6],
                             [px - r_pipe * 0.98, cy - r_pipe, z_joint - 1.6]], dtype=np.float64)
            r1 = np.asarray([[px - r_pipe * 0.98, v_wall + 1.4, z_joint + r_pipe * 0.6],
                             [px + r_pipe * 0.98, v_wall + 1.4, z_joint + r_pipe * 0.6],
                             [px + r_pipe * 0.98, cy - r_pipe * 0.45, z_joint + r_pipe * 0.6],
                             [px - r_pipe * 0.98, cy - r_pipe * 0.45, z_joint + r_pipe * 0.6]], dtype=np.float64)
            r2 = np.asarray([[px - r_pipe * 0.92, v_wall + 1.4, z_joint + r_pipe * 1.9],
                             [px + r_pipe * 0.92, v_wall + 1.4, z_joint + r_pipe * 1.9],
                             [px + r_pipe * 0.92, v_wall - 0.8, z_joint + r_pipe * 1.9],
                             [px - r_pipe * 0.92, v_wall - 0.8, z_joint + r_pipe * 1.9]], dtype=np.float64)
            ep.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))
            ep.append(mf.Manifold.cylinder(2.2, r_fl + 0.22, r_fl + 0.22, 8).rotate([0, 0, 22.5]).translate([px, cy, z_joint - 2.4]))
        return batch_union(ep)

    for px in (x_pipe1, x_pipe2):
        parts.append(_elbow_socket(px, z_bot, is_top=False))
        parts.append(_elbow_socket(px, z_top, is_top=True))
        parts.append(mf.Manifold.cylinder(z_top - z_bot, r_pipe, r_pipe, n_p).translate([px, cy, z_bot]))
        parts.append(box_xyz(px - r_pipe * 0.72, px + r_pipe * 0.72, cy, v_wall + 1.4, z_bot, z_top))
        for cz in clamp_zs:
            parts.append(mf.Manifold.cylinder(bv, r_pipe - 0.1, r_fl, n_p).translate([px, cy, cz - 1.25 - bv]))
            parts.append(mf.Manifold.cylinder(2.5, r_fl, r_fl, n_p).translate([px, cy, cz - 1.25]))
            parts.append(mf.Manifold.cylinder(bv * 0.8, r_fl, r_pipe - 0.1, n_p).translate([px, cy, cz + 1.23]))
            parts.append(beveled_y_plate(px - 0.95, px + 0.95, cz - 1.05, cz + 1.05, cy - r_fl + 0.25, proud_mm=0.68, outward_sign=-1.0, anchor_mm=1.2))

    xm = 0.5 * (x_pipe1 + x_pipe2)
    xa, xb = min(x_pipe1, x_pipe2) - r_fl - 2.0, max(x_pipe1, x_pipe2) + r_fl + 2.0
    for cz in clamp_zs:
        parts.append(beveled_y_plate(xa, xb, cz - 2.8, cz + 2.8, v_wall, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.5))
        parts.append(beveled_y_plate(xa + 1.2, xb - 1.2, cz - 1.65, cz + 1.65, v_wall - 1.15, proud_mm=r_pipe * 0.85, outward_sign=-1.0, anchor_mm=1.4))
        for bx in (xa + 1.1, xm, xb - 1.1):
            bp_y = v_wall - (1.20 if bx != xm else (1.15 + r_pipe * 0.80))
            parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.42, axis="-Y", anchor_mm=0.95).translate([bx, bp_y, cz]))

    res = batch_union(parts)
    if add_pipe_scar:
        # Subtle crisp chiseled glancing battle gouge across middle clamp & outer pipe shaft!
        p_scar = _build_chiseled_armor_scar_cutter(x_pipe2, cy - r_pipe, 52.0, length=4.8, depth=1.15, roll_deg=-26.0)
        res = res - p_scar
    return res


def _build_sloped_triangular_buttress(
    cx: float,
    v_wall: float,
    *,
    width_mm: float = 8.4,
    z_top: float = PIER_PEAK_Z,
    foot_proud: float = 5.8,
    mid_proud: float = 2.8,
    top_proud: float = 2.5,
) -> mf.Manifold:
    """Deepened Stepped-Plinth & Flared-Capital Triangular Armored Buttress Pier."""
    hw = width_mm * 0.5
    parts: List[mf.Manifold] = []

    r_p0 = np.asarray([[cx - hw - 1.6, v_wall + 1.8, 0.0], [cx + hw + 1.6, v_wall + 1.8, 0.0],
                       [cx + hw + 1.1, v_wall - foot_proud, 0.0], [cx - hw - 1.1, v_wall - foot_proud, 0.0]], dtype=np.float64)
    r_p1 = np.asarray([[cx - hw - 1.6, v_wall + 1.8, 5.4], [cx + hw + 1.6, v_wall + 1.8, 5.4],
                       [cx + hw + 1.0, v_wall - foot_proud + 0.15, 5.4], [cx - hw - 1.0, v_wall - foot_proud + 0.15, 5.4]], dtype=np.float64)
    r_p2 = np.asarray([[cx - hw - 1.0, v_wall + 1.8, 7.2], [cx + hw + 1.0, v_wall + 1.8, 7.2],
                       [cx + hw + 0.5, v_wall - foot_proud + 1.15, 7.2], [cx - hw - 0.5, v_wall - foot_proud + 1.15, 7.2]], dtype=np.float64)
    r_p3 = np.asarray([[cx - hw - 0.9, v_wall + 1.8, 11.4], [cx + hw + 0.9, v_wall + 1.8, 11.4],
                       [cx + hw + 0.4, v_wall - foot_proud + 1.25, 11.4], [cx - hw - 0.4, v_wall - foot_proud + 1.25, 11.4]], dtype=np.float64)
    r_mid = np.asarray([[cx - hw - 0.15, v_wall + 1.8, 34.5], [cx + hw + 0.15, v_wall + 1.8, 34.5],
                        [cx + hw - 0.45, v_wall - mid_proud, 34.5], [cx - hw + 0.45, v_wall - mid_proud, 34.5]], dtype=np.float64)
    parts.append(loft_rings_manifold([r_p0, r_p1, r_p2, r_p3, r_mid], cap_start=True, cap_end=True))

    keel_yz = [
        (v_wall + 1.2, 0.0),
        (v_wall - foot_proud - 0.75, 0.0),
        (v_wall - foot_proud - 0.55, 6.4),
        (v_wall - mid_proud - 0.40, 34.0),
        (v_wall + 1.2, 34.0),
    ]
    parts.append(extrude_yz_profile(keel_yz, cx - 1.55, cx + 1.55))

    r3 = np.asarray([[cx - hw, v_wall + 1.8, 33.0], [cx + hw, v_wall + 1.8, 33.0],
                     [cx + hw - 0.4, v_wall - mid_proud, 33.0], [cx - hw + 0.4, v_wall - mid_proud, 33.0]], dtype=np.float64)
    r4 = np.asarray([[cx - hw, v_wall + 1.8, 72.5], [cx + hw, v_wall + 1.8, 72.5],
                     [cx + hw - 0.5, v_wall - top_proud, 72.5], [cx - hw + 0.5, v_wall - top_proud, 72.5]], dtype=np.float64)
    parts.append(loft_rings_manifold([r3, r4], cap_start=True, cap_end=True))

    cap_proud = top_proud + 1.55
    r_c0 = np.asarray([[cx - hw - 0.2, v_wall + 1.8, 71.0], [cx + hw + 0.2, v_wall + 1.8, 71.0],
                       [cx + hw - 0.3, v_wall - top_proud, 71.0], [cx - hw + 0.3, v_wall - top_proud, 71.0]], dtype=np.float64)
    r_c1 = np.asarray([[cx - hw - 1.1, v_wall + 1.8, 74.6], [cx + hw + 1.1, v_wall + 1.8, 74.6],
                       [cx + hw + 0.6, v_wall - cap_proud, 74.6], [cx - hw - 0.6, v_wall - cap_proud, 74.6]], dtype=np.float64)
    r_c2 = np.asarray([[cx - hw - 1.1, v_wall + 1.8, 78.2], [cx + hw + 1.1, v_wall + 1.8, 78.2],
                       [cx + hw + 0.6, v_wall - cap_proud, 78.2], [cx - hw - 0.6, v_wall - cap_proud, 78.2]], dtype=np.float64)
    r_c3 = np.asarray([[cx - hw - 0.3, v_wall + 1.8, 79.8], [cx + hw + 0.3, v_wall + 1.8, 79.8],
                       [cx + hw - 0.2, v_wall - top_proud - 0.4, 79.8], [cx - hw + 0.2, v_wall - top_proud - 0.4, 79.8]], dtype=np.float64)
    parts.append(loft_rings_manifold([r_c0, r_c1, r_c2, r_c3], cap_start=True, cap_end=True))
    for sx in (-hw * 0.55, 0.0, +hw * 0.55):
        parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.40, axis="-Y", anchor_mm=0.95).translate([cx + sx, v_wall - cap_proud + 0.05, 76.4]))

    parts.append(beveled_y_plate(cx - hw + 0.05, cx + hw - 0.05, 78.0, z_top, v_wall, proud_mm=top_proud + 0.55, outward_sign=-1.0, anchor_mm=1.8))
    crown_yz = [
        (V_INT_CORE, z_top - 2.8),
        (V_INT_CORE, z_top),
        (v_wall - top_proud - 0.45, z_top),
        (v_wall - top_proud - 1.35, z_top - 1.05),
        (v_wall - top_proud - 1.35, z_top - 2.25),
        (v_wall - top_proud - 0.25, z_top - 3.65),
        (V_INT_CORE, z_top - 3.65),
    ]
    parts.append(extrude_yz_profile(crown_yz, cx - hw - 0.40, cx + hw + 0.40))

    parts.append(beveled_y_plate(cx - hw - 0.80, cx + hw + 0.80, 32.5, 37.5, v_wall - mid_proud + 0.20, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.8))
    for sx in (-hw * 0.48, +hw * 0.48):
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis="-Y", anchor_mm=0.9).translate([cx + sx, v_wall - mid_proud - 0.80, 35.0]))

    res = batch_union(parts)
    if z_top >= 88.0:
        res = res - box_xyz(cx - 1.15, cx + 1.15, v_wall - top_proud - 1.8, v_wall - top_proud + 0.40, 80.5, z_top - 3.5)
    return res


def _build_seam_disguise_corbel_lip(u_edge: float, side_sign: float, v_wall: float) -> mf.Manifold:
    """
    Cycle 5 Stepped Architectural Corbel Flange disguising the deployed fold seam through
    the horizontal cornice & parapet frieze as an intentional bolted expansion-joint bracket!
    Strictly stays on the `side_sign` side of `u_edge` -> 0.000 mm^3 fold clash!
    """
    ua = u_edge if side_sign > 0 else u_edge - 2.2
    ub = u_edge + 2.2 if side_sign > 0 else u_edge
    parts = [
        # Stepped cornice corbel lug (`Z = 71.5 .. 79.2 mm`)
        beveled_y_plate(ua, ub, 71.5, 79.2, v_wall, proud_mm=2.95, outward_sign=-1.0, anchor_mm=1.5),
        # Subtle vertical parapet expansion-joint rib (`Z = 79.0 .. 90.0 mm`)
        beveled_y_plate(ua, ub, 79.0, 90.2, V_EXT_PARAPET, proud_mm=0.85, outward_sign=-1.0, anchor_mm=1.3),
        support_free_hex_bolt(r_base=0.58, proud_mm=0.35, axis="-Y", anchor_mm=0.9).translate([0.5 * (ua + ub), v_wall - 2.85, 75.5]),
    ]
    return batch_union(parts)


def _build_sloped_door_flank_rib(cx: float, v_wall: float, *, z_top: float = 34.0, foot_proud: float = 3.6) -> mf.Manifold:
    """Compact sloped triangular armor rib flanking blast-hatch doorways & corner seams."""
    yz = [
        (v_wall + 1.4, 0.0),
        (v_wall - foot_proud, 0.0),
        (v_wall - foot_proud * 0.88, 7.6),
        (v_wall - 1.25, z_top - 2.5),
        (v_wall, z_top),
        (v_wall + 1.4, z_top),
    ]
    return extrude_yz_profile(yz, cx - 1.50, cx + 1.50)


def _build_flared_plinth_skirt(u0: float, u1: float, v_wall: float) -> mf.Manifold:
    """Continuous 2-tier stepped foundation plinth (`3.45 mm` proud, crisp shadow reveal)."""
    yz = [
        (v_wall + 1.8, 0.0),
        (v_wall - 3.45, 0.0),
        (v_wall - 3.35, 5.2),
        (v_wall - 2.15, 6.8),
        (v_wall - 2.05, 9.4),
        (v_wall, 11.8),
        (v_wall + 1.8, 11.8),
    ]
    base = extrude_yz_profile(yz, u0, u1)
    rev = extrude_yz_profile([(v_wall - 2.5, -0.45), (v_wall - 1.65, 0.0), (v_wall - 2.5, +0.45)], u0 - 1.0, u1 + 1.0).translate([0.0, 0.0, 6.9])
    return base - rev


def _build_armored_vent_manifold_housing(
    cx: float,
    v_wall: float,
    *,
    width_mm: float = 18.2,
    z0: float = 40.5,
    z1: float = 55.2,
    z_belt: float = CORNICE_Z,
    vent_side: float = +1.0,
) -> mf.Manifold:
    """Chunky protruding 4.95 mm armored vent/manifold housing (32-seg gauges/wheels + sharpened conduit standoffs!)."""
    hw = width_mm * 0.5
    base_proud = 3.55
    rim_proud = 1.40
    z_mid = 0.5 * (z0 + z1)
    y_back = v_wall - base_proud
    y_rim = y_back - rim_proud

    parts: List[mf.Manifold] = [
        beveled_y_plate(cx - hw, cx + hw, z0, z1, v_wall, proud_mm=base_proud, outward_sign=-1.0, anchor_mm=1.8),
        beveled_y_plate(cx - hw + 0.4, cx + hw - 0.4, z1 - 2.35, z1 - 0.35, y_back + 0.15, proud_mm=rim_proud, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(cx - hw + 0.4, cx + hw - 0.4, z0 + 0.35, z0 + 2.35, y_back + 0.15, proud_mm=rim_proud, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(cx - hw + 0.4, cx - hw + 2.35, z0 + 0.4, z1 - 0.4, y_back + 0.15, proud_mm=rim_proud, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(cx + hw - 2.35, cx + hw - 0.4, z0 + 0.4, z1 - 0.4, y_back + 0.15, proud_mm=rim_proud, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(cx - 0.85, cx + 0.85, z0 + 1.8, z1 - 1.8, y_back + 0.15, proud_mm=rim_proud * 0.82, outward_sign=-1.0, anchor_mm=1.2),
    ]

    gx_L = cx - hw * 0.44
    rim_L_out = support_free_hex_bolt(r_base=3.45, proud_mm=1.55, axis="-Y", anchor_mm=1.4, sides=32).translate([gx_L, y_back + 0.10, z_mid])
    rim_L_bore = mf.Manifold.cylinder(3.2, 2.25, 1.95, 32).rotate([90, 0, 0]).translate([gx_L, y_back + 0.15, z_mid])
    hub_L = support_free_hex_bolt(r_base=1.10, proud_mm=1.65, axis="-Y", anchor_mm=1.3, sides=6).translate([gx_L, y_back + 0.10, z_mid])
    spokes_L = [
        beveled_y_plate(-2.9, 2.9, -0.52, 0.52, y_back - 0.25, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.2)
        .rotate([0.0, ang, 0.0]).translate([gx_L, 0.0, z_mid])
        for ang in (0.0, 90.0)
    ]
    parts.append(batch_union([rim_L_out - rim_L_bore, hub_L, *spokes_L]))

    gx_R = cx + hw * 0.44
    rim_R_out = support_free_hex_bolt(r_base=3.35, proud_mm=1.50, axis="-Y", anchor_mm=1.4, sides=32).translate([gx_R, y_back + 0.10, z_mid])
    rim_R_bore = mf.Manifold.cylinder(3.0, 2.25, 1.95, 32).rotate([90, 0, 0]).translate([gx_R, y_back - 0.10, z_mid])
    hub_R = support_free_hex_bolt(r_base=0.95, proud_mm=1.25, axis="-Y", anchor_mm=1.2, sides=8).translate([gx_R, y_back + 0.10, z_mid])
    needle_R = beveled_y_plate(-0.35, 2.05, -0.40, 0.40, y_back - 0.15, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.0).rotate([0.0, 38.0, 0.0]).translate([gx_R, 0.0, z_mid])
    parts.append(batch_union([rim_R_out - rim_R_bore, hub_R, needle_R]))

    for sx in (-hw + 1.38, 0.0, +hw - 1.38):
        for sz in (z0 + 1.35, z1 - 1.35):
            parts.append(support_free_hex_bolt(r_base=0.66, proud_mm=0.40, axis="-Y", anchor_mm=1.0).translate([cx + sx, y_rim + 0.25, sz]))
    for sx in (-hw + 1.38, +hw - 1.38):
        parts.append(support_free_hex_bolt(r_base=0.66, proud_mm=0.40, axis="-Y", anchor_mm=1.0).translate([cx + sx, y_rim + 0.25, z_mid]))

    # 4 High-res 20-seg vertical flanged conduit risers + mid-span wall-standoff clamp bar!
    for px in np.linspace(cx - hw * 0.58, cx + hw * 0.58, 4):
        parts.append(mf.Manifold.cylinder(z_belt - (z1 - 1.4), 1.15, 1.15, 20).translate([float(px), v_wall - 1.15, z1 - 1.4]))
        parts.append(box_xyz(float(px) - 0.88, float(px) + 0.88, v_wall - 1.15, v_wall + 1.2, z1 - 1.4, z_belt))
        parts.append(mf.Manifold.cylinder(1.6, 1.56, 1.56, 6).translate([float(px), v_wall - 1.15, z1 + 0.2]))
        parts.append(mf.Manifold.cylinder(1.6, 1.56, 1.56, 6).translate([float(px), v_wall - 1.15, z_belt - 3.4]))
    parts.append(beveled_y_plate(cx - hw * 0.72, cx + hw * 0.72, 62.5, 65.2, v_wall, proud_mm=1.75, outward_sign=-1.0, anchor_mm=1.4))

    vx = cx + vent_side * (hw + 2.2)
    vz = z1 + 6.4
    v_ring = support_free_hex_bolt(r_base=2.95, proud_mm=1.35, axis="-Y", anchor_mm=1.2, sides=24).translate([vx, v_wall, vz])
    v_bore = mf.Manifold.cylinder(2.2, 1.95, 1.75, 24).rotate([90, 0, 0]).translate([vx, v_wall - 0.25, vz])
    v_bars = [beveled_y_plate(-2.0, 2.0, -0.36, 0.36, v_wall - 0.75, proud_mm=0.58, outward_sign=-1.0, anchor_mm=0.9).translate([vx, 0.0, vz + dz]) for dz in (-1.15, 0.0, 1.15)]
    parts.append(batch_union([v_ring - v_bore, *v_bars]))

    parts.append(build_support_free_wall_conduit_x(cx - hw - 3.2, cx + hw + 3.2, v_wall, z0 - 3.2, radius=1.25, outward_sign=-1.0, n_clamps=3))
    return batch_union(parts)


def _build_center_vent_and_junction(cx_vent: float, cx_junc: float, v_wall: float) -> mf.Manifold:
    """
    Cycle 5 Sharpened Macro Left Control Bay (2.2x Macro!):
      - Deeply recessed additive-bezel 6-slat louver vent + 32-seg recessed dual-dial control box
      - High-res 20-seg auxiliary conduits with sharpened stepped wall-standoff saddle clips & hex gland nuts!
    """
    parts: List[mf.Manifold] = []

    vw, z0, z1 = 11.8, 40.2, 59.0
    hw_v = vw * 0.5
    y_vb = v_wall - 1.65
    y_vr = y_vb - 1.15
    parts.extend([
        beveled_y_plate(cx_vent - hw_v, cx_vent + hw_v, z0, z1, v_wall, proud_mm=1.65, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(cx_vent - hw_v + 0.2, cx_vent + hw_v - 0.2, z1 - 1.9, z1 - 0.2, y_vb + 0.15, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_vent - hw_v + 0.2, cx_vent + hw_v - 0.2, z0 + 0.2, z0 + 1.9, y_vb + 0.15, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_vent - hw_v + 0.2, cx_vent - hw_v + 1.85, z0 + 0.3, z1 - 0.3, y_vb + 0.15, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_vent + hw_v - 1.85, cx_vent + hw_v - 0.2, z0 + 0.3, z1 - 0.3, y_vb + 0.15, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.2),
    ])
    for sz in np.linspace(z0 + 2.8, z1 - 2.8, 6):
        parts.append(beveled_y_plate(cx_vent - hw_v + 1.75, cx_vent + hw_v - 1.75, float(sz) - 0.72, float(sz) + 0.72, y_vb + 0.05, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.1))
    for sx in (-hw_v + 1.05, +hw_v - 1.05):
        for sz in (z0 + 1.15, 0.5 * (z0 + z1), z1 - 1.15):
            parts.append(support_free_hex_bolt(r_base=0.56, proud_mm=0.35, axis="-Y", anchor_mm=0.9).translate([cx_vent + sx, y_vr + 0.20, sz]))

    jw, jz0, jz1 = 8.8, 14.0, 28.8
    hw_j = jw * 0.5
    y_jb = v_wall - 2.15
    y_jr = y_jb - 1.05
    parts.extend([
        beveled_y_plate(cx_junc - hw_j, cx_junc + hw_j, jz0, jz1, v_wall, proud_mm=2.15, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(cx_junc - hw_j + 0.2, cx_junc + hw_j - 0.2, jz1 - 1.55, jz1 - 0.2, y_jb + 0.15, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_junc - hw_j + 0.2, cx_junc + hw_j - 0.2, jz0 + 0.2, jz0 + 1.55, y_jb + 0.15, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_junc - hw_j + 0.2, cx_junc - hw_j + 1.55, jz0 + 0.2, jz1 - 0.2, y_jb + 0.15, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_junc + hw_j - 1.55, cx_junc + hw_j - 0.2, jz0 + 0.2, jz1 - 0.2, y_jb + 0.15, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(cx_junc - hw_j + 1.4, cx_junc + hw_j - 1.4, 0.5 * (jz0 + jz1) - 0.55, 0.5 * (jz0 + jz1) + 0.55, y_jb + 0.15, proud_mm=0.80, outward_sign=-1.0, anchor_mm=1.0),
    ])
    for dz, ang in ((jz0 + 4.0, 35.0), (jz1 - 4.0, -40.0)):
        d_out = support_free_hex_bolt(r_base=2.15, proud_mm=1.10, axis="-Y", anchor_mm=1.2, sides=32).translate([cx_junc, y_jb + 0.10, dz])
        d_bore = mf.Manifold.cylinder(2.2, 1.38, 1.18, 32).rotate([90, 0, 0]).translate([cx_junc, y_jb - 0.05, dz])
        d_pin = support_free_hex_bolt(r_base=0.65, proud_mm=0.85, axis="-Y", anchor_mm=1.0, sides=8).translate([cx_junc, y_jb + 0.10, dz])
        d_ndl = beveled_y_plate(-0.25, 1.35, -0.32, 0.32, y_jb - 0.10, proud_mm=0.72, outward_sign=-1.0, anchor_mm=0.9).rotate([0, ang, 0]).translate([cx_junc, 0.0, dz])
        parts.append(batch_union([d_out - d_bore, d_pin, d_ndl]))
    for sx in (-hw_j + 0.92, +hw_j - 0.92):
        for sz in (jz0 + 0.92, jz1 - 0.92):
            parts.append(support_free_hex_bolt(r_base=0.52, proud_mm=0.34, axis="-Y", anchor_mm=0.9).translate([cx_junc + sx, y_jr + 0.22, sz]))

    # High-res 20-seg auxiliary conduits + sharpened stepped standoff saddle brackets & hex pipe-gland nuts!
    for px in (cx_junc - 1.9, cx_junc + 1.9):
        parts.append(mf.Manifold.cylinder(z0 - jz1 + 2.6, 1.05, 1.05, 20).translate([px, v_wall - 1.05, jz1 - 1.2]))
        parts.append(box_xyz(px - 0.80, px + 0.80, v_wall - 1.05, v_wall + 1.2, jz1 - 1.2, z0 + 1.2))
        parts.append(mf.Manifold.cylinder(1.6, 1.50, 1.50, 6).translate([px, v_wall - 1.05, jz1 + 0.1]))
        parts.append(mf.Manifold.cylinder(1.6, 1.50, 1.50, 6).translate([px, v_wall - 1.05, z0 - 1.7]))
        parts.append(mf.Manifold.cylinder(jz0 - 3.8, 1.05, 1.05, 20).translate([px, v_wall - 1.05, 4.2]))
        parts.append(box_xyz(px - 0.80, px + 0.80, v_wall - 1.05, v_wall + 1.2, 4.2, jz0 + 0.8))
        parts.append(mf.Manifold.cylinder(1.6, 1.50, 1.50, 6).translate([px, v_wall - 1.05, jz0 - 1.6]))

    # Crisp 2-tier standoff saddle clips anchoring vertical & horizontal auxiliary conduits!
    for cz in (34.8, 9.2):
        parts.append(beveled_y_plate(cx_junc - 3.8, cx_junc + 3.8, cz - 1.55, cz + 1.55, v_wall, proud_mm=1.85, outward_sign=-1.0, anchor_mm=1.4))
        parts.append(support_free_hex_bolt(r_base=0.52, proud_mm=0.35, axis="-Y", anchor_mm=0.9).translate([cx_junc, v_wall - 1.75, cz]))
    parts.append(build_support_free_wall_conduit_x(cx_junc - 2.2, cx_junc + 14.5, v_wall, 6.4, radius=1.12, outward_sign=-1.0, n_clamps=3))
    parts.append(build_support_free_wall_conduit_x(cx_junc + 0.8, cx_junc + 14.5, v_wall, 10.6, radius=1.08, outward_sign=-1.0, n_clamps=3))
    return batch_union(parts)


def _build_blast_port_surround(
    u_center: float,
    v_wall: float,
    v_int: float,
    port_w: float,
    z0: float,
    z1: float,
) -> mf.Manifold:
    """
    Cycle 5 Dual-Sided Armored Blast-Port Surround:
      - Exterior: crisp 2-tier stepped recessed armored portal jambs + bolted bulkhead plate + flank ribs
      - Interior: crisp beveled interior bulkhead doorway frame collar (so Panel 2 clearly reads as an
        openable armored doorway with recessed blast hatch, NEVER a blind concrete wall!).
    """
    hw = port_w * 0.5
    fw = 2.7
    parts: List[mf.Manifold] = [
        # Exterior 2-tier stepped portal frame
        beveled_y_plate(u_center - hw - fw, u_center - hw - 0.4, z0 - 2.0, z1 + 2.8, v_wall, proud_mm=2.55, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(u_center + hw + 0.4, u_center + hw + fw, z0 - 2.0, z1 + 2.8, v_wall, proud_mm=2.55, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - fw - 0.6, u_center + hw + fw + 0.6, z1 + 0.4, z1 + 3.6, v_wall, proud_mm=2.85, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - fw - 0.6, u_center + hw + fw + 0.6, max(0.0, z0 - 3.0), z0 - 0.2, v_wall, proud_mm=2.65, outward_sign=-1.0, anchor_mm=1.6),
        beveled_y_plate(u_center - hw - 1.1, u_center - hw + 0.2, z0 - 0.6, z1 + 1.0, v_wall, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(u_center + hw - 0.2, u_center + hw + 1.1, z0 - 0.6, z1 + 1.0, v_wall, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(u_center - hw - 1.1, u_center + hw + 1.1, z1 - 0.2, z1 + 1.1, v_wall, proud_mm=1.45, outward_sign=-1.0, anchor_mm=1.5),
        beveled_y_plate(u_center - hw - 1.1, u_center + hw + 1.1, max(0.0, z0 - 0.9), z0 + 0.2, v_wall, proud_mm=1.40, outward_sign=-1.0, anchor_mm=1.5),
        _build_sloped_door_flank_rib(u_center - hw - fw - 0.3, v_wall, z_top=z1 + 5.8, foot_proud=3.6),
        _build_sloped_door_flank_rib(u_center + hw + fw + 0.3, v_wall, z_top=z1 + 5.8, foot_proud=3.6),
        # Interior beveled armored doorway frame collar (`proud = 1.15 mm` on V_INT_CORE -> crisp Panel 2 read!)
        beveled_y_plate(u_center - hw - 2.2, u_center - hw + 0.1, z0 - 1.4, z1 + 2.2, v_int, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(u_center + hw - 0.1, u_center + hw + 2.2, z0 - 1.4, z1 + 2.2, v_int, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(u_center - hw - 2.2, u_center + hw + 2.2, z1 - 0.1, z1 + 2.4, v_int, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.4),
        beveled_y_plate(u_center - hw - 2.2, u_center + hw + 2.2, max(0.0, z0 - 2.2), z0 + 0.1, v_int, proud_mm=1.20, outward_sign=+1.0, anchor_mm=1.4),
    ]
    for rx in (u_center - hw - fw * 0.58, u_center + hw + fw * 0.58):
        for rz in (z0 + 2.0, 0.5 * (z0 + z1), z1 - 2.0):
            parts.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.42, axis="-Y", anchor_mm=0.95).translate([rx, v_wall - 2.45, rz]))
    for rx in (u_center - hw * 0.65, u_center, u_center + hw * 0.65):
        parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.44, axis="-Y", anchor_mm=0.95).translate([rx, v_wall - 2.75, z1 + 2.0]))
    # Interior frame corner bolts
    for rx in (u_center - hw - 1.1, u_center + hw + 1.1):
        for rz in (z0 + 1.2, z1 + 1.1):
            parts.append(support_free_hex_bolt(r_base=0.58, proud_mm=0.36, axis="+Y", anchor_mm=0.9).translate([rx, v_int + 1.05, rz]))
    return batch_union(parts)


def _build_continuous_battlement_cornice(
    u0: float,
    u1: float,
    v_wall: float,
    z_center: float = CORNICE_Z,
    *,
    rivet_pitch: float = 5.4,
    skip_rivets: Sequence[Tuple[float, float]] = (),
) -> mf.Manifold:
    """Continuous 2-step riveted horizontal cornice trim below battlements with sharp shadow reveals."""
    yz = [
        (v_wall + 1.8, z_center - 4.2),
        (v_wall, z_center - 4.2),
        (v_wall - 1.45, z_center - 2.4),
        (v_wall - 1.45, z_center - 1.4),
        (v_wall - 2.55, z_center - 0.1),
        (v_wall - 2.55, z_center + 2.3),
        (v_wall - 0.85, z_center + 3.4),
        (v_wall + 1.8, z_center + 3.4),
    ]
    cornice = extrude_yz_profile(yz, u0, u1)
    rev = extrude_yz_profile([(v_wall - 3.2, -0.38), (v_wall - 1.95, 0.0), (v_wall - 3.2, +0.38)], u0 - 1.0, u1 + 1.0).translate([0.0, 0.0, z_center - 0.1])
    parts: List[mf.Manifold] = [cornice - rev]
    x = u0 + 2.8
    while x <= u1 - 2.8:
        if not any(a <= x <= b for a, b in skip_rivets):
            parts.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.42, axis="-Y", anchor_mm=0.95).translate([x, v_wall - 2.50, z_center + 1.15]))
        x += rivet_pitch
    return batch_union(parts)


def _build_horizontal_riveted_belt(
    u0: float,
    u1: float,
    v_wall: float,
    z_center: float,
    *,
    band_h: float = 4.0,
    proud_mm: float = 1.65,
    rivet_pitch: float = 5.8,
    skip_ranges: Sequence[Tuple[float, float]] = (),
) -> mf.Manifold:
    """Lower horizontal riveted steel belt trim."""
    parts: List[mf.Manifold] = [
        beveled_y_plate(u0, u1, z_center - band_h * 0.5, z_center + band_h * 0.5, v_wall, proud_mm=proud_mm, outward_sign=-1.0, anchor_mm=1.6),
    ]
    x = u0 + 3.0
    while x <= u1 - 3.0:
        if not any(a <= x <= b for a, b in skip_ranges):
            parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.40, axis="-Y", anchor_mm=0.9).translate([x, v_wall - proud_mm + 0.08, z_center]))
        x += rivet_pitch
    return batch_union(parts)


def _build_thick_parapet_core_and_coping(u0: float, u1: float) -> mf.Manifold:
    """Thickened 8.05 mm armored battlement parapet with sharp machined beveled coping & crisp shadow reveal."""
    yz = [
        (V_INT_CORE, CORNICE_Z + 0.5),
        (V_INT_CORE, PARAPET_TOP_Z),
        (V_EXT_PARAPET - 0.55, PARAPET_TOP_Z),
        (V_EXT_PARAPET - 1.55, PARAPET_TOP_Z - 1.15),
        (V_EXT_PARAPET - 1.55, PARAPET_TOP_Z - 2.55),
        (V_EXT_PARAPET, PARAPET_TOP_Z - 4.30),
        (V_EXT_PARAPET, CORNICE_Z + 1.8),
        (V_EXT_CORE, CORNICE_Z + 0.5),
    ]
    base = extrude_yz_profile(yz, u0, u1)
    rev = extrude_yz_profile([(V_EXT_PARAPET - 1.0, -0.40), (V_EXT_PARAPET + 0.45, 0.0), (V_EXT_PARAPET - 1.0, +0.40)], u0 - 1.0, u1 + 1.0).translate([0.0, 0.0, PARAPET_TOP_Z - 4.35])
    return base - rev


def _parapet_embrasure_cut(u_center: float, top_w: float, bot_w: float, z_sill: float, z_top: float) -> mf.Manifold:
    """Crisp 45-deg chamfered industrial parapet firing embrasure notch cutter."""
    ht, hb = top_w * 0.5, bot_w * 0.5
    poly = ensure_ccw([
        (u_center - hb, z_sill),
        (u_center + hb, z_sill),
        (u_center + ht, z_top + 4.0),
        (u_center - ht, z_top + 4.0),
    ])
    return extrude_xz_profile(poly, V_EXT_PARAPET - 8.0, V_INT_CORE + 6.0)


def _build_embrasure_sill_and_cheeks(u_center: float, top_w: float, bot_w: float, z_sill: float, z_top: float) -> mf.Manifold:
    """Chunky beveled armored sill & cheek trim lining each firing embrasure notch."""
    hb = bot_w * 0.5 + 1.4
    sill = beveled_y_plate(u_center - hb, u_center + hb, z_sill - 2.5, z_sill + 0.15, V_EXT_PARAPET, proud_mm=1.35, outward_sign=-1.0, anchor_mm=1.5)
    ht, bw_h = top_w * 0.5, bot_w * 0.5
    outer_poly = ensure_ccw([
        (u_center - bw_h - 1.6, z_sill - 1.6),
        (u_center + bw_h + 1.6, z_sill - 1.6),
        (u_center + ht + 1.6, z_top),
        (u_center - ht - 1.6, z_top),
    ])
    inner_poly = ensure_ccw([
        (u_center - bw_h, z_sill),
        (u_center + bw_h, z_sill),
        (u_center + ht, z_top + 2.0),
        (u_center - ht, z_top + 2.0),
    ])
    cheek_trim = extrude_xz_profile(outer_poly, V_EXT_PARAPET - 0.90, V_EXT_PARAPET + 1.2) - extrude_xz_profile(inner_poly, V_EXT_PARAPET - 3.0, V_EXT_PARAPET + 3.0)
    return batch_union([sill, cheek_trim])


def _carve_weathered_formwork_chamfers(wall: mf.Manifold, u0: float, u1: float, v_face: float, z_lo: float, z_hi: float, xs: Sequence[float], zs: Sequence[float]) -> mf.Manifold:
    """Carve crisp 0.82 mm deep 45-deg V-chamfered cast-ferrocrete panel joints."""
    cuts: List[mf.Manifold] = []
    v_xy = ensure_ccw([(-0.68, v_face - 0.55), (0.0, v_face + 0.82), (0.68, v_face - 0.55)])
    for x in xs:
        cuts.append(mf.Manifold.extrude(mf.CrossSection([v_xy]), z_hi - z_lo).translate([float(x), 0.0, z_lo]))
    v_yz = ensure_ccw([(v_face - 0.55, -0.68), (v_face + 0.82, 0.0), (v_face - 0.55, +0.68)])
    for z in zs:
        cuts.append(extrude_yz_profile(v_yz, u0, u1).translate([0.0, 0.0, float(z)]))
    return batch_diff(wall, cuts) if cuts else wall


def _build_triangular_knee_brace_corbel(
    u0: float,
    u1: float,
    y_wall_in: float,
    y_tip: float,
    z_top: float,
    boss_u: float,
    boss_y: float,
    *,
    boss_len: float = 8.8,
    boss_wid: float = 2.5,
) -> mf.Manifold:
    """Heavy riveted industrial I-beam triangular knee-brace deck support corbel / landing cleat + Drop-Lock v2 boss."""
    proj = y_tip - y_wall_in
    drop_main = proj * 1.28
    drop_gus = proj * 2.55
    y_emb = y_wall_in - 1.6

    yz_main = [(y_emb, z_top - 2.4 - drop_main), (y_wall_in, z_top - 2.4 - drop_main), (y_tip, z_top - 2.4), (y_tip, z_top), (y_emb, z_top)]
    beam = extrude_yz_profile(yz_main, u0, u1)

    yz_gus = [(y_emb, z_top - 2.2 - drop_gus), (y_wall_in, z_top - 2.2 - drop_gus), (y_tip - 0.2, z_top - 2.2), (y_tip - 0.2, z_top), (y_emb, z_top)]
    gus_a = extrude_yz_profile(yz_gus, u0 + 0.4, u0 + 2.2)
    gus_b = extrude_yz_profile(yz_gus, u1 - 2.2, u1 - 0.4)

    boss = build_drop_lock_v2_boss(
        base_len_mm=boss_len, base_wid_mm=boss_wid,
        top_len_mm=max(3.6, boss_len - 2.4), top_wid_mm=max(1.1, boss_wid - 1.3),
        height_mm=3.0, embed_mm=0.80,
    ).translate([boss_u, boss_y, z_top])
    return batch_union([beam, gus_a, gus_b, boss])


def _build_interior_steel_ladder(cx: float, v_int: float, z0: float = 1.5, z1: float = 65.5) -> mf.Manifold:
    """Sculpted support-free industrial steel access ladder seated squarely on solid outer pier below landing cleat."""
    parts: List[mf.Manifold] = []
    hw = 4.4
    for sx in (-hw, +hw):
        parts.append(beveled_y_plate(cx + sx - 0.95, cx + sx + 0.95, z0, z1, v_int, proud_mm=2.35, outward_sign=+1.0, anchor_mm=1.4))
        for bz in (10.0, 32.0, 52.0):
            parts.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.35, axis="+Y", anchor_mm=0.9).translate([cx + sx, v_int + 2.25, bz]))
    rr = 0.88
    diam_yz = [(v_int + 1.50, -rr), (v_int + 1.50 + rr, 0.0), (v_int + 1.50, +rr), (v_int - 0.6, +rr), (v_int - 0.6, -rr)]
    for rz in np.linspace(z0 + 5.5, z1 - 4.0, 8):
        parts.append(extrude_yz_profile(diam_yz, cx - hw + 0.4, cx + hw - 0.4).translate([0.0, 0.0, float(rz)]))
    return batch_union(parts)


def _build_interior_industrial_bulkhead(u0: float, u1: float, v_int: float, *, role: str = "center") -> mf.Manifold:
    """Rich interior industrial wall detailing (below Z=60 mm -> ZERO deck lift clash, ZERO fold clash!)."""
    parts: List[mf.Manifold] = [
        beveled_y_plate(u0, u1, 31.5, 35.0, v_int, proud_mm=1.05, outward_sign=+1.0, anchor_mm=1.3),
        beveled_y_plate(u0, u1, 52.5, 55.5, v_int, proud_mm=1.05, outward_sign=+1.0, anchor_mm=1.3),
    ]
    if role == "center":
        parts.append(beveled_y_plate(-12.0, +12.0, 8.0, 29.0, v_int, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.4))
        for vx in (-6.5, +6.5):
            parts.append(support_free_hex_bolt(r_base=2.2, proud_mm=0.72, axis="+Y", anchor_mm=1.0, sides=20).translate([vx, v_int + 1.15, 18.5]))
        for rx in (-24.0, -14.5, +14.5, +24.0):
            parts.append(beveled_y_plate(rx - 1.7, rx + 1.7, 2.0, 55.0, v_int, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.3))
        for px in (-3.2, +3.2):
            parts.append(mf.Manifold.cylinder(26.0, 1.05, 1.05, 18).translate([px, v_int + 0.85, 29.0]))
            parts.append(box_xyz(px - 0.8, px + 0.8, v_int - 0.8, v_int + 0.85, 29.0, 55.0))
    elif role == "left":
        # Access ladder squarely on solid outer pier (`u_L = -68.5`) directly under ladder landing cleat!
        parts.append(_build_interior_steel_ladder(-68.5, v_int, z0=1.5, z1=64.0))
        parts.append(beveled_y_plate(-56.5, -44.5, 10.0, 27.5, v_int, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.4))
        parts.append(support_free_hex_bolt(r_base=1.8, proud_mm=0.65, axis="+Y", anchor_mm=1.0, sides=16).translate([-50.5, v_int + 1.15, 18.8]))
    else:
        parts.append(beveled_y_plate(+52.0, +66.0, 10.0, 28.5, v_int, proud_mm=1.30, outward_sign=+1.0, anchor_mm=1.4))
        for gx in (+56.0, +62.0):
            parts.append(support_free_hex_bolt(r_base=1.75, proud_mm=0.62, axis="+Y", anchor_mm=1.0, sides=16).translate([gx, v_int + 1.20, 19.2]))
            parts.append(mf.Manifold.cylinder(25.0, 1.05, 1.05, 18).translate([gx, v_int + 0.90, 28.5]))
            parts.append(box_xyz(gx - 0.8, gx + 0.8, v_int - 0.8, v_int + 0.90, 28.5, 53.5))
        for rx in (+42.0, +49.5, +72.5):
            parts.append(beveled_y_plate(rx - 1.6, rx + 1.6, 2.0, 55.0, v_int, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.3))
    return batch_union(parts)


# ==============================================================================
# Clean Zero-Artifact Single-Loft Industrial Steel Catwalk Deck
# ==============================================================================
def _build_clean_steel_catwalk_deck(
    poly_xy: List[Tuple[float, float]],
    thick_mm: float,
    x_rl: float,
    y_deck_rear: float,
) -> mf.Manifold:
    """Zero-artifact single-loft chamfered steel catwalk deck with tight 0.55 mm wall fit & rear toe-rails."""
    pts_ccw = ensure_ccw(poly_xy)
    cs_base = mf.CrossSection([pts_ccw])
    cs_top = cs_base.offset(-0.55)
    top_poly = ensure_ccw([(float(p[0]), float(p[1])) for p in cs_top.to_polygons()[0]])
    if len(top_poly) == len(pts_ccw):
        r0 = np.asarray([(x, y, 0.0) for x, y in pts_ccw], dtype=np.float64)
        r1 = np.asarray([(x, y, thick_mm - 0.55) for x, y in pts_ccw], dtype=np.float64)
        dists = [math.hypot(tx - pts_ccw[0][0], ty - pts_ccw[0][1]) for tx, ty in top_poly]
        s_idx = int(np.argmin(dists))
        top_aligned = top_poly[s_idx:] + top_poly[:s_idx]
        r2 = np.asarray([(x, y, thick_mm) for x, y in top_aligned], dtype=np.float64)
        slab = loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)
    else:
        slab = mf.Manifold.extrude(cs_base, thick_mm)

    vp = [(-0.42, 0.28), (0.0, -0.52), (0.42, 0.28)]
    cuts: List[mf.Manifold] = []
    for gy in (18.5, 34.5, 50.5, 59.8):
        cuts.append(extrude_yz_profile(vp, -82.0, +82.0).translate([0.0, gy, thick_mm]))
    for gx in (-48.0, -24.0, 0.0, +24.0, +48.0):
        cuts.append(extrude_xz_profile(vp, 3.0, y_deck_rear + 2.0).translate([gx, 0.0, thick_mm]))

    vp_sm = [(-0.32, 0.22), (0.0, -0.40), (0.32, 0.22)]
    for hx in (-36.0, +36.0):
        hc_y = 42.5
        cuts.append(extrude_yz_profile(vp_sm, hx - 6.5, hx + 6.5).translate([0.0, hc_y - 5.5, thick_mm]))
        cuts.append(extrude_yz_profile(vp_sm, hx - 6.5, hx + 6.5).translate([0.0, hc_y + 5.5, thick_mm]))
        cuts.append(extrude_xz_profile(vp_sm, hc_y - 5.5, hc_y + 5.5).translate([hx - 6.5, 0.0, thick_mm]))
        cuts.append(extrude_xz_profile(vp_sm, hc_y - 5.5, hc_y + 5.5).translate([hx + 6.5, 0.0, thick_mm]))

    slab = batch_diff(slab, cuts)

    # Beveled Rear Industrial Toe-Rail Safety Curbs on Left & Right Wings + Ladder Landing Bollards!
    curb_L = chamfered_z_prism(abs(x_rl) - 22.0, 3.2, 2.4, ch_xy=0.55, ch_top=0.68).translate([0.5 * (x_rl - 18.0), y_deck_rear - 1.8, thick_mm - 0.15])
    curb_R = chamfered_z_prism(abs(x_rl) - 22.0, 3.2, 2.4, ch_xy=0.55, ch_top=0.68).translate([0.5 * (-x_rl + 18.0), y_deck_rear - 1.8, thick_mm - 0.15])
    bols = [
        chamfered_z_prism(3.0, 3.0, 2.9, ch_xy=0.55, ch_top=0.55).translate([bx, y_deck_rear - 1.8, thick_mm - 0.15])
        for bx in (x_rl + 4.8, -19.5, +19.5, -x_rl - 4.8)
    ]
    return batch_union([slab, curb_L, curb_R, *bols])


# ==============================================================================
# Panel Builders (Center, Left Wing, Right Wing)
# ==============================================================================
def _build_center_panel_raw() -> mf.Manifold:
    """Squat Armored Center Wall (`u in [-41.5..+41.5]`) with 64-seg silo, stepped pipe clamps & crisp macro reliefs."""
    w0, w1 = -CENTER_HALF_W, +CENTER_HALF_W
    core = box_xyz(w0 - 2.0, w1 + 2.0, V_EXT_CORE, V_INT_CORE, 0.0, CORNICE_Z + 1.5)
    core = _carve_weathered_formwork_chamfers(core, w0, w1, V_EXT_CORE, 12.0, CORNICE_Z - 3.0, xs=(-30.0, -13.5, +10.5, +30.0), zs=(23.0, 52.0))

    parapet = _build_thick_parapet_core_and_coping(w0 - 2.0, w1 + 2.0)
    parapet = _carve_weathered_formwork_chamfers(parapet, w0, w1, V_EXT_PARAPET, CORNICE_Z + 2.5, PARAPET_TOP_Z - 4.5, xs=(-24.5, +24.5), zs=(83.8,))

    plinth = _build_flared_plinth_skirt(w0 - 2.0, w1 + 2.0, V_EXT_CORE)
    belt_lo = _build_horizontal_riveted_belt(w0, w1, V_EXT_CORE, 35.0, band_h=3.8, proud_mm=1.60, skip_ranges=[(-14.5, +11.0), (+12.5, +26.5)])
    cornice = _build_continuous_battlement_cornice(w0 - 2.0, w1 + 2.0, V_EXT_CORE, CORNICE_Z, skip_rivets=[(-12.5, +9.0), (-42.0, -32.0), (+32.0, +42.0)])

    # Ultra-Smooth 64-Segment Hero Center Silo + Chiseled Collar Battle Scar!
    silo_c = _build_pressure_half_silo(-1.8, V_EXT_CORE, r_body=10.5, v_center_offset=2.15, z_cyl_top=67.2, dome_h=11.6, n_seg=64, add_collar_scar=True, scar_sign=+1.0)

    # 32-Seg Twin Vertical Flanged Pipe Manifold Risers w/ 2-Tier Stepped Clamp Brackets & Battle Scar!
    pipes_c = _build_twin_pipe_manifold(+15.5, +23.0, V_EXT_CORE, z_bot=16.5, z_top=68.5, r_pipe=2.20, add_pipe_scar=True)
    lower_pipes_r = batch_union([
        build_support_free_wall_conduit_x(+7.0, +25.0, V_EXT_CORE, 6.4, radius=1.12, outward_sign=-1.0, n_clamps=3),
        build_support_free_wall_conduit_x(+7.0, +21.5, V_EXT_CORE, 10.6, radius=1.08, outward_sign=-1.0, n_clamps=3),
    ])

    vent_junc = _build_center_vent_and_junction(-23.0, -23.2, V_EXT_CORE)

    but_L = _build_sloped_triangular_buttress(-37.4, V_EXT_CORE, width_mm=8.8, z_top=PIER_PEAK_Z)
    but_R = _build_sloped_triangular_buttress(+37.4, V_EXT_CORE, width_mm=8.8, z_top=PIER_PEAK_Z)

    shoulder_plates = batch_union([
        beveled_y_plate(-31.0, -18.5, 79.6, 87.2, V_EXT_PARAPET, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.2),
        beveled_y_plate(+18.5, +31.0, 79.6, 87.2, V_EXT_PARAPET, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.2),
        *[
            support_free_hex_bolt(r_base=0.62, proud_mm=0.36, axis="-Y", anchor_mm=0.9).translate([rx, V_EXT_PARAPET - 0.85, rz])
            for rx in (-29.4, -20.1, +20.1, +29.4) for rz in (81.2, 85.8)
        ],
    ])

    int_det = _build_interior_industrial_bulkhead(-30.0, +30.0, V_INT_CORE, role="center")

    wall = batch_union([
        core, parapet, plinth, belt_lo, cornice, silo_c, pipes_c, lower_pipes_r,
        vent_junc, but_L, but_R, shoulder_plates, int_det,
        _build_embrasure_sill_and_cheeks(0.0, top_w=27.5, bot_w=14.5, z_sill=EMBRASURE_SILL_Z, z_top=PARAPET_TOP_Z),
    ])
    emb_c = _parapet_embrasure_cut(0.0, top_w=27.5, bot_w=14.5, z_sill=EMBRASURE_SILL_Z, z_top=PARAPET_TOP_Z + 4.0)
    return wall - emb_c


def _build_wing_panel_raw(side: str) -> Tuple[mf.Manifold, mf.Manifold]:
    """Build Squat Armored Left (`u in [-WING_LEN..0]`) or Right (`u in [0..+WING_LEN]`) wing panel."""
    sgn = -1.0 if side == "left" else +1.0

    def _u(d: float) -> float:
        return sgn * float(d)

    def _span(da: float, db: float) -> Tuple[float, float]:
        ua, ub = _u(da), _u(db)
        return (min(ua, ub), max(ua, ub))

    u_lo, u_hi = _span(-2.0, WING_LEN)
    core = box_xyz(u_lo, u_hi, V_EXT_CORE, V_INT_CORE, 0.0, CORNICE_Z + 1.5)
    core = _carve_weathered_formwork_chamfers(core, u_lo, u_hi, V_EXT_CORE, 12.0, CORNICE_Z - 3.0, xs=(_u(9.6), _u(29.8), _u(42.5), _u(53.0)), zs=(23.0, 56.5))

    parapet = _build_thick_parapet_core_and_coping(u_lo, u_hi)
    parapet = _carve_weathered_formwork_chamfers(parapet, u_lo, u_hi, V_EXT_PARAPET, CORNICE_Z + 2.5, PARAPET_TOP_Z - 4.5, xs=(_u(44.5), _u(68.0)), zs=(84.0,))

    plinth = _build_flared_plinth_skirt(u_lo, u_hi, V_EXT_CORE)

    silo_d = 62.2
    skip_silo = _span(silo_d - 12.0, silo_d + 12.0)
    skip_pipes = _span(42.0, 52.5)
    skip_mid_b = _span(33.0, 41.4)
    belt_lo = _build_horizontal_riveted_belt(u_lo, u_hi, V_EXT_CORE, 35.0, band_h=3.8, proud_mm=1.60, skip_ranges=[skip_silo, skip_pipes, skip_mid_b, _span(-2.0, 8.6)])
    cornice = _build_continuous_battlement_cornice(u_lo, u_hi, V_EXT_CORE, CORNICE_Z, skip_rivets=[skip_mid_b, _span(71.5, WING_LEN), _span(-2.0, 8.8), _span(silo_d - 9.5, silo_d + 9.5)])

    # Monolithic 120-deg Corner Buttress Cheek (`d = 3.9`, width `7.8` -> ends cleanly at `d = 7.8 < U_SEAM_R = 8.5`!)
    but_corner = _build_sloped_triangular_buttress(_u(3.9), V_EXT_CORE, width_mm=7.8, z_top=PIER_PEAK_Z)

    # Stepped cornice corbel disguise lips cleanly framing BOTH fold seams (`U_SEAM_R=+8.5` & `U_CUT_L=-32.8`)!
    seam_lips: List[mf.Manifold] = []
    if side == "right":
        seam_lips.append(_build_seam_disguise_corbel_lip(U_SEAM_R - 0.30, -1.0, V_EXT_CORE))
        seam_lips.append(_build_seam_disguise_corbel_lip(U_SEAM_R + 0.30, +1.0, V_EXT_CORE))
    else:
        seam_lips.append(_build_seam_disguise_corbel_lip(U_CUT_L + 0.30, +1.0, V_EXT_CORE))
        seam_lips.append(_build_seam_disguise_corbel_lip(U_CUT_L - 0.30, -1.0, V_EXT_CORE))

    # Bay 1 (`d in [11.8..27.2]`): Dual-Sided Armored Blast-Port Surround + Chunky Protruding Vent/Manifold Housing!
    u_port = _u(0.5 * (PORT_D0 + PORT_D1))  # +/- 19.5 mm
    port_w = PORT_D1 - PORT_D0              # 15.4 mm
    port_frame = _build_blast_port_surround(u_port, V_EXT_CORE, V_INT_CORE, port_w, PORT_Z0, PORT_Z1)
    manifold_box = _build_armored_vent_manifold_housing(u_port, V_EXT_CORE, width_mm=18.2, z0=40.5, z1=55.2, z_belt=CORNICE_Z, vent_side=-sgn)

    # Mid Stepped-Plinth & Flared-Capital Buttress Pier (`d = 37.2`, starts cleanly at `d = 33.0`, right behind `U_CUT_L=-32.8`!)
    but_mid = _build_sloped_triangular_buttress(_u(37.2), V_EXT_CORE, width_mm=8.4, z_top=PIER_PEAK_Z - 0.6)

    # 32-Seg Twin Vertical Flanged Pipe Manifold Risers (`d = 45.2, 50.8`) w/ subtle battle scar!
    pipes_w = _build_twin_pipe_manifold(_u(45.2), _u(50.8), V_EXT_CORE, z_bot=16.0, z_top=68.5, r_pipe=2.10, add_pipe_scar=True)

    # Ultra-Smooth 64-Segment Outer Pressure-Tank Half-Silo (`d = 62.2`, `R = 10.2`, collar battle scar!)
    silo_w = _build_pressure_half_silo(_u(silo_d), V_EXT_CORE, r_body=10.2, v_center_offset=2.15, z_cyl_top=67.0, dome_h=11.2, n_seg=64, add_collar_scar=True, scar_sign=-sgn)

    # Disciplined Outer End Buttress Pier (tops cleanly at PIER_PEAK_Z = 94.6 mm!)
    but_end = _build_sloped_triangular_buttress(_u(75.6), V_EXT_CORE, width_mm=8.0, z_top=PIER_PEAK_Z)
    end_cap_lo, end_cap_hi = _span(WING_LEN - 3.2, WING_LEN + 0.4)
    end_cap = box_xyz(end_cap_lo, end_cap_hi, V_EXT_CORE - 1.8, V_INT_CORE, 0.0, PARAPET_TOP_Z)

    int_lo, int_hi = _span(40.0, 75.5)
    int_det = _build_interior_industrial_bulkhead(int_lo, int_hi, V_INT_CORE, role=side)

    wall = batch_union([
        core, parapet, plinth, belt_lo, cornice, but_corner, *seam_lips, port_frame, manifold_box,
        but_mid, pipes_w, silo_w, but_end, end_cap, int_det,
        _build_embrasure_sill_and_cheeks(u_port, top_w=19.5, bot_w=10.5, z_sill=EMBRASURE_SILL_Z, z_top=PARAPET_TOP_Z),
        _build_embrasure_sill_and_cheeks(_u(58.0), top_w=22.5, bot_w=12.5, z_sill=EMBRASURE_SILL_Z + 0.4, z_top=PARAPET_TOP_Z),
    ])

    p_lo, p_hi = _span(PORT_D0, PORT_D1)
    port_cut = box_xyz(p_lo, p_hi, V_EXT_CORE - 6.0, V_INT_CORE + 6.0, PORT_Z0, PORT_Z1)
    emb_1 = _parapet_embrasure_cut(u_port, top_w=19.5, bot_w=10.5, z_sill=EMBRASURE_SILL_Z, z_top=PARAPET_TOP_Z + 4.0)
    emb_2 = _parapet_embrasure_cut(_u(58.0), top_w=22.5, bot_w=12.5, z_sill=EMBRASURE_SILL_Z + 0.4, z_top=PARAPET_TOP_Z + 4.0)
    wall = batch_diff(wall, [port_cut, emb_1, emb_2])
    return wall, port_cut


# ==============================================================================
# Complete Kit Assembly & Mandatory Kinematics Verification
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    c30 = math.cos(math.radians(30.0))
    p_ext_L = (-CENTER_HALF_W, V_EXT_CORE)
    p_ext_R = (+CENTER_HALF_W, V_EXT_CORE)

    # 1. Build ultra-clean high-res parametric local panels
    raw_center = _build_center_panel_raw()
    raw_left_loc, port_cut_L = _build_wing_panel_raw("left")
    raw_right_loc, port_cut_R = _build_wing_panel_raw("right")

    # 2. Museum-Grade Cycle 5 BattleForge v5 (`cast_ferrocrete`):
    #    - Crisp chiseled 9-sided concave bevel craters & scored structural gouges cleanly centered
    #      on concrete bays across Center + Left Wing + Right Wing (ZERO jagged exclude-edge cuts!)
    #    - Silo collars & pipe manifolds carry dedicated crisp chiseled shrapnel gouges!
    #    - Top coping bar (`Z >= 89.2`) & stepped plinth (`Z <= 12.2`) stay machined razor-sharp!
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=0.84,
        craters=[
            ShellCraterSpec(center=(+23.8, V_EXT_PARAPET, 83.2), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.7, depth_mm=1.85, n_cracks=2, crack_len_mm=8.5, seed=6501),
            ShellCraterSpec(center=(+29.5, V_EXT_CORE, 21.5), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.9, depth_mm=1.95, n_cracks=2, crack_len_mm=9.0, seed=6502),
            ShellCraterSpec(center=(-30.2, V_EXT_CORE, 53.5), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.3, depth_mm=1.65, n_cracks=1, crack_len_mm=7.5, seed=6503),
            ShellCraterSpec(center=(-16.0, V_INT_CORE, 84.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.1, depth_mm=2.0, n_cracks=2, crack_len_mm=9.5, seed=6504),
            ShellCraterSpec(center=(+18.5, V_INT_CORE, 44.0), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.0, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=6505),
        ],
        bursts=(),
        explicit_cracks=[
            CrackSpec(start=(-24.5, V_EXT_PARAPET, 85.2), end=(-16.2, V_EXT_PARAPET, 80.5), inward_normal=(0.0, +1.0, 0.0), width_mm=1.55, depth_mm=1.45, branches=2, seed=6521),
            CrackSpec(start=(+14.2, V_EXT_PARAPET, 84.8), end=(+18.5, V_EXT_PARAPET, 80.0), inward_normal=(0.0, +1.0, 0.0), width_mm=1.45, depth_mm=1.35, branches=1, seed=6522),
        ],
        exclude_boxes=(
            (-44.0, -31.8, -12.0, 10.0, 0.0, 100.0),   # Monolithic Corner Buttress L
            (+31.8, +44.0, -12.0, 10.0, 0.0, 100.0),   # Monolithic Corner Buttress R
            (-16.0, +12.5, -16.5, 4.0, 0.0, 82.0),     # Smooth 64-seg Center Silo (has own chiseled collar scars!)
            (+10.5, +28.5, -12.0, 4.0, 11.0, 76.0),    # Center twin pipes & stepped brackets (has own chiseled scar!)
            (-29.2, -14.5, -10.0, 4.0, 3.0, 65.0),     # Center louvered vent & dual-dial box
            (-42.0, +42.0, -9.0, 6.0, 71.5, 79.2),     # Continuous riveted cornice belt
            (-42.0, +42.0, -9.0, 6.0, 89.2, 96.0),     # Crisp upper parapet coping!
            (-42.0, +42.0, -9.0, 6.0, 0.0, 12.2),      # Stepped foundation plinth!
        ),
        y_ext_limit=-15.2,
        y_int_limit=V_INT_CORE + 1.50,
        edge_chip_depth_mm=1.18,
        surface_relief_mm=0.11,
        sculpt_edge_mm=0.86,
        target_tris=125_000,
        seed=6500,
    )

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=0.84,
        craters=[
            ShellCraterSpec(center=(-46.2, V_EXT_PARAPET, 83.6), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.7, depth_mm=1.85, n_cracks=2, crack_len_mm=8.5, seed=6531),
            ShellCraterSpec(center=(-52.0, V_INT_CORE, 84.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.0, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=6532),
        ],
        bursts=(),
        explicit_cracks=[
            CrackSpec(start=(-68.5, V_EXT_PARAPET, 85.5), end=(-60.5, V_EXT_PARAPET, 80.8), inward_normal=(0.0, +1.0, 0.0), width_mm=1.50, depth_mm=1.40, branches=2, seed=6533),
        ],
        exclude_boxes=(
            (-42.5, +2.0, -12.0, 10.0, 0.0, 100.0),    # Corner buttress, blast hatch, manifold housing, H_L seam, mid buttress
            (-76.0, -41.5, -16.5, 6.5, 0.0, 82.0),     # Outer pipes, 64-seg outer silo & interior ladder!
            (-82.0, -71.0, -12.0, 10.0, 0.0, 100.0),   # Outer end buttress
            (-80.0, 0.0, -9.0, 6.0, 71.5, 79.2),       # Continuous riveted cornice belt
            (-80.0, 0.0, -9.0, 6.0, 89.2, 96.0),       # Crisp upper parapet coping!
            (-80.0, 0.0, -9.0, 6.0, 0.0, 12.2),        # Stepped foundation plinth!
        ),
        y_ext_limit=-15.2,
        y_int_limit=V_INT_CORE + 2.85,
        edge_chip_depth_mm=1.18,
        surface_relief_mm=0.11,
        sculpt_edge_mm=0.86,
        target_tris=115_000,
        seed=6530,
    )
    raw_left_loc = raw_left_loc - port_cut_L

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=0.84,
        craters=[
            ShellCraterSpec(center=(+46.2, V_EXT_PARAPET, 83.6), inward_normal=(0.0, +1.0, 0.0), radius_mm=3.7, depth_mm=1.85, n_cracks=2, crack_len_mm=8.5, seed=6551),
            ShellCraterSpec(center=(+52.0, V_INT_CORE, 84.5), inward_normal=(0.0, -1.0, 0.0), radius_mm=4.0, depth_mm=1.9, n_cracks=2, crack_len_mm=9.0, seed=6552),
        ],
        bursts=(),
        explicit_cracks=[
            CrackSpec(start=(+68.5, V_EXT_PARAPET, 85.5), end=(+60.5, V_EXT_PARAPET, 80.8), inward_normal=(0.0, +1.0, 0.0), width_mm=1.50, depth_mm=1.40, branches=2, seed=6553),
        ],
        exclude_boxes=(
            (-2.0, +42.5, -12.0, 10.0, 0.0, 100.0),    # Corner buttress, blast hatch, manifold housing, mid buttress
            (+41.5, +76.0, -16.5, 6.0, 0.0, 82.0),     # Outer pipes, 64-seg outer silo & interior breaker cabinet!
            (+71.0, +82.0, -12.0, 10.0, 0.0, 100.0),   # Outer end buttress
            (0.0, +80.0, -9.0, 6.0, 71.5, 79.2),       # Continuous riveted cornice belt
            (0.0, +80.0, -9.0, 6.0, 89.2, 96.0),       # Crisp upper parapet coping!
            (0.0, +80.0, -9.0, 6.0, 0.0, 12.2),        # Stepped foundation plinth!
        ),
        y_ext_limit=-15.2,
        y_int_limit=V_INT_CORE + 1.85,
        edge_chip_depth_mm=1.18,
        surface_relief_mm=0.11,
        sculpt_edge_mm=0.86,
        target_tris=115_000,
        seed=6550,
    )
    raw_right_loc = raw_right_loc - port_cut_R

    # Keep upper interior parapet face dead-flush (`v <= V_INT_CORE + 0.02` above LEDGE_Z) -> 0.000 deck lift clash!
    upper_int_shave = box_xyz(-90.0, +90.0, V_INT_CORE + 0.02, V_INT_CORE + 8.0, LEDGE_Z - 0.5, PIER_PEAK_Z + 8.0)
    raw_center = raw_center - upper_int_shave
    raw_left_loc = raw_left_loc - upper_int_shave
    raw_right_loc = raw_right_loc - upper_int_shave

    # 3. 6-Point Interdigitated Deck Support: 4 Main Riveted Triangular Knee-Brace Corbels
    #    + 2 Positive-Locating Rear Wing Landing Cleats (at Left Ladder Landing & Right Opposite Wall!)
    corb_cL = _build_triangular_knee_brace_corbel(-25.5, -13.5, V_INT_CORE, V_CORBEL_TIP, LEDGE_Z, -19.5, V_BOSS)
    corb_cR = _build_triangular_knee_brace_corbel(+13.5, +25.5, V_INT_CORE, V_CORBEL_TIP, LEDGE_Z, +19.5, V_BOSS)
    corb_lW = _build_triangular_knee_brace_corbel(-57.5, -45.5, V_INT_CORE, V_CORBEL_TIP, LEDGE_Z, -51.5, V_BOSS)
    corb_rW = _build_triangular_knee_brace_corbel(+37.0, +48.0, V_INT_CORE, V_CORBEL_TIP, LEDGE_Z, +42.5, V_BOSS)
    # Positive-locating rear landing cleats (interdigitated with zero fold clash: Right @ +73 folds to x=-31.5 < -25.5!)
    cleat_lW = _build_triangular_knee_brace_corbel(-73.5, -63.5, V_INT_CORE, V_CLEAT_TIP, LEDGE_Z, -68.5, V_CLEAT_BOSS, boss_len=6.8, boss_wid=2.2)
    cleat_rW = _build_triangular_knee_brace_corbel(+69.0, +77.0, V_INT_CORE, V_CLEAT_TIP, LEDGE_Z, +73.0, V_CLEAT_BOSS, boss_len=6.4, boss_wid=2.2)

    raw_center = batch_union([raw_center, corb_cL, corb_cR])
    raw_left_loc = batch_union([raw_left_loc, corb_lW, cleat_lW])
    raw_right_loc = batch_union([raw_right_loc, corb_rW, cleat_rW])

    # 4. Assemble 3-Panel 120-deg Bastion with ZERO-SEAM MONOLITHIC FRONT CORNERS & 2.50 mm UNDER-DECK HINGES!
    raw_left_stub_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L + SEAM_GAP, 0.0, +1.0, 0.0)
    raw_left_mov_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L - SEAM_GAP, 0.0, -1.0, 0.0)

    def _lw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_CORE, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ext_L[0], p_ext_L[1], 0.0])

    def _rw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_CORE, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ext_R[0], p_ext_R[1], 0.0])

    raw_left_stub = _lw_to_world(raw_left_stub_loc)
    raw_left_moving = _lw_to_world(raw_left_mov_loc)
    raw_right = _rw_to_world(raw_right_loc)

    # Exact world coordinates of H_L and H_R
    a_m60 = math.radians(-60.0)
    hx_L = p_ext_L[0] + U_CUT_L * math.cos(a_m60) - (V_HL - V_EXT_CORE) * math.sin(a_m60)
    hy_L = p_ext_L[1] + U_CUT_L * math.sin(a_m60) + (V_HL - V_EXT_CORE) * math.cos(a_m60)

    d_bis_R = (HY_R - V_EXT_CORE) / c30
    hx_R = p_ext_R[0] - 0.5 * d_bis_R
    hy_R = HY_R

    # Exact Radial-Ray Split Plane from H_R through `Q` (`U_SEAM_R = +8.5`, right BEHIND monolithic Right Corner Pier!)
    qx = p_ext_R[0] + 0.5 * U_SEAM_R
    qy = p_ext_R[1] + c30 * U_SEAM_R
    rx_ray, ry_ray = qx - hx_R, qy - hy_R
    l_ray = math.hypot(rx_ray, ry_ray)
    rx_u, ry_u = rx_ray / l_ray, ry_ray / l_ray
    nx_R, ny_R = -ry_u, +rx_u
    nx_C, ny_C = -nx_R, -ny_R

    ov_m = 0.35
    c_miter_L = (p_ext_L[0] - c30 * ov_m, p_ext_L[1] + 0.5 * ov_m, +c30, -0.5)
    l_miter_L = (p_ext_L[0] + c30 * ov_m, p_ext_L[1] - 0.5 * ov_m, -c30, +0.5)
    c_miter_R_join = (p_ext_R[0] + c30 * ov_m, p_ext_R[1] + 0.5 * ov_m, -c30, -0.5)
    r_miter_R_join = (p_ext_R[0] - c30 * ov_m, p_ext_R[1] - 0.5 * ov_m, +c30, +0.5)

    center_main = clip_halfplane_2d(clip_halfplane_2d(raw_center, *c_miter_L), *c_miter_R_join)
    left_stub_clean = clip_halfplane_2d(raw_left_stub, *l_miter_L)
    c_ray_plane = (hx_R + nx_C * SEAM_GAP, hy_R + ny_C * SEAM_GAP, nx_C, ny_C)
    r_ray_plane = (hx_R + nx_R * SEAM_GAP, hy_R + ny_R * SEAM_GAP, nx_R, ny_R)

    right_corner_stub = clip_halfplane_2d(clip_halfplane_2d(raw_right, *r_miter_R_join), *c_ray_plane)
    raw_center_cut = clip_halfplane_2d(batch_union([center_main, left_stub_clean, right_corner_stub]), *c_ray_plane)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_ray_plane)

    # Bore clean radial hinge clearance wells strictly UNDER deck (40-deg conical roof concealed inside deck slab!)
    def _hinge_well_cutter(hx: float, hy: float) -> mf.Manifold:
        cyl = mf.Manifold.cylinder(LEDGE_Z + 2.0, R_CLR, R_CLR, 40).translate([hx, hy, -2.0])
        cone_h = R_CLR * 1.18
        cone = mf.Manifold.cylinder(cone_h, R_CLR, 0.15, 40).translate([hx, hy, LEDGE_Z - 0.05])
        return batch_union([cyl, cone])

    well_L = _hinge_well_cutter(hx_L, hy_L)
    well_R = _hinge_well_cutter(hx_R, hy_R)
    raw_center_cut = batch_diff(raw_center_cut, [well_L, well_R])
    raw_left_moving = raw_left_moving - well_L
    raw_right_cut = raw_right_cut - well_R

    # Reinforced 2.499 mm Knuckle Wall 6-Knuckle H_L (terminates at Z = 68.05 mm UNDER deck!)
    hLc_loc, hLw_loc = build_hidden_interior_pip_hinge(
        U_CUT_L, V_HL,
        total_h_mm=HINGE_H, n_knuckles=6,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-55.0, even_arm_len_mm=13.0, even_arm_half_w_mm=3.8,
        even_clip_planes=[
            (U_CUT_L + SEAM_GAP, 0.0, +1.0, 0.0),
            (0.0, V_EXT_CORE + 1.8, 0.0, +1.0),
            (-PORT_D1 - 0.5, 0.0, -1.0, 0.0),
        ],
        odd_arm_angle_deg=-125.0, odd_arm_len_mm=13.0, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[
            (U_CUT_L - SEAM_GAP, 0.0, -1.0, 0.0),
            (0.0, V_EXT_CORE + 1.8, 0.0, +1.0),
        ],
        style="industrial", top_cap=True,
    )
    hLc, hLw = _lw_to_world(hLc_loc), _lw_to_world(hLw_loc)

    # Reinforced 2.499 mm Knuckle Wall 6-Knuckle H_R (odd arm anchors cleanly into Right Wing pier `[8.8..11.3]`!)
    r_port_guard_u = PORT_D0 - 0.5
    r_port_guard_pt = (p_ext_R[0] + 0.5 * r_port_guard_u, p_ext_R[1] + c30 * r_port_guard_u)
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=HINGE_H, n_knuckles=6,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-110.0, even_arm_len_mm=13.0, even_arm_half_w_mm=3.8,
        even_clip_planes=[
            c_ray_plane,
            (0.0, V_EXT_CORE + 1.8, 0.0, +1.0),
            (0.0, hy_R - 0.35, 0.0, -1.0),
        ],
        odd_arm_angle_deg=+6.0, odd_arm_len_mm=13.5, odd_arm_half_w_mm=3.8,
        odd_clip_planes=[
            r_ray_plane,
            (p_ext_R[0] - c30 * 1.8, p_ext_R[1] + 0.5 * 1.8, -c30, +0.5),
            (r_port_guard_pt[0], r_port_guard_pt[1], -0.5, -c30),
        ],
        style="industrial", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 5. Build TIGHT-FIT (`0.55 mm` wall clearance!) 6-Point Positive-Locating Drop-Lock v2 Catwalk Deck!
    v_deck_in = V_INT_CORE + 0.55   # Eliminates visible edge gap along walls & ladder landing (0.000 +Z clash!)
    y_deck_rear = 65.8

    rhs_side = v_deck_in - V_EXT_CORE
    def _x_left_at(yv: float) -> float:
        return -CENTER_HALF_W + (rhs_side - 0.5 * (yv - V_EXT_CORE)) / c30

    x_fl = _x_left_at(v_deck_in)
    x_rl = _x_left_at(y_deck_rear)
    deck_poly = ensure_ccw([
        (x_fl, v_deck_in),
        (-x_fl, v_deck_in),
        (-x_rl, y_deck_rear),
        (x_rl, y_deck_rear),
    ])
    deck_textured = _build_clean_steel_catwalk_deck(deck_poly, DECK_THICK, x_rl, y_deck_rear)

    # Cut 4 Main Drop-Lock v2 Drafted Sockets + 2 Positive-Locating Rear Landing Cleat Sockets
    # + 4 Peaked-Roof Underside Structural Coffer Joist Bays + 40-deg Underside Finger-Lift Cove!
    sock_main = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=2.5, top_len_mm=6.4, top_wid_mm=1.2,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.80, extra_top_mm=0.55,
    )
    sock_cleat_L = build_drop_lock_v2_socket_cutter(
        base_len_mm=6.8, base_wid_mm=2.2, top_len_mm=4.4, top_wid_mm=1.1,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.75, extra_top_mm=0.55,
    )
    sock_cleat_R = build_drop_lock_v2_socket_cutter(
        base_len_mm=6.4, base_wid_mm=2.2, top_len_mm=4.0, top_wid_mm=1.1,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.75, extra_top_mm=0.55,
    )

    def _coffer_pocket(cx: float, cy: float, wx: float, wy: float, depth: float = 2.8) -> mf.Manifold:
        hx, hy = wx * 0.5, wy * 0.5
        h_hip = min(hx, hy) * 1.18
        eff_d = min(depth, h_hip * 0.96)
        shr = eff_d / 1.18
        rx1, ry1 = max(0.20, hx - shr), max(0.20, hy - shr)
        z_pk = eff_d + min(rx1, ry1) * 1.18
        rx2, ry2 = max(0.15, rx1 - min(rx1, ry1) + 0.15), max(0.15, ry1 - min(rx1, ry1) + 0.15)
        r0 = np.asarray([[cx - hx, cy - hy, -0.4], [cx + hx, cy - hy, -0.4], [cx + hx, cy + hy, -0.4], [cx - hx, cy + hy, -0.4]], dtype=np.float64)
        r1 = np.asarray([[cx - rx1, cy - ry1, eff_d], [cx + rx1, cy - ry1, eff_d], [cx + rx1, cy + ry1, eff_d], [cx - rx1, cy + ry1, eff_d]], dtype=np.float64)
        r2 = np.asarray([[cx - rx2, cy - ry2, min(DECK_THICK - 1.6, z_pk)], [cx + rx2, cy - ry2, min(DECK_THICK - 1.6, z_pk)],
                         [cx + rx2, cy + ry2, min(DECK_THICK - 1.6, z_pk)], [cx - rx2, cy + ry2, min(DECK_THICK - 1.6, z_pk)]], dtype=np.float64)
        return loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)

    cuts_d: List[mf.Manifold] = [
        sock_main.translate([-19.5, V_BOSS, 0.0]),
        sock_main.translate([+19.5, V_BOSS, 0.0]),
        _lw_to_world(sock_main.translate([-51.5, V_BOSS, 0.0])),
        _rw_to_world(sock_main.translate([+42.5, V_BOSS, 0.0])),
        # Positive-locating rear landing cleat sockets (Left Ladder Landing & Right Opposite Wall!)
        _lw_to_world(sock_cleat_L.translate([-68.5, V_CLEAT_BOSS, 0.0])),
        _rw_to_world(sock_cleat_R.translate([+73.0, V_CLEAT_BOSS, 0.0])),
        # 4 sculpted 40-deg peaked-roof underside structural coffer bays!
        _coffer_pocket(-34.0, 29.0, 15.0, 9.6, depth=2.8),
        _coffer_pocket(+34.0, 29.0, 15.0, 9.6, depth=2.8),
        _coffer_pocket(-36.0, 47.0, 18.0, 9.6, depth=2.8),
        _coffer_pocket(+36.0, 47.0, 18.0, 9.6, depth=2.8),
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.6, height_z_mm=3.4).translate([0.0, y_deck_rear, 0.0]),
    ]
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_textured, cuts_d)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, 35.5, 26.0, 0.92)))

    # 6. Build 2 Thick Bolted Armored Vault Blast-Hatch Shutters (Recessed 1.70 mm inside interior frame!)
    sh_flat, sh_up = _build_refinery_blast_hatch_shutter(
        clear_w=PORT_D1 - PORT_D0,    # 15.4 mm
        clear_h=PORT_Z1 - PORT_Z0,    # 20.2 mm
        plug_depth=4.4,
        clearance=0.42,
    )
    u_port_abs = 0.5 * (PORT_D0 + PORT_D1)  # 19.5 mm
    # Seat outer face flush in exterior portal (`v=-2.70..+1.70`), leaving deep 1.70 mm interior shadow reveal!
    sh_L_seat = _lw_to_world(sh_up.translate([-u_port_abs, -2.70, PORT_Z0 + 0.42]))
    sh_R_seat = _rw_to_world(sh_up.translate([+u_port_abs, -2.70, PORT_Z0 + 0.42]))

    # 7. MANDATORY KINEMATIC VERIFICATION GATES (WITH CAPTIVE SHUTTERS!)
    center_with_shL = batch_union([center_wall, sh_L_seat])
    right_with_shR = batch_union([right_wing, sh_R_seat])

    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, -120.0 * t_l),
            center_with_shL,
            rotate_around_z(right_with_shR, hx_R, hy_R, +120.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    deck_seated = deck.translate([0.0, 0.0, LEDGE_Z + DECK_SEAT_GAP])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_wing, hx_L, hy_L, -120.0),
        center_wall,
        sh_L_seat,
        rotate_around_z(right_wing, hx_R, hy_R, +120.0),
        rotate_around_z(sh_R_seat, hx_R, hy_R, +120.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        walls_pip,
        deck_seated,
        sh_flat.translate([-24.0, -30.0, 0.0]),
        sh_flat.translate([+24.0, -30.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": WALL_H_DECK,
        "hero_azim_deg": -8.0,
        "rear_azim_deg": 152.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e04_hinged_walls": walls_pip,
            "e04_deck_dropin": deck,
            "e04_shutter_portL": sh_flat,
            "e04_shutter_portR": sh_flat,
        },
        "pip_keys": ("e04_hinged_walls",),
        "floor_keys": ("e04_deck_dropin",),
        "shutter_keys": ("e04_shutter_portL", "e04_shutter_portR"),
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
