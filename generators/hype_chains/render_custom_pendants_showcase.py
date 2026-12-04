#!/usr/bin/env python3
r"""
Renders `10_Customizable_Hype_Pendants_Showcase.png` in Headless Blender 5.2,
faithfully visualizing the 4 modular `Pendant` configurations in `HypeChain_All_Styles_Customizer.scad`
PLUS showing the Standardized Flat O-Ring Eyelet (`12.20 mm` ID, `23.80 mm` OD, `Z = 0..4.20 mm`
with `31 mm` flared tangent neck gusset) connected live to our `Mini_Pendant_Link` + `3Ring_Connector`!
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")


def poly_offset_2d(pts: list[tuple[float, float]], delta: float) -> list[tuple[float, float]]:
    """Inward (`delta < 0`) or outward (`delta > 0`) miter offset of a CCW 2D polygon."""
    n = len(pts)
    out = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        e1x, e1y = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
        e2x, e2y = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        l1 = max(1e-6, math.hypot(e1x, e1y))
        l2 = max(1e-6, math.hypot(e2x, e2y))
        # Outward normals for CCW polygon: (ey/l, -ex/l)
        n1x, n1y = e1y / l1, -e1x / l1
        n2x, n2y = e2y / l2, -e2x / l2
        bx, by = n1x + n2x, n1y + n2y
        bl = math.hypot(bx, by)
        if bl < 1e-5:
            out.append((p_curr[0] + delta * n1x, p_curr[1] + delta * n1y))
        else:
            bx /= bl
            by /= bl
            cos_half = max(0.35, bx * n1x + by * n1y)
            d_m = delta / cos_half
            out.append((p_curr[0] + d_m * bx, p_curr[1] + d_m * by))
    return out


def shape_ccw_pts(shape: str, pw: float, ph: float, inset_d: float = 0.0) -> list[tuple[float, float]]:
    if shape == "Shield":
        # CCW order!
        raw = [
            (0.00 * pw, 0.465 * ph),
            (-0.24 * pw, 0.445 * ph),
            (-0.465 * pw, 0.365 * ph),
            (-0.445 * pw, 0.030 * ph),
            (-0.315 * pw, -0.255 * ph),
            (0.00 * pw, -0.485 * ph),
            (0.315 * pw, -0.255 * ph),
            (0.445 * pw, 0.030 * ph),
            (0.465 * pw, 0.365 * ph),
            (0.24 * pw, 0.445 * ph),
        ]
        return poly_offset_2d(raw, -inset_d)
    elif shape == "Octagon":
        cc = max(1.0, pw * 0.21 - 0.5857864 * inset_d)
        x1 = 0.5 * pw - inset_d
        y1 = 0.5 * ph - inset_d
        return [
            (x1 - cc, -y1),
            (x1, -y1 + cc),
            (x1, y1 - cc),
            (x1 - cc, y1),
            (-x1 + cc, y1),
            (-x1, y1 - cc),
            (-x1, -y1 + cc),
            (-x1 + cc, -y1),
        ]
    elif shape == "Oval":
        r_ov = max(2.0, 0.5 * ph - inset_d)
        s_ov = max(2.0, 0.5 * pw - 0.5 * ph)
        pts = []
        for k in range(28):
            a = -0.5 * math.pi + math.pi * (k / 28.0)
            pts.append((s_ov + r_ov * math.cos(a), r_ov * math.sin(a)))
        for k in range(28):
            a = 0.5 * math.pi + math.pi * (k / 28.0)
            pts.append((-s_ov + r_ov * math.cos(a), r_ov * math.sin(a)))
        return pts
    else:  # Banner
        r_bn = max(1.5, 12.5 - inset_d)
        bx = 0.5 * pw - inset_d - r_bn
        by = 0.5 * ph - inset_d - r_bn
        pts = []
        for cx, cy, a0 in [(bx, -by, -90), (bx, by, 0), (-bx, by, 90), (-bx, -by, 180)]:
            for k in range(8):
                ar = math.radians(a0 + 90.0 * (k / 8.0))
                pts.append((cx + r_bn * math.cos(ar), cy + r_bn * math.sin(ar)))
        return pts


def run_blender() -> None:
    import bpy
    import bmesh
    import mathutils
    from build_pendant_connectors import make_loop_loft, regular_ngon_pts
    from build_hustle_link_v2 import apply_bool
    from batch_generate_hype_chain_words import clone_obj

    bpy.ops.wm.read_factory_settings(use_empty=True)
    font_obj = bpy.data.fonts.load(r"C:\Windows\Fonts\impact.ttf")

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

    def make_3d_text_mesh(name: str, txt: str, sz: float, loc_xy: tuple[float, float], z0: float, z1: float, arced: bool = False, r_arc: float = 115.0):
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
        bm.to_mesh(res.data)
        bm.free()
        return res

    def build_pendant_demo(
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

        # 1. Chunky Baseplate + Standardized Flat O-Ring Eyelet + Flared Neck Gusset + Bezel
        base_ob = make_loop_loft(
            f"Base_{tag}",
            [
                (0.0, shape_ccw_pts(shape, pw, ph, 0.0)),
                (z_base - 1.1, shape_ccw_pts(shape, pw, ph, 0.0)),
                (z_base, shape_ccw_pts(shape, pw, ph, 1.1)),
            ],
        )

        # Eyelet outer disc + flared 31mm neck gusset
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

        # Bezel frame
        z_bz_top = (z_bez - 0.25) if border_style == "Studded" else z_bez
        bez_outer = make_loop_loft(
            f"BezO_{tag}",
            [
                (z_base - 0.2, shape_ccw_pts(shape, pw, ph, 1.1)),
                (z_bz_top, shape_ccw_pts(shape, pw, ph, 2.25)),
            ],
        )
        bez_inner = make_loop_loft(
            f"BezI_{tag}",
            [
                (z_base - 0.6, shape_ccw_pts(shape, pw, ph, bez_w + 0.5)),
                (z_bz_top + 0.6, shape_ccw_pts(shape, pw, ph, bez_w - 1.15)),
            ],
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

        # Cut standardized 12.20 mm hole +chamfers!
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

        # 2. Detail Objects (Sports Relief + Studs + Sub-Text)
        detail_objs = []
        arena_clip = extrude_poly_2d(f"Clip_{tag}", shape_ccw_pts(shape, pw, ph, bez_w + 0.8), z_base - 0.1, z_main + 1.0)

        if bg_type == "Star":
            r_st = min(pw, ph) * 0.38
            s_out = [(r_st * math.cos(math.radians(90 + i * 36)) if i % 2 == 0 else r_st * 0.42 * math.cos(math.radians(90 + i * 36)),
                      r_st * math.sin(math.radians(90 + i * 36)) if i % 2 == 0 else r_st * 0.42 * math.sin(math.radians(90 + i * 36))) for i in range(10)]
            st_o = extrude_poly_2d(f"StO_{tag}", list(reversed(s_out)), z_base, z_rel)
            st_i = extrude_poly_2d(f"StI_{tag}", [(x * 0.82, y * 0.82) for (x, y) in reversed(s_out)], z_base - 0.5, z_rel + 0.5)
            apply_bool(st_o, st_i, "DIFFERENCE")
            detail_objs.append(st_o)
        elif bg_type == "Baseball Seams":
            r_sm = ph * 0.55
            for sx in (-1.0, 1.0):
                cx_s = sx * (r_sm + pw * 0.16)
                c_o = extrude_poly_2d(f"BSO_{tag}_{sx}", regular_ngon_pts(cx_s, 0.0, r_sm + 1.2, 96), z_base, z_rel)
                c_i = extrude_poly_2d(f"BSI_{tag}_{sx}", regular_ngon_pts(cx_s, 0.0, r_sm - 1.2, 96), z_base - 0.5, z_rel + 0.5)
                apply_bool(c_o, c_i, "DIFFERENCE")
                apply_bool(c_o, clone_obj(arena_clip, "tmpc"), "INTERSECT")
                detail_objs.append(c_o)
                for a in range(-40, 42, 10):
                    ang = math.radians((180 + a) if sx > 0 else a)
                    px, py = cx_s + r_sm * math.cos(ang), r_sm * math.sin(ang)
                    for da in (-34.0, 34.0):
                        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0.5 * (z_base + z_rel)))
                        tk = bpy.context.active_object
                        tk.scale = (7.2, 1.75, z_rel - z_base)
                        tk.rotation_euler = (0.0, 0.0, ang + math.radians(da))
                        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
                        apply_bool(tk, clone_obj(arena_clip, "tmptk"), "INTERSECT")
                        detail_objs.append(tk)
        elif bg_type == "Football Laces":
            l_sp = pw * 0.44
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (z_base + z_rel)))
            hb = bpy.context.active_object
            hb.scale = (l_sp, 3.2, z_rel - z_base)
            detail_objs.append(hb)
            for k in range(-2, 3):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(k * l_sp * 0.19, 0.0, 0.5 * (z_base + z_rel)))
                vb = bpy.context.active_object
                vb.scale = (3.6, ph * 0.23, z_rel - z_base)
                detail_objs.append(vb)
            for sx in (-1.0, 1.0):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * pw * 0.34, 0.0, 0.5 * (z_base + z_rel)))
                st = bpy.context.active_object
                st.scale = (4.4, ph * 0.85, z_rel - z_base)
                apply_bool(st, clone_obj(arena_clip, "tmpf"), "INTERSECT")
                detail_objs.append(st)
        elif bg_type == "Flames":
            scx, scy = pw / 148.0, ph / 115.0
            f_half = [(0, -52), (64, -52), (66, 6), (50, -14), (56, 28), (37, 0), (40, 36), (22, 4), (23, 30), (8, -4), (0, 24)]
            full_f = [(x * scx, y * scy) for (x, y) in f_half] + [(-x * scx, y * scy) for (x, y) in reversed(f_half[1:-1])]
            fl_ob = extrude_poly_2d(f"Fl_{tag}", full_f, z_base, z_rel)
            in_f = [(x * 0.86, y * 0.86 - 5.0) for (x, y) in full_f]
            fl_in = extrude_poly_2d(f"FlIn_{tag}", in_f, z_base - 0.5, z_rel + 0.5)
            apply_bool(fl_ob, fl_in, "DIFFERENCE")
            apply_bool(fl_ob, clone_obj(arena_clip, "tmpfl"), "INTERSECT")
            detail_objs.append(fl_ob)

        bpy.data.objects.remove(arena_clip, do_unlink=True)

        if border_style == "Studded":
            mid_pts = shape_ccw_pts(shape, pw, ph, 0.52 * bez_w)
            segs = [math.hypot(mid_pts[(i + 1) % len(mid_pts)][0] - mid_pts[i][0], mid_pts[(i + 1) % len(mid_pts)][1] - mid_pts[i][1]) for i in range(len(mid_pts))]
            tot_l = sum(segs)
            n_s = max(20, round(tot_l / 14.5))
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
                if not (abs(px) < 15.5 and py > top_y - bez_w * 1.15):
                    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=2.4, radius2=0.88, depth=1.35, location=(px, py, z_bez - 0.30 + 0.675))
                    cn = bpy.context.active_object
                    cn.rotation_euler = (0.0, 0.0, math.radians(22.5))
                    detail_objs.append(cn)

        field_h = ph - 2 * bez_w - 10.0
        field_w = pw - 2 * bez_w - 14.0
        raw_msz = field_h * (0.35 if (t_top or t_bot) else 0.46)
        eff_msz = min(field_h * 0.48, raw_msz * min(1.0, field_w / max(1.0, len(t_main) * raw_msz * 0.62)))
        y_m = 0.04 * field_h if shape == "Shield" else 0.0

        if t_top:
            tsz = field_h * 0.145
            detail_objs.append(make_3d_text_mesh(f"TT_{tag}", t_top, tsz, (0.0, y_m + 0.5 * eff_msz + 0.72 * tsz + 4.2), z_base, z_sub, arced=(shape != "Banner"), r_arc=pw * 0.78))
        if t_bot:
            bsz = field_h * 0.155
            detail_objs.append(make_3d_text_mesh(f"TB_{tag}", t_bot, bsz, (0.0, y_m - 0.5 * eff_msz - 0.72 * bsz - 4.2), z_base, z_sub, arced=False))

        main_ob = make_3d_text_mesh(f"TM_{tag}", t_main, eff_msz, (0.0, y_m), z_base, z_main, arced=False)
        return base_ob, detail_objs, main_ob, eye_cy

    # Build 4 showcase pendants!
    p1 = build_pendant_demo("P1", "Shield",  "Beveled",  "Baseball Seams", "ALL-STAR",   "GIANTS",   "#07",   146.0)
    p2 = build_pendant_demo("P2", "Octagon", "Studded",  "Star",           "TOURNAMENT", "MVP",      "2026",  146.0)
    p3 = build_pendant_demo("P3", "Oval",    "Beveled",  "Football Laces", "GAME DAY",   "WARRIORS", "#24",   156.0)
    p4 = build_pendant_demo("P4", "Banner",  "Segments", "Flames",         "VARSITY",    "CHAMPS",   "COACH", 160.0)

    # Also load `HypeChain_v1_Mini_Pendant_Link.stl` & `HypeChain_v1_3Ring_Connector.stl` on P1 (Shield)
    # AND `HypeChain_v4_Mini_Pendant_Link.stl` & `HypeChain_v4_3Ring_Connector.stl` on P2 (Octagon)
    # to show HOW the standardized flat O-ring connects seamlessly!
    bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / "HypeChain_v1_Mini_Pendant_Link.stl"))
    ml_v1 = bpy.context.selected_objects[0]
    bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / "HypeChain_v1_3Ring_Connector.stl"))
    r3_v1 = bpy.context.selected_objects[0]

    bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / "HypeChain_v4_Mini_Pendant_Link.stl"))
    ml_v4 = bpy.context.selected_objects[0]
    bpy.ops.wm.stl_import(filepath=str(BAIL_DIR / "HypeChain_v4_3Ring_Connector.stl"))
    r3_v4 = bpy.context.selected_objects[0]

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2100
    scene.render.resolution_y = 1480
    world = bpy.data.worlds.new("PW")
    scene.world = world
    if world.node_tree and world.node_tree.nodes.get("Background"):
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.082, 0.098, 0.130, 1.0)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.88

    bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0.0, 0.0, -0.02))
    fl = bpy.context.active_object

    def make_m(nm, rgba, rough=0.30):
        m = bpy.data.materials.new(nm)
        if m.node_tree and m.node_tree.nodes.get("Principled BSDF"):
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
        return m

    fl.data.materials.append(make_m("FlM", (0.092, 0.108, 0.142, 1.0), 0.58))

    m_fgreen = make_m("FG", (0.018, 0.23, 0.055, 1.0))
    m_white  = make_m("WH", (0.93, 0.95, 0.98, 1.0), 0.26)
    m_gold   = make_m("GD", (0.86, 0.55, 0.08, 1.0), 0.25)
    m_navy   = make_m("NV", (0.022, 0.058, 0.22, 1.0))
    m_lime   = make_m("LM", (0.22, 0.83, 0.05, 1.0), 0.27)
    m_red    = make_m("RD", (0.54, 0.025, 0.032, 1.0))
    m_black  = make_m("BK", (0.032, 0.035, 0.042, 1.0))
    m_orange = make_m("OR", (0.88, 0.26, 0.03, 1.0), 0.27)

    def paint_and_move(p_tuple, m_b, m_d, m_t, dx, dy):
        b_ob, d_list, t_ob, e_cy = p_tuple
        for o, mt in [(b_ob, m_b), (t_ob, m_t)] + [(do, m_d) for do in d_list]:
            o.data.materials.clear()
            o.data.materials.append(mt)
            o.location.x += dx
            o.location.y += dy
        return dx, dy + e_cy

    # Top Row (with live Mini Snap-Link + 3-Ring Connector attached into the flat O-ring!)
    ex1, ey1 = paint_and_move(p1, m_fgreen, m_gold, m_white, -102.0, 62.0)
    ex2, ey2 = paint_and_move(p2, m_black,  m_gold, m_red,    102.0, 62.0)

    # Bottom Row
    paint_and_move(p3, m_navy,  m_lime,   m_white, -102.0, -96.0)
    paint_and_move(p4, m_red,   m_orange, m_white,  102.0, -96.0)

    # Attach `ml_v1 + r3_v1` into P1's flat O-ring `(ex1, ey1)` & `ml_v4 + r3_v4` into P2's `(ex2, ey2)`!
    for (ml_o, r3_o, ex, ey, mc) in [(ml_v1, r3_v1, ex1, ey1, m_gold), (ml_v4, r3_v4, ex2, ey2, m_gold)]:
        for co in (ml_o, r3_o):
            co.data.materials.clear()
            co.data.materials.append(mc)
        ml_o.rotation_euler = (0.0, math.radians(90.0), 0.0)
        ml_o.location = (ex - 3.0, ey + 12.6, 2.10)
        r3_o.location = (ex, ey + 34.0, 0.0)

    for nm, en, rot in [("K", 2.7, (32, -20, 18)), ("F", 1.15, (52, 24, -36)), ("R", 1.4, (-36, 0, 175))]:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = en
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 485.0
    cm = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(cm)
    cm.location = (0.0, -64.0, 275.0)
    cm.rotation_euler = (math.radians(17.0), 0.0, 0.0)
    scene.camera = cm

    out_p = BAIL_DIR / "MakerWorld_Renders" / "10_Customizable_Hype_Pendants_Showcase.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    print(f"[PendantShowcase] Saved: {out_p}")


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
        sys.exit(subprocess.run(cmd, check=True).returncode)
