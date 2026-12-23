#!/usr/bin/env python3
"""
V10.1 High-Detail Polish Pass (`run_v10_polish.py`)
===================================================
1. Runs `StableNormal (yoso-normal-v1-8-1)` with `data_type='indoor'` (NO BiRefNet tile masking!)
   at **3x3 Tiled Super-Resolution** on BOTH the Dogs Frame and Floral Frame!
2. Tests BOTH pure `StableNormal 3x3` AND `StableNormal 3x3 + Micro-Chisel` (zero-mean high-pass
   fur/petal/vein crispness strictly gated to raised sculpted geometry -> zero plate noise!).
3. Fixes the orientation (`rot_x=90.0`) of our 3 `Hi3DGen` 1.1M-tri hero meshes and renders our
   cached `Hunyuan3D-2.0` GLBs side-by-side for a true apples-to-apples Pillar B comparison!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.hybrid_relief_fusion import render_ortho_clay_0deg
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.config import find_drive_root

from normal_bas_relief import NormalReliefConfig, build_picture_frame_from_normal_relief


DRIVE_ROOT = find_drive_root()
LAB_OUT = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
BENCH_OUT = LAB_OUT / "bench_v10_normal_hi3dgen"
POLISH_OUT = BENCH_OUT / "v10_1_sn3x3_polish"


def render_pair(stl_path: Path, out_dir: Path, prefix: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    p_front = out_dir / f"{prefix}_01_clay_front.png"
    p_34 = out_dir / f"{prefix}_02_clay_34.png"
    p_bronze = out_dir / f"{prefix}_03_bronze_hero.png"
    render_ortho_clay_0deg(stl_path, p_front, width=1040, height=1300, samples=48, bg_white=False)
    with acquire_blender_gpu_lock():
        render_stl(stl_path, p_34, preset="clay", width=1100, height=1100, samples=48, azim_deg=32.0, elev_deg=18.0)
        render_stl(stl_path, p_bronze, preset="weapon_hero", width=1100, height=1100, samples=48, azim_deg=-24.0, elev_deg=14.0)
    return {"clay_front": str(p_front), "clay_34": str(p_34), "bronze": str(p_bronze)}


def render_hero_glb(glb_path: Path, out_stl: Path, out_png: Path, rot_x: float = 90.0, rot_z: float = 0.0) -> str:
    scene = trimesh.load(glb_path)
    if isinstance(scene, trimesh.Scene):
        tm = trimesh.util.concatenate([g for g in scene.geometry.values() if isinstance(g, trimesh.Trimesh)])
    else:
        tm = scene
    if abs(rot_x) > 1e-3:
        tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot_x), [1, 0, 0]))
    if abs(rot_z) > 1e-3:
        tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot_z), [0, 0, 1]))
    # Check if lying down vs upright; center X/Y and put Z_min = 0
    ext = tm.extents
    sc = 100.0 / max(1e-4, float(max(ext[0], ext[2])))
    tm.apply_scale(sc)
    tm.apply_translation([-float(tm.centroid[0]), -float(tm.centroid[1]), -float(tm.bounds[0][2])])
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    tm.export(str(out_stl))
    with acquire_blender_gpu_lock():
        render_stl(out_stl, out_png, preset="clay", width=960, height=960, samples=48, azim_deg=-18.0, elev_deg=12.0)
    return str(out_png)


def main() -> None:
    t0 = time.time()
    POLISH_OUT.mkdir(parents=True, exist_ok=True)
    dogs_ref = BENCH_OUT / "inputs" / "dogs_ref_aligned.png"
    floral_ref = BENCH_OUT / "inputs" / "floral_ref_aligned.png"
    results = {}

    # 1. DOGS — 3x3 Tiled StableNormal (indoor, NO BiRefNet masking!) + Fusion + Micro-Chisel A/B!
    cfg_dogs_sn_pure = NormalReliefConfig(
        backend="fusion",
        global_res=1024,
        tile_grid=3,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=13.5,
        nz_min=0.25,
        slope_cap=2.6,
        macro_slope_weight=0.82,
        detail_slope_weight=1.42,
        detail_split_sigma_mm=3.8,
        poisson_lambda=0.0040,
        depth_prior_strength=0.32,
        bilateral_normal_iters=0,  # Preserve razor-sharp StableNormal fur & eyes!
        micro_chisel_mm=0.0,
        mesh_step_mm=0.31,
    )
    r_d_pure = build_picture_frame_from_normal_relief(
        dogs_ref, POLISH_OUT / "dogs_sn3x3",
        POLISH_OUT / "dogs_sn3x3" / "Dogs_SN3x3_PureNormal.stl",
        cfg=cfg_dogs_sn_pure, pad_px=0,
        add_outer_bezel_mm=(2.8, 4.4), add_inner_bezel_mm=(3.2, 3.8),
        force_extract=True,
    )
    results["dogs_sn3x3_pure"] = {
        **r_d_pure,
        "renders": render_pair(Path(r_d_pure["stl_path"]), POLISH_OUT / "dogs_sn3x3", "Dogs_SN3x3_Pure"),
    }

    # Reuse the cached 3x3 normals immediately (~8s CPU!) with gentle zero-mean micro-fur chisel!
    cfg_dogs_chisel = NormalReliefConfig(**{**cfg_dogs_sn_pure.__dict__, "micro_chisel_mm": 0.52, "micro_chisel_sigma_mm": 1.45})
    r_d_chisel = build_picture_frame_from_normal_relief(
        dogs_ref, POLISH_OUT / "dogs_sn3x3",
        POLISH_OUT / "dogs_sn3x3" / "Dogs_SN3x3_MicroChisel.stl",
        cfg=cfg_dogs_chisel, pad_px=0,
        add_outer_bezel_mm=(2.8, 4.4), add_inner_bezel_mm=(3.2, 3.8),
        force_extract=False,
    )
    results["dogs_sn3x3_chisel"] = {
        **r_d_chisel,
        "renders": render_pair(Path(r_d_chisel["stl_path"]), POLISH_OUT / "dogs_sn3x3", "Dogs_SN3x3_Chisel"),
    }

    # 2. FLORAL — 3x3 Tiled StableNormal (indoor!) + Fusion + Micro-Petal Chisel A/B!
    cfg_floral_sn_pure = NormalReliefConfig(
        backend="fusion",
        global_res=1024,
        tile_grid=3,
        tile_overlap=0.30,
        tile_res=768,
        out_max_dim=1464,
        relief_depth_mm=15.0,
        nz_min=0.22,
        slope_cap=2.8,
        macro_slope_weight=0.80,
        detail_slope_weight=1.55,
        detail_split_sigma_mm=3.6,
        poisson_lambda=0.0036,
        depth_prior_strength=0.34,
        bilateral_normal_iters=0,  # Keep thin sunflower petals & Baroque scrolls razor sharp!
        micro_chisel_mm=0.0,
        mesh_step_mm=0.31,
    )
    r_f_pure = build_picture_frame_from_normal_relief(
        floral_ref, POLISH_OUT / "floral_sn3x3",
        POLISH_OUT / "floral_sn3x3" / "Floral_SN3x3_PureNormal.stl",
        cfg=cfg_floral_sn_pure, pad_px=0,
        add_outer_bezel_mm=(2.8, 4.6), add_inner_bezel_mm=(0.0, 0.0),
        force_extract=True,
    )
    results["floral_sn3x3_pure"] = {
        **r_f_pure,
        "renders": render_pair(Path(r_f_pure["stl_path"]), POLISH_OUT / "floral_sn3x3", "Floral_SN3x3_Pure"),
    }

    cfg_floral_chisel = NormalReliefConfig(**{**cfg_floral_sn_pure.__dict__, "micro_chisel_mm": 0.62, "micro_chisel_sigma_mm": 1.60})
    r_f_chisel = build_picture_frame_from_normal_relief(
        floral_ref, POLISH_OUT / "floral_sn3x3",
        POLISH_OUT / "floral_sn3x3" / "Floral_SN3x3_MicroChisel.stl",
        cfg=cfg_floral_chisel, pad_px=0,
        add_outer_bezel_mm=(2.8, 4.6), add_inner_bezel_mm=(0.0, 0.0),
        force_extract=False,
    )
    results["floral_sn3x3_chisel"] = {
        **r_f_chisel,
        "renders": render_pair(Path(r_f_chisel["stl_path"]), POLISH_OUT / "floral_sn3x3", "Floral_SN3x3_Chisel"),
    }

    # 3. Fix Hi3DGen orientation (rot_x=90.0 -> upright facing -Y!) + Render cached Hunyuan3D-2.0 GLBs!
    hi_dir = BENCH_OUT / "hi3dgen_showdown"
    showdown = {}
    for key, glb, rx, rz in [
        ("hi3dgen_rottie", hi_dir / "hi3dgen_rottie_sitting.glb", 90.0, 0.0),
        ("hi3dgen_golden", hi_dir / "hi3dgen_golden_lying.glb", 90.0, 0.0),
        ("hi3dgen_rose", hi_dir / "hi3dgen_floral_rose.glb", 90.0, 0.0),
        ("hy3d_rottie", LAB_OUT / "hero_sculpts_dogs" / "rottie_sitting_384.glb", 90.0, 0.0),
        ("hy3d_golden", LAB_OUT / "hero_sculpts_dogs" / "golden_lying_384.glb", 90.0, 0.0),
        ("hy3d_rose", LAB_OUT / "hero_sculpts_floral" / "rose_384.glb", 90.0, 0.0),
    ]:
        if glb.is_file():
            showdown[key] = render_hero_glb(glb, hi_dir / f"{key}_fixed.stl", hi_dir / f"{key}_fixed_clay.png", rx, rz)
            print(f"[showdown] Rendered {key} from {glb.name}")
        else:
            print(f"[showdown] MISSING: {glb}")

    results["hi3dgen_showdown_fixed"] = showdown
    results["elapsed_s"] = round(time.time() - t0, 1)
    (POLISH_OUT / "polish_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n=== V10.1 POLISH COMPLETE in {results['elapsed_s']}s ===")


if __name__ == "__main__":
    main()
