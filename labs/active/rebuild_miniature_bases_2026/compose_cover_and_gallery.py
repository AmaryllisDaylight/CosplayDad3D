#!/usr/bin/env python3
"""
Step 4: Compose the rebuilt utility-style MakerWorld Cover (4:3 + 3:4),
120px/180px/240px Thumbnail Proof, 4 staged un-annotated Real Camera Photos,
and Gallery Slides 5–8 (Round Size Lineup, Oval/Square/Hex Lineup, Customizer
in 3 Steps, and Specialty Features Trio) into `MakerWorld_Ready/`.

Uses exact alpha-channel connected-component detection on the Blender RGBA
renders so EVERY single base mm label is placed dead-center beneath its base!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
from scipy import ndimage

from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
BASES_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite" / "01_Universal_Miniature_Bases"
RENDER_DIR = BASES_DIR / "renders_rebuild_2026"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"
OLD_COVER = BASES_DIR / "MakerWorld_Polish_Ready" / "01_Web_4x3_2400x1800" / "01_Cover_Hero_Text_V1_DarkStudio.jpg"

BG_LIGHT = (245, 247, 250)
INK_DARK = (15, 19, 26)
SLATE_SUB = (58, 68, 84)
EMERALD = (16, 178, 102)
EMERALD_BRIGHT = (34, 224, 134)
CARD_BORDER = (210, 217, 228)


def load_font(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    fp = Path(r"C:\Windows\Fonts\bahnschrift.ttf")
    if fp.exists():
        f = ImageFont.truetype(str(fp), size=size)
        try:
            f.set_variation_by_axes([weight, width])
        except Exception:
            pass
        return f
    return ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", size=size)


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, y: float, text: str, font, fill) -> tuple[int, int, int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    tx = int(round(cx - tw / 2 - bb[0]))
    ty = int(round(y - bb[1]))
    draw.text((tx, ty), text, font=font, fill=fill)
    return (tx + bb[0], ty + bb[1], tx + bb[2], ty + bb[3])


def crop_rgba_content(rgba_im: Image.Image, alpha_thresh: int = 16) -> Image.Image:
    arr = np.asarray(rgba_im)
    # Include soft contact shadow slightly (alpha > alpha_thresh)
    mask = arr[:, :, 3] > alpha_thresh
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return rgba_im
    pad = 8
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(rgba_im.width, int(xs.max()) + pad)
    y1 = min(rgba_im.height, int(ys.max()) + pad)
    return rgba_im.crop((x0, y0, x1, y1))


def find_solid_components(rgba_im: Image.Image, min_pixels: int = 1200) -> list[dict]:
    """Detect each distinct black base in a lineup render using high-opacity solid pixels (excludes soft floor shadow)."""
    arr = np.asarray(rgba_im)
    solid = arr[:, :, 3] > 220
    # Slight binary opening to separate any close shadows
    solid = ndimage.binary_opening(solid, iterations=1)
    labeled, n = ndimage.label(solid)
    comps = []
    for idx in range(1, n + 1):
        ys, xs = np.where(labeled == idx)
        if len(xs) < min_pixels:
            continue
        comps.append({
            "x0": int(xs.min()),
            "x1": int(xs.max()),
            "y0": int(ys.min()),
            "y1": int(ys.max()),
            "cx": float(0.5 * (xs.min() + xs.max())),
            "cy": float(0.5 * (ys.min() + ys.max())),
            "area": int(len(xs)),
        })
    return comps


def add_cad_preview_badge(draw: ImageDraw.ImageDraw, W: int, H: int) -> None:
    f = load_font(28, weight=700, width=90)
    txt = "3D CAD PREVIEW"
    bb = draw.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 18, 10
    x1 = W - 44
    y0 = 36
    x0 = x1 - tw - 2 * px
    y1 = y0 + th + 2 * py
    draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(26, 33, 46), outline=(140, 156, 178), width=2)
    draw.text((x0 + px - bb[0], y0 + py - bb[1]), txt, font=f, fill=(238, 244, 250))


def build_web_cover_4x3(out_path: Path) -> None:
    """
    Utility-style 4:3 Cover (2400x1800):
    - Clean bright light background (#F5F7FA)
    - Huge readable text: "MINIATURE BASES" + "ALL SIZES 15-170mm" + smaller "magnet + penny slots - custom size generator"
    - Rich pile of DEEP MATTE-BLACK bases filling visual center cleanly (zero clipping!)
    - Clean Two-Goblins-style size list strip at bottom (inside 5.2% safe margins)
    """
    W, H = 2400, 1800
    canvas = Image.new("RGBA", (W, H), (*BG_LIGHT, 255))
    draw = ImageDraw.Draw(canvas)

    # Subtle radial studio floor glow (pure white center, soft #ECEFF5 edges)
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - W * 0.5) / (W * 0.65)) ** 2 + ((yy - H * 0.58) / (H * 0.55)) ** 2)
    t = np.clip(dist, 0.0, 1.0)
    bg_arr = np.zeros((H, W, 4), dtype=np.uint8)
    bg_arr[:, :, 0] = (252 - 14 * t).astype(np.uint8)
    bg_arr[:, :, 1] = (253 - 12 * t).astype(np.uint8)
    bg_arr[:, :, 2] = (255 - 10 * t).astype(np.uint8)
    bg_arr[:, :, 3] = 255
    canvas = Image.fromarray(bg_arr, mode="RGBA")

    # 1. Place cropped matte-black base pile LARGE & MUSCULAR in the center band (zero wasted vertical gap!)
    raw_pile = Image.open(RENDER_DIR / "raw_cover_pile_4x3_rgba.png").convert("RGBA")
    pile_crop = crop_rgba_content(raw_pile, alpha_thresh=14)
    # Fit unclipped into bold 2240 x 960 zone filling width & visual weight at 120px thumbnail!
    scale = min(2240.0 / pile_crop.width, 960.0 / pile_crop.height)
    pw, ph = int(round(pile_crop.width * scale)), int(round(pile_crop.height * scale))
    pile_res = pile_crop.resize((pw, ph), Image.Resampling.LANCZOS)
    px = (W - pw) // 2
    py = 545 + (905 - ph) // 2
    canvas.alpha_composite(pile_res, (px, py))

    draw = ImageDraw.Draw(canvas)

    # 2. MASSIVE UTILITY HEADER (readable even at 120px thumbnail width!)
    # Safe top margin >= 94px (5.2% of 1800)
    f_h1 = load_font(236, weight=700, width=82)
    draw_centered_text(draw, W / 2, 74, "MINIATURE BASES", f_h1, INK_DARK)

    # High-contrast dark charcoal pill bar for "ALL SIZES 15-170mm" (massive thumbnail legibility!)
    f_h2 = load_font(124, weight=700, width=86)
    t_left = "ALL SIZES "
    t_right = "15-170mm"
    bb_l = draw.textbbox((0, 0), t_left, font=f_h2)
    bb_r = draw.textbbox((0, 0), t_right, font=f_h2)
    tw_l = bb_l[2] - bb_l[0]
    tw_r = bb_r[2] - bb_r[0]
    tot_w = tw_l + tw_r
    bar_pad_x = 58
    bar_h = 148
    bar_y0 = 304
    bar_x0 = int(W / 2 - tot_w / 2 - bar_pad_x)
    bar_x1 = int(W / 2 + tot_w / 2 + bar_pad_x)
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y0 + bar_h], radius=22, fill=INK_DARK)
    # Draw white "ALL SIZES " + bright emerald "15-170mm"
    tx_start = int(W / 2 - tot_w / 2)
    ty_h2 = bar_y0 + (bar_h - (bb_l[3] - bb_l[1])) // 2 - bb_l[1] - 2
    draw.text((tx_start - bb_l[0], ty_h2), t_left, font=f_h2, fill=(255, 255, 255))
    draw.text((tx_start + tw_l - bb_r[0], ty_h2), t_right, font=f_h2, fill=EMERALD_BRIGHT)

    # Subline: "MAGNET + PENNY SLOTS  -  CUSTOM SIZE GENERATOR"
    f_sub = load_font(56, weight=700, width=90)
    draw_centered_text(draw, W / 2, 472, "MAGNET + PENNY SLOTS  •  CUSTOM SIZE GENERATOR", f_sub, (38, 46, 60))

    # 3. TWO-GOBLINS-STYLE SIZE LIST PANEL AT BOTTOM (inside 5.2% safe margin: y=1456..1716, x=126..2274)
    box_x0, box_y0, box_x1, box_y1 = 126, 1456, W - 126, H - 84
    draw.rounded_rectangle([box_x0, box_y0, box_x1, box_y1], radius=22, fill=(255, 255, 255, 250), outline=(22, 28, 38), width=5)

    f_lbl = load_font(42, weight=700, width=84)
    f_vals = load_font(44, weight=700, width=84)

    rows_txt = [
        ("ROUND",  "25 • 28.5 • 32 • 40 • 50 • 60 • 65 • 80 • 90 • 100 • 130 • 160 mm"),
        ("OVAL",   "60×35 • 75×42 • 90×52 • 105×70 • 120×92 • 170×105 mm  |  5×2mm MAGNETS"),
        ("SQ/HEX", "SQUARE: 20 • 25 • 30 • 40 • 50 mm  |  HEX: 32 mm  |  256mm + A1 MINI"),
    ]
    ry = box_y0 + 22
    for tag, vals in rows_txt:
        px0, py0, px1, py1 = box_x0 + 26, ry, box_x0 + 194, ry + 60
        pill_col = INK_DARK if tag != "OVAL" else (14, 132, 78)
        draw.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=pill_col)
        draw_centered_text(draw, 0.5 * (px0 + px1), py0 + 9, tag, f_lbl, (255, 255, 255))
        draw.text((px1 + 26, py0 + 7), vals, font=f_vals, fill=INK_DARK)
        ry += 74

    canvas.convert("RGB").save(out_path, quality=95)
    print(f"[Cover 4:3] Saved {out_path.name}")


def build_app_cover_3x4(out_path: Path) -> None:
    """Native vertical 3:4 App Cover (1800x2400) for Bambu Handy mobile feed."""
    W, H = 1800, 2400
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - W * 0.5) / (W * 0.70)) ** 2 + ((yy - H * 0.54) / (H * 0.55)) ** 2)
    t = np.clip(dist, 0.0, 1.0)
    bg_arr = np.zeros((H, W, 4), dtype=np.uint8)
    bg_arr[:, :, 0] = (252 - 14 * t).astype(np.uint8)
    bg_arr[:, :, 1] = (253 - 12 * t).astype(np.uint8)
    bg_arr[:, :, 2] = (255 - 10 * t).astype(np.uint8)
    bg_arr[:, :, 3] = 255
    canvas = Image.fromarray(bg_arr, mode="RGBA")

    # Place matte-black pile bold and unclipped in center vertical band
    raw_pile = Image.open(RENDER_DIR / "raw_cover_pile_3x4_rgba.png").convert("RGBA")
    pile_crop = crop_rgba_content(raw_pile, alpha_thresh=14)
    scale = min(1710.0 / pile_crop.width, 1080.0 / pile_crop.height)
    pw, ph = int(round(pile_crop.width * scale)), int(round(pile_crop.height * scale))
    pile_res = pile_crop.resize((pw, ph), Image.Resampling.LANCZOS)
    px = (W - pw) // 2
    py = 735 + (1010 - ph) // 2
    canvas.alpha_composite(pile_res, (px, py))

    draw = ImageDraw.Draw(canvas)

    # Stacked giant headline for vertical 3:4 mobile cards!
    f_h1 = load_font(215, weight=700, width=80)
    draw_centered_text(draw, W / 2, 118, "MINIATURE", f_h1, INK_DARK)
    draw_centered_text(draw, W / 2, 310, "BASES", f_h1, INK_DARK)

    # Giant high-contrast "ALL SIZES 15-170mm" pill bar
    f_h2 = load_font(112, weight=700, width=82)
    t_l, t_r = "ALL SIZES ", "15-170mm"
    bb_l = draw.textbbox((0, 0), t_l, font=f_h2)
    bb_r = draw.textbbox((0, 0), t_r, font=f_h2)
    tot_w = (bb_l[2] - bb_l[0]) + (bb_r[2] - bb_r[0])
    bar_y0, bar_h = 515, 134
    bar_x0 = int(W / 2 - tot_w / 2 - 48)
    bar_x1 = int(W / 2 + tot_w / 2 + 48)
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y0 + bar_h], radius=22, fill=INK_DARK)
    tx_s = int(W / 2 - tot_w / 2)
    ty_h2 = bar_y0 + (bar_h - (bb_l[3] - bb_l[1])) // 2 - bb_l[1] - 2
    draw.text((tx_s - bb_l[0], ty_h2), t_l, font=f_h2, fill=(255, 255, 255))
    draw.text((tx_s + (bb_l[2] - bb_l[0]) - bb_r[0], ty_h2), t_r, font=f_h2, fill=EMERALD_BRIGHT)

    f_sub = load_font(48, weight=700, width=88)
    draw_centered_text(draw, W / 2, 668, "MAGNET + PENNY SLOTS  •  CUSTOM SIZE GENERATOR", f_sub, (38, 46, 60))

    # Bottom clean Two-Goblins size card (safe margin >= 125px bottom)
    bx0, by0, bx1, by1 = 100, 1785, W - 100, H - 125
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=24, fill=(255, 255, 255, 248), outline=(30, 38, 50), width=4)

    f_hdr = load_font(46, weight=700, width=88)
    draw_centered_text(draw, W / 2, by0 + 22, "51 FILLED PLATES READY TO PRINT  (256mm + A1 MINI)", f_hdr, (14, 132, 78))
    draw.line([(bx0 + 36, by0 + 84), (bx1 - 36, by0 + 84)], fill=CARD_BORDER, width=3)

    f_tag = load_font(38, weight=700, width=84)
    f_val = load_font(38, weight=600, width=84)
    lines = [
        ("ROUND",  "25 • 28.5 • 32 • 40 • 50 • 60 • 65 • 80 • 90 • 100 • 130 • 160 mm"),
        ("OVAL",   "60×35 • 75×42 • 90×52 • 105×70 • 120×92 • 170×105 mm"),
        ("SQUARE", "20 • 25 • 30 • 40 • 50 mm    |    HEX: 32 mm"),
        ("MAGNET", "5×2mm AUTO-LAYOUT PLATES  +  CUSTOM GENERATOR (12–200mm)"),
    ]
    ry = by0 + 108
    for tag, val in lines:
        px0, py0, px1, py1 = bx0 + 32, ry, bx0 + 204, ry + 58
        draw.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=INK_DARK if tag != "MAGNET" else (14, 132, 78))
        draw_centered_text(draw, 0.5 * (px0 + px1), py0 + 10, tag, f_tag, (255, 255, 255))
        draw.text((px1 + 24, py0 + 10), val, font=f_val, fill=INK_DARK)
        ry += 88

    canvas.convert("RGB").save(out_path, quality=95)
    print(f"[Cover 3:4] Saved {out_path.name}")


def build_thumbnail_proof(web_cov: Path, app_cov: Path, out_proof: Path, out_audit_120: Path) -> None:
    """
    Build BOTH:
    1) `00_Thumbnail_Proof_120px_And_Grid.jpg`: Side-by-side MakerWorld Light & Dark browse-grid proof
       comparing NEW white utility cover vs OLD black spec-sheet cover at 120px, 180px & 240px!
    2) `_audit_120px_thumbs.png`: Standard `cd3d audit` 120px thumbnail sheet!
    """
    w_im = Image.open(web_cov).convert("RGB")
    a_im = Image.open(app_cov).convert("RGB")
    old_im = Image.open(OLD_COVER).convert("RGB") if OLD_COVER.exists() else None

    # 1. Standard _audit_120px_thumbs.png
    tb = Image.new("RGB", (920, 760), (22, 24, 28))
    td = ImageDraw.Draw(tb)
    f_sm = load_font(20, weight=700, width=90)
    td.text((20, 12), "ACTUAL 120px PIXEL THUMBNAILS (top=1:1 native 120px; bottom=3x nearest)", fill=(255, 220, 100), font=f_sm)
    w120 = w_im.resize((120, 90), Image.Resampling.LANCZOS)
    a120 = a_im.resize((120, 160), Image.Resampling.LANCZOS)
    td.text((20, 42), "Web 4:3 (120x90):", fill=(220, 230, 240), font=f_sm)
    tb.paste(w120, (20, 68))
    td.text((20, 240), "Web 120x90 (3x nearest):", fill=(220, 230, 240), font=f_sm)
    tb.paste(w120.resize((360, 270), Image.Resampling.NEAREST), (20, 268))
    td.text((200, 42), "App 3:4 (120x160):", fill=(220, 230, 240), font=f_sm)
    tb.paste(a120, (200, 68))
    td.text((420, 240), "App 120x160 (3x nearest):", fill=(220, 230, 240), font=f_sm)
    tb.paste(a120.resize((360, 480), Image.Resampling.NEAREST), (420, 268))
    tb.save(out_audit_120)

    # 2. Kevin's rich side-by-side MakerWorld browse-card proof (1800x1100)
    W, H = 1800, 1120
    pf = Image.new("RGB", (W, H), (242, 244, 248))
    d = ImageDraw.Draw(pf)
    f_t = load_font(38, weight=700, width=88)
    f_h = load_font(26, weight=700, width=90)
    f_b = load_font(22, weight=600, width=90)

    d.rectangle([0, 0, W, 86], fill=(16, 20, 28))
    d.text((34, 24), "THUMBNAIL READABILITY PROOF — NEW UTILITY COVER vs. OLD DARK COVER (120px / 180px / 240px)", fill=(255, 255, 255), font=f_t)

    # Left panel: MakerWorld Light Mode simulation; Right panel: MakerWorld Dark Mode simulation
    d.rectangle([28, 108, 886, H - 28], fill=(255, 255, 255), outline=(212, 218, 228), width=2)
    d.rectangle([914, 108, W - 28, H - 28], fill=(22, 25, 32), outline=(48, 54, 68), width=2)
    d.text((52, 124), "MAKERWORLD LIGHT-MODE FEED SIMULATION", fill=(18, 22, 30), font=f_h)
    d.text((938, 124), "MAKERWORLD DARK-MODE FEED SIMULATION", fill=(238, 242, 248), font=f_h)

    for ox, txt_c, card_bg, border_c in [
        (52, (20, 24, 32), (248, 249, 252), (218, 224, 234)),
        (938, (235, 240, 248), (32, 36, 46), (56, 62, 76)),
    ]:
        # Row 1: Actual 120px native (Web 4:3 NEW, Web 4:3 OLD, App 3:4 NEW)
        d.text((ox, 174), "1:1 Native 120px Thumbnail (Actual Pixels):", fill=txt_c, font=f_b)
        y1 = 208
        # New 4:3 120x90
        pf.paste(w120, (ox, y1))
        d.rectangle([ox, y1, ox + 120, y1 + 90], outline=EMERALD, width=2)
        d.text((ox, y1 + 96), "NEW 4:3 (120px)", fill=EMERALD, font=f_b)

        # Old 4:3 120x90
        if old_im is not None:
            o120 = old_im.resize((120, 90), Image.Resampling.LANCZOS)
            pf.paste(o120, (ox + 185, y1))
            d.rectangle([ox + 185, y1, ox + 305, y1 + 90], outline=(210, 70, 70), width=2)
            d.text((ox + 185, y1 + 96), "OLD 4:3 (120px)", fill=(210, 70, 70), font=f_b)

        # New App 3:4 120x160
        pf.paste(a120, (ox + 370, y1))
        d.rectangle([ox + 370, y1, ox + 490, y1 + 160], outline=EMERALD, width=2)
        d.text((ox + 370, y1 + 166), "NEW 3:4 App", fill=EMERALD, font=f_b)

        # Row 2: Typical Desktop Feed Card (240x180) NEW vs OLD
        y2 = 415
        d.text((ox, y2), "MakerWorld Desktop Search Card (240x180 px):", fill=txt_c, font=f_b)
        cy = y2 + 34
        for idx_c, (im_src, title_lbl, col_lbl) in enumerate([
            (w_im, "NEW: Miniature Bases 15-170mm", EMERALD),
            (old_im, "OLD: Dark Cover (11 dl)", (210, 70, 70)),
        ]):
            if im_src is None:
                continue
            cx0 = ox + idx_c * 310
            d.rounded_rectangle([cx0, cy, cx0 + 284, cy + 258], radius=12, fill=card_bg, outline=border_c, width=2)
            thumb240 = im_src.resize((260, 195), Image.Resampling.LANCZOS)
            pf.paste(thumb240, (cx0 + 12, cy + 12))
            d.text((cx0 + 12, cy + 216), title_lbl, fill=col_lbl, font=load_font(19, 700, 86))

        # Row 3: 2x Nearest-Neighbor Magnification of 120px pixel grid (proves pixel readability!)
        y3 = 735
        d.text((ox, y3), "120px Pixel-Grid Magnified 2.4x (Exact Thumbnail Pixel Detail):", fill=txt_c, font=f_b)
        pf.paste(w120.resize((288, 216), Image.Resampling.NEAREST), (ox, y3 + 34))
        d.rectangle([ox, y3 + 34, ox + 288, y3 + 250], outline=EMERALD, width=2)
        if old_im is not None:
            o120 = old_im.resize((120, 90), Image.Resampling.LANCZOS)
            pf.paste(o120.resize((288, 216), Image.Resampling.NEAREST), (ox + 320, y3 + 34))
            d.rectangle([ox + 320, y3 + 34, ox + 608, y3 + 250], outline=(210, 70, 70), width=2)

    pf.save(out_proof, quality=94)
    print(f"[Thumbnail Proof] Saved {out_proof.name} + {out_audit_120.name}")


def stage_clean_real_photo(src: Path, dst: Path, crop_box_frac: tuple[float, float, float, float] | None = None) -> None:
    """
    Stage a genuine un-annotated real camera photo (ZERO text, ZERO lines, ZERO bg swaps!)
    upright at 2400x1800 (4:3) with gentle natural exposure/contrast balance only.
    """
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    if crop_box_frac is not None:
        w, h = im.size
        x0, y0, x1, y1 = crop_box_frac
        im = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    # Center-crop cleanly to exact 4:3 aspect ratio
    w, h = im.size
    target_ar = 4.0 / 3.0
    cur_ar = w / h
    if cur_ar > target_ar:
        new_w = int(round(h * target_ar))
        ox = (w - new_w) // 2
        im = im.crop((ox, 0, ox + new_w, h))
    elif cur_ar < target_ar:
        new_h = int(round(w / target_ar))
        oy = (h - new_h) // 2
        im = im.crop((0, oy, w, oy + new_h))
    im = im.resize((2400, 1800), Image.Resampling.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Sharpness(im).enhance(1.12)
    im.save(dst, quality=94)
    print(f"[Real Photo Clean] {src.name} -> {dst.name} ({im.size})")


def build_gallery_5_rounds_lineup(by_key: dict, out_path: Path) -> None:
    """Gallery #5: Clean labeled 12-size Round lineup (25mm..160mm) with exact pixel-aligned mm + plate count labels."""
    W, H = 2400, 1800
    rgba = Image.open(RENDER_DIR / "raw_lineup_rounds_rgba.png").convert("RGBA")
    bg = Image.new("RGBA", (W, H), (*BG_LIGHT, 255))
    canvas = Image.alpha_composite(bg, rgba)
    draw = ImageDraw.Draw(canvas)

    # Header (clean utility style — NOT a spec-sheet infographic, just crisp size lineup!)
    f_h1 = load_font(92, weight=700, width=86)
    f_sub = load_font(42, weight=600, width=90)
    draw_centered_text(draw, W / 2, 62, "ALL 12 ROUND SIZES  •  25mm TO 160mm", f_h1, INK_DARK)
    draw_centered_text(draw, W / 2, 174, "One size per build plate  •  Packed to capacity for 256mm beds & A1 Mini  •  15–200mm via Customizer", f_sub, SLATE_SUB)
    add_cad_preview_badge(draw, W, H)

    # Detect exact pixel centers of all 12 bases!
    comps = find_solid_components(rgba, min_pixels=800)
    # Split into back row (smaller cy, 5 big bases) and front row (larger cy, 7 small bases)
    cy_mid = float(np.median([c["cy"] for c in comps]))
    back_row = sorted([c for c in comps if c["cy"] < cy_mid], key=lambda c: c["cx"])
    front_row = sorted([c for c in comps if c["cy"] >= cy_mid], key=lambda c: c["cx"])
    assert len(back_row) == 5 and len(front_row) == 7, f"Expected 5+7 bases, found {len(back_row)}+{len(front_row)}"

    pA = {p["size_label"]: p["actual_count"] for p in by_key["Profile_A"]["plates"]}
    pB = {p["size_label"]: p["actual_count"] for p in by_key["Profile_B"]["plates"]}

    back_sizes = ["80", "90", "100", "130", "160"]
    front_sizes = ["25", "28.5", "32", "40", "50", "60", "65"]

    f_mm = load_font(46, weight=700, width=86)
    f_cnt = load_font(30, weight=700, width=88)

    for comp, sz in zip(back_row, back_sizes):
        lbl = f"{sz}mm Round"
        cnt256 = pA[lbl]
        cx = comp["cx"]
        # Label cleanly ABOVE back row so it never crowds front row!
        y_top = comp["y0"] - 98
        draw_centered_text(draw, cx, y_top, f"{sz}mm", f_mm, INK_DARK)
        draw_centered_text(draw, cx, y_top + 52, f"x{cnt256} / plate", f_cnt, (14, 132, 78))

    for comp, sz in zip(front_row, front_sizes):
        lbl = f"{sz}mm Round"
        cnt256 = pA[lbl]
        cnt_a1m = pB.get(lbl)
        cx = comp["cx"]
        y_bot = comp["y1"] + 28
        draw_centered_text(draw, cx, y_bot, f"{sz}mm", f_mm, INK_DARK)
        sub_c = f"x{cnt256} (A1M x{cnt_a1m})" if cnt_a1m else f"x{cnt256} / plate"
        draw_centered_text(draw, cx, y_bot + 54, sub_c, load_font(26, 700, 84), (14, 132, 78))

    # Subtle bottom legend bar
    f_foot = load_font(34, weight=700, width=88)
    draw_centered_text(
        draw, W / 2, H - 102,
        "COUNTS SHOWN ARE ACTUAL SLICER PLATE CAPACITIES  •  BEVELED 14° RIM  •  HOLLOW UNDERSIDE  •  ZERO SUPPORTS",
        f_foot, SLATE_SUB,
    )

    canvas.convert("RGB").save(out_path, quality=94)
    print(f"[Gallery #5] Saved {out_path.name}")


def build_gallery_6_osh_lineup(by_key: dict, out_path: Path) -> None:
    """Gallery #6: Clean labeled Oval (6 sizes), Square (5 sizes) & 32mm Hex lineup."""
    W, H = 2400, 1800
    rgba = Image.open(RENDER_DIR / "raw_lineup_osh_rgba.png").convert("RGBA")
    bg = Image.new("RGBA", (W, H), (*BG_LIGHT, 255))
    canvas = Image.alpha_composite(bg, rgba)
    draw = ImageDraw.Draw(canvas)

    f_h1 = load_font(90, weight=700, width=86)
    f_sub = load_font(42, weight=600, width=90)
    draw_centered_text(draw, W / 2, 58, "OVAL, SQUARE & HEX LINEUP", f_h1, INK_DARK)
    draw_centered_text(draw, W / 2, 168, "6 Cavalry/Monster Ovals  •  5 Rank-and-File Squares  •  32mm Flat-to-Flat Hex  (256mm + A1 Mini)", f_sub, SLATE_SUB)
    add_cad_preview_badge(draw, W, H)

    comps = find_solid_components(rgba, min_pixels=800)
    assert len(comps) == 12, f"Expected 12 OSH bases, found {len(comps)}"
    # Group cleanly into 3 horizontal rows by cy (top 3 big ovals, mid 3 small ovals, bottom 6 sq+hex)
    comps_y = sorted(comps, key=lambda c: c["cy"])
    row1 = sorted(comps_y[0:3], key=lambda c: c["cx"])
    row2 = sorted(comps_y[3:6], key=lambda c: c["cx"])
    row3 = sorted(comps_y[6:12], key=lambda c: c["cx"])

    pC = {p["size_label"]: p["actual_count"] for p in by_key["Profile_C"]["plates"]}
    pD = {p["size_label"]: p["actual_count"] for p in by_key["Profile_D"]["plates"]}

    f_mm = load_font(42, weight=700, width=86)
    f_cnt = load_font(28, weight=700, width=86)

    for comp, (txt, key) in zip(row1, [("105×70mm", "105x70mm Oval"), ("120×92mm", "120x92mm Oval"), ("170×105mm", "170x105mm Oval")]):
        y_top = comp["y0"] - 92
        draw_centered_text(draw, comp["cx"], y_top, txt, f_mm, INK_DARK)
        draw_centered_text(draw, comp["cx"], y_top + 48, f"256mm x{pC[key]}  |  A1M x{pD[key]}", f_cnt, (14, 132, 78))

    for comp, (txt, key) in zip(row2, [("60×35mm", "60x35mm Oval"), ("75×42mm", "75x42mm Oval"), ("90×52mm", "90x52mm Oval")]):
        y_bot = comp["y1"] + 16
        draw_centered_text(draw, comp["cx"], y_bot, txt, f_mm, INK_DARK)
        draw_centered_text(draw, comp["cx"], y_bot + 46, f"256mm x{pC[key]}  |  A1M x{pD[key]}", f_cnt, (14, 132, 78))

    r3_meta = [
        ("20mm Sq", "20mm Square"),
        ("25mm Sq", "25mm Square"),
        ("30mm Sq", "30mm Square"),
        ("40mm Sq", "40mm Square"),
        ("50mm Sq", "50mm Square"),
        ("32mm Hex", "32mm Hex"),
    ]
    for comp, (txt, key) in zip(row3, r3_meta):
        y_bot = comp["y1"] + 22
        draw_centered_text(draw, comp["cx"], y_bot, txt, f_mm, INK_DARK)
        draw_centered_text(draw, comp["cx"], y_bot + 48, f"x{pC[key]} (A1M x{pD[key]})", load_font(26, 700, 84), (14, 132, 78))

    f_foot = load_font(34, weight=700, width=88)
    draw_centered_text(
        draw, W / 2, H - 94,
        "NEED RECTANGLES (20×40 TO 60×100mm) OR CUSTOM SIZES? CLICK CUSTOMIZE ON THE LISTING PAGE",
        f_foot, SLATE_SUB,
    )

    canvas.convert("RGB").save(out_path, quality=94)
    print(f"[Gallery #6] Saved {out_path.name}")


def build_gallery_7_customizer_3_steps(out_path: Path) -> None:
    """Gallery #7: Clean 3-Step Customizer Guide matching the REAL untouched 01_universal_miniature_bases2026.scad UI."""
    W, H = 2400, 1800
    canvas = Image.new("RGB", (W, H), BG_LIGHT)
    draw = ImageDraw.Draw(canvas)

    # Top title banner
    draw.rectangle([0, 0, W, 240], fill=INK_DARK)
    f_h1 = load_font(94, weight=700, width=86)
    f_sub = load_font(42, weight=600, width=90)
    draw_centered_text(draw, W / 2, 46, "NEED A CUSTOM SIZE?  3 STEPS IN CUSTOMIZER", f_h1, (255, 255, 255))
    draw_centered_text(draw, W / 2, 158, "Click the green Customize button on MakerWorld — generate any base from 12mm to 200mm in seconds", f_sub, EMERALD_BRIGHT)

    # 3 crisp side-by-side step cards mimicking actual MakerWorld Parametric Model Maker controls!
    cards = [
        (
            "STEP 1",
            "PICK SHAPE & SIZE",
            "Select from 5 shapes + 49 presets\nor type any exact mm dimension.",
            [
                ("base_shape", "Round / Oval / Square / Rect / Hex"),
                ("round_preset", "15mm  ...  32mm  ...  160mm"),
                ("oval_preset", "60×35  ...  170×105 mm"),
                ("custom_length", "12.0 – 200.0 mm  (0.5 mm step)"),
                ("rim_style", "Beveled  |  Lipped  |  Straight"),
            ],
        ),
        (
            "STEP 2",
            "TOGGLE EXTRAS",
            "Add press-fit magnets, coin weights,\ntab slots, or firing arc notches.",
            [
                ("magnet_pocket", "None / 5×2 / 6×2 / 8×2 / 10×2mm"),
                ("magnet_layout", "Auto (1 Small / 2–4 Large >=50mm)"),
                ("weight_recess", "US Penny / US Nickel / M10 Washer"),
                ("tab_slot_style", "Center / Diagonal / Offset / Dual"),
                ("firing_arcs", "90° / 180° / 60° Hex Rim Ticks"),
            ],
        ),
        (
            "STEP 3",
            "FILL PLATE & PRINT",
            "Auto-packs your exact printer bed\nface-down on PEI with zero supports.",
            [
                ("printer_bed_size", "180mm A1 Mini / 256mm / 340mm"),
                ("fill_single_plate", "ON  (Auto-Fill to Max Capacity)"),
                ("quantity", "1 – 60 Bases (Auto Plates 1–4)"),
                ("print_orientation", "Auto PEI (Zero Bridging/Supports)"),
                ("Action", "Click Generate -> Download .3MF"),
            ],
        ),
    ]

    card_w = 700
    gap = 55
    x_start = (W - (3 * card_w + 2 * gap)) // 2
    y_top = 310
    card_h = 1230

    f_step = load_font(42, weight=700, width=88)
    f_ctitle = load_font(60, weight=700, width=84)
    f_cdesc = load_font(34, weight=600, width=90)
    f_param_k = load_font(28, weight=700, width=92)
    f_param_v = load_font(31, weight=700, width=86)

    for idx, (step_lbl, c_title, c_desc, controls) in enumerate(cards):
        cx0 = x_start + idx * (card_w + gap)
        cx1 = cx0 + card_w
        cy0 = y_top
        cy1 = y_top + card_h

        # Soft drop shadow + clean white card
        draw.rounded_rectangle([cx0 + 8, cy0 + 10, cx1 + 8, cy1 + 10], radius=26, fill=(222, 228, 236))
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=26, fill=(255, 255, 255), outline=(196, 206, 220), width=3)

        # Emerald step pill
        draw.rounded_rectangle([cx0 + 38, cy0 + 36, cx0 + 226, cy0 + 100], radius=14, fill=EMERALD)
        draw_centered_text(draw, cx0 + 132, cy0 + 48, step_lbl, f_step, (255, 255, 255))

        # Step title & 2-line subtitle
        draw.text((cx0 + 38, cy0 + 124), c_title, font=f_ctitle, fill=INK_DARK)
        draw.multiline_text((cx0 + 38, cy0 + 206), c_desc, font=f_cdesc, fill=SLATE_SUB, spacing=8)
        draw.line([(cx0 + 38, cy0 + 318), (cx1 - 38, cy0 + 318)], fill=CARD_BORDER, width=3)

        # Simulated MakerWorld Customizer control boxes (clean, scannable, real parameter names!)
        ry = cy0 + 350
        for pk, pv in controls:
            is_cta = (pk == "Action")
            if is_cta:
                draw.rounded_rectangle([cx0 + 38, ry + 18, cx1 - 38, ry + 114], radius=16, fill=EMERALD)
                draw_centered_text(draw, 0.5 * (cx0 + cx1), ry + 42, pv, load_font(38, 700, 86), (255, 255, 255))
            else:
                draw.text((cx0 + 42, ry), pk, font=f_param_k, fill=(84, 96, 114))
                draw.rounded_rectangle([cx0 + 38, ry + 38, cx1 - 38, ry + 116], radius=12, fill=(242, 245, 250), outline=(198, 208, 222), width=2)
                draw.text((cx0 + 58, ry + 58), pv, font=f_param_v, fill=INK_DARK)
            ry += 164

        # Arrow between cards
        if idx < 2:
            ax = cx1 + gap // 2
            ay = y_top + card_h // 2
            draw.polygon([(ax - 14, ay - 26), (ax + 18, ay), (ax - 14, ay + 26)], fill=EMERALD)

    # Bottom footer strip
    draw.rounded_rectangle([120, 1600, W - 120, 1712], radius=18, fill=(232, 238, 246), outline=(196, 206, 220), width=2)
    draw_centered_text(
        draw, W / 2, 1632,
        "OR SKIP THE CUSTOMIZER — DOWNLOAD ANY OF THE 5 PRE-FILLED READY-TO-PRINT PROFILES RIGHT ON THIS PAGE",
        load_font(36, 700, 88), INK_DARK,
    )

    canvas.save(out_path, quality=94)
    print(f"[Gallery #7] Saved {out_path.name}")


def build_gallery_8_features(out_path: Path) -> None:
    """Gallery #8: Firing Arcs, Lipped Rim, Dual Tab Slots, and Magnet + Penny Underside features."""
    W, H = 2400, 1800
    rgba = Image.open(RENDER_DIR / "raw_features_trio_rgba.png").convert("RGBA")
    bg = Image.new("RGBA", (W, H), (*BG_LIGHT, 255))
    canvas = Image.alpha_composite(bg, rgba)
    draw = ImageDraw.Draw(canvas)

    f_h1 = load_font(88, weight=700, width=86)
    f_sub = load_font(40, weight=600, width=90)
    draw_centered_text(draw, W / 2, 56, "FIRING ARCS, LIPPED RIMS, TAB SLOTS & WEIGHTS", f_h1, INK_DARK)
    draw_centered_text(draw, W / 2, 164, "All specialty wargaming features included in the Customizer & 4-Style Sampler — 100% support-free", f_sub, SLATE_SUB)
    add_cad_preview_badge(draw, W, H)

    # 3 crisp callout cards cleanly positioned in the lower & upper-side clear areas (ZERO overlap with the 3 bases!)
    def draw_card(x0, y0, x1, y1, title, line1, line2, accent=INK_DARK):
        draw.rounded_rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 8], radius=18, fill=(224, 230, 238))
        draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(255, 255, 255), outline=accent, width=4)
        draw.rounded_rectangle([x0, y0, x1, y0 + 66], radius=14, fill=accent)
        draw.rectangle([x0, y0 + 44, x1, y0 + 66], fill=accent)
        draw_centered_text(draw, 0.5 * (x0 + x1), y0 + 13, title, load_font(38, 700, 86), (255, 255, 255))
        draw_centered_text(draw, 0.5 * (x0 + x1), y0 + 84, line1, load_font(32, 700, 88), INK_DARK)
        draw_centered_text(draw, 0.5 * (x0 + x1), y0 + 132, line2, load_font(29, 600, 90), SLATE_SUB)

    # Card 1 (Bottom-Left — under 40mm Lipped + Firing Arcs)
    draw_card(
        90, 1430, 790, 1660,
        "LIPPED DISH + FIRING ARCS",
        "Rounded outer lip + recessed center dish",
        "Optional 60° / 90° / 180° rim arc ticks",
        accent=INK_DARK,
    )
    # Card 2 (Top-Center-Left / Bottom-Center — clear below the center oval)
    draw_card(
        850, 1430, 1550, 1660,
        "MINIATURE TAB SLOTS",
        "Center, Diagonal, Offset, or Dual Parallel",
        "Adjustable slot width & length • Zero supports",
        accent=(14, 132, 78),
    )
    # Card 3 (Bottom-Right — under 50mm Dual Magnet + Penny Underside)
    draw_card(
        1610, 1430, 2310, 1660,
        "MAGNETS + PENNY WEIGHTS",
        "Auto 5×2 / 6×2 / 8×2 / 10×2 mm pockets",
        "US Penny, Nickel, or M10 Washer recess",
        accent=INK_DARK,
    )

    # Clean vertical indicator ticks pointing cleanly from card top right to each base lower rim (ZERO crossing lines!)
    for tx, ty_end in [(440, 1235), (1200, 915), (1960, 1270)]:
        draw.line([(tx, 1430), (tx, ty_end)], fill=EMERALD, width=5)
        draw.ellipse([tx - 10, ty_end - 10, tx + 10, ty_end + 10], fill=EMERALD, outline=(255, 255, 255), width=3)

    canvas.convert("RGB").save(out_path, quality=94)
    print(f"[Gallery #8] Saved {out_path.name}")


def main() -> int:
    MWR_DIR.mkdir(parents=True, exist_ok=True)
    slicer_json = MWR_DIR / "slicer_verified_plate_counts.json"
    reports = json.loads(slicer_json.read_text(encoding="utf-8"))
    by_key = {r["profile_key"]: r for r in reports}

    # 1. Covers (4:3 Web + 3:4 App)
    web_cov = MWR_DIR / "01_Cover_Web_4x3_2400x1800.jpg"
    app_cov = MWR_DIR / "02_Cover_App_3x4_1800x2400.jpg"
    build_web_cover_4x3(web_cov)
    build_app_cover_3x4(app_cov)

    # 2. Thumbnail Proof (120px / 180px / 240px Light + Dark comparison + _audit_120px_thumbs.png)
    build_thumbnail_proof(
        web_cov,
        app_cov,
        MWR_DIR / "00_Thumbnail_Proof_120px_And_Grid.jpg",
        MWR_DIR / "_audit_120px_thumbs.png",
    )

    # 3. 4 Clean Un-Annotated Real Camera Photos (staged from verified sharpest distinct angles on disk)
    #    Zero text, zero lines, zero background swaps!
    #    IMG_4658 is native landscape (3580x2014) -> zero clipped ovals!
    stage_clean_real_photo(BASES_DIR / "IMG_4658.jpg", MWR_DIR / "03_RealLife_1_Assortment_Oblique3Q_4x3.jpg")
    stage_clean_real_photo(BASES_DIR / "IMG_4541.jpg", MWR_DIR / "04_RealLife_2_PEI_BuildPlate_TopDown_4x3.jpg")
    #    IMG_4666 tight clean macro crop focusing on the underside copper penny + dual 5x2mm magnets!
    stage_clean_real_photo(BASES_DIR / "IMG_4666.jpg", MWR_DIR / "05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg", crop_box_frac=(0.24, 0.14, 0.86, 0.49))
    stage_clean_real_photo(BASES_DIR / "IMG_4550.jpg", MWR_DIR / "05b_RealLife_4_PEI_Underside_Pockets_Low3Q_4x3.jpg")

    # 4. Gallery Slides 5, 6, 7, 8 (in exact brief order!)
    build_gallery_5_rounds_lineup(by_key, MWR_DIR / "06_Gallery_5_Round_Size_Lineup_mm_4x3.jpg")
    build_gallery_6_osh_lineup(by_key, MWR_DIR / "07_Gallery_6_Oval_Square_Hex_Lineup_4x3.jpg")
    build_gallery_7_customizer_3_steps(MWR_DIR / "08_Gallery_7_Customizer_3_Steps_4x3.jpg")
    build_gallery_8_features(MWR_DIR / "09_Gallery_8_Features_Arcs_Lipped_Slots_4x3.jpg")

    print("\nALL COVERS, THUMBNAIL PROOF, REAL PHOTOS & GALLERY SLIDES BUILT SUCCESSFULLY!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
