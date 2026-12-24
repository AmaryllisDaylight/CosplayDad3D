#!/usr/bin/env python3
"""
MW_304A — 3-View Sub-Pixel Blueprint Extractor
==============================================
Extracts exact parametric boundary splines, horn silhouettes, sculpted nose/side profile,
open cat-eye cutouts, deeply recessed grin & interlocking teeth, asymmetric purple markings,
and uniform bowl wall thickness directly from the user's 3 orthographic reference images
(`ref_front.jpg`, `ref_side.jpg`, `ref_back.jpg`).

Outputs (all saved on Google Drive in the AutoLab session `00_Blueprint/` folder):
  - `concept_front_open_eyes.png` : Exact front concept with eye sockets opened cleanly as voids
  - `concept_3view_ref.jpg`       : 3-panel Front + Side + Back reference sheet for blind judging
  - `mw304a_3view_blueprint.json` : All symmetrized front/side/back curves & anatomical calibration
  - `blueprint_overlay_proof.png` : 3-panel visual verification proof of traced contours
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.signal import savgol_filter

from cosplaydad.config import find_drive_root


DRIVE_ROOT = find_drive_root()
SESSION_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "MW_304A_Jester_Mask_AutoLab"
BP_DIR = SESSION_DIR / "00_Blueprint"
BP_DIR.mkdir(parents=True, exist_ok=True)


def clean_largest_mask(rgb: np.ndarray, thr: int = 28) -> np.ndarray:
    gray = rgb.mean(axis=2)
    m = gray > thr
    lbl, n = ndimage.label(m)
    sizes = ndimage.sum(m, lbl, range(1, n + 1))
    main = lbl == (int(np.argmax(sizes)) + 1)
    return ndimage.binary_fill_holes(main)


def smooth_1d(arr: np.ndarray, win: int = 11, poly: int = 3) -> np.ndarray:
    n = len(arr)
    w = min(win, n if n % 2 == 1 else n - 1)
    if w < poly + 2:
        return arr.copy()
    return savgol_filter(arr, window_length=w, polyorder=poly, mode="interp")


def extract_front_features(f_rgb: np.ndarray) -> Tuple[Dict, np.ndarray]:
    H, W = f_rgb.shape[:2]
    fm = clean_largest_mask(f_rgb, thr=28)
    fys, fxs = np.where(fm)
    ymin, ymax = int(fys.min()), int(fys.max())
    xmin, xmax = int(fxs.min()), int(fxs.max())

    # Exact symmetry centerline from the clean face mid-band (y = 380..940)
    cxs = []
    for y in range(380, 940, 4):
        xs = np.where(fm[y])[0]
        if len(xs) > 10:
            cxs.append(0.5 * (xs[0] + xs[-1]))
    cx = float(np.median(cxs))

    # --- 1. Detect eye sockets (black recess + glowing magenta pupils) ---
    r, g, b = f_rgb[:, :, 0].astype(float), f_rgb[:, :, 1].astype(float), f_rgb[:, :, 2].astype(float)
    gray = f_rgb.mean(axis=2)
    hsv = cv2.cvtColor(f_rgb, cv2.COLOR_RGB2HSV)

    magenta = (r > 130) & (b > 110) & (g < 100) & fm
    # Dark socket interior (exclude purple eye diamond which has high saturation and mid-value)
    # Inside eye sockets: either magenta glow OR very dark (gray < 48 and low saturation or dark purple shadow)
    # Let's segment specifically in the two eye windows using luminance + magenta, keeping the crisp eyelid rim!
    eye_dark = ((gray < 46) | magenta) & fm
    eye_dark[:490, :] = False
    eye_dark[625:, :] = False
    # Exclude nose bridge center
    eye_dark[:, int(cx - 42):int(cx + 42)] = False

    # Close small gaps between dark lid edge and magenta pupil, then take the 2 largest components (L & R eyes)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    eye_closed = cv2.morphologyEx(eye_dark.astype(np.uint8) * 255, cv2.MORPH_CLOSE, kernel) > 0
    eye_closed = ndimage.binary_fill_holes(eye_closed)

    lbl_e, ne = ndimage.label(eye_closed)
    eye_comps = []
    for i in range(1, ne + 1):
        ys, xs = np.where(lbl_e == i)
        if len(xs) > 1200:
            eye_comps.append((float(xs.mean()), i, len(xs)))
    eye_comps.sort(key=lambda t: t[0])
    assert len(eye_comps) == 2, f"Expected 2 eyes, found {eye_comps}"
    eye_L_mask = lbl_e == eye_comps[0][1]
    eye_R_mask = lbl_e == eye_comps[1][1]

    # Symmetrize eye mask cleanly across cx (average L and flipped R) so CAD eyes are 100% bilaterally symmetric!
    # Shift-mirror eye_L_mask across cx
    def mirror_mask(mask_in: np.ndarray, center_x: float) -> np.ndarray:
        out = np.zeros_like(mask_in)
        ys, xs = np.where(mask_in)
        xm = np.round(2.0 * center_x - xs).astype(int)
        ok = (xm >= 0) & (xm < mask_in.shape[1])
        out[ys[ok], xm[ok]] = True
        return out

    # Note: Right eye has dark purple diamond directly overlapping upper/lower edge, so viewer-LEFT eye (`eye_L_mask`, on pure white skin!)
    # has the cleanest, sharpest eyelid boundary! Let's inspect BOTH and compare!
    eye_L_mir = mirror_mask(eye_L_mask, cx)
    # Build exact open-eye contour from the crisp clean viewer-left eye (pure white contrast) + slight check against right eye
    ys_el, xs_el = np.where(eye_L_mask)
    ys_er, xs_er = np.where(eye_R_mask)
    print(f"Eye L (clean white bg): x=[{xs_el.min()}..{xs_el.max()}] (dx=[{xs_el.min()-cx:.1f}..{xs_el.max()-cx:.1f}]), y=[{ys_el.min()}..{ys_el.max()}]")
    print(f"Eye R (purple bg):      x=[{xs_er.min()}..{xs_er.max()}] (dx=[{xs_er.min()-cx:.1f}..{xs_er.max()-cx:.1f}]), y=[{ys_er.min()}..{ys_er.max()}]")

    # Use clean union/intersection-guided symmetric eye mask anchored on clean viewer-left eye
    # Extract upper and lower eyelid curves y_up(dx), y_lo(dx) for positive dx = cx - x
    dx_eye_min = int(math.ceil(cx - xs_el.max()))
    dx_eye_max = int(math.floor(cx - xs_el.min()))
    eye_dxs, eye_yup, eye_ylo = [], [], []
    for dx_i in range(dx_eye_min, dx_eye_max + 1):
        xi = int(round(cx - dx_i))
        col_ys = np.where(eye_L_mask[:, xi])[0]
        if len(col_ys) >= 2:
            eye_dxs.append(float(dx_i))
            eye_yup.append(float(col_ys.min()))
            eye_ylo.append(float(col_ys.max()))
    eye_dxs = np.array(eye_dxs)
    eye_yup = smooth_1d(np.array(eye_yup), win=11, poly=2)
    eye_ylo = smooth_1d(np.array(eye_ylo), win=11, poly=2)
    # Ensure tips meet cleanly
    y_mid_in = 0.5 * (eye_yup[0] + eye_ylo[0])
    y_mid_out = 0.5 * (eye_yup[-1] + eye_ylo[-1])
    eye_yup[0] = eye_ylo[0] = y_mid_in
    eye_yup[-1] = eye_ylo[-1] = y_mid_out

    # Eye vertical reference y_eye = pupil midline
    ys_m1, xs_m1 = np.where(magenta & eye_L_mask)
    ys_m2, xs_m2 = np.where(magenta & eye_R_mask)
    y_eye = 0.5 * (float(ys_m1.mean()) + float(ys_m2.mean()))
    dx_pupil = 0.5 * (abs(float(xs_m1.mean()) - cx) + abs(float(xs_m2.mean()) - cx))
    print(f"Symmetry cx={cx:.2f}, y_eye={y_eye:.2f}, dx_pupil={dx_pupil:.2f} px")

    # --- 2. Build clean open-eye concept image for AutoLab vision_diff ---
    open_eye_rgb = f_rgb.copy()
    # Mask both symmetric eyes cleanly to pure black (0, 0, 0)
    eye_sym_poly_L = np.vstack([
        np.column_stack([cx - eye_dxs, eye_yup]),
        np.column_stack([cx - eye_dxs[::-1], eye_ylo[::-1]]),
    ]).astype(np.int32)
    eye_sym_poly_R = np.vstack([
        np.column_stack([cx + eye_dxs, eye_yup]),
        np.column_stack([cx + eye_dxs[::-1], eye_ylo[::-1]]),
    ]).astype(np.int32)
    cv2.fillPoly(open_eye_rgb, [eye_sym_poly_L, eye_sym_poly_R], (0, 0, 0))
    # Also clean corner vignette strictly outside fm to pure black so vision_diff mask is surgical
    open_eye_rgb[~fm] = (0, 0, 0)
    Image.fromarray(open_eye_rgb).save(BP_DIR / "concept_front_open_eyes.png")

    # --- 3. Extract outer silhouette, crown arch, and horn profiles (symmetrized) ---
    # Split vertically into:
    #   - Horn tips to crown top (where there are 2 separate runs)
    #   - Crown notch / valley (3 runs: horn_L, crown, horn_R)
    #   - Merged forehead + horns down to temple junction, then face down to chin
    horn_rows = []
    crown_pts = []
    face_outer_pts = []

    # Find crown apex (highest white pixel near x = cx)
    crown_col = np.where(fm[:, int(round(cx))])[0]
    y_crown_top = int(crown_col.min())
    y_chin_bot = int(crown_col.max())
    print(f"Crown apex y={y_crown_top} (dy={y_crown_top-y_eye:.1f}), Chin bottom y={y_chin_bot} (dy={y_chin_bot-y_eye:.1f})")

    # Trace symmetric outer contour (x_outer(y) as positive distance from cx) from y_horn_tip to y_chin_bot
    # First find exact horn tip y (average of left and right peaks)
    left_half = fm[:, :int(cx)]
    right_half = fm[:, int(cx):]
    y_tip_L = int(np.where(left_half)[0].min())
    y_tip_R = int(np.where(right_half)[0].min())
    x_tip_L = float(np.where(left_half[y_tip_L])[0].mean())
    x_tip_R = float(int(cx) + np.where(right_half[y_tip_R])[0].mean())
    y_horn_tip = 0.5 * (y_tip_L + y_tip_R)
    dx_horn_tip = 0.5 * ((cx - x_tip_L) + (x_tip_R - cx))
    print(f"Horn tips: y_L={y_tip_L} (dx={cx-x_tip_L:.1f}), y_R={y_tip_R} (dx={x_tip_R-cx:.1f}) -> avg y={y_horn_tip:.1f}, dx={dx_horn_tip:.1f}")

    # Trace horn inner & outer edges from y_horn_tip down to where inner edge meets the crown (~y=268)
    horn_y, horn_dx_in, horn_dx_out = [], [], []
    y_horn_start = int(math.ceil(max(y_tip_L, y_tip_R))) + 1
    for y in range(y_horn_start, 310, 2):
        # Left side runs
        xs_l = np.where(fm[y, :int(cx - 5)])[0]
        xs_r = np.where(fm[y, int(cx + 5):])[0] + int(cx + 5)
        if len(xs_l) == 0 or len(xs_r) == 0:
            continue
        # First contiguous run from outside inward = horn!
        splits_l = np.where(np.diff(xs_l) > 2)[0] + 1
        runs_l = np.split(xs_l, splits_l)
        splits_r = np.where(np.diff(xs_r) > 2)[0] + 1
        runs_r = np.split(xs_r, splits_r)
        r_l = runs_l[0]    # leftmost run = left horn
        r_r = runs_r[-1]   # rightmost run = right horn
        dx_o = 0.5 * ((cx - r_l[0]) + (r_r[-1] - cx))
        if len(runs_l) >= 2 and len(runs_r) >= 2:
            dx_i = 0.5 * ((cx - r_l[-1]) + (r_r[0] - cx))
            horn_y.append(float(y))
            horn_dx_out.append(float(dx_o))
            horn_dx_in.append(float(dx_i))
        elif y < y_crown_top:
            dx_i = 0.5 * ((cx - r_l[-1]) + (r_r[0] - cx))
            horn_y.append(float(y))
            horn_dx_out.append(float(dx_o))
            horn_dx_in.append(float(dx_i))
        else:
            break

    # Trace face outer contour from y=250 to y_chin_bot (using symmetrized outer boundary of fm)
    face_y, face_dx_out = [], []
    for y in range(y_horn_start, y_chin_bot + 1, 2):
        xs = np.where(fm[y])[0]
        if len(xs) < 2:
            continue
        dx_o = 0.5 * ((cx - xs[0]) + (xs[-1] - cx))
        face_y.append(float(y))
        face_dx_out.append(float(dx_o))

    # --- 4. Detect the visible horn base crease on the front forehead (dark shadow crease around horn root!) ---
    # Looking at ref_front.jpg:
    # Left horn base sits around y=[260..410], inner crease near x~358 (dx~126), bottom crease near y~415 (dx~210), outer edge merges near y~360
    # Let's sample luminance gradient inside the horn root zone on left & right sides!
    # Also check ref_back.jpg for the exact clean oval rim of the face shell WITHOUT the horns!

    # --- 5. Detect asymmetric purple markings directly from HSV ---
    purple = (hsv[:, :, 0] >= 122) & (hsv[:, :, 0] <= 168) & (hsv[:, :, 1] >= 75) & (hsv[:, :, 2] >= 35) & (~magenta) & fm
    # Remove any pixels inside the open eye polygons
    eye_union_u8 = np.zeros((H, W), dtype=np.uint8)
    cv2.fillPoly(eye_union_u8, [eye_sym_poly_L, eye_sym_poly_R], 255)
    purple = purple & (eye_union_u8 == 0)

    lbl_p, np_ = ndimage.label(purple)
    purple_polys = {}
    for i in range(1, np_ + 1):
        comp = (lbl_p == i)
        area = int(comp.sum())
        if area < 400:
            continue
        ys, xs = np.where(comp)
        px_cx, px_cy = float(xs.mean()), float(ys.mean())
        cnts, _ = cv2.findContours(comp.astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cnt = max(cnts, key=cv2.contourArea)
        eps = 0.008 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
        # Classify each purple marking
        if px_cx < cx and px_cy < 750:
            name = "left_cheek_diamond"
        elif px_cx > cx and px_cy < y_eye:
            name = "right_eye_upper_peak"
        elif px_cx > cx and px_cy >= y_eye and px_cy < 750:
            name = "right_eye_lower_w"
        elif px_cx < cx and px_cy >= 750:
            name = "chin_stripe_left"
        else:
            name = "chin_stripe_right"
        pts_rel = [[round(float(p[0] - cx), 2), round(float(p[1] - y_eye), 2)] for p in approx]
        purple_polys[name] = {
            "area": area,
            "bbox_dx_dy": [
                round(float(xs.min() - cx), 1),
                round(float(xs.max() - cx), 1),
                round(float(ys.min() - y_eye), 1),
                round(float(ys.max() - y_eye), 1),
            ],
            "vertices_dx_dy": pts_rel,
        }
        print(f"Purple [{name}]: n_verts={len(pts_rel)}, bbox_dx_dy={purple_polys[name]['bbox_dx_dy']}, verts={pts_rel}")

    # --- 6. Detect Mouth Envelope & Teeth from front image ---
    # Mouth sits in y=[680..910], x=[265..705]. Look for dark mouth border & tooth divider lines!
    mouth_roi = gray[670:920, :]
    # Dark lip border: gray < 85 (excluding purple chin stripes)
    dark_m = (gray < 85) & fm & (~purple)
    dark_m[:675, :] = False
    dark_m[915:, :] = False
    dark_m[:, :255] = False
    dark_m[:, 715:] = False
    # Fill mouth interior to get exact upper & lower lip curves
    k_m = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mouth_closed = cv2.morphologyEx(dark_m.astype(np.uint8) * 255, cv2.MORPH_CLOSE, k_m) > 0
    # Find largest connected component = mouth!
    lbl_mo, nmo = ndimage.label(mouth_closed)
    sizes_mo = ndimage.sum(mouth_closed, lbl_mo, range(1, nmo + 1))
    mouth_main = lbl_mo == (int(np.argmax(sizes_mo)) + 1)
    mouth_filled = ndimage.binary_fill_holes(mouth_main)
    ys_mo, xs_mo = np.where(mouth_filled)
    print(f"Mouth filled bbox: x=[{xs_mo.min()}..{xs_mo.max()}] (dx=[{xs_mo.min()-cx:.1f}..{xs_mo.max()-cx:.1f}]), y=[{ys_mo.min()}..{ys_mo.max()}] (dy=[{ys_mo.min()-y_eye:.1f}..{ys_mo.max()-y_eye:.1f}])")

    # Sample symmetrized upper & lower lip y(dx) from dx=0 to max_dx
    mouth_max_dx = int(min(cx - xs_mo.min(), xs_mo.max() - cx))
    m_dxs, m_yup, m_ylo = [], [], []
    for dx_i in range(0, mouth_max_dx + 1, 2):
        xl = int(round(cx - dx_i))
        xr = int(round(cx + dx_i))
        yl = np.where(mouth_filled[:, xl])[0]
        yr = np.where(mouth_filled[:, xr])[0]
        if len(yl) >= 2 and len(yr) >= 2:
            m_dxs.append(float(dx_i))
            m_yup.append(0.5 * (float(yl.min()) + float(yr.min())))
            m_ylo.append(0.5 * (float(yl.max()) + float(yr.max())))
    m_dxs = np.array(m_dxs)
    m_yup = smooth_1d(np.array(m_yup), win=11, poly=2)
    m_ylo = smooth_1d(np.array(m_ylo), win=11, poly=2)

    # Detect individual bright white teeth inside the mouth to count exact tooth tips & valleys!
    teeth_white = (gray > 135) & mouth_filled
    teeth_white = ndimage.binary_erosion(teeth_white, iterations=1)
    lbl_t, nt = ndimage.label(teeth_white)
    teeth_blobs = []
    for i in range(1, nt + 1):
        ys, xs = np.where(lbl_t == i)
        if len(xs) > 45:
            # Classify upper vs lower tooth by comparing centroid y to local mouth midline!
            tx = float(xs.mean())
            ty = float(ys.mean())
            tdx = abs(tx - cx)
            yu_loc = float(np.interp(tdx, m_dxs, m_yup))
            yl_loc = float(np.interp(tdx, m_dxs, m_ylo))
            ym_loc = 0.5 * (yu_loc + yl_loc)
            row_tag = "UPPER" if ty < ym_loc else "LOWER"
            teeth_blobs.append((round(tx - cx, 1), round(ty - y_eye, 1), row_tag, int(len(xs)),
                                round(float(xs.min() - cx), 1), round(float(xs.max() - cx), 1),
                                round(float(ys.min() - y_eye), 1), round(float(ys.max() - y_eye), 1)))
    teeth_blobs.sort(key=lambda t: t[0])
    print(f"Detected {len(teeth_blobs)} teeth inside mouth:")
    for tb in teeth_blobs:
        print(f"  {tb[2]:5s} dx={tb[0]:+6.1f} dy={tb[1]:+6.1f} area={tb[3]:4d} x=[{tb[4]:+6.1f}..{tb[5]:+6.1f}] y=[{tb[6]:+6.1f}..{tb[7]:+6.1f}]")

    front_data = {
        "image_wh": [W, H],
        "cx": round(cx, 2),
        "y_eye": round(y_eye, 2),
        "dx_pupil": round(dx_pupil, 2),
        "bbox": [xmin, xmax, ymin, ymax],
        "y_horn_tip_dy": round(y_horn_tip - y_eye, 2),
        "dx_horn_tip": round(dx_horn_tip, 2),
        "y_crown_top_dy": round(y_crown_top - y_eye, 2),
        "y_chin_bot_dy": round(y_chin_bot - y_eye, 2),
        "eye_curve_dx": [round(float(v), 2) for v in eye_dxs[::4]],
        "eye_yup_dy": [round(float(v - y_eye), 2) for v in eye_yup[::4]],
        "eye_ylo_dy": [round(float(v - y_eye), 2) for v in eye_ylo[::4]],
        "horn_dy": [round(float(v - y_eye), 2) for v in horn_y[::2]],
        "horn_dx_out": [round(float(v), 2) for v in horn_dx_out[::2]],
        "horn_dx_in": [round(float(v), 2) for v in horn_dx_in[::2]],
        "face_outer_dy": [round(float(v - y_eye), 2) for v in face_y[::4]],
        "face_outer_dx": [round(float(v), 2) for v in face_dx_out[::4]],
        "mouth_dx": [round(float(v), 2) for v in m_dxs[::3]],
        "mouth_yup_dy": [round(float(v - y_eye), 2) for v in m_yup[::3]],
        "mouth_ylo_dy": [round(float(v - y_eye), 2) for v in m_ylo[::3]],
        "purple_polys": purple_polys,
        "teeth_blobs": teeth_blobs,
    }
    return front_data, open_eye_rgb


def extract_side_features(s_rgb: np.ndarray, front_data: Dict) -> Dict:
    H, W = s_rgb.shape[:2]
    sm = clean_largest_mask(s_rgb, thr=28)
    sys_, sxs = np.where(sm)
    ymin, ymax = int(sys_.min()), int(sys_.max())
    xmin, xmax = int(sxs.min()), int(sxs.max())

    # Map side y linearly to front normalized dy using total horn-tip-to-chin height!
    f_h = front_data["y_chin_bot_dy"] - front_data["y_horn_tip_dy"]
    s_h = float(ymax - ymin)
    scale_s2f = f_h / s_h

    def sy_to_dy(y_px: float) -> float:
        return front_data["y_horn_tip_dy"] + (y_px - ymin) * scale_s2f

    # Detect nose tip (leftmost pixel in y=[600..800])
    nose_band = sm[600:800, :]
    nys, nxs = np.where(nose_band)
    idx_nose = int(np.argmin(nxs))
    x_nose = int(nxs[idx_nose])
    y_nose = 600 + int(nys[idx_nose])

    # Detect back rim maximum x (rightmost pixel = rear temple rim)
    x_back_max = int(xmax)
    y_back_max = int(np.median(sys_[sxs == xmax]))

    # Sample front-most edge x_front(y) and back-most edge x_back(y) in side view (relative to x_nose = 0!)
    # Positive depth_px = rearward (+Y in 3D mask coords!)
    # Note: above y ~ 260 are the horns! Let's trace BOTH full silhouette AND the near-side horn specifically!
    ys_prof = list(range(ymin + 2, ymax - 1, 6))
    prof_dy, prof_front, prof_back = [], [], []
    for y in ys_prof:
        xs = np.where(sm[y])[0]
        if len(xs) >= 2:
            prof_dy.append(round(sy_to_dy(y), 2))
            prof_front.append(round((float(xs[0]) - x_nose) * scale_s2f, 2))
            prof_back.append(round((float(xs[-1]) - x_nose) * scale_s2f, 2))

    # Also find the near-side horn tip vs far-side horn tip in side view!
    # In side view (looking at wearer's LEFT profile):
    #   - Topmost run at y=36..100 is the near horn (higher in perspective or slightly shifted)
    #   - Second run at y=96..186 is the far horn
    print(f"Side view: y=[{ymin}..{ymax}] (h={s_h:.0f}, scale_s2f={scale_s2f:.4f})")
    print(f"Side Nose Tip: x={x_nose}, y={y_nose} -> dy_front={sy_to_dy(y_nose):.1f}")
    print(f"Side Back Max: x={x_back_max}, y={y_back_max} -> dy_front={sy_to_dy(y_back_max):.1f}, total_depth_front_px={(x_back_max-x_nose)*scale_s2f:.1f}")

    # Inspect key side profile landmarks (brow dip / nasion, forehead, nose tip, upper lip, chin, rear crown rim, rear temple rim, rear jaw)
    for dy_target in [-340, -280, -200, -120, -60, 0, 50, 100, 145, 175, 220, 280, 340, 395]:
        y_q = int(round(ymin + (dy_target - front_data["y_horn_tip_dy"]) / scale_s2f))
        if 0 <= y_q < H:
            xs = np.where(sm[y_q])[0]
            if len(xs):
                df = (xs[0] - x_nose) * scale_s2f
                db = (xs[-1] - x_nose) * scale_s2f
                print(f"  side dy={dy_target:+4d}: front={df:+6.1f} px, back={db:+6.1f} px, span={db-df:5.1f} px")

    return {
        "image_wh": [W, H],
        "scale_s2f": round(scale_s2f, 5),
        "nose_tip_dy": round(sy_to_dy(y_nose), 2),
        "total_depth_px": round((x_back_max - x_nose) * scale_s2f, 2),
        "prof_dy": prof_dy,
        "prof_front_px": prof_front,
        "prof_back_px": prof_back,
    }


def extract_back_features(b_rgb: np.ndarray, front_data: Dict) -> Dict:
    H, W = b_rgb.shape[:2]
    bm = clean_largest_mask(b_rgb, thr=28)
    bys, bxs = np.where(bm)
    ymin, ymax = int(bys.min()), int(bys.max())
    xmin, xmax = int(bxs.min()), int(bxs.max())
    cx = 0.5 * (xmin + xmax)

    f_h = front_data["y_chin_bot_dy"] - front_data["y_horn_tip_dy"]
    b_h = float(ymax - ymin)
    scale_b2f = f_h / b_h

    def by_to_dy(y_px: float) -> float:
        return front_data["y_horn_tip_dy"] + (y_px - ymin) * scale_b2f

    # In back view, the clean bright oval rim of the face shell stands out sharply from the concave interior!
    # The crown top of the face bowl is at x = cx!
    crown_ys = np.where(bm[:, int(round(cx))])[0]
    y_bowl_top = int(crown_ys.min())
    y_bowl_bot = int(crown_ys.max())
    print(f"Back bowl: top y={y_bowl_top} (dy={by_to_dy(y_bowl_top):.1f}), bot y={y_bowl_bot} (dy={by_to_dy(y_bowl_bot):.1f}), width={(xmax-xmin)*scale_b2f:.1f} px")

    # Trace outer width of face bowl (below horns, from y_bowl_top to y_bowl_bot)
    # Note: around y=250..360 the horns stick out slightly behind the upper oval rim!
    # Let's check exact rim thickness from brightness ridge near y=500 (brightest strip at edge)
    gray_b = b_rgb.mean(axis=2)
    row_500 = gray_b[500, :]
    xs_500 = np.where(bm[500])[0]
    # Look at bright rim band on left edge
    left_strip = row_500[xs_500[0]:xs_500[0] + 40]
    print(f"Back left rim brightness profile at y=500 (first 25 px): {[int(v) for v in left_strip[:25]]}")

    # Trace face bowl ellipse outline from back view (y = y_bowl_top .. y_bowl_bot)
    # Below y=370 there are no horns sticking out; above y=370 the rim is a bright ridge!
    bowl_dy, bowl_dx = [], []
    for y in range(y_bowl_top, y_bowl_bot + 1, 8):
        xs = np.where(bm[y])[0]
        if len(xs) >= 2:
            dx_o = 0.5 * ((cx - xs[0]) + (xs[-1] - cx)) * scale_b2f
            bowl_dy.append(round(by_to_dy(y), 2))
            bowl_dx.append(round(dx_o, 2))

    return {
        "image_wh": [W, H],
        "scale_b2f": round(scale_b2f, 5),
        "bowl_top_dy": round(by_to_dy(y_bowl_top), 2),
        "bowl_bot_dy": round(by_to_dy(y_bowl_bot), 2),
        "bowl_dy": bowl_dy,
        "bowl_dx": bowl_dx,
    }


def main():
    f_rgb = np.asarray(Image.open(SESSION_DIR / "ref_front.jpg").convert("RGB"))
    s_rgb = np.asarray(Image.open(SESSION_DIR / "ref_side.jpg").convert("RGB"))
    b_rgb = np.asarray(Image.open(SESSION_DIR / "ref_back.jpg").convert("RGB"))

    front_data, open_eye_rgb = extract_front_features(f_rgb)
    side_data = extract_side_features(s_rgb, front_data)
    back_data = extract_back_features(b_rgb, front_data)

    bp = {
        "front": front_data,
        "side": side_data,
        "back": back_data,
    }
    (BP_DIR / "mw304a_3view_blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")

    # Compose 3-view reference sheet (Front open-eye + Side + Back) for blind judging!
    h_tgt = 720
    panels = []
    for arr, label in [
        (open_eye_rgb, "FRONT (OPEN EYE HOLES)"),
        (s_rgb, "LEFT SIDE PROFILE"),
        (b_rgb, "BACK BOWL"),
    ]:
        im = Image.fromarray(arr)
        w_new = int(round(im.width * (h_tgt / im.height)))
        im = im.resize((w_new, h_tgt), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (w_new, h_tgt + 34), (16, 19, 25))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 8), label, fill=(240, 215, 140))
        canvas.paste(im, (0, 34))
        panels.append(canvas)

    pad = 8
    tot_w = sum(p.width for p in panels) + pad * (len(panels) + 1)
    ref_sheet = Image.new("RGB", (tot_w, h_tgt + 34 + 2 * pad), (10, 12, 16))
    x_cur = pad
    for p in panels:
        ref_sheet.paste(p, (x_cur, pad))
        x_cur += p.width + pad
    ref_sheet.save(BP_DIR / "concept_3view_ref.jpg", quality=93)

    # Compose blueprint overlay proof on front image
    ov = f_rgb.copy()
    cx = front_data["cx"]
    ye = front_data["y_eye"]
    # Draw eye curves (cyan)
    edxs = np.array(front_data["eye_curve_dx"])
    eyu = np.array(front_data["eye_yup_dy"]) + ye
    eyl = np.array(front_data["eye_ylo_dy"]) + ye
    for sign in (-1, +1):
        pts = np.vstack([
            np.column_stack([cx + sign * edxs, eyu]),
            np.column_stack([cx + sign * edxs[::-1], eyl[::-1]]),
        ]).astype(np.int32)
        cv2.polylines(ov, [pts], True, (0, 255, 255), 2)
    # Draw mouth envelope (lime)
    mdxs = np.array(front_data["mouth_dx"])
    myu = np.array(front_data["mouth_yup_dy"]) + ye
    myl = np.array(front_data["mouth_ylo_dy"]) + ye
    m_pts = np.vstack([
        np.column_stack([cx - mdxs[::-1], myu[::-1]]),
        np.column_stack([cx + mdxs[1:], myu[1:]]),
        np.column_stack([cx + mdxs[::-1], myl[::-1]]),
        np.column_stack([cx - mdxs[1:], myl[1:]]),
    ]).astype(np.int32)
    cv2.polylines(ov, [m_pts], True, (0, 255, 100), 2)
    # Draw purple markings (yellow)
    for nm, pd in front_data["purple_polys"].items():
        pts = np.array([[cx + p[0], ye + p[1]] for p in pd["vertices_dx_dy"]], dtype=np.int32)
        cv2.polylines(ov, [pts], True, (255, 230, 40), 2)
    # Draw face outer silhouette (magenta)
    fdy = np.array(front_data["face_outer_dy"]) + ye
    fdx = np.array(front_data["face_outer_dx"])
    for sign in (-1, +1):
        pts = np.column_stack([cx + sign * fdx, fdy]).astype(np.int32)
        cv2.polylines(ov, [pts], False, (255, 60, 220), 2)

    Image.fromarray(ov).save(BP_DIR / "blueprint_overlay_proof.png")
    print(f"\n[OK] Saved 3-view blueprint & proofs -> {BP_DIR}")


if __name__ == "__main__":
    main()
