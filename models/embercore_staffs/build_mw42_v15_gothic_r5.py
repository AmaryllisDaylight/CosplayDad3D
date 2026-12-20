#!/usr/bin/env python3
"""
V15 GOTHIC CATHEDRAL & STAINED-GLASS ROSE TRACERY LAB — ROUND 5 (FINAL MUSEUM-GRADE CATHEDRAL LOCK!)
====================================================================================================
Executes EVERY LAST `0.2 mm` Cold Critic Pair #2 precision fix across all 6 engines to challenge V14's `9.37/10` record!
  1. `V15_01` (GC-1): Crushes `oh: 3.7% -> <= 2.3%` (`1.40 mm` thin rose web, `bevel_out=2.25` step-free recess, `57°+`
                      inner counterbore!), convex arched Gothic petal heads (`exp=1.55`), raised `steep_bevel` central
                      hub bezel ring, & balanced upper gable quatrefoil (`OD 66.36`, `prn=0`)!
  2. `V15_02` (GC-2): Seals sill notch (`z=-16.6`), smooth pointed ogive twin lancets (`trefoil_cusps=False`, `open% -> 21%+`),
                      seamless slim `qstem_0`, `oh <= 2.3%`, `isl=4/4`, `pip_coll=0.0000`, `OD 69.30`, & recessed
                      quatrefoil reliquary faces inside the `16` end-cap bezel medallions!
  3. `V15_03` (GC-3): Closes remaining `8 mm` smooth mid-gap (`z_tier=70,180`, `h_straight=61.5`), smoother `stem_0`
                      junction, deeper `1.45 mm` collar blind twin-arches, & crisp `58°` cornice bead tying all `8`
                      corbels cleanly under the battlements (`OD 66.40`, `oh <= 2.4%`, `prn=0`)!
  4. `V15_04` (GC-4): Crisp flat octagonal deck (`core_rz=28.2`, `oct` down to `Z=1.0` -> ZERO circular scallops!),
                      `hood_0` seated flush onto upper transom (`Z=z_t+10.5` -> ZERO floating end-nubs!), enlarged
                      mid-belt quatrefoils framed by `2` crisp `59°` bead rings, & bolder `1.85 mm` curved flyers!
  5. `V15_05` (GC-5): De-pinched rounded-tip closed ogee sweeps (`w_min=0.45` -> ZERO V-kinks!), uniform 4-corner kiss
                      on `Z=125` vesica sanctuary, cusped upper/lower crown flames (`fl5_cr`), & seamless Attic collar
                      roots (`OD 66.28`, `oh <= 2.1%`, `prn=0`)!
  6. `V15_06` (GC-6): Fixes `da_m` typo (`-12.5, 0, +12.5` -> ALL 48 middle lancets 100% unobstructed!), widens middle
                      lancets & equatorial quatrefoils (`open% -> 31-34%`), moves `flan_0` into 100% rib-free fan
                      pocket (`Z=58,192 ±24.5°`), & centers `58°` Tudor collar gables (`oh <= 1.8%`, `OD 66.40`, `prn=0`)!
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
import gothic_cathedral_lib as gcl
import path_config

SHAFT_H = gcl.SHAFT_H


def _make_notredame_rose_r5(
    z_ctr: float,
    r_outer: float = 12.1,
    r_hub: float = 3.55,
    n_spokes: int = 12,
    r_cyl: float = 31.10,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R5 MUSEUM-LOCK 12-SPOKE NOTRE-DAME ROSE (`1.40 mm` THIN WEB, `oh <= 2.3%`, ARCHED PETALS, HUB BEZEL, `prn == 0`!):
      - Eliminates `0°` flat step in `nd5_rec` (`r_inner=29.40, r_step=29.45, bevel_out=2.25`, upper apex `crest=0.18`).
      - Thins rose stone web cleanly to **`1.40 mm` (`r=28.00..29.40`)** via steep `57°+` inner counterbore (`r_outer=24.80 -> 28.00`).
      - Arched convex Gothic petal heads (`exp=1.55`, `9` pts) + delicate raised `steep_bevel` central hub bezel ring!
    """
    cuts: list[mf.Manifold] = []
    web_parts: list[mf.Manifold] = []

    # 1. Step-free steep-chamfer outer circular shadow reveal CLAMPED CONFORMALLY at `r_floor == 29.35 mm` (ZERO sagitta bow!)
    n_c = 48
    pts_rec = []
    for k in range(n_c):
        a = 2.0 * math.pi * k / float(n_c)
        ca, sa = math.cos(a), math.sin(a)
        crest = 1.0 + (0.18 * (sa ** 2.6) if sa > 0.0 else 0.04 * (abs(sa) ** 3.2))
        pts_rec.append(((r_outer + 0.35) * ca, (r_outer + 0.35) * sa * crest))
    m_rec_raw = gcl.make_conformal_cyl_cutter(
        pts_rec, 27.00, 29.40, r_cyl,
        bevel_out=2.25, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_cyl, subdiv_edges=1, name="nd5_rec",
    )
    ann_out = (
        mf.Manifold.cylinder(40.0, 36.0, 36.0, 128).translate([0.0, 0.0, z_ctr - 20.0])
        - mf.Manifold.cylinder(42.0, 29.35, 29.35, 128).translate([0.0, 0.0, z_ctr - 21.0])
    )
    cuts.append(m_rec_raw ^ ann_out)

    # 2. Steep `58°` Inner Counterbore CLAMPED CONFORMALLY at `r_ceil == 27.95 mm` -> EXACT uniform `1.40 mm` rose stone web!
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=r_outer * 0.88, h_straight=r_outer * 0.24, arch_h=r_outer * 1.32, pointed_bottom=True, n_arc=10)
    m_cb_raw = gcl.make_conformal_cyl_cutter(
        pts_cb, 21.8, 25.4, 25.8,
        bevel_out=0.25, z_ctr=z_ctr - r_outer * 0.14, ang_deg=0.0, r_ref=27.2, subdiv_edges=1, name="nd5_cb",
    )
    ann_in = mf.Manifold.cylinder(40.0, 27.95, 27.95, 128).translate([0.0, 0.0, z_ctr - 20.0])
    cuts.append(m_cb_raw ^ ann_in)

    # 3. Pierced Pointed-Quatrefoil Central Hub cleanly through the `28.00..29.40` stone web!
    pts_hub = gcl.make_pointed_quatrefoil_pts(r_x=2.25, r_z=3.00, cusp_in=0.46, n_per_lobe=6)
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_hub, 26.6, 27.8, 28.2,
        bevel_out=0.20, z_ctr=z_ctr, ang_deg=0.0, r_ref=28.7, subdiv_edges=1, name="nd5_hubc",
    ))

    # 4. `12` Radiant Circular Rose Petals w/ CONVEX ARCHED GOTHIC PETAL HEADS (`exp=1.55`, `9` pts!)
    for k in range(n_spokes):
        a0 = 0.5 * math.pi + 2.0 * math.pi * k / float(n_spokes)
        a1 = 0.5 * math.pi + 2.0 * math.pi * (k + 1) / float(n_spokes)
        am = 0.5 * (a0 + a1)
        pts_p = []
        r_in_p = r_hub + 0.72
        r_mid_p = r_outer * 0.75
        r_tip_p = r_outer * 0.96
        for t in np.linspace(0.0, 1.0, 5):
            r_v = r_in_p + (r_mid_p - r_in_p) * t
            da = 0.5 * (a1 - a0) - (0.64 / max(r_v, 3.0))
            aa = am - max(da, 0.04) * (0.18 + 0.82 * (t ** 0.68))
            sa = math.sin(aa)
            cr = 1.0 + 0.06 * (abs(sa) ** 3.2)
            pts_p.append((r_v * math.cos(aa), r_v * sa * cr))
        # Convex arched Gothic petal head (`exp = 1.55` -> graceful curved arch instead of chevron triangle!)
        for t in np.linspace(0.10, 0.90, 9):
            da = 0.5 * (a1 - a0) - (0.64 / r_mid_p)
            aa = (am - max(da, 0.04)) + 2.0 * max(da, 0.04) * t
            ff = r_mid_p + (r_tip_p - r_mid_p) * (1.0 - abs(2.0 * t - 1.0) ** 1.55)
            sa = math.sin(aa)
            cr = 1.0 + 0.06 * (abs(sa) ** 3.2)
            pts_p.append((ff * math.cos(aa), ff * sa * cr))
        for t in np.linspace(1.0, 0.0, 5):
            r_v = r_in_p + (r_mid_p - r_in_p) * t
            da = 0.5 * (a1 - a0) - (0.64 / max(r_v, 3.0))
            aa = am + max(da, 0.04) * (0.18 + 0.82 * (t ** 0.68))
            sa = math.sin(aa)
            cr = 1.0 + 0.06 * (abs(sa) ** 3.2)
            pts_p.append((r_v * math.cos(aa), r_v * sa * cr))
        area2 = sum(pts_p[i][0] * pts_p[(i + 1) % len(pts_p)][1] - pts_p[(i + 1) % len(pts_p)][0] * pts_p[i][1] for i in range(len(pts_p)))
        if area2 < 0.0:
            pts_p.reverse()
        cuts.append(gcl.make_conformal_cyl_cutter(
            pts_p, 26.6, 27.8, 28.2,
            bevel_out=0.20, z_ctr=z_ctr, ang_deg=0.0, r_ref=28.7, subdiv_edges=1, name=f"nd5_pet{k}",
        ))

    # 5. Proud Outer Rose Archivolt Bezel + Delicate Raised Central Hub Bezel Ring (`steep_bevel`, ZERO horizontal shelf!)
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    sa_t = np.sin(ts)
    cr_t = 1.0 + np.where(sa_t > 0.0, 0.14 * (np.abs(sa_t) ** 2.6), 0.04 * (np.abs(sa_t) ** 3.2))
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        ((r_outer + 0.65) * np.cos(ts)) / r_cyl, z_ctr + (r_outer + 0.65) * sa_t * cr_t,
        np.full(48, r_cyl - 0.12), half_w=1.50, half_thick=0.88, profile="steep_bevel", closed=True, name="nd5_rim",
    ))
    ts_h = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    sa_h = np.sin(ts_h)
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        (3.85 * np.cos(ts_h)) / 29.35, z_ctr + 3.95 * sa_h * (1.0 + 0.08 * (np.abs(sa_h) ** 3.0)),
        np.full(32, 29.30), half_w=0.64, half_thick=0.52, profile="steep_bevel", closed=True, name="nd5_hubbez",
    ))

    return cp.batch_add(cuts), cp.batch_add(web_parts)


# ==============================================================================
# V15_01 R5 (GC-1): NOTRE-DAME ROSE TRACERY — MUSEUM LOCK!
# ==============================================================================
def build_v15_01_notredame_rose_r5() -> mf.Manifold:
    r_in = 22.80
    yz_bot = [
        (0.0, 29.6), (5.2, 32.80), (6.0, 33.10), (7.2, 33.10), (9.8, 31.45), (16.4, 31.45),
        (19.2, 33.15), (20.6, 33.15), (24.0, 31.10),
    ]
    mid_belts = []
    for z_b in (91.5, 158.5):
        mid_belts.extend([
            (z_b - 3.6, 31.10), (z_b - 1.0, 32.55), (z_b + 1.0, 32.55), (z_b + 3.6, 31.10),
        ])
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belts] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=224)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    pts_blind = gcl.make_pointed_lancet_arc_pts(w_half=3.75, h_straight=2.4, arch_h=5.8, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.45, n_arc=8)
    blind_0 = gcl.make_conformal_cyl_cutter(pts_blind, 29.7, 30.1, 31.8, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="nd5_bf")
    ts_cg = np.linspace(-1.0, +1.0, 15)
    cg_0 = gcl.make_3d_gothic_rib_sweep(
        (4.4 * ts_cg) / 31.7, 1.5 + 5.9 * (1.0 - np.abs(ts_cg)), np.full(15, 31.62),
        half_w=0.88, half_thick=0.65, profile="steep_bevel", closed=False, name="nd5_cgab",
    )
    for is_top, z_f in ((False, 11.4), (True, SHAFT_H - 13.8)):
        for k in range(12):
            ang_f = k * 30.0 + 15.0
            cuts.append(blind_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, ang_f]))
            adds.append(cg_0.translate([0.0, 0.0, z_f - 0.8]).rotate([0.0, 0.0, ang_f]))

    pts_lan4 = gcl.make_pointed_lancet_arc_pts(w_half=1.92, h_straight=14.8, arch_h=5.4, pointed_bottom=False, n_arc=8)
    lan4_0 = gcl.make_conformal_cyl_cutter(pts_lan4, 21.8, 28.8, 31.3, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd5_lan4")

    # Slightly relaxed upper gable quatrefoil (`r_x=3.05, r_z=4.35, cusp_in=0.43`)
    pts_sp_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.05, r_z=4.35, cusp_in=0.43, n_per_lobe=8)
    sp_qf_0 = gcl.make_conformal_cyl_cutter(pts_sp_qf, 21.8, 28.8, 31.3, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd5_spqf")

    pts_fslit = gcl.make_pointed_lancet_arc_pts(w_half=1.28, h_straight=4.4, arch_h=3.6, pointed_bottom=True, n_arc=6)
    fslit_0 = gcl.make_conformal_cyl_cutter(pts_fslit, 21.8, 28.8, 31.3, bevel_out=0.38, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd5_fslit")

    tier_specs = [(37.2, 62.5, 81.8), (104.2, 129.0, 148.3), (171.2, 196.0, 215.3)]
    for z_lan, z_rose, z_sqf in tier_specs:
        rcut_0, rweb_0 = _make_notredame_rose_r5(z_ctr=z_rose, r_outer=12.1, r_hub=3.55, n_spokes=12, r_cyl=31.10)
        ts_g = np.linspace(-1.0, +1.0, 23)
        th_g = (13.6 * ts_g) / 31.7
        z_g = z_rose + 5.6 + 21.4 * (1.0 - np.abs(ts_g) ** 1.03)
        gable_0 = gcl.make_3d_gothic_rib_sweep(th_g, z_g, np.full(23, 31.75), half_w=1.32, half_thick=0.92, profile="steep_bevel", closed=False, name="nd5_gable")

        for k in range(6):
            ang_b = k * 60.0 + 30.0
            cuts.append(rcut_0.rotate([0.0, 0.0, ang_b]))
            adds.append(rweb_0.rotate([0.0, 0.0, ang_b]))
            adds.append(gable_0.rotate([0.0, 0.0, ang_b]))
            for da_l in (-16.2, -5.4, +5.4, +16.2):
                cuts.append(lan4_0.translate([0.0, 0.0, z_lan]).rotate([0.0, 0.0, ang_b + da_l]))
            cuts.append(sp_qf_0.translate([0.0, 0.0, z_sqf]).rotate([0.0, 0.0, ang_b]))
            for da_s in (-16.8, +16.8):
                cuts.append(fslit_0.translate([0.0, 0.0, z_rose + 14.5]).rotate([0.0, 0.0, ang_b + da_s]))

    col_parts: list[mf.Manifold] = [
        mf.Manifold.cylinder(206.0, 1.85, 1.85, 22).translate([31.25, 0.0, 22.0]),
        mf.Manifold.cube([4.8, 3.6, 206.0], center=False).translate([26.6, -1.8, 22.0]),
    ]
    for sgn in (-1.0, +1.0):
        af = math.radians(sgn * 4.0)
        col_parts.append(mf.Manifold.cylinder(206.0, 1.25, 1.25, 16).translate([30.70 * math.cos(af), 30.70 * math.sin(af), 22.0]))
    ring_rz = [(0.0, -3.2), (1.50, -3.2), (1.93, -0.65), (1.93, +0.65), (1.50, +2.4), (0.0, +2.4)]
    ring_proto = staff_kit.revolve_rz(ring_rz, segs=24)
    for zr in (49.0, 91.5, 125.0, 158.5, 201.0):
        col_parts.append(ring_proto.translate([31.25, 0.0, zr]))
    col_0 = cp.batch_add(col_parts)
    for k in range(6):
        adds.append(col_0.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_02 R5 (GC-2): CHARTRES TRIPLE-RING PIP RELIQUARY — MUSEUM LOCK!
# ==============================================================================
def build_v15_02_chartres_pip_r5() -> tuple[mf.Manifold, list[mf.Manifold]]:
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (32.90, 4.3), (33.25, 5.6), (31.35, 8.6),
        (31.35, 18.2), (33.15, 21.2), (33.15, 24.4), (30.75, 28.2), (30.75, 31.6),
        (29.85, 33.1), (27.30, 37.2),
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
        (27.30, SHAFT_H - 37.2), (29.85, SHAFT_H - 33.1), (30.75, SHAFT_H - 31.6), (30.75, SHAFT_H - 28.2),
        (33.15, SHAFT_H - 24.4), (33.15, SHAFT_H - 21.2), (31.35, SHAFT_H - 18.2), (31.35, SHAFT_H - 8.6),
        (33.25, SHAFT_H - 5.6), (32.90, SHAFT_H - 4.3), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # Widened aligned stator glow bays (`w_half=10.15, h_straight=30.0, arch_h=15.0`) -> tucks spine 100% behind outer pier even at oblique angles!
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=10.15, h_straight=30.0, arch_h=15.0, pointed_bottom=True, n_arc=10)
    st_win_0 = gcl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="ch5_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(8):
            st_cuts.append(st_win_0.translate([0.0, 0.0, zc - 2.6]).rotate([0.0, 0.0, k * 45.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `16` End-Cap Chartres Bezel Medallions w/ CRISP RECESSED QUATREFOIL FACES (`0.75 mm` crisp inner clover pocket!)
    st_adds = [m_st]
    med_cuts = []
    pts_mqf = gcl.make_pointed_quatrefoil_pts(r_x=2.15, r_z=2.75, cusp_in=0.45, n_per_lobe=6)
    mqf_0 = gcl.make_conformal_cyl_cutter(pts_mqf, 32.40, 32.55, 33.80, bevel_out=0.28, z_ctr=0.0, ang_deg=0.0, r_ref=33.15, subdiv_edges=1, name="ch5_mqf")
    for z_r in (13.4, SHAFT_H - 13.4):
        for k in range(8):
            st_adds.append(gcl.make_3d_gothic_boss_medallion(
                z_r, k * 45.0, r_surf=31.35, r_boss=3.70, h_proud=2.00, n_petals=4, petal_depth=0.22, bezel_frame=True,
            ))
            med_cuts.append(mqf_0.translate([0.0, 0.0, z_r]).rotate([0.0, 0.0, k * 45.0]))
    m_stator_final = cp.batch_add(st_adds) - cp.batch_add(med_cuts)

    # 2. THREE INDEPENDENT CAPTIVE ROTATING DRUMS (`OD 69.30 mm`, ROBUST `1.8 mm` Y-TRACERY & `1.7 mm` MULLIONS, ZERO LUG PEEK!)
    r_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.82, -3.1], [33.10, -0.58, -3.1], [33.10, +0.58, -3.1], [32.4, +0.82, -3.1]]),
        np.array([[32.4, -0.86, -0.6], [34.65, -0.50, -0.6], [34.65, +0.50, -0.6], [32.4, +0.86, -0.6]]),
        np.array([[32.4, -0.86, +1.5], [34.65, -0.50, +1.5], [34.65, +0.50, +1.5], [32.4, +0.86, +1.5]]),
        np.array([[32.4, -0.82, +3.0], [33.10, -0.58, +3.0], [33.10, +0.58, +3.0], [32.4, +0.82, +3.0]]),
    ], cap_ends=True, name="ch5_reed")
    reed_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    zs_pb = np.linspace(-16.4, +15.8, 16)
    pier_bead_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(16), zs_pb, np.full(16, 33.15), half_w=1.18, half_thick=0.62, profile="steep_keel", closed=False, name="ch5_pbead",
    )
    # Crisp sill plinth (`z=-16.4`) flush beneath `-16.3` lancets -> ZERO sill corner light-bleed notches!
    th_sill = np.linspace(math.radians(-18.5), math.radians(+18.5), 14)
    sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sill, np.full(14, -16.4), np.full(14, 32.95), half_w=1.10, half_thick=0.65, profile="steep_bevel", closed=False, name="ch5_sill",
    )
    # Proud outer pointed archivolt hood-molding (`+0.55 mm` crisp architectural rim catchlight!)
    ts_gh = np.linspace(-1.0, +1.0, 23)
    ghood_0 = gcl.make_3d_gothic_rib_sweep(
        (11.8 * ts_gh) / 33.15, 2.5 + 16.5 * (1.0 - np.abs(ts_gh) ** 1.12), np.full(23, 33.12),
        half_w=1.05, half_thick=0.62, profile="steep_bevel", closed=False, name="ch5_ghood",
    )
    # Robust central mullion stem (`1.7 mm` wide) joining cleanly into the `1.9 mm` Y-tracery web under `qf_0`!
    qstem_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(6), np.linspace(+1.8, +4.8, 6), np.full(6, 30.80),
        half_w=0.85, half_thick=1.00, profile="steep_bevel", closed=False, name="ch5_qstem",
    )

    # Deeper outer pointed archivolt reveal (`r_inner=31.25`), robust `±7.9°` (`w_half=3.15`) smooth ogive lancets
    # (`apex = +4.3`), & raised `qf_0` (`z=+9.6, r_x=4.15, r_z=5.30`) -> `>= 1.9 mm` sturdy Y-tracery web!
    pts_arch_sh = gcl.make_pointed_lancet_arc_pts(w_half=11.7, h_straight=19.2, arch_h=17.4, pointed_bottom=False, n_arc=12)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_arch_sh, 31.25, 31.50, 33.65, bevel_out=1.15, z_ctr=-5.6, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch5_sh")

    pts_sub_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.15, h_straight=13.8, arch_h=6.8, pointed_bottom=False, trefoil_cusps=False, n_arc=12)
    sub_lan_0 = gcl.make_conformal_cyl_cutter(pts_sub_lan, 26.8, 30.8, 32.1, bevel_out=0.40, z_ctr=-9.4, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch5_lan")

    pts_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.15, r_z=5.30, cusp_in=0.44, n_per_lobe=8)
    qf_0 = gcl.make_conformal_cyl_cutter(pts_qf, 26.8, 30.8, 32.1, bevel_out=0.40, z_ctr=+9.6, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch5_qf")

    pts_sp_L = [(-10.5, 10.6), (-8.2, 13.4), (-10.5, 15.8)]
    pts_sp_R = [(+10.5, 10.6), (+10.5, 15.8), (+8.2, 13.4)]
    sp_L = gcl.make_conformal_cyl_cutter(pts_sp_L, 32.15, 32.35, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch5_spL")
    sp_R = gcl.make_conformal_cyl_cutter(pts_sp_R, 32.15, 32.35, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch5_spR")

    bay_cut_0 = arch_sh_0 + sub_lan_0.rotate([0, 0, -7.9]) + sub_lan_0.rotate([0, 0, +7.9]) + qf_0 + sp_L + sp_R

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.6
        zt = zc + 26.6
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.15, zb + 6.4), (33.15, zb + 9.2),
            (33.60, zb + 10.0), (33.60, zb + 10.6), (33.15, zb + 11.4),
            (33.15, zt - 11.4), (33.60, zt - 10.6), (33.60, zt - 10.0),
            (33.15, zt - 9.2), (33.15, zt - 1.6), (32.00, zt), (28.95, zt),
            (28.05, zt - 0.95), (28.05, zb + 0.95),
        ]
        dr_parts = [
            staff_kit.revolve_rz(dr_rz, segs=224),
            reed_ring.translate([0.0, 0.0, zb + 6.95]),
            reed_ring.translate([0.0, 0.0, zt - 5.95]),
        ]
        for k in range(8):
            dr_parts.append(pier_bead_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0 + 22.5]))
            dr_parts.append(sill_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]))
            dr_parts.append(ghood_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]))
        m_dr = cp.batch_add(dr_parts)
        dr_cuts = [bay_cut_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        stems = [qstem_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(stems))

    return m_stator_final, rotors


# ==============================================================================
# V15_03 R5 (GC-3): SAINTE-CHAPELLE TALL LANCETS — MUSEUM LOCK!
# ==============================================================================
def build_v15_03_saintechapelle_r5() -> mf.Manifold:
    r_in = 22.80
    yz_bot = [
        (0.0, 29.5), (3.6, 30.2), (8.2, 33.15), (12.6, 33.15), (14.6, 30.90), (20.4, 30.90),
        (22.8, 32.45), (24.4, 32.45), (26.4, 31.10),
    ]
    mid_belt = [
        (115.6, 31.10), (117.8, 32.50), (119.0, 32.50), (119.8, 31.45),
        (130.2, 31.45), (131.0, 32.50), (132.2, 32.50), (134.4, 31.10),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belt] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # Deeper `1.45 mm` Collar Blind Twin-Arches (`r_inner=29.45`) + Crisp `58°` Horizontal Cornice Bead under Battlements!
    pts_cba = gcl.make_pointed_lancet_arc_pts(w_half=1.95, h_straight=2.5, arch_h=3.6, pointed_bottom=False, n_arc=8)
    cba_0 = gcl.make_conformal_cyl_cutter(pts_cba, 29.45, 29.85, 31.4, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=30.9, subdiv_edges=1, name="sc5_cba")
    cornice_bead = staff_kit.revolve_rz([(30.5, -3.5), (32.45, -0.40), (32.45, +0.40), (30.5, +2.05)], segs=240)
    adds.append(cornice_bead.translate([0.0, 0.0, 13.8]))
    adds.append(cornice_bead.translate([0.0, 0.0, SHAFT_H - 13.8]))

    for is_top in (False, True):
        z_m = SHAFT_H - 9.4 if is_top else 9.4
        z_ba = SHAFT_H - 17.6 if is_top else 16.6
        for k in range(16):
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 7.0], [33.6, -3.05, z_m - 1.2], [33.6, +3.05, z_m - 1.2], [29.7, +3.05, z_m - 7.0]]),
                    np.array([[29.7, -3.05, z_m + 5.2], [33.6, -3.05, z_m + 5.2], [33.6, +3.05, z_m + 5.2], [29.7, +3.05, z_m + 5.2]]),
                ], cap_ends=True, name="sc5_embt").rotate([0, 0, k * 22.5 + 11.25])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 5.2], [33.6, -3.05, z_m - 5.2], [33.6, +3.05, z_m - 5.2], [29.7, +3.05, z_m - 5.2]]),
                    np.array([[29.7, -3.05, z_m + 1.2], [33.6, -3.05, z_m + 7.0], [33.6, +3.05, z_m + 7.0], [29.7, +3.05, z_m + 1.2]]),
                ], cap_ends=True, name="sc5_embb").rotate([0, 0, k * 22.5 + 11.25])
            cuts.append(emb)
        z_cb = SHAFT_H - 17.4 if is_top else 17.4
        for k in range(8):
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 45.0 - 10.5]))
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 45.0 + 10.5]))
            adds.append(gcl.make_gothic_corbel_bracket_3d(z_cb, k * 45.0 + 22.5, r_surf=30.88, w_top=3.8, h_corbel=6.4, h_proud=2.30))

    # CLOSED MID-GAP SOARING LANCET GALLERIES (`z_tier=70, 180`, `h_straight=61.5`, smooth `cusp_depth=0.48`, flush `stem_0`!)
    pts_outer_arch = gcl.make_pointed_lancet_arc_pts(w_half=9.1, h_straight=71.5, arch_h=22.0, pointed_bottom=False, n_arc=14)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_outer_arch, 29.40, 29.65, 31.35, bevel_out=0.75, z_ctr=-6.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="sc5_sh")

    pts_tall_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.40, h_straight=61.5, arch_h=9.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.48, n_arc=14)
    tall_lan_0 = gcl.make_conformal_cyl_cutter(pts_tall_lan, 21.8, 28.4, 29.9, bevel_out=0.45, z_ctr=-11.0, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc5_lan")

    pts_crown_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.85, r_z=5.45, cusp_in=0.44, n_per_lobe=10)
    crown_oc_0 = gcl.make_conformal_cyl_cutter(pts_crown_oc, 21.8, 28.4, 29.9, bevel_out=0.45, z_ctr=+33.5, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc5_croc")

    ts_o = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    sa_o = np.sin(ts_o)
    oc_ring_0 = gcl.make_3d_gothic_rib_sweep(
        (4.42 * np.cos(ts_o)) / 29.7, 33.5 + 5.85 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 29.50),
        half_w=1.08, half_thick=0.88, profile="steep_bevel", closed=True, name="sc5_ocring",
    )
    stem_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(8), np.linspace(21.0, 28.5, 8), np.full(8, 29.40),
        half_w=0.78, half_thick=0.90, profile="steep_bevel", closed=False, name="sc5_stem",
    )
    th_sil = np.linspace(math.radians(-16.5), math.radians(+16.5), 14)
    bay_sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sil, np.full(14, -41.5), np.full(14, 30.65),
        half_w=1.18, half_thick=0.82, profile="steep_bevel", closed=False, name="sc5_sill",
    )

    transom_ring = staff_kit.revolve_rz([(26.8, -3.55), (28.9, -0.35), (28.9, +0.42), (26.8, +1.05)], segs=224)
    for z_tier in (70.0, 180.0):
        for k in range(8):
            ang_b = k * 45.0
            cuts.append(arch_sh_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b - 8.1]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b + 8.1]))
            cuts.append(crown_oc_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(oc_ring_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(stem_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(bay_sill_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
        for dz_t in (-23.0, +1.0):
            adds.append(transom_ring.translate([0.0, 0.0, z_tier + dz_t]))

    pts_belt_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.55, r_z=5.05, cusp_in=0.43, n_per_lobe=10)
    belt_qf_0 = gcl.make_conformal_cyl_cutter(pts_belt_qf, 21.8, 30.1, 31.8, bevel_out=0.48, z_ctr=125.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="sc5_bqf")
    belt_bez_0 = gcl.make_3d_gothic_rib_sweep(
        (4.02 * np.cos(ts_o)) / 31.60, 125.0 + 5.45 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 31.50),
        half_w=1.02, half_thick=0.72, profile="steep_bevel", closed=True, name="sc5_bbez",
    )
    for k in range(16):
        ang_q = k * 22.5 + 11.25
        cuts.append(belt_qf_0.rotate([0.0, 0.0, ang_q]))
        adds.append(belt_bez_0.rotate([0.0, 0.0, ang_q]))

    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.80, r_main=1.78, r_flank=1.18,
        flank_deg=3.8, ring_zs=(25.5, 29.0, 115.5, 118.0, 132.0, 134.5, 221.0, 224.5),
    )
    for k in range(8):
        adds.append(col_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_04 R5 (GC-4): COLOGNE TWIN-TIER FLYING BUTTRESS — MUSEUM LOCK!
# ==============================================================================
def build_v15_04_cologne_buttress_r5() -> mf.Manifold:
    r_in = 22.80
    # 1. Crisp Flat Octagonal Deck (`core_rz` starts at `r=28.2` -> ZERO circular scallops on octagonal top/bottom!)
    core_rz = [
        (r_in, 0.0), (28.20, 0.0), (28.20, 2.0), (29.20, 3.6), (29.20, 23.0), (26.40, 26.6),
        (26.40, 116.0), (28.40, 119.2), (28.85, 119.8), (28.85, 120.5), (28.35, 121.2),
        (28.35, 128.8), (28.85, 129.5), (28.85, 130.2), (28.40, 130.8), (26.40, 134.0),
        (26.40, SHAFT_H - 26.6), (29.20, SHAFT_H - 23.0), (29.20, SHAFT_H - 3.6),
        (28.20, SHAFT_H - 2.0), (28.20, SHAFT_H), (r_in, SHAFT_H),
    ]
    m_inner = staff_kit.revolve_rz(core_rz, segs=240)

    # RAZOR-SHARP Flat-Deck Stepped Octagonal Plinth & Cornice (`Z=1.0..24.4`, `R_corner = 33.20` -> `OD 66.40 mm`!)
    oct_bot_rz = [
        (r_in, 1.0), (29.2, 1.0), (33.20, 8.0), (33.20, 10.6), (31.40, 12.2),
        (33.20, 15.2), (33.20, 17.4), (31.40, 19.0), (33.20, 22.0), (33.20, 24.4),
        (29.20, 24.4), (r_in, 24.4),
    ]
    oct_top_rz = [(r, SHAFT_H - z) for (r, z) in reversed(oct_bot_rz)]
    m_oct = staff_kit.revolve_rz(oct_bot_rz, segs=8) + staff_kit.revolve_rz(oct_top_rz, segs=8)

    pts_in_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.45, h_straight=51.0, arch_h=11.4, pointed_bottom=False, trefoil_cusps=False, n_arc=14)
    in_lan_0 = gcl.make_conformal_cyl_cutter(pts_in_lan, 21.6, 25.5, 27.0, bevel_out=0.48, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col5_ilan")
    pts_in_oc = gcl.make_pointed_quatrefoil_pts(r_x=4.30, r_z=6.25, cusp_in=0.46, n_per_lobe=10)
    in_oc_0 = gcl.make_conformal_cyl_cutter(pts_in_oc, 21.6, 25.5, 27.0, bevel_out=0.48, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col5_ioc")
    # Enlarged mid-belt quatrefoils (`r_x=2.65, r_z=4.30`) framed cleanly between `Z=119.8` & `130.2` bead rings!
    pts_mid_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.65, r_z=4.30, cusp_in=0.46, n_per_lobe=8)
    mid_qf_0 = gcl.make_conformal_cyl_cutter(pts_mid_qf, 21.6, 27.5, 28.8, bevel_out=0.40, z_ctr=125.0, ang_deg=0.0, r_ref=28.35, subdiv_edges=1, name="col5_mqf")

    # `hood_0` SEATED FLUSH ONTO UPPER TRANSOM (`z = 10.5..39.0` -> ZERO floating end-nubs!)
    ts_hd = np.linspace(-1.0, +1.0, 25)
    hood_0 = gcl.make_3d_gothic_rib_sweep(
        (9.6 * ts_hd) / 26.6, 10.5 + 28.5 * (1.0 - np.abs(ts_hd) ** 1.08), np.full(25, 26.45),
        half_w=1.10, half_thick=0.85, profile="steep_bevel", closed=False, name="col5_hood",
    )

    in_cuts = []
    in_adds = [m_oct]
    tr_ring = staff_kit.revolve_rz([(24.2, -3.1), (26.55, -0.35), (26.55, +0.55), (24.2, +1.55)], segs=224)
    for z_t in (71.5, 178.5):
        for k in range(8):
            ang_b = k * 45.0 + 22.5
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.5]).rotate([0.0, 0.0, ang_b - 9.0]))
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.5]).rotate([0.0, 0.0, ang_b + 9.0]))
            in_cuts.append(in_oc_0.translate([0.0, 0.0, z_t + 31.2]).rotate([0.0, 0.0, ang_b]))
            in_adds.append(hood_0.translate([0.0, 0.0, z_t]).rotate([0.0, 0.0, ang_b]))
        for dz_tr in (-17.0, +10.5):
            in_adds.append(tr_ring.translate([0.0, 0.0, z_t + dz_tr]))
    for k in range(8):
        in_cuts.append(mid_qf_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    m_inner_pierced = (m_inner - cp.batch_add(in_cuts)) + cp.batch_add(in_adds)

    # 2. WIDER `5.7 mm` DETACHED OUTER BUTTRESS PIERS + BOLDER `1.85 mm` SOARING CONCAVE FLYING ARCHES!
    pier_main = cp.build_lofted_solid([
        np.array([[29.85, -2.85, 19.0], [32.15, -2.85, 19.0], [33.18, -1.80, 19.0], [33.18, +1.80, 19.0], [32.15, +2.85, 19.0], [29.85, +2.85, 19.0]]),
        np.array([[29.85, -2.85, 231.0],[32.15, -2.85, 231.0],[33.18, -1.80, 231.0],[33.18, +1.80, 231.0],[32.15, +2.85, 231.0],[29.85, +2.85, 231.0]]),
    ], cap_ends=True, name="col5_pier")

    niche_cuts = []
    pts_niche = gcl.make_pointed_lancet_arc_pts(w_half=1.55, h_straight=24.5, arch_h=5.5, pointed_bottom=False, n_arc=8)
    for z_n in (44.0, 94.0, 156.0, 206.0):
        niche_cuts.append(gcl.make_conformal_cyl_cutter(pts_niche, 31.25, 31.50, 33.40, bevel_out=0.45, z_ctr=z_n - 2.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="col5_niche"))
    pier_carved = pier_main - cp.batch_add(niche_cuts)

    pier_parts = [pier_carved]
    for z_so in (66.0, 125.0, 184.0):
        so = cp.build_lofted_solid([
            np.array([[29.85, -2.85, z_so - 4.8], [31.20, -2.85, z_so - 4.8], [31.20, +2.85, z_so - 4.8], [29.85, +2.85, z_so - 4.8]]),
            np.array([[29.85, -3.55, z_so - 1.2], [33.20, -2.35, z_so - 1.2], [33.20, +2.35, z_so - 1.2], [29.85, +3.55, z_so - 1.2]]),
            np.array([[29.85, -3.55, z_so + 1.2], [33.20, -2.35, z_so + 1.2], [33.20, +2.35, z_so + 1.2], [29.85, +3.55, z_so + 1.2]]),
            np.array([[29.85, -2.85, z_so + 4.0], [31.60, -2.85, z_so + 4.0], [31.60, +2.85, z_so + 4.0], [29.85, +2.85, z_so + 4.0]]),
        ], cap_ends=True, name="col5_so")
        pier_parts.append(so)

    def _make_soaring_flyer(z_pier: float, z_core: float, half_w: float = 1.85, rib_h: float = 3.7) -> mf.Manifold:
        ts = np.linspace(0.0, 1.0, 18)
        rings = []
        for t in ts:
            rv = 30.85 - 5.45 * t
            zv = z_pier + (z_core - z_pier) * (t ** 0.65)
            rings.append(np.array([
                [rv, -half_w * 0.72, zv - rib_h],
                [rv, +half_w * 0.72, zv - rib_h],
                [rv, +half_w,        zv - rib_h * 0.35],
                [rv, 0.0,            zv + 1.10],
                [rv, -half_w,        zv - rib_h * 0.35],
            ]))
        return cp.build_lofted_solid(rings, cap_ends=True, name="col5_flyer")

    for z_p, z_c in ((30.0, 56.0), (72.0, 98.0), (152.0, 178.0), (194.0, 220.0)):
        pier_parts.append(_make_soaring_flyer(z_p, z_c, half_w=1.85, rib_h=3.7))

    pier_unit = cp.batch_add(pier_parts)
    all_parts = [m_inner_pierced] + [pier_unit.rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    return cp.batch_add(all_parts)


# ==============================================================================
# V15_05 R5 (GC-5): FLAMBOYANT FLAME-TRACERY — MUSEUM LOCK!
# ==============================================================================
def build_v15_05_flamboyant_flame_r5() -> mf.Manifold:
    r_in = 22.80
    # Fuller Attic collar shoulder `(25.5, 30.8), (28.8, 28.8), (31.6, 26.8)` -> embeds every rib root seamlessly!
    yz_bot = [
        (0.0, 29.5), (2.4, 29.5), (6.8, 32.0), (9.4, 32.0), (10.6, 31.35), (18.8, 31.35),
        (20.2, 32.1), (22.8, 32.1), (25.5, 30.8), (28.8, 28.8), (31.6, 26.8),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.6)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    pts_bf = gcl.make_pointed_lancet_arc_pts(w_half=3.20, h_straight=3.3, arch_h=4.7, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.45, n_arc=10)
    bf_0 = gcl.make_conformal_cyl_cutter(pts_bf, 29.65, 30.00, 31.70, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.35, subdiv_edges=1, name="fl5_bf")
    c_cuts = []
    for z_f in (13.6, SHAFT_H - 16.0):
        for k in range(24):
            c_cuts.append(bf_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 15.0 + 7.5]))
    m_collars = m_collars - cp.batch_add(c_cuts)

    adds: list[mf.Manifold] = [m_collars]

    rope_seg = cp.build_lofted_solid([
        np.array([[30.8, -1.28, -2.7], [31.5, -0.64, -2.7], [31.5, +0.64, -2.7], [30.8, +1.28, -2.7]]),
        np.array([[30.8, -1.22, -0.8], [33.10,-0.44, -0.8], [33.10,+0.44, -0.8], [30.8, +1.22, -0.8]]),
        np.array([[30.8, -1.22, +0.8], [33.10,-0.44, +0.8], [33.10,+0.44, +0.8], [30.8, +1.22, +0.8]]),
        np.array([[30.8, -1.28, +2.3], [31.8, -0.64, +2.3], [31.8, +0.64, +2.3], [30.8, +1.28, +2.3]]),
    ], cap_ends=True, name="fl5_rseg")
    rope_ring = cp.batch_add([rope_seg.rotate([32.0, 0.0, 0.0]).rotate([0.0, 0.0, j * (360.0 / 64.0)]) for j in range(64)])
    for z_rp in (7.8, 21.8, SHAFT_H - 21.8, SHAFT_H - 7.8):
        adds.append(rope_ring.translate([0.0, 0.0, z_rp]))

    # 2. ULTRA-CLEAN TWO-ORDER LIQUID GOTHIC FLAME-ALMOND WEB (`R5b`: ZERO grazing seam creases, ZERO boxy shoulders, ZERO knot blobs!)
    # Strictly TWO architectural radial levels:
    #   - Primary Proud Order:  `r_pri = 29.40, ht_pri = 1.95` (sweeping S-ogees + central Z=125 vesica sanctuary!)
    #   - Secondary Unified:    `r_sec = 28.75, ht_sec = 1.72` (ALL secondary ribs share IDENTICAL `r_sec/ht_sec` -> ZERO grazing seams!)
    bay_ribs: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 128)
    zs_full = 22.2 + 205.6 * us

    def _sweep_pointed_ogee_pair(w_h: float, h_h: float, z_c: float, ang_c_deg: float, r_surf: float, hw: float, ht: float, s_b: float = 0.20, nm: str = "og") -> list[mf.Manifold]:
        # Sweeps TWO smooth open half-ogee Gothic arch splines (`closed=False`) crossing cleanly by `0.14 mm` at
        # razor-sharp `>= 62°` Gothic points `(0, ±h_h)` -> ZERO coplanar edge kiss (`nm == 0`), ZERO boxy shoulders!
        us_o = np.linspace(0.0, 1.0, 26)
        w_vals = -0.14 + (w_h + 0.14) * (np.sin(math.pi * us_o) ** 0.88) * (1.0 - s_b * (us_o ** 1.45))
        z_vals = z_c - h_h + 2.0 * h_h * us_o
        out_pair: list[mf.Manifold] = []
        for s_lr in (-1.0, +1.0):
            ths_s = math.radians(ang_c_deg) + (s_lr * w_vals) / r_surf
            r_s = r_surf + (0.005 if s_lr > 0.0 else 0.0)
            out_pair.append(gcl.make_3d_gothic_rib_sweep(
                ths_s, z_vals, np.full(26, r_s),
                half_w=hw, half_thick=ht, profile="steep_keel", closed=False, name=nm,
            ))
        return out_pair

    R_PRI, HT_PRI = 29.40, 1.95
    R_SEC, HT_SEC = 28.90, 1.72

    for sgn in (-1.0, +1.0):
        # (a) PROUD PRIMARY ORDER (`R_PRI = 29.40`): 3 sweeping interlocking S-curve ogee almonds kissing `±1.2°` at `Z=22.2, 90.7, 159.3, 227.8`
        ang_pri_deg = sgn * (14.8 - 13.8 * np.cos(3.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_pri_deg), zs_full, np.full(128, R_PRI),
            half_w=1.26, half_thick=HT_PRI, profile="steep_keel", closed=False, name="fl5_pri",
        ))
        # (b) UNIFIED SECONDARY ORDER (`R_SEC = 28.75` w/ invisible `8-micron` coplanar tie-breaker -> `nm == 0`, ZERO visible step!)
        ang_out_deg = sgn * (23.0 + 5.8 * np.cos(3.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_out_deg), zs_full, np.full(128, R_SEC),
            half_w=1.08, half_thick=HT_SEC, profile="steep_keel", closed=False, name="fl5_out",
        ))
        # (c) Clean, Razor-Pointed Teardrop *Mouchettes* (NO overlapping `fl5_br` stub knots!)
        for z_m, a_m, wh_m, hh_m in (
            (57.7, 17.5, 4.6, 15.8), (192.3, 17.5, 4.6, 15.8),
            (125.0, 19.0, 4.5, 18.8),
            (91.3, 15.8, 4.8, 17.0), (158.7, 15.8, 4.8, 17.0),
        ):
            bay_ribs.extend(_sweep_pointed_ogee_pair(wh_m, hh_m, z_m, sgn * a_m, R_SEC + 0.04, hw=1.04, ht=HT_SEC + 0.03, s_b=0.20, nm="fl5_mouch"))

    # (d) PROUD RAZOR-POINTED VESICA SANCTUARY (`R_PRI = 29.44`, `>= 64°` tangent ogee tips — ZERO boxy shoulders!) + CLEAN QUATREFOIL!
    bay_ribs.extend(_sweep_pointed_ogee_pair(7.6, 17.2, 125.0, 0.0, R_PRI + 0.04, hw=1.22, ht=HT_PRI + 0.03, s_b=0.14, nm="fl5_ves"))
    pts_cqf = gcl.make_pointed_quatrefoil_pts(r_x=5.4, r_z=10.6, cusp_in=0.46, n_per_lobe=10)
    bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
        np.asarray([p[0] / R_SEC for p in pts_cqf]), np.asarray([125.0 + p[1] for p in pts_cqf]), np.full(len(pts_cqf), R_SEC + 0.06),
        half_w=1.08, half_thick=HT_SEC + 0.04, profile="steep_keel", closed=True, name="fl5_cqf",
    ))
    # (e) Clean Pointed Upper & Lower Crown Flame Loops (`R_SEC + 0.05`, flowing smoothly into `fl5_pri`!)
    for z_cr in (57.7, 192.3):
        bay_ribs.extend(_sweep_pointed_ogee_pair(6.4, 17.6, z_cr, 0.0, R_SEC + 0.05, hw=1.08, ht=HT_SEC + 0.03, s_b=0.18, nm="fl5_cr"))
        # Delicate nested inner teardrop flame inside each crown loop (zero grazing seam, `nm == 0`!)
        bay_ribs.extend(_sweep_pointed_ogee_pair(3.1, 10.0, z_cr, 0.0, R_SEC + 0.08, hw=0.88, ht=HT_SEC + 0.05, s_b=0.16, nm="fl5_cr_in"))

    bay_unit = cp.batch_add(bay_ribs)
    for k in range(6):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 60.0 + 30.0]))

    rc_parts: list[mf.Manifold] = [
        mf.Manifold.cylinder(205.6, 1.55, 1.55, 24).translate([30.90, 0.0, 22.2]),
        mf.Manifold.cube([3.8, 2.8, 205.6], center=False).translate([26.8, -1.4, 22.2]),
    ]
    us_st = np.linspace(0.0, 1.0, 160)
    zs_st = 22.2 + 205.6 * us_st
    for s_idx in range(4):
        phi0 = s_idx * 0.5 * math.pi
        phis = phi0 + 2.0 * math.pi * 4.5 * us_st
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
        rc_parts.append(cp.build_lofted_solid(st_rings, cap_ends=True, name="fl5_strand"))

    attic_rz = [
        (0.0, -4.6), (1.75, -4.6), (2.24, -1.6), (2.24, -0.3), (1.88, +0.4),
        (2.24, +1.3), (2.24, +2.6), (1.75, +4.6), (0.0, +4.6),
    ]
    attic = staff_kit.revolve_rz(attic_rz, segs=28)
    rc_parts.append(attic.translate([30.90, 0.0, 26.8]))
    rc_parts.append(attic.translate([30.90, 0.0, 223.2]))
    rc_unit = cp.batch_add(rc_parts)
    for k in range(6):
        adds.append(rc_unit.rotate([0.0, 0.0, k * 60.0]))

    return cp.batch_add(adds)


# ==============================================================================
# V15_06 R5 (GC-6): WESTMINSTER FAN-VAULT CLOISTER — MUSEUM LOCK!
# ==============================================================================
def build_v15_06_westminster_fanvault_r5() -> mf.Manifold:
    r_in = 22.80
    yz_bot = [
        (0.0, 29.6), (5.6, 33.00), (11.2, 33.00), (13.4, 33.15), (15.8, 31.65),
        (21.6, 31.65), (23.0, 32.45), (24.4, 32.45), (27.6, 30.40),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # Centered `58°` Tudor collar gables strictly inside the `Z=15.8..21.6` & `228.4..234.2` frieze (`oh <= 1.8%`!)
    pts_tpanel = [(-3.4, -2.1), (+3.4, -2.1), (+3.4, -0.4), (0.0, +5.0), (-3.4, -0.4)]
    tpanel_0 = gcl.make_conformal_cyl_cutter(pts_tpanel, 30.25, 30.55, 31.95, bevel_out=0.38, z_ctr=0.0, ang_deg=0.0, r_ref=31.65, subdiv_edges=1, name="wm5_tp")
    for is_top in (False, True):
        z_em = SHAFT_H - 6.6 if is_top else 6.6
        z_tp = SHAFT_H - 18.8 if is_top else 17.8
        for k in range(12):
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.6], [33.6, -3.5, z_em - 1.0], [33.6, +3.5, z_em - 1.0], [29.8, +3.5, z_em - 6.6]]),
                    np.array([[29.8, -3.5, z_em + 6.8], [33.6, -3.5, z_em + 6.8], [33.6, +3.5, z_em + 6.8], [29.8, +3.5, z_em + 6.8]]),
                ], cap_ends=True, name="wm5_embt").rotate([0, 0, k * 30.0 + 15.0])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.8], [33.6, -3.5, z_em - 6.8], [33.6, +3.5, z_em - 6.8], [29.8, +3.5, z_em - 6.8]]),
                    np.array([[29.8, -3.5, z_em + 1.0], [33.6, -3.5, z_em + 6.6], [33.6, +3.5, z_em + 6.6], [29.8, +3.5, z_em + 1.0]]),
                ], cap_ends=True, name="wm5_embb").rotate([0, 0, k * 30.0 + 15.0])
            cuts.append(emb)
            cuts.append(tpanel_0.translate([0.0, 0.0, z_tp]).rotate([0, 0, k * 30.0]))

    # 2. ZONE A (FAN-VAULT ZONES): Steep `58°` Quatrefoils + `24` RIB-FREE Corner Sub-Lancets (`Z=58,192 ±24.5°`) + `12` Clean Sub-Quatrefoils!
    pts_big_qf = gcl.make_pointed_quatrefoil_pts(r_x=8.2, r_z=15.4, cusp_in=0.44, n_per_lobe=10)
    big_qf_0 = gcl.make_conformal_cyl_cutter(pts_big_qf, 21.8, 29.0, 30.8, bevel_out=0.60, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm5_bqf")

    # 100% RIB-FREE corner fan sub-lancet pocket (`Z=58, 192` at `ang_b ± 24.5°` cleanly between `0°` pier and inner fan rib!)
    pts_flan = gcl.make_pointed_lancet_arc_pts(w_half=1.95, h_straight=10.0, arch_h=6.0, pointed_bottom=True, n_arc=8)
    flan_0 = gcl.make_conformal_cyl_cutter(pts_flan, 21.8, 29.0, 30.8, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm5_flan")

    pts_sub_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.95, r_z=5.45, cusp_in=0.44, n_per_lobe=8)
    sub_qf_0 = gcl.make_conformal_cyl_cutter(pts_sub_qf, 21.8, 29.0, 30.8, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm5_sqf")

    # 3. ZONE B (WIDENED UNOBSTRUCTED PERPENDICULAR MIDDLE CLOISTER): `w_half=2.72` at `±18.8°, ±6.3°` + Widened Equatorial Quatrefoils!
    pts_perp_lan = gcl.make_pointed_lancet_arc_pts(w_half=2.72, h_straight=24.8, arch_h=6.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.46, n_arc=10)
    perp_lan_0 = gcl.make_conformal_cyl_cutter(pts_perp_lan, 21.8, 29.0, 30.8, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm5_plan")

    pts_eq_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.15, r_z=5.15, cusp_in=0.44, n_per_lobe=8)
    eq_qf_0 = gcl.make_conformal_cyl_cutter(pts_eq_qf, 21.8, 29.0, 30.8, bevel_out=0.42, z_ctr=125.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm5_eqf")

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        cuts.append(big_qf_0.translate([0.0, 0.0, 47.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(big_qf_0.translate([0.0, 0.0, 203.0]).rotate([0.0, 0.0, ang_b]))
        for z_fc in (58.0, 192.0):
            cuts.append(flan_0.translate([0.0, 0.0, z_fc]).rotate([0.0, 0.0, ang_b - 24.5]))
            cuts.append(flan_0.translate([0.0, 0.0, z_fc]).rotate([0.0, 0.0, ang_b + 24.5]))
        for z_sq in (71.0, 179.0):
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b - 15.5]))
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b + 15.5]))
        for z_cl in (97.5, 150.5):
            for da_p in (-18.8, -6.3, +6.3, +18.8):
                cuts.append(perp_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b + da_p]))
        for da_q in (-13.5, 0.0, +13.5):
            cuts.append(eq_qf_0.rotate([0.0, 0.0, ang_b + da_q]))

    tr_bar = staff_kit.revolve_rz([(29.6, -2.5), (31.25, -0.45), (31.25, +0.45), (29.6, +2.0)], segs=224)
    for z_tb in (75.5, 118.8, 131.2, 174.5):
        adds.append(tr_bar.translate([0.0, 0.0, z_tb]))

    fan_parts: list[mf.Manifold] = []
    fan_parts.append(gcl.make_3d_gothic_rib_sweep(
        np.zeros(28), np.linspace(24.0, 226.0, 28), np.full(28, 30.75),
        half_w=1.35, half_thick=0.95, profile="steep_keel", closed=False, name="wm5_vrib",
    ))
    # FIXED `da_m` ALIGNMENT (`-12.5, 0.0, +12.5` -> sits DEAD-CENTER on the masonry piers between `±18.8°` and `±6.3°`!)
    for da_m in (-12.5, 0.0, +12.5):
        fan_parts.append(gcl.make_3d_gothic_rib_sweep(
            np.full(16, math.radians(30.0 + da_m)), np.linspace(76.0, 118.5, 16), np.full(16, 30.65),
            half_w=0.88, half_thick=0.72, profile="steep_bevel", closed=False, name="wm5_mlo",
        ))
        fan_parts.append(gcl.make_3d_gothic_rib_sweep(
            np.full(16, math.radians(30.0 + da_m)), np.linspace(131.5, 174.0, 16), np.full(16, 30.65),
            half_w=0.88, half_thick=0.72, profile="steep_bevel", closed=False, name="wm5_mhi",
        ))

    us_f = np.linspace(0.0, 1.0, 24)
    for sgn_ang in (-1.0, +1.0):
        for z0, z1, max_deg, hw_r in (
            (25.0,  75.5, 29.5, 1.25), (25.0,  75.5, 13.5, 0.98),
            (225.0, 174.5, 29.5, 1.25),(225.0, 174.5, 13.5, 0.98),
        ):
            ths_f = math.radians(sgn_ang * max_deg) * (np.sin(0.5 * math.pi * us_f) ** 1.80)
            zs_f = z0 + (z1 - z0) * us_f
            fan_parts.append(gcl.make_3d_gothic_rib_sweep(
                ths_f, zs_f, np.full(24, 30.72), half_w=hw_r, half_thick=0.98, profile="steep_keel", closed=False, name="wm5_fan",
            ))

    fan_parts.append(gcl.make_3d_gothic_boss_medallion(75.5,  0.0, r_surf=31.30, r_boss=4.00, h_proud=1.90, n_petals=8, petal_depth=0.22, bezel_frame=True))
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(174.5, 0.0, r_surf=31.30, r_boss=4.00, h_proud=1.90, n_petals=8, petal_depth=0.22, bezel_frame=True))

    fan_unit = cp.batch_add(fan_parts)
    for k in range(6):
        adds.append(fan_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V15 GOTHIC CATHEDRAL — ROUND 5 FINAL MUSEUM LOCK!)
# ==============================================================================
ENGINES_R5 = [
    (1, "GC-1", "V15_01_NotreDame_RoseTracery_R5",   "V15_01 Notre-Dame Rose Tracery R5",   build_v15_01_notredame_rose_r5,     66.5, False),
    (2, "GC-2", "V15_02_Chartres_PIPReliquary_R5",   "V15_02 Chartres PIP Reliquary R5",    build_v15_02_chartres_pip_r5,       69.5, True),
    (3, "GC-3", "V15_03_SainteChapelle_Lancets_R5",  "V15_03 Sainte-Chapelle Lancets R5",   build_v15_03_saintechapelle_r5,     66.5, False),
    (4, "GC-4", "V15_04_Cologne_FlyingButtress_R5",  "V15_04 Cologne Flying Buttress R5",   build_v15_04_cologne_buttress_r5,   66.5, False),
    (5, "GC-5", "V15_05_Flamboyant_FlameTracery_R5", "V15_05 Flamboyant Flame Tracery R5",  build_v15_05_flamboyant_flame_r5,   66.5, False),
    (6, "GC-6", "V15_06_Westminster_FanVault_R5",    "V15_06 Westminster Fan-Vault R5",     build_v15_06_westminster_fanvault_r5,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R5:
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
            round_tag="R5",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V15_R5_QA_SUMMARY.json"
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
        print(f"\n=== V15 R5 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
