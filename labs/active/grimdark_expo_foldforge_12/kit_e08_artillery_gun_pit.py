#!/usr/bin/env python3
"""
Expo FoldForge Kit `E08` — Foldable Artillery Gun Pit (Trench) — Cycle 5
========================================================================
3-Panel 120-deg Squat Armored Artillery Gun Pit (~191 x 111 x 42.5 mm):
  - Cycle 5 Final Pre-Ship Museum Polish & Artifact Cleanup:
      1. Multi-Sided Detailed Armored Ammo/Power Control Cabinets over BOTH Interior Hinges (Panel 2!):
         Replaced the plain rectangular shroud block with stepped, plinth-skirted, beveled armored
         ammo/power cabinets detailed on ALL exposed faces (recessed louvered armored rear access
         panel + locking bar + 4 bold hex bolts on the Panel-2-facing `-u` face, recessed circular
         gauge & straps on the `+v` face, recessed console lid + 4 bolts on `+Z` top, and matching
         bolted recessed flutes on the corner `H_R` pilaster!). Internal `40 deg` conical/lean-to
         sleeves preserve `0.000 mm^3` +Z lift & fold clash and `ov52 < 0.7%`!
      2. Crisp Faceted Concrete Battle Damage (ZERO Soft-Rimmed Circular Crater Smoothing Artifacts!):
         Removed all vertex-displaced soft circular craters/bursts from Panels 4 & 6; replaced with
         hand-curated exact geometric multi-stepped angular concrete spall chips, sharp buttress-rib
         edge notches, parapet coping spalls, and cast-ferrocrete formwork tie-rod dimples with
         razor-crisp manifold normals + clean low-amplitude BattleForge edge bevel wear!
      3. Stepped Beveled Door-Shutter Faceplate Lip + Positive Inner Door-Stop Rabbet (Panels 5 & 6!):
         Added a `34.3 deg` support-free flared outer armored faceplate bevel (`+0.82 mm` overlap)
         on both print-flat munitions-hatch shutters paired with a stepped inner wall rabbet stop
         `0.45 mm` behind the seated plug -> eliminates the stark black perimeter gap in grazing
         light & 2.2x macro while maintaining real `0.42 mm` PLA slip-fit, `0.000 mm^3` clash,
         and `ov52 <= 0.15%`!
      4. Bolder Stepped Parapet Capstone Overhang & High-Contrast 32-Bolt Turntable Ring (Panels 1 & 2!):
         Upgraded the top wall parapet to a sharp `36.3 deg` corbeled stepped capstone cornice
         (`+1.25 mm` proud overhang where the massive blast ribs terminate cleanly!), deepened the
         concentric inner turntable shadow track, added radial azimuth index ticks, and enlarged
         all 32 perimeter traverse-ring bolts (`r_base=1.25 mm, proud=0.80 mm`) for unmistakable
         28 mm tabletop & Hero 3/4 readability!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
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
    beveled_x_plate,
    beveled_y_plate,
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
    peaked_portal_arch_2d,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E08"
SLUG = "e08_artillery_gun_pit"
TITLE = "Foldable Artillery Gun Pit"
GENRE = "Trench"
COLOR_HEX = "#6E7276"
BATTLE_PRESET = "cast_ferrocrete"

# ==============================================================================
# Squat Grounded Proportions & Kinematic Constants (Center Exterior = -Y)
# ==============================================================================
CENTER_HALF_W = 44.5          # Center exterior reference width = 89.0 mm
WING_LEN = 84.5               # Long angled 120-deg wings enclosing dominant turntable!
WALL_H = 42.5                 # Heavy squat parapet restoring deeper sunken-pit silhouette
WING_STEP_H = 39.6            # Stepped-down outer wing ends matching concept silhouette
V_INT = +3.20                 # Dead-vertical flush interior wall face (+Y local)
V_EXT_TOP = -3.40             # Upper glacis reference face below stepped capstone overhang
V_CAP_OUT = -5.05             # Bolder, sharper stepped top parapet capstone overhang (`36.3 deg` corbel!)
V_EXT_BOT = -11.80            # Steep 11.7-deg battered ferrocrete glacis base (15.0 mm thick!)
V_EXT_REF = V_EXT_TOP         # Reference plane for exact 120-deg vertical corner bisectors

# Ground-Level Drop-Lock v2 Circular Armored Artillery Turntable Deck (`Z = 23.60 mm`)
LEDGE_Z = 2.80                # Ground-level foundation corbel seat (Z=0..2.80 -> ZERO cavern!)
DECK_SEAT_GAP = 0.05          # Exact vertical clearance above ground seats -> 0.000000 @ dz=0
DECK_SEAT_Z = LEDGE_Z + DECK_SEAT_GAP  # 2.85 mm (grounded!)
SLAB_THICK = 7.15             # Armored pit floor slab (world Z = 2.85 .. 10.00 mm)
TURNTABLE_Z = 23.60           # Deeper sunken-pit turntable elevation
TURNT_LOCAL_Z = TURNTABLE_Z - DECK_SEAT_Z  # 20.75 mm local height of flat turntable pad
Y_TURNT = 50.00               # Turntable world Y center
Y_DECK_REAR = 96.40           # Coplanar hexagonal rear loading apron edge
R_PAD = 36.20                 # Huge flat circular center pad (Ø = 72.4 mm!)
R_CURB_OUT = 42.00            # Broad 5.8 mm wide 32-bolt traverse-ring flange (Ø = 84.0 mm!)
R_DRUM = 40.30                # Cylindrical armored turntable drum radius
R_GUSSET = 43.20              # 24 radial triangular steel drum gusset brackets outer radius

# Ground-Level Corbel Landing Pads & Drafted Drop-Lock v2 Gravity Bosses
V_CORBEL_TIP = +7.20
V_BOSS = +5.35

# Ground-Level Armored Munitions-Hatch Portals (2x on Center Wall, widened outer corner prow!)
HATCH_US = (-17.5, +17.5)
HATCH_HALF_W = 7.40           # Clear slip-fit bore half-width = 7.40 mm (14.80 mm opening)
HATCH_Z0 = 2.80               # Ground plinth door threshold
HATCH_SPRING_Z = 21.60        # Tall armored vertical jamb top
HATCH_APEX_Z = 27.20          # Crisp 41-deg chamfered support-free portal crown

# Slim Shortened Shrouded Hidden Interior 3-Knuckle PIP Hinges (`Z = 0 .. 20.85 mm`!)
# 100% concealed inside detailed armored ammo/power control cabinets on deck when deployed!
R_SHAFT = 4.68
R_BAND = 4.86
R_PIN_BASE = 2.48
R_PIN_TIP = 0.55
CONE_H = 2.75
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_CLR = R_SHAFT + RADIAL_CLR  # 5.18 mm (slim!)
HINGE_H = 19.60               # Top cap at 20.85 mm -> fits cleanly inside armored cabinet shroud!

# Seamless Corner Disguised Hidden Hinge & Seam Coordinates (Widened Corner Prow!)
U_CUT_L = -30.50              # Offset-jog down Left Wing (right beside Rib 2!)
V_HL = +10.20                 # Tucked inside pit room for 0.000 mm^3 3-layer stack fold!
HY_R = +8.30                  # Interior right 120-deg corner bisector hinge Y
U_SEAM_R_BOT = +12.40         # Right Wing radial-ray exterior seam at Z=0 (right beside wider Rib 1!)
SEAM_GAP = 0.32               # 0.64 mm total fold seam clearance


def _v_glacis(z: float) -> float:
    """Linear exterior steeply battered ferrocrete glacis coordinate `v(z)` in local panel frame."""
    t = max(0.0, min(1.0, float(z) / (WALL_H - 2.0)))
    return V_EXT_BOT + (V_EXT_TOP - V_EXT_BOT) * t


# ==============================================================================
# Clean Architectural & Exact Faceted Concrete Damage Primitives (<= 41 deg!)
# ==============================================================================
def _build_sloped_glacis_core(
    u0: float,
    u1: float,
    rib_us: Sequence[float] = (),
    step_down_side: Optional[str] = None,
) -> mf.Manifold:
    """
    Heavy battered cast-ferrocrete glacis wall (`u0..u1`) featuring:
      - Steep 11.7-deg continuous exterior batter (`V_EXT_BOT=-11.8 -> V_EXT_TOP=-3.4`)
      - Continuous flared/chamfered ground foundation plinth skirt (`Z = 0 .. 3.4 mm`)
      - Bolder, sharper stepped top parapet capstone overhang (`V_CAP_OUT = -5.05 mm`, `36.3 deg`
        self-supporting underside corbel where massive blast ribs terminate cleanly!)
      - Deepened `1.05 mm` buttress-aligned capstone expansion-joint grooves + flanking anchor bolts
      - Refined recessed inner parapet breastwork band (`Z = 31.0 .. 39.2 mm`, strictly <= V_INT!)
      - Stepped-down outer wing ends with plinth wraparound & recessed end-cheek panels!
    """
    v_plinth = V_EXT_BOT - 1.10  # -12.90 mm flared foundation base!
    v_corb_base = _v_glacis(37.4)  # ~ -4.16 mm
    yz = [
        (v_plinth, 0.0),
        (V_INT, 0.0),
        (V_INT, WALL_H - 0.7),
        (V_INT - 0.75, WALL_H),
        (V_CAP_OUT + 0.75, WALL_H),
        (V_CAP_OUT, WALL_H - 0.75),             # Bold, razor-sharp stepped top capstone fascia!
        (V_CAP_OUT, WALL_H - 3.30),             # 2.55 mm crisp vertical concrete capstone band!
        (v_corb_base, WALL_H - 5.10),           # 36.3-deg support-free stepped corbel overhang!
        (_v_glacis(3.5), 3.5),
        (v_plinth, 2.2),                        # 45-deg flared ground plinth top chamfer!
    ]
    core = extrude_yz_profile(yz, u0, u1)

    if step_down_side in ("left", "right"):
        sgn = -1.0 if step_down_side == "left" else +1.0
        u_end = sgn * WING_LEN
        u_step_a = sgn * 72.5
        u_step_b = sgn * 75.5

        if step_down_side == "left":
            step_xz = [(u0 - 2.0, WING_STEP_H), (u_step_b, WING_STEP_H), (u_step_a, WALL_H + 0.5), (u_step_a, WALL_H + 6.0), (u0 - 2.0, WALL_H + 6.0)]
            u_la, u_lb = u0, u_step_b + 0.3
            u_pl_a, u_pl_b = u_end - 1.05, u_end + 0.5
        else:
            step_xz = [(u_step_a, WALL_H + 0.5), (u_step_b, WING_STEP_H), (u1 + 2.0, WING_STEP_H), (u1 + 2.0, WALL_H + 6.0), (u_step_a, WALL_H + 6.0)]
            u_la, u_lb = u_step_b - 0.3, u1
            u_pl_a, u_pl_b = u_end - 0.5, u_end + 1.05
        core = core - extrude_xz_profile(step_xz, -18.0, V_INT + 4.0)

        # Matching bold stepped capstone overhang along lowered outer wing tip!
        ve_s = _v_glacis(WING_STEP_H - 4.4)
        v_cap_s = _v_glacis(WING_STEP_H) - 1.15
        lip_step = extrude_yz_profile(
            [(ve_s, WING_STEP_H - 4.4), (V_INT, WING_STEP_H - 4.4), (V_INT, WING_STEP_H - 0.65),
             (V_INT - 0.65, WING_STEP_H), (v_cap_s + 0.65, WING_STEP_H), (v_cap_s, WING_STEP_H - 0.65),
             (v_cap_s, WING_STEP_H - 2.85)],
            u_la, u_lb,
        )
        end_plinth = loft_rings_manifold([
            np.asarray([[u_pl_a, v_plinth, 0.0], [u_pl_b, v_plinth, 0.0], [u_pl_b, V_INT, 0.0], [u_pl_a, V_INT, 0.0]], dtype=np.float64),
            np.asarray([[u_pl_a, v_plinth, 2.2], [u_pl_b, v_plinth, 2.2], [u_pl_b, V_INT, 2.2], [u_pl_a, V_INT, 2.2]], dtype=np.float64),
            np.asarray([[u_end - 0.25, _v_glacis(3.5), 3.5], [u_end + 0.25, _v_glacis(3.5), 3.5], [u_end + 0.25, V_INT, 3.5], [u_end - 0.25, V_INT, 3.5]], dtype=np.float64),
        ], cap_start=True, cap_end=True)
        core = batch_union([core, lip_step, end_plinth])

        ua_chk, ub_chk = min(sgn * 75.2, sgn * 82.6), max(sgn * 75.2, sgn * 82.6)
        chk_d = 1.25
        chk_yz = [
            (_v_glacis(8.0) - 2.5, 8.0),
            (_v_glacis(8.0) + chk_d, 8.0),
            (_v_glacis(31.5 - chk_d * 1.18) + chk_d, 31.5 - chk_d * 1.18),
            (_v_glacis(31.5), 31.5),
            (_v_glacis(31.5) - 2.5, 31.5 + 2.5 * 1.18),
        ]
        core = core - extrude_yz_profile(chk_yz, ua_chk, ub_chk)
        end_rec_u = u_end - sgn * 1.0
        end_out_u = u_end + sgn * 2.0
        end_rec = loft_rings_manifold([
            np.asarray([[end_rec_u, _v_glacis(7.5) + 1.8, 7.5], [end_rec_u, V_INT - 1.4, 7.5], [end_rec_u, V_INT - 1.4, 32.5], [end_rec_u, _v_glacis(32.5) + 1.8, 32.5]], dtype=np.float64),
            np.asarray([[end_out_u, _v_glacis(7.5) + 1.8, 7.5], [end_out_u, V_INT - 1.4, 7.5], [end_out_u, V_INT - 1.4, 34.0], [end_out_u, _v_glacis(34.0) + 1.8, 34.0]], dtype=np.float64),
        ], cap_start=True, cap_end=True)
        core = core - end_rec

    cuts: List[mf.Manifold] = []
    # Deepened crisp cast-ferrocrete horizontal formwork lift-seam reveal lines (`0.82 mm` deep!)
    for gz in (15.5, 29.8):
        vg = _v_glacis(gz)
        vp = [(vg - 0.65, gz - 0.48), (vg + 0.82, gz), (vg - 0.65, gz + 0.48)]
        cuts.append(extrude_yz_profile(vp, u0 - 1.0, u1 + 1.0))

    # Deepened architectural expansion-joint V-grooves (`1.10 mm` deep!) + capstone anchor studs!
    vp_cop = [(-0.60, 0.35), (0.0, -1.10), (+0.60, 0.35)]
    cop_bolts: List[mf.Manifold] = []
    for ur in rib_us:
        cuts.append(extrude_xz_profile(vp_cop, V_CAP_OUT - 2.0, V_INT + 1.0).translate([float(ur), 0.0, WALL_H]))
        vp_vert = [(-0.44, 0.30), (0.0, -0.60), (+0.44, 0.30)]
        cuts.append(
            mf.Manifold.extrude(mf.CrossSection([ensure_ccw(vp_vert)]), WALL_H - 29.8)
            .translate([float(ur), V_INT, 29.8])
        )
        # Bold capstone anchor studs mounted cleanly on the stepped capstone fascia!
        if abs(float(ur)) < 68.0:
            for du_b in (-5.6, +5.6):
                cop_bolts.append(
                    support_free_hex_bolt(r_base=0.82, proud_mm=0.55, axis="-Y", anchor_mm=1.2)
                    .translate([float(ur) + du_b, V_CAP_OUT + 0.05, WALL_H - 1.95])
                )

    # Refined Inner Stepped Parapet Breastwork Reveal (`Z = 31.0 .. 39.2 mm`, strictly <= V_INT!)
    int_d = 1.20
    int_yz = [
        (V_INT - int_d, 31.0 + int_d * 1.05),
        (V_INT + 1.5, 31.0 - 0.2),
        (V_INT + 1.5, 39.6 + 1.5 * 1.18),
        (V_INT, 39.2),
        (V_INT - int_d, 39.2 - int_d * 1.18),
    ]
    cuts.append(extrude_yz_profile(int_yz, u0 + 4.0, u1 - 4.0))

    vp_int = [(V_INT + 0.45, 29.6 - 0.48), (V_INT - 0.65, 29.6), (V_INT + 0.45, 29.6 + 0.48)]
    cuts.append(extrude_yz_profile(vp_int, u0 - 1.0, u1 + 1.0))

    res = batch_diff(core, cuts)
    return batch_union([res, *cop_bolts]) if cop_bolts else res


def _build_tapered_blast_rib(
    u_center: float,
    w_bot: float = 7.4,
    w_top: float = 5.4,
    proud_bot: float = 2.65,
    proud_top: float = 2.30,
    z_top: float = 42.3,
) -> mf.Manifold:
    """
    Signature E08 Massive Tapered Concrete Blast Rib climbing the steep glacis from flared plinth
    and terminating boldly into the stepped top capstone cornice with crisp beveled chamfers!
    """
    def _ring(z: float, shrink_top: float = 0.0, foot_flare: float = 0.0, cap_boss: float = 0.0) -> np.ndarray:
        t = max(0.0, min(1.0, z / max(1.0, z_top)))
        hw = 0.5 * (w_bot + (w_top - w_bot) * t) + foot_flare + cap_boss * 0.25 - shrink_top
        vg = _v_glacis(z)
        pr = (proud_bot + (proud_top - proud_bot) * t) + foot_flare + cap_boss - shrink_top
        ch = min(1.15, hw * 0.28, max(0.25, pr * 0.45))
        v_anc = vg + 2.8
        v_out = vg - max(0.20, pr)
        return np.asarray([
            [u_center - hw, v_anc, z],
            [u_center + hw, v_anc, z],
            [u_center + hw, vg, z],
            [u_center + hw - ch, v_out, z],
            [u_center - hw + ch, v_out, z],
            [u_center - hw, vg, z],
        ], dtype=np.float64)

    rings = [
        _ring(0.0, foot_flare=0.45),
        _ring(2.2, foot_flare=0.45),
        _ring(3.6, foot_flare=0.0),
        _ring(z_top - 5.0, cap_boss=0.0),
        _ring(z_top - 3.2, cap_boss=0.45),      # Sharp 38-deg flared rib capstone head matching wall overhang!
        _ring(z_top - 1.0, cap_boss=0.45),
        _ring(z_top, shrink_top=0.70, cap_boss=0.35),
    ]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_crisp_concrete_spall_cutter(
    u_center: float,
    z_center: float,
    w_mm: float = 5.4,
    h_mm: float = 4.2,
    depth_mm: float = 1.65,
    seed: int = 1,
) -> mf.Manifold:
    """
    Exact Geometric Angular Multi-Stepped Masonry Spall Chip (`<= 39 deg` top brow!):
    Sharp 6-facet irregular rock cleavage planes -> ZERO soft circular crater smoothing halos!
    """
    rng = np.random.default_rng(seed)
    n_pts = 6
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + rng.uniform(-0.24, 0.24, size=n_pts)
    radii = rng.uniform(0.72, 1.12, size=n_pts)

    def _poly_ring(v_off: float, scale: float, z_drop_top: float, u_bias: float = 0.0) -> np.ndarray:
        pts = []
        for a, r in zip(angs, radii):
            du = 0.5 * w_mm * scale * r * math.cos(a) + u_bias
            dz = 0.5 * h_mm * scale * r * math.sin(a)
            if dz > 0.0:
                dz = max(0.15, dz - z_drop_top * (dz / max(0.5, 0.5 * h_mm)))
            pts.append([u_center + du, _v_glacis(z_center + dz) + v_off, z_center + dz])
        return np.asarray(pts, dtype=np.float64)

    ub = float(rng.uniform(-0.45, 0.45))
    r_out = _poly_ring(-3.0, 1.12, 0.0, 0.0)
    r_lip = _poly_ring(-0.04, 1.00, 0.08, 0.0)
    r_mid = _poly_ring(depth_mm * 0.52, 0.64, depth_mm * 0.62, ub * 0.5)
    r_in = _poly_ring(depth_mm, 0.28, depth_mm * 1.18, ub)
    return loft_rings_manifold([r_out, r_lip, r_mid, r_in], cap_start=True, cap_end=True)


def _build_parapet_edge_chip_cutter(
    u_center: float,
    w_mm: float = 7.0,
    drop_z_mm: float = 2.4,
    v_depth_mm: float = 3.2,
    z_top: float = WALL_H,
) -> mf.Manifold:
    """Crisp angular chiseled parapet capstone edge notch (open-top -> 0.0% overhang!)."""
    hw = w_mm * 0.5
    v_edge = V_CAP_OUT
    r0 = np.asarray([
        [u_center - hw, v_edge - 4.0, z_top - drop_z_mm],
        [u_center - hw * 0.15, v_edge - 4.0, z_top - drop_z_mm * 1.18],
        [u_center + hw, v_edge - 4.0, z_top - drop_z_mm * 0.62],
        [u_center + hw, v_edge - 4.0, z_top + 4.0],
        [u_center - hw, v_edge - 4.0, z_top + 4.0],
    ], dtype=np.float64)
    r1 = np.asarray([
        [u_center - hw * 0.62, v_edge + v_depth_mm, z_top + 0.15],
        [u_center - hw * 0.10, v_edge + v_depth_mm, z_top - drop_z_mm * 0.28],
        [u_center + hw * 0.58, v_edge + v_depth_mm, z_top + 0.25],
        [u_center + hw * 0.58, v_edge + v_depth_mm, z_top + 4.0],
        [u_center - hw * 0.62, v_edge + v_depth_mm, z_top + 4.0],
    ], dtype=np.float64)
    return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)


def _build_rib_flank_chip_cutter(
    u_edge: float,
    z_center: float,
    side_sign: float = +1.0,
    w_mm: float = 2.5,
    h_mm: float = 5.8,
    depth_mm: float = 2.1,
) -> mf.Manifold:
    """Sharp angular chisel notch along a buttress rib chamfer corner (`<= 39 deg` top brow!)."""
    vg = _v_glacis(z_center)
    u_in = u_edge - side_sign * w_mm * 0.55
    u_out = u_edge + side_sign * w_mm * 1.35
    r0 = np.asarray([
        [u_out, vg - 5.0, z_center - h_mm * 0.50],
        [u_out, vg - 5.0, z_center + h_mm * 0.50],
        [u_out, vg + 0.6, z_center + h_mm * 0.50],
        [u_out, vg + 0.6, z_center - h_mm * 0.50],
    ], dtype=np.float64)
    r1 = np.asarray([
        [u_in, vg - 2.6 + depth_mm * 0.5, z_center - h_mm * 0.34],
        [u_in, vg - 2.6 + depth_mm * 0.5, z_center + h_mm * 0.10],
        [u_in, vg - 0.5 + depth_mm * 0.5, z_center + h_mm * 0.28],
        [u_in, vg - 0.5 + depth_mm * 0.5, z_center - h_mm * 0.34],
    ], dtype=np.float64)
    return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)


def _build_formwork_tie_dimple(u_center: float, z_center: float, r_mm: float = 0.85, depth_mm: float = 0.75) -> mf.Manifold:
    """Crisp cast-ferrocrete concrete formwork tie-rod recess dimple (`<= 40 deg` cone)."""
    vg = _v_glacis(z_center)
    return mf.Manifold.cylinder(depth_mm + 2.0, r_mm * 1.25, 0.25, 10).rotate([-90.0, 0.0, 0.0]).translate([u_center, vg - 2.0, z_center])


def _build_hatch_portal_surround(u_center: float) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Concept-faithful Ground-Level Armored Munitions-Hatch Surround + 3-Step Rabbeted Portal Cutter:
      1. Outer stepped bezel pocket (`v <= v_sh_front + 1.35`, `hw + 0.78 mm`): cleanly seats the
         shutter's `34.3 deg` flared outer armored faceplate lip with ZERO dark perimeter gap!
      2. Main slip-fit bore (`v_sh_front + 1.35 .. v_sh_front + 5.75`, exact `HATCH_HALF_W = 7.40`):
         real `0.42 mm/side` PLA Tough+ slip-fit clearance!
      3. Rear positive door-stop rabbet (`v >= v_sh_front + 5.75`, stepped inward to `hw - 1.15 mm`):
         eliminates see-through black perimeter shadows AND stops the shutter at exact flush depth!
    """
    hw = HATCH_HALF_W
    v_sh_front = _v_glacis(HATCH_APEX_Z) - 0.15  # ~ -7.03 mm
    spr_rel = HATCH_SPRING_Z - HATCH_Z0
    apx_rel = HATCH_APEX_Z - HATCH_Z0

    # 1. Outer recessed bezel pocket (`+0.78 mm` wider on sides & crown, flush at bottom threshold!)
    fl_pad = 0.78
    outer_arch = peaked_portal_arch_2d(hw + fl_pad, spr_rel + fl_pad * 0.35, apx_rel + fl_pad)
    cut_outer = extrude_xz_profile(outer_arch, -18.0, v_sh_front + 1.38).translate([u_center, 0.0, HATCH_Z0])

    # 2. Main slip-fit plug bore (`v_sh_front + 1.10 .. v_sh_front + 5.75`)
    mid_arch = peaked_portal_arch_2d(hw, spr_rel, apx_rel)
    cut_mid = extrude_xz_profile(mid_arch, v_sh_front + 1.00, v_sh_front + 5.75).translate([u_center, 0.0, HATCH_Z0])

    # 3. Rear positive door-stop rabbet through-portal (`hw - 1.15 mm` -> crisp open sightline when popped out!)
    in_pad = 1.15
    inner_arch = peaked_portal_arch_2d(hw - in_pad, max(6.0, spr_rel - in_pad * 0.4), apx_rel - in_pad)
    cut_inner = extrude_xz_profile(inner_arch, v_sh_front + 5.40, V_INT + 4.0).translate([u_center, 0.0, HATCH_Z0 + 0.65])
    portal_cut = batch_union([cut_outer, cut_mid, cut_inner])

    adds: List[mf.Manifold] = []
    sill = extrude_yz_profile(
        [(V_EXT_BOT - 1.6, 0.0), (V_INT, 0.0), (V_INT, HATCH_Z0), (V_EXT_BOT - 0.7, HATCH_Z0), (V_EXT_BOT - 1.6, 1.8)],
        u_center - hw - 3.2, u_center + hw + 3.2,
    )
    adds.append(sill)

    # Twin crisp vertical bolted steel jamb pilaster strips framing the outer stepped bezel cleanly!
    z_strip_top = 33.8
    for sgn in (-1.0, +1.0):
        ux_in = u_center + sgn * (hw + fl_pad + 0.05)
        ux_out = ux_in + sgn * 2.35
        ux0, ux1 = min(ux_in, ux_out), max(ux_in, ux_out)
        r_s = []
        for zs, sh in ((0.0, 0.0), (z_strip_top - 1.1, 0.0), (z_strip_top, 0.55)):
            vg = _v_glacis(zs)
            vo = vg - max(0.35, 1.35 - sh)
            r_s.append(np.asarray([
                [ux0 + sh * 0.45, vg + 2.6, zs],
                [ux1 - sh * 0.45, vg + 2.6, zs],
                [ux1 - sh * 0.45, vo, zs],
                [ux0 + sh * 0.45, vo, zs],
            ], dtype=np.float64))
        adds.append(loft_rings_manifold(r_s, cap_start=True, cap_end=True))
        uc_bolt = 0.5 * (ux0 + ux1)
        for bz in (6.5, 13.0, 19.5, 26.0, 31.8):
            vb = _v_glacis(bz) - 1.25
            adds.append(support_free_hex_bolt(r_base=0.92, proud_mm=0.65, axis="-Y", anchor_mm=1.3).translate([uc_bolt, vb, bz]))

    # Bold proud armored steel lintel header plate + deepened 28 mm-scale lintel rivets!
    z_hdr0, z_hdr1 = HATCH_APEX_Z + fl_pad + 0.35, z_strip_top - 0.4
    hw_hdr = hw + fl_pad + 0.25
    r_hdr = [
        np.asarray([
            [u_center - hw_hdr, _v_glacis(z_hdr0) + 2.4, z_hdr0],
            [u_center + hw_hdr, _v_glacis(z_hdr0) + 2.4, z_hdr0],
            [u_center + hw_hdr, _v_glacis(z_hdr0) - 0.15, z_hdr0],
            [u_center - hw_hdr, _v_glacis(z_hdr0) - 0.15, z_hdr0],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw_hdr, _v_glacis(z_hdr0 + 1.2) + 2.4, z_hdr0 + 1.2],
            [u_center + hw_hdr, _v_glacis(z_hdr0 + 1.2) + 2.4, z_hdr0 + 1.2],
            [u_center + hw_hdr, _v_glacis(z_hdr0 + 1.2) - 1.25, z_hdr0 + 1.2],
            [u_center - hw_hdr, _v_glacis(z_hdr0 + 1.2) - 1.25, z_hdr0 + 1.2],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw_hdr, _v_glacis(z_hdr1) + 2.4, z_hdr1],
            [u_center + hw_hdr, _v_glacis(z_hdr1) + 2.4, z_hdr1],
            [u_center + hw_hdr, _v_glacis(z_hdr1) - 1.25, z_hdr1],
            [u_center - hw_hdr, _v_glacis(z_hdr1) - 1.25, z_hdr1],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw_hdr + 0.3, _v_glacis(z_hdr1 + 0.85) + 2.4, z_hdr1 + 0.85],
            [u_center + hw_hdr - 0.3, _v_glacis(z_hdr1 + 0.85) + 2.4, z_hdr1 + 0.85],
            [u_center + hw_hdr - 0.3, _v_glacis(z_hdr1 + 0.85) - 0.30, z_hdr1 + 0.85],
            [u_center - hw_hdr + 0.3, _v_glacis(z_hdr1 + 0.85) - 0.30, z_hdr1 + 0.85],
        ], dtype=np.float64),
    ]
    adds.append(loft_rings_manifold(r_hdr, cap_start=True, cap_end=True))
    for bx in (u_center - 4.6, u_center, u_center + 4.6):
        adds.append(support_free_hex_bolt(r_base=0.98, proud_mm=0.72, axis="-Y", anchor_mm=1.3).translate([bx, _v_glacis(31.2) - 1.15, 31.2]))

    int_jamb_L = beveled_y_plate(u_center - hw - 1.4, u_center - hw + in_pad, HATCH_Z0, HATCH_APEX_Z + 1.2, V_INT - 0.55, proud_mm=0.55, outward_sign=+1.0, anchor_mm=1.2)
    int_jamb_R = beveled_y_plate(u_center + hw - in_pad, u_center + hw + 1.4, HATCH_Z0, HATCH_APEX_Z + 1.2, V_INT - 0.55, proud_mm=0.55, outward_sign=+1.0, anchor_mm=1.2)
    adds.extend([int_jamb_L, int_jamb_R])

    return batch_union(adds), portal_cut


def _build_sloped_bolted_blast_louver(
    u_center: float,
    width_mm: float = 15.6,
    z0: float = 8.2,
    z1: float = 24.6,
    n_fins: int = 4,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """Chunky Square Armored Bolted Blast Louver Housing mounted low-mid on the steep glacis."""
    hw = width_mm * 0.5
    v_top = _v_glacis(z1)
    v_bot = _v_glacis(z0)
    v_back = v_top + 3.2
    v_face = v_top - 1.25

    bezel_t = 2.2
    dz_bevel = max(1.8, abs(v_face - v_bot) * 1.18 + 1.2)
    z_bv_bot = max(3.3, z0 - dz_bevel)
    r_bezel = [
        np.asarray([
            [u_center - hw - bezel_t, _v_glacis(z_bv_bot) + 2.8, z_bv_bot],
            [u_center + hw + bezel_t, _v_glacis(z_bv_bot) + 2.8, z_bv_bot],
            [u_center + hw + bezel_t, _v_glacis(z_bv_bot) - 0.15, z_bv_bot],
            [u_center - hw - bezel_t, _v_glacis(z_bv_bot) - 0.15, z_bv_bot],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw - bezel_t, v_bot + 2.8, z0],
            [u_center + hw + bezel_t, v_bot + 2.8, z0],
            [u_center + hw + bezel_t, v_face, z0],
            [u_center - hw - bezel_t, v_face, z0],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw - bezel_t, v_top + 2.8, z1],
            [u_center + hw + bezel_t, v_top + 2.8, z1],
            [u_center + hw + bezel_t, v_face, z1],
            [u_center - hw - bezel_t, v_face, z1],
        ], dtype=np.float64),
        np.asarray([
            [u_center - hw - bezel_t + 0.75, v_top + 2.8, z1 + 1.4],
            [u_center + hw + bezel_t - 0.75, v_top + 2.8, z1 + 1.4],
            [u_center + hw + bezel_t - 0.75, v_top + 0.15, z1 + 1.4],
            [u_center - hw - bezel_t + 0.75, v_top + 0.15, z1 + 1.4],
        ], dtype=np.float64),
    ]
    bezel = loft_rings_manifold(r_bezel, cap_start=True, cap_end=True)

    rec_d = v_back - v_face
    top_drop = rec_d * 1.18
    cav_yz = [
        (v_face - 4.0, z0 + 1.7),
        (v_back, z0 + 1.7),
        (v_back, max(z0 + 4.2, z1 - 1.5 - top_drop)),
        (v_face, z1 - 1.5),
        (v_face - 4.0, z1 - 1.5 + 4.0 * 1.18),
    ]
    cavity_cut = extrude_yz_profile(cav_yz, u_center - hw + 0.35, u_center + hw - 0.35)

    blade_proud = rec_d - 0.55
    rise_bot = blade_proud * 1.22
    usable_h = (z1 - 1.8) - (z0 + 1.8) - rise_bot * 0.45
    pitch = usable_h / float(max(1, n_fins))
    fin_t = max(1.45, min(1.75, pitch * 0.45))
    fins: List[mf.Manifold] = []
    for k in range(n_fins):
        zb = z0 + 1.8 + k * pitch
        if zb + rise_bot + fin_t > z1 - 1.0:
            break
        v_anc = v_back + 1.8
        v_tip = v_back - blade_proud
        fin_yz = [
            (v_tip, zb + rise_bot),
            (v_back, zb),
            (v_anc, zb),
            (v_anc, zb + rise_bot + fin_t + 0.45),
            (v_back, zb + rise_bot + fin_t + 0.45),
            (v_tip, zb + rise_bot + fin_t),
        ]
        fins.append(extrude_yz_profile(fin_yz, u_center - hw - 0.6, u_center + hw + 0.6))

    bolts = [
        support_free_hex_bolt(r_base=0.86, proud_mm=0.58, axis="-Y", anchor_mm=1.1)
        .translate([u_center + sx * (hw + 1.0), v_face, zb])
        for sx in (-1.0, +1.0) for zb in (z0 + 1.1, z1 - 1.1)
    ]
    return bezel, cavity_cut, batch_union([*fins, *bolts])


def _build_interior_shell_rack_alcove(
    u_start: float,
    u_end: float,
    z_floor: float = 12.2,
    z_top: float = 28.6,
    depth_mm: float = 3.2,
    mode: str = "shell_rack",
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Signature E08 Interior Recessed Tactical Alcoves (`Z = 12.2 .. 28.6 mm`, flush `<= V_INT`)."""
    u0, u1 = min(u_start, u_end), max(u_start, u_end)
    v_back = V_INT - depth_mm
    top_drop = depth_mm * 1.18

    cav_yz = [
        (v_back, z_floor),
        (V_INT + 2.5, z_floor),
        (V_INT + 2.5, z_top + 2.5 * 1.18),
        (V_INT, z_top),
        (v_back, max(z_floor + 7.2, z_top - top_drop)),
    ]

    adds: List[mf.Manifold] = []
    if mode == "standing_only":
        cavity = extrude_yz_profile(cav_yz, u0, u1)
        n_stand = max(2, int(round((u1 - u0 - 1.8) / 3.5)))
        for sx in np.linspace(u0 + 2.0, u1 - 2.0, n_stand):
            r_sh, h_case, h_ogive = 1.18, 7.2, 3.4
            yc = v_back + r_sh + 0.35
            adds.append(mf.Manifold.cylinder(h_case, r_sh, r_sh, 14).translate([float(sx), yc, z_floor - 0.35]))
            adds.append(mf.Manifold.cylinder(h_ogive, r_sh, 0.35, 14).translate([float(sx), yc, z_floor + h_case - 0.40]))
            adds.append(box_xyz(float(sx) - 0.65, float(sx) + 0.65, v_back - 0.8, yc, z_floor - 0.35, z_floor + h_case - 0.6))
        return batch_union(adds), cavity

    u_mid = 0.5 * (u0 + u1)
    div_hw = 1.55 if mode == "twin_lockers" else 1.25
    cav_L = extrude_yz_profile(cav_yz, u0, u_mid - div_hw)
    cav_R = extrude_yz_profile(cav_yz, u_mid + div_hw, u1)
    cavity = batch_union([cav_L, cav_R])

    if mode == "twin_lockers":
        for ba, bb in ((u0, u_mid - div_hw), (u_mid + div_hw, u1)):
            uc = 0.5 * (ba + bb)
            bw = bb - ba
            if bw < 6.0:
                continue
            v_leaf = v_back + 1.10
            adds.append(beveled_y_plate(ba + 0.9, bb - 0.9, z_floor + 0.9, z_top - top_drop - 0.6, v_back, proud_mm=1.10, outward_sign=+1.0, anchor_mm=1.2))
            for zr in (z_floor + 3.2, z_floor + 8.6):
                adds.append(beveled_y_plate(ba + 1.8, bb - 1.8, zr, zr + 1.6, v_leaf, proud_mm=0.85, outward_sign=+1.0, anchor_mm=1.0))
            adds.append(beveled_y_plate(uc - 1.0, uc + 1.0, z_floor + 2.4, z_floor + 10.8, v_leaf, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.0))
            for bx in (ba + 2.4, bb - 2.4):
                for bz in (z_floor + 2.4, z_floor + 10.6):
                    adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.48, axis="+Y", anchor_mm=1.0).translate([bx, v_leaf, bz]))
        return batch_union(adds) if adds else mf.Manifold(), cavity

    left_w = (u_mid - div_hw) - u0
    n_stand = max(3, int(round((left_w - 2.0) / 3.8)))
    if left_w >= 8.0:
        for sx in np.linspace(u0 + 2.2, u_mid - div_hw - 2.2, n_stand):
            r_sh, h_case, h_ogive = 1.24, 7.8, 3.6
            yc = v_back + r_sh + 0.35
            adds.append(mf.Manifold.cylinder(h_case, r_sh, r_sh, 14).translate([float(sx), yc, z_floor - 0.35]))
            adds.append(mf.Manifold.cylinder(h_ogive, r_sh, 0.35, 14).translate([float(sx), yc, z_floor + h_case - 0.40]))
            adds.append(mf.Manifold.cylinder(0.85, r_sh + 0.16, r_sh + 0.16, 14).translate([float(sx), yc, z_floor + 1.1]))
            adds.append(box_xyz(float(sx) - 0.7, float(sx) + 0.7, v_back - 0.8, yc, z_floor - 0.35, z_floor + h_case - 0.6))

    right_w = u1 - (u_mid + div_hw)
    if right_w >= 9.0:
        z_mid_shelf = z_floor + 6.5
        sh_drop = (depth_mm - 0.3) * 1.18
        sh_yz = [
            (v_back - 0.8, z_mid_shelf - sh_drop),
            (v_back, z_mid_shelf - sh_drop),
            (V_INT - 0.25, z_mid_shelf),
            (V_INT - 0.25, z_mid_shelf + 1.25),
            (v_back - 0.8, z_mid_shelf + 1.25),
        ]
        adds.append(extrude_yz_profile(sh_yz, u_mid + 0.6, u1 + 0.5))

        shell_len = min(12.2, right_w - 2.6)
        uc_r = 0.5 * (u_mid + div_hw + u1)
        for z_tier in (z_floor, z_mid_shelf + 1.25):
            r_h = 1.18
            yc = v_back + r_h + 0.30
            pts_yz: List[Tuple[float, float]] = [(v_back - 0.7, z_tier - 0.35), (yc + r_h, z_tier - 0.35)]
            for k in range(11):
                ang = k * math.pi / 10.0
                pts_yz.append((yc + r_h * math.cos(ang), z_tier + r_h + r_h * math.sin(ang)))
            pts_yz.append((v_back - 0.7, z_tier + 2.0 * r_h))
            body = extrude_yz_profile(pts_yz, uc_r - shell_len * 0.5, uc_r + shell_len * 0.22)
            r_c0 = np.asarray([(uc_r + shell_len * 0.20, py, pz) for py, pz in pts_yz], dtype=np.float64)
            r_c1 = np.asarray([(uc_r + shell_len * 0.50, v_back + 0.5 + (py - v_back) * 0.30, z_tier + 0.35 + (pz - z_tier) * 0.40) for py, pz in pts_yz], dtype=np.float64)
            nose = loft_rings_manifold([r_c0, r_c1], cap_start=True, cap_end=True)
            adds.extend([body, nose])

    return batch_union(adds) if adds else mf.Manifold(), cavity


def _build_munitions_hatch_shutter(
    half_w: float = HATCH_HALF_W,
    spring_h: float = HATCH_SPRING_Z - HATCH_Z0,
    apex_h: float = HATCH_APEX_Z - HATCH_Z0,
    plug_depth: float = 5.2,
    clearance: float = 0.42,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Cycle 5 Stepped-Bevel Flush-Seating Armored Munitions-Hatch Shutter (`ov52 <= 0.15%`, `islands = 1`!):
      - Rear slip-fit plug (`z_flat = 0.0 .. 4.0 mm`): exact `0.42 mm/side` PLA Tough+ clearance.
      - Smooth `34.3 deg` flared outer armored faceplate lip (`z_flat = 4.0 .. 5.2 mm`, flaring
        `+0.82 mm` cleanly across sides & crown to `hw_face = half_w + 0.40 mm`!):
        COMPLETELY overlaps and hides the inner bore gap so Panels 5 & 6 show a razor-clean
        architectural bevel seam with ZERO stark dark perimeter void!
    """
    hw_plug = half_w - clearance                     # 6.98 mm
    spr_plug = spring_h - clearance * 0.75
    apx_plug = apex_h - 2.0 * clearance
    top_hw_plug = max(1.8, hw_plug - (apx_plug - spr_plug) * 0.85)

    fl_flare = 0.82                                  # Overlaps 7.40 mm bore by +0.40 mm!
    hw_face = hw_plug + fl_flare                     # 7.80 mm (0.38 mm clear inside 8.18 mm outer pocket!)
    spr_face = spr_plug + fl_flare * 0.35
    apx_face = apx_plug + fl_flare
    top_hw_face = max(1.8, hw_face - (apx_face - spr_face) * 0.85)

    def _peaked_ring(hw: float, spr: float, apx: float, thw: float, z: float) -> np.ndarray:
        return np.asarray([
            [-hw, 0.0, z],
            [+hw, 0.0, z],
            [+hw, spr, z],
            [+thw, apx, z],
            [-thw, apx, z],
            [-hw, spr, z],
        ], dtype=np.float64)

    # Single watertight loft: straight plug (0..4.0) -> 34.3-deg flare (4.0..5.2) -> armored faceplate (5.2..5.55)
    z_fl_bot = plug_depth - 1.20
    z_face_top = plug_depth + 0.35
    body = loft_rings_manifold([
        _peaked_ring(hw_plug, spr_plug, apx_plug, top_hw_plug, 0.0),
        _peaked_ring(hw_plug, spr_plug, apx_plug, top_hw_plug, z_fl_bot),
        _peaked_ring(hw_face, spr_face, apx_face, top_hw_face, plug_depth),
        _peaked_ring(hw_face - 0.32, spr_face - 0.12, apx_face - 0.32, max(1.6, top_hw_face - 0.25), z_face_top),
    ], cap_start=True, cap_end=True)

    # Crisp horizontal armor plating V-grooves carved cleanly across faceplate top!
    grooves: List[mf.Manifold] = []
    vp = [(-0.46, 0.38), (0.0, -0.68), (0.46, 0.38)]
    for gy in (4.5, 9.2, 13.8, 18.4):
        if gy < apx_face - 1.5:
            grooves.append(extrude_yz_profile(vp, -hw_face - 0.5, hw_face + 0.5).translate([0.0, gy, z_face_top]))

    adds: List[mf.Manifold] = []
    adds.append(chamfered_z_prism(hw_face * 1.66, 2.2, 1.35, ch_xy=0.35, ch_top=0.35).translate([0.0, 2.3, z_face_top - 0.55]))
    adds.append(chamfered_z_prism(hw_face * 1.66, 2.6, 1.60, ch_xy=0.35, ch_top=0.35).translate([0.0, 11.6, z_face_top - 0.55]))
    adds.append(chamfered_z_prism(hw_face * 1.44, 2.0, 1.35, ch_xy=0.35, ch_top=0.35).translate([0.0, 20.0, z_face_top - 0.55]))
    adds.append(chamfered_z_prism(1.9, 5.6, 1.72, ch_xy=0.35, ch_top=0.35).translate([0.0, 11.6, z_face_top - 0.45]))
    for sx in (-hw_face + 1.85, +hw_face - 1.85):
        adds.append(chamfered_z_prism(1.5, spr_face * 0.84, 1.15, ch_xy=0.30, ch_top=0.30).translate([sx, spr_face * 0.50, z_face_top - 0.50]))
    for bx in (-hw_face * 0.50, +hw_face * 0.50):
        adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.48, axis="+Z", anchor_mm=0.85).translate([bx, 11.6, z_face_top + 0.95]))
    for bx in (-hw_face * 0.40, +hw_face * 0.40):
        adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.44, axis="+Z", anchor_mm=0.85).translate([bx, 20.0, z_face_top + 0.68]))

    # Open-top fingernail pull-tab pocket at bottom center + 40-deg gabled blind plug flex kerfs (0% overhang!)
    def _gabled_kerf(xc: float, hw_k: float = 0.38, y0: float = 4.0, y1: float = 14.8, z_wall: float = z_fl_bot - 0.35) -> mf.Manifold:
        z_pk = z_wall + hw_k * 1.25  # 38.7-deg gabled roof -> 0.00% overhang!
        xz = [(xc - hw_k, -0.5), (xc + hw_k, -0.5), (xc + hw_k, z_wall), (xc, z_pk), (xc - hw_k, z_wall)]
        return extrude_xz_profile(xz, y0, y1)

    thru_cuts = [
        box_xyz(-2.6, +2.6, -0.6, 1.8, z_face_top - 0.70, z_face_top + 2.5),
        _gabled_kerf(-hw_plug + 1.28),
        _gabled_kerf(+hw_plug - 1.28),
    ]

    face_poly = ensure_ccw([(-hw_face + 0.2, 0.0), (+hw_face - 0.2, 0.0), (+hw_face - 0.2, spr_face), (+top_hw_face - 0.15, apx_face - 0.15), (-top_hw_face + 0.15, apx_face - 0.15), (-hw_face + 0.2, spr_face)])
    clip = mf.Manifold.extrude(mf.CrossSection([face_poly]), z_face_top + 4.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([batch_diff(body, grooves), batch_union(adds) ^ clip])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    # Upright copy: y=0 is plug/flange junction (`z_flat = plug_depth`), +Y is plug (`0..5.2`), -Y is faceplate!
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, plug_depth, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# Ground-Level Drop-Lock v2 Turntable Deck + Multi-Sided Detailed Ammo/Power Cabinets!
# ==============================================================================
def _build_turntable_deck_raw(
    poly_xy: List[Tuple[float, float]],
    hx_L: float,
    hy_L: float,
    hx_R: float,
    hy_R: float,
    lw_to_world,
    rw_to_world,
) -> Tuple[mf.Manifold, List[mf.Manifold]]:
    """
    Dead-flat Z=0 Grounded Drop-Lock v2 Artillery Pit Deck + Sunken Circular Turntable (32 bold
    top-surface perimeter rivets, deep concentric deck shadow groove, azimuth ticks, 24 gussets)
    + Multi-Sided Detailed Armored Ammo/Power Control Cabinets over BOTH H_L and H_R!!
    """
    pts_ccw = ensure_ccw(poly_xy)
    cs_base = mf.CrossSection([pts_ccw])
    cs_top = cs_base.offset(-0.65)
    top_poly = ensure_ccw([(float(p[0]), float(p[1])) for p in cs_top.to_polygons()[0]])
    if len(top_poly) == len(pts_ccw):
        r0 = np.asarray([(x, y, 0.0) for x, y in pts_ccw], dtype=np.float64)
        r1 = np.asarray([(x, y, SLAB_THICK - 0.65) for x, y in pts_ccw], dtype=np.float64)
        dists = [math.hypot(tx - pts_ccw[0][0], ty - pts_ccw[0][1]) for tx, ty in top_poly]
        s_idx = int(np.argmin(dists))
        top_aligned = top_poly[s_idx:] + top_poly[:s_idx]
        r2 = np.asarray([(x, y, SLAB_THICK) for x, y in top_aligned], dtype=np.float64)
        slab = loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True)
    else:
        slab = mf.Manifold.extrude(cs_base, SLAB_THICK)

    vp = [(-0.44, 0.26), (0.0, -0.58), (0.44, 0.26)]
    vp_sm = [(-0.34, 0.22), (0.0, -0.45), (0.34, 0.22)]
    score_cuts: List[mf.Manifold] = [
        extrude_yz_profile(vp, -88.0, +88.0).translate([0.0, 24.0, SLAB_THICK]),
        extrude_yz_profile(vp, -88.0, +88.0).translate([0.0, 50.0, SLAB_THICK]),
        extrude_yz_profile(vp, -88.0, +88.0).translate([0.0, 74.0, SLAB_THICK]),
        extrude_xz_profile(vp, 3.0, Y_DECK_REAR + 1.0).translate([-48.0, 0.0, SLAB_THICK]),
        extrude_xz_profile(vp, 3.0, Y_DECK_REAR + 1.0).translate([+48.0, 0.0, SLAB_THICK]),
        extrude_xz_profile(vp, 3.0, Y_DECK_REAR + 1.0).translate([0.0, 0.0, SLAB_THICK]),
    ]
    for hx in (-57.0, +57.0):
        hy = 62.0
        score_cuts.extend([
            extrude_yz_profile(vp_sm, hx - 5.5, hx + 5.5).translate([0.0, hy - 5.5, SLAB_THICK]),
            extrude_yz_profile(vp_sm, hx - 5.5, hx + 5.5).translate([0.0, hy + 5.5, SLAB_THICK]),
            extrude_xz_profile(vp_sm, hy - 5.5, hy + 5.5).translate([hx - 5.5, 0.0, SLAB_THICK]),
            extrude_xz_profile(vp_sm, hy - 5.5, hy + 5.5).translate([hx + 5.5, 0.0, SLAB_THICK]),
        ])
    slab = batch_diff(slab, score_cuts)

    apron_bolts: List[mf.Manifold] = []
    for bx, by in (
        (-61.5, 57.5), (-61.5, 66.5), (-52.5, 66.5), (-52.5, 57.5),
        (+61.5, 57.5), (+61.5, 66.5), (+52.5, 66.5), (+52.5, 57.5),
        (-36.0, 93.0), (-20.0, 93.0), (+20.0, 93.0), (+36.0, 93.0),
    ):
        apron_bolts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.46, axis="+Z", anchor_mm=0.90).translate([bx, by, SLAB_THICK - 0.05]))

    # Massive 64-Segment Cylindrical Armored Artillery Turntable Drum (`z_local = 6.4 .. 20.75 mm` -> Z=23.60 mm!)
    n_seg = 64
    drum = mf.Manifold.cylinder(TURNT_LOCAL_Z - SLAB_THICK + 0.8, R_DRUM, R_DRUM, n_seg).translate([0.0, Y_TURNT, SLAB_THICK - 0.8])
    z_mid_d = SLAB_THICK + 5.8
    drum_ring = batch_union([
        mf.Manifold.cylinder(1.00, R_DRUM - 0.1, R_DRUM + 0.80, n_seg).translate([0.0, Y_TURNT, z_mid_d - 1.00]),
        mf.Manifold.cylinder(1.30, R_DRUM + 0.80, R_DRUM + 0.80, n_seg).translate([0.0, Y_TURNT, z_mid_d]),
        mf.Manifold.cylinder(0.70, R_DRUM + 0.80, R_DRUM - 0.1, n_seg).translate([0.0, Y_TURNT, z_mid_d + 1.25]),
    ])

    # Crisp Deep Recessed Concentric Inner Deck Shadow Track (`R = 35.0 mm`, `0.72 mm` deep V-groove!)
    # + 4 subtle cardinal azimuth index tick grooves (`R = 33.0 .. 35.4 mm`)!
    r_gr_mid = R_PAD - 1.25
    gr_w = 0.68
    gr_d = 0.72
    gr_out = mf.Manifold.cylinder(gr_d + 0.35, r_gr_mid, r_gr_mid + gr_w, n_seg).translate([0.0, Y_TURNT, TURNT_LOCAL_Z - gr_d])
    gr_in = mf.Manifold.cylinder(gr_d + 0.45, r_gr_mid, r_gr_mid - gr_w, n_seg).translate([0.0, Y_TURNT, TURNT_LOCAL_Z - gr_d - 0.05])
    tick_vp = [(-0.38, 0.25), (0.0, -0.52), (+0.38, 0.25)]
    tick_cuts = [
        extrude_yz_profile(tick_vp, 32.8, 35.8).rotate([0.0, 0.0, deg]).translate([0.0, Y_TURNT, TURNT_LOCAL_Z])
        for deg in (0.0, 90.0, 180.0, 270.0)
    ]
    drum_scored = batch_diff(drum, [gr_out - gr_in, *tick_cuts])

    # Broad Heavy Bolted Circular Traverse-Ring Curb (`R_INNER = 36.2 .. R_OUTER = 42.0`, `5.8 mm` wide!)
    z_curb_top = TURNT_LOCAL_Z + 1.85    # World Z = 25.45 mm (+1.85 mm bold beveled traverse ring!)
    z_flare_bot = TURNT_LOCAL_Z - 1.85
    curb_outer = batch_union([
        mf.Manifold.cylinder(1.90, R_DRUM - 0.15, R_CURB_OUT, n_seg).translate([0.0, Y_TURNT, z_flare_bot]),
        mf.Manifold.cylinder(1.75, R_CURB_OUT, R_CURB_OUT, n_seg).translate([0.0, Y_TURNT, z_flare_bot + 1.85]),
        mf.Manifold.cylinder(0.65, R_CURB_OUT, R_CURB_OUT - 0.60, n_seg).translate([0.0, Y_TURNT, z_curb_top - 0.60]),
    ])
    curb_inner_cut = batch_union([
        mf.Manifold.cylinder(4.5, R_PAD, R_PAD, n_seg).translate([0.0, Y_TURNT, TURNT_LOCAL_Z]),
        mf.Manifold.cylinder(0.65, R_PAD, R_PAD + 0.65, n_seg).translate([0.0, Y_TURNT, z_curb_top - 0.60]),
    ])
    curb_ring = curb_outer - curb_inner_cut

    # 32 Bold High-Contrast Domed Perimeter Bolts around the circular traverse-ring top (`R = 39.1 mm`)
    # PLUS a matching inner ring of subtle flush deck-plate bolts (`R = 33.6 mm`, `0.28 mm` low-profile
    # bevel studs cleanly outside `R = 32.5 mm` -> keeps `Ø 65+ mm` unobstructed flat miniature pad!)
    n_bolts = 32
    r_bolt_ring = 39.10
    bolts: List[mf.Manifold] = []
    for k in range(n_bolts):
        ang = 2.0 * math.pi * (k / float(n_bolts))
        bx = r_bolt_ring * math.cos(ang)
        by = Y_TURNT + r_bolt_ring * math.sin(ang)
        bolts.append(support_free_hex_bolt(r_base=1.25, proud_mm=0.80, axis="+Z", anchor_mm=1.0, sides=8).translate([bx, by, z_curb_top - 0.05]))

    # 24 Radial Triangular Steel Gusset Brackets bracing turntable drum onto pit floor!
    gussets: List[mf.Manifold] = []
    n_gus = 24
    g_xz = [
        (R_DRUM - 1.2, SLAB_THICK - 0.5),
        (R_GUSSET, SLAB_THICK - 0.5),
        (R_GUSSET, SLAB_THICK + 1.3),
        (R_DRUM + 0.35, z_flare_bot + 0.35),
        (R_DRUM - 1.2, z_flare_bot + 0.35),
    ]
    g_one = extrude_xz_profile(g_xz, -1.05, +1.05)
    for k in range(n_gus):
        ang_deg = k * (360.0 / float(n_gus)) + 7.5
        gussets.append(g_one.rotate([0.0, 0.0, ang_deg]).translate([0.0, Y_TURNT, 0.0]))

    # === DETAILED MULTI-SIDED ARMORED AMMO/POWER CONTROL CABINETS OVER BOTH H_L AND H_R!! ===
    z_shroud_top = 26.60  # World Z = 29.45 mm (flush with interior ammo-shelf datum, 13.05 mm below parapet!)
    r_clr_shroud = R_BAND + 1.05  # 5.91 mm radial clearance around slim hinge barrel
    z_hinge_clr = (HINGE_H + 1.25 - DECK_SEAT_Z) + 0.80  # 18.80 mm local
    z_arm_clr = (HINGE_H - DECK_SEAT_Z) + 0.85          # 17.60 mm local

    # 1. Left Wing Multi-Sided Detailed Armored Ammo/Power Control Cabinet over H_L (`U_CUT_L = -30.5`)
    v_shL_in = 3.60
    v_shL_out = V_HL + r_clr_shroud + 1.50  # 17.61 mm
    cab_w = 22.8
    cab_d = v_shL_out - v_shL_in
    v_shL_mid = 0.5 * (v_shL_in + v_shL_out)

    # Stepped armored base plinth + main beveled cabinet body + stepped overhanging console lid (`40 deg`!)
    shL_plinth = chamfered_z_prism(cab_w + 1.2, cab_d + 1.0, SLAB_THICK + 2.2, ch_xy=2.0, ch_top=0.85).translate([U_CUT_L, v_shL_mid, 0.0])
    shL_body = chamfered_z_prism(cab_w, cab_d, z_shroud_top - 1.6, ch_xy=1.8, ch_top=0.35).translate([U_CUT_L, v_shL_mid, 0.0])
    shL_lid = chamfered_z_prism(cab_w + 0.9, cab_d + 0.8, 2.35, ch_xy=2.0, ch_bot=0.75, ch_top=0.75).translate([U_CUT_L, v_shL_mid, z_shroud_top - 2.35])

    # Detail ALL THREE EXPOSED FACES of the H_L Ammo/Power Cabinet (especially `-u` facing Panel 2!!):
    u_rear_face = U_CUT_L - cab_w * 0.5  # `-41.9 mm` — DIRECTLY FACES PANEL 2 CAMERA!!
    u_front_face = U_CUT_L + cab_w * 0.5
    shL_details: List[mf.Manifold] = [
        # (A) Rear-facing `-u` armored access door panel (prominent in Panel 2!): framed plate,
        #     3 horizontal louvered ribs, central vertical latch bar & 4 bold hex rivets!
        beveled_x_plate(v_shL_in + 2.2, v_shL_out - 2.2, SLAB_THICK + 3.0, z_shroud_top - 3.4, u_rear_face, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.2),
        beveled_x_plate(v_shL_mid - 0.85, v_shL_mid + 0.85, SLAB_THICK + 4.4, z_shroud_top - 4.8, u_rear_face - 0.90, proud_mm=0.65, outward_sign=-1.0, anchor_mm=1.0),
        *[
            beveled_x_plate(v_shL_in + 3.4, v_shL_out - 3.4, zr, zr + 1.45, u_rear_face - 0.90, proud_mm=0.58, outward_sign=-1.0, anchor_mm=1.0)
            for zr in (SLAB_THICK + 4.8, SLAB_THICK + 8.4, SLAB_THICK + 12.0)
        ],
        *[
            support_free_hex_bolt(r_base=0.78, proud_mm=0.50, axis="-X", anchor_mm=1.0).translate([u_rear_face - 0.85, vy, vz])
            for vy in (v_shL_in + 3.4, v_shL_out - 3.4) for vz in (SLAB_THICK + 4.4, z_shroud_top - 4.8)
        ],
        # (B) Front `+v` face (facing turntable): armored panel + recessed circular dial gauge + 4 bolts!
        beveled_y_plate(U_CUT_L - 7.4, U_CUT_L + 7.4, SLAB_THICK + 3.0, z_shroud_top - 3.4, v_shL_out - 0.10, proud_mm=0.95, outward_sign=+1.0, anchor_mm=1.2),
        beveled_y_plate(U_CUT_L - 6.2, U_CUT_L + 6.2, SLAB_THICK + 5.2, SLAB_THICK + 7.2, v_shL_out + 0.80, proud_mm=0.55, outward_sign=+1.0, anchor_mm=1.0),
        support_free_hex_bolt(r_base=2.2, proud_mm=0.75, axis="+Y", anchor_mm=1.0, sides=16).translate([U_CUT_L, v_shL_out + 0.80, z_shroud_top - 7.8]),
        *[
            support_free_hex_bolt(r_base=0.75, proud_mm=0.48, axis="+Y", anchor_mm=1.0).translate([U_CUT_L + sx * 5.6, v_shL_out + 0.80, sz])
            for sx in (-1.0, +1.0) for sz in (SLAB_THICK + 4.4, z_shroud_top - 4.8)
        ],
        # (C) Forward `+u` face: armored strap & twin bolts!
        beveled_x_plate(v_shL_in + 2.8, v_shL_out - 2.8, SLAB_THICK + 4.0, z_shroud_top - 4.2, u_front_face, proud_mm=0.80, outward_sign=+1.0, anchor_mm=1.2),
        # (D) Top console lid (`+Z`): raised recessed inspection hatch & 4 bold corner hex bolts!
        chamfered_z_prism(cab_w - 6.0, cab_d - 4.2, 0.85, ch_xy=0.9, ch_top=0.35).translate([U_CUT_L, v_shL_mid, z_shroud_top - 0.15]),
        *[
            support_free_hex_bolt(r_base=0.76, proud_mm=0.48, axis="+Z", anchor_mm=0.9).translate([U_CUT_L + sx * 8.2, v_shL_mid + sy * 4.2, z_shroud_top - 0.05])
            for sx in (-1.0, +1.0) for sy in (-1.0, +1.0)
        ],
    ]
    # Crisp V-groove framing top console hatch
    vp_cab = [(-0.34, 0.22), (0.0, -0.45), (+0.34, 0.22)]
    shL_top_grooves = [
        extrude_yz_profile(vp_cab, U_CUT_L - 6.2, U_CUT_L + 6.2).translate([0.0, v_shL_mid - 2.6, z_shroud_top + 0.70]),
        extrude_yz_profile(vp_cab, U_CUT_L - 6.2, U_CUT_L + 6.2).translate([0.0, v_shL_mid + 2.6, z_shroud_top + 0.70]),
    ]
    shroud_L_loc = batch_diff(batch_union([shL_plinth, shL_body, shL_lid, *shL_details]), shL_top_grooves)
    shroud_L = lw_to_world(shroud_L_loc)
    shroud_L = shroud_L - mf.Manifold.cylinder(z_shroud_top + 4.0, R_GUSSET + 1.35, R_GUSSET + 1.35, 64).translate([0.0, Y_TURNT, -1.0])

    bore_L = batch_union([
        mf.Manifold.cylinder(z_hinge_clr + 1.0, r_clr_shroud, r_clr_shroud, 32).translate([hx_L, hy_L, -1.0]),
        mf.Manifold.cylinder(r_clr_shroud * 1.18, r_clr_shroud, 0.15, 32).translate([hx_L, hy_L, z_hinge_clr - 0.05]),
    ])
    arm_slot_L_yz = [
        (2.8, -1.0),
        (V_HL + 1.2, -1.0),
        (V_HL + 1.2, z_arm_clr),
        (2.8, min(z_shroud_top - 1.2, z_arm_clr + (V_HL + 1.2 - 2.8) * 1.16)),
    ]
    arm_slot_L = lw_to_world(extrude_yz_profile(arm_slot_L_yz, U_CUT_L - 10.6, U_CUT_L + 10.6))

    # 2. Front-Right 120-deg Corner Armored Conduit Pilaster Shroud over H_R (`hx_R = +37.75, hy_R = +8.30`)
    shR_cyl = mf.Manifold.cylinder(z_shroud_top - 1.4, r_clr_shroud + 2.4, r_clr_shroud + 2.4, 8).rotate([0.0, 0.0, 22.5]).translate([hx_R, hy_R, 0.0])
    shR_lid = mf.Manifold.cylinder(1.50, r_clr_shroud + 2.9, r_clr_shroud + 2.0, 8).rotate([0.0, 0.0, 22.5]).translate([hx_R, hy_R, z_shroud_top - 1.50])
    shR_c_wing = box_xyz(hx_R - 11.0, hx_R + 10.0, 3.60, hy_R + 1.4, 0.0, z_shroud_top - 1.4)
    shR_r_wing = rw_to_world(box_xyz(-3.0, +20.2, 3.60, HY_R + 2.6, 0.0, z_shroud_top - 1.4))
    shR_bolts = [
        support_free_hex_bolt(r_base=0.72, proud_mm=0.45, axis="+Z", anchor_mm=0.9)
        .translate([hx_R + 4.8 * math.cos(a), hy_R + 4.8 * math.sin(a), z_shroud_top - 0.05])
        for a in (math.radians(60), math.radians(150), math.radians(240), math.radians(330))
    ]
    shroud_R = batch_union([shR_cyl, shR_lid, shR_c_wing, shR_r_wing, *shR_bolts])

    bore_R = batch_union([
        mf.Manifold.cylinder(z_hinge_clr + 1.0, r_clr_shroud, r_clr_shroud, 32).translate([hx_R, hy_R, -1.0]),
        mf.Manifold.cylinder(r_clr_shroud * 1.18, r_clr_shroud, 0.15, 32).translate([hx_R, hy_R, z_hinge_clr - 0.05]),
    ])
    arm_slot_Rc_yz = [
        (2.8, -1.0),
        (hy_R + 1.2, -1.0),
        (hy_R + 1.2, z_arm_clr),
        (2.8, min(z_shroud_top - 1.2, z_arm_clr + (hy_R + 1.2 - 2.8) * 1.16)),
    ]
    arm_slot_Rc = extrude_yz_profile(arm_slot_Rc_yz, hx_R - 10.2, hx_R + 10.0)
    arm_slot_Rr_yz = [
        (2.8, -1.0),
        (HY_R + 2.0, -1.0),
        (HY_R + 2.0, z_arm_clr),
        (2.8, min(z_shroud_top - 1.2, z_arm_clr + (HY_R + 2.0 - 2.8) * 1.16)),
    ]
    arm_slot_Rr = rw_to_world(extrude_yz_profile(arm_slot_Rr_yz, -3.5, +20.0))

    full = batch_union([slab, *apron_bolts, drum_scored, drum_ring, curb_ring, *bolts, *gussets, shroud_L, shroud_R])
    clip_deck = mf.Manifold.extrude(cs_base, z_shroud_top + 4.5).translate([0.0, 0.0, -0.5])
    return full ^ clip_deck, [bore_L, arm_slot_L, bore_R, arm_slot_Rc, arm_slot_Rr]


# ==============================================================================
# Panel Builders (Center, Left Wing, Right Wing)
# ==============================================================================
def _build_center_panel_raw() -> Tuple[mf.Manifold, mf.Manifold]:
    """Center Wall (`u in [-44.5..+44.5]`): Widened battered corners + bold capstone + crisp angular spalls."""
    u0, u1 = -CENTER_HALF_W - 8.5, +CENTER_HALF_W + 8.5
    rib_us = (-33.8, 0.0, +33.8)
    core = _build_sloped_glacis_core(u0, u1, rib_us=rib_us)

    ribs = [
        _build_tapered_blast_rib(-33.8, w_bot=7.4, w_top=5.4, proud_bot=2.65, proud_top=2.30),
        _build_tapered_blast_rib(0.0, w_bot=7.8, w_top=5.8, proud_bot=2.75, proud_top=2.40),
        _build_tapered_blast_rib(+33.8, w_bot=7.4, w_top=5.4, proud_bot=2.65, proud_top=2.30),
    ]

    hatch_adds: List[mf.Manifold] = []
    hatch_cuts: List[mf.Manifold] = []
    for uh in HATCH_US:
        ha, hc = _build_hatch_portal_surround(uh)
        hatch_adds.append(ha)
        hatch_cuts.append(hc)

    rack_adds, rack_cut = _build_interior_shell_rack_alcove(-6.6, +6.6, z_floor=12.2, z_top=28.6, depth_mm=3.2, mode="standing_only")

    # Crisp angular geometric concrete spall chips, buttress edge notches & formwork tie-rod dimples!
    spall_cuts = [
        _build_crisp_concrete_spall_cutter(+42.8, 17.5, w_mm=5.6, h_mm=4.4, depth_mm=1.65, seed=8501),  # Corner prow spall!
        _build_crisp_concrete_spall_cutter(+41.0, 29.0, w_mm=4.2, h_mm=3.4, depth_mm=1.35, seed=8502),
        _build_crisp_concrete_spall_cutter(-42.5, 25.5, w_mm=4.8, h_mm=3.8, depth_mm=1.50, seed=8503),
        _build_crisp_concrete_spall_cutter(-41.2, 13.5, w_mm=3.6, h_mm=3.0, depth_mm=1.25, seed=8504),
        _build_rib_flank_chip_cutter(-33.8 + 3.2, 23.5, side_sign=+1.0, w_mm=2.4, h_mm=5.8, depth_mm=2.0),
        _build_rib_flank_chip_cutter(+3.4, 14.5, side_sign=+1.0, w_mm=2.2, h_mm=5.4, depth_mm=1.9),
        _build_rib_flank_chip_cutter(+33.8 - 3.2, 29.0, side_sign=-1.0, w_mm=2.1, h_mm=5.0, depth_mm=1.8),
        _build_parapet_edge_chip_cutter(-24.5, w_mm=6.8, drop_z_mm=2.2, v_depth_mm=3.2),
        _build_parapet_edge_chip_cutter(+10.0, w_mm=5.8, drop_z_mm=1.9, v_depth_mm=2.8),
        # Authentic cast-ferrocrete formwork tie-rod dimples!
        *[_build_formwork_tie_dimple(ux, uz) for ux in (-41.5, +41.5) for uz in (9.5, 22.5, 34.5)],
    ]

    wall = batch_union([core, *ribs, *hatch_adds])
    wall = batch_diff(wall, [*hatch_cuts, rack_cut, *spall_cuts])
    wall = batch_union([wall, rack_adds])
    return wall, batch_union(hatch_cuts)


def _build_wing_panel_raw(side: str) -> mf.Manifold:
    """Build Left or Right Squat Battered Wing with bold capstone, crisp angular spalls & twin interior alcoves."""
    sgn = -1.0 if side == "left" else +1.0

    def _u(d: float) -> float:
        return sgn * float(d)

    u_lo = min(_u(-8.5), _u(WING_LEN))
    u_hi = max(_u(-8.5), _u(WING_LEN))

    if side == "right":
        rib_ds = (7.2, 42.5, 72.0)
        louver_specs = [(26.8, 15.6), (57.5, 15.6)]
        rack_span = (+19.0, +76.5)
        rack_mode = "shell_rack"
        spall_cuts = [
            _build_crisp_concrete_spall_cutter(+26.8, 32.8, w_mm=5.2, h_mm=4.0, depth_mm=1.55, seed=8551),
            _build_crisp_concrete_spall_cutter(+57.8, 33.2, w_mm=4.6, h_mm=3.6, depth_mm=1.40, seed=8552),
            _build_crisp_concrete_spall_cutter(+1.5, 21.5, w_mm=4.4, h_mm=3.6, depth_mm=1.45, seed=8553),
            _build_rib_flank_chip_cutter(+42.5 - 3.2, 19.0, side_sign=-1.0, w_mm=2.3, h_mm=5.6, depth_mm=2.0),
            _build_rib_flank_chip_cutter(+72.0 - 3.0, 27.0, side_sign=-1.0, w_mm=2.1, h_mm=5.0, depth_mm=1.8),
            _build_parapet_edge_chip_cutter(+30.5, w_mm=7.4, drop_z_mm=2.2, v_depth_mm=3.2),
            _build_parapet_edge_chip_cutter(+63.0, w_mm=6.0, drop_z_mm=1.9, v_depth_mm=2.8),
            *[_build_formwork_tie_dimple(ux, 33.2) for ux in (+18.5, +35.0, +49.5, +65.0)],
        ]
    else:
        rib_ds = (7.2, 35.4, 72.0)
        louver_specs = [(20.0, 12.6), (54.0, 15.6)]
        rack_span = (-76.5, -43.0)
        rack_mode = "twin_lockers"
        spall_cuts = [
            _build_crisp_concrete_spall_cutter(-54.0, 32.8, w_mm=5.2, h_mm=4.0, depth_mm=1.55, seed=8531),
            _build_crisp_concrete_spall_cutter(-20.0, 32.6, w_mm=4.4, h_mm=3.6, depth_mm=1.40, seed=8532),
            _build_crisp_concrete_spall_cutter(-1.5, 23.0, w_mm=4.2, h_mm=3.4, depth_mm=1.40, seed=8533),
            _build_rib_flank_chip_cutter(-72.0 + 3.0, 21.0, side_sign=+1.0, w_mm=2.2, h_mm=5.4, depth_mm=1.9),
            _build_rib_flank_chip_cutter(-35.4 - 3.1, 28.5, side_sign=-1.0, w_mm=2.1, h_mm=5.0, depth_mm=1.8),
            _build_parapet_edge_chip_cutter(-50.5, w_mm=7.2, drop_z_mm=2.2, v_depth_mm=3.2),
            _build_parapet_edge_chip_cutter(-18.5, w_mm=5.8, drop_z_mm=1.9, v_depth_mm=2.8),
            *[_build_formwork_tie_dimple(ux, 33.2) for ux in (-44.5, -63.0)],
        ]

    core = _build_sloped_glacis_core(u_lo, u_hi, rib_us=[_u(d) for d in rib_ds], step_down_side=side)
    ribs = [_build_tapered_blast_rib(_u(d), w_bot=7.2, w_top=5.4, proud_bot=2.65, proud_top=2.30, z_top=(WALL_H - 0.20 if d < 68.0 else WALL_H - 1.1)) for d in rib_ds]

    l_bezels: List[mf.Manifold] = []
    l_cuts: List[mf.Manifold] = []
    l_fins: List[mf.Manifold] = []
    for ld, lw in louver_specs:
        bz, lc, fn = _build_sloped_bolted_blast_louver(_u(ld), width_mm=lw, z0=8.2, z1=24.6, n_fins=4)
        l_bezels.append(bz)
        l_cuts.append(lc)
        l_fins.append(fn)

    rack_adds, rack_cut = _build_interior_shell_rack_alcove(rack_span[0], rack_span[1], z_floor=12.2, z_top=28.6, depth_mm=3.2, mode=rack_mode)

    wall = batch_union([core, *ribs, *l_bezels])
    wall = batch_diff(wall, [*l_cuts, rack_cut, *spall_cuts])
    wall = batch_union([wall, *l_fins, rack_adds])
    return wall


def _build_ground_corbel_pad(u0: float, u1: float, boss_u: float) -> mf.Manifold:
    """Grounded Z=0..LEDGE_Z Drop-Lock v2 concrete foundation pad + full-height drafted gravity boss!"""
    pad = box_xyz(u0, u1, V_INT - 1.6, V_CORBEL_TIP, 0.0, LEDGE_Z)
    boss = build_drop_lock_v2_boss(
        base_len_mm=8.4, base_wid_mm=2.4, top_len_mm=6.0, top_wid_mm=1.1,
        height_mm=2.8, embed_mm=0.80,
    ).translate([boss_u, V_BOSS, LEDGE_Z])
    return batch_union([pad, boss])


# ==============================================================================
# Complete Kit Assembly & Mandatory Kinematics Verification
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    c30 = math.cos(math.radians(30.0))
    p_ref_L = (-CENTER_HALF_W, V_EXT_REF)
    p_ref_R = (+CENTER_HALF_W, V_EXT_REF)

    # 1. Build crisp museum-polish parametric panels with exact angular masonry spalls & bold capstones!
    raw_center, hatch_cuts_c = _build_center_panel_raw()
    raw_left_loc = _build_wing_panel_raw("left")
    raw_right_loc = _build_wing_panel_raw("right")

    # 2. Cycle 5 Ultra-Clean BattleForge Edge Wear & Cast-Ferrocrete Grain (ZERO soft circular craters!)
    raw_center, _ = run_battleforge_panel(
        raw_center, preset=BATTLE_PRESET, intensity=0.55,
        craters=(), bursts=(), explicit_cracks=(),
        exclude_boxes=(
            (-29.5, -5.5, -18.0, +4.5, 0.0, 37.5),    # Protect rabbeted hatches, deep lintel rivets & jambs!
            (+5.5, +29.5, -18.0, +4.5, 0.0, 37.5),
            (-9.0, +9.0, -2.0, +5.0, 9.5, 31.5),      # Protect interior shell niche!
            (-54.0, +54.0, -18.0, +5.0, 37.0, 44.0),  # Protect razor-sharp stepped capstone & anchor bolts!
            (-54.0, +54.0, -18.0, +5.0, 0.0, 3.6),    # Protect dead-flat bed & plinth foot!
        ),
        y_ext_limit=V_EXT_BOT - 3.4,
        y_int_limit=V_INT + 0.02,
        edge_chip_depth_mm=0.95,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.85,
        target_tris=120_000,
        seed=8500,
    )
    raw_center = raw_center - hatch_cuts_c

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc, preset=BATTLE_PRESET, intensity=0.55,
        craters=(), bursts=(), explicit_cracks=(),
        exclude_boxes=(
            (-28.5, -11.0, -17.0, +4.0, 4.0, 28.5),   # Left Louver 1
            (-64.5, -43.5, -17.0, +4.0, 4.0, 28.5),   # Left Louver 2
            (-35.0, -26.0, -17.0, +5.0, 0.0, 44.5),   # Clean H_L seam zone
            (-80.0, -40.0, -2.0, +5.0, 9.5, 31.5),    # Protect interior twin armored lockers!
            (-88.0, -73.0, -17.0, +5.0, 0.0, 42.5),   # Protect crisp recessed outer wing cheek & plinth wrap!
            (-88.0, +12.0, -18.0, +5.0, 37.0, 44.0),  # Protect razor-sharp stepped capstone & anchor bolts!
            (-88.0, +12.0, -18.0, +5.0, 0.0, 3.6),
        ),
        y_ext_limit=V_EXT_BOT - 3.4,
        y_int_limit=V_INT + 0.02,
        edge_chip_depth_mm=0.95,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.85,
        target_tris=115_000,
        seed=8530,
    )

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc, preset=BATTLE_PRESET, intensity=0.55,
        craters=(), bursts=(), explicit_cracks=(),
        exclude_boxes=(
            (+16.5, +37.0, -17.0, +4.0, 4.0, 28.5),   # Right Louver 1
            (+47.0, +68.0, -17.0, +4.0, 4.0, 28.5),   # Right Louver 2
            (+8.5, +15.5, -17.0, +5.0, 0.0, 44.5),    # Clean H_R radial-ray seam zone
            (+16.5, +79.5, -2.0, +5.0, 9.5, 31.5),    # Protect interior twin shell-rack alcove!
            (+73.0, +88.0, -17.0, +5.0, 0.0, 42.5),   # Protect crisp recessed outer wing cheek & plinth wrap!
            (-12.0, +88.0, -18.0, +5.0, 37.0, 44.0),  # Protect razor-sharp stepped capstone & anchor bolts!
            (-12.0, +88.0, -18.0, +5.0, 0.0, 3.6),
        ),
        y_ext_limit=V_EXT_BOT - 3.4,
        y_int_limit=V_INT + 0.02,
        edge_chip_depth_mm=0.95,
        edge_chip_cell_mm=10.5,
        surface_relief_mm=0.08,
        sculpt_edge_mm=0.85,
        target_tris=115_000,
        seed=8550,
    )

    upper_int_shave = box_xyz(-95.0, +95.0, V_INT + 0.02, V_INT + 8.0, LEDGE_Z - 0.2, WALL_H + 6.0)
    raw_center = raw_center - upper_int_shave
    raw_left_loc = raw_left_loc - upper_int_shave
    raw_right_loc = raw_right_loc - upper_int_shave

    # 3. Ground-Level Drop-Lock v2 Foundation Pads + Drafted Gravity Bosses (`Z = 0 .. 2.80 mm`)
    corb_cL = _build_ground_corbel_pad(-29.0, -18.0, -23.5)
    corb_cR = _build_ground_corbel_pad(+18.0, +29.0, +23.5)
    corb_lW = _build_ground_corbel_pad(-67.0, -56.0, -61.5)
    corb_rW = _build_ground_corbel_pad(+39.0, +50.0, +44.5)
    cleat_lW = box_xyz(-81.5, -72.0, V_INT - 1.4, V_INT + 3.2, 0.0, LEDGE_Z)
    cleat_rW = box_xyz(+72.0, +81.5, V_INT - 1.4, V_INT + 3.2, 0.0, LEDGE_Z)

    raw_center = batch_union([raw_center, corb_cL, corb_cR])
    raw_left_loc = batch_union([raw_left_loc, corb_lW, cleat_lW])
    raw_right_loc = batch_union([raw_right_loc, corb_rW, cleat_rW])

    # 4. Assemble 3-Panel 120-deg Gun Pit with WIDENED SEAMLESS CORNERS & SHROUDED HIDDEN HINGES!
    raw_left_stub_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L + SEAM_GAP, 0.0, +1.0, 0.0)
    raw_left_mov_loc = clip_halfplane_2d(raw_left_loc, U_CUT_L - SEAM_GAP, 0.0, -1.0, 0.0)

    def _lw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_REF, 0.0]).rotate([0.0, 0.0, -60.0]).translate([p_ref_L[0], p_ref_L[1], 0.0])

    def _rw_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, -V_EXT_REF, 0.0]).rotate([0.0, 0.0, +60.0]).translate([p_ref_R[0], p_ref_R[1], 0.0])

    raw_left_stub = _lw_to_world(raw_left_stub_loc)
    raw_left_moving = _lw_to_world(raw_left_mov_loc)
    raw_right = _rw_to_world(raw_right_loc)

    a_m60 = math.radians(-60.0)
    hx_L = p_ref_L[0] + U_CUT_L * math.cos(a_m60) - (V_HL - V_EXT_REF) * math.sin(a_m60)
    hy_L = p_ref_L[1] + U_CUT_L * math.sin(a_m60) + (V_HL - V_EXT_REF) * math.cos(a_m60)

    d_bis_R = (HY_R - V_EXT_REF) / c30
    hx_R = p_ref_R[0] - 0.5 * d_bis_R
    hy_R = HY_R

    dv_bot = V_EXT_BOT - V_EXT_REF
    qx = p_ref_R[0] + 0.5 * U_SEAM_R_BOT - c30 * dv_bot
    qy = p_ref_R[1] + c30 * U_SEAM_R_BOT + 0.5 * dv_bot
    rx_ray, ry_ray = qx - hx_R, qy - hy_R
    l_ray = math.hypot(rx_ray, ry_ray)
    rx_u, ry_u = rx_ray / l_ray, ry_ray / l_ray
    nx_R, ny_R = -ry_u, +rx_u
    nx_C, ny_C = -nx_R, -ny_R

    ov_m = 0.35
    c_miter_L = (p_ref_L[0] - c30 * ov_m, p_ref_L[1] + 0.5 * ov_m, +c30, -0.5)
    l_miter_L = (p_ref_L[0] + c30 * ov_m, p_ref_L[1] - 0.5 * ov_m, -c30, +0.5)
    c_miter_R = (p_ref_R[0] + c30 * ov_m, p_ref_R[1] + 0.5 * ov_m, -c30, -0.5)
    r_miter_R = (p_ref_R[0] - c30 * ov_m, p_ref_R[1] - 0.5 * ov_m, +c30, +0.5)

    center_main = clip_halfplane_2d(clip_halfplane_2d(raw_center, *c_miter_L), *c_miter_R)
    left_stub_clean = clip_halfplane_2d(raw_left_stub, *l_miter_L)
    c_ray_plane = (hx_R + nx_C * SEAM_GAP, hy_R + ny_C * SEAM_GAP, nx_C, ny_C)
    r_ray_plane = (hx_R + nx_R * SEAM_GAP, hy_R + ny_R * SEAM_GAP, nx_R, ny_R)

    right_corner_stub = clip_halfplane_2d(clip_halfplane_2d(raw_right, *r_miter_R), *c_ray_plane)
    raw_center_cut = clip_halfplane_2d(batch_union([center_main, left_stub_clean, right_corner_stub]), *c_ray_plane)
    raw_right_cut = clip_halfplane_2d(raw_right, *r_ray_plane)

    def _recessed_hinge_well(hx: float, hy: float) -> mf.Manifold:
        z_well_top = HINGE_H + 1.85
        cyl = mf.Manifold.cylinder(z_well_top + 2.0, R_CLR, R_CLR, 36).translate([hx, hy, -2.0])
        cone = mf.Manifold.cylinder(R_CLR * 1.18, R_CLR, 0.15, 36).translate([hx, hy, z_well_top - 0.05])
        return batch_union([cyl, cone])

    well_L = _recessed_hinge_well(hx_L, hy_L)
    well_R = _recessed_hinge_well(hx_R, hy_R)
    raw_center_cut = batch_diff(raw_center_cut, [well_L, well_R])
    raw_left_moving = raw_left_moving - well_L
    raw_right_cut = raw_right_cut - well_R

    hLc_loc, hLw_loc = build_hidden_interior_pip_hinge(
        U_CUT_L, V_HL,
        total_h_mm=HINGE_H, n_knuckles=3,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-55.0, even_arm_len_mm=13.2, even_arm_half_w_mm=2.8,
        even_clip_planes=[
            (U_CUT_L + SEAM_GAP, 0.0, +1.0, 0.0),
            (0.0, -1.2, 0.0, +1.0),
        ],
        odd_arm_angle_deg=-125.0, odd_arm_len_mm=13.2, odd_arm_half_w_mm=2.8,
        odd_clip_planes=[
            (U_CUT_L - SEAM_GAP, 0.0, -1.0, 0.0),
            (0.0, -1.2, 0.0, +1.0),
        ],
        style="industrial", top_cap=True,
    )
    hLc, hLw = _lw_to_world(hLc_loc), _lw_to_world(hLw_loc)

    dv_clip_r = -1.2 - V_EXT_REF
    rw_back_pt = (p_ref_R[0] - c30 * dv_clip_r, p_ref_R[1] + 0.5 * dv_clip_r)
    hRc, hRw = build_hidden_interior_pip_hinge(
        hx_R, hy_R,
        total_h_mm=HINGE_H, n_knuckles=3,
        r_shaft_mm=R_SHAFT, r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE, r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H, radial_clear_mm=RADIAL_CLR, axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-112.0, even_arm_len_mm=13.2, even_arm_half_w_mm=2.8,
        even_clip_planes=[
            c_ray_plane,
            (0.0, -1.2, 0.0, +1.0),
            (0.0, hy_R - 0.35, 0.0, -1.0),
        ],
        odd_arm_angle_deg=+22.0, odd_arm_len_mm=15.6, odd_arm_half_w_mm=2.8,
        odd_clip_planes=[
            r_ray_plane,
            (rw_back_pt[0], rw_back_pt[1], -c30, +0.5),
        ],
        style="industrial", top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_cut, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 5. Build Coplanar Wing-Aligned Drop-Lock v2 Turntable Deck + Multi-Sided Detailed Cabinets!
    v_deck_in = V_INT + 0.55
    dv_in = v_deck_in - V_EXT_REF

    def _x_left_at(yv: float) -> float:
        return -CENTER_HALF_W + (dv_in - 0.5 * (yv - V_EXT_REF)) / c30

    x_tip_R = +CENTER_HALF_W + 0.5 * WING_LEN - c30 * dv_in
    y_tip_R = V_EXT_REF + c30 * WING_LEN + 0.5 * dv_in
    x_tip_L = -x_tip_R
    x_fl = _x_left_at(v_deck_in)
    x_rear_apron = max(40.0, x_tip_R - (Y_DECK_REAR - y_tip_R) * math.sqrt(3.0))
    deck_poly = ensure_ccw([
        (x_fl, v_deck_in),
        (-x_fl, v_deck_in),
        (x_tip_R, y_tip_R),
        (+x_rear_apron, Y_DECK_REAR),
        (-x_rear_apron, Y_DECK_REAR),
        (x_tip_L, y_tip_R),
    ])
    deck_raw, shroud_cuts = _build_turntable_deck_raw(
        deck_poly, hx_L, hy_L, hx_R, hy_R, _lw_to_world, _rw_to_world,
    )

    sock_p = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.4, base_wid_mm=2.4, top_len_mm=6.0, top_wid_mm=1.1,
        height_mm=2.8, clearance_mm=0.48, lead_in_mm=0.75, extra_top_mm=0.50,
    )
    cuts_d = [
        sock_p.translate([-23.5, V_BOSS, 0.0]),
        sock_p.translate([+23.5, V_BOSS, 0.0]),
        _lw_to_world(sock_p.translate([-61.5, V_BOSS, 0.0])),
        _rw_to_world(sock_p.translate([+44.5, V_BOSS, 0.0])),
        *shroud_cuts,
        build_finger_lift_cove_cutter(width_mm=24.0, depth_y_mm=4.4, height_z_mm=3.2).translate([0.0, Y_DECK_REAR, 0.0]),
    ]
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck_raw, cuts_d)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, Y_TURNT, 26.0, 0.92)))

    # 6. Build 2 Removable Stepped-Bevel Print-Flat Ground-Level Armored Munitions-Hatch Shutters!
    sh_flat, sh_up = _build_munitions_hatch_shutter(plug_depth=5.2, clearance=0.42)
    v_sh_front = _v_glacis(HATCH_APEX_Z) - 0.15  # Matches stepped portal outer pocket cleanly!
    sh_L_seat = sh_up.translate([HATCH_US[0], v_sh_front, HATCH_Z0 + 0.42])
    sh_R_seat = sh_up.translate([HATCH_US[1], v_sh_front, HATCH_Z0 + 0.42])

    # 7. MANDATORY KINEMATIC VERIFICATION GATES (10-Step Fold + 25-Step +Z Extraction + Shutter Clash!)
    center_with_shutters = batch_union([center_wall, sh_L_seat, sh_R_seat])

    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, hx_L, hy_L, -120.0 * t_l),
            center_with_shutters,
            rotate_around_z(right_wing, hx_R, hy_R, +120.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    deck_seated = deck.translate([0.0, 0.0, DECK_SEAT_Z])
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=160.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_wing, hx_L, hy_L, -120.0),
        center_wall,
        sh_L_seat,
        sh_R_seat,
        rotate_around_z(right_wing, hx_R, hy_R, +120.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        walls_pip,
        deck_seated,
        sh_flat.translate([HATCH_US[0], -30.0, 0.0]),
        sh_flat.translate([HATCH_US[1], -30.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": TURNTABLE_Z,
        "hero_azim_deg": +34.0,
        "rear_azim_deg": -146.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e08_hinged_walls": walls_pip,
            "e08_turntable_deck": deck,
            "e08_shutter_hatchL": sh_flat,
            "e08_shutter_hatchR": sh_flat,
        },
        "pip_keys": ("e08_hinged_walls",),
        "floor_keys": ("e08_turntable_deck",),
        "shutter_keys": ("e08_shutter_hatchL", "e08_shutter_hatchR"),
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
