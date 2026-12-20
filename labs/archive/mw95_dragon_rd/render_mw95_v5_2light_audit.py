#!/usr/bin/env python3
"""
Photorealistic Physical-Meter Cycles RTX 3090 6-View Torture Audit for MW_95 v5 (2-LIGHT FLUSH MICRO SAW-TOOTH!)
Renders BOTH modes cleanly (`direct_pores` cardless Frostfire Valstrax OR `louver_swap` all 3 swappable packs!)
WITH dedicated Under-Chin Torture Camera, Dead-90° Side Profile (BOTH LEDs full blast!), and Daylight 3/4!
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EDITION = argv[0] if len(argv) > 0 else "P2S"
MODE = argv[1] if len(argv) > 1 else "direct_pores"

k = 1.000 if EDITION == "P2S" else (1.040 / 0.810)
LED1_WORLD = (0.0, -0.1215 * k, 0.0250 * k)
LED2_WORLD = (0.0, -0.0795 * k, 0.0250 * k)

V5_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working\v5_MicroSawtooth") / f"2Light_{EDITION}_{MODE}"
PFX = f"MW95v5_2L_{EDITION}_{MODE}"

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

dragon = imp(f"01_{PFX}_Bust.stl", "DragonV5Dual")
packA  = imp("_tmp_core_only.stl" if MODE == "direct_pores" else "_tmp_asm_2LA.stl", "PackA")
packB  = imp("_tmp_asm_2LB.stl", "PackB")
packC  = imp("_tmp_asm_2LC.stl", "PackC")

mat_obsidian = make_mat("ObsidianPLA", (0.040, 0.043, 0.050), rough=0.50, spec=0.40)
mat_stone    = make_mat("StoneDayPLA", (0.24, 0.25, 0.27), rough=0.56, spec=0.32)
mat_core     = make_mat("MatteBlackCore", (0.008, 0.008, 0.010), rough=0.95, spec=0.02)
mat_wall     = make_mat("Drywall", (0.64, 0.62, 0.60), rough=0.88, spec=0.08)

dragon.data.materials.append(mat_obsidian)
for p in (packA, packB, packC):
    p.data.materials.append(mat_core)
packB.hide_render = True
packC.hide_render = True

bpy.ops.mesh.primitive_plane_add(size=3.8 * k, location=(0.0, 0.0002, 0.05 * k), rotation=(math.radians(90.0), 0.0, 0.0))
wall = bpy.context.active_object
wall.data.materials.append(mat_wall)

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.012, 0.015, 0.022, 1.0)
bg.inputs["Strength"].default_value = 0.045

def add_led(name, loc):
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.spot_size = math.radians(174.0)
    ld.spot_blend = 0.28
    ld.shadow_soft_size = 0.00095  # Real bare Ø1.9-2.0mm 3535 dome (blurs micro saw-tooth smoothly!)
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    return ld

led1 = add_led("LED1_Outer", LED1_WORLD)
led2 = add_led("LED2_Inner", LED2_WORLD)

def add_area(name, loc, target, energy, size, col):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return ld

fill_n = add_area("NightFill", (0.35 * k, -1.25 * k, 0.55 * k), (0, -0.10 * k, 0.02 * k), 3.4 * k * k, 0.85 * k, (0.68, 0.80, 1.0))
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

COL_BLUE   = (0.04, 0.42, 1.00)
COL_ORANGE = (1.00, 0.27, 0.02)
COL_CRIM   = (1.00, 0.08, 0.01)
COL_GOLD   = (1.00, 0.72, 0.22)

# Panel 1: Frostfire Valstrax Overdrive (Blue + Orange, Bare Ø2.0mm Domes!)
packA.hide_render = False; packB.hide_render = True; packC.hide_render = True
led1.color = COL_BLUE;   led1.energy = 58.0 * k * k; led1.shadow_soft_size = 0.00095
led2.color = COL_ORANGE; led2.energy = 38.0 * k * k; led2.shadow_soft_size = 0.00095
aim((0.0, -1.58 * k, 0.05 * k), (0.0, 0.0, 0.05 * k), 34.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_01.png")
bpy.ops.render.render(write_still=True)

# Panel 2: In direct_pores -> Crimson + Solar Gold color swap (no card change!); in louver_swap -> Pack 2L-B Elden Twin!
if MODE == "direct_pores":
    led1.color = COL_CRIM; led1.energy = 60.0 * k * k
    led2.color = COL_GOLD; led2.energy = 36.0 * k * k
else:
    packA.hide_render = True; packB.hide_render = False; packC.hide_render = True
    led1.color = COL_ORANGE; led1.energy = 54.0 * k * k; led1.shadow_soft_size = 0.00075
    led2.color = COL_BLUE;   led2.energy = 42.0 * k * k; led2.shadow_soft_size = 0.00075
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_02.png")
bpy.ops.render.render(write_still=True)

# Panel 3: 3/4 Room View (Frostfire Blue + Orange!)
packA.hide_render = False; packB.hide_render = True; packC.hide_render = True
led1.color = COL_BLUE;   led1.energy = 60.0 * k * k; led1.shadow_soft_size = 0.00095
led2.color = COL_ORANGE; led2.energy = 40.0 * k * k; led2.shadow_soft_size = 0.00095
aim((0.92 * k, -1.26 * k, 0.04 * k), (0.0, -0.04 * k, 0.04 * k), 36.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_03.png")
bpy.ops.render.render(write_still=True)

# Panel 4: UNDER-CHIN TORTURE TEST (BOTH LEDs FULL BLAST!)
dragon.data.materials[0] = mat_stone
fill_n.energy = 0.0
day_k.energy = 30.0 * k * k
day_f.energy = 32.0 * k * k
bg.inputs["Strength"].default_value = 0.12
led1.energy = 85.0 * k * k
led2.energy = 55.0 * k * k
aim((0.26 * k, -0.26 * k, -0.20 * k), (0.0, -0.10 * k, 0.00 * k), 46.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_04.png")
bpy.ops.render.render(write_still=True)

# Panel 5: ZOOMED DEAD-90° SIDE PROFILE (BOTH LEDs FULL BLAST!)
aim((0.44 * k, -0.095 * k, 0.02 * k), (0.0, -0.095 * k, 0.02 * k), 52.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_05.png")
bpy.ops.render.render(write_still=True)

# Panel 6: DAYLIGHT 3/4 BEAUTY VIEW (LEDs OFF — Pure Sleek v1 Silhouette!)
led1.energy = 0.0; led2.energy = 0.0
aim((0.28 * k, -0.34 * k, 0.02 * k), (0.0, -0.09 * k, 0.015 * k), 46.0)
sc.render.filepath = str(V5_DIR / "_tmp_v5_2l_06.png")
bpy.ops.render.render(write_still=True)

print("ALL 6 V5 2-LIGHT PANELS RENDERED:", EDITION, MODE)
