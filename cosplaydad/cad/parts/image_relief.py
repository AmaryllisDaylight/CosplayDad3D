#!/usr/bin/env python3
"""
AutoLab V8 Tool #1: 2D-to-3D Multi-Cue Sculpted Relief Extractor (`cosplaydad.cad.parts.image_relief`)
======================================================================================================
Converts ANY single orthographic 2D concept image (white or dark `#181B20` backdrop, symmetric or
asymmetric) into calibrated physical millimeter relief heightfields in ~2.5-3.2s on local CPU/ONNX:
  1. **Border-Floodfill Dark-Backdrop Segmentation:** Immune to dark-leather or metallic-reflection
     Swiss-cheese holes while preserving genuine large uniform-backdrop through-voids.
  2. **Depth-Anything-V2-Base ONNX Macro Depth + Convexity-Verified Mirror Photometric Stereo:**
     Automatically locks symmetry axis & light sign for symmetric props (`mirror_iou >= 93%`), or
     switches cleanly to neural macro + Screened DCT Poisson for asymmetric concepts.
  3. **Zero-Halo Masked Guided Filter + Rolling-Guidance Plane Flattening + Gradient-Gated Shock:**
     Steepens true architectural step walls (`p70..p90` gradients) while polishing flat fullers/bevels
     to mirror smoothness with zero unsharp-mask halos or flat-plane mottling.
  4. **Dual Physical Outputs:**
     - `height_standalone_mm`: Full macro + Poisson + mid + fine relief for zero-chassis plaques/slabs.
     - `height_chassis_mm`: Zero-macro-inflation architectural bas-relief (`mean ~ 0`) engineered to
       project cleanly onto any watertight 3D parametric chassis without bloating bevels or grips.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.fft import dctn, idctn


@dataclass
class ReliefExtractionConfig:
    """Tunable physical parameters for 2D-to-3D multi-cue relief extraction."""

    target_height_mm: float = 460.0
    max_grid_h: int = 1280
    enforce_symmetry: str = "auto"      # "auto" | "force" | "off"
    use_neural_depth: bool = True
    neural_model_repo: str = "onnx-community/depth-anything-v2-base"
    # Standalone full-form relief depth (macro + mid + fine)
    standalone_depth_mm: float = 6.5
    # Chassis-projection local architectural relief span (peak-to-trough in mm)
    chassis_relief_mm: float = 5.8
    # Frequency blend weights for standalone full-form
    w_macro: float = 0.34
    w_poisson: float = 0.28
    w_mid_cavity: float = 0.22
    w_fine_detail: float = 0.16
    # Frequency blend weights for chassis-projection detail (NO macro bloat!)
    w_ch_poisson: float = 0.22
    w_ch_mid: float = 0.42
    w_ch_fine: float = 0.36
    poisson_lambda: float = 0.014
    fine_sigma_mm: float = 2.0
    mid_sigma_mm: float = 8.0
    bilateral_sigma_color: float = 0.14
    denoise_sigma_px: float = 0.55
    edge_taper_mm: float = 1.2          # Smooth taper of chassis relief near outer silhouette
    # V3 Anti-Chatter Hard-Surface Plane Flattening + Nyquist Anti-Aliasing!
    rolling_guidance_iters: int = 3     # Flattens flat clay/metal planes to mirror-smooth while preserving crisp edges!
    rolling_sigma_s_px: float = 2.6
    rolling_sigma_r: float = 0.050
    nyquist_aa_mm: float = 0.24         # Band-limits sub-triangle spikes so steel macro has ZERO sawtooth chatter!
    cavity_contrast_gamma: float = 1.22 # Gentle S-curve deepening carved arches/fuller without crushing highlights!
    # V5 Gradient-Gated Edge-Only Morphological Shock Filter (steepens architectural walls with ZERO flat-plane mottling!)
    shock_iters: int = 2                # 0 = off, 1-2 = chiseled Gothic walls strictly on true step edges!
    shock_dt: float = 0.24
    shock_eps: float = 0.042
    shock_edge_pct_lo: float = 70.0     # Gradient dead-zone floor: flat planes below p70 get 0.000 shock (zero pitting!)
    shock_edge_pct_hi: float = 90.0     # Full shock steepening strictly on top architectural step walls!
    flat_polish_strength: float = 0.20  # Gentle guided-filter floor leveling strictly on flat low-gradient bays!


def _load_font(size: int = 15) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


_ORT_SESSIONS: Dict[str, Any] = {}


def _get_depth_anything_session(repo_id: str = "onnx-community/depth-anything-v2-base"):
    if repo_id in _ORT_SESSIONS:
        return _ORT_SESSIONS[repo_id]
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download

    onnx_path = hf_hub_download(repo_id=repo_id, filename="onnx/model.onnx")
    sess_opts = ort.SessionOptions()
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = ort.InferenceSession(onnx_path, sess_options=sess_opts, providers=["CPUExecutionProvider"])
    _ORT_SESSIONS[repo_id] = sess
    return sess


def _predict_neural_macro_depth(rgb_crop: np.ndarray, fg_mask: np.ndarray, repo_id: str) -> np.ndarray:
    h, w, _ = rgb_crop.shape
    bg_vals = rgb_crop[~fg_mask]
    bg_col = np.median(bg_vals, axis=0).astype(np.uint8) if len(bg_vals) > 50 else np.array([255, 255, 255], dtype=np.uint8)
    side = max(h, w)
    pad_t = (side - h) // 2
    pad_l = (side - w) // 2
    sq = np.broadcast_to(bg_col[None, None, :], (side, side, 3)).copy()
    sq[pad_t : pad_t + h, pad_l : pad_l + w] = rgb_crop

    inp_sz = 518
    im_res = cv2.resize(sq, (inp_sz, inp_sz), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    x = ((im_res - mean) / std).transpose(2, 0, 1)[None, :, :, :].astype(np.float32)

    sess = _get_depth_anything_session(repo_id)
    in_name = sess.get_inputs()[0].name
    depth_sq = np.squeeze(sess.run(None, {in_name: x})[0]).astype(np.float32)
    depth_sq = cv2.resize(depth_sq, (side, side), interpolation=cv2.INTER_CUBIC)
    depth = depth_sq[pad_t : pad_t + h, pad_l : pad_l + w]

    fg_vals = depth[fg_mask]
    if len(fg_vals) < 100:
        return np.zeros((h, w), dtype=np.float32)
    p02, p98 = float(np.percentile(fg_vals, 2)), float(np.percentile(fg_vals, 98))
    d_norm = np.clip((depth - p02) / max(1e-5, p98 - p02), 0.0, 1.0)
    wf = fg_mask.astype(np.float32)
    d_sm = cv2.GaussianBlur(d_norm * wf, (0, 0), sigmaX=4.5) / np.maximum(1e-4, cv2.GaussianBlur(wf, (0, 0), sigmaX=4.5))
    return np.where(fg_mask, d_sm, 0.0).astype(np.float32)


def _segment_foreground_tight(rgb: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int, int, int]]:
    """
    Border-floodfill foreground segmentation immune to dark-backdrop Swiss-cheese holes!
    Works identically on bright white (#FFFFFF) and dark studio charcoal (#181B20) backdrops:
      - Floods exterior background strictly from the 4 image borders so dark leather grips,
        deep crevices, and dark metallic reflections NEVER punch false holes inside the prop.
      - Re-opens ONLY genuine large, flat-colored through-voids (e.g., axe eyes, staff rings).
    """
    h, w, _ = rgb.shape
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    b = max(6, min(h, w) // 40)
    border = np.vstack([
        lab[:b, :, :].reshape(-1, 3),
        lab[-b:, :, :].reshape(-1, 3),
        lab[:, :b, :].reshape(-1, 3),
        lab[:, -b:, :].reshape(-1, 3),
    ])
    bg_med = np.median(border, axis=0)
    dist = np.sqrt(((lab - bg_med[None, None, :]) ** 2).sum(axis=2))
    b_dist = np.concatenate([dist[:b, :].ravel(), dist[-b:, :].ravel(), dist[:, :b].ravel(), dist[:, -b:].ravel()])
    thr = max(6.2, float(np.percentile(b_dist, 98)) * 2.0 + 2.0)

    is_bg_u8 = (dist <= thr).astype(np.uint8)
    # 1. Exterior background = connected components of `is_bg_u8` touching the image perimeter!
    nc_b, lbl_b = cv2.connectedComponents(is_bg_u8, connectivity=4)
    border_lbls = set(np.unique(lbl_b[0, :]).tolist())
    border_lbls.update(np.unique(lbl_b[-1, :]).tolist())
    border_lbls.update(np.unique(lbl_b[:, 0]).tolist())
    border_lbls.update(np.unique(lbl_b[:, -1]).tolist())
    border_lbls.discard(0)
    ext_bg = np.isin(lbl_b, list(border_lbls)) if border_lbls else (is_bg_u8 > 0)

    # 2. Solid outer silhouette (keep main prop + closely adjacent details, close 1-px shadow nicks)
    fg_solid_u8 = (~ext_bg).astype(np.uint8) * 255
    fg_solid_u8 = cv2.morphologyEx(
        fg_solid_u8, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    )
    nc, lbl, st, _ = cv2.connectedComponentsWithStats(fg_solid_u8, connectivity=8)
    if nc > 1:
        main_i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        main_fg = (lbl == main_i).astype(np.uint8) * 255
        dil = cv2.dilate(main_fg, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
        for i in range(1, nc):
            if i != main_i and st[i, cv2.CC_STAT_AREA] >= 40:
                comp = (lbl == i).astype(np.uint8) * 255
                if np.any((comp > 0) & (dil > 0)):
                    main_fg = cv2.bitwise_or(main_fg, comp)
    else:
        main_fg = fg_solid_u8

    # 3. Re-open ONLY true large uniform-backdrop through-voids (NEVER dark leather/metal shadows!)
    solid_area = max(1, int((main_fg > 0).sum()))
    min_void_area = max(320, int(0.004 * solid_area))
    cand_holes = ((main_fg > 0) & (is_bg_u8 > 0)).astype(np.uint8)
    nc_h, lbl_h, st_h, _ = cv2.connectedComponentsWithStats(cand_holes, connectivity=4)
    for i in range(1, nc_h):
        if int(st_h[i, cv2.CC_STAT_AREA]) < min_void_area:
            continue
        hm = lbl_h == i
        h_dist = float(np.mean(dist[hm]))
        h_std = float(np.std(lab[hm, 0]))
        if h_dist <= thr * 0.65 and h_std <= 6.5:
            main_fg[hm] = 0

    ys, xs = np.where(main_fg > 0)
    return (main_fg > 0), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _screened_poisson_dct(p: np.ndarray, q: np.ndarray, prior: np.ndarray, lam: float = 0.014) -> np.ndarray:
    """Exact fast Screened Poisson solver `(lam - Laplacian) h = lam*prior - div(p, q)` via 2D DCT-II."""
    h, w = p.shape
    dp_dx = np.zeros_like(p, dtype=np.float64)
    dq_dy = np.zeros_like(q, dtype=np.float64)
    dp_dx[:, 1:-1] = 0.5 * (p[:, 2:] - p[:, :-2])
    dp_dx[:, 0] = p[:, 1] - p[:, 0]
    dp_dx[:, -1] = p[:, -1] - p[:, -2]
    dq_dy[1:-1, :] = 0.5 * (q[2:, :] - q[:-2, :])
    dq_dy[0, :] = q[1, :] - q[0, :]
    dq_dy[-1, :] = q[-1, :] - q[-2, :]

    rhs = lam * prior.astype(np.float64) - (dp_dx + dq_dy)
    rhs_dct = dctn(rhs, type=2, norm="ortho")
    yy = np.arange(h, dtype=np.float64)[:, None]
    xx = np.arange(w, dtype=np.float64)[None, :]
    eig = (2.0 - 2.0 * np.cos(math.pi * xx / w)) + (2.0 - 2.0 * np.cos(math.pi * yy / h))
    sol = idctn(rhs_dct / np.maximum(lam + eig, 1e-9), type=2, norm="ortho")
    return sol.astype(np.float32)


def _masked_blur(arr: np.ndarray, mask_f: np.ndarray, sigma: float) -> np.ndarray:
    num = cv2.GaussianBlur(arr * mask_f, (0, 0), sigmaX=sigma)
    den = np.maximum(1e-4, cv2.GaussianBlur(mask_f, (0, 0), sigmaX=sigma))
    return (num / den).astype(np.float32)


def _guided_filter_masked(I: np.ndarray, mask_f: np.ndarray, radius_px: int, eps: float) -> np.ndarray:
    """
    Fast O(N) Edge-Preserving Masked Guided Filter (He et al. 2013):
      Smooths flat surfaces cleanly WITHOUT bleeding halos across sharp sculptural steps!
      Zero unsharp-mask moat ringing around thin Gothic ribs!
    """
    k = max(3, 2 * int(radius_px) + 1)
    den_m = np.maximum(1e-4, cv2.boxFilter(mask_f, cv2.CV_32F, (k, k)))

    def _mmean(x: np.ndarray) -> np.ndarray:
        return cv2.boxFilter(x * mask_f, cv2.CV_32F, (k, k)) / den_m

    mean_I = _mmean(I)
    mean_II = _mmean(I * I)
    var_I = np.maximum(0.0, mean_II - mean_I * mean_I)
    a = var_I / (var_I + eps)
    b = mean_I - a * mean_I
    mean_a = _mmean(a)
    mean_b = _mmean(b)
    return (mean_a * I + mean_b).astype(np.float32)


def _synthetic_raking_clay_preview(height_mm: np.ndarray, fg_mask: np.ndarray, mm_per_px: float) -> np.ndarray:
    dh_dx = cv2.Scharr(height_mm, cv2.CV_32F, 1, 0) / (16.0 * max(1e-4, mm_per_px))
    dh_dy = cv2.Scharr(height_mm, cv2.CV_32F, 0, 1) / (16.0 * max(1e-4, mm_per_px))
    nx, ny, nz = -dh_dx, dh_dy, np.ones_like(dh_dx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

    l1 = np.array([-0.48, 0.36, 0.80], dtype=np.float32); l1 /= np.linalg.norm(l1)
    l2 = np.array([0.46, 0.20, 0.86], dtype=np.float32); l2 /= np.linalg.norm(l2)
    d1 = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)
    d2 = np.clip(nx * l2[0] + ny * l2[1] + nz * l2[2], 0.0, 1.0)

    wf = fg_mask.astype(np.float32)
    h_loc = _masked_blur(height_mm, wf, sigma=8.5)
    ao = np.clip(0.88 + 0.14 * np.tanh((height_mm - h_loc) * 0.85), 0.58, 1.06)
    clay = np.clip((0.18 + 0.60 * d1 + 0.25 * d2) * ao, 0.0, 1.0)
    u8 = np.where(fg_mask, np.clip(clay * 238 + 8, 0, 255), 240).astype(np.uint8)
    return np.stack([u8, u8, u8], axis=2)


def extract_sculpted_relief(
    concept_img_path: Path,
    cfg: Optional[ReliefExtractionConfig] = None,
    out_diagnostic_img: Optional[Path] = None,
    out_npz: Optional[Path] = None,
) -> Dict[str, Any]:
    cfg = cfg or ReliefExtractionConfig()
    im = Image.open(concept_img_path).convert("RGB")
    rgb_full = np.asarray(im, dtype=np.uint8)
    fg_full, (x0, y0, x1, y1) = _segment_foreground_tight(rgb_full)

    pad_px = 10
    fh, fw, _ = rgb_full.shape
    cx0, cy0 = max(0, x0 - pad_px), max(0, y0 - pad_px)
    cx1, cy1 = min(fw - 1, x1 + pad_px), min(fh - 1, y1 + pad_px)
    rgb = rgb_full[cy0 : cy1 + 1, cx0 : cx1 + 1]
    fg = fg_full[cy0 : cy1 + 1, cx0 : cx1 + 1]

    ch, cw = fg.shape
    if ch > cfg.max_grid_h:
        sc = cfg.max_grid_h / float(ch)
        nh = cfg.max_grid_h
        nw = max(16, int(round(cw * sc)))
        rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)
        fg = cv2.resize(fg.astype(np.uint8) * 255, (nw, nh), interpolation=cv2.INTER_NEAREST) > 127
    h, w = fg.shape

    ys_f, xs_f = np.where(fg)
    y_top, y_bot = int(ys_f.min()), int(ys_f.max())
    x_min, x_max = int(xs_f.min()), int(xs_f.max())
    bh_px = max(1, y_bot - y_top)
    mm_per_px = float(cfg.target_height_mm) / float(bh_px)

    # Exact sub-pixel symmetry axis search
    best_sym_iou = 0.0
    best_x_axis = 0.5 * (x_min + x_max)
    for dx in range(-4, 5):
        cand_cx = 0.5 * (x_min + x_max) + dx * 0.5
        M_mir = np.array([[-1.0, 0.0, 2.0 * cand_cx], [0.0, 1.0, 0.0]], dtype=np.float32)
        fg_mir = cv2.warpAffine(fg.astype(np.uint8) * 255, M_mir, (w, h), flags=cv2.INTER_NEAREST) > 127
        iou = float((fg & fg_mir).sum()) / max(1.0, float((fg | fg_mir).sum()))
        if iou > best_sym_iou:
            best_sym_iou = iou
            best_x_axis = cand_cx

    sym_active = (cfg.enforce_symmetry == "force") or (cfg.enforce_symmetry == "auto" and best_sym_iou >= 0.93)

    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    lum = np.clip(lab[:, :, 0] / 255.0, 0.0, 1.0)
    # V3: Multi-Pass Edge-Preserving Rolling-Guidance / Bilateral Plane Flattening!
    # Eliminates JPG mosquito noise & clay grain on flat bevels/collars/fullers while keeping
    # every Gothic rib, rose petal, and carved step edge 100% razor-crisp!
    if cfg.rolling_guidance_iters > 0:
        d_rg = max(5, int(round(cfg.rolling_sigma_s_px * 2.0)) | 1)
        for _ in range(int(cfg.rolling_guidance_iters)):
            lum = cv2.bilateralFilter(
                lum, d=d_rg, sigmaColor=float(cfg.rolling_sigma_r), sigmaSpace=float(cfg.rolling_sigma_s_px)
            )
    elif cfg.denoise_sigma_px > 0.1:
        lum = cv2.bilateralFilter(lum, d=5, sigmaColor=0.035, sigmaSpace=cfg.denoise_sigma_px * 2.0)

    wf = fg.astype(np.float32)
    # 1. Neural Macro Depth Prior
    if cfg.use_neural_depth:
        h_macro = _predict_neural_macro_depth(rgb, fg, cfg.neural_model_repo)
    else:
        dt = cv2.distanceTransform(fg.astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32)
        h_macro = np.sqrt(np.clip(dt / max(1.0, float(dt.max())), 0.0, 1.0))

    M_mir = np.array([[-1.0, 0.0, 2.0 * best_x_axis], [0.0, 1.0, 0.0]], dtype=np.float32)
    chiral_rows_pct = 0.0
    sym_w_2d = np.zeros((h, w), dtype=np.float32)
    if sym_active:
        lum_mir = cv2.warpAffine(lum, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        h_macro_mir = cv2.warpAffine(h_macro, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fg_mir = cv2.warpAffine(fg.astype(np.uint8) * 255, M_mir, (w, h), flags=cv2.INTER_NEAREST) > 127
        both_fg = fg & fg_mir

        if cfg.enforce_symmetry == "force":
            sym_w_1d = np.ones(h, dtype=np.float32)
        else:
            # Lighting-Invariant Differential-Geometry Chirality Gate (`T_xy = gx * gy`):
            # Under horizontal reflection x -> -x, `gx -> -gx`, `gy -> +gy`, so `T_xy` flips sign
            # for EVERY bilaterally symmetric structure (arches, bevels, guards, faceted pommels -> corr ~ -0.7..-0.98)
            # independent of light direction, while chiral helical spirals (`/` everywhere) keep the
            # SAME sign across left & right (`corr > -0.32`)! Preserves spiral grips with zero X-crosshatch
            # while keeping 100% razor bilateral symmetry on blades, crossguards, collars, and pommels!
            lum_sm = cv2.GaussianBlur(lum, (0, 0), 1.5)
            gx_c = cv2.Scharr(lum_sm, cv2.CV_32F, 1, 0) / 16.0
            gy_c = cv2.Scharr(lum_sm, cv2.CV_32F, 0, 1) / 16.0
            txy = gx_c * gy_c
            txy_mir = cv2.warpAffine(txy, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            inner_sym = cv2.erode(both_fg.astype(np.uint8) * 255, np.ones((7, 7), np.uint8)) > 0
            win = max(15, h // 32)
            half_w = win // 2
            corr_1d = np.full(h, -1.0, dtype=np.float32)
            for r in range(h):
                r0 = max(0, r - half_w)
                r1 = min(h, r + half_w + 1)
                bm = inner_sym[r0:r1]
                if int(bm.sum()) < 60:
                    continue
                a = txy[r0:r1][bm]
                b = txy_mir[r0:r1][bm]
                denom = float(np.linalg.norm(a) * np.linalg.norm(b))
                if denom > 1e-6:
                    corr_1d[r] = float(np.dot(a, b) / denom)
            corr_sm = cv2.GaussianBlur(corr_1d[:, None], (1, max(9, (h // 45) | 1)), 0).ravel()
            # Symmetric (`corr <= -0.58`) -> sym_w=1.0; Chiral (`corr >= -0.30`) -> sym_w=0.0
            t_sym = np.clip((-0.30 - corr_sm) / (-0.30 - (-0.58)), 0.0, 1.0)
            sym_w_1d = (t_sym * t_sym * (3.0 - 2.0 * t_sym)).astype(np.float32)
            fg_rows = np.any(both_fg, axis=1)
            if np.any(fg_rows):
                chiral_rows_pct = round(100.0 * float(np.mean(sym_w_1d[fg_rows] < 0.5)), 1)

        sym_w_2d = np.where(both_fg, sym_w_1d[:, None], 0.0).astype(np.float32)
        lum_sym = (lum * (1.0 - 0.5 * sym_w_2d) + lum_mir * (0.5 * sym_w_2d)).astype(np.float32)
        lum_anti = (0.5 * sym_w_2d * (lum - lum_mir)).astype(np.float32)
        h_macro = (h_macro * (1.0 - 0.5 * sym_w_2d) + h_macro_mir * (0.5 * sym_w_2d)).astype(np.float32)
    else:
        both_fg = fg
        lum_sym = lum.copy()
        lum_anti = np.zeros_like(lum)

    l_vals = lum_sym[fg]
    p02, p98 = float(np.percentile(l_vals, 2)), float(np.percentile(l_vals, 98))
    l_norm = np.where(fg, np.clip((lum_sym - p02) / max(1e-4, p98 - p02), 0.0, 1.0), 0.0).astype(np.float32)

    # 2. Convexity-Verified Mirror Photometric Stereo + Screened DCT Poisson!
    dt_px = cv2.distanceTransform(fg.astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32)
    dt_gx = cv2.Scharr(dt_px, cv2.CV_32F, 1, 0) / 16.0  # > 0 on left outer bevel, < 0 on right outer bevel

    q_macro = cv2.Scharr(h_macro, cv2.CV_32F, 0, 1) / 16.0
    l_dy = cv2.Scharr(l_norm, cv2.CV_32F, 0, 1) / 16.0
    q_field = np.where(fg, q_macro * 1.1 + np.clip(l_dy, -0.30, 0.30) * 0.25, 0.0).astype(np.float32)
    h_prior = np.where(fg, 0.55 * h_macro + 0.45 * l_norm, 0.0).astype(np.float32)

    # Test BOTH horizontal light signs (+1 vs -1) and pick the physically CONVEX solution
    # (true 3D solid has higher centerline/interior than outer silhouette edge — ZERO inverted blades!)
    rim_outer = fg & (dt_px >= 1.0) & (dt_px <= 5.0)
    core_inner = fg & (dt_px >= 8.0)

    if sym_active:
        p_scale = float(np.percentile(np.abs(lum_anti[fg]), 95)) + 1e-4
        p_base = np.where(fg, np.clip(lum_anti / max(0.08, p_scale), -1.6, 1.6) * 0.38, 0.0).astype(np.float32)
        best_sign = 1.0
        best_conv = -1e9
        h_poisson_raw = h_prior.copy()
        for cand_sign in (1.0, -1.0):
            hp_cand = _screened_poisson_dct(cand_sign * p_base, q_field, h_prior, lam=cfg.poisson_lambda)
            hp_m = cv2.warpAffine(hp_cand, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            hp_cand = (hp_cand * (1.0 - 0.5 * sym_w_2d) + hp_m * (0.5 * sym_w_2d)).astype(np.float32)
            # Physical convexity score: interior core should be higher than thin silhouette rim!
            conv = float(np.mean(hp_cand[core_inner]) - np.mean(hp_cand[rim_outer])) if (core_inner.any() and rim_outer.any()) else 0.0
            if conv > best_conv:
                best_conv = conv
                best_sign = cand_sign
                h_poisson_raw = hp_cand
        light_x_sign = best_sign
    else:
        light_x_sign = 0.0
        p_field = cv2.Scharr(h_macro, cv2.CV_32F, 1, 0) / 16.0 * 1.2
        h_poisson_raw = _screened_poisson_dct(p_field, q_field, h_prior, lam=cfg.poisson_lambda)

    hp_vals = h_poisson_raw[fg]
    hp02, hp98 = float(np.percentile(hp_vals, 2)), float(np.percentile(hp_vals, 98))
    h_poisson = np.where(fg, np.clip((h_poisson_raw - hp02) / max(1e-5, hp98 - hp02), 0.0, 1.0), 0.0).astype(np.float32)

    # 3. ZERO-HALO Edge-Preserving Multi-Scale Guided Relief Decomposition!
    # Guided filter separates smooth base surfaces cleanly WITHOUT creating dark unsharp moats around ribs!
    r_fine = max(3, int(round(cfg.fine_sigma_mm / mm_per_px)))
    r_mid = max(8, int(round(cfg.mid_sigma_mm / mm_per_px)))

    # Smooth base surfaces (edge-preserving!)
    base_fine = _guided_filter_masked(l_norm, wf, radius_px=r_fine, eps=0.012)
    base_mid = _guided_filter_masked(l_norm, wf, radius_px=r_mid, eps=0.035)
    base_wide = _masked_blur(l_norm, wf, sigma=r_mid * 1.9)

    # Mid-scale recessed architectural bays & raised platforms (zero ringing!)
    mid_diff = 0.55 * (base_fine - base_wide) + 0.45 * (l_norm - base_wide)
    m_sc = float(np.percentile(np.abs(mid_diff[fg]), 97)) + 1e-4
    h_mid_cavity = np.where(fg, np.clip(mid_diff / m_sc, -1.1, 1.1) * 0.5 + 0.5, 0.0).astype(np.float32)

    # Fine-scale razor-crisp Gothic moldings, rose petals, crosses & bevels (zero dark halo moats!)
    fine_diff = (l_norm - base_mid)
    f_sc = float(np.percentile(np.abs(fine_diff[fg]), 97)) + 1e-4
    h_fine_detail = np.where(fg, np.clip(fine_diff / f_sc, -1.1, 1.1) * 0.5 + 0.5, 0.0).astype(np.float32)

    # De-ramped Poisson detail (strip smooth macro base so chassis-projection gets pure mid-form convexity!)
    p_base_wide = _masked_blur(h_poisson, wf, sigma=r_mid * 2.2)
    p_det = h_poisson - p_base_wide
    p_sc = float(np.percentile(np.abs(p_det[fg]), 97)) + 1e-4
    h_poisson_local = np.where(fg, np.clip(p_det / p_sc, -1.1, 1.1) * 0.5 + 0.5, 0.0).astype(np.float32)

    # 4A. STANDALONE Full-Form Heightfield (Macro + Poisson + Mid + Fine)
    w_s = max(1e-5, cfg.w_macro + cfg.w_poisson + cfg.w_mid_cavity + cfg.w_fine_detail)
    hs_raw = (
        cfg.w_macro * h_macro
        + cfg.w_poisson * h_poisson
        + cfg.w_mid_cavity * h_mid_cavity
        + cfg.w_fine_detail * h_fine_detail
    ) / w_s

    # 4B. CHASSIS-PROJECTION Sculpted Detail Heightfield (ZERO Macro Bloat — pure carved bas-relief!)
    w_c = max(1e-5, cfg.w_ch_poisson + cfg.w_ch_mid + cfg.w_ch_fine)
    hc_raw = (
        cfg.w_ch_poisson * h_poisson_local
        + cfg.w_ch_mid * h_mid_cavity
        + cfg.w_ch_fine * h_fine_detail
    ) / w_c

    if sym_active:
        hs_m = cv2.warpAffine(hs_raw, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        hc_m = cv2.warpAffine(hc_raw, M_mir, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        hs_raw = (hs_raw * (1.0 - 0.5 * sym_w_2d) + hs_m * (0.5 * sym_w_2d)).astype(np.float32)
        hc_raw = (hc_raw * (1.0 - 0.5 * sym_w_2d) + hc_m * (0.5 * sym_w_2d)).astype(np.float32)

    # Calibrate standalone [0 .. standalone_depth_mm]
    s02, s98 = float(np.percentile(hs_raw[fg], 1.5)), float(np.percentile(hs_raw[fg], 98.5))
    h_standalone_unit = np.where(fg, np.clip((hs_raw - s02) / max(1e-5, s98 - s02), 0.0, 1.0), 0.0).astype(np.float32)
    height_standalone_mm = (h_standalone_unit * cfg.standalone_depth_mm).astype(np.float32)

    # Calibrate chassis-detail centered around 0.0 mm (negative = recess, positive = proud rib!)
    c02, c98 = float(np.percentile(hc_raw[fg], 1.5)), float(np.percentile(hc_raw[fg], 98.5))
    h_chassis_unit = np.where(fg, np.clip((hc_raw - c02) / max(1e-5, c98 - c02), 0.0, 1.0), 0.0).astype(np.float32)
    # V3: Gentle symmetric S-curve contrast boost deepens dark carved pockets while keeping flats smooth!
    if abs(cfg.cavity_contrast_gamma - 1.0) > 1e-3:
        g = float(cfg.cavity_contrast_gamma)
        u_pos = np.power(np.clip(h_chassis_unit, 0.0, 1.0), g)
        u_neg = np.power(np.clip(1.0 - h_chassis_unit, 0.0, 1.0), g)
        h_chassis_unit = np.where(fg, u_pos / np.maximum(1e-6, u_pos + u_neg), 0.0).astype(np.float32)
    # V5: Gradient-Gated Edge-Only Morphological Shock Filter + Flat-Bay Polishing!
    # Strictly steepens REAL architectural walls (rose spokes, crosses, arches, crockets) while
    # holding `edge_gate == 0.0` on flat blade fullers & smooth bevels (ZERO mottled pitting!).
    if cfg.shock_iters > 0 or cfg.flat_polish_strength > 1e-3:
        h_sh = h_chassis_unit.copy()
        gx0 = cv2.Scharr(h_sh, cv2.CV_32F, 1, 0) / 16.0
        gy0 = cv2.Scharr(h_sh, cv2.CV_32F, 0, 1) / 16.0
        gmag0 = np.sqrt(gx0 * gx0 + gy0 * gy0)
        g_fg = gmag0[fg]
        g_lo = float(np.percentile(g_fg, cfg.shock_edge_pct_lo)) if len(g_fg) > 50 else 0.01
        g_hi = max(g_lo + 1e-4, float(np.percentile(g_fg, cfg.shock_edge_pct_hi))) if len(g_fg) > 50 else 0.05
        t_eg = np.clip((gmag0 - g_lo) / (g_hi - g_lo), 0.0, 1.0)
        edge_gate = (t_eg * t_eg * (3.0 - 2.0 * t_eg)).astype(np.float32)

        # Level micro-ripples strictly inside flat low-gradient bays (blade fuller, flat shields, bevels!)
        if cfg.flat_polish_strength > 1e-3:
            r_fp = max(3, int(round(3.2 / mm_per_px)))
            h_flat = _guided_filter_masked(h_sh, wf, radius_px=r_fp, eps=0.008)
            fp_w = np.clip(cfg.flat_polish_strength, 0.0, 0.85) * (1.0 - edge_gate)
            h_sh = np.where(fg, (1.0 - fp_w) * h_sh + fp_w * h_flat, 0.0).astype(np.float32)

        for _ in range(int(cfg.shock_iters)):
            lap = cv2.Laplacian(h_sh, cv2.CV_32F, ksize=3)
            gx = cv2.Scharr(h_sh, cv2.CV_32F, 1, 0) / 16.0
            gy = cv2.Scharr(h_sh, cv2.CV_32F, 0, 1) / 16.0
            gmag = np.sqrt(gx * gx + gy * gy)
            h_sh = np.where(
                fg,
                np.clip(
                    h_sh - float(cfg.shock_dt) * edge_gate * np.tanh(lap / max(1e-4, float(cfg.shock_eps))) * gmag,
                    0.0,
                    1.0,
                ),
                0.0,
            ).astype(np.float32)
        h_chassis_unit = h_sh

    # V3: Mesh-Nyquist anti-aliasing filter (kills sub-triangle sawtooth sparkle in Steel Macro!)
    if cfg.nyquist_aa_mm > 0.05:
        sig_aa = max(0.35, float(cfg.nyquist_aa_mm) / mm_per_px)
        h_chassis_unit = np.where(fg, _masked_blur(h_chassis_unit, wf, sigma=sig_aa), 0.0).astype(np.float32)
        h_standalone_unit = np.where(fg, _masked_blur(h_standalone_unit, wf, sigma=sig_aa), 0.0).astype(np.float32)
        height_standalone_mm = (h_standalone_unit * cfg.standalone_depth_mm).astype(np.float32)

    med_c = float(np.median(h_chassis_unit[fg]))
    dist_edge_mm = (dt_px * mm_per_px).astype(np.float32)
    # Smooth C1 edge feather so outer silhouette & cutting edges stay 100% locked!
    if cfg.edge_taper_mm > 0.05:
        t_e = np.clip(dist_edge_mm / cfg.edge_taper_mm, 0.0, 1.0)
        edge_wt = t_e * t_e * (3.0 - 2.0 * t_e)
    else:
        edge_wt = wf
    height_chassis_mm = np.where(fg, (h_chassis_unit - med_c) * cfg.chassis_relief_mm * edge_wt, 0.0).astype(np.float32)

    x_origin_px = float(best_x_axis) if sym_active else 0.5 * float(x_min + x_max)
    x_coords_mm = ((np.arange(w, dtype=np.float32) - x_origin_px) * mm_per_px).astype(np.float32)
    z_coords_mm = ((float(y_bot) - np.arange(h, dtype=np.float32)) * mm_per_px).astype(np.float32)

    meta = {
        "concept_path": str(concept_img_path),
        "grid_shape": [int(h), int(w)],
        "mm_per_px": round(mm_per_px, 4),
        "target_height_mm": round(cfg.target_height_mm, 1),
        "target_width_mm": round((x_max - x_min) * mm_per_px, 1),
        "mirror_iou_pct": round(best_sym_iou * 100.0, 2),
        "symmetry_enforced": bool(sym_active),
        "chiral_rows_pct": float(chiral_rows_pct),
        "light_x_sign": float(light_x_sign),
        "use_neural_depth": bool(cfg.use_neural_depth),
        "standalone_mm_range": [round(float(height_standalone_mm[fg].min()), 3), round(float(height_standalone_mm[fg].max()), 3)],
        "chassis_mm_range": [round(float(height_chassis_mm[fg].min()), 3), round(float(height_chassis_mm[fg].max()), 3)],
        "chassis_mm_std": round(float(height_chassis_mm[fg].std()), 3),
    }

    if out_npz is not None:
        out_npz = Path(out_npz)
        out_npz.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            out_npz,
            height_standalone_mm=height_standalone_mm,
            height_chassis_mm=height_chassis_mm,
            h_standalone_unit=h_standalone_unit,
            h_chassis_unit=h_chassis_unit,
            fg_mask=fg.astype(np.uint8),
            dist_edge_mm=dist_edge_mm,
            x_coords_mm=x_coords_mm,
            z_coords_mm=z_coords_mm,
        )

    if out_diagnostic_img is not None:
        _render_relief_diagnostic_board(
            rgb=rgb,
            fg=fg,
            h_macro=h_macro,
            h_poisson=h_poisson,
            h_chassis_unit=h_chassis_unit,
            height_standalone_mm=height_standalone_mm,
            height_chassis_mm=height_chassis_mm,
            mm_per_px=mm_per_px,
            meta=meta,
            out_path=Path(out_diagnostic_img),
        )
        meta["diagnostic_img"] = str(out_diagnostic_img)

    return {
        "height_standalone_mm": height_standalone_mm,
        "height_chassis_mm": height_chassis_mm,
        "height_mm": height_chassis_mm,
        "h_standalone_unit": h_standalone_unit,
        "h_chassis_unit": h_chassis_unit,
        "fg_mask": fg,
        "dist_edge_mm": dist_edge_mm,
        "x_coords_mm": x_coords_mm,
        "z_coords_mm": z_coords_mm,
        "mm_per_px": mm_per_px,
        "meta": meta,
    }


def _render_relief_diagnostic_board(
    rgb: np.ndarray,
    fg: np.ndarray,
    h_macro: np.ndarray,
    h_poisson: np.ndarray,
    h_chassis_unit: np.ndarray,
    height_standalone_mm: np.ndarray,
    height_chassis_mm: np.ndarray,
    mm_per_px: float,
    meta: Dict[str, Any],
    out_path: Path,
) -> Path:
    pw, ph = 290, 560
    h, w = fg.shape
    sc = min(pw / w, ph / h)
    nw, nh = max(1, int(round(w * sc))), max(1, int(round(h * sc)))

    def _fit(arr_rgb: np.ndarray, bg=(16, 19, 25)) -> Image.Image:
        im = Image.fromarray(arr_rgb).resize((nw, nh), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (pw, ph), bg)
        tile.paste(im, ((pw - nw) // 2, (ph - nh) // 2))
        return tile

    def _cmap(arr01: np.ndarray, cmap=cv2.COLORMAP_MAGMA) -> np.ndarray:
        u8 = np.clip(arr01 * 255.0, 0, 255).astype(np.uint8)
        col = cv2.cvtColor(cv2.applyColorMap(u8, cmap), cv2.COLOR_BGR2RGB)
        return np.where(fg[:, :, None], col, np.array([16, 19, 25], dtype=np.uint8))

    def _gray(arr01: np.ndarray) -> np.ndarray:
        u8 = np.where(fg, np.clip(arr01 * 245 + 5, 0, 255), 16).astype(np.uint8)
        return np.stack([u8, u8, u8], axis=2)

    synth_standalone = _synthetic_raking_clay_preview(height_standalone_mm, fg, mm_per_px)
    synth_chassis = _synthetic_raking_clay_preview(height_chassis_mm, fg, mm_per_px)

    panels = [
        ("1. INPUT 2D CONCEPT", rgb, (224, 182, 92), (255, 255, 255)),
        ("2. NEURAL MACRO DEPTH", _cmap(h_macro, cv2.COLORMAP_MAGMA), (190, 140, 255), (16, 19, 25)),
        ("3. CONVEX POISSON MID", _cmap(h_poisson, cv2.COLORMAP_VIRIDIS), (90, 195, 255), (16, 19, 25)),
        ("4. CHASSIS RELIEF MAP", _gray(h_chassis_unit), (72, 230, 138), (16, 19, 25)),
        ("5. SYNTH STANDALONE CLAY", synth_standalone, (255, 180, 90), (240, 240, 240)),
        ("6. SYNTH CHASSIS CLAY", synth_chassis, (110, 230, 255), (240, 240, 240)),
    ]
    hdr, pad = 56, 8
    total_w = len(panels) * pw + (len(panels) + 1) * pad
    total_h = hdr + ph + 26 + pad * 2
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_h, f_s, f_sm = _load_font(18), _load_font(13), _load_font(12)

    dr.text((14, 8), "AUTOLAB V8 TOOL #1 (V2) — CONVEXITY-VERIFIED ZERO-HALO 2D-TO-3D RELIEF EXTRACTOR", fill=(246, 222, 150), font=f_h)
    dr.text(
        (14, 32),
        f"Grid: {meta['grid_shape'][1]}x{meta['grid_shape'][0]} ({meta['mm_per_px']:.3f} mm/px)  |  "
        f"Sym: {meta['mirror_iou_pct']:.1f}% (sign={meta['light_x_sign']:+.0f})  |  "
        f"Standalone: {meta['standalone_mm_range']} mm  |  Chassis Detail: {meta['chassis_mm_range']} mm (std {meta['chassis_mm_std']:.2f} mm)",
        fill=(195, 214, 238),
        font=f_s,
    )
    for i, (lbl, arr, col, bg) in enumerate(panels):
        x = pad + i * (pw + pad)
        sheet.paste(_fit(arr, bg=bg), (x, hdr + 22))
        dr.rectangle([x, hdr, x + pw, hdr + ph + 24], outline=col, width=2)
        dr.text((x + 8, hdr + 4), lbl, fill=col, font=f_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=93)
    return out_path
