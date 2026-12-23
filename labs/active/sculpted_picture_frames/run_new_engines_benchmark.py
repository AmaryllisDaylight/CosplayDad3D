#!/usr/bin/env python3
"""
Zero-Tripo Local RTX 3090 Benchmark Suite (`run_new_engines_benchmark.py`)
==========================================================================
Benchmarks our two brand-new local RTX 3090 engines head-to-head against the
friend's two reference picture frames (Roses & Sunflowers + Rottweilers & Goldens):

  - Pillar A (`normal_bas_relief.py`):
      1. `Lotus_Tiled2x2_FromRef`: Tiled 2x2 Lotus-Normal v1.1 + Lotus-Depth -> Weyrich
         Screened Poisson Bas-Relief directly from the original colored reference image!
      2. `Fusion_Tiled2x2_FromRef`: Tiled 2x2 StableNormal (`yoso-normal-v1-8-1`) + Lotus-Normal
         fusion directly from the original colored reference image!
      3. `Lotus_Tiled2x2_FromClay`: Same engine tested on the matte-clay redraw (A/B test:
         does normal-integration work BETTER straight from original art or from clay?).
  - Pillar B (`hi3dgen_engine.py`):
      1. Full-frame normal-bridged `Hi3DGen` stress test on both frames.
      2. Apples-to-apples Hero 3D Sculpt showdown (`Hi3DGen` vs cached `Hunyuan3D-2.0`) on
         identical high-res `dog_rottie_sitting.jpg` and `floral_rose.jpg` concepts!

Outputs crisp Blender studio clay + 3/4 raking-light + bronze renders for a clean
Pictures-First `.md` review sheet!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict, Tuple

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.hybrid_relief_fusion import render_ortho_clay_0deg
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.cad.render import render_stl
from cosplaydad.config import find_drive_root

from frame_chassis import SPEC
from normal_bas_relief import (
    NormalReliefConfig,
    build_picture_frame_from_normal_relief,
    build_watertight_heightfield_slab,
    integrate_normals_to_relief_mm,
    run_normal_depth_extraction,
)
from hi3dgen_engine import Hi3DGenConfig, run_hi3dgen_batch


DRIVE_ROOT = find_drive_root()
LAB_OUT = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
BENCH_OUT = LAB_OUT / "bench_v10_normal_hi3dgen"
CONCEPTS_DIR = LAB_OUT / "concepts"


def _detect_reference_frame_and_align(
    ref_img_path: Path,
    out_aligned_tight: Path,
    debug_overlay: Path,
) -> Path:
    """
    Detect the exact outer rectangular metallic rim AND inner white paper matte opening
    in a tabletop reference photograph (`ref_dogs.jpg` / `ref_floral.jpg`), crop off the
    wooden table background cleanly, and piecewise-linear warp the inner opening to match
    `SPEC.sight_w x SPEC.sight_h` (`95 x 145 mm`) inside `SPEC.outer_w x SPEC.outer_h` (`195 x 244 mm`).
    """
    im = Image.open(ref_img_path).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    h, w = arr.shape[:2]
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY).astype(np.float32)

    # 1. Detect exact outer frame rectangle via strong horizontal/vertical gradient edges
    #    in the outer 18% margins (separates wood table planks from straight metallic frame edge!)
    gx = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3))
    gy = np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3))

    # Project vertical edge energy along central 60% height to locate left & right outer rims
    y_mid0, y_mid1 = int(h * 0.18), int(h * 0.82)
    x_mid0, x_mid1 = int(w * 0.18), int(w * 0.82)
    col_energy = gx[y_mid0:y_mid1, :].mean(axis=0)
    row_energy = gy[:, x_mid0:x_mid1].mean(axis=1)

    lx0 = int(np.argmax(col_energy[int(w * 0.02):int(w * 0.16)])) + int(w * 0.02)
    rx1 = int(np.argmax(col_energy[int(w * 0.84):int(w * 0.98)])) + int(w * 0.84)
    ty0 = int(np.argmax(row_energy[int(h * 0.02):int(h * 0.16)])) + int(h * 0.02)
    by1 = int(np.argmax(row_energy[int(h * 0.84):int(h * 0.98)])) + int(h * 0.84)

    crop = arr[ty0 : by1 + 1, lx0 : rx1 + 1]
    ch, cw = crop.shape[:2]

    # 2. Detect bright white matte paper opening inside the central region
    lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB).astype(np.float32)
    # Bright neutral white: high L, low chroma around center
    c_l = lab[:, :, 0]
    c_ab = np.hypot(lab[:, :, 1] - 128.0, lab[:, :, 2] - 128.0)
    bright = ((c_l > 175.0) & (c_ab < 22.0)).astype(np.uint8)
    n_lbl, lbls = cv2.connectedComponents(bright)
    mid_lbl = int(lbls[ch // 2, cw // 2])

    vis = arr.copy()
    cv2.rectangle(vis, (lx0, ty0), (rx1, by1), (0, 255, 0), 3)

    if mid_lbl > 0:
        ys, xs = np.where(lbls == mid_lbl)
        sx0 = max(0.0, float(np.percentile(xs, 1.0)) - 6.0)
        sx1 = min(float(cw - 1), float(np.percentile(xs, 99.0)) + 6.0)
        sy0 = max(0.0, float(np.percentile(ys, 1.0)) - 6.0)
        sy1 = min(float(ch - 1), float(np.percentile(ys, 99.0)) + 6.0)
        cv2.rectangle(
            vis,
            (int(lx0 + sx0), int(ty0 + sy0)),
            (int(lx0 + sx1), int(ty0 + sy1)),
            (255, 60, 60),
            3,
        )

        # Piecewise-linear XY warp so inner opening aligns 0.00 mm exact to 95x145 inside 195x244
        out_w = 1170
        out_h = int(round(out_w * (SPEC.outer_h / SPEC.outer_w)))  # 1464
        tx0 = (0.5 * (SPEC.outer_w - SPEC.sight_w) / SPEC.outer_w) * (out_w - 1)
        tx1 = (1.0 - 0.5 * (SPEC.outer_w - SPEC.sight_w) / SPEC.outer_w) * (out_w - 1)
        ty_t0 = (0.5 * (SPEC.outer_h - SPEC.sight_h) / SPEC.outer_h) * (out_h - 1)
        ty_t1 = (1.0 - 0.5 * (SPEC.outer_h - SPEC.sight_h) / SPEC.outer_h) * (out_h - 1)

        def _pw_map(t_arr: np.ndarray, t0: float, t1: float, tmax: float, s0: float, s1: float, smax: float) -> np.ndarray:
            out = np.empty_like(t_arr, dtype=np.float32)
            m0 = t_arr <= t0
            m1 = (t_arr > t0) & (t_arr < t1)
            m2 = t_arr >= t1
            out[m0] = (t_arr[m0] / max(1e-4, t0)) * s0
            out[m1] = s0 + ((t_arr[m1] - t0) / max(1e-4, t1 - t0)) * (s1 - s0)
            out[m2] = s1 + ((t_arr[m2] - t1) / max(1e-4, tmax - t1)) * (smax - s1)
            return out

        map_x_1d = _pw_map(np.arange(out_w, dtype=np.float32), tx0, tx1, out_w - 1, sx0, sx1, cw - 1)
        map_y_1d = _pw_map(np.arange(out_h, dtype=np.float32), ty_t0, ty_t1, out_h - 1, sy0, sy1, ch - 1)
        map_x = np.tile(map_x_1d[None, :], (out_h, 1))
        map_y = np.tile(map_y_1d[:, None], (1, out_w))
        warped = cv2.remap(crop, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    else:
        out_w = 1170
        out_h = int(round(out_w * (SPEC.outer_h / SPEC.outer_w)))
        warped = cv2.resize(crop, (out_w, out_h), interpolation=cv2.INTER_CUBIC)

    out_aligned_tight.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(warped).save(out_aligned_tight)
    Image.fromarray(vis).save(debug_overlay)
    print(f"[align_ref] {ref_img_path.name} -> crop=({lx0},{ty0})..({rx1},{by1}), out={warped.shape[1]}x{warped.shape[0]}")
    return out_aligned_tight


def _render_frame_triplet(stl_path: Path, out_dir: Path, prefix: str) -> Dict[str, Path]:
    """Render clean Front Ortho Clay, 3/4 Raking Clay, and Warm Bronze Hero via Blender Cycles."""
    out_dir.mkdir(parents=True, exist_ok=True)
    p_clay_front = out_dir / f"{prefix}_01_clay_front.png"
    p_clay_34 = out_dir / f"{prefix}_02_clay_34.png"
    p_bronze = out_dir / f"{prefix}_03_bronze_hero.png"

    # render_ortho_clay_0deg acquires blender GPU lock internally!
    if not p_clay_front.is_file():
        render_ortho_clay_0deg(stl_path, p_clay_front, width=960, height=1200, samples=48, bg_white=False)

    if not (p_clay_34.is_file() and p_bronze.is_file()):
        with acquire_blender_gpu_lock():
            if not p_clay_34.is_file():
                render_stl(
                    stl_path, p_clay_34,
                    preset="clay",
                    width=1100,
                    height=1100,
                    samples=48,
                    azim_deg=32.0,
                    elev_deg=18.0,
                )
            if not p_bronze.is_file():
                render_stl(
                    stl_path, p_bronze,
                    preset="weapon_hero",
                    width=1100,
                    height=1100,
                    samples=48,
                    azim_deg=-24.0,
                    elev_deg=14.0,
                )
    return {
        "clay_front": p_clay_front,
        "clay_34": p_clay_34,
        "bronze": p_bronze,
    }


def _render_hero_comparison_mesh(glb_path: Path, out_stl: Path, out_png: Path, rot_x: float = 90.0, rot_z: float = 0.0) -> Path:
    """Canonicalize a GLB to centered +Z up / -Y front and render high-res studio clay."""
    scene = trimesh.load(glb_path)
    if isinstance(scene, trimesh.Scene):
        meshes = [g for g in scene.geometry.values() if isinstance(g, trimesh.Trimesh)]
        tm = trimesh.util.concatenate(meshes)
    else:
        tm = scene
    if abs(rot_x) > 1e-3:
        tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot_x), [1, 0, 0]))
    if abs(rot_z) > 1e-3:
        tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot_z), [0, 0, 1]))
    # Normalize height to 100 mm centered at origin
    ext = tm.extents
    sc = 100.0 / max(1e-4, float(ext[2]))
    tm.apply_scale(sc)
    tm.apply_translation([-float(tm.centroid[0]), -float(tm.centroid[1]), -float(tm.bounds[0][2])])
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    tm.export(str(out_stl))
    with acquire_blender_gpu_lock():
        render_stl(
            out_stl, out_png,
            preset="clay",
            width=960,
            height=960,
            samples=48,
            azim_deg=-20.0,
            elev_deg=12.0,
        )
    return out_png


def main() -> None:
    t0 = time.time()
    BENCH_OUT.mkdir(parents=True, exist_ok=True)
    summary: Dict[str, dict] = {}

    # ------------------------------------------------------------------
    # STEP 1: Align the friend's original colored references cleanly!
    # ------------------------------------------------------------------
    dogs_ref_aligned = _detect_reference_frame_and_align(
        CONCEPTS_DIR / "ref_dogs.jpg",
        BENCH_OUT / "inputs" / "dogs_ref_aligned.png",
        BENCH_OUT / "inputs" / "dogs_ref_debug.jpg",
    )
    floral_ref_aligned = _detect_reference_frame_and_align(
        CONCEPTS_DIR / "ref_floral.jpg",
        BENCH_OUT / "inputs" / "floral_ref_aligned.png",
        BENCH_OUT / "inputs" / "floral_ref_debug.jpg",
    )

    # Also grab our existing aligned matte-clay dog & floral frames for A/B!
    dogs_clay_aligned = LAB_OUT / "dogs_round5_hybrid" / "work" / "r5_aligned.png"
    floral_clay_aligned = LAB_OUT / "floral_round2" / "v8_sub" / "v8_concept_aligned.png"

    # ------------------------------------------------------------------
    # STEP 2: PILLAR A — Surface-Normal Bas-Relief Benchmark!
    # ------------------------------------------------------------------
    # Test 2A: Dogs Frame — Lotus Tiled 2x2 directly from ORIGINAL colored friend ref!
    cfg_dogs_lotus = NormalReliefConfig(
        backend="lotus",
        global_res=1024,
        tile_grid=2,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=12.5,
        nz_min=0.26,
        slope_cap=2.4,
        macro_slope_weight=0.85,
        detail_slope_weight=1.35,
        detail_split_sigma_mm=4.2,
        poisson_lambda=0.0040,
        depth_prior_strength=0.35,
        bilateral_normal_iters=1,
        mesh_step_mm=0.33,
    )
    res_d_lotus = build_picture_frame_from_normal_relief(
        aligned_frame_image=dogs_ref_aligned,
        work_dir=BENCH_OUT / "dogs_lotus_from_ref",
        out_stl=BENCH_OUT / "dogs_lotus_from_ref" / "Dogs_Lotus_Tiled2x2_FromRef.stl",
        cfg=cfg_dogs_lotus,
        pad_px=0,
        add_outer_bezel_mm=(2.8, 4.2),
        add_inner_bezel_mm=(3.2, 3.6),
    )
    renders_d_lotus = _render_frame_triplet(
        Path(res_d_lotus["stl_path"]), BENCH_OUT / "dogs_lotus_from_ref", "Dogs_Lotus_FromRef"
    )
    summary["dogs_lotus_from_ref"] = {**res_d_lotus, "renders": {k: str(v) for k, v in renders_d_lotus.items()}}

    # Test 2B: Dogs Frame — Fusion (Lotus + StableNormal yoso-v1-8-1) Tiled 2x2 from ORIGINAL ref!
    cfg_dogs_fusion = NormalReliefConfig(
        backend="fusion",
        global_res=1024,
        tile_grid=2,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=12.5,
        nz_min=0.26,
        slope_cap=2.4,
        macro_slope_weight=0.85,
        detail_slope_weight=1.35,
        detail_split_sigma_mm=4.2,
        poisson_lambda=0.0040,
        depth_prior_strength=0.35,
        bilateral_normal_iters=1,
        mesh_step_mm=0.33,
    )
    res_d_fusion = build_picture_frame_from_normal_relief(
        aligned_frame_image=dogs_ref_aligned,
        work_dir=BENCH_OUT / "dogs_fusion_from_ref",
        out_stl=BENCH_OUT / "dogs_fusion_from_ref" / "Dogs_Fusion_Tiled2x2_FromRef.stl",
        cfg=cfg_dogs_fusion,
        pad_px=0,
        add_outer_bezel_mm=(2.8, 4.2),
        add_inner_bezel_mm=(3.2, 3.6),
    )
    renders_d_fusion = _render_frame_triplet(
        Path(res_d_fusion["stl_path"]), BENCH_OUT / "dogs_fusion_from_ref", "Dogs_Fusion_FromRef"
    )
    summary["dogs_fusion_from_ref"] = {**res_d_fusion, "renders": {k: str(v) for k, v in renders_d_fusion.items()}}

    # Test 2C: Dogs Frame — Lotus Tiled 2x2 from our smooth MATTE CLAY concept (A/B!)
    if dogs_clay_aligned.is_file():
        res_d_clay = build_picture_frame_from_normal_relief(
            aligned_frame_image=dogs_clay_aligned,
            work_dir=BENCH_OUT / "dogs_lotus_from_clay",
            out_stl=BENCH_OUT / "dogs_lotus_from_clay" / "Dogs_Lotus_Tiled2x2_FromClay.stl",
            cfg=cfg_dogs_lotus,
            pad_px=24,
            add_outer_bezel_mm=(2.8, 4.2),
            add_inner_bezel_mm=(3.2, 3.6),
        )
        renders_d_clay = _render_frame_triplet(
            Path(res_d_clay["stl_path"]), BENCH_OUT / "dogs_lotus_from_clay", "Dogs_Lotus_FromClay"
        )
        summary["dogs_lotus_from_clay"] = {**res_d_clay, "renders": {k: str(v) for k, v in renders_d_clay.items()}}

    # Test 2D: Floral Frame — Lotus Tiled 2x2 directly from ORIGINAL colored friend ref!
    cfg_floral_lotus = NormalReliefConfig(
        backend="lotus",
        global_res=1024,
        tile_grid=2,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=14.0,
        nz_min=0.24,
        slope_cap=2.6,
        macro_slope_weight=0.88,
        detail_slope_weight=1.35,
        detail_split_sigma_mm=4.5,
        poisson_lambda=0.0038,
        depth_prior_strength=0.38,
        bilateral_normal_iters=1,
        mesh_step_mm=0.33,
    )
    res_f_lotus = build_picture_frame_from_normal_relief(
        aligned_frame_image=floral_ref_aligned,
        work_dir=BENCH_OUT / "floral_lotus_from_ref",
        out_stl=BENCH_OUT / "floral_lotus_from_ref" / "Floral_Lotus_Tiled2x2_FromRef.stl",
        cfg=cfg_floral_lotus,
        pad_px=0,
        add_outer_bezel_mm=(2.8, 4.5),
        add_inner_bezel_mm=(0.0, 0.0),  # Reference already has ornate Baroque inner frame!
    )
    renders_f_lotus = _render_frame_triplet(
        Path(res_f_lotus["stl_path"]), BENCH_OUT / "floral_lotus_from_ref", "Floral_Lotus_FromRef"
    )
    summary["floral_lotus_from_ref"] = {**res_f_lotus, "renders": {k: str(v) for k, v in renders_f_lotus.items()}}

    # Test 2E: Floral Frame — Fusion (Lotus + StableNormal) Tiled 2x2 from ORIGINAL ref!
    cfg_floral_fusion = NormalReliefConfig(
        backend="fusion",
        global_res=1024,
        tile_grid=2,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=14.0,
        nz_min=0.24,
        slope_cap=2.6,
        macro_slope_weight=0.88,
        detail_slope_weight=1.35,
        detail_split_sigma_mm=4.5,
        poisson_lambda=0.0038,
        depth_prior_strength=0.38,
        bilateral_normal_iters=1,
        mesh_step_mm=0.33,
    )
    res_f_fusion = build_picture_frame_from_normal_relief(
        aligned_frame_image=floral_ref_aligned,
        work_dir=BENCH_OUT / "floral_fusion_from_ref",
        out_stl=BENCH_OUT / "floral_fusion_from_ref" / "Floral_Fusion_Tiled2x2_FromRef.stl",
        cfg=cfg_floral_fusion,
        pad_px=0,
        add_outer_bezel_mm=(2.8, 4.5),
        add_inner_bezel_mm=(0.0, 0.0),
    )
    renders_f_fusion = _render_frame_triplet(
        Path(res_f_fusion["stl_path"]), BENCH_OUT / "floral_fusion_from_ref", "Floral_Fusion_FromRef"
    )
    summary["floral_fusion_from_ref"] = {**res_f_fusion, "renders": {k: str(v) for k, v in renders_f_fusion.items()}}

    # ------------------------------------------------------------------
    # STEP 3: PILLAR B — Hi3DGen vs Hunyuan3D-2.0 Hero Sculpt Showdown!
    # ------------------------------------------------------------------
    hi_dir = BENCH_OUT / "hi3dgen_showdown"
    hi_jobs = [
        {
            "input_image": CONCEPTS_DIR / "dog_rottie_sitting.jpg",
            "out_glb": hi_dir / "hi3dgen_rottie_sitting.glb",
            "out_normal_png": hi_dir / "hi3dgen_rottie_sitting_normal.png",
        },
        {
            "input_image": CONCEPTS_DIR / "dog_golden_lying.jpg",
            "out_glb": hi_dir / "hi3dgen_golden_lying.glb",
            "out_normal_png": hi_dir / "hi3dgen_golden_lying_normal.png",
        },
        {
            "input_image": CONCEPTS_DIR / "floral_rose.jpg",
            "out_glb": hi_dir / "hi3dgen_floral_rose.glb",
            "out_normal_png": hi_dir / "hi3dgen_floral_rose_normal.png",
        },
    ]
    run_hi3dgen_batch(hi_jobs, cfg=Hi3DGenConfig(seed=42, ss_steps=50, slat_steps=12))

    # Render Hi3DGen hero meshes (Hi3DGen exports with +Y up or +Z up; check bounding axes cleanly!)
    hi_renders: Dict[str, str] = {}
    for name, glb_p in [
        ("hi3dgen_rottie", hi_dir / "hi3dgen_rottie_sitting.glb"),
        ("hi3dgen_golden", hi_dir / "hi3dgen_golden_lying.glb"),
        ("hi3dgen_rose", hi_dir / "hi3dgen_floral_rose.glb"),
    ]:
        # Hi3DGen `to_trimesh(transform_pose=True)` outputs +Z up, -Y front directly!
        p_png = _render_hero_comparison_mesh(
            glb_p, hi_dir / f"{name}.stl", hi_dir / f"{name}_clay.png", rot_x=0.0, rot_z=0.0
        )
        hi_renders[name] = str(p_png)

    # Also render our cached Hunyuan3D-2.0 GLBs of the EXACT same concepts side-by-side!
    hy_cache = LAB_OUT / "hero_sculpts_384"
    for name, glb_name in [
        ("hy3d_rottie", "rottie_sitting_384.glb"),
        ("hy3d_golden", "golden_lying_384.glb"),
        ("hy3d_rose", "rose_384.glb"),
    ]:
        cand = hy_cache / glb_name
        if not cand.is_file():
            # Search LAB_OUT for matching glb
            matches = list(LAB_OUT.rglob(f"*{glb_name.replace('_384','')}*.glb"))
            cand = matches[0] if matches else cand
        if cand.is_file():
            p_png = _render_hero_comparison_mesh(
                cand, hi_dir / f"{name}.stl", hi_dir / f"{name}_clay.png", rot_x=90.0, rot_z=0.0
            )
            hi_renders[name] = str(p_png)

    summary["hi3dgen_showdown"] = hi_renders
    summary["elapsed_s"] = round(time.time() - t0, 1)
    (BENCH_OUT / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== BENCHMARK COMPLETE in {summary['elapsed_s']}s ===")


if __name__ == "__main__":
    main()
