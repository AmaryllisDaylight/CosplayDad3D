#!/usr/bin/env python3
from __future__ import annotations

import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
"""
Stage-1 Complete `MakerWorld_Ready/` + Native `1440x1800` (4:5) `Instagram_Ready/` Package Builder
for the Entire MW_60 Lightkeeper Lantern Ecosystem:
  1. `MW_60_Flinns_Lantern_XL_19in` (19.0" / 482.6 mm, 8-Wrap / 60 LEDs / 1.0m, 12× Ø6×3mm magnets)
  2. `MW_60_Flinns_Lantern`         (13.1" / 333.0 mm, 5-Wrap / 30 LEDs / 0.5m, 10× Ø6×2mm magnets)
  3. `MW_60_Flins_Lantern_Wall_Hook` (9.7" / 246.0 mm Concealed Slide-Down Wall Sconce)

Explicitly implements Two-Stage Honesty (`MAKERWORLD_READY_PLAYBOOK.md`):
  - Holds `MakerWorld_Ready/01_–05_` and `Instagram_Ready/01_IG_Hero` open for the physical build + Mia's
    painted & wired lantern photos/video (zero fake CAD covers!),
  - Pre-builds and numbers 100% of the `2400x1800` (4:3) MakerWorld Story Slides (`06_–11_`), Documentation
    PDFs (`12_DOC_Build_Guide.pdf`, `13_DOC_Arduino_Code.pdf`), `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, AND
    native `1440x1800` (4:5) Instagram Carousel Slides (`02_–06_`) + `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`!
"""

import shutil
import sys
from pathlib import Path

import docx
import numpy as np
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"
IG_W, IG_H = 1440, 1800
MW_W, MW_H = 2400, 1800

EMERALD = (20, 202, 118, 255)
CYAN = (56, 189, 248, 255)
GOLD = (234, 182, 76, 255)
DARK_GLASS = (12, 17, 26, 244)

BANNED_TAGS = {
    "warhammer", "warhammer 40k", "40k", "age of sigmar", "aos", "citadel",
    "space marine", "kill team", "necromunda", "dnd", "dungeons and dragons", "battletech",
}


def load_din(size: int, weight: int = 700, width: int = 85) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_render_into_box(im: Image.Image, box_w: int, box_h: int, bg_rgb: tuple[int, int, int] = (12, 16, 23), pad_frac: float = 0.03) -> Image.Image:
    """Fits an entire CAD render inside `(box_w, box_h)` with zero side-clipping and seamless dark studio vignette!"""
    w0, h0 = im.size
    avail_w = int(box_w * (1.0 - 2 * pad_frac))
    avail_h = int(box_h * (1.0 - 2 * pad_frac))
    sc = min(avail_w / w0, avail_h / h0)
    nw, nh = max(1, int(round(w0 * sc))), max(1, int(round(h0 * sc)))
    resized = im.convert("RGB").resize((nw, nh), Image.Resampling.LANCZOS)

    # Sample corner color of source render so the canvas blends 100% invisibly!
    arr_s = np.asarray(resized, dtype=np.float32)
    corner_med = tuple(int(v) for v in np.median(np.concatenate([arr_s[:8, :, :], arr_s[-8:, :, :]], axis=0).reshape(-1, 3), axis=0))
    canvas = Image.new("RGB", (box_w, box_h), corner_med)
    ox, oy = (box_w - nw) // 2, (box_h - nh) // 2
    canvas.paste(resized, (ox, oy))

    # Add subtle radial studio glow + top/bottom dark vignette
    arr = np.asarray(canvas, dtype=np.float32).copy()
    yy = np.linspace(0.0, 1.0, box_h, dtype=np.float32)[:, None]
    dark = np.array([[[float(bg_rgb[0]), float(bg_rgb[1]), float(bg_rgb[2])]]], dtype=np.float32)
    t_top = (np.clip((0.26 - yy) / 0.22, 0.0, 1.0) ** 1.5) * 0.88
    t_bot = (np.clip((yy - 0.84) / 0.16, 0.0, 1.0) ** 1.5) * 0.88
    arr = arr * (1.0 - t_top[..., None]) + dark * t_top[..., None]
    arr = arr * (1.0 - t_bot[..., None]) + dark * t_bot[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_ig_header_and_footer(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    subtitle_text: str,
    bottom_pills: list[str] | None = None,
    swipe_cue: bool = True,
    badge_fill: tuple[int, int, int, int] = EMERALD,
    y_top_frac: float = 0.038,
) -> Image.Image:
    canvas = im.convert("RGBA")
    w, h = canvas.size

    badge_sz, title_sz, sub_sz = 31, 98, 42
    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while (f_title.getbbox(title_text)[2] - f_title.getbbox(title_text)[0]) > w * 0.90 and title_sz > 54:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)

    while (f_sub.getbbox(subtitle_text)[2] - f_sub.getbbox(subtitle_text)[0]) > w * 0.90 and sub_sz > 28:
        sub_sz -= 2
        f_sub = load_din(sub_sz, 700, 84)

    y_top = int(h * y_top_frac)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 24, 10
    pill_w, pill_h = bw + 2 * pad_x, bh + 2 * pad_y
    px0, py0 = (w - pill_w) // 2, y_top

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, py0 + 5, px0 + pill_w, py0 + pill_h + 5], radius=pill_h // 2, fill=(0, 0, 0, 175))

    tb = f_title.getbbox(title_text)
    tx = (w - (tb[2] - tb[0])) // 2 - tb[0]
    ty = py0 + pill_h + 22 - tb[1]
    sd.text((tx, ty + 6), title_text, font=f_title, fill=(0, 0, 0, 200))

    sb = f_sub.getbbox(subtitle_text)
    sx = (w - (sb[2] - sb[0])) // 2 - sb[0]
    sy = ty + tb[3] + 18 - sb[1]
    sd.text((sx, sy + 5), subtitle_text, font=f_sub, fill=(0, 0, 0, 185))

    sh = sh.filter(ImageFilter.GaussianBlur(radius=7))
    canvas = Image.alpha_composite(canvas, sh)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=pill_h // 2, fill=badge_fill)
    od.text((px0 + pad_x - bb[0], py0 + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 22, 16, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), subtitle_text, font=f_sub, fill=GOLD)

    if bottom_pills or swipe_cue:
        pills = list(bottom_pills or [])
        f_p = load_din(26, 700, 86)
        gap, px_p, py_p = 12, 18, 10
        boxes = []
        for txt in pills:
            b = f_p.getbbox(txt)
            boxes.append((txt, b, (b[2] - b[0]) + 2 * px_p, (b[3] - b[1]) + 2 * py_p, False))
        if swipe_cue:
            stxt = "SWIPE >>"
            b = f_p.getbbox(stxt)
            boxes.append((stxt, b, (b[2] - b[0]) + 2 * px_p, (b[3] - b[1]) + 2 * py_p, True))

        total_w = sum(x[2] for x in boxes) + gap * (len(boxes) - 1)
        cur_x = (w - total_w) // 2
        by0 = int(h * 0.955) - boxes[0][3]
        for txt, b, box_w, box_h, is_sw in boxes:
            if is_sw:
                od.rounded_rectangle([cur_x, by0, cur_x + box_w, by0 + box_h], radius=box_h // 2, fill=EMERALD)
                od.text((cur_x + px_p - b[0], py0 + (by0 - py0) + py_p - b[1]), txt, font=f_p, fill=(7, 24, 15, 255))
            else:
                od.rounded_rectangle([cur_x, by0, cur_x + box_w, by0 + box_h], radius=box_h // 2, fill=DARK_GLASS, outline=(56, 189, 248, 200), width=2)
                od.text((cur_x + px_p - b[0], by0 + py_p - b[1]), txt, font=f_p, fill=(246, 249, 255, 255))
            cur_x += box_w + gap

    canvas = Image.alpha_composite(canvas, ov)
    return canvas.convert("RGB")


def add_bottom_spec_cards_4x5(
    base_im: Image.Image,
    cards: list[tuple[str, str, tuple[int, int, int, int]]],
    y_start: int = 1265,
) -> Image.Image:
    """Draws 3 or 4 clean rounded dark-glass feature rows in the lower zone of a 1440x1800 slide (zero crossing lines!)."""
    canvas = base_im.convert("RGBA")
    d = ImageDraw.Draw(canvas)
    f_t = load_din(31, 700, 85)
    f_s = load_din(24, 500, 88)

    n = len(cards)
    row_h = 96 if n <= 4 else 82
    gap_y = 14
    x0, x1 = 68, IG_W - 68
    cur_y = y_start
    for title_c, sub_c, acc in cards:
        d.rounded_rectangle([x0, cur_y, x1, cur_y + row_h], radius=18, fill=(11, 16, 25, 240), outline=acc, width=3)
        d.rounded_rectangle([x0 + 12, cur_y + 12, x0 + 20, cur_y + row_h - 12], radius=4, fill=acc)
        bt = f_t.getbbox(title_c)
        bs = f_s.getbbox(sub_c)
        d.text((x0 + 34 - bt[0], cur_y + 13 - bt[1]), title_c, font=f_t, fill=(250, 252, 255, 255))
        d.text((x0 + 34 - bs[0], cur_y + 52 - bs[1]), sub_c, font=f_s, fill=(186, 204, 226, 255))
        cur_y += row_h + gap_y
    return canvas.convert("RGB")


def build_exploded_ig_slide_4x5(raw_exploded_path: Path, is_xl: bool) -> Image.Image:
    """Native 1440x1800 4:5 Exploded Engineering Slide: full uncropped exploded kit on top + 4 crisp engineering cards below!"""
    canvas = Image.new("RGB", (IG_W, IG_H), (14, 19, 28))
    raw_im = Image.open(raw_exploded_path).convert("RGB")
    # Place full 2400x1800 raw exploded render across `Y = 265 .. 1255` (`1380 × 990` -> 100% of all parts visible, zero clipping!)
    hero_strip = fit_render_into_box(raw_im, 1380, 960, bg_rgb=(14, 19, 28), pad_frac=0.01)
    canvas.paste(hero_strip, ((IG_W - 1380) // 2, 285))

    scale_lbl = '19.0" GRAND XL (482.6mm)' if is_xl else '13.1" PROP SCALE (333mm)'
    wraps_lbl = "8-Wrap • 60 LEDs (1.0m)" if is_xl else "5-Wrap • 30 LEDs (0.5m)"
    mag_lbl = "12× Ø6×3mm" if is_xl else "10× Ø6×2mm"

    canvas = draw_ig_header_and_footer(
        canvas,
        badge_text=f"PDF BUILD GUIDE • BOM • CODE INCLUDED  •  {scale_lbl}",
        title_text="EXPLODED MULTI-PART KIT",
        subtitle_text="PAINT METAL CAGE FIRST  •  DROP GLASS & LED CORE IN LAST",
        bottom_pills=["ZERO MASKING TAPE", "ZERO VISIBLE SCREWS"],
        swipe_cue=True,
    )

    cards = [
        (
            "180° ROTATING HANDLE + SWINGING FINIAL",
            "Monolithic double-shear rivet pins & vertical wishbone finial (0 supports!)",
            GOLD,
        ),
        (
            "1.64mm 4-WALL OPTICAL PEAR DIFFUSERS",
            "Pure concentric translucent walls = zero internal infill lattice shadows!",
            CYAN,
        ),
        (
            f"GLOWING {wraps_lbl.upper()} ESP32 CORE",
            "DC 5V WS2812B ECO + Adafruit Sparkle Motion Mini + wide USB-C slot",
            EMERALD,
        ),
        (
            f"1-SECOND MAGNETIC REAR DOOR ({mag_lbl})",
            "Pop off back cage anytime to tap mode button '0' or swap 1S LiPo!",
            GOLD,
        ),
    ]
    return add_bottom_spec_cards_4x5(canvas, cards, y_start=1248)


def build_xray_ig_slide_4x5(raw_xray_path: Path, is_xl: bool) -> Image.Image:
    canvas = Image.new("RGB", (IG_W, IG_H), (13, 18, 27))
    raw_im = Image.open(raw_xray_path).convert("RGB")
    # Crop tightly around the glowing central lantern in the X-ray scene
    w0, h0 = raw_im.size
    crop_box = (int(w0 * 0.22), int(h0 * 0.04), int(w0 * 0.78), int(h0 * 0.96))
    xray_c = fit_render_into_box(raw_im.crop(crop_box), 1340, 960, bg_rgb=(13, 18, 27), pad_frac=0.01)
    canvas.paste(xray_c, ((IG_W - 1340) // 2, 285))

    leds_n = "60 LEDs • 1.0m" if is_xl else "30 LEDs • 0.5m"
    canvas = draw_ig_header_and_footer(
        canvas,
        badge_text="INTERNAL X-RAY CUTAWAY  •  DUAL POWER SYSTEM",
        title_text="EMBERCORE LIGHT ENGINE",
        subtitle_text="CORDLESS 1S LIPO CON MODE  OR  24/7 USB-C ROOM SCONCE",
        bottom_pills=["21 FIRE & STORM MODES", "AUTO-SAVE MEMORY"],
        swipe_cue=True,
        badge_fill=CYAN,
    )

    cards = [
        ("ADAFRUIT SPARKLE MOTION MINI ESP32", "Built-in 5V level shifter on Pad 33 • USB-C programmable in 5 mins", EMERALD),
        (f"HELICAL 5V WS2812B STRIP ({leds_n})", "10.8mm recessed 45° support-free groove • 12–18mm optical air gap", CYAN),
        ("3.4× WIDER USB-C + ESP32 PASS-THROUGH", "Push wired controller & braided USB-C plug straight into hollow core!", GOLD),
    ]
    return add_bottom_spec_cards_4x5(canvas, cards, y_start=1315)


def build_bento_4card_ig_slide_4x5(cards_src: list[tuple[Path, str, tuple[int, int, int, int]]], badge: str, title: str, sub: str) -> Image.Image:
    bg = Image.new("RGB", (IG_W, IG_H), (12, 16, 23))
    base = draw_ig_header_and_footer(
        bg,
        badge_text=badge,
        title_text=title,
        subtitle_text=sub,
        bottom_pills=["FITS 256×256×256mm BAMBU", "NO AMS NEEDED"],
        swipe_cue=True,
    ).convert("RGBA")

    cw, ch = 646, 610
    x_cols = [54, IG_W - 54 - cw]
    y_rows = [355, 1005]
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=24, fill=255)
    f_lbl = load_din(25, 700, 85)

    for idx, (p_im, lbl, col) in enumerate(cards_src[:4]):
        r, c = divmod(idx, 2)
        cx, cy = x_cols[c], y_rows[r]
        im_s = Image.open(p_im).convert("RGB")
        # Fit the clean un-annotated render into the upper area above the bottom label pill (zero clipped text or geometry!)
        inner_h = ch - 68
        fitted_top = fit_render_into_box(im_s, cw, inner_h, bg_rgb=(15, 21, 31), pad_frac=0.03)
        tile = Image.new("RGB", (cw, ch), (12, 17, 25))
        tile.paste(fitted_top, (0, 0))

        base.paste(tile.convert("RGBA"), (cx, cy), mask)
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([cx, cy, cx + cw - 1, cy + ch - 1], radius=24, outline=col, width=3)

        bb = f_lbl.getbbox(lbl)
        pw, ph = (bb[2] - bb[0]) + 30, (bb[3] - bb[1]) + 16
        px = cx + (cw - pw) // 2
        py = cy + ch - ph - 14
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=(10, 14, 21, 244), outline=col, width=2)
        d.text((px + 15 - bb[0], py + 8 - bb[1]), lbl, font=f_lbl, fill=(248, 250, 255, 255))

    return base.convert("RGB")


def build_included_docs_and_bom_slide_4x5(mw_dir: Path, is_xl: bool) -> Image.Image:
    """Dedicated high-converting slide selling 'STEP-BY-STEP PDF GUIDE • FULL BOM • READY-TO-PASTE CODE INCLUDED' using 3 clean un-annotated renders!"""
    bg = Image.new("RGB", (IG_W, IG_H), (12, 16, 24))
    base = draw_ig_header_and_footer(
        bg,
        badge_text="ZERO GUESSWORK  •  BEGINNER-FRIENDLY ELECTRONICS",
        title_text="FULL BUILD GUIDE & BOM",
        subtitle_text="STEP-BY-STEP PDF MANUAL + COPY-PASTE ESP32 CODE INCLUDED",
        bottom_pills=['13.1" STANDARD', '19.0" GRAND XL', "WALL SCONCE MOUNT"],
        swipe_cue=True,
        badge_fill=GOLD,
    ).convert("RGBA")

    # 3-up un-annotated showcase row (`13.1" Prop` | `19.0" Grand XL` | `Concealed Wall Sconce`) — ZERO clipped leader lines!
    trio = [
        (
            mw_dir / "MW_60_Flinns_Lantern" / "07_Real_Print_Photos" / "09_Flinns_Lantern_Verify_Assembled_Hero.png",
            '13.1" PROP LANTERN',
            CYAN,
        ),
        (
            mw_dir / "MW_60_Flinns_Lantern_XL_19in" / "07_Real_Print_Photos" / "09_Flinns_Lantern_XL_19in_Verify_Assembled_Hero.png",
            '19.0" GRAND XL',
            GOLD,
        ),
        (
            mw_dir / "MW_60_Flins_Lantern_Wall_Hook" / "07_Real_Print_Photos" / "08_Flins_Wall_Hook_Verify_Lantern_Hanging_Fit.png",
            "HIDDEN WALL SCONCE",
            EMERALD,
        ),
    ]
    tw, th, gap = 414, 470, 27
    start_x = (IG_W - (3 * tw + 2 * gap)) // 2
    cy = 340
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=22, fill=255)
    f_mini = load_din(22, 700, 85)

    for i, (p_src, lbl, col) in enumerate(trio):
        cx = start_x + i * (tw + gap)
        im_p = Image.open(p_src).convert("RGB")
        top_fit = fit_render_into_box(im_p, tw, th - 58, bg_rgb=(15, 21, 31), pad_frac=0.03)
        card = Image.new("RGB", (tw, th), (12, 17, 25))
        card.paste(top_fit, (0, 0))
        base.paste(card.convert("RGBA"), (cx, cy), mask)
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([cx, cy, cx + tw - 1, cy + th - 1], radius=22, outline=col, width=3)
        bb = f_mini.getbbox(lbl)
        pw, ph = (bb[2] - bb[0]) + 24, (bb[3] - bb[1]) + 14
        px = cx + (tw - pw) // 2
        py = cy + th - ph - 12
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=(10, 14, 21, 244), outline=col, width=2)
        d.text((px + 12 - bb[0], py + 7 - bb[1]), lbl, font=f_mini, fill=(248, 250, 255, 255))

    # Checklist Box of Everything Included in the Free Download
    leds_spec = "60 LEDs / 1.00m (XL) or 30 LEDs / 0.50m (Std)" if is_xl else "30 LEDs / 0.50m (Std) or 60 LEDs / 1.00m (XL)"
    mag_spec = "12× Ø6×3mm (XL) / 10× Ø6×2mm (Std) neodymium discs"
    items = [
        ("ILLUSTRATED PDF ASSEMBLY MANUAL", "Multi-plate slicer settings (4-wall 0%-infill glass!), paint order & magnet polarity", EMERALD),
        ("EXACT NON-AFFILIATE BOM SHOPPING LIST", f"Adafruit Sparkle Motion Mini (#6160) • 5V WS2812B ({leds_spec})", CYAN),
        ("3-WIRE PINOUT DIAGRAM (5V • PAD 33 • GND)", f"{mag_spec} • Cordless 1S LiPo or 24/7 USB-C", GOLD),
        ("10-SECOND COPY-PASTE ARDUINO CODE PDF", "21 built-in Fire2012 Blue Soulfire, Storm, Plasma & Breath modes!", EMERALD),
    ]
    return add_bottom_spec_cards_4x5(base.convert("RGB"), items, y_start=845)


def build_cta_endcard_4x5(preview_im_path: Path, model_short_title: str, status_badge: str, keyword: str, highlights: list[str]) -> Image.Image:
    hero_im = Image.open(preview_im_path).convert("RGB")
    amb = hero_im.resize((IG_W, IG_H), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=34))
    amb_arr = np.asarray(amb, dtype=np.float32) * 0.22 + np.array([[[10.0, 14.0, 21.0]]], dtype=np.float32) * 0.78
    canvas = Image.fromarray(np.clip(amb_arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(canvas)

    f_top = load_din(34, 700, 85)
    t_txt = "FREE STL + PDF GUIDE + CODE ON MAKERWORLD"
    tb = f_top.getbbox(t_txt)
    pw, ph = (tb[2] - tb[0]) + 52, (tb[3] - tb[1]) + 22
    px, py = (IG_W - pw) // 2, 64
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=EMERALD)
    d.text((px + 26 - tb[0], py + 11 - tb[1]), t_txt, font=f_top, fill=(7, 24, 15, 255))

    f_h = load_din(102, 700, 84)
    h_txt = "@CosplayDad3D"
    hb = f_h.getbbox(h_txt)
    d.text(((IG_W - (hb[2] - hb[0])) // 2 - hb[0], 152 - hb[1]), h_txt, font=f_h, fill=(250, 252, 255, 255))

    f_sub = load_din(43, 700, 85)
    s_txt = "MakerWorld.com/@CosplayDad3D"
    sb = f_sub.getbbox(s_txt)
    d.text(((IG_W - (sb[2] - sb[0])) // 2 - sb[0], 274 - sb[1]), s_txt, font=f_sub, fill=GOLD)

    cw, ch = 1240, 555
    cx, cy = (IG_W - cw) // 2, 354
    thumb = fit_render_into_box(hero_im, cw, ch, bg_rgb=(12, 17, 26), pad_frac=0.02)
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=28, fill=255)
    canvas.paste(thumb.convert("RGBA"), (cx, cy), mask)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([cx, cy, cx + cw - 1, cy + ch - 1], radius=28, outline=EMERALD, width=4)

    d.rounded_rectangle([cx + 24, cy + ch - 92, cx + cw - 24, cy + ch - 18], radius=18, fill=(10, 14, 20, 240), outline=GOLD, width=2)
    f_mt = load_din(33, 700, 85)
    full_m = f"{model_short_title}   •   {status_badge}"
    while (f_mt.getbbox(full_m)[2] - f_mt.getbbox(full_m)[0]) > (cw - 84) and f_mt.size > 22:
        f_mt = load_din(f_mt.size - 2, 700, 85)
    mb = f_mt.getbbox(full_m)
    d.text((cx + (cw - (mb[2] - mb[0])) // 2 - mb[0], cy + ch - 55 - (mb[3] - mb[1]) // 2 - mb[1]), full_m, font=f_mt, fill=(248, 250, 255, 255))

    bx0, by0, bx1, by1 = 96, 948, IG_W - 96, 1545
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=28, fill=(13, 19, 27, 245), outline=(45, 62, 82, 255), width=3)

    f_st_hdr = load_din(37, 700, 85)
    sh_txt = "HOW TO DOWNLOAD THE STLs + PDF BUILD GUIDE:"
    shb = f_st_hdr.getbbox(sh_txt)
    d.text(((IG_W - (shb[2] - shb[0])) // 2 - shb[0], by0 + 26 - shb[1]), sh_txt, font=f_st_hdr, fill=EMERALD)

    steps = [
        ("1", f"Tap Bio Link / 'Learn More' (or comment '{keyword}' for instant DM link)"),
        ("2", "Download the Multi-Plate STLs/.3MF + Illustrated PDF Build & BOM Guide"),
        ("3", "Copy-paste the included 21-Mode Fire2012 ESP32 code in 5 minutes!"),
    ]
    f_num = load_din(35, 700, 85)
    f_step = load_din(31, 700, 85)
    sy_cur = by0 + 102
    for n_str, s_line in steps:
        d.ellipse([bx0 + 34, sy_cur, bx0 + 88, sy_cur + 54], fill=EMERALD)
        nb = f_num.getbbox(n_str)
        d.text((bx0 + 61 - (nb[2] - nb[0]) // 2 - nb[0], sy_cur + 27 - (nb[3] - nb[1]) // 2 - nb[1]), n_str, font=f_num, fill=(7, 24, 15, 255))
        sb_i = f_step.getbbox(s_line)
        d.text((bx0 + 108 - sb_i[0], sy_cur + 27 - (sb_i[3] - sb_i[1]) // 2 - sb_i[1]), s_line, font=f_step, fill=(245, 248, 255, 255))
        sy_cur += 90

    d.rounded_rectangle([bx0 + 30, by1 - 166, bx1 - 30, by1 - 26], radius=18, fill=(20, 29, 40, 255), outline=GOLD, width=2)
    f_tip1 = load_din(29, 700, 85)
    f_tip2 = load_din(26, 700, 85)
    t1 = "SCROLLING ON YOUR PHONE? TAP 'COLLECT / SAVE' ON MAKERWORLD"
    t2 = "SO IT'S WAITING IN BAMBU STUDIO ON YOUR PC!  •  " + "  •  ".join(highlights[:2])
    while (f_tip2.getbbox(t2)[2] - f_tip2.getbbox(t2)[0]) > (bx1 - bx0 - 88) and f_tip2.size > 20:
        f_tip2 = load_din(f_tip2.size - 2, 700, 85)
    tb1 = f_tip1.getbbox(t1)
    tb2 = f_tip2.getbbox(t2)
    d.text(((IG_W - (tb1[2] - tb1[0])) // 2 - tb1[0], by1 - 142 - tb1[1]), t1, font=f_tip1, fill=GOLD)
    d.text(((IG_W - (tb2[2] - tb2[0])) // 2 - tb2[0], by1 - 84 - tb2[1]), t2, font=f_tip2, fill=(230, 238, 248, 255))

    cta_y0, cta_y1 = 1590, 1710
    d.rounded_rectangle([96, cta_y0, IG_W - 96, cta_y1], radius=60, fill=EMERALD)
    f_cta = load_din(39, 700, 85)
    cta_txt = f"COMMENT '{keyword}' FOR DIRECT LINK  •  OR TAP BIO LINK"
    cb = f_cta.getbbox(cta_txt)
    d.text(((IG_W - (cb[2] - cb[0])) // 2 - cb[0], (cta_y0 + cta_y1) // 2 - (cb[3] - cb[1]) // 2 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))
    return canvas.convert("RGB")


def stamp_included_badge_on_mw_slide(src_jpg: Path, dst_jpg: Path, *, is_hook: bool = False) -> None:
    """Copies the 2400x1800 4:3 Exploded Slide and adds a crisp 'PDF GUIDE • BOM • CODE INCLUDED' pill in the upper-right!"""
    im = Image.open(src_jpg).convert("RGBA")
    d = ImageDraw.Draw(im)
    f_b = load_din(27, 700, 86)
    txt = "PDF INSTALL GUIDE • BOM INCLUDED" if is_hook else "PDF GUIDE • BOM • CODE INCLUDED"
    bb = f_b.getbbox(txt)
    pw, ph = (bb[2] - bb[0]) + 38, (bb[3] - bb[1]) + 18
    x1 = MW_W - 46
    x0 = x1 - pw
    y0 = 44
    d.rounded_rectangle([x0, y0, x1, y0 + ph], radius=ph // 2, fill=(15, 22, 34, 242), outline=GOLD, width=3)
    d.text((x0 + 19 - bb[0], y0 + 9 - bb[1]), txt, font=f_b, fill=GOLD)
    im.convert("RGB").save(dst_jpg, quality=96, subsampling=0)


def write_mw_upload_answers_docx(
    docx_path: Path,
    *,
    is_xl: bool,
    is_hook: bool = False,
) -> None:
    doc = docx.Document()
    norm = doc.styles["Normal"]
    norm.font.name = "Calibri"
    norm.font.size = Pt(10.5)

    if is_hook:
        proj_label = 'MW_60 Gothic Lantern Wall Sconce Hook (9.7" / 246mm — Concealed Slide-Down Cleat)'
        titles = [
            "Gothic Lantern Wall Hook - Hidden Screw Cleat",
            "Cosplay Lantern Wall Sconce - Concealed Mount",
            "Dark Fantasy Wall Hook Sconce - No Supports",
        ]
        tags = [
            "lantern hook", "wall sconce", "wall hook", "hidden mount", "french cleat",
            "cosplay prop", "fantasy decor", "gothic sconce", "lamp bracket", "no supports",
            "lightkeeper", "nodkrai", "genshin cosplay", "prop display", "bambulab", "cosplaydad3d",
        ]
        category = "Household > Home Decor (or Hobby & DIY > Cosplay)"
    elif is_xl:
        proj_label = 'MW_60 Flinn\'s Lantern XL (19.0" / 482.6mm — 8-Wrap 60-LED Articulated Prop & Sconce)'
        titles = [
            "Flinns Lantern XL 19in LED Prop + PDF Build Guide",
            "19in Soulfire LED Cosplay Lantern + Guide & Code",
            "Grand 19in Articulated LED Lantern - Fits 256mm",
        ]
        tags = [
            "flinnslantern", "flins", "cosplay lantern", "led lantern", "soulfire",
            "lightkeeper", "nodkrai", "genshin cosplay", "articulated prop", "ws2812b",
            "esp32", "sparklemotion", "fire2012", "embercore", "magnetic", "bambulab", "cosplaydad3d",
        ]
        category = "Hobby & DIY > Cosplay (or Household > Lighting > Lamps)"
    else:
        proj_label = 'MW_60 Flinn\'s Lantern (13.1" / 333mm — 5-Wrap 30-LED Articulated Prop & Desk Lamp)'
        titles = [
            "Flinns Lantern 13in LED Prop + PDF Guide & Code",
            "Articulated Blue-Flame LED Cosplay Lantern + BOM",
            "Soulfire Lightkeeper LED Lantern - ESP32 + Guide",
        ]
        tags = [
            "flinnslantern", "flins", "cosplay lantern", "led lantern", "soulfire",
            "lightkeeper", "nodkrai", "genshin cosplay", "articulated prop", "ws2812b",
            "esp32", "sparklemotion", "fire2012", "embercore", "magnetic", "bambulab", "cosplaydad3d",
        ]
        category = "Hobby & DIY > Cosplay (or Household > Lighting > Lamps)"

    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    for tg in tags:
        assert tg.lower() not in BANNED_TAGS, f"Banned trademark tag detected: {tg}"

    doc.add_heading(f"MakerWorld Upload Guide — {proj_label}", level=1)

    # STAGE 1 HONEST STATUS BOX
    tbl_st = doc.add_table(rows=1, cols=1)
    c_st = tbl_st.cell(0, 0)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFBEB"/>')
    c_st._tc.get_or_add_tcPr().append(shd)
    p_st = c_st.paragraphs[0]
    r_st = p_st.add_run(
        "CURRENT STATUS — STAGE 1 COMPLETE (CAD STORY SLIDES 06–11 + PDF BUILD GUIDE + BOM + CODE READY!)\n"
    )
    r_st.bold = True
    r_st.font.color.rgb = RGBColor(0xB4, 0x53, 0x09)
    p_st.add_run(
        "• WHAT WE STILL NEED BEFORE HITTING PUBLISH: Slots 01_Cover_Web_4x3, 02_Cover_App_3x4, and 03–05_RealLife "
        "are intentionally held open for your fresh V3 body print + Mia's painted & wired lantern photos (MakerWorld "
        "requires real physical print photos—never CAD renders—for covers & the Real-Life row!).\n"
        "• NEXT STEP ONCE PAINTED & LIT: Drop 4 quick photos (1. Glowing Hero in dim room, 2. Held in hand by handle, "
        "3. Magnetic rear door popped open showing LED core, 4. Parts on Bambu PEI plate) + 1 short 10s vertical video "
        "into 01_Inbox_Drop/ and say 'makerworld_ready for MW_60' — Slots 01–05 will auto-populate in 60 seconds!"
    )

    doc.add_heading("1. Step 1 — Raw Model Files & Type", level=2)
    doc.add_paragraph("• Model Type: Original\n• Does this model include a Laser & Cut model?: No")
    if is_hook:
        doc.add_paragraph(
            "• Upload from 05_Final_STL_Under500k/:\n"
            "  1) Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.stl (9.7\" laser-flat wall sconce — 0 supports)\n"
            "  2) Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl (Concealed 2-screw wall cleat)"
        )
    elif is_xl:
        doc.add_paragraph(
            "• Upload all 10 modular STLs from 05_Final_STL_Under500k/ (LED_1 through LED_9 — every part fits < 246 mm on standard 256mm Bambu printers!)."
        )
    else:
        doc.add_paragraph(
            "• Upload all 9 modular STLs from 05_Final_STL_Under500k/ (LED_1 through LED_8 — fits all 256mm Bambu printers!)."
        )

    doc.add_heading("2. Step 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    if is_hook:
        doc.add_paragraph(
            "• [PENDING REAL PRINT] 01_Cover_Web_4x3_2400x1800.jpg -> Web/App Cover 4:3\n"
            "• [PENDING REAL PRINT] 02_Cover_App_3x4_1800x2400.jpg -> App Cover 3:4\n"
            "• [PENDING REAL PRINT] 03–05_RealLife_*.jpg -> * Real life photos (3 clean un-annotated print photos)\n"
            "• [READY NOW] 06_Gallery_1_Concealed_Cleat_Exploded_4x3.jpg -> Model Pictures (#1)\n"
            "• [READY NOW] 07_Gallery_2_Prop_Ecosystem_And_Sconce_4x3.jpg -> Model Pictures (#2)\n"
            "• [READY NOW] 08_DOC_Wall_Hook_Install_Guide_And_BOM.pdf -> Documentation ('Assembly Guide' upload slot!)"
        )
    else:
        doc.add_paragraph(
            "• [PENDING REAL PRINT + MIA PAINT] 01_Cover_Web_4x3_2400x1800.jpg -> * Web/App Cover 4:3\n"
            "• [PENDING REAL PRINT + MIA PAINT] 02_Cover_App_3x4_1800x2400.jpg -> App Cover 3:4\n"
            "• [PENDING REAL PRINT + MIA PAINT] 03_RealLife_1_GlowingHero_4x3.jpg, 04_RealLife_2_MagneticAccess_4x3.jpg, 05_RealLife_3_PEIPlate_4x3.jpg -> * Real life photos (ZERO text/lines!)\n"
            "• [READY NOW] 06_Gallery_1_Exploded_Engineering_4x3.jpg -> Model Pictures (#1)\n"
            "• [READY NOW] 07_Gallery_2_XRay_EmberCore_Electronics_4x3.jpg -> Model Pictures (#2)\n"
            "• [READY NOW] 08_Gallery_3_Articulated_Handle_And_Finial_4x3.jpg -> Model Pictures (#3)\n"
            "• [READY NOW] 09_Gallery_4_Magnetic_Rear_Access_4x3.jpg -> Model Pictures (#4)\n"
            "• [READY NOW] 10_Gallery_5_Bambu_MultiPlate_Layout_4x3.jpg -> Model Pictures (#5)\n"
            "• [READY NOW] 11_Gallery_6_Prop_Family_And_Wall_Sconce_4x3.jpg -> Model Pictures (#6)\n"
            "• [READY NOW — UPLOAD TO DOCUMENTATION!] 12_DOC_Complete_Build_Guide_And_BOM.pdf -> Documentation ('Assembly Guide')\n"
            "• [READY NOW — UPLOAD TO DOCUMENTATION!] 13_DOC_CopyPaste_ESP32_Arduino_Code.pdf -> Documentation ('Other / Code')"
        )

    doc.add_heading("3. Step 2 — Model Name (<=50 Chars), Category, Tags & License", level=2)
    for idx, ttl in enumerate(titles, 1):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"Option {idx} [{len(ttl)}/50 chars]: ").bold = True
        p.add_run(ttl)
    doc.add_paragraph(f"• Category: {category}")
    doc.add_paragraph("• Tags (paste comma-separated): " + ", ".join(tags))
    doc.add_paragraph(
        "• License (Standard Digital File License -> 4× No): Allow adaptations: No | Commercial: No | Redistribute: No | Bambu Handy Only: No\n"
        "• Exclusive Model Program: Toggle ON for +10%–25% bonus MakerWorld points!"
    )

    doc.add_heading("4. Step 2 — Rich-Text Copy-Paste Description & Boost Me Copy", level=2)
    doc.add_paragraph("--- START COPY ---")
    if is_hook:
        h_d = doc.add_heading('Gothic Lantern Wall Sconce Hook (9.7" / 246mm) — Zero-Screw Concealed Wall Cleat', level=3)
        doc.add_paragraph(
            "INCLUDES ILLUSTRATED PDF MOUNTING GUIDE & BOM! Display your 13.1\" Standard or 19.0\" XL Lightkeeper Lantern "
            "as a permanent 24/7 glowing room sconce with ZERO visible wall screws and ZERO printing supports!"
        ).runs[0].bold = True
    else:
        sz_str = 'Grand 19.0-Inch (482.6 mm) XL' if is_xl else 'Full 13.1-Inch (333.0 mm)'
        wr_str = "8-Wrap / 60-LED (1.00m)" if is_xl else "5-Wrap / 30-LED (0.50m)"
        mg_str = "12 × Ø6×3 mm" if is_xl else "10 × Ø6×2 mm"
        doc.add_heading(f"Soulfire Lightkeeper Lantern ({sz_str}) — Articulated & Illuminated ESP32 Prop", level=3)
        p_lead = doc.add_paragraph()
        p_lead.add_run(
            "✅ INCLUDES ILLUSTRATED STEP-BY-STEP PDF BUILD GUIDE, COMPLETE NON-AFFILIATE BOM, WIRING DIAGRAM & "
            "10-SECOND COPY-PASTE ESP32 ARDUINO CODE PDF (IN THE DOCUMENTATION SECTION BELOW)!"
        ).bold = True
        doc.add_paragraph(
            f"Engineered from the ground up so you can paint all opaque forged-iron cage parts FIRST with zero masking tape, "
            f"then snap in the crystal-clear 1.64mm optical pear diffusers (4 pure concentric walls = zero infill shadow lines!), "
            f"{wr_str} helical WS2812B soulfire core, and 1-second magnetic rear cage door ({mg_str} magnets). "
            f"Fits standard 256×256×256mm Bambu Lab printers (P1S, P2S, X1C, A1, H2D) with zero AMS required!"
        )

        tbl_b = doc.add_table(rows=1, cols=3)
        tbl_b.style = "Table Grid"
        hb = tbl_b.rows[0].cells
        hb[0].text, hb[1].text, hb[2].text = "Included Feature / BOM Item", "Exact Spec", "Why Makers Love It"
        for c in hb:
            c.paragraphs[0].runs[0].bold = True
        spec_rows = [
            ("Step-by-Step PDF Build Guide + Code", "2 PDFs in Documentation", "Full wiring diagram, plate table, paint order & 21 Fire2012 modes"),
            ("180° Rotating Bail Handle + Finial", "Hardware-free press/snap pins", "Double-shear gothic rivet pins + vertical support-free wishbone finial"),
            ("1.64mm Pure-Wall Optical Diffusers", "4 Wall Loops • 0% Infill", "Zero internal sparse-infill lattice pattern; silky EmberCore bloom"),
            ("Controller & 5V LED Strip", f"Sparkle Motion Mini (#6160) + {wr_str}", "Wide rear USB-C + ESP32 slot; run cordless on 1S LiPo or 24/7 USB-C!"),
            ("1-Second Magnetic Rear Access", f"{mg_str} disc magnets", "Pop off back door anytime to tap mode button '0' or swap batteries"),
        ]
        for r0, r1, r2 in spec_rows:
            rc = tbl_b.add_row().cells
            rc[0].text, rc[1].text, rc[2].text = r0, r1, r2
            rc[0].paragraphs[0].runs[0].bold = True

    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph(
        "• Boost Me Title: Love Multi-Part LED Props With Real Engineering & Build Guides? Toss a Boost! 🔥\n"
        "• Boost Me Message: Every Boost fuels our next @CosplayDad3D + Mia painted EmberCore prop & free ESP32 firmware kit. Post a photo of your glowing lantern Make in the comments!"
    )

    doc.add_heading("5. Step 3 — Print Profile (.3MF) Settings", level=2)
    doc.add_paragraph(
        f"• Profile Name: {'3-Plate 256mm Bambu Setup (4-Wall Clear Glass)' if is_xl else ('Zero-Support Flat Sconce + Cleat' if is_hook else '2-Plate 256mm Bambu Setup (4-Wall Clear Glass)')}\n"
        "• Profile Cover: Use 05_RealLife_3_PEIPlate_4x3.jpg once photographed\n"
        "• Critical Slicer Check before saving .3mf: Verify Clear Diffuser plate has Wall Loops = 4, Sparse Infill = 0%, Supports = OFF!"
    )

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))


def write_ig_instructions_docx(docx_path: Path, *, is_xl: bool, is_hook: bool = False) -> None:
    doc = docx.Document()
    norm = doc.styles["Normal"]
    norm.font.name = "Calibri"
    norm.font.size = Pt(10.5)

    label = '19.0" XL Soulfire Lantern' if is_xl else ('Concealed-Cleat Lantern Wall Sconce' if is_hook else '13.1" Soulfire Lightkeeper Lantern')
    doc.add_heading(f"Instagram Organic + Paid Ad Guide — {label}", level=1)

    p_st = doc.add_paragraph()
    r_st = p_st.add_run(
        "STAGE 1 READY: Slides 02–06 (1440×1800 Native 4:5 Infographics + CTA) Are 100% Finished!\n"
    )
    r_st.bold = True
    r_st.font.color.rgb = RGBColor(0xB4, 0x53, 0x09)
    p_st.add_run(
        "• Hold Slide 01 (Hero Photo / 9:16 Reel) until your fresh V3 body print is painted by Mia and wired up!\n"
        "• Recommended 10-Second Reel Shot: Dim room -> flickering blue Fire2012 soulfire -> tap bottom finial so it swings -> "
        "pop off magnetic rear door in 1 hand & tap button '0' into magma/emerald flame!"
    )

    doc.add_heading("1. Ready-to-Paste Instagram Caption (Organic + Existing-Post Ad)", level=2)
    cap = (
        f"Paint the forged metal cage first—drop the glowing {('8-wrap 60-LED' if is_xl else '30-LED')} soulfire core & crystal-clear "
        f"diffusers in last! 🔥🏮\n\n"
        f"We engineered this {('massive 19-inch (482mm) XL' if is_xl else '13.1-inch')} articulated Lightkeeper Lantern so every single "
        f"piece fits standard 256×256×256mm Bambu printers with ZERO masking tape and ZERO visible screws:\n"
        f"• 180° rotating top handle + thumb-snap swinging wishbone finial\n"
        f"• 1.64mm 4-wall optical pear diffusers (zero infill shadow lines!)\n"
        f"• 1-second magnetic rear cage door for instant mode-button & 1S LiPo / USB-C access\n"
        f"• FULL Illustrated PDF Build Guide, Non-Affiliate BOM & 21-Mode Fire2012 ESP32 Code INCLUDED FREE!\n\n"
        f"💬 Comment 'LANTERN' and I'll DM you the direct MakerWorld link (or tap the link in bio @cosplaydad3d)!\n\n"
        f"#3dprinting #bambulab #cosplayprop #ledcosplay #makerworld #esp32 #ws2812b #propbuilding #fantasycosplay #cosplaydad3d"
    )
    doc.add_paragraph(cap)

    doc.add_heading("2. Meta Ads Manager Targeting (PC Browser Only — Never iOS Boost Button!)", level=2)
    doc.add_paragraph(
        "• Objective: Traffic -> Landing Page Views -> Use Existing Post -> Destination URL: Direct MakerWorld Model Page\n"
        "• Audience Layer 1 (Hobby): Cosplay, Role-playing games, Fantasy, Costume design, Prop making\n"
        "• Narrow Further (AND Must Also Match Layer 2 — CRITICAL!): 3D printing, Bambu Lab, STL (file format), Prusa Research\n"
        "• Note for Paid Ads: Keep ad copy & hero slide focused on 'Soulfire Lightkeeper LED Cosplay Lantern' (IP-safe generic fantasy wording)."
    )

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))


def stage_lantern_project(mw_dir: Path, is_xl: bool) -> None:
    proj = mw_dir / ("MW_60_Flinns_Lantern_XL_19in" if is_xl else "MW_60_Flinns_Lantern")
    pic_d = proj / "07_Real_Print_Photos"
    doc_d = proj / "08_Build_Guide"
    mwr_d = proj / "MakerWorld_Ready"
    igr_d = proj / "Instagram_Ready"
    mwr_d.mkdir(parents=True, exist_ok=True)
    igr_d.mkdir(parents=True, exist_ok=True)

    # 1. Stage `MakerWorld_Ready/` (`00_`, `06_–11_`, `12_DOC_`, `13_DOC_`)
    write_mw_upload_answers_docx(mwr_d / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", is_xl=is_xl, is_hook=False)

    stamp_included_badge_on_mw_slide(
        pic_d / "20_MW_Story_1_Exploded_Architecture_4x3.jpg",
        mwr_d / "06_Gallery_1_Exploded_Engineering_4x3.jpg",
    )
    shutil.copy2(pic_d / "21_MW_Story_2_XRay_EmberCore_Electronics_4x3.jpg", mwr_d / "07_Gallery_2_XRay_EmberCore_Electronics_4x3.jpg")
    shutil.copy2(pic_d / "22_MW_Story_3_Articulated_Handle_And_Finial_4x3.jpg", mwr_d / "08_Gallery_3_Articulated_Handle_And_Finial_4x3.jpg")
    shutil.copy2(pic_d / "23_MW_Story_4_Magnetic_Rear_Access_4x3.jpg", mwr_d / "09_Gallery_4_Magnetic_Rear_Access_4x3.jpg")
    pl_src = pic_d / ("24_MW_Story_5_MultiPlate_Bambu_PEI_Layout_4x3.jpg" if is_xl else "24_MW_Story_5_TwoPlate_Bambu_PEI_Layout_4x3.jpg")
    shutil.copy2(pl_src, mwr_d / "10_Gallery_5_Bambu_MultiPlate_Layout_4x3.jpg")
    shutil.copy2(pic_d / "25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg", mwr_d / "11_Gallery_6_Prop_Family_And_Wall_Sconce_4x3.jpg")

    guide_pdf = doc_d / ("Flinns_Lantern_XL_19in_Build_Guide.pdf" if is_xl else "Flinns_Lantern_Build_Guide.pdf")
    code_pdf = doc_d / ("Flinns_Lantern_XL_19in_Arduino_Code.pdf" if is_xl else "Flinns_Lantern_Arduino_Code.pdf")
    shutil.copy2(guide_pdf, mwr_d / "12_DOC_Complete_Build_Guide_And_BOM.pdf")
    shutil.copy2(code_pdf, mwr_d / "13_DOC_CopyPaste_ESP32_Arduino_Code.pdf")

    # 2. Stage Native `1440x1800` (4:5) `Instagram_Ready/` (`00_`, `02_–06_`)
    write_ig_instructions_docx(igr_d / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", is_xl=is_xl, is_hook=False)

    raw_exp = pic_d / ("10_Flinns_Lantern_XL_19in_Verify_Exploded_10Part_Kit.png" if is_xl else "10_Flinns_Lantern_Verify_Exploded_9Part_Kit.png")
    raw_xray = pic_d / ("08_Flinns_Lantern_XL_19in_Verify_CrossSection_8Wrap_BlueFlame.png" if is_xl else "08_Flinns_Lantern_Verify_CrossSection_BlueFlame.png")
    raw_hero = pic_d / ("09_Flinns_Lantern_XL_19in_Verify_Assembled_Hero.png" if is_xl else "09_Flinns_Lantern_Verify_Assembled_Hero.png")

    sl2 = build_exploded_ig_slide_4x5(raw_exp, is_xl=is_xl)
    sl2.save(igr_d / "02_IG_Exploded_Engineering_4x5_1440x1800.jpg", quality=95, subsampling=0)

    sl3 = build_xray_ig_slide_4x5(raw_xray, is_xl=is_xl)
    sl3.save(igr_d / "03_IG_XRay_EmberCore_And_DualPower_4x5_1440x1800.jpg", quality=95, subsampling=0)

    bento_cards = [
        (
            pic_d / ("14_Flinns_Lantern_XL_19in_Verify_Articulated_Handle_And_Swinging_Finial.png" if is_xl else "15_Flinns_Lantern_Verify_Articulated_Handle_And_Swinging_Finial.png"),
            "180° HANDLE & FINIAL",
            GOLD,
        ),
        (
            pic_d / ("11_Flinns_Lantern_XL_19in_Verify_RearMagneticAccess_8Wrap.png" if is_xl else "11_Flinns_Lantern_Verify_RearMagneticAccess_CloseUp.png"),
            "1-SEC MAGNETIC DOOR",
            EMERALD,
        ),
        (
            pic_d / ("12_Flinns_Lantern_XL_19in_Verify_360_ZeroGap_Diffusers.png" if is_xl else "12_Flinns_Lantern_Verify_360_ZeroGap_Diffusers.png"),
            "1.64mm PURE-WALL GLASS",
            CYAN,
        ),
        (
            raw_hero,
            '19.0" XL • FITS 256mm' if is_xl else '13.1" • 1-PIECE FRAME',
            GOLD,
        ),
    ]
    sl4 = build_bento_4card_ig_slide_4x5(
        bento_cards,
        badge="MOVING COSPLAY MECHANICS  •  ZERO VISIBLE SCREWS",
        title="ENGINEERED TO PRINT CLEAN",
        sub="CORBEL-BRACED CAGE  •  SNUG JOINTS  •  VERTICAL SHOW FACES",
    )
    sl4.save(igr_d / "04_IG_4Card_Mechanics_Bento_4x5_1440x1800.jpg", quality=95, subsampling=0)

    sl5 = build_included_docs_and_bom_slide_4x5(mw_dir, is_xl=is_xl)
    sl5.save(igr_d / "05_IG_Included_BuildGuide_BOM_And_Code_4x5_1440x1800.jpg", quality=95, subsampling=0)

    sl6 = build_cta_endcard_4x5(
        raw_exp,
        model_short_title=('19.0" XL Soulfire Lantern' if is_xl else '13.1" Soulfire Lantern'),
        status_badge="PDF GUIDE + CODE INCLUDED",
        keyword="LANTERN",
        highlights=["FITS 256mm PRINTERS", "21 FIRE2012 MODES"],
    )
    sl6.save(igr_d / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=95, subsampling=0)
    print(f"[OK] Staged MakerWorld_Ready/ & Instagram_Ready/ for {proj.name}")


def stage_wall_hook_project(mw_dir: Path) -> None:
    proj = mw_dir / "MW_60_Flins_Lantern_Wall_Hook"
    pic_d = proj / "07_Real_Print_Photos"
    doc_d = proj / "08_Build_Guide"
    mwr_d = proj / "MakerWorld_Ready"
    igr_d = proj / "Instagram_Ready"
    mwr_d.mkdir(parents=True, exist_ok=True)
    igr_d.mkdir(parents=True, exist_ok=True)

    write_mw_upload_answers_docx(mwr_d / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", is_xl=False, is_hook=True)
    stamp_included_badge_on_mw_slide(
        pic_d / "20_MW_Story_1_Concealed_Cleat_Exploded_And_Cutaway_4x3.jpg",
        mwr_d / "06_Gallery_1_Concealed_Cleat_Exploded_4x3.jpg",
        is_hook=True,
    )
    shutil.copy2(pic_d / "21_MW_Story_2_Prop_Family_And_Wall_Sconce_4x3.jpg", mwr_d / "07_Gallery_2_Prop_Ecosystem_And_Sconce_4x3.jpg")
    shutil.copy2(doc_d / "Flins_Lantern_Wall_Hook_Install_Guide.pdf", mwr_d / "08_DOC_Wall_Hook_Install_Guide_And_BOM.pdf")

    write_ig_instructions_docx(igr_d / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", is_xl=False, is_hook=True)
    hook_bento = [
        (pic_d / "10_Flins_Wall_Hook_Verify_SlideDown_CrossSection.png", "45° SLIDE-DOWN DOVETAIL", EMERALD),
        (pic_d / "09_Flins_Wall_Hook_Verify_FlatBack_And_BlindSocket.png", "LASER-FLAT BACK (0 SUPPORTS)", CYAN),
        (pic_d / "11_Flins_Wall_Hook_Verify_Wall_Cleat_CloseUp.png", "2× #8 HIDDEN WALL CLEAT", GOLD),
        (pic_d / "08_Flins_Wall_Hook_Verify_Lantern_Hanging_Fit.png", 'HOLDS 13.1" & 19.0" XL', EMERALD),
    ]
    sl2 = build_bento_4card_ig_slide_4x5(
        hook_bento,
        badge='9.7" GOTHIC WALL SCONCE  •  PDF GUIDE INCLUDED',
        title="CONCEALED SLIDE-DOWN CLEAT",
        sub="SCREW CLEAT TO WALL  •  DROP SCONCE OVER FOR ZERO VISIBLE SCREWS",
    )
    sl2.save(igr_d / "02_IG_Concealed_Cleat_Engineering_4x5_1440x1800.jpg", quality=95, subsampling=0)

    sl3 = build_cta_endcard_4x5(
        pic_d / "08_Flins_Wall_Hook_Verify_Lantern_Hanging_Fit.png",
        model_short_title='9.7" Gothic Lantern Wall Sconce',
        status_badge="ZERO SUPPORTS • HIDDEN SCREWS",
        keyword="SCONCE",
        highlights=["FITS 13\" & 19\" LANTERNS", "PDF INSTALL GUIDE"],
    )
    sl3.save(igr_d / "03_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=95, subsampling=0)
    print(f"[OK] Staged MakerWorld_Ready/ & Instagram_Ready/ for {proj.name}")


def main() -> None:
    mw_dir = find_drive_root() / "04_MakerWorld_Models"
    stage_lantern_project(mw_dir, is_xl=True)
    stage_lantern_project(mw_dir, is_xl=False)
    stage_wall_hook_project(mw_dir)


if __name__ == "__main__":
    main()
