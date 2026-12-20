#!/usr/bin/env python3
"""
V12 CLOCKWORK MASTERWORK LAB — ROUND 1 (`_R1.stl`, NEXT-GEN HAUTE HOROLOGY & KINETIC CAD!)
===========================================================================================
Pushes mechanical clockwork 10x beyond V11 using `clockwork_horology_lib.py` (ALL 18 Golden Laws):
  - V12_01 (CK-1): Grand Breguet Skeletonized Tourbillon & Asymmetric Swiss Bridges (ZERO V-chevrons!)
  - V12_02 (CK-2): WORKING TRIPLE-RING PRINT-IN-PLACE HOROLOGICAL CRYPTEX (`isl=4/4`, 3 independent spinning dials!)
  - V12_03 (CK-3): Swiss Lever Escapement, Open-Heart Coiled Mainspring Barrel & Glashütte Swan-Neck Regulator!
  - V12_04 (CK-4): Prague Orloj Astronomical Cathedral Clock (Off-center Eccentric Zodiac Ecliptic + Turret Gears!)
  - V12_05 (CK-5): TRUE 3D Vertical Worm-Drive & Conical Bevel-Gear Mechanical Transmission (ZERO flat-wrap gears!)
  - V12_06 (CK-6): Open-Heart Haute Horology 3-Tier Coaxial Skeletonized Chronograph (Recessed Sub-Dials + Bridges!)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import clockwork_horology_lib as ck
import filigree_primitives_lib as fp
import path_config
import steampunk_clockwork_lib as sp

TILE_W = ck.TILE_W
TILE_H = ck.TILE_H
SHAFT_H = ck.SHAFT_H
XC = ck.XC


# ==============================================================================
# V12_01 R1 (CK-1): GRAND BREGUET SKELETONIZED TOURBILLON & ASYMMETRIC BRIDGES!
# ==============================================================================
def build_v12_01_breguet_tourbillon_r1() -> mf.Manifold:
    """
    Replaces V11's straight symmetric V-chevrons & uniform gears with genuine Haute Horology:
      - Sweeping sculpted asymmetric mainplate piers (NOT boxy straight fence-posts!)
      - 4x gear scale contrast: Grand 24T curved-S-spoke coaxial barrel + proud 12T stacked pinion
        interlocking with mid 16T/14T curved-spoke wheels & top/bottom poised chronometer balance wheels!
      - 3 sweeping asymmetric pierced Swiss bridge plates (`make_asymmetric_skeleton_bridge_flat`) w/
        beveled kidney windows, recessed slotted screws, and stepped ruby chatons!
    """
    parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.40)
    bay_w = TILE_W / 3.0  # 53.333 mm

    for k in range(-1, 4):
        xl = k * bay_w
        xr = xl + bay_w
        xc = xl + 0.5 * bay_w

        # 1. Sweeping S-curved sculpted watchmaker mainplate framing pier along `xl` (zero rigid boxy rails!)
        ys = np.linspace(0.0, TILE_H, 48)
        xs_pier = xl + 2.35 * np.sin(2.0 * math.pi * (ys / TILE_H))
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_pier, ys]), half_w=3.20, height_z=4.85,
            profile_kind="molded_tracery", z_bot=-1.55, cap_round_ends=False, name="ck1_pier_b",
        ))
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_pier, ys]), half_w=1.65, height_z=6.20,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="ck1_pier_t",
        ))
        for y_sc in (26.0, 68.0, 103.0, 138.0, 180.0):
            x_sc = xl + 2.6 * math.sin(2.0 * math.pi * (y_sc / TILE_H))
            parts.append(ck.corbeled_chaton_boss_flat(x_sc, y_sc, r_base=2.25, r_top=1.80, z_bot=4.60, z_top=6.60, slotted_screw=True, jewel_dome=False, name="ck1_psc"))

        # 2. MASSIVE 3-TIER COAXIAL GEAR TRAIN (4x Scale Contrast — Grand 24T + Stacked 12T Pinion + Meshing Wheels!)
        y_m = 103.0
        ph_m = k * 0.30
        mod = 1.24
        # Center Hero: Grand 24T curved-S-spoke wheel (`z = -1.45..2.75`) + proud 12T coaxial pinion (`z = 2.2..5.0`)!
        parts.append(ck.make_coaxial_compound_gear_flat(
            xc, y_m, mod_main=mod, z_main=24, mod_pin=1.18, z_pin=12,
            z_bot=-1.45, z_mid=2.75, z_top=5.05, n_spokes=5, phase_rad=ph_m, jewel_top=True,
        ))
        # Meshing Upper-Right 14T & Lower-Left 14T curved-spoke wheels (`r_a*XC` stays cleanly inside piers!)
        ux, uy, uph = sp.meshing_gear_center(xc, y_m, mod, 24, 14, angle_deg=72.0, phase1_rad=ph_m)
        lx, ly, lph = sp.meshing_gear_center(xc, y_m, mod, 24, 14, angle_deg=252.0, phase1_rad=ph_m)
        for gx, gy, gph in [(ux, uy, uph), (lx, ly, lph)]:
            parts.append(ck.make_swiss_curved_spoke_gear_flat(
                gx, gy, module=mod, n_teeth=14, z_bot=-1.40, z_top=3.45,
                n_spokes=4, spoke_curve_rad=0.55, rim_width=2.05, hub_r=2.8, hub_z_extra=1.25,
                phase_rad=gph, chamfer=0.62, rim_step_extra=0.35,
            ))

        # Upper-Left & Lower-Right Poised Chronometer Balance Wheels (`12` timing screws + inner hairspring!)
        u2x, u2y = xc - 4.5 * XC, 162.0
        l2x, l2y = xc + 4.5 * XC, 44.0
        parts.append(ck.make_balance_wheel_and_swan_neck_flat(u2x, u2y, r_bal=12.6, z_bot=-1.40, z_top=3.95, swan_side=+1.0))
        parts.append(ck.make_balance_wheel_and_swan_neck_flat(l2x, l2y, r_bal=12.6, z_bot=-1.40, z_top=3.95, swan_side=-1.0))

        # 3. THREE ASYMMETRIC SCULPTED SWISS SKELETONIZED WATCHMAKER BRIDGES (Pierced Kidneys, ZERO V-Chevrons!)
        #    Note: Every bridge runs cleanly from left pier (`xl`) to right pier (`xr`) at varied asymmetric heights!
        # Bridge 1 (Lower Asymmetric Barrel Bridge)
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 24.0], p_piv=[l2x, l2y], p1=[xr - 1.5, 58.0],
            ctrl0=[xl + 12.0, 26.0], ctrl1=[xr - 10.0, 56.0],
            half_w_ends=3.9, half_w_mid=5.1, z_bot=3.72, z_top=6.65, pierce_kidneys=True,
        ))
        # Bridge 2 (Grand Central Breguet Tourbillon S-Bridge sweeping diagonally across center coaxial hub!)
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 82.0], p_piv=[xc, y_m], p1=[xr - 1.5, 124.0],
            ctrl0=[xl + 14.0, 84.0], ctrl1=[xr - 14.0, 122.0],
            half_w_ends=4.3, half_w_mid=5.6, z_bot=4.62, z_top=7.15, pierce_kidneys=True,
        ))
        # Bridge 3 (Upper Asymmetric Observatory Balance Bridge)
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 146.0], p_piv=[u2x, u2y], p1=[xr - 1.5, 182.0],
            ctrl0=[xl + 10.0, 148.0], ctrl1=[xr - 12.0, 180.0],
            half_w_ends=3.9, half_w_mid=5.1, z_bot=3.72, z_top=6.65, pierce_kidneys=True,
        ))
        # Secondary asymmetric pinion-carrier cocks tying mid 14T escape wheels cleanly to piers!
        for px, py, x_an, y_an in [(ux, uy, xr - 1.0, 114.0), (lx, ly, xl + 1.0, 62.0)]:
            parts.append(ck.make_asymmetric_skeleton_bridge_flat(
                p0=[x_an, y_an], p_piv=[px, py], p1=[xc, y_m],
                ctrl0=[0.5 * (x_an + px), y_an + 8.0], ctrl1=[0.5 * (px + xc), py - 4.0],
                half_w_ends=2.6, half_w_mid=3.3, z_bot=3.62, z_top=5.95, pierce_kidneys=False,
            ))

    m_body = ck.wrap_full_depth(cp.batch_add(parts), r_zero=24.75, z_scale=1.00, max_edge=1.36)
    m_col = ck.make_breguet_coin_edge_collars("breguet_coin")
    return m_body + m_col


# ==============================================================================
# V12_02 R1 (CK-2): WORKING TRIPLE-RING PRINT-IN-PLACE HOROLOGICAL CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v12_02_triple_ring_cryptex_r1() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    TRUE MULTI-RING KINETIC CLOCKWORK MASTERPIECE (`isl = 4/4`, `pip_coll = 0.0000 mm³`, `OD <= 69.2 mm`!):
      - **3 STACKED INDEPENDENTLY ROTATING CAPTIVE PRINT-IN-PLACE BRASS COMPLICATION RINGS**
        at `Z = 95.0, 125.0, 155.0 mm` (`30.0 mm` pitch, explicit `0.48 mm` radial + `0.50 mm` axial air gap!):
        * Ring 1 (Lower Hours Gear-Crown, `Z=95`): 36-tooth external beveled watch-crown rim + 6 glowing stadium apertures!
        * Ring 2 (Center Minutes Vernier, `Z=125`): Dedicated land-band diamond knurling + twin 72-tick Vernier collars + 6 stadium apertures!
        * Ring 3 (Upper Seconds Gear-Crown, `Z=155`): 36-tooth external beveled watch-crown rim + 72-tick upper Vernier + 6 glowing stadium apertures!
      - Wide-throat inner stator ports behind ALL 3 rings -> zero oblique crescent slivers!
      - Upper & Lower open-heart skeletonized Swiss meridian cages cradling curved-S-spoke gears!
    """
    parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.10)
    bay_w = TILE_W / 3.0  # 53.333 mm

    # 1. UPPER (`y = 148..206`) & LOWER (`y = 0..58`) OPEN-HEART SKELETONIZED GEAR CAGES!
    for yb, yt in [(0.0, 58.0), (148.0, TILE_H)]:
        ym = 0.5 * (yb + yt)
        for k in range(-1, 4):
            xl = k * bay_w
            xc = xl + 0.5 * bay_w
            # Steep twin Swiss meridian arches framing a glowing curved-S-spoke gear in every upper/lower bay!
            parts.append(fp.sweep_openwork_bar(
                np.array([[xl, yb], [xl, yt]]), half_w=2.90, height_z=5.35,
                profile_kind="molded_tracery", z_bot=-1.55, cap_round_ends=False, name="crx_up",
            ))
            for dir_s in (-1.0, +1.0):
                us = np.linspace(0.0, 1.0, 28)
                yp = yb + us * (yt - yb)
                xp = xl + dir_s * (0.5 * bay_w) * us
                parts.append(fp.sweep_openwork_bar(
                    np.column_stack([xp, yp]), half_w=2.15, height_z=4.55,
                    profile_kind="molded_tracery", z_bot=-1.50, cap_round_ends=False, name="crx_diag",
                ))
            parts.append(ck.make_swiss_curved_spoke_gear_flat(
                xc, ym, module=1.18, n_teeth=18, z_bot=-1.45, z_top=3.85,
                n_spokes=5, spoke_curve_rad=0.58, rim_width=2.05, hub_r=3.0, hub_z_extra=1.35,
                phase_rad=k * 0.25, chamfer=0.58, rim_step_extra=0.35,
            ))
            parts.append(ck.corbeled_chaton_boss_flat(xc, ym, r_base=3.2, r_top=2.55, z_bot=3.5, z_top=5.65, jewel_dome=True, name="crx_j"))

    m_cages = ck.wrap_full_depth(cp.batch_add(parts), r_zero=24.80, z_scale=1.00, max_edge=1.45)

    def horiz_stadium(hsx: float, rend: float, narc: int = 12) -> list[tuple[float, float]]:
        pts = []
        for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, narc):
            pts.append((hsx + rend * math.cos(a), rend * math.sin(a)))
        for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, narc):
            pts.append((-hsx + rend * math.cos(a), rend * math.sin(a)))
        return pts

    # 2. TRIPLE-RACEWAY STATOR CORE (`Z = 75.5 .. 174.5 mm`, 3 identical 52-deg double-cone bearings at `Z=95, 125, 155`!)
    #    Check vertical stack clearances cleanly:
    #    - Ring centers: `z_c in (95.0, 125.0, 155.0)` (`dz = 30.0 mm`)
    #    - Each stator raceway spans `[z_c - 15.0, z_c + 15.0]` (`30.0 mm`):
    #      * Divider shoulder lip between rings: `z_c - 15.0 .. z_c - 12.2` (`R = 30.2 -> 32.0`)
    #      * Lower 52-deg bearing funnel: `z_c - 11.4` (`R = 32.0`) -> `z_c - 6.6` (`R = 28.0`)
    #      * Inner port throat waist: `z_c - 6.6 .. z_c + 2.2` (`R = 28.0`)
    #      * Upper 52-deg captive retention cone: `z_c + 2.2` (`R = 28.0`) -> `z_c + 6.4` (`R = 31.2`) -> `z_c + 8.0` (`R = 31.2`)
    #      * Upper funnel return: `z_c + 8.0` (`R = 31.2`) -> `z_c + 11.8` (`R = 28.0`) -> `z_c + 15.0` (`R = 30.2`)
    #    - Each rotor spans `[z_c - 7.8, z_c + 8.4]` (`16.2 mm` tall, leaving a crisp `13.8 mm` breathing/divider cadence OR wait:
    #      let's make each rotor `20.0 mm` tall (`z_c - 9.8 .. z_c + 10.2`), pitch `28.0 mm` (`Z = 97, 125, 153`) so the 3 stacked
    #      brass complication rings read as a TIGHT, UNMISTAKABLE TRIPLE-RING CRYPTEX BANK with `~1.8 mm` crisp shadow reveals!!)
    ring_zs = (97.0, 125.0, 153.0)
    stator_rz = [(23.2, 76.0), (28.0, 76.0), (30.5, 79.2), (30.5, 81.2), (28.0, 84.2)]
    for zi, zc in enumerate(ring_zs):
        stator_rz.extend([
            (31.8, zc - 9.8), (31.8, zc - 9.0),     # 52-deg lower bearing shelf (`R = 31.8`!)
            (27.8, zc - 4.0), (27.8, zc + 1.8),     # Inner viewing-port throat (`R = 27.8`!)
            (30.6, zc + 5.4), (30.6, zc + 7.2),     # 52-deg upper captive retention cone (`R = 30.6`!)
            (27.8, zc + 10.8),
        ])
    stator_rz.extend([(30.5, 168.8), (30.5, 170.8), (28.0, 174.0), (23.2, 174.0)])
    stator_core = staff_kit.revolve_rz(stator_rz, segs=192)

    # Wide-throat inner stator viewing windows behind ALL 3 rings (`0` oblique crescent slivers!)
    hp_st = horiz_stadium(hsx=3.5, rend=2.85, narc=12)
    st_cuts = []
    for zc in ring_zs:
        for k in range(6):
            a = k * 60.0 + 30.0
            st_cuts.append(cp.build_lofted_solid([
                np.array([[21.5, y, zc + z] for y, z in hp_st]),
                np.array([[31.8, y * 1.05, zc + z * 1.05] for y, z in hp_st]),
            ], cap_ends=True, name="crx_st_p").rotate([0, 0, a]))
    stator_core = stator_core - cp.batch_add(st_cuts)

    # 3. BUILD ALL 3 INDEPENDENT SPINNING CAPTIVE PIP COMPLICATION RINGS (`0.48 mm` radial + `0.50 mm` axial air gap!)
    #    Check vertical rotor bounds at `zc`:
    #      - Bottom sits at `zc - 8.4` (`R = 32.45`), clearing lower stator cone `(31.8, -9.0) -> (27.8, -4.0)` by `>= 0.55 mm` normal gap!
    #      - Inner bore sits at `R = 28.35` (`zc - 3.6 .. zc + 1.4`), clearing stator `(27.8)` by `0.55 mm` radial gap!
    #      - Upper inner bevel rises `(28.35, +1.4) -> (31.35, +5.2) -> (31.35, +7.6)` clearing upper stator `(30.6, +5.4..+7.2)` by `>= 0.70 mm`!
    #      - Top stops at `zc + 8.6` (`R = 32.2`), leaving `28.0 - 17.0 = 11.0 mm` (or `~2.2 mm` clear gap to next ring's bottom cone at `zc_next - 8.4 = zc + 19.6`, WAIT: `19.6 - 8.6 = 11.0 mm`!)
    #      - Let's make outer rotor facade span `zc - 9.2 .. zc + 9.2` (`18.4 mm` tall!) with `24.0 mm` ring pitch (`Z = 101, 125, 149`) OR `28.0 mm` pitch with taller outer skirt (`zc - 11.0 .. zc + 11.0` -> `6.0 mm` visible shadow channel + stator lip between rings -> ZERO ring-to-ring clash!). Let's verify `zc - 8.4 .. zc + 9.6` (`18.0 mm` tall) with `28.0 mm` pitch!
    rotors: list[mf.Manifold] = []
    hp_bz = horiz_stadium(hsx=3.0, rend=3.05, narc=12)
    hp_c = horiz_stadium(hsx=2.55, rend=2.15, narc=12)

    for ri, zc in enumerate(ring_zs):
        is_center = (ri == 1)
        rot_rz = [
            (32.55, zc - 8.2),
            (33.75, zc - 6.6), (33.75, zc - 4.4),   # Lower Vernier / Gear Band
            (33.20, zc - 4.0), (33.20, zc - 3.4),   # Turned lathe groove!
            (34.45, zc - 2.9), (34.45, zc + 2.9),   # Central Knurl / Gear Crown Band (`OD = 68.90 mm`!)
            (33.20, zc + 3.4), (33.20, zc + 4.0),   # Turned lathe groove!
            (33.75, zc + 4.4), (33.75, zc + 6.6),   # Upper Vernier / Gear Band
            (32.25, zc + 8.5), (31.40, zc + 8.5),   # Clears upper stator `(30.6)` by `0.80 mm`!
            (31.40, zc + 5.2),
            (28.40, zc + 1.4),                      # Clears inner stator `(27.8)` by `0.60 mm`!
            (28.40, zc - 3.4),
        ]
        r_base = staff_kit.revolve_rz(rot_rz, segs=192)
        r_cuts = []
        r_adds = [r_base]

        if is_center:
            # CENTER RING (Minutes): Tight CNC diamond knurl on central land band + 72-tick Vernier on BOTH flanking bands!
            kn_clip = staff_kit.cyl_tube(32.8, 36.0, zc - 2.95, zc + 2.95, segs=180)
            k_bars = []
            for dk in (+1.0, -1.0):
                for j in range(72):
                    ang = j * 5.0
                    if min(abs(((ang - (30.0 + 60.0 * p) + 180.0) % 360.0) - 180.0) for p in range(6)) < 13.5:
                        continue
                    k_bars.append(mf.Manifold.cube([1.2, 0.52, 8.6], center=True).rotate([dk * 45.0, 0, 0]).translate([34.60, 0, zc]).rotate([0, 0, ang]))
            r_cuts.append(cp.batch_add(k_bars) ^ kn_clip)
            for z_vc in (zc - 5.5, zc + 5.5):
                for j in range(72):
                    ang = j * 5.0
                    is_m = (j % 6 == 0)
                    r_cuts.append(mf.Manifold.cube([1.2, 0.50 if is_m else 0.34, 1.55 if is_m else 0.95], center=True).translate([33.95, 0, z_vc]).rotate([0, 0, ang]))
        else:
            # OUTER RINGS (Hours & Seconds): 36 Crisp Beveled External Watch-Crown Gear Teeth around central band + 72-tick Vernier!
            for j in range(36):
                ang = j * 10.0
                if min(abs(((ang - (30.0 + 60.0 * p) + 180.0) % 360.0) - 180.0) for p in range(6)) < 14.0:
                    continue
                # Crisp chamfered axial watch-crown gear tooth (`R = 33.4 -> 34.65 mm`, `52-deg` bottom bevel!)
                t_tooth = cp.build_lofted_solid([
                    np.array([[33.2, -1.25, zc - 3.6], [33.8, -1.25, zc - 3.6], [33.8, +1.25, zc - 3.6], [33.2, +1.25, zc - 3.6]]),
                    np.array([[33.2, -1.05, zc - 2.3], [34.60, -0.75, zc - 2.3], [34.60, +0.75, zc - 2.3], [33.2, +1.05, zc - 2.3]]),
                    np.array([[33.2, -1.05, zc + 2.3], [34.60, -0.75, zc + 2.3], [34.60, +0.75, zc + 2.3], [33.2, +1.05, zc + 2.3]]),
                    np.array([[33.2, -1.25, zc + 3.2], [33.8, -1.25, zc + 3.2], [33.8, +1.25, zc + 3.2], [33.2, +1.25, zc + 3.2]]),
                ], cap_ends=True, name="crx_gt")
                r_adds.append(t_tooth.rotate([0, 0, ang]))
            for z_vc in (zc - 5.5, zc + 5.5):
                for j in range(72):
                    ang = j * 5.0
                    is_m = (j % 6 == 0)
                    r_cuts.append(mf.Manifold.cube([1.2, 0.50 if is_m else 0.34, 1.50 if is_m else 0.90], center=True).translate([33.95, 0, z_vc]).rotate([0, 0, ang]))

        # 6 Aligned Glowing Horizontal Stadium Apertures on EVERY Ring (`rot_offset` slightly staggered visually? No, aligned at 30+60k!)
        for k in range(6):
            a = k * 60.0 + 30.0
            r_adds.append(cp.build_lofted_solid([
                np.array([[32.4, y * 1.04, zc + z * 1.04] for y, z in hp_bz]),
                np.array([[34.48, y, zc + z] for y, z in hp_bz]),
                np.array([[34.62, y * 0.90, zc + z * 0.90] for y, z in hp_bz]),
            ], cap_ends=True, name="crx_bz").rotate([0, 0, a]))
            r_cuts.append(cp.build_lofted_solid([
                np.array([[27.0, y, zc + z] for y, z in hp_c]),
                np.array([[36.4, y * 1.06, zc + z * 1.06] for y, z in hp_c]),
            ], cap_ends=True, name="crx_pc").rotate([0, 0, a]))

        rotors.append(cp.batch_add(r_adds) - cp.batch_add(r_cuts))

    m_col = ck.make_breguet_coin_edge_collars("breguet_coin")
    m_stator = m_cages + stator_core + m_col
    return m_stator, rotors


# ==============================================================================
# V12_03 R1 (CK-3): SWISS LEVER ESCAPEMENT, COILED MAINSPRING & SWAN-NECK!
# ==============================================================================
def build_v12_03_escapement_mainspring_r1() -> mf.Manifold:
    """
    Real Mechanical Watch Movement Complications Wrapped Cleanly Around EmberCore:
      - Lower (`y=46`): Open-Heart Coiled Archimedean Spiral Mainspring Barrel (`28T` + `2.35` bronze coils!)
      - Center (`y=108`): 15-Tooth Raked Swiss Club-Tooth Escape Wheel + Authentic T-Shaped Anchor Pallet Fork!
      - Upper (`y=166`): Poised Balance Wheel (`12` timing screws + hairspring) + Glashütte S-Curved Swan-Neck Regulator!
      - Sweeping asymmetric pierced watchmaker bridges & Breguet coin-edge end collars!
    """
    parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.30)
    bay_w = TILE_W / 3.0  # 53.333 mm

    for k in range(-1, 4):
        xl = k * bay_w
        xr = xl + bay_w
        xc = xl + 0.5 * bay_w

        # Sculpted horological column piers framing each movement bay
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=3.10, height_z=5.10,
            profile_kind="molded_tracery", z_bot=-1.55, cap_round_ends=False, name="esc_pier_b",
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=1.65, height_z=6.45,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="esc_pier_t",
        ))
        for ys_c in (24.0, 74.0, 132.0, 182.0):
            parts.append(ck.corbeled_chaton_boss_flat(xl, ys_c, r_base=2.2, r_top=1.75, z_bot=4.8, z_top=6.8, slotted_screw=True, jewel_dome=False, name="esc_psc"))

        # 1. LOWER HERO (`y = 46 mm`): Open-Heart Coiled Archimedean Spiral Mainspring Barrel!
        parts.append(ck.make_archimedean_mainspring_barrel_flat(
            xc, 46.0, r_barrel_out=17.2, n_teeth=28, n_turns=2.35, z_bot=-1.45, z_top=3.75, phase_rad=k * 0.4,
        ))
        # Ratchet Click Pawl engaging upper-left flank of Mainspring Barrel!
        pawl = sp.cubic_bezier_2d([xl + 2.0, 72.0], [xl + 10.0, 68.0], [xc - 11.5 * XC, 61.5], [xc - 9.0 * XC, 58.0], n=16)
        parts.append(fp.sweep_openwork_bar(pawl, half_w=1.85, height_z=4.95, profile_kind="molded_tracery", z_bot=1.8, cap_round_ends=True, name="click_pawl"))
        parts.append(ck.corbeled_chaton_boss_flat(xl + 5.5, 69.5, r_base=2.4, r_top=1.9, z_bot=3.5, z_top=5.6, slotted_screw=True, jewel_dome=False, name="pawl_sc"))

        # 2. CENTER HERO (`y = 104 mm`): 15-Tooth Swiss Club-Tooth Escape Wheel + Authentic T-Shaped Anchor Pallet Fork!
        parts.append(ck.make_swiss_escapement_pallet_fork_flat(
            xc + 4.0 * XC, 102.0, r_esc=11.4, n_teeth=15, fork_angle_deg=118.0, z_bot=-1.40, z_top=3.65,
        ))
        # Meshing secondary compound fourth-wheel linking mainspring up toward escapement (`xc - 10.5*XC, 82.0`)
        parts.append(ck.make_coaxial_compound_gear_flat(
            xc - 10.5 * XC, 80.5, mod_main=1.02, z_main=16, mod_pin=0.95, z_pin=10,
            z_bot=-1.40, z_mid=2.65, z_top=4.65, n_spokes=4, phase_rad=0.2, jewel_top=True,
        ))

        # 3. UPPER HERO (`y = 164 mm`): Poised Balance Wheel (`12` screws + hairspring) + Glashütte Swan-Neck Regulator!
        parts.append(ck.make_balance_wheel_and_swan_neck_flat(
            xc - 2.0 * XC, 162.0, r_bal=13.8, z_bot=-1.40, z_top=4.15, swan_side=+1.0,
        ))

        # 4. ASYMMETRIC SKELETONIZED SWISS BRIDGES anchoring all 3 complications cleanly upright-to-upright!
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 22.0], p_piv=[xc, 46.0], p1=[xr - 1.5, 62.0],
            ctrl0=[xl + 12.0, 24.0], ctrl1=[xr - 10.0, 58.0],
            half_w_ends=3.8, half_w_mid=4.9, z_bot=3.85, z_top=6.60, pierce_kidneys=True,
        ))
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 92.0], p_piv=[xc + 4.0 * XC, 102.0], p1=[xr - 1.5, 122.0],
            ctrl0=[xl + 14.0, 94.0], ctrl1=[xr - 10.0, 120.0],
            half_w_ends=3.6, half_w_mid=4.7, z_bot=3.85, z_top=6.65, pierce_kidneys=True,
        ))
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 146.0], p_piv=[xc - 2.0 * XC, 162.0], p1=[xr - 1.5, 184.0],
            ctrl0=[xl + 10.0, 148.0], ctrl1=[xr - 12.0, 182.0],
            half_w_ends=3.8, half_w_mid=5.0, z_bot=4.20, z_top=6.95, pierce_kidneys=True,
        ))

    m_body = ck.wrap_full_depth(cp.batch_add(parts), r_zero=24.75, z_scale=1.00, max_edge=1.36)
    m_col = ck.make_breguet_coin_edge_collars("breguet_coin")
    return m_body + m_col


# ==============================================================================
# V12_04 R1 (CK-4): PRAGUE ORLOJ ASTRONOMICAL CATHEDRAL CLOCK!
# ==============================================================================
def build_v12_04_prague_orloj_r1() -> mf.Manifold:
    """
    Historic Prague Orloj Astronomical Tower Clock Architecture:
      - Center Hero (`y=103`): Grand `Ø40 mm` 12-division Astrolabe Dial containing the signature
        OFF-CENTER tangent **Eccentric Zodiac Ecliptic Ring**, radial hour spokes, sculpted
        Golden Sun-Ray Pointer Hand, and 3D domed Moonphase Sphere!
      - Upper & Lower Bays: Gothic cathedral wrought-iron pointed trefoil arches framing stacked
        curved-S-spoke turret gear trains & a cathedral anchor escapement!
      - `cathedral_roman` Roman-index brass end collars!
    """
    parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.30)
    bay_w = TILE_W / 3.0  # 53.333 mm

    for k in range(-1, 4):
        xl = k * bay_w
        xr = xl + bay_w
        xc = xl + 0.5 * bay_w

        # 1. Cathedral Turret Vertical Columns + Gothic Pointed Arch Ribs framing all 3 zones!
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=3.20, height_z=5.35,
            profile_kind="molded_tracery", z_bot=-1.55, cap_round_ends=False, name="orl_col_b",
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=1.60, height_z=6.65,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="orl_col_t",
        ))

        # 2. GRAND PRAGUE ORLOJ CENTRAL ASTROLABE DIAL (`xc, y=103`, `r_out = 21.5 mm`!)
        ym = 103.0
        r_dial_o = 21.6
        r_dial_i = 17.8
        # Outer 12-division stepped astronomical meridian bezel (`corbeled_watch_ring_flat`)
        parts.append(ck.corbeled_watch_ring_flat(xc, ym, r_in=r_dial_i, r_out=r_dial_o, z_bot=-1.45, z_top=6.45, segs=64, corbel_scale=0.68, name="orl_dial"))
        # 12 Roman-Hour index bezel bosses around outer meridian dial!
        for hi in range(12):
            a = hi * (2.0 * math.pi / 12.0)
            hx, hy = xc + (r_dial_i + 1.9) * math.cos(a) * XC, ym + (r_dial_i + 1.9) * math.sin(a)
            parts.append(sp.make_rivet_dome_flat(hx, hy, r_rivet=1.18 if (hi % 3 == 0) else 0.90, z_base=5.80, h_dome=1.35))

        # 6 Steep Radial Astrolabe Horizon / Meridian Spokes (`>= 30 deg` avoiding horizontal 0-deg bar!)
        for a_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
            ar = math.radians(a_deg)
            p_in = [xc + 3.2 * math.cos(ar) * XC, ym + 3.2 * math.sin(ar)]
            p_out = [xc + (r_dial_i + 0.8) * math.cos(ar) * XC, ym + (r_dial_i + 0.8) * math.sin(ar)]
            parts.append(fp.sweep_openwork_bar(np.array([p_in, p_out]), half_w=1.20, height_z=3.85, profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=True, name="orl_sp"))

        # SIGNATURE PRAGUE ORLOJ OFF-CENTER ECCENTRIC ZODIAC ECLIPTIC RING (tangent inside upper meridian!)
        r_z_o = 11.4
        r_z_i = 8.4
        zx, zy = xc + 1.8 * XC, ym + 5.2  # Clearly off-center eccentric ecliptic ring!
        parts.append(ck.corbeled_watch_ring_flat(zx, zy, r_in=r_z_i, r_out=r_z_o, z_bot=2.40, z_top=5.95, segs=48, corbel_scale=0.65, name="orl_zod"))
        for zi in range(12):
            a = zi * (2.0 * math.pi / 12.0)
            parts.append(sp.make_rivet_dome_flat(zx + 9.9 * math.cos(a) * XC, zy + 9.9 * math.sin(a), r_rivet=0.82, z_base=5.35, h_dome=1.10))

        # Sculpted Golden Sun-Ray Pointer Hand sweeping obliquely (`+52 deg`) across the dial + Moonphase Sphere!
        hand_a = math.radians(52.0)
        p_h0 = [xc - 14.0 * math.cos(hand_a) * XC, ym - 14.0 * math.sin(hand_a)]
        p_h1 = [xc + 17.5 * math.cos(hand_a) * XC, ym + 17.5 * math.sin(hand_a)]
        parts.append(fp.sweep_openwork_bar(np.array([p_h0, p_h1]), half_w=1.55, height_z=6.65, profile_kind="molded_tracery", z_bot=3.60, cap_round_ends=True, name="orl_hand"))
        # Sun emblem on pointer + Moonphase sphere opposite!
        sun_x, sun_y = xc + 10.5 * math.cos(hand_a) * XC, ym + 10.5 * math.sin(hand_a)
        parts.append(ck.corbeled_chaton_boss_flat(sun_x, sun_y, r_base=3.4, r_top=2.6, z_bot=4.8, z_top=7.15, jewel_dome=True, name="orl_sun"))
        moon_x, moon_y = xc - 9.0 * math.cos(hand_a) * XC, ym - 9.0 * math.sin(hand_a)
        parts.append(ck.corbeled_chaton_boss_flat(moon_x, moon_y, r_base=3.0, r_top=2.3, z_bot=4.6, z_top=6.95, jewel_dome=True, name="orl_moon"))
        # Central Earth Globe Hub!
        parts.append(ck.corbeled_chaton_boss_flat(xc, ym, r_base=4.1, r_top=3.4, z_bot=-1.4, z_top=7.05, jewel_dome=True, name="orl_earth"))

        # Steep 52-deg Gothic Structural Buttress Brackets anchoring the grand dial solidly to both columns!
        for sy in (-1.0, +1.0):
            for sx in (-1.0, +1.0):
                p_c = [xc + sx * 0.5 * bay_w, ym + sy * 34.0]
                p_d = [xc + sx * (r_dial_o - 1.5) * math.cos(math.radians(38.0)) * XC, ym + sy * (r_dial_o - 1.5) * math.sin(math.radians(38.0))]
                parts.append(fp.sweep_openwork_bar(np.array([p_c, p_d]), half_w=2.35, height_z=5.75, profile_kind="molded_tracery", z_bot=-1.45, cap_round_ends=True, name="orl_but"))

        # 3. UPPER (`y = 140..206`) & LOWER (`y = 0..66`) GOTHIC CATHEDRAL TURRET ARCHES + EXPOSED TURRET GEARS!
        for y_bay, y_peak, dir_a in [(0.0, 68.0, +1.0), (206.0, 138.0, -1.0)]:
            ym_t = 0.5 * (y_bay + y_peak)
            # Sweeping Gothic pointed lancet arch framing the turret gear bay!
            for sx in (-1.0, +1.0):
                x_col = xl if sx < 0 else xr
                arch = sp.cubic_bezier_2d(
                    [x_col, y_bay + dir_a * 6.0],
                    [x_col - sx * 3.0, ym_t],
                    [xc + sx * 12.0 * XC, y_peak - dir_a * 8.0],
                    [xc, y_peak], n=24,
                )
                parts.append(fp.sweep_openwork_bar(arch, half_w=2.45, height_z=5.95, profile_kind="molded_tracery", z_bot=-1.50, cap_round_ends=True, name="orl_arch"))
            # Exposed Cathedral Coaxial Turret Gear Train nestled inside each Gothic bay!
            parts.append(ck.make_coaxial_compound_gear_flat(
                xc, ym_t, mod_main=1.20, z_main=20, mod_pin=1.10, z_pin=10,
                z_bot=-1.45, z_mid=3.15, z_top=5.15, n_spokes=5, phase_rad=0.22, jewel_top=True,
            ))
            # Vertical Gothic spire mullion locking the turret gear cleanly to the end rail & central dial!
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, y_bay], [xc, y_peak + dir_a * 14.0]]), half_w=1.85, height_z=5.35,
                profile_kind="molded_tracery", z_bot=-1.45, cap_round_ends=False, name="orl_mul",
            ))

    m_body = ck.wrap_full_depth(cp.batch_add(parts), r_zero=24.75, z_scale=1.00, max_edge=1.36)
    m_col = ck.make_breguet_coin_edge_collars("cathedral_roman")
    return m_body + m_col


# ==============================================================================
# V12_05 R1 (CK-5): TRUE 3D VERTICAL WORM-DRIVE & CONICAL BEVEL-GEAR CAGE!
# ==============================================================================
def build_v12_05_worm_bevel_3d_drive_r1() -> mf.Manifold:
    """
    100% TRUE 3D ANALYTICAL MECHANICAL TRANSMISSION (ZERO FLAT-WRAP GEARS, `oh <= 3.5%`!):
      - Inner luminous structural brass cage (`R = 24.4..26.0`, 6 steep helical trusses -> ~55% open!)
      - 3 True 3D Horizontal Beveled Crown-Ring Gears (`Z = 56, 125, 194 mm`, `36` teeth!)
      - 3 Vertical Brass Power-Transmission Drive Shafts (`R = 29.0 mm`, `120°` apart) carried in
        **12 True 3D Bolted Cast-Brass Pillow-Block Bearing Journals**, each shaft carrying:
        * 2 True 3D Helical Brass Worm-Screw Segments (`Z = 70..110` & `140..180 mm`, `52°` Acme flanks!)
        * 3 True 3D `50°` Conical Miter/Bevel Gears engaging directly against the 3 horizontal crown-ring gears!
      - Heavy 12-bolt machined flange transmission collars!
    """
    parts: list[mf.Manifold] = []
    r_inner = 24.6
    r_shaft = 28.8  # Shaft + `r_crest = 3.80` -> `R_max = 32.60 mm` -> `OD = 65.20 mm` GRIP-SAFE!

    # 1. INNER LUMINOUS STRUCTURAL HELICAL BRASS CAGE (`6` counter-rotating steep `56°` ribs at `R = 24.6..26.2 mm`)
    for j in range(3):
        ph = j * (2.0 * math.pi / 3.0) + math.radians(30.0)
        parts.append(sp.make_3d_helix_tube(r_helix=25.0, z0=18.0, z1=232.0, turns=+0.45, tube_r=1.55, phase_rad=ph, steps=90, n_prof=14, teardrop_bottom=True, name="wb_cage_p"))
        parts.append(sp.make_3d_helix_tube(r_helix=25.0, z0=18.0, z1=232.0, turns=-0.45, tube_r=1.55, phase_rad=ph, steps=90, n_prof=14, teardrop_bottom=True, name="wb_cage_n"))
    # 3 Vertical inner backing stanchions directly behind each outer drive shaft (`0, 120, 240 deg`) for solid pillow-block seating!
    for k in range(3):
        ang = math.radians(k * 120.0)
        parts.append(mf.Manifold.cylinder(216.0, 2.25, 2.25, 18).translate([r_inner * math.cos(ang), r_inner * math.sin(ang), 17.0]))

    # 2. THREE TRUE 3D HORIZONTAL BEVELED CROWN-RING GEARS (`Z = 56, 125, 194 mm`, `36` crisp 3D teeth!)
    for z_cr in (56.0, 125.0, 194.0):
        parts.append(ck.make_3d_crown_ring_gear(z_mid=z_cr, r_in=23.6, r_out=28.9, n_teeth=36, tooth_h=2.5, ring_h=4.0, teeth_up=True))

    # 3. THREE VERTICAL BRASS DRIVE SHAFTS (`0, 120, 240 deg`) WITH WORM SCREWS, CONICAL BEVEL GEARS & PILLOW BLOCKS!
    #    Pre-build one reusable vertical drive-shaft assembly at X=r_shaft, Y=0, then rotate 3x!
    sh_parts = [
        # Continuous turned vertical steel/brass drive shaft (`R = 2.05 mm`, `Z = 18..232 mm`)
        mf.Manifold.cylinder(214.0, 2.05, 2.05, 24).translate([r_shaft, 0.0, 18.0]),
        # Twin True 3D Helical Worm-Screw Drives (`Z = 72..108` & `142..178 mm`, `52-deg` self-supporting Acme thread!)
        ck.make_3d_worm_screw(z0=72.0, z1=108.0, r_root=2.05, r_crest=3.75, n_turns=6.0).translate([r_shaft, 0.0, 0.0]),
        ck.make_3d_worm_screw(z0=142.0, z1=178.0, r_root=2.05, r_crest=3.75, n_turns=6.0).translate([r_shaft, 0.0, 0.0]),
    ]
    # 3 True 3D Conical Bevel Gears positioned cleanly at `Z = 58.0, 127.0, 196.0` engaging the 3 horizontal crown-ring gears!
    for z_bv in (58.0, 127.0, 196.0):
        sh_parts.append(ck.make_3d_conical_bevel_gear(
            z_base=z_bv - 0.5, h_cone=5.8, r_pitch_large=4.10, r_pitch_small=2.35,
            n_teeth=12, tooth_depth=0.95, pointing_up=False,
        ).translate([r_shaft, 0.0, 0.0]))
    # 4 Bolted Cast-Brass Pillow-Block Bearing Journals anchoring the drive shaft cleanly at `Z = 38, 114, 136, 212 mm`!
    for z_pb in (38.0, 114.0, 184.0, 214.0):
        sh_parts.append(ck.make_3d_pillow_block_journal(r_shaft=r_shaft, z_mid=z_pb, ang_deg=0.0, r_inner_anchor=r_inner - 0.8, r_journal=3.20))

    # Add 3 intermediate vertical worm-mesh spur wheel accents nestled on the inner ring between shafts (`60, 180, 300 deg`)!
    # Built as crisp true 3D radial toothed collars around short secondary spindles at `R = 27.6 mm`!
    sh_unit = cp.batch_add(sh_parts)
    for k in range(3):
        parts.append(sh_unit.rotate([0, 0, k * 120.0]))

    # 3 Secondary Idle Counter-Shafts at `60, 180, 300 deg` (`R = 27.6 mm`) carrying smaller bevel pinions & pillow blocks!
    sec_parts = [
        mf.Manifold.cylinder(214.0, 1.55, 1.55, 18).translate([27.5, 0.0, 18.0]),
        ck.make_3d_conical_bevel_gear(z_base=57.5, h_cone=4.6, r_pitch_large=3.3, r_pitch_small=1.9, n_teeth=10, tooth_depth=0.80, pointing_up=False).translate([27.5, 0.0, 0.0]),
        ck.make_3d_conical_bevel_gear(z_base=126.5, h_cone=4.6, r_pitch_large=3.3, r_pitch_small=1.9, n_teeth=10, tooth_depth=0.80, pointing_up=False).translate([27.5, 0.0, 0.0]),
        ck.make_3d_conical_bevel_gear(z_base=195.5, h_cone=4.6, r_pitch_large=3.3, r_pitch_small=1.9, n_teeth=10, tooth_depth=0.80, pointing_up=False).translate([27.5, 0.0, 0.0]),
        ck.make_3d_pillow_block_journal(r_shaft=27.5, z_mid=90.0, ang_deg=0.0, r_inner_anchor=r_inner - 0.8, r_journal=2.55),
        ck.make_3d_pillow_block_journal(r_shaft=27.5, z_mid=160.0, ang_deg=0.0, r_inner_anchor=r_inner - 0.8, r_journal=2.55),
    ]
    sec_unit = cp.batch_add(sec_parts)
    for k in range(3):
        parts.append(sec_unit.rotate([0, 0, k * 120.0 + 60.0]))

    # 4. HEAVY 12-BOLT MACHINED FLANGE TRANSMISSION END COLLARS!
    parts.append(ck.make_breguet_coin_edge_collars("transmission_flange"))
    return cp.batch_add(parts)


# ==============================================================================
# V12_06 R1 (CK-6): OPEN-HEART HAUTE HOROLOGY 3-TIER SKELETONIZED CHRONOGRAPH!
# ==============================================================================
def build_v12_06_haute_chronograph_r1() -> mf.Manifold:
    """
    Patek / Richard Mille / Breguet Luxury 3-Tier Coaxial Skeletonized Chronograph:
      - Layer 1 (Recessed Open-Heart Mainplate Web `z = -1.4..2.4`): Sweeping luxury chronograph case arcs!
      - Layer 2 (Overlapping Multi-Diameter Curved-S-Spoke Compound Gears `z = 1.4..4.4`)!
      - Layer 3 (Twin Recessed Chronograph Sub-Dial Counters w/ 12 Index Ticks & Indicator Hands +
        Asymmetric Sculpted Pierced Chronograph Bridges w/ Slotted Screws & Tourbillon Balance Cage!)
    """
    parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.30)
    bay_w = TILE_W / 3.0  # 53.333 mm

    for k in range(-1, 4):
        xl = k * bay_w
        xr = xl + bay_w
        xc = xl + 0.5 * bay_w

        # 1. Layer 1: Sculpted Vertical Luxury Case Stanchions w/ recessed chronograph pusher bosses!
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=3.25, height_z=5.30,
            profile_kind="molded_tracery", z_bot=-1.55, cap_round_ends=False, name="chr_st_b",
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=1.65, height_z=6.60,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="chr_st_t",
        ))
        # Chronograph side pushers & crown stud details along the case pillars (`y = 58, 103, 148 mm`)!
        for y_pu in (56.0, 103.0, 150.0):
            parts.append(ck.corbeled_chaton_boss_flat(xl, y_pu, r_base=2.8, r_top=2.2, z_bot=5.0, z_top=7.10, slotted_screw=(y_pu != 103.0), jewel_dome=(y_pu == 103.0), name="chr_pu"))

        # 2. Layer 2: Overlapping Multi-Diameter Curved-S-Spoke Coaxial Gear Train (`z = -1.4..4.4`)
        #    Grand center 24T + 12T coaxial wheel + flanking 16T chronograph clutch wheels behind the sub-dials!
        parts.append(ck.make_coaxial_compound_gear_flat(
            xc, 103.0, mod_main=1.28, z_main=24, mod_pin=1.15, z_pin=12,
            z_bot=-1.45, z_mid=2.85, z_top=4.95, n_spokes=5, phase_rad=k * 0.2, jewel_top=True,
        ))
        for y_g, sx_g in [(52.0, -1.0), (154.0, +1.0)]:
            parts.append(ck.make_swiss_curved_spoke_gear_flat(
                xc + sx_g * 7.5 * XC, y_g, module=1.18, n_teeth=18, z_bot=-1.45, z_top=3.20,
                n_spokes=5, spoke_curve_rad=0.60, rim_width=2.05, hub_r=2.9, hub_z_extra=0.95,
                phase_rad=0.3, chamfer=0.60, rim_step_extra=0.32,
            ))

        # 3. Layer 3: TWIN RECESSED CHRONOGRAPH SUB-DIAL COUNTERS (`y = 52` & `154 mm`) w/ 12 Index Ticks & Indicator Hands!
        for y_sd, sx_sd, hand_deg in [(52.0, +4.2, 48.0), (154.0, -4.2, 132.0)]:
            sdx = xc + sx_sd * XC
            # Stepped circular sub-dial bezel (`r_in=9.8, r_out=12.8`) riding PROUDLY at `z = 3.2..6.65 mm`!
            parts.append(ck.corbeled_watch_ring_flat(sdx, y_sd, r_in=9.8, r_out=12.8, z_bot=2.20, z_top=6.60, segs=52, corbel_scale=0.68, name="chr_sd"))
            # 12 Crisp Sub-Dial Index Tick Studs around the bezel ring!
            for ti in range(12):
                a = ti * (2.0 * math.pi / 12.0)
                parts.append(sp.make_rivet_dome_flat(
                    sdx + 11.3 * math.cos(a) * XC, y_sd + 11.3 * math.sin(a),
                    r_rivet=0.95 if (ti % 3 == 0) else 0.72, z_base=5.95, h_dome=1.15,
                ))
            # Open-heart sub-dial spoke cross (`45°` X-bars -> `0%` overhang!) + Tapered Chronograph Hand + Jewel Hub!
            for da in (45.0, 135.0):
                ar = math.radians(da)
                p_a = [sdx - 10.2 * math.cos(ar) * XC, y_sd - 10.2 * math.sin(ar)]
                p_b = [sdx + 10.2 * math.cos(ar) * XC, y_sd + 10.2 * math.sin(ar)]
                parts.append(fp.sweep_openwork_bar(np.array([p_a, p_b]), half_w=1.10, height_z=4.20, profile_kind="molded_tracery", z_bot=-1.35, cap_round_ends=True, name="chr_sdx"))
            hr = math.radians(hand_deg)
            h_pts = np.array([[sdx - 3.5 * math.cos(hr) * XC, y_sd - 3.5 * math.sin(hr)], [sdx + 9.2 * math.cos(hr) * XC, y_sd + 9.2 * math.sin(hr)]])
            parts.append(fp.sweep_openwork_bar(h_pts, half_w=1.25, height_z=6.30, profile_kind="molded_tracery", z_bot=3.90, cap_round_ends=True, name="chr_hand"))
            parts.append(ck.corbeled_chaton_boss_flat(sdx, y_sd, r_base=3.0, r_top=2.35, z_bot=3.60, z_top=6.95, jewel_dome=True, name="chr_sd_j"))

        # 4. SWEEPING ASYMMETRIC SCULPTED CHRONOGRAPH BRIDGES (`Pierced Kidney Apertures` + Slotted Screws!)
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 22.0], p_piv=[xc + 4.2 * XC, 52.0], p1=[xr - 1.5, 70.0],
            ctrl0=[xl + 12.0, 24.0], ctrl1=[xr - 10.0, 68.0],
            half_w_ends=3.8, half_w_mid=4.6, z_bot=3.40, z_top=6.20, pierce_kidneys=True,
        ))
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 86.0], p_piv=[xc, 103.0], p1=[xr - 1.5, 120.0],
            ctrl0=[xl + 14.0, 88.0], ctrl1=[xr - 14.0, 118.0],
            half_w_ends=4.4, half_w_mid=5.6, z_bot=4.75, z_top=7.15, pierce_kidneys=True,
        ))
        parts.append(ck.make_asymmetric_skeleton_bridge_flat(
            p0=[xl + 1.5, 136.0], p_piv=[xc - 4.2 * XC, 154.0], p1=[xr - 1.5, 184.0],
            ctrl0=[xl + 10.0, 138.0], ctrl1=[xr - 12.0, 182.0],
            half_w_ends=3.8, half_w_mid=4.6, z_bot=3.40, z_top=6.20, pierce_kidneys=True,
        ))

    m_body = ck.wrap_full_depth(cp.batch_add(parts), r_zero=24.75, z_scale=1.00, max_edge=1.36)
    m_col = ck.make_breguet_coin_edge_collars("breguet_coin")
    return m_body + m_col


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", default=None)
    args = ap.parse_args()
    only = set(args.only) if args.only else None

    drive_root = Path(path_config.find_drive_root())
    mw42 = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42 / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    out_dir = core_dir / "V12_Clockwork_Masterwork_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    jobs = [
        (1, "CK-1", "V12_01_Breguet_Tourbillon_R1.stl",    "Breguet Skeleton Tourbillon R1",     build_v12_01_breguet_tourbillon_r1,   66.5, False),
        (2, "CK-2", "V12_02_TripleRing_Cryptex_R1.stl",    "Triple-Ring PIP Cryptex R1",         build_v12_02_triple_ring_cryptex_r1,  69.5, True),
        (3, "CK-3", "V12_03_Escapement_Mainspring_R1.stl", "Swiss Escapement & Mainspring R1",   build_v12_03_escapement_mainspring_r1, 66.5, False),
        (4, "CK-4", "V12_04_Prague_Orloj_R1.stl",          "Prague Orloj Cathedral Clock R1",    build_v12_04_prague_orloj_r1,         66.5, False),
        (5, "CK-5", "V12_05_WormBevel_3DDrive_R1.stl",     "3D Worm-Drive & Bevel Cage R1",      build_v12_05_worm_bevel_3d_drive_r1,  66.5, False),
        (6, "CK-6", "V12_06_Haute_Chronograph_R1.stl",     "Haute Horology Chronograph R1",      build_v12_06_haute_chronograph_r1,    66.5, False),
    ]

    print("=" * 124)
    print("V12 CLOCKWORK MASTERWORK LAB — ROUND 1 (NEXT-GEN SWISS HOROLOGY, 3-RING PIP CRYPTEX & TRUE 3D WORM-BEVEL CAD!)")
    print("=" * 124)
    t0 = time.perf_counter()
    rep_p = out_dir / "v12_clockwork_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}

    for idx, eng, fname, title, fn, max_od, is_pip in jobs:
        if only is not None and idx not in only:
            continue
        if is_pip:
            m_stator, m_rotors = fn()
        else:
            m_stator, m_rotors = fn(), None
        res = ck.finalize_and_qa_clockwork_shaft(
            m_stator, out_dir / fname, title, cutter, coll_solids,
            m_rotors_raw=m_rotors, max_grip_od=max_od,
            idx=idx, engine_tag=eng, round_tag="R1",
        )
        existing[idx] = res
        ordered = [existing[i] for i in sorted(existing.keys())]
        rep_p.write_text(json.dumps(ordered, indent=2), encoding="utf-8")

    ordered = [existing[i] for i in sorted(existing.keys())]
    all_ok = all(r["ok"] for r in ordered) and (only is not None or len(ordered) == 6)
    print("=" * 124)
    print(f"V12 ROUND 1 COMPLETE: {sum(r['ok'] for r in ordered)}/{len(ordered)} PASS in {time.perf_counter() - t0:.1f}s")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
