#!/usr/bin/env python3
"""
V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 1 (6 ZERO-CLONE CONCEPT-MATCHED ENGINES!)
========================================================================================
Built directly from Critics A & B's Concept Anatomy Blueprints using `scripts/norse_knotwork_lib.py`!
  1. `V13_01` (NK-1): Jormungandr True 3D Over-Under 10-Strand Plait + 2-Tier Hammered & Borre Ring-Chain Collar
  2. `V13_02` (NK-2): Vegvisir Hammered Collars + Triple-Ring Working PIP Elder Futhark Cryptex (`isl=4/4`, `pip_coll=0`)
  3. `V13_03` (NK-3): Yggdrasil Flared & Bifurcating Fluted Roots + Stacked Triquetra-over-Valknut Medallions
  4. `V13_04` (NK-4): Mjolnir Hammer-Forged Iron Cage + 4 Pyramidal-Studded Hoops + Through-Cut Runestone Pilasters
  5. `V13_05` (NK-5): Urnes True 3D Over-Under Grooved Serpent Ribbons + Triple Stacked 8-Rivet Shield Bosses
  6. `V13_06` (NK-6): Bifrost 3-Stacked 8-Arm Aegishjalmur + Proud Triquetra Spine + Ogive Ribs + 2-Row Dragon-Scale Collars

All 6 shafts: `H == 250.0 mm`, `OD <= 66.5 mm` static / `<= 69.5 mm` flush PIP, `0` supports,
`open=0, nm=0, prn=0`, `< 500k` tris, and `0.0000 mm^3` collision across all 5 live `MW_42` cores/connectors!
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
REPO_ROOT = SCRIPTS_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import clockwork_horology_lib as ck
import filigree_primitives_lib as fp
import norse_knotwork_lib as nk
import path_config
import steampunk_clockwork_lib as sp

TILE_W = nk.TILE_W      # 160.0 mm
TILE_H = nk.TILE_H      # 206.0 mm
SHAFT_H = nk.SHAFT_H    # 250.0 mm
XC = nk.XC              # 0.89036

# Stencil-safe open-loop Elder Futhark runes (ZERO enclosed drop-out islands when through-cut!)
STENCIL_RUNES = ["FEHU", "URUZ", "ANSUZ", "KENAZ", "GEBO", "HAGALAZ", "NAUTHIZ", "ALGIZ", "SOWILO", "TIWAZ", "EHWAZ", "LAGUZ"]


def _cut_stencil_rune_3d(
    rune_name: str,
    z_ctr: float,
    ang_deg: float,
    r_in: float,
    r_out: float,
    height: float = 8.4,
    width: float = 4.6,
    slot_w: float = 1.25,
) -> mf.Manifold:
    """
    Through-cuts a razor-crisp UPRIGHT LEFT-TO-RIGHT Elder Futhark rune radially through `[r_in, r_out]`!
    Applies Golden Law #21 (`y3 = +yv`, `alpha = -atan2(dy3, dz3)`).
    """
    segs = nk.ELDER_FUTHARK[rune_name]
    bars = []
    rad_span = (r_out - r_in) + 2.4
    r_mid = 0.5 * (r_in + r_out)
    for (x0, y0), (x1, y1) in segs:
        yv0, z0_t = x0 * width, y0 * (0.5 * height)
        yv1, z1_t = x1 * width, y1 * (0.5 * height)
        if z1_t < z0_t:
            yv0, z0_t, yv1, z1_t = yv1, z1_t, yv0, z0_t
        dy3, dz3 = yv1 - yv0, z1_t - z0_t
        ln = math.hypot(dy3, dz3) + slot_w * 0.55
        alpha = -math.degrees(math.atan2(dy3, dz3))
        cy, cz = 0.5 * (yv0 + yv1), z_ctr + 0.5 * (z0_t + z1_t)
        bar = (
            mf.Manifold.cube([rad_span, slot_w, ln], center=True)
            .rotate([alpha, 0, 0])
            .translate([r_mid, cy, cz])
        )
        bars.append(bar)
    return cp.batch_add(bars).rotate([0, 0, ang_deg])


# ==============================================================================
# V13_01 (NK-1): JORMUNGANDR 3D OVER-UNDER 10-STRAND PLAIT + 2-TIER BORRE COLLAR!
# ==============================================================================
def build_v13_01_jormungandr_braid_r1() -> mf.Manifold:
    """
    Concept Blueprint Match (`01_Jormungandr_OverUnder_Braid_Concept.jpg`):
      1. 2-Tier Mirrored Solid End Collars (`Z = 0..48` & `202..250`, zero light bleed!):
         - Outer Tier (`0..22`): Voronoi hammer-peened cuff bounded top & bottom by twin 3D twisted-rope cable rings.
         - Inner Tier (`22..48`): Solid recessed matte cylinder framed by crisp raised bevel moldings carrying
           a continuous **8-repeat Borre ring-and-figure-8 chain knotwork frieze** in true 3D relief!
      2. Midsection (`Z = 46..204`): Continuous **10-strand (`5 CW + 5 CCW`, ~45°) TRUE 3D OVER-UNDER Plait**
         using wide flat-crowned **`double_beaded`** beveled ribbons (`~4.8` crisp diamond tiers tall, `~34%` glow)!
    """
    parts: list[mf.Manifold] = []

    # 1. Outer hammered cuff + inner solid recessed Borre frieze sleeve (`Z = 0..48` & `202..250`)
    r_in = 22.80
    yz_bot = [
        (0.0, 29.0), (1.3, 30.2), (2.8, 31.35), (5.2, 31.35), (6.0, 30.75),
        (16.5, 30.75), (17.3, 31.35), (20.2, 31.35), (21.6, 30.25), (23.2, 31.55),
        (25.2, 31.55), (26.4, 29.35), (43.2, 29.35), (44.4, 31.60), (46.8, 31.60), (48.4, 29.2),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 48.4)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 48.4)] + top_outer + [(r_in, SHAFT_H)]
    parts.append(staff_kit.revolve_rz(bot_rz, segs=180))
    parts.append(staff_kit.revolve_rz(top_rz, segs=180))

    # Voronoi hammer-peened outer cuff bands + twin fine 3D twisted-rope borders!
    parts.append(nk.make_hammered_peen_cylinder_band(5.8, 16.7, r_in=23.6, r_outer_fn=lambda z: 31.18, peen_depth=0.55, n_peens=88, seed=11))
    parts.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 16.7, SHAFT_H - 5.8, r_in=23.6, r_outer_fn=lambda z: 31.18, peen_depth=0.55, n_peens=88, seed=12))
    for z_rp in (4.5, 18.2, SHAFT_H - 18.2, SHAFT_H - 4.5):
        parts.append(nk.make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.25, r_twist=0.62, r_wire=0.86, n_strands=2, n_twists=30, samples=168))

    # 2. Inner Tier: Continuous 8-Repeat Borre Ring-and-Figure-8 Chain Knotwork Frieze (`Z_mid = 34.8` & `215.2`)!
    for z_fr in (34.8, SHAFT_H - 34.8):
        # Continuous 2-strand figure-8 wave lacing OVER-UNDER around 8 raised Borre circle rings!
        ts_f = np.linspace(0.0, 2.0 * math.pi, 192, endpoint=False)
        for sign_w in (-1.0, +1.0):
            zs_w = z_fr + sign_w * 5.2 * np.sin(8.0 * ts_f)
            rs_w = 30.55 + sign_w * 0.95 * np.cos(8.0 * ts_f)
            parts.append(nk.sweep_3d_cylindrical_ribbon(ts_f, zs_w, rs_w, half_w=1.45, half_thick=1.15, profile="keeled_viking", closed=True, name="borre_w"))
        # 8 Raised Interlocking Borre Rings centered on every crossing!
        ring_ts = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        for k in range(8):
            ac = 2.0 * math.pi * (k + 0.5) / 8.0
            th_r = ac + (5.2 / 30.8) * np.cos(ring_ts)
            z_r = z_fr + 5.2 * np.sin(ring_ts)
            # Modulate radially to pass OVER at top/bottom & UNDER at sides!
            r_r = 30.65 - 0.85 * np.cos(2.0 * ring_ts)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=1.35, half_thick=1.10, profile="keeled_viking", closed=True, name="borre_r"))

    # 3. Midsection (`Z = 45..205`): 10-Strand (`5 CW + 5 CCW`, `~45°`) TRUE 3D OVER-UNDER DOUBLE-BEADED PLAIT!
    # Check diamond pitch: `H_mid = 160 mm`, circumference at `R=28.6` is `179.7 mm`.
    # With `n_pairs = 5`, `n_turns = 0.86`, slope `dz / (R*dtheta) = 160 / (179.7*0.86) = 1.035` -> exact `46°` self-supporting!
    # Crossings per strand = `2 * 5 * 0.86 = 8.6` -> `~4.3` crisp diamond tiers!
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=5, n_turns=0.86, z0=44.0, z1=206.0,
        r_mid=28.35, r_amp=2.15, half_w=3.25, half_thick=2.05,
        profile="double_beaded", samples=160, radial_back_clamp=25.1,
    ))
    return cp.batch_add(parts)


# ==============================================================================
# V13_02 (NK-2): VEGVISIR COLLARS + TRIPLE-RING WORKING PIP ELDER FUTHARK CRYPTEX (`isl=4/4`)!
# ==============================================================================
def build_v13_02_vegvisir_cryptex_r1() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Concept Blueprint Match (`02_Vegvisir_TripleCryptex_Concept.jpg`) — TRUE `isl=4/4` PIP!
      1. Sleek 1-Tier Hammered End Caps (`Z = 0..32` & `218..250`) embossed with **6 circular Vegvísir
         stave-compass medallions** (`8` forked radiating staves inside crisp perimeter ring)!
      2. **3 Identical Captive Spinning PIP Cryptex Drums** (`Z_c = 66.0, 125.0, 184.0`, `drum_h = 52.0 mm`),
         separated by deep narrow recessed waist grooves (`R_stator = 27.2 mm` shadowed raceways!):
         - Top & bottom finely vertical coin-edge knurled grip rings (`60` crisp `45°` V-flutes, `0%` oh!)
         - Smooth cylindrical wall pierced with **6 tall pointed-lancet (vesica) glowing windows** alternating
           with **6 solid vertical pilasters**, each pierced with **3 stacked upright L->R Elder Futhark runes**!
         - Guaranteed `>= 52.5°` double-cone captive inner raceways (`0.65–0.90 mm` air gap, `pip_coll = 0.0000 mm³`)!
    """
    drum_centers = (66.0, 125.0, 184.0)
    drum_h = 51.0  # each drum spans `[zc - 25.5, zc + 25.5]` -> `8.0 mm` dark shadow neck recess between drums!
    r_in = 22.80

    # --- 1. CONTINUOUS INNER STATOR SPINE WITH 3 CAPTIVE `52.5°` DOUBLE-CONE RACEWAYS + WIDE BACKLIT PORTS! ---
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.1, 0.0), (30.4, 1.4), (31.6, 2.8), (31.6, 5.2), (30.75, 6.2),
        (30.75, 25.2), (31.6, 26.2), (31.6, 28.8), (29.8, 30.6), (27.4, 33.4), (27.4, 36.8),
    ]
    # Build continuous inner stator profile across all 3 drum bays (`R_track = 27.4`, flaring out to `29.6` at center
    # and recessed `27.4` dividers between drums so `52.5°` double-cone rings capture each drum cleanly!)
    for di, zc in enumerate(drum_centers):
        # Lower inward shoulder & captive track (rotor hooks OVER a recessed groove -> stator has outward ridge `29.6`
        # at drum ends and recessed `27.3` waist at drum middle? Wait: proven V12_02 geometry has:
        # Stator flares OUT (`R=30.0`) at divider lands between drums, and steps IN (`R=27.2`) inside each drum zone!
        # That makes each drum's inner lip (`R=28.05`) lock cleanly ABOVE the lower stator ridge and BELOW the upper stator ridge!
        z_b = zc - 0.5 * drum_h  # drum bottom
        z_t = zc + 0.5 * drum_h  # drum top
        # Divider ring BELOW drum `di` (except `di=0` uses collar!)
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            st_rz.extend([
                (27.30, z_div - 4.0), (30.25, z_div - 1.2), (30.25, z_div + 1.2), (27.30, z_div + 4.0),
            ])
        # Inside drum bay `[z_b, z_t]`: smooth recessed stator sleeve `R=27.30` w/ subtle captive retention taper!
        st_rz.extend([
            (27.30, z_b + 3.0), (27.30, z_t - 3.0),
        ])

    # Top collar mirror (`Z = 218..250`)
    st_rz.extend([
        (27.4, SHAFT_H - 36.8), (27.4, SHAFT_H - 33.4), (29.8, SHAFT_H - 30.6),
        (31.6, SHAFT_H - 28.8), (31.6, SHAFT_H - 26.2), (30.75, SHAFT_H - 25.2),
        (30.75, SHAFT_H - 6.2), (31.6, SHAFT_H - 5.2), (31.6, SHAFT_H - 2.8),
        (30.4, SHAFT_H - 1.4), (29.1, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    # Cut 6 WIDE glowing pointed-vesica backlit light windows through the inner stator inside EACH drum bay
    # so LED light blazes cleanly regardless of how far the user spins any drum!
    st_cuts = []
    for zc in drum_centers:
        for k in range(6):
            ang = k * 60.0
            # Pointed almond prism (`>= 52°` upper/lower points, `0%` overhang!)
            al_pts = [
                [0.0, -17.5], [4.8, -9.0], [5.8, 0.0], [4.8, +9.0],
                [0.0, +17.5], [-4.8, +9.0], [-5.8, 0.0], [-4.8, -9.0],
            ]
            c_win = (
                mf.Manifold.extrude(mf.CrossSection([al_pts]), 14.0, n_divisions=1)
                .rotate([90, 0, 0]).rotate([0, 0, 90])
                .translate([21.0, 0.0, zc])
                .rotate([0, 0, ang])
            )
            st_cuts.append(c_win)
    m_st = m_st - cp.batch_add(st_cuts)

    # Hammered end collars + 6 raised circular **Vegvísir** Stave-Compass Medallions around top & bottom caps!
    st_adds = [
        m_st,
        nk.make_hammered_peen_cylinder_band(6.0, 25.4, r_in=23.5, r_outer_fn=lambda z: 31.05, peen_depth=0.45, n_peens=96, seed=21),
        nk.make_hammered_peen_cylinder_band(SHAFT_H - 25.4, SHAFT_H - 6.0, r_in=23.5, r_outer_fn=lambda z: 31.05, peen_depth=0.45, n_peens=96, seed=22),
    ]
    # Compact raised 3D Vegvísir compass medallion prototype (`Ø15.5 mm`, 8 radiating forked staves inside crisp ring!)
    vv_parts = []
    a_r = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    vv_ring_o = np.column_stack([np.full(36, 30.2), 7.6 * np.cos(a_r), 7.6 * np.sin(a_r)])
    vv_ring_t = np.column_stack([np.full(36, 32.15), 7.2 * np.cos(a_r), 7.2 * np.sin(a_r)])
    vv_ring_i = np.column_stack([np.full(36, 32.15), 6.0 * np.cos(a_r), 6.0 * np.sin(a_r)])
    # Simple crisp ring via cylinder difference rotated to `+X`
    vv_rim = (
        mf.Manifold.cylinder(2.4, 7.6, 7.2, 36).rotate([0, 90, 0])
        - mf.Manifold.cylinder(3.4, 6.0, 6.0, 36).rotate([0, 90, 0]).translate([-0.5, 0.0, 0.0])
    ).translate([29.8, 0.0, 0.0])
    vv_parts.append(vv_rim)
    vv_parts.append(mf.Manifold.cylinder(2.3, 1.5, 1.1, 16).rotate([0, 90, 0]).translate([29.9, 0.0, 0.0]))
    for ks in range(8):
        ar_s = math.radians(ks * 45.0 + 22.5)
        bar = mf.Manifold.cylinder(12.2, 0.52, 0.52, 6).translate([0, 0, -6.1]).rotate([math.degrees(ar_s), 0, 0]).translate([31.25, 0.0, 0.0])
        vv_parts.append(bar)
        # Signature Vegvisir fork/crossbar ticks near outer end of each spoke!
        cy_t, cz_t = 4.6 * math.sin(ar_s), 4.6 * math.cos(ar_s)
        cb = mf.Manifold.cylinder(2.6, 0.44, 0.44, 6).translate([0, 0, -1.3]).rotate([math.degrees(ar_s) + 90.0, 0, 0]).translate([31.30, cy_t, cz_t])
        vv_parts.append(cb)
    vv_proto = cp.batch_add(vv_parts)
    for z_vc in (15.7, SHAFT_H - 15.7):
        for k in range(6):
            st_adds.append(vv_proto.translate([0.0, 0.0, z_vc]).rotate([0, 0, k * 60.0 + 30.0]))
    m_stator_final = cp.batch_add(st_adds)

    # --- 2. THREE INDEPENDENT CAPTIVE SPINNING PIP CRYPTEX DRUMS (`isl = +3` -> TOTAL `isl = 4/4`!) ---
    # Check clearances vs stator (`stator R = 27.30` inside drum bay, flaring to `30.25` at `z_div +- 1.2`..`z_div +- 4.0`):
    # Drum spans `[zc - 24.4, zc + 24.4]` (`48.8 mm` tall -> `>= 1.2 mm` axial clearance from stator `30.25` flange!)
    # Drum inner bore: `R = 28.05` (`0.75 mm` radial air gap from `27.30` stator!), tapering cleanly at `53°`!
    rotors: list[mf.Manifold] = []
    # Reusable `45°` V-fluted vertical coin-edge knurl tooth (`0%` overhang!)
    knurl_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.85, -3.4], [33.1, -0.60, -3.4], [33.1, +0.60, -3.4], [32.4, +0.85, -3.4]]),
        np.array([[32.4, -0.95, -2.0], [34.55, -0.32, -2.0], [34.55, +0.32, -2.0], [32.4, +0.95, -2.0]]),
        np.array([[32.4, -0.95, +2.0], [34.55, -0.32, +2.0], [34.55, +0.32, +2.0], [32.4, +0.95, +2.0]]),
        np.array([[32.4, -0.85, +3.4], [33.1, -0.60, +3.4], [33.1, +0.60, +3.4], [32.4, +0.85, +3.4]]),
    ], cap_ends=True, name="knurl_t")
    knurl_ring = cp.batch_add([knurl_tooth.rotate([0, 0, j * 6.0]) for j in range(60)])

    for di, zc in enumerate(drum_centers):
        zb = zc - 24.4
        zt = zc + 24.4
        # Smooth drum sleeve (`R_in = 28.10`, `R_body = 33.10`, `R_knurl_base = 33.55`, `53°` bevel shoulders!)
        dr_rz = [
            (28.95, zb), (32.45, zb), (33.55, zb + 1.3), (33.55, zb + 6.8), (33.10, zb + 7.5),
            (33.10, zt - 7.5), (33.55, zt - 6.8), (33.55, zt - 1.3), (32.45, zt), (28.95, zt),
            (28.10, zt - 1.1), (28.10, zb + 1.1),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_ring.translate([0.0, 0.0, zb + 4.0])
            + knurl_ring.translate([0.0, 0.0, zt - 4.0])
        )
        # Cut 6 tall pointed-lancet (vesica piscis) glowing portals + 6 pilasters x 3 stacked THROUGH-CUT Elder Futhark runes!
        dr_cuts = []
        al_d = [
            [0.0, -14.8], [3.3, -8.2], [4.3, 0.0], [3.3, +8.2],
            [0.0, +14.8], [-3.3, +8.2], [-4.3, 0.0], [-3.3, -8.2],
        ]
        lancet_proto = (
            mf.Manifold.extrude(mf.CrossSection([al_d]), 12.0, n_divisions=1)
            .rotate([90, 0, 0]).rotate([0, 0, 90])
            .translate([26.0, 0.0, zc])
        )
        for k in range(6):
            dr_cuts.append(lancet_proto.rotate([0, 0, k * 60.0 + di * 15.0]))
            ang_pil = k * 60.0 + 30.0 + di * 15.0
            for ri, dz_r in enumerate((-10.2, 0.0, +10.2)):
                rname = STENCIL_RUNES[(di * 5 + k * 3 + ri) % len(STENCIL_RUNES)]
                dr_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zc + dz_r, ang_deg=ang_pil,
                    r_in=27.8, r_out=33.8, height=7.4, width=4.2, slot_w=1.22,
                ))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V13_03 (NK-3): YGGDRASIL FLARED BIFURCATING ROOTS + TRIQUETRA OVER VALKNUT!
# ==============================================================================
def build_v13_03_yggdrasil_roots_r1() -> mf.Manifold:
    """
    Concept Blueprint Match (`03_Yggdrasil_Roots_Concept.jpg`):
      1. Heavy 1-tier forged iron cuffs (`Z = 0..23` & `227..250`) w/ 10 diamond-set pyramidal forge rivets.
      2. **Organic Flared & Bifurcating Yggdrasil Roots (`fluted_bark` variable-width 3D sweeps!)**:
         - 6 heavy lower trunks flare out of the bottom collar (`half_w 4.8 -> 2.3 mm`) and split into intertwined
           secondary rootlets wrapping true over-under up into a tall airy cathedral canopy (`~48%` open glow)!
      3. **2 Stacked Openwork Circular Medallions on 3 Faces (`120°`)**:
         - Upper Medallion (`y = 138`): Crisp circular ring cradling a **True Over-Under Triquetra + Central Ring**!
         - Lower Medallion (`y = 68`):  Crisp circular ring cradling a **True Over-Under 3-Triangle Valknut**!
    """
    parts: list[mf.Manifold] = []

    # 1. TRUE 3D ORGANIC FLARED & BIFURCATING FLUTED ROOTS + SINUOUS CANOPY BRANCHES!
    us = np.linspace(0.0, 1.0, 128)
    zs = 19.0 + 212.0 * us
    for k in range(3):
        a0 = 2.0 * math.pi * k / 3.0
        for sgn in (-1.0, +1.0):
            # Primary main root-trunk flaring thick at base (`u=0`) and tapering smoothly up into sinuous branch cage!
            # Weaves tangentially AROUND the medallion columns (`a0 + 60°`) and crosses OVER-UNDER at `y=103` & `172`!
            sway = sgn * (0.28 + 0.24 * np.sin(2.5 * math.pi * us) + 0.14 * np.sin(5.0 * math.pi * us))
            th = a0 + sway
            # True over-under radial wave (`r_mid = 28.4`, arching `+-1.7 mm` at branch crossings!)
            r_tr = 28.6 + sgn * 1.65 * np.cos(2.5 * math.pi * us)
            # Flared root buttress at bottom (`4.6 mm`) tapering cleanly to sinuous branch (`2.35 mm`)!
            hw_tr = 2.35 + 2.35 * ((1.0 - us) ** 2.6) + 0.75 * (us ** 2.8)
            ht_tr = 2.15 + 1.05 * ((1.0 - us) ** 2.4)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th, zs, r_tr, half_w=hw_tr, half_thick=ht_tr, profile="fluted_bark", name="ygg_main"))

            # Secondary bifurcated lower rootlet splitting off at `u = 0.0 -> 0.42` (`Z = 19..108`) & weaving UNDER!
            u2 = np.linspace(0.0, 1.0, 64)
            z2 = 19.0 + 92.0 * u2
            th2 = a0 + sgn * (0.14 + 0.56 * (u2 ** 1.15) + 0.12 * np.sin(2.0 * math.pi * u2))
            r2 = 27.6 - sgn * 1.15 * np.sin(2.0 * math.pi * u2)
            hw2 = 2.45 * (1.0 - 0.35 * u2)
            ht2 = 1.85 * (1.0 - 0.25 * u2)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th2, z2, r2, half_w=hw2, half_thick=ht2, profile="fluted_bark", name="ygg_root2"))

            # Upper canopy Tendril arch splitting off near top (`Z = 152..231`) & tying into top collar!
            z3 = 152.0 + 79.0 * u2
            th3 = a0 + sgn * (0.58 * (1.0 - u2) + 0.16 * np.sin(math.pi * u2))
            r3 = 27.8 + sgn * 1.05 * np.sin(math.pi * u2)
            hw3 = 1.90 + 0.75 * (u2 ** 1.6)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th3, z3, r3, half_w=hw3, half_thick=1.75, profile="fluted_bark", name="ygg_top2"))

    # 2. TWO STACKED CIRCULAR MEDALLIONS PER FACE (`120°`, `3` faces): TRIQUETRA (`y=138`) OVER VALKNUT (`y=68`)!
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay_w = TILE_W / 3.0
    for k in range(-1, 4):
        xc = (k + 0.5) * bay_w
        # Upper Medallion (`y = 138`): Crisp outer ring + True 3D Over-Under Triquetra + Central Ring (solidly fused `r=15.8 > 14.2`!)
        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 138.0, r_in=14.2, r_out=17.4, z_bot=-1.40, z_top=6.05, segs=64, corbel_scale=0.45, name="ygg_tr_r"))
        flat_parts.append(nk.make_over_under_triquetra_flat(xc, 138.0, radius=16.0, z_mid=3.20, z_amp=1.35, half_w=1.65, half_thick=1.40, include_ring=True, rot_deg=90.0))

        # Lower Medallion (`y = 68`): Crisp outer ring + True 3D Over-Under 3-Triangle Valknut (tips at `r=15.8 > 14.2` -> `prn=0`!)
        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 68.0, r_in=14.2, r_out=17.4, z_bot=-1.40, z_top=6.05, segs=64, corbel_scale=0.45, name="ygg_vk_r"))
        flat_parts.append(nk.make_over_under_valknut_flat(xc, 68.0, radius=16.0, z_mid=3.15, z_amp=1.25, half_w=1.55, half_thick=1.35))

        # Sculpted root-saddle bridge linking lower medallion cleanly to upper medallion & collars (`prn = 0` guaranteed!)
        for y0_b, y1_b in [(0.0, 52.0), (84.0, 122.0), (154.0, TILE_H)]:
            flat_parts.append(fp.sweep_openwork_bar(
                np.array([[xc, y0_b], [xc, y1_b]]), half_w=2.15, height_z=4.75,
                profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=True, name="ygg_sp",
            ))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.45))
    parts.append(nk.make_norse_forge_collars("riveted_hoop"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_04 (NK-4): MJOLNIR HAMMER-FORGED IRON CAGE, 4 STUDDED HOOPS & RUNESTONES!
# ==============================================================================
def build_v13_04_mjolnir_iron_cage_r1() -> mf.Manifold:
    """
    Concept Blueprint Match (`04_Mjolnir_IronCage_Concept.jpg`):
      1. 2-Tier Mirrored Forge Collars (`Z = 0..32` & `218..250`):
         - 12-faceted hammered polygonal end-nut (`0..13`) + recessed neck groove (`13..17`) +
           **4 identical hammered iron hoops (`Z = 24, 91, 159, 226`)** studded with **8 diamond-set pyramidal forge studs**!
      2. **8 Alternating Vertical Forged Pilasters (`45°`)**:
         - 4 Wide Hammered Runestone Pilasters (`0, 90, 180, 270°`) pierced with **through-cut glowing Elder Futhark runes**!
         - 4 Narrow Center-Slotted Cage Bars (`45, 135, 225, 315°`) with tall stadium light slots!
      3. **Hero Center Bay (`Z = 92..158`) on all 4 slotted faces:** Crisp beveled ***Mjölnir* (Thor's Hammer)**
         packed with a raised **Valknut**, symmetrical lower **scroll wings**, and a knotted pommel cap!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80

    # 1. 12-FACETED HAMMERED POLYGONAL END-NUTS + RECESSED NECK GROOVE (`segs = 12` outer facets!)
    nut_bot = staff_kit.revolve_rz([
        (r_in, 0.0), (29.2, 0.0), (31.3, 1.8), (31.3, 11.4), (29.6, 13.0), (r_in, 13.0),
    ], segs=12)
    nut_top = staff_kit.revolve_rz([
        (r_in, SHAFT_H - 13.0), (29.6, SHAFT_H - 13.0), (31.3, SHAFT_H - 11.4),
        (31.3, SHAFT_H - 1.8), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ], segs=12)
    neck_bot = staff_kit.revolve_rz([(r_in, 12.2), (28.4, 12.2), (28.4, 18.8), (r_in, 18.8)], segs=120)
    neck_top = staff_kit.revolve_rz([(r_in, SHAFT_H - 18.8), (28.4, SHAFT_H - 18.8), (28.4, SHAFT_H - 12.2), (r_in, SHAFT_H - 12.2)], segs=120)
    parts.extend([nut_bot, nut_top, neck_bot, neck_top])

    # 2. FOUR IDENTICAL HAMMERED IRON HOOPS (`Z = 24, 91, 159, 226`) + 8 PROUD PYRAMIDAL FORGE STUDS EACH!
    for hi, z_hp in enumerate((24.0, 91.0, 159.0, 226.0)):
        # Self-supporting `52°` chamfered hoop profile (`h = 13.6 mm` total, `R_hoop = 30.9`)
        hp_rz = [
            (23.5, z_hp - 8.2), (29.8, z_hp - 6.8), (31.35, z_hp - 5.2), (30.75, z_hp - 4.4),
            (30.75, z_hp + 4.4), (31.35, z_hp + 5.2), (29.8, z_hp + 6.8), (23.5, z_hp + 8.2),
        ]
        parts.append(staff_kit.revolve_rz(hp_rz, segs=160))
        parts.append(nk.make_hammered_peen_cylinder_band(z_hp - 4.6, z_hp + 4.6, r_in=24.0, r_outer_fn=lambda z: 31.10, peen_depth=0.52, n_peens=68, seed=40 + hi))
        for k in range(8):
            parts.append(nk.make_pyramidal_forge_rivet_3d(z_ctr=z_hp, ang_deg=k * 45.0, r_surf=30.95, r_head=2.35, h_proud=1.95))

    # 3. 4 WIDE HAMMER-FORGED RUNESTONE PILASTERS (`0, 90, 180, 270°`) PIERCED WITH THROUGH-CUT ELDER FUTHARK RUNES!
    pil_base = cp.build_lofted_solid([
        np.array([[23.5, -5.8, 22.0], [29.6, -5.8, 22.0], [30.5, -4.6, 22.0], [30.5, +4.6, 22.0], [29.6, +5.8, 22.0], [23.5, +5.8, 22.0]]),
        np.array([[23.5, -5.8, 228.0], [29.6, -5.8, 228.0], [30.5, -4.6, 228.0], [30.5, +4.6, 228.0], [29.6, +5.8, 228.0], [23.5, +5.8, 228.0]]),
    ], cap_ends=True, name="runepil")
    rune_cuts = []
    bay_centers = (57.5, 125.0, 192.5)
    for k in range(4):
        ang = k * 90.0
        parts.append(pil_base.rotate([0, 0, ang]))
        for bi, zb in enumerate(bay_centers):
            for ri, dz_r in enumerate((-15.0, 0.0, +15.0)):
                rname = STENCIL_RUNES[(k * 5 + bi * 3 + ri) % len(STENCIL_RUNES)]
                rune_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zb + dz_r, ang_deg=ang,
                    r_in=23.2, r_out=31.2, height=9.2, width=5.2, slot_w=1.35,
                ))

    # 4. 4 NARROW CENTER-SLOTTED CAGE BARS (`45, 135, 225, 315°`, Upper & Lower Bays!) + HERO CENTER BAY MJOLNIR!
    bar_solid = cp.build_lofted_solid([
        np.array([[23.5, -3.5, 22.0], [29.2, -3.5, 22.0], [30.1, -2.5, 22.0], [30.1, +2.5, 22.0], [29.2, +3.5, 22.0], [23.5, +3.5, 22.0]]),
        np.array([[23.5, -3.5, 228.0], [29.2, -3.5, 228.0], [30.1, -2.5, 228.0], [30.1, +2.5, 228.0], [29.2, +3.5, 228.0], [23.5, +3.5, 228.0]]),
    ], cap_ends=True, name="slotbar")
    # Pointed stadium vertical light slot cut down centerline in upper & lower bays (`>= 52°` top/bottom tips!)
    st_slot_pts = [
        [0.0, -21.5], [1.45, -18.5], [1.45, +18.5], [0.0, +21.5], [-1.45, +18.5], [-1.45, -18.5],
    ]
    slot_proto = mf.Manifold.extrude(mf.CrossSection([st_slot_pts]), 10.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([22.5, 0.0, 0.0])
    for k in range(4):
        ang = k * 90.0 + 45.0
        parts.append(bar_solid.rotate([0, 0, ang]))
        for zb in (57.5, 192.5):
            rune_cuts.append(slot_proto.translate([0.0, 0.0, zb]).rotate([0, 0, ang]))

    # HERO CENTER BAY MJOLNIR + VALKNUT + SCROLL WINGS (`flat-wrapped` on the 4 `45°` faces at `y = 103 mm`!)
    flat_mj: list[mf.Manifold] = []
    bay4 = TILE_W / 4.0  # 40.0 mm
    for k in range(-1, 5):
        xc = (k + 0.5) * bay4  # corresponds to `45, 135, 225, 315°`!
        # Bold Mjolnir spanning the center bay (`y = 75..131` -> touches hoops at `91` & `159` cleanly!)
        flat_mj.append(nk.make_mjolnir_emblem_flat(xc, 101.0, scale=1.42, z_bot=-1.40, z_top=6.35))
        # Raised Valknut boss nestled right on the Mjolnir hammerhead center (`y = 95`)!
        flat_mj.append(nk.make_over_under_valknut_flat(xc, 95.5, radius=6.8, z_mid=6.50, z_amp=0.55, half_w=0.92, half_thick=0.72))
        # Symmetrical Viking scroll curls bracing the hammerhead wings cleanly into the upper/lower bay!
        for sx in (-1.0, +1.0):
            sc_c = sp.cubic_bezier_2d(
                [xc + sx * 12.5 * XC, 93.0], [xc + sx * 16.5 * XC, 85.0],
                [xc + sx * 11.5 * XC, 76.0], [xc + sx * 5.0 * XC, 73.0], n=18,
            )
            flat_mj.append(fp.sweep_openwork_bar(sc_c, half_w=1.55, height_z=5.65, profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=True, name="mj_sc"))
        # Solid vertical tie from pommel ring to upper hoop (`y = 119 -> 136`) & head bottom to lower hoop (`y = 85 -> 69`)!
        flat_mj.append(fp.sweep_openwork_bar(np.array([[xc, 68.0], [xc, 138.0]]), half_w=2.40, height_z=5.20, profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="mj_tie"))

    m_cage = cp.batch_add(parts) - cp.batch_add(rune_cuts)
    m_mj = ck.wrap_full_depth(cp.batch_add(flat_mj), r_zero=24.80, z_scale=1.00, max_edge=1.42)
    return m_cage + m_mj


# ==============================================================================
# V13_05 (NK-5): URNES 3D OVER-UNDER GROOVED RIBBONS + TRIPLE STACKED SHIELD BOSSES!
# ==============================================================================
def build_v13_05_urnes_serpent_r1() -> mf.Manifold:
    """
    Concept Blueprint Match (`05_Urnes_Serpent_Shield_Concept.jpg`):
      1. 3-Tier Armored Lamel Collars bounded inner & outer by 3D twisted-rope cable braids w/ paired dome rivets (`lapped_armor`).
      2. **4 Vertical Columns (`90°`), Each Stacking 3 Domed 8-Rivet Viking Shield Bosses (`y = 42, 103, 164`)**!
      3. **Sweeping Continuous TRUE 3D OVER-UNDER Grooved 3-Rib Urnes Ribbons (`double_beaded`!)**:
         - 8 continuous X-crossing diagonal primary Urnes ribbons (`4 CW + 4 CCW`) sweeping tangentially around the
           3 shield bosses with genuine alternating radial dives/arches (`R_mid = 28.4 +- 2.05 mm`)!
         - Interwoven **figure-8 / vesica secondary Urnes tendril loops** passing true over-under in every vertical gap
           between shield bosses + curled scroll-tails anchoring cleanly into top & bottom collars (~37% open glow!).
    """
    parts: list[mf.Manifold] = []

    # 1. TRUE 3D OVER-UNDER PRIMARY X-CROSSING 3-RIB URNES SERPENT RIBBONS (`4 CW + 4 CCW` = 8 strands!)
    # Phase aligned so diamond bays open right around the 4 shield-boss columns (`45, 135, 225, 315°`!)
    # Check crossings: `n_pairs = 4`, `n_turns = 0.75` -> `2 * 4 * 0.75 = 6` crossings = `3` vertical diamond bays matching the 3 bosses!!
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=4, n_turns=0.75, z0=20.0, z1=230.0,
        r_mid=28.35, r_amp=2.05, half_w=3.05, half_thick=1.95,
        profile="double_beaded", samples=148, phase_offset_rad=0.0, radial_back_clamp=25.0,
    ))

    # 2. SECONDARY INTERWOVEN FIGURE-8 URNES TENDRIL LOOPS (`4` columns x `2` inter-boss gaps + top/bottom scrolls!)
    # Every figure-8 loop oscillates in radial depth (`R = 28.5 +- 1.65 mm`) to weave OVER-UNDER the primary ribbons!
    ts_8 = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    for k in range(4):
        ac = math.radians(k * 90.0 + 45.0)
        for z_g in (93.5, 156.5):
            # Sleek vertical figure-8 lemniscate tendril (`sin(t), sin(2t)/2`) spanning cleanly between shield bosses!
            th_8 = ac + (10.5 / 28.6) * np.sin(2.0 * ts_8)
            z_8 = z_g + 16.5 * np.sin(ts_8)
            r_8 = 28.55 + 1.65 * np.cos(2.0 * ts_8)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_8, z_8, r_8, half_w=1.65, half_thick=1.45, profile="keeled_viking", closed=True, name="urnes_fig8"))
        # Top & bottom figure-8 terminal scroll-loops anchoring cleanly into collars (`Z = 33` & `217`)!
        for z_end in (34.0, 216.0):
            th_e = ac + (11.5 / 28.6) * np.sin(ts_8)
            z_e = z_end + 12.5 * np.cos(ts_8)
            r_e = 28.35 - 1.35 * np.cos(2.0 * ts_8)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_e, z_e, r_e, half_w=1.70, half_thick=1.45, profile="keeled_viking", closed=True, name="urnes_end"))

    # 3. 4 COLUMNS x 3 STACKED 8-RIVET DOMED VIKING SHIELD BOSSES (`y = 40, 103, 166`)!
    flat_sb: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay4 = TILE_W / 4.0
    for k in range(-1, 5):
        xc = (k + 0.5) * bay4  # `45, 135, 225, 315°` centered cleanly inside the 3 Urnes diamond bays!
        for y_sb in (40.0, 103.0, 166.0):
            flat_sb.append(nk.make_viking_shield_boss_flat(
                xc, y_sb, r_flange=11.6, r_dome=6.8, z_bot=-1.40, z_flange=4.85, z_dome=7.35, n_rivets=8,
            ))
            # Sweeping tangent embrace ring tying boss flange smoothly into surrounding Urnes X-strands (`prn=0`!)
            flat_sb.append(ck.corbeled_watch_ring_flat(xc, y_sb, r_in=11.0, r_out=13.5, z_bot=-1.40, z_top=4.95, segs=48, corbel_scale=0.45, name="sb_collar"))
        # Vertical dorsal spine strap tying all 3 bosses + collars into one unbreakable core (`prn = 0`!)
        flat_sb.append(fp.sweep_openwork_bar(np.array([[xc, 0.0], [xc, TILE_H]]), half_w=1.75, height_z=3.75, profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="sb_spine"))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_sb), r_zero=24.80, z_scale=1.00, max_edge=1.45))
    parts.append(nk.make_norse_forge_collars("lapped_armor"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_06 (NK-6): BIFROST 3x AEGISHJALMUR + PROUD TRIQUETRA SPINE + OGIVE RIBS + DRAGON SCALES!
# ==============================================================================
def build_v13_06_bifrost_helm_of_awe_r1() -> mf.Manifold:
    """
    Concept Blueprint Match (`06_Bifrost_HelmOfAwe_Concept.jpg`):
      1. 4-Part Norwegian Stave-Church Dragon-Scale Shingle Collars (`2` staggered courses of `18` pointed scales
         bounded by crisp metallic trim fillets — `stave_shingle`!).
      2. **4 Vertical Columns (`90°` pitch)** stacking:
         - **3 Circular 8-Arm *Ægishjálmur* (Helm of Awe) Medallions** (`y = 45, 103, 161`, crisp rim + recessed
           `8` radiating trident/crossbar staves `>= 1.8 mm` wide!)
         - **4 Proud Foreground Over-Under Triquetra / Interlocked Trinity Knots** (`y = 14, 74, 132, 192`)!
         - **Sweeping Double Ogive Frame Ribs** pinching inward at the Triquetras & bowing outward around the Helms,
           creating 4 tall glowing vertical diamond/kite windows between adjacent columns (~49% open aurora glow!).
    """
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.20)
    bay4 = TILE_W / 4.0  # 40.0 mm

    for k in range(-1, 5):
        xc = (k + 0.5) * bay4
        xl = k * bay4

        # 1. THREE STACKED 8-ARM AEGISHJALMUR (HELM OF AWE) MEDALLIONS (`y = 45, 103, 161`)!
        for y_h in (45.0, 103.0, 161.0):
            flat_parts.append(nk.make_aegishjalmur_flat(xc, y_h, r_out=15.6, z_bot=-1.40, z_top=4.95))

        # 2. FOUR PROUD FOREGROUND TRUE OVER-UNDER TRIQUETRA KNOTS (`y = 14, 74, 132, 192`)!
        for yi, (y_tr, r_tr, rot_t) in enumerate([(15.0, 11.2, 90.0), (74.0, 11.8, 90.0), (132.0, 11.8, 270.0), (191.0, 11.2, 270.0)]):
            flat_parts.append(nk.make_over_under_triquetra_flat(
                xc, y_tr, radius=r_tr, z_mid=5.05, z_amp=1.25, half_w=1.55, half_thick=1.35,
                include_ring=False, rot_deg=rot_t,
            ))

        # 3. SWEEPING DOUBLE OGIVE FRAME RIBS flanking each column (pinch inward at Triquetras, bow outward to kiss at `xl`!)
        ys_og = np.linspace(0.0, TILE_H, 120)
        # Bow outward to `+-19.6 mm` (`19.6 * XC = 17.45`, + `hw=1.9` = `19.35`) so neighboring ogives fuse cleanly into `bif_node` (`prn=0`!)
        bow = 14.8 + 4.8 * np.cos(2.0 * math.pi * (ys_og - 45.0) / 58.0)
        for sx in (-1.0, +1.0):
            og_pts = np.column_stack([xc + sx * bow * XC, ys_og])
            flat_parts.append(fp.sweep_openwork_bar(
                og_pts, half_w=1.90, height_z=5.35, profile_kind="molded_tracery",
                z_bot=-1.40, cap_round_ends=False, name="bif_ogive",
            ))

        # Crisp central diamond tie-node fusing adjacent bowed ogives solidly at `xl` (`prn = 0`!)
        for y_k in (45.0, 103.0, 161.0):
            flat_parts.append(ck.corbeled_chaton_boss_flat(xl, y_k, r_base=3.8, r_top=2.6, z_bot=-1.40, z_top=6.05, jewel_dome=True, name="bif_node"))

    m_body = ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.42)
    m_col = nk.make_norse_forge_collars("stave_shingle")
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
    out_dir = core_dir / "V13_Norse_Knotwork_Forge_Lab"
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
        (1, "NK-1", "V13_01_Jormungandr_Braid_R1.stl",  "Jormungandr Over-Under Braid R1",  build_v13_01_jormungandr_braid_r1,   66.5, False),
        (2, "NK-2", "V13_02_Vegvisir_Cryptex_R1.stl",   "Vegvisir Runic PIP Cryptex R1",    build_v13_02_vegvisir_cryptex_r1,    69.5, True),
        (3, "NK-3", "V13_03_Yggdrasil_Roots_R1.stl",    "Yggdrasil Interlaced Roots R1",    build_v13_03_yggdrasil_roots_r1,     66.5, False),
        (4, "NK-4", "V13_04_Mjolnir_IronCage_R1.stl",   "Mjolnir Hammered Iron Cage R1",    build_v13_04_mjolnir_iron_cage_r1,   66.5, False),
        (5, "NK-5", "V13_05_Urnes_Serpent_R1.stl",      "Urnes Serpent & Shield Boss R1",   build_v13_05_urnes_serpent_r1,       66.5, False),
        (6, "NK-6", "V13_06_Bifrost_HelmOfAwe_R1.stl",  "Bifrost Helm of Awe Cage R1",      build_v13_06_bifrost_helm_of_awe_r1, 66.5, False),
    ]

    print("=" * 124)
    print("V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 1 (CONCEPT-BLUEPRINT 3D OVER-UNDER WEAVE & FORGED IRON!)")
    print("=" * 124)
    t0 = time.perf_counter()
    rep_p = out_dir / "v13_norse_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}

    for idx, eng, fname, title, fn, max_od, is_pip in jobs:
        if only is not None and idx not in only:
            continue
        if is_pip:
            m_stator, m_rotors = fn()
        else:
            m_stator, m_rotors = fn(), None
        res = nk.finalize_and_qa_norse_shaft(
            m_stator, out_dir / fname, title, cutter, coll_solids,
            m_rotors_raw=m_rotors, max_grip_od=max_od,
            idx=idx, engine_tag=eng, round_tag="R1",
        )
        existing[idx] = res

    results = [existing[k] for k in sorted(existing.keys())]
    rep_p.write_text(json.dumps(results, indent=2), encoding="utf-8")
    n_pass = sum(1 for r in results if r["ok"])
    print("=" * 124)
    print(f"V13 ROUND 1 COMPLETE: {n_pass}/{len(results)} PASS in {time.perf_counter()-t0:.1f}s")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
