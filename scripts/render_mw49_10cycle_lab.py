#!/usr/bin/env python3
"""
Apples-to-Apples RTX 3090 OPTIX Cycles Studio Renderer for V6 MW_49 10-Cycle Sweetspot Lab
==========================================================================================
Imports the locked `MW_49AL` reference STL STRICTLY READ-ONLY into the exact same Blender 5.2
Cycles camera, lens, and clay/bog-oak shaders as every programmatic cycle (`C01`..`C10`):
  - `C00_MW49AL_GoldTarget_4View_Reference.png`: Baseline 4-view of `MW_49AL` in our exact rig.
  - `CXX_A_1to1_SideBySide_vs_MW49AL.png`: Left = `MW_49AL` (Gold 9.5), Right = `MW49_Prog_CXX` (#FFFFFF 1:1 Clay).
  - `CXX_B_4View_Weathered_Sides_And_InnerBore.png`: Weathered Bog-Oak Front | +65° Left Plank | -65° Right Plank | 180° Inner Bore.
  - `CXX_C_DualMacro_Crown_And_TrunkCuff.png`: Left = Upper Rim Toadstools & Oak Crown Macro | Right = Lashed Trunk, Bays & V-Cuff Macro.
  - `--evolution-grid`: `00_10Cycle_Evolution_Grid_C01_to_C10_vs_MW49AL.png` (2-row 11-bracer 1:1 clay evolution sheet!).
  - `--switch-showdown`: `C10_D_MasterSwitch_Solid_vs_EmberCore_vs_MW49AL_ForearmFit.png`!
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


def find_cycle_stl(lab_dir: Path, code: str) -> Path | None:
    if code == "C10":
        cands = sorted(lab_dir.glob("MW49_Prog_C10_*Solid*.stl")) + sorted(lab_dir.glob("MW49_Prog_C10_*.stl"))
    else:
        cands = sorted(lab_dir.glob(f"MW49_Prog_{code}_*.stl"))
    for c in cands:
        if "EmberCore_Backlit" not in c.name or code == "C10_EC":
            return c
    return cands[0] if cands else None


def stamp_clean_banner_and_white_bg(png_path: Path, labels: list[str], white_bg: bool = False) -> None:
    from PIL import Image, ImageDraw, ImageFont

    if not png_path.is_file():
        return
    with Image.open(png_path) as im:
        if white_bg and im.mode == "RGBA":
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            rgb = Image.alpha_composite(bg, im).convert("RGB")
        else:
            rgb = im.convert("RGB")

    w, h = rgb.size
    draw = ImageDraw.Draw(rgb)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", max(18, int(w * 0.014)))
    except Exception:
        font = ImageFont.load_default()

    bar_h = 40
    if white_bg:
        draw.rectangle([0, 0, w, bar_h], fill=(244, 245, 247))
        draw.line([(0, bar_h), (w, bar_h)], fill=(210, 214, 220), width=2)
        txt_fill = (28, 32, 38)
    else:
        draw.rectangle([0, 0, w, bar_h], fill=(16, 19, 26))
        draw.line([(0, bar_h), (w, bar_h)], fill=(55, 65, 82), width=2)
        txt_fill = (232, 236, 242)

    n = max(1, len(labels))
    col_w = w / n
    for idx, lbl in enumerate(labels):
        cx = int((idx + 0.5) * col_w)
        bbox = draw.textbbox((0, 0), lbl, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((max(8, cx - tw // 2), 10), lbl, fill=txt_fill, font=font)

    rgb.save(png_path, format="PNG")


def run_in_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    gold_stl = Path(argv[argv.index("--gold-stl") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)

    cycles_to_render: list[str] = []
    if "--codes" in argv:
        idx = argv.index("--codes") + 1
        while idx < len(argv) and not argv[idx].startswith("--"):
            cycles_to_render.append(argv[idx])
            idx += 1

    do_evolution = "--evolution-grid" in argv
    do_switch = "--switch-showdown" in argv

    def setup_scene(res_x=1500, res_y=1300, samples=44, target_z=107.0, mode="dark_stage", wide=False):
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
            add_area("KeyTopLeft", (-360, -470, target_z + 230), (0, 0, target_z), 138000 * e_sc, 250 * s_sc, (1.0, 0.99, 0.98))
            add_area("FillRight",  ( 390, -450, target_z -  15), (0, 0, target_z),  62000 * e_sc, 300 * s_sc, (0.96, 0.98, 1.0))
            add_area("TopGrazing", (   0, -230, target_z + 350), (0, 0, target_z),  54000 * e_sc, 220 * s_sc, (1.0, 1.0, 1.0))
        else:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.view_settings.exposure = 0.18
            if bg:
                bg.inputs[0].default_value = (0.022, 0.025, 0.034, 1.0)
                bg.inputs[1].default_value = 0.32
            add_area("KeyLight",  (-370, -420, target_z + 195), (0, 0, target_z), 152000 * e_sc, 240 * s_sc, (1.0, 0.96, 0.90))
            add_area("FillLight", ( 370, -360, target_z +  35), (0, 0, target_z),  55000 * e_sc, 290 * s_sc, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  420, target_z + 155), (0, 0, target_z),  98000 * e_sc, 270 * s_sc, (1.0, 0.90, 0.78))

    def make_sculpt_clay_mat():
        m = bpy.data.materials.new("SculptGreyClay")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.2
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.14
        ramp.color_ramp.elements[0].color = (0.120, 0.118, 0.115, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.625, 0.620, 0.612, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.50
        return m

    def make_bog_oak_mat():
        m = bpy.data.materials.new("BogOakDruid")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[0].color = (0.045, 0.032, 0.020, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.46, 0.34, 0.21, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.14
        bsdf.inputs["Roughness"].default_value = 0.45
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

    def add_studio_floor(size=5200, z=0.0):
        bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
        pl = bpy.context.active_object
        pl.data.materials.append(make_solid_mat("DarkStage", (0.020, 0.023, 0.030, 1.0), metallic=0.05, rough=0.70))

    def import_stl(path: Path, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0), split_deg=44.0):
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

    # 0. Baseline Reference Render of MW_49AL in the EXACT same 4-view studio rig!
    ref_4v = pic_dir / "C00_MW49AL_GoldTarget_4View_Reference.png"
    if not ref_4v.is_file() and gold_stl.is_file():
        setup_scene(res_x=2100, res_y=1200, samples=46, target_z=107.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        oak = make_bog_oak_mat()
        clay = make_sculpt_clay_mat()
        import_stl(gold_stl, oak,  loc=(-205.0, 0, 0), rot_deg=(0, 0,   0.0))
        import_stl(gold_stl, clay, loc=( -68.0, 0, 0), rot_deg=(0, 0, +65.0))
        import_stl(gold_stl, clay, loc=( +68.0, 0, 0), rot_deg=(0, 0, -65.0))
        import_stl(gold_stl, clay, loc=(+205.0, 0, 0), rot_deg=(0, 0, 180.0))
        set_cam(loc=(0, -1180, 122), target=(0, 0, 107), lens=68.0)
        bpy.context.scene.render.filepath = str(ref_4v)
        bpy.ops.render.render(write_still=True)

    # 1. Per-Cycle A (1:1 Side-by-Side vs MW_49AL), B (4-View), and C (Dual Macro: Crown Toadstools + Trunk/Cuff)
    for code in cycles_to_render:
        c_stl = find_cycle_stl(lab_dir, code)
        if c_stl is None or not c_stl.is_file():
            continue

        # A: 1-to-1 Pure #FFFFFF Clay Side-by-Side vs MW_49AL Gold Target
        out_a = pic_dir / f"{code}_A_1to1_SideBySide_vs_MW49AL.png"
        setup_scene(res_x=1560, res_y=1280, samples=44, target_z=107.0, mode="white_clay")
        clay = make_sculpt_clay_mat()
        if gold_stl.is_file():
            import_stl(gold_stl, clay, loc=(-72.0, 0, 0), rot_deg=(0, 0, 0.0))
        import_stl(c_stl, clay, loc=(+72.0, 0, 0), rot_deg=(0, 0, 0.0))
        set_cam(loc=(0, -860, 114), target=(0, 0, 107), lens=72.0)
        bpy.context.scene.render.filepath = str(out_a)
        bpy.ops.render.render(write_still=True)

        # B: 4-View (Bog-Oak Front | +65° Left Plank/Knots | -65° Right Plank/Knots | 180° Smooth Inner Bore)
        out_b = pic_dir / f"{code}_B_4View_Weathered_Sides_And_InnerBore.png"
        setup_scene(res_x=2100, res_y=1200, samples=46, target_z=107.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        oak = make_bog_oak_mat()
        clay_b = make_sculpt_clay_mat()
        import_stl(c_stl, oak,    loc=(-205.0, 0, 0), rot_deg=(0, 0,   0.0))
        import_stl(c_stl, clay_b, loc=( -68.0, 0, 0), rot_deg=(0, 0, +65.0))
        import_stl(c_stl, clay_b, loc=( +68.0, 0, 0), rot_deg=(0, 0, -65.0))
        import_stl(c_stl, clay_b, loc=(+205.0, 0, 0), rot_deg=(0, 0, 180.0))
        set_cam(loc=(0, -1180, 122), target=(0, 0, 107), lens=68.0)
        bpy.context.scene.render.filepath = str(out_b)
        bpy.ops.render.render(write_still=True)

        # C: Dual Macro (Left = Upper Rim Toadstools/Underside Gills & Oak Crown; Right = Lashed Trunk, Bays & V-Cuff)
        out_c = pic_dir / f"{code}_C_DualMacro_Crown_And_TrunkCuff.png"
        setup_scene(res_x=1760, res_y=1080, samples=48, target_z=120.0, mode="dark_stage")
        add_studio_floor(z=-120.0)
        clay_m = make_sculpt_clay_mat()
        # Shift left instance down by -66mm so its Z=186mm crown sits at Z=120mm, tilted -12° pitch to peek under caps!
        import_stl(c_stl, clay_m, loc=(-62.0, 0, -66.0), rot_deg=(8.0, 0, -12.0))
        # Shift right instance up by +42mm so its Z=0..145mm trunk/lashings/V-cuff sit centered at Z=120mm!
        import_stl(c_stl, clay_m, loc=(+62.0, 0, +44.0), rot_deg=(0.0, 0, +14.0))
        set_cam(loc=(0, -470, 124), target=(0, -28, 120), lens=74.0)
        bpy.context.scene.render.filepath = str(out_c)
        bpy.ops.render.render(write_still=True)

    # 2. All-10-Cycle Evolution Lineup Grid (`MW_49AL` + `C01`..`C10` in 2 clean 1:1 Clay rows!)
    if do_evolution:
        out_ev = pic_dir / "00_10Cycle_Evolution_Grid_C01_to_C10_vs_MW49AL.png"
        setup_scene(res_x=2480, res_y=1580, samples=46, target_z=230.0, mode="white_clay", wide=True)
        clay = make_sculpt_clay_mat()
        # Top row (Z = +245): MW_49AL Target, C01, C02, C03, C04, C05
        top_codes = [("GOLD", gold_stl)] + [(f"C0{i}", find_cycle_stl(lab_dir, f"C0{i}")) for i in range(1, 6)]
        xs6 = [-325.0, -195.0, -65.0, +65.0, +195.0, +325.0]
        for (_lbl, sp), x0 in zip(top_codes, xs6):
            if sp is not None and sp.is_file():
                import_stl(sp, clay, loc=(x0, 0, 242.0), rot_deg=(0, 0, 0.0))
        # Bottom row (Z = 0): C06, C07, C08 (Overdrive), C09, C10 (Sweetspot Solid), C10_EC (EmberCore Backlit)
        ec_stl = sorted(lab_dir.glob("MW49_Prog_C10_*EmberCore_Backlit*.stl"))
        bot_codes = [
            ("C06", find_cycle_stl(lab_dir, "C06")),
            ("C07", find_cycle_stl(lab_dir, "C07")),
            ("C08", find_cycle_stl(lab_dir, "C08")),
            ("C09", find_cycle_stl(lab_dir, "C09")),
            ("C10", find_cycle_stl(lab_dir, "C10")),
            ("C10_EC", ec_stl[0] if ec_stl else None),
        ]
        for (_lbl, sp), x0 in zip(bot_codes, xs6):
            if sp is not None and sp.is_file():
                import_stl(sp, clay, loc=(x0, 0, 0.0), rot_deg=(0, 0, 0.0))
        set_cam(loc=(0, -1720, 232), target=(0, 0, 228), lens=68.0)
        bpy.context.scene.render.filepath = str(out_ev)
        bpy.ops.render.render(write_still=True)

    # 3. Master Switch Showdown (`MW_49AL Gold` vs `C10 Solid` vs `C10 EmberCore Glowing` vs `C10 Forearm Fit`)
    if do_switch:
        out_sw = pic_dir / "C10_D_MasterSwitch_Solid_vs_EmberCore_vs_MW49AL_ForearmFit.png"
        setup_scene(res_x=2300, res_y=1200, samples=48, target_z=107.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        oak = make_bog_oak_mat()
        clay = make_sculpt_clay_mat()
        skin = make_solid_mat("ForearmSkin", (0.72, 0.58, 0.48, 1.0), metallic=0.0, rough=0.55)
        ember = make_solid_mat("EmberGlow", (1.0, 0.52, 0.12, 1.0), metallic=0.0, rough=0.25, emission_rgb=(1.0, 0.45, 0.08), emission_str=14.0)

        c10_solid = find_cycle_stl(lab_dir, "C10")
        ec_list = sorted(lab_dir.glob("MW49_Prog_C10_*EmberCore_Backlit*.stl"))
        c10_ec = ec_list[0] if ec_list else None
        arm_stl = lab_dir / "MW49_Verify_5ft9_195lb_Forearm_Right_mm.stl"

        if gold_stl.is_file():
            import_stl(gold_stl, oak, loc=(-225.0, 0, 0), rot_deg=(0, 0, -10.0))
        if c10_solid and c10_solid.is_file():
            import_stl(c10_solid, oak, loc=(-75.0, 0, 0), rot_deg=(0, 0, -10.0))
        if c10_ec and c10_ec.is_file():
            import_stl(c10_ec, oak, loc=(+75.0, 0, 0), rot_deg=(0, 0, -10.0))
            # Add internal glowing EmberCore diffuser cylinder inside C10_EC!
            bpy.ops.mesh.primitive_cylinder_add(radius=24.0, depth=156.0, location=(+75.0, -4.0, 102.0))
            glow_cyl = bpy.context.active_object
            glow_cyl.scale = (1.18, 0.82, 1.0)
            glow_cyl.data.materials.append(ember)
        if c10_solid and c10_solid.is_file():
            import_stl(c10_solid, clay, loc=(+225.0, 0, 0), rot_deg=(0, 0, -28.0))
            if arm_stl.is_file():
                import_stl(arm_stl, skin, loc=(+225.0, 0, 0), rot_deg=(0, 0, -28.0), split_deg=55.0)
        set_cam(loc=(0, -1280, 122), target=(0, 0, 107), lens=68.0)
        bpy.context.scene.render.filepath = str(out_sw)
        bpy.ops.render.render(write_still=True)


def main() -> None:
    if "--blender-internal" in sys.argv:
        run_in_blender()
        return

    import mw49_druid_10cycle_forge as f49

    lab_dir = f49.get_v6_mw49_lab_dir()
    gold_stl = f49.get_mw49_gold_reference_stl()
    pic_dir = lab_dir / "Pictures"

    extra_args = sys.argv[1:]
    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--blender-internal",
        "--lab-dir",
        str(lab_dir),
        "--gold-stl",
        str(gold_stl),
        *extra_args,
    ]
    print(f"[Render MW49 10-Cycle Lab] Running Blender 5.2 Cycles: {' '.join(extra_args)}", flush=True)
    subprocess.run(cmd, check=True)

    # Post-composite clean pure #FFFFFF backgrounds + unambiguous comparison headers!
    ref_4v = pic_dir / "C00_MW49AL_GoldTarget_4View_Reference.png"
    if ref_4v.is_file():
        stamp_clean_banner_and_white_bg(
            ref_4v,
            ["MW_49AL Gold Bog-Oak (0°)", "MW_49AL Left Plank (+65°)", "MW_49AL Right Plank (-65°)", "MW_49AL Inner Bore (180°)"],
            white_bg=False,
        )

    if "--codes" in extra_args:
        idx = extra_args.index("--codes") + 1
        while idx < len(extra_args) and not extra_args[idx].startswith("--"):
            c = extra_args[idx]
            stamp_clean_banner_and_white_bg(
                pic_dir / f"{c}_A_1to1_SideBySide_vs_MW49AL.png",
                ["LEFT: MW_49AL Gold Target (9.5/10)", f"RIGHT: Programmatic {c} (1:1 Scale Clay)"],
                white_bg=True,
            )
            stamp_clean_banner_and_white_bg(
                pic_dir / f"{c}_B_4View_Weathered_Sides_And_InnerBore.png",
                [f"{c} Bog-Oak Front (0°)", f"{c} Left Plank/Knots (+65°)", f"{c} Right Plank/Knots (-65°)", f"{c} Smooth Inner Bore (180°)"],
                white_bg=False,
            )
            stamp_clean_banner_and_white_bg(
                pic_dir / f"{c}_C_DualMacro_Crown_And_TrunkCuff.png",
                [f"{c} UPPER MACRO: Rim Toadstools, Gills & Crown", f"{c} LOWER MACRO: Rope-Lashed Trunk, Bays & V-Cuff"],
                white_bg=False,
            )
            idx += 1

    if "--evolution-grid" in extra_args:
        stamp_clean_banner_and_white_bg(
            pic_dir / "00_10Cycle_Evolution_Grid_C01_to_C10_vs_MW49AL.png",
            ["TOP: MW_49AL Gold | C01 | C02 | C03 | C04 | C05", "BOTTOM: C06 | C07 | C08 (Overdrive) | C09 | C10 (Sweetspot) | C10 EmberCore"],
            white_bg=True,
        )
    if "--switch-showdown" in extra_args:
        stamp_clean_banner_and_white_bg(
            pic_dir / "C10_D_MasterSwitch_Solid_vs_EmberCore_vs_MW49AL_ForearmFit.png",
            ["MW_49AL Gold Target (9.5)", "C10 Solid Mode (0 Holes)", "C10 EmberCore Mode (Backlit)", "C10 Adult Forearm Fit (0 Clash)"],
            white_bg=False,
        )


if __name__ == "__main__":
    main()
