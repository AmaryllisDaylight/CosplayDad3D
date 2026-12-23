#!/usr/bin/env python3
"""
Floral Frame (Roses & Sunflowers) — 3-Engine AutoLab Shoot-Out (`run_floral_shootout.py`)
=========================================================================================
Builds, audits (`0/0/0/1` watertight), renders 4-panel honest studio sheets, and builds
an un-anchored BLIND SHUFFLED 3-way tournament sheet comparing:
  - Engine 1 (`V8_ReliefFusion`)   : AutoLab V8 2D-to-3D Relief Fusion on full clay concept
  - Engine 2 (`V9_FullFrame_Hy3D`) : AutoLab V9 RTX 3090 Hunyuan3D-2 full-frame + CAD surgery
  - Engine 3 (`V9_Modular_Kitbash`): AutoLab V9 per-hero 384^3 botanical + Baroque kitbash
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
from PIL import Image, ImageDraw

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
HERO_CACHE = LAB_DRIVE / "hero_sculpts_floral"
OUT_DIR = LAB_DRIVE / "floral_shootout"


def build_floral_engine3_modular(out_stl: Path, work_dir: Path) -> Dict[str, Any]:
    """
    Engine 3 (`V9_Modular_Kitbash`):
    Sculpt 4 individual botanical/Baroque hero assets at FULL 384^3 RTX 3090 resolution,
    slice into crisp printable high-relief plaques, and compose a lush 3-layer overlapping
    botanical wreath around a Baroque inner molding on our precision 4x6" FrameChassis!
    """
    t0 = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    HERO_CACHE.mkdir(parents=True, exist_ok=True)

    # 1. Ensure all 4 isolated 384^3 RTX 3090 hero sculpts exist (cached for instant layout iteration!)
    glb_sun = ensure_hero_sculpt_glb(CONCEPTS / "floral_sunflower.jpg", HERO_CACHE / "sunflower_384.glb", seed=42)
    glb_rose = ensure_hero_sculpt_glb(CONCEPTS / "floral_rose.jpg", HERO_CACHE / "rose_384.glb", seed=42)
    glb_bud = ensure_hero_sculpt_glb(CONCEPTS / "floral_rosebud_leaf.jpg", HERO_CACHE / "rosebud_leaf_384.glb", seed=42)
    glb_bar = ensure_hero_sculpt_glb(CONCEPTS / "floral_baroque_corner.jpg", HERO_CACHE / "baroque_corner_384.glb", seed=42)

    # Load canonical reusable plaques once (decimated cleanly so combined boolean is crisp & fast!)
    # Helper builds scaled/rotated plaques from cached loaded manifolds? Better: load each base once in memory!
    base_sun = load_hero_relief_plaque(glb_sun, target_w_mm=50.0, relief_depth_mm=16.5, front_slice_frac=0.56, max_tris=42_000)
    base_rose = load_hero_relief_plaque(glb_rose, target_w_mm=48.0, relief_depth_mm=16.0, front_slice_frac=0.56, max_tris=42_000)
    base_bud = load_hero_relief_plaque(glb_bud, target_w_mm=36.0, relief_depth_mm=10.5, front_slice_frac=0.58, max_tris=28_000)
    base_bar = load_hero_relief_plaque(glb_bar, target_w_mm=56.0, relief_depth_mm=8.5, front_slice_frac=0.60, max_tris=32_000)

    def _inst(base: mf.Manifold, x: float, z: float, scale: float = 1.0, depth_scale: float = 1.0,
              rot_deg: float = 0.0, mirror_x: bool = False, mirror_z: bool = False, y_lift: float = 0.0) -> mf.Manifold:
        m = base
        if mirror_x:
            m = m.mirror([1.0, 0.0, 0.0])
        if mirror_z:
            m = m.mirror([0.0, 0.0, 1.0])
        if abs(scale - 1.0) > 1e-4 or abs(depth_scale - 1.0) > 1e-4:
            m = m.scale([scale, depth_scale, scale])
        if abs(rot_deg) > 1e-3:
            m = m.rotate([0.0, rot_deg, 0.0])
        return place_on_frame_deck(m, x, z, y_lift_mm=y_lift, spec=SPEC)

    ornaments: List[mf.Manifold] = []

    # --- LAYER 0: Ornate Baroque Inner Molding (4 mirrored corners around the 95 x 145 mm sight window!) ---
    # Sight window spans X=[-47.5, +47.5], Z=[49.5, 194.5].
    # `floral_baroque_corner` is a top-left L-bracket whose outer corner is at (-28, +28) in local coords.
    # Place its center at (±32, 122 ± 53) so the corner shell locks right onto the 4 inner frame corners (±54, 198 / 46)!
    ornaments.append(_inst(base_bar, -29.0, 173.0, scale=1.02, depth_scale=1.0, mirror_x=False, mirror_z=False, y_lift=0.6))
    ornaments.append(_inst(base_bar, +29.0, 173.0, scale=1.02, depth_scale=1.0, mirror_x=True,  mirror_z=False, y_lift=0.6))
    ornaments.append(_inst(base_bar, -29.0,  71.0, scale=1.02, depth_scale=1.0, mirror_x=False, mirror_z=True,  y_lift=0.6))
    ornaments.append(_inst(base_bar, +29.0,  71.0, scale=1.02, depth_scale=1.0, mirror_x=True,  mirror_z=True,  y_lift=0.6))

    # --- LAYER 1: Tucked Botanical Foliage & Rosebud Bed (fills border richly under hero blooms!) ---
    foliage_layout = [
        # (x, z, scale, depth_scale, rot_deg, mirror_x, y_lift)
        # Top border
        (-46.0, 222.0, 0.92, 0.90, -28.0, False, 0.0),
        (-10.0, 224.0, 0.88, 0.88, +18.0, True,  0.0),
        (+34.0, 222.0, 0.94, 0.92, -35.0, False, 0.0),
        (+50.0, 220.0, 0.86, 0.85, +42.0, True,  0.0),
        # Left border
        (-74.0, 190.0, 0.88, 0.88, +62.0, False, 0.0),
        (-74.0, 134.0, 0.90, 0.90, -78.0, True,  0.0),
        (-74.0,  94.0, 0.92, 0.90, +48.0, False, 0.0),
        (-74.0,  52.0, 0.88, 0.88, -52.0, True,  0.0),
        # Right border
        (+74.0, 188.0, 0.90, 0.88, -68.0, True,  0.0),
        (+74.0, 148.0, 0.88, 0.90, +72.0, False, 0.0),
        (+74.0,  82.0, 0.92, 0.90, -58.0, True,  0.0),
        (+74.0,  50.0, 0.88, 0.88, +46.0, False, 0.0),
        # Bottom border
        (-48.0,  24.0, 0.88, 0.88, +155.0, False, 0.0),
        (+12.0,  22.0, 0.92, 0.90, -142.0, True,  0.0),
        (+48.0,  24.0, 0.90, 0.90, +138.0, False, 0.0),
    ]
    for x, z, sc, ds, rot, mx, yl in foliage_layout:
        ornaments.append(_inst(base_bud, x, z, scale=sc, depth_scale=ds, rot_deg=rot, mirror_x=mx, y_lift=yl))

    # --- LAYER 2: Secondary Roses & Medium Sunflowers (mid elevation, rich organic clustering!) ---
    mid_sunflowers = [
        # (x, z, scale, depth_scale, rot_deg, y_lift)
        ( +2.0, 219.0, 0.68, 0.78, +12.0, 0.8),   # Top-center accent sunflower (matches ref!)
        (+76.0, 149.0, 0.56, 0.72, -24.0, 0.5),   # Upper-right small sunflower
        (+72.0,  86.0, 0.58, 0.72, +31.0, 0.5),   # Lower-right small sunflower
        (+18.0,  25.0, 0.62, 0.76, -15.0, 0.6),   # Bottom-right-mid small sunflower (matches ref!)
    ]
    for x, z, sc, ds, rot, yl in mid_sunflowers:
        ornaments.append(_inst(base_sun, x, z, scale=sc, depth_scale=ds, rot_deg=rot, y_lift=yl))

    mid_roses = [
        (-28.0, 219.0, 0.72, 0.82, +22.0, True,  0.8),  # Top-left-mid rose (matches ref!)
        (-75.0, 118.0, 0.76, 0.84, -38.0, False, 0.8),  # Mid-left rose below big sunflower
        (-74.0,  68.0, 0.84, 0.88, +16.0, True,  1.0),  # Lower-left rose
        (+74.0, 166.0, 0.72, 0.82, -28.0, False, 0.8),  # Upper-right rose
        (+75.0,  60.0, 0.78, 0.86, +42.0, True,  0.9),  # Lower-right rose
        (+42.0,  24.0, 0.76, 0.84, -18.0, False, 0.8),  # Bottom-right accent rose
    ]
    for x, z, sc, ds, rot, mx, yl in mid_roses:
        ornaments.append(_inst(base_rose, x, z, scale=sc, depth_scale=ds, rot_deg=rot, mirror_x=mx, y_lift=yl))

    # --- LAYER 3: HERO SHOWPIECE BLOOMS (Proud Crown Layer — 4 Corner Roses + 3 Grand Sunflowers!) ---
    hero_roses = [
        (-72.0, 218.0, 1.02, 1.00, -12.0, False, 1.5),   # Top-Left Corner Rose
        (+72.0, 217.0, 1.04, 1.02, +24.0, True,  1.5),   # Top-Right Corner Rose
        (-72.0,  26.0, 1.00, 1.00, +35.0, True,  1.5),   # Bottom-Left Corner Rose
        (+72.0,  26.0, 1.02, 1.00, -28.0, False, 1.5),   # Bottom-Right Corner Rose
    ]
    for x, z, sc, ds, rot, mx, yl in hero_roses:
        ornaments.append(_inst(base_rose, x, z, scale=sc, depth_scale=ds, rot_deg=rot, mirror_x=mx, y_lift=yl))

    hero_sunflowers = [
        (-73.0, 162.0, 1.02, 1.05,  +8.0, 1.8),   # Grand Left Sunflower (exact Image 2 spot!)
        (+73.0, 118.0, 1.04, 1.05, -14.0, 1.8),   # Grand Right Sunflower (exact Image 2 spot!)
        (-25.0,  26.0, 1.00, 1.04, +19.0, 1.8),   # Grand Bottom Sunflower (exact Image 2 spot!)
    ]
    for x, z, sc, ds, rot, yl in hero_sunflowers:
        ornaments.append(_inst(base_sun, x, z, scale=sc, depth_scale=ds, rot_deg=rot, y_lift=yl))

    # Batch-union all ornaments cleanly, clip strictly inside outer rim & outside photo sight window!
    wreath = mf.Manifold.batch_boolean(ornaments, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 34.0, SPEC.outer_h - 0.8],
        center=False,
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 30.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h],
        center=False,
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    wreath_clean = (wreath ^ clip_outer) - cut_sight

    # Fuse onto precision FrameChassis (crisp outer museum rim + stepped inner lip + 45° rabbet + keyholes!)
    chassis = build_frame_chassis(
        SPEC,
        include_outer_rim=True,
        include_inner_rim=True,
        include_keyholes=True,
        outer_rim_h=5.2,
        inner_rim_h=5.4,
    )
    combined = chassis + wreath_clean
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
        "ornament_count": len(ornaments),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    floral_clay = CONCEPTS / "floral_full_clay.jpg"
    ref_floral = CONCEPTS / "ref_floral.jpg"
    results: Dict[str, Any] = {}

    # 1. Engine 1: V8 Direct Relief Fusion
    print("\n=== [FLORAL] ENGINE 1: V8 Relief Fusion ===")
    stl_e1 = OUT_DIR / "Floral_E1_V8_Relief.stl"
    r1 = build_engine1_v8_relief(floral_clay, stl_e1, OUT_DIR / "work_e1", relief_depth_mm=11.5, hero_edge_mm=0.38)
    print("E1 QA:", r1["qa"])
    a1 = render_frame_audit_sheet(
        stl_e1,
        OUT_DIR / "Floral_E1_V8_Audit.jpg",
        title="FLORAL FRAME — ENGINE 1: AutoLab V8 Direct 2D-to-3D Relief Fusion",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r1["audit_jpg"] = str(a1["sheet"])
    results["E1_V8_Relief"] = r1

    # 2. Engine 2: V9 Full-Frame Hunyuan3D-2 + CAD Surgery
    print("\n=== [FLORAL] ENGINE 2: V9 Full-Frame RTX 3090 Hunyuan3D-2 ===")
    stl_e2 = OUT_DIR / "Floral_E2_V9_FullFrame.stl"
    r2 = build_engine2_v9_fullframe(floral_clay, stl_e2, OUT_DIR / "work_e2", relief_depth_mm=15.0, seed=42)
    print("E2 QA:", r2["qa"])
    a2 = render_frame_audit_sheet(
        stl_e2,
        OUT_DIR / "Floral_E2_V9_FullFrame_Audit.jpg",
        title="FLORAL FRAME — ENGINE 2: AutoLab V9 Full-Frame RTX 3090 Hunyuan3D-2",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r2["audit_jpg"] = str(a2["sheet"])
    results["E2_V9_FullFrame"] = r2

    # 3. Engine 3: V9 Modular 384^3 Kitbash
    print("\n=== [FLORAL] ENGINE 3: V9 Modular 384^3 Botanical + Baroque Kitbash ===")
    stl_e3 = OUT_DIR / "Floral_E3_V9_Modular.stl"
    r3 = build_floral_engine3_modular(stl_e3, OUT_DIR / "work_e3")
    print("E3 QA:", r3["qa"])
    a3 = render_frame_audit_sheet(
        stl_e3,
        OUT_DIR / "Floral_E3_V9_Modular_Audit.jpg",
        title="FLORAL FRAME — ENGINE 3: AutoLab V9 Modular 384^3 Kitbash",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r3["audit_jpg"] = str(a3["sheet"])
    results["E3_V9_Modular"] = r3

    # 4. Compose 100% Un-Anchored BLIND SHUFFLED 3-Way Tournament Sheet (A vs B vs C)!
    # Create stripped versions of each 4-panel sheet (crop off title banner!) so blind judge has ZERO engine leaks!
    blind_cands: Dict[str, Dict[str, Any]] = {}
    for cid, r in results.items():
        src = Image.open(r["audit_jpg"]).convert("RGB")
        # Crop off top 42px header containing the engine name!
        stripped = src.crop((0, 42, src.width, src.height))
        sp = OUT_DIR / f"_blind_strip_{cid}.jpg"
        stripped.save(sp, quality=92)
        blind_cands[cid] = {"audit_img": sp}

    key = compose_blind_tournament_sheet(
        candidates=blind_cands,
        target_concept_img=ref_floral,
        out_path=OUT_DIR / "Floral_BLIND_TOURNAMENT_ABC.jpg",
        seed=202612,
        key_out_path=OUT_DIR / "Floral_BLIND_KEY.json",
    )
    results["blind_tournament"] = key
    (OUT_DIR / "floral_shootout_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nFLORAL SHOOTOUT COMPLETE! Blind sheet:", OUT_DIR / "Floral_BLIND_TOURNAMENT_ABC.jpg")


if __name__ == "__main__":
    main()
