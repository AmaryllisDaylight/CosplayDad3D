#!/usr/bin/env python3
"""
Dog Breed Frame (Rottweilers & Golden Retrievers) — 3-Engine AutoLab Shoot-Out
==============================================================================
Builds, audits (`0/0/0/1` watertight), renders 4-panel honest studio sheets, and builds
an un-anchored BLIND SHUFFLED 3-way tournament sheet comparing:
  - Engine 1 (`V8_ReliefFusion`)   : AutoLab V8 2D-to-3D Relief Fusion on full clay concept
  - Engine 2 (`V9_FullFrame_Hy3D`) : AutoLab V9 RTX 3090 Hunyuan3D-2 full-frame + CAD surgery
  - Engine 3 (`V9_Modular_Kitbash`): AutoLab V9 per-dog 384^3 6-pose breed kitbash
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.judge import compose_blind_tournament_sheet
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, build_frame_chassis
from frame_engines import (
    _decimate_manifold_if_heavy,
    build_engine1_v8_relief,
    build_engine2_v9_fullframe,
    ensure_hero_sculpt_glb,
    load_hero_relief_plaque,
    place_on_frame_deck,
    render_frame_audit_sheet,
)

LAB_DRIVE = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
CONCEPTS = LAB_DRIVE / "concepts"
HERO_CACHE = LAB_DRIVE / "hero_sculpts_dogs"
OUT_DIR = LAB_DRIVE / "dogs_shootout"


def build_dogs_engine3_modular(out_stl: Path, work_dir: Path) -> Dict[str, Any]:
    """
    Engine 3 (`V9_Modular_Kitbash`):
    Sculpt 6 individual high-resolution (384^3) breed reliefs on RTX 3090 (Golden Retriever
    lying/sitting/puppy + Rottweiler lying/sitting/puppy), slice into printable high-relief
    plaques, and compose lovingly around all 4 borders of our precision 4x6" FrameChassis!
    """
    t0 = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    HERO_CACHE.mkdir(parents=True, exist_ok=True)

    # 1. Ensure all 6 isolated 384^3 RTX 3090 dog sculpts exist (cached for instant layout tuning!)
    glb_gl = ensure_hero_sculpt_glb(CONCEPTS / "dog_golden_lying.jpg", HERO_CACHE / "golden_lying_384.glb", seed=42)
    glb_gs = ensure_hero_sculpt_glb(CONCEPTS / "dog_golden_sitting.jpg", HERO_CACHE / "golden_sitting_384.glb", seed=42)
    glb_gp = ensure_hero_sculpt_glb(CONCEPTS / "dog_golden_puppy.jpg", HERO_CACHE / "golden_puppy_384.glb", seed=42)
    glb_rl = ensure_hero_sculpt_glb(CONCEPTS / "dog_rottie_lying.jpg", HERO_CACHE / "rottie_lying_384.glb", seed=42)
    glb_rs = ensure_hero_sculpt_glb(CONCEPTS / "dog_rottie_sitting.jpg", HERO_CACHE / "rottie_sitting_384.glb", seed=42)
    glb_rp = ensure_hero_sculpt_glb(CONCEPTS / "dog_rottie_puppy.jpg", HERO_CACHE / "rottie_puppy_384.glb", seed=42)

    # Load canonical reusable high-relief plaques (55% front half sliced cleanly flat on rear!)
    p_gl = load_hero_relief_plaque(glb_gl, target_w_mm=62.0, relief_depth_mm=15.0, front_slice_frac=0.56, max_tris=38_000)
    p_gs = load_hero_relief_plaque(glb_gs, target_h_mm=48.0, relief_depth_mm=14.5, front_slice_frac=0.56, max_tris=36_000)
    p_gp = load_hero_relief_plaque(glb_gp, target_w_mm=38.0, relief_depth_mm=13.0, front_slice_frac=0.56, max_tris=30_000)
    p_rl = load_hero_relief_plaque(glb_rl, target_w_mm=54.0, relief_depth_mm=14.5, front_slice_frac=0.56, max_tris=38_000)
    p_rs = load_hero_relief_plaque(glb_rs, target_h_mm=46.0, relief_depth_mm=14.0, front_slice_frac=0.56, max_tris=36_000)
    p_rp = load_hero_relief_plaque(glb_rp, target_w_mm=34.0, relief_depth_mm=12.5, front_slice_frac=0.56, max_tris=30_000)

    def _inst(base: mf.Manifold, x: float, z: float, scale: float = 1.0, depth_scale: float = 1.0,
              rot_deg: float = 0.0, mirror_x: bool = False, y_lift: float = 0.0) -> mf.Manifold:
        m = base
        if mirror_x:
            m = m.mirror([1.0, 0.0, 0.0])
        if abs(scale - 1.0) > 1e-4 or abs(depth_scale - 1.0) > 1e-4:
            m = m.scale([scale, depth_scale, scale])
        if abs(rot_deg) > 1e-3:
            m = m.rotate([0.0, rot_deg, 0.0])
        return place_on_frame_deck(m, x, z, y_lift_mm=y_lift, spec=SPEC)

    dogs: List[mf.Manifold] = [
        # --- TOP BORDER (Z ~ 218 mm) ---
        _inst(p_gl, -61.0, 217.0, scale=1.02, depth_scale=1.02, mirror_x=False, y_lift=0.6),  # Top-Left Golden Lying
        _inst(p_rl,  -9.0, 217.5, scale=0.86, depth_scale=1.00, mirror_x=False, y_lift=0.5),  # Top-Center-Left Rottie Lying
        _inst(p_gp, +29.0, 217.0, scale=1.00, depth_scale=0.98, mirror_x=False, y_lift=0.4),  # Top-Center-Right Golden Puppy
        _inst(p_rl, +70.0, 216.5, scale=0.82, depth_scale=0.96, mirror_x=True,  y_lift=0.4),  # Top-Right Rottie Resting

        # --- LEFT BORDER (X ~ -72 mm) ---
        _inst(p_rs, -72.5, 169.0, scale=0.96, depth_scale=1.00, mirror_x=False, y_lift=0.5),  # Upper-Left Rottie Sitting
        _inst(p_rl, -72.0, 128.0, scale=0.76, depth_scale=0.96, mirror_x=False, y_lift=0.4),  # Mid-Upper-Left Rottie Lying
        _inst(p_gl, -72.0,  94.0, scale=0.72, depth_scale=0.96, mirror_x=False, y_lift=0.4),  # Mid-Lower-Left Golden Lying
        _inst(p_rs, -72.5,  58.0, scale=0.92, depth_scale=0.98, mirror_x=True,  y_lift=0.5),  # Lower-Left Rottie Sitting

        # --- RIGHT BORDER (X ~ +72 mm) ---
        _inst(p_gs, +72.5, 168.0, scale=0.98, depth_scale=1.02, mirror_x=False, y_lift=0.5),  # Upper-Right Golden Sitting
        _inst(p_rs, +72.5, 124.0, scale=0.96, depth_scale=1.00, mirror_x=True,  y_lift=0.5),  # Mid-Right Rottie Sitting
        _inst(p_gl, +72.0,  86.0, scale=0.70, depth_scale=0.94, mirror_x=True,  y_lift=0.4),  # Lower-Mid-Right Golden Lying
        _inst(p_gp, +72.0,  69.0, scale=0.66, depth_scale=0.90, mirror_x=True,  y_lift=0.8),  # Nestled Golden Puppy
        _inst(p_rl, +72.0,  49.0, scale=0.76, depth_scale=0.96, mirror_x=True,  y_lift=0.4),  # Lower-Right Rottie Lying

        # --- BOTTOM BORDER (Z ~ 25 mm) ---
        _inst(p_rl, -64.0,  24.5, scale=1.06, depth_scale=1.04, mirror_x=False, y_lift=0.6),  # Bottom-Left Rottie Lying
        _inst(p_gp, -24.0,  26.5, scale=0.88, depth_scale=0.96, mirror_x=True,  y_lift=0.4),  # Bottom-Mid-Left Golden Puppy
        _inst(p_rp,  +1.0,  23.5, scale=0.94, depth_scale=0.98, mirror_x=False, y_lift=0.5),  # Bottom-Center Rottie Puppy
        _inst(p_rl, +29.0,  24.5, scale=0.82, depth_scale=0.98, mirror_x=True,  y_lift=0.4),  # Bottom-Mid-Right Rottie Lying
        _inst(p_gl, +66.0,  24.5, scale=0.96, depth_scale=1.02, mirror_x=True,  y_lift=0.6),  # Bottom-Right Golden Lying
    ]

    pack = mf.Manifold.batch_boolean(dogs, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 32.0, SPEC.outer_h - 0.8],
        center=False,
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 28.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h],
        center=False,
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    pack_clean = (pack ^ clip_outer) - cut_sight

    chassis = build_frame_chassis(
        SPEC,
        include_outer_rim=True,
        include_inner_rim=True,
        include_keyholes=True,
        outer_rim_h=4.6,
        inner_rim_h=4.6,
    )
    combined = chassis + pack_clean
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))

    combined = _decimate_manifold_if_heavy(combined, max_tris=480_000)
    export_binary_stl_from_manifold(combined, out_stl)
    qa = audit_prop_stl(out_stl)
    return {
        "engine": "V9_Modular_Kitbash",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": qa,
        "dog_count": len(dogs),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dogs_clay = CONCEPTS / "dogs_full_clay.jpg"
    ref_dogs = CONCEPTS / "ref_dogs.jpg"
    results: Dict[str, Any] = {}

    # 1. Engine 1: V8 Direct Relief Fusion
    print("\n=== [DOGS] ENGINE 1: V8 Relief Fusion ===")
    stl_e1 = OUT_DIR / "Dogs_E1_V8_Relief.stl"
    r1 = build_engine1_v8_relief(
        dogs_clay, stl_e1, OUT_DIR / "work_e1",
        relief_depth_mm=12.5, hero_edge_mm=0.38, align_sight=True, smooth_polish=True,
    )
    print("E1 QA:", r1["qa"])
    a1 = render_frame_audit_sheet(
        stl_e1,
        OUT_DIR / "Dogs_E1_V8_Audit.jpg",
        title="DOG BREED FRAME — ENGINE 1: AutoLab V8 Direct 2D-to-3D Relief Fusion",
        macro_box_frac=(0.12, 0.12, 0.54, 0.54),
    )
    r1["audit_jpg"] = str(a1["sheet"])
    results["E1_V8_Relief"] = r1

    # 2. Engine 2: V9 Full-Frame Hunyuan3D-2 + CAD Surgery
    print("\n=== [DOGS] ENGINE 2: V9 Full-Frame RTX 3090 Hunyuan3D-2 ===")
    stl_e2 = OUT_DIR / "Dogs_E2_V9_FullFrame.stl"
    r2 = build_engine2_v9_fullframe(dogs_clay, stl_e2, OUT_DIR / "work_e2", relief_depth_mm=15.0, seed=42)
    print("E2 QA:", r2["qa"])
    a2 = render_frame_audit_sheet(
        stl_e2,
        OUT_DIR / "Dogs_E2_V9_FullFrame_Audit.jpg",
        title="DOG BREED FRAME — ENGINE 2: AutoLab V9 Full-Frame RTX 3090 Hunyuan3D-2",
        macro_box_frac=(0.12, 0.12, 0.54, 0.54),
    )
    r2["audit_jpg"] = str(a2["sheet"])
    results["E2_V9_FullFrame"] = r2

    # 3. Engine 3: V9 Modular 384^3 6-Pose Breed Kitbash
    print("\n=== [DOGS] ENGINE 3: V9 Modular 384^3 6-Pose Breed Kitbash ===")
    stl_e3 = OUT_DIR / "Dogs_E3_V9_Modular.stl"
    r3 = build_dogs_engine3_modular(stl_e3, OUT_DIR / "work_e3")
    print("E3 QA:", r3["qa"])
    a3 = render_frame_audit_sheet(
        stl_e3,
        OUT_DIR / "Dogs_E3_V9_Modular_Audit.jpg",
        title="DOG BREED FRAME — ENGINE 3: AutoLab V9 Modular 384^3 Breed Kitbash",
        macro_box_frac=(0.12, 0.12, 0.54, 0.54),
    )
    r3["audit_jpg"] = str(a3["sheet"])
    results["E3_V9_Modular"] = r3

    # 4. Compose 100% Un-Anchored BLIND SHUFFLED 3-Way Tournament Sheet (A vs B vs C)!
    blind_cands: Dict[str, Dict[str, Any]] = {}
    for cid, r in results.items():
        src = Image.open(r["audit_jpg"]).convert("RGB")
        stripped = src.crop((0, 42, src.width, src.height))
        sp = OUT_DIR / f"_blind_strip_{cid}.jpg"
        stripped.save(sp, quality=92)
        blind_cands[cid] = {"audit_img": sp}

    key = compose_blind_tournament_sheet(
        candidates=blind_cands,
        target_concept_img=ref_dogs,
        out_path=OUT_DIR / "Dogs_BLIND_TOURNAMENT_ABC.jpg",
        seed=202613,
        key_out_path=OUT_DIR / "Dogs_BLIND_KEY.json",
    )
    results["blind_tournament"] = key
    (OUT_DIR / "dogs_shootout_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nDOGS SHOOTOUT COMPLETE! Blind sheet:", OUT_DIR / "Dogs_BLIND_TOURNAMENT_ABC.jpg")


if __name__ == "__main__":
    main()
