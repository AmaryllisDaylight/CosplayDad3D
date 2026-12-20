#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Studio Renderer for V4 Multi-Silhouette Organic & Themed Bracer Lab!
==========================================================================================
Saves all renders into `V4_Organic_And_Themed_Morphogenesis_Lab/Pictures/`:
  1. `_A_WhiteClay1to1.png`: 1-to-1 Pure `#FFFFFF` White-Background Dead-On Matte Grey Clay
     (`LED_1` outer sculpture ONLY, framed wide enough for `145 mm` horns/hoods/crystals).
  2. `_B_ThemedGlowAndProfile.png`: Left = Theme-Matched Finish + Bioluminescent `L0` Core
     (Abyssal Teal, Druid Emerald, Necro Soul-Green, Cobra Venom-Gold, Shaman Arcane Violet,
     Arch-Demon Molten Crimson, Yggdrasil Celestial Cobalt);
     Right = `+52 deg` 3/4 Side-Profile Raking Clay showing full 3D volumetric projection!
  3. `_C_Macro.png`: Honest Raking Clay + Subtle Backlight Close-Up Macro on the 3D Hero Anatomy!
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

# (idx, num, short_tag, stl_stem, rot_z, split_deg, macro_z, armor_hi_rgb, glow_core_rgb, glow_rim_rgb)
V4_STYLES = [
    (1, "01", "Abyssal_Kraken_Tentacle",        "V4_01_Abyssal_Kraken_Tentacle",        -14.0, 46.0, 145.0, (0.26, 0.36, 0.38), (0.25, 1.00, 0.92), (0.02, 0.45, 0.58)),
    (2, "02", "Druid_LivingBark_Mushroom",      "V4_02_Druid_LivingBark_Mushroom",      -14.0, 46.0, 148.0, (0.36, 0.27, 0.19), (0.45, 1.00, 0.48), (0.05, 0.52, 0.14)),
    (3, "03", "Necro_HornedSkull_Ribcage",      "V4_03_Necro_HornedSkull_Ribcage",      -12.0, 46.0, 165.0, (0.58, 0.54, 0.47), (0.52, 1.00, 0.38), (0.08, 0.55, 0.12)),
    (4, "04", "Striking_Cobra_Serpent_Hood",    "V4_04_Striking_Cobra_Serpent_Hood",    -14.0, 44.0, 178.0, (0.48, 0.39, 0.22), (0.95, 1.00, 0.28), (0.45, 0.62, 0.02)),
    (5, "05", "Crystal_Shaman_BeastSkull_Geode","V4_05_Crystal_Shaman_BeastSkull_Geode",-14.0, 38.0, 154.0, (0.32, 0.30, 0.37), (0.82, 0.45, 1.00), (0.28, 0.06, 0.72)),
    (6, "06", "Winged_Scarab_ArchDemon_Chitin", "V4_06_Winged_Scarab_ArchDemon_Chitin", -14.0, 42.0, 162.0, (0.38, 0.18, 0.18), (1.00, 0.45, 0.18), (0.78, 0.04, 0.02)),
    (7, "07", "Yggdrasil_WorldTree_Runic_Gem",  "V4_07_Yggdrasil_WorldTree_Runic_Gem",  -14.0, 42.0, 162.0, (0.52, 0.43, 0.30), (0.40, 0.85, 1.00), (0.05, 0.32, 0.85)),
]


def get_v4_lab_dir() -> Path:
    import path_config
    root = Path(path_config.find_drive_root())
    return (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V4_Organic_And_Themed_Morphogenesis_Lab"
    )


def composite_all_rgba_pngs_over_white(pic_dir: Path) -> None:
    from PIL import Image
    for png_path in sorted(pic_dir.glob("*.png")):
        if ("WhiteClay" in png_path.name) or ("EVOLUTION" in png_path.name):
            with Image.open(png_path) as im:
                if im.mode == "RGBA":
                    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
                    comp = Image.alpha_composite(white, im).convert("RGB")
                    comp.save(png_path, format="PNG")


def run_in_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_tag = argv[argv.index("--round") + 1] if "--round" in argv else "R1"
    compare_pair = None
    if "--compare" in argv:
        ci = argv.index("--compare")
        compare_pair = (argv[ci + 1], argv[ci + 2])
    only_set = None
    if "--only" in argv:
        oi = argv.index("--only")
        only_set = set()
        for tok in argv[oi + 1:]:
            if tok.startswith("--"):
                break
            only_set.add(int(tok))
    do_l0_verify = "--l0-verify" in argv

    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)

    diff_stl = lab_dir / "EmberCore_Bracer_V4_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_stl = lab_dir / "EmberCore_Bracer_V4_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_stl = lab_dir / "EmberCore_Bracer_V4_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"

    def setup_scene(res_x=1400, res_y=1400, samples=44, target_z=125.0, mode="dark_stage", wide=False):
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
                        d.use = (d.type == dev_type)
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

        e_sc = 2.45 if wide else 1.0
        s_sc = 1.85 if wide else 1.0
        if mode == "white_clay":
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"
            scene.view_settings.exposure = 0.22
            if bg:
                bg.inputs[0].default_value = (0.72, 0.72, 0.73, 1.0)
                bg.inputs[1].default_value = 0.38
            add_area("KeyTopLeft", (-380, -490, target_z + 240), (0, 0, target_z), 140000 * e_sc, 260 * s_sc, (1.0, 0.99, 0.98))
            add_area("FillRight",  ( 410, -470, target_z -  10), (0, 0, target_z),  64000 * e_sc, 310 * s_sc, (0.96, 0.98, 1.0))
            add_area("TopGrazing", (   0, -250, target_z + 370), (0, 0, target_z),  54000 * e_sc, 230 * s_sc, (1.0, 1.0, 1.0))
        else:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.view_settings.exposure = 0.16
            if bg:
                bg.inputs[0].default_value = (0.020, 0.023, 0.031, 1.0)
                bg.inputs[1].default_value = 0.30
            add_area("KeyLight",  (-390, -440, target_z + 195), (0, 0, target_z), 152000 * e_sc, 250 * s_sc, (1.0, 0.96, 0.90))
            add_area("FillLight", ( 390, -380, target_z +  45), (0, 0, target_z),  50000 * e_sc, 300 * s_sc, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  440, target_z + 160), (0, 0, target_z),  96000 * e_sc, 280 * s_sc, (1.0, 0.90, 0.78))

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
        ramp.color_ramp.elements[0].color = (0.135, 0.133, 0.130, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.61, 0.605, 0.598, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.52
        return m

    def make_themed_armor_mat(name: str, hi_rgb: tuple[float, float, float]):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.5
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.18
        ramp.color_ramp.elements[0].color = (hi_rgb[0] * 0.08, hi_rgb[1] * 0.08, hi_rgb[2] * 0.08, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (hi_rgb[0], hi_rgb[1], hi_rgb[2], 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.65
        bsdf.inputs["Roughness"].default_value = 0.34
        return m

    def make_glow_diffuser_mat(name: str, core_rgb: tuple[float, float, float], rim_rgb: tuple[float, float, float]):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (*core_rgb, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (*rim_rgb, 1.0)
        nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        em.inputs["Strength"].default_value = 3.15
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    def make_solid_mat(name, rgba, metallic=0.10, rough=0.42):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        return m

    def add_studio_floor(size=5200, z=0.0):
        bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
        pl = bpy.context.active_object
        pl.data.materials.append(make_solid_mat("DarkStage", (0.020, 0.023, 0.030, 1.0), metallic=0.05, rough=0.70))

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

    def set_cam(loc, target, lens=70.0):
        cd = bpy.data.cameras.new("Cam")
        cd.lens = lens
        cd.clip_start = 1.0
        cd.clip_end = 7000.0
        co = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(co)
        co.location = loc
        co.rotation_euler = (mathutils.Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = co

    if do_l0_verify:
        hero_stl = lab_dir / f"V4_03_Necro_HornedSkull_Ribcage_{round_tag}.stl"
        if not hero_stl.exists():
            hero_stl = lab_dir / f"V4_01_Abyssal_Kraken_Tentacle_{round_tag}.stl"
        setup_scene(res_x=2200, res_y=1280, samples=46, target_z=125.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        bone_mat = make_themed_armor_mat("HeroBone", (0.58, 0.54, 0.47))
        glow_mat = make_glow_diffuser_mat("SoulFire", (0.52, 1.00, 0.38), (0.08, 0.55, 0.12))
        frost = make_solid_mat("FrostPETG", (0.55, 0.88, 1.00, 1.0), metallic=0.05, rough=0.22)
        white_bp = make_solid_mat("MatteWhiteBP", (0.90, 0.91, 0.93, 1.0), metallic=0.02, rough=0.55)
        arm_mat = make_solid_mat("MannequinSkin", (0.36, 0.40, 0.46, 1.0), metallic=0.05, rough=0.55)

        import_stl(hero_stl, bone_mat, loc=(-285.0, -35.0, 0.0), rot_deg=(0, 0, -24.0))
        import_stl(diff_stl, frost,    loc=(-215.0, +15.0, 0.0), rot_deg=(0, 0, -24.0))
        import_stl(bp_stl, white_bp,   loc=(-145.0, +65.0, 0.0), rot_deg=(0, 0, -24.0))

        import_stl(hero_stl, bone_mat, loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -12.0))
        import_stl(diff_stl, glow_mat, loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -12.0))
        import_stl(bp_stl, white_bp,   loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -12.0))

        import_stl(hero_stl, bone_mat, loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        import_stl(diff_stl, glow_mat, loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        import_stl(bp_stl, white_bp,   loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        if arm_stl.exists():
            import_stl(arm_stl, arm_mat, loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=55.0)

        set_cam(loc=(-10, -1040, 150), target=(-10, 0, 122), lens=60.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00C_{round_tag}_V4_Universal_L0_3Layer_And_5ft9_195lb_Fit.png")
        bpy.ops.render.render(write_still=True)
        if only_set == {-1}:
            return

    if compare_pair is not None:
        r_old, r_new = compare_pair
        for idx, num, tag, stem, _, sp_deg, *_ in V4_STYLES:
            if only_set is not None and idx not in only_set:
                continue
            p_old = lab_dir / f"{stem}_{r_old}.stl"
            p_new = lab_dir / f"{stem}_{r_new}.stl"
            if not (p_old.exists() and p_new.exists()):
                continue
            out_ev = pic_dir / f"{num}_{tag}_EVOLUTION_{r_old}_vs_{r_new}.png"
            setup_scene(res_x=1450, res_y=1350, samples=44, target_z=125.0, mode="white_clay")
            clay = make_sculpt_clay_mat()
            import_stl(p_old, clay, loc=(-84.0, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            import_stl(p_new, clay, loc=(+84.0, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            set_cam(loc=(0, -940, 128), target=(0, 0, 125), lens=68.0)
            bpy.context.scene.render.filepath = str(out_ev)
            bpy.ops.render.render(write_still=True)
        return

    if only_set is None or 0 in only_set:
        active = [s for s in V4_STYLES if (lab_dir / f"{s[3]}_{round_tag}.stl").exists()]
        x_step = 152.0
        mid_i = 0.5 * (len(active) - 1)

        out_00a = pic_dir / f"00A_{round_tag}_All{len(active)}_WhiteClay_1to1_Lineup.png"
        setup_scene(res_x=2750, res_y=1180, samples=42, target_z=125.0, mode="white_clay", wide=True)
        clay = make_sculpt_clay_mat()
        for i, (_, _, _, stem, _, sp_deg, *_) in enumerate(active):
            xp = (i - mid_i) * x_step
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", clay, loc=(xp, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
        set_cam(loc=(0, -1580, 128), target=(0, 0, 125), lens=54.0)
        bpy.context.scene.render.filepath = str(out_00a)
        bpy.ops.render.render(write_still=True)

        out_00b = pic_dir / f"00B_{round_tag}_All{len(active)}_ThemedBioluminescent_Lineup.png"
        setup_scene(res_x=2750, res_y=1180, samples=46, target_z=125.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        dark_bp = make_solid_mat("DarkInnerBP", (0.09, 0.10, 0.12, 1.0), metallic=0.1, rough=0.7)
        for i, (_, num, tag, stem, rot_z, sp_deg, _, arm_rgb, gl_c, gl_r) in enumerate(active):
            xp = (i - mid_i) * x_step
            amat = make_themed_armor_mat(f"Arm_{num}", arm_rgb)
            gmat = make_glow_diffuser_mat(f"Glw_{num}", gl_c, gl_r)
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", amat, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
            import_stl(diff_stl, gmat, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)
            import_stl(bp_stl, dark_bp, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=45.0)
        set_cam(loc=(0, -1580, 142), target=(0, 0, 125), lens=54.0)
        bpy.context.scene.render.filepath = str(out_00b)
        bpy.ops.render.render(write_still=True)

    for idx, num, tag, stem, rot_z, sp_deg, macro_z, arm_rgb, gl_c, gl_r in V4_STYLES:
        if only_set is not None and idx not in only_set:
            continue
        stl_p = lab_dir / f"{stem}_{round_tag}.stl"
        if not stl_p.exists():
            continue

        out_a = pic_dir / f"{num}_{tag}_{round_tag}_A_WhiteClay1to1.png"
        setup_scene(res_x=1080, res_y=1200, samples=44, target_z=125.0, mode="white_clay")
        clay = make_sculpt_clay_mat()
        import_stl(stl_p, clay, loc=(0.0, 0.0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
        set_cam(loc=(0, -940, 125), target=(0, 0, 125), lens=74.0)
        bpy.context.scene.render.filepath = str(out_a)
        bpy.ops.render.render(write_still=True)

        out_b = pic_dir / f"{num}_{tag}_{round_tag}_B_ThemedGlowAndProfile.png"
        setup_scene(res_x=1500, res_y=1400, samples=46, target_z=125.0, mode="dark_stage")
        add_studio_floor(z=0.0)
        amat = make_themed_armor_mat(f"ArmS_{num}", arm_rgb)
        gmat = make_glow_diffuser_mat(f"GlwS_{num}", gl_c, gl_r)
        clay_dk = make_sculpt_clay_mat()
        dark_core = make_solid_mat("DarkCore", (0.05, 0.055, 0.065, 1.0), metallic=0.05, rough=0.80)

        import_stl(stl_p, amat, loc=(-84.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
        import_stl(diff_stl, gmat, loc=(-84.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)

        import_stl(stl_p, clay_dk, loc=(+84.0, 0, 0.0), rot_deg=(0, 0, +52.0), split_deg=sp_deg)
        import_stl(diff_stl, dark_core, loc=(+84.0, 0, 0.0), rot_deg=(0, 0, +52.0), split_deg=50.0)

        set_cam(loc=(0, -950, 136), target=(0, 0, 125), lens=66.0)
        bpy.context.scene.render.filepath = str(out_b)
        bpy.ops.render.render(write_still=True)

        out_c = pic_dir / f"{num}_{tag}_{round_tag}_C_Macro.png"
        setup_scene(res_x=1400, res_y=1080, samples=48, target_z=macro_z, mode="dark_stage")
        add_studio_floor(z=0.0)
        clay_m = make_sculpt_clay_mat()
        gmat_m = make_glow_diffuser_mat(f"GlwM_{num}", gl_c, gl_r)
        import_stl(stl_p, clay_m, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 5.0), split_deg=sp_deg)
        import_stl(diff_stl, gmat_m, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 5.0), split_deg=50.0)
        set_cam(loc=(-140, -340, macro_z + 26.0), target=(0, -38, macro_z), lens=74.0)
        bpy.context.scene.render.filepath = str(out_c)
        bpy.ops.render.render(write_still=True)


def main() -> int:
    try:
        import bpy  # noqa: F401
        in_blender = True
    except ImportError:
        in_blender = False

    if in_blender:
        run_in_blender()
        return 0

    lab_dir = get_v4_lab_dir()
    cmd = [
        str(BLENDER_EXE), "--background", "--factory-startup",
        "--python", str(Path(__file__).resolve()),
        "--", "--lab-dir", str(lab_dir), *sys.argv[1:],
    ]
    print("Launching RTX 3090 Cycles V4 Organic & Themed Studio Renderer:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    composite_all_rgba_pngs_over_white(lab_dir / "Pictures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
