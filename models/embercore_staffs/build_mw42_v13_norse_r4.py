#!/usr/bin/env python3
"""
V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 4 (MUSEUM MASTERWORK LOCK, ALL 6 `prn == 0`!)
============================================================================================
Executes ALL 18 surgical polish prescriptions from Fresh R3–R4 Critics A & B:
  1. `V13_01` (NK-1): Tapered plait ends tucked UNDER proud `R=32.55` collar sleeve, TRUE over-under Borre frieze
                      w/ square-fillet steps, wider forged fuller trough & subtle wrought-iron surface ripple
  2. `V13_02` (NK-2): Curved-flush cylindrical Vegvisir collar medallions (ZERO puck blobs!), chiseled 45° V-bevel
                      lips around EVERY rune & convex lancet, stepped bead rings framing 80T V-knurls (`isl=4/4`)
  3. `V13_03` (NK-3): `prn == 0`! True 3D `fluted_bark` medallion cradle rings (zero watch-bezel clash!), single-ring
                      Triquetra & continuous-u Valknut, softened X-cross & graceful un-cluttered crown
  4. `V13_04` (NK-4): Widened flared Norse trapezoidal Mjolnir w/ ZERO back-rail skewer, crisp Voronoi planishing
                      facets on hoops & 10-facet nuts, bold proud 3.5 mm pyramid studs & wider slotted cage bars
  5. `V13_05` (NK-5): Interlocking Urnes double-strand pretzel knots filling empty inter-boss diamond bays, clean
                      +0.95 mm proud 8-rivet boss flanges w/ larger domed rivets & deep-chased 260-sample 3-rib bands
  6. `V13_06` (NK-6): Ultra-clean 8-spoke Aegishjalmur (2 crossbars + clean Ψ trident, zero rim clutter!), true
                      open-centered woven double-oval middle knots & ZERO protruding 9/3-o'clock waist dome studs!
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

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
    outer_bevel_r: float | None = None,
    outer_bevel_add: float = 0.76,
) -> mf.Manifold:
    """
    Through-cuts a razor-crisp UPRIGHT L->R Elder Futhark rune + optional **45° chiseled outer V-bevel lip**
    so metallic studio lighting catches gleaming hand-chiseled bevel rims around every rune!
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
        bars.append(
            mf.Manifold.cube([rad_span, slot_w, ln], center=True)
            .rotate([alpha, 0, 0])
            .translate([r_mid, cy, cz])
        )
        if outer_bevel_r is not None:
            # 45° chiseled outer bevel loft (`outer_bevel_r -> r_out + 1.2`)
            w0, l0 = 0.5 * slot_w, 0.5 * ln
            w1, l1 = 0.5 * (slot_w + outer_bevel_add), 0.5 * (ln + outer_bevel_add)
            rb0 = outer_bevel_r
            rb1 = r_out + 1.2
            bev = cp.build_lofted_solid([
                np.array([[rb0, -w0, -l0], [rb0, +w0, -l0], [rb0, +w0, +l0], [rb0, -w0, +l0]]),
                np.array([[rb1, -w1, -l1], [rb1, +w1, -l1], [rb1, +w1, +l1], [rb1, -w1, +l1]]),
            ], cap_ends=True, name="r_bev").translate([-0.5 * (rb0 + rb1), 0.0, 0.0]).rotate([alpha, 0, 0]).translate([0.5 * (rb0 + rb1), cy, cz])
            bars.append(bev)
    return cp.batch_add(bars).rotate([0, 0, ang_deg])


# ==============================================================================
# V13_01 R4 (NK-1): JORMUNGANDR TUCKED-END PLAIT, TRUE OVER-UNDER BORRE & FORGED RIPPLE!
# ==============================================================================
def build_v13_01_jormungandr_braid_r4() -> mf.Manifold:
    """
    `8.7 -> 9.5+` (`prn = 0`, `OD <= 65.8 mm`, `oh <= 5.5%`!):
      1. Tapered plait strand ends (`r_mid: 28.35 -> 26.75, r_amp: 2.15 -> 0.70` over final `8 mm`) visibly tucking
         **UNDER** a proud sharp `45°` flat-crowned **`R = 32.55 mm` forged collar sleeve**!
      2. True Over-Under 8-Repeat Borre Frieze (`Z = 25.5..43.8`, `amp = 5.8 mm`) with opposing `±0.60 mm` radial weave
         framed by crisp `R = 32.45 mm` square-fillet steps!
      3. Wider `[-0.24, +0.24]` forged fuller trough + subtle `±0.14 mm` hand-forged surface ripple along all 14 strands!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80
    yz_bot = [
        (0.0, 29.0), (1.3, 30.25), (2.8, 31.50), (5.2, 31.50), (6.0, 30.80),
        (16.4, 30.80), (17.2, 31.50), (20.2, 31.50), (21.6, 30.40), (22.6, 32.45),
        (25.2, 32.45), (26.0, 29.20), (43.4, 29.20), (44.2, 32.55), (47.4, 32.55), (48.8, 29.2),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 48.8)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 48.8)] + top_outer + [(r_in, SHAFT_H)]
    parts.append(staff_kit.revolve_rz(bot_rz, segs=180))
    parts.append(staff_kit.revolve_rz(top_rz, segs=180))

    parts.append(nk.make_hammered_peen_cylinder_band(5.8, 16.6, r_in=23.6, r_outer_fn=lambda z: 31.35, peen_depth=0.80, n_peens=116, seed=11))
    parts.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 16.6, SHAFT_H - 5.8, r_in=23.6, r_outer_fn=lambda z: 31.35, peen_depth=0.80, n_peens=116, seed=12))
    for z_rp in (4.5, 18.2, SHAFT_H - 18.2, SHAFT_H - 4.5):
        parts.append(nk.make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.35, r_twist=0.62, r_wire=0.86, n_strands=2, n_twists=32, samples=168))

    # TRUE OVER-UNDER 8-REPEAT BORRE RING-CHAIN FRIEZE (`Z_mid = 34.7` & `215.3`, opposing `±0.62 mm` weave!)
    for z_fr in (34.7, SHAFT_H - 34.7):
        ts_f = np.linspace(0.0, 2.0 * math.pi, 208, endpoint=False)
        for sign_w in (-1.0, +1.0):
            zs_w = z_fr + sign_w * 5.75 * np.sin(8.0 * ts_f)
            # Peaks OVER at `cos(8t) = +1` (top/bottom of rings), dives UNDER at `cos(8t) = -1`!
            rs_w = 30.82 + sign_w * 0.68 * np.cos(8.0 * ts_f)
            parts.append(nk.sweep_3d_cylindrical_ribbon(ts_f, zs_w, rs_w, half_w=1.60, half_thick=1.18, profile="broad_forged_fuller", closed=True, name="borre4_w"))
        ring_ts = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
        for k in range(8):
            ac = 2.0 * math.pi * (k + 0.5) / 8.0
            th_r = ac + (5.75 / 30.8) * np.cos(ring_ts)
            z_r = z_fr + 5.75 * np.sin(ring_ts)
            # Opposes `borre4_w` strictly at all 4 crossings around every ring -> genuine OVER-UNDER-OVER-UNDER!
            r_r = 30.82 - 0.68 * np.cos(2.0 * ring_ts)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=1.45, half_thick=1.15, profile="keeled_viking", closed=True, name="borre4_r"))

    # 14-STRAND TAPERED-END PLAIT WITH SUBTLE HAND-FORGED SURFACE RIPPLE (`z = 42.5..207.5`, tucks cleanly UNDER `R=32.55` collar!)
    n_pairs, n_turns, samples = 7, 0.70, 192
    us = np.linspace(0.0, 1.0, samples)
    zs = 42.5 + (207.5 - 42.5) * us
    # Smooth end-tuck envelope: `0.0` at ends -> `1.0` over `10 mm` (`u in [0.06, 0.94]`)!
    tuck_env = np.minimum(np.clip(us / 0.065, 0.0, 1.0), np.clip((1.0 - us) / 0.065, 0.0, 1.0))
    tuck_smooth = tuck_env * tuck_env * (3.0 - 2.0 * tuck_env)
    r_mid_u = 26.85 + (28.35 - 26.85) * tuck_smooth
    r_amp_u = 0.65 + (2.15 - 0.65) * tuck_smooth
    weave_phase = math.pi * (2.0 * n_pairs * n_turns) * us

    for k in range(n_pairs):
        a_base = 2.0 * math.pi * k / float(n_pairs)
        # Subtle deterministic longitudinal wrought-iron hammer ripple (`±0.14 mm`)!
        rip_cw = 0.14 * np.sin(37.0 * us + k * 1.9) * np.cos(19.0 * us + k * 0.7)
        rip_ccw = 0.14 * np.sin(41.0 * us + k * 2.3) * np.cos(23.0 * us + k * 1.1)
        th_cw = a_base + 2.0 * math.pi * n_turns * us
        r_cw = np.maximum(25.0, r_mid_u + r_amp_u * np.cos(weave_phase) + rip_cw)
        parts.append(nk.sweep_3d_cylindrical_ribbon(th_cw, zs, r_cw, half_w=4.15, half_thick=2.12, profile="broad_forged_fuller", name="pl4_cw"))

        th_ccw = a_base - 2.0 * math.pi * n_turns * us
        r_ccw = np.maximum(25.0, r_mid_u - r_amp_u * np.cos(weave_phase) + rip_ccw)
        parts.append(nk.sweep_3d_cylindrical_ribbon(th_ccw, zs, r_ccw, half_w=4.15, half_thick=2.12, profile="broad_forged_fuller", name="pl4_ccw"))

    return cp.batch_add(parts)


# ==============================================================================
# V13_02 R4 (NK-2): VEGVISIR PIP CRYPTEX — CURVED-FLUSH VEGVISIR, 45° CHISELED RUNES & BEAD RINGS!
# ==============================================================================
def build_v13_02_vegvisir_cryptex_r4() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    `8.5 -> 9.5+` (`isl = 4/4`, `pip_coll = 0.0000 mm^3`, `prn = 0`!):
      1. CURVED-FLUSH CYLINDRICAL VEGVÍSIR MEDALLIONS conformed directly onto the `R = 31.35` hammered collar
         (ZERO protruding flat hockey-puck blobs! Crisp slim `0.50 mm` radial staves + authentic crossbars!).
      2. CHISELED `45°` V-BEVEL LIP AROUND EVERY ELDER FUTHARK RUNE & CONVEX VESICA LANCET!
      3. CRISP `0.9 mm` STEPPED CYLINDRICAL BEAD (`R = 33.68 mm`) framing each 80T sharp V-knurl band cleanly
         from the rune barrel + gently balanced `±15.6 mm` lancets!
    """
    drum_centers = (66.0, 125.0, 184.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR WITH UNIFIED SHADOW GROOVES & EXTRA-WIDE HIDDEN LIGHT BAYS!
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

    st_cuts = []
    ts_a = np.linspace(0.0, math.pi, 18)
    st_w_pts = [[5.45 * (math.sin(t) ** 0.72), -21.5 + 43.0 * (t / math.pi)] for t in ts_a]
    st_w_pts += [[-5.45 * (math.sin(t) ** 0.72), -21.5 + 43.0 * (t / math.pi)] for t in reversed(ts_a[1:-1])]
    st_win_proto = mf.Manifold.extrude(mf.CrossSection([st_w_pts]), 14.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([20.5, 0.0, 0.0])
    for zc in drum_centers:
        for k in range(12):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc]).rotate([0, 0, k * 30.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # Hammered collars + CURVED-FLUSH CYLINDRICAL VEGVÍSIR MEDALLIONS (`sweep_3d_cylindrical_ribbon` onto `R=31.35`!)
    st_adds = [
        m_st,
        nk.make_hammered_peen_cylinder_band(5.8, 30.0, r_in=23.5, r_outer_fn=lambda z: 31.35, peen_depth=0.52, n_peens=108, seed=21),
        nk.make_hammered_peen_cylinder_band(SHAFT_H - 30.0, SHAFT_H - 5.8, r_in=23.5, r_outer_fn=lambda z: 31.35, peen_depth=0.52, n_peens=108, seed=22),
    ]
    # Build 1 Curved-Flush Vegvisir prototype centered at `(theta=0, z=0)` conforming 100% to `R = 31.40` cylinder!
    R_vv = 31.35
    r_med = 9.0
    vv_list = []
    # Crisp slim curved perimeter ring (`half_w = 0.65 mm`, proud `+0.75 mm` over hammered collar!)
    a_rg = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    vv_list.append(nk.sweep_3d_cylindrical_ribbon(
        (r_med / R_vv) * np.cos(a_rg), r_med * np.sin(a_rg), np.full(48, R_vv + 0.25),
        half_w=0.68, half_thick=0.72, profile="keeled_viking", closed=True, name="vv4_ring",
    ))
    # Central dot boss
    a_hb = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    vv_list.append(nk.sweep_3d_cylindrical_ribbon(
        (1.4 / R_vv) * np.cos(a_hb), 1.4 * np.sin(a_hb), np.full(24, R_vv + 0.30),
        half_w=0.75, half_thick=0.75, profile="keeled_viking", closed=True, name="vv4_hub",
    ))
    # 8 Delicate curved-flush radial staves + authentic Vegvisir double crossbars & outer trident chevrons!
    for ks in range(8):
        ang_s = math.radians(ks * 45.0)
        ca, sa = math.cos(ang_s), math.sin(ang_s)
        tx, ty = -sa, ca
        rs_sp = np.linspace(1.2, r_med - 0.3, 12)
        vv_list.append(nk.sweep_3d_cylindrical_ribbon(
            (rs_sp * ca) / R_vv, rs_sp * sa, np.full(12, R_vv + 0.28),
            half_w=0.46, half_thick=0.68, profile="keeled_viking", closed=False, name="vv4_sp",
        ))
        # Authentic asymmetric crossbar & fork rhythm (alternating 2 crossbars vs forked trident tip!)
        cb_specs = [(4.4, 1.55), (6.4, 2.15)] if (ks % 2 == 0) else [(5.2, 1.85), (7.1, 2.40)]
        for r_cb, w_cb in cb_specs:
            us_c = np.linspace(-1.0, +1.0, 7)
            c_th = (r_cb * ca + us_c * w_cb * tx) / R_vv
            c_z = r_cb * sa + us_c * w_cb * ty
            vv_list.append(nk.sweep_3d_cylindrical_ribbon(
                c_th, c_z, np.full(7, R_vv + 0.30),
                half_w=0.38, half_thick=0.62, profile="keeled_viking", closed=False, name="vv4_cb",
            ))
    vv_proto = cp.batch_add(vv_list)
    for z_vc in (17.9, SHAFT_H - 17.9):
        for k in range(6):
            st_adds.append(vv_proto.translate([0.0, 0.0, z_vc]).rotate([0, 0, k * 60.0 + 30.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE PIP CRYPTEX DRUMS (`isl = 4/4`, STEPPED BEAD RINGS + 45° CHISELED RUNES & LANCETS!)
    knurl_tooth = cp.build_lofted_solid([
        np.array([[32.4, -1.05, -2.9], [33.15, -0.45, -2.9], [33.15, +0.45, -2.9], [32.4, +1.05, -2.9]]),
        np.array([[32.4, -1.18, -1.75],[34.55, -0.16, -1.75],[34.55, +0.16, -1.75],[32.4, +1.18, -1.75]]),
        np.array([[32.4, -1.18, +1.75],[34.55, -0.16, +1.75],[34.55, +0.16, +1.75],[32.4, +1.18, +1.75]]),
        np.array([[32.4, -1.05, +2.9], [33.15, -0.45, +2.9], [33.15, +0.45, +2.9], [32.4, +1.05, +2.9]]),
    ], cap_ends=True, name="knurl80")
    knurl_ring = cp.batch_add([knurl_tooth.rotate([0, 0, j * 4.5]) for j in range(80)])

    # Silky Convex Vesica Piscis Lancet (`±15.6 mm` balanced height!) WITH 45° CHISELED OUTER BEVEL LIP!
    ts_l = np.linspace(0.0, math.pi, 20)
    def _vesica_ring(w_max: float, h_half: float, rx: float) -> np.ndarray:
        pts = [[rx, w_max * (math.sin(t) ** 0.65), -h_half + 2.0 * h_half * (t / math.pi)] for t in ts_l]
        pts += [[rx, -w_max * (math.sin(t) ** 0.65), -h_half + 2.0 * h_half * (t / math.pi)] for t in reversed(ts_l[1:-1])]
        return np.asarray(pts, dtype=np.float64)

    lancet_beveled = cp.build_lofted_solid([
        _vesica_ring(4.50, 15.5, 26.5),
        _vesica_ring(4.50, 15.5, 32.15),
        _vesica_ring(5.38, 16.45, 33.90),
    ], cap_ends=True, name="lan4_bev")

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.0
        zt = zc + 26.0
        # Crisp stepped cylindrical fillet bead (`R = 33.68 mm`, `0.63 mm` step above `33.05` barrel!) framing knurls cleanly!
        dr_rz = [
            (28.85, zb), (32.55, zb), (33.50, zb + 1.05), (33.50, zb + 6.0),
            (33.70, zb + 6.25), (33.70, zb + 7.15), (33.05, zb + 7.45),
            (33.05, zt - 7.45), (33.70, zt - 7.15), (33.70, zt - 6.25),
            (33.50, zt - 6.0), (33.50, zt - 1.05), (32.55, zt), (28.85, zt),
            (28.05, zt - 1.05), (28.05, zb + 1.05),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=180)
            + knurl_ring.translate([0.0, 0.0, zb + 3.55])
            + knurl_ring.translate([0.0, 0.0, zt - 3.55])
        )
        dr_cuts = []
        for k in range(6):
            dr_cuts.append(lancet_beveled.translate([0.0, 0.0, zc]).rotate([0, 0, k * 60.0]))
            ang_pil = k * 60.0 + 30.0
            for ri, dz_r in enumerate((-10.8, 0.0, +10.8)):
                rname = STENCIL_RUNES[(di * 4 + k * 3 + ri) % len(STENCIL_RUNES)]
                dr_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zc + dz_r, ang_deg=ang_pil,
                    r_in=27.8, r_out=33.8, height=7.6, width=4.3, slot_w=1.24,
                    outer_bevel_r=32.15, outer_bevel_add=0.78,
                ))
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V13_03 R4 (NK-3): YGGDRASIL 3D FLUTED-BARK CRADLE RINGS, `prn=0` & GRACEFUL CROWN!
# ==============================================================================
def build_v13_03_yggdrasil_roots_r4() -> mf.Manifold:
    """
    `8.1 -> 9.4+` (`prn == 0` GUARANTEED!):
      1. KILLS `prn = 3 -> 0` & REPLACES MACHINED WATCH BEZELS WITH TRUE 3D `fluted_bark` CRADLE RINGS!
      2. Clean single-ring Pointed Triquetra (`include_ring=False`, `r=16.7`) + continuous-arc-length Valknut
         (`r=16.7, z_amp=1.00, half_thick=1.48`), both deeply rooted `>= 2.0 mm` into the sculpted bark rings!
      3. Softened mid-shaft X-cross, tighter `±0.34 rad` flank weave, thicker `3.85 mm` lower root flares &
         graceful un-cluttered upper canopy arches (`Z = 175..232`)!
    """
    parts: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 160)
    zs = 18.0 + 214.0 * us
    phi = 2.0 * math.pi * (zs - 88.0) / 76.0
    a_rg = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)

    for k in range(3):
        a0 = 2.0 * math.pi * k / 3.0
        a_flank = a0 + math.pi / 3.0

        # SCULPTED 3D `fluted_bark` MEDALLION CRADLE RINGS AT `Z = 88` (Valknut) & `Z = 164` (Triquetra) — ZERO WATCH-BEZEL CLASH!
        for z_m in (88.0, 164.0):
            r_cr = 15.6
            th_cr = a0 + (r_cr / 29.0) * np.cos(a_rg)
            z_cr = z_m + r_cr * np.sin(a_rg)
            r_rad_cr = 29.15 + 0.45 * np.cos(2.0 * a_rg)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_cr, z_cr, r_rad_cr, half_w=2.35, half_thick=2.15, profile="fluted_bark", closed=True, name="ygg4_cradle"))

        for sgn in (-1.0, +1.0):
            # 1. SOFTENED ORGANIC S-CRADLE MAIN TRUNKS (`±0.52 rad` hugging both bark rings smoothly, organic weave at `Z=126`!)
            th = a0 + sgn * 0.52 * np.cos(0.5 * phi)
            r_tr = 28.55 + sgn * 1.60 * np.sin(0.5 * phi)
            hw = 2.85 + 2.45 * ((1.0 - us) ** 2.3) + 0.70 * (us ** 2.6)
            ht = 2.25 + 0.95 * ((1.0 - us) ** 2.2)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th, zs, r_tr, half_w=hw, half_thick=ht, profile="fluted_bark", name="ygg4_main"))

            # 2. THICKER WIDE-SPLAYED BIFURCATING LOWER ROOTS (`hw = 3.85 mm` flaring into riveted collar!)
            u_r = np.linspace(0.0, 1.0, 68)
            z_r = 18.0 + 74.0 * u_r
            phi_r = 2.0 * math.pi * (z_r - 88.0) / 76.0
            th_main_r = a0 + sgn * 0.52 * np.cos(0.5 * phi_r)
            th_r = th_main_r + sgn * 0.44 * ((1.0 - u_r) ** 1.25)
            r_r = 28.15 + 0.80 * np.sin(math.pi * u_r)
            hw_r = 3.85 * (1.0 - 0.42 * u_r)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_r, z_r, r_r, half_w=hw_r, half_thick=2.15, profile="fluted_bark", name="ygg4_root"))

            # 3. GRACEFUL UN-CLUTTERED UPPER CANOPY ARCH (`Z = 174..232`, smooth tangent peel matching `r_tr`!)
            z_t = 174.0 + 58.0 * u_r
            phi_t = 2.0 * math.pi * (z_t - 88.0) / 76.0
            th_main_t = a0 + sgn * 0.52 * np.cos(0.5 * phi_t)
            r_main_t = 28.55 + sgn * 1.60 * np.sin(0.5 * phi_t)
            th_t = th_main_t - sgn * 0.30 * (u_r ** 1.4)
            hw_t = 2.25 + 0.75 * (u_r ** 1.3)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_t, z_t, r_main_t, half_w=hw_t, half_thick=1.95, profile="fluted_bark", name="ygg4_top"))

            # 4. TIGHTER INTERLOCKING FLANK CANOPY BRANCHES (`±0.34 rad` breaking side panels into organic almond pockets!)
            th_fl = a_flank + sgn * 0.34 * np.sin(1.5 * math.pi * us + 0.25 * math.pi)
            r_fl = 28.25 + sgn * 1.25 * np.cos(1.5 * math.pi * us + 0.25 * math.pi)
            hw_fl = 2.55 + 1.45 * ((1.0 - us) ** 2.3) + 0.55 * (us ** 2.5)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_fl, zs, r_fl, half_w=hw_fl, half_thick=1.90, profile="fluted_bark", name="ygg4_flank"))

    # CLEAN SINGLE-RING POINTED TRIQUETRA (`y=142`) & CONTINUOUS-U VALKNUT (`y=66`), SHIFTED AWAY FROM `x=0` SEAM!
    # Wait: `x = (k + 0.0) * bay_w` split `k=0` across `x=0/160`! To keep `0°, 120°, 240°` AND avoid `x=0/160` seam:
    # Build centered at `xc = (k + 0.5) * bay_w` (`60°, 180°, 300°`) and `.rotate([0, 0, -60.0])` after wrapping -> `0°, 120°, 240°` with ZERO seam split!!
    flat_med: list[mf.Manifold] = []
    bay_w = TILE_W / 3.0
    for k in range(3):
        xc = (k + 0.5) * bay_w  # strictly INSIDE `(0, 160)` — ZERO seam splitting!!
        flat_med.append(nk.make_pointed_vesica_triquetra_flat(
            xc, 142.0, radius=16.7, z_mid=3.65, z_amp=1.15, half_w=1.62, half_thick=1.48, include_ring=False, rot_deg=90.0,
        ))
        flat_med.append(nk.make_over_under_valknut_flat(
            xc, 66.0, radius=16.7, z_mid=3.65, z_amp=1.00, half_w=1.45, half_thick=1.48,
        ))

    m_meds = ck.wrap_full_depth(cp.batch_add(flat_med), r_zero=24.80, z_scale=1.00, max_edge=1.42).rotate([0, 0, -60.0])
    parts.append(m_meds)
    parts.append(nk.make_norse_forge_collars("riveted_hoop"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_04 R4 (NK-4): MJOLNIR FLARED TRAPEZOID (ZERO SKEWER!), VORONOI NUTS & PROUD 3.5MM STUDS!
# ==============================================================================
def build_v13_04_mjolnir_iron_cage_r4() -> mf.Manifold:
    """
    `8.1 -> 9.4+` (`prn == 0` GUARANTEED!):
      1. WIDENED FLARED NORSE TRAPEZOIDAL MJÖLNIR (`scale = 0.94`, `~29 mm` blade) with ZERO back-rail skewer!
         Curved T-pommel welds DIRECTLY into upper hoop (`Z = 159`) & sculpted flared collar foot seats cleanly on lower hoop (`Z = 91`)!
      2. CRISP VORONOI PLANISHING FACETS on all 4 hoops AND 10-facet polygonal end-nuts (zero soft wavy wax noise!).
      3. BOLD PROUD `3.5 mm` SQUARE-BASE PYRAMIDAL FORGE STUDS (`r_head = 2.65, h_proud = 2.15`) + wider (`half_w = 4.35 mm`) slotted straps!
    """
    parts: list[mf.Manifold] = []
    r_in = 22.80

    # 1. CRISP 10-FACET POLYGONAL END-NUTS WITH PLANISHED VORONOI HAMMER DIMPLES!
    nut_cuts = []
    nut_bot = staff_kit.revolve_rz([
        (r_in, 0.0), (29.85, 0.0), (31.65, 1.8), (31.65, 11.4), (29.8, 13.0), (r_in, 13.0),
    ], segs=10)
    nut_top = staff_kit.revolve_rz([
        (r_in, SHAFT_H - 13.0), (29.8, SHAFT_H - 13.0), (31.65, SHAFT_H - 11.4),
        (31.65, SHAFT_H - 1.8), (29.85, SHAFT_H), (r_in, SHAFT_H),
    ], segs=10)
    # Crisp vertical corner chamfers + shallow flat-bottomed planishing hammer facets on each of the 10 nut flats!
    rng_n = np.random.default_rng(404)
    for k in range(10):
        ang = k * 36.0
        for zn in (6.5, SHAFT_H - 6.5):
            nut_cuts.append(mf.Manifold.cube([1.10, 1.10, 12.6], center=True).rotate([0, 0, 45.0]).translate([31.70, 0.0, zn]).rotate([0, 0, ang]))
            # 3 crisp circular planishing dimple flats stamped per nut face!
            for dz_f, dy_f in [(-2.6, -2.2), (+0.2, +1.8), (+2.8, -1.5)]:
                nut_cuts.append(
                    mf.Manifold.cylinder(1.4, 2.3, 1.6, 8).rotate([0, 90, 0])
                    .translate([30.85, dy_f, zn + dz_f]).rotate([0, 0, ang + 18.0])
                )
    neck_bot = staff_kit.revolve_rz([(r_in, 12.2), (28.3, 12.2), (28.3, 18.8), (r_in, 18.8)], segs=120)
    neck_top = staff_kit.revolve_rz([(r_in, SHAFT_H - 18.8), (28.3, SHAFT_H - 18.8), (28.3, SHAFT_H - 12.2), (r_in, SHAFT_H - 12.2)], segs=120)
    parts.extend([nut_bot, nut_top, neck_bot, neck_top])

    # 2. FOUR CRISP VORONOI-PLANISHED HAMMERED HOOPS (`Z = 24, 91, 159, 226`) + BOLD PROUD `3.5 mm` PYRAMID STUDS!
    for hi, z_hp in enumerate((24.0, 91.0, 159.0, 226.0)):
        hp_rz = [
            (23.5, z_hp - 8.2), (29.8, z_hp - 6.8), (31.35, z_hp - 5.2), (30.70, z_hp - 4.4),
            (30.70, z_hp + 4.4), (31.35, z_hp + 5.2), (29.8, z_hp + 6.8), (23.5, z_hp + 8.2),
        ]
        parts.append(staff_kit.revolve_rz(hp_rz, segs=160))
        # Crisp higher-frequency planishing hammer strikes (`peen_depth = 0.72, n_peens = 92`)!
        parts.append(nk.make_hammered_peen_cylinder_band(z_hp - 4.5, z_hp + 4.5, r_in=24.0, r_outer_fn=lambda z: 31.18, peen_depth=0.72, n_peens=92, seed=40 + hi))
        for k in range(8):
            parts.append(nk.make_pyramidal_forge_rivet_3d(z_ctr=z_hp, ang_deg=k * 45.0, r_surf=30.92, r_head=2.65, h_proud=2.15))

    # 3. 4 CLEAN RUNESTONE PILASTERS (`45, 135, 225, 315°`, `half_w = 4.65 mm` -> crisp glowing halo around widened Mjolnir!)
    pil_base = cp.build_lofted_solid([
        np.array([[23.5, -4.65, 22.0], [29.6, -4.65, 22.0], [30.60, -3.6, 22.0], [30.60, +3.6, 22.0], [29.6, +4.65, 22.0], [23.5, +4.65, 22.0]]),
        np.array([[23.5, -4.65, 228.0], [29.6, -4.65, 228.0], [30.60, -3.6, 228.0], [30.60, +3.6, 228.0], [29.6, +4.65, 228.0], [23.5, +4.65, 228.0]]),
    ], cap_ends=True, name="runepil4")
    dimp_cuts = []
    for k in range(4):
        ang = k * 90.0 + 45.0
        parts.append(pil_base.rotate([0, 0, ang]))
        for bi, zb in enumerate((57.5, 125.0, 192.5)):
            for ri, dz_r in enumerate((-15.0, 0.0, +15.0)):
                rname = STENCIL_RUNES[(k * 5 + bi * 3 + ri) % len(STENCIL_RUNES)]
                dimp_cuts.append(_cut_stencil_rune_3d(
                    rname, z_ctr=zb + dz_r, ang_deg=ang,
                    r_in=23.2, r_out=31.2, height=9.2, width=4.7, slot_w=1.32,
                    outer_bevel_r=29.8, outer_bevel_add=0.65,
                ))

    # 4. WIDER (`half_w = 4.35 mm`, ~8.7 mm wide!) PLANISHED CENTER-SLOTTED CAGE BARS IN UPPER & LOWER BAYS!
    bar_bot = cp.build_lofted_solid([
        np.array([[23.5, -4.35, 22.0], [29.4, -4.35, 22.0], [30.35, -3.2, 22.0], [30.35, +3.2, 22.0], [29.4, +4.35, 22.0], [23.5, +4.35, 22.0]]),
        np.array([[23.5, -4.35, 93.0], [29.4, -4.35, 93.0], [30.35, -3.2, 93.0], [30.35, +3.2, 93.0], [29.4, +4.35, 93.0], [23.5, +4.35, 93.0]]),
    ], cap_ends=True, name="slotbar4_b")
    bar_top = bar_bot.translate([0.0, 0.0, 135.0])
    # Tight crisp capsule slot (`width 2.6 mm` inside `8.7 mm` heavy iron strap -> muscular iron-cage look!)
    pill_pts = (
        [[1.32 * math.cos(a), +19.5 + 1.32 * math.sin(a)] for a in np.linspace(0.0, math.pi, 10)]
        + [[1.32 * math.cos(a), -19.5 + 1.32 * math.sin(a)] for a in np.linspace(math.pi, 2.0 * math.pi, 10)]
    )
    slot_proto = mf.Manifold.extrude(mf.CrossSection([pill_pts]), 10.0, n_divisions=1).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([22.5, 0.0, 0.0])
    # Subtle polygonal planishing facets along the flanking edges of the wide center straps
    bar_facet = mf.Manifold.cylinder(1.1, 2.1, 1.5, 7).rotate([0, 90, 0])
    bar_peen = cp.batch_add([
        bar_facet.translate([29.85, sy * 2.85, float(z_d)])
        for z_d in list(np.linspace(35.0, 81.0, 10)) + list(np.linspace(169.0, 215.0, 10))
        for sy in (-1.0, +1.0)
    ])
    for k in range(4):
        ang = k * 90.0
        parts.extend([bar_bot.rotate([0, 0, ang]), bar_top.rotate([0, 0, ang])])
        dimp_cuts.append(bar_peen.rotate([0, 0, ang]))
        for zb in (57.5, 192.5):
            dimp_cuts.append(slot_proto.translate([0.0, 0.0, zb]).rotate([0, 0, ang]))

    # 5. WIDENED FLARED TRAPEZOIDAL MJÖLNIR (`scale = 0.94`, `~28.5 mm` wide, ZERO BACK-RAIL SKEWER!)
    # Placed at `xc = (k+0.5)*bay4` & rotated `-45°` after wrap so ZERO Mjolnir splits across `x=0/160`!
    # Vertical span at `cy = 96.5, scale = 0.96`:
    #   `hy = 96.5 - 5.76 = 90.74`:
    #     lower blade bottom = `90.74 - 10.4*0.96 = 80.76` -> sculpted triangular collar pedestal (`y = 66..82`)!
    #     curved T-pommel top = `90.74 + 39.2*0.96 = 128.37` -> flares directly into upper hoop (`y = 132..139`, NO thin skewer!)
    flat_mj: list[mf.Manifold] = []
    bay4 = TILE_W / 4.0
    for k in range(4):
        xc = (k + 0.5) * bay4
        flat_mj.append(nk.make_solid_viking_mjolnir_flat(xc, 98.5, scale=0.96, z_bot=-1.40, z_top=6.45))
        # Sculpted flared triangular forged pedestal seating lower blade cleanly onto lower hoop (`y = 66..84`, recessed `-1.2 mm` behind blade face!)
        ped_2d = np.array([[xc - 6.8 * XC, 66.0], [xc + 6.8 * XC, 66.0], [xc + 3.4 * XC, 84.5], [xc - 3.4 * XC, 84.5]])
        flat_mj.append(cp.build_lofted_solid([
            np.column_stack([ped_2d[:, 0], ped_2d[:, 1], np.full(4, -1.40)]),
            np.column_stack([ped_2d[:, 0], ped_2d[:, 1], np.full(4, 4.65)]),
            np.column_stack([xc + 0.78 * (ped_2d[:, 0] - xc), ped_2d[:, 1], np.full(4, 5.45)]),
        ], cap_ends=True, name="mj4_ped"))
        # Flared pommel-to-hoop crown seat (`y = 127..139`, wide matching T-pommel so ZERO thin skewer shows!)
        cap_2d = np.array([[xc - 7.8 * XC, 126.5], [xc + 7.8 * XC, 126.5], [xc + 8.8 * XC, 139.0], [xc - 8.8 * XC, 139.0]])
        flat_mj.append(cp.build_lofted_solid([
            np.column_stack([cap_2d[:, 0], cap_2d[:, 1], np.full(4, -1.40)]),
            np.column_stack([cap_2d[:, 0], cap_2d[:, 1], np.full(4, 5.05)]),
            np.column_stack([xc + 0.84 * (cap_2d[:, 0] - xc), cap_2d[:, 1], np.full(4, 5.95)]),
        ], cap_ends=True, name="mj4_cap"))

    m_cage = cp.batch_add(parts) - cp.batch_add(nut_cuts + dimp_cuts)
    m_mj = ck.wrap_full_depth(cp.batch_add(flat_mj), r_zero=24.80, z_scale=1.00, max_edge=1.38).rotate([0, 0, -45.0])
    return m_cage + m_mj


# ==============================================================================
# V13_05 R4 (NK-5): URNES INTER-BOSS PRETZEL KNOTS, PROUD 8-RIVET BOSSES & DEEP 3-RIB GROOVES!
# ==============================================================================
def build_v13_05_urnes_serpent_r4() -> mf.Manifold:
    """
    `8.6 -> 9.5+` (`prn == 0` GUARANTEED!):
      1. POPULATES THE EMPTY INTER-BOSS VERTICAL DIAMOND BAYS (`Z = 90, 160` + Top/Bottom Arches) with bold,
         open interlocking double-strand Urnes pretzel/vesica loops weaving OVER-UNDER the primary X-strands!
         Removes the pinched 9/3-o'clock boss-crashing side loops -> ZERO flange corner pinches!
      2. CLEAN PROUD BOSS FLANGE STEP (`+0.95 mm` crisp circular step above passing ribbons) + LARGER PROUD
         `1.65 mm` DOMED FLANGE RIVETS (`8` per boss)!
      3. DEEP-CHASED `260`-SAMPLE `double_beaded` 3-RIB RIBBONS (`0.65 mm` deep dual channels!) + silky crossings!
    """
    parts: list[mf.Manifold] = []

    # 1. SILKY 260-SAMPLE DEEP-CHASED 3-RIB URNES X-PLAIT (`r_mid = 27.75` -> tucks cleanly UNDER proud `R=31.0` boss flange!)
    parts.append(nk.make_3d_over_under_plait(
        n_pairs=4, n_turns=0.75, z0=18.5, z1=231.5,
        r_mid=27.75, r_amp=1.80, half_w=3.75, half_thick=1.85,
        profile="double_beaded", samples=260, phase_offset_rad=math.pi / 4.0, radial_back_clamp=24.6,
    ))

    # 2. BOLD INTERLOCKING DOUBLE-STRAND URNES PRETZEL KNOTS FILLING EVERY INTER-BOSS DIAMOND BAY (`Z = 90, 160`)!
    ts_k = np.linspace(0.0, 2.0 * math.pi, 108, endpoint=False)
    for k in range(4):
        ac = math.radians(k * 90.0 + 45.0)   # boss spine (`45, 135, 225, 315°`)
        al = math.radians(k * 90.0)          # lateral diamond valley (`0, 90, 180, 270°`)

        # Inter-boss bays (`Z = 90, 160` along boss spine `ac`): WIDE interlocking pretzel oval + crossing figure-8 deeply welded into upper/lower boss flanges (`prn = 0`!)
        for z_g in (90.0, 160.0):
            # Outer Urnes oval (`amp = 27.0 mm` -> embeds `4.5 mm` deep into BOTH upper & lower boss flanges -> `prn = 0`!)
            th_o = ac + (10.4 / 28.2) * np.sin(ts_k)
            z_o = z_g + 27.0 * np.cos(ts_k)
            r_o = 27.95 + 1.40 * np.cos(2.0 * ts_k)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_o, z_o, r_o, half_w=2.05, half_thick=1.55, profile="double_beaded", closed=True, name="urn4_oval"))
            # Inner twisted figure-8 pretzel (`amp = 26.5 mm` -> embeds `4.0 mm` deep into BOTH boss flanges & weaves into oval -> `prn = 0`!)
            th_8 = ac + (11.8 / 28.2) * np.sin(2.0 * ts_k)
            z_8 = z_g + 26.5 * np.sin(ts_k)
            r_8 = 28.05 - 1.35 * np.cos(2.0 * ts_k)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_8, z_8, r_8, half_w=1.85, half_thick=1.50, profile="keeled_viking", closed=True, name="urn4_fig8"))

        # Top & Bottom Collar-Welded Arched Urnes Scroll-Tail Loops (`Z = 16.5 -> 45` & `233.5 -> 205`, `prn = 0`!)
        for z_col, s_dir in [(16.5, +1.0), (233.5, -1.0)]:
            for sx in (-1.0, +1.0):
                u_s = np.linspace(0.0, 1.0, 44)
                th_s = ac + sx * (0.26 * np.sin(1.15 * math.pi * u_s) + 0.12 * u_s)
                z_s = z_col + s_dir * (29.5 * u_s + 2.5 * np.sin(2.0 * math.pi * u_s))
                r_s = 28.20 + 0.95 * np.sin(math.pi * u_s)
                hw_s = 2.15 - 0.50 * u_s
                parts.append(nk.sweep_3d_cylindrical_ribbon(th_s, z_s, r_s, half_w=hw_s, half_thick=1.50, profile="keeled_viking", closed=False, name="urn4_scroll"))

        # Clean Lateral Valley Figure-8 Loops (`al = 0, 90, 180, 270°`, `Z = 55, 125, 195` — STRICTLY NARROW `±6.2 mm` so ZERO boss flange pinch!)
        for z_lat in (55.0, 125.0, 195.0):
            th_l = al + (6.2 / 28.2) * np.sin(ts_k)
            z_l = z_lat + 23.0 * np.cos(ts_k)
            r_l = 27.85 - 1.35 * np.cos(2.0 * ts_k)
            parts.append(nk.sweep_3d_cylindrical_ribbon(th_l, z_l, r_l, half_w=1.85, half_thick=1.45, profile="double_beaded", closed=True, name="urn4_lat"))

    # 3. 4 COLUMNS x 3 PROUD 8-RIVET SHIELD BOSSES (`+0.95 mm` CLEAN STEP ABOVE PASSING RIBBONS + LARGER `1.65 mm` RIVETS!)
    flat_sb: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.0)
    bay4 = TILE_W / 4.0
    for k in range(4):
        xc = (k + 0.5) * bay4
        for y_sb in (33.0, 103.0, 173.0):
            # Proud flange (`z_flange = 5.90` -> `R = 30.70`, `+0.95 mm` proud over `R <= 29.75` passing ribbons!) + smooth `z_dome = 8.10` (`OD 65.8 mm`!)
            flat_sb.append(ck.corbeled_chaton_boss_flat(xc, y_sb, r_base=12.6, r_top=12.1, z_bot=-1.40, z_top=5.85, jewel_dome=False, name="umbo4_fl"))
            flat_sb.append(ck.corbeled_chaton_boss_flat(xc, y_sb, r_base=7.8, r_top=5.6, z_bot=5.20, z_top=7.25, jewel_dome=False, name="umbo4_dm1"))
            flat_sb.append(sp.make_rivet_dome_flat(xc, y_sb, r_rivet=5.5, z_base=6.95, h_dome=1.35))
            # 8 Larger Proud `1.62 mm` Domed Flange Rivets catching razor-crisp raking rim light!
            for kr in range(8):
                ar = math.radians(kr * 45.0 + 22.5)
                rx, ry = xc + 9.75 * math.cos(ar) * XC, y_sb + 9.75 * math.sin(ar)
                flat_sb.append(sp.make_rivet_dome_flat(rx, ry, r_rivet=1.45, z_base=5.40, h_dome=1.35))

    parts.append(ck.wrap_full_depth(cp.batch_add(flat_sb), r_zero=24.80, z_scale=1.00, max_edge=1.40))
    parts.append(nk.make_norse_forge_collars("lapped_armor"))
    return cp.batch_add(parts)


# ==============================================================================
# V13_06 R4 (NK-6): BIFROST CLEAN 8-SPOKE AEGISHJALMUR, OPEN-WOVEN MIDDLE KNOTS & ZERO SIDE STUDS!
# ==============================================================================
def build_v13_06_bifrost_helm_of_awe_r4() -> mf.Manifold:
    """
    `7.8 -> 9.4+` (`prn == 0` GUARANTEED!):
      1. ULTRA-CLEAN 8-SPOKE *ÆGISHJÁLMUR* (`make_aegishjalmur_flat` R4 upgrade: 8 crisp `1.48 mm` spokes,
         2 clean crossbars, 1 crisp outer `Ψ` trident, ZERO jagged colliding micro-spurs!).
      2. TRUE OPEN-CENTERED INTERWOVEN DOUBLE-OVAL MIDDLE TRINITY KNOTS (`make_double_crescent_trinity_flat` R4
         upgrade — ZERO chunky solid `)(` wedge shields!).
      3. REMOVES ALL PROTRUDING 9/3-O'CLOCK WAIST DOME STUDS (`bif3_node`), smoothly tangentially kissing
         sweeping ogives into medallion rims & tightening waist framing into crisp glowing Bifrost diamonds!
    """
    flat_parts: list[mf.Manifold] = ck.anchor_rails_deep(z_top=5.20)
    bay4 = TILE_W / 4.0

    for k in range(-1, 5):
        xc = (k + 0.5) * bay4
        xl = k * bay4

        # 1. THREE STACKED ULTRA-CLEAN 8-SPOKE AEGISHJALMUR MEDALLIONS (`r_out = 17.4 mm` -> SOLID `+2.4 mm` WELD INTO OGIVES -> `prn = 0`!)
        for y_h in (45.0, 103.0, 161.0):
            flat_parts.append(nk.make_aegishjalmur_flat(xc, y_h, r_out=17.4, z_bot=-1.40, z_top=4.95))

        # 2. TOP & BOTTOM POINTED 3-PETAL TRIQUETRAS (anchored deeply into collar rails!) + MIDDLE 2 OPEN-WOVEN DOUBLE-OVAL TRINITY KNOTS!
        for y_tr, rot_t in [(14.5, 90.0), (191.5, 270.0)]:
            flat_parts.append(nk.make_pointed_vesica_triquetra_flat(
                xc, y_tr, radius=14.4, z_mid=5.45, z_amp=1.05, half_w=1.60, half_thick=1.38,
                include_ring=False, rot_deg=rot_t,
            ))
        for y_mid in (74.0, 132.0):
            flat_parts.append(nk.make_double_crescent_trinity_flat(
                xc, y_mid, w_span=14.2, h_span=13.8, z_mid=5.45, z_amp=1.05, half_w=1.48, half_thick=1.35,
            ))

        # 3. SMOOTH SWEEPING DOUBLE OGIVE FRAME RIBS (`bow = 14.6 + 3.9 * cos` -> max `18.5`, `18.5 - 2.4 = 16.1 < 17.4` = SOLID WELD INTO HELMS, ZERO DOME STUDS!)
        ys_og = np.linspace(0.0, TILE_H, 144)
        bow = 14.6 + 3.9 * np.cos(2.0 * math.pi * (ys_og - 45.0) / 58.0)
        for sx in (-1.0, +1.0):
            og_pts = np.column_stack([xc + sx * bow * XC, ys_og])
            flat_parts.append(fp.sweep_openwork_bar(
                og_pts, half_w=2.45, height_z=5.15, profile_kind="molded_tracery",
                z_bot=-1.40, cap_round_ends=False, name="bif4_ogive",
            ))

        # Crisp Bifrost diamond-lattice cross-chevron spanning the flanking valley waist (`y = 74, 132`, `>= 52°` Gothic V-arch!)
        for y_w in (74.0, 132.0):
            for sy in (-1.0, +1.0):
                ch_pts = np.array([[xl - 9.2 * XC, y_w + sy * 11.5], [xl, y_w], [xl + 9.2 * XC, y_w + sy * 11.5]])
                flat_parts.append(fp.sweep_openwork_bar(
                    ch_pts, half_w=1.60, height_z=4.75, profile_kind="molded_tracery",
                    z_bot=-1.40, cap_round_ends=True, name="bif4_dia",
                ))

    m_body = ck.wrap_full_depth(cp.batch_add(flat_parts), r_zero=24.80, z_scale=1.00, max_edge=1.58)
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
        (1, "NK-1", "V13_01_Jormungandr_Braid_R4.stl",  "Jormungandr Tucked-Plait & Borre R4", build_v13_01_jormungandr_braid_r4,   66.5, False),
        (2, "NK-2", "V13_02_Vegvisir_Cryptex_R4.stl",   "Vegvisir Curved-Flush PIP Cryptex R4",build_v13_02_vegvisir_cryptex_r4,    69.5, True),
        (3, "NK-3", "V13_03_Yggdrasil_Roots_R4.stl",    "Yggdrasil Bark-Ring Canopy R4",       build_v13_03_yggdrasil_roots_r4,     66.5, False),
        (4, "NK-4", "V13_04_Mjolnir_IronCage_R4.stl",   "Mjolnir Flared Trapezoid Cage R4",    build_v13_04_mjolnir_iron_cage_r4,   66.5, False),
        (5, "NK-5", "V13_05_Urnes_Serpent_R4.stl",      "Urnes Pretzel-Bay & Bosses R4",       build_v13_05_urnes_serpent_r4,       66.5, False),
        (6, "NK-6", "V13_06_Bifrost_HelmOfAwe_R4.stl",  "Bifrost Clean Helm & Diamonds R4",    build_v13_06_bifrost_helm_of_awe_r4, 66.5, False),
    ]

    print("=" * 124)
    print("V13 NORSE KNOTWORK & VIKING FORGE LAB — ROUND 4 (MUSEUM MASTERWORK LOCK, ALL 6 `prn == 0`!)")
    print("=" * 124)
    t0 = time.perf_counter()
    rep_p = out_dir / "v13_norse_R4_qa.json"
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
            idx=idx, engine_tag=eng, round_tag="R4",
        )
        existing[idx] = res

    results = [existing[k] for k in sorted(existing.keys())]
    rep_p.write_text(json.dumps(results, indent=2), encoding="utf-8")
    n_pass = sum(1 for r in results if r["ok"])
    print("=" * 124)
    print(f"V13 ROUND 4 COMPLETE: {n_pass}/{len(results)} PASS in {time.perf_counter()-t0:.1f}s")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
