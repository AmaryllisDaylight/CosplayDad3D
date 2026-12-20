#!/usr/bin/env python3
"""
Fast Multi-Colorway Studio Comparison Renderer for MW_229 v3 (Dallastown Wildcats vs Navy/Gold)
===============================================================================================
Loads the v3 automaton ONCE in Blender 5.2 Cycles GPU and renders:
  - Option A: Executive Midnight Navy + Brass Gold
  - Option B: Dallastown Wildcats Official — Royal Blue + Crisp White (2 spools!)
  - Option C: Dallastown Wildcats Lab Chrome — Royal Blue + Metallic Silver (2 spools!)
  - Option D: Dallastown Royal Blue + Brass Gold (2 spools!)
Then stitches a labelled 2x2 comparison board (`MW_229_Dallastown_Colorway_Comparison.jpg`).
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

import render_mw229_miss_zepp_studio as studio


def set_bsdf(mat: bpy.types.Material, hex_col: str, metallic: float, roughness: float) -> None:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = studio.hex_rgba(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.20 if metallic > 0.3 else 0.04


def render_colorways() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    studio.configure_render(scene)
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 970
    scene.cycles.samples = 64

    mat_primary = studio.make_mat("Primary_Body", "#1B335B", metallic=0.06, roughness=0.36)
    mat_accent = studio.make_mat("Accent_Mechanism", "#E0B347", metallic=0.72, roughness=0.24)
    mat_desk = studio.make_mat("Classroom_Oak_Desk", "#B5895A", metallic=0.0, roughness=0.52)
    mat_white = studio.make_mat("Expo_White", "#F2F4F7", metallic=0.0, roughness=0.25)
    mat_pencil = studio.make_mat("Cedar_Pencil", "#D99B43", metallic=0.0, roughness=0.45)

    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(mat_desk)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = studio.hex_rgba("#EAECEF")
    bg.inputs["Strength"].default_value = 0.88

    for l_name, loc, power, sz, col in [
        ("KeyLight", (-210.0, -300.0, 270.0), 74000.0, 230.0, "#FFF8EC"),
        ("FillLight", (+280.0, -220.0, 190.0), 38000.0, 250.0, "#EEF5FF"),
        ("RimLight", (-30.0, +260.0, 250.0), 48000.0, 190.0, "#FFE9B8"),
    ]:
        ld = bpy.data.lights.new(name=l_name, type="AREA")
        ld.energy = power
        ld.size = sz
        ld.color = studio.hex_rgba(col)[:3]
        lo = bpy.data.objects.new(name=l_name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 62.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # Build full v3 scene using studio helpers
    crank_deg = 125.0
    cam_deg = -crank_deg * (24.0 / 16.0)
    from mathutils import Euler, Matrix

    p01 = studio.import_stl("MW_229_01_Navy_Automaton_Lower_Chassis.stl", "Lower_Chassis")
    p01.data.materials.append(mat_primary)
    p02 = studio.import_stl("MW_229_02_Navy_Upper_WaveDeck_And_BannerRiser.stl", "Upper_Deck_Riser")
    p02.data.materials.append(mat_primary)
    p02.location = (0.0, 0.0, studio.Z_SPLIT + 0.02)

    sh_crk = studio.import_stl("MW_229_04A_Gold_Upper_Crank_Shaft.stl", "Upper_Crank_Shaft")
    sh_crk.data.materials.append(mat_accent)
    studio.shift_mesh_local(sh_crk, (+51.25, 0.0, -4.285))
    sh_crk.matrix_world = Matrix.Translation(Vector((-129.0, studio.Y_CRANK, studio.Z_CRANK))) @ Matrix.Rotation(math.radians(crank_deg), 4, "X")

    crk = studio.import_stl("MW_229_04B_Gold_Ergonomic_Left_HandCrank.stl", "Left_Hand_Crank")
    crk.data.materials.append(mat_accent)
    studio.shift_mesh_local(crk, (0.0, +7.15, 0.0))
    crk.matrix_world = studio.place_x_mat(-120.8, studio.Y_CRANK, studio.Z_CRANK, crank_deg, flip_x=True)

    knb = studio.import_stl("MW_229_04C_Gold_FreeSpin_Crank_Knob.stl", "FreeSpin_Crank_Knob")
    knb.data.materials.append(mat_accent)
    studio.shift_mesh_local(knb, (0.0, +16.5, +7.98))
    knb.matrix_world = studio.place_x_mat(-120.8, studio.Y_CRANK, studio.Z_CRANK, crank_deg, flip_x=True)

    sp24 = studio.import_stl("MW_229_04G_Gold_Crank_DropSpur_24T.stl", "Crank_DropSpur_24T")
    sp24.data.materials.append(mat_accent)
    sp24.matrix_world = studio.place_x_mat(studio.DROP_SPUR_X, studio.Y_CRANK, studio.Z_CRANK, crank_deg, flip_x=False)

    sp16 = studio.import_stl("MW_229_04H_Gold_Cam_DrivenSpur_16T.stl", "Cam_DrivenSpur_16T")
    sp16.data.materials.append(mat_accent)
    sp16.matrix_world = studio.place_x_mat(studio.DROP_SPUR_X, studio.Y_CAM, studio.Z_CAM, cam_deg, flip_x=False)

    sh_cam = studio.import_stl("MW_229_04D_Gold_Hex_Wave_Camshaft.stl", "Wave_Camshaft")
    sh_cam.data.materials.append(mat_accent)
    studio.shift_mesh_local(sh_cam, (+83.0, 0.0, -4.285))
    sh_cam.matrix_world = Matrix.Translation(Vector((-117.0, studio.Y_CAM, studio.Z_CAM))) @ Matrix.Rotation(math.radians(cam_deg), 4, "X")

    for i, cx in enumerate(studio.CAM_XS):
        phase_cam = i * 60.0
        cm = studio.import_stl("MW_229_04E_Gold_SineWave_Cam.stl", f"Wave_Cam_{i+1}")
        cm.data.materials.append(mat_accent)
        cm.matrix_world = studio.place_x_mat(cx - 3.10, studio.Y_CAM, studio.Z_CAM, cam_deg + phase_cam, flip_x=False)
        th_rad = math.radians(cam_deg + phase_cam)
        dy_c, dz_c = studio.CAM_ECC * math.cos(th_rad), studio.CAM_ECC * math.sin(th_rad)
        y_t = max(-3.30, min(+3.30, dy_c))
        z_top = studio.Z_CAM + dz_c + math.sqrt(max(0.0, studio.CAM_R**2 - (y_t - dy_c) ** 2))
        rd = studio.import_stl("MW_229_04F_Gold_Velocity_Wave_Rod.stl", f"Wave_Rod_{i+1}")
        rd.data.materials.append(mat_accent)
        rd.location = (cx, studio.Y_CAM, z_top + 0.30)

    b1a = studio.import_stl("MW_229_04J_Gold_Bevel_Crank_Orrery_16T.stl", "B1a")
    b1a.data.materials.append(mat_accent)
    b1a.matrix_world = studio.place_x_mat(studio.ORRERY_X + studio.BEVEL_Z_MOUNT, studio.Y_CRANK, studio.Z_CRANK, crank_deg, flip_x=True)
    b2 = studio.import_stl("MW_229_04L_Gold_Bevel_Orrery_Driven_16T.stl", "B2")
    b2.data.materials.append(mat_accent)
    b2.matrix_world = Matrix.Translation(Vector((studio.ORRERY_X, studio.Y_CRANK, studio.Z_CRANK + studio.BEVEL_Z_MOUNT))) @ Matrix.Rotation(math.radians(-crank_deg), 4, "Z") @ Matrix.Rotation(math.radians(180.0), 4, "X")
    sh_orr = studio.import_stl("MW_229_04N_Gold_Orrery_Hex_Shaft.stl", "ShOrr")
    sh_orr.data.materials.append(mat_accent)
    sh_orr.matrix_world = Matrix.Translation(Vector((studio.ORRERY_X, studio.Y_CRANK, 63.20))) @ Matrix.Rotation(math.radians(-crank_deg), 4, "Z")
    tur = studio.import_stl("MW_229_06_Gold_Orrery_Crescent_Cradle_Turret.stl", "Tur")
    tur.data.materials.append(mat_accent)
    tur.matrix_world = Matrix.Translation(Vector((studio.ORRERY_X, studio.Y_CRANK, studio.Z_TUR))) @ Matrix.Rotation(math.radians(-18.0), 4, "Z")
    gyro_raw = studio.import_stl("MW_229_05_Gold_PIP_4Ring_Atom_Astrolabe_Gyro.stl", "Gyro")
    studio.split_and_unfold_gyro(gyro_raw, mat_accent, (studio.ORRERY_X, studio.Y_CRANK, studio.Z_TUR + 62.0), spin_z_deg=-18.0)

    b1b = studio.import_stl("MW_229_04K_Gold_Bevel_Crank_Skyline_16T.stl", "B1b")
    b1b.data.materials.append(mat_accent)
    b1b.matrix_world = studio.place_x_mat(studio.SKY_IN_X - studio.BEVEL_Z_MOUNT, studio.Y_CRANK, studio.Z_CRANK, crank_deg, flip_x=False)
    b3 = studio.import_stl("MW_229_04M_Gold_Bevel_Skyline_Driven_16T.stl", "B3")
    b3.data.materials.append(mat_accent)
    b3.matrix_world = Matrix.Translation(Vector((studio.SKY_IN_X, studio.Y_CRANK + studio.BEVEL_Z_MOUNT, studio.Z_CRANK))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Y") @ Matrix.Rotation(math.radians(+90.0), 4, "X")
    sh_sky = studio.import_stl("MW_229_04P_Gold_Skyline_Hex_Shaft.stl", "ShSky")
    sh_sky.data.materials.append(mat_accent)
    sh_sky.matrix_world = Matrix.Translation(Vector((studio.SKY_IN_X, +25.40, studio.Z_CRANK))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")
    sky1 = studio.import_stl("MW_229_07A_Gold_Skyline_InputSpur_16T.stl", "Sky1")
    sky1.data.materials.append(mat_accent)
    sky1.matrix_world = Matrix.Translation(Vector((studio.SKY_G1_XZ[0], +32.20, studio.SKY_G1_XZ[1]))) @ Matrix.Rotation(math.radians(+crank_deg), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")
    sky2 = studio.import_stl("MW_229_07B_Gold_Skyline_Crown_24T.stl", "Sky2")
    sky2.data.materials.append(mat_accent)
    sky2.matrix_world = Matrix.Translation(Vector((studio.SKY_G2_XZ[0], +32.20, studio.SKY_G2_XZ[1]))) @ Matrix.Rotation(math.radians(-crank_deg * 16.0 / 24.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")
    sky3 = studio.import_stl("MW_229_07C_Gold_Skyline_Crown_20T.stl", "Sky3")
    sky3.data.materials.append(mat_accent)
    sky3.matrix_world = Matrix.Translation(Vector((studio.SKY_G3_XZ[0], +32.20, studio.SKY_G3_XZ[1]))) @ Matrix.Rotation(math.radians(+crank_deg * 16.0 / 20.0), 4, "Y") @ Matrix.Rotation(math.radians(-90.0), 4, "X")

    cage = studio.import_stl("MW_229_08A_Gold_Octagonal_Filigree_Cup_Cage.stl", "Cage")
    cage.data.materials.append(mat_accent)
    cage.location = (studio.CUP_XY[0], studio.CUP_XY[1], studio.Z_DECK_TOP + 0.25)
    cup = studio.import_stl("MW_229_03_Navy_Octagonal_Fluted_Pen_Cup.stl", "Cup")
    cup.data.materials.append(mat_primary)
    cup.location = (studio.CUP_XY[0], studio.CUP_XY[1], studio.Z_DECK_TOP + 4.75)
    drw = studio.import_stl("MW_229_08B_Navy_Secret_Teacher_Stash_Drawer.stl", "Drawer")
    drw.data.materials.append(mat_primary)
    drw.location = (16.0, 0.0, 4.95)
    dkn = studio.import_stl("MW_229_08C_Gold_Drawer_Pull_Knob.stl", "DrawerKnob")
    dkn.data.materials.append(mat_accent)
    dkn.matrix_world = Matrix.Translation(Vector((+131.05 + 16.0, +6.0, 4.95 + 15.4))) @ Matrix.Rotation(math.radians(-90.0), 4, "Y")

    pl_main = studio.import_stl("MW_229_10A_Plaque_MISS_ZEPP_Wave_Crest.stl", "PlMain")
    studio.assign_z_split_materials(pl_main, 3.60, mat_primary, mat_accent)
    pl_main.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    pl_main.location = (studio.BANNER_XC, +0.76, 0.5 * (studio.MAIN_Z0_ASSY + studio.MAIN_Z1_ASSY))

    pl_sub = studio.import_stl("MW_229_10B_Subtitle_TeamVelocity_7thGradeScience.stl", "PlSub")
    studio.assign_z_split_materials(pl_sub, 3.60, mat_accent, mat_primary)
    pl_sub.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    pl_sub.location = (studio.BANNER_XC, +0.76, 0.5 * (studio.SUB_Z0_ASSY + studio.SUB_Z1_ASSY))

    studio.add_scale_pens_and_marker(mat_primary, mat_accent, mat_white, mat_pencil)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 56.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (-58.0, -565.0, 212.0)
    cam.rotation_euler = (Vector((-2.0, 0.0, 82.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Render the 3 Dallastown Wildcats palettes!
    palettes = [
        ("MW_229_Colorway_B_Dallastown_RoyalBlue_White.jpg", ("#0E429E", 0.04, 0.34), ("#F2F4F8", 0.02, 0.30)),
        ("MW_229_Colorway_C_Dallastown_RoyalBlue_Silver.jpg", ("#0E429E", 0.04, 0.34), ("#C7D0DA", 0.78, 0.22)),
        ("MW_229_Colorway_D_Dallastown_RoyalBlue_Gold.jpg", ("#0E429E", 0.04, 0.34), ("#E0B347", 0.72, 0.24)),
    ]
    for fname, (p_hex, p_met, p_rgh), (a_hex, a_met, a_rgh) in palettes:
        set_bsdf(mat_primary, p_hex, p_met, p_rgh)
        set_bsdf(mat_accent, a_hex, a_met, a_rgh)
        scene.render.filepath = str(studio.OUT_DIR / fname)
        bpy.ops.render.render(write_still=True)
        print(f"[MW_229 Colorways] Saved {fname}")


if __name__ == "__main__":
    render_colorways()
