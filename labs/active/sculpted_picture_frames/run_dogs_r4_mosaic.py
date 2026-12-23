#!/usr/bin/env python3
"""
Dog Breed Frame Round 4 — Engine 4: 14-Vignette Full-384^3 True-3D Mosaic (`run_dogs_r4_mosaic.py`)
====================================================================================================
Pivots cleanly past the proven 2.5D V8 facial/swirl ceiling (`Flash 5.2 / Pro 5.4 — HOLD`) AND the
stiff single-dog grid ceiling (`Pro 4.3`) by combining the best of ALL worlds:

  1. Slices our silky, anatomically clean `dogs_r2_master_clay.jpg` (aligned 0.00 mm to our
     `95 x 145 mm` 4x6" photo opening) into **14 compact 1-to-2-dog vignettes** strictly along
     open recessed-plate gaps (zero sliced ears or paws!).
  2. Strips the flat recessed clay plate cleanly to pure `#181B20` dark charcoal around each
     vignette (preserving 100% of smooth Rottweiler foreheads and feathered Golden tails!).
  3. Sculpts EACH of the 14 vignettes individually at **FULL `384^3` true-3D resolution** via
     local RTX 3090 `Hunyuan3D-2` (`~5x` higher voxel density per dog head than full-frame ->
     true projecting 3D snouts, proud convex eyeballs, crisp folded ears, organic layered fur,
     ZERO uncanny 2.5D masks, ZERO onion-roll corner swirls!).
  4. Slices each 3D vignette cleanly flat on its rear (`front_slice_frac=0.56`, ZERO facial blur!)
     and mounts all 14 back onto their **EXACT millimeter `(X, Z)` coordinates** on our dead-flat
     calm recessed bronze `FrameChassis` (`195 x 244 x ~24 mm`, razor-crisp CAD double-stepped
     inner molding + slim outer gallery bezel, `0/0/0/1` closed 2-manifold, zero supports!).

Composes a full-width HD 4-across Blind Shuffled Showdown (`Dogs_R4_Mosaic` vs `R1_Champion_V8`
vs `R3_V8_MuseumSharp`) for final Dual-Tier Keep-or-Revert sign-off!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.local_3d_sculpt import load_and_canonicalize_hy3d_mesh
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, FrameSpec, build_frame_chassis
from frame_engines import (
    _decimate_manifold_if_heavy,
    align_concept_sight_window,
    compose_wide_blind_frame_sheet,
    crop_concept_to_frame_bbox,
    ensure_hero_sculpt_glb,
    place_on_frame_deck,
    render_frame_audit_sheet,
)

LAB_DRIVE = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames"
CONCEPTS = LAB_DRIVE / "concepts"
R1_DIR = LAB_DRIVE / "dogs_shootout"
R3_DIR = LAB_DRIVE / "dogs_round3"
R4_DIR = LAB_DRIVE / "dogs_round4_mosaic"
CROP_DIR = R4_DIR / "vignette_crops"
GLB_DIR = R4_DIR / "vignette_glbs"

# Exact millimeter crop rectangles `(name, x0, x1, z0, z1, relief_depth_mm)` surgically tightened
# strictly along open recessed plate space (zero clipped ears/paws & zero neighbor bleed!).
VIGNETTES: List[Tuple[str, float, float, float, float, float]] = [
    # Top rail (keep outer top rim out at z1=240.0, keep inner molding out cleanly!)
    ("D01_TopLeft_Golden",         -94.0, -23.0, 198.0, 240.0, 14.0),
    ("D02_TopMid_RottieAndPup",    -24.0, +44.0, 200.5, 239.0, 13.8),
    ("D03_TopRight_RestingRottie", +43.5, +93.5, 204.0, 233.0, 13.0),
    # Left rail (clean inner & outer margin: x in [-93.5, -58.0])
    ("D04_Left1_RottieSitting",    -93.5, -58.0, 150.5, 201.5, 13.5),
    ("D05_Left2_RottieWithPup",    -93.5, -58.0, 112.0, 150.0, 13.4),
    ("D06_Left3_GoldenLying",      -93.5, -55.0,  80.5, 112.0, 13.5),
    ("D07_Left4_RottieAndPup",     -93.5, -58.5,  33.0,  80.5, 13.5),
    # Right rail (clean inner & outer margin: x in [+58.0, +93.5])
    ("D08_Right1_GoldenSitting",   +58.0, +93.5, 150.0, 204.5, 13.8),
    ("D09_Right2_RottieSitting",   +58.0, +93.5, 101.0, 150.0, 13.5),
    ("D10_Right3_GoldenFamily",    +57.5, +93.5,  67.0, 100.5, 13.2),
    ("D11_Right4_RottieLying",     +56.0, +93.5,  34.5,  67.0, 13.4),
    # Bottom rail (cleanly separated from left/right lower sitting dogs!)
    ("D12_BotLeft_RottieLying",    -93.5, -34.0,   3.5,  41.0, 13.8),
    ("D13_BotMid_ThreePuppies",    -41.5, +10.5,   4.0,  36.0, 12.8),
    ("D14_BotRight_RottieGolden",   +2.5, +93.5,   3.5,  41.5, 13.8),
]


def _extract_clean_vignette_png(
    aligned_inner_rgb: np.ndarray,
    x0_mm: float,
    x1_mm: float,
    z0_mm: float,
    z1_mm: float,
    out_png: Path,
    pad_frac: float = 0.14,
) -> Dict[str, Any]:
    """
    Crop the exact millimeter box `[x0, x1] x [z0, z1]` out of `aligned_inner_rgb`,
    detect the flat recessed gray plate via border-connected uniform-gray floodfill +
    low-gradient mask, replace ONLY the flat plate with `#181B20`, and return exact
    sub-millimeter tight bounding box of the surviving dog silhouette so the 3D mesh
    maps back onto the frame with `< 0.5 mm` accuracy!
    """
    H, W = aligned_inner_rgb.shape[:2]

    def _x2px(xm: float) -> int:
        return int(np.clip(round((xm + 0.5 * SPEC.outer_w) / SPEC.outer_w * W), 0, W))

    def _z2py(zm: float) -> int:
        return int(np.clip(round((SPEC.outer_h - zm) / SPEC.outer_h * H), 0, H))

    px0, px1 = _x2px(x0_mm), _x2px(x1_mm)
    py0, py1 = _z2py(z1_mm), _z2py(z0_mm)  # image Y=0 is Z_max!
    crop = aligned_inner_rgb[py0:py1, px0:px1].copy()
    ch, cw = crop.shape[:2]

    # Mask out any inner dark sight window or stepped inner molding line that intrudes into a corner crop!
    # Also detect the flat uniform gray recessed clay plate (`~172..192` brightness, very low Sobel gradient!)
    gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.hypot(gx, gy)
    grad_sm = cv2.GaussianBlur(grad, (5, 5), 1.2)

    # Estimate flat plate brightness from calmest border pixels (lowest 30% gradient on outer 6px ring)
    border_mask = np.zeros((ch, cw), dtype=bool)
    b = max(3, min(6, min(ch, cw) // 10))
    border_mask[:b, :] = True
    border_mask[-b:, :] = True
    border_mask[:, :b] = True
    border_mask[:, -b:] = True
    calm_border = border_mask & (grad_sm < 10.0) & (gray > 140.0) & (gray < 215.0)
    plate_val = float(np.median(gray[calm_border])) if np.sum(calm_border) > 20 else 182.0

    # Candidate background pixels: dark inner sight opening (< 60) OR flat calm plate matching `plate_val`!
    cand_bg = (
        (gray < 60.0)
        | ((np.abs(gray - plate_val) < 16.5) & (grad_sm < 16.0))
    ).astype(np.uint8)
    # Also gently erode 1px off straight outer frame bevel artifacts hugging crop boundaries
    cand_bg[:2, :] = 1
    cand_bg[-2:, :] = 1
    cand_bg[:, :2] = 1
    cand_bg[:, -2:] = 1

    # Keep ONLY background pixels flood-connected to the outer border of the crop (so smooth bright/gray
    # Rottweiler foreheads and chests inside the dog silhouette are 100% PROTECTED!)
    ff = np.zeros((ch + 2, cw + 2), dtype=np.uint8)
    work = cand_bg.copy()
    # Pad by 1 pixel of guaranteed background so floodfill from (0,0) reaches EVERY border-touching calm pixel!
    padded = np.pad(work, ((1, 1), (1, 1)), mode="constant", constant_values=1)
    ff_mask = np.zeros((padded.shape[0] + 2, padded.shape[1] + 2), dtype=np.uint8)
    cv2.floodFill(padded, ff_mask, (0, 0), 2)
    bg_conn = (padded[1:-1, 1:-1] == 2)

    # Slightly dilate dark shadow boundary? Actually keep crisp drop shadow rim trimmed by 1px so edges stay clean
    fg = (~bg_conn).astype(np.uint8)
    # Remove tiny detached border specks (< 1.5% of crop area) from adjacent dogs/moldings
    n_cc, cc_lbl, cc_stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    min_area = max(60, int(0.018 * ch * cw))
    clean_fg = np.zeros_like(fg)
    for idx in range(1, n_cc):
        area = int(cc_stats[idx, cv2.CC_STAT_AREA])
        # Ignore thin straight molding strips hugging a single border (aspect > 9 and touching edge)
        bw_c = int(cc_stats[idx, cv2.CC_STAT_WIDTH])
        bh_c = int(cc_stats[idx, cv2.CC_STAT_HEIGHT])
        if area >= min_area and max(bw_c / max(1, bh_c), bh_c / max(1, bw_c)) < 8.5:
            clean_fg[cc_lbl == idx] = 1

    # Fallback if threshold was too strict
    if np.sum(clean_fg) < 200:
        clean_fg = fg

    # Smooth mask edge gently by 1 px
    clean_fg = cv2.morphologyEx(clean_fg, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))

    ys, xs = np.where(clean_fg > 0)
    ty0, ty1 = int(ys.min()), int(ys.max()) + 1
    tx0, tx1 = int(xs.min()), int(xs.max()) + 1

    # Exact world mm coordinates of the tight dog silhouette inside the frame!
    world_x0 = -0.5 * SPEC.outer_w + ((px0 + tx0) / float(W)) * SPEC.outer_w
    world_x1 = -0.5 * SPEC.outer_w + ((px0 + tx1) / float(W)) * SPEC.outer_w
    world_z1 = SPEC.outer_h - ((py0 + ty0) / float(H)) * SPEC.outer_h
    world_z0 = SPEC.outer_h - ((py0 + ty1) / float(H)) * SPEC.outer_h

    # Composite tight dog silhouette cleanly onto uniform `#181B20` square canvas for Hunyuan3D-2!
    sub_rgb = crop[ty0:ty1, tx0:tx1].copy()
    sub_fg = clean_fg[ty0:ty1, tx0:tx1]
    bg_col = np.array([24, 27, 32], dtype=np.uint8)
    sub_rgb[sub_fg == 0] = bg_col

    sh, sw = sub_rgb.shape[:2]
    side = int(round(max(sh, sw) / max(0.5, 1.0 - 2.0 * pad_frac)))
    side = max(side, 512)
    scale = (side * (1.0 - 2.0 * pad_frac)) / float(max(sh, sw))
    nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    r_rgb = cv2.resize(sub_rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)
    r_fg = (cv2.resize(sub_fg, (nw, nh), interpolation=cv2.INTER_LINEAR) > 0.45)
    r_rgb[~r_fg] = bg_col

    canvas = np.full((side, side, 3), bg_col, dtype=np.uint8)
    ox, oy = (side - nw) // 2, (side - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = r_rgb
    out_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(out_png)

    return {
        "png": str(out_png),
        "world_x0": round(world_x0, 2),
        "world_x1": round(world_x1, 2),
        "world_z0": round(world_z0, 2),
        "world_z1": round(world_z1, 2),
        "world_w": round(world_x1 - world_x0, 2),
        "world_h": round(world_z1 - world_z0, 2),
        "world_cx": round(0.5 * (world_x0 + world_x1), 2),
        "world_cz": round(0.5 * (world_z0 + world_z1), 2),
    }


def prepare_all_vignettes() -> List[Dict[str, Any]]:
    CROP_DIR.mkdir(parents=True, exist_ok=True)
    src = CONCEPTS / "dogs_r2_master_clay.jpg"
    cr = crop_concept_to_frame_bbox(src, CROP_DIR / "aligned_step1.png", pad_px=24)
    al = align_concept_sight_window(cr, CROP_DIR / "aligned_frame.png", pad_px=24)

    arr = np.asarray(Image.open(al).convert("RGB"), dtype=np.uint8)
    inner = arr[24:-24, 24:-24]

    metas: List[Dict[str, Any]] = []
    for name, x0, x1, z0, z1, r_depth in VIGNETTES:
        meta = _extract_clean_vignette_png(inner, x0, x1, z0, z1, CROP_DIR / f"{name}.png")
        meta["name"] = name
        meta["relief_depth_mm"] = r_depth
        metas.append(meta)

    # Compose 7x2 contact sheet so we can visually inspect all 14 `#181B20`-masked dog vignettes in 1 glance!
    tw, th = 260, 280
    cols, rows = 7, 2
    sheet = Image.new("RGB", (cols * tw + 16, rows * th + 16), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    for i, m in enumerate(metas):
        c, r = i % cols, i // cols
        im = Image.open(m["png"]).convert("RGB")
        im.thumbnail((tw - 10, th - 32), Image.Resampling.LANCZOS)
        px = 8 + c * tw
        py = 8 + r * th
        sheet.paste(im, (px + (tw - im.width) // 2, py + 26 + (th - 30 - im.height) // 2))
        dr.rectangle([px, py, px + tw - 4, py + th - 4], outline=(65, 76, 96), width=1)
        dr.text((px + 6, py + 4), f"{m['name'][:18]} ({m['world_w']:.0f}x{m['world_h']:.0f})", fill=(242, 220, 148))
    sheet_path = CROP_DIR / "_sheet_14_vignettes.jpg"
    sheet.save(sheet_path, quality=90)
    (CROP_DIR / "vignettes_meta.json").write_text(json.dumps(metas, indent=2), encoding="utf-8")
    print("VIGNETTE SHEET:", sheet_path)
    return metas


def _load_vignette_relief_exact(
    raw_glb: Path,
    world_w: float,
    world_h: float,
    relief_depth_mm: float,
    front_slice_frac: float = 0.56,
    max_tris: int = 36_000,
) -> mf.Manifold:
    """
    Load a 384^3 true-3D dog vignette facing strictly FORWARD (`rot_z=0.0`), preserve crisp
    native sculptural faces (ZERO bilateral over-smoothing!), slice cleanly at `front_slice_frac`,
    and scale millimeter-exact to `(world_w, world_h)` with `relief_depth_mm` proud!
    """
    m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=100.0, rot_x_deg=90.0, rot_z_deg=0.0)
    m = _decimate_manifold_if_heavy(m, max_tris=max_tris)

    bb = m.bounding_box()
    wx = max(1e-3, float(bb[3] - bb[0]))
    dy = max(1e-3, float(bb[4] - bb[1]))
    hz = max(1e-3, float(bb[5] - bb[2]))

    # Keep exact natural X/Z mapping to tight vignette bounds (slight +1.5% visual fullness)
    sx = (world_w * 1.015) / wx
    sz = (world_h * 1.015) / hz
    m = m.translate([-0.5 * (bb[0] + bb[3]), -float(bb[1]), -0.5 * (bb[2] + bb[5])])
    slice_y = dy * float(front_slice_frac)
    sy = float(relief_depth_mm) / max(1e-3, slice_y)
    m = m.scale([sx, sy, sz]).translate([0.0, -float(relief_depth_mm), 0.0])

    bb2 = m.bounding_box()
    clip = mf.Manifold.cube(
        [float(bb2[3] - bb2[0]) + 10.0, float(relief_depth_mm) + 8.0, float(bb2[5] - bb2[2]) + 10.0],
        center=False,
    ).translate([float(bb2[0]) - 5.0, 2.2 - (float(relief_depth_mm) + 8.0), float(bb2[2]) - 5.0])
    return m ^ clip


def build_dogs_r4_mosaic(metas: List[Dict[str, Any]], out_stl: Path) -> Dict[str, Any]:
    t0 = time.time()
    GLB_DIR.mkdir(parents=True, exist_ok=True)

    # Sink the flat rear relief base cleanly 1.8 mm BELOW the calm FrameChassis deck (`y_lift_mm=-1.8`)
    # so ONLY the proud true-3D sculpted dogs emerge above our mirror-smooth bronze plate (zero tile seams!)
    # To compensate for the 1.8 mm submersion, build each plaque with `+1.8 mm` extra relief_depth_mm!
    placed_vignettes: List[mf.Manifold] = []
    for i, meta in enumerate(metas):
        name = meta["name"]
        glb_path = GLB_DIR / f"{name}_384.glb"
        print(f"  [{i+1:02d}/{len(metas)}] Sculpting/loading {name} ({meta['world_w']}x{meta['world_h']} mm)...")
        ensure_hero_sculpt_glb(Path(meta["png"]), glb_path, seed=42 + i, octree_resolution=384)
        plaque = _load_vignette_relief_exact(
            glb_path,
            world_w=float(meta["world_w"]),
            world_h=float(meta["world_h"]),
            relief_depth_mm=float(meta["relief_depth_mm"]) + 1.8,
            front_slice_frac=0.56,
            max_tris=34_000,
        )
        placed = place_on_frame_deck(plaque, float(meta["world_cx"]), float(meta["world_cz"]), y_lift_mm=-1.8, spec=SPEC)
        placed_vignettes.append(placed)

    pack = mf.Manifold.batch_boolean(placed_vignettes, mf.OpType.Add)
    # Trim cleanly inside outer museum bezel & outside 95x145 mm photo sight window!
    clip_outer = mf.Manifold.cube(
        [SPEC.outer_w - 0.8, 34.0, SPEC.outer_h - 0.8], center=False
    ).translate([-0.5 * (SPEC.outer_w - 0.8), SPEC.y_front - 30.0, 0.4])
    cut_sight = mf.Manifold.cube(
        [SPEC.sight_w, 60.0, SPEC.sight_h], center=False
    ).translate([-0.5 * SPEC.sight_w, SPEC.y_front - 35.0, SPEC.z_mid - 0.5 * SPEC.sight_h])
    pack_clean = (pack ^ clip_outer) - cut_sight

    # Sleek, dead-flat-back CAD double-stepped museum molding + slim gallery outer bezel!
    slim_spec = FrameSpec(outer_rim_w=3.2, outer_rim_h=5.2, inner_rim_w=6.8, inner_rim_h=3.6)
    ch1 = build_frame_chassis(slim_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=5.2, inner_rim_h=3.6)
    step2_spec = FrameSpec(outer_rim_w=1.8, outer_rim_h=6.2, inner_rim_w=3.2, inner_rim_h=5.4)
    ch2 = build_frame_chassis(step2_spec, include_outer_rim=True, include_inner_rim=True, include_keyholes=True, outer_rim_h=6.2, inner_rim_h=5.4)

    combined = ch1 + ch2 + pack_clean
    parts_list = combined.decompose()
    if len(parts_list) > 1:
        combined = max(parts_list, key=lambda p: abs(p.volume()))

    # Keep crisp full-res budget (~460k tris, NEVER over-decimate away dog eyes/muzzles/fur!)
    combined = _decimate_manifold_if_heavy(combined, max_tris=460_000)
    export_binary_stl_from_manifold(combined, out_stl)
    return {
        "engine": "Dogs_R4_V9_14Vignette_Mosaic",
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 1),
        "qa": audit_prop_stl(out_stl),
        "vignette_count": len(metas),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-crops", action="store_true")
    args = ap.parse_args()

    R4_DIR.mkdir(parents=True, exist_ok=True)
    metas = prepare_all_vignettes()
    if args.preview_crops:
        return

    ref_dogs = CONCEPTS / "ref_dogs.jpg"
    print("\n=== [DOGS R4] ENGINE 4: 14-VIGNETTE FULL-384^3 TRUE-3D MOSAIC ===")
    stl_r4 = R4_DIR / "Dogs_R4_V9_14Vignette_Mosaic.stl"
    r4 = build_dogs_r4_mosaic(metas, stl_r4)
    print("R4 QA:", r4["qa"])

    a4 = render_frame_audit_sheet(
        stl_r4,
        R4_DIR / "Dogs_R4_Mosaic_Audit.jpg",
        title="DOGS R4 — ENGINE 4: 14-Vignette Full-384^3 True-3D Mosaic + Calm Bronze Plate",
        macro_box_frac=(0.12, 0.12, 0.56, 0.56),
    )
    r4["audit_jpg"] = str(a4["sheet"])

    # Full-width HD 4-Across Blind Shuffled Championship Showdown (`R4_14Vignette_Mosaic` vs `R1_V8` vs `R3_V8`)!
    key = compose_wide_blind_frame_sheet(
        candidates={
            "R1_Champion_V8": {
                "ortho": R1_DIR / "Dogs_E1_V8_Audit_01_ortho_clay.png",
                "clay34": R1_DIR / "Dogs_E1_V8_Audit_02_clay_34.png",
                "bronze": R1_DIR / "Dogs_E1_V8_Audit_03_bronze_hero.png",
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
            "R3_V8_MuseumSharp": {
                "ortho": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_01_ortho_clay.png",
                "clay34": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_02_clay_34.png",
                "bronze": R3_DIR / "Dogs_R3_V8_MuseumSharp_Audit_03_bronze_hero.png",
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
            "R4_V9_14Vignette_Mosaic": {
                "ortho": a4["ortho"],
                "clay34": a4["clay34"],
                "bronze": a4["bronze"],
                "macro_box_frac": (0.12, 0.12, 0.56, 0.56),
            },
        },
        target_concept_img=ref_dogs,
        out_path=R4_DIR / "Dogs_R4_BLIND_CHAMPIONSHIP_ABC_HD.jpg",
        seed=202674,
        key_out_path=R4_DIR / "Dogs_R4_BLIND_HD_KEY.json",
    )
    r4["blind_tournament"] = key
    (R4_DIR / "dogs_r4_summary.json").write_text(json.dumps(r4, indent=2), encoding="utf-8")
    print("\nDOGS R4 MOSAIC COMPLETE! HD Blind sheet:", R4_DIR / "Dogs_R4_BLIND_CHAMPIONSHIP_ABC_HD.jpg")


if __name__ == "__main__":
    main()
