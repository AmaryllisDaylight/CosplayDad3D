#!/usr/bin/env python3
"""
FoldForge v3 HQ — Bambu Studio Slicer-Truth Flat-Shaded Renderer + Overhang/Bridge Heatmap
==========================================================================================
Renders a ruthless 2x2 Slicer-Truth Inspection Sheet (`*_slicer_truth_2x2.jpg`) in Headless Blender
with **FLAT-SHADED HARD SPECULAR CAD LIGHTING** (matching Bambu Studio's matte-grey viewport so
8-bit waffle bricks, pixelated low-poly craters, and Minecraft stair-steps are IMPOSSIBLE to hide!):

  - Panel 1 (Top-Left):     Full 3/4 Hero in Flat-Shaded Bambu-Studio Slicer View
  - Panel 2 (Top-Right):    3.0x EXTREME MACRO Close-Up on Masonry Bricks, Damage & Broken Skyline
  - Panel 3 (Bottom-Left):  OVERHANG / BRIDGE HEATMAP (Highlights > 50 deg overhangs & flat bridges in RED!)
  - Panel 4 (Bottom-Right): FULL FLAT-PACK TRAVEL LAYOUT (Shows EVERY component packed side-by-side so
                            any bulky non-folding insert is immediately exposed!)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

_BLENDER_SCRIPT = r'''
import bpy, bmesh, json, math, sys
from mathutils import Vector, Euler

argv = sys.argv
cfg = json.loads(open(argv[argv.index("--") + 1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("CUDA", "OPTIX"))
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = int(cfg.get("samples", 24))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg.get("res", 1024))
scene.render.resolution_y = int(cfg.get("res", 1024))
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

# Neutral light-grey Bambu Studio viewport background!
world = bpy.data.worlds.new("SlicerWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.74, 0.75, 0.77, 1.0)
bg.inputs[1].default_value = 0.42

def make_slicer_mat():
    mat = bpy.data.materials.new("BambuSlicerGrey")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    # Classic Bambu Studio dark-cool PLA grey with crisp specular facets!
    bsdf.inputs["Base Color"].default_value = (0.28, 0.295, 0.32, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    return mat

def make_overhang_mat():
    # Uses Geometry.Normal Z to paint downward faces (>50 deg overhang, nz < -0.643) SCREAMING RED
    # and flat bridges (nz < -0.85) NEON MAGENTA/RED so zero unsupported lintels can ever hide!
    mat = bpy.data.materials.new("OverhangHeatmap")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.42
    geom = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    # Also mask out Z <= 0.8 mm build-plate contact!
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    gt_z = nodes.new("ShaderNodeMath")
    gt_z.operation = "GREATER_THAN"
    gt_z.inputs[1].default_value = 0.85
    lt_nz = nodes.new("ShaderNodeMath")
    lt_nz.operation = "LESS_THAN"
    lt_nz.inputs[1].default_value = -0.643  # > 50 deg overhang!
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.32, 0.34, 0.37, 1.0)   # Safe faces: cool grey
    mix.inputs[7].default_value = (0.98, 0.06, 0.05, 1.0)   # Overhang > 50 deg: SCREAMING RED!
    links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    links.new(sep_p.outputs["Z"], gt_z.inputs[0])
    links.new(sep.outputs["Z"], lt_nz.inputs[0])
    links.new(gt_z.outputs["Value"], mul.inputs[0])
    links.new(lt_nz.outputs["Value"], mul.inputs[1])
    links.new(mul.outputs["Value"], mix.inputs["Factor"])
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat

slicer_mat = make_slicer_mat()
overhang_mat = make_overhang_mat()

# Harsh directional CAD key + cool fill (exposes EVERY facet, brick, & crater edge!)
def add_sun(name, energy, rot_deg, angle_deg=3.0):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)
    return lo

add_sun("KeySun", 3.4, (44.0, 12.0, -34.0), angle_deg=2.2)
add_sun("RimSun", 1.1, (28.0, -18.0, 145.0), angle_deg=8.0)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 52.0
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim_cam(target, az_deg, el_deg, dist, lens=52.0):
    cam_d.lens = lens
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cx = target[0] + dist * math.cos(el) * math.sin(az)
    cy = target[1] - dist * math.cos(el) * math.cos(az)
    cz = target[2] + dist * math.sin(el)
    cam_o.location = Vector((cx, cy, cz))
    direction = Vector(target) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def import_flat_stl(path, mat):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    # STRICT FLAT SHADING — ZERO SMOOTH NORMALS! Exact Bambu Studio viewport truth!
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Bounds
    pts = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return obj, bmin, bmax

# Add subtle Bambu-style grid floor plane
bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("BedFloor")
fmat.use_nodes = True
fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(fmat)

# 1. Deployed Hero (Flat-Shaded Bambu Slicer View) + 3.0x Extreme Macro + Overhang Heatmap
obj, bmin, bmax = import_flat_stl(cfg["deployed_stl"], slicer_mat)
center = 0.5 * (bmin + bmax)
span = (bmax - bmin).length
az = float(cfg.get("hero_azim_deg", 36.0))

# Shot 1: Hero 3/4 Flat-Shaded Slicer View
aim_cam((center.x, center.y, center.z * 0.96), az, 24.0, span * 1.48, lens=52.0)
scene.render.filepath = cfg["out_hero"]
bpy.ops.render.render(write_still=True)

# Shot 2: 3.0x EXTREME MACRO on Front Masonry, Damage & Broken Skyline
macro_t = cfg.get("macro_target")
if macro_t:
    mt = Vector(macro_t)
else:
    mt = Vector((center.x, bmin.y + 0.18 * (bmax.y - bmin.y), bmin.z + 0.56 * (bmax.z - bmin.z)))
aim_cam((mt.x, mt.y, mt.z), float(cfg.get("macro_azim_deg", 16.0)), 14.0, span * 0.58, lens=72.0)
scene.render.filepath = cfg["out_macro"]
bpy.ops.render.render(write_still=True)

# Shot 3: Overhang / Bridge Heatmap (Slightly low angle looking slightly UP into arches/gates to expose EVERY red bridge!)
obj.data.materials.clear()
obj.data.materials.append(overhang_mat)
aim_cam((center.x, center.y, center.z * 0.82), float(cfg.get("heatmap_azim_deg", 18.0)), -4.0, span * 1.38, lens=48.0)
scene.render.filepath = cfg["out_heatmap"]
bpy.ops.render.render(write_still=True)

bpy.data.objects.remove(obj, do_unlink=True)

# Shot 4: Full Flat-Pack Travel Proof (shows ALL folded & loose components side-by-side!)
obj_f, fmin, fmax = import_flat_stl(cfg["flatpack_stl"], slicer_mat)
fc = 0.5 * (fmin + fmax)
fspan = (fmax - fmin).length
aim_cam((fc.x, fc.y, fc.z * 0.95), 34.0, 28.0, fspan * 1.46, lens=52.0)
scene.render.filepath = cfg["out_flatpack"]
bpy.ops.render.render(write_still=True)
'''


def render_slicer_truth_sheet(
    *,
    kit_id: str,
    title: str,
    cycle_id: str,
    deployed_stl: Path,
    flatpack_stl: Path,
    out_dir: Path,
    hero_azim_deg: float = 36.0,
    macro_azim_deg: float = 16.0,
    heatmap_azim_deg: float = 18.0,
    macro_target: Optional[Tuple[float, float, float]] = None,
    qa_banner: str = "",
    samples: int = 24,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p_hero = out_dir / "st_01_slicer_hero.png"
    p_macro = out_dir / "st_02_slicer_macro_3x.png"
    p_heat = out_dir / "st_03_overhang_heatmap.png"
    p_flat = out_dir / "st_04_flatpack_all.png"

    cfg = {
        "deployed_stl": str(deployed_stl),
        "flatpack_stl": str(flatpack_stl),
        "out_hero": str(p_hero),
        "out_macro": str(p_macro),
        "out_heatmap": str(p_heat),
        "out_flatpack": str(p_flat),
        "hero_azim_deg": hero_azim_deg,
        "macro_azim_deg": macro_azim_deg,
        "heatmap_azim_deg": heatmap_azim_deg,
        "macro_target": list(macro_target) if macro_target else None,
        "samples": samples,
        "res": 960,
    }

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "slicer_truth.py"
        cf_p = Path(td) / "cfg.json"
        sc_p.write_text(_BLENDER_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps(cfg), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True, text=True, timeout=240,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"Slicer-Truth render failed:\n{cp.stderr[-1200:]}")

    # Compose crisp 2x2 Slicer-Truth Sheet (1960 x 2050)
    panels = [
        ("1. FLAT-SHADED BAMBU SLICER VIEW (NO SMOOTH SHADING)", p_hero),
        ("2. 3.0x EXTREME MACRO — BRICKS, DAMAGE & SKYLINE", p_macro),
        ("3. OVERHANG & BRIDGE HEATMAP (RED = >50 DEG / UNSUPPORTED!)", p_heat),
        ("4. COMPLETE FLAT-PACK TRAVEL LAYOUT (ALL PARTS)", p_flat),
    ]
    pw, ph = 960, 960
    pad, hdr, bar = 16, 62, 34
    W = pad * 3 + pw * 2
    H = hdr + pad * 3 + (ph + bar) * 2
    canvas = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    try:
        f_hdr = ImageFont.truetype("consolab.ttf", 24)
        f_bar = ImageFont.truetype("consolab.ttf", 17)
    except Exception:
        f_hdr = f_bar = ImageFont.load_default()

    draw.text((pad, 16), f"{kit_id} {title} ({cycle_id.upper()}) — BAMBU SLICER-TRUTH AUDIT  |  {qa_banner}", fill=(250, 225, 145), font=f_hdr)
    for idx, (lbl, ip) in enumerate(panels):
        col, row = idx % 2, idx // 2
        x0 = pad + col * (pw + pad)
        y0 = hdr + pad + row * (ph + bar + pad)
        draw.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
        draw.text((x0 + 10, y0 + 7), lbl, fill=(235, 240, 250), font=f_bar)
        im = Image.open(ip).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0, y0 + bar))

    out_sheet = out_dir / f"{kit_id}_{cycle_id}_slicer_truth_2x2.jpg"
    canvas.save(out_sheet, "JPEG", quality=93)
    return out_sheet
