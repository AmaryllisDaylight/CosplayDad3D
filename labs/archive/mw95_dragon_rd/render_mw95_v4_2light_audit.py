#!/usr/bin/env python3
"""
Photorealistic Physical-Meter Cycles RTX 3090 6-View Hero Audit for MW_95 v4 (2-LIGHT DUAL-COLOR DRAGON!)
Simulates TWO real independent physical LEDs at Z_1 = 124k & Z_2 = 81k inside the actual watertight STLs:
  1. PACK 2L-A: FROSTFIRE VALSTRAX OVERDRIVE (LED1 = 450nm Electric Blue, LED2 = 605nm Molten Orange)
  2. PACK 2L-B: ELDEN LORD TWIN-ELEMENT 4-WING (LED1 = 605nm Molten Orange, LED2 = 450nm Electric Blue)
  3. PACK 2L-C: VOLCANIC MAGMA SOVEREIGN (LED1 = 615nm Crimson-Orange, LED2 = 2800K Solar Warm Gold)
  4. 3/4 ROOM VIEW (BOTH LEDs ON — Frostfire Blue + Orange Dual-Color Overlap!)
  5. ZOOMED DEAD-90° SIDE PROFILE (BOTH LEDs FULL BLAST — Scale-Umbrella Dual-Chamber Stealth Proof!)
  6. DAYLIGHT 3/4 VIEW (LEDs OFF — 6-Row Layered Armored Dragon Neck-Ruff!)
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EDITION = argv[0] if len(argv) > 0 else "P2S"
OUT_TAG = argv[1] if len(argv) > 1 else "Iter1"

k = 1.000 if EDITION == "P2S" else (1.040 / 0.810)
LED1_WORLD = (0.0, -0.1235 * k, 0.0180 * k)  # Front / Outer Light (Z_1 = 124k)
LED2_WORLD = (0.0, -0.0805 * k, 0.0180 * k)  # Rear  / Inner Light (Z_2 =  81k)

V4_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working\v4_ScaleUmbrella_DualLight") / f"2Light_{EDITION}"
PFX = f"MW95v4_2L_{EDITION}"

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

dragon = imp(f"01_{PFX}_DragonBust_DualLight_ScaleUmbrellas.stl", "DragonDualV4")
packA  = imp("_tmp_asm_2LA.stl", "Pack2LA")
packB  = imp("_tmp_asm_2LB.stl", "Pack2LB")
packC  = imp("_tmp_asm_2LC.stl", "Pack2LC")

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
    ld.shadow_soft_size = 0.00060  # Ø1.2mm sharp mask!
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

fill_n = add_area("NightFill", (0.35 * k, -1.25 * k, 0.55 * k), (0, -0.10 * k, 0.02 * k), 3.2 * k * k, 0.85 * k, (0.68, 0.80, 1.0))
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

COL_BLUE   = (0.04, 0.42, 1.00)  # 450nm Arcane Cyan-Blue
COL_ORANGE = (1.00, 0.27, 0.02)  # 605nm Molten Orange
COL_CRIM   = (1.00, 0.08, 0.01)  # 618nm Volcanic Crimson-Orange
COL_GOLD   = (1.00, 0.72, 0.22)  # 2800K Solar Warm Gold

# 1. PACK 2L-A: FROSTFIRE VALSTRAX OVERDRIVE (LED1 = Blue, LED2 = Orange!)
packA.hide_render = False; packB.hide_render = True; packC.hide_render = True
led1.color = COL_BLUE;   led1.energy = 42.0 * k * k; led1.shadow_soft_size = 0.00060
led2.color = COL_ORANGE; led2.energy = 26.0 * k * k; led2.shadow_soft_size = 0.00065
aim((0.0, -1.58 * k, 0.05 * k), (0.0, 0.0, 0.05 * k), 34.0)
sc.render.filepath = str(V4_DIR / "_tmp_2l_01_frostfire.png")
bpy.ops.render.render(write_still=True)

# 2. PACK 2L-B: ELDEN LORD TWIN-ELEMENT 4-WING (LED1 = Molten Orange, LED2 = Electric Blue!)
packA.hide_render = True; packB.hide_render = False; packC.hide_render = True
led1.color = COL_ORANGE; led1.energy = 38.0 * k * k; led1.shadow_soft_size = 0.00060
led2.color = COL_BLUE;   led2.energy = 28.0 * k * k; led2.shadow_soft_size = 0.00060
sc.render.filepath = str(V4_DIR / "_tmp_2l_02_elden_twin.png")
bpy.ops.render.render(write_still=True)

# 3. PACK 2L-C: VOLCANIC MAGMA SOVEREIGN / MECHA MATRIX (LED1 = Crimson-Orange, LED2 = Solar Gold!)
packA.hide_render = True; packB.hide_render = True; packC.hide_render = False
led1.color = COL_CRIM;   led1.energy = 44.0 * k * k; led1.shadow_soft_size = 0.00060
led2.color = COL_GOLD;   led2.energy = 24.0 * k * k; led2.shadow_soft_size = 0.00065
sc.render.filepath = str(V4_DIR / "_tmp_2l_03_volcanic_gold.png")
bpy.ops.render.render(write_still=True)

# 4. 3/4 ROOM VIEW — FROSTFIRE VALSTRAX (BOTH LEDs ON!)
packA.hide_render = False; packB.hide_render = True; packC.hide_render = True
led1.color = COL_BLUE;   led1.energy = 44.0 * k * k
led2.color = COL_ORANGE; led2.energy = 28.0 * k * k
aim((0.92 * k, -1.26 * k, 0.04 * k), (0.0, -0.04 * k, 0.04 * k), 36.0)
sc.render.filepath = str(V4_DIR / "_tmp_2l_04_34_frostfire.png")
bpy.ops.render.render(write_still=True)

# 5. ZOOMED DEAD-90° SIDE PROFILE (BOTH LEDs ON FULL BLAST — Dual-Chamber Scale-Umbrella Stealth!)
dragon.data.materials[0] = mat_stone
fill_n.energy = 0.0
day_k.energy = 36.0 * k * k
day_f.energy = 26.0 * k * k
bg.inputs["Strength"].default_value = 0.12
led1.energy = 68.0 * k * k
led2.energy = 44.0 * k * k
aim((0.46 * k, -0.10 * k, 0.015 * k), (0.0, -0.10 * k, 0.015 * k), 52.0)
sc.render.filepath = str(V4_DIR / "_tmp_2l_05_side90_stealth.png")
bpy.ops.render.render(write_still=True)

# 6. DAYLIGHT 3/4 VIEW (LEDs OFF — 6-Row Sculpted Dragon Scale-Umbrella Armor!)
led1.energy = 0.0; led2.energy = 0.0
aim((0.28 * k, -0.34 * k, 0.02 * k), (0.0, -0.09 * k, 0.01 * k), 46.0)
sc.render.filepath = str(V4_DIR / "_tmp_2l_06_day_scales.png")
bpy.ops.render.render(write_still=True)

print("ALL 6 DUAL-LIGHT PHYSICAL CYCLES PANELS COMPLETE:", EDITION, OUT_TAG)
