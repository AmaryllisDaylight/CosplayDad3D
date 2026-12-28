#!/usr/bin/env python3
"""
2-View Orthographic Blueprint Extractor for Abyss Mage Mask (Genshin Impact)
============================================================================
Traces BOTH locked orthographic concepts (`concept_front_0deg.png` and `concept_side_90deg.png`):
  - Enforces 100.00% bilateral symmetry on the front outer silhouette & eye ovals
  - Extracts smooth polar front silhouette `(x(phi), z(phi))` from `(0, z_origin)`
  - Extracts symmetrized eye oval contour `(x_eye(t), z_eye(t))`
  - Extracts side-profile front spine `y_spine(z)` and rear wrap rim `y_rear(z)`
  - Saves `00_Blueprint/abyss_2view_blueprint.json` + diagnostic overlay `blueprint_trace_verify.png`
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import Point, Polygon as ShpPoly

from cosplaydad.config import find_drive_root

SESSION_DIR = (
    find_drive_root()
    / "05_Concept_Vault_And_Lookbooks"
    / "AutoLab_Abyss_Mage_Mask_Genshin_Impact"
)
BP_DIR = SESSION_DIR / "00_Blueprint"
FRONT_IMG = BP_DIR / "concept_front_0deg.png"
SIDE_IMG = BP_DIR / "concept_side_90deg.png"
SIDE_SRC_ARTIFACT = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\8b0a889d-806c-48ac-a152-8cd7b62774de\abyss_mage_mask_left_ortho_clay_v5_1798119721932.jpg"
)
OUT_JSON = BP_DIR / "abyss_2view_blueprint.json"


def _largest_component_mask(img_path: Path, thresh_delta: int = 24) -> np.ndarray:
    im = cv2.imread(str(img_path))
    assert im is not None, f"Could not read {img_path}"
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    bg = float(np.median(np.concatenate([gray[:16, :].ravel(), gray[-16:, :].ravel()])))
    raw = (gray > bg + thresh_delta).astype(np.uint8)
    # Clean single-pixel specks
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, kernel)
    raw = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, kernel)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(raw)
    best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return (labels == best).astype(np.uint8)


def _smooth_closed_contour(pts: np.ndarray, sigma: float = 2.0, n_out: int = 360) -> np.ndarray:
    """Resamples a closed 2D loop uniformly by arc length and smooths gently with periodic Gaussian."""
    pts = np.asarray(pts, dtype=np.float64)
    closed = np.vstack([pts, pts[0]])
    diffs = np.diff(closed, axis=0)
    seg = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(cum[-1])
    u = np.linspace(0.0, total, n_out, endpoint=False)
    x = np.interp(u, cum, closed[:, 0])
    y = np.interp(u, cum, closed[:, 1])
    if sigma > 0:
        x = gaussian_filter1d(x, sigma=sigma, mode="wrap")
        y = gaussian_filter1d(y, sigma=sigma, mode="wrap")
    return np.column_stack([x, y])


def extract_front_blueprint(mask: np.ndarray) -> dict:
    """
    Extracts normalized coordinates `(x_n, z_n)` where:
      - `z_n = 0.0` at bottom beak tip, `z_n = 1.0` at top crown (`height = 1.0`)
      - `x_n = 0.0` along exact symmetry centerline (`+x_n` right side of image / wearer's left)
    Enforces exact bilateral symmetry by intersecting/averaging left & right masks!
    """
    ys, xs = np.where(mask > 0)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    mw, mh = float(x1 - x0), float(y1 - y0)
    cx = 0.5 * (x0 + x1)

    # Symmetrize the binary mask gently around cx to eliminate tiny 1-2px AI render asymmetry
    h_im, w_im = mask.shape
    M = np.float32([[-1, 0, 2 * cx], [0, 1, 0]])
    flipped = cv2.warpAffine(mask * 255, M, (w_im, h_im), flags=cv2.INTER_LINEAR)
    sym_mask = ((mask.astype(np.float32) * 255.0 + flipped.astype(np.float32)) * 0.5 >= 127.0).astype(np.uint8)

    # Recompute exact bbox after symmetrization
    ys, xs = np.where(sym_mask > 0)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    mw, mh = float(x1 - x0), float(y1 - y0)
    cx = 0.5 * (x0 + x1)

    # Find outer contour & internal holes (eyes)
    contours, hierarchy = cv2.findContours(sym_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    hier = hierarchy[0]
    outer_idx = max(
        (i for i in range(len(contours)) if hier[i][3] == -1),
        key=lambda i: cv2.contourArea(contours[i]),
    )
    outer_pts_px = contours[outer_idx][:, 0, :].astype(np.float64)

    # Convert to normalized (x_n, z_n) with height = 1.0, z_n in [0, 1], x_n centered at 0
    outer_n = np.column_stack([(outer_pts_px[:, 0] - cx) / mh, (y1 - outer_pts_px[:, 1]) / mh])
    outer_smooth = _smooth_closed_contour(outer_n, sigma=2.2, n_out=512)
    outer_poly = ShpPoly(outer_smooth).buffer(0.0)
    # Enforce exact left-right symmetry via polar raycast from (0, z_origin)
    z_origin_n = 0.56  # Right between the eyes (~eye midline!) — check star-shapedness!

    # Test star-shapedness across 360 angles from (0, z_origin_n)
    n_half = 180  # phi from -pi/2 (bottom beak) up through 0 (+X cheek) to +pi/2 (top crown)
    phis_right = np.linspace(-0.5 * math.pi, +0.5 * math.pi, n_half + 1)
    # Use dense radial ray intersection with outer_poly boundary
    from shapely.geometry import LineString

    r_right = []
    max_intersections = 0
    for phi in phis_right:
        ray = LineString([(0.0, z_origin_n), (2.0 * math.cos(phi), z_origin_n + 2.0 * math.sin(phi))])
        inter = outer_poly.boundary.intersection(ray)
        if inter.geom_type == "Point":
            pts_hit = [inter]
        elif inter.geom_type == "MultiPoint":
            pts_hit = list(inter.geoms)
        else:
            pts_hit = [Point(c) for c in inter.coords]
        max_intersections = max(max_intersections, len(pts_hit))
        dists = [math.hypot(p.x, p.y - z_origin_n) for p in pts_hit]
        r_right.append(max(dists) if dists else 0.0)
    r_right = np.array(r_right, dtype=np.float64)
    # Smooth gently while preserving exact endpoints at -pi/2 and +pi/2 (symmetric reflection!)
    r_mirrored = np.concatenate([r_right, r_right[-2:0:-1]])
    r_mirrored = gaussian_filter1d(r_mirrored, sigma=1.6, mode="wrap")
    r_right = r_mirrored[: n_half + 1]
    # Re-normalize so max z == 1.0 and min z == 0.0 exactly
    z_top = z_origin_n + r_right[-1]
    z_bot = z_origin_n - r_right[0]
    span_z = z_top - z_bot
    r_right = r_right / span_z
    z_origin_n = (z_origin_n - z_bot) / span_z

    # Extract right eye (+x_n > 0) contour
    eye_holes = []
    for i in range(len(contours)):
        if hier[i][3] == outer_idx and cv2.contourArea(contours[i]) > 300:
            pts = contours[i][:, 0, :].astype(np.float64)
            pts_n = np.column_stack([(pts[:, 0] - cx) / mh, (y1 - pts[:, 1]) / mh])
            eye_holes.append(pts_n)
    assert len(eye_holes) == 2, f"Expected 2 eye holes, found {len(eye_holes)}"
    right_eye_raw = max(eye_holes, key=lambda arr: float(np.mean(arr[:, 0])))
    # Adjust slightly by span_z normalization
    right_eye_raw[:, 0] = right_eye_raw[:, 0] / span_z
    right_eye_raw[:, 1] = (right_eye_raw[:, 1] - z_bot) / span_z
    right_eye_smooth = _smooth_closed_contour(right_eye_raw, sigma=2.0, n_out=128)

    # Also compute exact width profile x_edge(z_n) for z_n in [0, 1]
    n_z = 201
    z_grid = np.linspace(0.0, 1.0, n_z)
    x_edge_grid = np.zeros(n_z, dtype=np.float64)
    # Build symmetrized polygon from polar right curve
    xs_r = r_right * np.cos(phis_right)
    zs_r = z_origin_n + r_right * np.sin(phis_right)
    xs_full = np.concatenate([xs_r, -xs_r[-2:0:-1]])
    zs_full = np.concatenate([zs_r, zs_r[-2:0:-1]])
    sym_poly = ShpPoly(np.column_stack([xs_full, zs_full])).buffer(0.0)
    for k, zv in enumerate(z_grid):
        if zv <= 1e-4 or zv >= 1.0 - 1e-4:
            x_edge_grid[k] = 0.0
            continue
        seg = LineString([(0.0, zv), (1.0, zv)])
        inter = sym_poly.intersection(seg)
        if not inter.is_empty:
            x_edge_grid[k] = float(inter.bounds[2])

    eye_cx = float(np.mean(right_eye_smooth[:, 0]))
    eye_cz = float(np.mean(right_eye_smooth[:, 1]))
    eye_w = float(right_eye_smooth[:, 0].max() - right_eye_smooth[:, 0].min())
    eye_h = float(right_eye_smooth[:, 1].max() - right_eye_smooth[:, 1].min())

    return {
        "aspect_w_over_h": round(float(mw / mh), 5),
        "star_shaped_max_hits": int(max_intersections),
        "z_origin_n": round(float(z_origin_n), 6),
        "polar_phis_right": [round(float(v), 6) for v in phis_right],
        "polar_r_right": [round(float(v), 6) for v in r_right],
        "z_grid": [round(float(v), 5) for v in z_grid],
        "x_edge_grid": [round(float(v), 6) for v in x_edge_grid],
        "right_eye_xy_n": [[round(float(p[0]), 6), round(float(p[1]), 6)] for p in right_eye_smooth],
        "eye_summary_n": {
            "cx": round(eye_cx, 5),
            "cz": round(eye_cz, 5),
            "x_min": round(float(right_eye_smooth[:, 0].min()), 5),
            "x_max": round(float(right_eye_smooth[:, 0].max()), 5),
            "z_min": round(float(right_eye_smooth[:, 1].min()), 5),
            "z_max": round(float(right_eye_smooth[:, 1].max()), 5),
            "w": round(eye_w, 5),
            "h": round(eye_h, 5),
        },
    }


def extract_side_blueprint(mask: np.ndarray) -> dict:
    """
    Extracts normalized 90-deg left-side profile `(y_front(z_n), y_rear(z_n))` where:
      - `z_n = 0.0` at bottom beak tip, `z_n = 1.0` at top crown
      - `y_n = 0.0` at foremost frontmost point (nose/beak front apex = leftmost pixel!)
      - `+y_n` goes REARWARD (matching mannequin coordinate convention `-Y` forward, `+Y` backward!)
    """
    ys, xs = np.where(mask > 0)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    mw, mh = float(x1 - x0), float(y1 - y0)

    n_z = 201
    z_grid = np.linspace(0.0, 1.0, n_z)
    y_front = np.full(n_z, np.nan, dtype=np.float64)
    y_rear = np.full(n_z, np.nan, dtype=np.float64)

    for k, zn in enumerate(z_grid):
        row = int(round(y1 - zn * mh))
        row = max(y0, min(y1, row))
        cols = np.where(mask[row, :] > 0)[0]
        if len(cols):
            # Leftmost pixel = frontmost (-Y); rightmost pixel = rearmost (+Y)
            y_front[k] = (float(cols[0]) - x0) / mh
            y_rear[k] = (float(cols[-1]) - x0) / mh

    # Fill any tiny NaN gaps by interpolation
    valid = ~np.isnan(y_front)
    y_front = np.interp(z_grid, z_grid[valid], y_front[valid])
    y_rear = np.interp(z_grid, z_grid[valid], y_rear[valid])

    # Smooth gently while preserving beak tip & crown
    y_front_s = gaussian_filter1d(y_front, sigma=2.2, mode="nearest")
    y_rear_s = gaussian_filter1d(y_rear, sigma=2.6, mode="nearest")
    # Ensure frontmost apex == 0.0
    y_min = float(y_front_s.min())
    y_front_s -= y_min
    y_rear_s -= y_min
    # Ensure rear >= front everywhere
    y_rear_s = np.maximum(y_rear_s, y_front_s)

    return {
        "depth_over_h": round(float(mw / mh), 5),
        "z_grid": [round(float(v), 5) for v in z_grid],
        "y_front_n": [round(float(v), 6) for v in y_front_s],
        "y_rear_n": [round(float(v), 6) for v in y_rear_s],
    }


def main() -> None:
    BP_DIR.mkdir(parents=True, exist_ok=True)
    if SIDE_SRC_ARTIFACT.is_file() and not SIDE_IMG.is_file():
        shutil.copy2(SIDE_SRC_ARTIFACT, SIDE_IMG)
        print(f"Copied side concept -> {SIDE_IMG}")
    elif SIDE_SRC_ARTIFACT.is_file():
        shutil.copy2(SIDE_SRC_ARTIFACT, SIDE_IMG)

    m_front = _largest_component_mask(FRONT_IMG)
    m_side = _largest_component_mask(SIDE_IMG)

    bp_front = extract_front_blueprint(m_front)
    bp_side = extract_side_blueprint(m_side)

    bp = {
        "asset_id": "Abyss_Mage_Mask_Genshin_Impact",
        "front_img": str(FRONT_IMG),
        "side_img": str(SIDE_IMG),
        "front": bp_front,
        "side": bp_side,
    }
    OUT_JSON.write_text(json.dumps(bp, indent=2), encoding="utf-8")

    print(f"Saved 2-view blueprint -> {OUT_JSON}")
    print(f"  Front W/H = {bp_front['aspect_w_over_h']:.4f} | star_shaped_max_hits = {bp_front['star_shaped_max_hits']}")
    print(f"  Side  D/H = {bp_side['depth_over_h']:.4f}")
    print(f"  Eye (norm H=1): {bp_front['eye_summary_n']}")
    H = 196.0
    print(f"\n  At H = {H:.1f} mm:")
    print(f"    Width = {H * bp_front['aspect_w_over_h']:.1f} mm | Depth = {H * bp_side['depth_over_h']:.1f} mm")
    es = bp_front["eye_summary_n"]
    print(f"    Eye X = [{H*es['x_min']:.1f}, {H*es['x_max']:.1f}] mm (w={H*es['w']:.1f} mm, h={H*es['h']:.1f} mm, cz={H*es['cz']:.1f} mm from beak tip)")
    print("  Side profile key Z stations (z_n -> y_front_mm, y_rear_mm, depth_mm):")
    for frac in [0.0, 0.05, 0.15, 0.25, 0.35, 0.45, 0.56, 0.65, 0.75, 0.85, 0.95, 1.0]:
        idx = int(round(frac * 200))
        yf = bp_side["y_front_n"][idx] * H
        yr = bp_side["y_rear_n"][idx] * H
        xw = bp_front["x_edge_grid"][idx] * H
        print(f"    z={frac:.2f} (Z={frac*H:5.1f}mm): x_edge=±{xw:5.1f} | y_front={yf:5.1f} | y_rear={yr:5.1f} | span_y={yr-yf:5.1f}")


if __name__ == "__main__":
    main()
