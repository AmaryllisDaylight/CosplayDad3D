#!/usr/bin/env python3
r"""
v3 Hype Chain Link Generator — Tactical Angled Billboard (`09_Showcase` Exact Twin) (@cosplaydad3d)
===================================================================================================
Regenerates the exact model & showcase that produced `09_HypeChain_Custom_Text_Showcase.png`
into `04_MakerWorld_Models/Hype_Chain_Bail/v3_Tactical_Angled_Billboard/`:
  - `HypeChain_HUSTLE_Link_v3.stl` (`0` non-manifold edges, `54 x 30.4 x 8.5 mm` angled-billboard link)
  - `v3_Tactical_Billboard_Showcase.png` (`HUSTLE`, `WARRIORS`, `MVP #24`, `CLUTCH` showcase)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Generate v3 Tactical Angled Billboard Hype Chain Link STL.")
    parser.add_argument("--text", type=str, default="HUSTLE")
    parser.add_argument("--both-sides", action="store_true")
    parser.add_argument("--out-dir", type=str, default="")
    args = parser.parse_args()

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail" / "v3_Tactical_Angled_Billboard"
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_word = "".join(c if c.isalnum() else "_" for c in args.text.strip()) or "Plain"
    downloads_dir = Path.home() / "Downloads"
    dl_copy = str(downloads_dir / f"HypeChain_{safe_word}_Link_v3.stl") if downloads_dir.exists() else ""

    cfg = {
        "text": args.text.strip(),
        "safe_word": safe_word,
        "both_sides": bool(args.both_sides),
        "out_dir": str(out_dir),
        "downloads_copy": dl_copy,
    }

    blender_exe = find_blender_exe()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    try:
        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--blender-cfg",
            cfg_path,
        ]
        print(f"[HypeLink_v3] Launching headless Blender: {blender_exe}")
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        Path(cfg_path).unlink(missing_ok=True)


def build_tactical_text_link(
    word: str,
    both_sides: bool = False,
    length: float = 54.0,
    width: float = 30.42,
    bar_w: float = 8.0,
    height: float = 8.5,
):
    import bpy
    import bmesh
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter

    r_mid = 0.5 * (width - bar_w)
    s_half = 0.5 * (length - width)
    hw = 0.5 * bar_w

    c_in = 1.70
    c_bot_out = 1.15
    z_belt_lo = 1.45
    dz_bill = height - z_belt_lo
    run_bill = min(hw + c_in - 1.6, dz_bill / math.tan(math.radians(56.0)))
    bill_deg = math.degrees(math.atan2(dz_bill, run_bill))

    u_bill_mid = hw - 0.5 * run_bill
    z_bill_mid = 0.5 * (z_belt_lo + height)

    sec_pts = [
        (-hw + c_in, 0.0),
        (+hw - c_bot_out, 0.0),
        (+hw, c_bot_out),
        (+hw, z_belt_lo),
        (+hw - run_bill, height),
        (-hw + c_in, height),
        (-hw, height - c_in),
        (-hw, c_in),
    ]

    centers_and_vecs = []
    n_facets = 4
    half_step = math.pi / (2.0 * n_facets)
    miter_scale = 1.0 / math.cos(half_step)

    for k in range(n_facets + 1):
        ang = -0.5 * math.pi + math.pi * (k / n_facets)
        if k == 0:
            sc = 1.0 / math.cos(0.5 * half_step)
            cx, cy = +s_half, -r_mid
            nx, ny = math.cos(-0.5 * math.pi + 0.5 * half_step), math.sin(-0.5 * math.pi + 0.5 * half_step)
        elif k == n_facets:
            sc = 1.0 / math.cos(0.5 * half_step)
            cx, cy = +s_half, +r_mid
            nx, ny = math.cos(0.5 * math.pi - 0.5 * half_step), math.sin(0.5 * math.pi - 0.5 * half_step)
        else:
            sc = miter_scale
            cx = +s_half + (r_mid * miter_scale) * math.cos(ang)
            cy = (r_mid * miter_scale) * math.sin(ang)
            nx, ny = math.cos(ang), math.sin(ang)
        centers_and_vecs.append(((cx, cy), (nx * sc, ny * sc)))

    for k in range(n_facets + 1):
        ang = 0.5 * math.pi + math.pi * (k / n_facets)
        if k == 0:
            sc = 1.0 / math.cos(0.5 * half_step)
            cx, cy = -s_half, +r_mid
            nx, ny = math.cos(0.5 * math.pi + 0.5 * half_step), math.sin(0.5 * math.pi + 0.5 * half_step)
        elif k == n_facets:
            sc = 1.0 / math.cos(0.5 * half_step)
            cx, cy = -s_half, -r_mid
            nx, ny = math.cos(1.5 * math.pi - 0.5 * half_step), math.sin(1.5 * math.pi - 0.5 * half_step)
        else:
            sc = miter_scale
            cx = -s_half + (r_mid * miter_scale) * math.cos(ang)
            cy = (r_mid * miter_scale) * math.sin(ang)
            nx, ny = math.cos(ang), math.sin(ang)
        centers_and_vecs.append(((cx, cy), (nx * sc, ny * sc)))

    mesh = bpy.data.meshes.new(f"TacticalBody_{word}")
    bm = bmesh.new()
    loops = []
    for (cx, cy), (vx, vy) in centers_and_vecs:
        loops.append([bm.verts.new((cx + u * vx, cy + u * vy, z)) for (u, z) in sec_pts])

    n_l = len(loops)
    m_s = len(sec_pts)
    for i in range(n_l):
        l0, l1 = loops[i], loops[(i + 1) % n_l]
        for j in range(m_s):
            jn = (j + 1) % m_s
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    body_obj = bpy.data.objects.new(f"Body_{word}", mesh)
    bpy.context.collection.objects.link(body_obj)

    actual_x_min = min(v.co.x for v in body_obj.data.vertices)
    cutter = build_wedge_slit_cutter(-2.0 * actual_x_min, bar_w * miter_scale, height, 1.72, 1.08, z_chamfer=0.72)
    mod_n = body_obj.modifiers.new(name="CutNotch", type="BOOLEAN")
    mod_n.operation = "DIFFERENCE"
    mod_n.object = cutter
    mod_n.solver = "MANIFOLD"
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.modifier_apply(modifier=mod_n.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    text_objs = []
    if word:
        font_obj = None
        for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
            if os.path.exists(fp):
                font_obj = bpy.data.fonts.load(fp)
                break

        sides = [0.0, 180.0] if both_sides else [0.0]
        for idx_s, z_rot_deg in enumerate(sides):
            cu = bpy.data.curves.new(name=f"TxtCurve_{word}_{idx_s}", type="FONT")
            cu.body = word
            if font_obj:
                cu.font = font_obj
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.size = 6.8
            cu.space_character = 1.06
            cu.extrude = 0.0

            t_tmp = bpy.data.objects.new(f"TxtTmp_{idx_s}", cu)
            bpy.context.collection.objects.link(t_tmp)
            bpy.context.view_layer.objects.active = t_tmp
            bpy.ops.object.select_all(action="DESELECT")
            t_tmp.select_set(True)
            bpy.ops.object.convert(target="MESH")
            t_mesh_obj = bpy.context.active_object

            tbm = bmesh.new()
            tbm.from_mesh(t_mesh_obj.data)
            bmesh.ops.remove_doubles(tbm, verts=tbm.verts, dist=1e-4)
            xs_t = [v.co.x for v in tbm.verts]
            ys_t = [v.co.y for v in tbm.verts]
            cx_t = 0.5 * (min(xs_t) + max(xs_t))
            cy_t = 0.5 * (min(ys_t) + max(ys_t))
            span_x = max(1e-3, max(xs_t) - min(xs_t))
            span_y = max(1e-3, max(ys_t) - min(ys_t))

            scale_y = 6.35 / span_y
            scale_x = min(scale_y, (2.0 * s_half + 2.2) / span_x)
            for v in tbm.verts:
                v.co.x = (v.co.x - cx_t) * scale_x
                v.co.y = (v.co.y - cy_t) * scale_y
                v.co.z = -0.50

            ret = bmesh.ops.extrude_face_region(tbm, geom=list(tbm.faces))
            ext_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
            for v in ext_verts:
                v.co.z += 1.45
            bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
            bmesh.ops.triangulate(tbm, faces=tbm.faces)
            tbm.to_mesh(t_mesh_obj.data)
            tbm.free()

            m_pos = (
                mathutils.Matrix.Rotation(math.radians(z_rot_deg), 4, "Z")
                @ mathutils.Matrix.Translation((0.0, -(r_mid + u_bill_mid), z_bill_mid))
                @ mathutils.Matrix.Rotation(math.radians(bill_deg), 4, "X")
            )
            t_mesh_obj.data.transform(m_pos)
            t_mesh_obj.data.update()
            text_objs.append(t_mesh_obj)

    body_render = body_obj.copy()
    body_render.data = body_obj.data.copy()
    bpy.context.collection.objects.link(body_render)

    text_render_objs = []
    for to in text_objs:
        tc = to.copy()
        tc.data = to.data.copy()
        bpy.context.collection.objects.link(tc)
        text_render_objs.append(tc)

        mod_u = body_obj.modifiers.new(name="UnionText", type="BOOLEAN")
        mod_u.operation = "UNION"
        mod_u.object = to
        mod_u.solver = "MANIFOLD"
        bpy.context.view_layer.objects.active = body_obj
        bpy.ops.object.modifier_apply(modifier=mod_u.name)
        bpy.data.objects.remove(to, do_unlink=True)

    bm_f = bmesh.new()
    bm_f.from_mesh(body_obj.data)
    bmesh.ops.remove_doubles(bm_f, verts=bm_f.verts, dist=1e-5)
    bmesh.ops.triangulate(bm_f, faces=bm_f.faces)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    for v in bm_f.verts:
        if v.co.z < 1e-4:
            v.co.z = 0.0
    bm_f.to_mesh(body_obj.data)
    bm_f.free()

    return body_obj, body_render, text_render_objs


def run_inside_blender(cfg_path: str) -> None:
    import bpy
    import bmesh
    import numpy as np

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    out_dir = Path(cfg["out_dir"])
    word = cfg["text"]
    safe_word = cfg["safe_word"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    merged_obj, body_ren, txt_rens = build_tactical_text_link(word, both_sides=bool(cfg["both_sides"]))

    bm = bmesh.new()
    bm.from_mesh(merged_obj.data)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    tris = len(bm.faces)
    vol_cm3 = float(bm.calc_volume()) / 1000.0
    bm.free()

    verts = np.empty(len(merged_obj.data.vertices) * 3, dtype=np.float64)
    merged_obj.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    span = verts.max(axis=0) - verts.min(axis=0)

    stl_path = out_dir / f"HypeChain_{safe_word}_Link_v3.stl"
    bpy.ops.object.select_all(action="DESELECT")
    merged_obj.select_set(True)
    bpy.context.view_layer.objects.active = merged_obj
    bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    if cfg.get("downloads_copy"):
        shutil.copy2(stl_path, cfg["downloads_copy"])

    print(
        f"[HypeLink_v3] Saved {stl_path.name}: {tris:,} tris | non-manifold={non_manifold}\n"
        f"              Dims XYZ: {[round(float(d), 2) for d in span]} mm | Vol={vol_cm3:.2f} cm^3 (~{vol_cm3*1.24:.1f}g)"
    )

    # Render Showcase matching `09_HypeChain_Custom_Text_Showcase.png`
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 920
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("CoverWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.11, 0.125, 0.15, 1.0)
            bg.inputs[1].default_value = 0.90

    def make_mat(name, rgba, rough=0.32):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        if mat.node_tree:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = rgba
                bsdf.inputs["Roughness"].default_value = rough
        return mat

    mat_navy = make_mat("Navy", (0.035, 0.08, 0.24, 1.0), 0.35)
    mat_green = make_mat("Lime", (0.26, 0.84, 0.08, 1.0), 0.30)
    mat_charcoal = make_mat("Charcoal", (0.16, 0.17, 0.20, 1.0), 0.36)
    mat_gold = make_mat("Gold", (0.95, 0.72, 0.12, 1.0), 0.26)
    mat_white = make_mat("White", (0.93, 0.95, 0.98, 1.0), 0.28)
    mat_crimson = make_mat("Crimson", (0.72, 0.06, 0.10, 1.0), 0.34)

    def assign_m(ob, mat):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0

    def spawn_colored_link(txt: str, m_body, m_txt, loc, rot_deg):
        m_obj, b_obj, t_list = build_tactical_text_link(txt, both_sides=False)
        bpy.data.objects.remove(m_obj, do_unlink=True)
        assign_m(b_obj, m_body)
        bpy.context.view_layer.objects.active = b_obj
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28.0))
        for t in t_list:
            assign_m(t, m_txt)
            t.parent = b_obj
        b_obj.location = loc
        b_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return b_obj

    h_hero = spawn_colored_link("HUSTLE", mat_navy, mat_green, (-34.0, -8.0, 0.0), (4.0, -3.0, 10.0))
    h_hero.scale = (1.22, 1.22, 1.22)
    spawn_colored_link("WARRIORS", mat_green, mat_navy, (44.0, 16.0, 14.0), (12.0, 4.0, -12.0))
    spawn_colored_link("MVP #24", mat_charcoal, mat_gold, (42.0, -24.0, -8.0), (8.0, -5.0, 8.0))
    spawn_colored_link("CLUTCH", mat_crimson, mat_white, (-44.0, 32.0, 16.0), (10.0, 5.0, 16.0))

    def add_sun(name, energy, color, rot_deg):
        ld = bpy.data.lights.new(name=name, type="SUN")
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "angle"):
            ld.angle = math.radians(10.0)
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("Key", 3.4, (1.0, 0.99, 0.96), (45.0, -16.0, 22.0))
    add_sun("Fill", 1.3, (0.88, 0.94, 1.0), (62.0, 20.0, -32.0))
    add_sun("Rim", 1.8, (1.0, 1.0, 1.0), (-42.0, 0.0, 176.0))

    cam_d = bpy.data.cameras.new("CoverCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 165.0
    cam = bpy.data.objects.new("CoverCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -145.0, 92.0)
    cam.rotation_euler = (math.radians(58.0), 0.0, 0.0)
    scene.camera = cam

    out_png = out_dir / "v3_Tactical_Billboard_Showcase.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[HypeLink_v3] Rendered v3 Showcase: {out_png}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
