#!/usr/bin/env python3
"""
AutoLab V8 Benchmark Runner — Iterating Tools #1, #2, #3 Against Hand-Coded R06 Champion (8.2 Pro)
==================================================================================================
Runs end-to-end 2D-to-3D generation, watertight QA, exact 0-deg Ortho Clay & 3-panel Audit renders,
Tool #2 Interior Shading/Edge Diff, and Silhouette CV Diff on every V8 iteration!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import compare_stl_to_concept

from cosplaydad.cad.parts.hybrid_relief_fusion import (
    ReliefProjectionConfig,
    build_watertight_bilateral_relief_slab,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.labs.autolab.interior_diff import compare_interior_relief

CONCEPT_IMG = Path(
    r"C:/Users/TUFGaming/.gemini/antigravity/brain/6e5ef6d6-191f-40c9-87b7-945ea625b5ba/.user_uploaded/media_1797888558778_420ad46e.jpg"
)
BAND_NAMES = ["B1_Pommel_0_20%", "B2_Grip_20_40%", "B3_Guard_40_60%", "B4_MidBlade_60_80%", "B5_Tip_80_100%"]


def get_dirs() -> Dict[str, Path]:
    drive = find_drive_root()
    v7 = drive / "06_Parametric_Suites/18_AutoLab_Gothic_Reliquary_Dagger"
    v8 = drive / "06_Parametric_Suites/19_AutoLab_V8_2D_To_3D_Tools"
    d = {
        "v7": v7,
        "v8": v8,
        "r01_stl": v7 / "01_Rounds/R01/Gothic_Reliquary_Dagger_R01.stl",
        "r06_stl": v7 / "03_Champion_Deliverables/Gothic_Reliquary_Dagger_Champion.stl",
        "runs": v8 / "02_V8_Runs",
        "judge": v8 / "03_Blind_Judge",
    }
    for k in ("runs", "judge"):
        d[k].mkdir(parents=True, exist_ok=True)
    return d


def render_and_audit(tag: str, stl_path: Path, out_dir: Path, samples: int = 36) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    audit_img = out_dir / f"{tag}_Audit3Panel.png"
    edge_img = out_dir / f"{tag}_EdgeClay90.png"
    ortho_img = out_dir / f"{tag}_OrthoClay0.png"
    sil_diff = out_dir / f"{tag}_SilDiff.jpg"
    int_diff = out_dir / f"{tag}_InteriorDiff.jpg"

    with acquire_blender_gpu_lock():
        render_weapon_batch(
            [
                {"stl": stl_path, "out": audit_img, "preset": "weapon_audit", "width": 1800, "height": 900, "samples": samples},
                {"stl": stl_path, "out": edge_img, "preset": "weapon_clay", "width": 600, "height": 1000, "samples": max(24, samples - 8), "azim_deg": 90.0, "elev_deg": 0.0},
            ],
            samples=samples,
        )
    render_ortho_clay_0deg(stl_path, ortho_img, width=750, height=1000, samples=samples, bg_white=True)

    sil_m = compare_stl_to_concept(
        stl_path=stl_path,
        concept_img_path=CONCEPT_IMG,
        flip_v=False,
        clay_render_path=audit_img,
        out_diff_img=sil_diff,
        title=f"{tag} — Silhouette CV",
        view_axis="Y",
        allow_mirror_x=False,
    )
    int_m = compare_interior_relief(
        clay_front_img=ortho_img,
        concept_img_path=CONCEPT_IMG,
        out_diagnostic_img=int_diff,
        title=f"{tag} — Interior Relief CV",
        band_names=BAND_NAMES,
    )
    print(
        f"[{tag}] Sil-IoU={sil_m['silhouette_iou']:.2f}% | "
        f"Interior={int_m['composite_interior_score']:.2f}/100 "
        f"(SSIM={int_m['interior_ssim_pct']:.1f}%, NCC={int_m['cavity_ncc_pct']:.1f}%, "
        f"EdgeF1={int_m['edge_f1_pct']:.1f}%, Grad={int_m['grad_orient_sim_pct']:.1f}%, "
        f"E={int_m['relief_energy_ratio']:.2f}x) | "
        f"Worst={int_m['worst_band'].get('band')}({int_m['worst_band'].get('score')})",
        flush=True,
    )
    res = {
        "tag": tag,
        "stl": str(stl_path),
        "audit_img": str(audit_img),
        "edge_img": str(edge_img),
        "ortho_img": str(ortho_img),
        "sil_diff": str(sil_diff),
        "int_diff": str(int_diff),
        "sil_metrics": sil_m,
        "int_metrics": int_m,
    }
    (out_dir / f"{tag}_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def run_v8_r1(samples: int = 36) -> None:
    dirs = get_dirs()

    # 1. Extract Tool #1 V2 Relief (2.9s cached ONNX!)
    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=6.2,
            chassis_relief_mm=4.4,
            edge_taper_mm=1.4,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R1_Relief_Diag.jpg",
    )
    print(f"[Tool #1] Extracted relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    # 2. Baseline R06 Champion under exact 0-deg Ortho Clay (apples-to-apples benchmark!)
    r06_dir = dirs["runs"] / "Baseline_R06"
    r06_sum = render_and_audit("Baseline_R06", dirs["r06_stl"], r06_dir, samples=samples)

    # 3. V8_R1A: Parametric R01 Macro Chassis + Tool #1 Relief Projection + Junction Fillets!
    v8a_dir = dirs["runs"] / "V8_R1A_ChassisFusion"
    v8a_dir.mkdir(parents=True, exist_ok=True)
    v8a_stl = v8a_dir / "V8_R1A_ChassisFusion.stl"
    proj_res = project_relief_onto_chassis_stl(
        chassis_stl=dirs["r01_stl"],
        relief_data=relief,
        out_stl=v8a_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=0.52,
            remesh_iters=4,
            feature_deg=28.0,
            relief_gain=1.12,
            front_normal_lo=0.22,
            front_normal_hi=0.65,
            min_core_half_y_mm=0.95,
            min_thick_retain_frac=0.35,
            edge_protect_mm=1.6,
            blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 5.0},
            zone_overrides=[
                {"z_min": 60.0, "z_max": 176.0, "x_abs_max": 23.0, "gain": 1.05, "radial_wrap": True},
                {"z_min": 176.0, "z_max": 225.0, "x_abs_max": 26.0, "gain": 1.25, "radial_wrap": False},
            ],
            fillet_smooth_iters=2,
            junction_crease_fillet_iters=2,
            max_tris=520_000,
        ),
    )
    print(f"[V8_R1A] Build+QA in {proj_res['total_s']}s: pass={proj_res['qa']['qa_pass']} tris={proj_res['qa']['triangles']:,} topo={proj_res['qa']['open_edges']}/{proj_res['qa']['nonmanifold_edges']}/{proj_res['qa']['degenerate_tris']}/{proj_res['qa']['islands']}", flush=True)
    v8a_sum = render_and_audit("V8_R1A_ChassisFusion", v8a_stl, v8a_dir, samples=samples)
    v8a_sum["build_qa"] = proj_res
    (v8a_dir / "V8_R1A_ChassisFusion_summary.json").write_text(json.dumps(v8a_sum, indent=2), encoding="utf-8")

    # 4. V8_R1B: Zero-Chassis Instant 2D-to-3D Bilateral Slab (0 lines of custom dagger CAD!)
    v8b_dir = dirs["runs"] / "V8_R1B_ZeroChassisSlab"
    v8b_dir.mkdir(parents=True, exist_ok=True)
    v8b_stl = v8b_dir / "V8_R1B_ZeroChassisSlab.stl"
    slab_res = build_watertight_bilateral_relief_slab(
        relief_data=relief,
        out_stl=v8b_stl,
        base_half_thick_mm=2.8,
        bilateral=True,
        target_edge_mm=0.58,
        max_tris=440_000,
        relief_gain=1.05,
    )
    print(f"[V8_R1B] Zero-Chassis Slab in {slab_res['elapsed_s']}s: pass={slab_res['qa']['qa_pass']} tris={slab_res['qa']['triangles']:,} topo={slab_res['qa']['open_edges']}/{slab_res['qa']['nonmanifold_edges']}/{slab_res['qa']['degenerate_tris']}/{slab_res['qa']['islands']}", flush=True)
    v8b_sum = render_and_audit("V8_R1B_ZeroChassisSlab", v8b_stl, v8b_dir, samples=samples)
    v8b_sum["build_qa"] = slab_res
    (v8b_dir / "V8_R1B_ZeroChassisSlab_summary.json").write_text(json.dumps(v8b_sum, indent=2), encoding="utf-8")


def run_v8_r2(samples: int = 36) -> None:
    """V8 Round 2: Pre-Subdivided Uniform Mesh (fixes rose window/slab diagonal slivers!) + Deeper Ridge-Locked Relief!"""
    dirs = get_dirs()
    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=5.4,
            w_ch_poisson=0.22,
            w_ch_mid=0.42,
            w_ch_fine=0.36,
            edge_taper_mm=1.25,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R2_Relief_Diag.jpg",
    )
    print(f"[Tool #1 V2] Extracted deeper relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    # V8_R2A: Uniform Pre-Subdivided R01 Chassis + Deeper Ridge-Locked Relief + Inward Radial Grip Wrap!
    v8a_dir = dirs["runs"] / "V8_R2A_ChassisFusion"
    v8a_dir.mkdir(parents=True, exist_ok=True)
    v8a_stl = v8a_dir / "V8_R2A_ChassisFusion.stl"
    proj_res = project_relief_onto_chassis_stl(
        chassis_stl=dirs["r01_stl"],
        relief_data=relief,
        out_stl=v8a_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=0.44,
            remesh_iters=4,
            feature_deg=28.0,
            relief_gain=1.22,
            front_normal_lo=0.22,
            front_normal_hi=0.65,
            min_core_half_y_mm=0.95,
            min_thick_retain_frac=0.32,
            edge_protect_mm=1.4,
            blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.8},
            zone_overrides=[
                {"z_min": 60.0, "z_max": 176.0, "x_abs_max": 23.0, "gain": 1.15, "radial_wrap": True},
                {"z_min": 176.0, "z_max": 225.0, "x_abs_max": 26.0, "gain": 1.32, "radial_wrap": False},
            ],
            fillet_smooth_iters=1,
            fillet_lambda=0.22,
            fillet_mu=-0.23,
            junction_crease_fillet_iters=2,
            max_tris=640_000,
        ),
    )
    print(
        f"[V8_R2A] Build+QA in {proj_res['total_s']}s (edge={proj_res['eff_edge_mm']}mm): "
        f"pass={proj_res['qa']['qa_pass']} tris={proj_res['qa']['triangles']:,} "
        f"topo={proj_res['qa']['open_edges']}/{proj_res['qa']['nonmanifold_edges']}/{proj_res['qa']['degenerate_tris']}/{proj_res['qa']['islands']}",
        flush=True,
    )
    v8a_sum = render_and_audit("V8_R2A_ChassisFusion", v8a_stl, v8a_dir, samples=samples)
    v8a_sum["build_qa"] = proj_res
    (v8a_dir / "V8_R2A_ChassisFusion_summary.json").write_text(json.dumps(v8a_sum, indent=2), encoding="utf-8")

    # V8_R2B: Uniform Pre-Subdivided Zero-Chassis Instant 2D-to-3D Bilateral Slab!
    v8b_dir = dirs["runs"] / "V8_R2B_ZeroChassisSlab"
    v8b_dir.mkdir(parents=True, exist_ok=True)
    v8b_stl = v8b_dir / "V8_R2B_ZeroChassisSlab.stl"
    slab_res = build_watertight_bilateral_relief_slab(
        relief_data=relief,
        out_stl=v8b_stl,
        base_half_thick_mm=2.6,
        bilateral=True,
        target_edge_mm=0.48,
        max_tris=520_000,
        relief_gain=1.18,
    )
    print(
        f"[V8_R2B] Zero-Chassis Slab in {slab_res['elapsed_s']}s (edge={slab_res['eff_edge_mm']}mm): "
        f"pass={slab_res['qa']['qa_pass']} tris={slab_res['qa']['triangles']:,} "
        f"topo={slab_res['qa']['open_edges']}/{slab_res['qa']['nonmanifold_edges']}/{slab_res['qa']['degenerate_tris']}/{slab_res['qa']['islands']}",
        flush=True,
    )
    v8b_sum = render_and_audit("V8_R2B_ZeroChassisSlab", v8b_stl, v8b_dir, samples=samples)
    v8b_sum["build_qa"] = slab_res
    (v8b_dir / "V8_R2B_ZeroChassisSlab_summary.json").write_text(json.dumps(v8b_sum, indent=2), encoding="utf-8")


def _build_true3d_hybrid_chassis(out_stl: Path) -> Path:
    """
    Build a clean, structural 3D architectural base chassis (reusing R01/R02 macro pieces):
      - True 3D blade with crisp flat beveled edges & clean recessed lancet bay floor
      - Deeper 3D square bell towers (`Y = +/-9.6mm`) with crisp 3D side-wall lancet doorways
      - Deeper central shrine (`Y = +/-11.6mm`) & smooth curved quillon arms (`Y = +/-6.2mm`)
      - Smooth 3D octagonal grip & faceted spire pommel (ready for silky bilateral-filtered 360 wrap!)
    Zero hand-coded front tracery, zero hand-coded rose petals, zero hand-coded blade crosses!
    """
    dagger_dir = Path(__file__).resolve().parents[1] / "gothic_reliquary_dagger_autolab_rd"
    if str(dagger_dir) not in sys.path:
        sys.path.insert(0, str(dagger_dir))
    import manifold3d as mf
    import gothic_reliquary_autolab as gra
    from cosplaydad.cad.libs import dagger_geometry as dg
    from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold

    # Deeper 3D tower with crisp recessed OUTER SIDE lancet doorway (so 90-deg edge view looks rich!)
    xc = 77.2
    corbel = (
        dg.revolve_profile_rz([(0.0, 209.2), (2.4, 211.0), (5.8, 213.8), (8.2, 215.6), (11.2, 217.0), (0.0, 217.0)], segs=4)
        .rotate([0.0, 0.0, 45.0]).scale([1.08, 1.18, 1.0]).translate([xc, 0.0, 0.0])
    )
    balc = mf.Manifold.cube([19.2, 21.4, 3.8], center=True).translate([xc, 0.0, 218.6])
    balc_s = mf.Manifold.cube([17.6, 19.6, 2.0], center=True).translate([xc, 0.0, 221.0])
    body = mf.Manifold.cube([16.8, 19.0, 28.0], center=True).translate([xc, 0.0, 234.5])
    # Carve crisp true 3D side-wall lancet doorway (+X outer face) for 90-deg edge realism!
    l_side = [(u, 221.2 + v) for u, v in gra.make_pointed_arch_poly_2d(hw=4.8, h_straight=17.0, h_total=24.2, n_arc=8)]
    cut_side = dg.make_beveled_xz_cutter(l_side, half_depth_y=3.8, bevel_out=0.5, bevel_y=0.9).rotate([0.0, 0.0, -90.0]).translate([xc + 8.6, 0.0, 0.0])
    body_c = dg.batch_diff(body, [cut_side])
    gable = mf.Manifold.extrude(mf.CrossSection([[(xc - 8.6, 247.0), (xc + 8.6, 247.0), (xc, 260.0)]]), 19.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 9.5, 0.0])
    t_parts = [corbel, balc, balc_s, body_c, gable]
    for dx in (-7.6, 7.6):
        for dy in (-8.5, 8.5):
            t_parts.append(
                dg.revolve_profile_rz([(0.0, 244.0), (1.75, 244.0), (1.80, 253.5), (1.15, 257.5), (0.35, 262.8), (0.0, 263.6)], segs=4)
                .rotate([0.0, 0.0, 45.0]).translate([xc + dx, dy, 0.0])
            )
    t_parts.append(dg.revolve_profile_rz([(0.0, 250.0), (5.8, 251.0), (4.7, 258.0), (2.7, 268.0), (1.1, 277.2), (0.0, 278.0)], segs=8).translate([xc, 0.0, 0.0]))
    t_parts.append(mf.Manifold.cylinder(6.6, 0.95, 0.70, circular_segments=12).translate([xc, 0.0, 276.4]))
    t_parts.append(mf.Manifold.cylinder(5.4, 0.78, 0.78, circular_segments=12).rotate([0.0, 90.0, 0.0]).translate([xc - 2.7, 0.0, 279.8]))
    t_parts.append(mf.Manifold.sphere(1.25, circular_segments=14).translate([xc, 0.0, 279.8]))
    tr = dg.batch_union(t_parts)
    towers = dg.batch_union([tr, dg.mirror_x(tr)])

    # Richer central shrine (scale Y slightly thicker so 90-deg hub reads commanding!)
    shrine = gra.build_central_shrine_r01().scale([1.0, 1.12, 1.0])
    arms = gra.build_curved_arms_r01().scale([1.0, 1.12, 1.0])
    # Clean blade with true 3D razor bevels (NO interior hand-coded tracery — let Tool #1 sculpt it!)
    blade = gra.build_blade_r01(fuller_depth_frac=0.0)
    m = dg.batch_union([gra.build_pommel_r01(), gra.build_grip_r01(), shrine, arms, towers, blade])
    bb = m.bounding_box()
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(m, out_stl, keep_largest_island=True, max_tris=60_000)
    return out_stl


def run_v8_r3(samples: int = 36) -> None:
    """
    V8 Round 3: Rolling-Guidance Plane Flattening + Nyquist Anti-Aliasing + SIGGRAPH Bilateral
    Face-Normal Mesh Filtering + 4x Faster Remesh!
    Compares:
      - V8_R3A_PureR01_V3:        Bare R01 macro chassis + V3 anti-chatter tools
      - V8_R3B_True3DHybrid_V3:   Richer 3D tower-side/shrine chassis + V3 anti-chatter tools
    """
    dirs = get_dirs()
    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=5.6,
            w_ch_poisson=0.22,
            w_ch_mid=0.44,
            w_ch_fine=0.34,
            edge_taper_mm=1.25,
            rolling_guidance_iters=3,
            rolling_sigma_s_px=3.0,
            rolling_sigma_r=0.058,
            nyquist_aa_mm=0.32,
            cavity_contrast_gamma=1.18,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R3_Relief_Diag.jpg",
    )
    print(f"[Tool #1 V3] Extracted plane-flattened relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    common_cfg = ReliefProjectionConfig(
        target_edge_mm=0.45,
        remesh_iters=3,
        feature_deg=28.0,
        relief_gain=1.24,
        front_normal_lo=0.22,
        front_normal_hi=0.65,
        min_core_half_y_mm=0.95,
        min_thick_retain_frac=0.34,
        edge_protect_mm=1.4,
        blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.9},
        zone_overrides=[
            # Slightly gentler inward grip wrap so 90-deg side view stays clean & sculptural (not crushed/gritty!)
            {"z_min": 60.0, "z_max": 176.0, "x_abs_max": 23.0, "gain": 0.92, "radial_wrap": True},
            {"z_min": 176.0, "z_max": 225.0, "x_abs_max": 26.0, "gain": 1.32, "radial_wrap": False},
        ],
        bilateral_normal_iters=6,
        bilateral_vertex_iters=9,
        bilateral_sigma_s_mm=1.45,
        bilateral_sigma_n=0.38,
        fillet_smooth_iters=0,
        junction_crease_fillet_iters=2,
        max_tris=620_000,
    )

    # Branch A: Pure R01 Macro Chassis + V3 Anti-Chatter Tools
    v8a_dir = dirs["runs"] / "V8_R3A_PureR01_V3"
    v8a_dir.mkdir(parents=True, exist_ok=True)
    v8a_stl = v8a_dir / "V8_R3A_PureR01_V3.stl"
    res_a = project_relief_onto_chassis_stl(dirs["r01_stl"], relief, v8a_stl, cfg=common_cfg)
    print(
        f"[V8_R3A] Build+QA in {res_a['total_s']}s (remesh={res_a['remesh_s']}s, edge={res_a['eff_edge_mm']}mm): "
        f"pass={res_a['qa']['qa_pass']} tris={res_a['qa']['triangles']:,} "
        f"topo={res_a['qa']['open_edges']}/{res_a['qa']['nonmanifold_edges']}/{res_a['qa']['degenerate_tris']}/{res_a['qa']['islands']}",
        flush=True,
    )
    sum_a = render_and_audit("V8_R3A_PureR01_V3", v8a_stl, v8a_dir, samples=samples)
    sum_a["build_qa"] = res_a
    (v8a_dir / "V8_R3A_PureR01_V3_summary.json").write_text(json.dumps(sum_a, indent=2), encoding="utf-8")

    # Branch B: True-3D Architectural Hybrid Chassis (carved side tower doorways + deeper hub) + V3 Anti-Chatter Tools
    v8b_dir = dirs["runs"] / "V8_R3B_True3DHybrid_V3"
    v8b_dir.mkdir(parents=True, exist_ok=True)
    hyb_chassis = _build_true3d_hybrid_chassis(v8b_dir / "True3DHybrid_BaseChassis.stl")
    v8b_stl = v8b_dir / "V8_R3B_True3DHybrid_V3.stl"
    res_b = project_relief_onto_chassis_stl(hyb_chassis, relief, v8b_stl, cfg=common_cfg)
    print(
        f"[V8_R3B] Build+QA in {res_b['total_s']}s (remesh={res_b['remesh_s']}s, edge={res_b['eff_edge_mm']}mm): "
        f"pass={res_b['qa']['qa_pass']} tris={res_b['qa']['triangles']:,} "
        f"topo={res_b['qa']['open_edges']}/{res_b['qa']['nonmanifold_edges']}/{res_b['qa']['degenerate_tris']}/{res_b['qa']['islands']}",
        flush=True,
    )
    sum_b = render_and_audit("V8_R3B_True3DHybrid_V3", v8b_stl, v8b_dir, samples=samples)
    sum_b["build_qa"] = res_b
    (v8b_dir / "V8_R3B_True3DHybrid_V3_summary.json").write_text(json.dumps(sum_b, indent=2), encoding="utf-8")


def run_v8_r5(samples: int = 36) -> None:
    """
    V8 Round 5 — Calibrated Sweet-Spot Synthesis (combining R3C's 8.4/8.1 clean craftsmanship
    with R4's chiseled 90-deg blade taper + 2x faster regional adaptive 0.38mm remeshing):
      1. Tool #1 V5 Gradient-Gated Edge-Only Morphological Shock (`edge_gate = p72..p92`) + Flat-Bay Polish:
         Razor-steep Gothic rose/cross/arch walls with ZERO flat-plane mottling or blade pitting!
      2. Tool #3 V5 Thickness-Proportional Soft Relief Limiter (`ratio=0.62`):
         Thin tapered blade stays sleek & un-mottled while thick central shrine carves deeply!
      3. Clean grip wrap (`gain=0.84`) + gentle collar blend (`collar_min_weight=0.40`) +
         empirically optimal SIGGRAPH Bilateral Normal Filter (`4/6, sigma_s=1.15, sigma_n=0.25`)!
    """
    dirs = get_dirs()
    v4_chassis = dirs["runs"] / "V8_R4_ShockAdaptive_V4/True3DHybrid_V4_Chassis.stl"
    if not v4_chassis.exists():
        v4_chassis = _build_true3d_hybrid_chassis(dirs["runs"] / "V8_R5_GatedShock_V5/True3DHybrid_BaseChassis.stl")

    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=6.2,
            w_ch_poisson=0.22,
            w_ch_mid=0.42,
            w_ch_fine=0.36,
            edge_taper_mm=1.20,
            rolling_guidance_iters=3,
            rolling_sigma_s_px=2.8,
            rolling_sigma_r=0.052,
            nyquist_aa_mm=0.26,
            cavity_contrast_gamma=1.18,
            shock_iters=2,
            shock_dt=0.22,
            shock_eps=0.045,
            shock_edge_pct_lo=72.0,
            shock_edge_pct_hi=92.0,
            flat_polish_strength=0.38,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R5_Relief_Diag.jpg",
    )
    print(f"[Tool #1 V5] Extracted gated-shock relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    v5_dir = dirs["runs"] / "V8_R5_GatedShock_V5"
    v5_dir.mkdir(parents=True, exist_ok=True)
    v5_stl = v5_dir / "V8_R5_GatedShock_V5.stl"
    res = project_relief_onto_chassis_stl(
        chassis_stl=v4_chassis,
        relief_data=relief,
        out_stl=v5_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=0.90,
            remesh_iters=3,
            hero_remesh_edge_mm=0.37,
            hero_remesh_cond="(abs(fny) > 0.24) || (z0 >= 58 && z0 <= 176)",
            hero_remesh_iters=3,
            feature_deg=26.0,
            relief_gain=1.26,
            front_normal_lo=0.22,
            front_normal_hi=0.64,
            min_core_half_y_mm=0.85,
            min_thick_retain_frac=0.36,
            max_relief_to_thick_ratio=0.64,
            edge_protect_mm=1.35,
            blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.8},
            protect_z_bands=[(84.0, 93.0), (129.0, 136.0), (171.0, 179.0)],
            collar_min_weight=0.42,
            zone_overrides=[
                # Clean architectural pommel skirt + finials
                {"z_min": 42.0, "z_max": 86.0, "x_abs_max": 24.0, "gain": 1.24, "radial_wrap": False},
                # Clean 360-deg Gothic grip arcades WITHOUT dark trenching!
                {"z_min": 86.0, "z_max": 175.0, "x_abs_max": 22.0, "gain": 0.84, "radial_wrap": True},
                # Deep chiseled central rose window + secondary rosette!
                {"z_min": 175.0, "z_max": 226.0, "x_abs_max": 28.0, "gain": 1.38, "radial_wrap": False},
                # Crisp curved quillon blind arches + twin spire gables!
                {"z_min": 195.0, "z_max": 285.0, "x_abs_max": 95.0, "gain": 1.30, "radial_wrap": False},
            ],
            bilateral_normal_iters=4,
            bilateral_vertex_iters=6,
            bilateral_sigma_s_mm=1.15,
            bilateral_sigma_n=0.25,
            fillet_smooth_iters=0,
            junction_crease_fillet_iters=2,
            max_tris=650_000,
        ),
    )
    print(
        f"[V8_R5] Build+QA in {res['total_s']}s (remesh={res['remesh_s']}s, hero_edge={res['eff_edge_mm']}mm): "
        f"pass={res['qa']['qa_pass']} tris={res['qa']['triangles']:,} "
        f"topo={res['qa']['open_edges']}/{res['qa']['nonmanifold_edges']}/{res['qa']['degenerate_tris']}/{res['qa']['islands']}",
        flush=True,
    )
    sum_5 = render_and_audit("V8_R5_GatedShock_V5", v5_stl, v5_dir, samples=samples)
    sum_5["build_qa"] = res
    (v5_dir / "V8_R5_GatedShock_V5_summary.json").write_text(json.dumps(sum_5, indent=2), encoding="utf-8")


def run_v8_r5b(samples: int = 36) -> None:
    """
    V8 Round 5B — Linear-Knee Thickness Limiter + Gated Shock + Crisp 3/5 Bilateral Sweet Spot!
    Preserves 100% of V8_R5's mirror-clean Steel Macro & razor 90-deg taper while restoring
    full 0.62-0.72x architectural relief punch across blade, grip, guard, and pommel!
    """
    dirs = get_dirs()
    v4_chassis = dirs["runs"] / "V8_R4_ShockAdaptive_V4/True3DHybrid_V4_Chassis.stl"
    if not v4_chassis.exists():
        v4_chassis = _build_true3d_hybrid_chassis(dirs["runs"] / "V8_R5B_LinearKnee_V5/True3DHybrid_BaseChassis.stl")

    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=6.7,
            w_ch_poisson=0.22,
            w_ch_mid=0.42,
            w_ch_fine=0.36,
            edge_taper_mm=1.15,
            rolling_guidance_iters=3,
            rolling_sigma_s_px=2.6,
            rolling_sigma_r=0.050,
            nyquist_aa_mm=0.24,
            cavity_contrast_gamma=1.22,
            shock_iters=2,
            shock_dt=0.24,
            shock_eps=0.042,
            shock_edge_pct_lo=70.0,
            shock_edge_pct_hi=90.0,
            flat_polish_strength=0.22,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R5B_Relief_Diag.jpg",
    )
    print(f"[Tool #1 V5.1] Extracted linear-knee relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    v5b_dir = dirs["runs"] / "V8_R5B_LinearKnee_V5"
    v5b_dir.mkdir(parents=True, exist_ok=True)
    v5b_stl = v5b_dir / "V8_R5B_LinearKnee_V5.stl"
    res = project_relief_onto_chassis_stl(
        chassis_stl=v4_chassis,
        relief_data=relief,
        out_stl=v5b_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=0.90,
            remesh_iters=3,
            hero_remesh_edge_mm=0.36,
            hero_remesh_cond="(abs(fny) > 0.24) || (z0 >= 58 && z0 <= 176)",
            hero_remesh_iters=3,
            feature_deg=26.0,
            relief_gain=1.34,
            front_normal_lo=0.22,
            front_normal_hi=0.62,
            min_core_half_y_mm=0.80,
            min_thick_retain_frac=0.34,
            max_relief_to_thick_ratio=0.82,
            edge_protect_mm=1.30,
            blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.6},
            protect_z_bands=[(84.0, 93.0), (129.0, 136.0), (171.0, 179.0)],
            collar_min_weight=0.46,
            zone_overrides=[
                {"z_min": 42.0, "z_max": 86.0, "x_abs_max": 24.0, "gain": 1.32, "radial_wrap": False},
                {"z_min": 86.0, "z_max": 175.0, "x_abs_max": 22.0, "gain": 0.96, "radial_wrap": True},
                {"z_min": 175.0, "z_max": 226.0, "x_abs_max": 28.0, "gain": 1.46, "radial_wrap": False},
                {"z_min": 195.0, "z_max": 285.0, "x_abs_max": 95.0, "gain": 1.38, "radial_wrap": False},
            ],
            bilateral_normal_iters=3,
            bilateral_vertex_iters=5,
            bilateral_sigma_s_mm=1.05,
            bilateral_sigma_n=0.24,
            fillet_smooth_iters=0,
            junction_crease_fillet_iters=2,
            max_tris=660_000,
        ),
    )
    print(
        f"[V8_R5B] Build+QA in {res['total_s']}s (remesh={res['remesh_s']}s, hero_edge={res['eff_edge_mm']}mm): "
        f"pass={res['qa']['qa_pass']} tris={res['qa']['triangles']:,} "
        f"topo={res['qa']['open_edges']}/{res['qa']['nonmanifold_edges']}/{res['qa']['degenerate_tris']}/{res['qa']['islands']}",
        flush=True,
    )
    sum_5b = render_and_audit("V8_R5B_LinearKnee_V5", v5b_stl, v5b_dir, samples=samples)
    sum_5b["build_qa"] = res
    (v5b_dir / "V8_R5B_LinearKnee_V5_summary.json").write_text(json.dumps(sum_5b, indent=2), encoding="utf-8")


def run_v8_r6(samples: int = 36) -> None:
    """
    V8 Round 6 — Final Calibrated Peak unifying Flash (8.7 on R5B) + Senior Pro (wanted +15% deeper
    front-ortho Gothic relief depth without losing R5B's sleek 90-deg distal taper or satin Steel Macro!).
    Targets Relief Energy ~ 0.63-0.68x (sweet spot above R3C's 0.57x and well below R4's noisy 0.86x!).
    """
    dirs = get_dirs()
    v4_chassis = dirs["runs"] / "V8_R4_ShockAdaptive_V4/True3DHybrid_V4_Chassis.stl"
    if not v4_chassis.exists():
        v4_chassis = _build_true3d_hybrid_chassis(dirs["runs"] / "V8_R6_FinalPeak_V5/True3DHybrid_BaseChassis.stl")

    t0 = time.time()
    relief = extract_sculpted_relief(
        CONCEPT_IMG,
        cfg=ReliefExtractionConfig(
            target_height_mm=460.0,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=7.4,
            w_ch_poisson=0.22,
            w_ch_mid=0.42,
            w_ch_fine=0.36,
            edge_taper_mm=1.10,
            rolling_guidance_iters=3,
            rolling_sigma_s_px=2.5,
            rolling_sigma_r=0.048,
            nyquist_aa_mm=0.22,
            cavity_contrast_gamma=1.24,
            shock_iters=2,
            shock_dt=0.25,
            shock_eps=0.042,
            shock_edge_pct_lo=68.0,
            shock_edge_pct_hi=88.0,
            flat_polish_strength=0.16,
        ),
        out_diagnostic_img=dirs["runs"] / "V8_R6_Relief_Diag.jpg",
    )
    print(f"[Tool #1 V6] Extracted calibrated peak relief in {time.time()-t0:.2f}s: {relief['meta']}", flush=True)

    v6_dir = dirs["runs"] / "V8_R6_FinalPeak_V5"
    v6_dir.mkdir(parents=True, exist_ok=True)
    v6_stl = v6_dir / "V8_R6_FinalPeak_V5.stl"
    res = project_relief_onto_chassis_stl(
        chassis_stl=v4_chassis,
        relief_data=relief,
        out_stl=v6_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=0.90,
            remesh_iters=3,
            hero_remesh_edge_mm=0.35,
            hero_remesh_cond="(abs(fny) > 0.24) || (z0 >= 58 && z0 <= 176)",
            hero_remesh_iters=3,
            feature_deg=26.0,
            relief_gain=1.46,
            front_normal_lo=0.22,
            front_normal_hi=0.60,
            min_core_half_y_mm=0.78,
            min_thick_retain_frac=0.32,
            max_relief_to_thick_ratio=0.92,
            edge_protect_mm=1.25,
            blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.5},
            protect_z_bands=[(84.0, 93.0), (129.0, 136.0), (171.0, 179.0)],
            collar_min_weight=0.52,
            zone_overrides=[
                {"z_min": 42.0, "z_max": 86.0, "x_abs_max": 24.0, "gain": 1.44, "radial_wrap": False},
                {"z_min": 86.0, "z_max": 175.0, "x_abs_max": 22.0, "gain": 1.06, "radial_wrap": True},
                {"z_min": 175.0, "z_max": 226.0, "x_abs_max": 28.0, "gain": 1.56, "radial_wrap": False},
                {"z_min": 195.0, "z_max": 285.0, "x_abs_max": 95.0, "gain": 1.48, "radial_wrap": False},
            ],
            bilateral_normal_iters=3,
            bilateral_vertex_iters=5,
            bilateral_sigma_s_mm=1.00,
            bilateral_sigma_n=0.22,
            fillet_smooth_iters=0,
            junction_crease_fillet_iters=2,
            max_tris=680_000,
        ),
    )
    print(
        f"[V8_R6] Build+QA in {res['total_s']}s (remesh={res['remesh_s']}s, hero_edge={res['eff_edge_mm']}mm): "
        f"pass={res['qa']['qa_pass']} tris={res['qa']['triangles']:,} "
        f"topo={res['qa']['open_edges']}/{res['qa']['nonmanifold_edges']}/{res['qa']['degenerate_tris']}/{res['qa']['islands']}",
        flush=True,
    )
    sum_6 = render_and_audit("V8_R6_FinalPeak_V5", v6_stl, v6_dir, samples=samples)
    sum_6["build_qa"] = res
    (v6_dir / "V8_R6_FinalPeak_V5_summary.json").write_text(json.dumps(sum_6, indent=2), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R6", choices=["R1", "R2", "R3", "R5", "R5B", "R6"])
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args()
    if args.round == "R1":
        run_v8_r1(samples=args.samples)
    elif args.round == "R2":
        run_v8_r2(samples=args.samples)
    elif args.round == "R3":
        run_v8_r3(samples=args.samples)
    elif args.round == "R5":
        run_v8_r5(samples=args.samples)
    elif args.round == "R5B":
        run_v8_r5b(samples=args.samples)
    else:
        run_v8_r6(samples=args.samples)
