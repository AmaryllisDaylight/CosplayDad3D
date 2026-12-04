#!/usr/bin/env python3
r"""
Complete `makerworld_ready` Package Builder for `02_Parametric_Movement_Trays`
==============================================================================
Follows every rule in `c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`:
  1. Builds ONE single flat, sequentially numbered `02_Parametric_Movement_Trays/MakerWorld_Ready/` folder:
     - `00_MAKERWORLD_UPLOAD_ANSWERS.docx`              (complete step-by-step IP-safe Word upload guide)
     - `01_Cover_Web_4x3_2400x1800.jpg`                 (4:3 Desktop Cover on retouched 24MP real print pair)
     - `02_Cover_App_3x4_1800x2400.jpg`                 (3:4 Bambu Handy App Cover zoomed tightly — zero empty gap)
     - `03_RealLife_1_DualTrays_HeroAngle_4x3.jpg`      (Clean retouched real print View 1 — NO text/lines)
     - `04_RealLife_2_Macro_Pockets_And_Notches_4x3.jpg`(Clean retouched real print View 2 — NO text/lines)
     - `05_RealLife_3_BuildPlate_4x3.jpg`               (Clean retouched PEI build plate View 3 — NO text/lines + Step 3 Profile Cover)
     - `06_Gallery_1_Feature_Callouts_4x3.jpg`          (Radial non-crossing feature callouts on retouched real print)
     - `07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg`   (Real print on Textured PEI plate w/ Multi-Plate + Matching Bases banner)
     - `08_Gallery_3_Alt_Showcase_4x3.jpg`              (Angled dual-tray real print w/ formation & rim pills)
     - `09_Gallery_4_CAD_4Style_Grid_4x3.jpg`           (Formatted 2x2 Cycles showcase grid)
     - `10_Gallery_5_CAD_Spaced_Coherency_4x3.jpg`      (Formatted Spaced / Coherency tray CAD render)
     - `11_Gallery_6_CAD_OpenBack_SlideIn_4x3.jpg`      (Formatted Open-Back Rank-and-File U-Tray CAD render)
     - `12_Gallery_7_CAD_Underside_Magnets_4x3.jpg`     (Formatted Underside Slot + Corner Case Magnets CAD render)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

TRAY_DIR = Path(
    r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\02_Parametric_Movement_Trays"
)
READY_DIR = TRAY_DIR / "MakerWorld_Ready"
CAD_IMAGES_DIR = TRAY_DIR / "images"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

BANNED_TRADEMARKS = {
    "warhammer",
    "warhammer 40k",
    "40k",
    "age of sigmar",
    "aos",
    "citadel",
    "space marine",
    "kill team",
    "the old world",
    "necromunda",
    "horus heresy",
    "dnd",
    "dungeons and dragons",
    "battletech",
    "games workshop",
}


def load_din_font(size: int, weight: int = 700, width: int = 85) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def retouch_dark_stage_photo(
    src_path: Path,
    horizon_frac: float = 0.30,
    top_rgb: tuple[int, int, int] = (15, 19, 25),
    teal_glow: float = 0.18,
    highlight_pull: float = 0.05,
) -> Image.Image:
    """
    Studio retouch with ZERO halo rings around printed trays:
      - Inpaints lint/dust specks strictly outside a morphological protective mask (`prot_lint`).
      - Uses continuous sub-pixel luminance curves (ZERO spatial dilation) for cloth & PLA grading!
    """
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w0, h0 = raw.size
    scale = min(1.0, 3200.0 / max(w0, h0))
    if scale < 1.0:
        raw = raw.resize((int(round(w0 * scale)), int(round(h0 * scale))), Image.Resampling.LANCZOS)

    arr = np.asarray(raw, dtype=np.float32).copy()
    h, w, _ = arr.shape
    r0, g0, b0 = arr[..., 0], arr[..., 1], arr[..., 2]
    lum0 = 0.299 * r0 + 0.587 * g0 + 0.114 * b0

    yy_idx = np.arange(h)[:, None]
    xx_idx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    # Strictly grey/white PLA (`lum0 > 90` and low teal cast `b0 - r0 < 18` inside central print region)
    # so bright teal curtain in upper-left or right tabletop crumbs NEVER enter `prot_lint`!
    seed_part = (
        (lum0 > 92.0)
        & ((b0 - r0) < 18.0)
        & (yy_idx > int(h * 0.30))
        & (yy_idx < int(h * 0.80))
        & (xx_idx > 0.11)
        & (xx_idx < 0.87)
    )
    m_im = Image.fromarray((seed_part.astype(np.uint8) * 255))
    ds = m_im.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
    ds = ds.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(7))
    prot_lint = np.asarray(ds.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) > 45.0

    # 1. Bright lint, dust & crumb removal strictly on dark cloth (`~prot_lint`) — signed positive spikes ONLY
    #    so normal dark cloth texture is 100% preserved with ZERO texture-blur ring!
    small_med = (
        raw.resize((max(1, w // 5), max(1, h // 5)), Image.Resampling.BILINEAR)
        .filter(ImageFilter.MedianFilter(9))
        .resize((w, h), Image.Resampling.BILINEAR)
    )
    med_arr = np.asarray(small_med, dtype=np.float32)
    bright_spike = (arr - med_arr).max(axis=2)
    lint_mask = (~prot_lint) & (bright_spike > 13.5)
    lint_im = (
        Image.fromarray((lint_mask.astype(np.uint8) * 255))
        .filter(ImageFilter.MaxFilter(7))
        .filter(ImageFilter.GaussianBlur(1.8))
    )
    lint_w = (np.asarray(lint_im, dtype=np.float32) / 255.0)[..., None] * (~prot_lint)[..., None].astype(np.float32)
    arr = arr * (1.0 - lint_w) + med_arr * lint_w

    # 2. Sub-pixel ZERO-HALO tone & white-balance grading (purely luminance/chroma driven!)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    cloth_t = np.clip((84.0 - lum) / 30.0, 0.0, 1.0)
    cloth_mean = 0.30 * r + 0.50 * g + 0.20 * b
    arr[..., 0] = r * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.77 + 1.5) * (0.55 * cloth_t)
    arr[..., 1] = g * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.81 + 2.0) * (0.55 * cloth_t)
    arr[..., 2] = b * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.88 + 3.5) * (0.55 * cloth_t)

    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Neutralize warm indoor yellow cast on grey PLA (`lum > 88`) with gentle highlight roll-off
    pla_w = np.clip((lum - 88.0) / 26.0, 0.0, 1.0)
    neutral_val = (0.30 * r + 0.53 * g + 0.17 * b) * (
        1.0 - highlight_pull * np.clip((lum - 175.0) / 80.0, 0.0, 1.0)
    )
    arr[..., 0] = r * (1.0 - 0.84 * pla_w) + (neutral_val * 0.985) * (0.84 * pla_w)
    arr[..., 1] = g * (1.0 - 0.84 * pla_w) + (neutral_val * 1.000) * (0.84 * pla_w)
    arr[..., 2] = b * (1.0 - 0.84 * pla_w) + (neutral_val * 1.024) * (0.84 * pla_w)

    # 3. Seamless studio backdrop horizon fade above the trays
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    prot_soft = (
        np.asarray(
            Image.fromarray((prot_lint.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(15)),
            dtype=np.float32,
        )
        / 255.0
    )
    t_bg = np.clip((horizon_frac + 0.14 - yy) / 0.20, 0.0, 1.0)
    t_bg = (t_bg * t_bg * (3.0 - 2.0 * t_bg)) * (1.0 - prot_soft)

    bg = np.zeros_like(arr)
    radial = np.exp(-(xx * xx * 0.85 + ((yy - horizon_frac * 0.65) / 0.36) ** 2))
    bg[..., 0] = top_rgb[0] + 8.0 * radial
    bg[..., 1] = top_rgb[1] + (12.0 + 22.0 * teal_glow) * radial
    bg[..., 2] = top_rgb[2] + (16.0 + 28.0 * teal_glow) * radial

    arr = arr * (1.0 - t_bg[..., None]) + bg * t_bg[..., None]

    # Subtle bottom-edge vignette
    t_bot = (np.clip((yy - 0.87) / 0.13, 0.0, 1.0) ** 1.6) * (1.0 - prot_soft)
    arr = arr * (1.0 - 0.34 * t_bot[..., None])

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.07)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=44, threshold=3))
    return out


def retouch_pei_plate_photo(src_path: Path) -> Image.Image:
    """Clean color & crisp micro-contrast for real prints on the Bambu Gold Textured PEI build plate."""
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w0, h0 = raw.size
    scale = min(1.0, 3200.0 / max(w0, h0))
    if scale < 1.0:
        raw = raw.resize((int(round(w0 * scale)), int(round(h0 * scale))), Image.Resampling.LANCZOS)
    out = ImageEnhance.Contrast(raw).enhance(1.08)
    out = ImageEnhance.Color(out).enhance(1.04)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=42, threshold=3))
    return out


def crop_to_aspect_smart(
    im: Image.Image,
    target_w: int,
    target_h: int,
    focus_xy: tuple[float, float] = (0.50, 0.54),
    zoom: float = 1.0,
    pad_side_rgb: tuple[int, int, int] | None = None,
    pad_width_mult: float = 1.12,
    top_pad_rgb: tuple[int, int, int] | None = None,
    top_pad_frac: float = 0.24,
) -> Image.Image:
    work = im
    if top_pad_rgb is not None:
        pad_h = int(round(work.height * top_pad_frac))
        ext = Image.new("RGB", (work.width, work.height + pad_h), top_pad_rgb)
        ext.paste(work, (0, pad_h))
        focus_xy = (focus_xy[0], (focus_xy[1] * work.height + pad_h) / ext.height)
        work = ext

    if pad_side_rgb is not None:
        w_in, h_in = work.size
        need_w = int(round(w_in * pad_width_mult))
        if need_w > w_in:
            pad_x = (need_w - w_in) // 2
            arr_in = np.asarray(work, dtype=np.float32)
            left_col = np.median(arr_in[:, :14, :], axis=1, keepdims=True)
            right_col = np.median(arr_in[:, -14:, :], axis=1, keepdims=True)
            ext_arr = np.zeros((h_in, w_in + 2 * pad_x, 3), dtype=np.float32)
            ext_arr[:, pad_x : pad_x + w_in, :] = arr_in
            bg_v = np.array(pad_side_rgb, dtype=np.float32)[None, None, :]
            t_l = (np.linspace(0.0, 1.0, pad_x, dtype=np.float32)[None, :, None]) ** 1.6
            t_r = (np.linspace(1.0, 0.0, pad_x, dtype=np.float32)[None, :, None]) ** 1.6
            ext_arr[:, :pad_x, :] = bg_v * (1.0 - t_l) + left_col * t_l
            ext_arr[:, pad_x + w_in :, :] = bg_v * (1.0 - t_r) + right_col * t_r
            for k in range(20):
                a = k / 20.0
                ext_arr[:, pad_x + k, :] = left_col[:, 0, :] * (1.0 - a) + arr_in[:, k, :] * a
                ext_arr[:, pad_x + w_in - 1 - k, :] = right_col[:, 0, :] * (1.0 - a) + arr_in[:, w_in - 1 - k, :] * a
            focus_xy = ((focus_xy[0] * w_in + pad_x) / (w_in + 2 * pad_x), focus_xy[1])
            work = Image.fromarray(np.clip(ext_arr, 0, 255).astype(np.uint8))

    w, h = work.size
    target_ratio = target_w / target_h
    src_ratio = w / h

    if src_ratio > target_ratio:
        crop_h = h / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w / zoom
        crop_h = crop_w / target_ratio

    cx = focus_xy[0] * w
    cy = focus_xy[1] * h
    x0 = int(round(np.clip(cx - crop_w / 2, 0, w - crop_w)))
    y0 = int(round(np.clip(cy - crop_h / 2, 0, h - crop_h)))
    cropped = work.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h))))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def apply_top_text_scrim(im: Image.Image, scrim_height_frac: float = 0.35, opacity: float = 0.90) -> Image.Image:
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32).copy()
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((scrim_height_frac - yy) / (scrim_height_frac * 0.56), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[13.0, 16.0, 22.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_mw_hero_header(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    subtitle_text: str,
    bottom_pills: list[str] | None = None,
    y_top_frac: float | None = None,
) -> Image.Image:
    canvas = im.convert("RGBA")
    w, h = canvas.size
    is_portrait = h > w

    badge_sz = 42 if not is_portrait else 40
    title_sz = 148 if not is_portrait else 132
    sub_sz = 68 if not is_portrait else 58

    f_badge = load_din_font(badge_sz, weight=700, width=85)
    f_title = load_din_font(title_sz, weight=700, width=84)
    f_sub = load_din_font(sub_sz, weight=700, width=84)

    while True:
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= w * 0.90 or title_sz <= 68:
            break
        title_sz -= 3
        f_title = load_din_font(title_sz, weight=700, width=84)

    while True:
        sb = f_sub.getbbox(subtitle_text)
        if (sb[2] - sb[0]) <= w * 0.90 or sub_sz <= 38:
            break
        sub_sz -= 2
        f_sub = load_din_font(sub_sz, weight=700, width=84)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y_top = int(h * (y_top_frac if y_top_frac is not None else (0.048 if not is_portrait else 0.064)))

    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(badge_sz * 0.70), int(badge_sz * 0.32)
    pill_w, pill_h = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pill_w) // 2
    py0 = y_top

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    sd.rounded_rectangle([px0, py0 + 6, px0 + pill_w, py0 + pill_h + 6], radius=pill_h // 2, fill=(0, 0, 0, 155))

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = py0 + pill_h + int(h * (0.020 if not is_portrait else 0.018)) - tb[1]
    sd.text((tx, ty + 8), title_text, font=f_title, fill=(0, 0, 0, 190))

    sb = f_sub.getbbox(subtitle_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * (0.018 if not is_portrait else 0.016)) - sb[1]
    sd.text((sx, sy + 6), subtitle_text, font=f_sub, fill=(0, 0, 0, 175))

    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh_layer)

    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=pill_h // 2, fill=(20, 202, 118, 255))
    od.text((px0 + pad_x - bb[0], py0 + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), subtitle_text, font=f_sub, fill=(232, 179, 86, 255))

    if bottom_pills:
        p_sz = 33 if not is_portrait else 29
        f_p = load_din_font(p_sz, weight=700, width=86)
        boxes = []
        gap = 18 if not is_portrait else 12
        px_pad, py_pad = (24, 12) if not is_portrait else (18, 10)
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            boxes.append((txt, b, (b[2] - b[0]) + 2 * px_pad, (b[3] - b[1]) + 2 * py_pad))
        total_w = sum(x[2] for x in boxes) + gap * (len(boxes) - 1)
        cur_x = (w - total_w) // 2
        by0 = int(h * 0.946) - boxes[0][3]
        for txt, b, box_w, box_h in boxes:
            od.rounded_rectangle(
                [cur_x, by0, cur_x + box_w, by0 + box_h],
                radius=box_h // 2,
                fill=(13, 18, 25, 240),
                outline=(232, 179, 86, 205),
                width=3,
            )
            od.text((cur_x + px_pad - b[0], by0 + py_pad - b[1]), txt, font=f_p, fill=(246, 249, 255, 255))
            cur_x += box_w + gap

    canvas = Image.alpha_composite(canvas, overlay)
    return canvas.convert("RGB")


def build_feature_callout_slide(retouched_4708: Image.Image) -> Image.Image:
    """
    Uses `r_4708` (24MP real print of BOTH trays — Staggered Contoured + Sleek Grid — centered
    with generous dark margins) so all 5 radial callouts route outward with ZERO crossing lines!
    """
    target_w, target_h = 2400, 1800
    w_src, h_src = retouched_4708.size

    target_ratio = target_w / target_h
    src_ratio = w_src / h_src
    zoom = 1.08
    focus_xy = (0.495, 0.530)

    if src_ratio > target_ratio:
        crop_h = h_src / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w_src / zoom
        crop_h = crop_w / target_ratio

    x0 = int(round(np.clip(focus_xy[0] * w_src - crop_w / 2, 0, w_src - crop_w)))
    y0 = int(round(np.clip(focus_xy[1] * h_src - crop_h / 2, 0, h_src - crop_h)))
    cropped = retouched_4708.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h)))).resize(
        (target_w, target_h), Image.Resampling.LANCZOS
    )
    cropped = apply_top_text_scrim(cropped, scrim_height_frac=0.23, opacity=0.93)

    def map_pt(u_orig: float, v_orig: float) -> tuple[int, int]:
        px = u_orig * w_src
        py = v_orig * h_src
        tx = int(round((px - x0) / crop_w * target_w))
        ty = int(round((py - y0) / crop_h * target_h))
        return tx, ty

    canvas = cropped.convert("RGBA")
    line_layer = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_h = load_din_font(90, weight=700, width=85)
    f_s = load_din_font(42, weight=700, width=86)
    h_txt = "PARAMETRIC MOVEMENT TRAY ANATOMY"
    s_txt = "CUSTOMIZE EVERY DIMENSION & FORMATION IN MAKERWORLD"
    hb = f_h.getbbox(h_txt)
    sb = f_s.getbbox(s_txt)
    pd.text(
        ((target_w - (hb[2] - hb[0])) // 2 - hb[0], int(target_h * 0.038) - hb[1]),
        h_txt,
        font=f_h,
        fill=(250, 252, 255, 255),
    )
    pd.text(
        ((target_w - (sb[2] - sb[0])) // 2 - sb[0], int(target_h * 0.102) - sb[1]),
        s_txt,
        font=f_s,
        fill=(20, 202, 118, 255),
    )

    emerald = (20, 202, 118, 255)
    gold = (232, 179, 86, 255)

    # Strictly radially outward, non-crossing callouts verified on grid_IMG_4708.jpg:
    callouts = [
        ((0.312, 0.452), (0.25, 0.210), "STAGGERED HONEYCOMB + SCALLOPED HULL", gold),
        ((0.628, 0.416), (0.74, 0.210), "FINGER CUTOUTS OR OPEN-BACK U-TRAY", emerald),
        ((0.232, 0.562), (0.21, 0.865), "15–170mm ROUND, OVAL, SQUARE & RECT", gold),
        ((0.468, 0.632), (0.51, 0.935), "OPTIONAL SLOT + 4 CORNER CASE MAGNETS", emerald),
        ((0.785, 0.575), (0.81, 0.865), "10° BEVELED SLEEK RIM • +0.4mm FIT", gold),
    ]

    f_lbl = load_din_font(33, weight=700, width=85)
    for (u_t, v_t), (ax_f, ay_f), txt, col in callouts:
        tx, ty = map_pt(u_t, v_t)
        ax, ay = int(ax_f * target_w), int(ay_f * target_h)
        b = f_lbl.getbbox(txt)
        bw, bh = (b[2] - b[0]) + 36, (b[3] - b[1]) + 22
        bx0 = int(np.clip(ax - bw // 2, 26, target_w - bw - 26))
        by0 = int(np.clip(ay - bh // 2, 24, target_h - bh - 24))
        bcx, bcy = bx0 + bw // 2, by0 + bh // 2

        elbow_y = bcy + int((ty - bcy) * 0.52)
        pts = [(bcx, bcy), (bcx, elbow_y), (tx, ty)]
        ld.line(pts, fill=(8, 10, 14, 220), width=9, joint="curve")
        ld.line(pts, fill=col, width=4, joint="curve")
        ld.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=(10, 13, 18, 238), outline=col, width=4)
        ld.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(255, 255, 255, 255))

        pd.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=12, fill=(13, 17, 23, 246), outline=col, width=3)
        pd.text((bx0 + 18 - b[0], by0 + 11 - b[1]), txt, font=f_lbl, fill=(248, 250, 255, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def format_cad_render_4x3(
    src_png: Path,
    bottom_pill_text: str | None = None,
    top_pill_text: str | None = None,
) -> Image.Image:
    W, H = 2400, 1800
    im = Image.open(src_png).convert("RGB")
    im = crop_to_aspect_smart(im, W, H, focus_xy=(0.50, 0.50), zoom=1.0)
    rgba = im.convert("RGBA")
    d = ImageDraw.Draw(rgba)

    if top_pill_text:
        f_top = load_din_font(38, weight=700, width=85)
        tb = f_top.getbbox(top_pill_text)
        pw, ph = (tb[2] - tb[0]) + 48, (tb[3] - tb[1]) + 24
        px0, py0 = (W - pw) // 2, int(H * 0.038)
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(20, 202, 118, 255))
        d.text((px0 + 24 - tb[0], py0 + 12 - tb[1]), top_pill_text, font=f_top, fill=(7, 24, 15, 255))

    if bottom_pill_text:
        f_bot = load_din_font(35, weight=700, width=85)
        bb = f_bot.getbbox(bottom_pill_text)
        bw, bh = (bb[2] - bb[0]) + 48, (bb[3] - bb[1]) + 22
        bx0, by0 = (W - bw) // 2, int(H * 0.934)
        d.rounded_rectangle(
            [bx0, by0, bx0 + bw, by0 + bh],
            radius=bh // 2,
            fill=(11, 15, 22, 240),
            outline=(232, 179, 86, 225),
            width=3,
        )
        d.text((bx0 + 24 - bb[0], by0 + 11 - bb[1]), bottom_pill_text, font=f_bot, fill=(248, 250, 255, 255))

    return rgba.convert("RGB")


def generate_word_document(docx_path: Path) -> None:
    """Generates `00_MAKERWORLD_UPLOAD_ANSWERS.docx` per Section 4 of `MAKERWORLD_READY_PLAYBOOK.md`."""
    titles = [
        "Parametric Wargaming Movement Trays (15-170mm)",
        "Customizable Miniature Movement Trays & Bases",
        "Universal Wargame Movement Trays - Parametric",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
        for banned in BANNED_TRADEMARKS:
            assert banned not in t.lower(), f"Banned trademark '{banned}' in title: {t}"

    profile_names = [
        ("Wargame Sampler (Grid + Staggered) - 0 Supports", "02_movement_trays_wargame_sampler.3mf"),
        ("32mm Round 5x2 Squad Grid Tray - Zero Supports", "02_movement_tray_32mm_round_5x2_grid.3mf"),
        ("32mm Round 5x2 Staggered Skirmish Tray - PEI", "02_parametric_movement_trays_5x2_staggered.3mf"),
    ]
    for pname, _ in profile_names:
        assert len(pname) <= 50, f"Profile name exceeds 50 chars ({len(pname)}): {pname}"

    tags_list = [
        "movement tray",
        "wargaming",
        "wargame",
        "tabletop",
        "tabletop gaming",
        "miniatures",
        "miniature base",
        "skirmish",
        "grimdark",
        "fantasy wargame",
        "scifi wargame",
        "rank and flank",
        "regiment tray",
        "squad tray",
        "formation tray",
        "ttrpg",
        "rpg",
        "28mm",
        "32mm",
        "25mm",
        "40mm",
        "cavalry base",
        "oval base",
        "square base",
        "round base",
        "magnetic tray",
        "magnet base",
        "coherency",
        "parametric",
        "customizable",
        "openscad",
        "no supports",
        "support free",
        "wargaming terrain",
        "miniature storage",
        "army transport",
        "board game",
        "bambulab",
    ]
    assert len(tags_list) <= 50, f"Too many tags: {len(tags_list)}"
    for tg in tags_list:
        for banned in BANNED_TRADEMARKS:
            assert banned != tg.lower() and banned not in tg.lower(), f"Banned tag detected: {tg}"

    doc = docx.Document()
    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Calibri"
    style_norm.font.size = Pt(11)

    h0 = doc.add_heading(
        "MakerWorld Step-by-Step Upload Answers — 02 Parametric Wargaming Movement Trays",
        level=1,
    )
    h0.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Everything you need to publish Part 02 of the Universal Tabletop Suite is organized in this single "
        "MakerWorld_Ready/ folder in exact top-to-bottom MakerWorld screen order."
    ).bold = True

    # --- SECTION 1 ---
    doc.add_heading("Section 1 — Step 1: Raw Model Files & Parametric Customizer Setup", level=2)
    b1 = [
        ("Model Type Radio Button: ", "Original"),
        (
            "Primary Parametric File to Drag In: ",
            r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\02_Parametric_Movement_Trays\02_parametric_movement_trays.scad",
        ),
        (
            "1-Line File Note (next to .scad): ",
            "Click 'Customize' to generate Grid, Staggered, or Spaced movement trays (+ optional matching bases!) from 15-170mm.",
        ),
        (
            "CRITICAL — 'Open Source' Checkbox: ",
            "UNCHECK 'Open Source'! Unchecking Open Source STILL activates MakerWorld's green 'Customize' button for all users "
            "(earning full downloads, boosts & Exclusive points) while blocking scrapers from downloading your raw .scad source code.",
        ),
        (
            "Optional Example .STL Files (in ../stls/ if desired): ",
            "01_round_32mm_grid_5x2.stl, 02_round_32mm_staggered_contoured.stl, 03_square_25mm_open_back_bay.stl, "
            "04_square_20mm_spaced_coherency.stl, 05_underside_slot_corner_magnets.stl",
        ),
        ("* Does this model include a Laser & Cut model?: ", "No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 2 ---
    doc.add_heading("Section 2 — Step 2: Exact Image Upload Map (MakerWorld_Ready/)", level=2)
    img_map = [
        ("* Web/App cover 4:3 (2400x1800): ", "01_Cover_Web_4x3_2400x1800.jpg"),
        ("App cover 3:4 (1800x2400 Bambu Handy): ", "02_Cover_App_3x4_1800x2400.jpg"),
        (
            "* Real life photos (Upload 03_, 04_, 05_ — 3 pure un-annotated photos, ZERO text/lines!): ",
            "03_RealLife_1_DualTrays_HeroAngle_4x3.jpg, 04_RealLife_2_Macro_Pockets_And_Notches_4x3.jpg, "
            "05_RealLife_3_BuildPlate_4x3.jpg",
        ),
        (
            "Model Pictures (Public Swipe Carousel — Drag-select 06_ through 12_ + 03_ & 04_ = 9 crisp slides!): ",
            "06_Gallery_1_Feature_Callouts_4x3.jpg, 07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg, "
            "08_Gallery_3_Alt_Showcase_4x3.jpg, 09_Gallery_4_CAD_4Style_Grid_4x3.jpg, "
            "10_Gallery_5_CAD_Spaced_Coherency_4x3.jpg, 11_Gallery_6_CAD_OpenBack_SlideIn_4x3.jpg, "
            "12_Gallery_7_CAD_Underside_Magnets_4x3.jpg (plus 03_ and 04_)",
        ),
    ]
    for k, v in img_map:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 3 ---
    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags & License", level=2)
    p_nm = doc.add_paragraph()
    p_nm.add_run("* Model Name Options (Strictly <= 50 Characters — Pick One):").bold = True
    for t in titles:
        pt = doc.add_paragraph(style="List Number")
        pt.add_run(t).bold = True
        pt.add_run(f"   [{len(t)}/50 chars]")

    cat_items = [
        ("* Category: ", "Toys & Games > Miniatures  (or Toys & Games > Board Games)"),
        (
            f"Tags (100% IP-Safe — Zero GW/Citadel/WotC Trademarks, {len(tags_list)}/50 tags): ",
            ", ".join(tags_list),
        ),
        ("* License Question 1 (Allow adaptations to be shared?): ", "No"),
        ("* License Question 2 (Allow commercial uses?): ", "No"),
        ("* License Question 3 (Allow sharing/redistributing?): ", "No"),
        (
            "* License Question 4 (Supported ONLY through Bambu Handy?): ",
            "No   <-- CRITICAL: Must be 'No' so Web Customizer & PC Bambu Studio users can download .3mf files!",
        ),
        ("Resulting License: ", "Standard Digital File License"),
        ("* Visibility: ", "Public"),
        (
            "Exclusive Model Program Tip: ",
            "Toggle ON 'Join the Exclusive Model Program' for +10%-25% bonus points & cash rewards "
            "(requires Standard Digital File License + Open Source unchecked + exclusive to MakerWorld).",
        ),
    ]
    for k, v in cat_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 4: RICH-TEXT DESCRIPTION ---
    doc.add_heading("Section 4 — Ready-to-Paste Rich-Text Description & 'Boost Me' Copy", level=2)
    p_note = doc.add_paragraph()
    p_note.add_run(
        "Copy everything between --- START COPY --- and --- END COPY --- directly into MakerWorld's Description editor "
        "(all headings, bold bullets, and the formation reference table paste cleanly!):"
    ).italic = True

    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Parametric Tabletop Movement Trays Generator (15–170 mm + Optional Matching Bases!)", level=2)
    p_lead = doc.add_paragraph("Click the green ")
    p_lead.add_run("Customize").bold = True
    p_lead.add_run(
        " button above to generate custom squad, skirmish, cavalry, or rank-and-flank movement trays for any miniature "
        "wargame or tabletop RPG — automatically plated for your exact Bambu Lab build plate with "
    )
    p_lead.add_run("ZERO supports required!").bold = True

    doc.add_heading("⚔️ Key Built-In Wargaming Features", level=3)
    feats = [
        (
            "4 Base Shapes & 12 Instant Size Presets (15–170 mm): ",
            "Supports Round, Oval, Square, and Rectangle bases via quick presets (20mm, 25mm, 25.4mm 1-inch RPG, "
            "28.5mm, 30mm, 32mm, 40mm, 50mm, 60x35mm Oval, 75x42mm Oval, 25x50mm & 30x60mm Cavalry) or exact 0.1 mm sliders.",
        ),
        (
            "3 Tactical Formation Modes (1x1 up to 10x12): ",
            "Switch between crisp Grid (Rows x Columns), tight Staggered Skirmish Honeycomb (including optional N / N-1 "
            "alternating ranks like 5-4-5), or Spaced / Coherency Mode (e.g., space 20mm bases to exact 25mm centers!).",
        ),
        (
            "3 Rim Access Styles & 2 Outer Silhouettes: ",
            "Choose Full Retaining Rim, Open-Back Slide-In U-Tray (set divider gap to 0 mm for flush rank-and-file regiment bays!), "
            "or Finger Cutouts for effortless miniature grab access — paired with either a Sleek Beveled Hull or Form-Fitting Scalloped Perimeter.",
        ),
        (
            "Underside Slot Magnets & 4-Corner Case Magnet Lugs: ",
            "Toggle centered magnet pockets under every miniature slot (auto-thickens floor safely so magnets never poke through!) "
            "plus 4 corner transport lugs for steel carry cases (5x1, 6x1, 5x2, 6x2, 8x2, 10x2 mm, or custom).",
        ),
        (
            "Native Multi-Plate .3MF + Auto Matching Bases: ",
            "Select your printer bed (A1 Mini 180mm, Standard 220mm, P1S/P2S/X1C/A1 256mm, or H2D/H2S 340x320mm) to generate "
            "up to 4 trays across overflow plates — and toggle 'include_matching_bases' to auto-generate matching beveled bases "
            "upside-down on Plate 2+ for a Textured PEI top finish!",
        ),
    ]
    for k, v in feats:
        pf = doc.add_paragraph(style="List Bullet")
        pf.add_run(k).bold = True
        pf.add_run(v)

    doc.add_heading("📐 Quick Formation & Mode Cheat-Sheet", level=3)
    tbl = doc.add_table(rows=1, cols=3)
    tbl.style = "Table Grid"
    hdr = tbl.rows[0].cells
    hdr[0].text = "Tabletop Use Case"
    hdr[1].text = "Recommended Customizer Settings"
    hdr[2].text = "Why It Works Great"
    for c in hdr:
        for run in c.paragraphs[0].runs:
            run.bold = True

    rows_data = [
        (
            "32mm / 28.5mm Sci-Fi & Grimdark Squads",
            "Round • 5x2 Grid • Sleek Hull • Full Rim • +0.40 mm tolerance",
            "Moves 10-model squads fast with a clean 10-degree beveled tabletop silhouette.",
        ),
        (
            "Compact Skirmish & Melee Clusters",
            "Round • 5x2 Staggered • Contoured Scalloped • Finger Cutouts",
            "Honeycomb 0.866x rank pitch packs bases tightly for base-to-base combat & easy casualty removal.",
        ),
        (
            "Rank-and-Flank Fantasy Regiments",
            "Square/Rect • Grid • Divider Gap = 0.0 mm • Open-Back U-Tray",
            "Creates a flush open regiment bay so ranked blocks slide straight in from the rear.",
        ),
        (
            "Edition-Change Base Spacing (e.g. 20mm -> 25mm)",
            "Square/Round • Spaced / Coherency Mode • Coherency Gap = 5.0 mm",
            "Spaces existing 20mm bases to exact 25mm center-to-center pitch without rebasing your army!",
        ),
        (
            "Magnetized Steel Case Transport",
            "Slot Magnets = ON + Corner Magnets = ON (5x2 mm or 6x2 mm)",
            "Holds minis into the tray AND locks the tray down to steel storage sheets.",
        ),
    ]
    for c0, c1, c2 in rows_data:
        row = tbl.add_row().cells
        row[0].text = c0
        row[0].paragraphs[0].runs[0].bold = True
        row[1].text = c1
        row[2].text = c2

    doc.add_paragraph()
    doc.add_heading("🖨️ Recommended Bambu Studio Print Settings", level=3)
    tips = [
        ("Supports: ", "NONE (100% support-free flat print — even with underside magnet pockets enabled!)."),
        ("Layer Height & Walls: ", "0.20 mm layer height, 3 wall loops, 15% Gyroid or Grid infill."),
        ("Build Plate: ", "Textured PEI Plate in Matte Charcoal, Grey, or Black PLA / PETG."),
        (
            "Part of the 4-Part Universal Tabletop Base & Tray Suite: ",
            "Check my profile for the matching Parametric Universal Miniature Bases (Part 01), Snap-Fit Base Size Converters (Part 03), "
            "and Custom Nameplate Display Plinths & Flight Stands (Part 04)!",
        ),
    ]
    for k, v in tips:
        ptp = doc.add_paragraph(style="List Bullet")
        ptp.add_run(k).bold = True
        ptp.add_run(v)

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Purple 'Boost Me' Toolbar Popup Copy", level=3)
    boost_title = "Moving Full Squads in Seconds? Toss a Boost! 🚀"
    boost_msg = (
        "Thanks for printing! Every Boost helps me keep building free, support-free parametric wargaming tools for the "
        "community. Drop a Make photo of your painted squad in its new tray and let me know if you want any extra base "
        "presets or formation modes added!"
    )
    assert len(boost_title) <= 60
    assert len(boost_msg) <= 500
    pb1 = doc.add_paragraph(style="List Bullet")
    pb1.add_run(f"Boost Title ({len(boost_title)}/60 chars): ").bold = True
    pb1.add_run(boost_title)
    pb2 = doc.add_paragraph(style="List Bullet")
    pb2.add_run(f"Boost Message ({len(boost_msg)}/500 chars): ").bold = True
    pb2.add_run(boost_msg)

    # --- SECTION 5: STEP 3 PRINT PROFILE ---
    doc.add_heading("Section 5 — Step 3 ('Add Print Profile ->') Answers", level=2)
    s3_items = [
        (
            "Primary Sliced .3MF File to Upload: ",
            r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\02_Parametric_Movement_Trays\02_movement_trays_wargame_sampler.3mf  "
            "(OR upload all 3 .3mf files in the folder as separate Print Profiles: "
            "02_movement_trays_wargame_sampler.3mf, 02_movement_tray_32mm_round_5x2_grid.3mf, and "
            "02_parametric_movement_trays_5x2_staggered.3mf!)",
        ),
        (
            "* Print Profile Name Options (<= 50 chars): ",
            " | ".join(f"{pn} [{len(pn)}/50]" for pn, _ in profile_names),
        ),
        (
            "* Print Profile Cover Photo: ",
            r"MakerWorld_Ready\05_RealLife_3_BuildPlate_4x3.jpg",
        ),
        (
            "Print Profile Description: ",
            "Support-free Bambu Lab starter print profile (0.20mm layer height, 3 walls, 15% infill, Textured PEI plate, "
            "ZERO supports). Includes ready-to-print 5x2 squad movement trays with +0.4mm smooth base pocket clearance. "
            "Need a different base size (15-170mm), Square/Oval/Cavalry slots, Open-Back U-Tray, magnet pockets, or "
            "matching miniature bases? Click the green 'Customize' button on the main model page!",
        ),
    ]
    for k, v in s3_items:
        ps = doc.add_paragraph(style="List Bullet")
        ps.add_run(k).bold = True
        ps.add_run(v)

    doc.save(docx_path)


def main() -> None:
    READY_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in READY_DIR.iterdir():
        if old_f.is_file():
            old_f.unlink()

    print("1. Retouching real-world print photos (zero-halo subpixel grading + lint removal)...")
    r_4708 = retouch_dark_stage_photo(
        TRAY_DIR / "IMG_4708.jpg", horizon_frac=0.34, top_rgb=(14, 19, 25), teal_glow=0.18, highlight_pull=0.05
    )
    r_4709 = retouch_dark_stage_photo(
        TRAY_DIR / "IMG_4709.jpg", horizon_frac=0.35, top_rgb=(15, 19, 24), teal_glow=0.16, highlight_pull=0.05
    )
    r_4704 = retouch_dark_stage_photo(
        TRAY_DIR / "IMG_4704.jpg", horizon_frac=0.14, top_rgb=(15, 18, 23), teal_glow=0.06, highlight_pull=0.05
    )
    r_4698 = retouch_pei_plate_photo(TRAY_DIR / "IMG_4698.jpg")

    print("2. Building Covers (01 Web 4:3 & 02 App 3:4)...")
    c_web_bg = crop_to_aspect_smart(r_4708, 2400, 1800, focus_xy=(0.495, 0.515), zoom=1.05)
    c_web_bg = apply_top_text_scrim(c_web_bg, scrim_height_frac=0.35, opacity=0.92)
    c_web = draw_mw_hero_header(
        c_web_bg,
        badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_text="WARGAME MOVEMENT TRAYS",
        subtitle_text="15–170mm  •  GRID, STAGGERED & MAGNETS",
        bottom_pills=["ROUND • OVAL • SQUARE • RECT", "AUTO MATCHING BASES", "MULTI-PLATE .3MF"],
        y_top_frac=0.044,
    )
    c_web.save(READY_DIR / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, subsampling=0)

    c_app_bg = crop_to_aspect_smart(r_4708, 1800, 2400, focus_xy=(0.495, 0.500), zoom=1.34)
    c_app_bg = apply_top_text_scrim(c_app_bg, scrim_height_frac=0.35, opacity=0.93)
    c_app = draw_mw_hero_header(
        c_app_bg,
        badge_text="CUSTOMIZABLE .SCAD",
        title_text="MOVEMENT TRAYS",
        subtitle_text="15–170mm  •  GRID, STAGGERED & MAGNETS",
        bottom_pills=["ROUND • OVAL • SQUARE", "AUTO MATCHING BASES"],
        y_top_frac=0.060,
    )
    c_app.save(READY_DIR / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, subsampling=0)

    print("3. Building 3 Clean Un-Annotated Real-Life Photos (03..05 — ZERO text/lines)...")
    rl1 = crop_to_aspect_smart(r_4708, 2400, 1800, focus_xy=(0.495, 0.545), zoom=1.14)
    rl1.save(READY_DIR / "03_RealLife_1_DualTrays_HeroAngle_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl2 = crop_to_aspect_smart(r_4704, 2400, 1800, focus_xy=(0.50, 0.355), zoom=1.02)
    rl2.save(READY_DIR / "04_RealLife_2_Macro_Pockets_And_Notches_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl3 = crop_to_aspect_smart(r_4698, 2400, 1800, focus_xy=(0.50, 0.36), zoom=1.04)
    rl3.save(READY_DIR / "05_RealLife_3_BuildPlate_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("4. Building Feature Callouts & Annotated Showcase Slides (06..08)...")
    g06 = build_feature_callout_slide(r_4708)
    g06.save(READY_DIR / "06_Gallery_1_Feature_Callouts_4x3.jpg", "JPEG", quality=95, subsampling=0)

    g07_bg = crop_to_aspect_smart(
        r_4698, 2400, 1800, focus_xy=(0.50, 0.28), zoom=1.02, top_pad_rgb=(18, 18, 18), top_pad_frac=0.22
    )
    g07_bg = apply_top_text_scrim(g07_bg, scrim_height_frac=0.39, opacity=0.93)
    g07 = draw_mw_hero_header(
        g07_bg,
        badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS",
        title_text="AUTO MULTI-PLATE .3MF",
        subtitle_text="A1 MINI (180)  •  P1S/X1C/P2S (256)  •  H2D (340)",
        bottom_pills=["1–4 TRAYS PER RUN", "OPTIONAL MATCHING BASES ON PLATE 2+"],
        y_top_frac=0.044,
    )
    g07.save(READY_DIR / "07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg", "JPEG", quality=95, subsampling=0)

    g08_bg = crop_to_aspect_smart(r_4709, 2400, 1800, focus_xy=(0.495, 0.540), zoom=1.04)
    g08_bg = apply_top_text_scrim(g08_bg, scrim_height_frac=0.35, opacity=0.92)
    g08 = draw_mw_hero_header(
        g08_bg,
        badge_text="3 FORMATIONS  •  3 RIM ACCESS MODES",
        title_text="SLEEK HULL OR SCALLOPED",
        subtitle_text="FULL RIM  •  FINGER CUTOUTS  •  OPEN-BACK U-TRAY",
        bottom_pills=["1x1 UP TO 10x12 RANKS", "5-4-5 ALTERNATING ROWS", "COHERENCY SPACING"],
        y_top_frac=0.044,
    )
    g08.save(READY_DIR / "08_Gallery_3_Alt_Showcase_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("5. Formatting Cycles CAD Showcase Renders into MakerWorld_Ready/ (09..12)...")
    cad_specs = [
        (
            "09_Gallery_4_CAD_4Style_Grid_4x3.jpg",
            CAD_IMAGES_DIR / "00_showcase_grid.png",
            "ALL 4 MODES INCLUDED IN ONE CUSTOMIZABLE .SCAD FILE",
            None,
        ),
        (
            "10_Gallery_5_CAD_Spaced_Coherency_4x3.jpg",
            CAD_IMAGES_DIR / "04_square_20mm_spaced_coherency.png",
            "SPACED / COHERENCY FORMATION MODE",
            "SPACE 20mm BASES TO 25mm CENTERS WITHOUT REBASING YOUR ARMY",
        ),
        (
            "11_Gallery_6_CAD_OpenBack_SlideIn_4x3.jpg",
            CAD_IMAGES_DIR / "03_square_25mm_open_back_bay.png",
            "OPEN-BACK SLIDE-IN REGIMENT U-TRAY",
            "SET DIVIDER GAP = 0mm FOR FLUSH RANK-AND-FLANK BAYS",
        ),
        (
            "12_Gallery_7_CAD_Underside_Magnets_4x3.jpg",
            CAD_IMAGES_DIR / "05_underside_slot_corner_magnets.png",
            "UNDERSIDE MAGNET SYSTEM (5x1 TO 10x2mm)",
            "CENTERED SLOT MAGNETS + 4 CORNER STEEL-CASE TRANSPORT LUGS",
        ),
    ]
    for out_name, src_p, top_pill, bot_pill in cad_specs:
        im_cad = format_cad_render_4x3(src_p, bottom_pill_text=bot_pill, top_pill_text=top_pill)
        im_cad.save(READY_DIR / out_name, "JPEG", quality=95, subsampling=0)

    print("6. Generating 00_MAKERWORLD_UPLOAD_ANSWERS.docx...")
    generate_word_document(READY_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    print(f"SUCCESS! Built complete {READY_DIR} package ({len(list(READY_DIR.iterdir()))} files)!")


if __name__ == "__main__":
    main()
