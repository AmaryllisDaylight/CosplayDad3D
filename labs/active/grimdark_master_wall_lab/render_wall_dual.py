#!/usr/bin/env python3
"""
Master Gothic Wall Lab — Dual-View Flat-Shaded Bambu Slicer Renderer (`render_wall_dual.py`)
=============================================================================================
Produces TWO dedicated, full-resolution flat-shaded inspection sheets for EVERY wall iteration
(matching Bambu Studio's matte-grey specular viewport with ZERO smooth-normal hiding!):

  1. `<prefix>_01_OVERALL.jpg` (1920 x 1020):
       - Left:  Hero 3/4 Flat-Shaded Slicer View (overall silhouette, architectural proportion & depth)
       - Right: Front Ortho + Overhang Heatmap (RED = > 50 deg overhang / unsupported bridge!)
  2. `<prefix>_02_ZOOMED_MACRO.jpg` (1960 x 2040 — 2x2 Extreme 3.5x-4.5x Macro Quad!):
       - Q1: Bottom Plinth, Foundation Stones & Corner Quoins
       - Q2: Ground-Floor Lancet Arch Voussoirs, Drip Hood & Window Jambs
       - Q3: Mid-Wall Brick/Ashlar Texture, Exposed Brick & Battle Damage
       - Q4: Top Cornice, Corbel Frieze, Rose Window & Ruined Stone Crest

Also supports rendering competitor STLs (`render_competitor_stl`) under the EXACT SAME lighting & shader!
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

_BLENDER_DUAL_SCRIPT = r'''
import bpy, json, math, sys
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

scene.cycles.samples = int(cfg.get("samples", 28))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg.get("res", 960))
scene.render.resolution_y = int(cfg.get("res", 960))
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("SlicerWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.72, 0.74, 0.76, 1.0)
bg.inputs[1].default_value = 0.40

def make_slicer_mat():
    mat = bpy.data.materials.new("BambuSlicerGrey")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.29, 0.305, 0.33, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.60
    return mat

def make_overhang_mat():
    mat = bpy.data.materials.new("OverhangHeatmap")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.42
    geom = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    gt_z = nodes.new("ShaderNodeMath"); gt_z.operation = "GREATER_THAN"; gt_z.inputs[1].default_value = 0.85
    lt_nz = nodes.new("ShaderNodeMath"); lt_nz.operation = "LESS_THAN"; lt_nz.inputs[1].default_value = -0.643
    mul = nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.31, 0.33, 0.36, 1.0)
    mix.inputs[7].default_value = (0.98, 0.06, 0.05, 1.0)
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

def add_sun(name, energy, rot_deg, angle_deg=2.4):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)

# Raking directional CAD lighting (exposes EVERY brick bevel, chisel facet & mortar groove!)
add_sun("KeySun", 3.5, (42.0, 14.0, -36.0), angle_deg=2.0)
add_sun("FillSun", 1.1, (26.0, -16.0, 142.0), angle_deg=8.0)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 55.0
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim_cam(target, az_deg, el_deg, dist, lens=55.0):
    cam_d.lens = lens
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cx = target[0] + dist * math.cos(el) * math.sin(az)
    cy = target[1] - dist * math.cos(el) * math.cos(az)
    cz = target[2] + dist * math.sin(el)
    cam_o.location = Vector((cx, cy, cz))
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(fmat)

bpy.ops.wm.stl_import(filepath=cfg["stl"])
obj = bpy.context.active_object
if cfg.get("rot_z_deg", 0.0):
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(float(cfg["rot_z_deg"]))), "XYZ")
    bpy.context.view_layer.update()

# STRICT FLAT SHADING — ZERO SMOOTH NORMALS! Exact Bambu Studio truth!
for p in obj.data.polygons:
    p.use_smooth = False
obj.data.materials.clear()
obj.data.materials.append(slicer_mat)

pts = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
center = 0.5 * (bmin + bmax)
dx, dy, dz = bmax.x - bmin.x, bmax.y - bmin.y, bmax.z - bmin.z
span = max(dx, dz)

# Front face faces -Y (default); if cfg["front_is_pos_y"] flip azimuth 180
az_base = 180.0 if cfg.get("front_is_pos_y", False) else 0.0
y_front = bmax.y if cfg.get("front_is_pos_y", False) else bmin.y

# 1. Overall 3/4 Hero
aim_cam((center.x, center.y, center.z), az_base + 24.0, 14.0, span * 1.65, lens=52.0)
scene.render.filepath = cfg["out_overall_34"]
bpy.ops.render.render(write_still=True)

# 2. Overall Front + Overhang Heatmap (slight low upward tilt -3 deg to catch ANY hidden overhangs!)
obj.data.materials.clear()
obj.data.materials.append(overhang_mat)
aim_cam((center.x, center.y, center.z * 0.96), az_base + 4.0, -3.0, span * 1.62, lens=52.0)
scene.render.filepath = cfg["out_overall_heat"]
bpy.ops.render.render(write_still=True)

# Switch back to flat slicer grey for 4x EXTREME MACROS
obj.data.materials.clear()
obj.data.materials.append(slicer_mat)

macros = cfg.get("macros") or [
    # Default 4 architectural zone macros (normalized fractions of X, Z)
    {"fx": 0.22, "fz": 0.16, "az": 14.0, "el": 10.0, "dist_scale": 0.44},  # Q1: Plinth & Quoins
    {"fx": 0.50, "fz": 0.36, "az": 10.0, "el": 8.0,  "dist_scale": 0.46},  # Q2: Center Arch & Voussoirs
    {"fx": 0.78, "fz": 0.36, "az": -14.0,"el": 10.0, "dist_scale": 0.42},  # Q3: Field Masonry & Battle Damage
    {"fx": 0.54, "fz": 0.76, "az": 12.0, "el": 10.0, "dist_scale": 0.46},  # Q4: Cornice, Rose & Ruined Crest
]
for idx, mc in enumerate(macros):
    tx = bmin.x + dx * float(mc["fx"])
    tz = bmin.z + dz * float(mc["fz"])
    aim_cam((tx, y_front, tz), az_base + float(mc["az"]), float(mc["el"]), span * float(mc["dist_scale"]), lens=78.0)
    scene.render.filepath = cfg["out_macros"][idx]
    bpy.ops.render.render(write_still=True)
'''


def render_wall_dual_sheets(
    *,
    stl_path: Path,
    out_dir: Path,
    prefix: str,
    title: str,
    banner: str = "",
    front_is_pos_y: bool = False,
    rot_z_deg: float = 0.0,
    samples: int = 28,
    macros: Optional[Sequence[dict]] = None,
) -> Tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    p_34 = out_dir / f"{prefix}_raw_overall_34.png"
    p_ht = out_dir / f"{prefix}_raw_overall_heat.png"
    p_ms = [out_dir / f"{prefix}_raw_macro_{i+1}.png" for i in range(4)]

    cfg = {
        "stl": str(stl_path),
        "out_overall_34": str(p_34),
        "out_overall_heat": str(p_ht),
        "out_macros": [str(p) for p in p_ms],
        "front_is_pos_y": front_is_pos_y,
        "rot_z_deg": rot_z_deg,
        "samples": samples,
        "res": 960,
        "macros": list(macros) if macros else None,
    }

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "dual.py"
        cf_p = Path(td) / "cfg.json"
        sc_p.write_text(_BLENDER_DUAL_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps(cfg), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True, text=True, timeout=300,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"Dual render failed:\n{cp.stderr[-1200:]}")

    try:
        f_hdr = ImageFont.truetype("consolab.ttf", 24)
        f_bar = ImageFont.truetype("consolab.ttf", 17)
    except Exception:
        f_hdr = f_bar = ImageFont.load_default()

    # Sheet 1: OVERALL (1968 x 1068)
    pw, ph, pad, hdr, bar = 960, 960, 16, 58, 34
    c1 = Image.new("RGB", (pad * 3 + pw * 2, hdr + bar + ph + pad * 2), (18, 20, 26))
    d1 = ImageDraw.Draw(c1)
    d1.text((pad, 15), f"{title} — OVERALL APPEARANCE  |  {banner}", fill=(250, 225, 145), font=f_hdr)
    for i, (lbl, ip) in enumerate([
        ("1. FLAT-SHADED BAMBU SLICER HERO (OVERALL PROPORTION & DEPTH)", p_34),
        ("2. FRONT ORTHO + OVERHANG HEATMAP (RED = >50 DEG UNSUPPORTED!)", p_ht),
    ]):
        x0 = pad + i * (pw + pad)
        d1.rectangle([x0, hdr, x0 + pw, hdr + bar], fill=(32, 36, 46))
        d1.text((x0 + 10, hdr + 7), lbl, fill=(235, 240, 250), font=f_bar)
        c1.paste(Image.open(ip).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), (x0, hdr + bar))
    out_overall = out_dir / f"{prefix}_01_OVERALL.jpg"
    c1.save(out_overall, "JPEG", quality=93)

    # Sheet 2: 2x2 EXTREME ZOOMED MACRO (1968 x 2056)
    c2 = Image.new("RGB", (pad * 3 + pw * 2, hdr + pad * 3 + (ph + bar) * 2), (18, 20, 26))
    d2 = ImageDraw.Draw(c2)
    d2.text((pad, 15), f"{title} — 4x EXTREME ZOOMED-IN MACRO TEXTURE AUDIT", fill=(250, 225, 145), font=f_hdr)
    q_labels = [
        "Q1. BOTTOM PLINTH, FOUNDATION STONES & CORNER QUOINS",
        "Q2. WINDOW / ARCH RADIAL VOUSSOIRS, DRIP HOOD & TRACERY",
        "Q3. FIELD BRICK / ASHLAR VARIATION, EXPOSED BRICK & DAMAGE",
        "Q4. TOP CORNICE, CORBELS, ROSE WINDOW & RUINED STONE CREST",
    ]
    for i, (lbl, ip) in enumerate(zip(q_labels, p_ms)):
        col, row = i % 2, i // 2
        x0 = pad + col * (pw + pad)
        y0 = hdr + pad + row * (ph + bar + pad)
        d2.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
        d2.text((x0 + 10, y0 + 7), lbl, fill=(235, 240, 250), font=f_bar)
        c2.paste(Image.open(ip).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS), (x0, y0 + bar))
    out_macro = out_dir / f"{prefix}_02_ZOOMED_MACRO.jpg"
    c2.save(out_macro, "JPEG", quality=93)

    return out_overall, out_macro
