#!/usr/bin/env python3
r"""
MW_60 Flinn's Lantern Family — Next-Level MakerWorld `2400×1800` (4:3) Story Render Suite
=========================================================================================
Renders high-resolution (`2400×1800`) 3D studio master scenes in headless Blender 5.2 using
the ACTUAL final 100%-watertight STLs, projects exact 3D feature anchors through the camera
matrix (`world_to_camera_view`) for sub-pixel callout precision, and composites publication-grade
MakerWorld `4:3` Infographic Story Slides (`Bahnschrift` DIN Bold Condensed + Emerald/Cyan/Gold
dark-glass callout pills + zero-crossing dogleg leader lines):

  • `MW_60_Flinns_Lantern` (Regular 13.1" / 333.0 mm):
      - `20_MW_Story_1_Exploded_Architecture_4x3.jpg`  (+ refreshes `10_...Exploded...png`)
      - `21_MW_Story_2_XRay_EmberCore_Electronics_4x3.jpg`
      - `22_MW_Story_3_Articulated_Handle_And_Finial_4x3.jpg`
      - `23_MW_Story_4_Magnetic_Rear_Access_4x3.jpg`
      - `24_MW_Story_5_TwoPlate_Bambu_PEI_Layout_4x3.jpg`
      - `25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg`

  • `MW_60_Flinns_Lantern_XL_19in` (Grand 19.0" / 482.6 mm):
      - `20_MW_Story_1_Exploded_Architecture_4x3.jpg`  (+ refreshes `10_...Exploded...png`)
      - `21_MW_Story_2_XRay_EmberCore_Electronics_4x3.jpg`
      - `22_MW_Story_3_Articulated_Handle_And_Finial_4x3.jpg`
      - `23_MW_Story_4_Magnetic_Rear_Access_4x3.jpg`
      - `24_MW_Story_5_MultiPlate_Bambu_PEI_Layout_4x3.jpg`
      - `25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg`

  • `MW_60_Flins_Lantern_Wall_Hook` (Concealed Slide-Lock Sconce, 246.0 mm):
      - `20_MW_Story_1_Concealed_Cleat_Exploded_And_Cutaway_4x3.jpg`
      - `21_MW_Story_2_Prop_Family_And_Wall_Sconce_4x3.jpg`
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# ============================================================================
# PART A: Headless Blender 5.2 Master Scene Renderer + Exact 3D->2D Projector
# ============================================================================
def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    mode = cfg["mode"]  # "regular", "xl", or "family_and_hook"
    out_manifest = {}

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = src_obj.matrix_world.copy()
        return o

    def make_obj_from_bmesh(bm, name: str):
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        me.update()
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    def make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        for v in bm.verts:
            v.co.x = v.co.x * sx + cx
            v.co.y = v.co.y * sy + cy
            v.co.z = v.co.z * sz + cz
        return make_obj_from_bmesh(bm, name)

    def make_cyl(name: str, r: float, depth: float, loc: tuple[float, float, float], rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0), segs: int = 40):
        bm = bmesh.new()
        mat = mathutils.Matrix.Translation(loc) @ mathutils.Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=segs, radius1=r, radius2=r, depth=depth, matrix=mat)
        return make_obj_from_bmesh(bm, name)

    def setup_studio(res_x: int = 2400, res_y: int = 1800):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.image_settings.file_format = "PNG"

        if not scene.world:
            scene.world = bpy.data.worlds.new("MWStudioWorld")
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.032, 0.040, 0.062, 1.0)
            bg.inputs[1].default_value = 1.0

        for lname, dvec, col, eng in [
            ("KeyLight",  (-0.85, -1.00, 0.75), (1.00, 0.98, 0.95), 3.8),
            ("FillLight", ( 1.05, -0.75, 0.35), (0.80, 0.90, 1.00), 2.1),
            ("RimCyan",   ( 0.25,  1.00, 0.80), (0.55, 0.85, 1.00), 2.6),
            ("UnderLift", ( 0.00, -0.90, -0.55),(0.70, 0.78, 0.92), 0.9),
        ]:
            ld = bpy.data.lights.new(lname, type="SUN")
            ld.color = col
            ld.energy = eng
            lo = bpy.data.objects.new(lname, ld)
            scene.collection.objects.link(lo)
            lo.location = mathutils.Vector(dvec).normalized() * 900.0
            lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

        cam_d = bpy.data.cameras.new("MWCam")
        cam_d.lens = 58
        cam_d.clip_start = 1.0
        cam_d.clip_end = 8000.0
        cam = bpy.data.objects.new("MWCam", cam_d)
        scene.collection.objects.link(cam)
        scene.camera = cam
        return scene, cam

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.34, metal: float = 0.22, emit_rgba: tuple[float, float, float, float] | None = None, emit_str: float = 0.0, alpha: float = 1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        if emit_rgba is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emit_rgba
            bsdf.inputs["Emission Strength"].default_value = emit_str
        if alpha < 1.0 and "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
            if hasattr(m, "blend_method"):
                m.blend_method = "BLEND"
        return m

    def project_pts(scene, cam, pts_dict: dict[str, tuple[float, float, float]]) -> dict[str, list[float]]:
        bpy.context.view_layer.update()
        rx, ry = scene.render.resolution_x, scene.render.resolution_y
        out = {}
        for k, (wx, wy, wz) in pts_dict.items():
            co_2d = world_to_camera_view(scene, cam, mathutils.Vector((wx, wy, wz)))
            px = float(co_2d.x * rx)
            py = float((1.0 - co_2d.y) * ry)
            out[k] = [round(px, 1), round(py, 1)]
        return out

    def build_helical_led_strip(name: str, r_groove: float, z_start: float, pitch: float, n_turns: int, strip_w: float = 9.2, open_rear_window: bool = False):
        bm = bmesh.new()
        u_vals = np.linspace(0.06, n_turns - 0.12, n_turns * 60)
        seg_rows = []
        cur_seg = []
        for uu in u_vals:
            deg = (float(uu) * 360.0) % 360.0
            if open_rear_window and (250.0 < deg < 290.0):
                if len(cur_seg) >= 2:
                    seg_rows.append(cur_seg)
                cur_seg = []
                continue
            ang = math.radians(deg)
            zc = z_start + (float(uu) + 0.5) * pitch
            ro = r_groove + 0.45
            ca, sa = math.cos(ang), math.sin(ang)
            cur_seg.append((
                bm.verts.new((ro * ca, ro * sa, zc - 0.5 * strip_w)),
                bm.verts.new((ro * ca, ro * sa, zc + 0.5 * strip_w)),
                bm.verts.new(((ro - 0.55) * ca, (ro - 0.55) * sa, zc - 0.5 * strip_w)),
                bm.verts.new(((ro - 0.55) * ca, (ro - 0.55) * sa, zc + 0.5 * strip_w)),
            ))
        if len(cur_seg) >= 2:
            seg_rows.append(cur_seg)
        for rows in seg_rows:
            a0, a1, b0, b1 = rows[0]
            bm.faces.new([a0, a1, b1, b0])
            a0, a1, b0, b1 = rows[-1]
            bm.faces.new([b0, b1, a1, a0])
            for i in range(len(rows) - 1):
                a0, a1, b0, b1 = rows[i]
                c0, c1, d0, d1 = rows[i + 1]
                bm.faces.new([a0, c0, c1, a1])
                bm.faces.new([b1, d1, d0, b0])
                bm.faces.new([a1, c1, d1, b1])
                bm.faces.new([b0, d0, c0, a0])
        return make_obj_from_bmesh(bm, name)

    # ========================================================================
    # MODE 1 & 2: Regular `13.1"` (`333 mm`) or XL `19.0"` (`482.6 mm`) Story Suite
    # ========================================================================
    if mode in ("regular", "xl"):
        is_xl = (mode == "xl")
        S = (482.60 / 150.0) if is_xl else (333.00 / 150.0)
        stl_d = Path(cfg["stl_dir"])
        raw_d = Path(cfg["raw_out_dir"])
        raw_d.mkdir(parents=True, exist_ok=True)

        def load_assembled_kit(scene, open_rear_strip: bool = False):
            mats = {
                "iron":  make_mat("M_Iron",  (0.30, 0.36, 0.46, 1.0), 0.34, 0.35),
                "steel": make_mat("M_Steel", (0.48, 0.56, 0.70, 1.0), 0.28, 0.35),
                "gold":  make_mat("M_Gold",  (0.88, 0.68, 0.30, 1.0), 0.25, 0.55),
                "mag":   make_mat("M_Mag",   (0.84, 0.88, 0.95, 1.0), 0.16, 0.85),
                "glass": make_mat("M_Glass", (0.55, 0.86, 1.00, 1.0), 0.20, 0.0, (0.10, 0.55, 1.00, 1.0), 0.42),
                "core":  make_mat("M_Core",  (0.14, 0.16, 0.22, 1.0), 0.42, 0.10),
                "flame": make_mat("M_Flame", (0.18, 0.85, 1.00, 1.0), 0.15, 0.0, (0.12, 0.78, 1.00, 1.0), 5.2),
                "pcb":   make_mat("M_PCB",   (0.08, 0.55, 0.32, 1.0), 0.35, 0.10),
                "lipo":  make_mat("M_LiPo",  (0.14, 0.38, 0.88, 1.0), 0.32, 0.15),
                "cord":  make_mat("M_Cord",  (0.10, 0.11, 0.14, 1.0), 0.48, 0.05),
            }

            Z_PEND = 37.65 * S
            Z_PIV_TOP = 111.40 * S
            Z_PIV_BOT = 31.60 * S

            p_frame = stl_d / ("Flinns_Lantern_XL_19in_LED_1_Main_Body_Frame_mm.stl" if is_xl else "Flinns_Lantern_LED_1_Main_Frame_mm.stl")
            p_door  = stl_d / ("Flinns_Lantern_XL_19in_LED_2_Rear_Magnetic_Cage_Door_mm.stl" if is_xl else "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl")
            p_shack = stl_d / ("Flinns_Lantern_XL_19in_LED_3A_Bottom_Shackle_Mount_mm.stl" if is_xl else "Flinns_Lantern_LED_3A_Bottom_Shackle_Mount_mm.stl")
            p_fin   = stl_d / ("Flinns_Lantern_XL_19in_LED_3B_Swinging_Finial_Pendant_mm.stl" if is_xl else "Flinns_Lantern_LED_3B_Swinging_Finial_Pendant_mm.stl")
            p_fd    = stl_d / ("Flinns_Lantern_XL_19in_LED_4_TightFit_Front_Diffuser_mm.stl" if is_xl else "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl")
            p_rd    = stl_d / ("Flinns_Lantern_XL_19in_LED_5_TightFit_Rear_Diffuser_mm.stl" if is_xl else "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl")
            p_sp    = stl_d / ("Flinns_Lantern_XL_19in_LED_6_Spiral_8Wrap_60LED_ESP32_Core_mm.stl" if is_xl else "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl")
            p_bail  = stl_d / ("Flinns_Lantern_XL_19in_LED_8_Rotating_Bail_Handle_mm.stl" if is_xl else "Flinns_Lantern_LED_7_Rotating_Bail_Handle_mm.stl")

            frame = import_stl(p_frame, "Frame")
            vf = np.empty(len(frame.data.vertices) * 3, dtype=np.float64)
            frame.data.vertices.foreach_get("co", vf)
            vf = vf.reshape(-1, 3)
            mp = (vf[:, 2] > 3.2 * S) & (vf[:, 2] < 4.6 * S) & (np.abs(vf[:, 0]) < 10.5 * S)
            vf[:, 0] -= 0.5 * float(vf[mp, 0].min() + vf[mp, 0].max())
            vf[:, 1] -= 0.5 * float(vf[mp, 1].min() + vf[mp, 1].max())
            vf[:, 2] += Z_PEND - float(vf[:, 2].min())
            frame.data.vertices.foreach_set("co", vf.ravel())
            frame.data.update()
            frame.data.materials.append(mats["iron"])

            door = import_stl(p_door, "Door")
            vd = np.empty(len(door.data.vertices) * 3, dtype=np.float64)
            door.data.vertices.foreach_get("co", vd)
            vd = vd.reshape(-1, 3)
            y_sp_d = -9.40 if is_xl else -6.50
            z_bt_d = 160.00 if is_xl else 110.40
            vd[:, 0] -= 0.5 * float(vd[:, 0].min() + vd[:, 0].max())
            vd[:, 1] += y_sp_d - float(vd[:, 1].max())
            vd[:, 2] += z_bt_d - float(vd[:, 2].min())
            door.data.vertices.foreach_set("co", vd.ravel())
            door.data.update()
            door.data.materials.append(mats["steel"])

            shack = import_stl(p_shack, "Shackle")
            shack.data.transform(mathutils.Euler((math.pi, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
            shack.data.update()
            vsh = np.empty(len(shack.data.vertices) * 3, dtype=np.float64)
            shack.data.vertices.foreach_get("co", vsh)
            vsh = vsh.reshape(-1, 3)
            vsh[:, 0] -= 0.5 * float(vsh[:, 0].min() + vsh[:, 0].max())
            h_ten = 6.80 if is_xl else 4.80
            vsh[:, 2] += (Z_PEND + h_ten) - float(vsh[:, 2].max())
            # Align Y via trunnion tips (`|X| > 2.5*S`) centered at Y=0!
            mt_y = np.abs(vsh[:, 0]) > 2.4 * S
            vsh[:, 1] -= 0.5 * float(vsh[mt_y, 1].min() + vsh[mt_y, 1].max())
            shack.data.vertices.foreach_set("co", vsh.ravel())
            shack.data.update()
            shack.data.materials.append(mats["steel"])

            fin = import_stl(p_fin, "Finial")
            fin.data.transform(mathutils.Euler((math.pi, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
            fin.data.update()
            vfn = np.empty(len(fin.data.vertices) * 3, dtype=np.float64)
            fin.data.vertices.foreach_get("co", vfn)
            vfn = vfn.reshape(-1, 3)
            vfn[:, 0] -= 0.5 * float(vfn[:, 0].min() + vfn[:, 0].max())
            vfn[:, 2] -= float(vfn[:, 2].min())
            vfn[:, 1] -= 0.5 * float(vfn[:, 1].min() + vfn[:, 1].max())
            fin.data.vertices.foreach_set("co", vfn.ravel())
            fin.data.update()
            fin.data.materials.append(mats["steel"])

            z_tf_bot = (51.32 - 0.45) * S
            fd = import_stl(p_fd, "FrontDiff")
            rd = import_stl(p_rd, "RearDiff")
            for do_i, is_f in ((fd, True), (rd, False)):
                vdi = np.empty(len(do_i.data.vertices) * 3, dtype=np.float64)
                do_i.data.vertices.foreach_get("co", vdi)
                vdi = vdi.reshape(-1, 3)
                vdi[:, 0] -= 0.5 * float(vdi[:, 0].min() + vdi[:, 0].max())
                rmx = 0.5 * float(vdi[:, 0].max() - vdi[:, 0].min())
                vdi[:, 1] += (rmx - float(vdi[:, 1].max())) if is_f else ((-rmx) - float(vdi[:, 1].min()))
                vdi[:, 2] += z_tf_bot - float(vdi[:, 2].min())
                do_i.data.vertices.foreach_set("co", vdi.ravel())
                do_i.data.update()
                do_i.data.materials.append(mats["glass"])

            sp = import_stl(p_sp, "Spiral")
            vsp = np.empty(len(sp.data.vertices) * 3, dtype=np.float64)
            sp.data.vertices.foreach_get("co", vsp)
            vsp = vsp.reshape(-1, 3)
            z_sp_b = 156.50 if is_xl else 108.00
            vsp[:, 0] -= 0.5 * float(vsp[:, 0].min() + vsp[:, 0].max())
            vsp[:, 1] -= 0.5 * float(vsp[:, 1].min() + vsp[:, 1].max())
            vsp[:, 2] += z_sp_b - float(vsp[:, 2].min())
            sp.data.vertices.foreach_set("co", vsp.ravel())
            sp.data.update()
            sp.data.materials.append(mats["core"])

            led_strip = build_helical_led_strip(
                "GlowingStrip",
                r_groove=(20.50 if is_xl else 13.80),
                z_start=(156.50 + 34.50) if is_xl else (108.00 + 26.50),
                pitch=(14.80 if is_xl else 15.20),
                n_turns=(8 if is_xl else 5),
                strip_w=9.4,
                open_rear_window=open_rear_strip,
            )
            led_strip.data.materials.append(mats["flame"])

            bail = import_stl(p_bail, "BailHandle")
            vb = np.empty(len(bail.data.vertices) * 3, dtype=np.float64)
            bail.data.vertices.foreach_get("co", vb)
            vb = vb.reshape(-1, 3)
            vb[:, 0] -= 0.5 * float(vb[:, 0].min() + vb[:, 0].max())
            vb[:, 1] -= 0.5 * float(vb[:, 1].min() + vb[:, 1].max())
            vb[:, 2] += (150.0 * S) - float(vb[:, 2].max())
            bail.data.vertices.foreach_set("co", vb.ravel())
            bail.data.update()
            bail.data.materials.append(mats["steel"])

            crown = None
            if is_xl:
                p_cr = stl_d / "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_Crown_mm.stl"
                crown = import_stl(p_cr, "Crown")
                vcr = np.empty(len(crown.data.vertices) * 3, dtype=np.float64)
                crown.data.vertices.foreach_get("co", vcr)
                vcr = vcr.reshape(-1, 3)
                vcr[:, 0] -= 0.5 * float(vcr[:, 0].min() + vcr[:, 0].max())
                # Align axisymmetric upper chimney dome (`top 18 mm`) on Y = 0 and top Z = `128.92 * S`!
                mdm = vcr[:, 2] > float(vcr[:, 2].max()) - 18.0
                vcr[:, 1] -= 0.5 * float(vcr[mdm, 1].min() + vcr[mdm, 1].max())
                vcr[:, 2] += (128.92 * S) - float(vcr[:, 2].max())
                crown.data.vertices.foreach_set("co", vcr.ravel())
                crown.data.update()
                crown.data.materials.append(mats["iron"])

            # Gold Full-Head 360° Forged Gothic Rivet Pins imported directly from actual pin STL!
            p_pins = stl_d / ("Flinns_Lantern_XL_19in_LED_9_Bail_Hinge_Pins_x2_mm.stl" if is_xl else "Flinns_Lantern_LED_8_Bail_Hinge_Pins_x2_mm.stl")
            pin_pair_tmp = import_stl(p_pins, "TmpPinPair")
            bm_p = bmesh.new()
            bm_p.from_mesh(pin_pair_tmp.data)
            rem_v = [v for v in bm_p.verts if v.co.x < 0.0]
            bmesh.ops.delete(bm_p, geom=rem_v, context="VERTS")
            xs_p = [v.co.x for v in bm_p.verts]
            cx_p = 0.5 * (min(xs_p) + max(xs_p))
            l_sh = (17.02 - 9.35) * S
            for v in bm_p.verts:
                v.co.x -= cx_p
                v.co.z -= l_sh  # Now Z=0 is the exact seating plane, +Z is crown, -Z is shaft!
            me_pin_r = bpy.data.meshes.new("RealGothicPin_R")
            bm_p.to_mesh(me_pin_r)
            me_pin_r.transform(mathutils.Matrix.Rotation(math.pi * 0.5, 4, "Y"))
            me_pin_r.update()
            me_pin_l = me_pin_r.copy()
            me_pin_l.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
            me_pin_l.update()
            bm_p.free()
            bpy.data.objects.remove(pin_pair_tmp, do_unlink=True)

            x_sp = 17.02 * S
            pin_r = bpy.data.objects.new("PinR_Head", me_pin_r)
            scene.collection.objects.link(pin_r)
            pin_r.data.materials.append(mats["gold"])
            pin_r.matrix_world = mathutils.Matrix.Translation((x_sp, 0.0, Z_PIV_TOP))
            pin_rs = make_cyl("PinR_Dummy", 0.1, 0.1, (x_sp, 0.0, Z_PIV_TOP))
            pin_rs.hide_render = True

            pin_l = bpy.data.objects.new("PinL_Head", me_pin_l)
            scene.collection.objects.link(pin_l)
            pin_l.data.materials.append(mats["gold"])
            pin_l.matrix_world = mathutils.Matrix.Translation((-x_sp, 0.0, Z_PIV_TOP))
            pin_ls = make_cyl("PinL_Dummy", 0.1, 0.1, (-x_sp, 0.0, Z_PIV_TOP))
            pin_ls.hide_render = True

            # Mock Electronics inside Spiral Core (`ESP32` + `1S LiPo` + `USB-C` Cord)
            z_pcb0 = (156.50 + 36.0) if is_xl else (108.00 + 26.0)
            esp_pcb = make_box("ESP32_PCB", -9.9, 9.9, -2.5, 1.5, z_pcb0, z_pcb0 + 31.6)
            esp_pcb.data.materials.append(mats["pcb"])
            usbc_plug = make_box("USBC_Metal", -4.5, 4.5, -3.2, 2.2, z_pcb0 - 6.5, z_pcb0 + 1.5)
            usbc_plug.data.materials.append(mats["mag"])
            btn_zero = make_box("Btn_Zero", -2.2, 2.2, -3.8, -2.4, z_pcb0 + 14.0, z_pcb0 + 18.4)
            btn_zero.data.materials.append(mats["gold"])

            z_bat0 = z_pcb0 + 36.0
            h_bat  = 48.0 if is_xl else 34.0
            w_bat  = 11.0 if is_xl else 8.2
            lipo = make_box("LiPo_1S", -w_bat, w_bat, -5.5, 4.5, z_bat0, z_bat0 + h_bat)
            lipo.data.materials.append(mats["lipo"])

            return {
                "mats": mats, "S": S, "Z_PEND": Z_PEND, "Z_PIV_TOP": Z_PIV_TOP, "Z_PIV_BOT": Z_PIV_BOT,
                "frame": frame, "door": door, "shack": shack, "fin": fin, "fd": fd, "rd": rd,
                "sp": sp, "led_strip": led_strip, "bail": bail, "crown": crown,
                "pin_r": pin_r, "pin_rs": pin_rs, "pin_l": pin_l, "pin_ls": pin_ls,
                "esp_pcb": esp_pcb, "usbc_plug": usbc_plug, "btn_zero": btn_zero, "lipo": lipo,
            }

        # ====================================================================
        # SCENE 1: Signature Left-to-Right Horizontal Glowing-Spiral Exploded View!
        # ====================================================================
        scene, cam = setup_studio(2400, 1800)
        k = load_assembled_kit(scene)
        for ho in (k["esp_pcb"], k["usbc_plug"], k["btn_zero"], k["lipo"]):
            ho.hide_render = True

        # Camera looks mainly along `-X` (`from (-D, -0.26*D, Z_mid)`) so `+Y` (Front) is LEFT and `-Y` (Rear) is RIGHT!
        #Wait: check cross product! From `X < 0` looking toward `+X` (`(0,0,Z)`):
        #  Forward = `+X`, Up = `+Z` -> Right = `Forward × Up = (+X) × (+Z) = -Y`!!
        #  YES!! `+Y` (Front Frame & Front Diffuser) is on the LEFT of screen, and `-Y` (Rear Diffuser & Rear Door) is on the RIGHT of screen —
        #  IDENTICAL TO THE USER'S FAVORITE SCREENSHOT (`10_Flinns_Lantern_Verify_Exploded_6Part_Kit.png`), NOW WITH ALL ARTICULATED PIECES!
        y_frame  =  +90.0 * S
        y_fdiff  =  +32.0 * S
        y_core   =  -18.0 * S
        y_rdiff  =  -68.0 * S
        y_door   = -114.0 * S

        k["frame"].location = (0.0, y_frame, 0.0)
        if k["crown"]:
            k["crown"].location = (0.0, y_frame, 18.0 * S)
            z_bail_lift = 33.0 * S
            z_pin_lift  =  0.0 * S   # V2: Double-shear hinge lugs are monolithic on `frame`!
        else:
            z_bail_lift = 20.0 * S
            z_pin_lift  =  0.0 * S

        k["bail"].location = (0.0, y_frame, z_bail_lift)
        k["pin_r"].location = (17.02 * S + 15.0 * S, y_frame, k["Z_PIV_TOP"] + z_pin_lift)
        k["pin_l"].location = (-(17.02 * S + 15.0 * S), y_frame, k["Z_PIV_TOP"] + z_pin_lift)

        k["fd"].location = (0.0, y_fdiff - 6.0 * S, 0.0)
        k["sp"].location = (0.0, y_core, 0.0)
        k["led_strip"].location = (0.0, y_core, 0.0)
        k["rd"].location = (0.0, y_rdiff + 6.0 * S, 0.0)
        k["door"].location = (0.0, y_door + 10.0 * S, 0.0)

        k["shack"].location = (0.0, y_frame, -9.5 * S)
        k["fin"].location   = (0.0, y_frame, -20.5 * S)

        cam.data.lens = 60
        cam.location = mathutils.Vector((-575.0 * S, -65.0 * S, 86.0 * S))
        cam.rotation_euler = (mathutils.Vector((0.0, 24.0 * S, 90.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw1 = raw_d / "raw_1_exploded.png"
        scene.render.filepath = str(p_raw1)
        bpy.ops.render.render(write_still=True)

        anchors_1 = {
            "bail":    (0.0, y_frame + 6.0 * S, 145.0 * S + z_bail_lift),
            "pin":     (-(17.5 * S + 15.0 * S), y_frame, k["Z_PIV_TOP"] + z_pin_lift),
            "frame":   (0.0, y_frame + 13.0 * S, 76.0 * S),
            "shackle": (0.0, y_frame + 6.0 * S, 31.6 * S - 9.5 * S),
            "finial":  (0.0, y_frame + 4.0 * S, 12.0 * S - 20.5 * S),
            "fdiff":   (0.0, y_fdiff + 4.0 * S, 86.0 * S),
            "core":    (0.0, y_core, 80.0 * S),
            "rdiff":   (0.0, y_rdiff - 4.0 * S, 72.0 * S),
            "door":    (0.0, y_door - 2.0 * S, 80.0 * S),
        }
        if k["crown"]:
            anchors_1["crown"] = (0.0, y_frame + 6.0 * S, 121.0 * S + 18.0 * S)
        out_manifest["s1_exploded"] = {"raw": str(p_raw1), "pts": project_pts(scene, cam, anchors_1)}

        # ====================================================================
        # SCENE 2: X-Ray Longitudinal Cutaway (`ESP32` + `LiPo` + `Air Gap` + `USB-C`)!
        # ====================================================================
        scene, cam = setup_studio(2400, 1800)
        k = load_assembled_kit(scene)

        # Add braided USB-C cable routing out from `usbc_plug` through `rd` notch & `door` tunnel!
        z_tun = (160.00 + 2.2) if is_xl else (110.40 + 1.8)
        cord1 = make_cyl("Cord_Vert", 2.1, 14.0 * S, (0.0, -1.5, z_tun + 5.0 * S), (0.35, 0.0, 0.0), segs=24)
        cord2 = make_cyl("Cord_Out",  2.1, 28.0 * S, (0.0, -16.0 * S, z_tun), (math.pi * 0.5, 0.0, 0.0), segs=24)
        cord1.data.materials.append(k["mats"]["cord"])
        cord2.data.materials.append(k["mats"]["cord"])

        # Slice `X < 0` on outer cage, crown, door, diffusers & spiral (leaving ESP32, LiPo & Cord intact inside!)
        cut_list = [k["frame"], k["door"], k["fd"], k["rd"], k["sp"], k["led_strip"]] + ([k["crown"]] if k["crown"] else [])
        for co in cut_list:
            bm_c = bmesh.new()
            bm_c.from_mesh(co.data)
            res_c = bmesh.ops.bisect_plane(
                bm_c,
                geom=bm_c.verts[:] + bm_c.edges[:] + bm_c.faces[:],
                plane_co=(0.0, 0.0, 0.0),
                plane_no=(-1.0, 0.0, 0.0),
                clear_outer=True,
                clear_inner=False,
            )
            cut_ed = [g for g in res_c["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
            if cut_ed and co not in (k["sp"], k["led_strip"]):
                try:
                    bmesh.ops.triangle_fill(bm_c, use_beauty=True, use_dissolve=False, edges=cut_ed)
                except Exception:
                    pass
            bm_c.to_mesh(co.data)
            co.data.update()
            bm_c.free()

        cam.data.lens = 68
        cam.location = mathutils.Vector((-245.0 * S, -24.0 * S, 84.0 * S))
        cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 88.5 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw2 = raw_d / "raw_2_xray.png"
        scene.render.filepath = str(p_raw2)
        bpy.ops.render.render(write_still=True)

        z_pcb_mid = (156.50 + 52.0) if is_xl else (108.00 + 42.0)
        z_bat_mid = (156.50 + 108.0) if is_xl else (108.00 + 78.0)
        anchors_2 = {
            "lipo":     (0.0,  0.0, z_bat_mid),
            "esp32":    (0.0,  0.0, z_pcb_mid),
            "airgap":   (0.0, +10.2 * S, 84.0 * S),
            "diffuser": (0.0, +13.6 * S, 92.0 * S),
            "helix":    (0.0, -6.3 * S, 87.0 * S),
            "usbc":     (0.0, -10.5 * S, z_tun),
        }
        out_manifest["s2_xray"] = {"raw": str(p_raw2), "pts": project_pts(scene, cam, anchors_2)}

        # ====================================================================
        # SCENE 3: Articulated Action Pose (+52° Handle Swing & -38° Finial Swing)
        #          + Two Macro Close-Up Renders (Top Rivet Clevis & Bottom Snap Trunnion)!
        # ====================================================================
        scene, cam = setup_studio(2400, 1800)
        k = load_assembled_kit(scene)
        for ho in (k["esp_pcb"], k["usbc_plug"], k["btn_zero"], k["lipo"]):
            ho.hide_render = True

        def rot_x_piv(obj_r, z_p: float, deg: float):
            obj_r.matrix_world = mathutils.Matrix.Translation((0, 0, z_p)) @ mathutils.Matrix.Rotation(math.radians(deg), 4, "X") @ mathutils.Matrix.Translation((0, 0, -z_p))

        rot_x_piv(k["bail"], k["Z_PIV_TOP"], +50.0)
        rot_x_piv(k["fin"],  k["Z_PIV_BOT"], -36.0)

        cam.data.lens = 58
        cam.location = mathutils.Vector((-375.0 * S, -265.0 * S, 80.0 * S))
        cam.rotation_euler = (mathutils.Vector((22.0 * S, -32.0 * S, 82.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw3 = raw_d / "raw_3_action.png"
        scene.render.filepath = str(p_raw3)
        bpy.ops.render.render(write_still=True)
        bail_tip_w = k["bail"].matrix_world @ mathutils.Vector((0.0, 0.0, 146.5 * S))
        fin_blade_w = k["fin"].matrix_world @ mathutils.Vector((-5.0 * S, 0.0, 16.0 * S))
        anchors_3 = {
            "top_piv":  (-(17.5 * S), 0.0, k["Z_PIV_TOP"]),
            "bail_arc": (float(bail_tip_w.x), float(bail_tip_w.y), float(bail_tip_w.z)),
            "bot_piv":  (-(2.5 * S), 0.0, k["Z_PIV_BOT"]),
            "fin_arc":  (float(fin_blade_w.x), float(fin_blade_w.y), float(fin_blade_w.z)),
        }
        out_manifest["s3_action"] = {"raw": str(p_raw3), "pts": project_pts(scene, cam, anchors_3)}

        # Macro Inset 3A: Top Double-Shear Rivet Pin Clevis (with left gold rivet pin pulled halfway out `-X`!)
        scene.render.resolution_x = 900
        scene.render.resolution_y = 640
        k["pin_l"].location = (-(17.02 * S + 10.0 * S), 0.0, k["Z_PIV_TOP"])
        cam.data.lens = 75
        cam.location = mathutils.Vector((-72.0 * S, -58.0 * S, k["Z_PIV_TOP"] + 14.0 * S))
        cam.rotation_euler = (mathutils.Vector((-14.0 * S, 0.0, k["Z_PIV_TOP"] + 2.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        p_raw3a = raw_d / "raw_3a_top_clevis_macro.png"
        scene.render.filepath = str(p_raw3a)
        bpy.ops.render.render(write_still=True)

        # Macro Inset 3B: Bottom Thumb-Snap Wishbone Trunnion (finial slightly lifted off trunnion!)
        k["fin"].matrix_world = mathutils.Matrix.Translation((0.0, 0.0, -9.5 * S))
        cam.location = mathutils.Vector((-62.0 * S, -56.0 * S, k["Z_PIV_BOT"] - 2.0 * S))
        cam.rotation_euler = (mathutils.Vector((0.0, 0.0, k["Z_PIV_BOT"] - 4.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        p_raw3b = raw_d / "raw_3b_bot_trunnion_macro.png"
        scene.render.filepath = str(p_raw3b)
        bpy.ops.render.render(write_still=True)
        out_manifest["s3_action"]["macro_top"] = str(p_raw3a)
        out_manifest["s3_action"]["macro_bot"] = str(p_raw3b)

        # ====================================================================
        # SCENE 4: 1-Second Magnetic Rear Access & Mode-Button Close-Up!
        # ====================================================================
        scene, cam = setup_studio(2400, 1800)
        k = load_assembled_kit(scene, open_rear_strip=True)

        k["door"].location = (44.0 * S, -34.0 * S, 0.0)
        k["door"].rotation_euler = (0.0, 0.0, math.radians(-24.0))
        k["rd"].location = (-48.0 * S, -26.0 * S, 0.0)

        y_sp_d = -9.40 if is_xl else -6.50
        m_coords = ([(-15.2, 164.6), (15.2, 164.6), (-15.6, 332.6), (15.6, 332.6)] if is_xl
                    else [(-9.3, 113.6), (9.3, 113.6), (-9.5, 229.6), (9.5, 229.6)])
        for mi, (mx, mz) in enumerate(m_coords):
            mdisc = make_cyl(f"MagDisc_{mi}", 3.0, 2.2, (mx, y_sp_d + 0.4, mz), (math.pi * 0.5, 0.0, 0.0), segs=32)
            mdisc.data.materials.append(k["mats"]["mag"])

        cam.data.lens = 60
        cam.location = mathutils.Vector((-145.0 * S, -255.0 * S, 92.0 * S))
        cam.rotation_euler = (mathutils.Vector((0.0, -8.0 * S, 89.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw4 = raw_d / "raw_4_magnetic_access.png"
        scene.render.filepath = str(p_raw4)
        bpy.ops.render.render(write_still=True)

        z_btn = ((156.50 + 36.0) if is_xl else (108.00 + 26.0)) + 16.2
        z_tun = (160.00 + 2.0) if is_xl else (110.40 + 1.8)
        anchors_4 = {
            "mag_top": (m_coords[2][0], y_sp_d, m_coords[2][1]),
            "mag_bot": (m_coords[0][0], y_sp_d, m_coords[0][1]),
            "btn0":    (0.0, -3.5, z_btn),
            "lipo":    (0.0, -2.0, z_btn + 34.0),
            "door":    (44.0 * S, -42.0 * S, 78.0 * S),
            "rdiff":   (-56.0 * S, -28.0 * S, 84.0 * S),
            "usbc":    (0.0, y_sp_d - 2.0, z_tun),
        }
        out_manifest["s4_access"] = {"raw": str(p_raw4), "pts": project_pts(scene, cam, anchors_4)}

        # ====================================================================
        # SCENE 5: 2-Plate Bambu `256×256 mm` Textured PEI Build Plate Layout!
        # ====================================================================
        scene, cam = setup_studio(2400, 1800)
        m_pei  = make_mat("M_PEI",  (0.11, 0.12, 0.15, 1.0), 0.58, 0.25)
        m_grid = make_mat("M_Grid", (0.22, 0.25, 0.30, 1.0), 0.45, 0.15)
        m_iron = make_mat("M_PIron",(0.38, 0.44, 0.54, 1.0), 0.34, 0.30)
        m_glas = make_mat("M_PGlas",(0.58, 0.88, 1.00, 1.0), 0.20, 0.0, (0.10, 0.55, 1.00, 1.0), 0.35)
        m_gold = make_mat("M_PGold",(0.88, 0.68, 0.30, 1.0), 0.25, 0.55)

        def make_bambu_plate(name: str, cx: float, cy: float):
            pl = make_box(name, cx - 128.0, cx + 128.0, cy - 128.0, cy + 128.0, -2.2, 0.0)
            pl.data.materials.append(m_pei)
            # Crisp 64mm grid lines on top of plate
            for g in (-64.0, 0.0, 64.0):
                gx = make_box(f"{name}_gx_{g}", cx + g - 0.45, cx + g + 0.45, cy - 126.0, cy + 126.0, -0.05, 0.12)
                gy = make_box(f"{name}_gy_{g}", cx - 126.0, cx + 126.0, cy + g - 0.45, cy + g + 0.45, -0.05, 0.12)
                gx.data.materials.append(m_grid)
                gy.data.materials.append(m_grid)
            tab = make_box(f"{name}_tab", cx - 36.0, cx + 36.0, cy - 136.0, cy - 127.5, -2.2, 0.0)
            tab.data.materials.append(m_grid)

        def place_bed_stl(p: Path, name: str, x: float, y: float, mat, rot_z_deg: float = 0.0):
            o = import_stl(p, name)
            if abs(rot_z_deg) > 1e-4:
                o.data.transform(mathutils.Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ").to_matrix().to_4x4())
                o.data.update()
            vv = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
            o.data.vertices.foreach_get("co", vv)
            vv = vv.reshape(-1, 3)
            vv[:, 0] += x - 0.5 * float(vv[:, 0].min() + vv[:, 0].max())
            vv[:, 1] += y - 0.5 * float(vv[:, 1].min() + vv[:, 1].max())
            vv[:, 2] -= float(vv[:, 2].min())
            o.data.vertices.foreach_set("co", vv.ravel())
            o.data.update()
            o.data.materials.append(mat)
            return o

        if not is_xl:
            # Regular 13.1": 2 Plates (`Plate 01` Opaque at X=-155, `Plate 02` Translucent at X=+155)
            make_bambu_plate("Plate01", -152.0, 0.0)
            make_bambu_plate("Plate02", +152.0, 0.0)

            place_bed_stl(stl_d / "Flinns_Lantern_LED_1_Main_Frame_mm.stl", "B_Frame", -185.0, +42.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl", "B_Door", -82.0, +56.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl", "B_Spiral", -78.0, -18.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_7_Rotating_Bail_Handle_mm.stl", "B_Bail", -208.0, -48.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_3B_Swinging_Finial_Pendant_mm.stl", "B_Fin", -124.0, -86.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_3A_Bottom_Shackle_Mount_mm.stl", "B_Shack", -64.0, -86.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_8_Bail_Hinge_Pins_x2_mm.stl", "B_Pins", -204.0, -98.0, m_gold)

            place_bed_stl(stl_d / "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl", "B_FD", +112.0, 0.0, m_glas)
            place_bed_stl(stl_d / "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl", "B_RD", +192.0, 0.0, m_glas)

            cam.data.lens = 50
            cam.location = mathutils.Vector((0.0, -735.0, 505.0))
            cam.rotation_euler = (mathutils.Vector((0.0, 12.0, 82.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            anchors_5 = {
                "p1": (-152.0, -124.0, 0.0),
                "p2": (+152.0, -124.0, 0.0),
                "fin_flat": (-78.0, -18.0, 108.0),
                "diff_up":  (+152.0, 0.0, 95.0),
            }
        else:
            # XL 19.0": 3 Standard 256×256mm Bambu Plates (`Plate 01` Main Body + Door, `Plate 02` Hardware/Core/Bail, `Plate 03` Translucent Diffusers)!
            make_bambu_plate("Plate01", -285.0, 0.0)
            make_bambu_plate("Plate02",    0.0, 0.0)
            make_bambu_plate("Plate03", +285.0, 0.0)

            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_1_Main_Body_Frame_mm.stl", "B_FrameXL", -285.0, +48.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_2_Rear_Magnetic_Cage_Door_mm.stl", "B_DoorXL", -285.0, -84.0, m_iron)

            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_Crown_mm.stl", "B_CrownXL", -52.0, +68.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_6_Spiral_8Wrap_60LED_ESP32_Core_mm.stl", "B_SpiralXL", +58.0, +64.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_8_Rotating_Bail_Handle_mm.stl", "B_BailXL", -54.0, -28.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_3B_Swinging_Finial_Pendant_mm.stl", "B_FinXL", +74.0, -64.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_3A_Bottom_Shackle_Mount_mm.stl", "B_ShackXL", -98.0, -94.0, m_iron)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_9_Bail_Hinge_Pins_x2_mm.stl", "B_PinsXL", -10.0, -96.0, m_gold)

            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_4_TightFit_Front_Diffuser_mm.stl", "B_FDXL", +235.0, 0.0, m_glas)
            place_bed_stl(stl_d / "Flinns_Lantern_XL_19in_LED_5_TightFit_Rear_Diffuser_mm.stl", "B_RDXL", +335.0, 0.0, m_glas)

            cam.data.lens = 48
            cam.location = mathutils.Vector((0.0, -1010.0, 665.0))
            cam.rotation_euler = (mathutils.Vector((0.0, 18.0, 108.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            anchors_5 = {
                "p1": (-285.0, -124.0, 0.0),
                "p2": (   0.0, -124.0, 0.0),
                "p3": (+285.0, -124.0, 0.0),
                "diff_up": (+285.0, 0.0, 130.0),
            }

        p_raw5 = raw_d / "raw_5_plates.png"
        scene.render.filepath = str(p_raw5)
        bpy.ops.render.render(write_still=True)
        out_manifest["s5_plates"] = {"raw": str(p_raw5), "pts": project_pts(scene, cam, anchors_5)}

    # ========================================================================
    # MODE 3: Shared Prop Family Lineup (`13.1"` vs `19.0"` vs `Wall Sconce`)
    #         + Dedicated Concealed Wall Hook Exploded/Cutaway Story Scene!
    # ========================================================================
    elif mode == "family_and_hook":
        reg_d  = Path(cfg["reg_stl_dir"])
        xl_d   = Path(cfg["xl_stl_dir"])
        hook_d = Path(cfg["hook_stl_dir"])
        raw_d  = Path(cfg["raw_out_dir"])
        raw_d.mkdir(parents=True, exist_ok=True)

        # --- Scene F1: MW_60 Family Scale Lineup (`13.1"` vs `19.0"` XL vs Lantern Hanging on Wall Hook!) ---
        scene, cam = setup_studio(2400, 1800)
        m_iron  = make_mat("F_Iron",  (0.32, 0.38, 0.48, 1.0), 0.34, 0.35)
        m_xl    = make_mat("F_XL",    (0.40, 0.48, 0.62, 1.0), 0.30, 0.38)
        m_hook  = make_mat("F_Hook",  (0.50, 0.57, 0.70, 1.0), 0.32, 0.40)
        m_cleat = make_mat("F_Cleat", (0.88, 0.68, 0.30, 1.0), 0.26, 0.50)
        m_glass = make_mat("F_Glass", (0.55, 0.88, 1.00, 1.0), 0.18, 0.0, (0.12, 0.68, 1.00, 1.0), 0.85)

        def build_clean_lantern_group(stl_folder: Path, is_xl_l: bool, tag: str, dx: float, dz: float, mat_body):
            S_l = (482.60 / 150.0) if is_xl_l else (333.00 / 150.0)
            zp = 37.65 * S_l
            ztf = (51.32 - 0.45) * S_l

            f_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_1_Main_Body_Frame_mm.stl" if is_xl_l else "Flinns_Lantern_LED_1_Main_Frame_mm.stl")
            d_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_2_Rear_Magnetic_Cage_Door_mm.stl" if is_xl_l else "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl")
            s_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_3A_Bottom_Shackle_Mount_mm.stl" if is_xl_l else "Flinns_Lantern_LED_3A_Bottom_Shackle_Mount_mm.stl")
            n_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_3B_Swinging_Finial_Pendant_mm.stl" if is_xl_l else "Flinns_Lantern_LED_3B_Swinging_Finial_Pendant_mm.stl")
            g1_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_4_TightFit_Front_Diffuser_mm.stl" if is_xl_l else "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl")
            g2_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_5_TightFit_Rear_Diffuser_mm.stl" if is_xl_l else "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl")
            b_p = stl_folder / ("Flinns_Lantern_XL_19in_LED_8_Rotating_Bail_Handle_mm.stl" if is_xl_l else "Flinns_Lantern_LED_7_Rotating_Bail_Handle_mm.stl")

            fr = import_stl(f_p, f"{tag}_Fr")
            vf = np.empty(len(fr.data.vertices) * 3, dtype=np.float64)
            fr.data.vertices.foreach_get("co", vf)
            vf = vf.reshape(-1, 3)
            mp = (vf[:, 2] > 3.2 * S_l) & (vf[:, 2] < 4.6 * S_l) & (np.abs(vf[:, 0]) < 10.5 * S_l)
            vf[:, 0] += dx - 0.5 * float(vf[mp, 0].min() + vf[mp, 0].max())
            vf[:, 1] -= 0.5 * float(vf[mp, 1].min() + vf[mp, 1].max())
            vf[:, 2] += dz + zp - float(vf[:, 2].min())
            fr.data.vertices.foreach_set("co", vf.ravel())
            fr.data.update()
            fr.data.materials.append(mat_body)

            dr = import_stl(d_p, f"{tag}_Dr")
            vdr = np.empty(len(dr.data.vertices) * 3, dtype=np.float64)
            dr.data.vertices.foreach_get("co", vdr)
            vdr = vdr.reshape(-1, 3)
            vdr[:, 0] += dx - 0.5 * float(vdr[:, 0].min() + vdr[:, 0].max())
            vdr[:, 1] += (-9.40 if is_xl_l else -6.50) - float(vdr[:, 1].max())
            vdr[:, 2] += dz + (160.0 if is_xl_l else 110.4) - float(vdr[:, 2].min())
            dr.data.vertices.foreach_set("co", vdr.ravel())
            dr.data.update()
            dr.data.materials.append(mat_body)

            sh = import_stl(s_p, f"{tag}_Sh")
            sh.data.transform(mathutils.Euler((math.pi, 0, 0), "XYZ").to_matrix().to_4x4())
            sh.data.update()
            vsh = np.empty(len(sh.data.vertices) * 3, dtype=np.float64)
            sh.data.vertices.foreach_get("co", vsh)
            vsh = vsh.reshape(-1, 3)
            vsh[:, 0] += dx - 0.5 * float(vsh[:, 0].min() + vsh[:, 0].max())
            mty = np.abs(vsh[:, 0] - dx) > 2.2 * S_l
            vsh[:, 1] -= 0.5 * float(vsh[mty, 1].min() + vsh[mty, 1].max())
            vsh[:, 2] += dz + zp + (7.30 if is_xl_l else 5.12) - float(vsh[:, 2].max())
            sh.data.vertices.foreach_set("co", vsh.ravel())
            sh.data.update()
            sh.data.materials.append(mat_body)

            fn = import_stl(n_p, f"{tag}_Fn")
            fn.data.transform(mathutils.Euler((math.pi, 0, 0), "XYZ").to_matrix().to_4x4())
            fn.data.update()
            vfn = np.empty(len(fn.data.vertices) * 3, dtype=np.float64)
            fn.data.vertices.foreach_get("co", vfn)
            vfn = vfn.reshape(-1, 3)
            vfn[:, 0] += dx - 0.5 * float(vfn[:, 0].min() + vfn[:, 0].max())
            vfn[:, 1] -= 0.5 * float(vfn[:, 1].min() + vfn[:, 1].max())
            vfn[:, 2] += dz - float(vfn[:, 2].min())
            fn.data.vertices.foreach_set("co", vfn.ravel())
            fn.data.update()
            fn.data.materials.append(mat_body)

            for gp, is_f, gsuf in ((g1_p, True, "GF"), (g2_p, False, "GR")):
                go = import_stl(gp, f"{tag}_{gsuf}")
                vg = np.empty(len(go.data.vertices) * 3, dtype=np.float64)
                go.data.vertices.foreach_get("co", vg)
                vg = vg.reshape(-1, 3)
                vg[:, 0] += dx - 0.5 * float(vg[:, 0].min() + vg[:, 0].max())
                rmx = 0.5 * float(vg[:, 0].max() - vg[:, 0].min())
                vg[:, 1] += (rmx - float(vg[:, 1].max())) if is_f else ((-rmx) - float(vg[:, 1].min()))
                vg[:, 2] += dz + ztf - float(vg[:, 2].min())
                go.data.vertices.foreach_set("co", vg.ravel())
                go.data.update()
                go.data.materials.append(m_glass)

            bl = import_stl(b_p, f"{tag}_Bl")
            vb = np.empty(len(bl.data.vertices) * 3, dtype=np.float64)
            bl.data.vertices.foreach_get("co", vb)
            vb = vb.reshape(-1, 3)
            vb[:, 0] += dx - 0.5 * float(vb[:, 0].min() + vb[:, 0].max())
            vb[:, 1] -= 0.5 * float(vb[:, 1].min() + vb[:, 1].max())
            vb[:, 2] += dz + (150.0 * S_l) - float(vb[:, 2].max())
            bl.data.vertices.foreach_set("co", vb.ravel())
            bl.data.update()
            bl.data.materials.append(mat_body)

            if is_xl_l:
                cr = import_stl(stl_folder / "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_Crown_mm.stl", f"{tag}_Cr")
                vc = np.empty(len(cr.data.vertices) * 3, dtype=np.float64)
                cr.data.vertices.foreach_get("co", vc)
                vc = vc.reshape(-1, 3)
                vc[:, 0] += dx - 0.5 * float(vc[:, 0].min() + vc[:, 0].max())
                mdm = vc[:, 2] > float(vc[:, 2].max()) - 18.0
                vc[:, 1] -= 0.5 * float(vc[mdm, 1].min() + vc[mdm, 1].max())
                vc[:, 2] += dz + (128.92 * S_l) - float(vc[:, 2].max())
                cr.data.vertices.foreach_set("co", vc.ravel())
                cr.data.update()
                cr.data.materials.append(mat_body)

            for sx in (-1.0, 1.0):
                pr = make_cyl(f"{tag}_Pin_{sx}", 2.15 * S_l, 1.3 * S_l, (dx + sx * 17.5 * S_l, 0.0, dz + 111.4 * S_l), (0, math.pi * 0.5, 0), segs=8)
                pr.data.materials.append(m_cleat)

        # 1. Left (`X = -325`): Complete Regular 13.1" (333 mm)
        build_clean_lantern_group(reg_d, False, "RegStand", -325.0, 0.0, m_iron)
        # 2. Center (`X = -45`): Complete Grand XL 19.0" (482.6 mm)
        build_clean_lantern_group(xl_d, True, "XLStand", -45.0, 0.0, m_xl)

        # 3. Right (`X_wall = +375`, arm extending LEFT `-X` to `+164`): Upright Wall Sconce + Hanging Regular Lantern + Gold Cleat!
        mat_upright_left = mathutils.Matrix.Rotation(math.pi * 0.5, 4, "Z") @ mathutils.Matrix.Rotation(-math.pi * 0.5, 4, "X")
        sconce = import_stl(hook_d / "Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.stl", "Sconce")
        sconce.data.transform(mat_upright_left)
        sconce.data.update()
        vs = np.empty(len(sconce.data.vertices) * 3, dtype=np.float64)
        sconce.data.vertices.foreach_get("co", vs)
        vs = vs.reshape(-1, 3)
        x_wall_f = 375.0
        z_sconce_bot = 232.0   # Top of sconce at `232 + 246 = 478 mm` (matches XL height!)
        vs[:, 0] += x_wall_f - float(vs[:, 0].max())
        vs[:, 1] -= 0.5 * float(vs[:, 1].min() + vs[:, 1].max())
        vs[:, 2] += z_sconce_bot - float(vs[:, 2].min())
        sconce.data.vertices.foreach_set("co", vs.ravel())
        sconce.data.update()
        sconce.data.materials.append(m_hook)

        # J-hook saddle is `187.5 mm` out from wall (`X = 375 - 187.5 = 187.5`) at `Z = z_sconce_bot + 145.0 = 377.0 mm`!
        # Regular lantern inner bail arch is at `Z_local = 322.4 mm` -> `dz_hang = 377.0 - 322.4 = 54.6 mm`!
        build_clean_lantern_group(reg_d, False, "RegHang", 187.5, 54.6, m_iron)

        cleat = import_stl(hook_d / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl", "Cleat")
        cleat.data.transform(mat_upright_left)
        cleat.data.update()
        vcl = np.empty(len(cleat.data.vertices) * 3, dtype=np.float64)
        cleat.data.vertices.foreach_get("co", vcl)
        vcl = vcl.reshape(-1, 3)
        vcl[:, 0] += (x_wall_f + 36.0) - float(vcl[:, 0].max())
        vcl[:, 1] -= 0.5 * float(vcl[:, 1].min() + vcl[:, 1].max())
        vcl[:, 2] += (z_sconce_bot + 123.0) - float(vcl[:, 2].min())
        cleat.data.vertices.foreach_set("co", vcl.ravel())
        cleat.data.update()
        cleat.data.materials.append(m_cleat)

        cam.data.lens = 56
        cam.location = mathutils.Vector((30.0, -1290.0, 265.0))
        cam.rotation_euler = (mathutils.Vector((30.0, 0.0, 282.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw_fam = raw_d / "raw_6_family.png"
        scene.render.filepath = str(p_raw_fam)
        bpy.ops.render.render(write_still=True)

        anchors_fam = {
            "reg_top": (-325.0, 0.0, 333.0),
            "xl_top":  ( -45.0, 0.0, 482.6),
            "hook":    (+270.0, 0.0, z_sconce_bot + 166.0),
            "cleat":   (x_wall_f + 34.0, 0.0, z_sconce_bot + 150.0),
        }
        out_manifest["s6_family"] = {"raw": str(p_raw_fam), "pts": project_pts(scene, cam, anchors_fam)}

        # --- Scene H1: Dedicated Wall Hook Concealed Slide-Down Dovetail Story Render! ---
        scene, cam = setup_studio(2400, 1800)
        mh_sconce = make_mat("MH_Sconce", (0.42, 0.49, 0.62, 1.0), 0.30, 0.38)
        mh_cleat  = make_mat("MH_Cleat",  (0.88, 0.68, 0.30, 1.0), 0.26, 0.50)

        # Left side (`X = -155`): Rear 3/4 upright view (`Rx(-pi/2)` then `Rz(-138 deg)`) showing Laser-Flat Backplane + Blind Socket + Floating Gold Cleat!
        mat_rear34 = mathutils.Matrix.Rotation(math.radians(-138.0), 4, "Z") @ mathutils.Matrix.Rotation(-math.pi * 0.5, 4, "X")
        sc_l = import_stl(hook_d / "Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.stl", "Hook_Rear34")
        sc_l.data.transform(mat_rear34)
        sc_l.data.update()
        v1 = np.empty(len(sc_l.data.vertices) * 3, dtype=np.float64)
        sc_l.data.vertices.foreach_get("co", v1)
        v1 = v1.reshape(-1, 3)
        v1[:, 0] += -120.0 - 0.5 * float(v1[:, 0].min() + v1[:, 0].max())
        v1[:, 1] -= 0.5 * float(v1[:, 1].min() + v1[:, 1].max())
        v1[:, 2] -= float(v1[:, 2].min())
        sc_l.data.vertices.foreach_set("co", v1.ravel())
        sc_l.data.update()
        sc_l.data.materials.append(mh_sconce)

        cl_l = import_stl(hook_d / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl", "Cleat_Rear34")
        cl_l.data.transform(mat_rear34)
        cl_l.data.update()
        vc1 = np.empty(len(cl_l.data.vertices) * 3, dtype=np.float64)
        cl_l.data.vertices.foreach_get("co", vc1)
        vc1 = vc1.reshape(-1, 3)
        vc1[:, 0] += -205.0 - 0.5 * float(vc1[:, 0].min() + vc1[:, 0].max())
        vc1[:, 1] += -56.0 - 0.5 * float(vc1[:, 1].min() + vc1[:, 1].max())
        vc1[:, 2] += 92.0 - float(vc1[:, 2].min())
        cl_l.data.vertices.foreach_set("co", vc1.ravel())
        cl_l.data.update()
        cl_l.data.materials.append(mh_cleat)

        # Right side (`X_wall = +35`, arm extending RIGHT `+X` to `+246`): Side-Profile Cross-Section with Gold Cleat Seated Inside the 45° Blind Dovetail!
        mat_side_right = mathutils.Matrix.Rotation(-math.pi * 0.5, 4, "Z") @ mathutils.Matrix.Rotation(-math.pi * 0.5, 4, "X")
        sc_r = import_stl(hook_d / "Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.stl", "Hook_Cut")
        sc_r.data.transform(mat_side_right)
        sc_r.data.update()
        v2 = np.empty(len(sc_r.data.vertices) * 3, dtype=np.float64)
        sc_r.data.vertices.foreach_get("co", v2)
        v2 = v2.reshape(-1, 3)
        v2[:, 1] -= 0.5 * float(v2[:, 1].min() + v2[:, 1].max())
        x_wall_r = 35.0
        v2[:, 0] += x_wall_r - float(v2[:, 0].min())
        v2[:, 2] -= float(v2[:, 2].min())
        sc_r.data.vertices.foreach_set("co", v2.ravel())
        sc_r.data.update()
        sc_r.data.materials.append(mh_sconce)

        bm_hc = bmesh.new()
        bm_hc.from_mesh(sc_r.data)
        res_hc = bmesh.ops.bisect_plane(bm_hc, geom=bm_hc.verts[:] + bm_hc.edges[:] + bm_hc.faces[:], plane_co=(0, 0, 0), plane_no=(0, -1, 0), clear_outer=True, clear_inner=False)
        ce_hc = [g for g in res_hc["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if ce_hc:
            try:
                bmesh.ops.triangle_fill(bm_hc, use_beauty=True, use_dissolve=False, edges=ce_hc)
            except Exception:
                pass
        bm_hc.to_mesh(sc_r.data)
        sc_r.data.update()
        bm_hc.free()

        cl_r = import_stl(hook_d / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl", "Cleat_Engaged")
        cl_r.data.transform(mat_side_right)
        cl_r.data.update()
        vc2 = np.empty(len(cl_r.data.vertices) * 3, dtype=np.float64)
        cl_r.data.vertices.foreach_get("co", vc2)
        vc2 = vc2.reshape(-1, 3)
        vc2[:, 1] -= 0.5 * float(vc2[:, 1].min() + vc2[:, 1].max())
        vc2[:, 0] += (x_wall_r - 0.15) - float(vc2[:, 0].min())
        vc2[:, 2] += 123.0 - float(vc2[:, 2].min())
        cl_r.data.vertices.foreach_set("co", vc2.ravel())
        cl_r.data.update()
        cl_r.data.materials.append(mh_cleat)

        cam.data.lens = 56
        cam.location = mathutils.Vector((15.0, -825.0, 140.0))
        cam.rotation_euler = (mathutils.Vector((15.0, 0.0, 148.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()

        p_raw_hk = raw_d / "raw_hook_cleat.png"
        scene.render.filepath = str(p_raw_hk)
        bpy.ops.render.render(write_still=True)
        anchors_hk = {
            "cleat_screw": (-205.0, -56.0, 120.0),
            "flat_back":   (-138.0, -30.0, 192.0),
            "socket":      (-145.0, -28.0,  96.0),
            "cut_dove":    (x_wall_r + 3.5, 0.0, 152.0),
            "hook_tip":    (x_wall_r + 188.0, 0.0, 146.0),
        }
        out_manifest["hook_cleat"] = {"raw": str(p_raw_hk), "pts": project_pts(scene, cam, anchors_hk)}

    Path(cfg["manifest_out"]).write_text(json.dumps(out_manifest, indent=2), encoding="utf-8")


# ============================================================================
# PART B: High-Converting MakerWorld `2400×1800` (4:3) Typography & Compositor
# ============================================================================
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


def load_din(size: int, weight: int = 700, width: int = 85):
    from PIL import ImageFont

    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def enhance_studio_bg(raw_path: Path, accent_rgb: tuple[int, int, int] = (24, 155, 235)) -> "Image.Image":
    import numpy as np
    from PIL import Image, ImageFilter

    im = Image.open(raw_path).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32).copy()

    # Detect background pixels (`r,g,b` very close to dark studio navy `[18..28]`) and add a rich radial spotlight!
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    bg_w = np.clip((31.0 - lum) / 9.0, 0.0, 1.0)

    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    spot = np.exp(-(xx * xx * 0.95 + (yy - 0.08) ** 2 * 1.35))
    top_scrim = np.clip((0.26 - np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]) / 0.20, 0.0, 1.0)

    bg_new = np.zeros_like(arr)
    bg_new[..., 0] = 11.0 + (accent_rgb[0] * 0.20) * spot
    bg_new[..., 1] = 14.0 + (accent_rgb[1] * 0.20) * spot
    bg_new[..., 2] = 21.0 + (accent_rgb[2] * 0.22) * spot
    bg_new *= (1.0 - 0.35 * top_scrim[..., None])

    # Add soft optical bloom around bright cyan/gold emissive highlights (`lum > 185` and `b - r > 35`)!
    glow_mask = np.clip((arr[..., 2] - arr[..., 0] - 25.0) / 80.0, 0.0, 1.0) * np.clip((lum - 120.0) / 90.0, 0.0, 1.0)
    if float(glow_mask.max()) > 0.05:
        glow_im = Image.fromarray(np.clip(glow_mask * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26))
        g_arr = (np.asarray(glow_im, dtype=np.float32) / 255.0)[..., None]
    else:
        g_arr = 0.0

    out = arr * (1.0 - bg_w[..., None]) + bg_new * bg_w[..., None]
    if isinstance(g_arr, np.ndarray):
        out[..., 0] += g_arr[..., 0] * 18.0
        out[..., 1] += g_arr[..., 0] * 95.0
        out[..., 2] += g_arr[..., 0] * 155.0

    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    return res.filter(ImageFilter.UnsharpMask(radius=1.1, percent=36, threshold=2))


def draw_story_slide(
    base_im: "Image.Image",
    badge: str,
    title: str,
    subtitle: str,
    callouts: list[dict],
    bottom_pills: list[str] | None = None,
    badge_color: tuple[int, int, int] = (20, 202, 118),
) -> "Image.Image":
    """
    Renders a clean `2400×1800` MakerWorld gallery infographic:
      - `callouts`: list of `{"target": (tx, ty), "box": (cx, cy), "title": str, "sub": str, "accent": "cyan"|"gold"|"emerald"}`
      - Draws ALL dogleg leader lines + bullseye dots on `line_layer` FIRST, then ALL pills on `pill_layer` SECOND!
    """
    from PIL import Image, ImageDraw, ImageFilter

    w, h = base_im.size
    canvas = base_im.convert("RGBA")

    # 1. Header Stack (Safe inside top 5.0%..21%)
    f_badge = load_din(36, 700, 86)
    title_sz = 92
    f_title = load_din(title_sz, 700, 84)
    while (f_title.getbbox(title)[2] - f_title.getbbox(title)[0]) > w * 0.88 and title_sz > 58:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(44, 650, 86)

    hdr_sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hdr_fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(hdr_sh)
    df = ImageDraw.Draw(hdr_fg)

    bb = f_badge.getbbox(badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_pad, py_pad = 28, 12
    pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
    px0, py0 = (w - pw) // 2, 54

    ds.rounded_rectangle([px0, py0 + 5, px0 + pw, py0 + ph + 5], radius=ph // 2, fill=(0, 0, 0, 160))
    df.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*badge_color, 255))
    df.text((px0 + px_pad - bb[0], py0 + py_pad - bb[1]), badge, font=f_badge, fill=(7, 20, 16, 255))

    tb = f_title.getbbox(title)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = py0 + ph + 18 - tb[1]
    ds.text((tx, ty + 6), title, font=f_title, fill=(0, 0, 0, 195))
    df.text((tx, ty), title, font=f_title, fill=(250, 252, 255, 255))

    sb = f_sub.getbbox(subtitle)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + 14 - sb[1]
    ds.text((sx, sy + 5), subtitle, font=f_sub, fill=(0, 0, 0, 180))
    df.text((sx, sy), subtitle, font=f_sub, fill=(232, 179, 86, 255))

    hdr_sh = hdr_sh.filter(ImageFilter.GaussianBlur(7))
    canvas = Image.alpha_composite(canvas, hdr_sh)
    canvas = Image.alpha_composite(canvas, hdr_fg)

    # 2. Callout Leader Lines (`line_layer`) + Dark-Glass Callout Pills (`pill_layer`)
    ACCENTS = {
        "cyan":    (56, 189, 248),
        "emerald": (20, 202, 118),
        "gold":    (234, 182, 76),
    }
    f_ct = load_din(33, 700, 86)
    f_cs = load_din(25, 500, 88)

    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_sh    = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dl = ImageDraw.Draw(line_layer)
    dps = ImageDraw.Draw(pill_sh)
    dp = ImageDraw.Draw(pill_layer)

    for c in callouts:
        tx_p, ty_p = float(c["target"][0]), float(c["target"][1])
        bx_c, by_c = float(c["box"][0]), float(c["box"][1])
        c_title = c["title"]
        c_sub = c.get("sub", "")
        acc = ACCENTS.get(c.get("accent", "cyan"), (56, 189, 248))

        bt = f_ct.getbbox(c_title)
        tw_c, th_c = bt[2] - bt[0], bt[3] - bt[1]
        if c_sub:
            bs = f_cs.getbbox(c_sub)
            sw_c, sh_c = bs[2] - bs[0], bs[3] - bs[1]
            box_w = max(tw_c, sw_c) + 46
            box_h = th_c + sh_c + 34
        else:
            box_w = tw_c + 46
            box_h = th_c + 26

        x0 = int(round(max(44, min(w - 44 - box_w, bx_c - box_w / 2.0))))
        y0 = int(round(max(295, min(h - 140 - box_h, by_c - box_h / 2.0))))
        x1, y1 = x0 + box_w, y0 + box_h

        # Choose clean dogleg anchor on nearest edge of pill box
        if abs(tx_p - (x0 + box_w / 2.0)) > abs(ty_p - (y0 + box_h / 2.0)) * 0.75:
            ax = x1 if tx_p > (x0 + x1) * 0.5 else x0
            ay = int(round(0.5 * (y0 + y1)))
            elbow = (int(round(ax + (tx_p - ax) * 0.48)), ay)
        else:
            ax = int(round(0.5 * (x0 + x1)))
            ay = y1 if ty_p > (y0 + y1) * 0.5 else y0
            elbow = (ax, int(round(ay + (ty_p - ay) * 0.48)))

        pts_ln = [(ax, ay), elbow, (int(round(tx_p)), int(round(ty_p)))]
        dl.line(pts_ln, fill=(0, 0, 0, 190), width=8)
        dl.line(pts_ln, fill=(*acc, 245), width=4)

        # Crisp bullseye target ring at `(tx_p, ty_p)`
        ix, iy = int(round(tx_p)), int(round(ty_p))
        dl.ellipse([ix - 12, iy - 12, ix + 12, iy + 12], fill=(10, 14, 22, 210), outline=(*acc, 255), width=4)
        dl.ellipse([ix - 5, iy - 5, ix + 5, iy + 5], fill=(255, 255, 255, 255))

        # Pill shadow + dark-glass card
        dps.rounded_rectangle([x0, y0 + 6, x1, y1 + 6], radius=16, fill=(0, 0, 0, 175))
        dp.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(13, 18, 28, 238), outline=(*acc, 235), width=3)
        # Left accent bar inside pill
        dp.rounded_rectangle([x0 + 10, y0 + 10, x0 + 16, y1 - 10], radius=3, fill=(*acc, 255))

        dp.text((x0 + 26 - bt[0], y0 + 12 - bt[1]), c_title, font=f_ct, fill=(248, 251, 255, 255))
        if c_sub:
            bs = f_cs.getbbox(c_sub)
            dp.text((x0 + 26 - bs[0], y0 + 12 + th_c + 8 - bs[1]), c_sub, font=f_cs, fill=(182, 198, 220, 255))

    # 3. Bottom Feature Spec Strip (`bottom_pills`)
    if bottom_pills:
        f_bp = load_din(30, 700, 86)
        b_boxes = [f_bp.getbbox(t) for t in bottom_pills]
        p_widths = [(b[2] - b[0]) + 48 for b in b_boxes]
        gap = 22
        tot_w = sum(p_widths) + gap * (len(p_widths) - 1)
        cur_x = (w - tot_w) // 2
        by0 = h - 98
        bh_p = 56
        for txt, bb_i, pw_i in zip(bottom_pills, b_boxes, p_widths):
            dps.rounded_rectangle([cur_x, by0 + 5, cur_x + pw_i, by0 + bh_p + 5], radius=bh_p // 2, fill=(0, 0, 0, 175))
            dp.rounded_rectangle([cur_x, by0, cur_x + pw_i, by0 + bh_p], radius=bh_p // 2, fill=(15, 21, 32, 238), outline=(56, 189, 248, 175), width=2)
            dp.text((cur_x + 24 - bb_i[0], by0 + (bh_p - (bb_i[3] - bb_i[1])) // 2 - bb_i[1]), txt, font=f_bp, fill=(238, 245, 255, 255))
            cur_x += pw_i + gap

    pill_sh = pill_sh.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_sh)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def compose_kit_slides(manifest_path: Path, photos_dir: Path, is_xl: bool) -> list[Path]:
    from PIL import Image, ImageDraw, ImageFilter

    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    saved = []
    scale_tag = '19.0" XL (482.6mm)' if is_xl else '13.1" PROP SCALE (333mm)'
    wraps_txt = "8-Wrap • 60 LEDs (1.0m)" if is_xl else "5-Wrap • 30 LEDs (0.5m)"
    mag_txt   = "Ø6×3mm" if is_xl else "Ø6×2mm"

    # --- Refresh Clean Raw Exploded PNG (`10_...`) AND Save Annotated Story Slide 1 (`20_...`)! ---
    s1 = m["s1_exploded"]
    raw_exp_dst = photos_dir / ("10_Flinns_Lantern_XL_19in_Verify_Exploded_10Part_Kit.png" if is_xl else "10_Flinns_Lantern_Verify_Exploded_9Part_Kit.png")
    im1_base = enhance_studio_bg(Path(s1["raw"]), (28, 165, 255))
    im1_base.save(raw_exp_dst)
    p1 = s1["pts"]

    if not is_xl:
        c1 = [
            {"target": p1["bail"],    "box": (275,  390), "title": "180° ROTATING BAIL HANDLE", "sub": "Self-leveling grip • Gothic inner vault", "accent": "gold"},
            {"target": p1["pin"],     "box": (265,  625), "title": "DOUBLE-SHEAR RIVET PINS",   "sub": "Zero visible screws • Blind press-fit", "accent": "gold"},
            {"target": p1["frame"],   "box": (265,  935), "title": "REINFORCED METAL CAGE",     "sub": "Heavy collar ribs • Embedded @CD3D mark", "accent": "cyan"},
            {"target": p1["shackle"], "box": (265, 1275), "title": "SLIP-FIT SHACKLE MOUNT",    "sub": "60° smooth dovetail + click-home magnet", "accent": "emerald"},
            {"target": p1["finial"],  "box": (275, 1515), "title": "VERTICAL WISHBONE FINIAL",  "sub": "Prints upright (0 supports) • Silky bevels", "accent": "emerald"},
            {"target": p1["fdiff"],   "box": (1115, 430), "title": "1.64mm OPTICAL DIFFUSER",   "sub": "4 pure concentric walls • Zero infill lines", "accent": "cyan"},
            {"target": p1["core"],    "box": (1475, 1515),"title": "GLOWING HELICAL ESP32 CORE","sub": f"{wraps_txt} WS2812B + hollow bay", "accent": "cyan"},
            {"target": p1["rdiff"],   "box": (1835, 430), "title": "REAR DIFFUSER + USB-C NOTCH","sub": "Zero supports upright • Hidden wire slot", "accent": "cyan"},
            {"target": p1["door"],    "box": (2115, 1320),"title": "MAGNETIC REAR CAGE DOOR",   "sub": f"8× {mag_txt} magnets • Reinforced rib", "accent": "gold"},
        ]
    else:
        c1 = [
            {"target": p1["bail"],    "box": (275,  375), "title": "180° ROTATING BAIL HANDLE", "sub": "Self-leveling grip • Gothic inner vault", "accent": "gold"},
            {"target": p1["crown"],   "box": (265,  560), "title": "360° KEYED CHIMNEY PLUG",   "sub": "Vertical drop-in + Ø6×3mm magnet (0 seam!)", "accent": "emerald"},
            {"target": p1["pin"],     "box": (265,  745), "title": "MONOLITHIC DOUBLE-SHEAR",   "sub": "Uncut hinge lugs on main frame (<246mm!)", "accent": "gold"},
            {"target": p1["frame"],   "box": (265,  975), "title": "REINFORCED XL METAL CAGE",  "sub": "Gothic corbel ribs • Embedded @CosplayDad3D", "accent": "cyan"},
            {"target": p1["shackle"], "box": (265, 1285), "title": "SNUG SLIP SHACKLE MOUNT",   "sub": "Precision 0.2mm dovetail + snap trunnions", "accent": "emerald"},
            {"target": p1["finial"],  "box": (275, 1515), "title": "VERTICAL WISHBONE FINIAL",  "sub": "Prints upright (0 supports) • Silky bevels", "accent": "emerald"},
            {"target": p1["fdiff"],   "box": (1115, 430), "title": "1.64mm OPTICAL DIFFUSER",   "sub": "4 pure concentric walls • Zero infill lines", "accent": "cyan"},
            {"target": p1["core"],    "box": (1475, 1515),"title": "GLOWING 8-WRAP ESP32 CORE", "sub": f"{wraps_txt} + wide USB-C slot", "accent": "cyan"},
            {"target": p1["rdiff"],   "box": (1835, 430), "title": "REAR DIFFUSER + USB-C NOTCH","sub": "Zero supports upright • Hidden wire slot", "accent": "cyan"},
            {"target": p1["door"],    "box": (2115, 1320),"title": "MAGNETIC REAR CAGE DOOR",   "sub": f"8× {mag_txt} magnets • Corbel-braced rib", "accent": "gold"},
        ]

    sl1 = draw_story_slide(
        im1_base,
        badge=f"MODULAR EMBERCORE ARCHITECTURE  •  {scale_tag}",
        title="EXPLODED MULTI-PART ENGINEERING",
        subtitle="PAINT METAL CAGE FIRST  •  SNAP TRANSLUCENT GLASS & ELECTRONICS IN LAST",
        callouts=c1,
        bottom_pills=["ZERO MASKING TAPE", "ZERO VISIBLE SCREWS", "100% WATERTIGHT MANIFOLD STLS"],
        badge_color=(20, 202, 118),
    )
    out1 = photos_dir / "20_MW_Story_1_Exploded_Architecture_4x3.jpg"
    sl1.save(out1, quality=96, subsampling=0)
    saved.append(out1)

    # --- Story Slide 2: X-Ray EmberCore Light Diffusion & Electronics Cutaway (`21_...`) ---
    s2 = m["s2_xray"]
    im2_base = enhance_studio_bg(Path(s2["raw"]), (38, 140, 255))
    p2 = s2["pts"]
    c2 = [
        {"target": p2["diffuser"], "box": (430,  515), "title": "FROSTED TIGHTFIT PEAR",     "sub": "Locked into top & bottom 45° collar cones", "accent": "cyan"},
        {"target": p2["airgap"],   "box": (410,  860), "title": "12–18mm OPTICAL AIR GAP",   "sub": "True EmberCore bloom • Zero LED hotspots", "accent": "emerald"},
        {"target": p2["esp32"],    "box": (420, 1250), "title": "SPARKLE MOTION MINI ESP32", "sub": "Built-in 5V level shifter • Fire2012 code", "accent": "emerald"},
        {"target": p2["lipo"],     "box": (1975, 535), "title": "1S 3.7V LIPO UPPER BAY",    "sub": "Cordless con mode (150mAh–1200mAh+)", "accent": "cyan"},
        {"target": p2["helix"],    "box": (1990, 920), "title": f"HELICAL WS2812B ({'60' if is_xl else '30'} LEDs)", "sub": "5V IP30 10mm strip • 45° support-free ribs", "accent": "gold"},
        {"target": p2["usbc"],     "box": (1970,1385), "title": "24/7 USB-C PASS-THROUGH",   "sub": "Routes cleanly through diffuser & door notch", "accent": "gold"},
    ]
    sl2 = draw_story_slide(
        im2_base,
        badge="INTERNAL X-RAY CUTAWAY  •  DUAL POWER SYSTEM",
        title="EMBERCORE DIFFUSION & ESP32 CORE",
        subtitle="CORDLESS 1S LIPO COSPLAY MODE  OR  PERMANENT 24/7 USB-C DESK LAMP",
        callouts=c2,
        bottom_pills=["ADAFRUIT SPARKLE MOTION MINI", "DC 5V WS2812B ECO (60/m)", "21 BUILT-IN FIRE & STORM MODES"],
        badge_color=(56, 189, 248),
    )
    out2 = photos_dir / "21_MW_Story_2_XRay_EmberCore_Electronics_4x3.jpg"
    sl2.save(out2, quality=96, subsampling=0)
    saved.append(out2)

    # --- Story Slide 3: Articulated Handle & Swinging Finial + 2 Macro Zoom Cards (`22_...`) ---
    s3 = m["s3_action"]
    im3_base = enhance_studio_bg(Path(s3["raw"]), (234, 182, 76)).convert("RGBA")
    p3 = s3["pts"]

    # Composite the two framed macro zoom cards on the right side (`X = 1490 .. 2315`)!
    f_card_t = load_din(30, 700, 86)
    f_card_s = load_din(24, 500, 88)
    for idx_m, (m_key, cy_top, c_hdr, c_sub, acc_rgb) in enumerate([
        ("macro_top", 345,  "FULL-HEAD 360° GOTHIC RIVET PIN", "Sculpted 8-faceted crown • Blind press-fit • Zero screws", (234, 182, 76)),
        ("macro_bot", 985,  "THUMB-SNAP WISHBONE TRUNNIONS", "Spread tips ~1.5mm to click onto 45° cones • Swings ±80°", (20, 202, 118)),
    ]):
        m_im = enhance_studio_bg(Path(s3[m_key]), acc_rgb).resize((790, 520), Image.Resampling.LANCZOS).convert("RGBA")
        cx0, cy0 = 1520, cy_top
        cw, ch = 790, 595

        # Rounded mask & card frame
        card_sh = Image.new("RGBA", im3_base.size, (0, 0, 0, 0))
        ImageDraw.Draw(card_sh).rounded_rectangle([cx0, cy0 + 8, cx0 + cw, cy0 + ch + 8], radius=22, fill=(0, 0, 0, 195))
        card_sh = card_sh.filter(ImageFilter.GaussianBlur(10))
        im3_base = Image.alpha_composite(im3_base, card_sh)

        card = Image.new("RGBA", (cw, ch), (13, 18, 28, 248))
        mask_img = Image.new("L", (cw, 505), 0)
        ImageDraw.Draw(mask_img).rounded_rectangle([0, 0, cw, 525], radius=22, fill=255)
        card.paste(m_im.crop((0, 0, cw, 505)), (0, 0), mask_img)

        dc = ImageDraw.Draw(card)
        dc.rectangle([0, 492, cw, ch], fill=(12, 17, 26, 252))
        dc.line([(0, 492), (cw, 492)], fill=(*acc_rgb, 220), width=3)
        dc.rounded_rectangle([1, 1, cw - 2, ch - 2], radius=22, outline=(*acc_rgb, 240), width=4)
        bt_m = f_card_t.getbbox(c_hdr)
        bs_m = f_card_s.getbbox(c_sub)
        dc.text((22 - bt_m[0], 504 - bt_m[1]), c_hdr, font=f_card_t, fill=(250, 252, 255, 255))
        dc.text((22 - bs_m[0], 544 - bs_m[1]), c_sub, font=f_card_s, fill=(185, 202, 225, 255))

        layer_c = Image.new("RGBA", im3_base.size, (0, 0, 0, 0))
        layer_c.paste(card, (cx0, cy0))
        im3_base = Image.alpha_composite(im3_base, layer_c)

    c3 = [
        {"target": p3["bail_arc"], "box": (385,  475), "title": "FULL 180° HANDLE SWING",  "sub": "Clears vented chimney cap with 2\" to spare", "accent": "gold"},
        {"target": p3["top_piv"],  "box": (365,  775), "title": "SELF-LEVELING BALANCE",   "sub": "Hangs naturally in hand or folds on desk", "accent": "cyan"},
        {"target": p3["bot_piv"],  "box": (365, 1265), "title": "SCULPT-ACCURATE CLEVIS",  "sub": "Zero dovetail seam on round pedestal", "accent": "emerald"},
        {"target": p3["fin_arc"],  "box": (395, 1510), "title": "NATURAL PENDULUM SWIVEL", "sub": "Swings front-to-back as you walk", "accent": "emerald"},
    ]
    sl3 = draw_story_slide(
        im3_base.convert("RGB"),
        badge="FUNCTIONAL MOVING COSPLAY MECHANICS",
        title="180° ROTATING HANDLE & SWINGING FINIAL",
        subtitle="100% SNAP & PRESS-FIT HARDWARE-FREE JOINTS  •  ZERO VISIBLE SCREWS",
        callouts=c3,
        bottom_pills=["DOUBLE-SHEAR 40+ LB CARRY STRENGTH", "VERTICAL SUPPORT-FREE WISHBONE FINIAL", "ZERO SCREWS OR NUTS REQUIRED"],
        badge_color=(234, 182, 76),
    )
    out3 = photos_dir / "22_MW_Story_3_Articulated_Handle_And_Finial_4x3.jpg"
    sl3.save(out3, quality=96, subsampling=0)
    saved.append(out3)

    # --- Story Slide 4: 1-Second Magnetic Rear Access & Controls (`23_...`) ---
    s4 = m["s4_access"]
    im4_base = enhance_studio_bg(Path(s4["raw"]), (20, 202, 118))
    p4 = s4["pts"]
    c4 = [
        {"target": p4["rdiff"],   "box": (335,  645), "title": "REMOVABLE REAR DIFFUSER",    "sub": "Lifts out cleanly when servicing core", "accent": "cyan"},
        {"target": p4["btn0"],    "box": (1995, 995), "title": "INSTANT '0' MODE BUTTON",    "sub": "Tap through 21 effects • Hold 1s for OFF", "accent": "gold"},
        {"target": p4["usbc"],    "box": (415, 1445), "title": "RECESSED USB-C CORD CHANNEL","sub": "Door clicks shut flush over plugged cable", "accent": "emerald"},
        {"target": p4["mag_top"], "box": (1985, 455), "title": f"8× {mag_txt} NEODYMIUM MAGNETS", "sub": "4 in frame + 4 in door + 4 alignment pins", "accent": "gold"},
        {"target": p4["lipo"],    "box": (1995, 720), "title": "REAR FINGER ACCESS WINDOW",  "sub": "Swap 1S LiPo batteries in seconds", "accent": "emerald"},
        {"target": p4["door"],    "box": (2010,1365), "title": "1-SECOND POP-OFF CAGE DOOR", "sub": "Invisible seam hidden behind diamond struts", "accent": "cyan"},
    ]
    sl4 = draw_story_slide(
        im4_base,
        badge="INSTANT ELECTRONICS & BATTERY SERVICEABILITY",
        title="1-SECOND MAGNETIC REAR CAGE ACCESS",
        subtitle="CHANGE MODES, SWAP LIPO BATTERIES, OR PLUG IN USB-C WITH ZERO TOOLS",
        callouts=c4,
        bottom_pills=[f"USES STANDARD {mag_txt} DISC MAGNETS", "SELF-CENTERING CONICAL LOCATOR PINS", "AUTO-SAVES LAST MODE IN FLASH"],
        badge_color=(20, 202, 118),
    )
    out4 = photos_dir / "23_MW_Story_4_Magnetic_Rear_Access_4x3.jpg"
    sl4.save(out4, quality=96, subsampling=0)
    saved.append(out4)

    # --- Story Slide 5: Bambu `256×256 mm` Textured PEI Build Plate Layout (`24_...`) ---
    s5 = m["s5_plates"]
    im5_base = enhance_studio_bg(Path(s5["raw"]), (20, 202, 118))
    p5 = s5["pts"]
    if not is_xl:
        c5 = [
            {"target": p5["p1"],       "box": (465, 1510), "title": "PLATE 01: OPAQUE METAL PARTS",   "sub": "Pre-oriented at Z=0 • Vertical finial = 0 PEI/layer marks!", "accent": "gold"},
            {"target": p5["fin_flat"], "box": (995,  450), "title": "ZERO-SUPPORT VERTICAL HARDWARE", "sub": "Spiral Core, Vertical Finial & Shackle = 0 supports!", "accent": "emerald"},
            {"target": p5["diff_up"],  "box": (1895, 450), "title": "1.64mm 4-WALL OPTICAL DIFFUSERS","sub": "Print in Clear PETG/PLA (4 walls / 0% infill = zero lattice!)", "accent": "cyan"},
            {"target": p5["p2"],       "box": (1915,1510), "title": "PLATE 02: TRANSLUCENT GLASS",    "sub": "Zero AMS purge waste • Zero masking tape when painting!", "accent": "cyan"},
        ]
        t5 = "2-PLATE BAMBU 256×256mm PRINT LAYOUT"
    else:
        c5 = [
            {"target": p5["p1"],      "box": (445, 1495), "title": "PLATE 01: MONOLITHIC XL FRAME",   "sub": "245.5mm tall (<250mm!) — uncut hinge ears fit ALL Bambus!", "accent": "gold"},
            {"target": p5["p2"],      "box": (1200,1510), "title": "PLATE 02: DOME, CORE & FINIAL",   "sub": "Keyed drop-in dome, wide-slot 8-wrap core & vertical finial", "accent": "emerald"},
            {"target": p5["diff_up"], "box": (1935, 485), "title": "1.64mm 4-WALL XL DIFFUSERS",      "sub": "166.3mm tall • 4 pure concentric walls = zero infill pattern!", "accent": "cyan"},
            {"target": p5["p3"],      "box": (1955,1495), "title": "PLATE 03: TRANSLUCENT GLASS",     "sub": "Zero AMS purge waste • Zero masking tape!", "accent": "cyan"},
        ]
        t5 = "FITS ALL 256×256×256mm BAMBU PRINTERS"

    sl5 = draw_story_slide(
        im5_base,
        badge="SINGLE-EXTRUDER FRIENDLY  •  NO AMS REQUIRED",
        title=t5,
        subtitle="EVERY PART PRE-ORIENTED FOR MAX STRENGTH, CLEAN BEVELS & ZERO MASKING",
        callouts=c5,
        bottom_pills=["FITS BAMBU P1S • P2S • X1C • A1 • H2D", "SEPARATED BY COLOR FOR EASY PAINTING", "FULL-HEAD 360° GOTHIC RIVET PINS"],
        badge_color=(20, 202, 118),
    )
    out5 = photos_dir / ("24_MW_Story_5_MultiPlate_Bambu_PEI_Layout_4x3.jpg" if is_xl else "24_MW_Story_5_TwoPlate_Bambu_PEI_Layout_4x3.jpg")
    sl5.save(out5, quality=96, subsampling=0)
    saved.append(out5)

    return saved


def compose_family_and_hook_slides(manifest_path: Path, reg_pic_d: Path, xl_pic_d: Path, hook_pic_d: Path) -> list[Path]:
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    saved = []

    # 1. Shared Prop Family + Wall Sconce Slide (`25_...` in Reg & XL, `21_...` in Hook!)
    sf = m["s6_family"]
    imf_base = enhance_studio_bg(Path(sf["raw"]), (56, 189, 248))
    pf = sf["pts"]
    cf = [
        {"target": pf["reg_top"], "box": (365,  545), "title": '13.1" STANDARD PROP (333mm)',   "sub": "5-Wrap • 30 LEDs • Lightweight con carry", "accent": "cyan"},
        {"target": pf["xl_top"],  "box": (985,  395), "title": '19.0" GRAND HERO XL (482.6mm)', "sub": "8-Wrap • 60 LEDs • Still fits 256mm printers!", "accent": "gold"},
        {"target": pf["hook"],    "box": (1755, 395), "title": '9.7" WALL SCONCE HOOK (246mm)', "sub": "Displays lantern as a 24/7 glowing room sconce", "accent": "emerald"},
        {"target": pf["cleat"],   "box": (2065,1035), "title": "CONCEALED SLIDE-DOWN CLEAT",    "sub": "Screw cleat to wall -> drop sconce over & lock!", "accent": "gold"},
    ]
    slf = draw_story_slide(
        imf_base,
        badge="COMPLETE @COSPLAYDAD3D LIGHTKEEPER PROP ECOSYSTEM",
        title="TWO PROP SCALES + CONCEALED WALL SCONCE",
        subtitle="CARRY CORDLESS AT CONVENTIONS  •  HANG ON YOUR WALL AS A 24/7 GLOWING LAMP",
        callouts=cf,
        bottom_pills=['13.1" HANDHELD EDITION', '19.0" GRAND XL EDITION', "HIDDEN-SCREW SLIDE-LOCK WALL MOUNT"],
        badge_color=(56, 189, 248),
    )
    for dst in (
        reg_pic_d / "25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg",
        xl_pic_d / "25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg",
        hook_pic_d / "21_MW_Story_2_Prop_Family_And_Wall_Sconce_4x3.jpg",
    ):
        slf.save(dst, quality=96, subsampling=0)
        saved.append(dst)

    # 2. Dedicated Wall Hook Concealed Cleat Slide (`20_...` in Hook!)
    sh = m["hook_cleat"]
    imh_base = enhance_studio_bg(Path(sh["raw"]), (234, 182, 76))
    ph = sh["pts"]
    ch = [
        {"target": ph["flat_back"],   "box": (385,  465), "title": "100% LASER-FLAT BACKPLANE",    "sub": "Sits dead-flush against drywall + prints flat at Z=0", "accent": "cyan"},
        {"target": ph["cleat_screw"], "box": (365,  935), "title": "STEP 1: SCREW CLEAT TO WALL",  "sub": "Countersunk keyhole slots • Wide-open screwdriver access", "accent": "gold"},
        {"target": ph["socket"],      "box": (385, 1485), "title": "BLIND REAR ENTRY POCKET",      "sub": "Zero hardware visible from front, sides, or top", "accent": "emerald"},
        {"target": ph["cut_dove"],    "box": (1995, 465), "title": "STEP 2: DROP OVER & SLIDE DOWN","sub": "Tapered 45° dovetail wedges tight under gravity", "accent": "gold"},
        {"target": ph["hook_tip"],    "box": (1995,1465), "title": "CRADLES BAIL HANDLE SECURELY", "sub": "Sized for Flinn's Lantern & heavy cosplay props", "accent": "emerald"},
    ]
    slh = draw_story_slide(
        imh_base,
        badge="HIDDEN HARDWARE WALL MOUNT SYSTEM  •  ZERO VISIBLE SCREWS",
        title="DROP-OVER & SLIDE-DOWN CONCEALED CLEAT",
        subtitle="MOUNT BRACKET IN 30 SECONDS  •  SLIDE SCONCE DOWN FOR A ROCK-SOLID FLUSH FIT",
        callouts=ch,
        bottom_pills=["246mm (9.7\") GOTHIC SCONCE", "ZERO SUPPORTS FLAT ON BED", "NO VISIBLE SCREW HEADS"],
        badge_color=(234, 182, 76),
    )
    out_hk = hook_pic_d / "20_MW_Story_1_Concealed_Cleat_Exploded_And_Cutaway_4x3.jpg"
    slh.save(out_hk, quality=96, subsampling=0)
    saved.append(out_hk)
    return saved


# ============================================================================
# PART C: Host CLI Orchestrator
# ============================================================================
def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR

    parser = argparse.ArgumentParser(description="Render & Compose Next-Level MakerWorld 4:3 Story Slides for MW_60.")
    parser.add_argument("--target", choices=["all", "regular", "xl", "family"], default="all")
    args = parser.parse_args()

    blender_exe = find_blender_exe()
    reg_dir  = MW_MODELS_DIR / "MW_60_Flinns_Lantern"
    xl_dir   = MW_MODELS_DIR / "MW_60_Flinns_Lantern_XL_19in"
    hook_dir = MW_MODELS_DIR / "MW_60_Flins_Lantern_Wall_Hook"

    scratch = Path(tempfile.mkdtemp(prefix="mw60_story_"))

    def run_blender_job(job_cfg: dict):
        cfg_f = scratch / f"cfg_{job_cfg['mode']}.json"
        cfg_f.write_text(json.dumps(job_cfg, indent=2), encoding="utf-8")
        cmd = [blender_exe, "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--", str(cfg_f)]
        res = subprocess.run(cmd)
        if res.returncode != 0:
            raise RuntimeError(f"Blender failed on {job_cfg['mode']} with code {res.returncode}")

    all_saved = []

    if args.target in ("all", "regular"):
        print("\n=== [1/3] Rendering Regular 13.1\" (333mm) 2400×1800 Master Scenes ===", flush=True)
        man_reg = scratch / "manifest_reg.json"
        run_blender_job({
            "mode": "regular",
            "stl_dir": str(reg_dir / "05_Final_STL_Under500k"),
            "raw_out_dir": str(scratch / "raw_reg"),
            "manifest_out": str(man_reg),
        })
        all_saved.extend(compose_kit_slides(man_reg, reg_dir / "07_Real_Print_Photos", is_xl=False))

    if args.target in ("all", "xl"):
        print("\n=== [2/3] Rendering XL 19.0\" (482.6mm) 2400×1800 Master Scenes ===", flush=True)
        man_xl = scratch / "manifest_xl.json"
        run_blender_job({
            "mode": "xl",
            "stl_dir": str(xl_dir / "05_Final_STL_Under500k"),
            "raw_out_dir": str(scratch / "raw_xl"),
            "manifest_out": str(man_xl),
        })
        all_saved.extend(compose_kit_slides(man_xl, xl_dir / "07_Real_Print_Photos", is_xl=True))

    if args.target in ("all", "family"):
        print("\n=== [3/3] Rendering Prop Family Scale & Wall Hook Concealed Cleat Scenes ===", flush=True)
        man_fam = scratch / "manifest_fam.json"
        run_blender_job({
            "mode": "family_and_hook",
            "reg_stl_dir": str(reg_dir / "05_Final_STL_Under500k"),
            "xl_stl_dir": str(xl_dir / "05_Final_STL_Under500k"),
            "hook_stl_dir": str(hook_dir / "05_Final_STL_Under500k"),
            "raw_out_dir": str(scratch / "raw_fam"),
            "manifest_out": str(man_fam),
        })
        all_saved.extend(compose_family_and_hook_slides(
            man_fam,
            reg_dir / "07_Real_Print_Photos",
            xl_dir / "07_Real_Print_Photos",
            hook_dir / "07_Real_Print_Photos",
        ))

    print("\n=== SAVED MAKERWORLD 2400×1800 STORY SLIDES ON GOOGLE DRIVE ===")
    for sp in all_saved:
        print(f"  -> {sp}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        argv = sys.argv
        run_inside_blender(argv[argv.index("--") + 1])
    else:
        run_from_host()
