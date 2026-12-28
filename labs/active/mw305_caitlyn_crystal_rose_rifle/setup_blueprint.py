#!/usr/bin/env python3
"""
MW_305 AutoLab Blueprint Setup & Exact Coordinate Extractor
===========================================================
Saves the locked 0-degree orthographic clay concept onto Google Drive,
builds the vertical AutoLab evaluation orientation (stock at Z=0, muzzle
at Z=1320 mm) so AutoLab's portrait CV diff & clay renders run at full
resolution, initializes AutoLabSession, and measures exact millimeter
coordinates of every anatomical zone of the rifle directly from the
concept silhouette!
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

TARGET_LENGTH_MM = 1320.0
SRC_CONCEPT = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\9a023b93-7906-4755-b539-896df720c063\00_mw305_ortho_clay_concept_0deg_1798116563022.jpg"
)


def main() -> None:
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_305_Caitlyn_Rifle_AutoLab"
    mw_turn_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle" / "01_4Pose_Turnarounds"
    session_dir.mkdir(parents=True, exist_ok=True)
    mw_turn_dir.mkdir(parents=True, exist_ok=True)

    im = Image.open(SRC_CONCEPT).convert("RGB")
    horiz_png = session_dir / "00_MW305_Ortho_Clay_Concept_0deg.png"
    im.save(horiz_png)
    im.save(mw_turn_dir / "00_MW305_Ortho_Clay_Concept_0deg.png")

    # Segment connected components on pure #181B20 background
    arr = np.asarray(im, dtype=np.uint8)
    bg = np.median(arr[:20, :20].reshape(-1, 3), axis=0)
    dist = np.linalg.norm(arr.astype(np.float32) - bg[None, None, :], axis=2)
    fg = (dist > 14.0).astype(np.uint8) * 255
    # Clean tiny jpeg dust
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(fg, connectivity=8)
    comps = []
    for lbl in range(1, num_labels):
        area = int(stats[lbl, cv2.CC_STAT_AREA])
        if area < 40:
            continue
        x, y, w, h = [int(stats[lbl, k]) for k in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT)]
        comps.append({"label": lbl, "area": area, "x": x, "y": y, "w": w, "h": h, "cx": float(centroids[lbl][0]), "cy": float(centroids[lbl][1])})
    comps.sort(key=lambda c: c["area"], reverse=True)
    print(f"Found {len(comps)} connected components:")
    for c in comps:
        print(" ", c)

    main_comp = comps[0]
    shards = sorted([c for c in comps[1:] if c["h"] > c["w"] * 1.5 and c["area"] >= 80], key=lambda c: c["cx"])

    # Establish exact millimeter coordinate frame:
    #   X_mm = 0 at left edge of main rifle buttplate -> X_mm = 1320.0 at right edge of muzzle tip
    #   Z_mm = 0 at barrel centerline! (+Z up, -Z down)
    x0_px = main_comp["x"]
    x1_px = main_comp["x"] + main_comp["w"] - 1
    px_per_mm = float(main_comp["w"]) / TARGET_LENGTH_MM
    mm_per_px = 1.0 / px_per_mm

    # Find exact barrel centerline (scan straight barrel region x_frac in [0.68, 0.80])
    main_mask = (labels == main_comp["label"]).astype(np.uint8) * 255
    bx0 = int(round(x0_px + 0.68 * main_comp["w"]))
    bx1 = int(round(x0_px + 0.80 * main_comp["w"]))
    barrel_ys = []
    barrel_hs = []
    for col in range(bx0, bx1):
        ys = np.where(main_mask[:, col] > 0)[0]
        if len(ys) > 5:
            barrel_ys.append(0.5 * (ys[0] + ys[-1]))
            barrel_hs.append(ys[-1] - ys[0] + 1)
    y_barrel_px = float(np.median(barrel_ys))
    barrel_diam_mm = float(np.median(barrel_hs)) * mm_per_px
    print(f"\nScale: {px_per_mm:.4f} px/mm ({mm_per_px:.4f} mm/px)")
    print(f"Main body bbox px: x=[{x0_px}..{x1_px}] ({main_comp['w']}px = {TARGET_LENGTH_MM}mm), y=[{main_comp['y']}..{main_comp['y']+main_comp['h']-1}] ({main_comp['h']}px = {main_comp['h']*mm_per_px:.1f}mm)")
    print(f"Barrel centerline y_px={y_barrel_px:.2f}, apparent barrel diameter={barrel_diam_mm:.1f} mm")

    # Find internal voids (holes) inside main_mask (the open circular star receiver voids!)
    contours, hier = cv2.findContours(main_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    holes = []
    if hier is not None:
        for i, hrow in enumerate(hier[0]):
            if hrow[3] != -1:  # hole!
                area = cv2.contourArea(contours[i])
                if area >= 60:
                    hx, hy, hw, hh = cv2.boundingRect(contours[i])
                    holes.append({
                        "area_px": round(float(area), 1),
                        "x0_mm": round((hx - x0_px) * mm_per_px, 1),
                        "x1_mm": round((hx + hw - x0_px) * mm_per_px, 1),
                        "z_top_mm": round((y_barrel_px - hy) * mm_per_px, 1),
                        "z_bot_mm": round((y_barrel_px - (hy + hh)) * mm_per_px, 1),
                    })
    print("\nInternal receiver voids (mm, Z=0 at barrel axis):")
    for h in holes:
        print(" ", h)

    # Measure shard positions in mm
    shard_specs = []
    for idx, s in enumerate(shards):
        spec = {
            "index": idx + 1,
            "cx_mm": round((s["cx"] - x0_px) * mm_per_px, 1),
            "cz_mm": round((y_barrel_px - s["cy"]) * mm_per_px, 1),
            "width_mm": round(s["w"] * mm_per_px, 1),
            "height_mm": round(s["h"] * mm_per_px, 1),
            "z_bot_mm": round((y_barrel_px - (s["y"] + s["h"])) * mm_per_px, 1),
            "z_top_mm": round((y_barrel_px - s["y"]) * mm_per_px, 1),
        }
        shard_specs.append(spec)
    print("\nFloating top shards (mm):")
    for s in shard_specs:
        print(" ", s)

    # Create clean MAIN-BODY-ONLY concept (shards painted out to bg #181B20) AND vertical 90-deg CCW versions
    # Wait: rotate 90 deg CCW -> left (buttplate) goes to BOTTOM (Z=0), right (muzzle) goes to TOP (Z=1320mm)!
    # Bottom (wing) goes to RIGHT (+X), top (spine/shards) goes to LEFT (-X)!
    arr_main_only = arr.copy()
    bg_u8 = np.round(bg).astype(np.uint8)
    for lbl in range(1, num_labels):
        if lbl != main_comp["label"]:
            arr_main_only[labels == lbl] = bg_u8

    # Tight clean padding around the full rifle & main-only rifle before rotating 90 deg CCW
    def make_padded_vertical(img_arr: np.ndarray, mask_arr: np.ndarray, out_path: Path) -> None:
        ys, xs = np.where(mask_arr > 0)
        pad = 36
        y0 = max(0, int(ys.min()) - pad)
        y1 = min(img_arr.shape[0], int(ys.max()) + pad)
        x0 = max(0, int(xs.min()) - pad)
        x1 = min(img_arr.shape[1], int(xs.max()) + pad)
        crop = img_arr[y0:y1, x0:x1]
        # Rotate 90 deg CCW so stock is at bottom and muzzle is at top
        rot = np.rot90(crop, k=1)
        Image.fromarray(rot).save(out_path)

    full_mask = (labels > 0).astype(np.uint8) * 255
    vert_full = session_dir / "00_MW305_Concept_Vertical_WithShards.png"
    vert_main = session_dir / "00_MW305_Concept_Vertical_MainBody.png"
    horiz_main = session_dir / "00_MW305_Concept_Horiz_MainBody.png"

    Image.fromarray(arr_main_only).save(horiz_main)
    make_padded_vertical(arr, full_mask, vert_full)
    make_padded_vertical(arr_main_only, main_mask, vert_main)

    # Save exact anatomical metadata JSON
    meta = {
        "target_length_mm": TARGET_LENGTH_MM,
        "px_per_mm": px_per_mm,
        "mm_per_px": mm_per_px,
        "image_size_px": [int(im.width), int(im.height)],
        "main_bbox_px": [main_comp["x"], main_comp["y"], main_comp["w"], main_comp["h"]],
        "main_height_mm": round(main_comp["h"] * mm_per_px, 1),
        "y_barrel_px": round(y_barrel_px, 2),
        "barrel_diam_mm": round(barrel_diam_mm, 1),
        "z_top_mm": round((y_barrel_px - main_comp["y"]) * mm_per_px, 1),
        "z_bot_mm": round((y_barrel_px - (main_comp["y"] + main_comp["h"])) * mm_per_px, 1),
        "voids_mm": holes,
        "shards_mm": shard_specs,
    }
    meta_path = session_dir / "00_Blueprint" / "mw305_anatomy_mm.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Initialize AutoLabSession on the MainBody vertical concept (1 connected manifold, 1320 mm tall)
    sess = AutoLabSession(
        session_dir=session_dir,
        asset_id="MW_305_Caitlyn_Crystal_Rose_Rifle",
        concept_img=vert_main,
        domain="weapon",
        target_height_mm=TARGET_LENGTH_MM,
    )
    bp = sess.extract_blueprint()
    print("\nAutoLabSession initialized & concept_blueprint.json extracted!")
    print("  Concept vertical main:", vert_main)
    print("  Blueprint aspect:", bp.get("aspect"), "target_height_mm:", bp.get("target_height_mm"))
    print("  Anatomy JSON:", meta_path)


if __name__ == "__main__":
    main()
