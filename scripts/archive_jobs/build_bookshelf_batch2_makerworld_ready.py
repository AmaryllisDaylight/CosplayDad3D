#!/usr/bin/env python3
"""
Builds Complete Stage-2 Three-Folder Distribution Packages
(`MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/`)
for Batch 2 of the `@CosplayDad3D` Shelf-Edge Companions (Bookshelf Buddies):
  - MW_82_Sleeping_Shelf_Highland_Cow
  - MW_83_Floppy_Eared_Basset_Hound_Pup
  - MW_85_Perched_Shelf_Edge_Little_Owl
  - MW_90_Perching_Mischievous_Goblin

Features:
  - Authentic retouched EmberStage real painted studio covers (01_/02_) +
    FDM-layer-preserving walnut bookshelf ledge alternate covers (01b_/02b_)
  - 4 clean un-annotated real camera angles (03_-05b_) with ZERO text/lines/bg swap
  - Rule-D audited seamless turnaround videos & <13.5 MB MakerWorld GIFs
    (front-arc optical-flow pendulums for riser-supported MW_82/MW_83;
     full 360-degree hero-indexed loops for MW_85/MW_90!)
  - Real .3mf plate preview + 3-angle detail card (08_) + radial callouts (07_)
  - Strict <=50-char titles, 100% IP-safe tags (zero D&D/GW/WotC trademarks),
    AIGC=Yes / Exclusive Program=OFF guardrail (Tripo base sculpts).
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
from typing import Any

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
MW_MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_CYAN = (66, 206, 245)
C_VELVET = (8, 10, 14)
C_CARD = (14, 19, 27)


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
    focus_xy: tuple[float, float] = (0.50, 0.50),
    zoom: float = 1.0,
) -> Image.Image:
    w, h = im.size
    tr = tw / float(th)
    sr = w / float(h)
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - cw / 2.0, 0, w - cw)))
    y0 = int(round(np.clip(cy - ch / 2.0, 0, h - ch)))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize(
        (tw, th), Image.Resampling.LANCZOS
    )


def pad_dark_4side(
    im: Image.Image,
    top_frac: float = 0.14,
    bot_frac: float = 0.04,
    side_frac: float = 0.02,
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
        band = max(18, int(h * 0.08))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(18, int(h * 0.08))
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
    dark = np.array([[[9.0, 12.0, 17.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.84, opacity: float = 0.84) -> Image.Image:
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
    top_scrim_frac: float = 0.29,
) -> Image.Image:
    canvas = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.91)
    if bottom_pills:
        canvas = apply_bottom_scrim(canvas, start_frac=0.84, opacity=0.84)
    canvas = canvas.convert("RGBA")
    w, h = canvas.size
    portrait = h > w

    badge_sz = 39 if not portrait else 34
    title_sz = 138 if not portrait else 108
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

    y_top = int(h * (0.056 if not portrait else 0.056))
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
    sy = ty + tb[3] + int(h * 0.013) - sb[1]

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, y_top + 6, px0 + pw, y_top + ph + 6], radius=ph // 2, fill=(0, 0, 0, 165))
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
        p_sz = 31 if not portrait else 26
        f_p = load_din(p_sz, 700, 86)
        gap = 16
        bpad_x, bpad_y = 22, 11
        items = []
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
        tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        while tot_w > w * 0.90 and p_sz > 19:
            p_sz -= 2
            f_p = load_din(p_sz, 700, 86)
            bpad_x, bpad_y = max(14, bpad_x - 2), max(8, bpad_y - 1)
            items = []
            for txt in bottom_pills:
                b = f_p.getbbox(txt)
                items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
            tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        cx = (w - tot_w) // 2
        by0 = int(h * 0.942) - items[0][3]
        for idx, (txt, b, bw_i, bh_i) in enumerate(items):
            bdr = C_EMERALD if idx == 0 else (C_GOLD if idx == 1 else C_CYAN)
            od.rounded_rectangle(
                [cx, by0, cx + bw_i, by0 + bh_i],
                radius=bh_i // 2,
                fill=(13, 18, 25, 238),
                outline=(*bdr, 225),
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
    border_rgb: tuple[int, int, int] = C_EMERALD,
    size: int = 24,
) -> Image.Image:
    work = im.convert("RGBA")
    ov = Image.new("RGBA", work.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + int(size * 1.45), th + int(size * 0.74)
    x0, y0 = int(cx - pw // 2), int(cy - ph // 2)
    od.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(10, 14, 20, 238), outline=(*border_rgb, 248), width=3)
    od.text((x0 + (pw - tw) // 2 - bb[0], y0 + (ph - th) // 2 - bb[1]), text, font=f, fill=(246, 250, 255, 255))
    return Image.alpha_composite(work, ov).convert("RGB")


def build_callout_slide(
    hero_path: Path,
    series_upper: str,
    title_text: str,
    sub_text: str,
    callouts: list[tuple[str, float, tuple[float, float], str, str, tuple[int, int, int]]],
    bottom_pills: list[str],
    pad_4side: tuple[float, float, float] = (0.18, 0.08, 0.14),
    focus_xy: tuple[float, float] = (0.50, 0.50),
) -> Image.Image:
    raw = Image.open(hero_path).convert("RGB")
    padded = pad_dark_4side(raw, *pad_4side)
    base = fit_crop(padded, 2400, 1800, focus_xy=focus_xy, zoom=1.0)
    base = draw_header_and_pills(
        base,
        badge_text=f"{series_upper}  •  ENGINEERED SHELF FIT",
        title_text=title_text,
        sub_text=sub_text,
        bottom_pills=bottom_pills,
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

    pill_w = 505
    pill_h = 108
    for side, py_f, (tx_f, ty_f), c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.036) if side == "L" else int(w - w * 0.036 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h

        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = anchor_x + (48 if side == "L" else -48)

        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(0, 0, 0, 190), width=9)
        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 246), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 232), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

        pd.rounded_rectangle(
            [px0, py0, px1, py1],
            radius=22,
            fill=(13, 17, 23, 244),
            outline=(*acc, 235),
            width=3,
        )
        pd.text((px0 + 22, py0 + 18), c_title, font=f_head, fill=(248, 251, 255, 255))
        pd.text((px0 + 22, py0 + 62), c_sub, font=f_sub, fill=(208, 217, 228, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def extract_3mf_plate_image(bmf: Path, entry: str = "Metadata/plate_1.png") -> Image.Image | None:
    if not bmf.exists():
        return None
    with zipfile.ZipFile(bmf, "r") as zf:
        if entry not in zf.namelist():
            return None
        raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (26, 32, 42, 255))
    bg.alpha_composite(raw)
    return bg.convert("RGB")


def build_angles_and_plate_slide_4x3(
    photo_a: Path,
    photo_b: Path,
    bmf_path: Path,
    series_upper: str,
    cfg: dict[str, Any],
) -> Image.Image:
    """High-converting 3-panel engineering & printability showcase: 2 real alternate angles + real Bambu .3mf plate card!"""
    canvas = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d = ImageDraw.Draw(canvas)

    # Left & Middle: 2 crisp real painted studio angles
    p_w, p_h = 720, 680
    y_top = 445
    xs = [72, 840, 1608]

    im_a = fit_crop(Image.open(photo_a).convert("RGB"), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.04)
    im_b = fit_crop(Image.open(photo_b).convert("RGB"), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.04)
    canvas.paste(im_a, (xs[0], y_top))
    canvas.paste(im_b, (xs[1], y_top))
    d.rectangle([xs[0], y_top, xs[0] + p_w, y_top + p_h], outline=C_GOLD, width=4)
    d.rectangle([xs[1], y_top, xs[1] + p_w, y_top + p_h], outline=C_CYAN, width=4)

    # Right: Real Bambu Studio .3mf plate preview card
    plate_im = extract_3mf_plate_image(bmf_path)
    plate_card = Image.new("RGB", (p_w, p_h), (20, 26, 36))
    pd = ImageDraw.Draw(plate_card)
    for gx in range(60, p_w, 60):
        pd.line([(gx, 0), (gx, p_h)], fill=(28, 36, 48), width=1)
    for gy in range(60, p_h, 60):
        pd.line([(0, gy), (p_w, gy)], fill=(28, 36, 48), width=1)
    if plate_im is not None:
        pt = plate_im.copy()
        pt.thumbnail((p_w - 80, p_h - 140), Image.Resampling.LANCZOS)
        plate_card.paste(pt, ((p_w - pt.width) // 2, (p_h - pt.height) // 2 + 12))
    canvas.paste(plate_card, (xs[2], y_top))
    d.rectangle([xs[2], y_top, xs[2] + p_w, y_top + p_h], outline=C_EMERALD, width=4)

    # Bottom wide engineering & print spec card
    d.rounded_rectangle([72, 1158, 2328, 1554], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d.text((108, 1184), cfg["plate_card_heading"], font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate(cfg["plate_card_bullets"]):
        d.text((108, 1252 + i * 70), ln, font=load_din(27, 600, 88), fill=(238, 244, 252))

    canvas = draw_header_and_pills(
        canvas,
        badge_text=f"{series_upper}  •  1-PIECE BAMBU STUDIO .3MF INCLUDED",
        title_text="360° DETAIL & READY-TO-PRINT .3MF",
        sub_text=cfg["plate_slide_sub"],
        bottom_pills=["FITS A1 MINI & ALL BAMBU", "TREE SUPPORTS POP CLEAN", "ANTIQUE BRONZE RECIPE IN DESC"],
        top_scrim_frac=0.24,
    )
    canvas = draw_label_pill(canvas, xs[0] + p_w // 2, y_top + 42, cfg["angle_a_label"], border_rgb=C_GOLD, size=23)
    canvas = draw_label_pill(canvas, xs[1] + p_w // 2, y_top + 42, cfg["angle_b_label"], border_rgb=C_CYAN, size=23)
    canvas = draw_label_pill(canvas, xs[2] + p_w // 2, y_top + 42, "INCLUDED BAMBU STUDIO .3MF PLATE", border_rgb=C_EMERALD, size=23)
    return canvas


def build_ig_spec_slide_4x5(
    photo_b: Path,
    bmf_path: Path,
    series_upper: str,
    cfg: dict[str, Any],
) -> Image.Image:
    """Native 1440x1800 Instagram Slide 5: Real Alternate Angle + Bambu .3MF Plate + Key Print Specs."""
    canvas = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d = ImageDraw.Draw(canvas)

    pw, ph = 652, 580
    y0 = 424
    im_b = fit_crop(Image.open(photo_b).convert("RGB"), pw, ph, focus_xy=(0.50, 0.50), zoom=1.04)
    canvas.paste(im_b, (48, y0))
    d.rectangle([48, y0, 48 + pw, y0 + ph], outline=C_CYAN, width=4)

    plate_im = extract_3mf_plate_image(bmf_path)
    pcard = Image.new("RGB", (pw, ph), (20, 26, 36))
    pd = ImageDraw.Draw(pcard)
    for gx in range(56, pw, 56):
        pd.line([(gx, 0), (gx, ph)], fill=(28, 36, 48), width=1)
    for gy in range(56, ph, 56):
        pd.line([(0, gy), (pw, gy)], fill=(28, 36, 48), width=1)
    if plate_im is not None:
        pt = plate_im.copy()
        pt.thumbnail((pw - 60, ph - 120), Image.Resampling.LANCZOS)
        pcard.paste(pt, ((pw - pt.width) // 2, (ph - pt.height) // 2 + 12))
    canvas.paste(pcard, (740, y0))
    d.rectangle([740, y0, 740 + pw, y0 + ph], outline=C_EMERALD, width=4)

    d.rounded_rectangle([48, 1038, 1392, 1574], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d.text((84, 1068), "PRE-SLICED BAMBU .3MF & PAINT RECIPE", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate(cfg["ig_spec_bullets"]):
        d.text((84, 1142 + i * 84), ln, font=load_din(27, 600, 88), fill=(242, 248, 255))

    canvas = draw_header_and_pills(
        canvas,
        badge_text=f"{series_upper}  •  1-PIECE EASY PRINT",
        title_text="READY-TO-PRINT .3MF",
        sub_text=cfg["plate_slide_sub"],
        bottom_pills=["FITS A1 MINI & P2S", "0.00MM-ROCK BASE", "FREE ON MAKERWORLD"],
        top_scrim_frac=0.24,
    )
    canvas = draw_label_pill(canvas, 48 + pw // 2, y0 + 42, cfg["angle_b_label"], border_rgb=C_CYAN, size=22)
    canvas = draw_label_pill(canvas, 740 + pw // 2, y0 + 42, "BAMBU STUDIO .3MF PLATE", border_rgb=C_EMERALD, size=22)
    return canvas


def build_ig_cta_slide(
    hero_path: Path,
    series_upper: str,
    cta_headline: str,
    model_sub: str,
) -> Image.Image:
    bg = Image.open(hero_path).convert("RGB").filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Brightness(bg).enhance(0.34)
    bg = fit_crop(bg, 1440, 1800)
    fg = pad_dark_4side(Image.open(hero_path).convert("RGB"), 0.08, 0.08, 0.04)
    fg_crop = fit_crop(fg, 860, 860, focus_xy=(0.50, 0.50), zoom=1.06)

    canvas = bg.convert("RGBA")
    w, h = canvas.size
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    bx0, by0 = (w - 860) // 2, 415
    cd.rounded_rectangle([bx0 - 8, by0 - 8, bx0 + 868, by0 + 868], radius=48, fill=(*C_EMERALD, 255))

    mask = Image.new("L", (860, 860), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 860, 860], radius=42, fill=255)
    canvas.alpha_composite(card)
    canvas.paste(fg_crop, (bx0, by0), mask)

    f_top = load_din(40, 700, 85)
    f_big = load_din(88, 700, 84)
    f_mid = load_din(48, 700, 85)
    f_cta = load_din(52, 700, 85)
    f_sub = load_din(35, 600, 86)

    d = ImageDraw.Draw(canvas)

    def center_txt(y: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        b = font.getbbox(txt)
        tw = b[2] - b[0]
        d.text(((w - tw) // 2 - b[0], y - b[1]), txt, font=font, fill=fill)

    center_txt(90, f"{series_upper}  •  FREE STL + .3MF", f_top, (*C_EMERALD, 255))
    center_txt(162, cta_headline, f_big, (250, 252, 255, 255))
    center_txt(278, model_sub, f_mid, (*C_GOLD, 255))

    pw, ph = 1140, 134
    px0, py0 = (w - pw) // 2, 1365
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*C_EMERALD, 255))
    cta_txt = "DOWNLOAD FREE ON MAKERWORLD"
    cb = f_cta.getbbox(cta_txt)
    d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], py0 + 38 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    center_txt(1552, 'Search "@CosplayDad3D" or Tap Link in Bio!', f_mid, (250, 252, 255, 255))
    center_txt(1638, "Collect All Dragons, Critters & Shelf Sitters  •  1-Piece Print", f_sub, (190, 202, 218, 255))
    return canvas.convert("RGB")


def polish_video_frame(im: Image.Image) -> Image.Image:
    """Gentle continuous zero-halo dark-backdrop cleanup for video frames."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    bg_w = np.clip((38.0 - lum) / 24.0, 0.0, 1.0)
    arr = arr * (1.0 - 0.28 * bg_w[..., None])
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.04)


def build_rule_d_videos_and_gif(
    src_4x3: Path,
    src_4x5: Path,
    out_gif_4x3: Path,
    out_mp4_4x3: Path,
    out_mp4_4x5: Path,
    mode: str,
    t_hero: float,
    t_start: float = 0.0,
    t_end: float = 3.4,
) -> None:
    """
    Rule-D Audited Video & GIF Builder:
      - mode == 'pendulum': Extracts clean front show-face [t_start, t_end], optical-flow
        interpolates to 60fps, and builds sinusoidal pendulum starting at t_hero!
      - mode == 'full360': Extracts full 360 rotation, optical-flow smooths to 30fps,
        and rotates frame index so Frame 0 opens dead-center at t_hero!
    """
    def process_stream(src_mp4: Path, out_w: int, out_h: int) -> list[Image.Image]:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            interp_mp4 = td_p / "smooth.mp4"
            if mode == "pendulum":
                dur = max(1.0, t_end - t_start)
                vf = f"scale={out_w}:{out_h}:flags=lanczos,minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
                cmd = ["ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-t", f"{dur:.2f}", "-i", str(src_mp4),
                       "-vf", vf, "-an", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(interp_mp4)]
            else:
                # Full 360 loop: 30fps crisp scale (already smooth 20fps continuous turntable -> smooth 30fps!)
                vf = f"scale={out_w}:{out_h}:flags=lanczos,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
                cmd = ["ffmpeg", "-y", "-i", str(src_mp4), "-vf", vf, "-an", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(interp_mp4)]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            subprocess.run(["ffmpeg", "-y", "-i", str(interp_mp4), "-q:v", "2", str(td_p / "f_%04d.jpg")], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            raw_files = sorted(td_p.glob("f_*.jpg"))
            if len(raw_files) > 20:
                raw_files = raw_files[1:-1]
            return [polish_video_frame(Image.open(p)) for p in raw_files]

    def sample_sequence(frames: list[Image.Image], n_per_cycle: int, cycles: int) -> list[int]:
        n = len(frames)
        if mode == "pendulum":
            # Map t_hero fraction inside [t_start, t_end]
            hero_u = float(np.clip((t_hero - t_start) / max(0.2, (t_end - t_start)), 0.15, 0.85))
            # Find phase offset so u(0) == hero_u: hero_u = 0.5 + 0.5*sin(phi0)
            phi0 = math.asin(max(-1.0, min(1.0, 2.0 * hero_u - 1.0)))
            idxs = []
            for _ in range(cycles):
                for k in range(n_per_cycle):
                    phase = phi0 + 2.0 * math.pi * (k / float(n_per_cycle))
                    u = 0.5 + 0.5 * math.sin(phase)
                    idxs.append(max(0, min(n - 1, int(round(u * (n - 1))))))
            return idxs
        else:
            # Full 360: start at t_hero (frames @ 30fps -> idx0 = int(round(t_hero * 30)))
            idx0 = int(round(t_hero * 30.0)) % n
            idxs = []
            for _ in range(cycles):
                for k in range(n_per_cycle):
                    fi = (idx0 + int(round((k / float(n_per_cycle)) * n))) % n
                    idxs.append(fi)
            return idxs

    print(f"    [VIDEO] Building Rule-D {mode} (t_hero={t_hero:.1f}s) from {src_4x3.name}...", flush=True)
    f43 = process_stream(src_4x3, 1280, 960)

    # 1. MakerWorld & FB 4:3 MP4 (30 fps)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        if mode == "pendulum":
            idxs = sample_sequence(f43, n_per_cycle=192, cycles=2)  # 12.8s
        else:
            idxs = sample_sequence(f43, n_per_cycle=270, cycles=1)  # 9.0s full 360
        for i, fi in enumerate(idxs):
            f43[fi].save(td_p / f"p_{i:04d}.jpg", quality=93)
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "30", "-i", str(td_p / "p_%04d.jpg"),
             "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart", str(out_mp4_4x3)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    # 2. MakerWorld 4:3 GIF (strictly < 13.5 MB!)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for gw, gh, gfps, gcols, cyc_sec in ((640, 480, 12, 128, 6.4), (580, 435, 11, 112, 6.4), (520, 390, 10, 96, 6.0)):
            n_cyc = int(round(cyc_sec * gfps))
            idxs_g = sample_sequence(f43, n_per_cycle=n_cyc, cycles=1)
            for old in td_p.glob("g_*.png"):
                old.unlink()
            for i, fi in enumerate(idxs_g):
                f43[fi].resize((gw, gh), Image.Resampling.LANCZOS).save(td_p / f"g_{i:04d}.png")
            pal = td_p / "pal.png"
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(gfps), "-i", str(td_p / "g_%04d.png"),
                 "-vf", f"palettegen=max_colors={gcols}:stats_mode=diff", str(pal)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(gfps), "-i", str(td_p / "g_%04d.png"), "-i", str(pal),
                 "-lavfi", "[0:v][1:v] paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                 "-loop", "0", str(out_gif_4x3)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if out_gif_4x3.stat().st_size <= 13.5 * 1024 * 1024:
                break
    assert out_gif_4x3.stat().st_size < 14.0 * 1024 * 1024, f"GIF > 14MB: {out_gif_4x3.stat().st_size}"

    # 3. Instagram 4:5 MP4 (1080x1350, 30 fps)
    f45 = process_stream(src_4x5, 1080, 1350)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        if mode == "pendulum":
            idxs_ig = sample_sequence(f45, n_per_cycle=192, cycles=2)
        else:
            idxs_ig = sample_sequence(f45, n_per_cycle=270, cycles=1)
        for i, fi in enumerate(idxs_ig):
            f45[fi].save(td_p / f"ig_{i:04d}.jpg", quality=93)
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "30", "-i", str(td_p / "ig_%04d.jpg"),
             "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart", str(out_mp4_4x5)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    print(f"    [VIDEO OK] GIF={out_gif_4x3.stat().st_size/1e6:.2f}MB | MW_MP4={out_mp4_4x3.stat().st_size/1e6:.2f}MB | IG_MP4={out_mp4_4x5.stat().st_size/1e6:.2f}MB", flush=True)


def write_makerworld_docx(out_path: Path, cfg: dict[str, Any], series_name: str, series_tag: str) -> None:
    titles: list[str] = cfg["mw_titles"]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    # Guardrail: verify zero banned IP keywords
    all_tags = f"{cfg['tags']}, {series_tag}, bookshelfbuddies, cosplaydad3d"
    for banned in ("warhammer", "citadel", "dnd", "dungeons and dragons", "battletech", "kill team"):
        assert banned not in all_tags.lower(), f"Banned IP tag '{banned}' found in {cfg['code']}!"
        assert banned not in cfg["desc_lead"].lower(), f"Banned IP term '{banned}' found in {cfg['code']} desc!"

    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — MakerWorld Copy-Paste Upload Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "STAGE 2 COMPLETE — READY TO PUBLISH! Everything you need is right inside this single MakerWorld_Ready/ folder — "
        "you do NOT need to hunt in any other folder! Open MakerWorld Upload and go top-to-bottom:"
    ).bold = True

    doc.add_heading("Section 1 — Top Upload & Raw Model File", level=2)
    for k, v in [
        ("Model Type Radio:", " Original"),
        ("Drag Into Raw Model Files:", f" {cfg['stl_name']}  (right inside this folder! Do NOT upload _v1.stl!)"),
        ("1-Line File Note:", f" {cfg['stl_note']}"),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image Upload Map (All In This Folder)", level=2)
    map_rows = [
        (
            "* Web/App cover 4:3 (Pick EITHER — Dark Studio OR Bookshelf!)",
            "01_Cover_Web_4x3_2400x1800.jpg   [100% Real Painted Dark Studio Cover]\n"
            "OR  01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg   [FDM-Layer-Preserving Walnut Bookshelf Cover]",
        ),
        (
            "App cover 3:4 (Bambu Handy — match your 01 / 01b choice)",
            "02_Cover_App_3x4_1800x2400.jpg   [Dark Studio 3:4]\n"
            "OR  02b_Cover_App_Bookshelf_3x4_1800x2400.jpg   [FDM-Layer-Preserving Bookshelf 3:4]",
        ),
        (
            "* Real life photos (Select ALL 4 — 100% unedited camera photos, zero text, zero bg swap!)",
            "03_RealLife_1_Painted_Studio_Hero_4x3.jpg\n"
            "04_RealLife_2_Painted_3Quarter_Angle_4x3.jpg\n"
            "05_RealLife_3_Painted_Alternate_Angle_4x3.jpg\n"
            "05b_RealLife_4_Dramatic_Lighting_4x3.jpg",
        ),
        (
            "Model Pictures (Public Swipe Carousel — Select in this exact order!)",
            "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg   (or clean 06b_Gallery_1b_Bookshelf_Clean_4x3.jpg)\n"
            "10_Gallery_5_360_Turnaround.gif\n"
            "07_Gallery_2_Feature_Callouts_4x3.jpg\n"
            "08_Gallery_3_360_Detail_And_Bambu_Plate_4x3.jpg\n"
            "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg\n"
            "03_RealLife_1_Painted_Studio_Hero_4x3.jpg\n"
            "04_RealLife_2_Painted_3Quarter_Angle_4x3.jpg",
        ),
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

    doc.add_heading("Section 3 — Model Name, Category, Series Collection & IP-Safe Tags", level=2)
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (Pick 1 — all verified <= 50 chars):").bold = True
    for idx, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if idx == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    for k, v in [
        ("* Category:", f" {cfg['category']}"),
        (
            "MakerWorld Collection Tie-In:",
            f" Add this upload to your public MakerWorld Collection named '{series_name} — Bookshelf Sitters & Nooks' "
            "so MakerWorld automatically shows a 'Part of Collection' carousel linking all your critters, dragons & fantasy sitters!",
        ),
        ("Tags (Copy-paste comma-separated — 100% IP-safe):", f" {all_tags}"),
        (
            "* License (Standard Digital File License — all 4 radios):",
            " No  /  No  /  No  /  No  (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)",
        ),
        ("* Visibility:", " Public"),
        (
            "IMPORTANT — ZERO-TROUBLE MAKERWORLD COMPLIANCE (AIGC / Exclusive Program Guardrail):",
            " 1) Leave 'Join Exclusive Model Program' UNCHECKED / OFF (03_Tripo_Raw_90MB/ base sculpt present — MakerWorld excludes "
            "AI-assisted base meshes from Exclusive; standard Public uploads still earn 100% normal download & Boost points with zero clawback risk!).  "
            "2) Check 'AI-Generated (AIGC)' -> YES if prompted.  "
            "3) Real Life Photos (03_-05b_) & Step 3 Print Profile Cover (03_/04_) are 100% un-composited genuine camera photos.",
        ),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading(cfg["desc_heading"], level=2)
    doc.add_paragraph(cfg["desc_lead"])

    doc.add_heading("Engineered Shelf Fit & Sculpt Highlights", level=3)
    for bk, bv in cfg["desc_bullets"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("How to Achieve the Antique Cast-Bronze Library Finish (Optional)", level=3)
    doc.add_paragraph(
        "Prints super clean straight off the build plate in Matte Ivory, Marble, Wood, Charcoal, or Silk Bronze PLA! "
        "For the antique cast-bronze statue finish shown in our studio photos: spray 1 light coat of flat black primer, "
        "then mist warm antique metallic bronze from a 45-degree top angle and lightly dry-brush champagne gold or silver "
        "across raised fur/feather/armor highlights so rich shadows stay locked inside every sculpted crevice."
    )

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting"
    tbl_s.rows[0].cells[1].text = "Recommendation"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in cfg["print_spec_rows"]:
        rc = tbl_s.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    doc.add_heading(f"Collect the Full @CosplayDad3D {series_name} Series!", level=3)
    doc.add_paragraph(
        f"This sculpt is an individual release in our {series_name} series — dead-flat, wobble-free 1-piece "
        "creatures and critters engineered to perch right on your bookshelf ledge or hardcover stacks! "
        "Check my @CosplayDad3D profile & Collection for the full lineup:"
    )
    for wk, wv in [
        ("Fantasy & Dark-Academia Wing: ", "Carved Tome Dragon Nest Book Nook, Supine 4-Paw Book-Holder Dragon, Curled-Tentacle Shelf Octopus, Perching Mischievous Book Goblin, Prowling Shelf Dragon, Perched Little Library Owl & Nine-Tailed Kitsune."),
        ("Cozy Library Critters Wing: ", "Sleeping Shelf Highland Cow, Floppy-Eared Basset Hound Puppy, Sleepy Baby Otter, Chubby Baby Pygmy Hippo, Lop Shelf Bunny & Apron-Wearing Library Mouse!"),
    ]:
        pw_p = doc.add_paragraph(style="List Bullet")
        pw_p.add_run(wk).bold = True
        pw_p.add_run(wv)

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nPost a Make showing yours on your bookshelf — and tell me in the comments which animal or fantasy critter "
        "you want added to the shelf next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    assert len(cfg["boost_title"]) <= 60
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run(f"Boost Title ({len(cfg['boost_title'])}/60 chars): ").bold = True
    p_bt.add_run(cfg["boost_title"])
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(cfg["boost_msg"])

    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    assert len(cfg["profile_name"]) <= 50
    for k, v in [
        ("Upload .3MF File:", f" {cfg['bmf_name']}  (right inside this folder!)"),
        ("Print Profile Name (<=50 chars):", f" {cfg['profile_name']}  [{len(cfg['profile_name'])}/50 chars]"),
        ("Print Profile Cover Photo:", " 04_RealLife_2_Painted_3Quarter_Angle_4x3.jpg  (clean un-annotated real studio photo!)"),
        ("Print Profile Description:", f" {cfg['profile_desc']}"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def write_instagram_docx(out_path: Path, cfg: dict[str, Any], series_name: str) -> None:
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — Instagram 4:5 Carousel & Ad Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All native 4:5 vertical files (crisp 1440x1800 JPGs + smooth 1080x1350 showcase MP4 Reel) "
        "are right inside this Instagram_Ready/ folder in exact swipe order:"
    ).bold = True

    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1A — Dark studio painted bronze hero cover; OR lead with 01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg!)",
        "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg  (Slide 2 — Cozy walnut bookshelf ledge showcase w/ authentic FDM texture)",
        "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4  (Slide 3 — Smooth Rule-D audited turnaround video — also post standalone as a Reel!)",
        "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg  (Slide 4 — Close-up antique bronze patina & sculpt detail)",
        "05_IG_Engineered_Fit_And_Print_4x5_1440x1800.jpg  (Slide 5 — Real alternate angle + Bambu Studio .3MF plate layout & print specs)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA End-Card)",
    ]:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(cfg["ig_caption"].format(series_name=series_name))
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Story Sticker, Comment-to-DM & $5/Day Desktop Meta Ads Targeting", level=2)
    for k, v in [
        ("ManyChat / Comment Keyword:", f" Ask followers to comment '{cfg['dm_keyword']}' (or tap Link in Bio @cosplaydad3d) — remind mobile users to tap 'Collect / Save' on MakerWorld so it's waiting in Bambu Studio on their PC!"),
        ("Story Link Sticker:", f" Share Slide 2 (Bookshelf Lifestyle) or Slide 3 (Turnaround Reel) to Stories with link sticker '{cfg['story_label']}'."),
        ("Desktop Meta Ads Manager Audience ($5/day — never iOS Boost button!):", " Narrowed AND targeting: Interest Layer 1 = (3D Printing OR Bambu Lab)  AND  Interest Layer 2 = (Books, Fantasy Fiction, Reading, Cottagecore, Dark Academia, or Home Decor). Ages 21-60, US/CA/UK/EU/AU."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(out_path)


MODELS_CONFIG: dict[str, dict[str, Any]] = {
    "MW_82": {
        "code": "MW_82",
        "folder": "MW_82_Sleeping_Shelf_Highland_Cow",
        "stl_name": "Sleeping_Shelf_Highland_Cow_Clean_mm.stl",
        "bmf_name": "Sleeping_Shelf_Highland_Cow_Clean_mm.3mf",
        "stl_note": "150mm 1-piece watertight sleeping baby Highland cow w/ 13.0 cm² planar-trued shelf pad & 32.6mm overhanging tufted tail.",
        "mw_titles": [
            "Sleeping Highland Cow - Bookshelf Edge Sitter",
            "Fluffy Baby Highland Cow - Shelf & Desk Companion",
            "Cottagecore Sleeping Highland Calf - Shelf Sitter",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "highland cow, baby cow, fluffy cow, cottagecore, farmhouse, bookshelf, bookshelf decor, shelf sitter, booktok, cozy decor, desk buddy, animal figurine, sculpture, library decor, gift",
        "cover_title_4x3": "SLEEPING HIGHLAND COW",
        "cover_sub_4x3": "32.6MM DRAPED TUFTED TAIL  •  SHAGGY LAYERED FUR",
        "cover_title_3x4": "HIGHLAND COW SITTER",
        "cover_sub_3x4": "32.6MM OVERHANGING TAIL  •  0.00MM ROCK",
        "cover_pills": ["FITS A1 MINI & ALL BAMBU", "13.0 CM² PLANAR BASE", "1-PIECE STL + .3MF"],
        "callout_title": "SHAGGY FUR RELIEF  •  32.6MM DRAPED TAIL",
        "callout_sub": "ENGINEERED TO NAP DEAD-FLAT ON YOUR BOOKSHELF WHILE ITS TUFTED TAIL HANGS OVER THE EDGE",
        "callout_pad_4side": (0.19, 0.08, 0.16),
        "callouts": [
            ("L", 0.35, (0.37, 0.42), "FLUFFY SHAGGY BANGS", "Layered Fur Catches Bronze Dry-Brush", C_GOLD),
            ("L", 0.55, (0.40, 0.56), "SWEET SLEEPING SNOUT", "Tucked Hooves & Peaceful Nap Pose", C_EMERALD),
            ("L", 0.74, (0.43, 0.66), "13.0 CM² PLANAR BASE", "Sits 0.00mm-Wobble on Wood Shelves", C_GOLD),
            ("R", 0.35, (0.435, 0.315), "CURVED CALF HORNS", "Reinforced Tips — Zero Fragile Snaps", C_EMERALD),
            ("R", 0.55, (0.62, 0.49), "278K WATERTIGHT MESH", "360° Shaggy Coat & Floppy Ears", C_GOLD),
            ("R", 0.74, (0.72, 0.69), "32.6MM TUFTED TAIL", "Drapes Naturally Over Shelf Lip!", C_EMERALD),
        ],
        "bookshelf_title": "COZY COTTAGECORE CHARM ON ANY SHELF",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE DRY-BRUSH NAPPING ON A WALNUT BOOKSHELF LEDGE",
        "hero_4x3": "01_EmberStage_HERO_0deg_bright_editorial_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_35deg_forge_ember_4x3_2400x1800.jpg",
        "angle3_4x3": "04_EmberStage_Shot04_215deg_lowkey_museum_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_warm_bronze_4x3_2400x1800.jpg",
        "cad_sheet": "04_Sleeping_Shelf_Highland_Cow_ShelfFit_And_MakerMark_Verify.jpg",
        "video_mode": "pendulum",
        "t_hero": 1.1,
        "t_start": 0.0,
        "t_end": 3.4,
        "angle_a_label": "35° WARM BRONZE 3/4 VIEW",
        "angle_b_label": "215° SHAGGY BACK & HORNS",
        "plate_slide_sub": "150.0 × 98.0 × 99.9MM  •  FITS BAMBU A1 MINI, A1, P1S, P2S & X1C",
        "plate_card_heading": "VERIFIED 1-PIECE BAMBU STUDIO .3MF PRINT SETTINGS",
        "plate_card_bullets": [
            "• Single-Piece Display Scale: 150.0 × 98.0 × 99.9 mm (fits 180×180 A1 Mini & 256×256 Bambu beds!)",
            "• Precision Shelf-Edge Fit: Planar-trued 13.0 cm² belly pad (0.00 mm rock) + 32.6 mm hanging tufted tail",
            "• Recommended Slicer Spec: 0.16–0.20 mm layers, 3 walls, 10–15% Gyroid, Build-Plate-Only Tree Supports",
            "• Pro Bronze Patina: Flat black primer + warm antique bronze mist + light champagne silver dry-brush on fur!",
        ],
        "ig_spec_bullets": [
            "• 150 × 98 × 100 mm — Fits Bambu A1 Mini & All Plates!",
            "• 13.0 cm² Planar-Trued Base (0.00 mm Wobble on Wood)",
            "• 32.6 mm Tufted Tail Drapes Over Any Shelf or Book Stack",
            "• Build-Plate-Only Tree Supports Pop Right Off Cleanly",
            "• Black Primer + Bronze Mist + Silver Fur Dry-Brush!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (180×180), A1, P1S, P2S, X1C & H2S (Textured PEI)"),
            ("Dimensions", "150.0 × 98.0 × 99.9 mm (1-piece watertight 277,862-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (or 0.20 mm Standard included in .3mf)"),
            ("Walls & Infill", "3 wall loops • 10% – 15% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament / Paint", "Matte Ivory, Silk Bronze/Caramel PLA, or Black Primer + Bronze Dry-Brush"),
        ],
        "desc_heading": "Add Cozy Cottagecore Charm to Your Bookshelf With This Sleeping Baby Highland Cow!",
        "desc_lead": (
            "Fast asleep with fluffy shaggy bangs flopped over closed eyes, curled little legs, and stubby curved calf horns, "
            "this 1-piece baby Highland cow sits 100% dead-flat on any bookshelf, desk, or book stack while its 32.6 mm "
            "tufted tail drapes gently down over the front edge!"
        ),
        "desc_bullets": [
            ("Fits ALL Bambu Printers Including A1 Mini (150.0 × 98.0 × 99.9 mm): ", "Prints upright in one solid piece with zero glue or assembly required."),
            ("Precision-Trued 13.0 cm² Bookshelf Pad (0.00 mm Rock): ", "Sits rock-steady on wood shelves or hardcover stacks while preserving the full 32.6 mm overhanging tufted cow tail."),
            ("Deep Sculpted Shaggy Coat: ", "High-relief hair locks look adorable straight off the plate in Matte Cream/Brown PLA and come alive instantly with metallic bronze & silver dry-brushing."),
        ],
        "boost_title": "Napping on Your Bookshelf? Toss This Calf a Boost!",
        "boost_msg": "If this sleepy little Highland cow earned a cozy perch on your shelf or desk, a free Boost fuels our next Shelf-Edge Companions sculpt. Post a Make showing your paint or filament color!",
        "profile_name": "1-Piece Sleeping Highland Cow - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece sleeping baby Highland cow (fits A1 Mini 180×180 & all 256×256 Bambu plates). Auto Organic Tree Supports (Build Plate Only) keep the shaggy bangs, snout, and back coat clean.",
        "ig_title": "SLEEPING HIGHLAND COW",
        "ig_sub": "32.6MM DRAPED TAIL  •  COZY SHELF SITTER",
        "cta_headline": "ADOPT A SHELF CALF!",
        "dm_keyword": "HIGHLAND",
        "story_label": "FREE HIGHLAND COW STL 🐄📚",
        "ig_caption": (
            "Tell me this sleepy little Highland cow doesn't immediately make every bookshelf 10x cozier!! 🐄📚✨\n\n"
            "Sculpted with deep shaggy fur layers, fluffy bangs over closed eyes, and a 32.6mm tufted tail that drapes "
            "right over your shelf lip — with a precision-trued 13 cm² flat base so he sits with ZERO wobble!\n\n"
            "🖨️ 1-piece print (150×98×100mm) — fits EVERY Bambu printer including the A1 Mini!\n"
            "🎨 Finished here with flat black primer + antique bronze mist + champagne silver dry-brush across the fur tips.\n"
            "🔗 Part of our {series_name} collection — comment HIGHLAND or tap link in bio @cosplaydad3d for the free MakerWorld STL + .3MF!\n\n"
            "Would you print yours in creamy matte white, chocolate brown, or antique bronze? 👇\n\n"
            "#3dprinting #bambulab #makerworld #highlandcow #cottagecore #bookshelfdecor #booktok #farmhousedecor #shelfsitter #a1mini #3dprinted #cosplaydad3d"
        ),
    },
    "MW_83": {
        "code": "MW_83",
        "folder": "MW_83_Floppy_Eared_Basset_Hound_Pup",
        "stl_name": "Floppy_Eared_Basset_Hound_Pup_Clean_mm.stl",
        "bmf_name": "Floppy_Eared_Basset_Hound_Pup_Clean_mm.3mf",
        "stl_note": "150mm 1-piece watertight Basset Hound puppy shelf sitter w/ 27.8 cm² planar-trued pad, 13.4mm overhanging floppy ears & underside Foundry Shield.",
        "mw_titles": [
            "Floppy-Eared Basset Hound Pup - Shelf Sitter",
            "Sleepy Basset Hound Puppy - Bookshelf Companion",
            "Basset Hound Desk Buddy - Overhanging Floppy Ears",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "basset hound, puppy, dog, dog lover, floppy ears, hound, bookshelf, bookshelf decor, shelf sitter, booktok, cozy decor, desk buddy, pet gift, animal figurine, sculpture",
        "cover_title_4x3": "FLOPPY-EARED BASSET PUP",
        "cover_sub_4x3": "13.4MM OVERHANGING EARS  •  27.8 CM² DEAD-FLAT BASE",
        "cover_title_3x4": "BASSET HOUND SITTER",
        "cover_sub_3x4": "13.4MM DRAPED EARS  •  A1 MINI READY",
        "cover_pills": ["FITS A1 MINI & ALL BAMBU", "27.8 CM² PLANAR BASE", "1-PIECE STL + .3MF"],
        "callout_title": "WRINKLED PUPPY SCULPT  •  DRAPED FLOPPY EARS",
        "callout_sub": "RESTS HIS CHIN BETWEEN HIS PAWS WHILE BOTH VELVETY EARS HANG 13.4MM OVER YOUR SHELF LIP",
        "callout_pad_4side": (0.19, 0.08, 0.16),
        "bs_top_frac": 0.25,
        "callouts": [
            ("L", 0.35, (0.46, 0.46), "SOULFUL WRINKLED BROW", "Deep Expressive Puppy Folds", C_GOLD),
            ("L", 0.55, (0.38, 0.60), "13.4MM FLOPPY EARS", "Twin Ears Drape Over Shelf Edge!", C_EMERALD),
            ("L", 0.74, (0.44, 0.66), "27.8 CM² PLANAR PAD", "Dead-Flat 0.00mm Rock + Shield Mark", C_GOLD),
            ("R", 0.35, (0.57, 0.33), "PERKY UPTURNED TAIL", "360° Smooth Contoured Hound Silhouette", C_EMERALD),
            ("R", 0.55, (0.56, 0.46), "310K WATERTIGHT MESH", "Crisp Whisker Pads & Chunky Paws", C_GOLD),
            ("R", 0.74, (0.59, 0.63), "150 × 84 × 60MM SCALE", "Fast 1-Piece Print on A1 Mini & All Beds", C_EMERALD),
        ],
        "bookshelf_title": "LOYAL LITTLE READING BUDDY FOR ANY SHELF",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE PATINA RESTING HIS CHIN RIGHT ON A WALNUT BOOKSHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_bright_editorial_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_35deg_forge_ember_4x3_2400x1800.jpg",
        "angle3_4x3": "04_EmberStage_Shot04_125deg_forge_ember_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_liquid_bronze_4x3_2400x1800.jpg",
        "cad_sheet": "04_Floppy_Eared_Basset_Hound_Pup_ShelfFit_And_MakerMark_Verify.jpg",
        "video_mode": "pendulum",
        "t_hero": 1.7,
        "t_start": 0.0,
        "t_end": 3.4,
        "angle_a_label": "35° FLOPPY EAR 3/4 VIEW",
        "angle_b_label": "125° FULL PROFILE & TAIL",
        "plate_slide_sub": "83.7 × 150.0 × 60.0MM  •  0.16MM HIGH QUALITY .3MF  •  A1 MINI READY",
        "plate_card_heading": "VERIFIED 0.16MM BAMBU STUDIO .3MF PRINT SETTINGS",
        "plate_card_bullets": [
            "• Compact 1-Piece Scale: 83.7 × 150.0 × 60.0 mm — fits Bambu A1 Mini (180×180) & all 256×256 beds!",
            "• Rock-Solid 27.8 cm² Planar Belly Pad: Sits dead-flat (0.00 mm rock) w/ 13.4 mm twin overhanging floppy ears",
            "• Pre-Configured .3MF: 0.16 mm High Quality layers, 3 walls, 10% Gyroid infill, Build-Plate-Only Tree Supports",
            "• Official @CosplayDad3D Foundry Shield cleanly debossed underneath on the hidden flat resting base!",
        ],
        "ig_spec_bullets": [
            "• 84 × 150 × 60 mm — Fast 1-Piece Print on A1 Mini!",
            "• 27.8 cm² Dead-Flat Pad (0.00 mm Wobble on Any Shelf)",
            "• 13.4 mm Twin Floppy Ears Drape Over Your Bookshelf Lip",
            "• 0.16 mm HQ • 3 Walls • 10% Gyroid • Build-Plate Tree Supports",
            "• Amazing Raw in Matte/Silk PLA or Painted Antique Bronze!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (180×180), A1, P1S, P2S, X1C & H2S (Textured PEI)"),
            ("Dimensions", "83.7 × 150.0 × 60.0 mm (1-piece watertight 309,540-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (pre-configured in included .3mf)"),
            ("Walls & Infill", "3 wall loops • 10% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament / Paint", "Matte Bone/Tan PLA, Silk Bronze, or Black Primer + Antique Bronze Mist"),
        ],
        "desc_heading": "Give Your Bookshelf or Work Desk the Sweetest Floppy-Eared Basset Hound Reading Buddy!",
        "desc_lead": (
            "Resting his wrinkled muzzle peacefully between two chunky puppy paws, this soulful Basset Hound pup "
            "perches dead-flat on any bookshelf ledge, monitor stand, or stack of hardcovers while both signature "
            "long velvety ears drape 13.4 mm gracefully down over the front edge!"
        ),
        "desc_bullets": [
            ("Fits ALL Bambu Printers Including A1 Mini (83.7 × 150.0 × 60.0 mm): ", "Compact, quick 1-piece print with zero assembly — makes an unforgettable gift for dog lovers."),
            ("Wide 27.8 cm² Planar-Trued Base (0.00 mm Rock): ", "Engineered with a broad hidden belly pad (featuring the recessed @cosplaydad3d Foundry Shield underneath) while keeping both 13.4 mm draped ears completely intact."),
            ("Crisp 0.16 mm Wrinkle & Ear Relief: ", "Included Bambu Studio .3mf is pre-tuned at 0.16 mm HQ, 3 walls, 10% Gyroid, and Build-Plate-Only Tree Supports so the face, snout, and smooth back stay completely unscarred."),
        ],
        "boost_title": "Stole Your Heart on the Shelf? Toss Him a Boost!",
        "boost_msg": "If this floppy-eared Basset pup found a cozy spot guarding your books or desk, a free Boost fuels the next Shelf-Edge Companions sculpt. Post a photo of your print!",
        "profile_name": "0.16mm HQ Basset Hound Pup - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece Basset Hound shelf sitter (fits A1 Mini & all 256×256 Bambu beds). 0.16mm High Quality layers, 3 walls, 10% Gyroid infill, Organic Tree Supports (Build Plate Only) for clean ear overhangs.",
        "ig_title": "FLOPPY-EARED BASSET PUP",
        "ig_sub": "13.4MM DRAPED EARS  •  DESK & SHELF BUDDY",
        "cta_headline": "PRINT THIS GOOD BOY!",
        "dm_keyword": "BASSET",
        "story_label": "FREE BASSET HOUND STL 🐶📚",
        "ig_caption": (
            "Those 13.4mm floppy ears draping straight over the edge of the bookshelf might be the cutest thing I've printed all month! 🐶📚✨\n\n"
            "Meet our Floppy-Eared Basset Hound Puppy — resting his wrinkled chin flat between his paws on a wide 27.8 cm² "
            "zero-wobble base so he sits steady on any bookshelf, desk, or book stack!\n\n"
            "🖨️ Fast 1-piece print (84×150×60mm) — fits Bambu A1 Mini & every 256mm bed (0.16mm HQ .3MF included!)\n"
            "🔗 Part of our {series_name} series — comment BASSET or tap link in bio @cosplaydad3d for the free MakerWorld download!\n\n"
            "What dog breed should join the bookshelf squad next? 👇\n\n"
            "#3dprinting #bambulab #makerworld #bassethound #doglover #bookshelfdecor #booktok #deskbuddy #shelfsitter #a1mini #3dprinted #cosplaydad3d"
        ),
    },
    "MW_85": {
        "code": "MW_85",
        "folder": "MW_85_Perched_Shelf_Edge_Little_Owl",
        "stl_name": "Perched_Shelf_Edge_Little_Owl_Clean_mm.stl",
        "bmf_name": "Perched_Shelf_Edge_Little_Owl_Clean_mm.3mf",
        "stl_note": "100.6mm tall tip-proof library owl w/ upsized 42.1×73.5mm talon stance, 9.4mm gripping front claws & dual-density ballast .3mf.",
        "mw_titles": [
            "Perched Shelf-Edge Little Owl - Library Mascot",
            "Tip-Proof Bookshelf Little Owl - Gripping Talons",
            "Dark Academia Little Owl - Bookshelf Edge Sitter",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "owl, little owl, bird, library decor, dark academia, wizard, fantasy decor, bookshelf, bookshelf decor, shelf sitter, booktok, cozy decor, desk buddy, animal figurine, sculpture",
        "cover_title_4x3": "PERCHED LIBRARY OWL",
        "cover_sub_4x3": "9.4MM GRIPPING TALONS  •  TIP-PROOF BALLASTED BASE",
        "cover_title_3x4": "SHELF-EDGE LITTLE OWL",
        "cover_sub_3x4": "GRIPPING CLAWS  •  SELF-STANDING BALANCE",
        "cover_pills": ["32° TIP-PROOF BALANCE", "FITS A1 MINI & ALL BAMBU", "1-PIECE STL + .3MF"],
        "callout_title": "LAYERED PLUMAGE  •  TIP-PROOF BALLASTED STANCE",
        "callout_sub": "UPSIZED COPLANAR RAPTOR FEET & 100% LOWER-BODY BALLAST KEEP HIM ROCK-STEADY EVEN ON ROUNDED SHELVES",
        "callout_pad_4side": (0.18, 0.08, 0.16),
        "bs_top_frac": 0.24,
        "callouts": [
            ("L", 0.35, (0.42, 0.42), "CURIOUS HEAD-TILT", "Expressive Big Owl Eyes & Brow Tufts", C_GOLD),
            ("L", 0.55, (0.41, 0.57), "LAYERED FEATHER RELIEF", "Crisp Plumage Pops w/ Bronze Patina", C_EMERALD),
            ("L", 0.74, (0.38, 0.76), "9.4MM GRIPPING TALONS", "6 Curved Front Claws Hook Shelf Lip!", C_GOLD),
            ("R", 0.35, (0.51, 0.34), "5% LIGHT UPPER INFILL", "Pre-Configured Dual-Density Balance", C_EMERALD),
            ("R", 0.55, (0.57, 0.65), "100% BALLASTED BASE", "Solid Lower Belly (Z=0–39mm) in .3MF!", C_GOLD),
            ("R", 0.74, (0.54, 0.73), "42 × 74MM WIDE STANCE", "32° Forward/Back Anti-Tip Stability", C_EMERALD),
        ],
        "bookshelf_title": "WISE LITTLE GUARDIAN FOR YOUR HOME LIBRARY",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE FINISH GRIPPING A DARK-ACADEMIA WALNUT BOOKSHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_35deg_catalog_white_4x3_2400x1800.jpg",
        "angle3_4x3": "04_EmberStage_Shot04_215deg_raking_right_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_raking_right_4x3_2400x1800.jpg",
        "cad_sheet": "04_Perched_Shelf_Edge_Little_Owl_ShelfFit_And_MakerMark_Verify.jpg",
        "video_mode": "full360",
        "t_hero": 1.1,
        "t_start": 0.0,
        "t_end": 11.4,
        "angle_a_label": "35° FEATHER PROFILE VIEW",
        "angle_b_label": "215° LAYERED BACK WINGS",
        "plate_slide_sub": "83.7 × 150.0 × 100.6MM  •  BAKED-IN DUAL-DENSITY BALLAST .3MF",
        "plate_card_heading": "ENGINEERED TIP-PROOF DUAL-DENSITY BAMBU .3MF",
        "plate_card_bullets": [
            "• Upsized Self-Standing Stance: 42.1 × 73.5 mm coplanar raptor feet + 9.4 mm shelf-gripping front claws!",
            "• Baked-In Ballast Modifier (.3mf): 100% infill Z=0–39 mm (weighted belly/feet) + 5% Gyroid above 39 mm!",
            "• Physics-Verified Stability: 32.4° forward / 31.8° backward tip angles (24.5° even on rounded bullnose lips!)",
            "• Single-Piece Display Scale: 83.7 × 150.0 × 100.6 mm — fits A1 Mini & all 256 mm Bambu plates (~166 g PLA)!",
        ],
        "ig_spec_bullets": [
            "• 84 × 150 × 101 mm — Fits A1 Mini & All Bambu Plates!",
            "• 9.4 mm Curved Raptor Talons Hook Over Your Shelf Edge",
            "• Baked-In 100% Lower-Body Ballast (Z=0–39mm) in .3MF!",
            "• 32° Anti-Tip Balance — Stands Solo w/ Zero Glue or Tape",
            "• Stunning in Silk Bronze, Marble, Matte Ivory, or Painted!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (180×180), A1, P1S, P2S, X1C & H2S (Textured PEI)"),
            ("Dimensions", "83.7 × 150.0 × 100.6 mm (1-piece watertight 277,546-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (or 0.20 mm Standard in .3mf)"),
            ("Dual-Density Ballast", "Baked-in .3mf modifier: 100% infill Z=0–39 mm + 5% Gyroid above 39 mm!"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament / Paint", "Matte Ivory, Wood/Marble PLA, Silk Bronze, or Black Primer + Bronze Mist"),
        ],
        "desc_heading": "Perch a Curious Little Owl Right on Your Bookshelf Lip — Engineered to Stand Solo With Zero Tipping!",
        "desc_lead": (
            "Perched with an endearing head-tilt, big expressive eyes, and dense 360-degree layered feather relief, "
            "this little library owl hooks 6 curved raptor claws 9.4 mm down over your shelf edge while standing "
            "100% rock-solid without tape, glue, or museum putty!"
        ),
        "desc_bullets": [
            ("Physics-Verified Tip-Proof Balance: ", "We upsized his coplanar talon stance to 42.1 × 73.5 mm (22.4 cm² support polygon) and baked a smart Dual-Density Ballast modifier right into the .3mf (100% solid lower belly/feet for Z=0–39 mm, ultralight 5% Gyroid head above) — giving 32.4° forward / 31.8° backward tip resistance, even on rounded bullnose shelves!"),
            ("Fits ALL Bambu Printers Including A1 Mini (83.7 × 150.0 × 100.6 mm): ", "Prints upright in one solid piece with Build-Plate-Only Organic Tree Supports under the gripping front claws."),
            ("Crisp 360° Feather Sculpture: ", "277k watertight 2-manifold mesh looks like a carved wooden or cast-bronze library heirloom straight off the plate."),
        ],
        "boost_title": "Guarding Your Home Library? Toss This Owl a Boost!",
        "boost_msg": "If this little perched owl claimed the best spot on your bookcase, a free Boost fuels our next Shelf-Edge Companions sculpt. Share a Make of your library owl!",
        "profile_name": "Tip-Proof Ballasted Little Owl - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece library owl with baked-in Lower_Body_Ballast_100pct_Z0_39mm modifier (100% weighted base + 5% light head) for effortless solo standing on square or bullnose shelves! Auto Build-Plate Tree Supports.",
        "ig_title": "PERCHED LIBRARY OWL",
        "ig_sub": "9.4MM GRIPPING TALONS  •  TIP-PROOF BALLAST",
        "cta_headline": "PERCH YOUR LIBRARY OWL!",
        "dm_keyword": "OWL",
        "story_label": "FREE LIBRARY OWL STL 🦉📚",
        "ig_caption": (
            "No museum putty, no tape, no tipping — just physics! 🦉📚✨\n\n"
            "Most shelf-edge bird sculptures topple right off the lip the second someone walks by. I engineered this "
            "Perched Little Owl with upsized coplanar talon pads AND a baked-in Dual-Density Ballast modifier in the "
            "Bambu .3mf (100% solid lower body Z=0–39mm, ultralight 5% head above) so his 6 curved claws hook 9.4mm over "
            "your shelf edge with 32° of tip-proof stability!\n\n"
            "🖨️ 1-piece print (84×150×101mm) — fits A1 Mini & every Bambu printer!\n"
            "🔗 Part of our {series_name} series — comment OWL or tap link in bio @cosplaydad3d for the free MakerWorld STL + .3MF!\n\n"
            "Team Antique Bronze, Snowy White Marble, or Natural Wood PLA for this little guy? 👇\n\n"
            "#3dprinting #bambulab #makerworld #owl #darkacademia #bookshelfdecor #booktok #librarydecor #shelfsitter #a1mini #3dprinted #cosplaydad3d"
        ),
    },
    "MW_90": {
        "code": "MW_90",
        "folder": "MW_90_Perching_Mischievous_Goblin",
        "stl_name": "Perching_Mischievous_Goblin_Clean_mm.stl",
        "bmf_name": "Perching_Mischievous_Goblin_Clean_mm.3mf",
        "stl_note": "150mm tall 1-piece mischievous fantasy book goblin w/ 10.5 cm² planar-trued perch pad & 28.5mm draped ragged tunic overhang.",
        "mw_titles": [
            "Perching Mischievous Book Goblin - Shelf Sitter",
            "Scheming Fantasy Goblin - Bookshelf Edge Sitter",
            "Dark Fantasy Library Goblin - TTRPG Shelf Buddy",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "goblin, book goblin, gremlin, fantasy, dark fantasy, ttrpg, rpg, tabletop, bookshelf, bookshelf decor, shelf sitter, booktok, dark academia, library decor, sculpture",
        "cover_title_4x3": "MISCHIEVOUS BOOK GOBLIN",
        "cover_sub_4x3": "28.5MM DRAPED TUNIC TATTERS  •  SCHEMING CROUCH",
        "cover_title_3x4": "SHELF BOOK GOBLIN",
        "cover_sub_3x4": "28.5MM OVERHANGING CLOAK  •  A1 MINI OK",
        "cover_pills": ["FITS A1 MINI & ALL BAMBU", "10.5 CM² PLANAR PAD", "1-PIECE STL + .3MF"],
        "callout_title": "SCHEMING GRIN  •  28.5MM DRAPED TUNIC OVERHANG",
        "callout_sub": "PERCHES DEAD-FLAT ABOVE YOUR FANTASY NOVELS & TTRPG RULEBOOKS WITH FULL 360° TUNIC & TAIL DETAIL",
        "callout_pad_4side": (0.18, 0.08, 0.16),
        "callouts": [
            ("L", 0.35, (0.38, 0.41), "LONG POINTED EARS", "Expressive Scheming Grin & Brow", C_GOLD),
            ("L", 0.55, (0.48, 0.54), "CLASPED CLAWED HANDS", "Plotting Over Your Next Read!", C_EMERALD),
            ("L", 0.74, (0.48, 0.72), "28.5MM RAGGED TUNIC", "Tatters & Sash Drape Over Shelf Lip!", C_GOLD),
            ("R", 0.35, (0.56, 0.38), "SPIKY CREST & TUNIC", "Crisp 360° Fur, Rope Belt & Drapes", C_EMERALD),
            ("R", 0.55, (0.56, 0.63), "10.5 CM² PLANAR PAD", "Dead-Flat 0.00mm Rock on Wood Shelves", C_GOLD),
            ("R", 0.74, (0.64, 0.71), "DRAPED TUFTED TAIL", "150mm Tall • Fits A1 Mini & All Beds", C_EMERALD),
        ],
        "bookshelf_title": "PLOTTING RIGHT ABOVE YOUR FANTASY SHELF",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE PATINA PERCHED ON A DARK-FANTASY WALNUT BOOKSHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_raking_left_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_35deg_forge_ember_4x3_2400x1800.jpg",
        "angle3_4x3": "05_EmberStage_Shot05_215deg_ring_top_sculpt_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_ring_top_sculpt_4x3_2400x1800.jpg",
        "cad_sheet": "04_Perching_Mischievous_Goblin_ShelfFit_And_MakerMark_Verify.jpg",
        "video_mode": "full360",
        "t_hero": 2.3,
        "t_start": 0.0,
        "t_end": 11.4,
        "angle_a_label": "35° SCHEMING 3/4 PROFILE",
        "angle_b_label": "215° RAGGED TUNIC & TAIL",
        "plate_slide_sub": "114.4 × 108.9 × 150.0MM  •  FITS BAMBU A1 MINI, A1, P1S, P2S & X1C",
        "plate_card_heading": "VERIFIED 1-PIECE BAMBU STUDIO .3MF PRINT SETTINGS",
        "plate_card_bullets": [
            "• Dynamic 1-Piece Scale: 114.4 × 108.9 × 150.0 mm — fits Bambu A1 Mini (180×180) & all 256×256 beds!",
            "• Precision Shelf-Edge Fit: Planar-trued 10.5 cm² perch pad (0.00 mm rock) + 28.5 mm draped tunic tatters",
            "• Recommended Slicer Spec: 0.16–0.20 mm layers, 3 walls, 10–15% Gyroid, Auto Organic Tree Supports",
            "• Pro Tabletop Patina: Black primer + antique bronze/pewter dry-brush pops every grin, ear & cloak fold!",
        ],
        "ig_spec_bullets": [
            "• 114 × 109 × 150 mm — Fits A1 Mini & All Bambu Plates!",
            "• 10.5 cm² Planar Perch Pad (0.00 mm Wobble on Any Shelf)",
            "• 28.5 mm Ragged Tunic & Sash Drape Over Shelf Edge!",
            "• Full 360° Ragged Tunic, Rope Belt, Claws & Tufted Tail Relief",
            "• Killer Print for Fantasy Libraries & TTRPG Game Rooms!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (180×180), A1, P1S, P2S, X1C & H2S (Textured PEI)"),
            ("Dimensions", "114.4 × 108.9 × 150.0 mm (1-piece watertight 277,950-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (or 0.20 mm Standard in .3mf)"),
            ("Walls & Infill", "3 wall loops • 10% – 15% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto (0.20 mm Top Z-distance for clean pop-off)"),
            ("Filament / Paint", "Matte Charcoal, Dark Olive/Stone PLA, or Black Primer + Pewter/Bronze Dry-Brush"),
        ],
        "desc_heading": "Let This Grinning Book Goblin Scheme Right From the Edge of Your Fantasy Bookshelf or TTRPG Shelf!",
        "desc_lead": (
            "Crouched low with long pointed ears, a spiky wild crest, scheming clasped claws, and a tattered belted tunic, "
            "this 150 mm tall mischievous book goblin sits dead-flat on any bookshelf or game-room ledge while 28.5 mm "
            "of ragged tunic tatters, sash, and tufted tail drape right down over the front edge!"
        ),
        "desc_bullets": [
            ("Fits ALL Bambu Printers Including A1 Mini (114.4 × 108.9 × 150.0 mm): ", "Prints upright in one solid piece with crisp 360-degree sculpted hair spikes, tattered cloth folds, and pointed ears."),
            ("Precision-Trued 10.5 cm² Shelf Pad (0.00 mm Rock): ", "Sits rock-solid above fantasy novels, RPG sourcebooks, or PC monitors while keeping the 28.5 mm draped tunic overhang completely intact."),
            ("Painter's Dream 278k Watertight Mesh: ", "Deep cheek wrinkles, rope belt knots, spiky fur tufts, and tattered hem edges catch dry-brushed bronze, pewter, or classic tabletop goblin green effortlessly."),
        ],
        "boost_title": "Scheming Over Your Book Stack? Toss Him a Boost!",
        "boost_msg": "If this sneaky little book goblin claimed a spot guarding your fantasy shelf or game room, a free Boost fuels the next Shelf-Edge Companions sculpt. Drop a Make of your painted goblin!",
        "profile_name": "1-Piece Mischievous Book Goblin - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece crouching book goblin (fits A1 Mini 180×180 & all 256×256 Bambu beds). Auto Organic Tree Supports support the 28.5mm overhanging tunic tatters, chin, and ears cleanly.",
        "ig_title": "MISCHIEVOUS BOOK GOBLIN",
        "ig_sub": "28.5MM DRAPED TUNIC  •  FANTASY SHELF SITTER",
        "cta_headline": "UNLEASH THE BOOK GOBLIN!",
        "dm_keyword": "GOBLIN",
        "story_label": "FREE BOOK GOBLIN STL 👺📚",
        "ig_caption": (
            "POV: your fantasy bookshelf just acquired a tiny scheming goblin plotting over your TBR pile! 👺📚✨\n\n"
            "Crouched on a planar-trued 10.5 cm² zero-wobble perch pad with 28.5mm of ragged tunic tatters and tufted tail "
            "draping straight over the wooden shelf edge — plus full 360° sculpted fur crest, rope belt & clawed hands!\n\n"
            "🖨️ 1-piece print (114×109×150mm) — fits EVERY Bambu printer including the A1 Mini!\n"
            "🔗 Part of our {series_name} collection — comment GOBLIN or tap link in bio @cosplaydad3d for the free MakerWorld STL + .3MF!\n\n"
            "Would you paint him weathered antique bronze/pewter or classic tabletop goblin green? 👇\n\n"
            "#3dprinting #bambulab #makerworld #goblin #darkfantasy #ttrpg #bookshelfdecor #booktok #tabletopgaming #shelfsitter #a1mini #3dprinted #cosplaydad3d"
        ),
    },
}


def update_model_listing_md(model_dir: Path, cfg: dict[str, Any], series_name: str) -> None:
    md_path = model_dir / "MODEL_LISTING.md"
    all_tags = f"{cfg['tags']}, shelfedgecompanions, bookshelfbuddies, cosplaydad3d"
    bullets_txt = "\n".join(f"  - **{k}**{v}" for k, v in cfg["desc_bullets"])
    md_path.write_text(
        f"""# {cfg['mw_titles'][0]} ({cfg['code']})

- **Model Folder**: `{cfg['folder']}`
- **Series Collection**: `{series_name}` (Bookshelf Sitters & Nooks)
- **Category**: `{cfg['category']}`
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Painted Antique Bronze EmberStage Real Photos + FDM-Layer-Preserving Walnut Bookshelf Lifestyle Cover + Rule-D Audited Turnaround GIF/MP4 + Native Bambu `.3mf` Profile + Complete Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Exclusive Program / AIGC Status**: **AIGC = Yes / Exclusive Program = OFF** (`03_Tripo_Raw_90MB/` base sculpt present -> standard Public upload earns full normal download & Boost points with zero clawback risk!)
- **Tags (100% IP-Safe)**: `{all_tags}`
- **Upload Checklist**:
  - [x] Gold-master decimated `.stl` (`*_v1.stl`, read-only) in `05_Final_STL_Under500k/`
  - [x] Shelf-trued watertight `.stl` (`{cfg['stl_name']}`) in `05_Final_STL_Under500k/`
  - [x] Native Bambu Studio `.3mf` Print Profile (`{cfg['bmf_name']}`) in `06_Bambu_3MF_Profile/`
  - [x] Painted EmberStage real-world studio photos & turnaround video in `07_Real_Print_Photos/`
  - [x] Complete Stage-2 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`

---

## MakerWorld Listing Summary

**{cfg['desc_heading']}**

{cfg['desc_lead']}

{bullets_txt}
""",
        encoding="utf-8",
    )


def build_single_model(
    key: str,
    fdm_shelf_path: Path,
    series_name: str = "Shelf-Edge Companions",
    skip_video: bool = False,
) -> None:
    cfg = MODELS_CONFIG[key]
    series_upper = series_name.upper()
    series_tag = "".join(ch for ch in series_name.lower() if ch.isalnum())

    model_dir = MW_MODELS_DIR / cfg["folder"]
    rp_dir = model_dir / "07_Real_Print_Photos"
    concepts_dir = model_dir / "02_Paint_And_Finish_Concepts"
    stl_src = model_dir / "05_Final_STL_Under500k" / cfg["stl_name"]
    bmf_src = model_dir / "06_Bambu_3MF_Profile" / cfg["bmf_name"]

    mw_ready = model_dir / "MakerWorld_Ready"
    ig_ready = model_dir / "Instagram_Ready"
    ig_src_stage = ig_ready / "_EmberStage_4x5_Sources"

    concepts_dir.mkdir(parents=True, exist_ok=True)
    mw_ready.mkdir(parents=True, exist_ok=True)
    ig_ready.mkdir(parents=True, exist_ok=True)

    # Save permanent clean 4:3 copy of FDM-layer-preserving walnut bookshelf image
    fdm_raw = ImageOps.exif_transpose(Image.open(fdm_shelf_path)).convert("RGB")
    bs_fdm_clean = fit_crop(fdm_raw, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    bs_fdm_clean.save(concepts_dir / "02_FDM_LayerPreserving_Bookshelf_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    # Clear previous generated files (preserve videos if skip_video=True)
    keep_names = {"10_Gallery_5_360_Turnaround.gif", "10b_360_Turnaround_4x3.mp4", "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4"} if skip_video else set()
    for folder_to_clean in (mw_ready, ig_ready):
        for existing in list(folder_to_clean.iterdir()):
            if existing.is_file() and not existing.name.startswith("~$") and existing.name not in keep_names:
                existing.unlink()

    hero_src = rp_dir / cfg["hero_4x3"]
    detail_src = rp_dir / cfg["detail_4x3"]
    angle3_src = rp_dir / cfg["angle3_4x3"]
    alt_src = rp_dir / cfg["alt_4x3"]
    cad_src = rp_dir / cfg["cad_sheet"]
    raw_vid_4x3 = rp_dir / "06_EmberStage_360_Spin_4x3.mp4"
    raw_vid_4x5 = ig_src_stage / "06_EmberStage_360_Spin_4x5.mp4"

    # 1. Copy STL & 3MF into MakerWorld_Ready/
    if stl_src.exists():
        shutil.copy2(stl_src, mw_ready / stl_src.name)
    if bmf_src.exists():
        shutil.copy2(bmf_src, mw_ready / bmf_src.name)

    # 2. Main Covers: 01_ (Dark Studio Real Print) & 02_ (App 3:4)
    hero_im = Image.open(hero_src).convert("RGB")
    cov_4x3_base = fit_crop(pad_dark_4side(hero_im, top_frac=0.22, bot_frac=0.10, side_frac=0.04), 2400, 1800, focus_xy=(0.50, 0.49))
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
        top_scrim_frac=0.29,
    )
    cov_4x3.save(mw_ready / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_base = fit_crop(pad_dark_4side(hero_im, top_frac=0.38, bot_frac=0.24, side_frac=0.04), 1800, 2400, focus_xy=(0.50, 0.50))
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
        top_scrim_frac=0.29,
    )
    cov_3x4.save(mw_ready / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 2b. Alternate FDM-Layer-Preserving Bookshelf Covers (01b_ & 02b_)
    bs_cov_padded = pad_dark_4side(bs_fdm_clean, top_frac=cfg.get("bs_top_frac", 0.20), bot_frac=0.07, side_frac=0.0, bg_rgb=(16, 13, 11))
    cov_4x3_bs = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
        top_scrim_frac=0.29,
    )
    cov_4x3_bs.save(mw_ready / "01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    bs_3x4_base = fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.26, bot_frac=0.18, side_frac=0.02, bg_rgb=(16, 13, 11)), 1800, 2400, focus_xy=(0.50, 0.50))
    cov_3x4_bs = draw_header_and_pills(
        bs_3x4_base,
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
        top_scrim_frac=0.28,
    )
    cov_3x4_bs.save(mw_ready / "02b_Cover_App_Bookshelf_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 3. Real-Life Photos 03_-05b_ (100% CLEAN UN-ANNOTATED GENUINE CAMERA PHOTOS!)
    hero_im.save(mw_ready / "03_RealLife_1_Painted_Studio_Hero_4x3.jpg", "JPEG", quality=95, optimize=True)
    Image.open(detail_src).convert("RGB").save(mw_ready / "04_RealLife_2_Painted_3Quarter_Angle_4x3.jpg", "JPEG", quality=95, optimize=True)
    Image.open(angle3_src).convert("RGB").save(mw_ready / "05_RealLife_3_Painted_Alternate_Angle_4x3.jpg", "JPEG", quality=95, optimize=True)
    Image.open(alt_src).convert("RGB").save(mw_ready / "05b_RealLife_4_Dramatic_Lighting_4x3.jpg", "JPEG", quality=95, optimize=True)

    # 4. Gallery Story Slides (06_ - 09_)
    s06_shelf = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text=f"{series_upper}  •  BOOKSHELF DISPLAY",
        title_text=cfg["bookshelf_title"],
        sub_text=cfg["bookshelf_sub"],
        bottom_pills=["PLANAR-TRUED 0.00MM WOBBLE BASE", "COLLECT THE FULL SERIES @COSPLAYDAD3D"],
        top_scrim_frac=0.28,
    )
    s06_shelf.save(mw_ready / "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg", "JPEG", quality=95, optimize=True)
    bs_fdm_clean.save(mw_ready / "06b_Gallery_1b_Bookshelf_Clean_4x3.jpg", "JPEG", quality=95, optimize=True)

    s07_call = build_callout_slide(
        hero_src,
        series_upper=series_upper,
        title_text=cfg["callout_title"],
        sub_text=cfg["callout_sub"],
        callouts=cfg["callouts"],
        bottom_pills=cfg["cover_pills"],
        pad_4side=cfg.get("callout_pad_4side", (0.18, 0.08, 0.16)),
    )
    s07_call.save(mw_ready / "07_Gallery_2_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)

    s08_plate = build_angles_and_plate_slide_4x3(detail_src, angle3_src, bmf_src, series_upper, cfg)
    s08_plate.save(mw_ready / "08_Gallery_3_360_Detail_And_Bambu_Plate_4x3.jpg", "JPEG", quality=95, optimize=True)

    if cad_src.exists():
        cad_im = Image.open(cad_src).convert("RGB")
        fit_crop(cad_im, 2400, 1800, focus_xy=(0.50, 0.50)).save(
            mw_ready / "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg", "JPEG", quality=95, optimize=True
        )

    # 5. Rule-D Audited GIF + 4:3 MP4 + 4:5 IG Reel MP4
    if not skip_video and raw_vid_4x3.exists() and raw_vid_4x5.exists():
        build_rule_d_videos_and_gif(
            src_4x3=raw_vid_4x3,
            src_4x5=raw_vid_4x5,
            out_gif_4x3=mw_ready / "10_Gallery_5_360_Turnaround.gif",
            out_mp4_4x3=mw_ready / "10b_360_Turnaround_4x3.mp4",
            out_mp4_4x5=ig_ready / "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4",
            mode=cfg["video_mode"],
            t_hero=cfg["t_hero"],
            t_start=cfg["t_start"],
            t_end=cfg["t_end"],
        )

    write_makerworld_docx(mw_ready / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", cfg, series_name=series_name, series_tag=series_tag)

    # 6. Companion Native 4:5 Instagram_Ready/ Carousel (1440x1800)
    ig1_base = fit_crop(pad_dark_4side(hero_im, top_frac=0.34, bot_frac=0.22, side_frac=0.04), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR BOOKSHELF LOOK ->", "FREE STL ON MAKERWORLD"],
        top_scrim_frac=0.29,
    )
    ig1.save(ig_ready / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig1b_base = fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.24, bot_frac=0.14, side_frac=0.02, bg_rgb=(16, 13, 11)), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1b = draw_header_and_pills(
        ig1b_base,
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR 360° VIDEO ->", "FREE STL ON MAKERWORLD"],
        top_scrim_frac=0.28,
    )
    ig1b.save(ig_ready / "01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig2_clean = fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.10, bot_frac=0.10, side_frac=0.02, bg_rgb=(16, 13, 11)), 1440, 1800, focus_xy=(0.50, 0.50))
    ig2_clean.save(ig_ready / "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig4_src = Image.open(detail_src).convert("RGB")
    fit_crop(pad_dark_4side(ig4_src, top_frac=0.18, bot_frac=0.18, side_frac=0.02), 1440, 1800, focus_xy=(0.50, 0.50)).save(
        ig_ready / "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ig5 = build_ig_spec_slide_4x5(angle3_src, bmf_src, series_upper, cfg)
    ig5.save(ig_ready / "05_IG_Engineered_Fit_And_Print_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig6 = build_ig_cta_slide(hero_src, series_upper, cfg["cta_headline"], cfg["cover_title_4x3"])
    ig6.save(ig_ready / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(ig_ready / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", cfg, series_name=series_name)

    # Update MODEL_LISTING.md
    update_model_listing_md(model_dir, cfg, series_name=series_name)

    # 7. Build Facebook_And_Community_Ready/ via our standard guardrail script!
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), key, "--archetype", "bookish_shelf"],
        check=True,
    )
    # Also ensure the Rule-D audited clean 4:3 video lands cleanly in Facebook_And_Community_Ready/04_FB_Clean_Video.mp4!
    fb_dir = model_dir / "Facebook_And_Community_Ready"
    mw_mp4 = mw_ready / "10b_360_Turnaround_4x3.mp4"
    if fb_dir.exists() and mw_mp4.exists():
        shutil.copy2(mw_mp4, fb_dir / "04_FB_Clean_Video.mp4")

    print(f"[{key}] COMPLETE — MakerWorld_Ready/, Instagram_Ready/, Facebook_And_Community_Ready/ & MODEL_LISTING.md ready!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series-name", default="Shelf-Edge Companions")
    ap.add_argument("--mw82-fdm", default="")
    ap.add_argument("--mw83-fdm", default="")
    ap.add_argument("--mw85-fdm", default="")
    ap.add_argument("--mw90-fdm", default="")
    ap.add_argument("--only", default="", help="Comma-separated keys like MW_82,MW_83")
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()

    wanted = [x.strip().upper() for x in args.only.split(",") if x.strip()] if args.only else ["MW_82", "MW_83", "MW_85", "MW_90"]
    fdm_map = {
        "MW_82": args.mw82_fdm,
        "MW_83": args.mw83_fdm,
        "MW_85": args.mw85_fdm,
        "MW_90": args.mw90_fdm,
    }
    for k in wanted:
        p = Path(fdm_map[k]) if fdm_map[k] else (MW_MODELS_DIR / MODELS_CONFIG[k]["folder"] / "02_Paint_And_Finish_Concepts" / "02_FDM_LayerPreserving_Bookshelf_2400x1800.jpg")
        assert p.exists(), f"Missing FDM bookshelf lifestyle image for {k}: {p}"
        build_single_model(k, p, series_name=args.series_name, skip_video=args.skip_video)


if __name__ == "__main__":
    main()
