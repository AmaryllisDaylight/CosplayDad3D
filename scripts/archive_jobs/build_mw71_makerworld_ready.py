#!/usr/bin/env python3
"""
Curated 4-Shoot EmberStage Ingest + Complete Three-Folder Distribution Builder
for `MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite`
==============================================================================
1. Safely archives raw OAK-D captures from `01_Inbox_Drop/` (`20261207_*_MW71_*`)
   to `99_Raw_Originals_Backup/Studio_Captures/MW_71_20261207/`, moves existing
   Blender CAD renders out of `07_Real_Print_Photos/` into `02_CAD_Renders_And_Diagrams/`,
   polishes & curates all 4 physical setups (Twin V-Diptych Shelves, Bow-Topped 3-Tier
   TBR Shelf, 5-Book Stack, and Smooth Sticker-Wrap Mini Book Keychains) into
   `07_Real_Print_Photos/`, cleans `01_Inbox_Drop/`, and updates `cosplaydad_models.json`.
2. Builds self-contained flat `MakerWorld_Ready/`:
   - `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (Steps 1-3, <=50-char titles, IP-safe tags, PMM `.scad` settings)
   - `cosplaydad_mini_book_studio.scad` & `cosplaydad_focal_and_spacer_bead_studio.scad`
   - All 4 Bambu Lab `.3mf` print profiles + `MW_71_All_39_Watertight_STLs.zip`
   - `01_Cover_Web_4x3_2400x1800.jpg` & `02_Cover_App_3x4_1800x2400.jpg` (real print covers!)
   - `03_`–`05b_` clean un-annotated real-print photos (ZERO text / ZERO lines)
   - `06_`–`10_` `2400x1800` 4:3 Callout, 4-Way Real-Print Bento, 39-STL/22-Bead Suite,
     `1.38" x 0.98"` Sticker-Wrap Cut Diagram, and Bambu `256x256mm` Build-Plate slides
   - `11_Gallery_6_360_Turntable_Spin.gif` (+ `11b_360_Turntable_Spin_4x3.mp4`)
   - `12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf` (2-page illustrated PDF manual & BOM)
3. Builds companion flat `Instagram_Ready/` (`1440x1800` native `4:5` slides + `1080x1350` spin MP4 + `.docx`).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import docx
from docx.shared import Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas as pdf_canvas

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
import emberstage_ingest as ei  # noqa: E402
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
INBOX_DIR = DRIVE_ROOT / "01_Inbox_Drop"
MANIFESTS_DIR = INBOX_DIR / "_manifests"
CULLED_DIR = INBOX_DIR / "_culled"
BACKUP_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "Studio_Captures" / "MW_71_20261207"

MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
CAD_DIR = MW71_DIR / "02_CAD_Renders_And_Diagrams"
STL_DIR = MW71_DIR / "05_Final_STL_Under500k"
BMF_DIR = MW71_DIR / "06_Bambu_3MF_Profile"
RP_DIR = MW71_DIR / "07_Real_Print_Photos"
MW_READY = MW71_DIR / "MakerWorld_Ready"
IG_READY = MW71_DIR / "Instagram_Ready"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

CAD_RENDER_NAMES = {
    "MW71_All_36_STLs_Studio_Showcase.jpg",
    "MW71_Bambu_P2S_BuildPlate_All_36_STLs.jpg",
    "MW71_Focal_And_Spacer_Beads_Preview_Sheet.jpg",
    "MW71_Parametric_CAD_Preview_Sheet.jpg",
    "MW71_StickerWrap_1x0.65x0.2in_Closeup_Render.jpg",
    "MW71_StickerWrap_CenterPageLoop_Closeup_Render.jpg",
    "MW71_StickerWrap_SlimTopLoop_Paged_Macro_Render.jpg",
}


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(
    im: Image.Image,
    tw: int,
    th: int,
    focus_xy: tuple[float, float] = (0.5, 0.52),
    zoom: float = 1.0,
) -> Image.Image:
    w, h = im.size
    tr = tw / th
    sr = w / h
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - cw / 2, 0, w - cw)))
    y0 = int(round(np.clip(cy - ch / 2, 0, h - ch)))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize(
        (tw, th), Image.Resampling.LANCZOS
    )


def pad_dark_velvet(
    im: Image.Image,
    top_frac: float = 0.14,
    bot_frac: float = 0.0,
    top_rgb: tuple[int, int, int] = (7, 9, 13),
    bot_rgb: tuple[int, int, int] = (9, 11, 16),
) -> Image.Image:
    """Extend seamless dark studio velvet above/below EmberStage frames so wide subjects never clip in 4:5 or under headers."""
    w, h = im.size
    pt = int(round(h * top_frac))
    pb = int(round(h * bot_frac))
    out = Image.new("RGB", (w, h + pt + pb), top_rgb)
    if pb > 0:
        bot_patch = Image.new("RGB", (w, pb), bot_rgb)
        out.paste(bot_patch, (0, pt + h))
    out.paste(im, (0, pt))

    arr = np.asarray(out, dtype=np.float32).copy()
    if pt > 0:
        band = max(14, int(h * 0.07))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            y = pt + dy
            arr[y] = np.array(top_rgb, dtype=np.float32) * (1.0 - t) + arr[y] * t
    if pb > 0:
        band_b = max(14, int(h * 0.08))
        for dy in range(band_b):
            t = dy / float(band_b)
            t = t * t * (3.0 - 2.0 * t)
            y = pt + h - 1 - dy
            arr[y] = np.array(bot_rgb, dtype=np.float32) * (1.0 - t) + arr[y] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def polish_real_still(
    src_path: Path,
    tw: int = 2400,
    th: int = 1800,
    focus_xy: tuple[float, float] = (0.50, 0.50),
    zoom: float = 1.04,
    contrast: float = 1.05,
    brightness: float = 1.02,
) -> Image.Image:
    """Zero-halo velvet lint despeckle + crisp micro-contrast retouch on real physical prints."""
    with Image.open(src_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    im = ei.despeckle_dark_velvet(im, luma_ceiling=48.0, spike_delta=11.0)
    cropped = fit_crop(im, tw, th, focus_xy=focus_xy, zoom=zoom)
    if abs(brightness - 1.0) > 1e-3:
        cropped = ImageEnhance.Brightness(cropped).enhance(brightness)
    if abs(contrast - 1.0) > 1e-3:
        cropped = ImageEnhance.Contrast(cropped).enhance(contrast)
    return cropped.filter(ImageFilter.UnsharpMask(radius=1.25, percent=40, threshold=3))


def apply_top_scrim(im: Image.Image, frac: float = 0.30, opacity: float = 0.90) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.58), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[10.0, 13.0, 18.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.84, opacity: float = 0.82) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - start_frac) / (1.0 - start_frac), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[9.0, 12.0, 17.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_header_and_pills(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    top_scrim_frac: float = 0.30,
) -> Image.Image:
    canvas = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.90)
    if bottom_pills:
        canvas = apply_bottom_scrim(canvas, start_frac=0.84, opacity=0.82)
    canvas = canvas.convert("RGBA")
    w, h = canvas.size
    portrait = h > w

    badge_sz = 40 if not portrait else 36
    title_sz = 138 if not portrait else 112
    sub_sz = 58 if not portrait else 46

    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > w * 0.86 and badge_sz > 26:
        badge_sz -= 2
        f_badge = load_din(badge_sz, 700, 85)
    while (f_title.getbbox(title_text)[2] - f_title.getbbox(title_text)[0]) > w * 0.885 and title_sz > 60:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)
    while (f_sub.getbbox(sub_text)[2] - f_sub.getbbox(sub_text)[0]) > w * 0.885 and sub_sz > 30:
        sub_sz -= 2
        f_sub = load_din(sub_sz, 700, 84)

    y_top = int(h * (0.044 if not portrait else 0.052))
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_pad, py_pad = int(badge_sz * 0.68), int(badge_sz * 0.32)
    pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
    px0 = (w - pw) // 2

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = y_top + ph + int(h * 0.016) - tb[1]

    sb = f_sub.getbbox(sub_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * 0.014) - sb[1]

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, y_top + 6, px0 + pw, y_top + ph + 6], radius=ph // 2, fill=(0, 0, 0, 165))
    sd.text((tx, ty + 7), title_text, font=f_title, fill=(0, 0, 0, 195))
    sd.text((sx, sy + 5), sub_text, font=f_sub, fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, sh)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([px0, y_top, px0 + pw, y_top + ph], radius=ph // 2, fill=(20, 202, 118, 255))
    od.text((px0 + px_pad - bb[0], y_top + py_pad - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), sub_text, font=f_sub, fill=(232, 179, 86, 255))

    if bottom_pills:
        p_sz = 32 if not portrait else 27
        f_p = load_din(p_sz, 700, 86)
        gap = 16
        bpad_x, bpad_y = 22, 11
        while True:
            items = []
            for txt in bottom_pills:
                b = f_p.getbbox(txt)
                items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
            tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
            if tot_w <= w * 0.89 or p_sz <= 21:
                break
            p_sz -= 2
            f_p = load_din(p_sz, 700, 86)
        cx = (w - tot_w) // 2
        by0 = int(h * 0.942) - items[0][3]
        for txt, b, bw_i, bh_i in items:
            od.rounded_rectangle(
                [cx, by0, cx + bw_i, by0 + bh_i],
                radius=bh_i // 2,
                fill=(13, 18, 25, 240),
                outline=(232, 179, 86, 210),
                width=3,
            )
            od.text((cx + bpad_x - b[0], by0 + bpad_y - b[1]), txt, font=f_p, fill=(245, 249, 255, 255))
            cx += bw_i + gap

    return Image.alpha_composite(canvas, ov).convert("RGB")


def ingest_all_4_mw71_shoots() -> dict[str, Path]:
    """
    Archive raw `01_Inbox_Drop/20261207_*_MW71_*` captures to `99_Raw_Originals_Backup`,
    move existing Blender CAD renders to `02_CAD_Renders_And_Diagrams/`, curate & polish
    8 real physical stills + 3 spin videos into `07_Real_Print_Photos/`, and clean Inbox!
    """
    CAD_DIR.mkdir(parents=True, exist_ok=True)
    RP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Move existing CAD renders out of `07_Real_Print_Photos/` into `02_CAD_Renders_And_Diagrams/`
    for cad_name in sorted(CAD_RENDER_NAMES):
        old_p = RP_DIR / cad_name
        new_p = CAD_DIR / cad_name
        if old_p.exists():
            shutil.copy2(old_p, new_p)
            old_p.unlink()

    # 2. Check if raw MW71 files are currently in `01_Inbox_Drop/` (or already backed up on a re-run)
    inbox_mw71 = sorted(INBOX_DIR.glob("20261207_*_MW71_*"))
    if inbox_mw71:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        for f in inbox_mw71:
            shutil.copy2(f, BACKUP_DIR / f.name)
        if MANIFESTS_DIR.exists():
            for mf in sorted(MANIFESTS_DIR.glob("*mw71*.json")):
                shutil.copy2(mf, BACKUP_DIR / mf.name)
        src_root = BACKUP_DIR
    elif BACKUP_DIR.exists() and any(BACKUP_DIR.glob("20261207_*_MW71_*")):
        src_root = BACKUP_DIR
    else:
        raise FileNotFoundError("Could not find MW71 shoots in 01_Inbox_Drop or 99_Raw_Originals_Backup!")

    # 3. Polish & export the 8 curated physical stills across all 4 sessions into `07_Real_Print_Photos/`
    curated_specs = [
        # (dst_name, raw_name, focus_xy, zoom, contrast, brightness)
        (
            "01_EmberStage_HERO_TwinShelves_0deg_IceRimWarmKey_4x3_2400x1800.jpg",
            "20261207_214500_MW71_shot02_0deg_tile17_ice_rim_warm_key_master_2400x1800.jpg",
            (0.485, 0.48),
            1.06,
            1.06,
            1.03,
        ),
        (
            "02_EmberStage_TwinShelves_270deg_IceRimWarmKey_4x3_2400x1800.jpg",
            "20261207_214500_MW71_shot06_270deg_tile17_ice_rim_warm_key_master_2400x1800.jpg",
            (0.475, 0.48),
            1.06,
            1.06,
            1.03,
        ),
        (
            "03_EmberStage_BowShelf_0deg_CatalogWhite_4x3_2400x1800.jpg",
            "20261207_213406_MW71_shot02_0deg_tile01_catalog_white_master_2400x1800.jpg",
            (0.459, 0.46),
            1.14,
            1.05,
            1.01,
        ),
        (
            "04_EmberStage_BowShelf_270deg_IceRimWarmKey_4x3_2400x1800.jpg",
            "20261207_213406_MW71_shot07_270deg_tile17_ice_rim_warm_key_master_2400x1800.jpg",
            (0.461, 0.46),
            1.14,
            1.06,
            1.04,
        ),
        (
            "05_EmberStage_5BookStack_0deg_CatalogWhite_4x3_2400x1800.jpg",
            "20261207_213957_MW71_shot02_0deg_tile01_catalog_white_master_2400x1800.jpg",
            (0.503, 0.50),
            1.44,
            1.05,
            1.02,
        ),
        (
            "06_EmberStage_5BookStack_270deg_Sculpted34_4x3_2400x1800.jpg",
            "20261207_213957_MW71_shot07_270deg_tile02_sculpted_3_4_master_2400x1800.jpg",
            (0.478, 0.50),
            1.42,
            1.06,
            1.05,
        ),
        (
            "07_EmberStage_StickerWrapKeychains_80deg_SculptedObsidian_4x3_2400x1800.jpg",
            "20261207_222632_MW71_shot04_80deg_tile20_sculpted_obsidian_master_2400x1800.jpg",
            (0.542, 0.52),
            1.28,
            1.06,
            1.05,
        ),
        (
            "08_EmberStage_StickerWrapKeychains_0deg_IceRimWarmKey_4x3_2400x1800.jpg",
            "20261207_222632_MW71_shot03_0deg_tile17_ice_rim_warm_key_master_2400x1800.jpg",
            (0.502, 0.49),
            1.30,
            1.06,
            1.04,
        ),
    ]

    exported: dict[str, Path] = {"src_root": src_root}
    for dst_name, raw_name, fxy, zm, ct, br in curated_specs:
        out_p = RP_DIR / dst_name
        polished = polish_real_still(
            src_root / raw_name, tw=2400, th=1800, focus_xy=fxy, zoom=zm, contrast=ct, brightness=br
        )
        polished.save(out_p, "JPEG", quality=95, optimize=True)
        exported[dst_name[:2]] = out_p

    # Copy top 360° spin MP4s into `07_Real_Print_Photos/`
    vid_map = [
        ("09_EmberStage_5BookStack_360_Spin_4x3.mp4", "20261207_213957_MW71_video_mw71_parametric_mini_book_keychain_and_360_spin_4x3_MW.mp4"),
        ("10_EmberStage_StickerWrapKeychains_360_Spin_4x3.mp4", "20261207_222632_MW71_video_mw71_parametric_mini_book_keychain_and_360_spin_4x3_MW.mp4"),
        ("11_EmberStage_TwinShelves_360_Spin_4x3.mp4", "20261207_214500_MW71_video_mw71_parametric_mini_book_keychain_and_360_spin_4x3_MW.mp4"),
    ]
    for dst_v, raw_v in vid_map:
        vp = src_root / raw_v
        if vp.exists():
            shutil.copy2(vp, RP_DIR / dst_v)
            exported[dst_v[:2] + "_mp4"] = RP_DIR / dst_v

    # 4. Purge processed MW71 files from `01_Inbox_Drop/` so the single dropbox stays 100% clean
    if inbox_mw71:
        sessions = {"20261207_213406", "20261207_213957", "20261207_214500", "20261207_222632"}
        for f in inbox_mw71:
            if f.exists():
                f.unlink()
        if MANIFESTS_DIR.exists():
            for mf in list(MANIFESTS_DIR.glob("*mw71*.json")):
                mf.unlink()
            if not any(MANIFESTS_DIR.iterdir()):
                MANIFESTS_DIR.rmdir()
        if CULLED_DIR.exists():
            for cf in list(CULLED_DIR.iterdir()):
                if cf.is_file() and any(cf.name.startswith(ts) for ts in sessions):
                    cf.unlink()
            if not any(CULLED_DIR.iterdir()):
                CULLED_DIR.rmdir()

    ei.export_pi_model_catalog()
    return exported


def build_callout_slide(bow_shelf_raw: Path) -> Image.Image:
    """
    2400x1800 Feature Anatomy Callout Slide on the ultra-sharp (`sh: 294.6`) solo
    Bow-Topped 3-Tier Arched TBR Bookshelf. Dynamically measures the rendered shelf
    bounding box so all 6 radial dogleg leader lines hit exact physical targets
    with ZERO crossing lines!
    """
    with Image.open(bow_shelf_raw) as raw:
        clean = ei.despeckle_dark_velvet(ImageOps.exif_transpose(raw).convert("RGB"))
    padded = pad_dark_velvet(clean, top_frac=0.18, bot_frac=0.06)
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.459, 0.49), zoom=1.08)
    base = ImageEnhance.Contrast(base).enhance(1.06)
    base = base.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))

    # Detect exact rendered shelf bbox in central band [0.30..0.70] x [0.22..0.86]
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    h, w = lum.shape
    roi = lum[int(h * 0.20) : int(h * 0.86), int(w * 0.30) : int(w * 0.70)]
    ys, xs = np.nonzero(roi > 72.0)
    sx0 = (int(w * 0.30) + int(np.percentile(xs, 1))) / w
    sx1 = (int(w * 0.30) + int(np.percentile(xs, 99))) / w
    sy0 = (int(h * 0.20) + int(np.percentile(ys, 1))) / h
    sy1 = (int(h * 0.20) + int(np.percentile(ys, 99))) / h
    sw = sx1 - sx0
    sh = sy1 - sy0
    sx_mid = 0.5 * (sx0 + sx1)

    base = draw_header_and_pills(
        base,
        badge_text="PARAMETRIC OPENSCAD SUITE  •  ANATOMY",
        title_text="100% CUSTOMIZABLE BOOKS & TBR SHELVES",
        sub_text="6 MINI BOOK MODES  •  22 FOCAL & SPACER BEADS  •  ZERO SUPPORTS",
        bottom_pills=["2 .SCAD GENERATORS", "39 PRE-EXPORTED STLS", "4 BAMBU .3MF PROFILES"],
    )

    canvas = base.convert("RGBA")
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_head = load_din(33, 700, 85)
    f_sub = load_din(24, 600, 86)

    callouts = [
        (
            "L",
            0.35,
            (sx_mid - 0.08 * sw, sy0 + 0.07 * sh),
            "SCULPTED RIBBON BOW",
            "Or Clean Arch / Ø3.6mm Charm Socket",
            (20, 202, 118),
        ),
        (
            "L",
            0.54,
            (sx0 + 0.06 * sw, sy0 + 0.46 * sh),
            "1–4 TIER ARCHED TBR SHELF",
            "Auto-Sizes to Any Book Count & Width",
            (232, 179, 86),
        ),
        (
            "L",
            0.73,
            (sx0 + 0.24 * sw, sy0 + 0.80 * sh),
            "PLAIN, STACK & KEYCHAIN BOOKS",
            "5-Groove Page Edges & Reinforced Loops",
            (20, 202, 118),
        ),
        (
            "R",
            0.36,
            (sx1 - 0.05 * sw, sy0 + 0.24 * sh),
            "PRINTS FLAT  •  ZERO SUPPORTS",
            "100% Watertight Manifold Geometry",
            (232, 179, 86),
        ),
        (
            "R",
            0.55,
            (sx1 - 0.16 * sw, sy0 + 0.62 * sh),
            "1.0\" STICKER-WRAP & Ø3.5MM BEAD",
            "Fits 1.38\"x0.98\" Covers & Metal Bead Bars",
            (20, 202, 118),
        ),
        (
            "R",
            0.74,
            (sx1 - 0.06 * sw, sy0 + 0.84 * sh),
            "39 READY STLS + PDF CUT GUIDE",
            "Slice Instantly or Customize in Browser",
            (232, 179, 86),
        ),
    ]

    pill_w = 570
    pill_h = 112
    for side, py_f, (tx_f, ty_f), c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.042) if side == "L" else int(w - w * 0.042 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h

        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = anchor_x + (52 if side == "L" else -52)

        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 245), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 225), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

        pd.rounded_rectangle(
            [px0, py0, px1, py1],
            radius=22,
            fill=(13, 17, 23, 244),
            outline=(*acc, 235),
            width=3,
        )
        pd.text((px0 + 22, py0 + 18), c_title, font=f_head, fill=(248, 251, 255, 255))
        pd.text((px0 + 22, py0 + 62), c_sub, font=f_sub, fill=(205, 214, 226, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def draw_panel_tag(draw: ImageDraw.ImageDraw, x0: int, y0: int, txt: str, acc: tuple[int, int, int]) -> None:
    f = load_din(28, 700, 85)
    b = f.getbbox(txt)
    pw, ph = (b[2] - b[0]) + 34, (b[3] - b[1]) + 18
    draw.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(11, 15, 22, 232), outline=(*acc, 225), width=3)
    draw.text((x0 + 17 - b[0], y0 + 9 - b[1]), txt, font=f, fill=(248, 251, 255, 255))


def build_realprint_4way_bento(p_twin: Path, p_bow: Path, p_stack: Path, p_keys: Path) -> Image.Image:
    """2400x1800 2x2 Real-Print Showcase across all 4 physical EmberStage shoots."""
    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    pw, ph = 1130, 625
    gx0, gx1 = 56, 1214
    gy0, gy1 = 415, 1062

    panels = [
        (p_twin, gx0, gy0, (0.485, 0.47), 1.08, "CLEAN ARCH + BOW ARCH 3-TIER SHELVES", (20, 202, 118)),
        (p_bow, gx1, gy0, (0.460, 0.45), 1.05, "BOW TBR BOOKCASE (HOLDS 27 MINI BOOKS)", (232, 179, 86)),
        (p_stack, gx0, gy1, (0.50, 0.50), 1.06, "STACKED & STANDING SHELF MINI BOOKS", (232, 179, 86)),
        (p_keys, gx1, gy1, (0.52, 0.51), 1.05, "1.0\" STICKER-WRAP MINI BOOK KEYCHAINS", (20, 202, 118)),
    ]
    rgba = comp.convert("RGBA")
    ov = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for src, x, y, fxy, zm, label, acc in panels:
        im = fit_crop(Image.open(src).convert("RGB"), pw, ph, focus_xy=fxy, zoom=zm)
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=24, fill=255)
        rgba.paste(im, (x, y), mask)
        od.rounded_rectangle([x, y, x + pw - 1, y + ph - 1], radius=24, outline=(*acc, 185), width=3)
        draw_panel_tag(od, x + 22, y + ph - 66, label, acc)

    merged = Image.alpha_composite(rgba, ov).convert("RGB")
    return draw_header_and_pills(
        merged,
        badge_text="REAL BAMBU LAB PRINTS  •  ZERO SUPPORTS",
        title_text="ONE SUITE • ENDLESS BOOKISH GIFTS",
        sub_text="PRINT DESK TBR BOOKSHELVES, BOOK STACKS & STICKER-WRAP KEYCHAINS",
        bottom_pills=["0.16MM LAYER HEIGHT", "MATTE OR SILK PLA", "CUSTOMIZE IN BROWSER"],
        top_scrim_frac=0.25,
    )


def build_39stl_and_beads_slide(all_showcase_cad: Path, beads_cad: Path) -> Image.Image:
    """2400x1800 Multi-Color 39-STL + 22-Bead Parametric Studio Showcase Slide."""
    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    left = fit_crop(Image.open(all_showcase_cad).convert("RGB"), 1480, 1245, focus_xy=(0.50, 0.50), zoom=1.0)
    right = fit_crop(Image.open(beads_cad).convert("RGB"), 784, 1245, focus_xy=(0.50, 0.50), zoom=1.0)

    rgba = comp.convert("RGBA")
    ov = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for im, x, y, w_i, h_i, lbl, acc in [
        (left, 56, 420, 1480, 1245, "23 BOOK, STACK, SHELF & 2-PC BEADABLE STLS", (20, 202, 118)),
        (right, 1560, 420, 784, 1245, "17 FOCAL & SPACER BEADS (Ø3.5MM)", (232, 179, 86)),
    ]:
        mask = Image.new("L", (w_i, h_i), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w_i - 1, h_i - 1], radius=24, fill=255)
        rgba.paste(im, (x, y), mask)
        od.rounded_rectangle([x, y, x + w_i - 1, y + h_i - 1], radius=24, outline=(*acc, 190), width=3)
        draw_panel_tag(od, x + 22, y + h_i - 68, lbl, acc)

    merged = Image.alpha_composite(rgba, ov).convert("RGB")
    return draw_header_and_pills(
        merged,
        badge_text="2 OPENSCAD GENERATORS  •  ZERO AMS WASTE",
        title_text="39 PRE-EXPORTED STLS + Ø3.5MM BEAD STUDIO",
        sub_text="2-PIECE SLIP-FIT COLORED COVERS + CREAM PAGES LOCK ON METAL BEAD BARS",
        bottom_pills=["ROMANCE / FANTASY / CUSTOM SPINES", "HOUSES • STARS • HEARTS • MONOGRAM CUBES"],
        top_scrim_frac=0.25,
    )


def build_stickerwrap_cutguide_slide(macro_top_cad: Path, macro_center_cad: Path) -> Image.Image:
    """2400x1800 Dual Keychain Loop Macro + Exact 1.38\" x 0.98\" (35 x 25 mm) Dust-Jacket Sticker Diagram."""
    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    left = fit_crop(Image.open(macro_top_cad).convert("RGB"), 1130, 860, focus_xy=(0.50, 0.50), zoom=1.0)
    right = fit_crop(Image.open(macro_center_cad).convert("RGB"), 1130, 860, focus_xy=(0.50, 0.50), zoom=1.0)

    rgba = comp.convert("RGBA")
    ov = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for im, x, y, lbl, acc in [
        (left, 56, 415, "SLIM TOP LOOP + 5-GROOVE CLOSED PAGES (#21)", (20, 202, 118)),
        (right, 1214, 415, "CENTER-OF-PAGES U-LOOP + SMOOTH SPINE (#19 / #23)", (232, 179, 86)),
    ]:
        mask = Image.new("L", (1130, 860), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, 1129, 859], radius=24, fill=255)
        rgba.paste(im, (x, y), mask)
        od.rounded_rectangle([x, y, x + 1129, y + 859], radius=24, outline=(*acc, 195), width=3)
        draw_panel_tag(od, x + 22, y + 792, lbl, acc)

    # Bottom Full-Width Printable Sticker Wrap Spec Banner (`y = 1305 .. 1655`)
    bx0, by0, bx1, by1 = 56, 1305, 2344, 1655
    od.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=(15, 21, 30, 248), outline=(20, 202, 118, 225), width=3)

    f_btitle = load_din(40, 700, 85)
    f_bsub = load_din(30, 600, 86)
    f_zone = load_din(30, 700, 85)
    od.text((96, 1336), "EXACT STICKER / DUST-JACKET CUT TEMPLATE (FOR 1.00\" x 0.65\" x 0.20\" MINI BOOKS)", font=f_btitle, fill=(250, 252, 255, 255))
    od.text((96, 1392), "Total Vinyl / Sticker Cut Size:  1.38 in x 0.98 in  (35.0 mm x 25.0 mm)  —  Leaves Clean 0.45 mm Fore-Edge Margin!", font=f_bsub, fill=(232, 179, 86, 255))

    # Visual 3-zone wrap bar (`Back Cover 0.53"` | `Spine 0.31"` | `Front Cover 0.53"`)
    zx0, zy0, zy1 = 96, 1455, 1618
    w_back, w_spine, w_front = 840, 500, 840
    od.rounded_rectangle([zx0, zy0, zx0 + w_back, zy1], radius=14, fill=(24, 38, 54, 255), outline=(95, 165, 245, 235), width=3)
    od.rounded_rectangle([zx0 + w_back + 14, zy0, zx0 + w_back + 14 + w_spine, zy1], radius=14, fill=(38, 30, 18, 255), outline=(232, 179, 86, 245), width=3)
    od.rounded_rectangle([zx0 + w_back + w_spine + 28, zy0, zx0 + w_back + w_spine + 28 + w_front, zy1], radius=14, fill=(18, 44, 34, 255), outline=(20, 202, 118, 245), width=3)

    for rx, rw, z_t1, z_t2 in [
        (zx0, w_back, "BACK COVER ZONE", "0.53 in  (13.5 mm)  x  0.98 in  (25.0 mm)"),
        (zx0 + w_back + 14, w_spine, "ROUNDED SPINE", "0.31 in  (8.0 mm)"),
        (zx0 + w_back + w_spine + 28, w_front, "FRONT COVER ZONE", "0.53 in  (13.5 mm)  x  0.98 in  (25.0 mm)"),
    ]:
        b1 = f_zone.getbbox(z_t1)
        b2 = f_bsub.getbbox(z_t2)
        od.text((rx + (rw - (b1[2] - b1[0])) // 2 - b1[0], zy0 + 30 - b1[1]), z_t1, font=f_zone, fill=(248, 251, 255, 255))
        od.text((rx + (rw - (b2[2] - b2[0])) // 2 - b2[0], zy0 + 88 - b2[1]), z_t2, font=f_bsub, fill=(208, 218, 230, 255))

    merged = Image.alpha_composite(rgba, ov).convert("RGB")
    return draw_header_and_pills(
        merged,
        badge_text="CANVA / CRICUT STICKER READY  •  3 LOOP STYLES",
        title_text="SMOOTH STICKER-WRAP BOOK KEYCHAINS",
        sub_text="ZERO SPINE RIDGES SO MINI BOOK COVER STICKERS WRAP FLAT & BUBBLE-FREE",
        bottom_pills=["12-PACK BAMBU .3MFS INCLUDED", "PDF STICKER CUT GUIDE INCLUDED"],
        top_scrim_frac=0.25,
    )


def build_bambu_plate_slide(plate_cad: Path) -> Image.Image:
    """2400x1800 Bambu Lab 256x256mm Zero-Support Build Plate Layout Slide."""
    raw = Image.open(plate_cad).convert("RGB")
    padded = pad_dark_velvet(raw, top_frac=0.16, bot_frac=0.05, top_rgb=(12, 15, 20), bot_rgb=(12, 15, 20))
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.50, 0.49), zoom=1.02)
    base = ImageEnhance.Contrast(base).enhance(1.05)
    return draw_header_and_pills(
        base,
        badge_text="4 BAMBU LAB .3MF PROFILES  •  256x256MM PEI",
        title_text="ZERO SUPPORTS • SLICE & PRINT FAST",
        sub_text="INCLUDES COMPLETE 39-MODEL SUITE .3MF + THREE 12-PACK STICKER-BOOK .3MFS",
        bottom_pills=["0.16MM HIGH QUALITY", "0 SUPPORTS REQUIRED", "P1S / P2S / X1C / A1"],
    )


def build_ig_hero_4x5(bow_ice_raw: Path) -> Image.Image:
    """
    Native 1440x1800 4:5 Instagram Hero Cover using the tack-sharp (`sh: 233.9`)
    Bow-Topped 3-Tier Arched TBR Bookshelf packed with ~20 tiny books in warm-key + ice-blue rim light.
    """
    with Image.open(bow_ice_raw) as raw:
        clean = ei.despeckle_dark_velvet(ImageOps.exif_transpose(raw).convert("RGB"))
    padded = pad_dark_velvet(clean, top_frac=0.18, bot_frac=0.06)
    base = fit_crop(padded, 1440, 1800, focus_xy=(0.460, 0.48), zoom=1.22)
    base = ImageEnhance.Contrast(base).enhance(1.06)
    base = ImageEnhance.Brightness(base).enhance(1.04)
    base = base.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    return draw_header_and_pills(
        base,
        badge_text="BOOKTOK MINIATURE STUDIO  •  .SCAD + STLS",
        title_text="MINI BOOKS & TBR SHELF",
        sub_text="KEYCHAINS • STICKER BOOKS • Ø3.5MM BEADS",
        bottom_pills=["SWIPE FOR 360° SPIN ->", "FREE ON MAKERWORLD"],
    )


def build_ig_two_panel_4x5(
    top_img_path: Path,
    bot_img_path: Path,
    top_fxy: tuple[float, float],
    bot_fxy: tuple[float, float],
    badge: str,
    title: str,
    sub: str,
    top_label: str,
    bot_label: str,
    pills: list[str],
) -> Image.Image:
    """Native 1440x1800 4:5 vertical stacked split slide."""
    comp = Image.new("RGB", (1440, 1800), (10, 13, 18))
    pw, ph = 1328, 560
    t_im = fit_crop(Image.open(top_img_path).convert("RGB"), pw, ph, focus_xy=top_fxy, zoom=1.04)
    b_im = fit_crop(Image.open(bot_img_path).convert("RGB"), pw, ph, focus_xy=bot_fxy, zoom=1.04)

    rgba = comp.convert("RGBA")
    ov = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for im, y, lbl, acc in [
        (t_im, 430, top_label, (20, 202, 118)),
        (b_im, 1022, bot_label, (232, 179, 86)),
    ]:
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=24, fill=255)
        rgba.paste(im, (56, y), mask)
        od.rounded_rectangle([56, y, 56 + pw - 1, y + ph - 1], radius=24, outline=(*acc, 195), width=3)
        draw_panel_tag(od, 78, y + ph - 66, lbl, acc)

    merged = Image.alpha_composite(rgba, ov).convert("RGB")
    return draw_header_and_pills(merged, badge_text=badge, title_text=title, sub_text=sub, bottom_pills=pills, top_scrim_frac=0.25)


def build_ig_cta_slide(hero_photo_path: Path) -> Image.Image:
    """1440x1800 Branded @CosplayDad3D MakerWorld Free Download End-Card."""
    src = Image.open(hero_photo_path).convert("RGB")
    bg = fit_crop(src, 1440, 1800, focus_xy=(0.485, 0.50), zoom=1.0).filter(ImageFilter.GaussianBlur(15))
    bg = ImageEnhance.Brightness(bg).enhance(0.36)
    fg_crop = fit_crop(src, 880, 860, focus_xy=(0.485, 0.48), zoom=1.02)

    canvas = bg.convert("RGBA")
    w, h = canvas.size
    bx0, by0 = (w - 880) // 2, 415

    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([bx0 - 8, by0 - 8, bx0 + 888, by0 + 868], radius=46, fill=(20, 202, 118, 255))

    mask = Image.new("L", (880, 860), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 880, 860], radius=40, fill=255)
    canvas.alpha_composite(card)
    canvas.paste(fg_crop, (bx0, by0), mask)

    f_top = load_din(40, 700, 85)
    f_big = load_din(92, 700, 84)
    f_mid = load_din(48, 700, 85)
    f_cta = load_din(52, 700, 85)
    f_sub = load_din(36, 600, 86)
    d = ImageDraw.Draw(canvas)

    def center_txt(y: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        b = font.getbbox(txt)
        tw = b[2] - b[0]
        d.text(((w - tw) // 2 - b[0], y - b[1]), txt, font=font, fill=fill)

    center_txt(92, "FREE PARAMETRIC .SCAD + 39 STLS + 4 .3MFS", f_top, (20, 202, 118, 255))
    center_txt(162, "PRINT YOUR MINI TBR!", f_big, (250, 252, 255, 255))
    center_txt(280, "KEYCHAINS • STICKER BOOKS • BEADABLE • SHELVES", f_mid, (232, 179, 86, 255))

    pw_btn, ph_btn = 1160, 136
    px0, py0 = (w - pw_btn) // 2, 1365
    d.rounded_rectangle([px0, py0, px0 + pw_btn, py0 + ph_btn], radius=ph_btn // 2, fill=(20, 202, 118, 255))
    cta_txt = "DOWNLOAD FREE ON MAKERWORLD"
    cb = f_cta.getbbox(cta_txt)
    d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], py0 + 39 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    center_txt(1555, "Search \"@CosplayDad3D\" or Tap Link in Bio!", f_mid, (250, 252, 255, 255))
    center_txt(1638, "Zero Supports  •  1.38\"x0.98\" Sticker Cut PDF Included", f_sub, (195, 206, 222, 255))
    return canvas.convert("RGB")


def encode_spin_gif(mp4_path: Path, gif_out: Path) -> None:
    """Create a smooth, MakerWorld-friendly (<14 MB) 640x480 12fps looping GIF from the 360° spin MP4."""
    vf = "fps=12,scale=640:480:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3"
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        "0.5",
        "-t",
        "9.0",
        "-i",
        str(mp4_path),
        "-vf",
        vf,
        "-loop",
        "0",
        str(gif_out),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def build_stl_zip(zip_out: Path) -> int:
    """Package all 40 pre-exported watertight STLs (23 Books/Shelves + 17 Focal/Spacer Beads) into one clean ZIP."""
    count = 0
    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(STL_DIR.rglob("*.stl")):
            zf.write(p, arcname=str(p.relative_to(STL_DIR)))
            count += 1
    return count


def build_reference_pdf(pdf_out: Path) -> None:
    """Build a crisp 2-page PDF manual: Sticker Cut Template, Non-Affiliate Bead Hardware BOM & 39-STL Index."""
    c = pdf_canvas.Canvas(str(pdf_out), pagesize=letter)
    w, h = letter  # 612 x 792 pt

    # Page 1 Header Banner
    c.setFillColor(colors.HexColor("#0F1722"))
    c.rect(0, h - 88, w, 88, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#14CA76"))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(36, h - 28, "@COSPLAYDAD3D  •  MW_71 MAKERWORLD DOCUMENTATION & STICKER CUT GUIDE")
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 19)
    c.drawString(36, h - 52, "Mini Book Keychain, Beadable Book & Arched TBR Shelf Suite")
    c.setFillColor(colors.HexColor("#E8B356"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(36, h - 72, "Exact 1.38\" x 0.98\" (35.0 x 25.0 mm) Sticker Cut Template  •  Non-Affiliate Hardware BOM  •  Customizer Tips")

    y = h - 116
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(36, y, "1. Printable Mini Book Cover Dust-Jacket / Sticker Cut Template (Models #15–#17, #19, #21–#23)")
    y -= 16
    c.setFont("Helvetica", 9.8)
    c.setFillColor(colors.HexColor("#2D3748"))
    c.drawString(36, y, "All Sticker-Wrap mini books measure exactly 1.00\" x 0.65\" x 0.20\" (25.40 x 16.51 x 5.08 mm) with smooth spines & covers.")
    y -= 14
    c.drawString(36, y, "Size your Canva / Cricut / Silhouette vinyl book-cover stickers to 1.38\" W x 0.98\" H (35.0 mm x 25.0 mm) for a 0.45 mm margin:")

    # Visual Sticker Diagram Box
    y -= 104
    c.setStrokeColor(colors.HexColor("#CBD5E0"))
    c.setFillColor(colors.HexColor("#F7FAFC"))
    c.roundRect(36, y, 540, 88, 8, stroke=1, fill=1)

    # 3 Zones inside diagram
    zx = 66
    zy = y + 18
    zh = 52
    zones = [
        (185, "#E6F4EA", "#14CA76", "BACK COVER", "0.53 in  (13.5 mm) W", "x  0.98 in  (25.0 mm) H"),
        (110, "#FEF6E6", "#D69E2E", "ROUNDED SPINE", "0.31 in  (8.0 mm)", "Center Spine Art"),
        (185, "#E6F4EA", "#14CA76", "FRONT COVER", "0.53 in  (13.5 mm) W", "x  0.98 in  (25.0 mm) H"),
    ]
    for zw, bg_h, st_h, t1, t2, t3 in zones:
        c.setFillColor(colors.HexColor(bg_h))
        c.setStrokeColor(colors.HexColor(st_h))
        c.setLineWidth(1.4)
        c.roundRect(zx, zy, zw, zh, 5, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#1A202C"))
        c.setFont("Helvetica-Bold", 9.5)
        c.drawCentredString(zx + zw / 2, zy + 35, t1)
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(zx + zw / 2, zy + 21, t2)
        c.drawCentredString(zx + zw / 2, zy + 9, t3)
        zx += zw + 10

    y -= 26
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(36, y, "2. Optional Non-Affiliate Craft Hardware BOM (Zero Affiliate Links)")
    y -= 18

    bom_rows = [
        ("Item / Role", "Exact Size / Spec", "Generic Amazon / Craft Store Search Term"),
        ("Keychain Jump Rings & Clasps", "8mm Open Jump Ring + Lobster Clasp", "\"8mm jump rings lobster clasp keychain hardware bulk\""),
        ("Beadable Keychain Blank Bar", "2.0–2.5 mm Metal Rod (< 3.5 mm hole)", "\"beadable keychain bars bulk metal blank\""),
        ("Beadable Bookmark Metal Bar", "2.0 mm Rod w/ Top Loop & End Ball", "\"beadable bookmark blank metal bar\""),
        ("Printable Vinyl Sticker Paper", "Matte or Glossy Inkjet + Clear Laminate", "\"printable vinyl sticker paper inkjet + self adhesive laminate\""),
    ]
    row_h = 20
    col_x = [36, 188, 344, 576]
    for r_idx, row in enumerate(bom_rows):
        ry = y - r_idx * row_h
        c.setFillColor(colors.HexColor("#1A2636") if r_idx == 0 else (colors.HexColor("#F8FAFC") if r_idx % 2 == 1 else colors.white))
        c.setStrokeColor(colors.HexColor("#CBD5E0"))
        c.setLineWidth(0.6)
        c.rect(col_x[0], ry - 5, col_x[3] - col_x[0], row_h, stroke=1, fill=1)
        c.setFillColor(colors.white if r_idx == 0 else colors.HexColor("#1A202C"))
        c.setFont("Helvetica-Bold" if r_idx == 0 else "Helvetica", 8.6)
        c.drawString(col_x[0] + 6, ry + 2, row[0])
        c.drawString(col_x[1] + 6, ry + 2, row[1])
        c.drawString(col_x[2] + 6, ry + 2, row[2])

    y -= len(bom_rows) * row_h + 22
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(36, y, "3. Recommended Zero-Support Bambu Studio Print Settings")
    y -= 16
    tips = [
        "• Zero Supports Required across ALL 39 STLs! Bookshelf prints flat on its solid back panel; keychains print flat on back cover.",
        "• Layer Height: 0.16 mm High Quality (or 0.12 mm Fine for ultra-crisp 5-groove page striations & curved spine relief text).",
        "• Wall Loops & Infill: 3 Wall Loops + 15% Gyroid Infill (gives miniature keychain loops rock-solid everyday bag strength).",
        "• 2-Piece Zero-AMS Beadable Books (#05–#09): Print colored covers upright on Plate 1 and cream page inserts (#09) on Plate 2.",
        "  Slide the cream page block into the cover and thread onto any standard metal beadable bar (Ø3.5 mm through-hole locks both!).",
    ]
    c.setFont("Helvetica", 9.4)
    c.setFillColor(colors.HexColor("#2D3748"))
    for t in tips:
        c.drawString(42, y, t)
        y -= 15

    c.setFont("Helvetica-Oblique", 8.5)
    c.setFillColor(colors.HexColor("#718096"))
    c.drawString(36, 28, "Page 1 of 2  •  MW_71 Parametric Mini Book & Arched TBR Bookshelf Suite  •  Designed by Kevin (@CosplayDad3D)")
    c.showPage()

    # Page 2 — Complete Pre-Exported STL & Parametric Mode Index
    c.setFillColor(colors.HexColor("#0F1722"))
    c.rect(0, h - 64, w, 64, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(36, h - 38, "Complete Pre-Exported STL & Dual OpenSCAD Customizer Directory")
    c.setFillColor(colors.HexColor("#14CA76"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(36, h - 54, "All files included in MW_71_All_39_Watertight_STLs.zip + 4 Bambu Lab .3MF Print Profiles")

    y = h - 88
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(36, y, "A. Mini Books, Keychains, Beadable Books & Arched TBR Shelves (cosplaydad_mini_book_studio.scad)")
    y -= 15

    book_list = [
        "01_Book_Keychain_TopBail.stl & 02_Book_Keychain_SpineBail.stl — Classic 32x20x8mm framed mini books w/ 3.2mm keyhole bails",
        "03_Plain_Mini_Book_ShelfSize.stl & 04_Plain_Mini_Books_9Pack_FullShelf.stl — Plain shelf books (9 books fill 1 shelf tier!)",
        "05–08_Modular_Cover_3.5mm_(Plain / Romance / Fantasy / Dark).stl + 09_Modular_Pages_Insert_3.5mm.stl — 2-piece zero-AMS bead books",
        "10_Book_Stack_3Pile_BeadRod_3.5mm.stl & 11_Book_Stack_2Pile_Ornament_Loop.stl — Staggered multi-book piles",
        "12_Stopper_Finial_Bead_3.5mm.stl — Fluted lantern stopper bead (Ø3.5mm rod hole)",
        "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl & 14_..._CleanArch.stl — 3-tier arched TBR bookcases (hold 27 books, 0 supports)",
        "15–17_StickerWrap_(Plain / SlimTopLoop / SlimSpineLoop)_1x0.65x0.2in.stl — Smooth 1.00\"x0.65\"x0.20\" sticker-ready books",
        "18_Classic_Book_Keychain_SlimTopLoop_32x20x8mm.stl & 20_Classic_..._CenterPageLoop_32x20x8mm.stl — Classic books w/ dainty loops",
        "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl — Dainty U-loop anchored deep inside recessed page block",
        "21–23_StickerWrap_(SlimTopLoop / Plain / CenterPageLoop)_Paged_1x0.65x0.2in.stl — Smooth covers + crisp 5-groove page striations!",
    ]
    c.setFont("Helvetica", 8.9)
    c.setFillColor(colors.HexColor("#2D3748"))
    for item in book_list:
        c.drawString(44, y, "• " + item)
        y -= 14.5

    y -= 12
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(36, y, "B. Companion Focal & Spacer Bead Studio — Ø3.5 mm Through-Hole (cosplaydad_focal_and_spacer_bead_studio.scad)")
    y -= 15
    bead_list = [
        "00_Full_22Bead_Assortment_Plate_3.5mm.stl — Complete 22-bead assortment plate ready to slice in one click",
        "01–02 Focal Cozy House (With Chimney & Cottage)  •  03–04 Focal Stars (Recessed & Open Cutout)",
        "05 Focal Smiley Coin  •  06–07 Rounded Monogram Letter Cubes (Customize any A–Z initial or reader name in OpenSCAD!)",
        "08–09 Focal Hearts (Vertical & Jaunty Tilt)  •  10 Focal Boho Rainbow  •  11 Focal Paw Print  •  12 Focal Crescent Moon",
        "13–17 Matching Spacer Beads: Smooth Round, Vertical Fluted, Spiral Swirl, Daisy Gear & Smooth Rondelle (Ø3.5 mm)",
    ]
    c.setFont("Helvetica", 8.9)
    c.setFillColor(colors.HexColor("#2D3748"))
    for item in bead_list:
        c.drawString(44, y, "• " + item)
        y -= 14.5

    y -= 14
    c.setFillColor(colors.HexColor("#101824"))
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(36, y, "C. Included Bambu Lab P2S / P1S / X1C / A1 .3MF Print Profiles")
    y -= 15
    bmf_list = [
        "1. MW_71_Complete_39_Model_Suite_P2S.3mf — All 39 unique models arranged collision-free on one 256x256mm Textured PEI plate.",
        "2. MW_71_StickerWrap_SlimTopLoop_Paged_12Pack_P2S.3mf — 6 SlimTopLoop Paged Keychains (#21) + 6 Plain Paged Sticker Books (#22).",
        "3. MW_71_StickerWrap_CenterPageLoop_12Pack_P2S.3mf — 6 Center-of-Pages U-Loop Keychains (#19) + 6 Smooth Sticker Books (#15).",
        "4. MW_71_StickerWrap_Books_12Pack_P2S.3mf — 12-pack smooth-page SlimTopLoop & SlimSpineLoop sticker-wrap mini books.",
    ]
    c.setFont("Helvetica", 8.9)
    c.setFillColor(colors.HexColor("#2D3748"))
    for item in bmf_list:
        c.drawString(44, y, "• " + item)
        y -= 14.5

    c.setFont("Helvetica-Oblique", 8.5)
    c.setFillColor(colors.HexColor("#718096"))
    c.drawString(36, 28, "Page 2 of 2  •  Share a photo of your mini TBR shelf & book keychains in the MakerWorld Makes! — @CosplayDad3D")
    c.save()


def write_makerworld_docx(out_path: Path) -> None:
    titles = [
        "Mini Book Keychain, Bead Book & TBR Shelf (.SCAD)",
        "Parametric Mini Book Keychain & Arched TBR Shelf",
        "Mini Book Keychain, Sticker Book & TBR Bookshelf",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars: {t}"

    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_71 — MakerWorld Copy-Paste Upload Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Everything you need is right inside this single MakerWorld_Ready/ folder — "
        "you do NOT need to hunt in any other folder! Open MakerWorld -> Upload -> Parametric / Original Model and follow top-to-bottom:"
    ).bold = True

    doc.add_heading("Section 1 — Top Upload, Parametric .SCAD & Raw Files", level=2)
    b1 = [
        ("Model Type Radio:", " Original"),
        (
            "Drag Into Raw Model Files:",
            " cosplaydad_mini_book_studio.scad  (Primary Customizer),  cosplaydad_focal_and_spacer_bead_studio.scad  (Companion 22-Bead Customizer),  and  MW_71_All_39_Watertight_STLs.zip  (or individual STLs from 05_Final_STL_Under500k/)",
        ),
        (
            "CRITICAL 'Open Source' Checkbox Tip (for .SCAD):",
            " UNCHECK 'Open Source'! Unchecking Open Source STILL turns on MakerWorld's green 'Customize' button for every visitor (earning you Customizer downloads & points) while preventing scraper bots from downloading your raw .scad code!",
        ),
        (
            "Documentation Upload Slot (Assembly / User Guide):",
            " Upload  12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf  (right inside this folder! Gives crafters the exact 1.38\" x 0.98\" sticker dimensions & bead bar BOM).",
        ),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image & PDF Upload Map (All In This Folder)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg"),
        ("App cover 3:4 (Bambu Handy)", "02_Cover_App_3x4_1800x2400.jpg"),
        (
            "* Real life photos (Select ALL 4 — zero text/lines!)",
            "03_RealLife_1_Twin_Arched_TBR_Bookshelves_4x3.jpg\n"
            "04_RealLife_2_Mini_Book_Stack_And_Shelf_Books_4x3.jpg\n"
            "05_RealLife_3_StickerWrap_Mini_Book_Keychains_4x3.jpg\n"
            "05b_RealLife_4_Bow_Arched_TBR_Shelf_Closeup_4x3.jpg",
        ),
        (
            "Model Pictures (Public Carousel — Select ALL of these!)",
            "06_Gallery_1_Feature_Callouts_4x3.jpg\n"
            "07_Gallery_2_RealPrint_4Way_Suite_Showcase_4x3.jpg\n"
            "08_Gallery_3_Complete_39STL_And_22Bead_Suite_4x3.jpg\n"
            "09_Gallery_4_StickerWrap_CutGuide_And_Keychains_4x3.jpg\n"
            "10_Gallery_5_Bambu_256x256_BuildPlate_Layout_4x3.jpg\n"
            "11_Gallery_6_360_Turntable_Spin.gif\n"
            "03_RealLife_1_Twin_Arched_TBR_Bookshelves_4x3.jpg\n"
            "05_RealLife_3_StickerWrap_Mini_Book_Keychains_4x3.jpg",
        ),
        ("Documentation (PDF Guide Slot)", "12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf"),
    ]
    tbl_map = doc.add_table(rows=1, cols=2)
    tbl_map.style = "Table Grid"
    tbl_map.rows[0].cells[0].text = "MakerWorld Upload Slot"
    tbl_map.rows[0].cells[1].text = "Exact File(s) in MakerWorld_Ready/"
    for c in tbl_map.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for slot, fn in map_rows:
        row = tbl_map.add_row().cells
        row[0].text = slot
        row[1].text = fn

    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags & License", level=2)
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (Pick 1 — all verified <= 50 chars):").bold = True
    for idx, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if idx == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    meta_items = [
        ("* Category:", " Household > Home Decor  (or Hobby & DIY > Other / Fashion > Keychains)"),
        (
            "Tags (Copy-paste comma-separated — 100% IP-safe):",
            " mini book, book keychain, miniature book, tbr, tbr shelf, mini bookshelf, bookish, booktok, reader gift, book lover, beadable keychain, focal bead, sticker book, bookmark, book club, keychain, charm, library, parametric, customizable, openscad, no supports",
        ),
        (
            "* License (Standard Digital File License — all 4 radios):",
            " No  /  No  /  No  /  No (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio & Web Customizer users can customize and slice!)",
        ),
        (
            "* Visibility:",
            " Public  (Tip: Toggle ON 'Join Exclusive Model Program' if publishing exclusively on MakerWorld for +10-25% bonus points!)",
        ),
    ]
    for k, v in meta_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Build Your Own Mini TBR Library, Sticker-Wrap Book Keychains & Beadable Bookmarks — Zero Supports!", level=2)
    doc.add_paragraph(
        "PDF STICKER CUT GUIDE + 2 PARAMETRIC .SCAD CUSTOMIZERS + 39 READY STLS + 4 BAMBU .3MF PROFILES INCLUDED! "
        "Whether you are printing miniature TBR bookshelves filled with your 2026 reading list, wrapping 1.0-inch mini book keychains "
        "with printable vinyl cover stickers, or threading multi-color beadable books onto metal bookmark/keychain bars with zero AMS purge waste, "
        "this complete parametric studio has every piece ready to print flat on your build plate with zero supports."
    )

    doc.add_heading("What's Included in the Suite", level=3)
    bullets_desc = [
        (
            "Arched Mini TBR Bookshelves (1–4 Tiers, Zero Supports): ",
            "Prints flat on its watertight back panel with your choice of an integrated Sculpted Ribbon Bow, a Clean Arch, or a Ø3.6 mm top charm socket. Our pre-exported 3-tier shelf holds 27 mini books!",
        ),
        (
            "Smooth 1.00\" x 0.65\" x 0.20\" Sticker-Wrap Books & Keychains (#15–#23): ",
            "Engineered specifically for printable vinyl book-cover stickers (zero spine bumps so dust-jacket stickers wrap bubble-free!). Choose Plain Shelf Books, Dainty SlimTopLoop, SlimSpineLoop, or Center-of-Pages U-Loop — with smooth or crisp 5-groove stacked page edges!",
        ),
        (
            "Zero-AMS-Waste 2-Piece Ø3.5 mm Beadable Books (#05–#09): ",
            "Print colored outer hardcover shells upright on Plate 1 (Plain, Romance, Fantasy, Dark, or any custom spine title in the Customizer!) and cream slip-fit page inserts on Plate 2. Sliding them onto a standard metal beadable keychain/bookmark bar locks both parts together mechanically!",
        ),
        (
            "Companion 22-Piece Focal & Spacer Bead Studio (.SCAD + STLs): ",
            "Includes Cozy Cottages, Stars, Smiley Coin, Customizable Monogram Letter Cubes, Hearts, Boho Rainbow, Paw Print, Crescent Moon, and 5 matching fluted/swirl/rondelle spacer beads (all Ø3.5 mm rod holes).",
        ),
        (
            "Downloadable PDF Sticker Cut Template & Hardware Guide: ",
            "Grab 12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf in the Documentation section below for exact Canva/Cricut sticker dimensions and craft hardware specs.",
        ),
    ]
    for bk, bv in bullets_desc:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Printable Sticker / Dust-Jacket Cut Dimensions (For 1.00\" x 0.65\" x 0.20\" Mini Books)", level=3)
    st_rows = [
        ("Full Sticker Cut Size (W x H)", "1.38 in x 0.98 in  (35.0 mm x 25.0 mm) — leaves clean 0.45 mm fore-edge margin"),
        ("Zone Breakdown (Left -> Right)", "0.53\" Back Cover (13.5 mm)  +  0.31\" Rounded Spine (8.0 mm)  +  0.53\" Front Cover (13.5 mm)"),
        ("Exact Printed Book Dimensions", "1.00 in H x 0.65 in W x 0.20 in Thick  (25.40 x 16.51 x 5.08 mm)"),
    ]
    tbl_st = doc.add_table(rows=1, cols=2)
    tbl_st.style = "Table Grid"
    tbl_st.rows[0].cells[0].text = "Sticker Template Spec"
    tbl_st.rows[0].cells[1].text = "Exact Measurement"
    for c in tbl_st.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in st_rows:
        rc = tbl_st.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    spec_rows = [
        ("Printer / Build Plate", "Bambu Lab P1S / P2S / X1C / H2S / A1 / A1 Mini (Textured PEI or Smooth PEI Plate)"),
        ("Layer Height", "0.16 mm High Quality (or 0.12 mm Fine for razor-sharp 5-groove page striations)"),
        ("Wall Loops & Infill", "3 Wall Loops  •  15% Gyroid Infill (rock-solid keychain loops)"),
        ("Supports", "NONE — 100% Zero Supports across every book, bead, and arched bookshelf!"),
        ("Recommended Filaments", "Matte Ivory / Latte / Bone White PLA, Pastel Matte PLA, or Wood-Filled PLA for shelves"),
    ]
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting"
    tbl_s.rows[0].cells[1].text = "Recommendation"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in spec_rows:
        rc = tbl_s.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nDrop a photo of your mini TBR shelf or custom book keychains in the Makes & Comments — I'd love to see your 2026 miniature library! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run("Boost Title (<=60 chars): ").bold = True
    p_bt.add_run("Building Your Mini TBR Shelf or Book Club Gifts? Boost!")
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If this mini book & TBR bookshelf generator helped you craft custom book keychains, reading trackers, or book-club gifts, "
        "a Boost fuels our next batch of customizable @CosplayDad3D OpenSCAD tools. Share a photo of your mini library in the Makes!"
    )

    doc.add_heading("Section 5 — Step 3: Add Print Profile(s) (.3MF — All 4 In This Folder!)", level=2)
    step3 = [
        ("Primary .3MF File:", " MW_71_Complete_39_Model_Suite_P2S.3mf  (All 39 models arranged on 256x256mm Textured PEI, 0 supports)"),
        ("Primary Profile Name (<=50 chars):", " Complete 39-Model Suite - 0.16mm Zero Supports"),
        ("Profile Cover Photo:", " 05b_RealLife_4_Bow_Arched_TBR_Shelf_Closeup_4x3.jpg  (or 03_RealLife_1_Twin_Arched_TBR_Bookshelves_4x3.jpg)"),
        (
            "Profile Description:",
            " Complete zero-support sampler plate (0.16mm layers, 3 walls, 15% Gyroid) on Textured PEI. Delete or clone any individual books/beads/shelves you want, or grab the 12-pack Sticker-Wrap .3MFs!",
        ),
        (
            "Optional Extra Profiles (1-Click Batch Plates):",
            " You can also upload MW_71_StickerWrap_SlimTopLoop_Paged_12Pack_P2S.3mf ('12-Pack Paged Sticker-Wrap Books & Keychains') and MW_71_StickerWrap_CenterPageLoop_12Pack_P2S.3mf ('12-Pack Center-Page U-Loop Sticker Keychains') as additional print profiles!",
        ),
    ]
    for k, v in step3:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def write_instagram_docx(out_path: Path) -> None:
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_71 — Instagram 4:5 Carousel, BookTok & Ad Copy Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical files (5 crisp 1440x1800 JPGs + 1 smooth 1080x1350 360° spin MP4) "
        "are right inside this Instagram_Ready/ folder in exact swipe order:"
    ).bold = True

    slides = [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Real-print Twin Arched TBR Bookshelves hook)",
        "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4  (Slide 2 — Smooth 18s EmberStage 360° spin video)",
        "03_IG_Bow_Arched_TBR_Shelf_Closeup_4x5_1440x1800.jpg  (Slide 3 — Razor-sharp Bow TBR Shelf packed with ~20 tiny books)",
        "04_IG_Keychains_And_Mini_Book_Stacks_4x5_1440x1800.jpg  (Slide 4 — Real-print 1.0\" Sticker-Wrap Keychains + 5-Book Stack)",
        "05_IG_39STL_Suite_And_Bambu_BuildPlate_4x5_1440x1800.jpg  (Slide 5 — 39 STLs + 22 Ø3.5mm Beads + Zero-Support Bambu Plate)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA End-Card)",
    ]
    for s in slides:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Calling all BookTok readers, Cricut sticker makers & Bambu Lab addicts — build your own miniature TBR bookshelf and custom mini book keychains with ZERO supports! 📚✨🖨️\n\n"
        "Swipe through to see the real prints + 360° spin! I designed two parametric OpenSCAD generators (plus 39 pre-exported STLs & 4 Bambu .3MF plates) covering everything:\n"
        "🎀 Arched 1–4 Tier Mini TBR Bookshelves (Clean Arch or Sculpted Bow — prints flat on its back with 0 supports!)\n"
        "🏷️ Smooth 1.00\" x 0.65\" x 0.20\" Sticker-Wrap Mini Books & Keychains (includes a PDF cut template for 1.38\" x 0.98\" vinyl book-cover stickers!)\n"
        "📿 Zero-AMS-Waste 2-Piece Ø3.5mm Beadable Books + 22 Focal & Spacer Beads for metal keychain/bookmark bars!\n\n"
        "🆓 Free Customizer + STLs + .3MFs + PDF Sticker Guide are live on MakerWorld (tap the link in bio @cosplaydad3d or comment TBR and I'll send it over!).\n\n"
        "How many books are sitting on your 2026 TBR pile right now? Drop your number below! 👇📖\n\n"
        "#3dprinting #bambulab #makerworld #booktok #minibooks #tbrshelf #bookkeychain #bookishcrafts #cricutcrafts #beadablekeychains #openscad #3dprintedgifts #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Organic Story / ManyChat DM & Desktop Meta Ads Manager Settings", level=2)
    tips = [
        ("ManyChat / Comment Keyword:", " TBR  (Auto-DM the live MakerWorld link + remind mobile users: 'Tap Collect / Save on MakerWorld so it is waiting in Bambu Studio on your PC!')."),
        ("Story Link Sticker:", " Share Slide 2 (360° Spin Video) or Slide 3 (Bow TBR Shelf) to Stories with link sticker label: 'FREE MINI BOOK & TBR SHELF .SCAD 📚'."),
        (
            "Desktop Meta Ads Manager ($5/day — Avoid 30% iOS Boost Fee!):",
            " Narrowed Interest Stack: (3D Printing OR Bambu Lab) AND (Reading / BookTok / Cricut / DIY Crafts), Ages 21–58, US/CA/UK/AU/EU.",
        ),
    ]
    for k, v in tips:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(out_path)


def main() -> None:
    print("[1/4] Ingesting & polishing all 4 MW_71 EmberStage studio shoots...")
    ingested = ingest_all_4_mw71_shoots()
    src_root = ingested["src_root"]

    twin_raw = src_root / "20261207_214500_MW71_shot02_0deg_tile17_ice_rim_warm_key_master_2400x1800.jpg"
    bow_cat_raw = src_root / "20261207_213406_MW71_shot02_0deg_tile01_catalog_white_master_2400x1800.jpg"
    bow_ice_raw = src_root / "20261207_213406_MW71_shot07_270deg_tile17_ice_rim_warm_key_master_2400x1800.jpg"

    rl_twin = RP_DIR / "01_EmberStage_HERO_TwinShelves_0deg_IceRimWarmKey_4x3_2400x1800.jpg"
    rl_bow_cat = RP_DIR / "03_EmberStage_BowShelf_0deg_CatalogWhite_4x3_2400x1800.jpg"
    rl_bow_ice = RP_DIR / "04_EmberStage_BowShelf_270deg_IceRimWarmKey_4x3_2400x1800.jpg"
    rl_stack = RP_DIR / "05_EmberStage_5BookStack_0deg_CatalogWhite_4x3_2400x1800.jpg"
    rl_keys = RP_DIR / "07_EmberStage_StickerWrapKeychains_80deg_SculptedObsidian_4x3_2400x1800.jpg"
    mw_spin_mp4 = RP_DIR / "09_EmberStage_5BookStack_360_Spin_4x3.mp4"
    ig_spin_src = src_root / "20261207_213957_MW71_video_mw71_parametric_mini_book_keychain_and_360_spin_4x5_IG.mp4"

    # -------------------------------------------------------------------------
    # [2/4] Build Flat `MakerWorld_Ready/`
    # -------------------------------------------------------------------------
    print("[2/4] Building flat MakerWorld_Ready/ package...")
    if MW_READY.exists():
        shutil.rmtree(MW_READY)
    MW_READY.mkdir(parents=True, exist_ok=True)

    # Copy both .SCAD Customizers + all 4 Bambu .3MF profiles + zipped 39 STLs
    for scad_name in ("cosplaydad_mini_book_studio.scad", "cosplaydad_focal_and_spacer_bead_studio.scad"):
        sp = MW71_DIR / scad_name
        if sp.exists():
            shutil.copy2(sp, MW_READY / scad_name)
    for bmf in sorted(BMF_DIR.glob("*.3mf")):
        shutil.copy2(bmf, MW_READY / bmf.name)
    stl_count = build_stl_zip(MW_READY / "MW_71_All_39_Watertight_STLs.zip")
    print(f"      Zipped {stl_count} pre-exported watertight STLs -> MW_71_All_39_Watertight_STLs.zip")

    # 01_Cover_Web_4x3_2400x1800.jpg (Tack-sharp `sh: 233.9` Real-Print Bow-Topped Arched TBR Bookshelf in Warm-Key + Ice-Blue Rim!)
    with Image.open(bow_ice_raw) as raw:
        bow_ice_clean = ei.despeckle_dark_velvet(ImageOps.exif_transpose(raw).convert("RGB"))
    bow_padded = pad_dark_velvet(bow_ice_clean, top_frac=0.18, bot_frac=0.05)
    cov_4x3_base = fit_crop(bow_padded, 2400, 1800, focus_xy=(0.460, 0.48), zoom=1.10)
    cov_4x3_base = ImageEnhance.Contrast(cov_4x3_base).enhance(1.06)
    cov_4x3_base = ImageEnhance.Brightness(cov_4x3_base).enhance(1.04)
    cov_4x3_base = cov_4x3_base.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text="CUSTOMIZABLE .SCAD  •  39 STLS  •  ZERO SUPPORTS",
        title_text="MINI BOOK & TBR SHELF SUITE",
        sub_text="KEYCHAINS • STICKER BOOKS • Ø3.5MM BEADS • ARCHED SHELVES",
        bottom_pills=["1.0\" STICKER-WRAP READY", "4 BAMBU .3MF PROFILES", "PDF CUT GUIDE INCLUDED"],
    )
    cov_4x3.save(MW_READY / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    # 02_Cover_App_3x4_1800x2400.jpg (Real-print Vertical Bow-Topped Arched TBR Bookshelf — fills vertical mobile frame!)
    cov_3x4_base = fit_crop(bow_padded, 1800, 2400, focus_xy=(0.460, 0.48), zoom=1.24)
    cov_3x4_base = ImageEnhance.Contrast(cov_3x4_base).enhance(1.06)
    cov_3x4_base = ImageEnhance.Brightness(cov_3x4_base).enhance(1.04)
    cov_3x4_base = cov_3x4_base.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_text="MINI BOOK & TBR SUITE",
        sub_text="KEYCHAINS • BEAD BOOKS • ARCHED SHELF",
        bottom_pills=["39 STLS + 4 .3MFS", "PDF STICKER GUIDE"],
    )
    cov_3x4.save(MW_READY / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 03-05b Clean Un-Annotated Real-Life Photos (ZERO TEXT / ZERO LINES!)
    shutil.copy2(rl_twin, MW_READY / "03_RealLife_1_Twin_Arched_TBR_Bookshelves_4x3.jpg")
    shutil.copy2(rl_stack, MW_READY / "04_RealLife_2_Mini_Book_Stack_And_Shelf_Books_4x3.jpg")
    shutil.copy2(rl_keys, MW_READY / "05_RealLife_3_StickerWrap_Mini_Book_Keychains_4x3.jpg")
    shutil.copy2(rl_bow_cat, MW_READY / "05b_RealLife_4_Bow_Arched_TBR_Shelf_Closeup_4x3.jpg")

    # 06-10 Annotated Story & Engineering Slides (2400x1800 4:3)
    build_callout_slide(bow_cat_raw).save(MW_READY / "06_Gallery_1_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)
    build_realprint_4way_bento(rl_twin, rl_bow_ice, rl_stack, rl_keys).save(
        MW_READY / "07_Gallery_2_RealPrint_4Way_Suite_Showcase_4x3.jpg", "JPEG", quality=95, optimize=True
    )
    build_39stl_and_beads_slide(
        CAD_DIR / "MW71_All_36_STLs_Studio_Showcase.jpg",
        CAD_DIR / "MW71_Focal_And_Spacer_Beads_Preview_Sheet.jpg",
    ).save(MW_READY / "08_Gallery_3_Complete_39STL_And_22Bead_Suite_4x3.jpg", "JPEG", quality=95, optimize=True)
    build_stickerwrap_cutguide_slide(
        CAD_DIR / "MW71_StickerWrap_SlimTopLoop_Paged_Macro_Render.jpg",
        CAD_DIR / "MW71_StickerWrap_CenterPageLoop_Closeup_Render.jpg",
    ).save(MW_READY / "09_Gallery_4_StickerWrap_CutGuide_And_Keychains_4x3.jpg", "JPEG", quality=95, optimize=True)
    build_bambu_plate_slide(CAD_DIR / "MW71_Bambu_P2S_BuildPlate_All_36_STLs.jpg").save(
        MW_READY / "10_Gallery_5_Bambu_256x256_BuildPlate_Layout_4x3.jpg", "JPEG", quality=95, optimize=True
    )

    if mw_spin_mp4.exists():
        encode_spin_gif(mw_spin_mp4, MW_READY / "11_Gallery_6_360_Turntable_Spin.gif")
        shutil.copy2(mw_spin_mp4, MW_READY / "11b_360_Turntable_Spin_4x3.mp4")

    build_reference_pdf(MW_READY / "12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf")
    write_makerworld_docx(MW_READY / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # -------------------------------------------------------------------------
    # [3/4] Build Flat `Instagram_Ready/` (Native 1440x1800 4:5 + 1080x1350 MP4)
    # -------------------------------------------------------------------------
    print("[3/4] Building flat Instagram_Ready/ 4:5 package...")
    if IG_READY.exists():
        shutil.rmtree(IG_READY)
    IG_READY.mkdir(parents=True, exist_ok=True)

    build_ig_hero_4x5(bow_ice_raw).save(IG_READY / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    if ig_spin_src.exists():
        shutil.copy2(ig_spin_src, IG_READY / "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4")

    # Slide 3: Clean ultra-sharp (`sh: 294.6`) vertical 4:5 Bow-Topped Arched TBR Bookshelf
    with Image.open(bow_cat_raw) as raw:
        bow_cat_clean = ei.despeckle_dark_velvet(ImageOps.exif_transpose(raw).convert("RGB"))
    ig3 = fit_crop(bow_cat_clean, 1440, 1800, focus_xy=(0.459, 0.46), zoom=1.18)
    ig3 = ImageEnhance.Contrast(ig3).enhance(1.05).filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    ig3.save(IG_READY / "03_IG_Bow_Arched_TBR_Shelf_Closeup_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    # Slide 4: Real-Print Sticker-Wrap Keychains + 5-Book Stack (Native 4:5 Two-Panel)
    build_ig_two_panel_4x5(
        top_img_path=rl_keys,
        bot_img_path=rl_stack,
        top_fxy=(0.52, 0.50),
        bot_fxy=(0.50, 0.50),
        badge="REAL BAMBU PRINTS  •  1.0\" STICKER READY",
        title="KEYCHAINS & BOOK STACKS",
        sub="FITS 1.38\" x 0.98\" VINYL BOOK COVER STICKERS",
        top_label="SMOOTH STICKER-WRAP MINI BOOK KEYCHAINS",
        bot_label="STACKED & STANDING TBR SHELF MINI BOOKS",
        pills=["0.16MM ZERO SUPPORTS", "PDF CUT TEMPLATE INCLUDED"],
    ).save(IG_READY / "04_IG_Keychains_And_Mini_Book_Stacks_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    # Slide 5: 39-STL Multi-Color Suite + Zero-Support Bambu 256x256 Build Plate (Native 4:5 Two-Panel)
    build_ig_two_panel_4x5(
        top_img_path=CAD_DIR / "MW71_All_36_STLs_Studio_Showcase.jpg",
        bot_img_path=CAD_DIR / "MW71_Bambu_P2S_BuildPlate_All_36_STLs.jpg",
        top_fxy=(0.50, 0.50),
        bot_fxy=(0.50, 0.50),
        badge="2 .SCAD CUSTOMIZERS  •  Ø3.5MM BEAD STUDIO",
        title="39 STLS + 4 BAMBU .3MFS",
        sub="BOOKS • SHELVES • 2-PC BEAD COVERS • 22 BEADS",
        top_label="CUSTOMIZE SPINE TITLES, TIERS & INITIALS",
        bot_label="100% FLAT ZERO-SUPPORT 256x256MM PLATES",
        pills=["ZERO AMS PURGE WASTE", "P1S / P2S / X1C / A1"],
    ).save(IG_READY / "05_IG_39STL_Suite_And_Bambu_BuildPlate_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    # Slide 6: Branded MakerWorld CTA End-Card
    build_ig_cta_slide(rl_bow_ice).save(IG_READY / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(IG_READY / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print("[4/4] MW_71 MakerWorld_Ready/ and Instagram_Ready/ complete!")


if __name__ == "__main__":
    main()
