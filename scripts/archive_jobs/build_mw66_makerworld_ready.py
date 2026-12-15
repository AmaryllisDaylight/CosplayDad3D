#!/usr/bin/env python3
"""
Builds the complete Stage-2 Three-Folder Distribution Package for
`MW_66_Lumine_Inteyvat_Hair_Flowers`:
  1. `MakerWorld_Ready/`           — Single flat numbered folder:
                                     00_MAKERWORLD_UPLOAD_ANSWERS.docx (strictly <=50-char titles,
                                     IP-safe tags, AIGC=Yes / Exclusive=OFF guardrail, both .3mf profiles),
                                     01_ / 01b_ / 02_ / 02b_ Covers,
                                     03_..05b_ Clean Un-Annotated Real-Life Photos (ZERO text/lines),
                                     06_..10_ Annotated 2400x1800 4:3 Gallery Story Slides,
                                     11_ Seamless Rule-D Optical-Flow Front Show-Face Pendulum GIF (<13.5MB),
                                     12_DOC_Lumine_Wig_Attachment_And_Print_Guide.pdf,
                                     plus both verified Bambu .3mf profiles & 3 engineered STLs.
  2. `Instagram_Ready/`            — Native 1440x1800 4:5 vertical carousel slides + 1080x1350 Rule-D
                                     pendulum MP4 + 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx.
  3. `Facebook_And_Community_Ready/` — Built via `scripts/build_facebook_community_ready.py MW_66 --archetype cosplay_led`
                                     with strictly clean un-annotated real-print photos + clean text-free
                                     Rule-D front show-face pendulum MP4 (0% black prop block!).
"""

from __future__ import annotations

import argparse
import io
import math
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
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_66_Lumine_Inteyvat_Hair_Flowers"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
DOCS_DIR = PROJ_DIR / "08_Build_Guide"
GUIDE_IMGS_DIR = DOCS_DIR / "Guide_Illustrations"
VERIFY_DIR = PROJ_DIR / "04_Blender_Working" / "_mw66_verify_panels"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
IG_SRC_DIR = IG_DIR / "_EmberStage_4x5_Sources"
FB_DIR = PROJ_DIR / "Facebook_And_Community_Ready"
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Brand Palette (MakerWorld Emerald + Khaenri'ah Sky Blue + Warm Stamen Gold + Obsidian Velvet)
C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_SKY = (123, 196, 242)
C_INDIGO = (92, 134, 214)
C_VELVET = (8, 10, 14)
C_CARD = (14, 19, 27)


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def zero_halo_studio_polish(
    im: Image.Image,
    darken_bg: bool = True,
    clean_ul_cord: bool = True,
    sharpen: bool = True,
) -> Image.Image:
    """Continuous per-pixel luminance-curve studio grading (ZERO dilated masks -> ZERO halos!).
    Also gently blends out the faint diagonal dark USB cord in the far upper-left dark corner
    strictly outside the circular turntable and white 3D prints."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w = arr.shape[:2]
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    if clean_ul_cord:
        # Soft corner mask strictly in upper-left dark corner (100% outside turntable rim & white prints!)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = xx / float(w)
        v = yy / float(h)
        # Diagonal region strictly above/left of the circular turntable rim (safe margin from flower at u>=0.26, v>=0.26)
        d_ul = np.clip((0.46 - (u + 0.85 * v)) / 0.08, 0.0, 1.0) * np.clip((0.25 - u) / 0.04, 0.0, 1.0) * np.clip((0.36 - v) / 0.04, 0.0, 1.0)
        d_ul = d_ul * d_ul * (3.0 - 2.0 * d_ul)
        # Suppress bright specular hairlines along the black studio USB cable strictly inside that empty top-left corner
        dim_w = np.clip((215.0 - lum) / 45.0, 0.0, 1.0)
        cord_w = d_ul * dim_w
        obsidian = np.array([[[7.0, 9.0, 13.0]]], dtype=np.float32)
        arr = arr * (1.0 - 0.96 * cord_w[..., None]) + obsidian * (0.96 * cord_w[..., None])
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    if darken_bg:
        # Smooth continuous obsidian pull only on dark backdrop pixels (lum < 54)
        bg_w = np.clip((54.0 - lum) / 34.0, 0.0, 1.0)
        bg_w = bg_w * bg_w * (3.0 - 2.0 * bg_w)
        # Preserve warm gold or cool blue/teal studio rim accents
        chroma = np.abs(arr[..., 0] - arr[..., 2])
        accent = np.clip((chroma - 20.0) / 24.0, 0.0, 1.0)
        bg_w = bg_w * (1.0 - 0.65 * accent)
        target_bg = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
        arr = arr * (1.0 - 0.50 * bg_w[..., None]) + target_bg * (0.50 * bg_w[..., None])

    # Gentle highlight roll-off above lum=226 to keep matte-white petal bevels crisp
    hi = np.clip((lum - 226.0) / 29.0, 0.0, 1.0)
    arr = arr - hi[..., None] * 5.0

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.05)
    out = ImageEnhance.Color(out).enhance(1.04)
    if sharpen:
        out = out.filter(ImageFilter.UnsharpMask(radius=1.15, percent=36, threshold=3))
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
    top_frac: float = 0.14,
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
        band = max(18, int(h * 0.075))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(18, int(h * 0.075))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy] = bg * (1.0 - t) + arr[pt + h - 1 - dy] * t
    if ps > 0:
        band_x = max(18, int(w * 0.065))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            arr[:, ps + w - 1 - dx] = bg * (1.0 - t) + arr[:, ps + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def extend_vanity_vertical(im: Image.Image, top_frac: float = 0.24, bot_frac: float = 0.16) -> Image.Image:
    """Seamlessly extends the dark espresso top backdrop upward and gently mirrors/vignettes the walnut wood bottom
    so 3:4 App Cover and 4:5 Instagram Hero fit 100% of the flower, magnet bar, AND hair fork with zero clipping!"""
    w, h = im.size
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    # Sample top wall median RGB from top 4% strip
    top_rgb = np.median(arr[: max(8, int(h * 0.04)), :, :], axis=(0, 1))
    pt = int(round(h * top_frac))
    pb = int(round(h * bot_frac))

    out = np.zeros((h + pt + pb, w, 3), dtype=np.float32)
    out[:pt] = top_rgb[None, None, :]
    out[pt : pt + h] = arr

    # Smooth feather into top wall
    if pt > 0:
        band = max(16, int(h * 0.05))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            out[pt + dy] = top_rgb * (1.0 - t) + out[pt + dy] * t

    # Seamless pure walnut-wood tabletop extension at bottom (strictly sampling bottom 12.5% BELOW the magnet bar!)
    if pb > 0:
        clean_band = max(24, int(round(h * 0.125)))  # strictly pure wood below y = 0.875 (zero magnet bar ghosting!)
        wood_src = arr[h - clean_band : h]
        # Ping-pong tile the pure wood grain strip smoothly without repeating any print object
        ext_rows = []
        flipped = True
        rem = pb
        while rem > 0:
            chunk = wood_src[::-1] if flipped else wood_src
            take = min(rem, chunk.shape[0])
            ext_rows.append(chunk[:take])
            rem -= take
            flipped = not flipped
        src_strip = np.concatenate(ext_rows, axis=0).copy()
        yy = np.linspace(0.0, 1.0, pb, dtype=np.float32)[:, None, None]
        dark_walnut = np.array([[[14.0, 10.0, 7.0]]], dtype=np.float32)
        src_strip = src_strip * (1.0 - 0.62 * (yy ** 1.15)) + dark_walnut * (0.62 * (yy ** 1.15))
        out[pt + h :] = src_strip

    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac: float = 0.29, opacity: float = 0.90) -> Image.Image:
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

    badge_sz = 39 if not portrait else 33
    title_sz = 142 if not portrait else 108
    sub_sz = 56 if not portrait else 43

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
        p_sz = 31 if not portrait else 25
        f_p = load_din(p_sz, 700, 86)
        gap = 16 if not portrait else 12
        bpad_x, bpad_y = (22, 11) if not portrait else (17, 9)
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
    size: int = 30,
) -> Image.Image:
    base = im.convert("RGBA")
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 22, 10
    pw, ph = tw + 2 * px, th + 2 * py
    x0, y0 = cx - pw // 2, cy - ph // 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(11, 15, 21, 238), outline=(*border_rgb, 240), width=3)
    d.text((x0 + px - bb[0], y0 + py - bb[1]), text, font=f, fill=(248, 250, 255, 255))
    return Image.alpha_composite(base, ov).convert("RGB")


def build_callout_slide(hero_im: Image.Image) -> Image.Image:
    """Two-pass non-crossing radial callout diagram anchored on the real studio Hero photo."""
    padded = pad_dark_velvet_4side(hero_im, top_frac=0.18, bot_frac=0.06, side_frac=0.14)
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    base = draw_header_and_pills(
        base,
        badge_text="ENGINEERED FOR REAL COSPLAY WIGS  •  5-IN-1 MOUNT  •  ONLY ~23.5G",
        title_text="5-IN-1 COSPLAY HARDWARE ANATOMY",
        sub_text="MAGNETIC WIG BAR  •  CLICK-IN PRINTED HAIR FORK  •  OPTIONAL 4-COLOR AMS",
        bottom_pills=["FACE-UP 0-MARK FRONT", "Ø10MM OR Ø6MM MAGNETS", "4-PAGE PDF GUIDE INCLUDED"],
        top_scrim_frac=0.27,
    )
    canvas = base.convert("RGBA")
    w, h = canvas.size
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_head = load_din(30, 700, 85)
    f_sub = load_din(22, 600, 86)

    # Pixel-verified coordinates from mw66_callout_grid_probe.jpg — ZERO crossing lines!
    # Tuple: (side, pill_y_frac, target_xy_frac, elbow_x_override_frac, title, subtitle, accent_rgb)
    callouts = [
        ("L", 0.37, (0.382, 0.385), None, "FACE-UP SILKY PETALS", "Supports stay strictly on hidden back!", C_EMERALD),
        ("L", 0.55, (0.430, 0.492), None, "OPTIONAL 4-COLOR AMS", "Pre-split petals, stamens & sepals", C_SKY),
        ("L", 0.76, (0.318, 0.742), None, "UNDER-WIG MAGNET BAR", "32mm anti-spin • Fits Ø10mm or Ø6mm", C_GOLD),
        ("R", 0.37, (0.598, 0.388), None, "TRUE COSPLAY SCALE", "112×87×45mm twin bloom • ~23.5g!", C_GOLD),
        ("R", 0.55, (0.715, 0.525), None, "PRINTED CLICK-IN FORK", "Snaps into rear tunnel • 0 metal parts!", C_EMERALD),
        ("R", 0.77, (0.568, 0.628), 0.655, "HIDDEN 5-IN-1 REAR SPINE", "Magnets, Fork, Clip OR Sew-In Eyelets", C_SKY),
    ]
    pill_w, pill_h = 515, 106
    for side, py_f, (tx_f, ty_f), elbow_override, c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.028) if side == "L" else int(w - w * 0.028 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h
        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = int(elbow_override * w) if elbow_override is not None else (anchor_x + (48 if side == "L" else -48))

        # Subtle dark halo behind leader line + bright colored stroke + bullseye target dot
        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(0, 0, 0, 185), width=9)
        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 248), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 230), outline=(*acc, 255), width=4)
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
    border_rgb: tuple[int, int, int] = C_GOLD,
) -> Image.Image:
    canvas = Image.new("RGB", (2400, 1800), (13, 16, 22))
    box_w, box_h = 2260, 1180
    im_r = inner_im.copy()
    im_r.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    x0 = (2400 - im_r.width) // 2
    y0 = 425 + (box_h - im_r.height) // 2
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([x0 - 6, y0 - 6, x0 + im_r.width + 6, y0 + im_r.height + 6], radius=18, outline=border_rgb, width=4)
    canvas.paste(im_r, (x0, y0))
    return draw_header_and_pills(canvas, badge, title, sub, bottom_pills=pills, top_scrim_frac=0.24)


def build_4panel_ams_and_fit_slide_4x3() -> Image.Image:
    """High-impact 2x2 CAD verification board: 4-Color AMS, Rear 5-in-1 Mount, Mannequin 3/4 & Side Fit."""
    panels = [
        (VERIFY_DIR / "p1_4color_front.png", "1. 4-COLOR AMS KHAENRI'AH PALETTE", C_SKY),
        (VERIFY_DIR / "p2_rear_5in1_mount.png", "2. HIDDEN 5-IN-1 REAR WIG SPINE", C_EMERALD),
        (VERIFY_DIR / "p3_seated_3quarter.png", "3. ADULT HEAD FIT (LEFT TEMPLE)", C_GOLD),
        (VERIFY_DIR / "p4_seated_side.png", "4. CONCAVE TEMPLE WRAP (0MM GAP)", C_GOLD),
    ]
    canvas = Image.new("RGB", (2400, 1800), (13, 16, 22))
    d = ImageDraw.Draw(canvas)
    cw, ch = 1090, 560
    xs = [90, 1220]
    ys = [435, 1025]
    for i, (fp, lbl, acc) in enumerate(panels):
        r, c = divmod(i, 2)
        im = Image.open(fp).convert("RGB")
        # Side-pad with each render's exact studio slate background so 100% of every petal & head fits uncut!
        bg_c = tuple(int(v) for v in np.median(np.asarray(im)[:12, :12], axis=(0, 1)))
        tile = Image.new("RGB", (cw, ch), bg_c)
        im_fit = im.copy()
        im_fit.thumbnail((cw - 24, ch - 68), Image.Resampling.LANCZOS)
        tile.paste(im_fit, ((cw - im_fit.width) // 2, 10 + ((ch - 68) - im_fit.height) // 2))
        x0, y0 = xs[c], ys[r]
        canvas.paste(tile, (x0, y0))
        d.rectangle([x0, y0, x0 + cw, y0 + ch], outline=acc, width=4)
        canvas = draw_label_pill(canvas, x0 + cw // 2, y0 + ch - 34, lbl, border_rgb=acc, size=24)
        d = ImageDraw.Draw(canvas)

    return draw_header_and_pills(
        canvas,
        badge_text="TRUE ADULT COSPLAY HEAD SCALE  •  ZERO PAINTING WITH 4-COLOR AMS",
        title_text="4-COLOR AMS + MANNEQUIN FIT PROOF",
        sub_text="32MM ANTI-SPIN DUAL MAGNETS  •  CONCAVE ARCH HUGS WIG NATURALLY",
        bottom_pills=["69MM + 39MM TWIN BLOOMS", "ZERO FRONT VISIBLE MOUNT", "STEMLESS CLEAN STL ALSO INCLUDED"],
        top_scrim_frac=0.24,
    )


def build_bambu_profiles_slide_4x3(single_3mf: Path, ams_3mf: Path) -> Image.Image:
    """Side-by-side comparison of BOTH included native Bambu Studio .3mf profiles using real .3mf plate renders!"""
    canvas = Image.new("RGB", (2400, 1800), (13, 16, 22))
    d = ImageDraw.Draw(canvas)

    def extract_plate_png(bmf: Path, entry: str) -> Image.Image:
        with zipfile.ZipFile(bmf, "r") as zf:
            raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
        bg = Image.new("RGBA", raw.size, (32, 38, 48, 255))
        bg.alpha_composite(raw)
        return bg.convert("RGB")

    cards = [
        (
            "PROFILE 1: SINGLE-COLOR (NO AMS / A1 MINI)",
            "Pearl / Matte White PLA  •  ~23.5g  •  Fast 1-Plate Print",
            extract_plate_png(single_3mf, "Metadata/plate_1.png"),
            extract_plate_png(single_3mf, "Metadata/top_1.png"),
            "0.16mm • 3 Walls • 12% Gyroid • Organic Tree Supports (Back Only)",
            C_EMERALD,
        ),
        (
            "PROFILE 2: 4-COLOR AMS (ZERO PAINTING!)",
            "Pre-Split Khaenri'ah Palette  •  Face-UP Cuts Swaps ~65%",
            extract_plate_png(ams_3mf, "Metadata/plate_1.png"),
            extract_plate_png(ams_3mf, "Metadata/top_1.png"),
            "Slot 1 White • Slot 2 Sky Blue • Slot 3 Gold/Glow • Slot 4 Deep Indigo",
            C_SKY,
        ),
    ]

    for idx, (head, sub, im_iso, im_top, foot, acc) in enumerate(cards):
        x0, y0 = 75 + idx * 1145, 430
        cw, ch = 1105, 1175
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=24, fill=C_CARD, outline=acc, width=4)
        d.text((x0 + cw // 2, y0 + 38), head, font=load_din(40), fill=acc, anchor="mt")
        d.text((x0 + cw // 2, y0 + 96), sub, font=load_din(28, 600, 88), fill=(235, 240, 248), anchor="mt")

        # Main 3D isometric plate view (left) + Top-down layout view (right) inside each card
        p_iso = fit_crop(im_iso, 520, 760, focus_xy=(0.50, 0.54), zoom=1.12)
        p_top = fit_crop(im_top, 520, 760, focus_xy=(0.50, 0.52), zoom=1.10)
        canvas.paste(p_iso, (x0 + 24, y0 + 160))
        canvas.paste(p_top, (x0 + 560, y0 + 160))
        d = ImageDraw.Draw(canvas)
        d.rectangle([x0 + 24, y0 + 160, x0 + 544, y0 + 920], outline=(70, 82, 102), width=2)
        d.rectangle([x0 + 560, y0 + 160, x0 + 1080, y0 + 920], outline=(70, 82, 102), width=2)

        d.text((x0 + cw // 2, y0 + 962), "BOTH PROFILES INCLUDE FLOWER FACE-UP + FLAT 0-SUPPORT HARDWARE KIT", font=load_din(25, 700, 86), fill=C_GOLD, anchor="mt")
        d.text((x0 + cw // 2, y0 + 1015), foot, font=load_din(27, 600, 88), fill=(242, 246, 252), anchor="mt")
        # Swatch row for AMS card vs Single-color badge
        if idx == 1:
            swatches = [("#F4F7FC", "1. White"), ("#7BC4F2", "2. Blue"), ("#F5C542", "3. Gold/Elem"), ("#354573", "4. Indigo")]
            sx = x0 + 105
            for hex_c, s_lbl in swatches:
                rgb = tuple(int(hex_c[i : i + 2], 16) for i in (1, 3, 5))
                d.rounded_rectangle([sx, y0 + 1076, sx + 38, y0 + 1114], radius=8, fill=rgb, outline=(220, 228, 240), width=2)
                d.text((sx + 50, y0 + 1083), s_lbl, font=load_din(24, 600, 88), fill=(230, 236, 244))
                sx += 235
        else:
            d.text((x0 + cw // 2, y0 + 1083), "FITS A1 MINI, A1, P1S, P2S, X1C & H2S (112 x 87 x 45 MM TALL!)", font=load_din(26, 700, 86), fill=C_EMERALD, anchor="mt")

    return draw_header_and_pills(
        canvas,
        badge_text="2 VERIFIED BAMBU STUDIO .3MF PROFILES INCLUDED  •  NEVER AMS-FORCED",
        title_text="SINGLE-COLOR OR 4-COLOR AMS",
        sub_text="PRE-ORIENTED FACE-UP (+Z)  •  FLAT 0-SUPPORT HARDWARE KIT ON SAME PLATE",
        bottom_pills=["0.16MM OPTIMAL LAYERS", "ONLY 44.9MM TALL", "4-PAGE PDF GUIDE INCLUDED"],
        top_scrim_frac=0.24,
    )


def build_rule_d_pendulum_media(
    src_4x3: Path,
    src_4x5: Path,
    out_gif_4x3: Path,
    out_mp4_4x5: Path,
    out_mp4_fb_4x3: Path,
    t_start: float = 6.00,
    t_end: float = 7.75,
) -> None:
    """Rule-D Optical-Flow (`minterpolate=fps=60`) Sinusoidal Ease-In/Ease-Out Pendulum Generator:
    - Isolates strictly the clean front show-face arc `[t_start .. t_end]` (ZERO rear black prop block!)
    - Opens on Frame 1 (`phase = 0`) DEAD-CENTER on the Hero Front view (`u = 0.5`)!
    - Smoothly glides right -> reverses through center -> left -> seamlessly back to center.
    - Builds:
        1. MakerWorld 4:3 GIF (`640x480`, 1 seamless cycle ~6.4s, < 13.5 MB)
        2. Instagram 4:5 MP4 (`1080x1350`, 30 fps, 2 seamless cycles ~12.8s, H.264)
        3. Facebook/Reddit clean 4:3 MP4 (`1280x960`, 30 fps, 2 seamless cycles ~12.8s, H.264)
    """
    dur = t_end - t_start

    def extract_polished_60fps_frames(src_mp4: Path, out_w: int, out_h: int) -> list[Image.Image]:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            interp_mp4 = td_p / "interp60.mp4"
            vf = (
                f"scale={out_w}:{out_h}:flags=lanczos,"
                "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-t", f"{dur:.2f}", "-i", str(src_mp4),
                    "-vf", vf, "-an", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                    str(interp_mp4),
                ],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(interp_mp4), "-q:v", "2", str(td_p / "f_%04d.jpg")],
                check=True,
                capture_output=True,
            )
            raw_files = sorted(td_p.glob("f_*.jpg"))
            if len(raw_files) < 12:
                raise RuntimeError(f"Expected >= 12 interpolated frames from {src_mp4}, got {len(raw_files)}")
            # Trim 2 boundary frames if minterpolate had fade edge artifacts
            raw_files = raw_files[1:-1] if len(raw_files) > 20 else raw_files
            return [zero_halo_studio_polish(Image.open(p).convert("RGB"), darken_bg=True, clean_ul_cord=True, sharpen=False) for p in raw_files]

    def sample_pendulum_indices(n_src: int, n_out_per_cycle: int, cycles: int) -> list[int]:
        idxs = []
        for c in range(cycles):
            for k in range(n_out_per_cycle):
                # u starts at 0.50 (Hero Front!), eases smoothly to 1.0, down to 0.0, back to 0.50!
                phase = 2.0 * math.pi * (k / float(n_out_per_cycle))
                u = 0.5 + 0.5 * math.sin(phase)
                idx = int(round(u * (n_src - 1)))
                idxs.append(max(0, min(n_src - 1, idx)))
        return idxs

    # 1. Process 4:3 source (for MakerWorld GIF + Facebook Clean MP4)
    frames_43 = extract_polished_60fps_frames(src_4x3, 1280, 960)
    print(f"      4:3 interpolated front-arc frames: {len(frames_43)}")

    # 1A. Facebook / Reddit Clean 4:3 MP4 (30 fps, 2 cycles * 6.4s = 12.8s = 384 frames)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        idxs_mp4 = sample_pendulum_indices(len(frames_43), n_out_per_cycle=192, cycles=2)
        for i, fi in enumerate(idxs_mp4):
            frames_43[fi].save(td_p / f"p_{i:04d}.jpg", quality=93)
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30", "-i", str(td_p / "p_%04d.jpg"),
                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
                str(out_mp4_fb_4x3),
            ],
            check=True,
            capture_output=True,
        )

    # 1B. MakerWorld 4:3 Pendulum GIF (1 cycle ~6.4s, strictly < 13.5 MB!)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for gw, gh, gfps, gcols in ((640, 480, 14, 128), (600, 450, 12, 112), (540, 405, 11, 96)):
            n_cyc = int(round(6.4 * gfps))
            idxs_g = sample_pendulum_indices(len(frames_43), n_out_per_cycle=n_cyc, cycles=1)
            for old in td_p.glob("g_*.png"):
                old.unlink()
            for i, fi in enumerate(idxs_g):
                frames_43[fi].resize((gw, gh), Image.Resampling.LANCZOS).save(td_p / f"g_{i:04d}.png")
            pal = td_p / "pal.png"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-framerate", str(gfps), "-i", str(td_p / "g_%04d.png"),
                    "-vf", f"palettegen=max_colors={gcols}:stats_mode=diff", str(pal),
                ],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-framerate", str(gfps), "-i", str(td_p / "g_%04d.png"), "-i", str(pal),
                    "-lavfi", "[0:v][1:v] paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                    "-loop", "0", str(out_gif_4x3),
                ],
                check=True,
                capture_output=True,
            )
            if out_gif_4x3.stat().st_size <= 13.5 * 1024 * 1024:
                break
    if out_gif_4x3.stat().st_size > 14 * 1024 * 1024:
        raise RuntimeError(f"GIF exceeded 14 MB cap: {out_gif_4x3.stat().st_size / 1e6:.2f} MB")

    # 2. Process 4:5 source for Instagram Slide 3 / Reel (1080x1350, 30 fps, 2 cycles = 12.8s)
    frames_45 = extract_polished_60fps_frames(src_4x5, 1080, 1350)
    print(f"      4:5 interpolated front-arc frames: {len(frames_45)}")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        idxs_ig = sample_pendulum_indices(len(frames_45), n_out_per_cycle=192, cycles=2)
        for i, fi in enumerate(idxs_ig):
            frames_45[fi].save(td_p / f"ig_{i:04d}.jpg", quality=93)
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30", "-i", str(td_p / "ig_%04d.jpg"),
                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
                str(out_mp4_4x5),
            ],
            check=True,
            capture_output=True,
        )


def write_makerworld_upload_answers_docx(out_path: Path, has_vanity_alt: bool) -> None:
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_66 — MakerWorld Upload Answers (Stage 2 Ready-to-Publish)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(20, 120, 70)

    p_top = doc.add_paragraph()
    p_top.add_run(
        "STATUS: STAGE 2 COMPLETE — 100% REAL EMBERSTAGE PRINT PHOTOS, FRONT-ARC SHOW-FACE PENDULUM GIF, "
        "4-PAGE ILLUSTRATED PDF WIG ATTACHMENT GUIDE, 3 WATER-TIGHT STLs, AND BOTH NATIVE BAMBU STUDIO .3MF PROFILES "
        "(SINGLE-COLOR + 4-COLOR AMS) ARE STAGED RIGHT INSIDE MakerWorld_Ready/!"
    ).bold = True

    # SECTION 1
    doc.add_heading("Section 1 — Step 1: Upload Model Files", level=2)
    s1 = [
        ("* Model Type:", " Original  (Base botanical sculpt from Tripo AI, heavily re-engineered in Blender/manifold3d with our custom 5-in-1 cosplay wig-mount spine & flat companion hardware kit — see Section 3 AIGC guardrail below!)"),
        (
            "Raw Model File(s) to Drag In (ALL 3 are right inside MakerWorld_Ready/):",
            "\n   1) Lumine_Inteyvat_Hair_Flowers_WigMount_mm.stl  (Main flower w/ hidden 5-in-1 rear wig mount)\n"
            "   2) Lumine_Inteyvat_Hair_Flowers_Wig_Hardware_Kit_mm.stl  (Flat 0-support Under-Wig Magnet Bar, Click-In Hair Fork & 4x 6mm Adapter Rings)\n"
            "   3) Lumine_Inteyvat_Hair_Flowers_Clean_mm.stl  (Stemless smooth-back edition for gluing to headbands/props)\n"
            "   [DO NOT upload _v1.stl or the 238MB Tripo raw file!]",
        ),
        (
            "1-Line File Note (optional):",
            " Stemless Lumine twin Inteyvat hair flowers (~23.5g) w/ hidden 5-in-1 wig mount, flat magnet/fork hardware kit & smooth-back edition.",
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
    for c, h in zip(t_map.rows[0].cells, ("MakerWorld Slot", "Exact File(s) in MakerWorld_Ready/", "Notes")):
        c.text = h
        c.paragraphs[0].runs[0].bold = True

    cover_web_alt = (
        "01_Cover_Web_4x3_2400x1800.jpg  (100% Real Studio Print — Teal & Gold)\n"
        "OR  01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg  (FDM-Layer-Preserving Vanity Context)"
        if has_vanity_alt
        else "01_Cover_Web_4x3_2400x1800.jpg  (100% Real Studio Print — Teal & Gold)\n"
        "OR  01b_Cover_Web_AuroraPrism_4x3_2400x1800.jpg  (100% Real Studio Print — Cool Aurora Blue)"
    )
    cover_app_alt = (
        "02_Cover_App_3x4_1800x2400.jpg  (100% Real Studio Print 3:4)\n"
        "OR  02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg  (FDM-Layer-Preserving Vanity 3:4)"
        if has_vanity_alt
        else "02_Cover_App_3x4_1800x2400.jpg  (100% Real Studio Print 3:4)\n"
        "OR  02b_Cover_App_AuroraPrism_3x4_1800x2400.jpg  (100% Real Studio Print — Cool Aurora 3:4)"
    )
    gallery_06 = (
        "06_Gallery_1_Cosplay_Styling_Context_4x3.jpg  (or clean 06b_Gallery_1b_Cosplay_Styling_Clean_4x3.jpg)"
        if has_vanity_alt
        else "06_Gallery_1_Studio_Lighting_Showcase_4x3.jpg"
    )

    rows_map = [
        ("* Web/App cover 4:3", cover_web_alt, "Pick either! Both show the physical 3D print + magnet bar & hair fork."),
        ("App cover 3:4", cover_app_alt, "Match your 01 / 01b selection for Bambu Handy mobile feed."),
        (
            "* Real life photos (Upload ALL 4)",
            "03_RealLife_1_Hero_TealGold_4x3.jpg\n"
            "04_RealLife_2_Sculpted_SideAngle_4x3.jpg\n"
            "05_RealLife_3_Museum_White_Kit_4x3.jpg\n"
            "05b_RealLife_4_Aurora_Prism_Glow_4x3.jpg",
            "100% clean un-annotated real camera photos (ZERO text, ZERO lines, ZERO bg swaps!)",
        ),
        (
            "Model Pictures (Public Carousel — Select in this order!)",
            "11_Gallery_6_360_Front_ShowFace_Pendulum.gif\n"
            f"{gallery_06}\n"
            "07_Gallery_2_Feature_Callouts_4x3.jpg\n"
            "08_Gallery_3_3Way_Wig_Attachment_Guide_4x3.jpg\n"
            "09_Gallery_4_4Color_AMS_And_Mannequin_Fit_4x3.jpg\n"
            "10_Gallery_5_Bambu_Single_And_4Color_AMS_Plates_4x3.jpg\n"
            "04_RealLife_2_Sculpted_SideAngle_4x3.jpg",
            "Lead with the seamless Front-Arc Pendulum GIF & Styling slide, then Callouts + 3-Way Wig Guide + 4-Color AMS!",
        ),
        (
            "Documentation (Assembly Guide)",
            "12_DOC_Lumine_Wig_Attachment_And_Print_Guide.pdf",
            "4-page illustrated IKEA-style plain-English PDF guide for Magnets, Printed Fork, Hair Clip & AMS!",
        ),
    ]
    for r in rows_map:
        rc = t_map.add_row().cells
        for i, val in enumerate(r):
            rc[i].text = val
            if i == 0:
                rc[i].paragraphs[0].runs[0].bold = True

    # SECTION 3
    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags, License & AIGC / Exclusive Guardrail", level=2)
    titles = [
        "Lumine Inteyvat Hair Flowers - 5-in-1 Wig Mount",
        "Lumine Twin Inteyvat Hairpin - Magnet & AMS Kit",
        "Inteyvat Cosplay Hair Flowers - Magnetic Wig Clip",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    pt = doc.add_paragraph()
    pt.add_run("* Model Name (Pick 1 — all strictly <= 50 characters):").bold = True
    for i, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if i == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    tags = (
        "lumine, inteyvat, traveler, genshin impact, genshin cosplay, cosplay hairpin, hair flower, "
        "magnetic wig, wig accessory, hair clip, hair fork, anime cosplay, cosplay prop, khaenriah, "
        "floral hairpin, bambu ams, multi color, a1 mini, featherweight, cosplaydad3d"
    )
    meta = [
        ("* Category:", " Hobby & DIY > Cosplay  (Secondary option: Fashion > Accessories)"),
        ("Tags (Comma-separated):", f" {tags}"),
        (
            "* License (Standard Digital File License — all 4 radios):",
            " No  /  No  /  No  /  No  (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)",
        ),
        ("* Visibility:", " Public"),
    ]
    for k, v in meta:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # CRITICAL AIGC / EXCLUSIVE GUARDRAIL BOX!
    p_warn = doc.add_paragraph()
    r_w1 = p_warn.add_run("CRITICAL POINT-CLAWBACK GUARDRAIL — EXCLUSIVE MODEL PROGRAM & AIGC: ")
    r_w1.bold = True
    r_w1.font.color.rgb = RGBColor(185, 28, 28)
    p_warn.add_run(
        "Because `03_Tripo_Raw_90MB/flower blossom 3d model.stl` was used as the starting botanical mesh before our "
        "heavy Blender/manifold3d engineering, ALWAYS leave 'Join the Exclusive Model Program' -> OFF / UNCHECKED, "
        "and check 'AI-Generated (AIGC)' -> YES if prompted! Standard Public uploads with real print photos + .3mf "
        "profiles are 100% welcomed and earn full normal download & Boost points safely with ZERO clawback risk."
    )

    # SECTION 4
    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Traveler Lumine's Twin Inteyvat Hair Flowers — Engineered for Real Convention Wigs!", level=2)
    p_lead = doc.add_paragraph(
        "ILLUSTRATED 4-PAGE STEP-BY-STEP PDF WIG ATTACHMENT & PRINT GUIDE INCLUDED (see the Documentation section below)! "
        "Tired of fragile cosplay hairpieces with awkward rear stems that sag, spin, or crush your styled wig fibers? "
        "All rear stems have been cleanly removed and replaced with a hidden, temple-contoured 5-in-1 Dorsal Wig-Mount Spine "
        "(0.0 mm visible from the front or outer silhouette!) plus a flat, support-free Companion Wig Hardware Kit — "
        "so you can attach it with invisible under-wig magnets, our 100% 3D-printed click-in hair fork, a store-bought "
        "alligator hair clip, OR a pro sew-in wig comb!"
    )
    p_lead.runs[0].font.size = Pt(11)

    doc.add_heading("Pick ONLY ONE Attachment Method (5-in-1 Universal Mount Built In!)", level=3)
    bullets = [
        ("Method A — Invisible Under-Wig Magnet Sandwich (Pro Cosplay Favorite!): ", "Two recessed Ø10.28 × 3.15 mm magnet wells spaced 32.0 mm apart behind the flower centers lock rotation 100% so the twin flower never spins or droops! Slip the included smooth, weft-ribbed Under-Wig Magnet Bar inside your wig cap and snap the flower onto the outside — zero clips, zero wig creases! Works natively with Ø10×3mm (or Ø10×2mm) N52 magnets, OR press in the 4 included Ø10→Ø6mm split adapter rings to use standard Ø6×3mm magnets!"),
        ("Method B — 100% 3D-Printed Click-In Hair Fork (ZERO Store Hardware!): ", "No magnets or metal clips at home? Slide the flat-printed Twin-Prong Wig Fork straight into the Center Tunnel until the side detents click home, then comb the wavy weft-locking prongs straight into your styled wig or braid!"),
        ("Method C — Standard Metal Alligator Clip or Barrette (No Glue Needed!): ", "Pinch open any 40–60 mm metal alligator/duckbill hair clip and slide the bottom prong right through the 10.4 × 2.45 mm Center-of-Gravity pass-through tunnel — ready in 5 seconds!"),
        ("Method D — Pro Sew-In Toupee Wig Comb (Convention Choreography): ", "Four smooth Ø2.3 mm corner eyelets let wig stylists whip-stitch a 28–32 mm metal snap-comb wig clip or floral wire flat onto the back."),
        ("Method E — Stemless Clean Edition (Clean_mm.stl Included!): ", "Smooth botanical calyx back with zero hardware for gluing directly onto headbands, ita bags, props, or display stands."),
    ]
    for bk, bv in bullets:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Single-Color (No AMS / A1 Mini) OR Pre-Split 4-Color AMS!", level=3)
    ams_bullets = [
        ("No AMS? Print Single-Color in ~23.5 g PLA: ", "Open Lumine_Inteyvat_Hair_Flowers_SingleColor_Profile.3mf and print in Matte Ivory or Pearl White PLA for a crisp featherweight piece ready to wear or pastel-shade! Fits Bambu A1 Mini with 60+ mm to spare."),
        ("Have a 4-Slot AMS? Zero Hand-Painting Required: ", "Open Lumine_Inteyvat_Hair_Flowers_4Color_AMS_Profile.3mf — all 4 canonical Khaenri'ah color zones are already pre-split along clean petal creases (Slot 1: Matte White Petals, Slot 2: Pastel Sky-Blue Accent Petals, Slot 3: Warm Gold — OR swap to Glow-in-the-Dark / Anemo Teal / Electro Violet / Hydro Blue / Pyro Red for Lumine's Elemental Resonance! — Slot 4: Deep Indigo Rear Sepals & Hidden Mount)."),
        ("Why It Prints Face-UP (+Z): ", "Only 44.9 mm tall! Pre-orienting Face-UP keeps 100% of Organic Tree Support touchpoints strictly on the hidden back (leaving every front petal & stamen silky-smooth!) and cuts 4-color AMS filament swaps by ~65%."),
    ]
    for ak, av in ams_bullets:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(ak).bold = True
        p.add_run(av)

    doc.add_heading("Recommended Print Settings & Optional Hardware Reference", level=3)
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting / Item"
    tbl_s.rows[0].cells[1].text = "Specification"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in (
        ("Printers Supported", "Bambu Lab A1 Mini / A1 / P1S / P2S / X1C / H2S (111.6 × 86.9 × 44.9 mm)"),
        ("Layer Height & Walls", "0.16 mm Optimal (0.12 mm optional)  •  3 Wall Loops  •  12% Gyroid Infill"),
        ("Supports", "Organic Tree Supports (Build Plate Only, 0.20 mm Top Z) on Flower; 0 Supports on Flat Hardware Kit"),
        ("Weight (Anti-Sag)", "~23.5 g PLA featherweight cluster (~69 mm primary bloom + ~39 mm companion bloom)"),
        ("Method A Hardware (Optional)", "4x Disc Neodymium Magnets (Ø10×3mm OR Ø6×3mm using included reducer rings) + 1 drop CA glue"),
        ("Method B Hardware", "NONE — 100% 3D-printed click-in twin-prong hair fork included on the plate!"),
        ("Method C Hardware (Optional)", "1x standard 40–60 mm metal alligator / duckbill hair clip (no glue needed)"),
    ):
        rc = tbl_s.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nPost a Make showing which wig attachment method & Elemental Resonance stamen color you picked — "
        "and tell me in the comments which Genshin cosplay prop or hairpiece I should engineer next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    boost_title = "Saved Your Styled Cosplay Wig? Toss Lumine a Boost!"
    boost_msg = (
        "Engineering the hidden 5-in-1 anti-spin wig mount, flat support-free hardware kit, 4-color AMS split, "
        "and illustrated 4-page PDF guide took serious bench time so cosplayers never deal with sagging stems or "
        "crushed wig fibers again. If it upgraded your Traveler cosplay, a Boost fuels the next cosplay prop!"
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
    prof1 = "0.16mm Face-Up + Flat Wig Kit (No AMS / A1 Mini)"
    prof2 = "4-Color AMS Khaenri'ah Palette + Flat Wig Kit"
    assert len(prof1) <= 50 and len(prof2) <= 50
    for k, v in (
        ("Primary .3MF File:", " Lumine_Inteyvat_Hair_Flowers_SingleColor_Profile.3mf  (right inside MakerWorld_Ready/)"),
        ("Primary Print Profile Name:", f" {prof1}   [{len(prof1)}/50 chars]"),
        ("Primary Profile Cover Photo:", " 05_RealLife_3_Museum_White_Kit_4x3.jpg  (clean real-print photo of the single-color plate output — or swap in a PEI bed shot anytime if you snap one!)"),
        (
            "Primary Profile Description:",
            " Ready-to-print single-color Bambu Studio profile (no AMS required, fits A1 Mini!). Pre-oriented Face-UP "
            "at 0.16mm layers, 3 walls, 12% Gyroid infill (~23.5g featherweight) with Organic Tree Supports (Build Plate Only, "
            "0.20mm Top Z) strictly on the hidden rear + flat 0-support Under-Wig Magnet Bar, Hair Fork & 6mm Adapter Rings.",
        ),
        ("2nd .3MF Profile (Optional AMS):", " Lumine_Inteyvat_Hair_Flowers_4Color_AMS_Profile.3mf  (right inside MakerWorld_Ready/)"),
        ("2nd Print Profile Name:", f" {prof2}   [{len(prof2)}/50 chars]"),
        ("2nd Profile Cover Photo:", " 03_RealLife_1_Hero_TealGold_4x3.jpg  (or 10_Gallery_5_Bambu_Single_And_4Color_AMS_Plates_4x3.jpg in Model Pictures!)"),
        (
            "2nd Profile Description:",
            " Pre-segmented 4-color AMS profile with zero hand-painting required! Face-UP orientation cuts filament swaps by ~65% "
            "(Slot 1 Matte White Petals, Slot 2 Sky Blue Accent Petals, Slot 3 Gold/Elemental Stamen Centers, Slot 4 Deep Indigo "
            "Rear Sepals & Hidden 5-in-1 Mount) + flat 0-support Wig Hardware Kit on the same plate.",
        ),
    ):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def build_instagram_suite(
    hero_4x5: Image.Image,
    aurora_4x5: Image.Image,
    vanity_4x3: Image.Image | None,
    single_3mf: Path,
    ams_3mf: Path,
) -> None:
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Slide 1: Native 4:5 Hero Cover (from genuine EmberStage 4x5 Teal & Gold Hero!)
    s1_base = fit_crop(pad_dark_velvet_4side(hero_4x5, top_frac=0.18, bot_frac=0.05, side_frac=0.04), 1440, 1800, focus_xy=(0.50, 0.50))
    s1 = draw_header_and_pills(
        s1_base,
        badge_text="5-IN-1 WIG MOUNT  •  FREE STL + .3MF  •  PDF GUIDE",
        title_text="LUMINE INTEYVAT FLOWERS",
        sub_text="INVISIBLE UNDER-WIG MAGNETS  •  CLICK-IN HAIR FORK",
        bottom_pills=["ONLY ~23.5G", "SINGLE OR 4-COLOR AMS", "A1 MINI READY"],
        top_scrim_frac=0.28,
    )
    s1.save(IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg", quality=93)

    # Slide 1b: Alternate 4:5 Cover (FDM-layer-preserving Cosplay Vanity if validated, else Cool Aurora Prism!)
    if vanity_4x3 is not None:
        s1b_ext = extend_vanity_vertical(vanity_4x3, top_frac=0.34, bot_frac=0.22)
        s1b_base = fit_crop(s1b_ext, 1440, 1800, focus_xy=(0.50, 0.51), zoom=1.0)
        s1b_name = "01b_IG_Hero_CosplayVanity_4x5_1440x1800.jpg"
        s1b_badge = "COSPLAY WIG READY  •  ZERO CLIPS NEEDED  •  FREE STL"
    else:
        s1b_base = fit_crop(pad_dark_velvet_4side(aurora_4x5, top_frac=0.18, bot_frac=0.05, side_frac=0.04), 1440, 1800, focus_xy=(0.50, 0.50))
        s1b_name = "01b_IG_Hero_AuroraPrism_4x5_1440x1800.jpg"
        s1b_badge = "5-IN-1 WIG MOUNT  •  OPTIONAL 4-COLOR AMS  •  FREE STL"
    s1b = draw_header_and_pills(
        s1b_base,
        badge_text=s1b_badge,
        title_text="LUMINE INTEYVAT FLOWERS",
        sub_text="MAGNETIC WIG BAR  •  PRINTED HAIR FORK  •  ~23.5G",
        bottom_pills=["ZERO WIG CREASES", "4-PAGE PDF GUIDE", "A1 MINI READY"],
        top_scrim_frac=0.28,
    )
    s1b.save(IG_DIR / s1b_name, quality=93)

    # Slide 2: Native 4:5 3-Way Wig Attachment Breakdown (Method A Magnets + Method B Fork + Method C Alligator Clip!)
    g_a = Image.open(GUIDE_IMGS_DIR / "02_Method_A_Magnetic_Sandwich.jpg").convert("RGB")
    g_b = Image.open(GUIDE_IMGS_DIR / "03_Method_B_Printed_Hair_Fork.jpg").convert("RGB")
    g_c = Image.open(GUIDE_IMGS_DIR / "04_Method_C_Metal_Alligator_Clip.jpg").convert("RGB")
    s2 = Image.new("RGB", (1440, 1800), (13, 16, 22))
    d2 = ImageDraw.Draw(s2)
    # Stack 3 crisp illustrated cards cleanly inside 1440x1800 (each 1350 x 395? Let's preserve aspect ratio cleanly!)
    # g_a is 1800x880 (2.04:1), g_b & g_c are 1800x860 (2.09:1) -> width 1340 => height ~645!
    # So stack 2 large cards (Method A top + Method B/C split bottom) OR 3 crisp full-width bands at width=1340?
    # Wait: 3 bands of height 400 at width 840 would waste sides; instead put Method A FULL WIDTH on top (1350 x 660, exact aspect!)
    # and Method B (left, 662 x 510) + Method C (right, 662 x 510) side-by-side below, cropped cleanly to their Installed Step 2 halves!
    top_a = g_a.resize((1340, int(round(1340 * g_a.height / g_a.width))), Image.Resampling.LANCZOS)  # 1340 x 655
    s2.paste(top_a, (50, 395))
    d2.rectangle([50, 395, 1390, 395 + top_a.height], outline=C_SKY, width=4)

    # Crop right installed panel of Method B & Method C (with clean title bar) so zero text shrinks tiny!
    b_right = g_b.crop((904, 96, 1796, 856))  # 892 x 760
    c_right = g_c.crop((904, 96, 1796, 856))  # 892 x 760
    b_tile = fit_crop(b_right, 655, 550, focus_xy=(0.50, 0.50))
    c_tile = fit_crop(c_right, 655, 550, focus_xy=(0.50, 0.50))
    y_bot = 395 + top_a.height + 28
    s2.paste(b_tile, (50, y_bot))
    s2.paste(c_tile, (735, y_bot))
    d2.rectangle([50, y_bot, 705, y_bot + 550], outline=C_EMERALD, width=4)
    d2.rectangle([735, y_bot, 1390, y_bot + 550], outline=C_GOLD, width=4)
    s2 = draw_header_and_pills(
        s2,
        badge_text="PICK ANY 1 METHOD  •  4-PAGE ILLUSTRATED PDF GUIDE INCLUDED",
        title_text="3 EASY WAYS TO WEAR IT",
        sub_text="UNDER-WIG MAGNETS  •  PRINTED HAIR FORK  •  METAL HAIR CLIP",
        bottom_pills=["ZERO WIG CREASES", "32MM ANTI-SPIN", "Ø10MM OR Ø6MM MAGNETS"],
        top_scrim_frac=0.22,
    )
    s2 = draw_label_pill(s2, 377, y_bot + 42, "METHOD B: 100% PRINTED FORK", border_rgb=C_EMERALD, size=24)
    s2 = draw_label_pill(s2, 1062, y_bot + 42, "METHOD C: METAL ALLIGATOR CLIP", border_rgb=C_GOLD, size=24)
    s2.save(IG_DIR / "02_IG_3Way_Wig_Mount_Breakdown_4x5_1440x1800.jpg", quality=93)

    # Slide 4 (Slide 3 is the 1080x1350 Rule-D Pendulum MP4!): 4-Color AMS + Adult Head Mannequin Fit (2x2 Bento)
    s4 = Image.new("RGB", (1440, 1800), (13, 16, 22))
    d4 = ImageDraw.Draw(s4)
    p_items = [
        (VERIFY_DIR / "p1_4color_front.png", "4-COLOR AMS FRONT", C_SKY),
        (VERIFY_DIR / "p2_rear_5in1_mount.png", "HIDDEN 5-IN-1 SPINE", C_EMERALD),
        (VERIFY_DIR / "p3_seated_3quarter.png", "LEFT TEMPLE FIT", C_GOLD),
        (VERIFY_DIR / "p4_seated_side.png", "CONCAVE WRAP (0 GAP)", C_GOLD),
    ]
    cw4, ch4 = 655, 600
    for i, (fp, lbl, acc) in enumerate(p_items):
        r, c = divmod(i, 2)
        x0 = 50 + c * 685
        y0 = 405 + r * 630
        tile = fit_crop(Image.open(fp).convert("RGB"), cw4, ch4, focus_xy=(0.50, 0.50))
        s4.paste(tile, (x0, y0))
        d4.rectangle([x0, y0, x0 + cw4, y0 + ch4], outline=acc, width=4)
        s4 = draw_label_pill(s4, x0 + cw4 // 2, y0 + ch4 - 38, lbl, border_rgb=acc, size=23)
        d4 = ImageDraw.Draw(s4)
    s4 = draw_header_and_pills(
        s4,
        badge_text="TRUE ADULT COSPLAY HEAD SCALE  •  ~23.5G FEATHERWEIGHT",
        title_text="4-COLOR AMS + HEAD FIT",
        sub_text="ZERO HAND-PAINTING  •  ZERO VISIBLE REAR HARDWARE",
        bottom_pills=["69MM + 39MM BLOOMS", "ELEMENTAL STAMENS", "CLEAN STL INCLUDED"],
        top_scrim_frac=0.22,
    )
    s4.save(IG_DIR / "04_IG_4Color_AMS_And_Head_Fit_4x5_1440x1800.jpg", quality=93)

    # Slide 5: Single-Color vs 4-Color AMS Plates + Included 4-Page PDF Guide!
    def extract_plate(bmf: Path, entry: str) -> Image.Image:
        with zipfile.ZipFile(bmf, "r") as zf:
            raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
        bg = Image.new("RGBA", raw.size, (32, 38, 48, 255))
        bg.alpha_composite(raw)
        return bg.convert("RGB")

    s5 = Image.new("RGB", (1440, 1800), (13, 16, 22))
    d5 = ImageDraw.Draw(s5)
    p_sc = fit_crop(extract_plate(single_3mf, "Metadata/plate_1.png"), 655, 620, focus_xy=(0.50, 0.54), zoom=1.12)
    p_am = fit_crop(extract_plate(ams_3mf, "Metadata/plate_1.png"), 655, 620, focus_xy=(0.50, 0.54), zoom=1.12)
    s5.paste(p_sc, (50, 410))
    s5.paste(p_am, (735, 410))
    d5.rectangle([50, 410, 705, 1030], outline=C_EMERALD, width=4)
    d5.rectangle([735, 410, 1390, 1030], outline=C_SKY, width=4)

    # Bottom wide panel: Meet Your Parts Map (crop old header banner cleanly & keep exact undistorted aspect!)
    g_map_raw = Image.open(GUIDE_IMGS_DIR / "01_Meet_Your_Parts_Map.jpg").convert("RGB")
    g_map = g_map_raw.crop((0, 96, g_map_raw.width, g_map_raw.height))  # cleanly removes top blue banner!
    map_box = Image.new("RGB", (1340, 580), (20, 26, 38))
    g_map.thumbnail((1332, 572), Image.Resampling.LANCZOS)
    map_box.paste(g_map, ((1340 - g_map.width) // 2, (580 - g_map.height) // 2))
    s5.paste(map_box, (50, 1055))
    d5.rectangle([50, 1055, 1390, 1635], outline=C_GOLD, width=4)

    s5 = draw_header_and_pills(
        s5,
        badge_text="2 READY-TO-PRINT BAMBU .3MF PROFILES  •  A1 MINI COMPATIBLE",
        title_text="NO AMS? NO PROBLEM!",
        sub_text="SINGLE-COLOR OR 4-COLOR AMS  •  FLAT 0-SUPPORT HARDWARE KIT",
        bottom_pills=["FACE-UP 0-MARK PETALS", "0.16MM • 3 WALLS", "4-PAGE PDF GUIDE"],
        top_scrim_frac=0.22,
    )
    s5 = draw_label_pill(s5, 377, 985, "SINGLE-COLOR (NO AMS)", border_rgb=C_EMERALD, size=25)
    s5 = draw_label_pill(s5, 1062, 985, "4-COLOR AMS (PRE-SPLIT)", border_rgb=C_SKY, size=25)
    s5.save(IG_DIR / "05_IG_Single_Vs_AMS_Plates_And_PDF_Guide_4x5_1440x1800.jpg", quality=93)

    # Slide 6: MakerWorld Download CTA End-Card
    s6_bg = fit_crop(pad_dark_velvet_4side(hero_4x5, top_frac=0.14, bot_frac=0.14), 1440, 1800, focus_xy=(0.50, 0.50))
    arr6 = np.asarray(s6_bg, dtype=np.float32) * 0.32
    s6 = Image.fromarray(arr6.astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    od.rounded_rectangle([95, 200, 1345, 1600], radius=42, fill=(11, 16, 22, 234), outline=(*C_EMERALD, 242), width=5)

    def center_txt(dr: ImageDraw.ImageDraw, y: int, txt: str, sz: int, fill: tuple[int, int, int, int], wgt: int = 700, wd: int = 84) -> int:
        f = load_din(sz, wgt, wd)
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((1440 - tw) // 2 - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return y + th

    f_b = load_din(36, 700, 86)
    btxt = "FREE DOWNLOAD ON MAKERWORLD"
    bb = f_b.getbbox(btxt)
    bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 28
    od.rounded_rectangle([(1440 - bw) // 2, 265, (1440 + bw) // 2, 265 + bh], radius=bh // 2, fill=(*C_EMERALD, 255))
    od.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], 265 + 14 - bb[1]), btxt, font=f_b, fill=(7, 24, 15, 255))

    y = center_txt(od, 385, "UPGRADE YOUR", 82, (250, 252, 255, 255))
    y = center_txt(od, y + 16, "LUMINE COSPLAY!", 122, (*C_GOLD, 255))

    thumb = fit_crop(hero_4x5, 620, 480, focus_xy=(0.50, 0.50), zoom=1.08)
    s6_rgb = Image.alpha_composite(s6, ov).convert("RGB")
    s6_rgb.paste(thumb, ((1440 - 620) // 2, 650))
    d6 = ImageDraw.Draw(s6_rgb)
    d6.rounded_rectangle([(1440 - 620) // 2 - 4, 646, (1440 + 620) // 2 + 4, 650 + 484], radius=16, outline=C_GOLD, width=4)

    s6_final = s6_rgb.convert("RGBA")
    ov2 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od2 = ImageDraw.Draw(ov2)
    y2 = center_txt(od2, 1185, 'COMMENT "LUMINE" OR TAP LINK IN BIO', 52, (250, 252, 255, 255))
    y2 = center_txt(od2, y2 + 24, "SINGLE & 4-COLOR AMS .3MFS  •  3 STLS  •  4-PAGE PDF GUIDE", 36, (*C_EMERALD, 255))
    y2 = center_txt(od2, y2 + 26, "MAGNET BAR  •  PRINTED HAIR FORK  •  ALLIGATOR CLIP READY", 34, (*C_GOLD, 255))
    center_txt(od2, 1485, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    Image.alpha_composite(s6_final, ov2).convert("RGB").save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=93)

    # Instagram Instructions Word Doc
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    h1 = doc.add_heading("MW_66 — Instagram 4:5 Carousel, Reel & Meta Ad Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical carousel files (5x 1440x1800 JPGs + 1x 1080x1350 smooth front show-face pendulum MP4) "
        "are right inside Instagram_Ready/ in exact swipe order (pro tip: also post Slide 3 standalone as a Reel!):"
    ).bold = True

    for s in (
        f"01_IG_Hero_Cover_4x5_1440x1800.jpg  (OR {s1b_name} — pick your favorite scroll-stopper cover!)",
        "02_IG_3Way_Wig_Mount_Breakdown_4x5_1440x1800.jpg  (Slide 2 — Method A Invisible Magnets, Method B Printed Fork, Method C Metal Hair Clip)",
        "03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4  (Slide 3 — 12.8s seamless optical-flow front pendulum spin — zero black riser block!)",
        "04_IG_4Color_AMS_And_Head_Fit_4x5_1440x1800.jpg  (Slide 4 — Pre-split 4-Color AMS Khaenri'ah palette + Adult Head Mannequin fit)",
        "05_IG_Single_Vs_AMS_Plates_And_PDF_Guide_4x5_1440x1800.jpg  (Slide 5 — Single-Color No-AMS vs 4-Color AMS + 4-page PDF guide preview)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA end-card)",
    ):
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Tired of cosplay hair flowers with fragile stems that spin, sag, or crush your styled wig fibers? 🌸✨\n\n"
        "I engineered Traveler Lumine's Twin Inteyvat Hair Flowers with a hidden 5-in-1 cosplay wig mount tucked "
        "invisibly behind the petals (~23.5g featherweight!) so you can wear it YOUR way:\n"
        "🧲 Method A: Invisible Under-Wig Magnet Sandwich (dual 32mm anti-spin magnets — zero wig creases!)\n"
        "🖨️ Method B: 100% 3D-Printed Click-In Hair Fork (zero metal hardware needed!)\n"
        "📎 Method C: Slide any 40–60mm metal alligator clip straight into the center tunnel (no glue!)\n\n"
        "Includes BOTH a Single-Color (No AMS / A1 Mini) AND a pre-split 4-Color AMS Bambu Studio .3mf profile "
        "plus an illustrated 4-page IKEA-style PDF wig attachment guide!\n\n"
        "💬 Comment LUMINE (or tap the link in bio @cosplaydad3d) for the free MakerWorld download — mobile tip: "
        "tap Collect / Save on MakerWorld so it's waiting in Bambu Studio on your PC!\n\n"
        "Which Genshin character's headpiece or prop should I engineer next? 👇\n\n"
        "#genshinimpact #genshincosplay #luminecosplay #inteyvat #3dprintedcosplay #cosplaywig #bambulab "
        "#makerworld #3dprinting #cosplayprops #bambuams #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Story Sticker, Comment-to-DM & $5/Day Desktop Meta Ads Targeting", level=2)
    for k, v in (
        ("Comment-to-DM / ManyChat Keyword:", " LUMINE  (After publishing on MakerWorld, run stamp_makerworld_url.py MW_66 <LIVE_URL> --dm-keyword LUMINE to populate exact reply & Bio Link Hub!)"),
        ("Story Link Sticker:", " Share 03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4 to Stories with link sticker 'FREE LUMINE HAIR FLOWERS STL 🌸'."),
        (
            "Desktop Meta Ads Manager ($5/day — never iOS Boost!):",
            " Narrowed AND targeting: Interest Layer 1 = (3D Printing OR Bambu Lab)  AND  "
            "Interest Layer 2 = (Cosplay, Genshin Impact, Anime, Prop Making, or Wig Styling). Ages 18-48, US/CA/UK/EU/AU.",
        ),
    ):
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")


def build_qa_proof_sheets(scratch_dir: Path, has_vanity_alt: bool) -> list[Path]:
    scratch_dir.mkdir(parents=True, exist_ok=True)
    out_sheets = []

    mw_files = [
        MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg",
        MW_DIR / ("01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg" if has_vanity_alt else "01b_Cover_Web_AuroraPrism_4x3_2400x1800.jpg"),
        MW_DIR / "02_Cover_App_3x4_1800x2400.jpg",
        MW_DIR / ("02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg" if has_vanity_alt else "02b_Cover_App_AuroraPrism_3x4_1800x2400.jpg"),
        MW_DIR / ("06_Gallery_1_Cosplay_Styling_Context_4x3.jpg" if has_vanity_alt else "06_Gallery_1_Studio_Lighting_Showcase_4x3.jpg"),
        MW_DIR / "07_Gallery_2_Feature_Callouts_4x3.jpg",
        MW_DIR / "08_Gallery_3_3Way_Wig_Attachment_Guide_4x3.jpg",
        MW_DIR / "09_Gallery_4_4Color_AMS_And_Mannequin_Fit_4x3.jpg",
        MW_DIR / "10_Gallery_5_Bambu_Single_And_4Color_AMS_Plates_4x3.jpg",
        MW_DIR / "03_RealLife_1_Hero_TealGold_4x3.jpg",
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
    p1 = scratch_dir / "MW_66_QA_MakerWorld_Covers_And_Gallery_1280.jpg"
    s1.save(p1, quality=88)
    out_sheets.append(p1)

    ig_files = [
        IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg",
        IG_DIR / ("01b_IG_Hero_CosplayVanity_4x5_1440x1800.jpg" if has_vanity_alt else "01b_IG_Hero_AuroraPrism_4x5_1440x1800.jpg"),
        IG_DIR / "02_IG_3Way_Wig_Mount_Breakdown_4x5_1440x1800.jpg",
        IG_DIR / "04_IG_4Color_AMS_And_Head_Fit_4x5_1440x1800.jpg",
        IG_DIR / "05_IG_Single_Vs_AMS_Plates_And_PDF_Guide_4x5_1440x1800.jpg",
        IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg",
        MW_DIR / "04_RealLife_2_Sculpted_SideAngle_4x3.jpg",
        MW_DIR / "05_RealLife_3_Museum_White_Kit_4x3.jpg",
    ]
    s2 = Image.new("RGB", (1280, 2 * (460 + 26) + 20), (18, 20, 24))
    d2 = ImageDraw.Draw(s2)
    cw2, ch2 = 308, 456
    for i, fp in enumerate(ig_files):
        r, c = divmod(i, 4)
        x0 = 10 + c * (cw2 + 9)
        y0 = 10 + r * (ch2 + 26)
        d2.rectangle([x0, y0, x0 + cw2, y0 + 24], fill=(42, 30, 50) if i < 6 else (28, 48, 34))
        d2.text((x0 + 6, y0 + 5), fp.name[:38], fill=(244, 244, 238))
        im = Image.open(fp).convert("RGB")
        im.thumbnail((cw2, ch2), Image.Resampling.LANCZOS)
        s2.paste(im, (x0 + (cw2 - im.width) // 2, y0 + 24 + (ch2 - im.height) // 2))
    p2 = scratch_dir / "MW_66_QA_Instagram_And_RealLife_1280.jpg"
    s2.save(p2, quality=88)
    out_sheets.append(p2)
    return out_sheets


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Stage-2 Three-Folder MakerWorld/IG/FB package for MW_66.")
    parser.add_argument("--vanity-img", type=str, default="", help="Optional QA-approved FDM-preserving Cosplay Vanity 4:3 image path.")
    parser.add_argument("--scratch-dir", type=str, default="", help="Optional scratch directory for 1280px QA contact sheets.")
    parser.add_argument("--skip-video", action="store_true", help="Skip re-encoding Rule-D GIF/MP4 if already built.")
    args = parser.parse_args()

    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Clean stale alternate cover/gallery variants if switching between vanity and aurora modes
    vanity_im: Image.Image | None = None
    if args.vanity_img and Path(args.vanity_img).exists():
        vanity_im = ImageOps.exif_transpose(Image.open(args.vanity_img)).convert("RGB")
        # Save clean copy into 02_Paint_And_Finish_Concepts/ as archival styling reference
        CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
        fit_crop(vanity_im, 2400, 1800).save(CONCEPT_DIR / "MW_66_Cosplay_Vanity_Context_4x3.jpg", quality=94)
        for stale in (
            MW_DIR / "01b_Cover_Web_AuroraPrism_4x3_2400x1800.jpg",
            MW_DIR / "02b_Cover_App_AuroraPrism_3x4_1800x2400.jpg",
            MW_DIR / "06_Gallery_1_Studio_Lighting_Showcase_4x3.jpg",
            IG_DIR / "01b_IG_Hero_AuroraPrism_4x5_1440x1800.jpg",
        ):
            if stale.exists():
                stale.unlink()
    else:
        for stale in (
            MW_DIR / "01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg",
            MW_DIR / "02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg",
            MW_DIR / "06_Gallery_1_Cosplay_Styling_Context_4x3.jpg",
            MW_DIR / "06b_Gallery_1b_Cosplay_Styling_Clean_4x3.jpg",
            IG_DIR / "01b_IG_Hero_CosplayVanity_4x5_1440x1800.jpg",
        ):
            if stale.exists():
                stale.unlink()

    has_vanity = vanity_im is not None

    print("[1/6] Polishing genuine EmberStage real-print studio photos (Zero-Halo continuous grading)...")
    hero_43 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "01_EmberStage_HERO_0deg_teal_and_gold_4x3_2400x1800.jpg")))
    museum_43 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "02_EmberStage_Shot02_0deg_lowkey_museum_4x3_2400x1800.jpg")))
    side80_43 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "03_EmberStage_Shot03_80deg_lowkey_museum_4x3_2400x1800.jpg")))
    aurora_43 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(PHOTOS_DIR / "04_EmberStage_Shot04_0deg_aurora_prism_4x3_2400x1800.jpg")))
    hero_45 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(IG_SRC_DIR / "01_EmberStage_HERO_0deg_teal_and_gold_4x5_1440x1800.jpg")))
    aurora_45 = zero_halo_studio_polish(ImageOps.exif_transpose(Image.open(IG_SRC_DIR / "04_EmberStage_Shot04_0deg_aurora_prism_4x5_1440x1800.jpg")))

    print("[2/6] Building MakerWorld_Ready/ covers, clean real-life photos & annotated 4:3 gallery slides...")
    # 01_Cover_Web_4x3 (100% genuine real studio print!)
    c_web_base = fit_crop(pad_dark_velvet_4side(hero_43, top_frac=0.22, bot_frac=0.04, side_frac=0.05), 2400, 1800, focus_xy=(0.50, 0.50))
    c_web = draw_header_and_pills(
        c_web_base,
        badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL 4-COLOR AMS  •  PDF GUIDE INCLUDED",
        title_text="LUMINE INTEYVAT FLOWERS",
        sub_text="INVISIBLE MAGNETIC WIG BAR  •  PRINTED HAIR FORK  •  ONLY ~23.5G",
        bottom_pills=["A1 MINI READY", "SINGLE OR 4-COLOR AMS", "4-PAGE PDF GUIDE"],
        top_scrim_frac=0.28,
    )
    c_web.save(MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg", quality=93)

    # 02_Cover_App_3x4 (100% genuine real studio print vertical cover!)
    c_app_base = fit_crop(pad_dark_velvet_4side(hero_45, top_frac=0.24, bot_frac=0.08, side_frac=0.08), 1800, 2400, focus_xy=(0.50, 0.50))
    c_app = draw_header_and_pills(
        c_app_base,
        badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL AMS  •  PDF GUIDE",
        title_text="LUMINE INTEYVAT",
        sub_text="MAGNET BAR  •  HAIR FORK  •  ~23.5G",
        bottom_pills=["A1 MINI", "4-COLOR AMS", "PDF GUIDE"],
        top_scrim_frac=0.28,
    )
    c_app.save(MW_DIR / "02_Cover_App_3x4_1800x2400.jpg", quality=93)

    # 01b_ / 02b_ / 06_ Alternate Context Cover & Gallery Slide 1
    if has_vanity and vanity_im is not None:
        v_43_clean = fit_crop(vanity_im, 2400, 1800, focus_xy=(0.50, 0.50))
        v_43_hdr = fit_crop(extend_vanity_vertical(vanity_im, top_frac=0.14, bot_frac=0.04), 2400, 1800, focus_xy=(0.50, 0.50))
        c_web_b = draw_header_and_pills(
            v_43_hdr,
            badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL 4-COLOR AMS  •  PDF GUIDE INCLUDED",
            title_text="LUMINE INTEYVAT FLOWERS",
            sub_text="INVISIBLE MAGNETIC WIG BAR  •  PRINTED HAIR FORK  •  ONLY ~23.5G",
            bottom_pills=["A1 MINI READY", "SINGLE OR 4-COLOR AMS", "4-PAGE PDF GUIDE"],
            top_scrim_frac=0.28,
        )
        c_web_b.save(MW_DIR / "01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg", quality=93)

        v_34 = fit_crop(extend_vanity_vertical(vanity_im, top_frac=0.38, bot_frac=0.24), 1800, 2400, focus_xy=(0.50, 0.51))
        c_app_b = draw_header_and_pills(
            v_34,
            badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL AMS  •  PDF GUIDE",
            title_text="LUMINE INTEYVAT",
            sub_text="MAGNET BAR  •  HAIR FORK  •  ~23.5G",
            bottom_pills=["A1 MINI", "4-COLOR AMS", "PDF GUIDE"],
            top_scrim_frac=0.28,
        )
        c_app_b.save(MW_DIR / "02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg", quality=93)

        g1 = draw_header_and_pills(
            v_43_hdr,
            badge_text="COSPLAY VANITY STYLING PREVIEW  •  REAL 0.16MM FDM PRINT",
            title_text="READY FOR YOUR TRAVELER WIG",
            sub_text="FEATHERWEIGHT ~23.5G  •  ZERO VISIBLE CLIPS  •  ZERO WIG CREASES",
            bottom_pills=["STYLING PREVIEW • REAL PRINT SHOWN", "FITS LEFT TEMPLE", "INCLUDES CLEAN + WIGMOUNT STLS"],
            top_scrim_frac=0.28,
        )
        g1.save(MW_DIR / "06_Gallery_1_Cosplay_Styling_Context_4x3.jpg", quality=93)
        v_43_clean.save(MW_DIR / "06b_Gallery_1b_Cosplay_Styling_Clean_4x3.jpg", quality=94)
    else:
        c_web_b_base = fit_crop(pad_dark_velvet_4side(aurora_43, top_frac=0.22, bot_frac=0.04, side_frac=0.05), 2400, 1800, focus_xy=(0.50, 0.50))
        c_web_b = draw_header_and_pills(
            c_web_b_base,
            badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL 4-COLOR AMS  •  PDF GUIDE INCLUDED",
            title_text="LUMINE INTEYVAT FLOWERS",
            sub_text="INVISIBLE MAGNETIC WIG BAR  •  PRINTED HAIR FORK  •  ONLY ~23.5G",
            bottom_pills=["A1 MINI READY", "SINGLE OR 4-COLOR AMS", "4-PAGE PDF GUIDE"],
            top_scrim_frac=0.28,
        )
        c_web_b.save(MW_DIR / "01b_Cover_Web_AuroraPrism_4x3_2400x1800.jpg", quality=93)

        c_app_b_base = fit_crop(pad_dark_velvet_4side(aurora_45, top_frac=0.24, bot_frac=0.08, side_frac=0.08), 1800, 2400, focus_xy=(0.50, 0.50))
        c_app_b = draw_header_and_pills(
            c_app_b_base,
            badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL AMS  •  PDF GUIDE",
            title_text="LUMINE INTEYVAT",
            sub_text="MAGNET BAR  •  HAIR FORK  •  ~23.5G",
            bottom_pills=["A1 MINI", "4-COLOR AMS", "PDF GUIDE"],
            top_scrim_frac=0.28,
        )
        c_app_b.save(MW_DIR / "02b_Cover_App_AuroraPrism_3x4_1800x2400.jpg", quality=93)

        # Gallery 1: Side-by-side Teal & Gold vs Cool Aurora Real Studio Prints!
        l_crop = fit_crop(pad_dark_velvet_4side(hero_43, top_frac=0.22, bot_frac=0.06, side_frac=0.04), 1196, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
        r_crop = fit_crop(pad_dark_velvet_4side(aurora_43, top_frac=0.22, bot_frac=0.06, side_frac=0.04), 1196, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
        g1 = Image.new("RGB", (2400, 1800), C_VELVET)
        g1.paste(l_crop, (0, 0))
        g1.paste(r_crop, (1204, 0))
        ImageDraw.Draw(g1).rectangle([1197, 450, 1203, 1600], fill=(123, 196, 242))
        g1 = draw_header_and_pills(
            g1,
            badge_text="100% REAL 0.16MM MATTE WHITE PLA PRINT  •  ZERO SANDING OR PAINTING",
            title_text="CRISP SCULPTED PETAL FACETS",
            sub_text="STUNNING IN RAW PEARL/MATTE WHITE PLA — OR PRE-SPLIT 4-COLOR AMS!",
            bottom_pills=["FACE-UP 0-MARK FRONT", "UNDER-WIG MAGNET BAR", "CLICK-IN PRINTED HAIR FORK"],
            top_scrim_frac=0.27,
        )
        g1 = draw_label_pill(g1, 600, 1550, "WARM STUDIO LIGHTING", border_rgb=C_GOLD, size=28)
        g1 = draw_label_pill(g1, 1800, 1550, "COOL AURORA LIGHTING", border_rgb=C_SKY, size=28)
        g1.save(MW_DIR / "06_Gallery_1_Studio_Lighting_Showcase_4x3.jpg", quality=93)

    # 03_..05b Clean Un-Annotated Real-Life Photos (ZERO text, ZERO lines, ZERO bg swaps!)
    fit_crop(hero_43, 2400, 1800).save(MW_DIR / "03_RealLife_1_Hero_TealGold_4x3.jpg", quality=94)
    fit_crop(side80_43, 2400, 1800).save(MW_DIR / "04_RealLife_2_Sculpted_SideAngle_4x3.jpg", quality=94)
    fit_crop(museum_43, 2400, 1800).save(MW_DIR / "05_RealLife_3_Museum_White_Kit_4x3.jpg", quality=94)
    fit_crop(aurora_43, 2400, 1800).save(MW_DIR / "05b_RealLife_4_Aurora_Prism_Glow_4x3.jpg", quality=94)

    # 07_Gallery_2: Feature Callouts on real studio Hero photo
    g2 = build_callout_slide(hero_43)
    g2.save(MW_DIR / "07_Gallery_2_Feature_Callouts_4x3.jpg", quality=93)

    # 08_Gallery_3: 3-Way Wig Attachment Master Poster framed cleanly in 2400x1800 4:3
    how_poster = Image.open(PHOTOS_DIR / "05_Lumine_Wig_Attachment_How_It_Works_Guide.jpg").convert("RGB")
    # Crop off its older top 98px banner so our unified MakerWorld DIN header looks ultra-cohesive!
    how_body = how_poster.crop((0, 98, how_poster.width, how_poster.height))
    g3 = build_framed_board_4x3(
        how_body,
        badge="4-PAGE ILLUSTRATED PDF GUIDE INCLUDED  •  PICK ANY 1 METHOD!",
        title="HOW THE 3-WAY WIG MOUNT WORKS",
        sub="METHOD A: INVISIBLE MAGNETS  •  METHOD B: PRINTED FORK  •  METHOD C: HAIR CLIP",
        pills=["NO CLIPS OR WIG CREASES", "ZERO METAL PARTS NEEDED", "SEW-IN EYELETS INCLUDED"],
        border_rgb=C_EMERALD,
    )
    g3.save(MW_DIR / "08_Gallery_3_3Way_Wig_Attachment_Guide_4x3.jpg", quality=93)

    # 09_Gallery_4: 4-Color AMS & Adult Head Mannequin Fit Proof
    g4 = build_4panel_ams_and_fit_slide_4x3()
    g4.save(MW_DIR / "09_Gallery_4_4Color_AMS_And_Mannequin_Fit_4x3.jpg", quality=93)

    # 10_Gallery_5: Bambu Studio Single-Color vs 4-Color AMS Plate Breakdown
    single_3mf = BMF_DIR / "Lumine_Inteyvat_Hair_Flowers_SingleColor_Profile.3mf"
    ams_3mf = BMF_DIR / "Lumine_Inteyvat_Hair_Flowers_4Color_AMS_Profile.3mf"
    g5 = build_bambu_profiles_slide_4x3(single_3mf, ams_3mf)
    g5.save(MW_DIR / "10_Gallery_5_Bambu_Single_And_4Color_AMS_Plates_4x3.jpg", quality=93)

    # Copy Documentation PDF, BOTH verified .3mf profiles, and the 3 engineered STLs right into MakerWorld_Ready/!
    src_pdf = DOCS_DIR / "Lumine_Inteyvat_Wig_Attachment_And_Print_Guide.pdf"
    shutil.copy2(src_pdf, MW_DIR / "12_DOC_Lumine_Wig_Attachment_And_Print_Guide.pdf")
    shutil.copy2(single_3mf, MW_DIR / single_3mf.name)
    shutil.copy2(ams_3mf, MW_DIR / ams_3mf.name)
    for stl_name in (
        "Lumine_Inteyvat_Hair_Flowers_WigMount_mm.stl",
        "Lumine_Inteyvat_Hair_Flowers_Wig_Hardware_Kit_mm.stl",
        "Lumine_Inteyvat_Hair_Flowers_Clean_mm.stl",
    ):
        shutil.copy2(STL_DIR / stl_name, MW_DIR / stl_name)

    # 3. Rule-D Optical-Flow Sinusoidal Front Show-Face Pendulum GIF + IG 4:5 MP4 + FB 4:3 Clean MP4
    out_gif = MW_DIR / "11_Gallery_6_360_Front_ShowFace_Pendulum.gif"
    out_ig_mp4 = IG_DIR / "03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4"
    tmp_fb_mp4 = PROJ_DIR / "04_Blender_Working" / "_tmp_mw66_fb_clean_pendulum.mp4"
    if not args.skip_video or not out_gif.exists() or not out_ig_mp4.exists():
        print("[3/6] Encoding Rule-D Optical-Flow Front Show-Face Pendulum GIF (<13.5MB) + IG 4:5 & FB 4:3 MP4s...")
        build_rule_d_pendulum_media(
            src_4x3=PHOTOS_DIR / "06_EmberStage_360_Spin_4x3.mp4",
            src_4x5=IG_SRC_DIR / "06_EmberStage_360_Spin_4x5.mp4",
            out_gif_4x3=out_gif,
            out_mp4_4x5=out_ig_mp4,
            out_mp4_fb_4x3=tmp_fb_mp4,
            t_start=6.00,
            t_end=7.75,
        )
        print(
            f"      GIF={out_gif.stat().st_size / 1e6:.2f} MB | "
            f"IG_MP4={out_ig_mp4.stat().st_size / 1e6:.2f} MB | "
            f"FB_MP4={tmp_fb_mp4.stat().st_size / 1e6:.2f} MB"
        )
    else:
        print("[3/6] Skipping video re-encode (--skip-video).")

    # 4. Write 00_MAKERWORLD_UPLOAD_ANSWERS.docx & Instagram_Ready/ 4:5 suite
    print("[4/6] Writing 00_MAKERWORLD_UPLOAD_ANSWERS.docx & Instagram_Ready/ native 4:5 suite...")
    write_makerworld_upload_answers_docx(MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", has_vanity_alt=has_vanity)
    build_instagram_suite(hero_45, aurora_45, vanity_im, single_3mf, ams_3mf)

    # 5. Build Facebook_And_Community_Ready/ via official repo script + install clean Rule-D pendulum MP4!
    print("[5/6] Running build_facebook_community_ready.py MW_66 --archetype cosplay_led...")
    saved_fb_vid = None
    if args.skip_video and (FB_DIR / "04_FB_Clean_Video.mp4").exists():
        saved_fb_vid = PROJ_DIR / "04_Blender_Working" / "_tmp_keep_fb_vid.mp4"
        shutil.copy2(FB_DIR / "04_FB_Clean_Video.mp4", saved_fb_vid)
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_66", "--archetype", "cosplay_led"],
        check=True,
    )
    if saved_fb_vid and saved_fb_vid.exists():
        shutil.copy2(saved_fb_vid, FB_DIR / "04_FB_Clean_Video.mp4")
        saved_fb_vid.unlink()
    # Tailor generic 'wearable_armor' boilerplate inside 00_FACEBOOK_GROUP_BRAG_GUIDE.docx for this wig hairpiece!
    fb_docx_p = FB_DIR / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx_p.exists():
        fdoc = docx.Document(fb_docx_p)
        replacements = [
            (
                "Fresh cosplay armor/prop pull off the Bambu plate with hidden strap geometry and clean watertight walls!",
                "Fresh Lumine Inteyvat cosplay wig hairpiece pull off the Bambu plate (~23.5g!) with a hidden 5-in-1 wig mount and silky Face-UP petals!",
            ),
            (
                "ILLUSTRATED 4-PAGE STEP-BY-STEP PDF WIG ATTACHMENT & PRINT GUIDE INCLUDED (see the Documentation section below)! ",
                "",
            ),
            (
                "Key convention-wearable details:",
                "5-in-1 cosplay wig attachment options (plus a 4-page illustrated PDF wig guide included!):",
            ),
        ]
        for para in fdoc.paragraphs:
            for old_s, new_s in replacements:
                if old_s in para.text:
                    para.text = para.text.replace(old_s, new_s)
        fdoc.save(fb_docx_p)
        print("      Polished Facebook brag guide prose for cosplay wig hairpiece (0 URLs in main post bodies).")
    if tmp_fb_mp4.exists():
        shutil.copy2(tmp_fb_mp4, FB_DIR / "04_FB_Clean_Video.mp4")
        tmp_fb_mp4.unlink()
        print("      Installed clean Rule-D front show-face pendulum MP4 into Facebook_And_Community_Ready/04_FB_Clean_Video.mp4!")

    # 6. Build compact 1280px QA proof sheets if scratch dir requested
    if args.scratch_dir:
        print("[6/6] Building 1280px QA proof sheets...")
        sheets = build_qa_proof_sheets(Path(args.scratch_dir), has_vanity_alt=has_vanity)
        for sp in sheets:
            print(f"      QA Sheet: {sp} ({sp.stat().st_size // 1024} KB)")

    print("[DONE] Complete Stage-2 Three-Folder MakerWorld / Instagram / Facebook package built for MW_66!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
