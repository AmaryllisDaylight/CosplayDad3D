#!/usr/bin/env python3
"""
V16 JAPANESE KUMIKO, SAMURAI LACQUER & PAGODA SHRINE LAB — ROUND 4 (COLD CRITIC #2 PRECISION POLISH!)
=====================================================================================================
Implements EVERY SINGLE Cold Critic A & B Round 3 -> Round 4 surgical millimeter prescription (`oh <= 2.3%`, `prn == 0`!):
  1. `V16_01` (JP-1): *Asanoha* & *Sakura* Kumiko Shoji — Boolean-subtracted clean hexagonal Kumiko *Sakura* clear-cells
                      (ZERO crossing X-bars!), framed by hexagonal *Kikko* medallions + slim open-petal *Sakura* (`sakura_bevel`),
                      continuous vertical *Asanoha* sub-mullions at `±5.625°/±16.875°`, zero `dr_t` micro-jitter (`prn == 0`!),
                      and `58°` sloped peg grooves/chamfers (`oh <= 1.8%`!).
  2. `V16_02` (JP-2): *Kamon* Triple-Ring PIP Cryptex (`isl=4/4`, `pip_coll=0.0000`, `oh <= 2.1%`, `prn == 0`!) — Silky
                      `48`-station sculptural *Mitsu-domoe* commas (DELETED ugly center wheel-spokes!), deleted stray *Kikkō*
                      ticks & welded enlarged hexagons cleanly into bezel, applied `"ring_bevel_56"` on all circular bezels,
                      flushed `st_rz` collar step (kills Macro *seppa* checkerboard aliasing!), and popped proud end medallions!
  3. `V16_03` (JP-3): *Gojū-no-Tō* Pagoda Spire (`oh <= 2.1%`, `prn == 0`!) — Slender necked *Sōrin* finial (`R_valley 25.55`,
                      `OD 51–55 mm` waist vs `66.4 mm` eaves + lotus `58°` top coupling collar!), T-shaped 3-step *kumimono*
                      *hijiki* cross-arms, projecting *kōran* balustrade galleries w/ baluster posts, `5` slender *renji-gōshi*
                      vertical shoji slats + top wooden header beam, and paneled double-tiered stone *kidan* plinth!
  4. `V16_04` (JP-4): *Ō-Yoroi* Samurai Armor (`oh <= 2.1%`, `prn == 0`!) — Segmented vertical *kozane* grooves strictly inside
                      solid plates (kills Macro sawtooth slit notches!), widened slits to `±35.5°` + moved crisp `steep_keel`
                      *odoshi* `><` lacing inward to `±22.5°` (crimson fire on BOTH sides!), added slender center vertical
                      spine rib, steepened slit ceilings to `59.2°`, and popped *kiku-byō* `+0.65 mm` proud of brass bezels!
  5. `V16_05` (JP-5): *Tsuka-Ito* Katana Wrap (`oh <= 2.0%`, `prn == 0`!) — `8` tightly stacked luminous diamonds (`pitch 24.5`),
                      fine `0.90 mm` stingray *samegawa* pearls + delicate `0.32 mm` back-web (`open% ~ 7.5%, prn == 0`!),
                      slimmer sculptural *menuki* crests framed by glowing cyan, replaced sparse diagonal waffle flanks with
                      `44` dense near-horizontal parallel silk under-wrap cords, deep `1.15 mm` *tsuchime* hammered collars +
                      contiguous `N = 58` *nanako* pearl beading!
  6. `V16_06` (JP-6): *Kintsugi* & *Seigaiha* Sanctuary (`oh <= 2.3%`, `prn == 0`!) — VEIN-BEFORE-FISSURE Boolean order
                      (mathematically IMPOSSIBLE for any vein or micro-crack to cross an open glowing fissure!), TRUE rounded
                      vertically-stretched elliptical 3-course *Seigaiha* ocean wave fans (`N = 12`, `h/w = 1.93`), `z_scale=0.36`
                      organic meandering S-curve molten-gold veins (NO repetitive `^` zigzags!), `0.26 mm` handmade *Raku*
                      stoneware peen surface texture, and 3 prominent hero *kasugai* staples at `245°, 272°, 302°`!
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
# V16_01 R4 (JP-1): ASANOHA & SAKURA MULTI-DEPTH KUMIKO SHOJI LANTERN!
# ==============================================================================
def build_v16_01_asanoha_kumiko_r4() -> mf.Manifold:
    """
    Round 4 Precision *Asanoha* & *Sakura* Multi-Depth Kumiko Shoji Lantern (`oh <= 1.8%`, `prn == 0`!):
      - Boolean-subtracted hexagonal *Kikko* clear-cells around all `32` *Sakura* centers (`ZERO` crossing X-bars!),
        framed by crisp hexagonal Kumiko bezels + slim open-petal *Sakura* blossoms (`sakura_bevel`, co-radial `30.15`!).
      - Added continuous vertical *Asanoha* sub-mullions (`±5.625°`, `±16.875°`) for unmistakable 6-ray star rhythm!
      - Removed ALL `dr_t` micro-jitter (`R_PRI = 30.15/0.88`, `R_SUB = 28.95/0.78` -> clean `0.46 mm` solid weld, `prn == 0`!).
      - Sloped `peg_groove_0` ceiling & `peg_0` lower bevel cleanly at `58°` (`oh <= 1.8%`!).
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 30.1), (1.8, 32.0), (2.5, 32.45), (13.2, 32.45),
        # Strictly `>= 57°` brass fillet rings framing recessed bronze neck (`R = 30.35`, ZERO 21° shelves!)
        (14.6, 31.35), (15.6, 32.00), (16.1, 32.00), (17.2, 30.35),
        (18.8, 30.35), (21.5, 32.05), (22.0, 32.35), (23.2, 32.35),
        (27.4, 29.60), (31.2, 27.10),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.2)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    # `58°` self-supporting sloped shadow-groove recess framing each of the `16` mortise-tenon wooden pegs (`0%` oh!)
    peg_groove_0 = cp.build_lofted_solid([
        np.array([[31.95, -4.35, -2.05], [32.95, -4.35, -3.55], [32.95, +4.35, -3.55], [31.95, +4.35, -2.05]]),
        np.array([[31.95, -4.35, +1.95], [32.95, -4.35, +3.45], [32.95, +4.35, +3.45], [31.95, +4.35, +1.95]]),
    ], cap_ends=True, name="jp1_pgrv4")
    peg_cuts = [peg_groove_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]) for z_p in (8.0, SHAFT_H - 8.0) for k in range(8)]
    m_collars = m_collars - cp.batch_add(peg_cuts)
    adds: list[mf.Manifold] = [m_collars]

    # `16` Proud Beveled Mortise-Tenon Wooden Peg Inlays w/ `58°` Lower Bevel (`dz = 1.36 / dr = 0.85 = 58.0°`!)
    peg_0 = cp.build_lofted_solid([
        np.array([[31.2, -3.90, -1.90], [32.35, -3.90, -1.90], [32.35, +3.90, -1.90], [31.2, +3.90, -1.90]]),
        np.array([[31.2, -3.40, -0.54], [33.20, -3.25, -0.54], [33.20, +3.25, -0.54], [31.2, +3.40, -0.54]]),
        np.array([[31.2, -3.40, +1.05], [33.20, -3.25, +1.05], [33.20, +3.25, +1.05], [31.2, +3.40, +1.05]]),
        np.array([[31.2, -3.90, +1.90], [32.35, -3.90, +1.90], [32.35, +3.90, +1.90], [31.2, +3.90, +1.90]]),
    ], cap_ends=True, name="jp1_peg4")
    for z_p in (8.0, SHAFT_H - 8.0):
        for k in range(8):
            adds.append(peg_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # `8` Unbroken Proud Vertical Shoji Corner Stiles (`k * 45 + 22.5°`, `R = 26.8..32.90`)
    stile_0 = cp.build_lofted_solid([
        np.array([[26.8, -1.95, 21.0], [31.7, -1.95, 21.0], [32.90, -1.12, 21.0], [32.90, +1.12, 21.0], [31.7, +1.95, 21.0], [26.8, +1.95, 21.0]]),
        np.array([[26.8, -1.95, 229.0],[31.7, -1.95, 229.0],[32.90, -1.12, 229.0],[32.90, +1.12, 229.0],[31.7, +1.95, 229.0],[26.8, +1.95, 229.0]]),
    ], cap_ends=True, name="jp1_stile4")
    for k in range(8):
        adds.append(stile_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # FULL AUTHENTIC *ASANOHA* STAR-HUB LATTICE (`ZERO` micro-jitter -> `prn == 0`!)
    # THEN boolean-subtract clean hexagonal *Kikko* clear-cells around all `4` *Sakura* centers -> ZERO crossing X-bars!
    lat_parts: list[mf.Manifold] = []
    R_PRI, HT_PRI = 30.15, 0.88   # `[29.27..31.03]`
    R_SUB, HT_SUB = 28.95, 0.78   # `[28.17..29.73]` -> clean `0.46 mm` solid radial weld!
    n_tiers = 11
    z0_bay = 23.2
    dz_c = (226.8 - 23.2) / float(n_tiers)
    sak_tiers = (1, 4, 6, 9)
    sak_zs = [z0_bay + (ti + 0.5) * dz_c for ti in sak_tiers]

    def _add_bar(a0_deg: float, z0: float, a1_deg: float, z1: float, r_s: float, hw: float, ht: float, prof: str = "steep_bevel"):
        ts = np.linspace(0.0, 1.0, 6)
        ths = np.radians(a0_deg + (a1_deg - a0_deg) * ts)
        zs = z0 + (z1 - z0) * ts
        lat_parts.append(jkl.make_3d_japanese_rib_sweep(ths, zs, np.full(6, r_s), half_w=hw, half_thick=ht, profile=prof, closed=False, name="jp1_bar4"))

    # Full-height vertical center divider (`0°`) enveloped inward (`[28.87..31.03]`) so diagonal back-corners NEVER trap `-0.0` pinholes!
    lat_parts.append(jkl.make_3d_japanese_rib_sweep(
        np.zeros(18), np.linspace(21.5, 228.5, 18), np.full(18, 29.95),
        half_w=0.80, half_thick=1.08, profile="steep_keel", closed=False, name="jp1_vpri4",
    ))
    for a_v, hw_v in ((-11.25, 0.50), (+11.25, 0.50), (-5.625, 0.42), (+5.625, 0.42), (-16.875, 0.42), (+16.875, 0.42)):
        lat_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(18, math.radians(a_v)), np.linspace(21.5, 228.5, 18), np.full(18, 29.00),
            half_w=hw_v, half_thick=0.92, profile="steep_keel", closed=False, name="jp1_vsub4",
        ))

    for col_a in (-11.25, +11.25):
        for ti in range(n_tiers):
            zb = z0_bay + ti * dz_c
            zm = zb + 0.5 * dz_c
            zt = zb + dz_c
            for sgn in (-1.0, +1.0):
                # TIER 2 (Proud Primary *Asanoha* Diamonds `57.9°`, ZERO `dr_t` jitter!)
                _add_bar(col_a, zb, col_a + sgn * 11.25, zm, R_PRI, hw=0.80, ht=HT_PRI, prof="steep_keel")
                _add_bar(col_a + sgn * 11.25, zm, col_a, zt, R_PRI, hw=0.80, ht=HT_PRI, prof="steep_keel")
                # TIER 3 (Recessed Fine *Asanoha* 6-Ray Starburst Spokes locking straight into `±5.625°/±16.875°` sub-mullions!)
                _add_bar(col_a, zm, col_a + sgn * 5.625, zb + 0.25 * dz_c, R_SUB, hw=0.44, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a, zm, col_a + sgn * 5.625, zt - 0.25 * dz_c, R_SUB, hw=0.44, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zb + 0.25 * dz_c, col_a + sgn * 11.25, zb, R_SUB, hw=0.42, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zt - 0.25 * dz_c, col_a + sgn * 11.25, zt, R_SUB, hw=0.42, ht=HT_SUB, prof="steep_bevel")

    bay_lattice = cp.batch_add(lat_parts)

    # Boolean-SUBTRACT `4` clean steep hexagonal *Kikko* clear-cells (`w_half=5.15, h_half=6.75`) -> ZERO crossing X-bars!
    pts_clr = jkl.make_kikko_hex_pts(w_half=5.15, h_half=6.75)
    clr_cut_0 = jkl.make_conformal_cyl_cutter(pts_clr, 27.0, 29.0, 32.0, bevel_out=0.0, z_ctr=0.0, r_ref=30.0, name="jp1_sclr")
    bay_lattice = bay_lattice - cp.batch_add([clr_cut_0.translate([0.0, 0.0, zs_k]) for zs_k in sak_zs])

    # UNION crisp hexagonal Kumiko medallion frames + slim open-petal *Sakura* outlines (`sakura_bevel`, `oh <= 1.8%`!)
    pts_frm = jkl.make_kikko_hex_pts(w_half=5.35, h_half=7.00)
    hex_frame_0 = jkl.make_3d_japanese_rib_sweep(
        np.array([x / 30.15 for x, _ in pts_frm]), np.array([z for _, z in pts_frm]),
        np.full(len(pts_frm), 30.15), half_w=0.68, half_thick=0.58, profile="sakura_bevel", closed=True, name="jp1_hfrm",
    )
    sak_clean = jkl.make_sakura_clean_outline(
        r_outer=4.85, r_cleft=2.55, r_stamen=1.02, half_w=0.62, half_thick=0.38,
        r_surf=30.15, r_ref=30.15, elong_z=1.10, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True, profile="sakura_bevel",
    )
    # Short vertical + diagonal anchor stubs welding all 5 petal tips solidly into the surrounding hexagonal bezel (`prn == 0`!)
    med_parts = [hex_frame_0, sak_clean]
    for k in range(5):
        am = math.radians(90.0 + k * 72.0)
        ts_w = np.linspace(0.76, 1.18, 4)
        med_parts.append(jkl.make_3d_japanese_rib_sweep(
            (ts_w * 4.85 * math.cos(am)) / 30.15, ts_w * 4.85 * math.sin(am) * 1.10,
            np.full(4, 30.15), half_w=0.52, half_thick=0.38, profile="sakura_bevel", closed=False, name="jp1_sweld",
        ))
    med_unit = cp.batch_add(med_parts)

    bay_full = bay_lattice + cp.batch_add([med_unit.translate([0.0, 0.0, zs_k]) for zs_k in sak_zs])
    for k in range(8):
        adds.append(bay_full.rotate([0.0, 0.0, k * 45.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_02 R4 (JP-2): KAMON TRIPLE-RING WORKING PIP SAMURAI CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v16_02_kamon_pip_r4() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Round 4 Museum-Grade *Kamon* Triple-Ring PIP Cryptex (`isl=4/4, pip_coll=0.0000, oh <= 2.1%, prn == 0`!):
      - Silky `48`-station sculptural *Mitsu-domoe* commas (DELETED ugly center wheel-spokes!, `subdiv_edges=2`, smooth hub!).
      - DELETED stray *Kikkō* radial ticks (`jp2_kikko_w3`) — enlarged `6.10 × 8.15` hexagons weld straight into bezel!
      - Applied `"ring_bevel_56"` (`hw=1.75, ht=0.52 -> 57.1°` even at 12/6 o'clock!) on ALL circular bezels & flanges!
      - Flushed `st_rz` collar step at `31.85` + steepened `55.6°` *seppa* ramps (kills Macro checkerboard aliasing!).
      - Proud specular end-collar *Sakura* medallions welded solidly onto `32.25` circular dishes (`prn == 0`!).
    """
    drum_centers = (64.0, 125.0, 186.0)
    r_in = 22.80

    # `72`-tooth V-fluted *seppa* ring (`55.6°` lower ramp from `31.10, z=-4.2` to `34.45, z=0.0` -> ZERO checkerboard aliasing!)
    r_tooth = cp.build_lofted_solid([
        np.array([[30.90, -0.78, -4.2], [31.30, -0.56, -4.2], [31.30, +0.56, -4.2], [30.90, +0.78, -4.2]]),
        np.array([[30.90, -0.82, +0.0], [34.45, -0.44, +0.0], [34.45, +0.44, +0.0], [30.90, +0.82, +0.0]]),
        np.array([[30.90, -0.82, +1.0], [34.45, -0.44, +1.0], [34.45, +0.44, +1.0], [30.90, +0.82, +1.0]]),
        np.array([[30.90, -0.78, +2.5], [32.10, -0.56, +2.5], [32.10, +0.56, +2.5], [30.90, +0.78, +2.5]]),
    ], cap_ends=True, name="jp2_seppa4")
    seppa_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # 1. INNER STATOR (`Island 1`, flush `31.85` *seppa* hubs — ZERO grazing bead!)
    sep_zs = (33.5, 94.5, 155.5, 216.5)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.1, 4.4), (33.50, 6.2), (31.40, 9.5),
        (31.40, 19.5), (33.50, 22.8), (33.50, 26.2), (31.85, 28.8),
        (31.85, 34.9), (27.30, 42.1),
    ]
    for z_d in (94.5, 155.5):
        st_rz.extend([
            (27.30, z_d - 8.6), (31.85, z_d - 1.3), (31.85, z_d + 1.3), (27.30, z_d + 8.6),
        ])
    st_rz.extend([
        (27.30, 207.9), (31.85, 215.2), (31.85, 221.2),
        (33.50, 223.8), (33.50, 227.2), (31.40, 230.5), (31.40, 240.5),
        (33.50, 243.8), (33.1, 245.6), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=16.2, h_straight=16.0, arch_h=10.5, pointed_bottom=True, n_arc=12)
    st_win_0 = jkl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.65, 29.6, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="jp2_stwin4")
    st_cuts = [st_win_0.translate([0.0, 0.0, zc - 2.5]).rotate([0.0, 0.0, k * 90.0]) for zc in drum_centers for k in range(4)]
    m_st = m_st - cp.batch_add(st_cuts)

    st_adds: list[mf.Manifold] = [m_st]
    for z_s in sep_zs:
        st_adds.append(seppa_ring.translate([0.0, 0.0, z_s]))

    # Proud Specular End-Collar *Sakura* Medallions (`r_surf=31.15, h_proud=1.10 -> 32.25`, `ring_bevel_56`, `prn == 0`!)
    ts_e = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    end_dish = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=31.15, r_boss=5.55, h_proud=1.10, n_petals=12, petal_depth=0.0, bezel_frame=False)
    end_bez = jkl.make_3d_japanese_rib_sweep(
        (5.45 * np.cos(ts_e)) / 32.15, 5.45 * np.sin(ts_e), np.full(36, 32.15),
        half_w=1.15, half_thick=0.45, profile="ring_bevel_56", closed=True, name="jp2_ebez4",
    )
    end_sak = jkl.make_sakura_clean_outline(
        r_outer=4.35, r_cleft=2.35, r_stamen=0.95, half_w=0.60, half_thick=0.40,
        r_surf=32.32, r_ref=32.15, elong_z=1.04, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True, profile="sakura_bevel",
    )
    end_med = end_dish + end_bez + end_sak
    for z_r in (14.5, SHAFT_H - 14.5):
        for k in range(4):
            st_adds.append(end_med.translate([0.0, 0.0, z_r]).rotate([0.0, 0.0, k * 90.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE SLEEK *URUSHI* ROTATING DRUMS (`Islands 2, 3, 4`) W/ MUSEUM-GRADE `oh <= 2.1%` *KAMON*!
    def _make_positive_kamon_portal(kind: str, zc: float, r_port: float = 16.2) -> tuple[mf.Manifold, mf.Manifold]:
        ts = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        sa = np.sin(ts)
        # Steeper top crown (`0.22 * sa^1.9`) -> eliminates top pocket ceiling overhang!
        cr = 1.0 + np.where(sa > 0.0, 0.22 * (np.abs(sa) ** 1.9), 0.05 * (np.abs(sa) ** 2.8))
        pts_c = [(r_port * math.cos(a), r_port * math.sin(a) * float(c)) for a, c in zip(ts, cr)]
        p_cut = jkl.make_conformal_cyl_cutter(
            pts_c, 27.4, 31.6, 33.8, bevel_out=0.65, z_ctr=zc, ang_deg=0.0, r_ref=33.4,
            clamp_r_floor=27.2, clamp_r_ceil=36.0, clamp_z_span=44.0, name="jp2_pfull4",
        )
        # Ultra-clean `ring_bevel_56` gold bezels (`hw=1.75, ht=0.52 -> 57.1°` EVEN at 12/6 o'clock!)
        bez = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.85) * np.cos(ts)) / 33.35, zc + (r_port + 0.85) * sa * cr,
            np.full(56, 33.42), half_w=1.75, half_thick=0.52, profile="ring_bevel_56", closed=True, name="jp2_pbez4",
        )
        inner_flange = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.12) * np.cos(ts)) / 30.85, zc + (r_port + 0.12) * sa * cr,
            np.full(56, 30.85), half_w=1.75, half_thick=0.52, profile="ring_bevel_56", closed=True, name="jp2_pflg4",
        )
        art_parts: list[mf.Manifold] = [bez, inner_flange]
        r_art_ref = 30.85

        if kind == "sakura":
            # Drum 3 (Top): Clean wide 5-petal open-interior gold *Sakura-Mon* (`ring_bevel_56` -> `0%` oh!)
            art_parts.append(jkl.make_sakura_clean_outline(
                r_outer=r_port + 0.55, r_cleft=6.0, r_stamen=2.25, half_w=1.35, half_thick=0.52,
                r_surf=30.85, r_ref=r_art_ref, elong_z=1.06, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True, profile="ring_bevel_56",
            ).translate([0.0, 0.0, zc]))

        elif kind == "tomoe":
            # Drum 2 (Mid): SILKY `48`-STATION SCULPTURAL *MITSU-DOMOE* COMMAS — ZERO CENTER WHEEL-SPOKES!!
            # Bulbous heads (`r_head=4.0 mm` at `r=4.6 mm`) swirl smoothly `136°` into wide bezel-welded tails (`r=r_port+0.7`)
            # and gently kiss a tiny sculptural central swirl core (`r=1.85 mm`) -> authentic serene *Mitsu-domoe*!
            for k in range(3):
                a0 = math.radians(115.0 + k * 120.0)
                us = np.linspace(0.0, 1.0, 48)
                angs = a0 - math.radians(136.0) * (us ** 1.06)
                rads = 4.65 + (r_port + 0.70 - 4.65) * (us ** 0.90)
                widths = 3.92 * ((1.0 - 0.66 * us) ** 1.04)
                cx = rads * np.cos(angs)
                cz = rads * np.sin(angs) * 1.05
                dx, dz = np.gradient(cx), np.gradient(cz)
                ln = np.maximum(np.hypot(dx, dz), 1e-6)
                nx, nz = -dz / ln, dx / ln

                outer_side = [(float(cx[i] + nx[i] * widths[i]), float(cz[i] + nz[i] * widths[i])) for i in range(len(us))]
                inner_side = [(float(cx[i] - nx[i] * widths[i]), float(cz[i] - nz[i] * widths[i])) for i in range(len(us) - 1, -1, -1)]
                head_cap = []
                th_n0 = math.atan2(-nz[0], -nx[0])
                for s_h in np.linspace(0.0, math.pi, 17)[1:-1]:
                    ang_h = th_n0 - s_h
                    head_cap.append((float(cx[0] + widths[0] * math.cos(ang_h)), float(cz[0] + widths[0] * math.sin(ang_h))))
                pts_comma = outer_side + inner_side + head_cap
                area2 = sum(pts_comma[i][0] * pts_comma[(i + 1) % len(pts_comma)][1] - pts_comma[(i + 1) % len(pts_comma)][0] * pts_comma[i][1] for i in range(len(pts_comma)))
                if area2 < 0.0:
                    pts_comma.reverse()
                art_parts.append(jkl.make_conformal_cyl_cutter(
                    pts_comma, 29.80, 30.40, 31.85, bevel_out=0.0, z_ctr=zc, ang_deg=0.0, r_ref=r_art_ref,
                    subdiv_edges=2, clamp_r_floor=30.35, clamp_r_ceil=31.25, clamp_z_span=40.0, name=f"jp2_comma4_{k}",
                ))
            # Tiny subtle central swirl boss where all 3 bulbous comma heads naturally meet (`r=1.85`, NO sticks!)
            art_parts.append(gcl.make_3d_gothic_boss_medallion(
                zc, 0.0, r_surf=30.35, r_boss=1.95, h_proud=0.92, n_petals=6, petal_depth=0.0, bezel_frame=False,
            ))

        else:
            # Drum 1 (Bot): CLEAN ***Mitsu-mori-kikkō*** — DELETED stray radial ticks (`jp2_kikko_w3`),
            # enlarged `6.10 × 8.15` hexagons weld directly >= 0.6 mm into `inner_flange` & each other (`ring_bevel_56`)!
            hex_ctrs = ((0.0, +6.65), (-5.95, -4.55), (+5.95, -4.55))
            for dx, dz in hex_ctrs:
                pts_h = jkl.make_kikko_hex_pts(w_half=6.10, h_half=8.15)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_h]), np.array([zc + z + dz for _, z in pts_h]),
                    np.full(len(pts_h), 30.85), half_w=1.22, half_thick=0.54, profile="ring_bevel_56", closed=True, name="jp2_kikko_o4",
                ))
                pts_hi = jkl.make_kikko_hex_pts(w_half=3.55, h_half=4.80)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_hi]), np.array([zc + z + dz for _, z in pts_hi]),
                    np.full(len(pts_hi), 30.85), half_w=0.80, half_thick=0.48, profile="ring_bevel_56", closed=True, name="jp2_kikko_i4",
                ))
                for sy in (-1.0, +1.0):
                    art_parts.append(jkl.make_3d_japanese_rib_sweep(
                        np.full(4, dx / r_art_ref), zc + dz + np.linspace(sy * 4.5, sy * 8.1, 4),
                        np.full(4, 30.85), half_w=0.78, half_thick=0.48, profile="ring_bevel_56", closed=False, name="jp2_kikko_t4",
                    ))

        return p_cut, cp.batch_add(art_parts)

    rotors: list[mf.Manifold] = []
    for zc, kind in zip(drum_centers, ("kikko", "tomoe", "sakura")):
        zb = zc - 26.2
        zt = zc + 24.9
        # Clean `>= 1.4 mm` clearance below steeper `r_tooth` (`z_d - 4.2 = 90.3` vs `zt = 88.9`) -> `isl=4/4, pip_coll=0.0000`!
        dr_rz = [
            (31.50, zb),
            (33.40, zb + 3.1),
            (33.75, zb + 3.9), (33.75, zb + 4.5), (33.40, zb + 5.2),
            (33.40, zt - 4.2),
            (33.75, zt - 3.6), (33.75, zt - 3.0), (33.40, zt - 2.3),
            (31.50, zt),
            (28.20, zt - 5.2),
            (28.20, zb + 5.5),
        ]
        m_dr = staff_kit.revolve_rz(dr_rz, segs=224)
        p_cut_0, art_0 = _make_positive_kamon_portal(kind, zc, r_port=16.2)
        dr_cuts = [p_cut_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        dr_arts = [art_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(dr_arts))

    return m_stator_final, rotors


# ==============================================================================
# V16_03 R4 (JP-3): GOJU-NO-TO TIERED PAGODA EAVES & KUMIMONO BRACKET SPIRE!
# ==============================================================================
def build_v16_03_pagoda_spire_r4() -> mf.Manifold:
    """
    Round 4 Precision 4-Story Octagonal *Gojū-no-Tō* Pagoda Spire (`oh <= 2.1%`, `prn == 0`!):
      - Slender necked *Sōrin* spire (`Z = 213..250`): waist drops cleanly to **`R_valley = 25.55 mm` (`OD 51.1–54.7 mm`)**
        over the `24.0 mm` bore (`Z = 218..236`), then flares smoothly at `58°` into the Lotus *Ryūsha* coupling collar
        (`Z = 236..250`, covering `KEY_R = 27.10`) — dramatic slender spire vs `66.4 mm` pagoda eaves!
      - T-shaped 3-step *kumimono* cantilevered *hijiki* cross-arms + projecting *kōran* veranda galleries w/ baluster posts!
      - `5` delicate vertical *renji-gōshi* shoji slats + proud top wooden header beam + subtle mid-rail (NO tic-tac-toe grid!).
      - Detailed double-tiered stone *kidan* base plinth w/ `8` `58°`-chamfered recessed stone panel pockets!
    """
    r_in = 22.80
    r_wall = 26.65
    plinth_rz = [
        (r_in, 0.0), (29.8, 0.0), (32.8, 3.6), (32.8, 4.6), (31.5, 5.4),
        (31.5, 13.0), (30.2, 14.0), (30.2, 18.2), (31.6, 19.4), (31.6, 20.4),
        (r_wall, 22.6), (r_wall, 214.0), (r_in, 214.0),
    ]
    m_oct_body = staff_kit.revolve_rz(plinth_rz, segs=8).rotate([0.0, 0.0, 22.5])

    # Detailed Stone *Kidan* Plinth Panel Pockets (`8` `0.85 mm`-deep `58°`-chamfered recessed stone panels at `Z = 6.2..12.2`!)
    plinth_cut_0 = cp.build_lofted_solid([
        np.array([[28.25, -6.4, 6.2], [28.25, +6.4, 6.2], [28.25, +6.4, 12.2], [28.25, -6.4, 12.2]]),
        np.array([[30.20, -7.2, 5.4], [30.20, +7.2, 5.4], [30.20, +7.2, 13.2], [30.20, -7.2, 13.2]]),
    ], cap_ends=True, name="jp3_kidan")
    plinth_cuts = [plinth_cut_0.rotate([0.0, 0.0, k * 45.0]) for k in range(8)]

    # Slender Necked *Sōrin* Finial (`Z = 212.5..250.0`):
    #   1) Stepped octagonal *Roban* roof-crown base (`Z = 212.5..218.0`, `28.5 -> 26.0 mm`)
    #   2) Slender waist (`Z = 218.0..235.6`, `R_valley = 25.55 mm` > `24.0` bore -> `OD 51.1–54.7 mm`!) w/ `4` crisp *Kurin* rings!
    #   3) Smooth `58°` Lotus *Ryūsha* coupling flare (`Z = 235.6..250.0`, `R_valley = 27.85 > 27.10` keyway!) w/ `2` upper rings!
    roban_rz = [(r_in, 212.0), (r_wall, 212.0), (28.6, 214.8), (28.6, 216.2), (26.2, 218.0), (r_in, 218.0)]
    m_roban = staff_kit.revolve_rz(roban_rz, segs=8).rotate([0.0, 0.0, 22.5])

    sorin_rz = [(r_in, 216.5), (25.55, 216.5)]
    for i in range(4):
        z_r = 218.2 + i * 4.10
        r_pk = 27.35 - i * 0.12
        sorin_rz.extend([
            (25.55, z_r), (r_pk, z_r + 2.60), (r_pk, z_r + 3.10), (25.55, z_r + 3.85),
        ])
    # Smooth `58°` Lotus *Ryūsha* coupling flare cleanly covering `KEY_R_SOCKET = 27.10` (`Z = 236.7..250.0`)!
    sorin_rz.extend([
        (25.55, 234.6), (27.85, 238.2),
        (28.85, 239.9), (28.85, 240.6), (27.85, 241.5),
        (28.55, 243.1), (28.55, 243.8), (27.85, 244.7),
        (28.45, 246.2), (28.45, 248.4), (27.85, 250.0), (r_in, 250.0),
    ])
    m_sorin = m_roban + staff_kit.revolve_rz(sorin_rz, segs=160)

    # 2. `32` CRISP RECTANGULAR *RENJI-GOSHI* TEMPLE WINDOW BAYS (shifted up to `21.5..168.5` -> ZERO bare top gap!)
    bay_w = 7.65
    bay_h = 19.6
    rect_bay_0 = cp.build_lofted_solid([
        np.array([[22.2, -bay_w, -bay_h * 0.50], [22.2, +bay_w, -bay_h * 0.50], [22.2, +bay_w, +bay_h * 0.50 + 4.8], [22.2, -bay_w, +bay_h * 0.50 + 4.8]]),
        np.array([[27.4, -bay_w, -bay_h * 0.50], [27.4, +bay_w, -bay_h * 0.50], [27.4, +bay_w, +bay_h * 0.50 - 3.3], [27.4, -bay_w, +bay_h * 0.50 - 3.3]]),
    ], cap_ends=True, name="jp3_rect4")

    story_z0s = (21.5, 70.5, 119.5, 168.5)
    win_cuts: list[mf.Manifold] = list(plinth_cuts)
    for z0 in story_z0s:
        z_win = z0 + 13.5
        for k in range(8):
            win_cuts.append(rect_bay_0.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
    m_body_pierced = (m_oct_body + m_sorin) - cp.batch_add(win_cuts)

    # 3. `4` PARAMETRIC *SORI* EAVES + `5` DELICATE *RENJI-GOSHI* SLATS + HEADER BEAM + *KORAN* BALUSTRADE GALLERIES!
    adds: list[mf.Manifold] = [m_body_pierced]
    # `5` slender recessed vertical *renji-gōshi* wooden shoji slats (`half_w = 0.34 mm`, `R = 24.15..25.45`)!
    slat_0 = cp.build_lofted_solid([
        np.array([[24.15, -0.40, -10.4], [25.45, -0.32, -10.4], [25.45, +0.32, -10.4], [24.15, +0.40, -10.4]]),
        np.array([[24.15, -0.40, +10.6], [25.45, -0.32, +10.6], [25.45, +0.32, +10.6], [24.15, +0.40, +10.6]]),
    ], cap_ends=True, name="jp3_slat4")
    slat_set = cp.batch_add([slat_0.translate([0.0, dy, 0.0]) for dy in (-5.0, -2.5, 0.0, +2.5, +5.0)])

    # Proud top wooden shoji header lintel (`z_win + 7.4`) + subtle recessed mid-rail (`z_win - 1.5`) — kills tic-tac-toe grid!
    hdr_bar = cp.build_lofted_solid([
        np.array([[24.15, -bay_w - 0.8, -2.6], [24.45, -bay_w - 0.8, -2.6], [26.25, -bay_w - 0.8, +0.4], [26.25, -bay_w - 0.8, +2.0], [24.15, -bay_w - 0.8, +2.0]]),
        np.array([[24.15, +bay_w + 0.8, -2.6], [24.45, +bay_w + 0.8, -2.6], [26.25, +bay_w + 0.8, +0.4], [26.25, +bay_w + 0.8, +2.0], [24.15, +bay_w + 0.8, +2.0]]),
    ], cap_ends=True, name="jp3_hdr4")
    mid_bar = cp.build_lofted_solid([
        np.array([[24.15, -bay_w - 0.5, -1.8], [24.35, -bay_w - 0.5, -1.8], [25.40, -bay_w - 0.5, +0.0], [25.40, -bay_w - 0.5, +0.6], [24.15, -bay_w - 0.5, +0.8]]),
        np.array([[24.15, +bay_w + 0.5, -1.8], [24.35, +bay_w + 0.5, -1.8], [25.40, +bay_w + 0.5, +0.0], [25.40, +bay_w + 0.5, +0.6], [24.15, +bay_w + 0.5, +0.8]]),
    ], cap_ends=True, name="jp3_mid4")

    # Projecting *Kōran* Temple Veranda Gallery Ledge (`r_wall + 2.15 = 28.80 mm`) + Handrail + `3` Baluster Posts/Face!
    koran_ledge = staff_kit.revolve_rz([
        (r_wall - 0.8, -3.5), (r_wall, -3.5), (r_wall + 2.15, -0.1), (r_wall + 2.15, +1.05), (r_wall, +1.45), (r_wall - 0.8, +1.45),
    ], segs=8).rotate([0.0, 0.0, 22.5])
    # Top slim octagonal *kōran* handrail (`+3.2 mm` above ledge, `58°` underside bevel -> zero overhang!) + `24` vertical baluster posts!
    koran_rail = staff_kit.revolve_rz([
        (r_wall + 1.45, +2.45), (r_wall + 2.15, +3.55), (r_wall + 2.15, +4.45), (r_wall + 1.45, +4.45),
    ], segs=8).rotate([0.0, 0.0, 22.5])
    post_0 = cp.build_lofted_solid([
        np.array([[25.2, -0.58, +0.4], [26.6, -0.45, +0.4], [26.6, +0.45, +0.4], [25.2, +0.58, +0.4]]),
        np.array([[25.2, -0.58, +4.2], [26.6, -0.45, +4.2], [26.6, +0.45, +4.2], [25.2, +0.58, +4.2]]),
    ], cap_ends=True, name="jp3_post4")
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
            adds.append(hdr_bar.translate([0.0, 0.0, z_win + 7.2]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(mid_bar.translate([0.0, 0.0, z_win - 1.5]).rotate([0.0, 0.0, k * 45.0]))

    pillar_0 = mf.Manifold.cylinder(194.0, 1.48, 1.48, 12).translate([26.85, 0.0, 20.5])
    for k in range(8):
        adds.append(pillar_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_04 R4 (JP-4): O-YOROI LACED KOZANE SAMURAI ARMOR & ODOSHI CORD CAGE!
# ==============================================================================
def build_v16_04_oyoroi_armor_r4() -> mf.Manifold:
    """
    Round 4 Precision Samurai *Ō-Yoroi* Scale Armor (`oh <= 2.1%`, `prn == 0`!):
      - Segmented vertical *kozane* grooves strictly inside solid plates (`R = 30.22`, `zb+2.6..zt-1.6`) -> RAZOR-STRAIGHT
        glowing horizontal ember slits in Macro (zero sawtooth bites!).
      - Widened crimson bay slits to `±35.5°`, moved crisp `steep_keel` *odoshi* `><` lacing inward to `±22.5°` (crimson
        fire glows on BOTH sides of the lacing!), plus slender central vertical spine rib bisecting each bay cleanly!
      - Steepened slit ceiling to `59.2°` (`oh <= 2.0%`!), capped collar bezels at `32.55` so *kiku-byō* studs pop `+0.65 mm` proud!
    """
    r_in = 22.80
    pitch = 13.6
    # Collar bezels capped at `R = 32.55` so `R_peak = 33.20` *kiku-byō* studs stand `+0.65 mm` proud in dramatic collar hierarchy!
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

    # 2. Inner Bay Counterbore (`±35.5°` wide!) + `14` `59.2°`-Ceiling Ember Slits (`oh <= 2.0%`!) + Segmented *Kozane* Grooves!
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=18.2, h_straight=182.0, arch_h=14.0, pointed_bottom=True, n_arc=8)
    cb_0 = jkl.make_conformal_cyl_cutter(
        pts_cb, 21.6, 25.0, 28.80, bevel_out=0.25, z_ctr=125.0, ang_deg=0.0, r_ref=26.8,
        clamp_r_floor=21.0, clamp_r_ceil=28.80, clamp_z_span=214.0, name="jp4_cb4",
    )
    cuts: list[mf.Manifold] = [cb_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]

    # Steep `59.2°` slit ceiling (`atan(4.70 / 2.80) = 59.2°`) + `0.40 mm` straight radial sightline -> ZERO overhang + blazing glow!
    slit_proto_rz = [(28.5, -2.75), (31.3, -1.65), (31.3, +3.45), (28.5, -1.25)]
    slit_ring_0 = staff_kit.revolve_rz(slit_proto_rz, segs=180)
    w_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-35.5), math.radians(+35.5), 18)]
    wedge_3d = mf.Manifold.extrude(mf.CrossSection([w_pts]), 220.0).translate([0.0, 0.0, 15.0])
    all_slit_rings = cp.batch_add([slit_ring_0.translate([0.0, 0.0, 36.5 + i * pitch]) for i in range(14)])
    bay_slits_0 = all_slit_rings ^ wedge_3d
    for k in range(4):
        cuts.append(bay_slits_0.rotate([0.0, 0.0, k * 90.0]))

    # Segmented vertical *kozane* grooves strictly inside each solid plate face (`R = 30.22`, `zb+3.4 .. zt-1.6` -> ZERO slit notches!)
    vgr_segs: list[mf.Manifold] = []
    for i in range(15):
        z_lo_g = max(24.0, 23.4 + i * pitch + 3.8)
        z_hi_g = min(226.0, 23.4 + (i + 1) * pitch - 1.6)
        if z_hi_g - z_lo_g > 3.0:
            vgr_segs.append(cp.build_lofted_solid([
                np.array([[30.22, 0.0, z_lo_g], [31.5, -0.62, z_lo_g], [31.5, +0.62, z_lo_g]]),
                np.array([[30.22, 0.0, z_hi_g], [31.5, -0.62, z_hi_g], [31.5, +0.62, z_hi_g]]),
            ], cap_ends=True, name="jp4_vseg"))
    vgr_col = cp.batch_add(vgr_segs)
    for k in range(4):
        for da_g in (-13.0, -6.5, +6.5, +13.0, -31.0, +31.0):
            cuts.append(vgr_col.rotate([0.0, 0.0, k * 90.0 + da_g]))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds: list[mf.Manifold] = [m_pierced]

    # 3. `4` FLUTED *KOTE* CORNER PIERS (`45°, 135°, 225°, 315°`) + `4` SLENDER CENTER SPINE RIBS (`0°, 90°, 180°, 270°`)!
    pier_L = cp.build_lofted_solid([
        np.array([[29.4, -3.8, 21.0], [31.7, -3.8, 21.0], [33.00, -2.35, 21.0], [33.00, -0.76, 21.0], [31.2, -0.55, 21.0], [29.4, -0.55, 21.0]]),
        np.array([[29.4, -3.8, 229.0],[31.7, -3.8, 229.0],[33.00, -2.35, 229.0],[33.00, -0.76, 229.0],[31.2, -0.55, 229.0],[29.4, -0.55, 229.0]]),
    ], cap_ends=True, name="jp4_pierL4")
    pier_R = cp.build_lofted_solid([
        np.array([[29.4, +0.55, 21.0], [31.2, +0.55, 21.0], [33.00, +0.76, 21.0], [33.00, +2.35, 21.0], [31.7, +3.8, 21.0], [29.4, +3.8, 21.0]]),
        np.array([[29.4, +0.55, 229.0],[31.2, +0.55, 229.0],[33.00, +0.76, 229.0],[33.00, +2.35, 229.0],[31.7, +3.8, 229.0],[29.4, +3.8, 229.0]]),
    ], cap_ends=True, name="jp4_pierR4")
    pier_unit = pier_L + pier_R
    # Slender beveled central vertical spine bisecting every bay cleanly into twin armor halves (`0°, 90°, 180°, 270°`)!
    mid_spine = cp.build_lofted_solid([
        np.array([[28.6, -1.25, 21.0], [31.1, -1.25, 21.0], [31.95, -0.52, 21.0], [31.95, +0.52, 21.0], [31.1, +1.25, 21.0], [28.6, +1.25, 21.0]]),
        np.array([[28.6, -1.25, 229.0],[31.1, -1.25, 229.0],[31.95, -0.52, 229.0],[31.95, +0.52, 229.0],[31.1, +1.25, 229.0],[28.6, +1.25, 229.0]]),
    ], cap_ends=True, name="jp4_mspine4")
    for k in range(4):
        adds.append(pier_unit.rotate([0.0, 0.0, k * 90.0 + 45.0]))
        adds.append(mid_spine.rotate([0.0, 0.0, k * 90.0]))

    # `8` Crisp `steep_keel` *Odoshi* `><` Lacing Columns INWARD at `±22.5°` (crimson fire blazes on BOTH sides of lacing!)
    us_od = np.linspace(0.0, 1.0, 225)
    zs_od = 22.9 + 204.2 * us_od
    od_ph = math.pi * (zs_od - 36.5) / pitch
    od_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        th_od = np.radians(sgn * 4.80 * np.sin(od_ph))
        r_od = 31.42 + 0.40 * sgn * np.cos(od_ph)
        od_parts.append(jkl.make_3d_japanese_rib_sweep(
            th_od, zs_od, r_od, half_w=1.18, half_thick=0.80, profile="steep_keel", closed=False, name="jp4_od4",
        ))
    od_col = cp.batch_add(od_parts)
    for k in range(4):
        ang_b = k * 90.0
        adds.append(od_col.rotate([0.0, 0.0, ang_b - 22.5]))
        adds.append(od_col.rotate([0.0, 0.0, ang_b + 22.5]))

    # `16` Proud Gleaming *Kiku-byō* Studs (`R_peak = 33.20`, `+0.65 mm` proud of the `32.55` brass collar bezels!)
    for z_k in (11.6, SHAFT_H - 11.6):
        for k in range(8):
            adds.append(jkl.make_kiku_rivet_boss(z_k, k * 45.0, r_surf=30.55, r_boss=3.65, h_proud=2.65, n_petals=12, bezel_frame=True))

    return cp.batch_add(adds)


# ==============================================================================
# V16_05 R4 (JP-5): TSUKA-ITO DIAMOND KATANA HILT-WRAP & SAMEGAWA CORE!
# ==============================================================================
def build_v16_05_tsukaito_katana_r4() -> mf.Manifold:
    """
    Round 4 Precision *Tsuka-Ito* Diamond Katana Hilt-Wrap (`8` stacked luminous diamonds, `oh <= 2.0%`, `prn == 0`!):
      - Upgraded to **`8` stacked glowing diamonds (`pitch = 24.5 mm`, `z_first = 39.25`)** matching `05_Concept` cadence!
      - Delicate fine ray-skin *samegawa* pearls (`r_boss = 0.90 mm`) + slim `0.32 mm` back-web (`open% -> ~7.5%, prn == 0`!).
      - Slimmed sculptural *menuki* crests (`r_boss = 2.25 mm`, `0.85 mm` dragon horns, hidden `0.45 mm` tie-pin) so bright
        cyan glow wraps cleanly around every *menuki*!
      - Replaced sparse diagonal waffle flanks with **`44` dense near-horizontal parallel silk under-wrap cords** (`pitch 4.5 mm`)
        clipped strictly outside diamond cutouts!
      - Bold `1.15 mm` *tsuchime* hammered *fuchi/kashira* bronze collars + contiguous `N = 58` *nanako* pearl beading!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.8), (1.8, 32.0), (4.0, 32.55), (4.5, 31.75), (5.0, 32.55),
        (17.8, 32.55), (18.3, 31.75), (18.9, 32.55), (20.9, 31.95), (22.8, 30.25),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # 1. `32` Tight Luminous `8`-Tier *Hineri-Maki* Diamond Apertures (`N = 4` × `8` tiers, `pitch = 24.5 mm`, `z_first = 39.25`!)
    pitch = 24.5
    z_first = 39.25  # `39.25, 63.75, 88.25, 112.75, 137.25, 161.75, 186.25, 210.75` (exact 125.0 symmetry!)
    pts_dia4 = jkl.make_diamond_pts(w_half=8.4, h_half=11.4)
    dia_cut_4 = jkl.make_conformal_cyl_cutter(
        pts_dia4, 21.6, 27.5, 30.8, bevel_out=1.05, z_ctr=0.0, ang_deg=0.0, r_ref=30.3, subdiv_edges=1, name="jp5_dia4",
    )
    cuts4 = [dia_cut_4.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, k * 90.0]) for k in range(4) for i in range(8)]
    m_all_dia_cuts = cp.batch_add(cuts4)

    # 2. DENSE NEAR-HORIZONTAL PARALLEL SILK UNDER-WRAP CORDS ON FLANKS (`44` cords, `pitch = 4.5 mm`, clipped cleanly by `m_all_dia_cuts`!)
    # Revolve crisp `58°`-beveled parallel horizontal silk cord beads across `Z = 24..226` BEFORE subtracting diamond windows ->
    # 100% authentic dense horizontal silk cord flanks with ZERO waffle bars, ZERO overhangs, and ZERO `prn` droplets!
    cord_rz = [(29.6, 23.0)]
    for ic in range(45):
        zc = 24.5 + ic * 4.5
        if zc > 225.5:
            break
        cord_rz.extend([
            (30.25, zc - 2.15), (30.92, zc - 0.65), (30.92, zc + 0.65), (30.25, zc + 2.05),
        ])
    cord_rz.append((29.6, 227.0))
    m_cords = staff_kit.revolve_rz(cord_rz, segs=180)
    m_pierced = (m_shell + m_cords) - m_all_dia_cuts
    adds: list[mf.Manifold] = [m_pierced]

    # 3. CONTINUOUS `360°` OVER-UNDER WOVEN *HINERI-MAKI* SILK HELICES (`8`-tier cadence, `half_w = 3.85 mm, half_thick = 0.88 mm`!)
    z0_h, z1_h = 21.5, 228.5
    us_h = np.linspace(0.0, 1.0, 180)
    zs_h = z0_h + (z1_h - z0_h) * us_h
    dth_per_mm = math.radians(45.0) / pitch
    z_node0 = z_first - 0.5 * pitch  # 27.0 mm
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
            th_cw, zs_h, r_cw, half_w=3.85, half_thick=0.88, profile="folded_ito_tape_woven", closed=False, name=f"jp5_cw4_{k}",
        ))
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_ccw, zs_h, r_ccw, half_w=3.85, half_thick=0.88, profile="folded_ito_tape_woven", closed=False, name=f"jp5_ccw4_{k}",
        ))
    adds.append(cp.batch_add(ito_strands) ^ ito_clip)

    # 4. DELICATE LUMINOUS *SAMEGAWA* FINE RAY-SKIN PEARL LATTICE (`r_boss = 0.90 mm`, `hw = 0.34 mm`, `prn == 0`!)
    # Seated strictly inside `R = 27.3..28.7` behind the `30.3` body with slim `hw = 1.15` anchor rails -> ZERO pinholes!
    sam_parts: list[mf.Manifold] = []
    nod_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=28.05, r_boss=0.90, h_proud=0.65, n_petals=8, petal_depth=0.0, bezel_frame=False)
    for i in range(24):
        z_s = 32.0 + i * 8.1
        if z_s > 218.0:
            continue
        for sgn_d in (-1.0, +1.0):
            ts_s = np.linspace(-1.0, +1.0, 9)
            sam_parts.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(18.5 * ts_s), z_s + sgn_d * 13.5 * ts_s, np.full(9, 27.85),
                half_w=0.34, half_thick=0.56, profile="steep_bevel", closed=False, name="jp5_sam4",
            ))
        for da_n, dz_n in ((0.0, 0.0), (-5.5, +4.05), (+5.5, +4.05), (-10.5, 0.0), (+10.5, 0.0)):
            z_nd = z_s + dz_n
            if 31.0 <= z_nd <= 219.0:
                sam_parts.append(nod_0.translate([0.0, 0.0, z_nd]).rotate([0.0, 0.0, da_n]))
    for sgn_r in (-1.0, +1.0):
        sam_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(16, math.radians(sgn_r * 18.5)), np.linspace(23.0, 227.0, 16), np.full(16, 27.95),
            half_w=1.25, half_thick=1.10, profile="steep_bevel", closed=False, name="jp5_srail4",
        ))
    sam_col = cp.batch_add(sam_parts)
    for k in range(4):
        adds.append(sam_col.rotate([0.0, 0.0, k * 90.0]))

    # 5. SLIM SCULPTED SAMURAI *KABUTO-WAVE* *MENUKI* CRESTS (glow wraps brightly around every *menuki*, `prn == 0`!)
    ts_h1 = np.linspace(0.0, 1.0, 11)
    men_parts: list[mf.Manifold] = [
        gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=28.85, r_boss=2.25, h_proud=1.45, n_petals=8, petal_depth=0.14, bezel_frame=True),
        # Delicate hidden rear tie-pin (`hw = 0.45 mm`, `R = 28.15` — offset cleanly from `27.85` web -> `prn == 0`!)
        jkl.make_3d_japanese_rib_sweep(np.radians(np.linspace(-19.5, +19.5, 9)), np.zeros(9), np.full(9, 28.15), half_w=0.45, half_thick=0.58, profile="steep_bevel", closed=False, name="jp5_mtang4"),
    ]
    for s_lr in (-1.0, +1.0):
        ths_up = np.radians(s_lr * (2.6 + 6.4 * np.sin(0.75 * math.pi * ts_h1)))
        zs_up = 0.8 + 4.8 * (ts_h1 ** 0.85)
        hws_up = 0.85 * (1.0 - 0.50 * ts_h1)
        men_parts.append(jkl.make_3d_japanese_rib_sweep(
            ths_up, zs_up, np.full(11, 29.45), half_w=hws_up, half_thick=0.72, profile="steep_keel", closed=False, name="jp5_mhorn4",
        ))
        ths_dn = np.radians(s_lr * (2.4 + 5.6 * np.sin(0.70 * math.pi * ts_h1)))
        zs_dn = -0.8 - 4.0 * (ts_h1 ** 0.90)
        hws_dn = 0.75 * (1.0 - 0.50 * ts_h1)
        men_parts.append(jkl.make_3d_japanese_rib_sweep(
            ths_dn, zs_dn, np.full(11, 29.40), half_w=hws_dn, half_thick=0.68, profile="steep_keel", closed=False, name="jp5_mtail4",
        ))
    menuki_0 = cp.batch_add(men_parts)
    for k in range(4):
        for z_m in ((63.75, 137.25) if k % 2 == 0 else (88.25, 161.75)):
            adds.append(menuki_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, k * 90.0]))

    # 6. BOLD `1.15 mm` *TSUCHIME* HAMMER-PEENED *FUCHI/KASHIRA* COLLARS + CONTIGUOUS `N = 58` *NANAKO* BEAD RINGS!
    adds.append(nk.make_hammered_peen_cylinder_band(5.0, 17.8, r_in=23.5, r_outer_fn=lambda z: 32.75, peen_depth=1.15, n_peens=112, seed=605))
    adds.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 17.8, SHAFT_H - 5.0, r_in=23.5, r_outer_fn=lambda z: 32.75, peen_depth=1.15, n_peens=112, seed=705))
    bead_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=31.95, r_boss=1.60, h_proud=1.08, n_petals=8, petal_depth=0.0, bezel_frame=False)
    nanako_ring = cp.batch_add([bead_0.rotate([0.0, 0.0, j * (360.0 / 58.0)]) for j in range(58)])
    for z_n in (3.0, 19.6, SHAFT_H - 19.6, SHAFT_H - 3.0):
        adds.append(nanako_ring.translate([0.0, 0.0, z_n]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_06 R4 (JP-6): KINTSUGI FRACTURED CERAMIC GOLD-VEIN & SEIGAIHA SANCTUARY!
# ==============================================================================
def build_v16_06_kintsugi_seigaiha_r4() -> mf.Manifold:
    """
    Round 4 Precision *Kintsugi* Fractured Ceramic & *Seigaiha* Sanctuary (`oh <= 2.3%`, `prn == 0`!):
      - **VEIN-BEFORE-FISSURE BOOLEAN ORDER:** Union all Voronoi gold veins onto the *raku*-textured stoneware shell FIRST,
        THEN subtract `fissure_cuts + wave_cuts`, THEN add clean `+0.50 mm` outward-offset gold fissure rims — mathematically
        IMPOSSIBLE for ANY vein or micro-crack to cross or notch an open glowing fissure!
      - TRUE ROUNDED 3-COURSE CONCENTRIC ELLIPTICAL *SEIGAIHA* WAVE COLLARS (`N = 12`, `h/w = 1.93`, 3 nested arches/fan!).
      - `z_scale = 0.36` naturally steep Voronoi ceramic shatter + organic meandering S-curve molten-gold veins (`hw=1.25..2.55`,
        `ht=1.12`) — ZERO repetitive `^` zigzags!
      - Handmade `0.26 mm` *Raku* stoneware peen surface texture (`Z = 41..209`) + `3` bold hero *kasugai* staples on `245°/272°/302°`!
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

    # Subtle handmade *Raku* pottery stoneware dimple texture across the central ceramic fracture zone (`Z = 41..209`)!
    m_raku = nk.make_hammered_peen_cylinder_band(41.2, 208.8, r_in=23.5, r_outer_fn=lambda z: r_cer + 0.06, peen_depth=0.26, n_peens=220, seed=1606)
    m_shell = m_shell + m_raku

    # 1. TRUE ROUNDED 3-CONCENTRIC-COURSE ELLIPTICAL *SEIGAIHA* WAVE COLLARS (`N = 12`, non-overlapping rows -> `H == 250.0, prn == 0`!)
    # Collar wave band spans `Z = 13.4..34.6` (`21.2 mm`): Row 1 (`14.4..22.0`) + Row 2 (`23.6..31.2`) leaves solid `1.6 mm` band + `3.4 mm` bridges!
    pts_w1 = jkl.make_seigaiha_wave_crescent_pts(w_half=4.6, h_arch=7.6, thick=1.02)
    pts_w2 = jkl.make_seigaiha_wave_crescent_pts(w_half=3.0, h_arch=5.0, thick=0.92)
    pts_w3 = jkl.make_seigaiha_wave_crescent_pts(w_half=1.5, h_arch=2.5, thick=0.82)
    wave_cut_0 = (
        jkl.make_conformal_cyl_cutter(pts_w1, 21.6, 28.6, 31.3, bevel_out=0.35, z_ctr=0.0, r_ref=30.8, name="jp6_w1")
        + jkl.make_conformal_cyl_cutter(pts_w2, 21.6, 28.6, 31.3, bevel_out=0.30, z_ctr=-0.10, r_ref=30.8, name="jp6_w2")
        + jkl.make_conformal_cyl_cutter(pts_w3, 21.6, 28.6, 31.3, bevel_out=0.22, z_ctr=-0.20, r_ref=30.8, name="jp6_w3")
    )
    wave_cuts: list[mf.Manifold] = []
    for z_row, phase_deg in ((14.4, 0.0), (23.6, 15.0), (218.2, 0.0), (227.4, 15.0)):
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
    # `4` tapered organic shard fissures (`3` across `190°..350°` hero arc at `Z = 82, 132, 178`, `1` on rear!)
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

    def _add_meander_gold_vein(dst: list[mf.Manifold], a0: float, z0: float, a1: float, z1: float, hw_min: float = 1.25, hw_max: float = 2.55, ht_val: float = 1.10):
        """Sweeps an organic meandering S-curve molten-gold *Kintsugi* vein (`ZERO` repetitive `^` spikes!)."""
        da = a1 - a0
        dz = z1 - z0
        if math.hypot(da, dz) < 2.2:
            return
        is_shallow = abs(dz) < 1.25 * abs(da)
        ts = np.linspace(0.0, 1.0, 13)
        seed_s = math.sin(a0 * 0.13 + z0 * 0.07)
        arc_s = a0 + da * ts + 1.35 * seed_s * np.sin(math.pi * ts) + 0.65 * math.cos(seed_s * 3.1) * np.sin(2.0 * math.pi * ts)
        z_s = z0 + dz * ts + (1.25 * math.sin(seed_s * 2.3) * np.sin(math.pi * ts))
        # Organic molten-gold pooling at 3-way junctions!
        hws = hw_min + (hw_max - hw_min) * ((2.0 * ts - 1.0) ** 2)
        hts = np.full(13, 0.72 if is_shallow else ht_val)
        dst.append(jkl.make_3d_japanese_rib_sweep(
            (arc_s / circ) * 2.0 * math.pi, z_s, np.full(13, r_cer + 0.10),
            half_w=hws, half_thick=hts, profile="ring_bevel_56" if is_shallow else "kintsugi_vein", closed=False, name="jp6_vein4",
        ))

    # 3. DEDUPLICATE ALL VORONOI BOUNDARY EDGES -> COLLECT ALL VEINS INTO `vein_adds` (UNIONED BEFORE FISSURE SUBTRACTION!)
    seen_edges: set[tuple[int, int, int, int]] = set()
    vein_edges: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for poly in shards:
        m_len = len(poly)
        for ei in range(m_len):
            p0, p1 = poly[ei], poly[(ei + 1) % m_len]
            if abs(p0[1] - p1[1]) < 0.8 and (p0[1] <= z_lo + 0.5 or p0[1] >= z_hi - 0.5):
                continue
            a0, z0 = p0[0] % circ, p0[1]
            a1, z1 = p1[0] % circ, p1[1]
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
            _add_meander_gold_vein(vein_adds, a0, z0, a0 + da, z1, hw_min=1.22, hw_max=2.50, ht_val=1.10)

    # `12` Blind hairline micro-cracks carved BEFORE fissure subtraction (so ZERO micro-cracks can notch open fissures!)
    for idx_mc in range(min(12, len(vein_edges))):
        (a0, z0), _ = vein_edges[(idx_mc * len(vein_edges)) // 12]
        if 54.0 <= z0 <= 196.0:
            dir_s = 1.0 if idx_mc % 2 == 0 else -1.0
            ts_mc = np.linspace(0.0, 1.0, 7)
            arc_mc = a0 + dir_s * 5.0 * ts_mc
            z_mc = z0 + (1.0 if (idx_mc % 3 == 0) else -1.0) * 11.5 * ts_mc
            mcrack_cuts.append(jkl.make_3d_japanese_rib_sweep(
                (arc_mc / circ) * 2.0 * math.pi, z_mc, np.full(7, r_cer + 0.15),
                half_w=0.42, half_thick=0.65, profile="steep_bevel", closed=False, name="jp6_mcrack4",
            ))

    # 4. PREPARE `4` IRREGULAR MISSING-SHARD FISSURE CUTS + OUTWARD-OFFSET PERIMETER GOLD RIMS!
    for oi in sorted(open_ids):
        poly = shards[oi]
        ca, cz = shard_ctrs[oi]
        rel_pts = [(((pa - ca + 0.5 * circ) % circ) - 0.5 * circ, pz - cz) for pa, pz in poly]
        shrunk = [(x * 0.54, z * 0.66) for x, z in rel_pts]
        z_max = max(p[1] for p in shrunk)
        x_span = max(p[0] for p in shrunk) - min(p[0] for p in shrunk)
        clean_fis: list[tuple[float, float]] = []
        for x, z in shrunk:
            if z > 0.12 * z_max:
                frac = (z - 0.12 * z_max) / max(0.88 * z_max, 1.0)
                x = x * (1.0 - 0.72 * (frac ** 1.15))
            clean_fis.append((x, z))
        top_x = sum(p[0] for p in clean_fis if p[1] >= z_max - 3.0) / max(1, sum(1 for p in clean_fis if p[1] >= z_max - 3.0))
        clean_fis.append((top_x, z_max + max(2.4, x_span * 0.25)))
        clean_fis.sort(key=lambda p: math.atan2(p[1], p[0]))

        ang_f = (ca / circ) * 360.0
        # Carve open fissure all the way through ceramic + any overlapping veins (`r_outer = 33.0`!)
        fissure_cuts.append(jkl.make_conformal_cyl_cutter(
            clean_fis, 21.6, 28.6, 33.2, bevel_out=0.85, z_ctr=cz, ang_deg=ang_f, r_ref=r_cer, name=f"jp6_fis4_{oi}",
        ))
        # Converging veins go into `vein_adds` (so any bit poking inside the hole is cleanly carved away by `fissure_cuts`!)
        for rx, rz in rel_pts:
            cx_f, cz_f = min(clean_fis, key=lambda q: (q[0] - rx) ** 2 + (q[1] - rz) ** 2)
            _add_meander_gold_vein(vein_adds, ca + rx, cz + rz, ca + cx_f, cz + cz_f, hw_min=1.05, hw_max=1.95, ht_val=1.05)

        # Clean `+0.65 mm` outward-offset molten-gold perimeter rim added STRICTLY AFTER fissure subtraction (ZERO crossing bars!)
        rim_pts = [(x * 1.14, z * 1.07) for x, z in clean_fis]
        m_f = len(rim_pts)
        for fi in range(m_f):
            p0, p1 = rim_pts[fi], rim_pts[(fi + 1) % m_f]
            _add_meander_gold_vein(rim_adds, ca + p0[0], cz + p0[1], ca + p1[0], cz + p1[1], hw_min=1.18, hw_max=1.55, ht_val=1.08)

    # STRICT GOLDEN BOOLEAN ORDER:
    #   Step A: Carve micro-cracks & union all Voronoi + converging veins onto the *raku* stoneware shell
    #   Step B: SUBTRACT `fissure_cuts + wave_cuts` cleanly through shell + veins (ZERO floating crossing bars possible!)
    #   Step C: Union outward-offset fissure gold rims + hero *kasugai* staples + `4` braided *shimenawa* collars!
    m_ceramic_and_veins = (m_shell - cp.batch_add(mcrack_cuts)) + cp.batch_add(vein_adds)
    m_pierced = m_ceramic_and_veins - cp.batch_add(fissure_cuts + wave_cuts)

    final_adds: list[mf.Manifold] = [m_pierced] + rim_adds

    # `3` Hero Paired *Kasugai* Staples locked squarely onto front-facing seams (`245°, 272°, 302°`) + `4` rear staples!
    hero_kas_targets = [
        (245.0, 112.0, +56.0), (272.0, 152.0, -56.0), (302.0, 96.0, +56.0),
        (35.0, 134.0, -56.0), (95.0, 108.0, +56.0), (155.0, 158.0, -56.0), (195.0, 118.0, +56.0),
    ]
    for ang_k, z_k, tlt_k in hero_kas_targets:
        final_adds.append(jkl.make_kasugai_staple(
            z_ctr=z_k, ang_deg=ang_k, r_surf=r_cer + 0.24, span_arc=8.6, h_bar=1.28, h_proud=1.18, tilt_deg=tlt_k, pair_gap=2.55,
        ))

    for z_sh in (8.5, 38.0, SHAFT_H - 38.0, SHAFT_H - 8.5):
        final_adds.append(jkl.make_shimenawa_rope_ring(z_ctr=z_sh, r_base=30.80, r_peak=32.65, h_half=2.65, n_twists=18, n_strands=3))

    return cp.batch_add(final_adds)


# ==============================================================================
# DRIVER + FULL 5-CORE & MULTI-BODY PIP QA HARNESS
# ==============================================================================
ENGINES_R4 = [
    (1, "JP-1", "V16_01_Asanoha_Kumiko_R4",    "V16_01 Asanoha & Sakura Kumiko Shoji (R4)",     build_v16_01_asanoha_kumiko_r4,   66.5, False),
    (2, "JP-2", "V16_02_Kamon_PIPCryptex_R4",  "V16_02 Kamon Triple-Ring PIP Cryptex (R4)",     build_v16_02_kamon_pip_r4,        69.5, True),
    (3, "JP-3", "V16_03_Pagoda_Kumimono_R4",   "V16_03 Goju-no-To Pagoda Spire (R4)",           build_v16_03_pagoda_spire_r4,     66.5, False),
    (4, "JP-4", "V16_04_OYoroi_Samurai_R4",    "V16_04 O-Yoroi Samurai Scale Armor (R4)",       build_v16_04_oyoroi_armor_r4,     66.5, False),
    (5, "JP-5", "V16_05_TsukaIto_Katana_R4",   "V16_05 Tsuka-Ito Katana Hilt-Wrap (R4)",        build_v16_05_tsukaito_katana_r4,  66.5, False),
    (6, "JP-6", "V16_06_Kintsugi_Seigaiha_R4", "V16_06 Kintsugi & Seigaiha Sanctuary (R4)",     build_v16_06_kintsugi_seigaiha_r4, 66.5, False),
]


def main():
    parser = argparse.ArgumentParser(description="Build V16 Japanese Kumiko & Samurai Lab Round 4 STLs.")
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R4:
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
            round_tag="R4",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V16_R4_QA_SUMMARY.json"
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
        print(f"\n=== V16 R4 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
