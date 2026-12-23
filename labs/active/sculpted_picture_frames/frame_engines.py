#!/usr/bin/env python3
"""
AutoLab Multi-Engine Sculpted Picture Frame Shoot-Out Core (`frame_engines.py`)
===============================================================================
Implements three genuinely distinct sculptural engines on top of the shared
millimeter-exact 4x6" `FrameChassis` (`195 x 244 mm`, fits 256x256 Bambu beds):

  1. Engine 1 (`V8_ReliefFusion`):
     AutoLab V8 (`extract_sculpted_relief` + `project_relief_onto_chassis_stl`)
     projecting calibrated full-depth additive 2.5D relief from a uniform matte-clay
     orthographic concept directly onto the front face of `FrameChassis`.

  2. Engine 2 (`V9_FullFrame_Hy3D`):
     AutoLab V9 local RTX 3090 `Hunyuan3D-2` (`octree_resolution=384`) on the full
     matte-clay orthographic frame concept, followed by precision CAD back-slicing,
     exact 95x145 mm sight-window subtraction, and fusion onto `FrameChassis`.

  3. Engine 3 (`V9_Modular_Kitbash`):
     AutoLab V9 local RTX 3090 `Hunyuan3D-2` (`octree_resolution=384`) run per
     individual hero element (5x higher voxel density per flower/dog!), sliced into
     printable high-relief plaques and composed programmatically onto `FrameChassis`
     with layered overlapping depth, crisp architectural rims, and 0/0/0/1 manifold QA.

Also provides a shared 4-panel honest studio audit renderer reusing `cosplaydad.cad.render`
and `render_ortho_clay_0deg` under `acquire_blender_gpu_lock()`.
"""

from __future__ import annotations

import json
import math
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import manifold3d as mf
import numpy as np
import pymeshlab
import trimesh
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.parts.hybrid_relief_fusion import (
    ReliefProjectionConfig,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.cad.parts.local_3d_sculpt import (
    Local3DSculptConfig,
    load_and_canonicalize_hy3d_mesh,
    run_local_hy3d_shape_raw,
)
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.cad.render import render_stl
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl
from cosplaydad.labs.autolab.vision_diff import extract_concept_mask

from frame_chassis import SPEC, FrameSpec, build_frame_chassis


def _load_font(size: int = 18) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/consolab.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def crop_concept_to_frame_bbox(
    concept_img: Path,
    out_cropped: Path,
    pad_px: int = 24,
) -> Path:
    """
    Detect the exact outer rectangular bounding box of the sculpted frame in a dark-backdrop
    orthographic clay concept, crop tightly to the outer rim, and pad uniformly with pure
    `#181B20` dark slate (`pad_px`) so border-floodfill foreground segmentation in both
    `extract_sculpted_relief` and `prepare_clean_rgba_concept` locks cleanly onto the frame!
    """
    im = Image.open(concept_img).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    h, w = arr.shape[:2]
    corners = np.vstack([
        arr[:12, :12].reshape(-1, 3),
        arr[:12, -12:].reshape(-1, 3),
        arr[-12:, :12].reshape(-1, 3),
        arr[-12:, -12:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(arr.astype(np.float32) - bg[None, None, :], axis=2)
    mask = (dist > 22.0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ys, xs = np.where(mask > 0)
    if len(ys) < 100:
        crop = im
    else:
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        crop = im.crop((x0, y0, x1, y1))

    if pad_px > 0:
        bg_rgb = (24, 27, 32)
        canvas = Image.new("RGB", (crop.width + 2 * pad_px, crop.height + 2 * pad_px), bg_rgb)
        canvas.paste(crop, (pad_px, pad_px))
        crop = canvas

    out_cropped.parent.mkdir(parents=True, exist_ok=True)
    crop.save(out_cropped)
    return out_cropped


def align_concept_sight_window(
    cropped_padded_img: Path,
    out_aligned_img: Path,
    pad_px: int = 24,
    spec: FrameSpec = SPEC,
) -> Path:
    """
    Detect the exact dark rectangular inner photo window inside a tight-cropped frame concept
    and apply a smooth piecewise-linear XY warp so the concept's inner frame molding aligns
    0.00 mm EXACT to `spec.sight_w x spec.sight_h` (`95 x 145 mm`) inside `195 x 244 mm`!
    Eliminates clipped Baroque scrolls or clipped dog paws along the inner sight window.
    """
    im = Image.open(cropped_padded_img).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    inner = arr[pad_px : arr.shape[0] - pad_px, pad_px : arr.shape[1] - pad_px]
    ih, iw = inner.shape[:2]

    # Detect dark central sight window inside the middle 70% of the frame
    bg = np.median(arr[:10, :10].reshape(-1, 3), axis=0)
    dist = np.linalg.norm(inner.astype(np.float32) - bg[None, None, :], axis=2)
    dark = (dist < 28.0).astype(np.uint8)
    # Keep ONLY the largest connected dark component touching the image center!
    num_lbl, labels = cv2.connectedComponents(dark)
    center_lbl = int(labels[ih // 2, iw // 2])
    if center_lbl <= 0:
        im.save(out_aligned_img)
        return out_aligned_img

    hole = (labels == center_lbl)
    ys, xs = np.where(hole)
    # Use 5th/95th percentiles along edges to ignore any stray single-pixel leaf tip
    sx0 = float(np.percentile(xs, 1.5))
    sx1 = float(np.percentile(xs, 98.5))
    sy0 = float(np.percentile(ys, 1.5))
    sy1 = float(np.percentile(ys, 98.5))

    # Target sight window fractions inside outer_w x outer_h (note image Y=0 is top = Z_max!)
    tx0 = (0.5 * (spec.outer_w - spec.sight_w) / spec.outer_w) * (iw - 1)
    tx1 = (1.0 - 0.5 * (spec.outer_w - spec.sight_w) / spec.outer_w) * (iw - 1)
    ty0 = (0.5 * (spec.outer_h - spec.sight_h) / spec.outer_h) * (ih - 1)
    ty1 = (1.0 - 0.5 * (spec.outer_h - spec.sight_h) / spec.outer_h) * (ih - 1)

    # Piecewise linear inverse map (dst -> src) for cv2.remap!
    dx = np.arange(iw, dtype=np.float32)
    dy = np.arange(ih, dtype=np.float32)
    map_x_1d = np.interp(dx, [0.0, tx0, tx1, float(iw - 1)], [0.0, sx0, sx1, float(iw - 1)]).astype(np.float32)
    map_y_1d = np.interp(dy, [0.0, ty0, ty1, float(ih - 1)], [0.0, sy0, sy1, float(ih - 1)]).astype(np.float32)
    map_x, map_y = np.meshgrid(map_x_1d, map_y_1d)
    warped = cv2.remap(inner, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    bg_rgb = tuple(int(round(c)) for c in bg)
    canvas = Image.new("RGB", (iw + 2 * pad_px, ih + 2 * pad_px), bg_rgb)
    canvas.paste(Image.fromarray(warped), (pad_px, pad_px))
    out_aligned_img.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_aligned_img)
    return out_aligned_img


def _ensure_front_facing_neg_y(m: mf.Manifold) -> mf.Manifold:
    """
    DEPRECATED heuristic kept as no-op: empirically verified via Blender ortho clay renders
    that `Hunyuan3D-2` (`hunyuan3d-dit-v2-0`) single-view exports its true sculpted front face
    along glTF `-Z`, which maps strictly to CAD `-Y` (FRONT) under `rot_x_deg=90.0, rot_z_deg=0.0`!
    """
    return m


def _decimate_manifold_if_heavy(m: mf.Manifold, max_tris: int = 380_000) -> mf.Manifold:
    """Cleanly simplify an overly dense mesh while keeping 0/0/0/1 closed manifold topology."""
    mesh = m.to_mesh()
    if len(mesh.tri_verts) <= max_tris:
        return m
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(v, f), "src")
    ms.meshing_decimation_quadric_edge_collapse(
        targetfacenum=int(max_tris),
        preservenormal=True,
        preservetopology=True,
        planarquadric=True,
        qualitythr=0.5,
    )
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_remove_duplicate_faces()
    ms.meshing_remove_null_faces()
    ms.meshing_repair_non_manifold_edges()
    ms.meshing_repair_non_manifold_vertices()
    cm = ms.current_mesh()
    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(cm.vertex_matrix(), dtype=np.float32, order="C"),
            tri_verts=np.asarray(cm.face_matrix(), dtype=np.uint32, order="C"),
        )
    )
    if out.status() == mf.Error.NoError and not out.is_empty():
        return out
    return m


# ==============================================================================
# ENGINE 1: AutoLab V8 Direct 2D-to-3D Relief Fusion (`V8_ReliefFusion`)
# ==============================================================================
def build_engine1_v8_relief(
    concept_clay_img: Path,
    out_stl: Path,
    work_dir: Path,
    relief_depth_mm: float = 11.5,
    hero_edge_mm: float = 0.36,
    spec: FrameSpec = SPEC,
    align_sight: bool = True,
    smooth_polish: bool = False,
) -> Dict[str, Any]:
    """
    Project calibrated additive 2.5D high-relief from a uniform matte-clay orthographic
    concept directly onto our precision 4x6" `FrameChassis` (`0.00000 mm` flat back).
    """
    t0 = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    cropped = crop_concept_to_frame_bbox(concept_clay_img, work_dir / "v8_concept_cropped.png", pad_px=24)
    if align_sight:
        cropped = align_concept_sight_window(cropped, work_dir / "v8_concept_aligned.png", pad_px=24, spec=spec)

    # Extract full-form standalone relief (macro + Poisson + mid + fine!)
    ext_cfg = ReliefExtractionConfig(
        target_height_mm=spec.outer_h,
        max_grid_h=1280,
        enforce_symmetry="off",
        use_neural_depth=True,
        standalone_depth_mm=relief_depth_mm,
        chassis_relief_mm=relief_depth_mm,
        w_macro=0.40,
        w_poisson=0.28,
        w_mid_cavity=0.20,
        w_fine_detail=0.12 if smooth_polish else 0.14,
        rolling_guidance_iters=3 if smooth_polish else 2,
        nyquist_aa_mm=0.34 if smooth_polish else 0.24,
        shock_iters=1 if smooth_polish else 2,
        cavity_contrast_gamma=1.22,
        flat_polish_strength=0.20 if smooth_polish else 0.12,
    )
    relief = extract_sculpted_relief(
        cropped,
        cfg=ext_cfg,
        out_diagnostic_img=work_dir / "v8_relief_diag.jpg",
    )

    # Calibrate strictly additive heightfield (0.0 .. +relief_depth_mm) on the frame border!
    # Re-map x_coords and z_coords linearly onto exact [-outer_w/2, +outer_w/2] x [0, outer_h]
    # so the cropped concept maps 1:1 with zero X-stretch error!
    h_raw = np.asarray(relief["height_standalone_mm"], dtype=np.float32).copy()
    mask_raw = np.asarray(relief["fg_mask"], dtype=np.float32)
    gh, gw = h_raw.shape
    x_exact = np.linspace(-0.5 * spec.outer_w, +0.5 * spec.outer_w, gw, dtype=np.float32)
    # Note: image row 0 is TOP (+Z = outer_h), row gh-1 is BOTTOM (Z = 0)!
    # Check image_relief.py convention: z_coords_mm runs from outer_h down to 0 or 0 up to outer_h!
    z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    if z_orig[0] > z_orig[-1]:
        z_exact = np.linspace(spec.outer_h, 0.0, gh, dtype=np.float32)
    else:
        z_exact = np.linspace(0.0, spec.outer_h, gh, dtype=np.float32)

    # Normalize strictly across active border pixels (exclude empty center window)
    xx, zz = np.meshgrid(x_exact, z_exact)
    in_sight = (np.abs(xx) < 0.5 * spec.sight_w + 1.0) & (np.abs(zz - spec.z_mid) < 0.5 * spec.sight_h + 1.0)
    border_px = (mask_raw > 0.5) & (~in_sight)
    if np.sum(border_px) > 500:
        lo = float(np.percentile(h_raw[border_px], 3.0))
        hi = float(np.percentile(h_raw[border_px], 99.3))
        h_cal = np.clip((h_raw - lo) / max(1e-4, hi - lo), 0.0, 1.0) * float(relief_depth_mm)
    else:
        h_cal = np.clip(h_raw, 0.0, float(relief_depth_mm))

    # Zero inside sight window + gently raise crisp outer rim frame border (3.2 mm wide!)
    h_cal[in_sight] = 0.0
    near_outer = (
        (np.abs(xx) >= 0.5 * spec.outer_w - 3.0)
        | (zz <= 3.0)
        | (zz >= spec.outer_h - 3.0)
    )
    h_cal[near_outer] = np.maximum(h_cal[near_outer], 2.8)

    # Provide generous dist_edge_mm everywhere on front border so relief reaches right to inner & outer rims!
    d_full = np.full_like(h_cal, 12.0, dtype=np.float32)
    # Feather only last 0.8 mm at outer silhouette & sight edge
    edge_dist = np.minimum(
        np.minimum(0.5 * spec.outer_w - np.abs(xx), np.minimum(zz, spec.outer_h - zz)),
        np.maximum(np.abs(xx) - 0.5 * spec.sight_w, np.abs(zz - spec.z_mid) - 0.5 * spec.sight_h),
    )
    d_full = np.clip(edge_dist, 0.0, 12.0).astype(np.float32)

    relief_patched = dict(relief)
    relief_patched["height_chassis_mm"] = h_cal
    relief_patched["dist_edge_mm"] = d_full
    relief_patched["x_coords_mm"] = x_exact
    relief_patched["z_coords_mm"] = z_exact
    relief_patched["meta"] = dict(relief["meta"], target_height_mm=float(spec.outer_h))

    # Build flat-front FrameChassis (no duplicate raised rims so V8 relief renders the concept's own rims cleanly!)
    chassis_bare = build_frame_chassis(spec, include_outer_rim=False, include_inner_rim=False, include_keyholes=True)
    chassis_stl = work_dir / "v8_chassis_base.stl"
    export_binary_stl_from_manifold(chassis_bare, chassis_stl)

    proj_cfg = ReliefProjectionConfig(
        target_edge_mm=1.60,
        remesh_iters=3,
        feature_deg=26.0,
        hero_remesh_edge_mm=hero_edge_mm,
        hero_remesh_cond="(fny < -0.55)",   # Concentrate dense micro-tris STRICTLY on the front (-Y) sculptural face!
        hero_remesh_iters=3,
        relief_gain=1.0,
        front_only=True,                    # Keeps rear flat face & rabbet 0.00000 mm untouched!
        front_normal_lo=0.30,
        front_normal_hi=0.72,
        min_core_half_y_mm=1.5,
        min_thick_retain_frac=0.80,
        max_relief_to_thick_ratio=0.0,      # Disable sword-blade taper clamp so relief projects full 11.5 mm!
        edge_protect_mm=1.1,
        bilateral_normal_iters=4 if smooth_polish else 3,
        bilateral_vertex_iters=6 if smooth_polish else 5,
        bilateral_sigma_s_mm=1.20 if smooth_polish else 0.95,
        bilateral_sigma_n=0.22,
        junction_crease_fillet_iters=0,
        max_tris=520_000,
    )
    proj_res = project_relief_onto_chassis_stl(chassis_stl, relief_patched, out_stl, cfg=proj_cfg)

    # Guarantee exact canonical alignment (rear flat face = +spec.y_back, Z_min = 0, X centered)
    tm = trimesh.load(str(out_stl), force="mesh", process=False)
    v = np.asarray(tm.vertices, dtype=np.float64)
    # Shift Y so back face sits strictly at +spec.y_back!
    y_max = float(v[:, 1].max())
    dy = spec.y_back - y_max
    if abs(dy) > 1e-4:
        tm.apply_translation([0.0, dy, 0.0])
        tm.export(str(out_stl))

    qa = audit_prop_stl(out_stl)
    return {
        "engine": "V8_ReliefFusion",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": qa,
        "proj_meta": proj_res,
    }


# ==============================================================================
# ENGINE 2: AutoLab V9 Full-Frame Local RTX 3090 Hunyuan3D-2 + CAD Surgery
# ==============================================================================
def build_engine2_v9_fullframe(
    concept_clay_img: Path,
    out_stl: Path,
    work_dir: Path,
    relief_depth_mm: float = 15.0,
    seed: int = 42,
    octree_resolution: int = 384,
    reuse_raw_glb: Optional[Path] = None,
    spec: FrameSpec = SPEC,
) -> Dict[str, Any]:
    """
    Generate the entire sculpted frame face locally via RTX 3090 `Hunyuan3D-2` (`384^3`),
    then perform exact CAD surgery to graft it onto our precision `FrameChassis`
    (support-free 45° 4x6" rabbet, exact sight aperture, crisp outer bezel, flat back).
    """
    t0 = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    cropped = crop_concept_to_frame_bbox(concept_clay_img, work_dir / "v9_full_concept_cropped.png", pad_px=24)

    raw_glb = reuse_raw_glb if (reuse_raw_glb and reuse_raw_glb.is_file()) else (work_dir / "v9_full_raw_hy3d.glb")
    if not raw_glb.is_file():
        cfg = Local3DSculptConfig(
            model_repo="tencent/Hunyuan3D-2",
            subfolder="hunyuan3d-dit-v2-0",
            num_inference_steps=50,
            guidance_scale=5.5,
            octree_resolution=octree_resolution,
            num_chunks=20000,
            seed=seed,
            target_height_mm=spec.outer_h,
            enforce_symmetry=False,
        )
        run_local_hy3d_shape_raw(cropped, raw_glb, side_img_path=None, cfg=cfg)

    # Empirically verified: Hunyuan3D-2 single-view front face maps to -Y under rot_x=90, rot_z=0!
    m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=spec.outer_h, rot_x_deg=90.0, rot_z_deg=0.0)

    # Scale X and Z precisely to outer frame size (with slight +0.6 mm trim margin for crisp boolean clip)
    bb = m.bounding_box()
    wx = float(bb[3] - bb[0])
    hz = float(bb[5] - bb[2])
    dy_raw = float(bb[4] - bb[1])

    sx = (spec.outer_w + 1.0) / max(1.0, wx)
    sz = (spec.outer_h + 1.0) / max(1.0, hz)
    # Keep front half-relief generous: scale Y so the front ~55% of the neural thickness equals relief_depth_mm!
    target_total_y = relief_depth_mm / 0.56
    sy = target_total_y / max(1.0, dy_raw)
    m = m.scale([sx, sy, sz])
    bb = m.bounding_box()
    # Center X=0, Z centered at z_mid, and place frontmost peak at Y = spec.y_front - relief_depth_mm!
    m = m.translate([
        -0.5 * (bb[0] + bb[3]),
        (spec.y_front - relief_depth_mm) - float(bb[1]),
        spec.z_mid - 0.5 * (bb[2] + bb[5]),
    ])

    # Slice rear flat cleanly at Y = spec.y_front + 1.8 mm (embeds 1.8 mm solidly into FrameChassis deck!)
    # AND clip cleanly to outer frame perimeter [-ow/2, +ow/2] x [0, oh]!
    clip_outer = mf.Manifold.cube(
        [spec.outer_w, relief_depth_mm + 8.0, spec.outer_h],
        center=False,
    ).translate([
        -0.5 * spec.outer_w,
        spec.y_front - relief_depth_mm - 5.0,
        0.0,
    ])
    # Exact inner sight window cutter (cleans any neural sag/webbing inside the 4x6" photo opening!)
    cut_sight = mf.Manifold.cube(
        [spec.sight_w, 60.0, spec.sight_h],
        center=False,
    ).translate([
        -0.5 * spec.sight_w,
        spec.y_front - relief_depth_mm - 10.0,
        spec.z_mid - 0.5 * spec.sight_h,
    ])
    sculpt_trimmed = (m ^ clip_outer) - cut_sight

    # Fuse with precision FrameChassis (crisp outer museum rim + support-free rabbet + keyholes!)
    chassis = build_frame_chassis(
        spec,
        include_outer_rim=True,
        include_inner_rim=False,
        include_keyholes=True,
        outer_rim_h=3.6,
    )
    combined = chassis + sculpt_trimmed
    # Ensure single largest solid component (drops any tiny detached floating neural speck if present!)
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))

    combined = _decimate_manifold_if_heavy(combined, max_tris=460_000)
    export_binary_stl_from_manifold(combined, out_stl)
    qa = audit_prop_stl(out_stl)
    return {
        "engine": "V9_FullFrame_Hy3D",
        "stl": str(out_stl),
        "raw_glb": str(raw_glb),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": qa,
    }


# ==============================================================================
# ENGINE 3 HELPERS: Per-Hero `384^3` RTX 3090 Sculpt Library & High-Relief Plaque
# ==============================================================================
def ensure_hero_sculpt_glb(
    concept_img: Path,
    cache_glb: Path,
    seed: int = 42,
    octree_resolution: int = 384,
) -> Path:
    """Run local RTX 3090 Hunyuan3D-2 once per isolated hero element and cache its GLB."""
    if cache_glb.is_file():
        return cache_glb
    cache_glb.parent.mkdir(parents=True, exist_ok=True)
    cfg = Local3DSculptConfig(
        model_repo="tencent/Hunyuan3D-2",
        subfolder="hunyuan3d-dit-v2-0",
        num_inference_steps=50,
        guidance_scale=5.5,
        octree_resolution=octree_resolution,
        num_chunks=20000,
        seed=seed,
        target_height_mm=100.0,
        enforce_symmetry=False,
    )
    run_local_hy3d_shape_raw(concept_img, cache_glb, side_img_path=None, cfg=cfg)
    return cache_glb


def load_hero_relief_plaque(
    raw_glb: Path,
    target_w_mm: Optional[float] = None,
    target_h_mm: Optional[float] = None,
    relief_depth_mm: float = 12.0,
    front_slice_frac: float = 0.58,
    mirror_x: bool = False,
    rot_y_deg: float = 0.0,
    max_tris: int = 65_000,
) -> mf.Manifold:
    """
    Convert a full-3D Hunyuan3D hero sculpt into a crisp, zero-float, high-relief 3D appliqué:
      - Auto-orients sculpted front strictly toward `-Y`
      - Scales proportionally by `target_w_mm` or `target_h_mm` (or exact both if both given)
      - Keeps the front `front_slice_frac` of its volume (slicing off the rear belly flat)
        and adds a clean 2.2 mm solid backing anchor skirt behind `Y = 0` so it welds seamlessly
        into the `FrameChassis` deck at `Y = spec.y_front`!
      - Local output coords: X centered at 0, Z centered at 0, flat mount plane at `Y = 0`
        (extending `-relief_depth_mm` forward toward `-Y`, anchor extending `+2.2 mm` toward `+Y`)!
    """
    # Empirically verified: Hunyuan3D-2 single-view front face maps to -Y under rot_x=90, rot_z=0!
    m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=100.0, rot_x_deg=90.0, rot_z_deg=0.0)
    m = _decimate_manifold_if_heavy(m, max_tris=max_tris)

    bb = m.bounding_box()
    wx = max(1e-3, float(bb[3] - bb[0]))
    dy = max(1e-3, float(bb[4] - bb[1]))
    hz = max(1e-3, float(bb[5] - bb[2]))

    if target_w_mm is not None and target_h_mm is not None:
        sx = target_w_mm / wx
        sz = target_h_mm / hz
    elif target_w_mm is not None:
        sx = sz = target_w_mm / wx
    elif target_h_mm is not None:
        sx = sz = target_h_mm / hz
    else:
        sx = sz = 1.0

    # Slice the front `front_slice_frac` so rounded relief faces forward and rear sits flat
    # First center X=0, Z=0, Y_min=0 (so Y spans 0 .. dy)
    m = m.translate([-0.5 * (bb[0] + bb[3]), -float(bb[1]), -0.5 * (bb[2] + bb[5])])
    slice_y = dy * float(front_slice_frac)
    sy = float(relief_depth_mm) / max(1e-3, slice_y)
    m = m.scale([sx, sy, sz])
    # Now front peak is at Y = 0, slice plane is at Y = relief_depth_mm!
    # Shift so slice plane is at Y = 0 and front peak is at Y = -relief_depth_mm!
    m = m.translate([0.0, -float(relief_depth_mm), 0.0])

    # Keep Y <= +2.2 mm (allows 2.2 mm solid penetration into the frame deck behind Y=0!)
    bb2 = m.bounding_box()
    clip = mf.Manifold.cube(
        [float(bb2[3] - bb2[0]) + 10.0, float(relief_depth_mm) + 8.0, float(bb2[5] - bb2[2]) + 10.0],
        center=False,
    ).translate([float(bb2[0]) - 5.0, -float(relief_depth_mm) - 5.8, float(bb2[2]) - 5.0])
    # Wait: clip upper Y at +2.2 mm!
    clip = mf.Manifold.cube(
        [float(bb2[3] - bb2[0]) + 10.0, float(relief_depth_mm) + 8.0, float(bb2[5] - bb2[2]) + 10.0],
        center=False,
    ).translate([float(bb2[0]) - 5.0, 2.2 - (float(relief_depth_mm) + 8.0), float(bb2[2]) - 5.0])
    plaque = m ^ clip

    if mirror_x:
        # Mirror cleanly across X=0 preserving outward face winding via Manifold.mirror
        plaque = plaque.mirror([1.0, 0.0, 0.0])

    if abs(rot_y_deg) > 1e-3:
        # Rotate in the front XZ plane (about the Y axis!)
        plaque = plaque.rotate([0.0, float(rot_y_deg), 0.0])

    return plaque


def place_on_frame_deck(
    plaque: mf.Manifold,
    x_mm: float,
    z_mm: float,
    y_lift_mm: float = 0.0,
    spec: FrameSpec = SPEC,
) -> mf.Manifold:
    """Position a local relief plaque (`Y=0` mount plane) onto the frame front deck (`Y = spec.y_front`)."""
    return plaque.translate([float(x_mm), float(spec.y_front - y_lift_mm), float(z_mm)])


# ==============================================================================
# HONEST 4-PANEL STUDIO AUDIT SHEET (REUSES `cosplaydad.cad.render`!)
# ==============================================================================
def render_frame_audit_sheet(
    stl_path: Path,
    out_sheet_jpg: Path,
    title: str = "",
    macro_box_frac: Tuple[float, float, float, float] = (0.08, 0.08, 0.56, 0.56),
    samples: int = 36,
) -> Dict[str, Path]:
    """
    Render a brutal, un-varnished 4-panel studio inspection sheet for a picture frame STL:
      1. Front 0° Orthographic Matte Clay (`render_ortho_clay_0deg`)
      2. 3/4 Raking Matte Clay (`render_stl`, preset='clay', azim=34°, elev=20°)
      3. Cast Antique Bronze Hero (`render_stl`, preset='bronze', azim=-24°, elev=16°)
      4. High-Res Detail Macro Crop of the 3/4 Raking Matte Clay (exposes true sharpness!)
    Serialized cleanly under `acquire_blender_gpu_lock()`.
    """
    stl_path = Path(stl_path)
    out_sheet_jpg = Path(out_sheet_jpg)
    out_sheet_jpg.parent.mkdir(parents=True, exist_ok=True)

    stem = out_sheet_jpg.stem
    p_ortho = out_sheet_jpg.parent / f"{stem}_01_ortho_clay.png"
    p_clay34 = out_sheet_jpg.parent / f"{stem}_02_clay_34.png"
    p_bronze = out_sheet_jpg.parent / f"{stem}_03_bronze_hero.png"

    # NOTE: `render_ortho_clay_0deg` acquires `acquire_blender_gpu_lock()` internally!
    # Calling it outside our lock prevents non-reentrant file-lock deadlock.
    render_ortho_clay_0deg(stl_path, p_ortho, width=840, height=1050, samples=samples, bg_white=False)
    with acquire_blender_gpu_lock():
        render_stl(stl_path, p_clay34, preset="clay", width=1100, height=1100, samples=samples, azim_deg=34.0, elev_deg=18.0)
        render_stl(stl_path, p_bronze, preset="weapon_hero", width=1100, height=1100, samples=samples, azim_deg=-24.0, elev_deg=14.0)

    im_o = Image.open(p_ortho).convert("RGB")
    im_c = Image.open(p_clay34).convert("RGB")
    im_b = Image.open(p_bronze).convert("RGB")

    # Extract high-res detail macro crop from the 3/4 raking clay render!
    cw, ch = im_c.size
    x0, y0, x1, y1 = [
        int(round(macro_box_frac[0] * cw)),
        int(round(macro_box_frac[1] * ch)),
        int(round(macro_box_frac[2] * cw)),
        int(round(macro_box_frac[3] * ch)),
    ]
    im_m = im_c.crop((x0, y0, x1, y1))

    # Compose 4-across crisp board (or 2x2 large-detail board — 2x2 gives huge macro readability!)
    tw, th = 680, 680
    hdr = 42 if title else 12
    pad = 12
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 2 + pad * 3 + hdr), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(20)
    f_lbl = _load_font(16)

    if title:
        draw.text((16, 10), title, fill=(246, 222, 150), font=f_hdr)

    panels = [
        (0, 0, im_o, "1. FRONT 0° ORTHOGRAPHIC CLAY (True Relief & Proportions)"),
        (1, 0, im_c, "2. 3/4 RAKING MATTE CLAY (Depth & Printability Audit)"),
        (0, 1, im_b, "3. ANTIQUE CAST BRONZE HERO (Finish Read)"),
        (1, 1, im_m, "4. DETAIL MACRO CROP (True Geometry Sharpness)"),
    ]
    for col, row, im, lbl in panels:
        px = pad + col * (tw + pad)
        py = hdr + pad + row * (th + pad)
        draw.rectangle([px, py, px + tw, py + th], fill=(20, 24, 32), outline=(65, 76, 96), width=2)
        draw.rectangle([px, py, px + tw, py + 28], fill=(24, 30, 42))
        draw.text((px + 10, py + 5), lbl, fill=(215, 226, 242), font=f_lbl)
        scale = min((tw - 8) / im.width, (th - 34) / im.height)
        nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
        r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        sheet.paste(r, (px + (tw - nw) // 2, py + 30 + (th - 32 - nh) // 2))

    sheet.save(out_sheet_jpg, quality=92)
    return {
        "sheet": out_sheet_jpg,
        "ortho": p_ortho,
        "clay34": p_clay34,
        "bronze": p_bronze,
    }


def compose_wide_blind_frame_sheet(
    candidates: Dict[str, Dict[str, Any]],
    target_concept_img: Path,
    out_path: Path,
    seed: int = 42,
    key_out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    High-resolution, zero-wasted-space BLIND SHUFFLED comparison sheet designed specifically
    for picture frames:
      Left column : TARGET CONCEPT REFERENCE
      Right rows  : OPTION A, OPTION B [, OPTION C], each displaying 4 FULL-SIZE HORIZONTAL
                    panels (`Ortho Clay | 3/4 Raking Clay | Cast Bronze | Detail Macro`) at
                    ~440x460 px EACH so blind judges see every single petal, scroll, & muzzle!
    """
    import random

    rng = random.Random(seed)
    ids = list(candidates.keys())
    shuffled = list(ids)
    rng.shuffle(shuffled)
    letters = ["A", "B", "C", "D"][: len(shuffled)]
    mapping = {ltr: cid for ltr, cid in zip(letters, shuffled)}

    def _fit(im: Image.Image, tw: int, th: int, bg=(16, 19, 25)) -> Image.Image:
        im = im.convert("RGB")
        sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
        r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (tw, th), bg)
        tile.paste(r, ((tw - nw) // 2, (th - nh) // 2))
        return tile

    pw, ph = 420, 440
    concept_w = 460
    hdr_h = 46
    row_hdr = 32
    row_h = ph + row_hdr + 8
    pad = 12

    total_w = pad + concept_w + pad + (pw * 4 + pad * 3) + pad
    total_h = hdr_h + len(letters) * (row_h + pad) + pad
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_hdr = _load_font(20)
    f_lbl = _load_font(18)
    f_sm = _load_font(14)

    dr.text(
        (16, 12),
        f"BLIND UNLABELED HIGH-RES FRAME COMPARISON ({' vs '.join(letters)}) — WHICH OPTION BEST MATCHES TARGET?",
        fill=(246, 222, 150),
        font=f_hdr,
    )

    c_im = Image.open(target_concept_img).convert("RGB")
    dr.rectangle([pad, hdr_h, pad + concept_w, total_h - pad], outline=(218, 178, 92), width=2)
    dr.text((pad + 12, hdr_h + 8), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=f_lbl)
    sheet.paste(_fit(c_im, concept_w - 12, total_h - hdr_h - pad * 2 - 36), (pad + 6, hdr_h + 34))

    badge_cols = [(80, 185, 255), (255, 165, 80), (185, 125, 255), (90, 230, 160)]
    for idx, ltr in enumerate(letters):
        cid = mapping[ltr]
        spec_d = candidates[cid]
        ry = hdr_h + idx * (row_h + pad)
        rx = pad + concept_w + pad
        row_w = pw * 4 + pad * 3
        dr.rectangle([rx, ry, rx + row_w, ry + row_h], fill=(17, 21, 29), outline=(72, 84, 106), width=2)
        dr.rectangle([rx, ry, rx + 145, ry + row_hdr], fill=badge_cols[idx])
        dr.text((rx + 18, ry + 6), f"OPTION {ltr}", fill=(12, 15, 21), font=f_lbl)
        dr.text(
            (rx + 162, ry + 8),
            "1. Front 0° Ortho Clay     |     2. 3/4 Raking Clay     |     3. Antique Cast Bronze     |     4. Detail Macro Zoom",
            fill=(195, 208, 226),
            font=f_sm,
        )

        # Load 4 raw panels (ortho, clay34, bronze, macro) directly from disk or slice from 2x2 sheet!
        im_o = Image.open(spec_d["ortho"]).convert("RGB")
        im_c = Image.open(spec_d["clay34"]).convert("RGB")
        im_b = Image.open(spec_d["bronze"]).convert("RGB")
        mf = spec_d.get("macro_box_frac", (0.14, 0.14, 0.54, 0.54))
        cw, ch = im_c.size
        im_m = im_c.crop((int(mf[0] * cw), int(mf[1] * ch), int(mf[2] * cw), int(mf[3] * ch)))
        for p_i, pim in enumerate((im_o, im_c, im_b, im_m)):
            px = rx + p_i * (pw + pad)
            sheet.paste(_fit(pim, pw - 4, ph - 4), (px + 2, ry + row_hdr + 4))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=93)
    key = {"sheet_path": str(out_path), "seed": seed, "options": mapping, "reverse": {v: k for k, v in mapping.items()}}
    if key_out_path is not None:
        kp = Path(key_out_path)
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key
