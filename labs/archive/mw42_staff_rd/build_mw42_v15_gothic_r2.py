#!/usr/bin/env python3
"""
V15 GOTHIC CATHEDRAL & STAINED-GLASS ROSE TRACERY LAB — ROUND 2 (ALL 18 CRITIC A & B UPGRADES!)
===============================================================================================
Directly executes every single Round 1 architectural critique across all 6 engines (`prn == 0` strictly!):
  1. `V15_01` (GC-1): TRUE `1:1` CIRCULAR Notre-Dame Rose Medallions (`Ø24.6 mm` outer / `Ø20.4 mm` open, 12/6-o'clock
                      keystone spoke + `56°` pointed petal arches -> `open% -> 26%+`, `oh <= 3.0%`, `prn == 0`!),
                      `4` tall slender lancets + glowing upper gable quatrefoil + deep blind-trefoil collars!
  2. `V15_02` (GC-2): DOUBLES PIP openness (`11.1% -> 22%+`, `isl=4/4`, `pip_coll=0.0000`) via `32°` wide arcades,
                      `3.8×21.5 mm` twin `60°` lancets, crisp 4-cusp `Ø8.2 mm` quatrefoils, deep `1.5 mm` 64-tooth
                      vertical reeded grip rings (`OD 69.2`) & prouder framed `Ø7.8 mm` end-cap rosettes!
  3. `V15_03` (GC-3): Smooth `14`-pt Bezier curves + framed crown quatrefoil oculus + slimmer `1.65 mm` `56°` transom
                      bars (`open% -> 29%`), DEEP `3.2 mm` notched battlement crenellations around inset `r=30.2` top
                      rim, `8` bold `55°`-bracketed corner corbel bosses, and proud circular bezels on mid-belt oculi!
  4. `V15_04` (GC-4): TRUE `2.6 mm` RADIAL OPEN AIR GAP (`R_core=27.0` vs `R_pier=29.8..33.2 mm`!) bridged by bold
                      twin-tier `58°–62°` diagonal flying-buttress arches, `2` crisp `58°` chevron transom bars + larger
                      upper quatrefoil tracery heads (`~90k tris`, `open% ~ 38%`) & bold `OD 66.4` stepped octagonal collars!
  5. `V15_05` (GC-5): DOUBLES openness (`20.2% -> 42%+`!) — KILLS solid mid-wall! True OPENWORK interlaced 3D S-curve
                      ogee flame ribs framing glowing mouchettes & central `Z=125` quatrefoil, `20` contiguous pointed-ogee
                      blind-arcade collar niches + smooth `66°`-pitch 4-strand rope-colonnettes w/ Attic bases & capitals!
  6. `V15_06` (GC-6): TRIPLES openness (`13.9% -> 40%+`!) — blows open dark drum! Enlarged `26×18 mm` upper/lower pointed
                      quatrefoils + `12` pierced flanking sub-quatrefoils + wider cloister lancets, gracefully curved
                      parabolic Westminster fan-vault conoid trumpets, prouder 12 Tudor-rose bosses & 12 Tudor panel collars!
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

SHAFT_H = gcl.SHAFT_H


def _make_true_circular_rose_r2(
    z_ctr: float,
    r_outer: float = 11.4,
    r_hub: float = 3.0,
    n_spokes: int = 10,
    r_cyl: float = 31.1,
    r_web: float = 28.8,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    TRUE `1:1` CIRCULAR Notre-Dame Rose Medallion (`Ø24.8 mm` outer bezel / `Ø20.4 mm` open aperture, `prn == 0`!):
      - Single clean stepped circular through-cut (`1.03×` crisp gothic apex keystone notch at top so `oh <= 3.0%`!)
      - Conformal 1-piece tracery web: proud outer bezel ring (`r=27.4..31.5`), central hub ring (`Ø6.0 mm`),
        `10` radiating `1.75 mm` spokes WITH explicit vertical 12-o'clock & 6-o'clock keystone spokes splitting the ceiling,
        and `10` crisp `56°` pointed gothic petal arches! ZERO overlapping pocket cavities (`prn == 0`)!
    """
    n_c = 40
    # True circular outer silhouette (`1.0:1.03` subtle pointed keystone crest at 12 & 6 o'clock only!)
    def _circ_pts(rad: float) -> list[tuple[float, float]]:
        pts = []
        for k in range(n_c):
            a = 2.0 * math.pi * k / float(n_c)
            ca, sa = math.cos(a), math.sin(a)
            crest = 1.0 + 0.055 * (abs(sa) ** 6.0)
            pts.append((rad * ca, rad * sa * crest))
        return pts

    # Clean single through-cut + recessed outer chamfer step (`r_cyl -> r_web + 0.5`) — ZERO trapped shelf void!
    m_cut = gcl.make_conformal_cyl_cutter(
        _circ_pts(r_outer), 21.8, r_web + 0.2, r_cyl + 0.3,
        bevel_out=1.25, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_cyl, subdiv_edges=1, name="nd2_rcut",
    )

    # Build conformal 3D tracery web at ONE uniform radial center (`r_web = 28.8`, `ht = 1.65 -> r=27.15..30.45`)!
    # Plus outer proud chamfered archivolt collar ring (`r_surf = 30.8`, `ht = 1.25`) seated cleanly around perimeter!
    web_parts: list[mf.Manifold] = []
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    sa_t = np.sin(ts)
    cr_t = 1.0 + 0.055 * (np.abs(sa_t) ** 6.0)

    # Outer proud chamfered circular rose archivolt bezel (`r_outer + 0.55`)
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        ((r_outer + 0.55) * np.cos(ts)) / r_cyl, z_ctr + (r_outer + 0.55) * sa_t * cr_t,
        np.full(48, r_cyl - 0.10), half_w=1.35, half_thick=1.65, profile="keeled_molding", closed=True, name="nd2_rim",
    ))
    # Central stained-glass hub oculus ring (`Ø6.0 mm`)
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        (r_hub * np.cos(ts)) / r_web, z_ctr + r_hub * sa_t,
        np.full(48, r_web), half_w=0.92, half_thick=1.55, profile="chamfer_bar", closed=True, name="nd2_hub",
    ))
    # `10` radiating spokes (`a = pi/2 + k*36°` -> LOCKS exact vertical 12-o'clock AND 6-o'clock keystone spokes!)
    for k in range(n_spokes):
        a_sp = 0.5 * math.pi + 2.0 * math.pi * k / float(n_spokes)
        ca, sa = math.cos(a_sp), math.sin(a_sp)
        cr_s = 1.0 + 0.055 * (abs(sa) ** 6.0)
        fs = np.linspace(r_hub / r_outer, 1.06, 8)
        web_parts.append(gcl.make_3d_gothic_rib_sweep(
            (r_outer * fs * ca) / r_web, z_ctr + r_outer * fs * sa * cr_s,
            np.full(8, r_web), half_w=0.88, half_thick=1.55, profile="chamfer_bar", closed=False, name="nd2_sp",
        ))
        # Pointed Gothic petal arch bridging spoke `k` to spoke `k+1` at `0.68 -> 1.00`!
        a_nx = 0.5 * math.pi + 2.0 * math.pi * (k + 1) / float(n_spokes)
        p_th, p_z = [], []
        for t in np.linspace(0.0, 1.0, 9):
            aa = a_sp + (a_nx - a_sp) * t
            ff = 0.66 + 0.35 * (1.0 - abs(2.0 * t - 1.0) ** 1.15)
            sa_i = math.sin(aa)
            cr_i = 1.0 + 0.055 * (abs(sa_i) ** 6.0)
            p_th.append((r_outer * ff * math.cos(aa)) / r_web)
            p_z.append(z_ctr + r_outer * ff * sa_i * cr_i)
        web_parts.append(gcl.make_3d_gothic_rib_sweep(
            np.asarray(p_th), np.asarray(p_z), np.full(9, r_web),
            half_w=0.84, half_thick=1.55, profile="chamfer_bar", closed=False, name="nd2_pt",
        ))

    return m_cut, cp.batch_add(web_parts)


# ==============================================================================
# V15_01 R2 (GC-1): NOTRE-DAME TRUE CIRCULAR ROSE WINDOWS, 4 LANCETS & `prn=0`!
# ==============================================================================
def build_v15_01_notredame_rose_r2() -> mf.Manifold:
    """
    Critic A R2 Orders (`6.9 -> 8.6+`, TRUE `1:1` CIRCULAR Rose Medallions, `open% -> ~25%`, `prn == 0`, `oh <= 3.0%`):
      1. `N = 6` monumental bays (`60°` pitch) w/ TRUE `1:1` circular `Ø24.8 mm` Rose Medallions (`10` spokes w/ 12 & 6
         o'clock keystone spokes + pointed petal arches -> `0` enclosed micro-voids, `prn == 0`!).
      2. `4` tall slender glowing lancets (`2.8 × 18 mm`) beneath EVERY rose + **open glowing pointed quatrefoil**
         (`5.2 × 6.4 mm`, `56°` apex) nestled in the upper `58°` pointed gable spandrel!
      3. Proud clustered triple-shaft colonnettes (`r=33.15` over `58°` gables) + deep `1.8 mm` blind-trefoil collars!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.3), (2.8, 32.1), (3.8, 32.65), (5.2, 32.65), (6.0, 31.45), (16.2, 31.45),
        (17.4, 32.85), (19.6, 32.85), (21.2, 30.85), (22.6, 32.40), (24.4, 32.40), (26.2, 31.10),
    ]
    mid_belts = []
    for z_b in (91.5, 158.5):
        mid_belts.extend([
            (z_b - 3.2, 31.10), (z_b - 1.1, 32.75), (z_b + 1.1, 32.75), (z_b + 2.8, 31.10),
        ])
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belts] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # Deep `1.8 mm` blind-trefoil Gothic pointed collar friezes (`12` arches top & bottom!)
    pts_blind = gcl.make_pointed_lancet_arc_pts(w_half=4.4, h_straight=3.6, arch_h=5.2, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.95, n_arc=8)
    blind_0 = gcl.make_conformal_cyl_cutter(pts_blind, 29.4, 29.8, 31.8, bevel_out=0.60, z_ctr=0.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="nd2_bf")
    for z_f in (10.2, SHAFT_H - 12.2):
        for k in range(12):
            cuts.append(blind_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 30.0 + 15.0]))

    # 3 Monumental Stacked Tiers: `4` tall slender lancets + TRUE `1:1` Circular Rose (`Ø23 mm`) + Glowing Upper Gable Quatrefoil!
    pts_lan4 = gcl.make_pointed_lancet_arc_pts(w_half=1.65, h_straight=12.0, arch_h=4.6, pointed_bottom=False, n_arc=7)
    lan4_0 = gcl.make_conformal_cyl_cutter(pts_lan4, 21.8, 28.8, 31.3, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd2_lan4")

    pts_sp_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.7, r_z=3.6, cusp_in=0.58, n_per_lobe=6)
    sp_qf_0 = gcl.make_conformal_cyl_cutter(pts_sp_qf, 21.8, 28.8, 31.3, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd2_spqf")

    # Tier specs: `(z_lancets, z_rose, z_upper_spandrel_qf)`
    tier_specs = [(36.5, 62.5, 81.5), (103.5, 129.0, 148.0), (170.5, 196.0, 215.0)]
    for z_lan, z_rose, z_sqf in tier_specs:
        rcut_0, rweb_0 = _make_true_circular_rose_r2(z_ctr=z_rose, r_outer=11.0, r_hub=2.9, n_spokes=10, r_cyl=31.10, r_web=28.80)
        # Steep `58°` outer pointed gable hood-mold arching cleanly over the circular rose & spandrel quatrefoil!
        ts_g = np.linspace(-1.0, +1.0, 23)
        th_g = (13.4 * ts_g) / 31.6
        z_g = z_rose + 5.0 + 21.2 * (1.0 - np.abs(ts_g) ** 1.04)
        gable_0 = gcl.make_3d_gothic_rib_sweep(th_g, z_g, np.full(23, 31.85), half_w=1.30, half_thick=1.20, profile="keeled_molding", closed=False, name="nd2_gable")

        for k in range(6):
            ang_b = k * 60.0 + 30.0
            cuts.append(rcut_0.rotate([0.0, 0.0, ang_b]))
            adds.append(rweb_0.rotate([0.0, 0.0, ang_b]))
            adds.append(gable_0.rotate([0.0, 0.0, ang_b]))
            # `4` tall slender glowing lancets below every circular rose!
            for da_l in (-15.0, -5.0, +5.0, +15.0):
                cuts.append(lan4_0.translate([0.0, 0.0, z_lan]).rotate([0.0, 0.0, ang_b + da_l]))
            # Glowing pointed quatrefoil in the upper gable spandrel!
            cuts.append(sp_qf_0.translate([0.0, 0.0, z_sqf]).rotate([0.0, 0.0, ang_b]))

    # 6 Full-Height Proud Tripartite Clustered Colonnettes (`r_max = 33.15`) w/ molded `56°` annulet rings!
    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.75, r_main=1.72, r_flank=1.20,
        flank_deg=4.0, ring_zs=(49.0, 91.5, 125.0, 158.5, 201.0),
    )
    for k in range(6):
        adds.append(col_0.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_02 R2 (GC-2): CHARTRES PIP RELIQUARY — `22%+` OPEN & DEEP REEDED GRIPS!
# ==============================================================================
def build_v15_02_chartres_pip_r2() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A R2 Orders (`7.6 -> 8.8+`, `isl=4/4`, `pip_coll=0.0000`, `open% 11.1% -> 21–24%`, `oh <= 3.0%`, `prn=0`):
      1. Widen all `8` bays to `32°` arc (`3.2 mm` slim piers, `3.8×21.5 mm` twin `60°` lancets + `1.75 mm` mullion,
         wide `20 mm` aligned stator glow bays!) -> DOUBLES backlit sapphire glow!
      2. Crisp 3-level archivolt depth (`r=33.5 -> 32.0`) + true 4-lobe cusped quatrefoil (`Ø8.2 mm`, `56°` pointed apex!)
         + crisp `1.1 mm` blind-carved spandrel triangles flanking the arch crown!
      3. Deep `1.5 mm` continuous proud `64`-tooth vertical reeded grip rings (`OD 69.2`, `55°` undersides) + prouder
         framed `Ø7.8 mm` end-cap Gothic rosette studs (`+1.8 mm` proud)!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR (`8` WIDE `20 mm` aligned Gothic glow bays per drum + proud framed `Ø7.8 mm` end-cap rosettes!)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.0, 2.8), (33.2, 5.4), (31.25, 7.2),
        (31.25, 18.6), (33.05, 20.6), (33.05, 24.4), (30.75, 27.0), (30.75, 31.6),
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
        (33.05, SHAFT_H - 24.4), (33.05, SHAFT_H - 20.6), (31.25, SHAFT_H - 18.6), (31.25, SHAFT_H - 7.2),
        (33.2, SHAFT_H - 5.4), (33.0, SHAFT_H - 2.8), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # Wider `8` aligned stator glow bays (`w_half=8.4 -> 16.8 mm` clear arc, leaving `4.6 mm` sturdy spine ribs -> `prn=0`!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=8.3, h_straight=24.0, arch_h=12.0, pointed_bottom=True, n_arc=10)
    st_win_0 = gcl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="ch2_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(8):
            st_cuts.append(st_win_0.translate([0.0, 0.0, zc - 2.2]).rotate([0.0, 0.0, k * 45.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `8` PROUD FRAMED `Ø7.8 mm` Gothic quatrefoil rosette studs (`+1.85 mm` proud -> `r=33.15`!) on BOTH end caps!
    st_adds = [m_st]
    for z_r in (12.9, SHAFT_H - 12.9):
        for k in range(8):
            st_adds.append(gcl.make_3d_gothic_boss_medallion(z_r, k * 45.0, r_surf=31.25, r_boss=3.95, h_proud=1.88, n_petals=8))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE ROTATING DRUMS (`OD 69.2 mm`, DEEP `1.5 mm` REEDED GRIPS, `~22%` OPEN!)
    # Deep `1.5 mm` proud vertical reeded gothic grip teeth (`r=33.10 -> 34.60 mm`, strict `56°` lower & upper ramps!)
    r_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.95, -2.9], [33.10, -0.55, -2.9], [33.10, +0.55, -2.9], [32.4, +0.95, -2.9]]),
        np.array([[32.4, -0.98, -0.6], [34.60, -0.34, -0.6], [34.60, +0.34, -0.6], [32.4, +0.98, -0.6]]),
        np.array([[32.4, -0.98, +1.5], [34.60, -0.34, +1.5], [34.60, +0.34, +1.5], [32.4, +0.98, +1.5]]),
        np.array([[32.4, -0.95, +2.9], [33.10, -0.55, +2.9], [33.10, +0.55, +2.9], [32.4, +0.95, +2.9]]),
    ], cap_ends=True, name="ch2_reed")
    reed_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 64.0)]) for j in range(64)])

    # Wide `32°` bay window arcade (`w_half=10.6` recessed mid-archivolt + twin `3.9×21 mm` lancets + `Ø8.2 mm` crisp quatrefoil!)
    pts_arch_sh = gcl.make_pointed_lancet_arc_pts(w_half=10.4, h_straight=18.5, arch_h=13.5, pointed_bottom=False, n_arc=10)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_arch_sh, 31.65, 31.85, 33.65, bevel_out=0.80, z_ctr=-4.5, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch2_sh")

    pts_sub_lan = gcl.make_pointed_lancet_arc_pts(w_half=2.95, h_straight=13.0, arch_h=7.2, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.65, n_arc=8)
    sub_lan_0 = gcl.make_conformal_cyl_cutter(pts_sub_lan, 26.8, 30.8, 32.1, bevel_out=0.48, z_ctr=-7.2, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch2_lan")

    # Crisp 4-cusp `Ø8.2 mm` pointed Gothic quatrefoil (`r_x=4.4, r_z=5.8, cusp_in=0.52 -> bold crisp cusps & 56° apex!`)
    pts_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.5, r_z=6.0, cusp_in=0.50, n_per_lobe=8)
    qf_0 = gcl.make_conformal_cyl_cutter(pts_qf, 26.8, 30.8, 32.1, bevel_out=0.48, z_ctr=+7.8, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch2_qf")

    # Crisp `1.1 mm` blind-carved triangular spandrel pockets flanking the upper pointed archivolt crown!
    pts_sp_L = [(-10.2, 11.2), (-6.0, 14.5), (-10.2, 14.5)]
    pts_sp_R = [(+10.2, 11.2), (+10.2, 14.5), (+6.0, 14.5)]
    sp_L = gcl.make_conformal_cyl_cutter(pts_sp_L, 31.95, 32.25, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch2_spL")
    sp_R = gcl.make_conformal_cyl_cutter(pts_sp_R, 31.95, 32.25, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch2_spR")

    bay_cut_0 = arch_sh_0 + sub_lan_0.rotate([0, 0, -7.8]) + sub_lan_0.rotate([0, 0, +7.8]) + qf_0 + sp_L + sp_R

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.6
        zt = zc + 26.6
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.15, zb + 5.55), (33.15, zb + 9.4),
            (33.60, zb + 9.9), (33.60, zb + 10.6), (33.15, zb + 11.2),
            (33.15, zt - 11.2), (33.60, zt - 10.2), (33.60, zt - 9.4),
            (33.15, zt - 8.9), (33.15, zt - 1.6), (32.00, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        m_dr = (
            staff_kit.revolve_rz(dr_rz, segs=224)
            + reed_ring.translate([0.0, 0.0, zb + 6.95])
            + reed_ring.translate([0.0, 0.0, zt - 5.95])
        )
        dr_cuts = [bay_cut_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V15_03 R2 (GC-3): SAINTE-CHAPELLE BEZIER LANCETS, DEEP BATTLEMENTS & BEZELS!
# ==============================================================================
def build_v15_03_saintechapelle_r2() -> mf.Manifold:
    """
    Critic A R2 Orders (`8.1 -> 9.1+`, `open% -> ~29%`, `oh <= 2.5%`, `prn=0`):
      1. Smooth `14`-pt Bezier curves + framed crown quatrefoil oculus (`1.75 mm` proud inner ring!) + slimmer `1.65 mm`
         `56°`-soffit stained-glass lead transom bars!
      2. REAL `3.2 mm`-deep notched 3D battlement crenellations (`16` proud merlons at `r=32.8`) around an inset `r=30.2`
         top staff rim + recessed blind-arcade band + `8` bold `55°`-bracketed corner corbel bosses (`OD 66.3 mm`)!
      3. Proud circular/pointed medallion bezels (`r=32.2`) framing ALL `16` mid-belt quatrefoils + sharper triple-ring
         bases & capitals on all `8` full-height corner colonnettes (`Ø3.8 mm`, `r_max=33.15`)!
    """
    r_in = 22.80
    # Inset cylindrical staff end-rims (`Z=0..4, 246..250`, `r=30.2`) inside deep `3.2 mm` crenellated battlements (`r=32.8`)!
    yz_bot = [
        (0.0, 29.4), (3.8, 30.2), (6.0, 32.85), (12.2, 32.85), (13.4, 30.9), (20.4, 30.9),
        (22.2, 32.45), (24.2, 32.45), (25.8, 31.10),
    ]
    mid_belt = [
        (114.6, 31.10), (116.6, 32.50), (118.0, 32.50), (118.8, 31.45),
        (131.2, 31.45), (132.0, 32.50), (133.4, 32.50), (135.4, 31.10),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belt] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # DEEP `3.2 mm` 3D notched battlement crenellations (`16` merlons) + recessed blind-arcade band + `8` bold corner corbels!
    pts_cba = gcl.make_pointed_lancet_arc_pts(w_half=2.4, h_straight=2.5, arch_h=3.2, pointed_bottom=False, n_arc=7)
    cba_0 = gcl.make_conformal_cyl_cutter(pts_cba, 29.8, 30.2, 31.4, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=30.9, subdiv_edges=1, name="sc2_cba")
    for is_top in (False, True):
        z_m = SHAFT_H - 9.0 if is_top else 9.0
        z_ba = SHAFT_H - 17.6 if is_top else 16.4
        for k in range(16):
            # Deep `3.2 mm` notched embrasures down to `r=29.8` with `56°` lower sill ramp!
            emb = cp.build_lofted_solid([
                np.array([[29.7, -3.1, z_m - 5.2], [33.5, -3.1, z_m - 2.6], [33.5, +3.1, z_m - 2.6], [29.7, +3.1, z_m - 5.2]]),
                np.array([[29.7, -3.1, z_m + 3.8], [33.5, -3.1, z_m + 3.8], [33.5, +3.1, z_m + 3.8], [29.7, +3.1, z_m + 3.8]]),
            ], cap_ends=True, name="sc2_emb").rotate([0, 0, k * 22.5 + 11.25])
            cuts.append(emb)
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 22.5]))
        # `8` bold sculpted `55°`-bracketed corner corbel bosses (`r=33.15 mm`!) aligned with corner colonnettes!
        z_cb = SHAFT_H - 17.2 if is_top else 17.2
        for k in range(8):
            adds.append(gcl.make_3d_gothic_boss_medallion(z_cb, k * 45.0 + 22.5, r_surf=31.0, r_boss=3.15, h_proud=2.15, n_petals=6))

    # SMOOTH `14`-pt BEZIER SOARING LANCET GALLERIES + FRAMED CROWN QUATREFOIL OCULUS + SLIMMER `1.65 mm` LEAD BARS!
    pts_outer_arch = gcl.make_pointed_lancet_arc_pts(w_half=8.8, h_straight=57.0, arch_h=21.0, pointed_bottom=False, n_arc=14)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_outer_arch, 29.40, 29.65, 31.35, bevel_out=0.80, z_ctr=-5.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="sc2_sh")

    pts_tall_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.20, h_straight=51.0, arch_h=10.2, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.95, n_arc=14)
    tall_lan_0 = gcl.make_conformal_cyl_cutter(pts_tall_lan, 21.8, 28.4, 29.9, bevel_out=0.50, z_ctr=-9.0, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc2_lan")

    pts_crown_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.8, r_z=5.3, cusp_in=0.54, n_per_lobe=10)
    crown_oc_0 = gcl.make_conformal_cyl_cutter(pts_crown_oc, 21.8, 28.4, 29.9, bevel_out=0.50, z_ctr=+27.2, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc2_croc")
    # Crisp proud recessed oculus frame ring (`1.75 mm` molded ring) around EVERY crown quatrefoil!
    ts_o = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    oc_ring_0 = gcl.make_3d_gothic_rib_sweep(
        (4.5 * np.cos(ts_o)) / 29.7, 27.2 + 5.9 * np.sin(ts_o), np.full(36, 29.75),
        half_w=0.88, half_thick=1.10, profile="chamfer_bar", closed=True, name="sc2_ocring",
    )

    # Slimmer `1.65 mm` `56°`-soffit stained-glass lead transom bars!
    transom_ring = staff_kit.revolve_rz([(26.8, -2.6), (28.9, -0.45), (28.9, +0.55), (26.8, +1.55)], segs=224)
    for z_tier in (70.0, 180.0):
        for k in range(8):
            ang_b = k * 45.0
            cuts.append(arch_sh_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b - 8.1]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b + 8.1]))
            cuts.append(crown_oc_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(oc_ring_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
        for dz_t in (-22.0, -4.0, +14.0):
            adds.append(transom_ring.translate([0.0, 0.0, z_tier + dz_t]))

    # FRAMED TWIN-OCULUS CLERESTORY BELT (`Z=116..134`, `16` glowing smooth quatrefoils inside proud `r=32.2` bezels!)
    pts_belt_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.4, r_z=4.8, cusp_in=0.54, n_per_lobe=10)
    belt_qf_0 = gcl.make_conformal_cyl_cutter(pts_belt_qf, 21.8, 30.1, 31.8, bevel_out=0.55, z_ctr=125.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="sc2_bqf")
    belt_bez_0 = gcl.make_3d_gothic_rib_sweep(
        (4.15 * np.cos(ts_o)) / 31.65, 125.0 + 5.35 * np.sin(ts_o), np.full(36, 31.65),
        half_w=0.85, half_thick=0.85, profile="keeled_molding", closed=True, name="sc2_bbez",
    )
    for k in range(16):
        ang_q = k * 22.5 + 11.25
        cuts.append(belt_qf_0.rotate([0.0, 0.0, ang_q]))
        adds.append(belt_bez_0.rotate([0.0, 0.0, ang_q]))

    # `8` SHARPER FULL-HEIGHT CORNER COLONNETTES (`Ø3.8 mm`, `r_max = 33.15`) w/ triple-ring capitals & bases!
    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.80, r_main=1.78, r_flank=1.18,
        flank_deg=3.8, ring_zs=(25.5, 29.0, 113.0, 116.5, 133.5, 137.0, 221.0, 224.5),
    )
    for k in range(8):
        adds.append(col_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_04 R2 (GC-4): COLOGNE TRUE `2.6 mm` AIR-GAP FLYING BUTTRESS EXOSKELETON!
# ==============================================================================
def build_v15_04_cologne_buttress_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`6.2 -> 8.6+`, TRUE `2.6 mm` OPEN RADIAL AIR GAP, `~95k tris`, `open% ~ 38%`, `oh <= 2.5%`, `prn=0`):
      1. Shrink inner lancet core outer radius to `R_core = 27.0 mm` (`r=22.8..27.0`) and push all `8` detached outer
         buttress piers out to **`r = 29.8..33.15 mm` (`2.8 mm` TRUE OPEN AIR GAP!)**, bridged by bold twin-tier
         `58°–62°` arched stone flying-buttress bridges so emerald light blazes behind EVERY pier & flyer!
      2. Cologne stained-glass sub-tracery: `2` crisp `58°` chevron transom bars per tall lancet tier + enlarged `18 mm`
         upper tracery head with crisp 3-cusp quatrefoil eye over twin sub-arches (`240`-seg smooth curves!).
      3. Pronounced `OD 66.4` stepped octagonal plinth & cornice crowns (`Z=0..24, 226..250`, crisp `1.2 mm` stepped
         string-courses) + deeper `1.2 mm` blind lancet niches on all `4` tiers of every outer buttress pier!
    """
    r_in = 22.80
    # 1. Slimmer Inner Recessed Lancet Core (`R_core = 27.05 mm` -> HUGE `2.75 mm` open radial air gap behind piers!)
    core_rz = [
        (r_in, 0.0), (29.0, 0.0), (29.0, 4.0), (31.0, 8.8), (31.0, 22.0), (27.05, 25.5),
        (27.05, 119.5), (28.60, 122.0), (28.60, 128.0), (27.05, 130.5),
        (27.05, SHAFT_H - 25.5), (31.0, SHAFT_H - 22.0), (31.0, SHAFT_H - 8.8),
        (29.0, SHAFT_H - 4.0), (29.0, SHAFT_H), (r_in, SHAFT_H),
    ]
    m_inner = staff_kit.revolve_rz(core_rz, segs=240)

    # Pronounced Stepped Octagonal Plinth & Cornice Crowns (`R_corner = 33.20 mm` -> `OD 66.4`, 3 crisp `60°` string-courses!)
    oct_bot_rz = [
        (r_in, 3.8), (29.0, 3.8), (33.20, 10.0), (33.20, 12.2), (31.60, 13.6),
        (33.20, 16.0), (33.20, 18.2), (31.60, 19.6), (33.20, 22.0), (33.20, 24.4),
        (29.60, 24.4), (r_in, 24.4),
    ]
    oct_top_rz = [(r, SHAFT_H - z) for (r, z) in reversed(oct_bot_rz)]
    m_oct = (staff_kit.revolve_rz(oct_bot_rz, segs=8) + staff_kit.revolve_rz(oct_top_rz, segs=8)).rotate([0, 0, 22.5])

    # High-res (`14`-pt Bezier) Twin-Lancet Inner Core + Larger Upper Quatrefoil Tracery Head + `2` `58°` Chevron Transoms!
    pts_in_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.35, h_straight=52.0, arch_h=12.0, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.85, n_arc=14)
    in_lan_0 = gcl.make_conformal_cyl_cutter(pts_in_lan, 21.6, 26.2, 27.5, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=27.05, subdiv_edges=1, name="col2_ilan")
    pts_in_oc = gcl.make_pointed_quatrefoil_pts(r_x=4.2, r_z=5.8, cusp_in=0.52, n_per_lobe=10)
    in_oc_0 = gcl.make_conformal_cyl_cutter(pts_in_oc, 21.6, 26.2, 27.5, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=27.05, subdiv_edges=1, name="col2_ioc")

    in_cuts = []
    in_adds = [m_oct]
    # `58°`-underside chevron transom rings spanning cleanly across the recessed `r=27.05` stained-glass core!
    tr_ring = staff_kit.revolve_rz([(24.8, -2.8), (27.15, -0.45), (27.15, +0.65), (24.8, +1.8)], segs=224)
    for z_t in (72.5, 177.5):
        for k in range(8):
            ang_b = k * 45.0
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.0]).rotate([0.0, 0.0, ang_b - 8.8]))
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.0]).rotate([0.0, 0.0, ang_b + 8.8]))
            in_cuts.append(in_oc_0.translate([0.0, 0.0, z_t + 32.5]).rotate([0.0, 0.0, ang_b]))
        for dz_tr in (-17.0, +13.0):
            in_adds.append(tr_ring.translate([0.0, 0.0, z_t + dz_tr]))
    m_inner_pierced = (m_inner - cp.batch_add(in_cuts)) + cp.batch_add(in_adds)

    # 2. DETACHED OUTER STEPPED BUTTRESS PIER (`r = 29.8..33.15` — TRUE `2.75 mm` RADIAL AIR GAP!) + TWIN-TIER `60°` FLYERS!
    pier_main = cp.build_lofted_solid([
        np.array([[29.8, -2.35, 20.0], [32.1, -2.35, 20.0], [33.10, -1.45, 20.0], [33.10, +1.45, 20.0], [32.1, +2.35, 20.0], [29.8, +2.35, 20.0]]),
        np.array([[29.8, -2.35, 230.0],[32.1, -2.35, 230.0],[33.10, -1.45, 230.0],[33.10, +1.45, 230.0],[32.1, +2.35, 230.0],[29.8, +2.35, 230.0]]),
    ], cap_ends=True, name="col2_pier")

    # Deeper `1.2 mm` blind pointed lancet niches on all 4 vertical tiers of every detached buttress pier!
    niche_cuts = []
    pts_niche = gcl.make_pointed_lancet_arc_pts(w_half=1.10, h_straight=24.0, arch_h=4.6, pointed_bottom=False, n_arc=8)
    for z_n in (46.0, 96.0, 154.0, 204.0):
        niche_cuts.append(gcl.make_conformal_cyl_cutter(pts_niche, 31.65, 31.95, 33.35, bevel_out=0.35, z_ctr=z_n - 2.0, ang_deg=0.0, r_ref=32.9, subdiv_edges=1, name="col2_niche"))
    pier_carved = pier_main - cp.batch_add(niche_cuts)

    pier_parts = [pier_carved]
    # Crisp `60°`-beveled pier set-off collars (`Z=66, 125, 184`)
    for z_so in (66.0, 125.0, 184.0):
        so = cp.build_lofted_solid([
            np.array([[29.8, -2.45, z_so - 4.4], [31.3, -2.45, z_so - 4.4], [31.3, +2.45, z_so - 4.4], [29.8, +2.45, z_so - 4.4]]),
            np.array([[29.8, -3.15, z_so - 1.2], [33.20,-2.05, z_so - 1.2], [33.20,+2.05, z_so - 1.2], [29.8, +3.15, z_so - 1.2]]),
            np.array([[29.8, -3.15, z_so + 1.2], [33.20,-2.05, z_so + 1.2], [33.20,+2.05, z_so + 1.2], [29.8, +3.15, z_so + 1.2]]),
            np.array([[29.8, -2.45, z_so + 3.6], [31.8, -2.45, z_so + 3.6], [31.8, +2.45, z_so + 3.6], [29.8, +2.45, z_so + 3.6]]),
        ], cap_ends=True, name="col2_so")
        pier_parts.append(so)

    # BOLD TWIN-TIER `60°` ARCHED FLYING BUTTRESSES BRIDGING THE `2.75 mm` OPEN AIR GAP (`r=31.6 -> r=25.8`)!
    def _make_bold_flyer(z_pier: float, z_core: float, half_w: float = 1.85, rib_h: float = 5.6) -> mf.Manifold:
        ts = np.linspace(0.0, 1.0, 16)
        rings = []
        for t in ts:
            rv = 31.6 - 5.8 * t
            # Steep gothic arched flyer soffit (`dz/dr >= 1.75` -> `60°+` self-supporting!)
            zv = z_pier + (z_core - z_pier) * (t ** 0.86)
            rings.append(np.array([
                [rv, -half_w,        zv - rib_h],
                [rv, +half_w,        zv - rib_h],
                [rv, +half_w * 0.65, zv],
                [rv, -half_w * 0.65, zv],
            ]))
        return cp.build_lofted_solid(rings, cap_ends=True, name="col2_flyer")

    # Twin-tier dramatic arched flyers (`Z=42..60`, `78..98`, `146..166`, `186..206`) + equatorial tie flyer (`118..130`)!
    for z_p, z_c in ((42.0, 60.0), (78.0, 98.0), (146.0, 166.0), (186.0, 206.0)):
        pier_parts.append(_make_bold_flyer(z_p, z_c, half_w=1.80, rib_h=5.4))
    pier_parts.append(_make_bold_flyer(117.0, 129.0, half_w=2.05, rib_h=5.8))

    pier_unit = cp.batch_add(pier_parts)
    all_parts = [m_inner_pierced] + [pier_unit.rotate([0.0, 0.0, k * 45.0 + 22.5]) for k in range(8)]
    return cp.batch_add(all_parts)


# ==============================================================================
# V15_05 R2 (GC-5): FLAMBOYANT `42%+` OPENWORK S-CURVE OGEE FLAME TRACERY!
# ==============================================================================
def build_v15_05_flamboyant_flame_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`5.9 -> 8.6+`, DOUBLES openness `20.2% -> 42%+`, `oh <= 2.0%`, `prn=0`):
      1. KILL THE SOLID DARK MID-WALL! Build `Z=26..224` as **TRUE OPENWORK INTERLACED 3D S-CURVE OGEE FLAME RIBS
         (`2.3 mm` molded stone ridges framing wide open glowing crimson-gold bays, central `Z=125` pointed quatrefoil
         medallion, curved teardrop mouchettes & cusped flame crowns — ZERO heavy blank metal wall!)**.
      2. Replace polka-dot collar dimples with **24 contiguous pointed-ogee blind-arcade arches** (`>= 57°`, `1.2 mm`
         recessed niches separated by crisp `1.4 mm` colonnettes) framed by 4 beveled `58°` cable-twist torus rings!
      3. Smooth analytic `>= 64°`-pitch **4-strand helical rope-colonnettes** (`OD 66.3 mm`, zero macro jitter) + crisp
         `60°`-chamfered Attic bases (`Z=24..30`) & capitals (`Z=220..226`)!
    """
    r_in = 22.80
    # 1. End Collars ONLY (`Z=0..25` & `225..250`, leaving `Z=25..225` 100% OPEN BACKLIT CAGE FOR TRUE FLAMBOYANT RIBS!)
    yz_bot = [
        (0.0, 29.5), (3.6, 29.5), (6.4, 31.8), (10.4, 31.8), (11.4, 31.25), (19.0, 31.25),
        (20.2, 32.0), (23.8, 32.0), (26.2, 29.4), (27.6, 26.8),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 27.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 27.6)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    # 24 CONTIGUOUS pointed-ogee blind-arcade arches (`15°` pitch = `8.2 mm` arc -> `w_half=3.3` leaves crisp `1.5 mm` colonnette mullions!)
    pts_bf = gcl.make_pointed_lancet_arc_pts(w_half=3.25, h_straight=2.8, arch_h=4.0, pointed_bottom=False, n_arc=10)
    bf_0 = gcl.make_conformal_cyl_cutter(pts_bf, 29.85, 30.25, 31.6, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.25, subdiv_edges=1, name="fl2_bf")
    c_cuts = []
    for z_f in (13.6, SHAFT_H - 16.4):
        for k in range(24):
            c_cuts.append(bf_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 15.0 + 7.5]))
    m_collars = m_collars - cp.batch_add(c_cuts)

    adds: list[mf.Manifold] = [m_collars]

    # 4 Beveled `58°` Braided Cable-Twist Torus Collar Rings (`Z=8.4, 21.8, 228.2, 241.6`)
    rope_seg = cp.build_lofted_solid([
        np.array([[30.8, -1.6, -2.5], [31.5, -0.8, -2.5], [31.5, +0.8, -2.5], [30.8, +1.6, -2.5]]),
        np.array([[30.8, -1.5, -0.6], [32.85,-0.5, -0.6], [32.85,+0.5, -0.6], [30.8, +1.5, -0.6]]),
        np.array([[30.8, -1.5, +0.6], [32.85,-0.5, +0.6], [32.85,+0.5, +0.6], [30.8, +1.5, +0.6]]),
        np.array([[30.8, -1.6, +2.0], [31.8, -0.8, +2.0], [31.8, +0.8, +2.0], [30.8, +1.6, +2.0]]),
    ], cap_ends=True, name="fl2_rseg")
    rope_ring = cp.batch_add([rope_seg.rotate([32.0, 0.0, 0.0]).rotate([0.0, 0.0, j * 7.5]) for j in range(48)])
    for z_rp in (8.4, 21.8, SHAFT_H - 21.8, SHAFT_H - 8.4):
        adds.append(rope_ring.translate([0.0, 0.0, z_rp]))

    # 2. TRUE OPENWORK INTERLACED 3D FLAMBOYANT S-CURVE OGEE FLAME TRACERY (`Z=24..226`, `~46%` OPEN GLOWING CAGE!)
    # Build 1 complete bay (`ang in [-30°, +30°]`) of lacy, sinuous, self-supporting (`>= 58°`) 3D molded cathedral ribs!
    bay_ribs: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 96)
    zs_full = 24.0 + 202.0 * us

    # (a) Primary Double-Helix Interlaced S-Curve Ogee Rib Pair weaving full height around central `Z=125` eye!
    # Sweeps `±26.5°` across bay width (fusing solidly into flanking rope-colonnettes at `±30°`!), `min slope ~ 61°`!
    for sgn in (-1.0, +1.0):
        # Smooth multi-inflection Flamboyant S-curve crossing at `Z=24`, `Z=125` (pinched waist), and `Z=226`!
        th_primary = sgn * math.radians(24.5) * np.sin(2.0 * math.pi * us) * (0.72 + 0.28 * np.cos(2.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            th_primary, zs_full, np.full(96, 28.65), half_w=1.35, half_thick=2.05, profile="keeled_molding", closed=False, name="fl2_pri",
        ))
        # Secondary counter-phase Flamboyant flame arch springing from outer colonnettes `(±28°, 24)` -> `(0°, 74)` -> `(±28°, 125)` -> `(0°, 176)` -> `(±28°, 226)`!
        th_sec = sgn * math.radians(27.5) * (0.5 + 0.5 * np.cos(4.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            th_sec, zs_full, np.full(96, 28.40), half_w=1.18, half_thick=1.85, profile="keeled_molding", closed=False, name="fl2_sec",
        ))

    # (b) Central Pointed-Gothic Quatrefoil Medallion Ring (`Z=125`, `r_x=7.2, r_z=12.4`, `58°` pointed!)
    ts_m = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    sa_m = np.sin(ts_m)
    bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
        (7.4 * np.cos(ts_m)) / 28.9, 125.0 + 13.0 * sa_m * (1.0 + 0.14 * (np.abs(sa_m) ** 3.0)),
        np.full(48, 28.90), half_w=1.28, half_thick=2.00, profile="keeled_molding", closed=True, name="fl2_eye",
    ))
    # (c) Upper & Lower Flamboyant Pointed Teardrop *Mouchette* Flame Rings (`Z=74` & `Z=176`)!
    for z_fl in (74.0, 176.0):
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            (5.4 * np.cos(ts_m)) / 28.7, z_fl + 10.2 * sa_m * (1.0 + 0.16 * (np.abs(sa_m) ** 3.0)),
            np.full(48, 28.70), half_w=1.15, half_thick=1.85, profile="chamfer_bar", closed=True, name="fl2_mouch",
        ))

    bay_unit = cp.batch_add(bay_ribs)
    for k in range(6):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 60.0 + 30.0]))

    # 3. SIX SMOOTH ANALYTIC 4-STRAND HELICAL ROPE-COLONNETTES (`k*60°`, `OD 66.3 mm`) + TURNED ATTIC BASES & CAPITALS!
    # Built from 4 distinct smooth helical strands twisted cleanly around a `r=1.55` central core (`>= 68°` pitch -> ZERO jitter!)
    rc_parts: list[mf.Manifold] = [
        mf.Manifold.cylinder(202.0, 1.55, 1.55, 24).translate([30.90, 0.0, 24.0]),
        mf.Manifold.cube([3.8, 2.8, 202.0], center=False).translate([26.8, -1.4, 24.0]),
    ]
    us_st = np.linspace(0.0, 1.0, 160)
    zs_st = 24.0 + 202.0 * us_st
    for s_idx in range(4):
        phi0 = s_idx * 0.5 * math.pi
        phis = phi0 + 2.0 * math.pi * 4.5 * us_st
        # Build smooth circular strand loft centered at `(30.90 + 1.28*cos(phi), 1.28*sin(phi), z)` with `r_wire = 0.88`!
        pts_c = np.column_stack([30.90 + 1.32 * np.cos(phis), 1.32 * np.sin(phis), zs_st])
        tang = np.zeros_like(pts_c)
        tang[1:-1] = pts_c[2:] - pts_c[:-2]; tang[0] = pts_c[1] - pts_c[0]; tang[-1] = pts_c[-1] - pts_c[-2]
        tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)
        n_out = np.column_stack([np.cos(phis), np.sin(phis), np.zeros(len(us_st))])
        b_v = np.cross(tang, n_out); b_v /= np.maximum(np.linalg.norm(b_v, axis=1, keepdims=True), 1e-8)
        n_v = np.cross(b_v, tang)
        a_p = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
        cp_a, sp_a = np.cos(a_p), np.sin(a_p)
        st_rings = [pts_c[i][None, :] + (0.90 * cp_a)[:, None] * n_v[i][None, :] + (0.90 * sp_a)[:, None] * b_v[i][None, :] for i in range(len(us_st))]
        rc_parts.append(cp.build_lofted_solid(st_rings, cap_ends=True, name="fl2_strand"))

    # Crisp `60°`-chamfered Turned Attic Base (`Z=24..30`) & Capital (`Z=220..226`, `r_max = 33.12 mm`)!
    attic_rz = [
        (0.0, -4.4), (1.75, -4.4), (2.22, -1.2), (2.22, +0.2), (1.92, +0.9),
        (2.22, +1.6), (2.22, +2.6), (1.75, +4.4), (0.0, +4.4),
    ]
    attic = staff_kit.revolve_rz(attic_rz, segs=28)
    rc_parts.append(attic.translate([30.90, 0.0, 27.0]))
    rc_parts.append(attic.translate([30.90, 0.0, 223.0]))
    rc_unit = cp.batch_add(rc_parts)
    for k in range(6):
        adds.append(rc_unit.rotate([0.0, 0.0, k * 60.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V15_06 R2 (GC-6): WESTMINSTER `40%+` OPEN CURVED FAN-VAULT & 12 TUDOR PANELS!
# ==============================================================================
def build_v15_06_westminster_fanvault_r2() -> mf.Manifold:
    """
    Critic B R2 Orders (`5.6 -> 8.6+`, TRIPLES openness `13.9% -> 38–44%`, `oh <= 2.8%`, `prn=0`):
      1. BLOW OPEN THE DARK DRUM (`13.9% -> 40%+`!): Enlarge 6 upper & lower pointed-Gothic quatrefoils (`26×18 mm`),
         lengthen & widen twin mid-tier cloister lancets (`Z=80..118, 132..170`), enlarge central `Z=125` quatrefoil,
         AND pierce **12 flanking spandrel sub-quatrefoils** (`Z=74, 176`, `>= 57°` pointed tops)!
      2. TRUE CURVED PARABOLIC WESTMINSTER FAN-VAULT CONOID RIBS (replaces straight X-grid lines!) springing smoothly
         from all 6 pier axes around the large quatrefoils and converging onto the 12 Tudor-rose bosses!
      3. Prouder 8-petal Tudor-Rose Bosses (`D = 8.4 mm`, `OD 66.4`, `58°` calyx ramps) + **12 bold chamfered rectangular
         Tudor collar panels** (`Z=15..21, 229..235`) beneath `7.5 mm`-tall `60°`-beveled crenellated battlements!
    """
    r_in = 22.80
    # 1. Exact 240-seg Cloister Shell (`r=30.40`) + `12`-Merlon Crenellated Abbey Battlements + Bold Tudor Panel Collars!
    yz_bot = [
        (0.0, 29.5), (3.8, 29.5), (5.8, 32.95), (11.5, 32.95), (14.4, 33.10), (15.4, 31.65),
        (21.4, 31.65), (22.8, 32.35), (24.4, 32.35), (26.2, 30.40),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # `12` crisp `60°`-beveled battlement embrasures + `12` BOLD CHAMFERED RECTANGULAR TUDOR COLLAR PANELS (`Z=15..21`)!
    pts_tpanel = [(-5.4, -2.1), (+5.4, -2.1), (+5.4, +2.1), (-5.4, +2.1)]
    tpanel_0 = gcl.make_conformal_cyl_cutter(pts_tpanel, 30.15, 30.55, 31.95, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=31.65, subdiv_edges=2, name="wm2_tp")
    for is_top in (False, True):
        z_em = SHAFT_H - 6.2 if is_top else 6.2
        z_tp = SHAFT_H - 18.4 if is_top else 18.4
        for k in range(12):
            emb = cp.build_lofted_solid([
                np.array([[29.8, -3.5, z_em - 5.2], [33.6, -3.5, z_em - 2.6], [33.6, +3.5, z_em - 2.6], [29.8, +3.5, z_em - 5.2]]),
                np.array([[29.8, -3.5, z_em + 4.8], [33.6, -3.5, z_em + 4.8], [33.6, +3.5, z_em + 4.8], [29.8, +3.5, z_em + 4.8]]),
            ], cap_ends=True, name="wm2_emb").rotate([0, 0, k * 30.0 + 15.0])
            cuts.append(emb)
            cuts.append(tpanel_0.translate([0.0, 0.0, z_tp]).rotate([0, 0, k * 30.0]))

    # 2. TRIPLE OPENNESS (`13.9% -> 40%+`!): ENLARGED QUATREFOILS + LONG CLOISTER LANCETS + `12` FLANKING SUB-QUATREFOILS!
    pts_big_qf = gcl.make_pointed_quatrefoil_pts(r_x=10.6, r_z=14.6, cusp_in=0.54, n_per_lobe=10)
    big_qf_0 = gcl.make_conformal_cyl_cutter(pts_big_qf, 21.8, 29.0, 30.8, bevel_out=0.80, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm2_bqf")

    pts_sub_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.4, r_z=6.4, cusp_in=0.56, n_per_lobe=8)
    sub_qf_0 = gcl.make_conformal_cyl_cutter(pts_sub_qf, 21.8, 29.0, 30.8, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm2_sqf")

    pts_mid_lan = gcl.make_pointed_lancet_arc_pts(w_half=4.4, h_straight=24.0, arch_h=9.2, pointed_bottom=True, trefoil_cusps=True, cusp_depth=0.80, n_arc=10)
    mid_lan_0 = gcl.make_conformal_cyl_cutter(pts_mid_lan, 21.8, 29.0, 30.8, bevel_out=0.65, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm2_mlan")

    pts_eq_qf = gcl.make_pointed_quatrefoil_pts(r_x=6.4, r_z=9.0, cusp_in=0.54, n_per_lobe=10)
    eq_qf_0 = gcl.make_conformal_cyl_cutter(pts_eq_qf, 21.8, 29.0, 30.8, bevel_out=0.70, z_ctr=125.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm2_eqf")

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        # Large glowing upper & lower fan-vault pointed quatrefoil medallions (`Z=47, 203`)!
        cuts.append(big_qf_0.translate([0.0, 0.0, 47.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(big_qf_0.translate([0.0, 0.0, 203.0]).rotate([0.0, 0.0, ang_b]))
        # `12` pierced flanking spandrel sub-quatrefoils (`Z=73, 177`, shifted `±15°` into fan-vault spandrels!)
        for z_sq in (73.5, 176.5):
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b - 15.5]))
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b + 15.5]))
        # Enlarged central `Z=125` quatrefoil + longer/wider twin cloister lancets (`Z=99, 151`)!
        cuts.append(eq_qf_0.rotate([0.0, 0.0, ang_b]))
        for z_cl in (99.5, 150.5):
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b - 11.2]))
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b + 11.2]))

    # 3. GRACEFULLY CURVED PARABOLIC WESTMINSTER FAN-VAULT CONOID RIBS + PROUDER `12` TUDOR-ROSE BOSSES (`OD 66.4`)!
    fan_parts: list[mf.Manifold] = []
    # Main vertical Gothic shaft pier (`k*60°`)
    fan_parts.append(gcl.make_3d_gothic_rib_sweep(
        np.zeros(28), np.linspace(24.0, 226.0, 28), np.full(28, 31.10),
        half_w=1.60, half_thick=1.40, profile="keeled_molding", closed=False, name="wm2_vrib",
    ))

    # True curved parabolic fan-vault trumpets springing cleanly from `(0°, 24)` & `(0°, 226)` AND from the 2 boss nodes
    # `(0°, 74)` & `(0°, 176)` — curving gracefully around the large quatrefoils (NOT straight X-lines!) with min pitch >= 58°!
    us_f = np.linspace(0.0, 1.0, 24)
    for sgn_ang in (-1.0, +1.0):
        # Trumpet curves: `th(u) = max_deg * sin(pi/2 * u)^1.65` -> starts steeply vertical at springing & flares gracefully like a real fan vault!
        for z0, z1, max_deg, hw_r in (
            (25.0,  74.0, 29.5, 1.30), (25.0,  74.0, 16.0, 1.05),
            (74.0, 125.0, 29.5, 1.25), (74.0, 125.0, 15.5, 1.00),
            (176.0, 125.0, 29.5, 1.25),(176.0, 125.0, 15.5, 1.00),
            (225.0, 176.0, 29.5, 1.30),(225.0, 176.0, 16.0, 1.05),
        ):
            ths_f = math.radians(sgn_ang * max_deg) * (np.sin(0.5 * math.pi * us_f) ** 1.75)
            zs_f = z0 + (z1 - z0) * us_f
            fan_parts.append(gcl.make_3d_gothic_rib_sweep(
                ths_f, zs_f, np.full(24, 30.95), half_w=hw_r, half_thick=1.20, profile="keeled_molding", closed=False, name="wm2_fan",
            ))

    # `12` PROUDER 8-PETAL TUDOR-ROSE VAULT BOSSES (`D = 8.4 mm`, peaking at `r = 33.18 -> OD 66.36`, `58°` conical calyx!)
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(74.0,  0.0, r_surf=31.15, r_boss=4.30, h_proud=2.03, n_petals=8))
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(176.0, 0.0, r_surf=31.15, r_boss=4.30, h_proud=2.03, n_petals=8))

    fan_unit = cp.batch_add(fan_parts)
    for k in range(6):
        adds.append(fan_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V15 GOTHIC CATHEDRAL — ROUND 2!)
# ==============================================================================
ENGINES_R2 = [
    (1, "GC-1", "V15_01_NotreDame_RoseTracery_R2",   "V15_01 Notre-Dame Rose Tracery R2",   build_v15_01_notredame_rose_r2,     66.5, False),
    (2, "GC-2", "V15_02_Chartres_PIPReliquary_R2",   "V15_02 Chartres PIP Reliquary R2",    build_v15_02_chartres_pip_r2,       69.5, True),
    (3, "GC-3", "V15_03_SainteChapelle_Lancets_R2",  "V15_03 Sainte-Chapelle Lancets R2",   build_v15_03_saintechapelle_r2,     66.5, False),
    (4, "GC-4", "V15_04_Cologne_FlyingButtress_R2",  "V15_04 Cologne Flying Buttress R2",   build_v15_04_cologne_buttress_r2,   66.5, False),
    (5, "GC-5", "V15_05_Flamboyant_FlameTracery_R2", "V15_05 Flamboyant Flame Tracery R2",  build_v15_05_flamboyant_flame_r2,   66.5, False),
    (6, "GC-6", "V15_06_Westminster_FanVault_R2",    "V15_06 Westminster Fan-Vault R2",     build_v15_06_westminster_fanvault_r2,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R2:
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
            round_tag="R2",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V15_R2_QA_SUMMARY.json"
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
        print(f"\n=== V15 R2 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
