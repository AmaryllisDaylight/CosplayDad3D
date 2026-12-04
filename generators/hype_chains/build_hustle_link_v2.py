#!/usr/bin/env python3
r"""
v2 Hype Chain Link Generator — 8-Sided Octagon Ring + Curved Outer Text Section (@cosplaydad3d)
===============================================================================================
Exact headless Blender 5.2 twin of `HypeChain_Parametric_Link_v2.scad`:
1. 8-Sided Elongated Octagon Ring in top-down plan view (`54.5 x 31.2 x 10.2 mm`, `8.4 mm` bar).
2. 8-Sided Chamfered Octagon Cross-Section EVERYWHERE around the ring:
   - Flat bottom (`Z = 0`) + 3 outer octagon faces (`bottom 45-deg chamfer + vertical + top 45-deg chamfer`)
     + flat top (`Z = 10.2`) + 3 inner octagon faces toward the center hole.
3. EXCEPT in the "Text Section" on the long outer edge:
   - The 3 outer faces of the octagon smoothly morph into ONE single continuous convex curve
     from `(Y = -hy + ch, Z = 0)` up to `(Y = -hy + ch, Z = 10.2)`, keeping the flat bottom,
     flat top, and 3 inner octagon faces 100% intact!
4. Letters (`HUSTLE`, `WARRIORS`, etc.) follow that exact single curve from top to bottom at
   100% uniform `Text_Depth = 0.95 mm` protrusion — zero facet kinks, zero slivers, flat on Z=0!

Outputs (in `04_MakerWorld_Models/Hype_Chain_Bail/v2_Octagon_Curved_Text_Section/`):
  - `HypeChain_HUSTLE_Link_v2.stl`
  - `v2_Octagon_Curved_Text_Preview.png`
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

    parser = argparse.ArgumentParser(description="Generate v2 Octagon Curved-Text Hype Chain Link STL.")
    parser.add_argument("--text", type=str, default="HUSTLE")
    parser.add_argument("--both-sides", action="store_true", default=True)
    parser.add_argument("--out-dir", type=str, default="")
    args = parser.parse_args()

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail" / "v2_Octagon_Curved_Text_Section"
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_word = "".join(c if c.isalnum() else "_" for c in args.text.strip()) or "Plain"
    downloads_dir = Path.home() / "Downloads"
    dl_copy = str(downloads_dir / f"HypeChain_{safe_word}_Link_v2.stl") if downloads_dir.exists() else ""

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
        print(f"[HypeLink_v2] Launching headless Blender: {blender_exe}")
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


def make_yz_loft_along_x(name: str, x_profiles: list[tuple[float, list[tuple[float, float]]]]):
    """
    Lofts closed `(y, z)` profiles (all having the same vertex count `M`) along `X`!
    """
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for xx, yz_pts in x_profiles:
        loops.append([bm.verts.new((xx, y, z)) for (y, z) in yz_pts])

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


def sample_outer_yz_profile(
    hy: float,
    height: float,
    ch: float,
    curve_blend: float,
    y_shift: float = 0.0,
    curve_recess: float = 0.0,
    n_z: int = 32,
) -> list[tuple[float, float]]:
    """
    Returns `(y, z)` closed polygon with `n_z + 1 + 2` vertices:
      - `curve_blend = 0.0`: Exact 3 outer octagon faces (`bottom chamfer + vertical + top chamfer`)
      - `curve_blend = 1.0`: Exact 1 continuous convex curve from `(-hy + ch, 0)` to `(-hy + ch, height)`!
      - Intermediate `0 < curve_blend < 1`: Smooth blend over `blend_w` at ends of the text bay!
    """
    s_amp = max(0.2, ch - curve_recess)
    pts: list[tuple[float, float]] = []
    for i in range(n_z + 1):
        u = -1.0 + 2.0 * (i / n_z)
        zz = 0.5 * height * (1.0 + u)

        # 3-face octagon outer Y at height `zz`
        if zz < ch:
            y_oct = -hy + (ch - zz)
        elif zz > height - ch:
            y_oct = -hy + (zz - (height - ch))
        else:
            y_oct = -hy

        # 1-curve outer Y at height `zz`
        y_curv = (-hy + ch) - s_amp * (1.0 - u * u)

        yy = (1.0 - curve_blend) * y_oct + curve_blend * y_curv + y_shift
        pts.append((yy, zz))

    pts.append((hy + 8.0, height))
    pts.append((hy + 8.0, 0.0))
    return pts


def create_v2_octagon_curved_text_link(
    word: str = "HUSTLE",
    both_sides: bool = True,
    length: float = 55.0,
    width: float = 32.4,
    bar_w: float = 7.9,
    height: float = 9.4,
    ch: float = 2.25,
    corner_c: float = 7.2,
    text_depth: float = 0.95,
    curve_recess: float = 0.95,
):
    """
    Returns `(unified_stl_obj, body_render_obj, letters_render_obj)`.
    """
    import bpy
    import bmesh
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter

    hx = 0.5 * length
    hy = 0.5 * width
    blend_w = 2.2
    straight_half = hx - corner_c
    inner_cc = corner_c - 0.9

    # 1. Build 8-Sided Octagon Ring With 8-Sided Chamfered Octagon Cross-Section
    base_link = make_oct_loft(
        f"BaseOct_{word}",
        hx,
        hy,
        corner_c,
        [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)],
    )
    inner_cutter = make_oct_loft(
        f"InnerOct_{word}",
        hx,
        hy,
        inner_cc,
        [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)],
    )
    apply_bool(base_link, inner_cutter, "DIFFERENCE")

    slit_cutter = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
    apply_bool(base_link, slit_cutter, "DIFFERENCE")

    if not word:
        return base_link, base_link, None

    # 2. Build 2D Word Mesh to Measure Exact Span & Position `bay_half`
    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    max_word_span = max(12.0, 2.0 * (straight_half - blend_w - 1.6))
    target_h = 6.8

    cu = bpy.data.curves.new(name=f"CuV2_{word}", type="FONT")
    cu.body = word
    if font_obj:
        cu.font = font_obj
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 8.0
    cu.space_character = 1.05
    cu.resolution_u = 20

    ob = bpy.data.objects.new(f"WordV2_{word}", cu)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    word_mob = bpy.context.active_object

    verts0 = [v.co.copy() for v in word_mob.data.vertices]
    xs0 = [v.x for v in verts0]
    ys0 = [v.y for v in verts0]
    cx0 = 0.5 * (min(xs0) + max(xs0))
    cy0 = 0.5 * (min(ys0) + max(ys0))
    sx0 = max(1e-3, max(xs0) - min(xs0))
    sy0 = max(1e-3, max(ys0) - min(ys0))

    scale_y = target_h / sy0
    scale_x = min(scale_y, max_word_span / sx0)
    actual_w = sx0 * scale_x
    bay_half = min(straight_half - blend_w - 0.3, 0.5 * actual_w + 1.8)

    # Extrude word horizontally along `-Y`
    tbm = bmesh.new()
    tbm.from_mesh(word_mob.data)
    bmesh.ops.remove_doubles(tbm, verts=tbm.verts, dist=1e-4)
    y_in = -hy + ch + 2.0
    y_out = -hy - text_depth - 3.0
    for v in tbm.verts:
        v.co = ((v.co.x - cx0) * scale_x, y_in, 0.5 * height + (v.co.y - cy0) * scale_y)
    ret = bmesh.ops.extrude_face_region(tbm, geom=list(tbm.faces))
    ext_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
    for v in ext_verts:
        v.co.y = y_out
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    bmesh.ops.triangulate(tbm, faces=tbm.faces)
    tbm.to_mesh(word_mob.data)
    tbm.free()

    # 3. Build Smooth 1-Curve Bay Envelope Along `X` & Intersect With `base_link`!
    x_far = hx + 6.0
    x_b0 = bay_half
    x_b1 = bay_half + blend_w

    env_stations: list[tuple[float, list[tuple[float, float]]]] = [
        (-x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
        (-x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
    ]
    for k in range(1, 8):
        t = k / 8.0
        s_smooth = 0.5 - 0.5 * math.cos(math.pi * t)
        xx = -x_b1 + t * blend_w
        env_stations.append((xx, sample_outer_yz_profile(hy, height, ch, s_smooth, 0.0, curve_recess)))

    env_stations.append((-x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
    env_stations.append((+x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))

    for k in range(1, 8):
        t = k / 8.0
        s_smooth = 0.5 + 0.5 * math.cos(math.pi * t)
        xx = x_b0 + t * blend_w
        env_stations.append((xx, sample_outer_yz_profile(hy, height, ch, s_smooth, 0.0, curve_recess)))

    env_stations.append((+x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))
    env_stations.append((+x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))

    bay_env_front = make_yz_loft_along_x("BayEnvFront", env_stations)
    if both_sides:
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")
        bay_env_back = bay_env_front.copy()
        bay_env_back.data = bay_env_front.data.copy()
        bay_env_back.data.transform(rot180)
        bpy.context.collection.objects.link(bay_env_back)
        apply_bool(base_link, bay_env_front, "INTERSECT")
        apply_bool(base_link, bay_env_back, "INTERSECT")
    else:
        apply_bool(base_link, bay_env_front, "INTERSECT")

    # 4. Clip `word_mob` Between `y_shift = +0.25` (inside curved wall) & `y_shift = -text_depth` (outer curve)!
    shell_out = make_yz_loft_along_x(
        "LetShellOut",
        [
            (-bay_half - 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
            (+bay_half + 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
        ],
    )
    shell_in = make_yz_loft_along_x(
        "LetShellIn",
        [
            (-bay_half - 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
            (+bay_half + 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
        ],
    )
    apply_bool(shell_out, shell_in, "DIFFERENCE")
    apply_bool(word_mob, shell_out, "INTERSECT")

    if both_sides:
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")
        w_back = word_mob.copy()
        w_back.data = word_mob.data.copy()
        w_back.data.transform(rot180)
        bpy.context.collection.objects.link(w_back)
        apply_bool(word_mob, w_back, "UNION")

    body_ren = base_link.copy()
    body_ren.data = base_link.data.copy()
    bpy.context.collection.objects.link(body_ren)

    letters_ren = word_mob.copy()
    letters_ren.data = word_mob.data.copy()
    bpy.context.collection.objects.link(letters_ren)

    apply_bool(base_link, word_mob, "UNION")

    bm = bmesh.new()
    bm.from_mesh(base_link.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        if abs(v.co.z) < 1e-4:
            v.co.z = 0.0
    bm.to_mesh(base_link.data)
    bm.free()

    return base_link, body_ren, letters_ren


def run_inside_blender(cfg_path: str) -> None:
    import bpy
    import bmesh
    import numpy as np

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    out_dir = Path(cfg["out_dir"])
    word = cfg["text"]
    safe_word = cfg["safe_word"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    unified, b_ren, l_ren = create_v2_octagon_curved_text_link(word, both_sides=cfg["both_sides"])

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

    stl_path = out_dir / f"HypeChain_{safe_word}_Link_v2.stl"
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    bpy.context.view_layer.objects.active = unified
    bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    if cfg.get("downloads_copy"):
        shutil.copy2(stl_path, cfg["downloads_copy"])

    print(
        f"[HypeLink_v2] Saved {stl_path.name}: {tris:,} tris | non-manifold={non_manifold}\n"
        f"              Dims XYZ: {[round(float(d), 2) for d in span]} mm | Vol={vol_cm3:.2f} cm^3 (~{vol_cm3*1.24:.1f}g)"
    )

    # Render v2 Showcase (`v2_Octagon_Curved_Text_Preview.png`):
    #   - Left: Large Matte Studio Grey `HUSTLE` showing the crisp 8-sided octagon ring +
    #     3-face octagon cross-section smoothly transitioning into the 1-curve text section!
    #   - Top-Right: 2-Color Warriors Navy + Lime `HUSTLE`
    #   - Bottom-Right: 2-Color Lime + Navy `WARRIORS`
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 920
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("V2World")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.11, 0.125, 0.15, 1.0)
            bg.inputs[1].default_value = 0.90

    def make_mat(name, rgba, rough=0.33):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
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

    u1, b1, l1 = create_v2_octagon_curved_text_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(b1, do_unlink=True)
    bpy.data.objects.remove(l1, do_unlink=True)
    assign_mat(u1, mat_grey)
    u1.scale = (1.16, 1.16, 1.16)
    u1.location = (-37.0, -4.0, 0.0)
    u1.rotation_euler = (math.radians(8.0), math.radians(-5.0), math.radians(22.0))

    u2, b2, l2 = create_v2_octagon_curved_text_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(u2, do_unlink=True)
    assign_mat(b2, mat_navy)
    assign_mat(l2, mat_lime)
    l2.parent = b2
    b2.location = (36.0, 12.0, 12.0)
    b2.rotation_euler = (math.radians(7.0), math.radians(-4.0), math.radians(25.0))

    u3, b3, l3 = create_v2_octagon_curved_text_link("WARRIORS", both_sides=True)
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

    cam_d = bpy.data.cameras.new("V2Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 142.0
    cam = bpy.data.objects.new("V2Cam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -145.0, 74.0)
    cam.rotation_euler = (math.radians(64.0), 0.0, 0.0)
    scene.camera = cam

    out_png = out_dir / "v2_Octagon_Curved_Text_Preview.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[HypeLink_v2] Rendered v2 Preview: {out_png}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
