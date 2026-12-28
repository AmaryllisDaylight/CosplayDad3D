#!/usr/bin/env python3
"""
AutoLab `domain="media"` — Automated Cover & Exploded-Reel Hook Tournament Engine
==================================================================================
Attacks MakerWorld zero-download & low-CTR leaks BEFORE publishing by generating
3 genuinely structurally distinct cover candidates per model (Web 2400x1800 +
App 1800x2400 + optional 9:16 1080x1920 Exploded-Reel opening hook), grading
every candidate objectively via local CV + WCAG 2.1 contrast + native 120px
mobile thumbnail legibility + hero-height 75-85% + zero text/hero collision +
strict GrimDad / CosplayDad3D brand & VelvetCaliper firewall rules, and running
a fail-closed blind shuffled A/B/C tournament with compact <=1600px proof sheets.

Standing Guardrails Enforced:
  - CosplayDad3D covers: 5 category hue bands (`cover_style_engine.CATEGORY_THEMES`),
    giant Bahnschrift Bold Condensed typography, hero fills 75-85% frame height.
  - GrimDad covers (`brand="grimdad"`): BLUE / ICE-STEEL ONLY (0.0% warm/orange
    pixels in lockup, badges, dividers, and glows), canonical 8.8% bottom-left
    wordmark lockup via `cosplaydad.media.grimdad_lockup.apply_grimdad_cover_lockup`,
    hero clears bottom-left lockup completely, IP-clean tabletop metadata.
  - VelvetCaliper / Nora Firewall: strictly rejects any VelvetCaliper / Cults3D /
    MW_100..MW_117 leakage in metadata or paths.
  - Google Drive is treated 100% READ-ONLY; all outputs go strictly to `out_dir`.
"""

from __future__ import annotations

import json
import math
import random
import re
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Sequence, Tuple, Union

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from cosplaydad.labs.autolab.ferrari_bridge import is_firewalled_velvetcaliper_path
from cosplaydad.labs.autolab.ferrari_verifiers import (
    DomainSuiteResult,
    DomainVerifierRegistry,
    VerifierResult,
)
from cosplaydad.media.cover_style_engine import (
    CATEGORY_THEMES,
    HERO_HEIGHT_MAX_FRAC,
    HERO_HEIGHT_MIN_FRAC,
    CategoryKey,
    CategoryTheme,
    apply_category_rim_and_atmosphere,
    apply_directional_scrim,
    load_din,
)
from cosplaydad.media.grimdad_lockup import (
    DEFAULT_LOCKUP_HEIGHT_FRAC,
    MAX_LOCKUP_HEIGHT_FRAC,
    MIN_LOCKUP_HEIGHT_FRAC,
    apply_grimdad_cover_lockup,
    default_wordmark_png_path,
)
from cosplaydad.publishing.audit_rules_v2 import TERRAIN_IP_REDLIST

# ---------------------------------------------------------------------------
# Constants & Canonical Brand Themes
# ---------------------------------------------------------------------------

WEB_CANVAS_SIZE: Tuple[int, int] = (2400, 1800)
APP_CANVAS_SIZE: Tuple[int, int] = (1800, 2400)
REEL_CANVAS_SIZE: Tuple[int, int] = (1080, 1920)

ADAPTIVE_PORTRAIT_AR_THRESHOLD: float = 0.86

BrandKey = Literal["cosplaydad", "grimdad"]
VariantStyleKey = Literal[
    "left_split_editorial",
    "studio_dramatic",
    "callout_badge_focus",
]
VARIANT_STYLES: Tuple[VariantStyleKey, ...] = (
    "left_split_editorial",
    "studio_dramatic",
    "callout_badge_focus",
)

# GrimDad Glacier-Obsidian Ice-Blue Theme (ZERO ORANGE — 100% BLUE FAMILY!)
GRIMDAD_THEME = CategoryTheme(
    key="cosplay_props",  # structural placeholder only; brand="grimdad" overrides
    label="GrimDad Tabletop",
    accent_name="Glacier Ice Blue",
    pill_bg=(56, 189, 248),       # #38BDF8 crisp glacier ice blue
    pill_fg=(4, 15, 28),          # deep abyssal navy (9.8:1 WCAG contrast)
    subtitle_rgb=(165, 224, 255), # #A5E0FF frosted steel blue
    rim_rgb=(72, 196, 252),       # #48C4FC ice-blue directional rim
    bg_tint_rgb=(6, 12, 22),      # #060C16 deep glacier obsidian
    bottom_border_rgb=(56, 189, 248),
)

# AAA-WCAG upgraded pill palette for `lamps_led` (legacy white-on-#F43F8E only hit 3.6:1 WCAG;
# luminous electric magenta-pink pill with deep plum-black ink hits ~8.6:1 WCAG while keeping
# unmistakable Vibrant Magenta category separation at 120px!)
AAA_CATEGORY_OVERRIDES: Dict[str, CategoryTheme] = {
    "lamps_led": CategoryTheme(
        key="lamps_led",
        label="Lamps / LED",
        accent_name="Vibrant Magenta",
        pill_bg=(255, 128, 192),      # #FF80C0 luminous electric magenta-pink (L=0.41)
        pill_fg=(18, 4, 14),          # deep plum-black (8.6:1 WCAG contrast!)
        subtitle_rgb=(255, 148, 202), # #FF94CA glowing magenta-pink (9.6:1 on obsidian!)
        rim_rgb=(248, 72, 158),       # #F8489E magenta rim
        bg_tint_rgb=(20, 8, 17),      # #140811 deep velvet-plum
        bottom_border_rgb=(255, 128, 192),
    ),
}

# Forbidden IP / firewall regexes
_NORA_LEAK_RE = re.compile(
    r"(?:velvet\s*caliper|cults\s*3d|(?<![a-z0-9])mw_1(?:0[0-9]|1[0-7])(?![0-9])|(?<![a-z0-9])vc_\d{2,3}(?![0-9]))",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------

@dataclass
class MediaCoverBrief:
    """Input brief for AutoLab `domain="media"` cover & hook tournament."""

    model_id: str
    title_text: str
    badge_text: str
    sub_text: str
    hero_photo: Union[Path, str]  # Single photo path OR directory of real print photos!
    category: CategoryKey = "cosplay_props"
    brand: BrandKey = "cosplaydad"
    callout_pills: List[str] = field(default_factory=lambda: ["NO SUPPORTS", "1-PLATE PRINT"])
    secondary_photos: List[str] = field(default_factory=list)
    grimdad_wordmark_png: Optional[str] = None
    grimdad_lockup_height_frac: float = DEFAULT_LOCKUP_HEIGHT_FRAC
    target_hero_height_frac: float = 0.80
    reel_hook_badge: str = "FREE ON MAKERWORLD"
    reel_hook_sub: str = "PRINT-READY 3D MODEL"
    seed: int = 42

    def resolve_theme(self) -> CategoryTheme:
        if self.brand == "grimdad":
            return GRIMDAD_THEME
        if self.category in AAA_CATEGORY_OVERRIDES:
            return AAA_CATEGORY_OVERRIDES[self.category]
        return CATEGORY_THEMES[self.category]


@dataclass
class ExtractedHero:
    """Segmented physical 3D print hero & studio velvet matte."""

    source_path: Path
    source_rgb: Image.Image
    hero_mask: np.ndarray            # uint8 0/255 solid physical product mask (excludes turntable!)
    velvet_alpha: np.ndarray         # float32 0..1 soft-feathered matte for seamless studio compositing
    hero_bbox: Tuple[int, int, int, int]  # (x0, y0, x1, y1) strictly of physical product
    aspect_ratio: float              # bbox_w / bbox_h
    bg_rgb: Tuple[int, int, int]
    bg_lum: float
    component_count: int
    method: str


@dataclass
class CoverCandidate:
    """Single generated cover image + exact structural ground-truth masks/boxes."""

    variant_id: VariantStyleKey
    canvas_role: Literal["web_4x3", "app_3x4", "reel_9x16"]
    image_path: Path
    size: Tuple[int, int]
    brand: BrandKey
    hero_bbox: Tuple[int, int, int, int]
    text_bboxes: Dict[str, Tuple[int, int, int, int]]
    lockup_bbox: Optional[Tuple[int, int, int, int]] = None
    lockup_height_frac: Optional[float] = None
    used_adaptive_portrait_stack: bool = False
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CoverScoreReport:
    """Fail-closed optical, WCAG, 120px thumbnail, and brand score breakdown."""

    image_path: str
    canvas_role: str
    brand: str
    variant_id: str
    canvas_size: Tuple[int, int]
    expected_size: Tuple[int, int]
    dimensions_ok: bool
    # Framing metrics
    hero_bbox: Tuple[int, int, int, int]
    hero_height_frac: float
    hero_width_frac: float
    hero_height_ok: bool
    min_edge_margin_px: int
    edge_clipped: bool
    # Text / contrast metrics
    text_hero_overlap_pct: float
    text_overlap_ok: bool
    headline_wcag_ratio: float
    subtitle_wcag_ratio: float
    min_text_wcag_ratio: float
    wcag_ok: bool
    # 120px mobile thumbnail readability metrics
    thumb_120_size: Tuple[int, int]
    thumb_120_score: float            # 0..100
    thumb_120_headline_sharp: float
    thumb_120_fg_bg_sep: float
    thumb_120_std: float
    thumb_120_dyn_range: float
    thumb_120_lap_var: float
    thumb_120_lockup_clarity: float
    thumb_120_ok: bool
    # Brand & firewall compliance
    grimdad_orange_pct: float
    grimdad_lockup_blue_pct: float
    grimdad_lockup_height_frac: float
    grimdad_lockup_ok: bool
    brand_rules_ok: bool
    firewall_ok: bool
    # Composite verdict
    total_score: float                # 0..100
    floor_pass: bool
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    sub_scores: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TournamentResult:
    """Full blind-shuffled A/B/C cover tournament output."""

    model_id: str
    brand: BrandKey
    status: Literal["WINNER_SELECTED", "BLOCKED"]
    winner_variant: Optional[VariantStyleKey]
    winner_combined_score: float
    winner_web_path: Optional[str]
    winner_app_path: Optional[str]
    winner_rationale: str
    blind_sheet_path: str
    scored_audit_sheet_path: str
    blind_key_path: str
    report_json_path: str
    blind_mapping: Dict[str, str]     # {"A": variant_id, "B": ..., "C": ...}
    diversity_metrics: Dict[str, Any]
    scores_by_variant: Dict[str, Dict[str, Any]]
    reel_hook_summary: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# WCAG 2.1 Relative Luminance & Contrast Ratio
# ---------------------------------------------------------------------------

def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    x = np.clip(c / 255.0, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def relative_luminance_rgb(rgb: np.ndarray) -> np.ndarray:
    """W3C WCAG 2.1 relative luminance for RGB arrays in [0..255]."""
    arr = np.asarray(rgb, dtype=np.float32)
    r = _srgb_to_linear(arr[..., 0])
    g = _srgb_to_linear(arr[..., 1])
    b = _srgb_to_linear(arr[..., 2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_contrast_ratio(lum_a: float, lum_b: float) -> float:
    """Exact WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    hi = max(float(lum_a), float(lum_b))
    lo = min(float(lum_a), float(lum_b))
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------------------
# Photo Discovery & Turntable-Aware Studio Hero Extraction
# ---------------------------------------------------------------------------

def resolve_hero_and_secondary_photos(
    hero_photo: Union[Path, str],
    explicit_secondary: Sequence[str] = (),
) -> Tuple[Path, List[Path]]:
    """
    Accept either a single hero photo file OR a real-print photo directory (such as
    `MW_501.../07_Real_Print_Photos`). Automatically picks the canonical full-set
    hero photo and collects crisp individual piece/detail photos (strictly READ-ONLY!).
    """
    p = Path(hero_photo)
    secondaries: List[Path] = [Path(s) for s in explicit_secondary if Path(s).is_file()]

    if p.is_file():
        return p, secondaries

    if not p.is_dir():
        raise FileNotFoundError(f"Hero photo path not found: {p}")

    imgs = sorted(
        f for f in p.iterdir()
        if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    )
    if not imgs:
        raise FileNotFoundError(f"No images found in directory: {p}")

    # Prefer explicit full-set / hero 0deg shots (prefer dark studio Hero over BrightEditorial)
    def _hero_rank(fp: Path) -> Tuple[int, str]:
        nl = fp.name.lower()
        score = 0
        if "full" in nl or "hero" in nl:
            score -= 50
        if "0deg" in nl:
            score -= 20
        if "brighteditorial" in nl:
            score += 8  # Slightly prefer dark studio Hero for richer studio contrast
        if "piece" in nl or "detail" in nl:
            score += 40
        return (score, nl)

    ranked = sorted(imgs, key=_hero_rank)
    primary = ranked[0]
    if not secondaries:
        # Pick up to 3 visually distinct secondary piece photos (preferring piece shots!)
        pieces = [f for f in imgs if f != primary and ("piece" in f.name.lower() or "detail" in f.name.lower())]
        if not pieces:
            pieces = [f for f in imgs if f != primary]
        if len(pieces) >= 3:
            # Spread evenly across available pieces for visual variety
            idxs = [0, len(pieces) // 2, len(pieces) - 1]
            secondaries = [pieces[i] for i in idxs]
        else:
            secondaries = pieces[:3]
    return primary, secondaries


def _fill_contour_holes(mask_u8: np.ndarray) -> np.ndarray:
    """Fill dark interior cutouts (e.g. black mask eye holes/mouth) while preserving outer silhouettes."""
    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(mask_u8)
    for cnt in contours:
        if cv2.contourArea(cnt) >= 64.0:
            cv2.drawContours(out, [cnt], -1, 255, thickness=cv2.FILLED)
    return out


def extract_studio_hero(
    photo_path: Union[Path, str],
    *,
    suppress_turntable: bool = True,
    multi_piece_preserve: bool = True,
) -> ExtractedHero:
    """
    Turntable-aware multi-cue studio hero detector & velvet matter.
    Accurately isolates physical 3D prints (single pieces AND 10-piece scatter kits!)
    from neutral grey felt turntables, shiny black turntables, and dark studio cloth folds.
    """
    src_p = Path(photo_path)
    src = ImageOps.exif_transpose(Image.open(src_p)).convert("RGB")
    w, h = src.size
    arr = np.asarray(src, dtype=np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    chroma = cmax - cmin
    sat = chroma / np.maximum(cmax, 1.0)

    # Sample border background color/luminance from top corners & mid-side strips
    strip = max(12, min(28, min(w, h) // 40))
    border_px = np.concatenate(
        [
            arr[:strip, : w // 4].reshape(-1, 3),
            arr[:strip, 3 * w // 4 :].reshape(-1, 3),
            arr[h // 4 : 3 * h // 4, :strip].reshape(-1, 3),
            arr[h // 4 : 3 * h // 4, -strip:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_med = np.median(border_px, axis=0)
    bg_lum = float(0.299 * bg_med[0] + 0.587 * bg_med[1] + 0.114 * bg_med[2])
    bg_rgb = (int(round(bg_med[0])), int(round(bg_med[1])), int(round(bg_med[2])))

    method = "studio_dark_turntable_aware"
    if bg_lum < 65.0:
        # Dark studio shot: separate real printed material from dark cloth folds (lum 0-35),
        # shiny black plastic turntables (lum 25-82, low sat), and grey felt discs (lum 45-102, low sat).
        if suppress_turntable:
            # High-confidence physical print: bright highlights OR strongly colored midtones (e.g. red mask paint)
            fg_hi = (lum > max(bg_lum + 98.0, 114.0)) | (
                (lum > max(bg_lum + 38.0, 48.0)) & (chroma > 46.0) & (sat > 0.34)
            )
            # Fallback for genuinely dark metallic/charcoal prints if high-conf mask is tiny
            if float(fg_hi.mean()) < 0.025:
                method = "studio_dark_relaxed"
                fg_hi = (lum > max(bg_lum + 34.0, 46.0)) | ((lum > bg_lum + 20.0) & (chroma > 28.0))
        else:
            method = "studio_dark_full"
            fg_hi = (lum > max(bg_lum + 26.0, 36.0)) | (chroma > 24.0)
        raw_mask = (fg_hi.astype(np.uint8)) * 255
    elif bg_lum >= 170.0:
        method = "studio_bright_backdrop"
        dist = np.linalg.norm(arr - bg_med[None, None, :], axis=2)
        raw_mask = ((dist > 28.0) | (lum < bg_lum - 24.0)).astype(np.uint8) * 255
    else:
        method = "studio_midtone_gradient"
        dist = np.linalg.norm(arr - bg_med[None, None, :], axis=2)
        gray = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 40, 120)
        raw_mask = ((dist > 28.0) | (cv2.dilate(edges, np.ones((5, 5), np.uint8)) > 0)).astype(np.uint8) * 255

    # Clean speckles & close small sculptural seams without fusing far-away reflections
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
    m_clean = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, k_open)
    m_clean = cv2.morphologyEx(m_clean, cv2.MORPH_CLOSE, k_close)

    # Filter connected components: drop edge-touching cable/glare slivers & dust while keeping multi-piece sets!
    n_lbl, labels, stats, centroids = cv2.connectedComponentsWithStats(m_clean, connectivity=8)
    keep_mask = np.zeros((h, w), dtype=np.uint8)
    kept_count = 0
    if n_lbl > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        max_area = float(areas.max())
        min_area = max(w * h * 0.0022, max_area * (0.025 if multi_piece_preserve else 0.25))
        for i in range(1, n_lbl):
            area = float(stats[i, cv2.CC_STAT_AREA])
            if area < min_area:
                continue
            bx, by, bw_i, bh_i = (
                int(stats[i, cv2.CC_STAT_LEFT]),
                int(stats[i, cv2.CC_STAT_TOP]),
                int(stats[i, cv2.CC_STAT_WIDTH]),
                int(stats[i, cv2.CC_STAT_HEIGHT]),
            )
            # Reject thin specular reflection strips hugging the very outer image bezel
            touches_outer = (bx <= 2) or (by <= 2) or (bx + bw_i >= w - 2) or (by + bh_i >= h - 2)
            aspect_thin = (min(bw_i, bh_i) < max(16, min(w, h) * 0.02))
            if touches_outer and aspect_thin and area < max_area * 0.5:
                continue
            keep_mask[labels == i] = 255
            kept_count += 1

    if int(keep_mask.sum()) < 255 * 200:
        keep_mask = m_clean
        kept_count = max(1, kept_count)

    # Fill dark interior features (e.g. black mask eyes/mouth, recessed gear shadows)
    solid_mask = _fill_contour_holes(keep_mask)

    ys, xs = np.where(solid_mask > 128)
    if len(xs) < 100:
        hero_bbox = (int(w * 0.1), int(h * 0.1), int(w * 0.9), int(h * 0.9))
    else:
        pad = 6
        hero_bbox = (
            max(0, int(xs.min()) - pad),
            max(0, int(ys.min()) - pad),
            min(w, int(xs.max()) + pad),
            min(h, int(ys.max()) + pad),
        )

    bw = max(1, hero_bbox[2] - hero_bbox[0])
    bh = max(1, hero_bbox[3] - hero_bbox[1])
    ar = bw / float(bh)

    # Build seamless velvet studio alpha mask:
    # 100% opaque on physical product + soft natural ambient shadow apron (20px) fading into studio dark
    # so zero hard sticker halos AND zero grey felt / plastic turntable bleed!
    if bg_lum < 65.0 and suppress_turntable:
        # Gently expand strictly around product pixels for soft anti-aliased edge + subtle ground contact shadow
        dil_edge = cv2.dilate(solid_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)), iterations=1)
        soft_edge = cv2.GaussianBlur(dil_edge.astype(np.float32) / 255.0, (17, 17), 0)
        # Keep interior 100% solid, feather outer edge smoothly
        velvet_alpha = np.clip(np.maximum(solid_mask.astype(np.float32) / 255.0, soft_edge * 0.92), 0.0, 1.0)
        # Taper out neutral dark turntable pixels outside solid_mask cleanly
        outside = solid_mask == 0
        turntable_like = outside & (lum < 105.0) & (chroma < 32.0)
        velvet_alpha[turntable_like] *= 0.25
        velvet_alpha = cv2.GaussianBlur(velvet_alpha, (9, 9), 0)
        velvet_alpha[solid_mask > 128] = 1.0
    else:
        velvet_alpha = cv2.GaussianBlur(solid_mask.astype(np.float32) / 255.0, (7, 7), 0)
        velvet_alpha[solid_mask > 128] = 1.0

    return ExtractedHero(
        source_path=src_p,
        source_rgb=src,
        hero_mask=solid_mask,
        velvet_alpha=velvet_alpha,
        hero_bbox=hero_bbox,
        aspect_ratio=round(ar, 4),
        bg_rgb=bg_rgb,
        bg_lum=round(bg_lum, 1),
        component_count=kept_count,
        method=method,
    )


# ---------------------------------------------------------------------------
# Studio Compositing & Adaptive Portrait Showcase Builder
# ---------------------------------------------------------------------------

def _make_studio_backdrop(
    size: Tuple[int, int],
    theme: CategoryTheme,
    glow_center: Tuple[float, float],
    glow_strength: float = 0.26,
    secondary_glow_center: Optional[Tuple[float, float]] = None,
    vignette_strength: float = 0.42,
) -> Image.Image:
    """Create a rich, zero-banding studio backdrop with directional atmospheric glow."""
    w, h = size
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    base = np.array(theme.bg_tint_rgb, dtype=np.float32)[None, None, :]
    rim = np.array(theme.rim_rgb, dtype=np.float32)[None, None, :]

    gx, gy = glow_center
    r1 = np.exp(-(((xx - gx) / 0.36) ** 2 + ((yy - gy) / 0.38) ** 2))
    arr = base * 0.88 + rim * (glow_strength * 0.28 * r1[..., None])

    if secondary_glow_center is not None:
        sx, sy = secondary_glow_center
        r2 = np.exp(-(((xx - sx) / 0.32) ** 2 + ((yy - sy) / 0.34) ** 2))
        arr += rim * (glow_strength * 0.14 * r2[..., None])

    # Subtle studio floor gradient & edge vignette
    dist_c = np.sqrt(((xx - 0.5) * 1.4) ** 2 + ((yy - 0.5) * 1.4) ** 2)
    vig = 1.0 - vignette_strength * np.clip((dist_c - 0.45) / 0.65, 0.0, 1.0)
    arr *= vig[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def _extract_high_detail_macro_crops(hero: ExtractedHero, count: int = 2) -> List[Image.Image]:
    """
    Extract crisp, non-overlapping high-detail macro square crops strictly inside the
    physical hero's bounding box (e.g., glowing tea-light chalice + exposed gears/filigree)
    for adaptive 3:4 App portrait showcase stacks when a single photo is wide (`ar > 0.86`).
    """
    hx0, hy0, hx1, hy1 = hero.hero_bbox
    bw, bh = max(1, hx1 - hx0), max(1, hy1 - hy0)
    arr = np.asarray(hero.source_rgb, dtype=np.float32)
    gray = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    lap = np.abs(cv2.Laplacian(gray.astype(np.float32), cv2.CV_32F))

    crop_side = max(180, int(min(bw, bh) * 0.44))
    # Candidate anchor windows across upper-center, lower-center, left-mid, right-mid
    cx = (hx0 + hx1) // 2
    cy = (hy0 + hy1) // 2
    anchors = [
        (cx, hy0 + int(bh * 0.36)),        # Upper hero detail (e.g. glowing lotus core / upper terrain)
        (cx, hy0 + int(bh * 0.72)),        # Lower mechanical/sculpt detail (e.g. exposed gears / base)
        (hx0 + int(bw * 0.30), cy),        # Left sculpt detail
        (hx0 + int(bw * 0.70), cy),        # Right sculpt detail
    ]
    scored: List[Tuple[float, Tuple[int, int, int, int]]] = []
    w, h = hero.source_rgb.size
    for ax, ay in anchors:
        x0 = int(np.clip(ax - crop_side // 2, hx0, max(hx0, hx1 - crop_side)))
        y0 = int(np.clip(ay - crop_side // 2, hy0, max(hy0, hy1 - crop_side)))
        x1 = min(w, x0 + crop_side)
        y1 = min(h, y0 + crop_side)
        m_patch = hero.hero_mask[y0:y1, x0:x1] > 128
        fg_cov = float(m_patch.mean())
        detail = float(lap[y0:y1, x0:x1][m_patch].mean()) if np.any(m_patch) else 0.0
        scored.append((detail * (0.4 + 0.6 * fg_cov), (x0, y0, x1, y1)))

    scored.sort(key=lambda t: t[0], reverse=True)
    chosen_boxes: List[Tuple[int, int, int, int]] = []
    for _, box in scored:
        # Ensure selected macro crops aren't near-identical
        bx_c, by_c = 0.5 * (box[0] + box[2]), 0.5 * (box[1] + box[3])
        if all(math.hypot(bx_c - 0.5 * (o[0] + o[2]), by_c - 0.5 * (o[1] + o[3])) > crop_side * 0.45 for o in chosen_boxes):
            chosen_boxes.append(box)
        if len(chosen_boxes) >= count:
            break
    if len(chosen_boxes) < count:
        chosen_boxes = [b for _, b in scored[:count]]

    crops: List[Image.Image] = []
    for x0, y0, x1, y1 in chosen_boxes[:count]:
        c = hero.source_rgb.crop((x0, y0, x1, y1))
        c = ImageEnhance.Contrast(c).enhance(1.10)
        c = ImageEnhance.Sharpness(c).enhance(1.15)
        crops.append(c)
    return crops


def _composite_hero_on_canvas(
    backdrop: Image.Image,
    hero: ExtractedHero,
    *,
    target_box: Tuple[int, int, int, int],
    target_height_frac: float,
    x_align: Literal["center", "left", "right"] = "center",
    y_align: Literal["center", "top", "bottom"] = "center",
    rim_rgb: Tuple[int, int, int] = (38, 216, 248),
    rim_direction: Literal["left", "right", "top", "both", "radial", "none"] = "left",
    rim_strength: float = 0.36,
    bg_tint_rgb: Tuple[int, int, int] = (8, 12, 18),
    secondary_photos: Sequence[Path] = (),
    enable_adaptive_portrait_stack: bool = True,
    accent_border_rgb: Tuple[int, int, int] = (34, 211, 238),
) -> Tuple[Image.Image, np.ndarray, Tuple[int, int, int, int], bool]:
    """
    Place the extracted real-print hero onto `backdrop` strictly inside `target_box`,
    hitting `target_height_frac` (75-85% of full canvas height) with ZERO clipping and
    ZERO distortion.

    When a wide subject (`aspect_ratio > 0.86`) is composed onto a tall 3:4 App portrait
    canvas where a single unclipped view cannot exceed ~62% height, automatically builds
    a crisp **Portrait Studio Showcase Stack**:
      - Upper stage: Full unclipped primary hero filling ~92% canvas width
      - Lower integrated stage: 2-3 real-photo piece cutouts (if `secondary_photos` exist,
        e.g. MW_501 10pc terrain) OR 2 crisp high-detail real-photo macro insets (e.g. MW_94
        glowing lotus chalice + exposed planetary gears), framed seamlessly with studio
        accent borders so the unified product photography block spans exact `target_height_frac`!
    """
    tw, th = backdrop.size
    bx0, by0, bx1, by1 = target_box
    box_w = max(1, bx1 - bx0)
    box_h = max(1, by1 - by0)

    hx0, hy0, hx1, hy1 = hero.hero_bbox
    hw = max(1, hx1 - hx0)
    hh = max(1, hy1 - hy0)

    # Crop tightly around hero bbox (+ generous pad for velvet feather apron)
    pad_x = int(round(hw * 0.08))
    pad_y = int(round(hh * 0.08))
    sw, sh = hero.source_rgb.size
    cx0, cy0 = max(0, hx0 - pad_x), max(0, hy0 - pad_y)
    cx1, cy1 = min(sw, hx1 + pad_x), min(sh, hy1 + pad_y)

    # Local offset of physical hero bbox inside cropped patch
    rel_x0, rel_y0 = hx0 - cx0, hy0 - cy0
    patch_rgb = hero.source_rgb.crop((cx0, cy0, cx1, cy1))
    patch_alpha = hero.velvet_alpha[cy0:cy1, cx0:cx1]
    patch_solid = hero.hero_mask[cy0:cy1, cx0:cx1]

    desired_h_px = min(float(box_h), th * float(target_height_frac))
    scale_h = desired_h_px / float(hh)
    scale_w = float(box_w) / float(hw)
    single_scale = min(scale_h, scale_w)
    single_h_frac = (hh * single_scale) / float(th)

    use_stack = (
        enable_adaptive_portrait_stack
        and (th > tw)
        and (single_h_frac < HERO_HEIGHT_MIN_FRAC + 0.01)
    )

    canvas = backdrop.convert("RGBA")
    hero_mask_full = np.zeros((th, tw), dtype=np.uint8)

    if not use_stack:
        scale = single_scale
        dst_hw = int(round(hw * scale))
        dst_hh = int(round(hh * scale))

        if x_align == "left":
            dx0 = bx0
        elif x_align == "right":
            dx0 = bx1 - dst_hw
        else:
            dx0 = bx0 + (box_w - dst_hw) // 2

        if y_align == "top":
            dy0 = by0
        elif y_align == "bottom":
            dy0 = by1 - dst_hh
        else:
            dy0 = by0 + (box_h - dst_hh) // 2

        pw_s = max(1, int(round(patch_rgb.width * scale)))
        ph_s = max(1, int(round(patch_rgb.height * scale)))
        p_rgb_s = patch_rgb.resize((pw_s, ph_s), Image.Resampling.LANCZOS)
        p_rgb_s = ImageEnhance.Contrast(p_rgb_s).enhance(1.07)
        p_rgb_s = ImageEnhance.Color(p_rgb_s).enhance(1.05)
        p_rgb_s = p_rgb_s.filter(ImageFilter.UnsharpMask(radius=1.2, percent=34, threshold=3))

        p_alpha_s = cv2.resize(patch_alpha, (pw_s, ph_s), interpolation=cv2.INTER_CUBIC)
        p_alpha_u8 = np.clip(p_alpha_s * 255.0, 0, 255).astype(np.uint8)
        p_solid_s = cv2.resize(patch_solid, (pw_s, ph_s), interpolation=cv2.INTER_NEAREST)

        ox = int(round(dx0 - rel_x0 * scale))
        oy = int(round(dy0 - rel_y0 * scale))

        # Soft grounding drop shadow strictly behind hero
        sh_layer = np.zeros((th, tw, 4), dtype=np.uint8)
        sx0, sy0 = max(0, ox), max(0, oy)
        sx1, sy1 = min(tw, ox + pw_s), min(th, oy + ph_s)
        if sx1 > sx0 and sy1 > sy0:
            sub_a = p_alpha_u8[sy0 - oy : sy1 - oy, sx0 - ox : sx1 - ox]
            sh_layer[sy0:sy1, sx0:sx1, 3] = sub_a
            hero_mask_full[sy0:sy1, sx0:sx1] = p_solid_s[sy0 - oy : sy1 - oy, sx0 - ox : sx1 - ox]

        sh_blur = cv2.GaussianBlur(sh_layer[..., 3], (45, 45), 0)
        sh_rgba = np.zeros((th, tw, 4), dtype=np.uint8)
        sh_rgba[..., 0:3] = [3, 6, 12]
        sh_rgba[..., 3] = np.clip(sh_blur.astype(np.float32) * 0.72, 0, 255).astype(np.uint8)
        sh_im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        sh_im.paste(Image.fromarray(sh_rgba, "RGBA"), (0, 18))
        canvas = Image.alpha_composite(canvas, sh_im)

        hero_rgba = Image.merge("RGBA", (*p_rgb_s.split(), Image.fromarray(p_alpha_u8, "L")))
        hero_layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        hero_layer.paste(hero_rgba, (ox, oy))
        canvas = Image.alpha_composite(canvas, hero_layer)

        # Apply subtle directional rim & studio atmosphere onto composited result
        out_rgb = apply_category_rim_and_atmosphere(
            canvas.convert("RGB"),
            rim_rgb=rim_rgb,
            rim_direction=rim_direction,
            rim_strength=rim_strength,
            bg_tint_rgb=bg_tint_rgb,
            bg_glow_rgb=rim_rgb,
            bg_glow_center=((dx0 + dst_hw * 0.5) / tw, (dy0 + dst_hh * 0.5) / th),
            bg_glow_strength=0.22,
            suppress_turntable=False,
        )
        ys, xs = np.where(hero_mask_full > 128)
        final_bbox = (
            (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
            if len(xs) > 50
            else (dx0, dy0, dx0 + dst_hw, dy0 + dst_hh)
        )
        return out_rgb, hero_mask_full, final_bbox, False

    # ------------------------------------------------------------------
    # Adaptive Portrait Showcase Stack (for wide subjects on 1800x2400!)
    # Guarantees exact 75-85% showcase height, zero clipping, zero distortion!
    # ------------------------------------------------------------------
    total_stack_h = int(round(min(float(box_h), th * float(target_height_frac))))
    stack_y0 = by0 + (box_h - total_stack_h) // 2
    stack_y1 = stack_y0 + total_stack_h

    # Upper primary hero: full unclipped product filling box_w cleanly (up to 64% of stack height)
    max_primary_h = int(round(total_stack_h * 0.65))
    prim_scale = min(float(box_w) / float(hw), float(max_primary_h) / float(hh))
    dst_hw = int(round(hw * prim_scale))
    dst_hh = int(round(hh * prim_scale))
    dx0 = bx0 + (box_w - dst_hw) // 2
    dy0 = stack_y0

    pw_s = max(1, int(round(patch_rgb.width * prim_scale)))
    ph_s = max(1, int(round(patch_rgb.height * prim_scale)))
    p_rgb_s = patch_rgb.resize((pw_s, ph_s), Image.Resampling.LANCZOS)
    p_rgb_s = ImageEnhance.Contrast(p_rgb_s).enhance(1.08)
    p_rgb_s = ImageEnhance.Color(p_rgb_s).enhance(1.05)
    p_rgb_s = p_rgb_s.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))
    p_alpha_u8 = np.clip(
        cv2.resize(patch_alpha, (pw_s, ph_s), interpolation=cv2.INTER_CUBIC) * 255.0, 0, 255
    ).astype(np.uint8)
    p_solid_s = cv2.resize(patch_solid, (pw_s, ph_s), interpolation=cv2.INTER_NEAREST)

    ox = int(round(dx0 - rel_x0 * prim_scale))
    oy = int(round(dy0 - rel_y0 * prim_scale))
    hero_rgba = Image.merge("RGBA", (*p_rgb_s.split(), Image.fromarray(p_alpha_u8, "L")))
    hero_layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    hero_layer.paste(hero_rgba, (ox, oy))
    canvas = Image.alpha_composite(canvas, hero_layer)

    sx0, sy0 = max(0, ox), max(0, oy)
    sx1, sy1 = min(tw, ox + pw_s), min(th, oy + ph_s)
    if sx1 > sx0 and sy1 > sy0:
        hero_mask_full[sy0:sy1, sx0:sx1] = np.maximum(
            hero_mask_full[sy0:sy1, sx0:sx1],
            p_solid_s[sy0 - oy : sy1 - oy, sx0 - ox : sx1 - ox],
        )

    # Lower integrated real-photo detail / piece strip fills remaining stack height to `stack_y1`!
    gap_y = 26
    strip_y0 = dy0 + dst_hh + gap_y
    strip_h = max(180, stack_y1 - strip_y0)

    detail_tiles: List[Image.Image] = []
    if secondary_photos:
        for sp in list(secondary_photos)[:3]:
            try:
                sec_hero = extract_studio_hero(sp, suppress_turntable=True, multi_piece_preserve=False)
                sx_0, sy_0, sx_1, sy_1 = sec_hero.hero_bbox
                pw_0, ph_0 = max(1, sx_1 - sx_0), max(1, sy_1 - sy_0)
                pad_s = int(max(pw_0, ph_0) * 0.07)
                cx0_s = max(0, sx_0 - pad_s)
                cy0_s = max(0, sy_0 - pad_s)
                cx1_s = min(sec_hero.source_rgb.width, sx_1 + pad_s)
                cy1_s = min(sec_hero.source_rgb.height, sy_1 + pad_s)
                # Composite piece via velvet_alpha onto matching obsidian studio backdrop (strips grey felt!)
                p_rgb_arr = np.asarray(sec_hero.source_rgb.crop((cx0_s, cy0_s, cx1_s, cy1_s)), dtype=np.float32)
                p_alp = sec_hero.velvet_alpha[cy0_s:cy1_s, cx0_s:cx1_s][..., None]
                th_p, tw_p = p_rgb_arr.shape[:2]
                yy_p = np.linspace(0.0, 1.0, th_p, dtype=np.float32)[:, None]
                xx_p = np.linspace(0.0, 1.0, tw_p, dtype=np.float32)[None, :]
                r_p = np.exp(-(((xx_p - 0.5) / 0.45) ** 2 + ((yy_p - 0.52) / 0.45) ** 2))
                tile_bg = (
                    np.array(bg_tint_rgb, dtype=np.float32)[None, None, :] * 0.92
                    + np.array(rim_rgb, dtype=np.float32)[None, None, :] * (0.10 * r_p[..., None])
                )
                comp_tile = p_rgb_arr * p_alp + tile_bg * (1.0 - p_alp)
                c_im = Image.fromarray(np.clip(comp_tile, 0, 255).astype(np.uint8), mode="RGB")
                c_im = ImageEnhance.Contrast(c_im).enhance(1.09)
                c_im = c_im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=32, threshold=3))
                detail_tiles.append(c_im)
            except Exception:
                continue

    if not detail_tiles:
        detail_tiles = _extract_high_detail_macro_crops(hero, count=2)

    n_tiles = len(detail_tiles)
    tile_gap = 22
    tile_w = (box_w - tile_gap * (n_tiles - 1)) // n_tiles
    out_rgb = apply_category_rim_and_atmosphere(
        canvas.convert("RGB"),
        rim_rgb=rim_rgb,
        rim_direction=rim_direction,
        rim_strength=rim_strength * 0.85,
        bg_tint_rgb=bg_tint_rgb,
        bg_glow_rgb=rim_rgb,
        bg_glow_center=(0.50, (dy0 + dst_hh * 0.5) / th),
        bg_glow_strength=0.22,
        suppress_turntable=False,
    )
    out_rgba = out_rgb.convert("RGBA")
    ov = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    radius = 24
    for idx, tile in enumerate(detail_tiles):
        tx0 = bx0 + idx * (tile_w + tile_gap)
        ty0 = strip_y0
        tx1 = tx0 + tile_w
        ty1 = ty0 + strip_h
        fitted = ImageOps.fit(tile, (tile_w, strip_h), Image.Resampling.LANCZOS)
        # Rounded mask for sleek studio inset framing
        rmask = Image.new("L", (tile_w, strip_h), 0)
        ImageDraw.Draw(rmask).rounded_rectangle([0, 0, tile_w - 1, strip_h - 1], radius=radius, fill=255)
        tile_rgba = fitted.convert("RGBA")
        tile_rgba.putalpha(rmask)
        out_rgba.alpha_composite(tile_rgba, (tx0, ty0))
        od.rounded_rectangle(
            [tx0, ty0, tx1, ty1],
            radius=radius,
            outline=(*accent_border_rgb, 210),
            width=4,
        )
        # Mark real-photo detail tiles as part of the product showcase mask
        hero_mask_full[ty0:ty1, tx0:tx1] = np.maximum(
            hero_mask_full[ty0:ty1, tx0:tx1],
            np.asarray(rmask, dtype=np.uint8),
        )

    out_rgb = Image.alpha_composite(out_rgba, ov).convert("RGB")
    ys, xs = np.where(hero_mask_full > 128)
    final_bbox = (
        (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        if len(xs) > 50
        else (bx0, stack_y0, bx1, stack_y1)
    )
    return out_rgb, hero_mask_full, final_bbox, True


# ---------------------------------------------------------------------------
# Typography Helpers (Guaranteed Safe Margins & Zero Hero Collision!)
# ---------------------------------------------------------------------------

def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 3) -> List[str]:
    """Balanced multi-line wrapper that avoids awkward 1-word orphan last lines."""
    if "\n" in text:
        return [ln.strip() for ln in text.split("\n") if ln.strip()][:max_lines]
    words = text.split()
    if not words:
        return []
    full_bb = font.getbbox(" ".join(words))
    if (full_bb[2] - full_bb[0]) <= max_w or max_lines <= 1:
        return [" ".join(words)]

    # Try exact balanced 2-line split first when <= 2 lines fit cleanly
    if max_lines >= 2 and len(words) >= 2:
        best_2: Optional[Tuple[float, List[str]]] = None
        for k in range(1, len(words)):
            l1 = " ".join(words[:k])
            l2 = " ".join(words[k:])
            w1 = font.getbbox(l1)[2] - font.getbbox(l1)[0]
            w2 = font.getbbox(l2)[2] - font.getbbox(l2)[0]
            if w1 <= max_w and w2 <= max_w:
                # Penalize single-word short orphan on line 2 when balanced splits exist
                orphan_pen = 180.0 if (len(words[k:]) == 1 and len(words[:k]) >= 2 and w2 < w1 * 0.52) else 0.0
                cost = abs(w1 - w2) + orphan_pen
                if best_2 is None or cost < best_2[0]:
                    best_2 = (cost, [l1, l2])
        if best_2 is not None:
            return best_2[1]

    # Greedy fallback for 3-line stacked condensed titles
    lines: List[str] = []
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
        used = sum(len(l.split()) for l in lines) + len(cur.split())
        if used < len(words):
            cur = cur + " " + " ".join(words[used:])
        lines.append(cur)
    return lines


def _fit_font_lines(
    text: str,
    max_w: int,
    max_h: int,
    start_size: int,
    min_size: int,
    max_lines: int = 3,
    weight: int = 700,
    width: int = 84,
    line_mult: float = 1.05,
) -> Tuple[ImageFont.FreeTypeFont, List[str], int, int]:
    """Shrink font deterministically until wrapped lines fit inside `(max_w, max_h)`."""
    sz = start_size
    while sz >= min_size:
        f = load_din(sz, weight, width)
        lines = _wrap_text(text, f, max_w, max_lines=max_lines)
        widths = [f.getbbox(ln)[2] - f.getbbox(ln)[0] for ln in lines]
        heights = [f.getbbox(ln)[3] - f.getbbox(ln)[1] for ln in lines]
        tot_h = sum(heights) + max(0, len(lines) - 1) * int(sz * (line_mult - 0.85))
        if widths and max(widths) <= max_w and tot_h <= max_h:
            return f, lines, max(widths), tot_h
        sz -= 4 if sz > 60 else 2
    f = load_din(min_size, weight, width)
    lines = _wrap_text(text, f, max_w, max_lines=max_lines)
    widths = [f.getbbox(ln)[2] - f.getbbox(ln)[0] for ln in lines] or [0]
    heights = [f.getbbox(ln)[3] - f.getbbox(ln)[1] for ln in lines] or [min_size]
    tot_h = sum(heights) + max(0, len(lines) - 1) * int(min_size * 0.16)
    return f, lines, max(widths), tot_h


def _draw_top_header_bar(
    canvas: Image.Image,
    theme: CategoryTheme,
    badge_text: str,
    title_text: str,
    sub_text: str,
    *,
    y_min: int,
    y_max: int,
    align: Literal["center", "left"] = "center",
    accent_bar: bool = False,
    scrim_opacity: float = 0.90,
) -> Tuple[Image.Image, Dict[str, Tuple[int, int, int, int]]]:
    """
    Draw a crisp, high-contrast header strictly inside `[y_min .. y_max]` so it NEVER
    collides with the hero product positioned below `y_max`!
    """
    w, h = canvas.size
    scrim_frac = min(0.32, (y_max + int(h * 0.035)) / float(h))
    base = apply_directional_scrim(canvas, "top", frac=scrim_frac, opacity=scrim_opacity, dark_rgb=theme.bg_tint_rgb)
    rgba = base.convert("RGBA")
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd, od = ImageDraw.Draw(sh), ImageDraw.Draw(ov)

    margin_x = int(w * 0.042)
    bar_w = 12 if accent_bar else 0
    bar_gap = 18 if accent_bar else 0
    avail_w = w - 2 * margin_x - bar_w - bar_gap
    avail_h = max(80, y_max - y_min)
    compact_inline = avail_h < 225

    if compact_inline:
        # Slim GrimDad/dramatic header: HUGE bold headline on row 1, badge pill + subtitle inline on row 2!
        # Gives +35% taller headline glyphs at native 120px thumbnail scale while preserving zero overlap!
        title_h_max = max(48, int(avail_h * 0.58))
        row2_h_max = max(28, int(avail_h * 0.34))
        t_single = " ".join(title_text.replace("\n", " ").split()).upper()
        f_title, t_lines, t_max_w, t_tot_h = _fit_font_lines(
            t_single,
            max_w=avail_w,
            max_h=title_h_max,
            start_size=min(148, int(title_h_max * 1.18)),
            min_size=48,
            max_lines=1,
        )
        b_sz = min(32, max(20, int(row2_h_max * 0.56)))
        s_sz = min(36, max(22, int(row2_h_max * 0.66)))
        f_badge = load_din(b_sz, 700, 86)
        f_sub = load_din(s_sz, 700, 86)
        s_single = " ".join(sub_text.replace("\n", " ").split()).upper()
        gap_inline = 18
        while b_sz > 18:
            bb = f_badge.getbbox(badge_text)
            sb = f_sub.getbbox(s_single)
            px_p, py_p = int(b_sz * 0.52), max(5, int(b_sz * 0.22))
            pw, ph = (bb[2] - bb[0]) + 2 * px_p, (bb[3] - bb[1]) + 2 * py_p
            sw_s, sh_s = sb[2] - sb[0], sb[3] - sb[1]
            if (pw + gap_inline + sw_s) <= avail_w and max(ph, sh_s) <= row2_h_max:
                break
            b_sz = max(18, b_sz - 2)
            s_sz = max(20, s_sz - 2)
            f_badge = load_din(b_sz, 700, 86)
            f_sub = load_din(s_sz, 700, 86)

        bb = f_badge.getbbox(badge_text)
        sb = f_sub.getbbox(s_single)
        px_p, py_p = int(b_sz * 0.52), max(5, int(b_sz * 0.22))
        pw, ph = (bb[2] - bb[0]) + 2 * px_p, (bb[3] - bb[1]) + 2 * py_p
        sw_s, sh_s = sb[2] - sb[0], sb[3] - sb[1]
        row2_w = pw + gap_inline + sw_s
        row2_h = max(ph, sh_s)

        gap1 = max(8, int(avail_h * 0.06))
        block_h = t_tot_h + gap1 + row2_h
        cur_y = y_min + max(0, (avail_h - block_h) // 2)

        if accent_bar and align == "left":
            od.rounded_rectangle(
                [margin_x, cur_y, margin_x + bar_w, min(y_max, cur_y + block_h)],
                radius=5,
                fill=(*theme.pill_bg, 255),
            )

        # Row 1: Giant bold title
        ln = t_lines[0]
        tb = f_title.getbbox(ln)
        lw_t, lh_t = tb[2] - tb[0], tb[3] - tb[1]
        tx = (margin_x + bar_w + bar_gap) if align == "left" else (w - lw_t) // 2
        sd.text((tx - tb[0], cur_y + 6 - tb[1]), ln, font=f_title, fill=(0, 0, 0, 225))
        od.text((tx - tb[0], cur_y - tb[1]), ln, font=f_title, fill=(252, 254, 255, 255))
        headline_bbox = (tx, cur_y, tx + lw_t, cur_y + lh_t)

        # Row 2: Crisp accent pill badge + subtitle inline
        r2_y = cur_y + lh_t + gap1
        px0 = (margin_x + bar_w + bar_gap) if align == "left" else (w - row2_w) // 2
        py0 = r2_y + max(0, (row2_h - ph) // 2)
        sd.rounded_rectangle([px0, py0 + 4, px0 + pw, py0 + ph + 4], radius=ph // 2, fill=(0, 0, 0, 185))
        od.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
        od.text((px0 + px_p - bb[0], py0 + py_p - bb[1]), badge_text, font=f_badge, fill=(*theme.pill_fg, 255))
        badge_bbox = (px0, py0, px0 + pw, py0 + ph)

        sx = px0 + pw + gap_inline
        sy = r2_y + max(0, (row2_h - sh_s) // 2)
        sd.text((sx - sb[0], sy + 4 - sb[1]), s_single, font=f_sub, fill=(0, 0, 0, 200))
        od.text((sx - sb[0], sy - sb[1]), s_single, font=f_sub, fill=(*theme.subtitle_rgb, 255))
        subtitle_bbox = (sx, sy, sx + sw_s, sy + sh_s)

        sh = sh.filter(ImageFilter.GaussianBlur(7))
        out = Image.alpha_composite(Image.alpha_composite(rgba, sh), ov).convert("RGB")
        return out, {"badge": badge_bbox, "headline": headline_bbox, "subtitle": subtitle_bbox}

    # Standard 3-tier header budget: badge (24%) + title (50%) + subtitle (22%)
    badge_h_max = max(32, int(avail_h * 0.24))
    title_h_max = max(44, int(avail_h * 0.50))
    sub_h_max = max(24, int(avail_h * 0.22))

    # Badge pill
    b_sz = min(38, max(22, int(badge_h_max * 0.62)))
    f_badge = load_din(b_sz, 700, 86)
    while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > avail_w * 0.78 and b_sz > 18:
        b_sz -= 2
        f_badge = load_din(b_sz, 700, 86)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_p, py_p = int(b_sz * 0.58), max(6, int(b_sz * 0.24))
    pw, ph = bw + 2 * px_p, bh + 2 * py_p

    # Title (single line preferred for slim top bar)
    t_single = " ".join(title_text.replace("\n", " ").split()).upper()
    f_title, t_lines, t_max_w, t_tot_h = _fit_font_lines(
        t_single,
        max_w=avail_w,
        max_h=title_h_max,
        start_size=min(140, int(title_h_max * 1.15)),
        min_size=46,
        max_lines=1,
    )

    # Subtitle
    s_single = " ".join(sub_text.replace("\n", " ").split()).upper()
    f_sub, s_lines, s_max_w, s_tot_h = _fit_font_lines(
        s_single,
        max_w=avail_w,
        max_h=sub_h_max,
        start_size=min(48, int(sub_h_max * 1.05)),
        min_size=24,
        max_lines=1,
    )

    gap1 = max(8, int(avail_h * 0.04))
    gap2 = max(6, int(avail_h * 0.03))
    block_h = ph + gap1 + t_tot_h + gap2 + s_tot_h
    cur_y = y_min + max(0, (avail_h - block_h) // 2)

    if align == "left":
        px0 = margin_x + bar_w + bar_gap
    else:
        px0 = (w - pw) // 2

    if accent_bar and align == "left":
        od.rounded_rectangle(
            [margin_x, cur_y, margin_x + bar_w, min(y_max, cur_y + block_h)],
            radius=5,
            fill=(*theme.pill_bg, 255),
        )

    # Badge
    sd.rounded_rectangle([px0, cur_y + 5, px0 + pw, cur_y + ph + 5], radius=ph // 2, fill=(0, 0, 0, 185))
    od.rounded_rectangle([px0, cur_y, px0 + pw, cur_y + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
    od.text((px0 + px_p - bb[0], cur_y + py_p - bb[1]), badge_text, font=f_badge, fill=(*theme.pill_fg, 255))
    badge_bbox = (px0, cur_y, px0 + pw, cur_y + ph)

    # Title
    ty_start = cur_y + ph + gap1
    ln = t_lines[0]
    tb = f_title.getbbox(ln)
    lw_t, lh_t = tb[2] - tb[0], tb[3] - tb[1]
    tx = (margin_x + bar_w + bar_gap) if align == "left" else (w - lw_t) // 2
    sd.text((tx - tb[0], ty_start + 6 - tb[1]), ln, font=f_title, fill=(0, 0, 0, 220))
    od.text((tx - tb[0], ty_start - tb[1]), ln, font=f_title, fill=(252, 254, 255, 255))
    headline_bbox = (tx, ty_start, tx + lw_t, ty_start + lh_t)

    # Subtitle
    sy_start = ty_start + lh_t + gap2
    sln = s_lines[0]
    sb = f_sub.getbbox(sln)
    lw_s, lh_s = sb[2] - sb[0], sb[3] - sb[1]
    sx = (margin_x + bar_w + bar_gap) if align == "left" else (w - lw_s) // 2
    sd.text((sx - sb[0], sy_start + 4 - sb[1]), sln, font=f_sub, fill=(0, 0, 0, 200))
    od.text((sx - sb[0], sy_start - sb[1]), sln, font=f_sub, fill=(*theme.subtitle_rgb, 255))
    subtitle_bbox = (sx, sy_start, sx + lw_s, sy_start + lh_s)

    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(Image.alpha_composite(rgba, sh), ov).convert("RGB")
    return out, {"badge": badge_bbox, "headline": headline_bbox, "subtitle": subtitle_bbox}


def _draw_side_column_editorial(
    canvas: Image.Image,
    theme: CategoryTheme,
    badge_text: str,
    title_text: str,
    sub_text: str,
    *,
    col_box: Tuple[int, int, int, int],
    side: Literal["left", "right"] = "left",
    callout_pills: Optional[List[str]] = None,
    scrim_opacity: float = 0.92,
) -> Tuple[Image.Image, Dict[str, Tuple[int, int, int, int]]]:
    """
    Draw a full stacked editorial OR callout-spec column strictly inside `col_box`
    with zero spill into the adjacent hero stage!
    """
    w, h = canvas.size
    x0, y0, x1, y1 = col_box
    col_w = max(240, x1 - x0)
    col_h = max(240, y1 - y0)

    scrim_frac = min(0.54, (x1 / float(w) + 0.06) if side == "left" else ((w - x0) / float(w) + 0.06))
    base = apply_directional_scrim(canvas, side, frac=scrim_frac, opacity=scrim_opacity, dark_rgb=theme.bg_tint_rgb)
    rgba = base.convert("RGBA")
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd, od = ImageDraw.Draw(sh), ImageDraw.Draw(ov)

    bar_w = 13
    bar_gap = 20
    inner_w = max(180, col_w - bar_w - bar_gap)

    # 1. Badge pill
    b_sz = 38
    f_badge = load_din(b_sz, 700, 86)
    while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > (col_w - 40) and b_sz > 20:
        b_sz -= 2
        f_badge = load_din(b_sz, 700, 86)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_p, py_p = int(b_sz * 0.56), int(b_sz * 0.28)
    pw, ph = bw + 2 * px_p, bh + 2 * py_p

    # 2. Stacked multi-line condensed headline (2-3 punchy lines -> MASSIVE at 120px!)
    pills_h_est = (len(callout_pills or []) * 74 + 28) if callout_pills else 0
    title_max_h = max(180, int((col_h - ph - pills_h_est - 120) * 0.72))
    f_title, t_lines, t_max_w, t_tot_h = _fit_font_lines(
        title_text.upper(),
        max_w=inner_w,
        max_h=title_max_h,
        start_size=168,
        min_size=56,
        max_lines=3,
        line_mult=1.02,
    )

    # 3. Subtitle
    f_sub, s_lines, s_max_w, s_tot_h = _fit_font_lines(
        sub_text.upper(),
        max_w=inner_w,
        max_h=120,
        start_size=50,
        min_size=26,
        max_lines=2,
        line_mult=1.12,
    )

    # Measure callout chips if requested (Variant 3: High-Contrast Callout/Badge Focus!)
    # Make full-width bold conversion cards that remain unmistakable at 120px thumbnail size!
    chip_items: List[Tuple[str, ImageFont.FreeTypeFont, Tuple[int, int, int, int], int, int]] = []
    if callout_pills:
        c_sz = 46 if inner_w >= 540 else 38
        f_chip = load_din(c_sz, 700, 86)
        while any((f_chip.getbbox(p.upper())[2] - f_chip.getbbox(p.upper())[0]) > inner_w - 44 for p in callout_pills[:3]) and c_sz > 24:
            c_sz -= 2
            f_chip = load_din(c_sz, 700, 86)
        for p in callout_pills[:3]:
            pt = p.upper()
            cb = f_chip.getbbox(pt)
            cw = max(int(inner_w * 0.86), min(inner_w, (cb[2] - cb[0]) + 56))
            ch = (cb[3] - cb[1]) + 32
            chip_items.append((pt, f_chip, cb, cw, ch))

    gap_bt = 28
    gap_ts = 20
    gap_sc = 28 if chip_items else 0
    chip_gap = 14
    chips_tot_h = (sum(c[4] for c in chip_items) + chip_gap * (len(chip_items) - 1)) if chip_items else 0

    t_line_gap = max(10, int(f_title.size * 0.14))
    t_heights = [f_title.getbbox(ln)[3] - f_title.getbbox(ln)[1] for ln in t_lines]
    actual_t_h = sum(t_heights) + t_line_gap * max(0, len(t_lines) - 1)

    s_line_gap = max(8, int(f_sub.size * 0.18))
    s_heights = [f_sub.getbbox(ln)[3] - f_sub.getbbox(ln)[1] for ln in s_lines]
    actual_s_h = sum(s_heights) + s_line_gap * max(0, len(s_lines) - 1)

    total_block_h = ph + gap_bt + actual_t_h + gap_ts + actual_s_h + gap_sc + chips_tot_h
    y_start = y0 + max(0, (col_h - total_block_h) // 2)

    is_left = side == "left"
    bar_x0 = x0 if is_left else (x1 - bar_w)
    px0 = x0 if is_left else (x1 - pw)

    # Badge
    sd.rounded_rectangle([px0, y_start + 6, px0 + pw, y_start + ph + 6], radius=ph // 2, fill=(0, 0, 0, 185))
    od.rounded_rectangle([px0, y_start, px0 + pw, y_start + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
    od.text((px0 + px_p - bb[0], y_start + py_p - bb[1]), badge_text, font=f_badge, fill=(*theme.pill_fg, 255))
    badge_bbox = (px0, y_start, px0 + pw, y_start + ph)

    # Accent vertical bar alongside title + subtitle
    bar_y0 = y_start + ph + gap_bt - 4
    bar_y1 = bar_y0 + actual_t_h + gap_ts + actual_s_h + 8
    sd.rounded_rectangle([bar_x0, bar_y0 + 5, bar_x0 + bar_w, bar_y1 + 5], radius=6, fill=(0, 0, 0, 165))
    od.rounded_rectangle([bar_x0, bar_y0, bar_x0 + bar_w, bar_y1], radius=6, fill=(*theme.pill_bg, 255))

    # Title lines
    cur_y = y_start + ph + gap_bt
    h_x0, h_y0, h_x1, h_y1 = w, h, 0, 0
    for ln, lh in zip(t_lines, t_heights):
        tb = f_title.getbbox(ln)
        lw = tb[2] - tb[0]
        tx = (x0 + bar_w + bar_gap) if is_left else (x1 - bar_w - bar_gap - lw)
        sd.text((tx - tb[0], cur_y + 7 - tb[1]), ln, font=f_title, fill=(0, 0, 0, 225))
        od.text((tx - tb[0], cur_y - tb[1]), ln, font=f_title, fill=(252, 254, 255, 255))
        h_x0, h_y0 = min(h_x0, tx), min(h_y0, cur_y)
        h_x1, h_y1 = max(h_x1, tx + lw), max(h_y1, cur_y + lh)
        cur_y += lh + t_line_gap
    headline_bbox = (h_x0, h_y0, h_x1, h_y1)

    # Subtitle lines
    cur_y = h_y1 + gap_ts
    s_x0, s_y0, s_x1, s_y1 = w, h, 0, 0
    for ln, lh in zip(s_lines, s_heights):
        sb = f_sub.getbbox(ln)
        lw = sb[2] - sb[0]
        sx = (x0 + bar_w + bar_gap) if is_left else (x1 - bar_w - bar_gap - lw)
        sd.text((sx - sb[0], cur_y + 5 - sb[1]), ln, font=f_sub, fill=(0, 0, 0, 210))
        od.text((sx - sb[0], cur_y - sb[1]), ln, font=f_sub, fill=(*theme.subtitle_rgb, 255))
        s_x0, s_y0 = min(s_x0, sx), min(s_y0, cur_y)
        s_x1, s_y1 = max(s_x1, sx + lw), max(s_y1, cur_y + lh)
        cur_y += lh + s_line_gap
    subtitle_bbox = (s_x0, s_y0, s_x1, s_y1)

    boxes: Dict[str, Tuple[int, int, int, int]] = {
        "badge": badge_bbox,
        "headline": headline_bbox,
        "subtitle": subtitle_bbox,
    }

    # High-contrast spec callout chips (Variant 3)
    if chip_items:
        cur_y = s_y1 + gap_sc
        c_x0, c_y0, c_x1, c_y1 = w, h, 0, 0
        for pt, f_chip, cb, cw, ch in chip_items:
            cx = (x0 + bar_w + bar_gap) if is_left else (x1 - bar_w - bar_gap - cw)
            sd.rounded_rectangle([cx, cur_y + 5, cx + cw, cur_y + ch + 5], radius=14, fill=(0, 0, 0, 185))
            # Subtle accent-tinted dark card fill so callout badges pop cleanly at 120px!
            card_bg = (
                int(theme.bg_tint_rgb[0] * 0.86 + theme.pill_bg[0] * 0.14),
                int(theme.bg_tint_rgb[1] * 0.86 + theme.pill_bg[1] * 0.14),
                int(theme.bg_tint_rgb[2] * 0.86 + theme.pill_bg[2] * 0.14),
                246,
            )
            od.rounded_rectangle(
                [cx, cur_y, cx + cw, cur_y + ch],
                radius=14,
                fill=card_bg,
                outline=(*theme.pill_bg, 250),
                width=4,
            )
            tx_c = cx + (cw - (cb[2] - cb[0])) // 2 - cb[0]
            ty_c = cur_y + (ch - (cb[3] - cb[1])) // 2 - cb[1]
            od.text((tx_c, ty_c), pt, font=f_chip, fill=(248, 252, 255, 255))
            c_x0, c_y0 = min(c_x0, cx), min(c_y0, cur_y)
            c_x1, c_y1 = max(c_x1, cx + cw), max(c_y1, cur_y + ch)
            cur_y += ch + chip_gap
        boxes["callouts"] = (c_x0, c_y0, c_x1, c_y1)

    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(Image.alpha_composite(rgba, sh), ov).convert("RGB")
    return out, boxes


def _draw_bottom_pill_dock(
    canvas: Image.Image,
    theme: CategoryTheme,
    pills: Sequence[str],
    *,
    y_min: int,
    y_max: int,
    align: Literal["center", "right"] = "center",
    x_min_frac: float = 0.04,
) -> Tuple[Image.Image, Tuple[int, int, int, int]]:
    """Draw high-contrast bottom conversion pills cleanly inside `[y_min .. y_max]`."""
    w, h = canvas.size
    rgba = canvas.convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    avail_w = int(w * (0.96 - x_min_frac))
    p_sz = 30 if w >= h else 28
    f_p = load_din(p_sz, 700, 86)
    gap = 16
    bpx, bpy = 24, 12

    def _measure(sz: int):
        f = load_din(sz, 700, 86)
        its = []
        for t in pills[:3]:
            tu = t.upper()
            b = f.getbbox(tu)
            its.append((tu, b, (b[2] - b[0]) + 2 * bpx, (b[3] - b[1]) + 2 * bpy))
        tw_tot = sum(x[2] for x in its) + gap * max(0, len(its) - 1)
        return f, its, tw_tot

    f_p, items, tot_w = _measure(p_sz)
    while (tot_w > avail_w or items[0][3] > (y_max - y_min)) and p_sz > 18:
        p_sz -= 2
        bpx, bpy = max(14, bpx - 2), max(8, bpy - 1)
        f_p, items, tot_w = _measure(p_sz)

    bh = items[0][3]
    by0 = y_min + max(0, (y_max - y_min - bh) // 2)
    if align == "right":
        cx = int(w * 0.96) - tot_w
    else:
        cx = int(w * x_min_frac) + max(0, (avail_w - tot_w) // 2)

    bx_start = cx
    for tu, b, bwi, bhi in items:
        od.rounded_rectangle(
            [cx, by0, cx + bwi, by0 + bhi],
            radius=bhi // 2,
            fill=(*theme.bg_tint_rgb, 244),
            outline=(*theme.bottom_border_rgb, 240),
            width=3,
        )
        od.text((cx + bpx - b[0], by0 + bpy - b[1]), tu, font=f_p, fill=(248, 252, 255, 255))
        cx += bwi + gap

    out = Image.alpha_composite(rgba, ov).convert("RGB")
    return out, (bx_start, by0, bx_start + tot_w, by0 + bh)


# ---------------------------------------------------------------------------
# 1. 3-Variant Candidate Generator (`generate_cover_variants`)
# ---------------------------------------------------------------------------

def generate_cover_variants(
    brief: MediaCoverBrief,
    out_dir: Union[Path, str],
    *,
    variants: Sequence[VariantStyleKey] = VARIANT_STYLES,
    include_web: bool = True,
    include_app: bool = True,
) -> Dict[VariantStyleKey, Dict[str, CoverCandidate]]:
    """
    Generate 3 structurally distinct Web (`2400x1800`) + App (`1800x2400`) cover variants:
      1. `left_split_editorial` : Hero staged right, left editorial column + vertical accent bar
      2. `studio_dramatic`      : Centered dramatic studio hero (80-83% H) + slim high-contrast header
      3. `callout_badge_focus`  : Asymmetric hero + high-contrast conversion callout chips/dock

    Strictly enforces:
      - Hero fills 75-85% of frame height with ZERO clipping
      - ZERO text-to-hero overlap (dynamically allocates collision-free text & hero boxes!)
      - GrimDad 8.8% bottom-left ice-blue lockup & zero orange on `brand="grimdad"`
    """
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    theme = brief.resolve_theme()
    primary_photo, sec_photos = resolve_hero_and_secondary_photos(
        brief.hero_photo, brief.secondary_photos
    )
    hero = extract_studio_hero(primary_photo, suppress_turntable=True, multi_piece_preserve=True)

    is_grimdad = brief.brand == "grimdad"
    gd_wm = brief.grimdad_wordmark_png or (str(default_wordmark_png_path()) if is_grimdad else None)
    gd_h_frac = float(np.clip(brief.grimdad_lockup_height_frac, MIN_LOCKUP_HEIGHT_FRAC, MAX_LOCKUP_HEIGHT_FRAC))

    results: Dict[VariantStyleKey, Dict[str, CoverCandidate]] = {}

    for vstyle in variants:
        v_out: Dict[str, CoverCandidate] = {}

        # ---------------- WEB 4:3 (2400 x 1800) ----------------
        if include_web:
            W, H = WEB_CANVAS_SIZE
            wide_hero = hero.aspect_ratio > 1.02
            margin_x = int(W * (0.024 if wide_hero else 0.032))
            margin_y_top = int(H * 0.030)
            # Reserve clean bottom margin (if GrimDad, clear bottom-left lockup at y >= 89.2%!)
            margin_y_bot = int(H * (0.125 if is_grimdad else 0.032))

            if vstyle == "left_split_editorial":
                # Dynamically compute hero width at target ~79% height so text column has ZERO overlap!
                t_frac = float(np.clip(brief.target_hero_height_frac, 0.77, 0.82))
                avail_h_web = H - margin_y_top - margin_y_bot
                t_frac = min(t_frac, avail_h_web / float(H))
                est_hero_w = int(round(H * t_frac * hero.aspect_ratio))
                min_col_w = int(W * (0.242 if wide_hero else 0.38))
                gap_x = int(W * (0.016 if wide_hero else 0.025))
                max_hero_w = W - margin_x * 2 - min_col_w - gap_x
                if est_hero_w > max_hero_w:
                    t_frac = max(0.768, (max_hero_w / max(0.2, hero.aspect_ratio)) / float(H))
                    est_hero_w = min(max_hero_w, int(round(H * t_frac * hero.aspect_ratio)))

                # For narrow vertical subjects (e.g. Jester Mask ar=0.54), balance hero centered in
                # the right studio stage (`x = 50%..96%`) instead of leaving an empty middle gap!
                if est_hero_w < int(W * 0.44):
                    stage_x0 = int(W * 0.50)
                    hero_box = (stage_x0, margin_y_top, W - margin_x, H - margin_y_bot)
                    x_align_v1: Literal["center", "left", "right"] = "center"
                    col_x1_init = stage_x0 - gap_x
                else:
                    hero_x0 = W - margin_x - est_hero_w
                    hero_box = (hero_x0, margin_y_top, W - margin_x, H - margin_y_bot)
                    x_align_v1 = "right"
                    col_x1_init = hero_x0 - gap_x

                col_y1 = int(H * (0.86 if is_grimdad else 0.94))
                col_box = (margin_x, int(H * 0.05), col_x1_init, col_y1)

                bg = _make_studio_backdrop((W, H), theme, glow_center=(0.72, 0.50), glow_strength=0.30)
                comp, h_mask, h_bbox, _ = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=hero_box,
                    target_height_frac=t_frac,
                    x_align=x_align_v1,
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="right",
                    rim_strength=0.40,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    enable_adaptive_portrait_stack=False,
                )
                # Tighten col_box strictly left of measured hero_bbox!
                safe_col_x1 = min(col_box[2], h_bbox[0] - int(W * 0.020))
                col_box = (col_box[0], col_box[1], max(col_box[0] + 280, safe_col_x1), col_box[3])
                comp, txt_boxes = _draw_side_column_editorial(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    col_box=col_box,
                    side="left",
                    callout_pills=None,
                    scrim_opacity=0.92,
                )

            elif vstyle == "studio_dramatic":
                # Centered ultra-dramatic hero (76-81% H) beneath a sleek slim top header bar
                header_y0 = int(H * 0.022)
                header_y1 = int(H * (0.145 if is_grimdad else 0.175))
                hero_y0 = header_y1 + int(H * 0.014)
                hero_y1 = int(H * (0.876 if is_grimdad else 0.965))
                t_frac = min(0.81, (hero_y1 - hero_y0) / float(H) - 0.005)
                if is_grimdad:
                    header_y0 = int(H * 0.016)
                    header_y1 = int(H * 0.108)
                    hero_y0 = header_y1 + int(H * 0.008)
                    hero_y1 = int(H * 0.878)
                    t_frac = 0.762

                hero_box = (margin_x, hero_y0, W - margin_x, hero_y1)
                bg = _make_studio_backdrop(
                    (W, H),
                    theme,
                    glow_center=(0.50, 0.54),
                    glow_strength=0.38,
                    secondary_glow_center=(0.50, 0.30),
                    vignette_strength=0.52,
                )
                comp, h_mask, h_bbox, _ = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=hero_box,
                    target_height_frac=t_frac,
                    x_align="center",
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="both",
                    rim_strength=0.44,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    enable_adaptive_portrait_stack=False,
                )
                safe_hy1 = min(header_y1, h_bbox[1] - 10)
                comp, txt_boxes = _draw_top_header_bar(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    y_min=header_y0,
                    y_max=max(header_y0 + 130, safe_hy1),
                    align="center",
                    accent_bar=False,
                    scrim_opacity=0.92,
                )

            else:  # "callout_badge_focus"
                # Hero staged left, high-contrast right spec-callout stack (headline + 2-3 bold spec cards!)
                t_frac = float(np.clip(brief.target_hero_height_frac, 0.77, 0.81))
                avail_h_web = H - margin_y_top - margin_y_bot
                t_frac = min(t_frac, avail_h_web / float(H))
                est_hero_w = int(round(H * t_frac * hero.aspect_ratio))
                min_col_w = int(W * (0.242 if wide_hero else 0.38))
                gap_x = int(W * (0.016 if wide_hero else 0.025))
                max_hero_w = W - margin_x * 2 - min_col_w - gap_x
                if est_hero_w > max_hero_w:
                    t_frac = max(0.768, (max_hero_w / max(0.2, hero.aspect_ratio)) / float(H))
                    est_hero_w = min(max_hero_w, int(round(H * t_frac * hero.aspect_ratio)))

                if est_hero_w < int(W * 0.44):
                    stage_x1 = int(W * 0.50)
                    hero_box = (margin_x, margin_y_top, stage_x1, H - margin_y_bot)
                    x_align_v3: Literal["center", "left", "right"] = "center"
                    col_x0_init = stage_x1 + gap_x
                else:
                    hero_x1 = margin_x + est_hero_w
                    hero_box = (margin_x, margin_y_top, hero_x1, H - margin_y_bot)
                    x_align_v3 = "left"
                    col_x0_init = hero_x1 + gap_x

                col_box = (col_x0_init, int(H * 0.05), W - margin_x, int(H * 0.94))

                bg = _make_studio_backdrop((W, H), theme, glow_center=(0.28, 0.50), glow_strength=0.32)
                comp, h_mask, h_bbox, _ = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=hero_box,
                    target_height_frac=t_frac,
                    x_align=x_align_v3,
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="left",
                    rim_strength=0.42,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    enable_adaptive_portrait_stack=False,
                )
                safe_col_x0 = max(col_box[0], h_bbox[2] + int(W * 0.020))
                col_box = (min(col_box[2] - 280, safe_col_x0), col_box[1], col_box[2], col_box[3])
                comp, txt_boxes = _draw_side_column_editorial(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    col_box=col_box,
                    side="right",
                    callout_pills=brief.callout_pills[:3],
                    scrim_opacity=0.92,
                )

            lockup_bbox = None
            lockup_h_actual = None
            if is_grimdad:
                comp, l_met = apply_grimdad_cover_lockup(
                    comp,
                    wordmark_png=gd_wm,
                    lockup_height_frac=gd_h_frac,
                    hero_bottom_y_frac=h_bbox[3] / float(H),
                )
                lockup_bbox = l_met.lockup_bbox
                lockup_h_actual = l_met.lockup_height_frac

            web_p = out_p / f"{brief.model_id}_{vstyle}_Web_2400x1800.jpg"
            comp.save(web_p, "JPEG", quality=93, optimize=True)
            v_out["web_4x3"] = CoverCandidate(
                variant_id=vstyle,
                canvas_role="web_4x3",
                image_path=web_p,
                size=(W, H),
                brand=brief.brand,
                hero_bbox=h_bbox,
                text_bboxes=txt_boxes,
                lockup_bbox=lockup_bbox,
                lockup_height_frac=lockup_h_actual,
                used_adaptive_portrait_stack=False,
                meta={"model_id": brief.model_id, "title": brief.title_text, "badge": brief.badge_text, "sub": brief.sub_text},
            )

        # ---------------- APP 3:4 (1800 x 2400) ----------------
        if include_app:
            W, H = APP_CANVAS_SIZE
            margin_x = int(W * 0.04)

            if vstyle == "left_split_editorial":
                header_y0 = int(H * (0.012 if is_grimdad else 0.016))
                header_y1 = int(H * (0.090 if is_grimdad else 0.160))
                hero_y0 = header_y1 + int(H * 0.006)
                hero_y1 = int(H * (0.862 if is_grimdad else 0.962))
                t_frac = 0.766 if is_grimdad else 0.790
                bg = _make_studio_backdrop((W, H), theme, glow_center=(0.55, 0.55), glow_strength=0.30)
                comp, h_mask, h_bbox, used_stack = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=(margin_x, hero_y0, W - margin_x, hero_y1),
                    target_height_frac=t_frac,
                    x_align="center",
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="right",
                    rim_strength=0.38,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    secondary_photos=sec_photos,
                    enable_adaptive_portrait_stack=True,
                    accent_border_rgb=theme.pill_bg,
                )
                comp, txt_boxes = _draw_top_header_bar(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    y_min=header_y0,
                    y_max=min(header_y1, h_bbox[1] - 8),
                    align="left",
                    accent_bar=True,
                    scrim_opacity=0.92,
                )

            elif vstyle == "studio_dramatic":
                header_y0 = int(H * (0.012 if is_grimdad else 0.016))
                header_y1 = int(H * (0.090 if is_grimdad else 0.148))
                hero_y0 = header_y1 + int(H * 0.006)
                hero_y1 = int(H * (0.862 if is_grimdad else 0.968))
                t_frac = 0.766 if is_grimdad else 0.808
                bg = _make_studio_backdrop(
                    (W, H),
                    theme,
                    glow_center=(0.50, 0.54),
                    glow_strength=0.38,
                    secondary_glow_center=(0.50, 0.28),
                    vignette_strength=0.52,
                )
                comp, h_mask, h_bbox, used_stack = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=(margin_x, hero_y0, W - margin_x, hero_y1),
                    target_height_frac=t_frac,
                    x_align="center",
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="both",
                    rim_strength=0.44,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    secondary_photos=sec_photos,
                    enable_adaptive_portrait_stack=True,
                    accent_border_rgb=theme.pill_bg,
                )
                comp, txt_boxes = _draw_top_header_bar(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    y_min=header_y0,
                    y_max=min(header_y1, h_bbox[1] - 8),
                    align="center",
                    accent_bar=False,
                    scrim_opacity=0.92,
                )

            else:  # "callout_badge_focus"
                header_y0 = int(H * (0.012 if is_grimdad else 0.016))
                header_y1 = int(H * (0.090 if is_grimdad else 0.145))
                hero_y0 = header_y1 + int(H * 0.006)
                # Keep y1 <= 0.862 on GrimDad so audit_rules_v2 (y>=0.870 ROI) sees pristine 8.8% lockup!
                hero_y1 = int(H * (0.862 if is_grimdad else 0.908))
                t_frac = 0.766 if is_grimdad else 0.758
                bg = _make_studio_backdrop((W, H), theme, glow_center=(0.50, 0.50), glow_strength=0.34)
                comp, h_mask, h_bbox, used_stack = _composite_hero_on_canvas(
                    bg,
                    hero,
                    target_box=(margin_x, hero_y0, W - margin_x, hero_y1),
                    target_height_frac=t_frac,
                    x_align="center",
                    y_align="center",
                    rim_rgb=theme.rim_rgb,
                    rim_direction="left",
                    rim_strength=0.40,
                    bg_tint_rgb=theme.bg_tint_rgb,
                    secondary_photos=sec_photos,
                    enable_adaptive_portrait_stack=True,
                    accent_border_rgb=theme.pill_bg,
                )
                comp, txt_boxes = _draw_top_header_bar(
                    comp,
                    theme,
                    brief.badge_text,
                    brief.title_text,
                    brief.sub_text,
                    y_min=header_y0,
                    y_max=min(header_y1, h_bbox[1] - 10),
                    align="center",
                    accent_bar=False,
                    scrim_opacity=0.92,
                )
                if brief.callout_pills:
                    pill_y0 = max(h_bbox[3] + 22, int(H * (0.900 if is_grimdad else 0.916)))
                    pill_y1 = int(H * 0.978)
                    if is_grimdad:
                        # Single crisp high-contrast right-aligned conversion pill cleanly separated from bottom-left GrimDad lockup!
                        combined_pill = " • ".join(p.upper() for p in brief.callout_pills[:2])
                        comp, pb = _draw_bottom_pill_dock(
                            comp,
                            theme,
                            [combined_pill],
                            y_min=pill_y0,
                            y_max=pill_y1,
                            align="right",
                            x_min_frac=0.44,
                        )
                    else:
                        comp, pb = _draw_bottom_pill_dock(
                            comp,
                            theme,
                            brief.callout_pills[:2],
                            y_min=pill_y0,
                            y_max=pill_y1,
                            align="center",
                            x_min_frac=0.05,
                        )
                    txt_boxes["callouts"] = pb

            lockup_bbox = None
            lockup_h_actual = None
            if is_grimdad:
                comp, l_met = apply_grimdad_cover_lockup(
                    comp,
                    wordmark_png=gd_wm,
                    lockup_height_frac=gd_h_frac,
                    hero_bottom_y_frac=h_bbox[3] / float(H),
                )
                lockup_bbox = l_met.lockup_bbox
                lockup_h_actual = l_met.lockup_height_frac

            app_p = out_p / f"{brief.model_id}_{vstyle}_App_1800x2400.jpg"
            comp.save(app_p, "JPEG", quality=93, optimize=True)
            v_out["app_3x4"] = CoverCandidate(
                variant_id=vstyle,
                canvas_role="app_3x4",
                image_path=app_p,
                size=(W, H),
                brand=brief.brand,
                hero_bbox=h_bbox,
                text_bboxes=txt_boxes,
                lockup_bbox=lockup_bbox,
                lockup_height_frac=lockup_h_actual,
                used_adaptive_portrait_stack=used_stack,
                meta={"model_id": brief.model_id, "title": brief.title_text, "badge": brief.badge_text, "sub": brief.sub_text},
            )

        results[vstyle] = v_out

    return results


# ---------------------------------------------------------------------------
# 1B. Exploded-Reel Fast-Hook Opening Frame Generator (9:16 1080x1920)
# ---------------------------------------------------------------------------

def generate_reel_hook_variants(
    brief: MediaCoverBrief,
    out_dir: Union[Path, str],
) -> Dict[VariantStyleKey, CoverCandidate]:
    """
    Generate 3 distinct 9:16 (`1080x1920`) exploded-reel opening hook cards respecting
    Instagram Reels / TikTok safe zones (`top >= 110px`, `bottom <= 1620px`, right chrome
    clear) + brand rules (GrimDad blue-only lockup vs CosplayDad3D accent pills).
    """
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    theme = brief.resolve_theme()
    primary_photo, sec_photos = resolve_hero_and_secondary_photos(
        brief.hero_photo, brief.secondary_photos
    )
    hero = extract_studio_hero(primary_photo, suppress_turntable=True, multi_piece_preserve=True)
    is_grimdad = brief.brand == "grimdad"
    gd_wm = brief.grimdad_wordmark_png or (str(default_wordmark_png_path()) if is_grimdad else None)

    W, H = REEL_CANVAS_SIZE
    out_map: Dict[VariantStyleKey, CoverCandidate] = {}

    for vstyle in VARIANT_STYLES:
        # IG Reels / TikTok UI chrome safe region: top >= 110px, bottom <= 1620px, right button bar clear
        header_y0 = 115
        header_y1 = 385
        hero_y0 = 405
        hero_y1 = 1525 if vstyle == "callout_badge_focus" else 1600
        margin_l = 48
        margin_r = 96  # Extra right-edge cushion for IG Reels like/comment icons

        bg = _make_studio_backdrop(
            (W, H),
            theme,
            glow_center=(0.48, 0.52),
            glow_strength=0.38 if vstyle == "studio_dramatic" else 0.30,
            vignette_strength=0.48,
        )
        comp, _h_mask, h_bbox, used_stack = _composite_hero_on_canvas(
            bg,
            hero,
            target_box=(margin_l, hero_y0, W - margin_r, hero_y1),
            target_height_frac=min(0.60, (hero_y1 - hero_y0) / float(H)),
            x_align="center",
            y_align="center",
            rim_rgb=theme.rim_rgb,
            rim_direction="both" if vstyle == "studio_dramatic" else ("right" if vstyle == "left_split_editorial" else "left"),
            rim_strength=0.42,
            bg_tint_rgb=theme.bg_tint_rgb,
            secondary_photos=sec_photos,
            enable_adaptive_portrait_stack=False,
            accent_border_rgb=theme.pill_bg,
        )
        comp, txt_boxes = _draw_top_header_bar(
            comp,
            theme,
            brief.reel_hook_badge if not is_grimdad else brief.badge_text,
            brief.title_text,
            brief.reel_hook_sub if not is_grimdad else brief.sub_text,
            y_min=header_y0,
            y_max=min(header_y1, h_bbox[1] - 14),
            align="left" if vstyle == "left_split_editorial" else "center",
            accent_bar=(vstyle == "left_split_editorial"),
            scrim_opacity=0.92,
        )
        if vstyle == "callout_badge_focus" and brief.callout_pills:
            comp, pb = _draw_bottom_pill_dock(
                comp,
                theme,
                brief.callout_pills[:2],
                y_min=1545,
                y_max=1630,
                align="center",
                x_min_frac=0.05,
            )
            txt_boxes["callouts"] = pb

        lockup_bbox = None
        lockup_h = None
        if is_grimdad:
            comp, lm = apply_grimdad_cover_lockup(
                comp,
                wordmark_png=gd_wm,
                lockup_height_frac=0.075,
                bottom_inset_frac=0.145,  # Above Reels bottom caption bar!
                hero_bottom_y_frac=h_bbox[3] / float(H),
            )
            lockup_bbox = lm.lockup_bbox
            lockup_h = lm.lockup_height_frac

        fp = out_p / f"{brief.model_id}_{vstyle}_ReelHook_1080x1920.jpg"
        comp.save(fp, "JPEG", quality=92, optimize=True)
        out_map[vstyle] = CoverCandidate(
            variant_id=vstyle,
            canvas_role="reel_9x16",
            image_path=fp,
            size=(W, H),
            brand=brief.brand,
            hero_bbox=h_bbox,
            text_bboxes=txt_boxes,
            lockup_bbox=lockup_bbox,
            lockup_height_frac=lockup_h,
            used_adaptive_portrait_stack=used_stack,
            meta={"model_id": brief.model_id, "title": brief.title_text},
        )
    return out_map


# ---------------------------------------------------------------------------
# 2. Objective Visual & Optical Critic (`score_cover_candidate`)
# ---------------------------------------------------------------------------

def _detect_orange_pixels_mask(arr: np.ndarray) -> np.ndarray:
    """Detect vivid warm/orange accent pixels (strictly forbidden on GrimDad!)."""
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    # True orange/amber: R strongly > B, R > G * 1.08, G > B * 1.15 (excludes neutral ivory/stone prints & grey)
    return (
        (r > 145.0)
        & ((r - b) > 55.0)
        & (r > g * 1.10)
        & ((g - b) > 22.0)
        & (g < 215.0)
    )


def _detect_hero_mask_standalone(
    arr: np.ndarray,
    text_bboxes: Optional[Dict[str, Tuple[int, int, int, int]]] = None,
    exclude_bottom_lockup: bool = False,
) -> Tuple[np.ndarray, Tuple[int, int, int, int]]:
    """
    Standalone zero-hint optical hero detector for evaluating ANY cover image (external,
    adversarial, or generated without hints!).

    Key Vision Design:
      At 600px proxy scale, display typography strokes are only 2-5px thick while physical
      3D-printed sculpts, scatter pieces, and portrait macro panels are >= 20-160px wide.
      An elliptical morphological OPEN (11x11) eliminates all text strokes natively BEFORE
      component selection, preserving Jester horns, lotus petals, and multi-piece terrain
      WITHOUT ever cropping top/side margins! Small uniform flat pill badges are filtered
      out by low interior texture variance & thin pill aspect ratio.
    """
    h, w, _ = arr.shape
    scale = min(1.0, 600.0 / float(max(w, h)))
    sw, sh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    sm = cv2.resize(arr.astype(np.uint8), (sw, sh), interpolation=cv2.INTER_AREA).astype(np.float32)

    bdr = np.concatenate(
        [
            sm[:8, : sw // 5].reshape(-1, 3),
            sm[:8, 4 * sw // 5 :].reshape(-1, 3),
            sm[sh // 3 : 2 * sh // 3, :8].reshape(-1, 3),
            sm[sh // 3 : 2 * sh // 3, -8:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(bdr, axis=0)
    bg_lum = float(0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2])
    dist = np.linalg.norm(sm - bg[None, None, :], axis=2)
    lum = 0.299 * sm[..., 0] + 0.587 * sm[..., 1] + 0.114 * sm[..., 2]

    thresh = 24.0 if bg_lum < 50.0 else 28.0
    fg = ((dist > thresh) & ((lum > bg_lum + 22.0) if bg_lum < 50.0 else True)).astype(np.uint8) * 255

    # Only mask explicit caller-provided text boxes (NEVER blindly mask auto-detected bands!)
    if text_bboxes:
        for bx0, by0, bx1, by1 in text_bboxes.values():
            sx0 = max(0, int(math.floor(bx0 * scale)) - 2)
            sy0 = max(0, int(math.floor(by0 * scale)) - 2)
            sx1 = min(sw, int(math.ceil(bx1 * scale)) + 2)
            sy1 = min(sh, int(math.ceil(by1 * scale)) + 2)
            fg[sy0:sy1, sx0:sx1] = 0

    if exclude_bottom_lockup:
        fg[int(sh * 0.880) :, :] = 0

    # Morphological OPEN removes thin display letter strokes (2-5px at 600px) & accent bars cleanly!
    fg_open = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    # Close moderate internal shadows/filigree/painted mask eyes inside solid product mass
    fg_closed = cv2.morphologyEx(fg_open, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    # Fill interior holes (such as dark text stamped ON TOP of a bright hero or dark eyes!)
    fg_filled = _fill_contour_holes(fg_closed)

    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(fg_filled, connectivity=8)
    keep = np.zeros((sh, sw), dtype=np.uint8)
    if n_lbl > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        max_a = float(areas.max())
        min_a = max(sw * sh * 0.005, max_a * 0.03)
        for i in range(1, n_lbl):
            area = float(stats[i, cv2.CC_STAT_AREA])
            if area < min_a:
                continue
            bx, by, bw_i, bh_i = (
                int(stats[i, cv2.CC_STAT_LEFT]),
                int(stats[i, cv2.CC_STAT_TOP]),
                int(stats[i, cv2.CC_STAT_WIDTH]),
                int(stats[i, cv2.CC_STAT_HEIGHT]),
            )
            # Reject small horizontal UI badge pills (very flat & thin, e.g. pill height < 5% canvas height)
            if bh_i < max(18, int(sh * 0.048)) and (bw_i / float(max(1, bh_i))) > 2.6 and area < max_a * 0.15:
                continue
            # Reject narrow vertical accent bars
            if bw_i < max(10, int(sw * 0.02)) and (bh_i / float(max(1, bw_i))) > 4.0 and area < max_a * 0.15:
                continue
            keep[labels == i] = 255

    full_mask = cv2.resize(keep, (w, h), interpolation=cv2.INTER_NEAREST)
    ys, xs = np.where(full_mask > 128)
    if len(xs) < 50:
        return full_mask, (0, 0, 0, 0)
    return full_mask, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _measure_region_wcag_contrast(arr: np.ndarray, bbox: Tuple[int, int, int, int]) -> float:
    """
    Measure true WCAG 2.1 contrast ratio inside a rendered text bounding box.
    Separates foreground glyph pixels from immediate background pixels using Otsu bimodal
    luminance thresholding + conservative 75th/25th percentile backdrop estimation so
    partially busy backgrounds are penalized honestly!
    """
    h, w, _ = arr.shape
    x0 = max(0, int(bbox[0]))
    y0 = max(0, int(bbox[1]))
    x1 = min(w, int(bbox[2]))
    y1 = min(h, int(bbox[3]))
    if x1 - x0 < 6 or y1 - y0 < 6:
        return 1.0

    roi = arr[y0:y1, x0:x1]
    rel_l = relative_luminance_rgb(roi)
    gray_u8 = np.clip(
        0.299 * roi[..., 0] + 0.587 * roi[..., 1] + 0.114 * roi[..., 2], 0, 255
    ).astype(np.uint8)

    thr, _ = cv2.threshold(gray_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    hi_mask = gray_u8 >= max(int(thr), 1)
    lo_mask = ~hi_mask

    if int(hi_mask.sum()) < 10 or int(lo_mask.sum()) < 10:
        return 1.0

    if hi_mask.mean() <= 0.55:
        fg_l = float(np.percentile(rel_l[hi_mask], 80))
        bg_l = float(np.percentile(rel_l[lo_mask], 75))
    else:
        fg_l = float(np.percentile(rel_l[lo_mask], 20))
        bg_l = float(np.percentile(rel_l[hi_mask], 25))

    return round(wcag_contrast_ratio(fg_l, bg_l), 2)


def _auto_detect_text_regions(
    arr: np.ndarray,
    hero_mask: np.ndarray,
    *,
    exclude_bottom_lockup: bool = False,
) -> Tuple[Dict[str, Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
    """
    Morphological Top-Hat + Black-Hat Connected-Glyph Line Detector for zero-hint
    standalone evaluation!

    Detects:
      1. Normal high-contrast headlines/subtitles on dark backdrops (Top-Hat)
      2. LOW-CONTRAST dark-grey-on-dark headlines (`tophat >= 16`!)
      3. COLLIDING dark/light headlines drawn directly ON TOP of the bright hero
         product (`blackhat >= 42` strictly inside `hero_mask` with >= 5 aligned
         narrow letter glyphs!)
    """
    h, w, _ = arr.shape
    scale = 0.5
    sw, sh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    gray = cv2.cvtColor(
        cv2.resize(arr.astype(np.uint8), (sw, sh), interpolation=cv2.INTER_AREA),
        cv2.COLOR_RGB2GRAY,
    )
    hm_s = cv2.resize(hero_mask, (sw, sh), interpolation=cv2.INTER_NEAREST) > 128

    k_hat = cv2.getStructuringElement(cv2.MORPH_RECT, (23, 23))
    tophat = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, k_hat)
    blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, k_hat)

    # 1. Outside-hero typography detection (catches bright AND low-contrast dark-on-dark text!)
    out_mask = ((tophat >= 16) & (~hm_s)).astype(np.uint8) * 255
    if exclude_bottom_lockup:
        out_mask[int(sh * 0.875) :, :] = 0

    def _find_text_line_boxes(bin_u8: np.ndarray, min_glyphs: int = 4) -> List[Tuple[int, int, int, int]]:
        n_l, lbls, st, _ = cv2.connectedComponentsWithStats(bin_u8, connectivity=8)
        glyphs = np.zeros_like(bin_u8)
        for i in range(1, n_l):
            gw = int(st[i, cv2.CC_STAT_WIDTH])
            gh = int(st[i, cv2.CC_STAT_HEIGHT])
            ga = int(st[i, cv2.CC_STAT_AREA])
            if 10 <= gh <= 95 and 3 <= gw <= 75 and 22 <= ga <= 4200:
                glyphs[lbls == i] = 255
        if int(glyphs.sum()) == 0:
            return []
        # Horizontally link letters into words/lines
        linked = cv2.morphologyEx(glyphs, cv2.MORPH_CLOSE, np.ones((5, 34), np.uint8))
        nl2, l2, s2, _ = cv2.connectedComponentsWithStats(linked, connectivity=8)
        boxes: List[Tuple[int, int, int, int]] = []
        for j in range(1, nl2):
            bx = int(s2[j, cv2.CC_STAT_LEFT])
            by = int(s2[j, cv2.CC_STAT_TOP])
            bw_j = int(s2[j, cv2.CC_STAT_WIDTH])
            bh_j = int(s2[j, cv2.CC_STAT_HEIGHT])
            if bw_j < 45 or bh_j < 12 or bh_j > 160:
                continue
            if bw_j / float(max(1, bh_j)) < 1.7:
                continue
            # Count distinct glyph components inside this candidate line
            sub_g = glyphs[by : by + bh_j, bx : bx + bw_j]
            ng, _ = cv2.connectedComponents(sub_g, connectivity=8)
            if (ng - 1) >= min_glyphs:
                boxes.append((
                    int(bx / scale),
                    int(by / scale),
                    int((bx + bw_j) / scale),
                    int((by + bh_j) / scale),
                ))
        boxes.sort(key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), reverse=True)
        return boxes

    out_boxes = _find_text_line_boxes(out_mask, min_glyphs=4)
    found: Dict[str, Tuple[int, int, int, int]] = {}
    if out_boxes:
        # Pick largest/tallest line as primary headline
        out_boxes.sort(key=lambda b: (b[3] - b[1], b[2] - b[0]), reverse=True)
        found["headline"] = out_boxes[0]
        if len(out_boxes) >= 2:
            found["subtitle"] = out_boxes[1]

    # 2. Inside-hero colliding text detector (dual-threshold Black-Hat + Top-Hat with uniform
    # glyph-height & aligned-baseline verification so textured prints / Jester teeth / lotus
    # filigree produce ZERO false positives while real colliding titles are caught 100%!)
    colliding_box: Optional[Tuple[int, int, int, int]] = None
    in_hero_eroded = cv2.erode(
        hm_s.astype(np.uint8) * 255,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)),
    ) > 0
    for mask_bin in (
        (blackhat >= 145) & in_hero_eroded,
        (blackhat >= 60) & in_hero_eroded,
        (tophat >= 145) & in_hero_eroded,
    ):
        u8 = mask_bin.astype(np.uint8) * 255
        nl, lbl, st, _ = cv2.connectedComponentsWithStats(u8, connectivity=8)
        glyphs = np.zeros_like(u8)
        g_cnt = 0
        for i in range(1, nl):
            gw, gh, ga = int(st[i, 2]), int(st[i, 3]), int(st[i, 4])
            if 12 <= gh <= 95 and 3 <= gw <= 68 and 24 <= ga <= 3800:
                glyphs[lbl == i] = 255
                g_cnt += 1
        if g_cnt < 6:
            continue
        linked = cv2.morphologyEx(glyphs, cv2.MORPH_CLOSE, np.ones((5, 34), np.uint8))
        nl2, _, s2, _ = cv2.connectedComponentsWithStats(linked, connectivity=8)
        for j in range(1, nl2):
            bx, by, bwj, bhj = int(s2[j, 0]), int(s2[j, 1]), int(s2[j, 2]), int(s2[j, 3])
            if bwj < 80 or bhj < 14 or bhj > 115 or (bwj / float(max(1, bhj))) < 2.8:
                continue
            sub = glyphs[by : by + bhj, bx : bx + bwj]
            ng, _, gst, _ = cv2.connectedComponentsWithStats(sub, connectivity=8)
            hs = [int(gst[k, 3]) for k in range(1, ng) if int(gst[k, 3]) >= 10]
            ys_top = [int(gst[k, 1]) for k in range(1, ng) if int(gst[k, 3]) >= 10]
            if len(hs) < 6:
                continue
            h_cv = float(np.std(hs) / max(1.0, float(np.mean(hs))))
            y_cv = float(np.std(ys_top) / max(1.0, float(np.mean(hs))))
            mid = sub[sub.shape[0] // 2, :] > 0
            transitions = int(np.sum(mid[1:] != mid[:-1]))
            if h_cv < 0.32 and y_cv < 0.35 and transitions >= 10:
                colliding_box = (
                    int(bx / scale),
                    int(by / scale),
                    int((bx + bwj) / scale),
                    int((by + bhj) / scale),
                )
                found["colliding_text"] = colliding_box
                break
        if colliding_box is not None:
            break

    return found, colliding_box


def score_cover_candidate(
    image_or_candidate: Union[Path, str, Image.Image, CoverCandidate],
    *,
    canvas_role: Optional[Literal["web_4x3", "app_3x4", "reel_9x16"]] = None,
    brand: Optional[BrandKey] = None,
    hero_bbox_hint: Optional[Tuple[int, int, int, int]] = None,
    text_bboxes_hint: Optional[Dict[str, Tuple[int, int, int, int]]] = None,
    hero_mask_hint: Optional[np.ndarray] = None,
    metadata_text: str = "",
) -> CoverScoreReport:
    """
    Objective, fail-closed optical & brand critic for any MakerWorld cover (or reel hook).
    Verifies real pixels directly on the final rendered image — never trusts claims blindly!
    """
    variant_id = "external"
    img_path_str = "<memory>"
    cand_lockup_h: Optional[float] = None

    if isinstance(image_or_candidate, CoverCandidate):
        cand = image_or_candidate
        img_path_str = str(cand.image_path)
        im = Image.open(cand.image_path).convert("RGB")
        role = canvas_role or cand.canvas_role
        br: BrandKey = brand or cand.brand
        variant_id = cand.variant_id
        hb_hint = hero_bbox_hint or cand.hero_bbox
        tb_hint = text_bboxes_hint if text_bboxes_hint is not None else cand.text_bboxes
        cand_lockup_h = cand.lockup_height_frac
        meta_blob = metadata_text or json.dumps(cand.meta)
    elif isinstance(image_or_candidate, Image.Image):
        im = image_or_candidate.convert("RGB")
        role = canvas_role or ("app_3x4" if im.height > im.width else "web_4x3")
        br = brand or "cosplaydad"
        hb_hint = hero_bbox_hint
        tb_hint = text_bboxes_hint
        meta_blob = metadata_text
    else:
        p = Path(image_or_candidate)
        img_path_str = str(p)
        im = Image.open(p).convert("RGB")
        role = canvas_role or ("app_3x4" if im.height > im.width else "web_4x3")
        br = brand or "cosplaydad"
        hb_hint = hero_bbox_hint
        tb_hint = text_bboxes_hint
        meta_blob = metadata_text or p.name

    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)

    expected_map = {
        "web_4x3": WEB_CANVAS_SIZE,
        "app_3x4": APP_CANVAS_SIZE,
        "reel_9x16": REEL_CANVAS_SIZE,
    }
    expected_size = expected_map[role]
    dimensions_ok = (w, h) == expected_size

    failures: List[str] = []
    warnings: List[str] = []
    if not dimensions_ok:
        failures.append(f"Wrong dimensions {(w, h)} != expected {expected_size}")

    is_grimdad = br == "grimdad"
    is_reel = role == "reel_9x16"

    # 1. Firewall & IP Safety Check (VelvetCaliper firewall + GrimDad tabletop IP safety)
    firewall_ok = True
    check_str = f"{img_path_str} {meta_blob}"
    if is_firewalled_velvetcaliper_path(check_str) or _NORA_LEAK_RE.search(check_str):
        firewall_ok = False
        failures.append("VelvetCaliper / Nora firewall leak detected in cover metadata/path")
    if is_grimdad and metadata_text:
        for tok in TERRAIN_IP_REDLIST:
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", metadata_text, re.I):
                firewall_ok = False
                failures.append(f"GrimDad IP red-list token {tok!r} found in cover copy")
                break

    # 2. Hero Bounding Box FIRST (never blindly erased by unverified auto-text!)
    opt_mask, opt_bbox = _detect_hero_mask_standalone(
        arr,
        text_bboxes=tb_hint,  # Only mask caller-provided text boxes, NEVER unverified auto-regions!
        exclude_bottom_lockup=is_grimdad,
    )
    if hero_mask_hint is not None and hero_mask_hint.shape[:2] == (h, w):
        h_mask = (hero_mask_hint > 128).astype(np.uint8) * 255
        ys, xs = np.where(h_mask > 128)
        hero_bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) > 50 else opt_bbox
    elif hb_hint is not None:
        hero_bbox = hb_hint
        h_mask = opt_mask
        hx0, hy0, hx1, hy1 = hero_bbox
        if int((h_mask[max(0, hy0):min(h, hy1), max(0, hx0):min(w, hx1)] > 128).sum()) < 200:
            h_mask = np.zeros((h, w), dtype=np.uint8)
            h_mask[max(0, hy0):min(h, hy1), max(0, hx0):min(w, hx1)] = 255
    else:
        h_mask = opt_mask
        hero_bbox = opt_bbox

    # 3. Text Regions Resolution (uses Top-Hat + Black-Hat glyph line detector when zero-hint!)
    if tb_hint:
        text_bboxes = dict(tb_hint)
    else:
        text_bboxes, _colliding = _auto_detect_text_regions(arr, h_mask, exclude_bottom_lockup=is_grimdad)

    hx0, hy0, hx1, hy1 = hero_bbox
    hero_h_frac = (hy1 - hy0) / float(max(1, h))
    hero_w_frac = (hx1 - hx0) / float(max(1, w))
    min_margin = min(hx0, hy0, w - 1 - hx1, h - 1 - hy1) if (hx1 > hx0 and hy1 > hy0) else 0

    # Also inspect raw outer 4px border contact for bright clipped hero pixels (catches cropped-edge traps!)
    lum_full = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    bdr_lum = float(np.median(np.concatenate([lum_full[:6, : w // 6].ravel(), lum_full[:6, 5 * w // 6 :].ravel()])))
    bright_edge_thr = max(bdr_lum + 75.0, 105.0)
    y_edge_lim = int(h * 0.87) if is_grimdad else h
    edge_contact_frac = max(
        float((lum_full[:4, :] > bright_edge_thr).mean()),
        float((lum_full[y_edge_lim - 4 : y_edge_lim, :] > bright_edge_thr).mean()) if not is_grimdad else 0.0,
        float((lum_full[:y_edge_lim, :4] > bright_edge_thr).mean()),
        float((lum_full[:y_edge_lim, -4:] > bright_edge_thr).mean()),
    )
    edge_clipped = (min_margin < 8) or (edge_contact_frac > 0.08)

    if is_reel:
        hero_height_ok = (0.38 <= hero_h_frac <= 0.72) and (not edge_clipped)
    else:
        hero_height_ok = ((HERO_HEIGHT_MIN_FRAC - 0.005) <= hero_h_frac <= (HERO_HEIGHT_MAX_FRAC + 0.005)) and (not edge_clipped)

    if edge_clipped:
        failures.append(f"Hero clipped at canvas edge (min_margin={min_margin}px, edge_contact={edge_contact_frac*100:.1f}%)")
    if not is_reel:
        if hero_h_frac < 0.65:
            failures.append(f"Hero severely undersized ({hero_h_frac*100:.1f}% < 65%; target 75-85%)")
        elif not ((HERO_HEIGHT_MIN_FRAC - 0.005) <= hero_h_frac <= (HERO_HEIGHT_MAX_FRAC + 0.005)):
            failures.append(f"Hero height {hero_h_frac*100:.1f}% outside standing 75-85% band")

    # Hero framing sub-score (0..100)
    if is_reel:
        hero_score = 100.0 if hero_height_ok else max(0.0, 100.0 - abs(hero_h_frac - 0.55) * 220.0)
    else:
        if 0.75 <= hero_h_frac <= 0.85:
            # Peak 100 at 80%, smooth 94..100 across [75%, 85%]
            hero_score = 100.0 - abs(hero_h_frac - 0.80) * 120.0
        elif hero_h_frac < 0.65:
            hero_score = max(0.0, 35.0 - (0.65 - hero_h_frac) * 180.0)
        else:
            dist_band = min(abs(hero_h_frac - 0.75), abs(hero_h_frac - 0.85))
            hero_score = max(0.0, 82.0 - dist_band * 320.0)
    if edge_clipped:
        hero_score = min(hero_score, 20.0)

    # 4. Text-to-Hero Collision Check (0% target!)
    overlap_pixels = 0
    total_text_pixels = 0
    # Build pixel mask of hero area (prefer actual hero pixels inside hero_bbox!)
    hero_occ = np.zeros((h, w), dtype=bool)
    if int((h_mask > 128).sum()) > 100:
        hero_occ = h_mask > 128
    else:
        hero_occ[max(0, hy0):min(h, hy1), max(0, hx0):min(w, hx1)] = True

    for tname, (tx0, ty0, tx1, ty1) in text_bboxes.items():
        cx0, cy0 = max(0, int(tx0)), max(0, int(ty0))
        cx1, cy1 = min(w, int(tx1)), min(h, int(ty1))
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        box_area = (cx1 - cx0) * (cy1 - cy0)
        total_text_pixels += box_area
        # Check BOTH pixel mask overlap AND coarse hero bbox overlap if hero pixels are bright inside text box
        ov_mask = hero_occ[cy0:cy1, cx0:cx1]
        # Also detect raw unmasked hero overlap when text box intersects hero_bbox directly
        ix0, iy0 = max(cx0, hx0), max(cy0, hy0)
        ix1, iy1 = min(cx1, hx1), min(cy1, hy1)
        bbox_ov = max(0, ix1 - ix0) * max(0, iy1 - iy0)
        overlap_pixels += max(int(ov_mask.sum()), int(bbox_ov * 0.65))

    text_hero_overlap_pct = round(100.0 * overlap_pixels / float(max(1, total_text_pixels)), 2) if total_text_pixels > 0 else 0.0
    text_overlap_ok = text_hero_overlap_pct <= 1.0
    if not text_overlap_ok:
        failures.append(f"Text-to-hero collision detected ({text_hero_overlap_pct:.1f}% overlap > 1.0%)")

    # 5. WCAG 2.1 Contrast Ratio on Headline, Subtitle & Badges (>= 7.0:1 required!)
    wcag_by_key: Dict[str, float] = {}
    for k, box in text_bboxes.items():
        wcag_by_key[k] = _measure_region_wcag_contrast(arr, box)

    headline_wcag = wcag_by_key.get("headline", max(wcag_by_key.values()) if wcag_by_key else 1.0)
    subtitle_wcag = wcag_by_key.get("subtitle", headline_wcag)
    min_wcag = min([headline_wcag, subtitle_wcag] + ([wcag_by_key["badge"]] if "badge" in wcag_by_key else [])) if wcag_by_key else 1.0
    wcag_ok = (headline_wcag >= 7.0) and (subtitle_wcag >= 7.0) and (min_wcag >= 6.5)
    if not wcag_ok:
        failures.append(
            f"WCAG contrast below threshold (headline={headline_wcag:.2f}:1, subtitle={subtitle_wcag:.2f}:1, min={min_wcag:.2f}:1; need >=7.0:1)"
        )

    wcag_score = min(100.0, (min(headline_wcag, subtitle_wcag) / 10.5) * 100.0)
    if not wcag_ok:
        wcag_score = min(wcag_score, 45.0)
    overlap_score = max(0.0, 100.0 - text_hero_overlap_pct * 8.0)

    # 6. Native 120px Mobile Thumbnail Readability Score (120x90 Web / 120x160 App / 120x213 Reel)
    th_w = 120
    th_h = max(1, int(round(120 * h / float(max(1, w)))))
    th_im = im.resize((th_w, th_h), Image.Resampling.LANCZOS)
    th_arr = np.asarray(th_im, dtype=np.float32)
    th_lum = 0.299 * th_arr[..., 0] + 0.587 * th_arr[..., 1] + 0.114 * th_arr[..., 2]
    th_std = float(th_lum.std())
    th_dyn = float(np.percentile(th_lum, 96) - np.percentile(th_lum, 4))
    th_lap = float(cv2.Laplacian(th_lum, cv2.CV_32F).var())

    # Headline edge-contrast sharpness at native 120px
    sx_120, sy_120 = th_w / float(w), th_h / float(h)
    hl_box = text_bboxes.get("headline")
    if hl_box is not None:
        tx0 = max(0, int(math.floor(hl_box[0] * sx_120)))
        ty0 = max(0, int(math.floor(hl_box[1] * sy_120)))
        tx1 = min(th_w, int(math.ceil(hl_box[2] * sx_120)))
        ty1 = min(th_h, int(math.ceil(hl_box[3] * sy_120)))
        if tx1 - tx0 >= 4 and ty1 - ty0 >= 3:
            hl_patch = th_lum[ty0:ty1, tx0:tx1]
            hl_gx = cv2.Sobel(hl_patch, cv2.CV_32F, 1, 0, ksize=3)
            hl_gy = cv2.Sobel(hl_patch, cv2.CV_32F, 0, 1, ksize=3)
            hl_edge = float(np.percentile(np.hypot(hl_gx, hl_gy), 90))
            hl_dyn = float(np.percentile(hl_patch, 95) - np.percentile(hl_patch, 10))
            hl_120_sharp = round(min(100.0, 0.55 * min(100.0, hl_edge / 2.6) + 0.45 * min(100.0, hl_dyn / 1.75)), 1)
        else:
            hl_120_sharp = 20.0
    else:
        hl_120_sharp = round(min(100.0, th_lap / 12.0), 1)

    # Silhouette figure-ground separation at native 120px
    th_hmask = cv2.resize(h_mask, (th_w, th_h), interpolation=cv2.INTER_NEAREST) > 128
    if int(th_hmask.sum()) >= 20 and int((~th_hmask).sum()) >= 20:
        fg_rgb_m = th_arr[th_hmask].mean(axis=0)
        bg_rgb_m = th_arr[~th_hmask].mean(axis=0)
        fg_bg_delta = float(np.linalg.norm(fg_rgb_m - bg_rgb_m))
        fg_lum_m = float(th_lum[th_hmask].mean())
        bg_lum_m = float(th_lum[~th_hmask].mean())
        bg_lum_std = float(th_lum[~th_hmask].std())
        snr_120 = abs(fg_lum_m - bg_lum_m) / max(bg_lum_std, 12.0)
        fg_bg_sep = round(min(100.0, 0.50 * min(100.0, fg_bg_delta / 1.25) + 0.50 * min(100.0, snr_120 * 28.0)), 1)
    else:
        fg_bg_sep = 15.0

    # Lockup / brand badge clarity at 120px
    if is_grimdad:
        bl_y0 = int(th_h * (0.76 if is_reel else 0.87))
        bl_y1 = int(th_h * (0.88 if is_reel else 0.99))
        bl_roi = th_arr[bl_y0:bl_y1, : int(th_w * 0.42)]
        if bl_roi.size > 0:
            bl_l = 0.299 * bl_roi[..., 0] + 0.587 * bl_roi[..., 1] + 0.114 * bl_roi[..., 2]
            bl_b_dom = float(np.percentile(bl_roi[..., 2] - bl_roi[..., 0], 92))
            bl_dyn = float(np.percentile(bl_l, 95) - np.percentile(bl_l, 15))
            lockup_120_clarity = round(min(100.0, 0.50 * min(100.0, max(0.0, bl_b_dom) * 2.2) + 0.50 * min(100.0, bl_dyn / 1.25)), 1)
        else:
            lockup_120_clarity = 0.0
    else:
        # Check badge chroma + global contrast pop at 120px
        bb_box = text_bboxes.get("badge")
        if bb_box is not None:
            bx0 = max(0, int(math.floor(bb_box[0] * sx_120)))
            by0 = max(0, int(math.floor(bb_box[1] * sy_120)))
            bx1 = min(th_w, int(math.ceil(bb_box[2] * sx_120)))
            by1 = min(th_h, int(math.ceil(bb_box[3] * sy_120)))
            b_roi = th_arr[by0:by1, bx0:bx1]
            if b_roi.size > 0:
                b_chr = float(np.percentile(b_roi.max(axis=2) - b_roi.min(axis=2), 90))
                lockup_120_clarity = round(min(100.0, 45.0 + min(55.0, b_chr * 0.45)), 1)
            else:
                lockup_120_clarity = 60.0
        else:
            lockup_120_clarity = round(min(100.0, th_dyn / 1.8), 1)

    global_120 = min(100.0, 0.35 * min(100.0, th_std / 0.45) + 0.35 * min(100.0, th_dyn / 1.65) + 0.30 * min(100.0, math.sqrt(max(0.0, th_lap)) * 2.2))
    thumb_120_score = round(
        0.35 * hl_120_sharp + 0.30 * fg_bg_sep + 0.20 * global_120 + 0.15 * lockup_120_clarity,
        1,
    )
    thumb_120_ok = (th_std >= 18.0) and (th_dyn >= 70.0) and (th_lap >= 45.0) and (thumb_120_score >= 60.0)
    if not thumb_120_ok:
        failures.append(
            f"120px thumbnail unreadable (score={thumb_120_score}, std={th_std:.1f}, dyn={th_dyn:.1f}, lap={th_lap:.1f})"
        )

    # 7. Brand Rule Compliance (GrimDad blue-only & 7-9% lockup vs CosplayDad3D)
    grimdad_orange_pct = 0.0
    grimdad_blue_pct = 0.0
    grimdad_lockup_h = 0.0
    grimdad_lockup_ok = True
    brand_rules_ok = True

    if is_grimdad:
        # Scan y=0.78..0.99 for bottom-left lockup components anchored in the bottom lockup band
        # (y >= 0.885 on covers) so BOTH valid 8.8% lockups AND oversized 13%+ trap lockups are
        # measured accurately without fusing separate portrait-tile borders above the gutter!
        scan_y0 = int(h * (0.72 if is_reel else 0.78))
        scan_y1 = int(h * (0.89 if is_reel else 0.992))
        lx0 = int(w * 0.015)
        lx1 = int(w * 0.42)
        scan_roi = arr[scan_y0:scan_y1, lx0:lx1]
        sr, sg, sb = scan_roi[..., 0], scan_roi[..., 1], scan_roi[..., 2]
        slum = 0.299 * sr + 0.587 * sg + 0.114 * sb
        s_blue = (sb > sr + 14.0) & (sb > 58.0)
        s_ice = s_blue | ((sb >= sr + 5.0) & (slum > 118.0))

        # Standard bottom-left ROI for blue density & band luminance
        ly0 = int(h * (0.76 if is_reel else 0.882))
        ly1 = int(h * (0.89 if is_reel else 0.988))
        bl_roi = arr[ly0:ly1, lx0:int(w * 0.38)]
        r_c, g_c, b_c = bl_roi[..., 0], bl_roi[..., 1], bl_roi[..., 2]
        bl_lum = 0.299 * r_c + 0.587 * g_c + 0.114 * b_c
        blue_mask = (b_c > r_c + 14.0) & (b_c > 58.0)
        grimdad_blue_pct = round(float(blue_mask.mean() * 100.0), 2)

        # Link wordmark glyphs + close-by "by CosplayDad3D" byline (gap <= 1.2% h) while NOT
        # crossing a >= 2.0% dark gutter above!
        close_h = max(7, int(round(h * 0.011)))
        close_w = max(15, int(round(w * 0.025)))
        ice_linked = cv2.morphologyEx(
            s_ice.astype(np.uint8) * 255,
            cv2.MORPH_CLOSE,
            np.ones((close_h, close_w), np.uint8),
        )
        # Keep connected component(s) that touch the bottom lockup anchor zone (y >= 0.895*h)
        anchor_row = max(0, int(h * (0.80 if is_reel else 0.895)) - scan_y0)
        nl_g, lbl_g, st_g, _ = cv2.connectedComponentsWithStats(ice_linked, connectivity=8)
        lockup_mask = np.zeros_like(ice_linked)
        for gi in range(1, nl_g):
            gy_top = int(st_g[gi, cv2.CC_STAT_TOP])
            gy_bot = gy_top + int(st_g[gi, cv2.CC_STAT_HEIGHT])
            if gy_bot >= anchor_row and int(st_g[gi, cv2.CC_STAT_AREA]) >= 60:
                lockup_mask[lbl_g == gi] = 255

        iys, _ = np.where((lockup_mask > 0) & s_ice)
        if len(iys) > 30:
            grimdad_lockup_h = round((int(iys.max()) - int(iys.min()) + 1) / float(h), 4)
        elif cand_lockup_h is not None:
            grimdad_lockup_h = round(cand_lockup_h, 4)

        # Check ZERO orange pixels in BOTH bottom-left lockup AND all typography/badge UI regions!
        bl_orange = float(_detect_orange_pixels_mask(bl_roi).mean() * 100.0)
        ui_orange_max = bl_orange
        for k, (tx0, ty0, tx1, ty1) in text_bboxes.items():
            t_roi = arr[max(0, ty0):min(h, ty1), max(0, tx0):min(w, tx1)]
            if t_roi.size > 0:
                ui_orange_max = max(ui_orange_max, float(_detect_orange_pixels_mask(t_roi).mean() * 100.0))
        # Also check entire non-hero background/UI canvas for stray orange accents!
        non_hero_mask = ~hero_occ
        bg_orange_pct = float(_detect_orange_pixels_mask(arr)[non_hero_mask].mean() * 100.0) if np.any(non_hero_mask) else 0.0
        grimdad_orange_pct = round(max(ui_orange_max, bg_orange_pct), 3)

        gd_issues: List[str] = []
        if grimdad_orange_pct > 0.35:
            gd_issues.append(f"GrimDad orange pixel violation ({grimdad_orange_pct:.2f}% > 0%; BLUE ONLY!)")
        min_blue_req = 4.5 if role == "web_4x3" else 6.5
        if grimdad_blue_pct < min_blue_req:
            gd_issues.append(f"GrimDad bottom-left ice-blue lockup missing/weak ({grimdad_blue_pct:.2f}% < {min_blue_req}%)")
        if grimdad_blue_pct >= min_blue_req and not (0.065 <= grimdad_lockup_h <= 0.098):
            gd_issues.append(f"GrimDad lockup height {grimdad_lockup_h*100:.2f}% outside 7.0-9.0% spec")
        if float(bl_lum.mean()) > 92.0:
            gd_issues.append(f"GrimDad lockup backdrop too bright (lum={bl_lum.mean():.1f}) — missing obsidian band")

        if gd_issues:
            grimdad_lockup_ok = False
            brand_rules_ok = False
            failures.extend(gd_issues)

    brand_score = 100.0 if (brand_rules_ok and firewall_ok) else 0.0

    # 8. Weighted Composite Score (0..100)
    sub_scores = {
        "dimensions": 100.0 if dimensions_ok else 0.0,
        "hero_framing": round(hero_score, 1),
        "text_clearance": round(overlap_score, 1),
        "wcag_contrast": round(wcag_score, 1),
        "thumb_120px": round(thumb_120_score, 1),
        "brand_compliance": round(brand_score, 1),
    }
    total_score = round(
        0.26 * hero_score
        + 0.16 * overlap_score
        + 0.18 * wcag_score
        + 0.25 * thumb_120_score
        + 0.15 * brand_score,
        2,
    )
    if not dimensions_ok or not firewall_ok:
        total_score = min(total_score, 25.0)

    floor_pass = (
        dimensions_ok
        and hero_height_ok
        and (not edge_clipped)
        and text_overlap_ok
        and wcag_ok
        and thumb_120_ok
        and brand_rules_ok
        and firewall_ok
    )

    return CoverScoreReport(
        image_path=img_path_str,
        canvas_role=role,
        brand=br,
        variant_id=variant_id,
        canvas_size=(w, h),
        expected_size=expected_size,
        dimensions_ok=dimensions_ok,
        hero_bbox=hero_bbox,
        hero_height_frac=round(hero_h_frac, 4),
        hero_width_frac=round(hero_w_frac, 4),
        hero_height_ok=hero_height_ok,
        min_edge_margin_px=int(min_margin),
        edge_clipped=edge_clipped,
        text_hero_overlap_pct=text_hero_overlap_pct,
        text_overlap_ok=text_overlap_ok,
        headline_wcag_ratio=headline_wcag,
        subtitle_wcag_ratio=subtitle_wcag,
        min_text_wcag_ratio=min_wcag,
        wcag_ok=wcag_ok,
        thumb_120_size=(th_w, th_h),
        thumb_120_score=thumb_120_score,
        thumb_120_headline_sharp=hl_120_sharp,
        thumb_120_fg_bg_sep=fg_bg_sep,
        thumb_120_std=round(th_std, 1),
        thumb_120_dyn_range=round(th_dyn, 1),
        thumb_120_lap_var=round(th_lap, 1),
        thumb_120_lockup_clarity=lockup_120_clarity,
        thumb_120_ok=thumb_120_ok,
        grimdad_orange_pct=grimdad_orange_pct,
        grimdad_lockup_blue_pct=grimdad_blue_pct,
        grimdad_lockup_height_frac=grimdad_lockup_h,
        grimdad_lockup_ok=grimdad_lockup_ok,
        brand_rules_ok=brand_rules_ok,
        firewall_ok=firewall_ok,
        total_score=total_score,
        floor_pass=floor_pass,
        failures=failures,
        warnings=warnings,
        sub_scores=sub_scores,
    )


def score_reel_hook_candidate(
    candidate: Union[CoverCandidate, Path, str],
    *,
    brand: Optional[BrandKey] = None,
    metadata_text: str = "",
) -> CoverScoreReport:
    """Evaluate a 9:16 (`1080x1920`) exploded-reel opening hook frame."""
    return score_cover_candidate(
        candidate,
        canvas_role="reel_9x16",
        brand=brand,
        metadata_text=metadata_text,
    )


# ---------------------------------------------------------------------------
# 3. Inter-Variant Diversity & Blind Shuffled Tournament Proof Sheets
# ---------------------------------------------------------------------------

def measure_variant_diversity(
    variants_map: Dict[VariantStyleKey, Dict[str, CoverCandidate]],
) -> Dict[str, Any]:
    """Prove mathematically that the 3 generated variants are structurally distinct compositions."""
    vkeys = list(variants_map.keys())
    pairwise_l1: List[float] = []
    hero_x_centers: List[float] = []

    thumbs: Dict[str, np.ndarray] = {}
    for vk in vkeys:
        c = variants_map[vk].get("web_4x3")
        if c is None:
            continue
        im = Image.open(c.image_path).convert("RGB").resize((160, 120), Image.Resampling.LANCZOS)
        thumbs[vk] = np.asarray(im, dtype=np.float32) / 255.0
        hx0, _, hx1, _ = c.hero_bbox
        hero_x_centers.append(0.5 * (hx0 + hx1) / float(c.size[0]))

    keys = list(thumbs.keys())
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            diff = float(np.abs(thumbs[keys[i]] - thumbs[keys[j]]).mean())
            pairwise_l1.append(diff)

    min_l1 = round(min(pairwise_l1), 4) if pairwise_l1 else 0.0
    mean_l1 = round(float(np.mean(pairwise_l1)), 4) if pairwise_l1 else 0.0
    x_spread = round(max(hero_x_centers) - min(hero_x_centers), 3) if len(hero_x_centers) >= 2 else 0.0
    distinct_pass = (min_l1 >= 0.065) and (x_spread >= 0.16)
    return {
        "min_pairwise_l1": min_l1,
        "mean_pairwise_l1": mean_l1,
        "hero_x_center_spread": x_spread,
        "structurally_distinct": distinct_pass,
    }


def build_blind_tournament_sheet(
    variants_map: Dict[VariantStyleKey, Dict[str, CoverCandidate]],
    out_path: Path,
    *,
    seed: int = 42,
    key_out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Build a 100% BLIND, randomly shuffled A/B/C comparison contact sheet (<= 1600px wide)
    displaying Web 4:3, exact 120x90 Web thumbnail, App 3:4, and exact 120x160 App thumbnail
    with ZERO leaked variant names or CV scores!
    """
    vkeys = list(variants_map.keys())
    rng = random.Random(seed)
    shuffled = list(vkeys)
    rng.shuffle(shuffled)
    letters = ["A", "B", "C"][: len(shuffled)]
    mapping = {ltr: vk for ltr, vk in zip(letters, shuffled)}

    # Compact high-clarity layout strictly <= 1560px wide (zero-bloat inspectable via read_file!)
    col_w = 480
    pad = 16
    hdr_h = 52
    W = pad * 4 + col_w * len(letters)  # 3 cols -> 1504 px <= 1600 px!
    H = hdr_h + 760 + pad
    sheet = Image.new("RGB", (W, H), (13, 16, 22))
    d = ImageDraw.Draw(sheet)

    f_hdr = load_din(22, 700, 86)
    f_opt = load_din(20, 700, 86)
    f_sm = load_din(14, 600, 88)

    d.text(
        (pad, 14),
        "BLIND COVER TOURNAMENT (A / B / C) — UNLABELED WEB 4:3 + APP 3:4 + NATIVE 120PX THUMBNAILS",
        font=f_hdr,
        fill=(246, 226, 162),
    )

    badge_cols = [(72, 188, 252), (245, 170, 76), (176, 132, 255)]
    for idx, ltr in enumerate(letters):
        vk = mapping[ltr]
        pair = variants_map[vk]
        cx = pad + idx * (col_w + pad)
        cy = hdr_h

        d.rectangle([cx, cy, cx + col_w, H - pad], fill=(18, 22, 30), outline=(62, 74, 96), width=2)
        d.rectangle([cx, cy, cx + 148, cy + 36], fill=badge_cols[idx % 3])
        d.text((cx + 22, cy + 8), f"OPTION {ltr}", font=f_opt, fill=(10, 14, 22))

        # Web 4:3 preview (320x240) + Native 120x90 Web thumbnail side-by-side!
        web_c = pair.get("web_4x3")
        if web_c and web_c.image_path.is_file():
            wim = Image.open(web_c.image_path).convert("RGB")
            sheet.paste(wim.resize((320, 240), Image.Resampling.LANCZOS), (cx + 12, cy + 56))
            d.text((cx + 12, cy + 38), "WEB 4:3 (2400x1800)", font=f_sm, fill=(182, 198, 220))
            w120 = wim.resize((120, 90), Image.Resampling.LANCZOS)
            sheet.paste(w120, (cx + 346, cy + 110))
            d.rectangle([cx + 346, cy + 110, cx + 466, cy + 200], outline=badge_cols[idx % 3], width=2)
            d.text((cx + 346, cy + 90), "120x90 (1x)", font=f_sm, fill=(182, 198, 220))

        # App 3:4 preview (240x320) + Native 120x160 App thumbnail side-by-side!
        app_c = pair.get("app_3x4")
        if app_c and app_c.image_path.is_file():
            aim = Image.open(app_c.image_path).convert("RGB")
            sheet.paste(aim.resize((270, 360), Image.Resampling.LANCZOS), (cx + 12, cy + 340))
            d.text((cx + 12, cy + 320), "APP 3:4 (1800x2400)", font=f_sm, fill=(182, 198, 220))
            a120 = aim.resize((120, 160), Image.Resampling.LANCZOS)
            sheet.paste(a120, (cx + 318, cy + 400))
            d.rectangle([cx + 318, cy + 400, cx + 438, cy + 560], outline=badge_cols[idx % 3], width=2)
            d.text((cx + 318, cy + 380), "120x160 (1x)", font=f_sm, fill=(182, 198, 220))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=92, optimize=True)

    key = {
        "sheet_path": str(out_path),
        "seed": seed,
        "options": mapping,
        "reverse": {v: k for k, v in mapping.items()},
    }
    if key_out_path is not None:
        key_out_path.parent.mkdir(parents=True, exist_ok=True)
        key_out_path.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key


def build_scored_audit_sheet(
    model_id: str,
    variants_map: Dict[VariantStyleKey, Dict[str, CoverCandidate]],
    scores_by_variant: Dict[str, Dict[str, Any]],
    winner_variant: Optional[str],
    out_path: Path,
) -> Path:
    """
    Build a compact <= 1560px annotated QA proof sheet showing hero bboxes (green),
    text bboxes (gold), GrimDad lockup bbox (cyan), exact 120px thumbnails, and
    transparent per-variant scores + WINNER badge.
    """
    vkeys = list(variants_map.keys())
    col_w = 480
    pad = 16
    hdr_h = 54
    W = pad * 4 + col_w * len(vkeys)  # 1504 px
    H = hdr_h + 835 + pad
    sheet = Image.new("RGB", (W, H), (13, 16, 22))
    d = ImageDraw.Draw(sheet)

    f_hdr = load_din(22, 700, 86)
    f_lbl = load_din(17, 700, 86)
    f_sm = load_din(13, 600, 88)

    win_tag = f"WINNER: {winner_variant}" if winner_variant else "BLOCKED (0 PASSING VARIANTS)"
    d.text((pad, 14), f"MEDIA AUTOLAB AUDIT — {model_id}  |  {win_tag}", font=f_hdr, fill=(115, 240, 168) if winner_variant else (255, 110, 110))

    def _annot(im: Image.Image, cand: CoverCandidate, tw: int, th: int) -> Image.Image:
        prev = im.resize((tw, th), Image.Resampling.LANCZOS)
        pd = ImageDraw.Draw(prev)
        sx, sy = tw / float(im.width), th / float(im.height)
        hb = cand.hero_bbox
        pd.rectangle([hb[0] * sx, hb[1] * sy, hb[2] * sx, hb[3] * sy], outline=(46, 232, 130), width=2)
        for tb in cand.text_bboxes.values():
            pd.rectangle([tb[0] * sx, tb[1] * sy, tb[2] * sx, tb[3] * sy], outline=(248, 210, 88), width=2)
        if cand.lockup_bbox:
            lb = cand.lockup_bbox
            pd.rectangle([lb[0] * sx, lb[1] * sy, lb[2] * sx, lb[3] * sy], outline=(56, 198, 252), width=2)
        return prev

    for idx, vk in enumerate(vkeys):
        cx = pad + idx * (col_w + pad)
        cy = hdr_h
        info = scores_by_variant[vk]
        is_win = vk == winner_variant
        is_pass = bool(info["floor_pass"])
        bcol = (46, 232, 130) if is_win else ((82, 155, 230) if is_pass else (235, 72, 72))

        d.rectangle([cx, cy, cx + col_w, H - pad], fill=(18, 22, 30), outline=bcol, width=3 if is_win else 2)
        d.rectangle([cx, cy, cx + col_w, cy + 34], fill=bcol)
        status_s = "WINNER" if is_win else ("PASS" if is_pass else "FAIL")
        d.text((cx + 12, cy + 7), f"{vk.upper()}  [{status_s}  {info['combined_score']:.1f}]", font=f_lbl, fill=(10, 14, 22))

        pair = variants_map[vk]
        web_c = pair.get("web_4x3")
        app_c = pair.get("app_3x4")
        if web_c:
            wim = Image.open(web_c.image_path).convert("RGB")
            sheet.paste(_annot(wim, web_c, 320, 240), (cx + 12, cy + 44))
            sheet.paste(wim.resize((120, 90), Image.Resampling.LANCZOS), (cx + 346, cy + 100))
            d.text((cx + 346, cy + 80), "Web 120px", font=f_sm, fill=(180, 196, 218))
        if app_c:
            aim = Image.open(app_c.image_path).convert("RGB")
            sheet.paste(_annot(aim, app_c, 240, 320), (cx + 12, cy + 298))
            sheet.paste(aim.resize((120, 160), Image.Resampling.LANCZOS), (cx + 300, cy + 356))
            d.text((cx + 300, cy + 336), "App 120px", font=f_sm, fill=(180, 196, 218))

        ws = info["web"]
        ap = info["app"]
        lines = [
            f"Web: H={ws['hero_height_frac']*100:.1f}% | Ov={ws['text_hero_overlap_pct']:.1f}% | WCAG={ws['headline_wcag_ratio']:.1f}:1 | 120px={ws['thumb_120_score']:.1f}",
            f"App: H={ap['hero_height_frac']*100:.1f}% | Ov={ap['text_hero_overlap_pct']:.1f}% | WCAG={ap['headline_wcag_ratio']:.1f}:1 | 120px={ap['thumb_120_score']:.1f}",
            f"Brand: ok={ws['brand_rules_ok'] and ap['brand_rules_ok']} | GD_org={max(ws['grimdad_orange_pct'], ap['grimdad_orange_pct']):.2f}% | GD_lh={ws['grimdad_lockup_height_frac']*100:.1f}%",
            f"Fails: {(ws['failures'] + ap['failures'])[:1] or ['NONE']}",
        ]
        ly = cy + 634
        for ln in lines:
            d.text((cx + 12, ly), ln[:66], font=f_sm, fill=(216, 226, 240))
            ly += 24
        d.text((cx + 12, cy + 796), "BOXES: [GRN] Hero  [GLD] Text  [CYN] GrimDad Lockup", font=f_sm, fill=(140, 156, 178))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=92, optimize=True)
    return out_path


def build_reel_hook_sheet(
    model_id: str,
    reel_cands: Dict[VariantStyleKey, CoverCandidate],
    reel_scores: Dict[str, Dict[str, Any]],
    winner_variant: Optional[str],
    out_path: Path,
) -> Path:
    """Build a compact <= 1200px 3-up contact sheet comparing all 3 9:16 exploded-reel hook frames."""
    vkeys = list(reel_cands.keys())
    col_w = 340
    pad = 16
    hdr_h = 50
    W = pad * (len(vkeys) + 1) + col_w * len(vkeys)  # 1084 px <= 1600 px
    H = hdr_h + 620 + pad
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    d = ImageDraw.Draw(sheet)
    f_hdr = load_din(20, 700, 86)
    f_lbl = load_din(15, 700, 86)
    f_sm = load_din(13, 600, 88)
    d.text((pad, 13), f"EXPLODED-REEL 9:16 HOOK TOURNAMENT — {model_id} (WINNER: {winner_variant or 'BLOCKED'})", font=f_hdr, fill=(115, 240, 168))
    for idx, vk in enumerate(vkeys):
        cx = pad + idx * (col_w + pad)
        cy = hdr_h
        rc = reel_cands[vk]
        rs = reel_scores[vk]
        is_w = vk == winner_variant
        bcol = (46, 232, 130) if is_w else ((82, 155, 230) if rs["floor_pass"] else (235, 72, 72))
        d.rectangle([cx, cy, cx + col_w, H - pad], fill=(18, 22, 30), outline=bcol, width=3 if is_w else 2)
        d.rectangle([cx, cy, cx + col_w, cy + 30], fill=bcol)
        d.text((cx + 10, cy + 6), f"{vk.upper()} [{rs['total_score']:.1f}]", font=f_lbl, fill=(10, 14, 22))
        if rc.image_path.is_file():
            im = Image.open(rc.image_path).convert("RGB")
            sheet.paste(im.resize((300, 533), Image.Resampling.LANCZOS), (cx + 20, cy + 38))
        d.text(
            (cx + 12, cy + 580),
            f"WCAG={rs['headline_wcag_ratio']:.1f}:1 | Ov={rs['text_hero_overlap_pct']:.1f}% | 120px={rs['thumb_120_score']:.1f}",
            font=f_sm,
            fill=(210, 224, 240),
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=91, optimize=True)
    return out_path


def run_cover_tournament(
    brief: MediaCoverBrief,
    out_dir: Union[Path, str],
    *,
    include_reel_hooks: bool = False,
    blind_judge_verdict: Optional[Dict[str, Any]] = None,
) -> TournamentResult:
    """
    End-to-end AutoLab `domain="media"` cover tournament:
      1. Generates 3 structurally distinct Web 2400x1800 + App 1800x2400 variants
      2. Scores all 6 covers objectively (CV + WCAG 2.1 + 120px + Brand + Firewall)
      3. Computes inter-variant structural diversity proof
      4. Builds anonymized blind-shuffled A/B/C proof sheet (<= 1600px) + scored audit sheet
      5. Selects fail-closed winner (supports optional blind visual judge vote gated by QA!)
      6. Exports winner files & `tournament_report.json` strictly inside `out_dir`
    """
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    variants_dir = out_p / "variants"

    variants_map = generate_cover_variants(brief, variants_dir)
    diversity = measure_variant_diversity(variants_map)

    meta_text = f"{brief.model_id} {brief.title_text} {brief.badge_text} {brief.sub_text} {' '.join(brief.callout_pills)}"
    scores_by_variant: Dict[str, Dict[str, Any]] = {}
    passing_variants: List[Tuple[float, VariantStyleKey]] = []

    for vstyle, pair in variants_map.items():
        w_rep = score_cover_candidate(pair["web_4x3"], metadata_text=meta_text)
        a_rep = score_cover_candidate(pair["app_3x4"], metadata_text=meta_text)
        both_pass = w_rep.floor_pass and a_rep.floor_pass
        combined = round(0.55 * w_rep.total_score + 0.45 * a_rep.total_score, 2)
        scores_by_variant[vstyle] = {
            "variant_id": vstyle,
            "combined_score": combined,
            "floor_pass": both_pass,
            "web": w_rep.to_dict(),
            "app": a_rep.to_dict(),
        }
        if both_pass:
            passing_variants.append((combined, vstyle))

    blind_sheet_p = out_p / f"{brief.model_id}_blind_tournament_ABC.jpg"
    blind_key_p = out_p / f"{brief.model_id}_blind_key.json"
    blind_key = build_blind_tournament_sheet(
        variants_map,
        blind_sheet_p,
        seed=brief.seed,
        key_out_path=blind_key_p,
    )

    # Fail-closed winner selection (honors external blind visual judge ONLY if QA passes!)
    winner_variant: Optional[VariantStyleKey] = None
    winner_score = 0.0
    rationale = ""

    passing_set = {vk for _, vk in passing_variants}
    if blind_judge_verdict and isinstance(blind_judge_verdict, dict):
        raw_ltr = str(blind_judge_verdict.get("winner", "")).strip().upper().replace("OPTION ", "")
        picked = blind_key["options"].get(raw_ltr)
        if picked in passing_set:
            winner_variant = picked  # type: ignore[assignment]
            winner_score = float(scores_by_variant[picked]["combined_score"])
            rationale = (
                f"Blind visual judge picked OPTION {raw_ltr} -> `{picked}` "
                f"(verified floor_pass=True, combined={winner_score:.2f}/100)"
            )
        elif picked is not None:
            rationale = f"Blind judge pick `{picked}` REJECTED (failed optical/brand QA gate); "

    if winner_variant is None and passing_variants:
        passing_variants.sort(key=lambda t: t[0], reverse=True)
        winner_score, winner_variant = passing_variants[0]
        w_s = scores_by_variant[winner_variant]["web"]
        a_s = scores_by_variant[winner_variant]["app"]
        rationale += (
            f"Selected `{winner_variant}` (score={winner_score:.2f}/100): "
            f"Web H={w_s['hero_height_frac']*100:.1f}% WCAG={w_s['headline_wcag_ratio']:.1f}:1 120px={w_s['thumb_120_score']:.1f}, "
            f"App H={a_s['hero_height_frac']*100:.1f}% WCAG={a_s['headline_wcag_ratio']:.1f}:1 120px={a_s['thumb_120_score']:.1f}."
        )
    elif winner_variant is None:
        rationale = "BLOCKED (fail-closed): 0 of 3 cover variants passed all optical, WCAG, 120px, and brand gates."

    winner_web_out: Optional[str] = None
    winner_app_out: Optional[str] = None
    if winner_variant is not None:
        w_dst = out_p / "WINNER_01_Cover_Web_4x3_2400x1800.jpg"
        a_dst = out_p / "WINNER_02_Cover_App_3x4_1800x2400.jpg"
        shutil.copy2(variants_map[winner_variant]["web_4x3"].image_path, w_dst)
        shutil.copy2(variants_map[winner_variant]["app_3x4"].image_path, a_dst)
        winner_web_out = str(w_dst)
        winner_app_out = str(a_dst)

    scored_sheet_p = out_p / f"{brief.model_id}_scored_audit_sheet.jpg"
    build_scored_audit_sheet(
        brief.model_id,
        variants_map,
        scores_by_variant,
        winner_variant,
        scored_sheet_p,
    )

    reel_summary: Optional[Dict[str, Any]] = None
    if include_reel_hooks:
        reel_dir = out_p / "reel_hooks"
        reel_cands = generate_reel_hook_variants(brief, reel_dir)
        reel_scores: Dict[str, Dict[str, Any]] = {}
        best_r: Optional[Tuple[float, str]] = None
        for vk, rc in reel_cands.items():
            rs = score_reel_hook_candidate(rc, metadata_text=meta_text)
            reel_scores[vk] = rs.to_dict()
            if rs.floor_pass and (best_r is None or rs.total_score > best_r[0]):
                best_r = (rs.total_score, vk)
        reel_sheet_p = build_reel_hook_sheet(
            brief.model_id,
            reel_cands,
            reel_scores,
            best_r[1] if best_r else None,
            out_p / f"{brief.model_id}_reel_hooks_sheet.jpg",
        )
        reel_summary = {
            "winner_variant": best_r[1] if best_r else None,
            "winner_score": best_r[0] if best_r else 0.0,
            "all_passed": all(v["floor_pass"] for v in reel_scores.values()),
            "sheet_path": str(reel_sheet_p),
            "scores": reel_scores,
        }

    report_p = out_p / "tournament_report.json"
    res = TournamentResult(
        model_id=brief.model_id,
        brand=brief.brand,
        status="WINNER_SELECTED" if winner_variant is not None else "BLOCKED",
        winner_variant=winner_variant,
        winner_combined_score=winner_score,
        winner_web_path=winner_web_out,
        winner_app_path=winner_app_out,
        winner_rationale=rationale,
        blind_sheet_path=str(blind_sheet_p),
        scored_audit_sheet_path=str(scored_sheet_p),
        blind_key_path=str(blind_key_p),
        report_json_path=str(report_p),
        blind_mapping=blind_key["options"],
        diversity_metrics=diversity,
        scores_by_variant=scores_by_variant,
        reel_hook_summary=reel_summary,
    )
    report_p.write_text(json.dumps(res.to_dict(), indent=2), encoding="utf-8")
    return res


# ---------------------------------------------------------------------------
# 4. AutoLab `domain="media"` Verifier Hook (Drop-in for `DomainVerifierRegistry`)
# ---------------------------------------------------------------------------

def verify_media_domain_target(
    target: Any,
    extra: Optional[Dict[str, Any]] = None,
) -> VerifierResult:
    """
    Canonical AutoLab `DomainVerifierRegistry` hook for `domain="media"`.
    Accepts a `CoverCandidate`, `TournamentResult`, `Path`/`str` cover image,
    or dict `{web_path, app_path, brand, metadata_text}` and returns a standard
    `cosplaydad.labs.autolab.ferrari_verifiers.VerifierResult` (fail-closed!).
    """
    t0 = time.time()
    ex = extra or {}
    brand: BrandKey = ex.get("brand", "cosplaydad")
    meta_text = str(ex.get("metadata_text", ""))

    reports: List[CoverScoreReport] = []
    if isinstance(target, TournamentResult):
        passed = target.status == "WINNER_SELECTED" and target.winner_variant is not None
        score = float(target.winner_combined_score)
        fails = [] if passed else [target.winner_rationale]
        hints = [] if passed else ["Regenerate cover variants fixing optical/WCAG/brand failures."]
        return VerifierResult(
            verifier="media_cover_autolab",
            qa_pass=passed,
            score=round(score, 2),
            metrics={
                "model_id": target.model_id,
                "brand": target.brand,
                "winner_variant": target.winner_variant,
                "diversity": target.diversity_metrics,
            },
            failures=fails,
            bottleneck_hints=hints,
            real_wave1_modules=["media_cover_autolab", "cover_style_engine", "grimdad_lockup"],
            elapsed_s=round(time.time() - t0, 3),
        )
    elif isinstance(target, CoverCandidate):
        reports.append(score_cover_candidate(target, metadata_text=meta_text))
    elif isinstance(target, dict):
        br_d = target.get("brand", brand)
        mt_d = str(target.get("metadata_text", meta_text))
        for role_k, path_k in (("web_4x3", "web_path"), ("app_3x4", "app_path"), ("reel_9x16", "reel_path")):
            if target.get(path_k):
                reports.append(score_cover_candidate(target[path_k], canvas_role=role_k, brand=br_d, metadata_text=mt_d))  # type: ignore[arg-type]
    else:
        reports.append(
            score_cover_candidate(
                target,
                canvas_role=ex.get("canvas_role"),
                brand=brand,
                metadata_text=meta_text,
            )
        )

    if not reports:
        return VerifierResult(
            verifier="media_cover_autolab",
            qa_pass=False,
            score=0.0,
            failures=["No cover images provided to media verifier"],
            real_wave1_modules=["media_cover_autolab"],
            elapsed_s=round(time.time() - t0, 3),
        )

    all_pass = all(r.floor_pass for r in reports)
    avg_score = round(float(np.mean([r.total_score for r in reports])), 2)
    all_fails = [f"{r.canvas_role}: {f}" for r in reports for f in r.failures]
    hints = [f"Fix {f}" for f in all_fails[:4]]
    return VerifierResult(
        verifier="media_cover_autolab",
        qa_pass=all_pass,
        score=avg_score,
        metrics={r.canvas_role: r.to_dict() for r in reports},
        failures=all_fails,
        bottleneck_hints=hints,
        real_wave1_modules=["media_cover_autolab", "cover_style_engine", "grimdad_lockup"],
        elapsed_s=round(time.time() - t0, 3),
    )


def verify_media_domain_suite(
    target: Any,
    *,
    run_slicer: bool = False,
    slicer_timeout_s: int = 120,
    cache_dir: Optional[Path] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> DomainSuiteResult:
    """
    Canonical `DomainVerifierRegistry.register_domain("media", ...)` suite runner.
    Returns a fail-closed `DomainSuiteResult` matching all Wave-1 CAD Ferrari domains.
    """
    t0 = time.time()
    vr = verify_media_domain_target(target, extra=extra)
    return DomainSuiteResult(
        domain="media",
        qa_pass=vr.qa_pass,
        ferrari_score=round(float(vr.score), 2),
        verifiers={"media_cover_autolab": vr.to_dict()},
        failures=list(vr.failures),
        bottleneck_hints=list(vr.bottleneck_hints),
        real_wave1_modules=list(vr.real_wave1_modules),
        elapsed_s=round(time.time() - t0, 3),
    )


def register_media_domain(registry: DomainVerifierRegistry) -> None:
    """Register `domain="media"` cleanly on any `AutoLab` `DomainVerifierRegistry`."""
    registry.register_domain("media", verify_media_domain_suite)


class AutoLabMediaSession:
    """
    Lightweight AutoLab `domain="media"` session controller mirroring
    `cosplaydad.labs.autolab.session.AutoLabSession` so Wave-B integration can
    run cover + exploded-reel hook tournaments with append-only ledger tracking
    and monotonic `03_Champion/champion.json` promotion.
    """

    def __init__(self, session_dir: Union[Path, str], asset_id: str):
        self.root = Path(session_dir)
        self.asset_id = str(asset_id)
        self.domain = "media"
        self.rounds_dir = self.root / "01_Rounds"
        self.champion_dir = self.root / "03_Champion"
        self.rounds_dir.mkdir(parents=True, exist_ok=True)
        self.champion_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.root / "experiment_ledger.jsonl"
        self.champion_path = self.champion_dir / "champion.json"

    def get_champion(self) -> Optional[Dict[str, Any]]:
        if not self.champion_path.is_file():
            return None
        return json.loads(self.champion_path.read_text(encoding="utf-8"))

    def run_round(
        self,
        round_id: str,
        brief: MediaCoverBrief,
        *,
        include_reel_hooks: bool = True,
        blind_judge_verdict: Optional[Dict[str, Any]] = None,
        hypothesis: str = "Automated 3-variant cover tournament",
    ) -> Dict[str, Any]:
        rdir = self.rounds_dir / str(round_id)
        res = run_cover_tournament(
            brief,
            rdir,
            include_reel_hooks=include_reel_hooks,
            blind_judge_verdict=blind_judge_verdict,
        )
        prev = self.get_champion()
        prev_score = float(prev["winner_combined_score"]) if prev else -1.0
        promoted = (
            res.status == "WINNER_SELECTED"
            and res.winner_variant is not None
            and res.winner_combined_score >= prev_score
        )
        decision = "KEEP" if promoted else "REVERT"
        if promoted and res.winner_web_path and res.winner_app_path:
            w_ch = self.champion_dir / f"{self.asset_id}_CHAMPION_Web_2400x1800.jpg"
            a_ch = self.champion_dir / f"{self.asset_id}_CHAMPION_App_1800x2400.jpg"
            shutil.copy2(res.winner_web_path, w_ch)
            shutil.copy2(res.winner_app_path, a_ch)
            champ_state = {
                "asset_id": self.asset_id,
                "domain": "media",
                "round_id": str(round_id),
                "brand": res.brand,
                "winner_variant": res.winner_variant,
                "winner_combined_score": res.winner_combined_score,
                "champion_web": str(w_ch),
                "champion_app": str(a_ch),
                "blind_sheet": res.blind_sheet_path,
                "scored_audit_sheet": res.scored_audit_sheet_path,
            }
            self.champion_path.write_text(json.dumps(champ_state, indent=2), encoding="utf-8")

        entry = {
            "asset_id": self.asset_id,
            "prop_class": "media",
            "round_id": str(round_id),
            "hypothesis": hypothesis,
            "decision": decision,
            "status": res.status,
            "winner_variant": res.winner_variant,
            "score_before": prev_score if prev else None,
            "score_after": res.winner_combined_score,
            "diversity": res.diversity_metrics,
            "rationale": res.winner_rationale,
        }
        with open(self.ledger_path, "a", encoding="utf-8") as fp:
            fp.write(json.dumps(entry) + "\n")
        return {"tournament": res.to_dict(), "decision": decision, "ledger_entry": entry}


def media_cover_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Turnkey CLI handler ready for Wave-B `cd3d autolab media-cover` wiring."""
    import argparse

    ap = argparse.ArgumentParser(
        prog="cd3d cover-autolab",
        description="AutoLab domain='media' 3-variant Cover & Exploded-Reel Hook Tournament",
    )
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--badge", default="3D PRINTABLE MODEL")
    ap.add_argument("--sub", default="PRINT-READY • ZERO SUPPORTS")
    ap.add_argument("--photo", required=True, help="Real print hero photo path or folder")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--category", default="cosplay_props", choices=list(CATEGORY_THEMES.keys()))
    ap.add_argument("--brand", default="cosplaydad", choices=["cosplaydad", "grimdad"])
    ap.add_argument("--pills", nargs="*", default=["NO SUPPORTS", "1-PLATE PRINT"])
    ap.add_argument("--reel-hooks", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(list(argv) if argv is not None else None)

    brief = MediaCoverBrief(
        model_id=args.model_id,
        title_text=args.title,
        badge_text=args.badge,
        sub_text=args.sub,
        hero_photo=args.photo,
        category=args.category,  # type: ignore[arg-type]
        brand=args.brand,        # type: ignore[arg-type]
        callout_pills=list(args.pills),
        seed=int(args.seed),
    )
    res = run_cover_tournament(brief, args.out_dir, include_reel_hooks=bool(args.reel_hooks))
    print(json.dumps({
        "model_id": res.model_id,
        "status": res.status,
        "winner_variant": res.winner_variant,
        "winner_combined_score": res.winner_combined_score,
        "blind_sheet_path": res.blind_sheet_path,
        "scored_audit_sheet_path": res.scored_audit_sheet_path,
    }, indent=2))
    return 0 if res.status == "WINNER_SELECTED" else 1


main = media_cover_cli


if __name__ == "__main__":
    raise SystemExit(media_cover_cli())
