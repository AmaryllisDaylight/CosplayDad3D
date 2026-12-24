#!/usr/bin/env python3
"""
AutoLab Visual, CV & 6-Angle Head-Mannequin QA Auditor for Jester Mask
======================================================================
Runs zero-quota CV Silhouette/Void Diff + Interior Relief Diff + Headless Blender Cycles OPTIX
multi-angle sculpt, mannequin-fit, detachable-horn exploded, and macro groove/slit audits!

Usage:
    python labs/active/jester_mask/audit_jester_mask.py R01
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cosplaydad  # noqa: F401
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet
from cosplaydad.config import find_blender_exe, find_drive_root, find_mannequins_dir
from cosplaydad.labs.autolab import compare_interior_relief, compare_stl_to_concept

DRIVE_ROOT = find_drive_root()
LAB_OUT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Jester_Mask"
CONCEPT_FRONT = LAB_OUT_DIR / "concepts" / "concept_02_locked_jester_blueprint.png"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"


BLENDER_AUDIT_SCRIPT = r'''
import json, math, os, sys
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv
cfg_path = Path(argv[argv.index("--") + 1])
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(cfg.get("samples", 36))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.render.resolution_x = int(cfg.get("res_x", 720))
scene.render.resolution_y = int(cfg.get("res_y", 720))
scene.render.image_settings.file_format = "PNG"

# Prefer OPTIX/CUDA on RTX 3090
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
use_gpu = False
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        devs = [d for d in prefs.devices if d.type == backend]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == backend)
            scene.cycles.device = "GPU"
            use_gpu = True
            break
    except Exception:
        pass
if not use_gpu:
    scene.cycles.device = "CPU"

# Clean studio dark-slate world so pale matte clay sculpt details pop cleanly!
world = bpy.data.worlds.new("AuditWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.042, 0.046, 0.055, 1.0)
bg.inputs[1].default_value = 0.55

def make_mat(name, rgba, rough=0.52, metal=0.0, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat

mat_clay = make_mat("HonestMatteClay", (0.76, 0.75, 0.73, 1.0), rough=0.56, spec=0.28)
mat_clay_alt = make_mat("HornMatteClay", (0.82, 0.78, 0.72, 1.0), rough=0.50, spec=0.30)
mat_peg = make_mat("PegAccent", (0.58, 0.32, 0.78, 1.0), rough=0.45, spec=0.35)
mat_mann = make_mat("MannequinDark", (0.16, 0.18, 0.22, 1.0), rough=0.62, spec=0.22)

def import_stl(path_str, name, mat, smooth_angle_deg=32.0):
    bpy.ops.wm.stl_import(filepath=path_str)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Set smooth shading on porcelain curves while keeping crisp V-grooves sharp!
    for p in obj.data.polygons:
        p.use_smooth = True
    # Use Blender 5.x Edge Split modifier with split angle so grooves/bevels stay razor-crisp!
    mod = obj.modifiers.new("SharpGrooves", "EDGE_SPLIT")
    mod.split_angle = math.radians(smooth_angle_deg)
    mod.use_edge_angle = True
    return obj

# Three-point studio raking lighting (reveals EVERY groove, dimple & bevel honestly!)
def add_light(name, loc, rot_deg, energy, size, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo

# Key raking light from upper front-left, soft cool fill from front-right, rim from rear-top
# Bright studio porcelain exposure so fine V-grooves & subtle cheek planes read clearly!
add_light("Key",  (-300, -400, 310), (58, 0, -38), 320000, 220, (1.0, 0.99, 0.96))
add_light("Fill", ( 320, -350, 140), (74, 0,  46), 135000, 280, (0.92, 0.95, 1.0))
add_light("Rim",  (   0,  360, 330), (128, 0, 180), 165000, 260, (0.96, 0.97, 1.0))
# Subtle inner rear light specifically active when inspecting rear view
back_light = add_light("BackInspect", (0, 400, 120), (80, 0, 180), 0.0, 240, (1.0, 0.99, 0.97))

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target, ortho_scale=None, lens=65.0):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = float(ortho_scale)
    else:
        cam_data.type = "PERSP"
        cam_data.lens = float(lens)

# Load assets
obj_int = import_stl(cfg["integrated_stl"], "Mask_Integrated", mat_clay, smooth_angle_deg=30.0)
obj_base = import_stl(cfg["detachable_base_stl"], "Mask_DetBase", mat_clay, smooth_angle_deg=30.0)
obj_hR = import_stl(cfg["horn_r_stl"], "Horn_R", mat_clay_alt, smooth_angle_deg=36.0)
obj_hL = import_stl(cfg["horn_l_stl"], "Horn_L", mat_clay_alt, smooth_angle_deg=36.0)
obj_pR = import_stl(cfg["peg_r_stl"], "Peg_R", mat_peg, smooth_angle_deg=25.0)
obj_pL = import_stl(cfg["peg_l_stl"], "Peg_L", mat_peg, smooth_angle_deg=25.0)
obj_man = import_stl(cfg["mannequin_stl"], "Mannequin", mat_mann, smooth_angle_deg=45.0)

all_objs = [obj_int, obj_base, obj_hR, obj_hL, obj_pR, obj_pL, obj_man]
def show_only(visible):
    vis_set = set(visible)
    for o in all_objs:
        hide = o not in vis_set
        o.hide_render = hide
        o.hide_viewport = hide

def render_shot(out_path, loc, target, visible, ortho_scale=None, lens=65.0, back_energy=0.0, res=(720, 720)):
    scene.render.resolution_x, scene.render.resolution_y = res
    back_light.data.energy = back_energy
    show_only(visible)
    aim_cam(loc, target, ortho_scale=ortho_scale, lens=lens)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

out_dir = Path(cfg["tiles_dir"])
out_dir.mkdir(parents=True, exist_ok=True)

# Mask vertical center approx Z = 120 mm (chin -28 to horn tips +268 -> span 296 mm)
c_mask = (0.0, 0.0, 120.0)
c_head = (0.0, 62.0, 108.0)

# 0. Exact 0-deg Ortho Clay Front (for AutoLab compare_interior_relief vs locked 2D blueprint!)
render_shot(out_dir / "ortho_clay_0deg.png", (0, -640, 120), (0, 0, 120), [obj_int], ortho_scale=340.0, res=(540, 740))

# Sheet 1 (6-Panel Sculpt + Mannequin Fit — generous margin above horn tips!)
render_shot(out_dir / "s1_01_front.png",        (   0, -625, 120), c_mask, [obj_int], lens=72.0)
render_shot(out_dir / "s1_02_hero34.png",       (-360, -510, 152), c_mask, [obj_int], lens=70.0)
render_shot(out_dir / "s1_03_back_inner.png",   (   0,  625, 118), c_mask, [obj_int], lens=72.0, back_energy=280000.0)
render_shot(out_dir / "s1_04_seated_front.png", (   0, -640, 118), c_head, [obj_int, obj_man], lens=70.0)
render_shot(out_dir / "s1_05_seated_34.png",    (-400, -460, 155), c_head, [obj_int, obj_man], lens=68.0)
render_shot(out_dir / "s1_06_seated_side.png",  (-635,   45, 118), c_head, [obj_int, obj_man], lens=70.0)

# Sheet 2 (4-Panel Macros & Detachable Horn Exploded View!)
render_shot(out_dir / "s2_01_macro_eyes_grooves.png", (-40, -245, 96), (0, -28, 82), [obj_int], lens=75.0)
render_shot(out_dir / "s2_02_macro_teeth_front.png",  (  0, -215, 20), (0, -34, 14), [obj_int], lens=80.0)
render_shot(out_dir / "s2_03_macro_slits_back.png",   (  0,  215, 26), (0, -25, 16), [obj_int], lens=75.0, back_energy=240000.0)

# Explode detachable horns & pegs cleanly along their outward-upward axes!
obj_hR.location = Vector((-10.0, 3.0, 36.0))
obj_hL.location = Vector((+10.0, 3.0, 36.0))
obj_pR.location = Vector(( -5.0, 1.5, 17.0))
obj_pL.location = Vector(( +5.0, 1.5, 17.0))
render_shot(out_dir / "s2_04_detachable_exploded.png", (-220, -495, 225), (0, 8, 160), [obj_base, obj_hR, obj_hL, obj_pR, obj_pL], lens=64.0)

print("BLENDER_AUDIT_COMPLETE")
'''


def audit_round(round_tag: str = "R01", skip_render: bool = False) -> None:
    out_dir = LAB_OUT_DIR / round_tag
    anat_dir = out_dir / "anatomical_stl"
    audit_dir = out_dir / "audit"
    tiles_dir = audit_dir / "tiles"
    audit_dir.mkdir(parents=True, exist_ok=True)
    tiles_dir.mkdir(parents=True, exist_ok=True)

    stl_int = anat_dir / "Jester_Mask_Integrated_Anat.stl"
    assert stl_int.is_file(), f"Missing {stl_int} — run build_jester_mask.py {round_tag} first!"

    print(f"==========================================================================")
    print(f"  AutoLab Audit: Jester Mask {round_tag}")
    print(f"==========================================================================")

    # 1. Zero-Quota Exact Orthographic CV Silhouette & Void Diff vs Concept Blueprint!
    print("\n[1/3] Running zero-quota CV Silhouette & Void Diff vs concept_01...")
    cv_res = compare_stl_to_concept(
        stl_path=stl_int,
        concept_img_path=CONCEPT_FRONT,
        out_diff_img=audit_dir / "cv_silhouette_diff.png",
        view_axis="Y",
    )
    print(
        f"  [CV SILHOUETTE] Sil-IoU={cv_res['silhouette_iou']:.2f}% | Outer-IoU={cv_res['outer_envelope_iou']:.2f}% | "
        f"VoidMatch={cv_res['void_match_score']:.2f}% | WidthMAE={cv_res['width_profile_mae']:.4f} | "
        f"Chamfer={cv_res['chamfer_dist_pct']:.3f}%"
    )

    # 2. Headless Blender Cycles OPTIX Renders (serialized via GPU lock!)
    print("\n[2/3] Rendering 6-Panel Sculpt+Mannequin Fit Sheet & 4-Panel Macro/Exploded Sheet (Cycles OPTIX)...")
    cfg = {
        "samples": 36,
        "res_x": 720,
        "res_y": 720,
        "integrated_stl": str(stl_int),
        "detachable_base_stl": str(anat_dir / "Jester_Mask_DetachableBase_Anat.stl"),
        "horn_r_stl": str(anat_dir / "Jester_Horn_Right_Anat.stl"),
        "horn_l_stl": str(anat_dir / "Jester_Horn_Left_Anat.stl"),
        "peg_r_stl": str(anat_dir / "Jester_HornPeg_Right_Anat.stl"),
        "peg_l_stl": str(anat_dir / "Jester_HornPeg_Left_Anat.stl"),
        "mannequin_stl": str(MANNEQUIN_PATH),
        "tiles_dir": str(tiles_dir),
    }

    if not skip_render:
        with tempfile.TemporaryDirectory() as td:
            cfg_p = Path(td) / "audit_cfg.json"
            scr_p = Path(td) / "audit_render.py"
            cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            scr_p.write_text(BLENDER_AUDIT_SCRIPT, encoding="utf-8")
            blender_exe = find_blender_exe()
            with acquire_blender_gpu_lock():
                proc = subprocess.run(
                    [str(blender_exe), "--background", "--python", str(scr_p), "--", str(cfg_p)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
            if proc.returncode != 0 or "BLENDER_AUDIT_COMPLETE" not in proc.stdout:
                print("BLENDER STDOUT:\n", proc.stdout[-2000:])
                print("BLENDER STDERR:\n", proc.stderr[-2000:])
                raise RuntimeError(f"Blender audit render failed (code {proc.returncode})!")

    # Compose clean labeled composite sheets
    sheet1_path = audit_dir / f"JesterMask_{round_tag}_SculptAndMannequin_6Panel.png"
    compose_grid_sheet(
        [
            ("1. FRONT (0 DEG MATTE CLAY)", tiles_dir / "s1_01_front.png"),
            ("2. 3/4 HERO (-36 DEG RAKING CLAY)", tiles_dir / "s1_02_hero34.png"),
            ("3. INNER BACK (BRIDGES + MARK + SLITS)", tiles_dir / "s1_03_back_inner.png"),
            ("4. SEATED FRONT (ADULT MANNEQUIN)", tiles_dir / "s1_04_seated_front.png"),
            ("5. SEATED 3/4 (FIT & CHEEK WRAP)", tiles_dir / "s1_05_seated_34.png"),
            ("6. SEATED SIDE (NOSE & EAR CLEARANCE)", tiles_dir / "s1_06_seated_side.png"),
        ],
        out_path=sheet1_path,
        cols=3,
        tile_size=(640, 640),
        title=f"Jester Mask ({round_tag}) — Sculpt Fidelity & Adult Head Mannequin Fit Audit",
    )

    sheet2_path = audit_dir / f"JesterMask_{round_tag}_MacrosAndDetachable_4Panel.png"
    compose_grid_sheet(
        [
            ("1. MACRO: EYES & PAINT-GUIDE V-GROOVES", tiles_dir / "s2_01_macro_eyes_grooves.png"),
            ("2. MACRO: ZIGZAG TEETH & HIDDEN SLITS (FRONT)", tiles_dir / "s2_02_macro_teeth_front.png"),
            ("3. MACRO: LOUVERED BREATHABLE SLITS (BACK)", tiles_dir / "s2_03_macro_slits_back.png"),
            ("4. EDITION B: DETACHABLE POKA-YOKE HORNS", tiles_dir / "s2_04_detachable_exploded.png"),
        ],
        out_path=sheet2_path,
        cols=2,
        tile_size=(640, 640),
        title=f"Jester Mask ({round_tag}) — Paint Grooves, Breathable Slits & Detachable Horns",
    )

    # 3. Interior Relief Diff (0-deg Ortho Clay vs Concept Blueprint!)
    print("\n[3/3] Running Interior Relief Diff (lighting-invariant SSIM / Edge-F1 vs concept_01)...")
    int_res = compare_interior_relief(
        clay_front_img=tiles_dir / "ortho_clay_0deg.png",
        concept_img_path=CONCEPT_FRONT,
        out_diagnostic_img=audit_dir / "interior_relief_diff.png",
        title=f"Jester Mask {round_tag} Interior Relief Diff",
    )
    print(
        f"  [INTERIOR RELIEF] Score={int_res.get('composite_interior_score', 0):.2f}/100 | "
        f"SSIM={int_res.get('interior_ssim_pct', 0):.1f}% | Edge-F1={int_res.get('edge_f1_pct', 0):.1f}% | "
        f"Cavity-NCC={int_res.get('cavity_ncc_pct', 0):.1f}%"
    )

    summary = {
        "round": round_tag,
        "cv_silhouette": cv_res,
        "interior_relief": int_res,
        "sheet1_mannequin": str(sheet1_path),
        "sheet2_macros": str(sheet2_path),
        "cv_diff_img": str(audit_dir / "cv_silhouette_diff.png"),
        "interior_diff_img": str(audit_dir / "interior_relief_diff.png"),
    }
    (audit_dir / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[AUDIT COMPLETE] Sheets saved in {audit_dir}")


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "R01"
    skip = "--skip-render" in sys.argv
    audit_round(tag, skip_render=skip)
