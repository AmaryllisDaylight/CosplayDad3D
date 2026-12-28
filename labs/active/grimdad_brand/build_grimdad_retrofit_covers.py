#!/usr/bin/env python3
"""
GrimDad Cover Retrofit Pack Generator (4 Remaining Live Tabletop Models = 8 Covers)
===================================================================================
Generates non-destructive Web 4:3 (2400x1800) + App 3:4 (1800x2400) covers for the
4 remaining approved GrimDad Tabletop retrofit models using the exact canonical
`cosplaydad.media.grimdad_lockup` module (matching the MW_502 pilot at 8.8% height):

  1. Miniature Bases (3713706)        — Collision-fixed Cycles RGBA hero art
  2. Base Size Converters (3714660)   — Clean un-annotated real-print hero photo
  3. Movement Trays (3714475)         — Clean un-annotated real-print hero photo
  4. Display Plinths & Stands (3714625) — Clean un-annotated real-print hero photo

Output folder (ZERO live listing folders touched!):
  G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\05_Retrofit_Covers\
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from cosplaydad.media.cover_style_engine import (
    apply_directional_scrim,
    detect_studio_subject_bbox,
    load_din,
    pad_studio_asymmetric,
)
from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup, default_wordmark_png_path

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
SUITE_ROOT = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BRAND_ROOT = DRIVE_ROOT / "00_Shared_Assets" / "Brand_GrimDad"
OUT_DIR = BRAND_ROOT / "05_Retrofit_Covers"
MW502_PILOT_WEB = BRAND_ROOT / "04_Cover_Lockup_And_Proofs" / "Proof_01_MW502_DarkCover_4x3_2400x1800.jpg"
FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"

# Strict GrimDad Glacier-Blue Palette (ZERO ORANGE!)
ICE_PILL_BG = (84, 172, 238)       # Crisp luminous glacier blue pill
ICE_PILL_FG = (6, 16, 28)          # Deep obsidian navy pill ink (>9.5:1 contrast)
ICE_SUB_RGB = (154, 214, 255)      # Clean frost-blue subtitle
ICE_BRIGHT_ACCENT = (102, 182, 242)
DARK_SCRIM_RGB = (7, 13, 22)
INK_DARK = (12, 20, 32)


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, y_top: float, text: str, font, fill) -> tuple[int, int, int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    tx = int(round(cx - tw * 0.5 - bb[0]))
    ty = int(round(y_top - bb[1]))
    draw.text((tx, ty), text, font=font, fill=fill)
    return (tx + bb[0], ty + bb[1], tx + bb[2], ty + bb[3])


def crop_rgba_tight(im: Image.Image, alpha_thresh: int = 12) -> Image.Image:
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba)
    ys, xs = np.where(arr[..., 3] > alpha_thresh)
    if len(xs) == 0:
        return rgba
    pad = 8
    return rgba.crop((
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(rgba.width, int(xs.max()) + pad),
        min(rgba.height, int(ys.max()) + pad),
    ))


def _place_studio_photo_on_canvas(
    src_path: Path,
    tw: int,
    th: int,
    band_y0_frac: float,
    band_y1_frac: float,
    margin_x_frac: float = 0.035,
    contrast: float = 1.08,
    sharpness_pct: int = 28,
) -> tuple[Image.Image, float]:
    """
    Frame a real dark-studio hero photo cleanly into `[band_y0_frac .. band_y1_frac]` of a
    `(tw, th)` canvas with seamless Hermite-feathered dark backdrop extension so the hero
    print fills its band boldly while NEVER encroaching into the top title or the bottom-left
    GrimDad lockup (`y = 89.2%..98.0%`)!
    Returns `(framed_img, actual_hero_bottom_y_frac)`.
    """
    src = Image.open(src_path).convert("RGB")
    src = ImageEnhance.Contrast(src).enhance(contrast)
    if sharpness_pct > 0:
        src = src.filter(ImageFilter.UnsharpMask(radius=1.3, percent=sharpness_pct, threshold=3))

    arr_s = np.asarray(src, dtype=np.float32)
    sh, sw, _ = arr_s.shape
    # Sample dark border color (top/bottom dark slate) for seamless studio bleed
    border_px = np.concatenate([
        arr_s[:24, :].reshape(-1, 3),
        arr_s[-24:, :].reshape(-1, 3),
        arr_s[:, :24].reshape(-1, 3),
        arr_s[:, -24:].reshape(-1, 3),
    ], axis=0)
    # Darkest 45th percentile keeps background deep and smooth
    bg_rgb = tuple(int(np.clip(np.percentile(border_px[:, c], 42), 8, 42)) for c in range(3))

    # Detect actual bright print pieces inside photo (white/light-grey PLA prints on dark mat!)
    lum = 0.299 * arr_s[..., 0] + 0.587 * arr_s[..., 1] + 0.114 * arr_s[..., 2]
    bg_med = float(np.median(border_px.mean(axis=1)))
    mask = lum > max(bg_med + 42.0, 96.0)
    ys, xs = np.where(mask)
    if len(xs) < 200:
        hx0, hy0, hx1, hy1 = detect_studio_subject_bbox(src, exclude_neutral_felt=False)
    else:
        hx0 = max(0, int(np.percentile(xs, 0.08)) - 10)
        hx1 = min(sw, int(np.percentile(xs, 99.92)) + 10)
        hy0 = max(0, int(np.percentile(ys, 0.08)) - 10)
        hy1 = min(sh, int(np.percentile(ys, 99.92)) + 10)

    hw = max(1, hx1 - hx0)
    hh = max(1, hy1 - hy0)

    avail_w = tw * (1.0 - 2.0 * margin_x_frac)
    avail_h = th * (band_y1_frac - band_y0_frac)
    scale = min(avail_w / float(hw), avail_h / float(hh))

    scaled_w = max(1, int(round(sw * scale)))
    scaled_h = max(1, int(round(sh * scale)))
    scaled = src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    dst_cx = tw * 0.50
    dst_cy = th * 0.5 * (band_y0_frac + band_y1_frac)
    src_hcx = 0.5 * (hx0 + hx1) * scale
    src_hcy = 0.5 * (hy0 + hy1) * scale
    ox = int(round(dst_cx - src_hcx))
    oy = int(round(dst_cy - src_hcy))

    # Feathered alpha along source borders strictly outside the hero bbox!
    s_arr = np.asarray(scaled, dtype=np.float32)
    alpha = np.ones((scaled_h, scaled_w), dtype=np.float32)
    shx0, shy0 = int(hx0 * scale), int(hy0 * scale)
    shx1, shy1 = int(hx1 * scale), int(hy1 * scale)

    if ox > 0:
        b = max(14, min(int(scaled_w * 0.14), max(14, shx0 - 8)))
        t = np.linspace(0.0, 1.0, b, dtype=np.float32)
        alpha[:, :b] *= (t * t * (3.0 - 2.0 * t))[None, :]
    if ox + scaled_w < tw:
        b = max(14, min(int(scaled_w * 0.14), max(14, scaled_w - shx1 - 8)))
        t = np.linspace(1.0, 0.0, b, dtype=np.float32)
        alpha[:, scaled_w - b :] *= (t * t * (3.0 - 2.0 * t))[None, :]
    if oy > 0:
        b = max(14, min(int(scaled_h * 0.14), max(14, shy0 - 8)))
        t = np.linspace(0.0, 1.0, b, dtype=np.float32)
        alpha[:b, :] *= (t * t * (3.0 - 2.0 * t))[:, None]
    if oy + scaled_h < th:
        b = max(14, min(int(scaled_h * 0.14), max(14, scaled_h - shy1 - 8)))
        t = np.linspace(1.0, 0.0, b, dtype=np.float32)
        alpha[scaled_h - b :, :] *= (t * t * (3.0 - 2.0 * t))[:, None]

    canvas = np.empty((th, tw, 3), dtype=np.float32)
    canvas[..., 0], canvas[..., 1], canvas[..., 2] = bg_rgb[0], bg_rgb[1], bg_rgb[2]

    dx0, dy0 = max(0, ox), max(0, oy)
    dx1, dy1 = min(tw, ox + scaled_w), min(th, oy + scaled_h)
    sx0, sy0 = dx0 - ox, dy0 - oy
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    if dx1 > dx0 and dy1 > dy0:
        a = alpha[sy0:sy1, sx0:sx1, None]
        canvas[dy0:dy1, dx0:dx1] = canvas[dy0:dy1, dx0:dx1] * (1.0 - a) + s_arr[sy0:sy1, sx0:sx1] * a

    actual_hero_bot_px = dst_cy + 0.5 * hh * scale
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB"), actual_hero_bot_px / float(th)


def _draw_dark_grimdad_header(
    im: Image.Image,
    pill_text: str,
    title_text: str,
    sub_text: str,
) -> Image.Image:
    """Crisp top editorial header in pure GrimDad Glacier-Blue + White (ZERO orange/gold!)."""
    w, h = im.size
    portrait = h > w
    # Smooth midnight-blue top scrim so headline pops effortlessly
    canvas = apply_directional_scrim(
        im,
        direction="top",
        frac=0.25 if portrait else 0.27,
        opacity=0.92,
        dark_rgb=DARK_SCRIM_RGB,
    )
    rgba = canvas.convert("RGBA")
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    od = ImageDraw.Draw(ov)

    # Top pill badge (inside >= 4.2% safe top margin)
    pill_sz = 44 if portrait else 42
    f_pill = load_din(pill_sz, weight=700, width=90)
    pbb = od.textbbox((0, 0), pill_text, font=f_pill)
    pw, ph = pbb[2] - pbb[0], pbb[3] - pbb[1]
    pad_x = 34 if portrait else 32
    pad_y = 14
    py0 = int(round(h * (0.048 if portrait else 0.042)))
    px0 = int(round(w * 0.5 - pw * 0.5 - pad_x))
    px1 = int(round(w * 0.5 + pw * 0.5 + pad_x))
    py1 = py0 + ph + 2 * pad_y
    od.rounded_rectangle([px0, py0, px1, py1], radius=(py1 - py0) // 2, fill=(*ICE_PILL_BG, 255))
    draw_centered_text(od, w * 0.5, py0 + pad_y, pill_text, f_pill, (*ICE_PILL_FG, 255))

    # Giant pure-white condensed headline (auto-fitted to 90% width)
    t_sz = 162 if portrait else 164
    f_title = load_din(t_sz, weight=700, width=82)
    while t_sz > 84:
        tbb = od.textbbox((0, 0), title_text, font=f_title)
        if (tbb[2] - tbb[0]) <= int(w * 0.90):
            break
        t_sz -= 4
        f_title = load_din(t_sz, weight=700, width=82)

    ty0 = py1 + (24 if portrait else 22)
    # Crisp dark drop shadow + pure white ink
    draw_centered_text(sd, w * 0.5 + 4, ty0 + 5, title_text, f_title, (2, 6, 13, 220))
    t_box = draw_centered_text(od, w * 0.5, ty0, title_text, f_title, (255, 255, 255, 255))

    # Crisp glacier-blue subtitle (ZERO orange!)
    s_sz = 56 if portrait else 58
    f_sub = load_din(s_sz, weight=700, width=88)
    while s_sz > 34:
        sbb = od.textbbox((0, 0), sub_text, font=f_sub)
        if (sbb[2] - sbb[0]) <= int(w * 0.90):
            break
        s_sz -= 2
        f_sub = load_din(s_sz, weight=700, width=88)
    sy0 = t_box[3] + (20 if portrait else 18)
    draw_centered_text(sd, w * 0.5 + 3, sy0 + 3, sub_text, f_sub, (2, 6, 13, 220))
    draw_centered_text(od, w * 0.5, sy0, sub_text, f_sub, (*ICE_SUB_RGB, 255))

    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    out = Image.alpha_composite(rgba, sh)
    out = Image.alpha_composite(out, ov)
    return out.convert("RGB")


def build_bases_bright_covers(wm_png: Path) -> tuple[dict, dict]:
    """
    1. Miniature Bases (3713706) — Web 4:3 + App 3:4 using our COLLISION-FIXED Cycles renders!
    Uses full-bleed pre-composited bright white studio sweeps (`raw_cover_pile_4x3.png` & `3x4.png`)
    so there are ZERO box seams and the matte-black bases fill ~88% of frame width cleanly!
    """
    render_dir = SUITE_ROOT / "01_Universal_Miniature_Bases" / "renders_rebuild_2026"

    # --- Web 4:3 (2400x1800) ---
    W, H = 2400, 1800
    raw_w = Image.open(render_dir / "raw_cover_pile_4x3.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    top_col = tuple(int(v) for v in np.median(np.asarray(raw_w)[:40, :].reshape(-1, 3), axis=0))
    canvas_w = Image.new("RGB", (W, H), top_col)
    # Shift bases cleanly down 90px so they span y ~ 34%..81% (HUGE hero, zero header/lockup overlap!)
    canvas_w.paste(raw_w.crop((0, 0, W, H - 90)), (0, 90))

    dr = ImageDraw.Draw(canvas_w)
    f_h1 = load_din(208, weight=700, width=82)
    draw_centered_text(dr, W * 0.5, 68, "MINIATURE BASES", f_h1, INK_DARK)

    f_pill = load_din(104, weight=700, width=86)
    p1, p2 = "ALL SIZES ", "15-170mm"
    b1, b2 = dr.textbbox((0, 0), p1, font=f_pill), dr.textbbox((0, 0), p2, font=f_pill)
    tw_p = (b1[2] - b1[0]) + (b2[2] - b2[0])
    th_p = max(b1[3] - b1[1], b2[3] - b2[1])
    px0, px1 = (W - tw_p) // 2 - 48, (W + tw_p) // 2 + 48
    py0, py1 = 276, 276 + th_p + 46
    dr.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=(10, 20, 34))
    tx = (W - tw_p) // 2
    ty = py0 + 23 - b1[1]
    dr.text((tx - b1[0], ty), p1, font=f_pill, fill=(246, 250, 255))
    dr.text((tx + (b1[2] - b1[0]) - b2[0], ty), p2, font=f_pill, fill=ICE_BRIGHT_ACCENT)

    f_sub = load_din(52, weight=700, width=88)
    draw_centered_text(dr, W * 0.5, py1 + 26, "MAGNET + PENNY SLOTS  •  51 FILLED PLATES + MAKER", f_sub, (30, 44, 64))

    # Measure actual matte-black bases bottom Y cleanly
    arr_w = np.asarray(canvas_w, dtype=np.float32)
    lum_w = 0.299 * arr_w[..., 0] + 0.587 * arr_w[..., 1] + 0.114 * arr_w[..., 2]
    bys_w, _ = np.where((lum_w < 195.0) & (np.arange(H)[:, None] > 500))
    hero_bot_w = float(bys_w.max()) / float(H) if len(bys_w) else 0.81

    out_web_img, m_web = apply_grimdad_cover_lockup(
        canvas_w,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=hero_bot_w,
    )
    out_web_p = OUT_DIR / "01_Miniature_Bases_3713706_Cover_Web_4x3_2400x1800.jpg"
    out_web_img.save(out_web_p, quality=95)

    # --- App 3:4 (1800x2400) ---
    AW, AH = 1800, 2400
    raw_a = Image.open(render_dir / "raw_cover_pile_3x4.png").convert("RGB").resize((AW, AH), Image.Resampling.LANCZOS)
    top_col_a = tuple(int(v) for v in np.median(np.asarray(raw_a)[:40, :].reshape(-1, 3), axis=0))
    canvas_a = Image.new("RGB", (AW, AH), top_col_a)
    # Shift bases gently down 155px so they sit centered cleanly below the stacked headline & well above lockup!
    canvas_a.paste(raw_a.crop((0, 0, AW, AH - 155)), (0, 155))

    dra = ImageDraw.Draw(canvas_a)
    f_ah1 = load_din(222, weight=700, width=80)
    draw_centered_text(dra, AW * 0.5, 112, "MINIATURE", f_ah1, INK_DARK)
    draw_centered_text(dra, AW * 0.5, 310, "BASES", f_ah1, INK_DARK)

    f_apill = load_din(112, weight=700, width=84)
    b1, b2 = dra.textbbox((0, 0), p1, font=f_apill), dra.textbbox((0, 0), p2, font=f_apill)
    tw_p = (b1[2] - b1[0]) + (b2[2] - b2[0])
    th_p = max(b1[3] - b1[1], b2[3] - b2[1])
    px0, px1 = (AW - tw_p) // 2 - 48, (AW + tw_p) // 2 + 48
    py0, py1 = 524, 524 + th_p + 46
    dra.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=(10, 20, 34))
    tx = (AW - tw_p) // 2
    ty = py0 + 23 - b1[1]
    dra.text((tx - b1[0], ty), p1, font=f_apill, fill=(246, 250, 255))
    dra.text((tx + (b1[2] - b1[0]) - b2[0], ty), p2, font=f_apill, fill=ICE_BRIGHT_ACCENT)

    f_asub = load_din(48, weight=700, width=88)
    draw_centered_text(dra, AW * 0.5, py1 + 26, "MAGNET + PENNY SLOTS  •  51 FILLED PLATES + MAKER", f_asub, (30, 44, 64))

    f_spec = load_din(46, weight=700, width=86)
    draw_centered_text(dra, AW * 0.5, 1875, "ROUND  •  OVAL  •  SQUARE  •  HEX  |  256mm + A1 MINI", f_spec, (22, 42, 68))

    arr_a = np.asarray(canvas_a, dtype=np.float32)
    lum_a = 0.299 * arr_a[..., 0] + 0.587 * arr_a[..., 1] + 0.114 * arr_a[..., 2]
    bys_a, _ = np.where((lum_a < 195.0) & (np.arange(AH)[:, None] > 760) & (np.arange(AH)[:, None] < 1860))
    hero_bot_a = max(float(bys_a.max()) / float(AH) if len(bys_a) else 0.78, 1930 / float(AH))

    out_app_img, m_app = apply_grimdad_cover_lockup(
        canvas_a,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=hero_bot_a,
    )
    out_app_p = OUT_DIR / "01_Miniature_Bases_3713706_Cover_App_3x4_1800x2400.jpg"
    out_app_img.save(out_app_p, quality=95)
    return (
        {"file": out_web_p.name, "hero_bot_frac": round(hero_bot_w, 3), **asdict(m_web)},
        {"file": out_app_p.name, "hero_bot_frac": round(hero_bot_a, 3), **asdict(m_app)},
    )


def build_dark_studio_suite_pair(
    wm_png: Path,
    src_photo: Path,
    file_prefix: str,
    pill_web: str,
    title_web: str,
    sub_web: str,
    pill_app: str,
    title_app: str,
    sub_app: str,
    web_band: tuple[float, float] = (0.245, 0.855),
    app_band: tuple[float, float] = (0.235, 0.835),
) -> tuple[dict, dict]:
    """Build matched Web 4:3 + App 3:4 GrimDad covers from clean un-annotated real-print studio photo."""
    # Web 4:3 (2400x1800)
    framed_w, bot_w = _place_studio_photo_on_canvas(src_photo, 2400, 1800, web_band[0], web_band[1], margin_x_frac=0.045)
    hdr_w = _draw_dark_grimdad_header(framed_w, pill_web, title_web, sub_web)
    final_w, m_w = apply_grimdad_cover_lockup(
        hdr_w,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=bot_w,
    )
    p_w = OUT_DIR / f"{file_prefix}_Cover_Web_4x3_2400x1800.jpg"
    final_w.save(p_w, quality=95)

    # App 3:4 (1800x2400)
    framed_a, bot_a = _place_studio_photo_on_canvas(src_photo, 1800, 2400, app_band[0], app_band[1], margin_x_frac=0.04)
    hdr_a = _draw_dark_grimdad_header(framed_a, pill_app, title_app, sub_app)
    final_a, m_a = apply_grimdad_cover_lockup(
        hdr_a,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=bot_a,
    )
    p_a = OUT_DIR / f"{file_prefix}_Cover_App_3x4_1800x2400.jpg"
    final_a.save(p_a, quality=95)

    return (
        {"file": p_w.name, "hero_bot_frac": round(bot_w, 3), **asdict(m_w)},
        {"file": p_a.name, "hero_bot_frac": round(bot_a, 3), **asdict(m_a)},
    )


def build_all_8_review_sheet(entries: list[dict], out_png: Path) -> None:
    """Master 8-Cover Visual Review Sheet (4 rows x [Web 4:3 + App 3:4] with proposed titles & metrics)."""
    W, H = 2400, 2760
    sheet = Image.new("RGB", (W, H), (9, 14, 23))
    dr = ImageDraw.Draw(sheet)
    f_h = ImageFont.truetype(FONT_BAHN, 44)
    f_s = ImageFont.truetype(FONT_BAHN, 23)
    f_m = ImageFont.truetype(FONT_BAHN, 21)
    f_sm = ImageFont.truetype(FONT_BAHN, 18)

    dr.rectangle([0, 0, W, 120], fill=(5, 10, 18))
    dr.line([(0, 120), (W, 120)], fill=(76, 144, 208), width=3)
    dr.text((44, 20), "GRIMDAD RETROFIT COVERS — ALL 8 COVERS (4 MODELS x WEB 4:3 & APP 3:4)", font=f_h, fill=(236, 246, 255))
    dr.text((44, 72), "Canonical grimdad_lockup.py (8.8% Height, Bottom-Left Dark Gradient Band, Blue Only, Zero Hero Overlap) — For Cooper Audit & Kevin Approval", font=f_s, fill=(134, 194, 246))

    y = 148
    row_h = 636
    for idx, e in enumerate(entries, start=1):
        dr.rounded_rectangle([36, y, W - 36, y + row_h - 16], radius=14, fill=(15, 22, 34), outline=(58, 106, 156), width=2)
        title_line = f"{idx}. {e['proposed_title']} ({len(e['proposed_title'])} chars)  |  Model ID: {e['model_id']}"
        dr.text((60, y + 14), title_line, font=f_m, fill=(224, 242, 255))
        meta = (
            f"Web 4:3 lockup={e['web']['lockup_height_frac']*100:.1f}% (hero bottom={e['web']['hero_bot_frac']*100:.1f}%)   |   "
            f"App 3:4 lockup={e['app']['lockup_height_frac']*100:.1f}% (hero bottom={e['app']['hero_bot_frac']*100:.1f}%)   |   ZERO HERO OVERLAP"
        )
        dr.text((60, y + 44), meta, font=f_sm, fill=(136, 194, 244))

        im_w = Image.open(OUT_DIR / e["web"]["file"]).convert("RGB").resize((680, 510), Image.Resampling.LANCZOS)
        im_a = Image.open(OUT_DIR / e["app"]["file"]).convert("RGB").resize((382, 510), Image.Resampling.LANCZOS)

        # Zoomed lockup check box right alongside App 3:4!
        im_w_full = Image.open(OUT_DIR / e["web"]["file"]).convert("RGB")
        lock_crop = im_w_full.crop((0, 1340, 760, 1800)).resize((840, 510), Image.Resampling.LANCZOS)

        sheet.paste(im_w, (60, y + 82))
        dr.rectangle([59, y + 81, 60 + 681, y + 82 + 511], outline=(84, 134, 184), width=2)

        sheet.paste(im_a, (776, y + 82))
        dr.rectangle([775, y + 81, 776 + 383, y + 82 + 511], outline=(84, 134, 184), width=2)

        sheet.paste(lock_crop, (1194, y + 82))
        dr.rectangle([1193, y + 81, 1194 + 841, y + 82 + 511], outline=(84, 134, 184), width=2)

        # Compact file name tag on far right column
        fx = 2056
        dr.text((fx, y + 92), "STAGED FILES:", font=f_sm, fill=(166, 210, 248))
        dr.text((fx, y + 124), "Web 4:3:", font=f_sm, fill=(130, 174, 214))
        dr.text((fx, y + 148), e["web"]["file"][:26], font=f_sm, fill=(214, 228, 242))
        dr.text((fx, y + 172), e["web"]["file"][26:], font=f_sm, fill=(214, 228, 242))
        dr.text((fx, y + 220), "App 3:4:", font=f_sm, fill=(130, 174, 214))
        dr.text((fx, y + 244), e["app"]["file"][:26], font=f_sm, fill=(214, 228, 242))
        dr.text((fx, y + 268), e["app"]["file"][26:], font=f_sm, fill=(214, 228, 242))
        dr.text((fx, y + 332), "LOCKUP ZOOM:", font=f_sm, fill=(166, 210, 248))
        dr.text((fx, y + 358), "Bottom-left 1:1", font=f_sm, fill=(200, 220, 240))
        dr.text((fx, y + 382), "clearance check", font=f_sm, fill=(200, 220, 240))

        y += row_h

    sheet.save(out_png)


def build_all_5_collection_thumbnail_sheet(entries: list[dict], out_png: Path) -> None:
    """
    Full GrimDad Tabletop Collection Thumbnail Test (MW_502 Pilot + All 4 Retrofit Models = 5 Models!):
      - Row 1: Simulated MakerWorld Collection Grid (all 5 cards side-by-side at real browser card width 360x270!)
      - Row 2: 240x180 medium feed thumbnails (all 5)
      - Row 3: 120x90 ultra-small mobile/sidebar thumbnails (all 5) + App 3:4 180x240 cards (all 4 retrofits)
    """
    W, H = 2040, 1340
    canvas = Image.new("RGB", (W, H), (242, 245, 249))
    dr = ImageDraw.Draw(canvas)
    f_h = ImageFont.truetype(FONT_BAHN, 34)
    f_s = ImageFont.truetype(FONT_BAHN, 21)
    f_m = ImageFont.truetype(FONT_BAHN, 17)

    dr.rectangle([0, 0, W, 108], fill=(10, 17, 28))
    dr.text((40, 22), "GRIMDAD TABLETOP COLLECTION — 5-MODEL THUMBNAIL & SHELF COHESION TEST", font=f_h, fill=(232, 244, 255))
    dr.text((40, 64), "MW_502 Pilot + 4 Approved Retrofits  |  360px / 240px / 120px Web Cards + 180x240 App Cards  |  Consistent 8.8% Bottom-Left GrimDad Lockup", font=f_s, fill=(134, 194, 244))

    models = [
        {"label": "PILOT: MW_502 Scatter", "web_path": MW502_PILOT_WEB},
        *[
            {"label": e["short_label"], "web_path": OUT_DIR / e["web"]["file"], "app_path": OUT_DIR / e["app"]["file"]}
            for e in entries
        ],
    ]

    # Row 1: 360x270 (All 5 side-by-side — simulates the real GrimDad Tabletop Collection page!)
    dr.text((40, 128), "1. GRIMDAD TABLETOP COLLECTION SHELF SIMULATION (5 CARDS @ 360x270px NATIVE)", font=f_s, fill=(18, 32, 52))
    x = 40
    for m in models:
        im = Image.open(m["web_path"]).convert("RGB").resize((360, 270), Image.Resampling.LANCZOS)
        dr.rectangle([x - 2, 166, x + 362, 168 + 272], outline=(182, 196, 212), width=2)
        canvas.paste(im, (x, 168))
        dr.text((x, 446), m["label"], font=f_m, fill=(24, 40, 62))
        x += 396

    # Row 2: 240x180 feed thumbnails (all 5)
    dr.text((40, 494), "2. STANDARD FEED THUMBNAILS (240x180px NATIVE 1:1)", font=f_s, fill=(18, 32, 52))
    x = 40
    for m in models:
        im = Image.open(m["web_path"]).convert("RGB").resize((240, 180), Image.Resampling.LANCZOS)
        dr.rectangle([x - 2, 532, x + 242, 534 + 182], outline=(182, 196, 212), width=2)
        canvas.paste(im, (x, 534))
        dr.text((x, 722), f"{m['label']} (240w)", font=f_m, fill=(32, 48, 70))
        x += 396

    # Row 3 Left: 120x90 ultra-small thumbnails (all 5)
    dr.text((40, 774), "3. ULTRA-SMALL 120x90px THUMBNAILS (ALL 5)  +  MOBILE APP 3:4 CARDS (220x293px)", font=f_s, fill=(18, 32, 52))
    short_120 = ["MW_502", "Bases", "Converters", "Trays", "Plinths"]
    x = 40
    for m, s_lbl in zip(models, short_120):
        im = Image.open(m["web_path"]).convert("RGB").resize((120, 90), Image.Resampling.LANCZOS)
        dr.rectangle([x - 2, 818, x + 122, 820 + 92], outline=(182, 196, 212), width=2)
        canvas.paste(im, (x, 820))
        dr.text((x, 918), s_lbl, font=f_m, fill=(32, 48, 70))
        x += 172

    # 3x nearest-neighbor zoom of bottom-left from 360px card across all 4 new retrofits
    dr.rounded_rectangle([40, 968, 920, 1298], radius=10, fill=(14, 21, 33), outline=(66, 122, 178), width=2)
    dr.text((60, 982), "3x PIXEL ZOOM OF LOCKUP CORNERS (FROM 360px CARDS)", font=f_m, fill=(180, 222, 255))
    zx, zy = 60, 1018
    for idx, e in enumerate(entries):
        im360 = Image.open(OUT_DIR / e["web"]["file"]).convert("RGB").resize((360, 270), Image.Resampling.LANCZOS)
        crop = im360.crop((0, 216, 130, 270)).resize((390, 114), Image.Resampling.NEAREST)
        cx = zx + (idx % 2) * 420
        cy = zy + (idx // 2) * 136
        canvas.paste(crop, (cx, cy))
        dr.rectangle([cx - 1, cy - 1, cx + 391, cy + 115], outline=(76, 124, 172), width=1)

    # Row 3 Right: All 4 App 3:4 Mobile Cards @ 180x240px + 220x293 preview!
    ax = 965
    for e in entries:
        im_a = Image.open(OUT_DIR / e["app"]["file"]).convert("RGB").resize((220, 293), Image.Resampling.LANCZOS)
        dr.rectangle([ax - 2, 818, ax + 222, 820 + 295], outline=(182, 196, 212), width=2)
        canvas.paste(im_a, (ax, 820))
        dr.text((ax, 1122), f"{e['short_label']} App 3:4", font=f_m, fill=(24, 40, 62))
        ax += 256

    canvas.save(out_png)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wm_png = default_wordmark_png_path()

    # 1. Miniature Bases (3713706) — collision-fixed bright cover art
    m_bases_w, m_bases_a = build_bases_bright_covers(wm_png)

    # 2. Base Size Converters (3714660) — real print hero photo
    m_conv_w, m_conv_a = build_dark_studio_suite_pair(
        wm_png=wm_png,
        src_photo=SUITE_ROOT / "03_Base_Size_Converters" / "MakerWorld_Ready" / "03_RealLife_1_FourConverters_3Q_Stage_4x3.jpg",
        file_prefix="02_Base_Size_Converters_3714660",
        pill_web="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_web="BASE SIZE CONVERTERS",
        sub_web="15-160mm  •  ROUND, SQUARE & CLIP-ON RINGS",
        pill_app="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_app="BASE CONVERTERS",
        sub_app="15-160mm  •  ROUND, SQUARE & RINGS",
        web_band=(0.255, 0.855),
        app_band=(0.245, 0.820),
    )

    # 3. Movement Trays (3714475) — real print hero photo
    m_tray_w, m_tray_a = build_dark_studio_suite_pair(
        wm_png=wm_png,
        src_photo=SUITE_ROOT / "02_Parametric_Movement_Trays" / "MakerWorld_Ready" / "03_RealLife_1_DualTrays_HeroAngle_4x3.jpg",
        file_prefix="03_Movement_Trays_3714475",
        pill_web="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_web="WARGAME MOVEMENT TRAYS",
        sub_web="15-170mm  •  GRID, STAGGERED & MAGNETS",
        pill_app="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_app="MOVEMENT TRAYS",
        sub_app="15-170mm  •  GRID, STAGGERED & MAGNETS",
        web_band=(0.240, 0.858),
        app_band=(0.240, 0.820),
    )

    # 4. Display Plinths & Flight Stands (3714625) — real print hero photo
    m_plinth_w, m_plinth_a = build_dark_studio_suite_pair(
        wm_png=wm_png,
        src_photo=SUITE_ROOT / "04_Display_Plinths_And_Flight_Stands" / "MakerWorld_Ready" / "03_RealLife_1_Plinth_And_FlightStand_Hero_4x3.jpg",
        file_prefix="04_Display_Plinths_3714625",
        pill_web="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_web="PLINTHS & FLIGHT STANDS",
        sub_web="CUSTOM NAMEPLATES  •  CURVED STEMS & MAGNETS",
        pill_app="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
        title_app="PLINTHS & STANDS",
        sub_app="CUSTOM NAMEPLATES  •  CURVED FLIGHT STEMS",
        web_band=(0.248, 0.855),
        app_band=(0.245, 0.825),
    )

    entries = [
        {
            "model_id": "3713706",
            "folder_key": "01_Universal_Miniature_Bases",
            "short_label": "Bases (3713706)",
            "proposed_title": "Miniature Bases 15-170mm Maker | GrimDad",
            "web": m_bases_w,
            "app": m_bases_a,
        },
        {
            "model_id": "3714660",
            "folder_key": "03_Base_Size_Converters",
            "short_label": "Converters (3714660)",
            "proposed_title": "Base Size Converters & Rings | GrimDad",
            "web": m_conv_w,
            "app": m_conv_a,
        },
        {
            "model_id": "3714475",
            "folder_key": "02_Parametric_Movement_Trays",
            "short_label": "Trays (3714475)",
            "proposed_title": "Wargaming Movement Trays 15-170mm | GrimDad",
            "web": m_tray_w,
            "app": m_tray_a,
        },
        {
            "model_id": "3714625",
            "folder_key": "04_Display_Plinths_And_Flight_Stands",
            "short_label": "Plinths (3714625)",
            "proposed_title": "Display Plinths & Flight Stands | GrimDad",
            "web": m_plinth_w,
            "app": m_plinth_a,
        },
    ]

    # Verify every single cover matches exact 8.8% lockup height and zero hero overlap
    for e in entries:
        for k in ("web", "app"):
            mm = e[k]
            assert 0.070 <= mm["lockup_height_frac"] <= 0.090, f"{mm['file']} lockup out of 7-9%!"
            lock_top_frac = mm["lockup_bbox"][1] / float(mm["cover_size"][1])
            assert mm["hero_bot_frac"] < lock_top_frac - 0.015, (
                f"{mm['file']} hero bottom {mm['hero_bot_frac']} too close to lockup top {lock_top_frac}!"
            )

    review_p = OUT_DIR / "00_ALL_8_RETROFIT_COVERS_REVIEW_SHEET.png"
    thumb_p = OUT_DIR / "00_ALL_8_RETROFIT_COVERS_THUMBNAIL_TEST.png"
    build_all_8_review_sheet(entries, review_p)
    build_all_5_collection_thumbnail_sheet(entries, thumb_p)

    manifest = {
        "out_dir": str(OUT_DIR),
        "lockup_module": "cosplaydad/media/grimdad_lockup.py",
        "lockup_height_target": "8.8% (matching MW_502 pilot)",
        "live_listings_modified": 0,
        "covers": entries,
        "review_sheet": review_p.name,
        "thumbnail_test": thumb_p.name,
    }
    (OUT_DIR / "RETROFIT_COVERS_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
