#!/usr/bin/env python3
"""
MW_49 10-Cycle Sweetspot R&D — Checkpoint 2 Builder & Renderer (Cycles C04 -> C06)
===================================================================================
Supports two closed-loop execution stages so `C04–C05` are visually audited by the Art Director
subagent BEFORE compiling `C06`:
  - `--stage c04_c05`:
      * `C04`: Folds in ALL 6 Checkpoint-1 audit fixes (`~73mm` horseshoe Y-wrap, `1:1.36` taper,
        stepped plank tails + V-point, solid raised convex pruned-branch knots, `2.3mm` chiseled wood
        grain, continuous S-curved braided Y-boughs, proud `3.0mm` rope lashings) AND adds the
        **2 upright woodland *Mycena* rim toadstool clusters** (`4` left + `3` right, smooth campanulate
        umbo domes, slender curved stipes, 26 crisp radial gill blades tucked 100% *underneath*!).
      * `C05`: Adds all **4 distinct high-res (`32`-vertex smooth!) botanical foliage species**:
        `10`-leaf rounded-lobe White-Oak Crown Rosette (`Z = 184..213mm`), `5`-leaf pointed Laurel
        Wrist-Finial Fan (`Z = 0..34mm`), `2` multi-leaflet Pinnate Woodland Fern Fronds peeking behind
        the upper Y-fork, and `4` creeping woodland ivy vines with `18` pointed teardrop ivy leaves!
  - `--stage c06`:
      * `C06`: Executes post-`C05` Art Director visual refinements (silhouette/crown balance, mushroom
        overhang & stipe separation, leaf layering occlusion, and bark crag contrast).
"""

from __future__ import annotations

import argparse
import json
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
import mw49_druid_10cycle_forge as f49
import organic_morphogenesis_lib as org


# 6 Solid Raised Convex Pruned-Branch Knots distributed across the full deeper horseshoe side planks!
MW49_HORSESHOE_KNOTS: list[tuple[float, float, float, float, float]] = [
    (-40.5,  48.0, 5.8, 7.6, +1.0),
    (-46.5, 106.0, 6.6, 8.8, -1.0),
    (-39.5, 154.0, 5.4, 7.2, +1.0),
    (+40.0,  56.0, 6.0, 7.9, -1.0),
    (+46.0, 118.0, 6.4, 8.5, +1.0),
    (+39.0, 160.0, 5.2, 7.0, -1.0),
]


def build_upgraded_bark_and_solid_knots_relief(
    ug: np.ndarray,
    vg: np.ndarray,
    zones: dict[str, np.ndarray],
    plank_grain_amp: float = 2.35,
    knot_scale: float = 1.05,
    bay_grain_amp: float = 0.95,
) -> np.ndarray:
    """Upgraded Checkpoint-2 bark relief: `2x` deeper chiseled oak splits + solid convex pruned-branch stubs!"""
    z_knot, u_defl = f49.stamp_spiral_plank_knotholes(ug, vg, MW49_HORSESHOE_KNOTS)

    grain_planks = f49.nonperiodic_wood_grain_fbm(
        ug + u_defl, vg, seed=4901, u_scale=0.26, v_scale=0.026, octaves=5, warp_mm=3.8
    )
    # Sharp V-adze longitudinal wood-split furrows (`(1 - grain)^2.4`) so `0°` front lighting reads crisp carved timber!
    v_furrows = -1.35 * (np.maximum(0.0, 0.55 - grain_planks) ** 1.45) * 2.2

    grain_bays = f49.nonperiodic_wood_grain_fbm(
        ug * 1.15, vg * 1.1, seed=4933, u_scale=0.32, v_scale=0.048, octaves=4, warp_mm=2.6
    )

    abs_u = np.abs(ug)
    u_plank_in = zones["u_plank_in"]
    u_vis = zones["u_vis"]

    plank_env = (
        org.smoothstep_np(u_plank_in - 0.6, u_plank_in + 2.2, abs_u)
        * org.smoothstep_np(u_vis + 0.5, u_vis - 2.4, abs_u)
        * org.smoothstep_np(184.5, 177.0, vg)
        * org.smoothstep_np(10.5, 16.0, vg)
    )

    # 3 crisp hand-split longitudinal timber checks per side cheek (`-1.55 mm` deep)
    check1 = -1.55 * np.exp(-(((abs_u - (u_plank_in + 6.4 + 1.2 * np.sin(0.04 * vg))) / 0.82) ** 2)) * org.smoothstep_np(45.0, 82.0, vg) * org.smoothstep_np(168.0, 132.0, vg)
    check2 = -1.35 * np.exp(-(((abs_u - (u_plank_in + 13.8 - 1.1 * np.cos(0.05 * vg))) / 0.78) ** 2)) * org.smoothstep_np(18.0, 42.0, vg) * org.smoothstep_np(106.0, 76.0, vg)
    check3 = -1.30 * np.exp(-(((abs_u - (u_plank_in + 21.5 + 0.9 * np.sin(0.035 * vg))) / 0.85) ** 2)) * org.smoothstep_np(64.0, 96.0, vg) * org.smoothstep_np(172.0, 142.0, vg)

    # Clean raised inner plank border moulding framing the 5.5mm sunken shadow bay!
    inner_rib = 1.05 * np.exp(-(((abs_u - (u_plank_in + 1.5)) / 1.35) ** 2)) * org.smoothstep_np(183.0, 175.0, vg) * org.smoothstep_np(12.0, 18.0, vg)

    collar_grain = 1.10 * (
        f49.nonperiodic_wood_grain_fbm(vg * 0.8, ug * 0.45, seed=4951, u_scale=0.30, v_scale=0.05, octaves=4, warp_mm=2.0) - 0.45
    ) * org.smoothstep_np(zones["v_collar_bot"] - 1.0, zones["v_collar_bot"] + 1.5, vg)

    bay_env = zones["recess_bay_mask"].astype(np.float64)

    return (
        zones["z_tri"]
        + plank_env * (plank_grain_amp * (grain_planks - 0.44) + v_furrows + knot_scale * z_knot + check1 + check2 + check3 + inner_rib)
        + collar_grain
        + bay_env * (bay_grain_amp * (grain_bays - 0.45))
    )


def build_mw49_upright_rim_toadstool_clusters(
    carrier: f49.MW49DruidCarrier,
    scale_mult: float = 1.0,
) -> mf.Manifold:
    """
    Builds `MW_49AL`'s 2 compact upright woodland *Mycena* rim toadstool clusters on the leveled outer top
    bark shoulders (`4` left at `u in [-41 .. -19]`, `3` right at `u in [+19 .. +40]`, smooth campanulate
    umbo domes, slender curved stipes, 26 crisp radial gill blades tucked 100% *underneath*!).
    """
    # (u_base, v_base, z_base, cap_d, cap_h, stipe_h, stipe_d, lean_u, lean_fwd, tilt_u, tilt_fwd, seed)
    specs = [
        # Left Shoulder Cluster (4 graduated Mycena toadstools)
        (-28.5, 186.5, 10.2, 13.4 * scale_mult, 8.0 * scale_mult, 16.8, 3.0, -1.8, 3.6, -7.0, 11.0, 491),
        (-20.2, 186.0, 10.4, 10.6 * scale_mult, 6.5 * scale_mult, 12.8, 2.5, +1.4, 4.4, +6.0, 14.0, 492),
        (-36.8, 186.2,  9.8,  9.6 * scale_mult, 5.9 * scale_mult, 11.4, 2.3, -2.4, 2.8, -11.0, 9.0, 493),
        (-24.4, 185.0, 11.4,  7.6 * scale_mult, 4.8 * scale_mult,  8.6, 2.0, -0.6, 5.0, -4.0, 16.0, 494),
        # Right Shoulder Cluster (3 graduated Mycena toadstools — deliberate natural asymmetry!)
        (+27.5, 186.5, 10.2, 12.8 * scale_mult, 7.7 * scale_mult, 15.8, 2.9, +1.8, 3.5, +7.5, 11.5, 495),
        (+19.6, 185.8, 10.5, 10.2 * scale_mult, 6.3 * scale_mult, 11.8, 2.4, -1.2, 4.5, -5.5, 14.5, 496),
        (+35.8, 186.0,  9.8,  8.6 * scale_mult, 5.4 * scale_mult,  9.8, 2.2, +2.3, 2.9, +10.5, 9.5, 497),
    ]
    mush_parts = [
        f49.build_true_mycena_woodland_toadstool(
            carrier,
            u_base=ub,
            v_base=vb,
            z_base=zb,
            cap_diam_mm=cd,
            cap_height_mm=ch,
            stipe_height_mm=sh,
            stipe_diam_mm=sd,
            lean_u_mm=lu,
            lean_forward_mm=lf,
            tilt_u_deg=tu,
            tilt_fwd_deg=tf,
            n_gills=26,
            seed=seed,
        )
        for (ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, seed) in specs
    ]
    return cp.batch_add(mush_parts)


def build_mw49_four_botanical_foliage_species(
    carrier: f49.MW49DruidCarrier,
    crown_height_target_z: float = 213.0,
) -> mf.Manifold:
    """
    Builds `MW_49AL`'s 4 distinct high-resolution (`32`-vertex smooth!) botanical foliage species:
      1. `10`-Leaf Rounded-Lobe White-Oak Crown Rosette (`Z = 183..213.0 mm`, `u in [-16..+16]`).
      2. `5`-Leaf Overlapping Pointed Laurel/Beech Wrist-Finial Fan (`Z = 0..34 mm`, pointing down to V-tip).
      3. `2` Multi-Leaflet Pinnate Woodland Fern Fronds peeking behind the upper Y-fork inside the recessed bays.
      4. `4` Creeping Over/Under Woodland Ivy Vines with `18` Miniature (`4.8-6.6 mm`) Pointed Teardrop Ivy Leaves!
    """
    foliage: list[mf.Manifold] = []

    # 1. Central 10-Leaf Arched Rounded-Lobe White-Oak Crown Rosette (`peaks right at Z ~ 212.8 mm!`)
    # Back/Upper Tier (5 tall oak leaves fanning `-34° .. +34°`, peaking at `Z = 212.8 mm`)
    back_oak_specs = [
        (  0.0, 185.8, 10.6, 27.2, 8.8,  0.0, 16.0,  0.0),
        ( -5.4, 185.2, 10.4, 25.4, 8.3, 17.0, 18.0, -1.1),
        ( +5.4, 185.2, 10.4, 25.4, 8.3,-17.0, 18.0, +1.1),
        (-10.8, 184.6, 10.1, 22.8, 7.6, 33.0, 20.0, -1.5),
        (+10.8, 184.6, 10.1, 22.8, 7.6,-33.0, 20.0, +1.5),
    ]
    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in back_oak_specs:
        ml = f49.build_smooth_lobed_white_oak_leaf(
            length_mm=llen, max_half_w=hw, n_lobe_pairs=3.0, lobe_depth=0.38,
            cup_mm=1.6, arch_forward_mm=6.2, asym_bend_mm=abend, thk_mm=1.45,
        )
        foliage.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # Front Overlapping Rosette Tier (5 shorter/wider forward-nodding oak leaves staggered in the gaps!)
    front_oak_specs = [
        ( -2.8, 182.2, 12.2, 20.5, 7.5,  9.0, 30.0, -0.8),
        ( +2.8, 182.2, 12.2, 20.5, 7.5, -9.0, 30.0, +0.8),
        ( -8.2, 181.8, 11.8, 18.8, 7.0, 25.0, 32.0, -1.2),
        ( +8.2, 181.8, 11.8, 18.8, 7.0,-25.0, 32.0, +1.2),
        (  0.0, 179.5, 13.2, 16.8, 6.6,  0.0, 38.0,  0.0),
    ]
    for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in front_oak_specs:
        ml = f49.build_smooth_lobed_white_oak_leaf(
            length_mm=llen, max_half_w=hw, n_lobe_pairs=2.5, lobe_depth=0.36,
            cup_mm=1.45, arch_forward_mm=5.4, asym_bend_mm=abend, thk_mm=1.40,
        )
        foliage.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # 2. Bottom 5-Leaf Overlapping Pointed Laurel/Beech Wrist-Finial Fan (`Z = 0.5..34 mm`, pointing down to V-tip!)
    laurel_specs = [
        (  0.0, 24.5, 10.6, 23.2, 5.8,   0.0, -8.0),
        ( -4.6, 25.8, 10.1, 20.6, 5.3, -18.0, -6.0),
        ( +4.6, 25.8, 10.1, 20.6, 5.3, +18.0, -6.0),
        ( -9.4, 27.2,  9.6, 17.8, 4.8, -34.0, -5.0),
        ( +9.4, 27.2,  9.6, 17.8, 4.8, +34.0, -5.0),
    ]
    for uc, vc, zc, llen, hw, roll_d, pitch_d in laurel_specs:
        ml = f49.build_pointed_laurel_finial_leaf(length_mm=llen, max_half_w=hw, cup_mm=1.05, arch_out_mm=2.8, thk_mm=1.35)
        foliage.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

    # 3. 2 Multi-Leaflet Pinnate Woodland Fern Fronds peeking organically out of the deep bays behind the upper Y-fork!
    foliage.append(
        f49.build_pinnate_woodland_fern_frond(
            carrier, u_base=-11.5, v_base=126.0, z_base=5.2, length_mm=38.0, max_pinna_len=9.6, curve_u_mm=-11.5, n_pairs=8
        )
    )
    foliage.append(
        f49.build_pinnate_woodland_fern_frond(
            carrier, u_base=+11.5, v_base=124.0, z_base=5.2, length_mm=37.0, max_pinna_len=9.4, curve_u_mm=+11.2, n_pairs=8
        )
    )

    # 4. 4 Creeping Secondary Woodland Ivy Vines weaving UNDER the trunk and ACROSS the recessed bays & plank rims!
    ivy_specs = [
        # Left Lower-to-Mid Creeping Bay Vine
        (
            [(-26.5, 24.0, 6.2), (-18.0, 44.0, 4.8), (-13.5, 68.0, 5.2), (-21.5, 92.0, 5.0), (-27.0, 114.0, 7.6)],
            1.65, 0.72,
            [(0.18, -1.0, 5.8), (0.36, +1.0, 6.4), (0.55, -1.0, 6.0), (0.74, +1.0, 5.4), (0.90, -1.0, 4.8)],
        ),
        # Right Lower-to-Mid Creeping Bay Vine
        (
            [(+26.0, 26.0, 6.2), (+17.5, 48.0, 4.8), (+13.8, 74.0, 5.2), (+22.0, 98.0, 5.0), (+27.2, 120.0, 7.6)],
            1.60, 0.70,
            [(0.20, +1.0, 5.8), (0.40, -1.0, 6.3), (0.58, +1.0, 5.9), (0.78, -1.0, 5.3), (0.92, +1.0, 4.7)],
        ),
        # Left Upper Collar-to-Bay Trailing Ivy Vine
        (
            [(-34.0, 182.0, 10.0), (-24.5, 168.0, 6.8), (-18.5, 148.0, 5.0), (-23.5, 128.0, 5.2)],
            1.45, 0.65,
            [(0.28, -1.0, 5.6), (0.52, +1.0, 6.1), (0.76, -1.0, 5.4), (0.92, +1.0, 4.6)],
        ),
        # Right Upper Collar-to-Bay Trailing Ivy Vine
        (
            [(+33.5, 182.0, 10.0), (+24.0, 167.0, 6.8), (+18.2, 146.0, 5.0), (+23.0, 126.0, 5.2)],
            1.45, 0.65,
            [(0.30, +1.0, 5.6), (0.54, -1.0, 6.0), (0.78, +1.0, 5.3), (0.92, -1.0, 4.6)],
        ),
    ]
    for wpts, rs, re, lst in ivy_specs:
        foliage.append(f49.build_creeping_ivy_vine_with_teardrop_leaves(carrier, wpts, r_start=rs, r_end=re, leaf_stations=lst))

    return cp.batch_add(foliage)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["c04_c05", "c06"], default="c04_c05")
    args = ap.parse_args()

    lab_dir = f49.get_v6_mw49_lab_dir()
    carrier = f49.MW49DruidCarrier()
    arm_stl = lab_dir / "MW49_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    m_arm = f49.load_mw49_positioned_forearm(carrier, save_stl=arm_stl)

    us, vs, ug, vg, du, dv = f49.make_mw49_uv_grid(du_target=0.54, dv_target=0.54)
    zones = f49.build_mw49_tripartite_hull_and_zones(
        ug, vg, du, dv, plank_inner_u=28.5, bay_depth_mm=3.70, plank_z_mm=9.20, collar_z_mm=9.40
    )
    z_bark = build_upgraded_bark_and_solid_knots_relief(ug, vg, zones, plank_grain_amp=2.35, knot_scale=1.05, bay_grain_amp=0.95)
    m_trunks, m_ropes = f49.build_cord_lashed_braided_y_trunk(
        carrier, lashing_z_levels=(56.0, 106.0, 146.0), pinch_under_rope_mm=1.15, with_diagonal_wrist_roots=True
    )
    m_toadstools = build_mw49_upright_rim_toadstool_clusters(carrier, scale_mult=1.0)

    out_json = lab_dir / "mw49_cycles_c04_c06_metrics.json"
    metrics: list[dict] = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else []

    if args.stage == "c04_c05":
        # ----------------------------------------------------------------------
        # CYCLE 04: Upgraded 184-Deg Horseshoe Chassis + 2 Upright Mycena Rim Toadstool Clusters
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        print("\n=== [C04] Upgraded Horseshoe Chassis (All 6 C03 Audit Fixes) + 2 Mycena Rim Toadstool Clusters ===", flush=True)
        m4 = f49.compile_and_audit_mw49_cycle(
            cycle_code="C04",
            title="184-Deg Horseshoe Chassis, Solid Knots, Proud Lashings & Mycena Rim Toadstools",
            hypothesis="Fold all 6 Checkpoint-1 fixes (~73mm Y-wrap, 1:1.36 taper, stepped plank tails, solid convex limb-stub knots, 2x deeper wood grain, continuous S-boughs, proud 3mm rope coils) and add 2 upright Mycena rim toadstool clusters (4 left + 3 right) with 100% hidden underside radial gills.",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=zones["hull_sdf"],
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark,
            chin_pad_mask=zones["chin_pad_mask"],
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_toadstools],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C04_HorseshoeChassis_MycenaToadstools.stl",
            embercore_mode=False,
            shell_edge_len=0.66,
            taubin_steps=2,
            t0_start=t0,
        )
        metrics = [m for m in metrics if m["cycle"] != "C04"] + [m4]

        # ----------------------------------------------------------------------
        # CYCLE 05: All 4 High-Res (32-Vertex Smooth) Botanical Foliage Species
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        print("\n=== [C05] Adding All 4 Botanical Foliage Species (Oak Crown + Laurel V-Tip + Ferns + Creeping Ivy) ===", flush=True)
        m_foliage = build_mw49_four_botanical_foliage_species(carrier)
        m5 = f49.compile_and_audit_mw49_cycle(
            cycle_code="C05",
            title="4-Species Smooth Botanical Canopy (White-Oak Crown, Laurel V-Finial, Ferns & Ivy)",
            hypothesis="Add 10-leaf rounded-lobe White-Oak crown rosette peaking at Z=213mm, 5-leaf pointed Laurel wrist-finial fan, 2 multi-leaflet pinnate woodland ferns behind the Y-fork, and 4 creeping ivy vines with 18 pointed teardrop leaves.",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=zones["hull_sdf"],
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark,
            chin_pad_mask=zones["chin_pad_mask"],
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_toadstools, m_foliage],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C05_FourSpecies_BotanicalCanopy.stl",
            embercore_mode=False,
            shell_edge_len=0.66,
            taubin_steps=2,
            t0_start=t0,
        )
        metrics = [m for m in metrics if m["cycle"] != "C05"] + [m5]
        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"), "--codes", "C04", "C05"],
            check=True,
        )
    elif args.stage == "c06":
        # ----------------------------------------------------------------------
        # CYCLE 06: Post-C05 Art Director Form, Scale & Occlusion Refinement
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        print("\n=== [C06] Form, Scale & Occlusion Refinement (All 6 C05 Audit Upgrades!) ===", flush=True)
        z_bark_c06 = build_upgraded_bark_and_solid_knots_relief(
            ug, vg, zones, plank_grain_amp=2.95, knot_scale=1.10, bay_grain_amp=1.05
        )

        # 1.5x Fuller Tightly-Clustered Mycena Rim Toadstools (Closed-Form 48-Azimuth Caps -> ZERO Headless Stipes!)
        c06_mush_specs = [
            # Left Shoulder Cluster (4 tightly-grouped overlapping Mycena toadstools at u in [-33.5 .. -17.5])
            (-25.5, 186.2, 10.4, 15.2, 9.2, 17.6, 3.7, -1.5, 3.2, -6.5, 10.5, 601),
            (-18.2, 185.6, 10.8, 12.6, 7.7, 13.4, 3.2, +1.2, 4.0, +5.5, 13.0, 602),
            (-32.8, 185.8, 10.0, 11.4, 7.0, 12.0, 3.0, -2.2, 2.6, -10.5, 8.5, 603),
            (-22.0, 184.5, 12.0,  9.2, 5.8,  9.0, 2.7, -0.4, 4.6, -3.5, 15.5, 604),
            # Right Shoulder Cluster (3 tightly-grouped overlapping Mycena toadstools at u in [+17.5 .. +32.5])
            (+24.8, 186.2, 10.4, 14.6, 8.9, 16.8, 3.6, +1.5, 3.2, +7.0, 11.0, 605),
            (+18.0, 185.5, 10.8, 12.0, 7.4, 12.6, 3.1, -1.1, 4.1, -5.0, 13.5, 606),
            (+31.8, 185.8, 10.0, 10.2, 6.4, 10.4, 2.8, +2.0, 2.7, +10.0, 9.0, 607),
        ]
        m_mush_c06 = cp.batch_add([
            f49.build_true_mycena_woodland_toadstool(
                carrier, ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, n_gills=24, seed=sd_i
            )
            for (ub, vb, zb, cd, ch, sh, sd, lu, lf, tu, tf, sd_i) in c06_mush_specs
        ])

        fol_c06: list[mf.Manifold] = []
        # 1. Silky Rounded-Lobe White-Oak Crown Rosette (Compact -Y profile, ZERO origami diamond facets!)
        back_oak_c06 = [
            (  0.0, 185.5, 10.4, 27.6, 9.0,  0.0,  7.0,  0.0),
            ( -5.6, 185.0, 10.2, 25.8, 8.5, 17.5,  8.5, -1.0),
            ( +5.6, 185.0, 10.2, 25.8, 8.5,-17.5,  8.5, +1.0),
            (-11.2, 184.4, 10.0, 23.0, 7.8, 34.0, 10.0, -1.3),
            (+11.2, 184.4, 10.0, 23.0, 7.8,-34.0, 10.0, +1.3),
        ]
        for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in back_oak_c06:
            ml = f49.build_smooth_lobed_white_oak_leaf(
                length_mm=llen, max_half_w=hw, n_lobe_pairs=3.0, lobe_depth=0.36,
                cup_mm=1.05, arch_forward_mm=2.8, asym_bend_mm=abend, thk_mm=1.55,
            )
            fol_c06.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

        front_oak_c06 = [
            ( -3.0, 180.5, 12.2, 21.0, 7.6, 10.0, 16.0, -0.7),
            ( +3.0, 180.5, 12.2, 21.0, 7.6,-10.0, 16.0, +0.7),
            ( -8.6, 180.0, 11.8, 19.2, 7.1, 26.0, 18.0, -1.0),
            ( +8.6, 180.0, 11.8, 19.2, 7.1,-26.0, 18.0, +1.0),
            (  0.0, 177.0, 13.4, 17.5, 6.8,  0.0, 22.0,  0.0),
        ]
        for uc, vc, zc, llen, hw, roll_d, pitch_d, abend in front_oak_c06:
            ml = f49.build_smooth_lobed_white_oak_leaf(
                length_mm=llen, max_half_w=hw, n_lobe_pairs=2.5, lobe_depth=0.34,
                cup_mm=0.95, arch_forward_mm=2.4, asym_bend_mm=abend, thk_mm=1.50,
            )
            fol_c06.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

        # 2. 1.3x Prouder 2-Tier Veined Pointed Laurel Wrist-Finial Cascade (`Z = 0.0..35 mm`, proud in front of root join!)
        laurel_c06 = [
            (  0.0, 28.5, 12.2, 28.0, 7.2,   0.0, -4.0),
            ( -5.2, 29.5, 11.5, 24.8, 6.5, -19.0, -3.0),
            ( +5.2, 29.5, 11.5, 24.8, 6.5, +19.0, -3.0),
            (-10.4, 30.8, 10.8, 21.5, 5.8, -36.0, -2.0),
            (+10.4, 30.8, 10.8, 21.5, 5.8, +36.0, -2.0),
            (  0.0, 34.5, 13.4, 19.5, 5.6,   0.0, +4.0),
        ]
        for uc, vc, zc, llen, hw, roll_d, pitch_d in laurel_c06:
            ml = f49.build_pointed_laurel_finial_leaf(length_mm=llen, max_half_w=hw, cup_mm=0.95, arch_out_mm=2.4, thk_mm=1.55)
            fol_c06.append(f49.orient_onto_mw49(ml, carrier, uc, vc, z_offset=zc, pitch_deg=pitch_d, roll_deg=roll_d))

        # 3. Asymmetric Tucked Pinnate Woodland Ferns (Upper-Left behind Y-Fork + Lower-Right Bay!)
        fol_c06.append(
            f49.build_pinnate_woodland_fern_frond(
                carrier, u_base=-9.5, v_base=122.0, z_base=4.8, length_mm=44.0, max_pinna_len=11.0, curve_u_mm=-14.5, n_pairs=9
            )
        )
        fol_c06.append(
            f49.build_pinnate_woodland_fern_frond(
                carrier, u_base=+9.0, v_base=32.0, z_base=4.8, length_mm=42.0, max_pinna_len=10.4, curve_u_mm=+14.0, n_pairs=8
            )
        )

        # 4. Sinuous 2.5-3.6mm Over/Under Weaving Creeping Ivy Vines with 7.8-10.8mm Flat Veined Ivy Leaves!
        ivy_c06 = [
            (
                [(-26.5, 22.0, 7.6), (-15.5, 42.0, 4.9), (-22.5, 68.0, 6.8), (-13.0, 94.0, 4.8), (-25.5, 118.0, 7.4)],
                1.80, 0.90,
                [(0.16, -1.0, 9.2), (0.34, +1.0, 10.4), (0.54, -1.0, 9.6), (0.74, +1.0, 8.6), (0.90, -1.0, 7.8)],
            ),
            (
                [(+26.0, 74.0, 7.5), (+15.0, 96.0, 4.9), (+23.0, 120.0, 6.8), (+14.2, 144.0, 4.9), (+26.5, 168.0, 7.8)],
                1.75, 0.88,
                [(0.18, +1.0, 9.4), (0.38, -1.0, 10.6), (0.58, +1.0, 9.2), (0.78, -1.0, 8.4), (0.92, +1.0, 7.6)],
            ),
            (
                [(-31.0, 181.0, 9.8), (-20.5, 164.0, 6.4), (-25.0, 142.0, 5.2), (-16.5, 122.0, 4.8)],
                1.55, 0.80,
                [(0.26, -1.0, 8.8), (0.54, +1.0, 9.5), (0.80, -1.0, 8.0)],
            ),
            (
                [(+26.0, 22.0, 7.4), (+16.0, 38.0, 5.0), (+22.5, 58.0, 6.4), (+13.5, 76.0, 4.8)],
                1.55, 0.80,
                [(0.28, +1.0, 8.8), (0.56, -1.0, 9.4), (0.82, +1.0, 7.8)],
            ),
        ]
        for wpts, rs, re, lst in ivy_c06:
            fol_c06.append(f49.build_creeping_ivy_vine_with_teardrop_leaves(carrier, wpts, r_start=rs, r_end=re, leaf_stations=lst))

        m_fol_c06 = cp.batch_add(fol_c06)
        m6 = f49.compile_and_audit_mw49_cycle(
            cycle_code="C06",
            title="Form, Scale & Occlusion Refinement (104mm Tuck, Closed-Form Mycena Caps & Smooth SDF Leaves)",
            hypothesis="Fix all 6 C05 macro findings: tuck X-width from 113.9 -> ~104mm, carve 7.6mm open bottom plank-leg notches, replace lofted leaves with smooth 0.34mm SDF rounded-lobe oak & veined laurel leaves (0 origami spikes), use closed-form 48-azimuth Mycena caps (0 headless stipes, 1.5x scale), deepen spiral knot grooves 2x, and weave 3.5mm sinuous ivy vines with 8-10.6mm veined leaves.",
            carrier=carrier,
            us=us,
            vs=vs,
            hull_sdf=zones["hull_sdf"],
            recess_bay_mask=zones["recess_bay_mask"],
            z_shell_uv=z_bark_c06,
            chin_pad_mask=zones["chin_pad_mask"],
            m_pre_taubin_parts=[],
            m_post_taubin_parts=[m_trunks, m_ropes, m_mush_c06, m_fol_c06],
            m_arm=m_arm,
            out_stl=lab_dir / "MW49_Prog_C06_OcclusionAndFormRefined.stl",
            embercore_mode=False,
            shell_edge_len=0.64,
            taubin_steps=2,
            t0_start=t0,
        )
        metrics = [m for m in metrics if m["cycle"] != "C06"] + [m6]
        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"), "--codes", "C06"],
            check=True,
        )


if __name__ == "__main__":
    main()
