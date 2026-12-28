#!/usr/bin/env python3
"""
Cleanly isolate ONLY:
  1. The Favonius Eagle Head Pommel + Scalloped Neck Collar (zero background fin!)
  2. The Sculpted 3D Falcon Wing Cup (zero background fin!)
from `concept_02_hilt_ortho_front.png` for local RTX 3090 Hunyuan3D-2 sculpting.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_drive_root

DRIVE = find_drive_root()
CONCEPT_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword" / "concepts"
SLATE_BG = np.array([24, 27, 32], dtype=np.uint8)


def save_isolated(hilt: np.ndarray, fg: np.ndarray, pts_px: np.ndarray, stem: str, out_s: int = 768) -> Tuple_ret:
    h, w = hilt.shape[:2]
    roi = np.zeros((h, w), dtype=np.uint8)
    cv2.fillPoly(roi, [pts_px], 255)
    mask = cv2.bitwise_and(fg, roi)

    # Keep largest connected component
    n_cc, lbl, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n_cc > 1:
        best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        mask = (lbl == best).astype(np.uint8) * 255

    ey, ex = np.where(mask > 0)
    crop_rgb = hilt[ey.min() : ey.max() + 1, ex.min() : ex.max() + 1].copy()
    crop_m = mask[ey.min() : ey.max() + 1, ex.min() : ex.max() + 1]
    crop_rgb[crop_m == 0] = SLATE_BG

    ch, cw = crop_rgb.shape[:2]
    scale = (out_s * 0.78) / max(ch, cw)
    nw, nh = int(round(cw * scale)), int(round(ch * scale))
    r_rgb = cv2.resize(crop_rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)
    r_m = cv2.resize(crop_m, (nw, nh), interpolation=cv2.INTER_LINEAR)
    ox, oy = (out_s - nw) // 2, (out_s - nh) // 2

    slate_out = np.full((out_s, out_s, 3), SLATE_BG, dtype=np.uint8)
    a_f = np.clip((r_m.astype(np.float32) - 40.0) / 175.0, 0.0, 1.0)[:, :, None]
    comp = (r_rgb.astype(np.float32) * a_f + SLATE_BG.astype(np.float32)[None, None, :] * (1.0 - a_f)).astype(np.uint8)
    slate_out[oy : oy + nh, ox : ox + nw] = comp

    rgba_out = np.zeros((out_s, out_s, 4), dtype=np.uint8)
    rgba_out[:, :, :3] = 255
    rgba_out[oy : oy + nh, ox : ox + nw, :3] = r_rgb
    rgba_out[oy : oy + nh, ox : ox + nw, 3] = (r_m > 127).astype(np.uint8) * 255

    p_slate = CONCEPT_DIR / f"{stem}.png"
    p_rgba = CONCEPT_DIR / f"{stem}_rgba.png"
    Image.fromarray(slate_out).save(p_slate)
    Image.fromarray(rgba_out, mode="RGBA").save(p_rgba)
    return slate_out, mask


def main() -> None:
    hilt = np.asarray(open_rgb(CONCEPT_DIR / "concept_02_hilt_ortho_front.png"))
    h, w = hilt.shape[:2]
    fg = (np.abs(hilt.astype(np.int16) - SLATE_BG.astype(np.int16)).max(axis=2) > 10).astype(np.uint8) * 255

    ys, xs = np.where(fg > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    hh = y1 - y0

    cxs = []
    for y in range(y0 + int(hh * 0.88), y1 - 3):
        rxs = np.where(fg[y] > 0)[0]
        if len(rxs) > 10:
            cxs.append(0.5 * (rxs[0] + rxs[-1]))
    cx = float(np.median(cxs))

    # 1. Pure Eagle Head + Scalloped Neck Cup ONLY (zero fin sliver at bottom-left!)
    eagle_poly = [
        (-0.070, -0.008),  # above crown tufts
        ( 0.135, -0.008),  # above beak
        ( 0.135,  0.148),  # right of scalloped collar
        ( 0.056,  0.148),  # bottom right of scalloped cup
        (-0.048,  0.148),  # bottom left of scalloped cup (clips fin sliver cleanly!)
        (-0.056,  0.128),  # lower-left neck curve
        (-0.058,  0.095),  # mid-left neck curve
        (-0.068,  0.060),  # below lower crown tuft
        (-0.095,  0.036),  # lower swept crown tuft tip
        (-0.076,  0.015),  # upper swept crown tuft tip
    ]
    e_pts = np.array([[int(round(cx + dx * hh)), int(round(y0 + dy * hh))] for dx, dy in eagle_poly], dtype=np.int32)
    eagle_slate, _ = save_isolated(hilt, fg, e_pts, "concept_03_eagle_head_clean")

    # 2. Pure Sculpted 3D Falcon Wing Cup (capturing ALL 5 unclipped sculpted feathers + shoulder!)
    wing_poly = [
        (-0.058,  0.555),  # leftmost rounded wing shoulder
        (-0.020,  0.495),  # upper-left shoulder curve
        ( 0.052,  0.440),  # tip of feather 1 (innermost!)
        ( 0.060,  0.485),  # valley between feather 1 and feather 2
        ( 0.155,  0.372),  # upper-left edge of tallest feather 2 tip
        ( 0.185,  0.372),  # tip of tallest feather 2!
        ( 0.215,  0.435),  # feather 3 tip
        ( 0.235,  0.520),  # feather 4 & 5 outer curve
        ( 0.220,  0.650),  # outer lower wing curve
        ( 0.155,  0.745),  # lower-right covert edge
        ( 0.050,  0.768),  # bottom base joining collar
        (-0.042,  0.695),  # lower-left shoulder curve
    ]
    w_pts = np.array([[int(round(cx + dx * hh)), int(round(y0 + dy * hh))] for dx, dy in wing_poly], dtype=np.int32)
    wing_slate, _ = save_isolated(hilt, fg, w_pts, "concept_04_wing_cup_clean")

    # Debug overlay showing both surgical ROIs on hilt
    dbg_e = hilt[max(0, y0 - 15) : min(h, y0 + int(hh * 0.22)), max(0, int(cx - 0.15 * hh)) : min(w, int(cx + 0.16 * hh))].copy()
    pe = e_pts.copy()
    pe[:, 0] -= max(0, int(cx - 0.15 * hh))
    pe[:, 1] -= max(0, y0 - 15)
    cv2.polylines(dbg_e, [pe], True, (0, 220, 255), 2)

    dbg_w = hilt[max(0, y0 + int(hh * 0.34)) : min(h, y0 + int(hh * 0.82)), max(0, int(cx - 0.10 * hh)) : min(w, int(cx + 0.28 * hh))].copy()
    pw = w_pts.copy()
    pw[:, 0] -= max(0, int(cx - 0.10 * hh))
    pw[:, 1] -= max(0, y0 + int(hh * 0.34))
    cv2.polylines(dbg_w, [pw], True, (255, 200, 0), 2)

    p_check = CONCEPT_DIR / "eagle_and_wing_isolation_check.jpg"
    compose_grid_sheet(
        [
            ("1. EAGLE HEAD SURGICAL ROI", Image.fromarray(dbg_e)),
            ("2. PURE EAGLE HEAD (FOR HY3D-2)", Image.fromarray(eagle_slate)),
            ("3. WING CUP SURGICAL ROI", Image.fromarray(dbg_w)),
            ("4. PURE WING CUP (FOR HY3D-2)", Image.fromarray(wing_slate)),
        ],
        p_check,
        cols=2,
        tile_size=(580, 580),
        title="Favonius Sword — Isolated Organic Components for Local RTX 3090 Sculpt",
    )
    print("Saved:", p_check)


if __name__ == "__main__":
    main()
