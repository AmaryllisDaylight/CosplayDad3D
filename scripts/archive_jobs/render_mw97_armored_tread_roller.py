#!/usr/bin/env python3
r"""
Blender 5.2 GPU Cycles Studio, 6-Panel Engineering Cutaway QA, Exploded & 6-Step Assembly Renderer
for `MW_97` v5 — Armored Tank-Tread Spinner Fidget!

Showcases v5 major real-print upgrades:
  - Positive-Engagement 9-Tooth Tank Sprockets + Zero-Overhang Articulated Armored Tank Tread (17+2 links)
  - Ultra-Stiff 360° Continuous L-Beam Box Chassis Shells (Option A Solid Armored Rear + Front Watch-Bridge)
  - Heavy-Duty M9.6 × 2.8 mm Threaded Spinner Axle Bolts & Concave Knurled Grip Caps (>9.0 mm / >1/4" extension!)
  - Symmetric Front + Hidden Rear Dual-Balanced 8.5 mm-Stroke Tensioner Springs (17.0 mm = 1.70 full links!)

Run via:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python c:\P\CosplayDad3D\scripts\render_mw97_armored_tread_roller.py -- [--mode qa|story|all]
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import mathutils

WORK_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_97_Armored_Chainmail_Tread_Roller_Fidget\04_Blender_Working")
STL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_97_Armored_Chainmail_Tread_Roller_Fidget\05_Final_STL_Under500k")
CONCEPT_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_97_Armored_Chainmail_Tread_Roller_Fidget\02_Paint_And_Finish_Concepts")
STEPS_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_97_Armored_Chainmail_Tread_Roller_Fidget\08_Build_Guide\steps")
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

SCALE = 0.001  # 1 mm = 0.001 m


def reset_scene(samples: int = 64, bg_rgb=(0.02, 0.025, 0.03), bg_strength: float = 0.45):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scn.cycles.device = "GPU"
    except Exception:
        scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("StudioWorld")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
    bg.inputs["Strength"].default_value = bg_strength
    return scn


def make_mat(name: str, rgb, metallic=0.0, roughness=0.40, coat=0.0, aniso=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Anisotropic" in bsdf.inputs and aniso > 0:
        bsdf.inputs["Anisotropic"].default_value = aniso
    return mat


def make_materials():
    return {
        "charcoal": make_mat("MatteCharcoalPLA", (0.024, 0.027, 0.032), metallic=0.04, roughness=0.48),
        "orange": make_mat("BurntOrangePLA", (0.72, 0.135, 0.012), metallic=0.06, roughness=0.34, coat=0.18),
        "orange_drum": make_mat("CopperOrangePLA", (0.58, 0.13, 0.018), metallic=0.16, roughness=0.32, coat=0.12),
        "gunmetal": make_mat("GunmetalArmorPLA", (0.18, 0.21, 0.25), metallic=0.72, roughness=0.26, coat=0.20, aniso=0.30),
        "table_dark": make_mat("DarkSlateTable", (0.014, 0.017, 0.022), metallic=0.0, roughness=0.52),
        "table_light": make_mat("LightStudioTable", (0.40, 0.42, 0.46), metallic=0.0, roughness=0.58),
    }


def add_studio_lights(center=(0, 0, 0), bright_studio: bool = False):
    cx, cy, cz = center
    mult = 1.15 if bright_studio else 0.88
    specs = [
        ("KeyLight", (cx + 0.16, cy - 0.18, cz + 0.22), 2.10 * mult, 0.18, (1.0, 0.96, 0.91)),
        ("FillLight", (cx - 0.20, cy - 0.12, cz + 0.14), 0.85 * mult, 0.24, (0.86, 0.93, 1.0)),
        ("RimLight", (cx + 0.02, cy + 0.22, cz + 0.18), 1.65 * mult, 0.16, (1.0, 0.94, 0.86)),
        ("FrontKick", (cx + 0.00, cy - 0.24, cz + 0.05), 0.52 * mult, 0.20, (0.95, 0.97, 1.0)),
    ]
    for nm, loc, energy, sz, col in specs:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = energy
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (mathutils.Vector(center) - lo.location).to_track_quat("-Z", "Y").to_euler()


def add_floor(z_m: float, mat, size_m: float = 1.2):
    bpy.ops.mesh.primitive_plane_add(size=size_m, location=(0.0, 0.0, z_m))
    pl = bpy.context.active_object
    pl.name = "StudioFloor"
    pl.data.materials.append(mat)
    return pl


def import_stl_mm(path: Path, name: str, mat, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.scale = (SCALE, SCALE, SCALE)
    obj.location = (loc_mm[0] * SCALE, loc_mm[1] * SCALE, loc_mm[2] * SCALE)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(34.0)
    return obj


def set_camera(loc_mm, target_mm, lens_mm=65.0, res_x=1200, res_y=900):
    scn = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.002
    cam_data.clip_end = 5.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = tuple(v * SCALE for v in loc_mm)
    cam_obj.rotation_euler = (mathutils.Vector(tuple(v * SCALE for v in target_mm)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_obj
    scn.render.resolution_x = res_x
    scn.render.resolution_y = res_y
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "PNG"
    return cam_obj


def render_to(out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 0), parent_rot_deg=(0, 0, 0), include_tread=True, explode_z_mm=None):
    parent = bpy.data.objects.new("RollerRoot", None)
    bpy.context.collection.objects.link(parent)
    parent.location = tuple(v * SCALE for v in parent_loc_mm)
    parent.rotation_euler = tuple(math.radians(a) for a in parent_rot_deg)

    ez = explode_z_mm or {}
    specs = [
        ("W_01_Chassis_Rear_Armor_Shell.stl", "RearShell", mats["charcoal"], ez.get("rear", 0.0)),
        ("W_02_Chassis_Front_Window_Shell.stl", "FrontShell", mats["charcoal"], ez.get("front", 0.0)),
        ("W_03_Ratchet_Drive_Sprocket.stl", "RatchetSprocket", mats["orange_drum"], ez.get("ratchet", 0.0)),
        ("W_04_Idler_Tension_Sprocket.stl", "IdlerSprocket", mats["orange_drum"], ez.get("idler", 0.0)),
        ("W_05_Front_Dual_Action_Spring.stl", "FrontSpring", mats["orange"], ez.get("front_spring", 0.0)),
        ("W_05c_Rear_Tensioner_Spring.stl", "RearSpring", mats["orange"], ez.get("rear_spring", 0.0)),
        ("W_06a_Spinner_Axle_Bolt_L.stl", "BoltL", mats["orange"], ez.get("bolt_l", 0.0)),
        ("W_06a_Spinner_Axle_Bolt_R.stl", "BoltR", mats["orange"], ez.get("bolt_r", 0.0)),
        ("W_06b_Spinner_Grip_Cap_L.stl", "CapL", mats["orange"], ez.get("cap_l", 0.0)),
        ("W_06b_Spinner_Grip_Cap_R.stl", "CapR", mats["orange"], ez.get("cap_r", 0.0)),
    ]
    if include_tread:
        specs.append(("W_07_Tank_Tread_Wrapped_Gunmetal.stl", "TankTread", mats["gunmetal"], ez.get("tread", 0.0)))
        specs.append(("W_07b_Modular_Link_Wrapped_Orange.stl", "ModularLink", mats["orange"], ez.get("tread", 0.0)))
        specs.append(("W_08_Coupler_Pins_Wrapped_Orange.stl", "CouplerPins", mats["orange"], ez.get("tread", 0.0)))

    objs = {}
    for fname, nm, mat, dz in specs:
        o = import_stl_mm(WORK_DIR / fname, nm, mat, loc_mm=(0, 0, dz))
        o.parent = parent
        objs[nm] = o
    return parent, objs


def apply_boolean_cutaway(objs: dict, box_loc_mm, box_size_mm):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple(v * SCALE for v in box_loc_mm))
    cutter = bpy.context.active_object
    cutter.name = "CutawayCutter"
    cutter.scale = tuple(v * SCALE for v in box_size_mm)
    cutter.hide_render = True
    cutter.hide_viewport = True
    for nm, o in objs.items():
        if nm in ("TankTread", "ModularLink", "CouplerPins"):
            continue
        mod = o.modifiers.new("CutBool", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cutter
    return cutter


def render_qa_6panel() -> Path:
    tmp_dir = WORK_DIR / "_qa_panels"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    panels: list[tuple[str, Path]] = []

    # Panel 1: Assembled Front 3/4 Hero (showing 9.0 mm Protruding Spinner Grip Caps + Armored Tank Tread + L-Beam Shell!)
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -24))
    add_studio_lights((0, 0, 0.020), bright_studio=True)
    set_camera((58, -158, 66), (-2, 0, 19), lens_mm=60, res_x=800, res_y=600)
    p1 = tmp_dir / "p1_hero.png"
    render_to(p1)
    panels.append(("1. v5 ARMORED TANK-TREAD SPINNER (9mm GRIP CAPS BOTH SIDES)", p1))

    # Panel 2: Front Open-Window Macro (6-Leg 8.5mm Tensioner + Center Tower + 12T Ratchet Clicker!)
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, 0))
    add_studio_lights((0, 0, 0.020), bright_studio=True)
    set_camera((-1, -124, 22), (-1, 0, 19.6), lens_mm=80, res_x=800, res_y=600)
    p2 = tmp_dir / "p2_window_macro.png"
    render_to(p2)
    panels.append(("2. FRONT SHOWCASE BAY (6-LEG 8.5mm TENSIONER + 12T CLICKER)", p2))

    # Panel 3: Horizontal Axial Section Cutaway (proves Twin Balanced Front+Rear Springs + Threaded Spinner Bolts!)
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    _, objs = load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -6), include_tread=False)
    apply_boolean_cutaway(objs, box_loc_mm=(0, 0, 39.68), box_size_mm=(160, 110, 40))
    add_studio_lights((0, 0, 0.018), bright_studio=True)
    set_camera((-2, -118, 120), (-2, 0, 16), lens_mm=60, res_x=800, res_y=600)
    p3 = tmp_dir / "p3_section_cutaway.png"
    render_to(p3)
    panels.append(("3. AXIAL SECTION (TWIN SPRINGS + M10 THREADED SPINNER AXLES)", p3))

    # Panel 4: Rear Armored Backplate (Option A Solid L-Beam Shell + Rear Protruding Spinner Grip Caps!)
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, 156))
    add_studio_lights((0, 0, 0.020), bright_studio=True)
    set_camera((58, -158, 66), (2, 0, 19), lens_mm=60, res_x=800, res_y=600)
    p4 = tmp_dir / "p4_rear_armor.png"
    render_to(p4)
    panels.append(("4. OPTION A REAR ARMOR + 9mm REAR KNURLED SPINNER GRIPS", p4))

    # Panel 5: Full 3D Exploded Mechanical Assembly (ALL layers cleanly visible!)
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(-0.028, mats["table_light"])
    ez = {
        "bolt_l": -108.0, "bolt_r": -108.0,
        "rear": -68.0,
        "rear_spring": -38.0,
        "idler": -8.0, "ratchet": -8.0,
        "tread": 18.0,
        "front_spring": 44.0,
        "front": 70.0,
        "cap_l": 100.0, "cap_r": 100.0,
    }
    load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -24), explode_z_mm=ez)
    add_studio_lights((0, 0, 0.02), bright_studio=True)
    set_camera((285, -395, 165), (-2, -10, 22), lens_mm=54, res_x=800, res_y=600)
    p5 = tmp_dir / "p5_exploded.png"
    render_to(p5)
    panels.append(("5. v5 EXPLODED (9T SPROCKETS + TWIN SPRINGS + THREADED CAPS)", p5))

    # Panel 6: Print-in-Place 17-Link U-Curved Tank Tread + Modular Links + Coupler Pins Macro!
    reset_scene(samples=56, bg_rgb=(0.24, 0.26, 0.30), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(STL_DIR / "07_Tank_Tread_Belt_17Link_PiP_x1.stl", "Strip", mats["gunmetal"], loc_mm=(-16, 0, 0))
    import_stl_mm(STL_DIR / "07b_Tank_Tread_Modular_Link_x2.stl", "Mods", mats["orange"], loc_mm=(44, 4, 0))
    import_stl_mm(STL_DIR / "08_Track_Coupler_Pins_x6.stl", "Pins", mats["orange"], loc_mm=(16, -42, 0))
    add_studio_lights((0.01, 0, 0.015), bright_studio=True)
    set_camera((16, -128, 128), (6, -6, 8), lens_mm=56, res_x=800, res_y=600)
    p6 = tmp_dir / "p6_tread_pip.png"
    render_to(p6)
    panels.append(("6. ZERO-OVERHANG 17-LINK PiP TANK TREAD + MODULAR COUPLERS", p6))

    out_qa = CONCEPT_DIR / "MW_97_Engineering_QA_6Panel.png"
    out_qa.parent.mkdir(parents=True, exist_ok=True)
    panel_json = tmp_dir / "panels_manifest.json"
    panel_json.write_text(json.dumps([[lbl, str(pth)] for lbl, pth in panels]), encoding="utf-8")
    stitch_code = (
        "import json; from PIL import Image, ImageDraw, ImageFont; "
        f"panels = json.load(open(r'{panel_json}', encoding='utf-8')); "
        "sheet = Image.new('RGB', (2400, 1272), (16, 19, 24)); draw = ImageDraw.Draw(sheet); "
        f"f = ImageFont.truetype(r'{FONT_PATH}', 23); "
        "f.set_variation_by_axes([700, 86]); "
        "[("
        "sheet.paste(Image.open(p).convert('RGB'), ((i%3)*800, (i//3)*636 + 36)), "
        "draw.rectangle([(i%3)*800, (i//3)*636, (i%3)*800+800, (i//3)*636+36], fill=(22,27,34)), "
        "draw.text(((i%3)*800+14, (i//3)*636+6), lbl, fill=(232,179,86), font=f)"
        ") for i, (lbl, p) in enumerate(panels)]; "
        f"sheet.save(r'{out_qa}')"
    )
    subprocess.run(["python", "-c", stitch_code], check=True)
    print(f"[Rendered v5 QA] {out_qa}")
    return out_qa


def render_story_and_assembly_suite():
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    STEPS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Dark Studio Dramatic Hero Render (`2400x1800`, 4:3) — Twin units showcasing BOTH Front Showcase + Rear Armored & 9mm Spinner Grip Caps!
    reset_scene(samples=96, bg_rgb=(0.015, 0.018, 0.024), bg_strength=0.55)
    mats = make_materials()
    add_floor(0.0, mats["table_dark"])
    load_assembled_spinner_v5(mats, parent_loc_mm=(-32, -16, 19.6), parent_rot_deg=(90, 0, -24))
    load_assembled_spinner_v5(mats, parent_loc_mm=(58, 30, 19.6), parent_rot_deg=(90, 0, 144))
    add_studio_lights((0.01, 0.0, 0.020), bright_studio=False)
    set_camera((14, -320, 148), (10, 4, 26), lens_mm=58, res_x=2400, res_y=1800)
    render_to(CONCEPT_DIR / "MW_97_Hero_DarkStudio_4x3.png")

    # 2. High-Res Exploded Engineering Story Render (`2400x1800`, dark studio -> EVERY layer cleanly separated!)
    reset_scene(samples=84, bg_rgb=(0.016, 0.020, 0.026), bg_strength=0.45)
    mats = make_materials()
    add_floor(-0.028, mats["table_dark"])
    ez = {
        "bolt_l": -108.0, "bolt_r": -108.0,
        "rear": -68.0,
        "rear_spring": -38.0,
        "idler": -8.0, "ratchet": -8.0,
        "tread": 18.0,
        "front_spring": 44.0,
        "front": 70.0,
        "cap_l": 100.0, "cap_r": 100.0,
    }
    load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -24), explode_z_mm=ez)
    add_studio_lights((0.0, 0.0, 0.022), bright_studio=False)
    set_camera((295, -408, 170), (-2, -10, 22), lens_mm=54, res_x=2400, res_y=1800)
    render_to(CONCEPT_DIR / "MW_97_Exploded_DarkStudio_4x3.png")

    # 3. High-Res Internal Cutaway (`2400x1800`, dark studio — slices cleanly through BOTH Balanced Springs + Threaded Spinner Bolts + 9T Sprockets!)
    reset_scene(samples=84, bg_rgb=(0.016, 0.020, 0.026), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_dark"])
    _, objs = load_assembled_spinner_v5(mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -12))
    apply_boolean_cutaway(objs, box_loc_mm=(0, 0, 39.68), box_size_mm=(160, 110, 40))
    add_studio_lights((0.0, 0.0, 0.020), bright_studio=False)
    set_camera((16, -158, 134), (-2, 0, 17), lens_mm=60, res_x=2400, res_y=1800)
    render_to(CONCEPT_DIR / "MW_97_Cutaway_DarkStudio_4x3.png")

    # 4. 6-Step Clean Bright Studio Assembly Guide Renders (`1400x1050` each!)
    # Step 1: All printed parts laid out cleanly
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(STL_DIR / "07_Tank_Tread_Belt_17Link_PiP_x1.stl", "Tread", mats["gunmetal"], loc_mm=(-64, 14, 0))
    import_stl_mm(STL_DIR / "07b_Tank_Tread_Modular_Link_x2.stl", "Mods", mats["orange"], loc_mm=(-82, -38, 0))
    import_stl_mm(STL_DIR / "08_Track_Coupler_Pins_x6.stl", "CPins", mats["orange"], loc_mm=(-42, -38, 0))
    import_stl_mm(STL_DIR / "01_Chassis_Rear_Armor_Shell_x1.stl", "Rear", mats["charcoal"], loc_mm=(20, -28, 0))
    import_stl_mm(STL_DIR / "02_Chassis_Front_Window_Shell_x1.stl", "Front", mats["charcoal"], loc_mm=(20, 26, 0))
    import_stl_mm(STL_DIR / "03_Ratchet_Drive_Sprocket_x1.stl", "Rat", mats["orange_drum"], loc_mm=(84, -34, 0))
    import_stl_mm(STL_DIR / "04_Idler_Tension_Sprocket_x1.stl", "Idl", mats["orange_drum"], loc_mm=(84, 6, 0))
    import_stl_mm(STL_DIR / "05_Front_Dual_Action_Spring_x1.stl", "SpF", mats["orange"], loc_mm=(88, 46, 0))
    import_stl_mm(STL_DIR / "05c_Rear_Tensioner_Spring_x1.stl", "SpR", mats["orange"], loc_mm=(136, 46, 0))
    import_stl_mm(STL_DIR / "06a_Spinner_Axle_Bolt_x2.stl", "B1", mats["orange"], loc_mm=(124, -34, 0))
    import_stl_mm(STL_DIR / "06a_Spinner_Axle_Bolt_x2.stl", "B2", mats["orange"], loc_mm=(152, -34, 0))
    import_stl_mm(STL_DIR / "06b_Spinner_Grip_Cap_x2.stl", "C1", mats["orange"], loc_mm=(124, 6, 0))
    import_stl_mm(STL_DIR / "06b_Spinner_Grip_Cap_x2.stl", "C2", mats["orange"], loc_mm=(152, 6, 0))
    add_studio_lights((0.02, 0.0, 0.018), bright_studio=True)
    set_camera((24, -275, 360), (24, 2, 8), lens_mm=50, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_01_Parts_Layout.png")

    # Step 2: Snap-Close the Articulated Tank Tread Loop (17-Link Strip + optional 18th Orange Modular Link + Coupler Pins!)
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(WORK_DIR / "W_07_Tank_Tread_Wrapped_Gunmetal.stl", "Tread", mats["gunmetal"], loc_mm=(0, 6, 19.6), rot_deg=(90, 0, -18))
    import_stl_mm(WORK_DIR / "W_07b_Modular_Link_Wrapped_Orange.stl", "Mod", mats["orange"], loc_mm=(0, 6, 19.6), rot_deg=(90, 0, -18))
    import_stl_mm(WORK_DIR / "W_08_Coupler_Pins_Wrapped_Orange.stl", "CPins", mats["orange"], loc_mm=(0, 6, 19.6), rot_deg=(90, 0, -18))
    # Spare Modular Link & 2 Coupler Pins sitting cleanly in foreground!
    import_stl_mm(WORK_DIR / "W_07b_Single_Modular_Link.stl", "SpareMod", mats["orange"], loc_mm=(-20, -32, 0), rot_deg=(0, 0, 18))
    import_stl_mm(WORK_DIR / "W_08_Single_Coupler_Pin.stl", "Pin1", mats["orange"], loc_mm=(10, -30, 0), rot_deg=(0, 0, 80))
    import_stl_mm(WORK_DIR / "W_08_Single_Coupler_Pin.stl", "Pin2", mats["orange"], loc_mm=(22, -30, 0), rot_deg=(0, 0, 80))
    add_studio_lights((0, 0, 0.018), bright_studio=True)
    set_camera((20, -172, 134), (0, -6, 14), lens_mm=54, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_02_Coupler_Tank_Tread.png")

    # Step 3: Seat Hidden Rear Tensioner Spring FIRST into Rear L-Beam Shell, then drop BOTH 9-Tooth Sprockets!
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(WORK_DIR / "W_01_Chassis_Rear_Armor_Shell.stl", "Rear", mats["charcoal"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_05c_Rear_Tensioner_Spring.stl", "SpR", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_04_Idler_Tension_Sprocket.stl", "Idl", mats["orange_drum"], loc_mm=(0, 0, 19.6 + 22.0))
    import_stl_mm(WORK_DIR / "W_03_Ratchet_Drive_Sprocket.stl", "Rat", mats["orange_drum"], loc_mm=(0, 0, 19.6 + 22.0))
    add_studio_lights((0, 0, 0.022), bright_studio=True)
    set_camera((58, -148, 130), (-2, 0, 29), lens_mm=56, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_03_Rear_Spring_And_Sprockets.png")

    # Step 4: Drop Front Dual-Action Spring over Center Anchor Tower & 12-Tooth Ratchet Wheel!
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(WORK_DIR / "W_01_Chassis_Rear_Armor_Shell.stl", "Rear", mats["charcoal"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_05c_Rear_Tensioner_Spring.stl", "SpR", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_04_Idler_Tension_Sprocket.stl", "Idl", mats["orange_drum"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_03_Ratchet_Drive_Sprocket.stl", "Rat", mats["orange_drum"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_05_Front_Dual_Action_Spring.stl", "SpF", mats["orange"], loc_mm=(0, 0, 19.6 + 15.0))
    add_studio_lights((0, 0, 0.025), bright_studio=True)
    set_camera((30, -130, 126), (-2, 0, 32), lens_mm=56, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_04_Seat_Front_Dual_Spring.png")

    # Step 5: Squeeze Balanced Left Sprocket Inward, Mesh Armored Tank Tread onto 9T Sprockets & Lower Front L-Beam Shell!
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    import_stl_mm(WORK_DIR / "W_01_Chassis_Rear_Armor_Shell.stl", "Rear", mats["charcoal"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_05c_Rear_Tensioner_Spring.stl", "SpR", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_04_Idler_Tension_Sprocket.stl", "Idl", mats["orange_drum"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_03_Ratchet_Drive_Sprocket.stl", "Rat", mats["orange_drum"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_05_Front_Dual_Action_Spring.stl", "SpF", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_07_Tank_Tread_Wrapped_Gunmetal.stl", "Tread", mats["gunmetal"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_07b_Modular_Link_Wrapped_Orange.stl", "Mod", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_08_Coupler_Pins_Wrapped_Orange.stl", "CPins", mats["orange"], loc_mm=(0, 0, 19.6))
    import_stl_mm(WORK_DIR / "W_02_Chassis_Front_Window_Shell.stl", "Front", mats["charcoal"], loc_mm=(0, 0, 19.6 + 26.0))
    add_studio_lights((0, 0, 0.025), bright_studio=True)
    set_camera((62, -158, 138), (-2, 0, 31), lens_mm=56, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_05_Wrap_Tread_Close_Shell.png")

    # Step 6: Push Twin Threaded Spinner Axle Bolts from Rear & Screw Home Concave Knurled Front Spinner Grip Caps!
    reset_scene(samples=56, bg_rgb=(0.28, 0.30, 0.34), bg_strength=0.45)
    mats = make_materials()
    add_floor(0.0, mats["table_light"])
    load_assembled_spinner_v5(
        mats, parent_loc_mm=(0, 0, 19.6), parent_rot_deg=(90, 0, -24),
        explode_z_mm={"bolt_l": -14.0, "bolt_r": -14.0, "cap_l": 16.0, "cap_r": 20.0},
    )
    add_studio_lights((0, 0, 0.022), bright_studio=True)
    set_camera((78, -178, 76), (-2, -4, 19.6), lens_mm=58, res_x=1400, res_y=1050)
    render_to(STEPS_DIR / "Step_06_Screw_Spinner_Axle_Caps.png")
    print("[Rendered v5] All story + 6 assembly step renders complete!")


def main():
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    mode = "all"
    if "--mode" in args:
        mode = args[args.index("--mode") + 1]
    if mode in ("qa", "all"):
        render_qa_6panel()
    if mode in ("story", "all"):
        render_story_and_assembly_suite()


if __name__ == "__main__":
    main()
