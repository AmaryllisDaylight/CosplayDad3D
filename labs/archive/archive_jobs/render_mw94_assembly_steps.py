#!/usr/bin/env python3
"""
Blender 5.2 Cycles Step-by-Step Assembly Diagram Renderer for MW_94 Word Build Guide
====================================================================================
Renders 7 bright, high-contrast studio step illustrations directly from the exact
`MW_94` print & world-space geometry:
  - `Step_0_Parts_Map.png`     : All 10 unique parts laid out flat for easy ID
  - `Step_1_Pin_Jig.png`       : Watchmaker's 3-in-1 Jig + 1.75mm Bronze filament strand & cut pin
  - `Step_2_Twist_Ring.png`    : Exploded drop of 02_Knurled_Twist_Ring onto 01_Stationary_Base_Foot
  - `Step_3_Gears_Crown.png`   : 07_Sun_Gear + 04_Rising_Crown on hex post + 6x 08_Planet_Gears
  - `Step_4_Gallery_Lock.png`  : 03_Gallery_Clevis_Frame dropping onto D-tenons + 6x cross-pins
  - `Step_5_Links_Inner.png`   : 12x 09_Bronze_Y_Linkages + 6x 06_Inner_Filigree_Petals installed first
  - `Step_6_Outer_Complete.png`: 6x 05_Outer_Filigree_Petals + LED Tea Light dropping in + Half-Bloom
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import mathutils


def init_bright_workbench_scene(res_x: int = 1400, res_y: int = 900, samples: int = 72) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scn.cycles.device = "GPU"
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.unit_settings.scale_length = 0.001
    scn.render.resolution_x = res_x
    scn.render.resolution_y = res_y
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Medium High Contrast"

    # Rich dark-slate technical manual backdrop so BOTH light Sage & Warm Bronze parts pop with high contrast!
    world = bpy.data.worlds.new("ManualWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bg.inputs["Strength"].default_value = 1.10
    scn.world = world

    mat_floor = make_mat("BenchMat", (0.15, 0.17, 0.20), metallic=0.0, roughness=0.68)
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(mat_floor)

    # 3-point wrap-around studio lighting (eliminates dark metallic reflections!)
    for nm, loc, eng, sz in (
        ("Key", (-0.38, -0.50, 0.55), 26.0, 0.75),
        ("Fill", (0.42, -0.45, 0.42), 20.0, 0.75),
        ("Rim", (0.00, 0.48, 0.50), 16.0, 0.65),
    ):
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = eng
        ld.size = sz
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        d = mathutils.Vector((0.0, 0.0, 0.04)) - mathutils.Vector(loc)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    return scn


def make_mat(name: str, rgb: tuple[float, float, float], metallic: float = 0.0, roughness: float = 0.42, alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def load_stl_mm(stl_path: Path, name: str, mat, loc_mm=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0)):
    bpy.ops.wm.stl_import(filepath=str(stl_path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.scale = (0.001, 0.001, 0.001)
    obj.location = (loc_mm[0] * 0.001, loc_mm[1] * 0.001, loc_mm[2] * 0.001)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(36.0)
    return obj


def add_pin_mm(name: str, mat, center_mm=(0.0, 0.0, 0.0), length_mm: float = 12.6, axis: str = "Y", azim_deg: float = 0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.875 * 0.001, depth=length_mm * 0.001)
    obj = bpy.context.active_object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler = (math.radians(90.0), 0.0, math.radians(azim_deg))
    elif axis == "X":
        obj.rotation_euler = (0.0, math.radians(90.0), math.radians(azim_deg))
    else:
        obj.rotation_euler = (0.0, 0.0, math.radians(azim_deg))
    obj.location = (center_mm[0] * 0.001, center_mm[1] * 0.001, center_mm[2] * 0.001)
    obj.data.materials.append(mat)
    return obj


def set_cam_mm(loc_mm, target_mm, lens_mm: float = 60.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens_mm
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    loc = mathutils.Vector([v * 0.001 for v in loc_mm])
    tgt = mathutils.Vector([v * 0.001 for v in target_mm])
    co.location = loc
    co.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def get_materials():
    return {
        "sage": make_mat("Sage", (0.30, 0.46, 0.27), metallic=0.0, roughness=0.45),
        "sage_hi": make_mat("SageActive", (0.28, 0.62, 0.34), metallic=0.0, roughness=0.38),
        "sage_light": make_mat("SageMuted", (0.34, 0.42, 0.33), metallic=0.0, roughness=0.55),
        "gold": make_mat("Gold", (0.85, 0.60, 0.22), metallic=0.45, roughness=0.38),
        "copper": make_mat("CopperPin", (0.90, 0.46, 0.20), metallic=0.42, roughness=0.34),
        "tealight": make_mat("TeaPuck", (0.96, 0.93, 0.85), metallic=0.0, roughness=0.35),
        "flame": make_mat("Flame", (1.0, 0.68, 0.14), metallic=0.0, roughness=0.20),
    }


def main() -> None:
    proj_dir = Path(sys.argv[-1])
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    out_dir = proj_dir / "04_Blender_Working" / "Assembly_Steps"
    out_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # STEP 0: COMPLETE PARTS IDENTIFICATION LAY-FLAT MAP
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1500, 920)
    m = get_materials()
    # Row 1 (Back): Base Foot (01), Knurled Ring (02), Gallery Frame (03), Rising Crown (04)
    load_stl_mm(stl_dir / "01_Stationary_Base_Foot_x1.stl", "P01", m["sage"], (-160, 56, 0))
    load_stl_mm(stl_dir / "02_Knurled_Twist_Ring_x1.stl", "P02", m["sage"], (-52, 56, 0))
    load_stl_mm(stl_dir / "03_Gallery_Clevis_Frame_x1.stl", "P03", m["sage"], (62, 56, 0))
    load_stl_mm(stl_dir / "04_Rising_TeaLight_Crown_x1.stl", "P04", m["sage"], (164, 56, 0))
    # Row 2 (Front): Outer Petal (05), Inner Petal (06), Sun Gear (07), Planet Gear (08), Y-Linkage (09), Pin Jig (10)
    load_stl_mm(stl_dir / "05_Outer_Filigree_Petal_x6.stl", "P05", m["sage"], (-165, -48, 0), (0, 0, -90))
    load_stl_mm(stl_dir / "06_Inner_Filigree_Petal_x6.stl", "P06", m["sage_hi"], (-100, -48, 0), (0, 0, -90))
    load_stl_mm(stl_dir / "07_Bronze_Sun_LeadScrew_Gear_x1.stl", "P07", m["gold"], (-28, -45, 0))
    load_stl_mm(stl_dir / "08_Bronze_Planet_Gear_x6.stl", "P08", m["gold"], (32, -45, 0))
    load_stl_mm(stl_dir / "09_Bronze_Y_Linkage_x12.stl", "P09", m["gold"], (75, -56, 0), (0, 0, 90))
    load_stl_mm(stl_dir / "10_Watchmakers_Filament_Pin_Jig_x1.stl", "P10", m["gold"], (126, -50, 0))
    add_pin_mm("RawFil", m["copper"], (146, -78, 0.9), length_mm=58.0, axis="X")
    set_cam_mm((0, -415, 395), (0, 2, 14), lens_mm=45.0)
    scn.render.filepath = str(out_dir / "Step_0_Parts_Map.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 1: WATCHMAKER'S 3-IN-1 FILAMENT PIN JIG (CUTTING 42x 12.60mm PINS)
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1350, 820)
    m = get_materials()
    load_stl_mm(stl_dir / "10_Watchmakers_Filament_Pin_Jig_x1.stl", "Jig", m["gold"], (0, 0, 0))
    add_pin_mm("StrandIn", m["copper"], (-10.0, 0.0, 5.50), length_mm=45.0, axis="X")
    for idx in range(4):
        add_pin_mm(f"CutPin_{idx}", m["copper"], (8.0 + idx * 5.0, -18.0, 0.88), length_mm=10.20, axis="Y")
    set_cam_mm((-30, -96, 62), (14, -4, 6), lens_mm=58.0)
    scn.render.filepath = str(out_dir / "Step_1_Pin_Jig.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 2: SEATING KNURLED TWIST RING (02) ONTO BASE FOOT (01) AT HARD STOP
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1350, 840)
    m = get_materials()
    load_stl_mm(stl_dir / "01_Stationary_Base_Foot_x1.stl", "Base01", m["sage"], (0, 0, 0))
    # Exploded +24 mm above base so conical bearing seat & 90-deg rotary hard-stop key are crystal clear!
    load_stl_mm(stl_dir / "02_Knurled_Twist_Ring_x1.stl", "Ring02", m["sage_hi"], (0, 0, 24.0))
    set_cam_mm((18, -195, 118), (0, 0, 18), lens_mm=58.0)
    scn.render.filepath = str(out_dir / "Step_2_Twist_Ring.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 3: SUN GEAR (07) + RISING CROWN (04) + 6x PLANET GEARS (08)
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1350, 860)
    m = get_materials()
    load_stl_mm(stl_dir / "01_Stationary_Base_Foot_x1.stl", "Base01", m["sage_light"], (0, 0, 0))
    load_stl_mm(stl_dir / "02_Knurled_Twist_Ring_x1.stl", "Ring02", m["sage_light"], (0, 0, 0.45))
    load_stl_mm(stl_dir / "07_Bronze_Sun_LeadScrew_Gear_x1.stl", "Sun07", m["gold"], (0, 0, 10.00))
    load_stl_mm(stl_dir / "04_Rising_TeaLight_Crown_x1.stl", "Crown04", m["sage_hi"], (0, 0, 26.0))
    for k in range(6):
        az = 30.0 + 60.0 * k
        r = 31.50
        px, py = r * math.cos(math.radians(az)), r * math.sin(math.radians(az))
        z_pl = 26.0 if k == 4 else 6.10
        load_stl_mm(stl_dir / "08_Bronze_Planet_Gear_x6.stl", f"Pl_{k}", m["gold"], (px, py, z_pl), (0, 0, az + 12.0))
    set_cam_mm((25, -255, 148), (0, 0, 36), lens_mm=54.0)
    scn.render.filepath = str(out_dir / "Step_3_Gears_Crown.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 4: FLIPPING GALLERY FRAME (03) RIGHT-SIDE-UP & PINNING 6 D-TENONS
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1350, 860)
    m = get_materials()
    load_stl_mm(stl_dir / "01_Stationary_Base_Foot_x1.stl", "Base01", m["sage_light"], (0, 0, 0))
    load_stl_mm(stl_dir / "02_Knurled_Twist_Ring_x1.stl", "Ring02", m["sage_light"], (0, 0, 0.45))
    load_stl_mm(stl_dir / "07_Bronze_Sun_LeadScrew_Gear_x1.stl", "Sun07", m["gold"], (0, 0, 10.00))
    load_stl_mm(stl_dir / "04_Rising_TeaLight_Crown_x1.stl", "Crown04", m["sage_light"], (0, 0, 2.40))
    for k in range(6):
        az = 30.0 + 60.0 * k
        px, py = 31.50 * math.cos(math.radians(az)), 31.50 * math.sin(math.radians(az))
        load_stl_mm(stl_dir / "08_Bronze_Planet_Gear_x6.stl", f"Pl_{k}", m["gold"], (px, py, 6.10), (0, 0, az + 12.0))

    load_stl_mm(stl_dir / "03_Gallery_Clevis_Frame_x1.stl", "Gal03", m["sage_hi"], (0, 0, 25.40), (180.0, 0.0, 0.0))
    for k in range(6):
        az = 30.0 + 60.0 * k
        rad = math.radians(az)
        tang_off = 13.5 if k in (4, 5) else 0.0
        cx = 31.50 * math.cos(rad) - tang_off * math.sin(rad)
        cy = 31.50 * math.sin(rad) + tang_off * math.cos(rad)
        add_pin_mm(f"LockPin_{k}", m["copper"], (cx, cy, 19.60), length_mm=10.20, axis="Y", azim_deg=az)
    set_cam_mm((32, -185, 88), (0, 0, 22), lens_mm=62.0)
    scn.render.filepath = str(out_dir / "Step_4_Gallery_Lock.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 5: 12x UNIVERSAL Y-LINKAGES (09) + 6x INNER PETALS (06) INSTALLED FIRST!
    # -------------------------------------------------------------------------
    import json
    work_dir = proj_dir / "04_Blender_Working"
    scn = init_bright_workbench_scene(1350, 900)
    m = get_materials()
    s5_meta = json.loads((out_dir / "_tmp_s5_meta.json").read_text(encoding="utf-8"))
    h = s5_meta["h_mm"]
    load_stl_mm(stl_dir / "01_Stationary_Base_Foot_x1.stl", "B01", m["sage_light"], (0, 0, 0))
    load_stl_mm(stl_dir / "02_Knurled_Twist_Ring_x1.stl", "R02", m["sage_light"], (0, 0, 0.45), (0, 0, s5_meta["ring_deg"]))
    load_stl_mm(stl_dir / "03_Gallery_Clevis_Frame_x1.stl", "G03", m["sage_light"], (0, 0, 25.40), (180, 0, 0))
    load_stl_mm(stl_dir / "04_Rising_TeaLight_Crown_x1.stl", "C04", m["sage_light"], (0, 0, 2.40 + h))
    load_stl_mm(stl_dir / "07_Bronze_Sun_LeadScrew_Gear_x1.stl", "S07", m["gold"], (0, 0, 10.00), (0, 0, s5_meta["sun_deg"]))
    for k in range(6):
        az = 30.0 + 60.0 * k
        px, py = 31.50 * math.cos(math.radians(az)), 31.50 * math.sin(math.radians(az))
        load_stl_mm(stl_dir / "08_Bronze_Planet_Gear_x6.stl", f"Pl_{k}", m["gold"], (px, py, 6.10), (0, 0, az + 12.0 + s5_meta["planet_deg"]))

    tmp_l = out_dir / "_tmp_s5_links.stl"
    tmp_ip = out_dir / "_tmp_s5_inpetals.stl"
    load_stl_mm(tmp_l, "AllLinks", m["gold"])
    load_stl_mm(tmp_ip, "InnerPetals", m["sage_hi"])
    for pr, pz in s5_meta["inner_pins"]:
        add_pin_mm(f"PinS5_{pz}", m["copper"], (12.5, -pr, pz), length_mm=10.20, axis="Y", azim_deg=270.0)
    set_cam_mm((28, -285, 155), (0, 0, 58), lens_mm=52.0)
    scn.render.filepath = str(out_dir / "Step_5_Links_Inner.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # STEP 6: 6x OUTER PETALS (05) + DROPPING IN Ø38mm LED TEA LIGHT
    # -------------------------------------------------------------------------
    scn = init_bright_workbench_scene(1350, 900)
    m = get_materials()
    load_stl_mm(work_dir / "Asm_Open_Bloom_Botanical.stl", "FullBot", m["sage"])
    load_stl_mm(work_dir / "Asm_Open_Bloom_Bronze.stl", "FullBrz", m["gold"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=18.6 * 0.001, depth=17.5 * 0.001, location=(0, 0, 0.115))
    pk = bpy.context.active_object
    pk.data.materials.append(m["tealight"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=3.8 * 0.001, location=(0, 0, 0.129))
    flm = bpy.context.active_object
    flm.scale = (1.0, 1.0, 2.1)
    flm.data.materials.append(m["flame"])
    set_cam_mm((20, -355, 195), (0, 0, 66), lens_mm=50.0)
    scn.render.filepath = str(out_dir / "Step_6_Outer_Complete.png")
    bpy.ops.render.render(write_still=True)

    # Clean temporary helper STLs
    for tf in (tmp_l, tmp_ip):
        if tf.exists():
            tf.unlink()
    print("[ManualRender] All 7 assembly illustrations rendered!")


if __name__ == "__main__":
    main()
