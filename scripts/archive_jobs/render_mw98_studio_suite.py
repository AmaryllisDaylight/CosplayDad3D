#!/usr/bin/env python3
"""
Blender 5.2 CUDA Cycles Photorealistic Hero, Exploded, Cutaway & 6-Step Assembly Renderer
for `MW_98_Genshin_Varesa_Vivid_Notions_Catalyst` (400 mm P2S Edition + 608 Spinning Heart).

Calibrated for physical meter scale (1 mm = 0.001 m) with controlled studio exposure, rich
Genshin Impact Varesa PBR color saturation, full un-cropped framing, and crisp raking light
on the underside `@cosplaydad3d` 30x27 mm Primary Armorer's Shield.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector

# Auto-detect Google Drive `!cosplaydad3d`
DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
for letter in "GHIJKLMNOPQRSTUVWXYZCDEF":
    cand = Path(f"{letter}:\\My Drive\\!cosplaydad3d")
    if cand.exists():
        DRIVE_ROOT = cand
        break

PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
GUIDE_DIR = PROJ_DIR / "08_Build_Guide"
STEPS_DIR = GUIDE_DIR / "steps"
PANELS_DIR = WORK_DIR / "_qa_panels"

MM = 0.001


def reset_cycles(samples: int = 72, res_x: int = 2400, res_y: int = 1800, bg_rgb=(0.018, 0.022, 0.032), exposure: float = -0.35):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = exposure

    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
        bg.inputs["Strength"].default_value = 0.28
    return sc


def make_pbr_mat(
    name: str,
    rgb: tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.35,
    coat: float = 0.0,
    transmission: float = 0.0,
    emission_rgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Transmission Weight" in bsdf.inputs and transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.56
    if emission_rgb and emission_strength > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_vivid_wing_mat(name: str, accent_rgb: tuple[float, float, float], is_left: bool = True):
    """
    Screen-accurate shader for Vivid Notions Upper Wings:
    - Lower scroll bracket (Z < 210 mm): Antique Natlan Bronze/Gold
    - Outer sculpted feather shield (mid wing): Warm Pearl Ivory Ceramic
    - Upper crystal flame tip (Z > 312 mm) & inner edge: Vibrant Magenta-Rose (Left) / Electric Cyan (Right) crystal!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    tex_coord = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])

    # Upper flame crystal blend (Z: 302 -> 338 mm)
    map_z = nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = 302.0
    map_z.inputs["From Max"].default_value = 338.0
    links.new(sep.outputs["Z"], map_z.inputs["Value"])

    # Inner crescent crystal edge (|X| < 68 mm & Z > 220 mm)
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    links.new(sep.outputs["X"], abs_x.inputs[0])
    map_in = nodes.new("ShaderNodeMapRange")
    map_in.inputs["From Min"].default_value = 72.0
    map_in.inputs["From Max"].default_value = 54.0
    links.new(abs_x.outputs["Value"], map_in.inputs["Value"])
    map_z_mid = nodes.new("ShaderNodeMapRange")
    map_z_mid.inputs["From Min"].default_value = 225.0
    map_z_mid.inputs["From Max"].default_value = 250.0
    links.new(sep.outputs["Z"], map_z_mid.inputs["Value"])
    mul_in = nodes.new("ShaderNodeMath")
    mul_in.operation = "MULTIPLY"
    links.new(map_in.outputs["Result"], mul_in.inputs[0])
    links.new(map_z_mid.outputs["Result"], mul_in.inputs[1])

    # Max(tip_blend, inner_edge_blend)
    max_accent = nodes.new("ShaderNodeMath")
    max_accent.operation = "MAXIMUM"
    links.new(map_z.outputs["Result"], max_accent.inputs[0])
    links.new(mul_in.outputs["Value"], max_accent.inputs[1])

    # Bronze scroll root (Z < 208 mm)
    map_root = nodes.new("ShaderNodeMapRange")
    map_root.inputs["From Min"].default_value = 198.0
    map_root.inputs["From Max"].default_value = 216.0
    links.new(sep.outputs["Z"], map_root.inputs["Value"])

    # Ivory armor -> Pink/Cyan crystal accent
    mix_tip = nodes.new("ShaderNodeMix")
    mix_tip.data_type = "RGBA"
    mix_tip.inputs[6].default_value = (0.76, 0.72, 0.66, 1.0)  # Warm Satin Pearl Ivory (never clips white!)
    mix_tip.inputs[7].default_value = (*accent_rgb, 1.0)        # Saturated Pink or Cyan Crystal
    links.new(max_accent.outputs["Value"], mix_tip.inputs[0])

    # Bronze scroll root -> Wing
    mix_all = nodes.new("ShaderNodeMix")
    mix_all.data_type = "RGBA"
    mix_all.inputs[6].default_value = (0.38, 0.24, 0.12, 1.0)  # Rich Natlan Antique Bronze
    links.new(map_root.outputs["Result"], mix_all.inputs[0])
    links.new(mix_tip.outputs[2], mix_all.inputs[7])

    links.new(mix_all.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*accent_rgb, 1.0)
        mul_em = nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_em.inputs[1].default_value = 0.18
        links.new(max_accent.outputs["Value"], mul_em.inputs[0])
        links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def make_handle_bow_mat(name: str):
    """Split Pink/Cyan Bow Ribbons -> Rich Antique Bronze Bull Shield -> Dark Espresso Quilted Handle."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    mr_x = nodes.new("ShaderNodeMapRange")
    mr_x.inputs["From Min"].default_value = -1.5
    mr_x.inputs["From Max"].default_value = +1.5
    links.new(sep.outputs["X"], mr_x.inputs["Value"])

    mix_bow = nodes.new("ShaderNodeMix")
    mix_bow.data_type = "RGBA"
    mix_bow.inputs[6].default_value = (0.85, 0.14, 0.44, 1.0)  # Deep Satin Rose Pink Ribbon
    mix_bow.inputs[7].default_value = (0.04, 0.62, 0.70, 1.0)  # Deep Satin Turquoise Ribbon
    links.new(mr_x.outputs["Result"], mix_bow.inputs[0])

    mr_bow = nodes.new("ShaderNodeMapRange")
    mr_bow.inputs["From Min"].default_value = 60.0
    mr_bow.inputs["From Max"].default_value = 70.0
    links.new(sep.outputs["Z"], mr_bow.inputs["Value"])

    mr_grip = nodes.new("ShaderNodeMapRange")
    mr_grip.inputs["From Min"].default_value = 112.0
    mr_grip.inputs["From Max"].default_value = 122.0
    links.new(sep.outputs["Z"], mr_grip.inputs["Value"])

    mix_collar = nodes.new("ShaderNodeMix")
    mix_collar.data_type = "RGBA"
    mix_collar.inputs[7].default_value = (0.42, 0.27, 0.13, 1.0)  # Burnished Natlan Bronze
    links.new(mr_bow.outputs["Result"], mix_collar.inputs[0])
    links.new(mix_bow.outputs[2], mix_collar.inputs[6])

    mix_final = nodes.new("ShaderNodeMix")
    mix_final.data_type = "RGBA"
    mix_final.inputs[7].default_value = (0.06, 0.04, 0.035, 1.0)  # Deep Espresso Leather Grip
    links.new(mr_grip.outputs["Result"], mix_final.inputs[0])
    links.new(mix_collar.outputs[2], mix_final.inputs[6])

    links.new(mix_final.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.32
    bsdf.inputs["Roughness"].default_value = 0.34
    return mat


def make_crystal_heart_mat(name: str = "CrystalHeart"):
    """Rich faceted rose-pink gemstone crystal shader catching crisp bright facet highlights!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.24, 0.56, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.09
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.42
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.65
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.95
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.98, 0.26, 0.58, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.22
    return mat


def import_part(fn: str, mat, offset_mm=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), flat_shaded: bool = False):
    bpy.ops.wm.stl_import(filepath=str(WORK_DIR / fn))
    obj = bpy.context.selected_objects[0]
    obj.scale = (MM, MM, MM)
    obj.location = (offset_mm[0] * MM, offset_mm[1] * MM, offset_mm[2] * MM)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if flat_shaded:
        bpy.ops.object.shade_flat()
    else:
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(36.0)
    return obj


def add_studio_lights(dark_mode: bool = True):
    """Physically calibrated studio lighting for 0.4 m tall subject (ZERO highlight blow-out!)."""
    def add_area(name, loc_mm, tgt_mm, energy, size_mm, rgb):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size_mm * MM
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc_mm) * MM
        lo.rotation_euler = (Vector(tgt_mm) * MM - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    if dark_mode:
        add_area("KeyLight", (450, -720, 480), (0, 0, 200), 6.2, 420, (1.00, 0.96, 0.92))
        add_area("PinkRimL", (-520, 140, 340), (0, 0, 220), 4.8, 320, (1.00, 0.34, 0.72))
        add_area("CyanRimR", (+520, 140, 340), (0, 0, 220), 4.8, 320, (0.18, 0.92, 1.00))
        add_area("TopFill", (0, -240, 740), (0, 0, 220), 2.4, 480, (0.95, 0.96, 1.00))
        add_area("FrontSoft", (-260, -760, 180), (0, 0, 180), 1.8, 520, (0.94, 0.95, 1.00))
    else:
        # Clean studio workshop lighting on subtle slate-blue backdrop (crisp contrast for Ivory + Crystal!)
        add_area("KeyLight", (440, -700, 520), (0, 0, 180), 7.5, 520, (1.00, 0.98, 0.95))
        add_area("FillL", (-480, -420, 380), (0, 0, 180), 3.6, 520, (0.92, 0.96, 1.00))
        add_area("RimBack", (0, 520, 440), (0, 0, 180), 4.0, 460, (1.00, 0.97, 0.93))


def add_studio_floor(z_mm: float = -12.0, dark: bool = True):
    bpy.ops.mesh.primitive_plane_add(size=3.6, location=(0, 0, z_mm * MM))
    pl = bpy.context.active_object
    if dark:
        mat = make_pbr_mat("DarkPedestal", (0.032, 0.038, 0.052), metallic=0.12, roughness=0.35)
    else:
        mat = make_pbr_mat("WorkshopMat", (0.20, 0.23, 0.28), metallic=0.0, roughness=0.58)
    pl.data.materials.append(mat)
    return pl


def add_camera(loc_mm, tgt_mm, lens_mm: float = 65.0, ortho_scale_mm: float | None = None):
    cd = bpy.data.cameras.new("Cam")
    if ortho_scale_mm is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale_mm * MM
    else:
        cd.lens = lens_mm
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(loc_mm) * MM
    cam.rotation_euler = (Vector(tgt_mm) * MM - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def build_materials():
    return {
        "handle": make_handle_bow_mat("HandleBowMat"),
        "hub": make_pbr_mat("NatlanBronzeGold", (0.56, 0.37, 0.17), metallic=0.82, roughness=0.28, coat=0.20),
        "wing_L": make_vivid_wing_mat("WingPinkMat", (0.92, 0.14, 0.50), is_left=True),
        "wing_R": make_vivid_wing_mat("WingCyanMat", (0.04, 0.72, 0.80), is_left=False),
        "swirl_L": make_pbr_mat("SwirlPinkMat", (0.92, 0.16, 0.52), metallic=0.08, roughness=0.22, coat=0.65, emission_rgb=(0.98, 0.20, 0.56), emission_strength=0.18),
        "swirl_R": make_pbr_mat("SwirlCyanMat", (0.04, 0.74, 0.82), metallic=0.08, roughness=0.22, coat=0.65, emission_rgb=(0.08, 0.82, 0.90), emission_strength=0.18),
        "heart": make_crystal_heart_mat("CrystalHeart"),
        "spindle": make_pbr_mat("SpindleGold", (0.78, 0.56, 0.18), metallic=0.90, roughness=0.22),
        "coupler": make_pbr_mat("CouplerCopper", (0.85, 0.36, 0.08), metallic=0.25, roughness=0.32),
        "bearing": make_pbr_mat("BearingSteel608", (0.76, 0.80, 0.86), metallic=0.96, roughness=0.14),
        "spacer": make_pbr_mat("SpacerEmerald", (0.08, 0.66, 0.38), metallic=0.08, roughness=0.30),
        "cclip": make_pbr_mat("CClipRuby", (0.88, 0.10, 0.14), metallic=0.08, roughness=0.28),
        "stand": make_pbr_mat("StandObsidian", (0.09, 0.11, 0.15), metallic=0.28, roughness=0.38, coat=0.15),
        "stand_mark": make_pbr_mat("StandGunmetalMark", (0.18, 0.20, 0.24), metallic=0.32, roughness=0.40),
    }


def render_hero_and_qa_panels():
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    PANELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. HERO DARK STUDIO 4:3 (2400x1800) — FULL UNCROPPED STAND-TO-TIP FRAMING!
    print("[Cycles 1/4] Rendering Hero Dark Studio 2400x1800 + Heart Macro + Side Circular Proof...")
    sc = reset_cycles(samples=72, res_x=2400, res_y=1800, bg_rgb=(0.018, 0.022, 0.032), exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=True)
    add_studio_floor(-13.0, dark=True)

    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"])
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"])
    import_part("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"])
    import_part("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"])
    import_part("W_05_Left_Lower_SwirlWing_Pink.stl", mats["swirl_L"])
    import_part("W_06_Right_Lower_SwirlWing_Cyan.stl", mats["swirl_R"])
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], rot_deg=(0, 0, 18), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], rot_deg=(0, 0, 18), flat_shaded=True)
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], rot_deg=(0, 0, 18))
    import_part("W_09_Trophy_Display_Stand.stl", mats["stand"])

    # Full height spans Z = -12 .. +400 mm (412 mm tall). Camera at dist ~1060 mm with 65 mm lens -> vertical FOV ~430 mm -> wait:
    # Sensor width = 36 mm (4:3 -> height = 27 mm). At lens=60mm, vertical half-angle = atan(13.5/60) -> height at dist D = D * 27/60 = 0.45*D.
    # For 560 mm visible height (412 mm prop + 148 mm clean headroom for cover titles!), D = 560 / 0.45 = 1245 mm!
    add_camera((280, -1210, 290), (0, 0, 198), lens_mm=60.0)
    sc.render.filepath = str(CONCEPT_DIR / "MW_98_Hero_DarkStudio_4x3.png")
    bpy.ops.render.render(write_still=True)

    # Panel 2 (800x800): Spinning Crystal Heart + Gold Bezel Macro
    sc.render.resolution_x, sc.render.resolution_y = 800, 800
    sc.cycles.samples = 64
    add_camera((68, -320, 295), (0, 0, 272), lens_mm=75.0)
    sc.render.filepath = str(PANELS_DIR / "p2_heart_macro.png")
    bpy.ops.render.render(write_still=True)

    # Panel 5 (800x800): Side 3/4 Circular Handle & Un-Smooshed Wing Depth Proof (full uncropped!)
    add_camera((940, -340, 250), (0, 0, 195), lens_mm=60.0)
    sc.render.filepath = str(PANELS_DIR / "p5_side_circular.png")
    bpy.ops.render.render(write_still=True)

    # 2. EXPLODED ANATOMY 4:3 (2400x1800)
    print("[Cycles 2/4] Rendering Exploded Anatomy 2400x1800...")
    sc = reset_cycles(samples=64, res_x=2400, res_y=1800, bg_rgb=(0.018, 0.022, 0.032), exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=True)

    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"], (0, 0, -68))
    import_part("W_08E_Handle_Spine_Coupler.stl", mats["coupler"], (0, 0, -24))
    import_part("W_08B_Handle_Align_Pins.stl", mats["spacer"], (0, 0, -24))
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], (0, 0, 0))
    import_part("W_REF_608_Bearing_Upper.stl", mats["bearing"], (0, -45, 0))
    import_part("W_08B_Spacer_Ring.stl", mats["spacer"], (0, -45, -18))
    import_part("W_08B_C_Clip.stl", mats["cclip"], (0, -45, -34))
    import_part("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"], (-54, 0, 10))
    import_part("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"], (+54, 0, 10))
    import_part("W_05_Left_Lower_SwirlWing_Pink.stl", mats["swirl_L"], (-76, 0, -48))
    import_part("W_06_Right_Lower_SwirlWing_Cyan.stl", mats["swirl_R"], (+76, 0, -48))
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (0, 0, 48))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (0, -28, 92), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (0, +28, 92), flat_shaded=True)

    # Full exploded height spans Z = -68 .. +410 mm (478 mm) -> D = 1480 mm at 58 mm lens!
    add_camera((280, -1460, 290), (0, 0, 185), lens_mm=58.0)
    sc.render.filepath = str(CONCEPT_DIR / "MW_98_Exploded_DarkStudio_4x3.png")
    bpy.ops.render.render(write_still=True)

    # 3. 180-DEG INTERNAL 608 BEARING CUTAWAY 4:3 (2400x1800)
    print("[Cycles 3/4] Rendering 180-deg 608 Ball Bearing Cutaway 2400x1800...")
    sc = reset_cycles(samples=72, res_x=2400, res_y=1800, bg_rgb=(0.018, 0.022, 0.032), exposure=-0.30)
    mats = build_materials()
    add_studio_lights(dark_mode=True)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.080, 0.200))
    cutter = bpy.context.active_object
    cutter.scale = (0.50, 0.16, 0.55)
    bpy.ops.object.transform_apply(scale=True)
    cutter.hide_render = True
    cutter.hide_viewport = True

    def import_cut(fn, mat, cut_it=True, flat=False):
        o = import_part(fn, mat, flat_shaded=flat)
        if cut_it:
            m = o.modifiers.new("BoolCut", "BOOLEAN")
            m.operation = "DIFFERENCE"
            m.solver = "EXACT"
            m.object = cutter
        return o

    import_cut("W_01_Handle_And_Base_Bow.stl", mats["handle"], True)
    import_cut("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], True)
    import_cut("W_08E_Handle_Spine_Coupler.stl", mats["coupler"], True)
    import_cut("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"], True)
    import_cut("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"], True)
    import_cut("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], False, flat=True)
    import_cut("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], False)
    import_cut("W_REF_608_Bearing_Upper.stl", mats["bearing"], True)
    import_cut("W_08B_Spacer_Ring.stl", mats["spacer"], True)
    import_cut("W_08B_C_Clip.stl", mats["cclip"], False)
    import_cut("W_08B_Handle_Align_Pins.stl", mats["spacer"], False)

    add_camera((24, -390, 212), (0, 0, 206), lens_mm=78.0)
    sc.render.filepath = str(CONCEPT_DIR / "MW_98_Cutaway_608Bearing_4x3.png")
    bpy.ops.render.render(write_still=True)

    # 4. FRONT COLLECTOR PLAQUE @cosplaydad3d MAKER'S MARK MACRO (Panel 6 — Upright Zero-Overhang Terrace!)
    print("[Cycles 4/4] Rendering Front Collector Plaque @cosplaydad3d Maker's Mark Panel...")
    sc = reset_cycles(samples=64, res_x=800, res_y=800, bg_rgb=(0.03, 0.035, 0.048), exposure=-0.30)
    mats = build_materials()
    # W_09_Trophy_Display_Stand sits upright on Z=-13..+73.5 with its flat collector plaque deck at Z=-4.0 mm!
    # The official 26.0 x 23.4 mm @cosplaydad3d Armorer's Shield faces STRAIGHT UP (+Z) at (X=0, Y=-27.5, Z=-4.0)!
    import_part("W_09_Trophy_Display_Stand.stl", mats["stand_mark"], offset_mm=(0, 0, 0.0), rot_deg=(0, 0, 0))

    # Grazing low-angle raking light throws crisp dark shadows inside every 45-deg V-groove letter!
    ld = bpy.data.lights.new("RakeKey", type="AREA")
    ld.energy = 3.2
    ld.size = 0.06
    ld.color = (1.0, 0.94, 0.86)
    lo = bpy.data.objects.new("RakeKey", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector((-120, -145, 24)) * MM
    lo.rotation_euler = (Vector((0, -27.5, -4.0)) * MM - lo.location).to_track_quat("-Z", "Y").to_euler()

    ld2 = bpy.data.lights.new("CoolFill", type="AREA")
    ld2.energy = 1.0
    ld2.size = 0.22
    ld2.color = (0.75, 0.88, 1.0)
    lo2 = bpy.data.objects.new("CoolFill", ld2)
    bpy.context.collection.objects.link(lo2)
    lo2.location = Vector((140, -110, 150)) * MM
    lo2.rotation_euler = (Vector((0, -20.0, 0.0)) * MM - lo2.location).to_track_quat("-Z", "Y").to_euler()

    # Crisp overhead-3/4 macro showing BOTH the sleek horseshoe cradle & the crisp front collector shield!
    add_camera((14, -92, 118), (0, -20, -2), lens_mm=65.0)
    sc.render.filepath = str(PANELS_DIR / "p6_maker_mark.png")
    bpy.ops.render.render(write_still=True)


def render_assembly_steps():
    """Renders 6 rich-contrast workshop-lit 1200x900 illustrated assembly step diagrams."""
    STEPS_DIR.mkdir(parents=True, exist_ok=True)
    print("[Assembly Steps] Rendering 6x 1200x900 Cycles Step Diagrams...")
    bg_step = (0.14, 0.17, 0.22)  # Clean rich dark-slate workshop card background so ivory + crystal POP!

    # Step 1: Compact Organized Parts & Hardware Overview
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"], (-185, 0, -40))
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], (-85, 0, -90))
    import_part("W_08E_Handle_Spine_Coupler.stl", mats["coupler"], (-85, 0, -145))
    import_part("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"], (60, 0, -145))
    import_part("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"], (140, 0, -145))
    import_part("W_05_Left_Lower_SwirlWing_Pink.stl", mats["swirl_L"], (-125, 0, -185))
    import_part("W_06_Right_Lower_SwirlWing_Cyan.stl", mats["swirl_R"], (45, 0, -185))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (-22, -20, -120), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (+22, +20, -120), flat_shaded=True)
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (-125, 0, -135))
    import_part("W_REF_608_Bearing_Upper.stl", mats["bearing"], (-50, -30, -175))
    import_part("W_08B_Spacer_Ring.stl", mats["spacer"], (-15, -30, -175))
    import_part("W_08B_C_Clip.stl", mats["cclip"], (+20, -30, -175))
    add_camera((20, -1220, 220), (15, 0, 65), lens_mm=52.0)
    sc.render.filepath = str(STEPS_DIR / "Step_01_Parts_Overview.png")
    bpy.ops.render.render(write_still=True)

    # Step 2: Assemble Faceted Crystal Heart onto Spinning Spindle (full heart + spindle visible!)
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (0, 0, 0))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (0, -28, 12), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (0, +28, 12), flat_shaded=True)
    add_camera((235, -310, 295), (0, 0, 260), lens_mm=55.0)
    sc.render.filepath = str(STEPS_DIR / "Step_02_Assemble_Crystal_Heart.png")
    bpy.ops.render.render(write_still=True)

    # Step 3: Install 608 Bearing, Spindle, C-Clip & 7 mm Spacer into Hub (centered on full stack!)
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], (0, 0, 0))
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (0, 0, 32))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (0, 0, 32), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (0, 0, 32), flat_shaded=True)
    import_part("W_REF_608_Bearing_Upper.stl", mats["bearing"], (0, 0, -34))
    import_part("W_08B_C_Clip.stl", mats["cclip"], (18, 0, -52))
    import_part("W_08B_Spacer_Ring.stl", mats["spacer"], (0, 0, -68))
    add_camera((240, -540, 210), (0, 0, 200), lens_mm=58.0)
    sc.render.filepath = str(STEPS_DIR / "Step_03_Install_608_Bearing.png")
    bpy.ops.render.render(write_still=True)

    # Step 4: Lock Spine Coupler & Lower Handle (full handle-to-heart column!)
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], (0, 0, 0))
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (0, 0, 0))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (0, 0, 0), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (0, 0, 0), flat_shaded=True)
    import_part("W_08E_Handle_Spine_Coupler.stl", mats["coupler"], (0, 0, -28))
    import_part("W_08B_Handle_Align_Pins.stl", mats["spacer"], (0, 0, -28))
    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"], (0, 0, -72))
    add_camera((240, -860, 175), (0, 0, 130), lens_mm=58.0)
    sc.render.filepath = str(STEPS_DIR / "Step_04_Join_Handle_Coupler.png")
    bpy.ops.render.render(write_still=True)

    # Step 5: Plug Lower Swirl-Wings & Slide Both Upper Wings Home (uncropped!)
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"], (0, 0, 0))
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"], (0, 0, 0))
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], (0, 0, 0))
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], (0, 0, 0), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], (0, 0, 0), flat_shaded=True)
    import_part("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"], (-48, 0, 0))
    import_part("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"], (+48, 0, 0))
    import_part("W_05_Left_Lower_SwirlWing_Pink.stl", mats["swirl_L"], (-48, 0, -38))
    import_part("W_06_Right_Lower_SwirlWing_Cyan.stl", mats["swirl_R"], (+48, 0, -38))
    add_camera((190, -1240, 250), (0, 0, 198), lens_mm=56.0)
    sc.render.filepath = str(STEPS_DIR / "Step_05_Attach_Keyed_Wings.png")
    bpy.ops.render.render(write_still=True)

    # Step 6: Seat in Trophy Display Stand & 360-Deg Spin Test! (uncropped!)
    sc = reset_cycles(samples=48, res_x=1200, res_y=900, bg_rgb=bg_step, exposure=-0.25)
    mats = build_materials()
    add_studio_lights(dark_mode=False)
    add_studio_floor(-13.0, dark=False)
    import_part("W_01_Handle_And_Base_Bow.stl", mats["handle"])
    import_part("W_02_Crossguard_Bearing_Hub.stl", mats["hub"])
    import_part("W_03_Left_Upper_Wing_Pink.stl", mats["wing_L"])
    import_part("W_04_Right_Upper_Wing_Cyan.stl", mats["wing_R"])
    import_part("W_05_Left_Lower_SwirlWing_Pink.stl", mats["swirl_L"])
    import_part("W_06_Right_Lower_SwirlWing_Cyan.stl", mats["swirl_R"])
    import_part("W_07A_Crystal_Heart_FrontHalf.stl", mats["heart"], rot_deg=(0, 0, 32), flat_shaded=True)
    import_part("W_07B_Crystal_Heart_BackHalf.stl", mats["heart"], rot_deg=(0, 0, 32), flat_shaded=True)
    import_part("W_08A_Heart_Spindle_608Bearing.stl", mats["spindle"], rot_deg=(0, 0, 32))
    import_part("W_09_Trophy_Display_Stand.stl", mats["stand"])
    add_camera((260, -1180, 275), (0, 0, 195), lens_mm=58.0)
    sc.render.filepath = str(STEPS_DIR / "Step_06_Display_And_Spin.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_hero_and_qa_panels()
    render_assembly_steps()
    print("ALL_CYCLES_RENDERS_V2_COMPLETE")
