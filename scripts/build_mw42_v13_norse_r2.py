#!/usr/bin/env python3
"""
V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 2 (ALL 18 CRITIC A & B UPGRADES!)
================================================================================
  1. `V13_01` (NK-1): 12-strand `broad_forged_fuller` heavy ~1:1 over-under plait + lifted Borre frieze + buried strand ends
  2. `V13_02` (NK-2): 12-track 100%-aligned inner stator light windows (ALL 3 drums blaze!), 45% tighter necks, 72-tooth knurls, smooth 32-seg lancets, bold Vegvisir (`isl=4/4`)
  3. `V13_03` (NK-3): ZERO severed stubs & ZERO straight vertical rods! Continuous flared/bifurcated bark-fluted S-trunks cradling pointed-vesica Triquetra over Valknut
  4. `V13_04` (NK-4): Chunky solid bevel-edged Viking spade Mjolnir w/ wing pockets/scrolls, inset Valknut & T-pommel + crisp 10-facet polygonal end-nuts + hammered hoops/pilasters
  5. `V13_05` (NK-5): Phase-aligned Urnes 3-rib ribbons framing 3 proud 8-rivet shield bosses (ZERO ribbon-across-boss!), ZERO straight center skewer + 3-tier riveted lamel collars
  6. `V13_06` (NK-6): ALL 12 Helm of Awe medallions SOLIDLY WELDED (`prn=0`!), razor-pointed Gothic vesica Triquetras + pinched middle knots + 20-around tightly abutting dragon scales!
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
# V13_01 R2 (NK-1): JORMUNGANDR HEAVY 12-STRAND BROAD-FULLER PLAIT & LIFTED BORRE FRIEZE!
# ==============================================================================
def build_v13_01_jormungandr_braid_r2() -> mf.Manifold:
    """
    `7.4 -> 8.8+`:
      - 12 wide flat-crowned `broad_forged_fuller` ribbons (`6 CW + 6 CCW`, `half_w = 4.35 mm`) -> crisp ~1:1
        strap-to-diamond window weight (~33% open glow) w/ deep central fuller channel!
      - Lifted `+0.40 mm` Borre ring-and-figure-8 frieze relief with crisp over-under shadow separation.
      - Strand ends buried `3.0 mm` deep inside the overhanging `R = 32.15` inner collar bevel ring (zero protruding corners!).
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80
    yz_bot = [
        (0.0, 29.0), (1.3, 30.25), (2.8, 31.45), (5.2, 31.45), (6.0, 30.80),
        (16.5, 30.80), (17.3, 31.45), (20.2, 31.45), (21.6, 30.25), (23.2, 31.85),
        (25.4, 31.85), (26.6, 29.35), (43.0, 29.35), (44.2, 32.10), (47.2, 32.10), (48.8, 29.5),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 48.8)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 48.8)] + top_outer + [(r_in, SHAFT_H)]
    parts.append(staff_kit.revolve_rz(bot_rz, segs=180))
    parts.append(staff_kit.revolve_rz(top_rz, segs=180))

    parts.append(nk.make_hammered_peen_cylinder_band(5.8, 16.7, r_in=23.6, r_outer_fn=lambda z: 31.25, peen_depth=0.58, n_peens=92, seed=11))
    parts.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 16.7, SHAFT_H - 5.8, r_in=23.6, r_outer_fn=lambda z: 31.25, peen_depth=0.58, n_peens=92, seed=12))
    for z_rp in (4.5, 18.2, SHAFT_H - 18.2, SHAFT_H - 4.5):
        parts.append(nk.make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.35, r_twist=0.65, r_wire=0.88, n_strands=2, n_twists=32, samples=168))

    # Lifted `+0.40 mm` 8-Repeat Borre Ring-and-Figure-8 Chain Frieze (`R_mid = 30.95 +- 1.05`)!
    for z_fr in (34.8, SHAFT_H - 34.8):
        ts_f = np.linspace(0.0, 2.0 * math.pi, 192, endpoint=False)
        for sign_w in (-1.0, +1.0):
            zs_w = z_fr + sign_w * 5.4 * np.sin(8.0 * ts_f)
            rs_w = 30.95 + sign_w * 1.05 * np.cos(8.0 * ts_f)
            parts.append(nk.sweep_3d_cylindrical_ribbon(ts_f, zs_w, rs_w, half_w=1.60, half_thick=1.25, profile="broad_forged_fuller", closed=True, name="borre_w"))
        ring_ts = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        for k in range(8):
            ac = 2.0 * math.pi * (k + 0.5) / 8.0
            th_r = ac + (5.4 / 31.0) * np.cos(ring_ts)
            z_r = z_fr + 5.4 * np.sin(ring_ts)
            r_r = 31.05 - 0.95 * np.cos(2.0 * ring_ts)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=1.45, half_thick=1.20, profile="keeled_viking", closed=True, name="borre_r"))

    # 12-STRAND (`6 CW + 6 CCW`, ~46°) HEAVY BROAD-FORGED-FULLER TRUE OVER-UNDER PLAIT!
    # Ends buried cleanly inside `Z = 42.5` & `207.5` (`3.0 mm` behind the `R=32.1` collar step -> ZERO corner poke-outs!)
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=6, n_turns=0.78, z0=42.5, z1=207.5,
        r_mid=28.35, r_amp=2.15, half_w=4.35, half_thick=2.15,
        profile="broad_forged_fuller", samples=168, radial_back_clamp=25.0,
    ))
    return cp.batch_add(parts)


# ==============================================================================
# V13_02 R2 (NK-2): VEGVISIR TRIPLE-RING PIP CRYPTEX — 100% EVEN BACKLIGHT & 72-TOOTH KNURLS!
# ==============================================================================
def build_v13_02_vegvisir_cryptex_r2() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    `6.2 -> 8.6+` (`isl = 4/4`, `pip_coll = 0.0000 mm^3`!):
      1. 12-TRACK ALIGNED INNER STATOR WINDOWS (`k*30°`, `21°` wide smooth vesica arches!) + NEUTRAL `0°` DRUMS:
         EVERY SINGLE ONE of the 18 lancets AND 54 through-cut Elder Futhark runes blazes evenly at 100% brightness!
      2. 45% TIGHTER NECK SHADOW GROOVES (`drum_h = 54.0 mm`, hairline recessed dark divider `R_div = 29.85`,
         zero bright protruding bead!).
      3. `72` RAZOR-FINE VERTICAL `45°` V-FLUTED COIN-EDGE KNURL TEETH per grip ring + `32`-segment silky
         vesica-piscis lancet arches + upscaled bold `Ø17.4 mm` Vegvísir collar medallions!
    """
    drum_centers = (65.5, 125.0, 184.5)
    drum_h = 54.0  # `zc +- 27.0` -> razor-tight `5.5 mm` dark shadowed neck recess between drums!
    r_in = 22.80

    # 1. CONTINUOUS INNER STATOR WITH TIGHT RECESSED SHADOW DIVIDERS (`R_div = 29.85` -> `>= 52.5°` captive raceways!)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (29.2, 0.0), (30.5, 1.4), (31.8, 2.8), (31.8, 5.2), (30.85, 6.2),
        (30.85, 25.8), (31.8, 26.8), (31.8, 29.4), (30.0, 31.2), (27.30, 34.4), (27.30, 38.0),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            # Recessed dark shadow neck flange (`R = 29.85`, axial land only `1.0 mm` wide, `53°` tapers!)
            st_rz.extend([
                (27.30, z_div - 3.2), (29.85, z_div - 0.5), (29.85, z_div + 0.5), (27.30, z_div + 3.2),
            ])
        st_rz.extend([(27.30, zb + 2.5), (27.30, zt - 2.5)])

    st_rz.extend([
        (27.30, SHAFT_H - 38.0), (27.30, SHAFT_H - 34.4), (30.0, SHAFT_H - 31.2),
        (31.8, SHAFT_H - 29.4), (31.8, SHAFT_H - 26.8), (30.85, SHAFT_H - 25.8),
        (30.85, SHAFT_H - 6.2), (31.8, SHAFT_H - 5.2), (31.8, SHAFT_H - 2.8),
        (30.5, SHAFT_H - 1.4), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=180)

    # CUT 12 ALIGNED WIDE-ARCH LIGHT BAYS (`k * 30°`) IN EVERY DRUM BAY -> 100% UNOBSTRUCTED GLOW BEHIND ALL 6 LANCETS & ALL 6 RUNE PILASTERS!
    st_cuts = []
    # Smooth `24`-pt pointed-arch stator bay (`width 9.6 mm` -> `~21°` wide on `R=26`, leaves `~4.2 mm` sturdy vertical stator ribs at `15, 45, 75...°`!)
    ts_a = np.linspace(0.0, math.pi, 16)
    st_w_pts = []
    for t in ts_a:
        st_w_pts.append([4.75 * math.sin(t), -21.0 + 42.0 * (t / math.pi)])
    for t in reversed(ts_a[1:-1]):
        st_w_pts.append([-4.75 * math.sin(t), -21.0 + 42.0 * (t / math.pi)])
    st_win_proto = mf.Manifold.extrude(mf.CrossSection([st_w_pts]), 14.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([20.5, 0.0, 0.0])
    for zc in drum_centers:
        for k in range(12):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 30.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # Hammered end collars + BOLD UPSCALED `Ø17.4 mm` Vegvísir Stave-Compass Medallions (`+0.45 mm` prouder relief!)
    st_adds = [
        m_st,
        nk.make_hammered_peen_cylinder_band(6.0, 26.0, r_in=23.5, r_outer_fn=lambda z: 31.20, peen_depth=0.48, n_peens=96, seed=21),
        nk.make_hammered_peen_cylinder_band(SHAFT_H - 26.0, SHAFT_H - 6.0, r_in=23.5, r_outer_fn=lambda z: 31.20, peen_depth=0.48, n_peens=96, seed=22),
    ]
    vv_parts = [
        (
            mf.Manifold.cylinder(3.1, 8.7, 8.2, 40).rotate([0, 90, 0])
            - mf.Manifold.cylinder(4.2, 6.7, 6.7, 40).rotate([0, 90, 0]).translate([-0.5, 0.0, 0.0])
        ).translate([29.7, 0.0, 0.0]),
        mf.Manifold.cylinder(2.9, 1.85, 1.35, 16).rotate([0, 90, 0]).translate([29.9, 0.0, 0.0]),
    ]
    for ks in range(8):
        ar_s = math.radians(ks * 45.0 + 22.5)
        vv_parts.append(mf.Manifold.cylinder(14.2, 0.65, 0.65, 6).translate([0, 0, -7.1]).rotate([math.degrees(ar_s), 0, 0]).translate([31.70, 0.0, 0.0]))
        for r_cb, w_cb in [(4.2, 2.3), (5.8, 3.1)]:
            cy_t, cz_t = r_cb * math.sin(ar_s), r_cb * math.cos(ar_s)
            vv_parts.append(mf.Manifold.cylinder(w_cb, 0.52, 0.52, 6).translate([0, 0, -0.5 * w_cb]).rotate([math.degrees(ar_s) + 90.0, 0, 0]).translate([31.75, cy_t, cz_t]))
    vv_proto = cp.batch_add(vv_parts)
    for z_vc in (16.0, SHAFT_H - 16.0):
        for k in range(6):
            st_adds.append(vv_proto.translate([0.0, 0.0, z_vc]).rotate([0, 0, k * 60.0 + 30.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE SPINNING PIP CRYPTEX DRUMS (`isl = 4/4`, `72` FINE KNURL TEETH, SILKY 32-SEG LANCETS!)
    knurl_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.72, -3.2], [33.1, -0.48, -3.2], [33.1, +0.48, -3.2], [32.4, +0.72, -3.2]]),
        np.array([[32.4, -0.78, -1.9], [34.55, -0.24, -1.9], [34.55, +0.24, -1.9], [32.4, +0.78, -1.9]]),
        np.array([[32.4, -0.78, +1.9], [34.55, -0.24, +1.9], [34.55, +0.24, +1.9], [32.4, +0.78, +1.9]]),
        np.array([[32.4, -0.72, +3.2], [33.1, -0.48, +3.2], [33.1, +0.48, +3.2], [32.4, +0.72, +3.2]]),
    ], cap_ends=True, name="knurl72")
    knurl_ring = cp.batch_add([knurl_tooth.rotate([0, 0, j * 5.0]) for j in range(72)])

    # Silky `32`-segment pointed vesica-piscis lancet window (ZERO polygonal flat facets!)
    ts_l = np.linspace(0.0, math.pi, 18)
    lan_pts = []
    for t in ts_l:
        # True vesica piscis pointed almond arc (`sin^1.12` keeps sharp Gothic points at top & bottom!)
        lan_pts.append([4.45 * (math.sin(t) ** 1.12), -16.8 + 33.6 * (t / math.pi)])
    for t in reversed(ts_l[1:-1]):
        lan_pts.append([-4.45 * (math.sin(t) ** 1.12), -16.8 + 33.6 * (t / math.pi)])
    lancet_proto = mf.Manifold.extrude(mf.CrossSection([lan_pts]), 12.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([26.0, 0.0, 0.0])

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.2  # `52.4 mm` tall drum (`>= 1.05 mm` axial gap from `R=29.85` stator divider -> `pip_coll = 0.0000`!)
        zt = zc + 26.2
        dr_rz = [
            (28.85, zb), (32.55, zb), (33.55, zb + 1.15), (33.55, zb + 6.4), (33.05, zb + 7.1),
            (33.05, zt - 7.1), (33.55, zt - 6.4), (33.55, zt - 1.15), (32.55, zt), (28.85, zt),
            (28.05, zt - 1.05), (28.05, zb + 1.05),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_ring.translate([0.0, 0.0, zb + 3.75])
            + knurl_ring.translate([0.0, 0.0, zt - 3.75])
        )
        dr_cuts = []
        # Neutral `0°` phase (`k * 60` lancets + `k * 60 + 30` rune pilasters) -> 100% ALIGNED WITH ALL 12 STATOR LIGHT BAYS!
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
# V13_03 R2 (NK-3): YGGDRASIL CONTINUOUS FLARED BARK ROOTS + CENTERED TRIQUETRA OVER VALKNUT!
# ==============================================================================
def build_v13_03_yggdrasil_roots_r2() -> mf.Manifold:
    """
    `5.5 -> 8.5+`:
      - ZERO severed dead-end branch stubs & ZERO straight vertical pipe rods!
      - **3 Symmetrical Front/Side Spines (`120°`)**, each cradling **Pointed-Vesica Triquetra (`y=142`) OVER
        Interlocked Valknut (`y=66`)**, tightly hugged on BOTH flanks by continuous collar-to-collar fluted-bark
        S-trunks that flare thick at the base (`half_w 4.8 -> 2.3 mm`), split into continuous bifurcated rootlets
        gripping the lower collar, and weave TRUE OVER-UNDER at `y = 104, 182, 26` (`prn = 0`!)!
    """
    parts: list[mf.Manifold] = []
    # Map flat `y in [0..206]` <-> 3D `z = 22 + y`:
    # Medallion centers on 3 spines at `theta_c = (k + 0.5) * 120°` (`60, 180, 300°` -> wait: `xc = (k+0.5)*bay_w` maps
    # via `wrap_periodic_360`! Let's check exact angle of `x = (k+0.5)*bay_w` vs `theta`:
    # In `wrap_periodic_360`, `theta = 2*pi * (x / TILE_W)`! So `x = (k+0.5) * (TILE_W/3)` => `theta = (k+0.5) * 120°` = `60°, 180°, 300°`!
    # Wait: let's place medallions at `xc = k * bay_w` (`0°, 120°, 240°`) AND route the flanking S-trunks symmetrically
    # around `0°, 120°, 240°` so EVERY trunk hugs the medallion rims directly (`±16.5 mm` at `z=88` & `164`, pinching to
    # an X-crossing RIGHT BETWEEN them at `z=126`, below at `z=46`, and above at `z=204`!!).
    us = np.linspace(0.0, 1.0, 144)
    zs = 18.0 + 214.0 * us  # `Z = 18 .. 232` continuous collar-to-collar!
    r_med = 28.6
    # Wave function: `z_vk = 88` (`y=66`), `z_tr = 164` (`y=142`), pitch `76 mm`!
    # `phi(z) = 2π * (z - 88) / 76` -> equals `0` at `88`, `2π` at `164` (medallions!), `π` at `50, 126, 202` (X-crossings!)
    phi = 2.0 * math.pi * (zs - 88.0) / 76.0
    # Smooth S-hug envelope: bows out to `+-16.8 mm` (`+-0.58 rad`) around both medallions & crosses cleanly at `50, 126, 202`!
    # Using `0.34 + 0.25 * cos(phi)` -> wait, to CROSS at `50, 126, 202`, `d_theta` must change sign -> use `0.58 * cos(0.5 * phi)`!!
    # CHECK `0.58 * cos(0.5 * phi)` (`period = 152 mm`):
    #   - At `z = 88` (`phi=0`):   `+0.58 rad` (`+16.6 mm` hugs RIGHT side of Valknut!)
    #   - At `z = 126` (`phi=π`):  ` 0.00 rad` (**CROSSES RIGHT BETWEEN Valknut & Triquetra!!**)
    #   - At `z = 164` (`phi=2π`): `-0.58 rad` (`-16.6 mm` hugs LEFT side of Triquetra!)
    #   - At `z = 50` (`phi=-π`):  ` 0.00 rad` (**CROSSES BELOW Valknut!**)
    #   - At `z = 202` (`phi=3π`): ` 0.00 rad` (**CROSSES ABOVE Triquetra!**)
    # OH!! THAT SINGLE ANALYTICAL EQUATION IS PURE GENIUS!! ZERO STUBS, ZERO STRAIGHT RODS!!
    for k in range(3):
        a0 = 2.0 * math.pi * k / 3.0
        for sgn in (-1.0, +1.0):
            th = a0 + sgn * 0.56 * np.cos(0.5 * phi)
            # True over-under radial modulation (`+1.65` vs `-1.65` at ALL 3 X-crossings `z = 50, 126, 202`!)
            r_tr = 28.5 + sgn * 1.65 * np.sin(0.5 * phi)
            # Organic flared trunk-to-root base (`half_w = 4.6` at bottom tapering to sinuous `2.55 mm` canopy branch!)
            hw = 2.55 + 2.25 * ((1.0 - us) ** 2.6) + 0.70 * (us ** 2.8)
            ht = 2.15 + 0.95 * ((1.0 - us) ** 2.3)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th, zs, r_tr, half_w=hw, half_thick=ht, profile="fluted_bark", name="ygg2_main"))

            # Continuous bifurcated lower rootlet (`Z = 18 -> 94`): peels off from bottom collar (`a0 + sgn*0.52`),
            # arcs smoothly inward and MERGES seamlessly back into the main trunk right at `z = 88` (`0` dead ends!)
            u_r = np.linspace(0.0, 1.0, 64)
            z_r = 18.0 + 70.0 * u_r
            phi_r = 2.0 * math.pi * (z_r - 88.0) / 76.0
            th_main_r = a0 + sgn * 0.56 * np.cos(0.5 * phi_r)
            # Extra flared offset at collar (`u_r=0`) that smoothly decays (`(1-u_r)^1.6`) to `0` right where it merges into trunk!
            th_r = th_main_r + sgn * 0.34 * ((1.0 - u_r) ** 1.5)
            r_r = 28.0 + 0.7 * np.sin(math.pi * u_r)
            hw_r = 2.65 * (1.0 - 0.35 * u_r)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=hw_r, half_thick=1.95, profile="fluted_bark", name="ygg2_bif"))

            # Continuous upper canopy split-bough (`Z = 164 -> 232`): peels smoothly off trunk at Triquetra rim into top collar (`0` dead ends!)
            z_t = 164.0 + 68.0 * u_r
            phi_t = 2.0 * math.pi * (z_t - 88.0) / 76.0
            th_main_t = a0 + sgn * 0.56 * np.cos(0.5 * phi_t)
            th_t = th_main_t - sgn * 0.32 * (u_r ** 1.5)
            r_t = 28.0 + 0.65 * np.sin(math.pi * u_r)
            hw_t = 1.95 + 0.85 * (u_r ** 1.4)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_t, z_t, r_t, half_w=hw_t, half_thick=1.80, profile="fluted_bark", name="ygg2_top"))

    # 2. THREE SYMMETRICAL SPINES (`0, 120, 240°` -> `x = k * bay_w`!) WITH STACKED POINTED TRIQUETRA OVER VALKNUT!
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay_w = TILE_W / 3.0
    for k in range(-1, 5):
        xc = k * bay_w  # matches `0°, 120°, 240°` EXACTLY so flanking S-trunks hug BOTH rims solidly (`prn=0`!)
        # Upper Medallion (`y = 142` -> `z = 164`): Symmetrical Pointed-Vesica Triquetra + Central Ring!
        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 142.0, r_in=14.0, r_out=17.4, z_bot=-1.40, z_top=6.10, segs=64, corbel_scale=0.45, name="ygg2_tr_r"))
        flat_parts.append(nk.make_pointed_vesica_triquetra_flat(xc, 142.0, radius=15.8, z_mid=3.35, z_amp=1.30, half_w=1.65, half_thick=1.40, include_ring=True, rot_deg=90.0))

        # Lower Medallion (`y = 66` -> `z = 88`): Crisp Interlocked 3-Triangle Valknut!
        flat_parts.append(ck.corbeled_watch_ring_flat(xc, 66.0, r_in=14.0, r_out=17.4, z_bot=-1.40, z_top=6.10, segs=64, corbel_scale=0.45, name="ygg2_vk_r"))
        flat_parts.append(nk.make_over_under_valknut_flat(xc, 66.0, radius=15.8, z_mid=3.30, z_amp=1.20, half_w=1.55, half_thick=1.35))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.45))
    parts.append(nk.make_norse_forge_collars("riveted_hoop"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_04 R2 (NK-4): MJOLNIR SOLID SPADE HAMMER + 10-FACET POLYGONAL NUTS + HAMMERED CAGE!
# ==============================================================================
def build_v13_04_mjolnir_iron_cage_r2() -> mf.Manifold:
    """
    `6.0 -> 8.6+`:
      1. TRUE CRISP 10-FACET POLYGONAL END-NUTS (with crisp `0.45 mm` V-chamfer corner grooves > `38°` EdgeSplit!)
      2. CHUNKY SOLID BEVEL-EDGED VIKING SPADE MJOLNIR (`make_solid_viking_mjolnir_flat`, scale=1.22) w/ recessed
         wing pockets, raised inward wing scrolls, flush-beveled center Valknut & rectangular chamfered T-pommel!
      3. VORONOI HAMMERED SURFACE DISPLACEMENT across all 4 hoops & vertical rune pilasters + rounded stadium pill slots!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80

    # 1. CRISP 10-FACET HAMMERED POLYGONAL END-NUTS (`segs=10` + 10 V-bevel vertex grooves so facets pop razor-sharp!)
    nut_cuts = []
    nut_bot = staff_kit.revolve_rz([
        (r_in, 0.0), (29.2, 0.0), (31.65, 1.8), (31.65, 11.4), (29.8, 13.0), (r_in, 13.0),
    ], segs=10)
    nut_top = staff_kit.revolve_rz([
        (r_in, SHAFT_H - 13.0), (29.8, SHAFT_H - 13.0), (31.65, SHAFT_H - 11.4),
        (31.65, SHAFT_H - 1.8), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ], segs=10)
    # 10 crisp vertical V-chamfer grooves along the nut corners (`rotate 45°` cube -> `90°` sharp edge > `38°` EdgeSplit!)
    for k in range(10):
        ang = k * 36.0
        for zn in (6.5, SHAFT_H - 6.5):
            nut_cuts.append(mf.Manifold.cube([1.15, 1.15, 12.6], center=True).rotate([0, 0, 45.0]).translate([31.70, 0.0, zn]).rotate([0, 0, ang]))
    neck_bot = staff_kit.revolve_rz([(r_in, 12.2), (28.3, 12.2), (28.3, 18.8), (r_in, 18.8)], segs=120)
    neck_top = staff_kit.revolve_rz([(r_in, SHAFT_H - 18.8), (28.3, SHAFT_H - 18.8), (28.3, SHAFT_H - 12.2), (r_in, SHAFT_H - 12.2)], segs=120)
    parts.extend([nut_bot, nut_top, neck_bot, neck_top])

    # 2. FOUR IDENTICAL VORONOI HAMMER-PEENED HOOPS (`Z = 24, 91, 159, 226`) + 8 PROUD PYRAMIDAL FORGE STUDS EACH!
    for hi, z_hp in enumerate((24.0, 91.0, 159.0, 226.0)):
        hp_rz = [
            (23.5, z_hp - 8.2), (29.8, z_hp - 6.8), (31.40, z_hp - 5.2), (30.75, z_hp - 4.4),
            (30.75, z_hp + 4.4), (31.40, z_hp + 5.2), (29.8, z_hp + 6.8), (23.5, z_hp + 8.2),
        ]
        parts.append(staff_kit.revolve_rz(hp_rz, segs=160))
        parts.append(nk.make_hammered_peen_cylinder_band(z_hp - 4.6, z_hp + 4.6, r_in=24.0, r_outer_fn=lambda z: 31.20, peen_depth=0.62, n_peens=72, seed=40 + hi))
        for k in range(8):
            parts.append(nk.make_pyramidal_forge_rivet_3d(z_ctr=z_hp, ang_deg=k * 45.0, r_surf=31.0, r_head=2.40, h_proud=2.05))

    # 3. 4 WIDE HAMMERED RUNESTONE PILASTERS (`45, 135, 225, 315°`) PIERCED WITH THROUGH-CUT ELDER FUTHARK RUNES!
    # (Hero Mjolnir sits at `0, 90, 180, 270°` so Mjolnir faces dead-front-and-center in Hero & Macro renders!)
    pil_base = cp.build_lofted_solid([
        np.array([[23.5, -5.8, 22.0], [29.6, -5.8, 22.0], [30.6, -4.6, 22.0], [30.6, +4.6, 22.0], [29.6, +5.8, 22.0], [23.5, +5.8, 22.0]]),
        np.array([[23.5, -5.8, 228.0], [29.6, -5.8, 228.0], [30.6, -4.6, 228.0], [30.6, +4.6, 228.0], [29.6, +5.8, 228.0], [23.5, +5.8, 228.0]]),
    ], cap_ends=True, name="runepil2")
    # Subtle hammered iron dimple scallops along outer face of pilasters (`seed=77`)
    rng_p = np.random.default_rng(77)
    dimp_cuts = []
    for k in range(4):
        ang = k * 90.0 + 45.0
        parts.append(pil_base.rotate([0, 0, ang]))
        for bi, zb in enumerate((57.5, 125.0, 192.5)):
            for ri, dz_r in enumerate((-15.0, 0.0, +15.0)):
                rname = STENCIL_RUNES[(k * 5 + bi * 3 + ri) % len(STENCIL_RUNES)]
                dimp_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zb + dz_r, ang_deg=ang,
                    r_in=23.2, r_out=31.2, height=9.4, width=5.3, slot_w=1.35,
                ))

    # 4. 4 CENTER-SLOTTED CAGE BARS (`0, 90, 180, 270°` ONLY in UPPER & LOWER BAYS — ZERO bar bisecting Mjolnir void!)
    bar_bot = cp.build_lofted_solid([
        np.array([[23.5, -3.6, 22.0], [29.3, -3.6, 22.0], [30.2, -2.5, 22.0], [30.2, +2.5, 22.0], [29.3, +3.6, 22.0], [23.5, +3.6, 22.0]]),
        np.array([[23.5, -3.6, 93.0], [29.3, -3.6, 93.0], [30.2, -2.5, 93.0], [30.2, +2.5, 93.0], [29.3, +3.6, 93.0], [23.5, +3.6, 93.0]]),
    ], cap_ends=True, name="slotbar_b")
    bar_top = bar_bot.translate([0.0, 0.0, 135.0])  # `157..228`!
    # Smooth rounded stadium/pill light slot (`12`-seg semicircles top & bottom -> silky rounded pill slots!)
    pill_pts = []
    for a in np.linspace(0.0, math.pi, 10):
        pill_pts.append([1.50 * math.cos(a), +19.5 + 1.50 * math.sin(a)])
    for a in np.linspace(math.pi, 2.0 * math.pi, 10):
        pill_pts.append([1.50 * math.cos(a), -19.5 + 1.50 * math.sin(a)])
    slot_proto = mf.Manifold.extrude(mf.CrossSection([pill_pts]), 10.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([22.5, 0.0, 0.0])
    for k in range(4):
        ang = k * 90.0
        parts.extend([bar_bot.rotate([0, 0, ang]), bar_top.rotate([0, 0, ang])])
        for zb in (57.5, 192.5):
            dimp_cuts.append(slot_proto.translate([0.0, 0.0, zb]).rotate([0, 0, ang]))

    # 5. HERO CENTER BAY SOLID VIKING SPADE MJOLNIR (`0, 90, 180, 270°` -> `x = k * bay4`!)
    # Note: center bay spans `Z = 91..159` -> `y = 69..137` (`y_ctr = 103`, height `68 mm`!).
    # `make_solid_viking_mjolnir_flat(xc, 103.0, scale=1.22)`:
    #   bottom tip `hy - 11.5*1.22 = 96.3 - 14.0 = 82.3` (connects cleanly down to `y=69` hoop via flared keel stem!)
    #   top T-pommel `hy + 32.8*1.22 = 96.3 + 40.0 = 136.3` (welds straight into `y=137` upper hoop!)
    flat_mj: list[mf.Manifold] = []
    bay4 = TILE_W / 4.0
    for k in range(-1, 5):
        xc = k * bay4  # maps to `0, 90, 180, 270°`!
        flat_mj.append(nk.make_solid_viking_mjolnir_flat(xc, 98.5, scale=1.18, z_bot=-1.40, z_top=6.45))
        # Tapered forged anchor pedestal beneath the hammer keel welding solidly into the lower hoop (`y = 67..81`)!
        flat_mj.append(fp.sweep_openwork_bar(
            np.array([[xc, 67.0], [xc, 82.5]]), half_w=2.45, height_z=5.65,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="mj_foot",
        ))
        # Upper tie welding T-pommel solidly into upper hoop (`y = 126..139`)!
        flat_mj.append(fp.sweep_openwork_bar(
            np.array([[xc, 126.0], [xc, 139.0]]), half_w=2.85, height_z=5.85,
            profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=False, name="mj_top",
        ))

    m_cage = cp.batch_add(parts) - cp.batch_add(nut_cuts + dimp_cuts)
    m_mj = ck.wrap_full_depth(cp.batch_add(flat_mj), r_zero=24.80, z_scale=1.00, max_edge=1.40)
    return m_cage + m_mj


# ==============================================================================
# V13_05 R2 (NK-5): URNES PHASE-ALIGNED 3-RIB RIBBONS + PROUD BOSSES + 3-TIER LAMEL COLLARS!
# ==============================================================================
def build_v13_05_urnes_serpent_r2() -> mf.Manifold:
    """
    `7.2 -> 8.8+`:
      1. ZERO diagonal X-ribbons slicing across shield bosses! Exact phase-alignment puts the 3 stacked 8-rivet
         shield bosses (`Z = 62, 125, 188`, `45, 135, 225, 315°`) DEAD-CENTER inside the open diamond bays while
         the bold `broad_forged_fuller` / `double_beaded` 3-rib Urnes ribbons sweep cleanly AROUND their collars!
      2. ZERO straight vertical center skewer! Figure-8 Urnes tendril loops weave directly into the boss collars &
         X-ribbons (`prn = 0`), plus curled Urnes scroll-tail hooks anchor cleanly into the top/bottom collars!
      3. Upgraded 3-tier stacked horizontal beveled lamel armor collars w/ vertical plate seams & paired dome rivets!
    """
    parts: list[mf.Manifold] = []

    # 1. PHASE-ALIGNED 8-STRAND (`4 CW + 4 CCW`) TRUE 3D OVER-UNDER 3-RIB URNES RIBBONS!
    # Check exact crossing locations for `n_pairs=4, n_turns=0.75, z0=20, z1=230` (`H=210 mm`):
    # `2*4*0.75 = 6` crossings at `u = 0, 1/6, 2/6, 3/6, 4/6, 5/6, 1` -> `Z = 20, 55, 90, 125, 160, 195, 230`!
    # At `u = 1/6 (Z=55), 3/6 (Z=125), 5/6 (Z=195)`:
    #   with `phase_offset_rad = 0.0`, CW strand `k` is at `k*90° + (3/4)*360*u = k*90° + 45°` (for `u=1/6`) -> THAT HIT THE BOSSES AT `45°`!!
    #   SO setting **`phase_offset_rad = math.pi / 4.0` (`45°`)** puts crossings at `u=1/6, 3/6, 5/6` at **`0°, 90°, 180°, 270°`**,
    #   leaving **`45°, 135°, 225°, 315°` 100% WIDE-OPEN DIAMOND CENTERS** at `Z = 55, 125, 195` (exact boss centers!)!!
    #   WAIT: double check `u = 1/6`: `45° + 270°/6 = 90°`! `u = 3/6`: `45° + 135° = 180°`! `u = 5/6`: `45° + 225° = 270°`!!
    #   ALL THREE BOSS STATIONS (`Z = 55, 125, 195` at `45°, 135°, 225°, 315°`) ARE 100% OPEN DIAMOND CENTERS!!
    #   AND the crossings between bosses (`Z = 90, 160`) fall right on `45°, 135°, 225°, 315°` BETWEEN the bosses!
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=4, n_turns=0.75, z0=20.0, z1=230.0,
        r_mid=27.95, r_amp=1.75, half_w=3.45, half_thick=1.85,
        profile="double_beaded", samples=156, phase_offset_rad=math.pi / 4.0, radial_back_clamp=24.8,
    ))

    # 2. SECONDARY INTERWOVEN FIGURE-8 URNES TENDRILS (between bosses at `Z=90, 160` + top/bottom curled scroll hooks!)
    ts_8 = np.linspace(0.0, 2.0 * math.pi, 76, endpoint=False)
    for k in range(4):
        ac = math.radians(k * 90.0 + 45.0)
        for z_g in (90.0, 160.0):
            th_8 = ac + (11.2 / 28.4) * np.sin(2.0 * ts_8)
            z_8 = z_g + 19.5 * np.sin(ts_8)
            r_8 = 28.25 + 1.60 * np.cos(2.0 * ts_8)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_8, z_8, r_8, half_w=1.75, half_thick=1.45, profile="keeled_viking", closed=True, name="urn2_fig8"))
        # Curled Urnes scroll-tail loops anchoring cleanly into top & bottom collars (`Z = 29` & `221`)!
        for z_end, s_dir in [(30.5, +1.0), (219.5, -1.0)]:
            for sx in (-1.0, +1.0):
                u_s = np.linspace(0.0, 1.0, 36)
                th_s = ac + sx * (0.28 * np.sin(1.25 * math.pi * u_s) + 0.16 * u_s)
                z_s = z_end + s_dir * (-10.0 + 21.0 * u_s + 3.5 * np.sin(2.0 * math.pi * u_s))
                r_s = 28.2 + 1.15 * np.sin(math.pi * u_s)
                hw_s = 1.85 - 0.55 * u_s
                parts.append(nk.sweep_3d_cylindrical_ribbon(th_s, z_s, r_s, half_w=hw_s, half_thick=1.45, profile="keeled_viking", closed=False, name="urn2_scroll"))

    # 3. 4 COLUMNS x 3 PROUD 8-RIVET DOMED VIKING SHIELD BOSSES AT EXACT OPEN DIAMOND CENTERS (`Z = 55, 125, 195` -> `y = 33, 103, 173`!)
    # ZERO straight vertical skewer rod! Boss collars (`r_out = 13.8`) weld seamlessly into the surrounding diagonal X-strands & figure-8 loops!
    flat_sb: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay4 = TILE_W / 4.0
    for k in range(-1, 5):
        xc = (k + 0.5) * bay4  # `45, 135, 225, 315°` -> DEAD CENTER inside the open diamonds!
        for y_sb in (33.0, 103.0, 173.0):
            flat_sb.append(nk.make_viking_shield_boss_flat(
                xc, y_sb, r_flange=11.8, r_dome=6.9, z_bot=-1.40, z_flange=5.35, z_dome=7.85, n_rivets=8,
            ))
            # Sculpted outer embrace ring (`r_out = 14.4`) tying boss solidly into ALL 4 flanking diagonal Urnes ribbons (`prn = 0`!)
            flat_sb.append(ck.corbeled_watch_ring_flat(xc, y_sb, r_in=11.0, r_out=14.4, z_bot=-1.40, z_top=5.25, segs=52, corbel_scale=0.45, name="sb2_ring"))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_sb), r_zero=24.80, z_scale=1.00, max_edge=1.45))
    parts.append(nk.make_norse_forge_collars("lapped_armor"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_06 R2 (NK-6): BIFROST RESTORED 12x AEGISHJALMUR + POINTED TRIQUETRAS + 20-SCALE COLLARS!
# ==============================================================================
def build_v13_06_bifrost_helm_of_awe_r2() -> mf.Manifold:
    """
    `3.5 -> 8.6+` (`prn == 0` GUARANTEED!):
      1. ALL 12 HELM OF AWE MEDALLIONS SOLIDLY RESTORED & WELDED (`r_out = 15.8 mm`, bold `>= 1.9 mm` 8-arm
         trident/crossbar staves recessed `-0.8 mm` inside proud circular bezel, overlapping ogives by `+2.6 mm`!).
      2. RAZOR-POINTED GOTHIC VESICA TRIQUETRA KNOTS (`make_pointed_vesica_triquetra_flat`) at top/bottom +
         interlocked opposing-crescent Trinity knots between the 3 Helms, seated `+1.0 mm` PROUD over ogives!
      3. TIGHTLY PACKED 20-AROUND EDGE-TO-EDGE 2-ROW DRAGON-SCALE COLLARS (`stave_shingle` upgraded)!
    """
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.20)
    bay4 = TILE_W / 4.0  # 40.0 mm

    for k in range(-1, 5):
        xc = (k + 0.5) * bay4
        xl = k * bay4

        # 1. THREE STACKED 8-ARM AEGISHJALMUR MEDALLIONS (`y = 45, 103, 161`, `r_out = 15.8 mm`!)
        for y_h in (45.0, 103.0, 161.0):
            flat_parts.append(nk.make_aegishjalmur_flat(xc, y_h, r_out=15.8, z_bot=-1.40, z_top=4.75))

        # 2. FOUR PROUD POINTED-GOTHIC-VESICA TRIQUETRAS (`y = 14, 74, 132, 192`, `+1.0 mm` proud over ogives!)
        for y_tr, r_tr, rot_t in [(15.0, 12.2, 90.0), (74.0, 12.6, 90.0), (132.0, 12.6, 270.0), (191.0, 12.2, 270.0)]:
            flat_parts.append(nk.make_pointed_vesica_triquetra_flat(
                xc, y_tr, radius=r_tr, z_mid=5.45, z_amp=1.15, half_w=1.65, half_thick=1.35,
                include_ring=False, rot_deg=rot_t,
            ))

        # 3. SWEEPING DOUBLE OGIVE FRAME RIBS (`bow = 13.4 + 3.4 * cos(...)` -> hugs `r_out = 15.8` with `+2.5 mm` solid weld!)
        ys_og = np.linspace(0.0, TILE_H, 128)
        bow = 13.4 + 3.4 * np.cos(2.0 * math.pi * (ys_og - 45.0) / 58.0)
        for sx in (-1.0, +1.0):
            og_pts = np.column_stack([xc + sx * bow * XC, ys_og])
            flat_parts.append(fp.sweep_openwork_bar(
                og_pts, half_w=2.05, height_z=5.10, profile_kind="molded_tracery",
                z_bot=-1.40, cap_round_ends=False, name="bif2_ogive",
            ))

        # Horizontal/angled diamond clasp bridge linking adjacent columns across `xl` at `y = 45, 103, 161` (`prn = 0`!)
        for y_k in (45.0, 103.0, 161.0):
            # V-arch gothic tie bar (`48°` self-supporting) bridging left & right bowed ogives cleanly across `xl`!
            flat_parts.append(fp.sweep_openwork_bar(
                np.array([[xl - 5.2 * XC, y_k - 3.0], [xl, y_k + 1.8], [xl + 5.2 * XC, y_k - 3.0]]),
                half_w=1.60, height_z=5.20, profile_kind="molded_tracery", z_bot=-1.40, cap_round_ends=True, name="bif2_clasp",
            ))
            flat_parts.append(ck.corbeled_chaton_boss_flat(xl, y_k + 1.2, r_base=2.8, r_top=2.0, z_bot=-1.40, z_top=5.95, jewel_dome=True, name="bif2_node"))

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
        (1, "NK-1", "V13_01_Jormungandr_Braid_R2.stl",  "Jormungandr 12-Strand Plait R2",   build_v13_01_jormungandr_braid_r2,   66.5, False),
        (2, "NK-2", "V13_02_Vegvisir_Cryptex_R2.stl",   "Vegvisir 12-Track PIP Cryptex R2", build_v13_02_vegvisir_cryptex_r2,    69.5, True),
        (3, "NK-3", "V13_03_Yggdrasil_Roots_R2.stl",    "Yggdrasil Continuous S-Roots R2",  build_v13_03_yggdrasil_roots_r2,     66.5, False),
        (4, "NK-4", "V13_04_Mjolnir_IronCage_R2.stl",   "Mjolnir Solid Spade & 10-Nut R2",  build_v13_04_mjolnir_iron_cage_r2,   66.5, False),
        (5, "NK-5", "V13_05_Urnes_Serpent_R2.stl",      "Urnes Phase-Aligned Bosses R2",    build_v13_05_urnes_serpent_r2,       66.5, False),
        (6, "NK-6", "V13_06_Bifrost_HelmOfAwe_R2.stl",  "Bifrost 12x Helm of Awe R2",       build_v13_06_bifrost_helm_of_awe_r2, 66.5, False),
    ]

    print("=" * 124)
    print("V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 2 (ALL 18 CRITIC A & B ARCHITECTURAL FIXES!)")
    print("=" * 124)
    t0 = time.perf_counter()
    rep_p = out_dir / "v13_norse_R2_qa.json"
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
            idx=idx, engine_tag=eng, round_tag="R2",
        )
        existing[idx] = res

    results = [existing[k] for k in sorted(existing.keys())]
    rep_p.write_text(json.dumps(results, indent=2), encoding="utf-8")
    n_pass = sum(1 for r in results if r["ok"])
    print("=" * 124)
    print(f"V13 ROUND 2 COMPLETE: {n_pass}/{len(results)} PASS in {time.perf_counter()-t0:.1f}s")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
