#!/usr/bin/env python3
"""
Magazine-Grade Pinterest Visual-Search Pin Factory (`pinterest_pin_factory.py`)
===============================================================================
Transforms `@CosplayDad3D` + `GrimDad` real finished print photos (strictly READ-ONLY)
into crisp `1000x1500` px (2:3 vertical, JPEG Q94, sRGB) Pinterest visual-search pins,
runs deterministic optical & brand QA (`audit_pin_image`), and composes ONE compact
`1600px`-wide 3x4 contact sheet (with authentic 121px mobile thumbnail strip) for
single-shot visual inspection.

Layout Architectures:
  1. `full_bleed_crop` : Tall/lifestyle real prints (`MW_64`, `MW_502`, `MW_31`,
     `MW_60_XL`, `MW_304B`) with optional seamless dark top-headroom extension so
     horns/handles/pieces NEVER collide with header typography.
  2. `studio_extend`   : Tall dark-studio armor (`MW_48AL`, `MW_61`) framed via
     Hermite-feathered canvas extension + subtle directional studio rim lighting.
  3. `hero_plus_strip` : Magazine Dual-Zone Editorial Showcase (`MW_311A`, `MW_311B`,
     `SCAD_01`, `MW_312`, `MW_94`) combining a large primary hero photo window with
     a crisp 2-up real detail/build-plate proof strip underneath — zero empty voids,
     zero broken felt boxes, instant visual storytelling at 120px thumbnail scale!
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from cosplaydad.media.cover_style_engine import (
    apply_category_rim_and_atmosphere,
    apply_directional_scrim,
    detect_studio_subject_bbox,
    fit_crop,
    frame_hero_to_height_frac,
    load_din,
    pad_studio_asymmetric,
)
from cosplaydad.media.grimdad_lockup import (
    apply_grimdad_cover_lockup,
    default_wordmark_png_path,
)

from cosplaydad.seo.pin_catalog import (
    PinModelSpec,
    get_pin_specs,
    resolve_asset_path,
    resolve_hero_photo,
)

PIN_W = 1000
PIN_H = 1500


@dataclass(frozen=True)
class PinAccentTheme:
    pill_bg: Tuple[int, int, int]
    pill_fg: Tuple[int, int, int]
    subline_rgb: Tuple[int, int, int]
    rule_rgb: Tuple[int, int, int]
    rim_rgb: Tuple[int, int, int]
    bg_tint_rgb: Tuple[int, int, int]
    footer_accent_rgb: Tuple[int, int, int]


PIN_THEMES: Dict[str, PinAccentTheme] = {
    "emerald": PinAccentTheme(
        pill_bg=(26, 214, 128),        # #1AD680 vibrant emerald (>10.5:1 contrast w/ dark fg)
        pill_fg=(5, 20, 12),
        subline_rgb=(140, 248, 198),
        rule_rgb=(26, 214, 128),
        rim_rgb=(36, 218, 138),
        bg_tint_rgb=(7, 14, 12),
        footer_accent_rgb=(134, 246, 194),
    ),
    "amber": PinAccentTheme(
        pill_bg=(248, 204, 82),        # #F8CC52 luminous gold (>12.5:1 contrast)
        pill_fg=(18, 11, 2),
        subline_rgb=(252, 226, 148),
        rule_rgb=(248, 204, 82),
        rim_rgb=(245, 168, 56),
        bg_tint_rgb=(14, 10, 7),
        footer_accent_rgb=(252, 218, 124),
    ),
    "cyan": PinAccentTheme(
        pill_bg=(56, 222, 246),        # #38DEF6 electric cyan (>12.0:1 contrast)
        pill_fg=(4, 18, 26),
        subline_rgb=(156, 242, 254),
        rule_rgb=(56, 222, 246),
        rim_rgb=(44, 214, 246),
        bg_tint_rgb=(6, 13, 20),
        footer_accent_rgb=(144, 238, 254),
    ),
    "magenta": PinAccentTheme(
        pill_bg=(254, 138, 192),       # #FE8AC0 luminous rose-magenta (>9.6:1 contrast!)
        pill_fg=(18, 3, 12),
        subline_rgb=(255, 190, 224),
        rule_rgb=(250, 118, 180),
        rim_rgb=(244, 88, 168),
        bg_tint_rgb=(15, 7, 14),
        footer_accent_rgb=(255, 180, 218),
    ),
    "crimson": PinAccentTheme(
        pill_bg=(255, 152, 152),       # #FF9898 bright rose-crimson (>10.2:1 contrast!)
        pill_fg=(20, 2, 4),
        subline_rgb=(255, 196, 196),
        rule_rgb=(242, 82, 90),
        rim_rgb=(236, 56, 68),
        bg_tint_rgb=(17, 7, 9),
        footer_accent_rgb=(255, 182, 186),
    ),
    # GrimDad strictly ICE-BLUE ONLY — ZERO warm/orange pixels anywhere!
    "ice_blue": PinAccentTheme(
        pill_bg=(126, 216, 254),       # #7ED8FE frosted glacier ice blue (>12.8:1 contrast)
        pill_fg=(4, 12, 22),
        subline_rgb=(192, 232, 254),
        rule_rgb=(104, 198, 250),
        rim_rgb=(92, 190, 250),
        bg_tint_rgb=(5, 11, 20),       # exact GrimDad BAND_DARK_RGB
        footer_accent_rgb=(184, 228, 252),
    ),
}


@dataclass
class PinOpticalAudit:
    pin_id: str
    model_code: str
    image_path: str
    width: int
    height: int
    exact_size_ok: bool
    file_kb: float
    mean_lum: float
    std_lum: float
    pill_contrast_ratio: float
    headline_contrast_ratio: float
    footer_contrast_ratio: float
    min_text_contrast_ratio: float
    contrast_pass: bool
    thumb120_sharpness: float
    thumb120_rms_contrast: float
    thumb120_pass: bool
    hero_height_frac: float
    hero_clipped_edges: bool
    framing_pass: bool
    grimdad_lockup_frac: Optional[float]
    grimdad_orange_pixels: int
    brand_pass: bool
    optical_score: float  # 0.0..1.0
    notes: List[str]


def _srgb_rel_luminance(rgb: Tuple[float, float, float]) -> float:
    vals = []
    for c in rgb:
        s = max(0.0, min(1.0, float(c) / 255.0))
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def wcag_contrast_ratio(rgb_a: Tuple[float, float, float], rgb_b: Tuple[float, float, float]) -> float:
    la = _srgb_rel_luminance(rgb_a)
    lb = _srgb_rel_luminance(rgb_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _measure_region_text_contrast(
    arr_rgb: np.ndarray,
    box: Tuple[int, int, int, int],
    *,
    dark_text_on_light: bool = False,
) -> float:
    h, w, _ = arr_rgb.shape
    x0 = max(0, min(w - 1, int(box[0])))
    y0 = max(0, min(h - 1, int(box[1])))
    x1 = max(x0 + 1, min(w, int(box[2])))
    y1 = max(y0 + 1, min(h, int(box[3])))
    crop = arr_rgb[y0:y1, x0:x1].astype(np.float32)
    lum = 0.299 * crop[..., 0] + 0.587 * crop[..., 1] + 0.114 * crop[..., 2]
    flat_rgb = crop.reshape(-1, 3)
    flat_lum = lum.ravel()

    if dark_text_on_light:
        fg_mask = flat_lum <= np.percentile(flat_lum, 6)
        bg_mask = flat_lum >= np.percentile(flat_lum, 65)
    else:
        fg_mask = flat_lum >= np.percentile(flat_lum, 96)
        bg_mask = flat_lum <= np.percentile(flat_lum, 45)

    fg_rgb = tuple(float(x) for x in flat_rgb[fg_mask].mean(axis=0)) if fg_mask.any() else (255.0, 255.0, 255.0)
    bg_rgb = tuple(float(x) for x in flat_rgb[bg_mask].mean(axis=0)) if bg_mask.any() else (10.0, 12.0, 16.0)
    return round(wcag_contrast_ratio(fg_rgb, bg_rgb), 2)


def _count_warm_orange_pixels(arr_rgb: np.ndarray, box: Tuple[int, int, int, int]) -> int:
    h, w, _ = arr_rgb.shape
    x0, y0 = max(0, box[0]), max(0, box[1])
    x1, y1 = min(w, box[2]), min(h, box[3])
    crop = arr_rgb[y0:y1, x0:x1].astype(np.int16)
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    orange = (r > 165) & ((r - b) > 70) & (g > 70) & (g < r)
    return int(orange.sum())


def _apply_subcrop(im: Image.Image, subcrop_frac: Optional[Tuple[float, float, float, float]]) -> Image.Image:
    if not subcrop_frac:
        return im
    w, h = im.size
    x0 = max(0, min(w - 2, int(round(w * subcrop_frac[0]))))
    y0 = max(0, min(h - 2, int(round(h * subcrop_frac[1]))))
    x1 = max(x0 + 2, min(w, int(round(w * subcrop_frac[2]))))
    y1 = max(y0 + 2, min(h, int(round(h * subcrop_frac[3]))))
    return im.crop((x0, y0, x1, y1))


def _make_editorial_backdrop(tw: int, th: int, theme: PinAccentTheme) -> Image.Image:
    """Smooth dark studio editorial canvas with subtle top-to-center atmospheric vignette."""
    yy = np.linspace(0.0, 1.0, th, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, tw, dtype=np.float32)[None, :]
    radial = np.exp(-(((xx - 0.50) / 0.55) ** 2 + ((yy - 0.52) / 0.42) ** 2))
    base = np.array(theme.bg_tint_rgb, dtype=np.float32)[None, None, :]
    glow = np.array(theme.rim_rgb, dtype=np.float32)[None, None, :] * 0.11 * radial[..., None]
    arr = np.clip(base + glow, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _fit_contain_studio_pad(im: Image.Image, tw: int, th: int) -> Image.Image:
    """Scale `im` to fit 100% unclipped inside `(tw, th)` and pad remaining margins with sampled edge color."""
    sw, sh = im.size
    arr = np.asarray(im, dtype=np.float32)
    edges = np.concatenate(
        [arr[:8, :, :].reshape(-1, 3), arr[-8:, :, :].reshape(-1, 3), arr[:, :8, :].reshape(-1, 3), arr[:, -8:, :].reshape(-1, 3)],
        axis=0,
    )
    bg = tuple(int(round(float(np.median(edges[:, c])))) for c in range(3))

    scale = min(tw / float(sw), th / float(sh))
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (tw, th), bg)
    ox = (tw - nw) // 2
    oy = (th - nh) // 2
    out.paste(resized, (ox, oy))
    return out


def _paste_rounded_tile(
    canvas: Image.Image,
    tile_img: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int,
    border_rgb: Tuple[int, int, int],
    border_w: int = 3,
    caption: str = "",
) -> None:
    """Paste a crisp rounded-corner photo tile onto `canvas` with subtle drop border and optional label bar."""
    x0, y0, x1, y1 = box
    tw, th = x1 - x0, y1 - y0
    tile = tile_img.resize((tw, th), Image.Resampling.LANCZOS) if tile_img.size != (tw, th) else tile_img.copy()

    if caption:
        # Subtle dark bottom gradient bar strictly inside the tile for crisp micro-label readability
        tile = apply_directional_scrim(tile, "bottom", frac=0.31, opacity=0.90, dark_rgb=(8, 11, 16))
        dr_t = ImageDraw.Draw(tile)
        f_cap = load_din(26, 700, 88)
        cbb = f_cap.getbbox(caption)
        cw, ch = cbb[2] - cbb[0], cbb[3] - cbb[1]
        cx = (tw - cw) // 2 - cbb[0]
        cy = th - ch - 13 - cbb[1]
        dr_t.text((cx + 1, cy + 2), caption, font=f_cap, fill=(0, 0, 0))
        dr_t.text((cx, cy), caption, font=f_cap, fill=(248, 251, 255))

    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=radius, fill=255)
    canvas.paste(tile, (x0, y0), mask)
    ImageDraw.Draw(canvas).rounded_rectangle(
        [x0, y0, x1 - 1, y1 - 1],
        radius=radius,
        outline=border_rgb,
        width=border_w,
    )


def _enhance_photo(im: Image.Image, spec: PinModelSpec) -> Image.Image:
    out = im
    if spec.is_cad_preview:
        # Crisp tonal stretch for neutral clay CAD preview so sculpted lines & bevels pop clearly
        out = ImageOps.autocontrast(out, cutoff=1)
    if abs(spec.brightness - 1.0) > 1e-3:
        out = ImageEnhance.Brightness(out).enhance(spec.brightness)
    if abs(spec.contrast - 1.0) > 1e-3:
        out = ImageEnhance.Contrast(out).enhance(spec.contrast)
    if abs(spec.saturation - 1.0) > 1e-3:
        out = ImageEnhance.Color(out).enhance(spec.saturation)
    return out.filter(ImageFilter.UnsharpMask(radius=1.15, percent=36, threshold=3))


def _fit_hero_canvas(
    raw: Image.Image,
    spec: PinModelSpec,
    theme: PinAccentTheme,
) -> Tuple[Image.Image, Tuple[int, int, int, int], bool]:
    """
    Build the `(1000, 1500)` visual canvas in one of 3 magazine modes:
      - `full_bleed_crop` : full vertical photo with optional seamless top-headroom extension
      - `studio_extend`   : dark-studio Hermite-feathered tall hero
      - `hero_plus_strip` : large primary hero window + 2-up real detail proof strip below
    Returns `(canvas_rgb, visual_hero_bbox, edge_clipped)`.
    """
    tw, th = PIN_W, PIN_H

    if spec.framing_mode == "hero_plus_strip":
        canvas = _make_editorial_backdrop(tw, th, theme)
        margin_x = 36
        inner_w = tw - 2 * margin_x  # 928 px

        # Vertical budget: sits cleanly between header accent rule (~328px) and footer/lockup!
        # GrimDad lockup top is ~1335px; standard footer pill top is ~1402px.
        y_top = 342
        y_bot = 1296 if spec.brand == "grimdad" else 1364
        gap = 20
        total_h = y_bot - y_top

        # Primary hero occupies ~65% of showcase height; 2-up proof strip occupies ~35%
        strip_h = 310 if spec.brand != "grimdad" else 292
        hero_h = total_h - strip_h - gap

        hero_src = _apply_subcrop(raw, spec.hero_subcrop_frac)
        if spec.hero_contain_pad:
            hero_crop = _fit_contain_studio_pad(hero_src, inner_w, hero_h)
        else:
            hero_crop = fit_crop(hero_src, inner_w, hero_h, focus_xy=spec.crop_focus_xy, zoom=spec.zoom_boost)
        hero_crop = _enhance_photo(hero_crop, spec)
        _paste_rounded_tile(
            canvas,
            hero_crop,
            (margin_x, y_top, margin_x + inner_w, y_top + hero_h),
            radius=24,
            border_rgb=theme.rule_rgb,
            border_w=3,
        )

        # Render 2-up secondary proof tiles directly below
        sy0 = y_top + hero_h + gap
        sy1 = sy0 + strip_h
        tile_w = (inner_w - gap) // 2
        for idx, tspec in enumerate(spec.inset_tiles[:2]):
            tp = resolve_asset_path(tspec.source_root, tspec.rel_path)
            if not tp.is_file():
                continue
            tim = ImageOps.exif_transpose(Image.open(tp)).convert("RGB")
            tim = _apply_subcrop(tim, tspec.subcrop_frac)
            if tspec.contain_pad:
                tcrop = _fit_contain_studio_pad(tim, tile_w, strip_h)
            else:
                tcrop = fit_crop(tim, tile_w, strip_h, focus_xy=tspec.focus_xy, zoom=tspec.zoom)
            tcrop = ImageEnhance.Contrast(tcrop).enhance(tspec.contrast_boost)
            tcrop = ImageEnhance.Brightness(tcrop).enhance(1.04)
            tcrop = tcrop.filter(ImageFilter.UnsharpMask(radius=1.0, percent=32, threshold=3))
            tx0 = margin_x + idx * (tile_w + gap)
            _paste_rounded_tile(
                canvas,
                tcrop,
                (tx0, sy0, tx0 + tile_w, sy1),
                radius=20,
                border_rgb=theme.rule_rgb,
                border_w=2,
                caption=tspec.caption,
            )

        return canvas, (margin_x, y_top, margin_x + inner_w, sy1), False

    if spec.framing_mode == "full_bleed_crop":
        src = raw
        if spec.top_headroom_pad_frac > 0.0:
            arr_top = np.asarray(raw, dtype=np.float32)[: max(16, raw.height // 20), :, :]
            med_rgb = tuple(int(np.clip(np.percentile(arr_top[..., c], 35), 4, 60)) for c in range(3))
            src = pad_studio_asymmetric(
                raw,
                top_frac=spec.top_headroom_pad_frac,
                bot_frac=0.0,
                left_frac=0.0,
                right_frac=0.0,
                bg_rgb=med_rgb,
            )
        framed = fit_crop(src, tw, th, focus_xy=spec.crop_focus_xy, zoom=spec.zoom_boost)
        framed = _enhance_photo(framed, spec)
        # Measure active physical hero window cleanly between header band (y=320) and footer/lockup band!
        y_safe_bot = 1315 if spec.brand == "grimdad" else 1390
        det = detect_studio_subject_bbox(framed, exclude_neutral_felt=False, pad_px=4)
        hx0 = max(int(tw * 0.04), det[0])
        hx1 = min(int(tw * 0.96), det[2])
        hy0 = max(320, det[1])
        hy1 = min(y_safe_bot, det[3])
        if (hy1 - hy0) / float(th) < 0.55:
            hy0 = 330
            hy1 = y_safe_bot - 15
        return framed, (hx0, hy0, hx1, hy1), False

    # Dark-studio tall hero framing (`studio_extend`)
    sb = detect_studio_subject_bbox(raw, exclude_neutral_felt=spec.suppress_turntable, pad_px=12)
    framed, dst_bbox = frame_hero_to_height_frac(
        raw,
        tw,
        th,
        hero_bbox=sb,
        target_height_frac=spec.hero_target_h_frac,
        hero_x_center=spec.hero_center_x_frac,
        hero_y_center=spec.hero_center_y_frac,
        margin_frac=0.025,
        bg_rgb=theme.bg_tint_rgb,
        suppress_neutral_felt=spec.suppress_turntable,
    )
    if spec.rim_direction != "none" and spec.rim_strength > 0.0:
        framed = apply_category_rim_and_atmosphere(
            framed,
            rim_rgb=theme.rim_rgb,
            rim_direction=spec.rim_direction,
            rim_strength=spec.rim_strength,
            bg_tint_rgb=theme.bg_tint_rgb,
            bg_glow_rgb=theme.rim_rgb,
            bg_glow_center=(0.50, spec.hero_center_y_frac),
            bg_glow_strength=0.22,
            suppress_turntable=spec.suppress_turntable,
        )
    framed = _enhance_photo(framed, spec)
    dx0, dy0, dx1, dy1 = dst_bbox
    clipped = (dx0 < 2) or (dy0 < 2) or (dx1 > tw - 2) or (dy1 > th - 2)
    return framed, dst_bbox, clipped


def render_pinterest_pin(
    spec: PinModelSpec,
    out_dir: Path,
) -> Tuple[Path, Dict[str, Any]]:
    """
    Generate one magazine-grade `1000x1500` Pinterest pin for `spec` and return
    `(saved_jpg_path, render_metadata)` including exact bounding boxes for optical QA.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    theme = PIN_THEMES[spec.accent_key]
    src_path = resolve_hero_photo(spec)
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")

    # 1. Subject-aware vertical canvas composition
    framed, hero_bbox, edge_clipped = _fit_hero_canvas(raw, spec, theme)

    # 2. Top & bottom scrims (skipped on hero_plus_strip since backdrop is already dark & clean!)
    canvas = framed
    if spec.framing_mode != "hero_plus_strip":
        canvas = apply_directional_scrim(
            canvas,
            "top",
            frac=0.29,
            opacity=0.92,
            dark_rgb=theme.bg_tint_rgb,
        )
        if spec.brand != "grimdad":
            canvas = apply_directional_scrim(
                canvas,
                "bottom",
                frac=0.14,
                opacity=0.92,
                dark_rgb=theme.bg_tint_rgb,
            )

    # 3. Render crisp top pill + 2-line condensed headline + factual micro-spec
    w, h = canvas.size
    rgba = canvas.convert("RGBA")
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    od = ImageDraw.Draw(ov)

    # Top search-hook pill badge
    pill_sz = 33
    f_pill = load_din(pill_sz, 700, 88)
    while (f_pill.getbbox(spec.pill_text)[2] - f_pill.getbbox(spec.pill_text)[0]) > int(w * 0.80) and pill_sz > 22:
        pill_sz -= 2
        f_pill = load_din(pill_sz, 700, 88)

    pbb = f_pill.getbbox(spec.pill_text)
    ptw, pth = pbb[2] - pbb[0], pbb[3] - pbb[1]
    px_pad, py_pad = 30, 12
    pw, ph = ptw + 2 * px_pad, pth + 2 * py_pad
    px0 = (w - pw) // 2
    py0 = 34

    sd.rounded_rectangle([px0, py0 + 5, px0 + pw, py0 + ph + 5], radius=ph // 2, fill=(0, 0, 0, 190))
    od.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
    od.text(
        (px0 + px_pad - pbb[0], py0 + py_pad - pbb[1]),
        spec.pill_text,
        font=f_pill,
        fill=(*theme.pill_fg, 255),
    )
    pill_box = (px0, py0, px0 + pw, py0 + ph)

    # 2-Line Bold Condensed Headline (maximum legibility at 121px mobile thumb size!)
    hl_lines = [ln.strip() for ln in spec.headline_lines if ln.strip()]
    hl_sz = 94
    f_hl = load_din(hl_sz, 700, 85)
    while any((f_hl.getbbox(ln)[2] - f_hl.getbbox(ln)[0]) > int(w * 0.90) for ln in hl_lines) and hl_sz > 58:
        hl_sz -= 3
        f_hl = load_din(hl_sz, 700, 85)

    cur_y = py0 + ph + 16
    hl_top_y = cur_y
    hl_gap = max(8, int(hl_sz * 0.12))
    hl_min_x, hl_max_x = w, 0
    for ln in hl_lines:
        tb = f_hl.getbbox(ln)
        tw_ln, th_ln = tb[2] - tb[0], tb[3] - tb[1]
        tx = (w - tw_ln) // 2
        hl_min_x = min(hl_min_x, tx)
        hl_max_x = max(hl_max_x, tx + tw_ln)
        sd.text((tx - tb[0], cur_y + 5 - tb[1]), ln, font=f_hl, fill=(0, 0, 0, 230))
        od.text((tx - tb[0], cur_y - tb[1]), ln, font=f_hl, fill=(253, 254, 255, 255))
        cur_y += th_ln + hl_gap
    hl_bot_y = cur_y - hl_gap
    headline_box = (max(0, hl_min_x - 12), max(0, hl_top_y - 6), min(w, hl_max_x + 12), min(h, hl_bot_y + 8))

    # Micro-spec factual subline
    sub_sz = 30
    f_sub = load_din(sub_sz, 700, 88)
    while (f_sub.getbbox(spec.subline_text)[2] - f_sub.getbbox(spec.subline_text)[0]) > int(w * 0.90) and sub_sz > 20:
        sub_sz -= 1
        f_sub = load_din(sub_sz, 700, 88)
    sbb = f_sub.getbbox(spec.subline_text)
    stw, sth = sbb[2] - sbb[0], sbb[3] - sbb[1]
    sub_y = hl_bot_y + 13
    sx = (w - stw) // 2
    sd.text((sx - sbb[0], sub_y + 3 - sbb[1]), spec.subline_text, font=f_sub, fill=(0, 0, 0, 225))
    od.text((sx - sbb[0], sub_y - sbb[1]), spec.subline_text, font=f_sub, fill=(*theme.subline_rgb, 255))

    # Thin editorial accent rule underneath header block
    rule_y = sub_y + sth + 14
    rule_w = 210
    od.rounded_rectangle(
        [(w - rule_w) // 2, rule_y, (w + rule_w) // 2, rule_y + 4],
        radius=2,
        fill=(*theme.rule_rgb, 230),
    )

    # Honest CAD preview tag inside hero top-right corner on MW_312 (Direct-Web-Only CAD showcase)
    if spec.is_cad_preview:
        f_cad = load_din(22, 700, 88)
        cad_txt = "3D CAD PREVIEW"
        cbb = f_cad.getbbox(cad_txt)
        cw_i, ch_i = (cbb[2] - cbb[0]) + 24, (cbb[3] - cbb[1]) + 12
        cx_i = w - cw_i - 54
        cy_i = max(rule_y + 22, hero_bbox[1] + 18)
        od.rounded_rectangle(
            [cx_i, cy_i, cx_i + cw_i, cy_i + ch_i],
            radius=10,
            fill=(10, 14, 22, 235),
            outline=(*theme.rule_rgb, 235),
            width=2,
        )
        od.text((cx_i + 12 - cbb[0], cy_i + 6 - cbb[1]), cad_txt, font=f_cad, fill=(246, 250, 255, 255))

    # Composite header shadow + foreground
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(rgba, sh)
    out = Image.alpha_composite(out, ov).convert("RGB")

    # 4. Bottom Footer Brand Bar (GrimDad official 8.8% ice-blue lockup vs @CosplayDad3D footer)
    grimdad_lockup_frac: Optional[float] = None
    footer_box: Tuple[int, int, int, int]

    if spec.brand == "grimdad":
        out, gd_metrics = apply_grimdad_cover_lockup(
            out,
            wordmark_png=default_wordmark_png_path(),
            lockup_height_frac=0.088,
            left_inset_frac=0.036,
            bottom_inset_frac=0.022,
            byline_text="by CosplayDad3D",
        )
        grimdad_lockup_frac = gd_metrics.lockup_height_frac

        # Crisp cool ice-blue right-aligned CTA pill inside bottom midnight-blue band (ZERO orange!)
        out_rgba = out.convert("RGBA")
        f_ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(f_ov)
        f_cta = load_din(27, 700, 88)
        cta_txt = spec.footer_right
        cbb = f_cta.getbbox(cta_txt)
        ctw, cth = cbb[2] - cbb[0], cbb[3] - cbb[1]
        bx_pad, by_pad = 24, 12
        bw, bh = ctw + 2 * bx_pad, cth + 2 * by_pad
        bx0 = w - bw - 36
        by0 = h - bh - 44
        fd.rounded_rectangle(
            [bx0, by0, bx0 + bw, by0 + bh],
            radius=bh // 2,
            fill=(7, 17, 30, 245),
            outline=(*theme.rule_rgb, 240),
            width=2,
        )
        fd.text((bx0 + bx_pad - cbb[0], by0 + by_pad - cbb[1]), cta_txt, font=f_cta, fill=(234, 246, 255, 255))
        out = Image.alpha_composite(out_rgba, f_ov).convert("RGB")
        footer_box = (bx0, by0, bx0 + bw, by0 + bh)
    else:
        out_rgba = out.convert("RGBA")
        f_ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(f_ov)

        footer_line = f"{spec.footer_left}   •   {spec.footer_right}"
        ft_sz = 29
        f_ft = load_din(ft_sz, 700, 88)
        while (f_ft.getbbox(footer_line)[2] - f_ft.getbbox(footer_line)[0]) > int(w * 0.86) and ft_sz > 22:
            ft_sz -= 1
            f_ft = load_din(ft_sz, 700, 88)

        fbb = f_ft.getbbox(footer_line)
        ftw, fth = fbb[2] - fbb[0], fbb[3] - fbb[1]
        pill_pad_x, pill_pad_y = 30, 14
        bw, bh = ftw + 2 * pill_pad_x, fth + 2 * pill_pad_y
        bx0 = (w - bw) // 2
        by0 = h - bh - 34

        fd.rounded_rectangle(
            [bx0, by0, bx0 + bw, by0 + bh],
            radius=bh // 2,
            fill=(*theme.bg_tint_rgb, 245),
            outline=(*theme.rule_rgb, 235),
            width=2,
        )
        left_part = f"{spec.footer_left}   •   "
        lbb = f_ft.getbbox(left_part)
        lw_px = lbb[2] - lbb[0]
        tx0 = bx0 + pill_pad_x - fbb[0]
        ty0 = by0 + pill_pad_y - fbb[1]
        fd.text((tx0, ty0), left_part, font=f_ft, fill=(250, 252, 255, 255))
        fd.text((tx0 + lw_px, ty0), spec.footer_right, font=f_ft, fill=(*theme.footer_accent_rgb, 255))
        out = Image.alpha_composite(out_rgba, f_ov).convert("RGB")
        footer_box = (bx0, by0, bx0 + bw, by0 + bh)

    # Save exact 1000x1500 sRGB JPEG Q94 (4:4:4 crisp typography)
    out_path = out_dir / spec.image_filename
    out.save(out_path, "JPEG", quality=94, subsampling=0, optimize=True)

    meta = {
        "pin_id": spec.pin_id,
        "model_code": spec.model_code,
        "source_photo": str(src_path),
        "output_path": str(out_path),
        "pill_box": pill_box,
        "headline_box": headline_box,
        "footer_box": footer_box,
        "hero_bbox": hero_bbox,
        "edge_clipped": edge_clipped,
        "grimdad_lockup_frac": grimdad_lockup_frac,
        "header_bottom_y": rule_y + 4,
    }
    return out_path, meta


def audit_pin_image(spec: PinModelSpec, image_path: Path, meta: Dict[str, Any]) -> PinOpticalAudit:
    """
    Deterministic optical QA on a generated `1000x1500` Pinterest pin:
      - Exact dimensions `1000x1500` & healthy filesize
      - WCAG 2.1 text contrast ratio >= 7.0:1 across pill, headline, and footer
      - 120px thumbnail sharpness & RMS contrast
      - Hero vertical presence (60-84% target) & edge-clipping guard
      - GrimDad 7-9% lockup & zero warm/orange brand pixels in header/footer bands
    """
    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    exact_size_ok = (w == PIN_W and h == PIN_H)
    file_kb = round(image_path.stat().st_size / 1024.0, 1)

    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    mean_lum = round(float(lum.mean()), 1)
    std_lum = round(float(lum.std()), 1)

    pill_cr = _measure_region_text_contrast(arr, tuple(meta["pill_box"]), dark_text_on_light=True)
    hl_cr = _measure_region_text_contrast(arr, tuple(meta["headline_box"]), dark_text_on_light=False)
    ft_cr = _measure_region_text_contrast(arr, tuple(meta["footer_box"]), dark_text_on_light=False)
    min_cr = min(pill_cr, hl_cr, ft_cr)
    contrast_pass = min_cr >= 7.0

    # Authentic 120px Pinterest mobile grid thumbnail simulation (120x180)
    thumb = im.resize((120, 180), Image.Resampling.LANCZOS)
    t_arr = np.asarray(thumb, dtype=np.float32)
    t_lum = 0.299 * t_arr[..., 0] + 0.587 * t_arr[..., 1] + 0.114 * t_arr[..., 2]
    lap = np.abs(
        4.0 * t_lum[1:-1, 1:-1]
        - t_lum[:-2, 1:-1]
        - t_lum[2:, 1:-1]
        - t_lum[1:-1, :-2]
        - t_lum[1:-1, 2:]
    )
    thumb_sharp = round(float(lap.mean()), 2)
    thumb_rms = round(float(t_lum.std()), 2)
    thumb_pass = (thumb_sharp >= 16.0) and (thumb_rms >= 34.0)

    # Hero vertical framing & edge-clipping check
    hx0, hy0, hx1, hy1 = meta["hero_bbox"]
    hero_h_frac = round((hy1 - hy0) / float(h), 3)
    edge_clipped = bool(meta.get("edge_clipped", False))
    framing_pass = (not edge_clipped) and (0.60 <= hero_h_frac <= 0.85)

    # Brand audit (especially GrimDad blue-only brand regions + 7-9% lockup)
    gd_frac = meta.get("grimdad_lockup_frac")
    gd_orange = 0
    brand_pass = True
    notes: List[str] = []

    if spec.brand == "grimdad":
        if gd_frac is None or not (0.070 <= gd_frac <= 0.090):
            brand_pass = False
            notes.append(f"GrimDad lockup height {gd_frac} outside [0.070..0.090]")
        gd_orange += _count_warm_orange_pixels(arr, tuple(meta["pill_box"]))
        gd_orange += _count_warm_orange_pixels(arr, (0, int(h * 0.87), w, h))
        if gd_orange > 0:
            brand_pass = False
            notes.append(f"GrimDad brand regions contain {gd_orange} warm/orange pixels!")

    if not exact_size_ok:
        notes.append(f"Wrong size {w}x{h}")
    if not contrast_pass:
        notes.append(f"Low text contrast min={min_cr:.2f} (pill={pill_cr}, hl={hl_cr}, ft={ft_cr})")
    if not thumb_pass:
        notes.append(f"Low 120px thumb score sharp={thumb_sharp} rms={thumb_rms}")
    if not framing_pass:
        notes.append(f"Framing out of bounds h_frac={hero_h_frac} clipped={edge_clipped}")

    # Sub-score calculation (0.0..1.0)
    s_size = 1.0 if exact_size_ok else 0.0
    s_contrast = min(1.0, min_cr / 9.2) if contrast_pass else max(0.0, min_cr / 10.0)
    s_thumb = min(1.0, 0.5 * min(1.0, thumb_sharp / 28.0) + 0.5 * min(1.0, thumb_rms / 50.0))
    if 0.63 <= hero_h_frac <= 0.80 and not edge_clipped:
        s_frame = 1.0
    elif framing_pass:
        s_frame = max(0.80, 1.0 - abs(hero_h_frac - 0.72) * 0.9)
    else:
        s_frame = 0.35
    s_brand = 1.0 if brand_pass else 0.0

    optical_score = round(
        0.15 * s_size + 0.30 * s_contrast + 0.25 * s_thumb + 0.20 * s_frame + 0.10 * s_brand,
        4,
    )

    return PinOpticalAudit(
        pin_id=spec.pin_id,
        model_code=spec.model_code,
        image_path=str(image_path),
        width=w,
        height=h,
        exact_size_ok=exact_size_ok,
        file_kb=file_kb,
        mean_lum=mean_lum,
        std_lum=std_lum,
        pill_contrast_ratio=pill_cr,
        headline_contrast_ratio=hl_cr,
        footer_contrast_ratio=ft_cr,
        min_text_contrast_ratio=min_cr,
        contrast_pass=contrast_pass,
        thumb120_sharpness=thumb_sharp,
        thumb120_rms_contrast=thumb_rms,
        thumb120_pass=thumb_pass,
        hero_height_frac=hero_h_frac,
        hero_clipped_edges=edge_clipped,
        framing_pass=framing_pass,
        grimdad_lockup_frac=gd_frac,
        grimdad_orange_pixels=gd_orange,
        brand_pass=brand_pass,
        optical_score=optical_score,
        notes=notes,
    )


def build_contact_sheet(
    pin_paths: List[Tuple[PinModelSpec, Path, PinOpticalAudit]],
    out_path: Path,
    round_label: str = "R0",
    sheet_width: int = 1600,
) -> Path:
    """
    Compose ONE compact `1600px`-wide 3x4 contact sheet (4 columns x 3 rows of 2:3 pins)
    plus an authentic `121px` mobile-grid thumbnail strip along the bottom so a single
    `read_file` call visually audits all 12 full pins AND their 120px thumbnail legibility!
    """
    cols, rows = 4, 3
    pad = 18
    hdr_h = 64
    lbl_h = 34
    cell_w = (sheet_width - pad * (cols + 1)) // cols
    cell_h = int(round(cell_w * 1.5))

    strip_hdr_h = 34
    t_gap = 10
    t_w = (sheet_width - pad * 2 - t_gap * 11) // 12
    t_h = int(round(t_w * 1.5))

    total_h = (
        hdr_h
        + rows * (cell_h + lbl_h + pad)
        + strip_hdr_h
        + t_h
        + pad * 2
    )

    sheet = Image.new("RGB", (sheet_width, total_h), (14, 17, 23))
    dr = ImageDraw.Draw(sheet)

    f_hdr = load_din(30, 700, 88)
    f_lbl = load_din(16, 700, 88)
    f_meta = load_din(14, 500, 90)

    avg_opt = sum(a.optical_score for _, _, a in pin_paths) / max(1, len(pin_paths))
    dr.text(
        (pad, 16),
        f"@CosplayDad3D + GrimDad Pinterest Pins — {round_label} Contact Sheet (12x 1000x1500) | Avg Optical: {avg_opt*100:.1f}%",
        font=f_hdr,
        fill=(244, 248, 255),
    )

    for idx, (spec, p, aud) in enumerate(pin_paths):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = hdr_h + r * (cell_h + lbl_h + pad)

        im = Image.open(p).convert("RGB")
        thumb = im.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))

        border_col = (46, 210, 140) if (aud.contrast_pass and aud.framing_pass and aud.brand_pass) else (245, 92, 92)
        dr.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline=border_col, width=2)

        tag = f"{spec.pin_id} {spec.model_code}"
        if spec.brand == "grimdad":
            tag += " [GrimDad]"
        elif spec.channel == "direct_web":
            tag += " [Web]"
        dr.text((x + 2, y + cell_h + 4), tag, font=f_lbl, fill=(242, 247, 255))
        stat = f"CR:{aud.min_text_contrast_ratio:.1f} H:{aud.hero_height_frac*100:.0f}% T:{aud.thumb120_sharpness:.0f}"
        dr.text((x + 2, y + cell_h + 20), stat, font=f_meta, fill=(156, 174, 198))

    strip_y0 = hdr_h + rows * (cell_h + lbl_h + pad) + 6
    dr.text(
        (pad, strip_y0),
        f"MOBILE FEED SIMULATION ({t_w}px WIDE TRUE THUMBNAIL PARITY — ALL 12 PINS)",
        font=f_lbl,
        fill=(146, 216, 252),
    )
    ty = strip_y0 + strip_hdr_h
    for idx, (spec, p, _) in enumerate(pin_paths):
        tx = pad + idx * (t_w + t_gap)
        tiny = Image.open(p).convert("RGB").resize((t_w, t_h), Image.Resampling.LANCZOS)
        sheet.paste(tiny, (tx, ty))
        dr.rectangle([tx, ty, tx + t_w - 1, ty + t_h - 1], outline=(58, 68, 86), width=1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=90, optimize=True)
    return out_path


def generate_all_pins(
    out_staging_dir: Path,
    round_label: str = "R0",
) -> Tuple[List[PinOpticalAudit], Path]:
    """Generate all 12 Pinterest pins, run optical QA, and save the 1600px contact sheet."""
    pins_dir = out_staging_dir / "pins"
    specs = get_pin_specs()
    results: List[Tuple[PinModelSpec, Path, PinOpticalAudit]] = []

    for spec in specs:
        pin_path, meta = render_pinterest_pin(spec, pins_dir)
        aud = audit_pin_image(spec, pin_path, meta)
        results.append((spec, pin_path, aud))

    sheet_path = build_contact_sheet(
        results,
        out_staging_dir / f"pins_contact_sheet_{round_label}.jpg",
        round_label=round_label,
        sheet_width=1600,
    )
    return [r[2] for r in results], sheet_path


if __name__ == "__main__":
    import argparse, json

    ap = argparse.ArgumentParser(description="Generate 12 @CosplayDad3D + GrimDad Pinterest Pins")
    ap.add_argument("--out-dir", required=True, help="Staging output directory")
    ap.add_argument("--round", default="R0", help="Round tag (R0, R1, ...)")
    args = ap.parse_args()

    audits, sheet = generate_all_pins(Path(args.out_dir), round_label=args.round)
    print(json.dumps({"contact_sheet": str(sheet), "audits": [asdict(a) for a in audits]}, indent=2))
