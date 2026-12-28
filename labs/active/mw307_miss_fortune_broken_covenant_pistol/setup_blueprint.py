#!/usr/bin/env python3
"""
MW_307 AutoLab Blueprint Setup & Exact Millimeter Anatomy Extractor
===================================================================
Miss Fortune — Broken Covenant Prestige Pistol (370 mm Adult Cosplay Scale)
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

TARGET_LENGTH_MM = 370.0
SRC_CONCEPT = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\947bded0-802d-4b17-a8d4-58e531f21202\00_mw307_ortho_clay_side_0deg_1798118259670.jpg"
)


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
    mw_turn_dir = (
        drive
        / "04_MakerWorld_Models"
        / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol"
        / "01_4Pose_Turnarounds"
    )
    session_dir.mkdir(parents=True, exist_ok=True)
    mw_turn_dir.mkdir(parents=True, exist_ok=True)

    im = Image.open(SRC_CONCEPT).convert("RGB")
    horiz_png = session_dir / "00_MW307_Ortho_Clay_Concept_0deg.png"
    im.save(horiz_png)
    im.save(mw_turn_dir / "00_MW307_Ortho_Clay_Concept_0deg.png")

    arr = np.asarray(im, dtype=np.uint8)
    corners = np.vstack(
        [
            arr[:24, :24].reshape(-1, 3),
            arr[:24, -24:].reshape(-1, 3),
            arr[-24:, :24].reshape(-1, 3),
            arr[-24:, -24:].reshape(-1, 3),
        ]
    )
    bg = np.median(corners, axis=0)
    bg_u8 = np.round(bg).astype(np.uint8)
    dist = np.linalg.norm(arr.astype(np.float32) - bg[None, None, :], axis=2)
    fg = (dist > 14.0).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(fg, connectivity=8)
    comps = sorted(
        [
            {
                "label": lbl,
                "area": int(stats[lbl, cv2.CC_STAT_AREA]),
                "x": int(stats[lbl, cv2.CC_STAT_LEFT]),
                "y": int(stats[lbl, cv2.CC_STAT_TOP]),
                "w": int(stats[lbl, cv2.CC_STAT_WIDTH]),
                "h": int(stats[lbl, cv2.CC_STAT_HEIGHT]),
            }
            for lbl in range(1, num_labels)
            if int(stats[lbl, cv2.CC_STAT_AREA]) >= 100
        ],
        key=lambda c: c["area"],
        reverse=True,
    )
    main_comp = comps[0]
    raw_mask = (labels == main_comp["label"]).astype(np.uint8) * 255

    x0_px, y0_px = main_comp["x"], main_comp["y"]
    x1_px, y1_px = x0_px + main_comp["w"] - 1, y0_px + main_comp["h"] - 1
    px_per_mm = float(main_comp["w"]) / TARGET_LENGTH_MM
    mm_per_px = 1.0 / px_per_mm

    barrel_mid_ys = []
    for frac in np.linspace(0.02, 0.16, 40):
        col = int(round(x0_px + frac * main_comp["w"]))
        ys = np.where(raw_mask[:, col] > 0)[0]
        if len(ys) > 10:
            barrel_mid_ys.append(0.5 * (ys[0] + ys[-1]))
    y_barrel_px = float(np.median(barrel_mid_ys))

    # Separate true trigger-guard void from dark internal shadow crevices on solid body!
    contours, hier = cv2.findContours(raw_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    clean_mask = np.zeros_like(raw_mask)
    true_voids = []
    false_shadow_mask = np.zeros_like(raw_mask)

    if hier is not None:
        # Fill outer contour first
        for i, hrow in enumerate(hier[0]):
            if hrow[3] == -1:
                cv2.drawContours(clean_mask, contours, i, 255, thickness=cv2.FILLED)
        # Only carve the true trigger-guard hole (gx > 235 mm and gz < -10 mm)
        for i, hrow in enumerate(hier[0]):
            if hrow[3] != -1:
                area = cv2.contourArea(contours[i])
                hx, hy, hw, hh = cv2.boundingRect(contours[i])
                gx_mid = ((hx + 0.5 * hw) - x0_px) * mm_per_px
                gz_mid = (y_barrel_px - (hy + 0.5 * hh)) * mm_per_px
                if area >= 800 and gx_mid > 235.0 and gz_mid < -10.0:
                    cv2.drawContours(clean_mask, contours, i, 0, thickness=cv2.FILLED)
                    pts = contours[i][:, 0, :]
                    pts_mm = [
                        [round((float(px) - x0_px) * mm_per_px, 1), round((y_barrel_px - float(py)) * mm_per_px, 1)]
                        for px, py in pts[:: max(1, len(pts) // 32)]
                    ]
                    true_voids.append(
                        {
                            "name": "trigger_guard_void",
                            "area_px": round(float(area), 1),
                            "gx0_mm": round((hx - x0_px) * mm_per_px, 1),
                            "gx1_mm": round((hx + hw - x0_px) * mm_per_px, 1),
                            "gz_top_mm": round((y_barrel_px - hy) * mm_per_px, 1),
                            "gz_bot_mm": round((y_barrel_px - (hy + hh)) * mm_per_px, 1),
                            "sample_pts_mm": pts_mm,
                        }
                    )
                else:
                    cv2.drawContours(false_shadow_mask, contours, i, 255, thickness=cv2.FILLED)

    # Clean image: flat #181B20 outside clean_mask, and lift near-black dark crevice pixels
    # inside solid body to deep shadow clay (RGB 48, 52, 58) so CV mask never mistakes
    # shadow crevices for pierced holes!
    arr_clean = arr.copy()
    arr_clean[clean_mask == 0] = bg_u8
    dark_in_solid = (clean_mask > 0) & (dist <= 26.0)
    arr_clean[dark_in_solid] = np.maximum(arr_clean[dark_in_solid], np.array([50, 54, 60], dtype=np.uint8))

    # Build tight-padded horizontal & vertical (90 deg CW -> muzzle TOP, grip BOTTOM, dorsal +X) concepts
    pad = 40
    cy0 = max(0, y0_px - pad)
    cy1 = min(arr_clean.shape[0], y1_px + 1 + pad)
    cx0 = max(0, x0_px - pad)
    cx1 = min(arr_clean.shape[1], x1_px + 1 + pad)
    crop = arr_clean[cy0:cy1, cx0:cx1]
    vert = np.rot90(crop, k=-1)

    horiz_clean_path = session_dir / "00_MW307_Concept_Horiz_Clean.png"
    vert_path = session_dir / "00_MW307_Concept_Vertical.png"
    Image.fromarray(crop).save(horiz_clean_path)
    Image.fromarray(vert).save(vert_path)

    # Generate visual 20mm CAD measurement grid overlay on the horizontal concept
    grid_im = Image.fromarray(arr_clean.copy())
    draw = ImageDraw.Draw(grid_im)
    # Draw gx vertical grid lines every 20 mm (bright cyan at 50mm, subtle teal at 20mm)
    for gx_mm in range(0, 381, 20):
        px = int(round(x0_px + gx_mm * px_per_mm))
        if 0 <= px < grid_im.width:
            col = (0, 220, 220) if (gx_mm % 40 == 0) else (70, 120, 130)
            draw.line([(px, 20), (px, grid_im.height - 20)], fill=col, width=1)
            draw.text((px + 2, 24), f"{gx_mm}", fill=(0, 240, 240))
    # Draw gz horizontal grid lines every 20 mm from -100 to +60
    for gz_mm in range(-100, 61, 20):
        py = int(round(y_barrel_px - gz_mm * px_per_mm))
        if 0 <= py < grid_im.height:
            col = (255, 190, 0) if (gz_mm == 0) else (130, 110, 70)
            draw.line([(20, py), (grid_im.width - 20, py)], fill=col, width=1)
            draw.text((10, py - 12), f"{gz_mm:+d}", fill=(255, 220, 80))
    grid_path = session_dir / "00_Blueprint" / "mw307_measurement_grid.png"
    grid_path.parent.mkdir(parents=True, exist_ok=True)
    grid_im.save(grid_path)

    # Dense 2mm silhouette sampling from clean_mask
    profile_2mm = []
    for gx_mm in np.arange(0.0, TARGET_LENGTH_MM + 0.1, 2.0):
        col = int(np.clip(round(x0_px + gx_mm * px_per_mm), x0_px, x1_px))
        ys = np.where(clean_mask[:, col] > 0)[0]
        if len(ys) == 0:
            continue
        splits = np.where(np.diff(ys) > 1)[0]
        runs = np.split(ys, splits + 1)
        run_mm = [
            [round((y_barrel_px - float(r[0])) * mm_per_px, 2), round((y_barrel_px - float(r[-1])) * mm_per_px, 2)]
            for r in runs
        ]
        profile_2mm.append(
            {
                "gx_mm": round(float(gx_mm), 1),
                "gz_top_mm": round((y_barrel_px - float(ys[0])) * mm_per_px, 2),
                "gz_bot_mm": round((y_barrel_px - float(ys[-1])) * mm_per_px, 2),
                "runs_gz_mm": run_mm,
            }
        )

    meta = {
        "asset_id": "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        "target_length_mm": TARGET_LENGTH_MM,
        "px_per_mm": px_per_mm,
        "mm_per_px": mm_per_px,
        "overall_height_mm": round(main_comp["h"] * mm_per_px, 2),
        "gz_top_max_mm": round((y_barrel_px - y0_px) * mm_per_px, 2),
        "gz_bot_min_mm": round((y_barrel_px - y1_px) * mm_per_px, 2),
        "true_voids_mm": true_voids,
        "profile_2mm": profile_2mm,
    }
    meta_path = session_dir / "00_Blueprint" / "mw307_anatomy_mm.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Force re-extraction of concept_blueprint.json with clean mask!
    bp_json = session_dir / "00_Blueprint" / "concept_blueprint.json"
    if bp_json.is_file():
        bp_json.unlink()

    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        concept_img=vert_path,
        domain="weapon",
        target_height_mm=TARGET_LENGTH_MM,
    )
    bp = sess.extract_blueprint()
    print("Clean Blueprint Extracted!")
    print("  target_width_mm :", bp["target_width_mm"])
    print("  target_height_mm:", bp["target_height_mm"])
    print("  void_ratio      :", bp["void_ratio"])
    print("  void_boxes      :", json.dumps(bp["void_boxes"], indent=2))
    print("  true_voids_mm   :", json.dumps(true_voids, indent=2))
    print("  grid_overlay    :", grid_path)


if __name__ == "__main__":
    main()
