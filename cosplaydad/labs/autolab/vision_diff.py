"""
Zero-Quota Computer Vision Truth Engine (`vision_diff.py`)
==========================================================
Compares ANY programmatic 3D `.stl` directly against ANY 2D Target Concept image:
  - Extracts clean foreground silhouette + TRUE internal negative-space voids from the concept
  - Rasterizes the exact mathematical orthographic front projection of the `.stl` (30–50ms)
  - Aligns tip-to-base isotropically (so width/aspect ratio errors are NEVER hidden!)
  - Computes 6 un-gameable objective metrics:
      1. `silhouette_iou` (%)         — true silhouette overlap INCLUDING internal cutouts
      2. `outer_envelope_iou` (%)     — filled outer contour overlap
      3. `void_match_score` (%)       — internal negative space / piercing fidelity
      4. `width_profile_mae`          — 40-station normalized width-curve error (+ 4-band signed bias)
      5. `chamfer_dist_pct`           — symmetric boundary Chamfer distance (% of height)
      6. `relief_contrast`            — 3D shading relief energy inside honest matte clay render
  - Generates a 2-panel diagnostic image:
      [Red/Blue/Green/Yellow Error Map] | [40-Station Width & Centerline Overlay Plot]
  - Extracts a structured `blueprint.json` directly from ANY concept image so CAD builders
    can read exact proportions, width curves, centerline bends, and cutout zones!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import trimesh


def _load_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _estimate_border_background_field(rgb: np.ndarray, border_px: int = 14) -> Tuple[np.ndarray, np.ndarray]:
    """
    Estimate a smooth 2D background color field from all 4 image edges so studio
    radial gradients or subtle floor vignetting don't corrupt silhouette extraction.
    Returns `(bg_field_float32, border_lab_median)`.
    """
    h, w, _ = rgb.shape
    b = max(4, min(border_px, min(h, w) // 12))
    # Smoothly interpolate vertical gradient from top & bottom borders, blended with left & right
    top_row = np.median(rgb[:b, :, :], axis=0)        # (w, 3)
    bot_row = np.median(rgb[-b:, :, :], axis=0)       # (w, 3)
    left_col = np.median(rgb[:, :b, :], axis=1)       # (h, 3)
    right_col = np.median(rgb[:, -b:, :], axis=1)     # (h, 3)

    ty = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    tx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    vert_field = (1.0 - ty) * top_row[None, :, :] + ty * bot_row[None, :, :]
    horiz_field = (1.0 - tx) * left_col[:, None, :] + tx * right_col[:, None, :]

    # Corner correction (bilinear Coons patch)
    c00 = np.median(rgb[:b, :b, :].reshape(-1, 3), axis=0)
    c01 = np.median(rgb[:b, -b:, :].reshape(-1, 3), axis=0)
    c10 = np.median(rgb[-b:, :b, :].reshape(-1, 3), axis=0)
    c11 = np.median(rgb[-b:, -b:, :].reshape(-1, 3), axis=0)
    corner_field = (
        (1.0 - ty) * (1.0 - tx) * c00
        + (1.0 - ty) * tx * c01
        + ty * (1.0 - tx) * c10
        + ty * tx * c11
    )
    bg_field = np.clip(vert_field + horiz_field - corner_field, 0, 255).astype(np.float32)

    border_pixels = np.vstack([
        rgb[:b, :, :].reshape(-1, 3),
        rgb[-b:, :, :].reshape(-1, 3),
        rgb[:, :b, :].reshape(-1, 3),
        rgb[:, -b:, :].reshape(-1, 3),
    ])
    lab_border = cv2.cvtColor(border_pixels.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3)
    return bg_field, np.median(lab_border.astype(np.float32), axis=0)


def _normalize_mask_to_canvas(
    mask_u8: np.ndarray,
    canvas_h: int = 720,
    canvas_w: int = 540,
    fill_frac: float = 0.88,
    rgb_opt: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, Optional[np.ndarray], Dict[str, float]]:
    """
    Isotropically scale & center a binary mask onto `(canvas_h, canvas_w)` so the object
    fills `fill_frac` of `canvas_h` (clamped if aspect ratio is wider than canvas).
    Preserves true X:Z aspect ratio ruthlessly so proportion errors are never hidden!
    """
    ys, xs = np.where(mask_u8 > 0)
    if len(ys) == 0:
        empty = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
        empty_rgb = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8) if rgb_opt is not None else None
        return empty, empty_rgb, {"scale": 1.0, "aspect": 0.0, "bbox_w": 0.0, "bbox_h": 0.0}

    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    bw = max(1, x1 - x0 + 1)
    bh = max(1, y1 - y0 + 1)

    target_h = int(round(canvas_h * fill_frac))
    target_w_max = int(round(canvas_w * 0.90))
    scale = min(target_h / float(bh), target_w_max / float(bw))
    nw = max(1, int(round(bw * scale)))
    nh = max(1, int(round(bh * scale)))

    crop = mask_u8[y0 : y1 + 1, x0 : x1 + 1]
    resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_NEAREST)
    resized = (resized > 127).astype(np.uint8) * 255

    canvas = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    ox = (canvas_w - nw) // 2
    oy = (canvas_h - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = resized

    rgb_canvas = None
    if rgb_opt is not None:
        rcrop = rgb_opt[y0 : y1 + 1, x0 : x1 + 1]
        rres = cv2.resize(rcrop, (nw, nh), interpolation=cv2.INTER_AREA)
        rgb_canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
        rgb_canvas[oy : oy + nh, ox : ox + nw] = rres

    info = {
        "scale": float(scale),
        "aspect": float(bw) / float(bh),
        "bbox_w": float(bw),
        "bbox_h": float(bh),
        "norm_w": float(nw),
        "norm_h": float(nh),
        "ox": float(ox),
        "oy": float(oy),
    }
    return canvas, rgb_canvas, info


def _fit_quadratic_bg_field(img_f32: np.ndarray, bg_mask: np.ndarray) -> np.ndarray:
    """
    Fit a smooth 2D quadratic surface `a + bx + cy + dx^2 + exy + fy^2` per channel
    to known smooth background pixels `bg_mask`. Accurately models radial studio spotlights
    and gradients right across the center of the image (including behind internal cutouts!).
    """
    h, w, c = img_f32.shape
    ys, xs = np.where(bg_mask)
    if len(ys) < 60:
        med = np.median(img_f32.reshape(-1, c), axis=0)
        return np.broadcast_to(med[None, None, :], (h, w, c)).astype(np.float32).copy()

    # Subsample deterministically for <5ms least-squares solve
    step = max(1, len(ys) // 6000)
    ys_s = (ys[::step].astype(np.float64) / max(1.0, h - 1)) * 2.0 - 1.0
    xs_s = (xs[::step].astype(np.float64) / max(1.0, w - 1)) * 2.0 - 1.0
    A = np.stack([np.ones_like(xs_s), xs_s, ys_s, xs_s * xs_s, xs_s * ys_s, ys_s * ys_s], axis=1)
    Y = img_f32[ys[::step], xs[::step], :].astype(np.float64)
    coeffs, _, _, _ = np.linalg.lstsq(A, Y, rcond=None)  # (6, c)

    gy = (np.linspace(-1.0, 1.0, h, dtype=np.float64))[:, None]
    gx = (np.linspace(-1.0, 1.0, w, dtype=np.float64))[None, :]
    out = np.empty((h, w, c), dtype=np.float32)
    for ch in range(c):
        p = coeffs[:, ch]
        surf = p[0] + p[1] * gx + p[2] * gy + p[3] * (gx * gx) + p[4] * (gx * gy) + p[5] * (gy * gy)
        out[:, :, ch] = surf.astype(np.float32)
    return out


def _border_smooth_floodfill_bg(rgb: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Spotlight-proof background detector:
      A smooth radial studio spotlight has near-zero local gradient (`|grad|`) and
      low local texture (`std_5x5`), while ANY physical weapon edge forms a sharp
      gradient barrier — even dark obsidian steel on a dark charcoal backdrop!
    Flood-filling from all 4 image edges across low-gradient pixels flows cleanly
    through radial spotlights right up to the object's true outer edge.
    """
    h, w, _ = rgb.shape
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    # Multi-channel Scharr edge gradient (catches dark-on-dark metallic edges crisply!)
    grad_sq = np.zeros((h, w), dtype=np.float32)
    weights = (1.0, 0.75, 0.75)
    for ch, wt in enumerate(weights):
        gx = cv2.Scharr(lab[:, :, ch], cv2.CV_32F, 1, 0) / 16.0
        gy = cv2.Scharr(lab[:, :, ch], cv2.CV_32F, 0, 1) / 16.0
        grad_sq += (wt * wt) * (gx * gx + gy * gy)
    grad = np.sqrt(grad_sq)

    # Local 5x5 lightness std (studio spotlights have tiny local texture; metal/bone has texture)
    l_ch = lab[:, :, 0]
    m1 = cv2.boxFilter(l_ch, cv2.CV_32F, (5, 5))
    m2 = cv2.boxFilter(l_ch * l_ch, cv2.CV_32F, (5, 5))
    l_std = np.sqrt(np.maximum(0.0, m2 - m1 * m1))

    # Measure noise floor on outer 10px border
    b = max(6, min(h, w) // 50)
    b_grad = np.concatenate([grad[:b, :].ravel(), grad[-b:, :].ravel(), grad[:, :b].ravel(), grad[:, -b:].ravel()])
    b_std = np.concatenate([l_std[:b, :].ravel(), l_std[-b:, :].ravel(), l_std[:, :b].ravel(), l_std[:, -b:].ravel()])
    g_thr = max(3.2, float(np.percentile(b_grad, 97)) * 1.85 + 1.2)
    s_thr = max(1.9, float(np.percentile(b_std, 97)) * 1.85 + 0.9)

    # Edge barrier: dilate crisp edges by 1px so hairline dark-on-dark edges don't leak floodfill
    edge_barrier = (grad > g_thr) | (l_std > s_thr)
    edge_barrier_u8 = cv2.dilate(edge_barrier.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    passable = (edge_barrier_u8 == 0).astype(np.uint8)

    # Keep ONLY smooth passable components connected to the outer border!
    num_lbl, labels = cv2.connectedComponents(passable, connectivity=4)
    border_labels = set(np.unique(np.concatenate([
        labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]
    ])))
    border_labels.discard(0)
    bg_flood = np.isin(labels, list(border_labels))
    return bg_flood, grad


def extract_concept_mask(
    concept_img_path: Path,
    flip_v: bool = False,
    canvas_h: int = 720,
    canvas_w: int = 540,
) -> Dict[str, Any]:
    """
    Spotlight-proof foreground silhouette (`true_mask`), hole-filled outer envelope
    (`outer_mask`), and TRUE internal negative-space void (`void_mask`) extractor.
    Works across uniform backdrops, radial studio spotlights, and dark-on-dark steel edges.
    """
    im = Image.open(concept_img_path).convert("RGB")
    if flip_v:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    rgb = np.asarray(im, dtype=np.uint8)
    h, w, _ = rgb.shape
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)

    # 1. Border-connected low-gradient floodfill strips radial studio spotlights cleanly!
    bg_flood, grad = _border_smooth_floodfill_bg(rgb)

    # 2. Fit smooth 2D quadratic background surface to border-floodfilled smooth background
    bg_lab_quad = _fit_quadratic_bg_field(lab, bg_flood)
    dlab = lab - bg_lab_quad
    poly_dist = np.sqrt((dlab[:, :, 0] * 1.15) ** 2 + dlab[:, :, 1] ** 2 + dlab[:, :, 2] ** 2)

    bg_vals = poly_dist[bg_flood]
    bg_p95 = float(np.percentile(bg_vals, 95)) if len(bg_vals) > 100 else 8.0
    bg_p99 = float(np.percentile(bg_vals, 99)) if len(bg_vals) > 100 else 12.0

    # 3. Initial enclosed foreground = NOT border-floodfilled smooth background
    # Also guard against small edge-barrier leaks by checking poly_dist outside flood
    fg_init = (~bg_flood)
    # Remove detached background dust outside the main object
    fg_u8 = fg_init.astype(np.uint8) * 255
    n_c, lbl_c, st_c, _ = cv2.connectedComponentsWithStats(fg_u8, connectivity=8)
    if n_c > 1:
        areas = st_c[1:, cv2.CC_STAT_AREA]
        main_idx = 1 + int(np.argmax(areas))
        main_area = float(areas[main_idx - 1])
        main_fg = (lbl_c == main_idx).astype(np.uint8) * 255
        dil = cv2.dilate(main_fg, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
        for l_i in range(1, n_c):
            if l_i == main_idx:
                continue
            if st_c[l_i, cv2.CC_STAT_AREA] >= max(40, 0.005 * main_area):
                comp = (lbl_c == l_i).astype(np.uint8) * 255
                if np.any((comp > 0) & (dil > 0)):
                    main_fg = cv2.bitwise_or(main_fg, comp)
    else:
        main_fg = fg_u8

    # 4. Refine outer boundary gently: keep high-gradient edges & poly_dist foreground,
    # and run GrabCut ONLY if bg_flood covered < 35% of image (edge-noise fallback)
    bg_cov = float(bg_flood.mean())
    if bg_cov < 0.35:
        thresh_fb = max(14.0, bg_p99 * 1.2 + 4.0)
        main_fg = (poly_dist > thresh_fb).astype(np.uint8) * 255
        n2, l2, s2, _ = cv2.connectedComponentsWithStats(main_fg, connectivity=8)
        if n2 > 1:
            m2 = 1 + int(np.argmax(s2[1:, cv2.CC_STAT_AREA]))
            main_fg = (l2 == m2).astype(np.uint8) * 255
    else:
        # Shrink the 1px dilated edge-barrier collar back onto true high-dist or high-grad pixels
        k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        eroded_fg = cv2.erode(main_fg, k3, iterations=1)
        rim = (main_fg > 0) & (eroded_fg == 0)
        keep_rim = rim & ((poly_dist > max(6.0, bg_p95 * 1.15)) | (grad > 4.5))
        main_fg = np.where((eroded_fg > 0) | keep_rim, 255, 0).astype(np.uint8)

    # 5. Outer envelope (holes filled) vs TRUE internal negative-space voids!
    # Close tiny 3px pinhole gaps along dark shafts/pommels before filling outer envelope
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    main_closed = cv2.morphologyEx(main_fg, cv2.MORPH_CLOSE, k3, iterations=1)
    outer_raw = (ndimage.binary_fill_holes(main_closed > 0).astype(np.uint8)) * 255

    # Internal voids MUST closely match the smooth local 2D quadratic background (NOT dark leather/steel!)
    l_ch = lab[:, :, 0]
    m1 = cv2.boxFilter(l_ch, cv2.CV_32F, (3, 3))
    m2 = cv2.boxFilter(l_ch * l_ch, cv2.CV_32F, (3, 3))
    l_std3 = np.sqrt(np.maximum(0.0, m2 - m1 * m1))

    # Strict background-color match (eliminates dark steel/leather interior pinhole dropouts!)
    void_color_match = poly_dist < max(8.5, bg_p95 * 1.25 + 1.5)
    inner_core = cv2.erode(outer_raw, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    internal_void_cand = inner_core & void_color_match & (grad < 4.5) & (l_std3 < 2.6)

    nv, lv, sv, _ = cv2.connectedComponentsWithStats(internal_void_cand.astype(np.uint8) * 255, connectivity=8)
    clean_voids = np.zeros_like(outer_raw)
    for lbl in range(1, nv):
        if sv[lbl, cv2.CC_STAT_AREA] >= 36:
            clean_voids[lv == lbl] = 255

    true_raw = cv2.bitwise_and(outer_raw, cv2.bitwise_not(clean_voids))

    # 6. Isotropically normalize outer, true, void, and RGB onto standard canvas
    outer_norm, rgb_norm, info = _normalize_mask_to_canvas(
        outer_raw, canvas_h=canvas_h, canvas_w=canvas_w, rgb_opt=rgb
    )
    ys, xs = np.where(outer_raw > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    nw, nh = int(round(info["norm_w"])), int(round(info["norm_h"]))
    ox, oy = int(round(info["ox"])), int(round(info["oy"]))
    true_norm = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    void_norm = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    if nw > 0 and nh > 0:
        t_res = cv2.resize(true_raw[y0 : y1 + 1, x0 : x1 + 1], (nw, nh), interpolation=cv2.INTER_NEAREST)
        v_res = cv2.resize(clean_voids[y0 : y1 + 1, x0 : x1 + 1], (nw, nh), interpolation=cv2.INTER_NEAREST)
        true_norm[oy : oy + nh, ox : ox + nw] = (t_res > 127).astype(np.uint8) * 255
        void_norm[oy : oy + nh, ox : ox + nw] = (v_res > 127).astype(np.uint8) * 255

    return {
        "true_mask": true_norm,
        "outer_mask": outer_norm,
        "void_mask": void_norm,
        "rgb_norm": rgb_norm,
        "info": info,
        "bg_p95": round(bg_p95, 2),
        "bg_flood_cov": round(bg_cov, 3),
    }


def rasterize_stl_front_mask(
    stl_path: Path,
    canvas_h: int = 720,
    canvas_w: int = 540,
    fill_frac: float = 0.88,
    view_axis: str = "Y",
    mirror_x: bool = False,
) -> Dict[str, Any]:
    """
    Rasterize the exact mathematical orthographic front silhouette of ANY `.stl` onto
    `(canvas_h, canvas_w)` in ~30–50ms. Preserves 100% of internal voids/cutouts with
    zero perspective distortion or shadow artifacts.
    """
    mesh = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)

    if view_axis.upper() == "Y":
        ux, uz = verts[:, 0], verts[:, 2]
    elif view_axis.upper() == "X":
        ux, uz = verts[:, 1], verts[:, 2]
    else:
        ux, uz = verts[:, 0], verts[:, 1]

    if mirror_x:
        ux = -ux

    xmin, xmax = float(ux.min()), float(ux.max())
    zmin, zmax = float(uz.min()), float(uz.max())
    bw = max(1e-6, xmax - xmin)
    bh = max(1e-6, zmax - zmin)

    target_h = float(canvas_h) * fill_frac
    target_w_max = float(canvas_w) * 0.90
    scale = min(target_h / bh, target_w_max / bw)
    nw = bw * scale
    nh = bh * scale
    ox = 0.5 * (canvas_w - nw)
    oy = 0.5 * (canvas_h - nh)

    # Map world (ux, uz) -> image (px, py) with Z+ pointing UP (py=0 at top!)
    px = np.round((ux - xmin) * scale + ox).astype(np.int32)
    py = np.round((zmax - uz) * scale + oy).astype(np.int32)
    pts2d = np.stack([px, py], axis=1)  # (V, 2)
    tris2d = pts2d[faces]  # (F, 3, 2)

    # Filter out back-facing / sub-pixel degenerate projected triangles, then rasterize
    # individually via `fillConvexPoly` (NEVER batch `fillPoly`, which uses even-odd XOR
    # across overlapping front/back triangles and falsely cancels solid interiors!).
    dx1 = tris2d[:, 1, 0] - tris2d[:, 0, 0]
    dy1 = tris2d[:, 1, 1] - tris2d[:, 0, 1]
    dx2 = tris2d[:, 2, 0] - tris2d[:, 0, 0]
    dy2 = tris2d[:, 2, 1] - tris2d[:, 0, 1]
    cross_z = dx1 * dy2 - dy1 * dx2
    # Keep front-facing projected triangles (plus any triangles if mesh winding is flipped)
    pos = cross_z > 0
    neg = cross_z < 0
    keep = pos if pos.sum() >= neg.sum() else neg
    tris_keep = tris2d[keep]

    mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    for tri in tris_keep:
        cv2.fillConvexPoly(mask, tri, 255)

    outer_mask = (ndimage.binary_fill_holes(mask > 0).astype(np.uint8)) * 255
    void_mask = cv2.bitwise_and(outer_mask, cv2.bitwise_not(mask))

    return {
        "true_mask": mask,
        "outer_mask": outer_mask,
        "void_mask": void_mask,
        "info": {
            "scale": float(scale),
            "aspect": float(bw / bh),
            "bbox_w_mm": float(bw),
            "bbox_h_mm": float(bh),
            "norm_w": float(nw),
            "norm_h": float(nh),
            "ox": float(ox),
            "oy": float(oy),
        },
    }


def compute_relief_contrast(clay_img_path: Path) -> float:
    """
    Measure 3D surface shading crispness / relief depth inside a studio render (e.g. Honest Matte Clay).
    Higher = crisper carved ridges, bevels, grooves, weaves, scales; lower = smooth/melted blob.
    """
    im = Image.open(clay_img_path).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    h, w, _ = arr.shape
    # If this is a 3-panel audit sheet (w > 1.5*h), crop the middle panel (Honest Matte Clay)!
    if w > int(h * 1.5):
        pw = w // 3
        arr = arr[36:, pw : 2 * pw, :]

    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY).astype(np.float32)
    # Detect foreground pixels inside clay panel (exclude bright/dark studio background)
    b = max(6, min(gray.shape) // 30)
    bg_val = float(np.median(np.concatenate([gray[:b, :].ravel(), gray[:, :b].ravel(), gray[:, -b:].ravel()])))
    fg = np.abs(gray - bg_val) > 10.0
    if fg.sum() < 200:
        return 0.0

    # Erode silhouette boundary by 4px so we measure INTERNAL 3D sculptural relief, NOT the outer outline!
    fg_inner = cv2.erode(fg.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
    if fg_inner.sum() < 100:
        fg_inner = fg

    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = np.sqrt(gx * gx + gy * gy)
    # Use 80th percentile + mean gradient energy inside interior mask (robust to scale)
    vals = grad_mag[fg_inner]
    score = float(0.65 * np.mean(vals) + 0.35 * np.percentile(vals, 85))
    return round(score, 2)


def _sample_width_and_center_profile(mask_u8: np.ndarray, n_stations: int = 40) -> Dict[str, np.ndarray]:
    """Sample width(z), x_left(z), x_right(z), center_x(z) along normalized height z in [0=bottom..1=top]."""
    ys, xs = np.where(mask_u8 > 0)
    h, w = mask_u8.shape
    if len(ys) == 0:
        z = np.zeros(n_stations, dtype=np.float32)
        return {"widths": z, "centers": z, "x_left": z, "x_right": z, "y_rows": np.zeros(n_stations, dtype=np.int32)}

    y_top, y_bot = int(ys.min()), int(ys.max())
    bh = max(1, y_bot - y_top)
    cx_ref = 0.5 * (float(xs.min()) + float(xs.max()))

    widths = np.zeros(n_stations, dtype=np.float32)
    centers = np.zeros(n_stations, dtype=np.float32)
    x_left = np.zeros(n_stations, dtype=np.float32)
    x_right = np.zeros(n_stations, dtype=np.float32)
    y_rows = np.zeros(n_stations, dtype=np.int32)

    for i in range(n_stations):
        t = i / float(max(1, n_stations - 1))  # 0 = bottom (pommel), 1 = top (tip)
        y = int(round(y_bot - t * bh))
        y0 = max(0, y - 2)
        y1 = min(h, y + 3)
        band = mask_u8[y0:y1, :]
        cols = np.where(band > 0)[1]
        y_rows[i] = y
        if len(cols) > 0:
            xl = float(cols.min())
            xr = float(cols.max())
            widths[i] = (xr - xl) / float(bh)
            centers[i] = (0.5 * (xl + xr) - cx_ref) / float(bh)
            x_left[i] = (xl - cx_ref) / float(bh)
            x_right[i] = (xr - cx_ref) / float(bh)
    return {"widths": widths, "centers": centers, "x_left": x_left, "x_right": x_right, "y_rows": y_rows}


def _symmetric_chamfer_pct(mask_a: np.ndarray, mask_b: np.ndarray, norm_h: float) -> float:
    """Symmetric boundary Chamfer distance expressed as % of normalized object height."""
    ea = cv2.Canny(mask_a, 50, 150)
    eb = cv2.Canny(mask_b, 50, 150)
    if ea.sum() == 0 or eb.sum() == 0:
        return 100.0
    dt_a = cv2.distanceTransform(cv2.bitwise_not(ea), cv2.DIST_L2, 3)
    dt_b = cv2.distanceTransform(cv2.bitwise_not(eb), cv2.DIST_L2, 3)
    d_ab = float(dt_b[ea > 0].mean())
    d_ba = float(dt_a[eb > 0].mean())
    return round(100.0 * 0.5 * (d_ab + d_ba) / max(1.0, norm_h), 3)


def _best_aligned_cad_mask(
    c_true: np.ndarray,
    c_outer: np.ndarray,
    stl_path: Path,
    canvas_h: int,
    canvas_w: int,
    view_axis: str = "Y",
    allow_mirror_x: bool = True,
) -> Tuple[Dict[str, Any], int]:
    """
    Rasterize STL (testing mirror_x=False/True if asymmetric so we don't penalize left-vs-right
    facing axe/kukri renders!) and perform fine horizontal shift alignment (+/- 28px) to maximize
    outer IoU while keeping vertical tip-to-base scale locked!
    """
    candidates = [False, True] if allow_mirror_x else [False]
    best_res = None
    best_iou = -1.0
    best_dx = 0
    for mir in candidates:
        cad = rasterize_stl_front_mask(
            stl_path, canvas_h=canvas_h, canvas_w=canvas_w, view_axis=view_axis, mirror_x=mir
        )
        # Coarse + fine X shift search to align main shaft/centerline cleanly
        for dx in range(-32, 33, 4):
            shifted = np.roll(cad["outer_mask"], dx, axis=1)
            inter = np.logical_and(c_outer > 0, shifted > 0).sum()
            union = np.logical_or(c_outer > 0, shifted > 0).sum()
            iou = float(inter) / max(1.0, float(union))
            if iou > best_iou:
                best_iou = iou
                best_res = cad
                best_dx = dx
                best_mir = mir

    # Fine +/-3px refinement around best_dx
    cad = best_res
    assert cad is not None
    fine_dx = best_dx
    for dx in range(best_dx - 3, best_dx + 4):
        shifted = np.roll(cad["outer_mask"], dx, axis=1)
        inter = np.logical_and(c_outer > 0, shifted > 0).sum()
        union = np.logical_or(c_outer > 0, shifted > 0).sum()
        iou = float(inter) / max(1.0, float(union))
        if iou > best_iou:
            best_iou = iou
            fine_dx = dx

    if fine_dx != 0:
        for k in ("true_mask", "outer_mask", "void_mask"):
            cad[k] = np.roll(cad[k], fine_dx, axis=1)
    cad["info"]["dx_px"] = int(fine_dx)
    cad["info"]["mirrored_x"] = bool(best_mir)
    return cad, fine_dx


def _render_diff_diagnostic_image(
    concept_res: Dict[str, Any],
    cad_res: Dict[str, Any],
    metrics: Dict[str, Any],
    c_prof: Dict[str, np.ndarray],
    m_prof: Dict[str, np.ndarray],
    out_path: Path,
    title: str = "",
) -> Path:
    """
    Create a crisp 2-panel diagnostic visual:
      Left : Red/Blue/Green/Yellow Error Map over dimmed Concept
      Right: 40-Station Width-Profile & Centerline Plot (Concept White vs CAD Cyan)
    """
    c_true = concept_res["true_mask"] > 0
    c_void = concept_res["void_mask"] > 0
    m_true = cad_res["true_mask"] > 0
    rgb_bg = concept_res["rgb_norm"]
    h, w = c_true.shape

    # Left panel: dimmed concept + crisp error overlay
    overlay = (rgb_bg.astype(np.float32) * 0.32).astype(np.uint8)
    matched = c_true & m_true
    missing = c_true & (~m_true)            # Concept has mass, CAD lacks -> RED
    void_filled = c_void & m_true           # Concept is open cutout, CAD left solid -> YELLOW
    excess = (~c_true) & (~c_void) & m_true # CAD has extra mass outside concept -> BLUE

    overlay[matched] = (overlay[matched] * 0.35 + np.array([45, 200, 105]) * 0.65).astype(np.uint8)
    overlay[missing] = (overlay[missing] * 0.20 + np.array([245, 58, 58]) * 0.80).astype(np.uint8)
    overlay[excess] = (overlay[excess] * 0.20 + np.array([58, 145, 255]) * 0.80).astype(np.uint8)
    overlay[void_filled] = (overlay[void_filled] * 0.15 + np.array([255, 210, 40]) * 0.85).astype(np.uint8)

    # Draw subtle crisp white target outline
    c_edge = cv2.Canny(concept_res["true_mask"], 50, 150) > 0
    overlay[c_edge] = np.array([245, 245, 245], dtype=np.uint8)

    # Right panel: Width-profile & regional error chart
    pw = 360
    hdr_h = 54
    ftr_h = 46
    sheet = Image.new("RGB", (w + pw, h + hdr_h + ftr_h), (14, 17, 23))
    sheet.paste(Image.fromarray(overlay), (0, hdr_h))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_font(17)
    f_sub = _load_font(14)
    f_sm = _load_font(12)

    # Header metrics banner
    hdr_txt = title if title else "AUTOLAB VISUAL DIFF"
    draw.text((12, 8), hdr_txt, fill=(248, 224, 156), font=f_title)
    m_line = (
        f"Sil-IoU: {metrics['silhouette_iou']:.1f}% | Outer-IoU: {metrics['outer_envelope_iou']:.1f}% | "
        f"Chamfer: {metrics['chamfer_dist_pct']:.2f}% | W-MAE: {metrics['width_profile_mae']:.3f} | "
        f"CV-Score: {metrics['composite_cv_score']:.1f}/100"
    )
    draw.text((12, 31), m_line, fill=(195, 212, 235), font=f_sub)

    # Quarter height guide lines on overlay
    oy = int(round(concept_res["info"]["oy"]))
    nh = int(round(concept_res["info"]["norm_h"]))
    for q, qlbl in [(0.25, "Q1"), (0.50, "Q2"), (0.75, "Q3")]:
        yq = hdr_h + oy + int(round((1.0 - q) * nh))
        draw.line([(0, yq), (w, yq)], fill=(95, 105, 120), width=1)
        draw.text((6, yq - 14), f"{int(q*100)}%", fill=(180, 190, 205), font=f_sm)

    # Divider between left overlay and right width chart
    draw.line([(w, hdr_h), (w, hdr_h + h)], fill=(55, 65, 82), width=2)

    # Draw width profile chart on right panel
    x0_plot = w + 36
    x1_plot = w + pw - 22
    plot_w = x1_plot - x0_plot
    max_w = max(0.30, float(max(c_prof["widths"].max(), m_prof["widths"].max())) * 1.12)

    draw.text((x0_plot, hdr_h + 10), "WIDTH PROFILE W(z)  [White=Target | Cyan=CAD]", fill=(220, 230, 245), font=f_sm)

    # Grid lines
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        xg = x0_plot + int(round(frac * plot_w))
        draw.line([(xg, hdr_h + 32), (xg, hdr_h + h - 18)], fill=(30, 37, 48), width=1)

    pts_c, pts_m = [], []
    n_st = len(c_prof["widths"])
    for i in range(n_st):
        yy = hdr_h + int(c_prof["y_rows"][i])
        xc = x0_plot + int(round((float(c_prof["widths"][i]) / max_w) * plot_w))
        xm = x0_plot + int(round((float(m_prof["widths"][i]) / max_w) * plot_w))
        pts_c.append((xc, yy))
        pts_m.append((xm, yy))
        # Shade horizontal gap red (too narrow) or blue (too wide)
        if abs(xm - xc) >= 2:
            col = (195, 55, 55) if xm < xc else (55, 130, 235)
            draw.line([(min(xc, xm), yy), (max(xc, xm), yy)], fill=col, width=3)

    if len(pts_c) >= 2:
        draw.line(pts_c, fill=(245, 245, 245), width=3)
        draw.line(pts_m, fill=(65, 225, 245), width=3)

    # Regional bias callouts inside chart
    bands = metrics["regional_width_bias"]
    band_labels = [
        ("Q4_Top_75_100", 0.875),
        ("Q3_UpperMid_50_75", 0.625),
        ("Q2_LowerMid_25_50", 0.375),
        ("Q1_Bottom_0_25", 0.125),
    ]
    for bkey, zf in band_labels:
        by = hdr_h + oy + int(round((1.0 - zf) * nh))
        bias = bands[bkey]
        tag = f"{bkey[:2]}: {'+' if bias >= 0 else ''}{bias*100:.1f}%W"
        bcol = (120, 230, 150) if abs(bias) < 0.025 else ((255, 110, 110) if bias < 0 else (110, 180, 255))
        draw.text((x1_plot - 102, by - 7), tag, fill=bcol, font=f_sm)

    # Footer Legend
    fy = hdr_h + h + 14
    legend_items = [
        ((45, 200, 105), "GREEN = Match"),
        ((245, 58, 58), "RED = Missing Mass (add!)"),
        ((58, 145, 255), "BLUE = Excess Mass (trim!)"),
        ((255, 210, 40), "YELLOW = Filled Void (cut out!)"),
    ]
    lx = 14
    for col, txt in legend_items:
        draw.rectangle([lx, fy, lx + 16, fy + 16], fill=col)
        draw.text((lx + 22, fy + 1), txt, fill=(225, 232, 242), font=f_sm)
        lx += 215

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def compare_stl_to_concept(
    stl_path: Path,
    concept_img_path: Path,
    flip_v: bool = False,
    clay_render_path: Optional[Path] = None,
    out_diff_img: Optional[Path] = None,
    title: str = "",
    view_axis: str = "Y",
    allow_mirror_x: bool = True,
) -> Dict[str, Any]:
    """
    Full objective Computer Vision audit of an STL against its Target Concept Render.
    Zero API quota, deterministic, un-gameable!
    """
    canvas_h, canvas_w = 720, 540
    c_res = extract_concept_mask(concept_img_path, flip_v=flip_v, canvas_h=canvas_h, canvas_w=canvas_w)
    m_res, _ = _best_aligned_cad_mask(
        c_res["true_mask"],
        c_res["outer_mask"],
        stl_path,
        canvas_h=canvas_h,
        canvas_w=canvas_w,
        view_axis=view_axis,
        allow_mirror_x=allow_mirror_x,
    )

    ct = c_res["true_mask"] > 0
    mt = m_res["true_mask"] > 0
    co = c_res["outer_mask"] > 0
    mo = m_res["outer_mask"] > 0
    cv_m = c_res["void_mask"] > 0
    mv_m = m_res["void_mask"] > 0

    sil_iou = 100.0 * float((ct & mt).sum()) / max(1.0, float((ct | mt).sum()))
    outer_iou = 100.0 * float((co & mo).sum()) / max(1.0, float((co | mo).sum()))

    # Void / Negative space fidelity
    c_void_ratio = float(cv_m.sum()) / max(1.0, float(co.sum()))
    m_void_ratio = float(mv_m.sum()) / max(1.0, float(mo.sum()))
    if cv_m.sum() > 80 or mv_m.sum() > 80:
        void_iou = 100.0 * float((cv_m & mv_m).sum()) / max(1.0, float((cv_m | mv_m).sum()))
        # Also measure ratio closeness in case cutouts are shifted slightly
        ratio_sim = 100.0 * max(0.0, 1.0 - abs(c_void_ratio - m_void_ratio) / max(0.05, c_void_ratio + m_void_ratio))
        void_match = 0.65 * void_iou + 0.35 * ratio_sim
    else:
        void_iou = 100.0
        void_match = 100.0

    # Mass error breakdown (% of union)
    union_px = max(1.0, float((ct | mt).sum()))
    missing_pct = 100.0 * float((ct & (~mt)).sum()) / union_px
    excess_pct = 100.0 * float(((~ct) & mt).sum()) / union_px
    void_filled_pct = 100.0 * float((cv_m & mt).sum()) / max(1.0, float(co.sum()))

    # 40-station width & centerline error
    c_prof = _sample_width_and_center_profile(c_res["outer_mask"], n_stations=40)
    m_prof = _sample_width_and_center_profile(m_res["outer_mask"], n_stations=40)
    w_diff = m_prof["widths"] - c_prof["widths"]
    w_mae = float(np.mean(np.abs(w_diff)))
    c_mae = float(np.mean(np.abs(m_prof["centers"] - c_prof["centers"])))

    regional_bias = {
        "Q1_Bottom_0_25": round(float(np.mean(w_diff[0:10])), 4),
        "Q2_LowerMid_25_50": round(float(np.mean(w_diff[10:20])), 4),
        "Q3_UpperMid_50_75": round(float(np.mean(w_diff[20:30])), 4),
        "Q4_Top_75_100": round(float(np.mean(w_diff[30:40])), 4),
    }
    regional_mae = {
        "Q1_Bottom_0_25": round(float(np.mean(np.abs(w_diff[0:10]))), 4),
        "Q2_LowerMid_25_50": round(float(np.mean(np.abs(w_diff[10:20]))), 4),
        "Q3_UpperMid_50_75": round(float(np.mean(np.abs(w_diff[20:30]))), 4),
        "Q4_Top_75_100": round(float(np.mean(np.abs(w_diff[30:40]))), 4),
    }

    chamfer_pct = _symmetric_chamfer_pct(c_res["true_mask"], m_res["true_mask"], c_res["info"]["norm_h"])

    asp_c = float(c_res["info"]["aspect"])
    asp_m = float(m_res["info"]["aspect"])
    asp_err_pct = 100.0 * abs(asp_m - asp_c) / max(1e-4, asp_c)

    # Deterministic composite CV score (0–100)
    chamfer_score = max(0.0, 100.0 - chamfer_pct * 16.0)
    width_score = max(0.0, 100.0 - w_mae * 950.0)
    composite_cv = (
        0.42 * sil_iou
        + 0.22 * outer_iou
        + 0.16 * chamfer_score
        + 0.12 * width_score
        + 0.08 * void_match
    )

    relief = compute_relief_contrast(clay_render_path) if (clay_render_path and Path(clay_render_path).is_file()) else None

    metrics: Dict[str, Any] = {
        "silhouette_iou": round(sil_iou, 2),
        "outer_envelope_iou": round(outer_iou, 2),
        "void_match_score": round(void_match, 2),
        "void_ratio_concept": round(c_void_ratio, 4),
        "void_ratio_cad": round(m_void_ratio, 4),
        "void_filled_pct": round(void_filled_pct, 2),
        "missing_mass_pct": round(missing_pct, 2),
        "excess_mass_pct": round(excess_pct, 2),
        "width_profile_mae": round(w_mae, 4),
        "centerline_mae": round(c_mae, 4),
        "regional_width_bias": regional_bias,
        "regional_width_mae": regional_mae,
        "chamfer_dist_pct": round(chamfer_pct, 3),
        "aspect_concept": round(asp_c, 3),
        "aspect_cad": round(asp_m, 3),
        "aspect_err_pct": round(asp_err_pct, 1),
        "composite_cv_score": round(composite_cv, 2),
        "relief_contrast": relief,
        "mirrored_x": bool(m_res["info"].get("mirrored_x", False)),
    }

    if out_diff_img is not None:
        _render_diff_diagnostic_image(c_res, m_res, metrics, c_prof, m_prof, Path(out_diff_img), title=title)
        metrics["diff_image"] = str(out_diff_img)

    return metrics


def extract_concept_blueprint(
    concept_img_path: Path,
    target_height_mm: float = 400.0,
    flip_v: bool = False,
    n_stations: int = 41,
    out_json: Optional[Path] = None,
    out_preview_img: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Auto-extract a clean, parametric geometric blueprint directly from ANY Target Concept image!
    Gives programmatic CAD builders exact measured outer curves, asymmetric bends, peak widths,
    and open cutout/void zones in millimeters instead of guessing proportions by eye.
    """
    c_res = extract_concept_mask(concept_img_path, flip_v=flip_v, canvas_h=720, canvas_w=540)
    outer = c_res["outer_mask"]
    true_m = c_res["true_mask"]
    void_m = c_res["void_mask"]

    ys, xs = np.where(outer > 0)
    y_top, y_bot = int(ys.min()), int(ys.max())
    x_min, x_max = int(xs.min()), int(xs.max())
    bh_px = max(1, y_bot - y_top)
    bw_px = max(1, x_max - x_min)
    mm_per_px = float(target_height_mm) / float(bh_px)
    # Use the median shaft centerline of the bottom 30% OR overall bounding box center
    # (for symmetric daggers they match; for asymmetric axes, bottom-30% is the haft axis!)
    haft_ys = np.where(outer[y_bot - int(0.30 * bh_px) : y_bot + 1, :] > 0)
    if len(haft_ys[1]) > 20:
        x_axis_px = float(np.median(haft_ys[1]))
    else:
        x_axis_px = 0.5 * (x_min + x_max)

    stations: List[Dict[str, Any]] = []
    peak_w = 0.0
    peak_z = 0.5
    for i in range(n_stations):
        zf = i / float(max(1, n_stations - 1))
        y = int(round(y_bot - zf * bh_px))
        y0, y1 = max(0, y - 1), min(outer.shape[0], y + 2)
        row_o = outer[y0:y1, :].max(axis=0) > 0
        row_t = true_m[y0:y1, :].max(axis=0) > 0
        cols_o = np.where(row_o)[0]
        if len(cols_o) == 0:
            stations.append({"z_frac": round(zf, 4), "z_mm": round(zf * target_height_mm, 1), "width_mm": 0.0, "x_left_mm": 0.0, "x_right_mm": 0.0, "center_x_mm": 0.0, "spans_mm": []})
            continue
        xl_mm = (float(cols_o.min()) - x_axis_px) * mm_per_px
        xr_mm = (float(cols_o.max()) - x_axis_px) * mm_per_px
        w_mm = xr_mm - xl_mm
        if w_mm > peak_w:
            peak_w = w_mm
            peak_z = zf

        # Multi-span horizontal segments on true_m (reveals open ribs / windows / dual branches!)
        padded = np.concatenate([[0], row_t.astype(np.int8), [0]])
        diffs = np.diff(padded)
        starts = np.where(diffs == 1)[0]
        ends = np.where(diffs == -1)[0]
        spans = []
        for s, e in zip(starts, ends):
            if (e - s) * mm_per_px >= 1.5:
                spans.append([round((float(s) - x_axis_px) * mm_per_px, 1), round((float(e) - x_axis_px) * mm_per_px, 1)])

        stations.append({
            "z_frac": round(zf, 4),
            "z_mm": round(zf * target_height_mm, 1),
            "width_mm": round(w_mm, 1),
            "x_left_mm": round(xl_mm, 1),
            "x_right_mm": round(xr_mm, 1),
            "center_x_mm": round(0.5 * (xl_mm + xr_mm), 1),
            "spans_mm": spans,
        })

    # Detect distinct internal void bounding boxes in mm
    nv, lv, sv, _ = cv2.connectedComponentsWithStats(void_m, connectivity=8)
    void_boxes = []
    for lbl in range(1, nv):
        area_px = int(sv[lbl, cv2.CC_STAT_AREA])
        if area_px < 40:
            continue
        vx = int(sv[lbl, cv2.CC_STAT_LEFT])
        vy = int(sv[lbl, cv2.CC_STAT_TOP])
        vw = int(sv[lbl, cv2.CC_STAT_WIDTH])
        vh = int(sv[lbl, cv2.CC_STAT_HEIGHT])
        z0_mm = (y_bot - (vy + vh)) * mm_per_px
        z1_mm = (y_bot - vy) * mm_per_px
        x0_mm = (vx - x_axis_px) * mm_per_px
        x1_mm = (vx + vw - x_axis_px) * mm_per_px
        void_boxes.append({
            "z_min_mm": round(z0_mm, 1),
            "z_max_mm": round(z1_mm, 1),
            "x_min_mm": round(x0_mm, 1),
            "x_max_mm": round(x1_mm, 1),
            "width_mm": round(vw * mm_per_px, 1),
            "height_mm": round(vh * mm_per_px, 1),
            "area_mm2": round(area_px * mm_per_px * mm_per_px, 1),
        })
    void_boxes.sort(key=lambda d: d["area_mm2"], reverse=True)

    bp = {
        "concept_path": str(concept_img_path),
        "target_height_mm": round(float(target_height_mm), 1),
        "target_width_mm": round(float(bw_px * mm_per_px), 1),
        "aspect_ratio": round(float(bw_px) / float(bh_px), 4),
        "peak_width_mm": round(peak_w, 1),
        "peak_width_z_frac": round(peak_z, 3),
        "peak_width_z_mm": round(peak_z * target_height_mm, 1),
        "void_ratio": round(float((void_m > 0).sum()) / max(1.0, float((outer > 0).sum())), 4),
        "void_boxes": void_boxes[:12],
        "stations": stations,
    }

    if out_json is not None:
        out_json = Path(out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(bp, indent=2), encoding="utf-8")

    if out_preview_img is not None:
        vis = c_res["rgb_norm"].copy()
        edge = cv2.Canny(true_m, 50, 150) > 0
        vis[edge] = np.array([75, 255, 130], dtype=np.uint8)
        vis[void_m > 0] = (vis[void_m > 0] * 0.4 + np.array([255, 210, 45]) * 0.6).astype(np.uint8)
        im_v = Image.fromarray(vis)
        dr = ImageDraw.Draw(im_v)
        # Draw extracted haft/reference vertical axis
        dr.line([(int(round(x_axis_px)), y_top), (int(round(x_axis_px)), y_bot)], fill=(90, 190, 255), width=1)
        out_preview_img = Path(out_preview_img)
        out_preview_img.parent.mkdir(parents=True, exist_ok=True)
        im_v.save(out_preview_img, quality=92)

    return bp
