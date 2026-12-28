#!/usr/bin/env python3
"""
GrimDad Cover Lockup Template (`cosplaydad.media.grimdad_lockup`)
=================================================================
Reusable cover lockup engine enforcing the GrimDad Brand Sheet & Logo Brief:
  - Bottom-left placement on a soft midnight-blue dark gradient band across the
    bottom of the cover photo (smooth Hermite fade; automatically adapts backing
    strength on bright covers so readability never drops).
  - Full frosted gothic-metal GrimDad wordmark with clean "by CosplayDad3D"
    subtitle small underneath.
  - Lockup height strictly enforced within 7-9% of cover height (default 8.0%).
  - Identical position & scale on every GrimDad cover (Web 4:3 and App 3:4).
  - Blue family ONLY (zero orange).
  - Never overlaps the hero or its base (supports hero bottom-Y clearance check).

APPROVED by Kevin (2026-12-27): standing lockup for all GrimDad tabletop/miniature
covers (`MW_500+` and approved tabletop suite covers); also wired into
`cosplaydad.media.cover_style_engine.CoverSpec(brand="grimdad")`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.config import find_drive_root

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"

# Brand-locked geometry ratios (identical on every GrimDad cover!)
DEFAULT_LOCKUP_HEIGHT_FRAC: float = 0.088  # 8.8% of cover height (brief spec: 7-9%, max thumbnail readability!)
MIN_LOCKUP_HEIGHT_FRAC: float = 0.070
MAX_LOCKUP_HEIGHT_FRAC: float = 0.090
DEFAULT_LEFT_INSET_FRAC: float = 0.026     # 2.6% from left edge (62px on 2400w, 47px on 1800w)
DEFAULT_BOTTOM_INSET_FRAC: float = 0.020   # 2.0% from bottom edge (36px on 1800h, 48px on 2400h)

# Deep glacier-obsidian blue gradient band RGB (BLUE ONLY - ZERO ORANGE)
BAND_DARK_RGB: tuple[int, int, int] = (5, 11, 20)
BYLINE_RGB: tuple[int, int, int] = (212, 232, 250)


@dataclass(frozen=True)
class GrimDadLockupMetrics:
    cover_size: tuple[int, int]
    lockup_bbox: tuple[int, int, int, int]  # (x0, y0, x1, y1) covering wordmark + byline
    wordmark_bbox: tuple[int, int, int, int]
    byline_bbox: tuple[int, int, int, int]
    lockup_height_frac: float
    bottom_band_top_y: int
    detected_bg_lum: float
    bright_cover_boost: bool


def default_wordmark_png_path() -> Path:
    """Resolve the canonical transparent Full Metal GrimDad wordmark PNG on Google Drive."""
    drive = find_drive_root()
    p = (
        drive
        / "00_Shared_Assets"
        / "Brand_GrimDad"
        / "01_Full_Metal_Wordmark"
        / "GrimDad_Wordmark_Full_Metal_2000w.png"
    )
    if p.is_file():
        return p
    return (
        drive
        / "00_Shared_Assets"
        / "Brand_GrimDad"
        / "01_Full_Metal_Wordmark"
        / "GrimDad_Wordmark_Full_Metal_4000w.png"
    )


def _load_byline_font(size_px: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_BAHN, max(10, int(size_px)))
    try:
        f.set_variation_by_axes([600, 96])
    except Exception:
        pass
    return f


def _trim_rgba_alpha(im: Image.Image, alpha_thresh: int = 8) -> Image.Image:
    """Trim outer transparent margin so lockup height math reflects exact visual pixels."""
    arr = np.asarray(im.convert("RGBA"))
    ys, xs = np.where(arr[..., 3] > alpha_thresh)
    if len(xs) == 0:
        return im.convert("RGBA")
    return im.convert("RGBA").crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def apply_grimdad_cover_lockup(
    cover_img: Image.Image,
    wordmark_png: Path | str | None = None,
    lockup_height_frac: float = DEFAULT_LOCKUP_HEIGHT_FRAC,
    left_inset_frac: float = DEFAULT_LEFT_INSET_FRAC,
    bottom_inset_frac: float = DEFAULT_BOTTOM_INSET_FRAC,
    byline_text: str = "by CosplayDad3D",
    hero_bottom_y_frac: float | None = None,
) -> tuple[Image.Image, GrimDadLockupMetrics]:
    """
    Composite the canonical GrimDad bottom-left cover lockup onto any cover image
    (Web 4:3 2400x1800, App 3:4 1800x2400, or custom size) with:
      - Soft midnight-blue obsidian gradient band across the bottom
      - Full frosted gothic-metal GrimDad wordmark
      - Small, crisp 'by CosplayDad3D' underneath
      - Strict 7-9% lockup height enforcement
      - Optional hero clearance verification (raises ValueError if lockup overlaps hero!)
    """
    if not (MIN_LOCKUP_HEIGHT_FRAC <= lockup_height_frac <= MAX_LOCKUP_HEIGHT_FRAC):
        raise ValueError(
            f"lockup_height_frac={lockup_height_frac:.3f} violates GrimDad brief "
            f"[{MIN_LOCKUP_HEIGHT_FRAC:.2f}..{MAX_LOCKUP_HEIGHT_FRAC:.2f}]!"
        )

    wm_path = Path(wordmark_png) if wordmark_png is not None else default_wordmark_png_path()
    if not wm_path.is_file():
        raise FileNotFoundError(f"GrimDad wordmark PNG not found: {wm_path}")

    base = cover_img.convert("RGB")
    w, h = base.size

    # Measure bottom-left zone luminance to smoothly adapt gradient band strength on bright covers
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    zone_y0 = int(round(h * (1.0 - lockup_height_frac - bottom_inset_frac - 0.04)))
    bl_lum = float(lum[zone_y0:, : int(round(w * 0.36))].mean())
    bright_cover = bl_lum > 110.0

    # Exact target pixel heights for wordmark + gap + byline = exact lockup_height_frac * h
    total_lockup_h = int(round(h * lockup_height_frac))
    wm_h = int(round(total_lockup_h * 0.775))
    gap_h = max(3, int(round(total_lockup_h * 0.035)))
    by_h_budget = max(12, total_lockup_h - wm_h - gap_h)

    wm_raw = _trim_rgba_alpha(Image.open(wm_path))
    wm_w = max(1, int(round(wm_h * (wm_raw.width / float(wm_raw.height)))))
    wm_scaled = wm_raw.resize((wm_w, wm_h), Image.Resampling.LANCZOS)

    # Bottom-left anchor coordinates
    x0 = int(round(w * left_inset_frac))
    y_bot = h - int(round(h * bottom_inset_frac))
    y_top = y_bot - total_lockup_h

    if hero_bottom_y_frac is not None:
        hero_bot_px = int(round(h * hero_bottom_y_frac))
        if hero_bot_px > y_top - 4:
            raise ValueError(
                f"Hero bottom ({hero_bot_px}px / {hero_bottom_y_frac*100:.1f}%) overlaps "
                f"GrimDad lockup top ({y_top}px / {y_top/h*100:.1f}%)! Reframe hero upward first."
            )

    # 1. Soft midnight-blue obsidian dark gradient band across bottom of cover
    # On bright covers, reach deep dark obsidian smoothly right BEFORE y_top so the entire
    # wordmark sits over rich dark contrast (never grey fog!) while still fading cleanly to pure white
    # well below the hero bases.
    if bright_cover:
        band_top_frac = max(0.75, (y_top / float(h)) - 0.095)
        band_full_frac = max(band_top_frac + 0.04, (y_top / float(h)) - 0.005)
    else:
        band_top_frac = max(0.76, (y_top / float(h)) - 0.062)
        band_full_frac = 1.00
    band_top_y = int(round(h * band_top_frac))

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Full-width smooth Hermite dark gradient band across bottom
    t_band = np.clip((yy - band_top_frac) / max(0.04, band_full_frac - band_top_frac), 0.0, 1.0)
    t_band = t_band * t_band * (3.0 - 2.0 * t_band)
    base_opacity = 0.90 if bright_cover else 0.80
    alpha = t_band * base_opacity

    # Subtle bottom-left obsidian reinforcement on bright covers so top crests pop at 120px thumbnails!
    if bright_cover:
        cx_l = (x0 + wm_w * 0.48) / float(w)
        cy_l = (y_top + total_lockup_h * 0.50) / float(h)
        rx_l = max(0.24, (wm_w * 1.18) / float(w))
        ry_l = max(0.11, (total_lockup_h * 1.40) / float(h))
        r2 = ((xx - cx_l) / rx_l) ** 2 + ((yy - cy_l) / ry_l) ** 2
        bl_boost = np.exp(-1.35 * r2) * np.clip((yy - (band_top_frac - 0.01)) / 0.06, 0.0, 1.0) * 0.52
        alpha = np.clip(alpha + bl_boost * (1.0 - alpha), 0.0, 0.95)

    dark_vec = np.array(BAND_DARK_RGB, dtype=np.float32)[None, None, :]
    blended = arr * (1.0 - alpha[..., None]) + dark_vec * alpha[..., None]
    out_rgba = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # 2. Composite crisp Full Metal GrimDad wordmark
    out_rgba.alpha_composite(wm_scaled, (x0, y_top))

    # 3. Render small restrained "by CosplayDad3D" directly underneath (aligned cleanly to G stem)
    # Size font so exact rendered glyph height fits cleanly inside by_h_budget
    font_sz = max(12, int(round(by_h_budget * 1.18)))
    font = _load_byline_font(font_sz)
    tmp_draw = ImageDraw.Draw(out_rgba)
    while font_sz > 10:
        bb = tmp_draw.textbbox((0, 0), byline_text, font=font)
        if (bb[3] - bb[1]) <= by_h_budget and (bb[2] - bb[0]) <= int(wm_w * 0.72):
            break
        font_sz -= 1
        font = _load_byline_font(font_sz)

    bb = tmp_draw.textbbox((0, 0), byline_text, font=font)
    txt_w = bb[2] - bb[0]
    txt_h = bb[3] - bb[1]
    # Align optically under the left body of the wordmark (past the protruding left G blade spike)
    tx = x0 + int(round(wm_w * 0.032))
    ty_visual = y_top + wm_h + gap_h
    ty_draw = ty_visual - bb[1]

    # Subtle dark shadow + crisp cool silver-ice text (zero orange!)
    txt_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    sh_off = max(1, int(round(font_sz * 0.07)))
    td.text((tx + sh_off, ty_draw + sh_off), byline_text, font=font, fill=(2, 6, 13, 230))
    td.text((tx, ty_draw), byline_text, font=font, fill=(*BYLINE_RGB, 245))
    out_rgba = Image.alpha_composite(out_rgba, txt_layer)

    actual_bot = ty_visual + txt_h
    actual_h_frac = (actual_bot - y_top) / float(h)
    metrics = GrimDadLockupMetrics(
        cover_size=(w, h),
        lockup_bbox=(x0, y_top, max(x0 + wm_w, tx + txt_w), actual_bot),
        wordmark_bbox=(x0, y_top, x0 + wm_w, y_top + wm_h),
        byline_bbox=(tx, ty_visual, tx + txt_w, actual_bot),
        lockup_height_frac=round(actual_h_frac, 4),
        bottom_band_top_y=band_top_y,
        detected_bg_lum=round(bl_lum, 1),
        bright_cover_boost=bright_cover,
    )
    return out_rgba.convert("RGB"), metrics
