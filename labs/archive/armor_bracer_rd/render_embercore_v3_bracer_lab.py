#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Studio Renderer for V3 Rule-Grammar & Repousse Bracer Lab!
================================================================================
Saves all renders into `V3_RuleGrammar_And_Repousse_Lab/Pictures/`:
  1. `_A_WhiteClay1to1.png`: 1-to-1 Pure `#FFFFFF` White-Background Dead-On Matte Grey Clay
     (`LED_1` outer shell ONLY with transparent film composited over `#FFFFFF`).
  2. `_B_BronzeAndProfile.png`: Left = Backlit Forged Dark Bronze + Amber `L0` Diffuser;
     Right = `+48 deg` 3/4 Side-Profile Raking Clay showing Stake-Anvil dorsal camber,
     `38-deg` undercut shadow trenches, and 3D-arched front wrist cuff.
  3. `_C_Macro.png`: Close-up macro of the sub-pixel repousse scroll ridges & concave spandrel scoops.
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

V3_STYLES = [
    (1, "01", "Apollonian_TwinV_AcanthusSheet",      "V3_01_Apollonian_TwinV_AcanthusSheet",      -15.0, 44.0),
    (2, "02", "MW01_UndercutShingled_VGorget",       "V3_02_MW01_UndercutShingled_VGorget",       -16.0, 42.0),
    (3, "03", "Elven_OverUnder_LeafWeave",           "V3_03_Elven_OverUnder_LeafWeave",           -15.0, 44.0),
    (4, "04", "Gothic_SubdivisionGrammar_VTerrace",  "V3_04_Gothic_SubdivisionGrammar_VTerrace",  -16.0, 42.0),
    (5, "05", "Draconic_ChasedScale_UndercutSkirts", "V3_05_Draconic_ChasedScale_UndercutSkirts", -16.0, 42.0),
    (6, "06", "HelicalStreamline_FieldGrammar",      "V3_06_HelicalStreamline_FieldGrammar",      -14.0, 46.0),
    (7, "07", "APEX_Sovereign_UndercutRepousse",     "V3_07_APEX_Sovereign_UndercutRepousse",     -16.0, 42.0),
]


def get_v3_lab_dir() -> Path:
    import path_config
    root = Path(path_config.find_drive_root())
    return (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V3_RuleGrammar_And_Repousse_Lab"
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

    diff_stl = lab_dir / "EmberCore_Bracer_V3_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_stl = lab_dir / "EmberCore_Bracer_V3_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_stl = lab_dir / "EmberCore_Bracer_V3_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"

    def setup_scene(res_x=1400, res_y=1400, samples=44, target_z=125.0, mode="dark_bronze", wide=False):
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

        e_sc = 2.35 if wide else 1.0
        s_sc = 1.75 if wide else 1.0
        if mode == "white_clay":
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"
            scene.view_settings.exposure = 0.22
            if bg:
                bg.inputs[0].default_value = (0.72, 0.72, 0.73, 1.0)
                bg.inputs[1].default_value = 0.38
            add_area("KeyTopLeft", (-360, -480, target_z + 230), (0, 0, target_z), 135000 * e_sc, 250 * s_sc, (1.0, 0.99, 0.98))
            add_area("FillRight",  ( 390, -460, target_z -  10), (0, 0, target_z),  62000 * e_sc, 300 * s_sc, (0.96, 0.98, 1.0))
            add_area("TopGrazing", (   0, -240, target_z + 360), (0, 0, target_z),  52000 * e_sc, 220 * s_sc, (1.0, 1.0, 1.0))
        else:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.view_settings.exposure = 0.16
            if bg:
                bg.inputs[0].default_value = (0.022, 0.025, 0.033, 1.0)
                bg.inputs[1].default_value = 0.30
            add_area("KeyLight",  (-380, -430, target_z + 190), (0, 0, target_z), 148000 * e_sc, 240 * s_sc, (1.0, 0.95, 0.88))
            add_area("FillLight", ( 380, -370, target_z +  45), (0, 0, target_z),  48000 * e_sc, 290 * s_sc, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  430, target_z + 150), (0, 0, target_z),  92000 * e_sc, 270 * s_sc, (1.0, 0.88, 0.72))

    def make_sculpt_clay_mat():
        m = bpy.data.materials.new("SculptGreyClay")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 4.5
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.14
        ramp.color_ramp.elements[0].color = (0.145, 0.143, 0.140, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.60, 0.595, 0.588, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.54
        return m

    def make_bronze_mat():
        m = bpy.data.materials.new("ForgedDarkBronze")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.20
        ramp.color_ramp.elements[0].color = (0.028, 0.020, 0.016, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.68, 0.51, 0.31, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.90
        bsdf.inputs["Roughness"].default_value = 0.26
        return m

    def make_solid_mat(name, rgba, metallic=0.10, rough=0.42):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        return m

    def make_amber_diffuser_mat():
        m = bpy.data.materials.new("AmberHollowBubble")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (1.00, 0.77, 0.35, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (0.90, 0.30, 0.03, 1.0)
        nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        em.inputs["Strength"].default_value = 2.95
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    def add_studio_floor(size=4800, z=0.0):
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
        cd.clip_end = 6500.0
        co = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(co)
        co.location = loc
        co.rotation_euler = (mathutils.Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = co

    if do_l0_verify:
        hero_stl = lab_dir / f"V3_07_APEX_Sovereign_UndercutRepousse_{round_tag}.stl"
        if not hero_stl.exists():
            hero_stl = lab_dir / f"V3_01_Apollonian_TwinV_AcanthusSheet_{round_tag}.stl"
        setup_scene(res_x=2200, res_y=1280, samples=48, target_z=125.0, mode="dark_bronze", wide=True)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        frost = make_solid_mat("FrostPETG", (0.55, 0.88, 1.00, 1.0), metallic=0.05, rough=0.22)
        white_bp = make_solid_mat("MatteWhiteBP", (0.90, 0.91, 0.93, 1.0), metallic=0.02, rough=0.55)
        arm_mat = make_solid_mat("MannequinSkin", (0.36, 0.40, 0.46, 1.0), metallic=0.05, rough=0.55)

        import_stl(hero_stl, bronze, loc=(-275.0, -35.0, 0.0), rot_deg=(0, 0, -26.0))
        import_stl(diff_stl, frost,  loc=(-210.0, +15.0, 0.0), rot_deg=(0, 0, -26.0))
        import_stl(bp_stl, white_bp, loc=(-145.0, +65.0, 0.0), rot_deg=(0, 0, -26.0))

        import_stl(hero_stl, bronze, loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -14.0))
        import_stl(diff_stl, amber,  loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -14.0))
        import_stl(bp_stl, white_bp, loc=(+20.0, 0.0, 0.0), rot_deg=(0, 0, -14.0))

        import_stl(hero_stl, bronze, loc=(+240.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        import_stl(diff_stl, amber,  loc=(+240.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        import_stl(bp_stl, white_bp, loc=(+240.0, 0.0, 0.0), rot_deg=(0, 0, +48.0))
        if arm_stl.exists():
            import_stl(arm_stl, arm_mat, loc=(+240.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=55.0)

        set_cam(loc=(-10, -980, 150), target=(-10, 0, 120), lens=62.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00C_{round_tag}_V3_Universal_L0_3Layer_And_5ft9_195lb_Fit.png")
        bpy.ops.render.render(write_still=True)
        if only_set == {-1}:
            return

    if compare_pair is not None:
        r_old, r_new = compare_pair
        for idx, num, tag, stem, rot_z, sp_deg in V3_STYLES:
            if only_set is not None and idx not in only_set:
                continue
            p_old = lab_dir / f"{stem}_{r_old}.stl"
            p_new = lab_dir / f"{stem}_{r_new}.stl"
            if not (p_old.exists() and p_new.exists()):
                continue
            out_ev = pic_dir / f"{num}_{tag}_EVOLUTION_{r_old}_vs_{r_new}.png"
            setup_scene(res_x=1400, res_y=1350, samples=44, target_z=125.0, mode="white_clay")
            clay = make_sculpt_clay_mat()
            import_stl(p_old, clay, loc=(-72.0, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            import_stl(p_new, clay, loc=(+72.0, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            set_cam(loc=(0, -880, 128), target=(0, 0, 125), lens=72.0)
            bpy.context.scene.render.filepath = str(out_ev)
            bpy.ops.render.render(write_still=True)
        return

    if only_set is None or 0 in only_set:
        active = [s for s in V3_STYLES if (lab_dir / f"{s[3]}_{round_tag}.stl").exists()]
        x_step = 126.0
        mid_i = 0.5 * (len(active) - 1)

        out_00a = pic_dir / f"00A_{round_tag}_All{len(active)}_WhiteClay_1to1_Lineup.png"
        setup_scene(res_x=2650, res_y=1180, samples=42, target_z=125.0, mode="white_clay", wide=True)
        clay = make_sculpt_clay_mat()
        for i, (_, _, _, stem, _, sp_deg) in enumerate(active):
            xp = (i - mid_i) * x_step
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", clay, loc=(xp, 0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
        set_cam(loc=(0, -1420, 128), target=(0, 0, 125), lens=58.0)
        bpy.context.scene.render.filepath = str(out_00a)
        bpy.ops.render.render(write_still=True)

        out_00b = pic_dir / f"00B_{round_tag}_All{len(active)}_BacklitBronze_Lineup.png"
        setup_scene(res_x=2650, res_y=1180, samples=46, target_z=125.0, mode="dark_bronze", wide=True)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        dark_bp = make_solid_mat("DarkInnerBP", (0.10, 0.11, 0.13, 1.0), metallic=0.1, rough=0.7)
        for i, (_, _, _, stem, rot_z, sp_deg) in enumerate(active):
            xp = (i - mid_i) * x_step
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", bronze, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
            import_stl(diff_stl, amber, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)
            import_stl(bp_stl, dark_bp, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=45.0)
        set_cam(loc=(0, -1420, 142), target=(0, 0, 125), lens=58.0)
        bpy.context.scene.render.filepath = str(out_00b)
        bpy.ops.render.render(write_still=True)

    for idx, num, tag, stem, rot_z, sp_deg in V3_STYLES:
        if only_set is not None and idx not in only_set:
            continue
        stl_p = lab_dir / f"{stem}_{round_tag}.stl"
        if not stl_p.exists():
            continue

        out_a = pic_dir / f"{num}_{tag}_{round_tag}_A_WhiteClay1to1.png"
        setup_scene(res_x=1024, res_y=1180, samples=44, target_z=125.0, mode="white_clay")
        clay = make_sculpt_clay_mat()
        import_stl(stl_p, clay, loc=(0.0, 0.0, 0.0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
        set_cam(loc=(0, -880, 125), target=(0, 0, 125), lens=82.0)
        bpy.context.scene.render.filepath = str(out_a)
        bpy.ops.render.render(write_still=True)

        out_b = pic_dir / f"{num}_{tag}_{round_tag}_B_BronzeAndProfile.png"
        setup_scene(res_x=1450, res_y=1400, samples=46, target_z=125.0, mode="dark_bronze")
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        clay_dk = make_sculpt_clay_mat()
        amber = make_amber_diffuser_mat()
        dark_core = make_solid_mat("DarkCore", (0.05, 0.055, 0.065, 1.0), metallic=0.05, rough=0.80)

        import_stl(stl_p, bronze, loc=(-74.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
        import_stl(diff_stl, amber, loc=(-74.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)

        import_stl(stl_p, clay_dk, loc=(+74.0, 0, 0.0), rot_deg=(0, 0, +48.0), split_deg=sp_deg)
        import_stl(diff_stl, dark_core, loc=(+74.0, 0, 0.0), rot_deg=(0, 0, +48.0), split_deg=50.0)

        set_cam(loc=(0, -880, 136), target=(0, 0, 125), lens=70.0)
        bpy.context.scene.render.filepath = str(out_b)
        bpy.ops.render.render(write_still=True)

        out_c = pic_dir / f"{num}_{tag}_{round_tag}_C_Macro.png"
        setup_scene(res_x=1400, res_y=1080, samples=48, target_z=115.0, mode="dark_bronze")
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        import_stl(stl_p, bronze, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 6.0), split_deg=sp_deg)
        import_stl(diff_stl, amber, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 6.0), split_deg=50.0)
        set_cam(loc=(-155, -320, 144), target=(0, -35, 113), lens=80.0)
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

    lab_dir = get_v3_lab_dir()
    cmd = [
        str(BLENDER_EXE), "--background", "--factory-startup",
        "--python", str(Path(__file__).resolve()),
        "--", "--lab-dir", str(lab_dir), *sys.argv[1:],
    ]
    print("Launching RTX 3090 Cycles V3 Rule-Grammar Studio Renderer:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    composite_all_rgba_pngs_over_white(lab_dir / "Pictures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
