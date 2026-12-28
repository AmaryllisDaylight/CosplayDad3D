#!/usr/bin/env python3
"""
Autonomous Benchmark & 2x2 Blender OPTIX Cutaway Visual Critic (`benchmark_wearable_ergo.py`)
=============================================================================================
Runs the complete `@CosplayDad3D` wearable ergonomics benchmark suite on ALL 3 real
read-only Google Drive mask benchmarks + Articulated Multi-Lame Pauldron & Elbow Cop +
Universal 5 mm Fit-Test Rings sliced in real Bambu Studio CLI, computes the objective
sub-scores, and renders ONE compact `1600x1200` 2x2 Blender Cycles OPTIX Cutaway Visual
Critic Sheet per round (`cutaway_critic_<round_id>.png`)!

Panels on the 1600x1200 2x2 Cutaway Sheet:
  1. Top-Left     : Sagittal Midline Cutaway (Mask + Head Mannequin + Eyeglasses Keep-Out Box)
  2. Top-Right    : Axial Cheek / Temple / Ear Cutaway (Z <= 86mm top-down slice + Strap Bridges)
  3. Bottom-Left  : Sightline FOV Cone Overlay (3/4 Seated Mask + Translucent Green FOV Cones + 2D HUD)
  4. Bottom-Right : Articulated Flexion Sequence (0° -> 55° -> 110° Multi-Lame Progression + 5mm Fit Ring)
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
import trimesh

# Ensure workspace + sprint modules + circuit_breaker are importable
REPO_ROOT = Path(r"c:\P\CosplayDad3D")
SPRINT_CODE_DIR = REPO_ROOT / "labs" / "active" / "sprint_07_wearable_ergo"
SUPERVISOR_DIR = REPO_ROOT / "labs" / "active" / "sprint_supervisor"
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "sprint_07_wearable_ergo"
for _p in (REPO_ROOT, SPRINT_CODE_DIR, SUPERVISOR_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import circuit_breaker as cb
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.wearable_armor import (
    _ensure_positive_manifold,
    export_mannequin_cutaway_stl,
    load_mannequin,
)
from cosplaydad.cad.sheets import compose_grid_sheet, load_font
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe

from articulated_lame_forge import (
    audit_articulated_flexion,
    build_articulated_elbow_cop,
    build_articulated_pauldron,
)
from mask_ergonomics import (
    HEAD_CENTER,
    audit_mask_fit,
    audit_mask_multiscale,
    build_eyeglasses_keepout_manifold,
    compute_sightline_fov,
    load_head_mannequin_scaled,
    refit_raw_mask_ergonomic,
)
from universal_fit_ring import extract_fit_ring_from_stl, slice_and_audit_fit_ring

# Read-only real wearable benchmarks on Drive (NEVER modified!)
BENCHMARK_DOTTORE_RAW = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask\03_Tripo_Raw_90MB\6b7aa1b5-b5cb-47c5-b323-34c918e737f4.stl"
)
BENCHMARK_JESTER_MASK = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl"
)
BENCHMARK_ABYSS_MASK = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"
)
FOREARM_MANNEQUIN = REPO_ROOT / "assets" / "mannequins" / "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl"


# ==============================================================================
# 1. VISUAL FOV CONE MESH + 2D HUD RENDERER
# ==============================================================================
def _build_fov_cone_mesh(
    fov_data: Dict[str, Any],
    size: str = "M",
    cone_len_mm: float = 92.0,
) -> mf.Manifold:
    """
    Build 2 smooth, continuous translucent 3D visual FOV cones projecting cleanly from both
    adult eye pupils through the exact unobstructed eye-aperture angular boundary (zero spiky sticks!).
    """
    import cv2

    _, _, lms = load_head_mannequin_scaled(size)
    az_deg = np.asarray(fov_data["az_deg"], dtype=np.float64)
    el_deg = np.asarray(fov_data["el_deg"], dtype=np.float64)
    vis_l = np.asarray(fov_data["vis_left"], dtype=bool)
    vis_r = np.asarray(fov_data["vis_right"], dtype=bool)

    parts: List[mf.Manifold] = []
    for pupil, vis in ((lms["eye_left"], vis_l), (lms["eye_right"], vis_r)):
        u8 = (vis.astype(np.uint8) * 255)
        cnts, _ = cv2.findContours(u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cnts:
            continue
        cnt = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(np.float64)
        if len(cnt) < 6:
            continue
        # Resample & smooth boundary loop in (az, el) space
        diffs = np.diff(np.vstack([cnt, cnt[0:1]]), axis=0)
        cum = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
        if cum[-1] < 1e-3:
            continue
        n_loop = 64
        sq = np.linspace(0.0, float(cum[-1]), n_loop, endpoint=False)
        cx = np.interp(sq, cum, np.append(cnt[:, 0], cnt[0, 0]))
        cy = np.interp(sq, cum, np.append(cnt[:, 1], cnt[0, 1]))
        for _ in range(4):
            cx = 0.25 * np.roll(cx, -1) + 0.50 * cx + 0.25 * np.roll(cx, 1)
            cy = 0.25 * np.roll(cy, -1) + 0.50 * cy + 0.25 * np.roll(cy, 1)
        az_l = np.radians(np.interp(cx, np.arange(len(az_deg)), az_deg))
        el_l = np.radians(np.interp(cy, np.arange(len(el_deg)), el_deg))

        dirs = np.column_stack([np.cos(el_l) * np.sin(az_l), -np.cos(el_l) * np.cos(az_l), np.sin(el_l)])
        p_near = pupil[None, :] + 14.0 * dirs
        p_far = pupil[None, :] + float(cone_len_mm) * dirs
        c_near = p_near.mean(axis=0)
        c_far = p_far.mean(axis=0)

        verts = np.vstack([p_near, p_far, [c_near, c_far]])
        i_cn, i_cf = 2 * n_loop, 2 * n_loop + 1
        tris: List[Tuple[int, int, int]] = []
        for k in range(n_loop):
            kn = (k + 1) % n_loop
            tris.append((k, kn, n_loop + kn))
            tris.append((k, n_loop + kn, n_loop + k))
            tris.append((kn, k, i_cn))
            tris.append((n_loop + k, n_loop + kn, i_cf))
        parts.append(_ensure_positive_manifold(verts, np.asarray(tris, dtype=np.uint32)))

    if not parts:
        return mf.Manifold.sphere(1.0)
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def _render_fov_hud_inset(fov_data: Dict[str, Any], width: int = 240, height: int = 160) -> Image.Image:
    """Render a crisp 2D angular FOV heatmap inset (`-65..+65° H x -45..+30° V`)."""
    vis_l = np.asarray(fov_data["vis_left"], dtype=bool)
    vis_r = np.asarray(fov_data["vis_right"], dtype=bool)
    # Flip vertically so +30° up is at top of image, -45° down at bottom
    vl = vis_l[::-1, :]
    vr = vis_r[::-1, :]
    h_g, w_g = vl.shape
    rgb = np.zeros((h_g, w_g, 3), dtype=np.uint8)
    rgb[:, :] = (26, 30, 40)                      # Blocked
    rgb[vl ^ vr] = (46, 156, 175)                 # Monocular clear (teal)
    rgb[vl & vr] = (58, 222, 128)                 # Binocular clear (bright emerald)

    grid_im = Image.fromarray(rgb, mode="RGB").resize((width - 16, height - 42), Image.Resampling.NEAREST)
    hud = Image.new("RGB", (width, height), (14, 17, 24))
    hud.paste(grid_im, (8, 24))
    draw = ImageDraw.Draw(hud)
    font = load_font(12)
    draw.rectangle([7, 23, width - 8, height - 18], outline=(90, 108, 130), width=1)
    # Draw crosshair at (0°, 0°)
    cx = 8 + (width - 16) // 2
    cy = 24 + int((30.0 / 75.0) * (height - 42))
    draw.line([(8, cy), (width - 9, cy)], fill=(255, 255, 255), width=1)
    draw.line([(cx, 24), (cx, height - 19)], fill=(255, 255, 255), width=1)
    draw.text(
        (8, 5),
        f"BINO {fov_data['binocular_fov_pct']:.0f}% | COMB {fov_data['combined_fov_pct']:.0f}%",
        fill=(120, 245, 165),
        font=font,
    )
    draw.text(
        (8, height - 15),
        f"DOWN {fov_data['downward_nav_fov_pct']:.0f}% | PERIPH {fov_data['peripheral_fov_pct']:.0f}%",
        fill=(185, 210, 235),
        font=font,
    )
    return hud


# ==============================================================================
# 2. BLENDER CYCLES OPTIX 4-PANEL CUTAWAY RENDERER (WRAPPED IN GPU LOCK!)
# ==============================================================================
BLENDER_CUTAWAY_SCRIPT = r'''
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv
cfg = json.loads(Path(argv[argv.index("--") + 1]).read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(cfg.get("samples", 32))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.render.resolution_x = int(cfg.get("tile_w", 780))
scene.render.resolution_y = int(cfg.get("tile_h", 560))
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

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("CutawayWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.048, 0.054, 0.068, 1.0)
bg.inputs[1].default_value = 0.65

def make_mat(name, rgba, rough=0.45, metal=0.0, alpha=1.0, emit_col=None, emit_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emit_col is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emit_col
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat

mat_mask   = make_mat("MaskIvory",    (0.84, 0.80, 0.74, 1.0), rough=0.42, metal=0.04)
mat_head   = make_mat("HeadSlate",    (0.18, 0.21, 0.27, 1.0), rough=0.60, metal=0.00)
mat_glass  = make_mat("GlassesCyan",  (0.14, 0.78, 0.92, 1.0), rough=0.20, metal=0.05, alpha=0.42, emit_col=(0.12, 0.68, 0.88, 1.0), emit_str=0.45)
mat_fov    = make_mat("FOVGreen",     (0.16, 0.88, 0.44, 1.0), rough=0.20, metal=0.00, alpha=0.19, emit_col=(0.14, 0.86, 0.42, 1.0), emit_str=0.38)
mat_armor  = make_mat("ArmorBronze",  (0.68, 0.54, 0.36, 1.0), rough=0.30, metal=0.82)
mat_ring   = make_mat("FitRingAmber", (0.92, 0.64, 0.20, 1.0), rough=0.36, metal=0.15)

def clear_mesh_objs():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

def import_stl(path_str, name, mat, loc=(0,0,0), rot_deg=(0,0,0), smooth_deg=36.0):
    bpy.ops.wm.stl_import(filepath=path_str)
    obj = bpy.context.active_object
    obj.name = name
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(smooth_deg)
    mod.use_edge_angle = True
    return obj

cam_data = bpy.data.cameras.new("CutCam")
cam_data.lens = 68.0
cam_data.clip_start = 0.5
cam_data.clip_end = 10000.0
cam_obj = bpy.data.objects.new("CutCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def setup_lights(target, span):
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    d = span * 2.1
    e0 = d * d * 4.5
    specs = [
        ("Key",  (target[0] - d*0.95, target[1] - d*0.95, target[2] + d*0.75), e0*2.2, span*0.95, (1.0, 0.96, 0.90)),
        ("Fill", (target[0] + d*1.15, target[1] - d*0.70, target[2] + d*0.30), e0*0.95, span*1.30, (0.82, 0.90, 1.0)),
        ("Rim",  (target[0] + d*0.40, target[1] + d*1.15, target[2] + d*0.70), e0*1.75, span*0.85, (1.0, 0.92, 0.80)),
        ("Top",  (target[0],          target[1] - d*0.20, target[2] + d*1.40), e0*0.90, span*1.10, (0.96, 0.97, 1.0)),
    ]
    tvec = Vector(target)
    for nm, loc, en, sz, col in specs:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = en
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (tvec - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def aim_cam(loc, target, ortho=False, ortho_scale=300.0):
    cam_data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam_data.ortho_scale = ortho_scale
    cam_obj.location = loc
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# ---- PANEL 1: SAGITTAL CUTAWAY (Nose, Brow, Glasses & Breathing Air Gap) ----
clear_mesh_objs()
import_stl(cfg["sag_head"], "SagHead", mat_head)
import_stl(cfg["sag_mask"], "SagMask", mat_mask)
import_stl(cfg["sag_glasses"], "SagGlasses", mat_glass)
tgt1 = (0.0, 20.0, 70.0)
setup_lights(tgt1, 310.0)
# Centered lateral sagittal profile revealing forehead, glasses, nose tip, & open mouth breathing vent!
aim_cam((-560.0, -25.0, 74.0), tgt1, ortho=False)
scene.render.filepath = cfg["out_p1"]
bpy.ops.render.render(write_still=True)

# ---- PANEL 2: AXIAL CUTAWAY (Cheeks, Temples, Ears, Glasses Arms & Strap Bridges) ----
clear_mesh_objs()
import_stl(cfg["ax_head"], "AxHead", mat_head)
import_stl(cfg["ax_mask"], "AxMask", mat_mask)
import_stl(cfg["ax_glasses"], "AxGlasses", mat_glass)
tgt2 = (0.0, 32.0, 68.0)
setup_lights(tgt2, 280.0)
aim_cam((0.0, -14.0, 610.0), tgt2, ortho=False)
scene.render.filepath = cfg["out_p2"]
bpy.ops.render.render(write_still=True)

# ---- PANEL 3: SIGHTLINE FOV CONE OVERLAY (Seated 3/4 + Smooth Translucent FOV Cones) ----
clear_mesh_objs()
import_stl(cfg["full_head"], "FullHead", mat_head)
import_stl(cfg["full_mask"], "FullMask", mat_mask)
import_stl(cfg["fov_cones"], "FOVCones", mat_fov)
tgt3 = (0.0, 8.0, 74.0)
setup_lights(tgt3, 320.0)
aim_cam((-295.0, -405.0, 175.0), tgt3, ortho=False)
scene.render.filepath = cfg["out_p3"]
bpy.ops.render.render(write_still=True)

# ---- PANEL 4: ARTICULATED FLEXION SEQUENCE (0° -> 55° -> 110°) + 5mm FIT-TEST RING ----
# Rotate each elbow pose +68° around Z so camera sees the TRUE lateral bending profile (0° -> 55° -> 110°)!
clear_mesh_objs()
offsets = [-295.0, -20.0, 260.0]
for ang_key, x_off in zip(["0", "55", "110"], offsets):
    pinfo = cfg["flex_poses"][ang_key]
    import_stl(pinfo["limb_stl"], f"Limb_{ang_key}", mat_head, loc=(x_off, 0.0, 48.0), rot_deg=(0.0, 0.0, 68.0))
    import_stl(pinfo["armor_stl"], f"Armor_{ang_key}", mat_armor, loc=(x_off, 0.0, 48.0), rot_deg=(0.0, 0.0, 68.0))
# Showcase the 5.0 mm labeled Fit-Test Ring cleanly & prominently in bottom-center foreground!
import_stl(cfg["fit_ring_stl"], "FitRing", mat_ring, loc=(-5.0, -340.0, -180.0), rot_deg=(58.0, 0.0, 0.0))
tgt4 = (10.0, 0.0, -35.0)
setup_lights(tgt4, 920.0)
aim_cam((10.0, -1620.0, 145.0), tgt4, ortho=False)
scene.render.filepath = cfg["out_p4"]
bpy.ops.render.render(write_still=True)
'''


def render_cutaway_critic_sheet(
    *,
    refitted_mask_stl: Path,
    fov_data: Dict[str, Any],
    elbow_exported_poses: Dict[str, Dict[str, str]],
    fit_ring_stl: Path,
    out_sheet_png: Path,
    round_id: str,
    size: str = "M",
    samples: int = 30,
) -> Path:
    """
    Build watertight sagittal & axial cutaway STLs + 3D FOV cone mesh, render all 4 panels
    in ONE headless Blender Cycles OPTIX call (protected by `acquire_blender_gpu_lock()`),
    composite the 2D FOV HUD inset onto Panel 3, and stitch into ONE compact `1600x1200` 2x2 PNG!
    """
    out_sheet_png = Path(out_sheet_png)
    out_sheet_png.parent.mkdir(parents=True, exist_ok=True)
    head_tm, head_mf, _ = load_head_mannequin_scaled(size)
    glasses_mf = build_eyeglasses_keepout_manifold(size)
    fov_mf = _build_fov_cone_mesh(fov_data, size=size)

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        full_head_stl = td_p / "full_head.stl"
        sag_head_stl = td_p / "sag_head.stl"
        sag_mask_stl = td_p / "sag_mask.stl"
        sag_glass_stl = td_p / "sag_glass.stl"
        ax_head_stl = td_p / "ax_head.stl"
        ax_mask_stl = td_p / "ax_mask.stl"
        ax_glass_stl = td_p / "ax_glass.stl"
        fov_stl = td_p / "fov_cones.stl"

        export_binary_stl_from_manifold(head_mf, full_head_stl, keep_largest_island=False)
        export_mannequin_cutaway_stl(full_head_stl, sag_head_stl, axis="x", cut_pos=0.0, keep_side="pos", manifold_override=head_mf)
        export_mannequin_cutaway_stl(refitted_mask_stl, sag_mask_stl, axis="x", cut_pos=0.0, keep_side="pos")
        export_mannequin_cutaway_stl(full_head_stl, sag_glass_stl, axis="x", cut_pos=0.0, keep_side="pos", manifold_override=glasses_mf)

        # Axial slice at Z <= 112 mm (exposes cheeks, nose, glasses arms & supra-auricular hidden strap bridges!)
        export_mannequin_cutaway_stl(full_head_stl, ax_head_stl, axis="z", cut_pos=112.0, keep_side="neg", manifold_override=head_mf)
        export_mannequin_cutaway_stl(refitted_mask_stl, ax_mask_stl, axis="z", cut_pos=112.0, keep_side="neg")
        export_mannequin_cutaway_stl(full_head_stl, ax_glass_stl, axis="z", cut_pos=112.0, keep_side="neg", manifold_override=glasses_mf)
        export_binary_stl_from_manifold(fov_mf, fov_stl, keep_largest_island=False)

        p1 = td_p / "p1.png"
        p2 = td_p / "p2.png"
        p3 = td_p / "p3.png"
        p4 = td_p / "p4.png"
        cfg = {
            "samples": int(samples),
            "tile_w": 780,
            "tile_h": 560,
            "sag_head": str(sag_head_stl),
            "sag_mask": str(sag_mask_stl),
            "sag_glasses": str(sag_glass_stl),
            "ax_head": str(ax_head_stl),
            "ax_mask": str(ax_mask_stl),
            "ax_glasses": str(ax_glass_stl),
            "full_head": str(full_head_stl),
            "full_mask": str(refitted_mask_stl),
            "fov_cones": str(fov_stl),
            "flex_poses": elbow_exported_poses,
            "fit_ring_stl": str(fit_ring_stl),
            "out_p1": str(p1),
            "out_p2": str(p2),
            "out_p3": str(p3),
            "out_p4": str(p4),
        }
        cfg_p = td_p / "cutaway_cfg.json"
        scr_p = td_p / "cutaway_render.py"
        cfg_p.write_text(json.dumps(cfg), encoding="utf-8")
        scr_p.write_text(BLENDER_CUTAWAY_SCRIPT, encoding="utf-8")

        blender_exe = find_blender_exe()
        cmd = [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(scr_p),
            "--",
            str(cfg_p),
        ]
        with acquire_blender_gpu_lock():
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if res.returncode != 0:
            raise RuntimeError(f"Blender cutaway render failed:\n{res.stderr[-1500:]}")

        # Stamp crisp 2D FOV heatmap HUD inset into bottom-right corner of Panel 3
        im3 = Image.open(p3).convert("RGB")
        hud = _render_fov_hud_inset(fov_data, width=250, height=166)
        im3.paste(hud, (im3.width - hud.width - 10, im3.height - hud.height - 10))
        im3.save(p3)

        labels = [
            f"1. SAGITTAL CUTAWAY (NOSE / GLASSES / BREATHING) [{round_id}]",
            "2. AXIAL CHEEK / TEMPLE / EAR + STRAP BRIDGE CUTAWAY",
            f"3. SIGHTLINE FOV CONE OVERLAY (BINO {fov_data['binocular_fov_pct']:.0f}% | DOWN {fov_data['downward_nav_fov_pct']:.0f}%)",
            "4. ARTICULATED FLEXION (0° -> 55° -> 110°) + 5mm FIT-TEST RING",
        ]
        compose_grid_sheet(
            list(zip(labels, [p1, p2, p3, p4])),
            out_sheet_png,
            cols=2,
            tile_size=(780, 560),
            pad=10,
            lbl_h=30,
        )
    return out_sheet_png


# ==============================================================================
# 3. OBJECTIVE COMPOSITE SCORING ENGINE
# ==============================================================================
def compute_objective_subscores(results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute strict, honest quantitative sub-scores in `[0.0, 1.0]` for the 3 automated
    pillars (80 pts total; Gemini adds the remaining 20 pts visual cutaway critique!):
      - `anatomical_zone_and_glasses_clearance_score` (30 pts)
      - `sightline_fov_and_shell_uniformity_score`    (25 pts)
      - `articulated_flexion_and_fit_ring_score`      (25 pts)
    """
    dot = results["dottore_refit_M"]
    dot_L = results["dottore_refit_L"]
    jes = results["jester_audit_M"]
    aby = results["abyss_audit_M"]
    ms_dot = results["dottore_multiscale"]
    elbow = results["articulated_elbow"]
    pauldron = results["articulated_pauldron"]
    rings = results["fit_rings"]

    # ---- Pillar 1: Anatomical Zone & Glasses Clearance (30 pts) ----
    # 1a. Zero mannequin collision across all 4 seated masks (0.30)
    c_zero = sum(
        0.25 for m in (dot, dot_L, jes, aby) if float(m["mannequin_collision_mm3"]) <= 0.01
    )
    # 1b. Multi-zone comfort bands on refitted Dottore M (0.25)
    zone_scores: List[float] = []
    zmap = dot["zones"]
    for zname, lo_ok, hi_ok in (
        ("brow", 4.0, 26.0),
        ("cheekbones", 4.0, 28.0),
        ("nose_bridge", 4.0, 28.0),
        ("nose_tip_breathing", 6.0, 32.0),
        ("temples_ears", 5.0, 34.0),
    ):
        val = zmap[zname].get("min_radial_clearance_mm")
        if val is None:
            val = zmap[zname].get("min_euclid_clearance_mm")
        if val is None:
            zone_scores.append(0.5)
        elif lo_ok <= val <= hi_ok:
            zone_scores.append(1.0)
        elif val < lo_ok:
            zone_scores.append(max(0.0, val / lo_ok))
        else:
            zone_scores.append(max(0.2, 1.0 - (val - hi_ok) / 25.0))
    breath_s = min(1.0, float(dot["breathing_vent_open_pct"]) / 80.0)
    z_comfort = 0.75 * (sum(zone_scores) / len(zone_scores)) + 0.25 * breath_s

    # 1c. Eyeglasses clearance on refitted M & L (0.25)
    g_m = (1.0 if dot["eyeglasses_collision_mm3"] <= 0.01 else 0.0) * min(1.0, max(0.0, dot["eyeglasses_min_clearance_mm"] / 3.0))
    g_l = (1.0 if dot_L["eyeglasses_collision_mm3"] <= 0.01 else 0.0) * min(1.0, max(0.0, dot_L["eyeglasses_min_clearance_mm"] / 3.0))
    glasses_s = 0.5 * (g_m + g_l)

    # 1d. Multi-scale S/M/L/XL coverage & recommendation integrity (0.20)
    ms_sizes = ms_dot["sizes"]
    ms_ok_cnt = sum(1 for sz in ("S", "M", "L", "XL") if sz in ms_sizes and ms_sizes[sz]["mannequin_collision_mm3"] <= 0.01)
    ms_s = ms_ok_cnt / 4.0

    p1 = round(0.30 * c_zero + 0.25 * z_comfort + 0.25 * glasses_s + 0.20 * ms_s, 4)

    # ---- Pillar 2: Sightline FOV & Shell Uniformity (25 pts) ----
    # 2a. Sightline FOV on refitted Dottore M (0.40)
    fov = dot["fov"]
    s_bino = min(1.0, float(fov["binocular_fov_pct"]) / 65.0)
    s_comb = min(1.0, float(fov["combined_fov_pct"]) / 78.0)
    s_down = min(1.0, float(fov["downward_nav_fov_pct"]) / 70.0)
    s_periph = min(1.0, float(fov["peripheral_fov_pct"]) / 55.0)
    fov_s = 0.35 * s_bino + 0.30 * s_comb + 0.20 * s_down + 0.15 * s_periph

    # 2b. Shell uniformity on refitted raw Tripo Dottore (0.40)
    wall_s = float(dot["wall_uniformity"]["uniformity_score"])

    # 2c. Comfort rim + hidden strap bridges + breathing (0.20)
    br = dot.get("strap_bridges", {})
    br_s = 1.0 if (br.get("bridges_added", 0) >= 2 and br.get("genus_lock_pass", False)) else 0.35
    rim_s = 1.0 if dot["refit_params"].get("add_comfort_rim", False) else 0.0
    ergo_feat_s = 0.55 * br_s + 0.45 * rim_s

    p2 = round(0.40 * fov_s + 0.40 * wall_s + 0.20 * ergo_feat_s, 4)

    # ---- Pillar 3: Articulated Flexion & Universal Fit-Test Ring (25 pts) ----
    # 3a. Articulated Elbow Cop + Shoulder Pauldron flexion sweep 0°->110° (0.40)
    def _art_score(a: Dict[str, Any]) -> float:
        if not a["flexion_pass"]:
            return 0.0
        gap_pen = min(0.35, max(0.0, float(a["max_exposed_gap_deg"])) / 30.0)
        return max(0.0, 1.0 - gap_pen)

    art_s = 0.5 * (_art_score(elbow) + _art_score(pauldron))

    # 3b. Fit-Ring geometric quality across all 3 wearable classes (0.35)
    ring_geo_scores = []
    ring_slice_scores = []
    all_rings_floor_ok = True
    for rname, rmeta in rings.items():
        wt_ok = 1.0 if rmeta["watertight"] else 0.0
        dev_ok = max(0.0, 1.0 - float(rmeta["contour_deviation_mm"]) / 2.0)
        ring_geo_scores.append(0.6 * wt_ok + 0.4 * dev_ok)
        bs = rmeta["bambu_slice"]
        if not bs["floor_pass"]:
            all_rings_floor_ok = False
        if not bs["slicer_ok"]:
            ring_slice_scores.append(0.0)
        else:
            # Ideal < 9 min model time & < 8 g PLA
            t_s = 1.0 if bs["model_print_time_min"] <= 9.0 else max(0.0, 1.0 - (bs["model_print_time_min"] - 9.0) / 8.0)
            w_s = 1.0 if bs["filament_g"] <= 8.0 else max(0.0, 1.0 - (bs["filament_g"] - 8.0) / 6.0)
            ring_slice_scores.append(0.55 * t_s + 0.45 * w_s)

    r_geo_s = sum(ring_geo_scores) / max(1, len(ring_geo_scores))
    r_slc_s = sum(ring_slice_scores) / max(1, len(ring_slice_scores))
    p3 = round(0.40 * art_s + 0.35 * r_geo_s + 0.25 * r_slc_s, 4)

    # Hard Floor Gate Verification (excluding pytest which is verified externally!)
    all_wt = (
        bool(dot["topology"]["is_closed_manifold"])
        and bool(dot_L["topology"]["is_closed_manifold"])
        and bool(elbow["all_lames_watertight"])
        and bool(pauldron["all_lames_watertight"])
        and all(bool(rm["watertight"]) for rm in rings.values())
    )
    zero_coll = (
        float(dot["mannequin_collision_mm3"]) <= 0.01
        and float(dot_L["mannequin_collision_mm3"]) <= 0.01
        and float(elbow["max_lame_to_lame_collision_mm3"]) <= 0.01
        and float(elbow["max_lame_to_limb_collision_mm3"]) <= 0.01
        and float(pauldron["max_lame_to_lame_collision_mm3"]) <= 0.01
        and float(pauldron["max_lame_to_limb_collision_mm3"]) <= 0.01
    )

    return {
        "anatomical_zone_and_glasses_clearance_score": p1,
        "sightline_fov_and_shell_uniformity_score": p2,
        "articulated_flexion_and_fit_ring_score": p3,
        "auto_80pt_subtotal": round(30.0 * p1 + 25.0 * p2 + 25.0 * p3, 3),
        "floor_gates": {
            "all_stls_watertight": all_wt,
            "zero_mannequin_and_lame_collision": zero_coll,
            "all_fit_rings_bambu_pass": all_rings_floor_ok,
        },
        "auto_floor_pass": bool(all_wt and zero_coll and all_rings_floor_ok),
    }


# ==============================================================================
# 4. MAIN ROUND BENCHMARK RUNNER
# ==============================================================================
def run_round_benchmark(round_id: str, samples: int = 30) -> Dict[str, Any]:
    t0 = time.time()
    round_dir = STAGING_DIR / f"round_{round_id}"
    round_dir.mkdir(parents=True, exist_ok=True)
    cache_dot = STAGING_DIR / "cache" / "dottore_raw_decimated.stl"

    cb.heartbeat(STAGING_DIR, f"{round_id}_refit", "Refitting raw Tripo Dottore (M & L) + auditing Jester & Abyss Mage")

    # 1. Refit Raw Tripo Dottore for M and L head sizes (glasses-compatible!)
    dot_m_stl = round_dir / f"Dottore_Refit_M_{round_id}.stl"
    dot_l_stl = round_dir / f"Dottore_Refit_L_{round_id}.stl"
    dot_m = refit_raw_mask_ergonomic(
        BENCHMARK_DOTTORE_RAW,
        dot_m_stl,
        target_size="M",
        target_wall_mm=3.4,
        eyeglasses_compatible=True,
        add_comfort_rim=True,
        add_strap_bridges=True,
        cache_decimated_path=cache_dot,
    )
    dot_l = refit_raw_mask_ergonomic(
        BENCHMARK_DOTTORE_RAW,
        dot_l_stl,
        target_size="L",
        target_wall_mm=3.4,
        eyeglasses_compatible=True,
        add_comfort_rim=True,
        add_strap_bridges=True,
        cache_decimated_path=cache_dot,
    )

    # Compute full FOV map on Dottore M for cutaway HUD
    fov_dot_m = compute_sightline_fov(dot_m["seated_mesh"], size="M")

    # 2. Multi-scale S/M/L/XL audit on Refitted Dottore + real finished Jester & Abyss Mage masks
    dot_ms = audit_mask_multiscale(dot_m_stl, sizes=("S", "M", "L", "XL"), auto_seat=True)
    jes_m = audit_mask_fit(BENCHMARK_JESTER_MASK, size="M", auto_seat=True, include_fov=True, include_wall_audit=True)
    aby_m = audit_mask_fit(BENCHMARK_ABYSS_MASK, size="M", auto_seat=True, include_fov=True, include_wall_audit=True)

    # 3. Articulated Multi-Lame Elbow Cop & Shoulder Pauldron Flexion Sweep (0° -> 110°)
    cb.heartbeat(STAGING_DIR, f"{round_id}_articulated", "Auditing articulated elbow cop & shoulder pauldron 0-110 deg")
    elbow_asm = build_articulated_elbow_cop()
    pauldron_asm = build_articulated_pauldron()
    elbow_res = audit_articulated_flexion(elbow_asm, out_dir=round_dir / "articulated_elbow")
    pauldron_res = audit_articulated_flexion(pauldron_asm, out_dir=round_dir / "articulated_pauldron")

    # 4. Universal 5.0 mm Fit-Test Rings across 3 wearable classes + real Bambu Studio CLI slice!
    cb.heartbeat(STAGING_DIR, f"{round_id}_fit_rings", "Extracting & slicing 5mm Fit-Test Rings in real Bambu Studio CLI")
    rings_dir = round_dir / "fit_rings"
    ring_specs = [
        ("dottore_refit_M", dot_m_stl, "mask_cheek_temple", "M"),
        ("jester_mask_M", BENCHMARK_JESTER_MASK, "mask_cheek_temple", "M"),
        ("forearm_bracer_L", FOREARM_MANNEQUIN, "bracer_forearm", "L"),
    ]
    rings_out: Dict[str, Any] = {}
    for rname, src_p, rmode, rtag in ring_specs:
        r_stl = rings_dir / f"FitRing_{rname}_5mm.stl"
        r_3mf = rings_dir / f"FitRing_{rname}_5mm.3mf"
        rmeta = extract_fit_ring_from_stl(src_p, r_stl, mode=rmode, size_tag=rtag)
        rmeta["bambu_slice"] = slice_and_audit_fit_ring(r_stl, out_3mf=r_3mf)
        rings_out[rname] = rmeta

    # 5. Render compact 1600x1200 2x2 Blender OPTIX Cutaway Visual Critic Sheet!
    cb.heartbeat(STAGING_DIR, f"{round_id}_render", "Rendering 1600px 2x2 Blender OPTIX cutaway critic sheet")
    sheet_png = round_dir / f"cutaway_critic_{round_id}.png"
    render_cutaway_critic_sheet(
        refitted_mask_stl=dot_m_stl,
        fov_data=fov_dot_m,
        elbow_exported_poses=elbow_res["exported_poses"],
        fit_ring_stl=Path(rings_out["dottore_refit_M"]["ring_stl"]),
        out_sheet_png=sheet_png,
        round_id=round_id,
        size="M",
        samples=samples,
    )

    def _strip_mesh(d: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in d.items() if k != "seated_mesh"}

    payload = {
        "round_id": round_id,
        "elapsed_s": round(time.time() - t0, 1),
        "cutaway_sheet_png": str(sheet_png),
        "dottore_refit_M": _strip_mesh(dot_m),
        "dottore_refit_L": _strip_mesh(dot_l),
        "dottore_multiscale": dot_ms,
        "jester_audit_M": _strip_mesh(jes_m),
        "abyss_audit_M": _strip_mesh(aby_m),
        "articulated_elbow": elbow_res,
        "articulated_pauldron": pauldron_res,
        "fit_rings": rings_out,
    }
    payload["scoring"] = compute_objective_subscores(payload)

    out_json = round_dir / f"benchmark_{round_id}.json"
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    cb.heartbeat(STAGING_DIR, f"{round_id}_done", f"Benchmark {round_id} complete: auto80={payload['scoring']['auto_80pt_subtotal']}")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Wearable Ergo v2 Benchmark + 2x2 Blender Cutaway Sheet")
    ap.add_argument("round_id", help="Round tag e.g. R0, R1, R2")
    ap.add_argument("--samples", type=int, default=30)
    args = ap.parse_args()
    res = run_round_benchmark(args.round_id, samples=args.samples)
    sc = res["scoring"]
    print(json.dumps({
        "round_id": res["round_id"],
        "elapsed_s": res["elapsed_s"],
        "cutaway_sheet_png": res["cutaway_sheet_png"],
        "scoring": sc,
        "dottore_M_fov": res["dottore_refit_M"]["fov"],
        "dottore_M_wall": res["dottore_refit_M"]["wall_uniformity"],
        "dottore_M_glasses": {
            "clash_mm3": res["dottore_refit_M"]["eyeglasses_collision_mm3"],
            "min_clr_mm": res["dottore_refit_M"]["eyeglasses_min_clearance_mm"],
        },
        "dottore_M_bridges": res["dottore_refit_M"]["strap_bridges"],
        "jester_M_fov": res["jester_audit_M"]["fov"],
        "abyss_M_fov": res["abyss_audit_M"]["fov"],
        "elbow_flex": {
            "pass": res["articulated_elbow"]["flexion_pass"],
            "l2l": res["articulated_elbow"]["max_lame_to_lame_collision_mm3"],
            "l2b": res["articulated_elbow"]["max_lame_to_limb_collision_mm3"],
            "gap_deg": res["articulated_elbow"]["max_exposed_gap_deg"],
        },
        "pauldron_flex": {
            "pass": res["articulated_pauldron"]["flexion_pass"],
            "l2l": res["articulated_pauldron"]["max_lame_to_lame_collision_mm3"],
            "l2b": res["articulated_pauldron"]["max_lame_to_limb_collision_mm3"],
            "gap_deg": res["articulated_pauldron"]["max_exposed_gap_deg"],
        },
        "fit_rings": {
            k: {
                "wt": v["watertight"],
                "dev_mm": v["contour_deviation_mm"],
                "time_min": v["bambu_slice"]["model_print_time_min"],
                "grams": v["bambu_slice"]["filament_g"],
                "warnings": v["bambu_slice"]["warnings"],
                "floor_pass": v["bambu_slice"]["floor_pass"],
            }
            for k, v in res["fit_rings"].items()
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
