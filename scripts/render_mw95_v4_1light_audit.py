#!/usr/bin/env python3
"""
Photorealistic Physical-Meter Cycles RTX 3090 6-View Hero Audit for MW_95 v4 (1-Light Scale-Umbrella Dragon)
Uses true physical meter scale (`global_scale = 0.001`), real `174°` SPOT 605nm LED (`28W` dark-room exposure),
and real painted drywall albedo matching `MW95v3_Final_6View_HeroAudit.png`!
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EDITION = argv[0] if len(argv) > 0 else "P2S"
OUT_TAG = argv[1] if len(argv) > 1 else "Iter2"

k = 1.000 if EDITION == "P2S" else (1.040 / 0.810)
# STL (0, +18k, 112k) rotated +90° around X -> World (0, -0.112k, +0.018k)
LED_WORLD = (0.0, -0.1116 * k, 0.0180 * k)

V4_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working\v4_ScaleUmbrella_DualLight") / f"1Light_{EDITION}"
PFX = f"MW95v4_1L_{EDITION}"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.use_denoising = True
sc.cycles.samples = 80
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 1
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception:
    sc.cycles.device = "CPU"

sc.render.resolution_x = 1200
sc.render.resolution_y = 675
sc.view_settings.view_transform = "AgX"

def imp(fname, name):
    bpy.ops.wm.stl_import(filepath=str(V4_DIR / fname), global_scale=0.001)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    return o

def make_mat(name, color, rough=0.58, spec=0.32):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m

dragon = imp(f"01_{PFX}_DragonBust_ScaleUmbrellas.stl", "DragonV4")
packA  = imp("_tmp_asm_packA.stl", "PackA")
packB  = imp("_tmp_asm_packB.stl", "PackB")

mat_obsidian = make_mat("ObsidianPLA", (0.042, 0.045, 0.052), rough=0.52, spec=0.38)
mat_stone    = make_mat("StoneDayPLA", (0.24, 0.25, 0.27), rough=0.56, spec=0.32)
mat_core     = make_mat("MatteBlackCore", (0.009, 0.009, 0.011), rough=0.94, spec=0.02)
mat_wall     = make_mat("Drywall", (0.64, 0.62, 0.60), rough=0.88, spec=0.08)

dragon.data.materials.append(mat_obsidian)
packA.data.materials.append(mat_core)
packB.data.materials.append(mat_core)
packB.hide_render = True

# Vertical wall at Y = 0 (dragon snout points -Y, horns point +Z!)
bpy.ops.mesh.primitive_plane_add(size=3.6 * k, location=(0.0, 0.0002, 0.05 * k), rotation=(math.radians(90.0), 0.0, 0.0))
wall = bpy.context.active_object
wall.data.materials.append(mat_wall)

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.014, 0.017, 0.024, 1.0)
bg.inputs["Strength"].default_value = 0.05

# Physical 605nm LED pointing straight +Y toward wall (rotation_euler X=+90°)
led_d = bpy.data.lights.new("LED605", type="SPOT")
led_d.color = (1.0, 0.27, 0.022)
led_d.energy = 32.0 * k * k
led_d.spot_size = math.radians(174.0)
led_d.spot_blend = 0.30
led_d.shadow_soft_size = 0.0010  # Ø2.0mm bare 3535 dome
led_o = bpy.data.objects.new("LED605", led_d)
sc.collection.objects.link(led_o)
led_o.location = LED_WORLD
led_o.rotation_euler = (math.radians(90.0), 0.0, 0.0)

def add_area(name, loc, target, energy, size, col):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return ld

fill_n = add_area("NightFill", (0.35 * k, -1.25 * k, 0.55 * k), (0, -0.10 * k, 0.02 * k), 3.4 * k * k, 0.85 * k, (0.65, 0.78, 1.0))
day_k  = add_area("DayKey",    (0.70 * k, -1.05 * k, 0.65 * k), (0, -0.10 * k, 0.02 * k), 0.0, 1.1 * k, (1.0, 0.97, 0.93))
day_f  = add_area("DayFill",   (0.85 * k, -0.25 * k, 0.25 * k), (0, -0.10 * k, 0.02 * k), 0.0, 0.9 * k, (0.85, 0.91, 1.0))

cd = bpy.data.cameras.new("Cam")
co = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(co)
sc.camera = co

def aim(loc, target, lens):
    co.location = Vector(loc)
    cd.lens = lens
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()

# 1. Pack A (Zero-Gap Valstrax Scythes) — Bare Ø2.0mm Dome
aim((0.0, -1.55 * k, 0.05 * k), (0.0, 0.0, 0.05 * k), 34.0)
led_d.shadow_soft_size = 0.0010; led_d.energy = 32.0 * k * k
sc.render.filepath = str(V4_DIR / "_tmp_panel_01_valstrax_bare.png")
bpy.ops.render.render(write_still=True)

# 2. Pack A (Zero-Gap Valstrax Scythes) — With Drop-In Ø1.2mm Mask
led_d.shadow_soft_size = 0.00055; led_d.energy = 30.0 * k * k
sc.render.filepath = str(V4_DIR / "_tmp_panel_02_valstrax_sharp.png")
bpy.ops.render.render(write_still=True)

# 3. Pack B (Zero-Gap Elden 4-Wing Ancient Dragon) — Drop-In Ø1.2mm Sharp Mask!
packA.hide_render = True; packB.hide_render = False
led_d.shadow_soft_size = 0.00055; led_d.energy = 31.0 * k * k
sc.render.filepath = str(V4_DIR / "_tmp_panel_03_elden_4wing.png")
bpy.ops.render.render(write_still=True)

# 4. 3/4 Room View (LED ON, Valstrax Pack A)
packA.hide_render = False; packB.hide_render = True
led_d.shadow_soft_size = 0.00090; led_d.energy = 34.0 * k * k
aim((0.88 * k, -1.25 * k, 0.04 * k), (0.0, -0.04 * k, 0.04 * k), 36.0)
sc.render.filepath = str(V4_DIR / "_tmp_panel_04_34_night.png")
bpy.ops.render.render(write_still=True)

# 5. ZOOMED DEAD-90° SIDE PROFILE (LED ON FULL BLAST! Stealth Proof!)
dragon.data.materials[0] = mat_stone
fill_n.energy = 0.0
day_k.energy = 36.0 * k * k
day_f.energy = 26.0 * k * k
bg.inputs["Strength"].default_value = 0.12
led_d.energy = 55.0 * k * k
aim((0.46 * k, -0.10 * k, 0.015 * k), (0.0, -0.10 * k, 0.015 * k), 52.0)
sc.render.filepath = str(V4_DIR / "_tmp_panel_05_side90_stealth.png")
bpy.ops.render.render(write_still=True)

# 6. DAYLIGHT 3/4 VIEW (LED OFF — Enlarged Sculpted Dragon Scales Aesthetic Audit!)
led_d.energy = 0.0
aim((0.28 * k, -0.34 * k, 0.02 * k), (0.0, -0.09 * k, 0.01 * k), 46.0)
sc.render.filepath = str(V4_DIR / "_tmp_panel_06_day_34_scales.png")
bpy.ops.render.render(write_still=True)

print("ALL 6 PHYSICAL-METER CYCLES PANELS COMPLETE:", EDITION, OUT_TAG)
