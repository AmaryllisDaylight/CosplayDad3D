#!/usr/bin/env python3
"""
Floral Frame Round 2 — Front-Orientation Fix + V8/V9 TRUE HYBRID SUPER-ENGINE
=============================================================================
Directly acts on BOTH un-anchored blind judge critiques (`Flash 6.8/10`, `Pro 6.2/10`)
AND our `rot_z=0.0` Hunyuan3D-2 front-face discovery! Reuses ALL 5 cached RTX 3090 GLBs
(zero diffusion wait!) to build & blindly compete:

  1. `R2_E2_FullFrame_FrontFix`:
     Re-mounts Engine 2's cached full-frame Hunyuan3D-2 mesh facing FORWARD (`rot_z=0.0`)
     so we honestly see its true front quality instead of its back!

  2. `R2_E3_Modular_FrontFix`:
     Re-mounts Engine 3 with ALL roses, rosebuds, sunflowers, and Baroque inner corners
     facing FORWARD (`rot_z=0.0`) + dense layered wreath + properly aligned Baroque inner ring!

  3. `R2_E4_HYBRID_V8PlusV9` (The Exact Hybrid Both Blind Judges Requested!):
     - Base: Sight-window-aligned, smooth-polished AutoLab V8 continuous botanical leaf/bud
       carpet & outer museum bezel (`0.0 mm` aligned to our `95 x 145 mm` 4x6" photo window!).
     - Inner Architectural Ring: Crisp CAD inner stepped bevel lip + 4x front-facing `384^3`
       sculpted Baroque acanthus corners framing the `95 x 145 mm` opening cleanly with zero
       petal collisions!
     - Hero Crown Blooms: Grafts 6 true-3D `384^3` convex-domed Sunflowers + 6 front-facing
       true-3D `384^3` curled Garden Roses right onto their exact millimeter-measured positions
       on the V8 botanical carpet (nestled into `>= 45°` sculpted foliage buttresses!).

Also upgrades Panel 3 Bronze Hero lighting (`weapon_hero` forged bronze) and composes a
100% blind shuffled Round 2 Championship Sheet (`R1 Champion E1` vs `R2_E3` vs `R2_E4`)!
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

from cosplaydad.cad.parts.print_assembly import load_manifold_stl
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.judge import compose_blind_tournament_sheet
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, build_frame_chassis
from frame_engines import (
    _decimate_manifold_if_heavy,
    build_engine1_v8_relief,
    build_engine2_v9_fullframe,
    load_hero_relief_plaque,
    place_on_frame_deck,
    render_frame_audit_sheet,
)

LAB_DRIVE = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
CONCEPTS = LAB_DRIVE / "concepts"
HERO_CACHE = LAB_DRIVE / "hero_sculpts_floral"
R1_DIR = LAB_DRIVE / "floral_shootout"
R2_DIR = LAB_DRIVE / "floral_round2"


def _inst(
    base: mf.Manifold,
    x: float,
    z: float,
    scale: float = 1.0,
    depth_scale: float = 1.0,
    rot_deg: float = 0.0,
    mirror_x: bool = False,
    mirror_z: bool = False,
    y_lift: float = 0.0,
) -> mf.Manifold:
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


def _load_floral_hero_plaques() -> Dict[str, mf.Manifold]:
    """Load all 4 cached 384^3 floral hero GLBs facing strictly FORWARD (`rot_z=0.0`)!"""
    return {
        "sun": load_hero_relief_plaque(
            HERO_CACHE / "sunflower_384.glb",
            target_w_mm=46.0,
            relief_depth_mm=15.0,
            front_slice_frac=0.56,
            max_tris=40_000,
        ),
        "rose": load_hero_relief_plaque(
            HERO_CACHE / "rose_384.glb",
            target_w_mm=44.0,
            relief_depth_mm=15.0,
            front_slice_frac=0.54,
            max_tris=42_000,
        ),
        "bud": load_hero_relief_plaque(
            HERO_CACHE / "rosebud_leaf_384.glb",
            target_w_mm=38.0,
            relief_depth_mm=10.0,
            front_slice_frac=0.56,
            max_tris=28_000,
        ),
        # Baroque corner L-bracket (top-left corner outer tip at local (-w/2, +w/2))!
        "bar": load_hero_relief_plaque(
            HERO_CACHE / "baroque_corner_384.glb",
            target_w_mm=56.0,
            relief_depth_mm=8.8,
            front_slice_frac=0.60,
            max_tris=30_000,
        ),
    }


def _build_baroque_inner_ring(base_bar: mf.Manifold, y_lift: float = 0.8) -> List[mf.Manifold]:
    """
    Place 4 mirrored front-facing 384^3 Baroque corner appliqués cleanly around the
    `95 x 145 mm` sight window (`X: ±47.5`, `Z: 49.5..194.5`) so their L-arms hug the
    inner molding tightly WITHOUT getting eaten by the sight window cutout!
    In `baroque_corner_384`, the outer top-left corner sits at (-28, +28) and the two
    bars run ~12 mm thick along the top & left edges -> inner corner sits at (-16, +16).
    To place the inner corner right on (-47.5, +194.5), place center at (-47.5 + 16, 194.5 - 16)
    = (-31.5, 178.5)! Wait: outer border of L-bracket reaches (-59.5, 206.5) -> exact 12 mm
    ornate Baroque frame width wrapping completely OUTSIDE the 95 x 145 mm opening!
    """
    # Place 4 corners cleanly outside the sight opening, plus scaled mid-side bridges along Z!
    cx = 47.5 - 15.0  # 32.5 -> outer tip at 32.5 + 28 = 60.5 mm (13 mm ornate band!)
    cz_top = 194.5 - 15.0  # 179.5 -> outer tip at 207.5 mm (13 mm ornate band!)
    cz_bot = 49.5 + 15.0   # 64.5  -> outer tip at 36.5 mm (13 mm ornate band!)
    return [
        _inst(base_bar, -cx, cz_top, scale=1.00, depth_scale=1.0, mirror_x=False, mirror_z=False, y_lift=y_lift),
        _inst(base_bar, +cx, cz_top, scale=1.00, depth_scale=1.0, mirror_x=True,  mirror_z=False, y_lift=y_lift),
        _inst(base_bar, -cx, cz_bot, scale=1.00, depth_scale=1.0, mirror_x=False, mirror_z=True,  y_lift=y_lift),
        _inst(base_bar, +cx, cz_bot, scale=1.00, depth_scale=1.0, mirror_x=True,  mirror_z=True,  y_lift=y_lift),
    ]


def build_floral_r2_modular_fixed(out_stl: Path, plaques: Dict[str, mf.Manifold]) -> Dict[str, Any]:
    """Engine 3 Fixed Front (`R2_E3_Modular_FrontFix`): lush dense overlapping front-facing 3D blooms + Baroque ring."""
    t0 = time.time()
    ornaments: List[mf.Manifold] = []
    ornaments.extend(_build_baroque_inner_ring(plaques["bar"], y_lift=0.6))

    # Dense lush background rosebud & leaf carpet (20 overlapping sprigs -> zero bare flat gaps!)
    foliage = [
        # Top border
        (-52, 226, 1.05, 0.90, -25, False, 0.0),
        (-22, 228, 1.00, 0.88, +14, True,  0.0),
        (+22, 226, 1.02, 0.90, -32, False, 0.0),
        (+48, 224, 1.00, 0.88, +38, True,  0.0),
        # Left border
        (-77, 198, 1.02, 0.90, +58, False, 0.0),
        (-77, 146, 1.00, 0.90, -72, True,  0.0),
        (-77, 110, 1.02, 0.90, +46, False, 0.0),
        (-77,  80, 1.00, 0.88, -54, True,  0.0),
        (-76,  44, 0.98, 0.88, +66, False, 0.0),
        # Right border
        (+77, 196, 1.02, 0.90, -64, True,  0.0),
        (+77, 152, 1.00, 0.90, +74, False, 0.0),
        (+77,  96, 1.00, 0.90, -52, True,  0.0),
        (+77,  64, 1.00, 0.88, +48, False, 0.0),
        (+76,  38, 0.98, 0.88, -62, True,  0.0),
        # Bottom border
        (-54,  20, 1.02, 0.90, +148, False, 0.0),
        ( -2,  18, 1.00, 0.88, -155, True,  0.0),
        (+34,  20, 1.02, 0.90, +135, False, 0.0),
        (+56,  20, 0.98, 0.88, -140, True,  0.0),
    ]
    for x, z, sc, ds, rot, mx, yl in foliage:
        ornaments.append(_inst(plaques["bud"], x, z, scale=sc, depth_scale=ds, rot_deg=rot, mirror_x=mx, y_lift=yl))

    # Secondary blooms (medium roses & sunflowers tucked slightly below crown layer)
    sec_sun = [
        ( +2.0, 222.0, 0.62, 0.80, +14.0, 1.0),
        (+75.0,  86.0, 0.54, 0.78, +26.0, 0.8),
        (+18.0,  28.0, 0.56, 0.78, -18.0, 0.8),
    ]
    for x, z, sc, ds, rot, yl in sec_sun:
        ornaments.append(_inst(plaques["sun"], x, z, scale=sc, depth_scale=ds, rot_deg=rot, y_lift=yl))

    sec_roses = [
        (-32.0, 222.0, 0.76, 0.86, +24.0, True,  1.2),
        (-78.0, 128.0, 0.78, 0.88, -32.0, False, 1.2),
        (-76.0,  62.0, 0.86, 0.92, +18.0, True,  1.4),
        (+76.0, 166.0, 0.74, 0.86, -22.0, False, 1.2),
        (+78.0,  66.0, 0.82, 0.90, +38.0, True,  1.4),
        (+40.0,  22.0, 0.80, 0.88, -20.0, False, 1.2),
    ]
    for x, z, sc, ds, rot, mx, yl in sec_roses:
        ornaments.append(_inst(plaques["rose"], x, z, scale=sc, depth_scale=ds, rot_deg=rot, mirror_x=mx, y_lift=yl))

    # Hero Crown Blooms (4 Corner Roses + 3 Grand Sunflowers — front-facing 384^3 glory!)
    for x, z, sc, rot, mx in [
        (-74.0, 221.0, 1.00, -10.0, False),
        (+74.0, 220.0, 1.02, +22.0, True),
        (-72.0,  22.0, 0.96, +32.0, True),
        (+72.0,  24.0, 0.98, -26.0, False),
    ]:
        ornaments.append(_inst(plaques["rose"], x, z, scale=sc, depth_scale=1.02, rot_deg=rot, mirror_x=mx, y_lift=1.8))

    for x, z, sc, rot in [
        (-75.0, 169.0, 1.00,  +8.0),
        (+75.0, 118.0, 1.00, -14.0),
        (-29.0,  24.0, 0.98, +18.0),
    ]:
        ornaments.append(_inst(plaques["sun"], x, z, scale=sc, depth_scale=1.05, rot_deg=rot, y_lift=2.0))

    wreath = mf.Manifold.batch_boolean(ornaments, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 36.0, SPEC.outer_h - 0.8], center=False
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 32.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h], center=False
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    wreath_clean = (wreath ^ clip_outer) - cut_sight

    chassis = build_frame_chassis(
        SPEC, include_outer_rim=True, include_inner_rim=True, include_keyholes=True,
        outer_rim_h=5.2, inner_rim_h=5.2,
    )
    combined = chassis + wreath_clean
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))
    combined = _decimate_manifold_if_heavy(combined, max_tris=480_000)
    export_binary_stl_from_manifold(combined, out_stl)
    return {
        "engine": "R2_E3_Modular_FrontFix",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": audit_prop_stl(out_stl),
    }


def build_floral_r2_hybrid_v8_plus_v9(
    out_stl: Path,
    work_dir: Path,
    plaques: Dict[str, mf.Manifold],
) -> Dict[str, Any]:
    """
    ENGINE 4 (`R2_E4_HYBRID_V8PlusV9` — THE TRUE HYBRID SUPER-ENGINE):
      1. Sight-window-aligned, smooth-polished AutoLab V8 botanical leaf/bud/Baroque base relief
         (ZERO bare flat gaps, ZERO micro-chatter, 0.00 mm aligned to our 95x145 mm photo opening!)
      2. Precision crisp CAD outer bezel + razor-straight CAD inner sight step lip!
      3. 4x True-3D `384^3` Front-Facing Baroque Corners crisply reinforcing the inner Baroque molding!
      4. 6 True-3D `384^3` Convex-Domed Sunflowers + 6 Front-Facing True-3D `384^3` Curled Roses
         grafted directly onto their EXACT millimeter coordinates measured from `mm_grid_floral.jpg`,
         rising proudly (`14–16 mm`) out of the continuous sculpted V8 leaf carpet!
    """
    t0 = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    floral_clay = CONCEPTS / "floral_full_clay.jpg"

    # Step 1: Build smooth-polished, sight-window-aligned V8 base relief STL (`~9.5 mm` lush carpet!)
    v8_base_stl = work_dir / "v8_polished_aligned_base.stl"
    build_engine1_v8_relief(
        floral_clay,
        v8_base_stl,
        work_dir / "v8_sub",
        relief_depth_mm=9.5,
        hero_edge_mm=0.40,
        spec=SPEC,
        align_sight=True,
        smooth_polish=True,
    )
    m_base = load_manifold_stl(v8_base_stl)

    # Step 2: Add crisp CAD outer rim + razor-straight CAD inner sight step lip (zero wobbly inner edge!)
    cad_rims = build_frame_chassis(
        SPEC, include_outer_rim=True, include_inner_rim=True, include_keyholes=True,
        outer_rim_h=4.6, inner_rim_h=4.8,
    )

    # Step 3: Graft True-3D `384^3` Hero Blooms + Crisp Baroque Corners right onto exact mapped coords!
    # Map mm_grid_floral.jpg Z coords [0..57 -> 0..49.5], [57..188 -> 49.5..194.5], [188..244 -> 194.5..244]
    def _zmap(z_orig: float) -> float:
        if z_orig <= 57.0:
            return z_orig * (49.5 / 57.0)
        if z_orig <= 188.0:
            return 49.5 + (z_orig - 57.0) * (145.0 / 131.0)
        return 194.5 + (z_orig - 188.0) * (49.5 / 56.0)

    hero_grafts: List[mf.Manifold] = []

    # Reinforce all 4 Baroque inner corners crisply with our 384^3 sculpted Baroque corner appliqué!
    hero_grafts.extend(_build_baroque_inner_ring(plaques["bar"], y_lift=0.4))

    # 3 Grand Hero Sunflowers (exact aligned coords from mm_grid_floral.jpg!)
    for x, z_raw, sc, rot in [
        (-75.0, 171.0, 0.98,  +6.0),   # Grand Left Sunflower
        (+75.5, 117.0, 0.96, -12.0),   # Grand Right Sunflower
        (-30.0,  26.0, 0.94, +16.0),   # Grand Bottom Sunflower
    ]:
        hero_grafts.append(_inst(plaques["sun"], x, _zmap(z_raw), scale=sc, depth_scale=1.08, rot_deg=rot, y_lift=1.8))

    # 3 Secondary Crisp 3D Sunflowers (replacing flatter/sunken V8 medium sunflowers!)
    for x, z_raw, sc, rot in [
        ( +1.5, 220.0, 0.56, +12.0),   # Top-center sunflower
        (+73.5,  86.0, 0.48, +24.0),   # Right-lower small sunflower
        (+18.5,  33.0, 0.50, -15.0),   # Bottom-right-mid small sunflower
    ]:
        hero_grafts.append(_inst(plaques["sun"], x, _zmap(z_raw), scale=sc, depth_scale=0.88, rot_deg=rot, y_lift=1.2))

    # 6 Front-Facing True-3D Curled Garden Roses (4 iconic corners + 2 bold side roses!)
    for x, z_raw, sc, rot, mx in [
        (-72.0, 223.0, 0.94,  -8.0, False),  # Top-Left Hero Rose
        (+74.0, 220.0, 0.96, +18.0, True),   # Top-Right Hero Rose
        (-78.0,  47.0, 0.80, +28.0, True),   # Lower-Left Rose
        (-64.0,  16.0, 0.78, -22.0, False),  # Bottom-Left Rose
        (+37.0,  16.0, 0.76, +16.0, True),   # Bottom-Right Rose
        (-31.0, 219.0, 0.74, +24.0, True),   # Top-Left-Mid Rose
    ]:
        hero_grafts.append(_inst(plaques["rose"], x, _zmap(z_raw), scale=sc, depth_scale=1.00, rot_deg=rot, mirror_x=mx, y_lift=1.4))

    graft_union = mf.Manifold.batch_boolean(hero_grafts, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 36.0, SPEC.outer_h - 0.8], center=False
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 32.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h], center=False
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    graft_clean = (graft_union ^ clip_outer) - cut_sight

    combined = m_base + cad_rims + graft_clean
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))
    combined = _decimate_manifold_if_heavy(combined, max_tris=480_000)
    export_binary_stl_from_manifold(combined, out_stl)
    return {
        "engine": "R2_E4_HYBRID_V8PlusV9",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": audit_prop_stl(out_stl),
    }


def main() -> None:
    R2_DIR.mkdir(parents=True, exist_ok=True)
    floral_clay = CONCEPTS / "floral_full_clay.jpg"
    ref_floral = CONCEPTS / "ref_floral.jpg"
    plaques = _load_floral_hero_plaques()
    results: Dict[str, Any] = {}

    # 1. Re-test Engine 2 facing FORWARD (reuses cached v9_full_raw_hy3d.glb — takes ~15s!)
    print("\n=== [FLORAL R2] E2 Full-Frame FIXED FRONT (rot_z=0) ===")
    stl_e2 = R2_DIR / "Floral_R2_E2_FullFrame_Fixed.stl"
    r2_e2 = build_engine2_v9_fullframe(
        floral_clay, stl_e2, R2_DIR / "work_e2",
        relief_depth_mm=15.0,
        reuse_raw_glb=R1_DIR / "work_e2" / "v9_full_raw_hy3d.glb",
    )
    print("R2 E2 QA:", r2_e2["qa"])
    a_e2 = render_frame_audit_sheet(
        stl_e2, R2_DIR / "Floral_R2_E2_FullFrame_Audit.jpg",
        title="FLORAL R2 — ENGINE 2 FIXED FRONT: Full-Frame Hunyuan3D-2",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r2_e2["audit_jpg"] = str(a_e2["sheet"])
    results["R2_E2_FullFrame_Fixed"] = r2_e2

    # 2. Re-test Engine 3 Modular facing FORWARD (all 4 hero sculpts at rot_z=0!)
    print("\n=== [FLORAL R2] E3 Modular 384^3 FIXED FRONT ===")
    stl_e3 = R2_DIR / "Floral_R2_E3_Modular_Fixed.stl"
    r2_e3 = build_floral_r2_modular_fixed(stl_e3, plaques)
    print("R2 E3 QA:", r2_e3["qa"])
    a_e3 = render_frame_audit_sheet(
        stl_e3, R2_DIR / "Floral_R2_E3_Modular_Audit.jpg",
        title="FLORAL R2 — ENGINE 3 FIXED FRONT: Modular 384^3 Kitbash",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r2_e3["audit_jpg"] = str(a_e3["sheet"])
    results["R2_E3_Modular_Fixed"] = r2_e3

    # 3. Build Engine 4 TRUE HYBRID (Polished Sight-Aligned V8 Base + 384^3 V9 Hero Blooms & Baroque Corners!)
    print("\n=== [FLORAL R2] E4 TRUE HYBRID (V8 Polished Carpet + V9 384^3 Hero Blooms) ===")
    stl_e4 = R2_DIR / "Floral_R2_E4_HYBRID.stl"
    r2_e4 = build_floral_r2_hybrid_v8_plus_v9(stl_e4, R2_DIR / "work_e4", plaques)
    print("R2 E4 QA:", r2_e4["qa"])
    a_e4 = render_frame_audit_sheet(
        stl_e4, R2_DIR / "Floral_R2_E4_HYBRID_Audit.jpg",
        title="FLORAL R2 — ENGINE 4 HYBRID: V8 Polished Carpet + V9 384^3 Hero Blooms",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )
    r2_e4["audit_jpg"] = str(a_e4["sheet"])
    results["R2_E4_HYBRID"] = r2_e4

    # Re-render R1 Champion (E1_V8_Relief) with the same upgraded glowing `weapon_hero` Bronze lighting for 100% fair blind comparison!
    a_r1 = render_frame_audit_sheet(
        R1_DIR / "Floral_E1_V8_Relief.stl",
        R2_DIR / "Floral_R1_Champion_Relit_Audit.jpg",
        title="FLORAL R1 CHAMPION (Relit): AutoLab V8 Direct Relief",
        macro_box_frac=(0.14, 0.14, 0.54, 0.54),
    )

    # Compose 100% Un-Anchored BLIND SHUFFLED Round 2 Championship Tournament (3-way: R1 Champ vs R2 E3 Modular vs R2 E4 Hybrid!)
    tourney_map = {
        "R1_Champion_V8": str(a_r1["sheet"]),
        "R2_E3_Modular_Fixed": r2_e3["audit_jpg"],
        "R2_E4_HYBRID": r2_e4["audit_jpg"],
    }
    blind_cands: Dict[str, Dict[str, Any]] = {}
    for cid, apath in tourney_map.items():
        src = Image.open(apath).convert("RGB")
        stripped = src.crop((0, 42, src.width, src.height))
        sp = R2_DIR / f"_blind_strip_{cid}.jpg"
        stripped.save(sp, quality=92)
        blind_cands[cid] = {"audit_img": sp}

    key = compose_blind_tournament_sheet(
        candidates=blind_cands,
        target_concept_img=ref_floral,
        out_path=R2_DIR / "Floral_R2_BLIND_TOURNAMENT_ABC.jpg",
        seed=202622,
        key_out_path=R2_DIR / "Floral_R2_BLIND_KEY.json",
    )
    results["blind_tournament"] = key
    (R2_DIR / "floral_r2_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nFLORAL ROUND 2 COMPLETE! Blind sheet:", R2_DIR / "Floral_R2_BLIND_TOURNAMENT_ABC.jpg")


if __name__ == "__main__":
    main()
