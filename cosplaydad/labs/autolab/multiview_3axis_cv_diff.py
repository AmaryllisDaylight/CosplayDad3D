#!/usr/bin/env python3
"""
AutoLab V10 True 3-Axis Orthographic CV Diff Engine (`multiview_3axis_cv_diff.py`)
==================================================================================
Upgrades AutoLab from a flat Front-only 2D silhouette judge to a calibrated,
physically scaled 3-Axis Orthographic 3D CV Truth Engine:

  - Renders calibrated orthographic **Front (`-Y`)**, **Side (`+X`)**, and
    **Top (`+Z`)** maps in ONE headless Blender Cycles/OPTIX subprocess wrapped
    strictly in `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()`:
      1. Honest Matte Clay RGBA (`film_transparent=True` -> exact alpha mask + relief)
      2. Exact Linear View-Space Normal Map (`view_transform='Raw'`, RGBA)
      3. Exact Linear 16-bit Metric Depth Map (`view_transform='Raw'`, mm calibrated)
  - Deterministic global 3D scale normalization (`ortho_scale_mm` shared identically
    across Front, Side, and Top so `mm_per_px` is locked across all 3 orthographic
    projections — true third-angle engineering projection!).
  - Computes per-axis AND combined 3-axis objective metrics:
      * `front_iou`, `side_iou`, `top_iou` (0..1) + `min_axis_iou` + `combined_3axis_iou`
      * Bidirectional boundary Chamfer distance (`mm`) & 95th-pct Hausdorff (`mm`)
      * Depth-thickness ratio error (`Y/Z` and `Y/X` ratios vs reference)
      * Bilateral X-symmetry score & drift (Front + Top mirror consistency)
      * Lighting-invariant interior relief SSIM, Cavity-NCC, thin Canny Edge-F1,
        view-space Normal Cosine Similarity, and Metric Depth MAE (`mm`)
  - Adversarial 3D Distortion Trap Detection:
      * Proves that pancake-flattened, depth-bloated, Y-sheared, or X-twisted meshes
        that fool a Front-only 2D silhouette check (`front_iou > 0.98`) are
        IMMEDIATELY caught and failed by Side (`+X`) + Top (`+Z`) + depth/normal axes!
  - Produces a crisp, compact `<= 1600 px` 3-Axis Orthographic CV Diagnostic Board.

Ready for clean Wave-B promotion into `cosplaydad/labs/autolab/multiview_3axis_cv_diff.py`.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import fit_tile as _fit_tile, load_font as _load_font
from cosplaydad.config import find_blender_exe
from cosplaydad.labs.autolab.interior_diff import (
    _extract_thin_relief_edges,
    _local_ssim_map,
    _robust_clay_normalize,
)


AXES: Tuple[str, str, str] = ("front", "side", "top")

AXIS_LABELS: Dict[str, str] = {
    "front": "FRONT (-Y)",
    "side": "SIDE (+X)",
    "top": "TOP (+Z)",
}

# Exact orthographic camera definitions around centered bounding box origin (0, 0, 0):
#   euler_xyz_deg: Blender camera rotation (default cam looks -Z, up +Y, right +X)
#   right, up, to_cam: world basis vectors matching image (+u, +v_up, +towards_cam)
AXIS_CAMERA_SPECS: Dict[str, Dict[str, Any]] = {
    "front": {
        "axis_tag": "-Y",
        "pos_dir": (0.0, -1.0, 0.0),
        "euler_xyz_deg": (90.0, 0.0, 0.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, 0.0, 1.0),
        "to_cam": (0.0, -1.0, 0.0),
        "proj_axes": (0, 2),  # (X, Z)
    },
    "side": {
        "axis_tag": "+X",
        "pos_dir": (1.0, 0.0, 0.0),
        "euler_xyz_deg": (90.0, 0.0, 90.0),
        "right": (0.0, 1.0, 0.0),
        "up": (0.0, 0.0, 1.0),
        "to_cam": (1.0, 0.0, 0.0),
        "proj_axes": (1, 2),  # (Y, Z)
    },
    "top": {
        "axis_tag": "+Z",
        "pos_dir": (0.0, 0.0, 1.0),
        "euler_xyz_deg": (0.0, 0.0, 0.0),
        "right": (1.0, 0.0, 0.0),
        "up": (0.0, 1.0, 0.0),
        "to_cam": (0.0, 0.0, 1.0),
        "proj_axes": (0, 1),  # (X, Y)
    },
}


@dataclass
class ThreeAxisRenderConfig:
    """Configuration for headless Blender Cycles/OPTIX 3-axis orthographic rendering."""

    resolution: int = 640
    clay_samples: int = 24
    map_samples: int = 4
    margin_factor: float = 1.16
    ortho_scale_mm: Optional[float] = None  # None = deterministic max(sx, sy, sz) * margin_factor
    split_angle_deg: float = 35.0
    timeout_s: int = 420


@dataclass
class ThreeAxisThresholds:
    """Fail-closed 3-axis acceptance gates (every axis must pass!)."""

    min_front_iou: float = 0.85
    min_side_iou: float = 0.80
    min_top_iou: float = 0.80
    min_combined_3axis_iou: float = 0.82
    max_chamfer_mm: float = 4.5
    max_chamfer_pct_of_span: float = 2.5
    max_depth_ratio_error: float = 0.15
    min_interior_ssim: float = 0.68
    min_edge_f1: float = 0.62
    min_normal_cos_sim: float = 0.78
    max_symmetry_drift_delta: float = 0.10
    front_only_spoof_iou_thresh: float = 0.90


@dataclass
class AxisMetrics:
    """Per-axis calibrated orthographic CV metrics."""

    axis: str
    axis_tag: str
    iou: float
    outer_iou: float
    chamfer_mm: float
    hd95_mm: float
    missing_mass_pct: float
    excess_mass_pct: float
    interior_ssim: float
    cavity_ncc: float
    edge_f1: float
    normal_cos_sim: float
    depth_mae_mm: float
    depth_corr: float
    ref_ext_wh_mm: Tuple[float, float]
    cand_ext_wh_mm: Tuple[float, float]
    shift_dx_dy_px: Tuple[int, int]
    axis_score: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ThreeAxisDiffResult:
    """Complete fail-closed 3-axis CV comparison result."""

    ref_name: str
    cand_name: str
    scale_mode: str
    common_mm_per_px: float
    front_iou: float
    side_iou: float
    top_iou: float
    min_axis_iou: float
    combined_3axis_iou: float
    front_chamfer_mm: float
    side_chamfer_mm: float
    top_chamfer_mm: float
    mean_chamfer_mm: float
    max_chamfer_mm: float
    depth_scale_ratio: float
    depth_thickness_ratio_error: float
    depth_ratio_yz_ref: float
    depth_ratio_yz_cand: float
    depth_ratio_yx_ref: float
    depth_ratio_yx_cand: float
    bilateral_x_symmetry_ref: float
    bilateral_x_symmetry_cand: float
    bilateral_x_symmetry_drift: float
    x_centroid_drift_mm: float
    mean_interior_ssim: float
    mean_edge_f1: float
    mean_normal_cos_sim: float
    mean_depth_mae_mm: float
    composite_3axis_score: float
    front_only_would_pass: bool
    three_axis_pass: bool
    spoof_detected: bool
    spoof_type: str
    bottleneck_axis: str
    bottleneck_directive: str
    failures: List[str] = field(default_factory=list)
    per_axis: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    ref_bbox_mm: List[float] = field(default_factory=list)
    cand_bbox_mm: List[float] = field(default_factory=list)
    diagnostic_sheet: Optional[str] = None
    elapsed_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Embedded Headless Blender Cycles/OPTIX 3-Axis Orthographic Renderer Script
# ==============================================================================
_BLENDER_3AXIS_SCRIPT = r'''
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils


AXIS_SPECS = [
    ("front", (0.0, -1.0, 0.0), (90.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
    ("side",  (1.0, 0.0, 0.0),  (90.0, 0.0, 90.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),
    ("top",   (0.0, 0.0, 1.0),  (0.0, 0.0, 0.0),  (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
]


def _setup_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    device_used = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    device_used = dev_type
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"
    return device_used


def _apply_smooth_creases(obj, split_angle_deg: float):
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="OrthoEdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = False


def _make_clay_mat(span: float):
    mat = bpy.data.materials.new("Ortho3AxisClay")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = max(4.0, span * 0.055)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.20, 0.21, 0.24, 1.0)
    mix.inputs["B"].default_value = (0.56, 0.57, 0.60, 1.0)
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.60
    return mat


def _make_view_normal_mat(name: str, r_vec, u_vec, f_vec):
    """Exact linear view-space normal shader: RGB = 0.5 * (dot(N,R), dot(N,U), dot(N,F)) + 0.5."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")

    for idx, vec in enumerate((r_vec, u_vec, f_vec)):
        dot_n = nt.nodes.new("ShaderNodeVectorMath")
        dot_n.operation = "DOT_PRODUCT"
        dot_n.inputs[1].default_value = vec
        nt.links.new(geom.outputs["Normal"], dot_n.inputs[0])

        map_n = nt.nodes.new("ShaderNodeMapRange")
        map_n.clamp = True
        map_n.inputs["From Min"].default_value = -1.0
        map_n.inputs["From Max"].default_value = 1.0
        map_n.inputs["To Min"].default_value = 0.0
        map_n.inputs["To Max"].default_value = 1.0
        nt.links.new(dot_n.outputs["Value"], map_n.inputs["Value"])
        nt.links.new(map_n.outputs["Result"], comb.inputs[idx])

    nt.links.new(comb.outputs["Vector"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
    return mat


def _make_metric_depth_mat(name: str, f_vec, ortho_scale_mm: float):
    """Exact linear metric depth shader: val = clamp(0.50 + 0.80 * dot(P, F) / ortho_scale_mm, 0.05, 0.95)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    dot_n = nt.nodes.new("ShaderNodeVectorMath")
    dot_n.operation = "DOT_PRODUCT"
    dot_n.inputs[1].default_value = f_vec
    nt.links.new(geom.outputs["Position"], dot_n.inputs[0])

    half_s = max(1.0, float(ortho_scale_mm)) * 0.5625  # 0.5 / 0.8 = 0.625; map [-0.5625*S, +0.5625*S] -> [0.05, 0.95]
    map_n = nt.nodes.new("ShaderNodeMapRange")
    map_n.clamp = True
    map_n.inputs["From Min"].default_value = -half_s
    map_n.inputs["From Max"].default_value = half_s
    map_n.inputs["To Min"].default_value = 0.05
    map_n.inputs["To Max"].default_value = 0.95
    nt.links.new(dot_n.outputs["Value"], map_n.inputs["Value"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    for ch in range(3):
        nt.links.new(map_n.outputs["Result"], comb.inputs[ch])
    nt.links.new(comb.outputs["Vector"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
    return mat


def _render_job(job: dict):
    stl_path = Path(job["stl"])
    out_dir = Path(job["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    res = int(job.get("resolution", 640))
    clay_samples = int(job.get("clay_samples", 24))
    map_samples = int(job.get("map_samples", 4))
    margin = float(job.get("margin_factor", 1.16))
    forced_scale = job.get("ortho_scale_mm")
    split_angle = float(job.get("split_angle_deg", 35.0))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    dev_used = _setup_cycles_gpu(scene)

    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))

    objs = [o for o in scene.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh objects imported from {stl_path}")
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    obj = [o for o in scene.objects if o.type == "MESH"][0]

    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    min_b = [min(xs), min(ys), min(zs)]
    max_b = [max(xs), max(ys), max(zs)]
    cx = 0.5 * (min_b[0] + max_b[0])
    cy = 0.5 * (min_b[1] + max_b[1])
    cz = 0.5 * (min_b[2] + max_b[2])
    sx = max(1e-3, max_b[0] - min_b[0])
    sy = max(1e-3, max_b[1] - min_b[1])
    sz = max(1e-3, max_b[2] - min_b[2])
    max_span = max(sx, sy, sz)

    # Center mesh bounding box identically at world origin (0, 0, 0)
    obj.location = (-cx, -cy, -cz)
    bpy.context.view_layer.update()
    _apply_smooth_creases(obj, split_angle)

    ortho_scale_mm = float(forced_scale) if forced_scale is not None else float(max_span * margin)
    # Never clip even if forced_scale was slightly too small for a bloated trap
    if ortho_scale_mm < max_span * 1.06:
        ortho_scale_mm = float(max_span * margin)
    cam_dist = ortho_scale_mm * 2.5

    # World setup
    world = bpy.data.worlds.new("Ortho3AxisWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    # Camera-parented 3-point studio light rig so Front, Side, Top get IDENTICAL raking light!
    rig = bpy.data.objects.new("CameraLightRig", None)
    scene.collection.objects.link(rig)

    cam_d = bpy.data.cameras.new("Ortho3AxisCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale_mm
    cam_d.clip_start = 0.5
    cam_d.clip_end = cam_dist * 4.0
    cam_o = bpy.data.objects.new("Ortho3AxisCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.parent = rig
    cam_o.location = (0.0, 0.0, cam_dist)
    cam_o.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam_o

    # Lights in rig-local space (camera sits at +Z looking -Z, image right=+X, image up=+Y)
    d_l = ortho_scale_mm * 1.9
    base_e = d_l * d_l * 3.0
    lights = []
    for lname, loc, energy, sz_l, col in (
        ("KeyUpperLeft", (-d_l * 0.90, d_l * 0.72, d_l * 1.15), base_e * 2.20, ortho_scale_mm * 0.95, (1.0, 0.99, 0.97)),
        ("FillRight",    (d_l * 1.10,  d_l * 0.15, d_l * 0.95), base_e * 0.72, ortho_scale_mm * 1.25, (0.90, 0.94, 1.0)),
        ("RimBottom",    (0.0,        -d_l * 0.95, d_l * 0.65), base_e * 0.55, ortho_scale_mm * 1.05, (0.98, 0.98, 1.0)),
    ):
        ld = bpy.data.lights.new(lname, "AREA")
        ld.energy = energy
        ld.size = sz_l
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.parent = rig
        lo.location = loc
        lo.rotation_euler = (mathutils.Vector((0.0, 0.0, 0.0)) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lights.append(lo)

    clay_mat = _make_clay_mat(max_span)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    axes_files = {}
    for axis_name, pos_dir, euler_deg, r_vec, u_vec, f_vec in AXIS_SPECS:
        rig.rotation_euler = tuple(math.radians(a) for a in euler_deg)
        bpy.context.view_layer.update()

        clay_p = out_dir / f"{axis_name}_clay.png"
        norm_p = out_dir / f"{axis_name}_normal.png"
        depth_p = out_dir / f"{axis_name}_depth.png"

        # 1. Honest Matte Clay RGBA (transparent background -> crisp sub-pixel silhouette mask!)
        for lo in lights:
            lo.hide_render = False
        obj.data.materials.clear()
        obj.data.materials.append(clay_mat)
        scene.cycles.samples = clay_samples
        scene.cycles.use_denoising = True
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "8"
        if bg:
            bg.inputs["Color"].default_value = (0.86, 0.88, 0.92, 1.0)
            bg.inputs["Strength"].default_value = 0.55
        try:
            scene.view_settings.view_transform = "AgX"
            scene.view_settings.look = "AgX - Medium Contrast"
        except Exception:
            scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.12
        scene.render.filepath = str(clay_p)
        bpy.ops.render.render(write_still=True)

        # 2. Exact Linear View-Space Normal Map RGBA (Raw color management!)
        for lo in lights:
            lo.hide_render = True
        norm_mat = _make_view_normal_mat(f"Norm_{axis_name}", r_vec, u_vec, f_vec)
        obj.data.materials.clear()
        obj.data.materials.append(norm_mat)
        scene.cycles.samples = map_samples
        scene.cycles.use_denoising = False
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "8"
        if bg:
            bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            bg.inputs["Strength"].default_value = 0.0
        scene.view_settings.view_transform = "Raw"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.render.filepath = str(norm_p)
        bpy.ops.render.render(write_still=True)

        # 3. Exact Linear 16-bit Metric Depth Map (Raw color management, pure black bg = 0)
        depth_mat = _make_metric_depth_mat(f"Depth_{axis_name}", f_vec, ortho_scale_mm)
        obj.data.materials.clear()
        obj.data.materials.append(depth_mat)
        scene.cycles.samples = map_samples
        scene.cycles.use_denoising = False
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "BW"
        scene.render.image_settings.color_depth = "16"
        scene.render.filepath = str(depth_p)
        bpy.ops.render.render(write_still=True)

        axes_files[axis_name] = {
            "clay": str(clay_p),
            "normal": str(norm_p),
            "depth": str(depth_p),
        }

    meta = {
        "stl": str(stl_path),
        "stem": stl_path.stem,
        "resolution": res,
        "ortho_scale_mm": round(ortho_scale_mm, 4),
        "mm_per_px": round(ortho_scale_mm / float(res), 6),
        "depth_half_span_mm": round(ortho_scale_mm * 0.5625, 4),
        "depth_range_norm": [0.05, 0.95],
        "bbox_min_mm": [round(v, 3) for v in min_b],
        "bbox_max_mm": [round(v, 3) for v in max_b],
        "bbox_mm": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "max_span_mm": round(max_span, 3),
        "device_used": dev_used,
        "axes": axes_files,
    }
    meta_p = out_dir / "three_axis_meta.json"
    meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected -- <manifest.json>")
    man_path = Path(sys.argv[sys.argv.index("--") + 1])
    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    for job in manifest["jobs"]:
        _render_job(job)


if __name__ == "__main__":
    main()
'''


# ==============================================================================
# Headless Blender OPTIX 3-Axis Rendering API
# ==============================================================================
def render_3axis_ortho_batch(
    jobs: Sequence[Dict[str, Any]],
    cfg: Optional[ThreeAxisRenderConfig] = None,
) -> List[Dict[str, Any]]:
    """
    Render calibrated 3-axis (Front `-Y`, Side `+X`, Top `+Z`) clay + view-normal +
    16-bit metric depth maps for 1..N STLs in ONE headless Blender Cycles/OPTIX
    subprocess serialized via `acquire_blender_gpu_lock()`.

    Each job dict requires: `stl` (Path/str), `out_dir` (Path/str), and optionally
    `ortho_scale_mm`, `resolution`, `clay_samples`, `map_samples`.
    """
    cfg = cfg or ThreeAxisRenderConfig()
    if not jobs:
        return []

    norm_jobs: List[Dict[str, Any]] = []
    for j in jobs:
        sp = Path(j["stl"]).resolve()
        if not sp.is_file():
            raise FileNotFoundError(f"STL not found: {sp}")
        od = Path(j["out_dir"]).resolve()
        od.mkdir(parents=True, exist_ok=True)
        norm_jobs.append(
            {
                "stl": str(sp),
                "out_dir": str(od),
                "resolution": int(j.get("resolution", cfg.resolution)),
                "clay_samples": int(j.get("clay_samples", cfg.clay_samples)),
                "map_samples": int(j.get("map_samples", cfg.map_samples)),
                "margin_factor": float(j.get("margin_factor", cfg.margin_factor)),
                "ortho_scale_mm": j.get("ortho_scale_mm", cfg.ortho_scale_mm),
                "split_angle_deg": float(j.get("split_angle_deg", cfg.split_angle_deg)),
            }
        )

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix="cd3d_3axis_") as td:
        td_p = Path(td)
        man_p = td_p / "manifest.json"
        bl_py = td_p / "render_3axis.py"
        man_p.write_text(json.dumps({"jobs": norm_jobs}, indent=2), encoding="utf-8")
        bl_py.write_text(_BLENDER_3AXIS_SCRIPT, encoding="utf-8")

        cmd = [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(bl_py),
            "--",
            str(man_p),
        ]
        timeout_s = max(int(cfg.timeout_s), 90 * len(norm_jobs))
        with acquire_blender_gpu_lock():
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        if res.returncode != 0:
            raise RuntimeError(
                f"Blender 3-axis OPTIX render failed (rc={res.returncode}):\n{res.stderr[-1800:]}"
            )

    metas: List[Dict[str, Any]] = []
    for j in norm_jobs:
        mp = Path(j["out_dir"]) / "three_axis_meta.json"
        if not mp.is_file():
            raise RuntimeError(f"Missing expected 3-axis metadata file: {mp}")
        metas.append(json.loads(mp.read_text(encoding="utf-8")))
    return metas


def render_3axis_ortho(
    stl_path: Union[Path, str],
    out_dir: Union[Path, str],
    cfg: Optional[ThreeAxisRenderConfig] = None,
) -> Dict[str, Any]:
    """Render calibrated Front (`-Y`), Side (`+X`), and Top (`+Z`) maps for one STL."""
    return render_3axis_ortho_batch([{"stl": stl_path, "out_dir": out_dir}], cfg=cfg)[0]


# ==============================================================================
# Analytical STL Orthographic Projection (Calibration Ground-Truth & Fast Check)
# ==============================================================================
def rasterize_stl_axis_calibrated(
    stl_path: Union[Path, str],
    axis: str,
    ortho_scale_mm: float,
    resolution: int = 640,
    supersample: int = 4,
) -> np.ndarray:
    """
    Exact mathematical orthographic projection of an STL onto `(resolution, resolution)`
    at physical `ortho_scale_mm` matching `AXIS_CAMERA_SPECS[axis]` sub-pixel for sub-pixel.
    Uses Blender Cycles's exact `(i + 0.5) / W` pixel-center convention with `supersample`x
    anti-aliased rasterization so even razor-thin blades match Cycles alpha >= 0.99!
    """
    import trimesh

    spec = AXIS_CAMERA_SPECS[axis]
    mesh = trimesh.load(str(stl_path), force="mesh", process=False)
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    c = 0.5 * (v.min(axis=0) + v.max(axis=0))
    vc = v - c

    r_vec = np.asarray(spec["right"], dtype=np.float64)
    u_vec = np.asarray(spec["up"], dtype=np.float64)
    u_mm = vc @ r_vec
    v_mm = vc @ u_vec

    ss = max(1, int(supersample))
    res_hi = int(resolution) * ss
    px_per_mm = float(res_hi) / max(1e-6, float(ortho_scale_mm))
    # Exact pixel-center mapping: pixel index i spans [i/W, (i+1)/W] with center at (i + 0.5)/W
    px = np.round((u_mm + 0.5 * ortho_scale_mm) * px_per_mm - 0.5).astype(np.int32)
    py = np.round((0.5 * ortho_scale_mm - v_mm) * px_per_mm - 0.5).astype(np.int32)
    pts2d = np.stack([px, py], axis=1)
    tris2d = pts2d[f]

    # Drop degenerate 0-area triangles, fill individually with fillConvexPoly (never XOR!)
    dx1 = tris2d[:, 1, 0] - tris2d[:, 0, 0]
    dy1 = tris2d[:, 1, 1] - tris2d[:, 0, 1]
    dx2 = tris2d[:, 2, 0] - tris2d[:, 0, 0]
    dy2 = tris2d[:, 2, 1] - tris2d[:, 0, 1]
    area2 = dx1 * dy2 - dy1 * dx2
    # Keep non-degenerate triangles from dominant facing side (falls back to all non-zero if mixed)
    pos = area2 > 0
    neg = area2 < 0
    keep = pos if pos.sum() >= neg.sum() else neg
    mask_hi = np.zeros((res_hi, res_hi), dtype=np.uint8)
    for tri in tris2d[keep]:
        cv2.fillConvexPoly(mask_hi, tri, 255)

    if ss == 1:
        return mask_hi
    # Exact >= 50% subpixel coverage matches Cycles `alpha >= 128` threshold!
    blocks = mask_hi.reshape(resolution, ss, resolution, ss)
    cov = (blocks > 0).mean(axis=(1, 3))
    return (cov >= 0.5).astype(np.uint8) * 255


def verify_blender_ortho_calibration(bundle_meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Cross-check Blender's 3-axis orthographic renders against exact analytical STL
    projection + bounding-box millimeter measurements. Proves zero camera flip,
    zero perspective drift, and exact physical scale lock across all 3 axes!
    """
    stl_p = Path(bundle_meta["stl"])
    res = int(bundle_meta["resolution"])
    ortho_s = float(bundle_meta["ortho_scale_mm"])
    mm_per_px = float(bundle_meta["mm_per_px"])
    bx, by, bz = [float(x) for x in bundle_meta["bbox_mm"]]
    expected_wh = {
        "front": (bx, bz),
        "side": (by, bz),
        "top": (bx, by),
    }

    axis_cal: Dict[str, Dict[str, Any]] = {}
    ious: List[float] = []
    max_dim_err_pct = 0.0
    for ax in AXES:
        clay_rgba = np.asarray(Image.open(bundle_meta["axes"][ax]["clay"]).convert("RGBA"))
        bl_mask = clay_rgba[:, :, 3] >= 128
        an_mask = rasterize_stl_axis_calibrated(stl_p, ax, ortho_s, res) > 0
        inter = float(np.logical_and(bl_mask, an_mask).sum())
        union = float(np.logical_or(bl_mask, an_mask).sum())
        cal_iou = inter / max(1.0, union)
        ious.append(cal_iou)

        ys, xs = np.where(bl_mask)
        if len(xs):
            meas_w = (float(xs.max() - xs.min() + 1)) * mm_per_px
            meas_h = (float(ys.max() - ys.min() + 1)) * mm_per_px
        else:
            meas_w = meas_h = 0.0
        exp_w, exp_h = expected_wh[ax]
        err_w = abs(meas_w - exp_w) / max(1.0, exp_w) * 100.0
        err_h = abs(meas_h - exp_h) / max(1.0, exp_h) * 100.0
        max_dim_err_pct = max(max_dim_err_pct, err_w, err_h)

        # Also verify depth map range matches the depth axis!
        depth_u16 = cv2.imread(str(bundle_meta["axes"][ax]["depth"]), cv2.IMREAD_UNCHANGED)
        d_fg = (depth_u16 > 0) & bl_mask if depth_u16 is not None else np.zeros_like(bl_mask)
        if d_fg.any():
            d_norm = depth_u16[d_fg].astype(np.float64) / 65535.0
            half_s = float(bundle_meta["depth_half_span_mm"])
            z_mm = ((d_norm - 0.50) / 0.45) * half_s
            depth_span_mm = float(z_mm.max() - z_mm.min())
        else:
            depth_span_mm = 0.0

        axis_cal[ax] = {
            "blender_vs_analytical_iou": round(cal_iou, 4),
            "measured_wh_mm": [round(meas_w, 2), round(meas_h, 2)],
            "expected_wh_mm": [round(exp_w, 2), round(exp_h, 2)],
            "dim_err_pct": [round(err_w, 2), round(err_h, 2)],
            "visible_depth_span_mm": round(depth_span_mm, 2),
        }

    min_cal_iou = min(ious) if ious else 0.0
    mean_cal_iou = float(np.mean(ious)) if ious else 0.0
    passed = bool(min_cal_iou >= 0.965 and max_dim_err_pct <= 2.5)
    return {
        "stl": str(stl_p),
        "stem": stl_p.stem,
        "calibration_pass": passed,
        "min_axis_cal_iou": round(min_cal_iou, 4),
        "mean_axis_cal_iou": round(mean_cal_iou, 4),
        "max_dim_err_pct": round(max_dim_err_pct, 2),
        "mm_per_px": mm_per_px,
        "ortho_scale_mm": ortho_s,
        "bbox_mm": [round(bx, 2), round(by, 2), round(bz, 2)],
        "per_axis": axis_cal,
    }


# ==============================================================================
# Core Calibrated 3-Axis CV Comparison Engine
# ==============================================================================
def _load_axis_maps(meta: Dict[str, Any], axis: str) -> Dict[str, Any]:
    """Load clay RGB, exact silhouette mask, linear view-normal vecs, and metric depth (mm)."""
    ax_files = meta["axes"][axis]
    clay_rgba = np.asarray(Image.open(ax_files["clay"]).convert("RGBA"), dtype=np.uint8)
    mask = (clay_rgba[:, :, 3] >= 128).astype(np.uint8) * 255
    clay_rgb = clay_rgba[:, :, :3].copy()
    # Composite transparent bg cleanly onto mid-light studio neutral for display
    bg_mask = mask == 0
    clay_rgb[bg_mask] = np.array([22, 26, 34], dtype=np.uint8)
    clay_gray = cv2.cvtColor(clay_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)

    norm_rgba = np.asarray(Image.open(ax_files["normal"]).convert("RGBA"), dtype=np.uint8)
    norm_rgb = norm_rgba[:, :, :3].astype(np.float32)
    norm_vec = (norm_rgb / 255.0) * 2.0 - 1.0
    n_len = np.linalg.norm(norm_vec, axis=2, keepdims=True)
    norm_vec = np.where(n_len > 1e-4, norm_vec / np.maximum(n_len, 1e-4), 0.0).astype(np.float32)

    depth_u16 = cv2.imread(str(ax_files["depth"]), cv2.IMREAD_UNCHANGED)
    if depth_u16 is None:
        depth_mm = np.zeros(mask.shape, dtype=np.float32)
    else:
        if depth_u16.ndim == 3:
            depth_u16 = depth_u16[:, :, 0]
        d_norm = depth_u16.astype(np.float32) / 65535.0
        half_s = float(meta.get("depth_half_span_mm", float(meta["ortho_scale_mm"]) * 0.5625))
        depth_mm = np.where(
            (depth_u16 > 0) & (mask > 0),
            ((d_norm - 0.50) / 0.45) * half_s,
            0.0,
        ).astype(np.float32)

    return {
        "mask": mask,
        "clay_rgb": clay_rgb,
        "clay_gray": clay_gray,
        "norm_rgb": norm_rgba[:, :, :3].copy(),
        "norm_vec": norm_vec,
        "depth_mm": depth_mm,
        "mm_per_px": float(meta["mm_per_px"]),
        "ortho_scale_mm": float(meta["ortho_scale_mm"]),
    }


def _resample_centered(
    arr: np.ndarray,
    scale_factor: float,
    out_size: int,
    interp: int,
    border_val: Any = 0,
) -> np.ndarray:
    """Isotropically scale an image about its center `(out_size/2, out_size/2)` without stretching."""
    h, w = arr.shape[:2]
    if abs(scale_factor - 1.0) < 1e-5 and h == out_size and w == out_size:
        return arr.copy()
    M = np.array(
        [
            [scale_factor, 0.0, (out_size - 1) * 0.5 - scale_factor * (w - 1) * 0.5],
            [0.0, scale_factor, (out_size - 1) * 0.5 - scale_factor * (h - 1) * 0.5],
        ],
        dtype=np.float64,
    )
    return cv2.warpAffine(
        arr,
        M,
        (out_size, out_size),
        flags=interp,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=border_val,
    )


def _resample_axis_bundle(ax_data: Dict[str, Any], scale_factor: float, out_size: int) -> Dict[str, Any]:
    mask = (_resample_centered(ax_data["mask"], scale_factor, out_size, cv2.INTER_NEAREST, 0) >= 128).astype(np.uint8) * 255
    clay_rgb = _resample_centered(ax_data["clay_rgb"], scale_factor, out_size, cv2.INTER_LINEAR, (22, 26, 34))
    clay_gray = _resample_centered(ax_data["clay_gray"], scale_factor, out_size, cv2.INTER_LINEAR, 0.0)
    norm_rgb = _resample_centered(ax_data["norm_rgb"], scale_factor, out_size, cv2.INTER_LINEAR, (0, 0, 0))
    norm_vec = _resample_centered(ax_data["norm_vec"], scale_factor, out_size, cv2.INTER_LINEAR, (0.0, 0.0, 0.0))
    n_len = np.linalg.norm(norm_vec, axis=2, keepdims=True)
    norm_vec = np.where((mask[:, :, None] > 0) & (n_len > 1e-4), norm_vec / np.maximum(n_len, 1e-4), 0.0).astype(np.float32)
    depth_mm = _resample_centered(ax_data["depth_mm"], scale_factor, out_size, cv2.INTER_LINEAR, 0.0)
    depth_mm = np.where(mask > 0, depth_mm, 0.0).astype(np.float32)
    return {
        "mask": mask,
        "clay_rgb": clay_rgb,
        "clay_gray": clay_gray,
        "norm_rgb": norm_rgb,
        "norm_vec": norm_vec,
        "depth_mm": depth_mm,
    }


def _shift_array_xy(arr: np.ndarray, dx: int, dy: int, fill_val: Any = 0) -> np.ndarray:
    if dx == 0 and dy == 0:
        return arr
    h, w = arr.shape[:2]
    out = np.full_like(arr, fill_val)
    x0s = max(0, -dx)
    x1s = min(w, w - dx)
    y0s = max(0, -dy)
    y1s = min(h, h - dy)
    if x1s > x0s and y1s > y0s:
        out[y0s + dy : y1s + dy, x0s + dx : x1s + dx] = arr[y0s:y1s, x0s:x1s]
    return out


def _micro_align_shift(ref_mask: np.ndarray, cand_mask: np.ndarray, max_shift_px: int = 3) -> Tuple[int, int]:
    """Allow only tiny sub-mm rasterization jitter alignment (NEVER hides real shape shifts)."""
    if max_shift_px <= 0:
        return 0, 0
    rb = ref_mask > 0
    best_iou = -1.0
    best_xy = (0, 0)
    for dy in range(-max_shift_px, max_shift_px + 1):
        for dx in range(-max_shift_px, max_shift_px + 1):
            sh = _shift_array_xy(cand_mask, dx, dy, 0) > 0
            inter = float(np.logical_and(rb, sh).sum())
            union = float(np.logical_or(rb, sh).sum())
            iou = inter / max(1.0, union)
            if iou > best_iou:
                best_iou = iou
                best_xy = (dx, dy)
    return best_xy


def _bidirectional_boundary_distances_mm(
    mask_a: np.ndarray,
    mask_b: np.ndarray,
    mm_per_px: float,
) -> Tuple[float, float]:
    """Return `(chamfer_mm, hd95_mm)` bidirectional boundary distances in exact millimeters."""
    # Morphological 1px interior contour (handles thin structures cleanly)
    k3 = np.ones((3, 3), np.uint8)
    ea = cv2.subtract(mask_a, cv2.erode(mask_a, k3)) > 0
    eb = cv2.subtract(mask_b, cv2.erode(mask_b, k3)) > 0
    if not ea.any() or not eb.any():
        return 999.0, 999.0
    dt_a = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 3)
    dt_b = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3)
    d_ab = dt_b[ea] * mm_per_px
    d_ba = dt_a[eb] * mm_per_px
    chamfer = 0.5 * (float(np.mean(d_ab)) + float(np.mean(d_ba)))
    hd95 = max(float(np.percentile(d_ab, 95)), float(np.percentile(d_ba, 95)))
    return round(chamfer, 3), round(hd95, 3)


def _mask_extents_mm(mask: np.ndarray, mm_per_px: float) -> Tuple[float, float]:
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        return 0.0, 0.0
    return (
        round(float(xs.max() - xs.min() + 1) * mm_per_px, 2),
        round(float(ys.max() - ys.min() + 1) * mm_per_px, 2),
    )


def _bilateral_x_symmetry_score(mask: np.ndarray, depth_mm: np.ndarray, mm_per_px: float) -> Tuple[float, float]:
    """
    Measure bilateral X-symmetry around the image vertical centerline (world X=0):
      returns `(sym_score_0_1, centroid_x_offset_mm)`.
    Combines silhouette mirror IoU (0.65) + depth-field mirror agreement (0.35) so a
    depth twist across X (`Y' = Y + k*X`) is caught even on the Front view!
    """
    fg = mask > 0
    if fg.sum() < 50:
        return 0.0, 0.0
    h, w = mask.shape
    xs = np.where(fg)[1]
    cx_px = float(np.mean(xs))
    centroid_off_mm = abs(cx_px - 0.5 * (w - 1)) * mm_per_px

    fg_flip = fg[:, ::-1]
    inter = float(np.logical_and(fg, fg_flip).sum())
    union = float(np.logical_or(fg, fg_flip).sum())
    sil_sym = inter / max(1.0, union)

    shared = fg & fg_flip
    if shared.sum() >= 50:
        d_flip = depth_mm[:, ::-1]
        d_span = max(5.0, float(np.percentile(depth_mm[fg], 95) - np.percentile(depth_mm[fg], 5)))
        d_mae = float(np.mean(np.abs(depth_mm[shared] - d_flip[shared])))
        depth_sym = max(0.0, 1.0 - d_mae / d_span)
    else:
        depth_sym = sil_sym

    sym_score = 0.65 * sil_sym + 0.35 * depth_sym
    return round(sym_score, 4), round(centroid_off_mm, 2)


def _compare_single_axis(
    axis: str,
    ref_ax: Dict[str, Any],
    cand_ax: Dict[str, Any],
    common_mm_per_px: float,
    max_shift_px: int = 3,
) -> Tuple[AxisMetrics, Dict[str, np.ndarray]]:
    """Evaluate all silhouette, boundary, interior relief, normal, and depth metrics for one axis."""
    dx, dy = _micro_align_shift(ref_ax["mask"], cand_ax["mask"], max_shift_px=max_shift_px)
    c_mask = _shift_array_xy(cand_ax["mask"], dx, dy, 0)
    c_clay_rgb = _shift_array_xy(cand_ax["clay_rgb"], dx, dy, (22, 26, 34))
    c_clay_gray = _shift_array_xy(cand_ax["clay_gray"], dx, dy, 0.0)
    c_norm_vec = _shift_array_xy(cand_ax["norm_vec"], dx, dy, 0.0)
    c_depth_mm = _shift_array_xy(cand_ax["depth_mm"], dx, dy, 0.0)

    r_mask = ref_ax["mask"]
    r_bin = r_mask > 0
    c_bin = c_mask > 0

    union_px = max(1.0, float(np.logical_or(r_bin, c_bin).sum()))
    iou = float(np.logical_and(r_bin, c_bin).sum()) / union_px
    missing_pct = 100.0 * float(np.logical_and(r_bin, ~c_bin).sum()) / union_px
    excess_pct = 100.0 * float(np.logical_and(~r_bin, c_bin).sum()) / union_px

    r_outer = ndimage.binary_fill_holes(r_bin)
    c_outer = ndimage.binary_fill_holes(c_bin)
    outer_iou = float(np.logical_and(r_outer, c_outer).sum()) / max(1.0, float(np.logical_or(r_outer, c_outer).sum()))

    chamfer_mm, hd95_mm = _bidirectional_boundary_distances_mm(r_mask, c_mask, common_mm_per_px)

    shared = r_bin & c_bin
    k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    inner = cv2.erode(shared.astype(np.uint8) * 255, k7) > 0
    if inner.sum() < 120:
        inner = shared

    # Lighting-invariant interior relief SSIM + Cavity NCC + Thin Edge-F1 (reusing AutoLab interior_diff math!)
    if inner.sum() >= 50:
        shared_u8 = shared.astype(np.uint8) * 255
        r_norm, r_hp = _robust_clay_normalize(ref_ax["clay_gray"], shared_u8)
        c_norm, c_hp = _robust_clay_normalize(c_clay_gray, shared_u8)
        r_hp_s = np.clip(0.5 + r_hp * 1.85, 0.0, 1.0).astype(np.float32)
        c_hp_s = np.clip(0.5 + c_hp * 1.85, 0.0, 1.0).astype(np.float32)
        ssim_map = 0.55 * _local_ssim_map(r_hp_s, c_hp_s, shared, sigma=2.5) + 0.45 * _local_ssim_map(r_norm, c_norm, shared, sigma=4.0)
        interior_ssim = float(np.clip(np.mean(ssim_map[inner]), 0.0, 1.0))

        # Multi-scale Cavity-NCC
        ncc_acc = 0.0
        for sig_p, wt_p in ((0.0, 0.40), (2.0, 0.35), (4.0, 0.25)):
            rs = cv2.GaussianBlur(r_hp, (0, 0), sig_p) if sig_p > 0 else r_hp
            cs = cv2.GaussianBlur(c_hp, (0, 0), sig_p) if sig_p > 0 else c_hp
            rv = rs[inner] - float(np.mean(rs[inner]))
            cv_ = cs[inner] - float(np.mean(cs[inner]))
            nrm = float(np.linalg.norm(rv) * np.linalg.norm(cv_))
            ncc_acc += wt_p * max(0.0, float(np.dot(rv, cv_) / max(1e-6, nrm)))
        cavity_ncc = float(np.clip(ncc_acc, 0.0, 1.0))

        # Thin Canny interior ridge/groove Edge-F1
        inner_u8 = inner.astype(np.uint8) * 255
        r_edges, _, _, _ = _extract_thin_relief_edges(r_norm, r_hp, inner_u8)
        c_edges, _, _, _ = _extract_thin_relief_edges(c_norm, c_hp, inner_u8)
        re_b = r_edges > 0
        ce_b = c_edges > 0
        if re_b.any() and ce_b.any():
            dt_r = cv2.distanceTransform((~re_b).astype(np.uint8), cv2.DIST_L2, 3)
            dt_c = cv2.distanceTransform((~ce_b).astype(np.uint8), cv2.DIST_L2, 3)
            sig_e = 2.0
            rec = float(np.mean(np.exp(-0.5 * (dt_c[re_b] / sig_e) ** 2)))
            pre = float(np.mean(np.exp(-0.5 * (dt_r[ce_b] / sig_e) ** 2)))
            edge_f1 = 2.0 * rec * pre / max(1e-6, rec + pre)
        elif not re_b.any() and not ce_b.any():
            edge_f1 = 1.0
        else:
            edge_f1 = 0.0

        # View-space Normal Map Cosine Similarity (catches flattened depth/bevels even on Front!)
        rn = ref_ax["norm_vec"]
        cn = c_norm_vec
        dot_n = np.sum(rn * cn, axis=2)
        dot_map = np.clip(dot_n, -1.0, 1.0)
        normal_cos_sim = float(np.clip(np.mean(np.maximum(0.0, dot_map[inner])), 0.0, 1.0))

        # Metric Depth MAE (mm) & Relative Depth Correlation
        rd = ref_ax["depth_mm"]
        cd = c_depth_mm
        depth_err_map = np.abs(rd - cd)
        depth_mae_mm = float(np.mean(depth_err_map[inner]))
        rd0 = rd[inner] - float(np.mean(rd[inner]))
        cd0 = cd[inner] - float(np.mean(cd[inner]))
        dnrm = float(np.linalg.norm(rd0) * np.linalg.norm(cd0))
        depth_corr = float(np.clip(np.dot(rd0, cd0) / max(1e-6, dnrm), 0.0, 1.0)) if dnrm > 1e-4 else 1.0
    else:
        ssim_map = np.zeros(r_mask.shape, dtype=np.float32)
        dot_map = np.zeros(r_mask.shape, dtype=np.float32)
        depth_err_map = np.zeros(r_mask.shape, dtype=np.float32)
        interior_ssim = 0.0
        cavity_ncc = 0.0
        edge_f1 = 0.0
        normal_cos_sim = 0.0
        depth_mae_mm = 999.0
        depth_corr = 0.0

    ref_wh = _mask_extents_mm(r_mask, common_mm_per_px)
    cand_wh = _mask_extents_mm(c_mask, common_mm_per_px)
    ax_span_mm = max(10.0, max(ref_wh))
    chamfer_score = max(0.0, 1.0 - (chamfer_mm / (0.06 * ax_span_mm)))
    depth_score = max(0.0, 1.0 - (depth_mae_mm / (0.12 * ax_span_mm)))
    axis_score = 100.0 * (
        0.38 * iou
        + 0.14 * chamfer_score
        + 0.16 * normal_cos_sim
        + 0.12 * interior_ssim
        + 0.10 * edge_f1
        + 0.10 * depth_score
    )

    metrics = AxisMetrics(
        axis=axis,
        axis_tag=AXIS_CAMERA_SPECS[axis]["axis_tag"],
        iou=round(iou, 4),
        outer_iou=round(outer_iou, 4),
        chamfer_mm=chamfer_mm,
        hd95_mm=hd95_mm,
        missing_mass_pct=round(missing_pct, 2),
        excess_mass_pct=round(excess_pct, 2),
        interior_ssim=round(interior_ssim, 4),
        cavity_ncc=round(cavity_ncc, 4),
        edge_f1=round(edge_f1, 4),
        normal_cos_sim=round(normal_cos_sim, 4),
        depth_mae_mm=round(depth_mae_mm, 3),
        depth_corr=round(depth_corr, 4),
        ref_ext_wh_mm=ref_wh,
        cand_ext_wh_mm=cand_wh,
        shift_dx_dy_px=(int(dx), int(dy)),
        axis_score=round(axis_score, 2),
    )

    # Visual diagnostic overlays for this axis
    sil_overlay = (ref_ax["clay_rgb"].astype(np.float32) * 0.30).astype(np.uint8)
    matched = r_bin & c_bin
    missing = r_bin & (~c_bin)
    excess = (~r_bin) & c_bin
    sil_overlay[matched] = (sil_overlay[matched] * 0.35 + np.array([46, 210, 118]) * 0.65).astype(np.uint8)
    sil_overlay[missing] = (sil_overlay[missing] * 0.20 + np.array([245, 62, 62]) * 0.80).astype(np.uint8)
    sil_overlay[excess] = (sil_overlay[excess] * 0.20 + np.array([62, 152, 255]) * 0.80).astype(np.uint8)
    r_edge = cv2.Canny(r_mask, 50, 150) > 0
    sil_overlay[r_edge] = np.array([246, 246, 246], dtype=np.uint8)

    # Combined Normal + Depth Error Heatmap
    norm_err = np.clip(1.0 - np.maximum(0.0, dot_map), 0.0, 1.0)
    dep_err_n = np.clip(depth_err_map / max(5.0, 0.12 * ax_span_mm), 0.0, 1.0)
    comb_err = np.clip(0.55 * norm_err + 0.45 * dep_err_n, 0.0, 1.0)
    heat = cv2.cvtColor(
        cv2.applyColorMap(np.clip(comb_err * 255.0, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO),
        cv2.COLOR_BGR2RGB,
    )
    heat_vis = np.where(shared[:, :, None], heat, np.array([18, 21, 28], dtype=np.uint8))
    # Highlight non-overlapping error zones cleanly on heatmap too
    heat_vis[missing] = np.array([185, 32, 42], dtype=np.uint8)
    heat_vis[excess] = np.array([40, 96, 195], dtype=np.uint8)

    visuals = {
        "ref_clay": ref_ax["clay_rgb"],
        "cand_clay": c_clay_rgb,
        "sil_diff": sil_overlay,
        "nd_heat": heat_vis,
    }
    return metrics, visuals


def _render_3axis_diagnostic_sheet(
    result: ThreeAxisDiffResult,
    axis_visuals: Dict[str, Dict[str, np.ndarray]],
    out_path: Path,
    title: Optional[str] = None,
) -> Path:
    """
    Render a crisp, publication-grade compact `<= 1600 px` 3-Axis Orthographic CV Diff Board:
      3 Rows (Front -Y, Side +X, Top +Z) x 4 Columns (Ref Clay, Cand Clay, Sil Diff, Normal+Depth Heatmap)
      + right-hand 3-Axis Metrics & Spoof-Trap Verdict Column!
    Total dimensions: `1560 x 1060` (compact, razor-sharp for single-image inspection).
    """
    tile_sz = 285
    pad = 8
    lbl_h = 22
    hdr_h = 68
    ftr_h = 40
    sidebar_w = 340
    total_w = 4 * tile_sz + sidebar_w + 6 * pad  # 1140 + 340 + 48 = 1528 px (<= 1600 px!)
    total_h = hdr_h + 3 * (tile_sz + lbl_h + pad) + ftr_h + pad

    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_h = _load_font(19)
    f_m = _load_font(14)
    f_s = _load_font(12)

    verdict_txt = "3-AXIS PASS" if result.three_axis_pass else (
        f"SPOOF CAUGHT: {result.spoof_type}" if result.spoof_detected else "3-AXIS FAIL"
    )
    verdict_col = (64, 224, 130) if result.three_axis_pass else (255, 82, 82)
    hdr_title = title or f"AUTOLAB V10 3-AXIS ORTHO CV DIFF — {result.cand_name} vs {result.ref_name}"
    dr.text((14, 10), hdr_title[:92], fill=(246, 222, 150), font=f_h)

    # Top-right verdict pill
    pill_w = min(430, max(190, len(verdict_txt) * 10 + 30))
    dr.rounded_rectangle([total_w - pill_w - 14, 8, total_w - 14, 38], radius=12, fill=verdict_col)
    dr.text((total_w - pill_w, 15), verdict_txt, fill=(10, 13, 18), font=f_m)

    sub_line = (
        f"Front IoU: {result.front_iou:.3f} | Side IoU: {result.side_iou:.3f} | Top IoU: {result.top_iou:.3f} | "
        f"Chamfer: {result.mean_chamfer_mm:.2f} mm | Depth Ratio Err: {result.depth_thickness_ratio_error*100:.1f}% | "
        f"Sym Drift: {result.bilateral_x_symmetry_drift:.3f} | 3-Axis Score: {result.composite_3axis_score:.1f}/100"
    )
    dr.text((14, 42), sub_line, fill=(195, 214, 238), font=f_s)

    col_headers = [
        ("1. REF CLAY", (224, 186, 98)),
        ("2. CAND CLAY", (92, 198, 255)),
        ("3. SIL DIFF (G/R/B)", (74, 226, 138)),
        ("4. NORM+DEPTH ERR", (255, 132, 88)),
    ]

    for r_idx, ax in enumerate(AXES):
        ry = hdr_h + r_idx * (tile_sz + lbl_h + pad)
        ax_m = result.per_axis[ax]
        vis = axis_visuals[ax]
        imgs = [vis["ref_clay"], vis["cand_clay"], vis["sil_diff"], vis["nd_heat"]]
        ax_ok = ax_m["iou"] >= (0.85 if ax == "front" else 0.80)
        row_col = (72, 224, 132) if ax_ok else (255, 86, 86)

        for c_idx, (c_lbl, c_col) in enumerate(col_headers):
            cx = pad + c_idx * (tile_sz + pad)
            if c_idx == 0:
                lbl_txt = f"{AXIS_LABELS[ax]} — REF CLAY"
            elif c_idx == 1:
                lbl_txt = f"{AXIS_LABELS[ax]} — CAND CLAY"
            elif c_idx == 2:
                lbl_txt = f"SIL DIFF (IoU {ax_m['iou']:.3f} | {ax_m['chamfer_mm']:.1f}mm)"
            else:
                lbl_txt = f"NORM+DEP (NC {ax_m['normal_cos_sim']:.2f} | dZ {ax_m['depth_mae_mm']:.1f}mm)"
            dr.rectangle([cx, ry, cx + tile_sz, ry + lbl_h], fill=(20, 25, 35))
            dr.text((cx + 6, ry + 4), lbl_txt[:38], fill=row_col if c_idx in (0, 2) else c_col, font=f_s)
            tile_im = _fit_tile(Image.fromarray(imgs[c_idx]), tile_sz, tile_sz, bg=(16, 19, 25))
            sheet.paste(tile_im, (cx, ry + lbl_h))
            dr.rectangle([cx, ry, cx + tile_sz, ry + lbl_h + tile_sz], outline=row_col if c_idx == 2 else (60, 72, 92), width=2)

    # Right sidebar: Structured 3-Axis Scorecard + Front-Only vs 3-Axis Trap Comparison
    sx = pad + 4 * (tile_sz + pad)
    sy_top = hdr_h
    sy_bot = hdr_h + 3 * (tile_sz + lbl_h + pad) - pad
    dr.rectangle([sx, sy_top, sx + sidebar_w, sy_bot], fill=(16, 20, 29), outline=(72, 84, 108), width=2)

    y = sy_top + 12
    dr.text((sx + 12, y), "3-AXIS SCORECARD", fill=(246, 222, 150), font=f_m)
    y += 26

    bars = [
        ("Front (-Y) IoU", result.front_iou, 0.85),
        ("Side (+X) IoU", result.side_iou, 0.80),
        ("Top (+Z) IoU", result.top_iou, 0.80),
        ("Interior SSIM", result.mean_interior_ssim, 0.68),
        ("Relief Edge-F1", result.mean_edge_f1, 0.62),
        ("Normal Cos Sim", result.mean_normal_cos_sim, 0.78),
    ]
    bar_w = sidebar_w - 28
    for lbl, val, thr in bars:
        col = (72, 228, 134) if val >= thr else ((248, 196, 78) if val >= thr - 0.12 else (255, 84, 84))
        dr.text((sx + 14, y), f"{lbl}: {val*100:.1f}%", fill=col, font=f_s)
        dr.rectangle([sx + 14, y + 17, sx + 14 + bar_w, y + 29], fill=(28, 34, 46))
        fw = int(round(bar_w * max(0.0, min(1.0, val))))
        dr.rectangle([sx + 14, y + 17, sx + 14 + fw, y + 29], fill=col)
        tx = sx + 14 + int(round(bar_w * thr))
        dr.line([(tx, y + 15), (tx, y + 31)], fill=(235, 240, 250), width=1)
        y += 40

    y += 10
    dr.line([(sx + 10, y), (sx + sidebar_w - 10, y)], fill=(58, 68, 88), width=1)
    y += 12
    dr.text((sx + 12, y), "3D CALIBRATION & TRAP AUDIT", fill=(246, 222, 150), font=f_m)
    y += 24

    info_rows = [
        (f"Scale: {result.common_mm_per_px:.3f} mm/px ({result.scale_mode})", (195, 212, 232)),
        (f"Ref BBox: {result.ref_bbox_mm[0]:.1f}x{result.ref_bbox_mm[1]:.1f}x{result.ref_bbox_mm[2]:.1f} mm", (195, 212, 232)),
        (f"Cand BBox: {result.cand_bbox_mm[0]:.1f}x{result.cand_bbox_mm[1]:.1f}x{result.cand_bbox_mm[2]:.1f} mm", (195, 212, 232)),
        (f"Depth Scale Y: {result.depth_scale_ratio:.2f}x (err {result.depth_thickness_ratio_error*100:.1f}%)", (72, 228, 134) if result.depth_thickness_ratio_error <= 0.15 else (255, 86, 86)),
        (f"Chamfer F/S/T: {result.front_chamfer_mm:.1f}/{result.side_chamfer_mm:.1f}/{result.top_chamfer_mm:.1f} mm", (195, 212, 232)),
        (f"Depth MAE: {result.mean_depth_mae_mm:.2f} mm", (195, 212, 232)),
        (f"X-Sym Ref/Cand: {result.bilateral_x_symmetry_ref:.2f} / {result.bilateral_x_symmetry_cand:.2f}", (195, 212, 232)),
        (f"Front-Only Judge: {'WOULD PASS!' if result.front_only_would_pass else 'FAIL'}", (255, 190, 72) if (result.front_only_would_pass and not result.three_axis_pass) else (195, 212, 232)),
        (f"3-Axis Judge: {'PASS' if result.three_axis_pass else 'FAIL (BLOCKED)'}", verdict_col),
        (f"Spoof Trap: {result.spoof_type}", (255, 86, 86) if result.spoof_detected else (72, 228, 134)),
        (f"Worst Axis: {result.bottleneck_axis.upper()}", (255, 172, 102)),
    ]
    for txt, col in info_rows:
        dr.text((sx + 14, y), txt[:46], fill=col, font=f_s)
        y += 22

    if result.failures:
        y += 8
        dr.text((sx + 12, y), "FAIL-CLOSED BLOCKERS:", fill=(255, 100, 100), font=f_m)
        y += 20
        for fl in result.failures[:8]:
            dr.text((sx + 14, y), f"- {fl[:38]}", fill=(255, 145, 145), font=f_s)
            y += 18

    # Footer
    fy = total_h - ftr_h + 10
    dr.text(
        (14, fy),
        f"DIRECTIVE: {result.bottleneck_directive[:130]}",
        fill=(255, 184, 118) if not result.three_axis_pass else (142, 224, 170),
        font=f_s,
    )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def compare_3axis_bundles(
    ref_meta: Dict[str, Any],
    cand_meta: Dict[str, Any],
    *,
    scale_mode: str = "physical_mm",
    thresholds: Optional[ThreeAxisThresholds] = None,
    max_shift_px: int = 3,
    out_sheet: Optional[Union[Path, str]] = None,
    title: Optional[str] = None,
) -> ThreeAxisDiffResult:
    """
    Compare two rendered 3-axis orthographic bundles (`ref_meta` vs `cand_meta`)
    across Front (`-Y`), Side (`+X`), and Top (`+Z`) with unified physical scale.

    `scale_mode`:
      - `"physical_mm"` (default): Resamples both to exact shared `common_mm_per_px`
        so absolute millimeter size AND all 3D aspect ratios are verified.
      - `"front_height_locked"`: Isotropically rescales candidate across ALL 3 axes
        by `ref_front_height / cand_front_height` (useful when matching scale-free
        concepts while STILL catching every depth-ratio / pancake / bloat / shear spoof!).
    """
    t0 = time.time()
    thr = thresholds or ThreeAxisThresholds()
    res = int(min(ref_meta["resolution"], cand_meta["resolution"]))

    ref_raw = {ax: _load_axis_maps(ref_meta, ax) for ax in AXES}
    cand_raw = {ax: _load_axis_maps(cand_meta, ax) for ax in AXES}

    ref_mpp = float(ref_meta["mm_per_px"])
    cand_mpp = float(cand_meta["mm_per_px"])

    if scale_mode == "front_height_locked":
        r_fh = max(1.0, float(ref_meta["bbox_mm"][2]))
        c_fh = max(1.0, float(cand_meta["bbox_mm"][2]))
        iso_k = r_fh / c_fh
        eff_cand_mpp = cand_mpp * iso_k
        common_mpp = max(ref_mpp, eff_cand_mpp)
        ref_scale = ref_mpp / common_mpp
        cand_scale = eff_cand_mpp / common_mpp
    else:
        scale_mode = "physical_mm"
        common_mpp = max(ref_mpp, cand_mpp)
        ref_scale = ref_mpp / common_mpp
        cand_scale = cand_mpp / common_mpp

    per_axis_objs: Dict[str, AxisMetrics] = {}
    axis_visuals: Dict[str, Dict[str, np.ndarray]] = {}
    resampled_ref: Dict[str, Dict[str, Any]] = {}
    resampled_cand: Dict[str, Dict[str, Any]] = {}

    for ax in AXES:
        r_ax = _resample_axis_bundle(ref_raw[ax], ref_scale, res)
        c_ax = _resample_axis_bundle(cand_raw[ax], cand_scale, res)
        if scale_mode == "front_height_locked":
            # Also scale candidate metric depth isotropically to match physical mm frame
            r_fh = max(1.0, float(ref_meta["bbox_mm"][2]))
            c_fh = max(1.0, float(cand_meta["bbox_mm"][2]))
            c_ax["depth_mm"] = c_ax["depth_mm"] * float(r_fh / c_fh)
        resampled_ref[ax] = r_ax
        resampled_cand[ax] = c_ax
        am, vis = _compare_single_axis(ax, r_ax, c_ax, common_mpp, max_shift_px=max_shift_px)
        per_axis_objs[ax] = am
        axis_visuals[ax] = vis

    front_m = per_axis_objs["front"]
    side_m = per_axis_objs["side"]
    top_m = per_axis_objs["top"]

    # Depth-thickness ratios measured directly from calibrated orthographic silhouettes!
    rx_m = max(1.0, front_m.ref_ext_wh_mm[0])
    rz_m = max(1.0, front_m.ref_ext_wh_mm[1])
    ry_m = max(1.0, 0.5 * (side_m.ref_ext_wh_mm[0] + top_m.ref_ext_wh_mm[1]))

    cx_m = max(1.0, front_m.cand_ext_wh_mm[0])
    cz_m = max(1.0, front_m.cand_ext_wh_mm[1])
    cy_m = max(1.0, 0.5 * (side_m.cand_ext_wh_mm[0] + top_m.cand_ext_wh_mm[1]))

    yz_ref = ry_m / rz_m
    yz_cand = cy_m / cz_m
    yx_ref = ry_m / rx_m
    yx_cand = cy_m / cx_m
    depth_scale_ratio = cy_m / max(1e-3, ry_m)
    err_yz = abs(yz_cand - yz_ref) / max(1e-4, yz_ref)
    err_yx = abs(yx_cand - yx_ref) / max(1e-4, yx_ref)
    depth_ratio_err = max(err_yz, err_yx)

    # Bilateral X-symmetry across Front (-Y) and Top (+Z)
    f_sym_r, _ = _bilateral_x_symmetry_score(resampled_ref["front"]["mask"], resampled_ref["front"]["depth_mm"], common_mpp)
    t_sym_r, _ = _bilateral_x_symmetry_score(resampled_ref["top"]["mask"], resampled_ref["top"]["depth_mm"], common_mpp)
    f_sym_c, f_off_c = _bilateral_x_symmetry_score(resampled_cand["front"]["mask"], resampled_cand["front"]["depth_mm"], common_mpp)
    t_sym_c, t_off_c = _bilateral_x_symmetry_score(resampled_cand["top"]["mask"], resampled_cand["top"]["depth_mm"], common_mpp)
    sym_ref = 0.5 * (f_sym_r + t_sym_r)
    sym_cand = 0.5 * (f_sym_c + t_sym_c)
    sym_drift = abs(sym_cand - sym_ref)
    x_centroid_drift_mm = round(max(f_off_c, t_off_c), 2)

    front_iou = front_m.iou
    side_iou = side_m.iou
    top_iou = top_m.iou
    min_axis_iou = min(front_iou, side_iou, top_iou)
    combined_iou = (front_iou + side_iou + top_iou) / 3.0

    mean_chamfer = (front_m.chamfer_mm + side_m.chamfer_mm + top_m.chamfer_mm) / 3.0
    max_chamfer = max(front_m.chamfer_mm, side_m.chamfer_mm, top_m.chamfer_mm)
    mean_ssim = (front_m.interior_ssim + side_m.interior_ssim + top_m.interior_ssim) / 3.0
    mean_edge_f1 = (front_m.edge_f1 + side_m.edge_f1 + top_m.edge_f1) / 3.0
    mean_norm_cos = (front_m.normal_cos_sim + side_m.normal_cos_sim + top_m.normal_cos_sim) / 3.0
    mean_depth_mae = (front_m.depth_mae_mm + side_m.depth_mae_mm + top_m.depth_mae_mm) / 3.0

    # Fail-closed 3-axis gate
    ref_max_span = max(10.0, float(ref_meta.get("max_span_mm", max(rx_m, ry_m, rz_m))))
    max_chamfer_allowed = max(thr.max_chamfer_mm, ref_max_span * (thr.max_chamfer_pct_of_span / 100.0))

    failures: List[str] = []
    if front_iou < thr.min_front_iou:
        failures.append(f"FRONT_IOU_FAIL: {front_iou:.3f} < {thr.min_front_iou:.2f}")
    if side_iou < thr.min_side_iou:
        failures.append(f"SIDE_IOU_FAIL: {side_iou:.3f} < {thr.min_side_iou:.2f}")
    if top_iou < thr.min_top_iou:
        failures.append(f"TOP_IOU_FAIL: {top_iou:.3f} < {thr.min_top_iou:.2f}")
    if combined_iou < thr.min_combined_3axis_iou:
        failures.append(f"COMBINED_3AXIS_IOU_FAIL: {combined_iou:.3f} < {thr.min_combined_3axis_iou:.2f}")
    if max_chamfer > max_chamfer_allowed:
        failures.append(f"CHAMFER_DIST_FAIL: max={max_chamfer:.2f} mm > {max_chamfer_allowed:.2f} mm")
    if depth_ratio_err > thr.max_depth_ratio_error:
        failures.append(f"DEPTH_THICKNESS_RATIO_FAIL: err={depth_ratio_err*100:.1f}% > {thr.max_depth_ratio_error*100:.0f}% (Y={depth_scale_ratio:.2f}x)")
    if mean_ssim < thr.min_interior_ssim:
        failures.append(f"INTERIOR_SSIM_FAIL: {mean_ssim:.3f} < {thr.min_interior_ssim:.2f}")
    if mean_edge_f1 < thr.min_edge_f1:
        failures.append(f"EDGE_F1_FAIL: {mean_edge_f1:.3f} < {thr.min_edge_f1:.2f}")
    if mean_norm_cos < thr.min_normal_cos_sim:
        failures.append(f"NORMAL_COS_FAIL: {mean_norm_cos:.3f} < {thr.min_normal_cos_sim:.2f}")
    if sym_drift > thr.max_symmetry_drift_delta:
        failures.append(f"SYMMETRY_DRIFT_FAIL: delta={sym_drift:.3f} > {thr.max_symmetry_drift_delta:.2f}")

    front_only_would_pass = bool(front_iou >= thr.front_only_spoof_iou_thresh)
    three_axis_pass = len(failures) == 0

    # Classify Front-Only 3D Distortion Spoofs forensically using local slice thickness + centerline slope + symmetry!
    #   - True Pancake/Bloat changes local per-row Side (+X) & per-col Top (+Z) cross-section thickness uniformly.
    #   - Shear (`Y' = Y + k*Z`) keeps local per-row Side thickness ~1.0x while tilting the Side centerline!
    #   - Asymmetric Twist (`Y' = Y + k*X`) keeps local per-col Top thickness ~1.0x while spiking X-symmetry drift & Top tilt!
    def _local_slice_thickness_and_slope(mask_u8: np.ndarray, along_rows: bool) -> Tuple[float, float]:
        fg_b = mask_u8 > 0
        if fg_b.sum() < 40:
            return 0.0, 0.0
        coords: List[float] = []
        centers: List[float] = []
        spans: List[float] = []
        h_m, w_m = fg_b.shape
        if along_rows:
            for r in range(h_m):
                xs_r = np.where(fg_b[r])[0]
                if len(xs_r) >= 2:
                    coords.append(float(r))
                    centers.append(0.5 * float(xs_r[0] + xs_r[-1]))
                    spans.append(float(xs_r[-1] - xs_r[0] + 1))
        else:
            for c_i in range(w_m):
                ys_c = np.where(fg_b[:, c_i])[0]
                if len(ys_c) >= 2:
                    coords.append(float(c_i))
                    centers.append(0.5 * float(ys_c[0] + ys_c[-1]))
                    spans.append(float(ys_c[-1] - ys_c[0] + 1))
        if len(spans) < 5:
            return float(np.median(spans)) if spans else 0.0, 0.0
        c_arr = np.asarray(coords, dtype=np.float64)
        m_arr = np.asarray(centers, dtype=np.float64)
        c_arr = c_arr - np.mean(c_arr)
        slope = float(np.dot(c_arr, m_arr - np.mean(m_arr)) / max(1e-6, float(np.dot(c_arr, c_arr))))
        return float(np.median(spans)), slope

    ref_side_th, ref_side_sl = _local_slice_thickness_and_slope(resampled_ref["side"]["mask"], along_rows=True)
    cand_side_th, cand_side_sl = _local_slice_thickness_and_slope(resampled_cand["side"]["mask"], along_rows=True)
    ref_top_th, ref_top_sl = _local_slice_thickness_and_slope(resampled_ref["top"]["mask"], along_rows=False)
    cand_top_th, cand_top_sl = _local_slice_thickness_and_slope(resampled_cand["top"]["mask"], along_rows=False)

    local_side_ratio = cand_side_th / max(1.0, ref_side_th)
    local_top_ratio = cand_top_th / max(1.0, ref_top_th)
    local_thickness_ratio = 0.5 * (local_side_ratio + local_top_ratio)
    side_slope_delta = abs(cand_side_sl - ref_side_sl)
    top_slope_delta = abs(cand_top_sl - ref_top_sl)

    spoof_detected = False
    spoof_type = "NONE"
    if front_only_would_pass and not three_axis_pass:
        if side_iou < thr.min_side_iou or top_iou < thr.min_top_iou:
            spoof_detected = True
            if local_thickness_ratio < 0.78 and depth_scale_ratio < 0.80:
                spoof_type = "FRONT_ONLY_SPOOF_PANCAKE"
            elif (
                (sym_drift > thr.max_symmetry_drift_delta or top_slope_delta > 0.16)
                and abs(local_top_ratio - 1.0) < 0.25
            ):
                spoof_type = "FRONT_ONLY_SPOOF_TWIST_ASYM"
            elif side_slope_delta > 0.16 and abs(local_side_ratio - 1.0) < 0.25:
                spoof_type = "FRONT_ONLY_SPOOF_SHEAR_OR_WARP"
            elif local_thickness_ratio > 1.25 and depth_scale_ratio > 1.25:
                spoof_type = "FRONT_ONLY_SPOOF_BLOAT"
            elif depth_scale_ratio < 0.80:
                spoof_type = "FRONT_ONLY_SPOOF_PANCAKE"
            elif depth_scale_ratio > 1.25:
                spoof_type = "FRONT_ONLY_SPOOF_BLOAT"
            elif sym_drift > thr.max_symmetry_drift_delta:
                spoof_type = "FRONT_ONLY_SPOOF_TWIST_ASYM"
            else:
                spoof_type = "FRONT_ONLY_SPOOF_SHEAR_OR_WARP"
        elif mean_norm_cos < thr.min_normal_cos_sim or mean_ssim < thr.min_interior_ssim:
            spoof_detected = True
            spoof_type = "FRONT_ONLY_SPOOF_RELIEF_COLLAPSE"

    # Weighted 3-axis composite score (heavily penalized by weakest axis & depth ratio error!)
    depth_ratio_score = max(0.0, 1.0 - depth_ratio_err)
    sym_score_term = max(0.0, 1.0 - sym_drift * 3.0)
    composite_3axis = 100.0 * (
        0.24 * combined_iou
        + 0.24 * min_axis_iou
        + 0.16 * depth_ratio_score
        + 0.14 * mean_norm_cos
        + 0.10 * mean_ssim
        + 0.06 * mean_edge_f1
        + 0.06 * sym_score_term
    )
    if not three_axis_pass:
        composite_3axis = min(composite_3axis, 64.9)

    worst_ax = min(AXES, key=lambda a: per_axis_objs[a].axis_score)
    if three_axis_pass:
        directive = "All 3 orthographic axes (-Y, +X, +Z), metric depth, normals, and relief PASS."
    elif spoof_detected:
        directive = (
            f"CAUGHT {spoof_type}: Front IoU={front_iou:.3f} would trick 2D check, "
            f"but Side={side_iou:.3f}, Top={top_iou:.3f}, Y-scale={depth_scale_ratio:.2f}x failed!"
        )
    else:
        directive = f"Fix bottleneck on {AXIS_LABELS[worst_ax]} (IoU={per_axis_objs[worst_ax].iou:.3f}, Chamfer={per_axis_objs[worst_ax].chamfer_mm:.2f} mm)."

    res_obj = ThreeAxisDiffResult(
        ref_name=str(ref_meta.get("stem", "ref")),
        cand_name=str(cand_meta.get("stem", "cand")),
        scale_mode=scale_mode,
        common_mm_per_px=round(common_mpp, 5),
        front_iou=round(front_iou, 4),
        side_iou=round(side_iou, 4),
        top_iou=round(top_iou, 4),
        min_axis_iou=round(min_axis_iou, 4),
        combined_3axis_iou=round(combined_iou, 4),
        front_chamfer_mm=front_m.chamfer_mm,
        side_chamfer_mm=side_m.chamfer_mm,
        top_chamfer_mm=top_m.chamfer_mm,
        mean_chamfer_mm=round(mean_chamfer, 3),
        max_chamfer_mm=round(max_chamfer, 3),
        depth_scale_ratio=round(depth_scale_ratio, 4),
        depth_thickness_ratio_error=round(depth_ratio_err, 4),
        depth_ratio_yz_ref=round(yz_ref, 4),
        depth_ratio_yz_cand=round(yz_cand, 4),
        depth_ratio_yx_ref=round(yx_ref, 4),
        depth_ratio_yx_cand=round(yx_cand, 4),
        bilateral_x_symmetry_ref=round(sym_ref, 4),
        bilateral_x_symmetry_cand=round(sym_cand, 4),
        bilateral_x_symmetry_drift=round(sym_drift, 4),
        x_centroid_drift_mm=x_centroid_drift_mm,
        mean_interior_ssim=round(mean_ssim, 4),
        mean_edge_f1=round(mean_edge_f1, 4),
        mean_normal_cos_sim=round(mean_norm_cos, 4),
        mean_depth_mae_mm=round(mean_depth_mae, 3),
        composite_3axis_score=round(composite_3axis, 2),
        front_only_would_pass=front_only_would_pass,
        three_axis_pass=three_axis_pass,
        spoof_detected=spoof_detected,
        spoof_type=spoof_type,
        bottleneck_axis=worst_ax,
        bottleneck_directive=directive,
        failures=failures,
        per_axis={ax: per_axis_objs[ax].to_dict() for ax in AXES},
        ref_bbox_mm=[round(float(x), 2) for x in ref_meta["bbox_mm"]],
        cand_bbox_mm=[round(float(x), 2) for x in cand_meta["bbox_mm"]],
        elapsed_s=round(time.time() - t0, 3),
    )

    if out_sheet is not None:
        sheet_p = _render_3axis_diagnostic_sheet(res_obj, axis_visuals, Path(out_sheet), title=title)
        res_obj.diagnostic_sheet = str(sheet_p)

    return res_obj


def compare_stls_3axis(
    ref_stl: Union[Path, str],
    cand_stl: Union[Path, str],
    out_dir: Union[Path, str],
    *,
    render_cfg: Optional[ThreeAxisRenderConfig] = None,
    scale_mode: str = "physical_mm",
    thresholds: Optional[ThreeAxisThresholds] = None,
    title: Optional[str] = None,
) -> ThreeAxisDiffResult:
    """End-to-end 3-axis render + calibrated CV diff between two STLs in ONE Blender pass."""
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    metas = render_3axis_ortho_batch(
        [
            {"stl": ref_stl, "out_dir": out_p / "ref_3axis"},
            {"stl": cand_stl, "out_dir": out_p / "cand_3axis"},
        ],
        cfg=render_cfg,
    )
    sheet_p = out_p / f"{Path(cand_stl).stem}_vs_{Path(ref_stl).stem}_3axis_diff.jpg"
    res = compare_3axis_bundles(
        metas[0],
        metas[1],
        scale_mode=scale_mode,
        thresholds=thresholds,
        out_sheet=sheet_p,
        title=title,
    )
    (out_p / "three_axis_diff_report.json").write_text(json.dumps(res.to_dict(), indent=2), encoding="utf-8")
    return res


def render_3axis_calibration_sheet(
    bundle_meta: Dict[str, Any],
    cal_report: Dict[str, Any],
    out_path: Union[Path, str],
    title: Optional[str] = None,
) -> Path:
    """
    Render a compact `<= 1600 px` 3-Axis Calibration Proof Sheet for a single model:
      3 Columns (Front -Y, Side +X, Top +Z) x 3 Rows (Matte Clay, View-Space Normal, Metric Depth)!
    """
    tile_sz = 310
    pad = 8
    lbl_h = 24
    hdr_h = 62
    ftr_h = 38
    total_w = 3 * tile_sz + 4 * pad  # 962 px (<= 1600 px!)
    total_h = hdr_h + 3 * (tile_sz + lbl_h + pad) + ftr_h + pad

    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_h = _load_font(18)
    f_m = _load_font(13)
    f_s = _load_font(12)

    bx, by, bz = cal_report["bbox_mm"]
    dr.text(
        (12, 10),
        (title or f"3-AXIS ORTHO CALIBRATION — {bundle_meta['stem']}")[:76],
        fill=(246, 222, 150),
        font=f_h,
    )
    st_col = (70, 226, 134) if cal_report["calibration_pass"] else (255, 86, 86)
    dr.text(
        (12, 36),
        f"BBox: {bx:.1f}x{by:.1f}x{bz:.1f} mm | Scale: {cal_report['mm_per_px']:.3f} mm/px | "
        f"Cal-IoU min: {cal_report['min_axis_cal_iou']:.4f} | Max Dim Err: {cal_report['max_dim_err_pct']:.2f}% | "
        f"{'PASS' if cal_report['calibration_pass'] else 'FAIL'}",
        fill=st_col,
        font=f_s,
    )

    row_specs = [
        ("MATTE CLAY (ALBEDO+AO)", "clay", (232, 238, 248)),
        ("VIEW-SPACE NORMAL (RAW)", "normal", (140, 178, 255)),
        ("METRIC DEPTH 16-BIT (RAW)", "depth", (92, 226, 214)),
    ]

    for c_idx, ax in enumerate(AXES):
        ax_data = _load_axis_maps(bundle_meta, ax)
        ax_cal = cal_report["per_axis"][ax]
        # False-color depth visualization for human inspection (Turbo inside foreground!)
        fg = ax_data["mask"] > 0
        if fg.any():
            d_fg = ax_data["depth_mm"][fg]
            dmin, dmax = float(np.percentile(d_fg, 2)), float(np.percentile(d_fg, 98))
            d_norm = np.clip((ax_data["depth_mm"] - dmin) / max(1.0, dmax - dmin), 0.0, 1.0)
            d_col = cv2.cvtColor(
                cv2.applyColorMap(np.clip(d_norm * 255.0, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO),
                cv2.COLOR_BGR2RGB,
            )
            d_vis = np.where(fg[:, :, None], d_col, np.array([18, 21, 28], dtype=np.uint8))
        else:
            d_vis = np.full((*ax_data["mask"].shape, 3), 18, dtype=np.uint8)

        n_vis = np.where(fg[:, :, None], ax_data["norm_rgb"], np.array([18, 21, 28], dtype=np.uint8))
        maps_col = [ax_data["clay_rgb"], n_vis, d_vis]

        for r_idx, (r_lbl, _key, col) in enumerate(row_specs):
            cx = pad + c_idx * (tile_sz + pad)
            ry = hdr_h + r_idx * (tile_sz + lbl_h + pad)
            dr.rectangle([cx, ry, cx + tile_sz, ry + lbl_h], fill=(20, 25, 35))
            head = (
                f"{AXIS_LABELS[ax]} | Cal {ax_cal['blender_vs_analytical_iou']:.3f}"
                if r_idx == 0
                else f"{AXIS_LABELS[ax]} — {r_lbl}"
            )
            dr.text((cx + 8, ry + 5), head[:40], fill=col, font=f_s)
            sheet.paste(_fit_tile(Image.fromarray(maps_col[r_idx]), tile_sz, tile_sz, bg=(16, 19, 25)), (cx, ry + lbl_h))
            dr.rectangle([cx, ry, cx + tile_sz, ry + lbl_h + tile_sz], outline=(62, 74, 96), width=2)

    dr.text(
        (12, total_h - ftr_h + 10),
        f"Device: {bundle_meta.get('device_used', 'OPTIX')} | Ortho Scale: {cal_report['ortho_scale_mm']:.1f} mm | "
        f"Unified 3-axis physical scale locked across -Y, +X, +Z",
        fill=(182, 198, 222),
        font=f_m,
    )
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_p, quality=92)
    return out_p


# ==============================================================================
# 2D Multi-View Concept Mode (Front + Optional Side / Top Concept Images)
# ==============================================================================
def compare_stl_to_multiview_concepts(
    stl_path: Union[Path, str],
    front_concept_img: Union[Path, str],
    out_dir: Union[Path, str],
    *,
    side_concept_img: Optional[Union[Path, str]] = None,
    top_concept_img: Optional[Union[Path, str]] = None,
    render_cfg: Optional[ThreeAxisRenderConfig] = None,
) -> Dict[str, Any]:
    """
    Compare a candidate STL against 1–3 orthographic 2D concept images (`front`,
    optional `side`, optional `top`) using calibrated Blender 3-axis clay renders
    + `extract_concept_mask` + `interior_diff`.
    """
    from cosplaydad.cad.concept_mask import extract_concept_mask

    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    meta = render_3axis_ortho(stl_path, out_p / "cand_3axis", cfg=render_cfg)
    res = int(meta["resolution"])

    concept_map = {
        "front": Path(front_concept_img),
        "side": Path(side_concept_img) if side_concept_img else None,
        "top": Path(top_concept_img) if top_concept_img else None,
    }
    per_axis_res: Dict[str, Dict[str, Any]] = {}
    evaluated_ious: List[float] = []

    for ax, cimg in concept_map.items():
        if cimg is None or not cimg.is_file():
            continue
        ax_d = _load_axis_maps(meta, ax)
        c_res = extract_concept_mask(cimg, flip_v=False, canvas_h=res, canvas_w=res)
        c_mask = c_res["true_mask"]
        c_gray = cv2.cvtColor(c_res["rgb_norm"], cv2.COLOR_RGB2GRAY).astype(np.float32)

        # Normalize CAD silhouette isotropically to match concept bounding box height/width
        ys, xs = np.where(ax_d["mask"] > 0)
        cys, cxs = np.where(c_mask > 0)
        if len(xs) < 10 or len(cxs) < 10:
            per_axis_res[ax] = {"iou": 0.0, "interior_ssim": 0.0}
            evaluated_ious.append(0.0)
            continue
        mh = max(1, int(ys.max() - ys.min() + 1))
        ch = max(1, int(cys.max() - cys.min() + 1))
        sc = float(ch) / float(mh)
        m_res = _resample_axis_bundle(ax_d, sc, res)
        dx, dy = _micro_align_shift(c_mask, m_res["mask"], max_shift_px=12)
        m_mask = _shift_array_xy(m_res["mask"], dx, dy, 0)
        m_gray = _shift_array_xy(m_res["clay_gray"], dx, dy, 0.0)

        rb = c_mask > 0
        mb = m_mask > 0
        iou = float(np.logical_and(rb, mb).sum()) / max(1.0, float(np.logical_or(rb, mb).sum()))
        shared = rb & mb
        if shared.sum() >= 50:
            su8 = shared.astype(np.uint8) * 255
            rn, rhp = _robust_clay_normalize(c_gray, su8)
            mn, mhp = _robust_clay_normalize(m_gray, su8)
            ssim_v = float(np.clip(np.mean(_local_ssim_map(rn, mn, shared, sigma=3.5)[shared]), 0.0, 1.0))
        else:
            ssim_v = 0.0
        per_axis_res[ax] = {
            "concept_img": str(cimg),
            "iou": round(iou, 4),
            "interior_ssim": round(ssim_v, 4),
            "shift_dx_dy_px": [int(dx), int(dy)],
        }
        evaluated_ious.append(iou)

    return {
        "stl": str(stl_path),
        "axes_evaluated": list(per_axis_res.keys()),
        "mean_iou": round(float(np.mean(evaluated_ious)) if evaluated_ious else 0.0, 4),
        "min_iou": round(float(min(evaluated_ious)) if evaluated_ious else 0.0, 4),
        "per_axis": per_axis_res,
        "render_meta": meta,
    }


# ==============================================================================
# Adversarial 3D Distortion Trap Generator (Read-Only Input -> Scratch Output)
# ==============================================================================
def generate_adversarial_3d_traps(
    ref_stl: Union[Path, str],
    out_dir: Union[Path, str],
) -> Dict[str, Dict[str, Any]]:
    """
    Generate deterministic 3D distortion traps from `ref_stl` (strictly read-only!)
    into `out_dir`. Every trap leaves `(X, Z)` coordinates 100% untouched so a
    Front-only (`-Y`) 2D silhouette check gets `front_iou > 0.98` (FOOLED!), while
    Side (`+X`) and Top (`+Z`) axes expose the 3D corruption immediately!

    Returns mapping `trap_id -> {"stl": Path, "expect_pass": bool, "expect_spoof": bool, "description": str}`.
    """
    import trimesh

    ref_p = Path(ref_stl)
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    base = trimesh.load(str(ref_p), force="mesh", process=False)
    v0 = np.asarray(base.vertices, dtype=np.float64)
    f0 = np.asarray(base.faces, dtype=np.int64)
    c = 0.5 * (v0.min(axis=0) + v0.max(axis=0))
    ext = v0.max(axis=0) - v0.min(axis=0)

    def _save(name: str, verts: np.ndarray, expect_pass: bool, expect_spoof: bool, desc: str) -> Dict[str, Any]:
        # Keep grounded min_z = 0
        vv = verts.copy()
        vv[:, 2] -= float(vv[:, 2].min())
        m = trimesh.Trimesh(vertices=vv, faces=f0.copy(), process=False)
        dst = out_p / f"{ref_p.stem}__{name}.stl"
        m.export(str(dst))
        return {
            "trap_id": name,
            "stl": str(dst),
            "expect_pass": expect_pass,
            "expect_spoof": expect_spoof,
            "description": desc,
            "extents_mm": [round(float(x), 2) for x in (vv.max(axis=0) - vv.min(axis=0))],
        }

    traps: Dict[str, Dict[str, Any]] = {}

    # 1. Pancake-flattened (Y scaled to 0.25x, X & Z IDENTICAL!)
    v_pan = v0.copy()
    v_pan[:, 1] = c[1] + (v0[:, 1] - c[1]) * 0.25
    traps["pancake_025"] = _save(
        "pancake_025",
        v_pan,
        expect_pass=False,
        expect_spoof=True,
        desc="Pancake-flattened Y*0.25 (X,Z unchanged -> front_iou > 0.98 spoof)",
    )

    # 2. Bloated-depth (Y scaled to 2.00x, X & Z IDENTICAL!)
    v_bloat = v0.copy()
    v_bloat[:, 1] = c[1] + (v0[:, 1] - c[1]) * 2.00
    traps["bloat_200"] = _save(
        "bloat_200",
        v_bloat,
        expect_pass=False,
        expect_spoof=True,
        desc="Bloated-depth Y*2.00 (X,Z unchanged -> front_iou > 0.98 spoof)",
    )

    # 3. Depth-shear (Y sheared linearly along Z by 0.42 * Z, X & Z IDENTICAL!)
    v_shear = v0.copy()
    shear_k = max(0.32, min(0.55, 0.70 * ext[1] / max(10.0, ext[2])))
    v_shear[:, 1] = v0[:, 1] + shear_k * (v0[:, 2] - c[2])
    traps["shear_yz"] = _save(
        "shear_yz",
        v_shear,
        expect_pass=False,
        expect_spoof=True,
        desc=f"Side profile Y-shear ({shear_k:.2f}*Z, X,Z unchanged -> front_iou > 0.98 spoof)",
    )

    # 4. Asymmetric X-twist in depth (Y shifted linearly by +0.45 * X, X & Z IDENTICAL!)
    v_twist = v0.copy()
    twist_k = max(0.35, min(0.60, 0.75 * ext[1] / max(10.0, ext[0])))
    v_twist[:, 1] = v0[:, 1] + twist_k * (v0[:, 0] - c[0])
    traps["asymmetric_twist_yx"] = _save(
        "asymmetric_twist_yx",
        v_twist,
        expect_pass=False,
        expect_spoof=True,
        desc=f"Asymmetric depth twist ({twist_k:.2f}*X, X,Z unchanged -> front_iou > 0.98 spoof)",
    )

    # 5. Faithful Control (tiny 1.5% uniform micro-tolerance — MUST PASS all 3 axes!)
    v_ok = v0.copy()
    v_ok[:, 1] = c[1] + (v0[:, 1] - c[1]) * 1.015
    traps["faithful_control"] = _save(
        "faithful_control",
        v_ok,
        expect_pass=True,
        expect_spoof=False,
        desc="Faithful control (+1.5% Y tolerance -> MUST PASS all 3 axes, zero false positive)",
    )

    return traps


def three_axis_round_qa_gate(round_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fail-closed QA gate adapter for `cosplaydad.labs.autolab.judge` (`unshuffle_and_decide`
    & `decide_dual_tier`), matching the contract of `ferrari_bridge.ferrari_round_qa_gate`.

    When `three_axis` is present in `round_metrics` and `strict_3axis_gate` is True (default),
    ANY 3-axis failure or front-only spoof forces `qa["qa_pass"] = False` so the blind judge
    ALWAYS fails closed to `REVERT` — even if a front-only view fooled visual judges!
    """
    qa = dict(round_metrics.get("qa") or {})
    if "qa_pass" not in qa:
        qa["qa_pass"] = bool(qa.get("is_closed_manifold", True) and qa.get("surface_clean", True))

    t3 = round_metrics.get("three_axis")
    if isinstance(t3, dict):
        strict = bool(t3.get("strict_3axis_gate", True))
        t3_pass = bool(t3.get("three_axis_pass", False))
        qa["three_axis_pass"] = t3_pass
        qa["spoof_detected"] = bool(t3.get("spoof_detected", False))
        qa["spoof_type"] = str(t3.get("spoof_type", "NONE"))
        qa["composite_3axis_score"] = t3.get("composite_3axis_score")
        if strict and not t3_pass:
            qa["qa_pass"] = False
            qa["three_axis_failures"] = list(t3.get("failures") or [])
    return qa


def diff_3axis_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Ready-to-wire `cd3d autolab diff-3axis` CLI handler."""
    ap = argparse.ArgumentParser(
        prog="cd3d autolab diff-3axis",
        description="AutoLab V10 3-Axis Orthographic CV Diff Engine (-Y, +X, +Z)",
    )
    ap.add_argument("ref_stl", type=Path, help="Reference STL path")
    ap.add_argument("cand_stl", type=Path, help="Candidate STL path")
    ap.add_argument("-o", "--out-dir", type=Path, required=True, help="Output directory")
    ap.add_argument("--scale-mode", default="physical_mm", choices=("physical_mm", "front_height_locked"))
    ap.add_argument("--resolution", type=int, default=640)
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args(argv)

    res = compare_stls_3axis(
        args.ref_stl,
        args.cand_stl,
        args.out_dir,
        render_cfg=ThreeAxisRenderConfig(resolution=args.resolution, clay_samples=args.samples),
        scale_mode=args.scale_mode,
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if res.three_axis_pass else 1


_cli = diff_3axis_cli


__all__ = [
    "AXES",
    "AXIS_LABELS",
    "AXIS_CAMERA_SPECS",
    "ThreeAxisRenderConfig",
    "ThreeAxisThresholds",
    "AxisMetrics",
    "ThreeAxisDiffResult",
    "render_3axis_ortho",
    "render_3axis_ortho_batch",
    "rasterize_stl_axis_calibrated",
    "verify_blender_ortho_calibration",
    "compare_3axis_bundles",
    "compare_stls_3axis",
    "render_3axis_calibration_sheet",
    "compare_stl_to_multiview_concepts",
    "generate_adversarial_3d_traps",
    "three_axis_round_qa_gate",
    "diff_3axis_cli",
]


if __name__ == "__main__":
    raise SystemExit(diff_3axis_cli())
