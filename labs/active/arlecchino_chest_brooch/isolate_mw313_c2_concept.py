#!/usr/bin/env python3
"""
Build the exact 100% C2 (180-degree rotational) symmetric 0-deg orthographic concept
blueprint for `MW_313_Genshin_Arlecchino_Chest_Brooch` directly from the 100% unoccluded
right half of the official Arlecchino portrait (`00_user_ref_brooch_crop.png`):
  - Upper-Right wide wing  <-- 180 deg --> Lower-Left wide wing
  - Lower-Right steep tail <-- 180 deg --> Upper-Left steep tail (was occluded by hair!)
  - North spike            <-- 180 deg --> South spike
  - East spike             <-- 180 deg --> West spike
Matches BOTH Cults3D (`silvveri`) and MakerWorld (`IMlambo`) canonical C2 symmetry!
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

from cosplaydad.cad.concept_mask import extract_concept_mask
from cosplaydad.cad.sheets import compose_grid_sheet
from cosplaydad.config import find_drive_root

MW_DIR = find_drive_root() / "04_MakerWorld_Models" / "MW_313_Genshin_Arlecchino_Chest_Brooch"
AUTOLAB_DIR = MW_DIR / "AutoLab"
AUTOLAB_DIR.mkdir(parents=True, exist_ok=True)

BG_RGB = np.array([218, 228, 238], dtype=np.uint8)
CX = 111.0
CY = 105.0


def poly_mask(shape: tuple[int, int], pts: list[tuple[float, float]]) -> np.ndarray:
    m = np.zeros(shape, dtype=np.uint8)
    arr = np.round(np.asarray(pts, dtype=np.float64)).astype(np.int32)
    cv2.fillPoly(m, [arr], 255)
    return m


def main() -> None:
    src_p = MW_DIR / "00_Reference_Concepts" / "00_user_ref_brooch_crop.png"
    rgb = np.asarray(Image.open(src_p).convert("RGB"))
    h, w = rgb.shape[:2]

    # Surgical ROI polygons for the 100% UNOCCLUDED right half + N spike + center hub!
    hub_pts = [(104, 96), (118, 96), (124, 105), (118, 114), (104, 114), (98, 105)]
    north_pts = [(111, 31), (116, 52), (121, 70), (116, 86), (111, 98), (106, 86), (101, 70), (106, 52)]
    east_pts = [(120, 103), (135, 102), (150, 95), (168, 100), (189, 106), (168, 111), (150, 116), (135, 109), (120, 108)]

    # Upper-Right wide wing (100% unoccluded)
    ur_pts = [
        (111, 97), (118, 86), (127, 72), (138, 60), (152, 53),
        (168, 48), (181, 42), (192, 36),
        (185, 50), (175, 62), (164, 71), (154, 77),
        (146, 89), (134, 98), (122, 103), (113, 104),
    ]
    # Lower-Right steep cascading tail (100% unoccluded!)
    lr_pts = [
        (114, 107), (126, 110), (139, 117), (150, 129), (161, 144),
        (169, 161), (178, 177), (191, 192),
        (174, 185), (159, 176), (147, 163), (138, 152),
        (127, 143), (119, 131), (114, 118),
    ]

    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    sat = rgb.max(axis=2).astype(np.float32) - rgb.min(axis=2).astype(np.float32)
    not_shirt = ((lum < 178.0) | (sat > 38.0)).astype(np.uint8) * 255

    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

    def _clean_comp(pts):
        m = cv2.bitwise_and(poly_mask((h, w), pts), not_shirt)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k5)
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out = np.zeros_like(m)
        cv2.drawContours(out, cnts, -1, 255, thickness=cv2.FILLED)
        return out

    m_hub = poly_mask((h, w), hub_pts)
    m_n = _clean_comp(north_pts)
    m_e = _clean_comp(east_pts)
    m_ur = _clean_comp(ur_pts)
    m_lr = _clean_comp(lr_pts)

    # Structural hairline links on right/top half
    m_links = poly_mask((h, w), [(110, 90), (112, 90), (112, 106), (110, 106)])
    m_links = cv2.bitwise_or(m_links, poly_mask((h, w), [(111, 104), (136, 104), (136, 107), (111, 107)]))

    half_mask = m_hub.copy()
    for cm in (m_n, m_e, m_ur, m_lr, m_links):
        half_mask = cv2.bitwise_or(half_mask, cm)

    # Exact 180-degree point-reflection map around (CX, CY): (x_src, y_src) = (2*CX - x, 2*CY - y)
    # Pad image symmetrically into a larger work canvas (256x256 centered at (128,128)) so
    # Lower-Right's long tail (dy=+87px) never clips at top edge (y=105-87=18 -> safe, even safer on 256!)
    W = 260
    C = 130.0
    dx_off = int(round(C - CX))
    dy_off = int(round(C - CY))

    pad_rgb = np.full((W, W, 3), BG_RGB, dtype=np.uint8)
    pad_m = np.zeros((W, W), dtype=np.uint8)
    pad_rgb[dy_off : dy_off + h, dx_off : dx_off + w] = rgb
    pad_m[dy_off : dy_off + h, dx_off : dx_off + w] = half_mask

    # Build 180-degree rotated twin around exact center (C, C)
    map_x = np.tile((2.0 * C - np.arange(W, dtype=np.float32))[None, :], (W, 1))
    map_y = np.tile((2.0 * C - np.arange(W, dtype=np.float32))[:, None], (1, W))
    rot_rgb = cv2.remap(pad_rgb, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    rot_m = cv2.remap(pad_m, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    # Composite: start from flat BG, draw rotated left-half, then draw original right-half on top
    # (blend seamlessly around center ruby!)
    iso = np.full((W, W, 3), BG_RGB, dtype=np.uint8)
    rot_f = cv2.GaussianBlur((rot_m > 100).astype(np.float32), (3, 3), 0.55)
    iso = (rot_rgb.astype(np.float32) * rot_f[:, :, None] + iso.astype(np.float32) * (1.0 - rot_f[:, :, None])).astype(np.uint8)

    # Original unoccluded right half & North spike & center gem overtop
    orig_f = cv2.GaussianBlur((pad_m > 100).astype(np.float32), (3, 3), 0.55)
    iso = (pad_rgb.astype(np.float32) * orig_f[:, :, None] + iso.astype(np.float32) * (1.0 - orig_f[:, :, None])).astype(np.uint8)

    full_mask = cv2.bitwise_or((pad_m > 100).astype(np.uint8) * 255, (rot_m > 100).astype(np.uint8) * 255)
    full_mask = cv2.morphologyEx(full_mask, cv2.MORPH_CLOSE, k3)

    ys, xs = np.where(full_mask > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    print(f"C2 SYMMETRIC BROOCH RAW BBOX: w={bw}px, h={bh}px, aspect W/H={bw/bh:.4f}")
    print(f"  Half-spans from center: dx=[{x0-C:.1f}..{x1-C:.1f}], dy=[{y0-C:.1f}..{y1-C:.1f}]")

    p = 2
    crop_iso = iso[max(0, y0 - p) : min(W, y1 + 1 + p), max(0, x0 - p) : min(W, x1 + 1 + p)]
    crop_m = full_mask[max(0, y0 - p) : min(W, y1 + 1 + p), max(0, x0 - p) : min(W, x1 + 1 + p)]
    ch, cw = crop_iso.shape[:2]

    canvas_s = 1024
    target_span = int(round(canvas_s * 0.78))
    scale = target_span / max(ch, cw)
    nw, nh = int(round(cw * scale)), int(round(ch * scale))
    up_iso = cv2.resize(crop_iso, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(up_iso, (0, 0), 1.6)
    up_iso = cv2.addWeighted(up_iso, 1.32, blur, -0.32, 0)
    up_m = cv2.resize(crop_m, (nw, nh), interpolation=cv2.INTER_CUBIC)
    a_up = np.clip((up_m.astype(np.float32) - 45.0) / 165.0, 0.0, 1.0)[:, :, None]
    up_clean = (up_iso.astype(np.float32) * a_up + BG_RGB.astype(np.float32) * (1.0 - a_up)).astype(np.uint8)

    canvas = np.full((canvas_s, canvas_s, 3), BG_RGB, dtype=np.uint8)
    ox, oy = (canvas_s - nw) // 2, (canvas_s - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = up_clean

    out_concept = AUTOLAB_DIR / "01_concept_C2_symmetric_0deg.png"
    Image.fromarray(canvas).save(out_concept)

    cm = extract_concept_mask(out_concept)
    print(
        f"CONCEPT MASK VERIFY: bg_flood_cov={cm['bg_flood_cov']}, bg_p95={cm['bg_p95']}, "
        f"true_area_px={int((cm['true_mask']>0).sum())}, void_area_px={int((cm['void_mask']>0).sum())}"
    )

    # Also verify exact C2 rotational symmetry of extracted mask!
    m_bin = (cm["true_mask"] > 0)
    # Crop mask tightly and compare to 180-deg flip!
    my, mx = np.where(m_bin)
    mc = m_bin[my.min() : my.max() + 1, mx.min() : mx.max() + 1]
    mc_rot = mc[::-1, ::-1]
    c2_iou = 100.0 * float((mc & mc_rot).sum()) / max(1.0, float((mc | mc_rot).sum()))
    print(f"EXACT C2 (180-DEG) SYMMETRY IoU OF CONCEPT MASK: {c2_iou:.2f}%")

    mask_vis = np.stack([cm["true_mask"]] * 3, axis=-1)
    silv_im = Image.open(MW_DIR / "00_Reference_Concepts" / "ref_01_cults3d_silvveri_render.png").convert("RGB")
    sw, sh = silv_im.size
    silv_crop = silv_im.crop((int(sw * 0.29), int(sh * 0.14), int(sw * 0.71), int(sh * 0.80)))

    ver_p = AUTOLAB_DIR / "01_C2_concept_verify.jpg"
    compose_grid_sheet(
        [
            ("1. OFFICIAL PORTRAIT CROP", Image.fromarray(rgb)),
            ("2. CULTS3D SILVVERI RENDER", silv_crop),
            ("3. MW_313 C2 SYMMETRIC CONCEPT", Image.fromarray(canvas)),
            ("4. AUTOLAB EXTRACTED C2 MASK", Image.fromarray(mask_vis)),
        ],
        ver_p,
        cols=4,
        tile_size=(460, 460),
        title="MW_313 ARLECCHINO CHEST BROOCH — C2 (180-DEG) SYMMETRIC BLUEPRINT VERIFY",
    )
    print("SAVED:", out_concept)
    print("VERIFY:", ver_p)


if __name__ == "__main__":
    main()
