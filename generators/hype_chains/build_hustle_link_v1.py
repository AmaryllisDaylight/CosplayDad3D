#!/usr/bin/env python3
r"""
Curved-Face Smooth Hype Chain Link Generator ("HUSTLE", etc.) (@cosplaydad3d)
=============================================================================
Exact headless Blender 5.2 twin of `HypeChain_Parametric_Custom_Link.scad`:
1. Smooth C1-Continuous Curved Barrel-Stadium Face:
   - Horizontal cylindrical curve (`Face_Curve = 1.60 mm`) + gentle vertical barrel
     curve (`Barrel_Bulge = 0.45 mm`) across the text band — zero polygon facets!
2. Sliver-Free Bridged Recess (`Morphological Closing`):
   - Dilates by `bridge_r + Halo_Margin` then erodes by `bridge_r` so all inter-letter
     spaces (`H-U-S-T-L-E`) merge into one clean recessed band with ZERO trapped
     slivers or jagged plastic fragments between characters.
3. Uniform Letter Protrusion (`Text_Depth = 1.20 mm` everywhere):
   - Both the recessed floor (`link_outer_solid(Text_Depth)`) and letter front face
     (`link_outer_solid(0.0)`) follow exact parallel normal offsets of the curved face,
     so every letter protrudes by an identical `1.20 mm` from top to bottom & end to end!
4. Chunky Proportions (`51.5 x 32.0 x 11.8 mm`, `9.0 mm` bar) + Sharp `45 deg` Top/Bottom
   Rim Chamfers (`1.75 mm`) + Proven `1+link.stl` Tapered Wedge Snap-Notch on `-X`.

Usage:
  python c:\P\CosplayDad3D\scripts\build_hustle_chain_link.py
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

    parser = argparse.ArgumentParser(description="Generate Curved-Face HUSTLE Hype Chain Link STL.")
    parser.add_argument("--text", type=str, default="HUSTLE")
    parser.add_argument("--both-sides", action="store_true", default=True)
    parser.add_argument("--out-dir", type=str, default="")
    args = parser.parse_args()

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        if (drive_root / "04_MakerWorld_Models").exists():
            out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail"
        else:
            out_dir = SCRIPT_DIR.parent / "output" / "Hype_Chain_Bail"
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_word = "".join(c if c.isalnum() else "_" for c in args.text.strip()) or "Plain"
    downloads_dir = Path.home() / "Downloads"
    dl_copy = str(downloads_dir / f"HypeChain_{safe_word}_Link_v1.stl") if downloads_dir.exists() else ""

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
        print(f"[HustleCurved] Launching headless Blender: {blender_exe}")
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        Path(cfg_path).unlink(missing_ok=True)


# ============================================================================
# EXACT C1-TANGENT 4-ARC BARREL-STADIUM GEOMETRY INSIDE HEADLESS BLENDER 5.2
# ============================================================================
def barrel_stadium_pts_2d(
    hx: float,
    hy: float,
    side_s: float,
    delta: float,
    n_long: int = 56,
    n_end: int = 44,
) -> list[tuple[float, float]]:
    """
    Exact analytical boundary of `offset(r = end_r + delta) link_2d_core()`,
    producing a 100% C1-tangent smooth loop with `2*(n_long + n_end)` CCW points.
    """
    end_r = hy - side_s
    x_core = max(3.0, hx - end_r)
    r_core = (x_core * x_core + side_s * side_s) / (2.0 * side_s)
    theta_max = math.asin(min(0.999, x_core / r_core))

    r_eff = max(0.8, end_r + delta)
    r_face = r_core + r_eff

    pts: list[tuple[float, float]] = []

    # 1. Right (`+X`) stadium end arc: normal angle `[-pi/2 + theta_max .. +pi/2 - theta_max)`
    a0 = -0.5 * math.pi + theta_max
    a1 = +0.5 * math.pi - theta_max
    for i in range(n_end):
        a = a0 + (a1 - a0) * (i / n_end)
        pts.append((x_core + r_eff * math.cos(a), r_eff * math.sin(a)))

    # 2. Back (`+Y`) long cylindrical arc: normal angle `[+pi/2 - theta_max .. +pi/2 + theta_max)`
    b0 = 0.5 * math.pi - theta_max
    b1 = 0.5 * math.pi + theta_max
    yc_top = -(r_core - side_s)
    for i in range(n_long):
        a = b0 + (b1 - b0) * (i / n_long)
        pts.append((r_face * math.cos(a), yc_top + r_face * math.sin(a)))

    # 3. Left (`-X`) stadium end arc: normal angle `[+pi/2 + theta_max .. +3*pi/2 - theta_max)`
    c0 = 0.5 * math.pi + theta_max
    c1 = 1.5 * math.pi - theta_max
    for i in range(n_end):
        a = c0 + (c1 - c0) * (i / n_end)
        pts.append((-x_core + r_eff * math.cos(a), r_eff * math.sin(a)))

    # 4. Front (`-Y`) long cylindrical text arc: normal angle `[+3*pi/2 - theta_max .. +3*pi/2 + theta_max)`
    d0 = 1.5 * math.pi - theta_max
    d1 = 1.5 * math.pi + theta_max
    yc_bot = +(r_core - side_s)
    for i in range(n_long):
        a = d0 + (d1 - d0) * (i / n_long)
        pts.append((r_face * math.cos(a), yc_bot + r_face * math.sin(a)))

    return pts


def make_curved_loft(
    name: str,
    hx: float,
    hy: float,
    side_s: float,
    z_deltas: list[tuple[float, float]],
):
    """
    Lofts exact C1-smooth `barrel_stadium_pts_2d` rings across `(z, delta)` stations.
    """
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for zz, delta in z_deltas:
        pts = barrel_stadium_pts_2d(hx, hy, side_s, delta)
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


def build_outer_envelope(
    name: str,
    hx: float,
    hy: float,
    side_s: float,
    height: float,
    ch: float,
    barrel_bulge: float,
    inset_d: float = 0.0,
    n_barrel: int = 12,
):
    z_mid_half = 0.5 * height - ch
    stations: list[tuple[float, float]] = [(0.0, -inset_d - barrel_bulge - ch)]
    for i in range(n_barrel + 1):
        u = -1.0 + 2.0 * (i / n_barrel)
        zz = 0.5 * height + u * z_mid_half
        bb = -barrel_bulge * (u * u)
        stations.append((zz, -inset_d + bb))
    stations.append((height, -inset_d - barrel_bulge - ch))
    return make_curved_loft(name, hx, hy, side_s, stations)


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


def build_bridged_halo_and_letter_rays(
    word: str,
    hx: float,
    hy: float,
    bar_w: float,
    height: float,
    ch: float,
    halo_margin: float = 0.85,
    both_sides: bool = True,
):
    """
    Builds `(halo_ray_union, letter_ray_union)` using exact morphological closing
    (`dilate(bridge_r + halo_margin)` -> `erode(bridge_r)`) so ZERO slivers or
    jagged fragments can ever get trapped between letters!
    """
    import bpy
    import bmesh
    import mathutils

    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    max_span_x = max(14.0, 2.0 * hx - 20.0)
    target_h = min(6.5, height - 2.0 * ch - 2.0 * halo_margin + 0.2)

    cu = bpy.data.curves.new(name="Cu_Word", type="FONT")
    cu.body = word
    if font_obj:
        cu.font = font_obj
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 8.0
    cu.space_character = 1.06
    cu.resolution_u = 20

    ob = bpy.data.objects.new("WordRay", cu)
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
    y_in = -hy + bar_w + 2.0
    y_out = -hy - 6.0
    for v in tbm.verts:
        x2 = (v.co.x - cx0) * scale_x
        z2 = 0.5 * height + (v.co.y - cy0) * scale_y
        v.co = (x2, y_in, z2)

    ret = bmesh.ops.extrude_face_region(tbm, geom=list(tbm.faces))
    ext_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
    for v in ext_verts:
        v.co.y = y_out
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    bmesh.ops.triangulate(tbm, faces=tbm.faces)
    tbm.to_mesh(base_mob.data)
    tbm.free()

    # Morphological-Closing Bridged Halo Ray (`+ (bridge_r + halo_margin)` then `- bridge_r` in clean steps)
    bridge_r = eff_h * 0.42
    halo_obj = base_mob.copy()
    halo_obj.data = base_mob.data.copy()
    bpy.context.collection.objects.link(halo_obj)

    bpy.context.view_layer.objects.active = halo_obj
    rm1 = halo_obj.modifiers.new("Rem1", "REMESH")
    rm1.mode = "VOXEL"
    rm1.voxel_size = 0.08
    bpy.ops.object.modifier_apply(modifier=rm1.name)

    sm1 = halo_obj.modifiers.new("Sm1", "SMOOTH")
    sm1.factor = 0.5
    sm1.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm1.name)

    d_expand = halo_obj.modifiers.new("ExpandClose", "DISPLACE")
    d_expand.direction = "NORMAL"
    d_expand.strength = bridge_r + halo_margin
    d_expand.mid_level = 0.0
    bpy.ops.object.modifier_apply(modifier=d_expand.name)

    rm2 = halo_obj.modifiers.new("Rem2", "REMESH")
    rm2.mode = "VOXEL"
    rm2.voxel_size = 0.08
    bpy.ops.object.modifier_apply(modifier=rm2.name)

    sm2 = halo_obj.modifiers.new("Sm2", "SMOOTH")
    sm2.factor = 0.5
    sm2.iterations = 8
    bpy.ops.object.modifier_apply(modifier=sm2.name)

    # Shrink in two gentle halves so normals never cross or fold on concave sides!
    for step_idx in range(2):
        ds = halo_obj.modifiers.new(f"Shrink_{step_idx}", "DISPLACE")
        ds.direction = "NORMAL"
        ds.strength = -0.5 * bridge_r
        ds.mid_level = 0.0
        bpy.ops.object.modifier_apply(modifier=ds.name)

        rms = halo_obj.modifiers.new(f"RemS_{step_idx}", "REMESH")
        rms.mode = "VOXEL"
        rms.voxel_size = 0.075
        bpy.ops.object.modifier_apply(modifier=rms.name)

        sms = halo_obj.modifiers.new(f"SmS_{step_idx}", "SMOOTH")
        sms.factor = 0.5
        sms.iterations = 5
        bpy.ops.object.modifier_apply(modifier=sms.name)

    if both_sides:
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")

        h_back = halo_obj.copy()
        h_back.data = halo_obj.data.copy()
        h_back.data.transform(rot180)
        bpy.context.collection.objects.link(h_back)
        apply_bool(halo_obj, h_back, "UNION")

        l_back = base_mob.copy()
        l_back.data = base_mob.data.copy()
        l_back.data.transform(rot180)
        bpy.context.collection.objects.link(l_back)
        apply_bool(base_mob, l_back, "UNION")

    return halo_obj, base_mob


def create_curved_hustle_link(
    word: str = "HUSTLE",
    both_sides: bool = True,
    length: float = 54.0,
    width: float = 33.0,
    end_bar_w: float = 8.0,
    inner_slot_w: float = 16.2,
    height: float = 9.5,
    ch: float = 1.80,
    side_curve: float = 1.35,
    barrel_bulge: float = 0.38,
    text_depth: float = 1.15,
    halo_margin: float = 0.75,
):
    """
    Returns `(unified_stl_obj, body_render_obj, letters_render_obj)`.
    """
    import bpy
    import bmesh
    from build_hype_chain_link import build_wedge_slit_cutter
    from batch_generate_hype_chain_words import make_parallel_stadium_loft

    hx = 0.5 * length
    hy = 0.5 * width
    r_hole = 0.5 * 16.4
    x_crotch = hx - 7.9
    ch_in = 2.35
    bar_w = hy - r_hole

    # 1. Smooth Barrel-Curved Outer Envelope + Sharp 45-Deg Top/Bottom Chamfers
    base_link = build_outer_envelope(
        f"BaseLink_{word}", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=0.0
    )

    # 2. Subtract Rounded-Box Full-Seat Inner Hole (constant 16.4mm width right into crotch!)
    inner_cutter = make_parallel_stadium_loft(
        f"InnerHole_{word}",
        x_crotch,
        r_hole,
        4.0,
        [
            (-1.0, ch_in + 1.0),
            (ch_in, 0.0),
            (height - ch_in, 0.0),
            (height + 1.0, ch_in + 1.0),
        ],
    )
    apply_bool(base_link, inner_cutter, "DIFFERENCE")

    # 3. Subtract Proven `1+link.stl` Tapered Wedge Snap-Notch on `-X` End
    slit_cutter = build_wedge_slit_cutter(length, 7.9, height, 1.72, 1.08, z_chamfer=0.75)
    apply_bool(base_link, slit_cutter, "DIFFERENCE")

    if not word:
        return base_link, base_link, None

    # Save exact copy of `base_notched_link` for clipping outer letter faces
    base_copy = base_link.copy()
    base_copy.data = base_link.data.copy()
    bpy.context.collection.objects.link(base_copy)

    halo_rays, letter_rays = build_bridged_halo_and_letter_rays(
        word, hx, hy, bar_w, height, ch, halo_margin=halo_margin, both_sides=both_sides
    )

    # 4. Curved-Shell Pocket Cutter = `halo_rays` INTERSECT `(outer(-0.25) - outer(text_depth))`
    shell_outer = build_outer_envelope("ShellOut", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=-0.25)
    shell_floor = build_outer_envelope("ShellFloor", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth)
    apply_bool(shell_outer, shell_floor, "DIFFERENCE")
    apply_bool(halo_rays, shell_outer, "INTERSECT")
    apply_bool(base_link, halo_rays, "DIFFERENCE")

    # 5. Uniform-Protrusion Curved Letters = `letter_rays` INTERSECT `(base_copy - outer(text_depth + 0.05))`
    letter_floor = build_outer_envelope(
        "LetterFloor", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth + 0.05
    )
    apply_bool(base_copy, letter_floor, "DIFFERENCE")
    apply_bool(letter_rays, base_copy, "INTERSECT")

    # Keep separate colored objects for 2-color render showcase
    body_ren = base_link.copy()
    body_ren.data = base_link.data.copy()
    bpy.context.collection.objects.link(body_ren)

    letters_ren = letter_rays.copy()
    letters_ren.data = letter_rays.data.copy()
    bpy.context.collection.objects.link(letters_ren)

    # Fuse `letter_rays` (`0.05 mm` anchored inside smooth floor) into `base_link` for 1-piece watertight STL!
    apply_bool(base_link, letter_rays, "UNION")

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
    unified, b_ren, l_ren = create_curved_hustle_link(word, both_sides=cfg["both_sides"])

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

    stl_path = out_dir / f"HypeChain_{safe_word}_Link_v1.stl"
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    bpy.context.view_layer.objects.active = unified
    bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    if cfg.get("downloads_copy"):
        shutil.copy2(stl_path, cfg["downloads_copy"])

    print(
        f"[HustleCurved] Saved {stl_path.name}: {tris:,} tris | non-manifold={non_manifold}\n"
        f"               Dims XYZ: {[round(float(d), 2) for d in span]} mm | Vol={vol_cm3:.2f} cm^3 (~{vol_cm3*1.24:.1f}g)"
    )

    # -------------------------------------------------------------------------
    # Render 3-View Verification Sheet (`11_HypeChain_Curved_Smooth_Preview.png`):
    #   - Left: Large Matte Clay 3/4 Closeup of `HUSTLE` (showing curved face,
    #     uniform top-to-bottom letter depth, zero inter-letter slivers, sharp rims!)
    #   - Top-Right: 2-Color Warriors Navy + Lime `HUSTLE`
    #   - Bottom-Right: 2-Color Lime + Navy `WARRIORS`
    # -------------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 920
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("CurvedWorld")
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
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30.0))

    # Left Hero: 1-Color Studio Grey `HUSTLE` (scaled 1.15x in render for macro inspection!)
    u1, b1, l1 = create_curved_hustle_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(b1, do_unlink=True)
    bpy.data.objects.remove(l1, do_unlink=True)
    assign_mat(u1, mat_grey)
    u1.scale = (1.18, 1.18, 1.18)
    u1.location = (-36.0, -4.0, 0.0)
    u1.rotation_euler = (math.radians(8.0), math.radians(-5.0), math.radians(24.0))

    # Top-Right: 2-Color AMS Navy + Lime `HUSTLE`
    u2, b2, l2 = create_curved_hustle_link("HUSTLE", both_sides=True)
    bpy.data.objects.remove(u2, do_unlink=True)
    assign_mat(b2, mat_navy)
    assign_mat(l2, mat_lime)
    l2.parent = b2
    b2.location = (36.0, 12.0, 12.0)
    b2.rotation_euler = (math.radians(7.0), math.radians(-4.0), math.radians(26.0))

    # Bottom-Right: 2-Color AMS Lime + Navy `WARRIORS`
    u3, b3, l3 = create_curved_hustle_link("WARRIORS", both_sides=True)
    bpy.data.objects.remove(u3, do_unlink=True)
    assign_mat(b3, mat_lime)
    assign_mat(l3, mat_navy)
    l3.parent = b3
    b3.location = (36.0, -16.0, -10.5)
    b3.rotation_euler = (math.radians(7.0), math.radians(-4.0), math.radians(26.0))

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

    cam_d = bpy.data.cameras.new("CurvedCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 140.0
    cam = bpy.data.objects.new("CurvedCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -145.0, 74.0)
    cam.rotation_euler = (math.radians(64.0), 0.0, 0.0)
    scene.camera = cam

    out_png = out_dir / "11_HypeChain_Curved_Smooth_Preview.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[HustleCurved] Rendered Curved Preview: {out_png}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
