#!/usr/bin/env python3
"""
Exact 3-Zone Bambu Studio Close-Up Comparison (`w7 BEFORE` vs `w8 AFTER PATH A`):
  1. Right Broken Gable & Cornice Crumble
  2. Ultra-Close Field Ashlar Bricks
  3. Ultra-Close Bottom Fieldstone Plinth
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

_BLENDER_3Z_SCRIPT = r'''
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

scene.cycles.samples = int(cfg.get("samples", 24))
scene.cycles.use_denoising = True
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.86, 0.87, 0.88, 1.0)
bg.inputs[1].default_value = 0.50

mat = bpy.data.materials.new("BambuStudioGrey")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.31, 0.32, 0.34, 1.0)
bsdf.inputs["Roughness"].default_value = 0.38
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.55

def add_sun(name, energy, rot_deg, angle_deg=2.2):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)

add_sun("KeySun", 3.4, (44.0, 14.0, -34.0), 2.0)
add_sun("FillSun", 1.2, (24.0, -18.0, 145.0), 9.0)

cam_d = bpy.data.cameras.new("Cam")
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim_cam(target, az_deg, el_deg, dist, lens):
    cam_d.lens = lens
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cx = target[0] + dist * math.cos(el) * math.sin(az)
    cy = target[1] - dist * math.cos(el) * math.cos(az)
    cz = target[2] + dist * math.sin(el)
    cam_o.location = Vector((cx, cy, cz))
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

for item in cfg["models"]:
    bpy.ops.wm.stl_import(filepath=item["stl"])
    obj = bpy.context.active_object
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    pts = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    dx, dz = bmax.x - bmin.x, bmax.z - bmin.z
    span = max(dx, dz)

    for shot in item["shots"]:
        tx = bmin.x + dx * float(shot["fx"])
        tz = bmin.z + dz * float(shot["fz"])
        ty = float(shot.get("ty", 0.0))
        aim_cam((tx, ty, tz), float(shot["az"]), float(shot["el"]), span * float(shot["dist_scale"]), float(shot["lens"]))
        scene.render.filepath = shot["out"]
        bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(obj, do_unlink=True)
'''


def render_3zone_comparison(stl_before: Path, label_before: str, stl_after: Path, label_after: str, out_jpg: Path) -> Path:
    shots_spec = [
        ("1. RIGHT GABLE & CORNICE CRUMBLE", {"fx": 0.68, "fz": 0.72, "ty": 0.0, "az": -18.0, "el": 16.0, "dist_scale": 0.44, "lens": 70.0}),
        ("2. FIELD BRICKS ULTRA-CLOSE-UP",   {"fx": 0.48, "fz": 0.56, "ty": -0.6, "az": 10.0, "el": 8.0, "dist_scale": 0.25, "lens": 95.0}),
        ("3. BOTTOM PLINTH STONES CLOSE-UP", {"fx": 0.50, "fz": 0.052, "ty": -4.6, "az": 8.0, "el": 10.0, "dist_scale": 0.24, "lens": 95.0}),
    ]
    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix="bambu3z_") as td:
        td_p = Path(td)
        models_cfg = []
        paths_grid = [[], []]
        for row_i, (stl_p, tag) in enumerate([(stl_before, "before"), (stl_after, "after")]):
            row_shots = []
            for col_i, (_, sp) in enumerate(shots_spec):
                out_p = td_p / f"{tag}_{col_i}.png"
                paths_grid[row_i].append(out_p)
                row_shots.append({**sp, "out": str(out_p)})
            models_cfg.append({"stl": str(stl_p), "shots": row_shots})

        sc_p = td_p / "run3z.py"
        cf_p = td_p / "cfg.json"
        sc_p.write_text(_BLENDER_3Z_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps({"samples": 24, "models": models_cfg}), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True, text=True, timeout=300,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"3-Zone compare failed:\n{cp.stderr[-1200:]}")

        pw, ph, pad, hdr, bar = 740, 740, 14, 58, 34
        W = pad * 4 + pw * 3
        H = hdr + pad * 3 + (bar + ph) * 2
        canvas = Image.new("RGB", (W, H), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        try:
            fh = ImageFont.truetype("consolab.ttf", 24)
            fb = ImageFont.truetype("consolab.ttf", 17)
        except Exception:
            fh = fb = ImageFont.load_default()

        draw.text((pad, 15), f"EXACT 3-ZONE BAMBU SLICER CLOSE-UP: {label_before} (TOP)  vs  {label_after} (BOTTOM)", fill=(250, 225, 145), font=fh)
        row_lbls = [label_before, label_after]
        row_cols = [(185, 110, 110), (110, 225, 145)]
        for r in range(2):
            for c in range(3):
                x0 = pad + c * (pw + pad)
                y0 = hdr + pad + r * (bar + ph + pad)
                draw.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
                draw.text((x0 + 10, y0 + 7), f"{row_lbls[r]}  |  {shots_spec[c][0]}", fill=row_cols[r], font=fb)
                im = Image.open(paths_grid[r][c]).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0 + bar))

        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_jpg, "JPEG", quality=93)
        print(f"Saved 3-zone comparison: {out_jpg}")
    return out_jpg


if __name__ == "__main__":
    cyc = sys.argv[1] if len(sys.argv) > 1 else "w8"
    lab = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\17_Cycle8_Master_Gothic_Wall_Lab\02_Wall_Iterations")
    render_3zone_comparison(
        lab / "w7" / "Master_Gothic_Wall_w7.stl",
        "W7 (BEFORE - PURE CAD)",
        lab / cyc / f"Master_Gothic_Wall_{cyc}.stl",
        f"{cyc.upper()} (AFTER - PATH A OPENVDB)",
        lab / cyc / f"MasterWall_{cyc}_03_BAMBU_3ZONES_BEFORE_AFTER.jpg",
    )
