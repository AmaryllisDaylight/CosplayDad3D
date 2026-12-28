#!/usr/bin/env python3
"""
Isolate Arlecchino's chest center brooch cleanly from `00_user_ref_brooch_crop.png`:
  - Removes hair strand, white shirt, gray diamond collar patterns, and lapels.
  - Restores the hair-occluded upper-left wing cleanly by mirroring the unoccluded
    upper-right wing across the exact center symmetry axis (`cx = 111.0`).
  - Preserves the authentic asymmetric lower-left vs lower-right sweeping tendrils!
  - Outputs a crisp 1024x1024 0-degree isolated concept blueprint on uniform `#F4F5F7`
    studio background for AutoLab CV blueprint extraction & blind judging.
"""

from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np
from PIL import Image

from cosplaydad.cad.concept_mask import extract_concept_mask
from cosplaydad.cad.sheets import compose_grid_sheet
from cosplaydad.config import find_drive_root

LAB_DIR = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Arlecchino_Chest_Brooch"
BG_RGB = np.array([218, 228, 238], dtype=np.uint8)  # Crisp light cool studio blue-gray (high contrast vs obsidian AND distinct from ruby white highlights!)
CX = 111.0
CY = 105.0


def poly_mask(shape: tuple[int, int], pts: list[tuple[float, float]]) -> np.ndarray:
    m = np.zeros(shape, dtype=np.uint8)
    arr = np.round(np.asarray(pts, dtype=np.float64)).astype(np.int32)
    cv2.fillPoly(m, [arr], 255)
    return m


def mirror_pts_x(pts: list[tuple[float, float]], cx: float = CX) -> list[tuple[float, float]]:
    return [(2.0 * cx - x, y) for (x, y) in pts]


def main() -> None:
    src_p = LAB_DIR / "00_user_ref_brooch_crop.png"
    rgb = np.asarray(Image.open(src_p).convert("RGB"))
    h, w = rgb.shape[:2]

    # Pixel-accurate surgical ROI polygons traced directly from `00_ref_grid_debug.png`
    # 1. Center hub + subtle bridge connecting spikes to core
    hub_pts = [
        (104, 96), (118, 96), (124, 105), (118, 114), (104, 114), (98, 105)
    ]

    # 2. North cardinal spike (straight vertical up)
    north_pts = [
        (111, 31), (116, 52), (121, 70), (116, 86), (111, 98),
        (106, 86), (101, 70), (106, 52)
    ]

    # 3. South cardinal spike (straight vertical down)
    south_pts = [
        (111, 112), (117, 128), (121, 144), (116, 160), (111, 181),
        (106, 160), (101, 144), (105, 128)
    ]

    # 4. East cardinal spike (straight horizontal right)
    east_pts = [
        (120, 103), (135, 102), (150, 95), (168, 100), (189, 106),
        (168, 111), (150, 116), (135, 109), (120, 108)
    ]
    west_pts = mirror_pts_x(east_pts)

    # 5. Upper-Right sweeping flame-wing petal + ruby (100% unoccluded in ref!)
    ur_pts = [
        (111, 97), (118, 86), (127, 72), (138, 60), (152, 53),
        (168, 48), (181, 42), (192, 36),
        (185, 50), (175, 62), (164, 71), (154, 77),
        (146, 89), (134, 98), (122, 103), (113, 104)
    ]

    # 6. Lower-Left wide horizontal-diagonal flame petal + ruby (authentic asymmetry, clipped clean of left hair!)
    ll_pts = [
        (108, 107), (95, 110), (82, 116), (72, 127), (66, 136),
        (55, 138), (47, 144), (40, 154), (35, 166),
        (48, 163), (62, 160), (77, 155), (89, 145),
        (98, 135), (104, 125), (109, 114)
    ]

    # 7. Lower-Right steep downward-cascading flame tail + ruby (authentic asymmetry!)
    lr_pts = [
        (114, 107), (126, 110), (139, 117), (150, 129), (161, 144),
        (169, 161), (178, 177), (191, 192),
        (174, 185), (159, 176), (147, 163), (138, 152),
        (127, 143), (119, 131), (114, 118)
    ]

    # Build clean RGBA layers so we can composite onto crisp #F4F5F7 without background bleed!
    # For parts directly visible in ref (hub, N, S, E, W, UR, LL, LR), intersect surgical polygon
    # with non-white foreground mask (shirt is bright white >215 across R,G,B!).
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2])
    sat = (rgb.max(axis=2).astype(np.float32) - rgb.min(axis=2).astype(np.float32))
    # White/pale-lavender shirt background has high luminance (>185) and low saturation (<32)
    not_shirt = ((lum < 178.0) | (sat > 38.0)).astype(np.uint8) * 255

    # Assemble surgical foreground mask for all UNOCCLUDED components
    m_hub = poly_mask((h, w), hub_pts)
    m_n = cv2.bitwise_and(poly_mask((h, w), north_pts), not_shirt)
    m_s = cv2.bitwise_and(poly_mask((h, w), south_pts), not_shirt)
    m_e = cv2.bitwise_and(poly_mask((h, w), east_pts), not_shirt)
    m_w = cv2.bitwise_and(poly_mask((h, w), west_pts), not_shirt)
    m_ur = cv2.bitwise_and(poly_mask((h, w), ur_pts), not_shirt)
    m_ll = cv2.bitwise_and(poly_mask((h, w), ll_pts), not_shirt)
    m_lr = cv2.bitwise_and(poly_mask((h, w), lr_pts), not_shirt)

    # Close tiny bright specular highlight holes inside rubies / metal facets
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    base_mask = np.zeros((h, w), dtype=np.uint8)
    for cm in (m_hub, m_n, m_s, m_e, m_w, m_ur, m_ll, m_lr):
        # Fill internal bright specular highlights inside each component
        cm_c = cv2.morphologyEx(cm, cv2.MORPH_CLOSE, k5)
        cnts, _ = cv2.findContours(cm_c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cm_filled = np.zeros_like(cm_c)
        cv2.drawContours(cm_filled, cnts, -1, 255, thickness=cv2.FILLED)
        base_mask = cv2.bitwise_or(base_mask, cm_filled)

    # Also ensure hairline structural links from center hub into E/W/N/S spikes stay solid
    # so `extract_concept_mask` sees one unified connected brooch silhouette!
    links = [
        [(110, 92), (112, 92), (112, 118), (110, 118)],  # N-S core bridge
        [(86, 104), (136, 104), (136, 107), (86, 107)],  # W-E core bridge
    ]
    for lp in links:
        base_mask = cv2.bitwise_or(base_mask, poly_mask((h, w), lp))

    # Build clean isolated RGB image starting from flat studio background
    iso = np.full((h, w, 3), BG_RGB, dtype=np.uint8)
    # Soft feather mask slightly for clean anti-aliased edge
    base_f = cv2.GaussianBlur(base_mask.astype(np.float32) / 255.0, (3, 3), 0.55)
    iso = (rgb.astype(np.float32) * base_f[:, :, None] + BG_RGB.astype(np.float32) * (1.0 - base_f[:, :, None])).astype(np.uint8)

    # Now restore the hair-occluded UPPER-LEFT wing by cleanly mirroring the unoccluded
    # UPPER-RIGHT wing (`m_ur`) across `x = CX = 111.0`!
    ur_clean = cv2.morphologyEx(m_ur, cv2.MORPH_CLOSE, k5)
    cnts_ur, _ = cv2.findContours(ur_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    ur_filled = np.zeros_like(ur_clean)
    cv2.drawContours(ur_filled, cnts_ur, -1, 255, thickness=cv2.FILLED)

    # Build exact x-mirror map around CX (x_src = 2*CX - x_dst)
    map_x = np.tile((2.0 * CX - np.arange(w, dtype=np.float32))[None, :], (h, 1))
    map_y = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))
    ul_rgb = cv2.remap(rgb, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    ul_mask = cv2.remap(ur_filled, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # Keep strictly on left half (x <= CX + 2) so center gem stays pristine
    ul_mask[:, int(CX) + 2 :] = 0
    ul_f = cv2.GaussianBlur(ul_mask.astype(np.float32) / 255.0, (3, 3), 0.55)
    # Composite UL wing over iso (preserve center gem radius 6px!)
    yy, xx = np.ogrid[:h, :w]
    center_keep = ((xx - CX) ** 2 + (yy - CY) ** 2) <= 5.5 ** 2
    ul_f[center_keep] = 0.0
    iso = (ul_rgb.astype(np.float32) * ul_f[:, :, None] + iso.astype(np.float32) * (1.0 - ul_f[:, :, None])).astype(np.uint8)

    # Full unified binary mask
    full_mask = cv2.bitwise_or(base_mask, (ul_mask > 110).astype(np.uint8) * 255)
    full_mask = cv2.morphologyEx(full_mask, cv2.MORPH_CLOSE, k3)

    # Crop tightly around full_mask and center cleanly on a 1024x1024 studio canvas (~12% margin)
    ys, xs = np.where(full_mask > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    print(f"ISOLATED BROOCH RAW BBOX: x=[{x0}..{x1}] (w={bw}px), y=[{y0}..{y1}] (h={bh}px), aspect W/H={bw/bh:.4f}")

    # Pad crop by 2px so cubic resize never clips borders
    p = 2
    crop_iso = iso[max(0, y0 - p) : min(h, y1 + 1 + p), max(0, x0 - p) : min(w, x1 + 1 + p)]
    ch, cw = crop_iso.shape[:2]

    canvas_s = 1024
    target_span = int(round(canvas_s * 0.78))
    scale = target_span / max(ch, cw)
    nw, nh = int(round(cw * scale)), int(round(ch * scale))
    up_iso = cv2.resize(crop_iso, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
    # Subtle unsharp mask for crisp edges after upscale
    blur = cv2.GaussianBlur(up_iso, (0, 0), 1.6)
    up_iso = cv2.addWeighted(up_iso, 1.32, blur, -0.32, 0)
    # Keep background pixels outside brooch strictly clean flat BG_RGB
    up_m = cv2.resize(
        full_mask[max(0, y0 - p) : min(h, y1 + 1 + p), max(0, x0 - p) : min(w, x1 + 1 + p)],
        (nw, nh),
        interpolation=cv2.INTER_CUBIC,
    )
    a_up = np.clip((up_m.astype(np.float32) - 45.0) / 165.0, 0.0, 1.0)[:, :, None]
    up_clean = (up_iso.astype(np.float32) * a_up + BG_RGB.astype(np.float32) * (1.0 - a_up)).astype(np.uint8)

    canvas = np.full((canvas_s, canvas_s, 3), BG_RGB, dtype=np.uint8)
    ox, oy = (canvas_s - nw) // 2, (canvas_s - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = up_clean

    out_concept = LAB_DIR / "01_concept_isolated_0deg.png"
    Image.fromarray(canvas).save(out_concept)

    # Also test AutoLab's exact `extract_concept_mask` on it immediately!
    cm = extract_concept_mask(out_concept)
    print(
        f"CONCEPT MASK VERIFY: bg_flood_cov={cm['bg_flood_cov']}, bg_p95={cm['bg_p95']}, "
        f"true_area_px={int((cm['true_mask']>0).sum())}, void_area_px={int((cm['void_mask']>0).sum())}"
    )

    # Compose 3-panel verification sheet
    mask_vis = np.stack([cm["true_mask"]] * 3, axis=-1)
    ver_p = LAB_DIR / "01_concept_isolation_verify.jpg"
    compose_grid_sheet(
        [
            ("1. USER REFERENCE CROP", Image.fromarray(rgb)),
            ("2. ISOLATED 0-DEG CONCEPT", Image.fromarray(canvas)),
            ("3. AUTOLAB EXTRACTED MASK", Image.fromarray(mask_vis)),
        ],
        ver_p,
        cols=3,
        tile_size=(512, 512),
        title="ARLECCHINO CHEST BROOCH — STAGE 2 CONCEPT ISOLATION VERIFY",
    )
    print("SAVED CONCEPT:", out_concept)
    print("SAVED VERIFY:", ver_p)


if __name__ == "__main__":
    main()
