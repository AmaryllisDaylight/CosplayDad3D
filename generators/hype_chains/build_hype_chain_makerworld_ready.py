#!/usr/bin/env python3
r"""
Complete `makerworld_ready` Package Builder & Folder Organizer for `Hype_Chain_Bail`
====================================================================================
Follows every rule in `c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`:
  1. Builds ONE single flat, sequentially numbered `Hype_Chain_Bail/MakerWorld_Ready/` folder:
     - `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (complete step-by-step Word upload guide)
     - `01_Cover_Web_4x3_2400x1800.jpg`    (4:3 Desktop Cover: Real Orange/Blue Necklace + Word Link Stack)
     - `02_Cover_App_3x4_1800x2400.jpg`    (3:4 Mobile App Cover: Tightly zoomed Real Necklace + Inset Stack)
     - `03_RealLife_1_...` .. `07_RealLife_5_...` (5 clean un-annotated retouched real photos — ZERO text/lines!)
     - `08_Gallery_01_Feature_Callouts_4x3.jpg`   (Radial non-crossing feature callout diagram on real print)
     - `09_Gallery_02_Word_Stack_And_Link_Styles_4x3.jpg` (Real 8-word stack + 3D v1/v2/v4 CHAMP link styles)
     - `10_Gallery_03_...` .. `21_Gallery_14_...` (12 formatted 2400x1800 CAD showcase slides covering ALL themes!)
  2. Organizes loose files in `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail` into clean folders
     while keeping `HypeChain_All_Styles_Customizer.scad`, `MakerWorld_Ready/`, and `MakerWorld_Renders/` accessible.
"""

from __future__ import annotations

import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")
READY_DIR = BAIL_DIR / "MakerWorld_Ready"
RENDERS_DIR = BAIL_DIR / "MakerWorld_Renders"
RAW_PHOTOS_DIR = BAIL_DIR / "02_Raw_Real_Print_Photos"
PROFILES_DIR = BAIL_DIR / "01_Starter_3MF_And_Connector_STLs"
PROTOTYPES_DIR = BAIL_DIR / "04_Early_Prototypes_And_Link_Variants"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


def find_file(filename: str) -> Path:
    """Finds a source file whether still in `BAIL_DIR` root or already organized into a subfolder."""
    for folder in (BAIL_DIR, RAW_PHOTOS_DIR, RENDERS_DIR, PROFILES_DIR, PROTOTYPES_DIR):
        cand = folder / filename
        if cand.exists():
            return cand
    raise FileNotFoundError(f"Could not locate {filename} under {BAIL_DIR}")


def load_din_font(size: int, weight: int = 700, width: int = 85) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def retouch_multicolor_dark_stage(
    src_path: Path,
    horizon_frac: float = 0.18,
    top_rgb: tuple[int, int, int] = (14, 18, 25),
    preserve_rim_glow: float = 0.35,
) -> Image.Image:
    """
    Non-destructive studio retouching for vibrant Orange & Royal-Blue PLA on dark cloth:
      - Removes cloth lint/dust ONLY outside a morphological subject mask (`prot_lint`).
      - Uses ZERO-HALO continuous pixel luminance/chroma curves (no spatial dilation) to deepen dark
        wrinkled cloth while keeping vibrant Orange & Blue PLA colors 100% rich and unaltered!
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
    in_subject_box = (xx_idx > 0.10) & (xx_idx < 0.90) & (yy_idx > max(0.08, horizon_frac * 0.75)) & (yy_idx < 0.94)

    # Orange PLA / tan hand (`r0 - b0 > 22` & `lum0 > 35`) OR royal blue PLA (`b0 - g0 > 36` inside central print zone)
    # NOTE: Do NOT include bare `(lum0 > 88)` here + erode at 1/4 scale first so thin straws/crumbs on cloth are NEVER protected!
    is_warm_part = (r0 - b0 > 22.0) & (lum0 > 36.0)
    is_blue_part = (b0 - g0 > 38.0) & (r0 < 85.0) & (lum0 > 32.0) & (xx_idx > 0.22) & (xx_idx < 0.78) & (yy_idx > 0.22) & (yy_idx < 0.84)
    seed_part = in_subject_box & (is_warm_part | is_blue_part)

    m_im = Image.fromarray((seed_part.astype(np.uint8) * 255))
    ds = m_im.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
    ds = ds.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MaxFilter(11))
    prot_lint = np.asarray(ds.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) > 40.0

    # 1. Remove dust, crumbs & straw/lint specks on dark cloth (`~prot_lint`) using multi-scale median!
    small_med = (
        raw.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
        .filter(ImageFilter.MedianFilter(9))
        .resize((w, h), Image.Resampling.BILINEAR)
    )
    med_arr = np.asarray(small_med, dtype=np.float32)
    diff_lum = np.abs(arr - med_arr).max(axis=2)
    lint_mask = (~prot_lint) & (diff_lum > 7.5)
    lint_im = Image.fromarray((lint_mask.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.6))
    lint_w = (np.asarray(lint_im, dtype=np.float32) / 255.0)[..., None] * (~prot_lint)[..., None].astype(np.float32)
    arr = arr * (1.0 - lint_w) + med_arr * lint_w

    # Suppress horizontal lens-flare streaks in the far-right dark background (`xx_idx > 0.64` outside `prot_lint`)
    flare_zone = (~prot_lint) & (xx_idx > 0.62) & ((arr[..., 2] - arr[..., 0]) > 45.0) & (yy_idx > 0.36) & (yy_idx < 0.52)
    if np.any(flare_zone):
        fl_im = Image.fromarray((flare_zone.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6.0))
        fl_w = (np.asarray(fl_im, dtype=np.float32) / 255.0)[..., None] * (~prot_lint)[..., None].astype(np.float32)
        dark_fl = np.array([[[top_rgb[0], top_rgb[1], top_rgb[2] + 8.0]]], dtype=np.float32)
        arr = arr * (1.0 - fl_w) + dark_fl * fl_w

    # 2. Zero-Halo Subpixel Dark-Cloth Grading (purely per-pixel luminance & low-chroma driven!)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = np.maximum(r, np.maximum(g, b)) - np.minimum(r, np.minimum(g, b))

    cloth_t = np.clip((74.0 - lum) / 28.0, 0.0, 1.0) * np.clip((40.0 - chroma) / 20.0, 0.0, 1.0)
    cloth_mean = 0.30 * r + 0.50 * g + 0.20 * b
    arr[..., 0] = r * (1.0 - 0.52 * cloth_t) + (cloth_mean * 0.72 + 1.5) * (0.52 * cloth_t)
    arr[..., 1] = g * (1.0 - 0.52 * cloth_t) + (cloth_mean * 0.76 + 2.0) * (0.52 * cloth_t)
    arr[..., 2] = b * (1.0 - 0.52 * cloth_t) + (cloth_mean * 0.84 + 3.5) * (0.52 * cloth_t)

    # 3. Smooth upper & outer edge vignette / curtain cleanup (strictly outside `prot_soft`)
    prot_soft = np.asarray(
        Image.fromarray((prot_lint.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(18)),
        dtype=np.float32,
    ) / 255.0

    t_top = np.clip((horizon_frac + 0.12 - yy_idx) / 0.18, 0.0, 1.0)
    t_top = (t_top * t_top * (3.0 - 2.0 * t_top)) * (1.0 - prot_soft) * (1.0 - preserve_rim_glow * 0.5)

    bg = np.zeros_like(arr)
    bg[..., 0] = top_rgb[0]
    bg[..., 1] = top_rgb[1]
    bg[..., 2] = top_rgb[2]
    arr = arr * (1.0 - t_top[..., None]) + bg * t_top[..., None]

    # Clean table corners at far left/right/bottom outside subject
    edge_dist = np.maximum(np.clip((0.12 - xx_idx) / 0.12, 0.0, 1.0), np.clip((xx_idx - 0.88) / 0.12, 0.0, 1.0))
    bot_dist = np.clip((yy_idx - 0.86) / 0.14, 0.0, 1.0)
    vig = np.clip(np.maximum(edge_dist * 0.65, bot_dist * 0.55), 0.0, 1.0) * (1.0 - prot_soft)
    arr = arr * (1.0 - vig[..., None]) + bg * vig[..., None]

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.07)
    out = ImageEnhance.Color(out).enhance(1.06)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.25, percent=44, threshold=3))
    return out


def retouch_flatlay_photo(src_path: Path) -> Image.Image:
    """Crisp color & micro-contrast for overhead full-necklace flat-lay (`IMG_4580.jpg`)."""
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w0, h0 = raw.size
    scale = min(1.0, 3200.0 / max(w0, h0))
    if scale < 1.0:
        raw = raw.resize((int(round(w0 * scale)), int(round(h0 * scale))), Image.Resampling.LANCZOS)
    out = ImageEnhance.Contrast(raw).enhance(1.08)
    out = ImageEnhance.Color(out).enhance(1.08)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.25, percent=45, threshold=3))
    return out


def crop_to_aspect_smart(
    im: Image.Image,
    target_w: int,
    target_h: int,
    focus_xy: tuple[float, float] = (0.50, 0.52),
    zoom: float = 1.0,
    pad_bg_rgb: tuple[int, int, int] | None = None,
) -> Image.Image:
    """
    Crops or seamlessly extends dark studio side margins (when converting a tall 3:4 dark-stage
    portrait into a 4:3 horizontal frame without slicing off the top or bottom of a tall print!).
    """
    work = im
    if pad_bg_rgb is not None:
        # Pad left/right & top slightly with feathered edge colors so tall vertical prints fit 4:3 cleanly!
        w_in, h_in = im.size
        need_w = int(round(h_in * (target_w / target_h) * 1.06))
        if need_w > w_in:
            pad_x = (need_w - w_in) // 2
            ext = Image.new("RGB", (w_in + 2 * pad_x, h_in), pad_bg_rgb)
            arr_in = np.asarray(im, dtype=np.float32)
            # Sample left & right 12px border strips and fade smoothly outward into `pad_bg_rgb`!
            left_col = np.median(arr_in[:, :14, :], axis=1, keepdims=True)
            right_col = np.median(arr_in[:, -14:, :], axis=1, keepdims=True)
            ext_arr = np.zeros((h_in, w_in + 2 * pad_x, 3), dtype=np.float32)
            ext_arr[:, pad_x : pad_x + w_in, :] = arr_in
            bg_v = np.array(pad_bg_rgb, dtype=np.float32)[None, None, :]
            t_l = (np.linspace(0.0, 1.0, pad_x, dtype=np.float32)[None, :, None]) ** 1.6
            t_r = (np.linspace(1.0, 0.0, pad_x, dtype=np.float32)[None, :, None]) ** 1.6
            ext_arr[:, :pad_x, :] = bg_v * (1.0 - t_l) + left_col * t_l
            ext_arr[:, pad_x + w_in :, :] = bg_v * (1.0 - t_r) + right_col * t_r
            # Also feather a 24px seam over the join
            for k in range(24):
                a = k / 24.0
                ext_arr[:, pad_x + k, :] = left_col[:, 0, :] * (1.0 - a) + arr_in[:, k, :] * a
                ext_arr[:, pad_x + w_in - 1 - k, :] = right_col[:, 0, :] * (1.0 - a) + arr_in[:, w_in - 1 - k, :] * a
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


def apply_top_text_scrim(im: Image.Image, scrim_height_frac: float = 0.34, opacity: float = 0.90) -> Image.Image:
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32).copy()
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((scrim_height_frac - yy) / (scrim_height_frac * 0.55), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[12.0, 15.0, 21.0]]], dtype=np.float32)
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
    title_sz = 146 if not is_portrait else 130
    sub_sz = 66 if not is_portrait else 56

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
        if (sb[2] - sb[0]) <= w * 0.90 or sub_sz <= 36:
            break
        sub_sz -= 2
        f_sub = load_din_font(sub_sz, weight=700, width=84)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y_top = int(h * (y_top_frac if y_top_frac is not None else (0.044 if not is_portrait else 0.056)))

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
    sy = ty + tb[3] + int(h * (0.017 if not is_portrait else 0.015)) - sb[1]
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
                fill=(12, 16, 23, 240),
                outline=(232, 179, 86, 205),
                width=3,
            )
            od.text((cur_x + px_pad - b[0], by0 + py_pad - b[1]), txt, font=f_p, fill=(246, 249, 255, 255))
            cur_x += box_w + gap

    canvas = Image.alpha_composite(canvas, overlay)
    return canvas.convert("RGB")


def build_web_cover_4x3(r_neck: Image.Image, r_stack: Image.Image) -> Image.Image:
    """
    `01_Cover_Web_4x3_2400x1800.jpg`:
    Side-by-side real-print hero composition on a seamless dark studio stage:
      - Left (`0..1500`): Retouched Orange & Blue `G / GATORS` Necklace + Coiled Custom Word Links (`IMG_4615`)
      - Right (`1360..2400`): Retouched 8-Word Custom Chain Link Stack (`GOAT..HUSTLE`, `IMG_4621`)
      - Top: `Bahnschrift Bold Condensed` Emerald pill + Headline + Gold Subheadline (100% clear above hand)!
    """
    W, H = 2400, 1800
    # Add top studio headroom to `r_neck` so the fingertips sit cleanly BELOW the gold subheadline!
    pad_top = int(r_neck.height * 0.14)
    neck_padded = Image.new("RGB", (r_neck.width, r_neck.height + pad_top), (13, 17, 25))
    neck_padded.paste(r_neck, (0, pad_top))

    left_im = crop_to_aspect_smart(neck_padded, 1520, H, focus_xy=(0.48, 0.48), zoom=1.10)
    right_im = crop_to_aspect_smart(r_stack, 1040, H, focus_xy=(0.48, 0.56), zoom=1.32)

    canvas_arr = np.zeros((H, W, 3), dtype=np.float32)
    canvas_arr[:, :1520, :] = np.asarray(left_im, dtype=np.float32)

    r_arr = np.asarray(right_im, dtype=np.float32)
    alpha = np.linspace(0.0, 1.0, 160, dtype=np.float32)[None, :, None]
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    canvas_arr[:, 1360:1520, :] = canvas_arr[:, 1360:1520, :] * (1.0 - alpha) + r_arr[:, :160, :] * alpha
    canvas_arr[:, 1520:, :] = r_arr[:, 160:, :]

    comp = Image.fromarray(np.clip(canvas_arr, 0, 255).astype(np.uint8))
    comp = apply_top_text_scrim(comp, scrim_height_frac=0.31, opacity=0.94)
    return draw_mw_hero_header(
        comp,
        badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_text="CUSTOM HYPE CHAIN & MEDALLIONS",
        subtitle_text="ANY WORD LINKS  •  40 SPORTS, TAILGATE & HUMOR THEMES",
        bottom_pills=["SNAP-IN CUSTOM LINKS", "2 TO 4 COLOR AMS", "A1 MINI • P1S/X1C • H2D"],
        y_top_frac=0.038,
    )


def build_app_cover_3x4(r_neck: Image.Image, r_stack: Image.Image) -> Image.Image:
    """
    `02_Cover_App_3x4_1800x2400.jpg`:
    Tightly zoomed (`1.22x`) vertical Bambu Handy mobile cover showing the real Orange & Blue
    Necklace + Coiled Word Links with a crisp gold-bordered inset card of ALL 8 Custom Word Links!
    """
    W, H = 1800, 2400
    bg = crop_to_aspect_smart(r_neck, W, H, focus_xy=(0.48, 0.44), zoom=1.20)
    bg = apply_top_text_scrim(bg, scrim_height_frac=0.30, opacity=0.93)

    inset_w, inset_h = 480, 560
    inset_im = crop_to_aspect_smart(r_stack, inset_w, inset_h, focus_xy=(0.48, 0.595), zoom=1.42)

    rgba = bg.convert("RGBA")
    ix0, iy0 = W - inset_w - 72, H - inset_h - 190

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([ix0 - 6, iy0 + 10, ix0 + inset_w + 6, iy0 + inset_h + 14], radius=28, fill=(0, 0, 0, 210))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    rgba = Image.alpha_composite(rgba, sh)

    mask = Image.new("L", (inset_w, inset_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, inset_w - 1, inset_h - 1], radius=24, fill=255)
    rgba.paste(inset_im, (ix0, iy0), mask)

    bd = ImageDraw.Draw(rgba)
    bd.rounded_rectangle([ix0, iy0, ix0 + inset_w, iy0 + inset_h], radius=24, outline=(232, 179, 86, 245), width=5)
    f_cap = load_din_font(28, weight=700, width=85)
    cap_t = "8 CUSTOM WORD LINKS"
    cb = f_cap.getbbox(cap_t)
    cw_p = (cb[2] - cb[0]) + 32
    ch_p = (cb[3] - cb[1]) + 16
    cpx = ix0 + (inset_w - cw_p) // 2
    cpy = iy0 - ch_p // 2
    bd.rounded_rectangle([cpx, cpy, cpx + cw_p, cpy + ch_p], radius=ch_p // 2, fill=(20, 202, 118, 255))
    bd.text((cpx + 16 - cb[0], cpy + 8 - cb[1]), cap_t, font=f_cap, fill=(7, 24, 15, 255))

    return draw_mw_hero_header(
        rgba.convert("RGB"),
        badge_text="CUSTOMIZABLE .SCAD  •  NO SUPPORTS",
        title_text="CUSTOM HYPE CHAIN",
        subtitle_text="ANY WORD  •  40 MEDALLION THEMES",
        bottom_pills=["SNAP-IN LINKS", "2–4 COLOR AMS", "ALL PRINTER SIZES"],
        y_top_frac=0.046,
    )


def build_feature_callout_slide(r_neck: Image.Image) -> Image.Image:
    """
    `08_Gallery_01_Feature_Callouts_Diagram_4x3.jpg` (`2400x1800`):
    Radially outward, strictly non-crossing leader lines pointing directly onto exact real-print features!
    """
    W, H = 2400, 1800
    base = crop_to_aspect_smart(r_neck, W, H, focus_xy=(0.50, 0.50), zoom=1.04, pad_bg_rgb=(13, 17, 24))
    base = apply_top_text_scrim(base, scrim_height_frac=0.22, opacity=0.94)

    canvas = base.convert("RGBA")
    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_h = load_din_font(88, weight=700, width=85)
    f_s = load_din_font(42, weight=700, width=86)
    h_txt = "MODULAR HYPE-CHAIN ARCHITECTURE"
    s_txt = "TYPE ANY TEAM, NAME, SLANG OR AWARD IN MAKERWORLD CUSTOMIZER"
    hb = f_h.getbbox(h_txt)
    sb = f_s.getbbox(s_txt)
    pd.text(((W - (hb[2] - hb[0])) // 2 - hb[0], int(H * 0.038) - hb[1]), h_txt, font=f_h, fill=(250, 252, 255, 255))
    pd.text(((W - (sb[2] - sb[0])) // 2 - sb[0], int(H * 0.098) - sb[1]), s_txt, font=f_s, fill=(20, 202, 118, 255))

    emerald = (20, 202, 118, 255)
    gold = (232, 179, 86, 255)

    callouts = [
        ((0.502, 0.332), (0.205, 0.265), "STANDARDIZED O-RING + SNAP BAIL", emerald),
        ((0.548, 0.458), (0.810, 0.345), "40 BUILT-IN 3D MEDALLION EMBLEMS", gold),
        ((0.398, 0.575), (0.185, 0.545), "TWIST-AND-CLICK SNAP CHAIN LINKS", gold),
        ((0.545, 0.532), (0.810, 0.595), "12MM MULTI-TIER 2–4 COLOR RELIEF", emerald),
        ((0.418, 0.672), (0.205, 0.835), "UP TO 10 CUSTOM WORDS + BLANK LINKS", emerald),
        ((0.614, 0.688), (0.805, 0.835), "AUTO BED-FIT (A1 MINI • P1S • H2D)", gold),
    ]

    f_lbl = load_din_font(32, weight=700, width=85)
    for (tx_f, ty_f), (ax_f, ay_f), txt, col in callouts:
        tx, ty = int(tx_f * W), int(ty_f * H)
        ax, ay = int(ax_f * W), int(ay_f * H)
        b = f_lbl.getbbox(txt)
        bw, bh = (b[2] - b[0]) + 34, (b[3] - b[1]) + 22
        bx0 = int(np.clip(ax - bw // 2, 24, W - bw - 24))
        by0 = int(np.clip(ay - bh // 2, 24, H - bh - 24))
        bcx, bcy = bx0 + bw // 2, by0 + bh // 2

        edge_x = (bx0 + bw) if bcx < tx else bx0
        elbow_x = edge_x + int((tx - edge_x) * 0.45)
        pts = [(edge_x, bcy), (elbow_x, bcy), (tx, ty)]
        ld.line(pts, fill=(8, 10, 14, 220), width=9, joint="curve")
        ld.line(pts, fill=col, width=4, joint="curve")
        ld.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=(10, 13, 18, 235), outline=col, width=4)
        ld.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(255, 255, 255, 255))

        pd.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=12, fill=(13, 17, 23, 245), outline=col, width=3)
        pd.text((bx0 + 17 - b[0], by0 + 11 - b[1]), txt, font=f_lbl, fill=(248, 250, 255, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def build_word_stack_and_styles_slide(r_stack: Image.Image, cad_links_path: Path) -> Image.Image:
    """
    `09_Gallery_02_Word_Stack_And_3_Link_Styles_4x3.jpg` (`2400x1800`):
    Combines the real 8-word chain link tower (`GOAT..HUSTLE`) on the left with ALL THREE
    unclipped 3D link styles (`v1 WARRIORS`, `v2 GAME DAY`, `v4 CHAMP`) on the right!
    """
    W, H = 2400, 1800
    left_w = 980
    right_w = W - left_w
    left_im = crop_to_aspect_smart(r_stack, left_w, H, focus_xy=(0.48, 0.56), zoom=1.28)

    # Fit the full horizontal width of `09_TwoTone_CHAMP` into `right_w` over its matching slate backdrop!
    cad_raw = ImageEnhance.Contrast(Image.open(cad_links_path).convert("RGB")).enhance(1.08)
    bg_rgb = tuple(int(x) for x in np.median(np.asarray(cad_raw)[:20, :, :], axis=(0, 1)))
    right_im = Image.new("RGB", (right_w, H), bg_rgb)
    fit_h = int(round(right_w * (cad_raw.height / cad_raw.width)))
    cad_fit = cad_raw.resize((right_w, fit_h), Image.Resampling.LANCZOS)
    paste_y = int(H * 0.30)
    right_im.paste(cad_fit, (0, paste_y))

    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:, :left_w, :] = np.asarray(left_im, dtype=np.float32)
    arr[:, left_w:, :] = np.asarray(right_im, dtype=np.float32)

    comp = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    comp = apply_top_text_scrim(comp, scrim_height_frac=0.33, opacity=0.95)
    rgba = comp.convert("RGBA")
    d = ImageDraw.Draw(rgba)
    d.line([(left_w, int(H * 0.25)), (left_w, H)], fill=(232, 179, 86, 220), width=5)

    f_tag = load_din_font(31, weight=700, width=86)
    for lx_c, lbl_t, col in [
        (left_w // 2, "REAL PRINT: 8-WORD STACK (V4 OCTAGON)", (20, 202, 118, 255)),
        (left_w + right_w // 2, "ALL 3 LINK STYLES + OPTIONAL 2-COLOR 'CHAMP' RING", (232, 179, 86, 255)),
    ]:
        tb = f_tag.getbbox(lbl_t)
        pw_t, ph_t = (tb[2] - tb[0]) + 36, (tb[3] - tb[1]) + 20
        px0 = lx_c - pw_t // 2
        py0 = int(H * 0.928)
        d.rounded_rectangle([px0, py0, px0 + pw_t, py0 + ph_t], radius=ph_t // 2, fill=(12, 16, 23, 242), outline=col, width=3)
        d.text((px0 + 18 - tb[0], py0 + 10 - tb[1]), lbl_t, font=f_tag, fill=(248, 250, 255, 255))

    return draw_mw_hero_header(
        rgba.convert("RGB"),
        badge_text="CUSTOMIZE EVERY LINK  •  ZERO SUPPORTS",
        title_text="3 CHAIN LINK STYLES + 2-TONE RINGS",
        subtitle_text="V1 STADIUM  •  V2 CURVED OCTAGON  •  V4 FLUSH OCTAGON",
        y_top_frac=0.042,
    )


def format_cad_render_4x3(
    src_png: Path,
    bottom_pill_text: str,
    top_pill_text: str | None = None,
) -> Image.Image:
    """
    Formats any `2000x1500` (`4:3`) Blender Cycles render to `2400x1800` JPEG (`quality=95`)
    with a crisp non-overlapping bottom dark-glass caption pill (preserving `2-COLOR` / `4-COLOR` headers!).
    """
    W, H = 2400, 1800
    im = Image.open(src_png).convert("RGB")
    im = crop_to_aspect_smart(im, W, H, focus_xy=(0.50, 0.50), zoom=1.0)
    rgba = im.convert("RGBA")
    d = ImageDraw.Draw(rgba)

    if top_pill_text:
        f_top = load_din_font(38, weight=700, width=85)
        tb = f_top.getbbox(top_pill_text)
        pw, ph = (tb[2] - tb[0]) + 48, (tb[3] - tb[1]) + 24
        px0, py0 = (W - pw) // 2, int(H * 0.036)
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(20, 202, 118, 255))
        d.text((px0 + 24 - tb[0], py0 + 12 - tb[1]), top_pill_text, font=f_top, fill=(7, 24, 15, 255))

    f_bot = load_din_font(35, weight=700, width=85)
    bb = f_bot.getbbox(bottom_pill_text)
    bw, bh = (bb[2] - bb[0]) + 48, (bb[3] - bb[1]) + 22
    bx0, by0 = (W - bw) // 2, int(H * 0.936)
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=bh // 2, fill=(11, 15, 22, 238), outline=(232, 179, 86, 220), width=3)
    d.text((bx0 + 24 - bb[0], by0 + 11 - bb[1]), bottom_pill_text, font=f_bot, fill=(248, 250, 255, 255))
    return rgba.convert("RGB")


def generate_word_document(docx_path: Path) -> None:
    """
    Generates `00_MAKERWORLD_UPLOAD_ANSWERS.docx` following Section 4 of `MAKERWORLD_READY_PLAYBOOK.md`!
    """
    titles = [
        "Custom Hype Chain & 40 Medallions - Parametric",
        "Parametric Hype Chain Necklace & Sports Medallions",
        "Custom Word Hype Chain & Award Medallion Maker",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"

    profile_name = "Starter Word Links - Zero Supports (Textured PEI)"
    assert len(profile_name) <= 50

    tags_list = [
        "hype chain", "turnover chain", "necklace", "medallion", "customizable",
        "parametric", "openscad", "sports", "baseball", "softball",
        "football", "soccer", "basketball", "lacrosse", "cheerleading",
        "hockey", "volleyball", "wrestling", "gymnastics", "track and field",
        "tailgate", "tailgating", "cornhole", "grill master", "superfan",
        "trophy", "medal", "award", "coach gift", "team gift",
        "office humor", "employee award", "marching band", "theater", "robotics",
        "gaming", "bride", "bachelorette", "chain link", "print in place",
        "no supports", "multicolor", "ams",
    ]
    assert len(tags_list) <= 50

    doc = docx.Document()
    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Calibri"
    style_norm.font.size = Pt(11)

    h0 = doc.add_heading("MakerWorld Step-by-Step Upload Answers — Custom Hype Chain & 40-Theme Medallion Studio", level=1)
    h0.alignment = WD_ALIGN_PARAGRAPH.LEFT

    p_intro = doc.add_paragraph()
    r_in = p_intro.add_run(
        "Everything you need to publish is organized inside this single MakerWorld_Ready/ folder in exact top-to-bottom MakerWorld screen order."
    )
    r_in.bold = True

    # --- SECTION 1 ---
    doc.add_heading("Section 1 — Step 1: Raw Model Files & Parametric Customizer Setup", level=2)
    b1 = [
        ("Model Type Radio Button: ", "Original"),
        ("Primary Parametric File to Drag In: ", r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail\HypeChain_All_Styles_Customizer.scad"),
        ("1-Line File Note (next to .scad): ", "Click 'Customize' to generate custom word links, connectors & 40-theme medallions sized to your printer!"),
        ("CRITICAL — 'Open Source' Checkbox: ", "UNCHECK 'Open Source'! Unchecking Open Source STILL activates MakerWorld's green 'Customize' button for all users (earning full downloads, boosts & Exclusive points) while preventing scrapers from downloading your raw .scad source code."),
        ("Optional Starter .STL Files (if prompted): ", r"01_Starter_3MF_And_Connector_STLs\HypeChain_v4_3Ring_Connector.stl and HypeChain_v4_Mini_Pendant_Link.stl"),
        ("* Does this model include a Laser & Cut model?: ", "No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        rk = p.add_run(k)
        rk.bold = True
        p.add_run(v)

    # --- SECTION 2 ---
    doc.add_heading("Section 2 — Step 2: Exact Image Upload Map (MakerWorld_Ready/)", level=2)
    img_map = [
        ("* Web/App cover 4:3 (2400x1800): ", "01_Cover_Web_4x3_2400x1800.jpg"),
        ("App cover 3:4 (1800x2400 Bambu Handy): ", "02_Cover_App_3x4_1800x2400.jpg"),
        ("* Real life photos (Upload 03_ through 07_ — 5 pure un-annotated photos, ZERO text/lines!): ",
         "03_RealLife_1_Orange_Blue_Necklace_4x3.jpg, 04_RealLife_2_Custom_Word_Links_Stack_4x3.jpg, 05_RealLife_3_Full_Necklace_And_Bail_FlatLay_4x3.jpg, 06_RealLife_4_Word_Links_Stack_Macro_4x3.jpg, 07_RealLife_5_Necklace_Angled_View_4x3.jpg"),
        ("Model Pictures (Public Swipe Carousel — Up to 16 Max! Drag-select 08_ through 21_ + 03_ & 04_ = 16/16!): ",
         "08_Gallery_01_Feature_Callouts_Diagram_4x3.jpg through 21_Gallery_14_12mm_Multi_Tier_3D_Relief_CloseUp_4x3.jpg (plus 03_ and 04_ if you want all 16 slots filled!)"),
    ]
    for k, v in img_map:
        p = doc.add_paragraph(style="List Bullet")
        rk = p.add_run(k)
        rk.bold = True
        p.add_run(v)

    # --- SECTION 3 ---
    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags & License", level=2)
    p_nm = doc.add_paragraph()
    p_nm.add_run("* Model Name Options (Strictly <= 50 Characters — Pick One):").bold = True
    for idx, t in enumerate(titles, 1):
        pt = doc.add_paragraph(style="List Number")
        rt = pt.add_run(t)
        rt.bold = True
        pt.add_run(f"   [{len(t)}/50 chars]")

    cat_items = [
        ("* Category: ", "Fashion > Jewelry (or Hobby & DIY > Sports & Outdoors — 'Fashion > Necklaces' / 'Toys & Games > Sports' depending on current dropdown)"),
        ("Tags (Copy & paste comma-separated or one-by-one — 100% IP-Safe, 43/50 tags): ", ", ".join(tags_list)),
        ("* License Question 1 (Allow adaptations to be shared?): ", "No"),
        ("* License Question 2 (Allow commercial uses?): ", "No"),
        ("* License Question 3 (Allow sharing/redistributing?): ", "No"),
        ("* License Question 4 (Supported ONLY through Bambu Handy?): ", "No   <-- CRITICAL: Must be 'No' so Web Customizer & PC Bambu Studio users can download .3mf files!"),
        ("Resulting License: ", "Standard Digital File License"),
        ("* Visibility: ", "Public"),
        ("Exclusive Model Program Tip: ", "Toggle ON 'Join the Exclusive Model Program' for +10%–25% bonus points & cash rewards (works seamlessly with Standard Digital File License + Open Source unchecked!)."),
    ]
    for k, v in cat_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # --- SECTION 4: RICH-TEXT COPY-PASTE DESCRIPTION ---
    doc.add_heading("Section 4 — Ready-to-Paste Rich-Text Description & 'Boost Me' Copy", level=2)
    p_note = doc.add_paragraph()
    p_note.add_run("Copy everything between --- START COPY --- and --- END COPY --- directly into MakerWorld's Description editor (all headings, bold bullets, and the theme table paste cleanly!):").italic = True

    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Build Your Own Custom Team, Tailgate, Club, or Office Award Hype Chain! ⛓️🏆", level=2)
    p_lead = doc.add_paragraph(
        "Click the green "
    )
    p_lead.add_run("Customize").bold = True
    p_lead.add_run(
        " button above to generate a complete, snap-together oversized Hype Chain necklace with your own custom words on the chain links AND a chunky 12 mm multi-layered 3D championship medallion — automatically sized and plated for your exact printer bed (from A1 Mini 180 mm up to P1S/X1C/P2S 256 mm and H2D 340 mm) with "
    )
    p_lead.add_run("ZERO supports required!").bold = True

    doc.add_heading("🔥 What Makes This Customizer Different", level=3)
    feats = [
        ("Custom Word Chain Links (Up to 18 Links per Run): ", "Type up to 10 custom words, player numbers, team names, or slang (GOAT, ALL STAR, DINGER, MVP, CLUTCH, LEGEND, HUSTLE, #07) plus extra blank links in 3 distinct styles: v1 Smooth Stadium, v2 Curved Octagon, or v4 Flush Chamfered Octagon."),
        ("Optional 2-Color 'CHAMP' Inner-Accent Ring Mode: ", "Print links in 1 color, 2-color text, or add a bold contrasting inner stadium/octagon ring!"),
        ("Chunky 12.0 mm Multi-Tier Championship Medallions: ", "Mix and match 7 outer shapes (Shield, Octagon, Oval, Banner, Scalloped Heart, 12-Point Starburst Rosette, Round), 4 banner layouts, 6 industrial/botanical borders, 9 recessed arena textures, and 40 built-in 3D centerpiece emblems!"),
        ("Works with 2-Color, 3-Color, or 4-Color AMS: ", "Smart palette mapping lets dual-spool owners print crisp high-contrast 2-color alternating medallions while unlocking full 4-color pro tournament depth on 4-slot AMS setups."),
        ("Printer-Aware Auto-Overflow Plates (Plates 1–5): ", "Select your printer bed size once — oversized links automatically flow onto overflow plates so nothing ever clips off an A1 Mini bed, while Plate 2 generates the matched 3-Ring Y-Connector + Mini Snap-Link and Plate 3 centers your custom medallion!"),
    ]
    for k, v in feats:
        pf = doc.add_paragraph(style="List Bullet")
        pf.add_run(k).bold = True
        pf.add_run(v)

    doc.add_heading("🎨 All 40 Built-In 3D Medallion Emblems Included", level=3)
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = "Table Grid"
    hdr = tbl.rows[0].cells
    hdr[0].text = "Category"
    hdr[1].text = "Built-In 3D Procedural Centerpiece Emblems (Select in Dropdown!)"
    for c in hdr:
        for run in c.paragraphs[0].runs:
            run.bold = True

    rows_data = [
        ("Major Sports (17)", "Baseball + Bats, Fastpitch Softball + Bats, Tilted Pigskin Football, Pentagon-Hexagon Soccer Ball, Seamed Basketball, Crossed Woven Lacrosse Sticks, Cheer Megaphone & Spirit Starburst, Ice Hockey Sticks & Puck, 18-Panel Volleyball, Wrestling Mat Seal & Headgear, Leaping Gymnast & Ribbon, Winged Track Spike Shoe, Freestyle Swimmer & Waves, Golf/Racquet Crossed, 10-Facet 3D Star, Varsity Striped Shield, Giant Monogram Shield"),
        ("Fan & Tailgating (5)", "Giant #1 Superfan Foam Finger, Smoking BBQ Kettle Grill + Spatula & Fork, Clinking Frothy Stadium Mugs, Twin Cornhole Boards & Flying Beanbags, Heavy Stadium Cowbell"),
        ("Office Humor & Work (8)", "Coffee & Calendar ('Survived That Meeting'), Thumbs-Up Seal ('Participation Award'), Unamused Social Mask, Chores Trio ('Adulted Today'), Trophy & Laurels, Sales Growth Chart, Safety Hard Hat, IT Support Tools Trio"),
        ("STEM, Clubs & Gaming (4)", "3D Atom & DNA Helix, Baking Toque Chef Hat & Rolling Pin, Articulated Robot Arm & Gears, Arcade D-Pad & Pixel Matrix"),
        ("Band, Theater & Events (6)", "3-Valve Brass Trumpet & Drumsticks, Smiling/Sad Theater Masks, Wavy 5-Line Music Staff, Wedding Interlocking Rings & Florals, Twin Mountain Peaks & Pines, Rockstar Guitar & Eighth Notes"),
    ]
    for cat_n, desc_s in rows_data:
        row = tbl.add_row().cells
        row[0].text = cat_n
        row[0].paragraphs[0].runs[0].bold = True
        row[1].text = desc_s

    doc.add_paragraph()
    doc.add_heading("🖨️ Easy Printing & Snap Assembly Tips", level=3)
    tips = [
        ("Zero Supports Anywhere: ", "Every chain link, 3-ring Y-connector, mini snap-link, and 12 mm medallion prints flat on Textured PEI with 0 supports."),
        ("Recommended Settings: ", "0.20 mm layer height, 3 wall loops, 15% gyroid or grid infill, PLA / Matte PLA / Silk PLA."),
        ("Snap-Together Assembly in Seconds: ", "Align the narrow split gap of one link at 90 degrees to the mating bar and click them together! Use the included Mini Snap-Link on Plate 2 to clip your medallion's top O-ring onto the 3-Ring Y-Connector."),
    ]
    for k, v in tips:
        ptp = doc.add_paragraph(style="List Bullet")
        ptp.add_run(k).bold = True
        ptp.add_run(v)

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Purple 'Boost Me' Toolbar Popup Copy", level=3)
    pb1 = doc.add_paragraph(style="List Bullet")
    pb1.add_run("Boost Title (<= 60 chars): ").bold = True
    pb1.add_run("Hyping Up Your Team, Tailgate, or Office? Toss a Boost! 🚀")
    pb2 = doc.add_paragraph(style="List Bullet")
    pb2.add_run("Boost Message (<= 500 chars): ").bold = True
    pb2.add_run(
        "Thanks so much for printing! Every Boost helps me keep adding more sports, tailgating, club, and funny award emblems to the Customizer. Post a photo of your team colors or funny custom chain in the comments — I love seeing what combos everyone builds!"
    )

    # --- SECTION 5: STEP 3 PRINT PROFILE ---
    doc.add_heading("Section 5 — Step 3 ('Add Print Profile ->') Answers", level=2)
    s3_items = [
        ("Sliced .3MF File to Upload: ", r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail\01_Starter_3MF_And_Connector_STLs\HypeChain_v4_plated.3mf  (3-plate sliced starter set: Blank Links + 8 Sports Hype Words GOAT/ALL STAR/DINGER/MVP/CLUTCH/LEGEND/BEAST/HUSTLE + Team/Slang Links!)"),
        ("* Print Profile Name: ", f"{profile_name}   [{len(profile_name)}/50 chars]"),
        ("* Print Profile Cover Photo: ", r"MakerWorld_Ready\05_RealLife_3_Full_Necklace_And_Bail_FlatLay_4x3.jpg  (or 04_RealLife_2_Custom_Word_Links_Stack_4x3.jpg)"),
        ("Print Profile Description: ",
         "Ready-to-print v4 Flush Chamfered Octagon Hype-Chain starter pack (0.20mm layer height, 3 walls, 15% infill, ZERO supports on Textured PEI). Includes blank links + pre-lettered GOAT, ALL STAR, DINGER, MVP, CLUTCH, LEGEND, BEAST & HUSTLE links. To generate your own custom team words, printer-matched plates, connectors, and 40-theme medallions, click the green 'Customize' button on the main model page!"),
    ]
    for k, v in s3_items:
        ps = doc.add_paragraph(style="List Bullet")
        ps.add_run(k).bold = True
        ps.add_run(v)

    doc.save(docx_path)


def organize_hype_chain_bail_folder() -> None:
    """
    Organizes all loose files in `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail`
    into clean, logical subfolders while keeping `HypeChain_All_Styles_Customizer.scad`,
    `MakerWorld_Ready/`, and `MakerWorld_Renders/` right at the top level!
    """
    RAW_PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    PROTOTYPES_DIR.mkdir(parents=True, exist_ok=True)
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Move raw camera `IMG_*.jpg` photos into `02_Raw_Real_Print_Photos/`
    for p in list(BAIL_DIR.glob("IMG_*.jpg")):
        shutil.move(str(p), str(RAW_PHOTOS_DIR / p.name))

    # 2. Move loose `.png` renders from root into `MakerWorld_Renders/` (avoiding duplicates)
    for p in list(BAIL_DIR.glob("*.png")):
        dst = RENDERS_DIR / p.name
        if dst.exists():
            # Keep newer file
            if p.stat().st_mtime > dst.stat().st_mtime:
                shutil.copy2(str(p), str(dst))
            p.unlink()
        else:
            shutil.move(str(p), str(dst))

    # 3. Move active starter `.3mf` profiles & matched connector `.stl`s into `01_Starter_3MF_And_Connector_STLs/`
    starter_names = {
        "HypeChain_v4_plated.3mf",
        "Gators_Pendant_And_Bail_MultiColor.3mf",
        "HypeChain_v1_Connector_Set.3mf",
        "HypeChain_v2_Connector_Set.3mf",
        "HypeChain_v4_Connector_Set.3mf",
        "HypeChain_v1_3Ring_Connector.stl",
        "HypeChain_v1_Mini_Pendant_Link.stl",
        "HypeChain_v2_3Ring_Connector.stl",
        "HypeChain_v2_Mini_Pendant_Link.stl",
        "HypeChain_v4_3Ring_Connector.stl",
        "HypeChain_v4_Mini_Pendant_Link.stl",
        "HypeChain_Plain_Link_v1.stl",
    }
    for nm in starter_names:
        cand = BAIL_DIR / nm
        if cand.exists():
            shutil.move(str(cand), str(PROFILES_DIR / nm))

    # 4. Move early prototype `.stl`, `.3mf`, `.json`, and `v1_..v4_` test folders into `04_Early_Prototypes_And_Link_Variants/`
    for p in list(BAIL_DIR.iterdir()):
        if p.name in ("HypeChain_All_Styles_Customizer.scad", "MakerWorld_Ready", "MakerWorld_Renders",
                      RAW_PHOTOS_DIR.name, PROFILES_DIR.name, PROTOTYPES_DIR.name):
            continue
        if p.is_file() and p.suffix.lower() in (".stl", ".3mf", ".json"):
            shutil.move(str(p), str(PROTOTYPES_DIR / p.name))
        elif p.is_dir() and p.name.startswith(("v1_", "v2_", "v3_", "v4_")):
            dst_d = PROTOTYPES_DIR / p.name
            if not dst_d.exists():
                shutil.move(str(p), str(dst_d))


def main() -> None:
    READY_DIR.mkdir(parents=True, exist_ok=True)
    # Clear any old test files in READY_DIR so numbering is 100% clean
    for old_f in READY_DIR.iterdir():
        if old_f.is_file():
            old_f.unlink()

    print("1. Retouching real-world print photos (zero-halo subpixel grading + lint removal)...")
    r_4615 = retouch_multicolor_dark_stage(find_file("IMG_4615.jpg"), horizon_frac=0.14, top_rgb=(13, 17, 25), preserve_rim_glow=0.45)
    r_4617 = retouch_multicolor_dark_stage(find_file("IMG_4617.jpg"), horizon_frac=0.14, top_rgb=(13, 19, 24), preserve_rim_glow=0.40)
    r_4621 = retouch_multicolor_dark_stage(find_file("IMG_4621.jpg"), horizon_frac=0.22, top_rgb=(14, 18, 23), preserve_rim_glow=0.25)
    r_4619 = retouch_multicolor_dark_stage(find_file("IMG_4619.jpg"), horizon_frac=0.18, top_rgb=(13, 20, 25), preserve_rim_glow=0.45)
    r_4580 = retouch_flatlay_photo(find_file("IMG_4580.jpg"))

    print("2. Building Covers (01 Web 4:3 & 02 App 3:4)...")
    c_web = build_web_cover_4x3(r_4615, r_4621)
    c_web.save(READY_DIR / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, subsampling=0)

    c_app = build_app_cover_3x4(r_4615, r_4621)
    c_app.save(READY_DIR / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, subsampling=0)

    print("3. Building 5 Clean Un-Annotated Real-Life Photos (03..07 — ZERO text/lines)...")
    rl1 = crop_to_aspect_smart(r_4615, 2400, 1800, focus_xy=(0.50, 0.51), zoom=1.08, pad_bg_rgb=(13, 17, 25))
    rl1.save(READY_DIR / "03_RealLife_1_Orange_Blue_Necklace_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl2 = crop_to_aspect_smart(r_4621, 2400, 1800, focus_xy=(0.48, 0.595), zoom=1.22, pad_bg_rgb=(14, 17, 22))
    rl2.save(READY_DIR / "04_RealLife_2_Custom_Word_Links_Stack_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl3 = crop_to_aspect_smart(r_4580, 2400, 1800, focus_xy=(0.50, 0.72), zoom=1.00)
    rl3.save(READY_DIR / "05_RealLife_3_Full_Necklace_And_Bail_FlatLay_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl4 = crop_to_aspect_smart(r_4619, 2400, 1800, focus_xy=(0.50, 0.53), zoom=1.16)
    rl4.save(READY_DIR / "06_RealLife_4_Word_Links_Stack_Macro_4x3.jpg", "JPEG", quality=95, subsampling=0)

    rl5 = crop_to_aspect_smart(r_4617, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.08, pad_bg_rgb=(13, 19, 24))
    rl5.save(READY_DIR / "07_RealLife_5_Necklace_Angled_View_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("4. Building Feature Callouts & Split Link-Style Infographic (08..09)...")
    g08 = build_feature_callout_slide(r_4615)
    g08.save(READY_DIR / "08_Gallery_01_Feature_Callouts_Diagram_4x3.jpg", "JPEG", quality=95, subsampling=0)

    g09 = build_word_stack_and_styles_slide(r_4621, find_file("09_TwoTone_CHAMP_InnerAccent_Showcase.png"))
    g09.save(READY_DIR / "09_Gallery_02_Word_Stack_And_3_Link_Styles_4x3.jpg", "JPEG", quality=95, subsampling=0)

    print("5. Formatting All 12 Best Blender/Cycles CAD Showcase Renders into MakerWorld_Ready/ (10..21)...")
    cad_slides = [
        ("10_Gallery_03_Full_Kit_Medallions_And_3Ring_Bail_4x3.jpg", "17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png",
         "MATCHED 3-RING Y-CONNECTOR + MINI SNAP-LINK + CUSTOM MEDALLIONS", "COMPLETE MULTI-PLATE .3MF KIT"),
        ("11_Gallery_04_Major_Sports_Baseball_Football_Soccer_Lax_4x3.jpg", "26_MW_Sheet7_Major_Sports_Field_2x2.png",
         "MAJOR SPORTS SET 1  •  BASEBALL  •  FOOTBALL  •  SOCCER  •  LACROSSE", None),
        ("12_Gallery_05_Major_Sports_Cheer_Hoops_Hockey_Volleyball_4x3.jpg", "27_MW_Sheet8_Major_Sports_Court_Ice_2x2.png",
         "MAJOR SPORTS SET 2  •  CHEERLEADING  •  BASKETBALL  •  HOCKEY  •  VOLLEYBALL", None),
        ("13_Gallery_06_Major_Sports_Softball_Wrestling_Gym_Track_4x3.jpg", "28_MW_Sheet9_Major_Sports_Mat_Track_Softball_2x2.png",
         "MAJOR SPORTS SET 3  •  SOFTBALL  •  WRESTLING  •  GYMNASTICS  •  TRACK & FIELD", None),
        ("14_Gallery_07_Fan_And_Tailgating_Medallions_4x3.jpg", "29_MW_Sheet10_Fan_And_Tailgating_2x2.png",
         "FAN & TAILGATING SET  •  #1 FOAM FINGER  •  GRILL MASTER  •  CHEERS  •  CORNHOLE", None),
        ("15_Gallery_08_Classic_Varsity_3D_Block_Letters_4x3.jpg", "24_MW_Sheet6_Athletic_Sports_2x2.png",
         "CLASSIC VARSITY LAYOUT  •  GIANT 12MM 3D BLOCK LETTERS OVER CRESTS", None),
        ("16_Gallery_09_Office_Humor_Medallions_4x3.jpg", "19_MW_Sheet1_Office_Humor_2x2.png",
         "OFFICE HUMOR SET  •  MEETINGS  •  PARTICIPATION AWARD  •  ADULTING", None),
        ("17_Gallery_10_Workplace_And_IT_Awards_4x3.jpg", "20_MW_Sheet2_Workplace_Awards_2x2.png",
         "WORKPLACE AWARDS  •  EMPLOYEE OF THE MONTH  •  SALES MVP  •  SAFETY  •  IT", None),
        ("18_Gallery_11_STEM_Baking_Robotics_Gaming_4x3.jpg", "21_MW_Sheet3_STEM_Baking_Gaming_2x2.png",
         "CLUBS & COMPETITIONS  •  SCIENCE  •  BAKING CHAMP  •  ROBOTICS  •  GAMING", None),
        ("19_Gallery_12_Band_Musical_And_Theater_4x3.jpg", "22_MW_Sheet4_Band_And_Theater_2x2.png",
         "PERFORMING ARTS  •  MARCHING BAND  •  MUSICAL  •  SPRING PLAY  •  DIRECTOR", None),
        ("20_Gallery_13_Wedding_Outdoors_And_Music_4x3.jpg", "23_MW_Sheet5_Bride_Camp_Rockstar_2x2.png",
         "EVENTS, CAMPS & BANDS  •  BRIDE  •  BRIDESMAID  •  CAMP  •  ROCKSTAR", None),
        ("21_Gallery_14_12mm_Multi_Tier_3D_Relief_CloseUp_4x3.jpg", "18_MW_Medallions_Angled_3D_Layer_CloseUp.png",
         "CHUNKY MULTI-TIER 3D STEPPED RELIEF  •  ZERO SUPPORTS ON TEXTURED PEI", "DRAMATIC 3D LAYER DEPTH"),
    ]
    for out_name, src_name, bot_pill, top_pill in cad_slides:
        im_cad = format_cad_render_4x3(find_file(src_name), bottom_pill_text=bot_pill, top_pill_text=top_pill)
        im_cad.save(READY_DIR / out_name, "JPEG", quality=95, subsampling=0)

    print("6. Generating 00_MAKERWORLD_UPLOAD_ANSWERS.docx...")
    generate_word_document(READY_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    print("7. Organizing Hype_Chain_Bail directory cleanly...")
    organize_hype_chain_bail_folder()

    print("SUCCESS! Built complete MakerWorld_Ready/ package (22 files) and organized Hype_Chain_Bail!")


if __name__ == "__main__":
    main()
