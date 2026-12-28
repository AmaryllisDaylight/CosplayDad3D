#!/usr/bin/env python3
"""
@CosplayDad3D — MakerWorld Category Cover Style Engine (v2.0)
=============================================================
Unified, repeatable cover-generation engine enforcing the @CosplayDad3D visual
brand while creating unmistakable category & sibling separation at 120px
thumbnail size.

Core Brand Identity (preserved across every branded cover):
  - Rich dark studio / atmospheric background
  - Giant pure-white condensed all-caps title (`Bahnschrift Bold Condensed`)
  - Category-accented pill badge, subtitle, and directional studio rim light

Category Accent Color Map (5 high-separation hue bands):
  - `ornaments`     -> Heirloom Gold   (#F5CE57 pill / #F9DC7E sub)
  - `shelf_sitters` -> Warm Amber      (#EB7A14 pill / #FFAE52 sub)
  - `mini_utility`  -> Emerald Green   (#14CA76 pill / #42EB9B sub)
  - `cosplay_props` -> Electric Cyan   (#22D3EE pill / #67E8F9 sub)
  - `lamps_led`     -> Vibrant Magenta (#F43F8E pill / #FF85BC sub)

Composition Rotation System (no two sibling covers back-to-back share a layout):
  - `top_center`        : Centered hero (75-85% frame height) + classic top-centered header
  - `left_split`        : Hero pushed off-center right (75-85% height) + left-aligned editorial header
  - `right_split`       : Hero pushed off-center left (75-85% height) + right-aligned editorial header
  - `macro_bleed`       : Tight detail crop (80-85% frame height, unclipped) + compact high-impact header
  - `lifestyle_context` : In-context real environment (hero fills 75-85% height)
  - `three_quarter`     : Dynamic 3/4 perspective angle (75-85% frame height) with directional rim light

Hero Framing Standard (enforced for all MakerWorld Web 4:3 and App 3:4 covers):
  - Hero product MUST fill **75-85% of frame height** (`HERO_HEIGHT_MIN_FRAC = 0.75`,
    `HERO_HEIGHT_MAX_FRAC = 0.85`), with the full product inside frame (small clean margin,
    zero clipping) and visually verified at 120px thumbnail width before packaging.

Every generated cover can be verified at exact 120px thumbnail width via
`build_thumbnail_test_sheet()` and `build_before_after_sheet()`.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Standing MakerWorld Cover Framing Standard: hero product fills 75-85% of frame height.
HERO_HEIGHT_MIN_FRAC: float = 0.75
HERO_HEIGHT_MAX_FRAC: float = 0.85
HERO_HEIGHT_TARGET_FRAC: float = 0.80

CategoryKey = Literal[
    "ornaments",
    "shelf_sitters",
    "mini_utility",
    "cosplay_props",
    "lamps_led",
]

LayoutMode = Literal[
    "top_center",
    "left_split",
    "right_split",
    "macro_bleed",
    "lifestyle_context",
    "three_quarter",
]


@dataclass(frozen=True)
class CategoryTheme:
    key: CategoryKey
    label: str
    accent_name: str
    pill_bg: tuple[int, int, int]
    pill_fg: tuple[int, int, int]
    subtitle_rgb: tuple[int, int, int]
    rim_rgb: tuple[int, int, int]
    bg_tint_rgb: tuple[int, int, int]
    bottom_border_rgb: tuple[int, int, int]

    @property
    def pill_hex(self) -> str:
        return "#{:02X}{:02X}{:02X}".format(*self.pill_bg)

    @property
    def subtitle_hex(self) -> str:
        return "#{:02X}{:02X}{:02X}".format(*self.subtitle_rgb)

    @property
    def rim_hex(self) -> str:
        return "#{:02X}{:02X}{:02X}".format(*self.rim_rgb)


CATEGORY_THEMES: dict[CategoryKey, CategoryTheme] = {
    "ornaments": CategoryTheme(
        key="ornaments",
        label="Ornaments / Baubles",
        accent_name="Heirloom Gold",
        pill_bg=(245, 206, 87),       # #F5CE57 luminous heirloom gold
        pill_fg=(24, 16, 4),          # dark espresso (12.4:1 contrast)
        subtitle_rgb=(249, 220, 126), # #F9DC7E warm champagne gold
        rim_rgb=(248, 202, 78),       # #F8CA4E gold rim
        bg_tint_rgb=(17, 14, 8),      # #110E08 dark warm obsidian
        bottom_border_rgb=(245, 206, 87),
    ),
    "shelf_sitters": CategoryTheme(
        key="shelf_sitters",
        label="Shelf / Book Sitters",
        accent_name="Warm Amber",
        pill_bg=(235, 122, 20),       # #EB7A14 rich warm amber
        pill_fg=(22, 9, 2),           # deep umber (7.4:1 contrast)
        subtitle_rgb=(255, 174, 82),  # #FFAE52 glowing hearth amber
        rim_rgb=(245, 134, 34),       # #F58622 amber rim
        bg_tint_rgb=(20, 12, 8),      # #140C08 warm espresso-obsidian
        bottom_border_rgb=(235, 122, 20),
    ),
    "mini_utility": CategoryTheme(
        key="mini_utility",
        label="Miniature Utility / Parametric",
        accent_name="Emerald Green",
        pill_bg=(20, 202, 118),       # #14CA76 MakerWorld emerald
        pill_fg=(7, 24, 15),          # deep forest black (9.5:1 contrast)
        subtitle_rgb=(72, 236, 158),  # #48EC9E crisp emerald green
        rim_rgb=(28, 222, 132),       # #1CDE84 emerald rim
        bg_tint_rgb=(8, 18, 13),      # #08120D deep slate-emerald
        bottom_border_rgb=(20, 202, 118),
    ),
    "cosplay_props": CategoryTheme(
        key="cosplay_props",
        label="Cosplay Armor / Props",
        accent_name="Electric Cyan",
        pill_bg=(34, 211, 238),       # #22D3EE electric cyan
        pill_fg=(5, 24, 32),          # deep abyssal teal (11.2:1 contrast)
        subtitle_rgb=(103, 232, 249), # #67E8F9 luminous ice-cyan
        rim_rgb=(38, 216, 248),       # #26D8F8 cyan rim
        bg_tint_rgb=(7, 16, 22),      # #071016 deep obsidian-cyan
        bottom_border_rgb=(34, 211, 238),
    ),
    "lamps_led": CategoryTheme(
        key="lamps_led",
        label="Lamps / LED",
        accent_name="Vibrant Magenta",
        pill_bg=(244, 63, 142),       # #F43F8E vibrant electric magenta
        pill_fg=(255, 252, 254),      # pure crisp white
        subtitle_rgb=(255, 133, 188), # #FF85BC glowing magenta-pink
        rim_rgb=(248, 72, 158),       # #F8489E magenta rim
        bg_tint_rgb=(20, 8, 17),      # #140811 deep velvet-plum
        bottom_border_rgb=(244, 63, 142),
    ),
}


@dataclass
class CoverSpec:
    model_id: str
    model_name: str
    category: CategoryKey
    layout: LayoutMode
    src_path: str
    badge_text: str
    title_text: str
    sub_text: str
    bottom_pills: list[str] | None = None
    # Framing controls (4:3 Web)
    focus_xy: tuple[float, float] = (0.50, 0.50)
    zoom: float = 1.0
    pad_top: float = 0.10
    pad_bot: float = 0.0
    pad_left: float = 0.0
    pad_right: float = 0.0
    # Optional custom 3:4 App framing override
    app_focus_xy: tuple[float, float] | None = None
    app_zoom: float | None = None
    # Precision hero-height framing (standing rule: hero fills 75-85% of frame height, unclipped)
    auto_fit_hero_height: bool = False
    target_hero_height_frac: float = HERO_HEIGHT_TARGET_FRAC
    app_target_hero_height_frac: float | None = None
    hero_bbox_override: tuple[int, int, int, int] | None = None
    hero_x_center: float | None = None
    hero_y_center: float | None = None
    app_hero_x_center: float | None = None
    app_hero_y_center: float | None = None
    hero_margin_frac: float = 0.03
    compact_header: bool = False
    allow_multiline_top_title: bool = False
    split_col_frac: float = 0.45
    # Lighting & atmosphere grading
    rim_rgb: tuple[int, int, int] | None = None        # Override category rim RGB (e.g., per-bauble!)
    rim_direction: Literal["left", "right", "top", "both", "radial", "none"] = "left"
    rim_strength: float = 0.42
    key_rgb: tuple[int, int, int] | None = None        # Optional warm/neutral key tint on opposite side
    key_strength: float = 0.0
    bg_tint_rgb: tuple[int, int, int] | None = None    # Override backdrop tint RGB
    bg_glow_rgb: tuple[int, int, int] | None = None    # Subtle radial atmospheric glow behind hero
    bg_glow_center: tuple[float, float] = (0.50, 0.56)
    bg_glow_strength: float = 0.30
    scrim_opacity: float = 0.88
    scrim_frac: float = 0.30
    contrast: float = 1.06
    saturation: float = 1.05
    brightness: float = 1.00
    suppress_turntable: bool = False
    suppress_neutral_turntable_felt: bool = False
    relight_bauble_mode: Literal["none", "green_gold", "purple_gold"] = "none"
    # Sub-brand lockup mode (`cosplaydad` default vs approved `grimdad` 8.8% bottom-left lockup)
    brand: Literal["cosplaydad", "grimdad"] = "cosplaydad"
    grimdad_wordmark_png: str | None = None
    grimdad_lockup_height_frac: float = 0.088
    # Metadata
    priority: int = 4
    composition_note: str = ""
    hero_scale_pct: int = 80


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def pad_studio_asymmetric(
    im: Image.Image,
    top_frac: float = 0.0,
    bot_frac: float = 0.0,
    left_frac: float = 0.0,
    right_frac: float = 0.0,
    bg_rgb: tuple[int, int, int] = (9, 11, 15),
) -> Image.Image:
    """Seamlessly extend dark studio canvas on any side with smooth Hermite feathering (zero hard seams)."""
    if max(top_frac, bot_frac, left_frac, right_frac) <= 1e-4:
        return im
    w, h = im.size
    pt = int(round(h * max(0.0, top_frac)))
    pb = int(round(h * max(0.0, bot_frac)))
    pl = int(round(w * max(0.0, left_frac)))
    pr = int(round(w * max(0.0, right_frac)))

    out = Image.new("RGB", (w + pl + pr, h + pt + pb), bg_rgb)
    out.paste(im, (pl, pt))
    arr = np.asarray(out, dtype=np.float32).copy()
    bg = np.array(bg_rgb, dtype=np.float32)

    if pt > 0:
        band = max(16, int(h * 0.08))
        for dy in range(min(band, h)):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy, pl:pl + w] = bg * (1.0 - t) + arr[pt + dy, pl:pl + w] * t
    if pb > 0:
        band = max(16, int(h * 0.08))
        for dy in range(min(band, h)):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy, pl:pl + w] = bg * (1.0 - t) + arr[pt + h - 1 - dy, pl:pl + w] * t
    if pl > 0:
        band = max(20, int(w * 0.10))
        for dx in range(min(band, w)):
            t = dx / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt:pt + h, pl + dx] = bg * (1.0 - t) + arr[pt:pt + h, pl + dx] * t
    if pr > 0:
        band = max(20, int(w * 0.10))
        for dx in range(min(band, w)):
            t = dx / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt:pt + h, pl + w - 1 - dx] = bg * (1.0 - t) + arr[pt:pt + h, pl + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def detect_studio_subject_bbox(
    im: Image.Image,
    exclude_neutral_felt: bool = True,
    pad_px: int = 8,
) -> tuple[int, int, int, int]:
    """
    Detect the hero product bounding box `(x0, y0, x1, y1)` in a dark-studio photograph.
    When `exclude_neutral_felt=True`, suppresses neutral dark/mid-grey felt turntable discs
    so the measured height reflects the physical product itself.
    """
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)

    border = np.concatenate(
        [lum[:20, :].ravel(), lum[-20:, :].ravel(), lum[:, :20].ravel(), lum[:, -20:].ravel()]
    )
    bg_med = float(np.median(border))

    if exclude_neutral_felt:
        # Bright highlights OR clearly tinted/metallic subject pixels (excludes neutral dark grey felt)
        mask = (lum > max(bg_med + 95.0, 108.0)) | ((lum > max(bg_med + 26.0, 38.0)) & (chroma > 18.0))
    else:
        mask = lum > (bg_med + 24.0)

    # Fallback if monochrome/matte grey subject has too few pixels under chroma filter
    if int(mask.sum()) < max(200, int(w * h * 0.01)):
        mask = lum > (bg_med + 24.0)

    m_im = Image.fromarray((mask * 255).astype(np.uint8))
    m_im = m_im.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7))
    ys, xs = np.where(np.asarray(m_im) > 128)
    if len(xs) < 100:
        return (0, 0, w, h)

    x0 = max(0, int(np.percentile(xs, 0.15)) - pad_px)
    x1 = min(w, int(np.percentile(xs, 99.85)) + pad_px)
    y0 = max(0, int(np.percentile(ys, 0.15)) - pad_px)
    y1 = min(h, int(np.percentile(ys, 99.85)) + pad_px)
    return (x0, y0, x1, y1)


def frame_hero_to_height_frac(
    im: Image.Image,
    tw: int,
    th: int,
    hero_bbox: tuple[int, int, int, int],
    target_height_frac: float = HERO_HEIGHT_TARGET_FRAC,
    hero_x_center: float = 0.50,
    hero_y_center: float = 0.55,
    margin_frac: float = 0.03,
    bg_rgb: tuple[int, int, int] = (9, 11, 15),
    suppress_neutral_felt: bool = False,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """
    Scale and position `im` onto a `(tw, th)` studio canvas so the hero bounding box fills
    `target_height_frac` of frame height (default 80%, standing standard 75-85%) with the
    full hero unclipped inside `margin_frac` borders and seamless Hermite-feathered edges.

    Returns `(framed_image, dst_hero_bbox)` where `dst_hero_bbox` is `(dx0, dy0, dx1, dy1)`.
    """
    src = im.convert("RGB")
    sw, sh = src.size
    hx0, hy0, hx1, hy1 = hero_bbox
    hw = max(1, hx1 - hx0)
    hh = max(1, hy1 - hy0)

    # Optional non-destructive neutral grey turntable felt suppression strictly OUTSIDE hero core:
    # Uses macro Gaussian-blurred luminance & chroma so felt fibers dim smoothly like velvet (zero grit/speckles!)
    if suppress_neutral_felt:
        s_arr = np.asarray(src, dtype=np.float32)
        sm_arr = np.asarray(src.filter(ImageFilter.GaussianBlur(radius=11)), dtype=np.float32)
        sm_r, sm_g, sm_b = sm_arr[..., 0], sm_arr[..., 1], sm_arr[..., 2]
        sm_lum = 0.299 * sm_r + 0.587 * sm_g + 0.114 * sm_b
        sm_chroma = np.maximum(np.maximum(sm_r, sm_g), sm_b) - np.minimum(np.minimum(sm_r, sm_g), sm_b)
        syy = np.arange(sh, dtype=np.float32)[:, None]
        sxx = np.arange(sw, dtype=np.float32)[None, :]
        hcx = 0.5 * (hx0 + hx1)
        hrx = max(1.0, 0.5 * hw)
        # Tapered safe core protection: narrower at lower wrist/cuff than upper rim, never touching hero pixels
        lower_w = np.clip((syy - (hy0 + 0.42 * hh)) / max(1.0, 0.20 * hh), 0.0, 1.0)
        neutral_w = np.clip((28.0 - sm_chroma) / 14.0, 0.0, 1.0)
        mid_dark_w = np.clip((138.0 - sm_lum) / 42.0, 0.0, 1.0)
        # Also protect any individual bright/warm metallic highlight pixel inside the hero bbox
        px_r, px_g, px_b = s_arr[..., 0], s_arr[..., 1], s_arr[..., 2]
        px_lum = 0.299 * px_r + 0.587 * px_g + 0.114 * px_b
        px_warm = np.clip((px_r - px_b - 12.0) / 16.0, 0.0, 1.0)
        in_bbox = (
            (sxx >= hx0 - 6) & (sxx <= hx1 + 6) & (syy >= hy0 - 6) & (syy <= hy1 + 6)
        ).astype(np.float32)
        hero_protect = in_bbox * np.maximum(px_warm, np.clip((px_lum - 115.0) / 35.0, 0.0, 1.0))
        dx_norm = np.abs(sxx - hcx) / (hrx * 0.94)
        dy_below = np.clip((syy - (hy1 - 0.01 * hh)) / max(1.0, 0.06 * hh), 0.0, 1.0)
        outside_core = np.maximum(np.clip((dx_norm - 0.72) / 0.28, 0.0, 1.0), dy_below)
        felt_w = lower_w * neutral_w * mid_dark_w * outside_core * (1.0 - hero_protect) * 0.94
        # Smooth the weight field itself so transitions are 100% seamless velvet
        felt_im = Image.fromarray(np.clip(felt_w * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=7))
        felt_w = np.asarray(felt_im, dtype=np.float32) / 255.0
        bg_vec = np.array(bg_rgb, dtype=np.float32)
        s_arr = s_arr * (1.0 - felt_w[..., None]) + bg_vec * felt_w[..., None]
        src = Image.fromarray(np.clip(s_arr, 0, 255).astype(np.uint8))

    # Compute scale to achieve exact target_height_frac while guaranteeing zero horizontal/vertical clipping
    max_h_px = th * (1.0 - 2.0 * margin_frac)
    max_w_px = tw * (1.0 - 2.0 * margin_frac)
    target_h_px = min(th * target_height_frac, max_h_px)
    scale = target_h_px / float(hh)
    if hw * scale > max_w_px:
        scale = max_w_px / float(hw)

    dst_hw = hw * scale
    dst_hh = hh * scale

    # Clamp hero center so the full scaled hero stays strictly within margin_frac of all 4 edges
    min_cx = tw * margin_frac + dst_hw * 0.5
    max_cx = tw * (1.0 - margin_frac) - dst_hw * 0.5
    min_cy = th * margin_frac + dst_hh * 0.5
    max_cy = th * (1.0 - margin_frac) - dst_hh * 0.5
    cx = float(np.clip(hero_x_center * tw, min_cx, max_cx))
    cy = float(np.clip(hero_y_center * th, min_cy, max_cy))

    scaled_w = max(1, int(round(sw * scale)))
    scaled_h = max(1, int(round(sh * scale)))
    scaled = src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    hcx_s = 0.5 * (hx0 + hx1) * scale
    hcy_s = 0.5 * (hy0 + hy1) * scale
    ox = int(round(cx - hcx_s))
    oy = int(round(cy - hcy_s))

    # Build feathered alpha mask strictly along source edges that land inside the target canvas,
    # guaranteeing zero encroachment into the scaled hero bbox!
    s_arr = np.asarray(scaled, dtype=np.float32)
    alpha = np.ones((scaled_h, scaled_w), dtype=np.float32)
    shx0, shy0 = int(math.floor(hx0 * scale)), int(math.floor(hy0 * scale))
    shx1, shy1 = int(math.ceil(hx1 * scale)), int(math.ceil(hy1 * scale))

    if ox > 0:
        band = max(12, min(int(scaled_w * 0.14), max(12, shx0 - 8)))
        t = np.linspace(0.0, 1.0, band, dtype=np.float32)
        t = t * t * (3.0 - 2.0 * t)
        alpha[:, :band] *= t[None, :]
    if ox + scaled_w < tw:
        band = max(12, min(int(scaled_w * 0.14), max(12, scaled_w - shx1 - 8)))
        t = np.linspace(1.0, 0.0, band, dtype=np.float32)
        t = t * t * (3.0 - 2.0 * t)
        alpha[:, scaled_w - band :] *= t[None, :]
    if oy > 0:
        band = max(12, min(int(scaled_h * 0.12), max(12, shy0 - 8)))
        t = np.linspace(0.0, 1.0, band, dtype=np.float32)
        t = t * t * (3.0 - 2.0 * t)
        alpha[:band, :] *= t[:, None]
    if oy + scaled_h < th:
        band = max(12, min(int(scaled_h * 0.12), max(12, scaled_h - shy1 - 8)))
        t = np.linspace(1.0, 0.0, band, dtype=np.float32)
        t = t * t * (3.0 - 2.0 * t)
        alpha[scaled_h - band :, :] *= t[:, None]

    # Composite overlapping slice onto clean studio backdrop
    canvas = np.empty((th, tw, 3), dtype=np.float32)
    canvas[..., 0] = float(bg_rgb[0])
    canvas[..., 1] = float(bg_rgb[1])
    canvas[..., 2] = float(bg_rgb[2])

    dst_x0 = max(0, ox)
    dst_y0 = max(0, oy)
    dst_x1 = min(tw, ox + scaled_w)
    dst_y1 = min(th, oy + scaled_h)
    src_x0 = dst_x0 - ox
    src_y0 = dst_y0 - oy
    src_x1 = src_x0 + (dst_x1 - dst_x0)
    src_y1 = src_y0 + (dst_y1 - dst_y0)

    if dst_x1 > dst_x0 and dst_y1 > dst_y0:
        a = alpha[src_y0:src_y1, src_x0:src_x1, None]
        patch = s_arr[src_y0:src_y1, src_x0:src_x1]
        canvas[dst_y0:dst_y1, dst_x0:dst_x1] = canvas[dst_y0:dst_y1, dst_x0:dst_x1] * (1.0 - a) + patch * a

    dst_bbox = (
        int(round(cx - dst_hw * 0.5)),
        int(round(cy - dst_hh * 0.5)),
        int(round(cx + dst_hw * 0.5)),
        int(round(cy + dst_hh * 0.5)),
    )
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)), dst_bbox


def verify_cover_hero_framing(
    hero_bbox: tuple[int, int, int, int],
    canvas_size: tuple[int, int],
    min_frac: float = HERO_HEIGHT_MIN_FRAC,
    max_frac: float = HERO_HEIGHT_MAX_FRAC,
) -> tuple[bool, float, str]:
    """Verify hero product fills `min_frac..max_frac` of frame height with zero edge clipping."""
    tw, th = canvas_size
    x0, y0, x1, y1 = hero_bbox
    h_frac = (y1 - y0) / float(max(1, th))
    clipped = (x0 < 2) or (y0 < 2) or (x1 > tw - 2) or (y1 > th - 2)
    in_range = (min_frac - 0.005) <= h_frac <= (max_frac + 0.005)
    ok = in_range and not clipped
    msg = f"hero_h={h_frac * 100:.1f}% (target {min_frac * 100:.0f}-{max_frac * 100:.0f}%), bbox={hero_bbox}, clipped={clipped}"
    return ok, h_frac, msg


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
    x0 = int(round(np.clip(cx - cw / 2.0, 0, max(0.0, w - cw))))
    y0 = int(round(np.clip(cy - ch / 2.0, 0, max(0.0, h - ch))))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize(
        (tw, th), Image.Resampling.LANCZOS
    )


def relight_bauble_sphere(
    im: Image.Image,
    mode: Literal["green_gold", "purple_gold"],
) -> Image.Image:
    """
    Physically grounded split studio relighting for neutral/warm filigree baubles
    (ZERO hard masks, ZERO halos — driven purely by continuous spatial & luminance ramps):
      - `green_gold`  (MW_18 Botanical): Warm sunlit gold from LEFT + lush forest-emerald rim from RIGHT
                       on a rich deep pine-emerald dark studio backdrop.
      - `purple_gold` (MW_30 Sneaky):    Warm antique gold key from LEFT + vibrant royal amethyst-purple
                       rim from RIGHT on a deep royal plum-violet studio backdrop.
    """
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    # Locate bright bauble center of mass so lighting wraps naturally around the actual sphere!
    bright_w = np.clip((lum - 55.0) / 140.0, 0.0, 1.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    tot_w = float(bright_w.sum()) + 1e-5
    cx = float((xx * bright_w).sum() / tot_w)
    cy = float((yy * bright_w).sum() / tot_w)
    # Approximate radius from weighted variance
    rx = math.sqrt(float((((xx - cx) ** 2) * bright_w).sum() / tot_w)) * 1.95
    ry = math.sqrt(float((((yy - cy) ** 2) * bright_w).sum() / tot_w)) * 1.95
    rad = max(min(w, h) * 0.18, 0.5 * (rx + ry))

    dx = (xx - cx) / rad
    dy = (yy - cy) / rad
    dist = np.sqrt(dx * dx + dy * dy)

    # Continuous foreground vs dark backdrop weights (zero spatial dilation = zero halo!)
    fg = np.clip((lum - 20.0) / 38.0, 0.0, 1.0)
    bg = 1.0 - fg

    # Smooth left-to-right directional shading across the sphere (`-1` left .. `+1` right)
    right_w = np.clip((dx + 0.28) / 1.12, 0.0, 1.0) ** 1.15
    left_w = np.clip((-dx + 0.32) / 1.18, 0.0, 1.0) ** 1.15
    # Edge rim boost near outer curvature of sphere
    rim_edge = np.clip((dist - 0.35) / 0.65, 0.0, 1.0)

    # Desaturated luminance base for clean colorized specular/midtone response
    # Preserves every single micro-ridge and highlight!
    mid = np.clip((lum - 18.0) / 190.0, 0.0, 1.0)
    hi = np.clip((lum - 165.0) / 90.0, 0.0, 1.0)

    if mode == "green_gold":
        # MW_18 Botanical: Warm antique gold left/center + luminous emerald-forest green right & backdrop!
        gold_col = np.array([1.22, 0.99, 0.56], dtype=np.float32)
        green_col = np.array([0.32, 1.24, 0.72], dtype=np.float32)
        bg_base = np.array([6.0, 17.0, 11.0], dtype=np.float32)
        bg_glow_c = np.array([22.0, 88.0, 48.0], dtype=np.float32)
        bg_gold_c = np.array([62.0, 46.0, 16.0], dtype=np.float32)

        # Blend gold on left/top with emerald green on right/bottom rim
        g_mix = np.clip(right_w * (0.68 + 0.42 * rim_edge) + np.clip((dy - 0.15) * 0.35, 0.0, 0.35), 0.0, 1.0)
        tint = gold_col[None, None, :] * (1.0 - g_mix[..., None]) + green_col[None, None, :] * g_mix[..., None]

        # Re-grade foreground keeping natural highlights crisp
        neutral_l = lum[..., None]
        relit_fg = neutral_l * tint * 1.06
        # Blend with original warm gold so specular metallic reflections stay 100% real
        out_fg = arr * (0.40 * (1.0 - g_mix[..., None])) + relit_fg * (0.60 + 0.40 * g_mix[..., None])
        # Subtle bright emerald grazing kiss on right rim
        out_fg += (g_mix * rim_edge * mid)[..., None] * np.array([8.0, 44.0, 22.0], dtype=np.float32)

        # Rich forest-emerald radial atmosphere in dark backdrop
        g_halo = np.exp(-(((dx - 0.35) ** 2) * 0.42 + ((dy + 0.05) ** 2) * 0.52))
        a_halo = np.exp(-(((dx + 0.55) ** 2) * 0.55 + ((dy + 0.10) ** 2) * 0.55))
        out_bg = bg_base[None, None, :] + g_halo[..., None] * bg_glow_c + a_halo[..., None] * bg_gold_c * 0.42

        res = out_fg * fg[..., None] + (arr * 0.25 + out_bg * 0.75) * bg[..., None]
        # Preserve specular sparkles cleanly
        res = res * (1.0 - 0.18 * hi[..., None]) + (lum[..., None] * np.array([1.05, 1.04, 0.96])) * (0.18 * hi[..., None])

    else:  # "purple_gold"
        # MW_30 Sneaky Middle Finger: Warm gilded gold LEFT + electric royal violet/purple RIGHT!
        gold_col = np.array([1.26, 0.96, 0.44], dtype=np.float32)
        purple_col = np.array([0.92, 0.44, 1.38], dtype=np.float32)
        bg_base = np.array([14.0, 7.0, 22.0], dtype=np.float32)
        bg_glow_p = np.array([78.0, 28.0, 126.0], dtype=np.float32)
        bg_glow_g = np.array([66.0, 44.0, 14.0], dtype=np.float32)

        p_mix = np.clip(right_w * (0.76 + 0.34 * rim_edge), 0.0, 1.0)
        tint = gold_col[None, None, :] * (1.0 - p_mix[..., None]) + purple_col[None, None, :] * p_mix[..., None]

        # Grazing-ice source is neutral silver, so multiplying lum * tint gives pure, jewel-like gold+purple!
        neutral_l = lum[..., None] * 1.08
        out_fg = neutral_l * tint
        # Extra jewel violet specular rim along right curvature
        out_fg += (p_mix * rim_edge * mid)[..., None] * np.array([34.0, 10.0, 56.0], dtype=np.float32)
        # Warm antique gold specular punch on left
        out_fg += (left_w * rim_edge * mid)[..., None] * np.array([34.0, 22.0, 4.0], dtype=np.float32)

        p_halo = np.exp(-(((dx - 0.35) ** 2) * 0.40 + ((dy + 0.05) ** 2) * 0.48))
        g_halo = np.exp(-(((dx + 0.55) ** 2) * 0.55 + ((dy + 0.05) ** 2) * 0.55))
        out_bg = bg_base[None, None, :] + p_halo[..., None] * bg_glow_p + g_halo[..., None] * bg_glow_g * 0.38

        res = out_fg * fg[..., None] + (arr * 0.20 + out_bg * 0.80) * bg[..., None]
        res = res * (1.0 - 0.16 * hi[..., None]) + (lum[..., None] * np.array([1.06, 1.01, 1.04])) * (0.16 * hi[..., None])

    out = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.07)
    return out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))


def apply_category_rim_and_atmosphere(
    im: Image.Image,
    rim_rgb: tuple[int, int, int],
    rim_direction: Literal["left", "right", "top", "both", "radial", "none"] = "left",
    rim_strength: float = 0.42,
    bg_tint_rgb: tuple[int, int, int] = (10, 13, 18),
    bg_glow_rgb: tuple[int, int, int] | None = None,
    bg_glow_center: tuple[float, float] = (0.50, 0.56),
    bg_glow_strength: float = 0.28,
    suppress_turntable: bool = False,
) -> Image.Image:
    """
    Zero-halo, gradient-driven directional rim lighting + dark backdrop atmosphere tinting.
    Preserves 100% of real FDM layer lines, specular highlights, and print textures!
    """
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    # Smooth luminance for clean directional surface normals (zero pixel noise!)
    sm_im = Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=3.5))
    sm = np.asarray(sm_im, dtype=np.float32)

    gx = np.zeros_like(sm)
    gy = np.zeros_like(sm)
    gx[:, 1:-1] = (sm[:, 2:] - sm[:, :-2]) * 0.5
    gy[1:-1, :] = (sm[2:, :] - sm[:-2, :]) * 0.5

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Continuous dark backdrop weight (no hard mask = zero halo!)
    bg_w = np.clip((42.0 - lum) / 28.0, 0.0, 1.0)
    fg_w = np.clip((lum - 24.0) / 36.0, 0.0, 1.0)

    # Optional soft dark floor suppression for EmberStage turntable discs in studio shots
    # Uses Gaussian-blurred luminance `sm` (never raw noisy pixels!) so felt fades smoothly with zero speckles!
    if suppress_turntable:
        floor_zone = np.clip((yy - 0.62) / 0.22, 0.0, 1.0)
        dark_disc = np.clip((76.0 - sm) / 32.0, 0.0, 1.0)
        disc_w = floor_zone * dark_disc * 0.72
        arr = arr * (1.0 - disc_w[..., None]) + np.array(bg_tint_rgb, dtype=np.float32) * disc_w[..., None]

    # 1. Subtle category-tinted dark studio atmosphere & radial glow strictly in dark background pixels
    glow_c = np.array(bg_glow_rgb if bg_glow_rgb is not None else rim_rgb, dtype=np.float32)
    tint_c = np.array(bg_tint_rgb, dtype=np.float32)
    g_cx, g_cy = bg_glow_center
    radial = np.exp(-(((xx - g_cx) / 0.44) ** 2 + ((yy - g_cy) / 0.42) ** 2))
    atmos = tint_c[None, None, :] + (glow_c[None, None, :] * (0.24 * bg_glow_strength)) * radial[..., None]

    # Blend subtle atmosphere into dark background only
    arr = arr * (1.0 - 0.58 * bg_w[..., None]) + atmos * (0.58 * bg_w[..., None])

    # 2. Directional rim light along silhouette / raised print ridges (facing the rim light!)
    if rim_direction != "none" and rim_strength > 0.0:
        rim_c = np.array(rim_rgb, dtype=np.float32)
        if rim_direction == "left":
            # Surfaces rising from dark left into bright subject have gx > 0
            edge = np.clip(gx / 22.0, 0.0, 1.0) * np.clip((0.78 - xx) / 0.55, 0.15, 1.0)
            side_wash = np.clip((0.46 - xx) / 0.46, 0.0, 1.0) ** 1.6
        elif rim_direction == "right":
            edge = np.clip(-gx / 22.0, 0.0, 1.0) * np.clip((xx - 0.22) / 0.55, 0.15, 1.0)
            side_wash = np.clip((xx - 0.54) / 0.46, 0.0, 1.0) ** 1.6
        elif rim_direction == "top":
            edge = np.clip(gy / 22.0, 0.0, 1.0) * np.clip((0.75 - yy) / 0.50, 0.15, 1.0)
            side_wash = np.clip((0.48 - yy) / 0.48, 0.0, 1.0) ** 1.6
        elif rim_direction == "both":
            edge = np.clip(np.abs(gx) / 22.0, 0.0, 1.0)
            side_wash = np.clip(np.abs(xx - 0.5) * 1.6 - 0.25, 0.0, 1.0) ** 1.4
        else:  # "radial" (great for top-down lotus bloom / outer petal rim!)
            mag = np.sqrt(gx * gx + gy * gy)
            edge = np.clip(mag / 26.0, 0.0, 1.0)
            dist_c = np.sqrt(((xx - 0.50) * 1.3) ** 2 + ((yy - 0.56) * 1.3) ** 2)
            side_wash = np.clip((dist_c - 0.30) / 0.55, 0.0, 1.0) ** 1.3

        # Keep rim crisp on midtones/edges without blowing pure white highlights
        no_blow = np.clip((242.0 - lum) / 65.0, 0.12, 1.0)
        rim_mask = (edge * 0.78 + side_wash * 0.28 * fg_w) * no_blow * rim_strength
        # Screen-like additive lift so colors stay electric and clean
        arr = arr + (255.0 - arr) * (rim_mask[..., None] * (rim_c[None, None, :] / 255.0) * 0.72)

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_directional_scrim(
    im: Image.Image,
    direction: Literal["top", "bottom", "left", "right"],
    frac: float = 0.30,
    opacity: float = 0.88,
    dark_rgb: tuple[int, int, int] = (9, 12, 17),
) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h, w, _ = arr.shape
    if direction == "top":
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        t = np.clip((frac - yy) / max(0.05, frac * 0.62), 0.0, 1.0)
        t = (t * t * (3.0 - 2.0 * t)) * opacity
        t = t[..., None]
    elif direction == "bottom":
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        t = np.clip((yy - (1.0 - frac)) / max(0.05, frac), 0.0, 1.0)
        t = (t * t * (3.0 - 2.0 * t)) * opacity
        t = t[..., None]
    elif direction == "left":
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        t = np.clip((frac - xx) / max(0.05, frac * 0.58), 0.0, 1.0)
        t = (t * t * (3.0 - 2.0 * t)) * opacity
        t = t[..., None]
    else:  # "right"
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        t = np.clip((xx - (1.0 - frac)) / max(0.05, frac * 0.58), 0.0, 1.0)
        t = (t * t * (3.0 - 2.0 * t)) * opacity
        t = t[..., None]

    dark = np.array([[[float(dark_rgb[0]), float(dark_rgb[1]), float(dark_rgb[2])]]], dtype=np.float32)
    arr = arr * (1.0 - t) + dark * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _wrap_lines_to_width(text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 3) -> list[str]:
    if "\n" in text:
        return [ln.strip() for ln in text.split("\n") if ln.strip()][:max_lines]
    words = text.split()
    lines: list[str] = []
    cur = ""
    for wd in words:
        cand = f"{cur} {wd}".strip()
        bb = font.getbbox(cand)
        if (bb[2] - bb[0]) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = wd
            if len(lines) == max_lines - 1:
                break
    if cur:
        # Append any remaining words to last line
        used = sum(len(l.split()) for l in lines) + len(cur.split())
        if used < len(words):
            cur = cur + " " + " ".join(words[used:])
        lines.append(cur)
    return lines


def draw_branded_cover_overlay(
    im: Image.Image,
    theme: CategoryTheme,
    layout: LayoutMode,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    scrim_opacity: float = 0.88,
    scrim_frac: float = 0.30,
    compact_header: bool = False,
    split_col_frac: float = 0.45,
    allow_multiline_top_title: bool = False,
) -> Image.Image:
    """
    Renders the @CosplayDad3D typography system in the chosen layout while keeping
    all text safely inside MakerWorld UI safe margins (>=3.0% top compact / >=5.2% standard).
    """
    w, h = im.size
    portrait = h > w
    scrim_rgb = theme.bg_tint_rgb

    # On 3:4 portrait App covers, split layouts gracefully stack top-aligned left/right
    # so the hero stays huge and unclipped on mobile!
    eff_layout = layout
    if portrait and layout in ("left_split", "right_split"):
        eff_layout = "top_center"

    canvas = im
    if eff_layout == "left_split":
        canvas = apply_directional_scrim(canvas, "left", frac=max(0.50, split_col_frac + 0.04), opacity=scrim_opacity, dark_rgb=scrim_rgb)
        canvas = apply_directional_scrim(canvas, "top", frac=0.14, opacity=0.40, dark_rgb=scrim_rgb)
    elif eff_layout == "right_split":
        canvas = apply_directional_scrim(canvas, "right", frac=max(0.50, split_col_frac + 0.04), opacity=scrim_opacity, dark_rgb=scrim_rgb)
        canvas = apply_directional_scrim(canvas, "top", frac=0.14, opacity=0.40, dark_rgb=scrim_rgb)
    elif eff_layout == "macro_bleed" or compact_header:
        canvas = apply_directional_scrim(canvas, "top", frac=min(0.24, scrim_frac), opacity=scrim_opacity, dark_rgb=scrim_rgb)
    else:
        canvas = apply_directional_scrim(canvas, "top", frac=scrim_frac, opacity=scrim_opacity, dark_rgb=scrim_rgb)

    if bottom_pills:
        canvas = apply_directional_scrim(canvas, "bottom", frac=0.12 if compact_header else 0.16, opacity=0.72 if compact_header else 0.78, dark_rgb=scrim_rgb)

    canvas_rgba = canvas.convert("RGBA")
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    od = ImageDraw.Draw(ov)

    if eff_layout in ("left_split", "right_split"):
        is_left = eff_layout == "left_split"
        margin_x = int(w * 0.052)
        col_w = int(w * split_col_frac)
        bar_w = 13
        bar_gap = 22

        badge_sz = 44 if split_col_frac >= 0.50 else 40
        title_sz = 182 if split_col_frac >= 0.50 else 158
        sub_sz = 60 if split_col_frac >= 0.50 else 54

        f_badge = load_din(badge_sz, 700, 85)
        while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > (col_w - 50) and badge_sz > 22:
            badge_sz -= 2
            f_badge = load_din(badge_sz, 700, 85)

        # Wrap title cleanly into 2-3 punchy stacked lines for strong vertical presence
        f_title = load_din(title_sz, 700, 84)
        title_lines = _wrap_lines_to_width(title_text, f_title, col_w - bar_w - bar_gap, max_lines=3)
        while any((f_title.getbbox(ln)[2] - f_title.getbbox(ln)[0]) > (col_w - bar_w - bar_gap) for ln in title_lines) and title_sz > 64:
            title_sz -= 4
            f_title = load_din(title_sz, 700, 84)
            title_lines = _wrap_lines_to_width(title_text, f_title, col_w - bar_w - bar_gap, max_lines=3)

        f_sub = load_din(sub_sz, 700, 85)
        sub_lines = _wrap_lines_to_width(sub_text, f_sub, col_w - bar_w - bar_gap, max_lines=2)
        while any((f_sub.getbbox(ln)[2] - f_sub.getbbox(ln)[0]) > (col_w - bar_w - bar_gap) for ln in sub_lines) and sub_sz > 30:
            sub_sz -= 2
            f_sub = load_din(sub_sz, 700, 85)
            sub_lines = _wrap_lines_to_width(sub_text, f_sub, col_w - bar_w - bar_gap, max_lines=2)

        # Compute total vertical height of editorial block and center slightly above midline
        bb = f_badge.getbbox(badge_text)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        px_pad, py_pad = int(badge_sz * 0.62), int(badge_sz * 0.30)
        pw, ph = bw + 2 * px_pad, bh + 2 * py_pad

        t_lh = int(title_sz * 1.03)
        s_lh = int(sub_sz * 1.18)
        block_h = ph + 34 + len(title_lines) * t_lh + 22 + len(sub_lines) * s_lh
        y_center_target = 0.48 if split_col_frac >= 0.50 else 0.44
        y_start = int(h * y_center_target - block_h * 0.50)
        y_start = max(int(h * 0.08), y_start)

        # Vertical category accent bar
        bar_y0 = y_start + ph + 28
        bar_y1 = y_start + block_h + 6
        if is_left:
            bar_x0 = margin_x
            text_x = margin_x + bar_w + bar_gap
            px0 = margin_x
        else:
            bar_x0 = w - margin_x - bar_w
            text_x_right = w - margin_x - bar_w - bar_gap
            px0 = w - margin_x - pw

        # Shadow pass
        sd.rounded_rectangle([px0, y_start + 6, px0 + pw, y_start + ph + 6], radius=ph // 2, fill=(0, 0, 0, 170))
        sd.rounded_rectangle([bar_x0, bar_y0 + 5, bar_x0 + bar_w, bar_y1 + 5], radius=6, fill=(0, 0, 0, 150))

        # Foreground pill + accent bar
        od.rounded_rectangle([px0, y_start, px0 + pw, y_start + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
        od.text((px0 + px_pad - bb[0], y_start + py_pad - bb[1]), badge_text, font=f_badge, fill=(*theme.pill_fg, 255))
        od.rounded_rectangle([bar_x0, bar_y0, bar_x0 + bar_w, bar_y1], radius=6, fill=(*theme.pill_bg, 255))

        cur_y = y_start + ph + 34
        for ln in title_lines:
            tb = f_title.getbbox(ln)
            lw = tb[2] - tb[0]
            tx = (text_x - tb[0]) if is_left else (text_x_right - lw - tb[0])
            sd.text((tx, cur_y + 7 - tb[1]), ln, font=f_title, fill=(0, 0, 0, 210))
            od.text((tx, cur_y - tb[1]), ln, font=f_title, fill=(250, 252, 255, 255))
            cur_y += t_lh

        cur_y += 22
        for ln in sub_lines:
            sb = f_sub.getbbox(ln)
            lw = sb[2] - sb[0]
            sx = (text_x - sb[0]) if is_left else (text_x_right - lw - sb[0])
            sd.text((sx, cur_y + 5 - sb[1]), ln, font=f_sub, fill=(0, 0, 0, 195))
            od.text((sx, cur_y - sb[1]), ln, font=f_sub, fill=(*theme.subtitle_rgb, 255))
            cur_y += s_lh

    else:
        # Top-centered OR compact macro-bleed header (keeps unmistakable @CosplayDad3D identity!)
        if allow_multiline_top_title and "\n" in title_text:
            title_lines = [ln.strip() for ln in title_text.split("\n") if ln.strip()][:2]
        else:
            title_lines = [" ".join(title_text.replace("\n", " ").split())]
        sub_line = " ".join(sub_text.replace("\n", " ").split())
        is_macro = eff_layout == "macro_bleed" or compact_header
        badge_sz = (36 if is_macro else 40) if not portrait else 35
        title_sz = (128 if is_macro else 142) if not portrait else (118 if len(title_lines) > 1 else 112)
        sub_sz = (50 if is_macro else 58) if not portrait else 45

        f_badge = load_din(badge_sz, 700, 85)
        f_title = load_din(title_sz, 700, 84)
        f_sub = load_din(sub_sz, 700, 84)

        while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > w * 0.84 and badge_sz > 22:
            badge_sz -= 2
            f_badge = load_din(badge_sz, 700, 85)
        while any((f_title.getbbox(ln)[2] - f_title.getbbox(ln)[0]) > w * 0.885 for ln in title_lines) and title_sz > 54:
            title_sz -= 3
            f_title = load_din(title_sz, 700, 84)
        while (f_sub.getbbox(sub_line)[2] - f_sub.getbbox(sub_line)[0]) > w * 0.885 and sub_sz > 28:
            sub_sz -= 2
            f_sub = load_din(sub_sz, 700, 84)

        if compact_header:
            y_top = int(h * (0.036 if not portrait else 0.036))
            gap_bt = int(h * (0.011 if not portrait else 0.010))
            gap_ts = int(h * (0.010 if not portrait else 0.009))
        else:
            y_top = int(h * (0.046 if not portrait else 0.054))
            gap_bt = int(h * 0.015)
            gap_ts = int(h * 0.013)
        bb = f_badge.getbbox(badge_text)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        px_pad, py_pad = int(badge_sz * 0.68), int(badge_sz * 0.28 if compact_header else badge_sz * 0.30)
        pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
        px0 = (w - pw) // 2

        sd.rounded_rectangle([px0, y_top + 6, px0 + pw, y_top + ph + 6], radius=ph // 2, fill=(0, 0, 0, 175))
        od.rounded_rectangle([px0, y_top, px0 + pw, y_top + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
        od.text((px0 + px_pad - bb[0], y_top + py_pad - bb[1]), badge_text, font=f_badge, fill=(*theme.pill_fg, 255))

        cur_top = y_top + ph + gap_bt
        line_gap = max(14, int(title_sz * 0.16))
        last_bottom = cur_top
        for idx_ln, ln in enumerate(title_lines):
            tb = f_title.getbbox(ln)
            tw_ln = tb[2] - tb[0]
            th_ln = tb[3] - tb[1]
            tx = (w - tw_ln) // 2 - tb[0]
            ty = cur_top - tb[1]
            sd.text((tx, ty + 7), ln, font=f_title, fill=(0, 0, 0, 210))
            od.text((tx, ty), ln, font=f_title, fill=(250, 252, 255, 255))
            last_bottom = cur_top + th_ln
            cur_top = last_bottom + line_gap

        sb = f_sub.getbbox(sub_line)
        sw = sb[2] - sb[0]
        sx = (w - sw) // 2 - sb[0]
        sy = last_bottom + gap_ts - sb[1]

        sd.text((sx, sy + 5), sub_line, font=f_sub, fill=(0, 0, 0, 190))
        od.text((sx, sy), sub_line, font=f_sub, fill=(*theme.subtitle_rgb, 255))

    # Optional bottom feature pills (always styled in the category accent color!)
    if bottom_pills:
        p_sz = 30 if not portrait else 26
        f_p = load_din(p_sz, 700, 86)
        gap = 16
        bpad_x, bpad_y = 22, 11
        items = []
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
        tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        while tot_w > w * 0.89 and p_sz > 19:
            p_sz -= 2
            f_p = load_din(p_sz, 700, 86)
            bpad_x, bpad_y = max(14, bpad_x - 2), max(8, bpad_y - 1)
            items = []
            for txt in bottom_pills:
                b = f_p.getbbox(txt)
                items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
            tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)

        by0 = int(h * (0.962 if (compact_header and portrait) else 0.942)) - items[0][3]
        if eff_layout == "left_split":
            cx = int(w * 0.055)
        elif eff_layout == "right_split":
            cx = int(w * 0.945) - tot_w
        else:
            cx = (w - tot_w) // 2

        for txt, b, bw_i, bh_i in items:
            od.rounded_rectangle(
                [cx, by0, cx + bw_i, by0 + bh_i],
                radius=bh_i // 2,
                fill=(*theme.bg_tint_rgb, 236),
                outline=(*theme.bottom_border_rgb, 225),
                width=3,
            )
            od.text((cx + bpad_x - b[0], by0 + bpad_y - b[1]), txt, font=f_p, fill=(246, 250, 255, 255))
            cx += bw_i + gap

    sh = sh.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(canvas_rgba, sh)
    out = Image.alpha_composite(out, ov)
    return out.convert("RGB")


def render_cover(
    spec: CoverSpec,
    size: tuple[int, int] = (2400, 1800),
) -> Image.Image:
    """Render a full-resolution MakerWorld cover (`2400x1800` Web 4:3 or `1800x2400` App 3:4)."""
    theme = CATEGORY_THEMES[spec.category]
    is_portrait = size[1] > size[0]

    raw = ImageOps.exif_transpose(Image.open(spec.src_path)).convert("RGB")

    # Optional dedicated bauble split-relighting before cropping
    if spec.relight_bauble_mode != "none":
        raw = relight_bauble_sphere(raw, spec.relight_bauble_mode)

    bg_tint = spec.bg_tint_rgb if spec.bg_tint_rgb is not None else theme.bg_tint_rgb
    rim_rgb = spec.rim_rgb if spec.rim_rgb is not None else theme.rim_rgb

    if spec.auto_fit_hero_height:
        hero_bbox = (
            spec.hero_bbox_override
            if spec.hero_bbox_override is not None
            else detect_studio_subject_bbox(raw, exclude_neutral_felt=spec.suppress_neutral_turntable_felt or spec.suppress_turntable)
        )
        t_frac = (
            spec.app_target_hero_height_frac
            if (is_portrait and spec.app_target_hero_height_frac is not None)
            else spec.target_hero_height_frac
        )
        # Sensible layout-aware default hero center when not explicitly set
        if is_portrait:
            default_x = 0.50
            default_y = 0.525 if spec.bottom_pills else 0.555
            hx_c = spec.app_hero_x_center if spec.app_hero_x_center is not None else default_x
            hy_c = spec.app_hero_y_center if spec.app_hero_y_center is not None else default_y
        else:
            if spec.layout == "right_split":
                default_x, default_y = 0.25, 0.50
            elif spec.layout == "left_split":
                default_x, default_y = 0.75, 0.50
            else:
                default_x, default_y = 0.50, 0.57
            hx_c = spec.hero_x_center if spec.hero_x_center is not None else default_x
            hy_c = spec.hero_y_center if spec.hero_y_center is not None else default_y

        framed, _dst_bbox = frame_hero_to_height_frac(
            raw,
            size[0],
            size[1],
            hero_bbox=hero_bbox,
            target_height_frac=t_frac,
            hero_x_center=hx_c,
            hero_y_center=hy_c,
            margin_frac=spec.hero_margin_frac,
            bg_rgb=bg_tint,
            suppress_neutral_felt=spec.suppress_neutral_turntable_felt,
        )
    else:
        # Legacy asymmetric studio headroom/side padding path
        if is_portrait:
            padded = pad_studio_asymmetric(
                raw,
                top_frac=max(0.24, spec.pad_top + 0.14),
                bot_frac=max(0.14, spec.pad_bot + 0.10),
                left_frac=0.0,
                right_frac=0.0,
                bg_rgb=bg_tint,
            )
            fxy = spec.app_focus_xy if spec.app_focus_xy is not None else (0.50, 0.50)
            zm = spec.app_zoom if spec.app_zoom is not None else max(1.0, min(1.16, spec.zoom * 0.94))
        else:
            padded = pad_studio_asymmetric(
                raw,
                top_frac=spec.pad_top,
                bot_frac=spec.pad_bot,
                left_frac=spec.pad_left,
                right_frac=spec.pad_right,
                bg_rgb=bg_tint,
            )
            fxy = spec.focus_xy
            zm = spec.zoom

        framed = fit_crop(padded, size[0], size[1], focus_xy=fxy, zoom=zm)

    # Apply directional rim lighting & dark backdrop atmosphere
    if spec.relight_bauble_mode == "none":
        framed = apply_category_rim_and_atmosphere(
            framed,
            rim_rgb=rim_rgb,
            rim_direction=spec.rim_direction,
            rim_strength=spec.rim_strength,
            bg_tint_rgb=bg_tint,
            bg_glow_rgb=spec.bg_glow_rgb if spec.bg_glow_rgb is not None else rim_rgb,
            bg_glow_center=spec.bg_glow_center,
            bg_glow_strength=spec.bg_glow_strength,
            suppress_turntable=spec.suppress_turntable,
        )

    if abs(spec.brightness - 1.0) > 1e-3:
        framed = ImageEnhance.Brightness(framed).enhance(spec.brightness)
    if abs(spec.contrast - 1.0) > 1e-3:
        framed = ImageEnhance.Contrast(framed).enhance(spec.contrast)
    if abs(spec.saturation - 1.0) > 1e-3:
        framed = ImageEnhance.Color(framed).enhance(spec.saturation)
    framed = framed.filter(ImageFilter.UnsharpMask(radius=1.15, percent=32, threshold=3))

    if spec.brand == "grimdad":
        from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup

        out_img, _metrics = apply_grimdad_cover_lockup(
            framed,
            wordmark_png=spec.grimdad_wordmark_png,
            lockup_height_frac=spec.grimdad_lockup_height_frac,
        )
        return out_img

    return draw_branded_cover_overlay(
        framed,
        theme=theme,
        layout=spec.layout,
        badge_text=spec.badge_text,
        title_text=spec.title_text,
        sub_text=spec.sub_text,
        bottom_pills=spec.bottom_pills if not is_portrait else (spec.bottom_pills[:2] if spec.bottom_pills else None),
        scrim_opacity=spec.scrim_opacity,
        scrim_frac=spec.scrim_frac,
        compact_header=spec.compact_header,
        split_col_frac=spec.split_col_frac,
        allow_multiline_top_title=spec.allow_multiline_top_title,
    )


def build_before_after_sheet(
    rows: list[dict[str, Any]],
    out_path: Path,
    title: str,
    thumb_w: int = 120,
    scale_display: int = 1,
) -> Path:
    """
    Build a Before vs. After comparison sheet where each cover is literally downsampled
    to `thumb_w` px wide (120px true MakerWorld thumbnail test!) so distinguishability
    without reading titles is 100% authentic.
    """
    tw = thumb_w * scale_display
    th = int(round(tw * 3 / 4))
    pad = 14
    col_gap = 28
    lbl_w = 270
    hdr_h = 54
    sub_h = 26
    row_h = th + 20

    # Two-column layout when > 8 rows so sheet stays compact and scannable
    two_col = len(rows) > 8
    cols_grp = 2 if two_col else 1
    rows_per_col = (len(rows) + cols_grp - 1) // cols_grp
    grp_w = lbl_w + tw + 12 + tw + 16
    W = pad * 2 + cols_grp * grp_w + (cols_grp - 1) * col_gap
    H = hdr_h + sub_h + rows_per_col * row_h + pad

    canvas = Image.new("RGB", (W, H), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    f_hdr = load_din(24, 700, 86)
    f_sub = load_din(15, 700, 86)
    f_name = load_din(16, 700, 86)
    f_meta = load_din(13, 400, 90)

    draw.text((pad, 14), title, font=f_hdr, fill=(246, 249, 255))

    for g in range(cols_grp):
        gx = pad + g * (grp_w + col_gap)
        draw.text((gx, hdr_h + 2), "MODEL / CATEGORY / COMPOSITION", font=f_sub, fill=(160, 172, 188))
        draw.text((gx + lbl_w, hdr_h + 2), f"BEFORE ({thumb_w}px)", font=f_sub, fill=(210, 140, 140))
        draw.text((gx + lbl_w + tw + 12, hdr_h + 2), f"AFTER ({thumb_w}px)", font=f_sub, fill=(90, 230, 160))

    for idx, item in enumerate(rows):
        g = idx // rows_per_col
        r = idx % rows_per_col
        gx = pad + g * (grp_w + col_gap)
        gy = hdr_h + sub_h + r * row_h

        theme = CATEGORY_THEMES[item["category"]]
        # Category accent dot + text info
        draw.rounded_rectangle([gx, gy + 8, gx + 10, gy + th - 8], radius=4, fill=theme.pill_bg)
        draw.text((gx + 18, gy + 6), f"{item['model_id']} — {item['short_name']}", font=f_name, fill=(245, 248, 255))
        draw.text((gx + 18, gy + 28), f"{theme.label} ({theme.accent_name})", font=f_meta, fill=theme.subtitle_rgb)
        draw.text((gx + 18, gy + 46), item["comp_summary"][:40], font=f_meta, fill=(185, 195, 210))
        if item.get("comp_summary_2"):
            draw.text((gx + 18, gy + 64), item["comp_summary_2"][:40], font=f_meta, fill=(145, 156, 172))

        for slot_i, p_key in enumerate(("before_path", "after_path")):
            bx = gx + lbl_w + slot_i * (tw + 12)
            p = Path(item[p_key])
            if p.exists():
                im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
                # Authentic downsampling to exact `thumb_w` px wide first!
                tiny = ImageOps.fit(im, (thumb_w, int(round(thumb_w * 3 / 4))), Image.Resampling.LANCZOS)
                if scale_display > 1:
                    tiny = tiny.resize((tw, th), Image.Resampling.NEAREST)
                canvas.paste(tiny, (bx, gy))
            draw.rectangle(
                [bx, gy, bx + tw - 1, gy + th - 1],
                outline=theme.pill_bg if slot_i == 1 else (70, 76, 90),
                width=2 if slot_i == 1 else 1,
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=92, optimize=True)
    return out_path


def build_catalog_grid_120px(
    items: list[dict[str, Any]],
    out_path: Path,
    title: str,
    path_key: str = "after_path",
    cols: int = 6,
    thumb_w: int = 120,
) -> Path:
    """Render an entire catalog grid at exact 120px thumbnail width (true MakerWorld profile grid simulation!)."""
    th = int(round(thumb_w * 3 / 4))
    pad = 12
    lbl_h = 18
    hdr_h = 38
    rows = (len(items) + cols - 1) // cols
    W = pad * 2 + cols * thumb_w + (cols - 1) * pad
    H = hdr_h + rows * (th + lbl_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (22, 24, 30))
    draw = ImageDraw.Draw(canvas)
    f_hdr = load_din(18, 700, 86)
    f_lbl = load_din(11, 600, 90)
    draw.text((pad, 10), title, font=f_hdr, fill=(242, 246, 255))

    for i, item in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = hdr_h + r * (th + lbl_h + pad)
        p = Path(item[path_key])
        if p.exists():
            im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
            tiny = ImageOps.fit(im, (thumb_w, th), Image.Resampling.LANCZOS)
            canvas.paste(tiny, (x, y))
        draw.rectangle([x, y, x + thumb_w - 1, y + th - 1], outline=(58, 64, 78), width=1)
        draw.text((x, y + th + 3), f"{item['model_id']} {item['short_name']}"[:20], font=f_lbl, fill=(196, 204, 218))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=94, optimize=True)
    return out_path


def record_cover_in_registry(registry_path: Path, spec: CoverSpec) -> None:
    """Append/update a model's cover composition in the persistent catalog cover registry."""
    data: dict[str, Any] = {"categories": {k: asdict(v) for k, v in CATEGORY_THEMES.items()}, "models": {}}
    if registry_path.exists():
        try:
            data = json.loads(registry_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    data.setdefault("models", {})[spec.model_id] = {
        "model_name": spec.model_name,
        "category": spec.category,
        "accent_name": CATEGORY_THEMES[spec.category].accent_name,
        "layout": spec.layout,
        "hero_scale_pct": spec.hero_scale_pct,
        "rim_direction": spec.rim_direction,
        "composition_note": spec.composition_note,
    }
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def suggest_next_layout(registry_path: Path, category: CategoryKey) -> LayoutMode:
    """
    Pick the next composition layout for a new upload in `category`, guaranteeing
    no two models in the same category repeat the same layout back-to-back.
    """
    rotation: list[LayoutMode] = [
        "lifestyle_context",
        "macro_bleed",
        "left_split",
        "three_quarter",
        "right_split",
        "top_center",
    ]
    if not registry_path.exists():
        return rotation[0]
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except Exception:
        return rotation[0]
    used = [
        m.get("layout")
        for m in data.get("models", {}).values()
        if m.get("category") == category
    ]
    if not used:
        return rotation[0]
    last_layout = used[-1]
    counts = {lay: used.count(lay) for lay in rotation}
    candidates = [lay for lay in rotation if lay != last_layout]
    candidates.sort(key=lambda lay: (counts[lay], rotation.index(lay)))
    return candidates[0]
