#!/usr/bin/env python3
r"""
Studio 2-Color MakerWorld Render Generator (@cosplaydad3d)
==========================================================
Renders high-resolution 2-color AMS studio images using the exact upgraded
full-seating geometries (`v1`, `v2`, `v4`):
  1. `01_Compare_v1_v2_v4_MVP_2Color.png` — Side-by-side `v1`, `v2`, `v4` "MVP"
  2. `02_v1_BEAST_MVP_LEGEND_Showcase_2Color.png` — `v1` Trio ("BEAST", "MVP", "LEGEND")
  3. `03_v1_MVP_Solo_2Color.png` — Solo `v1` "MVP"
  4. `04_v2_MVP_Solo_2Color.png` — Solo `v2` "MVP"
  5. `05_v4_MVP_Solo_2Color.png` — Solo `v4` "MVP"
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    drive_root = find_drive_root()
    bail_root = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail"
    out_dir = bail_root / "MakerWorld_Renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "-b",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--out-dir",
        str(out_dir),
    ]
    print(f"[RenderStudio] Launching headless Blender: {blender_exe}")
    res = subprocess.run(cmd, check=True)

    # Stamp clean version titles above v1, v2, v4 on the 3-up comparison image
    try:
        from PIL import Image, ImageDraw, ImageFont
        cmp_p = out_dir / "01_Compare_v1_v2_v4_MVP_2Color.png"
        im = Image.open(cmp_p).convert("RGBA")
        dr = ImageDraw.Draw(im)
        try:
            fnt_big = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 44)
            fnt_sub = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 26)
        except Exception:
            fnt_big = ImageFont.load_default()
            fnt_sub = fnt_big

        w_im, _ = im.size
        cols = [
            (int(w_im * 0.185), "v1", "Curved Stadium"),
            (int(w_im * 0.500), "v2", "Octagon + Curved Text Bay"),
            (int(w_im * 0.815), "v4", "Octagon Flush Chamfered"),
        ]
        for cx, t1, t2 in cols:
            dr.text((cx, 130), t1, fill=(115, 235, 65, 255), font=fnt_big, anchor="mm")
            dr.text((cx, 176), t2, fill=(225, 232, 245, 255), font=fnt_sub, anchor="mm")
        im.convert("RGB").save(cmp_p, quality=95)
    except Exception as exc:
        print(f"[RenderStudio] Note: label overlay skipped ({exc})")

    # Copy individual & showcase renders into version folders + Downloads\HypeChain_Renders
    dl_renders = Path.home() / "Downloads" / "HypeChain_Renders"
    dl_renders.mkdir(parents=True, exist_ok=True)
    for png in out_dir.glob("*.png"):
        shutil.copy2(png, dl_renders / png.name)

    shutil.copy2(out_dir / "02_v1_BEAST_MVP_LEGEND_Showcase_2Color.png", bail_root / "v1_Curved_Stadium_Link" / "v1_BEAST_MVP_LEGEND_Showcase.png")
    shutil.copy2(out_dir / "03_v1_MVP_Solo_2Color.png", bail_root / "v1_Curved_Stadium_Link" / "v1_MVP_2Color.png")
    shutil.copy2(out_dir / "04_v2_MVP_Solo_2Color.png", bail_root / "v2_Octagon_Curved_Text_Section" / "v2_MVP_2Color.png")
    shutil.copy2(out_dir / "05_v4_MVP_Solo_2Color.png", bail_root / "v4_Octagon_Flush_Chamfered_Text" / "v4_MVP_2Color.png")
    return res.returncode


def build_two_color_pair(ver: str, word_txt: str, font_obj):
    """
    Builds exact `(body_obj, letters_obj)` for `ver` in `["v1", "v2", "v4"]` using our
    clean 2D Euclidean morphological-closing contours and upgraded full-seat inner tracks.
    """
    import bpy
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter
    from build_hustle_link_v1 import build_outer_envelope
    from build_hustle_link_v2 import apply_bool, make_oct_loft, make_yz_loft_along_x, sample_outer_yz_profile
    from batch_generate_hype_chain_words import (
        clone_obj,
        make_parallel_stadium_loft,
        make_word_and_bridged_halo_fast,
    )

    if ver == "v1":
        length, width, end_bar_w, inner_slot_w, height, ch, ch_in = 54.0, 33.0, 7.9, 16.4, 9.5, 1.80, 2.35
        side_curve, barrel_bulge, text_depth, halo_margin = 1.35, 0.38, 1.15, 0.75
        hx, hy = 0.5 * length, 0.5 * width
        r_hole = 0.5 * inner_slot_w
        x_crotch = hx - end_bar_w
        bar_w = hy - r_hole
        max_span_x = 2.0 * hx - 20.0
        target_h = min(5.8, height - 2.0 * ch - 2.0 * halo_margin + 0.3)

        body = build_outer_envelope(f"Body_{ver}_{word_txt}", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=0.0)
        in_cut = make_parallel_stadium_loft(
            "InCut",
            x_crotch,
            r_hole,
            4.0,
            [(-1.0, ch_in + 1.0), (ch_in, 0.0), (height - ch_in, 0.0), (height + 1.0, ch_in + 1.0)],
        )
        apply_bool(body, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, end_bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(body, slit, "DIFFERENCE")

        let_shell = clone_obj(body, "LetShell")
        fl_let = build_outer_envelope("FlLet", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth + 0.02)
        apply_bool(let_shell, fl_let, "DIFFERENCE")

        pocket_shell = build_outer_envelope("PocketShell", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=-0.25)
        fl_pocket = build_outer_envelope("FlPocket", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth)
        apply_bool(pocket_shell, fl_pocket, "DIFFERENCE")

        halo_ray, let_ray, _ = make_word_and_bridged_halo_fast(
            word_txt,
            font_obj,
            max_span_x,
            target_h,
            0.5 * height,
            y_in_let=-hy + bar_w + 1.5,
            y_out_let=-hy - 5.0,
            y_in_halo=-hy + bar_w + 1.5,
            y_out_halo=-hy - 5.0,
            halo_margin=halo_margin,
            need_halo=True,
            both_sides=True,
        )
        apply_bool(halo_ray, pocket_shell, "INTERSECT")
        apply_bool(body, halo_ray, "DIFFERENCE")
        apply_bool(let_ray, let_shell, "INTERSECT")
        return body, let_ray

    elif ver == "v2":
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.4, 2.25, 7.2
        inner_cc = corner_c - 0.9
        text_depth, curve_recess, blend_w = 0.95, 0.95, 2.2
        hx, hy = 0.5 * length, 0.5 * width
        straight_half = hx - corner_c
        max_span_x = 2.0 * (straight_half - blend_w - 1.6)
        target_h = 6.5

        body = make_oct_loft(f"Body_{ver}_{word_txt}", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV2", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(body, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(body, slit, "DIFFERENCE")

        _, let_ray, actual_w = make_word_and_bridged_halo_fast(
            word_txt,
            font_obj,
            max_span_x,
            target_h,
            0.5 * height,
            y_in_let=-hy + ch + 2.0,
            y_out_let=-hy - text_depth - 3.0,
            y_in_halo=0.0,
            y_out_halo=-1.0,
            halo_margin=0.0,
            need_halo=False,
            both_sides=False,
        )
        bay_half = min(straight_half - blend_w - 0.3, 0.5 * actual_w + 1.8)
        x_far = hx + 6.0
        x_b0, x_b1 = bay_half, bay_half + blend_w

        env_stations = [
            (-x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
            (-x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
        ]
        for k in range(1, 8):
            t = k / 8.0
            ss = 0.5 - 0.5 * math.cos(math.pi * t)
            env_stations.append((-x_b1 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
        env_stations.append((-x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
        env_stations.append((+x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
        for k in range(1, 8):
            t = k / 8.0
            ss = 0.5 + 0.5 * math.cos(math.pi * t)
            env_stations.append((x_b0 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
        env_stations.append((+x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))
        env_stations.append((+x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))

        bay_f = make_yz_loft_along_x("BayF", env_stations)
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")
        bay_b = clone_obj(bay_f, "BayB")
        bay_b.data.transform(rot180)
        apply_bool(body, bay_f, "INTERSECT")
        apply_bool(body, bay_b, "INTERSECT")

        sh_out = make_yz_loft_along_x(
            "ShOut",
            [
                (-bay_half - 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
                (+bay_half + 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
            ],
        )
        sh_in = make_yz_loft_along_x(
            "ShIn",
            [
                (-bay_half - 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.20, curve_recess)),
                (+bay_half + 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.20, curve_recess)),
            ],
        )
        apply_bool(sh_out, sh_in, "DIFFERENCE")
        apply_bool(let_ray, sh_out, "INTERSECT")

        let_b = clone_obj(let_ray, "LetB")
        let_b.data.transform(rot180)
        apply_bool(let_ray, let_b, "UNION")

        let_cut = clone_obj(let_ray, "LetSeatCut")
        apply_bool(body, let_cut, "DIFFERENCE")
        return body, let_ray

    else:  # v4
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.5, 2.25, 7.2
        inner_cc = corner_c - 0.9
        recess_depth, halo_margin = 1.25, 0.80
        hx, hy = 0.5 * length, 0.5 * width
        max_span_x = 2.0 * (hx - corner_c) - 3.6
        target_h = 7.0

        body = make_oct_loft(f"Body_{ver}_{word_txt}", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV4", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(body, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(body, slit, "DIFFERENCE")

        env_copy = clone_obj(body, "EnvV4")
        halo_pocket, let_ray, _ = make_word_and_bridged_halo_fast(
            word_txt,
            font_obj,
            max_span_x,
            target_h,
            0.5 * height,
            y_in_let=-hy + recess_depth + 0.02,
            y_out_let=-hy - 4.0,
            y_in_halo=-hy + recess_depth,
            y_out_halo=-hy - 4.0,
            halo_margin=halo_margin,
            need_halo=True,
            both_sides=True,
        )
        apply_bool(body, halo_pocket, "DIFFERENCE")
        apply_bool(let_ray, env_copy, "INTERSECT")
        return body, let_ray


def setup_studio_scene(res_x: int, res_y: int):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.085, 0.098, 0.125, 1.0)
            bg.inputs[1].default_value = 0.95

    # Matte dark slate studio tabletop at Z = -0.02 for grounded shadows & reflections
    bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0.0, 0.0, -0.02))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    if fmat.node_tree:
        bsdf = fmat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.095, 0.11, 0.14, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.58
    floor.data.materials.append(fmat)

    def add_sun(name, energy, color, rot_deg):
        ld = bpy.data.lights.new(name=name, type="SUN")
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "angle"):
            ld.angle = math.radians(8.5)
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("KeyLight", 3.6, (1.0, 0.99, 0.96), (48.0, -24.0, 26.0))
    add_sun("FillLight", 1.35, (0.86, 0.93, 1.0), (64.0, 26.0, -38.0))
    add_sun("RimLight", 2.0, (1.0, 1.0, 1.0), (-42.0, 0.0, 174.0))

    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    return scene, font_obj


def make_pla_mat(name: str, rgba, rough: float = 0.30, metallic: float = 0.0):
    import bpy

    mat = bpy.data.materials.new(name)
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = rough
            if "Metallic" in bsdf.inputs:
                bsdf.inputs["Metallic"].default_value = metallic
    return mat


def style_pair(body_ob, let_ob, mat_body, mat_let):
    import bpy

    for ob, mat in ((body_ob, mat_body), (let_ob, mat_let)):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28.0))
    let_ob.parent = body_ob


def add_floating_label(text_str: str, loc, size: float, mat, font_obj):
    import bpy

    cu = bpy.data.curves.new(name=f"Lbl_{text_str}", type="FONT")
    cu.body = text_str
    if font_obj:
        cu.font = font_obj
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = 0.25
    ob = bpy.data.objects.new(f"LblOb_{text_str}", cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = (math.radians(22.0), 0.0, 0.0)
    return ob


def run_inside_blender(out_dir: Path) -> None:
    import bpy

    # =========================================================================
    # 1. `01_Compare_v1_v2_v4_MVP_2Color.png` (Side-by-Side v1 vs v2 vs v4 "MVP")
    # =========================================================================
    scene, font_obj = setup_studio_scene(2200, 1050)
    mat_navy = make_pla_mat("WarriorsNavy", (0.035, 0.082, 0.25, 1.0), 0.32)
    mat_lime = make_pla_mat("ElectricLime", (0.25, 0.86, 0.07, 1.0), 0.26)
    mat_lbl  = make_pla_mat("WhiteLabel", (0.92, 0.95, 0.99, 1.0), 0.25)

    specs = [
        ("v1", "v1 (Curved Stadium)", -64.0),
        ("v2", "v2 (Octagon + Curved Text)", 0.0),
        ("v4", "v4 (Octagon Flush)", +64.0),
    ]
    for ver, lbl_txt, xx in specs:
        b_ob, l_ob = build_two_color_pair(ver, "MVP", font_obj)
        style_pair(b_ob, l_ob, mat_navy, mat_lime)
        b_ob.location = (xx, 2.0, 0.0)
        b_ob.rotation_euler = (math.radians(0.0), math.radians(0.0), math.radians(18.0))
        add_floating_label(lbl_txt, (xx, 26.0, 0.5), 4.6, mat_lbl, font_obj)

    cam_d = bpy.data.cameras.new("CmpCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 200.0
    cam = bpy.data.objects.new("CmpCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -145.0, 82.0)
    cam.rotation_euler = (math.radians(61.5), 0.0, 0.0)
    scene.camera = cam

    scene.render.filepath = str(out_dir / "01_Compare_v1_v2_v4_MVP_2Color.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # 2. Solo High-Res 2-Color "MVP" Renders for `v1`, `v2`, `v4` (`1800 x 1350` 4:3)
    # =========================================================================
    solo_colors = {
        "v1": ("03_v1_MVP_Solo_2Color.png", (0.035, 0.082, 0.25, 1.0), (0.25, 0.86, 0.07, 1.0)),
        "v2": ("04_v2_MVP_Solo_2Color.png", (0.035, 0.082, 0.25, 1.0), (0.25, 0.86, 0.07, 1.0)),
        "v4": ("05_v4_MVP_Solo_2Color.png", (0.035, 0.082, 0.25, 1.0), (0.25, 0.86, 0.07, 1.0)),
    }
    for ver, (fname, c_body, c_txt) in solo_colors.items():
        scene_s, font_s = setup_studio_scene(1800, 1350)
        mb = make_pla_mat("BodyM", c_body, 0.32)
        mt = make_pla_mat("TxtM", c_txt, 0.26)
        b_ob, l_ob = build_two_color_pair(ver, "MVP", font_s)
        style_pair(b_ob, l_ob, mb, mt)
        b_ob.location = (0.0, 0.0, 0.0)
        b_ob.rotation_euler = (0.0, 0.0, math.radians(22.0))

        cd = bpy.data.cameras.new("SoloCam")
        cd.type = "ORTHO"
        cd.ortho_scale = 72.0
        cm = bpy.data.objects.new("SoloCam", cd)
        scene_s.collection.objects.link(cm)
        cm.location = (0.0, -140.0, 74.0)
        cm.rotation_euler = (math.radians(63.0), 0.0, 0.0)
        scene_s.camera = cm

        scene_s.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # =========================================================================
    # 3. `02_v1_BEAST_MVP_LEGEND_Showcase_2Color.png` (`2000 x 1500` 4:3 Hero Cover!)
    # =========================================================================
    scene_t, font_t = setup_studio_scene(2000, 1500)
    m_black   = make_pla_mat("MatteCharcoal", (0.08, 0.088, 0.105, 1.0), 0.35)
    m_gold    = make_pla_mat("SilkGold",      (0.96, 0.72, 0.11, 1.0),   0.22, metallic=0.35)
    m_navy    = make_pla_mat("WarriorsNavy",  (0.035, 0.082, 0.25, 1.0), 0.32)
    m_lime    = make_pla_mat("ElectricLime",  (0.25, 0.86, 0.07, 1.0),   0.26)
    m_crimson = make_pla_mat("CrimsonRed",    (0.68, 0.045, 0.075, 1.0), 0.32)
    m_white   = make_pla_mat("PureWhite",     (0.95, 0.96, 0.99, 1.0),   0.26)

    # Front-Center Hero: "MVP" (Matte Charcoal + Silk Gold, cleanly in front with zero overlap on LEGEND!)
    b_mvp, l_mvp = build_two_color_pair("v1", "MVP", font_t)
    style_pair(b_mvp, l_mvp, m_black, m_gold)
    b_mvp.scale = (1.10, 1.10, 1.10)
    b_mvp.location = (0.0, -25.5, 0.0)
    b_mvp.rotation_euler = (0.0, 0.0, math.radians(15.0))

    # Top-Left: "BEAST" (Warriors Navy + Electric Lime)
    b_bst, l_bst = build_two_color_pair("v1", "BEAST", font_t)
    style_pair(b_bst, l_bst, m_navy, m_lime)
    b_bst.location = (-36.5, 22.0, 0.0)
    b_bst.rotation_euler = (0.0, 0.0, math.radians(20.0))

    # Top-Right: "LEGEND" (Crimson Red + Crisp White — angled forward-left so every letter pops!)
    b_leg, l_leg = build_two_color_pair("v1", "LEGEND", font_t)
    style_pair(b_leg, l_leg, m_crimson, m_white)
    b_leg.location = (37.5, 23.5, 0.0)
    b_leg.rotation_euler = (0.0, 0.0, math.radians(-12.0))

    cdt = bpy.data.cameras.new("TrioCam")
    cdt.type = "ORTHO"
    cdt.ortho_scale = 136.0
    cmt = bpy.data.objects.new("TrioCam", cdt)
    scene_t.collection.objects.link(cmt)
    cmt.location = (0.0, -145.0, 84.0)
    cmt.rotation_euler = (math.radians(60.5), 0.0, 0.0)
    scene_t.camera = cmt

    scene_t.render.filepath = str(out_dir / "02_v1_BEAST_MVP_LEGEND_Showcase_2Color.png")
    bpy.ops.render.render(write_still=True)
    print(f"[RenderStudio] Saved all 5 2-color studio renders to: {out_dir}")


if __name__ == "__main__":
    if "--out-dir" in sys.argv:
        idx = sys.argv.index("--out-dir")
        run_inside_blender(Path(sys.argv[idx + 1]))
    else:
        sys.exit(run_outside_blender())
