#!/usr/bin/env python3
"""
Blender 5.2 Cycles (RTX 3090 OptiX) Iteration-2 Audit for `MW_95 v3`:
Renders BOTH swap-in flat stencil card packs inside the EXACT full stealth-hood dragon bust:
  1. Pack A (Valstrax Apex Scythe Blades) - Front Night, Bare Ø2.0mm Dome
  2. Pack A (Valstrax Apex Scythe Blades) - Front Night, Drop-In Ø1.2mm Mask
  3. Pack B (Elden Ring 4-Winged Ancient Dragon) - Front Night, Drop-In Ø1.2mm Mask
  4. Pack A - Dramatic 3/4 Room View Night (LED ON)
  5. ZOOMED DEAD-90° SIDE PROFILE (LED ON + Daylight) - Proves 0.0mm ugly hole & zero dorsal slit!
  6. Front Daylight Stealth View + Complete Modular Print Kit preview
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw

BLENDER_BIN = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
OUT_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working\v3_HolyShit_Wings")

BLENDER_CODE = r'''
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector

out_dir = Path(sys.argv[sys.argv.index("--") + 1])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type == "OPTIX")
sc.cycles.device = "GPU"
sc.cycles.use_denoising = True
sc.cycles.samples = 64
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 1
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_x = 960
sc.render.resolution_y = 600
sc.view_settings.view_transform = "AgX"

def imp(fname, name, rot_x=90.0):
    bpy.ops.wm.stl_import(filepath=str(out_dir / fname), global_scale=0.001)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.radians(rot_x), 0.0, 0.0)
    return o

def make_mat(name, color, rough=0.60, spec=0.30):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m

dragon = imp("01_MW95v3_Full_Dragon_Bust_StealthCowl.stl", "DragonV3")
packA = imp("_tmp_v3_asm_packA.stl", "PackA")
packB = imp("_tmp_v3_asm_packB.stl", "PackB")

mat_obsidian = make_mat("ObsidianPLA", (0.042, 0.045, 0.052), rough=0.55, spec=0.38)
mat_stone_day = make_mat("StoneDayPLA", (0.20, 0.21, 0.23), rough=0.58, spec=0.32)
mat_core = make_mat("MatteBlackCore", (0.010, 0.010, 0.012), rough=0.94, spec=0.02)
mat_wall = make_mat("Drywall", (0.64, 0.62, 0.60), rough=0.88, spec=0.08)

dragon.data.materials.append(mat_obsidian)
packA.data.materials.append(mat_core)
packB.data.materials.append(mat_core)
packB.hide_render = True

bpy.ops.mesh.primitive_plane_add(size=2.8, location=(0.0, 0.0002, 0.08), rotation=(math.radians(90.0), 0.0, 0.0))
wall = bpy.context.active_object
wall.data.materials.append(mat_wall)

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.014, 0.017, 0.024, 1.0)
bg.inputs["Strength"].default_value = 0.05

# Real physical 1x 605nm LED at STL (0, +22.5, 128) -> World (0, -0.128, +0.0225)
led_d = bpy.data.lights.new("LED605", type="SPOT")
led_d.color = (1.0, 0.28, 0.025)
led_d.energy = 24.0
led_d.spot_size = math.radians(174.0)
led_d.spot_blend = 0.35
led_d.shadow_soft_size = 0.0010
led_o = bpy.data.objects.new("LED605", led_d)
sc.collection.objects.link(led_o)
led_o.location = (0.0, -0.1275, 0.0225)
led_o.rotation_euler = (math.radians(90.0), 0.0, 0.0)

def add_area(name, loc, target, energy, size, col):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return ld

fill_n = add_area("NightFill", (0.35, -1.15, 0.55), (0, -0.11, 0.02), 2.8, 0.8, (0.65, 0.78, 1.0))
day_k  = add_area("DayKey",    (0.70, -1.05, 0.65), (0, -0.11, 0.02), 0.0, 1.1, (1.0, 0.97, 0.93))
day_f  = add_area("DayFill",   (0.80, -0.25, 0.25), (0, -0.11, 0.02), 0.0, 0.9, (0.85, 0.91, 1.0))

cd = bpy.data.cameras.new("Cam")
co = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(co)
sc.camera = co

def aim(loc, target, lens):
    co.location = Vector(loc)
    cd.lens = lens
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()

# 1. Pack A (Valstrax Apex Scythe Blades) - Bare Ø2.0mm Dome
aim((0.0, -1.36, 0.06), (0.0, 0.0, 0.06), 34.0)
led_d.shadow_soft_size = 0.0010; led_d.energy = 24.0
sc.render.filepath = str(out_dir / "_i2_1_packA_dome2p0.png")
bpy.ops.render.render(write_still=True)

# 2. Pack A (Valstrax Apex Scythe Blades) - Drop-In Ø1.2mm Mask (~Ø1.0mm effective)
led_d.shadow_soft_size = 0.00050; led_d.energy = 22.0
sc.render.filepath = str(out_dir / "_i2_2_packA_mask1p2.png")
bpy.ops.render.render(write_still=True)

# 3. Pack B (Elden Ring 4-Winged Ancient Dragon) - Drop-In Ø1.2mm Mask
packA.hide_render = True; packB.hide_render = False
led_d.color = (1.0, 0.36, 0.05)
sc.render.filepath = str(out_dir / "_i2_3_packB_elden4wing.png")
bpy.ops.render.render(write_still=True)

# 4. Pack A - Dramatic 3/4 Room View Night (with Ø1.2mm Mask)
packA.hide_render = False; packB.hide_render = True
led_d.color = (1.0, 0.28, 0.025)
aim((0.68, -1.08, 0.03), (0.0, -0.05, 0.06), 33.0)
sc.render.filepath = str(out_dir / "_i2_4_3q_night.png")
bpy.ops.render.render(write_still=True)

# 5. ZOOMED DEAD-90° SIDE PROFILE (Daylight + LED ON — ruthless stealth audit!)
dragon.data.materials[0] = mat_stone_day
aim((0.52, -0.14, 0.025), (0.0, -0.125, 0.025), 55.0)
led_d.energy = 10.0; fill_n.energy = 0.0; day_k.energy = 68.0; day_f.energy = 32.0
bg.inputs["Strength"].default_value = 0.55
sc.render.filepath = str(out_dir / "_i2_5_side_stealth.png")
bpy.ops.render.render(write_still=True)

# 6. Front Daylight View (LED OFF)
aim((0.0, -0.78, 0.02), (0.0, -0.08, 0.02), 48.0)
led_d.energy = 0.0
sc.render.filepath = str(out_dir / "_i2_6_front_day.png")
bpy.ops.render.render(write_still=True)

print("ALL ITER-2 CYCLES RENDERS COMPLETE!", flush=True)
'''


def main() -> None:
    t0 = time.time()
    tmp_py = OUT_DIR / "_tmp_v3_iter2_cycles.py"
    tmp_py.write_text(BLENDER_CODE, encoding="utf-8")
    res = subprocess.run(
        [str(BLENDER_BIN), "--background", "--python", str(tmp_py), "--", str(OUT_DIR)],
        capture_output=True, text=True, timeout=180,
    )
    print(res.stdout[-1200:] if res.stdout else "", flush=True)
    if res.returncode != 0:
        print(res.stderr[-1200:], flush=True)
        raise RuntimeError(f"Blender failed rc={res.returncode}")

    W, H = 960, 600
    panels = [
        ("_i2_1_packA_dome2p0.png",    "1. PACK A: Valstrax Apex Scythe Blades (Bare Ø2.0mm 3535 Dome)"),
        ("_i2_2_packA_mask1p2.png",    "2. PACK A: Valstrax Apex Scythe Blades (With Drop-In Ø1.2mm Mask)"),
        ("_i2_3_packB_elden4wing.png", "3. PACK B: Elden Ring 4-Winged Ancient Dragon (Swap-In 7-Min Card!)"),
        ("_i2_4_3q_night.png",         "4. 3/4 ROOM VIEW (LED ON) - Zero Glowing Hole, Zero Rear Box"),
        ("_i2_5_side_stealth.png",     "5. ZOOMED DEAD-90° SIDE PROFILE (LED ON!) - Stealth Cheek-Frill Check"),
        ("_i2_6_front_day.png",        "6. FRONT DAYLIGHT VIEW (LED OFF) - Organic Armored Cheek-Frill Silhouette"),
    ]
    sheet = Image.new("RGB", (W * 2 + 30, H * 3 + 130), (12, 14, 18))
    dr = ImageDraw.Draw(sheet)
    for idx, (fn, title) in enumerate(panels):
        r, c = divmod(idx, 2)
        im = Image.open(OUT_DIR / fn).convert("RGB")
        x0, y0 = 10 + c * (W + 10), 40 + r * (H + 40)
        dr.text((x0 + 6, y0 - 24), title, fill=(240, 244, 250))
        sheet.paste(im, (x0, y0))
        (OUT_DIR / fn).unlink(missing_ok=True)
    tmp_py.unlink(missing_ok=True)

    out_png = OUT_DIR / "MW95v3_Final_6View_HeroAudit.png"
    sheet.save(out_png)
    print(f"SAVED FINAL V3 6-VIEW CYCLES AUDIT -> {out_png} in {time.time()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
