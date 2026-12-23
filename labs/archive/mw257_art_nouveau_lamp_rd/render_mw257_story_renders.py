#!/usr/bin/env python3
"""
Render high-resolution 2400x1800 (4:3) Blender 5.2 Cycles OPTIX studio renders for
MW_257 MakerWorld_Ready, Instagram_Ready, and Illustrated Build Guide PDF:
  1. `raw_hero_4x3.png`     — Boutique warm-amber lit Hero (Bronze + Satin Brass + Glowing Alabaster)
  2. `raw_exploded_4x3.png` — Clean 3D Exploded Assembly separating all color-coded parts + MH001 puck
  3. `raw_cutaway_4x3.png`  — True Y=0 Engineering Cutaway WITH visible copper USB wire running through
                              the hidden 45° diamond conduit, MH001 puck, parabolic bounce cone & coin well!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_mw257_lamp as lamp_mod  # noqa: E402
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock, export_part_stl  # noqa: E402
from cosplaydad.config import find_blender_exe  # noqa: E402

BLENDER_STORY_SCRIPT = r'''
import bpy, math, json, sys, os
from mathutils import Vector

argv = sys.argv
cfg = json.loads(argv[argv.index("--") + 1])
world_dir = cfg["world_dir"]
mode = cfg["mode"]
samples = int(cfg.get("samples", 44))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg.get("w", 2400))
scene.render.resolution_y = int(cfg.get("h", 1800))
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.015, 0.017, 0.024, 1.0)
bg.inputs[1].default_value = 0.42 if mode == "hero" else 0.55

def make_mat(name, color, metallic=0.0, roughness=0.42, subsurf=0.0, emission=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.006
    if emission is not None and emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

def make_tiffany_shade_mat():
    m = bpy.data.materials.new("TiffanyAlabaster")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.018
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.68, 0.36, 0.11, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.98, 0.90, 0.72, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.75
    if "Emission Color" in bsdf.inputs:
        er = nt.nodes.new("ShaderNodeValToRGB")
        er.color_ramp.elements[0].position = 0.32
        er.color_ramp.elements[0].color = (0.36, 0.14, 0.02, 1.0)
        er.color_ramp.elements[1].position = 0.90
        er.color_ramp.elements[1].color = (1.0, 0.74, 0.38, 1.0)
        nt.links.new(ao.outputs["AO"], er.inputs["Fac"])
        nt.links.new(er.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.38 if mode == "hero" else 0.12
    return m

# Refined warmer antique bronze (slightly higher roughness on base veins per Pro note!)
mat_bronze = make_mat("AntiqueBronze", (0.14, 0.11, 0.075, 1.0), metallic=0.68, roughness=0.40)
mat_brass = make_mat("ChampagneBrass", (0.82, 0.65, 0.28, 1.0), metallic=0.92, roughness=0.25)
mat_shade = make_tiffany_shade_mat()
mat_dew = make_mat("CrystalDew", (1.0, 0.90, 0.70, 1.0), metallic=0.0, roughness=0.14, subsurf=0.72, emission=(1.0, 0.74, 0.36, 1.0), emit_str=0.85 if mode == "hero" else 0.25)
mat_puck = make_mat("MH001Puck", (0.86, 0.89, 0.94, 1.0), metallic=0.42, roughness=0.28, emission=(1.0, 0.85, 0.55, 1.0), emit_str=0.8)
mat_cord = make_mat("CopperUSBCord", (0.98, 0.38, 0.12, 1.0), metallic=0.35, roughness=0.28, emission=(1.0, 0.35, 0.08, 1.0), emit_str=0.95)
mat_tealight = make_mat("TealightRing", (0.88, 0.85, 0.80, 1.0), metallic=0.0, roughness=0.42)
mat_cut_bronze = make_mat("CutBronze", (0.20, 0.32, 0.38, 1.0), metallic=0.22, roughness=0.42)
mat_cut_shade = make_mat("CutShade", (0.97, 0.91, 0.78, 1.0), metallic=0.0, roughness=0.40)
mat_cut_dew = make_mat("CutDew", (0.98, 0.65, 0.28, 1.0), metallic=0.0, roughness=0.28)

# Studio floor plane
bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0.0, 0.0, -0.0005))
floor = bpy.context.active_object
floor.data.materials.append(make_mat("Floor", (0.025, 0.028, 0.036, 1.0), roughness=0.58))

slicer = None
if mode == "cutaway":
    bpy.ops.mesh.primitive_cube_add(size=0.65, location=(0.0, -0.325, 0.14))
    slicer = bpy.context.active_object
    slicer.hide_render = True
    slicer.hide_viewport = True

# Exploded offsets in meters (X, Y, Z) for dramatic, crystal-clear visual storytelling!
explode_map = {
    "Part_01_Leaf_Dish_Pedestal_Base_world.stl":        (0.000,  0.000, -0.022),
    "Part_02A_Twin_Ribbon_Arch_Left_world.stl":         (0.015, -0.042,  0.022),
    "Part_02B_Twin_Ribbon_Arch_Right_world.stl":        (0.015,  0.042,  0.022),
    "Part_03_Art_Nouveau_Calyx_Crown_world.stl":        (-0.024, 0.000,  0.036),
    "Part_04A_Lower_Node_Collar_world.stl":             (0.045,  0.000,  0.016),
    "Part_04B_Upper_Node_Collar_world.stl":             (0.040,  0.000,  0.056),
    "Part_04C1_Lotus_Bud_Scroll_Left_world.stl":        (0.004, -0.024,  0.024),
    "Part_04C2_Lotus_Bud_Scroll_Right_world.stl":       (0.004,  0.024,  0.024),
    "Part_04E1_Crown_Scroll_Left_world.stl":            (-0.026,-0.022,  0.064),
    "Part_04E2_Crown_Scroll_Right_world.stl":           (-0.026, 0.022,  0.064),
    "Virtual_MH001_Puck_world.stl":                     (-0.024, 0.000,  0.004),
    "Part_05_Optical_Reflector_Dewdrop_Core_world.stl": (-0.024, 0.000, -0.032),
    "Part_06_Double_Whorl_Lotus_Shade_world.stl":       (-0.024, 0.000, -0.068),
    "Part_07_Cordless_Tealight_Adapter_world.stl":      (-0.115, 0.010,  0.004),
}

part_specs = [
    ("Part_01_Leaf_Dish_Pedestal_Base_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_02A_Twin_Ribbon_Arch_Left_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_02B_Twin_Ribbon_Arch_Right_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_03_Art_Nouveau_Calyx_Crown_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_04A_Lower_Node_Collar_world.stl", mat_brass, mat_brass),
    ("Part_04B_Upper_Node_Collar_world.stl", mat_brass, mat_brass),
    ("Part_04C1_Lotus_Bud_Scroll_Left_world.stl", mat_brass, mat_brass),
    ("Part_04C2_Lotus_Bud_Scroll_Right_world.stl", mat_brass, mat_brass),
    ("Part_04E1_Crown_Scroll_Left_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_04E2_Crown_Scroll_Right_world.stl", mat_bronze, mat_cut_bronze),
    ("Part_05_Optical_Reflector_Dewdrop_Core_world.stl", mat_dew, mat_cut_dew),
    ("Part_06_Double_Whorl_Lotus_Shade_world.stl", mat_shade, mat_cut_shade),
]
if mode in ("exploded", "cutaway"):
    part_specs.append(("Virtual_MH001_Puck_world.stl", mat_puck, mat_puck))
if mode == "exploded":
    part_specs.append(("Part_07_Cordless_Tealight_Adapter_world.stl", mat_tealight, mat_tealight))
if mode == "cutaway":
    part_specs.append(("Virtual_USB_Cord_world.stl", mat_cord, mat_cord))

for fname, hero_m, cut_m in part_specs:
    fpath = os.path.join(world_dir, fname)
    if not os.path.isfile(fpath):
        continue
    if mode == "cutaway" and ("Arch_Left" in fname or "Scroll_Left" in fname):
        continue
    bpy.ops.wm.stl_import(filepath=fpath, global_scale=0.001)
    ob = bpy.context.active_object
    if "Dewdrop" in fname:
        bpy.ops.object.shade_flat()
    else:
        bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else bpy.ops.object.shade_smooth()
    if mode == "exploded":
        dx, dy, dz = explode_map.get(fname, (0, 0, 0))
        ob.location = (dx, dy, dz)
        ob.data.materials.append(hero_m)
    elif mode == "cutaway":
        ob.data.materials.append(cut_m)
        if ("Arch_Right" not in fname) and ("Scroll_Right" not in fname) and ("USB_Cord" not in fname):
            mod = ob.modifiers.new("CutHalf", "BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.solver = "EXACT"
            mod.object = slicer
    else:
        ob.data.materials.append(hero_m)

def add_area(name, loc, rot_deg, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

if mode == "hero":
    pl = bpy.data.lights.new("WarmBulb", type="POINT")
    pl.energy = 9.5
    pl.color = (1.0, 0.72, 0.32)
    pl.shadow_soft_size = 0.022
    po = bpy.data.objects.new("WarmBulb", pl)
    scene.collection.objects.link(po)
    po.location = (-0.0465, 0.0, 0.162)

    add_area("Key", (-0.42, -0.50, 0.44), (54, 0, -40), 16.0, 0.36, (1.0, 0.94, 0.86))
    add_area("Rim", (0.46, 0.40, 0.42), (58, 0, 132), 26.0, 0.32, (0.85, 0.92, 1.0))
    add_area("Fill", (0.18, -0.58, 0.18), (78, 0, 15), 5.0, 0.45, (0.94, 0.96, 1.0))
else:
    add_area("Key", (-0.40, -0.55, 0.48), (52, 0, -35), 28.0, 0.42, (1.0, 0.97, 0.93))
    add_area("Rim", (0.48, 0.44, 0.42), (58, 0, 135), 24.0, 0.34, (0.85, 0.92, 1.0))
    add_area("Fill", (0.20, -0.55, 0.18), (78, 0, 18), 11.0, 0.48, (0.95, 0.97, 1.0))

target = Vector(tuple(cfg["target"]))
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = float(cfg.get("lens", 65.0))
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

az = math.radians(float(cfg["az_deg"]))
el = math.radians(float(cfg["el_deg"]))
dist = float(cfg["dist"])
cam.location = Vector((
    target.x + dist * math.cos(el) * math.cos(az),
    target.y + dist * math.cos(el) * math.sin(az),
    target.z + dist * math.sin(el),
))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = cfg["out_path"]
bpy.ops.render.render(write_still=True)
'''


def export_virtual_usb_cord_stl(world_dir: Path) -> Path:
    """Export the exact Ø3.4 mm virtual USB cord tracing cleanly inside Calyx -> Arch -> Base Exit!"""
    cord_ctrl = np.vstack([
        [[lamp_mod.X_BLOSSOM + 27.5, lamp_mod.Z_MH001_BOT + 3.0]],
        [[lamp_mod.X_BLOSSOM + 26.5, lamp_mod.Z_MH001_TOP + 0.5]],
        [[lamp_mod.X_BLOSSOM + 19.5, lamp_mod.Z_MH001_TOP + 7.5]],
        [[lamp_mod.X_BLOSSOM + 9.5, lamp_mod.Z_CALYX_TENON_BOT - 2.0]],
        [[lamp_mod.X_BLOSSOM, lamp_mod.Z_CALYX_TENON_BOT + 1.0]],
        lamp_mod.OUTER_CTRL_XZ[::-1],
        [[56.0, 15.5]],
        [[60.5, 8.5]],
        [[66.0, 3.8]],
        [[105.0, 3.8]],
    ])
    cp, _, cn, _ = lamp_mod._sample_xz_spline(cord_ctrl, n=180)
    ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    m_cord = lamp_mod._sweep_ribbon_xz(cp, cn, np.column_stack([1.70 * np.cos(ang), 1.70 * np.sin(ang)]))
    out = world_dir / "Virtual_USB_Cord_world.stl"
    export_part_stl(m_cord, out, keep_largest=True, ground_z=False, center_xy=False)
    return out


def main() -> int:
    world_dir = Path(__file__).resolve().parent / "out_v3" / "stls_assembled"
    out_dir = Path(__file__).resolve().parent / "out_v3" / "story_renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    export_virtual_usb_cord_stl(world_dir)

    blender = find_blender_exe()
    jobs = [
        ("hero",     "raw_hero_4x3.png",     (-0.008, 0.0, 0.145), -76.0, 10.0, 0.79, 64.0, 2400, 1800, 44),
        ("hero",     "raw_hero_3x4.png",     (-0.008, 0.0, 0.148), -74.0, 10.0, 0.82, 64.0, 1440, 1920, 40),
        ("exploded", "raw_exploded_4x3.png", (-0.014, 0.0, 0.142), -62.0, 13.0, 0.98, 58.0, 2400, 1800, 38),
        ("cutaway",  "raw_cutaway_4x3.png",  (-0.006, 0.0, 0.142), -90.0,  2.0, 0.80, 64.0, 2400, 1800, 38),
    ]
    with tempfile.TemporaryDirectory(prefix="mw257_story_") as td:
        sp = Path(td) / "story.py"
        sp.write_text(BLENDER_STORY_SCRIPT, encoding="utf-8")
        with acquire_blender_gpu_lock():
            for mode, fn, tgt, az, el, dist, lens, w, h, samp in jobs:
                out_p = out_dir / fn
                cfg = {
                    "world_dir": str(world_dir),
                    "out_path": str(out_p),
                    "mode": mode,
                    "target": list(tgt),
                    "az_deg": az,
                    "el_deg": el,
                    "dist": dist,
                    "lens": lens,
                    "w": w,
                    "h": h,
                    "samples": samp,
                }
                print(f"[MW_257 Story Render] {fn} ({w}x{h}, {samp} samples)...")
                res = subprocess.run([str(blender), "--background", "--python", str(sp), "--", json.dumps(cfg)], capture_output=True, text=True)
                if res.returncode != 0 or not out_p.is_file():
                    raise RuntimeError(f"Story render {fn} failed:\n{res.stderr[-800:]}")
    print(f"[MW_257 Story Render] Completed 4 high-res studio renders -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
