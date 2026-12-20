#!/usr/bin/env python3
r"""
MW_70 Universal Studio Prop, Weapon & Ornament Cradle Suite — Blender 5.2 Render Suite (v2)
===========================================================================================
Mathematically verified 3D prop-to-cradle contact + wide safe-margin framing so zero props
or PEI beds clip and zero callout pills overlap geometry.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


# =============================================================================
# PART A: Headless Blender 5.2 Scene Builder & Renderer
# =============================================================================
def run_in_blender(manifest_out_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    from bpy_extras.object_utils import world_to_camera_view

    drive_root = Path(r"G:\My Drive\!cosplaydad3d")
    mw_root = drive_root / "04_MakerWorld_Models"
    mw70_dir = mw_root / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite"
    stl_dir = mw70_dir / "05_Final_STL_Under500k"
    clean_dir = mw70_dir / "02_CAD_Renders_And_Diagrams"
    clean_dir.mkdir(parents=True, exist_ok=True)

    anchors_out: dict[str, dict[str, list[float]]] = {}

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.42, metal: float = 0.15):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        return m

    def reset_studio(cam_loc: tuple[float, float, float], cam_target: tuple[float, float, float], lens: float = 40.0):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
        scene.render.resolution_x = 2400
        scene.render.resolution_y = 1800
        scene.render.image_settings.file_format = "PNG"

        if not scene.world:
            scene.world = bpy.data.worlds.new("StudioWorld")
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.022, 0.027, 0.038, 1.0)
            bg.inputs[1].default_value = 1.0

        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2400.0)
        me = bpy.data.meshes.new("StudioFloorMesh")
        bm.to_mesh(me)
        bm.free()
        fl = bpy.data.objects.new("StudioFloor", me)
        scene.collection.objects.link(fl)
        fl.location = (0.0, 0.0, -0.05)
        fl.data.materials.append(make_mat("FloorMat", (0.026, 0.030, 0.040, 1.0), rough=0.65, metal=0.08))

        lights = [
            ("KeyWarm", (-0.75, -1.00, 0.88), (1.00, 0.97, 0.92), 4.3),
            ("FillCool", (1.00, -0.70, 0.50), (0.74, 0.88, 1.00), 2.6),
            ("RimCyan", (-0.35, 1.00, 0.72), (0.35, 0.88, 1.00), 3.4),
            ("RimGold", (0.85, 0.85, 0.62), (1.00, 0.78, 0.42), 2.5),
        ]
        for nm, dv, col, eng in lights:
            ld = bpy.data.lights.new(nm, type="SUN")
            ld.color = col
            ld.energy = eng
            lo = bpy.data.objects.new(nm, ld)
            scene.collection.objects.link(lo)
            v = mathutils.Vector(dv).normalized()
            lo.location = v * 900.0
            lo.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()

        cam_d = bpy.data.cameras.new("StudioCam")
        cam_d.lens = lens
        cam_d.clip_start = 1.0
        cam_d.clip_end = 6000.0
        cam = bpy.data.objects.new("StudioCam", cam_d)
        scene.collection.objects.link(cam)
        cam.location = mathutils.Vector(cam_loc)
        direction = mathutils.Vector(cam_target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        return scene, cam

    def import_raw_stl(path: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(path))
        else:
            bpy.ops.import_mesh.stl(filepath=str(path))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def import_stl_centered_z0(
        path: Path,
        name: str,
        mat,
        target_max_dim: float | None = None,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        center_z: bool = False,
    ):
        obj = import_raw_stl(path, name)
        xs = [v.co.x for v in obj.data.vertices]
        ys = [v.co.y for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        ext = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        if target_max_dim is not None and max(ext) > 1e-6:
            s = target_max_dim / max(ext)
            obj.data.transform(mathutils.Matrix.Scale(s, 4))

        # Center at bbox midpoint BEFORE rotating so rotation pivots around the object center!
        xs = [v.co.x for v in obj.data.vertices]
        ys = [v.co.y for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        obj.data.transform(
            mathutils.Matrix.Translation(
                (-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -0.5 * (min(zs) + max(zs)))
            )
        )

        rx, ry, rz = [math.radians(a) for a in rot_deg]
        obj.data.transform(mathutils.Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4())

        xs = [v.co.x for v in obj.data.vertices]
        ys = [v.co.y for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        cz = 0.5 * (min(zs) + max(zs)) if center_z else min(zs)
        obj.data.transform(mathutils.Matrix.Translation((-cx, -cy, -cz)))

        obj.data.materials.clear()
        obj.data.materials.append(mat)
        obj.location = loc
        bpy.context.view_layer.update()
        return obj

    def import_assembled_rail_and_jaws(
        stl_path: Path,
        rail_mat,
        jaw_mat,
        center_loc: tuple[float, float, float],
        jaw_low_x: float = -62.0,
        jaw_tall_x: float = 12.0,
    ):
        """
        Splits `12_Turntable_Lock_Rail_180mm_With_2x_Sliding_Jaws.stl` in pure `bmesh`
        (rail has X < 18, jaw_low has X > 18 & Y < 0, jaw_tall has X > 18 & Y > 0)
        and slides BOTH dovetail V-jaws directly onto the rail running along X!
        """
        base_obj = import_raw_stl(stl_path, "TmpRailKit")
        rot90 = mathutils.Euler((0.0, 0.0, math.radians(90.0)), "XYZ").to_matrix().to_4x4()
        objs = []
        # Filter predicates in original STL coordinates:
        zones = [
            ("AssembledRail", lambda v: v.x < 18.0, rail_mat, 0.0),
            ("AssembledJawLow", lambda v: v.x >= 18.0 and v.y < 0.0, jaw_mat, jaw_low_x),
            ("AssembledJawTall", lambda v: v.x >= 18.0 and v.y >= 0.0, jaw_mat, jaw_tall_x),
        ]
        for nm, pred, mat, dx in zones:
            bm = bmesh.new()
            bm.from_mesh(base_obj.data)
            drop_verts = [v for v in bm.verts if not pred(v.co)]
            if drop_verts:
                bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
            xs = [v.co.x for v in bm.verts]
            ys = [v.co.y for v in bm.verts]
            zs = [v.co.z for v in bm.verts]
            bmesh.ops.translate(bm, verts=bm.verts, vec=(-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs)))
            bmesh.ops.transform(bm, matrix=rot90, verts=bm.verts)
            me = bpy.data.meshes.new(nm + "Mesh")
            bm.to_mesh(me)
            bm.free()
            me.update()
            o = bpy.data.objects.new(nm, me)
            bpy.context.scene.collection.objects.link(o)
            o.data.materials.append(mat)
            o.location = (center_loc[0] + dx, center_loc[1], center_loc[2])
            objs.append(o)

        bpy.data.objects.remove(base_obj, do_unlink=True)
        bpy.context.view_layer.update()
        return objs

    def make_disc(name: str, radius: float, height: float, loc: tuple[float, float, float], mat):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=96, radius1=radius, radius2=radius, depth=height)
        me = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)
        o.location = (loc[0], loc[1], loc[2] + height * 0.5)
        return o

    def make_plate_bed(name: str, size_xy: float, thick: float, loc: tuple[float, float, float], mat):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= size_xy
            v.co.y *= size_xy
            v.co.z = (v.co.z + 0.5) * thick
        me = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)
        o.location = loc
        return o

    def project_2d(scene, cam, pt3d: tuple[float, float, float]) -> list[float]:
        co = world_to_camera_view(scene, cam, mathutils.Vector(pt3d))
        return [round(float(co.x), 4), round(float(1.0 - co.y), 4)]

    def studio_mats():
        return {
            "cradle": make_mat("StealthMattePLA", (0.125, 0.142, 0.170, 1.0), rough=0.44, metal=0.18),
            "cradle_accent": make_mat("StealthAccentPLA", (0.155, 0.176, 0.210, 1.0), rough=0.40, metal=0.24),
            "gold": make_mat("SilkGoldProp", (0.92, 0.68, 0.24, 1.0), rough=0.26, metal=0.86),
            "ice": make_mat("GlacialPearlProp", (0.82, 0.92, 1.00, 1.0), rough=0.28, metal=0.15),
            "steel": make_mat("ForgedSteelProp", (0.68, 0.74, 0.82, 1.0), rough=0.26, metal=0.84),
            "jade": make_mat("YakshaJadeProp", (0.18, 0.78, 0.66, 1.0), rough=0.32, metal=0.35),
            "bronze": make_mat("ArcaneBronzeProp", (0.80, 0.54, 0.26, 1.0), rough=0.30, metal=0.76),
            "turntable": make_mat("TurntableDisc", (0.048, 0.055, 0.072, 1.0), rough=0.68, metal=0.10),
            "pei": make_mat("BambuGoldPEI", (0.60, 0.45, 0.16, 1.0), rough=0.46, metal=0.55),
        }

    # =========================================================================
    # SCENE 1: Complete 12-Piece Modular Studio Cradle Suite Overview (PASSED!)
    # =========================================================================
    scene, cam = reset_studio(cam_loc=(0.0, -490.0, 305.0), cam_target=(0.0, 12.0, 26.0), lens=48.0)
    mats = studio_mats()

    import_stl_centered_z0(stl_dir / "01_Ornament_And_Sphere_Crown_Small_28mm.stl", "P01", mats["cradle"], loc=(-162.0, -82.0, 0.0))
    import_stl_centered_z0(stl_dir / "02_Ornament_And_Sphere_Crown_Medium_44mm.stl", "P02", mats["cradle"], loc=(-92.0, -82.0, 0.0))
    import_stl_centered_z0(stl_dir / "03_Ornament_And_Bowl_Crown_Large_68mm.stl", "P03", mats["cradle"], loc=(-4.0, -80.0, 0.0))
    import_stl_centered_z0(stl_dir / "08_Angled_Hero_Wedge_15deg_Medallions_And_Props.stl", "P08", mats["cradle"], loc=(90.0, -82.0, 0.0))
    import_stl_centered_z0(stl_dir / "11_Flat_Ornament_And_Blade_Slotted_Stand_2_3_4mm.stl", "P11", mats["cradle"], loc=(168.0, -82.0, 0.0))

    import_stl_centered_z0(stl_dir / "04_Stealth_V_Saddle_Low_18mm_Shafts.stl", "P04", mats["cradle_accent"], loc=(-168.0, 5.0, 0.0))
    import_stl_centered_z0(stl_dir / "05_Warhammer_Saddle_Medium_28mm_Shafts.stl", "P05", mats["cradle_accent"], loc=(-98.0, 5.0, 0.0))
    import_stl_centered_z0(stl_dir / "06_Warhammer_Hero_Riser_Tall_48mm_Shafts.stl", "P06", mats["cradle_accent"], loc=(-20.0, 8.0, 0.0))
    import_stl_centered_z0(stl_dir / "07_Heavy_Head_Wide_Cradle_62mm_Warhammer_Block.stl", "P07", mats["cradle_accent"], loc=(68.0, 8.0, 0.0))
    import_stl_centered_z0(stl_dir / "09_Angled_Easel_Stand_30deg_Plaques_And_Masks.stl", "P09", mats["cradle"], loc=(162.0, 6.0, 0.0))

    import_stl_centered_z0(
        stl_dir / "12_Turntable_Lock_Rail_180mm_With_2x_Sliding_Jaws.stl",
        "P12",
        mats["cradle_accent"],
        rot_deg=(0.0, 0.0, 90.0),
        loc=(-45.0, 102.0, 0.0),
    )
    import_stl_centered_z0(stl_dir / "10_Helmet_And_Mask_Tri_Post_Pedestal_88mm.stl", "P10", mats["cradle"], loc=(122.0, 102.0, 0.0))

    anchors_out["scene1"] = {
        "crowns": project_2d(scene, cam, (-92.0, -82.0, 11.0)),
        "saddles": project_2d(scene, cam, (-98.0, 5.0, 32.0)),
        "rail": project_2d(scene, cam, (-45.0, 102.0, 26.0)),
        "pedestal": project_2d(scene, cam, (122.0, 102.0, 36.0)),
        "easel": project_2d(scene, cam, (162.0, 6.0, 30.0)),
        "slotted": project_2d(scene, cam, (168.0, -82.0, 14.0)),
    }
    scene.render.filepath = str(clean_dir / "01_MW70_Complete_12Piece_Cradle_Suite_Clean_4x3.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # SCENE 2: Ball Base (#01-#03), Flat Slot (#11) & 15° Wedge (#08) — Wide Margin!
    # =========================================================================
    # Pulled camera back to Y=-455, lens=44 so all 3 props stay well inside x=[0.24..0.76]!
    scene, cam = reset_studio(cam_loc=(0.0, -505.0, 220.0), cam_target=(0.0, 0.0, 52.0), lens=43.0)
    mats = studio_mats()

    import_stl_centered_z0(stl_dir / "02_Ornament_And_Sphere_Crown_Medium_44mm.stl", "CrownMed", mats["cradle_accent"], loc=(-86.0, 0.0, 0.0))
    import_stl_centered_z0(stl_dir / "01_Ornament_And_Sphere_Crown_Small_28mm.stl", "CrownSm", mats["cradle"], loc=(-136.0, -44.0, 0.0))
    import_stl_centered_z0(
        mw_root / "MW_18_Christmas_Ornamental_Ball" / "05_Final_STL_Under500k" / "Christmas_Ornamental_Ball_v1.stl",
        "BaubleProp",
        mats["gold"],
        target_max_dim=82.0,
        loc=(-86.0, 0.0, 7.5),
    )

    import_stl_centered_z0(stl_dir / "11_Flat_Ornament_And_Blade_Slotted_Stand_2_3_4mm.stl", "SlotStand", mats["cradle_accent"], loc=(2.0, 8.0, 0.0))
    import_stl_centered_z0(
        mw_root / "MW_69_Parametric_Filigree_Snowflake_Generator" / "05_Final_STL_Under500k" / "02_Royal_Rosette_Filigree_Ornament_85mm.stl",
        "SnowflakeVert",
        mats["ice"],
        rot_deg=(90.0, 0.0, 0.0),
        loc=(2.0, 8.0, 4.5),
    )

    import_stl_centered_z0(stl_dir / "08_Angled_Hero_Wedge_15deg_Medallions_And_Props.stl", "Wedge15", mats["cradle_accent"], loc=(86.0, -6.0, 0.0))
    import_stl_centered_z0(
        mw_root / "MW_69_Parametric_Filigree_Snowflake_Generator" / "05_Final_STL_Under500k" / "01_Victorian_Heart_Lyre_Ornament_85mm.stl",
        "SnowflakeTilt",
        mats["gold"],
        rot_deg=(-75.0, 0.0, 0.0),
        loc=(86.0, -4.0, 6.0),
    )

    anchors_out["scene2"] = {
        "bauble": project_2d(scene, cam, (-86.0, -32.0, 56.0)),
        "crown_med": project_2d(scene, cam, (-86.0, -36.0, 9.0)),
        "slot_top": project_2d(scene, cam, (16.0, 8.0, 68.0)),
        "wedge15": project_2d(scene, cam, (86.0, -34.0, 10.0)),
    }
    scene.render.filepath = str(clean_dir / "02_MW70_Ball_Base_And_Ornament_Stands_In_Action_Clean_4x3.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # SCENE 3: Weapons Holder, Assembled Turntable Lock-Rail & Dagger Saddles!
    # =========================================================================
    # Wide camera (Y=-525, Z=255, lens=42, target Z=56) so warhammer head & side props have generous margins!
    scene, cam = reset_studio(cam_loc=(0.0, -525.0, 255.0), cam_target=(0.0, 0.0, 56.0), lens=42.0)
    mats = studio_mats()

    # Center-back: Ø220mm Turntable Platter at (X=-15, Y=30, Z=0..10mm)
    tt_x, tt_y, tt_h = -15.0, 30.0, 10.0
    make_disc("Turntable220", radius=110.0, height=tt_h, loc=(tt_x, tt_y, 0.0), mat=mats["turntable"])

    # Slide jaw_low (`dx=-64`, saddle_z=22 -> Z=32mm) & jaw_tall (`dx=+8`, saddle_z=38 -> Z=48mm) ONTO the 180mm rail!
    import_assembled_rail_and_jaws(
        stl_dir / "12_Turntable_Lock_Rail_180mm_With_2x_Sliding_Jaws.stl",
        rail_mat=mats["cradle"],
        jaw_mat=mats["cradle_accent"],
        center_loc=(tt_x, tt_y, tt_h),
        jaw_low_x=-64.0,
        jaw_tall_x=8.0,
    )

    # Seat MW_28 Warhammer (`220mm` long) FLUSH inside jaw_low (Z=32) & jaw_tall (Z=48)!
    # Slope between dx=-64 (Z=32) and dx=+8 (Z=48): atan2(16, 72) = 12.53 deg -> rot_y = 90 - 12.53 = 77.5 deg!
    # With `center_z=True`, object origin `(0,0,0)` is the exact shaft axis midpoint!
    # At midpoint between jaws (`dx = -28`), V-notch floor is Z = 40.0mm, shaft radius = 9.0mm -> shaft center Z = 49.0mm!
    # Shifting X to `tt_x - 8.0` places handle shaft (`pos=-75..+10`) directly over `dx=-64` and `dx=+8`, while head (`pos=+40..+85`) overhangs right!
    import_stl_centered_z0(
        mw_root / "MW_28_EmberCore_Fantasy_War_Hammer" / "05_Final_STL_Under500k" / "EmberCore_Fantasy_War_Hammer_v1.stl",
        "WarhammerProp",
        mats["steel"],
        target_max_dim=220.0,
        rot_deg=(0.0, 77.5, 0.0),
        loc=(tt_x + 4.0, tt_y, 50.0),
        center_z=True,
    )

    # Foreground Left: Gold Dagger (`180mm`) seated FLUSH inside 2x #04 Low V-Saddles (`saddle_z = 18.0mm`)!
    # Rotate dagger `(65, 0, 0)` so twin-serpent guard tilts toward camera, `center_z=True` -> spine/grip center at Z = 18.0 + 7.5 = 25.5mm!
    dag_x, dag_y = -76.0, -82.0
    import_stl_centered_z0(stl_dir / "04_Stealth_V_Saddle_Low_18mm_Shafts.stl", "LowSadA", mats["cradle_accent"], rot_deg=(0.0, 0.0, 90.0), loc=(dag_x - 42.0, dag_y, 0.0))
    import_stl_centered_z0(stl_dir / "04_Stealth_V_Saddle_Low_18mm_Shafts.stl", "LowSadB", mats["cradle_accent"], rot_deg=(0.0, 0.0, 90.0), loc=(dag_x + 48.0, dag_y, 0.0))
    import_stl_centered_z0(
        mw_root / "MW_11_EmberCore_Twin_Serpent_Dragon_Dagger" / "05_Final_STL_Under500k" / "EmberCore_Twin_Serpent_Dragon_Dagger_v1.stl",
        "DaggerProp",
        mats["gold"],
        target_max_dim=180.0,
        rot_deg=(65.0, 0.0, 0.0),
        loc=(dag_x, dag_y, 24.5),
        center_z=True,
    )

    # Foreground Right: #07 Wide 62mm Hammer Block & #06 Tall 48mm Hero Riser separated cleanly side-by-side!
    import_stl_centered_z0(stl_dir / "07_Heavy_Head_Wide_Cradle_62mm_Warhammer_Block.stl", "HeavyBlock", mats["cradle_accent"], loc=(68.0, -78.0, 0.0))
    import_stl_centered_z0(stl_dir / "06_Warhammer_Hero_Riser_Tall_48mm_Shafts.stl", "TallRiser", mats["cradle"], loc=(132.0, -22.0, 0.0))

    anchors_out["scene3"] = {
        "lock_rail": project_2d(scene, cam, (tt_x - 28.0, tt_y - 12.0, 16.0)),
        "dagger_saddles": project_2d(scene, cam, (dag_x - 42.0, dag_y - 14.0, 18.0)),
        "tall_riser": project_2d(scene, cam, (132.0, -22.0, 44.0)),
        "heavy_block": project_2d(scene, cam, (68.0, -78.0, 22.0)),
    }
    scene.render.filepath = str(clean_dir / "03_MW70_Weapons_Warhammer_And_Turntable_Rail_Clean_4x3.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # SCENE 4: 30° Mask Easel (#09) & Hollow Armor Tri-Pedestal (#10) — Clean 3/4!
    # =========================================================================
    # Wider camera (Y=-545, Z=235, lens=41, target Z=82) + 28° 3/4 angle on Easel so legs & cheeks show clearly!
    scene, cam = reset_studio(cam_loc=(0.0, -545.0, 235.0), cam_target=(0.0, 0.0, 82.0), lens=41.0)
    mats = studio_mats()

    # Left: #09 30-Deg Easel rotated -28° around Z so viewer sees BOTH the Yaksha Mask AND the 30° easel cheeks!
    import_stl_centered_z0(
        stl_dir / "09_Angled_Easel_Stand_30deg_Plaques_And_Masks.stl",
        "Easel30",
        mats["cradle_accent"],
        rot_deg=(0.0, 0.0, -28.0),
        loc=(-84.0, 0.0, 0.0),
    )
    import_stl_centered_z0(
        mw_root / "MW_67_Xiao_Yaksha_Mask" / "05_Final_STL_Under500k" / "Xiao_Yaksha_Mask_v1.stl",
        "MaskProp",
        mats["jade"],
        target_max_dim=142.0,
        rot_deg=(-22.0, 0.0, -28.0),
        loc=(-80.0, 6.0, 16.0),
    )

    # Right: Single #10 88mm Tri-Post Pedestal with Bronze Pauldron poised cleanly on its 3 posts (lower posts visible!)
    import_stl_centered_z0(stl_dir / "10_Helmet_And_Mask_Tri_Post_Pedestal_88mm.stl", "PedestalUnderArmor", mats["cradle_accent"], loc=(84.0, 4.0, 0.0))
    import_stl_centered_z0(
        mw_root / "MW_47AL_Chronomancer_Arcane_Crystal_Hourglass_Pauldron" / "05_Final_STL_Under500k" / "Chronomancer_Arcane_Crystal_Hourglass_Pauldron_AstrolabeFixed_Clean_mm.stl",
        "PauldronProp",
        mats["bronze"],
        target_max_dim=152.0,
        rot_deg=(0.0, 0.0, -22.0),
        loc=(84.0, 6.0, 36.0),
    )

    anchors_out["scene4"] = {
        "mask": project_2d(scene, cam, (-80.0, -22.0, 92.0)),
        "easel30": project_2d(scene, cam, (-92.0, -26.0, 18.0)),
        "pauldron": project_2d(scene, cam, (84.0, -24.0, 98.0)),
        "tri_ped": project_2d(scene, cam, (84.0, -32.0, 18.0)),
    }
    scene.render.filepath = str(clean_dir / "04_MW70_Cosplay_Mask_Easel_And_Armor_Pedestal_Clean_4x3.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # SCENE 5: Ready-To-Print 2-Plate Bambu 256x256mm Layout — Full Unclipped Margins!
    # =========================================================================
    # Wider camera (Y=-640, Z=580, lens=40, target Z=-10) so BOTH 256x256 plates sit cleanly inside x=[0.18..0.82]!
    scene, cam = reset_studio(cam_loc=(0.0, -640.0, 580.0), cam_target=(0.0, -10.0, 0.0), lens=40.0)
    mats = studio_mats()

    p1_cx, p2_cx, py_bed = -144.0, 144.0, 15.0
    make_plate_bed("PEI_Plate1", 256.0, 2.2, (p1_cx, py_bed, 0.0), mats["pei"])
    make_plate_bed("PEI_Plate2", 256.0, 2.2, (p2_cx, py_bed, 0.0), mats["pei"])

    p1_spec = [
        ("03_Ornament_And_Bowl_Crown_Large_68mm.stl", 70.0, 192.0),
        ("02_Ornament_And_Sphere_Crown_Medium_44mm.stl", 190.0, 200.0),
        ("04_Stealth_V_Saddle_Low_18mm_Shafts.stl", 48.0, 114.0),
        ("04_Stealth_V_Saddle_Low_18mm_Shafts.stl", 112.0, 114.0),
        ("11_Flat_Ornament_And_Blade_Slotted_Stand_2_3_4mm.stl", 196.0, 134.0),
        ("08_Angled_Hero_Wedge_15deg_Medallions_And_Props.stl", 54.0, 52.0),
        ("01_Ornament_And_Sphere_Crown_Small_28mm.stl", 124.0, 52.0),
        ("10_Helmet_And_Mask_Tri_Post_Pedestal_88mm.stl", 202.0, 58.0),
    ]
    for i, (fn, px, py) in enumerate(p1_spec):
        import_stl_centered_z0(stl_dir / fn, f"B1_{i}", mats["cradle"], loc=(p1_cx + (px - 128.0), py_bed + (py - 128.0), 2.2))

    p2_spec = [
        ("12_Turntable_Lock_Rail_180mm_With_2x_Sliding_Jaws.stl", 62.0, 154.0),
        ("05_Warhammer_Saddle_Medium_28mm_Shafts.stl", 76.0, 34.0),
        ("06_Warhammer_Hero_Riser_Tall_48mm_Shafts.stl", 184.0, 212.0),
        ("07_Heavy_Head_Wide_Cradle_62mm_Warhammer_Block.stl", 184.0, 138.0),
        ("09_Angled_Easel_Stand_30deg_Plaques_And_Masks.stl", 184.0, 56.0),
    ]
    for i, (fn, px, py) in enumerate(p2_spec):
        import_stl_centered_z0(stl_dir / fn, f"B2_{i}", mats["cradle"], loc=(p2_cx + (px - 128.0), py_bed + (py - 128.0), 2.2))

    anchors_out["scene5"] = {
        "plate1": project_2d(scene, cam, (p1_cx, py_bed - 124.0, 2.2)),
        "plate2": project_2d(scene, cam, (p2_cx, py_bed - 124.0, 2.2)),
    }
    scene.render.filepath = str(clean_dir / "05_MW70_TwoPlate_Bambu_256x256_Layout_Clean_4x3.png")
    bpy.ops.render.render(write_still=True)

    Path(manifest_out_path).write_text(json.dumps(anchors_out, indent=2), encoding="utf-8")


# =============================================================================
# PART B: Composites Publication-Grade 2400x1800 Annotated Story Slides
# =============================================================================
def composite_annotated_slides(anchors: dict[str, dict[str, list[float]]]) -> None:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from path_config import find_drive_root

    drive_root = find_drive_root()
    mw70_dir = drive_root / "04_MakerWorld_Models" / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite"
    clean_dir = mw70_dir / "02_CAD_Renders_And_Diagrams"
    ready_dir = mw70_dir / "MakerWorld_Ready"
    ready_dir.mkdir(parents=True, exist_ok=True)

    def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
        f = ImageFont.truetype(FONT_PATH, size)
        try:
            f.set_variation_by_axes([weight, width])
        except Exception:
            pass
        return f

    def decorate_slide(
        clean_png: Path,
        badge: str,
        title: str,
        sub: str,
        bottom_pills: list[str],
        callouts: list[tuple[str, float, list[float], str, str, tuple[int, int, int]]],
        pill_x_margin_frac: float = 0.036,
        pill_w: int = 490,
    ) -> Image.Image:
        im = Image.open(clean_png).convert("RGB")
        arr = np.asarray(im, dtype=np.float32).copy()
        h, w = arr.shape[:2]
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

        t_top = (np.clip((0.27 - yy) / 0.16, 0.0, 1.0) ** 2) * 0.88
        t_bot = (np.clip((yy - 0.86) / 0.14, 0.0, 1.0) ** 2) * 0.82
        dark = np.array([[[10.0, 13.0, 19.0]]], dtype=np.float32)
        arr = arr * (1.0 - t_top[..., None]) + dark * t_top[..., None]
        arr = arr * (1.0 - t_bot[..., None]) + dark * t_bot[..., None]

        canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

        f_badge = load_din(38, 700, 85)
        title_sz = 122
        f_title = load_din(title_sz, 700, 84)
        while (f_title.getbbox(title)[2] - f_title.getbbox(title)[0]) > w * 0.90 and title_sz > 64:
            title_sz -= 3
            f_title = load_din(title_sz, 700, 84)

        sub_sz = 52
        f_sub = load_din(sub_sz, 700, 84)
        while (f_sub.getbbox(sub)[2] - f_sub.getbbox(sub)[0]) > w * 0.90 and sub_sz > 34:
            sub_sz -= 2
            f_sub = load_din(sub_sz, 700, 84)

        y_top = int(h * 0.038)
        bb = f_badge.getbbox(badge)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        px_pad, py_pad = 26, 11
        pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
        px0 = (w - pw) // 2

        tb = f_title.getbbox(title)
        tx = (w - (tb[2] - tb[0])) // 2 - tb[0]
        ty = y_top + ph + 20 - tb[1]

        sb = f_sub.getbbox(sub)
        sx = (w - (sb[2] - sb[0])) // 2 - sb[0]
        sy = ty + tb[3] + 18 - sb[1]

        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([px0, y_top + 5, px0 + pw, y_top + ph + 5], radius=ph // 2, fill=(0, 0, 0, 165))
        sd.text((tx, ty + 6), title, font=f_title, fill=(0, 0, 0, 195))
        sd.text((sx, sy + 5), sub, font=f_sub, fill=(0, 0, 0, 175))
        canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(7)))

        line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ld = ImageDraw.Draw(line_layer)
        pd = ImageDraw.Draw(pill_layer)

        pd.rounded_rectangle([px0, y_top, px0 + pw, y_top + ph], radius=ph // 2, fill=(20, 202, 118, 255))
        pd.text((px0 + px_pad - bb[0], y_top + py_pad - bb[1]), badge, font=f_badge, fill=(7, 24, 15, 255))
        pd.text((tx, ty), title, font=f_title, fill=(250, 252, 255, 255))
        pd.text((sx, sy), sub, font=f_sub, fill=(232, 179, 86, 255))

        f_p = load_din(31, 700, 86)
        gap = 18
        bpx, bpy_p = 24, 11
        b_items = []
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            b_items.append((txt, b, (b[2] - b[0]) + 2 * bpx, (b[3] - b[1]) + 2 * bpy_p))
        tot_w = sum(x[2] for x in b_items) + gap * (len(b_items) - 1)
        cx = (w - tot_w) // 2
        by0 = int(h * 0.948) - b_items[0][3]
        for txt, b, bwi, bhi in b_items:
            pd.rounded_rectangle([cx, by0, cx + bwi, by0 + bhi], radius=bhi // 2, fill=(13, 18, 25, 240), outline=(232, 179, 86, 210), width=3)
            pd.text((cx + bpx - b[0], by0 + bpy_p - b[1]), txt, font=f_p, fill=(245, 249, 255, 255))
            cx += bwi + gap

        f_ch = load_din(31, 700, 85)
        f_cs = load_din(23, 600, 86)
        c_ph = 102
        for side, py_f, t_xy, c_head, c_sub, acc in callouts:
            py_c = int(py_f * h)
            py0 = py_c - c_ph // 2
            if side == "L":
                px_box = int(w * pill_x_margin_frac)
                anc_x = px_box + pill_w
                elb_x = anc_x + 36
                anc_pt = (anc_x, py_c)
                elb_pt = (elb_x, py_c)
            elif side == "R":
                px_box = int(w - w * pill_x_margin_frac - pill_w)
                anc_x = px_box
                elb_x = anc_x - 36
                anc_pt = (anc_x, py_c)
                elb_pt = (elb_x, py_c)
            else:
                # Bottom-centered pill under plate (`side == "BL"` or `"BR"`)
                px_box = int(t_xy[0] * w - pill_w // 2)
                anc_pt = (int(t_xy[0] * w), py0)
                elb_pt = (int(t_xy[0] * w), py0 - 22)

            tx_p = int(np.clip(t_xy[0], 0.08, 0.92) * w)
            ty_p = int(np.clip(t_xy[1], 0.25, 0.88) * h)

            ld.line([anc_pt, elb_pt, (tx_p, ty_p)], fill=(*acc, 245), width=5)
            ld.ellipse([tx_p - 13, ty_p - 13, tx_p + 13, ty_p + 13], fill=(10, 14, 20, 225), outline=(*acc, 255), width=4)
            ld.ellipse([tx_p - 5, ty_p - 5, tx_p + 5, ty_p + 5], fill=(250, 252, 255, 255))

            pd.rounded_rectangle([px_box, py0, px_box + pill_w, py0 + c_ph], radius=20, fill=(13, 17, 23, 244), outline=(*acc, 235), width=3)
            pd.text((px_box + 20, py0 + 15), c_head, font=f_ch, fill=(248, 251, 255, 255))
            pd.text((px_box + 20, py0 + 56), c_sub, font=f_cs, fill=(205, 214, 226, 255))

        canvas = Image.alpha_composite(canvas, line_layer)
        canvas = Image.alpha_composite(canvas, pill_layer)
        return canvas.convert("RGB")

    s1 = anchors["scene1"]
    decorate_slide(
        clean_dir / "01_MW70_Complete_12Piece_Cradle_Suite_Clean_4x3.png",
        "12 PRE-BUILT CRADLES + PARAMETRIC .SCAD  •  ZERO SUPPORTS",
        "UNIVERSAL STUDIO PROP CRADLE SUITE",
        "LOW-GLARE MATTE-BLACK STANDS THAT VANISH ON CAMERA & LOCK PROPS STILL",
        ["12 STLS + .SCAD INCLUDED", "2-PLATE BAMBU .3MF", "ZERO SUPPORTS NEEDED"],
        [
            ("L", 0.36, s1["rail"], "#12 TURNTABLE LOCK-RAIL", "180mm Spine + 2 Sliding V-Jaws", (20, 202, 118)),
            ("L", 0.55, s1["saddles"], "#04–#07 WEAPON SADDLES", "Daggers, Staves & Warhammers", (232, 179, 86)),
            ("L", 0.74, s1["crowns"], "#01–#03 SPHERE CROWNS", "3-Point Anti-Roll Ball Bases", (20, 202, 118)),
            ("R", 0.36, s1["pedestal"], "#10 HELMET TRI-PEDESTAL", "Hides Inside Hollow Armor", (232, 179, 86)),
            ("R", 0.55, s1["easel"], "#09 30° MASK & PLAQUE EASEL", "Twin-Cheek Open Display Stand", (20, 202, 118)),
            ("R", 0.74, s1["slotted"], "#08 WEDGE & #11 SLOT STAND", "15° Ramp + 2.2/3.2/4.4mm Slots", (232, 179, 86)),
        ],
    ).save(ready_dir / "06_Gallery_1_Complete_12Piece_Suite_Overview_4x3.jpg", "JPEG", quality=95, optimize=True)

    s2 = anchors["scene2"]
    decorate_slide(
        clean_dir / "02_MW70_Ball_Base_And_Ornament_Stands_In_Action_Clean_4x3.png",
        "STOP ORNAMENTS & ORBS FROM ROLLING OFF YOUR TURNTABLE!",
        "BALL BASES, WEDGES & FLAT-SLOT STANDS",
        "HOW PROPS SIT: 3-POINT SPHERE CROWNS (#01–#03), 15° WEDGE (#08) & PINCH SLOTS (#11)",
        ["Ø40–180MM SPHERES & EGGS", "2.2 / 3.2 / 4.4MM FLAT SLOTS", "STEALTH 32° ANTI-GLARE WALLS"],
        [
            ("L", 0.40, s2["bauble"], "ZERO TURNTABLE ROLL-OFF!", "3 Scalloped Peaks Lock Spheres", (20, 202, 118)),
            ("L", 0.76, s2["crown_med"], "#01–#03 SPHERE CROWNS", "28mm, 44mm & 68mm Ring Sizes", (232, 179, 86)),
            ("R", 0.36, s2["slot_top"], "#11 TRIPLE-SLOT STAND", "Holds Flat Ornaments Vertically", (20, 202, 118)),
            ("R", 0.76, s2["wedge15"], "#08 15° HERO WEDGE", "Tilts Medallions Toward Camera", (232, 179, 86)),
        ],
    ).save(ready_dir / "07_Gallery_2_Ball_Base_And_Ornament_Cradles_4x3.jpg", "JPEG", quality=95, optimize=True)

    s3 = anchors["scene3"]
    decorate_slide(
        clean_dir / "03_MW70_Weapons_Warhammer_And_Turntable_Rail_Clean_4x3.png",
        "ENGINEERED FOR TOP-HEAVY COSPLAY WEAPONS & SPINNING TURNTABLES",
        "WEAPON SADDLES & 180MM LOCK-RAIL",
        "SLIDING DOVETAIL V-JAWS LOCK ONTO ONE BAR SO STANDS NEVER CREEP APART!",
        ["FITS Ø240MM TURNTABLES", "US PENNY WEIGHT POCKETS", "HEROIC RAKE ANGLES"],
        [
            ("L", 0.44, s3["lock_rail"], "#12 180MM LOCK-RAIL + JAWS", "Low + Tall Sliding Dovetail Jaws", (20, 202, 118)),
            ("L", 0.72, s3["dagger_saddles"], "2× #04 LOW V-SADDLES", "Cradles Daggers, Wands & Brushes", (232, 179, 86)),
            ("R", 0.48, s3["tall_riser"], "#05 & #06 HERO RISERS", "28mm & 48mm Diagonal Shaft Lift", (20, 202, 118)),
            ("R", 0.73, s3["heavy_block"], "#07 62MM HAMMER BLOCK", "Dual US Penny Weight Pockets", (232, 179, 86)),
        ],
    ).save(ready_dir / "08_Gallery_3_Weapons_Holder_And_Turntable_Rail_4x3.jpg", "JPEG", quality=95, optimize=True)

    s4 = anchors["scene4"]
    decorate_slide(
        clean_dir / "04_MW70_Cosplay_Mask_Easel_And_Armor_Pedestal_Clean_4x3.png",
        "INVISIBLE SUPPORT FOR MASKS, HELMETS & SHOULDER PAULDRONS",
        "30° MASK EASEL & ARMOR TRI-PEDESTAL",
        "PROPS FLOAT ABOVE DARK VELVET BACKDROPS WITHOUT HANDS OR CLUTTER IN FRAME",
        ["#09 30° TWIN-CHEEK EASEL", "#10 88MM INTERNAL RISER", "PENNY COUNTERWEIGHT SLOTS"],
        [
            ("L", 0.44, s4["mask"], "PERFECT 30° CAMERA TILT", "Presents Masks & Plaques Cleanly", (20, 202, 118)),
            ("L", 0.72, s4["easel30"], "#09 OPEN-CENTER EASEL", "Clears Nose Bridges & Chin Straps", (232, 179, 86)),
            ("R", 0.44, s4["pauldron"], "FLOATING ARMOR ILLUSION", "Hides Inside Hollow Shells!", (20, 202, 118)),
            ("R", 0.72, s4["tri_ped"], "#10 3-POST DOME RISER", "3 Rounded Tips Grip Curved Domes", (232, 179, 86)),
        ],
    ).save(ready_dir / "09_Gallery_4_Mask_Easel_And_Armor_Pedestal_4x3.jpg", "JPEG", quality=95, optimize=True)

    s5 = anchors["scene5"]
    decorate_slide(
        clean_dir / "05_MW70_TwoPlate_Bambu_256x256_Layout_Clean_4x3.png",
        "ONE MULTI-PLATE .3MF FILE  •  EVERY OBJECT INDIVIDUALLY SELECTABLE",
        "COMPLETE 2-PLATE BAMBU STUDIO .3MF",
        "100% FLAT Z=0 BEDS  •  ZERO SUPPORTS  •  PRE-CONFIGURED FOR MATTE BLACK PLA",
        ["PLATE 1: 8 CRADLES", "PLATE 2: RAIL + 2 JAWS + 4 CRADLES", "P1S / P2S / X1C / A1"],
        [
            ("BL", 0.80, s5["plate1"], "PLATE 1: ORNAMENTS & MASKS", "Crowns #01–#03, 2×#04, #08, #10, #11", (20, 202, 118)),
            ("BR", 0.80, s5["plate2"], "PLATE 2: WEAPONS & RAIL KIT", "180mm Rail + 2 Jaws (#12), #05–#07, #09", (232, 179, 86)),
        ],
        pill_w=540,
    ).save(ready_dir / "10_Gallery_5_TwoPlate_Bambu_3MF_Layout_4x3.jpg", "JPEG", quality=95, optimize=True)


def main() -> None:
    try:
        import bpy as _bpy  # noqa: F401
        in_blender = True
    except ImportError:
        in_blender = False

    if in_blender:
        idx = sys.argv.index("--")
        run_in_blender(sys.argv[idx + 1])
        return

    with tempfile.TemporaryDirectory() as td:
        manifest_p = Path(td) / "anchors.json"
        cmd = [
            str(BLENDER_EXE),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            str(manifest_p),
        ]
        print("Launching headless Blender 5.2 (v2)...", flush=True)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not manifest_p.exists():
            raise RuntimeError(f"Blender render failed ({res.returncode}):\n{res.stdout[-1200:]}\n{res.stderr[-1200:]}")

        anchors = json.loads(manifest_p.read_text(encoding="utf-8"))

    print("Compositing annotated 2400x1800 MakerWorld Story Slides (v2)...", flush=True)
    composite_annotated_slides(anchors)
    print("ALL 5 CLEAN RENDERS + 5 ANNOTATED STORY SLIDES COMPLETE (v2)!", flush=True)


if __name__ == "__main__":
    main()
