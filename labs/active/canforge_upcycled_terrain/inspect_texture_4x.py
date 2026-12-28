#!/usr/bin/env python3
"""
Honest 4x Zoomed-In Flat-Shaded Slicer-Truth Texture Macro Audit
(`labs/active/canforge_upcycled_terrain/inspect_texture_4x.py`)
================================================================
Read-only diagnostic renderer: zooms tight onto 6 representative surface zones of our current R4
CanForge STLs (`CF01`, `CF03`, `CF04`, `CF06`, `CF07`, `CF10`) with strict flat shading and
low raking grazing light so every smooth flat CAD plane and facet is exposed honestly.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_blender_exe, find_drive_root

BLENDER_MACRO_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector

cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("MacroAudit")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.04, 0.045, 0.055, 1.0)
    bg.inputs["Strength"].default_value = 0.45

# Honest monochrome matte clay with zero fake bump maps
mat = bpy.data.materials.new("HonestFlatClay")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.58, 0.57, 0.54, 1.0)
bsdf.inputs["Roughness"].default_value = 0.52
bsdf.inputs["Metallic"].default_value = 0.02

for job in cfg["jobs"]:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.wm.stl_import(filepath=job["stl"])
    obj = bpy.context.active_object
    bpy.ops.object.shade_flat()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()

    # Exact target point in object coordinates (zoomed 4x close onto surface!)
    target = Vector(job["target"])
    dist = float(job["dist"])
    az = math.radians(float(job["azim_deg"]))
    el = math.radians(float(job["elev_deg"]))

    # Strong low-angle grazing raking key light to expose surface flatness vs real micro-relief!
    def add_light(name, offset, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = target + Vector(offset)
        lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()

    r = dist * 1.4
    e0 = r * r * 5.2
    add_light("RakeKey", (-r * 1.15, -r * 0.55, r * 0.35), e0 * 3.0, dist * 0.45, (1.0, 0.94, 0.86))
    add_light("CoolFill", (r * 1.10, -r * 0.70, r * 0.45), e0 * 0.55, dist * 0.95, (0.80, 0.89, 1.0))
    add_light("RimEdge",  (r * 0.50,  r * 0.95, r * 0.55), e0 * 1.40, dist * 0.50, (1.0, 0.92, 0.82))

    cam_d = bpy.data.cameras.new("MacroCam")
    cam_d.lens = 95.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 5000.0
    cam_o = bpy.data.objects.new("MacroCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    cam_o.location = (
        target.x + dist * math.cos(el) * math.sin(az),
        target.y - dist * math.cos(el) * math.cos(az),
        target.z + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)
    print("MACRO:", job["out"])
'''


def main() -> None:
    suite_root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    stl_dir = suite_root / "04_Print_Ready_Final" / "STLs"
    out_dir = suite_root / "04_Print_Ready_Final" / "Texture_4x_Macro_Audit"
    out_dir.mkdir(parents=True, exist_ok=True)

    def _stl(cid: str) -> str:
        return str(sorted(stl_dir.glob(f"{cid}_*.stl"))[0])

    # 6 brutal 4x close-ups right onto armor faces, buttresses, concrete walls, gothic arches & dome plates!
    jobs: List[Dict] = [
        {"label": "CF01 4x MACRO: Buttress, Sloped Wall & Bulkhead Door", "stl": _stl("CF01"), "target": [10, -48, 22], "dist": 95,  "azim_deg": -24, "elev_deg": 18, "out": str(out_dir / "M01_CF01_macro4x.png")},
        {"label": "CF03 4x MACRO: Gatehouse Hood, Ramp & Concrete Wall", "stl": _stl("CF03"), "target": [12, -56, 22], "dist": 108, "azim_deg": -28, "elev_deg": 18, "out": str(out_dir / "M02_CF03_macro4x.png")},
        {"label": "CF04 4x MACRO: Flak-Sponson Gun-Tub & Turret Drum",   "stl": _stl("CF04"), "target": [28, -42, 42], "dist": 105, "azim_deg": -34, "elev_deg": 24, "out": str(out_dir / "M03_CF04_macro4x.png")},
        {"label": "CF06 4x MACRO: Gothic Arch, I-Beam & Balcony",        "stl": _stl("CF06"), "target": [18, -36, 40], "dist": 105, "azim_deg": -38, "elev_deg": 16, "out": str(out_dir / "M04_CF06_macro4x.png")},
        {"label": "CF07 4x MACRO: Boiler Saddle, Plinth & Valve Pipes",  "stl": _stl("CF07"), "target": [16, -58, 26], "dist": 105, "azim_deg": -28, "elev_deg": 20, "out": str(out_dir / "M05_CF07_macro4x.png")},
        {"label": "CF10 4x MACRO: Shingled Reactor Dome, Louvers & Valve","stl": _stl("CF10"),"target": [ 8, -28, 22], "dist": 88,  "azim_deg": -30, "elev_deg": 20, "out": str(out_dir / "M06_CF10_macro4x.png")},
    ]

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "macro4x.py"
        cf_p = Path(td) / "jobs.json"
        sc_p.write_text(BLENDER_MACRO_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run([str(blender_exe), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

    sheet = out_dir / "_TEXTURE_MACRO_4X_AUDIT.jpg"
    tiles = [(j["label"], open_rgb(Path(j["out"]))) for j in jobs]
    compose_grid_sheet(tiles, sheet, cols=3, tile_size=(540, 540), title="CanForge R4 — Honest 4x Flat-Shaded Raking-Light Surface Texture Audit")

    # Also copy into artifact dir so we can embed if helpful
    art_dst = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\351a1d39-2bb6-4cb9-8a6c-875580f8be4a\canforge_gallery") / "_TEXTURE_MACRO_4X_AUDIT.jpg"
    shutil.copy2(sheet, art_dst)
    print("MACRO SHEET SAVED ->", sheet)


if __name__ == "__main__":
    main()
