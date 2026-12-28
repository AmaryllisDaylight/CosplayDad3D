#!/usr/bin/env python3
"""
AutoLab Visual, CV Silhouette Diff, Head-Mannequin & Engineering Cutaway Auditor
================================================================================
Runs for any round (`R01`, `R02`, `R03`, ...):
  1. Zero-Quota Computer Vision Truth Engine (`compare_stl_to_concept`):
     - Front orthographic Silhouette IoU vs `concept_01_ortho_front.jpg`
     - Left-Side orthographic Silhouette IoU vs `concept_02_ortho_side.jpg`
  2. Serialized Headless Blender 5.2 Cycles OPTIX Renders (`acquire_blender_gpu_lock()`):
     - Sheet 1 (`audit_clay_painted_<ROUND>.jpg`):
         [Honest Clay Front] | [Honest Clay Left Side] | [Honest Clay 3/4] | [Painted White + Red-Orange 3/4]
     - Sheet 2 (`audit_mannequin_fit_<ROUND>.jpg`):
         6-angle Adult Head Mannequin fit sheet (Front, 3/4, Left Side, Back-3/4, Top-Down, Crown/Ear Clearance)
     - Sheet 3 (`audit_versions_cutaway_<ROUND>.jpg`):
         [Hollow 3D Cross-Section Cutaway] | [Socket D-Key & Pin Cutaway] |
         [Edition B1: 2mm EVA Sandwich Core] | [Edition B2: EVA Underside Cradle + 1:1 Stencil]

Usage:
    python labs/active/popoi_hair_feathers/audit_popoi_feathers.py R01
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict

import cosplaydad  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, fit_tile, load_font
from cosplaydad.config import find_blender_exe, find_drive_root, find_mannequins_dir
from cosplaydad.labs.autolab import compare_stl_to_concept, route_next_bottleneck

DRIVE_ROOT = find_drive_root()
LAB_OUT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Popoi_Hair_Feathers"
CONCEPT_FRONT = LAB_OUT_DIR / "concepts" / "concept_01_ortho_front.jpg"
CONCEPT_SIDE = LAB_OUT_DIR / "concepts" / "concept_02_ortho_side.jpg"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"


BLENDER_SCRIPT = r'''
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

world = bpy.data.worlds.new("AuditWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.075, 0.084, 0.102, 1.0)
bg.inputs[1].default_value = 0.85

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

MAT_CLAY = make_mat("HonestClay", (0.64, 0.65, 0.67, 1.0), rough=0.54)
MAT_WHITE = make_mat("MatteWhite", (0.94, 0.93, 0.90, 1.0), rough=0.44)
MAT_RED = make_mat("RedOrange", (0.85, 0.14, 0.035, 1.0), rough=0.38)
MAT_PINK = make_mat("PopoiPink", (0.91, 0.24, 0.30, 1.0), rough=0.40)
MAT_YELLOW = make_mat("PopoiYellow", (0.95, 0.72, 0.12, 1.0), rough=0.40)
MAT_BLUE = make_mat("PopoiBlue", (0.12, 0.58, 0.85, 1.0), rough=0.40)
MAT_BLACK = make_mat("HiddenBlack", (0.085, 0.090, 0.105, 1.0), rough=0.42)
MAT_CORE = make_mat("CoreOrange", (0.92, 0.38, 0.09, 1.0), rough=0.40)
MAT_CRADLE = make_mat("CradleTeal", (0.14, 0.62, 0.70, 1.0), rough=0.40)
MAT_STENCIL = make_mat("StencilGold", (0.82, 0.65, 0.26, 1.0), rough=0.36, metal=0.18)
MAT_CUT_IN = make_mat("CutInner", (0.22, 0.62, 0.85, 1.0), rough=0.48)
MAT_HEAD = make_mat("HeadMannequin", (0.42, 0.39, 0.36, 1.0), rough=0.62)

# 3-point neutral studio lights
def add_light(name, loc, target, energy, size, color=(1.0, 0.99, 0.97)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return lo

def clear_meshes():
    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

def import_stl(path, mat, smooth=True):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def paint_popoi_feather(obj, smeta, is_right=False):
    """Assign MatteWhite & Popoi V-Chevrons (2-stripe RedOrange OR 3-band Remake Pink/Yellow/Blue!)."""
    obj.data.materials.clear()
    obj.data.materials.append(MAT_WHITE)   # 0
    obj.data.materials.append(MAT_RED)     # 1
    obj.data.materials.append(MAT_PINK)    # 2
    obj.data.materials.append(MAT_YELLOW)  # 3
    obj.data.materials.append(MAT_BLUE)    # 4
    Ps = [Vector(p) for p in smeta["P"]]
    Bs = [Vector(b) for b in smeta["B"]]
    Ws = smeta["W"]
    Us = smeta["u"]
    c1, c2, du, slope = smeta["c1"], smeta["c2"], smeta["du"], smeta["slope"]
    borders = smeta.get("borders") or []
    n_s = len(Ps)
    for poly in obj.data.polygons:
        c = poly.center
        if is_right:
            c = Vector((-c.x, c.y, c.z))
        # Find nearest spine sample + linear sub-segment interpolation for smooth exact u & |v|!
        best_i = 0
        best_d2 = 1e18
        for idx in range(n_s):
            d2 = (c - Ps[idx]).length_squared
            if d2 < best_d2:
                best_d2 = d2
                best_i = idx
        i0 = max(0, best_i - 1)
        i1 = min(n_s - 1, best_i + 1)
        seg = Ps[i1] - Ps[i0]
        seg_l2 = max(1e-9, seg.length_squared)
        t_seg = max(0.0, min(1.0, (c - Ps[i0]).dot(seg) / seg_l2))
        u = Us[i0] + t_seg * (Us[i1] - Us[i0])
        p_u = Ps[i0] + t_seg * seg
        b_u = (Bs[i0] * (1.0 - t_seg) + Bs[i1] * t_seg).normalized()
        w_u = Ws[i0] * (1.0 - t_seg) + Ws[i1] * t_seg
        av = min(1.0, abs((c - p_u).dot(b_u)) / max(1.0, 0.5 * w_u))
        u_shift = slope * av
        if len(borders) == 4:
            u_rel = u - u_shift
            if borders[0] <= u_rel < borders[1]:
                poly.material_index = 2  # Coral-Pink
            elif borders[1] <= u_rel < borders[2]:
                poly.material_index = 3  # Golden Yellow
            elif borders[2] <= u_rel < borders[3]:
                poly.material_index = 4  # Sky Blue
            else:
                poly.material_index = 0  # Matte White
        else:
            in1 = abs(u - (c1 + u_shift)) <= 0.5 * du
            in2 = abs(u - (c2 + u_shift)) <= 0.5 * du
            poly.material_index = 1 if (in1 or in2) else 0

cam_data = bpy.data.cameras.new("Cam")
cam_data.clip_start = 1.0
cam_data.clip_end = 10000.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def setup_lights(center, radius):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    cx, cy, cz = center
    r = max(120.0, radius)
    scale2 = (r / 180.0) ** 2
    # Crisp bright 3-point studio lighting so honest matte clay relief & V-grooves read cleanly!
    add_light("Key", (cx - 1.9*r, cy - 2.3*r, cz + 2.1*r), center, energy=680000.0 * scale2, size=1.4*r)
    add_light("Fill", (cx + 2.3*r, cy - 1.9*r, cz + 0.8*r), center, energy=280000.0 * scale2, size=1.9*r, color=(0.94, 0.97, 1.0))
    add_light("Rim", (cx + 0.5*r, cy + 2.6*r, cz + 1.8*r), center, energy=360000.0 * scale2, size=1.2*r, color=(1.0, 0.97, 0.92))

def get_objs_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            mins.x = min(mins.x, w.x); mins.y = min(mins.y, w.y); mins.z = min(mins.z, w.z)
            maxs.x = max(maxs.x, w.x); maxs.y = max(maxs.y, w.y); maxs.z = max(maxs.z, w.z)
    center = 0.5 * (mins + maxs)
    ext = maxs - mins
    return center, ext

def render_shot(objs, az_deg, el_deg, out_path, ortho=False, zoom=1.22, res=(640, 640), target_override=None):
    scene.render.resolution_x, scene.render.resolution_y = res
    center, ext = get_objs_bbox(objs)
    if target_override is not None:
        center = Vector(target_override)
    radius = 0.5 * ext.length
    setup_lights(center, radius)

    az = math.radians(az_deg)
    el = math.radians(el_deg)
    # Convention: az=0 looks from -Y (Front, facing nose!) toward +Y; az=+90 looks from +X (Left Side!)
    dx = math.sin(az) * math.cos(el)
    dy = -math.cos(az) * math.cos(el)
    dz = math.sin(el)
    dist = max(420.0, radius * 4.2)
    cam_obj.location = center + Vector((dx, dy, dz)) * dist
    cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()

    if ortho:
        cam_data.type = "ORTHO"
        # Compute projected width/height of bbox in camera plane for exact tight framing
        cam_mat = cam_obj.matrix_world.inverted()
        xs, ys = [], []
        for o in objs:
            for v in o.bound_box:
                p = cam_mat @ (o.matrix_world @ Vector(v))
                xs.append(p.x); ys.append(p.y)
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        cam_data.ortho_scale = max(span_x, span_y) * zoom
    else:
        cam_data.type = "PERSP"
        cam_data.lens = 75.0
        # Pull back so full bounding sphere fits cleanly
        cam_obj.location = center + Vector((dx, dy, dz)) * (radius * 2.95 * zoom)

    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

paths = cfg["paths"]
out_dir = Path(cfg["tmp_dir"])
smeta = cfg["stripe_meta"]

# --- BATCH 1: Honest Monochrome Matte Clay (Front, Left Side, 3/4) + Painted Material Preview ---
clear_meshes()
o_hb = import_stl(paths["headband"], MAT_CLAY)
o_fl = import_stl(paths["hollow_L"], MAT_CLAY)
o_fr = import_stl(paths["hollow_R"], MAT_CLAY)
render_shot([o_hb, o_fl, o_fr], 0.0, 0.0, out_dir / "clay_front.png", ortho=True, zoom=1.16)
render_shot([o_hb, o_fl, o_fr], -90.0, 0.0, out_dir / "clay_side.png", ortho=True, zoom=1.18)
render_shot([o_hb, o_fl, o_fr], -34.0, 14.0, out_dir / "clay_34.png", ortho=False, zoom=1.16)

# Switch to Painted Preview (Matte Black Hidden Headband + Matte White & Red-Orange Chevrons!)
o_hb.data.materials[0] = MAT_BLACK
paint_popoi_feather(o_fl, smeta, is_right=False)
paint_popoi_feather(o_fr, smeta, is_right=True)
render_shot([o_hb, o_fl, o_fr], -34.0, 14.0, out_dir / "painted_34.png", ortho=False, zoom=1.16)
render_shot([o_hb, o_fl, o_fr], -90.0, 4.0, out_dir / "painted_side.png", ortho=False, zoom=1.18)

# --- BATCH 2: 6-Angle Adult Head Mannequin Fit Verification ---
clear_meshes()
o_head = import_stl(paths["mannequin"], MAT_HEAD)
o_hb = import_stl(paths["headband"], MAT_BLACK)
o_fl = import_stl(paths["hollow_L"], MAT_WHITE)
o_fr = import_stl(paths["hollow_R"], MAT_WHITE)
paint_popoi_feather(o_fl, smeta, is_right=False)
paint_popoi_feather(o_fr, smeta, is_right=True)
all_m = [o_head, o_hb, o_fl, o_fr]
render_shot(all_m, 0.0, 6.0, out_dir / "fit_front.png", ortho=False, zoom=1.12)
render_shot(all_m, -36.0, 12.0, out_dir / "fit_34.png", ortho=False, zoom=1.12)
render_shot(all_m, -90.0, 6.0, out_dir / "fit_side.png", ortho=False, zoom=1.12)
render_shot(all_m, -142.0, 14.0, out_dir / "fit_back34.png", ortho=False, zoom=1.12)
render_shot(all_m, 0.0, 82.0, out_dir / "fit_top.png", ortho=False, zoom=1.12)
# Macro close-up of headband crown socket + ear clearance
render_shot([o_head, o_hb, o_fl], -58.0, 20.0, out_dir / "fit_crown_macro.png", ortho=False, zoom=0.68, target_override=(38.0, 86.0, 195.0))

# --- BATCH 3: Engineering Cutaways + EVA Foam Armature Editions Comparison ---
# 3a. Hollow 3D Wall Cutaway — look directly INTO the sliced cross-section along +T_mid!
clear_meshes()
o_cut_h = import_stl(paths["cut_hollow"], MAT_CLAY, smooth=False)
p_cut = Vector(smeta["cut_mid_P"])
t_cut = Vector(smeta["cut_mid_T"]).normalized()
n_cut = Vector(smeta["cut_mid_N"]).normalized()
# Place camera looking right down into the hollow cross-section at ~22 deg oblique!
cam_data.type = "PERSP"
cam_data.lens = 75.0
scene.render.resolution_x, scene.render.resolution_y = (640, 640)
setup_lights(p_cut, 90.0)
cam_obj.location = p_cut + (t_cut * 105.0 + n_cut * 32.0 + Vector((14.0, -10.0, 16.0)))
cam_obj.rotation_euler = (p_cut - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = str(out_dir / "eng_hollow_cut.png")
bpy.ops.render.render(write_still=True)

# 3b. Socket D-Key & Filament Pin Clearance Cutaway
clear_meshes()
o_sh = import_stl(paths["cut_sock_hb"], MAT_BLACK, smooth=False)
o_sf = import_stl(paths["cut_sock_f"], MAT_CORE, smooth=False)
ce = smeta["collar_exit"]
render_shot([o_sh, o_sf], 8.0, 8.0, out_dir / "eng_socket_cut.png", ortho=False, zoom=0.45, target_override=(ce[0], ce[1], ce[2] - 4.0))

# 3c. Edition B1: 2mm EVA Foam Sandwich Core mounted on Hidden Headband
clear_meshes()
o_hb = import_stl(paths["headband"], MAT_BLACK)
o_cl = import_stl(paths["core_L"], MAT_CORE)
o_cr = import_stl(paths["core_R"], MAT_CORE)
render_shot([o_hb, o_cl, o_cr], -38.0, 16.0, out_dir / "eng_eva_core.png", ortho=False, zoom=1.18)

# 3d. Edition B2: Underside/Back Blending Cradle
clear_meshes()
o_hb = import_stl(paths["headband"], MAT_BLACK)
o_rl = import_stl(paths["cradle_L"], MAT_CRADLE)
o_rr = import_stl(paths["cradle_R"], MAT_CRADLE)
render_shot([o_hb, o_rl, o_rr], -134.0, 16.0, out_dir / "eng_eva_cradle.png", ortho=False, zoom=1.18)

# 3e. 1:1 EVA Foam Stencil (full uncropped view showing chevron tracing slots & COSPLAY / DAD 3D shield!)
clear_meshes()
o_st = import_stl(paths["print_stencil"], MAT_STENCIL, smooth=False)
render_shot([o_st], 0.0, 84.0, out_dir / "eng_stencil.png", ortho=True, zoom=1.14)

# 3f. Straight-On Single-Feather Symmetry Verification (print-oriented local frame: Front Face + Side Arch!)
clear_meshes()
o_sym = import_stl(paths["print_hollow_L"], MAT_CLAY, smooth=True)
render_shot([o_sym], 0.0, 12.0, out_dir / "sym_front_face.png", ortho=True, zoom=1.16)
render_shot([o_sym], -90.0, 0.0, out_dir / "sym_side_arch.png", ortho=True, zoom=1.16)
clear_meshes()
o_sym_core = import_stl(paths["print_core_L"], MAT_CORE, smooth=True)
render_shot([o_sym_core], 0.0, 12.0, out_dir / "sym_core_front.png", ortho=True, zoom=1.16)
render_shot([o_sym_core], -90.0, 0.0, out_dir / "sym_core_side.png", ortho=True, zoom=1.16)
'''


def _compose_labeled_grid(tiles: list[tuple[Path, str]], cols: int, out_path: Path, title: str, tile_w: int = 560, tile_h: int = 560) -> None:
    rows = (len(tiles) + cols - 1) // cols
    hdr_h = 46
    cap_h = 30
    pad = 10
    total_w = cols * tile_w + (cols + 1) * pad
    total_h = hdr_h + rows * (tile_h + cap_h + pad) + pad
    sheet = Image.new("RGB", (total_w, total_h), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    f_hdr = load_font(20)
    f_cap = load_font(15)
    draw.text((16, 12), title, fill=(246, 222, 150), font=f_hdr)

    for idx, (img_p, label) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = hdr_h + r * (tile_h + cap_h + pad)
        im = Image.open(img_p).convert("RGB")
        t = fit_tile(im, tile_w, tile_h, bg=(18, 21, 28))
        sheet.paste(t, (x, y))
        draw.rectangle([x, y + tile_h, x + tile_w, y + tile_h + cap_h], fill=(24, 29, 40))
        draw.text((x + 10, y + tile_h + 7), label, fill=(224, 232, 244), font=f_cap)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=93)


def audit_round(round_id: str) -> Dict[str, object]:
    rid = round_id.upper()
    rdir = LAB_OUT_DIR / "rounds" / rid
    report_path = rdir / f"build_report_{rid}.json"
    if not report_path.is_file():
        raise FileNotFoundError(f"Missing build report {report_path}. Run build_popoi_feathers.py {rid} first!")
    build_rep = json.loads(report_path.read_text(encoding="utf-8"))
    cfg = build_rep["config"]

    asm_stl = rdir / "90_Assembly_Hollow3D_Worn_mm.stl"

    # 1. Zero-Quota CV Silhouette Diff (Front Y-view AND Left-Side X-view!)
    cv_front = compare_stl_to_concept(
        asm_stl,
        CONCEPT_FRONT,
        out_diff_img=rdir / f"cv_diff_front_{rid}.png",
        view_axis="Y",
        allow_mirror_x=False,
    )
    cv_side = compare_stl_to_concept(
        asm_stl,
        CONCEPT_SIDE,
        out_diff_img=rdir / f"cv_diff_side_{rid}.png",
        view_axis="X",
        allow_mirror_x=True,
    )
    route_front = route_next_bottleneck(cv_front)
    route_side = route_next_bottleneck(cv_side)

    # Load exact spine & chevron meta exported by build_popoi_feathers.py!
    smeta_path = rdir / f"stripe_meta_{rid}.json"
    if smeta_path.is_file():
        stripe_meta = json.loads(smeta_path.read_text(encoding="utf-8"))
    else:
        # Backwards-compat fallback for R01 if re-audited
        import trimesh
        f_l_mesh = trimesh.load_mesh(str(rdir / "02A_Feather_Hollow3D_Left_Worn_mm.stl"), force="mesh", process=False)
        v_l = np.asarray(f_l_mesh.vertices)
        p0 = v_l[np.argmin(v_l[:, 2])]
        p1 = v_l[np.argmax(v_l[:, 1] + 0.6 * v_l[:, 0])]
        us = np.linspace(0.0, 1.0, 16)
        stripe_meta = {
            "u": us.tolist(),
            "P": [(p0 + u * (p1 - p0)).tolist() for u in us],
            "B": [[1.0, 0.0, 0.0]] * len(us),
            "W": [32.0] * len(us),
            "c1": cfg["chevron1_u_apex"],
            "c2": cfg["chevron2_u_apex"],
            "du": cfg["chevron_band_du"],
            "slope": cfg["chevron_slope_v"],
            "cut_mid_P": (0.5 * (p0 + p1)).tolist(),
            "cut_mid_T": ((p1 - p0) / np.linalg.norm(p1 - p0)).tolist(),
            "cut_mid_N": [0.0, -1.0, 0.0],
            "collar_exit": p0.tolist(),
        }

    # 2. Headless Blender Cycles OPTIX Renders (serialized via GPU lock!)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        b_cfg = {
            "samples": 32,
            "tmp_dir": str(tmp_p),
            "stripe_meta": stripe_meta,
            "paths": {
                "mannequin": str(MANNEQUIN_PATH),
                "headband": str(rdir / "01_Popoi_Hidden_Headband_Worn_mm.stl"),
                "hollow_L": str(rdir / "02A_Feather_Hollow3D_Left_Worn_mm.stl"),
                "hollow_R": str(rdir / "02B_Feather_Hollow3D_Right_Worn_mm.stl"),
                "core_L": str(rdir / "03A_EVA_Sandwich_Core_Left_Worn_mm.stl"),
                "core_R": str(rdir / "03B_EVA_Sandwich_Core_Right_Worn_mm.stl"),
                "cradle_L": str(rdir / "04A_EVA_Underside_Cradle_Left_Worn_mm.stl"),
                "cradle_R": str(rdir / "04B_EVA_Underside_Cradle_Right_Worn_mm.stl"),
                "cut_hollow": str(rdir / "95_Cutaway_HollowWall_mm.stl"),
                "cut_sock_hb": str(rdir / "96A_Cutaway_Socket_Headband_mm.stl"),
                "cut_sock_f": str(rdir / "96B_Cutaway_Socket_Feather_mm.stl"),
                "print_stencil": str(rdir / "print_oriented" / "05_EVA_Foam_Cutting_Template_mm.stl"),
                "print_hollow_L": str(rdir / "print_oriented" / "02A_Feather_Hollow3D_Left_mm.stl"),
                "print_core_L": str(rdir / "print_oriented" / "03A_EVA_Sandwich_Core_Left_mm.stl"),
            },
        }
        cfg_file = tmp_p / "bcfg.json"
        script_file = tmp_p / "render_audit.py"
        cfg_file.write_text(json.dumps(b_cfg), encoding="utf-8")
        script_file.write_text(BLENDER_SCRIPT, encoding="utf-8")

        blender_exe = find_blender_exe()
        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender_exe), "--background", "--factory-startup", "--python", str(script_file), "--", str(cfg_file)],
                check=True,
            )

        # Compose 3 Clean Audit Sheets!
        sheet_clay = rdir / f"audit_clay_painted_{rid}.jpg"
        _compose_labeled_grid(
            [
                (tmp_p / "clay_front.png", "1. Honest Matte Clay — Front 0 deg"),
                (tmp_p / "clay_side.png", "2. Honest Matte Clay — Left Side 0 deg"),
                (tmp_p / "clay_34.png", "3. Honest Matte Clay — 3/4 Sculpt View"),
                (tmp_p / "painted_34.png", "4. Matte White + 3 Rainbow Chevrons (3/4)" if cfg.get("iconic_remake_plume") else "4. Matte White + 2 Red-Orange Chevrons (3/4)"),
            ],
            cols=4,
            out_path=sheet_clay,
            title=f"Popoi Hair Feathers {rid} — Honest Clay & Painted Preview (Front IoU={cv_front['silhouette_iou']:.1f}%, Side IoU={cv_side['silhouette_iou']:.1f}%)",
            tile_w=460,
            tile_h=460,
        )

        # Also save a clean unlabeled 3-panel clay strip for Blind Shuffled A/B Judging!
        blind_strip = rdir / f"blind_audit_strip_{rid}.jpg"
        _compose_labeled_grid(
            [
                (tmp_p / "clay_front.png", "Front Ortho (Matte Clay)"),
                (tmp_p / "clay_side.png", "Side Profile (Matte Clay)"),
                (tmp_p / "painted_34.png", "3/4 View (Painted Reference)"),
            ],
            cols=3,
            out_path=blind_strip,
            title="Unlabeled Multi-View Sculpt Audit",
            tile_w=480,
            tile_h=480,
        )

        sheet_fit = rdir / f"audit_mannequin_fit_{rid}.jpg"
        _compose_labeled_grid(
            [
                (tmp_p / "fit_front.png", "1. Seated Front (Adult Head Mannequin)"),
                (tmp_p / "fit_34.png", "2. Seated 3/4 (Under-Wig Proportions)"),
                (tmp_p / "fit_side.png", "3. Seated Side (Swept-Back Profile)"),
                (tmp_p / "fit_back34.png", "4. Seated Back 3/4 (Occiput Sweep)"),
                (tmp_p / "fit_top.png", "5. Top-Down Symmetry & Crown Spacing"),
                (tmp_p / "fit_crown_macro.png", "6. Macro Crown Socket & Behind-Ear Fit"),
            ],
            cols=3,
            out_path=sheet_fit,
            title=f"Popoi Hair Feathers {rid} — 6-Angle Adult Head Mannequin Fit (Clash={build_rep['wearable_fit_qa']['assembly_mannequin']['clash_volume_mm3']:.4f} mm^3)",
            tile_w=500,
            tile_h=500,
        )

        sheet_eng = rdir / f"audit_engineering_editions_{rid}.jpg"
        _compose_labeled_grid(
            [
                (tmp_p / "eng_hollow_cut.png", f"A. Hollow 3D Cutaway ({build_rep['edition_a_hollow_3d']['hollow_mass_g']}g, {cfg['hollow_wall_mm']}mm wall)"),
                (tmp_p / "eng_socket_cut.png", f"Shared Socket Cutaway (0.20mm D-Key + Pin Bore)"),
                (tmp_p / "eng_eva_core.png", f"B1. 2mm EVA Sandwich Core ({build_rep['edition_b1_eva_sandwich_core']['core_mass_g']}g, {build_rep['edition_b1_eva_sandwich_core']['through_bond_windows']} glue windows)"),
                (tmp_p / "eng_eva_cradle.png", f"B2. EVA Underside Cradle ({build_rep['edition_b2_eva_underside_cradle']['cradle_mass_g']}g, Rear View)"),
                (tmp_p / "eng_stencil.png", f"1:1 EVA Tracing & Stripe Stencil ({build_rep['eva_stencil']['stencil_mass_g']}g)"),
                (tmp_p / "painted_side.png", f"Side Sweep Verification ({build_rep['edition_a_hollow_3d']['arc_length_mm']} mm Arc)"),
            ],
            cols=3,
            out_path=sheet_eng,
            title=f"Popoi Hair Feathers {rid} — Hollow Cutaway, Socket QA & Both EVA Armature Editions",
            tile_w=500,
            tile_h=500,
        )

        sheet_sym = rdir / f"audit_symmetry_check_{rid}.jpg"
        _compose_labeled_grid(
            [
                (tmp_p / "sym_front_face.png", "1. Single Hollow Plume — Straight-On Front"),
                (tmp_p / "sym_side_arch.png", "2. Single Hollow Plume — Side Arch Profile"),
                (tmp_p / "sym_core_front.png", "3. 2mm EVA Sandwich Core — Straight-On Front"),
                (tmp_p / "sym_core_side.png", "4. 2mm EVA Sandwich Core — Side Arch + Wide C2 Root"),
            ],
            cols=4,
            out_path=sheet_sym,
            title=f"Popoi Hair Feathers {rid} — Single-Plume Front & Side Profile Verification ({cfg['max_width_mm']:.0f} mm Belly, {cfg['target_arc_len_mm']:.0f} mm Arc)",
            tile_w=460,
            tile_h=460,
        )

    audit_summary = {
        "round_id": rid,
        "cv_front": {k: cv_front[k] for k in ("silhouette_iou", "outer_envelope_iou", "width_profile_mae", "chamfer_dist_pct") if k in cv_front},
        "cv_side": {k: cv_side[k] for k in ("silhouette_iou", "outer_envelope_iou", "width_profile_mae", "chamfer_dist_pct") if k in cv_side},
        "route_front": route_front,
        "route_side": route_side,
        "sheets": {
            "clay_painted": str(sheet_clay),
            "blind_strip": str(blind_strip),
            "mannequin_fit": str(sheet_fit),
            "engineering_editions": str(sheet_eng),
            "cv_diff_front": str(rdir / f"cv_diff_front_{rid}.png"),
            "cv_diff_side": str(rdir / f"cv_diff_side_{rid}.png"),
        },
    }
    (rdir / f"audit_report_{rid}.json").write_text(json.dumps(audit_summary, indent=2), encoding="utf-8")
    print(f"  CV Front Sil-IoU: {cv_front['silhouette_iou']:.2f}% (Outer={cv_front['outer_envelope_iou']:.2f}%, W-MAE={cv_front['width_profile_mae']:.4f})")
    print(f"  CV Side  Sil-IoU: {cv_side['silhouette_iou']:.2f}% (Outer={cv_side['outer_envelope_iou']:.2f}%, W-MAE={cv_side['width_profile_mae']:.4f})")
    print(f"  Front Router: {route_front['stage_name']} -> {route_front['directive']}")
    print(f"  Side  Router: {route_side['stage_name']} -> {route_side['directive']}")
    return audit_summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("round_id", nargs="?", default="R01")
    args = parser.parse_args()
    audit_round(args.round_id)
