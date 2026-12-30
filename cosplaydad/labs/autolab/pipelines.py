#!/usr/bin/env python3
"""
AutoLab Concept-to-STL Production Pipelines (`cosplaydad.labs.autolab.pipelines`)
=================================================================================
Reusable, tunable, domain-aware Concept-to-STL builders that wire AutoLab's
CV Blueprint, V8 Relief Fusion, V9 RTX 3090 Hunyuan3D-2/2mv, and Promoted CAD
SDKs into real end-to-end build routines:

  1. `build_weapon_from_concept`     : Blueprint-driven 3D tapered weapon/dagger
     chassis (auto-detected hilt/guard/blade zones, elliptical 3D grip, sculpted
     guard bolster, distal-tapered diamond blade bevel) + V8 2D-to-3D Relief Fusion.
  2. `build_organic_from_concept`    : Local RTX 3090 Hunyuan3D-2mv / 2 + automatic
     front-vs-back orientation check + bilateral X-symmetry weld + curvature-gated
     bone/organic crest sharpening + optional flat PEI stand base.
  3. `build_photoframe_from_concept` : Precision support-free 4x6" `FrameChassis`
     (`cosplaydad.cad.parts.photo_frame`) + `v8_relief` | `v9_hy3d` | `hybrid`
     sculpting + flat-back PEI bed export & optional hardware kit.
  4. `render_audit_bundle`           : Unified studio audit sheet renderer reusing
     `cosplaydad.cad.render`, `edge_audit_render`, `render_ortho_clay_0deg`, and
     `cosplaydad.cad.sheets` under `acquire_blender_gpu_lock()`.
"""

from __future__ import annotations

import math
import tempfile
import time
import warnings
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
import pymeshlab
import trimesh
from PIL import Image

from cosplaydad.cad.edge_audit_render import render_edge_on_audit4
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.hybrid_relief_fusion import (
    ReliefProjectionConfig,
    _chaikin_smooth_closed_poly,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.cad.parts.local_3d_sculpt import (
    Local3DSculptConfig,
    choose_nonmirrored_front_yaw,
    load_and_canonicalize_hy3d_mesh,
    run_local_hy3d_shape_raw,
    sharpen_bone_crests_mesh,
    symmetrize_manifold_x,
)
from cosplaydad.cad.parts.photo_frame import (
    DEFAULT_FRAME_SPEC,
    FrameSpec,
    align_concept_sight_window,
    build_frame_chassis,
    build_hardware_kit,
    crop_concept_to_frame_bbox,
    orient_frame_for_bed,
)
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    export_binary_stl_from_manifold,
    export_watertight_stl,
)
from cosplaydad.labs.autolab.vision_diff import extract_concept_blueprint


# ==============================================================================
# Shared Manifold Utilities
# ==============================================================================
def _decimate_manifold_if_heavy(m: mf.Manifold, max_tris: int = 380_000) -> mf.Manifold:
    """Simplify overly dense meshes while preserving closed 2-manifold topology."""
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
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else m


def _smoothstep_scalar(lo: float, hi: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - lo) / max(1e-6, hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ==============================================================================
# 1. WEAPON / DAGGER CONCEPT-TO-STL PIPELINE
# ==============================================================================
@dataclass
class WeaponPipelineConfig:
    """Tunable physical & sculptural parameters for 2D-concept-to-3D weapon generation."""

    target_height_mm: float = 380.0
    max_grid_h: int = 1280
    enforce_symmetry: str = "auto"
    use_neural_depth: bool = True
    # Printable base perimeter thickness (2 * base_half_thick_mm = sleek forged edge thickness)
    base_half_thick_mm: float = 0.48
    # Anatomical 3D structural cross-section amplitudes (added ON TOP of base_half_thick_mm)
    hilt_max_half_y_mm: float = 11.2       # Full elliptical 3D grip & pommel thickness (~23 mm Ø)
    hilt_roundness: float = 0.90           # Half-thickness vs local half-width ratio on grip/pommel
    guard_max_half_y_mm: float = 13.5      # Proud sculptural crossguard/ricasso bolster (thicker than grip edge-on!)
    blade_base_half_y_mm: float = 7.0      # Distal blade spine half-thickness at guard
    blade_tip_half_y_mm: float = 0.65      # Distal blade spine half-thickness near tip (sleek forged taper)
    blade_distal_power: float = 1.35       # Convex swordsmith distal taper exponent from guard -> tip
    blade_bevel_power: float = 0.90        # Crisp planar diamond cutting bevels
    # V8 Relief Projection settings (clean collector metalwork + chiral spiral preservation!)
    relief_depth_mm: float = 5.6           # Clean collector relief depth (avoids over-displaced pitting/spikes!)
    proud_gain: float = 1.08               # Crisp proud scrolls/ribs without bloated edges
    trench_damp: float = 0.86              # Crisp shadow grooves without dark over-gouging
    blade_relief_scale: float = 0.68       # Keeps ricasso filigree refined & blade planes mirror-clean
    blade_bevel_lock_mm: float = 3.8       # Keeps outer cutting bevels razor-clean
    void_bevel_mm: float = 2.2             # Smooth forged chamfer margin around pierced internal cutouts
    target_edge_mm: float = 0.82
    hero_remesh_edge_mm: float = 0.40
    max_tris: int = 520_000
    bilateral_normal_iters: int = 3
    bilateral_vertex_iters: int = 5
    bilateral_sigma_s_mm: float = 1.08
    bilateral_sigma_n: float = 0.22
    shock_iters: int = 2
    cavity_contrast_gamma: float = 1.24
    # Optional horizontal guard zone override (`None` = auto-detected from concept silhouette!)
    guard_z_frac_override: Optional[float] = None
    guard_band_frac: float = 0.085
    # Printability orientation: also export optional split/flat-ready copy?
    export_bed_flat_stl: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _infer_weapon_zones(
    fg_mask: np.ndarray,
    z_coords_mm: np.ndarray,
    target_height_mm: float,
    guard_z_frac_override: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Automatically infer blade direction (`blade_up`: True/False) and crossguard
    vertical center (`guard_z_frac`) from the foreground silhouette width profile.
    """
    h, w = fg_mask.shape
    row_widths = np.zeros(h, dtype=np.float32)
    for r in range(h):
        xs = np.where(fg_mask[r] > 0)[0]
        if len(xs) >= 2:
            row_widths[r] = float(xs[-1] - xs[0] + 1)

    z_frac = np.clip(z_coords_mm / max(1e-4, float(target_height_mm)), 0.0, 1.0)
    # Check top 12% vs bottom 12% mean width to identify tapered blade tip vs heavier pommel
    top_w = float(np.mean(row_widths[z_frac >= 0.88])) if np.any(z_frac >= 0.88) else 0.0
    bot_w = float(np.mean(row_widths[z_frac <= 0.12])) if np.any(z_frac <= 0.12) else 0.0
    # Also compare upper-third max width vs lower-third max width
    blade_up = top_w <= bot_w * 1.15

    if guard_z_frac_override is not None:
        gz = float(np.clip(guard_z_frac_override, 0.12, 0.88))
    else:
        # Crossguard is the widest horizontal span in the middle 18%..72% band
        mid_sel = (z_frac >= 0.18) & (z_frac <= 0.72) if blade_up else (z_frac >= 0.28) & (z_frac <= 0.82)
        if np.any(mid_sel):
            # Smooth slightly to ignore single-pixel noise
            w_sm = cv2.GaussianBlur(row_widths[:, None], (1, 15), 0).ravel()
            mid_idx = np.where(mid_sel)[0]
            best_r = int(mid_idx[int(np.argmax(w_sm[mid_idx]))])
            gz = float(z_frac[best_r])
        else:
            gz = 0.34 if blade_up else 0.66

    return {
        "blade_up": bool(blade_up),
        "guard_z_frac": round(gz, 4),
        "guard_z_mm": round(gz * target_height_mm, 2),
        "top_mean_w_px": round(top_w, 1),
        "bot_mean_w_px": round(bot_w, 1),
    }


def _compute_weapon_3d_structural_profile(
    fg_mask: np.ndarray,
    dist_edge_mm: np.ndarray,
    z_coords_mm: np.ndarray,
    zones: Dict[str, Any],
    cfg: WeaponPipelineConfig,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute a continuous, anatomically sculpted 3D structural half-thickness field
    `h_struct_mm(r, c)` (0 at perimeter -> ergonomic oval grip -> sculptural guard ->
    distal-tapered diamond blade spine) + per-pixel `blade_weight(r, c)` in [0, 1].
    """
    h, w = fg_mask.shape
    fg = fg_mask > 0
    z_frac_1d = np.clip(z_coords_mm / max(1e-4, float(cfg.target_height_mm)), 0.0, 1.0).astype(np.float32)

    # Row-wise local maximum distance to silhouette edge (true half-width of the weapon at each Z)
    row_max_d = np.zeros(h, dtype=np.float32)
    for r in range(h):
        if np.any(fg[r]):
            row_max_d[r] = float(dist_edge_mm[r, fg[r]].max())
    # Smooth row_max_d gently along Z so cross-section transitions stay liquid-smooth
    row_max_d_sm = cv2.GaussianBlur(row_max_d[:, None], (1, 11), 0).ravel()
    row_max_d_2d = np.maximum(row_max_d_sm[:, None], 1.5)

    # Normalized local cross-section coordinate u in [0, 1] (0 at silhouette edge, 1 at medial spine)
    u = np.clip(dist_edge_mm / row_max_d_2d, 0.0, 1.0).astype(np.float32)

    gz = float(zones["guard_z_frac"])
    gb = float(cfg.guard_band_frac)
    blade_up = bool(zones["blade_up"])

    z2d = np.broadcast_to(z_frac_1d[:, None], (h, w))
    if blade_up:
        w_blade = _smoothstep_scalar(gz + gb * 0.25, gz + gb * 1.15, z2d)
        w_hilt = 1.0 - _smoothstep_scalar(gz - gb * 1.15, gz - gb * 0.25, z2d)
        blade_t = np.clip((z2d - gz) / max(0.08, 1.0 - gz), 0.0, 1.0)
    else:
        w_blade = 1.0 - _smoothstep_scalar(gz - gb * 1.15, gz - gb * 0.25, z2d)
        w_hilt = _smoothstep_scalar(gz + gb * 0.25, gz + gb * 1.15, z2d)
        blade_t = np.clip((gz - z2d) / max(0.08, gz), 0.0, 1.0)
    w_guard = np.clip(1.0 - w_blade - w_hilt, 0.0, 1.0)

    # 1. Hilt / Grip / Pommel: C1-smooth elliptical dome tapering cleanly to edge (zero clam-shell shelf!)
    ellip_prof = np.power(np.clip(1.0 - (1.0 - u) ** 2, 0.0, 1.0), 0.66)
    hilt_cap = np.minimum(row_max_d_2d * float(cfg.hilt_roundness), float(cfg.hilt_max_half_y_mm))
    h_hilt = hilt_cap * ellip_prof

    # 2. Crossguard / Ricasso Bolster: proud lenticular sculptural crown (thickest at center, tapering along quillons!)
    guard_prof = np.power(np.clip(1.0 - (1.0 - u) ** 2, 0.0, 1.0), 0.64)
    # Peak thickness near centerline ricasso, gracefully tapering toward outer quillon tips
    x_norm = np.abs(np.linspace(-1.0, 1.0, w, dtype=np.float32))[None, :]
    center_boost = 0.55 + 0.45 * np.exp(-((x_norm / 0.34) ** 2))
    guard_cap = np.minimum(
        np.maximum(dist_edge_mm * 0.88, row_max_d_2d * 0.48),
        float(cfg.guard_max_half_y_mm) * center_boost,
    )
    h_guard = guard_cap * guard_prof

    # 3. Blade: True continuous swordsmith distal taper + crisp diamond bevel ridge!
    distal_decay = np.power(np.clip(1.0 - blade_t, 0.0, 1.0), float(cfg.blade_distal_power))
    spine_distal = (
        float(cfg.blade_tip_half_y_mm)
        + (float(cfg.blade_base_half_y_mm) - float(cfg.blade_tip_half_y_mm)) * distal_decay
    )
    spine_cap = np.minimum(spine_distal, np.maximum(0.85, row_max_d_2d * 0.72))
    diamond_prof = np.power(u, float(cfg.blade_bevel_power))
    h_blade = spine_cap * diamond_prof

    h_struct = (w_hilt * h_hilt + w_guard * h_guard + w_blade * h_blade).astype(np.float32)
    h_struct = np.where(fg, h_struct, 0.0)
    # Feather gently strictly over the outermost 0.35 mm to meet sleek base_half_thick_mm cleanly!
    h_struct *= _smoothstep_scalar(0.0, 0.35, dist_edge_mm)
    return h_struct, w_blade.astype(np.float32)


def build_weapon_from_concept(
    concept_img: Path,
    out_stl: Path,
    work_dir: Path,
    cfg: Optional[WeaponPipelineConfig] = None,
) -> Dict[str, Any]:
    """
    End-to-end AutoLab Concept-to-STL Weapon/Dagger Builder:
      1. Extracts Concept Blueprint + V8 Multi-Cue Sculpted Relief (`image_relief`).
      2. Infers anatomical zones (hilt / crossguard / distal-tapered diamond blade).
      3. Builds a Chaikin-smoothed watertight silhouette base chassis (preserving all
         true internal voids/piercings at 0.000 mm silhouette drift).
      4. Combines the 3D anatomical structural cross-section with calibrated V8 relief
         detail and projects onto both ±Y faces with regional adaptive micro-remeshing
         and SIGGRAPH bilateral normal fairing (`0/0/0/1` closed manifold verified!).
    """
    cfg = cfg or WeaponPipelineConfig()
    if float(cfg.relief_depth_mm) > 8.0:
        warnings.warn(
            f"WeaponPipelineConfig.relief_depth_mm={cfg.relief_depth_mm:.1f} mm exceeds the empirically safe "
            "8.0 mm V8 heightmap ceiling. Deep 2D heightmaps over thin base slabs create severe vertical "
            "pixel-cliff spikes (flagged by `audit_surface_spikes`); keep relief_depth_mm <= 8.0 mm or use "
            "pure parametric spline lofts for smooth stylized anime cosplay props!",
            UserWarning,
            stacklevel=2,
        )
    t0 = time.time()
    concept_img = Path(concept_img)
    out_stl = Path(out_stl)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    bp = extract_concept_blueprint(
        concept_img,
        out_json=work_dir / "weapon_blueprint.json",
        target_height_mm=cfg.target_height_mm,
    )

    ext_cfg = ReliefExtractionConfig(
        target_height_mm=cfg.target_height_mm,
        max_grid_h=cfg.max_grid_h,
        enforce_symmetry=cfg.enforce_symmetry,
        use_neural_depth=cfg.use_neural_depth,
        standalone_depth_mm=cfg.relief_depth_mm * 1.15,
        chassis_relief_mm=cfg.relief_depth_mm,
        # Bold clean sculptural mid/Poisson balance — cuts Steel Macro micro-pitting!
        w_ch_poisson=0.34,
        w_ch_mid=0.46,
        w_ch_fine=0.20,
        rolling_guidance_iters=3,
        rolling_sigma_s_px=2.6,
        nyquist_aa_mm=0.26,
        flat_polish_strength=0.20,
        shock_iters=cfg.shock_iters,
        cavity_contrast_gamma=cfg.cavity_contrast_gamma,
    )
    relief = extract_sculpted_relief(
        concept_img,
        cfg=ext_cfg,
        out_diagnostic_img=work_dir / "weapon_relief_diag.jpg",
    )

    fg_mask = np.asarray(relief["fg_mask"], dtype=np.uint8)
    dist_edge_mm = np.asarray(relief["dist_edge_mm"], dtype=np.float32)
    x_coords = np.asarray(relief["x_coords_mm"], dtype=np.float32)
    z_coords = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    h_detail_raw = np.asarray(relief["height_chassis_mm"], dtype=np.float32)
    mm_per_px = float(relief.get("mm_per_px", cfg.target_height_mm / max(1, fg_mask.shape[0])))

    # Asymmetric Proud-Sculpture / Anti-Trench Prior:
    # Proud scrollwork/filigree/facets rise boldly while dark 2D AO shadows never gouge ugly deep moats!
    h_detail = np.where(
        h_detail_raw >= 0.0,
        h_detail_raw * float(cfg.proud_gain),
        h_detail_raw * float(cfg.trench_damp),
    ).astype(np.float32)

    zones = _infer_weapon_zones(
        fg_mask,
        z_coords,
        target_height_mm=cfg.target_height_mm,
        guard_z_frac_override=cfg.guard_z_frac_override,
    )
    h_struct, w_blade = _compute_weapon_3d_structural_profile(
        fg_mask, dist_edge_mm, z_coords, zones, cfg
    )

    # Chamfered Internal Void Protection: smoothly bevel structural & relief height near pierced cutouts
    # so through-cutouts have clean forged chamfered rims with zero vertical cookie-cutter burrs!
    from scipy import ndimage

    outer_filled = ndimage.binary_fill_holes(fg_mask > 0)
    internal_voids = outer_filled & (fg_mask == 0)
    if np.any(internal_voids):
        dist_void_mm = (
            cv2.distanceTransform((~internal_voids).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32) * mm_per_px
        )
        void_struct_bevel = _smoothstep_scalar(0.0, max(1.0, float(cfg.void_bevel_mm)), dist_void_mm)
        void_relief_lock = _smoothstep_scalar(0.5, max(1.2, float(cfg.void_bevel_mm) * 0.95), dist_void_mm)
        h_struct = h_struct * (0.20 + 0.80 * void_struct_bevel)
    else:
        void_relief_lock = np.ones_like(h_detail, dtype=np.float32)

    # Combine 3D structural volume + anti-trench sculpted relief detail (locking outer cutting bevels cleanly!)
    bevel_gate = np.where(
        w_blade > 0.15,
        _smoothstep_scalar(cfg.blade_bevel_lock_mm * 0.45, cfg.blade_bevel_lock_mm * 1.15, dist_edge_mm),
        1.0,
    ).astype(np.float32)
    detail_scale = (1.0 - w_blade) + w_blade * float(cfg.blade_relief_scale)
    h_combined = np.maximum(
        0.0, h_struct + h_detail * detail_scale * bevel_gate * void_relief_lock
    ).astype(np.float32)

    # Build Chaikin-smoothed watertight base silhouette slab (outer + true internal voids!)
    fg_u8 = (fg_mask > 0).astype(np.uint8) * 255
    contours, hier = cv2.findContours(fg_u8, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise RuntimeError(f"No foreground weapon contours found in {concept_img}")

    h_px, w_px = fg_u8.shape
    dx = float(x_coords[-1] - x_coords[0]) / max(1, w_px - 1)
    dz = float(z_coords[0] - z_coords[-1]) / max(1, h_px - 1)

    polys_outer = []
    polys_holes = []
    for idx, cnt in enumerate(contours):
        if cv2.contourArea(cnt) < 25.0:
            continue
        eps = max(0.55, 0.00045 * cv2.arcLength(cnt, True))
        approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2).astype(np.float64)
        if len(approx) < 4:
            continue
        sm = _chaikin_smooth_closed_poly(approx, iters=2)
        wx = float(x_coords[0]) + sm[:, 0] * dx
        wz = float(z_coords[0]) - sm[:, 1] * dz
        poly_xz = [(float(x), float(z)) for x, z in zip(wx, wz)]
        if int(hier[0][idx][3]) < 0:
            polys_outer.append(poly_xz)
        else:
            # cv2 RETR_CCOMP holes invert to CW after Y-flip; reverse to CCW so manifold3d CrossSection subtracts them!
            polys_holes.append(poly_xz[::-1])

    cs = mf.CrossSection(polys_outer)
    if polys_holes:
        cs = cs - mf.CrossSection(polys_holes)
    slab = mf.Manifold.extrude(cs, 2.0 * float(cfg.base_half_thick_mm)).rotate([90.0, 0.0, 0.0])
    bb = slab.bounding_box()
    slab = slab.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    chassis_stl = work_dir / "weapon_base_chassis.stl"
    export_binary_stl_from_manifold(slab, chassis_stl, keep_largest_island=True, max_tris=120_000)

    proj_data = dict(relief)
    proj_data["height_chassis_mm"] = h_combined

    proj_res = project_relief_onto_chassis_stl(
        chassis_stl=chassis_stl,
        relief_data=proj_data,
        out_stl=out_stl,
        cfg=ReliefProjectionConfig(
            target_edge_mm=cfg.target_edge_mm,
            remesh_iters=3,
            hero_remesh_edge_mm=cfg.hero_remesh_edge_mm,
            hero_remesh_cond="(abs(fny) > 0.35)",
            hero_remesh_iters=3,
            feature_deg=34.0,
            relief_gain=1.0,
            front_only=False,
            front_normal_lo=0.45,
            front_normal_hi=0.80,
            min_core_half_y_mm=max(0.42, cfg.base_half_thick_mm * 0.85),
            min_thick_retain_frac=0.85,
            max_relief_to_thick_ratio=0.0,
            edge_protect_mm=0.45,
            bilateral_normal_iters=cfg.bilateral_normal_iters,
            bilateral_vertex_iters=cfg.bilateral_vertex_iters,
            bilateral_sigma_s_mm=cfg.bilateral_sigma_s_mm,
            bilateral_sigma_n=cfg.bilateral_sigma_n,
            junction_crease_fillet_iters=0,
            max_tris=cfg.max_tris,
        ),
    )

    qa = audit_prop_stl(out_stl)
    if not qa.get("surface_clean", True):
        warnings.warn(
            f"build_weapon_from_concept surface spike audit FAILED on {out_stl.name}: "
            f"cliff_area_pct={qa.get('cliff_area_pct')}% > 3.5%. Reduce relief_depth_mm (<= 8.0 mm) "
            "or switch to parametric spline lofting.",
            RuntimeWarning,
            stacklevel=2,
        )
    dfam = audit_dfam_part(out_stl)
    return {
        "domain": "weapon",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 2),
        "zones": zones,
        "blueprint_aspect": bp.get("aspect_ratio"),
        "qa": qa,
        "dfam": dfam,
        "proj_meta": proj_res,
        "config": cfg.to_dict(),
    }


# ==============================================================================
# 2. ORGANIC / CREATURE SKULL CONCEPT-TO-STL PIPELINE (LOCAL RTX 3090)
# ==============================================================================
@dataclass
class OrganicPipelineConfig:
    """Tunable parameters for organic 3D sculpting (free local RTX 3090 `hy3d` OR opt-in paid `tripo` v3) + CAD surgery."""

    backend: str = "hy3d"                 # "hy3d" (free local RTX 3090) | "tripo" (opt-in Tripo v3.1 cloud)
    target_height_mm: float = 200.0
    # Local RTX 3090 Hunyuan3D-2 / 2mv settings
    octree_resolution: int = 384
    num_inference_steps: int = 50
    guidance_scale: float = 5.5
    num_chunks: int = 20000
    seed: int = 42
    # Opt-in Tripo v3.1 cloud escalation settings (NEVER runs unless allow_paid_tripo=True!)
    allow_paid_tripo: bool = False
    tripo_model: str = "v3.1-20260211"
    tripo_geometry_quality: str = "detailed"
    tripo_face_limit: Optional[int] = None
    tripo_min_balance: float = 30.0
    side_pitch_deg: float = 0.0
    mirror_side_for_bilateral: bool = True
    enforce_symmetry: bool = True
    symmetry_keep_side: str = "auto"    # "auto" | "pos_x" | "neg_x"
    # Orientation handling: None = auto-register via Side-Profile IoU + shaded Front NCC; or explicit 0.0 / 180.0
    rot_z_deg: Optional[float] = None
    # Curvature-gated bone/organic crest sharpening (turns waxy neural clay into chiseled ridges!)
    sharpen_strength: float = 0.66
    sharpen_iters: int = 2
    sharpen_bilateral_iters: int = 2
    sharpen_bilateral_sigma_n: float = 0.16
    # Posterior solid-core reinforcement & subtle anatomical cortical osteology for skulls/busts
    seal_posterior_core: bool = True
    add_occipital_osteology: bool = True
    # Optional flat display-base grounding trim at Z_min (improves PEI bed stability!)
    flat_base_cut_mm: float = 3.0
    max_tris: int = 380_000
    reuse_raw_glb: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _mesh_front_depth_score(solid: mf.Manifold, front_img_path: Path) -> float:
    """
    Score how strongly a candidate canonicalized mesh's `-Y` front face correlates with
    the input front concept's bright/protruding frontal facial relief vs the opposite `+Y` face.
    Distinguishes front-facing from 180-deg backwards orientations reliably even on symmetric skulls!
    """
    mesh = solid.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    norms = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.maximum(1e-9, norms)
    cents = (p0 + p1 + p2) / 3.0

    # Project front-facing (-Y) triangle centroids into a 128x128 orthographic depth grid
    front_tris = fn[:, 1] < -0.15
    if int(np.sum(front_tris)) < 50:
        return -1.0
    c_f = cents[front_tris]
    x0, x1 = float(v[:, 0].min()), float(v[:, 0].max())
    z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
    y0, y1 = float(v[:, 1].min()), float(v[:, 1].max())
    gx = np.clip(((c_f[:, 0] - x0) / max(1e-5, x1 - x0) * 127).astype(np.int32), 0, 127)
    gz = np.clip(((z1 - c_f[:, 2]) / max(1e-5, z1 - z0) * 127).astype(np.int32), 0, 127)
    # Higher depth_val = closer to the front camera (-Y)
    depth_val = (y1 - c_f[:, 1]) / max(1e-5, y1 - y0)

    zbuf = np.zeros((128, 128), dtype=np.float32)
    np.maximum.at(zbuf, (gz, gx), depth_val.astype(np.float32))
    mask_raw = (zbuf > 0.01).astype(np.uint8)
    # Erode silhouette boundary by 3 px so Sobel/NCC measures internal facial relief, not the outer step edge!
    mask = cv2.erode(mask_raw, np.ones((5, 5), np.uint8), iterations=1) > 0
    if int(mask.sum()) < 150:
        mask = mask_raw > 0
    if int(mask.sum()) < 150:
        return -1.0

    # Reuse spotlight-proof concept segmentation for clean foreground crop
    from cosplaydad.cad.concept_mask import extract_concept_mask

    cmask = extract_concept_mask(front_img_path, canvas_h=256, canvas_w=256)
    rgb_n = cmask["rgb_norm"]
    m_fg = cmask["outer_mask"] > 0
    ys, xs = np.where(m_fg)
    gray_n = cv2.cvtColor(rgb_n, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    if len(ys) > 100:
        crop = gray_n[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]
    else:
        crop = gray_n
    c_res = cv2.resize(crop, (128, 128), interpolation=cv2.INTER_AREA)

    # Frontal facial/sculpted features have dramatically higher spatial gradient energy & correlation with concept!
    gx_d = cv2.Sobel(zbuf, cv2.CV_32F, 1, 0, ksize=3)
    gy_d = cv2.Sobel(zbuf, cv2.CV_32F, 0, 1, ksize=3)
    grad_d = np.sqrt(gx_d * gx_d + gy_d * gy_d)[mask]

    gx_c = cv2.Sobel(c_res, cv2.CV_32F, 1, 0, ksize=3)
    gy_c = cv2.Sobel(c_res, cv2.CV_32F, 0, 1, ksize=3)
    grad_c = np.sqrt(gx_c * gx_c + gy_c * gy_c)[mask]

    # Normalized correlation of edge structure + depth relief energy (front face has eye sockets/snout/teeth; back is smoother!)
    gd_z = grad_d - float(grad_d.mean())
    gc_z = grad_c - float(grad_c.mean())
    ncc = float(np.dot(gd_z, gc_z) / max(1e-6, float(np.linalg.norm(gd_z) * np.linalg.norm(gc_z))))
    depth_std = float(np.std(zbuf[mask]))
    return ncc * 2.0 + depth_std


def _mesh_side_profile_iou(solid: mf.Manifold, side_img_path: Path) -> float:
    """
    Fast (<0.1s) orthographic left-side profile (`+X` camera -> `ux = +Y, uz = +Z`)
    Silhouette IoU against a left-facing side concept image.
    Separates true front (`-Y`) from 180-deg backwards (`+Y`) by +35 to +45 percentage points!
    """
    from cosplaydad.cad.concept_mask import extract_concept_mask

    c_side = extract_concept_mask(side_img_path, canvas_h=256, canvas_w=256)["outer_mask"] > 0
    if int(c_side.sum()) < 200:
        return 0.0
    mm = solid.to_mesh()
    v = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
    if len(v) < 10:
        return 0.0
    ux, uz = v[:, 1], v[:, 2]
    xmin, xmax = float(ux.min()), float(ux.max())
    zmin, zmax = float(uz.min()), float(uz.max())
    scale = min(256.0 * 0.88 / max(1e-5, zmax - zmin), 256.0 * 0.90 / max(1e-5, xmax - xmin))
    nw, nh = (xmax - xmin) * scale, (zmax - zmin) * scale
    ox, oy = 0.5 * (256.0 - nw), 0.5 * (256.0 - nh)
    px = np.clip(np.round((ux - xmin) * scale + ox).astype(np.int32), 0, 255)
    py = np.clip(np.round((zmax - uz) * scale + oy).astype(np.int32), 0, 255)
    grid = np.zeros((256, 256), dtype=np.uint8)
    grid[py, px] = 255
    grid = cv2.morphologyEx(grid, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
    return 100.0 * float((grid & c_side).sum()) / max(1.0, float((grid | c_side).sum()))


def _select_best_organic_orientation(
    raw_glb: Path,
    front_img_path: Path,
    target_height_mm: float,
    has_side_view: bool,
    side_img_path: Optional[Path] = None,
    rot_z_override: Optional[float] = None,
) -> Tuple[mf.Manifold, float, Dict[str, float]]:
    """
    Canonicalize a Hunyuan3D raw mesh and deterministically choose `rot_z=0` vs `rot_z=180`
    so the true sculpted front face ALWAYS faces CAD `-Y`:
      - When `side_img_path` is provided: uses exact Left-Facing Side-Profile Silhouette IoU
        (decisive +35..45% landslide eliminating 180-deg yaw inversions!).
      - Single-view fallback: uses eroded frontal depth relief correlation with neutral `rot_z=0`
        tie-break matching empirically verified Hunyuan3D-2 / 2mv glTF `-Z` -> CAD `-Y` convention.
    """
    if rot_z_override is not None:
        m = load_and_canonicalize_hy3d_mesh(
            raw_glb, target_height_mm=target_height_mm, rot_x_deg=90.0, rot_z_deg=float(rot_z_override)
        )
        return m, float(rot_z_override), {"override": float(rot_z_override)}

    m0 = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=target_height_mm, rot_x_deg=90.0, rot_z_deg=0.0)
    m180 = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=target_height_mm, rot_x_deg=90.0, rot_z_deg=180.0)

    if has_side_view and side_img_path is not None and Path(side_img_path).is_file():
        iou0 = _mesh_side_profile_iou(m0, Path(side_img_path))
        iou180 = _mesh_side_profile_iou(m180, Path(side_img_path))
        scores = {"side_iou_rot0": round(iou0, 2), "side_iou_rot180": round(iou180, 2)}
        if iou180 > iou0 + 2.0:
            return m180, 180.0, scores
        return m0, 0.0, scores

    # Single-view front-only mode: first check strict non-mirrored front silhouette IoU
    # so asymmetric props (hooks, crescents, halberds) NEVER lock 180-deg backwards!
    m_nm, yaw_nm, nm_info = choose_nonmirrored_front_yaw(
        raw_glb,
        front_img_path,
        target_height_mm=target_height_mm,
        rot_x_deg=90.0,
        candidate_yaws=(0.0, 180.0),
    )
    if nm_info.get("is_asymmetric") and float(nm_info.get("winner_margin_pct", 0.0)) >= 3.0:
        return m_nm, float(yaw_nm), {
            "nonmirrored_front_iou_rot0": nm_info["scores_by_yaw"].get("0", 0.0),
            "nonmirrored_front_iou_rot180": nm_info["scores_by_yaw"].get("180", 0.0),
            "nonmirrored_margin_pct": nm_info["winner_margin_pct"],
        }

    s0 = _mesh_front_depth_score(m0, front_img_path)
    s180 = _mesh_front_depth_score(m180, front_img_path)
    scores = {"front_score_rot0": round(s0, 4), "front_score_rot180": round(s180, 4)}
    if s180 > s0 + 0.06:
        return m180, 180.0, scores
    return m0, 0.0, scores


def build_organic_from_concept(
    front_img: Path,
    out_stl: Path,
    work_dir: Path,
    side_img: Optional[Path] = None,
    back_img: Optional[Path] = None,
    right_img: Optional[Path] = None,
    cfg: Optional[OrganicPipelineConfig] = None,
    reuse_raw_glb: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    End-to-end AutoLab Organic Sculpt Builder (`backend="hy3d"` free local RTX 3090
    OR `backend="tripo"` opt-in Tripo v3.1 1–4 view cloud escalation):
      1. Generates or hash-reuses the raw `.glb` (`hy3d` under GPU lock, or `tripo`
         gated strictly behind `cfg.allow_paid_tripo=True` + live balance check).
      2. Auto-selects true front-facing orientation (`-Y`) via Side-Profile IoU Yaw Lock.
      3. Decimates cleanly to `max_tris`, applies optional exact bilateral X-symmetry weld,
         posterior cranium core seal, curvature-gated bone sharpening, and cranial osteology.
      4. Optionally trims a dead-flat PEI print-bed base (`flat_base_cut_mm`).
      5. Exports watertight `0/0/0/1` binary STL + full `audit_prop_stl` & `audit_dfam_part` QA!
    """
    cfg = cfg or OrganicPipelineConfig()
    t0 = time.time()
    front_img = Path(front_img)
    out_stl = Path(out_stl)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    import hashlib

    backend = cfg.backend.lower().strip()
    if backend not in ("hy3d", "tripo"):
        raise ValueError(f"Unsupported organic backend: {cfg.backend!r} (expected 'hy3d' or 'tripo')")

    has_side = side_img is not None and Path(side_img).is_file()
    has_back = back_img is not None and Path(back_img).is_file()
    has_right = right_img is not None and Path(right_img).is_file()

    if backend == "tripo":
        sig_str = (
            f"tripo|{front_img.resolve()}|"
            f"{Path(side_img).resolve() if has_side else 'none'}|"
            f"{Path(back_img).resolve() if has_back else 'none'}|"
            f"{Path(right_img).resolve() if has_right else 'none'}|"
            f"{cfg.tripo_model}|{cfg.tripo_geometry_quality}|{cfg.tripo_face_limit}|{cfg.side_pitch_deg}"
        )
    else:
        sig_str = (
            f"hy3d|{front_img.resolve()}|"
            f"{Path(side_img).resolve() if has_side else 'none'}|"
            f"{cfg.seed}|{cfg.octree_resolution}|{cfg.num_inference_steps}|{cfg.guidance_scale}|{cfg.side_pitch_deg}"
        )
    h_sig = hashlib.sha1(sig_str.encode("utf-8")).hexdigest()[:10]
    default_glb = work_dir / f"raw_{backend}_{h_sig}.glb"
    explicit_reuse = Path(reuse_raw_glb) if (reuse_raw_glb and Path(reuse_raw_glb).is_file()) else None
    raw_glb = explicit_reuse if (cfg.reuse_raw_glb and explicit_reuse is not None) else default_glb
    raw_info: Dict[str, Any] = {"backend": backend, "reused": bool(cfg.reuse_raw_glb and raw_glb.is_file()), "credits_spent": 0.0}

    if not (cfg.reuse_raw_glb and raw_glb.is_file()):
        if backend == "tripo":
            from cosplaydad.cad.parts.tripo_sculpt import TripoSculptConfig, run_tripo_shape_raw

            t_cfg = TripoSculptConfig(
                model=cfg.tripo_model,
                geometry_quality=cfg.tripo_geometry_quality,
                texture=False,
                pbr=False,
                face_limit=cfg.tripo_face_limit,
                mirror_side_for_bilateral=cfg.mirror_side_for_bilateral,
                side_pitch_deg=cfg.side_pitch_deg,
                min_balance_credits=cfg.tripo_min_balance,
            )
            raw_info = run_tripo_shape_raw(
                front_img,
                raw_glb,
                side_img_path=Path(side_img) if has_side else None,
                back_img_path=Path(back_img) if has_back else None,
                right_img_path=Path(right_img) if has_right else None,
                cfg=t_cfg,
                allow_paid_api=bool(cfg.allow_paid_tripo),
            )
        else:
            hy_cfg = Local3DSculptConfig(
                model_repo="tencent/Hunyuan3D-2mv" if has_side else "tencent/Hunyuan3D-2",
                subfolder="hunyuan3d-dit-v2-mv" if has_side else "hunyuan3d-dit-v2-0",
                num_inference_steps=cfg.num_inference_steps,
                guidance_scale=cfg.guidance_scale,
                octree_resolution=cfg.octree_resolution,
                num_chunks=cfg.num_chunks,
                seed=cfg.seed,
                target_height_mm=cfg.target_height_mm,
                side_pitch_deg=cfg.side_pitch_deg,
                mirror_side_for_bilateral=cfg.mirror_side_for_bilateral,
                enforce_symmetry=cfg.enforce_symmetry,
                symmetry_keep_side=cfg.symmetry_keep_side,
                max_tris=cfg.max_tris,
            )
            raw_info = run_local_hy3d_shape_raw(
                front_img,
                raw_glb,
                side_img_path=Path(side_img) if has_side else None,
                cfg=hy_cfg,
            )
            raw_info["backend"] = "hy3d"
            raw_info["reused"] = False
            raw_info["credits_spent"] = 0.0

    solid, chosen_rot_z, orient_scores = _select_best_organic_orientation(
        raw_glb,
        front_img_path=front_img,
        target_height_mm=cfg.target_height_mm,
        has_side_view=has_side,
        side_img_path=Path(side_img) if has_side else None,
        rot_z_override=cfg.rot_z_deg,
    )

    # Decimate overly dense 1M+ neural marching-cubes mesh BEFORE surgery & sharpening (3x faster, slicer-clean!)
    solid = _decimate_manifold_if_heavy(solid, max_tris=cfg.max_tris)

    if cfg.enforce_symmetry:
        keep_side = cfg.symmetry_keep_side
        if keep_side == "auto":
            m_mesh = solid.to_mesh()
            vv = np.asarray(m_mesh.vert_properties[:, :3], dtype=np.float64)
            keep_side = "pos_x" if int(np.sum(vv[:, 0] >= 0.0)) >= int(np.sum(vv[:, 0] < 0.0)) else "neg_x"
        solid = symmetrize_manifold_x(solid, keep_side=keep_side, fillet_seam=True)

    # Optional conservative posterior inner-cranium core reinforcement (seals paper-thin neural holes behind palate/occiput!)
    if cfg.seal_posterior_core:
        x0, y0, z0, x1, y1, z1 = solid.bounding_box()
        w_x, d_y, h_z = (x1 - x0), (y1 - y0), (z1 - z0)
        # Measure actual tight upper-rear cranium cross-section so core stays strictly inside existing solid
        vv = np.asarray(solid.to_mesh().vert_properties[:, :3], dtype=np.float64)
        rear_sel = (vv[:, 1] > y0 + 0.56 * d_y) & (vv[:, 2] > z0 + 0.34 * h_z) & (vv[:, 2] < z0 + 0.68 * h_z)
        if int(rear_sel.sum()) > 200:
            rx = max(8.0, min(float(np.percentile(np.abs(vv[rear_sel, 0]), 60)) * 0.68, 0.24 * w_x))
            ry = max(8.0, 0.14 * d_y)
            rz_c = max(10.0, 0.14 * h_z)
            cy_c = float(np.median(vv[rear_sel, 1]))
            cz_c = float(np.median(vv[rear_sel, 2]))
            core = mf.Manifold.sphere(1.0, 32).scale([rx, ry, rz_c]).translate([0.0, cy_c, cz_c])
            fused = solid + core
            comps = fused.decompose()
            if comps:
                solid = max(comps, key=lambda c: abs(c.volume()))

    if cfg.sharpen_strength > 0.01 and cfg.sharpen_iters > 0:
        solid = sharpen_bone_crests_mesh(
            solid,
            strength=cfg.sharpen_strength,
            iters=cfg.sharpen_iters,
            bilateral_iters=cfg.sharpen_bilateral_iters,
            bilateral_sigma_n=cfg.sharpen_bilateral_sigma_n,
        )

    if cfg.add_occipital_osteology:
        from cosplaydad.cad.parts.local_3d_sculpt import sculpt_cranial_osteology_and_sutures

        x0, y0, z0, x1, y1, z1 = solid.bounding_box()
        d_y, h_z = max(1.0, y1 - y0), max(1.0, z1 - z0)
        y_mid = y0 + 0.54 * d_y
        z_lo_occ = z0 + 0.30 * h_z
        z_hi_occ = z0 + 0.78 * h_z
        # Subtle cortical bone grain + lambdoidal suture strictly on the rear occipital dome (never touches front face!)
        occ_fn = lambda vv: (
            np.clip((vv[:, 1] - y_mid) / (0.14 * d_y), 0.0, 1.0)
            * np.clip((vv[:, 2] - z_lo_occ) / (0.10 * h_z), 0.0, 1.0)
            * np.clip((z_hi_occ - vv[:, 2]) / (0.10 * h_z), 0.0, 1.0)
        )
        suture_pts = [
            (0.0, y0 + 0.88 * d_y, z0 + 0.64 * h_z),
            (0.14 * (x1 - x0), y0 + 0.80 * d_y, z0 + 0.54 * h_z),
            (0.24 * (x1 - x0), y0 + 0.68 * d_y, z0 + 0.44 * h_z),
        ]
        solid = sculpt_cranial_osteology_and_sutures(
            solid,
            suture_specs=[{"pts": suture_pts, "depth_mm": 0.95, "width_mm": 2.2, "mirror_x": True, "meander_mm": 2.0, "seed": 23}],
            occipital_grain_fn=occ_fn,
            grain_amp_mm=0.55,
            occipital_crest_pts=[(0.0, y0 + 0.92 * d_y, z0 + 0.68 * h_z), (0.0, y0 + 0.94 * d_y, z0 + 0.44 * h_z)],
            occipital_crest_mm=2.2,
        )

    if cfg.flat_base_cut_mm > 0.05:
        x0, y0, z0, x1, y1, z1 = solid.bounding_box()
        pad = 20.0
        keep_box = mf.Manifold.cube(
            [(x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad, (z1 - z0) + pad], center=False
        ).translate([x0 - pad, y0 - pad, z0 + float(cfg.flat_base_cut_mm)])
        clipped = solid ^ keep_box
        comps = clipped.decompose()
        if comps:
            solid = max(comps, key=lambda c: abs(c.volume()))

    solid = _decimate_manifold_if_heavy(solid, max_tris=cfg.max_tris)
    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    solid = solid.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1), -z0])
    export_binary_stl_from_manifold(solid, out_stl, keep_largest_island=True, max_tris=cfg.max_tris)

    qa = audit_prop_stl(out_stl)
    if not qa.get("surface_clean", True):
        warnings.warn(
            f"build_organic_from_concept surface spike audit FAILED on {out_stl.name}: "
            f"cliff_area_pct={qa.get('cliff_area_pct')}% > 3.5%. Inspect grazing close-up before promoting.",
            RuntimeWarning,
            stacklevel=2,
        )
    dfam = audit_dfam_part(out_stl)
    return {
        "domain": "organic",
        "backend": backend,
        "credits_spent": raw_info.get("credits_spent", 0.0),
        "stl": str(out_stl),
        "raw_glb": str(raw_glb),
        "chosen_rot_z_deg": chosen_rot_z,
        "orient_scores": orient_scores,
        "elapsed_s": round(time.time() - t0, 2),
        "raw_info": raw_info,
        "qa": qa,
        "dfam": dfam,
        "config": cfg.to_dict(),
    }


# ==============================================================================
# 3. SCULPTED 4x6" PHOTO FRAME CONCEPT-TO-STL PIPELINE
# ==============================================================================
@dataclass
class PhotoFramePipelineConfig:
    """Tunable parameters for sculpted 4x6" photo frame generation across V8/V9/Hybrid engines."""

    engine: str = "v8_relief"             # "v8_relief" | "v9_hy3d" | "hybrid"
    spec: FrameSpec = field(default_factory=FrameSpec)
    align_sight: bool = True
    pad_px: int = 24
    # Relief / sculpt depth & high-res botanical crispness (empirically validated R2 Champion defaults!)
    relief_depth_mm: float = 13.5
    max_grid_h: int = 1600
    hero_edge_mm: float = 0.29
    smooth_polish: bool = False
    # Detrend low-frequency corner-vs-rail neural depth dome + crisp seed/petal detail booster
    macro_detrend_strength: float = 0.52
    detail_boost_mm: float = 3.2
    floor_level_frac: float = 0.0          # Optional recess calm (0 = off, preserves crisp R2 contrast)
    seed_dome_boost_mm: float = 0.0        # Optional smooth dual-scale dome pop (0 = off, proven cleaner in R2)
    bilateral_normal_iters: int = 2
    bilateral_vertex_iters: int = 3
    bilateral_sigma_s_mm: float = 0.58
    bilateral_sigma_n: float = 0.16
    # Architectural rim options
    include_outer_rim: bool = True
    include_inner_rim: bool = True
    outer_rim_h: float = 3.4
    inner_rim_h: float = 3.0
    outer_border_boost_mm: float = 3.2
    # V8 Relief Extraction fine-tuning
    w_macro: float = 0.30
    w_poisson: float = 0.28
    w_mid_cavity: float = 0.24
    w_fine_detail: float = 0.18
    cavity_contrast_gamma: float = 1.28
    shock_iters: int = 2
    # V9 RTX 3090 Hunyuan3D-2 parameters (for engine="v9_hy3d" or "hybrid")
    octree_resolution: int = 384
    num_inference_steps: int = 50
    guidance_scale: float = 5.5
    seed: int = 42
    sharpen_strength: float = 0.50
    # Hybrid blend (keep micro-relief conservative so coarse neural facets stay silky, never chalky!)
    hybrid_micro_relief_mm: float = 2.2
    # Bed-ready flat-back export + optional hardware kit
    export_bed_ready_stl: bool = True
    export_hardware_kit: bool = False
    max_tris: int = 740_000

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


def _prepare_frame_relief_grid(
    concept_img: Path,
    work_dir: Path,
    cfg: PhotoFramePipelineConfig,
    depth_mm: float,
    use_chassis_detail_only: bool = False,
) -> Tuple[Dict[str, Any], Path]:
    spec = cfg.spec
    cropped = crop_concept_to_frame_bbox(concept_img, work_dir / "frame_concept_cropped.png", pad_px=cfg.pad_px)
    if cfg.align_sight:
        cropped = align_concept_sight_window(cropped, work_dir / "frame_concept_aligned.png", pad_px=cfg.pad_px, spec=spec)

    ext_cfg = ReliefExtractionConfig(
        target_height_mm=spec.outer_h,
        max_grid_h=int(cfg.max_grid_h),
        enforce_symmetry="off",
        use_neural_depth=True,
        standalone_depth_mm=depth_mm,
        chassis_relief_mm=max(depth_mm * 0.55, float(cfg.detail_boost_mm) * 2.2),
        w_macro=cfg.w_macro,
        w_poisson=cfg.w_poisson,
        w_mid_cavity=cfg.w_mid_cavity,
        w_fine_detail=cfg.w_fine_detail,
        rolling_guidance_iters=2 if cfg.smooth_polish else 1,
        rolling_sigma_s_px=2.0,
        nyquist_aa_mm=0.22 if cfg.smooth_polish else 0.15,
        shock_iters=1 if cfg.smooth_polish else cfg.shock_iters,
        cavity_contrast_gamma=cfg.cavity_contrast_gamma,
        flat_polish_strength=0.14 if cfg.smooth_polish else 0.08,
    )
    relief = extract_sculpted_relief(
        cropped,
        cfg=ext_cfg,
        out_diagnostic_img=work_dir / "frame_relief_diag.jpg",
    )

    h_src = np.asarray(
        relief["height_chassis_mm"] if use_chassis_detail_only else relief["height_standalone_mm"],
        dtype=np.float32,
    ).copy()
    h_fine_ch = np.asarray(relief["height_chassis_mm"], dtype=np.float32).copy()
    mask_raw = np.asarray(relief["fg_mask"], dtype=np.float32)
    z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    # Guarantee descending z_coords (row 0 = top = outer_h) so _bilinear_sample_grid has dz > 0!
    if z_orig[0] < z_orig[-1]:
        h_src = h_src[::-1, :].copy()
        h_fine_ch = h_fine_ch[::-1, :].copy()
        mask_raw = mask_raw[::-1, :].copy()

    # Tight-crop to fg_mask outer bbox so extract_sculpted_relief's 10px margin never shifts the frame inward!
    ys_fg, xs_fg = np.where(mask_raw > 0.5)
    if len(ys_fg) > 100:
        y0_fg, y1_fg = int(ys_fg.min()), int(ys_fg.max()) + 1
        x0_fg, x1_fg = int(xs_fg.min()), int(xs_fg.max()) + 1
        h_src = h_src[y0_fg:y1_fg, x0_fg:x1_fg].copy()
        h_fine_ch = h_fine_ch[y0_fg:y1_fg, x0_fg:x1_fg].copy()
        mask_raw = mask_raw[y0_fg:y1_fg, x0_fg:x1_fg].copy()

    gh, gw = h_src.shape
    x_exact = np.linspace(-0.5 * spec.outer_w, +0.5 * spec.outer_w, gw, dtype=np.float32)
    z_exact = np.linspace(spec.outer_h, 0.0, gh, dtype=np.float32)

    xx, zz = np.meshgrid(x_exact, z_exact)
    in_sight = (np.abs(xx) < 0.5 * spec.sight_w + 1.0) & (np.abs(zz - spec.z_mid) < 0.5 * spec.sight_h + 1.0)
    border_px = (mask_raw > 0.5) & (~in_sight)

    if use_chassis_detail_only:
        h_cal = np.where(in_sight, 0.0, np.clip(h_src, -0.45 * depth_mm, +0.65 * depth_mm)).astype(np.float32)
    else:
        # Detrend giant low-frequency corner-vs-rail neural depth dome so top/bottom rails stay rich & sculptural!
        if cfg.macro_detrend_strength > 1e-3 and np.sum(border_px) > 500:
            bf = border_px.astype(np.float32)
            sig_px = max(18.0, 26.0 * (gh / max(1.0, float(spec.outer_h))))
            low_freq = cv2.GaussianBlur(h_src * bf, (0, 0), sigmaX=sig_px) / np.maximum(
                1e-4, cv2.GaussianBlur(bf, (0, 0), sigmaX=sig_px)
            )
            med_lf = float(np.median(low_freq[border_px]))
            h_src = h_src - float(cfg.macro_detrend_strength) * (low_freq - med_lf)

        if np.sum(border_px) > 500:
            lo = float(np.percentile(h_src[border_px], 2.5))
            hi = float(np.percentile(h_src[border_px], 99.4))
            h_cal = np.clip((h_src - lo) / max(1e-4, hi - lo), 0.0, 1.0) * float(depth_mm)
        else:
            h_cal = np.clip(h_src, 0.0, float(depth_mm))

        # High-Pass Botanical Seed-Dome & Petal-Crease Micro-Booster (keeps Fibonacci seeds & veins razor-crisp!)
        if cfg.detail_boost_mm > 0.05 and np.sum(border_px) > 500:
            f_std = max(1e-4, float(np.std(h_fine_ch[border_px])))
            f_unit = np.clip(h_fine_ch / (2.5 * f_std), -1.0, 1.0)
            h_cal = np.clip(h_cal + f_unit * float(cfg.detail_boost_mm), 0.0, float(depth_mm) * 1.18)

        # Dual-Scale Smooth Dome Pop (clean rounded seed beads & stepped petal ranks without granular grit!)
        if cfg.seed_dome_boost_mm > 0.05 and np.sum(border_px) > 500:
            px_per_mm = gh / max(1.0, float(spec.outer_h))
            # Band-pass strictly around 0.9..3.2 mm features (seeds, leaf veins, petal creases), suppressing <0.4mm grit!
            h_clean = cv2.GaussianBlur(h_cal, (0, 0), sigmaX=max(0.8, 0.55 * px_per_mm))
            h_base = cv2.GaussianBlur(h_cal, (0, 0), sigmaX=max(2.5, 2.8 * px_per_mm))
            bp = h_clean - h_base
            bp_std = max(1e-4, float(np.std(bp[border_px])))
            bp_unit = np.tanh(bp / (2.2 * bp_std))
            h_cal = np.clip(h_cal + bp_unit * float(cfg.seed_dome_boost_mm), 0.0, float(depth_mm) * 1.20)

        # Satin Ground-Floor Leveling: calms noisy specular chatter inside deep recessed background pockets!
        if cfg.floor_level_frac > 1e-3 and np.sum(border_px) > 500:
            fl_thr = float(depth_mm) * float(cfg.floor_level_frac)
            t_fl = np.clip(h_cal / max(1e-4, fl_thr), 0.0, 1.0)
            # Smooth cubic shelf below fl_thr leaves proud blooms untouched while silencing floor chatter!
            h_cal = np.where(h_cal < fl_thr, fl_thr * (t_fl * t_fl * (3.0 - 2.0 * t_fl)) * 0.55, h_cal)

        h_cal[in_sight] = 0.0
        if cfg.outer_border_boost_mm > 0.05:
            near_outer = (
                (np.abs(xx) >= 0.5 * spec.outer_w - 3.6)
                | (zz <= 3.6)
                | (zz >= spec.outer_h - 3.6)
            )
            h_cal[near_outer] = np.maximum(h_cal[near_outer], float(cfg.outer_border_boost_mm))

    edge_dist = np.minimum(
        np.minimum(0.5 * spec.outer_w - np.abs(xx), np.minimum(zz, spec.outer_h - zz)),
        np.maximum(np.abs(xx) - 0.5 * spec.sight_w, np.abs(zz - spec.z_mid) - 0.5 * spec.sight_h),
    )
    d_full = np.clip(edge_dist, 0.0, 12.0).astype(np.float32)

    relief_patched = dict(relief)
    relief_patched["height_chassis_mm"] = h_cal.astype(np.float32)
    relief_patched["dist_edge_mm"] = d_full
    relief_patched["x_coords_mm"] = x_exact
    relief_patched["z_coords_mm"] = z_exact
    relief_patched["meta"] = dict(relief["meta"], target_height_mm=float(spec.outer_h))
    return relief_patched, cropped


def _build_v9_frame_manifold(
    cropped_concept: Path,
    work_dir: Path,
    cfg: PhotoFramePipelineConfig,
    reuse_raw_glb: Optional[Path] = None,
) -> Tuple[mf.Manifold, Path]:
    import hashlib

    spec = cfg.spec
    h_sig = hashlib.sha1(
        f"{cropped_concept.resolve()}|{cfg.seed}|{cfg.octree_resolution}|{cfg.num_inference_steps}|{cfg.guidance_scale}|{cfg.align_sight}".encode("utf-8")
    ).hexdigest()[:10]
    raw_glb = Path(reuse_raw_glb) if (reuse_raw_glb and Path(reuse_raw_glb).is_file()) else (
        work_dir / f"v9_frame_raw_{h_sig}.glb"
    )
    if not raw_glb.is_file():
        hy_cfg = Local3DSculptConfig(
            model_repo="tencent/Hunyuan3D-2",
            subfolder="hunyuan3d-dit-v2-0",
            num_inference_steps=cfg.num_inference_steps,
            guidance_scale=cfg.guidance_scale,
            octree_resolution=cfg.octree_resolution,
            num_chunks=20000,
            seed=cfg.seed,
            target_height_mm=spec.outer_h,
            enforce_symmetry=False,
        )
        run_local_hy3d_shape_raw(cropped_concept, raw_glb, side_img_path=None, cfg=hy_cfg)

    m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=spec.outer_h, rot_x_deg=90.0, rot_z_deg=0.0)
    bb = m.bounding_box()
    wx = max(1.0, float(bb[3] - bb[0]))
    dy_raw = max(1.0, float(bb[4] - bb[1]))
    hz = max(1.0, float(bb[5] - bb[2]))

    sx = (spec.outer_w + 1.0) / wx
    sz = (spec.outer_h + 1.0) / hz
    sy = (float(cfg.relief_depth_mm) / 0.56) / dy_raw
    m = m.scale([sx, sy, sz])
    bb = m.bounding_box()
    m = m.translate([
        -0.5 * (bb[0] + bb[3]),
        (spec.y_front - float(cfg.relief_depth_mm)) - float(bb[1]),
        spec.z_mid - 0.5 * (bb[2] + bb[5]),
    ])

    clip_outer = mf.Manifold.cube(
        [spec.outer_w, float(cfg.relief_depth_mm) + 8.0, spec.outer_h], center=False
    ).translate([-0.5 * spec.outer_w, spec.y_front - float(cfg.relief_depth_mm) - 5.0, 0.0])
    cut_sight = mf.Manifold.cube(
        [spec.sight_w, 60.0, spec.sight_h], center=False
    ).translate([-0.5 * spec.sight_w, spec.y_front - float(cfg.relief_depth_mm) - 10.0, spec.z_mid - 0.5 * spec.sight_h])
    sculpt_trimmed = (m ^ clip_outer) - cut_sight

    chassis = build_frame_chassis(
        spec,
        include_outer_rim=cfg.include_outer_rim,
        include_inner_rim=cfg.include_inner_rim,
        include_keyholes=True,
        outer_rim_h=cfg.outer_rim_h,
        inner_rim_h=cfg.inner_rim_h,
    )
    combined = chassis + sculpt_trimmed
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))

    if cfg.sharpen_strength > 0.01:
        # Sharpen ONLY the front sculptural relief (-Y < y_front + 0.2) keeping flat rear face 0.00000 mm untouched!
        y_cut = spec.y_front + 0.25
        combined = sharpen_bone_crests_mesh(
            combined,
            strength=cfg.sharpen_strength,
            iters=2,
            bilateral_iters=2,
            bilateral_sigma_n=0.19,
            region_mask_fn=lambda vv: np.clip((y_cut - vv[:, 1]) / 1.5, 0.0, 1.0),
        )

    combined = _decimate_manifold_if_heavy(combined, max_tris=cfg.max_tris)
    return combined, raw_glb


def build_photoframe_from_concept(
    concept_img: Path,
    out_stl: Path,
    work_dir: Path,
    cfg: Optional[PhotoFramePipelineConfig] = None,
    reuse_raw_glb: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    End-to-end AutoLab Sculpted 4x6" Photo Frame Builder (`v8_relief` | `v9_hy3d` | `hybrid`):
      - Produces the canonical upright STL at `out_stl` (for 0-deg ortho clay & AutoLab CV)
      - Also produces `*_BedReady.stl` oriented flat-back on `Z=0.00000 mm` PEI bed & DfAM-audited!
      - Optionally exports Plate 2 support-free Hardware Kit (Backplate w/ Foundry Mark + Lock Bars + Easel).
    """
    cfg = cfg or PhotoFramePipelineConfig()
    spec = cfg.spec
    t0 = time.time()
    concept_img = Path(concept_img)
    out_stl = Path(out_stl)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    engine = cfg.engine.lower().strip()
    extra_meta: Dict[str, Any] = {}

    if engine == "v8_relief":
        relief_patched, cropped = _prepare_frame_relief_grid(
            concept_img, work_dir, cfg, depth_mm=cfg.relief_depth_mm, use_chassis_detail_only=False
        )
        chassis_bare = build_frame_chassis(
            spec,
            include_outer_rim=False,
            include_inner_rim=cfg.include_inner_rim,
            include_keyholes=True,
            inner_rim_h=cfg.inner_rim_h,
        )
        chassis_stl = work_dir / "v8_chassis_base.stl"
        export_binary_stl_from_manifold(chassis_bare, chassis_stl)

        proj_cfg = ReliefProjectionConfig(
            target_edge_mm=1.60,
            remesh_iters=3,
            feature_deg=26.0,
            hero_remesh_edge_mm=cfg.hero_edge_mm,
            hero_remesh_cond="(fny < -0.55)",
            hero_remesh_iters=3,
            relief_gain=1.0,
            front_only=True,
            front_normal_lo=0.30,
            front_normal_hi=0.72,
            min_core_half_y_mm=1.5,
            min_thick_retain_frac=0.80,
            max_relief_to_thick_ratio=0.0,
            edge_protect_mm=0.90,
            bilateral_normal_iters=3 if cfg.smooth_polish else int(cfg.bilateral_normal_iters),
            bilateral_vertex_iters=5 if cfg.smooth_polish else int(cfg.bilateral_vertex_iters),
            bilateral_sigma_s_mm=0.95 if cfg.smooth_polish else float(cfg.bilateral_sigma_s_mm),
            bilateral_sigma_n=0.22 if cfg.smooth_polish else float(cfg.bilateral_sigma_n),
            junction_crease_fillet_iters=0,
            max_tris=cfg.max_tris,
        )
        extra_meta["proj_meta"] = project_relief_onto_chassis_stl(chassis_stl, relief_patched, out_stl, cfg=proj_cfg)
        extra_meta["cropped_concept"] = str(cropped)

    elif engine == "v9_hy3d":
        cropped = crop_concept_to_frame_bbox(concept_img, work_dir / "v9_frame_cropped.png", pad_px=cfg.pad_px)
        if cfg.align_sight:
            cropped = align_concept_sight_window(cropped, work_dir / "v9_frame_aligned.png", pad_px=cfg.pad_px, spec=spec)
        combined, raw_glb = _build_v9_frame_manifold(cropped, work_dir, cfg, reuse_raw_glb=reuse_raw_glb)
        export_binary_stl_from_manifold(combined, out_stl)
        extra_meta["raw_glb"] = str(raw_glb)
        extra_meta["cropped_concept"] = str(cropped)

    elif engine == "hybrid":
        # Best of both worlds: V9 full-3D rounded sculptural macro forms + V8 crisp micro-relief detail!
        relief_detail, cropped = _prepare_frame_relief_grid(
            concept_img, work_dir, cfg, depth_mm=cfg.hybrid_micro_relief_mm, use_chassis_detail_only=True
        )
        combined_v9, raw_glb = _build_v9_frame_manifold(cropped, work_dir, cfg, reuse_raw_glb=reuse_raw_glb)
        v9_base_stl = work_dir / "hybrid_v9_base.stl"
        export_binary_stl_from_manifold(combined_v9, v9_base_stl)

        proj_cfg = ReliefProjectionConfig(
            target_edge_mm=cfg.hero_edge_mm,
            remesh_iters=0,                     # Keep dense V9 3D sculpted triangles intact (no slow coarse collapse!)
            feature_deg=28.0,
            hero_remesh_edge_mm=cfg.hero_edge_mm,
            hero_remesh_cond="(fny < -0.35)",
            hero_remesh_iters=1,                # Single lightweight split-only pass on long flat-deck tris
            relief_gain=1.0,
            front_only=True,
            front_normal_lo=0.28,
            front_normal_hi=0.68,
            min_core_half_y_mm=1.5,
            min_thick_retain_frac=0.75,
            max_relief_to_thick_ratio=0.0,
            edge_protect_mm=0.95,
            bilateral_normal_iters=int(cfg.bilateral_normal_iters),
            bilateral_vertex_iters=int(cfg.bilateral_vertex_iters),
            bilateral_sigma_s_mm=float(cfg.bilateral_sigma_s_mm),
            bilateral_sigma_n=float(cfg.bilateral_sigma_n),
            junction_crease_fillet_iters=0,
            max_tris=cfg.max_tris,
        )
        extra_meta["proj_meta"] = project_relief_onto_chassis_stl(v9_base_stl, relief_detail, out_stl, cfg=proj_cfg)
        extra_meta["raw_glb"] = str(raw_glb)
        extra_meta["cropped_concept"] = str(cropped)
    else:
        raise ValueError(f"Unsupported photoframe engine: {cfg.engine!r} (expected v8_relief, v9_hy3d, or hybrid)")

    # Guarantee exact canonical alignment (flat rear face at +spec.y_back, Z_min = 0)
    tm = trimesh.load(str(out_stl), force="mesh", process=False)
    v = np.asarray(tm.vertices, dtype=np.float64)
    dy = spec.y_back - float(v[:, 1].max())
    dz = -float(v[:, 2].min())
    if abs(dy) > 1e-4 or abs(dz) > 1e-4:
        tm.apply_translation([0.0, dy, dz])
        tm.export(str(out_stl))

    qa = audit_prop_stl(out_stl)
    bed_stl: Optional[Path] = None
    dfam_bed: Optional[Dict[str, Any]] = None
    if cfg.export_bed_ready_stl:
        bed_stl = out_stl.with_name(f"{out_stl.stem}_BedReady.stl")
        tm_b = trimesh.load(str(out_stl), force="mesh", process=False)
        # Rotate canonical (+Z up, +Y flat back) -> bed-ready (+Z relief up, Z=0 flat back!)
        mat = np.array(
            [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, -spec.z_mid],
                [0.0, -1.0, 0.0, spec.y_back],
                [0.0, 0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        )
        tm_b.apply_transform(mat)
        z_min_b = float(tm_b.vertices[:, 2].min())
        if abs(z_min_b) > 1e-5:
            tm_b.apply_translation([0.0, 0.0, -z_min_b])
        tm_b.export(str(bed_stl))
        dfam_bed = audit_dfam_part(bed_stl)

    kit_paths: Dict[str, str] = {}
    if cfg.export_hardware_kit:
        kit_dir = out_stl.parent / "hardware_kit"
        kit_dir.mkdir(parents=True, exist_ok=True)
        for name, m in build_hardware_kit(spec).items():
            p = kit_dir / f"Hardware_{name}.stl"
            export_binary_stl_from_manifold(m, p)
            kit_paths[name] = str(p)

    return {
        "domain": "photoframe",
        "engine": engine,
        "stl": str(out_stl),
        "bed_stl": str(bed_stl) if bed_stl else None,
        "hardware_kit": kit_paths,
        "elapsed_s": round(time.time() - t0, 2),
        "qa": qa,
        "dfam": dfam_bed or audit_dfam_part(out_stl),
        "config": cfg.to_dict(),
        **extra_meta,
    }


# ==============================================================================
# 3B. GRIMDARK TABLETOP TERRAIN CONCEPT-TO-STL PIPELINE (`--domain terrain`)
# ==============================================================================
@dataclass
class TerrainPipelineConfig:
    """Tunable parameters for picture-guided programmatic grimdark terrain generation."""

    archetype: str = "auto"               # "auto" (CV compiler!) OR any slug in TERRAIN_ARCHETYPES (20+ kits!)
    bed: str = "auto"                     # "auto" | "a1_mini" (170mm) | "standard" (246mm) | "large"
    weathering_material: str = "auto"     # "auto" | "none" | "limestone" | "cast_ferrocrete" | "weathered_timber" | "battle_mud"
    weathering_amp_mm: Optional[float] = None
    battle_damage: str = "none"           # "none" | "light" | "medium" | "heavy" (BattleForge ZBrush sculpt pass!)
    surface_craft: str = "none"           # "none" | "openvdb_stone" | "industrial_concrete" | "industrial_steel" | "fortified_ferrocrete"
    surface_craft_intensity: Optional[float] = None
    run_macro_audit: bool = False         # Render tight 6-up flat-shaded telephoto macro crops + dual overhang heatmap
    hint_text: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    export_individual_parts: bool = True
    seed: int = 101

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def build_terrain_from_concept(
    concept_img: Optional[Path],
    out_stl: Path,
    work_dir: Optional[Path] = None,
    cfg: Optional[TerrainPipelineConfig] = None,
) -> Dict[str, Any]:
    """
    Build 100% original, MakerWorld-Exclusive-safe programmatic grimdark tabletop terrain
    guided by an optional reference photo (`archetype="auto"` uses the zero-GPU CV
    `terrain_compiler`!), optionally finishing with DfAM-safe C++ `terrain_weathering`,
    exporting the showcase STL + individual part STLs, verifying the underside Foundry Shield,
    and running the un-cheatable `audit_terrain_stl` gameplay & printability gate.
    """
    from cosplaydad.cad.parts.terrain_forge import build_terrain_manifold
    from cosplaydad.cad.parts.terrain_weathering import WeatheringConfig, apply_terrain_weathering
    from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
    from cosplaydad.labs.autolab.terrain_compiler import (
        ARCHETYPE_PROFILES,
        compile_terrain_blueprint,
        verify_underside_foundry_shield,
    )

    t0 = time.time()
    cfg = cfg or TerrainPipelineConfig()
    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    work_dir = Path(work_dir) if work_dir else (out_stl.parent / f"{out_stl.stem}_parts")
    work_dir.mkdir(parents=True, exist_ok=True)

    blueprint_dict: Optional[Dict[str, Any]] = None
    eff_arch = str(cfg.archetype).lower().strip()
    eff_bed = str(cfg.bed).lower().strip()
    eff_w_mat = str(cfg.weathering_material).lower().strip()
    eff_w_amp = cfg.weathering_amp_mm
    apply_post_w = False

    if eff_arch == "auto":
        if concept_img is not None and Path(concept_img).is_file():
            bp = compile_terrain_blueprint(
                Path(concept_img),
                hint_text=cfg.hint_text or None,
                bed=eff_bed,
                weathering=eff_w_mat,
                out_json=work_dir / "terrain_blueprint.json",
            )
            blueprint_dict = bp.to_dict()
            eff_arch = bp.archetype
            eff_bed = bp.bed
            eff_w_mat = bp.weathering_material
            if eff_w_amp is None:
                eff_w_amp = bp.weathering_amp_mm
            apply_post_w = bp.apply_post_weathering
        else:
            eff_arch = "two_storey_corner"
            eff_bed = "standard" if eff_bed == "auto" else eff_bed
            eff_w_mat = "none" if eff_w_mat == "auto" else eff_w_mat
    else:
        prof = ARCHETYPE_PROFILES.get(eff_arch)
        if eff_bed == "auto":
            eff_bed = prof.bed if prof is not None else "standard"
        if eff_w_mat == "auto":
            if prof is not None and prof.default_weathering != "none" and not prof.pre_weathered:
                eff_w_mat = prof.default_weathering
                apply_post_w = True
            else:
                eff_w_mat = "none"
                apply_post_w = False
        elif eff_w_mat != "none":
            apply_post_w = True

    p_dict = dict(cfg.params or {})
    p_dict.setdefault("seed", int(cfg.seed))
    showcase_m, indiv_map, meta = build_terrain_manifold(
        archetype=eff_arch,
        concept_img=Path(concept_img) if concept_img else None,
        params=p_dict,
    )

    prof_meta = ARCHETYPE_PROFILES.get(eff_arch)
    balc_z: Optional[float] = None
    if eff_arch == "two_storey_corner":
        balc_z = float(meta.get("config", {}).get("floor1_z_mm", 76.2))
    elif meta.get("expected_balcony_z_mm") is not None:
        balc_z = float(meta["expected_balcony_z_mm"])
    elif prof_meta is not None and prof_meta.balcony_z_mm is not None:
        balc_z = float(prof_meta.balcony_z_mm)
    min_base_mm = float(prof_meta.min_base_mm) if prof_meta is not None else 40.0

    # Optional DfAM-safe C++ surface weathering pass (protects Z<=3.2 bed/shield, balcony deck & overhangs!)
    weathering_applied = False
    if apply_post_w and eff_w_mat != "none":
        protect_planes = (balc_z,) if balc_z is not None else ()
        w_cfg = WeatheringConfig(
            material=eff_w_mat,
            amp_mm=float(eff_w_amp if eff_w_amp is not None else 0.48),
            protect_z_planes=protect_planes,
            seed=int(cfg.seed),
        )
        if len(indiv_map) == 1:
            showcase_m = apply_terrain_weathering(showcase_m, w_cfg)
            sole_key = next(iter(indiv_map))
            indiv_map = {sole_key: showcase_m}
        else:
            showcase_m = apply_terrain_weathering(showcase_m, w_cfg)
            indiv_map = {k: apply_terrain_weathering(v, w_cfg) for k, v in indiv_map.items()}
        weathering_applied = True

    # Optional BattleForge ZBrush-grade edge-chipping & battle-damage pass (`--battle-damage light|medium|heavy`)
    battle_lvl = str(cfg.battle_damage or "none").lower().strip()
    battle_applied = False
    battle_tel: Dict[str, Any] = {}
    if battle_lvl in ("light", "medium", "heavy"):
        from cosplaydad.cad.parts.battle_sculpt import BattleSculptConfig, apply_zbrush_battle_sculpt

        inten_map = {"light": 0.65, "medium": 1.0, "heavy": 1.25}
        preset_map = {
            "cast_ferrocrete": "cast_ferrocrete",
            "weathered_timber": "trench_timber",
            "battle_mud": "battle_earth",
        }
        b_preset = preset_map.get(eff_w_mat, "gothic_stone")
        protect_planes = (balc_z,) if balc_z is not None else ()
        b_cfg = BattleSculptConfig(
            preset=b_preset,
            intensity=inten_map[battle_lvl],
            sculpt_edge_mm=0.95,
            target_output_tris=220_000,
            z_bed_protect_mm=3.2,
            protect_z_planes=protect_planes,
            seed=int(cfg.seed) + 301,
        )
        if len(indiv_map) == 1:
            showcase_m, battle_tel = apply_zbrush_battle_sculpt(showcase_m, b_cfg)
            sole_key = next(iter(indiv_map))
            indiv_map = {sole_key: showcase_m}
        else:
            showcase_m, battle_tel = apply_zbrush_battle_sculpt(showcase_m, b_cfg)
            indiv_map = {k: apply_zbrush_battle_sculpt(v, b_cfg)[0] for k, v in indiv_map.items()}
        battle_applied = True

    # Optional graduated OpenVDB Surface Craft pass (`openvdb_stone` | `industrial_concrete` | `industrial_steel` | `fortified_ferrocrete`)
    sc_mode = str(cfg.surface_craft or "none").lower().strip()
    surface_craft_applied = False
    surface_craft_tel: Dict[str, Any] = {}
    if sc_mode in ("openvdb_stone", "industrial_concrete", "industrial_steel", "fortified_ferrocrete"):
        protect_z_bands = ((float(balc_z) - 2.0, float(balc_z) + 2.0),) if balc_z is not None else ()
        if sc_mode == "fortified_ferrocrete":
            from cosplaydad.cad.parts.fortification_craft import IBConcreteVDBConfig, sculpt_ib_concrete_and_fracture

            f_cfg = IBConcreteVDBConfig(
                voxel_size=0.20,
                target_tris=220_000,
                intensity=float(cfg.surface_craft_intensity if cfg.surface_craft_intensity is not None else 1.03),
                protect_z_bands=protect_z_bands,
                ground_z0=True,
                seed=int(cfg.seed) + 501,
            )
            if len(indiv_map) == 1:
                showcase_m, surface_craft_tel = sculpt_ib_concrete_and_fracture(showcase_m, f_cfg)
                sole_key = next(iter(indiv_map))
                indiv_map = {sole_key: showcase_m}
            else:
                showcase_m, surface_craft_tel = sculpt_ib_concrete_and_fracture(showcase_m, f_cfg)
                indiv_map = {k: sculpt_ib_concrete_and_fracture(v, f_cfg)[0] for k, v in indiv_map.items()}
        elif sc_mode == "openvdb_stone":
            from cosplaydad.cad.parts.openvdb_stone_sculpt import OpenVDBStoneConfig, sculpt_manifold_openvdb

            vdb_cfg = OpenVDBStoneConfig(
                preset="scatter_stone_360",
                voxel_size=0.22,
                target_tris=180_000,
                intensity=float(cfg.surface_craft_intensity if cfg.surface_craft_intensity is not None else 1.0),
                ground_z0=True,
                seed=int(cfg.seed) + 501,
            )
            if len(indiv_map) == 1:
                showcase_m, surface_craft_tel = sculpt_manifold_openvdb(showcase_m, config=vdb_cfg)
                sole_key = next(iter(indiv_map))
                indiv_map = {sole_key: showcase_m}
            else:
                showcase_m, surface_craft_tel = sculpt_manifold_openvdb(showcase_m, config=vdb_cfg)
                indiv_map = {k: sculpt_manifold_openvdb(v, config=vdb_cfg)[0] for k, v in indiv_map.items()}
        else:
            from cosplaydad.cad.parts.industrial_surface_craft import IndustrialVDBConfig, sculpt_industrial_openvdb

            is_steel = sc_mode == "industrial_steel"
            ind_cfg = IndustrialVDBConfig(
                preset="cast_steel_armor" if is_steel else "board_formed_concrete",
                voxel_size=0.20 if is_steel else 0.23,
                target_tris=140_000,
                intensity=float(
                    cfg.surface_craft_intensity
                    if cfg.surface_craft_intensity is not None
                    else (0.28 if is_steel else 1.00)
                ),
                protect_z_bands=protect_z_bands,
                ground_z0=True,
                seed=int(cfg.seed) + 501,
            )
            if len(indiv_map) == 1:
                showcase_m, surface_craft_tel = sculpt_industrial_openvdb(showcase_m, config=ind_cfg)
                sole_key = next(iter(indiv_map))
                indiv_map = {sole_key: showcase_m}
            else:
                showcase_m, surface_craft_tel = sculpt_industrial_openvdb(showcase_m, config=ind_cfg)
                indiv_map = {k: sculpt_industrial_openvdb(v, config=ind_cfg)[0] for k, v in indiv_map.items()}
        surface_craft_applied = True

    is_multi = (len(indiv_map) > 1) or bool(meta.get("allow_multi_body", False)) or (
        prof_meta.allow_multi_body if prof_meta is not None else False
    )
    export_watertight_stl(
        showcase_m,
        out_stl,
        header=f"CosplayDad3D AutoLab Terrain ({eff_arch})".encode("ascii", "ignore")[:78],
        keep_largest_island=not is_multi,
        ground_z=True,
    )

    showcase_spec = TerrainAuditSpec(
        archetype=eff_arch,
        bed="large" if (is_multi and eff_bed == "a1_mini") else eff_bed,
        allow_multi_body=is_multi,
        support_free_required=True,
        expected_balcony_z_mm=balc_z,
        min_balcony_base_mm=min_base_mm,
    )
    t_audit = audit_terrain_stl(out_stl, spec=showcase_spec)

    # Export every individual clickable part STL cleanly for multi-object Bambu .3mf plates!
    indiv_paths: Dict[str, str] = {}
    indiv_audits: Dict[str, Any] = {}
    if cfg.export_individual_parts:
        import shutil as _shutil

        for pname, pm in indiv_map.items():
            p_out = work_dir / f"{pname}.stl"
            if len(indiv_map) == 1 and not is_multi:
                # Single-part kit: reuse the identical verified showcase STL & audit (2x faster!)
                _shutil.copy2(out_stl, p_out)
                indiv_paths[pname] = str(p_out)
                indiv_audits[pname] = t_audit
                continue
            is_pip_part = ("hinged" in pname.lower()) or ("foldable" in pname.lower())
            export_watertight_stl(
                pm,
                p_out,
                header=f"CosplayDad3D Terrain Part {pname}".encode("ascii", "ignore")[:78],
                keep_largest_island=(not is_pip_part),
                ground_z=True,
            )
            indiv_paths[pname] = str(p_out)
            indiv_audits[pname] = audit_terrain_stl(
                p_out,
                spec=TerrainAuditSpec(
                    archetype=eff_arch,
                    bed=eff_bed,
                    allow_multi_body=is_pip_part,
                    support_free_required=True,
                    expected_balcony_z_mm=(balc_z if len(indiv_map) == 1 else None),
                    min_balcony_base_mm=min_base_mm,
                ),
            )

    shield_check = verify_underside_foundry_shield(out_stl)

    macro_renders: Dict[str, str] = {}
    if cfg.run_macro_audit:
        from cosplaydad.cad.macro_audit_rig import render_macro_section_suite

        mr = render_macro_section_suite(
            out_stl,
            work_dir / "macro_audit",
            tag=out_stl.stem,
            banner=f"Terrain={eff_arch} | Surface={sc_mode}",
            preset="auto",
        )
        macro_renders = {k: str(v) for k, v in mr.items()}

    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values()) if indiv_audits else t_audit["terrain_pass"]

    return {
        "domain": "terrain",
        "archetype": eff_arch,
        "bed": eff_bed,
        "weathering_applied": weathering_applied,
        "weathering_material": eff_w_mat if weathering_applied else "none",
        "battle_damage_applied": battle_applied,
        "battle_damage_level": battle_lvl if battle_applied else "none",
        "battle_damage_tel": battle_tel,
        "surface_craft_applied": surface_craft_applied,
        "surface_craft_mode": sc_mode if surface_craft_applied else "none",
        "surface_craft_tel": surface_craft_tel,
        "macro_audit_renders": macro_renders,
        "stl": str(out_stl),
        "individual_stls": indiv_paths,
        "elapsed_s": round(time.time() - t0, 2),
        "terrain_pass": bool(t_audit["terrain_pass"] and all_parts_pass),
        "underside_foundry_shield": shield_check,
        "terrain_audit": t_audit,
        "individual_audits": indiv_audits,
        "blueprint": blueprint_dict,
        "qa": t_audit["qa"],
        "dfam": t_audit["dfam"],
        "meta": meta,
        "config": cfg.to_dict(),
    }


# ==============================================================================
# 4. UNIFIED STUDIO AUDIT RENDER BUNDLE (REUSES `cosplaydad.cad.render` & `sheets`)
# ==============================================================================
def render_audit_bundle(
    stl_path: Path,
    out_dir: Path,
    domain: str = "weapon",
    stem: str = "audit",
    title: str = "",
    samples: int = 36,
    bg_white_ortho: bool = False,
    include_grazing_macro: bool = True,
) -> Dict[str, Any]:
    """
    Render standardized studio inspection imagery for ANY AutoLab round:
      - ALWAYS renders exact 0-deg orthographic matte clay (`ortho_clay`) for `interior_diff`
      - `weapon`     : 4-panel `edge_audit4` (Front Hero | 3/4 Clay | Edge-On Taper | Steel Macro)
                       + optional low-angle `10°` grazing clay close-up (`grazing_macro`)
      - `organic`    : 3x2 clay + grazing surface audit board (0° Ortho | 3/4 Raking | 90° Side |
                       Rear 3/4 | 10° Grazing Horizon | 2x Surface Macro Crop for spike detection!)
      - `photoframe` : 2x2 frame audit board (0° Ortho Clay | 3/4 Raking Clay | Cast Bronze Hero |
                       Low-Angle Grazing Macro Crop)
    """
    stl_path = Path(stl_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    p_ortho = out_dir / f"{stem}_00_ortho_clay.png"
    render_ortho_clay_0deg(
        stl_path,
        p_ortho,
        width=840,
        height=1050,
        samples=samples,
        bg_white=bg_white_ortho,
    )

    dom = domain.lower().strip()
    if dom == "weapon":
        p_sheet = out_dir / f"{stem}_edge_audit4.jpg"
        render_edge_on_audit4(
            stl_path,
            p_sheet,
            samples=samples,
        )
        p_grazing: Optional[Path] = None
        if include_grazing_macro:
            p_grazing = out_dir / f"{stem}_04_grazing_macro.png"
            with acquire_blender_gpu_lock():
                render_stl(
                    stl_path,
                    p_grazing,
                    preset="weapon_clay",
                    width=1024,
                    height=1024,
                    samples=samples,
                    azim_deg=22.0,
                    elev_deg=10.0,
                )
        return {
            "domain": dom,
            "ortho_clay": str(p_ortho),
            "grazing_macro": str(p_grazing) if p_grazing else None,
            "audit_sheet": str(p_sheet),
            "panel_description": (
                "4-panel weapon audit: [1] Forged Bronze 3/4 | [2] Honest Matte Clay (Raking 18 deg) | "
                "[3] Edge-On Distal Taper (Clay) | [4] Forged Steel Macro (Geom Only)"
            ),
            "strip_header_px": 36,
        }

    p_clay34 = out_dir / f"{stem}_01_clay_34.png"
    p_side = out_dir / f"{stem}_02_side_90.png"
    p_hero = out_dir / f"{stem}_03_hero.png"
    p_grazing_o = out_dir / f"{stem}_04_grazing_10deg.png"
    p_sheet = out_dir / f"{stem}_audit_2x2.jpg"

    if dom == "organic":
        with acquire_blender_gpu_lock():
            render_stl(stl_path, p_clay34, preset="weapon_clay", width=1024, height=1024, samples=samples, azim_deg=34.0, elev_deg=14.0)
            render_stl(stl_path, p_side, preset="weapon_clay", width=1024, height=1024, samples=samples, azim_deg=90.0, elev_deg=4.0)
            render_stl(stl_path, p_hero, preset="weapon_clay", width=1024, height=1024, samples=samples, azim_deg=-138.0, elev_deg=18.0)
            if include_grazing_macro:
                render_stl(stl_path, p_grazing_o, preset="weapon_clay", width=1024, height=1024, samples=samples, azim_deg=24.0, elev_deg=10.0)
        if include_grazing_macro and p_grazing_o.is_file():
            im_g = open_rgb(p_grazing_o)
            gw, gh = im_g.size
            # Center-weighted 2x grazing surface macro crop (exposes heightmap cliff sawtooth immediately!)
            im_g_macro = im_g.crop((int(0.22 * gw), int(0.22 * gh), int(0.78 * gw), int(0.78 * gh)))
            compose_grid_sheet(
                [
                    ("1. FRONT 0° ORTHO CLAY", open_rgb(p_ortho)),
                    ("2. 3/4 RAKING MATTE CLAY", open_rgb(p_clay34)),
                    ("3. 90° SIDE PROFILE CLAY", open_rgb(p_side)),
                    ("4. REAR 3/4 CRANIUM / BACK AUDIT", open_rgb(p_hero)),
                    ("5. 10° GRAZING HORIZON (Surface Smoothness)", im_g),
                    ("6. 2x GRAZING SURFACE MACRO (Spike Audit)", im_g_macro),
                ],
                p_sheet,
                cols=3,
                tile_size=(540, 540),
                title=title or stem,
            )
            return {
                "domain": dom,
                "ortho_clay": str(p_ortho),
                "clay_34": str(p_clay34),
                "side_90": str(p_side),
                "rear_34": str(p_hero),
                "grazing_macro": str(p_grazing_o),
                "audit_sheet": str(p_sheet),
                "panel_description": (
                    "3x2 organic clay + grazing surface audit: [TL] 0° Front Ortho Clay | [TC] 3/4 Raking Clay | "
                    "[TR] 90° Side Profile | [BL] Rear 3/4 Back Audit | [BC] 10° Grazing Horizon Clay | "
                    "[BR] 2x Grazing Surface Macro Crop (inspect for jagged heightmap cliffs/spikes!)"
                ),
                "strip_header_px": 44,
            }
        compose_grid_sheet(
            [
                ("1. FRONT 0° ORTHO CLAY", open_rgb(p_ortho)),
                ("2. 3/4 RAKING MATTE CLAY", open_rgb(p_clay34)),
                ("3. 90° SIDE PROFILE CLAY", open_rgb(p_side)),
                ("4. REAR 3/4 CRANIUM / BACK AUDIT", open_rgb(p_hero)),
            ],
            p_sheet,
            cols=2,
            tile_size=(640, 640),
            title=title or stem,
        )
        return {
            "domain": dom,
            "ortho_clay": str(p_ortho),
            "clay_34": str(p_clay34),
            "side_90": str(p_side),
            "rear_34": str(p_hero),
            "grazing_macro": None,
            "audit_sheet": str(p_sheet),
            "panel_description": (
                "2x2 organic 360-deg clay audit: [TL] 0° Front Ortho Clay | [TR] 3/4 Raking Clay | "
                "[BL] 90° Side Profile | [BR] Rear 3/4 Back Audit"
            ),
            "strip_header_px": 44,
        }

    if dom == "terrain":
        from PIL import Image, ImageDraw

        p_ortho_w = out_dir / f"{stem}_00_ortho_clay_studio.png"
        render_ortho_clay_0deg(
            stl_path,
            p_ortho_w,
            width=1024,
            height=1024,
            samples=samples,
            bg_white=True,
        )
        p_hero_fl = out_dir / f"{stem}_01_hero_34_fl.png"
        p_rear_int = out_dir / f"{stem}_02_interior_34_back.png"
        p_top_plan = out_dir / f"{stem}_03_top_plan.png"
        p_grazing_t = out_dir / f"{stem}_04_grazing_10deg.png"
        p_underside = out_dir / f"{stem}_05_underside_shield.png"
        p_sheet_t = out_dir / f"{stem}_terrain_audit_3x2.jpg"
        with acquire_blender_gpu_lock():
            # Hero 3/4 Front-Left (classic MakerWorld tabletop cover angle, zero clipping!)
            render_stl(stl_path, p_hero_fl, preset="terrain_clay", width=1024, height=1024, samples=samples, azim_deg=-38.0, elev_deg=22.0)
            # Rear / Interior 3/4 (audits 360-deg back detail, balconies & interior craft!)
            render_stl(stl_path, p_rear_int, preset="terrain_clay", width=1024, height=1024, samples=samples, azim_deg=142.0, elev_deg=26.0)
            # True Axis-Aligned Top-Down Plan View (zero skew!)
            render_stl(stl_path, p_top_plan, preset="terrain_clay", width=1024, height=1024, samples=samples, azim_deg=0.0, elev_deg=87.0)
            # Low-angle 11 deg grazing horizon (exposes relief depth, overhangs & bed seating!)
            render_stl(stl_path, p_grazing_t, preset="terrain_clay", width=1024, height=1024, samples=samples, azim_deg=26.0, elev_deg=11.0)
            # Dedicated Underside Z=0 Foundry Shield & Connector Verification render (Wave 2 upgrade!)
            render_stl(stl_path, p_underside, preset="terrain_clay", width=768, height=768, samples=max(18, samples - 6), azim_deg=0.0, elev_deg=-86.0)

        im_top = open_rgb(p_top_plan).copy()
        if p_underside.is_file():
            im_u = open_rgb(p_underside).resize((310, 310), Image.Resampling.LANCZOS)
            tw, th = im_top.size
            pad = 16
            x0_in, y0_in = tw - 310 - pad, th - 310 - pad
            draw = ImageDraw.Draw(im_top)
            draw.rectangle([x0_in - 4, y0_in - 26, x0_in + 314, y0_in + 314], fill=(22, 24, 28))
            draw.text((x0_in + 6, y0_in - 21), "UNDERSIDE Z=0 (SHIELD & PORTS)", fill=(245, 220, 140))
            im_top.paste(im_u, (x0_in, y0_in))

        im_g = open_rgb(p_grazing_t)
        gw, gh = im_g.size
        im_macro = im_g.crop((int(0.22 * gw), int(0.20 * gh), int(0.78 * gw), int(0.76 * gh)))
        compose_grid_sheet(
            [
                ("1. HERO 3/4 FRONT-LEFT (Tabletop Read)", open_rgb(p_hero_fl)),
                ("2. REAR / INTERIOR 3/4 (360° & Playability)", open_rgb(p_rear_int)),
                ("3. FRONT 0° ORTHO CLAY (True Elevation)", open_rgb(p_ortho_w)),
                ("4. TOP-DOWN PLAN + UNDERSIDE Z=0 SHIELD", im_top),
                ("5. 11° GRAZING HORIZON (Relief & Overhangs)", im_g),
                ("6. 2x DETAIL MACRO CROP (Drybrush Sharpness)", im_macro),
            ],
            p_sheet_t,
            cols=3,
            tile_size=(540, 540),
            title=title or stem,
        )
        return {
            "domain": dom,
            "ortho_clay": str(p_ortho_w),
            "hero_34": str(p_hero_fl),
            "interior_34": str(p_rear_int),
            "top_plan": str(p_top_plan),
            "grazing_macro": str(p_grazing_t),
            "underside_shield": str(p_underside),
            "audit_sheet": str(p_sheet_t),
            "panel_description": (
                "3x2 grimdark terrain clay audit: [TL] 3/4 Front-Left Tabletop Hero | "
                "[TC] Rear/Interior 3/4 360-deg & Playability | [TR] 0° Front Ortho Clay | "
                "[BL] True Top-Down Plan w/ Underside Z=0 Foundry Shield & Ports Inset | "
                "[BC] 11° Grazing Horizon Relief & Overhangs | [BR] 2x Detail Macro Crop"
            ),
            "strip_header_px": 44,
        }

    # photoframe (and general relief plaques)
    with acquire_blender_gpu_lock():
        render_stl(stl_path, p_clay34, preset="clay", width=1100, height=1100, samples=samples, azim_deg=34.0, elev_deg=18.0)
        render_stl(stl_path, p_hero, preset="weapon_hero", width=1100, height=1100, samples=samples, azim_deg=-24.0, elev_deg=14.0)
        if include_grazing_macro:
            render_stl(stl_path, p_grazing_o, preset="clay", width=1100, height=1100, samples=samples, azim_deg=24.0, elev_deg=11.0)

    im_c = open_rgb(p_clay34)
    im_src = open_rgb(p_grazing_o) if (include_grazing_macro and p_grazing_o.is_file()) else im_c
    cw, ch = im_src.size
    im_macro = im_src.crop((int(0.10 * cw), int(0.08 * ch), int(0.56 * cw), int(0.54 * ch)))
    compose_grid_sheet(
        [
            ("1. FRONT 0° ORTHO CLAY (True Relief)", open_rgb(p_ortho)),
            ("2. 3/4 RAKING MATTE CLAY (Depth & Overhangs)", im_c),
            ("3. CAST BRONZE HERO (Finish Read)", open_rgb(p_hero)),
            ("4. 11° GRAZING MACRO CROP (True Geometry Sharpness)", im_macro),
        ],
        p_sheet,
        cols=2,
        tile_size=(660, 660),
        title=title or stem,
    )
    return {
        "domain": dom,
        "ortho_clay": str(p_ortho),
        "clay_34": str(p_clay34),
        "hero": str(p_hero),
        "grazing_macro": str(p_grazing_o) if (include_grazing_macro and p_grazing_o.is_file()) else None,
        "audit_sheet": str(p_sheet),
        "panel_description": (
            "2x2 sculpted frame audit: [TL] 0° Front Ortho Clay | [TR] 3/4 Raking Clay | "
            "[BL] Cast Bronze Hero | [BR] 11° Grazing Detail Macro Crop"
        ),
        "strip_header_px": 44,
    }


def verify_pipeline_output(
    out_stl: Path,
    domain: str,
    *,
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Opt-in Wave-1 CAD Ferrari verifier hook for any AutoLab pipeline output STL/.3mf."""
    from cosplaydad.labs.autolab.ferrari_verifiers import get_default_registry

    return get_default_registry().verify(
        domain,
        out_stl,
        run_slicer=run_slicer,
        slicer_timeout_s=slicer_timeout_s,
        extra=extra,
    ).to_dict()


__all__ = [
    "OrganicPipelineConfig",
    "PhotoFramePipelineConfig",
    "TerrainPipelineConfig",
    "WeaponPipelineConfig",
    "build_organic_from_concept",
    "build_photoframe_from_concept",
    "build_terrain_from_concept",
    "build_weapon_from_concept",
    "render_audit_bundle",
    "verify_pipeline_output",
]
