#!/usr/bin/env python3
"""
MW_264 Illustrated Word Assembly Manual Generator (`build_assembly_guide_docx.py`)
==================================================================================
Builds 7 studio-lit multi-color Blender 5.2 Cycles step-by-step assembly renders
straight from the verified `MW_264` CAD geometry (Matte Black, Matte Olive Drab,
Electric Cyan-Green Glow Diffusers, Desert Tan Clips/Feet, Ivory Mini Jesus,
Metallic Neodymium Magnets, and 3D LED Strip Routing Ribbon) and compiles them
into a clean, print-ready Microsoft Word `.docx` Assembly & Wiring Manual.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_tower as bt  # noqa: E402


# =============================================================================
# 1. EXPORT EXACT WORLD-SPACE ASSEMBLY COMPONENTS (FOR CLEAN STEP SCENES)
# =============================================================================
def _save_m(solid: mf.Manifold, path: Path) -> str:
    m = solid.to_mesh()
    tm = trimesh.Trimesh(vertices=m.vert_properties[:, :3], faces=m.tri_verts, process=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    tm.export(str(path))
    return str(path)


def _make_led_ribbon_path() -> mf.Manifold:
    """
    Visual 3D glowing LED strip ribbon showing exact single-strip routing:
      - Enters from right ESP32 bay -> lower arch -> U-loop on floor (LEDs 0..11)
      - Runs straight UP rear internal spine channel (LEDs 12..25)
      - Exits top-rear wire slot into rear of Halo Ring & loops 360 deg (LEDs 26..37)
    """
    segs = [
        # Right bay entry -> lower arch -> floor U-loop under glowing stair ramp
        bt.box(22.0, 38.0, -4.0, 4.0, 7.0, 10.5),
        bt.box(-18.0, 24.0, -18.0, -10.0, 4.2, 6.2),
        bt.box(-18.0, -10.0, -18.0, 26.0, 4.2, 6.2),
        bt.box(-18.0, 16.0, 18.0, 26.0, 4.2, 6.2),
        bt.box(-5.0, 5.0, 24.0, 33.5, 4.2, 10.0),
        # Vertical rear spine channel (Z=6..152 at Y=33.5)
        bt.box(-4.8, 4.8, 32.2, 34.8, 6.0, 152.0),
        # Rear crown feed -> up behind Halo stem
        bt.box(-2.6, 2.6, 33.0, 49.0, 150.0, 153.5),
        bt.box(-2.6, 2.6, 46.5, 49.5, 151.0, 178.0),
    ]
    # 360-deg LED loop tucked inside Halo rear channel (centered at X=0, Y=48.5, Z=202.0, R=24.0)
    halo_led = (
        bt.cyl_y(0.0, 46.5, 50.5, 202.0, 25.0, 48)
        - bt.cyl_y(0.0, 45.5, 51.5, 202.0, 22.8, 48)
    )
    segs.append(halo_led)
    return mf.Manifold.batch_boolean(segs, mf.OpType.Add)


def _make_sparkle_pcb_dummy() -> mf.Manifold:
    """Visual Sparkle Motion Mini (#6160) PCB model (30x20x3mm + USB-C port) seated inside Sled 02."""
    # In assembled world coords: Sled 02 sits at X=BAY_FLOOR_X (34.5), Y_ctr=+1.0, Z_ctr=26.0
    # PCB sits inside sled cavity near rear (+Y) USB-C edge!
    pcb = bt.box(38.5, 41.5, -4.0, 26.0, 16.0, 36.0)
    usbc = bt.box(40.0, 44.5, 25.5, 34.5, 21.5, 30.5)
    return pcb + usbc


def _make_magnets_tray() -> mf.Manifold:
    """4x Ø6x3mm neodymium magnets (2 on front Core + 2 on rear Tray) for Step 5 diagram."""
    mags = []
    for sx in (-1.0, 1.0):
        # Core front magnets (floating slightly proud so visible!)
        mags.append(bt.cyl_y(sx * 38.0, -bt.CORE_D / 2 - 4.0, -bt.CORE_D / 2 - 1.0, 12.0, 3.0, 32))
        # Tray rear magnets (floating behind exploded tray!)
        mags.append(bt.cyl_y(sx * 38.0, -bt.CORE_D / 2 - 22.0, -bt.CORE_D / 2 - 19.0, 12.0, 3.0, 32))
    return mf.Manifold.batch_boolean(mags, mf.OpType.Add)


def _make_magnets_topper() -> mf.Manifold:
    """2x Ø6x3mm neodymium magnets (1 in Core octagonal socket + 1 under Mini Jesus) for Step 4 diagram."""
    m1 = bt.cyl_z(0.0, bt.TOPPER_CY, bt.CORE_H + 3.0, bt.CORE_H + 6.0, 3.0, 32)
    m2 = bt.cyl_z(0.0, bt.TOPPER_CY, bt.CORE_H + 22.0, bt.CORE_H + 25.0, 3.0, 32)
    return m1 + m2


def export_step_parts(tmp_dir: Path, model_root: Path) -> Dict[str, str]:
    """Build exact world-space STLs for every individual component so Blender can animate/explode any step!"""
    core = bt.build_tower_core_black(stamp_mark=True)
    sled_sparkle = bt.build_esp32_sled_sparkle_mini()
    crown = bt.build_top_battlement_crown_olive()
    tray = bt.build_front_dice_tray_olive()
    panels = bt.build_armor_panels_olive()
    ramp = bt.build_glowing_stair_baffle_exit()
    baffle_mid = bt.build_glowing_baffle(is_upper=False)
    baffle_up = bt.build_glowing_baffle(is_upper=True)
    halo = bt.build_glowing_halo_diffuser_ring()
    tray_liner = bt.build_tray_glow_accent_liner()
    turret_gasket = bt.build_turret_rim_glow_gasket()
    clip_tan = bt.build_tactical_latch_clip_tan()
    foot_tan = bt.build_corner_bumper_foot_tan()

    # Exact assembled world coordinates (identical to build_tower.py zero-clash audit!)
    crown_asm = crown.translate([0.0, 0.0, 138.0])
    tray_asm = tray.translate([0.0, -bt.CORE_D / 2, 0.0])
    liner_asm = tray_liner.translate([0.0, -bt.CORE_D / 2, bt.TRAY_FLOOR])
    gasket_asm = turret_gasket.translate([0.0, 0.0, 138.0 + 23.0])
    cupola_asm = panels["12_Blank_Cupola_Topper_Olive"].translate([0.0, bt.TOPPER_CY, bt.CORE_H - bt.TOPPER_DEPTH + 0.3])
    sled_asm = sled_sparkle.rotate([90.0, 0.0, 90.0]).translate(
        [bt.BAY_FLOOR_X, 0.5 * (bt.BAY_Y0 + bt.BAY_Y1), 0.5 * (bt.BAY_Z0 + bt.BAY_Z1)]
    )
    halo_asm = halo.rotate([90.0, 0.0, 180.0]).translate([0.0, 42.2, 202.0])

    p_front = panels["09_Armor_Front_Upper_Panel_Olive"].rotate([90.0, 0.0, 0.0]).translate(
        [0.0, -bt.CORE_D / 2 + bt.POCKET_DEPTH, 0.5 * (bt.UPPER_Z0 + bt.UPPER_Z1)]
    )
    p_rear = panels["10_Armor_Rear_Panel_Olive"].rotate([-90.0, 0.0, 0.0]).translate(
        [0.0, bt.CORE_D / 2 - bt.POCKET_DEPTH, 0.5 * (bt.UPPER_Z0 + bt.UPPER_Z1)]
    )
    p_left = panels["07_Armor_Side_Panel_Left_Olive"].rotate([90.0, 0.0, -90.0]).translate(
        [-bt.CORE_W / 2 + bt.POCKET_DEPTH, 0.0, 0.5 * (bt.UPPER_Z0 + bt.UPPER_Z1)]
    )
    p_right = panels["08_Armor_Side_Panel_Right_Upper_Olive"].rotate([90.0, 0.0, 90.0]).translate(
        [bt.CORE_W / 2 - bt.POCKET_DEPTH, 0.0, 0.5 * (bt.UPPER_Z0 + bt.UPPER_Z1)]
    )
    p_left_lo = panels["07B_Armor_Side_Panel_Left_Lower_Olive"].rotate([90.0, 0.0, -90.0]).translate(
        [-bt.CORE_W / 2 + bt.POCKET_DEPTH, 0.0, 0.5 * (bt.LOWER_Z0 + bt.LOWER_Z1)]
    )
    p_rear_lo = panels["10B_Armor_Rear_Panel_Lower_Olive"].rotate([-90.0, 0.0, 0.0]).translate(
        [0.0, bt.CORE_D / 2 - bt.POCKET_DEPTH, 0.5 * (bt.LOWER_Z0 + bt.LOWER_Z1)]
    )

    # Group clips by face so we can explode them cleanly outward along their exact insertion axis!
    clips_f, clips_r, clips_l, clips_rt = [], [], [], []
    for z_seam in (54.0, 135.0):
        for offset in bt.CLIP_XS:
            clips_f.append(clip_tan.rotate([-90.0, 0.0, 0.0]).translate([offset, -bt.CORE_D / 2 - 2.4, z_seam]))
            clips_r.append(clip_tan.rotate([90.0, 0.0, 0.0]).translate([offset, bt.CORE_D / 2 + 2.4, z_seam]))
            clips_l.append(clip_tan.rotate([-90.0, 0.0, -90.0]).translate([-bt.CORE_W / 2 - 2.4, offset, z_seam]))
            clips_rt.append(clip_tan.rotate([-90.0, 0.0, 90.0]).translate([bt.CORE_W / 2 + 2.4, offset, z_seam]))
    feet_all = mf.Manifold.batch_boolean([foot_tan.rotate([0.0, 0.0, a]) for a in (0.0, 90.0, 180.0, 270.0)], mf.OpType.Add)

    paths: Dict[str, str] = {
        "core": _save_m(core, tmp_dir / "core.stl"),
        "sled": _save_m(sled_asm, tmp_dir / "sled.stl"),
        "pcb": _save_m(_make_sparkle_pcb_dummy(), tmp_dir / "pcb.stl"),
        "led_ribbon": _save_m(_make_led_ribbon_path(), tmp_dir / "led_ribbon.stl"),
        "crown": _save_m(crown_asm, tmp_dir / "crown.stl"),
        "tray": _save_m(tray_asm, tmp_dir / "tray.stl"),
        "liner": _save_m(liner_asm, tmp_dir / "liner.stl"),
        "gasket": _save_m(gasket_asm, tmp_dir / "gasket.stl"),
        "halo": _save_m(halo_asm, tmp_dir / "halo.stl"),
        "ramp": _save_m(ramp, tmp_dir / "ramp.stl"),
        "baffle_mid": _save_m(baffle_mid, tmp_dir / "baffle_mid.stl"),
        "baffle_up": _save_m(baffle_up, tmp_dir / "baffle_up.stl"),
        "p_front": _save_m(p_front, tmp_dir / "p_front.stl"),
        "p_rear": _save_m(p_rear, tmp_dir / "p_rear.stl"),
        "p_left": _save_m(p_left, tmp_dir / "p_left.stl"),
        "p_right": _save_m(p_right, tmp_dir / "p_right.stl"),
        "p_left_lo": _save_m(p_left_lo, tmp_dir / "p_left_lo.stl"),
        "p_rear_lo": _save_m(p_rear_lo, tmp_dir / "p_rear_lo.stl"),
        "cupola": _save_m(cupola_asm, tmp_dir / "cupola.stl"),
        "clips_f": _save_m(mf.Manifold.batch_boolean(clips_f, mf.OpType.Add), tmp_dir / "clips_f.stl"),
        "clips_r": _save_m(mf.Manifold.batch_boolean(clips_r, mf.OpType.Add), tmp_dir / "clips_r.stl"),
        "clips_l": _save_m(mf.Manifold.batch_boolean(clips_l, mf.OpType.Add), tmp_dir / "clips_l.stl"),
        "clips_rt": _save_m(mf.Manifold.batch_boolean(clips_rt, mf.OpType.Add), tmp_dir / "clips_rt.stl"),
        "feet": _save_m(feet_all, tmp_dir / "feet.stl"),
        "mags_tray": _save_m(_make_magnets_tray(), tmp_dir / "mags_tray.stl"),
        "mags_topper": _save_m(_make_magnets_topper(), tmp_dir / "mags_topper.stl"),
        "mini_jesus": str(model_root / "_assembly_preview_stls" / "asm_mini_jesus.stl"),
    }
    return paths


# =============================================================================
# 2. BLENDER 5.2 CYCLES OPTIX ILLUSTRATED STEP-RENDERER (1 SESSION = ALL 7 VIEWS!)
# =============================================================================
_BLENDER_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
cfg = json.loads(open(argv[0], "r", encoding="utf-8").read())
parts = cfg["parts"]
out_dir = cfg["out_dir"]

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

scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1400
scene.render.resolution_y = 980
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

# Clean crisp light-studio manual backdrop (prints & reads beautifully in Word!)
world = bpy.data.worlds.new("StudioManual")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
bg = wn.get("Background")
bg.inputs[0].default_value = (0.83, 0.86, 0.895, 1.0)
bg.inputs[1].default_value = 0.78

def make_mat(name, rgba, rough=0.45, metal=0.0, emit_rgba=None, emit_str=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit_rgba is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
    return m

MATS = {
    "black": make_mat("MatteBlack", (0.065, 0.072, 0.085, 1.0), rough=0.46),
    "black_xray": make_mat("BlackXRay", (0.14, 0.16, 0.19, 1.0), rough=0.35, alpha=0.34),
    "olive": make_mat("MatteOlive", (0.20, 0.26, 0.14, 1.0), rough=0.50),
    "tan": make_mat("DesertTan", (0.64, 0.54, 0.37, 1.0), rough=0.48),
    "glow": make_mat("CyanGlowDiffuser", (0.14, 0.88, 0.74, 1.0), rough=0.28, emit_rgba=(0.08, 0.90, 0.76, 1.0), emit_str=1.25),
    "led": make_mat("LEDRibbon", (1.0, 0.42, 0.04, 1.0), rough=0.25, emit_rgba=(1.0, 0.38, 0.03, 1.0), emit_str=3.4),
    "pcb": make_mat("SparklePCB", (0.03, 0.22, 0.46, 1.0), rough=0.25, metal=0.2, emit_rgba=(0.08, 0.45, 1.0, 1.0), emit_str=0.65),
    "ivory": make_mat("IvoryMiniJesus", (0.76, 0.66, 0.52, 1.0), rough=0.44),
    "magnet": make_mat("NeoMagnet", (0.52, 0.58, 0.66, 1.0), rough=0.14, metal=0.96),
    "floor": make_mat("StudioFloor", (0.95, 0.96, 0.97, 1.0), rough=0.75),
}

# Subtle bright studio floor
bpy.ops.mesh.primitive_plane_add(size=2500.0, location=(0.0, 0.0, -0.05))
fl = bpy.context.active_object
fl.data.materials.append(MATS["floor"])
fl.is_shadow_catcher = True

# 3-point clean technical-manual lighting
def add_area(name, loc, target, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    d = Vector(target) - lo.location
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return lo

add_area("Key", (240, -300, 340), (0, -20, 95), 42000, 260, (1.0, 0.98, 0.95))
add_area("Fill", (-280, -180, 220), (0, -20, 95), 22000, 320, (0.90, 0.95, 1.0))
add_area("Rim", (40, 320, 280), (0, 0, 100), 28000, 260, (0.94, 0.98, 1.0))

# Camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 58.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

# Import every STL once and store its base object
objs = {}
for key, path in parts.items():
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.active_object
    ob.name = key
    objs[key] = ob

def aim_camera(az_deg, el_deg, focus_pt, dist):
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    # az=0 looks from -Y toward +Y (FRONT view!), +az rotates toward +X (right side!)
    fx, fy, fz = focus_pt
    cx = fx + dist * math.cos(el) * math.sin(az)
    cy = fy - dist * math.cos(el) * math.cos(az)
    cz = fz + dist * math.sin(el)
    cam.location = Vector((cx, cy, cz))
    cam.rotation_euler = (Vector(focus_pt) - cam.location).to_track_quat("-Z", "Y").to_euler()

def render_shot(filename, show_spec, az_deg, el_deg, focus_pt, dist, lens=58.0):
    cam.data.lens = lens
    for k, ob in objs.items():
        if k in show_spec:
            mat_key, offset = show_spec[k]
            ob.hide_render = False
            ob.hide_viewport = False
            ob.location = Vector(offset)
            ob.data.materials.clear()
            ob.data.materials.append(MATS[mat_key])
        else:
            ob.hide_render = True
            ob.hide_viewport = True
    aim_camera(az_deg, el_deg, focus_pt, dist)
    scene.render.filepath = out_dir + "/" + filename
    bpy.ops.render.render(write_still=True)

# -----------------------------------------------------------------------------
# SHOT 0: HERO ASSEMBLED (Front-Right 3/4 showing full kit, Tray, ESP32 Bay & Mini Jesus!)
# -----------------------------------------------------------------------------
full_asm = {
    "core": ("black", (0, 0, 0)),
    "sled": ("black", (0, 0, 0)),
    "pcb": ("pcb", (0, 0, 0)),
    "crown": ("olive", (0, 0, 0)),
    "tray": ("olive", (0, 0, 0)),
    "liner": ("glow", (0, 0, 0)),
    "gasket": ("glow", (0, 0, 0)),
    "halo": ("glow", (0, 0, 0)),
    "ramp": ("glow", (0, 0, 0)),
    "baffle_mid": ("glow", (0, 0, 0)),
    "baffle_up": ("glow", (0, 0, 0)),
    "p_front": ("olive", (0, 0, 0)),
    "p_rear": ("olive", (0, 0, 0)),
    "p_left": ("olive", (0, 0, 0)),
    "p_right": ("olive", (0, 0, 0)),
    "p_left_lo": ("olive", (0, 0, 0)),
    "p_rear_lo": ("olive", (0, 0, 0)),
    "clips_f": ("tan", (0, 0, 0)),
    "clips_r": ("tan", (0, 0, 0)),
    "clips_l": ("tan", (0, 0, 0)),
    "clips_rt": ("tan", (0, 0, 0)),
    "feet": ("tan", (0, 0, 0)),
    "mini_jesus": ("ivory", (0, 0, 0)),
}
render_shot("step0_hero_assembled.png", full_asm, az_deg=36.0, el_deg=23.0, focus_pt=(0, -24, 114), dist=650.0)

# -----------------------------------------------------------------------------
# SHOT 1: COMPLETE EXPLODED ASSEMBLY OVERVIEW
# -----------------------------------------------------------------------------
exploded = {
    "core": ("black", (0, 0, 0)),
    "sled": ("black", (46, 0, 0)),
    "pcb": ("pcb", (68, 0, 0)),
    "crown": ("olive", (0, 0, 44)),
    "gasket": ("glow", (0, 0, 74)),
    "halo": ("glow", (0, 22, 92)),
    "mini_jesus": ("ivory", (0, 0, 108)),
    "tray": ("olive", (0, -64, 0)),
    "liner": ("glow", (0, -64, 34)),
    "ramp": ("glow", (0, -34, 0)),
    "baffle_mid": ("glow", (-46, 0, 0)),
    "baffle_up": ("glow", (46, 0, 0)),
    "p_front": ("olive", (0, -44, 0)),
    "p_rear": ("olive", (0, 44, 0)),
    "p_left": ("olive", (-72, 0, 0)),
    "p_right": ("olive", (72, 0, 0)),
    "p_left_lo": ("olive", (-48, 0, 0)),
    "p_rear_lo": ("olive", (0, 44, 0)),
    "clips_f": ("tan", (0, -68, 0)),
    "clips_rt": ("tan", (96, 0, 0)),
    "clips_l": ("tan", (-96, 0, 0)),
    "feet": ("tan", (0, 0, -18)),
}
render_shot("step1_exploded_overview.png", exploded, az_deg=40.0, el_deg=24.0, focus_pt=(0, -14, 136), dist=950.0)

# -----------------------------------------------------------------------------
# SHOT 2: STEP 1 & 2 - LED STRIP ROUTING & EXPOSED ESP32 SLED (Rear-Right X-Ray!)
# -----------------------------------------------------------------------------
step_led = {
    "core": ("black_xray", (0, 0, 0)),
    "led_ribbon": ("led", (0, 0, 0)),
    "sled": ("black", (28, 0, 0)),
    "pcb": ("pcb", (50, 0, 0)),
    "halo": ("glow", (0, 0, 0)),
}
render_shot("step2_led_and_esp32.png", step_led, az_deg=126.0, el_deg=21.0, focus_pt=(10, 6, 114), dist=610.0)

# -----------------------------------------------------------------------------
# SHOT 3: STEP 3 - INTERNAL BAFFLES & GLOWING 5-STEP EXIT STAIRCASE
# -----------------------------------------------------------------------------
step_baffles = {
    "core": ("black_xray", (0, 0, 0)),
    "baffle_up": ("glow", (0, 0, 0)),
    "baffle_mid": ("glow", (0, 0, 0)),
    "ramp": ("glow", (0, -34, 0)),
    "led_ribbon": ("led", (0, 0, 0)),
    "sled": ("black", (0, 0, 0)),
    "pcb": ("pcb", (0, 0, 0)),
}
render_shot("step3_baffles_install.png", step_baffles, az_deg=44.0, el_deg=19.0, focus_pt=(0, -14, 74), dist=495.0)

# -----------------------------------------------------------------------------
# SHOT 4: STEP 4 - OLIVE ARMOR PANELS, CROWN & DESERT TAN CLIPS / FEET
# -----------------------------------------------------------------------------
step_armor = {
    "core": ("black", (0, 0, 0)),
    "sled": ("black", (0, 0, 0)),
    "pcb": ("pcb", (0, 0, 0)),
    "ramp": ("glow", (0, 0, 0)),
    "baffle_mid": ("glow", (0, 0, 0)),
    "baffle_up": ("glow", (0, 0, 0)),
    "crown": ("olive", (0, 0, 34)),
    "p_front": ("olive", (0, -26, 0)),
    "p_right": ("olive", (28, 0, 0)),
    "p_left": ("olive", (-28, 0, 0)),
    "p_left_lo": ("olive", (-28, 0, 0)),
    "p_rear": ("olive", (0, 26, 0)),
    "p_rear_lo": ("olive", (0, 26, 0)),
    "clips_f": ("tan", (0, -48, 0)),
    "clips_rt": ("tan", (50, 0, 0)),
    "clips_l": ("tan", (-50, 0, 0)),
    "feet": ("tan", (0, 0, -14)),
}
render_shot("step4_armor_crown_clips.png", step_armor, az_deg=38.0, el_deg=23.0, focus_pt=(0, 0, 96), dist=650.0)

# -----------------------------------------------------------------------------
# SHOT 5: STEP 5 - TOP RIM GASKET, NEON HALO & MAGNETIC MINI JESUS TOPPER
# -----------------------------------------------------------------------------
step_top = {
    "core": ("black", (0, 0, 0)),
    "crown": ("olive", (0, 0, 0)),
    "p_front": ("olive", (0, 0, 0)),
    "p_right": ("olive", (0, 0, 0)),
    "p_left": ("olive", (0, 0, 0)),
    "p_rear": ("olive", (0, 0, 0)),
    "clips_f": ("tan", (0, 0, 0)),
    "clips_rt": ("tan", (0, 0, 0)),
    "clips_l": ("tan", (0, 0, 0)),
    "gasket": ("glow", (0, 0, 22)),
    "halo": ("glow", (0, 0, 38)),
    "mags_topper": ("magnet", (0, 0, 0)),
    "mini_jesus": ("ivory", (0, 0, 44)),
    "cupola": ("olive", (72, -16, 12)),
}
render_shot("step5_top_halo_jesus.png", step_top, az_deg=28.0, el_deg=21.0, focus_pt=(14, 6, 206), dist=475.0)

# -----------------------------------------------------------------------------
# SHOT 6: STEP 6 - DETACHABLE MAGNETIC DICE TRAY & GLOW LINER
# -----------------------------------------------------------------------------
step_tray = {
    "core": ("black", (0, 0, 0)),
    "sled": ("black", (0, 0, 0)),
    "pcb": ("pcb", (0, 0, 0)),
    "ramp": ("glow", (0, 0, 0)),
    "p_front": ("olive", (0, 0, 0)),
    "p_right": ("olive", (0, 0, 0)),
    "p_left": ("olive", (0, 0, 0)),
    "p_left_lo": ("olive", (0, 0, 0)),
    "clips_f": ("tan", (0, 0, 0)),
    "clips_rt": ("tan", (0, 0, 0)),
    "feet": ("tan", (0, 0, 0)),
    "mags_tray": ("magnet", (0, 0, 0)),
    "tray": ("olive", (0, -34, 0)),
    "liner": ("glow", (0, -34, 34)),
}
render_shot("step6_magnetic_tray.png", step_tray, az_deg=34.0, el_deg=25.0, focus_pt=(0, -76, 42), dist=445.0)
print("BLENDER_ALL_7_RENDERS_OK")
'''


# =============================================================================
# 3. ANNOTATE RENDERS WITH CRISP TITLE BARS & STEP CALLOUT FOOTERS (PILLOW)
# =============================================================================
def annotate_diagram(in_png: Path, out_png: Path, badge: str, title: str, callouts: List[str]) -> Path:
    im = Image.open(in_png).convert("RGB")
    W, H = im.size
    header_h = 74
    footer_h = 92
    canvas = Image.new("RGB", (W, H + header_h + footer_h), (245, 247, 250))
    canvas.paste(im, (0, header_h))
    draw = ImageDraw.Draw(canvas)

    try:
        f_badge = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 22)
    except Exception:
        f_badge = f_title = f_sub = ImageFont.load_default()

    # Dark tactical slate top bar
    draw.rectangle([0, 0, W, header_h], fill=(24, 31, 38))
    # Bright cyan-emerald left badge pill
    bw = int(draw.textlength(badge, font=f_badge)) + 34
    draw.rounded_rectangle([18, 14, 18 + bw, header_h - 14], radius=8, fill=(22, 184, 152))
    draw.text((35, 20), badge, fill=(14, 22, 26), font=f_badge)
    draw.text((34 + bw, 18), title, fill=(244, 247, 250), font=f_title)

    # Clean bottom callout strip
    draw.rectangle([0, H + header_h, W, H + header_h + footer_h], fill=(234, 239, 244))
    draw.line([(0, H + header_h), (W, H + header_h)], fill=(22, 184, 152), width=3)
    y_txt = H + header_h + 14
    for line in callouts[:2]:
        draw.text((24, y_txt), line, fill=(30, 38, 46), font=f_sub)
        y_txt += 34

    # Thin outer border
    draw.rectangle([0, 0, W - 1, H + header_h + footer_h - 1], outline=(195, 205, 215), width=2)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, quality=95)
    return out_png


# =============================================================================
# 4. BUILD ILLUSTRATED MICROSOFT WORD ASSEMBLY MANUAL (.DOCX)
# =============================================================================
def build_word_document(render_map: Dict[str, Path], out_docx: Path) -> Path:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

    # Base typography
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0x22, 0x29, 0x33)

    DARK_SLATE = "181F26"
    OLIVE_HEX = "485736"
    CYAN_HEX = "16B898"
    LIGHT_BG = "F2F5F8"
    ALT_ROW = "F7FAFC"
    BORDER_HEX = "CBD5E1"

    def set_cell_shading(cell, fill_hex: str) -> None:
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

    def set_cell_margins(cell, top=90, bottom=90, left=130, right=130) -> None:
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement("w:tcMar")
        for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            node = OxmlElement(f"w:{m}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tcMar.append(node)
        tcPr.append(tcMar)

    def style_table_borders(tbl, color=BORDER_HEX) -> None:
        tblPr = tbl._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
        tblPr.append(borders)

    def add_section_heading(step_label: str, title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        pPr = p._p.get_or_add_pPr()
        pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="{CYAN_HEX}"/></w:pBdr>'))
        r1 = p.add_run(f"{step_label}  ")
        r1.bold = True
        r1.font.size = Pt(13)
        r1.font.color.rgb = RGBColor(0x0E, 0x8F, 0x76)
        r2 = p.add_run(title)
        r2.bold = True
        r2.font.size = Pt(13.5)
        r2.font.color.rgb = RGBColor(0x18, 0x1F, 0x26)

    def add_callout_box(title: str, body: str, fill_hex: str = LIGHT_BG, accent_hex: str = CYAN_HEX) -> None:
        t = doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = t.cell(0, 0)
        set_cell_shading(cell, fill_hex)
        set_cell_margins(cell, top=110, bottom=110, left=180, right=150)
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{accent_hex}"/>'
                f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
                f"</w:tcBorders>"
            )
        )
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r1 = p.add_run(title + " ")
        r1.bold = True
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(0x18, 0x1F, 0x26)
        r2 = p.add_run(body)
        r2.font.size = Pt(10)
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    def add_bullet(lead: str, text: str) -> None:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3)
        r1 = p.add_run(lead)
        r1.bold = True
        r2 = p.add_run(text)

    def add_figure(img_path: Path, width_in: float = 6.5) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(8)
        run = p.add_run()
        run.add_picture(str(img_path), width=Inches(width_in))

    def add_styled_table(headers: List[str], rows: List[List[str]], col_widths: List[float]) -> None:
        t = doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        style_table_borders(t)
        for j, h in enumerate(headers):
            c = t.cell(0, j)
            c.width = Inches(col_widths[j])
            set_cell_shading(c, DARK_SLATE)
            set_cell_margins(c, top=90, bottom=90, left=100, right=100)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(h)
            r.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                c = t.cell(i + 1, j)
                c.width = Inches(col_widths[j])
                if i % 2 == 1:
                    set_cell_shading(c, ALT_ROW)
                set_cell_margins(c, top=75, bottom=75, left=100, right=100)
                p = c.paragraphs[0]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(val)
                r.font.size = Pt(9.5)
                if j == 0:
                    r.bold = True
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    # =========================================================================
    # COVER BANNER & HERO ASSEMBLY RENDER
    # =========================================================================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, DARK_SLATE)
    set_cell_margins(bc, top=180, bottom=180, left=220, right=220)
    bp1 = bc.paragraphs[0]
    bp1.paragraph_format.space_after = Pt(3)
    br_tag = bp1.add_run("MW_264  |  @CosplayDad3D FOUNDRY ILLUSTRATED BUILD MANUAL")
    br_tag.bold = True
    br_tag.font.size = Pt(10)
    br_tag.font.color.rgb = RGBColor(0x38, 0xE8, 0xC4)

    bp2 = bc.add_paragraph()
    bp2.paragraph_format.space_before = Pt(0)
    bp2.paragraph_format.space_after = Pt(4)
    br_title = bp2.add_run("No-AMS ESP32 Glow Tactical Mini Jesus Dice Tower")
    br_title.bold = True
    br_title.font.size = Pt(20)
    br_title.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    bp3 = bc.add_paragraph()
    bp3.paragraph_format.space_before = Pt(0)
    bp3.paragraph_format.space_after = Pt(0)
    br_sub = bp3.add_run(
        "Complete Snap-Fit Assembly, Magnet Polarity Guide, Sparkle Motion Mini (#6160) Wiring & 7-Mode Firmware Reference"
    )
    br_sub.font.size = Pt(10.5)
    br_sub.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    add_figure(render_map["step0"], width_in=6.55)

    add_callout_box(
        "BEFORE YOU START:",
        "Route and test the 38-LED WS2812B strip and Sparkle Motion Mini BEFORE snapping on the Olive armor panels "
        "and Desert Tan clips! Double-check magnet attraction polarity before pressing any Ø6x3 mm magnet into place.",
        fill_hex="ECFDF5",
        accent_hex=CYAN_HEX,
    )

    # Parts & Hardware BOM Table
    add_section_heading("BOM", "Printed Parts & Hardware Checklist")
    add_styled_table(
        ["Plate / Group", "Printed Parts Included", "Material / Notes"],
        [
            ["Plate 1 (Black)", "01_Tower_Core_Chassis_Black + 02_ESP32_Sled_SparkleMini_Black", "Matte Black PLA (delete sled 03 if using Sparkle Mini)"],
            ["Plate 2 (Olive)", "05_Battlement_Crown, 06_Dice_Tray, 07/07B Left, 08 Right, 10B Rear Lower", "Matte Olive Drab PLA (0 supports)"],
            ["Plate 3 (Olive)", "09 Front Upper (3 bars), 10 Rear Upper (vents), 11 Blank Bay, 12 D20 Cupola", "Matte Olive Drab PLA (11 & 12 are optional swaps)"],
            ["Plate 4 (Diffuser)", "13 Stair Ramp, 14 Mid Baffle, 15 Upper Baffle, 16 Halo, 17 Tray Liner, 18 Rim Gasket", "Clear PETG or Matte White / GITD PLA (4 walls, 0% infill)"],
            ["Plate 5 (Tan)", "16x 19_Tactical_Latch_Clip_Tan + 4x 20_Corner_Bumper_Foot_Tan", "Matte Desert Tan PLA (4mm brim)"],
            ["Plate 6 (Topper)", "21_Tactical_Mini_Jesus_Topper (keyed octagonal magnetic base)", "Ivory / Bone / Olive PLA (0.16mm, tree supports)"],
            ["Hardware & LEDs", "1x Sparkle Motion Mini #6160, 38 LEDs (~63cm) 5V WS2812B 60/m strip, 6x Ø6x3mm magnets, USB-C cable", "Optional: SW-420 vibration sensor on Pad 27 + GND for auto Nat-20 roll flash"],
        ],
        [1.35, 3.05, 2.50],
    )

    doc.add_page_break()

    # =========================================================================
    # EXPLODED OVERVIEW PAGE
    # =========================================================================
    add_section_heading("OVERVIEW", "Complete Exploded Assembly Map")
    add_figure(render_map["step1"], width_in=6.65)
    add_callout_box(
        "ZERO-GLUE SNAP ARCHITECTURE:",
        "Every Olive armor panel nests into a recessed pocket on the Black Core and is pinned in place by 16 Desert Tan "
        "H-clips straddling the Mid Belt and Top Crown Belt. Leave the Rear Upper panel clips dry so you can pop the "
        "rear panel off anytime for LED maintenance!",
        fill_hex=LIGHT_BG,
        accent_hex=OLIVE_HEX,
    )

    doc.add_page_break()

    # =========================================================================
    # STEP 1 & 2: LED STRIP ROUTING & EXPOSED ESP32 SLED
    # =========================================================================
    add_section_heading("STEPS 1 & 2", "Flash ESP32, Route 38-LED Strip & Seat Sparkle Motion Mini")
    add_figure(render_map["step2"], width_in=6.55)

    add_styled_table(
        ["LED Strip Pad", "Sparkle Motion Mini (#6160)", "30-Pin DevKit (#define USE_GENERIC_DEVKIT)", "Notes"],
        [
            ["+5V (Red)", "Pad 5V", "5V / VIN", "DC 5V WS2812B ONLY (never 12V!)"],
            ["Din (Green)", "Pad 33 (5V level-shifted)", "GPIO 13", "Follow arrow direction on LED strip"],
            ["GND (White/Blk)", "Pad GND", "GND", "Common ground"],
            ["Roll Sensor (Opt.)", "Pad 27 <-> GND", "GPIO 27 <-> GND", "Optional SW-420 vibration / tilt switch"],
        ],
        [1.25, 1.85, 2.00, 1.80],
    )

    add_bullet("Flash & Bench-Test First: ", "Open MW_264_Tactical_Mini_Jesus_Dice_Tower_ESP32.ino in Arduino IDE, select Board 'Adafruit Feather ESP32 V2', install FastLED, and upload. Plug in USB-C to verify all 38 LEDs light up before threading.")
    add_bullet("Orient the Black Core (01): ", "Front = large Dice Exit Arch + triangular bottom keyway. Right Side = deep Exposed ESP32 Tech Bay with open rear-right USB-C corner cutout. Rear = vertical 11.6 mm recessed LED channel running up the inside back wall.")
    add_bullet("Thread LEDs 0-11 (Stair Light-Box): ", "Feed the strip from the right ESP32 bay through the lower arched wire pass-through and stick/coil 12 LEDs in a U-loop on the inner floor (around the stamped COSPLAY / DAD 3D shield) facing UP.")
    add_bullet("Run LEDs 12-25 (Rear Spine): ", "Peel and stick 14 LEDs straight UP the vertical channel on the inside back wall (facing forward so they backlight both internal baffles through the front and side windows).")
    add_bullet("Leave LEDs 26-37 (Halo Tail): ", "Pass the top 12 LEDs straight out the top-rear wire slot behind the topper bridge. You will curl these into the rear channel of the Halo Ring in Step 5.")
    add_bullet("Seat Sled 02: ", "Drop the Sparkle Motion Mini into 02_ESP32_Sled_SparkleMini_Black facing OUTWARD (USB-C aligned to the open end notch, '0' button accessible), tuck slack wires through the left slot, and press the sled into the right tech bay with USB-C pointing REAR.")

    doc.add_page_break()

    # =========================================================================
    # STEP 3: INTERNAL BAFFLES & GLOWING 5-STEP STAIR RAMP
    # =========================================================================
    add_section_heading("STEP 3", "Install the 3 Internal Glowing Baffles & Exit Staircase")
    add_figure(render_map["step3"], width_in=6.55)

    add_bullet("Install BEFORE Armor Panels: ", "Keep all 4 side/front/rear windows open so you have easy finger access inside the 64 x 64 mm dice shaft.")
    add_bullet("Upper Baffle (15_Glowing_Baffle_Upper_Glow): ", "Smooth flat rolling face UP, hollow light-diffusing pocket DOWN. Slide its twin side tabs into the FRONT-LEFT & FRONT-RIGHT 45-degree dado slots so it slopes downward from FRONT toward REAR.")
    add_bullet("Mid Baffle (14_Glowing_Baffle_Mid_Glow): ", "Smooth flat rolling face UP, hollow underside DOWN. Slide its twin side tabs into the REAR-LEFT & REAR-RIGHT 45-degree dado slots so it slopes downward from REAR toward FRONT.")
    add_bullet("5-Step Glowing Exit Staircase (13_Glowing_Stair_Baffle_Exit_Glow): ", "Slide straight in through the Front Dice Exit Arch directly over the floor LEDs (0-11) until its flat rear wall bottoms out against the back shaft wall (lowest step facing out the front arch).")

    doc.add_page_break()

    # =========================================================================
    # STEP 4: OLIVE ARMOR PANELS, CROWN & DESERT TAN CLIPS
    # =========================================================================
    add_section_heading("STEP 4", "Snap On Olive Armor Panels, Battlement Crown & Tan Clips")
    add_figure(render_map["step4"], width_in=6.55)

    add_bullet("4 Upper Armored Window Panels (flat backs inward, hex-bolt bezels outward): ", "09 (3 vertical bars) goes on FRONT; 07 (4 bars) goes on LEFT; 08 (4 bars) goes on RIGHT above the ESP32 bay; 10 (4 horizontal louver vents) goes on REAR.")
    add_bullet("2 Lower Solid Armor Panels (clip notches at the TOP): ", "07B (3 vertical grooves) snaps into the LEFT lower bay; 10B (4 vertical grooves) snaps into the REAR lower bay.")
    add_bullet("Top Picatinny Battlement Crown (05): ", "Drop straight down over the stepped upper tenon of the Black Core. Orient the rectangular Halo mounting socket to the REAR (directly behind the topper bridge) and pass the 12-LED Halo tail up through the Crown's rear wire slot.")
    add_bullet("Pin Everything with 16x Desert Tan H-Clips (19): ", "Press 2 clips per horizontal seam across all 4 sides at the Mid Belt (Z=54 mm) and Top Crown Belt (Z=135 mm) with the grooved armor cap facing OUT. Leave the Rear Upper panel clips dry for future LED access; a tiny dot of CA glue on any loose peg tip locks permanent panels tight.")
    add_bullet("4x Desert Tan Corner Bumper Feet (20): ", "Press each angled registration peg into the 4 bottom chamfered corner bores of the Black Core (tiny dab of CA glue optional).")

    doc.add_page_break()

    # =========================================================================
    # STEP 5: TOP RIM GASKET, NEON HALO & TACTICAL MINI JESUS TOPPER
    # =========================================================================
    add_section_heading("STEP 5", "Install Rim Gasket, Neon Halo & Magnetic Tactical Mini Jesus")
    add_figure(render_map["step5"], width_in=6.55)

    add_bullet("Turret Rim Glow Gasket (18): ", "Drop flush into the inner top perimeter groove of the Olive Battlement Crown with its open rear notch facing REAR to clear the Halo mounting stem.")
    add_bullet("Neon Halo Diffuser Ring (16): ", "Curl the top 12 WS2812B LEDs (26-37) into the rear open channel of the Halo (LEDs facing forward toward the 1.80 mm translucent front lens) and tuck the wire down the back stem channel. Press the stem firmly into the rear rectangular Crown socket with the smooth glowing face pointing FRONT.")
    add_bullet("Press Topper Magnets (2x Ø6x3 mm): ", "Check attraction polarity FIRST! Press 1 magnet into the center of the Core's rear-top Octagonal Socket and 1 matching magnet into the bottom of 21_Tactical_Mini_Jesus_Topper (plus 1 extra magnet if you also want to swap in the bonus 12_Blank_Cupola_Topper_Olive D20 pedestal shown on the right).")
    add_bullet("Click Mini Jesus Home: ", "Drop Tactical Mini Jesus into the octagonal socket facing FRONT — his outstretched welcoming arms frame the wide 64 x 38 mm front dice drop mouth, with the glowing Neon Halo centered directly behind his NVGs!")

    doc.add_page_break()

    # =========================================================================
    # STEP 6: DETACHABLE MAGNETIC DICE TRAY & 7-MODE FIRMWARE CONTROLS
    # =========================================================================
    add_section_heading("STEP 6", "Assemble Detachable Magnetic Dice Tray & Power On!")
    add_figure(render_map["step6"], width_in=6.55)

    add_bullet("Drop In the U-Shaped Glow Liner (17): ", "Slide 17_Tray_Glow_Accent_Liner_Glow straight down inside 06_Front_Tactical_Dice_Tray_Olive so it backs all 9 angled tactical glow gills cleanly in one single piece.")
    add_bullet("Install Tray Docking Magnets (4x Ø6x3 mm): ", "Check attraction polarity FIRST! Press 2 magnets into the front-bottom Black Core pillars and 2 matching magnets into the rear wall of the Olive Tray. Slide the tray forward — the central triangular keyway self-aligns and locks magnetically against the front Dice Exit Arch.")

    add_section_heading("CONTROLS", "Exposed ESP32 '0' Button & 7-Mode Lighting Reference")
    add_styled_table(
        ["Action on Exposed '0' Button", "Result"],
        [
            ["Single Tap", "Cycles all 7 lighting modes (auto-saved to flash memory on reboot!)"],
            ["Double Tap (or Pad 27 Roll Sensor)", "Triggers NAT 20 DIVINE BLESSING: golden-white cascade down stairs + Halo flare!"],
            ["Hold 1.0 Second", "Toggles Stealth Blackout OFF / ON"],
        ],
        [2.40, 4.50],
    )
    add_styled_table(
        ["Mode #", "Name", "Visual Effect"],
        [
            ["Mode 0", "Bless This Roll (Default)", "Emerald/cyan breathing stair & baffle core + bright electric cyan Halo"],
            ["Mode 1", "Tactical NVG Phosphor", "Deep night-vision green radar sweep up the rear spine + phosphor Halo"],
            ["Mode 2", "Nat 20 Divine Cascade", "Continuous golden-white divine sparks cascading down stairs + gold Halo"],
            ["Mode 3", "EmberCore Magma Forge", "Molten crimson/amber bunker fire + sunfire amber Halo"],
            ["Mode 4", "Arcane Soulfire", "Crackling indigo-violet spellfire + electric ice-blue Halo"],
            ["Mode 5", "Cyber-Bunker Synthwave", "Hot neon magenta stairs + cyan/pink spine + neon Halo"],
            ["Mode 6", "Holy Rainbow Prism", "Smooth 7-color blessing drift across all 38 LEDs"],
        ],
        [0.85, 2.15, 3.90],
    )

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    print(f"[DOCX OK] Saved illustrated Word assembly manual -> {out_docx}")
    return out_docx


def main() -> int:
    model_root = find_drive_root() / "04_MakerWorld_Models" / "MW_264_Tactical_Mini_Jesus_ESP32_Dice_Tower"
    renders_dir = model_root / "08_Build_Guide" / "Assembly_Renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="mw264_guide_") as td:
        tdir = Path(td)
        raw_dir = tdir / "raw_renders"
        raw_dir.mkdir(parents=True, exist_ok=True)

        print("[1/3] Exporting exact world-space component STLs...")
        parts = export_step_parts(tdir / "stls", model_root)

        cfg_path = tdir / "render_cfg.json"
        cfg_path.write_text(json.dumps({"parts": parts, "out_dir": str(raw_dir)}, indent=2), encoding="utf-8")
        script_path = tdir / "render_steps.py"
        script_path.write_text(_BLENDER_SCRIPT, encoding="utf-8")

        blender_exe = find_blender_exe()
        if not blender_exe:
            raise RuntimeError("Blender 5.2 executable not found!")

        print("[2/3] Rendering 7 multi-color Cycles assembly diagrams in Blender 5.2...")
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(blender_exe), "--background", "--python", str(script_path), "--", str(cfg_path)],
                capture_output=True,
                text=True,
                timeout=360,
            )
        if res.returncode != 0 or "BLENDER_ALL_7_RENDERS_OK" not in res.stdout:
            raise RuntimeError(f"Blender render failed (rc={res.returncode}):\n{res.stdout[-1500:]}\n{res.stderr[-1500:]}")

        print("[3/3] Annotating diagrams & compiling illustrated Word document...")
        specs = [
            (
                "step0",
                "step0_hero_assembled.png",
                "MW_264 HERO",
                "Completed No-AMS ESP32 Glow Tactical Mini Jesus Dice Tower",
                [
                    "Front-Right 3/4 Completed Build: Matte Black Core, Matte Olive Armor & Tray, Glowing Diffusers, Desert Tan Clips & Ivory Mini Jesus.",
                    "Exposed Right Tech Bay holds Adafruit Sparkle Motion Mini (#6160) with USB-C rear exit & finger access to the '0' Mode button.",
                ],
            ),
            (
                "step1",
                "step1_exploded_overview.png",
                "EXPLODED VIEW",
                "Full 22-Part No-AMS Snap-Fit Architecture",
                [
                    "Center: Matte Black Core (01)  |  Inside: Upper & Mid 45-deg Baffles (15, 14) + 5-Step Exit Staircase (13).",
                    "Exterior: 6 Olive Armor Panels + Crown (05) + Tray (06) pinned by 16 Tan H-Clips (19) & 4 Corner Feet (20).",
                ],
            ),
            (
                "step2",
                "step2_led_and_esp32.png",
                "STEPS 1 & 2",
                "38-LED Strip Routing (Orange) & Sparkle Mini Sled (Rear-Right X-Ray)",
                [
                    "Route 5V WS2812B Strip: Right Bay -> Lower Arch -> Floor U-Loop (LEDs 0-11) -> Rear Spine (12-25) -> Top Rear Slot -> Halo (26-37).",
                    "Seat Sparkle Motion Mini (#6160) outward inside Sled 02 with USB-C aligned to the open rear-right corner notch.",
                ],
            ),
            (
                "step3",
                "step3_baffles_install.png",
                "STEP 3",
                "Slide-In Glowing Baffles (15, 14) & 5-Step Exit Staircase (13)",
                [
                    "Install BEFORE snapping on Olive panels! Smooth rolling face UP, hollow diffuser pocket DOWN on both 45-deg baffles.",
                    "Upper Baffle (15) slopes Front -> Rear; Mid Baffle (14) slopes Rear -> Front; Stair Ramp (13) slides in through Front Exit Arch.",
                ],
            ),
            (
                "step4",
                "step4_armor_crown_clips.png",
                "STEP 4",
                "Snap On Olive Armor Panels, Picatinny Crown (05) & 16x Desert Tan Clips (19)",
                [
                    "Upper Panels: 09 Front (3 bars), 07 Left (4 bars), 08 Right (4 bars), 10 Rear (vents)  |  Lower: 07B Left & 10B Rear.",
                    "Orient Crown Halo socket to REAR; push 16 Tan H-Clips across Mid & Crown seams + press 4 Tan Feet (20) into bottom corners.",
                ],
            ),
            (
                "step5",
                "step5_top_halo_jesus.png",
                "STEP 5",
                "Top Rim Glow Gasket (18), Neon Halo (16) & Magnetic Tactical Mini Jesus (21)",
                [
                    "Rim Gasket (18) notch faces REAR; curl LEDs 26-37 inside Halo rear channel & seat Halo stem (smooth glowing face FRONT!).",
                    "Press 2x Ø6x3mm magnets (check polarity!) into Octagonal Socket & Mini Jesus plug (optional D20 Cupola 12 shown on right).",
                ],
            ),
            (
                "step6",
                "step6_magnetic_tray.png",
                "STEP 6",
                "Detachable Magnetic Dice Tray (06) & Drop-In Glow Liner (17)",
                [
                    "Drop U-shaped Glow Liner (17) down inside Olive Tray (06) to back all 9 angled tactical glow vents in one piece.",
                    "Press 4x Ø6x3mm magnets (check polarity!) into Front Core & Rear Tray pillars — triangular center key self-aligns magnetically!",
                ],
            ),
        ]

        render_map: Dict[str, Path] = {}
        for key, fname, badge, title, callouts in specs:
            out_png = renders_dir / fname
            annotate_diagram(raw_dir / fname, out_png, badge, title, callouts)
            render_map[key] = out_png

        # Also save a compact 2x4 visual audit proof sheet into renders_dir for single-read QA verification!
        thumbs = [Image.open(render_map[k]).resize((700, 573), Image.Resampling.LANCZOS) for k in ["step0", "step1", "step2", "step3", "step4", "step5", "step6"]]
        sheet = Image.new("RGB", (1420, 4 * 585), (24, 31, 38))
        for idx, th in enumerate(thumbs):
            r, c = divmod(idx, 2)
            sheet.paste(th, (6 + c * 708, 6 + r * 583))
        sheet_path = renders_dir / "_ALL_7_ASSEMBLY_RENDERS_CONTACT_SHEET.jpg"
        sheet.save(sheet_path, quality=92)

        out_docx = model_root / "08_Build_Guide" / "MW_264_Tactical_Mini_Jesus_Dice_Tower_Assembly_Guide.docx"
        build_word_document(render_map, out_docx)
        print(f"[ProofSheet] {sheet_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
