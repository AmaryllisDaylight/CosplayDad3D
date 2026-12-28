#!/usr/bin/env python3
"""
Cycle 6 Expo FoldForge Kit `E09` — Foldable Siege Gatehouse Bastion (Cycle 5 — Final Pre-Ship Polish)
=====================================================================================================
3-Panel 90-deg U-Shaped Brutalist Siege Gatehouse (~167 x 106 x 98.2 mm) — Cycle 5 Refinements:
  1. RAZOR-CRISP ANGULAR BATTLE DAMAGE & CLEAN-RIMMED CRATERS (ZERO MOTTLED/CRUSTY NOISE!):
       - Eliminated soft Voronoi mottling & stepped/ragged chamfer intersections on front piers,
         lower buttress bases, and arch spandrels (Panels 5 & 6)!
       - Replaced noisy mesh displacement with clean-rimmed multi-tiered concave faceted craters,
         crisp hexagonal-conical autocannon bursts, and sharp angular beveled edge chips strictly
         clear of architectural bevel seams -> razor-sharp 12-deg grazing light & 2.2x Macro!
       - Aligned front wall, fluted pilaster, and corner buttress plinth tiers to unified datum
         elevations (`Z = 12.0` & `24.5 mm`) for seamless grounded brutalist transitions!
  2. CONCEPT-MATCHED 6 TIGHTER FRONT MERLONS + SHARPER OVERHANGING CORNICE LIP:
       - Rebalanced front parapet to 6 tighter, crisper stout battlements (`12.2 mm` width,
         `6.2 mm` clean embrasures, `Z = 97.8` balanced over `Z = 97.4` side merlons!).
       - Sharpened overhanging cantilevered cornice lip (`-7.45 mm` bold sharp drip cap stepping
         `+1.85 mm` proud of the parapet wall above the 8 deep trapezoidal machicolation brackets!).
  3. DEEPER-RECESSED INTERIOR HINGE POCKET + BEVELED ARMORED DECK-PLATE EXPANSION SEAM:
       - Thickened wall core to `10.4 mm` (`|X_int| = 66.6 mm`) and recessed BOTH under-deck
         hinges a full `1.0 mm` deeper into the inner pier pockets (`|HX| = 67.6 mm`, protrusion
         slashed to only `3.42 mm` inside the wall, `knuckle_wall = 1.541 mm`, `0.000 mm^3` clash!).
       - Disguised the straight front/side deck-to-wall perimeter seam as an intentional beveled
         armored deck-plate expansion joint (`0.95 mm` top bevel + matching interior wall reveal!).
  4. SLEEK FLUSH SIDE-WALL FIRING-SLIT PROPORTIONS (PANELS 1 & 3):
       - Streamlined BOTH side-wall embrasures to sleek wide low-profile brutalist firing slits
         (`Bay 1: 18.5 x 6.4 mm`, `Bay 2: 21.0 x 7.6 mm`) with taut flush beveled armor frames
         and custom chamfered pull-notch removable blast shutters (`ov52=0.0%`, `Z0=132 mm^2`,
         `islands=1`, `shutter_clash=0.000 mm^3`)!
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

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
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E09"
SLUG = "e09_siege_gatehouse_bastion"
TITLE = "Foldable Siege Gatehouse Bastion"
GENRE = "Brutalist"
COLOR_HEX = "#707479"
BATTLE_PRESET = "cast_ferrocrete"
EXPECTED_BALCONY_Z = 76.2

# ==============================================================================
# Parametric Architectural Constants (mm) — Unified Grounded Brutalist Datums
# ==============================================================================
HW_CORE = 77.00           # Core half-width -> ~167 mm outer width incl. flared corner plinths!
WING_LEN = 96.00          # Side wing depth Y in [0 .. 96]
WALL_THICK = 10.40        # Deep concrete core allowing hinges to tuck cleanly inside pier pockets!
V_EXT_CORE = 0.00         # Exterior wall datum (-v projects outward)
V_INT_CORE = 10.40        # Interior wall datum (+v projects inward into courtyard, |X_int| = 66.60)

# Unified Plinth & Elevation Datums (Zero Stepped Transition Artifacts!)
PLINTH_T1_Z = 12.00       # Unified Tier 1 heavy base plinth height across corners, pilasters & piers!
PLINTH_T2_Z = 24.50       # Unified Tier 2 stepped plinth height across all vertical elements!

PORTAL_HALF_W = 34.50     # 69.0 mm wide walkable armored vehicle/troop tunnel opening!
PORTAL_SPRING_Z = 35.50   # Taller armored vertical jambs
PORTAL_TOP_HW = 19.50     # 39.0 mm wide flat horizontal armored bunker lintel!
PORTAL_TOP_Z = 54.00      # 39.0-deg chamfered armored haunches rising to flat lintel at Z=54!

CORBEL_TOP_Z = 67.10      # Continuous interior resting ledger & boss top (+0.10 mm below deck)
DECK_SEAT_Z = 67.20       # Deck seat Z
DECK_THICK = 9.00         # Heavy bordered fortress concrete slab -> Top Z = 76.20 mm!
DECK_TOP_Z = DECK_SEAT_Z + DECK_THICK  # 76.20 mm

MACH_BOT_Z = 67.60        # 8 bold cantilevered trapezoidal machicolation brackets bottom
CORNICE_BOT_Z = 76.20     # Deep overhanging machicolation cornice brow bottom
CORNICE_TOP_Z = 83.80     # Sharper overhanging cornice lip crown!
BREAST_TOP_Z = 88.20      # Front & side embrasure sill height (+12.0 mm cover above deck!)
MERLON_TOP_Z = 97.80      # 6 tighter, crisper stout front battlements!
SIDE_MERLON_Z = 97.40     # Uniform side merlons & rear corner block -> 100% level folded stack!
CORNER_TOP_Z = 98.20      # Faceted front corner bastion caps!

# Flush-Seating Drop-Lock v2 Deck & Continuous Interior Resting Ledger Geometry
V_DECK_EDGE = 10.82       # Razor-tight +0.42 mm slip-fit inward of V_INT_CORE = 10.40 (beveled expansion joint!)
V_LEDGER_TIP = 12.80      # Continuous 38-deg beveled resting lip catching 1.98 mm under ALL 3 deck edges!
V_BOSS = 14.00            # Drafted gravity boss center -> 3.18 mm inside deck edge!
V_BOSS_PAD_TIP = 15.40    # Compact sculpted boss pad!
Y_DECK_BACK = 87.20       # Heavy rear slab fascia!

# Fix #5: Sleek Low-Profile Wide Horizontal Side-Wall Firing-Slit Proportions!
BAY1_U = 43.20            # Front sleek recessed horizontal firing embrasure center
BAY1_W = 18.50            # Sleek 2.9 : 1 horizontal bunker slit!
BAY1_Z0 = 44.20
BAY1_H = 6.40

BAY2_U = 74.20            # Rear sleek full through-wall horizontal firing embrasure center
BAY2_W = 21.00            # Sleek 2.76 : 1 wide firing slit for flush removable blast shutter!
BAY2_Z0 = 43.60           # Aligned closely with Bay 1 horizontal datum!
BAY2_H = 7.60             # Clear opening height (Z in [43.6 .. 51.2])
SHUTTER_CLR = 0.44        # PLA Tough+ 245 C slip-fit per side (0.000 mm^3 clash!)

# Slimmer, Deeper-Recessed Under-Deck Hidden Interior PIP Hinges (`knuckle_wall = 1.541 mm >= 1.48 mm`!)
R_SHAFT = 4.42
R_BAND = 4.50
R_PIN_BASE = 2.28
R_PIN_TIP = 0.50
CONE_H = 2.70             # 33.4 deg self-supporting cone!
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_BORE_CLR = R_SHAFT + RADIAL_CLR + 0.06  # 4.98 mm
HINGE_H = 64.00           # Stops strictly below Z=67.20 deck!
N_KNUCKLES = 5

# Fix #4: Recessed 1.0 mm DEEPER Into the 10.4 mm Pier Pocket (`|HX|=67.6 > |X_int|=66.6` -> only 3.42 mm inside!)
HX_R, HY_R = +67.60, +19.40
Y_SEAM_R = +19.40
HX_L, HY_L = -67.60, +35.60
Y_SEAM_L = +35.60
SEAM_G = 0.28


# ==============================================================================
# Fix #1: Razor-Crisp Clean-Rimmed Boolean Concrete Battle Damage (ZERO Mottling!)
# ==============================================================================
def _build_clean_rimmed_crater_y(
    cx: float,
    y_surface: float,
    cz: float,
    radius_mm: float = 3.8,
    depth_mm: float = 1.75,
    outward_sign: float = -1.0,
    seed: int = 901,
) -> mf.Manifold:
    """
    Fix #1: Museum-Grade Clean-Rimmed Concave Faceted Concrete Impact Crater (ZERO Voronoi Mottling!):
      - Sharp 2-step chamfered polygonal outer spall rim dropping cleanly into a faceted concave bowl
      - Upper ceiling brow slopes strictly <= 37 deg -> 0.0% overhang > 52 deg!
      - Reads razor-sharp under 12-deg grazing light & 2.2x Macro!
    """
    rng = np.random.default_rng(seed)
    s = float(outward_sign)
    n_sides = 7
    angs = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + float(rng.uniform(0.0, 0.8))
    rads = radius_mm * rng.uniform(0.80, 1.14, size=n_sides)

    def _ring(scale_r: float, y_val: float, z_shift: float = 0.0) -> np.ndarray:
        return np.asarray(
            [(cx + float(rv) * scale_r * math.cos(float(a)), y_val, cz + float(rv) * scale_r * math.sin(float(a)) + z_shift)
             for a, rv in zip(angs, rads)],
            dtype=np.float64,
        )

    r_out = _ring(1.16, y_surface + s * 2.4, z_shift=0.32)
    r_rim = _ring(1.00, y_surface, z_shift=0.0)
    r_step = _ring(0.70, y_surface - s * (depth_mm * 0.42), z_shift=-depth_mm * 0.20)
    r_bowl = _ring(0.30, y_surface - s * depth_mm, z_shift=-depth_mm * 0.44)
    rings = [r_bowl, r_step, r_rim, r_out] if s > 0 else [r_out, r_rim, r_step, r_bowl]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_clean_autocannon_burst_y(
    start_xz: Tuple[float, float],
    end_xz: Tuple[float, float],
    y_surface: float,
    *,
    count: int = 3,
    radius_mm: float = 1.65,
    depth_mm: float = 1.35,
    outward_sign: float = -1.0,
    seed: int = 921,
) -> mf.Manifold:
    """Crisp diagonal 3-round hexagonal-faceted autocannon burst (zero soft crusty noise!)."""
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []
    for i in range(max(1, int(count))):
        u = i / float(max(1, count - 1))
        px = start_xz[0] + (end_xz[0] - start_xz[0]) * u + float(rng.uniform(-0.45, 0.45))
        pz = start_xz[1] + (end_xz[1] - start_xz[1]) * u + float(rng.uniform(-0.45, 0.45))
        parts.append(
            _build_clean_rimmed_crater_y(
                px, y_surface, pz,
                radius_mm=radius_mm * float(rng.uniform(0.88, 1.12)),
                depth_mm=depth_mm * float(rng.uniform(0.90, 1.10)),
                outward_sign=outward_sign,
                seed=seed + i * 19,
            )
        )
    return batch_union(parts)


def _build_clean_crack_groove_y(
    p0_xz: Tuple[float, float],
    p1_xz: Tuple[float, float],
    y_surface: float,
    *,
    width_mm: float = 1.05,
    depth_mm: float = 1.05,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """Crisp jagged 2-segment V-chisel concrete fracture line (zero noisy mottling!)."""
    s = float(outward_sign)
    mx = 0.5 * (p0_xz[0] + p1_xz[0]) + 1.1
    mz = 0.5 * (p0_xz[1] + p1_xz[1]) - 0.6
    segs = [(p0_xz, (mx, mz)), ((mx, mz), p1_xz)]
    parts: List[mf.Manifold] = []
    for (ax, az), (bx, bz) in segs:
        dx, dz = bx - ax, bz - az
        ln = math.hypot(dx, dz)
        if ln < 0.8:
            continue
        ang = math.degrees(math.atan2(dz, dx))
        hw = width_mm * 0.5
        p_a = np.asarray([[0.0, y_surface + s * 1.6, -hw], [0.0, y_surface + s * 1.6, +hw], [0.0, y_surface - s * depth_mm, 0.0]], dtype=np.float64)
        p_b = np.asarray([[ln, y_surface + s * 1.6, -hw * 0.35], [ln, y_surface + s * 1.6, +hw * 0.35], [ln, y_surface - s * (depth_mm * 0.35), 0.0]], dtype=np.float64)
        wedge = loft_rings_manifold([p_a, p_b] if s > 0 else [p_b, p_a], cap_start=True, cap_end=True)
        parts.append(wedge.translate([0.0, -y_surface, 0.0]).rotate([0.0, -ang, 0.0]).translate([ax, y_surface, az]))
    return batch_union(parts) if parts else mf.Manifold()


def _build_angular_edge_chip(
    cx: float,
    cy: float,
    cz: float,
    w: float = 3.2,
    d: float = 1.8,
    h: float = 1.7,
    rot_xyz: Tuple[float, float, float] = (26.0, 14.0, 22.0),
) -> mf.Manifold:
    """Crisp planar-faceted angular concrete battle chip (<= 38 deg slopes, razor-clean!)."""
    return (
        chamfered_z_prism(w, d * 2.0, h * 2.0, ch_xy=0.32)
        .rotate(list(rot_xyz))
        .translate([cx, cy, cz])
    )


# ==============================================================================
# Crisp Brutalist Architectural Primitives (Unified Datum Alignment!)
# ==============================================================================
def _trapezoidal_portal_xz(
    half_w: float = PORTAL_HALF_W,
    spring_z: float = PORTAL_SPRING_Z,
    top_hw: float = PORTAL_TOP_HW,
    top_z: float = PORTAL_TOP_Z,
    z_bot: float = -1.0,
) -> List[Tuple[float, float]]:
    """Concept-matched wide flat-topped trapezoidal/chamfered bunker tunnel portal silhouette."""
    return ensure_ccw([
        (-half_w, z_bot), (+half_w, z_bot), (+half_w, spring_z),
        (+top_hw, top_z), (-top_hw, top_z), (-half_w, spring_z),
    ])


def _build_heraldic_shield_boss_y(
    cx: float,
    cz: float,
    y_base: float,
    *,
    width_mm: float = 8.4,
    height_mm: float = 15.6,
    proud_mm: float = 1.80,
) -> mf.Manifold:
    """Crisp Deep-Relief Original IP-Clean Brutalist Heraldic Shield integrated into twin pilasters."""
    hw = width_mm * 0.5
    hh = height_mm * 0.5
    collar = beveled_y_plate(
        cx - hw - 1.1, cx + hw + 1.1, cz - hh - 1.4, cz + hh + 1.4,
        y_base, proud_mm=proud_mm * 0.45, outward_sign=-1.0, anchor_mm=2.2,
    )

    def _shield_ring(scale: float, y_val: float) -> np.ndarray:
        sw = hw * scale
        sh_top = hh * scale
        sh_mid = (hh * 0.16) * scale
        sh_bot = -hh * scale
        return np.asarray(
            [
                (cx - sw * 0.86, y_val, cz + sh_top), (cx + sw * 0.86, y_val, cz + sh_top),
                (cx + sw, y_val, cz + sh_top - 1.1 * scale), (cx + sw, y_val, cz - sh_mid),
                (cx, y_val, cz + sh_bot), (cx - sw, y_val, cz - sh_mid),
                (cx - sw, y_val, cz + sh_top - 1.1 * scale),
            ],
            dtype=np.float64,
        )

    y_p0, y_p1, y_p2 = y_base + 1.0, y_base - proud_mm * 0.42, y_base - proud_mm
    shield_outer = loft_rings_manifold(
        [_shield_ring(1.04, y_p0), _shield_ring(1.00, y_p1), _shield_ring(0.84, y_p2)],
        cap_start=True, cap_end=True,
    )
    shield_recess = loft_rings_manifold(
        [_shield_ring(0.55, y_p2 + 0.72), _shield_ring(0.66, y_p2 - 0.8)],
        cap_start=True, cap_end=True,
    )
    shield_body = shield_outer - shield_recess

    v_bar = beveled_y_plate(cx - 0.88, cx + 0.88, cz - hh * 0.44, cz + hh * 0.48, y_p2 + 0.65, proud_mm=0.72, outward_sign=-1.0, anchor_mm=1.2)
    h_bar = beveled_y_plate(cx - hw * 0.42, cx + hw * 0.42, cz + hh * 0.02, cz + hh * 0.24, y_p2 + 0.65, proud_mm=0.72, outward_sign=-1.0, anchor_mm=1.2)
    rivets = [
        support_free_hex_bolt(r_base=0.58, proud_mm=0.36, axis="-Y", anchor_mm=0.85)
        .translate([cx + sx * (hw + 0.15), y_base - proud_mm * 0.44, cz + sz * (hh + 0.25)])
        for sx in (-1.0, +1.0)
        for sz in (-1.0, +1.0)
    ]
    return batch_union([collar, shield_body, v_bar, h_bar, *rivets])


def _build_heavy_fluted_pilaster_y(
    cx: float,
    y_wall: float,
    z_top: float,
    *,
    outward_sign: float = -1.0,
    width_mm: float = 11.2,
    shaft_proud_mm: float = 4.35,
    foot_proud_mm: float = 6.60,
    foot_z_toe: float = PLINTH_T1_Z,
    foot_z_top: float = 31.0,
    flute_w: float = 2.8,
    flute_d: float = 1.60,
    with_integrated_shield: bool = False,
) -> mf.Manifold:
    """
    Fix #3: Clean Unified-Datum Heavy Fluted Pilaster (plinth tiers align flush at Z=12.0 & 24.5 mm!):
      - Eliminates minor stepped base-transition mismatches where ribs meet horizontal plinths!
    """
    s = float(outward_sign)
    hw = width_mm * 0.5
    y_emb = y_wall - s * 2.2
    y_sh = y_wall + s * shaft_proud_mm
    y_mid = y_wall + s * (shaft_proud_mm + (foot_proud_mm - shaft_proud_mm) * 0.54)
    y_ft = y_wall + s * foot_proud_mm

    # Unified clean 2-tier battered profile matching corner buttresses (`Z = 0..12.0 -> 16.0..24.5 -> 28.5..z_top`)!
    def _yz(yt: float, ym: float, ys: float, ztop: float) -> List[Tuple[float, float]]:
        if s < 0:
            return [
                (yt, 0.0), (y_emb, 0.0), (y_emb, ztop), (ys, ztop),
                (ys, foot_z_top), (ym, PLINTH_T2_Z), (ym, 16.2), (yt, foot_z_toe),
            ]
        return [
            (y_emb, 0.0), (yt, 0.0), (yt, foot_z_toe), (ym, 16.2),
            (ym, PLINTH_T2_Z), (ys, foot_z_top), (ys, ztop), (y_emb, ztop),
        ]

    outer_sh = extrude_yz_profile(_yz(y_ft - s * 0.50, y_mid - s * 0.42, y_sh - s * 0.50, z_top), cx - hw, cx + hw)
    inner_sh = extrude_yz_profile(_yz(y_ft, y_mid, y_sh, z_top - 0.6), cx - hw + 1.00, cx + hw - 1.00)
    shoe = beveled_y_plate(
        cx - hw - 0.90, cx + hw + 0.90, 0.0, 6.4, y_wall,
        proud_mm=foot_proud_mm + 0.40, outward_sign=s, anchor_mm=2.4,
    )
    bands: List[mf.Manifold] = [
        beveled_y_plate(
            cx - hw - 0.40, cx + hw + 0.40, foot_z_top - 1.4, foot_z_top + 2.8,
            y_wall, proud_mm=shaft_proud_mm + 0.55, outward_sign=s, anchor_mm=2.0,
        ),
    ]
    if z_top > 82.0:
        bands.append(
            beveled_y_plate(
                cx - hw - 0.55, cx + hw + 0.55, CORNICE_BOT_Z - 1.4, CORNICE_TOP_Z + 0.2,
                y_wall, proud_mm=shaft_proud_mm + 1.05, outward_sign=s, anchor_mm=2.0,
            )
        )
    ax = "-Y" if s < 0 else "+Y"
    bolts = [
        support_free_hex_bolt(r_base=0.74, proud_mm=0.40, axis=ax, anchor_mm=0.95)
        .translate([cx + dx_b, y_ft + s * 0.34, 3.2])
        for dx_b in (-hw * 0.52, +hw * 0.52)
    ]

    rib = batch_union([outer_sh, inner_sh, shoe, *bands, *bolts])

    if flute_w > 1.0 and z_top > foot_z_top + 12.0:
        z_fl0 = foot_z_top + 3.4
        z_fl1 = min(CORNICE_BOT_Z - 2.4, z_top - 4.0)
        if z_fl1 > z_fl0 + 8.0:
            drop = flute_d * 1.28
            if s < 0:
                yz_f = [
                    (y_sh - 1.4, z_fl0), (y_sh + flute_d, z_fl0),
                    (y_sh + flute_d, z_fl1 - drop), (y_sh, z_fl1), (y_sh - 1.4, z_fl1),
                ]
            else:
                yz_f = [
                    (y_sh - flute_d, z_fl0), (y_sh + 1.4, z_fl0),
                    (y_sh + 1.4, z_fl1), (y_sh, z_fl1), (y_sh - flute_d, z_fl1 - drop),
                ]
            rib = rib - extrude_yz_profile(ensure_ccw(yz_f), cx - flute_w * 0.5, cx + flute_w * 0.5)

    if with_integrated_shield and s < 0:
        rib = batch_union([
            rib,
            _build_heraldic_shield_boss_y(cx, 50.5, y_sh, width_mm=8.4, height_mm=15.6, proud_mm=1.80),
        ])
    return rib


def _build_recessed_panel_bevel_y(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    y_surface: float,
    *,
    depth_mm: float = 0.85,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """Monumental Recessed Concrete Wall Panel / Interior Coffer Cutter (`<= 39 deg` top bevel!)."""
    s = float(outward_sign)
    du = min(1.8, (u1 - u0) * 0.16)
    dz_top = depth_mm * 1.26
    dz_bot = min(1.4, (z1 - z0) * 0.16)
    if (u1 - u0) <= 2.2 * du or (z1 - z0) <= (dz_top + dz_bot + 1.5):
        return mf.Manifold()

    r_out = np.asarray([(u0, y_surface + s * 1.6, z0), (u1, y_surface + s * 1.6, z0), (u1, y_surface + s * 1.6, z1), (u0, y_surface + s * 1.6, z1)], dtype=np.float64)
    r_surf = np.asarray([(u0, y_surface, z0), (u1, y_surface, z0), (u1, y_surface, z1), (u0, y_surface, z1)], dtype=np.float64)
    r_in = np.asarray([(u0 + du, y_surface - s * depth_mm, z0 + dz_bot), (u1 - du, y_surface - s * depth_mm, z0 + dz_bot), (u1 - du, y_surface - s * depth_mm, z1 - dz_top), (u0 + du, y_surface - s * depth_mm, z1 - dz_top)], dtype=np.float64)
    rings = [r_in, r_surf, r_out] if s > 0 else [r_out, r_surf, r_in]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_deep_machicolation_gallery(
    x0: float,
    x1: float,
    corbel_xs: Sequence[float],
    *,
    y_ext: float = V_EXT_CORE,
    z_corb_bot: float = MACH_BOT_Z,
    z_cornice_top: float = CORNICE_TOP_Z,
    corbel_top_w: float = 6.4,
    corbel_bot_w: float = 4.4,
    corbel_proj: float = 6.80,
    cornice_proj: float = 6.35,
    lip_proj: float = 7.45,
) -> mf.Manifold:
    """
    Fix #2: Sharper Overhanging Cornice Drip Lip (`-7.45 mm`, `+1.85 mm` proud of parapet!)
    crowning 8 bold cantilevered trapezoidal machicolation brackets (`-6.80 mm`, `<= 38.5 deg`!)
    with ZERO seam artifacts!
    """
    parts: List[mf.Manifold] = []

    # 1. Seamless Single-Piece Cantilevered Cornice Brow w/ Razor-Sharp Overhanging Cap Lip (`-7.45 mm`!)
    z_soff_bot = z_cornice_top - 4.6 - cornice_proj * 1.26  # 79.2 - 8.00 = 71.20 mm -> 38.4 deg!
    lip_step = lip_proj - cornice_proj                      # +1.10 mm sharp drip lip step!
    brow_yz = ensure_ccw([
        (y_ext + 2.8, z_soff_bot),
        (y_ext, z_soff_bot),
        (y_ext - cornice_proj, z_cornice_top - 4.6),
        (y_ext - cornice_proj, z_cornice_top - 3.0),
        (y_ext - lip_proj, z_cornice_top - 3.0 + lip_step * 1.24),  # Crisp 38.9-deg sharp overhang lip!
        (y_ext - lip_proj, z_cornice_top - 0.35),
        (y_ext - (lip_proj - 0.38), z_cornice_top),                 # Razor-crisp top bevel highlight!
        (y_ext + 2.8, z_cornice_top),
    ])
    parts.append(extrude_yz_profile(brow_yz, x0, x1))

    # 2. 8 Bold Chunky Lofted Trapezoidal Machicolation Brackets projecting `-6.80 mm`!
    p1 = corbel_proj * 0.45
    p2 = corbel_proj
    z_t1 = z_corb_bot + p1 * 1.26
    z_m1 = z_t1 + 1.5
    z_t2 = z_m1 + (p2 - p1) * 1.26
    z_hi = z_cornice_top - 2.6

    def _corb_ring(cx: float, hw: float, y_front: float, z: float) -> np.ndarray:
        return np.asarray(
            [(cx - hw, y_front, z), (cx + hw, y_front, z), (cx + hw, y_ext + 2.6, z), (cx - hw, y_ext + 2.6, z)],
            dtype=np.float64,
        )

    hw0, hwm, hw1 = corbel_bot_w * 0.5, 0.25 * (corbel_bot_w + corbel_top_w), corbel_top_w * 0.5
    for cx in corbel_xs:
        parts.append(
            loft_rings_manifold(
                [
                    _corb_ring(cx, hw0, y_ext, z_corb_bot),
                    _corb_ring(cx, hwm, y_ext - p1, z_t1),
                    _corb_ring(cx, hwm, y_ext - p1, z_m1),
                    _corb_ring(cx, hw1, y_ext - p2, z_t2),
                    _corb_ring(cx, hw1, y_ext - p2, z_hi),
                ],
                cap_start=True,
                cap_end=True,
            )
        )
    return batch_union(parts)


def _build_interior_resting_ledger_and_boss(
    ledger_spans: Sequence[Tuple[float, float]],
    boss_pads: Sequence[Tuple[float, float, float]],
    *,
    y_wall_in: float = V_INT_CORE,
    y_ledger_tip: float = V_LEDGER_TIP,
    y_pad_tip: float = V_BOSS_PAD_TIP,
    y_boss: float = V_BOSS,
    z_top: float = CORBEL_TOP_Z,
) -> mf.Manifold:
    """Sleek Continuous Flush-Seating Interior Deck Resting Ledger + Compact Sculpted Boss Pads."""
    parts: List[mf.Manifold] = []
    y_emb = y_wall_in - 1.8

    proj_l = y_ledger_tip - y_wall_in
    drop_l = proj_l * 1.28
    lip_h = 2.10
    yz_l = ensure_ccw([
        (y_emb, z_top - lip_h - drop_l), (y_wall_in, z_top - lip_h - drop_l),
        (y_ledger_tip, z_top - lip_h), (y_ledger_tip, z_top), (y_emb, z_top),
    ])
    for u0, u1 in ledger_spans:
        parts.append(extrude_yz_profile(yz_l, u0, u1))

    proj_p = y_pad_tip - y_wall_in
    drop_p = proj_p * 1.28
    yz_p = ensure_ccw([
        (y_emb, z_top - lip_h - drop_p), (y_wall_in, z_top - lip_h - drop_p),
        (y_pad_tip, z_top - lip_h), (y_pad_tip, z_top), (y_emb, z_top),
    ])
    for u0, u1, bu in boss_pads:
        parts.append(extrude_yz_profile(yz_p, u0, u1))
        boss = build_drop_lock_v2_boss(
            base_len_mm=8.4, base_wid_mm=2.4,
            top_len_mm=6.2, top_wid_mm=1.1,
            height_mm=3.0, embed_mm=0.80,
        ).translate([bu, y_boss, z_top])
        parts.append(boss)
    return batch_union(parts)


# ==============================================================================
# Fix #5: Sleek Flush-Fitting Print-Flat Brutalist Firing-Slit Blast Shutter!
# ==============================================================================
def _build_brutalist_blast_shutter(
    opening_w: float = BAY2_W,
    opening_h: float = BAY2_H,
    plug_depth: float = 5.4,
    clearance_mm: float = SHUTTER_CLR,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Fix #5: Sleek Low-Profile Brutalist Rectangular Firing-Slit Blast Shutter (`ov52=0.0%`, `islands=1`):
      - Crisp 45-deg beveled armored perimeter frame enclosing a recessed horizontal armored visor rib
      - Central vertical locking bar + 4 corner armor bolts + clean recessed bottom fingernail pull-notch!
      - Sits dead-flush inside the sleek 21.0 x 7.6 mm horizontal side-wall firing slit (`Z0 ~ 132 mm^2`)!
    """
    pw = opening_w - 2.0 * clearance_mm
    ph = opening_h - 2.0 * clearance_mm
    pd = float(plug_depth)
    hw = pw * 0.5
    ch = 0.60

    poly = ensure_ccw([
        (-hw + ch, 0.0), (hw - ch, 0.0), (hw, ch), (hw, ph - ch),
        (hw - ch, ph), (-hw + ch, ph), (-hw, ph - ch), (-hw, ch),
    ])
    cs = mf.CrossSection([poly])
    body = batch_union([
        mf.Manifold.extrude(cs, pd - 0.55),
        mf.Manifold.extrude(cs.offset(-0.55), 0.60).translate([0.0, 0.0, pd - 0.60]),
    ])

    inner_poly = ensure_ccw([
        (-hw + 1.8, 1.55), (hw - 1.8, 1.55), (hw - 1.8, ph - 1.55), (-hw + 1.8, ph - 1.55),
    ])
    inner_cut = mf.Manifold.extrude(mf.CrossSection([inner_poly]), 1.2).translate([0.0, 0.0, pd - 0.78])

    slat_w = pw - 4.2
    adds: List[mf.Manifold] = [
        chamfered_z_prism(slat_w, 1.70, 1.05, ch_xy=0.22, ch_top=0.30).translate([0.0, ph * 0.52, pd - 0.80]),
        chamfered_z_prism(2.4, ph - 2.0, 1.12, ch_xy=0.28, ch_top=0.28).translate([0.0, ph * 0.50, pd - 0.78]),
    ]
    for sx in (-1.0, +1.0):
        for sy_p in (1.15, ph - 1.15):
            adds.append(
                support_free_hex_bolt(r_base=0.52, proud_mm=0.30, axis="+Z", anchor_mm=0.80)
                .translate([sx * (hw - 1.25), sy_p, pd - 0.14])
            )

    pull_cut = box_xyz(-3.0, +3.0, -0.6, 1.65, pd - 1.00, pd + 2.0)

    clip_m = mf.Manifold.extrude(cs, pd + 2.5).translate([0.0, 0.0, -0.5])
    flat_m = batch_union([body - inner_cut, batch_union(adds) ^ clip_m]) - pull_cut
    flat_m = keep_main_island(clamp_z0_flat(flat_m))

    fbb = flat_m.bounding_box()
    flat_centered = clamp_z0_flat(flat_m.translate([-0.5 * (fbb[0] + fbb[3]), -0.5 * (fbb[1] + fbb[4]), 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# Clean Multi-Tier Flared Faceted Front Corner Buttresses (Unified Datums!)
# ==============================================================================
def _build_faceted_corner_buttress(side: float) -> mf.Manifold:
    """
    Fix #3: Seamless Unified-Datum Flared Corner Buttress (`Z = 0..12.0` & `16.2..24.5` match front wall!):
      - Razor-crisp faceted tiers, stepped mid-height waist collar, sharp overhanging cornice wrap
        (`-5.15 mm` matching the deeper front lip!), and crisp angular corner battle chips strictly
        clear of tier transitions!
    """
    s = float(side)
    y_turr = Y_SEAM_R - SEAM_G  # 19.12 mm

    def _facet_poly(ext_x: float, ext_y: float, ch: float, y_back: float = y_turr) -> List[Tuple[float, float]]:
        x_in = s * 60.8
        x_out = s * (HW_CORE + ext_x)
        y_f = -ext_y
        return ensure_ccw([
            (x_in, y_f), (x_out - s * ch, y_f), (x_out, y_f + ch), (x_out, y_back), (x_in, y_back),
        ])

    def _ring(ext_x: float, ext_y: float, ch: float, z: float, y_back: float = y_turr) -> np.ndarray:
        poly = _facet_poly(ext_x, ext_y, ch, y_back)
        return np.asarray([(px, py, z) for px, py in poly], dtype=np.float64)

    int_clear = box_xyz(-66.55, +66.55, V_INT_CORE + 0.05, 42.0, -2.0, CORNER_TOP_Z + 4.0)

    tower = loft_rings_manifold(
        [
            _ring(6.40, 6.60, 4.6, 0.0),          # Unified Tier 1 (`Z = 0 .. 12.0`)
            _ring(6.40, 6.60, 4.6, PLINTH_T1_Z),
            _ring(4.50, 4.65, 3.9, 16.2),         # Clean 39-deg batter 1
            _ring(4.50, 4.65, 3.9, PLINTH_T2_Z),  # Unified Tier 2 (`Z = 16.2 .. 24.5`)
            _ring(2.70, 2.85, 3.3, 28.6),
            _ring(2.70, 2.85, 3.3, 31.8),
            _ring(1.45, 1.55, 2.8, 34.6),
            _ring(1.45, 1.55, 2.8, CORNER_TOP_Z - 1.1),
            _ring(0.35, 0.35, 2.2, CORNER_TOP_Z),
        ],
        cap_start=True,
        cap_end=True,
    )

    mid_collar = loft_rings_manifold(
        [
            _ring(1.35, 1.45, 2.8, 45.8),
            _ring(2.55, 2.65, 3.2, 47.6),
            _ring(2.55, 2.65, 3.2, 53.2),
            _ring(1.45, 1.55, 2.8, 54.8),
        ],
        cap_start=True,
        cap_end=True,
    )

    cornice_wrap = loft_rings_manifold(
        [
            _ring(1.35, 1.45, 2.8, CORNICE_BOT_Z - 3.6),
            _ring(4.00, 4.30, 3.6, CORNICE_BOT_Z + 0.5),
            _ring(4.00, 4.30, 3.6, CORNICE_TOP_Z - 2.6),
            _ring(4.95, 5.25, 4.0, CORNICE_TOP_Z - 1.2),
            _ring(4.95, 5.25, 4.0, CORNICE_TOP_Z - 0.3),
            _ring(4.55, 4.85, 3.8, CORNICE_TOP_Z),
            _ring(1.85, 1.95, 2.9, CORNICE_TOP_Z + 0.8),
        ],
        cap_start=True,
        cap_end=True,
    )

    top_coping = loft_rings_manifold(
        [
            _ring(1.35, 1.45, 2.8, CORNER_TOP_Z - 3.6),
            _ring(2.15, 2.25, 3.1, CORNER_TOP_Z - 2.2),
            _ring(2.15, 2.25, 3.1, CORNER_TOP_Z - 0.8),
            _ring(0.95, 1.05, 2.4, CORNER_TOP_Z),
        ],
        cap_start=True,
        cap_end=True,
    )

    bast = batch_union([tower, mid_collar, cornice_wrap, top_coping]) - int_clear

    cuts: List[mf.Manifold] = []
    for gz in (40.5, 62.5, 88.2):
        x_g0, x_g1 = s * (HW_CORE + 0.65), s * (HW_CORE + 7.5)
        cuts.append(box_xyz(min(x_g0, x_g1), max(x_g0, x_g1), -7.5, y_turr + 0.5, gz - 0.36, gz + 0.36))
        cuts.append(box_xyz(min(s * 61.5, s * 84.5), max(s * 61.5, s * 84.5), -7.5, -0.65, gz - 0.36, gz + 0.36))

    x_side = s * (HW_CORE + 1.45)
    cuts.append(box_xyz(min(x_side - s * 0.85, x_side + s * 1.4), max(x_side - s * 0.85, x_side + s * 1.4), 6.2, 14.8, 56.8, 71.0))

    # Crisp planar battle chips strictly on clean flat bevel faces (never intersecting plinth step corners!)
    if s > 0:
        cuts.append(_build_angular_edge_chip(HW_CORE + 4.3, -4.3, 21.0, w=3.8, d=2.0, h=1.8, rot_xyz=(24.0, 16.0, 42.0)))
        cuts.append(_build_angular_edge_chip(HW_CORE + 6.3, +8.5, 8.2, w=3.6, d=1.8, h=1.7, rot_xyz=(22.0, -14.0, 14.0)))
    else:
        cuts.append(_build_angular_edge_chip(-(HW_CORE + 4.3), -4.3, 8.0, w=4.0, d=2.0, h=1.8, rot_xyz=(24.0, -16.0, -40.0)))
        cuts.append(_build_angular_edge_chip(-(HW_CORE + 1.5), -1.5, CORNER_TOP_Z - 0.8, w=3.2, d=1.6, h=1.5, rot_xyz=(22.0, 14.0, -35.0)))

    return batch_diff(bast, cuts)


# ==============================================================================
# Panel Builders (Front Gatehouse Wall + Flanking Side Wings)
# ==============================================================================
def _build_raw_center_wall() -> mf.Manifold:
    """
    Front Center Brutalist Siege Gatehouse Wall (`X in [-77..+77]`, `Y in [0..+10.4]`):
      - Unified plinth tiers (`Z=12.0` & `24.5 mm`) eliminating ragged lower base transitions!
      - Widened/raised flat-topped trapezoidal portal (`69 x 54 mm`) + proud central keystone +
        clean ashlar lintel relief + 2 deep arch-soffit vault ribs!
      - Twin fluted pilasters (`X = ±60.2`) w/ integrated deep-relief heraldic fortress shields!
      - Sharper overhanging cornice drip lip (`-7.45 mm`, `+1.85 mm` proud of parapet) above 8
        chunky trapezoidal machicolation brackets!
      - Fix #2: 6 tighter, crisper stout front battlements (`12.2 mm` wide, `6.2 mm` clean gaps)!
      - Fix #4: Beveled interior deck-curb reveal along `Z = 76.2 mm` disguising the deck seam!
    """
    parts: List[mf.Manifold] = [
        box_xyz(-HW_CORE, +HW_CORE, V_EXT_CORE, V_INT_CORE, 0.0, CORNICE_TOP_Z),
    ]

    # 1. Fix #3: Unified-Datum Grounded Stepped Base Plinth (`Z = 0..12.0` & `12.0..24.5`)!
    for xa, xb in ((-HW_CORE, -(PORTAL_HALF_W + 10.5)), (+(PORTAL_HALF_W + 10.5), +HW_CORE)):
        parts.append(beveled_y_plate(xa, xb, 0.0, PLINTH_T1_Z, V_EXT_CORE, proud_mm=2.80, outward_sign=-1.0, anchor_mm=2.4))
        parts.append(beveled_y_plate(xa, xb, PLINTH_T1_Z - 0.6, PLINTH_T2_Z, V_EXT_CORE, proud_mm=1.65, outward_sign=-1.0, anchor_mm=2.0))

    # 2. WIDE FLAT-TOPPED TRAPEZOIDAL PORTAL + BOLD 3-STEP ARCH FRAME + FACETED KEYSTONE!
    p_thru = _trapezoidal_portal_xz(PORTAL_HALF_W, PORTAL_SPRING_Z, PORTAL_TOP_HW, PORTAL_TOP_Z, z_bot=-1.0)
    portal_thru_cut = extrude_xz_profile(p_thru, V_EXT_CORE - 8.5, V_INT_CORE + 4.0)

    p_ord1 = _trapezoidal_portal_xz(PORTAL_HALF_W + 3.4, PORTAL_SPRING_Z + 0.8, PORTAL_TOP_HW + 2.4, PORTAL_TOP_Z + 3.7, z_bot=-1.0)
    p_ord2 = _trapezoidal_portal_xz(PORTAL_HALF_W + 7.1, PORTAL_SPRING_Z + 1.8, PORTAL_TOP_HW + 5.1, PORTAL_TOP_Z + 7.5, z_bot=-1.0)
    p_ord3 = _trapezoidal_portal_xz(PORTAL_HALF_W + 10.8, PORTAL_SPRING_Z + 2.8, PORTAL_TOP_HW + 7.8, PORTAL_TOP_Z + 11.4, z_bot=-1.0)

    ord1 = extrude_xz_profile(p_ord1, -1.55, +2.4) - extrude_xz_profile(p_thru, -3.4, +3.0)
    ord2 = extrude_xz_profile(p_ord2, -3.05, +2.4) - extrude_xz_profile(p_ord1, -4.6, +3.0)
    ord3 = extrude_xz_profile(p_ord3, -4.55, +2.4) - extrude_xz_profile(p_ord2, -6.0, +3.0)
    brow_cap = beveled_y_plate(
        -(PORTAL_TOP_HW + 8.0), +(PORTAL_TOP_HW + 8.0),
        PORTAL_TOP_Z + 8.8, PORTAL_TOP_Z + 11.8,
        V_EXT_CORE - 3.5, proud_mm=1.40, outward_sign=-1.0, anchor_mm=2.4,
    )
    parts.extend([ord1, ord2, ord3, brow_cap])

    ks_poly = ensure_ccw([(-4.2, 58.0), (+4.2, 58.0), (+6.0, 66.8), (-6.0, 66.8)])
    ks_face = ensure_ccw([(-3.2, 59.0), (+3.2, 59.0), (+5.0, 65.8), (-5.0, 65.8)])
    parts.append(extrude_xz_profile(ks_poly, -4.85, +1.8))
    parts.append(extrude_xz_profile(ks_face, -5.45, +1.2))

    # Unified-datum heavy flaring armored portal jamb bases (`Z = 0..12.0` & `12.0..24.5`!)
    for sx in (-1.0, +1.0):
        jx0 = sx * (PORTAL_HALF_W + 0.3)
        jx1 = sx * (PORTAL_HALF_W + 11.8)
        xa, xb = min(jx0, jx1), max(jx0, jx1)
        parts.append(beveled_y_plate(xa, xb, 0.0, PLINTH_T1_Z, V_EXT_CORE, proud_mm=5.60, outward_sign=-1.0, anchor_mm=2.6))
        parts.append(beveled_y_plate(xa, xb, PLINTH_T1_Z - 0.6, PLINTH_T2_Z, V_EXT_CORE, proud_mm=4.85, outward_sign=-1.0, anchor_mm=2.4))
        parts.append(beveled_y_plate(xa - 0.3, xb + 0.3, 33.4, 37.6, V_EXT_CORE, proud_mm=4.80, outward_sign=-1.0, anchor_mm=2.4))

    # Rear interior portal arch bevel frame (`+0.75 mm` proud below Z=61!)
    p_int_out = _trapezoidal_portal_xz(PORTAL_HALF_W + 4.8, PORTAL_SPRING_Z + 1.0, PORTAL_TOP_HW + 3.4, PORTAL_TOP_Z + 4.6, z_bot=0.0)
    parts.append(
        extrude_xz_profile(p_int_out, V_INT_CORE - 1.2, V_INT_CORE + 0.75)
        - extrude_xz_profile(p_thru, V_INT_CORE - 2.0, V_INT_CORE + 2.0)
    )

    # 3. Twin Heavy Fluted Pilasters (`X = ±60.2`) w/ Cleanly Integrated Heraldic Fortress Shields!
    for px in (-60.2, +60.2):
        parts.append(
            _build_heavy_fluted_pilaster_y(
                px, V_EXT_CORE, CORNER_TOP_Z - 0.6,
                outward_sign=-1.0, width_mm=11.2, shaft_proud_mm=4.35,
                foot_proud_mm=6.60, foot_z_toe=PLINTH_T1_Z, foot_z_top=31.0,
                flute_w=2.8, flute_d=1.60, with_integrated_shield=True,
            )
        )

    # 4. Fix #2: Sharper Overhanging Cornice Lip (`-7.45 mm`) & 8 Bold Trapezoidal Machicolation Brackets!
    corbel_xs = tuple(float(x) for x in np.linspace(-47.6, +47.6, 8))
    parts.append(
        _build_deep_machicolation_gallery(
            -55.6, +55.6,
            corbel_xs=corbel_xs,
            y_ext=V_EXT_CORE,
            z_corb_bot=MACH_BOT_Z,
            z_cornice_top=CORNICE_TOP_Z,
            corbel_top_w=6.4,
            corbel_bot_w=4.4,
            corbel_proj=6.80,
            cornice_proj=6.35,
            lip_proj=7.45,
        )
    )

    # 5. Fix #2: 6 TIGHTER, CRISPER STOUT FRONT MERLONS (`12.2 mm` wide, `6.2 mm` crisp embrasures!)
    #    Steps cleanly inward `+1.85 mm` from the sharp `-7.45 mm` cornice drip lip (`y_par_ext = -5.60`)!
    y_par_ext = V_EXT_CORE - 5.60
    parts.append(box_xyz(-55.6, +55.6, y_par_ext, V_INT_CORE, CORNICE_TOP_Z - 0.8, BREAST_TOP_Z))
    parts.append(beveled_y_plate(-55.6, +55.6, BREAST_TOP_Z - 1.8, BREAST_TOP_Z, y_par_ext, proud_mm=0.60, outward_sign=-1.0, anchor_mm=1.8))

    merlon_centers = np.linspace(-46.0, +46.0, 6)  # 6 tight crisp battlements @ 18.4 mm pitch!
    m_w = 12.2
    d_par = V_INT_CORE - y_par_ext
    yc_par = 0.5 * (y_par_ext + V_INT_CORE)
    m_h = MERLON_TOP_Z - (BREAST_TOP_Z - 0.6)
    for mc in merlon_centers:
        mc_f = float(mc)
        parts.append(chamfered_z_prism(m_w, d_par, m_h - 1.4, ch_xy=0.45, ch_top=0.45).translate([mc_f, yc_par, BREAST_TOP_Z - 0.6]))
        parts.append(
            chamfered_z_prism(m_w + 0.80, d_par + 0.80, 2.5, ch_xy=0.52, ch_bot=1.00, ch_top=0.75)
            .translate([mc_f, yc_par - 0.22, MERLON_TOP_Z - 2.5])
        )

    # Interior lower bunker plinth & flanking pilaster responds (strictly <= Z=60 below deck seat!)
    parts.append(beveled_y_plate(-65.5, +65.5, 0.0, 6.2, V_INT_CORE, proud_mm=0.65, outward_sign=+1.0, anchor_mm=1.2))
    for ix in (-48.0, +48.0):
        parts.append(beveled_y_plate(ix - 3.0, ix + 3.0, 6.0, 56.0, V_INT_CORE, proud_mm=0.60, outward_sign=+1.0, anchor_mm=1.2))

    wall = batch_union(parts)

    # 6. Arch-Soffit Vault Coffer Ribs + Crisp Ashlar Lintel Relief + Beveled Deck-Curb Reveal!
    cuts: List[mf.Manifold] = [portal_thru_cut]

    p_soffit_cut = _trapezoidal_portal_xz(
        PORTAL_HALF_W + 1.05, PORTAL_SPRING_Z + 0.25, PORTAL_TOP_HW + 0.72, PORTAL_TOP_Z + 1.05, z_bot=6.0
    )
    for y_rib0, y_rib1 in ((1.9, 3.6), (6.4, 8.1)):
        cuts.append(extrude_xz_profile(p_soffit_cut, y_rib0, y_rib1))

    # Crisp vertical dressed concrete block joints across portal lintel & flanking spandrels!
    for jx in (-15.5, +15.5, -26.0, +26.0):
        cuts.append(box_xyz(jx - 0.42, jx + 0.42, -5.2, -2.5, 57.5, 66.2))
    for gz in (59.5, 65.2):
        cuts.append(box_xyz(-54.0, -32.0, -2.2, +0.48, gz - 0.36, gz + 0.36))
        cuts.append(box_xyz(+32.0, +54.0, -2.2, +0.48, gz - 0.36, gz + 0.36))
    for jx in (-46.5, +46.5):
        cuts.append(box_xyz(jx - 0.36, jx + 0.36, -1.8, +0.48, 59.5, 65.2))

    # Clean monumental recessed concrete panels on front flanking piers (`Z = 26.5..53.0` cleanly above plinth!)
    cuts.append(_build_recessed_panel_bevel_y(-54.0, -46.8, 26.5, 53.0, V_EXT_CORE, depth_mm=0.80, outward_sign=-1.0))
    cuts.append(_build_recessed_panel_bevel_y(+46.8, +54.0, 26.5, 53.0, V_EXT_CORE, depth_mm=0.80, outward_sign=-1.0))

    # Fix #4: Crisp beveled interior expansion-curb reveal right above Z=76.2 mm disguising the front deck seam!
    curb_yz = ensure_ccw([(V_INT_CORE + 0.6, DECK_TOP_Z - 0.2), (V_INT_CORE - 0.72, DECK_TOP_Z - 0.2), (V_INT_CORE - 0.72, DECK_TOP_Z + 0.75), (V_INT_CORE + 0.6, DECK_TOP_Z + 1.55)])
    cuts.append(extrude_yz_profile(curb_yz, -66.5, +66.5))

    # Interior monumental recessed parapet & lower bunker coffers (Panel 2!)
    for ix0, ix1 in ((-58.0, -24.0), (-20.0, +20.0), (+24.0, +58.0)):
        cuts.append(_build_recessed_panel_bevel_y(ix0, ix1, 79.0, 86.2, V_INT_CORE, depth_mm=0.85, outward_sign=+1.0))
    for ix0, ix1 in ((-60.0, -52.5), (+52.5, +60.0)):
        cuts.append(_build_recessed_panel_bevel_y(ix0, ix1, 12.0, 54.0, V_INT_CORE, depth_mm=0.85, outward_sign=+1.0))

    return batch_diff(wall, cuts)


def _build_raw_wing_local() -> mf.Manifold:
    """
    Local Flanking Side Wing (`u in [0..96.0]`, `v in [0..+10.4]`, `-v` = Exterior!):
      - Unified plinth tiers (`Z=12.0` & `24.5 mm`) & flush sharp side cornice (`-3.65 mm` drip lip!).
      - Fix #5: Sleek low-profile wide horizontal firing-slit embrasures (`18.5 x 6.4 mm` Bay 1,
        `21.0 x 7.6 mm` Bay 2) with taut flush beveled armored surrounds matching the concept!
      - Concept-matched individual spaced side merlons leveled at `SIDE_MERLON_Z = 97.4`!
      - Fix #4: Beveled interior deck-curb reveal along `Z = 76.2 mm` disguising side deck seams!
    """
    parts: List[mf.Manifold] = [
        box_xyz(10.0, WING_LEN, V_EXT_CORE, V_INT_CORE, 0.0, CORNICE_TOP_Z),
    ]

    # 1. Unified-Datum Grounded Stepped Base Plinth along flanking bays (`Z = 0..12.0` & `12.0..24.5`)!
    parts.append(beveled_y_plate(12.0, WING_LEN, 0.0, PLINTH_T1_Z, V_EXT_CORE, proud_mm=2.50, outward_sign=-1.0, anchor_mm=2.2))
    parts.append(beveled_y_plate(12.0, WING_LEN, PLINTH_T1_Z - 0.6, PLINTH_T2_Z, V_EXT_CORE, proud_mm=1.40, outward_sign=-1.0, anchor_mm=1.8))

    # 2. Seamless Continuous Cantilevered Side Cornice Belt w/ Sharp Overhanging Drip Lip (`Z = 76.2 .. 83.8`)!
    side_corn_yz = ensure_ccw([
        (V_EXT_CORE + 2.2, CORNICE_BOT_Z - 2.6),
        (V_EXT_CORE, CORNICE_BOT_Z - 2.6),
        (V_EXT_CORE - 2.95, CORNICE_TOP_Z - 3.6),
        (V_EXT_CORE - 2.95, CORNICE_TOP_Z - 2.2),
        (V_EXT_CORE - 3.65, CORNICE_TOP_Z - 1.25),
        (V_EXT_CORE - 3.65, CORNICE_TOP_Z - 0.25),
        (V_EXT_CORE - 3.35, CORNICE_TOP_Z),
        (V_EXT_CORE + 2.2, CORNICE_TOP_Z),
    ])
    parts.append(extrude_yz_profile(side_corn_yz, 12.0, WING_LEN))

    # 3. Three Heavy Fluted Vertical Armored Buttress Ribs w/ Unified Plinth Tiers (`+4.30 mm`!)
    for ru, rw, r_top in (
        (27.2, 8.6, CORNICE_TOP_Z + 0.1),
        (57.2, 9.2, CORNICE_TOP_Z + 0.1),
        (91.5, 9.2, SIDE_MERLON_Z - 0.8),
    ):
        parts.append(
            _build_heavy_fluted_pilaster_y(
                ru, V_EXT_CORE, r_top,
                outward_sign=-1.0, width_mm=rw, shaft_proud_mm=2.55,
                foot_proud_mm=4.30, foot_z_toe=PLINTH_T1_Z, foot_z_top=28.5,
                flute_w=2.1, flute_d=1.20,
            )
        )

    # 4. Fix #5: Sleek Low-Profile Flush Beveled Firing-Slit Surrounds matching Concept Silhouette!
    for bu, bw, bz0, bh in (
        (BAY1_U, BAY1_W, BAY1_Z0, BAY1_H),
        (BAY2_U, BAY2_W, BAY2_Z0, BAY2_H),
    ):
        pad_x = 1.9
        # Taut flush-beveled armored sill & brow lip (`proud = 1.15 mm`, zero bulky cheek clutter!)
        parts.append(beveled_y_plate(bu - bw * 0.5 - pad_x, bu + bw * 0.5 + pad_x, bz0 - 2.5, bz0 + 0.12, V_EXT_CORE, proud_mm=1.18, outward_sign=-1.0, anchor_mm=1.6))
        parts.append(beveled_y_plate(bu - bw * 0.5 - pad_x, bu + bw * 0.5 + pad_x, bz0 + bh - 0.12, bz0 + bh + 2.7, V_EXT_CORE, proud_mm=1.22, outward_sign=-1.0, anchor_mm=1.6))
        parts.append(beveled_y_plate(bu - bw * 0.5 - pad_x, bu - bw * 0.5 + 0.12, bz0 - 0.4, bz0 + bh + 0.4, V_EXT_CORE, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.4))
        parts.append(beveled_y_plate(bu + bw * 0.5 - 0.12, bu + bw * 0.5 + pad_x, bz0 - 0.4, bz0 + bh + 0.4, V_EXT_CORE, proud_mm=0.95, outward_sign=-1.0, anchor_mm=1.4))

    # 5. Concept-Matched Individual Spaced Side-Wall Merlons (Balanced at `SIDE_MERLON_Z = 97.4`!)
    #    Embrasure Notch #1 (`u = 26.8 .. 36.8`) cleanly hides Left Wing seam `Y_SEAM_L = 35.60`!
    y_sp_ext = V_EXT_CORE - 1.95
    d_sp = V_INT_CORE - y_sp_ext
    yc_sp = 0.5 * (y_sp_ext + V_INT_CORE)

    parts.append(box_xyz(14.5, WING_LEN, y_sp_ext, V_INT_CORE, CORNICE_TOP_Z - 0.8, BREAST_TOP_Z))
    parts.append(beveled_y_plate(14.5, WING_LEN, BREAST_TOP_Z - 1.8, BREAST_TOP_Z, y_sp_ext, proud_mm=0.58, outward_sign=-1.0, anchor_mm=1.6))

    side_m_h = SIDE_MERLON_Z - (BREAST_TOP_Z - 0.6)
    for ma, mb in ((17.5, 26.8), (36.8, 50.2), (58.2, 71.6)):
        mw = mb - ma
        mc = 0.5 * (ma + mb)
        parts.append(chamfered_z_prism(mw, d_sp, side_m_h - 1.4, ch_xy=0.45, ch_top=0.45).translate([mc, yc_sp, BREAST_TOP_Z - 0.6]))
        parts.append(
            chamfered_z_prism(mw + 0.80, d_sp + 0.80, 2.5, ch_xy=0.52, ch_bot=1.00, ch_top=0.75)
            .translate([mc, yc_sp - 0.22, SIDE_MERLON_Z - 2.5])
        )

    rear_blk_xz = ensure_ccw([
        (79.0, BREAST_TOP_Z - 0.6), (WING_LEN, BREAST_TOP_Z - 0.6),
        (WING_LEN, SIDE_MERLON_Z - 0.8), (WING_LEN - 0.8, SIDE_MERLON_Z),
        (82.6, SIDE_MERLON_Z), (79.0, BREAST_TOP_Z + 1.8),
    ])
    parts.append(extrude_xz_profile(rear_blk_xz, y_sp_ext, V_INT_CORE))
    parts.append(
        chamfered_z_prism(WING_LEN - 82.8, d_sp + 0.80, 2.4, ch_xy=0.52, ch_bot=0.95, ch_top=0.72)
        .translate([0.5 * (82.6 + WING_LEN - 0.2), yc_sp - 0.22, SIDE_MERLON_Z - 2.4])
    )

    # Interior lower bunker plinth & mid-wall pilaster respond (strictly <= Z=60 below deck seat!)
    parts.append(beveled_y_plate(16.0, WING_LEN - 2.0, 0.0, 6.2, V_INT_CORE, proud_mm=0.45, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(54.2, 60.2, 6.0, 56.0, V_INT_CORE, proud_mm=0.45, outward_sign=+1.0, anchor_mm=1.2))

    wing = batch_union(parts)

    # 6. Carve Sleek Horizontal Firing Embrasures + Monumental Recessed Concrete Panels + Deck-Curb Reveal!
    cuts: List[mf.Manifold] = []
    b1_d = 3.60
    b1_drop = b1_d * 1.22
    b1_yz = ensure_ccw([
        (V_EXT_CORE - 3.6, BAY1_Z0), (V_EXT_CORE + b1_d, BAY1_Z0),
        (V_EXT_CORE + b1_d, BAY1_Z0 + BAY1_H - b1_drop),
        (V_EXT_CORE, BAY1_Z0 + BAY1_H), (V_EXT_CORE - 3.6, BAY1_Z0 + BAY1_H),
    ])
    cuts.append(extrude_yz_profile(b1_yz, BAY1_U - BAY1_W * 0.5, BAY1_U + BAY1_W * 0.5))

    bay2_cut = box_xyz(
        BAY2_U - BAY2_W * 0.5, BAY2_U + BAY2_W * 0.5,
        V_EXT_CORE - 4.0, V_INT_CORE + 3.0,
        BAY2_Z0, BAY2_Z0 + BAY2_H,
    )
    cuts.append(bay2_cut)

    for bu0, bu1 in ((33.5, 51.2), (63.5, 85.5)):
        cuts.append(_build_recessed_panel_bevel_y(bu0, bu1, 26.5, 39.5, V_EXT_CORE, depth_mm=0.78, outward_sign=-1.0))
        cuts.append(_build_recessed_panel_bevel_y(bu0, bu1, 55.8, 72.5, V_EXT_CORE, depth_mm=0.78, outward_sign=-1.0))

    # Fix #4: Beveled interior deck-curb expansion reveal right above Z=76.2 mm!
    curb_yz = ensure_ccw([(V_INT_CORE + 0.6, DECK_TOP_Z - 0.2), (V_INT_CORE - 0.72, DECK_TOP_Z - 0.2), (V_INT_CORE - 0.72, DECK_TOP_Z + 0.75), (V_INT_CORE + 0.6, DECK_TOP_Z + 1.55)])
    cuts.append(extrude_yz_profile(curb_yz, 15.0, WING_LEN - 1.0))

    for iu0, iu1 in ((38.0, 52.0), (63.0, 86.0)):
        cuts.append(_build_recessed_panel_bevel_y(iu0, iu1, 79.0, 86.2, V_INT_CORE, depth_mm=0.85, outward_sign=+1.0))
        cuts.append(_build_recessed_panel_bevel_y(iu0, iu1, 12.0, 38.0, V_INT_CORE, depth_mm=0.85, outward_sign=+1.0))

    wing_cut = batch_diff(wing, cuts)
    # Recessed horizontal armored baffle rib + subtle pull-notch accent inside Bay 1 matching Bay 2!
    b1_bar = beveled_y_plate(
        BAY1_U - BAY1_W * 0.42, BAY1_U + BAY1_W * 0.42,
        BAY1_Z0 + 2.2, BAY1_Z0 + 3.9, V_EXT_CORE + 3.3, proud_mm=1.15, outward_sign=-1.0, anchor_mm=1.6,
    )
    b1_notch = box_xyz(BAY1_U - 2.6, BAY1_U + 2.6, V_EXT_CORE + 1.6, V_EXT_CORE + 4.0, BAY1_Z0 - 0.1, BAY1_Z0 + 1.4)
    return batch_union([wing_cut, b1_bar]) - b1_notch


# ==============================================================================
# Fix #4: Beveled-Joint Heavy Bordered Fortress Slab Command Deck (`Z = 76.2`)
# ==============================================================================
def _build_command_deck() -> mf.Manifold:
    """
    Dead-Flat Z=0 Heavy Bordered Fortress Slab Drop-Lock v2 Command Deck (`Z = 67.20 -> 76.20 mm`):
      - Crisp `0.95 mm` top perimeter armor-plate bevel mating with the interior parapet reveal so
        the front/side clearance gap reads as an intentional beveled armored deck-plate joint!
      - Clean heavy bordered concrete slab layout (`76+ mm` inscribed base), 4 Drop-Lock v2 sockets,
        40-deg underside finger-lift cove, and upright `28 mm` `COSPLAY / DAD 3D` Armorer's Shield!
    """
    x_s = HW_CORE - V_DECK_EDGE      # 77.00 - 10.82 = 66.18 mm -> 132.36 mm wide!
    y_f = V_DECK_EDGE                # +10.82 mm!
    y_b = Y_DECK_BACK                # +87.20 mm!
    t = DECK_THICK                   # 9.00 mm!

    ch = 2.0
    poly = ensure_ccw([
        (-x_s + ch, y_f), (+x_s - ch, y_f), (+x_s, y_f + ch), (+x_s, y_b - ch),
        (+x_s - ch, y_b), (-x_s + ch, y_b), (-x_s, y_b - ch), (-x_s, y_f + ch),
    ])
    cs = mf.CrossSection([poly])
    # Fix #4: Bold `0.95 mm` 45-deg armored top perimeter bevel disguising front & side seams as deck joints!
    bot = mf.Manifold.extrude(cs, t - 0.95)
    top = mf.Manifold.extrude(cs.offset(-0.95), 1.00).translate([0.0, 0.0, t - 1.00])
    slab = batch_union([bot, top])

    adds: List[mf.Manifold] = [
        beveled_y_plate(-x_s + 3.0, +x_s - 3.0, t - 2.6, t - 0.35, y_b, proud_mm=1.35, outward_sign=+1.0, anchor_mm=1.6),
        beveled_y_plate(-x_s + 3.0, +x_s - 3.0, 0.0, 2.4, y_b, proud_mm=1.20, outward_sign=+1.0, anchor_mm=1.6),
    ]
    for rx in (-54.0, -34.0, -14.0, +14.0, +34.0, +54.0):
        adds.append(beveled_y_plate(rx - 2.1, rx + 2.1, 0.0, t - 0.35, y_b, proud_mm=1.55, outward_sign=+1.0, anchor_mm=1.6))
        adds.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.35, axis="+Y", anchor_mm=0.85).translate([rx, y_b + 1.50, t * 0.50]))
    slab = batch_union([slab, *adds])

    cuts: List[mf.Manifold] = []
    vp_seam = [(-0.54, 0.26), (0.0, -0.84), (0.54, 0.26)]
    vp_gutter = [(-1.05, 0.26), (-0.52, -1.04), (+0.52, -1.04), (+1.05, 0.26)]

    g_x = x_s - 9.0
    g_yf = y_f + 9.0
    g_yb = y_b - 8.8
    cuts.append(extrude_yz_profile(vp_gutter, -g_x - 0.5, +g_x + 0.5).translate([0.0, g_yf, t]))
    cuts.append(extrude_yz_profile(vp_gutter, -g_x - 0.5, +g_x + 0.5).translate([0.0, g_yb, t]))
    cuts.append(extrude_xz_profile(vp_gutter, g_yf - 0.5, g_yb + 0.5).translate([-g_x, 0.0, t]))
    cuts.append(extrude_xz_profile(vp_gutter, g_yf - 0.5, g_yb + 0.5).translate([+g_x, 0.0, t]))

    y_mid = 0.5 * (g_yf + g_yb)
    for gx in (-23.0, +23.0):
        cuts.append(extrude_xz_profile(vp_seam, g_yf, g_yb).translate([gx, 0.0, t]))
    cuts.append(extrude_yz_profile(vp_seam, -g_x, +g_x).translate([0.0, y_mid, t]))

    # Armored bolt-down sockets along the beveled front expansion-plate border (reinforces deck-plate joint look!)
    for fx in (-46.0, -23.0, 0.0, +23.0, +46.0):
        cuts.append(chamfered_z_prism(2.4, 2.4, 0.95, ch_xy=0.60).translate([fx, y_f + 4.5, t - 0.68]))
    for sx in (-1.0, +1.0):
        for sy_p in (y_f + 4.5, y_b - 4.4):
            cuts.append(chamfered_z_prism(5.0, 3.2, 1.00, ch_xy=0.68).translate([sx * (x_s - 5.2), sy_p, t - 0.70]))
        cuts.append(chamfered_z_prism(2.6, 2.6, 0.95, ch_xy=0.60).translate([sx * (x_s - 4.5), y_mid, t - 0.68]))

    sock = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.4, base_wid_mm=2.4, top_len_mm=6.2, top_wid_mm=1.1,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    cuts.append(sock.translate([-48.0, V_BOSS, 0.0]))
    cuts.append(sock.translate([+48.0, V_BOSS, 0.0]))
    x_wing_boss = HW_CORE - V_BOSS  # 63.00 mm
    cuts.append(sock.rotate([0.0, 0.0, 90.0]).translate([-x_wing_boss, 60.0, 0.0]))
    cuts.append(sock.rotate([0.0, 0.0, 90.0]).translate([+x_wing_boss, 60.0, 0.0]))

    cuts.append(
        build_finger_lift_cove_cutter(width_mm=26.0, depth_y_mm=5.2, height_z_mm=3.8)
        .translate([0.0, y_b + 1.25, 0.0])
    )

    deck = keep_main_island(clamp_z0_flat(batch_diff(slab, cuts)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, 0.5 * (y_f + y_b), 28.0, 0.92)))
    return deck


# ==============================================================================
# Main Expo-12 Contract Builder (Cycle 5 — Final Museum-Grade Pre-Ship Polish!)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )

    # 1. Build razor-crisp parametric Center Gatehouse Wall & Flanking Wing Panels
    raw_center = _build_raw_center_wall()
    raw_left_loc = _build_raw_wing_local()
    raw_right_loc = _build_raw_wing_local()

    p_thru = _trapezoidal_portal_xz(PORTAL_HALF_W, PORTAL_SPRING_Z, PORTAL_TOP_HW, PORTAL_TOP_Z, z_bot=-1.0)
    portal_thru_cut = extrude_xz_profile(p_thru, V_EXT_CORE - 8.5, V_INT_CORE + 4.0)
    bay2_cut_loc = box_xyz(
        BAY2_U - BAY2_W * 0.5, BAY2_U + BAY2_W * 0.5,
        V_EXT_CORE - 4.0, V_INT_CORE + 3.0,
        BAY2_Z0, BAY2_Z0 + BAY2_H,
    )

    # 2. Fix #1 & #3: ZERO-MOTTLING ARCHITECTURAL CONCRETE + CRISP CLEAN-RIMMED BOOLEAN BATTLE DAMAGE!
    #    - Eliminates crusty Voronoi noise on narrow front piers, buttress chamfers & arch spandrels!
    #    - Every shell crater, autocannon burst, hairline crack & angular edge chip reads razor-sharp
    #      under 12-deg grazing light (Panel 5) & 2.2x Macro (Panel 6)!
    raw_center, _ = run_battleforge_panel(
        raw_center,
        preset=BATTLE_PRESET,
        intensity=0.25,
        exclude_boxes=(
            (-HW_CORE - 3.0, +HW_CORE + 3.0, -9.5, 14.5, 0.0, CORNER_TOP_Z + 4.0),  # Keep cast ferrocrete 100% razor-crisp!
        ),
        y_ext_limit=-7.8,
        y_int_limit=V_INT_CORE + 0.80,
        edge_chip_depth_mm=0.0,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.92,
        target_tris=115_000,
        seed=6905,
    )
    center_battle_cuts = [
        # Clean-rimmed concave faceted shell craters strictly centered in smooth spandrel panels!
        _build_clean_rimmed_crater_y(-50.4, V_EXT_CORE - 0.80, 34.5, radius_mm=3.1, depth_mm=1.55, outward_sign=-1.0, seed=6981),
        _build_clean_rimmed_crater_y(+50.4, V_EXT_CORE - 0.80, 46.5, radius_mm=3.2, depth_mm=1.60, outward_sign=-1.0, seed=6982),
        # Crisp 3-round hexagonal autocannon burst & hairline fracture strictly clear of chamfer rims!
        _build_clean_autocannon_burst_y((-52.0, 48.0), (-48.8, 41.5), V_EXT_CORE - 0.80, count=3, radius_mm=1.25, depth_mm=1.15, outward_sign=-1.0, seed=6983),
        _build_clean_crack_groove_y((+48.8, 39.5), (+51.8, 30.0), V_EXT_CORE - 0.80, width_mm=1.00, depth_mm=1.00, outward_sign=-1.0),
        # Crisp planar angular beveled chips along arch outer brow, plinth shoulders & 6 front merlon corners!
        _build_angular_edge_chip(-34.8, -4.45, 49.0, w=3.4, d=1.7, h=1.6, rot_xyz=(20.0, -34.0, 18.0)),
        _build_angular_edge_chip(+20.0, -4.45, 65.4, w=3.6, d=1.7, h=1.5, rot_xyz=(24.0, 14.0, -22.0)),
        _build_angular_edge_chip(-60.2, -6.55, 8.8, w=3.8, d=1.9, h=1.7, rot_xyz=(22.0, 16.0, 20.0)),
        _build_angular_edge_chip(+42.0, -5.50, 8.6, w=3.5, d=1.8, h=1.6, rot_xyz=(22.0, -14.0, -18.0)),
        _build_angular_edge_chip(-22.2, -5.55, MERLON_TOP_Z - 0.4, w=2.9, d=1.4, h=1.3, rot_xyz=(26.0, 16.0, 24.0)),
        _build_angular_edge_chip(+14.8, -5.55, MERLON_TOP_Z - 0.4, w=2.8, d=1.4, h=1.3, rot_xyz=(24.0, -14.0, -20.0)),
        _build_angular_edge_chip(+40.4, -5.55, MERLON_TOP_Z - 0.4, w=2.7, d=1.4, h=1.2, rot_xyz=(24.0, 14.0, 18.0)),
        portal_thru_cut,
    ]
    raw_center = batch_diff(
        raw_center ^ box_xyz(-HW_CORE - 1.0, +HW_CORE + 1.0, -7.8, V_INT_CORE + 0.80, 0.0, CORNER_TOP_Z + 1.0),
        center_battle_cuts,
    )

    wing_excl_all = ((-2.0, WING_LEN + 3.0, -8.5, 14.5, 0.0, CORNER_TOP_Z + 4.0),)
    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc,
        preset=BATTLE_PRESET,
        intensity=0.25,
        exclude_boxes=wing_excl_all,
        y_ext_limit=-5.2,
        y_int_limit=V_INT_CORE + 0.80,
        edge_chip_depth_mm=0.0,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.92,
        target_tris=90_000,
        seed=6935,
    )
    raw_left_loc = batch_diff(
        raw_left_loc ^ box_xyz(-1.0, WING_LEN + 1.0, -5.2, V_INT_CORE + 0.80, 0.0, CORNER_TOP_Z + 1.0),
        [
            _build_clean_rimmed_crater_y(42.5, V_EXT_CORE - 0.78, 33.0, radius_mm=3.2, depth_mm=1.55, outward_sign=-1.0, seed=6991),
            _build_clean_rimmed_crater_y(74.5, V_EXT_CORE - 0.78, 64.0, radius_mm=3.1, depth_mm=1.50, outward_sign=-1.0, seed=6992),
            _build_angular_edge_chip(49.4, -1.95, SIDE_MERLON_Z - 0.4, w=2.9, d=1.4, h=1.3, rot_xyz=(24.0, 16.0, 20.0)),
            _build_angular_edge_chip(57.2, -4.25, 8.8, w=3.4, d=1.8, h=1.6, rot_xyz=(22.0, -14.0, -18.0)),
            bay2_cut_loc,
        ],
    )

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc,
        preset=BATTLE_PRESET,
        intensity=0.25,
        exclude_boxes=wing_excl_all,
        y_ext_limit=-5.2,
        y_int_limit=V_INT_CORE + 0.80,
        edge_chip_depth_mm=0.0,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.92,
        target_tris=90_000,
        seed=6955,
    )
    raw_right_loc = batch_diff(
        raw_right_loc ^ box_xyz(-1.0, WING_LEN + 1.0, -5.2, V_INT_CORE + 0.80, 0.0, CORNER_TOP_Z + 1.0),
        [
            _build_clean_rimmed_crater_y(74.2, V_EXT_CORE - 0.78, 33.0, radius_mm=3.3, depth_mm=1.60, outward_sign=-1.0, seed=6995),
            _build_clean_autocannon_burst_y((38.0, 66.5), (47.5, 60.5), V_EXT_CORE - 0.78, count=3, radius_mm=1.40, depth_mm=1.25, outward_sign=-1.0, seed=6996),
            _build_clean_crack_groove_y((70.5, 68.0), (77.5, 59.0), V_EXT_CORE - 0.78, width_mm=1.00, depth_mm=1.00, outward_sign=-1.0),
            _build_angular_edge_chip(37.6, -1.95, SIDE_MERLON_Z - 0.4, w=2.9, d=1.4, h=1.3, rot_xyz=(24.0, -14.0, -20.0)),
            _build_angular_edge_chip(70.8, -1.95, SIDE_MERLON_Z - 0.4, w=2.7, d=1.4, h=1.2, rot_xyz=(22.0, 14.0, 18.0)),
            _build_angular_edge_chip(57.2, -4.25, 21.0, w=3.5, d=1.8, h=1.6, rot_xyz=(22.0, 16.0, 18.0)),
            bay2_cut_loc,
        ],
    )

    # 3. Attach Sleek Continuous Flush-Seating Interior Deck Resting Ledgers + Compact Boss Pads!
    raw_center = batch_union([
        raw_center,
        _build_interior_resting_ledger_and_boss(
            ledger_spans=[(-65.5, +65.5)],
            boss_pads=[(-54.5, -41.5, -48.0), (+41.5, +54.5, +48.0)],
        ),
    ])
    raw_left_loc = batch_union([
        raw_left_loc,
        _build_interior_resting_ledger_and_boss(
            ledger_spans=[(12.5, 29.8), (41.2, 87.5)],
            boss_pads=[(53.0, 67.0, 60.0)],
        ),
    ])
    raw_right_loc = batch_union([
        raw_right_loc,
        _build_interior_resting_ledger_and_boss(
            ledger_spans=[(24.8, 87.5)],
            boss_pads=[(53.0, 67.0, 60.0)],
        ),
    ])

    # 4. Transform Wings into 90-deg Deployed U-Shape & Fuse Unified-Datum Faceted Corner Buttresses!
    def _left_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, -90.0]).translate([-HW_CORE, 0.0, 0.0])

    def _right_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.rotate([0.0, 0.0, +90.0]).translate([+HW_CORE, 0.0, 0.0])

    raw_left = _left_to_world(raw_left_loc)
    raw_right = _right_to_world(raw_right_loc)
    bast_L = _build_faceted_corner_buttress(-1.0)
    bast_R = _build_faceted_corner_buttress(+1.0)

    # 5. Fix #4: DEEPER-RECESSED INTERIOR PIER POCKET HINGES (`|HX|=67.6 > |X_int|=66.6`!)
    #    Only `3.42 mm` protrudes inside the interior wall face (36% slimmer in Panel 2!).
    #    Add a crisp `1.5 mm` interior corner swing relief strictly above `Z = 64.5` where `|X| < 67.65`
    #    so the deeper-recessed upper parapet swings `0 -> 90 deg` with `0.000000 mm^3` clash!
    left_stub = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0)
    raw_left_moving = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0)

    right_stub = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0)
    raw_right_moving = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0)

    # Tiny hidden interior parapet swing relief (`1.6 mm` along Y strictly inside `|X| < 67.7`, Z > 64.5)
    raw_left_moving = raw_left_moving - box_xyz(-67.75, -60.0, Y_SEAM_L - 1.0, Y_SEAM_L + 1.65, 64.5, CORNER_TOP_Z + 4.0)
    raw_right_moving = raw_right_moving - box_xyz(+60.0, +67.75, Y_SEAM_R - 1.0, Y_SEAM_R + 1.65, 64.5, CORNER_TOP_Z + 4.0)

    raw_center_all = batch_union([raw_center, bast_L, bast_R, left_stub, right_stub])

    cyl_L = mf.Manifold.cylinder(HINGE_H + 3.6, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_L, HY_L, -2.0])
    cyl_R = mf.Manifold.cylinder(HINGE_H + 3.6, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_R, HY_R, -2.0])
    raw_center_cut = batch_diff(raw_center_all, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_moving = raw_right_moving - cyl_R

    hLc, hLw = build_hidden_interior_pip_hinge(
        HX_L, HY_L,
        total_h_mm=HINGE_H,
        n_knuckles=N_KNUCKLES,
        r_shaft_mm=R_SHAFT,
        r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE,
        r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H,
        radial_clear_mm=RADIAL_CLR,
        axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-155.0,
        even_arm_len_mm=9.8,
        even_arm_half_w_mm=3.4,
        even_clip_planes=[(0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0), (-HW_CORE + 1.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=+155.0,
        odd_arm_len_mm=9.8,
        odd_arm_half_w_mm=3.4,
        odd_clip_planes=[(0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0), (-HW_CORE + 1.8, 0.0, +1.0, 0.0)],
        style="industrial",
        top_cap=True,
    )
    hRc, hRw = build_hidden_interior_pip_hinge(
        HX_R, HY_R,
        total_h_mm=HINGE_H,
        n_knuckles=N_KNUCKLES,
        r_shaft_mm=R_SHAFT,
        r_band_mm=R_BAND,
        r_pin_base_mm=R_PIN_BASE,
        r_pin_tip_mm=R_PIN_TIP,
        cone_h_mm=CONE_H,
        radial_clear_mm=RADIAL_CLR,
        axial_clear_mm=AXIAL_CLR,
        even_arm_angle_deg=-25.0,
        even_arm_len_mm=9.8,
        even_arm_half_w_mm=3.4,
        even_clip_planes=[(0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0), (HW_CORE - 1.8, 0.0, -1.0, 0.0), (0.0, 1.8, 0.0, +1.0)],
        odd_arm_angle_deg=+25.0,
        odd_arm_len_mm=9.8,
        odd_arm_half_w_mm=3.4,
        odd_clip_planes=[(0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0), (HW_CORE - 1.8, 0.0, -1.0, 0.0)],
        style="industrial",
        top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_moving, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 6. Build Beveled-Joint Heavy Bordered Fortress Slab Command Deck (`Z = 67.20 -> 76.20 mm`)!
    deck = _build_command_deck()
    deck_seated = deck.translate([0.0, 0.0, DECK_SEAT_Z])

    # 7. Build 2x Sleek Flush-Fitting Print-Flat Firing-Slit Armored Blast Shutters!
    sh_flat, sh_up = _build_brutalist_blast_shutter(
        opening_w=BAY2_W, opening_h=BAY2_H, plug_depth=5.4, clearance_mm=SHUTTER_CLR,
    )
    sh_loc_seat = sh_up.translate([BAY2_U, 0.85, BAY2_Z0 + SHUTTER_CLR])
    sh_L_seat = _left_to_world(sh_loc_seat)
    sh_R_seat = _right_to_world(sh_loc_seat)

    # 8. Exact Kinematic Verification Gates:
    def _fold_pose(step_idx: float) -> List[mf.Manifold]:
        t_r = min(1.0, max(0.0, step_idx / 45.0))
        t_l = min(1.0, max(0.0, (step_idx - 45.0) / 45.0))
        return [
            rotate_around_z(left_wing, HX_L, HY_L, -90.0 * t_l),
            center_wall,
            rotate_around_z(right_wing, HX_R, HY_R, +90.0 * t_r),
        ]

    max_fold_clash, fold_sweep = verify_multi_part_sweep(
        _fold_pose,
        [0.0, 10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 82.0, 90.0],
        label_prefix="step",
    )

    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=165.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )

    folded_m = batch_union([
        rotate_around_z(left_wing, HX_L, HY_L, -90.0),
        center_wall,
        rotate_around_z(right_wing, HX_R, HY_R, +90.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        walls_pip,
        deck_seated,
        sh_flat.rotate([0.0, 0.0, 90.0]).translate([HW_CORE + 18.0, 46.0, 0.0]),
        sh_flat.rotate([0.0, 0.0, 90.0]).translate([HW_CORE + 18.0, 74.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": EXPECTED_BALCONY_Z,
        "hero_azim_deg": +38.0,
        "rear_azim_deg": -142.0,
        "front_azim_deg": 0.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e09_hinged_walls": walls_pip,
            "e09_command_deck": deck,
            "e09_shutter_left": sh_flat,
            "e09_shutter_right": sh_flat,
        },
        "pip_keys": ("e09_hinged_walls",),
        "floor_keys": ("e09_command_deck",),
        "shutter_keys": ("e09_shutter_left", "e09_shutter_right"),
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
