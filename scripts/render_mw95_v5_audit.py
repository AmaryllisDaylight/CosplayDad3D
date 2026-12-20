#!/usr/bin/env python3
"""
Photorealistic Physical-Meter Cycles RTX 3090 6-View Torture Audit for MW_95 v5 (Flush Micro Saw-Tooth!)
Specifically tests EVERY angle Kevin criticized:
  1. PACK A Valstrax — Bare Ø2.0mm 3535 Dome (PROVES micro saw-tooth slats dissolve with ZERO spider-web!)
  2. PACK B Elden 4-Wing — Bare Ø2.0mm / Ø1.5mm Dome
  3. 3/4 ROOM VIEW (LED ON) — Sleek Natural v1 Dragon + Zero-Gap Wings!
  4. UNDER-CHIN LOW-ANGLE TORTURE TEST (LED FULL BLAST!) — Looking UP under the jaw/chin!
  5. ZOOMED DEAD-90° SIDE PROFILE (LED FULL BLAST!) — Flush Micro Saw-Tooth Scale Check!
  6. DAYLIGHT 3/4 BEAUTY VIEW (LED OFF!) — ZERO dumb clown collars!
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EDITION = argv[0] if len(argv) > 0 else "P2S"
MODE = argv[1] if len(argv) > 1 else "louver_swap"

k = 1.000 if EDITION == "P2S" else (1.040 / 0.810)
LED_WORLD = (0.0, -0.1135 * k, 0.0250 * k)

V5_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working\v5_MicroSawtooth") / f"1Light_{EDITION}_{MODE}"
PFX = f"MW95v5_1L_{EDITION}_{MODE}"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.use_denoising = True
sc.cycles.samples = 96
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
    bpy.ops.wm.stl_import(filepath=str(V5_DIR / fname), global_scale=0.001)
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

dragon = imp(f"01_{PFX}_Bust.stl", "DragonV5")
packA  = imp("_tmp_asm_A.stl", "PackA")
packB  = imp("_tmp_asm_B.stl", "PackB")

mat_obsidian = make_mat("ObsidianPLA", (0.040, 0.043, 0.050), rough=0.52, spec=0.38)
mat_stone    = make_mat("StoneDayPLA", (0.24, 0.25, 0.27), rough=0.56, spec=0.32)
mat_core     = make_mat("MatteBlackCore", (0.008, 0.008, 0.010), rough=0.95, spec=0.02)
mat_wall     = make_mat("Drywall", (0.64, 0.62, 0.60), rough=0.88, spec=0.08)

dragon.data.materials.append(mat_obsidian)
packA.data.materials.append(mat_core)
packB.data.materials.append(mat_core)
packB.hide_render = True

bpy.ops.mesh.primitive_plane_add(size=3.6 * k, location=(0.0, 0.0002, 0.05 * k), rotation=(math.radians(90.0), 0.0, 0.0))
wall = bpy.context.active_object
wall.data.materials.append(mat_wall)

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.013, 0.016, 0.022, 1.0)
bg.inputs["Strength"].default_value = 0.05

led_d = bpy.data.lights.new("LED605", type="SPOT")
led_d.color = (1.0, 0.27, 0.022)
led_d.energy = 42.0 * k * k
led_d.spot_size = math.radians(174.0)
led_d.spot_blend = 0.28
led_d.shadow_soft_size = 0.0010  # Real Ø2.0mm bare 3535 dome!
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
day_f  = add_area("DayFill",   (0.85 * k, -0.25 * k, -0.35 * k), (0, -0.10 * k, 0.01 * k), 0.0, 0.9 * k, (0.85, 0.91, 1.0))

cd = bpy.data.cameras.new("Cam")
co = bpy.data.objects.new("Cam", cd)
sc.collection.objects.link(co)
sc.camera = co

def aim(loc, target, lens):
    co.location = Vector(loc)
    cd.lens = lens
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()

# 1. Pack A Valstrax — Bare Ø2.0mm 3535 Dome!
aim((0.0, -1.55 * k, 0.05 * k), (0.0, 0.0, 0.05 * k), 34.0)
led_d.shadow_soft_size = 0.0010; led_d.energy = 42.0 * k * k
sc.render.filepath = str(V5_DIR / "_tmp_v5_01_valstrax_bare.png")
bpy.ops.render.render(write_still=True)

# 2. Pack B Elden 4-Wing — Ø1.5mm Dome!
packA.hide_render = True; packB.hide_render = False
led_d.shadow_soft_size = 0.00075; led_d.energy = 44.0 * k * k
sc.render.filepath = str(V5_DIR / "_tmp_v5_02_elden.png")
bpy.ops.render.render(write_still=True)

# 3. 3/4 Room View (LED ON, Valstrax)
packA.hide_render = False; packB.hide_render = True
led_d.shadow_soft_size = 0.0010; led_d.energy = 44.0 * k * k
aim((0.88 * k, -1.25 * k, 0.04 * k), (0.0, -0.04 * k, 0.04 * k), 36.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_03_34_night.png")
bpy.ops.render.render(write_still=True)

# 4. UNDER-CHIN LOW-ANGLE TORTURE TEST (LED FULL BLAST! Looking straight up under chin/jaw!)
dragon.data.materials[0] = mat_stone
fill_n.energy = 0.0
day_k.energy = 30.0 * k * k
day_f.energy = 32.0 * k * k
bg.inputs["Strength"].default_value = 0.12
led_d.energy = 65.0 * k * k
aim((0.26 * k, -0.26 * k, -0.20 * k), (0.0, -0.10 * k, 0.00 * k), 46.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_04_underchin_torture.png")
bpy.ops.render.render(write_still=True)

# 5. ZOOMED DEAD-90° SIDE PROFILE (LED FULL BLAST!)
aim((0.44 * k, -0.095 * k, 0.02 * k), (0.0, -0.095 * k, 0.02 * k), 52.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_05_side90.png")
bpy.ops.render.render(write_still=True)

# 6. DAYLIGHT 3/4 BEAUTY VIEW (LED OFF — Pure Sleek v1 Silhouette Check!)
led_d.energy = 0.0
aim((0.28 * k, -0.34 * k, 0.02 * k), (0.0, -0.09 * k, 0.015 * k), 46.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_06_day_34.png")
bpy.ops.render.render(write_still=True)

print("ALL 6 V5 SAW-TOOTH PANELS RENDERED:", EDITION, MODE)
