#!/usr/bin/env python3
r"""
Complete Instagram-to-MakerWorld Ad & Organic Carousel Builder (`Instagram_Ready/`)
===================================================================================
Builds ONE flat `Instagram_Ready/` folder (all `1440x1800` 4:5 slides + `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`)
for every `MakerWorld_Ready` project on Google Drive:
  1. `07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/Instagram_Ready/`
  2. `07_Universal_Tabletop_Base_And_Tray_Suite/02_Parametric_Movement_Trays/Instagram_Ready/`
  3. `07_Universal_Tabletop_Base_And_Tray_Suite/03_Base_Size_Converters/Instagram_Ready/`
  4. `07_Universal_Tabletop_Base_And_Tray_Suite/04_Display_Plinths_And_Flight_Stands/Instagram_Ready/`
  5. `07_Universal_Tabletop_Base_And_Tray_Suite/00_Full_4Part_Suite_Ad_Campaign_Instagram_Ready/`
  6. `04_MakerWorld_Models/Hype_Chain_Bail/Instagram_Ready/`
"""

from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import polish_makerworld_bases_images as mod_bases
import build_movement_trays_makerworld_ready as mod_trays
import build_converters_makerworld_ready as mod_conv
import build_plinths_flightstands_makerworld_ready as mod_plinths
import build_hype_chain_makerworld_ready as mod_hc

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"
CONV_DIR = SUITE_DIR / "03_Base_Size_Converters"
PLINTH_DIR = SUITE_DIR / "04_Display_Plinths_And_Flight_Stands"
BUNDLE_IG_DIR = SUITE_DIR / "00_Full_4Part_Suite_Ad_Campaign_Instagram_Ready"
HC_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "Hype_Chain_Bail"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"
IG_W, IG_H = 1440, 1800

EMERALD = (20, 202, 118, 255)
GOLD = (232, 179, 86, 255)
DARK_GLASS = (12, 16, 23, 242)

MW_PROFILE_URL = "https://makerworld.com/en/@CosplayDad3D"
MW_URL_BASES = "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm"
MW_URL_CONV = "https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings"


def load_din(size: int, weight: int = 700, width: int = 85) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def crop_4x5(
    im: Image.Image,
    focus_xy: tuple[float, float] = (0.50, 0.52),
    zoom: float = 1.0,
    top_pad_rgb: tuple[int, int, int] | None = None,
    top_pad_frac: float = 0.18,
    bot_pad_rgb: tuple[int, int, int] | None = None,
    bot_pad_frac: float = 0.0,
) -> Image.Image:
    work = im
    if top_pad_rgb is not None and top_pad_frac > 0:
        ph = int(round(work.height * top_pad_frac))
        ext = Image.new("RGB", (work.width, work.height + ph), top_pad_rgb)
        ext.paste(work, (0, ph))
        focus_xy = (focus_xy[0], (focus_xy[1] * work.height + ph) / ext.height)
        work = ext
    if bot_pad_rgb is not None and bot_pad_frac > 0:
        bh = int(round(work.height * bot_pad_frac))
        ext = Image.new("RGB", (work.width, work.height + bh), bot_pad_rgb)
        ext.paste(work, (0, 0))
        focus_xy = (focus_xy[0], (focus_xy[1] * work.height) / ext.height)
        work = ext

    w, h = work.size
    target_ratio = IG_W / IG_H  # 0.80
    src_ratio = w / h
    if src_ratio > target_ratio:
        crop_h = h / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w / zoom
        crop_h = crop_w / target_ratio

    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - crop_w / 2, 0, w - crop_w)))
    y0 = int(round(np.clip(cy - crop_h / 2, 0, h - crop_h)))
    return work.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h)))).resize(
        (IG_W, IG_H), Image.Resampling.LANCZOS
    )


def apply_scrim_4x5(
    im: Image.Image,
    top_frac: float = 0.34,
    top_opacity: float = 0.92,
    bot_frac: float = 0.16,
    bot_opacity: float = 0.82,
) -> Image.Image:
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32).copy()
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    dark = np.array([[[12.0, 15.0, 21.0]]], dtype=np.float32)

    if top_frac > 0:
        t = np.clip((top_frac - yy) / (top_frac * 0.58), 0.0, 1.0)
        t = (t * t * (3.0 - 2.0 * t)) * top_opacity
        arr = arr * (1.0 - t[..., None]) + dark * t[..., None]

    if bot_frac > 0:
        tb = np.clip((yy - (1.0 - bot_frac)) / (bot_frac * 0.65), 0.0, 1.0)
        tb = (tb * tb * (3.0 - 2.0 * tb)) * bot_opacity
        arr = arr * (1.0 - tb[..., None]) + dark * tb[..., None]

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_ig_slide_header(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    subtitle_text: str,
    bottom_pills: list[str] | None = None,
    swipe_cue: bool = False,
    y_top_frac: float = 0.046,
) -> Image.Image:
    canvas = im.convert("RGBA")
    w, h = canvas.size

    badge_sz = 33
    title_sz = 112
    sub_sz = 48

    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while True:
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= w * 0.90 or title_sz <= 58:
            break
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)

    while True:
        sb = f_sub.getbbox(subtitle_text)
        if (sb[2] - sb[0]) <= w * 0.90 or sub_sz <= 32:
            break
        sub_sz -= 2
        f_sub = load_din(sub_sz, 700, 84)

    y_top = int(h * y_top_frac)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 24, 11
    pill_w, pill_h = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pill_w) // 2
    py0 = y_top

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, py0 + 5, px0 + pill_w, py0 + pill_h + 5], radius=pill_h // 2, fill=(0, 0, 0, 160))

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = py0 + pill_h + int(h * 0.017) - tb[1]
    sd.text((tx, ty + 7), title_text, font=f_title, fill=(0, 0, 0, 195))

    sb = f_sub.getbbox(subtitle_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * 0.014) - sb[1]
    sd.text((sx, sy + 5), subtitle_text, font=f_sub, fill=(0, 0, 0, 180))

    sh = sh.filter(ImageFilter.GaussianBlur(radius=8))
    canvas = Image.alpha_composite(canvas, sh)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=pill_h // 2, fill=EMERALD)
    od.text((px0 + pad_x - bb[0], py0 + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), subtitle_text, font=f_sub, fill=GOLD)

    if bottom_pills or swipe_cue:
        pills = list(bottom_pills or [])
        p_sz = 27
        f_p = load_din(p_sz, 700, 86)
        gap = 14
        px_p, py_p = 20, 10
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
        by0 = int(h * 0.952) - boxes[0][3]
        for txt, b, box_w, box_h, is_sw in boxes:
            if is_sw:
                od.rounded_rectangle([cur_x, by0, cur_x + box_w, by0 + box_h], radius=box_h // 2, fill=EMERALD)
                od.text((cur_x + px_p - b[0], by0 + py_p - b[1]), txt, font=f_p, fill=(7, 24, 15, 255))
            else:
                od.rounded_rectangle(
                    [cur_x, by0, cur_x + box_w, by0 + box_h],
                    radius=box_h // 2,
                    fill=DARK_GLASS,
                    outline=(232, 179, 86, 210),
                    width=3,
                )
                od.text((cur_x + px_p - b[0], by0 + py_p - b[1]), txt, font=f_p, fill=(246, 249, 255, 255))
            cur_x += box_w + gap

    canvas = Image.alpha_composite(canvas, ov)
    return canvas.convert("RGB")


def build_callouts_4x5(
    src_im: Image.Image,
    focus_xy: tuple[float, float],
    zoom: float,
    header_title: str,
    header_sub: str,
    callouts: list[tuple[tuple[float, float], tuple[float, float], str, tuple[int, int, int, int]]],
) -> Image.Image:
    w_src, h_src = src_im.size
    target_ratio = IG_W / IG_H
    src_ratio = w_src / h_src
    if src_ratio > target_ratio:
        crop_h = h_src / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w_src / zoom
        crop_h = crop_w / target_ratio

    x0 = int(round(np.clip(focus_xy[0] * w_src - crop_w / 2, 0, w_src - crop_w)))
    y0 = int(round(np.clip(focus_xy[1] * h_src - crop_h / 2, 0, h_src - crop_h)))
    cropped = src_im.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h)))).resize(
        (IG_W, IG_H), Image.Resampling.LANCZOS
    )
    cropped = apply_scrim_4x5(cropped, top_frac=0.22, top_opacity=0.93, bot_frac=0.18, bot_opacity=0.80)

    def map_pt(u_orig: float, v_orig: float) -> tuple[int, int]:
        tx = int(round((u_orig * w_src - x0) / crop_w * IG_W))
        ty = int(round((v_orig * h_src - y0) / crop_h * IG_H))
        return tx, ty

    canvas = cropped.convert("RGBA")
    line_layer = Image.new("RGBA", (IG_W, IG_H), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (IG_W, IG_H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_h = load_din(74, 700, 84)
    f_s = load_din(35, 700, 85)
    hb = f_h.getbbox(header_title)
    sb = f_s.getbbox(header_sub)
    pd.text(((IG_W - (hb[2] - hb[0])) // 2 - hb[0], int(IG_H * 0.040) - hb[1]), header_title, font=f_h, fill=(250, 252, 255, 255))
    pd.text(((IG_W - (sb[2] - sb[0])) // 2 - sb[0], int(IG_H * 0.095) - sb[1]), header_sub, font=f_s, fill=EMERALD)

    f_lbl = load_din(27, 700, 85)
    for (u_t, v_t), (ax_f, ay_f), txt, col in callouts:
        tx, ty = map_pt(u_t, v_t)
        ax, ay = int(ax_f * IG_W), int(ay_f * IG_H)
        b = f_lbl.getbbox(txt)
        bw, bh = (b[2] - b[0]) + 30, (b[3] - b[1]) + 18
        bx0 = int(np.clip(ax - bw // 2, 20, IG_W - bw - 20))
        by0 = int(np.clip(ay - bh // 2, 20, IG_H - bh - 20))
        bcx, bcy = bx0 + bw // 2, by0 + bh // 2

        elbow_y = bcy + int((ty - bcy) * 0.52)
        pts = [(bcx, bcy), (bcx, elbow_y), (tx, ty)]
        ld.line(pts, fill=(8, 10, 14, 225), width=8, joint="curve")
        ld.line(pts, fill=col, width=4, joint="curve")
        ld.ellipse([tx - 10, ty - 10, tx + 10, ty + 10], fill=(10, 13, 18, 240), outline=col, width=4)
        ld.ellipse([tx - 3, ty - 3, tx + 3, ty + 3], fill=(255, 255, 255, 255))

        pd.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=11, fill=(13, 17, 23, 246), outline=col, width=3)
        pd.text((bx0 + 15 - b[0], by0 + 9 - b[1]), txt, font=f_lbl, fill=(248, 250, 255, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def build_4card_bento_4x5(
    badge_text: str,
    title_text: str,
    subtitle_text: str,
    cards: list[tuple[Image.Image, str, tuple[int, int, int, int]]],
    bottom_pills: list[str],
    card_focus: list[tuple[float, float, float]] | None = None,
) -> Image.Image:
    """Native 1440x1800 dark-slate 2x2 Bento Grid for 4 CAD/real modes — zero side-cropping!"""
    bg = Image.new("RGB", (IG_W, IG_H), (12, 16, 23))
    base = draw_ig_slide_header(
        bg,
        badge_text=badge_text,
        title_text=title_text,
        subtitle_text=subtitle_text,
        bottom_pills=bottom_pills,
        swipe_cue=False,
        y_top_frac=0.038,
    ).convert("RGBA")

    cw, ch = 646, 595
    x_cols = [54, IG_W - 54 - cw]
    y_rows = [395, 1025]

    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=24, fill=255)
    f_lbl = load_din(26, 700, 85)

    for idx, (im_src, lbl, col) in enumerate(cards[:4]):
        r, c = divmod(idx, 2)
        cx, cy = x_cols[c], y_rows[r]
        fx, fy, zm = card_focus[idx] if card_focus else (0.50, 0.50, 1.04)

        w, h = im_src.size
        tr = cw / ch
        sr = w / h
        if sr > tr:
            ch_s = h / zm
            cw_s = ch_s * tr
        else:
            cw_s = w / zm
            ch_s = cw_s / tr
        x0 = int(round(np.clip(fx * w - cw_s / 2, 0, w - cw_s)))
        y0 = int(round(np.clip(fy * h - ch_s / 2, 0, h - ch_s)))
        tile = im_src.crop((x0, y0, int(round(x0 + cw_s)), int(round(y0 + ch_s)))).resize(
            (cw, ch), Image.Resampling.LANCZOS
        )

        base.paste(tile.convert("RGBA"), (cx, cy), mask)
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([cx, cy, cx + cw - 1, cy + ch - 1], radius=24, outline=col, width=3)

        bb = f_lbl.getbbox(lbl)
        pw, ph = (bb[2] - bb[0]) + 32, (bb[3] - bb[1]) + 16
        px = cx + (cw - pw) // 2
        py = cy + ch - ph - 16
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=(11, 15, 22, 242), outline=col, width=2)
        d.text((px + 16 - bb[0], py + 8 - bb[1]), lbl, font=f_lbl, fill=(248, 250, 255, 255))

    return base.convert("RGB")


def build_makerworld_cta_endcard_4x5(
    hero_im: Image.Image,
    model_short_title: str,
    mw_status_badge: str,
    comment_keyword: str,
    bullet_highlights: list[str],
    hero_focus: tuple[float, float] = (0.50, 0.52),
) -> Image.Image:
    """
    High-converting 1440x1800 MakerWorld Download CTA End-Card for Slide #6!
    Explicitly bridges BOTH Organic (Link in Bio / Comment Keyword DM) AND Paid Ad ('Learn More' button),
    plus reminds mobile users to tap 'Collect / Bookmark' on MakerWorld for PC Bambu Studio!
    """
    # Subtle dark blurred ambient background from hero_im
    amb = crop_4x5(hero_im, focus_xy=hero_focus, zoom=1.05).filter(ImageFilter.GaussianBlur(radius=36))
    amb_arr = np.asarray(amb, dtype=np.float32) * 0.20 + np.array([[[10.0, 14.0, 20.0]]], dtype=np.float32) * 0.80
    canvas = Image.fromarray(np.clip(amb_arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # Top Emerald Pill
    f_top = load_din(34, 700, 85)
    t_txt = "100% FREE DOWNLOAD ON MAKERWORLD"
    tb = f_top.getbbox(t_txt)
    pw, ph = (tb[2] - tb[0]) + 52, (tb[3] - tb[1]) + 22
    px = (IG_W - pw) // 2
    py = 68
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=EMERALD)
    d.text((px + 26 - tb[0], py + 11 - tb[1]), t_txt, font=f_top, fill=(7, 24, 15, 255))

    # Creator Handle Headline
    f_h = load_din(104, 700, 84)
    h_txt = "@CosplayDad3D"
    hb = f_h.getbbox(h_txt)
    d.text(((IG_W - (hb[2] - hb[0])) // 2 - hb[0], 155 - hb[1]), h_txt, font=f_h, fill=(250, 252, 255, 255))

    f_sub = load_din(44, 700, 85)
    s_txt = "MakerWorld.com/@CosplayDad3D"
    sb = f_sub.getbbox(s_txt)
    d.text(((IG_W - (sb[2] - sb[0])) // 2 - sb[0], 278 - sb[1]), s_txt, font=f_sub, fill=GOLD)

    # Preview Hero Card (centered rounded box)
    cw, ch = 1240, 560
    cx, cy = (IG_W - cw) // 2, 358
    w0, h0 = hero_im.size
    tr = cw / ch
    sr = w0 / h0
    if sr > tr:
        ch_s = h0
        cw_s = ch_s * tr
    else:
        cw_s = w0
        ch_s = cw_s / tr
    hx0 = int(round(np.clip(hero_focus[0] * w0 - cw_s / 2, 0, w0 - cw_s)))
    hy0 = int(round(np.clip(hero_focus[1] * h0 - ch_s / 2, 0, h0 - ch_s)))
    thumb = hero_im.crop((hx0, hy0, int(round(hx0 + cw_s)), int(round(hy0 + ch_s)))).resize(
        (cw, ch), Image.Resampling.LANCZOS
    )
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=28, fill=255)
    canvas.paste(thumb.convert("RGBA"), (cx, cy), mask)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([cx, cy, cx + cw - 1, cy + ch - 1], radius=28, outline=EMERALD, width=4)

    # Model Title + ID strip over bottom of preview card
    d.rounded_rectangle([cx + 24, cy + ch - 96, cx + cw - 24, cy + ch - 20], radius=18, fill=(10, 14, 20, 238), outline=GOLD, width=2)
    f_mt = load_din(35, 700, 85)
    full_m = f"{model_short_title}   •   {mw_status_badge}"
    while (f_mt.getbbox(full_m)[2] - f_mt.getbbox(full_m)[0]) > (cw - 88) and f_mt.size > 24:
        f_mt = load_din(f_mt.size - 2, 700, 85)
    mb = f_mt.getbbox(full_m)
    d.text((cx + (cw - (mb[2] - mb[0])) // 2 - mb[0], cy + ch - 58 - (mb[3] - mb[1]) // 2 - mb[1]), full_m, font=f_mt, fill=(248, 250, 255, 255))

    # 3-Step Conversion Box
    bx0, by0, bx1, by1 = 100, 956, IG_W - 100, 1545
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=28, fill=(13, 19, 27, 245), outline=(45, 62, 82, 255), width=3)

    f_st_hdr = load_din(38, 700, 85)
    sh_txt = "HOW TO CUSTOMIZE & PRINT FREE:"
    shb = f_st_hdr.getbbox(sh_txt)
    d.text(((IG_W - (shb[2] - shb[0])) // 2 - shb[0], by0 + 28 - shb[1]), sh_txt, font=f_st_hdr, fill=EMERALD)

    steps = [
        ("1", f"Tap 'Learn More' / Bio Link (or comment '{comment_keyword}' for instant DM link)"),
        ("2", "Click the green 'Customize' button right on the MakerWorld page"),
        ("3", "Dial in your sizes & download ready-to-slice Multi-Plate .3MF!"),
    ]
    f_num = load_din(36, 700, 85)
    f_step = load_din(33, 700, 85)
    sy_cur = by0 + 104
    for n_str, s_line in steps:
        d.ellipse([bx0 + 36, sy_cur, bx0 + 92, sy_cur + 56], fill=EMERALD)
        nb = f_num.getbbox(n_str)
        d.text((bx0 + 64 - (nb[2] - nb[0]) // 2 - nb[0], sy_cur + 28 - (nb[3] - nb[1]) // 2 - nb[1]), n_str, font=f_num, fill=(7, 24, 15, 255))
        sb_i = f_step.getbbox(s_line)
        d.text((bx0 + 114 - sb_i[0], sy_cur + 28 - (sb_i[3] - sb_i[1]) // 2 - sb_i[1]), s_line, font=f_step, fill=(245, 248, 255, 255))
        sy_cur += 92

    # Mobile pro-tip bar inside box
    d.rounded_rectangle([bx0 + 32, by1 - 168, bx1 - 32, by1 - 28], radius=18, fill=(20, 29, 40, 255), outline=GOLD, width=2)
    f_tip1 = load_din(30, 700, 85)
    f_tip2 = load_din(28, 700, 85)
    t1 = "SCROLLING ON YOUR PHONE? TAP 'COLLECT / SAVE' ON MAKERWORLD"
    t2 = "SO IT'S WAITING IN BAMBU STUDIO WHEN YOU SIT AT YOUR PC!  •  " + "  •  ".join(bullet_highlights[:2])
    while (f_tip2.getbbox(t2)[2] - f_tip2.getbbox(t2)[0]) > (bx1 - bx0 - 96) and f_tip2.size > 21:
        f_tip2 = load_din(f_tip2.size - 2, 700, 85)
    tb1 = f_tip1.getbbox(t1)
    tb2 = f_tip2.getbbox(t2)
    d.text(((IG_W - (tb1[2] - tb1[0])) // 2 - tb1[0], by1 - 144 - tb1[1]), t1, font=f_tip1, fill=GOLD)
    d.text(((IG_W - (tb2[2] - tb2[0])) // 2 - tb2[0], by1 - 86 - tb2[1]), t2, font=f_tip2, fill=(230, 238, 248, 255))

    # Big Bottom Emerald CTA Button Bar
    cta_y0, cta_y1 = 1592, 1712
    d.rounded_rectangle([100, cta_y0, IG_W - 100, cta_y1], radius=60, fill=EMERALD)
    f_cta = load_din(40, 700, 85)
    cta_txt = f"COMMENT '{comment_keyword}' FOR DIRECT LINK  •  OR TAP BIO LINK"
    while (f_cta.getbbox(cta_txt)[2] - f_cta.getbbox(cta_txt)[0]) > (IG_W - 260) and f_cta.size > 28:
        f_cta = load_din(f_cta.size - 2, 700, 85)
    cb = f_cta.getbbox(cta_txt)
    d.text(((IG_W - (cb[2] - cb[0])) // 2 - cb[0], (cta_y0 + cta_y1) // 2 - (cb[3] - cb[1]) // 2 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    return canvas.convert("RGB")


def write_per_model_ig_docx(
    docx_path: Path,
    campaign_title: str,
    mw_direct_url: str,
    mw_is_live: bool,
    comment_keyword: str,
    slide_filenames: list[str],
    organic_caption: str,
    paid_ad_primary_texts: list[tuple[str, str]],
    paid_ad_headlines: list[str],
    audience_blueprint: list[tuple[str, str]],
    specific_flags: list[tuple[str, str]],
) -> None:
    doc = docx.Document()
    norm = doc.styles["Normal"]
    norm.font.name = "Calibri"
    norm.font.size = Pt(11)

    h1 = doc.add_heading(f"Instagram Organic + Paid Ad Playbook — {campaign_title}", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p0 = doc.add_paragraph()
    p0.add_run(
        "All 1440x1800 (4:5) slides in this Instagram_Ready/ folder are formatted for maximum vertical feed screen "
        "space on Instagram Organic Carousels AND Meta Ads Manager Paid Carousels. DO NOT spend ad dollars yet until "
        "reviewing the Pre-Flight Flags in Section 5!"
    ).bold = True

    # Section 1: MakerWorld Destination URL & Link Mechanics
    doc.add_heading("1. MakerWorld Destination URL & How Links Work on Instagram", level=2)
    status_line = (
        f"LIVE & VERIFIED ON MAKERWORLD: {mw_direct_url}"
        if mw_is_live
        else f"PUBLISH ON MAKERWORLD FIRST, THEN REPLACE PLACEHOLDER WITH LIVE MODEL URL (Fallback Profile: {mw_direct_url})"
    )
    s1 = [
        ("Destination MakerWorld Link: ", status_line),
        (
            "CRITICAL RULE — Never Link Raw .SCAD Files Directly: ",
            "85%+ of Instagram users browse on mobile phones. Always send traffic to your MakerWorld Model Page URL "
            "(above) — NEVER a raw .scad file download — so mobile Bambu Handy users can tap 'Collect/Save' or 'Customize' "
            "and every generated .3MF counts toward your MakerWorld Downloads, Exclusive Points & Boosts!",
        ),
        (
            "For Organic Posts (Links in Captions Are NOT Clickable!): ",
            f"1) Put your MakerWorld link in your Instagram Bio (Instagram lets you add up to 5 native Bio Links — add this model + {MW_PROFILE_URL}).  "
            f"2) Post Slide 01 to your Instagram Story with a native clickable 'Link' Sticker pointing to {mw_direct_url} and save it to a Story Highlight!  "
            f"3) Optional Pro Upgrade: Connect free ManyChat Comment-to-DM so anyone who comments '{comment_keyword}' automatically gets a clickable DM link in 2 seconds!",
        ),
        (
            "For Paid Ads (When Ready — Use Meta Ads Manager on PC, NEVER the iOS 'Boost' Button!): ",
            f"Publish the organic carousel first, then in Meta Ads Manager (adsmanager.facebook.com) choose 'Use Existing Post' "
            f"and attach CTA Button = 'Learn More' -> Website URL = {mw_direct_url}?utm_source=instagram&utm_medium=paid_carousel&utm_campaign={comment_keyword.lower()}. "
            "Never tap 'Boost' inside the iPhone app — Apple adds an extra 30% App Store fee!",
        ),
    ]
    for k, v in s1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # Section 2: Exact Slide Order
    doc.add_heading("2. Carousel Upload Order (Select All Slides in This Folder)", level=2)
    for idx, fn in enumerate(slide_filenames, 1):
        p = doc.add_paragraph(style="List Number")
        p.add_run(fn).bold = True
        if idx == 1:
            p.add_run("  — Scroll-stopping Hero Hook w/ 'SWIPE >>' cue")
        elif idx == len(slide_filenames):
            p.add_run(f"  — MakerWorld Conversion End-Card ('Comment {comment_keyword}' + Bio Link + Mobile Save Tip)")

    # Section 3: Ready-to-Paste Organic Caption
    doc.add_heading("3. Ready-to-Paste Organic Instagram Caption", level=2)
    doc.add_paragraph("--- START ORGANIC CAPTION ---")
    for para in organic_caption.strip().split("\n\n"):
        doc.add_paragraph(para)
    doc.add_paragraph("--- END ORGANIC CAPTION ---")

    # Section 4: Paid Ad Copy & Audience Targeting Blueprint
    doc.add_heading("4. Meta Ads Manager Copy & Audience Targeting Blueprint (For Future Launch)", level=2)
    for angle_name, body_txt in paid_ad_primary_texts:
        p = doc.add_paragraph()
        p.add_run(f"Paid Primary Text ({angle_name}):").bold = True
        doc.add_paragraph(body_txt)

    ph = doc.add_paragraph()
    ph.add_run("Paid Ad Headline Options (<= 40 chars next to 'Learn More' button): ").bold = True
    ph.add_run("  |  ".join(paid_ad_headlines))

    doc.add_heading("Target Audience Settings (Meta Ads Manager on PC)", level=3)
    for k, v in audience_blueprint:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # Section 5: Honest Flags / What's Lacking for This Specific Post
    doc.add_heading("5. Flagged Items & High-ROI Upgrades Before Spending Ad Money", level=2)
    for k, v in specific_flags:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(docx_path)


def build_pack_01_bases() -> list[Path]:
    out_dir = BASES_DIR / "Instagram_Ready"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 01] Building 01_Universal_Miniature_Bases/Instagram_Ready/...")
    r_4647 = mod_bases.retouch_dark_stage_photo(BASES_DIR / "IMG_4647.jpg", horizon_frac=0.33, top_rgb=(15, 19, 24), teal_glow=0.06, highlight_pull=0.03)
    r_4664 = mod_bases.retouch_dark_stage_photo(BASES_DIR / "IMG_4664.jpg", horizon_frac=0.06, top_rgb=(15, 19, 24), teal_glow=0.08, highlight_pull=0.06)
    r_4548 = mod_bases.retouch_pei_plate_photo(BASES_DIR / "IMG_4548.jpg")

    # 01 Hero
    s1_bg = apply_scrim_4x5(crop_4x5(r_4647, focus_xy=(0.485, 0.505), zoom=1.26), top_frac=0.35, bot_frac=0.14)
    s1 = draw_ig_slide_header(
        s1_bg,
        badge_text="FREE ON MAKERWORLD  •  CUSTOMIZABLE .SCAD",
        title_text="STOP BUYING MINI BASES",
        subtitle_text="15–170mm  •  PENNY WEIGHT & MAGNET SLOTS",
        bottom_pills=["ROUND • OVAL • SQUARE • HEX", "0 SUPPORTS"],
        swipe_cue=True,
    )
    p1 = out_dir / "01_IG_Hero_Hook_4x5_1440x1800.jpg"
    s1.save(p1, "JPEG", quality=95, subsampling=0)

    # 02 Macro Penny + Magnet + PEI Grain
    s2_bg = apply_scrim_4x5(crop_4x5(r_4664, focus_xy=(0.49, 0.46), zoom=1.02, top_pad_rgb=(14, 18, 24), top_pad_frac=0.18), top_frac=0.34, bot_frac=0.14)
    s2 = draw_ig_slide_header(
        s2_bg,
        badge_text="WEIGHTED & MAGNET-READY OUT OF THE SLICER",
        title_text="PENNY + DUAL MAGNETS",
        subtitle_text="ANTI-TIP COIN POCKETS  •  3x1 UP TO 10x3mm MAGNETS",
        bottom_pills=["US PENNY / NICKEL / M8–M12 WASHER", "TEXTURED PEI TOP"],
    )
    p2 = out_dir / "02_IG_Penny_And_Magnet_Macro_4x5_1440x1800.jpg"
    s2.save(p2, "JPEG", quality=95, subsampling=0)

    # 03 Native 4:5 Feature Anatomy Callouts
    s3 = build_callouts_4x5(
        r_4647,
        focus_xy=(0.485, 0.510),
        zoom=1.22,
        header_title="BUILT-IN WARGAMING OPTIONS",
        header_sub="TOGGLE ANY FEATURE IN MAKERWORLD CUSTOMIZER",
        callouts=[
            ((0.295, 0.445), (0.26, 0.215), "LIPPED DISH + 90° FIRING ARCS", EMERALD),
            ((0.422, 0.515), (0.73, 0.275), "PENNY WEIGHT + MAGNET POCKETS", GOLD),
            ((0.215, 0.560), (0.27, 0.825), "SLOTTED BASES (STRAIGHT / DUAL)", GOLD),
            ((0.555, 0.598), (0.75, 0.825), "TRUE HEX & SHARP SQUARES", EMERALD),
            ((0.365, 0.630), (0.50, 0.920), "TEXTURED PEI TOP  •  ZERO SUPPORTS", EMERALD),
        ],
    )
    p3 = out_dir / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg"
    s3.save(p3, "JPEG", quality=95, subsampling=0)

    # 04 Build Plate Proof
    s4_bg = apply_scrim_4x5(crop_4x5(r_4548, focus_xy=(0.50, 0.40), zoom=1.04, top_pad_rgb=(17, 17, 18), top_pad_frac=0.16), top_frac=0.35, bot_frac=0.15)
    s4 = draw_ig_slide_header(
        s4_bg,
        badge_text="PRINTS UPSIDE-DOWN ON PEI  •  ZERO SUPPORTS",
        title_text="AUTO SQUAD MULTI-PLATE",
        subtitle_text="PACKS WHOLE ARMIES FOR A1 MINI, P1S/X1C & H2D",
        bottom_pills=["NATURAL MATTE STONE TOP GRAIN", "ZERO BRIDGING"],
    )
    p4 = out_dir / "04_IG_BuildPlate_ZeroSupports_4x5_1440x1800.jpg"
    s4.save(p4, "JPEG", quality=95, subsampling=0)

    # 05 4-Card Bento CAD Showcase
    c_imgs = [
        (Image.open(BASES_DIR / "images" / "01_round_32mm_beveled_batch.png").convert("RGB"), "SQUAD BATCHES (15–170mm)", EMERALD),
        (Image.open(BASES_DIR / "images" / "02_round_40mm_lipped_arcs.png").convert("RGB"), "LIPPED DISH + 90° ARCS", GOLD),
        (Image.open(BASES_DIR / "images" / "03_underside_magnet_penny.png").convert("RGB"), "DUAL MAGNETS + PENNY SLOT", GOLD),
        (Image.open(BASES_DIR / "images" / "04_oval_90x52_dual_slot.png").convert("RGB"), "CAVALRY OVALS & SLOTS", EMERALD),
    ]
    s5 = build_4card_bento_4x5(
        badge_text="ONE GENERATOR  •  EVERY TABLETOP SYSTEM",
        title_text="5 SHAPES & ALL PRESETS",
        subtitle_text="ROUND  •  OVAL  •  SQUARE  •  RECT  •  TRUE HEX",
        cards=c_imgs,
        bottom_pills=["CLICK GREEN 'CUSTOMIZE' BUTTON ON MAKERWORLD"],
    )
    p5 = out_dir / "05_IG_Five_Shapes_CAD_Bento_4x5_1440x1800.jpg"
    s5.save(p5, "JPEG", quality=95, subsampling=0)

    # 06 CTA End-Card
    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=r_4647,
        model_short_title="Universal Mini Bases (15–170mm)",
        mw_status_badge="LIVE: Model #3713706",
        comment_keyword="BASES",
        bullet_highlights=["ZERO SUPPORTS", "PART 1 OF 4 TABLETOP SUITE"],
        hero_focus=(0.485, 0.54),
    )
    p6 = out_dir / "06_IG_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="01 Universal Miniature Bases Generator (15–170mm)",
        mw_direct_url=MW_URL_BASES,
        mw_is_live=True,
        comment_keyword="BASES",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "Stop paying $15 a pack for plain plastic miniature bases! 🎲🔥\n\n"
            "I built a 100% FREE parametric Miniature Base Generator on MakerWorld (@CosplayDad3D) so you can "
            "dial in ANY Round, Oval, Cavalry Rectangle, Square, or True Hex base from 15mm to 170mm right in your browser:\n"
            "• Prints upside-down on Textured PEI for a natural matte stone top finish & ZERO supports\n"
            "• Toggle underside Neodymium Magnet pockets + US Penny / Nickel / Washer weight recesses\n"
            "• Classic beveled rims, lipped skirmish dishes, 90° firing arcs & slotta tab slots\n"
            "• Auto-packs full squads across multi-plate .3MF files for A1 Mini, P1S/X1C/P2S & H2D!\n\n"
            "👇 Comment BASES and I'll DM you the direct MakerWorld Customizer link — or tap the link in my bio (@CosplayDad3D)!\n\n"
            "#wargaming #miniaturepainting #tabletopgaming #3dprintedtabletop #bambulab #makerworld #ttrpg #grimdark #skirmishgames #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "Pain-Point Hook — Best for Cold Wargamers",
                "Tired of running out of 32mm rounds or 90x52mm cavalry ovals mid-build? 🎲\n\n"
                "Click 'Learn More' to open my FREE Parametric Miniature Base Customizer on MakerWorld. Pick Round, Oval, "
                "Square, Rect, or Hex (15–170mm), toggle magnet & penny weight pockets, and download a support-free "
                "multi-plate .3MF sized to your exact printer!\n\n"
                "📱 On your phone? Tap 'Collect / Save' on MakerWorld so it's waiting in Bambu Studio on your PC.",
            ),
            (
                "Feature-Stack Hook — Best for 3D Printer Owners",
                "One free OpenSCAD generator on MakerWorld for every tabletop base size (15–170mm) — zero supports, "
                "Textured PEI top finish, magnet & coin-weight pockets, lipped firing arcs, and auto squad plating! "
                "Tap 'Learn More' to customize yours free on @CosplayDad3D.",
            ),
        ],
        paid_ad_headlines=[
            "Free Parametric Mini Base Maker",
            "Print Any 15-170mm Base Free",
            "Free Wargame Base Customizer",
        ],
        audience_blueprint=[
            ("Campaign Objective: ", "Traffic -> Landing Page Views / Link Clicks (Meta Ads Manager on PC, $5/day test budget)."),
            ("Location & Age: ", "United States, UK, Canada, Australia, Germany • Ages 22–54."),
            ("Interest Layer 1 (Tabletop Hobbyists): ", "Miniature wargaming, Tabletop game, Role-playing games, Miniature model (gaming), Painting miniatures."),
            ("CRITICAL 'AND MUST ALSO MATCH' Narrowing Layer (3D Printer Owners!): ", "3D printing, Bambu Lab, STL (file format), 3D modeling, or Prusa Research — NEVER skip this narrowing layer or you will pay for clicks from gamers who don't own a 3D printer!"),
            ("Placements: ", "Instagram Feed + Instagram Reels + Instagram Explore (uncheck Audience Network)."),
        ],
        specific_flags=[
            ("READY TO LAUNCH LINK: ", f"This model is ALREADY LIVE on MakerWorld at {MW_URL_BASES} — verified working!"),
            ("HIGH-IMPACT UPGRADE SUGGESTION: ", "Shoot ONE 8-second 9:16 vertical phone clip peeling 15 bases off the gold Textured PEI plate and snapping a penny + magnet into the underside. Pairing a Reel with this carousel will cut your CPC roughly in half!"),
        ],
    )
    return slides


def build_pack_02_trays() -> list[Path]:
    out_dir = TRAYS_DIR / "Instagram_Ready"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 02] Building 02_Parametric_Movement_Trays/Instagram_Ready/...")
    r_4708 = mod_trays.retouch_dark_stage_photo(TRAYS_DIR / "IMG_4708.jpg", horizon_frac=0.34, top_rgb=(14, 19, 25), teal_glow=0.18, highlight_pull=0.05)
    r_4704 = mod_trays.retouch_dark_stage_photo(TRAYS_DIR / "IMG_4704.jpg", horizon_frac=0.14, top_rgb=(15, 18, 23), teal_glow=0.06, highlight_pull=0.05)
    r_4698 = mod_trays.retouch_pei_plate_photo(TRAYS_DIR / "IMG_4698.jpg")

    s1_bg = apply_scrim_4x5(crop_4x5(r_4708, focus_xy=(0.495, 0.505), zoom=1.22), top_frac=0.35, bot_frac=0.14)
    s1 = draw_ig_slide_header(
        s1_bg,
        badge_text="FREE ON MAKERWORLD  •  CUSTOMIZABLE .SCAD",
        title_text="MOVE SQUADS IN SECONDS",
        subtitle_text="15–170mm  •  GRID, STAGGERED & MAGNETS",
        bottom_pills=["ROUND • OVAL • SQUARE", "AUTO MATCHING BASES"],
        swipe_cue=True,
    )
    p1 = out_dir / "01_IG_Hero_Hook_4x5_1440x1800.jpg"
    s1.save(p1, "JPEG", quality=95, subsampling=0)

    s2_bg = apply_scrim_4x5(crop_4x5(r_4704, focus_xy=(0.50, 0.40), zoom=1.04, top_pad_rgb=(14, 18, 24), top_pad_frac=0.16), top_frac=0.34, bot_frac=0.14)
    s2 = draw_ig_slide_header(
        s2_bg,
        badge_text="PRECISION +0.4mm SMOOTH DROP-IN POCKETS",
        title_text="3 FORMATIONS & 3 RIMS",
        subtitle_text="FULL RIM  •  FINGER CUTOUTS  •  OPEN-BACK U-TRAY",
        bottom_pills=["1x1 UP TO 10x12 RANKS", "COHERENCY SPACING"],
    )
    p2 = out_dir / "02_IG_Macro_Pockets_And_Rims_4x5_1440x1800.jpg"
    s2.save(p2, "JPEG", quality=95, subsampling=0)

    s3 = build_callouts_4x5(
        r_4708,
        focus_xy=(0.495, 0.520),
        zoom=1.18,
        header_title="PARAMETRIC TRAY ANATOMY",
        header_sub="CUSTOMIZE EVERY DIMENSION ON MAKERWORLD",
        callouts=[
            ((0.312, 0.452), (0.27, 0.215), "STAGGERED HONEYCOMB + SCALLOP", GOLD),
            ((0.628, 0.416), (0.74, 0.265), "FINGER CUTOUTS OR OPEN-BACK", EMERALD),
            ((0.232, 0.562), (0.26, 0.825), "15–170mm ROUND, OVAL & SQUARE", GOLD),
            ((0.785, 0.575), (0.76, 0.825), "10° BEVELED RIM • +0.4mm FIT", GOLD),
            ((0.468, 0.632), (0.50, 0.920), "OPTIONAL SLOT + CORNER MAGNETS", EMERALD),
        ],
    )
    p3 = out_dir / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg"
    s3.save(p3, "JPEG", quality=95, subsampling=0)

    s4_bg = apply_scrim_4x5(crop_4x5(r_4698, focus_xy=(0.50, 0.34), zoom=1.04, top_pad_rgb=(17, 17, 18), top_pad_frac=0.18), top_frac=0.36, bot_frac=0.15)
    s4 = draw_ig_slide_header(
        s4_bg,
        badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS",
        title_text="AUTO MATCHING BASES!",
        subtitle_text="TOGGLE 'INCLUDE BASES' TO FILL PLATE 2+ AUTOMATICALLY",
        bottom_pills=["A1 MINI • P1S/X1C • H2D", "1–4 TRAYS PER RUN"],
    )
    p4 = out_dir / "04_IG_BuildPlate_ZeroSupports_4x5_1440x1800.jpg"
    s4.save(p4, "JPEG", quality=95, subsampling=0)

    c_imgs = [
        (Image.open(TRAYS_DIR / "images" / "01_round_32mm_grid_5x2.png").convert("RGB"), "SLEEK FORMATION GRID", EMERALD),
        (Image.open(TRAYS_DIR / "images" / "02_round_32mm_staggered_contoured.png").convert("RGB"), "STAGGERED + FINGER NOTCHES", GOLD),
        (Image.open(TRAYS_DIR / "images" / "03_square_25mm_open_back_bay.png").convert("RGB"), "OPEN-BACK REGIMENT U-TRAY", GOLD),
        (Image.open(TRAYS_DIR / "images" / "05_underside_slot_corner_magnets.png").convert("RGB"), "SLOT + CORNER CASE MAGNETS", EMERALD),
    ]
    s5 = build_4card_bento_4x5(
        badge_text="SKIRMISH, HORDE & RANK-AND-FLANK",
        title_text="4 MODES IN 1 .SCAD FILE",
        subtitle_text="PLUS SPACED COHERENCY MODE (20mm > 25mm CENTERS!)",
        cards=c_imgs,
        bottom_pills=["CLICK GREEN 'CUSTOMIZE' BUTTON ON MAKERWORLD"],
    )
    p5 = out_dir / "05_IG_Four_Formations_CAD_Bento_4x5_1440x1800.jpg"
    s5.save(p5, "JPEG", quality=95, subsampling=0)

    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=r_4708,
        model_short_title="Parametric Movement Trays (15–170mm)",
        mw_status_badge="FREE ON @CosplayDad3D",
        comment_keyword="TRAYS",
        bullet_highlights=["ZERO SUPPORTS", "PART 2 OF 4 TABLETOP SUITE"],
        hero_focus=(0.495, 0.53),
    )
    p6 = out_dir / "06_IG_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="02 Parametric Wargaming Movement Trays (15–170mm)",
        mw_direct_url=MW_PROFILE_URL,
        mw_is_live=False,
        comment_keyword="TRAYS",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "Stop pushing 40 infantry models across the table one by one! ⚔️🎲\n\n"
            "Part 02 of my FREE Universal Tabletop Suite is ready on MakerWorld (@CosplayDad3D) — a fully customizable "
            "Parametric Movement Tray Generator (15–170mm):\n"
            "• Round, Oval, Square & Cavalry Rectangle pockets (1x1 up to 10x12 ranks)\n"
            "• Sleek Beveled Grid, Staggered Honeycomb, or Spaced Coherency Mode (spaces 20mm bases to 25mm centers without rebasing!)\n"
            "• Full Rim, Finger Cutouts, or Flush Open-Back Slide-In Regiment U-Trays\n"
            "• Optional underside Slot Magnets + 4 Corner Case Magnet Lugs — plus 1 toggle generates matching bases on Plate 2+!\n\n"
            "👇 Comment TRAYS for the direct MakerWorld link, or grab it via the link in my bio (@CosplayDad3D)!\n\n"
            "#movementtrays #wargaming #tabletopgaming #miniaturepainting #3dprintedtabletop #bambulab #makerworld #rankandflank #grimdark #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "Time-Saver Hook — Horde & Tournament Players",
                "Clocking out on deployment & movement phases? ⏱️⚔️\n\n"
                "Generate custom 15–170mm Grid, Staggered Skirmish, or Open-Back Regiment Movement Trays free on MakerWorld! "
                "Toggle underside magnet pockets, finger cutouts, and even auto-plated matching miniature bases — 100% support-free.\n\n"
                "📱 On mobile? Tap 'Collect / Save' on MakerWorld so it's ready in Bambu Studio on your PC!",
            ),
        ],
        paid_ad_headlines=[
            "Free Parametric Movement Trays",
            "Custom Wargame Squad Trays Free",
            "3D Print Any Movement Tray Free",
        ],
        audience_blueprint=[
            ("Campaign Objective: ", "Traffic -> Landing Page Views / Link Clicks ($5/day test in Meta Ads Manager on PC)."),
            ("Interest Layer 1 (Wargamers): ", "Miniature wargaming, Tabletop game, Board games, Miniature model (gaming)."),
            ("AND Must Also Match (3D Printing): ", "3D printing, Bambu Lab, STL (file format), or 3D modeling."),
        ],
        specific_flags=[
            ("FLAG #1 — PUBLISH ON MAKERWORLD FIRST: ", "We did not see Part 02 indexed publicly on @CosplayDad3D yet tonight (only #3713706 Bases & #3714660 Converters were indexed). Upload using 02_Parametric_Movement_Trays/MakerWorld_Ready/ first, then paste the live /en/models/XXXXXXX URL as your ad destination!"),
            ("FLAG #2 — VISUAL CTR UPGRADE: ", "Take ONE photo with 10 painted miniatures sitting inside the 5x2 movement tray! Empty grey trays look clean, but painted minis inside a tray double thumb-stop CTR for wargamers."),
        ],
    )
    return slides


def build_pack_03_converters() -> list[Path]:
    out_dir = CONV_DIR / "Instagram_Ready"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 03] Building 03_Base_Size_Converters/Instagram_Ready/...")
    r_4691 = mod_conv.retouch_dark_stage_photo(CONV_DIR / "IMG_4691.jpg", horizon_frac=0.30, top_rgb=(14, 18, 24), teal_glow=0.18, highlight_pull=0.05)
    r_4690 = mod_conv.retouch_dark_stage_photo(CONV_DIR / "IMG_4690.jpg", horizon_frac=0.0, top_rgb=(14, 18, 24), teal_glow=0.0, highlight_pull=0.05)
    r_4689 = mod_conv.retouch_dark_stage_photo(CONV_DIR / "IMG_4689.jpg", horizon_frac=0.0, top_rgb=(14, 18, 24), teal_glow=0.0, highlight_pull=0.05)

    s1_bg = apply_scrim_4x5(crop_4x5(r_4691, focus_xy=(0.550, 0.510), zoom=1.42), top_frac=0.35, bot_frac=0.14)
    s1 = draw_ig_slide_header(
        s1_bg,
        badge_text="FREE ON MAKERWORLD  •  CUSTOMIZABLE .SCAD",
        title_text="DON'T RIP BASES OFF!",
        subtitle_text="SNAP-FIT BASE CONVERTERS & ADAPTER RINGS",
        bottom_pills=["ROUND & SQUARE (15–160mm)", "UP TO 60 PER RUN"],
        swipe_cue=True,
    )
    p1 = out_dir / "01_IG_Hero_Hook_4x5_1440x1800.jpg"
    s1.save(p1, "JPEG", quality=95, subsampling=0)

    s2_bg = apply_scrim_4x5(crop_4x5(r_4690, focus_xy=(0.560, 0.455), zoom=1.04, top_pad_rgb=(14, 18, 24), top_pad_frac=0.20), top_frac=0.35, bot_frac=0.14)
    s2 = draw_ig_slide_header(
        s2_bg,
        badge_text="8 ONE-CLICK EDITION UPGRADE PRESETS",
        title_text="REBASE IN 2 SECONDS",
        subtitle_text="20>25  •  25>28.5  •  25>32  •  32>40  •  40>50mm",
        bottom_pills=["ROUND-TO-SQUARE", "CLIP-ON FLEX SLIT"],
    )
    p2 = out_dir / "02_IG_Macro_FlexSlit_And_Presets_4x5_1440x1800.jpg"
    s2.save(p2, "JPEG", quality=95, subsampling=0)

    s3 = build_callouts_4x5(
        r_4691,
        focus_xy=(0.550, 0.545),
        zoom=1.38,
        header_title="4-IN-1 CONVERTER ANATOMY",
        header_sub="PROTECT FINISHED PAINT & BASING WORK",
        callouts=[
            ((0.425, 0.468), (0.27, 0.215), "ROUND-TO-SQUARE ADAPTERS", GOLD),
            ((0.618, 0.472), (0.74, 0.265), "0.8mm CLIP-ON FLEX SLIT", EMERALD),
            ((0.382, 0.585), (0.26, 0.825), "0.8mm CRADLE + MAGNET HOLE", EMERALD),
            ((0.778, 0.520), (0.76, 0.825), "14° MATCHING BEVEL (15–160mm)", EMERALD),
            ((0.568, 0.648), (0.50, 0.920), "FLUSH OPEN RING (0mm ADDED HEIGHT)", GOLD),
        ],
    )
    p3 = out_dir / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg"
    s3.save(p3, "JPEG", quality=95, subsampling=0)

    s4_bg = apply_scrim_4x5(crop_4x5(r_4689, focus_xy=(0.535, 0.305), zoom=1.02, top_pad_rgb=(14, 18, 24), top_pad_frac=0.22), top_frac=0.36, bot_frac=0.14)
    s4 = draw_ig_slide_header(
        s4_bg,
        badge_text="BATCH ARMY REBASING  •  ZERO SUPPORTS",
        title_text="PACK UP TO 60 AT ONCE",
        subtitle_text="ONE-CLICK 'FILL SINGLE PLATE' FOR ANY BAMBU BED",
        bottom_pills=["A1 MINI • P1S/X1C • H2D", "AUTO 1.0mm WALL GUARD"],
    )
    p4 = out_dir / "04_IG_Batch60_Bevel_Profile_4x5_1440x1800.jpg"
    s4.save(p4, "JPEG", quality=95, subsampling=0)

    c_imgs = [
        (Image.open(CONV_DIR / "images" / "01_round_25_to_32_open_ring.png").convert("RGB"), "FLUSH OPEN RINGS (0 HEIGHT)", EMERALD),
        (Image.open(CONV_DIR / "images" / "02_square_20_to_25_cradle_magnet.png").convert("RGB"), "SQUARE CRADLE + MAGNET HOLE", GOLD),
        (Image.open(CONV_DIR / "images" / "03_round_to_square_adapter.png").convert("RGB"), "ROUND-TO-SQUARE ADAPTER", GOLD),
        (Image.open(CONV_DIR / "images" / "04_open_ring_flex_slit.png").convert("RGB"), "0.8mm CLIP-ON FLEX SLIT", EMERALD),
    ]
    s5 = build_4card_bento_4x5(
        badge_text="PLAY MULTIPLE SYSTEMS WITH ONE ARMY",
        title_text="4 CONVERTER STYLES",
        subtitle_text="ROUND>ROUND  •  SQUARE>SQUARE  •  ROUND<>SQUARE",
        cards=c_imgs,
        bottom_pills=["CLICK GREEN 'CUSTOMIZE' BUTTON ON MAKERWORLD"],
    )
    p5 = out_dir / "05_IG_Four_Styles_CAD_Bento_4x5_1440x1800.jpg"
    s5.save(p5, "JPEG", quality=95, subsampling=0)

    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=r_4691,
        model_short_title="Base Size Converters (15–160mm)",
        mw_status_badge="LIVE: Model #3714660",
        comment_keyword="REBASE",
        bullet_highlights=["ZERO SUPPORTS", "PART 3 OF 4 TABLETOP SUITE"],
        hero_focus=(0.550, 0.55),
    )
    p6 = out_dir / "06_IG_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="03 Parametric Miniature Base Size Converters & Rings",
        mw_direct_url=MW_URL_CONV,
        mw_is_live=True,
        comment_keyword="REBASE",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "New rules edition changed your army's base sizes? DO NOT rip your painted miniatures off their bases! 🛑🔧\n\n"
            "I just published a FREE Parametric Base Size Converter & Adapter Ring Generator on MakerWorld (@CosplayDad3D) "
            "that upgrades or cross-converts any 15–160mm base in seconds:\n"
            "• Round>Round, Square>Square, Round>Square & Square>Round\n"
            "• 8 one-click presets (20>25, 25>28.5, 25>32, 32>40, 40>50, 50>60mm) + 0.1mm sliders\n"
            "• Flush Open Rings (zero added height + optional 0.8mm clip-on flex slit!) OR 0.8mm Solid Cradles with Magnet Holes\n"
            "• Auto-packs up to 60 converters across Plates 1–4 with ZERO supports!\n\n"
            "👇 Comment REBASE for the direct MakerWorld link, or tap the link in my bio (@CosplayDad3D)!\n\n"
            "#rebasing #wargaming #miniaturepainting #tabletopgaming #3dprintedtabletop #bambulab #makerworld #rankandflank #skirmishgames #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "Pain-Point Hook — Highest-Converting Angle",
                "Never pry a painted miniature off its base again! 🛑🔧\n\n"
                "Click 'Learn More' to open my FREE Parametric Base Converter Generator on MakerWorld. Convert 20>25mm Squares, "
                "25>28.5mm or 25>32mm Rounds, or Round-to-Square adapters in batches up to 60 — 100% support-free!\n\n"
                "📱 On your phone? Tap 'Collect / Save' on MakerWorld so it's waiting in Bambu Studio on your PC.",
            ),
        ],
        paid_ad_headlines=[
            "Rebase Minis Without Ripping!",
            "Free Parametric Base Converters",
            "Print 60 Base Adapters Free",
        ],
        audience_blueprint=[
            ("Campaign Objective: ", "Traffic -> Landing Page Views / Link Clicks ($5/day test in Meta Ads Manager on PC)."),
            ("Interest Layer 1: ", "Miniature wargaming, Painting miniatures, Tabletop game, Role-playing games."),
            ("AND Must Also Match (3D Printing): ", "3D printing, Bambu Lab, STL (file format), or 3D modeling."),
        ],
        specific_flags=[
            ("READY TO LAUNCH LINK: ", f"LIVE & VERIFIED on MakerWorld at {MW_URL_CONV}!"),
            ("FLAG — HIGH-IMPACT DEMO PHOTO/REEL: ", "Snap 1 photo (and a 6-second clip!) of an actual painted 25mm miniature clicking into the 32mm flex-slit ring AND dropping into the 30mm square adapter! Showing the before/after fit on a real mini makes the value instant in 0.5 seconds."),
        ],
    )
    return slides


def build_pack_04_plinths() -> list[Path]:
    out_dir = PLINTH_DIR / "Instagram_Ready"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 04] Building 04_Display_Plinths_And_Flight_Stands/Instagram_Ready/...")
    r_4682 = mod_plinths.retouch_dark_stage_photo(PLINTH_DIR / "IMG_4682.jpg", horizon_frac=0.28, top_rgb=(14, 18, 24), teal_glow=0.14, highlight_pull=0.05)
    r_4681 = mod_plinths.retouch_dark_stage_photo(
        PLINTH_DIR / "IMG_4681.jpg", horizon_frac=0.20, top_rgb=(14, 18, 24), teal_glow=0.06, highlight_pull=0.05,
        preserve_colorful_mini=True, mask_bottom_right_corner=True
    )
    r_4568 = mod_plinths.retouch_pei_plate_photo(PLINTH_DIR / "IMG_4568.jpg")

    # 01 Hero: Painted Crimson Mini on CHAMPION Plinth + inset of Curved Flight Stand!
    # Pad top (30%) and bottom (16%) on r_4681 so full warrior + CHAMPION + header/footer have 100% clear margin!
    arr81 = np.asarray(r_4681, dtype=np.float32)
    ptop = int(r_4681.height * 0.30)
    pbot = int(r_4681.height * 0.16)
    top_f = np.broadcast_to(np.array([[[13.0, 16.0, 22.0]]], dtype=np.float32), (ptop, r_4681.width, 3))
    bst = arr81[int(r_4681.height * 0.60) : int(r_4681.height * 0.60) + pbot, : int(r_4681.width * 0.26), :]
    reps_b = (r_4681.width // bst.shape[1]) + 2
    bot_f = np.tile(np.concatenate([bst, bst[:, ::-1, :]], axis=1), (1, reps_b, 1))[:, : r_4681.width, :] * 0.85
    ext81 = Image.fromarray(np.clip(np.concatenate([top_f, arr81, bot_f], axis=0), 0, 255).astype(np.uint8))

    s1_bg = apply_scrim_4x5(crop_4x5(ext81, focus_xy=(0.56, 0.51), zoom=1.00), top_frac=0.25, bot_frac=0.11)
    # Add rounded inset card of ONLY the Curved Flight Stand (`x = 0.635..0.955` of r_4682 so zero plinth corner enters!)
    s1_rgba = s1_bg.convert("RGBA")
    iw, ih = 385, 455
    ix, iy = 54, 1145
    stand_only = r_4682.crop((int(r_4682.width * 0.635), int(r_4682.height * 0.31), int(r_4682.width * 0.960), int(r_4682.height * 0.70)))
    ins = stand_only.resize((iw, ih), Image.Resampling.LANCZOS)
    imask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(imask).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=24, fill=255)
    s1_rgba.paste(ins.convert("RGBA"), (ix, iy), imask)
    idraw = ImageDraw.Draw(s1_rgba)
    idraw.rounded_rectangle([ix, iy, ix + iw - 1, iy + ih - 1], radius=24, outline=EMERALD, width=4)
    f_in = load_din(24, 700, 85)
    itxt = "+ CURVED FLIGHT STANDS"
    ib = f_in.getbbox(itxt)
    ipw, iph = (ib[2] - ib[0]) + 26, (ib[3] - ib[1]) + 14
    ipx, ipy = ix + (iw - ipw) // 2, iy - iph // 2
    idraw.rounded_rectangle([ipx, ipy, ipx + ipw, ipy + iph], radius=iph // 2, fill=EMERALD)
    idraw.text((ipx + 13 - ib[0], ipy + 7 - ib[1]), itxt, font=f_in, fill=(7, 24, 15, 255))

    s1 = draw_ig_slide_header(
        s1_rgba.convert("RGB"),
        badge_text="FREE ON MAKERWORLD  •  CUSTOMIZABLE .SCAD",
        title_text="SHOWCASE YOUR MINIS",
        subtitle_text="CUSTOM NAMEPLATE PLINTHS & FLIGHT STANDS",
        bottom_pills=["2-COLOR OR 1-SWAP", "ZERO SUPPORTS"],
        swipe_cue=True,
        y_top_frac=0.040,
    )
    p1 = out_dir / "01_IG_Hero_Hook_PaintedMini_4x5_1440x1800.jpg"
    s1.save(p1, "JPEG", quality=95, subsampling=0)

    # 02 24MP Assembled Pair
    s2_bg = apply_scrim_4x5(crop_4x5(r_4682, focus_xy=(0.585, 0.480), zoom=1.28), top_frac=0.35, bot_frac=0.14)
    s2 = draw_ig_slide_header(
        s2_bg,
        badge_text="2-IN-1 OPENSCAD GENERATOR SUITE",
        title_text="PEDESTALS + FLYING BASES",
        subtitle_text="TYPE ANY TITLE  •  5x2mm MAGNET FLIGHT STEMS",
        bottom_pills=["32–120mm FLIGHT BASES", "PENNY/NICKEL WEIGHT"],
    )
    p2 = out_dir / "02_IG_Plinth_And_FlightStand_Pair_4x5_1440x1800.jpg"
    s2.save(p2, "JPEG", quality=95, subsampling=0)

    # 03 Callouts
    s3 = build_callouts_4x5(
        r_4682,
        focus_xy=(0.580, 0.495),
        zoom=1.24,
        header_title="2-IN-1 PLINTH & FLIGHT SUITE",
        header_sub="EVERY SHAPE, TEXT PLATE & STEM CUSTOMIZABLE",
        callouts=[
            ((0.415, 0.375), (0.27, 0.215), "OCTAGON, ROUND, HEX OR SQUARE", GOLD),
            ((0.860, 0.392), (0.74, 0.265), "5x2mm MAGNET PAD OR MOUNT PEG", EMERALD),
            ((0.335, 0.475), (0.26, 0.825), "STEPPED, COVE OR TAPERED", EMERALD),
            ((0.790, 0.585), (0.76, 0.825), "KEYED SOCKET + COIN WEIGHT", EMERALD),
            ((0.485, 0.572), (0.50, 0.920), "CUSTOM TEXT (2-COLOR AMS OR 1-SWAP)", GOLD),
        ],
    )
    p3 = out_dir / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg"
    s3.save(p3, "JPEG", quality=95, subsampling=0)

    # 04 PEI Build Plate Proof
    s4_bg = apply_scrim_4x5(crop_4x5(r_4568, focus_xy=(0.50, 0.32), zoom=1.06, top_pad_rgb=(17, 17, 19), top_pad_frac=0.16), top_frac=0.36, bot_frac=0.15)
    s4 = draw_ig_slide_header(
        s4_bg,
        badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS",
        title_text="FLAT-PRINTED STEMS!",
        subtitle_text="CURVED STEMS PRINT ON Z=0 FOR MAX BENDING STRENGTH",
        bottom_pills=["45° VAULTED HOLLOW PLINTH", "3–5mm ACRYLIC ROD MODE"],
    )
    p4 = out_dir / "04_IG_BuildPlate_FlatStem_ZeroSupports_4x5_1440x1800.jpg"
    s4.save(p4, "JPEG", quality=95, subsampling=0)

    # 05 4-Card Bento CAD
    c_imgs = [
        (Image.open(PLINTH_DIR / "images" / "01_plinth_octagon_stepped_integrated.png").convert("RGB"), "INTEGRATED 2-COLOR AMS BEVEL", GOLD),
        (Image.open(PLINTH_DIR / "images" / "02_plinth_round_cove_separate_plate.png").convert("RGB"), "NO-AMS 1-SWAP SEPARATE PLATE", EMERALD),
        (Image.open(PLINTH_DIR / "images" / "03_plinth_underside_vaulted_core.png").convert("RGB"), "45° VAULTED HOLLOW INTERIOR", EMERALD),
        (Image.open(PLINTH_DIR / "images" / "05_flight_90x52_oval_underside_weight.png").convert("RGB"), "NICKEL / PENNY WEIGHT POCKET", GOLD),
    ]
    s5 = build_4card_bento_4x5(
        badge_text="COMPETITION DISPLAYS & FLYING SQUADRONS",
        title_text="SMART ENGINEERING",
        subtitle_text="ZERO PURGE 1-SWAP PLATES  •  ANTI-TIP FLIGHT BASES",
        cards=c_imgs,
        bottom_pills=["CLICK GREEN 'CUSTOMIZE' BUTTON ON MAKERWORLD"],
    )
    p5 = out_dir / "05_IG_Smart_Modes_CAD_Bento_4x5_1440x1800.jpg"
    s5.save(p5, "JPEG", quality=95, subsampling=0)

    # 06 CTA End-Card
    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=r_4682,
        model_short_title="Custom Display Plinths & Flight Stands",
        mw_status_badge="FREE ON @CosplayDad3D",
        comment_keyword="PLINTH",
        bullet_highlights=["ZERO SUPPORTS", "PART 4 OF 4 TABLETOP SUITE"],
        hero_focus=(0.575, 0.495),
    )
    p6 = out_dir / "06_IG_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="04 Custom Miniature Display Plinths & Flight Stands",
        mw_direct_url=MW_PROFILE_URL,
        mw_is_live=False,
        comment_keyword="PLINTH",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "Spend 20 hours painting a centerpiece hero? Give it a custom nameplate pedestal — or launch jump-pack squads "
            "on support-free curved flight stands! 🏆🦅\n\n"
            "Part 04 of my FREE Universal Tabletop Suite on MakerWorld (@CosplayDad3D) packs TWO full generators in one:\n"
            "• Mode A — Competition Display Plinths: Round, Octagon, Hex, or Square in Tapered, Stepped, or Concave Cove "
            "profiles with your own custom front text (Integrated 2-Color AMS Bevel OR Separate Flat Plate on Plate 2 for "
            "easy 1-swap multicolor with zero AMS!)\n"
            "• Mode B — Weighted Flying Bases & Flat-Print Curved Stems: Prints curved or straight flight stems flat on Z=0 "
            "with ZERO supports, keyed anti-spin sockets, 5x2mm top magnet pads, 3–5mm acrylic rod mode & Penny/Nickel weight pockets!\n\n"
            "👇 Comment PLINTH for the direct MakerWorld link, or tap the link in my bio (@CosplayDad3D)!\n\n"
            "#miniaturepainting #displayplinth #wargaming #tabletopgaming #3dprintedtabletop #bambulab #makerworld #bustpainting #rpgminiatures #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "Miniature Painters & Competition Hook",
                "Give your best painted miniatures a custom-lettered competition plinth — or print curved magnetized flight "
                "stands flat on your build plate with ZERO supports! 🏆🦅\n\n"
                "Click 'Learn More' to open my FREE 2-in-1 Parametric Plinth & Flight Stand Customizer on MakerWorld. Works "
                "with 2-color AMS OR single-extruder 1-swap flat nameplates!\n\n"
                "📱 On mobile? Tap 'Collect / Save' on MakerWorld so it's ready in Bambu Studio on your PC.",
            ),
        ],
        paid_ad_headlines=[
            "Free Custom Mini Plinth Maker",
            "Support-Free Flight Stands",
            "Custom Nameplate Pedestals Free",
        ],
        audience_blueprint=[
            ("Campaign Objective: ", "Traffic -> Landing Page Views / Link Clicks ($5/day test in Meta Ads Manager on PC)."),
            ("Interest Layer 1 (Painters & Wargamers): ", "Painting miniatures, Miniature model (gaming), Scale model, Tabletop game, Role-playing games."),
            ("AND Must Also Match (3D Printing): ", "3D printing, Bambu Lab, STL (file format), or 3D modeling."),
        ],
        specific_flags=[
            ("FLAG #1 — PUBLISH ON MAKERWORLD FIRST: ", "Publish Part 04 using 04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/ first and paste its live /en/models/XXXXXXX URL into your ad before launching paid spend!"),
            ("FLAG #2 — PRINT ONE 2-COLOR NAMEPLATE PHOTO: ", "Printing just ONE plinth with gold/white text on a charcoal body (showing the 2-color 'CHAMPION' contrast in real life!) + mounting a jump-pack mini on the curved magnet stem will make this an absolute viral banger among miniature painters!"),
        ],
    )
    return slides


def build_pack_05_full_suite_bundle() -> list[Path]:
    out_dir = BUNDLE_IG_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 05] Building 00_Full_4Part_Suite_Ad_Campaign_Instagram_Ready/ (Highest-ROI Bundle Campaign)...")
    im_b1 = Image.open(BASES_DIR / "Instagram_Ready" / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg").convert("RGB")
    im_b2 = Image.open(TRAYS_DIR / "Instagram_Ready" / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg").convert("RGB")
    im_b3 = Image.open(CONV_DIR / "Instagram_Ready" / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg").convert("RGB")
    im_b4 = Image.open(PLINTH_DIR / "Instagram_Ready" / "03_IG_Feature_Anatomy_Callouts_4x5_1440x1800.jpg").convert("RGB")

    # Clean real-print tiles for Slide 01 4-in-1 Bento Hero!
    raw_c1 = Image.open(BASES_DIR / "MakerWorld_Polish_Ready" / "01_Web_4x3_2400x1800" / "04_RealPrint_Clean_01_FullAssortment.jpg").convert("RGB")
    raw_c2 = Image.open(TRAYS_DIR / "MakerWorld_Ready" / "03_RealLife_1_DualTrays_HeroAngle_4x3.jpg").convert("RGB")
    raw_c3 = Image.open(CONV_DIR / "MakerWorld_Ready" / "03_RealLife_1_FourConverters_3Q_Stage_4x3.jpg").convert("RGB")
    raw_c4 = Image.open(PLINTH_DIR / "MakerWorld_Ready" / "04_RealLife_2_Painted_Mini_On_Champion_Plinth_4x3.jpg").convert("RGB")

    s1 = build_4card_bento_4x5(
        badge_text="4 FREE OPENSCAD GENERATORS ON MAKERWORLD",
        title_text="ULTIMATE WARGAME SUITE",
        subtitle_text="BASES  •  TRAYS  •  CONVERTERS  •  PLINTHS & STANDS",
        cards=[
            (raw_c1, "01. UNIVERSAL BASES (15–170mm)", EMERALD),
            (raw_c2, "02. SQUAD MOVEMENT TRAYS", GOLD),
            (raw_c3, "03. SNAP-FIT BASE CONVERTERS", GOLD),
            (raw_c4, "04. PLINTHS & FLIGHT STANDS", EMERALD),
        ],
        bottom_pills=["100% SUPPORT-FREE", "@CosplayDad3D", "SWIPE >>"],
        card_focus=[(0.50, 0.50, 1.05), (0.50, 0.50, 1.05), (0.50, 0.50, 1.05), (0.50, 0.48, 1.02)],
    )
    p1 = out_dir / "01_IG_Suite_4in1_Hero_Bento_4x5_1440x1800.jpg"
    s1.save(p1, "JPEG", quality=95, subsampling=0)

    p2 = out_dir / "02_IG_Part1_Universal_Mini_Bases_4x5_1440x1800.jpg"
    im_b1.save(p2, "JPEG", quality=95, subsampling=0)

    p3 = out_dir / "03_IG_Part2_Movement_Trays_4x5_1440x1800.jpg"
    im_b2.save(p3, "JPEG", quality=95, subsampling=0)

    p4 = out_dir / "04_IG_Part3_Base_Size_Converters_4x5_1440x1800.jpg"
    im_b3.save(p4, "JPEG", quality=95, subsampling=0)

    p5 = out_dir / "05_IG_Part4_Plinths_And_FlightStands_4x5_1440x1800.jpg"
    im_b4.save(p5, "JPEG", quality=95, subsampling=0)

    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=raw_c1,
        model_short_title="Complete 4-Part Tabletop CAD Suite",
        mw_status_badge="MakerWorld.com/@CosplayDad3D",
        comment_keyword="WARGAME",
        bullet_highlights=["4 FREE CUSTOMIZERS", "ZERO SUPPORTS"],
        hero_focus=(0.50, 0.50),
    )
    p6 = out_dir / "06_IG_Suite_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="Complete 4-Part Universal Tabletop Base & Tray Suite (HIGHEST AD ROI!)",
        mw_direct_url=MW_PROFILE_URL,
        mw_is_live=True,
        comment_keyword="WARGAME",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "I built a complete 4-Part Parametric Wargaming & Miniature Utility Suite on MakerWorld — and all 4 "
            "browser customizers are 100% FREE & support-free! 🎲⚔️🏆\n\n"
            "Swipe through all 4 tools on @CosplayDad3D:\n"
            "1️⃣ Universal Miniature Bases (15–170mm): Round, Oval, Square, Rect & Hex + Penny & Magnet pockets\n"
            "2️⃣ Parametric Movement Trays: Grid, Staggered Honeycomb, Spaced Coherency & Open-Back Regiment U-Trays\n"
            "3️⃣ Base Size Converters: Round<>Square & Clip-On Adapter Rings (rebase armies without ripping minis off!)\n"
            "4️⃣ Display Plinths & Flight Stands: Custom Nameplate Pedestals + Flat-Printed Curved Magnet Flight Stems\n\n"
            "👇 Comment WARGAME and I'll DM you all 4 MakerWorld links — or tap the link in my bio (@CosplayDad3D)!\n\n"
            "#wargaming #tabletopgaming #miniaturepainting #3dprintedtabletop #bambulab #makerworld #openscad #ttrpg #grimdark #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "4-Free-Tools Bundle Hook — #1 Recommended First Paid Test!",
                "Own a 3D printer and play tabletop wargames or RPGs? 🎲⚔️\n\n"
                "Get all 4 of my FREE Parametric Wargaming Customizers on MakerWorld (@CosplayDad3D):\n"
                "✅ 15–170mm Bases w/ Penny & Magnet Slots\n"
                "✅ Grid, Staggered & Regiment Movement Trays\n"
                "✅ No-Rip Base Size Converters (up to 60/run)\n"
                "✅ Custom Nameplate Plinths & Flat-Print Flight Stands\n\n"
                "100% support-free on any printer. Tap 'Learn More' to bookmark & customize all 4 free on MakerWorld!",
            ),
        ],
        paid_ad_headlines=[
            "4 Free Wargaming CAD Tools!",
            "Free Tabletop Base & Tray Suite",
            "Print Bases, Trays & Plinths",
        ],
        audience_blueprint=[
            ("WHY THIS IS YOUR #1 BEST PAID AD TO TEST FIRST: ", "When 1 click lands on MakerWorld.com/@CosplayDad3D (or your Tabletop Collection link), a wargamer can download & print ALL 4 models from a single click — multiplying your MakerWorld Downloads, Exclusive Points, Follows & Boosts by up to 4x per dollar spent!"),
            ("Destination URL Recommendation: ", f"Create a public MakerWorld Collection on your @CosplayDad3D profile containing all 4 models (once 02 & 04 are published alongside #3713706 & #3714660) and send this ad directly to that Collection URL (or {MW_PROFILE_URL})!"),
            ("Interest Layer 1: ", "Miniature wargaming, Tabletop game, Painting miniatures, Role-playing games."),
            ("AND Must Also Match: ", "3D printing, Bambu Lab, STL (file format), or 3D modeling."),
        ],
        specific_flags=[
            ("PUBLISH 02 & 04 BEFORE RUNNING THIS BUNDLE AD: ", "Parts 01 (#3713706) and 03 (#3714660) are already live! Publish Parts 02 & 04 first so visitors clicking this 4-in-1 ad find all 4 models waiting right at the top of @CosplayDad3D."),
        ],
    )
    return slides


def build_pack_06_hype_chain() -> list[Path]:
    out_dir = HC_DIR / "Instagram_Ready"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.iterdir():
        if f.is_file():
            f.unlink()

    print("[IG Pack 06] Building Hype_Chain_Bail/Instagram_Ready/ (Organic + 100% Trademark-Safe Paid Hero)...")
    r_4615 = mod_hc.retouch_multicolor_dark_stage(HC_DIR / "02_Raw_Real_Print_Photos" / "IMG_4615.jpg", horizon_frac=0.14, top_rgb=(13, 17, 25), preserve_rim_glow=0.45)
    r_4621 = mod_hc.retouch_multicolor_dark_stage(HC_DIR / "02_Raw_Real_Print_Photos" / "IMG_4621.jpg", horizon_frac=0.22, top_rgb=(14, 18, 23), preserve_rim_glow=0.25)
    r_4580 = mod_hc.retouch_flatlay_photo(HC_DIR / "02_Raw_Real_Print_Photos" / "IMG_4580.jpg")
    cad_trio = Image.open(HC_DIR / "MakerWorld_Renders" / "17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png").convert("RGB")

    # 01a Organic Hero (Real Orange/Blue Necklace + 8-Word Stack Inset)
    s1a_bg = apply_scrim_4x5(crop_4x5(r_4615, focus_xy=(0.50, 0.45), zoom=1.06), top_frac=0.30, bot_frac=0.14)
    s1a_rgba = s1a_bg.convert("RGBA")
    iw, ih = 380, 450
    ix, iy = IG_W - 52 - iw, 1170
    ins_st = crop_4x5(r_4621, focus_xy=(0.49, 0.56), zoom=1.35).resize((iw, ih), Image.Resampling.LANCZOS)
    imask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(imask).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=24, fill=255)
    s1a_rgba.paste(ins_st.convert("RGBA"), (ix, iy), imask)
    idraw = ImageDraw.Draw(s1a_rgba)
    idraw.rounded_rectangle([ix, iy, ix + iw - 1, iy + ih - 1], radius=24, outline=GOLD, width=4)
    f_in = load_din(23, 700, 85)
    itxt = "CUSTOM WORD LINKS"
    ib = f_in.getbbox(itxt)
    ipw, iph = (ib[2] - ib[0]) + 24, (ib[3] - ib[1]) + 14
    ipx, ipy = ix + (iw - ipw) // 2, iy - iph // 2
    idraw.rounded_rectangle([ipx, ipy, ipx + ipw, ipy + iph], radius=iph // 2, fill=EMERALD)
    idraw.text((ipx + 12 - ib[0], ipy + 7 - ib[1]), itxt, font=f_in, fill=(7, 24, 15, 255))

    s1a = draw_ig_slide_header(
        s1a_rgba.convert("RGB"),
        badge_text="FREE ON MAKERWORLD  •  CUSTOMIZABLE .SCAD",
        title_text="CUSTOM HYPE CHAINS!",
        subtitle_text="YOUR WORDS  •  40 SPORTS, FAN & AWARD MEDALLIONS",
        bottom_pills=["SNAP-IN LINKS", "ZERO SUPPORTS"],
        swipe_cue=True,
        y_top_frac=0.040,
    )
    p1a = out_dir / "01a_IG_Hero_Organic_TeamChain_4x5_1440x1800.jpg"
    s1a.save(p1a, "JPEG", quality=95, subsampling=0)

    # 01b 100% Trademark-Safe Paid Ad Hero (Generic ALL-STAR CHAMPS / PLAYOFF BEAST / VARSITY CLUTCH + Real 8-Word Stack!)
    s1b_bg = Image.new("RGB", (IG_W, IG_H), (12, 16, 23))
    s1b_rgba = draw_ig_slide_header(
        s1b_bg,
        badge_text="100% FREE MAKERWORLD CUSTOMIZER  •  NO SUPPORTS",
        title_text="PRINT CUSTOM HYPE CHAINS",
        subtitle_text="TYPE ANY TEAM OR SLANG  •  40 3D MEDALLION EMBLEMS",
        bottom_pills=["2–4 COLOR AMS", "A1 MINI TO H2D"],
        swipe_cue=True,
        y_top_frac=0.038,
    ).convert("RGBA")

    # Top wide card: Generic 3-Medallion Kit (`ALL-STAR CHAMPS`, `PLAYOFF BEAST`, `VARSITY CLUTCH`)
    tw_c, th_c = 1320, 680
    tx_c, ty_c = (IG_W - tw_c) // 2, 375
    t_crop = cad_trio.crop((0, int(cad_trio.height * 0.10), cad_trio.width, int(cad_trio.height * 0.90))).resize(
        (tw_c, th_c), Image.Resampling.LANCZOS
    )
    t_mask = Image.new("L", (tw_c, th_c), 0)
    ImageDraw.Draw(t_mask).rounded_rectangle([0, 0, tw_c - 1, th_c - 1], radius=26, fill=255)
    s1b_rgba.paste(t_crop.convert("RGBA"), (tx_c, ty_c), t_mask)
    d1b = ImageDraw.Draw(s1b_rgba)
    d1b.rounded_rectangle([tx_c, ty_c, tx_c + tw_c - 1, ty_c + th_c - 1], radius=26, outline=EMERALD, width=4)

    # Bottom card: Real Printed 8-Word Link Stack (`GOAT / ALL STAR / DINGER / MVP / CLUTCH / LEGEND / BEAST / HUSTLE`)
    bw_c, bh_c = 1320, 560
    bx_c, by_c = (IG_W - bw_c) // 2, 1085
    w_crop = mod_hc.crop_to_aspect_smart(r_4621, bw_c, bh_c, focus_xy=(0.495, 0.560), zoom=1.78, pad_bg_rgb=(14, 17, 22))
    b_mask = Image.new("L", (bw_c, bh_c), 0)
    ImageDraw.Draw(b_mask).rounded_rectangle([0, 0, bw_c - 1, bh_c - 1], radius=26, fill=255)
    s1b_rgba.paste(w_crop.convert("RGBA"), (bx_c, by_c), b_mask)
    d1b.rounded_rectangle([bx_c, by_c, bx_c + bw_c - 1, by_c + bh_c - 1], radius=26, outline=GOLD, width=4)

    f_tag = load_din(27, 700, 85)
    lbl_real = "REAL BAMBU PRINT: CUSTOM WORD CHAIN LINKS (UP TO 18 PER RUN!)"
    lb = f_tag.getbbox(lbl_real)
    lpw, lph = (lb[2] - lb[0]) + 34, (lb[3] - lb[1]) + 16
    lpx, lpy = bx_c + (bw_c - lpw) // 2, by_c + bh_c - lph - 16
    d1b.rounded_rectangle([lpx, lpy, lpx + lpw, lpy + lph], radius=lph // 2, fill=DARK_GLASS, outline=GOLD, width=2)
    d1b.text((lpx + 17 - lb[0], lpy + 8 - lb[1]), lbl_real, font=f_tag, fill=(248, 250, 255, 255))

    p1b = out_dir / "01b_IG_Hero_PaidAd_IPSafe_Generic_4x5_1440x1800.jpg"
    s1b_rgba.convert("RGB").save(p1b, "JPEG", quality=95, subsampling=0)

    # 02 Real Word Stack Macro + 3 Link Styles
    s2_bg = apply_scrim_4x5(crop_4x5(r_4621, focus_xy=(0.49, 0.52), zoom=1.18), top_frac=0.35, bot_frac=0.15)
    s2 = draw_ig_slide_header(
        s2_bg,
        badge_text="TYPE UP TO 10 CUSTOM WORDS + PLAYER NUMBERS",
        title_text="CUSTOM WORD LINKS",
        subtitle_text="GOAT  •  ALL STAR  •  DINGER  •  MVP  •  CLUTCH  •  #07",
        bottom_pills=["3 LINK STYLES (V1 / V2 / V4)", "SNAP TOGETHER IN SECONDS"],
    )
    p2 = out_dir / "02_IG_Custom_Word_Links_RealPrint_4x5_1440x1800.jpg"
    s2.save(p2, "JPEG", quality=95, subsampling=0)

    # 03 Full Flat-Lay Proof
    s3_bg = apply_scrim_4x5(crop_4x5(r_4580, focus_xy=(0.50, 0.54), zoom=1.02), top_frac=0.32, bot_frac=0.14)
    s3 = draw_ig_slide_header(
        s3_bg,
        badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS ANYWHERE",
        title_text="AUTO-PLATED FULL KIT",
        subtitle_text="LINKS + 3-RING Y-CONNECTOR + 12mm MEDALLION",
        bottom_pills=["FITS A1 MINI (180mm) UP TO H2D (340mm)"],
    )
    p3 = out_dir / "03_IG_Full_Necklace_FlatLay_4x5_1440x1800.jpg"
    s3.save(p3, "JPEG", quality=95, subsampling=0)

    # 04 Sports & Tailgate 4-Sheet Bento
    s4 = build_4card_bento_4x5(
        badge_text="YOUTH TRAVEL BALL, VARSITY, COACHES & TAILGATING",
        title_text="22 SPORTS & FAN THEMES",
        subtitle_text="BASEBALL  •  FOOTBALL  •  SOCCER  •  HOOPS  •  TAILGATE",
        cards=[
            (Image.open(HC_DIR / "MakerWorld_Renders" / "26_MW_Sheet7_Major_Sports_Field_2x2.png").convert("RGB"), "BASEBALL • FOOTBALL • SOCCER • LAX", EMERALD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "27_MW_Sheet8_Major_Sports_Court_Ice_2x2.png").convert("RGB"), "CHEER • BASKETBALL • HOCKEY • VB", GOLD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "28_MW_Sheet9_Major_Sports_Mat_Track_Softball.png" if (HC_DIR / "MakerWorld_Renders" / "28_MW_Sheet9_Major_Sports_Mat_Track_Softball.png").exists() else HC_DIR / "MakerWorld_Renders" / "28_MW_Sheet9_Major_Sports_Mat_Track_Softball_2x2.png").convert("RGB"), "SOFTBALL • WRESTLING • GYM • TRACK", GOLD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "29_MW_Sheet10_Fan_And_Tailgating_2x2.png").convert("RGB"), "#1 FOAM FINGER • BBQ • CORNHOLE", EMERALD),
        ],
        bottom_pills=["7 SHIELD/STAR SHAPES  •  6 BORDERS  •  2–4 COLOR AMS"],
    )
    p4 = out_dir / "04_IG_Sports_And_Tailgate_Medallions_4x5_1440x1800.jpg"
    s4.save(p4, "JPEG", quality=95, subsampling=0)

    # 05 Office Humor, STEM, Band & Events Bento
    s5 = build_4card_bento_4x5(
        badge_text="NOT JUST SPORTS — COWORKERS, TEACHERS, BAND & CLUBS!",
        title_text="18 AWARD & HUMOR THEMES",
        subtitle_text="OFFICE GAG GIFTS  •  ROBOTICS  •  BAKING  •  BAND",
        cards=[
            (Image.open(HC_DIR / "MakerWorld_Renders" / "19_MW_Sheet1_Office_Humor_2x2.png").convert("RGB"), "'SURVIVED THAT MEETING' & HUMOR", GOLD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "20_MW_Sheet2_Workplace_Awards_2x2.png").convert("RGB"), "EMPLOYEE MVP • SALES • IT • SAFETY", EMERALD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "21_MW_Sheet3_STEM_Baking_Gaming_2x2.png").convert("RGB"), "SCIENCE • BAKING • ROBOTICS • GAMING", EMERALD),
            (Image.open(HC_DIR / "MakerWorld_Renders" / "22_MW_Sheet4_Band_And_Theater_2x2.png").convert("RGB"), "MARCHING BAND • MUSICAL • THEATER", GOLD),
        ],
        bottom_pills=["40 BUILT-IN 3D EMBLEMS IN ONE CUSTOMIZER!"],
    )
    p5 = out_dir / "05_IG_Office_Clubs_And_Band_Medallions_4x5_1440x1800.jpg"
    s5.save(p5, "JPEG", quality=95, subsampling=0)

    # 06 CTA End-Card (Uses IP-safe generic 8-word stack + medallion kit so paid ads stay 100% trademark-clean!)
    s6 = build_makerworld_cta_endcard_4x5(
        hero_im=cad_trio,
        model_short_title="Custom Hype Chain & 40-Medallion Maker",
        mw_status_badge="FREE ON @CosplayDad3D",
        comment_keyword="CHAIN",
        bullet_highlights=["40 BUILT-IN EMBLEMS", "ZERO SUPPORTS"],
        hero_focus=(0.50, 0.50),
    )
    p6 = out_dir / "06_IG_MakerWorld_CTA_EndCard_4x5_1440x1800.jpg"
    s6.save(p6, "JPEG", quality=95, subsampling=0)

    slides = [p1a, p1b, p2, p3, p4, p5, p6]
    write_per_model_ig_docx(
        out_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
        campaign_title="Custom Hype Chain & 40-Theme Medallion Studio",
        mw_direct_url=MW_PROFILE_URL,
        mw_is_live=False,
        comment_keyword="CHAIN",
        slide_filenames=[p.name for p in slides],
        organic_caption=(
            "Print custom team Dugout Hype Chains, Tailgate Necklaces, or hilarious 'Survived That Meeting' Office Awards "
            "right on your Bambu Lab printer — 100% FREE on MakerWorld! ⛓️🏆🔥\n\n"
            "My parametric Hype Chain & Medallion Studio on @CosplayDad3D lets you customize everything in your browser:\n"
            "• Type up to 10 custom words/numbers on snap-together chain links (GOAT, ALL STAR, DINGER, MVP, #07)\n"
            "• Pick from 40 built-in 3D centerpiece emblems (Baseball, Football, Soccer, Hoops, Cheer, Hockey, BBQ Grill Master, "
            "Cornhole, Office Humor, Robotics, Marching Band & more!)\n"
            "• Auto-plates for A1 Mini (180mm), P1S/X1C/P2S (256mm) & H2D (340mm) with ZERO supports!\n\n"
            "👇 Comment CHAIN and I'll DM you the direct MakerWorld Customizer link — or tap the link in my bio (@CosplayDad3D)!\n\n"
            "#hypechain #turnoverchain #bambulab #3dprinting #travelbaseball #youthsports #tailgating #makerworld #amsmulticolor #cosplaydad3d"
        ),
        paid_ad_primary_texts=[
            (
                "Sports Parents, Coaches & Bambu AMS Owners — HUGE Viral Potential!",
                "Own a 3D printer? Print custom Player-of-the-Game Hype Chains for your kid's team, tailgate crew, or office "
                "for pennies in filament! ⛓️🏆\n\n"
                "Click 'Learn More' to open my FREE Parametric Hype Chain & 40-Emblem Medallion Maker on MakerWorld. Type any "
                "team name, player number, or slang on the chain links — prints flat with ZERO supports on A1 Mini, P1S, X1C & H2D!",
            ),
        ],
        paid_ad_headlines=[
            "Print Custom Team Hype Chains!",
            "Free 3D Hype Chain Customizer",
            "40 Sports & Funny Award Chains",
        ],
        audience_blueprint=[
            ("Campaign Objective: ", "Traffic -> Landing Page Views / Link Clicks ($5/day test in Meta Ads Manager on PC)."),
            ("WHY THIS AUDIENCE IS DIFFERENT FROM WARGAMING: ", "Do NOT mix Hype Chain ads into your Tabletop Wargaming ad set! Run this in its own Ad Set targeting Sports Parents / Coaches / Tailgaters / Teachers WHO ALSO match 3D Printing."),
            ("Interest Layer 1 (Sports / Youth Teams / Gifts): ", "Little League Baseball, Youth sports, Softball, College football, Tailgate party, Coaching, or Funny gifts."),
            ("AND Must Also Match (3D Printer Owners): ", "3D printing, Bambu Lab, STL (file format), or 3D modeling."),
        ],
        specific_flags=[
            ("CRITICAL PAID AD TRADEMARK FLAG (01a/03 vs 01b!): ", "For Organic posts, using 01a + 02 + 03 + 04 + 05 + 06 (showing your orange/blue 'GATORS' & 'BRAVES' fan print) is awesome. For PAID Meta Ads, select ONLY 01b + 02 + 04 + 05 + 06 (omitting 01a and 03) so 100% of slides feature generic 'ALL-STAR CHAMPS / PLAYOFF BEAST / GOAT / MVP' words and zero NCAA/MLB team names can trigger automated ad review!"),
            ("FLAG #2 — PUBLISH ON MAKERWORLD FIRST: ", "Publish Hype_Chain_Bail/MakerWorld_Ready/ on MakerWorld first and paste its live /en/models/XXXXXXX URL into your ad before launching paid spend!"),
            ("FLAG #3 — VIRAL REEL OPPORTUNITY: ", "A 10-second 9:16 video of you snapping 3 word links together ('CLICK!') and hanging the chunky chain around someone's neck will crush static ads 5-to-1 with travel-baseball & youth-sports parents!"),
        ],
    )
    return slides


def main() -> None:
    build_pack_01_bases()
    build_pack_02_trays()
    build_pack_03_converters()
    build_pack_04_plinths()
    build_pack_05_full_suite_bundle()
    build_pack_06_hype_chain()
    print("ALL 6 Instagram_Ready/ campaign folders built successfully!")


if __name__ == "__main__":
    main()
