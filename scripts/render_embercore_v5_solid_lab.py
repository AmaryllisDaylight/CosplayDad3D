#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Studio Renderer for V5 Non-EmberCore Solid Themed Armor Lab (`embercore_mode=False`)!
===========================================================================================================
Renders 1-Piece Standalone Wearable Solid Cosplay Bracers (ZERO internal LED diffuser, ZERO through-holes!):
  1. `_A_WhiteClay1to1.png`: 1-to-1 Pure `#FFFFFF` Dead-On Matte Grey Clay (`1:1` match to `MW_38..56` clay!).
  2. `_B_SolidFinishProfileAndInnerBore.png`: 3-Up Triptych:
       - Left: Weathered Burnished Metal / Aged Bone / Bog-Oak / Basalt Prop Finish (NO backlight crutch!)
       - Center: `+52 deg` 3/4 Side-Profile Raking Clay (showing 3D volumetric relief!)
       - Right: `180 deg` Rear Concave Inner Forearm Channel Clay (proving smooth ergonomic wear-surface,
         zero through-holes, and cleanly tucked `1-inch` rear strap slots!)
  3. `_C_Macro.png`: Honest Raking Studio Clay Close-Up Macro on the 3D Hero Anatomy & Blind Recessed Relief!
  4. `--switch-demo`: Renders `00C_MasterSwitch_EmberCore_vs_SolidNonEmberCore_And_ForearmFit.png`!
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

# (idx, num, short_tag, stl_stem, rot_z, split_deg, macro_z, armor_hi_rgb, metallic_val, rough_val)
V5_STYLES = [
    (1, "01", "Abyssal_Kraken_SolidReef",         "V5_01_Abyssal_Kraken_SolidReef",         -14.0, 46.0, 145.0, (0.34, 0.48, 0.49), 0.58, 0.36),
    (2, "02", "Druid_LivingBark_SolidHeartwood",  "V5_02_Druid_LivingBark_SolidHeartwood",  -14.0, 46.0, 148.0, (0.46, 0.34, 0.22), 0.18, 0.46),
    (3, "03", "Necro_HornedSkull_SolidOssuary",   "V5_03_Necro_HornedSkull_SolidOssuary",   -12.0, 46.0, 165.0, (0.64, 0.59, 0.50), 0.22, 0.42),
    (4, "04", "Striking_Cobra_SolidScaleHood",    "V5_04_Striking_Cobra_SolidScaleHood",    -14.0, 44.0, 174.0, (0.62, 0.49, 0.25), 0.72, 0.32),
    (5, "05", "Crystal_Shaman_SolidBasaltGeode",  "V5_05_Crystal_Shaman_SolidBasaltGeode",  -14.0, 38.0, 154.0, (0.44, 0.40, 0.52), 0.45, 0.36),
    (6, "06", "Winged_Scarab_SolidElytraChitin",  "V5_06_Winged_Scarab_SolidElytraChitin",  -14.0, 42.0, 162.0, (0.54, 0.22, 0.20), 0.68, 0.30),
    (7, "07", "Yggdrasil_WorldTree_SolidRunic",   "V5_07_Yggdrasil_WorldTree_SolidRunic",   -14.0, 42.0, 162.0, (0.58, 0.48, 0.33), 0.52, 0.36),
]


def get_v5_lab_dir() -> Path:
    import path_config
    root = Path(path_config.find_drive_root())
    return (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V5_Solid_NonEmberCore_Themed_Armor_Lab"
    )


def composite_all_rgba_pngs_over_white(pic_dir: Path) -> None:
    from PIL import Image
    for png_path in sorted(pic_dir.glob("*.png")):
        if ("WhiteClay" in png_path.name) or ("EVOLUTION" in png_path.name) or ("MasterSwitch" in png_path.name):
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
    do_switch_demo = "--switch-demo" in argv

    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)
    v4_dir = lab_dir.parent / "V4_Organic_And_Themed_Morphogenesis_Lab"
    arm_stl = lab_dir / "V5_Solid_Verify_5ft9_195lb_Forearm_Right_mm.stl"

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
            add_area("KeyTopLeft", (-380, -490, target_z + 240), (0, 0, target_z), 142000 * e_sc, 260 * s_sc, (1.0, 0.99, 0.98))
            add_area("FillRight",  ( 410, -470, target_z -  10), (0, 0, target_z),  64000 * e_sc, 310 * s_sc, (0.96, 0.98, 1.0))
            add_area("TopGrazing", (   0, -250, target_z + 370), (0, 0, target_z),  56000 * e_sc, 230 * s_sc, (1.0, 1.0, 1.0))
        else:
            scene.render.film_transparent = False
            scene.render.image_settings.color_mode = "RGB"
            scene.view_settings.exposure = 0.18
            if bg:
                bg.inputs[0].default_value = (0.022, 0.025, 0.034, 1.0)
                bg.inputs[1].default_value = 0.32
            add_area("KeyLight",  (-390, -440, target_z + 205), (0, 0, target_z), 158000 * e_sc, 250 * s_sc, (1.0, 0.96, 0.90))
            add_area("FillLight", ( 390, -380, target_z +  45), (0, 0, target_z),  56000 * e_sc, 300 * s_sc, (0.78, 0.87, 1.0))
            add_area("RimLight",  (   0,  440, target_z + 165), (0, 0, target_z), 102000 * e_sc, 280 * s_sc, (1.0, 0.90, 0.78))

    def make_sculpt_clay_mat():
        m = bpy.data.materials.new("SculptGreyClay")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 5.5
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.14
        ramp.color_ramp.elements[0].color = (0.125, 0.123, 0.120, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (0.62, 0.615, 0.608, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.50
        return m

    def make_weathered_prop_mat(name: str, hi_rgb: tuple[float, float, float], met: float = 0.60, rough: float = 0.35):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 6.2
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.16
        ramp.color_ramp.elements[0].color = (hi_rgb[0] * 0.10, hi_rgb[1] * 0.10, hi_rgb[2] * 0.10, 1.0)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (hi_rgb[0], hi_rgb[1], hi_rgb[2], 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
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

    if do_switch_demo:
        # Side-by-side Master Switch showcase:
        # 1) V4_01_R3 (embercore_mode=True: Pierced Backlit Holes)
        # 2) V5_01_R3 (embercore_mode=False: 100% Solid Zero-Hole Reef Armor)
        # 3) V5_01_R3 Rear Inner Concave Forearm Channel (Smooth 1-piece wear lining + 1-inch strap slots)
        # 4) V5_01_R3 Worn on 5'9" / 195 lb Adult Male Forearm Mannequin (0.0000 mm3 clash!)
        setup_scene(res_x=2300, res_y=1200, samples=46, target_z=125.0, mode="white_clay", wide=True)
        clay = make_sculpt_clay_mat()
        skin = make_solid_mat("MannequinSkin", (0.76, 0.62, 0.52, 1.0), metallic=0.0, rough=0.55)
        v4_k = v4_dir / "V4_01_Abyssal_Kraken_Tentacle_R3.stl"
        v5_k = lab_dir / f"V5_01_Abyssal_Kraken_SolidReef_{round_tag}.stl"
        if v4_k.exists():
            import_stl(v4_k, clay, loc=(-245.0, 0.0, 0.0), rot_deg=(0, 0, 0.0), split_deg=46.0)
        if v5_k.exists():
            import_stl(v5_k, clay, loc=(-82.0, 0.0, 0.0), rot_deg=(0, 0, 0.0), split_deg=46.0)
            import_stl(v5_k, clay, loc=(+82.0, 0.0, 0.0), rot_deg=(0, 0, 180.0), split_deg=46.0)
            import_stl(v5_k, clay, loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, -28.0), split_deg=46.0)
            if arm_stl.exists():
                import_stl(arm_stl, skin, loc=(+245.0, 0.0, 0.0), rot_deg=(0, 0, -28.0), split_deg=55.0)
        set_cam(loc=(0, -1420, 132), target=(0, 0, 124), lens=72.0)
        bpy.context.scene.render.filepath = str(pic_dir / f"00C_{round_tag}_MasterSwitch_EmberCore_vs_Solid_And_ForearmFit.png")
        bpy.ops.render.render(write_still=True)
        return

    if compare_pair is not None:
        ra, rb = compare_pair
        for idx, num, tag, stem, _rz, sp_deg, *_ in V5_STYLES:
            stl_a = lab_dir / f"{stem}_{ra}.stl"
            stl_b = lab_dir / f"{stem}_{rb}.stl"
            if not (stl_a.exists() and stl_b.exists()):
                continue
            setup_scene(res_x=1650, res_y=1240, samples=44, target_z=125.0, mode="white_clay")
            clay = make_sculpt_clay_mat()
            import_stl(stl_a, clay, loc=(-84.0, 0, 0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            import_stl(stl_b, clay, loc=(+84.0, 0, 0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
            set_cam(loc=(0, -960, 132), target=(0, 0, 124), lens=68.0)
            bpy.context.scene.render.filepath = str(pic_dir / f"{num}_{tag}_EVOLUTION_{ra}_vs_{rb}.png")
            bpy.ops.render.render(write_still=True)
        return

    # 1. All-7 White-Clay 1:1 Lineup
    setup_scene(res_x=2560, res_y=1060, samples=44, target_z=125.0, mode="white_clay", wide=True)
    clay_all = make_sculpt_clay_mat()
    xs = [-465.0, -310.0, -155.0, 0.0, 155.0, 310.0, 465.0]
    for (idx, num, tag, stem, _rz, sp_deg, *_), x0 in zip(V5_STYLES, xs):
        sp = lab_dir / f"{stem}_{round_tag}.stl"
        if sp.exists():
            import_stl(sp, clay_all, loc=(x0, 0, 0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
    set_cam(loc=(0, -1980, 136), target=(0, 0, 124), lens=66.0)
    bpy.context.scene.render.filepath = str(pic_dir / f"00A_{round_tag}_All7_SolidWhiteClay_1to1_Lineup.png")
    bpy.ops.render.render(write_still=True)

    # 2. All-7 Weathered Solid Prop Armor Lineup (ZERO artificial internal backlight!)
    setup_scene(res_x=2560, res_y=1080, samples=48, target_z=125.0, mode="dark_stage", wide=True)
    add_studio_floor(z=0.0)
    for (idx, num, tag, stem, rot_z, sp_deg, _mz, ar_rgb, met_v, rgh_v), x0 in zip(V5_STYLES, xs):
        sp = lab_dir / f"{stem}_{round_tag}.stl"
        if sp.exists():
            amat = make_weathered_prop_mat(f"SolidProp_{num}", ar_rgb, met=met_v, rough=rgh_v)
            import_stl(sp, amat, loc=(x0, 0, 0.0), rot_deg=(0, 0, rot_z * 0.5), split_deg=sp_deg)
    set_cam(loc=(0, -2000, 175), target=(0, 0, 124), lens=66.0)
    bpy.context.scene.render.filepath = str(pic_dir / f"00B_{round_tag}_All7_SolidWeatheredArmor_Lineup.png")
    bpy.ops.render.render(write_still=True)

    # 3. Individual A / B (3-Up: Painted Front + 3/4 Profile + 180-Deg Inner Concave Bore!) / C_Macro Sheets!
    for idx, num, tag, stem, rot_z, sp_deg, macro_z, ar_rgb, met_v, rgh_v in V5_STYLES:
        stl_p = lab_dir / f"{stem}_{round_tag}.stl"
        if not stl_p.exists():
            continue

        out_a = pic_dir / f"{num}_{tag}_{round_tag}_A_WhiteClay1to1.png"
        setup_scene(res_x=1200, res_y=1460, samples=44, target_z=125.0, mode="white_clay")
        clay = make_sculpt_clay_mat()
        import_stl(stl_p, clay, loc=(0, 0, 0), rot_deg=(0, 0, 0.0), split_deg=sp_deg)
        set_cam(loc=(0, -830, 126), target=(0, 0, 125), lens=72.0)
        bpy.context.scene.render.filepath = str(out_a)
        bpy.ops.render.render(write_still=True)

        out_b = pic_dir / f"{num}_{tag}_{round_tag}_B_SolidFinishProfileAndInnerBore.png"
        setup_scene(res_x=1920, res_y=1240, samples=48, target_z=125.0, mode="dark_stage", wide=True)
        add_studio_floor(z=0.0)
        amat = make_weathered_prop_mat(f"ArB_{num}", ar_rgb, met=met_v, rough=rgh_v)
        clay_p = make_sculpt_clay_mat()
        import_stl(stl_p, amat,   loc=(-158.0, 0, 0.0), rot_deg=(0, 0, rot_z),   split_deg=sp_deg)
        import_stl(stl_p, clay_p, loc=(   0.0, 0, 0.0), rot_deg=(0, 0, +52.0),   split_deg=sp_deg)
        import_stl(stl_p, clay_p, loc=(+158.0, 0, 0.0), rot_deg=(0, 0, 180.0),   split_deg=sp_deg)
        set_cam(loc=(0, -1180, 142), target=(0, 0, 125), lens=66.0)
        bpy.context.scene.render.filepath = str(out_b)
        bpy.ops.render.render(write_still=True)

        out_c = pic_dir / f"{num}_{tag}_{round_tag}_C_Macro.png"
        setup_scene(res_x=1400, res_y=1080, samples=48, target_z=macro_z, mode="dark_stage")
        add_studio_floor(z=0.0)
        clay_m = make_sculpt_clay_mat()
        import_stl(stl_p, clay_m, loc=(0, 0, 0.0), rot_deg=(0, 0, rot_z - 5.0), split_deg=sp_deg)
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

    lab_dir = get_v5_lab_dir()
    cmd = [
        str(BLENDER_EXE), "--background", "--factory-startup",
        "--python", str(Path(__file__).resolve()),
        "--", "--lab-dir", str(lab_dir), *sys.argv[1:],
    ]
    print("Launching RTX 3090 Cycles V5 Non-EmberCore Solid Armor Renderer:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    composite_all_rgba_pngs_over_white(lab_dir / "Pictures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
