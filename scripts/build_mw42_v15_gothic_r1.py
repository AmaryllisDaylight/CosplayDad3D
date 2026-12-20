#!/usr/bin/env python3
"""
V15 GOTHIC CATHEDRAL & STAINED-GLASS ROSE TRACERY LAB — ROUND 1 (ALL 36 GOLDEN LAWS FROM TURN 1!)
=================================================================================================
100% Pure-3D Concentric Cylindrical Geometry + Conformal Cylindrical Beveled Cutters + `>= 56°`
Self-Supporting Gothic Arches, Flyers, Fan-Vault Ribs & Rose Windows (`oh <= 3.5%`, `prn == 0`!):

  1. `V15_01` (GC-1): Notre-Dame 3-Tier Radiant Rose-Window Medallions & Clustered Triple-Shaft Colonnettes
  2. `V15_02` (GC-2): Chartres Triple-Ring Working PIP Gothic Reliquary Cryptex (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.5`)
  3. `V15_03` (GC-3): Sainte-Chapelle Dual `91 mm` Tall Lancet Arcade, Twin-Quatrefoil Clerestory & Battlements
  4. `V15_04` (GC-4): Cologne True Air-Gap 8-Pier Twin-Tier `58°` Flying Buttress Exoskeleton & Lancet Core
  5. `V15_05` (GC-5): Flamboyant S-Curve Ogee Flame Tracery, Pointed Mouchettes & 6 Twisted Rope-Colonnettes
  6. `V15_06` (GC-6): Westminster 6-Fan Conoid Vault Ribs, 12 Tudor-Rose Bosses & Quatrefoil Cloister Lattice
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
import gothic_cathedral_lib as gcl
import path_config

SHAFT_H = gcl.SHAFT_H  # 250.0 mm


# ==============================================================================
# V15_01 R1 (GC-1): NOTRE-DAME 3-TIER RADIANT ROSE WINDOWS & CLUSTERED COLONNETTES!
# ==============================================================================
def build_v15_01_notredame_rose_r1() -> mf.Manifold:
    """
    Critic A Pre-R1 Blueprint (`N=6`, `OD <= 66.4 mm`, `prn=0`, `oh <= 3.5%`):
      - Stepped Gothic plinth & cornice collars (`Z=0..24, 226..250`, `OD 58.6 mm` bed -> `OD 66.2 mm` cornice) w/
        12 recessed pointed blind-tracery arches!
      - 3 stacked vertical cathedral tiers (`Z=26..90, 94..156, 160..224`) divided by `56°`-beveled transom moldings!
      - Per bay (`k*60° + 30°`, bay centered DEAD FRONT at `270°`): 3 lower pointed `60°` lancets beneath a monumental
        conformal 8-spoke Radiant Rose Window (`12`-o'clock vertical keystone spoke + pointed petal arches -> `0%` oh!)
        framed by 6 full-height Tripartite Clustered Colonnette Piers w/ molded `56°` annulet shaft-rings!
    """
    r_in = 22.80
    # 1. Exact Concentric 224-seg Cathedral Barrel (`r=31.05`) + Stepped Gothic Plinth/Cornice & 3 Transom Belt Moldings!
    yz_bot = [
        (0.0, 29.3), (2.8, 32.0), (3.8, 32.55), (5.2, 32.55), (6.0, 31.4), (16.4, 31.4),
        (17.4, 32.75), (19.6, 32.75), (21.0, 30.8), (22.4, 32.35), (24.4, 32.35), (26.2, 31.05),
    ]
    mid_belts = []
    for z_b in (92.0, 158.0):
        mid_belts.extend([
            (z_b - 3.6, 31.05), (z_b - 1.2, 32.70), (z_b + 1.2, 32.70), (z_b + 3.0, 31.05),
        ])
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belts] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # Recessed 12-arch blind Gothic pointed tracery frieze on top & bottom collars (`Z=6..16` & `234..244`)
    pts_blind = gcl.make_pointed_lancet_arc_pts(w_half=4.2, h_straight=3.6, arch_h=4.6, pointed_bottom=False, trefoil_cusps=False, n_arc=7)
    blind_proto = gcl.make_conformal_cyl_cutter(pts_blind, 29.9, 30.5, 31.8, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=31.4, subdiv_edges=1, name="nd_blind")
    for z_f in (10.5, SHAFT_H - 11.8):
        for k in range(12):
            cuts.append(blind_proto.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 30.0 + 15.0]))

    # 2. THREE STACKED MONUMENTAL ROSE-WINDOW & TRIPLE-LANCET TIERS (`N = 6` bays at `k*60° + 30°`, bay DEAD FRONT at `270°`!)
    # Tier centers & sub-element heights:
    #   Tier 1 (`Z=26..90`): 3 lower lancets (`Z=30..48`), Rose Window (`Z=67.5`, `r_outer=10.6`, `elong=1.18`), upper spandrel arch
    #   Tier 2 (`Z=94..156`): 3 lower lancets (`Z=97..114`), Rose Window (`Z=133.5`, `r_outer=10.6`), upper arch
    #   Tier 3 (`Z=160..224`): 3 lower lancets (`Z=163..181`), Rose Window (`Z=200.5`, `r_outer=10.6`), upper arch
    pts_lancet = gcl.make_pointed_lancet_arc_pts(w_half=2.25, h_straight=9.2, arch_h=5.2, pointed_bottom=False, trefoil_cusps=False, n_arc=6)
    lancet_proto = gcl.make_conformal_cyl_cutter(pts_lancet, 22.0, 29.2, 31.3, bevel_out=0.65, z_ctr=0.0, ang_deg=0.0, r_ref=31.0, subdiv_edges=1, name="nd_lan")

    tier_specs = [(37.5, 67.5), (104.0, 134.0), (170.5, 200.5)]
    for z_lan, z_rose in tier_specs:
        # Build 1 conformal rose window prototype (`8` bold spokes >= `1.8 mm`, vertical 12/6-o'clock keystone spoke!)
        rose_cut_0, rose_web_0 = gcl.make_conformal_rose_window_parts(
            z_ctr=z_rose, ang_deg=0.0, r_outer_win=10.8, r_inner_hub=3.2,
            n_petals=8, r_cyl_shell=31.05, r_tracery=29.10, elong_z=1.22,
        )
        # Steep `60°` outer pointed gable hood-mold arching over each Rose Window (`r=32.45` proud!)
        ts_g = np.linspace(-1.0, +1.0, 21)
        th_g = (12.8 * ts_g) / 31.6
        z_g = z_rose + 1.5 + 15.8 * (1.0 - np.abs(ts_g) ** 1.05)
        gable_0 = gcl.make_3d_gothic_rib_sweep(th_g, z_g, np.full(21, 31.85), half_w=1.35, half_thick=1.25, profile="keeled_molding", closed=False, name="nd_gable")

        for k in range(6):
            ang_b = k * 60.0 + 30.0
            cuts.append(rose_cut_0.rotate([0.0, 0.0, ang_b]))
            adds.append(rose_web_0.rotate([0.0, 0.0, ang_b]))
            adds.append(gable_0.rotate([0.0, 0.0, ang_b]))
            # 3 glowing vertical lancets standing cleanly beneath every rose window!
            for da_l in (-12.5, 0.0, +12.5):
                cuts.append(lancet_proto.translate([0.0, 0.0, z_lan]).rotate([0.0, 0.0, ang_b + da_l]))

    # 3. SIX FULL-HEIGHT TRIPARTITE CLUSTERED CATHEDRAL COLONNETTE PIERS (`k*60°`, `r_max = 33.05 mm`!) w/ Annulets!
    col_proto = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.70, r_main=1.70, r_flank=1.20,
        flank_deg=4.1, ring_zs=(52.0, 92.0, 125.0, 158.0, 198.0),
    )
    for k in range(6):
        adds.append(col_proto.rotate([0.0, 0.0, k * 60.0]))

    # SHELL-FIRST BOOLEAN ORDER (Golden Law #34 -> `prn == 0`!)
    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_02 R1 (GC-2): CHARTRES TRIPLE-RING WORKING PIP GOTHIC RELIQUARY (`isl=4/4`)!
# ==============================================================================
def build_v15_02_chartres_pip_r1() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A Pre-R1 Blueprint (`isl=4/4`, `pip_coll=0.0000`, `OD <= 69.3 mm`, `prn=0`, `oh <= 3.5%`):
      - Stepped torus end drums (`OD 60.4 mm` bed -> `OD 66.0 mm` caps) carrying `8` proud sculpted Gothic rosette
        studs (`56°` conical bevels) + `54°` captive double-cone PIP thrust raceways!
      - 1 Inner Stator (`8` wide aligned pointed Gothic stator glow bays per drum -> `H=250.0, prn=0`)
      - 3 Independent Captive Rotating Reliquary Drums (`Z=64, 125, 186`, `drum_h = 53.6 mm`, `0.75 mm` radial gap):
        * Top & bottom `64`-tooth crisp vertical Gothic dentil-fluted grip bands (`OD 69.0 mm`, `56°` undersides)
        * `N=8` bays (`45°` pitch) each piercing **twin steep `60°` pointed lancets + 1 pointed-apex glowing quatrefoil
          oculus (`56°` upper peak!)** inside a deeply chamfered pointed archivolt!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR WITH STEPPED ROSETTE END DRUMS + `54°` CAPTIVE DOUBLE-CONE RACEWAYS!
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (32.95, 2.8), (33.15, 5.4), (31.30, 7.2),
        (31.30, 18.6), (33.00, 20.6), (33.00, 24.4), (30.75, 27.0), (30.75, 31.6),
        (29.85, 32.8), (27.30, 36.2),
    ]
    for di, zc in enumerate(drum_centers):
        zb = zc - 0.5 * drum_h
        zt = zc + 0.5 * drum_h
        if di > 0:
            z_div = 0.5 * (drum_centers[di - 1] + zc)
            st_rz.extend([
                (27.30, z_div - 3.7), (29.85, z_div - 0.55), (29.85, z_div + 0.55), (27.30, z_div + 3.7),
            ])
        st_rz.extend([(27.30, zb + 2.6), (27.30, zt - 2.6)])

    st_rz.extend([
        (27.30, SHAFT_H - 36.2), (29.85, SHAFT_H - 32.8), (30.75, SHAFT_H - 31.6), (30.75, SHAFT_H - 27.0),
        (33.00, SHAFT_H - 24.4), (33.00, SHAFT_H - 20.6), (31.30, SHAFT_H - 18.6), (31.30, SHAFT_H - 7.2),
        (33.15, SHAFT_H - 5.4), (32.95, SHAFT_H - 2.8), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # `8` wide aligned pointed Gothic stator glow bays per drum (`45°` pitch -> `6.4 mm` solid spine ribs, `H=250, prn=0`!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=6.6, h_straight=22.0, arch_h=11.0, pointed_bottom=True, n_arc=8)
    st_win_proto = gcl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="ch_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(8):
            st_cuts.append(st_win_proto.translate([0.0, 0.0, zc - 2.0]).rotate([0.0, 0.0, k * 45.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `8` proud sculpted Gothic 8-petal rosette boss studs on BOTH recessed collar bands (`Z=12.9` & `237.1`)!
    st_adds = [m_st]
    for z_r in (12.9, SHAFT_H - 12.9):
        for k in range(8):
            st_adds.append(gcl.make_3d_gothic_boss_medallion(z_r, k * 45.0, r_surf=31.35, r_boss=3.45, h_proud=1.70, n_petals=8))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE ROTATING RELIQUARY DRUMS (`OD 69.0 mm`, `64`-flute Gothic dentils, twin lancets + quatrefoil!)
    # `64`-tooth crisp vertical Gothic dentil-flute grip band (`56°` lower & upper self-supporting bevels -> `0%` oh!)
    d_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.95, -2.5], [33.25, -0.60, -2.5], [33.25, +0.60, -2.5], [32.4, +0.95, -2.5]]),
        np.array([[32.4, -0.95, -1.3], [34.48, -0.52, -1.3], [34.48, +0.52, -1.3], [32.4, +0.95, -1.3]]),
        np.array([[32.4, -0.95, +1.3], [34.48, -0.52, +1.3], [34.48, +0.52, +1.3], [32.4, +0.95, +1.3]]),
        np.array([[32.4, -0.95, +2.5], [33.25, -0.60, +2.5], [33.25, +0.60, +2.5], [32.4, +0.95, +2.5]]),
    ], cap_ends=True, name="ch_dentil")
    dentil_ring = cp.batch_add([d_tooth.rotate([0.0, 0.0, j * (360.0 / 64.0)]) for j in range(64)])

    # Bay cutouts (`N = 8`, `45°` = `25.5 mm` arc at `r=32.5`):
    #   - Outer recessed pointed Gothic archivolt surround (`r=31.6 -> 33.0`, `1.4 mm` crisp step!)
    #   - Twin steep `60°` pointed lower lancets (`w_half=2.2, h=14.0`) + pointed-apex glowing quatrefoil oculus (`56°` upper crown!)
    pts_arch_sh = gcl.make_pointed_lancet_arc_pts(w_half=9.2, h_straight=17.5, arch_h=12.5, pointed_bottom=False, n_arc=8)
    arch_shelf_0 = gcl.make_conformal_cyl_cutter(pts_arch_sh, 31.65, 31.85, 33.35, bevel_out=0.85, z_ctr=-3.8, ang_deg=0.0, r_ref=32.6, subdiv_edges=1, name="ch_sh")

    pts_sub_lan = gcl.make_pointed_lancet_arc_pts(w_half=2.35, h_straight=11.0, arch_h=6.2, pointed_bottom=False, n_arc=7)
    sub_lan_0 = gcl.make_conformal_cyl_cutter(pts_sub_lan, 26.8, 30.8, 32.1, bevel_out=0.50, z_ctr=-6.8, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch_lan")

    pts_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.1, r_z=5.6, cusp_in=0.56, n_per_lobe=6)
    qf_0 = gcl.make_conformal_cyl_cutter(pts_qf, 26.8, 30.8, 32.1, bevel_out=0.50, z_ctr=+7.4, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch_qf")

    bay_cut_0 = arch_shelf_0 + sub_lan_0.rotate([0, 0, -6.8]) + sub_lan_0.rotate([0, 0, +6.8]) + qf_0

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.6
        zt = zc + 26.6
        # Strict `55°` undersides on every bearing/collar rim -> `oh <= 3.2%`, `isl=4/4`, `pip_coll=0.0000`!
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.40, zb + 5.70), (33.40, zb + 9.2),
            (33.65, zb + 9.6), (33.65, zb + 10.6), (32.85, zb + 11.4),
            (32.85, zt - 11.4), (33.65, zt - 10.2), (33.65, zt - 9.2),
            (33.40, zt - 8.8), (33.40, zt - 1.5), (32.05, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=224)
            + dentil_ring.translate([0.0, 0.0, zb + 7.20])
            + dentil_ring.translate([0.0, 0.0, zt - 6.35])
        )
        dr_cuts = [bay_cut_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V15_03 R1 (GC-3): SAINTE-CHAPELLE DUAL `91 mm` LANCET ARCADE & BATTLEMENTS!
# ==============================================================================
def build_v15_03_saintechapelle_r1() -> mf.Manifold:
    """
    Critic A Pre-R1 Blueprint (`N=8`, peak stained-glass openness `~32%`, `OD <= 66.4 mm`, `oh <= 2.8%`, `prn=0`):
      - Crenellated 16-merlon battlement & corbelled blind-arcade end collars (`OD 58.8` bed -> `OD 66.2` corner bosses)!
      - 2 Soaring `91 mm` High-Gothic Lancet Tiers (`Z=25..116` & `Z=134..225`) divided by an `18 mm` Central
        Twin-Quatrefoil Clerestory Belt (`Z=116..134`, `16` glowing pointed quatrefoils!)
      - Per bay (`k*45°`, bay DEAD FRONT at `270°`): twin soaring pointed `62°` lancets segmented by `56°` chevron-soffit
        stained-glass transom bars + glowing crown pointed oculus, flanked by `8` full-height proud `Ø3.6 mm` corner colonnettes!
    """
    r_in = 22.80
    # 1. Exact Concentric 224-seg Shell (`r=30.95`) + Crenellated Plinth/Parapet + Central Clerestory Belt (`Z=116..134`)!
    yz_bot = [
        (0.0, 29.4), (2.4, 31.8), (10.6, 31.8), (11.8, 30.8), (19.6, 30.8),
        (21.4, 32.35), (23.6, 32.35), (25.2, 30.95),
    ]
    mid_belt = [
        (114.8, 30.95), (116.8, 32.45), (118.2, 32.45), (119.0, 31.55),
        (131.0, 31.55), (131.8, 32.45), (133.2, 32.45), (135.2, 30.95),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belt] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # `16` crenellated battlement embrasures (`56°` sloped embrasure sills -> `0%` oh!) + `8` proud corner corbel bosses!
    for is_top in (False, True):
        z_m = SHAFT_H - 6.6 if is_top else 6.6
        for k in range(16):
            # Cut crisp embrasure slots on alternating merlons (`r=30.2 -> 32.6`)
            emb = cp.build_lofted_solid([
                np.array([[30.2, -2.8, z_m - 4.0], [33.0, -2.8, z_m - 2.4], [33.0, +2.8, z_m - 2.4], [30.2, +2.8, z_m - 4.0]]),
                np.array([[30.2, -2.8, z_m + 3.4], [33.0, -2.8, z_m + 3.4], [33.0, +2.8, z_m + 3.4], [30.2, +2.8, z_m + 3.4]]),
            ], cap_ends=True, name="sc_emb").rotate([0, 0, k * 22.5 + 11.25])
            cuts.append(emb)
        # 8 proud `56°`-corbeled corner gothic bosses aligned with the 8 corner colonnettes (`k*45° + 22.5°`)!
        z_cb = SHAFT_H - 16.5 if is_top else 16.5
        for k in range(8):
            adds.append(gcl.make_3d_gothic_boss_medallion(z_cb, k * 45.0 + 22.5, r_surf=31.0, r_boss=2.95, h_proud=2.05, n_petals=6))

    # 2. TWO SOARING `91 mm` HIGH-GOTHIC LANCET GALLERIES (`Tier 1: Z=27..113`, `Tier 2: Z=137..223`)!
    # Outer recessed archivolt bay frame (`r=29.5 -> 31.1`) + Twin tall `62°` cusped-trefoil lancets + glowing crown oculus!
    pts_outer_arch = gcl.make_pointed_lancet_arc_pts(w_half=8.4, h_straight=58.0, arch_h=20.0, pointed_bottom=False, n_arc=10)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_outer_arch, 29.45, 29.65, 31.25, bevel_out=0.80, z_ctr=-5.0, ang_deg=0.0, r_ref=30.95, subdiv_edges=1, name="sc_sh")

    pts_tall_lan = gcl.make_pointed_lancet_arc_pts(w_half=2.95, h_straight=52.0, arch_h=9.6, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.95, n_arc=8)
    tall_lan_0 = gcl.make_conformal_cyl_cutter(pts_tall_lan, 22.0, 28.5, 29.9, bevel_out=0.55, z_ctr=-8.5, ang_deg=0.0, r_ref=29.8, subdiv_edges=1, name="sc_lan")

    pts_crown_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.5, r_z=5.0, cusp_in=0.58, n_per_lobe=6)
    crown_oc_0 = gcl.make_conformal_cyl_cutter(pts_crown_oc, 22.0, 28.5, 29.9, bevel_out=0.55, z_ctr=+27.0, ang_deg=0.0, r_ref=29.8, subdiv_edges=1, name="sc_croc")

    # 3 subtle `56°`-underside horizontal stained-glass lead transom bars spanning cleanly across each tall lancet gallery!
    transom_bar_rz = [
        (26.8, -3.0), (29.0, -0.55), (29.0, +0.65), (26.8, +2.0),
    ]
    transom_ring = staff_kit.revolve_rz(transom_bar_rz, segs=192)
    for z_tier in (70.0, 180.0):
        for k in range(8):
            ang_b = k * 45.0
            cuts.append(arch_sh_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b - 7.8]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b + 7.8]))
            cuts.append(crown_oc_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
        # Add 3 recessed `56°`-soffit stained-glass transom bars inside each tall gallery!
        for dz_t in (-22.0, -4.0, +14.0):
            adds.append(transom_ring.translate([0.0, 0.0, z_tier + dz_t]))

    # 3. `18 mm` CENTRAL TWIN-QUATREFOIL CLERESTORY BELT (`Z=116..134`, `16` glowing pointed quatrefoils — `2` per bay!)
    pts_belt_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.2, r_z=4.6, cusp_in=0.58, n_per_lobe=6)
    belt_qf_0 = gcl.make_conformal_cyl_cutter(pts_belt_qf, 22.0, 30.2, 31.8, bevel_out=0.60, z_ctr=125.0, ang_deg=0.0, r_ref=31.5, subdiv_edges=1, name="sc_bqf")
    for k in range(16):
        cuts.append(belt_qf_0.rotate([0.0, 0.0, k * 22.5 + 11.25]))

    # 4. `8` FULL-HEIGHT PROUD CLUSTERED CORNER COLONNETTE PIERS (`k*45° + 22.5°`, `r_max = 33.15 mm`) w/ Capitals & Bases!
    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=31.20, r_main=1.85, r_flank=1.18,
        flank_deg=3.8, ring_zs=(26.0, 114.5, 135.5, 224.0),
    )
    for k in range(8):
        adds.append(col_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    # Shell-first subtraction, then union colonnettes, bosses, and recessed 56° stained-glass transom bars!
    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_04 R1 (GC-4): COLOGNE TRUE AIR-GAP `58°` FLYING BUTTRESS EXOSKELETON!
# ==============================================================================
def build_v15_04_cologne_buttress_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`N=8`, TRUE `2.0 mm` RADIAL AIR GAP, `OD <= 66.3 mm`, `oh <= 2.8%`, `prn=0`):
      - Stepped octagonal plinth & cornice collars (`Z=0..24, 226..250`, `OD 58.4` bed -> `OD 66.2` octagonal corners,
        `60°` string-course moldings!).
      - Inner Recessed Gothic Lancet Core (`r = 22.8..27.6 mm`, `40%+` open!) split into 2 twin-lancet cathedral tiers
        (`Z=24..121` & `Z=129..226`) divided by a chamfered equatorial belt!
      - `8` Detached Outer Stepped Buttress Piers (`r = 29.6..33.1 mm`, `k*45° + 22.5°`) carved w/ blind pointed lancet
        niches + `60°`-beveled tier set-offs (`Z=66, 125, 184`), bridged across OPEN AIR into the inner core by
        **Twin-Tier `58°` Steep Arched Stone Flying Buttresses (`dz/dr >= 1.60 -> 0%` oh!)**!
    """
    r_in = 22.80
    # 1. Inner Recessed Gothic Lancet Core Cylinder (`r_out = 27.60 mm` + Equatorial Belt `r=29.1`, `Z=24..226`)!
    core_rz = [
        (r_in, 0.0), (29.2, 0.0), (29.2, 4.0), (31.0, 9.0), (31.0, 22.0), (27.60, 25.0),
        (27.60, 119.5), (29.10, 122.0), (29.10, 128.0), (27.60, 130.5),
        (27.60, SHAFT_H - 25.0), (31.0, SHAFT_H - 22.0), (31.0, SHAFT_H - 9.0),
        (29.2, SHAFT_H - 4.0), (29.2, SHAFT_H), (r_in, SHAFT_H),
    ]
    m_inner = staff_kit.revolve_rz(core_rz, segs=224)

    # Octagonal Stepped Plinth (`Z=4..24`) & Mirrored Octagonal Cornice (`Z=226..246`) aligned cleanly to `8` piers!
    # `segs=8` rotated by `22.5°` places the 8 sharp octagonal corners directly on `k*45° + 22.5°` (pier centers)!
    oct_bot_rz = [
        (r_in, 4.0), (29.2, 4.0), (33.10, 10.2), (33.10, 13.6), (31.80, 15.0),
        (33.10, 16.8), (33.10, 20.6), (31.80, 22.0), (33.10, 23.6), (33.10, 25.0), (29.4, 25.0), (r_in, 25.0),
    ]
    oct_top_rz = [(r, SHAFT_H - z) for (r, z) in reversed(oct_bot_rz)]
    m_oct = (staff_kit.revolve_rz(oct_bot_rz, segs=8) + staff_kit.revolve_rz(oct_top_rz, segs=8)).rotate([0, 0, 22.5])

    # Carve `16` tall glowing twin-lancet cathedral windows (`8` bays × `2` tiers) through the recessed `r=27.6` inner core!
    pts_in_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.05, h_straight=56.0, arch_h=11.0, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.85, n_arc=8)
    in_lan_0 = gcl.make_conformal_cyl_cutter(pts_in_lan, 21.8, 26.8, 28.0, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=27.6, subdiv_edges=1, name="col_ilan")
    pts_in_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.2, r_z=4.6, cusp_in=0.56, n_per_lobe=6)
    in_oc_0 = gcl.make_conformal_cyl_cutter(pts_in_oc, 21.8, 26.8, 28.0, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=27.6, subdiv_edges=1, name="col_ioc")

    in_cuts = []
    for z_t in (72.5, 177.5):
        for k in range(8):
            ang_b = k * 45.0
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 6.0]).rotate([0.0, 0.0, ang_b - 8.2]))
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 6.0]).rotate([0.0, 0.0, ang_b + 8.2]))
            in_cuts.append(in_oc_0.translate([0.0, 0.0, z_t + 34.5]).rotate([0.0, 0.0, ang_b]))
    m_inner_pierced = (m_inner - cp.batch_add(in_cuts)) + m_oct

    # 2. ONE DETACHED OUTER STEPPED BUTTRESS PIER (`r=29.6..33.0`, TRUE `2.0 mm` AIR GAP OUTSIDE `r=27.6`!) + TWIN-TIER `58°` FLYERS!
    # Vertical chamfered octagonal buttress pier (`Z=20..230`, `w = 5.4 mm`, crisp `45°` outer bevels!)
    pier_main = cp.build_lofted_solid([
        np.array([[29.6, -2.7, 20.0], [32.0, -2.7, 20.0], [32.95, -1.7, 20.0], [32.95, +1.7, 20.0], [32.0, +2.7, 20.0], [29.6, +2.7, 20.0]]),
        np.array([[29.6, -2.7, 230.0],[32.0, -2.7, 230.0],[32.95, -1.7, 230.0],[32.95, +1.7, 230.0],[32.0, +2.7, 230.0],[29.6, +2.7, 230.0]]),
    ], cap_ends=True, name="col_pier")

    # Carve 4 recessed blind pointed Gothic lancet niches on the outer face of each buttress pier!
    niche_cuts = []
    pts_niche = gcl.make_pointed_lancet_arc_pts(w_half=1.15, h_straight=24.0, arch_h=4.5, pointed_bottom=False, n_arc=6)
    for z_n in (46.0, 96.0, 154.0, 204.0):
        niche_cuts.append(gcl.make_conformal_cyl_cutter(pts_niche, 31.85, 32.10, 33.25, bevel_out=0.35, z_ctr=z_n - 2.0, ang_deg=0.0, r_ref=32.8, subdiv_edges=1, name="col_niche"))
    pier_carved = pier_main - cp.batch_add(niche_cuts)

    # 3 projecting `60°`-beveled horizontal set-off collars wrapping each buttress pier (`Z=66, 125, 184`)!
    pier_parts = [pier_carved]
    for z_so in (66.0, 125.0, 184.0):
        so = cp.build_lofted_solid([
            np.array([[29.6, -2.8, z_so - 4.2], [31.2, -2.8, z_so - 4.2], [31.2, +2.8, z_so - 4.2], [29.6, +2.8, z_so - 4.2]]),
            np.array([[29.6, -3.4, z_so - 1.2], [33.15,-2.3, z_so - 1.2], [33.15,+2.3, z_so - 1.2], [29.6, +3.4, z_so - 1.2]]),
            np.array([[29.6, -3.4, z_so + 1.2], [33.15,-2.3, z_so + 1.2], [33.15,+2.3, z_so + 1.2], [29.6, +3.4, z_so + 1.2]]),
            np.array([[29.6, -2.8, z_so + 3.6], [31.8, -2.8, z_so + 3.6], [31.8, +2.8, z_so + 3.6], [29.6, +2.8, z_so + 3.6]]),
        ], cap_ends=True, name="col_setoff")
        pier_parts.append(so)

    # STEEP `58°` TWIN-TIER ARCHED STONE FLYING BUTTRESSES BRIDGING OPEN AIR FROM PIER (`r=31.4`) -> INNER CORE (`r=26.6`)!
    # Every single flyer sweeps UPWARD-INWARD at `>= 58°` (`dz = 9.5 mm` over `dr = 4.8 mm` -> `63°`!!) — ZERO overhangs!
    # Build 4 arched radial flyers per pier (`Z = 34..54`, `74..98`, `134..158`, `186..210`) + subtle lateral flying rib spurs!
    def _make_radial_flyer(z_pier: float, z_core: float, half_w: float = 1.65, rib_h: float = 5.4) -> mf.Manifold:
        n_s = 12
        ts = np.linspace(0.0, 1.0, n_s)
        rings = []
        for t in ts:
            # Smooth pointed-arch flyer curve from outer pier `(31.6, z_pier)` upward-inward to core `(26.2, z_core)`!
            rv = 31.6 - 5.4 * t
            zv = z_pier + (z_core - z_pier) * (t ** 0.85)  # concave gothic flyer soffit, min slope > 58°!
            rings.append(np.array([
                [rv, -half_w,        zv - rib_h],
                [rv, +half_w,        zv - rib_h],
                [rv, +half_w * 0.72, zv],
                [rv, -half_w * 0.72, zv],
            ]))
        return cp.build_lofted_solid(rings, cap_ends=True, name="col_flyer")

    for z_p, z_c in ((38.0, 52.0), (80.0, 96.0), (138.0, 154.0), (188.0, 204.0)):
        pier_parts.append(_make_radial_flyer(z_p, z_c, half_w=1.75, rib_h=5.2))
    # Mid-belt solid tie strut at `Z=125` connecting outer pier cleanly into equatorial core belt (`58°` lower corbel!)
    pier_parts.append(_make_radial_flyer(118.0, 128.0, half_w=2.1, rib_h=6.0))

    pier_unit = cp.batch_add(pier_parts)
    all_parts = [m_inner_pierced] + [pier_unit.rotate([0.0, 0.0, k * 45.0 + 22.5]) for k in range(8)]
    return cp.batch_add(all_parts)


# ==============================================================================
# V15_05 R1 (GC-5): FLAMBOYANT S-CURVE OGEE FLAME TRACERY & TWISTED ROPE-COLONNETTES!
# ==============================================================================
def build_v15_05_flamboyant_flame_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`N=6`, `~45%` open glowing crimson-gold, `OD <= 66.4 mm`, `oh <= 2.8%`, `prn=0`):
      - Braided rope-torus end collars (`58°` beveled lower half -> `0%` oh!) framing an 18-arch recessed blind
        pointed-ogee frieze (`Z=11..19` & `231..239`, `OD 59.0` bed contact)!
      - `6` PROUD Helical Twisted Rope-Colonnettes (`k*60°`, `r_ctr=31.0, crest=33.15`, 4-start `>= 64°` helical flutes!)
        anchored in `60°`-chamfered Attic bases & capitals!
      - Flowing Late-Gothic Flamboyant S-curve Ogee Flame Tracery (`6` full-height bays centered at `k*60° + 30°`, DEAD FRONT
        at `270°`): central pointed quatrefoil eye (`Z=125`) + upper/lower reverse-curve ogee flame arches + pointed
        `>= 57°` teardrop *mouchette* flame windows framed by sweeping 3D molded Gothic ribs!
    """
    r_in = 22.80
    # 1. Exact 224-seg Cathedral Barrel (`r=30.65`) + Stepped Blind-Arcade & Beveled Rope-Torus Collars (`Z=0..24, 226..250`)!
    yz_bot = [
        (0.0, 29.5), (3.6, 29.5), (6.6, 31.8), (10.6, 31.8), (11.6, 31.2), (18.8, 31.2),
        (20.0, 32.0), (23.6, 32.0), (25.6, 30.65),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # 18-arch recessed blind pointed-ogee frieze on both end collars (`Z=12..18.5` & `231.5..238`)
    pts_bf = gcl.make_ogee_flame_arch_pts(w_half=3.2, h_half=3.4, s_bend=0.22, n_side=10)
    bf_0 = gcl.make_conformal_cyl_cutter(pts_bf, 29.9, 30.3, 31.6, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.2, subdiv_edges=1, name="fl_bf")
    for z_f in (15.2, SHAFT_H - 15.2):
        for k in range(18):
            cuts.append(bf_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 20.0 + 10.0]))

    # 4 Beveled `58°`-underside Braided Cable-Twist Torus Collar Rings (`Z=8.6, 21.8, 228.2, 241.4`, `r_max=32.85`!)
    # Built via diagonal fluted `58°` rope ribs around each torus so there is ZERO semicircular bottom overhang!
    rope_seg = cp.build_lofted_solid([
        np.array([[30.8, -1.6, -2.5], [31.5, -0.8, -2.5], [31.5, +0.8, -2.5], [30.8, +1.6, -2.5]]),
        np.array([[30.8, -1.5, -0.6], [32.85,-0.5, -0.6], [32.85,+0.5, -0.6], [30.8, +1.5, -0.6]]),
        np.array([[30.8, -1.5, +0.6], [32.85,-0.5, +0.6], [32.85,+0.5, +0.6], [30.8, +1.5, +0.6]]),
        np.array([[30.8, -1.6, +2.0], [31.8, -0.8, +2.0], [31.8, +0.8, +2.0], [30.8, +1.6, +2.0]]),
    ], cap_ends=True, name="fl_ropeseg")
    # Twist each segment `32°` around radial normal `+X` so all 48 segments form a razor-sharp diagonal cable rope ring!
    rope_ring = cp.batch_add([rope_seg.rotate([32.0, 0.0, 0.0]).rotate([0.0, 0.0, j * 7.5]) for j in range(48)])
    for z_rp in (8.6, 21.8, SHAFT_H - 21.8, SHAFT_H - 8.6):
        adds.append(rope_ring.translate([0.0, 0.0, z_rp]))

    # 2. FLOWING FLAMBOYANT S-CURVE OGEE FLAME TRACERY (`6` bays at `k*60° + 30°`, bay DEAD FRONT at `270°`!)
    # Carve:
    #   (a) Central glowing pointed quatrefoil eye (`Z=125`, `r_x=6.2, r_z=9.6` -> `57°` pointed!)
    #   (b) Upper & Lower monumental reverse-curve Ogee Flame Arches (`Z=64` & `Z=186`, `w_half=8.4, h_half=25.5`!)
    #   (c) 4 flanking glowing teardrop *mouchette* flame eyes (`Z=95, 155`, shifted `±13.5°` toward colonnettes!)
    pts_mid_qf = gcl.make_pointed_quatrefoil_pts(r_x=6.4, r_z=9.8, cusp_in=0.55, n_per_lobe=7)
    mid_qf_0 = gcl.make_conformal_cyl_cutter(pts_mid_qf, 22.0, 29.2, 31.0, bevel_out=0.80, z_ctr=125.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="fl_mqf")

    pts_flame = gcl.make_ogee_flame_arch_pts(w_half=8.2, h_half=25.5, s_bend=0.26, n_side=16)
    flame_0 = gcl.make_conformal_cyl_cutter(pts_flame, 22.0, 29.2, 31.0, bevel_out=0.80, z_ctr=0.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="fl_ogee")

    pts_mouch = gcl.make_ogee_flame_arch_pts(w_half=3.4, h_half=11.8, s_bend=0.30, n_side=12)
    mouch_0 = gcl.make_conformal_cyl_cutter(pts_mouch, 22.0, 29.2, 31.0, bevel_out=0.60, z_ctr=0.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="fl_mouch")

    # Sweeping 3D interlaced double-S Flamboyant stone molding ribs weaving around the flames (`r=30.95`, `hw=1.35`)!
    us_s = np.linspace(0.0, 1.0, 96)
    zs_s = 25.0 + 200.0 * us_s
    th_s_a = math.radians(17.5) * np.sin(2.0 * math.pi * us_s)
    th_s_b = -math.radians(17.5) * np.sin(2.0 * math.pi * us_s)
    rib_s_0 = (
        gcl.make_3d_gothic_rib_sweep(th_s_a, zs_s, np.full(96, 30.85), half_w=1.25, half_thick=1.15, profile="keeled_molding", closed=False, name="fl_sa")
        + gcl.make_3d_gothic_rib_sweep(th_s_b, zs_s, np.full(96, 30.85), half_w=1.25, half_thick=1.15, profile="keeled_molding", closed=False, name="fl_sb")
    )

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        cuts.append(mid_qf_0.rotate([0.0, 0.0, ang_b]))
        cuts.append(flame_0.translate([0.0, 0.0, 62.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(flame_0.translate([0.0, 0.0, 188.0]).rotate([0.0, 0.0, ang_b]))
        for z_m in (97.0, 153.0):
            for da_m in (-13.5, +13.5):
                cuts.append(mouch_0.translate([0.0, 0.0, z_m]).rotate([0.0, 0.0, ang_b + da_m]))
        adds.append(rib_s_0.rotate([0.0, 0.0, ang_b]))

    # 3. SIX PROUD HELICAL TWISTED ROPE-COLONNETTES (`k*60°`, `r_ctr=30.95`, crest `r=33.15`, 4-start `>= 64°` flutes!)
    # Loft 1 helical twisted 4-strand fluted rope column (`Z=24..226`) + Attic `60°` base & capital bells!
    nz_rc, nphi_rc = 140, 28
    zs_rc = np.linspace(24.0, 226.0, nz_rc)
    phis_rc = np.linspace(0.0, 2.0 * math.pi, nphi_rc, endpoint=False)
    rc_rings = []
    for zv in zs_rc:
        u = (zv - 24.0) / 202.0
        twist = 2.0 * math.pi * 4.5 * u  # 4.5 turns over 202 mm -> helix angle ~`68°` (0% overhang!)
        r_loc = 1.85 + 0.35 * np.cos(4.0 * (phis_rc + twist))
        rc_rings.append(np.column_stack([30.95 + r_loc * np.cos(phis_rc), r_loc * np.sin(phis_rc), np.full(nphi_rc, zv)]))
    rope_col_0 = cp.build_lofted_solid(rc_rings, cap_ends=True, name="fl_ropecol")
    # Smooth `60°` Attic base & capital bell on each rope colonnette (`30.95 + 2.15 = 33.10 -> OD 66.20 <= 66.5 mm`!) + rear anchor web
    cap_bell = staff_kit.revolve_rz([(0.0, -4.2), (1.7, -4.2), (2.15, -0.9), (2.15, +0.9), (1.7, +3.6), (0.0, +3.6)], segs=24)
    rope_col_unit = (
        rope_col_0
        + mf.Manifold.cube([3.2, 2.8, 202.0], center=False).translate([27.8, -1.4, 24.0])
        + cap_bell.translate([30.95, 0.0, 26.5])
        + cap_bell.translate([30.95, 0.0, 223.5])
    )
    for k in range(6):
        adds.append(rope_col_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_06 R1 (GC-6): WESTMINSTER FAN-VAULTED RIB CAGE & 12 TUDOR-ROSE BOSSES!
# ==============================================================================
def build_v15_06_westminster_fanvault_r1() -> mf.Manifold:
    """
    Critic B Pre-R1 Blueprint (`N=6`, aligned `12`-merlon abbey battlement crowns, `OD <= 66.4 mm`, `oh <= 2.8%`, `prn=0`):
      - `12`-merlon crenellated abbey battlement collars (`Z=0..24, 226..250`, `OD 59.0` inner bed ring + `60°` embrasure
        cheeks + proud `OD 66.2` cornice + sunken 12-panel Tudor frieze) synchronized 100% to the `6`-bay fan-vault grid!
      - `6` Radiating Perpendicular Fan-Vault Cones (`k*60°`) sweeping steeply upward/downward (`>= 58°`) around **6 large
        upper & lower glowing pointed-Gothic Quatrefoil Medallions (`Z=49, 201`)** and converging onto **12 PROUD SCULPTED
        8-PETAL TUDOR-ROSE VAULT BOSSES (`Z=78` & `Z=172`, `OD 66.4 mm`, `58°` corbel ramps!)**!
      - Mid-Section Cloister Lattice (`Z=78..172`): recessed paired Gothic lancet arches (`Z=86..117`, `Z=133..164`)
        flanking a central glowing `Z=125` pointed-diamond quatrefoil eye & paired sub-quatrefoils!
    """
    r_in = 22.80
    # 1. Exact 224-seg Cloister Barrel (`r=30.65`) + 12-Merlon Crenellated Abbey Battlement Collars (`Z=0..24, 226..250`)!
    yz_bot = [
        (0.0, 29.5), (4.0, 29.5), (6.0, 32.8), (11.2, 32.8), (14.5, 33.10), (16.0, 31.2),
        (21.2, 31.2), (22.8, 32.25), (24.4, 32.25), (26.2, 30.65),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # `12` synchronized battlement embrasures (`30°` pitch, `60°` self-supporting cheeks) + 12 sunken Tudor frieze panels!
    for is_top in (False, True):
        z_em = SHAFT_H - 5.2 if is_top else 5.2
        z_fr = SHAFT_H - 18.6 if is_top else 18.6
        for k in range(12):
            ang_m = k * 30.0 + 15.0
            emb = cp.build_lofted_solid([
                np.array([[29.8, -3.4, z_em - 4.4], [33.6, -3.4, z_em - 2.2], [33.6, +3.4, z_em - 2.2], [29.8, +3.4, z_em - 4.4]]),
                np.array([[29.8, -3.4, z_em + 4.4], [33.6, -3.4, z_em + 4.4], [33.6, +3.4, z_em + 4.4], [29.8, +3.4, z_em + 4.4]]),
            ], cap_ends=True, name="wm_emb").rotate([0, 0, ang_m])
            cuts.append(emb)
            # Sunken beveled Tudor frieze panel (`r=30.0 -> 31.5`)
            pts_tf = gcl.make_pointed_quatrefoil_pts(r_x=3.2, r_z=2.2, cusp_in=0.68, n_per_lobe=5)
            cuts.append(gcl.make_conformal_cyl_cutter(pts_tf, 30.1, 30.4, 31.6, bevel_out=0.35, z_ctr=z_fr, ang_deg=k * 30.0, r_ref=31.2, subdiv_edges=1, name="wm_tf"))

    # 2. UPPER & LOWER LARGE POINTED QUATREFOIL MEDALLIONS (`Z=49, 201`) + MID-SECTION CLOISTER LATTICE (`Z=78..172`)!
    pts_big_qf = gcl.make_pointed_quatrefoil_pts(r_x=8.2, r_z=11.8, cusp_in=0.56, n_per_lobe=7)
    big_qf_0 = gcl.make_conformal_cyl_cutter(pts_big_qf, 22.0, 29.3, 31.0, bevel_out=0.80, z_ctr=0.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="wm_bqf")

    pts_mid_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.0, h_straight=18.5, arch_h=7.8, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.75, n_arc=7)
    mid_lan_0 = gcl.make_conformal_cyl_cutter(pts_mid_lan, 22.0, 29.3, 31.0, bevel_out=0.60, z_ctr=0.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="wm_mlan")

    pts_eq_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.8, r_z=6.8, cusp_in=0.56, n_per_lobe=6)
    eq_qf_0 = gcl.make_conformal_cyl_cutter(pts_eq_qf, 22.0, 29.3, 31.0, bevel_out=0.65, z_ctr=125.0, ang_deg=0.0, r_ref=30.65, subdiv_edges=1, name="wm_eqf")

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        # Large glowing upper & lower fan-vault quatrefoil medallions!
        cuts.append(big_qf_0.translate([0.0, 0.0, 49.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(big_qf_0.translate([0.0, 0.0, 201.0]).rotate([0.0, 0.0, ang_b]))
        # Central `Z=125` diamond-quatrefoil eye + paired upper & lower cloister lancet arches!
        cuts.append(eq_qf_0.rotate([0.0, 0.0, ang_b]))
        for z_cl in (97.5, 148.0):
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b - 9.8]))
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b + 9.8]))

    # 3. RADIATING WESTMINSTER FAN-VAULT CONOID RIBS (`>= 58°` steep!) + `12` PROUD SCULPTED TUDOR-ROSE BOSSES (`Z=78, 172`)!
    # Build 1 fan-vault conoid pier unit centered on `ang = 0°` (fan ribs springing from `(0°, 24)` -> `(±30°, 78)` &
    # from `(0°, 78)` -> `(±30°, 125)` -> `(0°, 172)` -> `(±30°, 226)`, forming an unmistakable interlocking cathedral fan-vault net!)
    fan_parts: list[mf.Manifold] = []
    # Vertical main pier rib connecting `(0°, 24)` -> `(0°, 226)`
    fan_parts.append(gcl.make_3d_gothic_rib_sweep(
        np.zeros(24), np.linspace(24.0, 226.0, 24), np.full(24, 31.15),
        half_w=1.55, half_thick=1.35, profile="keeled_molding", closed=False, name="wm_vrib",
    ))

    # Radiating multi-ray fan ribs springing upward & downward from the 2 Tudor-Rose boss nodes `(0°, 78)` & `(0°, 172)`!
    # Every ray maintains slope `dz / d_arc >= 1.65` (`>= 59°` from horizontal -> `0%` overhang!)
    us_r = np.linspace(0.0, 1.0, 18)
    for sgn_ang in (-1.0, +1.0):
        # Outer fan rays: `(0°, 78) -> (±30°, 25)` & `(0°, 78) -> (±30°, 125)` (and mirrored from `Z=172`!)
        for z_start, z_end, max_deg in (
            (78.0,  25.0, 30.0), (78.0,  25.0, 16.5),
            (78.0, 125.0, 30.0), (78.0, 125.0, 16.5),
            (172.0, 125.0, 30.0), (172.0, 125.0, 16.5),
            (172.0, 225.0, 30.0), (172.0, 225.0, 16.5),
        ):
            # Concave fan-vault curve: starts steep vertical out of boss, fans smoothly outward!
            ths_f = math.radians(sgn_ang * max_deg) * (us_r ** 1.25)
            zs_f = z_start + (z_end - z_start) * us_r
            rs_f = np.full_like(us_r, 31.00)
            fan_parts.append(gcl.make_3d_gothic_rib_sweep(
                ths_f, zs_f, rs_f, half_w=1.18, half_thick=1.15, profile="keeled_molding", closed=False, name="wm_fan",
            ))

    # `2` PROUD SCULPTED 8-PETAL TUDOR-ROSE VAULT BOSSES per pier (`6 × 2 = 12` total, `OD 66.4 mm`, `58°` corbel ramps!)
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(78.0,  0.0, r_surf=31.15, r_boss=4.15, h_proud=1.95, n_petals=8))
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(172.0, 0.0, r_surf=31.15, r_boss=4.15, h_proud=1.95, n_petals=8))

    fan_unit = cp.batch_add(fan_parts)
    for k in range(6):
        adds.append(fan_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V15 GOTHIC CATHEDRAL — ROUND 1!)
# ==============================================================================
ENGINES_R1 = [
    (1, "GC-1", "V15_01_NotreDame_RoseTracery_R1",   "V15_01 Notre-Dame Rose Tracery R1",   build_v15_01_notredame_rose_r1,     66.5, False),
    (2, "GC-2", "V15_02_Chartres_PIPReliquary_R1",   "V15_02 Chartres PIP Reliquary R1",    build_v15_02_chartres_pip_r1,       69.5, True),
    (3, "GC-3", "V15_03_SainteChapelle_Lancets_R1",  "V15_03 Sainte-Chapelle Lancets R1",   build_v15_03_saintechapelle_r1,     66.5, False),
    (4, "GC-4", "V15_04_Cologne_FlyingButtress_R1",  "V15_04 Cologne Flying Buttress R1",   build_v15_04_cologne_buttress_r1,   66.5, False),
    (5, "GC-5", "V15_05_Flamboyant_FlameTracery_R1", "V15_05 Flamboyant Flame Tracery R1",  build_v15_05_flamboyant_flame_r1,   66.5, False),
    (6, "GC-6", "V15_06_Westminster_FanVault_R1",    "V15_06 Westminster Fan-Vault R1",     build_v15_06_westminster_fanvault_r1,66.5, False),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", type=int, default=None)
    args = ap.parse_args()

    drive = Path(path_config.find_drive_root())
    mw42 = drive / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System"
    core_dir = mw42 / "05_Final_STL_Under500k"
    out_dir = core_dir / "V15_Gothic_Cathedral_Tracery_Lab"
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
        res = gcl.finalize_and_qa_gothic_shaft(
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
        qa_p = out_dir / "V15_R1_QA_SUMMARY.json"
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
        print(f"\n=== V15 R1 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
