#!/usr/bin/env python3
"""
Headless Blender 5.2 LEGO-Style Step-by-Step Assembly Renderer for MW_229 v4 Steampunk Automaton
================================================================================================
Renders 9 bright, ultra-clear 1440x920 assembly step diagrams into `08_Build_Guide/steps_raw/`
and exports exact 2D projected camera pixel coordinates into `08_Build_Guide/steps_raw/anchors.json`
so Pillow overlays pinpoint-accurate leader lines, numbered badges, and bold action arrows!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

argv = sys.argv
custom_args = argv[argv.index("--") + 1 :] if "--" in argv else []
MODEL_DIR = Path(
    custom_args[0]
    if custom_args
    else r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"
)
STL_DIR = MODEL_DIR / "05_Final_STL_Under500k"
RAW_DIR = MODEL_DIR / "08_Build_Guide" / "steps_raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

RES_X = 1440
RES_Y = 920

# Exact MW_229 v4 single-source-of-truth coordinates
Y_CAM = -13.00
Z_CAM = 26.00
Y_CRANK = +17.00
Z_CRANK = Z_CAM + math.sqrt(42.24**2 - (Y_CAM - Y_CRANK) ** 2)
Z_SPLIT_LOW = 40.00
DECK_THICK = 8.50
Z_DECK_TOP = Z_SPLIT_LOW + DECK_THICK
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


def make_mat(name: str, hex_col: str, metallic: float = 0.0, roughness: float = 0.35, emission: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_rgba(hex_col)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def import_stl(stl_name: str, obj_name: str) -> bpy.types.Object:
    p = STL_DIR / stl_name
    bpy.ops.wm.stl_import(filepath=str(p))
    obj = bpy.context.selected_objects[0]
    obj.name = obj_name
    return obj


def shift_mesh_local(obj: bpy.types.Object, vec: tuple[float, float, float]) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.translate(bm, vec=Vector(vec), verts=bm.verts)
    bm.to_mesh(obj.data)
    bm.free()


def recenter_xy_origin(obj: bpy.types.Object) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    bmesh.ops.translate(bm, vec=Vector((-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), 0.0)), verts=bm.verts)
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


def proj_px(scene: bpy.types.Scene, cam: bpy.types.Object, pt: tuple[float, float, float]) -> list[int]:
    co_2d = world_to_camera_view(scene, cam, Vector(pt))
    return [int(round(co_2d.x * RES_X)), int(round((1.0 - co_2d.y) * RES_Y))]


def configure_cycles(scene: bpy.types.Scene) -> None:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    vt_ids = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_ids:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.25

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


def setup_base_lighting_and_table(scene: bpy.types.Scene) -> tuple[bpy.types.Object, dict[str, bpy.types.Material]]:
    mats = {
        "navy": make_mat("Navy", "#1A335C", metallic=0.06, roughness=0.36),
        "navy_active": make_mat("NavyActive", "#2456A3", metallic=0.06, roughness=0.28, emission=0.09),
        "gold": make_mat("Gold", "#D4A33A", metallic=0.70, roughness=0.26),
        "gold_active": make_mat("GoldActive", "#FFD256", metallic=0.58, roughness=0.20, emission=0.16),
        "table": make_mat("Table", "#F3F5F8", metallic=0.0, roughness=0.75),
    }

    bpy.ops.mesh.primitive_plane_add(size=2400.0, location=(0.0, 0.0, 0.0))
    tbl = bpy.context.active_object
    tbl.data.materials.append(mats["table"])

    world = bpy.data.worlds.new("GuideWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_rgba("#F5F7FA")
    bg.inputs["Strength"].default_value = 1.05

    for l_name, loc, power, sz in [
        ("Key", (-210.0, -330.0, 350.0), 88000.0, 280.0),
        ("Fill", (+290.0, -250.0, 270.0), 54000.0, 300.0),
        ("Back", (0.0, +330.0, 300.0), 58000.0, 260.0),
    ]:
        ld = bpy.data.lights.new(name=l_name, type="AREA")
        ld.energy = power
        ld.size = sz
        lo = bpy.data.objects.new(name=l_name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 45.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("GuideCam")
    cam_d.lens = 52.0
    cam = bpy.data.objects.new("GuideCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, mats


def set_cam(cam: bpy.types.Object, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float = 52.0) -> None:
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def set_only_visible(all_objs: list[bpy.types.Object], vis: list[bpy.types.Object]) -> None:
    vis_set = set(vis)
    for o in all_objs:
        o.hide_render = o not in vis_set


def set_single_mat(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def render_step_0_parts_map(anchors: dict) -> None:
    """Render clean flat tabletop Visual Parts Map for all MW_229 v4 pieces (22 unique parts!)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles(scene)
    cam, mats = setup_base_lighting_and_table(scene)

    objs_pos: dict[str, tuple[float, float, float]] = {}

    # Back row (Y = +106): Navy Clamshell Housing Pieces (`01`, `02A`, `02B`, `03`)
    back_row = [
        ("MW_229_01_Navy_Steampunk_Boiler_Chassis.stl", "p01", (-185.0, +106.0, 0.0), mats["navy"]),
        ("MW_229_02A_Navy_Upper_Clamshell_Bearing_Deck.stl", "p02a", (+72.0, +106.0, 0.0), mats["navy"]),
        ("MW_229_02B_Navy_Steampunk_Gearbox_Hood.stl", "p02b", (+260.0, +112.0, 0.0), mats["navy"]),
    ]
    for fn, key, pos, mat in back_row:
        o = import_stl(fn, key)
        recenter_xy_origin(o)
        set_single_mat(o, mat)
        o.location = pos
        objs_pos[key] = pos

    # Middle row (Y = -8): 4 One-Piece Brass Rotors (laid horizontal for crisp visibility!) + Horology Cup (`10A/10B`) + Sign Frame (`03`)
    cam_m = import_stl("MW_229_04A_Gold_Monolithic_Wave_Camshaft.stl", "cam_m")
    set_single_mat(cam_m, mats["gold"])
    cam_m.matrix_world = Matrix.Translation(Vector((-270.0, +4.0, 20.0))) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
    objs_pos["cam_m"] = (-195.0, +4.0, 20.0)

    crk_m = import_stl("MW_229_05_Gold_Monolithic_Main_Crank_Shaft.stl", "crk_m")
    set_single_mat(crk_m, mats["gold"])
    crk_m.matrix_world = Matrix.Translation(Vector((-80.0, +4.0, 25.0))) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
    objs_pos["crk_m"] = (-35.0, +4.0, 25.0)

    comp_m = import_stl("MW_229_06_Gold_Compound_Skyline_BevelSpur.stl", "comp_m")
    recenter_xy_origin(comp_m)
    set_single_mat(comp_m, mats["gold"])
    comp_m.location = (+42.0, +8.0, 0.0)
    objs_pos["comp_m"] = (+42.0, +8.0, 14.0)

    orr_m = import_stl("MW_229_07A_Gold_Orrery_Bevel_Spindle.stl", "orr_m")
    recenter_xy_origin(orr_m)
    set_single_mat(orr_m, mats["gold"])
    orr_m.location = (+92.0, +8.0, 0.0)
    objs_pos["orr_m"] = (+92.0, +8.0, 16.0)

    p03 = import_stl("MW_229_03_Navy_Steampunk_Sign_Housing.stl", "p03")
    recenter_xy_origin(p03)
    set_single_mat(p03, mats["navy"])
    p03.location = (+180.0, +6.0, 0.0)
    objs_pos["p03"] = (+180.0, +6.0, 8.0)

    cage = import_stl("MW_229_10A_Gold_Tesla_Cellular_Lab_Cage.stl", "cage")
    recenter_xy_origin(cage)
    set_single_mat(cage, mats["gold"])
    cage.location = (+275.0, +8.0, 0.0)
    objs_pos["cage"] = (+275.0, +8.0, 44.0)

    cup = import_stl("MW_229_10B_Navy_Hex_Inner_Pen_Cup.stl", "cup")
    recenter_xy_origin(cup)
    set_single_mat(cup, mats["navy"])
    cup.location = (+275.0, -82.0, 0.0)
    objs_pos["cup"] = (+275.0, -82.0, 42.0)

    hub = import_stl("MW_229_10C_Navy_Cup_Bayonet_Hub.stl", "cup_hub")
    recenter_xy_origin(hub)
    set_single_mat(hub, mats["navy"])
    hub.location = (+275.0, -148.0, 0.0)
    objs_pos["cup_hub"] = (+275.0, -148.0, 10.0)

    esc = import_stl("MW_229_14C_Gold_Piston_Escutcheon_Plate.stl", "esc_plate")
    recenter_xy_origin(esc)
    set_single_mat(esc, mats["gold"])
    esc.location = (-156.0, -34.0, 0.0)
    objs_pos["esc_plate"] = (-156.0, -34.0, 6.0)

    c14a = import_stl("MW_229_14A_Console_Pressure_Gauge.stl", "con_14a")
    recenter_xy_origin(c14a)
    assign_z_split_materials(c14a, 3.60, mats["navy"], mats["gold"])
    c14a.location = (+162.0, -152.0, 0.0)
    objs_pos["con_14a"] = (+162.0, -152.0, 4.0)

    c14b = import_stl("MW_229_14B_Console_Gear_Window.stl", "con_14b")
    recenter_xy_origin(c14b)
    assign_z_split_materials(c14b, 3.60, mats["navy"], mats["gold"])
    c14b.location = (+214.0, -152.0, 0.0)
    objs_pos["con_14b"] = (+214.0, -152.0, 4.0)

    # Front row (Y = -98): Crank Set (`11A/B/C`), 7 Wave Pistons (`04B`), 6 Brass Cam-Lock Bolts (`12`), Atom + Cradle (`08/09`), Skyline Gears (`07B/C/D`), Name Banners (`13A/B`)
    front_items = [
        ("MW_229_11A_Gold_Victorian_SCurve_HandCrank.stl", "crk_arm", (-285.0, -96.0, 0.0), mats["gold"]),
        ("MW_229_11B_Gold_Turned_Crank_Grip.stl", "crk_grp", (-254.0, -92.0, 0.0), mats["gold"]),
        ("MW_229_11C_Gold_Captive_Handle_Pin.stl", "crk_pin", (-230.0, -92.0, 0.0), mats["gold"]),
        ("MW_229_08_Gold_Steampunk_Geared_SidePin_Atom_Gyro.stl", "atom", (-82.0, -96.0, 0.0), mats["gold"]),
        ("MW_229_09_Gold_Steampunk_Meridian_Cradle.stl", "cradle", (-4.0, -96.0, 0.0), mats["gold"]),
        ("MW_229_07B_Gold_Skyline_Crown_24T.stl", "sky2", (+64.0, -78.0, 0.0), mats["gold"]),
        ("MW_229_07C_Gold_Skyline_Crown_20T.stl", "sky3", (+114.0, -78.0, 0.0), mats["gold"]),
        ("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "axA", (+76.0, -124.0, 0.0), mats["gold"]),
        ("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "axB", (+104.0, -124.0, 0.0), mats["gold"]),
    ]
    for fn, key, pos, mat in front_items:
        o = import_stl(fn, key)
        recenter_xy_origin(o)
        set_single_mat(o, mat)
        o.location = pos
        objs_pos[key] = (pos[0], pos[1], 10.0)

    # 7 Wave Pistons cluster
    for idx in range(7):
        wp = import_stl("MW_229_04B_Gold_Steampunk_Wave_Piston.stl", f"wp_m_{idx}")
        recenter_xy_origin(wp)
        set_single_mat(wp, mats["gold"])
        wp.location = (-198.0 + idx * 14.0, -60.0, 0.0)
    objs_pos["pistons_grp"] = (-156.0, -60.0, 14.0)

    # 6 Brass Quarter-Turn Bolts cluster
    for idx in range(6):
        blt = import_stl("MW_229_12_Gold_QuarterTurn_CamLock_Bolt.stl", f"blt_m_{idx}")
        recenter_xy_origin(blt)
        set_single_mat(blt, mats["gold"])
        blt.location = (-196.0 + (idx % 3) * 24.0, -104.0 - (idx // 3) * 24.0, 0.0)
    objs_pos["bolts_grp"] = (-172.0, -116.0, 10.0)

    pl1 = import_stl("MW_229_13A_Plaque_MISS_ZEPP_Wave_Crest.stl", "pl_main")
    recenter_xy_origin(pl1)
    assign_z_split_materials(pl1, 3.60, mats["navy"], mats["gold"])
    pl1.location = (+188.0, -78.0, 0.0)
    objs_pos["pl_main"] = (+188.0, -78.0, 4.0)

    pl2 = import_stl("MW_229_13B_Subtitle_TeamVelocity_7thGradeScience.stl", "pl_sub")
    recenter_xy_origin(pl2)
    assign_z_split_materials(pl2, 3.60, mats["navy"], mats["gold"])
    pl2.location = (+188.0, -116.0, 0.0)
    objs_pos["pl_sub"] = (+188.0, -116.0, 4.0)

    set_cam(cam, (0.0, -500.0, 710.0), (0.0, -8.0, 10.0), lens=44.0)
    anchors["Step_0_Parts_Map"] = {k: proj_px(scene, cam, (p[0], p[1], p[2] + 8.0)) for k, p in objs_pos.items()}
    scene.render.filepath = str(RAW_DIR / "Step_0_Parts_Map.jpg")
    bpy.ops.render.render(write_still=True)


def render_progressive_steps(anchors: dict) -> None:
    """Render Steps 1 through 8 in progressive LEGO style with highlighted active pieces!"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles(scene)
    cam, mats = setup_base_lighting_and_table(scene)

    crank_deg = 132.0
    cam_deg = -crank_deg * (24.0 / 18.0)

    # Import every v4 part
    p01 = import_stl("MW_229_01_Navy_Steampunk_Boiler_Chassis.stl", "p01")
    p02a = import_stl("MW_229_02A_Navy_Upper_Clamshell_Bearing_Deck.stl", "p02a")
    p02b = import_stl("MW_229_02B_Navy_Steampunk_Gearbox_Hood.stl", "p02b")
    p03 = import_stl("MW_229_03_Navy_Steampunk_Sign_Housing.stl", "p03")
    pl_main = import_stl("MW_229_13A_Plaque_MISS_ZEPP_Wave_Crest.stl", "pl_main")
    pl_sub = import_stl("MW_229_13B_Subtitle_TeamVelocity_7thGradeScience.stl", "pl_sub")

    cam_m = import_stl("MW_229_04A_Gold_Monolithic_Wave_Camshaft.stl", "cam_m")
    crk_sh = import_stl("MW_229_05_Gold_Monolithic_Main_Crank_Shaft.stl", "crk_sh")
    comp_sky = import_stl("MW_229_06_Gold_Compound_Skyline_BevelSpur.stl", "comp_sky")
    orr_sp = import_stl("MW_229_07A_Gold_Orrery_Bevel_Spindle.stl", "orr_sp")
    sky2 = import_stl("MW_229_07B_Gold_Skyline_Crown_24T.stl", "sky2")
    sky3 = import_stl("MW_229_07C_Gold_Skyline_Crown_20T.stl", "sky3")
    ax_a = import_stl("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "ax_a")
    ax_b = import_stl("MW_229_07D_Gold_Skyline_Standoff_Axle.stl", "ax_b")
    merid = import_stl("MW_229_09_Gold_Steampunk_Meridian_Cradle.stl", "merid")
    cage = import_stl("MW_229_10A_Gold_Tesla_Cellular_Lab_Cage.stl", "cage")
    cup = import_stl("MW_229_10B_Navy_Hex_Inner_Pen_Cup.stl", "cup")
    cup_hub = import_stl("MW_229_10C_Navy_Cup_Bayonet_Hub.stl", "cup_hub")
    con_gauge = import_stl("MW_229_14A_Console_Pressure_Gauge.stl", "con_gauge")
    con_gears = import_stl("MW_229_14B_Console_Gear_Window.stl", "con_gears")
    esc_plate = import_stl("MW_229_14C_Gold_Piston_Escutcheon_Plate.stl", "esc_plate")

    hcrk = import_stl("MW_229_11A_Gold_Victorian_SCurve_HandCrank.stl", "hcrk")
    hgrip = import_stl("MW_229_11B_Gold_Turned_Crank_Grip.stl", "hgrip")
    shift_mesh_local(hgrip, (0.0, 22.0, 3.60))
    hpin = import_stl("MW_229_11C_Gold_Captive_Handle_Pin.stl", "hpin")
    shift_mesh_local(hpin, (0.0, 22.0, 0.0))

    pistons: list[bpy.types.Object] = []
    piston_rest_z: list[float] = []
    for i, cx in enumerate(CAM_XS):
        wp = import_stl("MW_229_04B_Gold_Steampunk_Wave_Piston.stl", f"wp_{i+1}")
        pistons.append(wp)
        th_rad = math.radians(cam_deg + i * 60.0)
        dy_c, dz_c = CAM_ECC * math.cos(th_rad), CAM_ECC * math.sin(th_rad)
        y_t = max(-2.90, min(+2.90, dy_c))
        piston_rest_z.append(Z_CAM + dz_c + math.sqrt(max(0.0, CAM_R**2 - (y_t - dy_c) ** 2)) + 0.30)

    main_bolts = [import_stl("MW_229_12_Gold_QuarterTurn_CamLock_Bolt.stl", f"mbolt_{i+1}") for i in range(4)]
    hood_bolts = [import_stl("MW_229_12_Gold_QuarterTurn_CamLock_Bolt.stl", f"hbolt_{i+1}") for i in range(2)]

    gyro_raw = import_stl("MW_229_08_Gold_Steampunk_Geared_SidePin_Atom_Gyro.stl", "gyro")
    set_single_mat(gyro_raw, mats["gold"])
    bpy.ops.object.select_all(action="DESELECT")
    gyro_raw.select_set(True)
    bpy.context.view_layer.objects.active = gyro_raw
    bpy.ops.mesh.separate(type="LOOSE")
    gyro_rings = sorted(list(bpy.context.selected_objects), key=lambda o: o.dimensions.x, reverse=True)
    for idx_r, r in enumerate(gyro_rings):
        if idx_r == 0:
            bm = bmesh.new()
            bm.from_mesh(r.data)
            kill_v = [v for v in bm.verts if abs(v.co.x) > 30.8 and ((abs(v.co.x) < 38.2 and v.co.z < 4.18) or (abs(v.co.x) >= 38.2 and v.co.z < 3.22))]
            if kill_v:
                bmesh.ops.delete(bm, geom=kill_v, context="VERTS")
                bm.to_mesh(r.data)
            bm.free()
        shift_mesh_local(r, (0.0, 0.0, -6.80))

    all_objs = [
        p01, p02a, p02b, p03, pl_main, pl_sub, cam_m, crk_sh, comp_sky, orr_sp,
        sky2, sky3, ax_a, ax_b, merid, cage, cup, cup_hub, con_gauge, con_gears, esc_plate,
        hcrk, hgrip, hpin, *pistons, *main_bolts, *hood_bolts, *gyro_rings,
    ]

    # Helpers for exact assembled poses
    def seat_02a(dz: float = 0.0) -> None:
        p02a.matrix_world = Matrix.Translation(Vector((0.0, 0.0, Z_DECK_TOP + dz))) @ Matrix.Rotation(math.radians(180.0), 4, "X")

    def seat_02b(dz: float = 0.0) -> None:
        p02b.location = (0.0, 0.0, Z_DECK_TOP + dz)

    def seat_main_bolts(dz: float = 0.0, rot_deg: float = -90.0) -> None:
        for b, (bx, by) in zip(main_bolts, MAIN_BOLT_XYS):
            b.matrix_world = Matrix.Translation(Vector((bx, by, Z_DECK_TOP + 4.20 + dz))) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")

    def seat_hood_bolts(dz: float = 0.0, rot_deg: float = -90.0) -> None:
        for b, (hx, hy) in zip(hood_bolts, HOOD_BOLT_XYS):
            b.matrix_world = Matrix.Translation(Vector((hx, hy, Z_DECK_TOP + DECK_THICK + 4.20 + dz))) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")

    def seat_camshaft(dz: float = 0.0) -> None:
        cam_m.matrix_world = Matrix.Translation(Vector((DROP_SPUR_X, Y_CAM, Z_CAM + dz))) @ Matrix.Rotation(math.radians(cam_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    def seat_upper_rotors(dz_crk: float = 0.0, dz_sky: float = 0.0) -> None:
        crk_sh.matrix_world = Matrix.Translation(Vector((DROP_SPUR_X, Y_CRANK, Z_CRANK + dz_crk))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")
        comp_sky.matrix_world = Matrix.Translation(Vector((SKY_IN_X, SKY_SPUR_Y1 + 6.80, Z_CRANK + dz_sky))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Y") @ Matrix.Rotation(math.radians(+90.0), 4, "X")

    def seat_orrery_spindle(dz: float = 0.0) -> None:
        orr_sp.matrix_world = Matrix.Translation(Vector((ORRERY_X, Y_CRANK, Z_CRANK + BEVEL_Z_MOUNT + 23.80 + dz))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")

    def seat_crank_kit(dx_crk: float = 0.0, dx_grp: float = 0.0, dx_pin: float = 0.0) -> None:
        hcrk.matrix_world = Matrix.Translation(Vector((-125.40 - dx_crk, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")
        hgrip.matrix_world = Matrix.Translation(Vector((-125.40 - 33.95 - dx_crk - dx_grp, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")
        hpin.matrix_world = Matrix.Translation(Vector((-125.40 - 33.95 - dx_crk - dx_grp - dx_pin, Y_CRANK, Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X") @ Matrix.Rotation(math.radians(+90.0), 4, "Y")

    def seat_skyline_on_bridge(dz_gears: float = 0.0, dy_pins: float = 0.0) -> None:
        sky2.matrix_world = Matrix.Translation(Vector((SKY_G2_XZ[0], SKY_SPUR_Y0, SKY_G2_XZ[1] + dz_gears))) @ Matrix.Rotation(math.radians(-crank_deg * 16.0 / 24.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")
        sky3.matrix_world = Matrix.Translation(Vector((SKY_G3_XZ[0], SKY_SPUR_Y0, SKY_G3_XZ[1] + dz_gears))) @ Matrix.Rotation(math.radians(+crank_deg * 16.0 / 20.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")
        ax_a.matrix_world = Matrix.Translation(Vector((SKY_G2_XZ[0], +39.00 - dy_pins, SKY_G2_XZ[1] + dz_gears))) @ Matrix.Rotation(math.radians(-90.0), 4, "X")
        ax_b.matrix_world = Matrix.Translation(Vector((SKY_G3_XZ[0], +39.00 - dy_pins, SKY_G3_XZ[1] + dz_gears))) @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    def seat_sign_assembly(dz: float = 0.0, dy_plq: float = 0.0) -> None:
        p03.matrix_world = Matrix.Translation(Vector((0.0, SIGN_Y_BACK, dz))) @ Matrix.Rotation(math.radians(+90.0), 4, "X")
        pl_main.matrix_world = Matrix.Translation(Vector((BANNER_XC, SIGN_Y_FRONT + 2.85 - dy_plq, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY) + dz))) @ Matrix.Rotation(math.radians(90.0), 4, "X")
        pl_sub.matrix_world = Matrix.Translation(Vector((BANNER_XC, SIGN_Y_FRONT + 2.85 - dy_plq, 0.5 * (SUB_Z0_ASSY + SUB_Z1_ASSY) + dz))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    def seat_atom_and_cradle(dz_cradle: float = 0.0, dz_atom: float = 0.0) -> None:
        z_cradle = Z_HOOD_TOP + 2.50
        merid.matrix_world = Matrix.Translation(Vector((ORRERY_X, Y_CRANK, z_cradle + dz_cradle))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Z")
        rx90 = Matrix.Rotation(math.radians(90.0), 4, "X")
        ry90 = Matrix.Rotation(math.radians(90.0), 4, "Y")
        stand_upright = Matrix.Rotation(math.radians(90.0), 4, "X")
        tilt_z = Matrix.Rotation(math.radians(+crank_deg), 4, "Z")
        cur_r = Matrix.Identity(4)
        for idx, r in enumerate(gyro_rings):
            if idx > 0:
                cur_r = cur_r @ (ry90 if ["Y", "X", "Y"][idx - 1] == "Y" else rx90)
            r.matrix_world = Matrix.Translation(Vector((ORRERY_X, Y_CRANK, z_cradle + 54.00 + dz_atom))) @ tilt_z @ stand_upright @ cur_r

    # Initialize default colors & poses
    for o in [p01, p02a, p02b, p03, cup, cup_hub]:
        set_single_mat(o, mats["navy"])
    for o in [cam_m, crk_sh, comp_sky, orr_sp, sky2, sky3, ax_a, ax_b, merid, cage, esc_plate, hcrk, hgrip, hpin, *pistons, *main_bolts, *hood_bolts, *gyro_rings]:
        set_single_mat(o, mats["gold"])
    assign_z_split_materials(pl_main, 3.60, mats["navy"], mats["gold"])
    assign_z_split_materials(pl_sub, 3.60, mats["navy"], mats["gold"])
    assign_z_split_materials(con_gauge, 3.60, mats["navy"], mats["gold"])
    assign_z_split_materials(con_gears, 3.60, mats["navy"], mats["gold"])

    def seat_consoles(dz: float = 0.0) -> None:
        con_gauge.matrix_world = Matrix.Translation(Vector((CONSOLE_R_XC, CONSOLE_Y_BACK, CONSOLE_ZC + dz))) @ Matrix.Rotation(math.radians(90.0), 4, "X")
        con_gears.matrix_world = Matrix.Translation(Vector((CONSOLE_L_XC, CONSOLE_Y_BACK, CONSOLE_ZC + dz))) @ Matrix.Rotation(math.radians(90.0), 4, "X")

    def seat_cup_hub(dz: float = 0.0) -> None:
        cup_hub.location = (CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW + 0.15 + dz)

    def seat_escutcheon(dz: float = 0.0) -> None:
        esc_plate.location = (ESCUTCHEON_XC, Y_CAM, Z_DECK_TOP - ESCUTCHEON_POCKET_DEPTH + 0.06 + dz)

    p01.location = (0.0, 0.0, 0.0)
    seat_02a(0.0); seat_02b(0.0); seat_main_bolts(0.0); seat_hood_bolts(0.0)
    seat_camshaft(0.0); seat_upper_rotors(0.0, 0.0); seat_orrery_spindle(0.0)
    seat_crank_kit(0.0, 0.0, 0.0); seat_skyline_on_bridge(0.0, 0.0); seat_sign_assembly(0.0, 0.0); seat_atom_and_cradle(0.0, 0.0)
    seat_consoles(0.0); seat_cup_hub(0.0); seat_escutcheon(0.0)
    cage.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15)
    cup.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15 + 9.80)
    for wp, cx, rz in zip(pistons, CAM_XS, piston_rest_z):
        wp.location = (cx, Y_CAM, rz)

    # ---- STEP 1: Drop 1-Piece Wave Camshaft + Slide In 2 Consoles + Place Twist-Lock Cup Hub ----
    seat_camshaft(dz=38.0)
    seat_consoles(dz=26.0)
    seat_cup_hub(dz=28.0)
    set_single_mat(cam_m, mats["gold_active"])
    set_single_mat(cup_hub, mats["navy_active"])
    assign_z_split_materials(con_gauge, 3.60, mats["navy_active"], mats["gold_active"])
    assign_z_split_materials(con_gears, 3.60, mats["navy_active"], mats["gold_active"])
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub])
    set_cam(cam, (-14.0, -340.0, 200.0), (0.0, -6.0, 34.0), lens=46.0)
    anchors["Step_1_Wave_Camshaft"] = {
        "gear_18": proj_px(scene, cam, (DROP_SPUR_X, Y_CAM, Z_CAM + 38.0)),
        "cams_mid": proj_px(scene, cam, (-8.0, Y_CAM, Z_CAM + 48.0)),
        "saddle_L": proj_px(scene, cam, (-96.0, Y_CAM, Z_CAM)),
        "saddle_R": proj_px(scene, cam, (+54.0, Y_CAM, Z_CAM)),
        "shaft_L": proj_px(scene, cam, (-96.0, Y_CAM, Z_CAM + 38.0)),
        "shaft_R": proj_px(scene, cam, (+54.0, Y_CAM, Z_CAM + 38.0)),
        "con_L_hi": proj_px(scene, cam, (CONSOLE_L_XC, CONSOLE_Y_BACK, CONSOLE_ZC + 26.0)),
        "con_L_lo": proj_px(scene, cam, (CONSOLE_L_XC, CONSOLE_Y_BACK, CONSOLE_ZC)),
        "con_R_hi": proj_px(scene, cam, (CONSOLE_R_XC, CONSOLE_Y_BACK, CONSOLE_ZC + 26.0)),
        "con_R_lo": proj_px(scene, cam, (CONSOLE_R_XC, CONSOLE_Y_BACK, CONSOLE_ZC)),
        "hub_hi": proj_px(scene, cam, (CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW + 34.0)),
        "hub_lo": proj_px(scene, cam, (CUP_XY[0], CUP_XY[1], Z_SPLIT_LOW + 2.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_1_Wave_Camshaft.jpg")
    bpy.ops.render.render(write_still=True)
    seat_camshaft(dz=0.0); seat_consoles(dz=0.0); seat_cup_hub(dz=0.0)
    set_single_mat(cam_m, mats["gold"]); set_single_mat(cup_hub, mats["navy"])
    assign_z_split_materials(con_gauge, 3.60, mats["navy"], mats["gold"])
    assign_z_split_materials(con_gears, 3.60, mats["navy"], mats["gold"])

    # ---- STEP 2: Lower Clamshell Deck & Twist 4 Brass Quarter-Turn Bolts 90° ----
    seat_02a(dz=36.0)
    seat_main_bolts(dz=62.0, rot_deg=0.0)
    set_single_mat(p02a, mats["navy_active"])
    for b in main_bolts:
        set_single_mat(b, mats["gold_active"])
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts])
    set_cam(cam, (-42.0, -380.0, 240.0), (0.0, +4.0, 56.0), lens=48.0)
    anchors["Step_2_Lock_Clamshell_Deck"] = {
        "deck_mid": proj_px(scene, cam, (+12.0, +6.0, Z_DECK_TOP + 36.0)),
        "bolt1_hi": proj_px(scene, cam, (MAIN_BOLT_XYS[0][0], MAIN_BOLT_XYS[0][1], Z_DECK_TOP + 66.0)),
        "bolt1_lo": proj_px(scene, cam, (MAIN_BOLT_XYS[0][0], MAIN_BOLT_XYS[0][1], Z_DECK_TOP + 36.0)),
        "bolt2_hi": proj_px(scene, cam, (MAIN_BOLT_XYS[1][0], MAIN_BOLT_XYS[1][1], Z_DECK_TOP + 66.0)),
        "bolt2_lo": proj_px(scene, cam, (MAIN_BOLT_XYS[1][0], MAIN_BOLT_XYS[1][1], Z_DECK_TOP + 36.0)),
        "rim_L": proj_px(scene, cam, (-110.0, -30.0, Z_SPLIT_LOW + 2.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_2_Lock_Clamshell_Deck.jpg")
    bpy.ops.render.render(write_still=True)
    seat_02a(0.0); seat_main_bolts(0.0, -90.0)
    set_single_mat(p02a, mats["navy"])
    for b in main_bolts:
        set_single_mat(b, mats["gold"])

    # ---- STEP 3: Drop 1-Piece Main Crank Shaft & 1-Piece Compound Rear Gear Into Upper Saddles ----
    seat_upper_rotors(dz_crk=38.0, dz_sky=38.0)
    set_single_mat(crk_sh, mats["gold_active"])
    set_single_mat(comp_sky, mats["gold_active"])
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts, crk_sh, comp_sky])
    set_cam(cam, (-118.0, -295.0, 225.0), (-68.0, +16.0, 62.0), lens=50.0)
    anchors["Step_3_Upper_Rotors"] = {
        "crk_24t": proj_px(scene, cam, (DROP_SPUR_X, Y_CRANK, Z_CRANK + 38.0)),
        "crk_mid": proj_px(scene, cam, (-67.5, Y_CRANK, Z_CRANK + 38.0)),
        "saddle_crk": proj_px(scene, cam, (-67.5, Y_CRANK, Z_CRANK)),
        "comp_top": proj_px(scene, cam, (SKY_IN_X, SKY_SPUR_Y0, Z_CRANK + 38.0)),
        "saddle_sky": proj_px(scene, cam, (SKY_IN_X, SKY_SPUR_Y0, Z_CRANK)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_3_Upper_Rotors.jpg")
    bpy.ops.render.render(write_still=True)
    seat_upper_rotors(0.0, 0.0)
    set_single_mat(crk_sh, mats["gold"])
    set_single_mat(comp_sky, mats["gold"])

    # ---- STEP 4: Slide Atom Spindle Inside Gearbox Hood & Twist 2 Brass Hood Bolts 90° ----
    seat_orrery_spindle(dz=16.0)
    seat_02b(dz=44.0)
    seat_hood_bolts(dz=70.0, rot_deg=0.0)
    set_single_mat(orr_sp, mats["gold_active"])
    set_single_mat(p02b, mats["navy_active"])
    for b in hood_bolts:
        set_single_mat(b, mats["gold_active"])
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts, crk_sh, comp_sky, orr_sp, p02b, *hood_bolts])
    set_cam(cam, (-135.0, -345.0, 235.0), (-64.0, +16.0, 82.0), lens=48.0)
    anchors["Step_4_Gearbox_Hood"] = {
        "spindle": proj_px(scene, cam, (ORRERY_X, Y_CRANK, Z_CRANK + BEVEL_Z_MOUNT + 24.0)),
        "hood_top": proj_px(scene, cam, (ORRERY_X, Y_CRANK, Z_HOOD_TOP + 44.0)),
        "hbolt1_hi": proj_px(scene, cam, (HOOD_BOLT_XYS[0][0], HOOD_BOLT_XYS[0][1], Z_DECK_TOP + 80.0)),
        "hbolt1_lo": proj_px(scene, cam, (HOOD_BOLT_XYS[0][0], HOOD_BOLT_XYS[0][1], Z_DECK_TOP + 48.0)),
        "hbolt2_hi": proj_px(scene, cam, (HOOD_BOLT_XYS[1][0], HOOD_BOLT_XYS[1][1], Z_DECK_TOP + 80.0)),
        "hbolt2_lo": proj_px(scene, cam, (HOOD_BOLT_XYS[1][0], HOOD_BOLT_XYS[1][1], Z_DECK_TOP + 48.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_4_Gearbox_Hood.jpg")
    bpy.ops.render.render(write_still=True)
    seat_orrery_spindle(0.0); seat_02b(0.0); seat_hood_bolts(0.0, -90.0)
    set_single_mat(orr_sp, mats["gold"]); set_single_mat(p02b, mats["navy"])
    for b in hood_bolts:
        set_single_mat(b, mats["gold"])

    # ---- STEP 5: Click Hand-Crank, Drop Brass Piston Plate + 7 Pistons & Snap 2 Skyline Gears -> TEST CRANK! ----
    seat_crank_kit(dx_crk=12.0, dx_grp=10.0, dx_pin=10.0)
    seat_skyline_on_bridge(dz_gears=0.0, dy_pins=16.0)
    seat_escutcheon(dz=12.0)
    for o in [hcrk, hgrip, hpin, esc_plate, *pistons, sky2, sky3, ax_a, ax_b]:
        set_single_mat(o, mats["gold_active"])
    for wp, cx, rz in zip(pistons, CAM_XS, piston_rest_z):
        wp.location = (cx, Y_CAM, rz + 32.0)
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts, crk_sh, comp_sky, orr_sp, p02b, *hood_bolts, hcrk, hgrip, hpin, esc_plate, *pistons, sky2, sky3, ax_a, ax_b])
    set_cam(cam, (-148.0, -445.0, 210.0), (-56.0, +4.0, 68.0), lens=44.0)
    anchors["Step_5_Crank_And_Pistons"] = {
        "crk_arm": proj_px(scene, cam, (-142.0, Y_CRANK - 8.0, Z_CRANK + 10.0)),
        "crk_sock": proj_px(scene, cam, (-120.0, Y_CRANK, Z_CRANK)),
        "crk_grp": proj_px(scene, cam, (-168.0, Y_CRANK - 14.0, Z_CRANK + 12.0)),
        "crk_pin": proj_px(scene, cam, (-192.0, Y_CRANK - 16.0, Z_CRANK + 12.0)),
        "piston_mid_hi": proj_px(scene, cam, (CAM_XS[3], Y_CAM, piston_rest_z[3] + 40.0)),
        "piston_mid_lo": proj_px(scene, cam, (CAM_XS[3], Y_CAM, Z_DECK_TOP + 2.0)),
        "esc_mid": proj_px(scene, cam, (ESCUTCHEON_XC, Y_CAM, Z_DECK_TOP + 12.0)),
        "sky_pin_out": proj_px(scene, cam, (SKY_G3_XZ[0], +23.0, SKY_G3_XZ[1])),
        "sky_pin_in": proj_px(scene, cam, (SKY_G3_XZ[0], +46.0, SKY_G3_XZ[1])),
    }
    scene.render.filepath = str(RAW_DIR / "Step_5_Crank_And_Pistons.jpg")
    bpy.ops.render.render(write_still=True)
    seat_crank_kit(0.0, 0.0, 0.0)
    seat_skyline_on_bridge(0.0, 0.0)
    seat_escutcheon(0.0)
    for wp, cx, rz in zip(pistons, CAM_XS, piston_rest_z):
        wp.location = (cx, Y_CAM, rz)
    for o in [hcrk, hgrip, hpin, esc_plate, *pistons, sky2, sky3, ax_a, ax_b]:
        set_single_mat(o, mats["gold"])

    # ---- STEP 6: Clean Drop-On Sign Assembly (Front Pockets Only -> Drops Right In Front of Spinning Skyline Gears!) ----
    seat_sign_assembly(dz=44.0, dy_plq=22.0)
    set_single_mat(p03, mats["navy_active"])
    assign_z_split_materials(pl_main, 3.60, mats["navy_active"], mats["gold_active"])
    assign_z_split_materials(pl_sub, 3.60, mats["navy_active"], mats["gold_active"])
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts, crk_sh, comp_sky, orr_sp, p02b, *hood_bolts, hcrk, hgrip, hpin, esc_plate, *pistons, sky2, sky3, ax_a, ax_b, p03, pl_main, pl_sub])
    set_cam(cam, (+92.0, -365.0, 215.0), (+6.0, +4.0, 102.0), lens=46.0)
    anchors["Step_6_DropOn_Sign"] = {
        "pl_main_now": proj_px(scene, cam, (BANNER_XC, SIGN_Y_FRONT - 22.0, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY) + 44.0)),
        "pl_main_in": proj_px(scene, cam, (BANNER_XC, SIGN_Y_FRONT, 0.5 * (MAIN_Z0_ASSY + MAIN_Z1_ASSY) + 44.0)),
        "sky_gears": proj_px(scene, cam, (SKY_G3_XZ[0], SKY_SPUR_Y0, SKY_G3_XZ[1] + 10.0)),
        "leg_L_hi": proj_px(scene, cam, (-10.0, +2.0, 82.0)),
        "sock_L": proj_px(scene, cam, (-10.0, +2.0, Z_DECK_TOP + 2.0)),
        "leg_R_hi": proj_px(scene, cam, (+40.0, +2.0, 82.0)),
        "sock_R": proj_px(scene, cam, (+40.0, +2.0, Z_DECK_TOP + 2.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_6_DropOn_Sign.jpg")
    bpy.ops.render.render(write_still=True)
    seat_sign_assembly(0.0, 0.0)
    set_single_mat(p03, mats["navy"])
    assign_z_split_materials(pl_main, 3.60, mats["navy"], mats["gold"])
    assign_z_split_materials(pl_sub, 3.60, mats["navy"], mats["gold"])

    # ---- STEP 7: Twist-Lock Tesla Cellular Lab Cage Onto Bayonet Hub & Drop Navy Hex Liner Inside! ----
    set_single_mat(cage, mats["gold_active"])
    set_single_mat(cup, mats["navy_active"])
    cage.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 14.0)
    cage.rotation_euler = Euler((0.0, 0.0, math.radians(+42.0)), "XYZ")
    cup.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 54.0)
    set_only_visible(all_objs, [p01, cam_m, con_gauge, con_gears, cup_hub, p02a, *main_bolts, crk_sh, comp_sky, orr_sp, p02b, *hood_bolts, hcrk, hgrip, hpin, esc_plate, *pistons, p03, pl_main, pl_sub, sky2, sky3, ax_a, ax_b, cage, cup])
    set_cam(cam, (+248.0, -405.0, 225.0), (+70.0, +10.0, 96.0), lens=44.0)
    anchors["Step_7_Horology_Pen_Cup"] = {
        "cup_hi": proj_px(scene, cam, (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 108.0)),
        "cage_mid": proj_px(scene, cam, (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 48.0)),
        "seat_rim": proj_px(scene, cam, (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 4.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_7_Horology_Pen_Cup.jpg")
    bpy.ops.render.render(write_still=True)
    cage.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15)
    cage.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    cup.location = (CUP_XY[0], CUP_XY[1], Z_DECK_TOP + 0.15 + 10.20)
    set_single_mat(cage, mats["gold"]); set_single_mat(cup, mats["navy"])

    # ---- STEP 8: Press Pierced Meridian Cradle Onto Tower Post & Rest Geared Atom Pins In Open Saddles! ----
    seat_atom_and_cradle(dz_cradle=18.0, dz_atom=40.0)
    set_single_mat(merid, mats["gold_active"])
    for r in gyro_rings:
        set_single_mat(r, mats["gold_active"])
    set_only_visible(all_objs, all_objs)
    set_cam(cam, (-144.0, -430.0, 245.0), (-56.0, +12.0, 124.0), lens=44.0)
    z_cradle = Z_HOOD_TOP + 2.50
    anchors["Step_8_Atom_Globe_Cradle"] = {
        "post_tip": proj_px(scene, cam, (ORRERY_X, Y_CRANK, Z_HOOD_TOP + 10.0)),
        "cradle_bot": proj_px(scene, cam, (ORRERY_X, Y_CRANK, z_cradle + 20.0)),
        "yoke_L": proj_px(scene, cam, (ORRERY_X - 32.0, Y_CRANK - 12.0, z_cradle + 70.0)),
        "pin_L": proj_px(scene, cam, (ORRERY_X - 34.0, Y_CRANK - 12.0, z_cradle + 94.0)),
        "globe_ctr": proj_px(scene, cam, (ORRERY_X, Y_CRANK, z_cradle + 94.0)),
    }
    scene.render.filepath = str(RAW_DIR / "Step_8_Atom_Globe_Cradle.jpg")
    bpy.ops.render.render(write_still=True)


def main() -> None:
    anchors: dict = {}
    render_step_0_parts_map(anchors)
    render_progressive_steps(anchors)
    (RAW_DIR / "anchors.json").write_text(json.dumps(anchors, indent=2), encoding="utf-8")
    print(f"[MW_229 v4 Guide Steps] Rendered all 9 steps & wrote {RAW_DIR / 'anchors.json'}")


if __name__ == "__main__":
    main()
