#!/usr/bin/env python3
"""
Extract strictly vertical 0-degree orthographic matte-clay blueprints for the
Favonius Sword (Genshin Impact) directly from the user's uploaded clay renders.

Because the uploaded renders are already monochrome white/gray clay on a vivid
cyan/teal backdrop (B, G >> R while the clay and even its dark cast shadows are
neutral achromatic R ~= G ~= B), chroma-based border floodfill isolates the
exact sword silhouette with zero AI hallucination or proportion drift.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import cv2
import numpy as np
from PIL import Image

from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_drive_root

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
REF_DIR = LAB_DIR / "references"
CONCEPT_DIR = LAB_DIR / "concepts"
CONCEPT_DIR.mkdir(parents=True, exist_ok=True)

SLATE_BG = np.array([24, 27, 32], dtype=np.uint8)  # #181B20


def segment_clay_from_teal(img_rgb: np.ndarray) -> np.ndarray:
    """
    Segment neutral gray/white clay sculpture from teal/cyan studio backdrop.
    Key insight: teal backdrop has strong cyan chroma (G-R and B-R > 12..80),
    whereas white clay AND gray shadows on clay have |R-G| and |R-B| near 0.
    Also uses border floodfill so any dark/tinted inner shadow stays foreground.
    """
    h, w = img_rgb.shape[:2]
    r = img_rgb[:, :, 0].astype(np.float32)
    g = img_rgb[:, :, 1].astype(np.float32)
    b = img_rgb[:, :, 2].astype(np.float32)

    # Teal chroma metric: how much greener/bluer than red
    cyan_excess = 0.5 * (g + b) - r
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Border background detection: backdrop pixels have cyan_excess > 8.5 OR
    # dark gray-teal vignette at far corners (lum < 115 and cyan_excess > 5.0)
    # Exclude rounded white frame corners at very edges of the screenshot!
    is_white_corner = (lum > 245) & (chroma < 6)
    border_mask = np.zeros((h, w), dtype=bool)
    border_mask[:22, :] = True
    border_mask[-22:, :] = True
    border_mask[:, :22] = True
    border_mask[:, -22:] = True

    bg_candidate = ((cyan_excess > 7.5) & (chroma > 9.0)) | ((lum < 125) & (cyan_excess > 4.5))
    # Also mark rounded white screenshot corners touching the outer border as background
    bg_candidate |= (is_white_corner & border_mask)

    # Floodfill from all 4 image edges through bg_candidate (plus small watermark bridge)
    # Remove bottom-right Darrkarra watermark which sits on the teal background
    wm_zone = np.zeros((h, w), dtype=bool)
    wm_zone[int(h * 0.80):, int(w * 0.68):] = True
    bg_candidate |= wm_zone

    ff = np.zeros((h + 2, w + 2), dtype=np.uint8)
    seed_img = (bg_candidate.astype(np.uint8) * 255)
    # Seed along outer rim
    for x in range(0, w, 4):
        if seed_img[2, x] > 0:
            cv2.floodFill(seed_img, ff, (x, 2), 128)
        if seed_img[h - 3, x] > 0:
            cv2.floodFill(seed_img, ff, (x, h - 3), 128)
    for y in range(0, h, 4):
        if seed_img[y, 2] > 0:
            cv2.floodFill(seed_img, ff, (2, y), 128)
        if seed_img[y, w - 3] > 0:
            cv2.floodFill(seed_img, ff, (w - 3, y), 128)

    fg = (seed_img != 128).astype(np.uint8) * 255

    # Keep only largest connected component (the sword itself!)
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if num_lbl > 1:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = (labels == largest).astype(np.uint8) * 255

    # Clean 1px teal halo along border with gentle open/erode + Gaussian feather
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k3, iterations=1)
    fg = cv2.erode(fg, k3, iterations=1)
    return fg


def measure_major_axis_angle_deg(mask: np.ndarray, y_lo_frac: float = 0.35, y_hi_frac: float = 0.90) -> float:
    """
    Measure the exact angle (degrees from vertical +Y/-Y) of the straight blade/grip axis.
    Returns clockwise rotation angle needed in OpenCV (positive = CCW) to make sword vertical
    with pommel at TOP and blade pointing STRAIGHT DOWN.
    """
    h, w = mask.shape
    ys, xs = np.where(mask > 0)
    y_min, y_max = ys.min(), ys.max()
    y0 = y_min + int((y_max - y_min) * y_lo_frac)
    y1 = y_min + int((y_max - y_min) * y_hi_frac)

    sel = (ys >= y0) & (ys <= y1)
    # Fit straight line to row midpoints along the straight blade shaft!
    pts = []
    for y in range(y0, y1, 2):
        row_xs = np.where(mask[y] > 0)[0]
        if len(row_xs) >= 8:
            pts.append((0.5 * (row_xs[0] + row_xs[-1]), float(y)))
    pts_arr = np.asarray(pts, dtype=np.float64)
    # Fit x = a*y + b
    a, _b = np.polyfit(pts_arr[:, 1], pts_arr[:, 0], 1)
    # As y increases (going down toward blade tip), x changes by a*dy.
    # For blade going down-left (a < 0), vector is (a, 1). Angle from straight down (0, 1) is atan2(a, 1).
    # In image coords (y down), rotating CCW by +theta rotates vector (dx, dy) to:
    #   dx' = dx*cos(t) + dy*sin(t)  (OpenCV getRotationMatrix2D uses CCW positive in screen coords!)
    # Wait: OpenCV getRotationMatrix2D(center, angle, 1):
    #   x' = cos(a)*x + sin(a)*y, y' = -sin(a)*x + cos(a)*y  (Wait: CCW in math, which is CCW on screen!)
    # Let's check: vector (dx, dy) with dx < 0, dy > 0 (down-left) needs dx' = 0:
    #   dx*cos(a) + dy*sin(a) = 0 -> tan(a) = -dx/dy = -a_slope -> angle_deg = degrees(atan(-a_slope))!
    angle_deg = math.degrees(math.atan2(-a, 1.0))
    return angle_deg


def rotate_and_composite(
    img_rgb: np.ndarray,
    mask: np.ndarray,
    angle_deg: float,
    out_w: int,
    out_h: int,
    pad_frac: float = 0.06,
    desaturate_clay: bool = True,
) -> Tuple[np.ndarray, np.ndarray, Dict]:
    """Rotate RGB + mask onto pure #181B20 slate, centered and cleanly cropped."""
    h, w = img_rgb.shape[:2]
    diag = int(math.ceil(math.hypot(w, h))) + 40
    # Pad first so zero corners get clipped during rotation
    pad_x = (diag - w) // 2
    pad_y = (diag - h) // 2
    rgb_pad = np.full((diag, diag, 3), SLATE_BG, dtype=np.uint8)
    rgb_pad[pad_y : pad_y + h, pad_x : pad_x + w] = img_rgb
    mask_pad = np.zeros((diag, diag), dtype=np.uint8)
    mask_pad[pad_y : pad_y + h, pad_x : pad_x + w] = mask

    M = cv2.getRotationMatrix2D((diag * 0.5, diag * 0.5), angle_deg, 1.0)
    rgb_rot = cv2.warpAffine(rgb_pad, M, (diag, diag), flags=cv2.INTER_CUBIC, borderValue=SLATE_BG.tolist())
    mask_rot = cv2.warpAffine(mask_pad, M, (diag, diag), flags=cv2.INTER_LINEAR, borderValue=0)

    # Neutralize any faint teal bounce light on the white/gray clay so it's honest monochrome matte clay!
    if desaturate_clay:
        gray = cv2.cvtColor(rgb_rot, cv2.COLOR_RGB2GRAY).astype(np.float32)
        # Mild warm-neutral clay tone (#C8CCD2 style) preserving 100% of original shading
        clay = np.stack([gray * 0.98, gray * 0.99, gray * 1.00], axis=-1)
        clay = np.clip(clay, 0, 255).astype(np.uint8)
        rgb_rot = clay

    alpha = (mask_rot > 127).astype(np.uint8) * 255
    ys, xs = np.where(alpha > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())

    crop_rgb = rgb_rot[y0 : y1 + 1, x0 : x1 + 1]
    crop_a = mask_rot[y0 : y1 + 1, x0 : x1 + 1]
    ch, cw = crop_rgb.shape[:2]

    avail_w = out_w * (1.0 - 2.0 * pad_frac)
    avail_h = out_h * (1.0 - 2.0 * pad_frac)
    scale = min(avail_w / cw, avail_h / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    r_rgb = cv2.resize(crop_rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)
    r_a = cv2.resize(crop_a, (nw, nh), interpolation=cv2.INTER_LINEAR)

    # Crisp antialiased composite on flat #181B20 slate
    a_f = np.clip((r_a.astype(np.float32) - 40.0) / 175.0, 0.0, 1.0)[:, :, None]
    comp = (r_rgb.astype(np.float32) * a_f + SLATE_BG.astype(np.float32)[None, None, :] * (1.0 - a_f)).astype(np.uint8)

    canvas = np.full((out_h, out_w, 3), SLATE_BG, dtype=np.uint8)
    canvas_mask = np.zeros((out_h, out_w), dtype=np.uint8)
    ox = (out_w - nw) // 2
    oy = (out_h - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = comp
    canvas_mask[oy : oy + nh, ox : ox + nw] = (r_a > 127).astype(np.uint8) * 255

    meta = {
        "angle_deg": round(angle_deg, 3),
        "crop_w_px": cw,
        "crop_h_px": ch,
        "aspect_w_over_h": round(cw / max(1, ch), 4),
        "placed_w_px": nw,
        "placed_h_px": nh,
        "bbox_xyxy": [ox, oy, ox + nw, oy + nh],
    }
    return canvas, canvas_mask, meta


def main() -> None:
    ref_full = np.asarray(open_rgb(REF_DIR / "ref_03_full_sword.jpg"))
    ref_hilt = np.asarray(open_rgb(REF_DIR / "ref_02_hilt_closeup.jpg"))

    mask_full = segment_clay_from_teal(ref_full)
    # Measure exact straight blade axis from lower 45%..90% of full sword!
    ang_full = measure_major_axis_angle_deg(mask_full, 0.45, 0.90)
    full_img, full_mask, meta_full = rotate_and_composite(ref_full, mask_full, ang_full, 900, 1600, pad_frac=0.04)

    # Double-check residual blade verticality and refine by 2nd pass!
    ang_err = measure_major_axis_angle_deg(full_mask, 0.45, 0.90)
    if abs(ang_err) > 0.15:
        ang_full += ang_err
        full_img, full_mask, meta_full = rotate_and_composite(ref_full, mask_full, ang_full, 900, 1600, pad_frac=0.04)

    # For hilt close-up, measure straight centerline from the grip + bolster + upper blade!
    # In ref_02, the sword runs diagonally from upper-right (eagle) to lower-left (blade).
    # Measure axis angle accurately using the grip cylinder + ricasso (avoiding bottom crop edge).
    mask_hilt = segment_clay_from_teal(ref_hilt)
    # Use the same camera tilt as full sword OR measure directly on the straight blade edges in ref_02
    # Let's detect the two parallel straight edges of the upper blade in ref_02 via Hough/minAreaRect
    # Wait: in Panel 4 earlier, angle=44.42 tilted the grip ~11 deg CCW (too much!).
    # So true upright angle is ~33.5 deg! Let's compute precisely from blade left/right edge lines
    # in the unclipped upper-blade zone (y = 78%..93% of original ref_02).
    h_r, w_r = mask_hilt.shape
    edges_h = cv2.Canny(mask_hilt, 50, 150)
    # Focus on bottom-left blade zone (y in [0.76*h, 0.96*h], x in [0.05*w, 0.45*w])
    blade_roi = np.zeros_like(edges_h)
    blade_roi[int(h_r * 0.76) : int(h_r * 0.96), int(w_r * 0.05) : int(w_r * 0.45)] = edges_h[
        int(h_r * 0.76) : int(h_r * 0.96), int(w_r * 0.05) : int(w_r * 0.45)
    ]
    lines = cv2.HoughLinesP(blade_roi, 1, np.pi / 360.0, threshold=30, minLineLength=45, maxLineGap=10)
    edge_angles = []
    if lines is not None:
        for ln in lines.reshape(-1, 4):
            x1, y1, x2, y2 = [int(v) for v in ln]
            # Orient vector downward (dy > 0)
            if y2 < y1:
                x1, y1, x2, y2 = x2, y2, x1, y1
            dx, dy = float(x2 - x1), float(y2 - y1)
            if dy > 20 and dx < -5:  # going down-left
                ang = math.degrees(math.atan2(-dx, dy))  # positive deg to rotate CCW -> vertical
                if 20.0 <= ang <= 45.0:
                    edge_angles.append(ang)
    ang_hilt = float(np.median(edge_angles)) if edge_angles else 33.5
    print(f"Measured raw angles: full={ang_full:.2f} deg, hilt_hough={ang_hilt:.2f} deg (n={len(edge_angles)})")
    hilt_img, hilt_mask, meta_hilt = rotate_and_composite(ref_hilt, mask_hilt, ang_hilt, 1024, 1420, pad_frac=0.05)

    # Square off the diagonal bottom crop cleanly just above the clipped blade corner
    ys_h, xs_h = np.where(hilt_mask > 0)
    y_top_h, y_bot_h = int(ys_h.min()), int(ys_h.max())
    # Scan up from bottom to find the lowest row where the blade is full-width (not diagonally clipped!)
    blade_widths = []
    for r in range(y_top_h + int((y_bot_h - y_top_h) * 0.80), y_bot_h):
        rxs = np.where(hilt_mask[r] > 0)[0]
        if len(rxs) > 10:
            blade_widths.append((r, int(rxs[-1] - rxs[0] + 1)))
    # In the ricasso/upper blade zone (82..90%), width is steady; below ~92% it narrows due to diagonal bottom border crop
    ref_bw = float(np.median([w for r, w in blade_widths[: max(1, len(blade_widths) // 2)]]))
    cut_y = y_top_h + int((y_bot_h - y_top_h) * 0.90)
    for r, bw in blade_widths:
        if bw < ref_bw * 0.90 and r > y_top_h + int((y_bot_h - y_top_h) * 0.84):
            cut_y = r - 4
            break
    hilt_img_clean = hilt_img.copy()
    hilt_mask_clean = hilt_mask.copy()
    hilt_img_clean[cut_y:, :] = SLATE_BG
    hilt_mask_clean[cut_y:, :] = 0
    # Re-center cleanly after horizontal bottom trim!
    ys_c, xs_c = np.where(hilt_mask_clean > 0)
    c_rgb = hilt_img_clean[ys_c.min() : ys_c.max() + 1, xs_c.min() : xs_c.max() + 1]
    c_m = hilt_mask_clean[ys_c.min() : ys_c.max() + 1, xs_c.min() : xs_c.max() + 1]
    hilt_final, hilt_final_mask, meta_hilt_clean = rotate_and_composite(c_rgb, c_m, 0.0, 960, 1200, pad_frac=0.06, desaturate_clay=False)

    # Also extract clean upright crop of the upper blade filigree from ref_01_title_closeup.jpg (left side)
    ref_01 = np.asarray(open_rgb(REF_DIR / "ref_01_title_closeup.jpg"))
    # Left half of ref_01 below the purple title banner shows the complete upper blade filigree + guard + wing!
    r1_h, r1_w = ref_01.shape[:2]
    r1_crop = ref_01[int(r1_h * 0.16) : int(r1_h * 0.92), int(r1_w * 0.02) : int(r1_w * 0.56)]
    Image.fromarray(r1_crop).save(CONCEPT_DIR / "ref_01_upper_blade_crop.png")

    # Extract isolated EAGLE HEAD POMMEL RGBA & slate blueprint from top of hilt_final!
    ys_hf0, xs_hf0 = np.where(hilt_final_mask > 0)
    hy0_e, hy1_e = int(ys_hf0.min()), int(ys_hf0.max())
    hh_e = hy1_e - hy0_e
    # Eagle head + scalloped neck collar sits in top 29% of hilt_final, centered around grip axis
    # Keep only the eagle head + neck bolster (exclude the detached leftmost feather tip of the knuckle-fin!)
    eagle_rgb = hilt_final.copy()
    eagle_m = hilt_final_mask.copy()
    eagle_y_cut = hy0_e + int(hh_e * 0.305)
    eagle_m[eagle_y_cut:, :] = 0
    eagle_rgb[eagle_y_cut:, :] = SLATE_BG
    # Isolate connected components in top 30.5%: the eagle head is the main central-right component!
    n_cc, cc_lbl, cc_stats, cc_cent = cv2.connectedComponentsWithStats(eagle_m, connectivity=8)
    if n_cc > 1:
        # Pick largest component (the eagle head + bolster)
        best_cc = 1 + int(np.argmax(cc_stats[1:, cv2.CC_STAT_AREA]))
        eagle_m = (cc_lbl == best_cc).astype(np.uint8) * 255
        eagle_rgb[eagle_m == 0] = SLATE_BG
    ey, ex = np.where(eagle_m > 0)
    e_crop_rgb = eagle_rgb[ey.min() : ey.max() + 1, ex.min() : ex.max() + 1]
    e_crop_m = eagle_m[ey.min() : ey.max() + 1, ex.min() : ex.max() + 1]
    eagle_final, eagle_final_mask, meta_eagle = rotate_and_composite(
        e_crop_rgb, e_crop_m, 0.0, 768, 768, pad_frac=0.12, desaturate_clay=False
    )
    p_eagle = CONCEPT_DIR / "concept_03_eagle_pommel_ortho.png"
    Image.fromarray(eagle_final).save(p_eagle)

    # Also extract zoomed isolated EAGLE HEAD POMMEL from the top of the rotated hilt!
    # Eagle head + scalloped neck + top bolster ring sits in the top ~30% of hilt_final,
    # Wait: the tall 3-tip knuckle fin tip rises slightly behind/left of the eagle head!
    # Let's measure exact bounding boxes of the key anatomical landmarks on BOTH full_mask and hilt_final_mask!
    ys_f, xs_f = np.where(full_mask > 0)
    fy0, fy1 = int(ys_f.min()), int(ys_f.max())
    fh = fy1 - fy0
    # Measure width at every 2% along full sword height (1050 mm target)
    full_profile = []
    for pct in range(0, 101, 2):
        r = min(full_mask.shape[0] - 1, fy0 + int(fh * pct / 100.0))
        rxs = np.where(full_mask[r] > 0)[0]
        if len(rxs):
            w_mm = (rxs[-1] - rxs[0] + 1) * (1050.0 / fh)
            cx_px = 0.5 * (rxs[0] + rxs[-1])
            full_profile.append({
                "pct_from_top": pct,
                "z_mm_from_tip": round(1050.0 * (1.0 - pct / 100.0), 1),
                "width_mm": round(w_mm, 1),
                "x_left_px": int(rxs[0]),
                "x_right_px": int(rxs[-1]),
            })

    # Find blade center X in full_mask (median of midpoints in lower 50%..88%)
    blade_cxs = []
    for r in range(fy0 + int(fh * 0.50), fy0 + int(fh * 0.88)):
        rxs = np.where(full_mask[r] > 0)[0]
        if len(rxs) > 4:
            blade_cxs.append(0.5 * (rxs[0] + rxs[-1]))
    blade_cx_full = float(np.median(blade_cxs))
    mm_per_px_full = 1050.0 / fh

    # Blade center X in hilt_final_mask (bottom 15% of hilt_final_mask = straight upper blade!)
    ys_hf, xs_hf = np.where(hilt_final_mask > 0)
    hy0, hy1 = int(ys_hf.min()), int(ys_hf.max())
    hh = hy1 - hy0
    hilt_blade_cxs = []
    hilt_blade_ws = []
    for r in range(hy0 + int(hh * 0.86), hy1 - 4):
        rxs = np.where(hilt_final_mask[r] > 0)[0]
        if len(rxs) > 10:
            hilt_blade_cxs.append(0.5 * (rxs[0] + rxs[-1]))
            hilt_blade_ws.append(rxs[-1] - rxs[0] + 1)
    blade_cx_hilt = float(np.median(hilt_blade_cxs))
    blade_w_hilt_px = float(np.median(hilt_blade_ws))

    # Measure blade width near ricasso in full_mask (around pct=32%..38% from top)
    ricasso_ws_mm = [p["width_mm"] for p in full_profile if 32 <= p["pct_from_top"] <= 40]
    blade_w_full_mm = float(np.median(ricasso_ws_mm)) if ricasso_ws_mm else 52.0
    # Compute exact real-world height of the cropped hilt_final blueprint!
    mm_per_px_hilt = blade_w_full_mm / max(1.0, blade_w_hilt_px)
    hilt_height_mm = hh * mm_per_px_hilt

    # Save blueprints
    p_full = CONCEPT_DIR / "concept_01_full_sword_ortho_front.png"
    p_hilt = CONCEPT_DIR / "concept_02_hilt_ortho_front.png"
    Image.fromarray(full_img).save(p_full)
    Image.fromarray(hilt_final).save(p_hilt)

    # Also save a contact sheet with measurement gridlines so we can visually verify exact verticality & crop!
    def draw_axis_overlay(im: np.ndarray, cx: float) -> Image.Image:
        ov = im.copy()
        h_i, w_i = ov.shape[:2]
        cv2.line(ov, (int(round(cx)), 0), (int(round(cx)), h_i - 1), (0, 210, 255), 2)
        for frac in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
            y = int(round(h_i * frac))
            cv2.line(ov, (0, y), (w_i - 1, y), (70, 90, 110), 1)
        return Image.fromarray(ov)

    sheet_p = CONCEPT_DIR / "blueprints_verification_sheet.jpg"
    compose_grid_sheet(
        [
            ("1. FULL SWORD 0° ORTHO (CLEAN)", open_rgb(p_full)),
            ("2. HILT + RICASSO 0° ORTHO (CLEAN)", open_rgb(p_hilt)),
            ("3. HILT + AXIS GRID", draw_axis_overlay(hilt_final, blade_cx_hilt)),
            ("4. ISOLATED EAGLE POMMEL (0° PROFILE)", open_rgb(p_eagle)),
        ],
        sheet_p,
        cols=2,
        tile_size=(640, 800),
        title="Favonius Sword — Ground-Truth 0° Orthographic Clay Blueprints",
    )

    measurements = {
        "target_full_length_mm": 1050.0,
        "full_sword_meta": meta_full,
        "hilt_meta": meta_hilt_clean,
        "mm_per_px_full": round(mm_per_px_full, 4),
        "blade_cx_full_px": round(blade_cx_full, 1),
        "ricasso_blade_width_mm": round(blade_w_full_mm, 1),
        "hilt_blueprint_height_mm": round(hilt_height_mm, 1),
        "mm_per_px_hilt": round(mm_per_px_hilt, 4),
        "blade_cx_hilt_px": round(blade_cx_hilt, 1),
        "full_width_profile_mm": full_profile,
    }
    (CONCEPT_DIR / "measurements.json").write_text(json.dumps(measurements, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in measurements.items() if k != "full_width_profile_mm"}, indent=2))
    print("\nKEY WIDTHS ALONG FULL 1050mm SWORD:")
    for p in full_profile:
        print(f"  top={p['pct_from_top']:3d}% (Z={p['z_mm_from_tip']:6.1f}mm): W={p['width_mm']:5.1f}mm")


if __name__ == "__main__":
    main()
