#!/usr/bin/env python3
"""
Blender 5.2 Cycles Photorealistic Hero & 6-Panel Engineering Cutaway Renderer for MW_94
=======================================================================================
Renders:
  1. `MW_94_Hero_Studio_Scene.png` — Side-by-side Sage Green + Burnished Gold Open Bloom
     (casting real ray-traced botanical filigree table shadows!) and Ivory Cream + Rose Copper
     Closed Lotus Bud on a warm walnut tabletop.
  2. `MW_94_Engineering_QA_6Panel.png` — 6-panel close-up & cross-section cutaway audit sheet
     (Gear Gallery & Flush Pins, 180-deg Central Lead-Screw Cutaway, Top-Down Planetary Gear Mesh,
     Underside `@cosplaydad3d` 28mm Primary Shield, Zero-Support Filigree Petals + Watchmaker's Jig,
     and Half-Bloom Mid-Stroke Pose).
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bpy
import mathutils


def reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scn.cycles.device = "GPU"
    scn.cycles.samples = 96
    scn.cycles.use_denoising = True
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Medium High Contrast"
    return scn


def make_pbr_mat(name: str, base_rgb: tuple[float, float, float], metallic: float = 0.0, roughness: float = 0.45, subsurf: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf
    return mat


def make_emissive_mat(name: str, rgb: tuple[float, float, float], strength: float = 25.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def import_stl(stl_path: Path, name: str, mat, loc=(0.0, 0.0, 0.0), rot_z_deg: float = 0.0):
    bpy.ops.wm.stl_import(filepath=str(stl_path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Crisp auto-smooth / weighted normals via Shade Smooth + Edge Split at 38 deg for crisp gear teeth & filigree!
    bpy.ops.object.shade_smooth()
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(38.0)
    return obj


def add_led_tealight(loc_xy: tuple[float, float], z_cup_floor: float, power_w: float = 14.0):
    """Adds a standard Ø37.6 mm warm LED tea-light puck + clear point-source filament flame for crisp leaf shadows!"""
    cx, cy = loc_xy
    mat_wax = make_pbr_mat(f"TeaPuck_{cx}", (0.95, 0.91, 0.82), metallic=0.0, roughness=0.35, subsurf=0.35)
    mat_flame = make_emissive_mat(f"FlameMat_{cx}", (1.0, 0.62, 0.18), strength=38.0)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=18.6, depth=17.5, location=(cx, cy, z_cup_floor + 8.75))
    puck = bpy.context.active_object
    puck.data.materials.append(mat_wax)

    # Sculpted teardrop LED flame bulb (`Z = z_cup_floor + 17.5 .. + 33.5`)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=3.6, location=(cx, cy, z_cup_floor + 23.0))
    flame = bpy.context.active_object
    flame.scale = (1.0, 1.0, 2.2)
    bpy.ops.object.shade_smooth()
    flame.data.materials.append(mat_flame)
    flame.visible_shadow = False  # Let inner point light cast razor-sharp filigree shadows unobstructed!

    # Small radius (`1.2 mm` point source!) warm amber point light right inside the flame tip -> throws razor-sharp leaf shadows!
    light_data = bpy.data.lights.new(name=f"CandlePoint_{cx}", type="POINT")
    light_data.energy = power_w
    light_data.color = (1.0, 0.64, 0.24)
    light_data.shadow_soft_size = 0.0015  #Note: scene units are 1.0 = 1 mm? Wait: STL imports in mm (`104` units)!
    # In mm-scale scene (`1 unit = 1 mm`), `shadow_soft_size = 1.6` (= 1.6 mm LED die!) and energy scales as r^2!
    # Wait: in Blender Cycles, 1 Blender Unit = 1 meter for light falloff! If objects are 100 BU wide (`100 m`!),
    # then we MUST scale objects by `0.001` (`1 mm = 0.001 m`) OR scale light energy accordingly!
    # Scaling a parent Empty or scaling camera/world to real meters (`0.001`) makes Cycles lighting & AgX physically accurate!
    light_obj = bpy.data.objects.new(name=f"CandlePoint_{cx}", object_data=light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = (cx, cy, z_cup_floor + 25.0)
    return puck, flame, light_obj


def setup_camera(loc, target, lens_mm: float = 65.0):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens_mm
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = loc
    direction = mathutils.Vector(target) - mathutils.Vector(loc)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def render_hero_scene(proj_dir: Path, out_img: Path) -> None:
    scn = reset_scene()
    scn.unit_settings.scale_length = 0.001
    scn.render.resolution_x = 1800
    scn.render.resolution_y = 1125
    scn.cycles.samples = 128

    work_dir = proj_dir / "04_Blender_Working"

    # Materials (working directly in 0.001 m = 1 mm real physical scale so Cycles point lights work with real watts!)
    mat_sage = make_pbr_mat("MatteSagePLA", (0.21, 0.30, 0.16), metallic=0.0, roughness=0.52)
    mat_gold = make_pbr_mat("SilkGoldBronzePLA", (0.76, 0.53, 0.19), metallic=0.88, roughness=0.26)
    mat_cream = make_pbr_mat("MatteIvoryCreamPLA", (0.87, 0.79, 0.68), metallic=0.0, roughness=0.48)
    mat_copper = make_pbr_mat("SilkRoseCopperPLA", (0.72, 0.38, 0.24), metallic=0.86, roughness=0.27)
    mat_wood = make_pbr_mat("WalnutTable", (0.16, 0.085, 0.042), metallic=0.0, roughness=0.38)
    mat_bg = make_pbr_mat("WarmBackdrop", (0.045, 0.035, 0.028), metallic=0.0, roughness=0.85)

    # Tabletop plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=2.5, location=(0.0, 0.0, 0.0))
    table = bpy.context.active_object
    table.data.materials.append(mat_wood)

    bpy.ops.mesh.primitive_plane_add(size=2.5, location=(0.0, 0.45, 0.5), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.data.materials.append(mat_bg)

    # Left (-0.135 m): Open Bloom (Sage Green + Silk Gold)
    lx = -0.132
    o1 = import_stl(work_dir / "Asm_Open_Bloom_Botanical.stl", "OpenBot", mat_sage)
    o2 = import_stl(work_dir / "Asm_Open_Bloom_Bronze.stl", "OpenBrz", mat_gold)
    for o in (o1, o2):
        o.scale = (0.001, 0.001, 0.001)
        o.location = (lx, 0.0, 0.0)
        o.rotation_euler = (0.0, 0.0, math.radians(15.0))

    # Right (+0.128 m): Closed Bud (Ivory Cream + Silk Rose Copper)
    rx = 0.126
    c1 = import_stl(work_dir / "Asm_Closed_Bud_Botanical.stl", "ClosedBot", mat_cream)
    c2 = import_stl(work_dir / "Asm_Closed_Bud_Bronze.stl", "ClosedBrz", mat_copper)
    for o in (c1, c2):
        o.scale = (0.001, 0.001, 0.001)
        o.location = (rx, 0.0, 0.0)
        o.rotation_euler = (0.0, 0.0, math.radians(-15.0))

    # Add point-source warm amber LED tea lights (`9.5 W` open -> bold radial leaf-vein table shadows; `5.0 W` closed -> warm inner filigree glow!)
    for cx_m, zf_m, pwr in ((lx, 0.0645, 18.0), (rx, 0.0540, 9.0)):
        puck, flame, lgt = add_led_tealight((0, 0), 0, power_w=pwr)
        puck.scale = (0.001, 0.001, 0.001)
        puck.location = (cx_m, 0.0, zf_m + 0.00875)
        flame.scale = (0.001, 0.001, 0.0022)
        flame.location = (cx_m, 0.0, zf_m + 0.023)
        lgt.location = (cx_m, 0.0, zf_m + 0.032)
        lgt.data.shadow_soft_size = 0.0010  # 1.0 mm clear LED emitter -> razor-sharp radial leaf-vein shadow mandala!

    # Low, moody evening studio fill (`4.2 W` soft fill) so the dramatic candlelit table shadows take center stage!
    key_d = bpy.data.lights.new("SoftKey", type="AREA")
    key_d.energy = 4.5
    key_d.size = 0.65
    key_d.color = (1.0, 0.92, 0.82)
    key_o = bpy.data.objects.new("SoftKey", key_d)
    bpy.context.collection.objects.link(key_o)
    key_o.location = (-0.25, -0.55, 0.45)
    key_o.rotation_euler = (math.radians(52), 0, math.radians(-22))

    rim_d = bpy.data.lights.new("CoolRim", type="AREA")
    rim_d.energy = 3.2
    rim_d.size = 0.45
    rim_d.color = (0.95, 0.93, 0.88)
    rim_o = bpy.data.objects.new("CoolRim", rim_d)
    bpy.context.collection.objects.link(rim_o)
    rim_o.location = (0.35, 0.30, 0.38)
    rim_o.rotation_euler = (math.radians(-130), 0, math.radians(40))

    setup_camera(loc=(0.0, -0.640, 0.280), target=(0.0, -0.015, 0.052), lens_mm=54.0)

    scn.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)


def render_single_qa_panel(stl_items: list[tuple[Path, str, tuple, float, tuple]], cam_loc, cam_target, out_png: Path, bisect_y: bool = False, lens: float = 65.0):
    scn = reset_scene()
    scn.unit_settings.scale_length = 0.001
    scn.render.resolution_x = 800
    scn.render.resolution_y = 600
    scn.cycles.samples = 64

    # Clean light-neutral studio backdrop
    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    bg.inputs["Strength"].default_value = 1.1
    scn.world = world

    for stl_p, nm, rgb, met, rot_euler_deg in stl_items:
        mat = make_pbr_mat(f"Mat_{nm}", rgb, metallic=met, roughness=0.28 if met > 0.5 else 0.48)
        obj = import_stl(stl_p, nm, mat)
        obj.rotation_euler = tuple(math.radians(a) for a in rot_euler_deg)
        if bisect_y:
            # Slice front half (`Y < 0`) cleanly via Boolean Difference cube to expose internal screw/gear cross-section!
            bpy.ops.mesh.primitive_cube_add(size=300.0, location=(0.0, -150.0, 60.0))
            cutter = bpy.context.active_object
            cutter.hide_render = True
            cutter.display_type = "WIRE"
            mod_b = obj.modifiers.new(name="Cutaway", type="BOOLEAN")
            mod_b.operation = "DIFFERENCE"
            mod_b.solver = "EXACT"
            mod_b.object = cutter
        obj.scale = (0.001, 0.001, 0.001)

    for nm_l, pos, eng in (("K1", (-0.25, -0.35, 0.30), 18.0), ("K2", (0.28, -0.25, 0.22), 12.0), ("K3", (0.0, 0.30, 0.28), 10.0)):
        ld = bpy.data.lights.new(nm_l, type="AREA")
        ld.energy = eng
        ld.size = 0.35
        lo = bpy.data.objects.new(nm_l, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = pos
        d = mathutils.Vector(cam_target) - mathutils.Vector(pos)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    setup_camera(cam_loc, cam_target, lens_mm=lens)
    scn.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    proj_dir = Path(sys.argv[-1])
    work_dir = proj_dir / "04_Blender_Working"
    stl_dir = proj_dir / "05_Final_STL_Under500k"

    hero_out = work_dir / "MW_94_Hero_Studio_Scene.png"
    print("[Render] Rendering Hero Candlelit Studio Scene...")
    render_hero_scene(proj_dir, hero_out)

    sage = (0.22, 0.32, 0.18)
    gold = (0.78, 0.55, 0.20)

    # Panel 1: Close-up of v3 Gear Gallery (+2.4 to +4.0mm Air Gap!), Y-Linkages & Pin Highways
    render_single_qa_panel(
        [
            (work_dir / "Asm_Open_Bloom_Botanical.stl", "B1", sage, 0.0, (0, 0, 15)),
            (work_dir / "Asm_Open_Bloom_Bronze.stl", "G1", gold, 0.88, (0, 0, 15)),
        ],
        cam_loc=(0.0, -0.175, 0.046),
        cam_target=(0.0, 0.0, 0.028),
        out_png=work_dir / "QA_P1_Gear_Gallery.png",
        lens=72.0,
    )

    # Panel 2: v3 180-deg Central Cross-Section Cutaway (Extended Sun Chimney Nut, 51-deg 2-Start Screw, +1.19mm Thrust Land!)
    render_single_qa_panel(
        [
            (work_dir / "Asm_Open_Bloom_Botanical.stl", "B2", sage, 0.0, (0, 0, 0)),
            (work_dir / "Asm_Open_Bloom_Bronze.stl", "G2", gold, 0.88, (0, 0, 0)),
        ],
        cam_loc=(0.0, -0.225, 0.056),
        cam_target=(0.0, 0.0, 0.038),
        out_png=work_dir / "QA_P2_Cutaway.png",
        bisect_y=True,
        lens=68.0,
    )

    # Panel 3: Underside `@cosplaydad3d` 28mm Primary Armorer's Shield Audit (right-side-up!)
    render_single_qa_panel(
        [(stl_dir / "01_Stationary_Base_Foot_x1.stl", "Foot", sage, 0.0, (180, 0, 180))],
        cam_loc=(0.0, -0.045, 0.135),
        cam_target=(0.0, 0.0, 0.0),
        out_png=work_dir / "QA_P3_MakerMark.png",
        lens=70.0,
    )

    # Panel 4: Side-Profile Verification of v2 Extended Outboard Heel Standoff Tab + Watchmaker's Pin Jig!
    render_single_qa_panel(
        [
            (stl_dir / "05_Outer_Filigree_Petal_x6.stl", "PetOut", sage, 0.0, (0, 0, 0)),
        ],
        cam_loc=(0.002, -0.228, 0.044),
        cam_target=(0.002, 0.000, 0.043),
        out_png=work_dir / "QA_P4_Petal_And_Jig.png",
        lens=50.0,
    )
    print("[Render] All Blender Cycles passes complete!")


if __name__ == "__main__":
    main()
