"""
Spotlight-Proof Concept Silhouette & Void Extraction (`cosplaydad.cad.concept_mask`)
====================================================================================
Shared computer-vision segmentation engine living in the lower `cosplaydad.cad`
layer so both CAD builders (`local_3d_sculpt`, `ortho_sculpt`, `image_relief`)
and AutoLab visual verification (`vision_diff`, `interior_diff`) share the
exact same mask/void extraction with zero upward layer inversions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage


def _estimate_border_background_field(rgb: np.ndarray, border_px: int = 14) -> Tuple[np.ndarray, np.ndarray]:
    """
    Estimate a smooth 2D background color field from all 4 image edges so studio
    radial gradients or subtle floor vignetting don't corrupt silhouette extraction.
    Returns `(bg_field_float32, border_lab_median)`.
    """
    h, w, _ = rgb.shape
    b = max(4, min(border_px, min(h, w) // 12))
    top_row = np.median(rgb[:b, :, :], axis=0)
    bot_row = np.median(rgb[-b:, :, :], axis=0)
    left_col = np.median(rgb[:, :b, :], axis=1)
    right_col = np.median(rgb[:, -b:, :], axis=1)

    ty = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    tx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    vert_field = (1.0 - ty) * top_row[None, :, :] + ty * bot_row[None, :, :]
    horiz_field = (1.0 - tx) * left_col[:, None, :] + tx * right_col[:, None, :]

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
    Preserves true X:Z aspect ratio ruthlessly so proportion errors are never hidden.
    """
    ys, xs = np.where(mask_u8 > 0)
    if len(ys) == 0:
        empty = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
        empty_rgb = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8) if rgb_opt is not None else None
        return empty, empty_rgb, {
            "scale": 1.0,
            "aspect": 0.0,
            "bbox_w": 0.0,
            "bbox_h": 0.0,
            "norm_w": 0.0,
            "norm_h": 0.0,
            "ox": 0.0,
            "oy": 0.0,
        }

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
    to known smooth background pixels `bg_mask`.
    """
    h, w, c = img_f32.shape
    ys, xs = np.where(bg_mask)
    if len(ys) < 60:
        med = np.median(img_f32.reshape(-1, c), axis=0)
        return np.broadcast_to(med[None, None, :], (h, w, c)).astype(np.float32).copy()

    step = max(1, len(ys) // 6000)
    ys_s = (ys[::step].astype(np.float64) / max(1.0, h - 1)) * 2.0 - 1.0
    xs_s = (xs[::step].astype(np.float64) / max(1.0, w - 1)) * 2.0 - 1.0
    A = np.stack([np.ones_like(xs_s), xs_s, ys_s, xs_s * xs_s, xs_s * ys_s, ys_s * ys_s], axis=1)
    Y = img_f32[ys[::step], xs[::step], :].astype(np.float64)
    coeffs, _, _, _ = np.linalg.lstsq(A, Y, rcond=None)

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
    Spotlight-proof background detector: flood-fills from all 4 image edges across
    low-gradient, low-texture pixels right up to the object's true outer edge.
    """
    h, w, _ = rgb.shape
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    grad_sq = np.zeros((h, w), dtype=np.float32)
    weights = (1.0, 0.75, 0.75)
    for ch, wt in enumerate(weights):
        gx = cv2.Scharr(lab[:, :, ch], cv2.CV_32F, 1, 0) / 16.0
        gy = cv2.Scharr(lab[:, :, ch], cv2.CV_32F, 0, 1) / 16.0
        grad_sq += (wt * wt) * (gx * gx + gy * gy)
    grad = np.sqrt(grad_sq)

    l_ch = lab[:, :, 0]
    m1 = cv2.boxFilter(l_ch, cv2.CV_32F, (5, 5))
    m2 = cv2.boxFilter(l_ch * l_ch, cv2.CV_32F, (5, 5))
    l_std = np.sqrt(np.maximum(0.0, m2 - m1 * m1))

    b = max(6, min(h, w) // 50)
    b_grad = np.concatenate([grad[:b, :].ravel(), grad[-b:, :].ravel(), grad[:, :b].ravel(), grad[:, -b:].ravel()])
    b_std = np.concatenate([l_std[:b, :].ravel(), l_std[-b:, :].ravel(), l_std[:, :b].ravel(), l_std[:, -b:].ravel()])
    g_thr = max(3.2, float(np.percentile(b_grad, 97)) * 1.85 + 1.2)
    s_thr = max(1.9, float(np.percentile(b_std, 97)) * 1.85 + 0.9)

    edge_barrier = (grad > g_thr) | (l_std > s_thr)
    edge_barrier_u8 = cv2.dilate(edge_barrier.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    passable = (edge_barrier_u8 == 0).astype(np.uint8)

    _, labels = cv2.connectedComponents(passable, connectivity=4)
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
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)

    bg_flood, grad = _border_smooth_floodfill_bg(rgb)

    bg_lab_quad = _fit_quadratic_bg_field(lab, bg_flood)
    dlab = lab - bg_lab_quad
    poly_dist = np.sqrt((dlab[:, :, 0] * 1.15) ** 2 + dlab[:, :, 1] ** 2 + dlab[:, :, 2] ** 2)

    bg_vals = poly_dist[bg_flood]
    bg_p95 = float(np.percentile(bg_vals, 95)) if len(bg_vals) > 100 else 8.0
    bg_p99 = float(np.percentile(bg_vals, 99)) if len(bg_vals) > 100 else 12.0

    fg_init = ~bg_flood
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

    bg_cov = float(bg_flood.mean())
    if bg_cov < 0.35:
        thresh_fb = max(14.0, bg_p99 * 1.2 + 4.0)
        main_fg = (poly_dist > thresh_fb).astype(np.uint8) * 255
        n2, l2, s2, _ = cv2.connectedComponentsWithStats(main_fg, connectivity=8)
        if n2 > 1:
            m2 = 1 + int(np.argmax(s2[1:, cv2.CC_STAT_AREA]))
            main_fg = (l2 == m2).astype(np.uint8) * 255
    else:
        k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        eroded_fg = cv2.erode(main_fg, k3, iterations=1)
        rim = (main_fg > 0) & (eroded_fg == 0)
        keep_rim = rim & ((poly_dist > max(6.0, bg_p95 * 1.15)) | (grad > 4.5))
        main_fg = np.where((eroded_fg > 0) | keep_rim, 255, 0).astype(np.uint8)

    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    main_closed = cv2.morphologyEx(main_fg, cv2.MORPH_CLOSE, k3, iterations=1)
    outer_raw = (ndimage.binary_fill_holes(main_closed > 0).astype(np.uint8)) * 255

    l_ch = lab[:, :, 0]
    m1 = cv2.boxFilter(l_ch, cv2.CV_32F, (3, 3))
    m2 = cv2.boxFilter(l_ch * l_ch, cv2.CV_32F, (3, 3))
    l_std3 = np.sqrt(np.maximum(0.0, m2 - m1 * m1))

    void_color_match = poly_dist < max(8.5, bg_p95 * 1.25 + 1.5)
    inner_core = cv2.erode(outer_raw, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    internal_void_cand = inner_core & void_color_match & (grad < 4.5) & (l_std3 < 2.6)

    nv, lv, sv, _ = cv2.connectedComponentsWithStats(internal_void_cand.astype(np.uint8) * 255, connectivity=8)
    clean_voids = np.zeros_like(outer_raw)
    for lbl in range(1, nv):
        if sv[lbl, cv2.CC_STAT_AREA] >= 36:
            clean_voids[lv == lbl] = 255

    true_raw = cv2.bitwise_and(outer_raw, cv2.bitwise_not(clean_voids))

    outer_norm, rgb_norm, info = _normalize_mask_to_canvas(
        outer_raw, canvas_h=canvas_h, canvas_w=canvas_w, rgb_opt=rgb
    )
    ys, xs = np.where(outer_raw > 0)
    true_norm = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    void_norm = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    if len(ys) > 0:
        y0, y1 = int(ys.min()), int(ys.max())
        x0, x1 = int(xs.min()), int(xs.max())
        nw, nh = int(round(info.get("norm_w", 0))), int(round(info.get("norm_h", 0)))
        ox, oy = int(round(info.get("ox", 0))), int(round(info.get("oy", 0)))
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
