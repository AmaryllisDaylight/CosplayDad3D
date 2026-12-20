#!/usr/bin/env python3
"""
Builds a temporary full-dragon preview mesh (`_tmp_full_dragon_v2_preview.stl`) using the exact
1-LED hollowed neck & true anatomical wrist-jointed dragon bat-wings from `build_mw95_v2_neck_cutaway_test.py`,
then invokes Blender 5.2 Cycles to render a realistic 4-view studio sheet showing the FULL 3D dragon head:
  1. Straight-On Night View (1x 605nm LED ON inside neck -> true Cycles physical shadow projection on wall)
  2. 3/4 Hero Night View (shows full 245mm 3D dragon head depth + glowing wings, zero rear box!)
  3. Straight-On Daylight View (LED OFF -> proves stealth from front)
  4. Side Profile Studio View (shows exact punched bat-wing cutouts tucked behind jaw/horns!)
"""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import manifold3d as m3d
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_mw95_v2_neck_cutaway_test import (
    BUST_SCALE,
    CORE_Z_TOP,
    RAW_Y_WALL_CUT,
    RAW_Z_MID,
    SKIN_SHELL_MM,
    X_LED,
    Y_LED,
    Z_CLEAR,
    Z_LED,
    build_ray_cone_world,
    build_true_dragon_batwing_wall_polys,
    build_unified_hollow_cavity,
    extrude_2d_poly,
    load_stl_as_manifold,
    make_gothic_vault_box,
    man_to_trimesh,
    save_manifold_stl,
)
from path_config import find_drive_root

BLENDER_BIN = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")

BLENDER_SCRIPT = r'''
import math, os, sys
from pathlib import Path
import bpy
from mathutils import Vector

out_dir = Path(sys.argv[sys.argv.index("--") + 1])
stl_dragon = out_dir / "_tmp_full_dragon_v2_preview.stl"
stl_core = out_dir / "_tmp_core_assembly_pose.stl"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"

# Try OptiX / CUDA GPU if available, otherwise fast CPU with OpenImageDenoise
prefs = bpy.context.preferences.addons["cycles"].preferences
gpu_ok = False
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == backend]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == backend)
            scene.cycles.device = "GPU"
            gpu_ok = True
            print(f"[Cycles] Using {backend} GPU ({devs[0].name})", flush=True)
            break
    except Exception:
        pass
if not gpu_ok:
    scene.cycles.device = "CPU"
    print("[Cycles] Using CPU + OpenImageDenoise", flush=True)

scene.cycles.use_denoising = True
scene.cycles.samples = 64 if gpu_ok else 32
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 1
scene.cycles.transparent_max_bounces = 0
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_x = 960
scene.render.resolution_y = 640
scene.view_settings.view_transform = "AgX"

# Import full dragon STL & core STL (convert mm -> meters * 0.001 for accurate Cycles physical falloff!)
bpy.ops.wm.stl_import(filepath=str(stl_dragon), global_scale=0.001)
dragon = bpy.context.active_object
dragon.name = "DragonBust"

bpy.ops.wm.stl_import(filepath=str(stl_core), global_scale=0.001)
core = bpy.context.active_object
core.name = "LEDCore"

# Orientation note: STL has wall plane at Z=0, +Y = UP (ceiling), +Z = OUT into room!
# Rotate +90° around X so +Y -> +Z (world UP) and +Z -> -Y (out into room toward viewer at -Y)!
# Wall plane becomes Y = 0, room extends along -Y, ceiling is +Z, right is +X!
for obj in (dragon, core):
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Matte obsidian/charcoal PLA material on dragon & matte black on LED core
def make_mat(name, color, rough=0.65, spec=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m

mat_dragon = make_mat("ObsidianStonePLA", (0.045, 0.048, 0.055), rough=0.58, spec=0.35)
mat_core = make_mat("MatteBlackCore", (0.015, 0.015, 0.018), rough=0.85, spec=0.05)
mat_wall = make_mat("DrywallMatte", (0.68, 0.66, 0.63), rough=0.88, spec=0.08)

dragon.data.materials.append(mat_dragon)
core.data.materials.append(mat_core)

# Flat matte drywall plane at Y = 0.0002 (just behind dragon Z=0 backplane), 2.4m x 1.6m
bpy.ops.mesh.primitive_plane_add(size=2.6, location=(0.0, 0.0002, 0.08), rotation=(math.radians(90.0), 0.0, 0.0))
wall = bpy.context.active_object
wall.name = "Drywall"
wall.data.materials.append(mat_wall)

# World background (very dim night room)
world = bpy.data.worlds.new("RoomWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
bg.inputs["Strength"].default_value = 0.25

# REAL PHYSICAL 1x 605nm Fiery-Orange 3535 LED inside neck!
# In STL coords: (0, +22mm, +104mm). After Rx(+90°): (x, y, z) -> (x, -z, +y) = (0.0, -0.104, +0.022) m!
# Pointing straight at wall (+Y) -> Rx(-90°)!
led_data = bpy.data.lights.new("DragonLED_605nm", type="SPOT")
led_data.color = (1.0, 0.36, 0.04)     # 605nm molten fire orange!
led_data.energy = 14.0                 # ~1W high-efficiency LED brightness tuned for AgX night exposure
led_data.spot_size = math.radians(172.0)
led_data.spot_blend = 0.35
led_data.shadow_soft_size = 0.0010     # 1.0 mm radius = 2.0 mm diameter REAL 3535 dome penumbra!
led_obj = bpy.data.objects.new("DragonLED_605nm", led_data)
scene.collection.objects.link(led_obj)
led_obj.location = (0.0, -0.1035, 0.022)
# Spot default points -Z; rotate Rx(+90°) so -Z points +Y (straight at drywall Y=0)!
led_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Subtle cool-blue night room fill so the sculpted 3D obsidian dragon head is readable in night shots
fill_data = bpy.data.lights.new("NightRimFill", type="AREA")
fill_data.color = (0.65, 0.78, 1.0)
fill_data.energy = 4.5
fill_data.size = 0.8
fill_obj = bpy.data.objects.new("NightRimFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (0.35, -1.10, 0.55)

# Studio daylight key light (disabled in night shots, enabled in daylight/side shots)
day_data = bpy.data.lights.new("DaylightKey", type="AREA")
day_data.color = (1.0, 0.97, 0.93)
day_data.energy = 85.0
day_data.size = 1.2
day_obj = bpy.data.objects.new("DaylightKey", day_data)
scene.collection.objects.link(day_obj)
day_obj.location = (0.65, -1.25, 0.75)

day2_data = bpy.data.lights.new("DaylightSideFill", type="AREA")
day2_data.color = (0.85, 0.91, 1.0)
day2_data.energy = 38.0
day2_data.size = 1.0
day2_obj = bpy.data.objects.new("DaylightSideFill", day2_data)
scene.collection.objects.link(day2_obj)
day2_obj.location = (-0.85, -0.75, 0.30)

# Camera helper
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 38.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

aim(fill_obj, (0.0, -0.10, 0.02))
aim(day_obj, (0.0, -0.10, 0.02))
aim(day2_obj, (0.0, -0.10, 0.02))

def render_shot(fname, cam_loc, target, lens, led_on, day_on):
    cam_obj.location = Vector(cam_loc)
    cam_data.lens = lens
    aim(cam_obj, target)
    led_data.energy = 16.0 if led_on else 0.0
    fill_data.energy = 3.2 if (led_on and not day_on) else 0.0
    day_data.energy = 85.0 if day_on else 0.0
    day2_data.energy = 35.0 if day_on else 0.0
    bg.inputs["Strength"].default_value = 0.70 if day_on else 0.06
    scene.render.filepath = str(out_dir / fname)
    bpy.ops.render.render(write_still=True)

# 1. Straight-On Night View (Full Dragon + 3.2ft Glowing Wings on Wall!)
render_shot("_v1_front_night.png", (0.0, -1.28, 0.07), (0.0, 0.0, 0.07), 35.0, led_on=True, day_on=False)

# 2. Dramatic 3/4 Hero Night View (Shows full 245mm 3D depth + glowing wings, ZERO box on back!)
render_shot("_v2_3q_night.png", (0.62, -1.02, 0.02), (0.0, -0.05, 0.06), 34.0, led_on=True, day_on=False)

# 3. Straight-On Daylight View (LED OFF -> stealth front view!)
render_shot("_v3_front_day.png", (0.0, -0.78, 0.02), (0.0, -0.08, 0.01), 48.0, led_on=False, day_on=True)

# 4. Side Profile Studio View (Shows exact punched bat-wing neck holes behind jaws/horns!)
# Slightly turn LED dimly ON (3W) in daylight side shot so you can literally see the glowing holes tucked inside neck!
cam_obj.location = Vector((0.68, -0.18, 0.02))
cam_data.lens = 50.0
aim(cam_obj, (0.0, -0.11, 0.01))
led_data.energy = 2.5
fill_data.energy = 0.0
day_data.energy = 75.0
day2_data.energy = 30.0
bg.inputs["Strength"].default_value = 0.65
scene.render.filepath = str(out_dir / "_v4_side_profile.png")
bpy.ops.render.render(write_still=True)

print("ALL 4 CYCLES RENDERS DONE!", flush=True)
'''


def main() -> None:
    t0 = time.time()
    root = find_drive_root()
    work_dir = root / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust" / "04_Blender_Working"
    out_dir = work_dir / "v2_Punched_Neck_Test"
    v1_path = work_dir / "Dragon_Wing_Wall_Bust_v1.stl"
    v1_sha = hashlib.sha256(v1_path.read_bytes()).hexdigest()

    print("[1/3] Building full sculpted v1 dragon preview mesh with 1-LED punched neck...", flush=True)
    def _xform(v: np.ndarray) -> np.ndarray:
        out = np.empty_like(v)
        out[:, 0] = v[:, 0] * BUST_SCALE
        out[:, 1] = (v[:, 2] - RAW_Z_MID) * BUST_SCALE
        out[:, 2] = (RAW_Y_WALL_CUT - v[:, 1]) * BUST_SCALE
        return out

    dragon = load_stl_as_manifold(v1_path, transform_fn=_xform)
    # Laser-flat backplane Z >= 0
    dragon = dragon ^ extrude_2d_poly([(-180, -180), (180, -180), (180, 180), (-180, 180)], 0.0, 260.0)
    tm_d = man_to_trimesh(dragon)

    # Same 1-LED hollowed neck cavity + slide-in core passage + TRUE bat-wing ray-cones!
    cav = build_unified_hollow_cavity(tm_d, y_min=-10.0, y_max=57.0, z_min=44.0, z_max=114.2, shell_mm=SKIN_SHELL_MM)
    cutters = [
        cav,
        extrude_2d_poly([(-8.75, -8.25), (+8.75, -8.25), (+8.75, +6.50), (-8.75, +6.50)], -0.20, CORE_Z_TOP + Z_CLEAR),
        extrude_2d_poly([(-13.25, +5.50), (+13.25, +5.50), (+13.25, +35.25), (-13.25, +35.25)], -0.20, CORE_Z_TOP + Z_CLEAR),
        make_gothic_vault_box(-12.25, +12.25, -8.25, +18.25, -0.20, 34.5, roof_axis="x"),
        extrude_2d_poly([(-21.25, -8.25), (+21.25, -8.25), (+21.25, +42.25), (-21.25, +42.25)], -0.20, 4.05),
    ]
    polys_r = build_true_dragon_batwing_wall_polys(+1.0, 1.0)
    polys_l = build_true_dragon_batwing_wall_polys(-1.0, 1.0)
    cone_r = build_ray_cone_world(polys_r, (X_LED, Y_LED, Z_LED))
    cone_l = build_ray_cone_world(polys_l, (X_LED, Y_LED, Z_LED))
    clip_r = extrude_2d_poly([(11.0, -25.0), (120.0, -25.0), (120.0, 80.0), (11.0, 80.0)], 0.0, 106.5)
    clip_l = extrude_2d_poly([(-120.0, -25.0), (-11.0, -25.0), (-11.0, 80.0), (-120.0, 80.0)], 0.0, 106.5)
    cutters.extend([cone_r ^ clip_r, cone_l ^ clip_l])

    dragon_v2 = dragon - m3d.Manifold.batch_boolean(cutters, m3d.OpType.Add)
    stl_prev = out_dir / "_tmp_full_dragon_v2_preview.stl"
    aud = save_manifold_stl(dragon_v2, stl_prev, keep_largest_only=True, expect_islands=1)
    print(f"  -> Full dragon preview built in {time.time()-t0:.1f}s: {aud}", flush=True)

    # Verify v1 untouched
    os.chmod(v1_path, stat.S_IREAD)
    assert hashlib.sha256(v1_path.read_bytes()).hexdigest() == v1_sha

    print("[2/3] Launching Blender 5.2 Cycles 4-view hero render...", flush=True)
    tmp_py = out_dir / "_tmp_cycles_render.py"
    tmp_py.write_text(BLENDER_SCRIPT, encoding="utf-8")
    res = subprocess.run(
        [str(BLENDER_BIN), "--background", "--python", str(tmp_py), "--", str(out_dir)],
        capture_output=True, text=True, timeout=180,
    )
    print(res.stdout[-1200:] if res.stdout else "", flush=True)
    if res.returncode != 0:
        print(res.stderr[-1200:], flush=True)
        raise RuntimeError(f"Blender failed rc={res.returncode}")

    print("[3/3] Composing labeled 2x2 Full Dragon Hero Sheet...", flush=True)
    from PIL import Image, ImageDraw
    panels = [
        ("_v1_front_night.png",  "1. STRAIGHT-ON WALL VIEW (LED ON) - True Cycles Physical Shadows (~3.2 ft Span)"),
        ("_v2_3q_night.png",     "2. 3/4 ROOM VIEW (LED ON) - Full 245mm 3D Dragon Head, Zero Rear Boxes"),
        ("_v3_front_day.png",    "3. DAYLIGHT FRONT VIEW (LED OFF) - Side Cutouts Hidden Behind Jaws & Shoulders"),
        ("_v4_side_profile.png", "4. SIDE PROFILE VIEW - Punched Bat-Wing Holes Tucked Inside Neck Scales"),
    ]
    W, H = 960, 640
    sheet = Image.new("RGB", (W * 2 + 30, H * 2 + 90), (12, 14, 18))
    dr = ImageDraw.Draw(sheet)
    for idx, (fn, title) in enumerate(panels):
        r, c = divmod(idx, 2)
        im = Image.open(out_dir / fn).convert("RGB")
        x0, y0 = 10 + c * (W + 10), 40 + r * (H + 40)
        dr.text((x0 + 6, y0 - 24), title, fill=(238, 242, 248))
        sheet.paste(im, (x0, y0))
        (out_dir / fn).unlink(missing_ok=True)
    tmp_py.unlink(missing_ok=True)

    final_img = out_dir / "MW95v2_FullDragon_4View_HeroPreview.png"
    sheet.save(final_img)
    print(f"SAVED FULL DRAGON 4-VIEW CYCLES PREVIEW -> {final_img} in {time.time()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
