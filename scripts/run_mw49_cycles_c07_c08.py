#!/usr/bin/env python3
"""
MW_49 10-Cycle Sweetspot R&D — Checkpoint 3 Sweetspot Ceiling Test (Cycles C07 -> C08)
======================================================================================
Explicitly maps the **Complexity vs. Readability Sweetspot Curve** on `MW_49`:
  - `C07` (`Alveolar Sponge-Moss, Spore Nodules & Rootlets`):
      Builds on `C06`'s refined 104mm horseshoe chassis, closed-form *Mycena* rim toadstools, and
      smooth SDF 4-species foliage by adding porous **Worley Alveolar Sponge-Moss Cushions**,
      clustered **`2.2–3.6 mm` Spore/Puffball Nodules**, and delicate **`1.05 mm` Forest-Floor Rootlets**
      *strictly confined inside the deep recessed shadow bays* (preserving quiet split-timber side planks!).
  - `C08` (`+38% Overdrive Density Ceiling Test — Deliberate Clutter Stress-Test`):
      Intentionally pushes sculptural micro/meso detail `+38%` past `C07` (invading the quiet side-plank
      rest zones with extra mid-flank polypore shelf bracket mushrooms, dense cross-hatched secondary vine
      netting, `1.5x` heavier bark crag noise, `14`-leaf over-packed crown, and widespread moss encroachment)
      so our Art Director audit can measure **exactly where visual readability peaks vs. where over-detailing
      degrades tripartite contrast into noisy clutter**!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cap_primitives_lib as cp
import embercore_v4_organic_morphogenesis_forge as v4f
import mw49_druid_10cycle_forge as f49
import organic_morphogenesis_lib as org
import run_mw49_cycles_c04_c06 as c46


# Recessed-Bay Sponge-Moss Cushion Patches (`(u_c, v_c, rx, ry)` strictly inside `|u| in [11..25]`)
C07_BAY_MOSS_PATCHES: list[tuple[float, float, float, float]] = [
    (-19.5,  38.0, 6.2, 12.0),
    (-20.0,  86.0, 6.5, 14.0),
    (-21.0, 144.0, 6.4, 13.5),
    (+19.5,  46.0, 6.2, 12.5),
    (+20.2,  98.0, 6.5, 14.0),
    (+20.8, 150.0, 6.2, 12.5),
]

# Overdrive C08 Moss Patches (encroaching onto side planks and full bay floors!)
C08_OVERDRIVE_MOSS_PATCHES: list[tuple[float, float, float, float]] = C07_BAY_MOSS_PATCHES + [
    (-34.0,  76.0, 7.5, 16.0),
    (-35.5, 132.0, 7.2, 15.0),
    (+33.8,  84.0, 7.5, 16.0),
    (+35.0, 140.0, 7.2, 15.0),
    (-18.5,  62.0, 6.8, 13.0),
    (+18.5, 124.0, 6.8, 13.0),
]


def build_forest_floor_spore_nodules_and_rootlets(
    carrier: f49.MW49DruidCarrier,
    overdrive: bool = False,
) -> mf.Manifold:
    """
    Builds tiny `2.0–3.6 mm` clustered forest-floor puffball/spore nodules & `1.05 mm` Hair-Rootlets
    tucked inside the recessed shadow bays (or spilling across flanks when `overdrive=True`).
    """
    parts: list[mf.Manifold] = []
    rng = np.random.default_rng(707 if not overdrive else 808)

    # Clustered spore/puffball nodules (`(u_c, v_c, z_c, count)`)
    clusters = [
        (-21.5,  35.0, 4.3, 5),
        (-18.5,  84.0, 4.3, 6),
        (-22.0, 148.0, 4.4, 5),
        (+20.5,  48.0, 4.3, 5),
        (+18.8, 100.0, 4.3, 6),
        (+21.5, 152.0, 4.4, 5),
    ]
    if overdrive:
        clusters += [
            (-33.5,  72.0, 8.8, 7),
            (-34.5, 130.0, 8.8, 7),
            (+33.5,  86.0, 8.8, 7),
            (+34.5, 142.0, 8.8, 7),
            (-16.5,  60.0, 4.5, 6),
            (+16.5, 124.0, 4.5, 6),
        ]

    base_sph = mf.Manifold.sphere(1.0, circular_segments=16)
    for uc, vc, zc, cnt in clusters:
        for k in range(cnt):
            du_j = float(rng.uniform(-3.6, 3.6))
            dv_j = float(rng.uniform(-5.2, 5.2))
            rad = float(rng.uniform(1.05, 1.85 if not overdrive else 2.25))
            pt = carrier.eval_xyz(np.array([uc + du_j]), np.array([vc + dv_j]), np.array([zc + 0.35 * rad]))[0]
            parts.append(base_sph.scale([rad, rad, rad * 0.86]).translate([float(pt[0]), float(pt[1]), float(pt[2])]))

    # Fine `1.05 mm` forest-floor capillary rootlets branching from the braided trunk into the sunken bays!
    rootlet_specs = [
        [( -4.5,  44.0, 7.2), (-11.5,  39.0, 4.8), (-19.0,  33.0, 4.2), (-24.5,  29.0, 4.4)],
        [( -4.2,  94.0, 7.4), (-12.0,  89.0, 4.7), (-19.5,  83.0, 4.2), (-25.0,  78.0, 4.4)],
        [( +4.5,  66.0, 7.2), (+12.0,  61.0, 4.7), (+19.2,  54.0, 4.2), (+24.8,  49.0, 4.4)],
        [( +4.2, 118.0, 7.4), (+11.8, 112.0, 4.7), (+19.5, 105.0, 4.2), (+25.2,  99.0, 4.4)],
    ]
    if overdrive:
        rootlet_specs += [
            [(-27.0,  64.0, 8.6), (-34.0,  58.0, 9.2), (-41.0,  52.0, 8.8)],
            [(+27.0,  96.0, 8.6), (+34.5,  90.0, 9.2), (+41.5,  84.0, 8.8)],
            [(-27.0, 138.0, 8.6), (-35.0, 132.0, 9.2), (-42.0, 126.0, 8.8)],
            [(+27.0, 146.0, 8.6), (+35.0, 140.0, 9.2), (+42.0, 134.0, 8.8)],
        ]

    for rw in rootlet_specs:
        uvz = f49.sample_c2(rw, n=28)
        mr, *_ = v4f.sweep_3d_organic_frenet_tube(
            carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2]),
            np.linspace(1.15, 0.45, 28),
            n_ring=12,
        )
        parts.append(mr)

    return cp.batch_add(parts)


def build_overdrive_flank_polypore_shelves_and_extra_clutter(carrier: f49.MW49DruidCarrier) -> mf.Manifold:
    """
    `C08` Deliberate `+38%` Overdrive Clutter Elements:
      - `6` mid-flank polypore shelf-bracket fungi invading the quiet split-timber side planks,
      - `4` extra diagonal cross-weaving creepers across the trunk & planks,
      - `4` extra rim toadstools crowding the shoulder collar (`11` total vs `7` optimal!).
    """
    parts: list[mf.Manifold] = []
    # 6 Semi-circular tiered polypore shelf fungi sprouting straight out of the side planks!
    shelf_locs = [
        (-36.5,  72.0, 9.2, 11.5),
        (-38.0, 128.0, 9.2, 12.8),
        (-34.0,  98.0, 9.0,  9.4),
        (+36.0,  82.0, 9.2, 11.8),
        (+37.5, 138.0, 9.2, 12.5),
        (+33.8, 108.0, 9.0,  9.2),
    ]
    base_cyl = mf.Manifold.cylinder(2.4, 1.0, 0.85, circular_segments=24)
    for uc, vc, zc, diam in shelf_locs:
        r = 0.5 * diam
        sh = base_cyl.scale([r, r * 0.68, 1.0]).rotate([82.0, 0.0, 0.0])
        parts.append(f49.orient_onto_mw49(sh, carrier, uc, vc, z_offset=zc, pitch_deg=6.0))

    # 4 Extra mid-body toadstools + rim crowd toadstools
    extra_mush = [
        (-16.0,  96.0, 5.2,  9.6, 6.0, 10.5, 2.5, -2.0, 4.2, -8.0, 18.0, 811),
        (+16.2,  68.0, 5.2,  9.4, 5.8, 10.2, 2.5, +2.0, 4.2, +8.0, 18.0, 812),
        (-39.2, 185.2, 9.6, 10.4, 6.4, 11.2, 2.8, -2.8, 2.8,-14.0, 10.0, 813),
        (+38.5, 185.2, 9.6, 10.2, 6.3, 11.0, 2.8, +2.8, 2.8,+14.0, 10.0, 814),
    ]
    for ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, sdi in extra_mush:
        parts.append(f49.build_true_mycena_woodland_toadstool(carrier, ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, n_gills=22, seed=sdi))

    # Extra cross-plank creeping vines invading the side planks
    for sgn in (-1.0, +1.0):
        wpts = [
            (sgn * 42.0, 34.0, 9.4),
            (sgn * 31.0, 68.0, 9.6),
            (sgn * 41.0, 104.0, 9.5),
            (sgn * 30.5, 142.0, 9.6),
            (sgn * 39.5, 174.0, 9.4),
        ]
        parts.append(
            f49.build_creeping_ivy_vine_with_teardrop_leaves(
                carrier, wpts, r_start=1.7, r_end=0.9,
                leaf_stations=[(0.2, sgn, 8.8), (0.45, -sgn, 9.4), (0.7, sgn, 8.6), (0.88, -sgn, 7.8)],
            )
        )
    return cp.batch_add(parts)


def build_c06_master_post_parts(carrier: f49.MW49DruidCarrier) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """Rebuilds `C06`'s exact verified trunk, ropes, 7 closed-form Mycena rim toadstools, and 4-species smooth foliage."""
    m_trunks, m_ropes = f49.build_cord_lashed_braided_y_trunk(
        carrier, lashing_z_levels=(56.0, 106.0, 146.0), pinch_under_rope_mm=1.15, with_diagonal_wrist_roots=True
    )
    c06_mush_specs = [
        (-25.5, 186.2, 10.4, 15.2, 9.2, 17.6, 3.7, -1.5, 3.2, -6.5, 10.5, 601),
        (-18.2, 185.6, 10.8, 12.6, 7.7, 13.4, 3.2, +1.2, 4.0, +5.5, 13.0, 602),
        (-32.8, 185.8, 10.0, 11.4, 7.0, 12.0, 3.0, -2.2, 2.6, -10.5, 8.5, 603),
        (-22.0, 184.5, 12.0,  9.2, 5.8,  9.0, 2.7, -0.4, 4.6, -3.5, 15.5, 604),
        (+24.8, 186.2, 10.4, 14.6, 8.9, 16.8, 3.6, +1.5, 3.2, +7.0, 11.0, 605),
        (+18.0, 185.5, 10.8, 12.0, 7.4, 12.6, 3.1, -1.1, 4.1, -5.0, 13.5, 606),
        (+31.8, 185.8, 10.0, 10.2, 6.4, 10.4, 2.8, +2.0, 2.7, +10.0, 9.0, 607),
    ]
    m_mush = cp.batch_add([
        f49.build_true_mycena_woodland_toadstool(carrier, ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, n_gills=24, seed=sdi)
        for (ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, sdi) in c06_mush_specs
    ])

    fol: list[mf.Manifold] = []
    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in [
        (  0.0, 185.5, 10.4, 27.6, 9.0,  0.0,  7.0,  0.0),
        ( -5.6, 185.0, 10.2, 25.8, 8.5, 17.5,  8.5, -1.0),
        ( +5.6, 185.0, 10.2, 25.8, 8.5,-17.5,  8.5, +1.0),
        (-11.2, 184.4, 10.0, 23.0, 7.8, 34.0, 10.0, -1.3),
        (+11.2, 184.4, 10.0, 23.0, 7.8,-34.0, 10.0, +1.3),
    ]:
        ml = f49.build_smooth_lobed_white_oak_leaf(llen, hw, 3.0, 0.36, 1.05, 2.8, abend, 1.55)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in [
        ( -3.0, 180.5, 12.2, 21.0, 7.6, 10.0, 16.0, -0.7),
        ( +3.0, 180.5, 12.2, 21.0, 7.6,-10.0, 16.0, +0.7),
        ( -8.6, 180.0, 11.8, 19.2, 7.1, 26.0, 18.0, -1.0),
        ( +8.6, 180.0, 11.8, 19.2, 7.1,-26.0, 18.0, +1.0),
        (  0.0, 177.0, 13.4, 17.5, 6.8,  0.0, 22.0,  0.0),
    ]:
        ml = f49.build_smooth_lobed_white_oak_leaf(llen, hw, 2.5, 0.34, 0.95, 2.4, abend, 1.50)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    for uc, vc, zc, llen, hw, roll_d, pitch_d in [
        (  0.0, 28.5, 12.2, 28.0, 7.2,   0.0, -4.0),
        ( -5.2, 29.5, 11.5, 24.8, 6.5, -19.0, -3.0),
        ( +5.2, 29.5, 11.5, 24.8, 6.5, +19.0, -3.0),
        (-10.4, 30.8, 10.8, 21.5, 5.8, -36.0, -2.0),
        (+10.4, 30.8, 10.8, 21.5, 5.8, +36.0, -2.0),
        (  0.0, 34.5, 13.4, 19.5, 5.6,   0.0, +4.0),
    ]:
        ml = f49.build_pointed_laurel_finial_leaf(llen, hw, 0.95, 2.4, 1.55)
        fol.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    fol.append(f49.build_pinnate_woodland_fern_frond(carrier, -9.5, 122.0, 4.8, 44.0, 11.0, -14.5, 9))
    fol.append(f49.build_pinnate_woodland_fern_frond(carrier, +9.0,  32.0, 4.8, 42.0, 10.4, +14.0, 8))

    for wpts, rs, re, lst in [
        ([(-26.5, 22.0, 7.6), (-15.5, 42.0, 4.9), (-22.5, 68.0, 6.8), (-13.0, 94.0, 4.8), (-25.5, 118.0, 7.4)], 1.80, 0.90,
         [(0.16, -1.0, 9.2), (0.34, +1.0, 10.4), (0.54, -1.0, 9.6), (0.74, +1.0, 8.6), (0.90, -1.0, 7.8)]),
        ([(+26.0, 74.0, 7.5), (+15.0, 96.0, 4.9), (+23.0, 120.0, 6.8), (+14.2, 144.0, 4.9), (+26.5, 168.0, 7.8)], 1.75, 0.88,
         [(0.18, +1.0, 9.4), (0.38, -1.0, 10.6), (0.58, +1.0, 9.2), (0.78, -1.0, 8.4), (0.92, +1.0, 7.6)]),
        ([(-31.0, 181.0, 9.8), (-20.5, 164.0, 6.4), (-25.0, 142.0, 5.2), (-16.5, 122.0, 4.8)], 1.55, 0.80,
         [(0.26, -1.0, 8.8), (0.54, +1.0, 9.5), (0.80, -1.0, 8.0)]),
        ([(+26.0, 22.0, 7.4), (+16.0, 38.0, 5.0), (+22.5, 58.0, 6.4), (+13.5, 76.0, 4.8)], 1.55, 0.80,
         [(0.28, +1.0, 8.8), (0.56, -1.0, 9.4), (0.82, +1.0, 7.8)]),
    ]:
        fol.append(f49.build_creeping_ivy_vine_with_teardrop_leaves(carrier, wpts, rs, re, lst))

    return m_trunks, m_ropes, m_mush, cp.batch_add(fol)


def main() -> None:
    lab_dir = f49.get_v6_mw49_lab_dir()
    carrier = f49.MW49DruidCarrier()
    arm_stl = lab_dir / "MW49_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    m_arm = f49.load_mw49_positioned_forearm(carrier, save_stl=arm_stl)

    us, vs, ug, vg, du, dv = f49.make_mw49_uv_grid(du_target=0.52, dv_target=0.52)
    zones = f49.build_mw49_tripartite_hull_and_zones(
        ug, vg, du, dv, plank_inner_u=28.5, bay_depth_mm=3.70, plank_z_mm=9.20, collar_z_mm=9.40
    )
    m_trunks, m_ropes, m_mush, m_fol = build_c06_master_post_parts(carrier)

    metrics: list[dict] = []

    # --------------------------------------------------------------------------
    # CYCLE 07: Recessed-Bay Alveolar Sponge-Moss Cushions, Spore Nodules & Rootlets
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    print("\n=== [C07] Adding Recessed-Bay Worley Alveolar Sponge-Moss, Spore Nodules & Capillary Rootlets ===", flush=True)
    z_bark_c07 = c46.build_upgraded_bark_and_solid_knots_relief(
        ug, vg, zones, plank_grain_amp=2.95, knot_scale=1.10, bay_grain_amp=1.05
    )
    z_moss_c07 = f49.worley_alveolar_sponge_moss_field(
        ug, vg, C07_BAY_MOSS_PATCHES, pore_pitch_mm=2.3, amp_mm=1.65, seed=4977
    ) * zones["recess_bay_mask"].astype(np.float64)
    m_micro_c07 = build_forest_floor_spore_nodules_and_rootlets(carrier, overdrive=False)

    m7 = f49.compile_and_audit_mw49_cycle(
        cycle_code="C07",
        title="Alveolar Sponge-Moss Cushions, Spore Nodules & Forest-Floor Micro-Layer",
        hypothesis="Add porous Worley alveolar sponge-moss cushions (2.3mm pore pitch), clustered 2.2-3.6mm spore/puffball nodules, and 1.1mm capillary rootlets STRICTLY inside the recessed shadow bays, keeping split-timber side planks clean as visual rest zones.",
        carrier=carrier,
        us=us,
        vs=vs,
        hull_sdf=zones["hull_sdf"],
        recess_bay_mask=zones["recess_bay_mask"],
        z_shell_uv=z_bark_c07 + z_moss_c07,
        chin_pad_mask=zones["chin_pad_mask"],
        m_pre_taubin_parts=[],
        m_post_taubin_parts=[m_trunks, m_ropes, m_mush, m_fol, m_micro_c07],
        m_arm=m_arm,
        out_stl=lab_dir / "MW49_Prog_C07_AlveolarMoss_And_SporeMicroLayer.stl",
        embercore_mode=False,
        shell_edge_len=0.62,
        taubin_steps=2,
        t0_start=t0,
    )
    metrics.append(m7)

    # --------------------------------------------------------------------------
    # CYCLE 08: +38% Overdrive Density Ceiling Test (Deliberate Clutter Experiment!)
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    print("\n=== [C08] +38% Overdrive Density Ceiling Test (Invading Quiet Plank Rest Zones!) ===", flush=True)
    z_bark_c08 = c46.build_upgraded_bark_and_solid_knots_relief(
        ug, vg, zones, plank_grain_amp=4.15, knot_scale=1.30, bay_grain_amp=1.85
    )
    z_moss_c08 = f49.worley_alveolar_sponge_moss_field(
        ug, vg, C08_OVERDRIVE_MOSS_PATCHES, pore_pitch_mm=2.0, amp_mm=2.35, seed=4988
    )
    m_micro_c08 = build_forest_floor_spore_nodules_and_rootlets(carrier, overdrive=True)
    m_clutter_c08 = build_overdrive_flank_polypore_shelves_and_extra_clutter(carrier)

    m8 = f49.compile_and_audit_mw49_cycle(
        cycle_code="C08",
        title="+38% Overdrive Density Ceiling Test (Testing Clutter Saturation Limit)",
        hypothesis="Intentionally push detail density +38% past C07 (6 mid-flank shelf bracket fungi, extra plank creepers, 11 rim/body toadstools, 4.15mm deep bark crags, and plank-invading sponge moss) to locate the exact complexity ceiling where visual rest zones saturate.",
        carrier=carrier,
        us=us,
        vs=vs,
        hull_sdf=zones["hull_sdf"],
        recess_bay_mask=zones["recess_bay_mask"],
        z_shell_uv=z_bark_c08 + z_moss_c08,
        chin_pad_mask=zones["chin_pad_mask"],
        m_pre_taubin_parts=[],
        m_post_taubin_parts=[m_trunks, m_ropes, m_mush, m_fol, m_micro_c08, m_clutter_c08],
        m_arm=m_arm,
        out_stl=lab_dir / "MW49_Prog_C08_OverdriveDensity_CeilingTest.stl",
        embercore_mode=False,
        shell_edge_len=0.62,
        taubin_steps=2,
        t0_start=t0,
    )
    metrics.append(m8)

    out_json = lab_dir / "mw49_cycles_c07_c08_metrics.json"
    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"), "--codes", "C07", "C08"],
        check=True,
    )


if __name__ == "__main__":
    main()
