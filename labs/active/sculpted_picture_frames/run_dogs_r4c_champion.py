#!/usr/bin/env python3
"""
Dog Breed Frame Round 4C — ALL-DEEP 384^3 True-3D Champion (`run_dogs_r4c_champion.py`)
=======================================================================================
Reuses 100% ALREADY-CACHED deep (`z_ratio = 0.60–0.85`) `384^3` true-3D dog sculptures
(ZERO flat bricks, ZERO 2.5D uncanny masks, ZERO onion-roll swirls, ZERO background scabbing!)
to build a cohesive, museum-grade cast-bronze Rottweiler & Golden Retriever 4x6" picture frame:

  - Top rail    : `D01_TopLeft_Golden` (z=0.848) + `D02_TopMid_RottieAndPup` (z=0.678)
                  + `D03_TopRight_RestingRottie` (z=0.688)
  - Left rail   : `D04_Left1_RottieSitting` + `D05_Left2_RottieWithPup` (full depth seating!)
                  + `golden_lying_384` (replaces flat D06) + `D07_Left4_RottieAndPup`
  - Right rail  : `D08_Right1_GoldenSitting` (z=0.601) + `D09_Right2_RottieSitting` (full seating!)
                  + `golden_lying_384` & `golden_puppy_384` family (replaces flat D10)
                  + `D03_TopRight_RestingRottie` mirrored (replaces deep-sunk D11)
  - Bottom rail : `D03_TopRight_RestingRottie` mirrored hero (replaces flat D12)
                  + `golden_puppy_384` & `rottie_puppy_384` nestled center duo (replaces flat D13)
                  + `D02_TopMid_RottieAndPup` & `D01_TopLeft_Golden` mirrored (replaces flat D14)

All mounted cleanly on our pristine, calm, flat-back `195 x 244 mm` CAD double-stepped
`FrameChassis` (`0/0/0/1` closed 2-manifold, zero supports!).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.local_3d_sculpt import load_and_canonicalize_hy3d_mesh
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, FrameSpec, build_frame_chassis
from frame_engines import (
    _decimate_manifold_if_heavy,
    compose_wide_blind_frame_sheet,
    place_on_frame_deck,
    render_frame_audit_sheet,
)

LAB_DRIVE = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
CONCEPTS = LAB_DRIVE / "concepts"
HERO_DOGS = LAB_DRIVE / "hero_sculpts_dogs"
R1_DIR = LAB_DRIVE / "dogs_shootout"
R3_DIR = LAB_DRIVE / "dogs_round3"
R4_DIR = LAB_DRIVE / "dogs_round4_mosaic"
GLB_V1 = R4_DIR / "vignette_glbs"
GLB_V2 = R4_DIR / "vignette_glbs_v2"


def _load_deep_plaque(
    glb_path: Path,
    target_w_mm: float | None = None,
    target_h_mm: float | None = None,
    relief_depth_mm: float = 13.5,
    slice_frac: float | None = None,
    mirror_x: bool = False,
    crop_x_frac: tuple[float, float] | None = None,
    max_tris: int = 38_000,
) -> mf.Manifold:
    """
    Load a verified deep true-3D `384^3` dog GLB facing strictly FORWARD (`rot_z=0.0`),
    optionally crop an X-subslice (e.g., extracting just the proud lying Rottweiler from D02!),
    slice the rear flat cleanly so ZERO body parts get submerged, and scale exact!
    """
    m = load_and_canonicalize_hy3d_mesh(glb_path, target_height_mm=100.0, rot_x_deg=90.0, rot_z_deg=0.0)
    m = _decimate_manifold_if_heavy(m, max_tris=max_tris)

    if crop_x_frac is not None:
        bb0 = m.bounding_box()
        wx0 = float(bb0[3] - bb0[0])
        x_lo = float(bb0[0]) + crop_x_frac[0] * wx0
        x_hi = float(bb0[0]) + crop_x_frac[1] * wx0
        box = mf.Manifold.cube([x_hi - x_lo, float(bb0[4] - bb0[1]) + 20.0, float(bb0[5] - bb0[2]) + 20.0], center=False).translate(
            [x_lo, float(bb0[1]) - 10.0, float(bb0[2]) - 10.0]
        )
        m = m ^ box

    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    bb = m.bounding_box()
    wx = max(1e-3, float(bb[3] - bb[0]))
    dy = max(1e-3, float(bb[4] - bb[1]))
    hz = max(1e-3, float(bb[5] - bb[2]))

    if slice_frac is None:
        # Flat-backed relief plaques (D05/D07/D09) need ~0.90 to show full body; full 3D statues use ~0.62!
        y_norm = (v[:, 1] - float(bb[1])) / dy
        back_frac = float(np.mean(y_norm > 0.88))
        slice_frac = 0.90 if back_frac > 0.35 else 0.62

    if target_w_mm is not None and target_h_mm is not None:
        sx, sz = target_w_mm / wx, target_h_mm / hz
    elif target_w_mm is not None:
        sx = sz = target_w_mm / wx
    elif target_h_mm is not None:
        sx = sz = target_h_mm / hz
    else:
        sx = sz = 1.0

    m = m.translate([-0.5 * (bb[0] + bb[3]), -float(bb[1]), -0.5 * (bb[2] + bb[5])])
    slice_y = dy * float(slice_frac)
    sy = float(relief_depth_mm) / max(1e-3, slice_y)
    m = m.scale([sx, sy, sz]).translate([0.0, -float(relief_depth_mm), 0.0])

    # Keep Y <= +2.4 mm (welds solidly into FrameChassis deck at Y = -5.5 mm!)
    bb2 = m.bounding_box()
    clip = mf.Manifold.cube(
        [float(bb2[3] - bb2[0]) + 10.0, float(relief_depth_mm) + 8.0, float(bb2[5] - bb2[2]) + 10.0],
        center=False,
    ).translate([float(bb2[0]) - 5.0, 2.4 - (float(relief_depth_mm) + 8.0), float(bb2[2]) - 5.0])
    plaque = m ^ clip
    if mirror_x:
        plaque = plaque.mirror([1.0, 0.0, 0.0])
    return plaque


def main() -> None:
    t0 = time.time()
    print("\n=== [DOGS R4C] ALL-DEEP 384^3 TRUE-3D MOSAIC CHAMPION ===")

    # Load all verified deep 384^3 true-3D hero dog sculpts (ZERO flat cards!)
    d01_golden     = _load_deep_plaque(GLB_V2 / "D01_TopLeft_Golden_384_v2.glb",         target_w_mm=70.0, target_h_mm=38.0, relief_depth_mm=14.0, slice_frac=0.62)
    d01_golden_mir = _load_deep_plaque(GLB_V2 / "D01_TopLeft_Golden_384_v2.glb",         target_w_mm=64.0, target_h_mm=36.0, relief_depth_mm=14.0, slice_frac=0.62, mirror_x=True)
    d02_duo        = _load_deep_plaque(GLB_V2 / "D02_TopMid_RottieAndPup_384_v2.glb",    target_w_mm=68.0, target_h_mm=36.0, relief_depth_mm=13.8, slice_frac=0.62)
    # Extract ONLY the proud lying Rottweiler (left 54%) from D02 for bottom-left & bottom-right-mid!
    d02_rottie_l   = _load_deep_plaque(GLB_V2 / "D02_TopMid_RottieAndPup_384_v2.glb",    target_w_mm=44.0, target_h_mm=35.0, relief_depth_mm=13.8, slice_frac=0.62, crop_x_frac=(0.0, 0.54))
    d02_rottie_r   = _load_deep_plaque(GLB_V2 / "D02_TopMid_RottieAndPup_384_v2.glb",    target_w_mm=42.0, target_h_mm=34.0, relief_depth_mm=13.6, slice_frac=0.62, crop_x_frac=(0.0, 0.54), mirror_x=True)
    d03_rest       = _load_deep_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", target_w_mm=49.0, target_h_mm=24.0, relief_depth_mm=13.0, slice_frac=0.64)
    d03_rest_side  = _load_deep_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", target_w_mm=39.0, target_h_mm=24.0, relief_depth_mm=13.0, slice_frac=0.64, mirror_x=True)
    d04_sit_r      = _load_deep_plaque(GLB_V1 / "D04_Left1_RottieSitting_384.glb",       target_w_mm=36.0, target_h_mm=48.0, relief_depth_mm=13.8, slice_frac=0.64)
    # Note: D05/D07/D09 have flat back slabs -> keep full front relief (`slice_frac=0.90`) + gentle lift so chest stays proud!
    d05_r_pup      = _load_deep_plaque(GLB_V1 / "D05_Left2_RottieWithPup_384.glb",       target_w_mm=36.0, target_h_mm=37.0, relief_depth_mm=13.5, slice_frac=0.92)
    d07_r_pup      = _load_deep_plaque(GLB_V1 / "D07_Left4_RottieAndPup_384.glb",        target_w_mm=36.0, target_h_mm=46.0, relief_depth_mm=13.5, slice_frac=0.92)
    d08_sit_g      = _load_deep_plaque(GLB_V2 / "D08_Right1_GoldenSitting_384_v2.glb",   target_w_mm=36.5, target_h_mm=53.0, relief_depth_mm=14.0, slice_frac=0.62)
    d09_sit_r      = _load_deep_plaque(GLB_V1 / "D09_Right2_RottieSitting_384.glb",      target_w_mm=36.0, target_h_mm=47.0, relief_depth_mm=13.8, slice_frac=0.92)
    # Cached deep 384^3 hero sculpts for lush left-mid Golden, right-lower family, & bottom puppies!
    h_gold_lie_l   = _load_deep_plaque(HERO_DOGS / "golden_lying_384.glb",               target_w_mm=39.0, target_h_mm=26.0, relief_depth_mm=13.4, slice_frac=0.60)
    h_gold_lie_r   = _load_deep_plaque(HERO_DOGS / "golden_lying_384.glb",               target_w_mm=38.0, target_h_mm=25.5, relief_depth_mm=13.0, slice_frac=0.60, mirror_x=True)
    h_gold_pup_r   = _load_deep_plaque(HERO_DOGS / "golden_puppy_384.glb",               target_w_mm=25.0, target_h_mm=16.0, relief_depth_mm=11.5, slice_frac=0.60, mirror_x=True)
    h_gold_pup_b   = _load_deep_plaque(HERO_DOGS / "golden_puppy_384.glb",               target_w_mm=35.0, target_h_mm=23.0, relief_depth_mm=12.6, slice_frac=0.60, mirror_x=True)
    h_rott_pup_b   = _load_deep_plaque(HERO_DOGS / "rottie_puppy_384.glb",               target_w_mm=31.0, target_h_mm=20.0, relief_depth_mm=12.2, slice_frac=0.60)
    d03_bot_left   = _load_deep_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", target_w_mm=56.0, target_h_mm=30.0, relief_depth_mm=13.8, slice_frac=0.64, mirror_x=True)

    dogs: List[mf.Manifold] = [
        # --- TOP RAIL (Z ~ 219 mm, exact gallery hero row!) ---
        place_on_frame_deck(d01_golden,    -58.5, 219.5, y_lift_mm=0.4, spec=SPEC),  # Top-Left Proud Golden
        place_on_frame_deck(d02_duo,       +10.0, 219.0, y_lift_mm=0.4, spec=SPEC),  # Top-Center Rottie + Fluffy Golden Pup
        place_on_frame_deck(d03_rest,      +69.0, 219.0, y_lift_mm=0.3, spec=SPEC),  # Top-Right Resting Rottie

        # --- LEFT RAIL (X ~ -75 mm, lush continuous vertical portrait row!) ---
        place_on_frame_deck(d04_sit_r,     -75.0, 175.0, y_lift_mm=0.4, spec=SPEC),  # Upper-Left Sitting Rottie
        place_on_frame_deck(d05_r_pup,     -75.5, 130.5, y_lift_mm=0.6, spec=SPEC),  # Mid-Left Rottie w/ Perched Pup
        place_on_frame_deck(h_gold_lie_l,  -75.0,  96.5, y_lift_mm=0.4, spec=SPEC),  # Lower-Mid-Left Fluffy Golden Lying
        place_on_frame_deck(d07_r_pup,     -75.5,  59.0, y_lift_mm=0.6, spec=SPEC),  # Lower-Left Sitting Rottie + Pup

        # --- RIGHT RAIL (X ~ +75 mm, lush continuous vertical portrait row!) ---
        place_on_frame_deck(d08_sit_g,     +75.5, 176.5, y_lift_mm=0.4, spec=SPEC),  # Upper-Right Smiling Golden Sitting
        place_on_frame_deck(d09_sit_r,     +75.5, 125.0, y_lift_mm=0.6, spec=SPEC),  # Mid-Right Sitting Rottie
        place_on_frame_deck(h_gold_lie_r,  +75.5,  86.5, y_lift_mm=0.2, spec=SPEC),  # Lower-Mid-Right Mother Golden
        place_on_frame_deck(h_gold_pup_r,  +74.5,  73.5, y_lift_mm=1.2, spec=SPEC),  # Nestled Golden Puppy at Mother's Paws
        place_on_frame_deck(d03_rest_side, +75.0,  51.5, y_lift_mm=0.3, spec=SPEC),  # Lower-Right Resting Rottie

        # --- BOTTOM RAIL (Z ~ 22 mm, full cozy overlapping dog & puppy row!) ---
        place_on_frame_deck(d03_bot_left,  -66.0,  21.5, y_lift_mm=0.4, spec=SPEC),  # Bottom-Left Proud Lying Rottie
        place_on_frame_deck(h_gold_pup_b,  -26.0,  21.0, y_lift_mm=0.3, spec=SPEC),  # Bottom-Mid-Left Fluffy Golden Pup
        place_on_frame_deck(h_rott_pup_b,   +1.5,  19.5, y_lift_mm=0.4, spec=SPEC),  # Bottom-Center Sleeping Rottie Pup
        place_on_frame_deck(d02_rottie_r,  +27.5,  22.5, y_lift_mm=0.4, spec=SPEC),  # Bottom-Mid-Right Proud Rottie
        place_on_frame_deck(d01_golden_mir,+64.0,  22.0, y_lift_mm=0.5, spec=SPEC),  # Bottom-Right Proud Golden (mirrors Top-Left!)
    ]

    pack = mf.Manifold.batch_boolean(dogs, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 34.0, SPEC.outer_h - 0.8], center=False
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 30.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h], center=False
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    pack_clean = (pack ^ clip_outer) - cut_sight

    # Sleek, dead-flat-back CAD double-stepped museum molding + slim gallery outer bezel!
    slim_spec = FrameSpec(outer_rim_w=3.2, outer_rim_h=5.2, inner_rim_w=6.8, inner_rim_h=3.6)
    ch1 = build_frame_chassis(slim_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=5.2, inner_rim_h=3.6)
    step2_spec = FrameSpec(outer_rim_w=1.8, outer_rim_h=6.2, inner_rim_w=3.2, inner_rim_h=5.4)
    ch2 = build_frame_chassis(step2_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=6.2, inner_rim_h=5.4)

    combined = ch1 + ch2 + pack_clean
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))
    combined = _decimate_manifold_if_heavy(combined, max_tris=460_000)

    out_stl = R4_DIR / "Dogs_R4c_ALL_DEEP_384_Champion.stl"
    export_binary_stl_from_manifold(combined, out_stl)
    qa = audit_prop_stl(out_stl)
    print("R4C QA:", qa)

    a4c = render_frame_audit_sheet(
        out_stl,
        R4_DIR / "Dogs_R4c_Champion_Audit.jpg",
        title="DOGS R4C — ALL-DEEP 384^3 TRUE-3D MOSAIC CHAMPION + Calm Bronze Plate",
        macro_box_frac=(0.12, 0.12, 0.56, 0.56),
    )

    key = compose_wide_blind_frame_sheet(
        candidates={
            "R1_Champion_V8": {
                "ortho": R1_DIR / "Dogs_E1_V8_Audit_01_ortho_clay.png",
                "clay34": R1_DIR / "Dogs_E1_V8_Audit_02_clay_34.png",
                "bronze": R1_DIR / "Dogs_E1_V8_Audit_03_bronze_hero.png",
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
            "R3_V8_MuseumSharp": {
                "ortho": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_01_ortho_clay.png",
                "clay34": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_02_clay_34.png",
                "bronze": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_03_bronze_hero.png",
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
            "R4c_ALL_DEEP_384_Mosaic": {
                "ortho": a4c["ortho"],
                "clay34": a4c["clay34"],
                "bronze": a4c["bronze"],
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
        },
        target_concept_img=CONCEPTS / "ref_dogs.jpg",
        out_path=R4_DIR / "Dogs_R4c_BLIND_CHAMPIONSHIP_ABC_HD.jpg",
        seed=202694,
        key_out_path=R4_DIR / "Dogs_R4c_BLIND_HD_KEY.json",
    )
    summary = {
        "engine": "Dogs_R4c_ALL_DEEP_384_Champion",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": qa,
        "audit_jpg": str(a4c["sheet"]),
        "blind_tournament": key,
    }
    (R4_DIR / "dogs_r4c_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nDOGS R4C COMPLETE! HD Blind sheet:", R4_DIR / "Dogs_R4c_BLIND_CHAMPIONSHIP_ABC_HD.jpg")


if __name__ == "__main__":
    main()
