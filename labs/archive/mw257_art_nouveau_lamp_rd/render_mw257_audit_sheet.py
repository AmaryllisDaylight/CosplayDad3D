#!/usr/bin/env python3
"""
MW_257 Headless Blender 5.2 Cycles OPTIX 4-Panel Engineering & Visual Audit Renderer
====================================================================================
Renders a single high-res 2x2 studio sheet (`mw257_audit_sheet.jpg`) under GPU lock:
  - Panel 1 (Top-Left) : Lit Hero Material Render (Patinated Bronze + Satin Brass + Warm Glowing Alabaster Shade!)
  - Panel 2 (Top-Right): Honest Monochrome Matte Clay 3/4 Front-Left (zero fake bump maps — pure geometry audit!)
  - Panel 3 (Bot-Left) : Honest Monochrome Matte Clay Rear/Side 3/4 (shows rear pedestal, vents & twin-ribbon negative space!)
  - Panel 4 (Bot-Right): True Y=0 Boolean Engineering Cross-Section Cutaway (reveals 45° diamond cord conduit,
                         top-loaded coin ballast well, MH001 puck, parabolic bounce cone & 1.64 mm shade walls!)
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

BLENDER_SCRIPT = r'''
import bpy, math, json, sys, os
from mathutils import Vector

argv = sys.argv
cfg = json.loads(argv[argv.index("--") + 1])
world_dir = cfg["world_dir"]
out_dir = cfg["out_dir"]
mode = cfg["mode"]
samples = int(cfg.get("samples", 36))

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
scene.render.resolution_x = int(cfg.get("w", 960))
scene.render.resolution_y = int(cfg.get("h", 960))
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if mode == "hero":
    bg.inputs[0].default_value = (0.018, 0.020, 0.026, 1.0)
    bg.inputs[1].default_value = 0.45
else:
    bg.inputs[0].default_value = (0.045, 0.050, 0.060, 1.0)
    bg.inputs[1].default_value = 0.65

def make_mat(name, color, metallic=0.0, roughness=0.45, subsurf=0.0, emission=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008
    if emission is not None and emit_str > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

# Honest thickness-modulated Tiffany Alabaster shader (no flat white blow-out — reveals 1.64 mm petals vs 4.1 mm amber midribs!)
def make_alabaster_mat():
    m = bpy.data.materials.new("AlabasterTiffany")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.016
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.76, 0.44, 0.16, 1.0)  # Deep warm honey-amber veins & overlap crevices
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.98, 0.91, 0.76, 1.0)  # Luminous warm alabaster-cream glass petals
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.36
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.72
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.006
    if "Emission Color" in bsdf.inputs:
        # Realistic calibrated warm internal glow (ZERO flat-white blow-out — reveals 1.64 mm petals vs 4.3 mm amber veins!)
        em_ramp = nt.nodes.new("ShaderNodeValToRGB")
        em_ramp.color_ramp.elements[0].position = 0.35
        em_ramp.color_ramp.elements[0].color = (0.42, 0.18, 0.04, 1.0)
        em_ramp.color_ramp.elements[1].position = 0.92
        em_ramp.color_ramp.elements[1].color = (1.0, 0.76, 0.42, 1.0)
        nt.links.new(ao.outputs["AO"], em_ramp.inputs["Fac"])
        nt.links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.36
    return m

mat_bronze = make_mat("Bronze", (0.14, 0.115, 0.082, 1.0), metallic=0.76, roughness=0.34)
mat_brass = make_mat("Brass", (0.78, 0.62, 0.28, 1.0), metallic=0.92, roughness=0.24)
mat_shade = make_alabaster_mat()
mat_dew = make_mat("Dewdrop", (1.0, 0.92, 0.76, 1.0), metallic=0.0, roughness=0.16, subsurf=0.75, emission=(1.0, 0.78, 0.44, 1.0), emit_str=0.85)
mat_puck = make_mat("MH001", (0.85, 0.88, 0.92, 1.0), metallic=0.35, roughness=0.30, emission=(1.0, 0.88, 0.66, 1.0), emit_str=1.2)
mat_clay = make_mat("Clay", (0.54, 0.54, 0.56, 1.0), metallic=0.0, roughness=0.58)
mat_cut_a = make_mat("CutBronze", (0.28, 0.48, 0.52, 1.0), metallic=0.15, roughness=0.45)
mat_cut_b = make_mat("CutBrass", (0.86, 0.68, 0.25, 1.0), metallic=0.4, roughness=0.35)
mat_cut_c = make_mat("CutShade", (0.96, 0.90, 0.78, 1.0), metallic=0.0, roughness=0.45)
mat_cut_d = make_mat("CutWhite", (0.95, 0.52, 0.22, 1.0), metallic=0.0, roughness=0.35)

part_specs = [
    ("Part_01_Leaf_Dish_Pedestal_Base_world.stl", mat_bronze, mat_cut_a),
    ("Part_02A_Twin_Ribbon_Arch_Left_world.stl", mat_bronze, mat_cut_a),
    ("Part_02B_Twin_Ribbon_Arch_Right_world.stl", mat_bronze, mat_cut_a),
    ("Part_03_Art_Nouveau_Calyx_Crown_world.stl", mat_bronze, mat_cut_a),
    ("Part_04A_Lower_Node_Collar_world.stl", mat_brass, mat_cut_b),
    ("Part_04B_Upper_Node_Collar_world.stl", mat_brass, mat_cut_b),
    ("Part_04C1_Lotus_Bud_Scroll_Left_world.stl", mat_brass, mat_cut_b),
    ("Part_04C2_Lotus_Bud_Scroll_Right_world.stl", mat_brass, mat_cut_b),
    ("Part_04E1_Crown_Scroll_Left_world.stl", mat_bronze, mat_cut_a),
    ("Part_04E2_Crown_Scroll_Right_world.stl", mat_bronze, mat_cut_a),
    ("Part_05_Optical_Reflector_Dewdrop_Core_world.stl", mat_dew, mat_cut_d),
    ("Part_06_Double_Whorl_Lotus_Shade_world.stl", mat_shade, mat_cut_c),
]
if mode == "cutaway":
    part_specs.append(("Virtual_MH001_Puck_world.stl", mat_puck, mat_puck))

# Subtle matte studio floor for hero/clay
bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0.0, 0.0, -0.0005))
floor = bpy.context.active_object
floor.data.materials.append(make_mat("Floor", (0.045, 0.048, 0.056, 1.0), roughness=0.72))

# Cutaway slicer box (removes Y < 0 half cleanly for true Y=0 cross-section!)
slicer = None
if mode == "cutaway":
    bpy.ops.mesh.primitive_cube_add(size=0.60, location=(0.0, -0.30, 0.14))
    slicer = bpy.context.active_object
    slicer.hide_render = True
    slicer.hide_viewport = True

objs = []
for fname, hero_m, cut_m in part_specs:
    fpath = os.path.join(world_dir, fname)
    if not os.path.isfile(fpath):
        continue
    if mode == "cutaway" and ("Arch_Left" in fname or "Scroll_Left" in fname):
        # Hide Y < 0 halves cleanly so we see straight into the internal Y=0 plane!
        continue
    bpy.ops.wm.stl_import(filepath=fpath, global_scale=0.001)
    ob = bpy.context.active_object
    if "Dewdrop" in fname:
        # Keep true flat faceted shading on the 8-sided briolette crystal!
        bpy.ops.object.shade_flat()
    else:
        bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else bpy.ops.object.shade_smooth()
    if mode == "hero":
        ob.data.materials.append(hero_m)
    elif mode == "cutaway":
        ob.data.materials.append(cut_m)
        if ("Arch_Right" not in fname) and ("Scroll_Right" not in fname):
            mod = ob.modifiers.new("CutHalf", "BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.solver = "EXACT"
            mod.object = slicer
    else:
        ob.data.materials.append(mat_clay)
    objs.append(ob)

# Studio lighting
def add_area(name, loc, rot_deg, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo

if mode == "hero":
    # Warm internal LED light inside the blossom illuminating the dish below!
    pl = bpy.data.lights.new("LampGlow", type="POINT")
    pl.energy = 8.5
    pl.color = (1.0, 0.76, 0.38)
    pl.shadow_soft_size = 0.020
    po = bpy.data.objects.new("LampGlow", pl)
    scene.collection.objects.link(po)
    po.location = (-0.0465, 0.0, 0.165)

    add_area("Key", (-0.38, -0.45, 0.42), (55, 0, -40), 18.0, 0.35, (1.0, 0.97, 0.92))
    add_area("Rim", (0.42, 0.36, 0.38), (60, 0, 130), 22.0, 0.30, (0.80, 0.90, 1.0))
    add_area("Fill", (0.15, -0.55, 0.18), (78, 0, 15), 6.0, 0.45, (0.92, 0.95, 1.0))
else:
    add_area("Key", (-0.36, -0.48, 0.46), (54, 0, -36), 34.0, 0.38, (1.0, 0.98, 0.95))
    add_area("Rim", (0.45, 0.42, 0.40), (58, 0, 135), 26.0, 0.32, (0.88, 0.94, 1.0))
    add_area("Fill", (0.20, -0.50, 0.20), (76, 0, 22), 14.0, 0.45, (0.95, 0.97, 1.0))

# Camera aiming cleanly at lamp center (-0.008, 0.0, 0.126)
target = Vector((-0.014, 0.0, 0.136))
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 68.0
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

az = math.radians(float(cfg.get("az_deg", -68.0)))
el = math.radians(float(cfg.get("el_deg", 12.0)))
dist = float(cfg.get("dist", 0.56))
cam.location = Vector((
    target.x + dist * math.cos(el) * math.cos(az),
    target.y + dist * math.cos(el) * math.sin(az),
    target.z + dist * math.sin(el),
))
direction = target - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

scene.render.filepath = cfg["out_path"]
bpy.ops.render.render(write_still=True)
'''


def _load_font(sz: int):
    for fp in ("C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def render_audit_sheet(world_dir: Path, out_sheet: Path, samples: int = 36) -> Path:
    blender = find_blender_exe()
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    panels = [
        ("hero", "HERO MATERIAL (LIT BRONZE / BRASS / TIFFANY ALABASTER)", -78.0, 10.0, 0.62),
        ("clay", "HONEST MATTE CLAY — 3/4 FRONT-LEFT", -56.0, 12.0, 0.63),
        ("clay", "HONEST MATTE CLAY — 3/4 REAR-RIGHT", 54.0, 13.0, 0.63),
        ("cutaway", "TRUE Y=0 CUTAWAY (CONDUIT / MH001 / BOUNCE CONE / BALLAST)", -90.0, 2.0, 0.59),
    ]
    with tempfile.TemporaryDirectory(prefix="mw257_ren_") as td:
        td_p = Path(td)
        script_p = td_p / "ren.py"
        script_p.write_text(BLENDER_SCRIPT, encoding="utf-8")
        panel_imgs = []
        with acquire_blender_gpu_lock():
            for idx, (mode, label, az, el, dist) in enumerate(panels):
                out_p = td_p / f"p{idx}.png"
                cfg = {
                    "world_dir": str(world_dir),
                    "out_dir": str(td_p),
                    "out_path": str(out_p),
                    "mode": mode,
                    "az_deg": az,
                    "el_deg": el,
                    "dist": dist,
                    "w": 860,
                    "h": 860,
                    "samples": samples,
                }
                cmd = [str(blender), "--background", "--python", str(script_p), "--", json.dumps(cfg)]
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode != 0 or not out_p.is_file():
                    raise RuntimeError(f"Blender panel {idx} failed:\n{res.stderr[-800:]}")
                panel_imgs.append((label, Image.open(out_p).convert("RGB")))

        # Compose crisp 2x2 sheet
        pw, ph = 860, 860
        hdr = 42
        pad = 10
        sheet = Image.new("RGB", (pw * 2 + pad * 3, ph * 2 + hdr * 2 + pad * 3), (12, 15, 20))
        draw = ImageDraw.Draw(sheet)
        font = _load_font(22)
        for i, (label, im) in enumerate(panel_imgs):
            r, c = divmod(i, 2)
            x0 = pad + c * (pw + pad)
            y0 = pad + r * (ph + hdr + pad)
            draw.rectangle([x0, y0, x0 + pw, y0 + hdr], fill=(22, 27, 36))
            draw.text((x0 + 14, y0 + 9), label, fill=(244, 214, 138), font=font)
            sheet.paste(im, (x0, y0 + hdr))
        sheet.save(out_sheet, quality=93)
    return out_sheet


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world-dir", default=str(Path(__file__).resolve().parent / "out_v1" / "stls_assembled"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "out_v1" / "mw257_v1_audit_sheet.jpg"))
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args()
    p = render_audit_sheet(Path(args.world_dir), Path(args.out), samples=args.samples)
    print(f"[MW_257 Render] Saved 4-panel audit sheet -> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
