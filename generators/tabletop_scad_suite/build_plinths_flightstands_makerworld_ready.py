#!/usr/bin/env python3
r"""
Complete `makerworld_ready` Package Builder for `04_Display_Plinths_And_Flight_Stands`
======================================================================================
Follows every rule in `c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`:
  1. Builds ONE single flat, sequentially numbered `04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/` folder:
     - `00_MAKERWORLD_UPLOAD_ANSWERS.docx`                         (complete step-by-step IP-safe Word upload guide)
     - `01_Cover_Web_4x3_2400x1800.jpg`                            (4:3 Desktop Cover on retouched 24MP real print set)
     - `02_Cover_App_3x4_1800x2400.jpg`                            (3:4 Bambu Handy App Cover zoomed tightly — zero gap)
     - `03_RealLife_1_Plinth_And_FlightStand_Hero_4x3.jpg`         (Clean retouched 24MP real print View 1 — NO text/lines)
     - `04_RealLife_2_Painted_Mini_On_Champion_Plinth_4x3.jpg`     (Clean retouched painted mini in-use View 2 — NO text/lines)
     - `05_RealLife_3_BuildPlate_4x3.jpg`                          (Clean retouched 24MP PEI build plate View 3 — NO text/lines + Step 3 Cover)
     - `06_Gallery_1_Feature_Callouts_4x3.jpg`                     (Radial non-crossing feature callouts on 24MP real print)
     - `07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg`              (24MP PEI plate w/ Flat-Print Curved Stems & Multi-Plate banner)
     - `08_Gallery_3_Painted_Mini_And_MagnetPad_4x3.jpg`           (Dual real-photo showcase: Painted Mini on Plinth + 5x2mm Magnet Stem closeup)
     - `09_Gallery_4_CAD_4Mode_Grid_4x3.jpg`                       (Formatted 2x2 Cycles showcase grid)
     - `10_Gallery_5_CAD_1Swap_Separate_Nameplate_4x3.jpg`         (Formatted Concave Cove Plinth + 1-Swap Separate Nameplate CAD render)
     - `11_Gallery_6_CAD_Hollow_Vaulted_Core_4x3.jpg`              (Formatted Support-Free 45-deg Vaulted Hollow Core CAD render)
     - `12_Gallery_7_CAD_Oval_CoinWeight_FlightBase_4x3.jpg`       (Formatted Anti-Tip Penny/Nickel/Washer Flight Base CAD render)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

PLINTH_DIR = Path(
    r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\04_Display_Plinths_And_Flight_Stands"
)
READY_DIR = PLINTH_DIR / "MakerWorld_Ready"
CAD_IMAGES_DIR = PLINTH_DIR / "images"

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
    horizon_frac: float = 0.28,
    top_rgb: tuple[int, int, int] = (14, 18, 24),
    teal_glow: float = 0.14,
    highlight_pull: float = 0.05,
    preserve_colorful_mini: bool = False,
    mask_bottom_right_corner: bool = False,
) -> Image.Image:
    """
    Studio retouch with ZERO halo rings around printed parts:
      - Inpaints positive bright lint/crumb spikes strictly outside `prot_lint` (zero cloth blur ring).
      - Uses continuous sub-pixel luminance/chroma curves (ZERO spatial dilation) for cloth & PLA grading.
      - Preserves painted miniature colors when `preserve_colorful_mini=True`.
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
    chroma0 = np.maximum(r0, np.maximum(g0, b0)) - np.minimum(r0, np.minimum(g0, b0))

    yy_idx = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx_idx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # If bottom-right corner has an adjacent white base peeking in (`IMG_4681.jpg`), blend real felt texture over it
    if mask_bottom_right_corner:
        corner_m = (xx_idx > 0.94) & (yy_idx > 0.90) & (lum0 > 95.0)
        if np.any(corner_m):
            felt_src = arr[int(h * 0.65) : int(h * 0.85), int(w * 0.05) : int(w * 0.25), :]
            t2 = np.concatenate([felt_src, felt_src[:, ::-1, :]], axis=1)
            t2 = np.concatenate([t2, t2[::-1, :, :]], axis=0)
            felt_canvas = np.tile(t2, (h // t2.shape[0] + 2, w // t2.shape[1] + 2, 1))[:h, :w, :]
            cm_im = (
                Image.fromarray((corner_m.astype(np.uint8) * 255))
                .filter(ImageFilter.MaxFilter(13))
                .filter(ImageFilter.GaussianBlur(7.0))
            )
            cw = (np.asarray(cm_im, dtype=np.float32) / 255.0)[..., None]
            arr = arr * (1.0 - cw) + felt_canvas * cw
            r0, g0, b0 = arr[..., 0], arr[..., 1], arr[..., 2]
            lum0 = 0.299 * r0 + 0.587 * g0 + 0.114 * b0
            chroma0 = np.maximum(r0, np.maximum(g0, b0)) - np.minimum(r0, np.minimum(g0, b0))

    # Protect grey/bone PLA parts + optional painted miniature above the plinth
    pla_seed = (
        (lum0 > 95.0)
        & ((b0 - r0) < 18.0)
        & (yy_idx > max(0.18, horizon_frac * 0.72))
        & (yy_idx < 0.93)
        & (xx_idx > 0.08)
        & (xx_idx < 0.94)
    )
    if preserve_colorful_mini:
        mini_seed = ((lum0 > 42.0) & ((chroma0 > 24.0) | (lum0 > 78.0))) & (xx_idx > 0.38) & (xx_idx < 0.80) & (yy_idx > 0.09) & (yy_idx < 0.45)
        seed_part = pla_seed | mini_seed
    else:
        seed_part = pla_seed

    m_im = Image.fromarray((seed_part.astype(np.uint8) * 255))
    ds = m_im.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
    ds = ds.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MaxFilter(7))
    prot_lint = np.asarray(ds.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) > 45.0

    # 1. Bright lint, hair & dust spike removal strictly outside `prot_lint` (positive spikes ONLY)
    small_med = (
        raw.resize((max(1, w // 5), max(1, h // 5)), Image.Resampling.BILINEAR)
        .filter(ImageFilter.MedianFilter(9))
        .resize((w, h), Image.Resampling.BILINEAR)
    )
    med_arr = np.asarray(small_med, dtype=np.float32)
    bright_spike = (arr - med_arr).max(axis=2)
    lint_mask = (~prot_lint) & (bright_spike > 13.0)
    lint_im = (
        Image.fromarray((lint_mask.astype(np.uint8) * 255))
        .filter(ImageFilter.MaxFilter(7))
        .filter(ImageFilter.GaussianBlur(1.8))
    )
    lint_w = (np.asarray(lint_im, dtype=np.float32) / 255.0)[..., None] * (~prot_lint)[..., None].astype(np.float32)
    arr = arr * (1.0 - lint_w) + med_arr * lint_w

    # 2. Sub-pixel ZERO-HALO tone & white-balance grading
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = np.maximum(r, np.maximum(g, b)) - np.minimum(r, np.minimum(g, b))

    mini_color_w = np.clip((chroma - 26.0) / 18.0, 0.0, 1.0) if preserve_colorful_mini else 0.0

    cloth_t = np.clip((84.0 - lum) / 30.0, 0.0, 1.0) * (1.0 - mini_color_w)
    cloth_mean = 0.30 * r + 0.50 * g + 0.20 * b
    arr[..., 0] = r * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.77 + 1.5) * (0.55 * cloth_t)
    arr[..., 1] = g * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.81 + 2.0) * (0.55 * cloth_t)
    arr[..., 2] = b * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.88 + 3.5) * (0.55 * cloth_t)

    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Neutralize warm indoor yellow cast on low-chroma PLA (`lum > 90`, NOT painted colorful mini)
    pla_w = np.clip((lum - 90.0) / 26.0, 0.0, 1.0) * (1.0 - mini_color_w)
    neutral_val = (0.30 * r + 0.53 * g + 0.17 * b) * (
        1.0 - highlight_pull * np.clip((lum - 175.0) / 80.0, 0.0, 1.0)
    )
    arr[..., 0] = r * (1.0 - 0.84 * pla_w) + (neutral_val * 0.986) * (0.84 * pla_w)
    arr[..., 1] = g * (1.0 - 0.84 * pla_w) + (neutral_val * 1.000) * (0.84 * pla_w)
    arr[..., 2] = b * (1.0 - 0.84 * pla_w) + (neutral_val * 1.022) * (0.84 * pla_w)

    # 3. Seamless studio backdrop horizon fade above the prints
    prot_soft = (
        np.asarray(
            Image.fromarray((prot_lint.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(16)),
            dtype=np.float32,
        )
        / 255.0
    )
    t_bg = np.clip((horizon_frac + 0.14 - yy_idx) / 0.20, 0.0, 1.0)
    t_bg = (t_bg * t_bg * (3.0 - 2.0 * t_bg)) * (1.0 - prot_soft)

    xx_rad = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    bg = np.zeros_like(arr)
    radial = np.exp(-(xx_rad * xx_rad * 0.85 + ((yy_idx - horizon_frac * 0.65) / 0.36) ** 2))
    bg[..., 0] = top_rgb[0] + 8.0 * radial
    bg[..., 1] = top_rgb[1] + (12.0 + 22.0 * teal_glow) * radial
    bg[..., 2] = top_rgb[2] + (16.0 + 28.0 * teal_glow) * radial

    arr = arr * (1.0 - t_bg[..., None]) + bg * t_bg[..., None]

    # Subtle bottom-edge vignette outside subject
    t_bot = (np.clip((yy_idx - 0.88) / 0.12, 0.0, 1.0) ** 1.6) * (1.0 - prot_soft)
    arr = arr * (1.0 - 0.30 * t_bot[..., None])

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.07)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=44, threshold=3))
    return out


def retouch_pei_plate_photo(src_path: Path) -> Image.Image:
    """Clean color & crisp micro-contrast for 24MP real prints on the Bambu Gold Textured PEI build plate."""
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
    focus_xy: tuple[float, float] = (0.55, 0.50),
    zoom: float = 1.0,
    top_pad_rgb: tuple[int, int, int] | None = None,
    top_pad_frac: float = 0.22,
) -> Image.Image:
    work = im
    if top_pad_rgb is not None:
        pad_h = int(round(work.height * top_pad_frac))
        ext = Image.new("RGB", (work.width, work.height + pad_h), top_pad_rgb)
        ext.paste(work, (0, pad_h))
        focus_xy = (focus_xy[0], (focus_xy[1] * work.height + pad_h) / ext.height)
        work = ext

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


def apply_top_text_scrim(im: Image.Image, scrim_height_frac: float = 0.35, opacity: float = 0.91) -> Image.Image:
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
    y_top = int(h * (y_top_frac if y_top_frac is not None else (0.046 if not is_portrait else 0.062)))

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


def build_feature_callout_slide(retouched_4682: Image.Image) -> Image.Image:
    """
    Uses 24MP `r_4682` (`focus_xy=(0.565, 0.505)`) where the Stepped Octagon 'CHAMPION' Plinth
    and Assembled Curved Flight Stand sit side-by-side with generous dark studio space on all 4 sides!
    """
    target_w, target_h = 2400, 1800
    w_src, h_src = retouched_4682.size

    target_ratio = target_w / target_h
    src_ratio = w_src / h_src
    zoom = 1.06
    focus_xy = (0.565, 0.500)

    if src_ratio > target_ratio:
        crop_h = h_src / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w_src / zoom
        crop_h = crop_w / target_ratio

    x0 = int(round(np.clip(focus_xy[0] * w_src - crop_w / 2, 0, w_src - crop_w)))
    y0 = int(round(np.clip(focus_xy[1] * h_src - crop_h / 2, 0, h_src - crop_h)))
    cropped = retouched_4682.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h)))).resize(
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

    f_h = load_din_font(88, weight=700, width=85)
    f_s = load_din_font(42, weight=700, width=86)
    h_txt = "2-IN-1 PLINTH & FLIGHT STAND SUITE"
    s_txt = "EVERY SHAPE, TEXT PLATE, STEM & WEIGHT CUSTOMIZABLE"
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

    # Verified radially outward, strictly non-crossing callouts on grid04_IMG_4682.jpg:
    callouts = [
        ((0.415, 0.375), (0.25, 0.210), "ROUND, OCTAGON, HEX OR SQUARE STAGE", gold),
        ((0.860, 0.392), (0.76, 0.210), "5x2mm MAGNET PAD OR TOP MOUNT PEG", emerald),
        ((0.335, 0.475), (0.20, 0.855), "TAPERED, STEPPED OR COVE (HOLLOW CORE)", emerald),
        ((0.485, 0.572), (0.50, 0.935), "CUSTOM TEXT BEVEL (2-COLOR AMS OR 1-SWAP)", gold),
        ((0.790, 0.585), (0.81, 0.855), "KEYED STEM SOCKET + PENNY/NICKEL WEIGHT", emerald),
    ]

    f_lbl = load_din_font(32, weight=700, width=85)
    for (u_t, v_t), (ax_f, ay_f), txt, col in callouts:
        tx, ty = map_pt(u_t, v_t)
        ax, ay = int(ax_f * target_w), int(ay_f * target_h)
        b = f_lbl.getbbox(txt)
        bw, bh = (b[2] - b[0]) + 34, (b[3] - b[1]) + 22
        bx0 = int(np.clip(ax - bw // 2, 24, target_w - bw - 24))
        by0 = int(np.clip(ay - bh // 2, 24, target_h - bh - 24))
        bcx, bcy = bx0 + bw // 2, by0 + bh // 2

        elbow_y = bcy + int((ty - bcy) * 0.52)
        pts = [(bcx, bcy), (bcx, elbow_y), (tx, ty)]
        ld.line(pts, fill=(8, 10, 14, 220), width=9, joint="curve")
        ld.line(pts, fill=col, width=4, joint="curve")
        ld.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=(10, 13, 18, 238), outline=col, width=4)
        ld.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(255, 255, 255, 255))

        pd.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=12, fill=(13, 17, 23, 246), outline=col, width=3)
        pd.text((bx0 + 17 - b[0], by0 + 11 - b[1]), txt, font=f_lbl, fill=(248, 250, 255, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def extend_portrait_onto_real_felt_4x3(im_portrait: Image.Image, target_w: int = 2400, target_h: int = 1800) -> Image.Image:
    """
    Fits the full vertical height of `r_4681` (Painted Mini + 'CHAMPION' Plinth) into a 2400x1800
    4:3 frame by extending the left/right studio margins using a pure 2D mirror-tiled felt patch
    sampled below the table horizon (`y = 0.36..0.92, x = 0.04..0.28`), plus a seamless upper
    studio horizon gradient across the full 2400px width (zero triangle seams, zero streaks!).
    """
    fg_h = target_h
    fg_w = int(round(im_portrait.width * (fg_h / im_portrait.height)))
    fg = im_portrait.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
    fg_arr = np.asarray(fg, dtype=np.float32)

    # Pure uniform felt patch strictly below the diagonal table horizon!
    p_y0, p_y1 = int(fg_h * 0.38), int(fg_h * 0.92)
    p_x0, p_x1 = int(fg_w * 0.04), int(fg_w * 0.28)
    patch = fg_arr[p_y0:p_y1, p_x0:p_x1, :]
    tile_2d = np.concatenate([patch, patch[:, ::-1, :]], axis=1)
    tile_2d = np.concatenate([tile_2d, tile_2d[::-1, :, :]], axis=0)
    ry = (target_h // tile_2d.shape[0]) + 2
    rx = (target_w // tile_2d.shape[1]) + 2
    bg_arr = np.tile(tile_2d, (ry, rx, 1))[:target_h, :target_w, :].copy()

    # Apply smooth dark studio horizon across top 28% of the background wings
    yy = np.linspace(0.0, 1.0, target_h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, target_w, dtype=np.float32)[None, :]
    t_top = np.clip((0.30 - yy) / 0.18, 0.0, 1.0)
    t_top = t_top * t_top * (3.0 - 2.0 * t_top)
    top_dark = np.array([[[14.0, 18.0, 24.0]]], dtype=np.float32)
    bg_arr = bg_arr * (1.0 - t_top[..., None]) + top_dark * t_top[..., None]

    wing_vig = 1.0 - 0.30 * np.clip((np.abs(xx) - 0.32) / 0.68, 0.0, 1.0) ** 1.4
    bg_arr *= wing_vig[..., None]

    # Paste `fg` centered horizontally (shifted slightly left so plinth + mini sit dead-center of 2400)
    x_off = (target_w - fg_w) // 2 - int(fg_w * 0.07)
    feather = 80
    alpha = np.ones((fg_h, fg_w), dtype=np.float32)
    ramp = np.linspace(0.0, 1.0, feather, dtype=np.float32)[None, :]
    alpha[:, :feather] = ramp
    alpha[:, -feather:] = ramp[:, ::-1]
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)

    sub = bg_arr[:, x_off : x_off + fg_w, :]
    bg_arr[:, x_off : x_off + fg_w, :] = sub * (1.0 - alpha[..., None]) + fg_arr * alpha[..., None]
    return Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8))


def build_dual_showcase_slide(r_4681: Image.Image, r_4679: Image.Image) -> Image.Image:
    """
    Side-by-side 2400x1800 showcase combining:
      - Left card: Painted Miniature Warrior mounted atop the 'CHAMPION' Display Plinth (`r_4681`)
      - Right card: High-angle closeup of Raised Nameplate + Top 5x2mm Magnet Pad Stem (`r_4679`)
    """
    W, H = 2400, 1800
    bg = Image.new("RGBA", (W, H), (13, 16, 22, 255))

    # Header stack at top
    header_base = draw_mw_hero_header(
        bg.convert("RGB"),
        badge_text="HERO DISPLAY PLINTHS  •  DYNAMIC FLIGHT STANDS",
        title_text="SHOWCASE YOUR BEST MINIS",
        subtitle_text="CUSTOM NAMEPLATES  •  FLAT-PRINT CURVED STEMS  •  3–5mm ACRYLIC RODS",
        y_top_frac=0.036,
    ).convert("RGBA")

    card_w, card_h = 1090, 1280
    y_card = 420
    x_left = 78
    x_right = W - 78 - card_w

    # Pad top (6%) and bottom (10%) of `r_4681` so both the mini's jump-pack AND 'CHAMPION' have clean margin!
    pad_top = int(r_4681.height * 0.06)
    pad_bot = int(r_4681.height * 0.10)
    arr81 = np.asarray(r_4681, dtype=np.float32)
    top_fill = np.broadcast_to(np.array([[[14.0, 18.0, 24.0]]], dtype=np.float32), (pad_top, r_4681.width, 3))
    bot_strip = arr81[int(r_4681.height * 0.60) : int(r_4681.height * 0.60) + pad_bot, : int(r_4681.width * 0.26), :]
    reps_b = (r_4681.width // bot_strip.shape[1]) + 2
    bot_fill = np.tile(np.concatenate([bot_strip, bot_strip[:, ::-1, :]], axis=1), (1, reps_b, 1))[:, : r_4681.width, :]
    ext81 = Image.fromarray(np.clip(np.concatenate([top_fill, arr81, bot_fill * 0.85], axis=0), 0, 255).astype(np.uint8))

    left_im = crop_to_aspect_smart(ext81, card_w, card_h, focus_xy=(0.58, 0.50), zoom=1.00)
    right_im = crop_to_aspect_smart(r_4679, card_w, card_h, focus_xy=(0.51, 0.49), zoom=1.12)

    mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=28, fill=255)

    for cx, cim, lbl, border_col in [
        (x_left, left_im, "CUSTOM 'CHAMPION' HERO PEDESTAL (25–100mm STAGE)", (232, 179, 86, 235)),
        (x_right, right_im, "CURVED OR STRAIGHT STEM (5x2mm MAGNET PAD OR PEG)", (20, 202, 118, 235)),
    ]:
        header_base.paste(cim.convert("RGBA"), (cx, y_card), mask)
        d = ImageDraw.Draw(header_base)
        d.rounded_rectangle([cx, y_card, cx + card_w - 1, y_card + card_h - 1], radius=28, outline=border_col, width=4)
        f_b = load_din_font(31, weight=700, width=85)
        bb = f_b.getbbox(lbl)
        pw, ph = (bb[2] - bb[0]) + 38, (bb[3] - bb[1]) + 20
        px = cx + (card_w - pw) // 2
        py = y_card + card_h - ph - 22
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=(11, 15, 22, 242), outline=border_col, width=3)
        d.text((px + 19 - bb[0], py + 10 - bb[1]), lbl, font=f_b, fill=(248, 250, 255, 255))

    return header_base.convert("RGB")


def format_cad_render_4x3(
    src_png: Path,
    top_pill_text: str | None = None,
    bottom_pill_text: str | None = None,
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
        "Custom Miniature Display Plinths & Flight Stands",
        "Parametric Mini Display Pedestals & Flying Bases",
        "Wargame Flight Stands & Custom Nameplate Plinths",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
        for banned in BANNED_TRADEMARKS:
            assert banned not in t.lower(), f"Banned trademark '{banned}' in title: {t}"

    profile_name = "Plinth + Curved Flight Stand Set - Zero Supports"
    assert len(profile_name) <= 50

    tags_list = [
        "display plinth",
        "miniature plinth",
        "flight stand",
        "flying base",
        "pedestal",
        "miniatures",
        "miniature painting",
        "wargaming",
        "wargame",
        "tabletop",
        "tabletop gaming",
        "skirmish",
        "grimdark",
        "fantasy wargame",
        "scifi wargame",
        "ttrpg",
        "rpg",
        "bust plinth",
        "trophy base",
        "display stand",
        "nameplate",
        "custom text",
        "customizable",
        "parametric",
        "openscad",
        "28mm",
        "32mm",
        "60mm",
        "oval base",
        "miniature base",
        "magnet base",
        "no supports",
        "support free",
        "multicolor",
        "ams",
        "golden demon",
        "painting competition",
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
        "MakerWorld Step-by-Step Upload Answers — 04 Display Plinths & Flight Stands",
        level=1,
    )
    h0.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Everything you need to publish Part 04 of the Universal Tabletop Suite is organized in this single "
        "MakerWorld_Ready/ folder in exact top-to-bottom MakerWorld screen order."
    ).bold = True

    # --- SECTION 1 ---
    doc.add_heading("Section 1 — Step 1: Raw Model Files & Parametric Customizer Setup", level=2)
    b1 = [
        ("Model Type Radio Button: ", "Original"),
        (
            "Primary Parametric File to Drag In: ",
            r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\04_Display_Plinths_And_Flight_Stands\04_display_plinths_and_flight_stands.scad",
        ),
        (
            "1-Line File Note (next to .scad): ",
            "Click 'Customize' to generate custom-text Display Plinths OR Flying Bases & Flat-Print Flight Stems!",
        ),
        (
            "CRITICAL — 'Open Source' Checkbox: ",
            "UNCHECK 'Open Source'! Unchecking Open Source STILL activates MakerWorld's green 'Customize' button for all users "
            "(earning full downloads, boosts & Exclusive points) while blocking scrapers from downloading your raw .scad source code.",
        ),
        (
            "Optional Example .STL Files (in ../stls/ if desired): ",
            "01_plinth_octagon_stepped_integrated.stl, 02_plinth_round_cove_separate_plate.stl, "
            "03_plinth_underside_vaulted_core.stl, 04_flight_60mm_curved_magnet_stem.stl, 05_flight_90x52_oval_underside_weight.stl",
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
            "03_RealLife_1_Plinth_And_FlightStand_Hero_4x3.jpg, "
            "04_RealLife_2_Painted_Mini_On_Champion_Plinth_4x3.jpg, "
            "05_RealLife_3_BuildPlate_4x3.jpg",
        ),
        (
            "Model Pictures (Public Swipe Carousel — Drag-select 06_ through 12_ + 03_ & 04_ = 9 crisp slides!): ",
            "06_Gallery_1_Feature_Callouts_4x3.jpg, 07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg, "
            "08_Gallery_3_Painted_Mini_And_MagnetPad_4x3.jpg, 09_Gallery_4_CAD_4Mode_Grid_4x3.jpg, "
            "10_Gallery_5_CAD_1Swap_Separate_Nameplate_4x3.jpg, 11_Gallery_6_CAD_Hollow_Vaulted_Core_4x3.jpg, "
            "12_Gallery_7_CAD_Oval_CoinWeight_FlightBase_4x3.jpg (plus 03_ and 04_)",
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
        ("* Category: ", "Toys & Games > Miniatures  (or Hobby & DIY > Other / Household > Decor)"),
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
        "(all headings, bold bullets, and the 2-mode reference table paste cleanly!):"
    ).italic = True

    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Parametric Miniature Display Plinths & Flight Stand Suite (Zero Supports!)", level=2)
    p_lead = doc.add_paragraph("Click the green ")
    p_lead.add_run("Customize").bold = True
    p_lead.add_run(
        " button above to generate custom competition display plinths with your own engraved or 2-color raised nameplate "
        "OR weighted wargaming flying bases and support-free curved flight stems — all with "
    )
    p_lead.add_run("ZERO supports required!").bold = True

    doc.add_heading("🏆 Mode A — Competition Display Plinths & Bust Pedestals", level=3)
    feats_a = [
        (
            "4 Shapes & 3 Architectural Profiles: ",
            "Mix Round, Octagon, Hexagon, or Filleted Square footprints with Modern Tapered, Stepped Architectural Tiers, "
            "or Smooth Concave Cove profiles (25–100 mm top stage width, 30–100 mm height).",
        ),
        (
            "Custom Front Nameplate (2-Color AMS OR Easy 1-Swap Flat Plate!): ",
            "Type any character name, unit title, or award ('CHAMPION', 'VANGUARD', 'WARLORD') in Raised or Recessed text. "
            "Choose Integrated 2-Color AMS Bevel OR Separate Flat Plate (auto-placed on Plate 2 so single-color printers can "
            "do a 1-second filament swap with zero purge waste!).",
        ),
        (
            "Optional Top Base Cradle & Filament-Saving Vaulted Core: ",
            "Add a sunken circular recess on the top stage (15–90 mm) to drop a finished miniature base flush into the pedestal, "
            "while the 45-degree self-supporting vaulted interior saves filament and print time with zero infill bridging.",
        ),
    ]
    for k, v in feats_a:
        pf = doc.add_paragraph(style="List Bullet")
        pf.add_run(k).bold = True
        pf.add_run(v)

    doc.add_heading("🦅 Mode B — Weighted Flying Bases & Flat-Print Flight Stems", level=3)
    feats_b = [
        (
            "Round & Oval Squadron Sizes (Up to 12 per Run): ",
            "Includes quick presets for 32mm, 40mm, 50mm, 60mm, True 63.6mm Wargame Round, plus 60x35, 75x42, 90x52, "
            "105x70 & 120x92 mm Ovals (or dial in exact custom dimensions from 25–170 mm).",
        ),
        (
            "Support-Free Flat-Print Stems OR Clear Acrylic Rods (3mm / 4mm / 5mm): ",
            "Prints Straight or Gently Curved Dynamic Flight Stems (30–120 mm tall) flat on Z=0 for maximum layer-line bending "
            "strength and ZERO supports — complete with an anti-spin keyed base socket and your choice of a 5x2 mm Top Magnet Pad "
            "or Top Mounting Peg! Prefer clear acrylic rods? Switch Socket Style to Round for precision 3mm, 4mm, or 5mm rod collars.",
        ),
        (
            "Anti-Tip Underside Coin / Washer Weight Pocket: ",
            "Built-in underside recess directly beneath the center stem boss fits a US Penny, US Nickel, or M10 Steel Washer "
            "so top-heavy jump-pack troopers, gunships, and dragons stay planted.",
        ),
    ]
    for k, v in feats_b:
        pf = doc.add_paragraph(style="List Bullet")
        pf.add_run(k).bold = True
        pf.add_run(v)

    doc.add_heading("📐 Quick Customizer Mode Reference", level=3)
    tbl = doc.add_table(rows=1, cols=3)
    tbl.style = "Table Grid"
    hdr = tbl.rows[0].cells
    hdr[0].text = "Build Goal"
    hdr[1].text = "Customizer Settings"
    hdr[2].text = "Highlights"
    for c in hdr:
        for run in c.paragraphs[0].runs:
            run.bold = True

    rows_data = [
        (
            "Hero / Competition Showcase Pedestal",
            "mode = Display Plinth • Octagon + Stepped • Integrated AMS Nameplate",
            "Prints upright in 1 piece with zero supports via 45-deg vaulted core.",
        ),
        (
            "Zero-Purge 2-Color Nameplate (No AMS Needed)",
            "mode = Display Plinth • Round + Cove • Separate Flat Plate (Plate 2)",
            "Prints flat nameplate on Plate 2 for a single layer-height color swap!",
        ),
        (
            "Magnetized Jump-Pack / Cavalry Flight Stand",
            "mode = Flying Base & Stem • Gently Curved Stem • 5x2mm Magnet Pad",
            "Flat-printed curved stem keys into anti-spin socket; Plate 2 allows clear PETG/PLA.",
        ),
        (
            "Clear Acrylic Rod Gunship / Monster Base",
            "mode = Flying Base & Stem • 90x52 Oval • 3mm/4mm/5mm Rod + Nickel Weight",
            "Reinforced center collar + underside coin pocket prevents tipping.",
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
        ("Supports: ", "NONE (every plinth profile, vaulted core, flying base, and flat-laid curved stem is 100% support-free!)."),
        ("Layer Height & Walls: ", "0.16 mm – 0.20 mm layer height, 3 wall loops, 15% Gyroid infill (use 4 walls on tall flight stems for extra stiffness)."),
        (
            "Part of the 4-Part Universal Tabletop Base & Tray Suite: ",
            "Check my profile for the matching Universal Miniature Bases (Part 01), Parametric Movement Trays (Part 02), "
            "and Snap-Fit Base Size Converters (Part 03)!",
        ),
    ]
    for k, v in tips:
        ptp = doc.add_paragraph(style="List Bullet")
        ptp.add_run(k).bold = True
        ptp.add_run(v)

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Purple 'Boost Me' Toolbar Popup Copy", level=3)
    boost_title = "Showing Off Your Painted Champion? Toss a Boost! 🏆"
    boost_msg = (
        "Thanks so much for printing! Every Boost helps me keep designing free, support-free parametric painting & "
        "wargaming utilities. Please share a Make photo of your painted miniature on its custom plinth or flight stand — "
        "seeing your painted models is the best part!"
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
            "Sliced .3MF File to Upload: ",
            r"G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\04_Display_Plinths_And_Flight_Stands\04_display_plinths_and_flight_stands_set.3mf",
        ),
        ("* Print Profile Name: ", f"{profile_name}   [{len(profile_name)}/50 chars]"),
        ("* Print Profile Cover Photo: ", r"MakerWorld_Ready\05_RealLife_3_BuildPlate_4x3.jpg"),
        (
            "Print Profile Description: ",
            "100% support-free starter print plate on Textured PEI (0.20mm layer height, 3 walls, 15% infill, ZERO supports). "
            "Prints both the Stepped Octagon 'CHAMPION' Display Plinth (with hollow vaulted core) AND the 60mm Weighted Flying "
            "Base + flat-printed Gently Curved Flight Stem (with keyed anti-spin socket & 5x2mm top magnet pad). Click the green "
            "'Customize' button on the main page to type your own nameplate text, pick Cove/Tapered shapes, or generate full "
            "flight squadrons!",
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

    print("1. Retouching real-world print photos (zero-halo subpixel grading + lint removal + mini color preservation)...")
    r_4682 = retouch_dark_stage_photo(
        PLINTH_DIR / "IMG_4682.jpg", horizon_frac=0.28, top_rgb=(14, 18, 24), teal_glow=0.14, highlight_pull=0.05
    )
    r_4681 = retouch_dark_stage_photo(
        PLINTH_DIR / "IMG_4681.jpg",
        horizon_frac=0.20,
        top_rgb=(14, 18, 24),
        teal_glow=0.06,
        highlight_pull=0.05,
        preserve_colorful_mini=True,
        mask_bottom_right_corner=True,
    )
    r_4679 = retouch_dark_stage_photo(
        PLINTH_DIR / "IMG_4679.jpg", horizon_frac=0.14, top_rgb=(14, 18, 24), teal_glow=0.08, highlight_pull=0.05
    )
    r_4568 = retouch_pei_plate_photo(PLINTH_DIR / "IMG_4568.jpg")

    print("2. Building Covers (01 Web 4:3 & 02 App 3:4)...")
    c_web_bg = crop_to_aspect_smart(r_4682, 2400, 1800, focus_xy=(0.575, 0.455), zoom=1.06)
    c_web_bg = apply_top_text_scrim(c_web_bg, scrim_height_frac=0.35, opacity=0.92)
    c_web = draw_mw_hero_header(
        c_web_bg,
        badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_text="PLINTHS & FLIGHT STANDS",
        subtitle_text="CUSTOM NAMEPLATES  •  CURVED STEMS & MAGNETS",
        bottom_pills=["2-COLOR AMS OR 1-SWAP PLATE", "FLAT-PRINT STEMS", "COIN WEIGHT POCKETS"],
        y_top_frac=0.044,
    )
    c_web.save(READY_DIR / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, subsampling=0)

    c_app_bg = crop_to_aspect_smart(r_4682, 1800, 2400, focus_xy=(0.585, 0.465), zoom=1.34)
    c_app_bg = apply_top_text_scrim(c_app_bg, scrim_height_frac=0.34, opacity=0.93)
    c_app = draw_mw_hero_header(
        c_app_bg,
        badge_text="CUSTOMIZABLE .SCAD",
        title_text="PLINTHS & STANDS",
        subtitle_text="CUSTOM NAMEPLATES  •  CURVED FLIGHT STEMS",
        bottom_pills=["2-COLOR OR 1-SWAP", "ZERO SUPPORTS"],
        y_top_frac=0.060,
    )
    c_app.save(READY_DIR / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, subsampling=0)

    print("3. Building 3 Clean Un-Annotated Real-Life Photos (03..05 — ZERO text/lines)...")
    rl1 = crop_to_aspect_smart(r_4682, 2400, 1800, focus_xy=(0.575, 0.500), zoom=1.10)
    rl1.save(READY_DIR / "03_RealLife_1_Plinth_And_FlightStand_Hero_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl2 = extend_portrait_onto_real_felt_4x3(r_4681, 2400, 1800)
    rl2.save(READY_DIR / "04_RealLife_2_Painted_Mini_On_Champion_Plinth_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl3 = crop_to_aspect_smart(r_4568, 2400, 1800, focus_xy=(0.50, 0.365), zoom=1.08)
    rl3.save(READY_DIR / "05_RealLife_3_BuildPlate_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("4. Building Feature Callouts & Annotated Showcase Slides (06..08)...")
    g06 = build_feature_callout_slide(r_4682)
    g06.save(READY_DIR / "06_Gallery_1_Feature_Callouts_4x3.jpg", "JPEG", quality=95, subsampling=0)

    g07_bg = crop_to_aspect_smart(
        r_4568, 2400, 1800, focus_xy=(0.50, 0.28), zoom=1.05, top_pad_rgb=(17, 18, 20), top_pad_frac=0.22
    )
    g07_bg = apply_top_text_scrim(g07_bg, scrim_height_frac=0.39, opacity=0.93)
    g07 = draw_mw_hero_header(
        g07_bg,
        badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS",
        title_text="FLAT-PRINT STEMS & PLINTHS",
        subtitle_text="MAX LAYER STRENGTH ON STEMS  •  45° VAULTED PLINTH CORE",
        bottom_pills=["AUTO PLATE 2 CLEAR STEMS / NAMEPLATES", "A1 MINI TO H2D BEDS"],
        y_top_frac=0.044,
    )
    g07.save(READY_DIR / "07_Gallery_2_Specs_Banner_BuildPlate_4x3.jpg", "JPEG", quality=95, subsampling=0)

    g08 = build_dual_showcase_slide(r_4681, r_4679)
    g08.save(READY_DIR / "08_Gallery_3_Painted_Mini_And_MagnetPad_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("5. Formatting Cycles CAD Showcase Renders into MakerWorld_Ready/ (09..12)...")
    cad_specs = [
        (
            "09_Gallery_4_CAD_4Mode_Grid_4x3.jpg",
            CAD_IMAGES_DIR / "00_showcase_grid.png",
            "2-IN-1 CUSTOMIZABLE .SCAD: DISPLAY PLINTHS + FLIGHT STANDS",
            None,
        ),
        (
            "10_Gallery_5_CAD_1Swap_Separate_Nameplate_4x3.jpg",
            CAD_IMAGES_DIR / "02_plinth_round_cove_separate_plate.png",
            "CONCAVE COVE PLINTH + SEPARATE FLAT NAMEPLATE",
            "PRINTS FLAT ON PLATE 2 FOR EASY 1-SWAP MULTICOLOR WITHOUT AMS",
        ),
        (
            "11_Gallery_6_CAD_Hollow_Vaulted_Core_4x3.jpg",
            CAD_IMAGES_DIR / "03_plinth_underside_vaulted_core.png",
            "FILAMENT-SAVING HOLLOW PLINTH INTERIOR",
            "SELF-SUPPORTING 45° VAULTED CEILING PRINTS WITH ZERO SUPPORTS",
        ),
        (
            "12_Gallery_7_CAD_Oval_CoinWeight_FlightBase_4x3.jpg",
            CAD_IMAGES_DIR / "05_flight_90x52_oval_underside_weight.png",
            "ANTI-TIP UNDERSIDE COIN / WASHER WEIGHT POCKET",
            "FITS US PENNY, US NICKEL, OR M10 WASHER BENEATH CENTER STEM BOSS",
        ),
    ]
    for out_name, src_p, top_pill, bot_pill in cad_specs:
        im_cad = format_cad_render_4x3(src_p, top_pill_text=top_pill, bottom_pill_text=bot_pill)
        im_cad.save(READY_DIR / out_name, "JPEG", quality=95, subsampling=0)

    print("6. Generating 00_MAKERWORLD_UPLOAD_ANSWERS.docx...")
    generate_word_document(READY_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    print(f"SUCCESS! Built complete {READY_DIR} package ({len(list(READY_DIR.iterdir()))} files)!")


if __name__ == "__main__":
    main()
