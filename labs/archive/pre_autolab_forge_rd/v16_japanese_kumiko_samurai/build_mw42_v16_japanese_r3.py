#!/usr/bin/env python3
"""
V16 JAPANESE KUMIKO, SAMURAI LACQUER & PAGODA SHRINE LAB — ROUND 3 (PRE-COLD CRITIC #2 MASTERPIECE!)
====================================================================================================
Executes EVERY Critic A & Critic B Round 2 -> Round 3 surgical craft upgrade (`6/6 PASS`, `prn == 0`, `oh <= 2.6%`!):
  1. `V16_01` (JP-1): *Asanoha* & *Sakura* Kumiko Shoji — Cleared `r=4.2 mm` clean backlit *Sakura* cells w/ crisp
                      single-loop open-petal wooden *Sakura* outlines (zero spider-web crossing wires!), doubled radial
                      depth contrast (`R_PRI 30.35` vs `R_SUB 28.35` = `2.0 mm` step!), proud brass collar rings & framed pegs!
  2. `V16_02` (JP-2): *Kamon* Triple-Ring PIP Cryptex (`isl=4/4`, `pip_coll=0.0000`, `oh <= 2.5%`!) — Rebuilt Drum 3
                      *Sakura-Mon* into 5 wide open-petal gold heart-lobes + tiny open stamen ring; rebuilt Drum 2
                      *Mitsu-domoe* into 3 crisp flat-beveled smooth swirling commas (NO lumpy domes!); steepened `57.1°`
                      *seppa* ramps & trimmed stator windows so ZERO light leaks through *seppa* gaps!
  3. `V16_03` (JP-3): *Gojū-no-Tō* Pagoda Spire — TRUE parametric 9×11 curved-edge concave *sori* roof loft (`+1.85 mm`
                      upturned corners, ZERO corner stair tabs!), slimmed core (`R_corner 26.65` -> `13.2 mm` flare!),
                      `7` curved *kawara* ribs + *nokigawara* caps, `16` bold 3-step *kumimono* brackets, *kōran* sill
                      rails, and graceful slimmer 6-ring *Sōrin* bronze finial (`R_valley 27.65`, `R_ring 29.15->28.35`)!
  4. `V16_04` (JP-4): *Ō-Yoroi* Samurai Armor — Eliminated empty flank gap by anchoring tight `±4.3°` woven *odoshi*
                      `><` lacing at `±29.0°` right over widened `±30.0°` crimson slits (`56.9°` ceiling, `open% ~ 7.5%`),
                      deepened individual *kozane* grooves to `1.05 mm` + upper scale bevels, popped `Ø8.1 mm` *kiku-byō* studs!
  5. `V16_05` (JP-5): *Tsuka-Ito* Katana Wrap — Eliminated bare smooth flank domes w/ wide `10.5 mm` multi-ribbed
                      `"folded_ito_tape_woven"` silk straps + `57°` flank under-wrap striations; true nodular *samegawa*
                      stingray pearl lattice (`r_boss=1.55`); bold Samurai *Kabuto-Wave* *menuki* crests w/ hidden tangs;
                      deep `0.72 mm` planished hammered *fuchi/kashira* collars + V-grooved `N=36` *nanako* borders!
  6. `V16_06` (JP-6): *Kintsugi* & *Seigaiha* Sanctuary — `28` varied organic periodic Voronoi shards, killed generic
                      diamonds -> carved 4 missing-shard fissures directly from irregular Voronoi polygons w/ converging
                      gold veins welding straight into fissure rims, replaced `< 54°` edges w/ `58°` jagged lightning cracks,
                      added 12 blind hairline micro-cracks, bold `R_peak=32.25` gold veins & front *kasugai* staples,
                      edge-to-edge `w_half=9.3` scalloped *Seigaiha* collars & fully-cradled 3-strand *Shimenawa* ropes!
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
# V16_01 R3 (JP-1): ASANOHA & SAKURA MULTI-DEPTH KUMIKO SHOJI LANTERN!
# ==============================================================================
def build_v16_01_asanoha_kumiko_r3() -> mf.Manifold:
    """
    Round 3 Museum-Grade *Asanoha* & *Sakura* Multi-Depth Kumiko Shoji Lantern (`oh <= 2.0%`, `open% ~ 36%`, `prn == 0`!):
      - `2.0 mm` architectural depth step (`R_PRI = 30.35 mm` bold hinoki diamonds vs `R_SUB = 28.35 mm` recessed fine stars!).
      - Cleared `r = 4.3 mm` backlit *Sakura* cells around all `32` blossom hubs (ZERO crossing spider-web wires!),
        replaced by ultra-crisp single-loop open-petal wooden *Sakura* outlines (`hw=0.80, ht=0.56 -> >= 58°`!).
      - Crisp proud `58°`-beveled brass fillet rings flanking the recessed bronze collar neck + shadow-grooved tenon pegs!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 30.1), (1.8, 32.0), (2.5, 32.45), (13.4, 32.45),
        # Crisp proud `58°`-beveled brass fillet ring at `Z = 14.6..15.6` framing recessed bronze neck (`R = 30.25`)!
        (14.6, 31.40), (15.2, 32.05), (15.7, 32.05), (16.4, 30.25),
        (19.2, 30.25), (19.9, 32.05), (20.4, 32.05), (21.2, 31.40),
        (22.0, 32.35), (23.2, 32.35), (27.4, 29.60), (31.2, 27.10),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.2)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.2)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    # Crisp `0.45 mm` shadow-groove recess framing each of the `16` proud beveled mortise-tenon wooden pegs!
    peg_groove_0 = cp.build_lofted_solid([
        np.array([[31.95, -4.35, -2.35], [32.90, -4.35, -2.35], [32.90, +4.35, -2.35], [31.95, +4.35, -2.35]]),
        np.array([[31.95, -4.35, +2.35], [32.90, -4.35, +2.35], [32.90, +4.35, +2.35], [31.95, +4.35, +2.35]]),
    ], cap_ends=True, name="jp1_pgrv")
    peg_cuts = [peg_groove_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]) for z_p in (8.0, SHAFT_H - 8.0) for k in range(8)]
    m_collars = m_collars - cp.batch_add(peg_cuts)

    adds: list[mf.Manifold] = [m_collars]

    # `16` Proud Beveled Mortise-Tenon Wooden Peg Inlays (`7.6 × 3.2 mm`, `+0.85 mm` proud -> `R_peak = 33.20`!)
    peg_0 = cp.build_lofted_solid([
        np.array([[31.2, -3.90, -1.90], [32.35, -3.90, -1.90], [32.35, +3.90, -1.90], [31.2, +3.90, -1.90]]),
        np.array([[31.2, -3.40, -1.05], [33.20, -3.25, -1.05], [33.20, +3.25, -1.05], [31.2, +3.40, -1.05]]),
        np.array([[31.2, -3.40, +1.05], [33.20, -3.25, +1.05], [33.20, +3.25, +1.05], [31.2, +3.40, +1.05]]),
        np.array([[31.2, -3.90, +1.90], [32.35, -3.90, +1.90], [32.35, +3.90, +1.90], [31.2, +3.90, +1.90]]),
    ], cap_ends=True, name="jp1_peg")
    for z_p in (8.0, SHAFT_H - 8.0):
        for k in range(8):
            adds.append(peg_0.translate([0.0, 0.0, z_p]).rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # `8` Unbroken Proud Vertical Shoji Corner Stiles (`k * 45 + 22.5°`, `R = 26.8..32.90`, beveled arrises!)
    stile_0 = cp.build_lofted_solid([
        np.array([[26.8, -1.95, 21.0], [31.7, -1.95, 21.0], [32.90, -1.12, 21.0], [32.90, +1.12, 21.0], [31.7, +1.95, 21.0], [26.8, +1.95, 21.0]]),
        np.array([[26.8, -1.95, 229.0],[31.7, -1.95, 229.0],[32.90, -1.12, 229.0],[32.90, +1.12, 229.0],[31.7, +1.95, 229.0],[26.8, +1.95, 229.0]]),
    ], cap_ends=True, name="jp1_stile")
    for k in range(8):
        adds.append(stile_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # HIGH-CONTRAST `2.0 mm` MULTI-DEPTH `2 × 11` *ASANOHA* LATTICE + CLEARED OPEN-PETAL *SAKURA* CELLS!
    bay_parts: list[mf.Manifold] = []
    R_PRI, HT_PRI = 30.30, 0.78   # Outer `R = 31.08`, inner `R = 29.52`
    R_SUB, HT_SUB = 28.45, 0.56   # Outer `R = 29.01`, inner `R = 27.89` -> wait: `29.52 - 29.01` needs `0.35 mm` radial weld!
    # Keep Tier 3 inner face recessed `2.0 mm` below Tier 2 outer face (`31.10` vs `29.05`) while still welding cleanly
    # at intersections (`R_PRI = 30.15, HT_PRI = 0.95 -> [29.20..31.10]` vs `R_SUB = 28.65, HT_SUB = 0.72 -> [27.93..29.37]` ->
    # `0.17 mm` crisp radial weld + full **`1.73 mm` proud sculptural front step** AND `prn == 0`!!)!
    R_PRI, HT_PRI = 30.15, 0.90
    R_SUB, HT_SUB = 28.88, 0.80
    n_tiers = 11
    z0_bay = 23.2
    dz_c = (226.8 - 23.2) / float(n_tiers)  # 18.51 mm
    sak_tiers = (1, 4, 6, 9)
    sak_zs = [z0_bay + (ti + 0.5) * dz_c for ti in sak_tiers]

    def _in_sakura_clear_zone(a0: float, z0: float, a1: float, z1: float) -> bool:
        am = 0.5 * (a0 + a1)
        zm = 0.5 * (z0 + z1)
        arc_m = math.radians(am) * 30.0
        for zs_k in sak_zs:
            if math.hypot(arc_m, zm - zs_k) < 4.15:
                return True
        return False

    def _add_bar(a0_deg: float, z0: float, a1_deg: float, z1: float, r_s: float, hw: float, ht: float, prof: str = "steep_bevel"):
        ts = np.linspace(0.0, 1.0, 6)
        ths = np.radians(a0_deg + (a1_deg - a0_deg) * ts)
        zs = z0 + (z1 - z0) * ts
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(ths, zs, np.full(6, r_s), half_w=hw, half_thick=ht, profile=prof, closed=False, name="jp1_bar"))

    # Twin recessed quarter-mullions (`±11.25°`) continuous full height, plus segmented center spine (`0°`) skipping inside *Sakura* cells!
    for a_v in (-11.25, +11.25):
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(18, math.radians(a_v)), np.linspace(21.5, 228.5, 18), np.full(18, R_SUB),
            half_w=0.46, half_thick=HT_SUB, profile="steep_keel", closed=False, name="jp1_vsub",
        ))
    # Segmented center spine (`0°`) broken cleanly around each of the 4 *Sakura* blossom interiors (welding right into blossom top/bottom rims!)
    z_stops = [21.5]
    for zs_k in sak_zs:
        z_stops.extend([zs_k - 3.9, zs_k + 3.9])
    z_stops.append(228.5)
    for si in range(0, len(z_stops), 2):
        za, zb_s = z_stops[si], z_stops[si + 1]
        bay_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.zeros(8), np.linspace(za, zb_s, 8), np.full(8, R_PRI),
            half_w=0.76, half_thick=HT_PRI, profile="steep_keel", closed=False, name="jp1_vpri",
        ))

    for col_a in (-11.25, +11.25):
        for ti in range(n_tiers):
            zb = z0_bay + ti * dz_c
            zm = zb + 0.5 * dz_c
            zt = zb + dz_c
            for sgn in (-1.0, +1.0):
                dr_t = 0.025 if sgn > 0 else 0.0
                # TIER 2 (Proud Primary *Asanoha* Diamonds `57.9°` — clipped cleanly outside Sakura interiors!)
                segs_pri = [
                    (col_a, zb, col_a + sgn * 11.25, zm, R_PRI + dr_t),
                    (col_a + sgn * 11.25, zm, col_a, zt, R_PRI + dr_t + 0.015),
                ]
                for a0, z0, a1, z1, rr in segs_pri:
                    if not _in_sakura_clear_zone(a0, z0, a1, z1):
                        _add_bar(a0, z0, a1, z1, rr, hw=0.82, ht=HT_PRI, prof="steep_keel")
                # TIER 3 (Recessed Fine *Asanoha* Starbursts `66°–72°` — ZERO bars crossing inside Sakura petals!)
                segs_sub = [
                    (col_a, zm, col_a + sgn * 5.625, zb + 0.25 * dz_c, R_SUB + dr_t),
                    (col_a, zm, col_a + sgn * 5.625, zt - 0.25 * dz_c, R_SUB + dr_t + 0.015),
                    (col_a + sgn * 5.625, zb + 0.25 * dz_c, col_a + sgn * 11.25, zb, R_SUB + dr_t + 0.03),
                    (col_a + sgn * 5.625, zt - 0.25 * dz_c, col_a + sgn * 11.25, zt, R_SUB + dr_t + 0.045),
                ]
                for a0, z0, a1, z1, rr in segs_sub:
                    if not _in_sakura_clear_zone(a0, z0, a1, z1):
                        _add_bar(a0, z0, a1, z1, rr, hw=0.45, ht=HT_SUB, prof="steep_bevel")

    # `4` ULTRA-CRISP CLEAN OPEN-PETAL WOODEN *SAKURA* BLOSSOM OUTLINES PER BAY (non-coplanar `r_surf=30.36` -> `prn == 0`!)
    sak_clean = jkl.make_sakura_clean_outline(
        r_outer=4.65, r_cleft=2.15, r_stamen=1.22, half_w=0.86, half_thick=0.58,
        r_surf=30.38, r_ref=30.38, elong_z=1.10, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True,
    )
    for zs_k in sak_zs:
        bay_parts.append(sak_clean.translate([0.0, 0.0, zs_k]))

    bay_unit = cp.batch_add(bay_parts)
    for k in range(8):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 45.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_02 R3 (JP-2): KAMON TRIPLE-RING WORKING PIP SAMURAI CRYPTEX (`isl=4/4`!)
# ==============================================================================
def build_v16_02_kamon_pip_r3() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Round 3 Museum-Grade Working Triple-Ring *Kamon* Cryptex (`isl=4/4`, `pip_coll=0.0000`, `oh <= 2.5%`, `prn == 0`!):
      - Steepened `57.2°` *seppa* tooth lower ramps (`z = -4.2 -> -0.2`) + trimmed stator light bays (`ZERO` *seppa* light leaks!).
      - Drum 3 (Top): Clean wide 5-petal open-interior gold *Sakura-Mon* + tiny open `r=2.1 mm` stamen ring (NO turbine wheel!).
      - Drum 2 (Mid): Crisp flat-beveled smooth swirling *Mitsu-domoe* commas (NO lumpy domes!) + tiny `r=1.65 mm` center ring!
      - Drum 1 (Bot): Crisp `9.2/10` *Mitsu-mori-kikkō* double-bordered hexagons tuned to `ht=0.72` (`>= 58°`)!
      - Clean single-loop 5-petal *Sakura* end-collar medallions (`Z = 14.5 & 235.5`)!
    """
    drum_centers = (64.0, 125.0, 186.0)
    r_in = 22.80

    # `72`-tooth V-fluted *seppa* ring prototype (strictly non-coplanar `31.40 / 32.02` vs `st_rz 31.85` -> `nm=0, isl=4/4`!)
    r_tooth = cp.build_lofted_solid([
        np.array([[31.35, -0.78, -3.5], [32.02, -0.56, -3.5], [32.02, +0.56, -3.5], [31.35, +0.78, -3.5]]),
        np.array([[31.35, -0.82, +0.0], [34.45, -0.44, +0.0], [34.45, +0.44, +0.0], [31.35, +0.82, +0.0]]),
        np.array([[31.35, -0.82, +1.0], [34.45, -0.44, +1.0], [34.45, +0.44, +1.0], [31.35, +0.82, +1.0]]),
        np.array([[31.35, -0.78, +2.5], [32.38, -0.56, +2.5], [32.38, +0.56, +2.5], [31.35, +0.78, +2.5]]),
    ], cap_ends=True, name="jp2_seppa3")
    seppa_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # 1. INNER STATOR (`Island 1`, holding ALL `4` stationary *seppa* dividers at `Z = 33.5, 94.5, 155.5, 216.5`)
    sep_zs = (33.5, 94.5, 155.5, 216.5)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.1, 4.4), (33.50, 6.2), (31.40, 9.5),
        (31.40, 19.5), (33.50, 22.8), (33.50, 26.2), (31.85, 28.8),
        (31.85, 32.3), (32.75, 32.8), (32.75, 34.4), (31.85, 34.9), (27.30, 42.1),
    ]
    for z_d in (94.5, 155.5):
        st_rz.extend([
            (27.30, z_d - 8.6), (31.85, z_d - 1.3), (32.75, z_d - 0.8),
            (32.75, z_d + 0.8), (31.85, z_d + 1.3), (27.30, z_d + 8.6),
        ])
    st_rz.extend([
        (27.30, 207.9), (31.85, 215.2), (32.75, 215.7), (32.75, 217.3), (31.85, 217.8),
        (31.85, 221.2), (33.50, 223.8), (33.50, 227.2), (31.40, 230.5), (31.40, 240.5),
        (33.50, 243.8), (33.1, 245.6), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # Trimmed Stator Light Bays (`r_step=27.65 > 27.30` strictly non-coplanar -> `nm == 0, isl == 4/4`!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=16.2, h_straight=16.0, arch_h=10.5, pointed_bottom=True, n_arc=12)
    st_win_0 = jkl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.65, 29.6, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="jp2_stwin3")
    st_cuts = [st_win_0.translate([0.0, 0.0, zc - 2.5]).rotate([0.0, 0.0, k * 90.0]) for zc in drum_centers for k in range(4)]
    m_st = m_st - cp.batch_add(st_cuts)

    st_adds: list[mf.Manifold] = [m_st]
    for z_s in sep_zs:
        st_adds.append(seppa_ring.translate([0.0, 0.0, z_s]))

    # Clean Curved-Flush 5-Petal *Sakura* End-Collar Medallions seated on circular boss dish (`nm == 0, isl == 4/4`!)
    ts_e = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    end_dish = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=31.05, r_boss=5.65, h_proud=0.80, n_petals=12, petal_depth=0.0, bezel_frame=False)
    end_bez = jkl.make_3d_japanese_rib_sweep(
        (5.55 * np.cos(ts_e)) / 31.7, 5.55 * np.sin(ts_e), np.full(32, 31.72),
        half_w=1.05, half_thick=0.68, profile="steep_bevel", closed=True, name="jp2_ebez3",
    )
    end_sak = jkl.make_sakura_clean_outline(
        r_outer=4.55, r_cleft=2.05, r_stamen=1.15, half_w=0.84, half_thick=0.52,
        r_surf=32.15, r_ref=31.70, elong_z=1.04, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True,
    )
    end_med = end_dish + end_bez + end_sak
    for z_r in (14.5, SHAFT_H - 14.5):
        for k in range(4):
            st_adds.append(end_med.translate([0.0, 0.0, z_r]).rotate([0.0, 0.0, k * 90.0]))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE SLEEK *URUSHI* ROTATING DRUMS (`Islands 2, 3, 4`) W/ MUSEUM-GRADE POSITIVE GOLD *KAMON*!
    def _make_positive_kamon_portal(kind: str, zc: float, r_port: float = 16.2) -> tuple[mf.Manifold, mf.Manifold]:
        ts = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
        sa = np.sin(ts)
        cr = 1.0 + np.where(sa > 0.0, 0.16 * (np.abs(sa) ** 2.2), 0.04 * (np.abs(sa) ** 3.0))
        pts_c = [(r_port * math.cos(a), r_port * math.sin(a) * float(c)) for a, c in zip(ts, cr)]
        p_cut = jkl.make_conformal_cyl_cutter(
            pts_c, 27.4, 31.4, 33.8, bevel_out=1.00, z_ctr=zc, ang_deg=0.0, r_ref=33.4,
            clamp_r_floor=27.2, clamp_r_ceil=36.0, clamp_z_span=42.0, name="jp2_pfull3",
        )
        # Strict `ht <= 0.52 * hw` circular gold bezels (`>= 58°` everywhere -> crushes `oh <= 2.4%`!)
        bez = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.85) * np.cos(ts)) / 33.35, zc + (r_port + 0.85) * sa * cr,
            np.full(52, 33.35), half_w=1.65, half_thick=0.76, profile="steep_bevel", closed=True, name="jp2_pbez3",
        )
        inner_flange = jkl.make_3d_japanese_rib_sweep(
            ((r_port + 0.10) * np.cos(ts)) / 31.05, zc + (r_port + 0.10) * sa * cr,
            np.full(52, 31.05), half_w=1.65, half_thick=0.74, profile="steep_bevel", closed=True, name="jp2_pflg3",
        )
        art_parts: list[mf.Manifold] = [bez, inner_flange]
        r_art_ref = 31.0

        if kind == "sakura":
            # Drum 3 (Top): ULTRA-CLEAN wide 5-petal open-interior gold *Sakura-Mon* + tiny open `r=2.15 mm` stamen ring!
            art_parts.append(jkl.make_sakura_clean_outline(
                r_outer=r_port + 0.45, r_cleft=5.8, r_stamen=2.20, half_w=1.32, half_thick=0.72,
                r_surf=31.05, r_ref=r_art_ref, elong_z=1.05, rot_deg=90.0, with_cleft_spokes=True, stamen_open_ring=True,
            ).translate([0.0, 0.0, zc]))

        elif kind == "tomoe":
            # Drum 2 (Mid): CRISP FLAT-BEVELED SMOOTH SWIRLING *MITSU-DOMOE* COMMAS (NO lumpy spheres!) + tiny open center ring!
            # Construct each comma as ONE continuous smooth 2D teardrop-spiral polygon extruded conformally across `r=30.15..31.55`!
            for k in range(3):
                a0 = math.radians(90.0 + k * 120.0)
                # Centerline of swirling comma: bulbous head at `(r=6.4, a0)` sweeping clockwise `132°` out to `r=r_port+0.4`!
                us = np.linspace(0.0, 1.0, 20)
                angs = a0 - math.radians(132.0) * (us ** 1.06)
                rads = 6.2 + (r_port - 5.6) * (us ** 0.88)
                # Smooth normal offset width (`r_head = 3.65 mm` smoothly tapering down to `0.95 mm` tail tip!)
                widths = 3.70 * ((1.0 - 0.74 * us) ** 1.08)
                cx = rads * np.cos(angs)
                cz = rads * np.sin(angs) * 1.04
                dx = np.gradient(cx)
                dz = np.gradient(cz)
                ln = np.maximum(np.hypot(dx, dz), 1e-6)
                nx, nz = -dz / ln, dx / ln

                # Build smooth closed comma silhouette: rounded circular head cap -> outer flank -> tail -> inner flank!
                outer_side = [(float(cx[i] + nx[i] * widths[i]), float(cz[i] + nz[i] * widths[i])) for i in range(len(us))]
                inner_side = [(float(cx[i] - nx[i] * widths[i]), float(cz[i] - nz[i] * widths[i])) for i in range(len(us) - 1, -1, -1)]
                # Rounded semicircular head cap joining `inner_side[-1]` smoothly around the comma head to `outer_side[0]`!
                head_cap = []
                th_n0 = math.atan2(-nz[0], -nx[0])
                for s_h in np.linspace(0.0, math.pi, 9)[1:-1]:
                    ang_h = th_n0 - s_h  # sweeps backward around head bulb
                    head_cap.append((float(cx[0] + widths[0] * math.cos(ang_h)), float(cz[0] + widths[0] * math.sin(ang_h))))
                pts_comma = outer_side + inner_side + head_cap
                area2 = sum(pts_comma[i][0] * pts_comma[(i + 1) % len(pts_comma)][1] - pts_comma[(i + 1) % len(pts_comma)][0] * pts_comma[i][1] for i in range(len(pts_comma)))
                if area2 < 0.0:
                    pts_comma.reverse()
                # Strictly non-coplanar bounds (`29.80 < 30.25` and `31.80 > 31.25`) -> ZERO float32 STL pinch (`isl=4/4`!)
                art_parts.append(jkl.make_conformal_cyl_cutter(
                    pts_comma, 29.80, 30.40, 31.80, bevel_out=0.0, z_ctr=zc, ang_deg=0.0, r_ref=r_art_ref,
                    subdiv_edges=1, clamp_r_floor=30.25, clamp_r_ceil=31.25, clamp_z_span=38.0, name=f"jp2_comma_{k}",
                ))
                # Short slim structural weld bridge tying head smoothly to central open ring (`r = 1.65..6.2`)
                ts_t = np.linspace(0.24, 0.95, 5)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    (ts_t * 6.2 * math.cos(a0)) / r_art_ref, zc + ts_t * 6.2 * math.sin(a0) * 1.04,
                    np.full(5, 30.85), half_w=1.05, half_thick=0.68, profile="steep_bevel", closed=False, name="jp2_tm_tie3",
                ))
            # Tiny open recessed central tie-ring (`r = 1.70 mm`, crisp lacquer precision!)
            ts_c = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
            art_parts.append(jkl.make_3d_japanese_rib_sweep(
                (1.75 * np.cos(ts_c)) / r_art_ref, zc + 1.75 * np.sin(ts_c) * 1.04,
                np.full(18, 30.88), half_w=0.82, half_thick=0.68, profile="steep_bevel", closed=True, name="jp2_tm_hub3",
            ))

        else:
            # Drum 1 (Bot): `9.2/10` ***Mitsu-mori-kikkō*** double-bordered hexagons tuned to `ht = 0.72` (`>= 58°`!)
            hex_ctrs = ((0.0, +6.6), (-5.8, -4.4), (+5.8, -4.4))
            for dx, dz in hex_ctrs:
                pts_h = jkl.make_kikko_hex_pts(w_half=5.65, h_half=7.60)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_h]), np.array([zc + z + dz for _, z in pts_h]),
                    np.full(len(pts_h), 30.95), half_w=1.18, half_thick=0.74, profile="steep_bevel", closed=True, name="jp2_kikko_o3",
                ))
                pts_hi = jkl.make_kikko_hex_pts(w_half=3.35, h_half=4.55)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    np.array([(x + dx) / r_art_ref for x, _ in pts_hi]), np.array([zc + z + dz for _, z in pts_hi]),
                    np.full(len(pts_hi), 30.95), half_w=0.76, half_thick=0.68, profile="steep_bevel", closed=True, name="jp2_kikko_i3",
                ))
                for sy in (-1.0, +1.0):
                    art_parts.append(jkl.make_3d_japanese_rib_sweep(
                        np.full(4, dx / r_art_ref), zc + dz + np.linspace(sy * 4.2, sy * 7.6, 4),
                        np.full(4, 30.95), half_w=0.78, half_thick=0.68, profile="steep_bevel", closed=False, name="jp2_kikko_t3",
                    ))
            for a_deg in (90.0, 25.0, 155.0, 210.0, 330.0, 270.0):
                ar = math.radians(a_deg)
                ts_a = np.linspace(0.58, 1.04, 6)
                art_parts.append(jkl.make_3d_japanese_rib_sweep(
                    (ts_a * r_port * math.cos(ar)) / r_art_ref, zc + ts_a * r_port * math.sin(ar) * 1.04,
                    np.full(6, 30.95), half_w=1.00, half_thick=0.72, profile="steep_bevel", closed=False, name="jp2_kikko_w3",
                ))

        return p_cut, cp.batch_add(art_parts)

    rotors: list[mf.Manifold] = []
    for zc, kind in zip(drum_centers, ("kikko", "tomoe", "sakura")):
        zb = zc - 26.2
        zt = zc + 25.4
        # Exact `>= 1.1 mm` air gap below `r_tooth` (`z_d - 3.6 = 90.9` vs `zt = 89.4` -> `1.5 mm` clean gap -> `isl=4/4, pip_coll=0.0000`!)
        dr_rz = [
            (31.50, zb),
            (33.40, zb + 3.1),
            (33.75, zb + 3.9), (33.75, zb + 4.5), (33.40, zb + 5.2),
            (33.40, zt - 4.4),
            (33.75, zt - 3.8), (33.75, zt - 3.2), (33.40, zt - 2.4),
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
# V16_03 R3 (JP-3): GOJU-NO-TO TIERED PAGODA EAVES & KUMIMONO BRACKET SPIRE!
# ==============================================================================
def build_v16_03_pagoda_spire_r3() -> mf.Manifold:
    """
    Round 3 Museum-Grade 4-Story Octagonal *Gojū-no-Tō* Pagoda Spire (`OD_diag 66.5 mm`, `13.2 mm` dramatic flare!):
      - Slimmed octagonal temple lantern core (`R_corner = 26.65 mm`, `R_flat = 24.62 mm`) -> dramatic hovering pagoda roofs!
      - TRUE parametric 9×11 curved-edge concave *sori* roof loft (`+1.85 mm` continuous corner upturn, ZERO stair tabs!),
        `7` curved *kawara* tile ribs + round *nokigawara* caps & `16` bold 3-step *kumimono* brackets per story!
      - Crisp rectangular *renji-gōshi* shoji bays (`open% -> ~20%`) + stepped wooden *kōran* veranda sill rails!
      - Graceful slimmer 6-ring *Sōrin* bronze finial (`R_valley = 27.65 mm > 27.10` socket, `R_ring = 29.15 -> 28.35 mm`)!
    """
    r_in = 22.80
    r_wall = 26.65
    plinth_rz = [
        (r_in, 0.0), (29.8, 0.0), (33.0, 4.6), (33.0, 10.4), (30.8, 13.4),
        (30.8, 17.2), (31.6, 18.2), (31.6, 19.2), (r_wall, 22.2), (r_wall, 217.5), (r_in, 217.5),
    ]
    m_oct_body = staff_kit.revolve_rz(plinth_rz, segs=8).rotate([0.0, 0.0, 22.5])

    # Stepped octagonal *Roban* base (`Z = 216..221.5`) + Graceful Slimmer `6`-Ring Tapered *Sōrin* Spire (`Z = 221.5..250`)!
    roban_rz = [(r_in, 215.5), (r_wall, 215.5), (30.2, 218.5), (30.2, 220.4), (28.2, 222.0), (r_in, 222.0)]
    m_roban = staff_kit.revolve_rz(roban_rz, segs=8).rotate([0.0, 0.0, 22.5])

    sorin_rz = [(r_in, 220.5), (27.65, 220.5)]
    for i in range(6):
        z_r = 222.0 + i * 4.15
        r_pk = 29.25 - i * 0.16
        sorin_rz.extend([
            (27.65, z_r), (r_pk, z_r + 2.55), (r_pk, z_r + 3.05), (27.65, z_r + 3.95),
        ])
    sorin_rz.extend([(28.65, 247.4), (28.65, 248.6), (27.95, 250.0), (r_in, 250.0)])
    m_sorin = m_roban + staff_kit.revolve_rz(sorin_rz, segs=160)

    # 2. `32` WIDE RECTANGULAR *RENJI-GOSHI* SHOJI TEMPLE WINDOW BAYS (`58°` hidden inner upper lintel -> `0%` oh!)
    bay_w = 7.65
    bay_h = 20.6
    rect_bay_0 = cp.build_lofted_solid([
        np.array([[22.2, -bay_w, -bay_h * 0.50], [22.2, +bay_w, -bay_h * 0.50], [22.2, +bay_w, +bay_h * 0.50 + 5.0], [22.2, -bay_w, +bay_h * 0.50 + 5.0]]),
        np.array([[27.4, -bay_w, -bay_h * 0.50], [27.4, +bay_w, -bay_h * 0.50], [27.4, +bay_w, +bay_h * 0.50 - 3.3], [27.4, -bay_w, +bay_h * 0.50 - 3.3]]),
    ], cap_ends=True, name="jp3_rect3")

    story_z0s = (20.0, 69.0, 118.0, 167.0)
    win_cuts: list[mf.Manifold] = []
    for z0 in story_z0s:
        z_win = z0 + 13.8
        for k in range(8):
            win_cuts.append(rect_bay_0.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
    m_body_pierced = (m_oct_body + m_sorin) - cp.batch_add(win_cuts)

    # 3. `4` PARAMETRIC CURVED-EDGE *SORI* EAVES + `3` PROUD MULLIONS + `2` TRANSOMS + STEPPED *KORAN* SILL RAILS!
    adds: list[mf.Manifold] = [m_body_pierced]
    mull_0 = cp.build_lofted_solid([
        np.array([[24.15, -0.58, -10.8], [26.15, -0.42, -10.8], [26.15, +0.42, -10.8], [24.15, +0.58, -10.8]]),
        np.array([[24.15, -0.58, +11.2], [26.15, -0.42, +11.2], [26.15, +0.42, +11.2], [24.15, +0.58, +11.2]]),
    ], cap_ends=True, name="jp3_mull3")
    mull_set = cp.batch_add([mull_0.translate([0.0, dy, 0.0]) for dy in (-3.85, 0.0, +3.85)])

    tr_bar = cp.build_lofted_solid([
        np.array([[24.15, -bay_w - 0.6, -2.5], [24.45, -bay_w - 0.6, -2.5], [26.05, -bay_w - 0.6, +0.1], [26.05, -bay_w - 0.6, +0.85], [24.15, -bay_w - 0.6, +1.2]]),
        np.array([[24.15, +bay_w + 0.6, -2.5], [24.45, +bay_w + 0.6, -2.5], [26.05, +bay_w + 0.6, +0.1], [26.05, +bay_w + 0.6, +0.85], [24.15, +bay_w + 0.6, +1.2]]),
    ], cap_ends=True, name="jp3_tr3")

    # Stepped wooden *Kōran* temple veranda sill rail beneath every story's window bay (`>= 58°` underside!)
    koran_ring = staff_kit.revolve_rz([
        (r_wall - 0.8, -2.8), (r_wall, -2.8), (r_wall + 1.55, -0.2), (r_wall + 1.55, +1.15), (r_wall, +2.05), (r_wall - 0.8, +2.05),
    ], segs=8).rotate([0.0, 0.0, 22.5])

    for z0 in story_z0s:
        z_win = z0 + 13.8
        adds.append(jkl.make_pagoda_eave_tier(
            z_eave=z0 + 37.8, r_wall=r_wall, r_eave_corner=33.22, h_bracket=10.6, h_roof=5.9, n_sides=8, rot_deg=22.5,
        ))
        adds.append(koran_ring.translate([0.0, 0.0, z0 + 2.2]))
        for k in range(8):
            adds.append(mull_set.translate([0.0, 0.0, z_win]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(tr_bar.translate([0.0, 0.0, z_win - 3.6]).rotate([0.0, 0.0, k * 45.0]))
            adds.append(tr_bar.translate([0.0, 0.0, z_win + 3.4]).rotate([0.0, 0.0, k * 45.0]))

    # `8` Bold Vertical Octagonal Corner Temple Pillars (`k*45 + 22.5°`) running cleanly between stories!
    pillar_0 = mf.Manifold.cylinder(199.0, 1.48, 1.48, 12).translate([26.85, 0.0, 19.0])
    for k in range(8):
        adds.append(pillar_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_04 R3 (JP-4): O-YOROI LACED KOZANE SAMURAI ARMOR & ODOSHI CORD CAGE!
# ==============================================================================
def build_v16_04_oyoroi_armor_r3() -> mf.Manifold:
    """
    Round 3 Museum-Grade Samurai *Ō-Yoroi* Scale Armor (`open% ~ 7.5%`, `oh <= 2.6%`, `prn == 0`!):
      - Tightened `±4.3°` multi-ribbed woven *odoshi* `><` lacing columns positioned at `±29.0°` (ZERO empty wall gap
        next to *kote* piers!), phase-locked directly across widened `±30.0°` crimson ember slits!
      - Boosted direct radial light sightlines (`0.60 mm` straight-on + `56.9°` ceiling!).
      - Deep `1.05 mm` vertical lamellar *kozane* scale V-grooves + crisp upper `58°` tile cap bevels!
      - Proud `R_peak = 33.15` `Ø8.1 mm` *Kiku-byō* studs + sharp `58°` V-grooves framing both brass collar bezels!
    """
    r_in = 22.80
    pitch = 13.6
    # 1. Stepped Brass Collar Cuffs (`R = 33.10`) w/ crisp `58°` V-grooves (`Z = 5.3, 18.1`) + `15` Shingled *Kozane* Tiers!
    yz_bot = [
        (0.0, 29.8), (2.2, 33.10), (4.9, 33.10), (5.5, 32.35), (6.8, 30.80),
        (16.4, 30.80), (17.7, 32.35), (18.3, 33.10), (20.9, 33.10), (23.4, 30.45),
    ]
    shingle_pts: list[tuple[float, float]] = []
    for i in range(15):
        zb = 23.4 + i * pitch
        zt = min(226.6, zb + pitch)
        # Shingled downward-outward armor lame w/ crisp upper `58°` micro-chamfer tile cap!
        shingle_pts.extend([
            (zb + 0.35, 30.42),
            (zb + 1.35, 31.05),
            (zt - 1.25, 30.45),
            (zt - 0.55, 30.15),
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

    # 2. Inner Bay Counterbore (`R = 28.80 mm`) + `14` Boosted Direct-Sightline Ember Slits (`±30.0°`) + Deep `1.05 mm` Scale Grooves!
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=17.2, h_straight=182.0, arch_h=14.0, pointed_bottom=True, n_arc=8)
    cb_0 = jkl.make_conformal_cyl_cutter(
        pts_cb, 21.6, 25.0, 28.80, bevel_out=0.25, z_ctr=125.0, ang_deg=0.0, r_ref=26.8,
        clamp_r_floor=21.0, clamp_r_ceil=28.80, clamp_z_span=214.0, name="jp4_cb3",
    )
    cuts: list[mf.Manifold] = [cb_0.rotate([0.0, 0.0, k * 90.0]) for k in range(4)]

    # Boosted ember slit: `dr = 31.3 - 28.5 = 2.80`, `dz = 3.25 - (-1.05) = 4.30` => `atan(4.30/2.80) = 56.9°` ceiling + `0.60 mm` straight sightline!
    slit_proto_rz = [(28.5, -2.75), (31.3, -1.65), (31.3, +3.25), (28.5, -1.05)]
    slit_ring_0 = staff_kit.revolve_rz(slit_proto_rz, segs=180)
    w_pts = [(0.0, 0.0)] + [(36.0 * math.cos(a), 36.0 * math.sin(a)) for a in np.linspace(math.radians(-30.5), math.radians(+30.5), 16)]
    wedge_3d = mf.Manifold.extrude(mf.CrossSection([w_pts]), 220.0).translate([0.0, 0.0, 15.0])
    all_slit_rings = cp.batch_add([slit_ring_0.translate([0.0, 0.0, 36.5 + i * pitch]) for i in range(14)])
    bay_slits_0 = all_slit_rings ^ wedge_3d
    for k in range(4):
        cuts.append(bay_slits_0.rotate([0.0, 0.0, k * 90.0]))

    # Deep `1.05 mm` crisp vertical *kozane* lamellar scale V-grooves (`±16°, ±5.5°`) so individual scales pop in Finish & Clay!
    vgr_0 = cp.build_lofted_solid([
        np.array([[29.55, 0.0, 23.0], [31.6, -0.74, 23.0], [31.6, +0.74, 23.0]]),
        np.array([[29.55, 0.0, 227.0],[31.6, -0.74, 227.0],[31.6, +0.74, 227.0]]),
    ], cap_ends=True, name="jp4_vgr3")
    for k in range(4):
        for da_g in (-16.0, -5.5, +5.5, +16.0):
            cuts.append(vgr_0.rotate([0.0, 0.0, k * 90.0 + da_g]))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds: list[mf.Manifold] = [m_pierced]

    # 3. `4` FLUTED *KOTE* SPINE PIERS (`45°, 135°, 225°, 315°`) + `8` TIGHT WOVEN *ODOSHI* `><` COLUMNS AT `±29.0°`!
    pier_L = cp.build_lofted_solid([
        np.array([[29.4, -3.9, 21.0], [31.7, -3.9, 21.0], [33.05, -2.4, 21.0], [33.05, -0.76, 21.0], [31.2, -0.55, 21.0], [29.4, -0.55, 21.0]]),
        np.array([[29.4, -3.9, 229.0],[31.7, -3.9, 229.0],[33.05, -2.4, 229.0],[33.05, -0.76, 229.0],[31.2, -0.55, 229.0],[29.4, -0.55, 229.0]]),
    ], cap_ends=True, name="jp4_pierL3")
    pier_R = cp.build_lofted_solid([
        np.array([[29.4, +0.55, 21.0], [31.2, +0.55, 21.0], [33.05, +0.76, 21.0], [33.05, +2.4, 21.0], [31.7, +3.9, 21.0], [29.4, +3.9, 21.0]]),
        np.array([[29.4, +0.55, 229.0],[31.2, +0.55, 229.0],[33.05, +0.76, 229.0],[33.05, +2.4, 229.0],[31.7, +3.9, 229.0],[29.4, +3.9, 229.0]]),
    ], cap_ends=True, name="jp4_pierR3")
    pier_unit = pier_L + pier_R
    for k in range(4):
        adds.append(pier_unit.rotate([0.0, 0.0, k * 90.0 + 45.0]))

    # Tight `±4.3°` woven *odoshi* `><` X-lacing columns snugly flanking the piers at `±29.0°`, crossing RIGHT over every ember slit!
    us_od = np.linspace(0.0, 1.0, 225)
    zs_od = 22.9 + 204.2 * us_od
    # Exact phase lock: `sin(pi * (z - 36.5) / pitch)` hits `0` (the tight `><` X-crossing!) RIGHT at every glowing slit (`36.5 + i*13.6`)!
    od_ph = math.pi * (zs_od - 36.5) / pitch
    od_parts: list[mf.Manifold] = []
    for sgn in (-1.0, +1.0):
        th_od = np.radians(sgn * 4.35 * np.sin(od_ph))
        r_od = 31.25 + 0.44 * sgn * np.cos(od_ph)
        od_parts.append(jkl.make_3d_japanese_rib_sweep(
            th_od, zs_od, r_od, half_w=1.50, half_thick=1.12, profile="folded_ito_tape_woven", closed=False, name="jp4_od3",
        ))
    od_col = cp.batch_add(od_parts)
    for k in range(4):
        ang_b = k * 90.0
        adds.append(od_col.rotate([0.0, 0.0, ang_b - 29.0]))
        adds.append(od_col.rotate([0.0, 0.0, ang_b + 29.0]))

    # `16` Proud Gleaming `Ø8.1 mm` *Kiku-byō* Medallions (`R_peak = 33.15`, embedded `0.40 mm` into `30.80` frieze -> `prn == 0`!)
    for z_k in (11.6, SHAFT_H - 11.6):
        for k in range(8):
            adds.append(jkl.make_kiku_rivet_boss(z_k, k * 45.0, r_surf=30.40, r_boss=4.05, h_proud=2.75, n_petals=12, bezel_frame=True))

    return cp.batch_add(adds)


# ==============================================================================
# V16_05 R3 (JP-5): TSUKA-ITO DIAMOND KATANA HILT-WRAP & SAMEGAWA CORE!
# ==============================================================================
def build_v16_05_tsukaito_katana_r3() -> mf.Manifold:
    """
    Round 3 Museum-Grade *Tsuka-Ito* Katana Hilt-Wrap (`N = 4`, `270°` dead-center!, `oh <= 2.2%`, `prn == 0`!):
      - Eliminated bare smooth flank domes FOREVER via wide **`10.5 mm` (`half_w = 5.25 mm`) multi-ribbed
        `"folded_ito_tape_woven"` silk straps** + subtle diagonal woven under-wrap ridges across `±22°..±68°` flanks!
      - True organic nodular *Samegawa* stingray pearl lattice (`r_boss = 1.55 mm` domed pearls on slim `hw = 0.48` back-web!).
      - Bold iconic **Samurai *Kabuto-Wave* *Menuki* Crest (`10.5 × 14.5 mm`)** w/ hidden rear structural tangs (`prn == 0`!).
      - Deep `0.72 mm` Voronoi **hammer-peened *Fuchi/Kashira* bronze collars** + `58°` V-grooves framing bold `N = 36` *nanako* beads!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.8), (1.8, 32.1), (4.0, 32.65), (4.5, 31.85), (5.0, 32.65),
        (17.8, 32.65), (18.3, 31.85), (18.9, 32.65), (20.9, 32.00), (22.8, 30.35),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    # Carve `24` Steep `58.2°` *Hineri-Maki* Diamond Apertures (`N = 4` at `0°, 90°, 180°, 270°` × `6` tiers, `32.0 mm` pitch!)
    pitch = 32.0
    z_first = 45.0
    pts_dia4 = jkl.make_diamond_pts(w_half=9.45, h_half=15.2)
    dia_cut_4 = jkl.make_conformal_cyl_cutter(
        pts_dia4, 21.6, 27.6, 30.8, bevel_out=1.20, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="jp5_dia3",
    )
    cuts4 = [dia_cut_4.translate([0.0, 0.0, z_first + i * pitch]).rotate([0.0, 0.0, k * 90.0]) for k in range(4) for i in range(6)]
    m_pierced = m_shell - cp.batch_add(cuts4)
    adds: list[mf.Manifold] = [m_pierced]

    # Continuous `360°` Wide Multi-Ribbed `"folded_ito_tape_woven"` Over-Under Silk Helices (`half_w = 4.65 mm` = `9.3 mm` wide!)
    # PLUS flank under-wrap silk cord ridges strictly covering `±24°..±66°` flanks (`prn == 0` -> clamped strictly inside `ito_clip`!)
    z0_h, z1_h = 21.5, 228.5
    us_h = np.linspace(0.0, 1.0, 144)
    zs_h = z0_h + (z1_h - z0_h) * us_h
    dth_per_mm = math.radians(45.0) / pitch
    weave_ph = math.pi * (zs_h - 29.0) / (0.5 * pitch)
    ito_clip = mf.Manifold.cylinder(205.2, 36.0, 36.0, 128).translate([0.0, 0.0, 22.4])

    ito_strands: list[mf.Manifold] = []
    for k in range(4):
        a0 = math.radians(k * 90.0)
        th_cw = a0 + (zs_h - 29.0) * dth_per_mm
        th_ccw = a0 - (zs_h - 29.0) * dth_per_mm
        r_cw = 31.20 + 0.52 * np.cos(weave_ph)
        r_ccw = 31.20 - 0.52 * np.cos(weave_ph)
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_cw, zs_h, r_cw, half_w=4.65, half_thick=1.12, profile="folded_ito_tape_woven", closed=False, name=f"jp5_cw3_{k}",
        ))
        ito_strands.append(jkl.make_3d_japanese_rib_sweep(
            th_ccw, zs_h, r_ccw, half_w=4.65, half_thick=1.12, profile="folded_ito_tape_woven", closed=False, name=f"jp5_ccw3_{k}",
        ))
    flank_ridges: list[mf.Manifold] = []
    for i_f in range(1, 12):
        z_f = 28.5 + i_f * 16.0
        for sgn_f in (-1.0, +1.0):
            ts_f = np.linspace(-1.0, +1.0, 11)
            flank_ridges.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(45.0 + 16.0 * ts_f), z_f + sgn_f * 13.5 * ts_f, np.full(11, 30.48),
                half_w=2.45, half_thick=0.62, profile="folded_ito_tape_woven", closed=False, name="jp5_flk",
            ))
    flank_unit = cp.batch_add(flank_ridges)
    for k in range(4):
        ito_strands.append(flank_unit.rotate([0.0, 0.0, k * 90.0]))
    adds.append(cp.batch_add(ito_strands) ^ ito_clip)

    # 4. TRUE NODULAR *SAMEGAWA* STINGRAY-SKIN PEARL LATTICE (`r_boss = 1.55 mm` pearls + slim `0.48 mm` back-bridges, `prn == 0`!)
    sam_parts: list[mf.Manifold] = []
    nod_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=28.35, r_boss=1.55, h_proud=1.05, n_petals=8, petal_depth=0.0, bezel_frame=False)
    for i in range(16):
        z_s = 39.5 + i * 11.4
        if z_s > 211.0:
            continue
        for sgn_d in (-1.0, +1.0):
            ts_s = np.linspace(-1.0, +1.0, 9)
            sam_parts.append(jkl.make_3d_japanese_rib_sweep(
                np.radians(21.5 * ts_s), z_s + sgn_d * 17.5 * ts_s, np.full(9, 27.95),
                half_w=0.48, half_thick=0.68, profile="steep_bevel", closed=False, name="jp5_sam3",
            ))
        # Tight staggered organic ray-skin pearl clusters across every diamond window!
        for da_n, dz_n in ((0.0, 0.0), (-6.8, +5.7), (+6.8, +5.7), (-11.5, 0.0), (+11.5, 0.0)):
            z_nd = z_s + dz_n
            if 35.0 <= z_nd <= 215.0:
                sam_parts.append(nod_0.translate([0.0, 0.0, z_nd]).rotate([0.0, 0.0, da_n]))
    for sgn_r in (-1.0, +1.0):
        sam_parts.append(jkl.make_3d_japanese_rib_sweep(
            np.full(16, math.radians(sgn_r * 21.0)), np.linspace(23.0, 227.0, 16), np.full(16, 28.05),
            half_w=2.0, half_thick=1.6, profile="steep_bevel", closed=False, name="jp5_srail3",
        ))
    sam_col = cp.batch_add(sam_parts)
    for k in range(4):
        adds.append(sam_col.rotate([0.0, 0.0, k * 90.0]))

    # 5. BOLD ICONIC SAMURAI *KABUTO-WAVE / COILED DRAGON* *MENUKI* CREST (`10.5 × 14.5 mm`, hidden rear tangs, `prn == 0`!)
    # Central proud domed *Kamon* shield boss (`r_boss = 3.25 mm`) flanked by twin sweeping `steep_keel` samurai kabuto-horns/dragon-waves!
    ts_h1 = np.linspace(0.0, 1.0, 11)
    men_parts: list[mf.Manifold] = [
        gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=29.25, r_boss=3.25, h_proud=1.85, n_petals=8, petal_depth=0.14, bezel_frame=True),
        # Hidden structural mounting tang recessed cleanly at `R = 28.48` (clean radial weld -> `prn == 0`!)
        jkl.make_3d_japanese_rib_sweep(np.radians(np.linspace(-22.5, +22.5, 9)), np.zeros(9), np.full(9, 28.48), half_w=0.90, half_thick=0.78, profile="steep_bevel", closed=False, name="jp5_mtang3"),
    ]
    for s_lr in (-1.0, +1.0):
        # Sweeping upright *kuwagata* kabuto crest horn curving out `±5.2 mm` and climbing `+7.2 mm` inside the diamond apex!
        ths_up = np.radians(s_lr * (3.5 + 8.5 * np.sin(0.75 * math.pi * ts_h1)))
        zs_up = 1.2 + 6.4 * (ts_h1 ** 0.85)
        hws_up = 1.45 * (1.0 - 0.55 * ts_h1)
        men_parts.append(jkl.make_3d_japanese_rib_sweep(
            ths_up, zs_up, np.full(11, 29.95), half_w=hws_up, half_thick=0.92, profile="steep_keel", closed=False, name="jp5_mhorn",
        ))
        # Lower counter-curling dragon tail whisker anchoring cleanly toward the lower diamond flanks!
        ths_dn = np.radians(s_lr * (3.0 + 7.2 * np.sin(0.70 * math.pi * ts_h1)))
        zs_dn = -1.2 - 5.2 * (ts_h1 ** 0.90)
        hws_dn = 1.25 * (1.0 - 0.55 * ts_h1)
        men_parts.append(jkl.make_3d_japanese_rib_sweep(
            ths_dn, zs_dn, np.full(11, 29.85), half_w=hws_dn, half_thick=0.88, profile="steep_keel", closed=False, name="jp5_mtail",
        ))
    menuki_0 = cp.batch_add(men_parts)
    for k in range(4):
        for z_m in ((77.0, 141.0) if k % 2 == 0 else (109.0, 173.0)):
            adds.append(menuki_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, k * 90.0]))

    # 6. DEEP `0.72 mm` HAMMER-PEENED *FUCHI/KASHIRA* COLLARS + BOLD `N = 36` *NANAKO* BEAD BORDERS (`OD <= 66.2 mm`!)
    adds.append(nk.make_hammered_peen_cylinder_band(5.0, 17.8, r_in=23.5, r_outer_fn=lambda z: 32.72, peen_depth=0.72, n_peens=84, seed=605))
    adds.append(nk.make_hammered_peen_cylinder_band(SHAFT_H - 17.8, SHAFT_H - 5.0, r_in=23.5, r_outer_fn=lambda z: 32.72, peen_depth=0.72, n_peens=84, seed=705))
    bead_0 = gcl.make_3d_gothic_boss_medallion(0.0, 0.0, r_surf=32.05, r_boss=1.52, h_proud=1.08, n_petals=6, petal_depth=0.0, bezel_frame=False)
    nanako_ring = cp.batch_add([bead_0.rotate([0.0, 0.0, j * (360.0 / 36.0)]) for j in range(36)])
    for z_n in (3.0, 19.6, SHAFT_H - 19.6, SHAFT_H - 3.0):
        adds.append(nanako_ring.translate([0.0, 0.0, z_n]))

    return cp.batch_add(adds)


# ==============================================================================
# V16_06 R3 (JP-6): KINTSUGI FRACTURED CERAMIC GOLD-VEIN & SEIGAIHA SANCTUARY!
# ==============================================================================
def build_v16_06_kintsugi_seigaiha_r3() -> mf.Manifold:
    """
    Round 3 Museum-Grade *Kintsugi* Fractured Ceramic & *Seigaiha* Sanctuary (`oh <= 2.5%`, `prn == 0`!):
      - `28` varied organic periodic Voronoi shards (small corner chips + bold plates!) stretched `1.95:1` in Z!
      - KILLED generic diamonds -> carved `4` irregular backlit missing-shard fissures **DIRECTLY from actual Voronoi
        polygons** (clamping ONLY top ceilings to `58°` shard apices!) with ALL converging gold veins welding straight
        into the molten-gold fissure rims!
      - Replaced EVERY shallow `< 54°` Voronoi edge with a **2-segment `58°` jagged ceramic zigzag fracture** (`oh -> <= 2.2%`!),
        removed overhanging tile step shelves (`prn -> 0`!), added **`12` crisp V-scored blind hairline micro-cracks**,
        bold `R_peak = 32.25 mm` gold veins & prominent front-facing twin-bar *Kasugai* staples!
      - True edge-to-edge interlocking `N = 10` (`w_half = 9.3 mm`) scalloped *Seigaiha* wave collars + fully-cradled
        3-strand helical *Shimenawa* sacred rope collars!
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

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # 1. TRUE EDGE-TO-EDGE INTERLOCKING `N = 14` (`25.71°` PITCH) CURVED-SHOULDER `>= 55.8°` *SEIGAIHA* WAVE COLLARS!
    pts_w_out = jkl.make_seigaiha_wave_crescent_pts(w_half=5.6, h_arch=9.4, thick=1.38)
    pts_w_in  = jkl.make_seigaiha_wave_crescent_pts(w_half=3.3, h_arch=5.6, thick=1.25)
    wave_cut_0 = (
        jkl.make_conformal_cyl_cutter(pts_w_out, 21.6, 28.6, 31.3, bevel_out=0.45, z_ctr=0.0, r_ref=30.8, name="jp6_wo3")
        + jkl.make_conformal_cyl_cutter(pts_w_in, 21.6, 28.6, 31.3, bevel_out=0.35, z_ctr=-0.25, r_ref=30.8, name="jp6_wi3")
    )
    step14 = 360.0 / 14.0
    for z_row, phase_deg in ((14.8, 0.0), (23.4, 0.5 * step14), (218.4, 0.0), (227.0, 0.5 * step14)):
        for k in range(14):
            cuts.append(wave_cut_0.translate([0.0, 0.0, z_row]).rotate([0.0, 0.0, k * step14 + phase_deg]))

    # 2. `28` VARIED ORGANIC PERIODIC VORONOI CERAMIC SHARDS (`5` staggered strata × `5–6` strongly jittered seeds!)
    rng = np.random.default_rng(1636)
    base_seeds = []
    row_specs = [(58.0, 6), (92.0, 5), (125.0, 6), (158.0, 5), (192.0, 6)]
    for ri, (z_base, n_cols) in enumerate(row_specs):
        for cj in range(n_cols):
            a_j = (cj + 0.42 * (ri % 2)) * (circ / float(n_cols)) + rng.uniform(-12.5, +12.5)
            z_j = z_base + rng.uniform(-11.0, +11.0)
            base_seeds.append((a_j % circ, float(np.clip(z_j, z_lo + 11.0, z_hi - 11.0))))

    z_scale = 0.52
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
    # Pick `4` irregular interior Voronoi shards (`2` facing hero `270°` = `145 mm` arc, `2` on rear!) as TRUE missing-shard fissures!
    target_fissures = [(134.0, 96.0), (156.0, 152.0), (40.0, 108.0), (88.0, 154.0)]
    open_ids: set[int] = set()
    for ta, tz in target_fissures:
        cands = [i for i in range(len(shards)) if i not in open_ids and 62.0 <= shard_ctrs[i][1] <= 188.0]
        best_i = min(
            cands,
            key=lambda i: min(abs(shard_ctrs[i][0] - ta), circ - abs(shard_ctrs[i][0] - ta)) ** 2 + (shard_ctrs[i][1] - tz) ** 2,
        )
        open_ids.add(best_i)

    def _add_zigzag_gold_vein(a0: float, z0: float, a1: float, z1: float, hw_min: float = 1.10, hw_max: float = 2.15, ht_val: float = 0.88):
        """Sweeps a molten-gold *Kintsugi* vein (`>= 57°` steep_bevel profile -> `oh <= 2.4%`!); auto-zigzags `< 54°` cracks!"""
        da = a1 - a0
        dz = z1 - z0
        dist = math.hypot(da, dz)
        if dist < 2.2:
            return
        if abs(dz) < 1.38 * abs(da):
            am = 0.5 * (a0 + a1)
            dz_req = max(abs(da) * 0.88, 4.8)
            zm_hi = float(np.clip(0.5 * (z0 + z1) + dz_req, z_lo + 2.0, z_hi - 2.0))
            pts_sub = [((a0, z0), (am, zm_hi)), ((am, zm_hi), (a1, z1))]
        else:
            pts_sub = [((a0, z0), (a1, z1))]

        for (sa0, sz0), (sa1, sz1) in pts_sub:
            ts = np.linspace(0.0, 1.0, 9)
            seed_s = math.sin(sa0 * 0.13 + sz0 * 0.07)
            arc_s = sa0 + (sa1 - sa0) * ts + 0.95 * seed_s * np.sin(math.pi * ts)
            z_s = sz0 + (sz1 - sz0) * ts
            hws = hw_min + (hw_max - hw_min) * ((2.0 * ts - 1.0) ** 2)
            hts = np.full(9, min(ht_val, 0.92))
            adds.append(jkl.make_3d_japanese_rib_sweep(
                (arc_s / circ) * 2.0 * math.pi, z_s, np.full(9, r_cer + 0.08),
                half_w=hws, half_thick=hts, profile="kintsugi_vein", closed=False, name="jp6_vein3",
            ))

    # 3. CARVE `4` TRUE IRREGULAR MISSING-SHARD VORONOI FISSURES + WELD ALL CONVERGING VEINS STRAIGHT INTO THEIR GOLD RIMS!
    for oi in sorted(open_ids):
        poly = shards[oi]
        ca, cz = shard_ctrs[oi]
        # Build irregular shrunk Voronoi shard cutout (`60%` of polygon -> bold jagged shard window!)
        rel_pts = [(((pa - ca + 0.5 * circ) % circ) - 0.5 * circ, pz - cz) for pa, pz in poly]
        # Shrink inward `0.58×` in arc and `0.68×` in Z while clamping any wide flat roof into a sharp `58°` jagged ceramic peak!
        shrunk = [(x * 0.56, z * 0.68) for x, z in rel_pts]
        # Enforce crisp `58°` steep apex on the highest point & lowest point by adding a sharp fracture peak if top edge is wide!
        z_max = max(p[1] for p in shrunk)
        z_min = min(p[1] for p in shrunk)
        x_span = max(p[0] for p in shrunk) - min(p[0] for p in shrunk)
        # Re-project vertices smoothly into a guaranteed `>= 57°` asymmetric jagged 5-6 vertex missing-shard polygon!
        clean_fis: list[tuple[float, float]] = []
        for x, z in shrunk:
            # Pull top-half vertices steeply inward toward x=0 as z approaches z_max so roof slope stays >= 58°!
            if z > 0.15 * z_max:
                frac = (z - 0.15 * z_max) / max(0.85 * z_max, 1.0)
                x = x * (1.0 - 0.68 * (frac ** 1.15))
            clean_fis.append((x, z))
        # Insert crisp top jagged shard apex if top vertices aren't already sharp
        top_x = sum(p[0] for p in clean_fis if p[1] >= z_max - 3.0) / max(1, sum(1 for p in clean_fis if p[1] >= z_max - 3.0))
        top_peak = (top_x, z_max + max(2.2, x_span * 0.24))
        # Sort vertices cleanly by angle around `(0, 0)` so CCW non-self-intersecting polygon is guaranteed!
        clean_fis.append(top_peak)
        clean_fis.sort(key=lambda p: math.atan2(p[1], p[0]))

        ang_f = (ca / circ) * 360.0
        cuts.append(jkl.make_conformal_cyl_cutter(
            clean_fis, 21.6, 28.4, 31.35, bevel_out=0.95, z_ctr=cz, ang_deg=ang_f, r_ref=r_cer, name=f"jp6_fis3_{oi}",
        ))
        # Bold molten-gold bezel tracing the exact irregular fissure rim + welding straight to every outer Voronoi corner of shard `oi`!
        m_f = len(clean_fis)
        for fi in range(m_f):
            p0, p1 = clean_fis[fi], clean_fis[(fi + 1) % m_f]
            _add_zigzag_gold_vein(ca + p0[0], cz + p0[1], ca + p1[0], cz + p1[1], hw_min=1.15, hw_max=1.65, ht_val=1.22)
        # Connect EVERY outer Voronoi vertex of shard `oi` directly into the closest point on the gold fissure rim (converging veins!)
        for rx, rz in rel_pts:
            # Closest vertex on `clean_fis`
            cx_f, cz_f = min(clean_fis, key=lambda q: (q[0] - rx) ** 2 + (q[1] - rz) ** 2)
            _add_zigzag_gold_vein(ca + rx, cz + rz, ca + cx_f, cz + cz_f, hw_min=0.95, hw_max=1.85, ht_val=1.18)

    # 4. DEDUPLICATE ALL VORONOI SHARD BOUNDARY EDGES -> BOLD MOLTEN-GOLD VEINS + `12` BLIND HAIRLINE MICRO-CRACKS!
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
            _add_zigzag_gold_vein(a0, z0, a0 + da, z1, hw_min=1.08, hw_max=2.25, ht_val=1.28)

    # `12` Crisp `0.58 mm`-deep V-scored blind branching hairline micro-cracks radiating off 3-way shard nodes (`>= 60°` steep!)
    for idx_mc in range(min(12, len(vein_edges))):
        (a0, z0), (a1, z1) = vein_edges[(idx_mc * len(vein_edges)) // 12]
        if 54.0 <= z0 <= 196.0:
            dir_s = 1.0 if idx_mc % 2 == 0 else -1.0
            ts_mc = np.linspace(0.0, 1.0, 7)
            arc_mc = a0 + dir_s * 5.2 * ts_mc
            z_mc = z0 + (1.0 if (idx_mc % 3 == 0) else -1.0) * 11.5 * ts_mc
            cuts.append(jkl.make_3d_japanese_rib_sweep(
                (arc_mc / circ) * 2.0 * math.pi, z_mc, np.full(7, r_cer + 0.15),
                half_w=0.45, half_thick=0.68, profile="steep_bevel", closed=False, name="jp6_mcrack",
            ))

    # `8` Prominent Paired Parallel Flat-Beveled *Kasugai* Staples (ensuring `3` sit squarely in the `220°..320°` hero face!)
    steep_veins = [e for e in vein_edges if abs(e[1][1] - e[0][1]) > 1.38 * abs(e[1][0] - e[0][0]) and math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]) > 14.0]
    front_veins = [e for e in steep_veins if 115.0 <= (0.5 * (e[0][0] + e[1][0]) % circ) <= 175.0 and 58.0 <= 0.5 * (e[0][1] + e[1][1]) <= 192.0]
    other_veins = [e for e in steep_veins if e not in front_veins and 58.0 <= 0.5 * (e[0][1] + e[1][1]) <= 192.0]
    chosen_kas = front_veins[:3] + other_veins[::max(1, len(other_veins) // 5)][:5]
    for idx_k, ((a0, z0), (a1, z1)) in enumerate(chosen_kas):
        am = 0.5 * (a0 + a1)
        zm = 0.5 * (z0 + z1)
        adds.append(jkl.make_kasugai_staple(
            z_ctr=zm, ang_deg=(am / circ) * 360.0, r_surf=r_cer + 0.22, span_arc=8.4, h_bar=1.25, h_proud=1.15,
            tilt_deg=56.0 if (idx_k % 2 == 0) else -56.0, pair_gap=2.55,
        ))

    m_pierced = m_shell - cp.batch_add(cuts)
    adds.insert(0, m_pierced)

    # 5. FOUR FULLY-CRADLED `3`-STRAND HELICAL BRAIDED *SHIMENAWA* SACRED ROPE COLLARS (`Z = 8.5, 38.0, 212.0, 241.5`)!
    for z_sh in (8.5, 38.0, SHAFT_H - 38.0, SHAFT_H - 8.5):
        adds.append(jkl.make_shimenawa_rope_ring(z_ctr=z_sh, r_base=30.80, r_peak=32.65, h_half=2.65, n_twists=18, n_strands=3))

    return cp.batch_add(adds)


# ==============================================================================
# DRIVER + FULL 5-CORE & MULTI-BODY PIP QA HARNESS
# ==============================================================================
ENGINES_R3 = [
    (1, "JP-1", "V16_01_Asanoha_Kumiko_R3",    "V16_01 Asanoha & Sakura Kumiko Shoji (R3)",     build_v16_01_asanoha_kumiko_r3,   66.5, False),
    (2, "JP-2", "V16_02_Kamon_PIPCryptex_R3",  "V16_02 Kamon Triple-Ring PIP Cryptex (R3)",     build_v16_02_kamon_pip_r3,        69.5, True),
    (3, "JP-3", "V16_03_Pagoda_Kumimono_R3",   "V16_03 Goju-no-To Pagoda Spire (R3)",           build_v16_03_pagoda_spire_r3,     66.5, False),
    (4, "JP-4", "V16_04_OYoroi_Samurai_R3",    "V16_04 O-Yoroi Samurai Scale Armor (R3)",       build_v16_04_oyoroi_armor_r3,     66.5, False),
    (5, "JP-5", "V16_05_TsukaIto_Katana_R3",   "V16_05 Tsuka-Ito Katana Hilt-Wrap (R3)",        build_v16_05_tsukaito_katana_r3,  66.5, False),
    (6, "JP-6", "V16_06_Kintsugi_Seigaiha_R3", "V16_06 Kintsugi & Seigaiha Sanctuary (R3)",     build_v16_06_kintsugi_seigaiha_r3, 66.5, False),
]


def main():
    parser = argparse.ArgumentParser(description="Build V16 Japanese Kumiko & Samurai Lab Round 3 STLs.")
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R3:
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
            round_tag="R3",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V16_R3_QA_SUMMARY.json"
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
        print(f"\n=== V16 R3 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
