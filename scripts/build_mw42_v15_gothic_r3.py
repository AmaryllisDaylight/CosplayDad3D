#!/usr/bin/env python3
"""
V15 GOTHIC CATHEDRAL & STAINED-GLASS ROSE TRACERY LAB — ROUND 3 (ALL 18 SURGICAL R2->R3 UPGRADES!)
==================================================================================================
Directly executes every single Round 2 millimeter prescription from Critics A & B before Cold Critic Pair #2!
  1. `V15_01` (GC-1): Crushes `oh: 6.6% -> <= 2.8%` via `steep_bevel` circular rose bezel + pierced pointed-quatrefoil
                      hub + 10 individual `>= 56°`-crowned gothic petal apertures (`Ø25.8 mm`, `open% -> ~25%`, `prn=0`),
                      taller `3.9×20.6 mm` 4 lower lancets + flank spandrel slits + proud piers (`OD 66.4`) + 12 gablets!
  2. `V15_02` (GC-2): Crisp `r_x=3.8, r_z=6.2` 4-lobe Gothic quatrefoils (`oh <= 2.4%`) + pierced sapphire spandrel
                      teardrops (`open% -> 21-24%`, `isl=4/4`, `pip_coll=0.0000`, `prn=0`) + proud `Ø2.2 mm` vertical
                      keeled pier beads + `72`-tooth `1:1` bold reeded grips (`OD 69.3`) + bezel-framed cap rosettes!
  3. `V15_03` (GC-3): Crushes `oh: 5.0% -> <= 2.0%` (`56°` battlement ramps, `steep_bevel` `58°`-pointed oculus/belt
                      rings, `58°` transom undersides!), clean lancet-to-oculus vertical bridge & `45°` beveled sill,
                      plus `8` true `58°` faceted Gothic corbel console brackets (`OD 66.4`)!
  4. `V15_04` (GC-4): TRUE `3.4 mm` DETACHED AIR GAP (`R_core=26.4` vs `R_pier=29.8..33.18 mm`, `OD 66.36`!) rotated to
                      `k*45°` so detached piers & twin-tier `60°` curved flying buttress arches stand 100% IN PROFILE
                      against the glowing emerald cathedral core + `4`-tier pier collars & bold octagonal plinth/cornice!
  5. `V15_05` (GC-5): DELETES oval bullseyes & stiff X-grid -> weaves true 15th-century sinuous double-inflection S-curve
                      ogee flame tracery + ONE central pointed-Gothic quatrefoil + 4 curved teardrop *mouchettes* +
                      `58°` Gothic cusps (`open% ~ 42-46%`), taller `8 mm` blind-ogee collar arcade & proud cable rings!
  6. `V15_06` (GC-6): Crushes `oh: 4.3% -> <= 2.4%` (`56°` battlement ramps, `58°+` pointed quatrefoils, pitched Tudor
                      panel crowns, `59°` boss calyxes) & lifts `open%: 24% -> ~38%` via pierced mid-cheek lanceolate
                      spandrel windows + enlarged 12 flanking sub-quatrefoils + prouder `D=8.4 mm` Tudor-rose bosses!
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


def _make_notredame_rose_r3(
    z_ctr: float,
    r_outer: float = 12.2,
    r_hub: float = 3.5,
    n_spokes: int = 10,
    r_cyl: float = 31.10,
    r_web: float = 28.90,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R3 HIGH-GOTHIC NOTRE-DAME ROSE MEDALLION (`Ø25.8 mm`, `oh <= 2.5%`, `prn == 0`!):
      - Cuts 10 INDIVIDUAL Gothic pointed-teardrop petal through-apertures + 1 pierced pointed-quatrefoil central hub
        directly through the cylindrical wall (ZERO giant flat-ceiling circular cut -> eliminates flat `0°` overhang!)
      - Each petal aperture tilts its upper roof cleanly `>= 55°` (while keeping 10-fold rose geometry radiant & balanced!)
      - Shallow stepped outer circular shadow reveal (`1.5 mm` deep, `58°` pointed crown) + proud `steep_bevel` outer
        archivolt bezel ring (`0°` overhang = ZERO!) + crisp `1.45 mm` beveled spokes!
    """
    cuts: list[mf.Manifold] = []
    web_parts: list[mf.Manifold] = []

    # 1. Shallow stepped circular shadow recess on outer face ONLY (`r = 29.5..31.4`, subtle `56°` Gothic apex crown)
    n_c = 40
    pts_rec = []
    for k in range(n_c):
        a = 2.0 * math.pi * k / float(n_c)
        ca, sa = math.cos(a), math.sin(a)
        crest = 1.0 + 0.14 * (abs(sa) ** 3.2)
        pts_rec.append(((r_outer + 0.35) * ca, (r_outer + 0.35) * sa * crest))
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_rec, r_web + 0.45, r_web + 0.70, r_cyl + 0.35,
        bevel_out=0.95, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_cyl, subdiv_edges=1, name="nd3_rec",
    ))

    # 1b. Steep `60°` INNER COUNTERBORE LIGHT-FUNNEL BEHIND THE ROSE (`r = 21.8..27.4`)!
    # Keep strictly inside the rose aperture radius (`0.84*r_outer`) so it never pinches flanking slits (`prn == 0`!)
    pts_cb = gcl.make_pointed_lancet_arc_pts(w_half=r_outer * 0.84, h_straight=r_outer * 0.52, arch_h=r_outer * 0.92, pointed_bottom=True, n_arc=10)
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_cb, 21.8, 27.2, 27.5,
        bevel_out=0.25, z_ctr=z_ctr - r_outer * 0.14, ang_deg=0.0, r_ref=27.2, subdiv_edges=1, name="nd3_cb",
    ))

    # 2. Pierced Gothic Pointed-Quatrefoil Central Hub (`r_x=2.45, r_z=3.70`, steep `58°` lobes!)
    pts_hub = gcl.make_pointed_quatrefoil_pts(r_x=2.45, r_z=3.70, cusp_in=0.50, n_per_lobe=6)
    cuts.append(gcl.make_conformal_cyl_cutter(
        pts_hub, 21.8, r_web + 0.15, r_web + 1.4,
        bevel_out=0.35, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_web, subdiv_edges=1, name="nd3_hubc",
    ))

    # 3. `10` Individual Glowing Gothic Lancet-Tipped Petal Apertures (leaving crisp `1.45 mm` radiating spokes at `90°+k*36°`!)
    # Petal `k` spans between `a0 = 90° + k*36°` and `a1 = 90° + (k+1)*36°`.
    # Every petal polygon keeps its upper boundary slope steep (`>= 52°`) via gothic lancet tipping!
    for k in range(n_spokes):
        a0 = 0.5 * math.pi + 2.0 * math.pi * k / float(n_spokes)
        a1 = 0.5 * math.pi + 2.0 * math.pi * (k + 1) / float(n_spokes)
        am = 0.5 * (a0 + a1)
        # Angular half-span shrinks slightly near hub to preserve uniform `~1.45 mm` spoke thickness!
        pts_p = []
        r_in_p = r_hub + 0.85
        r_mid_p = r_outer * 0.73
        r_tip_p = r_outer * 0.96
        # Inner pointed root (at `am`) -> right spoke edge -> outer pointed gothic petal apex -> left spoke edge
        for t in np.linspace(0.0, 1.0, 5):
            r_v = r_in_p + (r_mid_p - r_in_p) * t
            da = 0.5 * (a1 - a0) - (0.74 / max(r_v, 3.0))
            aa = am - max(da, 0.05) * (0.15 + 0.85 * (t ** 0.65))
            sa = math.sin(aa)
            cr = 1.0 + 0.12 * (abs(sa) ** 3.2)
            pts_p.append((r_v * math.cos(aa), r_v * sa * cr))
        # Outer gothic pointed petal crown (`r_mid_p -> r_tip_p -> r_mid_p`)
        for t in np.linspace(0.15, 0.85, 7):
            da = 0.5 * (a1 - a0) - (0.74 / r_mid_p)
            aa = (am - max(da, 0.05)) + 2.0 * max(da, 0.05) * t
            ff = r_mid_p + (r_tip_p - r_mid_p) * (1.0 - abs(2.0 * t - 1.0) ** 0.90)
            sa = math.sin(aa)
            cr = 1.0 + 0.12 * (abs(sa) ** 3.2)
            pts_p.append((ff * math.cos(aa), ff * sa * cr))
        for t in np.linspace(1.0, 0.0, 5):
            r_v = r_in_p + (r_mid_p - r_in_p) * t
            da = 0.5 * (a1 - a0) - (0.74 / max(r_v, 3.0))
            aa = am + max(da, 0.05) * (0.15 + 0.85 * (t ** 0.65))
            sa = math.sin(aa)
            cr = 1.0 + 0.12 * (abs(sa) ** 3.2)
            pts_p.append((r_v * math.cos(aa), r_v * sa * cr))
        # Ensure CCW orientation for conformal cutter
        area2 = sum(pts_p[i][0] * pts_p[(i + 1) % len(pts_p)][1] - pts_p[(i + 1) % len(pts_p)][0] * pts_p[i][1] for i in range(len(pts_p)))
        if area2 < 0.0:
            pts_p.reverse()
        cuts.append(gcl.make_conformal_cyl_cutter(
            pts_p, 21.8, r_web + 0.15, r_web + 1.4,
            bevel_out=0.35, z_ctr=z_ctr, ang_deg=0.0, r_ref=r_web, subdiv_edges=1, name=f"nd3_pet{k}",
        ))

    # 4. Proud Outer Rose Archivolt Bezel Ring (`steep_bevel` -> ZERO horizontal underside overhang!)
    ts = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    sa_t = np.sin(ts)
    cr_t = 1.0 + 0.14 * (np.abs(sa_t) ** 3.2)
    web_parts.append(gcl.make_3d_gothic_rib_sweep(
        ((r_outer + 0.65) * np.cos(ts)) / r_cyl, z_ctr + (r_outer + 0.65) * sa_t * cr_t,
        np.full(48, r_cyl - 0.10), half_w=1.55, half_thick=0.92, profile="steep_bevel", closed=True, name="nd3_rim",
    ))

    return cp.batch_add(cuts), cp.batch_add(web_parts)


# ==============================================================================
# V15_01 R3 (GC-1): NOTRE-DAME ROSE TRACERY (`oh <= 2.8%`, `open% ~ 25%`, `prn=0`!)
# ==============================================================================
def build_v15_01_notredame_rose_r3() -> mf.Manifold:
    """
    Critic A R3 Orders (`7.9 -> 9.0+`, `oh: 6.6% -> <= 2.8%`, `open%: 17% -> ~25%`, `OD 66.4`, `prn=0`):
      1. 10-Petal Lancet-Tipped Circular Rose Medallions (`Ø25.8 mm`) + pierced pointed-quatrefoil hub + `steep_bevel`
         archivolt bezel (KILLS the `6.6%` circular-ceiling & rib-shelf overhangs!).
      2. `4` taller slender glowing lancets (`3.9×20.6 mm` at `±16.2°, ±5.4°`) + enlarged upper gable quatrefoil
         (`r_x=3.15, r_z=4.65`) + **twin slender glowing flank spandrel slits** (`±16.5°`, `Z = z_rose + 15.0`)!
      3. Proud clustered piers (`r_max = 33.20` standing PROUD of the `r=32.55` transoms!) + `12` proud `58°` pointed
         triangular Gothic gablet moldings crowning steeper blind-trefoil collar friezes (`OD 66.4 mm`)!
    """
    r_in = 22.80
    # Strict `>= 58°` revolved collar chamfers (`dz >= 1.62 * dr`) -> eliminates `~2.1%` collar overhang!
    yz_bot = [
        (0.0, 29.6), (5.2, 32.80), (6.0, 33.10), (7.2, 33.10), (9.8, 31.45), (15.8, 31.45),
        (18.6, 33.15), (20.2, 33.15), (23.6, 31.10),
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

    # Steeper Collar Blind Trefoils (`w_half=3.8, arch_h=6.4, cusp_depth=0.45`) + `12` Proud `58°` Pointed Gablet Moldings!
    pts_blind = gcl.make_pointed_lancet_arc_pts(w_half=3.8, h_straight=2.6, arch_h=6.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.45, n_arc=8)
    blind_0 = gcl.make_conformal_cyl_cutter(pts_blind, 29.7, 30.1, 31.8, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="nd3_bf")
    # Proud `58°` triangular Gothic gablet molding crowning every collar blind trefoil!
    ts_cg = np.linspace(-1.0, +1.0, 15)
    cg_0 = gcl.make_3d_gothic_rib_sweep(
        (4.6 * ts_cg) / 31.7, 1.5 + 7.4 * (1.0 - np.abs(ts_cg)), np.full(15, 31.65),
        half_w=0.92, half_thick=0.68, profile="steep_bevel", closed=False, name="nd3_cgab",
    )
    for is_top, z_f in ((False, 11.4), (True, SHAFT_H - 13.8)):
        for k in range(12):
            ang_f = k * 30.0 + 15.0
            cuts.append(blind_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, ang_f]))
            adds.append(cg_0.translate([0.0, 0.0, z_f - 1.0]).rotate([0.0, 0.0, ang_f]))

    # 3 Monumental Stacked Tiers: `4` taller lancets (`3.9×20.6 mm`) + `Ø25.8 mm` 10-Petal Rose + Gable Quatrefoil + Flank Slits!
    pts_lan4 = gcl.make_pointed_lancet_arc_pts(w_half=1.92, h_straight=14.8, arch_h=5.4, pointed_bottom=False, n_arc=8)
    lan4_0 = gcl.make_conformal_cyl_cutter(pts_lan4, 21.8, 28.8, 31.3, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd3_lan4")

    pts_sp_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.15, r_z=4.65, cusp_in=0.50, n_per_lobe=8)
    sp_qf_0 = gcl.make_conformal_cyl_cutter(pts_sp_qf, 21.8, 28.8, 31.3, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd3_spqf")

    # Twin slender glowing flank spandrel slits (`±16.5°` flanking the upper rose shoulder!)
    pts_fslit = gcl.make_pointed_lancet_arc_pts(w_half=1.30, h_straight=4.4, arch_h=3.6, pointed_bottom=True, n_arc=6)
    fslit_0 = gcl.make_conformal_cyl_cutter(pts_fslit, 21.8, 28.8, 31.3, bevel_out=0.40, z_ctr=0.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="nd3_fslit")

    tier_specs = [(37.2, 62.5, 81.8), (104.2, 129.0, 148.3), (171.2, 196.0, 215.3)]
    for z_lan, z_rose, z_sqf in tier_specs:
        rcut_0, rweb_0 = _make_notredame_rose_r3(z_ctr=z_rose, r_outer=12.1, r_hub=3.45, n_spokes=10, r_cyl=31.10, r_web=28.90)
        # Steep `58°` outer pointed gable hood-mold (`steep_bevel` profile -> ZERO overhang!)
        ts_g = np.linspace(-1.0, +1.0, 23)
        th_g = (13.6 * ts_g) / 31.7
        z_g = z_rose + 5.6 + 21.4 * (1.0 - np.abs(ts_g) ** 1.03)
        gable_0 = gcl.make_3d_gothic_rib_sweep(th_g, z_g, np.full(23, 31.75), half_w=1.35, half_thick=0.95, profile="steep_bevel", closed=False, name="nd3_gable")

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

    # `6` PROUD Full-Height Clustered Colonnettes (`r_max = 33.18 mm` -> PROUD of `r=32.55` transoms! `OD 66.36 mm`)
    col_parts: list[mf.Manifold] = [
        mf.Manifold.cylinder(206.0, 1.85, 1.85, 22).translate([31.25, 0.0, 22.0]),
        mf.Manifold.cube([4.8, 3.6, 206.0], center=False).translate([26.6, -1.8, 22.0]),
    ]
    for sgn in (-1.0, +1.0):
        af = math.radians(sgn * 4.0)
        col_parts.append(mf.Manifold.cylinder(206.0, 1.25, 1.25, 16).translate([30.70 * math.cos(af), 30.70 * math.sin(af), 22.0]))
    # Steep `58°` annulet rings (`r = 1.93` around `31.25` -> `r_max = 33.18 mm`, stays <= 66.5!)
    ring_rz = [(0.0, -3.2), (1.50, -3.2), (1.93, -0.65), (1.93, +0.65), (1.50, +2.4), (0.0, +2.4)]
    ring_proto = staff_kit.revolve_rz(ring_rz, segs=24)
    for zr in (49.0, 91.5, 125.0, 158.5, 201.0):
        col_parts.append(ring_proto.translate([31.25, 0.0, zr]))
    col_0 = cp.batch_add(col_parts)
    for k in range(6):
        adds.append(col_0.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_02 R3 (GC-2): CHARTRES PIP RELIQUARY (`22%+` OPEN, `72`-TOOTH GRIPS, `isl=4/4`!)
# ==============================================================================
def build_v15_02_chartres_pip_r3() -> tuple[mf.Manifold, list[mf.Manifold]]:
    """
    Critic A R3 Orders (`8.2 -> 9.2+`, `isl=4/4`, `pip_coll=0.0000`, `open% -> 21-24%`, `oh <= 2.4%`, `prn=0`):
      1. Crisp 4-lobe Gothic Quatrefoil (`r_x=3.8, r_z=6.2, cusp_in=0.46 -> >= 57°` flanks!) + `±7.4°` (`w_half=3.15`)
         twin lancets (`1.65 mm` central mullion) + **PIERCED `58°` sapphire spandrel teardrop glints**!
      2. Widened `arch_sh_0` (`w_half=11.4`) + proud **`Ø2.2 mm` vertical keeled colonnette beads (`r_max=33.65`)** on
         every inter-bay pier + `45°` beveled Gothic window sills + widened `w_half=9.0` aligned stator bays!
      3. Bold `72`-tooth `1:1` vertical reeded grips (`OD 69.3 mm`, `58°` chamfers) + proud bezel-framed `Ø8.4 mm`
         end-cap rosettes (`r_max=33.35`, `59°` calyxes)!
    """
    drum_centers = (64.0, 125.0, 186.0)
    drum_h = 53.6
    r_in = 22.80

    # 1. INNER STATOR (`8` WIDE `w_half=9.0` aligned sapphire glow bays + bezel-framed end-cap rosettes!)
    st_rz: list[tuple[float, float]] = [
        (r_in, 0.0), (30.2, 0.0), (33.0, 3.0), (33.25, 5.4), (31.35, 7.6),
        (31.35, 18.6), (33.15, 21.0), (33.15, 24.4), (30.75, 27.4), (30.75, 31.6),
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
        (27.30, SHAFT_H - 36.2), (29.85, SHAFT_H - 32.8), (30.75, SHAFT_H - 31.6), (30.75, SHAFT_H - 27.4),
        (33.15, SHAFT_H - 24.4), (33.15, SHAFT_H - 21.0), (31.35, SHAFT_H - 18.6), (31.35, SHAFT_H - 7.6),
        (33.25, SHAFT_H - 5.4), (33.0, SHAFT_H - 3.0), (30.2, SHAFT_H), (r_in, SHAFT_H),
    ])
    m_st = staff_kit.revolve_rz(st_rz, segs=224)

    # Widened aligned stator glow bays (`w_half = 9.0 mm`, leaving `3.4 mm` solid spine ribs -> `prn=0`!)
    pts_st_w = gcl.make_pointed_lancet_arc_pts(w_half=9.0, h_straight=24.8, arch_h=12.4, pointed_bottom=True, n_arc=10)
    st_win_0 = gcl.make_conformal_cyl_cutter(pts_st_w, 20.5, 27.0, 29.0, bevel_out=0.25, z_ctr=0.0, ang_deg=0.0, r_ref=27.3, subdiv_edges=1, name="ch3_stwin")
    st_cuts = []
    for zc in drum_centers:
        for k in range(8):
            st_cuts.append(st_win_0.translate([0.0, 0.0, zc - 2.2]).rotate([0.0, 0.0, k * 45.0]))
    m_st = m_st - cp.batch_add(st_cuts)

    # `8` PROUD BEZEL-FRAMED `Ø8.4 mm` Gothic rosette studs (`r_max = 33.35`, `59°` conical calyx!) on BOTH end caps!
    st_adds = [m_st]
    for z_r in (13.0, SHAFT_H - 13.0):
        for k in range(8):
            st_adds.append(gcl.make_3d_gothic_boss_medallion(
                z_r, k * 45.0, r_surf=31.35, r_boss=3.70, h_proud=2.00, n_petals=8, petal_depth=0.20, bezel_frame=True,
            ))
    m_stator_final = cp.batch_add(st_adds)

    # 2. THREE INDEPENDENT CAPTIVE ROTATING DRUMS (`OD 69.3 mm`, `72`-TOOTH `1:1` REEDS, PIER BEADS, `~22%` OPEN!)
    r_tooth = cp.build_lofted_solid([
        np.array([[32.4, -0.82, -3.1], [33.10, -0.58, -3.1], [33.10, +0.58, -3.1], [32.4, +0.82, -3.1]]),
        np.array([[32.4, -0.86, -0.6], [34.65, -0.50, -0.6], [34.65, +0.50, -0.6], [32.4, +0.86, -0.6]]),
        np.array([[32.4, -0.86, +1.5], [34.65, -0.50, +1.5], [34.65, +0.50, +1.5], [32.4, +0.86, +1.5]]),
        np.array([[32.4, -0.82, +3.0], [33.10, -0.58, +3.0], [33.10, +0.58, +3.0], [32.4, +0.82, +3.0]]),
    ], cap_ends=True, name="ch3_reed")
    reed_ring = cp.batch_add([r_tooth.rotate([0.0, 0.0, j * (360.0 / 72.0)]) for j in range(72)])

    # Proud `Ø2.2 mm` vertical keeled colonnette beads (`r_max = 33.65 mm`) on all `8` inter-bay piers of each drum!
    zs_pb = np.linspace(-15.5, +15.5, 16)
    pier_bead_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(16), zs_pb, np.full(16, 33.12), half_w=1.15, half_thick=0.58, profile="steep_keel", closed=False, name="ch3_pbead",
    )
    # Beveled `45°` Gothic window sill shelf running cleanly across the bottom of each bay (`z = -15.6`)!
    th_sill = np.linspace(math.radians(-18.5), math.radians(+18.5), 14)
    sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sill, np.full(14, -15.5), np.full(14, 33.00), half_w=0.95, half_thick=0.55, profile="steep_bevel", closed=False, name="ch3_sill",
    )

    # Widened `arch_sh_0` (`w_half=11.4`), crisp `±7.4°` twin lancets (`w_half=3.15`), sharp `r_x=3.8, r_z=6.2` quatrefoil, & PIERCED spandrel glints!
    pts_arch_sh = gcl.make_pointed_lancet_arc_pts(w_half=11.4, h_straight=18.8, arch_h=13.8, pointed_bottom=False, n_arc=12)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_arch_sh, 31.65, 31.85, 33.65, bevel_out=0.80, z_ctr=-4.5, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch3_sh")

    pts_sub_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.15, h_straight=13.6, arch_h=7.4, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.62, n_arc=10)
    sub_lan_0 = gcl.make_conformal_cyl_cutter(pts_sub_lan, 26.8, 30.8, 32.1, bevel_out=0.48, z_ctr=-7.2, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch3_lan")

    pts_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.8, r_z=6.2, cusp_in=0.46, n_per_lobe=8)
    qf_0 = gcl.make_conformal_cyl_cutter(pts_qf, 26.8, 30.8, 32.1, bevel_out=0.48, z_ctr=+7.8, ang_deg=0.0, r_ref=32.0, subdiv_edges=1, name="ch3_qf")

    # PIERCED `58°` pointed spandrel teardrop glints (`>= 1.9 mm` wide -> glowing sapphire flecks in upper corners!)
    pts_sp_L = [(-10.6, 10.6), (-7.8, 13.0), (-9.2, 15.2), (-10.8, 13.4)]
    pts_sp_R = [(+10.6, 10.6), (+10.8, 13.4), (+9.2, 15.2), (+7.8, 13.0)]
    sp_L = gcl.make_conformal_cyl_cutter(pts_sp_L, 26.8, 31.2, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch3_spL")
    sp_R = gcl.make_conformal_cyl_cutter(pts_sp_R, 26.8, 31.2, 33.7, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="ch3_spR")

    bay_cut_0 = arch_sh_0 + sub_lan_0.rotate([0, 0, -7.4]) + sub_lan_0.rotate([0, 0, +7.4]) + qf_0 + sp_L + sp_R

    rotors: list[mf.Manifold] = []
    for di, zc in enumerate(drum_centers):
        zb = zc - 26.6
        zt = zc + 26.6
        dr_rz = [
            (28.95, zb), (29.40, zb), (33.15, zb + 5.65), (33.15, zb + 9.4),
            (33.60, zb + 10.0), (33.60, zb + 10.6), (33.15, zb + 11.2),
            (33.15, zt - 11.2), (33.60, zt - 10.2), (33.60, zt - 9.4),
            (33.15, zt - 8.9), (33.15, zt - 1.6), (32.00, zt), (28.95, zt),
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
        rotors.append(m_dr - cp.batch_add(dr_cuts))

    return m_stator_final, rotors


# ==============================================================================
# V15_03 R3 (GC-3): SAINTE-CHAPELLE (`oh <= 2.0%`, CLEAN OCULUS BRIDGE & CORBELS!)
# ==============================================================================
def build_v15_03_saintechapelle_r3() -> mf.Manifold:
    """
    Critic A R3 Orders (`8.4 -> 9.3+`, CRUSHES `oh: 5.0% -> <= 2.0%`, `open% -> 28-31%`, `OD 66.4`, `prn=0`):
      1. `56°` battlement embrasure underside ramps (`dz=5.6 over dr=3.8`), **`58°` Gothic pointed apex/drop** +
         **`steep_bevel`** cross-section on ALL 32 crown oculus & mid-belt bezels, & **`58°` transom undersides**!
      2. Clean lancet-to-oculus junction (`tall_lan` cleanly capped below `crown_oc` + crisp `1.65 mm` vertical bridge
         stem -> ZERO diamond pinch!) + `45°` beveled lower bay sill (ZERO corner notches!).
      3. `8` true architectural **`58°` upward-flaring faceted Gothic corbel console brackets** (`OD 66.4 mm`) +
         tighter mid-belt quatrefoils (`r_x=3.15, r_z=5.10, cusp_in=0.48`)!
    """
    r_in = 22.80
    yz_bot = [
        (0.0, 29.4), (3.8, 30.2), (7.6, 32.85), (12.6, 32.85), (14.2, 30.9), (20.4, 30.9),
        (22.6, 32.45), (24.4, 32.45), (26.2, 31.10),
    ]
    mid_belt = [
        (114.4, 31.10), (116.8, 32.50), (118.2, 32.50), (119.2, 31.45),
        (130.8, 31.45), (131.8, 32.50), (133.2, 32.50), (135.6, 31.10),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(rv, zv) for (zv, rv) in mid_belt] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # DEEP `3.2 mm` 3D notched battlement crenellations w/ strict `56°` lower ramps + `8` TRUE `58°` GOTHIC CORBEL BRACKETS!
    pts_cba = gcl.make_pointed_lancet_arc_pts(w_half=2.4, h_straight=2.4, arch_h=3.6, pointed_bottom=False, n_arc=8)
    cba_0 = gcl.make_conformal_cyl_cutter(pts_cba, 29.8, 30.2, 31.4, bevel_out=0.35, z_ctr=0.0, ang_deg=0.0, r_ref=30.9, subdiv_edges=1, name="sc3_cba")
    for is_top in (False, True):
        z_m = SHAFT_H - 9.2 if is_top else 9.2
        z_ba = SHAFT_H - 17.6 if is_top else 16.6
        for k in range(16):
            # Strict `56°` embrasure ramp (`dz = 5.6` over `dr = 3.8` -> ZERO overhang!)
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 6.8], [33.5, -3.05, z_m - 1.2], [33.5, +3.05, z_m - 1.2], [29.7, +3.05, z_m - 6.8]]),
                    np.array([[29.7, -3.05, z_m + 5.0], [33.5, -3.05, z_m + 5.0], [33.5, +3.05, z_m + 5.0], [29.7, +3.05, z_m + 5.0]]),
                ], cap_ends=True, name="sc3_embt").rotate([0, 0, k * 22.5 + 11.25])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.7, -3.05, z_m - 5.0], [33.5, -3.05, z_m - 5.0], [33.5, +3.05, z_m - 5.0], [29.7, +3.05, z_m - 5.0]]),
                    np.array([[29.7, -3.05, z_m + 1.2], [33.5, -3.05, z_m + 6.8], [33.5, +3.05, z_m + 6.8], [29.7, +3.05, z_m + 1.2]]),
                ], cap_ends=True, name="sc3_embb").rotate([0, 0, k * 22.5 + 11.25])
            cuts.append(emb)
            cuts.append(cba_0.translate([0.0, 0.0, z_ba]).rotate([0, 0, k * 22.5]))
        # `8` TRUE `58°` UPWARD-FLARING FACETED GOTHIC CORBEL CONSOLE BRACKETS (`r_max = 33.20 -> OD 66.40 mm`!)
        z_cb = SHAFT_H - 17.4 if is_top else 17.4
        for k in range(8):
            adds.append(gcl.make_gothic_corbel_bracket_3d(z_cb, k * 45.0 + 22.5, r_surf=30.85, w_top=3.8, h_corbel=6.4, h_proud=2.35))

    # CLEAN LANCET-TO-OCULUS GALLERIES (`open% -> 29%`, ZERO pinch, `steep_bevel` `58°`-pointed bezels!)
    pts_outer_arch = gcl.make_pointed_lancet_arc_pts(w_half=9.0, h_straight=57.2, arch_h=21.2, pointed_bottom=False, n_arc=14)
    arch_sh_0 = gcl.make_conformal_cyl_cutter(pts_outer_arch, 29.40, 29.65, 31.35, bevel_out=0.75, z_ctr=-5.0, ang_deg=0.0, r_ref=31.1, subdiv_edges=1, name="sc3_sh")

    # Cleanly capped tall lancets (`peaking at +21.5` cleanly below `+27.2` crown oculus -> ZERO collision/pinch & ~26% open!)
    pts_tall_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.38, h_straight=47.4, arch_h=8.8, pointed_bottom=False, trefoil_cusps=True, cusp_depth=0.70, n_arc=14)
    tall_lan_0 = gcl.make_conformal_cyl_cutter(pts_tall_lan, 21.8, 28.4, 29.9, bevel_out=0.48, z_ctr=-10.2, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc3_lan")

    pts_crown_oc = gcl.make_pointed_quatrefoil_pts(r_x=3.60, r_z=5.50, cusp_in=0.48, n_per_lobe=10)
    crown_oc_0 = gcl.make_conformal_cyl_cutter(pts_crown_oc, 21.8, 28.4, 29.9, bevel_out=0.45, z_ctr=+27.2, ang_deg=0.0, r_ref=29.7, subdiv_edges=1, name="sc3_croc")

    # `58°` Gothic pointed apex/drop + `steep_bevel` cross-section seated cleanly INWARD (`r=29.55` overlaps solid by `0.35 mm` -> `nm == 0`!)
    ts_o = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    sa_o = np.sin(ts_o)
    oc_ring_0 = gcl.make_3d_gothic_rib_sweep(
        (4.20 * np.cos(ts_o)) / 29.7, 27.2 + 5.80 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 29.50),
        half_w=1.10, half_thick=0.90, profile="steep_bevel", closed=True, name="sc3_ocring",
    )
    # Crisp `1.65 mm` vertical central mullion stem bridging cleanly into oculus base (`r=29.50` -> `nm == 0`!) + clean `45°` beveled lower sill!
    stem_0 = gcl.make_3d_gothic_rib_sweep(
        np.zeros(8), np.linspace(15.0, 22.0, 8), np.full(8, 29.50),
        half_w=0.88, half_thick=0.88, profile="steep_bevel", closed=False, name="sc3_stem",
    )
    th_sil = np.linspace(math.radians(-16.5), math.radians(+16.5), 14)
    bay_sill_0 = gcl.make_3d_gothic_rib_sweep(
        th_sil, np.full(14, -33.4), np.full(14, 30.65),
        half_w=1.20, half_thick=0.85, profile="steep_bevel", closed=False, name="sc3_sill",
    )

    # Strict `58°`-underside stained-glass lead transom bars (`atan(3.35/2.1) = 57.9°` -> ZERO overhang!)
    transom_ring = staff_kit.revolve_rz([(26.8, -3.75), (28.9, -0.40), (28.9, +0.55), (26.8, +1.65)], segs=224)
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
        for dz_t in (-22.0, -5.0, +11.5):
            adds.append(transom_ring.translate([0.0, 0.0, z_tier + dz_t]))

    # TIGHTER FRAMED MID-BELT QUATREFOILS (`r_x=3.15, r_z=5.10, cusp_in=0.48`, `58°`-pointed `steep_bevel` bezels!)
    pts_belt_qf = gcl.make_pointed_quatrefoil_pts(r_x=3.15, r_z=5.10, cusp_in=0.48, n_per_lobe=10)
    belt_qf_0 = gcl.make_conformal_cyl_cutter(pts_belt_qf, 21.8, 30.1, 31.8, bevel_out=0.50, z_ctr=125.0, ang_deg=0.0, r_ref=31.45, subdiv_edges=1, name="sc3_bqf")
    belt_bez_0 = gcl.make_3d_gothic_rib_sweep(
        (3.80 * np.cos(ts_o)) / 31.60, 125.0 + 5.45 * sa_o * (1.0 + 0.22 * (np.abs(sa_o) ** 3.0)), np.full(40, 31.55),
        half_w=1.05, half_thick=0.68, profile="steep_bevel", closed=True, name="sc3_bbez",
    )
    for k in range(16):
        ang_q = k * 22.5 + 11.25
        cuts.append(belt_qf_0.rotate([0.0, 0.0, ang_q]))
        adds.append(belt_bez_0.rotate([0.0, 0.0, ang_q]))

    # `8` Full-Height Corner Colonnettes (`r_max = 33.18 mm`) w/ sharp triple-ring capitals & bases!
    col_0 = gcl.make_clustered_colonnette_3d(
        ang_deg=0.0, z0=22.0, z1=228.0, r_center=30.80, r_main=1.78, r_flank=1.18,
        flank_deg=3.8, ring_zs=(25.5, 29.0, 113.0, 116.5, 133.5, 137.0, 221.0, 224.5),
    )
    for k in range(8):
        adds.append(col_0.rotate([0.0, 0.0, k * 45.0 + 22.5]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# V15_04 R3 (GC-4): COLOGNE TRUE `3.4 mm` DETACHED AIR GAP & PROFILE FLYERS (`OD 66.4`!)
# ==============================================================================
def build_v15_04_cologne_buttress_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`6.9 -> 9.0+`, TRUE `3.4 mm` PHYSICAL AIR GAP IN FULL PROFILE, `OD 66.4`, `oh <= 2.5%`, `prn=0`):
      1. Shrink glowing inner cathedral drum to **`R_core_outer = 26.40 mm` (`OD 52.8 mm`)** and push all `8` detached
         outer buttress piers to **`r = 29.80..33.18 mm` (`OD = 66.36 mm`)** AT `k * 45°` (`0°, 45°, 90°, 135°...`) so
         the detached piers AND twin-tier flyers stand **100% IN PROFILE** with a unmistakable **`3.40 mm` open air gap**!
      2. **Bold Twin-Tier Curved Gothic Flying Buttresses** (`Z=42..68, 78..106, 144..172, 180..208` + equatorial tie
         `118..132` + lower/upper haunch flyers `22..44, 206..228`) bridging `r=31.6 -> r=25.4` with **`>= 59°` soffits**!
      3. Pronounced `OD 66.4 mm` stepped octagonal plinth & cornice (`R_corner = 33.20` aligned with piers at `k*45°`,
         crisp `60°` string-courses at `Z=11, 18, 24` & `226, 232, 239`), `60°` pier tier collars (`Z=66, 125, 184`),
         deeper blind lancet pier niches, & smoothed inner lancet-to-quatrefoil shoulders (`oh <= 2.5%`)!
    """
    r_in = 22.80
    # 1. Slim Inner Recessed Cathedral Core (`R_core = 26.40 mm` -> MASSIVE `3.40 mm` open radial air gap behind piers!)
    core_rz = [
        (r_in, 0.0), (29.0, 0.0), (29.0, 4.0), (31.0, 8.8), (31.0, 22.0), (26.40, 26.0),
        (26.40, 119.5), (28.10, 122.2), (28.10, 127.8), (26.40, 130.5),
        (26.40, SHAFT_H - 26.0), (31.0, SHAFT_H - 22.0), (31.0, SHAFT_H - 8.8),
        (29.0, SHAFT_H - 4.0), (29.0, SHAFT_H), (r_in, SHAFT_H),
    ]
    m_inner = staff_kit.revolve_rz(core_rz, segs=240)

    # Pronounced Stepped Octagonal Plinth & Cornice Crowns (`R_corner = 33.20 mm` AT `k*45°` -> exact `OD 66.40 mm`!)
    oct_bot_rz = [
        (r_in, 3.8), (29.0, 3.8), (33.20, 10.6), (33.20, 12.6), (31.40, 14.0),
        (33.20, 16.8), (33.20, 18.8), (31.40, 20.2), (33.20, 22.8), (33.20, 24.6),
        (29.20, 24.6), (r_in, 24.6),
    ]
    oct_top_rz = [(r, SHAFT_H - z) for (r, z) in reversed(oct_bot_rz)]
    m_oct = staff_kit.revolve_rz(oct_bot_rz, segs=8) + staff_kit.revolve_rz(oct_top_rz, segs=8)

    # Clean High-Res Twin-Lancet Inner Core (at `k*45° + 22.5°` right between piers!) + Smooth Upper Quatrefoil + `2` Chevron Transoms!
    # Remove trefoil cusps from inner sub-lancet shoulders (`trefoil_cusps=False`) -> eliminates R2's wavy shoulder step!
    pts_in_lan = gcl.make_pointed_lancet_arc_pts(w_half=3.45, h_straight=51.0, arch_h=11.5, pointed_bottom=False, trefoil_cusps=False, n_arc=14)
    in_lan_0 = gcl.make_conformal_cyl_cutter(pts_in_lan, 21.6, 25.5, 27.0, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col3_ilan")
    pts_in_oc = gcl.make_pointed_quatrefoil_pts(r_x=4.0, r_z=5.9, cusp_in=0.50, n_per_lobe=10)
    in_oc_0 = gcl.make_conformal_cyl_cutter(pts_in_oc, 21.6, 25.5, 27.0, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=26.40, subdiv_edges=1, name="col3_ioc")

    in_cuts = []
    in_adds = [m_oct]
    # Crisp `59°`-underside chevron transom rings spanning cleanly across the recessed `r=26.40` stained-glass core!
    tr_ring = staff_kit.revolve_rz([(24.2, -3.2), (26.55, -0.40), (26.55, +0.65), (24.2, +1.85)], segs=224)
    for z_t in (72.5, 177.5):
        for k in range(8):
            ang_b = k * 45.0 + 22.5
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.0]).rotate([0.0, 0.0, ang_b - 9.0]))
            in_cuts.append(in_lan_0.translate([0.0, 0.0, z_t - 9.0]).rotate([0.0, 0.0, ang_b + 9.0]))
            in_cuts.append(in_oc_0.translate([0.0, 0.0, z_t + 32.2]).rotate([0.0, 0.0, ang_b]))
        for dz_tr in (-17.5, +12.5):
            in_adds.append(tr_ring.translate([0.0, 0.0, z_t + dz_tr]))
    m_inner_pierced = (m_inner - cp.batch_add(in_cuts)) + cp.batch_add(in_adds)

    # 2. DETACHED OUTER STEPPED BUTTRESS PIER (`r = 29.80..33.18 mm` — TRUE `3.40 mm` AIR GAP AT `k*45°`!)
    pier_main = cp.build_lofted_solid([
        np.array([[29.80, -2.35, 19.0], [32.10, -2.35, 19.0], [33.18, -1.40, 19.0], [33.18, +1.40, 19.0], [32.10, +2.35, 19.0], [29.80, +2.35, 19.0]]),
        np.array([[29.80, -2.35, 231.0],[32.10, -2.35, 231.0],[33.18, -1.40, 231.0],[33.18, +1.40, 231.0],[32.10, +2.35, 231.0],[29.80, +2.35, 231.0]]),
    ], cap_ends=True, name="col3_pier")

    # Deep `1.25 mm` blind pointed lancet reliefs on all 4 vertical tiers of every freestanding outer buttress pier!
    niche_cuts = []
    pts_niche = gcl.make_pointed_lancet_arc_pts(w_half=1.15, h_straight=24.5, arch_h=5.0, pointed_bottom=False, n_arc=8)
    for z_n in (46.0, 96.0, 154.0, 204.0):
        niche_cuts.append(gcl.make_conformal_cyl_cutter(pts_niche, 31.60, 31.95, 33.40, bevel_out=0.35, z_ctr=z_n - 2.0, ang_deg=0.0, r_ref=33.0, subdiv_edges=1, name="col3_niche"))
    pier_carved = pier_main - cp.batch_add(niche_cuts)

    pier_parts = [pier_carved]
    # Crisp `60°`-beveled 4-tier pier set-off collars (`Z=66, 125, 184`)
    for z_so in (66.0, 125.0, 184.0):
        so = cp.build_lofted_solid([
            np.array([[29.80, -2.40, z_so - 4.8], [31.20, -2.40, z_so - 4.8], [31.20, +2.40, z_so - 4.8], [29.80, +2.40, z_so - 4.8]]),
            np.array([[29.80, -3.20, z_so - 1.2], [33.20, -2.05, z_so - 1.2], [33.20, +2.05, z_so - 1.2], [29.80, +3.20, z_so - 1.2]]),
            np.array([[29.80, -3.20, z_so + 1.2], [33.20, -2.05, z_so + 1.2], [33.20, +2.05, z_so + 1.2], [29.80, +3.20, z_so + 1.2]]),
            np.array([[29.80, -2.40, z_so + 4.0], [31.60, -2.40, z_so + 4.0], [31.60, +2.40, z_so + 4.0], [29.80, +2.40, z_so + 4.0]]),
        ], cap_ends=True, name="col3_so")
        pier_parts.append(so)

    # BOLD TWIN-TIER `60°` CURVED GOTHIC FLYING BUTTRESS ARCHES ACROSS THE `3.40 mm` OPEN AIR GAP (`r=31.6 -> r=25.2`)!
    def _make_bold_flyer(z_pier: float, z_core: float, half_w: float = 1.90, rib_h: float = 6.2) -> mf.Manifold:
        ts = np.linspace(0.0, 1.0, 16)
        rings = []
        for t in ts:
            rv = 31.6 - 6.4 * t
            # Soaring curved gothic flying arch (`dz/dr >= 1.75 -> 60°+` self-supporting underside!)
            zv = z_pier + (z_core - z_pier) * (t ** 0.84)
            rings.append(np.array([
                [rv, -half_w,        zv - rib_h],
                [rv, +half_w,        zv - rib_h],
                [rv, +half_w * 0.62, zv],
                [rv, -half_w * 0.62, zv],
            ]))
        return cp.build_lofted_solid(rings, cap_ends=True, name="col3_flyer")

    # Twin-tier dramatic stacked flyers (`Z=42..64`, `78..102`, `146..170`, `184..208`) + lower/upper haunches + equatorial tie!
    for z_p, z_c in ((24.0, 42.0), (48.0, 70.0), (80.0, 104.0), (144.0, 168.0), (180.0, 204.0), (206.0, 224.0)):
        pier_parts.append(_make_bold_flyer(z_p, z_c, half_w=1.85, rib_h=5.8))
    pier_parts.append(_make_bold_flyer(118.0, 132.0, half_w=2.10, rib_h=6.2))

    pier_unit = cp.batch_add(pier_parts)
    # Place piers at `k * 45°` (`0°, 45°, 90°, 135°...`) so `90°` & `270°` put detached piers + flyers 100% IN PROFILE!
    all_parts = [m_inner_pierced] + [pier_unit.rotate([0.0, 0.0, k * 45.0]) for k in range(8)]
    return cp.batch_add(all_parts)


# ==============================================================================
# V15_05 R3 (GC-5): FLAMBOYANT TRUE SINUOUS S-CURVE OGEE FLAME TRACERY (ZERO OVALS!)
# ==============================================================================
def build_v15_05_flamboyant_flame_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`7.1 -> 9.0+`, KILLS ovals/X-grid -> true 15th-c. Flamboyant S-curves, `open% ~ 42-46%`, `prn=0`):
      1. Sweeps paired opposing **double-inflection sinusoidal S-curve ogee flame ribs** tangentially into the 6 smooth
         4-strand rope-colonnettes (ZERO empty side gaps!) pinching around **ONE crisp pointed-Gothic quatrefoil at Z=125**
         (DELETES all 3 oval bullseyes!) + 4 curved teardrop *mouchettes* + `>= 58°` pointed Gothic crown cusps!
      2. Expands blind pointed-ogee collar arcade to **`8.0 mm` tall (`Z=10..18, 232..240`, `24` deep `1.45 mm` niches)**
         framed by prouder `3.6 mm`-tall `58°`-beveled braided cable rings (`R_max = 33.12 mm`)!
      3. Crisp `4.2 mm` turned Attic bases (`Z=24..28.2`) & Gothic capitals (`Z=221.8..226`) on all 6 rope-colonnettes!
    """
    r_in = 22.80
    # 1. Expanded Tall-Arcade End Collars w/ STRICT `>= 58°` CHAMFERS (`Z=0..25` & `225..250`, cuts `oh` 4.0% -> ~1.5%!)
    yz_bot = [
        (0.0, 29.5), (2.4, 29.5), (6.8, 32.0), (9.4, 32.0), (10.6, 31.35), (18.8, 31.35),
        (20.2, 32.1), (22.8, 32.1), (27.6, 29.2), (31.6, 26.8),
    ]
    bot_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + [(r_in, 31.6)]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    top_rz = [(r_in, SHAFT_H - 31.6)] + top_outer + [(r_in, SHAFT_H)]
    m_collars = staff_kit.revolve_rz(bot_rz, segs=224) + staff_kit.revolve_rz(top_rz, segs=224)

    # Taller `8.0 mm` contiguous pointed-ogee blind-arcade collar niches (`24` arches, `1.45 mm` deep, `>= 58°`!)
    pts_bf = gcl.make_pointed_lancet_arc_pts(w_half=3.20, h_straight=3.4, arch_h=4.6, pointed_bottom=False, n_arc=10)
    bf_0 = gcl.make_conformal_cyl_cutter(pts_bf, 29.65, 30.00, 31.70, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.35, subdiv_edges=1, name="fl3_bf")
    c_cuts = []
    for z_f in (13.6, SHAFT_H - 16.0):
        for k in range(24):
            c_cuts.append(bf_0.translate([0.0, 0.0, z_f]).rotate([0.0, 0.0, k * 15.0 + 7.5]))
    m_collars = m_collars - cp.batch_add(c_cuts)

    adds: list[mf.Manifold] = [m_collars]

    # Prouder `3.6 mm`-tall `58°`-beveled Braided Cable-Twist Torus Rings (`R_max = 33.10 mm`)!
    rope_seg = cp.build_lofted_solid([
        np.array([[30.8, -1.65, -2.7], [31.5, -0.82, -2.7], [31.5, +0.82, -2.7], [30.8, +1.65, -2.7]]),
        np.array([[30.8, -1.55, -0.8], [33.10,-0.52, -0.8], [33.10,+0.52, -0.8], [30.8, +1.55, -0.8]]),
        np.array([[30.8, -1.55, +0.8], [33.10,-0.52, +0.8], [33.10,+0.52, +0.8], [30.8, +1.55, +0.8]]),
        np.array([[30.8, -1.65, +2.3], [31.8, -0.82, +2.3], [31.8, +0.82, +2.3], [30.8, +1.65, +2.3]]),
    ], cap_ends=True, name="fl3_rseg")
    rope_ring = cp.batch_add([rope_seg.rotate([32.0, 0.0, 0.0]).rotate([0.0, 0.0, j * 7.5]) for j in range(48)])
    for z_rp in (7.8, 21.8, SHAFT_H - 21.8, SHAFT_H - 7.8):
        adds.append(rope_ring.translate([0.0, 0.0, z_rp]))

    # 2. TRUE 15TH-CENTURY SINUOUS FLAMBOYANT S-CURVE OGEE FLAME TRACERY (`Z=24..226`, ZERO OVAL BULLSEYES!)
    bay_ribs: list[mf.Manifold] = []
    us = np.linspace(0.0, 1.0, 108)
    zs_full = 24.0 + 202.0 * us

    for sgn in (-1.0, +1.0):
        # (a) Primary Sinuous Double-Inflection Ogee Spine: starts TANGENT to outer colonnette `(±29.5°, 24)`,
        #     sweeps gracefully inward in an S-curve (`±11°` at `Z=62`), flares out to kiss colonnette (`±28.5°` at `Z=94`),
        #     pinches around the central Z=125 quatrefoil (`±10.0°` at `Z=125`), and mirrors symmetrically upward!
        ang_pri_deg = sgn * (19.5 + 10.0 * np.cos(4.0 * math.pi * us) + 3.2 * np.cos(8.0 * math.pi * us))
        # Clamp inside `±29.5°` so ribs fuse seamlessly into the flanking rope-colonnettes at `±30°`!
        ang_pri_deg = np.clip(ang_pri_deg, -29.5, +29.5)
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_pri_deg), zs_full, np.full(108, 28.80),
            half_w=1.22, half_thick=1.95, profile="steep_keel", closed=False, name="fl3_pri",
        ))

        # (b) Counter-Weaving Flame Rib: rises from center `(0°, 24)`, sweeps outward into sinuous flame bellies
        #     `(±22.5° at Z=55 & 195)`, bends sharply inward as an ogee neck `(±7.5° at Z=102 & 148)` to embrace the Z=125 quatrefoil!
        ang_sec_deg = sgn * (12.5 * np.sin(2.0 * math.pi * us) + 9.5 * np.sin(4.0 * math.pi * us) + 6.5 * np.sin(math.pi * us))
        # Keep symmetric top/bottom! Use `abs(2*us - 1)` for true symmetric gothic cathedral balance:
        v = 2.0 * us - 1.0  # `-1` at Z=24, `0` at Z=125, `+1` at Z=226
        ang_sym_deg = sgn * (28.5 * (np.sin(math.pi * np.abs(v)) ** 1.15) * (0.68 + 0.32 * np.cos(2.0 * math.pi * v)))
        bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
            np.radians(ang_sym_deg), zs_full, np.full(108, 28.60),
            half_w=1.12, half_thick=1.80, profile="steep_keel", closed=False, name="fl3_sec",
        ))

        # (c) Asymmetric Sinuous Teardrop *Mouchette* Flame Whirls tucked cleanly into lower/upper outer pockets (`Z=42..96` & `154..208`)!
        um = np.linspace(0.0, 1.0, 36)
        for z_lo, z_hi in ((34.0, 90.0), (160.0, 216.0)):
            # S-curved flame tendril curving gracefully from inner rib outward to colonnette and curling upward to a `60°` needle tip!
            z_m = z_lo + (z_hi - z_lo) * um
            a_m = sgn * (10.5 + 16.5 * (np.sin(math.pi * um) ** 0.85) + 4.5 * np.sin(2.0 * math.pi * um))
            bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
                np.radians(a_m), z_m, np.full(36, 28.55),
                half_w=0.98, half_thick=1.65, profile="steep_bevel", closed=False, name="fl3_mouch",
            ))

        # (d) Upward-Angled `58°` Pointed Gothic Crown Cusps inside upper & lower ogee bays (`Z=36, 76, 174, 214`)!
        for z_c, a_base, a_tip, dz_c in (
            (36.0, 13.0, 5.5, +7.2), (82.0, 18.0, 10.0, +7.5),
            (168.0, 18.0, 10.0, +7.5), (206.0, 13.0, 5.5, +7.2),
        ):
            uc = np.linspace(0.0, 1.0, 8)
            bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
                np.radians(sgn * (a_base + (a_tip - a_base) * uc)), z_c + dz_c * (uc ** 0.90), np.full(8, 28.55),
                half_w=0.88, half_thick=1.55, profile="steep_bevel", closed=False, name="fl3_cusp",
            ))

    # (e) ONE Crisp Pointed-Gothic 4-Lobe Quatrefoil Medallion at `Z=125` (`20 × 15 mm`, `>= 58°` lobes — ZERO ovals!)
    pts_cqf = gcl.make_pointed_quatrefoil_pts(r_x=7.5, r_z=12.4, cusp_in=0.50, n_per_lobe=8)
    th_cqf = np.asarray([p[0] / 28.85 for p in pts_cqf])
    z_cqf = np.asarray([125.0 + p[1] for p in pts_cqf])
    bay_ribs.append(gcl.make_3d_gothic_rib_sweep(
        th_cqf, z_cqf, np.full(len(pts_cqf), 28.85),
        half_w=1.20, half_thick=1.90, profile="steep_keel", closed=True, name="fl3_cqf",
    ))

    bay_unit = cp.batch_add(bay_ribs)
    for k in range(6):
        adds.append(bay_unit.rotate([0.0, 0.0, k * 60.0 + 30.0]))

    # 3. SIX SMOOTH 4-STRAND HELICAL ROPE-COLONNETTES (`OD 66.3 mm`) + CRISP `4.2 mm` TURNED ATTIC BASES & CAPITALS!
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
        rc_parts.append(cp.build_lofted_solid(st_rings, cap_ends=True, name="fl3_strand"))

    # Crisp `4.2 mm` Turned Attic Base (`Z=24..28.4`) & Gothic Capital (`Z=221.6..226`, `r_max = 33.14 mm`)!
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
# V15_06 R3 (GC-6): WESTMINSTER FAN-VAULT (`oh <= 2.4%`, `open% ~ 38%`, PROUD BOSSES!)
# ==============================================================================
def build_v15_06_westminster_fanvault_r3() -> mf.Manifold:
    """
    Critic B R3 Orders (`6.8 -> 9.0+`, `oh: 4.3% -> <= 2.4%`, `open%: 24% -> ~38%`, `OD 66.4`, `prn=0`):
      1. `56°` battlement embrasure underside ramps + pitched-crown Tudor collar panels (`0` flat roofs!) + steep
         `>= 58°` pointed Gothic quatrefoils (`r_z/r_x >= 1.62`) + `59°` conical boss calyxes!
      2. PIERCES THE DARK CHEEK SPANDRELS (`Z=125` at `±16.5°` — 12 glowing pointed-lanceolate spandrel windows!) +
         ENLARGES all 12 flanking sub-quatrefoils (`9.2 × 15.2 mm`!) -> lifts `open%` straight into `36–40%`!
      3. Curved parabolic Westminster fan-vault conoid ribs (`steep_keel` profile) + prouder `D = 8.4 mm` 8-petal
         Tudor-rose bosses (`R = 33.20 -> OD 66.40`, `1.2 mm` petal valleys) + crisp `60°`-beveled cornice rings!
    """
    r_in = 22.80
    # Strict `>= 58°` revolved collar chamfers (`dz >= 1.62 * dr` -> wipes `1.5%` collar overhang straight off!)
    yz_bot = [
        (0.0, 29.6), (5.6, 33.00), (11.2, 33.00), (13.6, 33.15), (16.2, 31.65),
        (20.8, 31.65), (22.2, 32.45), (23.6, 32.45), (27.0, 30.40),
    ]
    top_outer = [(rv, SHAFT_H - zv) for (zv, rv) in reversed(yz_bot)]
    full_rz = [(r_in, 0.0)] + [(rv, zv) for (zv, rv) in yz_bot] + top_outer + [(r_in, SHAFT_H)]
    m_shell = staff_kit.revolve_rz(full_rz, segs=240)

    cuts: list[mf.Manifold] = []
    adds: list[mf.Manifold] = []

    # `12` crisp `56°`-ramped battlement embrasures + `12` PITCHED-CROWN Tudor collar panels (`0` horizontal roofs!)
    pts_tpanel = [(-5.4, -2.0), (+5.4, -2.0), (+5.4, +1.0), (0.0, +2.8), (-5.4, +1.0)]
    tpanel_0 = gcl.make_conformal_cyl_cutter(pts_tpanel, 30.25, 30.55, 31.95, bevel_out=0.45, z_ctr=0.0, ang_deg=0.0, r_ref=31.65, subdiv_edges=2, name="wm3_tp")
    for is_top in (False, True):
        z_em = SHAFT_H - 6.6 if is_top else 6.6
        z_tp = SHAFT_H - 18.4 if is_top else 18.4
        for k in range(12):
            if is_top:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.6], [33.6, -3.5, z_em - 1.0], [33.6, +3.5, z_em - 1.0], [29.8, +3.5, z_em - 6.6]]),
                    np.array([[29.8, -3.5, z_em + 6.8], [33.6, -3.5, z_em + 6.8], [33.6, +3.5, z_em + 6.8], [29.8, +3.5, z_em + 6.8]]),
                ], cap_ends=True, name="wm3_embt").rotate([0, 0, k * 30.0 + 15.0])
            else:
                emb = cp.build_lofted_solid([
                    np.array([[29.8, -3.5, z_em - 6.8], [33.6, -3.5, z_em - 6.8], [33.6, +3.5, z_em - 6.8], [29.8, +3.5, z_em - 6.8]]),
                    np.array([[29.8, -3.5, z_em + 1.0], [33.6, -3.5, z_em + 6.6], [33.6, +3.5, z_em + 6.6], [29.8, +3.5, z_em + 1.0]]),
                ], cap_ends=True, name="wm3_embb").rotate([0, 0, k * 30.0 + 15.0])
            cuts.append(emb)
            cuts.append(tpanel_0.translate([0.0, 0.0, z_tp]).rotate([0, 0, k * 30.0]))

    # 2. STEEP `>= 58°` QUATREFOILS + ENLARGED SUB-QUATREFOILS + PIERCED CHEEK SPANDRELS (`open% -> 37-40%`, `oh <= 2.4%`!)
    pts_big_qf = gcl.make_pointed_quatrefoil_pts(r_x=9.5, r_z=15.4, cusp_in=0.50, n_per_lobe=10)
    big_qf_0 = gcl.make_conformal_cyl_cutter(pts_big_qf, 21.8, 29.0, 30.8, bevel_out=0.65, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm3_bqf")

    # Enlarged 12 flanking sub-quatrefoils (`9.2 × 15.2 mm`, `>= 58°` pointed top -> glowing Gothic roselets!)
    pts_sub_qf = gcl.make_pointed_quatrefoil_pts(r_x=4.6, r_z=7.6, cusp_in=0.50, n_per_lobe=8)
    sub_qf_0 = gcl.make_conformal_cyl_cutter(pts_sub_qf, 21.8, 29.0, 30.8, bevel_out=0.50, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm3_sqf")

    pts_mid_lan = gcl.make_pointed_lancet_arc_pts(w_half=4.4, h_straight=24.0, arch_h=9.6, pointed_bottom=True, trefoil_cusps=True, cusp_depth=0.68, n_arc=10)
    mid_lan_0 = gcl.make_conformal_cyl_cutter(pts_mid_lan, 21.8, 29.0, 30.8, bevel_out=0.55, z_ctr=0.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm3_mlan")

    pts_eq_qf = gcl.make_pointed_quatrefoil_pts(r_x=6.2, r_z=10.2, cusp_in=0.50, n_per_lobe=10)
    eq_qf_0 = gcl.make_conformal_cyl_cutter(pts_eq_qf, 21.8, 29.0, 30.8, bevel_out=0.55, z_ctr=125.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm3_eqf")

    # 12 NEW Pierced Pointed-Lanceolate Cheek Spandrel Windows (`Z=125` at `±17.5°` — opens up the dark cheek plates!)
    pts_cheek = gcl.make_pointed_lancet_arc_pts(w_half=3.6, h_straight=6.4, arch_h=8.0, pointed_bottom=True, n_arc=8)
    cheek_0 = gcl.make_conformal_cyl_cutter(pts_cheek, 21.8, 29.0, 30.8, bevel_out=0.45, z_ctr=125.0, ang_deg=0.0, r_ref=30.4, subdiv_edges=1, name="wm3_chk")

    for k in range(6):
        ang_b = k * 60.0 + 30.0
        cuts.append(big_qf_0.translate([0.0, 0.0, 47.0]).rotate([0.0, 0.0, ang_b]))
        cuts.append(big_qf_0.translate([0.0, 0.0, 203.0]).rotate([0.0, 0.0, ang_b]))
        for z_sq in (72.0, 178.0):
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b - 16.0]))
            cuts.append(sub_qf_0.translate([0.0, 0.0, z_sq]).rotate([0.0, 0.0, ang_b + 16.0]))
        cuts.append(eq_qf_0.rotate([0.0, 0.0, ang_b]))
        cuts.append(cheek_0.rotate([0.0, 0.0, ang_b - 17.5]))
        cuts.append(cheek_0.rotate([0.0, 0.0, ang_b + 17.5]))
        for z_cl in (99.0, 151.0):
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b - 11.4]))
            cuts.append(mid_lan_0.translate([0.0, 0.0, z_cl]).rotate([0.0, 0.0, ang_b + 11.4]))

    # 3. CURVED PARABOLIC WESTMINSTER FAN-VAULT RIBS (`steep_keel`) + PROUDER `D=8.4 mm` 8-PETAL TUDOR-ROSE BOSSES!
    fan_parts: list[mf.Manifold] = []
    fan_parts.append(gcl.make_3d_gothic_rib_sweep(
        np.zeros(28), np.linspace(24.0, 226.0, 28), np.full(28, 30.85),
        half_w=1.55, half_thick=1.15, profile="steep_keel", closed=False, name="wm3_vrib",
    ))

    us_f = np.linspace(0.0, 1.0, 24)
    for sgn_ang in (-1.0, +1.0):
        for z0, z1, max_deg, hw_r in (
            (25.0,  73.0, 29.5, 1.32), (25.0,  73.0, 16.0, 1.05),
            (73.0, 125.0, 29.5, 1.28), (73.0, 125.0, 15.5, 1.00),
            (177.0, 125.0, 29.5, 1.28),(177.0, 125.0, 15.5, 1.00),
            (225.0, 177.0, 29.5, 1.32),(225.0, 177.0, 16.0, 1.05),
        ):
            ths_f = math.radians(sgn_ang * max_deg) * (np.sin(0.5 * math.pi * us_f) ** 1.75)
            zs_f = z0 + (z1 - z0) * us_f
            fan_parts.append(gcl.make_3d_gothic_rib_sweep(
                ths_f, zs_f, np.full(24, 30.75), half_w=hw_r, half_thick=1.05, profile="steep_keel", closed=False, name="wm3_fan",
            ))

    # `12` PROUDER DEEP-CARVED 8-PETAL TUDOR-ROSE VAULT BOSSES (`D = 8.4 mm`, `R = 33.20 -> OD 66.40`, `59°` calyx!)
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(73.0,  0.0, r_surf=31.15, r_boss=4.20, h_proud=2.05, n_petals=8, petal_depth=0.22))
    fan_parts.append(gcl.make_3d_gothic_boss_medallion(177.0, 0.0, r_surf=31.15, r_boss=4.20, h_proud=2.05, n_petals=8, petal_depth=0.22))

    fan_unit = cp.batch_add(fan_parts)
    for k in range(6):
        adds.append(fan_unit.rotate([0.0, 0.0, k * 60.0]))

    return (m_shell - cp.batch_add(cuts)) + cp.batch_add(adds)


# ==============================================================================
# MAIN RUNNER & QA HARNESS (V15 GOTHIC CATHEDRAL — ROUND 3!)
# ==============================================================================
ENGINES_R3 = [
    (1, "GC-1", "V15_01_NotreDame_RoseTracery_R3",   "V15_01 Notre-Dame Rose Tracery R3",   build_v15_01_notredame_rose_r3,     66.5, False),
    (2, "GC-2", "V15_02_Chartres_PIPReliquary_R3",   "V15_02 Chartres PIP Reliquary R3",    build_v15_02_chartres_pip_r3,       69.5, True),
    (3, "GC-3", "V15_03_SainteChapelle_Lancets_R3",  "V15_03 Sainte-Chapelle Lancets R3",   build_v15_03_saintechapelle_r3,     66.5, False),
    (4, "GC-4", "V15_04_Cologne_FlyingButtress_R3",  "V15_04 Cologne Flying Buttress R3",   build_v15_04_cologne_buttress_r3,   66.5, False),
    (5, "GC-5", "V15_05_Flamboyant_FlameTracery_R3", "V15_05 Flamboyant Flame Tracery R3",  build_v15_05_flamboyant_flame_r3,   66.5, False),
    (6, "GC-6", "V15_06_Westminster_FanVault_R3",    "V15_06 Westminster Fan-Vault R3",     build_v15_06_westminster_fanvault_r3,66.5, False),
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
    for idx, etag, stem, title, fn, max_od, is_pip in ENGINES_R3:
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
            round_tag="R3",
        )
        res["build_sec"] = round(time.time() - t0, 2)
        results.append(res)

    if results:
        qa_p = out_dir / "V15_R3_QA_SUMMARY.json"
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
        print(f"\n=== V15 R3 COMPLETE in {time.time() - t_all:.1f}s -> {qa_p} ===")


if __name__ == "__main__":
    main()
