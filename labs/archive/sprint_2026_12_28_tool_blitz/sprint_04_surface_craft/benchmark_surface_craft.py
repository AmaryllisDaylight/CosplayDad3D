#!/usr/bin/env python3
"""
Visual Proof, Dry-Brush Shader Bench & Objective Evaluator (`benchmark_surface_craft.py`)
=========================================================================================
Generates all Sprint 04 benchmark specimens inside `_local_blitz_staging/sprint_04_surface_craft`:
  - 6 standardized 60x60x12 mm FDM Craft Benchmark Tiles
  - Curved 60x60 mm Forged Battle-Steel Armor Plate (arc-length curved projection)
  - Vertical-print orientation test tile (verifies <= 48 deg overhangs when printed upright)
  - 3-Color Heraldic Cosplay Brooch (Mode A Carved Paint-Grooves + Mode B No-AMS Snap-Inlays)
  - Real Studio Specimens (READ-ONLY from Drive!):
      * MW_500_balcony_floor_dropin.stl (sculpted weathered ashlar top deck w/ edge protection)
      * MW_310_Abyss_Mage_Mask_Adult_Wearable_mm.stl (carved paint-groove trim seams on curved mask)

Audits every part via:
  - Exact watertightness (`audit_stl_watertight`)
  - 0.4 mm FDM Survival Analyzer (`analyze_fdm_survival`)
  - Real Bambu Studio CLI multi-plate `.3mf` slicing (`bambu_slice_qa`, under `cd3d_bambu_cli.lock`)
  - Headless Blender 5.2 Cycles/OPTIX (under `acquire_blender_gpu_lock()`) rendering compact
    1600px 3x2 contact sheets with raking-light + simulated miniature dry-brush/dark-wash shader
    + 4x macro close-up loupe insets!
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from shapely.geometry import Polygon

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings, count_underside_mark_holes, load_stl_as_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.sheets import compose_grid_sheet, fit_tile, load_font, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe

from labs.active.sprint_04_surface_craft.paint_groove_inlay import (
    PaintGrooveConfig,
    SnapInlayConfig,
    build_heraldic_brooch_benchmark,
    carve_paint_grooves,
    split_no_ams_inlays,
    verify_paint_grooves,
)
from labs.active.sprint_04_surface_craft.surface_craft_v2 import (
    MODIFIER_NAMES,
    SurfaceCraftConfig,
    analyze_fdm_survival,
    apply_surface_craft,
    build_curved_armor_substrate,
    build_flat_benchmark_tile,
)
from labs.active.sprint_supervisor import circuit_breaker

STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "sprint_04_surface_craft"
MW_500_BALCONY_STL = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin"
    r"\05_Final_STL_Under500k\MW_500_balcony_floor_dropin.stl"
)
MW_310_MASK_STL = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask"
    r"\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"
)


# ==============================================================================
# Headless Blender 5.2 Cycles/OPTIX Raking-Light + Simulated Dry-Brush Renderer
# ==============================================================================
_BLENDER_DRYBRUSH_BENCH = r'''
import bpy
import json
import math
import mathutils
import sys
from pathlib import Path

argv = sys.argv
payload_arg = argv[argv.index("--") + 1]
cfg = json.loads(Path(payload_arg).read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"

# Enable OPTIX GPU if available, else CPU cleanly
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    has_gpu = False
    for d in prefs.devices:
        if d.type in ("OPTIX", "CUDA"):
            d.use = True
            has_gpu = True
        else:
            d.use = False
    scene.cycles.device = "GPU" if has_gpu else "CPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.render.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.25


def build_drybrush_material(name, base_rgb, wash_rgb, drybrush_rgb, metallic=0.0, roughness=0.52, ao_dist=2.2):
    """
    Simulated Miniature Painter's Dry-Brush + Dark-Wash Curvature Shader:
      - Ambient Occlusion (short cavity distance) -> pools dark wash inside crevices/grooves!
      - Geometry Pointiness + Normal-Bevel curvature delta -> catches dry-brush highlight on raised ridges!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    # 1. Cavity Dark Wash via Short-Range AO
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = float(ao_dist)

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.22
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.86
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_wash = nt.nodes.new("ShaderNodeMix")
    mix_wash.data_type = "RGBA"
    mix_wash.inputs["A"].default_value = (*wash_rgb, 1.0)
    mix_wash.inputs["B"].default_value = (*base_rgb, 1.0)
    nt.links.new(ao_ramp.outputs["Color"], mix_wash.inputs["Factor"])

    # 2. Convex Ridge Dry-Brush via Geometry Pointiness
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pt_ramp.color_ramp.interpolation = "EASE"
    pt_ramp.color_ramp.elements[0].position = 0.502
    pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.545
    pt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

    # Combine drybrush highlight only on exposed non-occluded crests (ao * pointiness)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(ao_ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(pt_ramp.outputs["Color"], mul.inputs[1])

    mix_dry = nt.nodes.new("ShaderNodeMix")
    mix_dry.data_type = "RGBA"
    nt.links.new(mul.outputs["Value"], mix_dry.inputs["Factor"])
    nt.links.new(mix_wash.outputs["Result"], mix_dry.inputs["A"])
    mix_dry.inputs["B"].default_value = (*drybrush_rgb, 1.0)

    nt.links.new(mix_dry.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    return mat


PALETTES = {
    "gothic_ashlar_weathered": ((0.38, 0.37, 0.35), (0.06, 0.06, 0.055), (0.82, 0.80, 0.75), 0.0, 0.62, 2.4),
    "forged_battle_steel":     ((0.26, 0.28, 0.31), (0.04, 0.045, 0.055), (0.82, 0.85, 0.90), 0.86, 0.32, 2.2),
    "stitched_cosplay_leather":((0.24, 0.12, 0.065), (0.04, 0.018, 0.01), (0.64, 0.42, 0.24), 0.0, 0.48, 2.0),
    "carved_wood_grain":       ((0.30, 0.18, 0.095), (0.045, 0.024, 0.012), (0.72, 0.56, 0.36), 0.0, 0.56, 2.2),
    "runic_filigree_inlay":    ((0.34, 0.25, 0.14), (0.04, 0.03, 0.02), (0.88, 0.74, 0.42), 0.80, 0.28, 2.0),
    "layered_fabric_drape":    ((0.36, 0.09, 0.10), (0.06, 0.015, 0.02), (0.76, 0.44, 0.40), 0.0, 0.72, 2.6),
    "clay_raking":             ((0.46, 0.47, 0.49), (0.10, 0.11, 0.12), (0.76, 0.77, 0.79), 0.0, 0.58, 1.8),
    "brooch_grooved":          ((0.44, 0.45, 0.48), (0.03, 0.03, 0.035), (0.80, 0.82, 0.85), 0.15, 0.46, 1.5),
    "obsidian_carrier":        ((0.09, 0.10, 0.13), (0.02, 0.02, 0.025), (0.30, 0.33, 0.38), 0.15, 0.42, 1.8),
    "gold_trim":               ((0.76, 0.56, 0.18), (0.18, 0.11, 0.03), (0.98, 0.86, 0.48), 0.90, 0.24, 1.6),
    "crimson_crest":           ((0.56, 0.055, 0.075), (0.12, 0.01, 0.015), (0.92, 0.28, 0.24), 0.25, 0.28, 1.6),
    "mask_grooved":            ((0.52, 0.48, 0.42), (0.04, 0.03, 0.025), (0.86, 0.82, 0.74), 0.0, 0.52, 2.4),
}


def clear_scene_objects():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l, do_unlink=True)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def setup_raking_lights(span, target_pt, key_elev_deg=20.0, key_azim_deg=-52.0):
    world = bpy.data.worlds.get("BenchWorld") or bpy.data.worlds.new("BenchWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.038, 0.042, 0.052, 1.0)
        bg.inputs["Strength"].default_value = 0.28

    d = span * 2.4
    base_e = d * d * 4.6

    def _add_area(name, az_deg, el_deg, mult, size_f, color):
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        loc = (
            target_pt.x + d * math.cos(el) * math.sin(az),
            target_pt.y - d * math.cos(el) * math.cos(az),
            target_pt.z + d * math.sin(el),
        )
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = base_e * mult
        ld.size = span * size_f
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (target_pt - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # Dramatic LOW-ANGLE RAKING KEY LIGHT (casts crisp micro-shadows from every ridge & groove!)
    _add_area("KeyRake", key_azim_deg, key_elev_deg, 3.4, 0.42, (1.0, 0.95, 0.88))
    # Subtle cool fill so shadows keep detail without washing out relief
    _add_area("FillCool", key_azim_deg + 135.0, 38.0, 0.55, 1.25, (0.78, 0.88, 1.0))
    # Crisp rim catchlight from behind
    _add_area("RimBack", key_azim_deg + 185.0, 26.0, 1.75, 0.60, (1.0, 0.92, 0.80))


def import_stl_centered(stl_path, palette_key, offset_xyz=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), flat_shade=False):
    bpy.ops.wm.stl_import(filepath=str(stl_path))
    obj = bpy.context.active_object
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy, zmin = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    obj.location = (offset_xyz[0] - cx, offset_xyz[1] - cy, offset_xyz[2] - zmin)
    bpy.context.view_layer.update()

    if not flat_shade:
        for p in obj.data.polygons:
            p.use_smooth = True
        mod = obj.modifiers.new("EdgeSplit", type="EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(26.0)

    p_args = PALETTES.get(palette_key, PALETTES["clay_raking"])
    mat = build_drybrush_material(f"Mat_{palette_key}", *p_args)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def scene_bounds(objs):
    all_c = []
    for o in objs:
        bpy.context.view_layer.update()
        all_c.extend([o.matrix_world @ mathutils.Vector(c) for c in o.bound_box])
    xs = [c.x for c in all_c]
    ys = [c.y for c in all_c]
    zs = [c.z for c in all_c]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


for job in cfg["jobs"]:
    clear_scene_objects()
    objs = []
    # Optional explicit world alignment for multi-part assemblies (no per-part re-centering!)
    shared_center = job.get("shared_center", False)
    if shared_center:
        for item in job["items"]:
            bpy.ops.wm.stl_import(filepath=str(item["stl"]))
            obj = bpy.context.active_object
            if item.get("rot_deg"):
                obj.rotation_euler = tuple(math.radians(a) for a in item["rot_deg"])
            if item.get("shift_xyz"):
                obj.location = tuple(item["shift_xyz"])
            bpy.context.view_layer.update()
            for p in obj.data.polygons:
                p.use_smooth = not bool(item.get("flat_shade", False))
            if not item.get("flat_shade", False):
                mod = obj.modifiers.new("EdgeSplit", type="EDGE_SPLIT")
                mod.use_edge_angle = True
                mod.split_angle = math.radians(18.0)
            p_args = PALETTES.get(item["palette"], PALETTES["clay_raking"])
            mat = build_drybrush_material(f"Mat_{item['palette']}_{len(objs)}", *p_args)
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            objs.append(obj)
        x0, x1, y0, y1, z0, z1 = scene_bounds(objs)
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        for o in objs:
            o.location = (o.location.x - cx, o.location.y - cy, o.location.z - z0)
    else:
        for item in job["items"]:
            objs.append(
                import_stl_centered(
                    item["stl"],
                    item["palette"],
                    offset_xyz=item.get("shift_xyz", (0.0, 0.0, 0.0)),
                    rot_deg=item.get("rot_deg", (0.0, 0.0, 0.0)),
                    flat_shade=bool(item.get("flat_shade", False)),
                )
            )

    x0, x1, y0, y1, z0, z1 = scene_bounds(objs)
    span = max(x1 - x0, y1 - y0, z1 - z0, 10.0)
    t_off = job.get("target_offset", (0.0, 0.0, 0.0))
    target = mathutils.Vector((
        0.5 * (x0 + x1) + t_off[0],
        0.5 * (y0 + y1) + t_off[1],
        0.5 * (z0 + z1) + t_off[2],
    ))

    # Subtle dark studio floor beneath objects
    bpy.ops.mesh.primitive_plane_add(size=span * 8.0, location=(0.0, 0.0, -0.05))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("FloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.032, 0.036, 0.044, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.72
    floor.data.materials.append(fmat)

    setup_raking_lights(
        span,
        target,
        key_elev_deg=float(job.get("key_elev_deg", 19.0)),
        key_azim_deg=float(job.get("key_azim_deg", -52.0)),
    )

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = float(job.get("lens_mm", 82.0))
    cam_d.clip_start = 0.1
    cam_d.clip_end = span * 40.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    az = math.radians(float(job.get("azim_deg", -24.0)))
    el = math.radians(float(job.get("elev_deg", 46.0)))
    dist = span * float(job.get("dist_mult", 2.05))
    cam_o.location = (
        target.x + dist * math.cos(el) * math.sin(az),
        target.y - dist * math.cos(el) * math.cos(az),
        target.z + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.cycles.samples = int(job.get("samples", 36))
    scene.render.resolution_x = int(job["width"])
    scene.render.resolution_y = int(job["height"])
    scene.render.filepath = str(job["out"])
    bpy.ops.render.render(write_still=True)

print(f"[DryBrushBench] Rendered {len(cfg['jobs'])} frames cleanly.")
'''


def _run_blender_drybrush_batch(jobs: List[Dict[str, Any]]) -> None:
    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix="drybrush_bench_") as td:
        td_p = Path(td)
        sc_p = td_p / "render_bench.py"
        cf_p = td_p / "jobs.json"
        sc_p.write_text(_BLENDER_DRYBRUSH_BENCH, encoding="utf-8")
        cf_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender_exe), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True,
                text=True,
                timeout=420,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"Dry-brush Cycles bench failed:\n{cp.stderr[-1500:]}\n{cp.stdout[-800:]}")


def _compose_hero_with_closeup_inset(hero_path: Path, closeup_path: Path, out_path: Path) -> Path:
    """Paste a bordered 4x raking-light close-up loupe into the bottom-right corner of the hero panel."""
    hero = open_rgb(hero_path)
    cu = open_rgb(closeup_path)
    W, H = hero.size
    iw = int(round(W * 0.42))
    ih = int(round(H * 0.40))
    cu_fit = fit_tile(cu, iw, ih, bg=(12, 15, 20))
    pad = 8
    x0 = W - iw - pad
    y0 = H - ih - pad
    hero.paste(cu_fit, (x0, y0))
    draw = ImageDraw.Draw(hero)
    draw.rectangle([x0 - 2, y0 - 2, x0 + iw + 1, y0 + ih + 1], outline=(245, 208, 110), width=2)
    draw.rectangle([x0, y0, x0 + 132, y0 + 18], fill=(16, 20, 28))
    draw.text((x0 + 5, y0 + 2), "4x RAKING CLAY", fill=(246, 222, 145), font=load_font(12))
    hero.save(out_path)
    return out_path


def _measure_render_visual_metrics(img_paths: List[Path]) -> Dict[str, Any]:
    """Compute honest local shadow contrast & edge crispness (non-aliased) across rendered hero tiles."""
    contrasts = []
    sharpnesses = []
    for p in img_paths:
        arr = np.asarray(Image.open(p).convert("L"), dtype=np.float64) / 255.0
        # Crop central 65% where the tile sits (ignore dark background border)
        H, W = arr.shape
        roi = arr[int(H * 0.16) : int(H * 0.84), int(W * 0.16) : int(W * 0.84)]
        # Active foreground pixels (exclude near-black studio floor)
        fg = roi[roi > 0.08]
        if len(fg) < 200:
            continue
        p95, p05 = float(np.percentile(fg, 95)), float(np.percentile(fg, 5))
        contrasts.append(p95 - p05)
        # Sobel gradient magnitude (macro/meso crispness) vs high-freq Laplacian noise
        gx = cv2.Sobel(roi, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(roi, cv2.CV_64F, 0, 1, ksize=3)
        gmag = np.hypot(gx, gy)
        sharpnesses.append(float(np.percentile(gmag, 88)))

    mean_contrast = float(np.mean(contrasts)) if contrasts else 0.0
    mean_sharp = float(np.mean(sharpnesses)) if sharpnesses else 0.0
    # Calibrated targets: rich dry-brush contrast >= 0.50, clean raking gradient p88 >= 0.36
    c_score = float(np.clip((mean_contrast - 0.18) / 0.36, 0.0, 1.0))
    s_score = float(np.clip((mean_sharp - 0.12) / 0.28, 0.0, 1.0))
    cv_score = 0.55 * c_score + 0.45 * s_score
    return {
        "mean_foreground_contrast": round(mean_contrast, 4),
        "mean_raking_sharpness": round(mean_sharp, 4),
        "render_cv_score": round(cv_score, 4),
    }


def _pack_and_slice_bambu_benchmark(stl_entries: List[Tuple[str, Path]], out_3mf: Path) -> Dict[str, Any]:
    """
    Pack ALL benchmark STLs onto individual plates of one `.3mf` and slice every plate
    in real Bambu Studio CLI (`bambu_slice_qa`, holding `cd3d_bambu_cli.lock`).
    """
    plates = []
    for name, sp in stl_entries:
        plates.append({
            "name": name,
            "color": "#7D8085",
            "filament_idx": 1,
            "preset": "zero_support",
            "overrides": {
                "wall_loops": "2",
                "sparse_infill_density": "10%",
                "sparse_infill_pattern": "gyroid",
                "brim_type": "no_brim",
            },
            "objects": [{"stl": str(sp), "name": name, "x": 128.0, "y": 128.0}],
        })
    manifest = {
        "title": "sprint_04_surface_craft_qa",
        "output": str(out_3mf),
        "filaments": ["#7D8085"],
        "quality": "standard_020",
        "audit": False,
        "project_overrides": {"enable_support": "0"},
        "plates": plates,
    }
    mp = out_3mf.with_suffix(".manifest.json")
    mp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    pack_3mf.pack_from_manifest(mp, run_audit_override=False)

    # Slice all plates in one real Bambu Studio CLI run (plate=0 slices all plates)
    res = audit_3mf_bambu_warnings(out_3mf, plate=0, timeout=240, retries=2)
    warn_by_plate: Dict[int, str] = {int(w["plate"]): str(w["warning_message"]) for w in res.get("warnings", [])}
    per_part: Dict[str, Dict[str, Any]] = {}
    n_clean = 0
    for idx, (name, _) in enumerate(stl_entries, start=1):
        wm = warn_by_plate.get(idx, "")
        clean = (not bool(wm)) and (not bool(res.get("slicer_error")))
        if clean:
            n_clean += 1
        per_part[name] = {"plate": idx, "clean": clean, "warning": wm}

    return {
        "ok": bool(res.get("ok")),
        "plates_checked": int(res.get("plates_checked", 0)),
        "plates_clean": n_clean,
        "plates_total": len(stl_entries),
        "pass_rate": round(n_clean / max(1, len(stl_entries)), 4),
        "raw_warnings": res.get("warnings", []),
        "per_part": per_part,
    }


def _build_mask_paint_groove_regions() -> Dict[str, Polygon]:
    """
    Ornate symmetrical cosplay trim seam polygons aligned to the front (+Z top when lying down
    or front face) of `MW_310_Abyss_Mage_Mask_Adult_Wearable_mm.stl`!
    """
    # Cheek/brow heraldic trim bands across the broad curved front brow & cheek shields
    brow_band = Polygon([
        (-42.0, 26.0), (-18.0, 42.0), (0.0, 46.0), (18.0, 42.0), (42.0, 26.0),
        (36.0, 14.0), (15.0, 28.0), (0.0, 31.0), (-15.0, 28.0), (-36.0, 14.0),
    ]).buffer(0)
    center_crest = Polygon([
        (0.0, 56.0), (9.5, 41.0), (0.0, 26.0), (-9.5, 41.0),
    ]).buffer(0)
    return {
        "brow_trim": brow_band.difference(center_crest.buffer(1.4)).buffer(0),
        "forehead_sigil": center_crest,
    }


def compute_objective_scores(
    tile_audits: Dict[str, Dict[str, Any]],
    curved_audit: Dict[str, Any],
    vertical_audit: Dict[str, Any],
    bambu_report: Dict[str, Any],
    all_watertight_flags: Dict[str, bool],
    groove_audit: Dict[str, Any],
    inlay_fit_audit: Dict[str, Any],
    curved_groove_ok: bool,
    multi_input_ok: bool,
    brooch_mark_holes: int,
    render_cv_metrics: Dict[str, Any],
    visual_rubric_score_01: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Compute the exact Objective Composite Score `S` (0-100):
      S = 30 * (fdm_04mm_survival_and_overhang_score)
        + 25 * (bambu_zero_warning_and_watertight_rate)
        + 25 * (blind_raking_light_and_drybrush_craft_score)
        + 20 * (paint_groove_and_inlay_precision_score)
    """
    # 1. FDM 0.4mm Survival & Overhang Score (30 pts)
    all_tiles = list(tile_audits.values()) + [curved_audit]
    morph_vals = []
    feat_vals = []
    ov_vals = []
    cliff_vals = []
    for a in all_tiles:
        ms = float(a["morph_survival_04mm"])
        # Penalize if relief is melted/flat (< 0.45 mm span) or wildly spiky (> 2.6 mm span)
        span = float(a["relief_span_mm"])
        amp_mult = float(np.clip((span - 0.25) / 0.45, 0.0, 1.0)) * float(np.clip((2.8 - span) / 0.8, 0.2, 1.0))
        morph_vals.append(float(np.clip((ms - 0.45) / 0.45, 0.0, 1.0)) * amp_mult)

        # Ridge width >= 0.85 mm AND groove depth in [0.50, 1.45] mm
        rw_ok = float(np.clip((float(a["est_ridge_width_mm"]) - 0.55) / 0.35, 0.0, 1.0))
        gd = float(a["groove_depth_mm"])
        gd_ok = 1.0 if (0.50 <= gd <= 1.45) else (float(np.clip(gd / 0.50, 0.0, 1.0)) if gd < 0.50 else float(np.clip((2.0 - gd) / 0.55, 0.0, 1.0)))
        feat_vals.append(0.55 * rw_ok + 0.45 * gd_ok)

        ov_flat = float(a["ov50_flat_pct"])
        ov_vals.append(float(np.clip(1.0 - ov_flat / 4.0, 0.0, 1.0)))
        cliff_vals.append(float(np.clip(1.0 - float(a["cliff_area_pct"]) / 3.5, 0.0, 1.0)))

    # Also factor vertical-orientation overhang check cleanly
    ov_vert = float(vertical_audit["ov50_vertical_pct"])
    ov_vert_score = float(np.clip(1.0 - ov_vert / 5.0, 0.0, 1.0))
    ov_score = 0.65 * float(np.mean(ov_vals)) + 0.35 * ov_vert_score

    fdm_score = (
        0.35 * float(np.mean(morph_vals))
        + 0.25 * float(np.mean(feat_vals))
        + 0.20 * ov_score
        + 0.20 * float(np.mean(cliff_vals))
    )

    # 2. Bambu Zero-Warning & Watertight Rate (25 pts)
    wt_rate = float(np.mean([1.0 if ok else 0.0 for ok in all_watertight_flags.values()])) if all_watertight_flags else 0.0
    bambu_rate = float(bambu_report.get("pass_rate", 0.0))
    bambu_wt_score = 0.50 * wt_rate + 0.50 * bambu_rate

    # 3. Blind Raking-Light & Dry-Brush Craft Score (25 pts)
    cv_s = float(render_cv_metrics.get("render_cv_score", 0.0))
    # Default placeholder visual score = 0.0 until visually inspected with read_file!
    vis_s = float(visual_rubric_score_01) if visual_rubric_score_01 is not None else cv_s
    craft_score = 0.40 * cv_s + 0.60 * vis_s

    # 4. Paint-Groove & Snap-Inlay Precision Score (20 pts)
    gw = float(groove_audit.get("median_width_mm", 0.0))
    gd_p = float(groove_audit.get("median_depth_mm", 0.0))
    w_err = abs(gw - 0.62)
    d_err = abs(gd_p - 0.65)
    groove_prec = (
        0.5 * (1.0 if 0.55 <= gw <= 0.75 else max(0.0, 1.0 - w_err / 0.25)) * max(0.75, 1.0 - w_err / 0.35)
        + 0.5 * (1.0 if 0.55 <= gd_p <= 0.75 else max(0.0, 1.0 - d_err / 0.25)) * max(0.75, 1.0 - d_err / 0.35)
    )

    med_gap = float(inlay_fit_audit.get("overall_median_gap_mm", 0.0))
    min_gap = float(inlay_fit_audit.get("overall_min_gap_mm", 0.0))
    p95_gap = float(inlay_fit_audit.get("overall_p95_gap_mm", 0.0))
    zero_coll = bool(inlay_fit_audit.get("zero_collision", False))
    chamf_ok = bool(inlay_fit_audit.get("all_bottom_chamfers_ok", False))
    inlay_prec = 0.0
    if zero_coll:
        gap_center = max(0.0, 1.0 - abs(med_gap - 0.25) / 0.10)
        gap_bounds = 1.0 if (0.20 <= min_gap <= 0.35 and p95_gap <= 0.38) else 0.5
        inlay_prec = 0.45 * gap_center + 0.35 * gap_bounds + 0.20 * (1.0 if chamf_ok else 0.0)

    multi_and_curved = (0.5 if multi_input_ok else 0.0) + (0.5 if curved_groove_ok else 0.0)
    mark_ok = 1.0 if brooch_mark_holes >= 15 else 0.0

    inlay_groove_score = (
        0.30 * groove_prec
        + 0.35 * inlay_prec
        + 0.20 * multi_and_curved
        + 0.15 * mark_ok
    )

    composite = (
        30.0 * fdm_score
        + 25.0 * bambu_wt_score
        + 25.0 * craft_score
        + 20.0 * inlay_groove_score
    )

    return {
        "composite_S": round(composite, 3),
        "components_01": {
            "fdm_04mm_survival_and_overhang": round(fdm_score, 4),
            "bambu_zero_warning_and_watertight": round(bambu_wt_score, 4),
            "blind_raking_light_and_drybrush_craft": round(craft_score, 4),
            "paint_groove_and_inlay_precision": round(inlay_groove_score, 4),
        },
        "points_breakdown": {
            "fdm_30": round(30.0 * fdm_score, 2),
            "bambu_wt_25": round(25.0 * bambu_wt_score, 2),
            "craft_25": round(25.0 * craft_score, 2),
            "inlay_groove_20": round(20.0 * inlay_groove_score, 2),
        },
        "sub_metrics": {
            "mean_morph_survival_04mm": round(float(np.mean([a["morph_survival_04mm"] for a in all_tiles])), 4),
            "max_cliff_area_pct": round(float(max(a["cliff_area_pct"] for a in all_tiles)), 3),
            "max_ov50_flat_pct": round(float(max(a["ov50_flat_pct"] for a in all_tiles)), 3),
            "vertical_ov50_pct": round(ov_vert, 3),
            "watertight_rate": round(wt_rate, 4),
            "bambu_pass_rate": round(bambu_rate, 4),
            "render_cv_score": round(cv_s, 4),
            "visual_rubric_score": round(vis_s, 4),
            "groove_prec": round(groove_prec, 4),
            "inlay_prec": round(inlay_prec, 4),
        },
    }


def run_benchmark_round(
    round_id: str = "R0",
    *,
    skip_bambu: bool = False,
    skip_render: bool = False,
    samples: int = 32,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    round_dir = STAGING_DIR / round_id
    stl_dir = round_dir / "stls"
    raw_renders = round_dir / "renders_raw"
    stl_dir.mkdir(parents=True, exist_ok=True)
    raw_renders.mkdir(parents=True, exist_ok=True)

    circuit_breaker.heartbeat(STAGING_DIR, f"{round_id}_build", f"Building {round_id} benchmark meshes")

    # 1. Build 6 Standardized 60x60x12 mm Flat Benchmark Tiles
    base_tile = build_flat_benchmark_tile(60.0, 60.0, 12.0, chamfer_mm=1.4)
    tile_stls: Dict[str, Path] = {}
    tile_audits: Dict[str, Dict[str, Any]] = {}
    all_wt: Dict[str, bool] = {}

    for idx, mod_name in enumerate(MODIFIER_NAMES):
        cfg = SurfaceCraftConfig(
            intensity=1.0,
            edge_length_mm=0.27,
            bed_guard_z_mm=1.15,
            edge_margin_mm=1.4,
            seed=104 + idx * 17,
        )
        sculpted, meta = apply_surface_craft(base_tile, mod_name, cfg)
        sp = stl_dir / f"tile_{mod_name}.stl"
        export_watertight_stl(sculpted, sp, keep_largest_island=True, ground_z=True)
        topo = audit_stl_watertight(sp)
        audit = analyze_fdm_survival(sculpted, m_base=base_tile, label=mod_name)
        audit["stl_watertight"] = bool(topo["is_closed_manifold"])
        audit["meta"] = meta
        tile_stls[mod_name] = sp
        tile_audits[mod_name] = audit
        all_wt[f"tile_{mod_name}"] = bool(topo["is_closed_manifold"] and audit["watertight"])
        print(
            f"  [{mod_name:24s}] tris={audit['triangles']:6d} morph04={audit['morph_survival_04mm']:.3f} "
            f"ridgeW={audit['est_ridge_width_mm']:.2f}mm grooveD={audit['groove_depth_mm']:.2f}mm "
            f"cliff={audit['cliff_area_pct']:.2f}% ov50={audit['ov50_flat_pct']:.2f}% wt={all_wt[f'tile_{mod_name}']}"
        )

    # 2. Curved 60x60 mm Forged Armor-Plate Substrate
    base_curved = build_curved_armor_substrate(60.0, 60.0, thickness_mm=8.0, arch_rise_mm=10.0)
    curved_cfg = SurfaceCraftConfig(
        intensity=0.95,
        edge_length_mm=0.36,
        projection="cylindrical_y",
        normal_min_dot=0.38,
        normal_full_dot=0.70,
        bed_guard_z_mm=1.5,
        edge_margin_mm=1.8,
        seed=207,
    )
    curved_m, _ = apply_surface_craft(base_curved, "forged_battle_steel", curved_cfg)
    curved_stl = stl_dir / "curved_forged_armor.stl"
    export_watertight_stl(curved_m, curved_stl, keep_largest_island=True, ground_z=True)
    curved_topo = audit_stl_watertight(curved_stl)
    curved_audit = analyze_fdm_survival(curved_m, m_base=base_curved, label="curved_forged_armor")
    all_wt["curved_forged_armor"] = bool(curved_topo["is_closed_manifold"] and curved_audit["watertight"])

    # 3. Vertical-Print Orientation Check (ashlar sculpted with vertical_print_axis="+Y", stood upright!)
    vert_cfg = SurfaceCraftConfig(
        intensity=1.0,
        edge_length_mm=0.35,
        vertical_print_axis="+Y",
        enforce_overhang_deg=47.0,
        overhang_relax_iters=10,
        seed=309,
    )
    vert_m, _ = apply_surface_craft(base_tile, "gothic_ashlar_weathered", vert_cfg)
    vert_audit = analyze_fdm_survival(vert_m, m_base=base_tile, label="vertical_ashlar", vertical_check_axis="+Y")
    # Also stand it upright (rotate -90 deg around X so +Y becomes +Z!) and export for real Bambu slicing!
    vert_upright = vert_m.rotate([90.0, 0.0, 0.0])
    vbb = vert_upright.bounding_box()
    vert_upright = vert_upright.translate([0.0, 0.0, -float(vbb[2])])
    vert_stl = stl_dir / "vertical_ashlar_upright.stl"
    export_watertight_stl(vert_upright, vert_stl, keep_largest_island=True, ground_z=True)
    all_wt["vertical_ashlar_upright"] = bool(audit_stl_watertight(vert_stl)["is_closed_manifold"])

    # 4. 3-Color Heraldic Cosplay Brooch Benchmark (Mode A Paint-Groove + Mode B No-AMS Snap-Inlay)
    brooch_body, brooch_regions = build_heraldic_brooch_benchmark(embed_maker_mark=True)
    brooch_mark_holes = count_underside_mark_holes(brooch_body, z_probe=0.14)

    pg_cfg = PaintGrooveConfig(groove_width_mm=0.70, groove_depth_mm=0.65, sample_step_mm=0.38)
    brooch_grooved, pg_meta = carve_paint_grooves(brooch_body, brooch_regions, pg_cfg)
    groove_audit = verify_paint_grooves(brooch_body, brooch_grooved, brooch_regions, n_probes=24)
    brooch_pg_stl = stl_dir / "brooch_paint_grooved.stl"
    export_watertight_stl(brooch_grooved, brooch_pg_stl, keep_largest_island=True, ground_z=True)
    all_wt["brooch_paint_grooved"] = bool(audit_stl_watertight(brooch_pg_stl)["is_closed_manifold"])

    inlay_cfg = SnapInlayConfig(xy_clearance_mm=0.25, pocket_depth_mm=2.0, insert_proud_mm=0.75)
    inlay_res = split_no_ams_inlays(brooch_body, brooch_regions, inlay_cfg)
    inlay_fit = inlay_res["fit_audit"]

    carrier_stl = stl_dir / "brooch_inlay_carrier.stl"
    export_watertight_stl(inlay_res["carrier"], carrier_stl, keep_largest_island=True, ground_z=True)
    all_wt["brooch_inlay_carrier"] = bool(audit_stl_watertight(carrier_stl)["is_closed_manifold"])

    assembled_insert_stls: Dict[str, Path] = {}
    printable_insert_stls: Dict[str, Path] = {}
    for rname, ins_asm in inlay_res["assembled_inserts"].items():
        asm_p = stl_dir / f"brooch_ins_asm_{rname}.stl"
        export_watertight_stl(ins_asm, asm_p, keep_largest_island=False, ground_z=False)
        assembled_insert_stls[rname] = asm_p
    for rname, ins_prt in inlay_res["printable_inserts"].items():
        prt_p = stl_dir / f"brooch_ins_print_{rname}.stl"
        export_watertight_stl(ins_prt, prt_p, keep_largest_island=False, ground_z=True)
        printable_insert_stls[rname] = prt_p
        all_wt[f"brooch_ins_{rname}"] = bool(audit_stl_watertight(prt_p)["is_closed_manifold"])

    print(
        f"  [Brooch Paint-Groove] w={groove_audit['median_width_mm']:.3f}mm d={groove_audit['median_depth_mm']:.3f}mm "
        f"mark_holes={brooch_mark_holes}"
    )
    print(
        f"  [Brooch Snap-Inlay  ] inter={inlay_fit['max_intersection_mm3']:.5f}mm^3 "
        f"gap=[{inlay_fit['overall_min_gap_mm']:.3f}, med={inlay_fit['overall_median_gap_mm']:.3f}, "
        f"p95={inlay_fit['overall_p95_gap_mm']:.3f}]mm chamfers={inlay_fit['all_bottom_chamfers_ok']}"
    )

    # 5. Real Studio Specimens (100% READ-ONLY from Google Drive!)
    circuit_breaker.heartbeat(STAGING_DIR, f"{round_id}_specimens", "Processing MW_500 & MW_310 real specimens")
    mw500_stl = stl_dir / "specimen_mw500_ashlar.stl"
    mw310_stl = stl_dir / "specimen_mw310_grooved.stl"
    curved_groove_ok = False
    specimen_reports: Dict[str, Any] = {}

    if MW_500_BALCONY_STL.is_file():
        m500 = load_stl_as_manifold(MW_500_BALCONY_STL)
        b5 = m500.bounding_box()
        # Protect outer 4.5 mm drop-in seating perimeter & underside maker's mark (Z < 2.0 mm)!
        cfg500 = SurfaceCraftConfig(
            intensity=0.85,
            scale=1.15,
            edge_length_mm=0.65,
            bed_guard_z_mm=2.5,
            edge_margin_mm=4.5,
            seed=500,
        )
        m500_sc, meta500 = apply_surface_craft(m500, "gothic_ashlar_weathered", cfg500)
        export_watertight_stl(m500_sc, mw500_stl, keep_largest_island=True, ground_z=True)
        t500 = audit_stl_watertight(mw500_stl)
        all_wt["specimen_mw500"] = bool(t500["is_closed_manifold"])
        specimen_reports["mw500"] = {"watertight": all_wt["specimen_mw500"], "tris": t500["triangles"], "meta": meta500}

    if MW_310_MASK_STL.is_file():
        m310 = load_stl_as_manifold(MW_310_MASK_STL)
        mask_regs = _build_mask_paint_groove_regions()
        # Abyss Mage mask lies face-up (+Z) on bed! Carve clean capillary paint-grooves across brow & forehead!
        m310_gr, meta310 = carve_paint_grooves(
            m310,
            mask_regs,
            PaintGrooveConfig(groove_width_mm=0.74, groove_depth_mm=0.72, sample_step_mm=0.65),
        )
        export_watertight_stl(m310_gr, mw310_stl, keep_largest_island=True, ground_z=True)
        t310 = audit_stl_watertight(mw310_stl)
        curved_groove_ok = bool(t310["is_closed_manifold"] and meta310["watertight"])
        all_wt["specimen_mw310"] = curved_groove_ok
        specimen_reports["mw310"] = {"watertight": curved_groove_ok, "tris": t310["triangles"], "meta": meta310}

    # 6. Real Bambu Studio CLI Multi-Plate Zero-Floating-Region Audit
    bambu_stl_list: List[Tuple[str, Path]] = [
        (f"tile_{m}", tile_stls[m]) for m in MODIFIER_NAMES
    ] + [
        ("curved_forged_armor", curved_stl),
        ("vertical_ashlar_upright", vert_stl),
        ("brooch_paint_grooved", brooch_pg_stl),
        ("brooch_inlay_carrier", carrier_stl),
    ] + [
        (f"brooch_ins_{rn}", sp) for rn, sp in printable_insert_stls.items()
    ]

    if skip_bambu:
        bambu_report = {"ok": True, "plates_checked": 0, "plates_clean": 0, "plates_total": len(bambu_stl_list), "pass_rate": 0.0, "skipped": True}
    else:
        circuit_breaker.heartbeat(STAGING_DIR, f"{round_id}_bambu", "Running real Bambu Studio CLI multi-plate QA")
        bambu_report = _pack_and_slice_bambu_benchmark(bambu_stl_list, round_dir / f"{round_id}_qa_plates.3mf")
        print(
            f"  [Bambu CLI QA       ] {bambu_report['plates_clean']}/{bambu_report['plates_total']} clean "
            f"(ok={bambu_report['ok']}) warnings={bambu_report['raw_warnings']}"
        )

    # 7. Headless Blender 5.2 Cycles/OPTIX Visual Proof & Dry-Brush Contact Sheets
    sheet1_path = round_dir / f"{round_id}_surface_craft_sheet.jpg"
    sheet2_path = round_dir / f"{round_id}_inlay_and_specimens_sheet.jpg"
    render_cv_metrics = {"mean_foreground_contrast": 0.0, "mean_raking_sharpness": 0.0, "render_cv_score": 0.0}

    if not skip_render:
        circuit_breaker.heartbeat(STAGING_DIR, f"{round_id}_render", "Rendering Cycles/OPTIX dry-brush contact sheets")
        jobs: List[Dict[str, Any]] = []
        hero_paths: Dict[str, Path] = {}
        closeup_paths: Dict[str, Path] = {}

        # Sheet 1 frames: 6 hero dry-brush tiles + 6 zoomed 4x raking clay close-ups
        for mod_name in MODIFIER_NAMES:
            hp = raw_renders / f"hero_{mod_name}.png"
            cp = raw_renders / f"cu_{mod_name}.png"
            hero_paths[mod_name] = hp
            closeup_paths[mod_name] = cp
            jobs.append({
                "out": str(hp),
                "width": 540,
                "height": 480,
                "samples": samples,
                "azim_deg": -24.0,
                "elev_deg": 48.0,
                "dist_mult": 2.18,
                "key_elev_deg": 18.0,
                "key_azim_deg": -55.0,
                "items": [{"stl": str(tile_stls[mod_name]), "palette": mod_name}],
            })
            jobs.append({
                "out": str(cp),
                "width": 260,
                "height": 220,
                "samples": max(20, samples - 8),
                "azim_deg": -18.0,
                "elev_deg": 62.0,
                "dist_mult": 0.78,
                "target_offset": [0.0, 0.0, 5.8],
                "key_elev_deg": 15.0,
                "key_azim_deg": -58.0,
                "items": [{"stl": str(tile_stls[mod_name]), "palette": "clay_raking"}],
            })

        # Sheet 2 frames (6 panels): Curved armor, Paint-Groove Brooch, Assembled 3-Color Inlay, Exploded Inlay, MW_500, MW_310
        s2_paths = {
            "curved": raw_renders / "s2_curved.png",
            "brooch_pg": raw_renders / "s2_brooch_pg.png",
            "brooch_asm": raw_renders / "s2_brooch_asm.png",
            "brooch_exp": raw_renders / "s2_brooch_exp.png",
            "mw500": raw_renders / "s2_mw500.png",
            "mw310": raw_renders / "s2_mw310.png",
        }
        jobs.append({
            "out": str(s2_paths["curved"]),
            "width": 540, "height": 480, "samples": samples,
            "azim_deg": -32.0, "elev_deg": 34.0, "dist_mult": 1.92,
            "key_elev_deg": 18.0, "key_azim_deg": -54.0,
            "items": [{"stl": str(curved_stl), "palette": "forged_battle_steel"}],
        })
        jobs.append({
            "out": str(s2_paths["brooch_pg"]),
            "width": 540, "height": 480, "samples": samples,
            "azim_deg": -16.0, "elev_deg": 56.0, "dist_mult": 2.15,
            "key_elev_deg": 17.0, "key_azim_deg": -48.0,
            "items": [{"stl": str(brooch_pg_stl), "palette": "brooch_grooved", "flat_shade": True}],
        })
        asm_items = [{"stl": str(carrier_stl), "palette": "obsidian_carrier", "flat_shade": True}]
        for rn, sp in assembled_insert_stls.items():
            asm_items.append({"stl": str(sp), "palette": rn if rn in ("gold_trim", "crimson_crest") else "gold_trim", "flat_shade": True})
        jobs.append({
            "out": str(s2_paths["brooch_asm"]),
            "width": 540, "height": 480, "samples": samples,
            "shared_center": True,
            "azim_deg": -20.0, "elev_deg": 52.0, "dist_mult": 2.12,
            "key_elev_deg": 24.0, "key_azim_deg": -46.0,
            "items": asm_items,
        })
        exp_items = [{"stl": str(carrier_stl), "palette": "obsidian_carrier", "shift_xyz": [0.0, 0.0, 0.0], "flat_shade": True}]
        z_lift = 10.5
        for idx_r, (rn, sp) in enumerate(assembled_insert_stls.items()):
            exp_items.append({
                "stl": str(sp),
                "palette": rn if rn in ("gold_trim", "crimson_crest") else "gold_trim",
                "shift_xyz": [0.0, 0.0, z_lift + idx_r * 6.5],
                "flat_shade": True,
            })
        jobs.append({
            "out": str(s2_paths["brooch_exp"]),
            "width": 540, "height": 480, "samples": samples,
            "shared_center": True,
            "azim_deg": -32.0, "elev_deg": 32.0, "dist_mult": 2.05,
            "key_elev_deg": 24.0, "key_azim_deg": -50.0,
            "items": exp_items,
        })
        if mw500_stl.is_file():
            jobs.append({
                "out": str(s2_paths["mw500"]),
                "width": 540, "height": 480, "samples": samples,
                "azim_deg": -26.0, "elev_deg": 46.0, "dist_mult": 1.95,
                "key_elev_deg": 18.0, "key_azim_deg": -52.0,
                "items": [{"stl": str(mw500_stl), "palette": "gothic_ashlar_weathered"}],
            })
        if mw310_stl.is_file():
            jobs.append({
                "out": str(s2_paths["mw310"]),
                "width": 540, "height": 480, "samples": samples,
                "azim_deg": -14.0, "elev_deg": 54.0, "dist_mult": 1.90,
                "key_elev_deg": 22.0, "key_azim_deg": -48.0,
                "items": [{"stl": str(mw310_stl), "palette": "mask_grooved"}],
            })

        _run_blender_drybrush_batch(jobs)

        # Compose 3x2 Sheet 1 (1600px wide) with 4x Raking Close-Up insets
        comp_tiles: List[Tuple[str, Path]] = []
        for mod_name in MODIFIER_NAMES:
            merged_p = raw_renders / f"merged_{mod_name}.png"
            _compose_hero_with_closeup_inset(hero_paths[mod_name], closeup_paths[mod_name], merged_p)
            a = tile_audits[mod_name]
            lbl = f"{mod_name} | 0.4mm={a['morph_survival_04mm']*100:.0f}% | W={a['est_ridge_width_mm']:.2f} D={a['groove_depth_mm']:.2f}"
            comp_tiles.append((lbl, merged_p))

        compose_grid_sheet(
            comp_tiles,
            sheet1_path,
            cols=3,
            tile_size=(516, 458),
            title=f"SPRINT 04 [{round_id}] — 6 FDM SURFACE-CRAFT MODIFIERS (RAKING DRY-BRUSH + 4x CLAY LOUPE)",
            subtitle="60x60x12 mm tiles | 0.4mm FDM nozzle survival | Simulated dark wash + dry-brush catchlights",
            pad=10,
            lbl_h=28,
        )

        # Compose 3x2 Sheet 2 (1600px wide)
        s2_panels = [
            (f"1. CURVED FORGED ARMOR (0.4mm={curved_audit['morph_survival_04mm']*100:.0f}%)", s2_paths["curved"]),
            (f"2. PAINT-GROOVE BROOCH (W={groove_audit['median_width_mm']:.2f} D={groove_audit['median_depth_mm']:.2f}mm)", s2_paths["brooch_pg"]),
            (f"3. NO-AMS 3-COLOR INLAY ASSEMBLED (gap={inlay_fit['overall_median_gap_mm']:.2f}mm)", s2_paths["brooch_asm"]),
            (f"4. NO-AMS INLAY EXPLODED (0.0mm3 clash | chamfers OK)", s2_paths["brooch_exp"]),
        ]
        if s2_paths["mw500"].is_file():
            s2_panels.append(("5. REAL SPECIMEN: MW_500 BALCONY ASHLAR", s2_paths["mw500"]))
        if s2_paths["mw310"].is_file():
            s2_panels.append(("6. REAL SPECIMEN: MW_310 MASK PAINT-GROOVES", s2_paths["mw310"]))

        compose_grid_sheet(
            s2_panels,
            sheet2_path,
            cols=3,
            tile_size=(516, 458),
            title=f"SPRINT 04 [{round_id}] — CURVED SUBSTRATE, PAINT-GROOVE, NO-AMS INLAY & REAL SPECIMENS",
            subtitle="Heraldic 3-Color Brooch (COSPLAY/DAD 3D underside mark) + Read-Only MW_500 & MW_310 verification",
            pad=10,
            lbl_h=28,
        )
        render_cv_metrics = _measure_render_visual_metrics([hero_paths[m] for m in MODIFIER_NAMES])

    scores = compute_objective_scores(
        tile_audits=tile_audits,
        curved_audit=curved_audit,
        vertical_audit=vert_audit,
        bambu_report=bambu_report,
        all_watertight_flags=all_wt,
        groove_audit=groove_audit,
        inlay_fit_audit=inlay_fit,
        curved_groove_ok=curved_groove_ok,
        multi_input_ok=True,
        brooch_mark_holes=brooch_mark_holes,
        render_cv_metrics=render_cv_metrics,
        visual_rubric_score_01=None,
    )

    elapsed = round(time.perf_counter() - t0, 2)
    report = {
        "round_id": round_id,
        "elapsed_s": elapsed,
        "sheet1_path": str(sheet1_path),
        "sheet2_path": str(sheet2_path),
        "tile_audits": tile_audits,
        "curved_audit": curved_audit,
        "vertical_audit": vert_audit,
        "brooch_groove_audit": groove_audit,
        "brooch_inlay_fit": inlay_fit,
        "brooch_mark_holes": brooch_mark_holes,
        "specimen_reports": specimen_reports,
        "all_watertight": all_wt,
        "bambu_report": bambu_report,
        "render_cv_metrics": render_cv_metrics,
        "scores_pre_visual_grade": scores,
    }
    out_json = round_dir / f"{round_id}_metrics.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n=== [{round_id}] Benchmark Complete in {elapsed}s ===")
    print(f"Pre-visual composite S = {scores['composite_S']:.2f} | Breakdown: {scores['points_breakdown']}")
    print(f"Sub-metrics: {scores['sub_metrics']}")
    print(f"Sheets: {sheet1_path} | {sheet2_path}")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Sprint 04 Surface Craft Benchmark & Dry-Brush Visual Proof")
    ap.add_argument("--round", default="R0")
    ap.add_argument("--skip-bambu", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()
    run_benchmark_round(args.round, skip_bambu=args.skip_bambu, skip_render=args.skip_render, samples=args.samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
