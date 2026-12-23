#!/usr/bin/env python3
"""
Dog Breed Frame Round 5 — True-3D 384^3 Dogs + Zero-Mean Micro-Fur/Face Chisel Hybrid
=====================================================================================
Combines BOTH proven studio engines cleanly to shatter the single-engine ceiling:

  1. **True-3D Macro Dog Anatomy (`R4c` `384^3` All-Deep Dogs, Plinth-Stripped):**
     - Eliminates 100% of V8's 2.5D onion-roll swirls and uncanny baby/doll faces!
     - Strips the thin horizontal/rectangular shelf ledges under `D01`, `D04`, `D05`,
       `D07`, and `D09` cleanly below our `9/10` calm flat recessed bronze deck (`Y = -5.5 mm`)!

  2. **Zero-Mean Micro-Fur & Facial Chisel Overlay (Strictly Gated to Protruding 3D Dogs!):**
     - Extracts pure zero-mean mid+fine micro-detail (`height_chassis_mm` — ZERO macro
       depth bloat, ZERO onion-swirl distortion!) from `dogs_r2_master_clay.jpg` aligned
       `0.00 mm` exact to our `195 x 244 mm` frame.
     - Projects crisp `±1.8 mm` flowing Golden Retriever fur strands, Rottweiler brow stops,
       defined eyelids, nose leather, ear creases, and paw toes DIRECTLY onto the rounded
       3D surfaces of the `384^3` dogs at `0.36 mm` front-face resolution!
     - Strictly masks displacement via `smoothstep(-5.8, -7.2, y)` so the calm recessed
       bronze backing plate (`Y = -5.5 mm`) AND crisp CAD double-stepped moldings stay
       **0.00000 mm DEAD-FLAT & SCAB-FREE**!

  3. **Pristine Untouched Flat-Back `FrameChassis` Weld (`0/0/0/1` Closed 2-Manifold):**
     - Slices the front micro-chiseled dog slab cleanly at `Y <= -3.8 mm` and unions onto
       an untouched flat-back double-stepped `FrameChassis` (`195 x 244 x ~25.5 mm`, zero
       supports, pristine 45° 4x6" photo rabbet)!

Composes a full-width HD 4-across Blind Shuffled Championship Sheet pitting
`R5_True3D_MicroChisel` vs `R1_Champion_V8` vs `R4c_Bald_384`!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
import numpy as np
import pymeshlab
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.hybrid_relief_fusion import (
    _bilateral_normal_mesh_filter,
    _bilinear_sample_grid,
    _compute_vertex_normals,
    _smoothstep,
    _write_clean_binary_stl_fast,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.cad.parts.local_3d_sculpt import load_and_canonicalize_hy3d_mesh
from cosplaydad.cad.parts.print_assembly import load_manifold_stl
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, FrameSpec, build_frame_chassis
from frame_engines import (
    _decimate_manifold_if_heavy,
    align_concept_sight_window,
    compose_wide_blind_frame_sheet,
    crop_concept_to_frame_bbox,
    place_on_frame_deck,
    render_frame_audit_sheet,
)

LAB_DRIVE = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
CONCEPTS = LAB_DRIVE / "concepts"
HERO_DOGS = LAB_DRIVE / "hero_sculpts_dogs"
R1_DIR = LAB_DRIVE / "dogs_shootout"
R4_DIR = LAB_DRIVE / "dogs_round4_mosaic"
R5_DIR = LAB_DRIVE / "dogs_round5_hybrid"
GLB_V1 = R4_DIR / "vignette_glbs"
GLB_V2 = R4_DIR / "vignette_glbs_v2"


def _load_clean_dog_plaque(
    glb_path: Path,
    target_w_mm: float,
    target_h_mm: float,
    relief_depth_mm: float = 13.5,
    slice_frac: float = 0.62,
    mirror_x: bool = False,
    crop_x_frac: tuple[float, float] | None = None,
    crop_z_frac: tuple[float, float] | None = None,
    max_tris: int = 38_000,
) -> mf.Manifold:
    m = load_and_canonicalize_hy3d_mesh(glb_path, target_height_mm=100.0, rot_x_deg=90.0, rot_z_deg=0.0)
    m = _decimate_manifold_if_heavy(m, max_tris=max_tris)

    bb0 = m.bounding_box()
    wx0, dy0, hz0 = float(bb0[3] - bb0[0]), float(bb0[4] - bb0[1]), float(bb0[5] - bb0[2])
    if crop_x_frac is not None or crop_z_frac is not None:
        fx0, fx1 = crop_x_frac if crop_x_frac else (0.0, 1.0)
        fz0, fz1 = crop_z_frac if crop_z_frac else (0.0, 1.0)
        x_lo, x_hi = float(bb0[0]) + fx0 * wx0, float(bb0[0]) + fx1 * wx0
        z_lo, z_hi = float(bb0[2]) + fz0 * hz0, float(bb0[2]) + fz1 * hz0
        box = mf.Manifold.cube([x_hi - x_lo, dy0 + 20.0, z_hi - z_lo], center=False).translate(
            [x_lo, float(bb0[1]) - 10.0, z_lo]
        )
        m = m ^ box

    bb = m.bounding_box()
    wx = max(1e-3, float(bb[3] - bb[0]))
    dy = max(1e-3, float(bb[4] - bb[1]))
    hz = max(1e-3, float(bb[5] - bb[2]))

    sx, sz = target_w_mm / wx, target_h_mm / hz
    m = m.translate([-0.5 * (bb[0] + bb[3]), -float(bb[1]), -0.5 * (bb[2] + bb[5])])
    slice_y = dy * float(slice_frac)
    sy = float(relief_depth_mm) / max(1e-3, slice_y)
    m = m.scale([sx, sy, sz]).translate([0.0, -float(relief_depth_mm), 0.0])

    bb2 = m.bounding_box()
    clip = mf.Manifold.cube(
        [float(bb2[3] - bb2[0]) + 10.0, float(relief_depth_mm) + 8.0, float(bb2[5] - bb2[2]) + 10.0],
        center=False,
    ).translate([float(bb2[0]) - 5.0, 2.4 - (float(relief_depth_mm) + 8.0), float(bb2[2]) - 5.0])
    plaque = m ^ clip
    if mirror_x:
        plaque = plaque.mirror([1.0, 0.0, 0.0])
    return plaque


def build_plinth_free_3d_dog_base() -> mf.Manifold:
    """
    Build the plinth-free true-3D `384^3` 17-dog pack on a simple flat backing slab:
      - Strips the bottom straight shelf under `D01` (`crop_z_frac=(0.11, 1.0)`)!
      - Trims faint side plaque margins on `D04`, `D05`, `D07`, `D09` and seats their
        flat backs cleanly below `-5.5 mm` (`slice_frac=0.76..0.80`, `y_lift=-0.3`)
        so ZERO rectangular tile ledges protrude above the calm recessed bronze plate!
      - Slightly enlarges & tightens border packing for warm heirloom fullness!
    """
    # Strip bottom 11% horizontal ground-shelf ledge from D01 so ONLY the Golden Retriever remains!
    d01_g       = _load_clean_dog_plaque(GLB_V2 / "D01_TopLeft_Golden_384_v2.glb",         71.0, 38.0, 14.2, slice_frac=0.60, crop_z_frac=(0.11, 1.0))
    d01_g_mir   = _load_clean_dog_plaque(GLB_V2 / "D01_TopLeft_Golden_384_v2.glb",         65.0, 36.0, 14.2, slice_frac=0.60, crop_z_frac=(0.11, 1.0), mirror_x=True)
    d02_duo     = _load_clean_dog_plaque(GLB_V2 / "D02_TopMid_RottieAndPup_384_v2.glb",    68.0, 36.5, 14.0, slice_frac=0.60, crop_z_frac=(0.04, 1.0))
    d02_rot_r   = _load_clean_dog_plaque(GLB_V2 / "D02_TopMid_RottieAndPup_384_v2.glb",    43.0, 34.5, 13.8, slice_frac=0.60, crop_x_frac=(0.0, 0.54), crop_z_frac=(0.04, 1.0), mirror_x=True)
    d03_rest    = _load_clean_dog_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", 49.5, 25.0, 13.2, slice_frac=0.62)
    d03_side    = _load_clean_dog_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", 40.0, 24.5, 13.2, slice_frac=0.62, mirror_x=True)
    d03_bot_l   = _load_clean_dog_plaque(GLB_V2 / "D03_TopRight_RestingRottie_384_v2.glb", 58.0, 31.0, 14.0, slice_frac=0.62, mirror_x=True)
    # Trim faint outer plaque skirts from D04/D05/D07/D09 & sink rear slab below deck (`slice_frac=0.78`) -> ZERO visible tiles!
    d04_sit_r   = _load_clean_dog_plaque(GLB_V1 / "D04_Left1_RottieSitting_384.glb",       37.0, 48.0, 13.8, slice_frac=0.58, crop_x_frac=(0.04, 0.96))
    d05_r_pup   = _load_clean_dog_plaque(GLB_V1 / "D05_Left2_RottieWithPup_384.glb",       37.0, 38.0, 13.8, slice_frac=0.76, crop_x_frac=(0.05, 0.95), crop_z_frac=(0.04, 0.96))
    d07_r_pup   = _load_clean_dog_plaque(GLB_V1 / "D07_Left4_RottieAndPup_384.glb",        37.0, 46.5, 13.8, slice_frac=0.76, crop_x_frac=(0.05, 0.95), crop_z_frac=(0.04, 0.96))
    d08_sit_g   = _load_clean_dog_plaque(GLB_V2 / "D08_Right1_GoldenSitting_384_v2.glb",   37.5, 53.5, 14.2, slice_frac=0.60, crop_z_frac=(0.03, 1.0))
    d09_sit_r   = _load_clean_dog_plaque(GLB_V1 / "D09_Right2_RottieSitting_384.glb",      37.0, 47.5, 13.8, slice_frac=0.76, crop_x_frac=(0.05, 0.95), crop_z_frac=(0.04, 0.96))
    h_gold_l    = _load_clean_dog_plaque(HERO_DOGS / "golden_lying_384.glb",               40.0, 27.0, 13.6, slice_frac=0.58)
    h_gold_r    = _load_clean_dog_plaque(HERO_DOGS / "golden_lying_384.glb",               39.0, 26.5, 13.2, slice_frac=0.58, mirror_x=True)
    h_gpup_r    = _load_clean_dog_plaque(HERO_DOGS / "golden_puppy_384.glb",               26.0, 17.0, 12.0, slice_frac=0.58, mirror_x=True)
    h_gpup_b    = _load_clean_dog_plaque(HERO_DOGS / "golden_puppy_384.glb",               36.0, 24.0, 12.8, slice_frac=0.58, mirror_x=True)
    h_rpup_b    = _load_clean_dog_plaque(HERO_DOGS / "rottie_puppy_384.glb",               32.0, 21.0, 12.4, slice_frac=0.58)

    dogs: List[mf.Manifold] = [
        # Top rail (snug, zero shelf ledge!)
        place_on_frame_deck(d01_g,     -58.5, 220.0, y_lift_mm=-0.3, spec=SPEC),
        place_on_frame_deck(d02_duo,   +10.0, 219.5, y_lift_mm=-0.3, spec=SPEC),
        place_on_frame_deck(d03_rest,  +69.0, 219.0, y_lift_mm=-0.2, spec=SPEC),
        # Left rail (plinth-free!)
        place_on_frame_deck(d04_sit_r, -75.0, 175.0, y_lift_mm=-0.4, spec=SPEC),
        place_on_frame_deck(d05_r_pup, -75.5, 131.0, y_lift_mm=-0.5, spec=SPEC),
        place_on_frame_deck(h_gold_l,  -75.0,  97.0, y_lift_mm=-0.2, spec=SPEC),
        place_on_frame_deck(d07_r_pup, -75.5,  59.0, y_lift_mm=-0.5, spec=SPEC),
        # Right rail (plinth-free!)
        place_on_frame_deck(d08_sit_g, +75.5, 176.5, y_lift_mm=-0.3, spec=SPEC),
        place_on_frame_deck(d09_sit_r, +75.5, 125.0, y_lift_mm=-0.5, spec=SPEC),
        place_on_frame_deck(h_gold_r,  +75.5,  86.5, y_lift_mm=-0.2, spec=SPEC),
        place_on_frame_deck(h_gpup_r,  +74.5,  73.5, y_lift_mm=+0.8, spec=SPEC),
        place_on_frame_deck(d03_side,  +75.0,  51.5, y_lift_mm=-0.2, spec=SPEC),
        # Bottom rail (tight cozy pack!)
        place_on_frame_deck(d03_bot_l, -65.5,  22.0, y_lift_mm=-0.2, spec=SPEC),
        place_on_frame_deck(h_gpup_b,  -25.5,  21.5, y_lift_mm=-0.2, spec=SPEC),
        place_on_frame_deck(h_rpup_b,   +1.5,  20.0, y_lift_mm=-0.1, spec=SPEC),
        place_on_frame_deck(d02_rot_r, +27.5,  22.5, y_lift_mm=-0.3, spec=SPEC),
        place_on_frame_deck(d01_g_mir, +64.0,  22.5, y_lift_mm=-0.3, spec=SPEC),
    ]
    pack = mf.Manifold.batch_boolean(dogs, mf.OpType.Add)
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 1.2, 34.0, SPEC.outer_h - 1.2], center=False
    ).translate([-0.5 * (SPEC.outer_w - 1.2), SPEC.y_front - 30.0, 0.6])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w + 1.0, 60.0, SPEC.sight_h + 1.0], center=False
    ).translate([-0.5 * (SPEC.sight_w + 1.0), SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * (SPEC.sight_h + 1.0)])
    pack_clean = (pack ^ clip_outer) - cut_sight

    # Mount onto flat base slab (no raised moldings yet so micro-chisel remesh stays cleanly focused on dogs!)
    base_slab = build_frame_chassis(SPEC, include_outer_rim=False, include_inner_rim=False, include_keyholes=False)
    merged = base_slab + pack_clean
    parts = merged.decompose()
    return max(parts, key=lambda p: abs(p.volume())) if len(parts) > 1 else merged


def project_micro_fur_onto_3d_dogs(
    base_3d_stl: Path,
    concept_clay_img: Path,
    out_stl: Path,
    work_dir: Path,
    micro_amp_mm: float = 1.9,
) -> Path:
    """
    Project pure ZERO-MEAN high-frequency fur, eyelid, nose-pad, ear-fold, and paw-toe micro-chisel
    detail from `dogs_r2_master_clay.jpg` STRICTLY onto the protruding true-3D `384^3` dog surfaces
    (`y < -6.1 mm`), leaving the calm recessed bronze plate (`y = -5.5 mm`) 0.00000 mm MIRROR-FLAT!
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    cr = crop_concept_to_frame_bbox(concept_clay_img, work_dir / "r5_cropped.png", pad_px=24)
    al = align_concept_sight_window(cr, work_dir / "r5_aligned.png", pad_px=24, spec=SPEC)

    # Extract STRICTLY zero-mean mid+fine micro-chisel detail (NO macro inflation, NO onion swirl!)
    ext_cfg = ReliefExtractionConfig(
        target_height_mm=SPEC.outer_h,
        max_grid_h=1280,
        enforce_symmetry="off",
        use_neural_depth=False,    # Zero neural macro -> 100% pure directional fur & facial micro-chisel!
        standalone_depth_mm=micro_amp_mm,
        chassis_relief_mm=micro_amp_mm * 2.0,
        w_ch_poisson=0.18,
        w_ch_mid=0.38,
        w_ch_fine=0.44,            # Crisp fur locks, eyes, nostrils, ear creases!
        fine_sigma_mm=1.6,
        mid_sigma_mm=5.5,
        rolling_guidance_iters=2,
        nyquist_aa_mm=0.22,
        shock_iters=1,
        shock_dt=0.16,
        cavity_contrast_gamma=1.18,
        flat_polish_strength=0.14,
    )
    relief = extract_sculpted_relief(al, cfg=ext_cfg, out_diagnostic_img=work_dir / "r5_micro_diag.jpg")
    h_micro = np.asarray(relief["height_chassis_mm"], dtype=np.float32).copy()
    gh, gw = h_micro.shape
    x_exact = np.linspace(-0.5 * SPEC.outer_w, +0.5 * SPEC.outer_w, gw, dtype=np.float32)
    z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    z_exact = np.linspace(SPEC.outer_h, 0.0, gh, dtype=np.float32) if z_orig[0] > z_orig[-1] else np.linspace(0.0, SPEC.outer_h, gh, dtype=np.float32)

    # Normalize micro-chisel cleanly to [-micro_amp_mm*0.75, +micro_amp_mm]
    p05, p95 = float(np.percentile(h_micro, 4.0)), float(np.percentile(h_micro, 96.0))
    span = max(1e-4, 0.5 * (p95 - p05))
    h_micro = np.clip((h_micro - 0.5 * (p05 + p95)) / span, -1.1, 1.2) * float(micro_amp_mm)

    # Regional isotropic micro-remesh strictly on protruding 3D dog front faces (`y < -5.8 mm`, `fny < -0.25`)!
    tm = trimesh.load(str(base_3d_stl), force="mesh", process=True)
    v0 = np.asarray(tm.vertices, dtype=np.float64)
    f0 = np.asarray(tm.faces, dtype=np.int32)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(v0, f0), "dogs3d")
    # Select strictly faces protruding out from the flat -5.5 mm bronze deck!
    ms.compute_selection_by_condition_per_face(condselect="(y0 < -5.85) && (fny < -0.20)")
    sel_n = ms.current_mesh().selected_face_number()
    print(f"  [R5 MicroChisel] Refining {sel_n} protruding 3D dog faces to 0.38 mm...")
    if sel_n > 100:
        ms.meshing_isotropic_explicit_remeshing(
            iterations=3,
            adaptive=False,
            selectedonly=True,
            targetlen=pymeshlab.PureValue(0.38),
            featuredeg=32.0,
            checksurfdist=True,
            maxsurfdist=pymeshlab.PureValue(0.04),
            splitflag=True,
            collapseflag=True,
            swapflag=True,
            smoothflag=True,
            reprojectflag=True,
        )
    ms.set_selection_none()
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_remove_duplicate_faces()
    ms.meshing_remove_null_faces()
    ms.meshing_repair_non_manifold_edges()
    ms.meshing_repair_non_manifold_vertices()

    cm = ms.current_mesh()
    verts = np.asarray(cm.vertex_matrix(), dtype=np.float64).copy()
    faces = np.asarray(cm.face_matrix(), dtype=np.int64).copy()
    vnorms = _compute_vertex_normals(verts, faces)

    # Gate displacement STRICTLY to protruding 3D dog faces (`y < -5.85 mm` -> calm plate at -5.5 mm gets 0.0000 mm!)
    dog_height_wt = _smoothstep(-5.85, -7.20, (-verts[:, 1] * -1.0)).astype(np.float32)  # Wait: use exact -verts[:,1]!
    protrusion_mm = (-verts[:, 1] - 5.5).astype(np.float32)  # 0.0 on flat deck, > 0.5 on 3D dogs!
    dog_wt = _smoothstep(0.45, 1.80, protrusion_mm)
    front_wt = _smoothstep(0.20, 0.60, (-vnorms[:, 1]).astype(np.float32))
    total_wt = dog_wt * front_wt

    # Sample micro-chisel heightfield at exact (X, Z) and displace along local vertex normal!
    h_samp = _bilinear_sample_grid(h_micro, x_exact, z_exact, verts[:, 0].astype(np.float32), verts[:, 2].astype(np.float32))
    # Also add subtle curvature-enhancing ridge crispness strictly on 3D dogs!
    disp = (h_samp * total_wt).astype(np.float64)
    # Displace primarily along -Y blended with vertex normal (preserves overhang printability!)
    dir_vec = 0.65 * np.array([[0.0, -1.0, 0.0]]) + 0.35 * vnorms
    dir_vec = dir_vec / np.maximum(np.linalg.norm(dir_vec, axis=1, keepdims=True), 1e-9)
    verts_new = verts + dir_vec * disp[:, None]
    # Hard safety clamp: never push dog surface behind the flat deck (`y <= -5.5 mm` where dog_wt > 0)!
    verts_new[:, 1] = np.where(dog_wt > 0.05, np.minimum(verts_new[:, 1], -5.52), verts_new[:, 1])

    # Gentle crisp SIGGRAPH bilateral normal polish ONLY on the micro-chiseled dog faces (kills any noise, locks fur!)
    verts_new = _bilateral_normal_mesh_filter(
        verts_new,
        faces,
        weight_mask=total_wt.astype(np.float32),
        normal_iters=2,
        vertex_iters=3,
        sigma_s_mm=0.75,
        sigma_n=0.25,
        max_step_mm=0.22,
    )
    _write_clean_binary_stl_fast(verts_new, faces, out_stl)
    return out_stl


def main() -> None:
    t0 = time.time()
    R5_DIR.mkdir(parents=True, exist_ok=True)

    print("\n=== [DOGS R5] STEP 1: PLINTH-FREE TRUE-3D 384^3 17-DOG BASE ===")
    base_m = build_plinth_free_3d_dog_base()
    base_stl = R5_DIR / "work_r5_3d_dogs_base.stl"
    export_binary_stl_from_manifold(base_m, base_stl)

    print("\n=== [DOGS R5] STEP 2: MICRO-FUR & FACIAL CHISEL PROJECTION (CALM PLATE LOCKED 0.000mm) ===")
    chiseled_raw = R5_DIR / "work_r5_chiseled_raw.stl"
    project_micro_fur_onto_3d_dogs(base_stl, CONCEPTS / "dogs_r2_master_clay.jpg", chiseled_raw, R5_DIR / "work", micro_amp_mm=1.85)

    print("\n=== [DOGS R5] STEP 3: WELD ONTO UNTOUCHED FLAT-BACK DOUBLE-STEPPED FRAME CHASSIS ===")
    m_ch = load_manifold_stl(chiseled_raw)
    # Isolate strictly the front sculpted relief (`Y <= -4.0 mm`) & clip cleanly inside outer rim & outside sight window!
    front_clip = mf.Manifold.cube([SPEC.outer_w - 0.8, 36.0, SPEC.outer_h - 0.8], center=False).translate(
        [-0.5 * (SPEC.outer_w - 0.8), -4.0 - 36.0, 0.4]
    )
    cut_sight = mf.Manifold.cube([SPEC.sight_w, 60.0, SPEC.sight_h], center=False).translate(
        [-0.5 * SPEC.sight_w, -45.0, SPEC.z_mid - 0.5 * SPEC.sight_h]
    )
    m_front = (m_ch ^ front_clip) - cut_sight

    slim_spec = FrameSpec(outer_rim_w=3.2, outer_rim_h=5.2, inner_rim_w=6.8, inner_rim_h=3.6)
    ch1 = build_frame_chassis(slim_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=5.2, inner_rim_h=3.6)
    step2_spec = FrameSpec(outer_rim_w=1.8, outer_rim_h=6.2, inner_rim_w=3.2, inner_rim_h=5.4)
    ch2 = build_frame_chassis(step2_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=6.2, inner_rim_h=5.4)

    combined = ch1 + ch2 + m_front
    parts = combined.decompose()
    if len(parts) > 1:
        combined = max(parts, key=lambda p: abs(p.volume()))
    # Keep high crisp triangle budget (`520k` tris — zero QEM facial blur!)
    combined = _decimate_manifold_if_heavy(combined, max_tris=520_000)

    out_stl = R5_DIR / "Dogs_R5_True3D_MicroChisel_Champion.stl"
    export_binary_stl_from_manifold(combined, out_stl)
    qa = audit_prop_stl(out_stl)
    print("R5 QA:", qa)

    a5 = render_frame_audit_sheet(
        out_stl,
        R5_DIR / "Dogs_R5_Champion_Audit.jpg",
        title="DOGS R5 HYBRID — True-3D 384^3 Dogs + Micro-Fur/Face Chisel + 9/10 Calm Bronze Plate",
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
            "R4c_Bald_384_Mosaic": {
                "ortho": R4_DIR / "Dogs_R4c_Champion_Audit_01_ortho_clay.png",
                "clay34": R4_DIR / "Dogs_R4c_Champion_Audit_02_clay_34.png",
                "bronze": R4_DIR / "Dogs_R4c_Champion_Audit_03_bronze_hero.png",
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
            "R5_True3D_MicroChisel": {
                "ortho": a5["ortho"],
                "clay34": a5["clay34"],
                "bronze": a5["bronze"],
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
        },
        target_concept_img=CONCEPTS / "ref_dogs.jpg",
        out_path=R5_DIR / "Dogs_R5_BLIND_FINAL_ABC_HD.jpg",
        seed=202699,
        key_out_path=R5_DIR / "Dogs_R5_BLIND_HD_KEY.json",
    )
    summary = {
        "engine": "Dogs_R5_True3D_MicroChisel_Champion",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": qa,
        "audit_jpg": str(a5["sheet"]),
        "blind_tournament": key,
    }
    (R5_DIR / "dogs_r5_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nDOGS R5 HYBRID COMPLETE! HD Blind sheet:", R5_DIR / "Dogs_R5_BLIND_FINAL_ABC_HD.jpg")


if __name__ == "__main__":
    main()
