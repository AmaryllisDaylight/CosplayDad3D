#!/usr/bin/env python3
r"""
Generates 4 distinct `4:3` (`2000 x 1500`) MakerWorld Gallery Renders showcasing
3-Pendant Customizer Trios (`HypeChain_All_Styles_Customizer.scad`), 100% free of
pro-team trademarks so they pass MakerWorld Exclusive moderation cleanly:
  1. `11_MW_Pendant_Trio_1_Big3_Sports.png`       — Baseball Shield + Basketball Octagon + Football Oval
  2. `12_MW_Pendant_Trio_2_MVP_Bling_Coaches.png` — Iced-Out MVP + Undefeated Champs + Varsity Coach Banner
  3. `13_MW_Pendant_Trio_3_Full_Kit_With_Links.png`— 3 Pendants Hanging From 2-Color "CHAMP" Inner-Accent Links!
  4. `14_MW_Pendant_Trio_4_Angled_3D_Relief.png`  — Dramatic 3/4 Perspective Trio Highlighting Layered Depth
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")
OUT_DIR = BAIL_DIR / "MakerWorld_Renders"


def run_blender() -> None:
    import bpy
    import bmesh
    import mathutils
    from render_custom_pendants_showcase import shape_ccw_pts
    from build_pendant_connectors import make_loop_loft, regular_ngon_pts
    from build_hustle_link_v2 import apply_bool, make_oct_loft
    from batch_generate_hype_chain_words import clone_obj, make_parallel_stadium_loft
    from render_mvp_and_v1_showcase import build_two_color_pair

    font_path = r"C:\Windows\Fonts\impact.ttf"

    def clear_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return bpy.data.fonts.load(font_path)

    def make_m(nm: str, rgba: tuple[float, float, float, float], rough: float = 0.29, metal: float = 0.0):
        m = bpy.data.materials.new(nm)
        if m.node_tree and m.node_tree.nodes.get("Principled BSDF"):
            bs = m.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = rgba
            bs.inputs["Roughness"].default_value = rough
            if "Metallic" in bs.inputs:
                bs.inputs["Metallic"].default_value = metal
        return m

    def extrude_poly_2d(name: str, pts_2d, z0: float, z1: float):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        vb = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
        vt = [bm.verts.new((x, y, z1)) for (x, y) in pts_2d]
        bm.faces.new(list(reversed(vb)))
        bm.faces.new(vt)
        m = len(pts_2d)
        for i in range(m):
            inext = (i + 1) % m
            bm.faces.new([vb[i], vb[inext], vt[inext], vt[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        return ob

    def make_text_mesh(name: str, font_obj, txt: str, sz: float, loc_xy: tuple[float, float], z0: float, z1: float, arced: bool = False, r_arc: float = 115.0, expand_2d: float = 0.0):
        objs = []
        if arced and len(txt) > 2:
            step_deg = math.degrees((sz * 0.78) / r_arc)
            span_deg = (len(txt) - 1) * step_deg
            cy_a = loc_xy[1] - r_arc
            for idx, ch in enumerate(txt):
                if ch == " ":
                    continue
                ang = 0.5 * span_deg - idx * step_deg
                ar = math.radians(ang)
                cu = bpy.data.curves.new(f"{name}_{idx}", "FONT")
                cu.body = ch
                cu.font = font_obj
                cu.size = sz
                cu.offset = expand_2d
                cu.align_x = "CENTER"
                cu.align_y = "CENTER"
                cu.extrude = 0.5 * (z1 - z0)
                tob = bpy.data.objects.new(f"{name}_{idx}", cu)
                bpy.context.collection.objects.link(tob)
                tob.location = (loc_xy[0] - r_arc * math.sin(ar), cy_a + r_arc * math.cos(ar), 0.5 * (z0 + z1))
                tob.rotation_euler = (0.0, 0.0, ar)
                bpy.ops.object.select_all(action="DESELECT")
                tob.select_set(True)
                bpy.context.view_layer.objects.active = tob
                bpy.ops.object.convert(target="MESH")
                objs.append(bpy.context.active_object)
        else:
            cu = bpy.data.curves.new(name, "FONT")
            cu.body = txt
            cu.font = font_obj
            cu.size = sz
            cu.offset = expand_2d
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.space_character = 1.04
            cu.extrude = 0.5 * (z1 - z0)
            tob = bpy.data.objects.new(name, cu)
            bpy.context.collection.objects.link(tob)
            tob.location = (loc_xy[0], loc_xy[1], 0.5 * (z0 + z1))
            bpy.ops.object.select_all(action="DESELECT")
            tob.select_set(True)
            bpy.context.view_layer.objects.active = tob
            bpy.ops.object.convert(target="MESH")
            objs.append(bpy.context.active_object)

        if len(objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.join()
        res = bpy.context.active_object
        bm = bmesh.new()
        bm.from_mesh(res.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(res.data)
        bm.free()
        return res

    def build_custom_pendant(
        font_obj,
        tag: str,
        shape: str,
        border_style: str,
        bg_type: str,
        t_top: str,
        t_main: str,
        t_bot: str,
        pw: float = 148.0,
    ):
        ph = pw * (0.96 if shape == "Shield" else (0.78 if shape == "Octagon" else (0.70 if shape == "Oval" else 0.62)))
        z_base, z_rel, z_bez, z_sub, z_main = 4.20, 5.25, 6.20, 6.80, 7.80
        bez_w = max(6.2, pw * 0.055)
        top_y = (0.465 * ph) if shape == "Shield" else (0.50 * ph)
        eye_cy = top_y + 7.40

        base_ob = make_loop_loft(
            f"Base_{tag}",
            [
                (0.0, shape_ccw_pts(shape, pw, ph, 0.0)),
                (z_base - 1.1, shape_ccw_pts(shape, pw, ph, 0.0)),
                (z_base, shape_ccw_pts(shape, pw, ph, 1.1)),
            ],
        )
        eye_disc = make_loop_loft(
            f"EyeOut_{tag}",
            [
                (0.0, regular_ngon_pts(0.0, eye_cy, 11.90, 72)),
                (z_base - 0.85, regular_ngon_pts(0.0, eye_cy, 11.90, 72)),
                (z_base, regular_ngon_pts(0.0, eye_cy, 11.90 - 0.85, 72)),
            ],
        )
        gusset = make_loop_loft(
            f"Gus_{tag}",
            [
                (0.0, [(-15.5, top_y - 9.0), (15.5, top_y - 9.0), (11.9, eye_cy), (-11.9, eye_cy)]),
                (z_base - 0.85, [(-15.5, top_y - 9.0), (15.5, top_y - 9.0), (11.9, eye_cy), (-11.9, eye_cy)]),
                (z_base, [(-14.6, top_y - 9.0), (14.6, top_y - 9.0), (11.05, eye_cy), (-11.05, eye_cy)]),
            ],
        )
        apply_bool(base_ob, gusset, "UNION")
        apply_bool(base_ob, eye_disc, "UNION")

        z_bz_top = (z_bez - 0.25) if border_style == "Studded" else z_bez
        bez_outer = make_loop_loft(
            f"BezO_{tag}",
            [(z_base - 0.2, shape_ccw_pts(shape, pw, ph, 1.1)), (z_bz_top, shape_ccw_pts(shape, pw, ph, 2.25))],
        )
        bez_inner = make_loop_loft(
            f"BezI_{tag}",
            [(z_base - 0.6, shape_ccw_pts(shape, pw, ph, bez_w + 0.5)), (z_bz_top + 0.6, shape_ccw_pts(shape, pw, ph, bez_w - 1.15))],
        )
        apply_bool(bez_outer, bez_inner, "DIFFERENCE")
        if border_style == "Segments":
            for sx in (-1.0, 1.0):
                for k in range(-3, 4):
                    yy = k * (ph * 0.12)
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * (0.5 * pw - 0.35 * bez_w), yy, z_base + 1.2))
                    cb = bpy.context.active_object
                    cb.scale = (bez_w * 2.2, 3.2, 3.5)
                    cb.rotation_euler = (0.0, 0.0, math.radians(sx * 22.0))
                    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
                    apply_bool(bez_outer, cb, "DIFFERENCE")

        apply_bool(base_ob, bez_outer, "UNION")

        eye_hole = make_loop_loft(
            f"EyeH_{tag}",
            [
                (-1.0, regular_ngon_pts(0.0, eye_cy, 6.10 + 1.85, 72)),
                (0.85, regular_ngon_pts(0.0, eye_cy, 6.10, 72)),
                (z_base - 0.85, regular_ngon_pts(0.0, eye_cy, 6.10, 72)),
                (z_main + 2.0, regular_ngon_pts(0.0, eye_cy, 6.10 + 1.5, 72)),
            ],
        )
        apply_bool(base_ob, eye_hole, "DIFFERENCE")

        # Typography first so we can also carve clean halo clearance in the sports relief!
        field_h = ph - 2 * bez_w - 10.0
        field_w = pw - 2 * bez_w - 14.0
        raw_msz = field_h * (0.35 if (t_top or t_bot) else 0.46)
        eff_msz = min(field_h * 0.46, raw_msz * min(1.0, field_w / max(1.0, len(t_main) * raw_msz * 0.62)))
        y_m = 0.04 * field_h if shape == "Shield" else 0.0
        row_gap = max(2.2, field_h * 0.055)

        detail_objs = []
        moat_cutters = []

        main_ob = make_text_mesh(f"TM_{tag}", font_obj, t_main, eff_msz, (0.0, y_m), z_base, z_main, arced=False)
        moat_cutters.append(make_text_mesh(f"MM_{tag}", font_obj, t_main, eff_msz, (0.0, y_m), z_base - 0.4, z_rel + 0.6, arced=False, expand_2d=1.45))

        if t_top:
            tsz = min(field_h * 0.145, (field_w * 0.82) / max(1.0, len(t_top) * 0.68))
            yt = y_m + 0.5 * eff_msz + 0.68 * tsz + row_gap
            use_a = (shape != "Banner")
            detail_objs.append(make_text_mesh(f"TT_{tag}", font_obj, t_top, tsz, (0.0, yt), z_base, z_sub, arced=use_a, r_arc=pw * 0.78))
            moat_cutters.append(make_text_mesh(f"MT_{tag}", font_obj, t_top, tsz, (0.0, yt), z_base - 0.4, z_rel + 0.6, arced=use_a, r_arc=pw * 0.78, expand_2d=1.25))

        if t_bot:
            bsz = min(field_h * 0.155, (field_w * (0.54 if shape == "Shield" else 0.76)) / max(1.0, len(t_bot) * 0.68))
            yb = y_m - 0.5 * eff_msz - 0.68 * bsz - row_gap
            detail_objs.append(make_text_mesh(f"TB_{tag}", font_obj, t_bot, bsz, (0.0, yb), z_base, z_sub, arced=False))
            moat_cutters.append(make_text_mesh(f"MB_{tag}", font_obj, t_bot, bsz, (0.0, yb), z_base - 0.4, z_rel + 0.6, arced=False, expand_2d=1.25))

        if len(moat_cutters) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for mc in moat_cutters:
                mc.select_set(True)
            bpy.context.view_layer.objects.active = moat_cutters[0]
            bpy.ops.object.join()
        moat_union = moat_cutters[0]
        # Voxel-remesh `moat_union` so expanded font curves are 100% watertight manifold for C++ MANIFOLD boolean!
        rm = moat_union.modifiers.new(name="MoatVox", type="REMESH")
        rm.mode = "VOXEL"
        rm.voxel_size = 0.50
        bpy.context.view_layer.objects.active = moat_union
        bpy.ops.object.modifier_apply(modifier=rm.name)

        # Sports Relief (clipped to inner arena AND differenced against `moat_union` just like the SCAD!)
        arena_clip = extrude_poly_2d(f"Clip_{tag}", shape_ccw_pts(shape, pw, ph, bez_w + 0.8), z_base - 0.1, z_main + 1.0)
        relief_parts = []

        if bg_type == "Star":
            r_st = min(pw, ph) * 0.39
            y_st = (0.03 * ph) if shape == "Shield" else 0.0
            s_out = [
                (
                    (r_st if i % 2 == 0 else r_st * 0.42) * math.cos(math.radians(90 + i * 36)),
                    y_st + (r_st if i % 2 == 0 else r_st * 0.42) * math.sin(math.radians(90 + i * 36)),
                )
                for i in range(10)
            ]
            st_o = extrude_poly_2d(f"StO_{tag}", list(reversed(s_out)), z_base, z_rel)
            st_i = extrude_poly_2d(f"StI_{tag}", [(x * 0.81, y_st + (y - y_st) * 0.81) for (x, y) in reversed(s_out)], z_base - 0.5, z_rel + 0.5)
            apply_bool(st_o, st_i, "DIFFERENCE")
            relief_parts.append(st_o)
        elif bg_type == "Baseball Seams":
            r_sm = ph * 0.55
            for sx in (-1.0, 1.0):
                cx_s = sx * (r_sm + pw * 0.16)
                c_o = extrude_poly_2d(f"BSO_{tag}_{sx}", regular_ngon_pts(cx_s, 0.0, r_sm + 1.2, 84), z_base, z_rel)
                c_i = extrude_poly_2d(f"BSI_{tag}_{sx}", regular_ngon_pts(cx_s, 0.0, r_sm - 1.2, 84), z_base - 0.5, z_rel + 0.5)
                apply_bool(c_o, c_i, "DIFFERENCE")
                relief_parts.append(c_o)
                for a in range(-40, 42, 10):
                    ang = math.radians((180 + a) if sx > 0 else a)
                    px, py = cx_s + r_sm * math.cos(ang), r_sm * math.sin(ang)
                    for da in (-34.0, 34.0):
                        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0.5 * (z_base + z_rel)))
                        tk = bpy.context.active_object
                        tk.scale = (7.2, 1.75, z_rel - z_base)
                        tk.rotation_euler = (0.0, 0.0, ang + math.radians(da))
                        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
                        relief_parts.append(tk)
        elif bg_type == "Basketball Seams":
            r_rb = ph * 0.46
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (z_base + z_rel)))
            hr = bpy.context.active_object
            hr.scale = (pw, 2.5, z_rel - z_base)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            relief_parts.append(hr)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (z_base + z_rel)))
            vr = bpy.context.active_object
            vr.scale = (2.5, ph, z_rel - z_base)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            relief_parts.append(vr)
            for sx in (-1.0, 1.0):
                cx_b = sx * pw * 0.44
                c_o = extrude_poly_2d(f"BKO_{tag}_{sx}", regular_ngon_pts(cx_b, 0.0, r_rb + 1.25, 72), z_base, z_rel)
                c_i = extrude_poly_2d(f"BKI_{tag}_{sx}", regular_ngon_pts(cx_b, 0.0, r_rb - 1.25, 72), z_base - 0.5, z_rel + 0.5)
                apply_bool(c_o, c_i, "DIFFERENCE")
                relief_parts.append(c_o)
        elif bg_type == "Football Laces":
            l_sp = pw * 0.44
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (z_base + z_rel)))
            hb = bpy.context.active_object
            hb.scale = (l_sp, 3.2, z_rel - z_base)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            relief_parts.append(hb)
            for k in range(-2, 3):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(k * l_sp * 0.19, 0.0, 0.5 * (z_base + z_rel)))
                vb = bpy.context.active_object
                vb.scale = (3.6, ph * 0.23, z_rel - z_base)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                relief_parts.append(vb)
            for sx in (-1.0, 1.0):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * pw * 0.34, 0.0, 0.5 * (z_base + z_rel)))
                st = bpy.context.active_object
                st.scale = (4.4, ph * 0.85, z_rel - z_base)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                relief_parts.append(st)
        elif bg_type == "Flames":
            scx, scy = pw / 148.0, ph / 115.0
            f_half = [(0, -52), (64, -52), (66, 6), (50, -14), (56, 28), (37, 0), (40, 36), (22, 4), (23, 30), (8, -4), (0, 24)]
            full_f = [(x * scx, y * scy) for (x, y) in f_half] + [(-x * scx, y * scy) for (x, y) in reversed(f_half[1:-1])]
            fl_ob = extrude_poly_2d(f"Fl_{tag}", full_f, z_base, z_rel)
            in_f = [(x * 0.86, y * 0.86 - 5.0) for (x, y) in full_f]
            fl_in = extrude_poly_2d(f"FlIn_{tag}", in_f, z_base - 0.5, z_rel + 0.5)
            apply_bool(fl_ob, fl_in, "DIFFERENCE")
            relief_parts.append(fl_ob)

        if relief_parts:
            if len(relief_parts) > 1:
                bpy.ops.object.select_all(action="DESELECT")
                for rp in relief_parts:
                    rp.select_set(True)
                bpy.context.view_layer.objects.active = relief_parts[0]
                bpy.ops.object.join()
            rel_u = relief_parts[0]
            apply_bool(rel_u, arena_clip, "INTERSECT")
            apply_bool(rel_u, moat_union, "DIFFERENCE")
            detail_objs.append(rel_u)
        else:
            bpy.data.objects.remove(arena_clip, do_unlink=True)
            bpy.data.objects.remove(moat_union, do_unlink=True)

        if border_style == "Studded":
            mid_pts = shape_ccw_pts(shape, pw, ph, 0.52 * bez_w)
            segs = [math.hypot(mid_pts[(i + 1) % len(mid_pts)][0] - mid_pts[i][0], mid_pts[(i + 1) % len(mid_pts)][1] - mid_pts[i][1]) for i in range(len(mid_pts))]
            tot_l = sum(segs)
            n_s = max(20, round(tot_l / 14.5))
            r_stud = 2.4
            for idx_s in range(n_s):
                td = (idx_s / n_s) * tot_l
                acc = 0.0
                for j, sl in enumerate(segs):
                    if acc + sl >= td or j == len(segs) - 1:
                        t = (td - acc) / max(1e-4, sl)
                        px = mid_pts[j][0] + t * (mid_pts[(j + 1) % len(mid_pts)][0] - mid_pts[j][0])
                        py = mid_pts[j][1] + t * (mid_pts[(j + 1) % len(mid_pts)][1] - mid_pts[j][1])
                        break
                    acc += sl
                in_col = math.hypot(px, py - eye_cy) < (11.90 + r_stud + 2.5)
                in_gus = abs(px) < (16.0 + r_stud) and py > (top_y - bez_w * 1.2)
                if not in_col and not in_gus:
                    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r_stud, radius2=0.88, depth=1.35, location=(px, py, z_bez - 0.30 + 0.675))
                    cn = bpy.context.active_object
                    cn.rotation_euler = (0.0, 0.0, math.radians(22.5))
                    detail_objs.append(cn)

        return base_ob, detail_objs, main_ob, eye_cy

    def attach_connector(ver: str, ex: float, ey: float, mat_conn, rz_deg: float = 0.0):
        bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / f"HypeChain_{ver}_Mini_Pendant_Link.stl"))
        ml = bpy.context.selected_objects[0]
        bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / f"HypeChain_{ver}_3Ring_Connector.stl"))
        r3 = bpy.context.selected_objects[0]
        for co in (ml, r3):
            co.data.materials.clear()
            co.data.materials.append(mat_conn)
        ml.rotation_euler = (0.0, math.radians(90.0), math.radians(rz_deg))
        rad = math.radians(rz_deg)
        dx_u, dy_u = -math.sin(rad), math.cos(rad)
        ml.location = (ex + dx_u * 12.6 - 3.0 * math.cos(rad), ey + dy_u * 12.6 - 3.0 * math.sin(rad), 2.10)
        r3.rotation_euler = (0.0, 0.0, rad)
        r3.location = (ex + dx_u * 34.0, ey + dy_u * 34.0, 0.0)
        return ml, r3

    def place_pendant_group(p_tuple, m_b, m_d, m_t, dx: float, dy: float, rz_deg: float = 0.0):
        b_ob, d_list, t_ob, e_cy = p_tuple
        rad = math.radians(rz_deg)
        rot_m = mathutils.Euler((0.0, 0.0, rad), "XYZ")
        for o, mt in [(b_ob, m_b), (t_ob, m_t)] + [(do, m_d) for do in d_list]:
            o.data.materials.clear()
            o.data.materials.append(mt)
            # Rotate around group origin, then shift by (dx, dy)
            lx, ly, lz = o.location.x, o.location.y, o.location.z
            rx = lx * math.cos(rad) - ly * math.sin(rad)
            ry = lx * math.sin(rad) + ly * math.cos(rad)
            o.rotation_euler.z += rad
            o.location = (dx + rx, dy + ry, lz)
        ex = dx - e_cy * math.sin(rad)
        ey = dy + e_cy * math.cos(rad)
        return ex, ey

    def setup_studio_4x3(cam_loc, cam_rot_deg, ortho_sc, bg_rgba=(0.080, 0.096, 0.128, 1.0), floor_rgba=(0.090, 0.106, 0.140, 1.0)):
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 2000
        scene.render.resolution_y = 1500
        world = bpy.data.worlds.new("SW")
        scene.world = world
        if world.node_tree and world.node_tree.nodes.get("Background"):
            world.node_tree.nodes["Background"].inputs[0].default_value = bg_rgba
            world.node_tree.nodes["Background"].inputs[1].default_value = 0.88

        bpy.ops.mesh.primitive_plane_add(size=1600.0, location=(0.0, 0.0, -0.02))
        fl = bpy.context.active_object
        fl.data.materials.append(make_m("Floor", floor_rgba, 0.58))

        for nm, en, rot in [("K", 2.75, (34, -22, 20)), ("F", 1.15, (54, 26, -38)), ("R", 1.45, (-38, 0, 175))]:
            ld = bpy.data.lights.new(nm, "SUN")
            ld.energy = en
            if hasattr(ld, "angle"):
                ld.angle = math.radians(8.0)
            lo = bpy.data.objects.new(nm, ld)
            scene.collection.objects.link(lo)
            lo.rotation_euler = tuple(math.radians(a) for a in rot)

        cd = bpy.data.cameras.new("Cam")
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_sc
        cm = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cm)
        cm.location = cam_loc
        cm.rotation_euler = tuple(math.radians(a) for a in cam_rot_deg)
        scene.camera = cm
        return scene

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # OPTION 1: `11_MW_Pendant_Trio_1_Big3_Sports.png` (Baseball + Basketball + Football)
    # =========================================================================
    fnt = clear_scene()
    m_fgreen = make_m("FG", (0.018, 0.23, 0.055, 1.0))
    m_royal  = make_m("RB", (0.025, 0.11, 0.42, 1.0))
    m_red    = make_m("RD", (0.54, 0.025, 0.032, 1.0))
    m_white  = make_m("WH", (0.93, 0.95, 0.98, 1.0), 0.26)
    m_gold   = make_m("GD", (0.86, 0.55, 0.08, 1.0), 0.25)
    m_orange = make_m("OR", (0.88, 0.30, 0.03, 1.0), 0.27)

    pa = build_custom_pendant(fnt, "A", "Shield",  "Beveled", "Baseball Seams",   "ALL-STAR",  "SLUGGER", "#07", 148.0)
    pb = build_custom_pendant(fnt, "B", "Octagon", "Studded", "Basketball Seams", "HOOP KING", "BUCKETS", "#23", 150.0)
    pc = build_custom_pendant(fnt, "C", "Oval",    "Beveled", "Football Laces",   "GAME DAY",  "CAPTAIN", "#12", 154.0)

    ex_a, ey_a = place_pendant_group(pa, m_fgreen, m_gold,   m_white, -162.0,  22.0, rz_deg=5.0)
    ex_b, ey_b = place_pendant_group(pb, m_royal,  m_orange, m_white,    0.0, -28.0, rz_deg=0.0)
    ex_c, ey_c = place_pendant_group(pc, m_red,    m_gold,   m_white,  162.0,  22.0, rz_deg=-5.0)

    attach_connector("v1", ex_a, ey_a, m_gold,   rz_deg=5.0)
    attach_connector("v4", ex_b, ey_b, m_orange, rz_deg=0.0)
    attach_connector("v2", ex_c, ey_c, m_gold,   rz_deg=-5.0)

    sc = setup_studio_4x3((0.0, -78.0, 290.0), (19.0, 0.0, 0.0), 462.0)
    p_out1 = OUT_DIR / "11_MW_Pendant_Trio_1_Big3_Sports.png"
    sc.render.filepath = str(p_out1)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # OPTION 2: `12_MW_Pendant_Trio_2_MVP_Bling_Coaches.png` (Iced-Out MVP + Champs + Coach)
    # =========================================================================
    fnt = clear_scene()
    m_black  = make_m("BK", (0.032, 0.035, 0.042, 1.0), 0.28)
    m_purple = make_m("PR", (0.16, 0.035, 0.34, 1.0), 0.29)
    m_gun    = make_m("GM", (0.11, 0.125, 0.15, 1.0), 0.27, metal=0.25)
    m_gold   = make_m("GD", (0.88, 0.56, 0.07, 1.0), 0.23, metal=0.18)
    m_white  = make_m("WH", (0.93, 0.95, 0.98, 1.0), 0.26)
    m_ebred  = make_m("ER", (0.72, 0.035, 0.045, 1.0), 0.27)
    m_flame  = make_m("FL", (0.92, 0.28, 0.03, 1.0), 0.26)

    p2a = build_custom_pendant(fnt, "2A", "Octagon", "Studded",  "Star",   "TOURNAMENT", "MVP",    "2026",   148.0)
    p2b = build_custom_pendant(fnt, "2B", "Shield",  "Studded",  "Star",   "UNDEFEATED", "CHAMPS", "#1",     150.0)
    p2c = build_custom_pendant(fnt, "2C", "Banner",  "Segments", "Flames", "VARSITY",    "COACH",  "LEGEND", 158.0)

    ex1, ey1 = place_pendant_group(p2a, m_black,  m_gold,  m_ebred, -162.0,  20.0, rz_deg=4.0)
    ex2, ey2 = place_pendant_group(p2b, m_purple, m_gold,  m_white,    0.0, -24.0, rz_deg=0.0)
    ex3, ey3 = place_pendant_group(p2c, m_gun,    m_flame, m_white,  164.0,  24.0, rz_deg=-4.0)

    attach_connector("v4", ex1, ey1, m_gold,  rz_deg=4.0)
    attach_connector("v1", ex2, ey2, m_gold,  rz_deg=0.0)
    attach_connector("v4", ex3, ey3, m_flame, rz_deg=-4.0)

    sc = setup_studio_4x3((0.0, -78.0, 290.0), (19.0, 0.0, 0.0), 468.0)
    p_out2 = OUT_DIR / "12_MW_Pendant_Trio_2_MVP_Bling_Coaches.png"
    sc.render.filepath = str(p_out2)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # OPTION 3: `13_MW_Pendant_Trio_3_Full_Kit_With_Links.png`
    # (3 Pendants + Connectors + Two-Tone "CHAMP" Inner-Accent Chain Links!)
    # =========================================================================
    fnt = clear_scene()
    m_navy   = make_m("NV", (0.022, 0.058, 0.22, 1.0))
    m_lime   = make_m("LM", (0.22, 0.83, 0.05, 1.0), 0.27)
    m_fgreen = make_m("FG", (0.018, 0.23, 0.055, 1.0))
    m_white  = make_m("WH", (0.93, 0.95, 0.98, 1.0), 0.26)
    m_black  = make_m("BK", (0.032, 0.035, 0.042, 1.0), 0.28)
    m_gold   = make_m("GD", (0.88, 0.56, 0.07, 1.0), 0.24)
    m_red    = make_m("RD", (0.58, 0.03, 0.04, 1.0))

    p3a = build_custom_pendant(fnt, "3A", "Shield",  "Beveled",  "Baseball Seams", "ALL-STAR", "CHAMPS", "#07",  136.0)
    p3b = build_custom_pendant(fnt, "3B", "Octagon", "Studded",  "Star",           "PLAYOFF",  "BEAST",  "MVP",  138.0)
    p3c = build_custom_pendant(fnt, "3C", "Banner",  "Segments", "Flames",         "GAME DAY", "CLUTCH", "2026", 144.0)

    cols_kit = [
        ("v1", p3a, m_navy,   m_lime,  m_white, -162.0, -52.0, "MVP",    "GOAT"),
        ("v4", p3b, m_black,  m_gold,  m_gold,     0.0, -52.0, "HUSTLE", "LEGEND"),
        ("v2", p3c, m_fgreen, m_white, m_white,  162.0, -52.0, "CHAMP",  "GRIND"),
    ]

    for ver, p_tup, mb, md, mt, cx, cy, w_left, w_right in cols_kit:
        ex, ey = place_pendant_group(p_tup, mb, md, mt, cx, cy, rz_deg=0.0)
        attach_connector(ver, ex, ey, md, rz_deg=0.0)
        r3_y = ey + 34.0

        # Build Left & Right Two-Tone "CHAMP" Inner-Accent Chain Links V-draping up from the 3-Ring Connector!
        for side_sgn, w_str in [(-1.0, w_left), (+1.0, w_right)]:
            lk_b, lk_l = build_two_color_pair(ver, w_str, fnt)
            w_band = 1.30
            if ver == "v1":
                lz = make_parallel_stadium_loft("Z1", 19.1, 8.2, 4.0, [(-1.0, 3.35 + w_band), (2.35, w_band), (7.15, w_band), (10.5, 3.35 + w_band)])
            else:
                zh = 9.4 if ver == "v2" else 9.5
                lz = make_oct_loft("ZO", 27.5, 16.2, 6.3, [(-1.0, 7.9 - w_band - 3.25), (2.25, 7.9 - w_band), (zh - 2.25, 7.9 - w_band), (zh + 1.0, 7.9 - w_band - 3.25)])
            lk_in = clone_obj(lk_b, f"In_{ver}_{w_str}")
            apply_bool(lk_in, lz, "INTERSECT", keep_tool=True)
            apply_bool(lk_b, lz, "DIFFERENCE")

            # Position flat-angled V-chain links neatly above the two upper rings so words & 2-tone inner liners are super legible!
            ang_z = math.radians(90.0 - side_sgn * 24.0)
            lx = ex + side_sgn * 20.5
            ly = r3_y + 34.0
            for ob_part, mat_p in ((lk_b, mb), (lk_in, md), (lk_l, mt)):
                ob_part.data.materials.clear()
                ob_part.data.materials.append(mat_p)
                ob_part.rotation_euler = (0.0, 0.0, ang_z)
                ob_part.location = (lx, ly, 0.0)

    sc = setup_studio_4x3((0.0, -72.0, 290.0), (16.0, 0.0, 0.0), 465.0)
    p_out3 = OUT_DIR / "13_MW_Pendant_Trio_3_Full_Kit_With_Links.png"
    sc.render.filepath = str(p_out3)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # OPTION 4: `14_MW_Pendant_Trio_4_Angled_3D_Relief.png`
    # (Dramatic 3/4 Perspective Trio Highlighting Layered Z-Relief & Studs!)
    # =========================================================================
    fnt = clear_scene()
    m_ice    = make_m("IC", (0.03, 0.34, 0.58, 1.0), 0.26)
    m_silver = make_m("SV", (0.72, 0.77, 0.84, 1.0), 0.24, metal=0.30)
    m_white  = make_m("WH", (0.95, 0.96, 0.99, 1.0), 0.25)
    m_black  = make_m("BK", (0.030, 0.033, 0.040, 1.0), 0.28)
    m_lime   = make_m("LM", (0.22, 0.84, 0.05, 1.0), 0.26)
    m_navy   = make_m("NV", (0.022, 0.058, 0.22, 1.0), 0.29)
    m_gold   = make_m("GD", (0.88, 0.56, 0.07, 1.0), 0.24)

    p4a = build_custom_pendant(fnt, "4A", "Oval",   "Studded",  "Star",           "ICE COLD",   "CLUTCH",   "#99",  150.0)
    p4b = build_custom_pendant(fnt, "4B", "Shield", "Segments", "Flames",         "DUGOUT",     "BEAST",    "MVP",  148.0)
    p4c = build_custom_pendant(fnt, "4C", "Banner", "Beveled",  "Baseball Seams", "TOURNAMENT", "HOME RUN", "2026", 156.0)

    ex1, ey1 = place_pendant_group(p4a, m_ice,   m_silver, m_white, -158.0,  26.0, rz_deg=10.0)
    ex2, ey2 = place_pendant_group(p4b, m_black, m_lime,   m_white,    0.0, -18.0, rz_deg=0.0)
    ex3, ey3 = place_pendant_group(p4c, m_navy,  m_gold,   m_white,  160.0,  26.0, rz_deg=-10.0)

    attach_connector("v1", ex1, ey1, m_silver, rz_deg=10.0)
    attach_connector("v4", ex2, ey2, m_lime,   rz_deg=0.0)
    attach_connector("v2", ex3, ey3, m_gold,   rz_deg=-10.0)

    sc = setup_studio_4x3((0.0, -218.0, 232.0), (44.0, 0.0, 0.0), 448.0)
    p_out4 = OUT_DIR / "14_MW_Pendant_Trio_4_Angled_3D_Relief.png"
    sc.render.filepath = str(p_out4)
    bpy.ops.render.render(write_still=True)
    print("[TrioRenders] All 4 MakerWorld 4:3 Trio Renders completed!")


if __name__ == "__main__":
    if "--in-blender" in sys.argv:
        run_blender()
    else:
        from blender_auto_decimate import find_blender_exe

        cmd = [
            find_blender_exe(),
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--in-blender",
        ]
        rc = subprocess.run(cmd, check=True).returncode
        dl_r = Path.home() / "Downloads" / "HypeChain_Renders"
        dl_r.mkdir(parents=True, exist_ok=True)
        for fn in [
            "11_MW_Pendant_Trio_1_Big3_Sports.png",
            "12_MW_Pendant_Trio_2_MVP_Bling_Coaches.png",
            "13_MW_Pendant_Trio_3_Full_Kit_With_Links.png",
            "14_MW_Pendant_Trio_4_Angled_3D_Relief.png",
        ]:
            shutil.copy2(OUT_DIR / fn, dl_r / fn)
        sys.exit(rc)
