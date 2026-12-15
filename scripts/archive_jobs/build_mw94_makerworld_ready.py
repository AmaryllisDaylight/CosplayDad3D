#!/usr/bin/env python3
"""
Builds the complete Stage-2 Three-Folder Distribution Package for
`MW_94_Kinetic_Blooming_Lotus_Tea_Lamp` (`v3` Gold-Master):
  1. `MakerWorld_Ready/`           — Flat numbered folder: Upload Answers .docx, Covers (01, 01b, 02),
                                     6 Clean Un-Annotated Real Life Photos (03..05d), 5 Annotated 4:3
                                     Gallery Story Slides (06..09, 11), Seamless Twist-to-Bloom Action
                                     GIF (10), Illustrated PDF Build Guide & BOM (12), and both verified
                                     native Bambu Studio `.3mf` profiles.
  2. `Instagram_Ready/`            — Native 4:5 vertical carousel (`1440x1800` JPGs + `1080x1350` action MP4)
                                     + `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`.
  3. `Facebook_And_Community_Ready/` — Built via `scripts/build_facebook_community_ready.py MW_94`
                                     (strictly clean un-annotated real photos + clean text-free action MP4
                                     + URL-free main post copy-paste guide).
"""

from __future__ import annotations

import io
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import docx
import numpy as np
from docx.shared import Pt, RGBColor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
IG_SRC_DIR = IG_DIR / "_EmberStage_4x5_Sources"
FB_DIR = PROJ_DIR / "Facebook_And_Community_Ready"
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Brand accent colors (MakerWorld Emerald + Horological Gold)
C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_VELVET = (8, 10, 14)


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def zero_halo_studio_polish(im: Image.Image, darken_bg: bool = True, sharpen: bool = True) -> Image.Image:
    """Continuous per-pixel luminance-curve studio grading (ZERO dilated masks -> ZERO halo rings!)."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    if darken_bg:
        # Smooth continuous obsidian pull only on dark backdrop pixels (`lum < 56`)
        bg_w = np.clip((56.0 - lum) / 36.0, 0.0, 1.0)
        bg_w = bg_w * bg_w * (3.0 - 2.0 * bg_w)
        # Keep warm golden glow untouched if chroma (R - B) > 22
        warm = np.clip(((arr[..., 0] - arr[..., 2]) - 18.0) / 20.0, 0.0, 1.0)
        bg_w = bg_w * (1.0 - warm)
        target_bg = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
        arr = arr * (1.0 - 0.52 * bg_w[..., None]) + target_bg * (0.52 * bg_w[..., None])

    # Gentle highlight roll-off above lum=210 to keep glowing candle core rich instead of clipped
    hi = np.clip((lum - 210.0) / 45.0, 0.0, 1.0)
    arr = arr - hi[..., None] * 6.0

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.06)
    out = ImageEnhance.Color(out).enhance(1.06)
    if sharpen:
        out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    return out


def fit_crop(
    im: Image.Image,
    tw: int,
    th: int,
    focus_xy: tuple[float, float] = (0.50, 0.50),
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
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((tw, th), Image.Resampling.LANCZOS)


def pad_dark_velvet_4side(
    im: Image.Image,
    top_frac: float = 0.12,
    bot_frac: float = 0.0,
    side_frac: float = 0.0,
    bg_rgb: tuple[int, int, int] = C_VELVET,
) -> Image.Image:
    w, h = im.size
    pt = int(round(h * top_frac))
    pb = int(round(h * bot_frac))
    ps = int(round(w * side_frac))
    out = Image.new("RGB", (w + 2 * ps, h + pt + pb), bg_rgb)
    out.paste(im, (ps, pt))
    arr = np.asarray(out, dtype=np.float32).copy()
    bg = np.array(bg_rgb, dtype=np.float32)

    if pt > 0:
        band = max(18, int(h * 0.07))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(18, int(h * 0.07))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy] = bg * (1.0 - t) + arr[pt + h - 1 - dy] * t
    if ps > 0:
        band_x = max(18, int(w * 0.06))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            arr[:, ps + w - 1 - dx] = bg * (1.0 - t) + arr[:, ps + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac: float = 0.30, opacity: float = 0.90) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.58), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.84, opacity: float = 0.84) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - start_frac) / (1.0 - start_frac), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_header_and_pills(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    top_scrim_frac: float = 0.29,
) -> Image.Image:
    canvas = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.92)
    if bottom_pills:
        canvas = apply_bottom_scrim(canvas, start_frac=0.84, opacity=0.84)
    canvas = canvas.convert("RGBA")
    w, h = canvas.size
    portrait = h > w

    badge_sz = 40 if not portrait else 34
    title_sz = 142 if not portrait else 108
    sub_sz = 58 if not portrait else 44

    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > w * 0.86 and badge_sz > 22:
        badge_sz -= 2
        f_badge = load_din(badge_sz, 700, 85)
    while (f_title.getbbox(title_text)[2] - f_title.getbbox(title_text)[0]) > w * 0.885 and title_sz > 54:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)
    while (f_sub.getbbox(sub_text)[2] - f_sub.getbbox(sub_text)[0]) > w * 0.885 and sub_sz > 28:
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
    sd.rounded_rectangle([px0, y_top + 6, px0 + pw, y_top + ph + 6], radius=ph // 2, fill=(0, 0, 0, 170))
    sd.text((tx, ty + 7), title_text, font=f_title, fill=(0, 0, 0, 200))
    sd.text((sx, sy + 5), sub_text, font=f_sub, fill=(0, 0, 0, 180))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, sh)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([px0, y_top, px0 + pw, y_top + ph], radius=ph // 2, fill=(*C_EMERALD, 255))
    od.text((px0 + px_pad - bb[0], y_top + py_pad - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), sub_text, font=f_sub, fill=(*C_GOLD, 255))

    if bottom_pills:
        p_sz = 32 if not portrait else 26
        f_p = load_din(p_sz, 700, 86)
        gap = 16 if not portrait else 12
        bpad_x, bpad_y = (22, 11) if not portrait else (18, 9)
        items = []
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
        tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        while tot_w > w * 0.90 and p_sz > 18:
            p_sz -= 2
            f_p = load_din(p_sz, 700, 86)
            bpad_x, bpad_y = max(12, bpad_x - 2), max(7, bpad_y - 1)
            items = []
            for txt in bottom_pills:
                b = f_p.getbbox(txt)
                items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
            tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        cx = (w - tot_w) // 2
        by0 = int(h * 0.942) - items[0][3]
        for txt, b, bw_i, bh_i in items:
            od.rounded_rectangle(
                [cx, by0, cx + bw_i, by0 + bh_i],
                radius=bh_i // 2,
                fill=(13, 18, 25, 240),
                outline=(*C_GOLD, 215),
                width=3,
            )
            od.text((cx + bpad_x - b[0], by0 + bpad_y - b[1]), txt, font=f_p, fill=(245, 249, 255, 255))
            cx += bw_i + gap

    return Image.alpha_composite(canvas, ov).convert("RGB")


def draw_label_pill(
    im: Image.Image,
    cx: int,
    cy: int,
    text: str,
    border_rgb: tuple[int, int, int] = C_GOLD,
    size: int = 34,
) -> Image.Image:
    base = im.convert("RGBA")
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 24, 11
    pw, ph = tw + 2 * px, th + 2 * py
    x0, y0 = cx - pw // 2, cy - ph // 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(11, 15, 21, 236), outline=(*border_rgb, 235), width=3)
    d.text((x0 + px - bb[0], y0 + py - bb[1]), text, font=f, fill=(248, 250, 255, 255))
    return Image.alpha_composite(base, ov).convert("RGB")


def build_split_closed_open_4x3(
    closed_im: Image.Image,
    open_im: Image.Image,
    badge: str,
    title: str,
    sub: str,
    pills: list[str],
) -> Image.Image:
    # Unified dark obsidian canvas with side-by-side real studio Closed Bud (L) and Open Glowing Bloom (R)
    l_crop = fit_crop(pad_dark_velvet_4side(closed_im, top_frac=0.22, bot_frac=0.06, side_frac=0.04), 1196, 1800, focus_xy=(0.50, 0.50), zoom=1.08)
    r_crop = fit_crop(pad_dark_velvet_4side(open_im, top_frac=0.22, bot_frac=0.06, side_frac=0.04), 1196, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    comp = Image.new("RGB", (2400, 1800), C_VELVET)
    comp.paste(l_crop, (0, 0))
    comp.paste(r_crop, (1204, 0))
    # Subtle golden divider hairline below header
    d = ImageDraw.Draw(comp)
    d.rectangle([1197, 450, 1203, 1610], fill=(160, 126, 62))
    comp = draw_header_and_pills(comp, badge, title, sub, bottom_pills=pills, top_scrim_frac=0.28)
    comp = draw_label_pill(comp, 600, 1550, "0° CLOSED BUD", border_rgb=C_GOLD, size=32)
    comp = draw_label_pill(comp, 1800, 1550, "180° FULL BLOOM", border_rgb=C_EMERALD, size=32)
    return comp


def build_callout_slide(hero_im: Image.Image) -> Image.Image:
    padded = pad_dark_velvet_4side(hero_im, top_frac=0.20, bot_frac=0.06, side_frac=0.14)
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    base = draw_header_and_pills(
        base,
        badge_text="FROM-SCRATCH CLOCKWORK CAD  •  ZERO SUPPORTS  •  ZERO SCREWS",
        title_text="MECHANICAL ANATOMY",
        sub_text="60:15:30 PLANETARY GEARS  •  51° SELF-LOCKING SCREW  •  42 FLUSH PINS",
        bottom_pills=["+2.4MM GEAR AIR GAP", "10.2MM JIG-CUT PINS", "PDF BUILD GUIDE INCLUDED"],
        top_scrim_frac=0.27,
    )
    canvas = base.convert("RGBA")
    w, h = canvas.size
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_head = load_din(31, 700, 85)
    f_sub = load_din(22, 600, 86)

    # Radially routed non-crossing callouts mapped directly to the open lotus in `04_EmberStage` padded 4-side
    callouts = [
        ("L", 0.38, (0.385, 0.425), "12 FILIGREE PETALS", "2 Tiers • >=2.05mm Veins • 0 Supports", C_EMERALD),
        ("L", 0.56, (0.435, 0.610), "1.75MM FLUSH FILAMENT PINS", "42x Pins + 3-in-1 Cut/Press Jig Included", C_GOLD),
        ("L", 0.74, (0.460, 0.760), "EXPOSED 60:15:30 GEARS", "6x Planets Spin 2x • +2.4mm Air Space", C_EMERALD),
        ("R", 0.38, (0.505, 0.515), "Ø39.4MM LED TEA-LIGHT CUP", "Fits Standard Ø38mm & Bambu KC007", C_GOLD),
        ("R", 0.56, (0.550, 0.695), "12x IDENTICAL Y-LINKAGES", "Universal 37.8mm Arms • Can't Mix Up!", C_EMERALD),
        ("R", 0.74, (0.555, 0.798), "KNURLED 180° TWIST BASE", "4 Tactile Click Detents • Hard Stops", C_GOLD),
    ]
    pill_w, pill_h = 520, 106
    for side, py_f, (tx_f, ty_f), c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.032) if side == "L" else int(w - w * 0.032 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h
        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = anchor_x + (48 if side == "L" else -48)

        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 245), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 225), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

        pd.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=(13, 17, 23, 246), outline=(*acc, 240), width=3)
        pd.text((px0 + 22, py0 + 18), c_title, font=f_head, fill=(248, 251, 255, 255))
        pd.text((px0 + 22, py0 + 60), c_sub, font=f_sub, fill=(208, 217, 228, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def build_framed_board_4x3(
    inner_im: Image.Image,
    badge: str,
    title: str,
    sub: str,
    pills: list[str],
) -> Image.Image:
    canvas = Image.new("RGB", (2400, 1800), (14, 17, 22))
    box_w, box_h = 2240, 1170
    im_r = inner_im.copy()
    im_r.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    x0 = (2400 - im_r.width) // 2
    y0 = 435 + (box_h - im_r.height) // 2
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([x0 - 6, y0 - 6, x0 + im_r.width + 6, y0 + im_r.height + 6], radius=18, outline=C_GOLD, width=4)
    canvas.paste(im_r, (x0, y0))
    return draw_header_and_pills(canvas, badge, title, sub, bottom_pills=pills, top_scrim_frac=0.25)


def build_3plate_build_slide_4x3(pei_gears: Image.Image, pei_petals: Image.Image, bmf_path: Path) -> Image.Image:
    canvas = Image.new("RGB", (2400, 1800), (13, 16, 21))
    d = ImageDraw.Draw(canvas)

    # Top row: 2 real Bambu P2S Textured PEI build-plate photos
    tl = fit_crop(pei_gears, 1085, 680, focus_xy=(0.50, 0.52))
    tr = fit_crop(pei_petals, 1085, 680, focus_xy=(0.50, 0.52))
    canvas.paste(tl, (95, 445))
    canvas.paste(tr, (1220, 445))
    d.rectangle([95, 445, 95 + 1085, 445 + 680], outline=C_EMERALD, width=4)
    d.rectangle([1220, 445, 1220 + 1085, 445 + 680], outline=C_EMERALD, width=4)

    # Bottom row: 3 native Bambu Studio .3mf plate renders extracted directly from the .3mf!
    plate_imgs = []
    with zipfile.ZipFile(bmf_path, "r") as zf:
        for pn in ("Metadata/plate_1.png", "Metadata/plate_2.png", "Metadata/plate_3.png"):
            raw_p = Image.open(io.BytesIO(zf.read(pn))).convert("RGBA")
            bg = Image.new("RGBA", raw_p.size, (28, 32, 38, 255))
            bg.alpha_composite(raw_p)
            plate_imgs.append(bg.convert("RGB"))

    pl_labels = [
        "PLATE 1: 4x CORE FRAME (0 BRIM)",
        "PLATE 2: 12x PETALS (5MM BRIM)",
        "PLATE 3: 20x SILK BRONZE GEARS & ARMS",
    ]
    f_lbl = load_din(24, 700, 86)
    pw, ph = 708, 420
    for i, (pim, lbl) in enumerate(zip(plate_imgs, pl_labels)):
        x0 = 95 + i * (pw + 43)
        y0 = 1165
        tile = fit_crop(pim, pw, ph, focus_xy=(0.50, 0.52), zoom=1.18)
        canvas.paste(tile, (x0, y0))
        d.rectangle([x0, y0, x0 + pw, y0 + ph], outline=C_GOLD, width=3)
        d.rectangle([x0, y0 + ph - 44, x0 + pw, y0 + ph], fill=(12, 16, 22))
        bb = f_lbl.getbbox(lbl)
        d.text((x0 + (pw - (bb[2] - bb[0])) // 2, y0 + ph - 36), lbl, font=f_lbl, fill=(246, 248, 252))

    canvas = draw_header_and_pills(
        canvas,
        badge_text="BAMBU STUDIO 3-PLATE .3MF INCLUDED  •  ZERO SUPPORTS  •  NO AMS NEEDED",
        title_text="3 CLEAN PLATES  •  ZERO SUPPORTS",
        sub_text="REAL P2S TEXTURED PEI PRINT PROOF + PRE-CONFIGURED 0.16MM PROFILE",
        bottom_pills=["0.16MM LAYERS • 3 WALLS", "15% GYROID • 0 SUPPORTS", "QUICK FIT-CHECK .3MF INCLUDED"],
        top_scrim_frac=0.25,
    )
    canvas = draw_label_pill(canvas, 637, 1082, "REAL PRINT: CORE & GEARS ON PEI", border_rgb=C_EMERALD, size=26)
    canvas = draw_label_pill(canvas, 1762, 1082, "REAL PRINT: 12 UPRIGHT PETALS (0 SUPPORTS)", border_rgb=C_EMERALD, size=26)
    return canvas


def build_action_gif_and_clean_mp4s(src_vid: Path, out_gif: Path, out_ig_mp4: Path, out_fb_mp4: Path) -> None:
    """Builds:
    - Seamless 4:3 (800x600, 15fps, <12MB) real-hands Twist-to-Bloom Action GIF for MakerWorld
    - Native 4:5 (1080x1350, 30fps, H.264) clean vertical video for Instagram Slide 3 / Reel
    - Clean un-annotated 16:9 (1920x1080, 30fps, H.264) action clip for Facebook/Reddit
    Source `20_Action_Demo_Handheld_Bloom_Cycle.mp4` [7.9s..17.6s] = complete Closed -> Full Glowing Bloom -> Closed cycle!
    """
    t_start = "7.90"
    t_dur = "9.60"

    # 1. MakerWorld 4:3 Action GIF (2-pass palettegen/paletteuse, snappy 1.38x speed ~6.9s full Closed->Open->Closed loop, strictly < 13.5 MB!)
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "palette.png"
        for gw, gh, gfps, gcols in ((640, 480, 11, 128), (560, 420, 10, 112), (480, 360, 10, 96)):
            vf_base = f"setpts=0.72*PTS,crop=1440:1080:(in_w-1440)/2:0,fps={gfps},scale={gw}:{gh}:flags=lanczos"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", t_start, "-t", t_dur, "-i", str(src_vid), "-vf", f"{vf_base},palettegen=max_colors={gcols}:stats_mode=diff", str(pal)],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", t_start, "-t", t_dur, "-i", str(src_vid), "-i", str(pal),
                    "-lavfi", f"{vf_base} [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                    "-loop", "0", str(out_gif),
                ],
                check=True,
                capture_output=True,
            )
            if out_gif.stat().st_size <= 13.5 * 1024 * 1024:
                break
    if out_gif.stat().st_size > 14 * 1024 * 1024:
        raise RuntimeError(f"GIF exceeded 14 MB MakerWorld cap: {out_gif.stat().st_size / 1e6:.2f} MB")

    # 2. Instagram 4:5 (1080x1350) clean vertical center-crop + smooth dark velvet top/bot letterbox-free zoom
    # Source is 1920x1080; crop central 1080x1080 square and scale/pad smoothly? Better: crop 864x1080 -> scale 1080x1350!
    # Check hands + full open lotus width in V20: lotus spans ~middle 1050px, so crop 1080x1080 + pad smooth dark velvet to 1080x1350 keeps EVERY petal tip uncut!
    vf_ig = "crop=1140:1080:(in_w-1140)/2:0,scale=1080:1024:flags=lanczos,pad=1080:1350:0:163:color=#080A0E,fps=30"
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", t_start, "-t", t_dur, "-i", str(src_vid),
            "-vf", vf_ig, "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
            str(out_ig_mp4),
        ],
        check=True,
        capture_output=True,
    )

    # 3. Facebook / Reddit clean un-annotated 1920x1080 video (muted room hum, crisp CRF 19)
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", t_start, "-t", t_dur, "-i", str(src_vid),
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
            str(out_fb_mp4),
        ],
        check=True,
        capture_output=True,
    )


def export_docx_to_pdf_via_word(docx_path: Path, pdf_path: Path) -> None:
    """Exports Word .docx to crisp PDF via Microsoft Word COM (wdFormatPDF = 17)."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    ps_cmd = (
        "$word = New-Object -ComObject Word.Application; "
        "$word.Visible = $false; "
        "$word.DisplayAlerts = 0; "
        f"$doc = $word.Documents.Open('{str(docx_path)}', $false, $true); "
        f"$doc.SaveAs2('{str(pdf_path)}', 17); "
        "$doc.Close($false); "
        "$word.Quit(); "
        "[System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Word COM PDF export failed (rc={res.returncode}): {res.stderr}")


def write_makerworld_upload_answers_docx(out_path: Path) -> None:
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_94 — MakerWorld Upload Answers (Stage 2 Ready-to-Publish)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(20, 120, 70)

    p_top = doc.add_paragraph()
    p_top.add_run(
        "STATUS: STAGE 2 COMPLETE — 100% REAL PRINT PHOTOS, ACTION GIF, ILLUSTRATED PDF BUILD GUIDE, "
        "AND NATIVE BAMBU STUDIO P2S .3MF PROFILES INCLUDED RIGHT INSIDE MakerWorld_Ready/!"
    ).bold = True

    # SECTION 1
    doc.add_heading("Section 1 — Step 1: Upload Model Files", level=2)
    s1 = [
        ("* Model Type:", " Original  (100% hand-coded parametric CAD — zero AI/Tripo meshes!)"),
        (
            "Raw Model File(s) to Drag In:",
            " Upload the 10 watertight STLs from 05_Final_STL_Under500k/ (01_Stationary_Base_Foot_x1.stl through "
            "10_Watchmakers_Filament_Pin_Jig_x1.stl), OR drag MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf directly.",
        ),
        (
            "1-Line File Note (optional):",
            " 10 watertight 2-manifold zero-support STLs: 60:15:30 planetary clockwork lotus lamp w/ 1.75mm filament pin jig.",
        ),
        ("* Does this model include a Laser & Cut model?:", " No"),
    ]
    for k, v in s1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 2
    doc.add_heading("Section 2 — Step 2: Exact File-by-File Upload Map (All Inside MakerWorld_Ready/)", level=2)
    t_map = doc.add_table(rows=1, cols=3)
    t_map.style = "Table Grid"
    for c, h in zip(t_map.rows[0].cells, ("MakerWorld Slot", "File in MakerWorld_Ready/", "Notes")):
        c.text = h
        c.paragraphs[0].runs[0].bold = True
    rows_map = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg  (OR 01b_Cover_Web_ClosedToOpen_4x3_2400x1800.jpg)", "Real lit studio print cover (01b shows Closed -> Open side-by-side!)"),
        ("App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Native vertical mobile cover (real studio print)"),
        ("* Real life photos (Upload 3-6)", "03_RealLife_1_OpenBloom_Studio_4x3.jpg\n04_RealLife_2_ClosedBud_Lit_4x3.jpg\n05_RealLife_3_Bambu_PEI_BuildPlate_Gears_4x3.jpg\n05b_RealLife_4_Bambu_PEI_BuildPlate_Petals_4x3.jpg\n05c_RealLife_5_TopDown_Mandala_Glow_4x3.jpg\n05d_RealLife_6_Cat_Inspector_Lifestyle_4x3.jpg", "100% clean un-annotated real camera photos (ZERO text/lines!)"),
        ("Model Pictures (Carousel)", "10_Gallery_5_Twist_To_Bloom_Action.gif\n06_Gallery_1_Closed_To_Open_Transform_4x3.jpg\n07_Gallery_2_Feature_Callouts_4x3.jpg\n08_Gallery_3_Internal_Cutaway_And_Engineering_4x3.jpg\n09_Gallery_4_3Plate_ZeroSupports_Build_4x3.jpg\n11_Gallery_6_Colorway_Concepts_4x3.jpg\n(+ optionally 05c_ and 05d_ Cat Inspector!)", "Put the Action GIF + Transform slide first so shoppers immediately see it bloom!"),
        ("Documentation (Assembly Guide)", "12_DOC_Kinetic_Blooming_Lotus_Build_Guide_And_BOM.pdf", "Full illustrated 6-step PDF manual w/ Step 4 alignment pro-tip & BOM"),
    ]
    for r in rows_map:
        rc = t_map.add_row().cells
        for i, val in enumerate(r):
            rc[i].text = val
            if i == 0:
                rc[i].paragraphs[0].runs[0].bold = True

    # SECTION 3
    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags, License & Exclusive Program", level=2)
    titles = [
        "Kinetic Blooming Lotus Tea Lamp - Planetary Gears",
        "Blooming Lotus LED Tea Lamp - No Screws/Supports",
        "Clockwork Blooming Lotus Lamp - 1.75mm Fil. Pins",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    pt = doc.add_paragraph()
    pt.add_run("* Model Name (Pick 1 — all strictly <= 50 characters):").bold = True
    for i, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if i == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    tags = (
        "blooming lotus, kinetic lamp, tea light, tealight, led lamp, planetary gears, clockwork, mechanical, "
        "lotus lamp, lotus flower, shadow lamp, filigree, no supports, no screws, no glue, filament pins, "
        "gear mechanism, multi part, desk lamp, night light, botanical, home decor, gift, bambu kc007, cosplaydad3d"
    )
    meta = [
        ("* Category:", " Household > Lighting  (Secondary option: Household > Home Decor)"),
        ("Tags (100% IP-safe, comma-separated):", f" {tags}"),
        (
            "* License (Standard Digital File License — all 4 radios):",
            " No  /  No  /  No  /  No  (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)",
        ),
        ("* Visibility:", " Public"),
        (
            "EXCLUSIVE MODEL PROGRAM & AIGC CHECK (100% ELIGIBLE!):",
            " Join Exclusive Model Program -> ON / CHECKED (+10%-25% bonus points, because 100% of this model is hand-coded "
            "from-scratch parametric CAD with ZERO Tripo/AI meshes in 03_Tripo_Raw_90MB/ — keep it exclusive to MakerWorld!). "
            "AI-Generated (AIGC) -> NO / UNCHECKED.",
        ),
    ]
    for k, v in meta:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 4
    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Twist the Knurled Base & Watch 12 Filigree Lotus Petals Mechanically Bloom!", level=2)
    p_lead = doc.add_paragraph(
        "ILLUSTRATED STEP-BY-STEP PDF BUILD GUIDE & BOM INCLUDED (see the Documentation section below)! "
        "This 100% mechanical, zero-support, zero-screw, zero-glue Kinetic Blooming Lotus Tea Lamp uses an exposed "
        "60:15:30 star-planetary gear train, a self-locking 2-start 51° helical elevator, and 12 double-curved filigree "
        "petals that cast botanical leaf shadows while opening from a tight Ø95 mm closed bud into a glowing Ø190.5 mm lotus flower!"
    )
    p_lead.runs[0].font.size = Pt(11)

    doc.add_heading("Key Engineering Highlights", level=3)
    bullets = [
        ("Live Exposed Planetary Clockwork (60 : 15 : 30 Teeth): ", "Twist the diamond-knurled base ring 180° counter-clockwise — all 6 exposed planet gears spin 2 full revolutions with generous +2.4 mm open air space above the teeth, driving the central sun chimney-nut 1 full revolution to lift the glowing LED chalice +10.5 mm!"),
        ("Self-Locking at Any Angle + 4 Tactile Click Detents: ", "The 2-start 51° trapezoidal lead screw holds any bloom angle rock-solid (closed bud, half-bloom tulip, or full open lotus), paired with gentle watch-bezel click detents at 0°, 60°, 120°, and 180° plus positive internal hard stops."),
        ("Zero Screws, Zero Glue — Flush 1.75 mm Filament Pin System: ", "Uses ~50 cm (< 2 g) of raw 1.75 mm filament straight off your spool! The included 3-in-1 Watchmaker's Pin Jig lets you flush-snip 42 identical 10.20 mm pins and press them 0.10 mm recessed inside sculpted bevel collars (3-point compliant crush-ribs grip cleanly with thumb pressure — no pliers or melted blobs)."),
        ("100% Support-Free Printing (3 Clean Plates, No AMS Needed): ", "Every gear bevel, 51° thread flank, crown corbel, and pointed gothic petal window prints cleanly with ZERO supports. Includes a pre-configured 3-plate Bambu Studio .3mf (plus an optional 15-minute Quick Fit-Check Sample .3mf to verify your filament's pin fit first!)."),
        ("Standard LED Tea Light Compatible (LED ONLY!): ", "Central Ø39.4 mm chalice fits standard Ø37–38 mm LED tea lights and the Bambu Lab KC007 LED Flame Tea Light Set. Use a clear-lens warm-white LED tea light for crisp botanical shadows — NEVER use an open wax flame inside 3D-printed plastic!"),
    ]
    for bk, bv in bullets:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Quick Assembly Pro-Tips (Full Illustrated Diagrams in the PDF Guide!)", level=3)
    tips = [
        ("Step 4 Gallery Alignment Tip (Important!): ", "The 6 round holes visible on top of [03] Gallery Clevis Frame are decorative viewing cutouts — NOT the shaft holes! Flip [03] upside-down to see the 6 blind D-shaped shaft sockets tucked directly under the 6 SHORT inner forks. Rotate [03] so the 6 SHORT inner forks sit directly OVER the 6 planet gear shafts and the 6 LONG outer forks drop down into the gaps BETWEEN the 6 gears!"),
        ("Install Inner Tier FIRST (Step 5 -> Step 6): ", "Pin the 6 inner Y-linkages and 6 inner petals BEFORE the 6 outer linkages and 6 outer petals so your fingers have wide-open access to every clevis! (All 12 Y-linkages are 100% identical — impossible to mix up.)"),
    ]
    for tk, tv in tips:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(tk).bold = True
        p.add_run(tv)

    doc.add_heading("Recommended Print Settings & Non-Hardware BOM", level=3)
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting / Item"
    tbl_s.rows[0].cells[1].text = "Specification"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in (
        ("Printers Supported", "Bambu Lab P1S / P2S / X1C / H2S / A1 (256x256 mm Textured PEI Plate)"),
        ("Layer Height & Walls", "0.16 mm Optimal  •  3 Wall Loops  •  15% Gyroid Infill"),
        ("Supports", "OFF — 0 Supports across all 10 STL files!"),
        ("Brim", "OFF on Plates 1 & 3; 5 mm outer-only brim pre-enabled on Plate 2 (12 upright petals)"),
        ("Hardware Required", "ZERO screws, ZERO glue — just ~50 cm of 1.75 mm PLA filament for 42x pins"),
        ("LED Tea Light (BOM)", "1x Standard Ø37-38 mm LED Tea Light or Bambu Lab KC007 (LED ONLY — no open flame!)"),
        ("Colorway Ideas", "Matte Ivory + Silk Gold/Bronze, Matte Sage Green + Silk Gold, or Ivory Cream + Rose Copper"),
    ):
        rc = tbl_s.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nPost a Make showing your filament color combo blooming on your desk — and let me know in the comments "
        "what kinetic clockwork piece I should engineer next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    boost_title = "Love Mechanical Prints? Toss This Blooming Lotus a Boost!"
    boost_msg = (
        "Months of tolerances, planetary gear math, and 3 print revisions went into making this zero-support, "
        "zero-screw lotus bloom smoothly right off the build plate. If it made you smile, a Boost fuels the next "
        "kinetic clockwork build — drop a photo of your color combo in the Makes!"
    )
    assert len(boost_title) <= 60
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run(f"Boost Title ({len(boost_title)}/60 chars): ").bold = True
    p_bt.add_run(boost_title)
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(boost_msg)

    # SECTION 5
    doc.add_heading("Section 5 — Step 3: Add Print Profile(s) (.3MF)", level=2)
    prof1 = "0.16mm 3-Plate Zero Supports (P2S/P1S/X1C/A1)"
    prof2 = "15-Min Quick Fit-Check Sample (Pin Jig + Petal)"
    assert len(prof1) <= 50 and len(prof2) <= 50
    for k, v in (
        ("Primary .3MF File:", " MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf  (right inside MakerWorld_Ready/)"),
        ("Primary Print Profile Name:", f" {prof1}   [{len(prof1)}/50 chars]"),
        ("Print Profile Cover Photo:", " 05_RealLife_3_Bambu_PEI_BuildPlate_Gears_4x3.jpg"),
        (
            "Primary Profile Description:",
            " Complete 3-plate native Bambu Studio profile (0.16mm layers, 3 walls, 15% Gyroid, 0 Supports, no AMS needed). "
            "Plate 1: 4x Botanical Core parts (no brim). Plate 2: 12x upright filigree petals with 5mm outer-only brim pre-enabled. "
            "Plate 3: 20x Silk Bronze gears, 12x identical Y-linkages & Watchmaker's 1.75mm Pin Jig.",
        ),
        ("Optional 2nd .3MF Profile:", " MW_94_v3_Quick_FitCheck_Sample.3mf  (right inside MakerWorld_Ready/)"),
        ("Optional 2nd Profile Name:", f" {prof2}   [{len(prof2)}/50 chars]"),
        ("Optional 2nd Profile Cover:", " 05b_RealLife_4_Bambu_PEI_BuildPlate_Petals_4x3.jpg"),
        (
            "Optional 2nd Profile Desc:",
            " Fast low-filament test plate (1x Pin Jig, 1x Planet Gear, 1x Y-Linkage, 1x Outer Petal w/ 5mm brim) so makers can "
            "verify filament pin-press tension on their specific spool before printing all 3 plates!",
        ),
    ):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def build_instagram_suite(
    hero_4x5: Image.Image,
    closed_4x5: Image.Image,
    hero_open_4x3: Image.Image,
    closed_lit_4x3: Image.Image,
    cutaway_4p: Image.Image,
    pei_gears: Image.Image,
    pei_petals: Image.Image,
    cat_im: Image.Image,
) -> None:
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Slide 1: Native 4:5 Hero Cover (from real EmberStage 4x5 lit bloom!)
    s1_base = fit_crop(pad_dark_velvet_4side(hero_4x5, top_frac=0.18, bot_frac=0.05, side_frac=0.04), 1440, 1800, focus_xy=(0.50, 0.50))
    s1 = draw_header_and_pills(
        s1_base,
        badge_text="ZERO SUPPORTS  •  ZERO SCREWS  •  FREE STL",
        title_text="KINETIC BLOOMING LOTUS",
        sub_text="TWIST THE BASE — WATCH 12 PETALS BLOOM!",
        bottom_pills=["60:15:30 PLANETARY GEARS", "1.75MM PINS", "PDF GUIDE"],
        top_scrim_frac=0.28,
    )
    s1.save(IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg", quality=93)

    # Slide 2: Native 4:5 Closed -> Open Vertical Split (side-padded 4:3 sources so ENTIRE closed bud & open bloom sit 100% uncut!)
    top_c = fit_crop(pad_dark_velvet_4side(closed_lit_4x3, top_frac=0.02, bot_frac=0.02, side_frac=0.34), 1340, 625, focus_xy=(0.50, 0.51), zoom=1.0)
    bot_o = fit_crop(pad_dark_velvet_4side(hero_open_4x3, top_frac=0.02, bot_frac=0.02, side_frac=0.34), 1340, 625, focus_xy=(0.50, 0.52), zoom=1.0)
    s2 = Image.new("RGB", (1440, 1800), C_VELVET)
    d2 = ImageDraw.Draw(s2)
    s2.paste(top_c, (50, 395))
    s2.paste(bot_o, (50, 1050))
    d2.rectangle([50, 395, 1390, 1020], outline=C_GOLD, width=4)
    d2.rectangle([50, 1050, 1390, 1675], outline=C_EMERALD, width=4)
    s2 = draw_header_and_pills(
        s2,
        badge_text="180° COUNTER-CLOCKWISE TWIST  •  4 CLICK DETENTS",
        title_text="CLOSED BUD -> FULL BLOOM",
        sub_text="SELF-LOCKING 51° LEAD SCREW HOLDS ANY POSE!",
        bottom_pills=["Ø95MM CLOSED", "Ø190.5MM FULL BLOOM", "FITS Ø38MM LED"],
        top_scrim_frac=0.23,
    )
    s2 = draw_label_pill(s2, 235, 445, "0° CLOSED BUD", border_rgb=C_GOLD, size=26)
    s2 = draw_label_pill(s2, 245, 1100, "180° OPEN BLOOM", border_rgb=C_EMERALD, size=26)
    s2.save(IG_DIR / "02_IG_Closed_To_Open_Split_4x5_1440x1800.jpg", quality=93)

    # Slide 4 (Slide 3 is the 1080x1350 action MP4!): Internal Clockwork Cutaway
    s4 = Image.new("RGB", (1440, 1800), (13, 16, 21))
    d4 = ImageDraw.Draw(s4)
    cut_r = cutaway_4p.copy()
    cut_r.thumbnail((1350, 1180), Image.Resampling.LANCZOS)
    x4 = (1440 - cut_r.width) // 2
    y4 = 420 + (1180 - cut_r.height) // 2
    d4.rounded_rectangle([x4 - 5, y4 - 5, x4 + cut_r.width + 5, y4 + cut_r.height + 5], radius=16, outline=C_GOLD, width=4)
    s4.paste(cut_r, (x4, y4))
    s4 = draw_header_and_pills(
        s4,
        badge_text="REAL CLOCKWORK MECHANICS  •  NO HARDWARE STORE RUN",
        title_text="INSIDE THE MECHANISM",
        sub_text="EXPOSED PLANETARY GEARS + 1.75MM FLUSH FILAMENT PINS",
        bottom_pills=["+2.4MM GEAR CLEARANCE", "3-IN-1 PIN JIG", "NO GLUE OR SCREWS"],
        top_scrim_frac=0.23,
    )
    s4.save(IG_DIR / "04_IG_Internal_Clockwork_Cutaway_4x5_1440x1800.jpg", quality=93)

    # Slide 5: Real Bambu PEI Build Plates + Cat Inspector Bento (side-pad cat shot slightly so BOTH ears & full glowing lotus fit uncut!)
    s5 = Image.new("RGB", (1440, 1800), (13, 16, 21))
    d5 = ImageDraw.Draw(s5)
    t_top = fit_crop(pad_dark_velvet_4side(cat_im, top_frac=0.0, bot_frac=0.0, side_frac=0.26, bg_rgb=(13, 16, 21)), 1340, 660, focus_xy=(0.50, 0.51), zoom=1.0)
    t_bl = fit_crop(pei_gears, 655, 560, focus_xy=(0.50, 0.52))
    t_br = fit_crop(pei_petals, 655, 560, focus_xy=(0.50, 0.52))
    s5.paste(t_top, (50, 395))
    s5.paste(t_bl, (50, 1085))
    s5.paste(t_br, (735, 1085))
    d5.rectangle([50, 395, 1390, 1055], outline=C_GOLD, width=4)
    d5.rectangle([50, 1085, 705, 1645], outline=C_EMERALD, width=4)
    d5.rectangle([735, 1085, 1390, 1645], outline=C_EMERALD, width=4)
    s5 = draw_header_and_pills(
        s5,
        badge_text="QUALITY INSPECTOR APPROVED  •  0 SUPPORTS ON EVERY PLATE",
        title_text="PRINTS CLEAN ON 3 PLATES",
        sub_text="REAL BAMBU P2S PEI PRINTS  •  ILLUSTRATED PDF GUIDE INCLUDED",
        bottom_pills=["0.16MM LAYERS", "NO AMS NEEDED", "QUICK FIT-CHECK .3MF"],
        top_scrim_frac=0.23,
    )
    s5 = draw_label_pill(s5, 377, 1605, "CORE & GEARS PLATE", border_rgb=C_EMERALD, size=24)
    s5 = draw_label_pill(s5, 1062, 1605, "12 UPRIGHT PETALS (0 SUPPORTS)", border_rgb=C_EMERALD, size=24)
    s5.save(IG_DIR / "05_IG_ZeroSupports_BuildPlates_And_Cat_4x5_1440x1800.jpg", quality=93)

    # Slide 6: MakerWorld Download CTA End-Card
    s6_bg = fit_crop(pad_dark_velvet_4side(hero_4x5, top_frac=0.14, bot_frac=0.14), 1440, 1800, focus_xy=(0.50, 0.50))
    arr6 = np.asarray(s6_bg, dtype=np.float32) * 0.34
    s6 = Image.fromarray(arr6.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)).convert("RGBA")
    ov = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Center glowing card
    od.rounded_rectangle([95, 220, 1345, 1580], radius=42, fill=(11, 16, 22, 232), outline=(*C_EMERALD, 240), width=5)

    def center_txt(y: int, txt: str, sz: int, fill: tuple[int, int, int, int], wgt: int = 700, wd: int = 84) -> int:
        f = load_din(sz, wgt, wd)
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        od.text(((1440 - tw) // 2 - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return y + th

    # Top pill inside card
    f_b = load_din(36, 700, 86)
    btxt = "FREE DOWNLOAD ON MAKERWORLD"
    bb = f_b.getbbox(btxt)
    bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 28
    od.rounded_rectangle([(1440 - bw) // 2, 290, (1440 + bw) // 2, 290 + bh], radius=bh // 2, fill=(*C_EMERALD, 255))
    od.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], 290 + 14 - bb[1]), btxt, font=f_b, fill=(7, 24, 15, 255))

    y = center_txt(415, "PRINT YOUR OWN", 86, (250, 252, 255, 255))
    y = center_txt(y + 18, "BLOOMING LOTUS!", 126, (*C_GOLD, 255))

    # Centered clean hero inset thumbnail inside CTA card
    thumb = fit_crop(hero_4x5, 580, 480, focus_xy=(0.50, 0.52), zoom=1.08)
    s6_rgb = Image.alpha_composite(s6, ov).convert("RGB")
    s6_rgb.paste(thumb, ((1440 - 580) // 2, 685))
    d6 = ImageDraw.Draw(s6_rgb)
    d6.rounded_rectangle([(1440 - 580) // 2 - 4, 681, (1440 + 580) // 2 + 4, 685 + 484], radius=16, outline=C_GOLD, width=4)

    s6_final = s6_rgb.convert("RGBA")
    ov2 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od2 = ImageDraw.Draw(ov2)

    def center_txt2(y0: int, txt: str, sz: int, fill: tuple[int, int, int, int]) -> int:
        f = load_din(sz, 700, 85)
        bb2 = f.getbbox(txt)
        tw, th = bb2[2] - bb2[0], bb2[3] - bb2[1]
        od2.text(((1440 - tw) // 2 - bb2[0], y0 - bb2[1]), txt, font=f, fill=fill)
        return y0 + th

    y2 = center_txt2(1215, 'COMMENT "LOTUS" OR TAP LINK IN BIO', 52, (250, 252, 255, 255))
    y2 = center_txt2(y2 + 24, "3-PLATE BAMBU .3MF  •  10 STLS  •  PDF BUILD GUIDE", 38, (*C_EMERALD, 255))
    y2 = center_txt2(y2 + 28, "NO SUPPORTS  •  NO SCREWS  •  NO GLUE  •  Ø38MM LED", 34, (*C_GOLD, 255))
    center_txt2(1475, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    Image.alpha_composite(s6_final, ov2).convert("RGB").save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=93)

    # Instagram Instructions Word Doc
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    h1 = doc.add_heading("MW_94 — Instagram 4:5 Carousel, Reel & Meta Ad Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical carousel files (5x 1440x1800 JPGs + 1x 1080x1350 real-hands Twist-to-Bloom MP4) "
        "are right inside Instagram_Ready/ in exact swipe order (pro tip: also post Slide 3 standalone as a Reel!):"
    ).bold = True

    for s in (
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Real lit glowing lotus open bloom scroll-stopper cover)",
        "02_IG_Closed_To_Open_Split_4x5_1440x1800.jpg  (Slide 2 — 0° Closed Bud -> 180° Glowing Open Bloom transformation)",
        "03_IG_Twist_To_Bloom_Action_4x5_1080x1350.mp4  (Slide 3 — 9.6s real-hands smooth bloom & close loop!)",
        "04_IG_Internal_Clockwork_Cutaway_4x5_1440x1800.jpg  (Slide 4 — Internal 60:15:30 gears, 51° screw & 1.75mm pin jig)",
        "05_IG_ZeroSupports_BuildPlates_And_Cat_4x5_1440x1800.jpg  (Slide 5 — Real Bambu P2S PEI plates + Cat Inspector!)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA end-card)",
    ):
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Twist the knurled base 180° and watch 12 filigree lotus petals bloom open around a glowing LED tea light — "
        "with ZERO screws, ZERO glue, and ZERO supports! 🪷⚙️✨\n\n"
        "Swipe to Slide 3 to see the 60:15:30 planetary gear train and 51° self-locking elevator bloom in real time! "
        "Every hinge runs on flush-recessed 1.75 mm filament pins cut with the included 3-in-1 Watchmaker's Pin Jig, "
        "and the whole kit comes with a 3-plate Bambu Studio .3mf + illustrated step-by-step PDF build guide.\n\n"
        "💬 Comment LOTUS (or tap the link in bio @cosplaydad3d) for the free MakerWorld download — mobile tip: "
        "tap Collect / Save on MakerWorld so it's waiting in Bambu Studio on your PC!\n\n"
        "What filament combo would you print this in? Matte Sage + Silk Gold, or Ivory + Rose Copper? 👇\n\n"
        "#3dprinting #bambulab #makerworld #kineticart #3dprintedlamp #planetarygears #lotuslamp #clockwork "
        "#functional3dprint #bambup2s #maker #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Story Sticker, Comment-to-DM & $5/Day Desktop Meta Ads Targeting", level=2)
    for k, v in (
        ("Comment-to-DM / ManyChat Keyword:", " LOTUS  (Reply with live MakerWorld link after running stamp_makerworld_url.py + remind mobile users to tap Collect/Save!)"),
        ("Story Link Sticker:", " Share 03_IG_Twist_To_Bloom_Action_4x5_1080x1350.mp4 to Stories with link sticker 'FREE BLOOMING LOTUS STL 🪷⚙️'."),
        (
            "Desktop Meta Ads Manager ($5/day — never iOS Boost!):",
            " Narrowed AND targeting: Interest Layer 1 = (3D Printing OR Bambu Lab)  AND  "
            "Interest Layer 2 = (Kinetic Art, Mechanical Engineering, Home Decor, DIY Crafts, or Desk Setup). Ages 21-60, US/CA/UK/EU/AU.",
        ),
    ):
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")


def build_qa_proof_sheets() -> list[Path]:
    scratch = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\cdcf42c7-8b2c-49ef-9478-f87db77dba7a\scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    out_sheets = []

    # Sheet 1: MakerWorld_Ready Covers & Annotated Gallery Slides (1280px wide)
    mw_files = [
        MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg",
        MW_DIR / "01b_Cover_Web_ClosedToOpen_4x3_2400x1800.jpg",
        MW_DIR / "02_Cover_App_3x4_1800x2400.jpg",
        MW_DIR / "06_Gallery_1_Closed_To_Open_Transform_4x3.jpg",
        MW_DIR / "07_Gallery_2_Feature_Callouts_4x3.jpg",
        MW_DIR / "08_Gallery_3_Internal_Cutaway_And_Engineering_4x3.jpg",
        MW_DIR / "09_Gallery_4_3Plate_ZeroSupports_Build_4x3.jpg",
        MW_DIR / "11_Gallery_6_Colorway_Concepts_4x3.jpg",
    ]
    cols, cw, ch, bar = 2, 624, 468, 26
    rows = (len(mw_files) + 1) // 2
    s1 = Image.new("RGB", (1280, rows * (ch + bar) + 16), (18, 20, 24))
    d1 = ImageDraw.Draw(s1)
    for i, fp in enumerate(mw_files):
        r, c = divmod(i, cols)
        x0 = 10 + c * (cw + 12)
        y0 = 10 + r * (ch + bar)
        d1.rectangle([x0, y0, x0 + cw, y0 + bar], fill=(28, 48, 34))
        d1.text((x0 + 8, y0 + 6), fp.name, fill=(244, 244, 238))
        im = Image.open(fp).convert("RGB")
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        s1.paste(im, (x0 + (cw - im.width) // 2, y0 + bar + (ch - im.height) // 2))
    p1 = scratch / "MW_94_QA_MakerWorld_Covers_And_Gallery_1280.jpg"
    s1.save(p1, quality=88)
    out_sheets.append(p1)

    # Sheet 2: Instagram_Ready 5 JPG Slides + 3 RealLife/FB Clean Photos + 3 Action GIF keyframes
    ig_files = [
        IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg",
        IG_DIR / "02_IG_Closed_To_Open_Split_4x5_1440x1800.jpg",
        IG_DIR / "04_IG_Internal_Clockwork_Cutaway_4x5_1440x1800.jpg",
        IG_DIR / "05_IG_ZeroSupports_BuildPlates_And_Cat_4x5_1440x1800.jpg",
        IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg",
        MW_DIR / "03_RealLife_1_OpenBloom_Studio_4x3.jpg",
        MW_DIR / "04_RealLife_2_ClosedBud_Lit_4x3.jpg",
        MW_DIR / "05_RealLife_3_Bambu_PEI_BuildPlate_Gears_4x3.jpg",
    ]
    s2 = Image.new("RGB", (1280, 2 * (460 + 26) + 20), (18, 20, 24))
    d2 = ImageDraw.Draw(s2)
    cw2, ch2 = 308, 456
    for i, fp in enumerate(ig_files):
        r, c = divmod(i, 4)
        x0 = 10 + c * (cw2 + 9)
        y0 = 10 + r * (ch2 + 26)
        d2.rectangle([x0, y0, x0 + cw2, y0 + 24], fill=(42, 30, 50) if i < 5 else (28, 48, 34))
        d2.text((x0 + 6, y0 + 5), fp.name[:38], fill=(244, 244, 238))
        im = Image.open(fp).convert("RGB")
        im.thumbnail((cw2, ch2), Image.Resampling.LANCZOS)
        s2.paste(im, (x0 + (cw2 - im.width) // 2, y0 + 24 + (ch2 - im.height) // 2))
    p2 = scratch / "MW_94_QA_Instagram_And_RealLife_1280.jpg"
    s2.save(p2, quality=88)
    out_sheets.append(p2)
    return out_sheets


def main() -> int:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Rebuild updated v3 Word Assembly Guide (with Step 4 alignment pro-tip!) & export PDF to MakerWorld_Ready/
    print("[1/6] Rebuilding v3 Illustrated Word Assembly Guide + exporting PDF via Word COM...")
    subprocess.run([sys.executable, str(SCRIPT_DIR / "build_mw94_assembly_guide_docx.py")], check=True)
    src_docx = PROJ_DIR / "04_Blender_Working" / "MW_94_v3_Kinetic_Blooming_Lotus_Assembly_Guide_Latest.docx"
    out_pdf = MW_DIR / "12_DOC_Kinetic_Blooming_Lotus_Build_Guide_And_BOM.pdf"
    export_docx_to_pdf_via_word(src_docx, out_pdf)
    print(f"      Exported PDF: {out_pdf.name} ({out_pdf.stat().st_size // 1024} KB)")

    # 2. Load & lightly zero-halo polish top real print photos
    print("[2/6] Building MakerWorld_Ready/ covers, real-life photos & gallery infographics...")
    hero_open = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "04_EmberStage_Shot04_Open_Lit_175deg_sculpted_3_4_4x3_2400x1800.jpg")))
    alt_open = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "02_EmberStage_Shot02_Open_Lit_0deg_moonlight_rim_4x3_2400x1800.jpg")))
    closed_lit = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "08_EmberStage_Shot08_ClosedBud_Lit_0deg_warm_glow_4x3_2400x1800.jpg")))
    top_lit = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "12_Studio_Lit_TopDown_Bloom_Hero_4x3.jpg")), darken_bg=False)
    pei_gears = ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "17_BuildPlate_Planetary_Gears_Kit_4x3.jpg")).convert("RGB")
    pei_petals = ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "16_BuildPlate_Upright_Filigree_Petals_4x3.jpg")).convert("RGB")
    cat_im = ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "18_Lifestyle_Studio_Cat_Inspector_4x3.jpg")).convert("RGB")
    hero_4x5 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(IG_SRC_DIR / "04_EmberStage_Shot04_Open_Lit_175deg_sculpted_3_4_4x5_1440x1800.jpg")))
    closed_4x5 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(IG_SRC_DIR / "08_EmberStage_Shot08_ClosedBud_Lit_0deg_warm_glow_4x5_1440x1800.jpg")))
    cutaway_4p = Image.open(CONCEPT_DIR / "MW_94_Engineering_Cutaway_4Panel.jpg").convert("RGB")
    concept_hero = Image.open(CONCEPT_DIR / "MW_94_Hero_Studio_Scene.jpg").convert("RGB")

    # 01_Cover_Web_4x3_2400x1800.jpg
    c_web_base = fit_crop(pad_dark_velvet_4side(hero_open, top_frac=0.22, bot_frac=0.04, side_frac=0.05), 2400, 1800, focus_xy=(0.50, 0.50))
    c_web = draw_header_and_pills(
        c_web_base,
        badge_text="ZERO SUPPORTS  •  NO SCREWS  •  PDF BUILD GUIDE INCLUDED",
        title_text="KINETIC BLOOMING LOTUS",
        sub_text="TWIST-TO-BLOOM PLANETARY GEARS  •  1.75MM FILAMENT PINS",
        bottom_pills=["60:15:30 GEARS", "4 CLICK DETENTS", "FITS Ø38MM LED"],
        top_scrim_frac=0.28,
    )
    c_web.save(MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg", quality=93)

    # 01b_Cover_Web_ClosedToOpen_4x3_2400x1800.jpg (Alternate 100% real-print transformation cover!)
    c_web_b = build_split_closed_open_4x3(
        closed_lit,
        hero_open,
        badge="ZERO SUPPORTS  •  NO SCREWS  •  PDF BUILD GUIDE INCLUDED",
        title="KINETIC BLOOMING LOTUS",
        sub="TWIST BASE 180° TO BLOOM  •  EXPOSED PLANETARY GEARS",
        pills=["60:15:30 GEARS", "1.75MM FLUSH PINS", "FITS Ø38MM LED"],
    )
    c_web_b.save(MW_DIR / "01b_Cover_Web_ClosedToOpen_4x3_2400x1800.jpg", quality=93)

    # 02_Cover_App_3x4_1800x2400.jpg
    c_app_base = fit_crop(pad_dark_velvet_4side(hero_4x5, top_frac=0.24, bot_frac=0.08, side_frac=0.06), 1800, 2400, focus_xy=(0.50, 0.50))
    c_app = draw_header_and_pills(
        c_app_base,
        badge_text="ZERO SUPPORTS  •  NO SCREWS  •  PDF GUIDE",
        title_text="BLOOMING LOTUS",
        sub_text="PLANETARY GEARS  •  1.75MM PINS",
        bottom_pills=["60:15:30 GEARS", "4 DETENTS", "Ø38MM LED"],
        top_scrim_frac=0.28,
    )
    c_app.save(MW_DIR / "02_Cover_App_3x4_1800x2400.jpg", quality=93)

    # 03_..05d Clean Un-Annotated Real-Life Photos (ZERO text, ZERO lines, ZERO bg swaps!)
    fit_crop(alt_open, 2400, 1800).save(MW_DIR / "03_RealLife_1_OpenBloom_Studio_4x3.jpg", quality=94)
    fit_crop(closed_lit, 2400, 1800).save(MW_DIR / "04_RealLife_2_ClosedBud_Lit_4x3.jpg", quality=94)
    fit_crop(pei_gears, 2400, 1800).save(MW_DIR / "05_RealLife_3_Bambu_PEI_BuildPlate_Gears_4x3.jpg", quality=94)
    fit_crop(pei_petals, 2400, 1800).save(MW_DIR / "05b_RealLife_4_Bambu_PEI_BuildPlate_Petals_4x3.jpg", quality=94)
    fit_crop(top_lit, 2400, 1800).save(MW_DIR / "05c_RealLife_5_TopDown_Mandala_Glow_4x3.jpg", quality=94)
    fit_crop(cat_im, 2400, 1800).save(MW_DIR / "05d_RealLife_6_Cat_Inspector_Lifestyle_4x3.jpg", quality=94)

    # 06_..11 Gallery Story Slides
    g1 = build_split_closed_open_4x3(
        closed_lit,
        hero_open,
        badge="180° COUNTER-CLOCKWISE TWIST  •  SELF-LOCKING AT ANY ANGLE",
        title="CLOSED BUD  <->  FULL BLOOM",
        sub="2-START 51° LEAD SCREW ELEVATES THE GLOWING LED CHALICE +10.5MM",
        pills=["Ø94.8MM CLOSED BUD", "Ø190.5MM OPEN BLOOM", "4 WATCH-BEZEL DETENTS"],
    )
    g1.save(MW_DIR / "06_Gallery_1_Closed_To_Open_Transform_4x3.jpg", quality=93)

    g2 = build_callout_slide(hero_open)
    g2.save(MW_DIR / "07_Gallery_2_Feature_Callouts_4x3.jpg", quality=93)

    g3 = build_framed_board_4x3(
        cutaway_4p,
        badge="HOROLOGICAL CLEARANCES  •  ZERO RUBBING  •  28MM FOUNDRY SHIELD",
        title="INTERNAL CLOCKWORK CUTAWAY",
        sub="+2.4 TO 4.0MM GEAR AIR SPACE  •  51° 2-START SCREW  •  BALANCED PETALS",
        pills=["151MM³ FULL-BLOOM LOCK", "+1.19MM THRUST LAND", "42/42 CLEAR PIN CORRIDORS"],
    )
    g3.save(MW_DIR / "08_Gallery_3_Internal_Cutaway_And_Engineering_4x3.jpg", quality=93)

    main_3mf = BMF_DIR / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
    fit_3mf = BMF_DIR / "MW_94_v3_Quick_FitCheck_Sample.3mf"
    g4 = build_3plate_build_slide_4x3(pei_gears, pei_petals, main_3mf)
    g4.save(MW_DIR / "09_Gallery_4_3Plate_ZeroSupports_Build_4x3.jpg", quality=93)

    g6 = build_framed_board_4x3(
        concept_hero,
        badge="TWO-COLOR NO-AMS PRINT  •  ZERO PAINTING REQUIRED",
        title="FILAMENT COLORWAY IDEAS",
        sub="MATTE SAGE + SILK GOLD  •  MATTE IVORY + SILK ROSE COPPER",
        pills=["PRINT BODY ON PLATES 1-2", "PRINT HARDWARE ON PLATE 3", "CLEAR LED = CRISP SHADOWS"],
    )
    g6.save(MW_DIR / "11_Gallery_6_Colorway_Concepts_4x3.jpg", quality=93)

    # Copy both verified native Bambu Studio .3mf profiles right into MakerWorld_Ready/
    shutil.copy2(main_3mf, MW_DIR / main_3mf.name)
    shutil.copy2(fit_3mf, MW_DIR / fit_3mf.name)

    # 3. Build Seamless Action GIF + Clean IG & FB MP4s
    print("[3/6] Encoding seamless Twist-to-Bloom Action GIF (<14MB) + clean IG 4:5 & FB MP4s...")
    src_action = PHOTOS_DIR / "20_Action_Demo_Handheld_Bloom_Cycle.mp4"
    out_gif = MW_DIR / "10_Gallery_5_Twist_To_Bloom_Action.gif"
    out_ig_mp4 = IG_DIR / "03_IG_Twist_To_Bloom_Action_4x5_1080x1350.mp4"
    tmp_fb_mp4 = PROJ_DIR / "04_Blender_Working" / "_tmp_fb_clean_bloom.mp4"
    build_action_gif_and_clean_mp4s(src_action, out_gif, out_ig_mp4, tmp_fb_mp4)
    print(f"      GIF={out_gif.stat().st_size / 1e6:.2f} MB | IG_MP4={out_ig_mp4.stat().st_size / 1e6:.2f} MB")

    # 4. Write 00_MAKERWORLD_UPLOAD_ANSWERS.docx & Instagram_Ready/
    print("[4/6] Writing 00_MAKERWORLD_UPLOAD_ANSWERS.docx & Instagram_Ready/ 4:5 suite...")
    write_makerworld_upload_answers_docx(MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    build_instagram_suite(hero_4x5, closed_4x5, hero_open, closed_lit, cutaway_4p, pei_gears, pei_petals, cat_im)

    # 5. Build Facebook_And_Community_Ready/ via official repo script + replace Slot 04 video with our clean real-hands Twist-to-Bloom clip!
    print("[5/6] Running build_facebook_community_ready.py MW_94 --archetype utility_parametric...")
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_94", "--archetype", "utility_parametric"],
        check=True,
    )
    # Use the clean real-hands Twist-to-Bloom bloom/close cycle as 04_FB_Clean_Video.mp4 (and clean temp)
    shutil.copy2(tmp_fb_mp4, FB_DIR / "04_FB_Clean_Video.mp4")
    if tmp_fb_mp4.exists():
        tmp_fb_mp4.unlink()

    # 6. Build compact 1280px QA proof sheets
    print("[6/6] Building 1280px QA proof sheets...")
    sheets = build_qa_proof_sheets()
    for sp in sheets:
        print(f"      QA Sheet: {sp} ({sp.stat().st_size // 1024} KB)")

    print("[DONE] Complete Stage-2 Three-Folder MakerWorld / Instagram / Facebook package built for MW_94!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
