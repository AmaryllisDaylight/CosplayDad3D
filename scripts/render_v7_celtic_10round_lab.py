#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Studio Renderer for V7 Irish Celtic & Woven 10-Round Lab
==============================================================================
For each Winner (`W1` Cathedral Knot, `W2` Diamond Plait, `W3` Triquetra Lames) and requested round(s):
  1. `{stem}_{R}_A_ConceptVs3DClay.png`: Left = Original Selected 2D Concept Image; Right = 1:1 `#FFFFFF` 3D Clay STL!
  2. `{stem}_{R}_B_4View_Bronze_Sides_InnerBore.png`: Irish Chased Bronze/Silver (0°) | +58° Profile | -58° Profile | 180° Inner Bore.
  3. `{stem}_{R}_C_RakingWeaveMacro.png`: Raking studio clay macro on the over-and-under chased ribbon tunnels!
  4. `--evolution-grids`: Renders 2-row 10-Round Evolution Sheets (`Concept + R01..R10 + Switch Twin`) for W1, W2, W3
     plus `00_Top3_R10_MasterSwitch_And_ForearmFit_Showdown.png`!
"""

from __future__ import annotations

import math
from pathlib import Path
import subprocess
import sys

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


WINNERS = [
    ("W1", "V7_W1_CathedralKnot",  "Concept_10_Openwork_Cathedral_Knot.jpg",  (0.62, 0.56, 0.44), 0.72, 0.30),
    ("W2", "V7_W2_DiamondPlait",   "Concept_02_Diamond_Plait_VChevron.jpg",   (0.56, 0.44, 0.28), 0.68, 0.32),
    ("W3", "V7_W3_TriquetraLames", "Concept_04_Triquetra_VChevron_Lames.jpg", (0.64, 0.65, 0.68), 0.78, 0.28),
]


def find_winner_round_stl(lab_dir: Path, stem: str, rcode: str, prefer_default_mode: bool = True, wid: str = "W1") -> Path | None:
    default_tag = "EmberCore" if wid == "W1" else "Solid"
    if prefer_default_mode:
        p0 = lab_dir / f"{stem}_{rcode}_{default_tag}.stl"
        if p0.is_file():
            return p0
    cands = sorted(lab_dir.glob(f"{stem}_{rcode}_*.stl"))
    return cands[0] if cands else None


def compose_concept_vs_clay_sheet(concept_jpg: Path, raw_clay_png: Path, out_png: Path, title_left: str, title_right: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    if not raw_clay_png.is_file():
        return
    with Image.open(raw_clay_png) as im_r:
        if im_r.mode == "RGBA":
            wbg = Image.new("RGBA", im_r.size, (255, 255, 255, 255))
            clay_rgb = Image.alpha_composite(wbg, im_r).convert("RGB")
        else:
            clay_rgb = im_r.convert("RGB")

    pw, ph = 780, 1080
    sheet = Image.new("RGB", (pw * 2, ph), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 21)
    except Exception:
        font = ImageFont.load_default()

    # Auto-crop transparent/white margins on clay_rgb so 3D STL matches the exact ~84% vertical frame scale of the 2D Concept!
    from PIL import ImageChops
    bg_w = Image.new("RGB", clay_rgb.size, (255, 255, 255))
    diff = ImageChops.difference(clay_rgb, bg_w)
    bbox = diff.getbbox()
    if bbox:
        pad = 22
        x0 = max(0, bbox[0] - pad)
        y0 = max(0, bbox[1] - pad)
        x1 = min(clay_rgb.width, bbox[2] + pad)
        y1 = min(clay_rgb.height, bbox[3] + pad)
        clay_rgb = clay_rgb.crop((x0, y0, x1, y1))

    if concept_jpg.is_file():
        with Image.open(concept_jpg) as im_c:
            c_rgb = im_c.convert("RGB")
            diff_c = ImageChops.difference(c_rgb, Image.new("RGB", c_rgb.size, (255, 255, 255)))
            bb_c = diff_c.getbbox()
            if bb_c:
                c_rgb = c_rgb.crop((max(0, bb_c[0] - 22), max(0, bb_c[1] - 22), min(c_rgb.width, bb_c[2] + 22), min(c_rgb.height, bb_c[3] + 22)))
            c_rgb.thumbnail((pw - 44, ph - 92), Image.Resampling.LANCZOS)
            sheet.paste(c_rgb, ((pw - c_rgb.width) // 2, 52 + (ph - 60 - c_rgb.height) // 2))

    clay_rgb.thumbnail((pw - 44, ph - 92), Image.Resampling.LANCZOS)
    sheet.paste(clay_rgb, (pw + (pw - clay_rgb.width) // 2, 52 + (ph - 60 - clay_rgb.height) // 2))

    draw.rectangle([0, 0, pw * 2, 44], fill=(242, 244, 248))
    draw.line([(0, 44), (pw * 2, 44)], fill=(208, 213, 222), width=2)
    draw.line([(pw, 0), (pw, ph)], fill=(220, 224, 230), width=2)
    draw.text((20, 11), title_left, fill=(26, 30, 38), font=font)
    draw.text((pw + 20, 11), title_right, fill=(26, 30, 38), font=font)
    sheet.save(out_png, format="PNG")
    if raw_clay_png != out_png and raw_clay_png.is_file():
        raw_clay_png.unlink()


def stamp_header(png_path: Path, labels: list[str], white_bg: bool = False) -> None:
    from PIL import Image, ImageDraw, ImageFont

    if not png_path.is_file():
        return
    with Image.open(png_path) as im:
        if white_bg and im.mode == "RGBA":
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            rgb = Image.alpha_composite(bg, im).convert("RGB")
        else:
            rgb = im.convert("RGB")
    w, _ = rgb.size
    draw = ImageDraw.Draw(rgb)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", max(18, int(w * 0.0135)))
    except Exception:
        font = ImageFont.load_default()
    draw.rectangle([0, 0, w, 40], fill=(242, 244, 248) if white_bg else (16, 19, 26))
    draw.line([(0, 40), (w, 40)], fill=(210, 214, 222) if white_bg else (55, 65, 82), width=2)
    col_w = w / max(1, len(labels))
    for i, lbl in enumerate(labels):
        cx = int((i + 0.5) * col_w)
        bb = draw.textbbox((0, 0), lbl, font=font)
        draw.text((max(8, cx - (bb[2] - bb[0]) // 2), 10), lbl, fill=(26, 30, 38) if white_bg else (232, 236, 242), font=font)
    rgb.save(png_path, format="PNG")


def run_in_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)

    rounds: list[str] = []
    if "--rounds" in argv:
        idx = argv.index("--rounds") + 1
        while idx < len(argv) and not argv[idx].startswith("--"):
            rounds.append(argv[idx])
            idx += 1
    do_evo = "--evolution-grids" in argv

    def setup_scene(res_x=1400, res_y=1200, samples=42, target_z=116.0, mode="dark_stage", wide=False):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dev_type]
                if gpus:
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.image_settings.file_format = "PNG"
        enum_ids = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
        scene.view_settings.view_transform = "AgX" if "AgX" in enum_ids else "Standard"

        world = bpy.data.worlds.new("W")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")

        def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = size
            ld.color = color
            lo = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (mathutils.Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()

        e_sc = 2.35 if wide else 1.0
        s_sc = 1.80 if wide else 1.0
        if mode == "white_clay":
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"
            scene.view_settings.exposure = 0.22
            if bg:
                bg.inputs[0].default_value = (0.72, 0.72, 0.73, 1.0)
                bg.inputs[1].default_value = 0.38
            add_area("KeyTopLeft", (-370, -480, target_z + 240), (0, 0, target_z), 142000 * e_sc, 250 * s_sc, (1.0, 0.99, 0.98))
            add_area("FillRight",  ( 400, -460, target_z -  15), (0, 0, target_z),  63000 * e_sc, 300 * s_sc, (0.96, 0.98, 1.0))
            add_area("TopGrazing", (   0, -240, target_z + 360), (0, 0, target_z),  55000 * e_sc, 220 * s_sc, (1.0, 1.0, 1.0))
        else:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.view_settings.exposure = 0.18
            if bg:
                bg.inputs[0].default_value = (0.022, 0.025, 0.034, 1.0)
                bg.inputs[1].default_value = 0.32
            add_area("KeyLight",  (-380, -430, target_z + 205), (0, 0, target_z), 156000 * e_sc, 240 * s_sc, (1.0, 0.96, 0.90))
            add_area("FillLight", ( 380, -370, target_z +  40), (0, 0, target_z),  56000 * e_sc, 290 * s_sc, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  430, target_z + 160), (0, 0, target_z), 100000 * e_sc, 270 * s_sc, (1.0, 0.90, 0.78))

    def make_sculpt_clay_mat():
        m = bpy.data.materials.new("SculptGreyClay")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.14
        ramp.color_ramp.elements[0].color = (0.115, 0.113, 0.110, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.63, 0.625, 0.618, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.48
        return m

    def make_celtic_metal_mat(name, hi_rgb, met=0.72, rough=0.30):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.5
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.18
        ramp.color_ramp.elements[0].color = (hi_rgb[0] * 0.09, hi_rgb[1] * 0.09, hi_rgb[2] * 0.09, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (*hi_rgb, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        return m

    def make_solid_mat(name, rgba, metallic=0.05, rough=0.65, emission_rgb=None, emission_str=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if emission_rgb is not None and emission_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_str
        return m

    def add_studio_floor(z=0.0):
        bpy.ops.mesh.primitive_plane_add(size=5200, location=(0, 0, z))
        bpy.context.active_object.data.materials.append(make_solid_mat("DarkStage", (0.020, 0.023, 0.030, 1.0)))

    def import_stl(path: Path, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0), split_deg=42.0):
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.active_object
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle = True
        es.split_angle = math.radians(split_deg)
        wn = obj.modifiers.new("WN", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        obj.data.update()
        return obj

    def set_cam(loc, target, lens=72.0):
        cd = bpy.data.cameras.new("Cam")
        cd.lens = lens
        cd.clip_start = 1.0
        cd.clip_end = 7000.0
        co = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(co)
        co.location = loc
        co.rotation_euler = (mathutils.Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = co

    for rcode in rounds:
        for wid, stem, _cjpg, m_rgb, met_v, rgh_v in WINNERS:
            stl_p = find_winner_round_stl(lab_dir, stem, rcode, prefer_default_mode=True, wid=wid)
            if stl_p is None or not stl_p.is_file():
                continue

            # Raw clay single render (composited next to Concept image in post!)
            raw_a = pic_dir / f"_{stem}_{rcode}_raw_clay.png"
            setup_scene(res_x=860, res_y=1140, samples=42, target_z=116.0, mode="white_clay")
            import_stl(stl_p, make_sculpt_clay_mat(), loc=(0, 0, 0), rot_deg=(0, 0, 0.0))
            set_cam(loc=(0, -880, 120), target=(0, 0, 116), lens=72.0)
            bpy.context.scene.render.filepath = str(raw_a)
            bpy.ops.render.render(write_still=True)

            # B: 4-View (Chased Metal Front | +58° Profile | -58° Profile | 180° Smooth Inner Bore)
            out_b = pic_dir / f"{stem}_{rcode}_B_4View_Metal_Sides_InnerBore.png"
            setup_scene(res_x=2100, res_y=1200, samples=44, target_z=116.0, mode="dark_stage", wide=True)
            add_studio_floor(z=0.0)
            mmat = make_celtic_metal_mat(f"CelticMetal_{wid}", m_rgb, met=met_v, rough=rgh_v)
            clay_b = make_sculpt_clay_mat()
            import_stl(stl_p, mmat,   loc=(-208.0, 0, 0), rot_deg=(0, 0,   0.0))
            import_stl(stl_p, clay_b, loc=( -69.0, 0, 0), rot_deg=(0, 0, +58.0))
            import_stl(stl_p, clay_b, loc=( +69.0, 0, 0), rot_deg=(0, 0, -58.0))
            import_stl(stl_p, clay_b, loc=(+208.0, 0, 0), rot_deg=(0, 0, 180.0))
            set_cam(loc=(0, -1240, 128), target=(0, 0, 116), lens=68.0)
            bpy.context.scene.render.filepath = str(out_b)
            bpy.ops.render.render(write_still=True)

            # C: Dual Raking Macro (Left = Upper Crest/Crown Weave Macro; Right = Mid/Lower Over-Under Weave Tunnels!)
            out_c = pic_dir / f"{stem}_{rcode}_C_RakingWeaveMacro.png"
            setup_scene(res_x=1720, res_y=1060, samples=46, target_z=120.0, mode="dark_stage")
            add_studio_floor(z=-120.0)
            clay_m = make_sculpt_clay_mat()
            import_stl(stl_p, clay_m, loc=(-62.0, 0, -58.0), rot_deg=(4.0, 0, -14.0))
            import_stl(stl_p, clay_m, loc=(+62.0, 0, +38.0), rot_deg=(0.0, 0, +16.0))
            set_cam(loc=(0, -475, 126), target=(0, -28, 120), lens=74.0)
            bpy.context.scene.render.filepath = str(out_c)
            bpy.ops.render.render(write_still=True)

    if do_evo:
        # 1. Per-Winner 10-Round Evolution Lineup (`R01..R05` Top Row, `R06..R10 + Twin` Bottom Row!)
        xs6 = [-325.0, -195.0, -65.0, +65.0, +195.0, +325.0]
        for wid, stem, _cjpg, m_rgb, met_v, rgh_v in WINNERS:
            out_ev = pic_dir / f"00_{wid}_10Round_Evolution_R01_to_R10.png"
            setup_scene(res_x=2440, res_y=1580, samples=44, target_z=240.0, mode="white_clay", wide=True)
            clay = make_sculpt_clay_mat()
            top_r = [find_winner_round_stl(lab_dir, stem, f"R0{i}", True, wid) for i in range(1, 6)]
            for sp, x0 in zip(top_r, xs6[:5]):
                if sp and sp.is_file():
                    import_stl(sp, clay, loc=(x0 + 65.0, 0, 255.0), rot_deg=(0, 0, 0.0))
            twin_tag = "Solid" if wid == "W1" else "EmberCore"
            twin_stl = lab_dir / f"{stem}_R10_{twin_tag}.stl"
            bot_r = [find_winner_round_stl(lab_dir, stem, f"R0{i}", True, wid) for i in range(6, 10)] + [
                find_winner_round_stl(lab_dir, stem, "R10", True, wid),
                twin_stl if twin_stl.is_file() else None,
            ]
            for sp, x0 in zip(bot_r, xs6):
                if sp and sp.is_file():
                    import_stl(sp, clay, loc=(x0, 0, 0.0), rot_deg=(0, 0, 0.0))
            set_cam(loc=(0, -1780, 245), target=(0, 0, 240), lens=68.0)
            bpy.context.scene.render.filepath = str(out_ev)
            bpy.ops.render.render(write_still=True)

        # 2. Top-3 R10 Master Trio & EmberCore Glow Showdown!
        out_trio = pic_dir / "00_Top3_R10_MasterSwitch_And_ForearmFit_Showdown.png"
        setup_scene(res_x=2480, res_y=1240, samples=48, target_z=116.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        ember = make_solid_mat("EmberGlow", (1.0, 0.55, 0.12, 1.0), emission_rgb=(1.0, 0.45, 0.08), emission_str=15.0)
        skin = make_solid_mat("ForearmSkin", (0.72, 0.58, 0.48, 1.0), metallic=0.0, rough=0.55)
        arm_stl = lab_dir / "V7_Celtic_Verify_5ft9_195lb_Forearm_Right_mm.stl"

        w1_ec = lab_dir / "V7_W1_CathedralKnot_R10_EmberCore.stl"
        w1_so = lab_dir / "V7_W1_CathedralKnot_R10_Solid.stl"
        w2_so = lab_dir / "V7_W2_DiamondPlait_R10_Solid.stl"
        w2_ec = lab_dir / "V7_W2_DiamondPlait_R10_EmberCore.stl"
        w3_so = lab_dir / "V7_W3_TriquetraLames_R10_Solid.stl"

        m1 = make_celtic_metal_mat("M1", WINNERS[0][3], WINNERS[0][4], WINNERS[0][5])
        m2 = make_celtic_metal_mat("M2", WINNERS[1][3], WINNERS[1][4], WINNERS[1][5])
        m3 = make_celtic_metal_mat("M3", WINNERS[2][3], WINNERS[2][4], WINNERS[2][5])

        if w1_ec.is_file():
            import_stl(w1_ec, m1, loc=(-290.0, 0, 0), rot_deg=(0, 0, -8.0))
            bpy.ops.mesh.primitive_cylinder_add(radius=23.0, depth=170.0, location=(-290.0, -4.0, 108.0))
            gc = bpy.context.active_object
            gc.scale = (1.16, 0.80, 1.0)
            gc.data.materials.append(ember)
        if w1_so.is_file():
            import_stl(w1_so, m1, loc=(-145.0, 0, 0), rot_deg=(0, 0, -8.0))
        if w2_so.is_file():
            import_stl(w2_so, m2, loc=(0.0, 0, 0), rot_deg=(0, 0, -8.0))
        if w3_so.is_file():
            import_stl(w3_so, m3, loc=(+145.0, 0, 0), rot_deg=(0, 0, -8.0))
        if w2_ec.is_file():
            import_stl(w2_ec, m2, loc=(+290.0, 0, 0), rot_deg=(0, 0, -24.0))
            if arm_stl.is_file():
                import_stl(arm_stl, skin, loc=(+290.0, 0, 0), rot_deg=(0, 0, -24.0), split_deg=55.0)
        set_cam(loc=(0, -1480, 130), target=(0, 0, 116), lens=68.0)
        bpy.context.scene.render.filepath = str(out_trio)
        bpy.ops.render.render(write_still=True)


def main() -> None:
    if "--blender-internal" in sys.argv:
        run_in_blender()
        return

    import v7_celtic_woven_10round_forge as vf7

    lab_dir = vf7.get_v7_celtic_lab_dir()
    cdir = lab_dir / "Concepts_10"
    pic_dir = lab_dir / "Pictures"

    extra = sys.argv[1:]
    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--blender-internal",
        "--lab-dir",
        str(lab_dir),
        *extra,
    ]
    print(f"[Render V7 Celtic 10-Round Lab] Running Blender 5.2 Cycles: {' '.join(extra)}", flush=True)
    subprocess.run(cmd, check=True)

    if "--rounds" in extra:
        idx = extra.index("--rounds") + 1
        while idx < len(extra) and not extra[idx].startswith("--"):
            rc = extra[idx]
            for wid, stem, cjpg, *_ in WINNERS:
                raw_a = pic_dir / f"_{stem}_{rc}_raw_clay.png"
                out_a = pic_dir / f"{stem}_{rc}_A_ConceptVs3DClay.png"
                compose_concept_vs_clay_sheet(
                    cdir / cjpg,
                    raw_a,
                    out_a,
                    f"LEFT: Selected 2D Concept ({wid})",
                    f"RIGHT: Programmatic 3D STL ({stem} {rc})",
                )
                stamp_header(
                    pic_dir / f"{stem}_{rc}_B_4View_Metal_Sides_InnerBore.png",
                    [f"{wid} {rc} Chased Metal (0°)", f"{wid} {rc} Profile (+58°)", f"{wid} {rc} Profile (-58°)", f"{wid} {rc} Smooth Bore (180°)"],
                    white_bg=False,
                )
                stamp_header(
                    pic_dir / f"{stem}_{rc}_C_RakingWeaveMacro.png",
                    [f"{wid} {rc} UPPER MACRO: Crest & Rib Framing", f"{wid} {rc} WEAVE MACRO: Over-Under Chased Ribbons"],
                    white_bg=False,
                )
            idx += 1

    if "--evolution-grids" in extra:
        for wid, *_ in WINNERS:
            stamp_header(
                pic_dir / f"00_{wid}_10Round_Evolution_R01_to_R10.png",
                [f"TOP: {wid} R01 -> R02 -> R03 -> R04 -> R05", f"BOTTOM: {wid} R06 -> R07 -> R08 (Overdrive) -> R09 -> R10 -> Switch Twin"],
                white_bg=True,
            )
        stamp_header(
            pic_dir / "00_Top3_R10_MasterSwitch_And_ForearmFit_Showdown.png",
            ["W1 R10 EmberCore Backlit", "W1 R10 Solid Twin", "W2 R10 Diamond Plait Solid", "W3 R10 Triquetra Lames", "W2 R10 EmberCore + Arm Fit"],
            white_bg=False,
        )


if __name__ == "__main__":
    main()
