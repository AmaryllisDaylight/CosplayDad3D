#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Studio Renderer for EmberCore Programmatic Bracer Lab!
============================================================================
Saves EVERY iteration (`R1`, `R2`, `EVOLUTION_R1_vs_R2`, and `L0` 3-Layer + `5'9"/195lb` Fit Proof)
straight into one arrow-key flipbook folder:
  G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_01_EmberCore_Mage_Filigree_Bracer\\05_Final_STL_Under500k\\V1_Programmatic_Bracer_Lab\\Pictures\\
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

STYLES = [
    (1, "01", "DragonSpine_LivingBronze",    "B01_DragonSpine_LivingBronze",      -16.0, 34.0),
    (2, "02", "Sovereign_CathedralButtress", "B02_Sovereign_Cathedral_Buttress",  -18.0, 36.0),
    (3, "03", "Chronomancer_KineticOrrery",  "B03_Chronomancer_Kinetic_Orrery",   -16.0, 36.0),
    (4, "04", "Obsidian_DrakeScalePlate",    "B04_Obsidian_DrakeScale_Plate",     -16.0, 28.0),
    (5, "05", "Erdtree_OpenVDB_BriarBone",   "B05_Erdtree_OpenVDB_BriarBone",     -16.0, 54.0),
    (6, "06", "AnorLondo_CrystalReliquary",  "B06_AnorLondo_Crystal_Reliquary",   -18.0, 36.0),
    (7, "07", "APEX_ChronoEmperor",          "B07_APEX_ChronoEmperor_Gauntlet",   -18.0, 36.0),
]


def get_lab_dir() -> Path:
    import path_config
    root = Path(path_config.find_drive_root())
    return root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer" / "05_Final_STL_Under500k" / "V1_Programmatic_Bracer_Lab"


def run_in_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_tag = "R1"
    compare_pair = None
    only_set = None
    do_l0_verify = "--l0-verify" in argv

    if "--round" in argv:
        round_tag = argv[argv.index("--round") + 1]
    if "--compare" in argv:
        ci = argv.index("--compare")
        compare_pair = (argv[ci + 1], argv[ci + 2])
    if "--only" in argv:
        oi = argv.index("--only")
        only_set = set()
        for tok in argv[oi + 1:]:
            if tok.startswith("--"):
                break
            only_set.add(int(tok))

    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)

    diff_stl = lab_dir / "EmberCore_Bracer_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_stl = lab_dir / "EmberCore_Bracer_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_stl = lab_dir / "EmberCore_Bracer_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"

    def setup_scene(res_x=1500, res_y=1500, samples=48, target_z=122.0, raking_clay=False, wide=False):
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
        scene.view_settings.exposure = 0.16

        world = bpy.data.worlds.new("W")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.022, 0.025, 0.033, 1.0)
            bg.inputs[1].default_value = 0.30

        def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = size
            ld.color = color
            lo = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (mathutils.Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()

        e_scale = 2.4 if wide else 1.0
        s_scale = 1.75 if wide else 1.0
        if raking_clay:
            add_area("KeyLight",  (-480, -190, target_z + 185), (0, 0, target_z), 165000 * e_scale, 200 * s_scale, (1.0, 0.96, 0.92))
            add_area("FillLight", ( 420, -340, target_z +  25), (0, 0, target_z),  30000 * e_scale, 270 * s_scale, (0.76, 0.86, 1.0))
            add_area("RimLight",  (  40,  400, target_z + 155), (0, 0, target_z),  78000 * e_scale, 250 * s_scale, (1.0, 0.92, 0.82))
        else:
            add_area("KeyLight",  (-380, -430, target_z + 190), (0, 0, target_z), 145000 * e_scale, 240 * s_scale, (1.0, 0.95, 0.88))
            add_area("FillLight", ( 380, -370, target_z +  45), (0, 0, target_z),  48000 * e_scale, 290 * s_scale, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  430, target_z + 150), (0, 0, target_z),  90000 * e_scale, 270 * s_scale, (1.0, 0.88, 0.72))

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
        ramp.color_ramp.elements[0].color = (0.032, 0.022, 0.018, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.66, 0.50, 0.30, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.90
        bsdf.inputs["Roughness"].default_value = 0.26
        return m

    def make_clay_mat():
        m = bpy.data.materials.new("HonestClay")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.16
        ramp.color_ramp.elements[0].color = (0.18, 0.19, 0.21, 1.0)
        ramp.color_ramp.elements[1].position = 0.88
        ramp.color_ramp.elements[1].color = (0.79, 0.80, 0.82, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.02
        bsdf.inputs["Roughness"].default_value = 0.44
        return m

    def make_solid_mat(name, rgba, metallic=0.12, rough=0.38):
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
        ramp.color_ramp.elements[0].color = (1.00, 0.76, 0.34, 1.0)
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

    def import_stl(path: Path, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0), split_deg=36.0):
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

    def set_cam(loc, target, lens=66.0):
        cd = bpy.data.cameras.new("Cam")
        cd.lens = lens
        cd.clip_start = 1.0
        cd.clip_end = 6500.0
        co = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(co)
        co.location = loc
        co.rotation_euler = (mathutils.Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = co

    # 1. Universal L0 3-Layer Exploded + 5'9"/195lb Forearm Fit Proof Sheet!
    if do_l0_verify:
        hero_stl = lab_dir / f"B07_APEX_ChronoEmperor_Gauntlet_{round_tag}.stl"
        if not hero_stl.exists():
            hero_stl = lab_dir / f"B01_DragonSpine_LivingBronze_{round_tag}.stl"
        setup_scene(res_x=2200, res_y=1300, samples=52, target_z=122.0, wide=True)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        frost = make_solid_mat("FrostPETG", (0.55, 0.88, 1.00, 1.0), metallic=0.05, rough=0.22)
        white_bp = make_solid_mat("MatteWhiteBP", (0.90, 0.91, 0.93, 1.0), metallic=0.02, rough=0.55)
        arm_mat = make_solid_mat("MannequinSkin", (0.36, 0.40, 0.46, 1.0), metallic=0.05, rough=0.55)

        # Left Cluster (`x = -230`): Exploded 3-Layer Modular Stack (`LED_1` + `LED_2` + `LED_3`)!
        import_stl(hero_stl, bronze, loc=(-295.0, -35.0, 0.0), rot_deg=(0, 0, -28.0), split_deg=36.0)
        import_stl(diff_stl, frost,  loc=(-225.0, +15.0, 0.0), rot_deg=(0, 0, -28.0), split_deg=42.0)
        import_stl(bp_stl, white_bp, loc=(-155.0, +65.0, 0.0), rot_deg=(0, 0, -28.0), split_deg=38.0)

        # Center (`x = +25`): Assembled Backlit Hero (`LED_1` + `LED_2` + `LED_3`)
        import_stl(hero_stl, bronze, loc=(+25.0, 0.0, 0.0), rot_deg=(0, 0, -18.0), split_deg=36.0)
        import_stl(diff_stl, amber,  loc=(+25.0, 0.0, 0.0), rot_deg=(0, 0, -18.0), split_deg=45.0)
        import_stl(bp_stl, white_bp, loc=(+25.0, 0.0, 0.0), rot_deg=(0, 0, -18.0), split_deg=38.0)

        # Right (`x = +255`): Seated on Calibrated `5'9" / 195 lb` Digital Human Right Forearm (`45-deg` side/rear view!)
        import_stl(hero_stl, bronze, loc=(+255.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=36.0)
        import_stl(diff_stl, amber,  loc=(+255.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=45.0)
        import_stl(bp_stl, white_bp, loc=(+255.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=38.0)
        if arm_stl.exists():
            import_stl(arm_stl, arm_mat, loc=(+255.0, 0.0, 0.0), rot_deg=(0, 0, +48.0), split_deg=55.0)

        set_cam(loc=(-10, -1040, 155), target=(-10, 0, 118), lens=60.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00C_{round_tag}_Universal_L0_3Layer_And_5ft9_195lb_Fit.png")
        bpy.ops.render.render(write_still=True)
        if only_set == {-1}:
            return

    # 2. Side-by-Side Evolution Comparison Sheets (`R1 vs R2`)!
    if compare_pair is not None:
        r_old, r_new = compare_pair
        for idx, num, tag, stem, rot_z, sp_deg in STYLES:
            if only_set is not None and idx not in only_set:
                continue
            p_old = lab_dir / f"{stem}_{r_old}.stl"
            p_new = lab_dir / f"{stem}_{r_new}.stl"
            if not (p_old.exists() and p_new.exists()):
                continue
            setup_scene(res_x=1550, res_y=1500, samples=52, target_z=122.0)
            add_studio_floor(z=0.0)
            bronze = make_bronze_mat()
            amber = make_amber_diffuser_mat()
            white_bp = make_solid_mat("DarkInnerBP", (0.10, 0.11, 0.13, 1.0), metallic=0.1, rough=0.7)
            for x_sh, stl_p in [(-82.0, p_old), (+82.0, p_new)]:
                import_stl(stl_p, bronze, loc=(x_sh, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
                import_stl(diff_stl, amber, loc=(x_sh, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)
                import_stl(bp_stl, white_bp, loc=(x_sh, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=45.0)
            set_cam(loc=(0, -920, 136), target=(0, 0, 122), lens=68.0)
            bpy.context.scene.render.filepath = str(pic_dir / f"{num}_{tag}_EVOLUTION_{r_old}_vs_{r_new}.png")
            bpy.ops.render.render(write_still=True)
        return

    # 3. Full 7-Style Lineup Sheets (`00A` Backlit Bronze + `00B` Honest Raking Clay)
    if only_set is None or 0 in only_set:
        active = [s for s in STYLES if (lab_dir / f"{s[3]}_{round_tag}.stl").exists()]
        x_step = 138.0
        mid_i = 0.5 * (len(active) - 1)

        setup_scene(res_x=2750, res_y=1240, samples=50, target_z=122.0, wide=True)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        dark_bp = make_solid_mat("DarkInnerBP", (0.10, 0.11, 0.13, 1.0), metallic=0.1, rough=0.7)
        for i, (_, _, _, stem, rot_z, sp_deg) in enumerate(active):
            xp = (i - mid_i) * x_step
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", bronze, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
            import_stl(diff_stl, amber, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)
            import_stl(bp_stl, dark_bp, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=45.0)
        set_cam(loc=(0, -1480, 146), target=(0, 0, 122), lens=56.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00A_{round_tag}_All{len(active)}_Bracer_Lineup_Bronze.png")
        bpy.ops.render.render(write_still=True)

        setup_scene(res_x=2750, res_y=1240, samples=46, target_z=122.0, raking_clay=True, wide=True)
        add_studio_floor(z=0.0)
        clay = make_clay_mat()
        dark_core = make_solid_mat("DarkCore", (0.05, 0.055, 0.065, 1.0), metallic=0.05, rough=0.80)
        for i, (_, _, _, stem, rot_z, sp_deg) in enumerate(active):
            xp = (i - mid_i) * x_step
            import_stl(lab_dir / f"{stem}_{round_tag}.stl", clay, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
            import_stl(diff_stl, dark_core, loc=(xp, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)
        set_cam(loc=(0, -1480, 146), target=(0, 0, 122), lens=56.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00B_{round_tag}_All{len(active)}_Bracer_Lineup_Clay.png")
        bpy.ops.render.render(write_still=True)

    # 4. Individual Dual-View Hero (`_A_Hero.png` = Backlit Bronze + 48-deg Side/Rear Profile Clay!) & `_B_Macro.png`
    for idx, num, tag, stem, rot_z, sp_deg in STYLES:
        if only_set is not None and idx not in only_set:
            continue
        stl_p = lab_dir / f"{stem}_{round_tag}.stl"
        if not stl_p.exists():
            continue

        setup_scene(res_x=1550, res_y=1500, samples=52, target_z=122.0)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        clay = make_clay_mat()
        amber = make_amber_diffuser_mat()
        dark_core = make_solid_mat("DarkCore", (0.05, 0.055, 0.065, 1.0), metallic=0.05, rough=0.80)

        import_stl(stl_p, bronze, loc=(-82.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=sp_deg)
        import_stl(diff_stl, amber, loc=(-82.0, 0, 0.0), rot_deg=(0, 0, rot_z), split_deg=50.0)

        # Right side: rotated `+52 deg` so you clearly see 3D side relief, flying buttress air gaps, elbow kick & rear 1" strap slots!
        import_stl(stl_p, clay, loc=(+82.0, 0, 0.0), rot_deg=(0, 0, +52.0), split_deg=sp_deg)
        import_stl(diff_stl, dark_core, loc=(+82.0, 0, 0.0), rot_deg=(0, 0, +52.0), split_deg=50.0)

        set_cam(loc=(0, -920, 136), target=(0, 0, 122), lens=68.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"{num}_{tag}_{round_tag}_A_Hero.png")
        bpy.ops.render.render(write_still=True)

        setup_scene(res_x=1500, res_y=1150, samples=56, target_z=118.0)
        add_studio_floor(z=0.0)
        bronze = make_bronze_mat()
        amber = make_amber_diffuser_mat()
        import_stl(stl_p, bronze, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 8.0), split_deg=sp_deg)
        import_stl(diff_stl, amber, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 8.0), split_deg=50.0)
        set_cam(loc=(-175, -345, 152), target=(0, -35, 118), lens=78.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"{num}_{tag}_{round_tag}_B_Macro.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--in-blender" in sys.argv:
        run_in_blender()
    else:
        lab = get_lab_dir()
        extra = sys.argv[1:]
        cmd = [
            str(BLENDER_EXE), "--background", "--factory-startup",
            "--python", __file__, "--", "--in-blender", "--lab-dir", str(lab),
        ] + extra
        raise SystemExit(subprocess.run(cmd, check=False).returncode)
