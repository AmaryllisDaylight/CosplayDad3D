#!/usr/bin/env python3
r"""
Build Plain-English Illustrated Word (`.docx`) & PDF Wig-Attachment Guide for `MW_66`
=====================================================================================
Renders 4 crystal-clear IKEA/LEGO-style 3D instructional scenes in Headless Blender 5.2
(complete with 3D-modeled N/S neodymium magnets, translucent wig-cap fabric cutaway,
3D-printed slide-in hair fork before/after insertion, and a 3D metal alligator hair clip),
adds clean numbered callouts, and builds an editable Microsoft Word `.docx` + `.pdf` guide:

  1. `01_Meet_Your_Parts_Map.jpg`         — Plain-English map of the Flower Back + Optional Kit Parts
  2. `02_Method_A_Magnetic_Sandwich.jpg`  — Exploded & Assembled Under-Wig Magnet Sandwich (+ 6mm Ring Inset)
  3. `03_Method_B_Printed_Hair_Fork.jpg`  — Step 1 Slide-Click into Center Slot -> Step 2 Comb into Wig
  4. `04_Method_C_Metal_Alligator_Clip.jpg` — Sliding a Standard Metal Alligator Hair Clip Through the Center Bar

Outputs in `MW_66_Lumine_Inteyvat_Hair_Flowers/`:
  • `Lumine_Inteyvat_Wig_Attachment_And_Print_Guide.docx` (editable Word document)
  • `Lumine_Inteyvat_Wig_Attachment_And_Print_Guide.pdf`  (MakerWorld-ready PDF exported via Word COM)
  • `07_Real_Print_Photos/05_Lumine_Wig_Attachment_How_It_Works_Guide.jpg` (MakerWorld gallery visual guide)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
HEAD_MANNEQUIN_STL = REPO_ROOT / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"


def split_hw_kit_components_host(hw_stl_path: str, raw_dir: Path) -> tuple[str, str, str]:
    """Splits `Wig_Hardware_Kit_mm.stl` in Host Python into Shield, Fork, and 1 Adapter Ring."""
    import trimesh

    raw_dir.mkdir(parents=True, exist_ok=True)
    m_all = trimesh.load(hw_stl_path, force="mesh")
    comps = m_all.split(only_watertight=False)
    shield_m, fork_m, rings_m = None, None, []
    for cp in comps:
        cy = float(cp.vertices[:, 1].mean())
        if cy > 8.0:
            shield_m = cp
        elif cy > -18.0:
            fork_m = cp
        else:
            rings_m.append(cp)
    rings_m.sort(key=lambda r: float(r.vertices[:, 0].mean()))
    sh_p = raw_dir / "_part_shield.stl"
    fk_p = raw_dir / "_part_fork.stl"
    rg_p = raw_dir / "_part_ring1.stl"
    shield_c = shield_m.copy()
    shield_c.apply_translation([0.0, -19.0, 0.0])
    shield_c.export(sh_p)

    fork_c = fork_m.copy()
    fork_c.apply_translation([0.0, 8.0, 0.0])
    fork_c.export(fk_p)

    ring_c = rings_m[0].copy()
    ring_c.apply_translation([21.0, 27.5, 0.0])
    ring_c.export(rg_p)
    return str(sh_p), str(fk_p), str(rg_p)


# ============================================================================
# PART 1: HEADLESS BLENDER 5.2 3D ILLUSTRATION RENDERER
# ============================================================================
def run_inside_blender() -> None:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    raw_dir = Path(cfg["raw_dir"])
    raw_dir.mkdir(parents=True, exist_ok=True)

    def setup_scene(res_x: int = 1200, res_y: int = 860, bg_rgb=(0.055, 0.072, 0.108)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scn = bpy.context.scene
        engines = {e.identifier for e in scn.render.bl_rna.properties["engine"].enum_items}
        scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scn.render.resolution_x = res_x
        scn.render.resolution_y = res_y
        scn.render.film_transparent = False
        world = bpy.data.worlds.new("GuideWorld")
        scn.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (*bg_rgb, 1.0)
            bg.inputs[1].default_value = 1.0

        for lname, lloc, lrot, lenergy, lcol in [
            ("Key", (140, -210, 250), (math.radians(42), 0, math.radians(28)), 4.0, (1.0, 0.99, 0.96)),
            ("Fill", (-200, -160, 140), (math.radians(55), 0, math.radians(-42)), 2.2, (0.86, 0.93, 1.0)),
            ("Rim", (0, 220, 190), (math.radians(-45), 0, math.radians(180)), 2.4, (0.95, 0.97, 1.0)),
        ]:
            ld = bpy.data.lights.new(lname, type="SUN")
            ld.energy = lenergy
            ld.color = lcol
            lo = bpy.data.objects.new(lname, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = lloc
            lo.rotation_euler = lrot

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.34, metal: float = 0.0, alpha: float = 1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if alpha < 0.999:
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = alpha
            if hasattr(m, "blend_method"):
                m.blend_method = "BLEND"
        return m

    def import_stl(p: str, name: str, mat=None):
        bpy.ops.wm.stl_import(filepath=p)
        obj = bpy.context.selected_objects[0]
        obj.name = name
        if mat:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
        return obj

    def aim_cam(cam_loc, target, ortho_scale=None, lens=55.0):
        cd = bpy.data.cameras.new("Cam")
        cd.clip_start = 1.0
        cd.clip_end = 3500.0
        if ortho_scale is not None:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        else:
            cd.type = "PERSP"
            cd.lens = lens
        co = bpy.data.objects.new("CamObj", cd)
        bpy.context.collection.objects.link(co)
        co.rotation_mode = "QUATERNION"
        co.location = Vector(cam_loc)
        co.rotation_quaternion = (Vector(target) - Vector(cam_loc)).to_track_quat("-Z", "Y")
        bpy.context.scene.camera = co
        return co

    def render_png(fname: str):
        bpy.context.scene.render.filepath = str(raw_dir / fname)
        bpy.ops.render.render(write_still=True)

    def make_bicolor_disc_magnet(name: str, radius: float = 5.0, height: float = 3.0, loc=(0, 0, 0)):
        """Creates a realistic 2-tone N/S disc magnet (Red North half + Silver South half so polarity is obvious!)."""
        mat_red = make_mat(name + "_N_Red", (0.88, 0.16, 0.18, 1.0), rough=0.22, metal=0.65)
        mat_sil = make_mat(name + "_S_Silver", (0.76, 0.81, 0.88, 1.0), rough=0.18, metal=0.88)

        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=height * 0.5, location=(loc[0], loc[1], loc[2] - height * 0.25))
        o_bot = bpy.context.active_object
        o_bot.name = name + "_Bot"
        o_bot.data.materials.append(mat_red)

        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=height * 0.5, location=(loc[0], loc[1], loc[2] + height * 0.25))
        o_top = bpy.context.active_object
        o_top.name = name + "_Top"
        o_top.data.materials.append(mat_sil)
        return o_bot, o_top

    def make_alligator_clip_3d(name: str):
        """Builds a recognizable 50mm warm-gold metal alligator/duckbill hair clip with open jaws."""
        mat_clip = make_mat("GoldHairClip", (0.95, 0.72, 0.20, 1.0), rough=0.22, metal=0.82)
        parts = []
        # Bottom flat prong (`52 mm` long along Y, `7.2 mm` wide along X, `1.1 mm` thick)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.0, 0.0))
        bot = bpy.context.active_object
        bot.scale = (7.2, 52.0, 1.1)
        parts.append(bot)

        # Upper hinged alligator jaw (`angled cleanly above the retention bar!`)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 5.5, 5.2))
        top = bpy.context.active_object
        top.scale = (7.2, 42.0, 1.2)
        top.rotation_euler = (math.radians(-8.5), 0.0, 0.0)
        parts.append(top)

        # Rear finger-pinch paddle (`Y = -20.5`, angled up +Z)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -20.5, 5.0))
        pinch = bpy.context.active_object
        pinch.scale = (7.6, 14.0, 1.3)
        pinch.rotation_euler = (math.radians(22.0), 0.0, 0.0)
        parts.append(pinch)

        # Hinge barrel & spring coil at Y = -14.5, Z = 2.5
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=2.3, depth=8.8, location=(0.0, -14.5, 2.5), rotation=(0.0, math.radians(90.0), 0.0))
        hinge = bpy.context.active_object
        parts.append(hinge)

        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        clip_obj = bpy.context.active_object
        clip_obj.name = name
        clip_obj.data.materials.clear()
        clip_obj.data.materials.append(mat_clip)
        return clip_obj

    sh_stl, fk_stl, rg_stl = cfg["sh_stl"], cfg["fk_stl"], cfg["rg_stl"]
    z_face = float(cfg["z_face_mm"]) # ~12.23 mm in print coords

    # -------------------------------------------------------------------------
    # SCENE 1A & 1B: "Meet Your Parts" (Dark High-Contrast Studio!)
    # -------------------------------------------------------------------------
    setup_scene(1100, 860)
    m_petal = make_mat("FlowerWhite", (0.94, 0.96, 0.99, 1.0), rough=0.35)
    m_spine_hi = make_mat("SpineAccent", (0.28, 0.46, 0.82, 1.0), rough=0.32)
    m_blue = make_mat("PetalBlue", (0.45, 0.76, 0.96, 1.0), rough=0.32)
    m_gold = make_mat("StamGold", (0.95, 0.74, 0.18, 1.0), rough=0.26)
    ams_objs = [import_stl(p, f"AMS_{i}", mat) for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [m_petal, m_blue, m_gold, m_spine_hi]))]
    for o in ams_objs:
        o.rotation_euler = (math.pi, 0.0, 0.0)
    bpy.context.view_layer.update()
    aim_cam((0.0, -28.0, 180.0), (0.0, 2.0, -z_face), ortho_scale=116.0)
    render_png("s1a_flower_back.png")

    setup_scene(1100, 860)
    m_kit_sh = make_mat("KitShield", (0.28, 0.58, 0.95, 1.0), rough=0.28)
    m_kit_fk = make_mat("KitFork", (0.14, 0.78, 0.66, 1.0), rough=0.28)
    m_kit_rg = make_mat("KitRing", (0.96, 0.58, 0.16, 1.0), rough=0.28)
    o_s = import_stl(sh_stl, "Shield", m_kit_sh)
    o_s.location = (0.0, 21.0, 0.0)
    o_f = import_stl(fk_stl, "Fork", m_kit_fk)
    o_f.location = (0.0, -6.0, 0.0)
    for idx_r, rx in enumerate((-21.0, -7.0, 7.0, 21.0)):
        o_r = import_stl(rg_stl, f"Ring_{idx_r}", m_kit_rg)
        o_r.location = (rx, -27.5, 0.0)
    aim_cam((0.0, -52.0, 110.0), (0.0, -4.0, 1.5), ortho_scale=84.0)
    render_png("s1b_hardware_kit.png")

    # -------------------------------------------------------------------------
    # SCENE 2A & 2B: METHOD A — Invisible Under-Wig Magnetic Sandwich!
    # -------------------------------------------------------------------------
    setup_scene(1200, 900)
    m_petal = make_mat("FlowerWhite", (0.96, 0.97, 0.99, 1.0), rough=0.34)
    m_blue = make_mat("PetalBlue", (0.45, 0.76, 0.96, 1.0), rough=0.32)
    m_gold = make_mat("StamGold", (0.96, 0.74, 0.16, 1.0), rough=0.25)
    m_ind = make_mat("SepalInd", (0.26, 0.42, 0.76, 1.0), rough=0.34)
    for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [m_petal, m_blue, m_gold, m_ind])):
        o = import_stl(p, f"Fl_{i}", mat)
        o.location = (0.0, 0.0, 34.0)

    make_bicolor_disc_magnet("UpperMagL", radius=5.0, height=3.0, loc=(-16.0, 0.0, 31.0))
    make_bicolor_disc_magnet("UpperMagR", radius=5.0, height=3.0, loc=( 16.0, 0.0, 31.0))

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=24, size=1.0, location=(0.0, 0.0, 16.0))
    wig_sheet = bpy.context.active_object
    wig_sheet.scale = (86.0, 46.0, 1.0)
    bpy.ops.object.modifier_add(type="SOLIDIFY")
    wig_sheet.modifiers["Solidify"].thickness = 2.8
    m_wig = make_mat("BlondeWigLayer", (0.94, 0.80, 0.36, 1.0), rough=0.48)
    wig_sheet.data.materials.append(m_wig)

    make_bicolor_disc_magnet("LowerMagL", radius=5.0, height=3.0, loc=(-16.0, 0.0, 2.5))
    make_bicolor_disc_magnet("LowerMagR", radius=5.0, height=3.0, loc=( 16.0, 0.0, 2.5))

    o_sh = import_stl(sh_stl, "UnderWigShield", make_mat("ShieldBlue", (0.28, 0.58, 0.95, 1.0), rough=0.28))
    o_sh.location = (0.0, 0.0, -15.5)

    aim_cam((0.0, -165.0, 48.0), (0.0, 0.0, 22.0), ortho_scale=112.0)
    render_png("s2a_magnet_exploded.png")

    # Scene 2B: Inset showing 6x3mm Magnet -> Orange 10-to-6mm Adapter Ring -> Pocket!
    setup_scene(700, 620, bg_rgb=(0.075, 0.095, 0.140))
    o_sh2 = import_stl(sh_stl, "ShieldZoom", make_mat("ShieldBlue2", (0.28, 0.58, 0.95, 1.0), rough=0.28))
    o_sh2.location = (16.0, 0.0, 0.0)
    o_rg2 = import_stl(rg_stl, "OrangeAdapter", make_mat("AdapterOrange", (0.96, 0.56, 0.14, 1.0), rough=0.26))
    o_rg2.location = (0.0, 0.0, 9.5)
    make_bicolor_disc_magnet("Small6mmMag", radius=3.0, height=3.0, loc=(0.0, 0.0, 19.5))
    aim_cam((16.0, -52.0, 34.0), (2.0, 0.0, 9.5), ortho_scale=38.0)
    render_png("s2b_6mm_adapter_inset.png")

    # -------------------------------------------------------------------------
    # SCENE 3A & 3B: METHOD B — 3D-Printed Slide-In Hair Fork!
    # -------------------------------------------------------------------------
    setup_scene(1100, 860)
    for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [
        make_mat("FlW", (0.94, 0.96, 0.99, 1.0), rough=0.35),
        make_mat("FlB", (0.45, 0.76, 0.96, 1.0), rough=0.32),
        make_mat("FlG", (0.95, 0.74, 0.18, 1.0), rough=0.26),
        make_mat("FlI", (0.28, 0.46, 0.82, 1.0), rough=0.32),
    ])):
        o = import_stl(p, f"FlB1_{i}", mat)
        o.rotation_euler = (math.pi, 0.0, 0.0)

    m_fk_teal = make_mat("ForkTeal", (0.12, 0.82, 0.68, 1.0), rough=0.26)
    o_fk1 = import_stl(fk_stl, "ForkSlideReady", m_fk_teal)
    o_fk1.rotation_euler = (0.0, 0.0, math.radians(-90.0))
    o_fk1.location = (0.0, -45.0, -(z_face + 3.45))
    aim_cam((26.0, -78.0, 92.0), (0.0, -18.0, -18.0), ortho_scale=138.0)
    render_png("s3a_fork_before_slide.png")

    setup_scene(1100, 860)
    for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [
        make_mat("FlW2", (0.94, 0.96, 0.99, 1.0), rough=0.35),
        make_mat("FlB2", (0.45, 0.76, 0.96, 1.0), rough=0.32),
        make_mat("FlG2", (0.95, 0.74, 0.18, 1.0), rough=0.26),
        make_mat("FlI2", (0.28, 0.46, 0.82, 1.0), rough=0.32),
    ])):
        o = import_stl(p, f"FlB2_{i}", mat)
        o.rotation_euler = (math.pi, 0.0, 0.0)
    o_fk2 = import_stl(fk_stl, "ForkClickedIn", make_mat("ForkTeal2", (0.12, 0.82, 0.68, 1.0), rough=0.26))
    o_fk2.rotation_euler = (0.0, 0.0, math.radians(-90.0))
    o_fk2.location = (0.0, -21.5, -(z_face + 3.45))
    aim_cam((26.0, -68.0, 92.0), (0.0, -10.0, -18.0), ortho_scale=132.0)
    render_png("s3b_fork_clicked_in.png")

    # -------------------------------------------------------------------------
    # SCENE 4A & 4B: METHOD C — Store-Bought Metal Alligator Hair Clip (Isometric 3/4 Angle!)
    # -------------------------------------------------------------------------
    setup_scene(1100, 860)
    for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [
        make_mat("FlW3", (0.94, 0.96, 0.99, 1.0), rough=0.35),
        make_mat("FlB3", (0.45, 0.76, 0.96, 1.0), rough=0.32),
        make_mat("FlG3", (0.95, 0.74, 0.18, 1.0), rough=0.26),
        make_mat("FlI3", (0.28, 0.46, 0.82, 1.0), rough=0.32),
    ])):
        o = import_stl(p, f"FlC1_{i}", mat)
        o.rotation_euler = (math.pi, 0.0, 0.0)
    clip1 = make_alligator_clip_3d("AlligatorApproaching")
    clip1.location = (0.0, -39.0, -(z_face + 2.45))
    aim_cam((62.0, -82.0, 58.0), (0.0, -14.0, -15.0), ortho_scale=124.0)
    render_png("s4a_clip_approaching.png")

    setup_scene(1100, 860)
    for i, (p, mat) in enumerate(zip(cfg["ams_stls"], [
        make_mat("FlW4", (0.94, 0.96, 0.99, 1.0), rough=0.35),
        make_mat("FlB4", (0.45, 0.76, 0.96, 1.0), rough=0.32),
        make_mat("FlG4", (0.95, 0.74, 0.18, 1.0), rough=0.26),
        make_mat("FlI4", (0.28, 0.46, 0.82, 1.0), rough=0.32),
    ])):
        o = import_stl(p, f"FlC2_{i}", mat)
        o.rotation_euler = (math.pi, 0.0, 0.0)
    clip2 = make_alligator_clip_3d("AlligatorInstalled")
    clip2.location = (0.0, -3.0, -(z_face + 2.45))
    aim_cam((66.0, -72.0, 54.0), (0.0, -3.0, -14.0), ortho_scale=114.0)
    render_png("s4b_clip_installed.png")


# ============================================================================
# PART 2: COMPOSE ANNOTATED INSTRUCTIONAL GRAPHICS (Pillow Vector Callouts)
# ============================================================================
def compose_instructional_graphics(raw_dir: Path, doc_img_dir: Path, gallery_poster_out: Path) -> dict[str, Path]:
    from PIL import Image, ImageDraw, ImageFont

    doc_img_dir.mkdir(parents=True, exist_ok=True)
    try:
        f_h1 = ImageFont.truetype("arialbd.ttf", 32)
        f_h2 = ImageFont.truetype("arialbd.ttf", 24)
        f_lbl = ImageFont.truetype("arialbd.ttf", 20)
        f_sub = ImageFont.truetype("arial.ttf", 18)
        f_sm = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        f_h1 = f_h2 = f_lbl = f_sub = f_sm = ImageFont.load_default()

    def draw_pill_callout(
        draw: ImageDraw.ImageDraw,
        box_xy: tuple[int, int],
        target_xy: tuple[int, int] | None,
        badge: str,
        text: str,
        accent_rgb: tuple[int, int, int],
    ):
        bx, by = box_xy
        tw = int(draw.textlength(text, font=f_lbl))
        pw = tw + (58 if badge else 28)
        ph = 40
        if target_xy is not None:
            tx, ty = target_xy
            cx_b = bx + pw // 2
            cy_b = by + ph // 2
            # White halo + colored leader line + target dot
            draw.line([(cx_b, cy_b), (tx, ty)], fill=(255, 255, 255), width=6)
            draw.line([(cx_b, cy_b), (tx, ty)], fill=accent_rgb, width=3)
            draw.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=(255, 255, 255), outline=accent_rgb, width=3)

        draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=10, fill=(255, 255, 255), outline=accent_rgb, width=3)
        if badge:
            draw.rounded_rectangle([bx + 6, by + 5, bx + 38, by + ph - 5], radius=7, fill=accent_rgb)
            bw = int(draw.textlength(badge, font=f_lbl))
            draw.text((bx + 22 - bw // 2, by + 8), badge, fill=(255, 255, 255), font=f_lbl)
            draw.text((bx + 46, by + 8), text, fill=(15, 23, 42), font=f_lbl)
        else:
            draw.text((bx + 14, by + 8), text, fill=(15, 23, 42), font=f_lbl)

    def draw_big_arrow(draw: ImageDraw.ImageDraw, p0: tuple[int, int], p1: tuple[int, int], color=(16, 148, 128), width: int = 8):
        x0, y0 = p0
        x1, y1 = p1
        ang = math.atan2(y1 - y0, x1 - x0)
        head_len = 22
        # Shorten line slightly so arrowhead tip lands cleanly at p1
        xe = x1 - int(head_len * 0.6 * math.cos(ang))
        ye = y1 - int(head_len * 0.6 * math.sin(ang))
        draw.line([(x0, y0), (xe, ye)], fill=(255, 255, 255), width=width + 6)
        draw.line([(x0, y0), (xe, ye)], fill=color, width=width)
        p_left = (x1 - int(head_len * math.cos(ang - 0.52)), y1 - int(head_len * math.sin(ang - 0.52)))
        p_right = (x1 - int(head_len * math.cos(ang + 0.52)), y1 - int(head_len * math.sin(ang + 0.52)))
        draw.polygon([(x1, y1), p_left, p_right], fill=color, outline=(255, 255, 255))

    def make_header_banner(canvas: Image.Image, title: str, subtitle: str, banner_rgb=(15, 23, 42)):
        dr = ImageDraw.Draw(canvas)
        W = canvas.width
        dr.rectangle([0, 0, W, 92], fill=banner_rgb)
        dr.text((28, 14), title, fill=(255, 255, 255), font=f_h1)
        dr.text((28, 55), subtitle, fill=(186, 230, 253), font=f_sub)

    # -------------------------------------------------------------------------
    # GRAPHIC 1: Meet Your Parts & Rear Mount Map (1800 x 860)
    # -------------------------------------------------------------------------
    g1 = Image.new("RGB", (1800, 860), (20, 26, 38))
    s1a = Image.open(raw_dir / "s1a_flower_back.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    s1b = Image.open(raw_dir / "s1b_hardware_kit.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    g1.paste(s1a, (15, 102))
    g1.paste(s1b, (905, 102))
    make_header_banner(
        g1,
        "OVERVIEW: Meet the Back of the Flower & Optional Hardware Kit",
        "IMPORTANT: You do NOT use all parts at once! Just pick ONE attachment method (Magnets, Printed Fork, OR Metal Hair Clip).",
    )
    d1 = ImageDraw.Draw(g1)
    d1.line([(900, 92), (900, 860)], fill=(203, 213, 225), width=3)
    d1.rounded_rectangle([28, 110, 470, 150], radius=8, fill=(30, 41, 59))
    d1.text((42, 118), "BACK OF FLOWER (WigMount_mm.stl)", fill=(255, 255, 255), font=f_lbl)
    d1.rounded_rectangle([920, 110, 1525, 150], radius=8, fill=(30, 41, 59))
    d1.text((934, 118), "HARDWARE KIT (Pick Only What You Need!)", fill=(255, 255, 255), font=f_lbl)

    # Callouts on Left (Flower Back) & Right (Hardware Kit) — exact pixel-verified targets!
    draw_pill_callout(d1, (32, 168), (362, 444), "A", "2x Magnet Pockets (10mm or 6mm)", (37, 99, 235))
    draw_pill_callout(d1, (32, 735), (455, 488), "B", "Center Tunnel (For Fork OR Hair Clip)", (13, 148, 136))
    draw_pill_callout(d1, (482, 735), (492, 466), "C", "4x Tiny Holes (Optional Sew-In Clip)", (100, 116, 139))

    draw_pill_callout(d1, (930, 168), (1345, 255), "1", "Under-Wig Magnet Bar (Method A)", (37, 99, 235))
    draw_pill_callout(d1, (930, 415), (1250, 488), "2", "Slide-In Printed Hair Fork (Method B)", (13, 148, 136))
    draw_pill_callout(d1, (930, 735), (1275, 668), "3", "6mm Magnet Adapter Rings (Optional)", (217, 119, 6))

    p_g1 = doc_img_dir / "01_Meet_Your_Parts_Map.jpg"
    g1.save(p_g1, quality=94)

    # -------------------------------------------------------------------------
    # GRAPHIC 2: METHOD A — Invisible Under-Wig Magnetic Sandwich (1800 x 880)
    # -------------------------------------------------------------------------
    g2 = Image.new("RGB", (1800, 880), (20, 26, 38))
    s2a = Image.open(raw_dir / "s2a_magnet_exploded.png").convert("RGB").resize((1140, 760), Image.Resampling.LANCZOS)
    s2b = Image.open(raw_dir / "s2b_6mm_adapter_inset.png").convert("RGB").resize((610, 535), Image.Resampling.LANCZOS)
    g2.paste(s2a, (15, 102))
    g2.paste(s2b, (1170, 158))
    make_header_banner(
        g2,
        "METHOD A: Invisible Under-Wig Magnet Sandwich (Best for Styled Wigs!)",
        "No clips & no wig creases! Your wig cap sits sandwiched between the Flower (outside) and Smooth Magnet Bar (inside wig).",
        banner_rgb=(23, 58, 118),
    )
    d2 = ImageDraw.Draw(g2)
    d2.line([(1160, 92), (1160, 880)], fill=(71, 85, 105), width=3)
    d2.rounded_rectangle([1175, 108, 1775, 150], radius=8, fill=(194, 92, 12))
    d2.text((1190, 116), "INSET: Have Small 6mm Magnets Instead of 10mm?", fill=(255, 255, 255), font=f_lbl)

    draw_pill_callout(d2, (32, 124), (455, 245), "1", "Flower Outside Wig (Glue 2 Magnets in Back)", (37, 99, 235))
    draw_pill_callout(d2, (32, 435), (360, 500), "2", "Your Cosplay Wig Cap / Hair sits in the middle!", (202, 138, 4))
    draw_pill_callout(d2, (32, 765), (465, 735), "3", "Under-Wig Bar Inside Wig Cap (2 Matching Magnets)", (37, 99, 235))
    draw_pill_callout(d2, (640, 345), (752, 412), "!", "Match Magnet Poles (Red->Silver) Before Gluing!", (220, 38, 38))

    # Downward snap arrows in 6mm inset
    draw_big_arrow(d2, (1475, 315), (1475, 365), color=(245, 158, 11), width=6)
    draw_big_arrow(d2, (1475, 455), (1475, 515), color=(245, 158, 11), width=6)

    d2.rounded_rectangle([1175, 706, 1778, 864], radius=12, fill=(255, 251, 235), outline=(217, 119, 6), width=3)
    d2.text((1195, 718), "• Using 10x3mm (or 10x2mm) Magnets?", fill=(120, 53, 15), font=f_lbl)
    d2.text((1210, 746), "Drop straight into the pockets — skip the orange rings!", fill=(30, 41, 59), font=f_sub)
    d2.text((1195, 784), "• Using 6x3mm (or 6x2mm) Magnets?", fill=(120, 53, 15), font=f_lbl)
    d2.text((1210, 812), "Press the 4 adapter rings in first so 6mm magnets fit snug!", fill=(30, 41, 59), font=f_sub)

    p_g2 = doc_img_dir / "02_Method_A_Magnetic_Sandwich.jpg"
    g2.save(p_g2, quality=94)

    # -------------------------------------------------------------------------
    # GRAPHIC 3: METHOD B — 100% 3D-Printed Slide-In Hair Fork (1800 x 860)
    # -------------------------------------------------------------------------
    g3 = Image.new("RGB", (1800, 860), (20, 26, 38))
    s3a = Image.open(raw_dir / "s3a_fork_before_slide.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    s3b = Image.open(raw_dir / "s3b_fork_clicked_in.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    g3.paste(s3a, (15, 102))
    g3.paste(s3b, (905, 102))
    make_header_banner(
        g3,
        "METHOD B: 100% 3D-Printed Slide-In Hair Fork (Zero Hardware Required!)",
        "No magnets or clips at home? Slide the flat-printed Hair Fork through the center slot until it clicks — then comb into wig!",
        banner_rgb=(15, 108, 98),
    )
    d3 = ImageDraw.Draw(g3)
    d3.line([(900, 92), (900, 860)], fill=(71, 85, 105), width=3)
    d3.rounded_rectangle([28, 110, 560, 150], radius=8, fill=(15, 118, 110))
    d3.text((42, 118), "STEP 1: Line Up Slotted End with Center Tunnel", fill=(255, 255, 255), font=f_lbl)
    d3.rounded_rectangle([920, 110, 1560, 150], radius=8, fill=(15, 118, 110))
    d3.text((934, 118), "STEP 2: Push Until It Clicks — Slide Prongs Into Wig!", fill=(255, 255, 255), font=f_lbl)

    draw_big_arrow(d3, (465, 535), (465, 420), color=(20, 184, 166), width=10)
    draw_pill_callout(d3, (36, 742), (442, 565), "1", "Push slotted tab UP through Center Tunnel", (13, 148, 136))
    draw_pill_callout(d3, (930, 166), (1345, 315), "2", "Side bumps CLICK past tunnel to lock Fork!", (13, 148, 136))
    draw_pill_callout(d3, (930, 742), (1355, 595), "3", "Slide wavy prongs down into wig braid / hair!", (13, 148, 136))

    p_g3 = doc_img_dir / "03_Method_B_Printed_Hair_Fork.jpg"
    g3.save(p_g3, quality=94)

    # -------------------------------------------------------------------------
    # GRAPHIC 4: METHOD C — Store-Bought Metal Alligator Clip (1800 x 860)
    # -------------------------------------------------------------------------
    g4 = Image.new("RGB", (1800, 860), (20, 26, 38))
    s4a = Image.open(raw_dir / "s4a_clip_approaching.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    s4b = Image.open(raw_dir / "s4b_clip_installed.png").convert("RGB").resize((880, 690), Image.Resampling.LANCZOS)
    g4.paste(s4a, (15, 102))
    g4.paste(s4b, (905, 102))
    make_header_banner(
        g4,
        "METHOD C: Standard Metal Alligator Hair Clip or Barrette (No Glue Needed!)",
        "Have a regular 40-60mm metal hair clip? Pinch it open and slide ONE prong through the Center Tunnel — ready in 5 seconds!",
        banner_rgb=(51, 65, 85),
    )
    d4 = ImageDraw.Draw(g4)
    d4.line([(900, 92), (900, 860)], fill=(71, 85, 105), width=3)
    d4.rounded_rectangle([28, 110, 595, 150], radius=8, fill=(71, 85, 105))
    d4.text((42, 118), "STEP 1: Pinch Open Any 40-60mm Metal Hair Clip", fill=(255, 255, 255), font=f_lbl)
    d4.rounded_rectangle([920, 110, 1620, 150], radius=8, fill=(71, 85, 105))
    d4.text((934, 118), "STEP 2: Bottom Prong Inside Slot, Top Jaw Clips Hair!", fill=(255, 255, 255), font=f_lbl)

    draw_big_arrow(d4, (455, 555), (455, 430), color=(245, 158, 11), width=10)
    draw_pill_callout(d4, (36, 742), (432, 585), "1", "Slide bottom metal prong into Center Tunnel", (217, 119, 6))
    draw_pill_callout(d4, (930, 742), (1345, 435), "2", "Top jaw stays outside — pinch & clip right onto wig!", (217, 119, 6))

    p_g4 = doc_img_dir / "04_Method_C_Metal_Alligator_Clip.jpg"
    g4.save(p_g4, quality=94)

    # Zero-distortion 2x2 Master Visual Summary Poster (exact 1:1 aspect ratio preservation: 2400 x 1290!)
    poster = Image.new("RGB", (2400, 1290), (15, 23, 42))
    dp = ImageDraw.Draw(poster)
    dp.text((34, 18), "HOW THE 3-WAY COSPLAY WIG MOUNT WORKS — PICK ANY 1 METHOD!", fill=(255, 255, 255), font=f_h1)
    dp.text((34, 58), "MW_66 Lumine Twin Inteyvat Hair Flowers • Works with Magnets, 3D-Printed Hair Fork, OR Store-Bought Hair Clips (@CosplayDad3D)", fill=(147, 197, 253), font=f_h2)
    for idx_p, im_src in enumerate([g1, g2, g3, g4]):
        c_i = idx_p % 2
        r_i = idx_p // 2
        pw_t = 1170
        ph_t = int(round(im_src.height * (pw_t / im_src.width))) # exact undistorted aspect ratio (~559 px)!
        im_r = im_src.resize((pw_t, ph_t), Image.Resampling.LANCZOS)
        poster.paste(im_r, (20 + c_i * 1190, 105 + r_i * 585))
    gallery_poster_out.parent.mkdir(parents=True, exist_ok=True)
    poster.save(gallery_poster_out, quality=94)

    return {"g1": p_g1, "g2": p_g2, "g3": p_g3, "g4": p_g4, "poster": gallery_poster_out}


# ============================================================================
# PART 3: GENERATE MICROSOFT WORD (`.docx`) + EXPORT `.pdf` VIA WORD COM
# ============================================================================
def build_word_and_pdf_guide(imgs: dict[str, Path], seated_sheet: Path, out_docx: Path, out_pdf: Path) -> None:
    from docx import Document
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.55)
        s.bottom_margin = Inches(0.55)
        s.left_margin = Inches(0.60)
        s.right_margin = Inches(0.60)

    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Segoe UI"
    style_norm.font.size = Pt(10.0)
    style_norm.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    def set_shd(cell, hex_col: str):
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_col}"/>'))

    def set_pad(cell, top=90, bottom=90, left=130, right=130):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement("w:tcMar")
        for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            node = OxmlElement(f"w:{m}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tcMar.append(node)
        tcPr.append(tcMar)

    def add_banner_title(title: str, subtitle: str):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = tbl.cell(0, 0)
        c.width = Inches(7.3)
        set_shd(c, "0F172A")
        set_pad(c, top=140, bottom=140, left=180, right=180)
        p1 = c.paragraphs[0]
        p1.paragraph_format.space_after = Pt(3)
        r1 = p1.add_run(title)
        r1.bold = True
        r1.font.size = Pt(16.5)
        r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        p2 = c.add_paragraph()
        p2.paragraph_format.space_after = Pt(0)
        r2 = p2.add_run(subtitle)
        r2.font.size = Pt(10.0)
        r2.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    def add_callout(title: str, lines: list[str], fill_hex="EFF6FF", border_hex="2563EB"):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = tbl.cell(0, 0)
        c.width = Inches(7.3)
        set_shd(c, fill_hex)
        set_pad(c, top=100, bottom=100, left=160, right=140)
        c._tc.get_or_add_tcPr().append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
                f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
                f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
                f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
                f"</w:tcBorders>"
            )
        )
        p0 = c.paragraphs[0]
        p0.paragraph_format.space_after = Pt(3)
        rt = p0.add_run(title)
        rt.bold = True
        rt.font.size = Pt(10.5)
        rt.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        for idx, ln in enumerate(lines):
            p = c.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(0 if idx == len(lines) - 1 else 2)
            r = p.add_run(ln)
            r.font.size = Pt(9.6)

    def add_heading(num: str, title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        p._p.get_or_add_pPr().append(
            parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="0284C7"/></w:pBdr>')
        )
        r1 = p.add_run(f"{num}  ")
        r1.bold = True
        r1.font.size = Pt(13)
        r1.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)
        r2 = p.add_run(title)
        r2.bold = True
        r2.font.size = Pt(13)
        r2.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    def add_step(step_lbl: str, text: str):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.18)
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(2.5)
        rb = p.add_run(step_lbl + " ")
        rb.bold = True
        rb.font.color.rgb = RGBColor(0x03, 0x69, 0xA1)
        p.add_run(text)

    def add_centered_img(img_p: Path, width_in: float = 7.25):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(5)
        p.add_run().add_picture(str(img_p), width=Inches(width_in))

    # --- PAGE 1: BIG-PICTURE OVERVIEW & PART PICKER TABLE ---
    add_banner_title(
        "Lumine Twin Inteyvat Hair Flowers — Easy Wig Attachment Guide",
        "@CosplayDad3D (MW_66) • Illustrated Plain-English Guide for Magnets, 3D-Printed Hair Fork & Hair Clips",
    )
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)

    add_callout(
        "THE 10-SECOND SECRET: Pick ONLY ONE Attachment Method!",
        [
            "The back of the flower (WigMount_mm.stl) is a universal mount, and Wig_Hardware_Kit_mm.stl gives you optional bonus pieces. You do NOT assemble all of those pieces together!",
            "Instead, simply choose WHICHEVER ONE of the 3 easy methods below matches what you have on hand:",
            "  • METHOD A (Magnets — Invisible Pro Look): Uses the Flower + Smooth Under-Wig Magnet Bar + 4 Magnets.",
            "  • METHOD B (100% 3D-Printed — Zero Store Hardware!): Uses ONLY the Flower + Printed Slide-In Hair Fork.",
            "  • METHOD C (Regular Hair Clip — 5-Second Setup): Uses ONLY the Flower + any store-bought metal hair clip.",
        ],
        fill_hex="ECFDF5",
        border_hex="16A34A",
    )

    add_heading("1.", "Which STL File & Hardware Pieces Do I Actually Need?")
    add_centered_img(imgs["g1"], width_in=5.50)

    # Clean Quick-Reference Table (fits 100% on Page 1!)
    tbl = doc.add_table(rows=1, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [1.55, 2.15, 1.95, 1.65]
    headers = ["How You Want to Wear It", "What to 3D Print", "Store-Bought Hardware", "Parts You Can Ignore"]
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.width = Inches(widths[i])
        set_shd(cell, "0F172A")
        set_pad(cell, 50, 50, 80, 80)
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    rows_data = [
        ["Method A: Invisible Under-Wig Magnets", "WigMount Flower + Under-Wig Bar (+ 4 Rings ONLY for 6mm magnets)", "4x Disc Magnets (Ø10x3mm OR Ø6x3mm) + drop of superglue", "Printed Hair Fork (and ignore Rings if using 10mm magnets)"],
        ["Method B: 100% 3D-Printed Hair Fork", "WigMount Flower + Slide-In Printed Hair Fork", "NONE! 100% 3D-printed — zero glue, zero magnets, zero metal clips", "Under-Wig Magnet Bar & 4x Adapter Rings"],
        ["Method C: Metal Alligator Hair Clip", "WigMount Flower ONLY", "1x standard 40–60mm metal alligator / duckbill hair clip or barrette", "Entire Wig_Hardware_Kit_mm.stl (no extra prints needed!)"],
        ["Glue to Headband or Prop", "Clean_mm.stl (smooth back with no mount)", "Hot glue or E6000 adhesive", "Entire Wig_Hardware_Kit_mm.stl"],
    ]
    for r_i, r_vals in enumerate(rows_data):
        row = tbl.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bg = "F8FAFC" if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(r_vals):
            cell = row.cells[c_i]
            cell.width = Inches(widths[c_i])
            set_shd(cell, bg)
            set_pad(cell, 45, 45, 80, 80)
            run = cell.paragraphs[0].add_run(val)
            run.font.size = Pt(8.5)
            if c_i == 0:
                run.bold = True

    doc.add_page_break()

    # --- PAGE 2: METHOD A (MAGNETIC SANDWICH) ---
    add_heading("2.", "Method A: Invisible Under-Wig Magnet Sandwich (Pro Cosplay Favorite)")
    p_intro_a = doc.add_paragraph(
        "Why cosplayers love this method: nothing clips onto or creases your styled wig fibers, and because there are TWO magnets spaced 32 mm apart, the twin flower never spins or droops!"
    )
    p_intro_a.paragraph_format.space_after = Pt(3)
    add_centered_img(imgs["g2"], width_in=7.15)

    add_step("Step 1 (Check Magnet Size):", "If you have Ø10x3mm (or Ø10x2mm) neodymium magnets, they press right into the round pockets on the back of the flower and the Under-Wig Bar. If you have smaller Ø6x3mm (or Ø6x2mm) magnets, press the 4 small split Adapter Rings into the pockets first — they shrink the 10mm holes down to 6mm!")
    add_step("Step 2 (Test Polarity BEFORE Gluing!):", "Stack two magnets together so they attract, mark the outer faces with a Sharpie, and test-fit them into the Flower and the Under-Wig Bar BEFORE adding glue. (Built-in tiny side notches let you pop test magnets back out with a fingernail or tweezers!) Once verified that the Flower pulls tightly toward the ribbed side of the Under-Wig Bar, add 1 drop of CA superglue into each pocket.")
    add_step("Step 3 (Wear It on Your Wig):", "Put on your wig, slip the smooth Under-Wig Magnet Bar underneath your wig cap mesh on your left temple (smooth flat side against your head, 4 grip ribs facing up against the inside of the wig), and hold the Flower over the outside of the wig — SNAP! It locks invisibly through the wig hair.")

    doc.add_page_break()

    # --- PAGE 3: METHOD B (3D-PRINTED HAIR FORK) + METHOD C (ALLIGATOR CLIP) ---
    add_heading("3.", "Method B: 100% 3D-Printed Slide-In Hair Fork (Zero Hardware Required)")
    add_centered_img(imgs["g3"], width_in=5.45)
    add_step("Step 1 (Slide & Click):", "Take the flat 3D-printed Twin-Prong Hair Fork (from Wig_Hardware_Kit_mm.stl). Line up its slotted flat tab with the Center Tunnel (underneath the CD3D bar on the back of the flower) and push it straight through until the two tiny side bumps click out the other side and the round collar stops against the tunnel.")
    add_step("Step 2 (Comb Into Wig):", "Slide the two wavy prongs straight down into your styled wig braid, weft netting, or hair bun just like a hair comb! (You can slide it in from either side to aim the fork downward or rearward to match your wig parting.)")

    add_heading("4.", "Method C: Store-Bought Metal Alligator Clip or Sew-In Wig Comb")
    add_centered_img(imgs["g4"], width_in=5.45)
    add_step("Alligator / Duckbill Clip (No Glue):", "Pinch open any standard 40–60 mm metal alligator hair clip (or French barrette) and slide ONLY the flat bottom metal prong through the Center Tunnel (under the CD3D bar). Release the clip — the top jaw stays on the outside so you can pinch it open anytime and clip straight onto your wig or natural hair!")
    add_step("Optional Pro Sew-In Toupee Wig Clip:", "For heavy convention choreography, wig stylists can also thread needle-and-thread (or floral wire) through the 4 small Ø2.3 mm corner holes around the center bar to stitch a 28–32 mm metal snap-comb wig clip flat onto the back.")

    doc.add_page_break()

    # --- PAGE 4: PRINT SETTINGS, OPTIONAL 4-COLOR AMS & MANNEQUIN FIT SHEET ---
    add_heading("5.", "Recommended Bambu Studio Print Settings & Optional 4-Color AMS")
    add_step("Why the Flower Prints Face-UP (+Z):", "Both .3mf profiles pre-orient the flower Face-UP on the build plate (only 44.9 mm tall). This keeps 100% of tree-support marks strictly on the hidden back (leaving every front petal & stamen silky-smooth!) and cuts 4-color AMS filament swaps by ~65%.")
    add_step("Featherweight Anti-Sag Settings (~23.5 g):", "Print at 0.16 mm layer height (0.12 mm optional), 3 wall loops, 12% Gyroid infill, with Organic Tree Supports (Build Plate Only, 0.20 mm Top Z-distance). Print Wig_Hardware_Kit_mm.stl flat on the bed with 0 supports.")
    add_step("Single-Color vs. 4-Color AMS (Never Forced!):", "No AMS? Open Lumine_Inteyvat_Hair_Flowers_SingleColor_Profile.3mf and print in Pearl/Matte White PLA. Have a 4-slot AMS? Open Lumine_Inteyvat_Hair_Flowers_4Color_AMS_Profile.3mf — all 4 canonical Khaenri'ah Inteyvat color zones are already pre-assigned in the Objects tree with zero hand-painting (Slot 1 = Pearl White Petals, Slot 2 = Pastel Sky-Blue Accent Petals, Slot 3 = Gold or Glow-in-the-Dark / Elemental Resonance Stamens, Slot 4 = Deep Indigo Rear Sepals & Mount)!")

    if seated_sheet.exists():
        add_centered_img(seated_sheet, width_in=7.15)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_docx)
    print(f"[Saved Word Guide] {out_docx}")

    # Export crisp matching PDF via local Microsoft Word COM!
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
    $doc = $word.Documents.Open('{str(out_docx.resolve())}', $false, $true)
    $doc.ExportAsFixedFormat('{str(out_pdf.resolve())}', 17)
    $doc.Close($false)
}} finally {{
    $word.Quit()
}}
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    print(f"[Saved PDF Guide]  {out_pdf}")


def main() -> None:
    if "--" in sys.argv:
        run_inside_blender()
        return

    drive_root = find_drive_root()
    mw66_dir = drive_root / "04_MakerWorld_Models" / "MW_66_Lumine_Inteyvat_Hair_Flowers"
    work_dir = mw66_dir / "04_Blender_Working"
    stl_dir = mw66_dir / "05_Final_STL_Under500k"
    photo_dir = mw66_dir / "07_Real_Print_Photos"
    guides_dir = mw66_dir / "08_Build_Guide"
    guides_dir.mkdir(parents=True, exist_ok=True)

    tmp_dir = work_dir / "_mw66_build_tmp"
    raw_dir = work_dir / "_mw66_guide_renders_raw"
    doc_img_dir = guides_dir / "Guide_Illustrations"

    hw_stl_p = str(stl_dir / "Lumine_Inteyvat_Hair_Flowers_Wig_Hardware_Kit_mm.stl")
    sh_stl, fk_stl, rg_stl = split_hw_kit_components_host(hw_stl_p, raw_dir)
    stats = json.loads((tmp_dir / "mw66_engineering_stats.json").read_text(encoding="utf-8"))
    cfg = {
        "raw_dir": str(raw_dir),
        "ams_stls": stats["ams_stls"],
        "wigmount_stl": str(stl_dir / "Lumine_Inteyvat_Hair_Flowers_WigMount_mm.stl"),
        "hw_stl": hw_stl_p,
        "sh_stl": sh_stl,
        "fk_stl": fk_stl,
        "rg_stl": rg_stl,
        "head_stl": str(HEAD_MANNEQUIN_STL),
        "z_face_mm": stats["z_face_mm"],
    }
    if "--docs-only" not in sys.argv:
        subprocess.run([str(BLENDER_EXE), "--background", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg)], check=True)

    poster_out = photo_dir / "05_Lumine_Wig_Attachment_How_It_Works_Guide.jpg"
    imgs = compose_instructional_graphics(raw_dir, doc_img_dir, poster_out)

    # Save Word .docx + .pdf right in MW_66 root (for immediate access) AND in 08_Build_Guide/!
    out_docx = mw66_dir / "Lumine_Inteyvat_Wig_Attachment_And_Print_Guide.docx"
    out_pdf = mw66_dir / "Lumine_Inteyvat_Wig_Attachment_And_Print_Guide.pdf"
    seated_sheet = photo_dir / "04_Lumine_Inteyvat_Hair_Flowers_Engineered_Kit_Sheet.jpg"
    build_word_and_pdf_guide(imgs, seated_sheet, out_docx, out_pdf)

    import shutil
    shutil.copy2(out_docx, guides_dir / out_docx.name)
    shutil.copy2(out_pdf, guides_dir / out_pdf.name)
    print("[Done] Generated Word .docx + .pdf + 4 step-by-step visual diagrams!")


if __name__ == "__main__":
    main()
