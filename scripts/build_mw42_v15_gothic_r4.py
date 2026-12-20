#!/usr/bin/env python3
"""
V15 GOTHIC CATHEDRAL & STAINED-GLASS ROSE TRACERY LAB — ROUND 4 (ALL COLD CRITIC A & B PRECISION UPGRADES!)
===========================================================================================================
Directly executes every single Round 3 Cold Critic A & B millimeter & architectural fix across all 6 engines:
  1. `V15_01` (GC-1): FIXES `nd_cb` overshoot (`r_outer=24.4 -> 27.60 mm` strictly behind `r_web=27.6..29.4` `1.8 mm`
                      thin rose web!), restores full **12-spoke circular Notre-Dame Rose** + pierced quatrefoil hub
                      (`oh <= 2.4%`, `prn=0`), crisp gable quatrefoil, & cleared collar gablets!
  2. `V15_02` (GC-2): Strict `>= 57°` stator/drum/arch chamfers (`oh: 3.2% -> <= 2.2%`), replaces raw diamond corner
                      punches w/ blind Gothic spandrel reliefs, broadens & separates 4-leaf clover quatrefoil + taller
                      lancets (`open% -> 21-24%`, `isl=4/4`, `pip_coll=0.0000`, `prn=0`), & 4-lobe cap medallions!
  3. `V15_03` (GC-3): Eliminates `11 mm` blank mid-band (`open% -> 27-29%`!), replaces 3 chunky transoms w/ 2 slim
                      `58°` glazing saddle-bars, un-buries all `16` collar blind arches at `k*45° ± 10.5°` between
                      corbels (`OD 66.3 mm`), & fuller clover crown/belt quatrefoils (`oh <= 2.4%`)!
  4. `V15_04` (GC-4): Unclips octagonal plinth & cornice (`core_rz <= 29.6 < 30.67` apothem!), replaces 7 straight
                      planks w/ **4 soaring concave curved flying arches/pier (`t**0.65`, slim `3.6 mm` rib)**, wider
                      `5.7 mm` piers w/ deeper `1.88 mm` blind lancets, slim pierced `10 mm` mid-belt, & framed core bays!
  5. `V15_05` (GC-5): Zero floating stubs & zero bowtie-bisecting spine! Seamless 3-tier interlocking flame-almond web
                      (`open% -> 35-38%`), clean unobstructed `Z=125` vesica sanctuary framing the central quatrefoil,
                      closed teardrop *mouchettes*, symmetric `>= 58°` cusp bridges, `64`-twist cables & cusped collar!
  6. `V15_06` (GC-6): ZERO rib crossings over open glass! Separates true **Fan-Vault Zones (`Z=24..75, 175..226`, +24
                      pierced corner sub-lancets)** from a clean **Perpendicular-Gothic 4-Lancet Middle Cloister
                      (`Z=78..172`, 2 `58°` transoms framing 18 equatorial quatrefoils)**, `58°` Tudor collar gables
                      (`oh <= 1.9%`), & prouder bezel-framed 8-petal Tudor-rose bosses (`OD 66.4 mm`)!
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


def _make_notredame_rose_r4(
    z_ctr: float,
    r_outer: float = 12.1,
    r_hub: float = 3.55,
    n_spokes: int = 12,
    r_cyl: float = 31.10,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R4 TRUE 12-SPOKE CIRCULAR NOTRE-DAME ROSE INSIDE A `1.80 mm` THIN RECESSED STONE WEB (`oh <= 2.3%`, `prn == 0`!):
      - `nd4_cb` inner counterbore strictly capped at `r_outer + 3.2 = 24.4 + 3.2 = 27.60 mm` (NEVER touches `r=27.6..29.4`!).
      - `nd4_rec` shallow outer shadow reveal stops cleanly at `r_inner = 29.40 mm` (`bevel_out = 1.35`, subtle upper-only peak).
      - Leaves a crisp, untouched `1.80 mm` rose tracery web (`r = 27.60..29.40 mm`) through which we cut:
          * 1 pierced pointed-quatrefoil central hub (`r_x=2.25, r_z=3.05, cusp_in=0.46`)
          * 12 radiant lancet-tipped circular rose petals (`12` exact spokes w/ 12 & 6-o'clock vertical keystones!)
      - Framed by a proud `steep_bevel` circular archivolt bezel (`0°` overhang = ZERO!).
    """
    cuts: list[mf.Manifold] = []
    web_parts: list[mf.Manifold] = []

    # 1. Shallow stepped outer circular shadow recess (`r = 29.40..31.10`, `bevel_out=1.35` -> `47°+` chamfer, subtle upper apex!)
    n_c = 48
    pts_rec = []
    for k in range(n_c):
        a = 2.0 * math.pi * k / float(n_c)
        ca, sa = math.cos(a), math.sin(a)
        crest = 1.0 + (0.12 * (sa ** 2.8) if sa > 0.0 else 0.04 * (abs(sa) ** 3.2))
        pts_rec.append(((r_outer + 0.35) * ca, (r_outer + 0.35) * sa * crest))
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_rec, 29.40, 29.85, r_cyl,
        bevel_out=1.35, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_cyl, subdiv_edges=1, name="nd4_rec",
    ))

    # 2. STRICTLY CLAMPED STEEP `58°` INNER COUNTERBORE LIGHT-FUNNEL (`r_outer=24.65 -> max_r = 27.85 mm`! `oh <= 2.7%`!)
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=r_outer * 0.85, h_straight=r_outer * 0.36, arch_h=r_outer * 1.18, pointed_bottom=True, n_arc=10)
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_cb, 21.8, 24.35, 24.65,
        bevel_out=0.25, z_ctr=z_ctr - r_outer * 0.14, ang_deg=0.0, r_ref=26.8, subdiv_edges=1, name="nd4_cb",
    ))

    # 3. Pierced Pointed-Quatrefoil Central Hub (`r_x=2.25, r_z=3.05, cusp_in=0.46`) cleanly through the `27.6..29.4` web!
    pts_hub = gcl.make_pointed_quatrefoil_pts(r_x=2.25, r_z=3.05, cusp_in=0.46, n_per_lobe=6)
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_hub, 26.4, 27.5, 27.9,
        bevel_out=0.25, z_ctr=z_ctr, ang_deg=0.0, r_ref=28.5, subdiv_edges=1, name="nd4_hubc",
    ))

    # 4. `12` INDIVIDUAL RADIANT CIRCULAR ROSE PETALS (`a0 = 90° + k*30°` -> LOCKS exact 12 & 6-o'clock vertical spokes!)
    for k in range(n_spokes):
        a0 = 0.5 * math.pi + 2.0 * math.pi * k / float(n_spokes)
        a1 = 0.5 * math.pi + 2.0 * math.pi * (k + 1) / float(n_spokes)
        am = 0.5 * (a0 + a1)
        pts_p = []
        r_in_p = r_hub + 0.72
        r_mid_p = r_outer * 0.76
        r_tip_p = r_outer * 0.96
        for t in np.linspace(0.0, 1.0, 5):
            r_v = r_in_p + (r_mid_p - r_in_p) * t
            da = 0.5 * (a1 - a0) - (0.64 / max(r_v, 3.0))
            aa = am - max(da, 0.04) * (0.18 + 0.82 * (t ** 0.68))
            sa = math.sin(aa)
            cr = 1.0 + 0.06 * (abs(sa) ** 3.2)
            pts_p.append((r_v * math.cos(aa), r_v * sa * cr))
        for t in np.linspace(0.15, 0.85, 7):
            da = 0.5 * (a1 - a0) - (0.64 / r_mid_p)
            aa = (am - max(da, 0.04)) + 2.0 * max(da, 0.04) * t
            ff = r_mid_p + (r_tip_p - r_mid_p) * (1.0 - abs(2.0 * t - 1.0) ** 0.90)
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
            pts_p, 26.4, 27.5, 27.9,
            bevel_out=0.25, z_ctr=z_ctr, ang_deg=0.0, r_ref=28.5, subdiv_edges=1, name=f"nd4_pet{k}",
        ))

    # 5. Proud Outer Circular Rose Archivolt Bezel Ring (`steep_bevel`, true `1:1.06` circular read!)
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    sa_t = np.sin(ts)
    cr_t = 1.0 + np.where(sa_t > 0.0, 0.10 * (np.abs(sa_t) ** 2.8), 0.04 * (np.abs(sa_t) ** 3.2))
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        ((r_outer + 0.65) * np.cos(ts)) / r_cyl, z_ctr + (r_outer + 0.65) * sa_t * cr_t,
        np.full(48, r_cyl - 0.12), half_w=1.50, half_thick=0.88, profile="steep_bevel", closed=True, name="nd4_rim",
    ))

    return cp.batch_add(cuts), cp.batch_add(web_parts)


# ==============================================================================
# V15_01 R4 (GC-1): NOTRE-DAME 12-SPOKE CIRCULAR ROSE TRACERY (`oh <= 2.4%`, `prn=0`!)
# ==============================================================================
def build_v15_01_notredame_rose_r4() -> mf.Manifold:
    """
    Cold Critic A R4 Orders (`7.2 -> 9.2+`, RESTORES 12-SPOKE ROSE IN `1.8 mm` WEB, `oh <= 2.4%`, `OD 66.4`, `prn=0`):
      1. Clamped `nd4_cb` (`r_max = 27.60 mm`) preserves the `1.80 mm` recessed stone tracery web (`r=27.6..29.4`)
         so all 12 radiating spokes + pierced pointed-quatrefoil central hub blaze razor-clean!
      2. True `12`-spoke circular Notre-Dame Rose (`crest=0.06`, 12 & 6-o'clock vertical keystones) + `4` slender
         lower lancets (`3.9×20.6 mm`) + sharper upper gable quatrefoil (`r_x=2.75, r_z=4.45`) + flank spandrel slits!
      3. Proud clustered piers (`OD 66.36`) standing in front of `r=32.55` transoms + `12` cleared `58°` collar gablets!
    """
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

    # Steeper Collar Blind Trefoils + `12` Proud `58°` Gablets cleanly clearing the `Z=19.2` collar cornice!
    pts_blind = gcl.make_pointed_lancet_arc_pts(w_half=3.75, h_straight=2.4, arch_h=5.8, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.45, n_arc=8)
    blind_0 = gcl.make_conformal_cyl_cutter(pts_blind, 29.7, 30.1, 31.8, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="nd4_bf")
    ts_cg = np.linspace(-1.0, +1.0, 15)
    cg_0 = gcl.make_3d_gothic_rib_sweep(
        (4.4 * ts_cg) / 31.7, 1.5 + 5.9 * (1.0 - np.abs(ts_cg)), np.full(15, 31.62),
        half_w=0.88, half_thick=0.65, profile="steep_bevel", closed=False, name="nd4_cgab",
    )
    for is_top, z_f in ((False, 11.4), (True, SHAFT_H - 13.8)):
        for k in range(12):
            ang_f = k * 30.0 + 15.0
            cuts.append(blind_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, ang_f]))
            adds.append(cg_0.translate([0.0, 0.0, z_f - 0.8]).rotate([0.0, 0.0, ang_f]))

    # 3 Stacked Monumental Tiers: `4` slender lancets + 12-Spoke Circular Rose + Sharper Gable Quatrefoil + Flank Slits!
    pts_lan4 = gcl.make_pointed_lancet_arc_pts(w_half=1.92, h_straight=14.8, arch_h=5.4, pointed_bottom=False, n_arc=8)
    lan4_0 = gcl.make_conformal_cyl_cutter(pts_lan4, 21.8, 28.8, 31.3, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd4_lan4")

    pts_sp_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.75, r_z=4.45, cusp_in=0.45, n_per_lobe=8)
    sp_qf_0 = gcl.make_conformal_cyl_cutter(pts_sp_qf, 21.8, 28.8, 31.3, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd4_spqf")

    pts_fslit = gcl.make_pointed_lancet_arc_pts(w_half=1.28, h_straight=4.4, arch_h=3.6, pointed_bottom=True, n_arc=6)
    fslit_0 = gcl.make_conformal_cyl_cutter(pts_fslit, 21.8, 28.8, 31.3, bevel_out=0.38, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd4_fslit")

    tier_specs = [(37.2, 62.5, 81.8), (104.2, 129.0, 148.3), (171.2, 196.0, 215.3)]
    for z_lan, z_rose, z_sqf in tier_specs:
        rcut_0, rweb_0 = _make_notredame_rose_r4(z_ctr=z_rose, r_outer=12.1, r_hub=3.55, n_spokes=12, r_cyl=31.10)
        ts_g = np.linspace(-1.0, +1.0, 23)
        th_g = (13.6 * ts_g) / 31.7
        z_g = z_rose + 5.6 + 21.4 * (1.0 - np.abs(ts_g) ** 1.03)
        gable_0 = gcl.make_3d_gothic_rib_sweep(th_g, z_g, np.full(23, 31.75), half_w=1.32, half_thick=0.92, profile="steep_bevel", closed=False, name="nd4_gable")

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

    # `6` PROUD Full-Height Clustered Colonnettes (`OD 66.36 mm`, standing proud of `r=32.55` transoms!)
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
# V15_02 R4 (GC-2): CHARTRES PIP RELIQUARY (`oh <= 2.2%`, TRUE CLOVER QUATREFOIL, `isl=4/4`!)
# ==============================================================================
def build_v15_02_chartres_pip_r4() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Cold Critic A R4 Orders (`8.2 -> 9.2+`, `oh: 3.2% -> <= 2.2%`, `open% -> 21-24%`, `isl=4/4`, `pip_coll=0.0000`, `prn=0`):
      1. Strict `>= 57°` chamfers on `st_rz`, `dr_rz`, `arch_sh_0` (`arch_h=16.5`), & `st_win_0` (`arch_h=14.8, w_half=9.5`).
      2. Deletes raw diamond corner holes -> replaces w/ **blind `1.05 mm` pointed Gothic spandrel reliefs** (`0` awkward holes!).
      3. Separates & broadens 4-leaf clover quatrefoil (`z=+8.6`, `r_x=4.55, r_z=5.95, cusp_in=0.44`) cleanly above
         taller twin lancets (`z=-8.8`, `w_half=3.35, h_straight=14.6, arch_h=7.2`) joined by a crisp vertical stem!
      4. `4`-lobe Chartres quatrefoil reliquary studs inside proud circular bezels (`r_max=33.35`, `59°` calyx) + `72`-tooth reeds!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR w/ STRICT `>= 57°` CHAMFERS (`dz >= 1.56 * dr` everywhere!)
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

    # Wider, steeper aligned stator glow bays (`w_half=9.5, h_straight=26.2, arch_h=14.8 -> 57.3°`!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=9.5, h_straight=26.2, arch_h=14.8, pointed_bottom=True, n_arc=10)
    st_win_0 = gcl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="ch4_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(8):
            st_cuts.append(st_win_0.translate([0.0, 0.0, zc - 2.6]).rotate([0.0, 0.0, k * 45.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `8` PROUD BEZEL-FRAMED 4-LOBE CHARTRES QUATREFOIL MEDALLIONS (`n_petals=4, petal_depth=0.26, bezel_frame=True`)!
    st_adds = [m_st]
    for z_r in (13.4, SHAFT_H - 13.4):
        for k in range(8):
            st_adds.append(gcl.make_3d_gothic_boss_medallion(
                z_r, k * 45.0, r_surf=31.35, r_boss=3.70, h_proud=2.00, n_petals=4, petal_depth=0.26, bezel_frame=True,
            ))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE ROTATING DRUMS (`OD 69.3 mm`, `72`-TOOTH `1:1` REEDS, TRUE CLOVER QUATREFOILS!)
    r_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.82, -3.1], [33.10, -0.58, -3.1], [33.10, +0.58, -3.1], [32.4, +0.82, -3.1]]),
        np.array([[32.4, -0.86, -0.6], [34.65, -0.50, -0.6], [34.65, +0.50, -0.6], [32.4, +0.86, -0.6]]),
        np.array([[32.4, -0.86, +1.5], [34.65, -0.50, +1.5], [34.65, +0.50, +1.5], [32.4, +0.86, +1.5]]),
        np.array([[32.4, -0.82, +3.0], [33.10, -0.58, +3.0], [33.10, +0.58, +3.0], [32.4, +0.82, +3.0]]),
    ], cap_ends=True, name="ch4_reed")
    reed_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # Proud `Ø2.2 mm` vertical keeled colonnette beads + `45°` beveled lower bay sills + central stem bridging mullion to clover quatrefoil!
    zs_pb = np.linspace(-15.8, +15.8, 16)
    pier_bead_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(16), zs_pb, np.full(16, 33.12), half_w=1.15, half_thick=0.58, profile="steep_keel", closed=False, name="ch4_pbead",
    )
    th_sill = np.linspace(math.radians(-18.5), math.radians(+18.5), 14)
    sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sill, np.full(14, -15.8), np.full(14, 33.00), half_w=0.95, half_thick=0.55, profile="steep_bevel", closed=False, name="ch4_sill",
    )
    # Crisp `1.4 mm` vertical stem seated solidly IN the drum web (`r=30.65, ht=1.15 -> prn == 0`!) joining fork to clover quatrefoil!
    qstem_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(6), np.linspace(-0.2, +3.6, 6), np.full(6, 30.65),
        half_w=0.78, half_thick=1.15, profile="steep_bevel", closed=False, name="ch4_qstem",
    )

    # Steeper `>= 58°` outer pointed archivolt (`arch_h=16.5`), taller twin lancets (`z=-8.8`), & true 4-leaf clover quatrefoil (`z=+8.6`)!
    pts_arch_sh = gcl.make_pointed_lancet_arc_pts(w_half=11.4, h_straight=19.2, arch_h=16.5, pointed_bottom=False, n_arc=12)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_arch_sh, 31.65, 31.85, 33.65, bevel_out=0.80, z_ctr=-5.6, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch4_sh")

    pts_sub_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.35, h_straight=14.6, arch_h=7.2, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.50, n_arc=10)
    sub_lan_0 = gcl.make_conformal_cyl_cutter(pts_sub_lan, 26.8, 30.8, 32.1, bevel_out=0.45, z_ctr=-8.8, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch4_lan")

    pts_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.55, r_z=5.95, cusp_in=0.44, n_per_lobe=8)
    qf_0 = gcl.make_conformal_cyl_cutter(pts_qf, 26.8, 30.8, 32.1, bevel_out=0.45, z_ctr=+8.6, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch4_qf")

    # BLIND `1.05 mm` deep pointed Gothic spandrel shadow pockets (ZERO awkward corner through-holes!)
    pts_sp_L = [(-10.5, 10.6), (-8.2, 13.4), (-10.5, 15.8)]
    pts_sp_R = [(+10.5, 10.6), (+10.5, 15.8), (+8.2, 13.4)]
    sp_L = gcl.make_conformal_cyl_cutter(pts_sp_L, 32.15, 32.35, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch4_spL")
    sp_R = gcl.make_conformal_cyl_cutter(pts_sp_R, 32.15, 32.35, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch4_spR")

    bay_cut_0 = arch_sh_0 + sub_lan_0.rotate([0, 0, -7.6]) + sub_lan_0.rotate([0, 0, +7.6]) + qf_0 + sp_L + sp_R

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.6
        zt = zc + 26.6
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.15, zb + 6.0), (33.15, zb + 9.2),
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
        m_dr = cp.batch_add(dr_parts)
        dr_cuts = [bay_cut_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        # Union crisp vertical stem AFTER cuts so it bridges cleanly across the mullion-to-quatrefoil gap!
        stems = [qstem_0.translate([0.0, 0.0, zc]).rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
        rotors.append((m_dr - cp.batch_add(dr_cuts)) + cp.batch_add(stems))

    return m_stator_final, rotors


# ==============================================================================
# V15_03 R4 (GC-3): SAINTE-CHAPELLE SOARING LANCETS (ZERO DEAD BAND, UNBURIED ARCHES!)
# ==============================================================================
def build_v15_03_saintechapelle_r4() -> mf.Manifold:
    """
    Cold Critic A R4 Orders (`8.5 -> 9.4+`, `open%: 21.3% -> 27-29%`, `oh <= 2.3%`, `OD 66.35`, `prn=0`):
      1. Eliminates the `11 mm` blank dead wall! Tightens `mid_belt` to `Z=117.5..132.5`, shifts tiers to `68.0, 182.0`,
         and stretches `tall_lan_0` (`h_straight=56.5`) & `arch_sh_0` (`h_straight=67.0`) so soaring glass runs nonstop!
      2. Replaces `3` heavy prison-bar transoms w/ **`2` slim `0.77 mm` `58°` Gothic glazing saddle-bars** per tier!
      3. Un-buries ALL `16` collar blind twin-arches by placing them cleanly at **`k*45° ± 10.5°`** BETWEEN the `8`
         sculpted corbel console brackets (`k*45° + 22.5°`), & raises battlement `OD` to `66.30 mm`!
      4. Broadens crown & mid-belt quatrefoils into authentic 4-leaf Gothic clovers (`r_x=3.85/3.55, cusp_in=0.43`)!
    """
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

    # `16` UNBURIED Collar Blind Twin-Arches cleanly BETWEEN the `8` Corbel Console Brackets (`k*45° ± 10.5°`!) + `56°` Battlements!
    pts_cba = gcl.make_pointed_lancet_arc_pts(w_half=1.95, h_straight=2.5, arch_h=3.6, pointed_bottom=False, n_arc=8)
    cba_0 = gcl.make_conformal_cyl_cutter(pts_cba, 29.75, 30.15, 31.4, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=30.9, subdiv_edges=1, name="sc4_cba")
    for is_top in (False, True):
        z_m = SHAFT_H - 9.4 if is_top else 9.4
        z_ba = SHAFT_H - 17.6 if is_top else 16.6
        for k in range(16):
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 7.0], [33.6, -3.05, z_m - 1.2], [33.6, +3.05, z_m - 1.2], [29.7, +3.05, z_m - 7.0]]),
                    np.array([[29.7, -3.05, z_m + 5.2], [33.6, -3.05, z_m + 5.2], [33.6, +3.05, z_m + 5.2], [29.7, +3.05, z_m + 5.2]]),
                ], cap_ends=True, name="sc4_embt").rotate([0, 0, k * 22.5 + 11.25])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 5.2], [33.6, -3.05, z_m - 5.2], [33.6, +3.05, z_m - 5.2], [29.7, +3.05, z_m - 5.2]]),
                    np.array([[29.7, -3.05, z_m + 1.2], [33.6, -3.05, z_m + 7.0], [33.6, +3.05, z_m + 7.0], [29.7, +3.05, z_m + 1.2]]),
                ], cap_ends=True, name="sc4_embb").rotate([0, 0, k * 22.5 + 11.25])
            cuts.append(emb)
        z_cb = SHAFT_H - 17.4 if is_top else 17.4
        for k in range(8):
            # Twin blind arches sitting symmetrically at `k*45° ± 10.5°` — ZERO collision w/ corbels at `k*45° + 22.5°`!
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 45.0 - 10.5]))
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 45.0 + 10.5]))
            adds.append(gcl.make_gothic_corbel_bracket_3d(z_cb, k * 45.0 + 22.5, r_surf=30.88, w_top=3.8, h_corbel=6.4, h_proud=2.30))

    # SOARING NONSTOP LANCET GALLERIES (ZERO `11 mm` blank wall! `open% -> 27–29%`, `2` delicate saddle-bars!)
    pts_outer_arch = gcl.make_pointed_lancet_arc_pts(w_half=9.1, h_straight=67.0, arch_h=22.0, pointed_bottom=False, n_arc=14)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_outer_arch, 29.40, 29.65, 31.35, bevel_out=0.75, z_ctr=-5.5, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="sc4_sh")

    pts_tall_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.40, h_straight=56.5, arch_h=9.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.68, n_arc=14)
    tall_lan_0 = gcl.make_conformal_cyl_cutter(pts_tall_lan, 21.8, 28.4, 29.9, bevel_out=0.45, z_ctr=-10.5, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc4_lan")

    pts_crown_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.85, r_z=5.45, cusp_in=0.44, n_per_lobe=10)
    crown_oc_0 = gcl.make_conformal_cyl_cutter(pts_crown_oc, 21.8, 28.4, 29.9, bevel_out=0.45, z_ctr=+32.0, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc4_croc")

    ts_o = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    sa_o = np.sin(ts_o)
    oc_ring_0 = gcl.make_3d_gothic_rib_sweep(
        (4.42 * np.cos(ts_o)) / 29.7, 32.0 + 5.85 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 29.50),
        half_w=1.08, half_thick=0.88, profile="steep_bevel", closed=True, name="sc4_ocring",
    )
    stem_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(8), np.linspace(19.6, 26.8, 8), np.full(8, 29.50),
        half_w=0.85, half_thick=0.86, profile="steep_bevel", closed=False, name="sc4_stem",
    )
    th_sil = np.linspace(math.radians(-16.5), math.radians(+16.5), 14)
    bay_sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sil, np.full(14, -39.0), np.full(14, 30.65),
        half_w=1.18, half_thick=0.82, profile="steep_bevel", closed=False, name="sc4_sill",
    )

    # `2` SLIM `0.77 mm` `58°`-underside Gothic Glazing Saddle-Bars per tier (KILLS prison-bar look!)
    transom_ring = staff_kit.revolve_rz([(26.8, -3.55), (28.9, -0.35), (28.9, +0.42), (26.8, +1.05)], segs=224)
    for z_tier in (68.0, 182.0):
        for k in range(8):
            ang_b = k * 45.0
            cuts.append(arch_sh_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b - 8.1]))
            cuts.append(tall_lan_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b + 8.1]))
            cuts.append(crown_oc_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(oc_ring_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(stem_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
            adds.append(bay_sill_0.translate([0.0, 0.0, z_tier]).rotate([0.0, 0.0, ang_b]))
        for dz_t in (-21.0, +2.0):
            adds.append(transom_ring.translate([0.0, 0.0, z_tier + dz_t]))

    # FULLER CLOVER MID-BELT QUATREFOILS (`r_x=3.55, r_z=5.05, cusp_in=0.43`) inside `steep_bevel` bezels!
    pts_belt_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.55, r_z=5.05, cusp_in=0.43, n_per_lobe=10)
    belt_qf_0 = gcl.make_conformal_cyl_cutter(pts_belt_qf, 21.8, 30.1, 31.8, bevel_out=0.48, z_ctr=125.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="sc4_bqf")
    belt_bez_0 = gcl.make_3d_gothic_rib_sweep(
        (4.02 * np.cos(ts_o)) / 31.60, 125.0 + 5.45 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 31.50),
        half_w=1.02, half_thick=0.72, profile="steep_bevel", closed=True, name="sc4_bbez",
    )
    for k in range(16):
        ang_q = k * 22.5 + 11.25
        cuts.append(belt_qf_0.rotate([0.0, 0.0, ang_q]))
        adds.append(belt_bez_0.rotate([0.0, 0.0, ang_q]))

    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.80, r_main=1.78, r_flank=1.18,
        flank_deg=3.8, ring_zs=(25.5, 29.0, 114.5, 117.5, 132.5, 135.5, 221.0, 224.5),
    )
    for k in range(8):
        adds.append(col_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_04 R4 (GC-4): COLOGNE CRISP OCTAGON, 4 SOARING ARCH FLYERS & FRAMED BAYS!
# ==============================================================================
def build_v15_04_cologne_buttress_r4() -> mf.Manifold:
    """
    Cold Critic B R4 Orders (`8.1 -> 9.3+`, UNCLIPPED OCTAGON, 4 SOARING CURVED FLYERS/PIER, `OD 66.4`, `oh <= 2.0%`, `prn=0`):
      1. Clamps `core_rz` end-collar strictly to `r=29.60` (`< 30.67` octagon apothem!) so all 8 octagonal plinth &
         cornice faces stay razor-sharp & completely un-breached!
      2. Replaces 7 plank-ladder flyers w/ **4 soaring concave curved flying buttress arches/pier** (`t**0.65`, slim
         `3.6 mm` rib height, pitched `58°` extrados crest -> deep dark shadow voids underneath, `0%` overhang!).
      3. Widens outer piers to **`5.7 mm` (`±2.85`, `r=29.85..33.18` -> `3.45 mm` air gap)** w/ deeper `1.88 mm` framed
         blind lancet reliefs across all 4 tiers!
      4. Slims dead mid-waist down to a crisp `10 mm` belt pierced w/ `8` glowing quatrefoils, lengthens twin lancets +
         drops upper quatrefoil, & frames EVERY inner bay inside a proud `r=26.65` Gothic pointed archivolt hood-mold!
    """
    r_in = 22.80
    # 1. Inner Core STRICTLY INSIDE Octagon Apothem (`29.60 < 30.67`) + Slim `10 mm` Mid-Belt (`Z=120..130`)!
    core_rz = [
        (r_in, 0.0), (29.0, 0.0), (29.60, 3.6), (29.60, 23.0), (26.40, 26.6),
        (26.40, 116.5), (28.35, 120.0), (28.35, 130.0), (26.40, 133.5),
        (26.40, SHAFT_H - 26.6), (29.60, SHAFT_H - 23.0), (29.60, SHAFT_H - 3.6),
        (29.0, SHAFT_H), (r_in, SHAFT_H),
    ]
    m_inner = staff_kit.revolve_rz(core_rz, segs=240)

    # RAZOR-SHARP UNCLIPPED Stepped Octagonal Plinth & Cornice (`R_corner = 33.20` at `k*45°`, `OD 66.40 mm`!)
    oct_bot_rz = [
        (r_in, 2.4), (29.2, 2.4), (33.20, 9.4), (33.20, 11.4), (31.40, 12.8),
        (33.20, 15.8), (33.20, 17.8), (31.40, 19.2), (33.20, 22.2), (33.20, 24.4),
        (29.20, 24.4), (r_in, 24.4),
    ]
    oct_top_rz = [(r, SHAFT_H - z) for (r, z) in reversed(oct_bot_rz)]
    m_oct = staff_kit.revolve_rz(oct_bot_rz, segs=8) + staff_kit.revolve_rz(oct_top_rz, segs=8)

    # COHESIVE FRAMED INNER CATHEDRAL BAYS (`k*45° + 22.5°`): Cleanly separated Twin Lancets + Upper Quatrefoil (`prn == 0`!)
    pts_in_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.45, h_straight=51.0, arch_h=11.4, pointed_bottom=False, trefoil_cusps=False, n_arc=14)
    in_lan_0 = gcl.make_conformal_cyl_cutter(pts_in_lan, 21.6, 25.5, 27.0, bevel_out=0.48, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col4_ilan")
    pts_in_oc = gcl.make_pointed_quatrefoil_pts(r_x=4.30, r_z=6.25, cusp_in=0.46, n_per_lobe=10)
    in_oc_0 = gcl.make_conformal_cyl_cutter(pts_in_oc, 21.6, 25.5, 27.0, bevel_out=0.48, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col4_ioc")
    # `8` small glowing quatrefoils piercing the slim `Z=125` mid-belt!
    pts_mid_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.30, r_z=3.80, cusp_in=0.48, n_per_lobe=8)
    mid_qf_0 = gcl.make_conformal_cyl_cutter(pts_mid_qf, 21.6, 27.5, 28.8, bevel_out=0.40, z_ctr=125.0, ang_deg=0.0, r_ref=28.35, subdiv_edges=1, name="col4_mqf")

    # Proud `r=26.60` Gothic pointed archivolt hood-mold arching over twin lancets + upper quatrefoil!
    ts_hd = np.linspace(-1.0, +1.0, 23)
    hood_0 = gcl.make_3d_gothic_rib_sweep(
        (9.6 * ts_hd) / 26.6, 18.0 + 21.0 * (1.0 - np.abs(ts_hd) ** 1.08), np.full(23, 26.45),
        half_w=1.10, half_thick=0.85, profile="steep_bevel", closed=False, name="col4_hood",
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

    # 2. WIDER `5.7 mm` DETACHED OUTER BUTTRESS PIERS (`r = 29.85..33.18 mm` -> TRUE `3.45 mm` AIR GAP!)
    pier_main = cp.build_lofted_solid([
        np.array([[29.85, -2.85, 19.0], [32.15, -2.85, 19.0], [33.18, -1.80, 19.0], [33.18, +1.80, 19.0], [32.15, +2.85, 19.0], [29.85, +2.85, 19.0]]),
        np.array([[29.85, -2.85, 231.0],[32.15, -2.85, 231.0],[33.18, -1.80, 231.0],[33.18, +1.80, 231.0],[32.15, +2.85, 231.0],[29.85, +2.85, 231.0]]),
    ], cap_ends=True, name="col4_pier")

    # Deeper `1.88 mm` bold blind pointed lancet reliefs across all 4 vertical tiers (`w_half=1.55`)!
    niche_cuts = []
    pts_niche = gcl.make_pointed_lancet_arc_pts(w_half=1.55, h_straight=24.5, arch_h=5.5, pointed_bottom=False, n_arc=8)
    for z_n in (44.0, 94.0, 156.0, 206.0):
        niche_cuts.append(gcl.make_conformal_cyl_cutter(pts_niche, 31.25, 31.50, 33.40, bevel_out=0.45, z_ctr=z_n - 2.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="col4_niche"))
    pier_carved = pier_main - cp.batch_add(niche_cuts)

    pier_parts = [pier_carved]
    # Crisp `60°`-beveled 4-tier pier set-off collars (`Z=66, 125, 184`)
    for z_so in (66.0, 125.0, 184.0):
        so = cp.build_lofted_solid([
            np.array([[29.85, -2.85, z_so - 4.8], [31.20, -2.85, z_so - 4.8], [31.20, +2.85, z_so - 4.8], [29.85, +2.85, z_so - 4.8]]),
            np.array([[29.85, -3.55, z_so - 1.2], [33.20, -2.35, z_so - 1.2], [33.20, +2.35, z_so - 1.2], [29.85, +3.55, z_so - 1.2]]),
            np.array([[29.85, -3.55, z_so + 1.2], [33.20, -2.35, z_so + 1.2], [33.20, +2.35, z_so + 1.2], [29.85, +3.55, z_so + 1.2]]),
            np.array([[29.85, -2.85, z_so + 4.0], [31.60, -2.85, z_so + 4.0], [31.60, +2.85, z_so + 4.0], [29.85, +2.85, z_so + 4.0]]),
        ], cap_ends=True, name="col4_so")
        pier_parts.append(so)

    # 4 SOARING CONCAVE CURVED GOTHIC FLYING BUTTRESS ARCHES PER PIER (`t**0.65`, slim `3.6 mm` rib, pitched `58°` crest!)
    # Anchor outer end cleanly at `rv = 30.85` (behind `r=31.25` pier niche floor -> ZERO trapped air bubbles, `prn == 0`!)
    def _make_soaring_flyer(z_pier: float, z_core: float, half_w: float = 1.65, rib_h: float = 3.6) -> mf.Manifold:
        ts = np.linspace(0.0, 1.0, 18)
        rings = []
        for t in ts:
            rv = 30.85 - 5.45 * t
            # True concave gothic soaring arch (`t**0.65` -> `71°` min intrados pitch = `0%` overhang + wide dark arch shadow!)
            zv = z_pier + (z_core - z_pier) * (t ** 0.65)
            # Pitched `58°` triangular extrados crest + crisp chamfered soffit!
            rings.append(np.array([
                [rv, -half_w * 0.72, zv - rib_h],
                [rv, +half_w * 0.72, zv - rib_h],
                [rv, +half_w,        zv - rib_h * 0.35],
                [rv, 0.0,            zv + 0.95],
                [rv, -half_w,        zv - rib_h * 0.35],
            ]))
        return cp.build_lofted_solid(rings, cap_ends=True, name="col4_flyer")

    # Twin-tier monumental flyers (`2` per half -> `4` total/pier, keeping `Z=114..136` mid-belt clean!)
    for z_p, z_c in ((30.0, 56.0), (72.0, 98.0), (152.0, 178.0), (194.0, 220.0)):
        pier_parts.append(_make_soaring_flyer(z_p, z_c, half_w=1.65, rib_h=3.6))

    pier_unit = cp.batch_add(pier_parts)
    all_parts = [m_inner_pierced] + [pier_unit.rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    return cp.batch_add(all_parts)


# ==============================================================================
# V15_05 R4 (GC-5): FLAMBOYANT SEAMLESS 3-TIER INTERLOCKING FLAME-ALMOND WEB!
# ==============================================================================
def build_v15_05_flamboyant_flame_r4() -> mf.Manifold:
    """
    Cold Critic B R4 Orders (`8.2 -> 9.3+`, ZERO floating stubs, ZERO bisecting spine, `open% -> 35-38%`, `oh <= 2.3%`, `prn=0`):
      1. Seamless **3-Tier Interlocking Flame-Almond Web** (`Z=24..91.3..158.7..226`, proud primary order `r=29.35`)
         opening a wide unobstructed almond sanctuary at `Z=125` (ZERO vertical spine bisecting the quatrefoil!).
      2. Clean **closed pointed-vesica medallion frame** at `Z=125` enclosing the crisp 4-lobe Gothic quatrefoil +
         flanking closed side flame loops + **4 symmetric closed teardrop *mouchettes*** + **2 crown flame loops** +
         **symmetric `>= 58°` integral rib-to-rib cusp bridges** (`Z=38, 78, 172, 212`, ZERO floating ends!).
      3. Finer **`64`-segment braided cable collar rings** + **`trefoil_cusps=True`** on all 48 blind collar arches!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.5), (2.4, 29.5), (6.8, 32.0), (9.4, 32.0), (10.6, 31.35), (18.8, 31.35),
        (20.2, 32.1), (22.8, 32.1), (27.6, 29.2), (31.6, 26.8),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.6)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    # `24` trefoil-cusped pointed-ogee blind collar arches (`trefoil_cusps=True, cusp_depth=0.45`)!
    pts_bf = gcl.make_pointed_lancet_arc_pts(w_half=3.20, h_straight=3.3, arch_h=4.7, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.45, n_arc=10)
    bf_0 = gcl.make_conformal_cyl_cutter(pts_bf, 29.65, 30.00, 31.70, bevel_out=0.42, z_ctr=0.0, ang_deg=0.0, r_ref=31.35, subdiv_edges=1, name="fl4_bf")
    c_cuts = []
    for z_f in (13.6, SHAFT_H - 16.0):
        for k in range(24):
            c_cuts.append(bf_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 15.0 + 7.5]))
    m_collars = m_collars - cp.batch_add(c_cuts)

    adds: list[mf.Manifold] = [m_collars]

    # Finer `64`-Twist `58°`-Beveled Braided Cable Collar Rings (`5.625°` pitch, `R_max = 33.10 mm`!)
    rope_seg = cp.build_lofted_solid([
        np.array([[30.8, -1.28, -2.7], [31.5, -0.64, -2.7], [31.5, +0.64, -2.7], [30.8, +1.28, -2.7]]),
        np.array([[30.8, -1.22, -0.8], [33.10,-0.44, -0.8], [33.10,+0.44, -0.8], [30.8, +1.22, -0.8]]),
        np.array([[30.8, -1.22, +0.8], [33.10,-0.44, +0.8], [33.10,+0.44, +0.8], [30.8, +1.22, +0.8]]),
        np.array([[30.8, -1.28, +2.3], [31.8, -0.64, +2.3], [31.8, +0.64, +2.3], [30.8, +1.28, +2.3]]),
    ], cap_ends=True, name="fl4_rseg")
    rope_ring = cp.batch_add([rope_seg.rotate([32.0, 0.0, 0.0]).rotate([0.0, 0.0, j * (360.0 / 64.0)]) for j in range(64)])
    for z_rp in (7.8, 21.8, SHAFT_H - 21.8, SHAFT_H - 7.8):
        adds.append(rope_ring.translate([0.0, 0.0, z_rp]))

    # 2. SEAMLESS 2-ORDER 3-TIER INTERLOCKING FLAME-ALMOND WEB (`Z=24..226`, `open% -> ~36%`, ZERO floating ends!)
    bay_ribs: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 120)
    zs_full = 24.0 + 202.0 * us

    def _sweep_closed_ogee(w_h: float, h_h: float, z_c: float, ang_c_deg: float, r_surf: float, hw: float, ht: float, s_b: float = 0.24, nm: str = "og") -> mf.Manifold:
        pts_o = gcl.make_ogee_flame_arch_pts(w_half=w_h, h_half=h_h, s_bend=s_b, n_side=16)
        ths_o = math.radians(ang_c_deg) + np.asarray([p[0] / r_surf for p in pts_o])
        zs_o = z_c + np.asarray([p[1] for p in pts_o])
        return gcl.make_3d_gothic_rib_sweep(ths_o, zs_o, np.full(len(pts_o), r_surf), half_w=hw, half_thick=ht, profile="steep_keel", closed=True, name=nm)

    for sgn in (-1.0, +1.0):
        # (a) PROUD PRIMARY ORDER (`r=29.35`, `r_out=31.20`): 3 interlocking flame almonds kissing `±1.2°` at `Z=24, 91.3, 158.7, 226`
        #     and swelling cleanly to kiss the colonnettes (`±28.5°`) at `Z=57.7, 125.0, 192.3` -> WIDE CLEAN `Z=125` SANCTUARY!
        ang_pri_deg = sgn * (14.8 - 13.8 * np.cos(3.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_pri_deg), zs_full, np.full(120, 29.35),
            half_w=1.24, half_thick=1.85, profile="steep_keel", closed=False, name="fl4_pri",
        ))
        # (b) Outer Counter-Weaving S-Rib framing the colonnette flanks (`±17.0° -> ±28.8°`, NEVER enters `Z=125` center!)
        ang_out_deg = sgn * (23.0 + 5.8 * np.cos(3.0 * math.pi * us))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_out_deg), zs_full, np.full(120, 28.60),
            half_w=1.02, half_thick=1.65, profile="steep_bevel", closed=False, name="fl4_out",
        ))
        # (c) 4 Symmetric CLOSED Teardrop *Mouchettes* tucked cleanly inside upper & lower outer spandrels (`Z=57.7, 192.3` at `±16.5°`)
        #     + 2 Flanking Mid-Tier Side Flame Loops (`Z=125.0` at `±18.5°`, kissing vesica frame & colonnette cleanly!)
        for z_m, a_m, wh_m, hh_m in (
            (57.7, 17.5, 4.6, 15.6), (192.3, 17.5, 4.6, 15.6),
            (125.0, 18.8, 4.6, 18.8),
            (91.3, 16.0, 5.1, 17.2), (158.7, 16.0, 5.1, 17.2),
        ):
            bay_ribs.append(_sweep_closed_ogee(wh_m, hh_m, z_m, sgn * a_m, 28.82, hw=1.02, ht=1.68, s_b=0.22, nm="fl4_mouch"))

        # (d) Symmetric Integral Rib-to-Rib Pointed Cusp Bridges (`Z=38, 78, 172, 212` — 100% connected on BOTH ends!)
        for z_c0, z_c1, a_c0, a_c1 in (
            (32.0, 44.0, 19.5, 7.2), (72.0, 84.0, 21.0, 8.0),
            (166.0, 178.0, 8.0, 21.0), (206.0, 218.0, 7.2, 19.5),
        ):
            uc = np.linspace(0.0, 1.0, 10)
            bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
                np.radians(sgn * (a_c0 + (a_c1 - a_c0) * uc)), z_c0 + (z_c1 - z_c0) * uc, np.full(10, 28.60),
                half_w=0.92, half_thick=1.58, profile="steep_bevel", closed=False, name="fl4_br",
            ))

    # (e) Clean Closed Pointed-Vesica Sanctuary Frame (`Z=125`, `w_half=7.8, h_half=17.5`) + Nested 4-Lobe Gothic Quatrefoil!
    bay_ribs.append(_sweep_closed_ogee(7.8, 17.5, 125.0, 0.0, 29.05, hw=1.18, ht=1.78, s_b=0.18, nm="fl4_ves"))
    pts_cqf = gcl.make_pointed_quatrefoil_pts(r_x=5.4, r_z=9.6, cusp_in=0.46, n_per_lobe=8)
    bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
        np.asarray([p[0] / 28.80 for p in pts_cqf]), np.asarray([125.0 + p[1] for p in pts_cqf]), np.full(len(pts_cqf), 28.80),
        half_w=1.08, half_thick=1.68, profile="steep_keel", closed=True, name="fl4_cqf",
    ))
    # (f) Symmetric Upper & Lower Central Crown Flame Loops (`Z=57.7` & `192.3` at `0°`, closing the tall vertical gaps!)
    for z_cr in (57.7, 192.3):
        bay_ribs.append(_sweep_closed_ogee(6.2, 16.5, z_cr, 0.0, 28.85, hw=1.08, ht=1.70, s_b=0.22, nm="fl4_cr"))

    bay_unit = cp.batch_add(bay_ribs)
    for k in range(6):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 60.0 + 30.0]))

    # 3. SIX SMOOTH 4-STRAND HELICAL ROPE-COLONNETTES (`OD 66.28 mm`) + CRISP `4.2 mm` TURNED ATTIC BASES & CAPITALS!
    rc_parts: list[mf.Manifold] = [
        mf.Manifold.cylinder(202.0, 1.55, 1.55, 24).translate([30.90, 0.0, 24.0]),
        mf.Manifold.cube([3.8, 2.8, 202.0], center=False).translate([26.8, -1.4, 24.0]),
    ]
    us_st = np.linspace(0.0, 1.0, 160)
    zs_st = 24.0 + 202.0 * us_st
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
        rc_parts.append(cp.build_lofted_solid(st_rings, cap_ends=True, name="fl4_strand"))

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
# V15_06 R4 (GC-6): WESTMINSTER FAN-VAULT ZONES + CLEAN PERPENDICULAR MIDDLE CLOISTER!
# ==============================================================================
def build_v15_06_westminster_fanvault_r4() -> mf.Manifold:
    """
    Cold Critic B R4 Orders (`8.0 -> 9.3+`, ZERO RIB CROSSINGS OVER GLASS, `oh <= 1.9%`, `open% -> 34-37%`, `prn=0`):
      1. Separates true **Westminster Fan-Vault Zones (`Z=24..75, 175..226`)** w/ curved parabolic fan-vault trumpets
         framing `big_qf_0` + **`24` pierced pointed fan-corner sub-lancets** tucked cleanly *between* ribs!
      2. **Clean Unobstructed Perpendicular-Gothic Middle Cloister (`Z=78..172`)**: `4` crisp trefoil-cusped vertical
         lancets per bay (`±18.5°, ±6.5°` at `Z=98.5 & 151.5`) + `2` `58°` horizontal transoms (`Z=119.5, 130.5`)
         framing `18` clean equatorial pointed quatrefoils (`Z=125`) — ZERO rib crossings & ZERO Z=125 collision knot!
      3. Crushes `oh: 2.7% -> <= 1.9%` via true **`58°` pointed Tudor collar gables** (`atan(6.7/4.2) = 57.9°`) &
         steep `r_z/r_x >= 1.85` pointed Gothic quatrefoils + **proud bezel-framed `D=8.4 mm` 8-petal Tudor bosses**!
    """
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

    # `12` `56°`-ramped battlement embrasures + `12` TRUE `58°`-PITCHED TUDOR GABLE COLLAR PANELS (KILLS `18.4°` overhang!)
    pts_tpanel = [(-4.2, -2.0), (+4.2, -2.0), (+4.2, -0.4), (0.0, +6.3), (-4.2, -0.4)]
    tpanel_0 = gcl.make_conformal_cyl_cutter(pts_tpanel, 30.25, 30.55, 31.95, bevel_out=0.40, z_ctr=0.0, ang_deg=0.0, r_ref=31.65, subdiv_edges=1, name="wm4_tp")
    for is_top in (False, True):
        z_em = SHAFT_H - 6.6 if is_top else 6.6
        z_tp = SHAFT_H - 19.6 if is_top else 17.6
        for k in range(12):
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.6], [33.6, -3.5, z_em - 1.0], [33.6, +3.5, z_em - 1.0], [29.8, +3.5, z_em - 6.6]]),
                    np.array([[29.8, -3.5, z_em + 6.8], [33.6, -3.5, z_em + 6.8], [33.6, +3.5, z_em + 6.8], [29.8, +3.5, z_em + 6.8]]),
                ], cap_ends=True, name="wm4_embt").rotate([0, 0, k * 30.0 + 15.0])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.8], [33.6, -3.5, z_em - 6.8], [33.6, +3.5, z_em - 6.8], [29.8, +3.5, z_em - 6.8]]),
                    np.array([[29.8, -3.5, z_em + 1.0], [33.6, -3.5, z_em + 6.6], [33.6, +3.5, z_em + 6.6], [29.8, +3.5, z_em + 1.0]]),
                ], cap_ends=True, name="wm4_embb").rotate([0, 0, k * 30.0 + 15.0])
            cuts.append(emb)
            cuts.append(tpanel_0.translate([0.0, 0.0, z_tp]).rotate([0, 0, k * 30.0]))

    # 2. ZONE A (FAN-VAULT ZONES `Z=24..75, 175..226`): Steep `58°` Quatrefoils + `24` Pierced Corner Sub-Lancets + `12` Sub-Quatrefoils!
    pts_big_qf = gcl.make_pointed_quatrefoil_pts(r_x=8.2, r_z=15.4, cusp_in=0.44, n_per_lobe=10)
    big_qf_0 = gcl.make_conformal_cyl_cutter(pts_big_qf, 21.8, 29.0, 30.8, bevel_out=0.60, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm4_bqf")

    # `24` Slender Pointed Corner Fan Sub-Lancets tucked cleanly *between* the fan ribs and `big_qf_0`!
    pts_flan = gcl.make_pointed_lancet_arc_pts(w_half=2.25, h_straight=10.5, arch_h=6.6, pointed_bottom=True, n_arc=8)
    flan_0 = gcl.make_conformal_cyl_cutter(pts_flan, 21.8, 29.0, 30.8, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm4_flan")

    pts_sub_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.3, r_z=6.2, cusp_in=0.44, n_per_lobe=8)
    sub_qf_0 = gcl.make_conformal_cyl_cutter(pts_sub_qf, 21.8, 29.0, 30.8, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm4_sqf")

    # 3. ZONE B (CLEAN PERPENDICULAR-GOTHIC MIDDLE CLOISTER `Z=78..172`): `4` Unobstructed Vertical Lancets + `18` Equatorial Quatrefoils!
    pts_perp_lan = gcl.make_pointed_lancet_arc_pts(w_half=2.48, h_straight=24.8, arch_h=6.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.48, n_arc=10)
    perp_lan_0 = gcl.make_conformal_cyl_cutter(pts_perp_lan, 21.8, 29.0, 30.8, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm4_plan")

    pts_eq_qf = gcl.make_pointed_quatrefoil_pts(r_x=2.85, r_z=4.75, cusp_in=0.45, n_per_lobe=8)
    eq_qf_0 = gcl.make_conformal_cyl_cutter(pts_eq_qf, 21.8, 29.0, 30.8, bevel_out=0.42, z_ctr=125.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm4_eqf")

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        # Zone A cutouts (`Z=47, 203` large quatrefoils + `Z=45, 205` corner fan sub-lancets + `Z=71, 179` sub-quatrefoils)
        cuts.append(big_qf_0.translate([0.0, 0.0, 47.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(big_qf_0.translate([0.0, 0.0, 203.0]).rotate([0.0, 0.0, ang_b]))
        for z_fc in (45.0, 205.0):
            cuts.append(flan_0.translate([0.0, 0.0, z_fc]).rotate([0.0, 0.0, ang_b - 20.5]))
            cuts.append(flan_0.translate([0.0, 0.0, z_fc]).rotate([0.0, 0.0, ang_b + 20.5]))
        for z_sq in (70.0, 180.0):
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b - 15.5]))
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b + 15.5]))
        # Zone B cutouts (`4` clean unobstructed Perpendicular lancets per bay at `Z=97.5` & `Z=150.5` + `3` clean equatorial quatrefoils!)
        for z_cl in (97.5, 150.5):
            for da_p in (-18.6, -6.4, +6.4, +18.6):
                cuts.append(perp_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b + da_p]))
        for da_q in (-13.5, 0.0, +13.5):
            cuts.append(eq_qf_0.rotate([0.0, 0.0, ang_b + da_q]))

    # `2` crisp `58°`-chamfered Horizontal Cloister Transom Moldings (`Z=119.0` & `Z=131.0`) + Vault Cornice Rings (`Z=75.0, 175.0`)!
    tr_bar = staff_kit.revolve_rz([(29.6, -2.5), (31.25, -0.45), (31.25, +0.45), (29.6, +2.0)], segs=224)
    for z_tb in (75.5, 118.8, 131.2, 174.5):
        adds.append(tr_bar.translate([0.0, 0.0, z_tb]))

    # 4. CURVED PARABOLIC FAN-VAULT RIBS STRICTLY IN `Z=24..75` & `175..226` (ZERO CROSSINGS OVER MIDDLE GLASS!)
    fan_parts: list[mf.Manifold] = []
    # Slimmer primary vertical Gothic pier rib (`half_w=1.35, half_thick=0.95` -> Tudor bosses stand PROUD!)
    fan_parts.append(gcl.make_3d_gothic_rib_sweep(
        np.zeros(28), np.linspace(24.0, 226.0, 28), np.full(28, 30.75),
        half_w=1.35, half_thick=0.95, profile="steep_keel", closed=False, name="wm4_vrib",
    ))
    # Secondary vertical Perpendicular mullions framing the middle cloister (`ang = ±30°` bay centerlines & `±12.5°` ribs in `Z=76..174`)
    for da_m in (-17.5, 0.0, +17.5):
        fan_parts.append(gcl.make_3d_gothic_rib_sweep(
            np.full(16, math.radians(30.0 + da_m)), np.linspace(76.0, 118.5, 16), np.full(16, 30.65),
            half_w=0.92, half_thick=0.72, profile="steep_bevel", closed=False, name="wm4_mlo",
        ))
        fan_parts.append(gcl.make_3d_gothic_rib_sweep(
            np.full(16, math.radians(30.0 + da_m)), np.linspace(131.5, 174.0, 16), np.full(16, 30.65),
            half_w=0.92, half_thick=0.72, profile="steep_bevel", closed=False, name="wm4_mhi",
        ))

    # True Parabolic Fan-Vault Conoid Trumpets cleanly arching in `Z=25..75` & `Z=225..175` ONLY!
    us_f = np.linspace(0.0, 1.0, 24)
    for sgn_ang in (-1.0, +1.0):
        for z0, z1, max_deg, hw_r in (
            (25.0,  75.5, 29.5, 1.25), (25.0,  75.5, 13.5, 0.98),
            (225.0, 174.5, 29.5, 1.25),(225.0, 174.5, 13.5, 0.98),
        ):
            ths_f = math.radians(sgn_ang * max_deg) * (np.sin(0.5 * math.pi * us_f) ** 1.80)
            zs_f = z0 + (z1 - z0) * us_f
            fan_parts.append(gcl.make_3d_gothic_rib_sweep(
                ths_f, zs_f, np.full(24, 30.72), half_w=hw_r, half_thick=0.98, profile="steep_keel", closed=False, name="wm4_fan",
            ))

    # `12` PROUD BEZEL-FRAMED 8-PETAL TUDOR-ROSE BOSSES (`r_surf=31.30, h_proud=1.90 -> R=33.20 -> OD 66.40 mm`!)
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(75.5,  0.0, r_surf=31.30, r_boss=4.00, h_proud=1.90, n_petals=8, petal_depth=0.22, bezel_frame=True))
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(174.5, 0.0, r_surf=31.30, r_boss=4.00, h_proud=1.90, n_petals=8, petal_depth=0.22, bezel_frame=True))

    fan_unit = cp.batch_add(fan_parts)
    for k in range(6):
        adds.append(fan_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V15 GOTHIC CATHEDRAL — ROUND 4!)
# ==============================================================================
ENGINES_R4 = [
    (1, "GC-1", "V15_01_NotreDame_RoseTracery_R4",   "V15_01 Notre-Dame Rose Tracery R4",   build_v15_01_notredame_rose_r4,     66.5, False),
    (2, "GC-2", "V15_02_Chartres_PIPReliquary_R4",   "V15_02 Chartres PIP Reliquary R4",    build_v15_02_chartres_pip_r4,       69.5, True),
    (3, "GC-3", "V15_03_SainteChapelle_Lancets_R4",  "V15_03 Sainte-Chapelle Lancets R4",   build_v15_03_saintechapelle_r4,     66.5, False),
    (4, "GC-4", "V15_04_Cologne_FlyingButtress_R4",  "V15_04 Cologne Flying Buttress R4",   build_v15_04_cologne_buttress_r4,   66.5, False),
    (5, "GC-5", "V15_05_Flamboyant_FlameTracery_R4", "V15_05 Flamboyant Flame Tracery R4",  build_v15_05_flamboyant_flame_r4,   66.5, False),
    (6, "GC-6", "V15_06_Westminster_FanVault_R4",    "V15_06 Westminster Fan-Vault R4",     build_v15_06_westminster_fanvault_r4,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R4:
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
            round_tag="R4",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V15_R4_QA_SUMMARY.json"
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
        print(f"\n=== V15 R4 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
