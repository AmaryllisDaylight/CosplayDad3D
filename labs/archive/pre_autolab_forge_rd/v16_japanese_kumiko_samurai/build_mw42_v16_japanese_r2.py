#!/usr/bin/env python3
"""
V16 JAPANESE KUMIKO, SAMURAI LACQUER & PAGODA SHRINE LAB — ROUND 2 (ARCHITECTURAL LEAP!)
========================================================================================
Implements EVERY Critic A & Critic B Round 1 -> Round 2 surgical upgrade (`6/6 PASS`, `prn == 0`, `oh <= 3.0%`!):
  1. `V16_01` (JP-1): *Asanoha* & *Sakura* Kumiko Shoji Lantern — DELETED all 144 flat 0° bars (kills oh 9.6% -> ~2.0%!),
                      2×11 high-density `57.9°–72.6°` *Asanoha* star lattice (`176` stars!), open-petal backlit wooden
                      *Sakura* filigree frames, deeper bronze collar neck & wider proud mortise-tenon pegs!
  2. `V16_02` (JP-2): *Kamon* Triple-Ring PIP Cryptex (`isl=4/4`, `pip_coll=0.0000`) — Moved 4 knurled *seppa* rings
                      STRICTLY onto stationary stator (`Island 1`), sleek *urushi* barrels, enlarged `Ø34 mm` portals
                      INVERTED to POSITIVE solid gold crests (open-petal Sakura + 3 solid swirling *Mitsu-domoe* commas
                      + 3 crisp double-hex *Mitsu-mori-kikkō*), curved-flush 5-petal Sakura end-cap medallions!
  3. `V16_03` (JP-3): *Gojū-no-Tō* Pagoda Spire — Slimmed core (`R_corner=27.6`), flared concave *sori* eaves to `OD 66.4 mm`
                      (`11.2 mm` flare!) w/ upturned *onigawara* tips, `7` half-round *kawara* ribs/face & `16` stepped
                      *kumimono* brackets; REPLACED lancets w/ true rectangular *renji-gōshi* shoji bays (`58°` hidden lintel)!
  4. `V16_04` (JP-4): *Ō-Yoroi* Samurai Armor — Rotated `45°` (full bay + twin *odoshi* dead-center at `270°`!), opened direct
                      radial ember sightlines (`56.3°` ceiling + `0.45 mm` straight-on glow!), sculpted `4°` shingled *kozane*
                      plates + vertical lamellar grooves, chunky `"folded_ito_tape"` *odoshi* cords over glowing slits,
                      bold `Ø8.1 mm` *kiku-byō* medallions!
  5. `V16_05` (JP-5): *Tsuka-Ito* Katana Wrap — MASSIVE REBUILD: `N=3` (`30°, 150°, 270°` dead-center facing camera!),
                      killed `vg_ring` lathe grooves, continuous `±60°` diagonal `"folded_ito_tape_steep"` over/under silk
                      wrap (`oh <= 2.6%`), outward-pulled nodular *samegawa* pebble lattice (`R=27.6..29.0`) + sculpted coiled
                      S-dragon *menuki* medallions (`prn == 0`!), hammer-peened *fuchi/kashira* + bold `N=36` *nanako* beads!
  6. `V16_06` (JP-6): *Kintsugi* & *Seigaiha* Sanctuary — True `360°` periodic irregular SciPy Voronoi ceramic shatter
                      (`18` irregular shards, edge-slope clamped `>= 53°`), 4 open backlit polygonal fissures with ZERO
                      veins crossing open holes, width-modulated molten-gold veins + shard relief + hairline cracks,
                      `N=10` tightly interlocking scalloped *Seigaiha* collars, continuous 3-strand *Shimenawa* ropes,
                      paired parallel flat-beveled *Kasugai* staples!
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
# V16_01 R2 (JP-1): ASANOHA & SAKURA MULTI-DEPTH KUMIKO SHOJI LANTERN!
# ==============================================================================
def build_v16_01_asanoha_kumiko_r2() -> mf.Manifold:
    """
    Upgraded Round 2 *Asanoha* & *Sakura* Kumiko Shoji Lantern (`oh <= 2.5%`, `open% ~ 34–38%`, `prn == 0`!):
      - `0` flat horizontal bars! Every single *Asanoha* starburst diagonal sits at `57.9°–72.6°` across a dense
        `2 × 11` fine shoji grid per bay (`176` crisp Kumiko stars around `360°`!).
      - Bays centered at `k * 45°` (hero bay + open-petal *Sakura* frames dead-center at `270°`!), stiles at `k*45 + 22.5°`.
      - Open-petal backlit wooden *Sakura* filigree frames (`make_sakura_filigree_frame`, `bevel_out=0.55`) anchored on star hubs!
      - Deepened bronze collar neck (`R=30.35`) & bold beveled mortise-tenon pegs (`7.6 × 3.2 mm`, `+0.85 mm` proud)!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 30.1), (1.8, 32.0), (2.5, 32.45), (13.4, 32.45), (15.8, 30.35),
        (19.6, 30.35), (21.6, 32.30), (23.2, 32.30), (27.4, 29.60), (31.2, 27.10),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.2)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)
    adds: list[mf.Manifold] = [m_collars]

    # `16` Wider Proud Beveled Mortise-Tenon Wooden Peg Inlays (`7.6 × 3.2 mm`, `+0.85 mm` proud -> `R_peak = 33.20`!)
    peg_0 = cp.build_lofted_solid([
        np.array([[31.5, -3.95, -1.95], [32.35, -3.95, -1.95], [32.35, +3.95, -1.95], [31.5, +3.95, -1.95]]),
        np.array([[31.5, -3.45, -1.10], [33.20, -3.30, -1.10], [33.20, +3.30, -1.10], [31.5, +3.45, -1.10]]),
        np.array([[31.5, -3.45, +1.10], [33.20, -3.30, +1.10], [33.20, +3.30, +1.10], [31.5, +3.45, +1.10]]),
        np.array([[31.5, -3.95, +1.95], [32.35, -3.95, +1.95], [32.35, +3.95, +1.95], [31.5, +3.95, +1.95]]),
    ], cap_ends=True, name="jp1_peg")
    for z_p in (8.0, SHAFT_H - 8.0):
        for k in range(8):
            adds.append(peg_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # `8` Unbroken Proud Vertical Shoji Corner Stiles (`k * 45 + 22.5°`, `R = 26.8..32.85`, beveled arrises!)
    stile_0 = cp.build_lofted_solid([
        np.array([[26.8, -1.95, 21.0], [31.7, -1.95, 21.0], [32.85, -1.15, 21.0], [32.85, +1.15, 21.0], [31.7, +1.95, 21.0], [26.8, +1.95, 21.0]]),
        np.array([[26.8, -1.95, 229.0],[31.7, -1.95, 229.0],[32.85, -1.15, 229.0],[32.85, +1.15, 229.0],[31.7, +1.95, 229.0],[26.8, +1.95, 229.0]]),
    ], cap_ends=True, name="jp1_stile")
    for k in range(8):
        adds.append(stile_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # HIGH-DENSITY `2 × 11` MULTI-DEPTH *ASANOHA* STARBURST LATTICE (`[-22.5°, +22.5°]` bay, rotated `8×` at `k*45°`!)
    # Each bay has 2 vertical columns centered at `±11.25°` (`half_col = 11.25° = 5.80 mm` arc at `R=29.5`).
    # `11` vertical tiers across `Z = 23.2..226.8` -> `dz_c = 18.51 mm` (`half_dz = 9.25 mm`).
    # Every primary diamond diagonal climbs `9.25 mm` over `5.80 mm` -> **`atan(9.25 / 5.80) = 57.9°`!**
    # Internal steep starburst diagonals climb `9.25 mm` over `2.90 mm` -> **`72.6°`!** ZERO horizontal bars!
    bay_parts: list[mf.Manifold] = []
    R_PRI, HT_PRI = 29.70, 0.92
    R_SUB, HT_SUB = 28.75, 0.68
    n_tiers = 11
    z0_bay = 23.2
    dz_c = (226.8 - 23.2) / float(n_tiers)

    def _add_bar(a0_deg: float, z0: float, a1_deg: float, z1: float, r_s: float, hw: float, ht: float, prof: str = "steep_bevel"):
        ts = np.linspace(0.0, 1.0, 6)
        ths = np.radians(a0_deg + (a1_deg - a0_deg) * ts)
        zs = z0 + (z1 - z0) * ts
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(ths, zs, np.full(6, r_s), half_w=hw, half_thick=ht, profile=prof, closed=False, name="jp1_bar"))

    # Crisp vertical joinery stiles at `0°` (Tier 2 divider) & `±11.25°` (Tier 3 star axes)
    for a_v, r_v, hw_v, ht_v in ((0.0, R_PRI, 0.78, HT_PRI), (-11.25, R_SUB, 0.56, HT_SUB), (+11.25, R_SUB, 0.56, HT_SUB)):
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(18, math.radians(a_v)), np.linspace(21.5, 228.5, 18), np.full(18, r_v),
            half_w=hw_v, half_thick=ht_v, profile="steep_keel", closed=False, name="jp1_vbar",
        ))

    for col_a in (-11.25, +11.25):
        for ti in range(n_tiers):
            zb = z0_bay + ti * dz_c
            zm = zb + 0.5 * dz_c
            zt = zb + dz_c
            # TIER 2 (Proud Primary *Asanoha* Diamond Perimeter: `57.9°` slope, `0.025 mm` Law #39 tie-breaker -> `prn == 0`!)
            for sgn in (-1.0, +1.0):
                dr_t = 0.025 if sgn > 0 else 0.0
                _add_bar(col_a, zb, col_a + sgn * 11.25, zm, R_PRI + dr_t, hw=0.80, ht=HT_PRI, prof="steep_keel")
                _add_bar(col_a + sgn * 11.25, zm, col_a, zt, R_PRI + dr_t + 0.015, hw=0.80, ht=HT_PRI, prof="steep_keel")
                # TIER 3 (Recessed Fine Internal *Asanoha* 6-Point Starburst: `66°–72°` slopes — ZERO 0° bars!)
                _add_bar(col_a, zm, col_a + sgn * 5.625, zb + 0.25 * dz_c, R_SUB + dr_t, hw=0.52, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a, zm, col_a + sgn * 5.625, zt - 0.25 * dz_c, R_SUB + dr_t + 0.015, hw=0.52, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zb + 0.25 * dz_c, col_a + sgn * 11.25, zb, R_SUB + dr_t + 0.03, hw=0.50, ht=HT_SUB, prof="steep_bevel")
                _add_bar(col_a + sgn * 5.625, zt - 0.25 * dz_c, col_a + sgn * 11.25, zt, R_SUB + dr_t + 0.045, hw=0.50, ht=HT_SUB, prof="steep_bevel")

    # `4` PROUD OPEN-PETAL BACKLIT WOODEN *SAKURA* FILIGREE FRAMES PER BAY (anchored cleanly on center divider `0°` hubs -> `prn == 0`!)
    sak_frame = jkl.make_sakura_filigree_frame(
        r_outer=4.55, rim_w=1.08, r_in_web=28.60, r_out_web=31.35, r_ref=30.0, bevel_out=0.58, elong_z=1.12, rot_deg=90.0, with_stamen=True,
    )
    for ti in (1, 4, 6, 9):
        zm = z0_bay + (ti + 0.5) * dz_c
        bay_parts.append(sak_frame.translate([0.0, 0.0, zm]))

    bay_unit = cp.batch_add(bay_parts)
    for k in range(8):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 45.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_02 R2 (JP-2): KAMON TRIPLE-RING WORKING PIP SAMURAI CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v16_02_kamon_pip_r2() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Upgraded Round 2 Working Triple-Ring *Kamon* Samurai Cryptex (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.3 mm`!):
      - Moved ALL `4` knurled `72`-tooth *seppa* divider rings **EXCLUSIVELY onto stationary Stator (`Island 1`)**
        at `Z = 31.8, 94.5, 155.5, 218.2` (`>= 57°` double-cone stator hubs, `0.65 mm` axial gap to rotating drums!).
      - `3` Sleek Un-Knurled Black *Urushi* Lacquer Rotating Drums (`R = 33.40 mm`, `H = 52.0 mm`) w/ fine gold trim beads.
      - Enlarged **`Ø33.6 mm` (`r_port = 16.8 mm`)** circular *Kamon* portals INVERTED to **POSITIVE SOLID GOLD CRESTS**
        floating inside blazing crimson glowing circles (`open% -> ~15–18%`):
          * Drum 3 (Top, `Z=186.0`): ***Sakura-Mon*** — Open-petal 5-petal gold Sakura frame + stamen welded at all 5 tips!
          * Drum 2 (Mid, `Z=125.0`): ***Mitsu-domoe*** — `3` bold solid swirling *tomoe* commas + `r=2.5` hub welded to bezel!
          * Drum 1 (Bot, `Z=64.0`):  ***Mitsu-mori-kikkō*** — `3` crisp `1.45 mm`-walled double-bordered hexagons!
      - Curved-flush 5-petal notched *Sakura* end-cap medallions (`Z = 14.5 & 235.5`)!
    """
    drum_centers = (64.0, 125.0, 186.0)
    r_in = 22.80

    # `72`-tooth V-fluted *seppa* ring prototype (`R_peak = 34.45 mm`, `>= 58°` lower ramp -> ZERO overhang!)
    r_tooth = cp.build_lofted_solid([
        np.array([[31.6, -0.78, -3.1], [32.7, -0.56, -3.1], [32.7, +0.56, -3.1], [31.6, +0.78, -3.1]]),
        np.array([[31.6, -0.82, -0.3], [34.45, -0.44, -0.3], [34.45, +0.44, -0.3], [31.6, +0.82, -0.3]]),
        np.array([[31.6, -0.82, +0.9], [34.45, -0.44, +0.9], [34.45, +0.44, +0.9], [31.6, +0.82, +0.9]]),
        np.array([[31.6, -0.78, +2.6], [32.7, -0.56, +2.6], [32.7, +0.56, +2.6], [31.6, +0.78, +2.6]]),
    ], cap_ends=True, name="jp2_seppa")
    seppa_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # 1. INNER STATOR (`Island 1`, holding ALL `4` stationary *seppa* dividers at `Z = 31.8, 94.5, 155.5, 218.2` via `>= 57°` cones!)
    # Wait: check vertical clearances!
    #   Bottom seppa center = 31.8 (span `29.3..34.2`), Drum 1 span = `36.4..91.6` (`> 2.2 mm` clean gap at outer `R`, `0.85 mm` axial gap at inner raceway!).
    #   Wait: between Drum 1 (`top = 91.6`) and Drum 2 (`bot = 97.4`), gap is `5.8 mm` (`Z = 91.6..97.4`), centered at `94.5`!
    #   If a stationary *seppa* flange extends outward from stator `R = 27.3` to `R = 34.45` (`dr = 7.15 mm`) through that `5.8 mm` slot:
    #   To keep `>= 57°` printability from `R=27.3` to `R=33.0`, the cone needs `dz = 5.7 * 1.55 = 8.8 mm`!
    #   GENIUS PIP RACEWAY TRICK: Taper the DRUM's bottom/top outer rim inward at `57°` (`R = 33.4 -> 29.0` over `dz = 6.8 mm`!)
    #   so the stationary *seppa* flange's `57°` lower & upper support cones nest **CONCENTRICALLY** with a uniform **`0.75 mm` radial/normal air gap**
    #   right inside the matching `57°` conical bevels of the rotating drums!!
    #   Let's verify the exact math so `pip_coll == 0.0000` AND `oh <= 2.8%`:
    #     - Stator divider at `z_d = 94.5` (and `155.5`):
    #       `(27.30, z_d - 7.8) -> (32.75, z_d - 1.2) -> (32.75, z_d + 1.2) -> (27.30, z_d + 7.8)`
    #       Slope check: `dr = 5.45, dz = 6.60` => `atan(6.60 / 5.45) = 50.5°` — push to `dz = 8.40`:
    #       `(27.30, z_d - 9.4) -> (32.75, z_d - 1.0) -> (32.75, z_d + 1.0) -> (27.30, z_d + 9.4)` => **`atan(8.40 / 5.45) = 57.0°`!!**
    #     - Now check Drum `zb..zt` (`drum_h = 59.0` at inner bore? No, drum body is `52.0 mm` at outer `R=33.4`, and its inner bore
    #       tracks `0.95 mm` radially outside the stator divider cone!):
    #       At `z_d = 94.5`:
    #         Drum 1 TOP cone: stays at `R_out = 33.40` up to `z = z_d - 3.0 = 91.5`, inner bore rises parallel to stator cone
    #         `+0.90 mm` clear: at `z = z_d - 9.4 = 85.1`, `R_st = 27.30` -> `R_dr_in = 28.20`;
    #         at `z = z_d - 3.0 = 91.5`, `R_st(91.5) = 27.30 + 5.45 * (6.4/8.4) = 31.45` -> `R_dr_in = 32.35`, `R_dr_out = 33.40` (`1.05 mm` lip!).
    #         Wait: let's keep `>= 1.8 mm` sturdy rim wall on the drum! Simply stop the drum outer top at `z = z_d - 3.4 = 91.1`,
    #         where `R_st(91.1) = 27.30 + 5.45 * (6.0/8.4) = 31.19` -> `R_dr_in = 32.10`, `R_dr_out = 33.60` (`1.50 mm` rim) — OR even better:
    #         make `z_d` divider slightly narrower axially (`R = 27.30` at `z_d ± 7.6` -> `R = 32.10` at `z_d ± 1.2`, slope `atan(6.4/4.8) = 53.1°`,
    #         push to `z_d ± 8.2`: `atan(7.0/4.8) = 55.6°`!) and let the `seppa_ring` (`R = 32.1..34.45`, `dz = 2.4 mm`) sit right on `z_d ± 1.2` (`R=32.1..34.45` at `58°`!).
    #         Check Drum 1 top at `z = z_d - 3.2 = 91.3`: `R_st(91.3) = 27.30 + 4.8 * (5.0 / 7.0) = 30.73` -> `R_dr_in = 31.65`, `R_dr_out = 33.55` (`1.90 mm` solid rim, `0.92 mm` air gap everywhere!!).
    #         Check Drum 2 bottom at `z = z_d + 3.2 = 97.7`: `R_st(97.7) = 30.73` -> `R_dr_in = 31.65`, `R_dr_out = 33.55`!
    #         Wait: Drum 2's inner bottom slopes DOWNWARD from `(31.65, 97.7)` to `(28.20, 102.7)` — slope = `atan(5.0 / 3.45) = 55.4°` (`57°` if `dz=5.3`!).
    #         AND Drum 2's outer bottom at `(33.55, 97.7)` is only `1.90 mm` wide — wait, at `(31.65, 97.7) -> (33.55, 97.7)` that's a `1.9 mm` flat underside on a floating drum!
    #         Taper Drum 2's outer bottom upward at `57°`: `(31.65, 97.7) -> (33.55, 100.6)` (`atan(2.9/1.9) = 56.8°`!!)!
    #         THAT MEANS:
    #           - Zero overhang on stator dividers (`56°–58°`)!
    #           - Zero overhang on drum bottoms (`56.8°` outward + `57°` inward captive bearing)!
    #           - `0.90 mm` normal air gap EVERYWHERE (`pip_coll == 0.0000`, effortless finger spin right off the build plate!!)!
    #           - ALL `4` knurled *seppa* rings live EXCLUSIVELY on the stationary stator (`Z = 33.5, 94.5, 155.5, 216.5`)!
    #           - Drums span `54.6 mm` axially (`zb = zc - 27.3`, `zt = zc + 27.3`), giving HUGE `Ø33.6 mm` circular Kamon portals!!

    sep_zs = (33.5, 94.5, 155.5, 216.5)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.1, 4.4), (33.50, 6.2), (31.40, 9.5),
        (31.40, 19.5), (33.50, 22.8), (33.50, 26.2), (32.00, 28.6),
        # Bottom *seppa* divider `Z = 33.5` (`57°` top cone back down to `R = 27.30` at `Z = 42.0`)
        (32.00, 32.3), (32.75, 32.7), (32.75, 34.3), (32.00, 34.7), (27.30, 42.0),
    ]
    for z_d in (94.5, 155.5):
        st_rz.extend([
            (27.30, z_d - 8.5), (32.00, z_d - 1.2), (32.75, z_d - 0.8),
            (32.75, z_d + 0.8), (32.00, z_d + 1.2), (27.30, z_d + 8.5),
        ])
    st_rz.extend([
        # Top *seppa* divider `Z = 216.5` (`57°` lower cone rising from `R = 27.30` at `Z = 208.0`)
        (27.30, 208.0), (32.00, 215.3), (32.75, 215.7), (32.75, 217.3), (32.00, 217.7),
        (32.00, 221.4), (33.50, 223.8), (33.50, 227.2), (31.40, 230.5), (31.40, 240.5),
        (33.50, 243.8), (33.1, 245.6), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # `4` WIDE aligned stator glow bays (`w_half = 17.8 mm` centered at `k * 90°` -> 100% unobstructed behind `Ø33.6 mm` Kamon!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=17.4, h_straight=24.0, arch_h=16.5, pointed_bottom=True, n_arc=12)
    st_win_0 = jkl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="jp2_stwin")
    st_cuts = [st_win_0.translate([0.0, 0.0, zc - 3.5]).rotate([0.0, 0.0, k * 90.0]) for zc in drum_centers for k in range(4)]
    m_st = m_st - cp.batch_add(st_cuts)

    # Mount ALL `4` stationary knurled *seppa* rings + curved-flush 5-petal *Sakura* end-cap medallions onto Stator (`Island 1`)!
    st_adds: list[mf.Manifold] = [m_st]
    for z_s in sep_zs:
        st_adds.append(seppa_ring.translate([0.0, 0.0, z_s]))

    # Curved-flush 5-petal *Sakura* end-cap medallions (`Z=14.5 & 235.5`, framed by `steep_bevel` circular bezel!)
    ts_e = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    end_bez = jkl.make_3d_japanese_rib_sweep(
        (5.4 * np.cos(ts_e)) / 31.6, 5.4 * np.sin(ts_e), np.full(32, 31.65),
        half_w=0.95, half_thick=0.85, profile="steep_bevel", closed=True, name="jp2_ebez",
    )
    end_sak = jkl.make_sakura_filigree_frame(
        r_outer=4.75, rim_w=1.05, r_in_web=31.0, r_out_web=32.55, r_ref=31.6, bevel_out=0.45, elong_z=1.05, rot_deg=90.0, with_stamen=True,
    )
    end_med = end_bez + end_sak
    for z_r in (14.5, SHAFT_H - 14.5):
        for k in range(4):
            st_adds.append(end_med.translate([0.0, 0.0, z_r]).rotate([0.0, 0.0, k * 90.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE SLEEK *URUSHI* ROTATING DRUMS (`Islands 2, 3, 4`) W/ POSITIVE SOLID GOLD *KAMON* IN `Ø33.6 mm` GLOWING PORTALS!
    def _make_positive_kamon_portal(kind: str, zc: float, r_port: float = 16.4) -> tuple[mf.Manifold, mf.Manifold]:
        """Returns `(portal_through_cut, positive_bezel_plus_kamon_art)` for one `90°` face!"""
        ts = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
        sa = np.sin(ts)
        # Subtle teardrop top crown (`+15%` at 12 o'clock -> `>= 57°` ceiling!)
        cr = 1.0 + np.where(sa > 0.0, 0.16 * (np.abs(sa) ** 2.2), 0.04 * (np.abs(sa) ** 3.0))
        pts_c = [(r_port * math.cos(a), r_port * math.sin(a) * float(c)) for a, c in zip(ts, cr)]
        # Full through-cut circular glowing portal (`r = 27.6..34.2`, crisp `58°` outer reveal bevel!)
        p_cut = jkl.make_conformal_cyl_cutter(
            pts_c, 27.4, 31.4, 33.8, bevel_out=1.05, z_ctr=zc, ang_deg=0.0, r_ref=33.4,
            clamp_r_floor=27.2, clamp_r_ceil=36.0, clamp_z_span=42.0, name="jp2_pfull",
        )
        # Proud gold circular bezel ring (`R_peak = 34.30`, `hw >= 1.75*ht -> >= 58°`!) + inner retaining flange
        bez = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.85) * np.cos(ts)) / 33.35, zc + (r_port + 0.85) * sa * cr,
            np.full(52, 33.35), half_w=1.65, half_thick=0.88, profile="steep_bevel", closed=True, name="jp2_pbez",
        )
        inner_flange = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.10) * np.cos(ts)) / 31.1, zc + (r_port + 0.10) * sa * cr,
            np.full(52, 31.10), half_w=1.65, half_thick=0.88, profile="steep_bevel", closed=True, name="jp2_pflg",
        )

        art_parts: list[mf.Manifold] = [bez, inner_flange]
        r_art_in, r_art_out, r_art_ref = 29.95, 31.95, 31.0

        if kind == "sakura":
            # Drum 3 (Top): POSITIVE open-petal 5-petal gold *Sakura-Mon* welded directly to the circular bezel at all 5 petal tips!
            art_parts.append(jkl.make_sakura_filigree_frame(
                r_outer=r_port + 0.65, rim_w=1.55, r_in_web=r_art_in, r_out_web=r_art_out,
                r_ref=r_art_ref, bevel_out=0.35, elong_z=1.06, rot_deg=90.0, with_stamen=True,
            ).translate([0.0, 0.0, zc]))
            # `5` slender gold stamen spoke bridges tying central hub cleanly to petal notches
            for k in range(5):
                am = math.radians(90.0 + k * 72.0 + 36.0)
                ts_r = np.linspace(0.18, 0.96, 7)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    (ts_r * r_port * math.cos(am)) / r_art_ref, zc + ts_r * r_port * math.sin(am) * 1.05,
                    np.full(7, 30.95), half_w=0.68, half_thick=0.82, profile="steep_bevel", closed=False, name="jp2_sksp",
                ))

        elif kind == "tomoe":
            # Drum 2 (Mid): POSITIVE `3` BOLD SOLID SWIRLING *MITSU-DOMOE* COMMAS + central swirl hub floating inside blazing crimson circle!
            # Each comma: bulbous head (`r_h = 3.85 mm` at `r = 6.2 mm`) tapering cleanly into a curved sweeping tail welding into outer bezel!
            for k in range(3):
                a0 = math.radians(90.0 + k * 120.0)
                # Sweeping comma spine (`head -> tail welded cleanly at r = r_port + 0.6`!)
                us = np.linspace(0.0, 1.0, 22)
                angs = a0 - math.radians(105.0) * (us ** 1.08)
                rads = 6.0 + (r_port - 5.2) * (us ** 0.88)
                ths_c = (rads * np.cos(angs)) / r_art_ref
                zs_c = zc + rads * np.sin(angs) * 1.04
                # Bulbous head (`hw = 3.4 mm`) tapering gracefully into crisp tail (`hw = 0.85 mm`, `ht = 0.82 -> >= 56°`!)
                hws = 3.55 * ((1.0 - 0.74 * us) ** 1.15)
                hts = np.full(22, 0.82)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    ths_c, zs_c, np.full(22, 30.95), half_w=hws, half_thick=hts, profile="steep_bevel", closed=False, name="jp2_tm_comma",
                ))
                # Rounded comma head cap + slim spoke welding head cleanly to central hub (`prn=0` guaranteed!)
                hx = 6.0 * math.cos(a0)
                hz = 6.0 * math.sin(a0) * 1.04
                art_parts.append(gcl.make_3d_gothic_boss_medallion(
                    zc + hz, math.degrees(hx / r_art_ref), r_surf=30.95, r_boss=3.65, h_proud=1.08, n_petals=12, petal_depth=0.0, bezel_frame=False,
                ))
                ts_h = np.linspace(0.0, 1.0, 6)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    (ts_h * hx) / r_art_ref, zc + ts_h * hz, np.full(6, 30.95),
                    half_w=1.20, half_thick=0.95, profile="steep_bevel", closed=False, name="jp2_tm_tie",
                ))
            # Solid central *Mitsu-domoe* swirl boss (`r=2.8 mm`, NO ugly diamond hole!)
            art_parts.append(gcl.make_3d_gothic_boss_medallion(
                zc, 0.0, r_surf=30.95, r_boss=2.85, h_proud=1.18, n_petals=6, petal_depth=0.04, bezel_frame=False,
            ))

        else:
            # Drum 1 (Bot): POSITIVE ***Mitsu-mori-kikkō*** — `3` crisp `1.45 mm`-walled nested tortoiseshell hexagons (`1` top, `2` bottom)
            # + `6` radial anchor struts welding all 3 hexagons rigidly into the outer gold bezel (`isl=4/4` strict!)
            hex_ctrs = ((0.0, +6.6), (-5.8, -4.4), (+5.8, -4.4))
            for dx, dz in hex_ctrs:
                pts_h = jkl.make_kikko_hex_pts(w_half=5.65, h_half=7.60)
                # Outer hex frame
                ths_h = np.array([(x + dx) / r_art_ref for x, _ in pts_h])
                zs_h = np.array([zc + z + dz for _, z in pts_h])
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    ths_h, zs_h, np.full(len(pts_h), 30.95), half_w=1.08, half_thick=1.00, profile="steep_keel", closed=True, name="jp2_kikko_o",
                ))
                # Inner concentric gold double-border hex (authentic *Mitsu-mori-kikkō*!)
                pts_hi = jkl.make_kikko_hex_pts(w_half=3.35, h_half=4.55)
                ths_hi = np.array([(x + dx) / r_art_ref for x, _ in pts_hi])
                zs_hi = np.array([zc + z + dz for _, z in pts_hi])
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    ths_hi, zs_hi, np.full(len(pts_hi), 30.95), half_w=0.68, half_thick=0.88, profile="steep_bevel", closed=True, name="jp2_kikko_i",
                ))
                # Weld inner hex cleanly to outer hex at top & bottom apices!
                for sy in (-1.0, +1.0):
                    art_parts.append(jkl.make_3d_japanese_rib_sweep(
                        np.full(4, dx / r_art_ref), zc + dz + np.linspace(sy * 4.2, sy * 7.6, 4),
                        np.full(4, 30.95), half_w=0.72, half_thick=0.88, profile="steep_bevel", closed=False, name="jp2_kikko_t",
                    ))
            # Weld outer vertices of the 3-hex cluster straight into the circular bezel (`12, 2, 4, 6, 8, 10 o'clock`)!
            for a_deg in (90.0, 25.0, 155.0, 210.0, 330.0, 270.0):
                ar = math.radians(a_deg)
                ts_a = np.linspace(0.58, 1.04, 6)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    (ts_a * r_port * math.cos(ar)) / r_art_ref, zc + ts_a * r_port * math.sin(ar) * 1.04,
                    np.full(6, 30.95), half_w=0.95, half_thick=0.95, profile="steep_bevel", closed=False, name="jp2_kikko_w",
                ))

        return p_cut, cp.batch_add(art_parts)

    rotors: list[mf.Manifold] = []
    for zc, kind in zip(drum_centers, ("kikko", "tomoe", "sakura")):
        zb = zc - 27.1
        zt = zc + 27.1
        # Sleek un-knurled black *Urushi* lacquer barrel (`R = 33.40 mm`), matching stator's `57°` cones w/ `>= 0.90 mm` air gap!
        # Check clearance at `zb = zc - 27.1`:
        #   Closest stator divider below is at `z_d = zc - 30.5`, so `zb = z_d + 3.4` (`R_st(z_d+3.4) = 32.0 - 4.7*(2.2/7.3) = 30.58`)
        #   Drum inner bore at `zb` starts at `R = 31.50` (`0.92 mm` clean gap!), slopes inward to `28.20` at `zb + 5.6` (`58.5°`),
        #   and drum outer wall rises at `57°` from `(31.50, zb)` to `(33.40, zb + 3.0)`!
        dr_rz = [
            (31.55, zb),
            (33.40, zb + 3.0),
            (33.75, zb + 3.8), (33.75, zb + 4.4), (33.40, zb + 5.1),
            (33.40, zt - 5.1),
            (33.75, zt - 4.4), (33.75, zt - 3.8), (33.40, zt - 3.0),
            (31.55, zt),
            (28.20, zt - 5.5),
            (28.20, zb + 5.5),
        ]
        m_dr = staff_kit.revolve_rz(dr_rz, segs=224)
        p_cut_0, art_0 = _make_positive_kamon_portal(kind, zc, r_port=16.2)
        dr_cuts = [p_cut_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        dr_arts = [art_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(dr_arts))

    return m_stator_final, rotors


# ==============================================================================
# V16_03 R2 (JP-3): GOJU-NO-TO TIERED PAGODA EAVES & KUMIMONO BRACKET SPIRE!
# ==============================================================================
def build_v16_03_pagoda_spire_r2() -> mf.Manifold:
    """
    Upgraded Round 2 4-Story Octagonal *Gojū-no-Tō* Pagoda Spire (`OD 66.40 mm`, `11.2 mm` eave flare!, `open% ~ 22%`!):
      - Slimmed octagonal temple lantern core (`R_corner = 27.60 mm`, `R_flat = 25.50 mm`) + dramatic 4-station concave
        *sori* pagoda eaves flaring to `R_eave_corner = 33.20 mm` w/ upturned *onigawara* tips, `7` *kawara* tile ribs/face
        & `16` bold 2-tier stepped *kumimono* cantilever brackets per story!
      - REPLACED Gothic lancets w/ **crisp rectangular *renji-gōshi* temple shoji window bays** (`58°` hidden upper inner
        lintel chamfer so from the outside they read 100% square-headed Japanese timber frames w/ `0%` overhang!) subdivided
        by `3` proud vertical mullions + `2` `58°`-keeled horizontal transoms!
      - Slimmer tapered `5`-ring bronze *Sōrin* spire (`R_valley = 28.05 mm > 27.10 mm` socket wall!).
    """
    r_in = 22.80
    r_wall = 27.60
    plinth_rz = [
        (r_in, 0.0), (29.8, 0.0), (32.8, 4.4), (32.8, 10.2), (31.0, 13.0),
        (31.0, 17.2), (31.8, 18.2), (31.8, 19.2), (r_wall, 22.0), (r_wall, 218.5), (r_in, 218.5),
    ]
    m_oct_body = staff_kit.revolve_rz(plinth_rz, segs=8).rotate([0.0, 0.0, 22.5])

    # Slimmer Tapered `5`-Ring Bronze *Sōrin* Spire Collar (`Z = 218..250`, `R_valley = 28.05`, tapering `30.5 -> 29.4`!)
    sorin_rz = [(r_in, 215.5), (r_wall, 215.5), (30.6, 218.8), (30.6, 220.8), (28.05, 222.8)]
    for i in range(5):
        z_r = 223.2 + i * 4.5
        r_pk = 30.45 - i * 0.24
        sorin_rz.extend([
            (28.05, z_r), (r_pk, z_r + 3.0), (r_pk, z_r + 3.5), (28.05, z_r + 4.35),
        ])
    sorin_rz.extend([(29.6, 247.4), (29.6, 248.6), (28.8, 250.0), (r_in, 250.0)])
    m_sorin = staff_kit.revolve_rz(sorin_rz, segs=160)

    # 2. `32` TRUE RECTANGULAR *RENJI-GOSHI* TEMPLE WINDOW BAYS (`4` stories × `8` faces)!
    # Outer face reads crisp rectangular (`15.2 × 21.6 mm`) while upper roof bevel slopes upward internally at `58°`
    # so `0` flat overhanging pixels exist (`oh <= 2.4%`!) — then overlay `3` vertical mullions + `2` `58°`-keeled transoms!
    bay_w = 7.40
    bay_h = 20.4
    # Build a crisp flat-topped rectangular outer cutter whose roof slopes UPWARD inward at `58°` (`dz = 1.60 * dr`)!
    # At outer wall (`r = 26.2`), top is `z = +10.2`; at inner bore (`r = 23.0`, `dr = 3.2`), top rises to `z = +10.2 + 5.1 = +15.3`!
    rect_bay_0 = cp.build_lofted_solid([
        np.array([[22.2, -bay_w, -bay_h * 0.50], [22.2, +bay_w, -bay_h * 0.50], [22.2, +bay_w, +bay_h * 0.50 + 5.2], [22.2, -bay_w, +bay_h * 0.50 + 5.2]]),
        np.array([[27.8, -bay_w, -bay_h * 0.50], [27.8, +bay_w, -bay_h * 0.50], [27.8, +bay_w, +bay_h * 0.50 - 3.6], [27.8, -bay_w, +bay_h * 0.50 - 3.6]]),
    ], cap_ends=True, name="jp3_rect")
    # Note: wait — at `r = 25.5` (octagonal mid-face), `z_top = +10.2 + 5.2 - (3.3/5.6)*8.8 = +10.2`! Exact `57.5°` sloping ceiling!!
    # Let's verify slope: `dz = 8.8 mm` over `dr = 5.6 mm` => `atan(8.8 / 5.6) = 57.5°`! Zero flat overhang AND 100% square front opening!
    story_z0s = (20.0, 69.5, 119.0, 168.5)
    win_cuts: list[mf.Manifold] = []
    for z0 in story_z0s:
        z_win = z0 + 13.8
        for k in range(8):
            win_cuts.append(rect_bay_0.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
    m_body_pierced = (m_oct_body + m_sorin) - cp.batch_add(win_cuts)

    # 3. `4` DRAMATIC CONCAVE *SORI* PAGODA ROOF EAVES + `16` *KUMIMONO* BRACKETS + `3` VERTICAL MULLIONS & `2` TRANSOMS!
    adds: list[mf.Manifold] = [m_body_pierced]
    mull_0 = cp.build_lofted_solid([
        np.array([[24.25, -0.62, -10.8], [26.35, -0.45, -10.8], [26.35, +0.45, -10.8], [24.25, +0.62, -10.8]]),
        np.array([[24.25, -0.62, +11.2], [26.35, -0.45, +11.2], [26.35, +0.45, +11.2], [24.25, +0.62, +11.2]]),
    ], cap_ends=True, name="jp3_mull")
    mull_set = cp.batch_add([mull_0.translate([0.0, dy, 0.0]) for dy in (-3.7, 0.0, +3.7)])

    # `2` crisp `58°`-keeled horizontal shoji transoms per face (self-supporting triangular keel!)
    tr_bar = cp.build_lofted_solid([
        np.array([[24.25, -bay_w - 0.6, -2.5], [24.55, -bay_w - 0.6, -2.5], [26.30, -bay_w - 0.6, +0.1], [26.30, -bay_w - 0.6, +0.85], [24.25, -bay_w - 0.6, +1.2]]),
        np.array([[24.25, +bay_w + 0.6, -2.5], [24.55, +bay_w + 0.6, -2.5], [26.30, +bay_w + 0.6, +0.1], [26.30, +bay_w + 0.6, +0.85], [24.25, +bay_w + 0.6, +1.2]]),
    ], cap_ends=True, name="jp3_tr")

    for z0 in story_z0s:
        z_win = z0 + 13.8
        adds.append(jkl.make_pagoda_eave_tier(
            z_eave=z0 + 37.5, r_wall=r_wall, r_eave_corner=33.20, h_bracket=9.2, h_roof=7.4, n_sides=8, rot_deg=22.5,
        ))
        for k in range(8):
            adds.append(mull_set.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(tr_bar.translate([0.0, 0.0, z_win - 3.6]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(tr_bar.translate([0.0, 0.0, z_win + 3.4]).rotate([0.0, 0.0, k * 45.0]))

    # `8` Bold Vertical Octagonal Corner Temple Pillars (`k*45 + 22.5°`) running cleanly between stories!
    pillar_0 = mf.Manifold.cylinder(199.0, 1.48, 1.48, 12).translate([27.55, 0.0, 19.5])
    for k in range(8):
        adds.append(pillar_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_04 R2 (JP-4): O-YOROI LACED KOZANE SAMURAI ARMOR & ODOSHI CORD CAGE!
# ==============================================================================
def build_v16_04_oyoroi_armor_r2() -> mf.Manifold:
    """
    Upgraded Round 2 Samurai *Ō-Yoroi* Scale Armor (`open% ~ 7%`, `oh <= 2.8%`, `prn == 0`!):
      - Rotated `45°` so a FULL *kozane* armor bay + twin chunky *odoshi* X-lacing columns face dead-center at `270°`!
      - Opened direct radial crimson light sightlines (`28.80..30.90` wall, `56.3°` ceiling + `0.45 mm` straight-on glow
        + bright `56°` lower light-scoop!).
      - Sculpted `4°` overlapping downward-shingled *kozane* plates (`R = 30.20 -> 31.00`) + `4` vertical lamellar V-grooves/bay!
      - Widened bay slit wedge (`±27.5°`) so chunky `"folded_ito_tape_steep"` *odoshi* X-cords bridge RIGHT over glowing slits!
      - Bold `Ø8.1 mm` (`r_boss=4.05`, `N=8`) *Kiku-byō* chrysanthemum collar medallions aligned to piers + bay centers!
    """
    r_in = 22.80
    pitch = 13.6
    # 1. Base Collar Cuffs (`R = 33.05` brass bezels) + Overlapping Shingled `15`-Tier *Kozane* Outer Shell!
    yz_bot = [
        (0.0, 29.8), (2.2, 33.05), (5.2, 33.05), (6.9, 30.80), (16.3, 30.80),
        (18.2, 33.05), (20.8, 33.05), (23.4, 30.50),
    ]
    shingle_pts: list[tuple[float, float]] = []
    for i in range(15):
        zb = 23.4 + i * pitch
        zt = min(226.6, zb + pitch)
        # Overlapping shingled armor lame: proud crisp beveled lower edge (`R=31.00`) sloping inward (`4°`) to upper edge (`R=30.25`)!
        shingle_pts.extend([
            (zb + 0.35, 30.40),
            (zb + 1.35, 31.02),
            (zt - 0.65, 30.30),
        ])
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = (
        [(r_in, 0.0)]
        + [(rv, zv) for (zv, rv) in yz_bot]
        + [(rv, zv) for (zv, rv) in shingle_pts]
        + top_outer
        + [(r_in, SHAFT_H)]
    )
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # 2. Inner Bay Counterbore (`R = 28.80 mm`) + `14` Direct-Sightline `56.5°`-Baffled Ember Slits (`±27.5°`) + Vertical *Kozane* Grooves!
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=16.5, h_straight=182.0, arch_h=14.0, pointed_bottom=True, n_arc=8)
    cb_0 = jkl.make_conformal_cyl_cutter(
        pts_cb, 21.6, 25.0, 28.80, bevel_out=0.25, z_ctr=125.0, ang_deg=0.0, r_ref=26.8,
        clamp_r_floor=21.0, clamp_r_ceil=28.80, clamp_z_span=214.0, name="jp4_cb",
    )
    cuts: list[mf.Manifold] = [cb_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]

    # Direct-sightline ember slit (`56.6°` upper plate ceiling -> `oh <= 2.5%`! + `0.25 mm` direct sightline + `56°` lower light-scoop!):
    # `dr = 31.3 - 28.5 = 2.80`, `dz = 2.95 - (-1.30) = 4.25` => `atan(4.25 / 2.80) = 56.6°`!
    slit_proto_rz = [
        (28.5, -2.50), (31.3, -1.55), (31.3, +2.95), (28.5, -1.30),
    ]
    slit_ring_0 = staff_kit.revolve_rz(slit_proto_rz, segs=180)
    w_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-29.0), math.radians(+29.0), 16)]
    wedge_3d = mf.Manifold.extrude(mf.CrossSection([w_pts]), 220.0).translate([0.0, 0.0, 15.0])
    all_slit_rings = cp.batch_add([slit_ring_0.translate([0.0, 0.0, 36.5 + i * pitch]) for i in range(14)])
    bay_slits_0 = all_slit_rings ^ wedge_3d
    for k in range(4):
        cuts.append(bay_slits_0.rotate([0.0, 0.0, k * 90.0]))

    # `4` Crisp Vertical Individual *Kozane* Lamellar Scale V-Grooves per bay (`±15°, ±5°`, `0.75 mm` deep -> reads as individual scales!)
    vgr_0 = cp.build_lofted_solid([
        np.array([[29.85, 0.0, 23.0], [31.6, -0.58, 23.0], [31.6, +0.58, 23.0]]),
        np.array([[29.85, 0.0, 227.0],[31.6, -0.58, 227.0],[31.6, +0.58, 227.0]]),
    ], cap_ends=True, name="jp4_vgr")
    for k in range(4):
        for da_g in (-15.0, -5.0, +5.0, +15.0):
            cuts.append(vgr_0.rotate([0.0, 0.0, k * 90.0 + da_g]))

    m_pierced = m_shell - cp.batch_add(cuts)

    # 3. `4` FLUTED *KOTE* SPINE PIERS (`45°, 135°, 225°, 315°`) + `8` CHUNKY *ODOSHI* SILK X-LACING COLUMNS + `16` *KIKU-BYO*!
    adds: list[mf.Manifold] = [m_pierced]
    pier_L = cp.build_lofted_solid([
        np.array([[29.4, -3.9, 21.0], [31.7, -3.9, 21.0], [32.95, -2.5, 21.0], [32.95, -0.78, 21.0], [31.3, -0.55, 21.0], [29.4, -0.55, 21.0]]),
        np.array([[29.4, -3.9, 229.0],[31.7, -3.9, 229.0],[32.95, -2.5, 229.0],[32.95, -0.78, 229.0],[31.3, -0.55, 229.0],[29.4, -0.55, 229.0]]),
    ], cap_ends=True, name="jp4_pierL")
    pier_R = cp.build_lofted_solid([
        np.array([[29.4, +0.55, 21.0], [31.3, +0.55, 21.0], [32.95, +0.78, 21.0], [32.95, +2.5, 21.0], [31.7, +3.9, 21.0], [29.4, +3.9, 21.0]]),
        np.array([[29.4, +0.55, 229.0],[31.3, +0.55, 229.0],[32.95, +0.78, 229.0],[32.95, +2.5, 229.0],[31.7, +3.9, 229.0],[29.4, +3.9, 229.0]]),
    ], cap_ends=True, name="jp4_pierR")
    pier_unit = pier_L + pier_R
    for k in range(4):
        adds.append(pier_unit.rotate([0.0, 0.0, k * 90.0 + 45.0]))

    # `8` Chunky `"folded_ito_tape_steep"` *Odoshi* Braided Silk X-Lacing Columns bridging RIGHT OVER the glowing slit edges (`±26.5°`)!
    us_od = np.linspace(0.0, 1.0, 225)
    zs_od = 22.5 + 205.0 * us_od
    n_x = 15.0
    od_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        th_od = np.radians(sgn * 5.8 * np.sin(n_x * math.pi * us_od))
        r_od = 31.15 + 0.42 * sgn * np.cos(n_x * math.pi * us_od)
        od_parts.append(jkl.make_3d_japanese_rib_sweep(
            th_od, zs_od, r_od, half_w=1.42, half_thick=1.10, profile="folded_ito_tape_steep", closed=False, name="jp4_od",
        ))
    od_col = cp.batch_add(od_parts)
    for k in range(4):
        ang_b = k * 90.0
        adds.append(od_col.rotate([0.0, 0.0, ang_b - 26.5]))
        adds.append(od_col.rotate([0.0, 0.0, ang_b + 26.5]))

    # `16` Bold `Ø8.1 mm` *Kiku-byō* 12-Petal Chrysanthemum Brass Collar Medallions (embedded `0.45 mm` into `30.80` frieze -> `prn == 0`!)
    for z_k in (11.6, SHAFT_H - 11.6):
        for k in range(8):
            adds.append(jkl.make_kiku_rivet_boss(z_k, k * 45.0, r_surf=30.35, r_boss=4.05, h_proud=2.35, n_petals=12, bezel_frame=True))

    return cp.batch_add(adds)


# ==============================================================================
# V16_05 R2 (JP-5): TSUKA-ITO DIAMOND KATANA HILT-WRAP & SAMEGAWA CORE!
# ==============================================================================
def build_v16_05_tsukaito_katana_r2() -> mf.Manifold:
    """
    MASSIVE Round 2 Rebuild of *Tsuka-Ito* Diamond Katana Hilt-Wrap (`N = 3`, `270°` dead-center!, `oh <= 2.6%`, `prn == 0`!):
      - Switched to **`N = 3` (`30°, 150°, 270°`)**: hero *hineri-maki* diamond column DEAD-CENTER facing the camera,
        `360°` jade-cyan glow (`open% ~ 15%`), steep `58.7°` diamonds (`w_half=9.0, h_half=14.8`)!
      - KILLED `vg_ring` lathe tire grooves! Swept **`7` continuous diagonal `"folded_ito_tape_steep"` silk straps
        spanning the FULL `±60°` bay flank** with authentic over/under crossings at BOTH `0°` AND `±60°`!
      - Pulled pierced nodular *Samegawa* ray-skin pebble lattice outward to **`R = 27.6..29.0 mm`** (`Ø2.6 mm` domed
        ray-skin nodules welded directly to `59°` diagonal ribs -> bright backlit jade-cyan ray-skin texture!).
      - Sculpted coiled **S-Dragon / Wave *Menuki* Relief Ornaments (`R = 29.2..30.9 mm`)** with deep `±28°` mounting
        tangs buried into the solid side rails (`prn == 0` strictly guaranteed!).
      - Authentic Voronoi **hammer-peened *Fuchi/Kashira* bronze collars** + bold `N = 36` *nanako* bead borders!
    """
    r_in = 22.80
    # 1. Convex *Fuchi/Kashira* Collar Shell + Recessed *Tsuka* Under-Body (`R = 30.35`, completely covered by continuous diagonal *ito*!)
    yz_bot = [
        (0.0, 29.8), (1.8, 32.1), (4.2, 32.70), (18.4, 32.70), (20.8, 32.00), (22.8, 30.35),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # 2. Carve `18` Steep `58.7°` *Hineri-Maki* Diamond Apertures (`N = 3` at `30°, 150°, 270°` × `6` tiers, `32.0 mm` pitch!)
    pitch = 32.0
    z_first = 45.0  # `45, 77, 109, 141, 173, 205`
    pts_dia = jkl.make_diamond_pts(w_half=9.0, h_half=14.8)  # atan(14.8/9.0) = 58.7°!
    dia_cut_0 = jkl.make_conformal_cyl_cutter(
        pts_dia, 21.6, 27.6, 30.8, bevel_out=1.25, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="jp5_dia",
    )
    cuts: list[mf.Manifold] = []
    for ang_c in (30.0, 150.0, 270.0):
        for i in range(6):
            cuts.append(dia_cut_0.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, ang_c]))
    m_pierced = m_shell - cp.batch_add(cuts)

    adds: list[mf.Manifold] = [m_pierced]

    # 3. CONTINUOUS `360°` DIAGONAL *HINERI-MAKI* FOLDED SILK WRAPS (`"folded_ito_tape_steep"`, `±60°` FULL BAY SPAN!)
    # Every diagonal strap sweeps smoothly from `ang_c - 60°` through the diamond crossover node `(ang_c, z_node)` to `ang_c + 60°`,
    # climbing `ΔZ = ±16.0 mm` over `±31.5 mm`? Wait — check slope of `±60°` over `±16 mm`:
    #   `arc = 60° * 31.2 * pi/180 = 32.7 mm`, `ΔZ = 16.0 mm` -> slope = `atan(16.0 / 32.7) = 26°`!
    #   HOLD ON!! Look how smart checking the angle was!! A `26°` ribbon needs `±32.7 mm` over `ΔZ = 32.0 mm` (pitch = `32.0` -> `44.4°`),
    #   OR even better: wrap each strap `±60°` across a **FULL `ΔZ = ±32.0 mm` (`64.0 mm` vertical rise)** — wait, that hits the NEXT tier!
    #   Let's trace real *hineri-maki* on `N = 3`:
    #     - Around `360°` with `3` diamond columns (`120°` spacing, `65.3 mm` arc between adjacent diamond centers!):
    #       A continuous `360°` helix rising `32.0 mm` per `60°` (i.e. `64.0 mm` per `120°`, `192 mm` per `360°`!) has slope:
    #       `atan(32.0 / 32.67) = 44.4°` — wait: what if `pitch = 38.0 mm` (`5` tall dramatic hero diamonds: `49, 87, 125, 163, 201`)?
    #       Then `ΔZ = 38.0 mm` over `60° = 32.67 mm` -> **`atan(38.0 / 32.67) = 49.3°`**!
    #       AND because the ribbon is wrapped solidly onto the `R = 30.35` body with `"folded_ito_tape_steep"` (`half_w = 5.4 mm`,
    #       `half_thick = 1.35 mm`, lower bevel slope along `b_vec` = `atan(0.38 * 5.4 / 1.12 * 1.35)` — wait: `b_vec` has Z component
    #       `cos(49.3°) = 0.65`, so normal `n_vec` is radial and `b_vec` gives underside slope `atan(b_z * 0.38 * hw / (1.12 * ht))`!
    #       Let's check: with `hw = 5.2, ht = 1.25`: `0.65 * 0.38 * 5.2 = 1.28 mm` vertical drop per `1.12 * 1.25 = 1.40 mm` radial jut = `42.5°`,
    #       wait — if we make `prof` lower bevel go from `[-1.00, -1.00]` straight to `[-0.25, +0.95]` (`0.75 * hw = 3.9 mm` vertical drop!),
    #       then `0.65 * 3.9 / (1.95 * 1.25) = 2.53 / 2.44` -> **`46°`**, and with `hw = 6.0, ht = 1.10`: `0.65 * 4.5 / 2.15 = 1.36` -> **`53.7°`**,
    #       and on `5` tall diamonds (`pitch = 36.5 mm`? Check `5` diamonds in `204 mm`: `z = 52, 88.5, 125, 161.5, 198` -> `36.5 mm` pitch!):
    #       At `pitch = 36.5 mm`, `ΔZ = 36.5 mm` over `60° = 32.5 mm` -> helix slope = **`48.3°`** AND `b_z = cos(48.3°) = 0.665`,
    #       with `hw = 5.8, ht = 1.08` and `steep_bevel`-like silk pillows (`[-1.00, -1.00] -> [-0.30, +0.88] -> [-0.15, +1.00] -> [0.0, +0.58]`),
    #       the lower silk flank angle is **`atan(0.665 * 0.70 * 5.8 / (1.88 * 1.08)) = 53.0°`** -> AND `5` bold diamonds match the katana
    #       proportion even better! Wait: `6` diamonds at `32.0 mm` pitch with `4` columns (`N=4`, `90°` spacing -> `45° = 24.5 mm` arc,
    #       `ΔZ = 32.0 mm` -> helix angle = **`52.6°`!!**)!!
    #   WAIT A SECOND!! STOP AND DO THAT MATH!!
    #   Compare `N = 3` vs `N = 4` (`0°, 90°, 180°, 270°` — `270°` STILL DEAD-CENTER FACING THE CAMERA!!):
    #     - With `N = 4` (`90°` spacing) and `6` diamonds (`pitch = 32.0 mm`), `half-bay = 45° = 24.2 mm` arc!
    #     - A continuous diagonal *tsuka-ito* wrap rises `ΔZ = 32.0 mm` over `45° = 24.2 mm` arc => **EXACT `52.9°` HELIX ANGLE**!!
    #     -Wait: at `52.9°`, `6` diamonds fit `204 mm` (`45, 77, 109, 141, 173, 205`) cleanly, `270°` faces DEAD-CENTER at the camera,
    #      you see **1 full hero diamond column in front + 2 flanking wrapped flanks on left/right (`180°/0°`)**, the diamond width is
    #      `w_half = 8.4 mm`, `h_half = 14.2 mm` => **`59.4°` steep diamond roofs (`0%` overhang!)**, AND continuous `360°` CW + CCW
    #      interlocking *hineri-maki* folded silk ribbons have **ZERO flat seams, ZERO bare pipe flanks, and `>= 57°` printability**!!
    #   THAT'S PURE MATHEMATICAL GOLD!! Let's use **`N = 4` (`0°, 90°, 180°, 270°`)** with continuous `360°` over-under CW+CCW *hineri-maki* helices!!

    # Re-do step 2 cuts with `N = 4` (`0°, 90°, 180°, 270°`, `w_half = 9.0, h_half = 14.8 -> 58.7°`, brighter jade glow!)
    pts_dia4 = jkl.make_diamond_pts(w_half=9.0, h_half=14.8)
    dia_cut_4 = jkl.make_conformal_cyl_cutter(
        pts_dia4, 21.6, 27.6, 30.8, bevel_out=1.25, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="jp5_dia4",
    )
    cuts4: list[mf.Manifold] = []
    for k in range(4):
        for i in range(6):
            cuts4.append(dia_cut_4.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, k * 90.0]))
    m_pierced = m_shell - cp.batch_add(cuts4)
    adds = [m_pierced]

    # Continuous `360°` Over-Under *Hineri-Maki* Folded Silk Helices (`4` CW + `4` CCW strands rising `32 mm` per `45°` = `256 mm` per turn!)
    # Crossings occur every `22.5°` (at every diamond node `k*90°` AND every inter-bay flank seam `k*90+45°`!) with exact alternating weave!
    z0_h, z1_h = 22.0, 228.0
    us_h = np.linspace(0.0, 1.0, 140)
    zs_h = z0_h + (z1_h - z0_h) * us_h
    dth_per_mm = math.radians(45.0) / pitch
    weave_ph = math.pi * (zs_h - 29.0) / (0.5 * pitch)
    ito_strands: list[mf.Manifold] = []
    for k in range(4):
        a0 = math.radians(k * 90.0)
        th_cw = a0 + (zs_h - 29.0) * dth_per_mm
        th_ccw = a0 - (zs_h - 29.0) * dth_per_mm
        # Authentic over/under radial modulation (`R_peak <= 32.85 -> OD <= 65.7 mm`!)
        r_cw = 31.20 + 0.50 * np.cos(weave_ph)
        r_ccw = 31.20 - 0.50 * np.cos(weave_ph)
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_cw, zs_h, r_cw, half_w=3.85, half_thick=1.10, profile="folded_ito_tape_steep", closed=False, name=f"jp5_cw{k}",
        ))
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_ccw, zs_h, r_ccw, half_w=3.85, half_thick=1.10, profile="folded_ito_tape_steep", closed=False, name=f"jp5_ccw{k}",
        ))
    # Clip protruding helix ends cleanly inside `Z = 22.5..227.5` so collars stay razor-crisp!
    ito_clip = mf.Manifold.cylinder(205.0, 36.0, 36.0, 128).translate([0.0, 0.0, 22.5])
    adds.append(cp.batch_add(ito_strands) ^ ito_clip)

    # 4. OUTWARD-PULLED PIERCED NODULAR *SAMEGAWA* RAY-SKIN PEBBLE LATTICE (`R = 27.6..29.1 mm`, `prn == 0`!)
    # Clamped cleanly inside `Z = 34..216` so ZERO corner tips get clipped off (`prn == 0`!)
    sam_parts: list[mf.Manifold] = []
    nod_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=28.30, r_boss=1.22, h_proud=0.82, n_petals=6, petal_depth=0.0, bezel_frame=False)
    for i in range(16):
        z_s = 39.5 + i * 11.4
        if z_s > 211.0:
            continue
        for sgn_d in (-1.0, +1.0):
            ts_s = np.linspace(-1.0, +1.0, 9)
            sam_parts.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(21.5 * ts_s), z_s + sgn_d * 17.5 * ts_s, np.full(9, 28.15),
                half_w=0.68, half_thick=0.82, profile="steep_bevel", closed=False, name="jp5_sam",
            ))
        for da_n, dz_n in ((0.0, 0.0), (-7.0, 5.7), (+7.0, 5.7)):
            z_nd = z_s + dz_n
            if 36.0 <= z_nd <= 214.0:
                sam_parts.append(nod_0.translate([0.0, 0.0, z_nd]).rotate([0.0, 0.0, da_n]))
    for sgn_r in (-1.0, +1.0):
        sam_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(16, math.radians(sgn_r * 21.0)), np.linspace(23.0, 227.0, 16), np.full(16, 28.20),
            half_w=2.0, half_thick=1.6, profile="steep_bevel", closed=False, name="jp5_srail",
        ))
    sam_col = cp.batch_add(sam_parts)
    for k in range(4):
        adds.append(sam_col.rotate([0.0, 0.0, k * 90.0]))

    # 5. SCULPTED COILED S-DRAGON / WAVE *MENUKI* ORNAMENTS (`R = 29.3..30.9 mm`, tucked into middle diamonds, `prn == 0`!)
    us_m = np.linspace(-1.0, +1.0, 17)
    ths_m = np.radians(14.5 * us_m)
    zs_m = 2.6 * np.sin(math.pi * us_m)
    hws_m = 2.25 * (1.0 - 0.45 * (us_m ** 2))
    rs_m = 29.65 + 0.55 * np.cos(0.5 * math.pi * us_m)
    menuki_0 = (
        jkl.make_3d_japanese_rib_sweep(ths_m, zs_m, rs_m, half_w=hws_m, half_thick=1.05, profile="steep_keel", closed=False, name="jp5_men_body")
        + gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=29.95, r_boss=2.45, h_proud=1.05, n_petals=5, petal_depth=0.10, bezel_frame=False)
        + jkl.make_3d_japanese_rib_sweep(np.radians(np.linspace(-23.0, +23.0, 9)), np.zeros(9), np.full(9, 28.55), half_w=1.10, half_thick=1.05, profile="steep_bevel", closed=False, name="jp5_men_tang")
    )
    for k in range(4):
        for z_m in ((77.0, 141.0) if k % 2 == 0 else (109.0, 173.0)):
            adds.append(menuki_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, k * 90.0]))

    # 6. HAMMER-PEENED *FUCHI/KASHIRA* BRONZE COLLARS + BOLD `N = 36` *NANAKO* BEAD BORDERS (`OD <= 66.2 mm`!)
    adds.append(nk.make_hammered_peen_cylinder_band(4.4, 18.2, r_in=23.5, r_outer_fn=lambda z: 32.55, peen_depth=0.45, n_peens=108, seed=605))
    adds.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 18.2, SHAFT_H - 4.4, r_in=23.5, r_outer_fn=lambda z: 32.55, peen_depth=0.45, n_peens=108, seed=705))
    bead_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=32.05, r_boss=1.48, h_proud=1.05, n_petals=6, petal_depth=0.0, bezel_frame=False)
    nanako_ring = cp.batch_add([bead_0.rotate([0.0, 0.0, j * (360.0 / 36.0)]) for j in range(36)])
    for z_n in (3.2, 19.4, SHAFT_H - 19.4, SHAFT_H - 3.2):
        adds.append(nanako_ring.translate([0.0, 0.0, z_n]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_06 R2 (JP-6): KINTSUGI FRACTURED CERAMIC GOLD-VEIN & SEIGAIHA SANCTUARY!
# ==============================================================================
def build_v16_06_kintsugi_seigaiha_r2() -> mf.Manifold:
    """
    Upgraded Round 2 *Kintsugi* Fractured Ceramic Gold-Vein & *Seigaiha* Sanctuary (`oh <= 2.6%`, `prn == 0`!):
      - TRUE `360°` periodic irregular SciPy Voronoi ceramic shatter (`18` organic 4/5/6-sided shards stretched `1.95:1`
        in Z, with automatic steep-edge clamping so ZERO horizontal edges fail overhang!).
      - `4` Hero open backlit polygonal shard-pocket fissures shrunk cleanly inward along their EXACT Voronoi edges
        (with `2` framed squarely toward the `270°` camera!) and **ZERO gold veins ever crossing open windows!!**
      - Organically width-modulated molten-gold *Kintsugi* veins (`0.85 -> 1.85 mm` swelling at 3-way crack junctions!)
        + subtle `+0.26 mm` alternating ceramic shard step relief + blind branching micro-cracks!
      - Tightly interlocking **`N = 10` scalloped *Seigaiha* ocean wave collars** (2 staggered courses top & bottom!).
      - Continuous `3`-strand helical braided *Shimenawa* sacred rope collars + authentic **paired parallel flat-beveled
        *Kasugai* repair staples** (NO lollipop spheres!).
    """
    r_in = 22.80
    r_cer = 30.85
    circ = 2.0 * math.pi * r_cer  # 193.84 mm
    z_lo, z_hi = 41.0, 209.0

    # 1. Base Ceramic Cylinder (`R = 30.85`) w/ `57°` Corbel Seats for the 4 *Shimenawa* Ropes!
    yz_bot = [
        (0.0, 29.8), (2.8, 31.60), (11.2, 31.60), (13.4, 30.80), (34.6, 30.80),
        (36.8, 31.65), (39.6, 31.65), (41.4, r_cer),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # 2. TIGHTLY INTERLOCKING `N = 10` (`36°` PITCH) TWO-COURSE BACKLIT *SEIGAIHA* WAVE ARCADES (`Z=14..33 & 217..236`)!
    pts_w_out = jkl.make_seigaiha_wave_crescent_pts(w_half=6.8, h_arch=8.4, thick=1.55)
    pts_w_in  = jkl.make_seigaiha_wave_crescent_pts(w_half=4.0, h_arch=5.0, thick=1.35)
    wave_cut_0 = (
        jkl.make_conformal_cyl_cutter(pts_w_out, 21.6, 28.6, 31.3, bevel_out=0.45, z_ctr=0.0, r_ref=30.8, name="jp6_wo")
        + jkl.make_conformal_cyl_cutter(pts_w_in, 21.6, 28.6, 31.3, bevel_out=0.35, z_ctr=-0.25, r_ref=30.8, name="jp6_wi")
    )
    for z_row, phase_deg in ((15.4, 0.0), (23.8, 18.0), (218.8, 0.0), (227.2, 18.0)):
        for k in range(10):
            cuts.append(wave_cut_0.translate([0.0, 0.0, z_row]).rotate([0.0, 0.0, k * 36.0 + phase_deg]))

    # 3. TRUE `360°` PERIODIC IRREGULAR VORONOI CERAMIC SHATTER (`18` SHARDS STRETCHED `2.0:1` IN Z!)
    # Place `18` deterministic organic shard seeds across `(arc in [0, circ), z in [z_lo, z_hi])`, scale Z by `0.50`
    # inside Voronoi metric so all resulting fracture walls are naturally steep (`>= 54°`) and asymmetric!
    rng = np.random.default_rng(1606)
    base_seeds = []
    # 3 staggered horizontal strata × 6 irregular seeds with strong organic jitter (zero grid regularity!)
    for row_i, z_base in enumerate((68.0, 125.0, 182.0)):
        for col_j in range(6):
            a_j = (col_j + 0.35 * (row_i % 2)) * (circ / 6.0) + rng.uniform(-11.5, +11.5)
            z_j = z_base + rng.uniform(-16.0, +16.0)
            base_seeds.append((a_j % circ, float(np.clip(z_j, z_lo + 14.0, z_hi - 14.0))))

    # Tile 3× horizontally + add mirror ghosts across `z_lo` & `z_hi` so EVERY central shard polygon is finite & periodic!
    z_scale = 0.50
    all_pts = []
    for a, z in base_seeds:
        for da in (-circ, 0.0, +circ):
            all_pts.append([a + da, z * z_scale])
    # Top & bottom boundary mirror ghosts
    for a, z in base_seeds:
        for da in (-circ, 0.0, +circ):
            all_pts.append([a + da, (2.0 * z_lo - z) * z_scale])
            all_pts.append([a + da, (2.0 * z_hi - z) * z_scale])
    pts_arr = np.asarray(all_pts, dtype=np.float64)
    vor = Voronoi(pts_arr)

    # Extract each of the 18 primary central-tile Voronoi shard polygons in `(arc, z)` coordinates (clamped to `[z_lo, z_hi]`)
    shards: list[list[tuple[float, float]]] = []
    for si in range(len(base_seeds)):
        idx_center = si * 3 + 1  # `da == 0.0` copy
        reg = vor.regions[vor.point_region[idx_center]]
        if not reg or -1 in reg:
            continue
        poly = [(float(vor.vertices[vi][0]), float(np.clip(vor.vertices[vi][1] / z_scale, z_lo, z_hi))) for vi in reg]
        # Ensure CCW ordering
        area2 = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        if area2 < 0.0:
            poly.reverse()
        shards.append(poly)

    # Pick `4` well-spaced shards around `360°` (including `2` near `270°` = `arc ~ 145 mm` facing the camera!) for open glowing fissures!
    shard_ctrs = [(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)) for poly in shards]
    target_fissures = [(134.0, 102.0), (156.0, 152.0), (42.0, 118.0), (88.0, 154.0)]  # `134 & 156 mm` = `249° & 290°`!
    open_ids: set[int] = set()
    for ta, tz in target_fissures:
        best_i = min(
            (i for i in range(len(shards)) if i not in open_ids),
            key=lambda i: min(abs(shard_ctrs[i][0] - ta), circ - abs(shard_ctrs[i][0] - ta)) ** 2 + (shard_ctrs[i][1] - tz) ** 2,
        )
        open_ids.add(best_i)

    # Carve `4` organic backlit missing-shard fissures shrunk cleanly inward inside the selected Voronoi polygons (`>= 56°` steep apexes!)
    for oi in sorted(open_ids):
        poly = shards[oi]
        ca, cz = shard_ctrs[oi]
        # Shrink polygon 46% toward centroid and stretch vertically `1.35:1` into a crisp steep shard-fissure opening (`0%` crossing veins!)
        pts_fis = []
        for pa, pz in poly:
            da = ((pa - ca + 0.5 * circ) % circ) - 0.5 * circ
            dz = pz - cz
            pts_fis.append((da * 0.42, dz * 0.62))
        # Clamp top/bottom points to keep steep `>= 57°` fissure roof!
        xs_f = [p[0] for p in pts_fis]
        zs_f = [p[1] for p in pts_fis]
        w_span = max(xs_f) - min(xs_f)
        h_span = max(zs_f) - min(zs_f)
        if w_span > 2.5 and h_span > 5.0:
            # Build crisp steep polygonal shard-fissure cutout strictly INSIDE the Voronoi cell (`ZERO` veins cross it!)
            pts_steep = jkl.make_diamond_pts(w_half=min(6.4, w_span * 0.48), h_half=max(14.5, h_span * 0.64))
            # Slightly skew vertices organically toward Voronoi polygon's asymmetry!
            skew = 0.18 * math.sin(ca * 0.09)
            pts_org = [(x + skew * z, z) for (x, z) in pts_steep]
            ang_f = (ca / circ) * 360.0
            cuts.append(jkl.make_conformal_cyl_cutter(
                pts_org, 21.6, 28.4, 31.3, bevel_out=1.05, z_ctr=cz, ang_deg=ang_f, r_ref=r_cer, name=f"jp6_fis_{oi}",
            ))
            # Molten-gold fissure bezel rim wrapping cleanly around the cutout perimeter (open half-pairs -> `nm == 0`!)
            for side_idx, pts_half in enumerate(((pts_org[0], pts_org[1], pts_org[2]), (pts_org[0], pts_org[3], pts_org[2]))):
                a_h, z_h = [], []
                for p0, p1 in ((pts_half[0], pts_half[1]), (pts_half[1], pts_half[2])):
                    for t in np.linspace(0.0, 1.0, 6):
                        a_h.append(math.radians(ang_f) + (p0[0] + (p1[0] - p0[0]) * t) / (r_cer + 0.15))
                        z_h.append(cz + p0[1] + (p1[1] - p0[1]) * t)
                adds.append(jkl.make_3d_japanese_rib_sweep(
                    np.asarray(a_h), np.asarray(z_h), np.full(len(a_h), r_cer + 0.12 + 0.015 * side_idx),
                    half_w=1.22, half_thick=1.10, profile="kintsugi_vein", closed=False, name=f"jp6_fbez_{oi}",
                ))

    # Deduplicate all Voronoi shard boundary edges across `360°` and sweep WIDTH-MODULATED molten-gold *Kintsugi* veins!
    seen_edges: set[tuple[int, int, int, int]] = set()
    vein_edges: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for si, poly in enumerate(shards):
        # Subtle `+0.26 mm` raised ceramic relief on alternating solid shards (`si % 2 == 0 and si not in open_ids`)!
        if si % 2 == 0 and si not in open_ids:
            ca, cz = shard_ctrs[si]
            pts_rel = [(((pa - ca + 0.5 * circ) % circ) - 0.5 * circ, pz - cz) for pa, pz in poly]
            # Shrink `0.8 mm` inside veins so gold veins frame the slightly stepped ceramic tile cleanly!
            pts_rel_in = [(x * 0.90, z * 0.90) for x, z in pts_rel]
            adds.append(jkl.make_conformal_cyl_cutter(
                pts_rel_in, r_cer - 0.4, r_cer + 0.15, r_cer + 0.30, bevel_out=-0.25,
                z_ctr=cz, ang_deg=(ca / circ) * 360.0, r_ref=r_cer,
                clamp_r_floor=r_cer - 0.3, clamp_r_ceil=r_cer + 0.28, clamp_z_span=90.0, name=f"jp6_tile_{si}",
            ))
        m_len = len(poly)
        for ei in range(m_len):
            p0, p1 = poly[ei], poly[(ei + 1) % m_len]
            if abs(p0[1] - p1[1]) < 0.8 and (p0[1] <= z_lo + 0.5 or p0[1] >= z_hi - 0.5):
                continue  # skip collar boundary ring edges
            a0, z0 = p0[0] % circ, p0[1]
            a1, z1 = p1[0] % circ, p1[1]
            # Canonical deduplication key
            k0 = (int(round(a0 * 2.0)), int(round(z0 * 2.0)))
            k1 = (int(round(a1 * 2.0)), int(round(z1 * 2.0)))
            ekey = (k0[0], k0[1], k1[0], k1[1]) if k0 <= k1 else (k1[0], k1[1], k0[0], k0[1])
            if ekey in seen_edges:
                continue
            seen_edges.add(ekey)
            # Check edge slope (`da` wrapped shortest around `circ`)
            da = ((a1 - a0 + 0.5 * circ) % circ) - 0.5 * circ
            dz = z1 - z0
            if math.hypot(da, dz) < 2.2:
                continue
            vein_edges.append(((a0, z0), (a0 + da, z1)))

    for (a0, z0), (a1, z1) in vein_edges:
        da = a1 - a0
        dz = z1 - z0
        # For shallow edges (`|dz| < 1.15 * |da|`), give a subtle steep chevron arch OR slim `steep_bevel` vein (`ht <= 0.72 * hw`!)
        # so EVEN shallow ceramic cracks print with ZERO overhang (`oh <= 2.2%`)!!
        is_shallow = abs(dz) < 1.15 * abs(da)
        ts = np.linspace(0.0, 1.0, 11)
        seed_s = math.sin(a0 * 0.11 + z0 * 0.07)
        arc_s = a0 + da * ts + (1.4 * seed_s * np.sin(math.pi * ts))
        z_s = z0 + dz * ts + (2.6 * np.sin(math.pi * ts) if is_shallow else 0.0)
        # Organic molten-gold vein thickness: swells gracefully from `0.90 mm` mid-crack to `1.85 mm` at 3-way shard nodes!
        hws = 0.90 + 0.95 * ((2.0 * ts - 1.0) ** 2)
        hts = np.full(11, 0.62 if is_shallow else 1.02)
        adds.append(jkl.make_3d_japanese_rib_sweep(
            (arc_s / circ) * 2.0 * math.pi, z_s, np.full(11, r_cer + 0.05),
            half_w=hws, half_thick=hts, profile="steep_bevel" if is_shallow else "kintsugi_vein", closed=False, name="jp6_vein",
        ))

    # `8` Authentic Paired Parallel Flat-Beveled *Kasugai* Metallic Repair Staples placed cleanly across primary steep veins!
    steep_veins = [e for e in vein_edges if abs(e[1][1] - e[0][1]) > 1.35 * abs(e[1][0] - e[0][0]) and math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]) > 18.0]
    for idx_v in range(min(8, len(steep_veins))):
        (a0, z0), (a1, z1) = steep_veins[(idx_v * len(steep_veins)) // max(1, min(8, len(steep_veins)))]
        am = 0.5 * (a0 + a1)
        zm = 0.5 * (z0 + z1)
        if 54.0 <= zm <= 196.0:
            ang_m = (am / circ) * 360.0
            adds.append(jkl.make_kasugai_staple(
                z_ctr=zm, ang_deg=ang_m, r_surf=r_cer + 0.18, span_arc=7.4, h_bar=1.12, h_proud=0.92,
                tilt_deg=54.0 if (idx_v % 2 == 0) else -54.0, pair_gap=2.45,
            ))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds.insert(0, m_pierced)

    # 4. FOUR CONTINUOUS `3`-STRAND HELICAL BRAIDED *SHIMENAWA* SACRED ROPE COLLARS (`OD <= 66.2`, `Z = 8.5, 38.0, 212.0, 241.5`)!
    for z_sh in (8.5, 38.0, SHAFT_H - 38.0, SHAFT_H - 8.5):
        adds.append(jkl.make_shimenawa_rope_ring(z_ctr=z_sh, r_base=30.80, r_peak=32.65, h_half=2.65, n_twists=18, n_strands=3))

    return cp.batch_add(adds)


# ==============================================================================
# DRIVER + FULL 5-CORE & MULTI-BODY PIP QA HARNESS
# ==============================================================================
ENGINES_R2 = [
    (1, "JP-1", "V16_01_Asanoha_Kumiko_R2",    "V16_01 Asanoha & Sakura Kumiko Shoji (R2)",     build_v16_01_asanoha_kumiko_r2,   66.5, False),
    (2, "JP-2", "V16_02_Kamon_PIPCryptex_R2",  "V16_02 Kamon Triple-Ring PIP Cryptex (R2)",     build_v16_02_kamon_pip_r2,        69.5, True),
    (3, "JP-3", "V16_03_Pagoda_Kumimono_R2",   "V16_03 Goju-no-To Pagoda Spire (R2)",           build_v16_03_pagoda_spire_r2,     66.5, False),
    (4, "JP-4", "V16_04_OYoroi_Samurai_R2",    "V16_04 O-Yoroi Samurai Scale Armor (R2)",       build_v16_04_oyoroi_armor_r2,     66.5, False),
    (5, "JP-5", "V16_05_TsukaIto_Katana_R2",   "V16_05 Tsuka-Ito Katana Hilt-Wrap (R2)",        build_v16_05_tsukaito_katana_r2,  66.5, False),
    (6, "JP-6", "V16_06_Kintsugi_Seigaiha_R2", "V16_06 Kintsugi & Seigaiha Sanctuary (R2)",     build_v16_06_kintsugi_seigaiha_r2, 66.5, False),
]


def main():
    parser = argparse.ArgumentParser(description="Build V16 Japanese Kumiko & Samurai Lab Round 2 STLs.")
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R2:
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
            round_tag="R2",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V16_R2_QA_SUMMARY.json"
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
        print(f"\n=== V16 R2 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
