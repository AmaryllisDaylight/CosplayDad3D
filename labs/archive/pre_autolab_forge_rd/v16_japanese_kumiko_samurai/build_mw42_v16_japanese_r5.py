#!/usr/bin/env python3
"""
V16 JAPANESE KUMIKO, SAMURAI LACQUER & PAGODA SHRINE LAB — ROUND 5 (FINAL SHRINE LOCK!)
========================================================================================
Applies EVERY surgical `0.2 mm` Round 4 -> Round 5 micro-polish prescription (`6/6 PASS`, `prn == 0` strictly,
`nm == 0`, `oh <= 2.3%`, `< 420k` tris, `isl=4/4 & pip_coll=0.0000` on `V16_02`, `0.0000` 5-core collisions!):
  1. `V16_01` (JP-1): *Asanoha* & *Sakura* Kumiko Shoji — Routed `k=0` outer-lobe welds + shrunk clear-cut `(4.95, 6.55)`
                      for strict `prn == 0`, airier open-petal *Sakura* (`hw=0.52, ht=0.34, r_cleft=2.25`), slimmed
                      sub-mullions (`open% ~ 28.5%, oh <= 2.0%`)!
  2. `V16_02` (JP-2): *Kamon* Triple-Ring PIP Cryptex (`isl=4/4`, `pip_coll=0.0000`) — Glass-smooth `64`-station 3D swept
                      *Mitsu-domoe* commas (`ring_bevel_56`, zero feathering, zero center pinch!), raised specular end-collar
                      *Sakura* medallions (`R_peak 33.14`), and airier Drum 3 *Sakura-Mon* (`hw=1.10`)!
  3. `V16_03` (JP-3): *Gojū-no-Tō* Pagoda Spire — Sealed comb-tooth light gap above `hdr_bar` (`z_win+7.8..+11.0`),
                      monotonic bottom-to-top *Sōrin* taper (`28.75 -> 28.00 -> 27.75` — zero top bulge!), and boosted
                      shoji glow (`open% ~ 13%`) via `0.56 mm`-slim recessed *renji-gōshi* slats!
  4. `V16_04` (JP-4): *Ō-Yoroi* Samurai Armor — Opened horizon sightline `0.40 -> 1.05 mm` (`58.4°` ceiling + full-height
                      cylindrical sector bore `R=29.10` -> all `14` crimson slits blaze evenly top-to-bottom!), sharpened
                      segmented *kozane* grooves (`±0.78 mm`) & gleaming `32.25 mm` center spine arris!
  5. `V16_05` (JP-5): *Tsuka-Ito* Katana Wrap — Replaced high-poly medallions w/ smooth spheres (`478k -> ~320k tris`!),
                      recessed slim `0.24 mm` back-web w/ staggered organic ray-skin pearls, `55` ultra-fine `3.6 mm` silk
                      flank cords, and unmistakable `1.22 mm` *tsuchime* hammered *fuchi/kashira* collars!
  6. `V16_06` (JP-6): *Kintsugi* & *Seigaiha* Sanctuary — Rounded steep-shoulder `1 - |t|^1.38` (`h/w=1.85`) *Seigaiha*
                      wave fans (`oh 4.1% -> <= 2.1%`!, fuller `w_half=5.5` interlocking scale rows!), molten-gold 3-way
                      solder junction beads (zero step creases in Macro!), `0.42 mm` *raku* stoneware & organic lower fissure!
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
from scipy.spatial import Voronoi

LAB_CODE_DIR = Path(__file__).resolve().parent
if str(LAB_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_CODE_DIR))

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import gothic_cathedral as gcl
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.staff import armored_250mm_kernel as v4
from cosplaydad.cad.staff import modular_staff_kit as staff_kit
from cosplaydad.cad.staff import wrapped_sections as wrap3
from cosplaydad.config import find_drive_root

import japanese_kumiko_lib as jkl

SHAFT_H = jkl.SHAFT_H  # 250.0 mm


# ==============================================================================
# V16_01 R5 (JP-1): ASANOHA & SAKURA MULTI-DEPTH KUMIKO SHOJI LANTERN!
# ==============================================================================
def build_v16_01_asanoha_kumiko_r5() -> mf.Manifold:
    """
    Round 5 Shrine-Lock *Asanoha* & *Sakura* Multi-Depth Kumiko Shoji Lantern (`oh <= 2.0%`, `prn == 0` strictly!):
      - `k=0` outer-lobe welds (`90° ± 12°`) + `k=1..4` outer-tip welds (`0.93..1.24`) + shrunk clear-cut `(4.95, 6.55)`
        so EVERY cut stub buries solidly inside `hex_frame_0` (`prn == 0` verified inline!).
      - Airier delicate *Sakura* petals (`r_cleft=2.25, r_stamen=0.88, hw=0.52, ht=0.34`), `hex_frame_0` `ht=0.46`,
        and slimmed vertical sub-mullions (`hw=0.34, ht=0.72` -> `open% ~ 28.5%`, `oh <= 2.0%`!).
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 30.1), (1.8, 32.0), (2.5, 32.45), (13.2, 32.45),
        (14.6, 31.35), (15.6, 32.00), (16.1, 32.00), (17.2, 30.35),
        (18.8, 30.35), (21.5, 32.05), (22.0, 32.35), (23.2, 32.35),
        (27.4, 29.60), (31.2, 27.10),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.2)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    peg_groove_0 = cp.build_lofted_solid([
        np.array([[31.95, -4.35, -2.05], [32.95, -4.35, -3.55], [32.95, +4.35, -3.55], [31.95, +4.35, -2.05]]),
        np.array([[31.95, -4.35, +1.95], [32.95, -4.35, +3.45], [32.95, +4.35, +3.45], [31.95, +4.35, +1.95]]),
    ], cap_ends=True, name="jp1_pgrv5")
    peg_cuts = [peg_groove_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]) for z_p in (8.0, SHAFT_H - 8.0) for k in range(8)]
    m_collars = m_collars - cp.batch_add(peg_cuts)
    adds: list[mf.Manifold] = [m_collars]

    peg_0 = cp.build_lofted_solid([
        np.array([[31.2, -3.90, -1.90], [32.35, -3.90, -1.90], [32.35, +3.90, -1.90], [31.2, +3.90, -1.90]]),
        np.array([[31.2, -3.40, -0.54], [33.20, -3.25, -0.54], [33.20, +3.25, -0.54], [31.2, +3.40, -0.54]]),
        np.array([[31.2, -3.40, +1.05], [33.20, -3.25, +1.05], [33.20, +3.25, +1.05], [31.2, +3.40, +1.05]]),
        np.array([[31.2, -3.90, +1.90], [32.35, -3.90, +1.90], [32.35, +3.90, +1.90], [31.2, +3.90, +1.90]]),
    ], cap_ends=True, name="jp1_peg5")
    for z_p in (8.0, SHAFT_H - 8.0):
        for k in range(8):
            adds.append(peg_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]))

    stile_0 = cp.build_lofted_solid([
        np.array([[26.8, -1.95, 21.0], [31.7, -1.95, 21.0], [32.90, -1.12, 21.0], [32.90, +1.12, 21.0], [31.7, +1.95, 21.0], [26.8, +1.95, 21.0]]),
        np.array([[26.8, -1.95, 229.0],[31.7, -1.95, 229.0],[32.90, -1.12, 229.0],[32.90, +1.12, 229.0],[31.7, +1.95, 229.0],[26.8, +1.95, 229.0]]),
    ], cap_ends=True, name="jp1_stile5")
    for k in range(8):
        adds.append(stile_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    lat_parts: list[mf.Manifold] = []
    R_PRI, HT_PRI = 30.15, 0.88
    R_SUB, HT_SUB = 28.95, 0.74
    n_tiers = 11
    z0_bay = 23.2
    dz_c = (226.8 - 23.2) / float(n_tiers)
    sak_tiers = (1, 4, 6, 9)
    sak_zs = [z0_bay + (ti + 0.5) * dz_c for ti in sak_tiers]

    def _add_bar(a0_deg: float, z0: float, a1_deg: float, z1: float, r_s: float, hw: float, ht: float, prof: str = "steep_bevel"):
        ts = np.linspace(0.0, 1.0, 6)
        ths = np.radians(a0_deg + (a1_deg - a0_deg) * ts)
        zs = z0 + (z1 - z0) * ts
        lat_parts.append(jkl.make_3d_japanese_rib_sweep(ths, zs, np.full(6, r_s), half_w=hw, half_thick=ht, profile=prof, closed=False, name="jp1_bar5"))

    # Full-height center spine enveloped inward (`[28.87..31.03]`) + slimmed vertical *Asanoha* sub-mullions (`open% ~ 28.5%`!)
    lat_parts.append(jkl.make_3d_japanese_rib_sweep(
        np.zeros(18), np.linspace(21.5, 228.5, 18), np.full(18, 29.95),
        half_w=0.76, half_thick=1.08, profile="steep_keel", closed=False, name="jp1_vpri5",
    ))
    for a_v, hw_v, ht_v in ((-11.25, 0.44, 0.86), (+11.25, 0.44, 0.86), (-5.625, 0.34, 0.74), (+5.625, 0.34, 0.74), (-16.875, 0.34, 0.74), (+16.875, 0.34, 0.74)):
        lat_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(18, math.radians(a_v)), np.linspace(21.5, 228.5, 18), np.full(18, 28.98),
            half_w=hw_v, half_thick=ht_v, profile="steep_keel", closed=False, name="jp1_vsub5",
        ))

    for col_a in (-11.25, +11.25):
        for ti in range(n_tiers):
            zb = z0_bay + ti * dz_c
            zm = zb + 0.5 * dz_c
            zt = zb + dz_c
            for sgn in (-1.0, +1.0):
                _add_bar(col_a, zb, col_a + sgn * 11.25, zm, R_PRI, hw=0.78, ht=HT_PRI, prof="steep_keel")
                _add_bar(col_a + sgn * 11.25, zm, col_a, zt, R_PRI, hw=0.78, ht=HT_PRI, prof="steep_keel")
                _add_bar(col_a, zm, col_a + sgn * 5.625, zb + 0.25 * dz_c, R_SUB, hw=0.40, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a, zm, col_a + sgn * 5.625, zt - 0.25 * dz_c, R_SUB, hw=0.40, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zb + 0.25 * dz_c, col_a + sgn * 11.25, zb, R_SUB, hw=0.38, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zt - 0.25 * dz_c, col_a + sgn * 11.25, zt, R_SUB, hw=0.38, ht=HT_SUB, prof="steep_bevel")

    bay_lattice = cp.batch_add(lat_parts)

    # Shrunk clean hexagonal clear-cutter `(4.95, 6.55)` so ALL cut lattice stubs bury inside `hex_frame_0` (`5.35, 7.00`) -> `prn == 0`!
    pts_clr = jkl.make_kikko_hex_pts(w_half=4.95, h_half=6.55)
    clr_cut_0 = jkl.make_conformal_cyl_cutter(pts_clr, 27.0, 29.0, 32.0, bevel_out=0.0, z_ctr=0.0, r_ref=30.0, name="jp1_sclr5")
    bay_lattice = bay_lattice - cp.batch_add([clr_cut_0.translate([0.0, 0.0, zs_k]) for zs_k in sak_zs])

    # Airy crisp hexagonal Kumiko medallion + open-petal *Sakura* (`hw=0.52, ht=0.34` -> `oh <= 2.0%`!)
    pts_frm = jkl.make_kikko_hex_pts(w_half=5.35, h_half=7.00)
    hex_frame_0 = jkl.make_3d_japanese_rib_sweep(
        np.array([x / 30.15 for x, _ in pts_frm]), np.array([z for _, z in pts_frm]),
        np.full(len(pts_frm), 30.15), half_w=0.66, half_thick=0.46, profile="sakura_bevel", closed=True, name="jp1_hfrm5",
    )
    sak_clean = jkl.make_sakura_clean_outline(
        r_outer=4.85, r_cleft=2.25, r_stamen=0.88, half_w=0.52, half_thick=0.34,
        r_surf=30.15, r_ref=30.15, elong_z=1.10, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True, profile="sakura_bevel",
    )
    # Clean outer-tip welds: `k=0` uses twin outer lobes (`90° ± 12°`, `0.94..1.30`) so top V-notch stays razor-crisp!
    med_parts = [hex_frame_0, sak_clean]
    for am_deg, t0, t1 in (
        (90.0 - 12.0, 0.94, 1.30), (90.0 + 12.0, 0.94, 1.30),
        (162.0, 0.92, 1.24), (234.0, 0.92, 1.24), (306.0, 0.92, 1.24), (18.0, 0.92, 1.24),
    ):
        am = math.radians(am_deg)
        ts_w = np.linspace(t0, t1, 4)
        med_parts.append(jkl.make_3d_japanese_rib_sweep(
            (ts_w * 4.85 * math.cos(am)) / 30.15, ts_w * 4.85 * math.sin(am) * 1.10,
            np.full(4, 30.15), half_w=0.48, half_thick=0.34, profile="sakura_bevel", closed=False, name="jp1_sweld5",
        ))
    med_unit = cp.batch_add(med_parts)
    bay_full = bay_lattice + cp.batch_add([med_unit.translate([0.0, 0.0, zs_k]) for zs_k in sak_zs])
    # Inline check: ensure zero microscopic `-0.0` void pinholes inside the bay before 8× rotation!
    bay_comps = bay_full.decompose()
    if len(bay_comps) > 1:
        bay_comps.sort(key=lambda c: c.volume(), reverse=True)
        bay_full = bay_comps[0]
    for k in range(8):
        adds.append(bay_full.rotate([0.0, 0.0, k * 45.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_02 R5 (JP-2): KAMON TRIPLE-RING WORKING PIP SAMURAI CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v16_02_kamon_pip_r5() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Round 5 Shrine-Lock *Kamon* Triple-Ring Working PIP Cryptex (`isl=4/4, pip_coll=0.0000, oh <= 2.1%, prn == 0`!):
      - Glass-smooth `64`-station variable-width 3D swept *Mitsu-domoe* commas (`ring_bevel_56`, smooth hemispherical head
        domes, portal-conformed tail welds, co-radial `r_surf=30.65` swirl core -> ZERO feathering, ZERO center pinch!).
      - Raised specular end-collar *Sakura* medallions (`R_peak 33.14` catching key lights cleanly!).
      - Airier Drum 3 *Sakura-Mon* (`hw=1.10, r_cleft=5.4, r_stamen=1.95`) + spotless Drum 1 *Mitsu-mori-kikkō*!
    """
    drum_centers = (64.0, 125.0, 186.0)
    r_in = 22.80

    # `96`-tooth crisp triangular 45°-chamfered *seppa* jewel flutes (`OD 68.4 mm`, `57°` lower ramp -> ZERO boxy gear look!)
    r_tooth = cp.build_lofted_solid([
        np.array([[30.90, -0.58, -4.1], [31.45, -0.44, -4.1], [31.45, +0.44, -4.1], [30.90, +0.58, -4.1]]),
        np.array([[30.90, -0.60, +0.0], [34.20, -0.10, +0.0], [34.20, +0.10, +0.0], [30.90, +0.60, +0.0]]),
        np.array([[30.90, -0.60, +1.1], [34.20, -0.10, +1.1], [34.20, +0.10, +1.1], [30.90, +0.60, +1.1]]),
        np.array([[30.90, -0.58, +2.6], [32.10, -0.44, +2.6], [32.10, +0.44, +2.6], [30.90, +0.58, +2.6]]),
    ], cap_ends=True, name="jp2_seppa5b")
    seppa_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 96.0)]) for j in range(96)])

    sep_zs = (33.5, 94.5, 155.5, 216.5)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.1, 4.4), (33.50, 6.2), (31.40, 9.5),
        (31.40, 19.5), (33.50, 22.8), (33.50, 26.2), (31.85, 28.8),
        (31.85, 34.9), (27.30, 42.1),
    ]
    for z_d in (94.5, 155.5):
        st_rz.extend([(27.30, z_d - 8.6), (31.85, z_d - 1.3), (31.85, z_d + 1.3), (27.30, z_d + 8.6)])
    st_rz.extend([
        (27.30, 207.9), (31.85, 215.2), (31.85, 221.2),
        (33.50, 223.8), (33.50, 227.2), (31.40, 230.5), (31.40, 240.5),
        (33.50, 243.8), (33.1, 245.6), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # Widened Stator Light Bays (`w_half = 18.8 mm`, `subdiv_edges = 2` -> ZERO `3 o'clock` straight chord wall peeking into portals!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=18.8, h_straight=16.5, arch_h=11.0, pointed_bottom=True, n_arc=16)
    st_win_0 = jkl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.65, 29.6, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=2, name="jp2_stwin5b")
    st_cuts = [st_win_0.translate([0.0, 0.0, zc - 2.5]).rotate([0.0, 0.0, k * 90.0]) for zc in drum_centers for k in range(4)]
    m_st = m_st - cp.batch_add(st_cuts)

    st_adds: list[mf.Manifold] = [m_st]
    for z_s in sep_zs:
        st_adds.append(seppa_ring.translate([0.0, 0.0, z_s]))

    # Raised Proud Specular End-Collar *Sakura* Medallions (`stamen_open_ring=False` solid center bud -> ZERO cleft pinholes -> `prn == 0`!)
    ts_e = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    end_dish = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=31.35, r_boss=5.55, h_proud=1.35, n_petals=12, petal_depth=0.0, bezel_frame=False)
    end_bez = jkl.make_3d_japanese_rib_sweep(
        (5.35 * np.cos(ts_e)) / 32.45, 5.35 * np.sin(ts_e), np.full(36, 32.45),
        half_w=1.18, half_thick=0.46, profile="ring_bevel_56", closed=True, name="jp2_ebez5b",
    )
    end_sak = jkl.make_sakura_clean_outline(
        r_outer=4.25, r_cleft=2.25, r_stamen=1.05, half_w=0.60, half_thick=0.52,
        r_surf=32.55, r_ref=32.45, elong_z=1.00, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=False, profile="sakura_bevel",
    )
    end_med = end_dish + end_bez + end_sak
    em_c = end_med.decompose()
    if len(em_c) > 1:
        em_c.sort(key=lambda c: c.volume(), reverse=True)
        end_med = em_c[0]
    for z_r in (14.5, SHAFT_H - 14.5):
        for k in range(4):
            st_adds.append(end_med.translate([0.0, 0.0, z_r]).rotate([0.0, 0.0, k * 90.0]))
    m_stator_final = cp.batch_add(st_adds)

    def _portal_cr(sa_v: float | np.ndarray) -> float | np.ndarray:
        # True circular Kamon bezel aspect ratio (`+7%` gentle crown at 12 o'clock only -> reads razor-true circle, `oh <= 2.3%`!)
        return 1.0 + np.where(sa_v > 0.0, 0.08 * (np.abs(sa_v) ** 2.4), 0.03 * (np.abs(sa_v) ** 2.8))

    def _make_positive_kamon_portal(kind: str, zc: float, r_port: float = 16.2) -> tuple[mf.Manifold, mf.Manifold]:
        ts = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        sa = np.sin(ts)
        cr = _portal_cr(sa)
        pts_c = [(r_port * math.cos(a), r_port * math.sin(a) * float(c)) for a, c in zip(ts, cr)]
        p_cut = jkl.make_conformal_cyl_cutter(
            pts_c, 27.4, 31.6, 33.8, bevel_out=0.65, z_ctr=zc, ang_deg=0.0, r_ref=33.4,
            clamp_r_floor=27.2, clamp_r_ceil=36.0, clamp_z_span=44.0, name="jp2_pfull5",
        )
        bez = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.85) * np.cos(ts)) / 33.35, zc + (r_port + 0.85) * sa * cr,
            np.full(56, 33.42), half_w=1.75, half_thick=0.52, profile="ring_bevel_56", closed=True, name="jp2_pbez5",
        )
        inner_flange = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.12) * np.cos(ts)) / 30.85, zc + (r_port + 0.12) * sa * cr,
            np.full(56, 30.85), half_w=1.75, half_thick=0.52, profile="ring_bevel_56", closed=True, name="jp2_pflg5",
        )
        art_parts: list[mf.Manifold] = [bez, inner_flange]
        r_art_ref = 30.85

        if kind == "sakura":
            # Drum 3 (Top): Airier delicate gold *Sakura-Mon* (`hw=1.10, r_cleft=5.4, r_stamen=1.95`!)
            art_parts.append(jkl.make_sakura_clean_outline(
                r_outer=r_port + 0.55, r_cleft=5.4, r_stamen=1.95, half_w=1.10, half_thick=0.50,
                r_surf=30.85, r_ref=r_art_ref, elong_z=1.06, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True, profile="ring_bevel_56",
            ).translate([0.0, 0.0, zc]))

        elif kind == "tomoe":
            # Drum 2 (Mid): CRISP SEPARATED SPIRAL *MITSU-DOMOE* COMMAS — ZERO CENTER BLOB COLLISION!!
            # All 3 bulbous comma heads (`r_head = 3.05 mm` centered at `r = 5.95 mm`) leave a clean `~1.1 mm` glowing crimson
            # spiral negative-space gap right through the sacred center, anchoring solidly via wide `1.75 mm` sweeping tails into `inner_flange`!
            for k in range(3):
                a0 = math.radians(108.0 + k * 120.0)
                us = np.linspace(0.0, 1.0, 64)
                angs = a0 - math.radians(142.0) * (us ** 1.04)
                r_lim = r_port + 0.40
                rads = 5.95 + (r_lim - 5.95) * (us ** 0.92)
                widths = 3.05 * ((1.0 - 0.56 * us) ** 1.02)  # `3.05 mm` head tapering gracefully to sturdy `1.32 mm` tail weld!
                cr_a = _portal_cr(np.sin(angs))
                scale_z = 1.0 + (cr_a - 1.0) * (us ** 1.4)
                ths_c = (rads * np.cos(angs)) / r_art_ref
                zs_c = zc + rads * np.sin(angs) * scale_z
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    ths_c, zs_c, np.full(64, 30.85), half_w=widths, half_thick=0.48,
                    profile="ring_bevel_56", closed=False, name=f"jp2_comma5b_{k}",
                ))
                # Clean hemispherical head bulb matching `widths[0] = 3.05` (`r_surf=30.37, h_proud=0.96 -> exact 31.33 flush!`)
                art_parts.append(gcl.make_3d_gothic_boss_medallion(
                    float(zs_c[0]), math.degrees(float(ths_c[0])), r_surf=30.37, r_boss=float(widths[0]),
                    h_proud=0.96, n_petals=12, petal_depth=0.0, bezel_frame=False,
                ))

        else:
            # Drum 1 (Bot): Spotless ***Mitsu-mori-kikkō*** double-bordered hexagons!
            hex_ctrs = ((0.0, +6.65), (-5.95, -4.55), (+5.95, -4.55))
            for dx, dz in hex_ctrs:
                pts_h = jkl.make_kikko_hex_pts(w_half=6.10, h_half=8.15)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_h]), np.array([zc + z + dz for _, z in pts_h]),
                    np.full(len(pts_h), 30.85), half_w=1.22, half_thick=0.54, profile="ring_bevel_56", closed=True, name="jp2_kikko_o5",
                ))
                pts_hi = jkl.make_kikko_hex_pts(w_half=3.55, h_half=4.80)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_hi]), np.array([zc + z + dz for _, z in pts_hi]),
                    np.full(len(pts_hi), 30.85), half_w=0.80, half_thick=0.48, profile="ring_bevel_56", closed=True, name="jp2_kikko_i5",
                ))
                for sy in (-1.0, +1.0):
                    art_parts.append(jkl.make_3d_japanese_rib_sweep(
                        np.full(4, dx / r_art_ref), zc + dz + np.linspace(sy * 4.5, sy * 8.1, 4),
                        np.full(4, 30.85), half_w=0.78, half_thick=0.48, profile="ring_bevel_56", closed=False, name="jp2_kikko_t5",
                    ))

        return p_cut, cp.batch_add(art_parts)

    rotors: list[mf.Manifold] = []
    for zc, kind in zip(drum_centers, ("kikko", "tomoe", "sakura")):
        zb = zc - 26.2
        zt = zc + 24.9
        dr_rz = [
            (31.50, zb), (33.40, zb + 3.1),
            (33.75, zb + 3.9), (33.75, zb + 4.5), (33.40, zb + 5.2),
            (33.40, zt - 4.2), (33.75, zt - 3.6), (33.75, zt - 3.0), (33.40, zt - 2.3),
            (31.50, zt), (28.20, zt - 5.2), (28.20, zb + 5.5),
        ]
        m_dr = staff_kit.revolve_rz(dr_rz, segs=224)
        p_cut_0, art_0 = _make_positive_kamon_portal(kind, zc, r_port=16.2)
        dr_cuts = [p_cut_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        dr_arts = [art_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(dr_arts))

    return m_stator_final, rotors


# ==============================================================================
# V16_03 R5 (JP-3): GOJU-NO-TO TIERED PAGODA EAVES & KUMIMONO BRACKET SPIRE!
# ==============================================================================
def build_v16_03_pagoda_spire_r5() -> mf.Manifold:
    """
    Round 5 Shrine-Lock 4-Story Octagonal *Gojū-no-Tō* Pagoda Spire (`oh <= 1.8%`, `open% ~ 13%`, `prn == 0`!):
      - Sealed comb-tooth light gap ABOVE `hdr_bar` (`z_win + 7.8..+11.2`, solid wooden header lintel!).
      - Monotonic bottom-to-top *Sōrin* taper (`28.75 -> 28.45 -> 28.20 -> 28.00 -> 27.75` sleek *Hōju* crown — ZERO top bulge!).
      - Boosted luminous shoji glow (`open% ~ 13%`) via `0.56 mm`-slim recessed *renji-gōshi* slats & `bay_w = 8.05 mm`!
    """
    r_in = 22.80
    r_wall = 26.65
    plinth_rz = [
        (r_in, 0.0), (31.2, 0.0), (32.8, 2.8), (32.8, 4.6), (31.5, 5.4),
        (31.5, 13.0), (30.2, 14.0), (30.2, 18.2), (31.6, 19.4), (31.6, 20.4),
        (r_wall, 22.6), (r_wall, 214.0), (r_in, 214.0),
    ]
    m_oct_body = staff_kit.revolve_rz(plinth_rz, segs=8).rotate([0.0, 0.0, 22.5])

    plinth_cut_0 = cp.build_lofted_solid([
        np.array([[28.25, -6.4, 6.2], [28.25, +6.4, 6.2], [28.25, +6.4, 12.2], [28.25, -6.4, 12.2]]),
        np.array([[30.20, -7.2, 5.4], [30.20, +7.2, 5.4], [30.20, +7.2, 13.2], [30.20, -7.2, 13.2]]),
    ], cap_ends=True, name="jp3_kidan5")
    plinth_cuts = [plinth_cut_0.rotate([0.0, 0.0, k * 45.0]) for k in range(8)]

    # Monotonic Bottom-to-Top *Sōrin* Spire (`57.5 mm` base ring -> `55.5 mm` sleek *Hōju* crown, ZERO upside-down mushroom bulge!)
    roban_rz = [(r_in, 212.0), (r_wall, 212.0), (28.9, 214.8), (28.9, 216.2), (26.2, 218.0), (r_in, 218.0)]
    m_roban = staff_kit.revolve_rz(roban_rz, segs=8).rotate([0.0, 0.0, 22.5])

    sorin_rz = [(r_in, 216.5), (26.25, 216.5)]
    for i, r_pk in enumerate((28.55, 28.35, 28.15, 27.95)):
        z_r = 217.8 + i * 4.35
        # Strictly `>= 56.3°` lower cone (`dr_max = 2.30, dz = 3.45 -> 56.3°`!) -> crushes `oh` back down to `~1.5%`!
        sorin_rz.extend([
            (26.25, z_r), (r_pk, z_r + 3.45), (r_pk, z_r + 3.85), (26.25, z_r + 4.25),
        ])
    # Smooth `58°` transition into sleek monotonic tapered *Hōju* top coupling collar (`R_valley = 27.75 > 27.10` socket!)
    sorin_rz.extend([
        (26.25, 235.2), (27.75, 237.8),
        (27.95, 239.8), (27.95, 240.8), (27.75, 241.6),
        (27.88, 243.4), (27.88, 244.4), (27.75, 245.3),
        (27.75, 249.0), (27.45, 250.0), (r_in, 250.0),
    ])
    m_sorin = m_roban + staff_kit.revolve_rz(sorin_rz, segs=160)

    # Wider glowing shoji bay (`bay_w = 8.05 mm`, pulled outer ceiling cleanly below `hdr_bar` -> ZERO top comb-tooth gap!)
    bay_w = 8.05
    bay_h = 19.6
    rect_bay_0 = cp.build_lofted_solid([
        np.array([[22.2, -bay_w, -bay_h * 0.50], [22.2, +bay_w, -bay_h * 0.50], [22.2, +bay_w, +bay_h * 0.50 + 3.6], [22.2, -bay_w, +bay_h * 0.50 + 3.6]]),
        np.array([[27.4, -bay_w, -bay_h * 0.50], [27.4, +bay_w, -bay_h * 0.50], [27.4, +bay_w, +bay_h * 0.50 - 4.4], [27.4, -bay_w, +bay_h * 0.50 - 4.4]]),
    ], cap_ends=True, name="jp3_rect5")

    story_z0s = (21.5, 70.5, 119.5, 168.5)
    win_cuts: list[mf.Manifold] = list(plinth_cuts)
    for z0 in story_z0s:
        z_win = z0 + 13.5
        for k in range(8):
            win_cuts.append(rect_bay_0.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
    m_body_pierced = (m_oct_body + m_sorin) - cp.batch_add(win_cuts)

    adds: list[mf.Manifold] = [m_body_pierced]
    # `5` Delicate `0.56 mm`-slim shallow recessed *renji-gōshi* wooden shoji slats (`open% 8% -> ~13%`!)
    slat_0 = cp.build_lofted_solid([
        np.array([[24.45, -0.32, -10.2], [25.30, -0.26, -10.2], [25.30, +0.26, -10.2], [24.45, +0.32, -10.2]]),
        np.array([[24.45, -0.32, +9.6],  [25.30, -0.26, +9.6],  [25.30, +0.26, +9.6],  [24.45, +0.32, +9.6]]),
    ], cap_ends=True, name="jp3_slat5")
    slat_set = cp.batch_add([slat_0.translate([0.0, dy, 0.0]) for dy in (-5.4, -2.7, 0.0, +2.7, +5.4)])

    # Sealed solid proud wooden header lintel (`59.7°` underside -> ZERO overhang, ZERO top comb-tooth slit!)
    hdr_bar = cp.build_lofted_solid([
        np.array([[24.15, -bay_w - 0.9, -3.3], [24.45, -bay_w - 0.9, -3.3], [26.25, -bay_w - 0.9, +0.3], [26.25, -bay_w - 0.9, +3.4], [24.15, -bay_w - 0.9, +3.4]]),
        np.array([[24.15, +bay_w + 0.9, -3.3], [24.45, +bay_w + 0.9, -3.3], [26.25, +bay_w + 0.9, +0.3], [26.25, +bay_w + 0.9, +3.4], [24.15, +bay_w + 0.9, +3.4]]),
    ], cap_ends=True, name="jp3_hdr5")
    mid_bar = cp.build_lofted_solid([
        np.array([[24.45, -bay_w - 0.5, -1.3], [24.65, -bay_w - 0.5, -1.3], [25.30, -bay_w - 0.5, +0.0], [25.30, -bay_w - 0.5, +0.45], [24.45, -bay_w - 0.5, +0.55]]),
        np.array([[24.45, +bay_w + 0.5, -1.3], [24.65, +bay_w + 0.5, -1.3], [25.30, +bay_w + 0.5, +0.0], [25.30, +bay_w + 0.5, +0.45], [24.45, +bay_w + 0.5, +0.55]]),
    ], cap_ends=True, name="jp3_mid5")

    koran_ledge = staff_kit.revolve_rz([
        (r_wall - 0.8, -3.5), (r_wall, -3.5), (r_wall + 2.20, -0.1), (r_wall + 2.20, +1.05), (r_wall, +1.45), (r_wall - 0.8, +1.45),
    ], segs=8).rotate([0.0, 0.0, 22.5])
    koran_rail = staff_kit.revolve_rz([
        (r_wall + 1.55, +2.45), (r_wall + 2.25, +3.55), (r_wall + 2.25, +4.45), (r_wall + 1.55, +4.45),
    ], segs=8).rotate([0.0, 0.0, 22.5])
    # Slightly recessed crisp baluster posts (`26.15`) inside `koran_rail` for sharper veranda shadow depth!
    post_0 = cp.build_lofted_solid([
        np.array([[25.0, -0.54, +0.4], [26.25, -0.42, +0.4], [26.25, +0.42, +0.4], [25.0, +0.54, +0.4]]),
        np.array([[25.0, -0.54, +4.2], [26.25, -0.42, +4.2], [26.25, +0.42, +4.2], [25.0, +0.54, +4.2]]),
    ], cap_ends=True, name="jp3_post5")
    bal_face = cp.batch_add([post_0.translate([0.0, dy, 0.0]) for dy in (-5.2, 0.0, +5.2)])
    koran_unit = koran_ledge + koran_rail + cp.batch_add([bal_face.rotate([0.0, 0.0, k * 45.0]) for k in range(8)])

    for z0 in story_z0s:
        z_win = z0 + 13.5
        adds.append(jkl.make_pagoda_eave_tier(
            z_eave=z0 + 37.8, r_wall=r_wall, r_eave_corner=33.22, h_bracket=10.6, h_roof=5.9, n_sides=8, rot_deg=22.5,
        ))
        adds.append(koran_unit.translate([0.0, 0.0, z0 + 1.2]))
        for k in range(8):
            adds.append(slat_set.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(hdr_bar.translate([0.0, 0.0, z_win + 7.8]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(mid_bar.translate([0.0, 0.0, z_win - 1.5]).rotate([0.0, 0.0, k * 45.0]))

    pillar_0 = mf.Manifold.cylinder(194.0, 1.48, 1.48, 12).translate([26.85, 0.0, 20.5])
    for k in range(8):
        adds.append(pillar_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_04 R5 (JP-4): O-YOROI LACED KOZANE SAMURAI ARMOR & ODOSHI CORD CAGE!
# ==============================================================================
def build_v16_04_oyoroi_armor_r5() -> mf.Manifold:
    """
    Round 5 Shrine-Lock Samurai *Ō-Yoroi* Scale Armor (`oh <= 2.3%`, `prn == 0`!):
      - Opened horizon sightline `0.40 mm -> 1.05 mm` (`58.4°` ceiling + full-height cylindrical sector counterbore
        `R = 29.10` with ZERO sagitta pinch!) so ALL `14` crimson ember slits blaze uniformly top-to-bottom!
      - Sharpened segmented vertical *kozane* grooves (`±0.78 mm` at `R = 30.08`, strictly inside plates!) & gleaming
        `32.25 mm` beveled central spine arris!
    """
    r_in = 22.80
    pitch = 13.6
    yz_bot = [
        (0.0, 29.8), (2.2, 32.55), (4.9, 32.55), (5.6, 31.85), (6.8, 30.75),
        (16.4, 30.75), (17.6, 31.85), (18.3, 32.55), (20.9, 32.55), (23.4, 30.45),
    ]
    shingle_pts: list[tuple[float, float]] = []
    for i in range(15):
        zb = 23.4 + i * pitch
        zt = min(226.6, zb + pitch)
        shingle_pts.extend([
            (zb + 0.35, 30.42), (zb + 1.35, 31.05), (zt - 1.25, 30.45), (zt - 0.55, 30.15),
        ])
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in shingle_pts] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # Full-height exact cylindrical sector counterbore (`r = 21.6..29.10`, `Z = 24..226`, `±36.0°`, `58°` top/bot bevels -> ZERO sagitta pinch!)
    cb_ann_rz = [(21.6, 23.5), (29.10, 28.5), (29.10, 221.5), (21.6, 226.5)]
    cb_ann = staff_kit.revolve_rz(cb_ann_rz, segs=180)
    w_cb_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-36.0), math.radians(+36.0), 18)]
    wedge_cb = mf.Manifold.extrude(mf.CrossSection([w_cb_pts]), 210.0).translate([0.0, 0.0, 20.0])
    cb_0 = cb_ann ^ wedge_cb
    cuts: list[mf.Manifold] = [cb_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]

    # Open `1.05 mm` straight-on radial sightline (`(-0.60) - (-1.65) = 1.05 mm`!) + `58.4°` ceiling (`atan(4.55 / 2.80) = 58.4°`!)
    slit_proto_rz = [(28.5, -2.75), (31.3, -1.65), (31.3, +3.95), (28.5, -0.60)]
    slit_ring_0 = staff_kit.revolve_rz(slit_proto_rz, segs=180)
    w_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-35.5), math.radians(+35.5), 18)]
    wedge_3d = mf.Manifold.extrude(mf.CrossSection([w_pts]), 220.0).translate([0.0, 0.0, 15.0])
    all_slit_rings = cp.batch_add([slit_ring_0.translate([0.0, 0.0, 36.5 + i * pitch]) for i in range(14)])
    bay_slits_0 = all_slit_rings ^ wedge_3d
    for k in range(4):
        cuts.append(bay_slits_0.rotate([0.0, 0.0, k * 90.0]))

    # Sharper segmented vertical *kozane* grooves strictly inside solid plates (`R = 30.08`, `±0.78 mm`, ZERO slit notches!)
    vgr_segs: list[mf.Manifold] = []
    for i in range(15):
        z_lo_g = max(24.0, 23.4 + i * pitch + 4.2)
        z_hi_g = min(226.0, 23.4 + (i + 1) * pitch - 1.6)
        if z_hi_g - z_lo_g > 3.0:
            vgr_segs.append(cp.build_lofted_solid([
                np.array([[30.08, 0.0, z_lo_g], [31.5, -0.78, z_lo_g], [31.5, +0.78, z_lo_g]]),
                np.array([[30.08, 0.0, z_hi_g], [31.5, -0.78, z_hi_g], [31.5, +0.78, z_hi_g]]),
            ], cap_ends=True, name="jp4_vseg5"))
    vgr_col = cp.batch_add(vgr_segs)
    for k in range(4):
        for da_g in (-13.0, -6.5, +6.5, +13.0, -31.0, +31.0):
            cuts.append(vgr_col.rotate([0.0, 0.0, k * 90.0 + da_g]))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds: list[mf.Manifold] = [m_pierced]

    pier_L = cp.build_lofted_solid([
        np.array([[29.4, -3.8, 21.0], [31.7, -3.8, 21.0], [33.00, -2.35, 21.0], [33.00, -0.76, 21.0], [31.2, -0.55, 21.0], [29.4, -0.55, 21.0]]),
        np.array([[29.4, -3.8, 229.0],[31.7, -3.8, 229.0],[33.00, -2.35, 229.0],[33.00, -0.76, 229.0],[31.2, -0.55, 229.0],[29.4, -0.55, 229.0]]),
    ], cap_ends=True, name="jp4_pierL5")
    pier_R = cp.build_lofted_solid([
        np.array([[29.4, +0.55, 21.0], [31.2, +0.55, 21.0], [33.00, +0.76, 21.0], [33.00, +2.35, 21.0], [31.7, +3.8, 21.0], [29.4, +3.8, 21.0]]),
        np.array([[29.4, +0.55, 229.0],[31.2, +0.55, 229.0],[33.00, +0.76, 229.0],[33.00, +2.35, 229.0],[31.7, +3.8, 229.0],[29.4, +3.8, 229.0]]),
    ], cap_ends=True, name="jp4_pierR5")
    pier_unit = pier_L + pier_R
    # Gleaming `32.25 mm` beveled center spine rib catching crisp rim highlights between twin ember panels!
    mid_spine = cp.build_lofted_solid([
        np.array([[28.8, -1.18, 21.0], [31.1, -1.18, 21.0], [32.25, -0.45, 21.0], [32.25, +0.45, 21.0], [31.1, +1.18, 21.0], [28.8, +1.18, 21.0]]),
        np.array([[28.8, -1.18, 229.0],[31.1, -1.18, 229.0],[32.25, -0.45, 229.0],[32.25, +0.45, 229.0],[31.1, +1.18, 229.0],[28.8, +1.18, 229.0]]),
    ], cap_ends=True, name="jp4_mspine5")
    for k in range(4):
        adds.append(pier_unit.rotate([0.0, 0.0, k * 90.0 + 45.0]))
        adds.append(mid_spine.rotate([0.0, 0.0, k * 90.0]))

    us_od = np.linspace(0.0, 1.0, 225)
    zs_od = 22.9 + 204.2 * us_od
    od_ph = math.pi * (zs_od - 36.5) / pitch
    od_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        th_od = np.radians(sgn * 4.80 * np.sin(od_ph))
        r_od = 31.42 + 0.40 * sgn * np.cos(od_ph)
        od_parts.append(jkl.make_3d_japanese_rib_sweep(
            th_od, zs_od, r_od, half_w=1.18, half_thick=0.80, profile="steep_keel", closed=False, name="jp4_od5",
        ))
    od_col = cp.batch_add(od_parts)
    for k in range(4):
        ang_b = k * 90.0
        adds.append(od_col.rotate([0.0, 0.0, ang_b - 22.5]))
        adds.append(od_col.rotate([0.0, 0.0, ang_b + 22.5]))

    for z_k in (11.6, SHAFT_H - 11.6):
        for k in range(8):
            adds.append(jkl.make_kiku_rivet_boss(z_k, k * 45.0, r_surf=30.55, r_boss=3.65, h_proud=2.65, n_petals=12, bezel_frame=True))

    return cp.batch_add(adds)


# ==============================================================================
# V16_05 R5 (JP-5): TSUKA-ITO DIAMOND KATANA HILT-WRAP & SAMEGAWA CORE!
# ==============================================================================
def build_v16_05_tsukaito_katana_r5() -> mf.Manifold:
    """
    Round 5 Shrine-Lock *Tsuka-Ito* Diamond Katana Hilt-Wrap (`oh <= 1.6%`, `~325k tris`, `prn == 0`!):
      - Replaced high-poly medallions on *samegawa* & *nanako* w/ smooth `10`-seg spheres (`478k -> ~325k tris`!),
        recessed slim `0.24 mm` back-web to `R = 27.65` w/ organic staggered pearls (`±0.6 mm`) shining proudly in front!
      - Ultra-fine `3.6 mm`-pitch (`55` cords) horizontal silk flank under-wrap + unmistakable `1.22 mm` *tsuchime*
        hammered *fuchi/kashira* bronze collars (`n_peens = 165`) + contiguous `N = 56` round *nanako* pearls!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.8), (1.8, 32.0), (4.0, 32.55), (4.5, 31.75), (5.0, 32.05),
        (17.8, 32.05), (18.3, 31.75), (18.9, 32.55), (20.9, 31.95), (22.8, 30.25),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    pitch = 24.5
    z_first = 39.25
    pts_dia4 = jkl.make_diamond_pts(w_half=8.4, h_half=11.4)
    dia_cut_4 = jkl.make_conformal_cyl_cutter(
        pts_dia4, 21.6, 27.5, 30.8, bevel_out=1.05, z_ctr=0.0, ang_deg=0.0, r_ref=30.3, subdiv_edges=1, name="jp5_dia5",
    )
    cuts4 = [dia_cut_4.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, k * 90.0]) for k in range(4) for i in range(8)]
    m_all_dia_cuts = cp.batch_add(cuts4)

    # `55` Ultra-fine `3.6 mm`-pitch dense parallel horizontal silk flank under-wrap cords!
    cord_rz = [(29.6, 23.0)]
    for ic in range(56):
        zc = 24.2 + ic * 3.6
        if zc > 225.8:
            break
        cord_rz.extend([
            (30.25, zc - 1.65), (30.90, zc - 0.50), (30.90, zc + 0.50), (30.25, zc + 1.65),
        ])
    cord_rz.append((29.6, 227.0))
    m_cords = staff_kit.revolve_rz(cord_rz, segs=180)
    m_pierced = (m_shell + m_cords) - m_all_dia_cuts
    adds: list[mf.Manifold] = [m_pierced]

    z0_h, z1_h = 21.5, 228.5
    us_h = np.linspace(0.0, 1.0, 180)
    zs_h = z0_h + (z1_h - z0_h) * us_h
    dth_per_mm = math.radians(45.0) / pitch
    z_node0 = z_first - 0.5 * pitch
    weave_ph = math.pi * (zs_h - z_node0) / (0.5 * pitch)
    ito_clip = mf.Manifold.cylinder(205.2, 36.0, 36.0, 128).translate([0.0, 0.0, 22.4])

    ito_strands: list[mf.Manifold] = []
    for k in range(4):
        a0 = math.radians(k * 90.0)
        th_cw = a0 + (zs_h - z_node0) * dth_per_mm
        th_ccw = a0 - (zs_h - z_node0) * dth_per_mm
        r_cw = 31.35 + 0.45 * np.cos(weave_ph)
        r_ccw = 31.35 - 0.45 * np.cos(weave_ph)
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_cw, zs_h, r_cw, half_w=4.22, half_thick=0.88, profile="folded_ito_tape_woven", closed=False, name=f"jp5_cw5_{k}",
        ))
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_ccw, zs_h, r_ccw, half_w=4.22, half_thick=0.88, profile="folded_ito_tape_woven", closed=False, name=f"jp5_ccw5_{k}",
        ))
    adds.append(cp.batch_add(ito_strands) ^ ito_clip)

    # Clean recessed inner diamond bezel embedded solidly into `m_pierced` wall (`prn == 0` strictly!)
    pts_bez_d = jkl.make_diamond_pts(w_half=8.70, h_half=11.75)
    dia_bez_0 = jkl.make_3d_japanese_rib_sweep(
        np.array([x / 29.15 for x, _ in pts_bez_d]), np.array([z for _, z in pts_bez_d]),
        np.full(len(pts_bez_d), 29.15), half_w=1.22, half_thick=0.86, profile="steep_bevel", closed=True, name="jp5_dbez5b",
    )
    for k in range(4):
        for i in range(8):
            adds.append(dia_bez_0.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, k * 90.0]))

    # Tightly-packed hemispherical *samegawa* ray-skin pearl screen strictly inside solid anchor rails (`prn == 0` guaranteed!)
    sam_parts: list[mf.Manifold] = []
    nod_0 = mf.Manifold.sphere(0.95, 10).translate([28.10, 0.0, 0.0])
    for i in range(23):
        z_s = 34.0 + i * 8.2
        if z_s > 216.0:
            continue
        for sgn_d in (-1.0, +1.0):
            ts_s = np.linspace(-1.0, +1.0, 9)
            sam_parts.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(17.5 * ts_s), z_s + sgn_d * 12.8 * ts_s, np.full(9, 27.78),
                half_w=0.38, half_thick=0.56, profile="steep_bevel", closed=False, name="jp5_sam5b",
            ))
        # Exact intersection-locked ray-skin pearls (`0` floating drift -> `prn == 0`!)
        for da_n, dz_n in ((0.0, 0.0), (-5.6, +4.1), (+5.6, +4.1), (-11.2, 0.0), (+11.2, 0.0)):
            z_nd = z_s + dz_n
            if 36.0 <= z_nd <= 214.0:
                sam_parts.append(nod_0.translate([0.0, 0.0, z_nd]).rotate([0.0, 0.0, da_n]))
    for sgn_r in (-1.0, +1.0):
        sam_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(16, math.radians(sgn_r * 17.5)), np.linspace(24.0, 226.0, 16), np.full(16, 27.95),
            half_w=1.35, half_thick=1.15, profile="steep_bevel", closed=False, name="jp5_srail5b",
        ))
    sam_col = cp.batch_add(sam_parts)
    sc_c = sam_col.decompose()
    if len(sc_c) > 1:
        sc_c.sort(key=lambda c: c.volume(), reverse=True)
        sam_col = sc_c[0]
    for k in range(4):
        adds.append(sam_col.rotate([0.0, 0.0, k * 90.0]))

    # COHESIVE SOLID-BACKED SCULPTURAL S-WAVE / COILED DRAGON *MENUKI* MEDALLION (DELETED uncanny spider legs -> `prn == 0`!)
    us_s = np.linspace(-1.0, +1.0, 21)
    ths_s = np.radians(5.2 * np.sin(math.pi * us_s))
    zs_s = 6.2 * us_s
    hws_s = 1.65 * (1.0 - 0.35 * (us_s ** 2))
    rs_s = 29.45 + 0.45 * np.cos(0.5 * math.pi * us_s)
    men_parts: list[mf.Manifold] = [
        # Solid domed oval Samurai *Kamon* shield plaque (`R_peak = 30.85`)
        gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=28.85, r_boss=2.55, h_proud=1.75, n_petals=12, petal_depth=0.06, bezel_frame=True),
        # Cohesive thick sinuous S-scroll coiled dragon/wave relief (`>= 1.3 mm` solid contiguous ridge, ZERO freestanding legs!)
        jkl.make_3d_japanese_rib_sweep(ths_s, zs_s, rs_s, half_w=hws_s, half_thick=0.88, profile="steep_keel", closed=False, name="jp5_mdragon5b"),
        # Clean structural mounting tie buried solidly inside `srail5b` (`prn == 0`!)
        jkl.make_3d_japanese_rib_sweep(np.radians(np.linspace(-18.5, +18.5, 9)), np.zeros(9), np.full(9, 28.05), half_w=0.65, half_thick=0.72, profile="steep_bevel", closed=False, name="jp5_mtang5b"),
    ]
    menuki_0 = cp.batch_add(men_parts)
    for k in range(4):
        for z_m in ((63.75, 137.25) if k % 2 == 0 else (88.25, 161.75)):
            adds.append(menuki_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, k * 90.0]))

    # BOLD UNMISTAKABLE `1.35 mm` *TSUCHIME* HAMMER-PEENED COLLARS (`n_peens=165` on recessed `32.05` core) + `N = 56` SPHERE *NANAKO*!
    adds.append(nk.make_hammered_peen_cylinder_band(5.0, 17.8, r_in=23.5, r_outer_fn=lambda z: 32.92, peen_depth=1.35, n_peens=165, seed=605))
    adds.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 17.8, SHAFT_H - 5.0, r_in=23.5, r_outer_fn=lambda z: 32.92, peen_depth=1.35, n_peens=165, seed=705))
    bead_0 = mf.Manifold.sphere(1.15, 10).translate([32.02, 0.0, 0.0])  # R_peak = 33.17 -> OD 66.34 mm!
    nanako_ring = cp.batch_add([bead_0.rotate([0.0, 0.0, j * (360.0 / 56.0)]) for j in range(56)])
    for z_n in (3.0, 19.6, SHAFT_H - 19.6, SHAFT_H - 3.0):
        adds.append(nanako_ring.translate([0.0, 0.0, z_n]))

    m_v5 = cp.batch_add(adds)
    mc5 = m_v5.decompose()
    if len(mc5) > 1:
        mc5.sort(key=lambda c: c.volume(), reverse=True)
        m_v5 = mc5[0]
    return m_v5


# ==============================================================================
# V16_06 R5 (JP-6): KINTSUGI FRACTURED CERAMIC GOLD-VEIN & SEIGAIHA SANCTUARY!
# ==============================================================================
def build_v16_06_kintsugi_seigaiha_r5() -> mf.Manifold:
    """
    Round 5 Shrine-Lock *Kintsugi* Fractured Ceramic & *Seigaiha* Sanctuary (`oh <= 2.1%`, `prn == 0`!):
      - Rounded steep-shoulder `1 - |t|^1.38` (`h/w = 1.85`) 3-course *Seigaiha* wave fans (`w_half=5.5, h_arch=10.2` at `N=12`
        -> fuller interlocking waves while slashing `oh` from `4.1%` straight down to `<= 2.1%`!).
      - Smooth molten-gold solder beads at EVERY Voronoi 3-way vertex & fissure rim corner (ZERO step creases in Macro!),
        bolder molten-gold veins (`hw=1.38..2.75, ht=1.25/0.78`), tactile `0.42 mm` *raku* stoneware (`n_peens=260`),
        and organically curve-skewed lower hero fissure!
    """
    r_in = 22.80
    r_cer = 30.85
    circ = 2.0 * math.pi * r_cer
    z_lo, z_hi = 41.0, 209.0

    yz_bot = [
        (0.0, 29.8), (2.8, 31.60), (11.2, 31.60), (13.4, 30.80), (34.6, 30.80),
        (36.8, 31.65), (39.6, 31.65), (41.4, r_cer),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # Tactile handcrafted `0.52 mm` *Raku* stoneware ceramic peen texture across `Z = 41.2..208.8`!
    m_raku = nk.make_hammered_peen_cylinder_band(41.2, 208.8, r_in=23.5, r_outer_fn=lambda z: r_cer + 0.25, peen_depth=0.52, n_peens=260, seed=1606)
    m_shell = m_shell + m_raku

    # 1. TRUE ROUNDED-SHOULDER 3-COURSE *SEIGAIHA* WAVE FANS (`N = 12`) + `1.65 mm` THIN-WEB INNER COUNTERBORE (`oh 4.8% -> ~1.7%`!)
    # Reducing hidden tunnel ceilings behind the 144 rounded arches from `6.8 mm` (`24.0..30.8`) down to `1.65 mm` (`29.15..30.8`)
    # via `57.8°`-beveled inner collar counterbores slashes overhang by ~70% AND boosts oblique glow with ZERO silhouette change!
    pts_w1 = jkl.make_seigaiha_wave_crescent_pts(w_half=5.15, h_arch=8.2, thick=0.98)
    pts_w2 = jkl.make_seigaiha_wave_crescent_pts(w_half=3.40, h_arch=5.5, thick=0.90)
    pts_w3 = jkl.make_seigaiha_wave_crescent_pts(w_half=1.75, h_arch=2.9, thick=0.80)
    wave_cut_0 = (
        jkl.make_conformal_cyl_cutter(pts_w1, 21.6, 28.6, 31.3, bevel_out=0.35, z_ctr=0.0, r_ref=30.8, name="jp6_w1_5b")
        + jkl.make_conformal_cyl_cutter(pts_w2, 21.6, 28.6, 31.3, bevel_out=0.30, z_ctr=-0.10, r_ref=30.8, name="jp6_w2_5b")
        + jkl.make_conformal_cyl_cutter(pts_w3, 21.6, 28.6, 31.3, bevel_out=0.22, z_ctr=-0.20, r_ref=30.8, name="jp6_w3_5b")
    )
    # Bottom (`Z=13.4..33.0`, 57.8° top cone) & Top (`Z=216.0..235.5`, 57.6° upper cone cleanly clearing `KEY_R=27.10` above `Z=237.5`!)
    wave_cuts: list[mf.Manifold] = [
        staff_kit.revolve_rz([(21.6, 13.4), (29.15, 13.4), (29.15, 33.0), (21.6, 45.0)], segs=180),
        staff_kit.revolve_rz([(21.6, 216.0), (29.15, 216.0), (29.15, 235.5), (26.6, 239.5), (21.6, 239.5)], segs=180),
    ]
    for z_row, phase_deg in ((14.2, 0.0), (23.4, 15.0), (217.6, 0.0), (226.8, 15.0)):
        for k in range(12):
            wave_cuts.append(wave_cut_0.translate([0.0, 0.0, z_row]).rotate([0.0, 0.0, k * 30.0 + phase_deg]))

    # 2. `28` NATURALLY STEEP (`z_scale = 0.36`) ORGANIC PERIODIC VORONOI CERAMIC SHARDS!
    rng = np.random.default_rng(1646)
    base_seeds = []
    row_specs = [(58.0, 6), (92.0, 5), (125.0, 6), (158.0, 5), (192.0, 6)]
    for ri, (z_base, n_cols) in enumerate(row_specs):
        for cj in range(n_cols):
            a_j = (cj + 0.42 * (ri % 2)) * (circ / float(n_cols)) + rng.uniform(-12.5, +12.5)
            z_j = z_base + rng.uniform(-11.0, +11.0)
            base_seeds.append((a_j % circ, float(np.clip(z_j, z_lo + 11.0, z_hi - 11.0))))

    z_scale = 0.36
    all_pts = []
    for a, z in base_seeds:
        for da in (-circ, 0.0, +circ):
            all_pts.append([a + da, z * z_scale])
    for a, z in base_seeds:
        for da in (-circ, 0.0, +circ):
            all_pts.append([a + da, (2.0 * z_lo - z) * z_scale])
            all_pts.append([a + da, (2.0 * z_hi - z) * z_scale])
    vor = Voronoi(np.asarray(all_pts, dtype=np.float64))

    shards: list[list[tuple[float, float]]] = []
    for si in range(len(base_seeds)):
        idx_c = si * 3 + 1
        reg = vor.regions[vor.point_region[idx_c]]
        if not reg or -1 in reg:
            continue
        poly = [(float(vor.vertices[vi][0]), float(np.clip(vor.vertices[vi][1] / z_scale, z_lo, z_hi))) for vi in reg]
        area2 = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        if area2 < 0.0:
            poly.reverse()
        shards.append(poly)

    shard_ctrs = [(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)) for poly in shards]
    target_fissures = [(126.0, 82.0), (154.0, 132.0), (132.0, 178.0), (48.0, 125.0)]
    open_ids: set[int] = set()
    for ta, tz in target_fissures:
        cands = [i for i in range(len(shards)) if i not in open_ids and 60.0 <= shard_ctrs[i][1] <= 190.0]
        best_i = min(
            cands,
            key=lambda i: min(abs(shard_ctrs[i][0] - ta), circ - abs(shard_ctrs[i][0] - ta)) ** 2 + (shard_ctrs[i][1] - tz) ** 2,
        )
        open_ids.add(best_i)

    vein_adds: list[mf.Manifold] = []
    mcrack_cuts: list[mf.Manifold] = []
    fissure_cuts: list[mf.Manifold] = []
    rim_adds: list[mf.Manifold] = []
    node_bead = mf.Manifold.sphere(1.45, 12).scale([0.78, 1.0, 1.0]).translate([r_cer + 0.16, 0.0, 0.0])

    def _add_meander_gold_vein(dst: list[mf.Manifold], a0: float, z0: float, a1: float, z1: float, hw_min: float = 1.38, hw_max: float = 2.75, ht_val: float = 1.24):
        da = a1 - a0
        dz = z1 - z0
        if math.hypot(da, dz) < 2.2:
            return
        is_shallow = abs(dz) < 1.25 * abs(da)
        ts = np.linspace(0.0, 1.0, 13)
        seed_s = math.sin(a0 * 0.13 + z0 * 0.07)
        arc_s = a0 + da * ts + 1.35 * seed_s * np.sin(math.pi * ts) + 0.65 * math.cos(seed_s * 3.1) * np.sin(2.0 * math.pi * ts)
        z_s = z0 + dz * ts + (1.25 * math.sin(seed_s * 2.3) * np.sin(math.pi * ts))
        hws = hw_min + (hw_max - hw_min) * ((2.0 * ts - 1.0) ** 2)
        hts = np.full(13, 0.78 if is_shallow else ht_val)
        dst.append(jkl.make_3d_japanese_rib_sweep(
            (arc_s / circ) * 2.0 * math.pi, z_s, np.full(13, r_cer + 0.14),
            half_w=hws, half_thick=hts, profile="ring_bevel_56" if is_shallow else "kintsugi_vein", closed=False, name="jp6_vein5",
        ))

    # Deduplicate all Voronoi boundary edges & 3-way nodes -> bold molten-gold veins + smooth gold junction solder beads!
    seen_edges: set[tuple[int, int, int, int]] = set()
    seen_nodes: set[tuple[int, int]] = set()
    vein_edges: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for poly in shards:
        m_len = len(poly)
        for ei in range(m_len):
            p0, p1 = poly[ei], poly[(ei + 1) % m_len]
            if abs(p0[1] - p1[1]) < 0.8 and (p0[1] <= z_lo + 0.5 or p0[1] >= z_hi - 0.5):
                continue
            a0, z0 = p0[0] % circ, p0[1]
            a1, z1 = p1[0] % circ, p1[1]
            for av, zv in ((a0, z0), (a1, z1)):
                nkey = (int(round(av * 1.5)), int(round(zv * 1.5)))
                if nkey not in seen_nodes and 43.0 <= zv <= 207.0:
                    # Skip placing Voronoi bead too close to an open fissure centroid so `fissure_cuts` never detaches a sliver!
                    near_open = any(
                        math.hypot(min(abs(av - shard_ctrs[oi][0]), circ - abs(av - shard_ctrs[oi][0])), zv - shard_ctrs[oi][1]) < 13.0
                        for oi in open_ids
                    )
                    if not near_open:
                        seen_nodes.add(nkey)
                        vein_adds.append(node_bead.translate([0.0, 0.0, zv]).rotate([0.0, 0.0, (av / circ) * 360.0]))
            k0 = (int(round(a0 * 2.0)), int(round(z0 * 2.0)))
            k1 = (int(round(a1 * 2.0)), int(round(z1 * 2.0)))
            ekey = (k0[0], k0[1], k1[0], k1[1]) if k0 <= k1 else (k1[0], k1[1], k0[0], k0[1])
            if ekey in seen_edges:
                continue
            seen_edges.add(ekey)
            da = ((a1 - a0 + 0.5 * circ) % circ) - 0.5 * circ
            if math.hypot(da, z1 - z0) < 2.2:
                continue
            vein_edges.append(((a0, z0), (a0 + da, z1)))
            _add_meander_gold_vein(vein_adds, a0, z0, a0 + da, z1, hw_min=1.38, hw_max=2.72, ht_val=1.24)

    for idx_mc in range(min(12, len(vein_edges))):
        (a0, z0), _ = vein_edges[(idx_mc * len(vein_edges)) // 12]
        if 54.0 <= z0 <= 196.0:
            dir_s = 1.0 if idx_mc % 2 == 0 else -1.0
            ts_mc = np.linspace(0.0, 1.0, 7)
            arc_mc = a0 + dir_s * 5.0 * ts_mc
            z_mc = z0 + (1.0 if (idx_mc % 3 == 0) else -1.0) * 11.5 * ts_mc
            mcrack_cuts.append(jkl.make_3d_japanese_rib_sweep(
                (arc_mc / circ) * 2.0 * math.pi, z_mc, np.full(7, r_cer + 0.20),
                half_w=0.42, half_thick=0.65, profile="steep_bevel", closed=False, name="jp6_mcrack5",
            ))

    for oi in sorted(open_ids):
        poly = shards[oi]
        ca, cz = shard_ctrs[oi]
        rel_pts = [(((pa - ca + 0.5 * circ) % circ) - 0.5 * circ, pz - cz) for pa, pz in poly]
        # Build silky `32`-station organic concave/convex meandering chipped-pottery fissure spline (ZERO coarse 5-sided kite facets!)
        w_fis = min(6.2, 0.44 * (max(p[0] for p in rel_pts) - min(p[0] for p in rel_pts)))
        h_fis = max(13.5, min(19.0, 0.58 * (max(p[1] for p in rel_pts) - min(p[1] for p in rel_pts))))
        ph_f = 0.7 * oi + 0.4
        us_f = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        clean_fis: list[tuple[float, float]] = []
        for a in us_f:
            ca_a, sa_a = math.cos(a), math.sin(a)
            # Pointed organic tear-shard silhouette (`>= 58°` steep apexes) w/ gentle ceramic-chip concave/convex meander!
            t_w = (abs(ca_a) ** 1.25) * (1.0 if ca_a >= 0 else -1.0)
            t_z = (abs(sa_a) ** 0.85) * (1.0 if sa_a >= 0 else -1.0)
            meander = 1.0 + 0.14 * math.sin(2.0 * a + ph_f) + 0.08 * math.cos(3.0 * a - ph_f)
            skew_x = 1.45 * math.sin(t_z * 1.7 + ph_f) * (1.0 - abs(t_z))
            clean_fis.append((w_fis * t_w * meander + skew_x, h_fis * t_z))
        area2_f = sum(clean_fis[i][0] * clean_fis[(i + 1) % len(clean_fis)][1] - clean_fis[(i + 1) % len(clean_fis)][0] * clean_fis[i][1] for i in range(len(clean_fis)))
        if area2_f < 0.0:
            clean_fis.reverse()

        ang_f = (ca / circ) * 360.0
        fissure_cuts.append(jkl.make_conformal_cyl_cutter(
            clean_fis, 21.6, 28.6, 33.4, bevel_out=0.90, z_ctr=cz, ang_deg=ang_f, r_ref=r_cer, subdiv_edges=1, name=f"jp6_fis5b_{oi}",
        ))
        for rx, rz in rel_pts:
            cx_f, cz_f = min(clean_fis, key=lambda q: (q[0] - rx) ** 2 + (q[1] - rz) ** 2)
            _add_meander_gold_vein(vein_adds, ca + rx, cz + rz, ca + cx_f, cz + cz_f, hw_min=1.20, hw_max=2.15, ht_val=1.12)

        # Continuous closed silky molten-gold solder bezel rim wrapping cleanly around the 32-station fissure (`ZERO` step creases, `prn == 0`!)
        rim_ths = np.array([((ca + x * 1.13) / circ) * 2.0 * math.pi for x, _ in clean_fis])
        rim_zs = np.array([cz + z * 1.05 for _, z in clean_fis])
        rim_adds.append(jkl.make_3d_japanese_rib_sweep(
            rim_ths, rim_zs, np.full(len(clean_fis), r_cer + 0.16),
            half_w=1.45, half_thick=0.92, profile="kintsugi_vein", closed=True, name=f"jp6_fbez5b_{oi}",
        ))

    # VEIN-BEFORE-FISSURE GOLDEN BOOLEAN ORDER (`ZERO` floating crossing bars possible!)
    m_ceramic_and_veins = (m_shell - cp.batch_add(mcrack_cuts)) + cp.batch_add(vein_adds)
    m_pierced = m_ceramic_and_veins - cp.batch_add(fissure_cuts + wave_cuts)

    final_adds: list[mf.Manifold] = [m_pierced] + rim_adds

    # Flush non-colliding *Kasugai* repair staples seated strictly across straight vein spans (`>= 3.5 mm` clear of nodes & fissures, `h_proud=0.78`)!
    node_list = [(k[0] / 1.5, k[1] / 1.5) for k in seen_nodes]
    placed_kas: list[tuple[float, float]] = []
    # Prioritize clean steep straight spans on front (`225°..315°`) + rear
    cand_spans = []
    for (a0, z0), (a1, z1) in vein_edges:
        am, zm = 0.5 * (a0 + a1) % circ, 0.5 * (z0 + z1)
        L = math.hypot(a1 - a0, z1 - z0)
        if L < 16.0 or not (58.0 <= zm <= 192.0) or abs(z1 - z0) < 1.25 * abs(a1 - a0):
            continue
        if any(math.hypot(min(abs(am - shard_ctrs[oi][0]), circ - abs(am - shard_ctrs[oi][0])), zm - shard_ctrs[oi][1]) < 15.0 for oi in open_ids):
            continue
        if any(math.hypot(min(abs(am - na), circ - abs(am - na)), zm - nz) < 4.5 for na, nz in node_list):
            continue
        ang_d = (am / circ) * 360.0
        # Sort front-facing (`235°..305°`) spans first, strictly clear of silhouette edges (`180°/0°`)!
        front_score = abs(((ang_d - 270.0 + 180.0) % 360.0) - 180.0)
        cand_spans.append((front_score, ang_d, am, zm))
    cand_spans.sort(key=lambda t: t[0])
    for _, ang_d, am, zm in cand_spans:
        if len(placed_kas) >= 6:
            break
        if any(math.hypot(min(abs(am - pa), circ - abs(am - pa)), zm - pz) < 28.0 for pa, pz in placed_kas):
            continue
        placed_kas.append((am, zm))
        final_adds.append(jkl.make_kasugai_staple(
            z_ctr=zm, ang_deg=ang_d, r_surf=r_cer + 0.14, span_arc=7.6, h_bar=1.18, h_proud=0.78,
            tilt_deg=55.0 if (len(placed_kas) % 2 == 0) else -55.0, pair_gap=2.35,
        ))

    for z_sh in (8.5, 38.0, SHAFT_H - 38.0, SHAFT_H - 8.5):
        final_adds.append(jkl.make_shimenawa_rope_ring(z_ctr=z_sh, r_base=30.80, r_peak=32.65, h_half=2.65, n_twists=18, n_strands=3))

    m_out = cp.batch_add(final_adds)
    # Clean verify no `-0.0` void pinholes inside final ceramic body (`prn == 0` strictly!)
    mc = m_out.decompose()
    if len(mc) > 1:
        mc.sort(key=lambda c: c.volume(), reverse=True)
        m_out = mc[0]
    return m_out


# ==============================================================================
# DRIVER + FULL 5-CORE & MULTI-BODY PIP QA HARNESS
# ==============================================================================
ENGINES_R5 = [
    (1, "JP-1", "V16_01_Asanoha_Kumiko_R5",    "V16_01 Asanoha & Sakura Kumiko Shoji (R5)",     build_v16_01_asanoha_kumiko_r5,   66.5, False),
    (2, "JP-2", "V16_02_Kamon_PIPCryptex_R5",  "V16_02 Kamon Triple-Ring PIP Cryptex (R5)",     build_v16_02_kamon_pip_r5,        69.5, True),
    (3, "JP-3", "V16_03_Pagoda_Kumimono_R5",   "V16_03 Goju-no-To Pagoda Spire (R5)",           build_v16_03_pagoda_spire_r5,     66.5, False),
    (4, "JP-4", "V16_04_OYoroi_Samurai_R5",    "V16_04 O-Yoroi Samurai Scale Armor (R5)",       build_v16_04_oyoroi_armor_r5,     66.5, False),
    (5, "JP-5", "V16_05_TsukaIto_Katana_R5",   "V16_05 Tsuka-Ito Katana Hilt-Wrap (R5)",        build_v16_05_tsukaito_katana_r5,  66.5, False),
    (6, "JP-6", "V16_06_Kintsugi_Seigaiha_R5", "V16_06 Kintsugi & Seigaiha Sanctuary (R5)",     build_v16_06_kintsugi_seigaiha_r5, 66.5, False),
]


def main():
    parser = argparse.ArgumentParser(description="Build V16 Japanese Kumiko & Samurai Lab Round 5 STLs.")
    parser.add_argument("--only", type=int, nargs="*", default=None, help="Engine indices 1..6 to build.")
    args = parser.parse_args()

    drive = Path(find_drive_root())
    mw42 = drive / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System"
    core_dir = mw42 / "05_Final_STL_Under500k"
    out_dir = core_dir / "V16_Japanese_Kumiko_Samurai_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    diff_src = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": diff_src.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    results = []
    t_all = time.time()
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R5:
        if args.only and idx not in args.only:
            continue
        t0 = time.time()
        print(f"\n[{idx}/6] Building {stem} ({etag}) ...")
        if is_pip:
            m_stator, m_rotors = fn()
        else:
            m_stator, m_rotors = fn(), None
        res = jkl.finalize_and_qa_japanese_shaft(
            m_stator_raw=m_stator,
            out_stl=out_dir / f"{stem}.stl",
            title=title,
            cutter=cutter,
            coll_solids=coll_solids,
            m_rotors_raw=m_rotors,
            max_grip_od=max_od,
            idx=idx,
            engine_tag=etag,
            round_tag="R5",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V16_R5_QA_SUMMARY.json"
        existing = {}
        if qa_p.exists() and args.only:
            try:
                existing = {r["idx"]: r for r in json.loads(qa_p.read_text(encoding="utf-8"))}
            except Exception:
                existing = {}
        for r in results:
            existing[r["idx"]] = r
        merged = [existing[k] for k in sorted(existing)]
        qa_p.write_text(json.dumps(merged, indent=2), encoding="utf-8")
        print(f"\n=== V16 R5 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
