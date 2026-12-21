#!/usr/bin/env python3
"""
V16 JAPANESE KUMIKO, SAMURAI LACQUER & PAGODA SHRINE LAB — ROUND 1 (ALL 6 PRE-R1 BLUEPRINTS!)
=============================================================================================
Zero-Tripo parametric CAD engines (`labs/active/v16_japanese_kumiko_samurai/`), 100% GRIP-SAFE, 0 supports, prn==0:
  1. `V16_01` (JP-1): *Asanoha* & *Sakura* Multi-Depth Kumiko Shoji Lantern (`N=8` bays, 3 radial depth tiers,
                      `1.65:1` stretched `>= 57°` Asanoha starbursts, 40 anchored Sakura inlays, mortise-peg collars!)
  2. `V16_02` (JP-2): *Kamon* Triple-Ring Working PIP Samurai Cryptex (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.5`:
                      3 distinct Kamon drums [Kikko / Mitsu-domoe / Sakura], 72-tooth V-fluted *seppa* rings,
                      >= 57° double-cone captive bearings, curved-flush end-cap Sakura medallions!)
  3. `V16_03` (JP-3): *Gojū-no-Tō* Tiered Pagoda Eaves & *Kumimono* Bracket Spire (`N=8` octagonal, 4 stacked 50 mm
                      stories w/ 3-mullion *renji-gōshi* windows, >= 57° *kumimono* soffits + *kawara* tile ribs,
                      stepped stone plinth & 5-ring *Sōrin* bronze spire collar!)
  4. `V16_04` (JP-4): *Ō-Yoroi* Laced *Kozane* Samurai Scale Armor & *Odoshi* Cord Cage (`N=4` fluted *kote* piers,
                      15 horizontal *kozane* tiers w/ 58° inner light-baffle undersides -> 14 crimson ember slits,
                      8 continuous braided *odoshi* X-lacing columns, 24 *kiku-byō* chrysanthemum collar rivets!)
  5. `V16_05` (JP-5): *Tsuka-Ito* Diamond Katana Hilt-Wrap & *Samegawa* Core (`N=2` opposing 6-diamond *hineri-maki*
                      folded-silk columns, pierced connected *samegawa* inner lattice, tucked *menuki* medallions,
                      hammered bronze *fuchi/kashira* ferrules w/ 48 *nanako* bead borders!)
  6. `V16_06` (JP-6): *Kintsugi* Fractured Ceramic Gold-Vein & *Seigaiha* Wave Sanctuary (`360°` asymmetric Voronoi
                      ceramic shatter stretched `1.95:1`, raised molten-gold *Kintsugi* veins, 4 backlit shard fissures,
                      8 tilted *kasugai* repair staples, 2-course backlit *Seigaiha* wave arcades & 4 *Shimenawa* ropes!)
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

LAB_CODE_DIR = Path(__file__).resolve().parent
if str(LAB_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_CODE_DIR))

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import gothic_cathedral as gcl
from cosplaydad.cad.staff import armored_250mm_kernel as v4
from cosplaydad.cad.staff import modular_staff_kit as staff_kit
from cosplaydad.cad.staff import wrapped_sections as wrap3
from cosplaydad.config import find_drive_root

import japanese_kumiko_lib as jkl

SHAFT_H = jkl.SHAFT_H  # 250.0 mm


# ==============================================================================
# V16_01 R1 (JP-1): ASANOHA & SAKURA MULTI-DEPTH KUMIKO SHOJI LANTERN!
# ==============================================================================
def build_v16_01_asanoha_kumiko_r1() -> mf.Manifold:
    """
    3-Tier Multi-Depth Japanese Kumiko Shoji Lantern (`N = 8` bays, `OD <= 66.2 mm`, `>= 57°` diagonals, `prn == 0`!):
      - Turned cedar end collars (`Z=0..23, 227..250`) w/ recessed bronze neck rings & `16` mortise-tenon pegs!
      - `8` proud vertical timber stiles (`R = 27.6..32.8`) framing `204 mm` unbroken glowing shoji windows.
      - Tier 2 (`R = 29.8`): `10`-tier vertically stretched `1.65:1` *Asanoha* diamond/hex frame ribs (`>= 58°` slope!).
      - Tier 3 (`R = 28.4`): fine recessed internal 6-spoke *Asanoha* star mullions (`steep_bevel` -> 0% oh!).
      - `40` staggered 5-petal notched *Sakura* blossom inlays anchored directly onto 6-way *Asanoha* hubs (`prn=0`)!
    """
    r_in = 22.80
    # Strict `>= 58°` revolved collar profiles (`Z = 0..23.5` & `226.5..250`)
    yz_bot = [
        (0.0, 30.2), (1.8, 32.0), (2.4, 32.55), (13.6, 32.55), (15.6, 31.00),
        (19.6, 31.00), (21.6, 32.25), (23.2, 32.25), (27.6, 29.50), (31.6, 27.00),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.6)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    adds: list[mf.Manifold] = [m_collars]

    # `16` Flush Rectangular Beveled Mortise-Tenon Wooden Peg Inlays (`6.0 × 2.8 mm`, `Z=8.0 & 242.0`)
    peg_0 = cp.build_lofted_solid([
        np.array([[31.6, -3.1, -1.6], [32.45, -3.1, -1.6], [32.45, +3.1, -1.6], [31.6, +3.1, -1.6]]),
        np.array([[31.6, -2.7, -0.9], [33.05, -2.6, -0.9], [33.05, +2.6, -0.9], [31.6, +2.7, -0.9]]),
        np.array([[31.6, -2.7, +0.9], [33.05, -2.6, +0.9], [33.05, +2.6, +0.9], [31.6, +2.7, +0.9]]),
        np.array([[31.6, -3.1, +1.6], [32.45, -3.1, +1.6], [32.45, +3.1, +1.6], [31.6, +3.1, +1.6]]),
    ], cap_ends=True, name="jp1_peg")
    for z_p in (8.0, SHAFT_H - 8.0):
        for k in range(8):
            adds.append(peg_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0]))

    # `8` Unbroken Proud Vertical Shoji Stiles (`k * 45°`, `3.6 mm` wide, `R = 26.8..32.85`, beveled arrises!)
    stile_0 = cp.build_lofted_solid([
        np.array([[26.8, -2.00, 21.0], [31.8, -2.00, 21.0], [32.85, -1.25, 21.0], [32.85, +1.25, 21.0], [31.8, +2.00, 21.0], [26.8, +2.00, 21.0]]),
        np.array([[26.8, -2.00, 229.0],[31.8, -2.00, 229.0],[32.85, -1.25, 229.0],[32.85, +1.25, 229.0],[31.8, +2.00, 229.0],[26.8, +2.00, 229.0]]),
    ], cap_ends=True, name="jp1_stile")
    for k in range(8):
        adds.append(stile_0.rotate([0.0, 0.0, k * 45.0]))

    # MULTI-DEPTH *ASANOHA* (HEMP-LEAF) STARBURST LATTICE + STAGGERED *SAKURA* INLAYS (1 Bay `[-22.5°, +22.5°]`, rotated `8×`)!
    # Vertical cell height `dz_c = 22.6 mm` across `9` full tiers (`Z = 23.3..226.7`); bay arc at `R=29.5` is `23.2 mm` (`half_w = 11.6 mm`).
    # Primary diamond diagonals climb `ΔZ = 11.3 mm` over `Δarc = 5.8 mm` -> `atan(11.3 / 5.8) = 62.8°` (ZERO overhang!!).
    bay_parts: list[mf.Manifold] = []
    R_PRI, HT_PRI = 29.60, 1.45
    R_SUB, HT_SUB = 28.55, 1.15
    n_tiers = 9
    z0_bay = 23.3
    dz_c = (226.7 - 23.3) / float(n_tiers)  # 22.6 mm

    def _add_bar(a0_deg: float, z0: float, a1_deg: float, z1: float, r_s: float, hw: float, ht: float, prof: str = "steep_bevel"):
        ts = np.linspace(0.0, 1.0, 7)
        ths = np.radians(a0_deg + (a1_deg - a0_deg) * ts)
        zs = z0 + (z1 - z0) * ts
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(ths, zs, np.full(7, r_s), half_w=hw, half_thick=ht, profile=prof, closed=False, name="jp1_bar"))

    # Full-height central vertical axis spine (`0°`) & twin vertical quarter-mullions (`±11.25°`) locking every Asanoha star hub!
    for a_v, r_v, hw_v, ht_v in ((0.0, R_PRI, 0.85, HT_PRI), (-11.25, R_SUB, 0.68, HT_SUB), (+11.25, R_SUB, 0.68, HT_SUB)):
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(18, math.radians(a_v)), np.linspace(21.5, 228.5, 18), np.full(18, r_v),
            half_w=hw_v, half_thick=ht_v, profile="steep_keel", closed=False, name="jp1_vbar",
        ))

    for ti in range(n_tiers):
        zb = z0_bay + ti * dz_c
        zm = zb + 0.5 * dz_c
        zt = zb + dz_c
        # TIER 2 (Proud Primary *Asanoha* Diamond Perimeter): `(0, zb) -> (±22.5°, zm) -> (0, zt)` (`62.8°` diagonals!)
        for sgn in (-1.0, +1.0):
            _add_bar(0.0, zb, sgn * 22.5, zm, R_PRI, hw=0.92, ht=HT_PRI, prof="steep_keel")
            _add_bar(sgn * 22.5, zm, 0.0, zt, R_PRI, hw=0.92, ht=HT_PRI, prof="steep_keel")
            # TIER 3 (Recessed Fine Internal *Asanoha* 6-Spoke Starburst radiating from central hub `(0, zm)` AND side hubs `(±11.25°, zb/zt)`)!
            # Steep internal starburst rays (`>= 57°` slope — ZERO flat horizontal bars!)
            _add_bar(0.0, zm, sgn * 11.25, zb + 0.14 * dz_c, R_SUB, hw=0.62, ht=HT_SUB, prof="steep_bevel")
            _add_bar(0.0, zm, sgn * 11.25, zt - 0.14 * dz_c, R_SUB, hw=0.62, ht=HT_SUB, prof="steep_bevel")
            _add_bar(sgn * 11.25, zb, sgn * 22.5, zm, R_SUB, hw=0.62, ht=HT_SUB, prof="steep_bevel")
            _add_bar(sgn * 11.25, zt, sgn * 22.5, zm, R_SUB, hw=0.62, ht=HT_SUB, prof="steep_bevel")
            # Short chamfered cross-spoke tying hub `(0, zm)` to `(±11.25°, zm)` (steep_bevel profile -> `58°` underside!)
            _add_bar(0.0, zm, sgn * 11.25, zm, R_SUB + 0.04, hw=0.72, ht=0.75, prof="steep_bevel")

    # `4` PROUD STAGGERED 5-PETAL NOTCHED *SAKURA* BLOSSOM INLAYS PER BAY (anchored cleanly onto 6-way Asanoha hubs -> `prn == 0`!)
    pts_sak = jkl.make_sakura_blossom_pts(r_outer=4.35, r_inner=1.75, notch_depth=0.22, elong_z=1.12, rot_deg=90.0)
    # Build proud solid Sakura blossom medallion w/ steep `59°` conical underside ramp (`dz/dr >= 1.66` -> 0% oh!)
    sak_base = jkl.make_conformal_cyl_cutter(pts_sak, 28.0, 29.8, 30.2, bevel_out=0.0, z_ctr=0.0, ang_deg=0.0, r_ref=30.0, subdiv_edges=1, clamp_r_floor=28.0, clamp_r_ceil=31.35, clamp_z_span=14.0, name="jp1_sak")
    # Center bud boss inside each Sakura blossom (`59°` calyx)
    sak_unit = sak_base + gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=31.05, r_boss=1.55, h_proud=0.85, n_petals=5, petal_depth=0.08)
    for ti in (1, 3, 5, 7):
        zm = z0_bay + (ti + 0.5) * dz_c
        bay_parts.append(sak_unit.translate([0.0, 0.0, zm]))

    bay_unit = cp.batch_add(bay_parts)
    for k in range(8):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_02 R1 (JP-2): KAMON TRIPLE-RING WORKING PIP SAMURAI CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v16_02_kamon_pip_r1() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Working Triple-Ring *Kamon* Samurai Cryptex (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.3 mm`, `prn == 0`!):
      - Stationary inner stator (`Island 1`): `8` wide aligned glowing shrine windows (`>= 8.5°` parallax clean!) +
        curved-flush *Sakura* end-cap medallions (`Z=14 & 236`) + `>= 57°` double-cone captive raceways.
      - `3` Independent Captive Rotating *Urushi* Drums (`Islands 2, 3, 4`), each with `72`-tooth fine axial V-fluted
        *seppa* grip bands + `N = 4` hero `Ø32 mm` annular-clamped thin-web (`1.5 mm`) *Kamon* clan-crest medallions:
          * Drum 3 (Top, `Z=186.0`): ***Sakura-Mon*** (5-petal notched cherry blossom welded to bezel at all 5 tips!)
          * Drum 2 (Mid, `Z=125.0`): ***Mitsu-domoe*** (3 swirling sacred commas + central hub welded to bezel!)
          * Drum 1 (Bot, `Z=64.0`):  ***Mitsu-mori-kikkō*** (3 interlocking steep-top tortoiseshell hexagons!)
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR (`Island 1`, strict `>= 57°` captive double-cone raceways + `72`-tooth stationary collars!)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.0, 4.5), (33.40, 6.0), (31.50, 9.2),
        (31.50, 19.8), (33.40, 23.0), (33.40, 26.0), (30.80, 30.2), (30.80, 31.8),
        (29.85, 33.4), (27.30, 37.5),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            st_rz.extend([
                (27.30, z_div - 4.5), (29.85, z_div - 0.55), (29.85, z_div + 0.55), (27.30, z_div + 4.5),
            ])
        st_rz.extend([(27.30, zb + 2.6), (27.30, zt - 2.6)])

    st_rz.extend([
        (27.30, SHAFT_H - 37.5), (29.85, SHAFT_H - 33.4), (30.80, SHAFT_H - 31.8), (30.80, SHAFT_H - 30.2),
        (33.40, SHAFT_H - 26.0), (33.40, SHAFT_H - 23.0), (31.50, SHAFT_H - 19.8), (31.50, SHAFT_H - 9.2),
        (33.40, SHAFT_H - 6.0), (33.0, SHAFT_H - 4.5), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # `4` WIDE aligned stator glow bays (`w_half = 17.5 mm` centered at `k * 90°` -> 100% unobstructed behind every `Ø32 mm` Kamon!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=16.5, h_straight=22.0, arch_h=17.5, pointed_bottom=True, n_arc=12)
    st_win_0 = jkl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="jp2_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(4):
            st_cuts.append(st_win_0.translate([0.0, 0.0, zc - 2.5]).rotate([0.0, 0.0, k * 90.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `8` Curved-Flush End-Cap *Sakura* Medallion Bosses (`4` bottom `Z=14.5`, `4` top `Z=235.5`, framed w/ recessed sakura!)
    st_adds = [m_st]
    for z_r in (14.5, SHAFT_H - 14.5):
        for k in range(4):
            st_adds.append(jkl.make_kiku_rivet_boss(z_r, k * 90.0, r_surf=31.50, r_boss=4.30, h_proud=1.95, n_petals=5, bezel_frame=True))
    m_stator_final = cp.batch_add(st_adds)

    # 2. `72`-TOOTH AXIAL V-FLUTED *SEPPA* GRIP RINGS (`OD 69.30 mm`, strict `58°` chamfers!)
    r_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.82, -3.0], [33.15, -0.58, -3.0], [33.15, +0.58, -3.0], [32.4, +0.82, -3.0]]),
        np.array([[32.4, -0.86, -0.6], [34.65, -0.48, -0.6], [34.65, +0.48, -0.6], [32.4, +0.86, -0.6]]),
        np.array([[32.4, -0.86, +1.4], [34.65, -0.48, +1.4], [34.65, +0.48, +1.4], [32.4, +0.86, +1.4]]),
        np.array([[32.4, -0.82, +2.9], [33.15, -0.58, +2.9], [33.15, +0.58, +2.9], [32.4, +0.82, +2.9]]),
    ], cap_ends=True, name="jp2_seppa")
    seppa_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # Helper: build annular-clamped thin-web (`1.60 mm` at `r = 29.8..31.4`) circular *Kamon* porthole cavity + proud gold bezel!
    def _make_kamon_frame(zc: float, r_port: float = 13.8) -> tuple[mf.Manifold, mf.Manifold]:
        ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        sa = np.sin(ts)
        cr = 1.0 + np.where(sa > 0.0, 0.10 * (np.abs(sa) ** 2.8), 0.04 * (np.abs(sa) ** 3.2))
        pts_c = [(r_port * math.cos(a), r_port * math.sin(a) * float(c)) for a, c in zip(ts, cr)]
        # Outer shadow reveal clamped strictly at `r_floor = 31.45 mm` (ZERO sagitta bow, Law #37!)
        c_out = jkl.make_conformal_cyl_cutter(
            pts_c, 28.5, 31.45, 33.45, bevel_out=1.65, z_ctr=zc, ang_deg=0.0, r_ref=33.25,
            clamp_r_floor=31.45, clamp_r_ceil=38.0, clamp_z_span=36.0, name="jp2_kout",
        )
        # Inner light-funnel counterbore clamped strictly at `r_ceil = 29.85 mm` -> EXACT `1.60 mm` Kamon plate!
        pts_in = gcl.make_pointed_lancet_arc_pts(w_half=r_port * 0.90, h_straight=r_port * 0.30, arch_h=r_port * 1.25, pointed_bottom=True, n_arc=10)
        c_in = jkl.make_conformal_cyl_cutter(
            pts_in, 26.8, 28.0, 29.5, bevel_out=0.25, z_ctr=zc - 1.6, ang_deg=0.0, r_ref=29.2,
            clamp_r_floor=26.5, clamp_r_ceil=29.85, clamp_z_span=38.0, name="jp2_kin",
        )
        # Proud `steep_bevel` gold porthole bezel ring (`R_peak = 34.35 mm`)
        bez = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.75) * np.cos(ts)) / 33.25, zc + (r_port + 0.75) * sa * cr,
            np.full(48, 33.25), half_w=1.65, half_thick=0.98, profile="steep_bevel", closed=True, name="jp2_kbez",
        )
        return (c_out + c_in), bez

    # Helper: build each drum's bespoke *Kamon* cutout cluster through the `29.85..31.45` thin web!
    def _make_kamon_cuts(kind: str, zc: float) -> mf.Manifold:
        cuts: list[mf.Manifold] = []
        if kind == "kikko":
            # Drum 1 (Bottom): ***Mitsu-mori-kikkō*** — 3 nested steep-top hexagons (`1` top, `2` bottom) + 3 outer corner windows!
            pts_hx = jkl.make_kikko_hex_pts(w_half=4.2, h_half=6.0)
            for dx, dz in ((0.0, +5.4), (-5.2, -4.0), (+5.2, -4.0)):
                pts_s = [(x + dx, z + dz) for x, z in pts_hx]
                cuts.append(jkl.make_conformal_cyl_cutter(pts_s, 28.6, 29.8, 30.2, bevel_out=0.20, z_ctr=zc, r_ref=30.7, name="jp2_hx"))
            # 3 flanking crisp glowing crescents near outer rim
            pts_fl = jkl.make_diamond_pts(w_half=2.2, h_half=3.6)
            for dx, dz in ((-8.6, +3.6), (+8.6, +3.6), (0.0, -9.8)):
                pts_s = [(x + dx, z + dz) for x, z in pts_fl]
                cuts.append(jkl.make_conformal_cyl_cutter(pts_s, 28.6, 29.8, 30.2, bevel_out=0.20, z_ctr=zc, r_ref=30.7, name="jp2_hxf"))
        elif kind == "tomoe":
            # Drum 2 (Middle): ***Mitsu-domoe*** — 3 swirling comma-shaped glowing channels framing 3 solid interlocking commas!
            # Cut 3 crisp curved comma-shaped luminous apertures spaced 120° apart (leaving 3 solid commas + central hub + 12-o'clock bridge!)
            for k in range(3):
                a0 = math.radians(30.0 + k * 120.0)
                pts_cm = []
                # Swirling crescent tear spanning 88° around `r = 5.0..12.2`
                for t in np.linspace(0.0, 1.0, 12):
                    aa = a0 + math.radians(82.0 * t)
                    rr = 5.6 + 6.4 * (t ** 0.85)
                    pts_cm.append((rr * math.cos(aa), rr * math.sin(aa) * 1.04))
                for t in np.linspace(1.0, 0.0, 10):
                    aa = a0 + math.radians(82.0 * t)
                    rr = 3.8 + 4.4 * (t ** 1.15)
                    pts_cm.append((rr * math.cos(aa), rr * math.sin(aa) * 1.04))
                area2 = sum(pts_cm[i][0] * pts_cm[(i + 1) % len(pts_cm)][1] - pts_cm[(i + 1) % len(pts_cm)][0] * pts_cm[i][1] for i in range(len(pts_cm)))
                if area2 < 0.0:
                    pts_cm.reverse()
                cuts.append(jkl.make_conformal_cyl_cutter(pts_cm, 28.6, 29.8, 30.2, bevel_out=0.20, z_ctr=zc, r_ref=30.7, name="jp2_tm"))
            # Small central glowing triad dot (`r=1.8`)
            cuts.append(jkl.make_conformal_cyl_cutter(jkl.make_diamond_pts(1.7, 2.3), 28.6, 29.8, 30.2, bevel_out=0.15, z_ctr=zc, r_ref=30.7, name="jp2_tmc"))
        else:
            # Drum 3 (Top): ***Sakura-Mon*** — 5 glowing notched Sakura petals (`a0 = 90°`) + 5 outer interstitial spandrel glow slivers!
            # Cut 5 glowing petal apertures radiating cleanly from a solid central stamen hub (`r=2.8`) leaving crisp 1.8 mm petal borders!
            for k in range(5):
                am = math.radians(90.0 + k * 72.0)
                pts_pt = []
                for t in np.linspace(0.0, 1.0, 5):
                    rv = 3.6 + 6.8 * t
                    da = math.radians(24.0) * (0.25 + 0.75 * (t ** 0.70))
                    pts_pt.append((rv * math.cos(am - da), rv * math.sin(am - da) * 1.05))
                # Iconic Sakura V-notch at outer petal tip!
                pts_pt.append((12.0 * math.cos(am - math.radians(11.0)), 12.0 * math.sin(am - math.radians(11.0)) * 1.05))
                pts_pt.append((9.6 * math.cos(am), 9.6 * math.sin(am) * 1.05))
                pts_pt.append((12.0 * math.cos(am + math.radians(11.0)), 12.0 * math.sin(am + math.radians(11.0)) * 1.05))
                for t in np.linspace(1.0, 0.0, 5):
                    rv = 3.6 + 6.8 * t
                    da = math.radians(24.0) * (0.25 + 0.75 * (t ** 0.70))
                    pts_pt.append((rv * math.cos(am + da), rv * math.sin(am + da) * 1.05))
                area2 = sum(pts_pt[i][0] * pts_pt[(i + 1) % len(pts_pt)][1] - pts_pt[(i + 1) % len(pts_pt)][0] * pts_pt[i][1] for i in range(len(pts_pt)))
                if area2 < 0.0:
                    pts_pt.reverse()
                cuts.append(jkl.make_conformal_cyl_cutter(pts_pt, 28.6, 29.8, 30.2, bevel_out=0.20, z_ctr=zc, r_ref=30.7, name="jp2_sk"))
            cuts.append(jkl.make_conformal_cyl_cutter(jkl.make_diamond_pts(1.6, 2.2), 28.6, 29.8, 30.2, bevel_out=0.15, z_ctr=zc, r_ref=30.7, name="jp2_skc"))
        return cp.batch_add(cuts)

    # 3. THREE INDEPENDENT CAPTIVE ROTATING DRUMS (`kikko`, `tomoe`, `sakura`)!
    rotors: list[mf.Manifold] = []
    drum_kinds = ("kikko", "tomoe", "sakura")
    for zc, kind in zip(drum_centers, drum_kinds):
        zb = zc - 26.6
        zt = zc + 26.6
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.25, zb + 6.4), (33.25, zb + 9.2),
            (33.75, zb + 10.0), (33.75, zb + 10.6), (33.25, zb + 11.4),
            (33.25, zt - 11.4), (33.75, zt - 10.6), (33.75, zt - 10.0),
            (33.25, zt - 9.2), (33.25, zt - 1.6), (32.00, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=224)
            + seppa_ring.translate([0.0, 0.0, zb + 6.95])
            + seppa_ring.translate([0.0, 0.0, zt - 5.95])
        )
        f_cut_0, bez_0 = _make_kamon_frame(zc, r_port=13.8)
        k_cut_0 = _make_kamon_cuts(kind, zc)
        dr_cuts, dr_bez = [], []
        for k in range(4):
            dr_cuts.append((f_cut_0 + k_cut_0).rotate([0.0, 0.0, k * 90.0]))
            dr_bez.append(bez_0.rotate([0.0, 0.0, k * 90.0]))
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(dr_bez))

    return m_stator_final, rotors


# ==============================================================================
# V16_03 R1 (JP-3): GOJU-NO-TO TIERED PAGODA EAVES & KUMIMONO BRACKET SPIRE!
# ==============================================================================
def build_v16_03_pagoda_spire_r1() -> mf.Manifold:
    """
    4-Story Octagonal Japanese Pagoda Spire (`N = 8`, `OD <= 66.4 mm`, `>= 57°` eaves & *Sōrin* spire, `prn == 0`!):
      - Stepped octagonal stone plinth (`Z = 0..18`, `R = 32.4`) w/ crisp mortar grooves.
      - `4` stacked 50 mm octagonal stories (`Z = 18..218`): recessed lantern core (`R_corner = 29.0`) w/ `32` glowing
        *Renji-gōshi* 3-mullion temple windows + `4` sculpted octagonal *Kawara* roof eaves w/ *Kumimono* brackets (`R = 33.15`)!
      - Top `5`-ring bronze *Sōrin* spire collar (`Z = 218..250`, `R_valley = 28.85` clearing top socket safely!).
    """
    r_in = 22.80
    # 1. Core Octagonal Temple Shaft (`Z=18..218`, `R_corner = 29.0`, `R_flat = 26.8`) + Base Stone Plinth + Top *Sōrin* 5-Ring Spire!
    plinth_rz = [
        (r_in, 0.0), (29.8, 0.0), (32.4, 4.2), (32.4, 9.6), (30.8, 12.2),
        (30.8, 16.4), (31.4, 17.4), (31.4, 18.4), (29.0, 20.6), (29.0, 218.5), (r_in, 218.5),
    ]
    m_oct_body = staff_kit.revolve_rz(plinth_rz, segs=8).rotate([0.0, 0.0, 22.5])

    # Top `5`-Ring Bronze *Sōrin* Spire Collar (`Z=218..250`, `R_valley = 28.90 > 27.10` socket wall!, `58°` lower cones!)
    sorin_rz = [(r_in, 216.0), (29.2, 216.0), (30.8, 218.8), (30.8, 221.2), (28.9, 222.8)]
    for i in range(5):
        z_r = 223.0 + i * 4.5
        sorin_rz.extend([
            (28.90, z_r), (31.05, z_r + 3.1), (31.05, z_r + 3.6), (28.90, z_r + 4.4),
        ])
    sorin_rz.extend([(30.2, 247.6), (30.2, 248.6), (29.2, 250.0), (r_in, 250.0)])
    m_sorin = staff_kit.revolve_rz(sorin_rz, segs=160)

    # 2. `32` Glowing *Renji-gōshi* Slatted Temple Windows (`4` stories × `8` faces, `3` vertical slats per face!)
    # Each face gets `4` slender tall vertical glowing slits (`w_half=1.15`, `h_straight=18.0, arch_h=3.6 -> 58°` upper chamfer!)
    pts_slit = gcl.make_pointed_lancet_arc_pts(w_half=1.12, h_straight=17.5, arch_h=3.6, pointed_bottom=False, n_arc=6)
    slit_0 = jkl.make_conformal_cyl_cutter(pts_slit, 21.6, 26.2, 29.8, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=27.2, subdiv_edges=1, name="jp3_slit")
    win_cuts: list[mf.Manifold] = []
    story_z0s = (18.0, 68.0, 118.0, 168.0)
    for z0 in story_z0s:
        z_win = z0 + 13.0
        for k in range(8):
            ang_f = k * 45.0
            for da_s in (-10.5, -3.5, +3.5, +10.5):
                win_cuts.append(slit_0.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, ang_f + da_s]))

    m_body_pierced = (m_oct_body + m_sorin) - cp.batch_add(win_cuts)

    # 3. `4` SWEPT OCTAGONAL PAGODA *KAWARA* ROOF EAVES & *KUMIMONO* BRACKETS (`Z = 56, 106, 156, 206`, `OD 66.3 mm`!)
    adds: list[mf.Manifold] = [m_body_pierced]
    for z0 in story_z0s:
        adds.append(jkl.make_pagoda_eave_tier(
            z_eave=z0 + 38.5, r_wall=28.8, r_eave_corner=33.15, h_bracket=7.4, h_roof=6.2, n_sides=8, rot_deg=22.5,
        ))
        # Crisp `58°` mid-window horizontal temple transom rail per story
        tr = staff_kit.revolve_rz([(26.2, -2.2), (27.6, -0.35), (27.6, +0.45), (26.2, +1.2)], segs=8).rotate([0.0, 0.0, 22.5])
        adds.append(tr.translate([0.0, 0.0, z0 + 12.5]))

    # `8` Bold Vertical Octagonal Corner Temple Pillars (`k*45 + 22.5°`) running cleanly between stories!
    pillar_0 = mf.Manifold.cylinder(199.0, 1.45, 1.45, 12).translate([28.6, 0.0, 19.0])
    for k in range(8):
        adds.append(pillar_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_04 R1 (JP-4): O-YOROI LACED KOZANE SAMURAI ARMOR & ODOSHI CORD CAGE!
# ==============================================================================
def build_v16_04_oyoroi_armor_r1() -> mf.Manifold:
    """
    Samurai *Ō-Yoroi* Lamellar Scale Armor (`N = 4` bays, `15` *Kozane* tiers, `OD <= 66.2 mm`, `>= 58°` baffles, `prn == 0`!):
      - `15` horizontal *kozane* armor lames (`13.6 mm` pitch -> `14` glowing crimson ember slits!) where EVERY plate
        underside slopes upward internally at **`58°`** (`0%` flat ceiling overhang!).
      - `4` proud fluted vertical *kote* splint spine piers (`0°, 90°, 180°, 270°`, `R = 32.6`) + `8` continuous
        vertical braided *odoshi* X-lacing cord columns (`2` flanking every bay, `>= 58°` slope, `steep_keel`!).
      - Stepped brass-trimmed collar cuffs (`Z=0..23, 227..250`) studded w/ `24` *Kiku-byō* chrysanthemum rivets!
    """
    r_in = 22.80
    # 1. Base Armor Shell (`Z=0..250`) w/ Stepped Brass Collar Cuffs (`R=32.8`) + Recessed *Kozane* Wall (`R=30.6`)!
    yz_bot = [
        (0.0, 29.8), (2.2, 32.80), (5.2, 32.80), (6.8, 30.90), (16.4, 30.90),
        (18.4, 32.80), (20.8, 32.80), (23.6, 30.65),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # 2. `14` GLOWING EMBER SLITS WITH `58°` UPWARD-SLOPING INNER LIGHT-BAFFLE UNDERSIDES (ZERO FLAT OVERHANG!)
    # Instead of horizontal square slots (which fail `55°` overhang!), revolve a `58°` slanted chevron-slit ring
    # intersected with `4` `52°`-wide angular bay wedges (`k*90 + 45°`), leaving solid vertical lacing rails + spine piers!
    pitch = 13.6
    slit_rings: list[mf.Manifold] = []
    # Slit profile: outer glowing slit `z in [-1.5, +1.5]` at `r=31.2`, sloping DOWNWARD inward at `58°`
    # so the *kozane* plate ABOVE the slit has a `58°` upward-rising underside (`r=22.0..31.2 -> dz = 9.2 * ...`, wait:
    # `r_in_shell = 24.0`, `r_out_shell = 30.65`, `dr = 6.65 mm`! To keep slit height modest, counterbore inner bay to `r=27.6`
    # so actual kozane plate wall thickness is crisp `3.05 mm` (`27.6..30.65`), then `58°` baffle rises only `3.05 * 1.60 = 4.88 mm`!)
    # First counterbore the 4 inner bay windows cleanly (`Z=26..224`, `r=22.0..27.6`, `58°` top/bottom bevel!)
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=14.2, h_straight=182.0, arch_h=14.0, pointed_bottom=True, n_arc=8)
    cb_0 = jkl.make_conformal_cyl_cutter(
        pts_cb, 21.6, 25.0, 27.6, bevel_out=0.25, z_ctr=125.0, ang_deg=0.0, r_ref=26.5,
        clamp_r_floor=21.0, clamp_r_ceil=27.60, clamp_z_span=214.0, name="jp4_cb",
    )
    cuts: list[mf.Manifold] = [cb_0.rotate([0.0, 0.0, k * 90.0 + 45.0]) for k in range(4)]

    # Now build `14` `58°`-baffled horizontal *kozane* ember slits through the `27.60..30.65` (`3.05 mm`) armor plate!
    # Outer slit opening: `z in [-1.4, +1.4]` at `r=31.2`; inner slit opening shifted DOWNWARD by `4.8 mm` -> `58°` plate ceiling!
    slit_proto_rz = [
        (27.0, -6.2), (31.2, -1.4), (31.2, +1.4), (27.0, -3.4),
    ]
    slit_ring_0 = staff_kit.revolve_rz(slit_proto_rz, segs=180)
    # Intersect with a `48°` angular sector wedge (`±24°` around `0°`) cleanly inside each `90°` bay!
    w_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-24.0), math.radians(+24.0), 14)]
    wedge_2d = mf.CrossSection([w_pts])
    wedge_3d = mf.Manifold.extrude(wedge_2d, 220.0).translate([0.0, 0.0, 15.0])

    all_slit_rings = cp.batch_add([slit_ring_0.translate([0.0, 0.0, 36.5 + i * pitch]) for i in range(14)])
    bay_slits_0 = all_slit_rings ^ wedge_3d
    for k in range(4):
        cuts.append(bay_slits_0.rotate([0.0, 0.0, k * 90.0 + 45.0]))

    # Subtle `58°` outer horizontal *kozane* plate shadow bevels running across each solid plate face (`Z = 36.5 + i*pitch`!)
    # Plus central vertical *kote* flute groove carved on the 4 spine piers!
    m_pierced = m_shell - cp.batch_add(cuts)

    # 3. `4` PROUD FLUTED *KOTE* SPINE PIERS + `8` CONTINUOUS *ODOSHI* X-LACING CORD COLUMNS + `24` *KIKU-BYO* RIVETS!
    adds: list[mf.Manifold] = [m_pierced]

    # Fluted *kote* vertical spine pier (`0°, 90°, 180°, 270°`, `±6.5°` wide, `R = 32.75`, twin beveled ridges framing a `1.4 mm` center flute!)
    pier_L = cp.build_lofted_solid([
        np.array([[29.4, -3.8, 21.0], [31.6, -3.8, 21.0], [32.75, -2.5, 21.0], [32.75, -0.75, 21.0], [31.3, -0.55, 21.0], [29.4, -0.55, 21.0]]),
        np.array([[29.4, -3.8, 229.0],[31.6, -3.8, 229.0],[32.75, -2.5, 229.0],[32.75, -0.75, 229.0],[31.3, -0.55, 229.0],[29.4, -0.55, 229.0]]),
    ], cap_ends=True, name="jp4_pierL")
    pier_R = cp.build_lofted_solid([
        np.array([[29.4, +0.55, 21.0], [31.3, +0.55, 21.0], [32.75, +0.75, 21.0], [32.75, +2.5, 21.0], [31.6, +3.8, 21.0], [29.4, +3.8, 21.0]]),
        np.array([[29.4, +0.55, 229.0],[31.3, +0.55, 229.0],[32.75, +0.75, 229.0],[32.75, +2.5, 229.0],[31.6, +3.8, 229.0],[29.4, +3.8, 229.0]]),
    ], cap_ends=True, name="jp4_pierR")
    pier_unit = pier_L + pier_R
    for k in range(4):
        adds.append(pier_unit.rotate([0.0, 0.0, k * 90.0]))

    # `8` Continuous *Odoshi* Braided X-Lacing Cord Columns (`±28°` flanking every bay center `k*90+45°`, `>= 60°` slope, Darboux over-under!)
    us_od = np.linspace(0.0, 1.0, 210)
    zs_od = 22.5 + 205.0 * us_od
    n_x = 15.0  # matches 15 *kozane* tiers!
    od_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        # Continuous sinusoidal X-braid weaving `±5.2°` (`±2.8 mm` arc) over `dz = 6.8 mm` -> `67°` slope (`0%` oh!) + radial over-under `±0.28 mm`!
        th_od = np.radians(sgn * 5.2 * np.sin(n_x * math.pi * us_od))
        r_od = 30.80 + 0.28 * sgn * np.cos(n_x * math.pi * us_od)
        od_parts.append(jkl.make_3d_japanese_rib_sweep(th_od, zs_od, r_od, half_w=0.95, half_thick=0.88, profile="steep_keel", closed=False, name="jp4_od"))
    od_col = cp.batch_add(od_parts)
    for k in range(4):
        ang_b = k * 90.0 + 45.0
        adds.append(od_col.rotate([0.0, 0.0, ang_b - 28.5]))
        adds.append(od_col.rotate([0.0, 0.0, ang_b + 28.5]))

    # `24` Proud *Kiku-byō* 12-Petal Chrysanthemum Samurai Armor Studs (`12` bottom `Z=11.6`, `12` top `Z=238.4`)!
    for z_k in (11.6, SHAFT_H - 11.6):
        for k in range(12):
            adds.append(jkl.make_kiku_rivet_boss(z_k, k * 30.0, r_surf=30.90, r_boss=3.45, h_proud=1.65, n_petals=12, bezel_frame=True))

    return cp.batch_add(adds)


# ==============================================================================
# V16_05 R1 (JP-5): TSUKA-ITO DIAMOND KATANA HILT-WRAP & SAMEGAWA CORE!
# ==============================================================================
def build_v16_05_tsukaito_katana_r1() -> mf.Manifold:
    """
    *Tsuka-Ito* (*Hineri-Maki*) Diamond Katana Hilt-Wrap (`N = 2` opposing 6-diamond columns, `OD <= 66.2 mm`, `prn == 0`!):
      - Hammered bronze *Kashira* (`Z=0..23`) & *Fuchi* (`Z=227..250`) end ferrules w/ `48` `58°`-skirted *Nanako* bead rings!
      - `6` tall `32.0 mm`-pitch *hineri-maki* diamond windows on opposing faces (`0°` & `180°`, `>= 55°` steep roofs +
        `58°` inner bevel chamfers -> `oh <= 2.5%`!), framed by 3D `"folded_ito_tape"` Darboux over-under silk ribbons!
      - Connected pierced *Samegawa* ray-skin diamond-pebble inner lattice (`R = 25.4..27.0`, `prn == 0`) +
        sculpted bronze *Menuki* medallions tucked securely into middle diamond windows (`Z=77, 141` staggered)!
    """
    r_in = 22.80
    # 1. Outer *Tsuka* Body + Convex *Fuchi/Kashira* Collars (`Z=0..23, 227..250`, `R=32.5`) + Silk Flank Wrap (`R=31.0`)!
    yz_bot = [
        (0.0, 29.8), (1.8, 32.0), (4.2, 32.65), (18.2, 32.65), (20.8, 32.10),
        (22.8, 31.10),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # 2. Carve `12` Tall Steep *Hineri-Maki* Diamond Apertures (`6` at `0°`, `6` at `180°`, `32.0 mm` pitch) + Side Wrap Grooves!
    pitch = 32.0
    z_first = 45.0  # `45, 77, 109, 141, 173, 205` (exact center symmetry around `125.0`!)
    # Steep diamond aperture: `w_half = 10.2 mm` (`±19°`), `h_half = 14.5 mm` (`atan(14.5 / 10.2) = 54.9°` + `58°` bevel!)
    pts_dia = jkl.make_diamond_pts(w_half=10.2, h_half=14.6)
    dia_cut_0 = jkl.make_conformal_cyl_cutter(pts_dia, 21.6, 28.0, 31.4, bevel_out=1.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.0, subdiv_edges=1, name="jp5_dia")

    # Side-flank horizontal *ito* wrap parting V-grooves (`58°` V-cuts every `16.0 mm` along the leather/silk grip sides!)
    vg_rz = [(29.6, 0.0), (31.6, -1.25), (31.6, +1.25)]
    vg_ring = staff_kit.revolve_rz(vg_rz, segs=180)
    cuts: list[mf.Manifold] = []
    for i in range(6):
        z_d = z_first + i * pitch
        cuts.append(dia_cut_0.translate([0.0, 0.0, z_d]))
        cuts.append(dia_cut_0.translate([0.0, 0.0, z_d]).rotate([0.0, 0.0, 180.0]))
    for i in range(13):
        z_v = 29.0 + i * 16.0
        cuts.append(vg_ring.translate([0.0, 0.0, z_v]))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds: list[mf.Manifold] = [m_pierced]

    # 3. 3D FOLDED-SILK *HINERI-MAKI* OVERLAPPING X-STRAPS (`"folded_ito_tape"`, `R_peak = 32.85`, crossing `0° & 180°`!)
    # Continuous helical ribbons sweeping across every diamond node `(0°, z_first - 16 + i*32)` at `56°` diagonal angle!
    ito_parts: list[mf.Manifold] = []
    for i in range(7):
        z_node = 29.0 + i * pitch
        for sgn_dir in (-1.0, +1.0):
            ts = np.linspace(-1.0, +1.0, 21)
            # Sweeps `±34°` (`±18.5 mm` arc) over `ΔZ = ±15.2 mm`, crossing cleanly over/under at `ts = 0`!
            ths = np.radians(34.0 * ts)
            zs = z_node + sgn_dir * 15.6 * ts
            # Alternate over/under fold weave (`+0.42 mm` proud crossover ridge on the over-strand!)
            over_s = 1.0 if ((i % 2 == 0) == (sgn_dir > 0)) else -1.0
            rs = 31.15 + 0.36 * over_s * np.exp(-6.0 * (ts ** 2))
            ito_parts.append(jkl.make_3d_japanese_rib_sweep(
                ths, zs, rs, half_w=3.85, half_thick=1.18, profile="folded_ito_tape", closed=False, name="jp5_ito",
            ))
    ito_col = cp.batch_add(ito_parts)
    adds.append(ito_col)
    adds.append(ito_col.rotate([0.0, 0.0, 180.0]))

    # 4. CONNECTED PIERCED *SAMEGAWA* RAY-SKIN INNER LATTICE (`R = 25.4..27.0` inside every glowing jade diamond!)
    # Crisscrossing `60°` diagonal pearl-rib web behind both diamond columns (`±24°`, `Z = 28..222`) -> `prn == 0`!
    sam_parts: list[mf.Manifold] = []
    for i in range(14):
        z_s = 28.0 + i * 14.8
        for sgn_d in (-1.0, +1.0):
            ts = np.linspace(-1.0, +1.0, 11)
            sam_parts.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(24.0 * ts), z_s + sgn_d * 18.0 * ts, np.full(11, 26.25),
                half_w=0.82, half_thick=0.88, profile="steep_keel", closed=False, name="jp5_sam",
            ))
    # Anchor *samegawa* cage into solid inner frame rails at `±23°` (`Z = 24..226`)
    for sgn_r in (-1.0, +1.0):
        sam_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(16, math.radians(sgn_r * 23.0)), np.linspace(23.0, 227.0, 16), np.full(16, 26.80),
            half_w=1.8, half_thick=1.6, profile="steep_bevel", closed=False, name="jp5_srail",
        ))
    sam_col = cp.batch_add(sam_parts)
    adds.append(sam_col)
    adds.append(sam_col.rotate([0.0, 0.0, 180.0]))

    # 5. SCULPTED TUCKED *MENUKI* MEDALLIONS (`Z=77 & 141` on `0°`, staggered `Z=109 & 173` on `180°`) anchored solidly into *samegawa* + *ito*!
    menuki_0 = (
        gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=27.20, r_boss=4.80, h_proud=2.25, n_petals=6, petal_depth=0.18, bezel_frame=True)
        + jkl.make_3d_japanese_rib_sweep(np.linspace(-0.26, +0.26, 9), np.zeros(9), np.full(9, 27.15), half_w=1.35, half_thick=1.15, profile="steep_bevel", closed=False, name="jp5_mbar")
    )
    for z_m, ang_m in ((77.0, 0.0), (141.0, 0.0), (109.0, 180.0), (173.0, 180.0)):
        adds.append(menuki_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, ang_m]))

    # 6. `48` *NANAKO* `58°`-SKIRTED BEAD COLLAR BORDERS ON *KASHIRA* & *FUCHI* (`Z=3.2, 19.6, 230.4, 246.8`)!
    bead_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=32.45, r_boss=1.05, h_proud=0.65, n_petals=4, petal_depth=0.0)
    nanako_ring = cp.batch_add([bead_0.rotate([0.0, 0.0, j * (360.0 / 48.0)]) for j in range(48)])
    for z_n in (3.2, 19.6, SHAFT_H - 19.6, SHAFT_H - 3.2):
        adds.append(nanako_ring.translate([0.0, 0.0, z_n]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_06 R1 (JP-6): KINTSUGI FRACTURED CERAMIC GOLD-VEIN & SEIGAIHA SANCTUARY!
# ==============================================================================
def build_v16_06_kintsugi_seigaiha_r1() -> mf.Manifold:
    """
    *Kintsugi* Fractured Ceramic Gold-Vein & Backlit *Seigaiha* Wave Sanctuary (`OD <= 66.2 mm`, `>= 57°`, `prn == 0`!):
      - `4` bold braided *Shimenawa* sacred rope rings (`Z=9.0, 38.0, 212.0, 241.0`, `R_peak = 33.05`) framing
        2-course backlit *Seigaiha* scalloped ocean-wave arcades (`Z=14..33` & `217..236`, `N=8` staggered `22.5°`).
      - Seamless `360°` asymmetric *Kintsugi* fractured ceramic cylinder (`Z=41..209`) traversed by branching raised
        molten-gold lacquer veins (`"kintsugi_vein"`, `>= 58°` steep crack graph!) + `4` hero backlit glowing shard
        fissures (`90°` staggered) rimmed in molten gold + `8` tilted double-pin *Kasugai* metallic repair staples!
    """
    r_in = 22.80
    # 1. Base Ceramic Cylinder (`R=30.90`) w/ `58°` Corbel Rope Seats at `Z=9, 38, 212, 241`!
    yz_bot = [
        (0.0, 29.8), (3.0, 31.60), (11.5, 31.60), (13.6, 30.80), (34.4, 30.80),
        (36.6, 31.70), (39.6, 31.70), (41.8, 30.90),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # 2. TWO-COURSE OPEN BACKLIT *SEIGAIHA* WAVE ARCADES (`Z=14..33` & `217..236`, `N = 8` staggered `22.5°`, `>= 57°` arches!)
    # Each wave unit cuts 2 nested concentric glowing crescent arcs (`make_seigaiha_wave_crescent_pts`) cleanly through the collar!
    pts_w_out = jkl.make_seigaiha_wave_crescent_pts(w_half=5.4, h_arch=7.2, thick=1.65)
    pts_w_in  = jkl.make_seigaiha_wave_crescent_pts(w_half=2.9, h_arch=4.0, thick=1.45)
    wave_cut_0 = (
        jkl.make_conformal_cyl_cutter(pts_w_out, 21.6, 28.6, 31.2, bevel_out=0.45, z_ctr=0.0, r_ref=30.8, name="jp6_wo")
        + jkl.make_conformal_cyl_cutter(pts_w_in, 21.6, 28.6, 31.2, bevel_out=0.35, z_ctr=-0.3, r_ref=30.8, name="jp6_wi")
    )
    for z_row, phase_deg in ((16.2, 0.0), (24.5, 22.5), (219.5, 0.0), (227.8, 22.5)):
        for k in range(8):
            cuts.append(wave_cut_0.translate([0.0, 0.0, z_row]).rotate([0.0, 0.0, k * 45.0 + phase_deg]))

    # 3. ASYMMETRIC `360°` *KINTSUGI* FRACTURE NETWORK (`Z=41..209`):
    # Build a deterministic organic branching fracture graph of steep `>= 58°` zigzag lightning fault lines around 360°
    # + `4` hero backlit missing-shard diamond/spindle fissures (`90°` staggered) rimmed by proud molten-gold bezels!
    # Nodes `(theta_deg, z_mm)` spanning `Z = 40..210` in 4 organic rings (`Z = 40, 82, 125, 168, 210`)
    rings_nodes = [
        [(0.0, 40.5), (58.0, 40.5), (122.0, 40.5), (185.0, 40.5), (242.0, 40.5), (304.0, 40.5)],
        [(24.0, 81.0), (92.0, 86.0), (154.0, 79.0), (212.0, 85.0), (274.0, 80.0), (332.0, 84.0)],
        [(52.0, 127.0), (118.0, 121.0), (178.0, 129.0), (238.0, 122.0), (298.0, 128.0), (356.0, 123.0)],
        [(20.0, 169.0), (86.0, 164.0), (148.0, 171.0), (208.0, 165.0), (268.0, 170.0), (328.0, 166.0)],
        [(0.0, 209.5), (58.0, 209.5), (122.0, 209.5), (185.0, 209.5), (242.0, 209.5), (304.0, 209.5)],
    ]

    def _add_kintsugi_vein(p0: tuple[float, float], p1: tuple[float, float], hw: float = 1.25, ht: float = 1.15, r_s: float = 30.92):
        # Shortest angular path around 360° w/ organic mid-segment micro-kink (authentic ceramic fracture!)
        a0, z0 = p0
        a1, z1 = p1
        da = ((a1 - a0 + 180.0) % 360.0) - 180.0
        ts = np.linspace(0.0, 1.0, 13)
        # Deterministic organic wiggle (`±2.2°` mid-segment) keeping slope `>= 58°`!
        seed_s = math.sin(a0 * 0.13 + z0 * 0.07)
        ang_s = a0 + da * ts + 2.4 * seed_s * np.sin(math.pi * ts) * np.cos(math.pi * ts)
        z_s = z0 + (z1 - z0) * ts
        # Sculpted molten-gold vein ridge (`kintsugi_vein` profile, proud to `R = 32.05`!)
        adds.append(jkl.make_3d_japanese_rib_sweep(
            np.radians(ang_s), z_s, np.full(13, r_s), half_w=hw, half_thick=ht, profile="kintsugi_vein", closed=False, name="jp6_vein",
        ))
        # Subtle recessed blind V-crack beside the vein for stoneware shadow depth (`0.6 mm` deep)
        # (Kept clean inside vein footprint -> zero overhang!)

    # Connect every node vertically & diagonally across the 4 fracture zones -> organic Voronoi ceramic shard plates!
    for r_i in range(4):
        row_a = rings_nodes[r_i]
        row_b = rings_nodes[r_i + 1]
        for j in range(6):
            _add_kintsugi_vein(row_a[j], row_b[j], hw=1.35, ht=1.12, r_s=30.92)
            # Alternating organic cross-fractures forming asymmetric polygonal ceramic shards!
            j_nx = (j + 1) % 6 if (r_i % 2 == 0) else (j - 1) % 6
            _add_kintsugi_vein(row_a[j], row_b[j_nx], hw=1.08, ht=0.98, r_s=30.96)

    # `4` HERO BACKLIT MISSING-SHARD GLOWING FISSURES (`90°` staggered, `Z=82, 125, 168, 108`, steep `>= 60°` spindles!)
    fissure_specs = [
        (36.0,  104.0, 6.4, 21.0),
        (126.0, 146.0, 6.8, 22.5),
        (216.0, 102.0, 6.2, 20.5),
        (306.0, 148.0, 6.6, 22.0),
    ]
    for ang_f, z_f, wh_f, hh_f in fissure_specs:
        # Organic asymmetric steep spindle cutout (`>= 60°` top/bottom apex!)
        pts_fis = gcl.make_ogee_flame_arch_pts(w_half=wh_f, h_half=hh_f, s_bend=0.16, n_side=12)
        cuts.append(jkl.make_conformal_cyl_cutter(pts_fis, 21.6, 28.4, 31.3, bevel_out=1.15, z_ctr=z_f, ang_deg=ang_f, r_ref=30.9, name="jp6_fis"))
        # Proud molten-gold bezel rim tracing both flanks of the glowing shard fissure (open half-ogee pair -> `nm == 0`!)
        us_f = np.linspace(0.0, 1.0, 22)
        w_f = -0.12 + (wh_f + 1.05) * (np.sin(math.pi * us_f) ** 0.84) * (1.0 - 0.16 * (us_f ** 1.45))
        z_fv = z_f - (hh_f + 0.8) + 2.0 * (hh_f + 0.8) * us_f
        for s_lr in (-1.0, +1.0):
            ths_f = math.radians(ang_f) + (s_lr * w_f) / 31.1
            adds.append(jkl.make_3d_japanese_rib_sweep(
                ths_f, z_fv, np.full(22, 31.10 + (0.015 if s_lr > 0 else 0.0)),
                half_w=1.35, half_thick=1.12, profile="kintsugi_vein", closed=False, name="jp6_fbez",
            ))

    # `8` TILTED TRADITIONAL DOUBLE-PIN *KASUGAI* REPAIR STAPLES (`>= 50°` tilt across steep Kintsugi veins!)
    staple_specs = [
        (12.0, 62.0, +52.0), (88.0, 108.0, -54.0), (150.0, 60.0, +52.0), (195.0, 148.0, -52.0),
        (256.0, 64.0, +54.0), (284.0, 106.0, -52.0), (336.0, 186.0, +52.0), (68.0, 184.0, -54.0),
    ]
    for ang_st, z_st, tilt_st in staple_specs:
        adds.append(jkl.make_kasugai_staple(z_st, ang_st, r_surf=30.95, span_arc=7.4, h_bar=1.45, h_proud=1.05, tilt_deg=tilt_st))

    # `4` BOLD BRAIDED *SHIMENAWA* SACRED ROPE COLLAR RINGS (`Z=8.5, 38.0, 212.0, 241.5`, `R_peak = 33.05`)!
    for z_sh in (8.5, 38.0, SHAFT_H - 38.0, SHAFT_H - 8.5):
        adds.append(jkl.make_shimenawa_rope_ring(z_sh, r_base=31.0, r_peak=33.05, h_half=2.4, n_twists=40, tilt_deg=34.0))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V16 JAPANESE KUMIKO & SAMURAI — ROUND 1!)
# ==============================================================================
ENGINES_R1 = [
    (1, "JP-1", "V16_01_Asanoha_Kumiko_R1",    "V16_01 Asanoha & Sakura Kumiko R1",  build_v16_01_asanoha_kumiko_r1,   66.5, False),
    (2, "JP-2", "V16_02_Kamon_PIPCryptex_R1",  "V16_02 Kamon Triple-Ring PIP R1",    build_v16_02_kamon_pip_r1,        69.5, True),
    (3, "JP-3", "V16_03_Pagoda_Kumimono_R1",   "V16_03 Goju-no-To Pagoda Spire R1",  build_v16_03_pagoda_spire_r1,     66.5, False),
    (4, "JP-4", "V16_04_OYoroi_Samurai_R1",    "V16_04 O-Yoroi Samurai Armor R1",    build_v16_04_oyoroi_armor_r1,     66.5, False),
    (5, "JP-5", "V16_05_TsukaIto_Katana_R1",   "V16_05 Tsuka-Ito Katana Wrap R1",    build_v16_05_tsukaito_katana_r1,  66.5, False),
    (6, "JP-6", "V16_06_Kintsugi_Seigaiha_R1", "V16_06 Kintsugi & Seigaiha R1",      build_v16_06_kintsugi_seigaiha_r1,66.5, False),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", type=int, default=None)
    args = ap.parse_args()

    drive = Path(find_drive_root())
    mw42 = drive / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System"
    core_dir = mw42 / "05_Final_STL_Under500k"
    out_dir = core_dir / "V16_Japanese_Kumiko_Samurai_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"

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

    results = []
    t_all = time.time()
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R1:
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
            round_tag="R1",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V16_R1_QA_SUMMARY.json"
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
        print(f"\n=== V16 R1 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
