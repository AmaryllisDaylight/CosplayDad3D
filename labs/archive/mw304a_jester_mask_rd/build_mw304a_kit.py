#!/usr/bin/env python3
"""
MW_304A — Final Adult Cosplay Kit Builder, 6-Angle Mannequin Verification & Bambu .3mf Packer
=============================================================================================
Builds the complete R6 Champion MW_304A Jester Mask kit (100% Pure Parametric CAD, Zero AI Mesh):
  - Full ergonomic integrated-horn mask (4 pre-slotted hidden Footman strap bridges w/ Genus Lock,
    6 hidden 30-deg louvered mouth breathing slits, COSPLAY / DAD 3D inner shield Maker's Mark)
  - 01A: 256mm 45-deg Diagonal Bed-Ready STL (fits X1C/P1S/P2S/A1/H2S in one uncut piece!)
  - 01B: Upright Reclined STL (for Bambu H2S / large-format printers)
  - 02A/02B/02C: 3 Flat-Printing Inner Black Mesh Retainer Frames (Right Eye, Left Eye, Breathable Mouth)
  - 03A/03B: @CosplayDad3D v2.0 Long-Lever 3-Prong Fastex Side-Release Mask Buckles (zero supports)
  - Packs verified 2-plate Bambu Studio `.3mf` via `cosplaydad.cad.pack_3mf` with mandatory 3D audit!
  - Renders mandatory 6-Angle Head-Mannequin Verification Sheet (`Front`, `Inner Back`,
    `Seated Front`, `Seated 3/4`, `Seated Side`, `Seated Top-Down`) on `Adult_Cosplay_Head_Mannequin_mm.stl`!
  - Generates AutoLab Evolution Strip + Process Meta-Grader Scorecard!
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

import manifold3d as m3d
import numpy as np

from cosplaydad.cad import mask_buckle, pack_3mf
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_dfam_part, export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root, find_mannequins_dir

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mw304a import (
    BP_JSON,
    JesterMask304A,
    MANNEQUIN_PATH,
    MaskParams,
    SESSION_DIR,
    audit_manifold,
    audit_mannequin_fit,
    orient_for_256_diagonal,
    orient_for_upright_print,
)
from run_round import make_session


DRIVE_ROOT = find_drive_root()
MW_OUT_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_304A_Jester_Mask_The_Freak_Circus"


BLENDER_MANNEQUIN_6PANEL = r'''
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv
cfg = json.loads(Path(argv[argv.index("--") + 1]).read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(cfg.get("samples", 36))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"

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

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.045, 0.050, 0.060, 1.0)
bg.inputs[1].default_value = 0.55

def make_mat(name, rgba, rough=0.52, spec=0.30):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat

mat_mask = make_mat("PorcelainClay", (0.80, 0.79, 0.77, 1.0), rough=0.54, spec=0.30)
mat_mann = make_mat("MannequinDark", (0.14, 0.16, 0.20, 1.0), rough=0.62, spec=0.22)

def import_stl(path_str, name, mat, smooth_deg=32.0):
    bpy.ops.wm.stl_import(filepath=path_str)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new("SharpGrooves", "EDGE_SPLIT")
    mod.split_angle = math.radians(smooth_deg)
    mod.use_edge_angle = True
    return obj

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

add_light("Key",  (-300, -420, 310), (58, 0, -38), 320000, 220, (1.0, 0.99, 0.96))
add_light("Fill", ( 320, -360, 140), (74, 0,  46), 140000, 280, (0.92, 0.95, 1.0))
add_light("Rim",  (   0,  360, 330), (128, 0, 180), 170000, 260, (0.96, 0.97, 1.0))
back_light = add_light("BackInspect", (0, 420, 125), (80, 0, 180), 0.0, 240, (1.0, 0.99, 0.97))
top_light = add_light("TopInspect", (0, 20, 520), (0, 0, 0), 0.0, 260, (1.0, 0.99, 0.97))

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target, lens=70.0, up_axis="Y"):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", up_axis).to_euler()
    cam_data.type = "PERSP"
    cam_data.lens = float(lens)

obj_mask = import_stl(cfg["mask_anat_stl"], "MW304A_Mask", mat_mask, smooth_deg=32.0)
obj_man = import_stl(cfg["mannequin_stl"], "AdultMannequin", mat_mann, smooth_deg=45.0)

def render_shot(out_path, loc, target, show_man, lens=70.0, back_e=0.0, top_e=0.0, up_axis="Y"):
    obj_man.hide_render = not show_man
    obj_man.hide_viewport = not show_man
    back_light.data.energy = back_e
    top_light.data.energy = top_e
    aim_cam(loc, target, lens=lens, up_axis=up_axis)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

out_dir = Path(cfg["tiles_dir"])
out_dir.mkdir(parents=True, exist_ok=True)
c_mask = (0.0, 0.0, 108.0)
c_head = (0.0, 56.0, 100.0)

render_shot(out_dir / "01_front.png",        (   0, -680, 108), c_mask, False, lens=72.0)
render_shot(out_dir / "02_inner_back.png",   (   0,  680, 108), c_mask, False, lens=72.0, back_e=300000.0)
render_shot(out_dir / "03_seated_front.png", (   0, -680, 104), c_head, True,  lens=70.0)
render_shot(out_dir / "04_seated_34.png",    (-420, -490, 150), c_head, True,  lens=68.0)
render_shot(out_dir / "05_seated_side.png",  (-660,   45, 104), c_head, True,  lens=70.0)
render_shot(out_dir / "06_seated_top.png",   (   0,   35, 620), (0, 35, 95), True, lens=65.0, top_e=220000.0, up_axis="Y")
# Dedicated close-up lower-face & chin verification shots (Front + 3/4 + Side)!
render_shot(out_dir / "07_macro_lower_front.png", (   0, -300,  2), ( 0, -22,  0), False, lens=78.0)
render_shot(out_dir / "07_macro_lower_34.png",    (-215, -260, 22), (-6, -24, 14), True,  lens=78.0)
render_shot(out_dir / "07_macro_lower_side.png",  (-310,   -6,  8), ( 0, -14,  8), False, lens=78.0)
print("MANNEQUIN_6PANEL_DONE")
'''


def render_mannequin_6panel(mask_anat_stl: Path, out_sheet: Path, out_macro: Path, samples: int = 36) -> Path:
    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        tiles_dir = td / "tiles"
        script_p = td / "render_man6.py"
        cfg_p = td / "cfg.json"
        script_p.write_text(BLENDER_MANNEQUIN_6PANEL, encoding="utf-8")
        cfg_p.write_text(json.dumps({
            "mask_anat_stl": str(mask_anat_stl),
            "mannequin_stl": str(MANNEQUIN_PATH),
            "tiles_dir": str(tiles_dir),
            "samples": samples,
        }), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender_exe), "--background", "--python", str(script_p), "--", str(cfg_p)],
                check=True,
            )
        compose_grid_sheet(
            [
                ("1. FRONT (SCULPT & HAIRLINE PAINT GROOVES)", open_rgb(tiles_dir / "01_front.png")),
                ("2. INNER BACK (4 BRIDGES + SHIELD MARK — SOLID GRIN)", open_rgb(tiles_dir / "02_inner_back.png")),
                ("3. SEATED FRONT (OPEN PUPIL ALIGNMENT)", open_rgb(tiles_dir / "03_seated_front.png")),
                ("4. SEATED 3/4 (SMOOTH EGG CHEEK & CHIN)", open_rgb(tiles_dir / "04_seated_34.png")),
                ("5. SEATED SIDE (NOSE & EAR CLEARANCE)", open_rgb(tiles_dir / "05_seated_side.png")),
                ("6. SEATED TOP-DOWN (TEMPLE & BRIDGE CLEARANCE)", open_rgb(tiles_dir / "06_seated_top.png")),
            ],
            out_sheet,
            cols=3,
            tile_size=(640, 640),
            title="MW_304A Jester Mask (R9 Smooth Chin) — 6-Angle Ergonomic & Adult Mannequin Fit Verification",
        )
        compose_grid_sheet(
            [
                ("1. FRONT CHIN & GRIN MACRO", open_rgb(tiles_dir / "07_macro_lower_front.png")),
                ("2. 3/4 LOWER FACE & CHIN MACRO", open_rgb(tiles_dir / "07_macro_lower_34.png")),
                ("3. 90° SIDE CHIN PROFILE MACRO", open_rgb(tiles_dir / "07_macro_lower_side.png")),
            ],
            out_macro,
            cols=3,
            tile_size=(640, 640),
            title="MW_304A (R9 Smooth Chin Polish) — Front / 3/4 / Side Lower-Face & Chin Close-Up Verification",
        )
    return out_sheet


def export_stl(man: m3d.Manifold, path: Path, label: str, expected_islands: int = 1) -> dict:
    info = audit_manifold(man, label, expected_islands=expected_islands)
    path.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(man, path)
    info["file"] = path.name
    info["size_kb"] = round(path.stat().st_size / 1024.0, 1)
    return info


def build_final_kit() -> None:
    stl_dir = MW_OUT_DIR / "05_Final_STL_Under500k"
    mf_dir = MW_OUT_DIR / "06_Bambu_3MF_Profile"
    turn_dir = MW_OUT_DIR / "01_4Pose_Turnarounds"
    for d in (MW_OUT_DIR, stl_dir, mf_dir, turn_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("==========================================================================")
    print("  BUILDING MW_304A FINAL ADULT COSPLAY KIT (R9 CHAMPION — SMOOTH PORCELAIN CHIN)")
    print("==========================================================================", flush=True)

    # Remove stale 02C mouth mesh STL from earlier R6 build (mouth slits removed per user!)
    stale_mouth_mesh = stl_dir / "02C_Inner_Mesh_MouthBreathable_Flat_mm.stl"
    if stale_mouth_mesh.is_file():
        stale_mouth_mesh.unlink()

    params = MaskParams(
        include_straps=True,
        include_breath_slits=False,
        include_makers_mark=True,
    )
    builder = JesterMask304A(params=params, bp_path=BP_JSON)
    m_anat, aud_anat = builder.build_mask_anatomical()

    # Verify Adult Head Mannequin fit WITH all 4 hidden strap bridges attached!
    print("\n[FIT AUDIT] Verifying Adult Head Mannequin fit with 4 hidden bridges attached...", flush=True)
    man_fit = audit_mannequin_fit(m_anat)
    assert man_fit["mannequin_collision_vol_mm3"] < 0.01, f"Ergonomic mask collided with mannequin: {man_fit}"

    # Export canonical anatomical STL to session champion folder for 6-angle mannequin verification!
    anat_verify_stl = SESSION_DIR / "03_Champion" / "MW_304A_FINAL_Ergonomic_Anat.stl"
    export_binary_stl_from_manifold(m_anat, anat_verify_stl)

    # Export all 6 print-ready STLs!
    print("\n[EXPORT] Exporting 6 watertight print-ready STLs...", flush=True)
    m_diag = orient_for_256_diagonal(m_anat, recline_deg=44.0, shave_chin_mm=params.bed_shave_chin_mm)
    m_upright = orient_for_upright_print(m_anat, recline_deg=14.0, shave_chin_mm=params.bed_shave_chin_mm)

    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)

    def _center_z0(m: m3d.Manifold) -> m3d.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    stl_records = [
        export_stl(m_diag,    stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl", "01A_Mask_256Diag", 1),
        export_stl(m_upright, stl_dir / "01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl",    "01B_Mask_Upright", 1),
        export_stl(builder.build_flat_mesh_retainer(builder.eye_polys[-1]), stl_dir / "02A_Inner_Mesh_EyeRight_Flat_mm.stl", "02A_EyeMesh_R", 1),
        export_stl(builder.build_flat_mesh_retainer(builder.eye_polys[+1]), stl_dir / "02B_Inner_Mesh_EyeLeft_Flat_mm.stl",  "02B_EyeMesh_L", 1),
        export_stl(_center_z0(b2["male_print"]),   stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl",    "03A_Buckle_Male",   1),
        export_stl(_center_z0(b2["female_print"]), stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl", "03B_Buckle_Female", 1),
    ]

    # Check DfAM on bed-ready 256mm diag STL
    dfam_diag = audit_dfam_part(stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl")
    print(f"  [DFAM 256 DIAG] dims={dfam_diag['dims_mm']}, Z0_area={dfam_diag['z0_area_mm2']} mm2, overhang>55={dfam_diag['overhang_gt55_pct']}%, fits_bed={dfam_diag['fits_bambu_bed']}", flush=True)

    # Pack 2-Plate Bambu Studio `.3mf` via canonical `cosplaydad.cad.pack_3mf` with `--audit`!
    print("\n[3MF PACK] Packing 2-plate Bambu Studio .3mf with mandatory 3D plate audit...", flush=True)
    out_3mf = mf_dir / "MW_304A_Jester_Mask_V2_Complete_Kit_256mm.3mf"
    manifest = {
        "title": "MW_304A Jester Mask V2 (The Freak Circus) - Integrated Horns Complete Kit (256mm X1C/P1S/P2S/A1/H2S)",
        "output": str(out_3mf),
        "filaments": ["#F4F4F4", "#1C1E22"],
        "audit": True,
        "plates": [
            {
                "name": "Plate 1 - Sculpted Jester Mask V2 Integrated Horns 256mm Diag (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {
                        "stl": str(stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl"),
                        "name": "01A_Jester_Mask_V2_Integrated_256Diag",
                        "x": 128.0,
                        "y": 128.0,
                    },
                ],
            },
            {
                "name": "Plate 2 - Flat Eye Mesh Retainers & v2.0 Side-Release Buckles (Zero Support, Black)",
                "color": "#1C1E22",
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl"),          "name": "03A_Buckle_Male_1",    "x": 78.0,  "y": 52.0},
                    {"stl": str(stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl"),      "name": "03B_Buckle_Female_1",  "x": 178.0, "y": 52.0},
                    {"stl": str(stl_dir / "02A_Inner_Mesh_EyeRight_Flat_mm.stl"),          "name": "02A_Inner_Mesh_EyeR",  "x": 78.0,  "y": 128.0},
                    {"stl": str(stl_dir / "02B_Inner_Mesh_EyeLeft_Flat_mm.stl"),           "name": "02B_Inner_Mesh_EyeL",  "x": 178.0, "y": 128.0},
                    {"stl": str(stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl"),          "name": "03A_Buckle_Male_2",    "x": 78.0,  "y": 204.0},
                    {"stl": str(stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl"),      "name": "03B_Buckle_Female_2",  "x": 178.0, "y": 204.0},
                ],
            },
        ],
    }
    man_path = mf_dir / "mw304a_3mf_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    pack_3mf.pack_from_manifest(man_path)

    # Render mandatory 6-Angle Adult Head Mannequin Verification Sheet + Lower-Face 3/4 Macro!
    print("\n[RENDER] Rendering mandatory 6-Angle Adult Head Mannequin Fit Sheet + Lower-Face Macro...", flush=True)
    man_sheet = turn_dir / "MW_304A_SculptAndMannequin_6Panel.png"
    macro_img = turn_dir / "MW_304A_LowerFace_Macro_34.png"
    render_mannequin_6panel(anat_verify_stl, man_sheet, macro_img, samples=36)

    # Generate AutoLab Evolution Strip + Process Meta-Grader Scorecard!
    print("\n[SCORECARD] Generating AutoLab Evolution Strip & Process Meta-Grader Scorecard...", flush=True)
    sess = make_session()
    stages = []
    for rid, lbl in [
        ("R1", "R1 Baseline"),
        ("R4", "R4 Keep"),
        ("R6", "R6 Keep"),
        ("R8", "R8 Final (Porcelain Egg)"),
    ]:
        rm = json.loads((sess.round_dir(rid) / "metrics.json").read_text())
        stages.append({"label": lbl, "img": rm["ortho_clay"]})
    evo_path = sess.compose_evolution(stages, out_path=SESSION_DIR / "MW_304A_Evolution.jpg")
    grade_rep = sess.grade(out_png=SESSION_DIR / "MW_304A_Process_Scorecard.png")
    print(f"  [META-GRADER] Grade={grade_rep.get('grade')} | Score={grade_rep.get('overall_score')} | Evo={evo_path}", flush=True)

    # Save build summary JSON
    summary = {
        "model_id": "MW_304A_Jester_Mask_The_Freak_Circus",
        "champion_round": "R9",
        "cad_source": "100% Pure Parametric Analytical CAD + manifold3d (Zero Tripo / Zero AI Mesh)",
        "breathable_mouth_slits": 0,
        "hidden_strap_bridges": 4,
        "makers_mark": "COSPLAY / DAD 3D Primary Armorer's Shield (22.0 mm, inner forehead)",
        "anatomical_audit": aud_anat,
        "mannequin_fit": man_fit,
        "dfam_256_diag": dfam_diag,
        "stls": stl_records,
        "bambu_3mf": str(out_3mf),
        "mannequin_6panel": str(man_sheet),
        "lower_face_macro": str(macro_img),
        "autolab_evolution": str(evo_path),
        "autolab_scorecard": str(SESSION_DIR / "MW_304A_Process_Scorecard.png"),
        "autolab_meta_grade": grade_rep,
    }
    (MW_OUT_DIR / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] MW_304A Final Kit Built & Audited -> {MW_OUT_DIR}", flush=True)


if __name__ == "__main__":
    build_final_kit()
