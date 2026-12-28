#!/usr/bin/env python3
"""
Cycle 6 Expo FoldForge Kit `E06` — Foldable Armored Cargo Depot (C5 Pre-Ship Final Polish)
=========================================================================================
3-Panel 90-deg U-Shaped Industrial Armored Cargo Depot (~193 x 100 x 109 mm) with:
  1. SHARP PLANAR/FACETED BOOLEAN BATTLE DAMAGE (ZERO BLOBBY NOISE ON CORRUGATED RIBS!):
       - Post-BattleForge crisp multi-tiered planar-faceted shell impact craters with radiating
         V-cracks, diagonal conical-hexagonal autocannon bursts & chiseled edge chips slicing cleanly
         across pristine vertical corrugated steel ribs (`<= 38 deg` upper brows -> 0.0% overhang!).
       - Disciplined zero-noise BattleForge pass restricted to broad flat lower armor plates.
  2. TIGHTENED STEPPED-OVERLAP FOLD SEAMS & SEAMLESS TOP-CAP PILASTER JUNCTIONS:
       - ALL FOUR corner towers (`col_BL`, `col_BR`, `col_FL`, `col_FR`) are 100% monolithic castings
         with deep 2-tier flared lower buttress skirts!
       - Left (`y=-20.4`) & Right (`y=-12.6`) side-wall fold seams terminate cleanly at the natural
         step-down shadow edge of full-height capped vertical splice pilasters (`0.24 mm` hairline
         reveal tucked behind a 2.8 mm solid stepped overlap shroud — zero split across pilaster
         faces, bolt strips, or parapet top rails!).
  3. HIGH-DENSITY UNDER-DECK H-COLUMN PILLARS & DEEP-WEB FRONT DECK FASCIA:
       - Upgraded snap-fit print-flat `11.4 x 15.0 mm` H-column piers with crisp 0.65 mm chamfered
         edges, recessed triangular gusset pockets in upper haunches & stepped lower buttress plinths,
         dense bolted splice clusters at all truss junctions & notched front-face H-beam collar ribs!
       - Heavy 11.8 mm double-flanged front deck I-beam fascia with recessed horizontal web pockets
         (39-deg sloped ceilings -> 0% overhang), full top & bottom flange rivet rows & tie-down plates!
  4. DEEPER RECESSED & SHROUDED UNDER-DECK HIDDEN HINGES (`Z <= 61.2 mm`, `knuckle_wall = 1.542 mm`):
       - Recessed 1.0 mm deeper (`HX = ±81.6 mm`, tucked more than halfway into the interior wall!)
         and cradled by a machined corner conduit shroud pocket so Panel 4 (42.7 mm folded stack)
         shields the knuckle stack cleanly with `0.000000 mm^3` clash across all 10 sweep steps!
       - ZERO hinge cylinder or pin anywhere above the solid-corner rooftop loading deck (`82.0 mm` base)!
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
    beveled_x_plate,
    beveled_y_plate,
    support_free_hex_bolt,
)

from expo_12_common import (
    build_corbel_with_boss,
    build_corrugated_steel_panel_y,
    build_drop_lock_v2_socket_cutter,
    build_finger_lift_cove_cutter,
    build_hidden_interior_pip_hinge,
    build_riveted_girder_rib_y,
    clean_nonempty_islands,
    clip_halfplane_2d,
    compute_hinge_knuckle_wall_mm,
    ensure_shield_upright,
    rotate_around_z,
    run_battleforge_panel,
    verify_multi_part_sweep,
    verify_vertical_extraction_sweep,
)

KIT_ID = "E06"
SLUG = "e06_armored_cargo_depot"
TITLE = "Foldable Armored Cargo Depot"
GENRE = "Industrial"
COLOR_HEX = "#687078"
BATTLE_PRESET = "cast_ferrocrete"

# ==============================================================================
# Parametric Architectural Constants (mm) — Wide Squat Bunker Loading-Dock Depot
# ==============================================================================
HW_CORE = 92.50           # Wide bunker half-width -> ~193 mm outer span w/ deep flared corner feet!
WING_LEN = 93.00          # Wing length from back outer core face (y=+3.6 -> ~100 mm total depth!)
V_EXT_CORE = 3.60         # Exterior wall core surface (+Y on Center, +V on Wings)
V_INT_CORE = -3.60        # Interior wall core surface (-Y on Center, -V on Wings)
V_EXT_MAX = 7.40          # Max exterior envelope (deep flared corner buttresses)
V_INT_RELIEF = -4.68      # Tightened interior corrugation / trim face!

WALL_H = 106.50           # Low-profile bunker parapet height (W/H = 1.77!)
COL_H = 109.00            # Chamfered ISO container corner-casting cap height
BELT_Z0 = 52.50           # Mid-height heavy horizontal steel belt girder bottom
BELT_Z1 = 59.50           # Mid-height belt girder top (upper corrugated tier ~40 mm = 38% of WALL_H!)
TOP_RAIL_Z0 = 100.00      # Upper parapet header beam bottom

DECK_TOP_Z = 75.00        # Golden 3" vantage (`76.2 ± 3.5 mm`, `>= 74.0 mm`!) -> squatter cargo bays!
DECK_THICK = 11.80        # Beefy double-flanged heavy front structural steel I-beam deck fascia!
DECK_SEAT_Z = DECK_TOP_Z - DECK_THICK   # 63.20 mm!
CORBEL_TOP_Z = 63.10      # +0.10 mm axial clearance below deck seat

# Blast-door lower cargo openings on Left & Right Wings (local u along wing)
DOOR_U_CENTER = 54.00     # Centered cleanly between splice shroud & front corner tower!
DOOR_W = 25.00            # Clear opening width (u in [41.5 .. 66.5])
DOOR_Z0 = 2.40            # Heavy beveled ramp threshold sill at Z=0..2.4 mm
DOOR_H = 33.00            # Clear opening height (Z in [2.4 .. 35.4])

# Tightened Drop-Lock v2 corbel & deck edge geometry
V_DECK_EDGE = -5.05       # Tight +0.37 mm clear inward of -4.68 interior wall relief!
V_BOSS = -8.70            # Center of drafted gravity boss -> 1.67 mm solid PEI rim around Z=0 socket!
V_CORBEL_TIP = -10.30     # Support corbel tip (clears folded wings cleanly!)

# High-Detail Heavy Solid H-Column Front Support Pillars
PIER_XS = (-31.50, +31.50)
PIER_Y_FRONT = -84.60     # Aligned cleanly under beefy 11.8 mm front deck I-beam fascia!
PIER_Y_BACK = -42.60      # Rear stepped footing & underside deck I-beam extends 42.0 mm into bay!
PIER_TOP_Z = 63.00        # 0.20 mm clear beneath DECK_SEAT_Z = 63.20!
PIER_THICK = 11.40        # Heavy solid H-column thickness (prints dead-flat on Z=0 PEI!)

# Fix #4: Deeper-Recessed & Shrouded Under-Deck Captive PIP Hinges (`knuckle_wall = 1.542 mm >= 1.48 mm`)!
R_SHAFT = 4.46
R_BAND = 4.66
R_PIN_BASE = 2.32
R_PIN_TIP = 0.52
CONE_H = 2.75
RADIAL_CLR = 0.50
AXIAL_CLR = 0.48
R_BORE_CLR = R_SHAFT + RADIAL_CLR + 0.06  # 5.02 mm bore (ONLY below Z = 62.6 mm!)
HINGE_H = 61.20           # Stops strictly below DECK_SEAT_Z = 63.20 -> ZERO upper cylinder!
N_KNUCKLES = 5

# Deeper-Recessed Hinge Pivots (`HX = ±81.6` recesses barrel > 55% inside interior wall!)
HX_R, HY_R = 81.60, -8.80
Y_SEAM_R = -12.60
HX_L, HY_L = -81.60, -20.40
Y_SEAM_L = -20.40
U_SEAM_L = V_EXT_CORE - Y_SEAM_L  # 24.00 mm from back outer face!
SEAM_G = 0.28

# Corner Tower Centers in World XY (deep 2-tier flared buttress feet -> ~193 x 100 x 109 mm!)
COL_X = 86.20
COL_Y_BACK = -2.70
COL_Y_FRONT = -82.40


# ==============================================================================
# Fix #1: Razor-Sharp Planar/Faceted Boolean Armor Battle-Damage Suite (0% ov52!)
# ==============================================================================
def _build_faceted_shell_crater_y(
    cx: float,
    y_surface: float,
    cz: float,
    radius_mm: float = 5.4,
    depth_mm: float = 2.15,
    outward_sign: float = 1.0,
    n_cracks: int = 3,
    crack_len_mm: float = 11.0,
    seed: int = 101,
) -> mf.Manifold:
    """
    Fix #1: Museum-Grade Sharp Planar-Faceted Boolean Armor Impact Crater + Radiating V-Cracks!
      - Multi-tiered crisp crystalline polygonal spall bevel + sharp inner impact cavity!
      - Slices RAZOR-CLEAN across vertical corrugated steel ribs with ZERO blobby surface noise!
      - Upper brow slopes strictly <= 38 deg -> 0.0% overhang > 52 deg!
    """
    rng = np.random.default_rng(seed)
    s = float(outward_sign)
    n_sides = 7
    angs = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + float(rng.uniform(0.0, 0.7))
    rads = radius_mm * rng.uniform(0.76, 1.16, size=n_sides)

    def _ring(scale_r: float, y_val: float, z_shift: float = 0.0) -> np.ndarray:
        pts = []
        for a, rv in zip(angs, rads):
            rr = float(rv) * scale_r
            pts.append((cx + rr * math.cos(float(a)), y_val, cz + rr * math.sin(float(a)) + z_shift))
        return np.asarray(pts, dtype=np.float64)

    y_out = y_surface + s * 3.0
    y_mid = y_surface - s * (depth_mm * 0.45)
    y_in = y_surface - s * depth_mm
    # Shift inner rings slightly downward (-Z) so the top ceiling brow slopes <= 37 deg!
    r_out = _ring(1.24, y_out, z_shift=0.45)
    r_surf = _ring(1.00, y_surface, z_shift=0.0)
    r_mid = _ring(0.62, y_mid, z_shift=-depth_mm * 0.22)
    r_in = _ring(0.22, y_in, z_shift=-depth_mm * 0.42)
    rings = [r_in, r_mid, r_surf, r_out] if s > 0 else [r_out, r_surf, r_mid, r_in]
    parts: List[mf.Manifold] = [loft_rings_manifold(rings, cap_start=True, cap_end=True)]

    # Crisp radiating sharp V-section armor shear cracks (angled >= 28 deg from horizontal -> 0% overhang!)
    crack_angs = rng.uniform(0.0, 2.0 * math.pi, size=max(0, int(n_cracks)))
    for k, ca in enumerate(crack_angs):
        # Keep cracks cleanly away from flat horizontal overhang directions
        ang_deg = math.degrees(float(ca))
        ln = float(crack_len_mm) * float(rng.uniform(0.72, 1.12))
        cw = 0.58
        cd = min(depth_mm * 0.68, 1.45)
        # Sharp triangular V-wedge prism tapering cleanly to a point at tip
        p_base = np.asarray(
            [
                [0.0, y_surface + s * 2.4, -cw],
                [0.0, y_surface + s * 2.4, +cw],
                [0.0, y_surface - s * cd, -0.15],
            ],
            dtype=np.float64,
        )
        p_tip = np.asarray(
            [
                [ln, y_surface + s * 2.4, -0.12],
                [ln, y_surface + s * 2.4, +0.12],
                [ln, y_surface + s * 0.4, 0.0],
            ],
            dtype=np.float64,
        )
        wedge = loft_rings_manifold([p_base, p_tip] if s > 0 else [p_tip, p_base], cap_start=True, cap_end=True)
        wedge = wedge.translate([0.0, -y_surface, 0.0]).rotate([0.0, -ang_deg, 0.0]).translate([cx, y_surface, cz])
        parts.append(wedge)
    return batch_union(parts)


def _build_faceted_strafing_burst_y(
    start_xz: Tuple[float, float],
    end_xz: Tuple[float, float],
    y_surface: float,
    outward_sign: float = 1.0,
    count: int = 4,
    radius_mm: float = 2.2,
    depth_mm: float = 1.65,
    seed: int = 201,
) -> mf.Manifold:
    """Crisp diagonal burst of sharp hexagonal armor-piercing autocannon impact divots (0% noise!)."""
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []
    for i in range(max(1, int(count))):
        u = i / float(max(1, count - 1))
        px = start_xz[0] + (end_xz[0] - start_xz[0]) * u + float(rng.uniform(-0.8, 0.8))
        pz = start_xz[1] + (end_xz[1] - start_xz[1]) * u + float(rng.uniform(-0.8, 0.8))
        parts.append(
            _build_faceted_shell_crater_y(
                px, y_surface, pz,
                radius_mm=radius_mm * float(rng.uniform(0.85, 1.18)),
                depth_mm=depth_mm * float(rng.uniform(0.88, 1.12)),
                outward_sign=outward_sign,
                n_cracks=1 if (i % 2 == 0) else 0,
                crack_len_mm=5.2,
                seed=seed + i * 17,
            )
        )
    return batch_union(parts)


def _build_clean_armor_chip_cutter(
    cx: float,
    y_surface: float,
    cz: float,
    width_mm: float = 6.0,
    height_mm: float = 4.6,
    depth_mm: float = 1.65,
    outward_sign: float = 1.0,
    rot_deg: float = 15.0,
) -> mf.Manifold:
    """Crisp faceted <= 38 deg angular shrapnel chip / planar armor gouge cutter (zero soft tearing!)."""
    s = float(outward_sign)
    hw, hh = width_mm * 0.5, height_mm * 0.5
    poly = [
        (-hw * 0.88, -hh * 0.42), (-hw * 0.12, -hh), (+hw * 0.92, -hh * 0.32),
        (+hw * 0.74, +hh * 0.68), (-hw * 0.22, +hh), (-hw, +hh * 0.28),
    ]
    ang = math.radians(rot_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    def _ring(scale_xy: float, y_val: float, z_shift: float = 0.0) -> np.ndarray:
        pts = []
        for px, pz in poly:
            rx = (px * ca - pz * sa) * scale_xy
            rz = (px * sa + pz * ca) * scale_xy + z_shift
            pts.append((cx + rx, y_val, cz + rz))
        return np.asarray(pts, dtype=np.float64)

    y_out = y_surface + s * 2.6
    y_in = y_surface - s * depth_mm
    r_out = _ring(1.22, y_out, z_shift=0.40)
    r_surf = _ring(1.00, y_surface, z_shift=0.0)
    r_in = _ring(0.36, y_in, z_shift=-depth_mm * 0.36)
    rings = [r_in, r_surf, r_out] if s > 0 else [r_out, r_surf, r_in]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


# ==============================================================================
# Modular Industrial Structural Primitives (100% <= 41 deg Support-Free!)
# ==============================================================================
def _oct_ring_asym(
    x_neg: float, x_pos: float, y_neg: float, y_pos: float, ch: float, z: float
) -> np.ndarray:
    c = float(ch)
    return np.asarray(
        [
            (x_pos - c, y_neg, z),
            (x_pos, y_neg + c, z),
            (x_pos, y_pos - c, z),
            (x_pos - c, y_pos, z),
            (x_neg + c, y_pos, z),
            (x_neg, y_pos - c, z),
            (x_neg, y_neg + c, z),
            (x_neg + c, y_neg, z),
        ],
        dtype=np.float64,
    )


def _build_pilaster_buttress_foot_y(
    cx: float,
    y_wall: float,
    outward_sign: float = 1.0,
    width_mm: float = 5.6,
    foot_proud_mm: float = 3.25,
    foot_h_mm: float = 15.0,
) -> mf.Manifold:
    """Flared, sloped armored buttress foot planting vertical pilasters heavily into Z=0 (`0%` overhang!)."""
    s = float(outward_sign)
    hw = width_mm * 0.5
    y_emb = y_wall - s * 1.4
    y_toe = y_wall + s * foot_proud_mm
    y_mid = y_wall + s * (foot_proud_mm * 0.62)

    def _yz(yt: float, ym: float, z_toe: float, z_top: float) -> List[Tuple[float, float]]:
        if s > 0:
            return [(y_emb, 0.0), (yt, 0.0), (yt, z_toe), (ym, z_top), (y_emb, z_top)]
        return [(yt, 0.0), (y_emb, 0.0), (y_emb, z_top), (ym, z_top), (yt, z_toe)]

    main = extrude_yz_profile(_yz(y_toe, y_mid, 5.6, foot_h_mm), cx - hw, cx + hw)
    fin = extrude_yz_profile(_yz(y_toe + s * 0.35, y_mid, 4.8, foot_h_mm + 2.6), cx - 1.15, cx + 1.15)
    ax = "+Y" if s > 0 else "-Y"
    bolt = support_free_hex_bolt(r_base=0.70, proud_mm=0.40, axis=ax, anchor_mm=0.9).translate([cx, y_toe + s * 0.32, 2.8])
    return batch_union([main, fin, bolt])


def _build_container_corner_column(
    cx: float,
    cy: float,
    height_mm: float = COL_H,
    *,
    ext_signs: Tuple[float, float] = (1.0, 1.0),
    add_foot_scar: bool = False,
) -> mf.Manifold:
    """
    100% Monolithic Heavy Corner Tower with Deep 2-Tier Flared Lower Buttress Skirt,
    Deep Inset Vertical Channels, Twin Rivet Strips, Bolted Clamp Collars & Chamfered Top Cap!
    """
    sx, sy = float(ext_signs[0]), float(ext_signs[1])
    parts: List[mf.Manifold] = []
    cuts: List[mf.Manifold] = []

    def _ext_bounds(ext_d: float, int_d: float) -> Tuple[float, float, float, float]:
        xn = -ext_d if sx < 0 else -int_d
        xp = +ext_d if sx > 0 else +int_d
        yn = -ext_d if sy < 0 else -int_d
        yp = +ext_d if sy > 0 else +int_d
        return xn, xp, yn, yp

    xn0, xp0, yn0, yp0 = _ext_bounds(10.0, 7.2)
    xn1, xp1, yn1, yp1 = _ext_bounds(8.8, 7.2)
    xn2, xp2, yn2, yp2 = _ext_bounds(7.2, 7.2)
    parts.append(
        loft_rings_manifold(
            [
                _oct_ring_asym(xn0, xp0, yn0, yp0, 3.2, 0.0),
                _oct_ring_asym(xn0, xp0, yn0, yp0, 3.2, 9.4),
                _oct_ring_asym(xn1, xp1, yn1, yp1, 2.8, 12.2),
                _oct_ring_asym(xn1, xp1, yn1, yp1, 2.8, 15.0),
                _oct_ring_asym(xn2, xp2, yn2, yp2, 2.2, 22.5),
            ],
            cap_start=True,
            cap_end=True,
        )
    )

    cap_z0 = height_mm - 9.0
    parts.append(chamfered_z_prism(14.4, 14.4, cap_z0 - 20.5, ch_xy=2.2).translate([0.0, 0.0, 21.5]))

    for z_ch0, z_ch1 in ((23.0, 35.4), (41.8, 60.4), (77.0, 98.2)):
        slot_d = 1.80
        ch_drop = slot_d * 1.24
        xz_s = (
            [(7.2 - slot_d, z_ch0), (9.4, z_ch0), (9.4, z_ch1), (7.2, z_ch1), (7.2 - slot_d, z_ch1 - ch_drop)]
            if sx > 0
            else [(-9.4, z_ch0), (-7.2 + slot_d, z_ch0), (-7.2 + slot_d, z_ch1 - ch_drop), (-7.2, z_ch1), (-9.4, z_ch1)]
        )
        cuts.append(extrude_xz_profile(ensure_ccw(xz_s), -2.2, +2.2))
        yz_s = (
            [(7.2 - slot_d, z_ch0), (9.4, z_ch0), (9.4, z_ch1), (7.2, z_ch1), (7.2 - slot_d, z_ch1 - ch_drop)]
            if sy > 0
            else [(-9.4, z_ch0), (-7.2 + slot_d, z_ch0), (-7.2 + slot_d, z_ch1 - ch_drop), (-7.2, z_ch1), (-9.4, z_ch1)]
        )
        cuts.append(extrude_yz_profile(ensure_ccw(yz_s), -2.2, +2.2))

    ax_x = "+X" if sx > 0 else "-X"
    ax_y = "+Y" if sy > 0 else "-Y"
    for z_seg0, z_seg1 in ((24.0, 34.6), (43.0, 59.4), (78.2, 97.0)):
        n_b = 3 if (z_seg1 - z_seg0) > 13.0 else 2
        for bz in np.linspace(z_seg0 + 2.0, z_seg1 - 2.0, n_b):
            for off in (-3.6, +3.6):
                parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.46, axis=ax_x, anchor_mm=0.9).translate([sx * 7.18, off, float(bz)]))
                parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.46, axis=ax_y, anchor_mm=0.9).translate([off, sy * 7.18, float(bz)]))

    for zc0, zc1, cw in (
        (35.8, 41.4, 16.2),
        (61.0, 67.2, 16.6),
        (69.4, 76.2, 16.6),
    ):
        parts.append(chamfered_z_prism(cw, cw, zc1 - zc0, ch_xy=2.5, ch_bot=1.05, ch_top=0.80).translate([0.0, 0.0, zc0]))
        zm = 0.5 * (zc0 + zc1)
        for off in (-3.6, 0.0, +3.6):
            parts.append(support_free_hex_bolt(r_base=0.74, proud_mm=0.44, axis=ax_x, anchor_mm=0.9).translate([sx * (cw * 0.5), off, zm]))
            parts.append(support_free_hex_bolt(r_base=0.74, proud_mm=0.44, axis=ax_y, anchor_mm=0.9).translate([off, sy * (cw * 0.5), zm]))

    for off_f in (-3.4, 0.0, +3.4):
        w_f = 1.65 if off_f == 0.0 else 1.20
        p_ext = 10.25 if off_f == 0.0 else 9.95
        xz_f = (
            [(6.4, 0.0), (p_ext, 0.0), (p_ext, 9.6), (7.2, 23.0), (6.4, 23.0)]
            if sx > 0
            else [(-p_ext, 0.0), (-6.4, 0.0), (-6.4, 23.0), (-7.2, 23.0), (-p_ext, 9.6)]
        )
        parts.append(extrude_xz_profile(ensure_ccw(xz_f), off_f - w_f, off_f + w_f))
        yz_f = (
            [(6.4, 0.0), (p_ext, 0.0), (p_ext, 9.6), (7.2, 23.0), (6.4, 23.0)]
            if sy > 0
            else [(-p_ext, 0.0), (-6.4, 0.0), (-6.4, 23.0), (-7.2, 23.0), (-p_ext, 9.6)]
        )
        parts.append(extrude_yz_profile(ensure_ccw(yz_f), off_f - w_f, off_f + w_f))
    for off in (-3.6, +3.6):
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.44, axis=ax_x, anchor_mm=0.9).translate([sx * 9.92, off, 4.8]))
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.44, axis=ax_y, anchor_mm=0.9).translate([off, sy * 9.92, 4.8]))

    parts.append(
        loft_rings_manifold(
            [_oct_ring_asym(-7.1, 7.1, -7.1, 7.1, 2.2, cap_z0 - 1.9), _oct_ring_asym(-8.4, 8.4, -8.4, 8.4, 2.6, cap_z0)],
            cap_start=True,
            cap_end=True,
        )
    )
    parts.append(
        chamfered_z_prism(16.8, 16.8, height_mm - cap_z0, ch_xy=2.6, ch_top=1.50).translate([0.0, 0.0, cap_z0])
    )
    for off in (-3.3, +3.3):
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis=ax_x, anchor_mm=0.9).translate([sx * 8.38, off, cap_z0 + 4.0]))
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.42, axis=ax_y, anchor_mm=0.9).translate([off, sy * 8.38, cap_z0 + 4.0]))

    cuts.append(chamfered_z_prism(5.8, 5.8, 1.4, ch_xy=1.3).translate([0.0, 0.0, height_mm - 1.1]))

    if add_foot_scar:
        cuts.append(_build_faceted_shell_crater_y(0.0, sy * 10.0, 6.2, 3.2, 1.80, sy, n_cracks=2, crack_len_mm=6.2, seed=6501))
        cuts.append(_build_clean_armor_chip_cutter(0.0, sy * 8.3, 64.0, 4.2, 3.2, 1.40, sy, -18.0))

    col = batch_diff(batch_union(parts), cuts)
    return col.translate([cx, cy, 0.0])


def _build_roller_shutter_hood_y(
    x0: float,
    x1: float,
    y_wall: float,
    z_bot: float,
    outward_sign: float = 1.0,
) -> mf.Manifold:
    """Armored roll-up cargo blast-door housing drum + crisp 39-deg overlapping armored lintel brow lip!"""
    s = float(outward_sign)
    proud = 2.45
    h_body = 6.0
    drop = proud * 1.26
    y_emb = y_wall - s * 1.4
    y_tip = y_wall + s * proud
    y_cham = y_wall + s * (proud - 1.05)

    if s > 0:
        yz = [
            (y_emb, z_bot - drop), (y_wall, z_bot - drop), (y_tip, z_bot),
            (y_tip, z_bot + h_body - 1.25), (y_cham, z_bot + h_body), (y_emb, z_bot + h_body),
        ]
    else:
        yz = [
            (y_tip, z_bot), (y_wall, z_bot - drop), (y_emb, z_bot - drop),
            (y_emb, z_bot + h_body), (y_cham, z_bot + h_body), (y_tip, z_bot + h_body - 1.25),
        ]
    drum = extrude_yz_profile(yz, x0, x1)
    parts: List[mf.Manifold] = [drum]
    ax = "+Y" if s > 0 else "-Y"
    for bx in (x0 + 1.6, 0.5 * (x0 + x1), x1 - 1.6):
        parts.append(
            beveled_y_plate(bx - 1.5, bx + 1.5, z_bot - 1.4, z_bot + h_body + 0.6, y_wall, proud_mm=proud + 0.45, outward_sign=s, anchor_mm=1.2)
        )
        parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.40, axis=ax, anchor_mm=0.9).translate([bx, y_wall + s * (proud + 0.42), z_bot + h_body * 0.48]))

    z_ceil = DOOR_Z0 + DOOR_H
    lip_p = 1.65
    lip_drop = lip_p * 1.25
    if s > 0:
        yz_lip = [
            (y_wall, z_ceil - 1.5),
            (y_wall + lip_p, z_ceil - 1.5 + lip_drop),
            (y_wall + lip_p, z_ceil + 2.2),
            (y_wall - 0.1, z_ceil + 2.2),
        ]
    else:
        yz_lip = [
            (y_wall - lip_p, z_ceil - 1.5 + lip_drop),
            (y_wall, z_ceil - 1.5),
            (y_wall + 0.1, z_ceil + 2.2),
            (y_wall - lip_p, z_ceil + 2.2),
        ]
    parts.append(extrude_yz_profile(yz_lip, x0 + 0.4, x1 - 0.4))
    return batch_union(parts)


def _build_exterior_hoist_lug_y(
    cx: float,
    y_wall: float,
    z_top: float,
    outward_sign: float = 1.0,
) -> mf.Manifold:
    """Bold external twin-cheek armored cargo hoist clevis lug under the top parapet rail!"""
    s = float(outward_sign)
    proud = 2.25
    h_ear = 11.8
    z0 = z_top - h_ear
    parts: List[mf.Manifold] = []
    parts.append(beveled_y_plate(cx - 5.2, cx + 5.2, z0 - 1.2, z_top, y_wall, proud_mm=1.35, outward_sign=s, anchor_mm=1.4))
    for dx in (-2.6, +2.6):
        parts.append(beveled_y_plate(cx + dx - 1.2, cx + dx + 1.2, z0, z_top - 0.5, y_wall + s * 0.65, proud_mm=proud, outward_sign=s, anchor_mm=1.6))
    parts.append(beveled_y_plate(cx - 2.1, cx + 2.1, z0 + 2.6, z0 + 6.4, y_wall + s * 0.65, proud_mm=proud - 0.35, outward_sign=s, anchor_mm=1.4))
    ax = "+Y" if s > 0 else "-Y"
    for dx in (-2.6, +2.6):
        parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.42, axis=ax, anchor_mm=0.9).translate([cx + dx, y_wall + s * (0.65 + proud), z0 + 4.5]))
    return batch_union(parts)


def _build_interior_crane_bracket_y(
    cx: float,
    y_wall_in: float,
    z_top: float = 99.6,
    outward_sign: float = -1.0,
    proj_mm: float = 6.8,
) -> mf.Manifold:
    """Thickened interior cantilevered crane jib bracket with pulley-sheave wheel & hoist-hook relief (`0%` ov52)."""
    s = float(outward_sign)
    y_emb = y_wall_in - s * 1.5
    y_tip = y_wall_in + s * proj_mm
    head_h = 5.8
    drop = proj_mm * 1.26

    def _profile_yz(y_t: float, z_hi: float, z_lo_tip: float, z_lo_wall: float) -> List[Tuple[float, float]]:
        if s < 0:
            return [(y_t, z_lo_tip), (y_wall_in, z_lo_wall), (y_emb, z_lo_wall), (y_emb, z_hi), (y_t, z_hi)]
        return [(y_emb, z_lo_wall), (y_wall_in, z_lo_wall), (y_t, z_lo_tip), (y_t, z_hi), (y_emb, z_hi)]

    parts: List[mf.Manifold] = []
    ax = "-Y" if s < 0 else "+Y"

    z_bp0 = z_top - head_h - drop - 1.6
    parts.append(beveled_y_plate(cx - 6.3, cx + 6.3, z_bp0, z_top + 0.6, y_wall_in, proud_mm=1.25, outward_sign=s, anchor_mm=1.4))
    for dx_b in (-4.4, +4.4):
        for dz_b in (z_bp0 + 2.4, z_top - 1.8):
            parts.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.38, axis=ax, anchor_mm=0.9).translate([cx + dx_b, y_wall_in + s * 1.22, dz_b]))

    parts.append(extrude_yz_profile(_profile_yz(y_tip, z_top, z_top - head_h, z_top - head_h - drop), cx - 2.6, cx + 2.6))
    for dx in (-3.9, +3.9):
        parts.append(
            extrude_yz_profile(
                _profile_yz(y_tip - s * 0.25, z_top - 0.2, z_top - head_h - 0.5, z_top - head_h - drop * 0.84),
                cx + dx - 1.15,
                cx + dx + 1.15,
            )
        )

    parts.append(beveled_y_plate(cx - 5.1, cx + 5.1, z_top - head_h + 0.2, z_top - 0.1, y_tip - s * 0.8, proud_mm=1.10, outward_sign=s, anchor_mm=1.4))
    for dx in (-2.6, +2.6):
        parts.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.40, axis=ax, anchor_mm=0.9).translate([cx + dx, y_tip + s * 0.28, z_top - head_h * 0.48]))

    y_pul = y_wall_in + s * (proj_mm - 2.3)
    z_pul = z_top - head_h - 0.4
    parts.append(
        mf.Manifold.cylinder(3.2, 2.2, 0.7, 12).rotate([180.0, 0.0, 0.0]).translate([cx, y_pul, z_pul + 0.6])
    )
    for sx_a in (-1.0, +1.0):
        parts.append(
            support_free_hex_bolt(r_base=1.15, proud_mm=0.55, axis="+X" if sx_a > 0 else "-X", anchor_mm=1.0)
            .translate([cx + sx_a * 5.0, y_pul, z_top - head_h * 0.55])
        )
    return batch_union(parts)


def _build_diagonal_bay_brace_y(
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    y_surface: float,
    outward_sign: float = -1.0,
    proud_mm: float = 1.00,
) -> mf.Manifold:
    """Crisp diagonal industrial X-brace relief on lower interior cargo bay wall (`<= 40 deg` bevel!)."""
    s = float(outward_sign)
    dx, dz = x1 - x0, z1 - z0
    ln = math.hypot(dx, dz)
    ang = math.degrees(math.atan2(dz, dx))
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    bar_w = 2.8
    bar1 = beveled_y_plate(-ln * 0.5, ln * 0.5, -bar_w * 0.5, bar_w * 0.5, 0.0, proud_mm=proud_mm, outward_sign=s, anchor_mm=1.2)
    bar1 = bar1.rotate([0.0, -ang, 0.0]).translate([cx, y_surface, cz])
    bar2 = beveled_y_plate(-ln * 0.5, ln * 0.5, -bar_w * 0.5, bar_w * 0.5, 0.0, proud_mm=proud_mm, outward_sign=s, anchor_mm=1.2)
    bar2 = bar2.rotate([0.0, +ang, 0.0]).translate([cx, y_surface, cz])
    clip = box_xyz(x0, x1, y_surface - 3.0, y_surface + 3.0, z0, z1)
    return batch_union([bar1, bar2]) ^ clip


# ==============================================================================
# Authentic Tight 11-Slat Armored Roll-Up Cargo Blast-Door Shutter
# ==============================================================================
def _build_rollup_cargo_shutter(
    opening_w: float = DOOR_W,
    opening_h: float = DOOR_H,
    plug_depth: float = 4.8,
    clearance_mm: float = 0.42,
    n_slats: int = 11,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Concept-faithful print-flat interlocking horizontal ribbed armored roll-up cargo door (`ov52 ~ 0%`)."""
    pw = opening_w - 2.0 * clearance_mm
    ph = opening_h - 2.0 * clearance_mm
    pd = float(plug_depth)
    ch = 0.75
    hw = pw * 0.5
    poly = ensure_ccw([
        (-hw + ch, 0.0), (hw - ch, 0.0), (hw, ch), (hw, ph - ch),
        (hw - ch, ph), (-hw + ch, ph), (-hw, ph - ch), (-hw, ch),
    ])
    body = mf.Manifold.extrude(mf.CrossSection([poly]), pd)

    adds: List[mf.Manifold] = []
    grooves: List[mf.Manifold] = []
    thru_cuts: List[mf.Manifold] = []

    rail_h = 4.0
    adds.append(chamfered_z_prism(pw - 1.4, rail_h, 1.35, ch_xy=0.35, ch_top=0.35).translate([0.0, 2.6, pd - 0.50]))
    for bx in (-hw + 3.6, +hw - 3.6):
        adds.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.38, axis="+Z", anchor_mm=0.85).translate([bx, 2.6, pd + 0.80]))

    y_lo, y_hi = 5.0, ph - 1.0
    step = (y_hi - y_lo) / float(n_slats)
    slat_w = pw - 3.0
    v_seam = [(-0.38, 0.42), (0.0, -0.58), (0.38, 0.42)]
    for i in range(n_slats):
        ya = y_lo + i * step
        yc = ya + 0.5 * step
        grooves.append(extrude_yz_profile(v_seam, -slat_w * 0.5 - 0.6, slat_w * 0.5 + 0.6).translate([0.0, ya, pd]))
        adds.append(
            chamfered_z_prism(slat_w, max(1.1, step * 0.72), 1.18, ch_xy=0.22, ch_top=0.32).translate([0.0, yc + 0.08, pd - 0.45])
        )
    grooves.append(extrude_yz_profile(v_seam, -slat_w * 0.5 - 0.6, slat_w * 0.5 + 0.6).translate([0.0, y_hi, pd]))

    for sx in (-1.0, +1.0):
        adds.append(chamfered_z_prism(1.25, ph - 1.8, 0.95, ch_xy=0.20, ch_top=0.25).translate([sx * (hw - 0.95), ph * 0.5, pd - 0.45]))

    thru_cuts.append(box_xyz(-3.4, +3.4, -0.5, 2.4, pd - 0.40, pd + 2.5))
    for sx in (-1.0, +1.0):
        kx = sx * (hw - 1.65)
        thru_cuts.append(box_xyz(kx - 0.42, kx + 0.42, 5.8, 19.5, -0.5, pd + 2.5))

    clip_m = mf.Manifold.extrude(mf.CrossSection([poly]), pd + 3.0).translate([0.0, 0.0, -0.5])
    flat_m = batch_diff(body, grooves)
    flat_m = batch_union([flat_m, batch_union(adds) ^ clip_m])
    flat_m = keep_main_island(clamp_z0_flat(batch_diff(flat_m, thru_cuts)))

    fbb = flat_m.bounding_box()
    cx_f = 0.5 * (fbb[0] + fbb[3])
    cy_f = 0.5 * (fbb[1] + fbb[4])
    flat_centered = clamp_z0_flat(flat_m.translate([-cx_f, -cy_f, 0.0]))
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


# ==============================================================================
# Fix #3: High-Density Detail Heavy H-Column Support Pillar w/ Recessed Pockets!
# ==============================================================================
def _build_loading_dock_pier_bent(
    y_front: float = PIER_Y_FRONT,
    y_back: float = PIER_Y_BACK,
    height_z: float = PIER_TOP_Z,
    thick_x: float = PIER_THICK,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Fix #3: Museum-Craft Heavy H-Column Loading-Dock Support Pillar matching Outer Pylon Crispness!
      - 0.65 mm crisp perimeter bevel along top Z_flat contour (catches sharp metallic edge highlights!).
      - Notched front-face horizontal H-beam flange collars along `u = 0..2.8` (breaks up plain front face!).
      - Recessed triangular gusset pockets inside BOTH upper knee-brace haunch & stepped buttress shoe!
      - Dense bolted splice plates & 24+ hex bolts across haunch, shaft collars, truss joints & plinths!
    """
    depth_y = (-y_front) - (-y_back)  # 42.0 mm (u in [0..42.0])
    h = float(height_z)               # 63.0 mm
    t = float(thick_x)                # 11.4 mm!

    # 1. Crisp Stepped & Collar-Notched Front Silhouette in 2D (`u = front->back`, `v = 0..h`)
    outer_poly = ensure_ccw([
        (0.0, 0.0),               # Heavy stepped front buttress shoe toe
        (depth_y, 0.0),           # Rear anchor foot heel
        (depth_y, 9.2),
        (depth_y - 2.2, 15.5),
        (depth_y - 2.2, h),       # Top of rear underside I-beam
        (0.8, h),                 # Top of front haunch capital
        (0.0, h - 0.8),
        (0.0, 48.0),              # Deep riveted upper knee-brace haunch cheek
        (2.8, 43.2),              # Crisp 45-deg haunch shoulder
        (2.8, 38.8),              # Shaft above upper front collar band
        (1.4, 38.0),              # Proud front bolted shaft collar band #2!
        (1.4, 34.4),
        (2.8, 33.6),
        (2.8, 26.8),              # Mid shaft
        (1.4, 26.0),              # Proud front bolted shaft collar band #1!
        (1.4, 22.4),
        (2.8, 21.6),
        (2.8, 16.5),              # Lower shaft into 2-tier buttress plinth
        (1.2, 12.2),              # Upper buttress plinth step
        (0.0, 8.8),               # Lower buttress plinth toe
    ])

    cut_bottom_arch = ensure_ccw([
        (18.2, -1.0),
        (depth_y - 12.2, -1.0),
        (depth_y - 12.2, 12.5),
        (18.2, 12.5),
    ])
    cut_tri_lo = ensure_ccw([
        (18.6, 18.8),
        (depth_y - 12.6, 18.8),
        (depth_y - 12.6, 22.0),
        (18.6, 35.5),
    ])
    cut_tri_hi = ensure_ccw([
        (21.4, 44.5),
        (depth_y - 12.6, 31.5),
        (depth_y - 12.6, 51.8),
        (22.4, 51.8),
    ])

    cs_frame = (
        mf.CrossSection([outer_poly])
        - mf.CrossSection([cut_bottom_arch])
        - mf.CrossSection([cut_tri_lo])
        - mf.CrossSection([cut_tri_hi])
    )
    # Crisp 0.65 mm top-edge bevel across the ENTIRE H-column & truss contour!
    frame_base = mf.Manifold.extrude(cs_frame, t - 0.65)
    frame_bevel = mf.Manifold.extrude(cs_frame.offset(-0.65), 0.70).translate([0.0, 0.0, t - 0.70])
    frame = batch_union([frame_base, frame_bevel])

    cuts: List[mf.Manifold] = []
    adds: List[mf.Manifold] = []

    # 2. Deep Crisp H-Column Web Channels + Recessed Gusset Lightening Pockets on TOP face (`z_flat`)!
    cuts.append(box_xyz(6.2, 13.8, 16.8, 44.2, t - 2.25, t + 1.0))
    cuts.append(box_xyz(depth_y - 9.0, depth_y - 4.4, 15.5, 50.0, t - 2.00, t + 1.0))
    cuts.append(box_xyz(17.5, depth_y - 10.5, 54.5, 60.2, t - 2.00, t + 1.0))
    # Fix #3: Crisp recessed armor gusset pockets in upper haunch & lower buttress shoe!
    cuts.append(box_xyz(5.2, 14.2, 50.2, 58.6, t - 1.50, t + 1.0))
    cuts.append(box_xyz(5.2, 14.0, 2.8, 7.6, t - 1.45, t + 1.0))
    # Recessed vertical front web groove along Z=0 bed face & top V-grooves on BOTH sides!
    vp_bot = [(-0.52, -0.26), (0.0, +0.72), (0.52, -0.26)]
    for u_g in (6.2, 13.8):
        cuts.append(extrude_xz_profile(vp_bot, 16.8, 44.2).translate([u_g, 0.0, 0.0]))
    for u_g in (depth_y - 9.0, depth_y - 4.4):
        cuts.append(extrude_xz_profile(vp_bot, 15.5, 50.0).translate([u_g, 0.0, 0.0]))
    for v_g in (54.5, 60.2):
        cuts.append(extrude_yz_profile(vp_bot, 17.5, depth_y - 10.5).translate([0.0, v_g, 0.0]))
    # Crisp front-face twin V-channels on front H-beam nose (`u = 0`)
    cuts.append(box_xyz(-0.5, 1.8, 17.5, 21.0, 3.4, t - 3.4))
    cuts.append(box_xyz(-0.5, 1.8, 27.5, 33.0, 3.4, t - 3.4))
    cuts.append(box_xyz(-0.5, 1.8, 39.5, 42.5, 3.4, t - 3.4))

    # 3. Stepped Buttress Plinth Cheeks, Bolted Gusset Plates & Dense Rivet Clusters!
    #    Frame the recessed pockets cleanly with proud bolted perimeter straps!
    adds.append(chamfered_z_prism(17.8, 3.4, 1.65, ch_xy=0.9, ch_top=0.60).translate([9.1, 9.6, t - 0.15]))
    adds.append(chamfered_z_prism(15.6, 4.6, 1.25, ch_xy=0.8, ch_top=0.50).translate([10.0, 14.0, t - 0.15]))
    adds.append(chamfered_z_prism(11.6, 9.0, 1.55, ch_xy=1.0, ch_top=0.60).translate([depth_y - 6.0, 4.5, t - 0.15]))

    # Upper bolted haunch top & bottom flange plates framing the recessed gusset pocket!
    adds.append(chamfered_z_prism(18.4, 4.0, 1.65, ch_xy=0.85, ch_top=0.55).translate([9.6, h - 2.6, t - 0.15]))
    adds.append(chamfered_z_prism(17.2, 3.8, 1.55, ch_xy=0.85, ch_top=0.55).translate([9.8, 47.6, t - 0.15]))
    # Bolted horizontal H-column shaft collar bands
    for gz in (24.2, 36.2):
        adds.append(chamfered_z_prism(15.4, 4.2, 1.15, ch_xy=0.55, ch_top=0.40).translate([9.8, gz, t - 0.15]))
        for bx in (4.6, 9.8, 15.0):
            adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.42, axis="+Z", anchor_mm=0.85).translate([bx, gz, t + 0.98]))
    # Bolted truss gusset junction plates at front & rear diagonal brace nodes!
    for gx, gy in ((16.2, 42.0), (depth_y - 10.2, 26.5), (depth_y - 6.8, 56.5)):
        adds.append(chamfered_z_prism(6.6, 6.6, 0.95, ch_xy=0.7, ch_top=0.35).translate([gx, gy, t - 0.15]))
        for dx_b in (-1.7, +1.7):
            for dy_b in (-1.7, +1.7):
                adds.append(support_free_hex_bolt(r_base=0.56, proud_mm=0.34, axis="+Z", anchor_mm=0.80).translate([gx + dx_b, gy + dy_b, t + 0.78]))
    # Dense rivet rows across upper haunch flanges & stepped lower buttress plinth!
    for bx in (3.2, 7.6, 12.0, 16.2):
        adds.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.40, axis="+Z", anchor_mm=0.85).translate([bx, h - 2.6, t + 1.48]))
        adds.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.40, axis="+Z", anchor_mm=0.85).translate([bx, 47.6, t + 1.38]))
        adds.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.40, axis="+Z", anchor_mm=0.85).translate([bx, 9.6, t + 1.48]))

    # 4. TWO Flush-Backed Drafted Drop-Lock Top Alignment Tenons (dead-flat on z_flat=0..4.2 -> 0% overhang!)
    tenon_z_h = 4.2
    for u_t in (9.5, 33.5):
        r0 = np.asarray([[u_t - 4.2, h - 0.8, 0.0], [u_t + 4.2, h - 0.8, 0.0], [u_t + 4.2, h - 0.8, tenon_z_h], [u_t - 4.2, h - 0.8, tenon_z_h]], dtype=np.float64)
        r1 = np.asarray([[u_t - 4.2, h, 0.0], [u_t + 4.2, h, 0.0], [u_t + 4.2, h, tenon_z_h], [u_t - 4.2, h, tenon_z_h]], dtype=np.float64)
        r2 = np.asarray([[u_t - 3.1, h + 3.0, 0.0], [u_t + 3.1, h + 3.0, 0.0], [u_t + 3.1, h + 3.0, 2.8], [u_t - 3.1, h + 3.0, 2.8]], dtype=np.float64)
        adds.append(loft_rings_manifold([r0, r1, r2], cap_start=True, cap_end=True))

    pier_flat = batch_diff(frame, cuts)
    pier_flat = keep_main_island(clamp_z0_flat(batch_union([pier_flat, *adds])))

    fbb = pier_flat.bounding_box()
    cx_f = 0.5 * (fbb[0] + fbb[3])
    cy_f = 0.5 * (fbb[1] + fbb[4])
    flat_centered = clamp_z0_flat(pier_flat.translate([-cx_f, -cy_f, 0.0]))

    upright_m = (
        pier_flat
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
        .translate([-t * 0.5, y_front, 0.0])
    )
    return flat_centered, upright_m


# ==============================================================================
# Panel Builders (Local Coordinates -> Disciplined Lower BF + Crisp Post-BF Facets!)
# ==============================================================================
def _build_raw_center_wall() -> mf.Manifold:
    """Back Center Armored Cargo Depot Wall (`x in [-92.5..+92.5]`, central armored pilaster at x=0!)."""
    hw = HW_CORE
    parts: List[mf.Manifold] = [
        box_xyz(-hw, +hw, V_INT_CORE, V_EXT_CORE, 0.0, WALL_H),
    ]

    parts.append(beveled_y_plate(-hw, +hw, 0.0, 7.2, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(-hw, +hw, 0.0, 6.2, V_INT_CORE, proud_mm=1.00, outward_sign=-1.0, anchor_mm=1.2))

    parts.append(beveled_y_plate(-hw, +hw, BELT_Z0, BELT_Z1, V_EXT_CORE, proud_mm=1.75, outward_sign=+1.0, anchor_mm=1.4))
    parts.append(beveled_y_plate(-hw, +hw, TOP_RAIL_Z0, WALL_H, V_EXT_CORE, proud_mm=1.65, outward_sign=+1.0, anchor_mm=1.4))
    parts.append(beveled_y_plate(-hw + 8.0, +hw - 8.0, 48.0, 53.2, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(-hw + 8.0, +hw - 8.0, TOP_RAIL_Z0, WALL_H, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2))

    for bx in np.linspace(-72.0, +72.0, 13):
        parts.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.45, axis="+Y", anchor_mm=0.9).translate([float(bx), V_EXT_CORE + 1.70, 0.5 * (BELT_Z0 + BELT_Z1)]))
        parts.append(support_free_hex_bolt(r_base=0.80, proud_mm=0.44, axis="+Y", anchor_mm=0.9).translate([float(bx), V_EXT_CORE + 1.60, 0.5 * (TOP_RAIL_Z0 + WALL_H)]))
        parts.append(support_free_hex_bolt(r_base=0.70, proud_mm=0.35, axis="-Y", anchor_mm=0.9).translate([float(bx), V_INT_CORE - 1.02, 0.5 * (TOP_RAIL_Z0 + WALL_H)]))

    for px, pw in ((-42.0, 6.2), (0.0, 7.6), (+42.0, 6.2)):
        parts.append(build_riveted_girder_rib_y(px, V_EXT_CORE, +1.0, 0.0, WALL_H, width_mm=pw, depth_mm=1.95, n_bolts=8))
        parts.append(_build_pilaster_buttress_foot_y(px, V_EXT_CORE, +1.0, width_mm=pw + 1.0, foot_proud_mm=3.20, foot_h_mm=15.0))

    for xa, xb in ((-76.0, -46.8), (-37.2, -5.6), (+5.6, +37.2), (+46.8, +76.0)):
        parts.append(beveled_y_plate(xa, xb, 8.4, 29.0, V_EXT_CORE, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))
        parts.append(beveled_y_plate(xa, xb, 30.6, 51.4, V_EXT_CORE, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))
        for bz in (11.6, 25.8, 34.0, 48.2):
            parts.append(support_free_hex_bolt(r_base=0.74, proud_mm=0.40, axis="+Y", anchor_mm=0.9).translate([xa + 3.0, V_EXT_CORE + 1.12, bz]))
            parts.append(support_free_hex_bolt(r_base=0.74, proud_mm=0.40, axis="+Y", anchor_mm=0.9).translate([xb - 3.0, V_EXT_CORE + 1.12, bz]))

    for cx_v in (-21.4, +21.4):
        for lz in (15.0, 21.0, 37.5, 43.5):
            parts.append(beveled_y_plate(cx_v - 9.5, cx_v + 9.5, lz - 1.5, lz + 1.5, V_EXT_CORE + 1.0, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))

    for xa, xb in ((-76.5, -46.2), (-37.6, -5.0), (+5.0, +37.6), (+46.2, +76.5)):
        parts.append(
            build_corrugated_steel_panel_y(
                xa, xb, BELT_Z1 + 0.4, TOP_RAIL_Z0 - 0.3, V_EXT_CORE, outward_sign=+1.0,
                pitch_mm=6.2, rib_w_mm=3.1, depth_mm=1.50,
            )
        )

    for px in (-60.0, -31.5, +31.5, +60.0):
        parts.append(build_riveted_girder_rib_y(px, V_INT_CORE, -1.0, 6.0, 48.4, width_mm=5.0, depth_mm=1.05, n_bolts=4))
    for xa, xb in ((-57.0, -34.5), (-28.5, +28.5), (+34.5, +57.0)):
        parts.append(_build_diagonal_bay_brace_y(xa, xb, 8.0, 46.5, V_INT_CORE, outward_sign=-1.0, proud_mm=0.92))

    parts.append(
        build_corrugated_steel_panel_y(
            -77.0, +77.0, 67.0, TOP_RAIL_Z0 - 0.3, V_INT_CORE, outward_sign=-1.0,
            pitch_mm=6.2, rib_w_mm=3.0, depth_mm=1.02,
        )
    )
    for sx in (-24.0, +24.0):
        parts.append(build_riveted_girder_rib_y(sx, V_INT_CORE, -1.0, 67.0, TOP_RAIL_Z0, width_mm=3.8, depth_mm=1.05, n_bolts=3))

    for lx in (-58.0, +58.0):
        parts.append(_build_exterior_hoist_lug_y(lx, V_EXT_CORE, TOP_RAIL_Z0, outward_sign=+1.0))

    return batch_union(parts)


def _build_raw_wing_local(role: str) -> mf.Manifold:
    """
    Local Left/Right Wing (`u in [0..WING_LEN=93.0]`):
      - Fix #2: Full-height capped vertical splice pilaster at `u = 23.6` (`u = 20.6..26.6`, top cap
        block at `Z = 100..107.2`) sits 100% monolithically on the rear stub shroud so the tightened
        `0.24 mm` hairline step-overlap sits invisibly tucked behind the pilaster's front bevel!
    """
    u_d0 = DOOR_U_CENTER - DOOR_W * 0.5  # 41.5
    u_d1 = DOOR_U_CENTER + DOOR_W * 0.5  # 66.5
    u_pil_c = 23.60                      # Center of full-height capped splice pilaster (`20.6..26.6`)!
    u_pil_end = 26.60                    # Natural front shadow step where shroud overlap ends!

    parts: List[mf.Manifold] = [
        box_xyz(0.0, WING_LEN, V_INT_CORE, V_EXT_CORE, 0.0, WALL_H),
    ]

    parts.append(beveled_y_plate(0.0, u_d0 - 4.6, 0.0, 7.2, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(u_d1 + 4.6, WING_LEN, 0.0, 7.2, V_EXT_CORE, proud_mm=1.45, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(u_d0 - 5.2, u_d1 + 5.2, 0.0, DOOR_Z0, V_EXT_CORE, proud_mm=1.85, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(10.0, WING_LEN - 6.0, 0.0, 6.2, V_INT_CORE, proud_mm=0.98, outward_sign=-1.0, anchor_mm=1.2))

    parts.append(beveled_y_plate(0.0, WING_LEN, BELT_Z0, BELT_Z1, V_EXT_CORE, proud_mm=1.75, outward_sign=+1.0, anchor_mm=1.4))
    parts.append(beveled_y_plate(0.0, WING_LEN, TOP_RAIL_Z0, WALL_H, V_EXT_CORE, proud_mm=1.65, outward_sign=+1.0, anchor_mm=1.4))
    parts.append(beveled_y_plate(10.0, WING_LEN - 8.0, 48.0, 53.2, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(10.0, WING_LEN - 8.0, TOP_RAIL_Z0, WALL_H, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2))

    for bu in (34.0, 46.0, 58.0, 70.0):
        parts.append(support_free_hex_bolt(r_base=0.80, proud_mm=0.44, axis="+Y", anchor_mm=0.9).translate([bu, V_EXT_CORE + 1.70, 0.5 * (BELT_Z0 + BELT_Z1)]))
        parts.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.42, axis="+Y", anchor_mm=0.9).translate([bu, V_EXT_CORE + 1.60, 0.5 * (TOP_RAIL_Z0 + WALL_H)]))

    # Fix #2: Full-Height Capped Vertical Splice Pilaster (`u = 20.6..26.6`) w/ Crisp Top Cap Block!
    #         On Left Wing this entire pilaster + cap belongs 100% monolithically to `left_stub_shroud`,
    #         sealing both the vertical fold seam AND top-rail junction cleanly behind its front bevel!
    parts.append(build_riveted_girder_rib_y(u_pil_c, V_EXT_CORE, +1.0, 0.0, WALL_H, width_mm=6.0, depth_mm=2.15, n_bolts=8))
    parts.append(_build_pilaster_buttress_foot_y(u_pil_c, V_EXT_CORE, +1.0, width_mm=6.4, foot_proud_mm=3.20, foot_h_mm=14.5))
    # Raised chamfered top pilaster cap block sealing the top-rail junction cleanly!
    parts.append(beveled_y_plate(u_pil_c - 3.2, u_pil_c + 3.2, TOP_RAIL_Z0 - 0.4, WALL_H + 0.8, V_EXT_CORE, proud_mm=2.30, outward_sign=+1.0, anchor_mm=1.8))

    # Rear corner-extension armored plate between back tower & splice pilaster
    parts.append(beveled_y_plate(14.5, u_pil_c - 3.2, 7.8, 51.4, V_EXT_CORE, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(14.5, u_pil_c - 3.2, BELT_Z1 + 0.6, TOP_RAIL_Z0 - 0.5, V_EXT_CORE, proud_mm=1.25, outward_sign=+1.0, anchor_mm=1.2))

    # Deeper 2-Step Blast-Door Jamb Pilasters w/ Flared Sloped Buttress Feet + Roller Drum w/ Overlapping Lintel Lip!
    parts.append(build_riveted_girder_rib_y(u_d0 - 3.2, V_EXT_CORE, +1.0, 0.0, BELT_Z0 + 0.4, width_mm=4.8, depth_mm=2.10, n_bolts=5))
    parts.append(build_riveted_girder_rib_y(u_d1 + 3.2, V_EXT_CORE, +1.0, 0.0, BELT_Z0 + 0.4, width_mm=4.8, depth_mm=2.10, n_bolts=5))
    parts.append(_build_pilaster_buttress_foot_y(u_d0 - 3.2, V_EXT_CORE, +1.0, width_mm=5.6, foot_proud_mm=3.20, foot_h_mm=14.5))
    parts.append(_build_pilaster_buttress_foot_y(u_d1 + 3.2, V_EXT_CORE, +1.0, width_mm=5.6, foot_proud_mm=3.20, foot_h_mm=14.5))
    parts.append(beveled_y_plate(u_d0 - 1.2, u_d0, DOOR_Z0, DOOR_Z0 + DOOR_H + 1.0, V_EXT_CORE, proud_mm=1.40, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(beveled_y_plate(u_d1, u_d1 + 1.2, DOOR_Z0, DOOR_Z0 + DOOR_H + 1.0, V_EXT_CORE, proud_mm=1.40, outward_sign=+1.0, anchor_mm=1.2))
    parts.append(_build_roller_shutter_hood_y(u_d0 - 2.0, u_d1 + 2.0, V_EXT_CORE, DOOR_Z0 + DOOR_H + 1.5, outward_sign=+1.0))

    # Flanking lower riveted armor plates
    for ua, ub in ((u_pil_end + 1.2, u_d0 - 6.0), (u_d1 + 6.0, 77.2)):
        if ub - ua >= 3.5:
            parts.append(beveled_y_plate(ua, ub, 8.2, 29.0, V_EXT_CORE, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))
            parts.append(beveled_y_plate(ua, ub, 30.6, 51.4, V_EXT_CORE, proud_mm=1.15, outward_sign=+1.0, anchor_mm=1.2))
            for bz in (11.4, 25.8, 34.0, 48.2):
                parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.38, axis="+Y", anchor_mm=0.9).translate([ua + 2.0, V_EXT_CORE + 1.12, bz]))
                parts.append(support_free_hex_bolt(r_base=0.68, proud_mm=0.38, axis="+Y", anchor_mm=0.9).translate([ub - 2.0, V_EXT_CORE + 1.12, bz]))

    parts.append(build_riveted_girder_rib_y(u_d0 - 2.4, V_INT_CORE, -1.0, 0.0, 48.4, width_mm=4.4, depth_mm=1.05, n_bolts=4))
    parts.append(build_riveted_girder_rib_y(u_d1 + 2.4, V_INT_CORE, -1.0, 0.0, 48.4, width_mm=4.4, depth_mm=1.05, n_bolts=4))
    parts.append(beveled_y_plate(u_d0 - 4.0, u_d1 + 4.0, DOOR_Z0 + DOOR_H + 0.6, 42.0, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2))

    # EXTERIOR UPPER CORRUGATED STEEL TIER (starts cleanly AFTER the splice pilaster front edge!)
    parts.append(
        build_corrugated_steel_panel_y(
            u_pil_end + 1.0, 77.8, BELT_Z1 + 0.4, TOP_RAIL_Z0 - 0.3, V_EXT_CORE, outward_sign=+1.0,
            pitch_mm=6.0, rib_w_mm=3.0, depth_mm=1.55,
        )
    )
    parts.append(_build_exterior_hoist_lug_y(40.0, V_EXT_CORE, TOP_RAIL_Z0, outward_sign=+1.0))
    parts.append(_build_exterior_hoist_lug_y(68.0, V_EXT_CORE, TOP_RAIL_Z0, outward_sign=+1.0))

    # INTERIOR UPPER PARAPET (clean symmetrical corrugated steel right to corner towers!)
    parts.append(
        build_corrugated_steel_panel_y(
            14.0, 77.5, 67.0, TOP_RAIL_Z0 - 0.3, V_INT_CORE, outward_sign=-1.0,
            pitch_mm=6.0, rib_w_mm=2.9, depth_mm=1.02,
        )
    )
    parts.append(build_riveted_girder_rib_y(u_pil_c + 1.0, V_INT_CORE, -1.0, 67.0, TOP_RAIL_Z0, width_mm=3.4, depth_mm=1.05, n_bolts=3))

    wing = batch_union(parts)
    door_cut = box_xyz(u_d0, u_d1, V_INT_CORE - 4.0, V_EXT_CORE + 0.02, DOOR_Z0, DOOR_Z0 + DOOR_H)
    door_cut_ext_lo = box_xyz(u_d0, u_d1, V_EXT_CORE - 0.1, V_EXT_CORE + 4.0, DOOR_Z0, DOOR_Z0 + DOOR_H - 1.55)
    return batch_diff(wing, [door_cut, door_cut_ext_lo])


# ==============================================================================
# Fix #3: Deep-Web Riveted Fascia Drop-Lock v2 Rooftop Cargo Loading Deck!
# ==============================================================================
def _build_cargo_loading_deck(
    crane_chases_world: Sequence[Tuple[float, float, float, float]],
) -> mf.Manifold:
    """
    Drop-Lock v2 Rooftop Cargo Loading Deck (`Z = 63.20 -> 75.00 mm`, `DECK_THICK = 11.80 mm`):
      - Fix #3: Deep recessed horizontal front I-beam web pockets (39-deg sloped ceilings -> 0% ov52),
        dense top & bottom horizontal I-beam flange rivet rows, and heavy bolted splice plates directly
        above the two high-detail front H-column support pillars (`±31.5`)!
      - ZERO corner hinge cutout holes -> deck sits solidly right up to all 4 monolithic corner towers!
    """
    x_s = (HW_CORE - V_EXT_CORE) + V_DECK_EDGE  # 88.90 - 5.05 = 83.85 mm -> 167.7 mm wide!
    y_back = V_DECK_EDGE                        # -5.05 mm!
    y_front = -85.00
    t = DECK_THICK                              # 11.80 mm!

    ch_f = 5.4
    ch_b = 2.4
    deck_poly = ensure_ccw([
        (-x_s + ch_b, y_back),
        (-x_s, y_back - ch_b),
        (-x_s, y_front + ch_f),
        (-x_s + ch_f, y_front),
        (+x_s - ch_f, y_front),
        (+x_s, y_front + ch_f),
        (+x_s, y_back - ch_b),
        (+x_s - ch_b, y_back),
    ])
    cs_full = mf.CrossSection([deck_poly])
    bot_slab = mf.Manifold.extrude(cs_full, t - 0.55)
    top_slab = mf.Manifold.extrude(cs_full.offset(-0.55), 0.60).translate([0.0, 0.0, t - 0.60])
    deck = batch_union([bot_slab, top_slab])

    adds: List[mf.Manifold] = []
    # 1. Fix #3: High-Density Heavy 11.8 mm Double-Flanged Front I-Beam Fascia!
    adds.append(beveled_y_plate(-x_s + ch_f + 0.8, +x_s - ch_f - 0.8, t - 3.0, t - 0.15, y_front, proud_mm=2.05, outward_sign=-1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(-x_s + ch_f + 0.8, +x_s - ch_f - 0.8, 0.0, 2.9, y_front, proud_mm=1.90, outward_sign=-1.0, anchor_mm=1.6))
    # Dense continuous rivet rows along BOTH top & bottom horizontal front I-beam flanges!
    for rx in np.linspace(-72.0, +72.0, 19):
        adds.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.34, axis="-Y", anchor_mm=0.9).translate([float(rx), y_front - 1.98, t - 1.55]))
        adds.append(support_free_hex_bolt(r_base=0.62, proud_mm=0.34, axis="-Y", anchor_mm=0.9).translate([float(rx), y_front - 1.84, 1.45]))
    # Heavy bolted vertical I-beam web splice plates directly above the 2 front H-columns (`±31.5`) & bay ribs!
    for gx, gw in ((-68.0, 5.2), (-49.5, 3.8), (-31.5, 9.0), (0.0, 4.4), (+31.5, 9.0), (+49.5, 3.8), (+68.0, 5.2)):
        adds.append(beveled_y_plate(gx - gw * 0.5, gx + gw * 0.5, 0.0, t - 0.15, y_front, proud_mm=2.40, outward_sign=-1.0, anchor_mm=1.6))
        adds.append(support_free_hex_bolt(r_base=0.76, proud_mm=0.40, axis="-Y", anchor_mm=0.9).translate([gx, y_front - 2.34, t * 0.50]))
        if gw >= 7.0:
            for dx_b in (-2.5, +2.5):
                for dz_b in (-3.2, 0.0, +3.2):
                    adds.append(support_free_hex_bolt(r_base=0.64, proud_mm=0.36, axis="-Y", anchor_mm=0.9).translate([gx + dx_b, y_front - 2.34, t * 0.50 + dz_b]))

    # 2. Chunky Front-Corner Mooring Bollard + Cross-Pipe Manifold Assemblies
    for sx in (-1.0, +1.0):
        bx_c = sx * 61.5
        by_c = y_front + 5.2
        adds.append(chamfered_z_prism(20.0, 7.8, 1.65, ch_xy=1.2, ch_top=0.45).translate([bx_c, by_c, t - 0.25]))
        for dx_b in (-5.0, +5.0):
            px_b = bx_c + dx_b
            adds.append(mf.Manifold.cylinder(4.0, 2.35, 2.05, 20).translate([px_b, by_c, t + 1.05]))
            adds.append(mf.Manifold.cylinder(0.68, 2.05, 2.55, 20).translate([px_b, by_c, t + 4.90]))
            adds.append(mf.Manifold.cylinder(0.68, 2.55, 2.15, 20).translate([px_b, by_c, t + 5.52]))
        adds.append(chamfered_z_prism(9.0, 3.0, 2.4, ch_xy=0.5, ch_top=0.80).translate([bx_c, by_c, t + 1.05]))

    for sx in (-1.0, +1.0):
        adds.append(chamfered_z_prism(14.5, 3.8, 2.2, ch_xy=0.7, ch_top=0.65).translate([sx * 38.5, y_front + 2.4, t - 0.25]))
        adds.append(chamfered_z_prism(5.6, 14.5, 2.8, ch_xy=0.8, ch_top=0.70).translate([sx * (x_s - 3.8), -45.0, t - 0.25]))

    deck = batch_union([deck, *adds])

    cuts: List[mf.Manifold] = []
    # Fix #3: Deep Recessed Front I-Beam Web Shadow Pockets (`39 deg` sloped ceiling -> 0.0% ov52!)
    web_d = 1.25
    web_drop = web_d * 1.25
    web_yz = ensure_ccw([
        (y_front - 0.8, 3.2),
        (y_front + web_d, 3.2),
        (y_front + web_d, 8.6 - web_drop),
        (y_front, 8.6),
        (y_front - 0.8, 8.6),
    ])
    for wx0, wx1 in ((-64.5, -52.5), (-46.5, -37.0), (-26.0, -3.2), (+3.2, +26.0), (+37.0, +46.5), (+52.5, +64.5)):
        cuts.append(extrude_yz_profile(web_yz, wx0, wx1))

    vp = [(-0.46, 0.25), (0.0, -0.66), (0.46, 0.25)]
    vp_fine = [(-0.32, 0.18), (0.0, -0.44), (0.32, 0.18)]

    cuts.append(extrude_yz_profile(vp, -x_s - 2.0, +x_s + 2.0).translate([0.0, -17.0, t]))
    cuts.append(extrude_yz_profile(vp, -x_s - 2.0, +x_s + 2.0).translate([0.0, -73.4, t]))
    cuts.append(extrude_xz_profile(vp, y_front - 2.0, y_back + 2.0).translate([-70.0, 0.0, t]))
    cuts.append(extrude_xz_profile(vp, y_front - 2.0, y_back + 2.0).translate([+70.0, 0.0, t]))
    cuts.append(extrude_yz_profile(vp, -70.0, +70.0).translate([0.0, -45.2, t]))
    for gx in (-35.0, 0.0, +35.0):
        cuts.append(extrude_xz_profile(vp, -73.4, -17.0).translate([float(gx), 0.0, t]))

    for x_tr in np.arange(-44.0, +44.1, 4.2):
        cuts.append(extrude_xz_profile(vp_fine, -81.4, -75.0).translate([float(x_tr), 0.0, t]))
    for x_tr in np.arange(-60.0, +60.1, 4.2):
        cuts.append(extrude_xz_profile(vp_fine, -15.4, -10.6).translate([float(x_tr), 0.0, t]))

    for px0, px1 in ((-70.0, -35.0), (-35.0, 0.0), (0.0, +35.0), (+35.0, +70.0)):
        for py0, py1 in ((-73.4, -45.2), (-45.2, -17.0)):
            for bx in (px0 + 3.2, px1 - 3.2):
                for by in (py0 + 3.2, py1 - 3.2):
                    cuts.append(chamfered_z_prism(2.1, 2.1, 1.0, ch_xy=0.55).translate([bx, by, t - 0.62]))

    grate_vp = [(-0.55, 0.22), (0.0, -0.78), (0.55, 0.22)]
    for gcx, gcy, gw, gd, n_sl in (
        (+23.0, -25.0, 17.5, 8.2, 6),
        (+53.0, -33.0, 15.0, 7.6, 5),
        (+51.0, -59.0, 14.0, 7.2, 5),
    ):
        for dy_g in np.linspace(-gd * 0.40, gd * 0.40, n_sl):
            cuts.append(extrude_yz_profile(grate_vp, gcx - gw * 0.46, gcx + gw * 0.46).translate([0.0, gcy + float(dy_g), t]))
        cuts.append(extrude_yz_profile(vp, gcx - gw * 0.52, gcx + gw * 0.52).translate([0.0, gcy - gd * 0.54, t]))
        cuts.append(extrude_yz_profile(vp, gcx - gw * 0.52, gcx + gw * 0.52).translate([0.0, gcy + gd * 0.54, t]))
        cuts.append(extrude_xz_profile(vp, gcy - gd * 0.54, gcy + gd * 0.54).translate([gcx - gw * 0.52, 0.0, t]))
        cuts.append(extrude_xz_profile(vp, gcy - gd * 0.54, gcy + gd * 0.54).translate([gcx + gw * 0.52, 0.0, t]))

    hx0, hx1, hy0, hy1 = -26.5, -9.5, -66.5, -51.5
    cuts.append(extrude_yz_profile(vp, hx0, hx1).translate([0.0, hy0, t]))
    cuts.append(extrude_yz_profile(vp, hx0, hx1).translate([0.0, hy1, t]))
    cuts.append(extrude_xz_profile(vp, hy0, hy1).translate([hx0, 0.0, t]))
    cuts.append(extrude_xz_profile(vp, hy0, hy1).translate([hx1, 0.0, t]))
    cuts.append(extrude_yz_profile(vp_fine, hx0 + 2.0, hx1 - 2.0).translate([0.0, hy0 + 2.0, t]))
    cuts.append(extrude_yz_profile(vp_fine, hx0 + 2.0, hx1 - 2.0).translate([0.0, hy1 - 2.0, t]))
    cuts.append(extrude_xz_profile(vp_fine, hy0 + 2.0, hy1 - 2.0).translate([hx0 + 2.0, 0.0, t]))
    cuts.append(extrude_xz_profile(vp_fine, hy0 + 2.0, hy1 - 2.0).translate([hx1 - 2.0, 0.0, t]))
    cuts.append(box_xyz(-20.5, -15.5, -60.2, -57.8, t - 0.65, t + 1.0))

    # Clean Tight Corner Tower Wraps ONLY (ZERO hinge cutout holes!)
    for sx in (-1.0, +1.0):
        cuts.append(chamfered_z_prism(17.8, 17.8, t + 12.0, ch_xy=2.6).translate([sx * COL_X, COL_Y_FRONT, -1.0]))
        cuts.append(chamfered_z_prism(17.8, 17.8, t + 12.0, ch_xy=2.6).translate([sx * COL_X, COL_Y_BACK, -1.0]))

    for cx0, cx1, cy0, cy1 in crane_chases_world:
        cuts.append(box_xyz(cx0, cx1, cy0, cy1, -1.0, t + 10.0))

    sock_wall = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.6, base_wid_mm=2.2, top_len_mm=6.2, top_wid_mm=1.1,
        height_mm=3.0, clearance_mm=0.48, lead_in_mm=0.40, extra_top_mm=0.55,
    )
    cuts.append(sock_wall.translate([-50.0, V_BOSS, 0.0]))
    cuts.append(sock_wall.translate([+50.0, V_BOSS, 0.0]))
    x_lw_b = -(HW_CORE - V_EXT_CORE) - V_BOSS
    x_rw_b = +(HW_CORE - V_EXT_CORE) + V_BOSS
    y_w_b = V_EXT_CORE - 61.0
    cuts.append(sock_wall.rotate([0.0, 0.0, +90.0]).translate([x_lw_b, y_w_b, 0.0]))
    cuts.append(sock_wall.rotate([0.0, 0.0, -90.0]).translate([x_rw_b, y_w_b, 0.0]))

    sock_pier = build_drop_lock_v2_socket_cutter(
        base_len_mm=8.8, base_wid_mm=4.6, top_len_mm=6.6, top_wid_mm=3.7,
        height_mm=3.0, clearance_mm=0.50, lead_in_mm=0.42, extra_top_mm=0.65,
    ).rotate([0.0, 0.0, 90.0])
    for px in PIER_XS:
        for py_t in (PIER_Y_FRONT + 9.5, PIER_Y_FRONT + 33.5):
            cuts.append(sock_pier.translate([px - 3.75, py_t, 0.0]))

    cuts.append(
        build_finger_lift_cove_cutter(width_mm=26.0, depth_y_mm=5.0, height_z_mm=4.2)
        .rotate([0.0, 0.0, 180.0])
        .translate([0.0, y_front, 0.0])
    )

    deck = keep_main_island(clamp_z0_flat(batch_diff(deck, cuts)))
    deck = keep_main_island(clamp_z0_flat(ensure_shield_upright(deck, 0.0, -45.2, 26.0, 0.92)))
    return deck


# ==============================================================================
# Main Expo-12 Contract Builder (Cycle 5: Pre-Ship Micro-Polish!)
# ==============================================================================
def build_expo_kit(cycle_id: str = "c5") -> Dict[str, Any]:
    knuckle_wall_mm, _, cone_deg = compute_hinge_knuckle_wall_mm(
        R_SHAFT, 0.0, R_PIN_BASE, R_PIN_TIP, CONE_H, RADIAL_CLR,
    )
    u_d0 = DOOR_U_CENTER - DOOR_W * 0.5
    u_d1 = DOOR_U_CENTER + DOOR_W * 0.5
    door_cut_loc = box_xyz(u_d0, u_d1, V_INT_CORE - 4.0, V_EXT_CORE + 0.02, DOOR_Z0, DOOR_Z0 + DOOR_H)
    door_cut_ext_lo = box_xyz(u_d0, u_d1, V_EXT_CORE - 0.1, V_EXT_CORE + 4.0, DOOR_Z0, DOOR_Z0 + DOOR_H - 1.55)

    # 1. Build razor-crisp parametric Center, Left Wing, and Right Wing panels
    raw_center = _build_raw_center_wall()
    raw_left_loc = _build_raw_wing_local("left")
    raw_right_loc = _build_raw_wing_local("right")

    # 2. Fix #1: Disciplined ZERO-NOISE BattleForge Pass on Lower Armored Plates ONLY (protects ALL
    #    corrugated steel ribs, bolt rails, door frames & rabbet shrouds from Voronoi blobbing!),
    #    FOLLOWED by Razor-Sharp Planar/Faceted Boolean Impact Craters & Strafing Bursts slicing
    #    cleanly across the pristine vertical corrugated steel ribs!
    raw_center, _ = run_battleforge_panel(
        raw_center,
        preset=BATTLE_PRESET,
        intensity=0.75,
        exclude_boxes=(
            (-HW_CORE - 2.0, -HW_CORE + 20.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (HW_CORE - 20.0, HW_CORE + 2.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (-HW_CORE, +HW_CORE, -8.0, 8.0, BELT_Z0 - 1.0, WALL_H + 4.0),  # Keep upper corrugated steel 100% crisp!
            (-6.0, +6.0, 0.0, 8.0, 0.0, WALL_H + 2.0),
            (-47.0, -37.0, 0.0, 8.0, 0.0, WALL_H + 2.0),
            (+37.0, +47.0, 0.0, 8.0, 0.0, WALL_H + 2.0),
        ),
        y_ext_limit=V_INT_RELIEF + 0.02,
        y_int_limit=V_EXT_MAX - 0.02,
        edge_chip_depth_mm=0.65,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.90,
        target_tris=115_000,
        seed=6600,
    )
    center_scars = [
        # Crisp planar-faceted shell impact craters & strafing bursts cleanly slicing rear & interior corrugated ribs!
        _build_faceted_shell_crater_y(-60.0, V_EXT_CORE + 1.15, 38.5, 5.2, 2.05, +1.0, n_cracks=3, crack_len_mm=11.0, seed=6511),
        _build_faceted_shell_crater_y(+58.0, V_EXT_CORE + 1.50, 79.0, 5.0, 2.15, +1.0, n_cracks=3, crack_len_mm=10.5, seed=6512),
        _build_faceted_shell_crater_y(-22.0, V_EXT_CORE + 1.50, 77.0, 4.6, 2.00, +1.0, n_cracks=2, crack_len_mm=9.5, seed=6513),
        _build_faceted_strafing_burst_y((+14.0, 87.0), (+31.0, 73.0), V_EXT_CORE + 1.50, +1.0, count=4, radius_mm=2.0, depth_mm=1.60, seed=6514),
        _build_clean_armor_chip_cutter(+61.0, V_EXT_CORE + 1.15, 22.0, 6.2, 4.4, 1.55, +1.0, -22.0),
        # Interior upper corrugated parapet crisp faceted impacts (visible in Hero 3/4!)
        _build_faceted_shell_crater_y(-30.0, V_INT_CORE - 1.02, 83.5, 4.6, 1.75, -1.0, n_cracks=2, crack_len_mm=9.5, seed=6515),
        _build_faceted_shell_crater_y(+50.0, V_INT_CORE - 1.02, 82.0, 4.2, 1.65, -1.0, n_cracks=2, crack_len_mm=8.5, seed=6516),
    ]
    raw_center = batch_diff(
        raw_center ^ box_xyz(-HW_CORE - 1.0, +HW_CORE + 1.0, V_INT_RELIEF + 0.02, V_EXT_MAX - 0.02, 0.0, WALL_H + 1.0),
        center_scars,
    )

    raw_left_loc, _ = run_battleforge_panel(
        raw_left_loc,
        preset=BATTLE_PRESET,
        intensity=0.75,
        exclude_boxes=(
            (-2.0, 29.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (76.5, WING_LEN + 4.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (u_d0 - 6.8, u_d1 + 6.8, -8.0, 8.0, 0.0, 46.0),
            (0.0, WING_LEN, -8.0, 8.0, BELT_Z0 - 1.0, WALL_H + 4.0),  # Keep upper corrugated steel 100% crisp!
        ),
        y_ext_limit=V_INT_RELIEF + 0.02,
        y_int_limit=V_EXT_MAX - 0.02,
        edge_chip_depth_mm=0.65,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.90,
        target_tris=95_000,
        seed=6630,
    )
    left_scars = [
        # Razor-sharp planar-faceted shell crater & autocannon burst cleanly crossing the upper corrugated ribs (Panel 6 Macro!)
        _build_faceted_shell_crater_y(54.0, V_EXT_CORE + 1.55, 77.5, 5.2, 2.20, +1.0, n_cracks=3, crack_len_mm=10.5, seed=6531),
        _build_faceted_strafing_burst_y((44.0, 69.0), (63.5, 86.5), V_EXT_CORE + 1.55, +1.0, count=3, radius_mm=1.95, depth_mm=1.60, seed=6532),
        # Concept-matched crisp faceted shrapnel impact on lower armor plates flanking the roll-up door!
        _build_faceted_shell_crater_y(73.2, V_EXT_CORE + 1.15, 25.5, 4.4, 1.85, +1.0, n_cracks=3, crack_len_mm=9.5, seed=6533),
        _build_clean_armor_chip_cutter(32.2, V_EXT_CORE + 1.15, 40.5, 4.8, 3.6, 1.45, +1.0, +24.0),
    ]
    raw_left_loc = batch_diff(
        raw_left_loc ^ box_xyz(-1.0, WING_LEN + 1.0, V_INT_RELIEF + 0.02, V_EXT_MAX - 0.02, 0.0, WALL_H + 1.2),
        [door_cut_loc, door_cut_ext_lo, *left_scars],
    )

    raw_right_loc, _ = run_battleforge_panel(
        raw_right_loc,
        preset=BATTLE_PRESET,
        intensity=0.75,
        exclude_boxes=(
            (-2.0, 29.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (76.5, WING_LEN + 4.0, -8.0, 8.0, 0.0, WALL_H + 4.0),
            (u_d0 - 6.8, u_d1 + 6.8, -8.0, 8.0, 0.0, 46.0),
            (0.0, WING_LEN, -8.0, 8.0, BELT_Z0 - 1.0, WALL_H + 4.0),
        ),
        y_ext_limit=V_INT_RELIEF + 0.02,
        y_int_limit=V_EXT_MAX - 0.02,
        edge_chip_depth_mm=0.65,
        surface_relief_mm=0.0,
        sculpt_edge_mm=0.90,
        target_tris=95_000,
        seed=6650,
    )
    right_scars = [
        _build_faceted_shell_crater_y(52.0, V_INT_CORE - 1.02, 83.5, 4.6, 1.75, -1.0, n_cracks=2, crack_len_mm=9.5, seed=6551),
        _build_faceted_shell_crater_y(53.5, V_EXT_CORE + 1.55, 78.0, 5.0, 2.15, +1.0, n_cracks=3, crack_len_mm=10.0, seed=6552),
        _build_faceted_shell_crater_y(73.2, V_EXT_CORE + 1.15, 27.0, 4.4, 1.85, +1.0, n_cracks=2, crack_len_mm=9.0, seed=6553),
    ]
    raw_right_loc = batch_diff(
        raw_right_loc ^ box_xyz(-1.0, WING_LEN + 1.0, V_INT_RELIEF + 0.02, V_EXT_MAX - 0.02, 0.0, WALL_H + 1.2),
        [door_cut_loc, door_cut_ext_lo, *right_scars],
    )

    # 3. Attach Pristine Mechanical Drop-Lock v2 Corbel Piers, Pulley/Hook Crane Jibs & Front Haunches!
    raw_center = batch_union([
        raw_center,
        build_corbel_with_boss(-58.0, -42.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, -50.0, V_BOSS, boss_len=8.6, boss_wid=2.2),
        build_corbel_with_boss(+42.0, +58.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, +50.0, V_BOSS, boss_len=8.6, boss_wid=2.2),
        _build_interior_crane_bracket_y(-43.0, V_INT_CORE, z_top=99.6, outward_sign=-1.0, proj_mm=6.8),
        _build_interior_crane_bracket_y(+40.0, V_INT_CORE, z_top=99.6, outward_sign=-1.0, proj_mm=6.8),
    ])

    def _front_corner_haunch(u0: float, u1: float) -> mf.Manifold:
        y_t = -9.6
        proj = abs(y_t - V_INT_CORE)
        drop = proj * 1.28
        yz = [
            (y_t, CORBEL_TOP_Z - 2.6), (V_INT_CORE, CORBEL_TOP_Z - 2.6 - drop),
            (V_INT_CORE + 1.6, CORBEL_TOP_Z - 2.6 - drop), (V_INT_CORE + 1.6, CORBEL_TOP_Z), (y_t, CORBEL_TOP_Z),
        ]
        haunch = extrude_yz_profile(yz, u0, u1)
        plate = beveled_y_plate(u0 + 0.5, u1 - 0.5, CORBEL_TOP_Z - 11.5, CORBEL_TOP_Z - 0.4, V_INT_CORE, proud_mm=1.05, outward_sign=-1.0, anchor_mm=1.2)
        return batch_union([haunch, plate])

    raw_left_loc = batch_union([
        raw_left_loc,
        build_corbel_with_boss(53.0, 69.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, 61.0, V_BOSS, boss_len=8.6, boss_wid=2.2),
        _front_corner_haunch(77.0, 85.5),
        _build_interior_crane_bracket_y(54.0, V_INT_CORE, z_top=99.6, outward_sign=-1.0, proj_mm=6.8),
    ])
    raw_right_loc = batch_union([
        raw_right_loc,
        build_corbel_with_boss(53.0, 69.0, V_INT_CORE, V_CORBEL_TIP, CORBEL_TOP_Z, 61.0, V_BOSS, boss_len=8.6, boss_wid=2.2),
        _front_corner_haunch(77.0, 85.5),
        _build_interior_crane_bracket_y(34.0, V_INT_CORE, z_top=99.6, outward_sign=-1.0, proj_mm=6.8),
        _build_interior_crane_bracket_y(67.0, V_INT_CORE, z_top=99.6, outward_sign=-1.0, proj_mm=6.8),
    ])

    # 4. Transform Wings into 90-deg Deployed U-Bay & Attach 4 100% MONOLITHIC Deep-Flared Corner Towers!
    def _left_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.mirror([1.0, 0.0, 0.0]).rotate([0.0, 0.0, +90.0]).translate([-(HW_CORE - V_EXT_CORE), V_EXT_CORE, 0.0])

    def _right_to_world(m: mf.Manifold) -> mf.Manifold:
        return m.rotate([0.0, 0.0, -90.0]).translate([+(HW_CORE - V_EXT_CORE), V_EXT_CORE, 0.0])

    raw_left = _left_to_world(raw_left_loc)
    raw_right = _right_to_world(raw_right_loc)

    col_BL = _build_container_corner_column(-COL_X, COL_Y_BACK, COL_H, ext_signs=(-1.0, +1.0), add_foot_scar=False)
    col_BR = _build_container_corner_column(+COL_X, COL_Y_BACK, COL_H, ext_signs=(+1.0, +1.0), add_foot_scar=False)
    col_FL = _build_container_corner_column(-COL_X, COL_Y_FRONT, COL_H, ext_signs=(-1.0, -1.0), add_foot_scar=True)
    col_FR = _build_container_corner_column(+COL_X, COL_Y_FRONT, COL_H, ext_signs=(+1.0, -1.0), add_foot_scar=True)

    raw_left = batch_union([raw_left, col_FL])
    raw_right = batch_union([raw_right, col_FR])

    # 5. Fix #2 & #4: TIGHTENED STEPPED-OVERLAP LABYRINTH SEAMS + DEEPER SHROUDED UNDER-DECK HINGES!
    #    - Left Wing full-height capped splice pilaster ends at `u = 26.6 -> world y = 3.6 - 26.6 = -23.0`!
    #      The ENTIRE splice pilaster + top cap block stays 100% solid on `left_stub_shroud` (`y = -23.05..-20.1`),
    #      while Moving Left Wing emerges cleanly from behind the pilaster's front bevel at `y = -23.29`
    #      (`0.24 mm` hairline shadow reveal — ZERO split across pilaster faces or top parapet rail!!).
    #    - Right Wing rear stepped shroud ends cleanly at `y = -15.20` right behind monolithic `col_BR`
    #      with a `0.24 mm` hairline shadow reveal!
    y_shroud_L_end = -23.05
    y_shroud_R_end = -15.20
    x_rab_wall = HW_CORE - 0.45  # 92.05 mm

    left_stub_body = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0)
    left_stub_shroud = raw_left ^ box_xyz(-102.0, -(x_rab_wall + 0.15), y_shroud_L_end, Y_SEAM_L + 1.0, 0.0, COL_H + 2.0)
    left_stub = batch_union([left_stub_body, left_stub_shroud])

    left_mov_raw = clip_halfplane_2d(raw_left, 0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0)
    left_mov_rab_cut = box_xyz(-102.0, -(x_rab_wall - 0.35), y_shroud_L_end - 0.24, Y_SEAM_L + 1.0, -1.0, COL_H + 2.0)
    raw_left_moving = left_mov_raw - left_mov_rab_cut

    right_stub_body = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0)
    right_stub_shroud = raw_right ^ box_xyz(+(x_rab_wall + 0.15), +102.0, y_shroud_R_end, Y_SEAM_R + 1.0, 0.0, COL_H + 2.0)
    right_stub = batch_union([right_stub_body, right_stub_shroud])

    right_mov_raw = clip_halfplane_2d(raw_right, 0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0)
    right_mov_rab_cut = box_xyz(+(x_rab_wall - 0.35), +102.0, y_shroud_R_end - 0.24, Y_SEAM_R + 1.0, -1.0, COL_H + 2.0)
    raw_right_moving = right_mov_raw - right_mov_rab_cut

    # Fix #4: Deeper Recessed Corner Conduit Shroud cradling `H_L` inside the Left Stub (`Z <= HINGE_H + 1.2`)
    # so Panel 4 (Folded Flat) shields the 1.542 mm knuckle stack tightly inside the corner pocket!
    shroud_L_back = box_xyz(-88.0, -79.2, Y_SEAM_L + SEAM_G, -8.0, 0.0, HINGE_H + 1.2)
    shroud_L_cradle = (
        mf.Manifold.cylinder(HINGE_H + 1.2, R_BORE_CLR + 1.7, R_BORE_CLR + 1.7, 32).translate([HX_L, HY_L, 0.0])
        ^ box_xyz(-90.0, HX_L + 2.2, Y_SEAM_L + SEAM_G, HY_L + 8.0, 0.0, HINGE_H + 1.2)
    )
    raw_center_all = batch_union([raw_center, left_stub, right_stub, col_BL, col_BR, shroud_L_back, shroud_L_cradle])

    # Bore under-deck interior hinge sleeves ONLY below `Z = HINGE_H + 1.6 = 62.8 mm`!
    cyl_L = mf.Manifold.cylinder(HINGE_H + 3.6, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_L, HY_L, -2.0])
    cyl_R = mf.Manifold.cylinder(HINGE_H + 3.6, R_BORE_CLR, R_BORE_CLR, 36).translate([HX_R, HY_R, -2.0])
    raw_center_cut = batch_diff(raw_center_all, [cyl_L, cyl_R])
    raw_left_moving = raw_left_moving - cyl_L
    raw_right_moving = raw_right_moving - cyl_R

    # Build BOTH Deeper-Recessed 5-Knuckle Under-Deck Hidden Interior PIP Hinges (`knuckle_wall = 1.542 mm`)!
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
        even_arm_angle_deg=+145.0,
        even_arm_len_mm=10.2,
        even_arm_half_w_mm=3.5,
        even_clip_planes=[(0.0, Y_SEAM_L + SEAM_G, 0.0, +1.0), (-HW_CORE + 1.8, 0.0, +1.0, 0.0)],
        odd_arm_angle_deg=-145.0,
        odd_arm_len_mm=10.2,
        odd_arm_half_w_mm=3.5,
        odd_clip_planes=[(0.0, Y_SEAM_L - SEAM_G, 0.0, -1.0), (-HW_CORE + 1.8, 0.0, +1.0, 0.0)],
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
        even_arm_angle_deg=+90.0,
        even_arm_len_mm=11.0,
        even_arm_half_w_mm=3.5,
        even_clip_planes=[(0.0, Y_SEAM_R + SEAM_G, 0.0, +1.0), (0.0, V_EXT_CORE - 1.8, 0.0, -1.0), (HW_CORE - 1.8, 0.0, -1.0, 0.0)],
        odd_arm_angle_deg=-38.0,
        odd_arm_len_mm=11.6,
        odd_arm_half_w_mm=3.6,
        odd_clip_planes=[(0.0, Y_SEAM_R - SEAM_G, 0.0, -1.0), (HW_CORE - 1.8, 0.0, -1.0, 0.0)],
        style="industrial",
        top_cap=True,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center_cut, hLc, hRc])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left_moving, hLw])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right_moving, hRw])))
    walls_pip = clean_nonempty_islands(batch_union([left_wing, center_wall, right_wing]))

    # 6. Build Deep-Web Solid-Corner Drop-Lock v2 Rooftop Cargo Loading Deck (`Z = 63.20 -> 75.00 mm`)!
    x_wall_in = HW_CORE - V_EXT_CORE
    crane_chases: List[Tuple[float, float, float, float]] = [
        (-43.0 - 6.9, -43.0 + 6.9, -11.9, -4.0),
        (+40.0 - 6.9, +40.0 + 6.9, -11.9, -4.0),
        (-x_wall_in + 4.0, -x_wall_in + 11.9, -50.4 - 6.9, -50.4 + 6.9),
        (+x_wall_in - 11.9, +x_wall_in - 4.0, -30.4 - 6.9, -30.4 + 6.9),
        (+x_wall_in - 11.9, +x_wall_in - 4.0, -63.4 - 6.9, -63.4 + 6.9),
    ]
    deck = _build_cargo_loading_deck(crane_chases)

    # 7. Build 2x Print-Flat 11-Slat Armored Roll-Up Cargo Blast-Door Shutters!
    sh_flat, sh_up = _build_rollup_cargo_shutter(
        opening_w=DOOR_W, opening_h=DOOR_H, plug_depth=4.8, clearance_mm=0.42, n_slats=11,
    )
    sh_loc_seat = sh_up.rotate([0.0, 0.0, 180.0]).translate([DOOR_U_CENTER, V_EXT_CORE - 1.35, DOOR_Z0 + 0.42])
    sh_L_seat = _left_to_world(sh_loc_seat)
    sh_R_seat = _right_to_world(sh_loc_seat)

    # 8. Build 2x High-Detail Heavy H-Column Front Loading-Dock Support Pillars!
    pier_flat, pier_up = _build_loading_dock_pier_bent()
    pier_L_seat = pier_up.translate([PIER_XS[0], 0.0, 0.0])
    pier_R_seat = pier_up.translate([PIER_XS[1], 0.0, 0.0])

    # 9. Exact Kinematic Verification Gates:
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
    ext_pass, max_ext_clash, ext_sweep = verify_vertical_extraction_sweep(deck_seated, walls_pip, max_dz_mm=168.0)

    sh_clash = sum(
        0.0 if (sm ^ walls_pip).is_empty() else abs(float((sm ^ walls_pip).volume()))
        for sm in (sh_L_seat, sh_R_seat)
    )
    pier_clash = sum(
        (0.0 if (pm ^ walls_pip).is_empty() else abs(float((pm ^ walls_pip).volume())))
        + (0.0 if (pm ^ deck_seated).is_empty() else abs(float((pm ^ deck_seated).volume())))
        for pm in (pier_L_seat, pier_R_seat)
    )
    total_snap_clash = sh_clash + pier_clash

    folded_m = batch_union([
        rotate_around_z(left_wing, HX_L, HY_L, +90.0),
        center_wall,
        rotate_around_z(right_wing, HX_R, HY_R, -90.0),
    ])
    fbb = folded_m.bounding_box()
    folded_thick = round(float(fbb[4] - fbb[1]), 2)

    showcase_m = batch_union([walls_pip, deck_seated, pier_L_seat, pier_R_seat, sh_L_seat, sh_R_seat])
    open_shutters_m = batch_union([
        walls_pip,
        deck_seated,
        pier_L_seat,
        pier_R_seat,
        sh_flat.translate([-22.0, -118.0, 0.0]),
        sh_flat.translate([+22.0, -118.0, 0.0]),
    ])

    return {
        "kit_id": KIT_ID,
        "slug": SLUG,
        "title": TITLE,
        "genre": GENRE,
        "color": COLOR_HEX,
        "expected_balcony_z_mm": 76.2,
        "hero_azim_deg": -40.0,
        "rear_azim_deg": 140.0,
        "front_azim_deg": -76.0,
        "showcase_m": showcase_m,
        "open_shutters_m": open_shutters_m,
        "folded_m": folded_m,
        "indiv_parts": {
            "e06_hinged_walls": walls_pip,
            "e06_cargo_deck": deck,
            "e06_pier_left": pier_flat,
            "e06_pier_right": pier_flat,
            "e06_shutter_left": sh_flat,
            "e06_shutter_right": sh_flat,
        },
        "pip_keys": ("e06_hinged_walls",),
        "floor_keys": ("e06_cargo_deck",),
        "shutter_keys": ("e06_shutter_left", "e06_shutter_right"),
        "kinematics": {
            "max_fold_clash_mm3": max_fold_clash,
            "fold_sweep": fold_sweep,
            "folded_thickness_mm": folded_thick,
            "ext_pass": ext_pass,
            "max_ext_clash_mm3": max_ext_clash,
            "ext_sweep_sample": {k: ext_sweep[k] for k in list(ext_sweep)[:8]},
            "shutter_clash_mm3": round(total_snap_clash, 6),
            "pier_clash_mm3": round(pier_clash, 6),
            "knuckle_wall_mm": knuckle_wall_mm,
            "hinge_cone_deg": cone_deg,
        },
    }
