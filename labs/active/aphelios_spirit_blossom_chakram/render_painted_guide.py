#!/usr/bin/env python3
"""
Photorealistic Painted Studio Render & Paint Booth Guide:
MW_306 — Aphelios Spirit Blossom Chakram (Crescendum)
=====================================================
Colors our EXACT Champion 3D mesh (`MW_306_Aphelios_Chakram_CHAMPION.stl`) and its
matching Display Stand using the verified official Riot Games / Roy Zhang ArtStation
& League of Legends in-game `modelviewer.lol` Spirit Blossom Crescendum palette:

  1. Center Ring Bezel       : Brushed Antique Brass / Satin Gold (#A88E50 / #C2A865),
                               darker aged bronze inner rim lip (#4E4020)
  2. Diagonal Wrapped Grip   : Matte Dark Espresso Leather (#362F24) + deep seam wash (#1C1711)
  3. Collar Cuffs & Dorsal   : Vibrant Spirit Blossom Magenta / Sakura Pink (#DF3F96 -> #F88BC6
     Wing Petals               edge highlights + #9B1C61 recessed crease wash)
  4. Recessed Crescent Bays  : Airbrushed Icy Sky-Blue / Periwinkle (#6BB5DE -> #4686B5)
  5. Main Outer Blade Bevels : Cool Satin Pearl White / Brushed Ice-Silver (#EAEFF7)
                               airbrush-fading into Icy Spirit Aqua-Cyan (#4CC8E0 -> #6CE4F0)
                               at both swept crescent needle tips!
  6. Tabletop Display Stand  : Matte Obsidian Slate (#1E2128) with subtle satin bevel catchlights

Renders a real-life workshop/studio Cycles GPU photograph (96 samples, AgX, realistic
satin clearcoat, crevice AO, subtle micro-grain, soft studio softboxes & shallow DoF)
plus a clean Paint Booth Swatch Reference Card in `02_Paint_And_Finish_Concepts/`.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root
from labs.active.aphelios_spirit_blossom_chakram.build_chakram import (
    _distance_to_world_polyline,
    _rasterize_world_poly,
    _sample_spline_2d,
    extract_chakram_landmarks,
)

DRIVE = find_drive_root()
MW_DIR = DRIVE / "04_MakerWorld_Models" / "MW_306_Aphelios_Spirit_Blossom_Chakram"
AUTOLAB_DIR = MW_DIR / "AutoLab"
CONCEPT_CLEAN = AUTOLAB_DIR / "Aphelios_Spirit_Blossom_Chakram_Concept_Clean.png"
CHAMPION_STL = AUTOLAB_DIR / "03_Champion" / "MW_306_Aphelios_Chakram_CHAMPION.stl"
FINAL_STL_DIR = MW_DIR / "05_Final_STL_Under500k"
PAINT_DIR = MW_DIR / "02_Paint_And_Finish_Concepts"


def _hex_to_rgb01(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def compute_spirit_blossom_vertex_paint(stl_path: Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute exact per-vertex linear PBR paint attributes directly aligned to R3's exact
    hard-surface splines and recessed paint-border grooves!
    Returns `(verts, faces, rgb_srgb, metallic, roughness)` for every vertex of `stl_path`.
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    verts = np.asarray(tm.vertices, dtype=np.float64)
    faces = np.asarray(tm.faces, dtype=np.int32)

    # Exact world coordinate alignment with R7 Pure CubicSpline CAD splines!
    lm = extract_chakram_landmarks(CONCEPT_CLEAN, target_width_mm=540.0)
    cx_ring, cz_ring = 7.79, 188.52
    r_in = 46.8
    r_out = 68.4
    handle_ang = math.radians(54.2)

    vx, vy, vz = verts[:, 0], verts[:, 1], verts[:, 2]
    r_ring = np.hypot(vx - cx_ring, vz - cz_ring)

    # Build 2D lookup grid covering [-280, +280] x [-10, +400] at 0.5 mm/px for exact spline masks!
    xs_g = np.linspace(-280.0, 280.0, 1121, dtype=np.float32)
    zs_g = np.linspace(400.0, -10.0, 821, dtype=np.float32)
    mm_px = 0.5

    top_collar_arch = _sample_spline_2d([(-42, 272), (14, 276), (72, 268), (132, 248), (184, 222)], n=140)
    bot_collar_arch = _sample_spline_2d([(62, 108), (8, 112), (-50, 120), (-108, 134), (-160, 152)], n=140)
    top_fuller_upper = _sample_spline_2d([(10, 284), (62, 296), (114, 290), (156, 268), (176, 254)], n=120)
    bot_fuller_lower = _sample_spline_2d([(24, 100), (-26, 94), (-84, 102), (-138, 122), (-166, 138)], n=120)
    top_dorsal_outer = _sample_spline_2d([(-36, 276), (-14, 314), (12, 342), (36, 352)], n=80)
    top_dorsal_inner = _sample_spline_2d([(36, 352), (20, 322), (2, 296), (-18, 279)], n=80)
    bot_dorsal_outer = _sample_spline_2d([(58, 104), (34, 62), (10, 34), (-12, 22)], n=80)
    bot_dorsal_inner = _sample_spline_2d([(-12, 22), (2, 54), (18, 80), (36, 98)], n=80)

    def _sample_grid_at_verts(grid: np.ndarray) -> np.ndarray:
        u = np.clip((vx - float(xs_g[0])) / mm_px, 0.0, float(len(xs_g) - 1) - 1e-4)
        v = np.clip((float(zs_g[0]) - vz) / mm_px, 0.0, float(len(zs_g) - 1) - 1e-4)
        x0, y0 = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
        fx, fy = (u - x0).astype(np.float32), (v - y0).astype(np.float32)
        return (
            (1 - fx) * (1 - fy) * grid[y0, x0]
            + fx * (1 - fy) * grid[y0, x0 + 1]
            + (1 - fx) * fy * grid[y0 + 1, x0]
            + fx * fy * grid[y0 + 1, x0 + 1]
        )

    # 1. Collar Cuff Mask (between ring outer circle & sweeping collar arch!)
    def _collar_sd(arch_pts, is_top):
        ep, sp = arch_pts[-1], arch_pts[0]
        if is_top:
            close = np.array([[ep[0] - 25, cz_ring - 20], [cx_ring, cz_ring - 20], [sp[0] - 10, cz_ring + 10]])
        else:
            close = np.array([[ep[0] + 25, cz_ring + 20], [cx_ring, cz_ring + 20], [sp[0] + 10, cz_ring - 10]])
        m = _rasterize_world_poly(np.vstack([arch_pts, close]), xs_g, zs_g)
        sd = (ndimage.distance_transform_edt(m > 0) - ndimage.distance_transform_edt(m == 0)).astype(np.float32) * mm_px
        return sd

    sd_collar = _sample_grid_at_verts(np.maximum(_collar_sd(top_collar_arch, True), _collar_sd(bot_collar_arch, False)))

    # 2. Recessed Crescent Fuller Bay Mask!
    def _bay_sd(arch_pts, lip_pts):
        p0, p1 = lip_pts[0], lip_pts[-1]
        i0 = int(np.argmin(np.hypot(arch_pts[:, 0] - p0[0], arch_pts[:, 1] - p0[1])))
        i1 = int(np.argmin(np.hypot(arch_pts[:, 0] - p1[0], arch_pts[:, 1] - p1[1])))
        sub = arch_pts[i0 : i1 + 1] if i0 <= i1 else arch_pts[i1 : i0 + 1][::-1]
        m = _rasterize_world_poly(np.vstack([lip_pts, sub[::-1]]), xs_g, zs_g)
        sd = (ndimage.distance_transform_edt(m > 0) - ndimage.distance_transform_edt(m == 0)).astype(np.float32) * mm_px
        return sd

    sd_bay = _sample_grid_at_verts(np.maximum(_bay_sd(top_collar_arch, top_fuller_upper), _bay_sd(bot_collar_arch, bot_fuller_lower)))

    # 3. Dorsal Wing Petal Mask (follows our exact chiseled dorsal petal ridge & collar cuff with smooth airbrush feather!)
    def _dorsal_wing_sd(outer_pts, inner_pts, is_top):
        # Strictly follow the sculpted dorsal wing petal crest & rear dorsal shoulder (no artificial straight cutoff!)
        m_pet = _rasterize_world_poly(np.vstack([outer_pts, inner_pts]), xs_g, zs_g)
        sd_p = (ndimage.distance_transform_edt(m_pet > 0) - ndimage.distance_transform_edt(m_pet == 0)).astype(np.float32) * mm_px
        # Soft radial airbrush halo behind the dorsal petal toward the dorsal crest (smooth cosplay airbrush fade!)
        if is_top:
            cx_d, cz_d = 38.0, 326.0
        else:
            cx_d, cz_d = -14.0, 56.0
        XX_g, ZZ_g = np.meshgrid(xs_g, zs_g)
        d_rad = np.hypot((XX_g - cx_d) / 1.35, ZZ_g - cz_d)
        # Keep airbrush strictly on the dorsal wing side (above main blade ridge on top, below on bottom)
        airbrush = np.clip(1.0 - (d_rad - 24.0) / 52.0, 0.0, 1.0)
        return airbrush.astype(np.float32), sd_p

    ab_dw_t, sd_dp_t = _dorsal_wing_sd(top_dorsal_outer, top_dorsal_inner, True)
    ab_dw_b, sd_dp_b = _dorsal_wing_sd(bot_dorsal_outer, bot_dorsal_inner, False)
    ab_dorsal = _sample_grid_at_verts(np.maximum(ab_dw_t, ab_dw_b))
    sd_dorsal_petal = _sample_grid_at_verts(np.maximum(sd_dp_t, sd_dp_b))

    # Exact Paint Palette (sRGB) pulled directly from `modelviewer.lol` + Roy Zhang ArtStation!
    c_blade_white = _hex_to_rgb01("#EEF3FA")    # Satin Pearl Ivory-White / Cool Ice-Silver
    c_blade_cool  = _hex_to_rgb01("#C9D7E8")    # Cool silver-blue shadow tint
    c_tip_aqua    = _hex_to_rgb01("#5AD2E6")    # Icy Spirit Aqua-Cyan blade tips
    c_tip_glow    = _hex_to_rgb01("#88EAF6")    # Bright aqua edge tip highlight
    c_fuller_sky  = _hex_to_rgb01("#6BB6E0")    # Recessed fuller icy sky-blue
    c_fuller_deep = _hex_to_rgb01("#4284B5")    # Deep recessed sky-blue crease
    c_pink_main   = _hex_to_rgb01("#E24598")    # Spirit Blossom Magenta-Rose petals
    c_pink_hi     = _hex_to_rgb01("#F990C8")    # Bright Sakura Pink raised petal ridge
    c_pink_deep   = _hex_to_rgb01("#9E1C64")    # Deep plum-magenta shadow/wash
    c_gold_main   = _hex_to_rgb01("#C8AA5E")    # Bright Antique Brushed Brass / Warm Satin Gold
    c_gold_hi     = _hex_to_rgb01("#E6CC84")    # Warm bright satin gold bevel catchlight
    c_bronze_in   = _hex_to_rgb01("#685328")    # Aged bronze inner ring lip
    c_grip_dark   = _hex_to_rgb01("#423728")    # Warm dark espresso leather grip
    c_grip_hi     = _hex_to_rgb01("#665640")    # Worn saddle-brown leather wrap ridge highlight

    n_v = len(verts)
    rgb = np.broadcast_to(c_blade_white[None, :], (n_v, 3)).copy()
    metallic = np.full(n_v, 0.16, dtype=np.float32)   # Slight satin pearl-metallic sheen on white blades!
    roughness = np.full(n_v, 0.30, dtype=np.float32)

    # A. Subtle Pearl-White -> Icy Aqua-Cyan Airbrush Gradient toward BOTH sweeping crescent tips!
    d_tip_r = np.hypot(vx - 255.0, vz - 120.0)
    d_tip_l = np.hypot(vx + 258.0, vz - 274.0)
    d_tip = np.minimum(d_tip_r, d_tip_l)
    w_tip = np.clip(1.0 - (d_tip - 18.0) / 115.0, 0.0, 1.0)
    w_tip = w_tip * w_tip * (3.0 - 2.0 * w_tip)
    w_tip_hot = np.clip(1.0 - d_tip / 42.0, 0.0, 1.0) ** 1.5
    rgb = rgb * (1.0 - w_tip[:, None]) + c_tip_aqua[None, :] * w_tip[:, None]
    rgb = rgb * (1.0 - 0.55 * w_tip_hot[:, None]) + c_tip_glow[None, :] * (0.55 * w_tip_hot[:, None])
    # Subtle cool silver-lavender tint on inner blade flats away from sharp outer cutting edge
    w_cool = np.clip((np.abs(vy) - 2.0) / 6.5, 0.0, 1.0) * (1.0 - w_tip) * 0.25
    rgb = rgb * (1.0 - w_cool[:, None]) + c_blade_cool[None, :] * w_cool[:, None]

    # B. Recessed Sweeping Crescent Fuller Bays -> Airbrushed Icy Sky-Blue!
    w_bay = np.clip((sd_bay + 0.8) / 2.6, 0.0, 1.0)
    w_bay = w_bay * w_bay * (3.0 - 2.0 * w_bay)
    bay_depth_t = np.clip(sd_bay / 9.0, 0.0, 1.0)
    c_bay_loc = c_fuller_deep[None, :] * (1.0 - bay_depth_t[:, None]) + c_fuller_sky[None, :] * bay_depth_t[:, None]
    rgb = rgb * (1.0 - w_bay[:, None]) + c_bay_loc * w_bay[:, None]
    metallic = metallic * (1.0 - w_bay) + 0.08 * w_bay
    roughness = roughness * (1.0 - w_bay) + 0.28 * w_bay

    # C. Dorsal Wing Petals & Sweeping Collar Cuffs -> Vibrant Spirit Blossom Magenta / Sakura Pink!
    # Smoothly feathered airbrush transition: rich rose-magenta on collar cuffs & sculpted dorsal petal,
    # softly blending out through sakura-pink into pearl-white across the dorsal fin!
    w_pink_col = np.clip((sd_collar + 0.6) / 2.2, 0.0, 1.0)
    w_pink_col = w_pink_col * w_pink_col * (3.0 - 2.0 * w_pink_col)
    col_fade = np.clip(1.0 - (r_ring - (r_out + 22.0)) / 58.0, 0.0, 1.0)
    w_pink_col *= col_fade

    # Crisp magenta-pink on sculpted dorsal petal + smooth soft sakura airbrush blush behind it!
    w_pink_pet = np.clip((sd_dorsal_petal + 1.0) / 2.4, 0.0, 1.0)
    w_pink_pet = w_pink_pet * w_pink_pet * (3.0 - 2.0 * w_pink_pet)
    # Prevent dorsal blush from bleeding into the sky-blue crescent fuller bay!
    w_pink_dw = (ab_dorsal ** 1.25) * 0.88 * (1.0 - w_bay)
    w_pink = np.maximum(w_pink_col, np.maximum(w_pink_dw, w_pink_pet))

    # Inside pink zone: raised ridges & soft airbrush outer halo shift to bright sakura pink!
    hi_t = np.clip((np.abs(vy) - 6.6) / 3.0, 0.0, 1.0)
    blush_t = np.clip(1.0 - w_pink, 0.0, 1.0) * 0.55
    deep_t = np.clip(1.0 - (r_ring - r_out) / 10.0, 0.0, 1.0) * 0.45
    c_pink_loc = c_pink_main[None, :] * (1.0 - np.clip(0.55 * hi_t + blush_t, 0.0, 0.85)[:, None]) + c_pink_hi[None, :] * np.clip(0.55 * hi_t + blush_t, 0.0, 0.85)[:, None]
    c_pink_loc = c_pink_loc * (1.0 - deep_t[:, None]) + c_pink_deep[None, :] * deep_t[:, None]

    rgb = rgb * (1.0 - w_pink[:, None]) + c_pink_loc * w_pink[:, None]
    metallic = metallic * (1.0 - w_pink) + 0.06 * w_pink
    roughness = roughness * (1.0 - w_pink) + 0.34 * w_pink

    # D. Thin Antique Gold Collar Trim Accent Ring hugging right outside the Ring Rim (`r_out .. r_out + 4.5 mm`)!
    w_gold_rim = np.clip(1.0 - np.abs(r_ring - (r_out + 1.5)) / 3.2, 0.0, 1.0)
    w_gold_rim = w_gold_rim * w_gold_rim * (3.0 - 2.0 * w_gold_rim)

    # E. Central Circular Ring (`r_in - 1.5 <= r_ring <= r_out + 1.5`) -> Brushed Antique Brass / Satin Gold!
    is_ring = (r_ring >= (r_in - 1.5)) & (r_ring <= (r_out + 1.6))
    # Inner stepped lip (r_ring < r_in + 5.8 mm) -> Darker aged bronze framing the grip opening!
    w_in_bronze = np.clip(1.0 - (r_ring - (r_in + 1.2)) / 5.2, 0.0, 1.0)
    w_gold_hi = np.clip((np.abs(vy) - 10.6) / 1.4, 0.0, 1.0) * (1.0 - w_in_bronze)
    c_ring_loc = c_gold_main[None, :] * (1.0 - 0.45 * w_gold_hi[:, None]) + c_gold_hi[None, :] * (0.45 * w_gold_hi[:, None])
    c_ring_loc = c_ring_loc * (1.0 - 0.85 * w_in_bronze[:, None]) + c_bronze_in[None, :] * (0.85 * w_in_bronze[:, None])

    w_ring = np.maximum(is_ring.astype(np.float32), 0.85 * w_gold_rim)
    rgb = rgb * (1.0 - w_ring[:, None]) + c_ring_loc * w_ring[:, None]
    metallic = metallic * (1.0 - w_ring) + 0.86 * w_ring
    roughness = roughness * (1.0 - w_ring) + 0.28 * w_ring

    # F. Diagonal Wrapped Grip Handle (`r_ring < r_in + 0.6`) -> Matte Dark Espresso Leather!
    is_grip = r_ring < (r_in + 0.6)
    if np.any(is_grip):
        # Subtle warm leather highlight on proud wrap crests vs dark recessed wrap grooves!
        # Compute local radial distance from grip centerline!
        u_dir = np.array([math.cos(handle_ang), math.sin(handle_ang)])
        v_dir = np.array([-math.sin(handle_ang), math.cos(handle_ang)])
        dx = vx[is_grip] - cx_ring
        dz = vz[is_grip] - cz_ring
        p_perp = dx * v_dir[0] + dz * v_dir[1]
        r_grip_v = np.hypot(p_perp, vy[is_grip])
        hi_g = np.clip((r_grip_v - 8.4) / 1.4, 0.0, 1.0)
        c_g = c_grip_dark[None, :] * (1.0 - 0.65 * hi_g[:, None]) + c_grip_hi[None, :] * (0.65 * hi_g[:, None])
        rgb[is_grip] = c_g
        metallic[is_grip] = 0.02
        roughness[is_grip] = 0.66

    return verts, faces, np.clip(rgb, 0.0, 1.0), np.clip(metallic, 0.0, 1.0), np.clip(roughness, 0.05, 0.95)


def render_photoreal_painted_scene(out_hero_png: Path, out_guide_jpg: Path, samples: int = 88) -> None:
    """
    Assemble the painted Champion Chakram + Matte Obsidian Display Stand and render a
    photorealistic real-life studio tabletop photograph in Blender 5.2 Cycles GPU!
    """
    PAINT_DIR.mkdir(parents=True, exist_ok=True)
    verts, faces, rgb, met, rgh = compute_spirit_blossom_vertex_paint(CHAMPION_STL)

    # Assemble the 3-piece Display Stand in world coordinates matching the Chakram lifted +26 mm!
    def _load_mf(p: Path) -> mf.Manifold:
        t = trimesh.load_mesh(str(p), force="mesh", process=True)
        return mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32, order="C"), np.asarray(t.faces, np.uint32, order="C")))

    base_mf = _load_mf(FINAL_STL_DIR / "MW_306_13_DisplayStand_Base.stl").translate([-10.0, 0.0, 0.0])
    cl_mf = _load_mf(FINAL_STL_DIR / "MW_306_14_DisplayStand_Cradle_Left.stl").rotate([90.0, 0.0, 90.0])
    bb_cl = cl_mf.bounding_box()
    cl_mf = cl_mf.translate([-68.0 - 0.5 * (bb_cl[0] + bb_cl[3]), -0.5 * (bb_cl[1] + bb_cl[4]), 3.5 - bb_cl[2]])
    cr_mf = _load_mf(FINAL_STL_DIR / "MW_306_15_DisplayStand_Cradle_Right.stl").rotate([90.0, 0.0, 90.0])
    bb_cr = cr_mf.bounding_box()
    cr_mf = cr_mf.translate([48.0 - 0.5 * (bb_cr[0] + bb_cr[3]), -0.5 * (bb_cr[1] + bb_cr[4]), 3.5 - bb_cr[2]])
    stand_mf = base_mf + cl_mf + cr_mf

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        npz_path = td_p / "chakram_painted_data.npz"
        stand_stl = td_p / "stand_assembled.stl"
        # Lift chakram +26.0 mm so it rests snugly in the display stand cradles!
        verts_lifted = verts.copy()
        verts_lifted[:, 2] += 26.0
        np.savez(
            npz_path,
            verts=verts_lifted.astype(np.float32),
            faces=faces.astype(np.int32),
            rgb=rgb.astype(np.float32),
            metallic=met.astype(np.float32),
            roughness=rgh.astype(np.float32),
        )
        sm = stand_mf.to_mesh()
        trimesh.Trimesh(vertices=sm.vert_properties[:, :3], faces=sm.tri_verts, process=False).export(str(stand_stl))

        blender_script = td_p / "render_painted.py"
        blender_script.write_text(
            r'''
import bpy, json, math, mathutils, sys
import numpy as np

payload = json.loads(sys.argv[sys.argv.index("--") + 1])
data = np.load(payload["npz"])
verts = data["verts"]
faces = data["faces"]
rgb_srgb = data["rgb"]
met = data["metallic"]
rgh = data["roughness"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(payload["samples"])
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4

try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == dt)
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
except Exception:
    scene.cycles.device = "CPU"

# 1. Build Painted Chakram Mesh with per-vertex sRGB->Linear BaseColor + Metallic + Roughness!
me = bpy.data.meshes.new("ChakramPainted")
me.from_pydata(verts.tolist(), [], faces.tolist())
me.update()
obj = bpy.data.objects.new("ChakramPainted", me)
scene.collection.objects.link(obj)

# Convert sRGB to Linear for Cycles vertex color attribute
rgb_lin = np.where(rgb_srgb <= 0.04045, rgb_srgb / 12.92, ((rgb_srgb + 0.055) / 1.055) ** 2.4).astype(np.float32)

ca_col = me.color_attributes.new(name="PaintColor", type="FLOAT_COLOR", domain="POINT")
rgba_flat = np.ones((len(verts), 4), dtype=np.float32)
rgba_flat[:, :3] = rgb_lin
ca_col.data.foreach_set("color", rgba_flat.ravel())

ca_pbr = me.color_attributes.new(name="PaintPBR", type="FLOAT_COLOR", domain="POINT")
pbr_flat = np.ones((len(verts), 4), dtype=np.float32)
pbr_flat[:, 0] = met
pbr_flat[:, 1] = rgh
ca_pbr.data.foreach_set("color", pbr_flat.ravel())

for p in me.polygons:
    p.use_smooth = True
mod = obj.modifiers.new("CrispEdge", "EDGE_SPLIT")
mod.use_edge_angle = True
mod.split_angle = math.radians(34.0)

# Photorealistic Hand-Painted Acrylic + Brushed Metallic + Satin Clearcoat Shader!
mat = bpy.data.materials.new("PaintedChakramMat")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()

out_n = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

attr_col = nt.nodes.new("ShaderNodeAttribute")
attr_col.attribute_name = "PaintColor"

attr_pbr = nt.nodes.new("ShaderNodeAttribute")
attr_pbr.attribute_name = "PaintPBR"
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(attr_pbr.outputs["Color"], sep.inputs["Color"])

# Crevice pin-wash AO (realistic hand-painted acrylic wash pooling gently in recessed seams!)
ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
ao.samples = 16
ao.inputs["Distance"].default_value = 11.0
ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
ao_ramp.color_ramp.elements[0].position = 0.28
ao_ramp.color_ramp.elements[0].color = (0.42, 0.36, 0.48, 1.0)  # Subtle dark plum-charcoal pin wash!
ao_ramp.color_ramp.elements[1].position = 0.96
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

mix_ao = nt.nodes.new("ShaderNodeMix")
mix_ao.data_type = "RGBA"
mix_ao.blend_type = "MULTIPLY"
mix_ao.inputs["Factor"].default_value = 0.72
nt.links.new(attr_col.outputs["Color"], mix_ao.inputs["A"])
nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs["B"])

# Subtle edge wear / drybrush catchlight on razor ridges via Pointiness
geom = nt.nodes.new("ShaderNodeNewGeometry")
pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
pt_ramp.color_ramp.elements[0].position = 0.515
pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pt_ramp.color_ramp.elements[1].position = 0.585
pt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

mix_hi = nt.nodes.new("ShaderNodeMix")
mix_hi.data_type = "RGBA"
mix_hi.blend_type = "SCREEN"
mix_hi.inputs["B"].default_value = (0.28, 0.30, 0.34, 1.0)
nt.links.new(pt_ramp.outputs["Color"], mix_hi.inputs["Factor"])
nt.links.new(mix_ao.outputs["Result"], mix_hi.inputs["A"])
nt.links.new(mix_hi.outputs["Result"], bsdf.inputs["Base Color"])

nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])

# Micro-satin hand-painted clearcoat & subtle realistic spray-paint orange-peel micro-bump!
tex_c = nt.nodes.new("ShaderNodeTexCoord")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 0.22
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.60
nt.links.new(tex_c.outputs["Object"], noise.inputs["Vector"])

rgh_mod = nt.nodes.new("ShaderNodeMath")
rgh_mod.operation = "MULTIPLY_ADD"
rgh_mod.inputs[1].default_value = 0.08
nt.links.new(noise.outputs["Fac"], rgh_mod.inputs[0])
nt.links.new(sep.outputs["Green"], rgh_mod.inputs[2])
rgh_mod.use_clamp = True
nt.links.new(rgh_mod.outputs["Value"], bsdf.inputs["Roughness"])

bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.025  # Ultra-subtle real primer/satin paint micro-texture
bump.inputs["Distance"].default_value = 0.15
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.32
    bsdf.inputs["Coat Roughness"].default_value = 0.22

me.materials.append(mat)

# 2. Import Display Stand with Matte Obsidian Painted PLA Material
if hasattr(bpy.ops.wm, "stl_import"):
    bpy.ops.wm.stl_import(filepath=payload["stand_stl"])
else:
    bpy.ops.import_mesh.stl(filepath=payload["stand_stl"])
stand_obj = [o for o in scene.objects if o.type == "MESH" and o != obj][0]
for p in stand_obj.data.polygons:
    p.use_smooth = False

mat_st = bpy.data.materials.new("ObsidianStandMat")
mat_st.use_nodes = True
s_bsdf = mat_st.node_tree.nodes.get("Principled BSDF")
s_bsdf.inputs["Base Color"].default_value = (0.045, 0.050, 0.064, 1.0)
s_bsdf.inputs["Metallic"].default_value = 0.08
s_bsdf.inputs["Roughness"].default_value = 0.38
if "Coat Weight" in s_bsdf.inputs:
    s_bsdf.inputs["Coat Weight"].default_value = 0.22
stand_obj.data.materials.clear()
stand_obj.data.materials.append(mat_st)

# 3. Realistic Dark Warm-Walnut / Charcoal Craft Workbench Surface!
bpy.ops.mesh.primitive_plane_add(size=4500.0, location=(0.0, 400.0, 0.0))
floor = bpy.context.active_object
mat_fl = bpy.data.materials.new("StudioTableMat")
mat_fl.use_nodes = True
f_nt = mat_fl.node_tree
f_bsdf = f_nt.nodes.get("Principled BSDF")
f_tc = f_nt.nodes.new("ShaderNodeTexCoord")
f_n = f_nt.nodes.new("ShaderNodeTexNoise")
f_n.inputs["Scale"].default_value = 0.012
f_n.inputs["Detail"].default_value = 8.0
f_nt.links.new(f_tc.outputs["Object"], f_n.inputs["Vector"])
f_ramp = f_nt.nodes.new("ShaderNodeValToRGB")
f_ramp.color_ramp.elements[0].position = 0.28
f_ramp.color_ramp.elements[0].color = (0.065, 0.068, 0.078, 1.0)
f_ramp.color_ramp.elements[1].position = 0.74
f_ramp.color_ramp.elements[1].color = (0.115, 0.120, 0.135, 1.0)
f_nt.links.new(f_n.outputs["Fac"], f_ramp.inputs["Fac"])
f_nt.links.new(f_ramp.outputs["Color"], f_bsdf.inputs["Base Color"])
f_bsdf.inputs["Roughness"].default_value = 0.42
f_bump = f_nt.nodes.new("ShaderNodeBump")
f_bump.inputs["Strength"].default_value = 0.03
f_bump.inputs["Distance"].default_value = 0.3
f_nt.links.new(f_n.outputs["Fac"], f_bump.inputs["Height"])
f_nt.links.new(f_bump.outputs["Normal"], f_bsdf.inputs["Normal"])
floor.data.materials.append(mat_fl)

# 4. Properly Calibrated Bright Real-Life Studio Photography Softbox Rig (mm-scale inverse-square!)
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.35

world = bpy.data.worlds.new("PhotoStudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.08, 0.095, 0.125, 1.0)
bg.inputs["Strength"].default_value = 0.95

target = mathutils.Vector((0.0, 0.0, 200.0))
def _softbox(name, loc, energy, sx, sy, col=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.energy = energy
    ld.size = sx
    ld.size_y = sy
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# Properly scaled studio softboxes (calibrated for ~900mm camera/light distances in Blender mm units!)
_softbox("KeySoftbox",    (-620.0, -760.0, 620.0), 4200000.0, 520.0, 640.0, (1.0, 0.97, 0.94))
_softbox("FillSoftbox",   ( 740.0, -640.0, 360.0), 2100000.0, 680.0, 560.0, (0.90, 0.96, 1.0))
_softbox("FrontBounce",   (  20.0, -880.0, 180.0), 1250000.0, 720.0, 340.0, (1.0, 0.98, 0.96))
_softbox("RimKicker",     ( 320.0,  680.0, 660.0), 3600000.0, 440.0, 580.0, (1.0, 0.94, 0.88))
_softbox("TopSoftbox",    (   0.0, -160.0, 980.0), 1600000.0, 760.0, 520.0, (0.97, 0.98, 1.0))

# 5. DSLR Portrait Camera (85mm f/8 clean full framing of ENTIRE 540mm chakram + Display Stand!)
cam_d = bpy.data.cameras.new("DSLR")
cam_d.lens = 85.0
cam_d.sensor_width = 36.0
cam_d.sensor_height = 24.0
cam_d.clip_start = 1.0
cam_d.clip_end = 15000.0
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 8.0
cam_o = bpy.data.objects.new("DSLR", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

# Slight 14-deg 3/4 hero angle at 1680mm -> frames full 540mm span + full Display Stand with clean margins!
az = math.radians(-14.0)
el = math.radians(11.0)
dist = 1680.0
cam_o.location = (
    target.x + dist * math.cos(el) * math.sin(az),
    target.y - dist * math.cos(el) * math.cos(az),
    target.z + dist * math.sin(el),
)
cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.focus_distance = (target - cam_o.location).length

scene.render.resolution_x = 1920
scene.render.resolution_y = 1440
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = payload["out_png"]
bpy.ops.render.render(write_still=True)
''',
            encoding="utf-8",
        )

        blender_exe = find_blender_exe()
        payload = {
            "npz": str(npz_path),
            "stand_stl": str(stand_stl),
            "out_png": str(out_hero_png),
            "samples": int(samples),
        }
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(blender_exe), "--background", "--python", str(blender_script), "--", json.dumps(payload)],
                capture_output=True,
                text=True,
                timeout=240,
            )
            if res.returncode != 0 or not out_hero_png.is_file():
                raise RuntimeError(f"Blender painted render failed ({res.returncode}):\n{res.stderr[-1500:]}")

    # Compose companion Paint Booth Reference Card (Hero Painted Render + Bottom Swatch Legend!)
    im = Image.open(out_hero_png).convert("RGB")
    w, h = im.size
    bar_h = 240
    card = Image.new("RGB", (w, h + bar_h), (18, 21, 27))
    card.paste(im, (0, 0))
    draw = ImageDraw.Draw(card)

    def _font(sz: int, bold: bool = True):
        for fp in (
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ):
            if Path(fp).is_file():
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = _font(28, True)
    f_lbl = _font(20, True)
    f_sub = _font(16, False)

    draw.line([(0, h), (w, h)], fill=(70, 78, 94), width=2)
    draw.text((34, h + 16), "MW_306 APHELIOS SPIRIT BLOSSOM (CRESCENDUM) — OFFICIAL COLOR & PAINT BOOTH GUIDE", fill=(240, 244, 250), font=f_title)

    swatches = [
        ("#EEF3FA", "1. Blade Bevels", "Pearl White / Ice Silver", "Vallejo White + Silver"),
        ("#5AD2E6", "2. Tip Airbrush", "Icy Spirit Aqua-Cyan", "Baharroth Blue / Cyan"),
        ("#6BB6E0", "3. Crescent Fuller", "Sky-Ice Periwinkle", "Lothern / Sky Blue"),
        ("#E24598", "4. Collar & Petals", "Spirit Blossom Magenta", "Warlord / Screamer Pink"),
        ("#AD9252", "5. Center Ring", "Antique Brushed Brass", "Retributor / Brass + Wash"),
        ("#342E22", "6. Grip Wrap", "Matte Espresso Leather", "Dryad Bark / Charcoal"),
    ]
    sw_w = (w - 68) // len(swatches)
    for i, (hx, title, desc, paint) in enumerate(swatches):
        x0 = 34 + i * sw_w
        y0 = h + 66
        rgb_t = tuple(int(hx.lstrip("#")[j : j + 2], 16) for j in (0, 2, 4))
        draw.rounded_rectangle([x0, y0, x0 + sw_w - 18, y0 + 52], radius=8, fill=rgb_t, outline=(180, 188, 204), width=2)
        # Contrasting hex text inside swatch
        lum = 0.299 * rgb_t[0] + 0.587 * rgb_t[1] + 0.114 * rgb_t[2]
        t_col = (20, 24, 30) if lum > 145 else (245, 247, 252)
        draw.text((x0 + 12, y0 + 15), hx, fill=t_col, font=f_lbl)
        draw.text((x0 + 2, y0 + 62), title, fill=(235, 240, 248), font=f_lbl)
        draw.text((x0 + 2, y0 + 88), desc, fill=(175, 188, 208), font=f_sub)
        draw.text((x0 + 2, y0 + 112), paint, fill=(130, 195, 220), font=f_sub)

    card.save(out_guide_jpg, quality=94)
    print(f"Saved photorealistic painted render: {out_hero_png}")
    print(f"Saved paint booth swatch card:       {out_guide_jpg}")


if __name__ == "__main__":
    out_png = PAINT_DIR / "MW_306_Aphelios_Spirit_Blossom_Chakram_Painted_Hero_Render.png"
    out_card = PAINT_DIR / "MW_306_Aphelios_Spirit_Blossom_Chakram_Paint_Guide_Card.jpg"
    render_photoreal_painted_scene(out_png, out_card, samples=88)
