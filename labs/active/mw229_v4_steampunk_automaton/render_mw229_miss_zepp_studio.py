#!/usr/bin/env python3
"""
Headless Blender 5.2 Cycles GPU Studio Showcase Renderer for MW_229 v4 Victorian Steampunk Automaton
====================================================================================================
Renders two crisp 1800x1250 studio photos into `02_Paint_And_Finish_Concepts/`:
  1. `MW_229_Hero_Studio_Showcase.jpg` — Full Victorian Midnight Navy & Brass Gold
     "Miss Zepp — Team Velocity" Steampunk Science Automaton on a warm classroom oak desk:
     sculpted S-curve Victorian hand-crank w/ chunky turned brass grip, 3 bolted Nautilus
     teardrop-arch front viewing portholes, 4 corner gear-feet, front-right bolted pressure
     gauge, swept side steam pipes, 6 chunky 3D-printed brass quarter-turn cam-lock bolts,
     7 golden steam-pistons dancing below the drop-on riveted Sign (`MISS ZEPP` / `TEAM VELOCITY`),
     rear exposed Skyline watchmaker gears, Geared + Beaded Side-Pinned 4-Ring Atom floating
     wide-open in the pierced Victorian Meridian Cradle, & Geneva Horology wrapped Pen Cup!
  2. `MW_229_Open_Clockwork_Drivetrain_View.jpg` — Exploded 3-tier engine-block clamshell view
     showing all 4 one-piece monolithic rotors seated in true half-round bearing saddles, the
     clamshell deck + bearing caps, the Gearbox Hood + vertical Orrery spindle, the 6 chunky
     brass quarter-turn bolts, and the separate drop-on Sign sub-assembly!

Run via:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --python render_mw229_miss_zepp_studio.py -- <MODEL_DIR>
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv
custom_args = argv[argv.index("--") + 1 :] if "--" in argv else []
MODEL_DIR = Path(
    custom_args[0]
    if custom_args
    else r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"
)
STL_DIR = MODEL_DIR / "05_Final_STL_Under500k"
OUT_DIR = MODEL_DIR / "02_Paint_And_Finish_Concepts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Exact MW_229 v4 single-source-of-truth coordinates (mirrors build_mw229_v4_steampunk.py!)
Y_CAM = -13.00
Z_CAM = 26.00
Y_CRANK = +17.00
Z_CRANK = Z_CAM + math.sqrt(42.24**2 - (Y_CAM - Y_CRANK) ** 2)  # 55.7358 mm
Z_SPLIT_LOW = 40.00
DECK_THICK = 8.50
Z_DECK_TOP = Z_SPLIT_LOW + DECK_THICK  # 48.50 mm
Z_HOOD_TOP = 85.50

CAM_XS = [-43.0, -29.0, -15.0, -1.0, +13.0, +27.0, +41.0]
CAM_R = 9.40
CAM_ECC = 2.80

BEVEL_Z_MOUNT = 18.30
DROP_SPUR_X = -109.00
ORRERY_X = -82.50
SKY_IN_X = -35.50
SKY_SPUR_Y0 = +42.20
SKY_SPUR_Y1 = +47.80
SKY_G1_XZ = (SKY_IN_X, Z_CRANK)
SKY_G2_XZ = (-23.50, Z_CRANK + math.sqrt(40.24**2 - (-23.5 - SKY_IN_X) ** 2))
SKY_G3_XZ = (-23.50 + math.sqrt(44.24**2 - 6.00**2), SKY_G2_XZ[1] + 6.00)

BANNER_XC = +2.00
SIGN_Y_FRONT = -4.00
SIGN_Y_BACK = +5.50
SUB_Z0_ASSY, SUB_Z1_ASSY = 66.00, 83.60
MAIN_Z0_ASSY, MAIN_Z1_ASSY = 87.00, 111.00
CUP_XY = (+83.50, +10.00)
CONSOLE_L_XC = -82.00
CONSOLE_R_XC = +80.50
CONSOLE_ZC = 26.20
CONSOLE_Y_BACK = -38.20
ESCUTCHEON_XC = -1.00
ESCUTCHEON_POCKET_DEPTH = 1.00
MAIN_BOLT_XYS = [(-78.0, -28.8), (+106.5, -28.8), (+106.5, +46.8), (-82.0, +46.8)]
HOOD_BOLT_XYS = [(-78.0, -10.5), (-9.0, +28.0)]


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        alpha,
    )


def make_mat(name: str, hex_col: str, metallic: float = 0.0, roughness: float = 0.36) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and metallic > 0.3:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.20
    return mat


def import_stl(stl_name: str, obj_name: str) -> bpy.types.Object:
    p = STL_DIR / stl_name
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(p))
    else:
        bpy.ops.import_mesh.stl(filepath=str(p))
    obj = bpy.context.selected_objects[0]
    obj.name = obj_name
    bpy.context.view_layer.objects.active = obj
    if hasattr(bpy.ops.object, "shade_auto_smooth"):
        bpy.ops.object.shade_auto_smooth()
    return obj


def shift_mesh_local(obj: bpy.types.Object, vec: tuple[float, float, float]) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.translate(bm, vec=Vector(vec), verts=bm.verts)
    bm.to_mesh(obj.data)
    bm.free()


def assign_z_split_materials(obj: bpy.types.Object, z_threshold: float, mat_lo: bpy.types.Material, mat_hi: bpy.types.Material) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(mat_lo)
    obj.data.materials.append(mat_hi)
    verts = obj.data.vertices
    for poly in obj.data.polygons:
        zc = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices)
        poly.material_index = 1 if zc >= (z_threshold + 0.06) else 0


def split_and_unfold_gyro(obj: bpy.types.Object, mat_gold: bpy.types.Material, center_world: tuple[float, float, float], spin_z_deg: float) -> list[bpy.types.Object]:
    obj.data.materials.clear()
    obj.data.materials.append(mat_gold)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.mesh.separate(type="LOOSE")
    parts = sorted(list(bpy.context.selected_objects), key=lambda o: o.dimensions.x, reverse=True)

    rx90 = Matrix.Rotation(math.radians(90.0), 4, "X")
    ry90 = Matrix.Rotation(math.radians(90.0), 4, "Y")
    stand_upright = Matrix.Rotation(math.radians(90.0), 4, "X")
    tilt_z = Matrix.Rotation(math.radians(spin_z_deg), 4, "Z")

    axes = ["Y", "X", "Y"]
    cur_r = Matrix.Identity(4)
    for idx, p in enumerate(parts):
        # Strip the two tiny built-in breakaway pin support pedestals (`|x|>31.2, z<4.2`) for clean post-snapoff showcase!
        if idx == 0:
            bm = bmesh.new()
            bm.from_mesh(p.data)
            kill_v = [v for v in bm.verts if abs(v.co.x) > 30.8 and ((abs(v.co.x) < 38.2 and v.co.z < 4.18) or (abs(v.co.x) >= 38.2 and v.co.z < 3.22))]
            if kill_v:
                bmesh.ops.delete(bm, geom=kill_v, context="VERTS")
                bm.to_mesh(p.data)
            bm.free()
        shift_mesh_local(p, (0.0, 0.0, -6.80))
        if idx > 0 and idx - 1 < len(axes):
            cur_r = cur_r @ (ry90 if axes[idx - 1] == "Y" else rx90)
        p.matrix_world = Matrix.Translation(Vector(center_world)) @ tilt_z @ stand_upright @ cur_r
    return parts


def add_scale_pens(mat_navy: bpy.types.Material, mat_gold: bpy.types.Material, mat_wood_pen: bpy.types.Material) -> list[bpy.types.Object]:
    props: list[bpy.types.Object] = []
    cx, cy = CUP_XY
    pen_specs = [
        (cx - 8.0, cy + 4.0, 146.0, 4.1, (-0.14, -0.09, 0.0), mat_navy),
        (cx + 7.0, cy + 5.0, 152.0, 3.8, (-0.11, +0.12, 0.0), mat_gold),
        (cx + 1.0, cy - 6.0, 158.0, 3.6, (+0.12, +0.05, 0.0), mat_wood_pen),
    ]
    for px, py, plen, prad, rot, pmat in pen_specs:
        bpy.ops.mesh.primitive_cylinder_add(radius=prad, depth=plen, vertices=32, location=(px, py, Z_DECK_TOP + 26.0 + 0.5 * plen * 0.84))
        pen = bpy.context.active_object
        pen.rotation_euler = Euler(rot, "XYZ")
        pen.data.materials.append(pmat)
        props.append(pen)
    return props


def configure_render(scene: bpy.types.Scene) -> None:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1250
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.cycles.samples = 80
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True

    vt_ids = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_ids:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.20

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            if hasattr(prefs, "refresh_devices"):
                prefs.refresh_devices()
            else:
                prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue


def build_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_render(scene)

    mat_navy = make_mat("Victorian_Midnight_Navy", "#1A325A", metallic=0.08, roughness=0.34)
    mat_gold = make_mat("Victorian_Brass_Gold", "#DDA83B", metallic=0.78, roughness=0.22)
    mat_desk = make_mat("Classroom_Oak_Desk", "#B5895A", metallic=0.0, roughness=0.52)
    mat_white = make_mat("Expo_White", "#F2F4F7", metallic=0.0, roughness=0.25)
    mat_pencil = make_mat("Cedar_Pencil", "#D99B43", metallic=0.0, roughness=0.45)

    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0.0, 0.0, 0.0))
    desk = bpy.context.active_object
    desk.data.materials.append(mat_desk)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_rgba("#EAECEF")
    bg.inputs["Strength"].default_value = 0.88

    lights = [
        ("KeyLight", (-220.0, -310.0, 280.0), 76000.0, 230.0, "#FFF8EC"),
        ("FillLight", (+290.0, -230.0, 200.0), 42000.0, 250.0, "#EEF5FF"),
        ("RimLight", (-30.0, +270.0, 260.0), 52000.0, 190.0, "#FFE9B8"),
    ]
    for l_name, loc, power, sz, col in lights:
        ld = bpy.data.lights.new(name=l_name, type="AREA")
        ld.energy = power
        ld.size = sz
        ld.color = hex_rgba(col)[:3]
        lo = bpy.data.objects.new(name=l_name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 70.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # Exact kinematic angle `+132 deg`: S-curve crank points proudly UP-and-FORWARD showing full arm + turned grip in silhouette!
    crank_deg = 132.0
    cam_deg = -crank_deg * (24.0 / 18.0)

    # 1. Steampunk Boiler Chassis (`01`), Upside-Down Clamshell Deck (`02A`), Gearbox Hood (`02B`), Drop-On Sign (`03`)
    p01 = import_stl("MW_229_01_Navy_Steampunk_Boiler_Chassis.stl", "Boiler_Chassis")
    p01.data.materials.append(mat_navy)

    p02a = import_stl("MW_229_02A_Navy_Upper_Clamshell_Bearing_Deck.stl", "Clamshell_Deck")
    p02a.data.materials.append(mat_navy)
    p02a.matrix_world = Matrix.Translation(Vector((0.0, 0.0, Z_DECK_TOP))) @ Matrix.Rotation(math.radians(180.0), 4, "X")

    p02b = import_stl("MW_229_02B_Navy_Steampunk_Gearbox_Hood.stl", "Gearbox_Hood")
    p02b.data.materials.append(mat_navy)
    p02b.location = (0.0, 0.0, Z_DECK_TOP)

    p03 = import_stl("MW_229_03_Navy_Steampunk_Sign_Housing.stl", "Sign_Housing")
    p03.data.materials.append(mat_navy)
    p03.matrix_world = Matrix.Translation(Vector((0.0, SIGN_Y_BACK, 0.0))) @ Matrix.Rotation(math.radians(+90.0), 4, "X")

    # 2. Two-Tone Z-Layer-Split S-Wave Name Banners (`13A`, `13B`)
    pl_main = import_stl("MW_229_13A_Plaque_MISS_ZEPP_Wave_Crest.stl", "Plaque_MISS_ZEPP")
    assign_z_split_materials(pl_main, z_threshold=3.60, mat_lo=mat_navy, mat_hi=mat_gold)
    pl_main.matrix_world = Matrix.Translation(Vector((BANNER_XC, SIGN_Y_FRONT + 2.85, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY)))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    pl_sub = import_stl("MW_229_13B_Subtitle_TeamVelocity_7thGradeScience.stl", "Plaque_TEAM_VELOCITY")
    assign_z_split_materials(pl_sub, z_threshold=3.60, mat_lo=mat_navy, mat_hi=mat_gold)
    pl_sub.matrix_world = Matrix.Translation(Vector((BANNER_XC, SIGN_Y_FRONT + 2.85, 0.5 * (SUB_Z0_ASSY + SUB_Z1_ASSY)))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    # 2B. Pop-In Flat 2-Color Front Consoles (`14A` Pressure Gauge, `14B` Gear Window) & Countersunk Brass Escutcheon (`14C`)!
    con_gauge = import_stl("MW_229_14A_Console_Pressure_Gauge.stl", "Console_Pressure_Gauge")
    assign_z_split_materials(con_gauge, z_threshold=3.60, mat_lo=mat_navy, mat_hi=mat_gold)
    con_gauge.matrix_world = Matrix.Translation(Vector((CONSOLE_R_XC, CONSOLE_Y_BACK, CONSOLE_ZC))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    con_gears = import_stl("MW_229_14B_Console_Gear_Window.stl", "Console_Gear_Window")
    assign_z_split_materials(con_gears, z_threshold=3.60, mat_lo=mat_navy, mat_hi=mat_gold)
    con_gears.matrix_world = Matrix.Translation(Vector((CONSOLE_L_XC, CONSOLE_Y_BACK, CONSOLE_ZC))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    esc_plate = import_stl("MW_229_14C_Gold_Piston_Escutcheon_Plate.stl", "Piston_Escutcheon_Plate")
    esc_plate.data.materials.append(mat_gold)
    esc_plate.location = (ESCUTCHEON_XC, Y_CAM, Z_DECK_TOP - ESCUTCHEON_POCKET_DEPTH + 0.06)

    # 3. Four Monolithic Rotors (`04A`, `05`, `06`, `07A`) + 7 Steampunk Wave Pistons (`04B`)
    cam_m = import_stl("MW_229_04A_Gold_Monolithic_Wave_Camshaft.stl", "Monolithic_Wave_Camshaft")
    cam_m.data.materials.append(mat_gold)
    cam_m.matrix_world = Matrix.Translation(Vector((DROP_SPUR_X, Y_CAM, Z_CAM))) @ Matrix.Rotation(math.radians(cam_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    wave_pistons: list[bpy.types.Object] = []
    for i, cx in enumerate(CAM_XS):
        th_rad = math.radians(cam_deg + i * 60.0)
        dy_c = CAM_ECC * math.cos(th_rad)
        dz_c = CAM_ECC * math.sin(th_rad)
        y_touch = max(-2.90, min(+2.90, dy_c))
        z_cam_top = Z_CAM + dz_c + math.sqrt(max(0.0, CAM_R**2 - (y_touch - dy_c) ** 2))
        wp = import_stl("MW_229_04B_Gold_Steampunk_Wave_Piston.stl", f"Wave_Piston_{i+1}")
        wp.data.materials.append(mat_gold)
        wp.location = (cx, Y_CAM, z_cam_top + 0.30)
        wave_pistons.append(wp)

    crk_sh = import_stl("MW_229_05_Gold_Monolithic_Main_Crank_Shaft.stl", "Monolithic_Crank_Shaft")
    crk_sh.data.materials.append(mat_gold)
    crk_sh.matrix_world = Matrix.Translation(Vector((DROP_SPUR_X, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    comp_sky = import_stl("MW_229_06_Gold_Compound_Skyline_BevelSpur.stl", "Compound_Skyline_Drive")
    comp_sky.data.materials.append(mat_gold)
    comp_sky.matrix_world = Matrix.Translation(Vector((SKY_IN_X, SKY_SPUR_Y1 + 6.80, Z_CRANK))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Y") @ Matrix.Rotation(math.radians(+90.0), 4, "X")

    orr_sp = import_stl("MW_229_07A_Gold_Orrery_Bevel_Spindle.stl", "Orrery_Bevel_Spindle")
    orr_sp.data.materials.append(mat_gold)
    orr_sp.matrix_world = Matrix.Translation(Vector((ORRERY_X, Y_CRANK, Z_CRANK + BEVEL_Z_MOUNT + 23.80))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")

    # 4. Exposed Rear Skyline Watchmaker Gears (`07B`, `07C`) + Brass Standoff Axles (`07D`)
    sky2 = import_stl("MW_229_07B_Gold_Skyline_Crown_24T.stl", "Skyline_Crown_24T")
    sky2.data.materials.append(mat_gold)
    sky2.matrix_world = Matrix.Translation(Vector((SKY_G2_XZ[0], SKY_SPUR_Y0, SKY_G2_XZ[1]))) @ Matrix.Rotation(math.radians(-crank_deg * 16.0 / 24.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    sky3 = import_stl("MW_229_07C_Gold_Skyline_Crown_20T.stl", "Skyline_Crown_20T")
    sky3.data.materials.append(mat_gold)
    sky3.matrix_world = Matrix.Translation(Vector((SKY_G3_XZ[0], SKY_SPUR_Y0, SKY_G3_XZ[1]))) @ Matrix.Rotation(math.radians(+crank_deg * 16.0 / 20.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    ax_a = import_stl("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "Skyline_Axle_A")
    ax_a.data.materials.append(mat_gold)
    ax_a.matrix_world = Matrix.Translation(Vector((SKY_G2_XZ[0], +39.00, SKY_G2_XZ[1]))) @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    ax_b = import_stl("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "Skyline_Axle_B")
    ax_b.data.materials.append(mat_gold)
    ax_b.matrix_world = Matrix.Translation(Vector((SKY_G3_XZ[0], +39.00, SKY_G3_XZ[1]))) @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    # 5. Pierced Victorian Meridian Cradle (`09`) + Geared & Beaded Side-Pinned 4-Ring Atom (`08`)
    z_cradle = Z_HOOD_TOP + 2.50  # 88.00 mm
    merid = import_stl("MW_229_09_Gold_Steampunk_Meridian_Cradle.stl", "Meridian_Cradle")
    merid.data.materials.append(mat_gold)
    merid.matrix_world = Matrix.Translation(Vector((ORRERY_X, Y_CRANK, z_cradle))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Z")

    gyro_raw = import_stl("MW_229_08_Gold_Steampunk_Geared_SidePin_Atom_Gyro.stl", "Geared_Atom_Globe")
    gyro_objs = split_and_unfold_gyro(gyro_raw, mat_gold, (ORRERY_X, Y_CRANK, z_cradle + 54.00), spin_z_deg=+crank_deg)

    # 6. Modular Bayonet #5 Tesla Cellular Lab Pen Cup (`10C` Navy Hub + `10A` Gold Cellular Cage + `10B` Navy Hex Liner)
    cup_hub = import_stl("MW_229_10C_Navy_Cup_Bayonet_Hub.stl", "Cup_Bayonet_Hub")
    cup_hub.data.materials.append(mat_navy)
    cup_hub.location = (CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW + 0.15)

    cage = import_stl("MW_229_10A_Gold_Tesla_Cellular_Lab_Cage.stl", "Tesla_Cup_Cage")
    cage.data.materials.append(mat_gold)
    cage.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15)

    cup = import_stl("MW_229_10B_Navy_Hex_Inner_Pen_Cup.stl", "Navy_Inner_Cup")
    cup.data.materials.append(mat_navy)
    cup.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15 + 9.80)

    # 7. Victorian S-Curve Hand-Crank (`11A`), Chunky Turned Grip (`11B`), Captive Handle Pin (`11C` -> +90 Y inward into 11A!)
    hcrk = import_stl("MW_229_11A_Gold_Victorian_SCurve_HandCrank.stl", "Victorian_Hand_Crank")
    hcrk.data.materials.append(mat_gold)
    hcrk.matrix_world = Matrix.Translation(Vector((-125.40, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    hgrip = import_stl("MW_229_11B_Gold_Turned_Crank_Grip.stl", "Turned_Crank_Grip")
    hgrip.data.materials.append(mat_gold)
    shift_mesh_local(hgrip, (0.0, 22.0, 3.60))
    hgrip.matrix_world = Matrix.Translation(Vector((-125.40 - 33.95, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    hpin = import_stl("MW_229_11C_Gold_Captive_Handle_Pin.stl", "Captive_Handle_Pin")
    hpin.data.materials.append(mat_gold)
    shift_mesh_local(hpin, (0.0, 22.0, 0.0))
    hpin.matrix_world = Matrix.Translation(Vector((-125.40 - 33.95, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    # 8. Six Chunky 3D-Printed Brass Quarter-Turn Bayonet Cam-Lock Bolts (`12`)
    main_bolts: list[bpy.types.Object] = []
    for idx, (bx, by) in enumerate(MAIN_BOLT_XYS):
        mb = import_stl("MW_229_12_Gold_QuarterTurn_CamLock_Bolt.stl", f"Main_Bolt_{idx+1}")
        mb.data.materials.append(mat_gold)
        mb.matrix_world = Matrix.Translation(Vector((bx, by, Z_DECK_TOP + 4.20))) @ Matrix.Rotation(math.radians(-90.0), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")
        main_bolts.append(mb)

    hood_bolts: list[bpy.types.Object] = []
    for idx, (hx, hy) in enumerate(HOOD_BOLT_XYS):
        hb = import_stl("MW_229_12_Gold_QuarterTurn_CamLock_Bolt.stl", f"Hood_Bolt_{idx+1}")
        hb.data.materials.append(mat_gold)
        hb.matrix_world = Matrix.Translation(Vector((hx, hy, Z_DECK_TOP + DECK_THICK + 4.20))) @ Matrix.Rotation(math.radians(-90.0), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")
        hood_bolts.append(hb)

    scale_props = add_scale_pens(mat_navy, mat_gold, mat_pencil)

    # Camera Setup
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 54.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # RENDER 1: Hero 3/4 Victorian Classroom Desk Showcase (revealing Open Cam Gallery, 2-Color Consoles, Countersunk Brass Plate, Gothic Bevel Arch & Tesla Cellular Lab Cup!)
    cam.location = (-86.0, -565.0, 178.0)
    look_at = Vector((-8.0, 0.0, 76.0))
    cam.rotation_euler = (look_at - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT_DIR / "MW_229_Hero_Studio_Showcase.jpg")
    bpy.ops.render.render(write_still=True)

    # RENDER 2: Open 3-Tier Engine-Block Clamshell Internals View (zero top cropping!)
    for uo in [p02a, *main_bolts, esc_plate, *wave_pistons, cage, cup]:
        uo.location.y += 145.0
        uo.location.z += 16.0
    for uo in [con_gauge, con_gears]:
        uo.location.z += 22.0
    for uo in [p02b, *hood_bolts, orr_sp, merid, *gyro_objs, sky2, sky3, ax_a, ax_b]:
        uo.location.z += 54.0
        uo.location.y += 65.0
    for uo in [p03, pl_main, pl_sub]:
        uo.location.y += 145.0
        uo.location.z += 60.0
    for sp_o in scale_props:
        sp_o.hide_render = True

    cam.location = (-108.0, -610.0, 365.0)
    look_at2 = Vector((-10.0, +42.0, 84.0))
    cam.rotation_euler = (look_at2 - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT_DIR / "MW_229_Open_Clockwork_Drivetrain_View.jpg")
    bpy.ops.render.render(write_still=True)
    print("[MW_229 v5.0] Rendered Hero & Open-Clamshell Studio Views successfully!")


if __name__ == "__main__":
    build_scene()
