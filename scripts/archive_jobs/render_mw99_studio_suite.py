#!/usr/bin/env python3
"""
Headless Blender 5.2 Cycles Studio Renderer for `MW_99_Baroque_Diamond_Filigree_Ponytail_Crest`
=============================================================================================
Renders 5 crisp dark-studio Cycles visuals (`1600x1200` 4:3, AgX Medium High Contrast,
OpenImageDenoise) matching the real dark gunmetal-pewter metallic print:
  1. `01_Mannequin_Rear34_Worn_4x3.jpg`      — Worn upright on upper-back high-ponytail crown (rear 3/4)
  2. `02_Mannequin_TopDown_128Wrap_4x3.jpg`  — Top-down 128-deg anatomical skull wrap proof
  3. `03_Rear_5Way_Pinning_Rig_4x3.jpg`      — Upright concave rear showing Curved Center Pin (gold) + C-Hook Side Forks (emerald) + Eyelets + Cross-Lock
  4. `04_Concentric_Sweep_Proof_4x3.jpg`     — Upright side 3/4 insertion sweep (seated gold + mid-slide -20 deg translucent cyan, 3.15+ mm clear gap)
  5. `05_Variants_WigMount_Clean_Kit_4x3.jpg`— Side-by-side WigMount Back vs Clean Smooth Back + Support-Free Hardware Kit
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def run_inside_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    out_dir = Path(cfg["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch = Path(cfg["scratch_dir"])
    mannequin_stl = Path(cfg["mannequin_stl"])
    kit_stl = Path(cfg["kit_stl"])
    elev_deg = float(cfg.get("elev_deg", 34.0))
    t_vec = [float(x) for x in cfg.get("t_vec", [0.0, 181.41, 165.61])]
    samples = int(cfg.get("samples", 36))
    res_w = int(cfg.get("res_w", 1600))
    res_h = int(cfg.get("res_h", 1200))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.25

    # Deep obsidian-slate studio world with gentle soft ambient bounce for metallic reflections
    world = bpy.data.worlds.new("MW99StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt_w = world.node_tree
    bg = nt_w.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.11, 0.14, 1.0)
        bg.inputs[1].default_value = 0.72
    lp = nt_w.nodes.new("ShaderNodeLightPath")
    bg_cam = nt_w.nodes.new("ShaderNodeBackground")
    bg_cam.inputs[0].default_value = (0.012, 0.016, 0.024, 1.0)
    bg_cam.inputs[1].default_value = 1.0
    mix_sh = nt_w.nodes.new("ShaderNodeMixShader")
    out_w = nt_w.nodes.get("World Output")
    nt_w.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt_w.links.new(bg.outputs["Background"], mix_sh.inputs[1])
    nt_w.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt_w.links.new(mix_sh.outputs["Shader"], out_w.inputs["Surface"])

    # ------------------------------------------------------------------
    # Materials (bright enough to show every baroque bevel & facet crisply!)
    # ------------------------------------------------------------------
    def make_metal_mat(name: str, tint, metallic=0.62, rough=0.26, ao_fac=0.65, bump_str=0.022):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.68
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 7.0
        gam = nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.55
        links.new(ao.outputs["AO"], gam.inputs["Color"])
        mix_ao = nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_fac
        mix_ao.inputs["A"].default_value = tint
        links.new(gam.outputs["Color"], mix_ao.inputs["B"])
        links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.65
        noise.inputs["Detail"].default_value = 5.0
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.08
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    def make_clay_mat():
        mat = bpy.data.materials.new("Mannequin_WarmClay")
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.60
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 14.0
        mix_ao = nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.40
        mix_ao.inputs["A"].default_value = (0.76, 0.70, 0.64, 1.0)
        links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        return mat

    def make_ghost_mat():
        mat = bpy.data.materials.new("MidSlide_Ghost_Cyan")
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.20, 0.90, 0.98, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.12
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Alpha"].default_value = 0.62
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.84, 0.96, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.65
        return mat

    mat_gunmetal = make_metal_mat("Gunmetal_PLA", (0.48, 0.51, 0.57, 1.0), metallic=0.60, rough=0.25, ao_fac=0.64)
    mat_gold = make_metal_mat("Champagne_Gold_Pin", (0.94, 0.74, 0.30, 1.0), metallic=0.76, rough=0.22, ao_fac=0.40, bump_str=0.015)
    mat_emerald = make_metal_mat("Emerald_Side_Forks", (0.12, 0.88, 0.58, 1.0), metallic=0.52, rough=0.24, ao_fac=0.40, bump_str=0.015)
    mat_clay = make_clay_mat()
    mat_ghost = make_ghost_mat()

    def import_stl(path: Path, name: str, mat, smooth: bool = False):
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.active_object
        obj.name = name
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if smooth:
            for p in obj.data.polygons:
                p.use_smooth = True
        return obj

    def add_area_light(name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        direction = mathutils.Vector(target) - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    def clear_lights():
        for obj in list(bpy.data.objects):
            if obj.type == "LIGHT":
                bpy.data.objects.remove(obj, do_unlink=True)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    def aim_camera_explicit(loc, target, world_up=(0.0, 0.0, 1.0), lens=70.0):
        """Guaranteed exact right-handed look-at matrix (zero to_track_quat roll ambiguity!)."""
        loc_v = mathutils.Vector(loc)
        tgt_v = mathutils.Vector(target)
        up_v = mathutils.Vector(world_up).normalized()
        fwd = (tgt_v - loc_v).normalized()
        right = fwd.cross(up_v).normalized()
        cam_up = right.cross(fwd).normalized()
        # Blender camera looks along -Z, with +X right and +Y up
        rot_m = mathutils.Matrix((
            (right.x, cam_up.x, -fwd.x, loc_v.x),
            (right.y, cam_up.y, -fwd.y, loc_v.y),
            (right.z, cam_up.z, -fwd.z, loc_v.z),
            (0.0,     0.0,       0.0,   1.0),
        ))
        cam_obj.matrix_world = rot_m
        cam_data.lens = lens

    def set_visible(objs_on):
        on_set = set(objs_on)
        for o in bpy.data.objects:
            if o.type == "MESH":
                hide = o not in on_set
                o.hide_render = hide
                o.hide_viewport = hide

    # Import all meshes
    obj_mannequin = import_stl(mannequin_stl, "Adult_Head_Mannequin", mat_clay, smooth=True)
    obj_wig_w = import_stl(scratch / "_mw99_wigmount_wear.stl", "Crest_WigMount_Wear", mat_gunmetal)
    obj_clean_w = import_stl(scratch / "_mw99_clean_wear.stl", "Crest_Clean_Wear", mat_gunmetal)
    obj_pin_w = import_stl(scratch / "_mw99_center_pin_wear.stl", "Center_Pin_Seated", mat_gold)
    obj_pin_mid = import_stl(scratch / "_mw99_center_pin_mid_wear.stl", "Center_Pin_MidSlide", mat_ghost)
    obj_forks_w = import_stl(scratch / "_mw99_side_forks_wear.stl", "Side_Forks_Seated", mat_emerald)
    obj_kit = import_stl(kit_stl, "Hardware_Kit_Flat", mat_gold)

    # Separate 3-part hardware kit so curved center pin = Champagne Gold & mirror side forks = Emerald!
    bpy.context.view_layer.objects.active = obj_kit
    bpy.ops.object.select_all(action="DESELECT")
    obj_kit.select_set(True)
    bpy.ops.mesh.separate(type="LOOSE")
    kit_parts = list(bpy.context.selected_objects)
    for kp in kit_parts:
        ys = [v.co.y for v in kp.data.vertices]
        avg_y = sum(ys) / max(1, len(ys))
        kp.data.materials.clear()
        kp.data.materials.append(mat_gold if avg_y > 0.0 else mat_emerald)

    # Wear-frame to Mannequin head matrix (local +Y = top spear -> UP +Z, local +Z = front face -> BACK-UP +Y/+Z!)
    ce = math.cos(math.radians(elev_deg))
    se = math.sin(math.radians(elev_deg))
    M_head = mathutils.Matrix((
        (-1.0,  0.0, 0.0, t_vec[0]),
        ( 0.0, -se,  ce,  t_vec[1]),
        ( 0.0,  ce,  se,  t_vec[2]),
        ( 0.0,  0.0, 0.0, 1.0),
    ))

    # Upright standing studio matrix for standalone shots: local +Y -> world +Z (UP), local -Z (concave back) -> world -Y (toward camera!)
    # Check Rot_X(+90 deg): (x, y, z) -> (x, -z, y)!
    # Wait: if local +Z (front face) -> (0, -1, 0) [-Y], then local -Z (concave rear!) -> (0, +1, 0) [+Y]!
    # And local +Y (top spear!) -> (0, 0, +1) [+Z UP]! Det = +1!
    M_upright = mathutils.Matrix.Rotation(math.radians(90.0), 4, "X")

    # ==================================================================
    # SHOT 1: WORN ON ADULT HEAD MANNEQUIN — REAR 3/4 VIEW (UPRIGHT!)
    # ==================================================================
    for o in (obj_wig_w, obj_pin_w, obj_forks_w):
        o.matrix_world = M_head

    set_visible([obj_mannequin, obj_wig_w, obj_pin_w, obj_forks_w])
    clear_lights()
    add_area_light("Key1", (-340, 480, 380), (0, 120, 130), energy=420000, size=280, color=(1.0, 0.98, 0.94))
    add_area_light("Fill1", (380, 380, 220), (0, 120, 125), energy=220000, size=320, color=(0.82, 0.91, 1.0))
    add_area_light("Rim1", (80, -160, 420), (0, 130, 155), energy=260000, size=240, color=(1.0, 0.90, 0.72))

    # Shot 1 already 10/10 — only re-render if missing or force_all
    shot1_p = out_dir / "01_Mannequin_Rear34_Worn_4x3.jpg"
    if not shot1_p.exists() or cfg.get("force_all", False):
        aim_camera_explicit((-330, 470, 260), (0, 112, 118), world_up=(0, 0, 1), lens=64.0)
        scene.render.filepath = str(shot1_p)
        bpy.ops.render.render(write_still=True)

    # ==================================================================
    # SHOT 2: TOP-DOWN 128-DEG HEAD WRAP PROOF (GENEROUS BOTTOM DAGGER MARGIN!)
    # ==================================================================
    clear_lights()
    add_area_light("Key2", (-260, 340, 520), (0, 108, 150), energy=480000, size=320, color=(1.0, 0.98, 0.94))
    add_area_light("Fill2", (280, 280, 460), (0, 108, 150), energy=240000, size=300, color=(0.82, 0.92, 1.0))
    add_area_light("Rim2", (0, -140, 420), (0, 125, 155), energy=220000, size=260, color=(1.0, 0.90, 0.74))

    aim_camera_explicit((0, 275, 650), (0, 122, 138), world_up=(0, -1, 0), lens=60.0)
    scene.render.filepath = str(out_dir / "02_Mannequin_TopDown_128Wrap_4x3.jpg")
    bpy.ops.render.render(write_still=True)

    # ==================================================================
    # SHOT 3: CONCAVE REAR 5-WAY PINNING RIG (FULL SCROLL MARGIN BOTH SIDES!)
    # ==================================================================
    for o in (obj_wig_w, obj_pin_w, obj_forks_w, obj_pin_mid, obj_clean_w):
        o.matrix_world = M_upright

    set_visible([obj_wig_w, obj_pin_w, obj_forks_w])
    clear_lights()
    add_area_light("Key3", (-210, 320, 190), (0, 16, 4), energy=360000, size=240, color=(1.0, 0.98, 0.94))
    add_area_light("Fill3", (230, 290, -110), (0, 16, 4), energy=210000, size=260, color=(0.82, 0.92, 1.0))
    add_area_light("Rim3", (0, -140, 220), (0, 10, 10), energy=220000, size=240, color=(1.0, 0.88, 0.70))

    aim_camera_explicit((0, 430, 20), (0, 14, 0), world_up=(0, 0, 1), lens=72.0)
    scene.render.filepath = str(out_dir / "03_Rear_5Way_Pinning_Rig_4x3.jpg")
    bpy.ops.render.render(write_still=True)

    # ==================================================================
    # SHOT 4: CONTINUOUS CONCENTRIC CURVED INSERTION-SWEEP PROOF (ZERO TOP CLIP!)
    # ==================================================================
    set_visible([obj_wig_w, obj_pin_w, obj_pin_mid, obj_forks_w])
    clear_lights()
    add_area_light("Key4", (290, 240, 180), (0, 18, -8), energy=380000, size=240, color=(1.0, 0.98, 0.94))
    add_area_light("Fill4", (-190, 260, -120), (0, 18, -8), energy=210000, size=260, color=(0.76, 0.90, 1.0))
    add_area_light("Rim4", (220, -160, 180), (0, 12, -8), energy=230000, size=220, color=(1.0, 0.88, 0.72))

    aim_camera_explicit((335, 245, -40), (0, 14, -8), world_up=(0, 0, 1), lens=66.0)
    scene.render.filepath = str(out_dir / "04_Concentric_Sweep_Proof_4x3.jpg")
    bpy.ops.render.render(write_still=True)

    # ==================================================================
    # SHOT 5: SIDE-BY-SIDE VARIANTS (WIG-MOUNT ON SCREEN-LEFT, CLEAN ON SCREEN-RIGHT + FLAT KIT)
    # ==================================================================
    # Camera on +Y looking toward -Y has +X to screen-LEFT and -X to screen-RIGHT!
    M_left = mathutils.Matrix.Translation((+94.0, 0.0, 26.0)) @ M_upright
    M_right = mathutils.Matrix.Translation((-94.0, 0.0, 26.0)) @ M_upright
    M_kit = mathutils.Matrix.Translation((0.0, 28.0, -64.0)) @ mathutils.Matrix.Rotation(math.radians(-90.0), 4, "X") @ mathutils.Matrix.Scale(1.45, 4)

    for o in (obj_wig_w, obj_pin_w, obj_forks_w):
        o.matrix_world = M_left
    obj_clean_w.matrix_world = M_right
    for kp in kit_parts:
        kp.matrix_world = M_kit

    set_visible([obj_wig_w, obj_pin_w, obj_forks_w, obj_clean_w] + kit_parts)
    clear_lights()
    add_area_light("Key5", (-300, 540, 260), (0, 14, -8), energy=750000, size=380, color=(1.0, 0.98, 0.94))
    add_area_light("Fill5", (320, 500, -140), (0, 14, -8), energy=420000, size=380, color=(0.82, 0.91, 1.0))
    add_area_light("Rim5", (0, -180, 280), (0, 0, 0), energy=360000, size=340, color=(1.0, 0.90, 0.72))

    aim_camera_explicit((0, 790, 18), (0, 12, -12), world_up=(0, 0, 1), lens=66.0)
    scene.render.filepath = str(out_dir / "05_Variants_WigMount_Clean_Kit_4x3.jpg")
    bpy.ops.render.render(write_still=True)

    print("[BLENDER CYCLES DONE] Rendered 5 crisp upright studio images ->", out_dir, flush=True)


def main() -> None:
    if "--" in sys.argv and "inside_blender" in sys.argv:
        run_inside_blender()
        return

    SCRIPT_DIR = Path(__file__).resolve().parent
    REPO_ROOT = SCRIPT_DIR.parent
    sys.path.insert(0, str(SCRIPT_DIR))
    from path_config import find_drive_root

    proj = find_drive_root() / "04_MakerWorld_Models" / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"
    out_dir = proj / "04_Blender_Working" / "_mw99_mwr_renders"
    scratch = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\965b0810-9b92-4f4b-afb0-4b4294cbe491\scratch")

    cfg = {
        "out_dir": str(out_dir),
        "scratch_dir": str(scratch),
        "mannequin_stl": str(REPO_ROOT / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"),
        "kit_stl": str(proj / "05_Final_STL_Under500k" / "Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl"),
        "elev_deg": float(sys.argv[1]) if len(sys.argv) > 1 else 34.0,
        "t_vec": [float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])] if len(sys.argv) > 4 else [0.0, 181.41, 165.61],
        "samples": 36,
        "res_w": 1600,
        "res_h": 1200,
    }
    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(cfg),
        "inside_blender",
    ]
    print("[BLENDER] Launching headless Cycles studio suite (5 upright shots)...", flush=True)
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
