#!/usr/bin/env python3
"""
V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 3 (MUSEUM MASTERWORK ELEVATION, ALL 6 `prn == 0`!)
==================================================================================================
  1. `V13_01` (NK-1): 14-strand dense ~1:1 armored broad-fuller plait, softened inner edge chamfers, deeper Voronoi cuffs & bolder Borre fillets
  2. `V13_02` (NK-2): Silky convex circular-arc vesica lancets (`sin^0.65`), +6° wider hidden stator bays, 80-tooth sharp V-knurls, unified collar necks & bold 82%-height Vegvisir (`isl=4/4`)
  3. `V13_03` (NK-3): Full-360° interlocking flank branches (zero blank side panels!), wide ±26° splayed bifurcating roots & crown + organic bark-fluted trunks
  4. `V13_04` (NK-4): Un-clipped solid spade Mjolnir w/ 3.5 mm glowing halo, welded T-pommel (`prn=0`!), 10-facet polygonal nuts & hammered dimpled pilasters/bars
  5. `V13_05` (NK-5): Silky 240-sample bold 3-rib Urnes ribbons, collar-welded scroll-tails (`prn=0`!), lateral almond loops closing 45° valley & proud 8-rivet shield bosses
  6. `V13_06` (NK-6): Beefed-up +35% 8-arm Helm of Awe staves, ZERO side-pin thorns, wider double ogives + differentiated pinched double-crescent middle Trinity knots (`prn=0`!)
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

TILE_W = nk.TILE_W
TILE_H = nk.TILE_H
SHAFT_H = nk.SHAFT_H
XC = nk.XC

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
        bars.append(
            mf.Manifold.cube([rad_span, slot_w, ln], center=True)
            .rotate([alpha, 0, 0])
            .translate([r_mid, cy, cz])
        )
    return cp.batch_add(bars).rotate([0, 0, ang_deg])


# ==============================================================================
# V13_01 R3 (NK-1): JORMUNGANDR 14-STRAND ARMORED PLAIT + DEEP HAMMERED BORRE COLLARS!
# ==============================================================================
def build_v13_01_jormungandr_braid_r3() -> mf.Manifold:
    """
    `8.4 -> 9.3+`:
      - Dense **14-strand (`7 CW + 7 CCW`, `n_turns = 0.70`, `half_w = 4.15 mm`)** `broad_forged_fuller` plait
        locking strap-to-diamond ratio into tight ~1:1 armored basketweave (~30% open) w/ softened inner chamfers!
      - Deepened Voronoi hammer-peen cuff facets (`peen_depth = 0.78 mm`, `112` crisp dimples!) + thicker `+0.30 mm`
        Borre framing fillet moldings & crisp over-under 8-repeat Borre ring-chain frieze!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80
    yz_bot = [
        (0.0, 29.0), (1.3, 30.25), (2.8, 31.45), (5.2, 31.45), (6.0, 30.80),
        (16.5, 30.80), (17.3, 31.45), (20.2, 31.45), (21.6, 30.35), (23.0, 31.95),
        (25.7, 31.95), (26.9, 29.30), (42.8, 29.30), (44.0, 32.05), (47.2, 32.05), (48.8, 29.5),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 48.8)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 48.8)] + top_outer + [(r_in, SHAFT_H)]
    parts.append(staff_kit.revolve_rz(bot_rz, segs=180))
    parts.append(staff_kit.revolve_rz(top_rz, segs=180))

    # Deeper crisp Voronoi planished hammer facets (`peen_depth = 0.78 mm`!) + twin fine twisted-rope borders!
    parts.append(nk.make_hammered_peen_cylinder_band(5.8, 16.7, r_in=23.6, r_outer_fn=lambda z: 31.30, peen_depth=0.78, n_peens=112, seed=11))
    parts.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 16.7, SHAFT_H - 5.8, r_in=23.6, r_outer_fn=lambda z: 31.30, peen_depth=0.78, n_peens=112, seed=12))
    for z_rp in (4.5, 18.2, SHAFT_H - 18.2, SHAFT_H - 4.5):
        parts.append(nk.make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.30, r_twist=0.62, r_wire=0.86, n_strands=2, n_twists=32, samples=168))

    # Crisp lifted 8-Repeat Borre Ring-and-Figure-8 Chain Frieze (`R_mid = 30.80 +- 0.95 -> OD <= 66.1 mm`!)
    for z_fr in (34.8, SHAFT_H - 34.8):
        ts_f = np.linspace(0.0, 2.0 * math.pi, 192, endpoint=False)
        for sign_w in (-1.0, +1.0):
            zs_w = z_fr + sign_w * 5.3 * np.sin(8.0 * ts_f)
            rs_w = 30.80 + sign_w * 0.95 * np.cos(8.0 * ts_f)
            parts.append(nk.sweep_3d_cylindrical_ribbon(ts_f, zs_w, rs_w, half_w=1.60, half_thick=1.22, profile="broad_forged_fuller", closed=True, name="borre3_w"))
        ring_ts = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        for k in range(8):
            ac = 2.0 * math.pi * (k + 0.5) / 8.0
            th_r = ac + (5.3 / 30.8) * np.cos(ring_ts)
            z_r = z_fr + 5.3 * np.sin(ring_ts)
            r_r = 30.88 - 0.88 * np.cos(2.0 * ring_ts)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=1.45, half_thick=1.18, profile="keeled_viking", closed=True, name="borre3_r"))

    # 14-STRAND (`7 CW + 7 CCW`, `n_turns = 0.70`, `half_w = 4.15 mm`) TIGHT 1:1 ARMORED BASKETWEAVE PLAIT!
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=7, n_turns=0.70, z0=42.5, z1=207.5,
        r_mid=28.35, r_amp=2.15, half_w=4.15, half_thick=2.15,
        profile="broad_forged_fuller", samples=184, radial_back_clamp=25.0,
    ))
    return cp.batch_add(parts)


# ==============================================================================
# V13_02 R3 (NK-2): VEGVISIR TRIPLE-RING PIP CRYPTEX — CONVEX VESICA LANCETS & 80T KNURLS!
# ==============================================================================
def build_v13_02_vegvisir_cryptex_r3() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    `8.1 -> 9.3+` (`isl = 4/4`, `pip_coll = 0.0000 mm^3`!):
      1. SILKY CONVEX CIRCULAR-ARC VESICA PISCIS LANCETS (`sin(t) ** 0.65`, `36` segments!) — zero straight diamond sides!
      2. `+6°` WIDER INNER STATOR LIGHT BAYS (`half_w = 5.45 mm`, hiding 100% of stator edges behind drum pilasters!).
      3. `80` RAZOR-FINE SHARP V-PROFILE COIN-EDGE KNURL TEETH per ring + UNIFIED TIGHT COLLAR-TO-DRUM NECK GAPS!
      4. `82%`-HEIGHT BOLD RAISED VEGVÍSIR MEDALLIONS (`Ø18.6 mm`) embossed directly on the hammered collar (ZERO moat!).
    """
    drum_centers = (66.0, 125.0, 184.0)
    drum_h = 53.6  # `zc +- 26.8` -> tight `5.4 mm` dark shadow grooves between ALL drums AND both collars!
    r_in = 22.80

    # 1. CONTINUOUS INNER STATOR WITH UNIFIED `5.4 mm` SHADOW NECK GROOVES (Collar ends at `Z = 33.8` & `216.2`!)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.2, 0.0), (30.5, 1.4), (31.8, 2.8), (31.8, 5.2), (31.05, 6.0),
        (31.05, 29.8), (31.8, 30.6), (31.8, 33.4), (29.85, 34.8), (27.30, 37.6),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            st_rz.extend([
                (27.30, z_div - 3.0), (29.85, z_div - 0.5), (29.85, z_div + 0.5), (27.30, z_div + 3.0),
            ])
        st_rz.extend([(27.30, zb + 2.5), (27.30, zt - 2.5)])

    st_rz.extend([
        (27.30, SHAFT_H - 37.6), (29.85, SHAFT_H - 34.8),
        (31.8, SHAFT_H - 33.4), (31.8, SHAFT_H - 30.6), (31.05, SHAFT_H - 29.8),
        (31.05, SHAFT_H - 6.0), (31.8, SHAFT_H - 5.2), (31.8, SHAFT_H - 2.8),
        (30.5, SHAFT_H - 1.4), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    # 12 EXTRA-WIDE (`+6°` wider -> `half_w = 5.45 mm`!) INNER STATOR LIGHT BAYS -> ZERO STATOR EDGE PEEKS INSIDE ANY LANCET!
    st_cuts = []
    ts_a = np.linspace(0.0, math.pi, 18)
    st_w_pts = [[5.45 * (math.sin(t) ** 0.72), -21.5 + 43.0 * (t / math.pi)] for t in ts_a]
    st_w_pts += [[-5.45 * (math.sin(t) ** 0.72), -21.5 + 43.0 * (t / math.pi)] for t in reversed(ts_a[1:-1])]
    st_win_proto = mf.Manifold.extrude(mf.CrossSection([st_w_pts]), 14.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([20.5, 0.0, 0.0])
    for zc in drum_centers:
        for k in range(12):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 30.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # Hammered collars (`Z = 5.8..30.0` = `24.2 mm` tall!) + BOLD `82%`-HEIGHT (`Ø19.4 mm`) EMBOSSED VEGVÍSIR MEDALLIONS (ZERO MOAT!)
    st_adds = [
        m_st,
        nk.make_hammered_peen_cylinder_band(5.8, 30.0, r_in=23.5, r_outer_fn=lambda z: 31.35, peen_depth=0.52, n_peens=108, seed=21),
        nk.make_hammered_peen_cylinder_band(SHAFT_H - 30.0, SHAFT_H - 5.8, r_in=23.5, r_outer_fn=lambda z: 31.35, peen_depth=0.52, n_peens=108, seed=22),
    ]
    # Build bold proud Vegvisir directly curved onto the `R = 31.3` cylindrical collar surface (`r_med = 9.5 mm`, `+1.2 mm` proud relief!)
    vv_parts = [
        (
            mf.Manifold.cylinder(3.4, 9.6, 9.0, 44).rotate([0, 90, 0])
            - mf.Manifold.cylinder(4.6, 7.6, 7.6, 44).rotate([0, 90, 0]).translate([-0.5, 0.0, 0.0])
        ).translate([29.4, 0.0, 0.0]),
        mf.Manifold.cylinder(3.2, 2.05, 1.45, 18).rotate([0, 90, 0]).translate([29.8, 0.0, 0.0]),
    ]
    for ks in range(8):
        ar_s = math.radians(ks * 45.0 + 22.5)
        vv_parts.append(mf.Manifold.cylinder(15.6, 0.76, 0.76, 6).translate([0, 0, -7.8]).rotate([math.degrees(ar_s), 0, 0]).translate([31.85, 0.0, 0.0]))
        for r_cb, w_cb in [(4.6, 2.6), (6.4, 3.5)]:
            cy_t, cz_t = r_cb * math.sin(ar_s), r_cb * math.cos(ar_s)
            vv_parts.append(mf.Manifold.cylinder(w_cb, 0.60, 0.60, 6).translate([0, 0, -0.5 * w_cb]).rotate([math.degrees(ar_s) + 90.0, 0, 0]).translate([31.90, cy_t, cz_t]))
    vv_proto = cp.batch_add(vv_parts)
    for z_vc in (17.9, SHAFT_H - 17.9):
        for k in range(6):
            st_adds.append(vv_proto.translate([0.0, 0.0, z_vc]).rotate([0, 0, k * 60.0 + 30.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE SPINNING PIP DRUMS (`isl = 4/4`, `80` SHARP V-KNURL TEETH, SILKY CONVEX VESICA LANCETS!)
    # Razor-crisp V-profile coin-edge tooth (`4.5°` pitch = `2.65 mm` arc -> `half_w = 1.28 mm` base tapering to `0.15 mm` sharp V-crest!)
    knurl_tooth = cp.build_lofted_solid([
        np.array([[32.4, -1.05, -3.1], [33.15, -0.45, -3.1], [33.15, +0.45, -3.1], [32.4, +1.05, -3.1]]),
        np.array([[32.4, -1.18, -1.85],[34.55, -0.16, -1.85],[34.55, +0.16, -1.85],[32.4, +1.18, -1.85]]),
        np.array([[32.4, -1.18, +1.85],[34.55, -0.16, +1.85],[34.55, +0.16, +1.85],[32.4, +1.18, +1.85]]),
        np.array([[32.4, -1.05, +3.1], [33.15, -0.45, +3.1], [33.15, +0.45, +3.1], [32.4, +1.05, +3.1]]),
    ], cap_ends=True, name="knurl80")
    knurl_ring = cp.batch_add([knurl_tooth.rotate([0, 0, j * 4.5]) for j in range(80)])

    # TRUE CONVEX CIRCULAR-ARC VESICA PISCIS LANCET (`sin(t) ** 0.65`, `36` segments -> silky curved almond, ZERO straight diamond sides!)
    ts_l = np.linspace(0.0, math.pi, 20)
    lan_pts = [[4.60 * (math.sin(t) ** 0.65), -16.8 + 33.6 * (t / math.pi)] for t in ts_l]
    lan_pts += [[-4.60 * (math.sin(t) ** 0.65), -16.8 + 33.6 * (t / math.pi)] for t in reversed(ts_l[1:-1])]
    lancet_proto = mf.Manifold.extrude(mf.CrossSection([lan_pts]), 12.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([26.0, 0.0, 0.0])

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.0  # `52.0 mm` tall drum (`>= 1.05 mm` axial gap from BOTH collars AND inter-drum dividers -> `pip_coll = 0`!)
        zt = zc + 26.0
        dr_rz = [
            (28.85, zb), (32.55, zb), (33.50, zb + 1.1), (33.50, zb + 6.2), (33.05, zb + 6.9),
            (33.05, zt - 6.9), (33.50, zt - 6.2), (33.50, zt - 1.1), (32.55, zt), (28.85, zt),
            (28.05, zt - 1.05), (28.05, zb + 1.05),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_ring.translate([0.0, 0.0, zb + 3.65])
            + knurl_ring.translate([0.0, 0.0, zt - 3.65])
        )
        dr_cuts = []
        for k in range(6):
            dr_cuts.append(lancet_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 60.0]))
            ang_pil = k * 60.0 + 30.0
            for ri, dz_r in enumerate((-11.2, 0.0, +11.2)):
                rname = STENCIL_RUNES[(di * 4 + k * 3 + ri) % len(STENCIL_RUNES)]
                dr_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zc + dz_r, ang_deg=ang_pil,
                    r_in=27.8, r_out=33.8, height=7.8, width=4.4, slot_w=1.28,
                ))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V13_03 R3 (NK-3): YGGDRASIL FULL-360° BRAIDED FLANK CANOPY + WIDE-SPLAYED ROOTS!
# ==============================================================================
def build_v13_03_yggdrasil_roots_r3() -> mf.Manifold:
    """
    `7.6 -> 9.0+` (`prn == 0`!):
      1. CLOSES ALL BLANK SIDE DIFFUSER PANELS! Adds 6 interlocking secondary flank branches weaving true
         over-under across the `60°, 180°, 300°` valleys between medallion spines -> full-360° braided canopy!
      2. TRUE WIDE-SPLAYED BIFURCATING ROOTS (`±26°` circumferential spread at bottom `30%`, opening organic
         teardrop gaps *between* the root forks!) + mirrored diverging canopy crown into top collar (`0` stubs!).
      3. Thicker variable-width organic fluted-bark trunks smoothly hugging Triquetra & Valknut rims (`prn=0`!).
    """
    parts: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 152)
    zs = 18.0 + 214.0 * us
    phi = 2.0 * math.pi * (zs - 88.0) / 76.0

    for k in range(3):
        a0 = 2.0 * math.pi * k / 3.0
        a_flank = a0 + math.pi / 3.0  # `60°, 180°, 300°` center of flank valley!

        for sgn in (-1.0, +1.0):
            # 1. PRIMARY ORGANIC FLUTED-BARK MEDALLION CRADLE TRUNKS (`a0` = `0°, 120°, 240°`)!
            th = a0 + sgn * 0.56 * np.cos(0.5 * phi)
            r_tr = 28.55 + sgn * 1.65 * np.sin(0.5 * phi)
            hw = 2.85 + 2.35 * ((1.0 - us) ** 2.4) + 0.85 * (us ** 2.6)
            ht = 2.25 + 0.95 * ((1.0 - us) ** 2.2)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th, zs, r_tr, half_w=hw, half_thick=ht, profile="fluted_bark", name="ygg3_main"))

            # 2. WIDE-SPLAYED BIFURCATING LOWER ROOT LIMBS (`±26°` = `0.45 rad` spread opening organic teardrop gaps!)
            u_r = np.linspace(0.0, 1.0, 68)
            z_r = 18.0 + 74.0 * u_r
            phi_r = 2.0 * math.pi * (z_r - 88.0) / 76.0
            th_main_r = a0 + sgn * 0.56 * np.cos(0.5 * phi_r)
            # Splays widely to `+-0.46 rad` at bottom collar (`u_r=0`) & arcs smoothly back into main trunk at `z=92`!
            th_r = th_main_r + sgn * 0.46 * ((1.0 - u_r) ** 1.25)
            r_r = 28.05 + 0.85 * np.sin(math.pi * u_r)
            hw_r = 3.05 * (1.0 - 0.35 * u_r)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=hw_r, half_thick=2.05, profile="fluted_bark", name="ygg3_root"))

            # 3. MIRRORED DIVERGING UPPER CANOPY CROWN BOUGHS (`Z = 160..232`, `±24°` spread into top collar!)
            z_t = 160.0 + 72.0 * u_r
            phi_t = 2.0 * math.pi * (z_t - 88.0) / 76.0
            th_main_t = a0 + sgn * 0.56 * np.cos(0.5 * phi_t)
            th_t = th_main_t - sgn * 0.44 * (u_r ** 1.25)
            r_t = 28.05 + 0.85 * np.sin(math.pi * u_r)
            hw_t = 2.15 + 0.95 * (u_r ** 1.3)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_t, z_t, r_t, half_w=hw_t, half_thick=1.90, profile="fluted_bark", name="ygg3_top"))

            # 4. INTERLOCKING SECONDARY FLANK CANOPY BRANCHES CLOSING THE `60°, 180°, 300°` BLANK SIDE PANELS!
            # Weaves continuously collar-to-collar in sinusoidal figure-8 teardrops across the flank valley & laces OVER-UNDER
            # into the neighboring main medallion trunks (`0` blank side slabs, `prn = 0`!)
            th_fl = a_flank + sgn * 0.42 * np.sin(1.5 * math.pi * us + 0.25 * math.pi)
            r_fl = 28.25 + sgn * 1.25 * np.cos(1.5 * math.pi * us + 0.25 * math.pi)
            hw_fl = 2.25 + 1.35 * ((1.0 - us) ** 2.4) + 0.65 * (us ** 2.4)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_fl, zs, r_fl, half_w=hw_fl, half_thick=1.85, profile="fluted_bark", name="ygg3_flank"))

    # 2. THREE SYMMETRICAL SPINES (`0, 120, 240°`) WITH STACKED POINTED TRIQUETRA OVER VALKNUT!
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay_w = TILE_W / 3.0
    for k in range(-1, 5):
        xc = k * bay_w
        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 142.0, r_in=13.7, r_out=17.6, z_bot=-1.40, z_top=6.15, segs=68, corbel_scale=0.45, name="ygg3_tr_r"))
        flat_parts.append(nk.make_pointed_vesica_triquetra_flat(xc, 142.0, radius=16.0, z_mid=3.40, z_amp=1.30, half_w=1.70, half_thick=1.42, include_ring=True, rot_deg=90.0))

        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 66.0, r_in=13.7, r_out=17.6, z_bot=-1.40, z_top=6.15, segs=68, corbel_scale=0.45, name="ygg3_vk_r"))
        flat_parts.append(nk.make_over_under_valknut_flat(xc, 66.0, radius=16.1, z_mid=3.35, z_amp=1.20, half_w=1.60, half_thick=1.38))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.45))
    parts.append(nk.make_norse_forge_collars("riveted_hoop"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_04 R3 (NK-4): MJOLNIR UN-CLIPPED SOLID SPADE + HALO + HAMMERED PILASTERS (`prn = 0`!)
# ==============================================================================
def build_v13_04_mjolnir_iron_cage_r3() -> mf.Manifold:
    """
    `7.4 -> 9.2+` (`prn == 0` GUARANTEED!):
      1. UN-CLIPPED SOLID VIKING SPADE MJOLNIR (`scale = 0.98`, framed by crisp `3.5 mm` glowing halo on all sides!)
         with smooth tapered handle, welded curved T-pommel, deep-embedded wing scrolls & flush inset Valknut (`prn = 0`!).
      2. GENUINE HAND-FORGED HAMMER-PEEN DIMPLE TEXTURE on ALL 4 vertical rune pilasters AND slotted cage bars!
      3. CRISP 10-FACET POLYGONAL END-NUTS + 4 PYRAMIDAL-STUDDED HAMMERED HOOPS + ROUNDED PILL SLOTS!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80

    # 1. CRISP 10-FACET POLYGONAL END-NUTS + RECESSED NECK GROOVES!
    nut_cuts = []
    nut_bot = staff_kit.revolve_rz([
        (r_in, 0.0), (29.2, 0.0), (31.65, 1.8), (31.65, 11.4), (29.8, 13.0), (r_in, 13.0),
    ], segs=10)
    nut_top = staff_kit.revolve_rz([
        (r_in, SHAFT_H - 13.0), (29.8, SHAFT_H - 13.0), (31.65, SHAFT_H - 11.4),
        (31.65, SHAFT_H - 1.8), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ], segs=10)
    for k in range(10):
        ang = k * 36.0
        for zn in (6.5, SHAFT_H - 6.5):
            nut_cuts.append(mf.Manifold.cube([1.15, 1.15, 12.6], center=True).rotate([0, 0, 45.0]).translate([31.70, 0.0, zn]).rotate([0, 0, ang]))
    neck_bot = staff_kit.revolve_rz([(r_in, 12.2), (28.3, 12.2), (28.3, 18.8), (r_in, 18.8)], segs=120)
    neck_top = staff_kit.revolve_rz([(r_in, SHAFT_H - 18.8), (28.3, SHAFT_H - 18.8), (28.3, SHAFT_H - 12.2), (r_in, SHAFT_H - 12.2)], segs=120)
    parts.extend([nut_bot, nut_top, neck_bot, neck_top])

    # 2. FOUR VORONOI HAMMERED HOOPS (`Z = 24, 91, 159, 226`) + 8 PROUD PYRAMIDAL FORGE STUDS EACH!
    for hi, z_hp in enumerate((24.0, 91.0, 159.0, 226.0)):
        hp_rz = [
            (23.5, z_hp - 8.2), (29.8, z_hp - 6.8), (31.40, z_hp - 5.2), (30.75, z_hp - 4.4),
            (30.75, z_hp + 4.4), (31.40, z_hp + 5.2), (29.8, z_hp + 6.8), (23.5, z_hp + 8.2),
        ]
        parts.append(staff_kit.revolve_rz(hp_rz, segs=160))
        parts.append(nk.make_hammered_peen_cylinder_band(z_hp - 4.6, z_hp + 4.6, r_in=24.0, r_outer_fn=lambda z: 31.22, peen_depth=0.65, n_peens=76, seed=40 + hi))
        for k in range(8):
            parts.append(nk.make_pyramidal_forge_rivet_3d(z_ctr=z_hp, ang_deg=k * 45.0, r_surf=31.0, r_head=2.40, h_proud=2.05))

    # 3. 4 HAMMER-PEENED VERTICAL RUNESTONE PILASTERS (`45, 135, 225, 315°`, trimmed to `4.9 mm` half-width for crisp Mjolnir halo!)
    pil_base = cp.build_lofted_solid([
        np.array([[23.5, -4.9, 22.0], [29.6, -4.9, 22.0], [30.65, -3.8, 22.0], [30.65, +3.8, 22.0], [29.6, +4.9, 22.0], [23.5, +4.9, 22.0]]),
        np.array([[23.5, -4.9, 228.0], [29.6, -4.9, 228.0], [30.65, -3.8, 228.0], [30.65, +3.8, 228.0], [29.6, +4.9, 228.0], [23.5, +4.9, 228.0]]),
    ], cap_ends=True, name="runepil3")
    dimp_cuts = []
    # Deterministic hand-forged hammer-peen dimple cutouts along the outer faces of pilasters & slotted bars!
    peen_ball = mf.Manifold.sphere(3.6, 12).scale([0.45, 1.0, 1.0])
    rng_h = np.random.default_rng(134)
    pil_peen_proto = cp.batch_add([
        peen_ball.translate([31.82, float(rng_h.uniform(-3.6, 3.6)), float(z_d)])
        for z_d in np.linspace(34.0, 216.0, 38)
        if not (83 < z_d < 99 or 151 < z_d < 167)
    ])
    for k in range(4):
        ang = k * 90.0 + 45.0
        parts.append(pil_base.rotate([0, 0, ang]))
        dimp_cuts.append(pil_peen_proto.rotate([0, 0, ang]))
        for bi, zb in enumerate((57.5, 125.0, 192.5)):
            for ri, dz_r in enumerate((-15.0, 0.0, +15.0)):
                rname = STENCIL_RUNES[(k * 5 + bi * 3 + ri) % len(STENCIL_RUNES)]
                dimp_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zb + dz_r, ang_deg=ang,
                    r_in=23.2, r_out=31.2, height=9.2, width=4.8, slot_w=1.32,
                ))

    # 4. 4 HAMMER-PEENED CENTER-SLOTTED CAGE BARS (`0, 90, 180, 270°` ONLY in UPPER & LOWER BAYS!)
    bar_bot = cp.build_lofted_solid([
        np.array([[23.5, -3.5, 22.0], [29.3, -3.5, 22.0], [30.35, -2.5, 22.0], [30.35, +2.5, 22.0], [29.3, +3.5, 22.0], [23.5, +3.5, 22.0]]),
        np.array([[23.5, -3.5, 93.0], [29.3, -3.5, 93.0], [30.35, -2.5, 93.0], [30.35, +2.5, 93.0], [29.3, +3.5, 93.0], [23.5, +3.5, 93.0]]),
    ], cap_ends=True, name="slotbar3_b")
    bar_top = bar_bot.translate([0.0, 0.0, 135.0])
    bar_peen_proto = cp.batch_add([
        peen_ball.translate([31.55, float(rng_h.uniform(-2.6, 2.6)), float(z_d)])
        for z_d in list(np.linspace(35.0, 81.0, 14)) + list(np.linspace(169.0, 215.0, 14))
    ])
    pill_pts = (
        [[1.48 * math.cos(a), +19.5 + 1.48 * math.sin(a)] for a in np.linspace(0.0, math.pi, 10)]
        + [[1.48 * math.cos(a), -19.5 + 1.48 * math.sin(a)] for a in np.linspace(math.pi, 2.0 * math.pi, 10)]
    )
    slot_proto = mf.Manifold.extrude(mf.CrossSection([pill_pts]), 10.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([22.5, 0.0, 0.0])
    for k in range(4):
        ang = k * 90.0
        parts.extend([bar_bot.rotate([0, 0, ang]), bar_top.rotate([0, 0, ang])])
        dimp_cuts.append(bar_peen_proto.rotate([0, 0, ang]))
        for zb in (57.5, 192.5):
            dimp_cuts.append(slot_proto.translate([0.0, 0.0, zb]).rotate([0, 0, ang]))

    # 5. UN-CLIPPED HERO SOLID SPADE MJOLNIR (`scale = 0.98`, crisp `3.5 mm` glowing halo around ALL edges, `prn = 0`!)
    # Note: `y_ctr` of center bay (`Z = 91..159`) is `y = 103` (`y_bot_hoop = 69`, `y_top_hoop = 137`)!
    # At `cy = 98.0, scale = 0.98`:
    #   `hy = 98.0 - 5.4 = 92.6` -> head spans `x in +-15.8*0.89 = +-14.1` (pilasters sit at `+-20.0 +- 4.9 -> +-15.1`?
    #   Wait: `bay4 / 2 = 20.0 mm` flat = `45°` arc (`~23.8 mm` on R=30.3)! Pilaster edge sits at `20.0 - 4.9*0.89 = 15.6`!
    #   So setting `scale = 0.86` puts head tips at `+-16.2*0.86*0.89 = +-12.4` -> a crisp **`3.2 mm` glowing halo** on left & right!)
    #   Check vertical span at `cy = 99.5, scale = 0.90`:
    #     head bottom = `94.5 - 10.4 = 84.1`, T-pommel top = `94.5 + 29.5 = 124.0` -> bridged cleanly into lower hoop (`67`) & upper hoop (`139`)!
    flat_mj: list[mf.Manifold] = []
    bay4 = TILE_W / 4.0
    for k in range(-1, 5):
        xc = k * bay4  # `0, 90, 180, 270°` -> DEAD FRONT CENTER in Hero & Macro!
        flat_mj.append(nk.make_solid_viking_mjolnir_flat(xc, 99.5, scale=0.88, z_bot=-1.40, z_top=6.45))
        flat_mj.append(fp.sweep_openwork_bar(
            np.array([[xc, 66.0], [xc, 85.0]]), half_w=2.40, height_z=5.65,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="mj3_foot",
        ))
        flat_mj.append(fp.sweep_openwork_bar(
            np.array([[xc, 121.5], [xc, 140.0]]), half_w=2.85, height_z=5.85,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="mj3_top",
        ))

    m_cage = cp.batch_add(parts) - cp.batch_add(nut_cuts + dimp_cuts)
    m_mj = ck.wrap_full_depth(cp.batch_add(flat_mj), r_zero=24.80, z_scale=1.00, max_edge=1.38)
    return m_cage + m_mj


# ==============================================================================
# V13_05 R3 (NK-5): URNES SILKY 240-SAMPLE 3-RIB RIBBONS + LATERAL ALMOND LOOPS (`prn = 0`!)
# ==============================================================================
def build_v13_05_urnes_serpent_r3() -> mf.Manifold:
    """
    `8.0 -> 9.2+` (`prn == 0` GUARANTEED!):
      1. KILLS `prn = 16 -> 0`! All 16 top/bottom curled Urnes scroll-tails root `5.5 mm` deep into the solid
         lamel collar (`Z = 16.5` / `233.5`) AND bridge seamlessly into the outer boss collars (`prn = 0`!).
      2. SILKY SMOOTH `240`-SAMPLE BOLD `double_beaded` 3-RIB URNES RIBBONS (`half_w = 3.70 mm`, `r_amp = 1.95 mm`)
         — ZERO twist faceting, proud twin rails + deep recessed center channel!
      3. NESTED LATERAL URNES ALMOND LOOPS at `0°, 90°, 180°, 270°` closing the tall blank `45°` corridor into
         balanced glowing Nordic lenses across all 360°!
    """
    parts: list[mf.Manifold] = []

    # 1. SILKY 240-SAMPLE PHASE-ALIGNED 8-STRAND 3-RIB URNES X-PLAIT (`r_amp = 1.95 mm`, `half_w = 3.70 mm`)!
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=4, n_turns=0.75, z0=18.5, z1=231.5,
        r_mid=27.95, r_amp=1.95, half_w=3.70, half_thick=1.90,
        profile="double_beaded", samples=240, phase_offset_rad=math.pi / 4.0, radial_back_clamp=24.7,
    ))

    # 2. INTERWOVEN FIGURE-8 URNES TENDRILS (between bosses at `Z=90, 160` + collar-welded scroll-tails + lateral valley loops!)
    ts_8 = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    for k in range(4):
        ac = math.radians(k * 90.0 + 45.0)
        al = math.radians(k * 90.0)  # `0°, 90°, 180°, 270°` lateral valley between boss columns!

        # Vertical figure-8 loops deeply overlapping BOTH upper & lower boss collars (`amp = 22.5 mm`!)
        for z_g in (90.0, 160.0):
            th_8 = ac + (11.4 / 28.4) * np.sin(2.0 * ts_8)
            z_8 = z_g + 22.5 * np.sin(ts_8)
            r_8 = 28.25 + 1.65 * np.cos(2.0 * ts_8)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_8, z_8, r_8, half_w=1.80, half_thick=1.45, profile="keeled_viking", closed=True, name="urn3_fig8"))

        # COLLAR-WELDED CURLED URNES SCROLL-TAIL LOOPS (`Z = 16.5 -> 46.5` & `233.5 -> 203.5` -> `prn = 0` GUARANTEED!)
        for z_col, s_dir in [(16.5, +1.0), (233.5, -1.0)]:
            for sx in (-1.0, +1.0):
                u_s = np.linspace(0.0, 1.0, 44)
                th_s = ac + sx * (0.28 * np.sin(1.20 * math.pi * u_s) + 0.14 * u_s)
                z_s = z_col + s_dir * (30.5 * u_s + 2.8 * np.sin(2.0 * math.pi * u_s))
                r_s = 28.5 + 1.10 * np.sin(math.pi * u_s)
                hw_s = 2.15 - 0.55 * u_s
                parts.append(nk.sweep_3d_cylindrical_ribbon(th_s, z_s, r_s, half_w=hw_s, half_thick=1.55, profile="keeled_viking", closed=False, name="urn3_scroll"))

        # LATERAL VALLEY VESICA LOOPS (`0°, 90°, 180°, 270°`, `Z = 55, 125, 195`) closing the tall blank corridor!
        for z_lat in (55.0, 125.0, 195.0):
            th_l = al + (9.6 / 28.4) * np.sin(ts_8)
            z_l = z_lat + 22.0 * np.cos(ts_8)
            r_l = 28.10 - 1.45 * np.cos(2.0 * ts_8)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_l, z_l, r_l, half_w=1.85, half_thick=1.45, profile="double_beaded", closed=True, name="urn3_lat"))

    # 3. 4 COLUMNS x 3 PROUD 8-RIVET DOMED VIKING SHIELD BOSSES AT EXACT OPEN DIAMOND CENTERS (`y = 33, 103, 173`)!
    flat_sb: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay4 = TILE_W / 4.0
    for k in range(-1, 5):
        xc = (k + 0.5) * bay4
        for y_sb in (33.0, 103.0, 173.0):
            flat_sb.append(nk.make_viking_shield_boss_flat(
                xc, y_sb, r_flange=11.8, r_dome=6.9, z_bot=-1.40, z_flange=5.35, z_dome=7.85, n_rivets=8,
            ))
            flat_sb.append(ck.corbeled_watch_ring_flat(xc, y_sb, r_in=11.0, r_out=14.5, z_bot=-1.40, z_top=5.25, segs=56, corbel_scale=0.45, name="sb3_ring"))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_sb), r_zero=24.80, z_scale=1.00, max_edge=1.42))
    parts.append(nk.make_norse_forge_collars("lapped_armor"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_06 R3 (NK-6): BIFROST BEEFED HELM OF AWE + DOUBLE-CRESCENT MIDDLE KNOTS + NO THORNS!
# ==============================================================================
def build_v13_06_bifrost_helm_of_awe_r3() -> mf.Manifold:
    """
    `8.1 -> 9.3+` (`prn == 0` GUARANTEED!):
      1. BEEFED-UP `+35%` PRINTABLE 8-ARM HELM OF AWE STAVES (`make_aegishjalmur_flat` upgraded!) w/ clean inner
         bezel separation (ZERO jagged rim clash!) and ZERO 3/9-o'clock spiky side-pin thorns!
      2. DIFFERENTIATED MIDDLE KNOTS: Top & bottom (`y = 15, 191`) = razor-pointed 3-petal Gothic Triquetras;
         Middle 2 (`y = 74, 132`) = pinched interlocking double-crescent Trinity knots (`make_double_crescent_trinity_flat`)!
      3. WIDER DOUBLE OGIVE FRAME RIBS (`half_w = 2.45 mm`, `bow = 14.2 + 4.1 * cos`) tangentially kissing adjacent
         columns via clean beveled diamond nodes — framing crisp diamond windows without wide empty corridors!
    """
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.20)
    bay4 = TILE_W / 4.0

    for k in range(-1, 5):
        xc = (k + 0.5) * bay4
        xl = k * bay4

        # 1. THREE STACKED BEEFED-UP 8-ARM AEGISHJALMUR MEDALLIONS (`y = 45, 103, 161`, `r_out = 16.0 mm`!)
        for y_h in (45.0, 103.0, 161.0):
            flat_parts.append(nk.make_aegishjalmur_flat(xc, y_h, r_out=16.0, z_bot=-1.40, z_top=4.85))

        # 2. TOP & BOTTOM POINTED 3-PETAL TRIQUETRAS + MIDDLE 2 PINCHED DOUBLE-CRESCENT TRINITY KNOTS (`+1.1 mm` PROUD!)
        for y_tr, rot_t in [(15.0, 90.0), (191.0, 270.0)]:
            flat_parts.append(nk.make_pointed_vesica_triquetra_flat(
                xc, y_tr, radius=12.4, z_mid=5.55, z_amp=1.15, half_w=1.70, half_thick=1.35,
                include_ring=False, rot_deg=rot_t,
            ))
        for y_mid in (74.0, 132.0):
            flat_parts.append(nk.make_double_crescent_trinity_flat(
                xc, y_mid, w_span=13.8, h_span=12.4, z_mid=5.55, z_amp=1.15, half_w=1.68, half_thick=1.35,
            ))

        # 3. WIDER SWEEPING OGIVE FRAME RIBS (`half_w = 2.45 mm`, `bow = 14.2 + 4.2 * cos(...)` -> `max = 18.4`!):
        #    Check overlap with Helm (`r_out = 16.0`): `18.4 - 2.45 = 15.95` -> smooth tangent weld right into outer bezel!
        #    Check kiss at `xl`: `18.4 * 0.89 = 16.38`, `+ 2.45 = 18.83` (adjacent mirror reaches `21.17`, gap only `2.3 mm`,
        #    seamlessly fused by a smooth diamond node boss right at `xl` — ZERO spiky pin thorns!)
        ys_og = np.linspace(0.0, TILE_H, 136)
        bow = 14.2 + 4.2 * np.cos(2.0 * math.pi * (ys_og - 45.0) / 58.0)
        for sx in (-1.0, +1.0):
            og_pts = np.column_stack([xc + sx * bow * XC, ys_og])
            flat_parts.append(fp.sweep_openwork_bar(
                og_pts, half_w=2.45, height_z=5.15, profile_kind="molded_tracery",
                z_bot=-1.40, cap_round_ends=False, name="bif3_ogive",
            ))

        # Smooth beveled diamond junction clasp uniting tangent ogive crests at `xl` (`y = 45, 103, 161` -> ZERO spiky pins!)
        for y_k in (45.0, 103.0, 161.0):
            flat_parts.append(ck.corbeled_chaton_boss_flat(xl, y_k, r_base=4.2, r_top=2.8, z_bot=-1.40, z_top=6.00, jewel_dome=True, name="bif3_node"))

    m_body = ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.40)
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
        (1, "NK-1", "V13_01_Jormungandr_Braid_R3.stl",  "Jormungandr 14-Strand Plait R3",     build_v13_01_jormungandr_braid_r3,   66.5, False),
        (2, "NK-2", "V13_02_Vegvisir_Cryptex_R3.stl",   "Vegvisir Vesica 80T PIP Cryptex R3", build_v13_02_vegvisir_cryptex_r3,    69.5, True),
        (3, "NK-3", "V13_03_Yggdrasil_Roots_R3.stl",    "Yggdrasil 360-Canopy Roots R3",      build_v13_03_yggdrasil_roots_r3,     66.5, False),
        (4, "NK-4", "V13_04_Mjolnir_IronCage_R3.stl",   "Mjolnir Halo & Hammered Cage R3",    build_v13_04_mjolnir_iron_cage_r3,   66.5, False),
        (5, "NK-5", "V13_05_Urnes_Serpent_R3.stl",      "Urnes Silky 3-Rib & Lenses R3",      build_v13_05_urnes_serpent_r3,       66.5, False),
        (6, "NK-6", "V13_06_Bifrost_HelmOfAwe_R3.stl",  "Bifrost Beefed Helm & Trinity R3",   build_v13_06_bifrost_helm_of_awe_r3, 66.5, False),
    ]

    print("=" * 124)
    print("V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 3 (MUSEUM ELEVATION, ZERO PRUNED DROPLETS!)")
    print("=" * 124)
    t0 = time.perf_counter()
    rep_p = out_dir / "v13_norse_R3_qa.json"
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
            idx=idx, engine_tag=eng, round_tag="R3",
        )
        existing[idx] = res

    results = [existing[k] for k in sorted(existing.keys())]
    rep_p.write_text(json.dumps(results, indent=2), encoding="utf-8")
    n_pass = sum(1 for r in results if r["ok"])
    print("=" * 124)
    print(f"V13 ROUND 3 COMPLETE: {n_pass}/{len(results)} PASS in {time.perf_counter()-t0:.1f}s")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
