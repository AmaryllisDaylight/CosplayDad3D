#!/usr/bin/env python3
"""
6-Panel Headless Blender 5.2 Studio Verification Sheet Renderer
for `MW_35_EmberCore_Holy_Hand_Grenade` Gothic Reliquary Stand.

Renders:
  Panel 1: Hero 3/4 Seated (Grenade in Antique Gold + Stand in Dark Gunmetal/Bronze)
  Panel 2: Front Elevation Seated (-Y view — Hero Skull framed directly over Gothic Arch!)
  Panel 3: Side Elevation Seated (+X/+Y angled view — Spoon Lever Clearance Audit!)
  Panel 4: Stand Alone Hero 3/4 (showing Gothic Arches, Pierced Flying Buttresses & Claws)
  Panel 5: Stand Top-Down View (showing Concave Cradle Seats & 8-Ray Compass-Rose Altar Floor)
  Panel 6: Stand Bottom Underside View (verifying crisp `@CosplayDad3D` Primary Armorer's Shield!)

Usage:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python scripts/render_mw35_stand_verify.py -- [z_rest_mm]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Parse optional CLI args after `--`
argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_35_EmberCore_Holy_Hand_Grenade"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
PHOTO_DIR = PROJ_DIR / "07_Real_Print_Photos"

STAND_STL = STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_8_Gothic_Reliquary_Stand_mm.stl"
LED1_STL = STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl"
LED2_STL = STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl"
QA_JSON = WORK_DIR / "mw35_gothic_reliquary_stand_qa.json"

z_rest = 20.82
if argv:
    z_rest = float(argv[0])
elif QA_JSON.exists():
    z_rest = float(json.loads(QA_JSON.read_text(encoding="utf-8")).get("seated_z_rest_mm", 20.82))

OUT_DIR = WORK_DIR / "_stand_renders"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_SHEET = WORK_DIR / "mw35_gothic_reliquary_stand_verify_6panel.jpg"


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _import_stl(path: Path, name: str):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.name = name
    # Smooth shading with sharp-edge split via angle or flat-shaded crisp architectural facets
    return obj


def _make_material(name: str, rgba: tuple[float, float, float, float], metallic: float, roughness: float, emission_rgba=None, emission_strength: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_rgba is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = emission_rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _point_camera(cam_obj, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float = 55.0) -> None:
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def _setup_lighting() -> None:
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.045, 0.050, 0.062, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    def _add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Warm museum key, cool fill, golden rim + subtle under-light for underside view
    _add_area("KeyLight", (250, -300, 310), (0, 0, 80), 680000, 200, (1.0, 0.94, 0.86))
    _add_area("FillLight", (-270, -210, 175), (0, 0, 65), 340000, 240, (0.80, 0.88, 1.0))
    _add_area("RimLight", (-140, 290, 260), (0, 0, 95), 420000, 180, (1.0, 0.84, 0.58))
    _add_area("LowFill", (180, -260, 48), (0, 0, 35), 220000, 140, (1.0, 0.90, 0.76))

    # Optional EmberCore glowing interior orb light (warm magma amber) inside the grenade!
    pd = bpy.data.lights.new(name="EmberCoreGlow", type="POINT")
    pd.energy = 32000.0
    pd.shadow_soft_size = 20.0
    pd.color = (1.0, 0.36, 0.06)
    po = bpy.data.objects.new("EmberCoreGlow", pd)
    bpy.context.collection.objects.link(po)
    po.location = Vector((0.0, 0.0, z_rest + 55.4))

    # Secondary under-orb glow light so magma firelight spills dramatically through the 4 cathedral arches onto the altar & table!
    pd2 = bpy.data.lights.new(name="AltarGlow", type="POINT")
    pd2.energy = 16000.0
    pd2.shadow_soft_size = 14.0
    pd2.color = (1.0, 0.34, 0.04)
    po2 = bpy.data.objects.new("AltarGlow", pd2)
    bpy.context.collection.objects.link(po2)
    po2.location = Vector((0.0, 0.0, z_rest - 4.0))

    # Bottom inspection raking light (off by default, toggled on only for Panel 6!)
    bd = bpy.data.lights.new(name="BottomKeyLight", type="AREA")
    bd.energy = 340000.0
    bd.size = 140.0
    bd.color = (1.0, 0.95, 0.88)
    bo = bpy.data.objects.new("BottomKeyLight", bd)
    bpy.context.collection.objects.link(bo)
    bo.location = Vector((110, -130, -240))
    bo.rotation_euler = (Vector((0, 0, 0)) - bo.location).to_track_quat("-Z", "Y").to_euler()
    bo.hide_render = True
    return bo, po, po2


def main() -> None:
    _clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    bottom_light, ember_light, altar_light = _setup_lighting()

    # Subtle dark slate tabletop plane
    bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0.0, 0.0, -0.05))
    floor = bpy.context.active_object
    floor.name = "TableFloor"
    floor_mat = _make_material("SlateTable", (0.055, 0.058, 0.068, 1.0), metallic=0.18, roughness=0.42)
    floor.data.materials.append(floor_mat)

    # Import Stand + Grenade Shells
    stand = _import_stl(STAND_STL, "GothicStand")
    # Rich burnished cathedral-bronze / antiqued-brass material so all gothic arches & colonnettes pop!
    stand_mat = _make_material("ReliquaryBronze", (0.50, 0.41, 0.25, 1.0), metallic=0.78, roughness=0.32)
    stand.data.materials.append(stand_mat)

    led1 = _import_stl(LED1_STL, "GrenadeUpper")
    led2 = _import_stl(LED2_STL, "GrenadeLower")
    led1.location.z = z_rest
    led2.location.z = z_rest
    gold_mat = _make_material("AntiqueGold", (0.85, 0.68, 0.27, 1.0), metallic=0.88, roughness=0.26)
    led1.data.materials.append(gold_mat)
    led2.data.materials.append(gold_mat)

    # Glowing frosted magma diffuser sphere inside the grenade so the bottom arch glow reads clearly!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=43.5, location=(0.0, 0.0, z_rest + 55.4))
    glow_orb = bpy.context.active_object
    glow_orb.name = "EmberDiffuserOrb"
    glow_mat = _make_material("EmberGlow", (1.0, 0.42, 0.08, 1.0), metallic=0.0, roughness=0.4, emission_rgba=(1.0, 0.38, 0.05, 1.0), emission_strength=6.5)
    glow_orb.data.materials.append(glow_mat)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.clip_start = 1.0
    cam_data.clip_end = 5000.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    def _set_grenade_visible(vis: bool) -> None:
        for o in (led1, led2, glow_orb):
            o.hide_render = not vis
        ember_light.hide_render = not vis
        altar_light.hide_render = not vis

    shots = [
        # (filename, label, grenade_vis, floor_vis, bot_light, cam_loc, cam_target, lens)
        ("01_seated_3q.png",     "1. SEATED HERO 3/4 (FULL SILHOUETTE + ARCH GLOW)", True,  True,  False, (265, -340, 175), (0, 0, 112), 48),
        ("02_seated_front.png",  "2. SEATED FRONT (-Y SKULL OVER GOTHIC ARCH)",      True,  True,  False, (0,   -415, 118), (0, 0, 114), 50),
        ("03_seated_spoon.png",  "3. SPOON LEVER CLEARANCE (+X ARCH PROFILE)",       True,  True,  False, (215, -145, 76),  (18, 0, 58), 60),
        ("04_stand_3q.png",      "4. STAND ALONE 3/4 (COLONNETTES + BUTTRESSES)",    False, True,  False, (165, -210, 108), (0, 0, 34),  52),
        ("05_stand_top.png",     "5. TOP-DOWN (SPHERICAL SEATS + 8-RAY ALTAR)",      False, True,  False, (0,   -18,  265), (0, 0, 18),  56),
        ("06_stand_bottom.png",  "6. FLAT Z=0 UNDERSIDE (@CosplayDad3D SHIELD)",     False, False, True,  (0,    0.1,-235), (0, 0, 0),   65),
    ]

    for fname, label, g_vis, f_vis, b_vis, cloc, ctgt, lens in shots:
        _set_grenade_visible(g_vis)
        floor.hide_render = not f_vis
        bottom_light.hide_render = not b_vis
        _point_camera(cam, cloc, ctgt, lens=lens)
        if fname == "06_stand_bottom.png":
            cam.location = Vector((0.0, 0.0, -230.0))
            cam.rotation_euler = (math.radians(180.0), 0.0, 0.0)
            cam.data.lens = 65.0
        out_p = OUT_DIR / fname
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)

    print(f"Rendered all 6 panels cleanly into {OUT_DIR}")


if __name__ == "__main__":
    main()
