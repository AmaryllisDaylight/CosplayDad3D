#!/usr/bin/env python3
r"""
v4 Hype Chain Link Generator — 8-Sided Octagon + 3-Face Outer Wall + Flush Text (@cosplaydad3d)
===============================================================================================
Exact headless Blender 5.2 twin of `HypeChain_Parametric_Link_v4.scad` (like `v2` without
the curved outer edge — keeps the 3 outer octagon faces everywhere and sets the text flush
into those 3 octagon faces with a clean bridged sliver-free pocket!).

Outputs (in `04_MakerWorld_Models/Hype_Chain_Bail/v4_Octagon_Flush_Chamfered_Text/`):
  - `HypeChain_HUSTLE_Link_v4.stl`
  - `v4_Octagon_Flush_Chamfered_Preview.png`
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

    parser = argparse.ArgumentParser(description="Generate v4 Octagon Flush-Chamfered Hype Chain Link STL.")
    parser.add_argument("--text", type=str, default="HUSTLE")
    parser.add_argument("--both-sides", action="store_true", default=True)
    parser.add_argument("--out-dir", type=str, default="")
    args = parser.parse_args()

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail" / "v4_Octagon_Flush_Chamfered_Text"
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_word = "".join(c if c.isalnum() else "_" for c in args.text.strip()) or "Plain"
    downloads_dir = Path.home() / "Downloads"
    dl_copy = str(downloads_dir / f"HypeChain_{safe_word}_Link_v4.stl") if downloads_dir.exists() else ""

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
        print(f"[HypeLink_v4] Launching headless Blender: {blender_exe}")
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        Path(cfg_path).unlink(missing_ok=True)


def oct_pts_2d(half_x: float, half_y: float, corner_c: float, inset_d: float):
    x1 = max(2.0, half_x - inset_d)
    y1 = max(2.0, half_y - inset_d)
    cc = max(0.4, min(min(x1, y1) - 0.8, corner_c - (2.0 - math.sqrt(2.0)) * inset_d))
    return [
        ( x1 - cc, -y1     ),
        ( x1,      -y1 + cc),
        ( x1,       y1 - cc),
        ( x1 - cc,  y1     ),
        (-x1 + cc,  y1     ),
        (-x1,       y1 - cc),
        (-x1,      -y1 + cc),
        (-x1 + cc, -y1     ),
    ]


def make_oct_loft(name: str, hx: float, hy: float, corner_c: float, z_insets: list[tuple[float, float]]):
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for zz, ins in z_insets:
        pts = oct_pts_2d(hx, hy, corner_c, ins)
        loops.append([bm.verts.new((x, y, zz)) for (x, y) in pts])

    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    m = len(loops[0])
    for i in range(len(loops) - 1):
        l0, l1 = loops[i], loops[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def apply_bool(target, tool, operation: str = "DIFFERENCE", keep_tool: bool = False):
    import bpy

    mod = target.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.object = tool
    mod.solver = "MANIFOLD"
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if not keep_tool:
        bpy.data.objects.remove(tool, do_unlink=True)


def build_bridged_pocket_and_letters(
    word: str,
    hx: float,
    hy: float,
    corner_c: float,
    height: float,
    recess_depth: float = 1.35,
    halo_width: float = 0.80,
    both_sides: bool = True,
):
    import bpy
    import bmesh
    import mathutils

    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    max_span_x = 2.0 * (hx - corner_c) - 3.6
    target_h = height - 2.3

    cu = bpy.data.curves.new(name=f"CuV4_{word}", type="FONT")
    cu.body = word
    if font_obj:
        cu.font = font_obj
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 8.0
    cu.space_character = 1.05
    cu.resolution_u = 18

    ob = bpy.data.objects.new(f"WordV4_{word}", cu)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    base_mob = bpy.context.active_object

    verts0 = [v.co.copy() for v in base_mob.data.vertices]
    xs0 = [v.x for v in verts0]
    ys0 = [v.y for v in verts0]
    cx0 = 0.5 * (min(xs0) + max(xs0))
    cy0 = 0.5 * (min(ys0) + max(ys0))
    sx0 = max(1e-3, max(xs0) - min(xs0))
    sy0 = max(1e-3, max(ys0) - min(ys0))

    scale_y = target_h / sy0
    scale_x = min(scale_y, max_span_x / sx0)
    eff_h = sy0 * scale_y

    tbm = bmesh.new()
    tbm.from_mesh(base_mob.data)
    bmesh.ops.remove_doubles(tbm, verts=tbm.verts, dist=1e-4)
    y_in_let = -hy + recess_depth + 0.04
    y_out_let = -hy - 4.0
    for v in tbm.verts:
        v.co = ((v.co.x - cx0) * scale_x, y_in_let, 0.5 * height + (v.co.y - cy0) * scale_y)

    ret = bmesh.ops.extrude_face_region(tbm, geom=list(tbm.faces))
    ext_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
    for v in ext_verts:
        v.co.y = y_out_let
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    bmesh.ops.triangulate(tbm, faces=tbm.faces)
    tbm.to_mesh(base_mob.data)
    tbm.free()

    # Morphological-Closing Bridged Pocket (`dilate(bridge_r + halo_width)` -> `erode(bridge_r)`)
    # clipped cleanly to `Y <= -hy + recess_depth`!
    bridge_r = eff_h * 0.40
    pocket_base = base_mob.copy()
    pocket_base.data = base_mob.data.copy()
    bpy.context.collection.objects.link(pocket_base)
    for v in pocket_base.data.vertices:
        if v.co.y > -hy:
            v.co.y = -hy + recess_depth + 4.5
        else:
            v.co.y = -hy - 6.0
    pocket_base.data.update()

    bpy.context.view_layer.objects.active = pocket_base
    rm1 = pocket_base.modifiers.new("Rem1", "REMESH")
    rm1.mode = "VOXEL"
    rm1.voxel_size = 0.08
    bpy.ops.object.modifier_apply(modifier=rm1.name)

    sm1 = pocket_base.modifiers.new("Sm1", "SMOOTH")
    sm1.factor = 0.5
    sm1.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm1.name)

    d_exp = pocket_base.modifiers.new("Exp", "DISPLACE")
    d_exp.direction = "NORMAL"
    d_exp.strength = bridge_r + halo_width
    d_exp.mid_level = 0.0
    bpy.ops.object.modifier_apply(modifier=d_exp.name)

    rm2 = pocket_base.modifiers.new("Rem2", "REMESH")
    rm2.mode = "VOXEL"
    rm2.voxel_size = 0.08
    bpy.ops.object.modifier_apply(modifier=rm2.name)

    sm2 = pocket_base.modifiers.new("Sm2", "SMOOTH")
    sm2.factor = 0.5
    sm2.iterations = 8
    bpy.ops.object.modifier_apply(modifier=sm2.name)

    for s_i in range(2):
        ds = pocket_base.modifiers.new(f"Shr_{s_i}", "DISPLACE")
        ds.direction = "NORMAL"
        ds.strength = -0.5 * bridge_r
        ds.mid_level = 0.0
        bpy.ops.object.modifier_apply(modifier=ds.name)

        rms = pocket_base.modifiers.new(f"RemS_{s_i}", "REMESH")
        rms.mode = "VOXEL"
        rms.voxel_size = 0.075
        bpy.ops.object.modifier_apply(modifier=rms.name)

        sms = pocket_base.modifiers.new(f"SmS_{s_i}", "SMOOTH")
        sms.factor = 0.5
        sms.iterations = 5
        bpy.ops.object.modifier_apply(modifier=sms.name)

    # Planar-clip pocket back wall strictly to `Y <= -hy + recess_depth`
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, (-hy + recess_depth) - 10.0, 0.5 * height))
    clip_cube = bpy.context.active_object
    clip_cube.scale = (2.4 * hx, 20.0, 3.0 * height)
    bpy.ops.object.transform_apply(scale=True)
    apply_bool(pocket_base, clip_cube, "INTERSECT")

    if both_sides:
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")

        p_back = pocket_base.copy()
        p_back.data = pocket_base.data.copy()
        p_back.data.transform(rot180)
        bpy.context.collection.objects.link(p_back)
        apply_bool(pocket_base, p_back, "UNION")

        l_back = base_mob.copy()
        l_back.data = base_mob.data.copy()
        l_back.data.transform(rot180)
        bpy.context.collection.objects.link(l_back)
        apply_bool(base_mob, l_back, "UNION")

    return pocket_base, base_mob


def create_v4_octagon_flush_link(
    word: str = "HUSTLE",
    both_sides: bool = True,
    length: float = 55.0,
    width: float = 32.4,
    bar_w: float = 7.9,
    height: float = 9.5,
    ch: float = 2.25,
    corner_c: float = 7.2,
    recess_depth: float = 1.25,
    halo_width: float = 0.80,
):
    import bpy
    import bmesh
    from build_hype_chain_link import build_wedge_slit_cutter

    hx = 0.5 * length
    hy = 0.5 * width
    inner_cc = corner_c - 0.9

    outer_obj = make_oct_loft(
        f"OuterV4_{word}",
        hx,
        hy,
        corner_c,
        [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)],
    )
    inner_cutter = make_oct_loft(
        f"InnerV4_{word}",
        hx,
        hy,
        inner_cc,
        [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)],
    )
    apply_bool(outer_obj, inner_cutter, "DIFFERENCE")

    slit_cutter = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
    apply_bool(outer_obj, slit_cutter, "DIFFERENCE")

    if not word:
        return outer_obj, outer_obj, None

    envelope_copy = outer_obj.copy()
    envelope_copy.data = outer_obj.data.copy()
    bpy.context.collection.objects.link(envelope_copy)

    pocket_cutter, raw_letters = build_bridged_pocket_and_letters(
        word, hx, hy, corner_c, height, recess_depth=recess_depth, halo_width=halo_width, both_sides=both_sides
    )

    apply_bool(outer_obj, pocket_cutter, "DIFFERENCE")
    apply_bool(raw_letters, envelope_copy, "INTERSECT")

    body_ren = outer_obj.copy()
    body_ren.data = outer_obj.data.copy()
    bpy.context.collection.objects.link(body_ren)

    letters_ren = raw_letters.copy()
    letters_ren.data = raw_letters.data.copy()
    bpy.context.collection.objects.link(letters_ren)

    apply_bool(outer_obj, raw_letters, "UNION")

    bm = bmesh.new()
    bm.from_mesh(outer_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        if abs(v.co.z) < 1e-4:
            v.co.z = 0.0
    bm.to_mesh(outer_obj.data)
    bm.free()

    return outer_obj, body_ren, letters_ren


def run_inside_blender(cfg_path: str) -> None:
    import bpy
    import bmesh
    import numpy as np

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    out_dir = Path(cfg["out_dir"])
    word = cfg["text"]
    safe_word = cfg["safe_word"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    unified, b_ren, l_ren = create_v4_octagon_flush_link(word, both_sides=cfg["both_sides"])

    bm = bmesh.new()
    bm.from_mesh(unified.data)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    tris = len(bm.faces)
    vol_cm3 = float(bm.calc_volume()) / 1000.0
    bm.free()

    verts = np.empty(len(unified.data.vertices) * 3, dtype=np.float64)
    unified.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    span = verts.max(axis=0) - verts.min(axis=0)

    stl_path = out_dir / f"HypeChain_{safe_word}_Link_v4.stl"
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    bpy.context.view_layer.objects.active = unified
    bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    if cfg.get("downloads_copy"):
        shutil.copy2(stl_path, cfg["downloads_copy"])

    print(
        f"[HypeLink_v4] Saved {stl_path.name}: {tris:,} tris | non-manifold={non_manifold}\n"
        f"              Dims XYZ: {[round(float(d), 2) for d in span]} mm | Vol={vol_cm3:.2f} cm^3 (~{vol_cm3*1.24:.1f}g)"
    )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 920
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("V4World")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.11, 0.125, 0.15, 1.0)
            bg.inputs[1].default_value = 0.90

    def make_mat(name, rgba, rough=0.33):
        mat = bpy.data.materials.new(name)
        if mat.node_tree:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = rgba
                bsdf.inputs["Roughness"].default_value = rough
        return mat

    mat_grey = make_mat("StudioGrey", (0.68, 0.71, 0.75, 1.0), 0.34)
    mat_navy = make_mat("WarriorsNavy", (0.04, 0.085, 0.25, 1.0), 0.34)
    mat_lime = make_mat("WarriorsLime", (0.26, 0.84, 0.08, 1.0), 0.28)

    def assign_mat(ob, mat):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(26.0))

    u1, b1, l1 = create_v4_octagon_flush_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(b1, do_unlink=True)
    bpy.data.objects.remove(l1, do_unlink=True)
    assign_mat(u1, mat_grey)
    u1.scale = (1.16, 1.16, 1.16)
    u1.location = (-37.0, -4.0, 0.0)
    u1.rotation_euler = (math.radians(8.0), math.radians(-5.0), math.radians(22.0))

    u2, b2, l2 = create_v4_octagon_flush_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(u2, do_unlink=True)
    assign_mat(b2, mat_navy)
    assign_mat(l2, mat_lime)
    l2.parent = b2
    b2.location = (36.0, 12.0, 12.0)
    b2.rotation_euler = (math.radians(7.0), math.radians(-4.0), math.radians(25.0))

    u3, b3, l3 = create_v4_octagon_flush_link("WARRIORS", both_sides=True)
    bpy.data.objects.remove(u3, do_unlink=True)
    assign_mat(b3, mat_lime)
    assign_mat(l3, mat_navy)
    l3.parent = b3
    b3.location = (36.0, -16.0, -10.5)
    b3.rotation_euler = (math.radians(7.0), math.radians(-4.0), math.radians(25.0))

    def add_sun(name, energy, color, rot_deg):
        ld = bpy.data.lights.new(name=name, type="SUN")
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "angle"):
            ld.angle = math.radians(7.0)
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("Key", 3.5, (1.0, 0.99, 0.96), (50.0, -24.0, 28.0))
    add_sun("Fill", 1.3, (0.88, 0.94, 1.0), (66.0, 24.0, -36.0))
    add_sun("Rim", 1.9, (1.0, 1.0, 1.0), (-40.0, 0.0, 175.0))

    cam_d = bpy.data.cameras.new("V4Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 142.0
    cam = bpy.data.objects.new("V4Cam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -145.0, 74.0)
    cam.rotation_euler = (math.radians(64.0), 0.0, 0.0)
    scene.camera = cam

    out_png = out_dir / "v4_Octagon_Flush_Chamfered_Preview.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[HypeLink_v4] Rendered v4 Preview: {out_png}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
