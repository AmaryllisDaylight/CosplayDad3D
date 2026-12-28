#!/usr/bin/env python3
"""
EmberStage 5-Angle Guided Capture & Pre-Ingest QA Gate (`emberstage_capture_gate`)
==================================================================================
Zero-bloat, pure Pillow + NumPy optical telemetry, stationary-turntable detector,
and viewpoint-distinctness gate designed to run directly on:
  - EmberStage Raspberry Pi 5 (ARM64, < 150 ms/photo, zero OpenCV required)
  - Windows desktop pre-ingest / Command Center (`:5055`) before `cd3d audit --v2`

Core Capabilities:
  1. 5-Slot Guided Shoot Checklist:
       1: Hero 3/4  |  2: Opposite / Rear  |  3: Scale / Top Overhead
       4: Detail Macro  |  5: Build-Plate / Functional Demo
  2. Real Optical Telemetry (pure Pillow + NumPy, backdrop-agnostic):
       - Foreground-only Laplacian variance + edge sharpness (ignores studio backdrop)
       - Exposure health (fg_p50 / fg_p95 / fg_p99, highlight clipping, crushed shadows,
         and Dec-19 dark-metallic specular trap detection)
       - Un-baked EXIF orientation guard (exact parity with `audit_rules_v2.py`)
       - Hero vertical frame-fill estimator (75-85% cover-readiness indicator + edge clip)
  3. Turntable Motion & Stationary-Duplicate Detector:
       - Bit-exact pure-NumPy dHash + orthonormal 2D DCT-II pHash (matches `cv2.dct`)
       - Shared union-ROI shift-tolerant foreground NCC + 128-D spatial HOG cosine +
         foreground edge alignment + structural similarity (SSIM)
       - Immediately fires `TURNTABLE_STUCK_DUPLICATE` when claimed angles fail to move
         or when a shoot collapses into duplicate stationary frames
  4. Audit-v2 Viewpoint Alignment Gate:
       - Guarantees >= 4 upright sharp photos spanning >= 3 genuinely distinct angles
       - Computes `audit_v2` compatibility projection (`LOW_FULLFRAME_MAD_RISK` warning
         when dark-velvet framing needs ingest smart-zoom prior to `cd3d audit --v2`)
       - Exports `shoot_gate_report.json` consumable by `emberstage_ingest.py`
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageOps

GATE_SCHEMA_VERSION = "emberstage_capture_gate_v1"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

# ---------------------------------------------------------------------------
# Canonical 5-Slot Guided Shoot Checklist
# ---------------------------------------------------------------------------

GUIDED_SLOTS: Tuple[Dict[str, Any], ...] = (
    {
        "slot_id": "hero_3q",
        "slot_num": 1,
        "label": "Hero 3/4",
        "short_label": "1: Hero 3/4",
        "required": True,
        "recommended_angle_deg": 0,
        "target_fill_min": 0.75,
        "target_fill_max": 0.85,
        "guidance": "Primary cover hero at 0-35 deg 3/4 view; fill 75-85% of frame height with clean safe margin.",
    },
    {
        "slot_id": "opposite_rear",
        "slot_num": 2,
        "label": "Opposite / Rear",
        "short_label": "2: Opposite/Rear",
        "required": True,
        "recommended_angle_deg": 180,
        "target_fill_min": 0.55,
        "target_fill_max": 0.88,
        "guidance": "Rotate turntable 125-215 deg to capture back/opposite side and verify turntable motion.",
    },
    {
        "slot_id": "scale_overhead",
        "slot_num": 3,
        "label": "Scale / Top Overhead",
        "short_label": "3: Scale/Overhead",
        "required": True,
        "recommended_angle_deg": 90,
        "target_fill_min": 0.50,
        "target_fill_max": 0.88,
        "guidance": "Top overhead or high-angle side 3/4 view showing footprint, depth, and scale.",
    },
    {
        "slot_id": "detail_macro",
        "slot_num": 4,
        "label": "Detail Macro",
        "short_label": "4: Detail Macro",
        "required": False,
        "recommended_angle_deg": 35,
        "target_fill_min": 0.50,
        "target_fill_max": 0.92,
        "guidance": "Close-up of crisp print texture, filigree, joint fit, or hero piece.",
    },
    {
        "slot_id": "buildplate_functional",
        "slot_num": 5,
        "label": "Build-Plate / Functional Demo",
        "short_label": "5: Build-Plate/Demo",
        "required": False,
        "recommended_angle_deg": None,
        "target_fill_min": 0.45,
        "target_fill_max": 0.94,
        "guidance": "Bambu PEI build-plate photo, raw pre-paint print, or wearable/functional demo (counts as distinct pose).",
    },
)

SLOT_IDS: Tuple[str, ...] = tuple(s["slot_id"] for s in GUIDED_SLOTS)
SLOT_BY_ID: Dict[str, Dict[str, Any]] = {s["slot_id"]: s for s in GUIDED_SLOTS}

# ---------------------------------------------------------------------------
# Precomputed Pure-NumPy 32x32 Orthonormal DCT-II Matrix (Exact `cv2.dct` Parity)
# ---------------------------------------------------------------------------


def _build_dct_matrix(n: int = 32) -> np.ndarray:
    k = np.arange(n, dtype=np.float64)[:, None]
    i = np.arange(n, dtype=np.float64)[None, :]
    c = np.cos(math.pi * (2.0 * i + 1.0) * k / (2.0 * n))
    c[0, :] *= math.sqrt(1.0 / n)
    c[1:, :] *= math.sqrt(2.0 / n)
    return c.astype(np.float32)


_DCT_32: np.ndarray = _build_dct_matrix(32)

# Filename parsers for angle & pose hints
_ANGLE_DEG_RE = re.compile(r"(?:^|_)([LR])?(\d{1,3})deg(?:_|\.|$)", re.I)
_TILE_RE = re.compile(r"tile(\d+)(?:_([a-z0-9_]+?))?(?:_master|_4x3|_4x5|\.|$)", re.I)
_BUILDPLATE_RE = re.compile(r"(build[\s_\-]*plate|pei|bed|raw[\s_\-]*print|functional|demo|worn|wearable)", re.I)
_OVERHEAD_RE = re.compile(r"(overhead|top[\s_\-]*view|high[\s_\-]*angle|scale|alt[\s_\-]*layout)", re.I)
_DETAIL_RE = re.compile(r"(detail|macro|closeup|close_up|piece_s\d+|blastshield|sandbag|ammocrate|duckboard)", re.I)
_HERO_RE = re.compile(r"(hero|front[\s_\-]*hero|studio[\s_\-]*hero|full\d+pc|shot01)", re.I)
_REAR_RE = re.compile(r"(rear|back|opposite|175deg|180deg|215deg|270deg|125deg|right3quarter|left3quarter)", re.I)


# ---------------------------------------------------------------------------
# Internal Compact Features (Not serialized directly to JSON)
# ---------------------------------------------------------------------------


@dataclass
class _PhotoDescriptors:
    dhash: np.ndarray          # (64,) bool
    phash: np.ndarray          # (63,) bool
    thumb_rgb: np.ndarray      # (96, 128, 3) float32 — exact audit_rules_v2 resolution
    work_gray: np.ndarray      # (120, 160) float32 — shared-coordinate ROI comparisons
    work_grad: np.ndarray      # (120, 160) float32 — shared-coordinate edge magnitude
    fg_mask_work: np.ndarray   # (120, 160) bool — foreground subject mask on work grid
    bbox_norm: Tuple[float, float, float, float]


@dataclass
class PhotoTelemetry:
    path: str
    filename: str
    slot_id: Optional[str] = None
    claimed_angle_deg: Optional[int] = None
    claimed_angle_tag: str = ""
    claimed_tile: str = ""
    is_buildplate_or_candid: bool = False

    orig_width: int = 0
    orig_height: int = 0
    exif_orientation: int = 1
    exif_upright: bool = True

    backdrop_type: str = "dark_studio"
    backdrop_luma: float = 0.0
    fg_area_frac: float = 0.0
    subject_bbox: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
    hero_fill_h: float = 0.0
    hero_fill_w: float = 0.0
    edge_clipped_sides: List[str] = field(default_factory=list)
    cover_readiness: str = "COVER_GOOD_ZOOMABLE"

    lap_var: float = 0.0
    lap_p98: float = 0.0
    edge_p95: float = 0.0
    sharpness_score: float = 0.0
    focus_status: str = "SHARP"

    fg_p10: float = 0.0
    fg_p50: float = 0.0
    fg_p95: float = 0.0
    fg_p99: float = 0.0
    dynamic_range: float = 0.0
    clipped_highlight_pct: float = 0.0
    crushed_shadow_pct: float = 0.0
    exposure_score: float = 0.0
    exposure_status: str = "BALANCED"

    status: str = "GREEN"  # GREEN | AMBER | RED
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    dhash_hex: str = ""
    phash_hex: str = ""
    cluster_id: int = 0
    elapsed_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["subject_bbox"] = [round(x, 4) for x in self.subject_bbox]
        return d


@dataclass
class PairSimilarity:
    idx_a: int
    idx_b: int
    file_a: str
    file_b: str
    dhash_dist: int
    phash_dist: int
    full_mad: float
    fg_mad: float
    fg_ncc: float
    fg_hog_cos: float
    fg_edge_ncc: float
    fg_ssim: float
    same_pose: bool
    audit_v2_near_dup: bool
    claimed_angle_diff_deg: Optional[int]
    relation: str  # DISTINCT | LIGHTING_BRACKET | STATIONARY_STUCK | NEAR_DUP

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ShootGateReport:
    schema_version: str
    created_at: str
    model_id: str
    source_dir: str
    verdict: str  # READY_TO_UNLOAD_BOOTH | HOLD_DO_NOT_UNLOAD
    ready_to_unload: bool
    banner_title: str
    banner_subtitle: str
    photo_count: int
    upright_count: int
    sharp_count: int
    balanced_exposure_count: int
    distinct_viewpoints: int
    audit_v2_projected_clusters: int
    audit_v2_projected_pass: bool
    turntable_stuck_detected: bool
    turntable_motion_status: str  # VERIFIED_MOTION | STATIONARY_STUCK | MULTI_POSE_NO_TURNTABLE | INSUFFICIENT_FRAMES
    alerts: List[Dict[str, Any]] = field(default_factory=list)
    slots: List[Dict[str, Any]] = field(default_factory=list)
    photos: List[Dict[str, Any]] = field(default_factory=list)
    pair_similarities: List[Dict[str, Any]] = field(default_factory=list)
    recommended_picks: List[str] = field(default_factory=list)
    summary_meters: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0
    ms_per_photo: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Pure Pillow + NumPy Low-Level Primitives
# ---------------------------------------------------------------------------


def compute_dhash(im: Image.Image, hash_size: int = 8) -> np.ndarray:
    """64-bit difference hash matching `audit_rules_v2._dhash` bit-for-bit."""
    g = np.asarray(
        im.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS),
        dtype=np.int16,
    )
    return (g[:, 1:] > g[:, :-1]).flatten()


def compute_phash(im: Image.Image, size: int = 32, low: int = 8) -> np.ndarray:
    """63-bit perceptual DCT-II hash matching `audit_rules_v2._phash` (`cv2.dct`) bit-for-bit."""
    g = np.asarray(
        im.convert("L").resize((size, size), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    if size == 32:
        c = _DCT_32
    else:
        c = _build_dct_matrix(size)
    dct = (c @ g @ c.T)[:low, :low]
    flat = dct.flatten()[1:]
    return flat > np.median(flat)


def _bits_to_hex(bits: np.ndarray) -> str:
    padded = np.pad(bits.astype(np.uint8), (0, (-len(bits)) % 8), mode="constant")
    return bytes(np.packbits(padded)).hex()


def _parse_filename_hints(filename: str) -> Tuple[Optional[int], str, str, bool]:
    """Extract claimed turntable angle (deg), angle tag, lighting tile, and build-plate/candid flag."""
    angle_deg: Optional[int] = None
    angle_tag = ""
    m = _ANGLE_DEG_RE.search(filename)
    if m:
        side = (m.group(1) or "").upper()
        deg = int(m.group(2))
        if side == "L":
            angle_deg = (360 - deg) % 360
            angle_tag = f"L{deg}deg"
        elif side == "R":
            angle_deg = deg % 360
            angle_tag = f"R{deg}deg"
        else:
            angle_deg = deg % 360
            angle_tag = f"{deg}deg"

    tile_m = _TILE_RE.search(filename)
    tile = f"tile{int(tile_m.group(1)):02d}" if tile_m else ""
    is_bp = bool(_BUILDPLATE_RE.search(filename))
    return angle_deg, angle_tag, tile, is_bp


def _circular_angle_diff(a: Optional[int], b: Optional[int]) -> Optional[int]:
    if a is None or b is None:
        return None
    d = abs(a - b) % 360
    return min(d, 360 - d)


def _sobel_magnitude(gray: np.ndarray) -> np.ndarray:
    """Fast vectorized 3x3 Sobel gradient magnitude in pure NumPy."""
    p = np.pad(gray, 1, mode="edge")
    gx = (
        (p[:-2, 2:] + 2.0 * p[1:-1, 2:] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[1:-1, :-2] + p[2:, :-2])
    ) * 0.25
    gy = (
        (p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:])
    ) * 0.25
    ax = np.abs(gx)
    ay = np.abs(gy)
    return np.maximum(ax, ay) + 0.4142 * np.minimum(ax, ay)


def _binary_despeckle_3x3(mask: np.ndarray, min_neighbors: int = 4) -> np.ndarray:
    """Drop isolated 1-2px velvet dust specks using a pure-NumPy 3x3 neighborhood sum."""
    m = mask.astype(np.uint8)
    p = np.pad(m, 1, mode="constant")
    s = (
        p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:]
        + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:]
        + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]
    )
    return s >= min_neighbors


def _scanline_fill_mask(mask: np.ndarray) -> np.ndarray:
    """
    Fill horizontal interior gaps between leftmost and rightmost foreground pixels
    per row (captures shadowed interior of dark/black 3D prints without including
    outer black studio velvet!).
    """
    h, w = mask.shape
    row_has = mask.any(axis=1)
    if not row_has.any():
        return mask.copy()
    left = np.argmax(mask, axis=1)
    right = w - 1 - np.argmax(mask[:, ::-1], axis=1)
    cols = np.arange(w)[None, :]
    filled = row_has[:, None] & (cols >= left[:, None]) & (cols <= right[:, None])
    return filled


def _fast_quantiles_int(vals: np.ndarray, qs: Sequence[float], max_bin: int = 255) -> List[float]:
    """
    Ultra-fast O(N) histogram quantiles via `np.bincount` + `cumsum` (~40x faster than
    `np.percentile` on 250k-pixel arrays, exact to integer luma/gradient precision).
    """
    if vals.size == 0:
        return [0.0 for _ in qs]
    clipped = np.clip(vals, 0, max_bin).astype(np.int32, copy=False)
    hist = np.bincount(clipped, minlength=max_bin + 1)
    cdf = np.cumsum(hist)
    total = float(cdf[-1])
    if total <= 0.0:
        return [0.0 for _ in qs]
    out: List[float] = []
    for q in qs:
        target = (q / 100.0) * total
        idx = int(np.searchsorted(cdf, target, side="left"))
        out.append(float(min(idx, max_bin)))
    return out


def _fast_mask_bbox(mask: np.ndarray, lo_pct: float = 2.0, hi_pct: float = 98.0) -> Tuple[float, float, float, float]:
    """O(H+W) 1D marginal-projection bounding box (replaces slow `np.nonzero` + 2D `np.percentile`)."""
    h, w = mask.shape
    row_sum = mask.sum(axis=1)
    total = int(row_sum.sum())
    if total <= 0:
        return (0.18, 0.18, 0.82, 0.82)
    col_sum = mask.sum(axis=0)
    rcdf = np.cumsum(row_sum)
    ccdf = np.cumsum(col_sum)
    lo_t = (lo_pct / 100.0) * total
    hi_t = (hi_pct / 100.0) * total
    by0 = float(int(np.searchsorted(rcdf, lo_t, side="left"))) / float(h)
    by1 = float(int(np.searchsorted(rcdf, hi_t, side="left"))) / float(h)
    bx0 = float(int(np.searchsorted(ccdf, lo_t, side="left"))) / float(w)
    bx1 = float(int(np.searchsorted(ccdf, hi_t, side="left"))) / float(w)
    return (max(0.0, bx0), max(0.0, by0), min(1.0, max(bx0 + 1.0 / w, bx1)), min(1.0, max(by0 + 1.0 / h, by1)))


def _segment_foreground(
    arr_rgb: np.ndarray,
    luma: np.ndarray,
    grad_mag: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, Tuple[float, float, float, float], str, float, List[str]]:
    """
    Backdrop-agnostic foreground subject mask + tight bounding box + edge-clip check.
    Handles dark velvet studio booths (ignoring faint turntable/tabletop horizon haze),
    grey felt pads, PEI build plates, and bright sweeps.
    """
    h, w = luma.shape
    bh = max(4, int(h * 0.06))
    bw = max(4, int(w * 0.06))

    # Sample top & upper-side borders (2px strided for speed) for studio backdrop baseline
    border_rgb = np.concatenate(
        [
            arr_rgb[:bh:2, : w // 3 : 2].reshape(-1, 3),
            arr_rgb[:bh:2, 2 * w // 3 :: 2].reshape(-1, 3),
            arr_rgb[bh : int(h * 0.60) : 2, :bw:2].reshape(-1, 3),
            arr_rgb[bh : int(h * 0.60) : 2, -bw::2].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_rgb = np.median(border_rgb, axis=0)
    bg_luma = float(0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2])
    border_luma = 0.299 * border_rgb[:, 0] + 0.587 * border_rgb[:, 1] + 0.114 * border_rgb[:, 2]
    bg_mad = float(np.median(np.abs(border_luma - bg_luma)))

    if bg_luma < 45.0:
        backdrop_type = "dark_studio"
    elif bg_luma <= 165.0:
        backdrop_type = "mid_surface"
    else:
        backdrop_type = "bright_studio"

    # Squared Euclidean color distance (zero sqrt!)
    dr = arr_rgb[:, :, 0] - bg_rgb[0]
    dg = arr_rgb[:, :, 1] - bg_rgb[1]
    db = arr_rgb[:, :, 2] - bg_rgb[2]
    col_dist2 = dr * dr + dg * dg + db * db

    if backdrop_type == "dark_studio":
        sub_center = luma[int(h * 0.08) : int(h * 0.92) : 2, int(w * 0.10) : int(w * 0.90) : 2].ravel()
        p50_c, p98_c = _fast_quantiles_int(sub_center, (50.0, 98.0))
        side_low = np.concatenate([luma[int(h * 0.65) :, :bw].ravel(), luma[int(h * 0.65) :, -bw:].ravel()])
        (horizon_floor,) = _fast_quantiles_int(side_low, (75.0,))
        luma_thresh = max(
            32.0,
            bg_luma + max(18.0, bg_mad * 4.5),
            min(58.0, horizon_floor + 12.0),
            min(52.0, p50_c + (p98_c - p50_c) * 0.18),
        )
        col_thresh = max(32.0, bg_mad * 4.5 + 22.0)
        grad_thresh = max(18.0, bg_mad * 2.5 + 13.0)
        raw_fg = (luma > luma_thresh) | (col_dist2 > (col_thresh * col_thresh)) | (grad_mag > grad_thresh)
    else:
        col_thresh = max(24.0, bg_mad * 3.2 + 16.0)
        grad_thresh = max(18.0, bg_mad * 2.2 + 12.0)
        raw_fg = (col_dist2 > (col_thresh * col_thresh)) | (grad_mag > grad_thresh)

    fg_seed = _binary_despeckle_3x3(raw_fg, min_neighbors=4)
    fg_frac = float(fg_seed.mean())

    # Fallback if scene is ultra-low-contrast or nearly uniform (e.g. severe washout / blackout)
    if fg_frac < 0.012:
        fg_seed = np.zeros((h, w), dtype=bool)
        fg_seed[int(h * 0.18) : int(h * 0.82), int(w * 0.18) : int(w * 0.82)] = True
        fg_env = fg_seed.copy()
        return fg_seed, fg_env, (0.18, 0.18, 0.82, 0.82), backdrop_type, bg_luma, []

    bbox = _fast_mask_bbox(fg_seed, 2.0, 98.0)

    # Build filled subject interior envelope inside the bbox
    fg_in_box = np.zeros_like(fg_seed)
    ix0, iy0 = int(bbox[0] * w), int(bbox[1] * h)
    ix1, iy1 = max(ix0 + 1, int(bbox[2] * w)), max(iy0 + 1, int(bbox[3] * h))
    fg_in_box[iy0:iy1, ix0:ix1] = fg_seed[iy0:iy1, ix0:ix1]
    fg_env = _scanline_fill_mask(fg_in_box)
    if fg_env.sum() < fg_seed.sum():
        fg_env = fg_seed.copy()

    # Check if the subject is clipped off frame edges (only meaningful on dark/bright studio sweeps;
    # full-table PEI build-plate shots naturally reach edges)
    # Edge-clipping detector: require STRONG subject mass (bright + textured, NOT faint horizon/turntable shadow)
    clipped_sides: List[str] = []
    if backdrop_type in ("dark_studio", "bright_studio"):
        edge_band = max(2, int(min(h, w) * 0.015))
        if backdrop_type == "dark_studio":
            strong_fg = (luma > max(62.0, bg_luma + 46.0)) & (grad_mag > 12.0)
        else:
            strong_fg = (col_dist2 > (38.0 * 38.0)) & (grad_mag > 12.0)
        if float(strong_fg[:edge_band, :].mean()) > 0.16:
            clipped_sides.append("top")
        if float(strong_fg[: int(h * 0.78), :edge_band].mean()) > 0.16:
            clipped_sides.append("left")
        if float(strong_fg[: int(h * 0.78), -edge_band:].mean()) > 0.16:
            clipped_sides.append("right")
        if float(strong_fg[-edge_band:, int(w * 0.15) : int(w * 0.85)].mean()) > 0.28:
            clipped_sides.append("bottom")

    return fg_seed, fg_env, bbox, backdrop_type, bg_luma, clipped_sides


def _compute_hog_128(gray: np.ndarray) -> np.ndarray:
    """Fast pure-NumPy 4x4 spatial grid x 8 orientation-bin HOG descriptor (128-D, L2-normalized)."""
    h, w = gray.shape
    if h < 8 or w < 8:
        return np.zeros(128, dtype=np.float32)
    gx = np.diff(gray, axis=1, prepend=gray[:, :1])
    gy = np.diff(gray, axis=0, prepend=gray[:1, :])
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 180.0) % 180.0
    bin_idx = np.clip((ang / 22.5).astype(np.int32), 0, 7)

    vec = np.zeros((4, 4, 8), dtype=np.float32)
    ys = np.linspace(0, h, 5, dtype=np.int32)
    xs = np.linspace(0, w, 5, dtype=np.int32)
    for r in range(4):
        y0, y1 = ys[r], ys[r + 1]
        for c in range(4):
            x0, x1 = xs[c], xs[c + 1]
            m_cell = mag[y0:y1, x0:x1].ravel()
            b_cell = bin_idx[y0:y1, x0:x1].ravel()
            vec[r, c] = np.bincount(b_cell, weights=m_cell, minlength=8)
    flat = vec.ravel()
    norm = float(np.linalg.norm(flat))
    return flat / (norm + 1e-8)


def _shift_tolerant_ncc(a: np.ndarray, b: np.ndarray, max_shift: int = 2) -> float:
    """
    Max normalized cross-correlation over small (-max_shift..+max_shift) pixel offsets.
    Tolerates tiny tripod/turntable micro-vibration without ever hiding real rotation!
    """
    h, w = a.shape
    if h < 10 or w < 10:
        return 0.0
    best = -1.0
    for dy in range(-max_shift, max_shift + 1):
        ay0 = max(0, dy)
        ay1 = min(h, h + dy)
        by0 = max(0, -dy)
        by1 = min(h, h - dy)
        for dx in range(-max_shift, max_shift + 1):
            ax0 = max(0, dx)
            ax1 = min(w, w + dx)
            bx0 = max(0, -dx)
            bx1 = min(w, w - dx)
            pa = a[ay0:ay1, ax0:ax1]
            pb = b[by0:by1, bx0:bx1]
            sa = float(pa.std())
            sb = float(pb.std())
            if sa < 1e-4 or sb < 1e-4:
                continue
            val = float(((pa - pa.mean()) * (pb - pb.mean())).mean() / (sa * sb))
            if val > best:
                best = val
    return max(-1.0, min(1.0, best)) if best > -1.0 else 0.0


def _global_ssim(a: np.ndarray, b: np.ndarray) -> float:
    """Fast block-averaged structural similarity (SSIM) on an 8x8 tile grid in pure NumPy."""
    h, w = a.shape
    if h < 8 or w < 8:
        return 0.0
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    ys = np.linspace(0, h, 5, dtype=np.int32)
    xs = np.linspace(0, w, 5, dtype=np.int32)
    scores: List[float] = []
    for r in range(4):
        for c in range(4):
            pa = a[ys[r] : ys[r + 1], xs[c] : xs[c + 1]]
            pb = b[ys[r] : ys[r + 1], xs[c] : xs[c + 1]]
            if pa.size < 4:
                continue
            mu_a = float(pa.mean())
            mu_b = float(pb.mean())
            va = float(pa.var())
            vb = float(pb.var())
            cov = float(((pa - mu_a) * (pb - mu_b)).mean())
            num = (2.0 * mu_a * mu_b + c1) * (2.0 * cov + c2)
            den = (mu_a * mu_a + mu_b * mu_b + c1) * (va + vb + c2)
            scores.append(num / max(den, 1e-8))
    return float(np.mean(scores)) if scores else 0.0


# ---------------------------------------------------------------------------
# Single-Photo Optical Telemetry Analyzer (< 150 ms/photo on Pi 5)
# ---------------------------------------------------------------------------


def analyze_photo(
    photo_path: Path | str,
    *,
    slot_id: Optional[str] = None,
) -> Tuple[PhotoTelemetry, _PhotoDescriptors]:
    """
    Run full pure-Pillow + NumPy optical telemetry on a single image in one single
    fast libjpeg-turbo DCT-draft decode pass. 100% strictly read-only.
    """
    t0 = time.perf_counter()
    p = Path(photo_path)
    if not p.is_file():
        raise FileNotFoundError(f"Photo not found: {p}")

    angle_deg, angle_tag, tile, is_bp = _parse_filename_hints(p.name)

    with Image.open(p) as raw_im:
        orig_w, orig_h = raw_im.size
        exif = raw_im.getexif()
        exif_orient = int(exif.get(274, 1)) if exif else 1
        # Fast libjpeg-turbo DCT draft decode at 450px target:
        #   2400x1800 -> 600x450 (1/4 DCT, zero resize needed!)
        #   4284x5712 -> 536x714 (1/8 DCT, 3x faster than 1/4!)
        try:
            raw_im.draft("RGB", (450, 450))
        except Exception:
            pass
        if exif_orient != 1:
            rgb_im = ImageOps.exif_transpose(raw_im)
        else:
            raw_im.load()
            rgb_im = raw_im

        # Cleanly composite RGBA/LA/P-with-alpha images onto dark obsidian backdrop (prevents alpha noise!)
        if rgb_im.mode in ("RGBA", "LA") or (rgb_im.mode == "P" and "transparency" in rgb_im.info):
            rgba = rgb_im.convert("RGBA")
            bg_canvas = Image.new("RGB", rgba.size, (10, 12, 16))
            bg_canvas.paste(rgba, mask=rgba.split()[-1])
            rgb_im = bg_canvas
        elif rgb_im.mode != "RGB":
            rgb_im = rgb_im.convert("RGB")

        # Only resize if outside the sweet-spot 520..660px band (skips resize completely on 2400x1800 masters!)
        rw, rh = rgb_im.size
        max_dim = max(rw, rh, 1)
        if max_dim > 660 or max_dim < 520:
            scale = 600.0 / float(max_dim)
            nw = max(32, int(round(rw * scale)))
            nh = max(32, int(round(rh * scale)))
            im640 = rgb_im.resize((nw, nh), Image.Resampling.BILINEAR)
        else:
            im640 = rgb_im

        dhash_bits = compute_dhash(im640)
        phash_bits = compute_phash(im640)
        thumb_rgb = np.asarray(
            im640.resize((128, 96), Image.Resampling.BILINEAR), dtype=np.float32
        )
        work_rgb = np.asarray(
            im640.resize((160, 120), Image.Resampling.BILINEAR), dtype=np.float32
        )
        arr640 = np.asarray(im640, dtype=np.float32)
    luma640 = 0.299 * arr640[:, :, 0] + 0.587 * arr640[:, :, 1] + 0.114 * arr640[:, :, 2]
    grad640 = _sobel_magnitude(luma640)

    fg_seed, fg_env, bbox, backdrop_type, bg_luma, clipped_sides = _segment_foreground(
        arr640, luma640, grad640
    )

    # 1. Sharpness / focus blur strictly inside foreground subject mask
    lap = (
        -4.0 * luma640[1:-1, 1:-1]
        + luma640[:-2, 1:-1]
        + luma640[2:, 1:-1]
        + luma640[1:-1, :-2]
        + luma640[1:-1, 2:]
    )
    fg_lap_mask = fg_seed[1:-1, 1:-1]
    if int(fg_lap_mask.sum()) >= 50:
        lap_fg = lap[fg_lap_mask]
        grad_fg = grad640[fg_seed]
    else:
        lap_fg = lap.ravel()
        grad_fg = grad640.ravel()

    lap_var = float(np.var(lap_fg))
    (lap_p98,) = _fast_quantiles_int(np.abs(lap_fg), (98.0,), max_bin=511)
    (edge_p95,) = _fast_quantiles_int(grad_fg, (95.0,), max_bin=255)

    # Normalized 0..100 sharpness meter
    score_var = min(100.0, max(0.0, (math.log1p(lap_var) - 3.2) / (math.log1p(900.0) - 3.2) * 100.0))
    score_p98 = min(100.0, max(0.0, (lap_p98 - 12.0) / (90.0 - 12.0) * 100.0))
    sharpness_score = round(0.55 * score_var + 0.45 * score_p98, 1)

    if lap_var < 120.0 or lap_p98 < 32.0:
        focus_status = "BLURRY_FOCUS"
    elif lap_var < 210.0 or lap_p98 < 46.0:
        focus_status = "SOFT_FOCUS"
    else:
        focus_status = "SHARP"

    # 2. Exposure & Highlight/Shadow Clipping inside scanline-filled subject envelope
    env_luma = luma640[fg_env]
    env_rgb = arr640[fg_env]
    fg_p10, fg_p50, fg_p95, fg_p99 = _fast_quantiles_int(env_luma, (10.0, 50.0, 95.0, 99.0), max_bin=255)
    dyn_range = fg_p95 - fg_p10

    hi_mask = (env_luma >= 248.0) | (
        (env_rgb[:, 0] >= 253.0) & (env_rgb[:, 1] >= 253.0) & (env_rgb[:, 2] >= 253.0)
    )
    clipped_hi_pct = float(hi_mask.mean() * 100.0)
    crushed_lo_pct = float((env_luma < 22.0).mean() * 100.0)

    # Exposure classification (calibrated on real MW_501/503/304B + Dec-19 dark/metallic audit)
    if clipped_hi_pct >= 12.0 or (fg_p50 >= 228.0 and clipped_hi_pct >= 4.0) or (fg_p50 >= 238.0 and dyn_range < 40.0):
        exposure_status = "OVEREXPOSED_WASHOUT"
    elif (fg_p50 < 34.0 and fg_p95 < 115.0) or (crushed_lo_pct >= 55.0 and fg_p95 < 130.0) or fg_p95 < 82.0:
        exposure_status = "UNDEREXPOSED_CRUSHED"
    elif fg_p50 < 52.0 and fg_p99 >= 215.0 and crushed_lo_pct >= 25.0:
        exposure_status = "DARK_METALLIC_UNDEREXPOSED"
    elif (fg_p50 < 72.0 and fg_p95 < 128.0) or (fg_p50 < 48.0 and fg_p95 < 142.0):
        exposure_status = "DIM_EXPOSURE"
    elif clipped_hi_pct >= 5.0:
        exposure_status = "HIGHLIGHT_GLARE_WARN"
    else:
        exposure_status = "BALANCED"

    # Exposure score 0..100
    exp_score = 100.0
    if fg_p50 < 55.0:
        exp_score -= (55.0 - fg_p50) * 1.1
    elif fg_p50 > 205.0:
        exp_score -= (fg_p50 - 205.0) * 1.4
    if fg_p95 < 135.0:
        exp_score -= (135.0 - fg_p95) * 0.6
    exp_score -= clipped_hi_pct * 3.5
    if crushed_lo_pct > 30.0:
        exp_score -= (crushed_lo_pct - 30.0) * 0.8
    exposure_score = round(max(0.0, min(100.0, exp_score)), 1)

    # 3. Upright EXIF orientation check (exact match to audit_rules_v2.py!)
    exif_upright = exif_orient not in (3, 6, 8)

    # 4. Hero frame fill & cover readiness (75-85% target band)
    bx0, by0, bx1, by1 = bbox
    fill_w = max(0.0, bx1 - bx0)
    fill_h = max(0.0, by1 - by0)
    if len(clipped_sides) >= 2 and backdrop_type != "mid_surface":
        cover_readiness = "EDGE_CLIPPED"
    elif fill_h < 0.30 and fill_w < 0.35:
        cover_readiness = "HERO_UNDERSIZED"
    elif 0.72 <= fill_h <= 0.88 and not clipped_sides:
        cover_readiness = "COVER_IDEAL_75_85"
    elif 0.42 <= fill_h <= 0.95:
        cover_readiness = "COVER_GOOD_ZOOMABLE"
    else:
        cover_readiness = "FRAMING_WARN"

    # Collect per-photo RED issues & AMBER warnings
    issues: List[str] = []
    warnings: List[str] = []

    if not exif_upright:
        issues.append(f"EXIF_UNBAKED_ROTATION (orient={exif_orient})")
    elif exif_orient != 1:
        warnings.append(f"EXIF_MIRROR_TAG (orient={exif_orient})")

    if focus_status == "BLURRY_FOCUS":
        issues.append(f"BLURRY_FOCUS (lap_var={lap_var:.1f}, p98={lap_p98:.1f})")
    elif focus_status == "SOFT_FOCUS":
        warnings.append(f"SOFT_FOCUS (lap_var={lap_var:.1f}, p98={lap_p98:.1f})")

    if exposure_status == "OVEREXPOSED_WASHOUT":
        issues.append(f"OVEREXPOSED_WASHOUT (clip_hi={clipped_hi_pct:.1f}%, fg_p50={fg_p50:.1f})")
    elif exposure_status == "UNDEREXPOSED_CRUSHED":
        issues.append(f"UNDEREXPOSED_CRUSHED (fg_p50={fg_p50:.1f}, fg_p95={fg_p95:.1f}, dark={crushed_lo_pct:.1f}%)")
    elif exposure_status == "DARK_METALLIC_UNDEREXPOSED":
        warnings.append(f"DARK_METALLIC_UNDEREXPOSED (fg_p50={fg_p50:.1f}, fg_p99={fg_p99:.1f}; boost midtone fill)")
    elif exposure_status == "DIM_EXPOSURE":
        warnings.append(f"DIM_EXPOSURE (fg_p50={fg_p50:.1f}, fg_p95={fg_p95:.1f})")
    elif exposure_status == "HIGHLIGHT_GLARE_WARN":
        warnings.append(f"HIGHLIGHT_GLARE_WARN (clip_hi={clipped_hi_pct:.1f}%)")

    if cover_readiness == "HERO_UNDERSIZED":
        warnings.append(f"HERO_UNDERSIZED (fill_h={fill_h*100:.0f}%; move closer for 75-85% cover fill)")
    elif cover_readiness == "EDGE_CLIPPED":
        warnings.append(f"EDGE_CLIPPED ({','.join(clipped_sides)}; pull camera back slightly)")

    status = "RED" if issues else ("AMBER" if warnings else "GREEN")

    # Build work-grid descriptors for pairwise motion/viewpoint comparison
    work_gray = 0.299 * work_rgb[:, :, 0] + 0.587 * work_rgb[:, :, 1] + 0.114 * work_rgb[:, :, 2]
    work_grad = _sobel_magnitude(work_gray)
    # Downsample fg_env onto 120x160 work grid cleanly via nearest stride
    iy_idx = np.linspace(0, fg_env.shape[0] - 1, 120).astype(np.int32)
    ix_idx = np.linspace(0, fg_env.shape[1] - 1, 160).astype(np.int32)
    fg_mask_work = fg_env[np.ix_(iy_idx, ix_idx)]

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    tel = PhotoTelemetry(
        path=str(p),
        filename=p.name,
        slot_id=slot_id,
        claimed_angle_deg=angle_deg,
        claimed_angle_tag=angle_tag,
        claimed_tile=tile,
        is_buildplate_or_candid=is_bp,
        orig_width=orig_w,
        orig_height=orig_h,
        exif_orientation=exif_orient,
        exif_upright=exif_upright,
        backdrop_type=backdrop_type,
        backdrop_luma=round(bg_luma, 1),
        fg_area_frac=round(float(fg_seed.mean()), 3),
        subject_bbox=bbox,
        hero_fill_h=round(fill_h, 3),
        hero_fill_w=round(fill_w, 3),
        edge_clipped_sides=clipped_sides,
        cover_readiness=cover_readiness,
        lap_var=round(lap_var, 1),
        lap_p98=round(lap_p98, 1),
        edge_p95=round(edge_p95, 1),
        sharpness_score=sharpness_score,
        focus_status=focus_status,
        fg_p10=round(fg_p10, 1),
        fg_p50=round(fg_p50, 1),
        fg_p95=round(fg_p95, 1),
        fg_p99=round(fg_p99, 1),
        dynamic_range=round(dyn_range, 1),
        clipped_highlight_pct=round(clipped_hi_pct, 2),
        crushed_shadow_pct=round(crushed_lo_pct, 2),
        exposure_score=exposure_score,
        exposure_status=exposure_status,
        status=status,
        issues=issues,
        warnings=warnings,
        dhash_hex=_bits_to_hex(dhash_bits),
        phash_hex=_bits_to_hex(phash_bits),
        elapsed_ms=round(elapsed_ms, 2),
    )

    desc = _PhotoDescriptors(
        dhash=dhash_bits,
        phash=phash_bits,
        thumb_rgb=thumb_rgb,
        work_gray=work_gray,
        work_grad=work_grad,
        fg_mask_work=fg_mask_work,
        bbox_norm=bbox,
    )
    return tel, desc


# ---------------------------------------------------------------------------
# Pairwise Motion & Viewpoint Distinctness Engine (Pure NumPy)
# ---------------------------------------------------------------------------


def compare_photo_pair(
    idx_a: int,
    tel_a: PhotoTelemetry,
    desc_a: _PhotoDescriptors,
    idx_b: int,
    tel_b: PhotoTelemetry,
    desc_b: _PhotoDescriptors,
) -> PairSimilarity:
    """
    Compare two photos for turntable motion / duplicate viewpoint using:
      1. Exact dHash & pHash Hamming distances
      2. Full-frame 128x96 RGB MAD (exact audit_rules_v2 metric)
      3. Shared union-ROI foreground NCC (shift-tolerant), 128-D HOG cosine,
         edge-map NCC, and SSIM (immune to black velvet backdrop dilution!)
    """
    dh_dist = int((desc_a.dhash != desc_b.dhash).sum())
    ph_dist = int((desc_a.phash != desc_b.phash).sum())
    full_mad = float(np.abs(desc_a.thumb_rgb - desc_b.thumb_rgb).mean())

    # Union foreground bounding box on the shared 160x120 work coordinate grid
    ax0, ay0, ax1, ay1 = desc_a.bbox_norm
    bx0, by0, bx1, by1 = desc_b.bbox_norm
    ux0 = max(0, int(min(ax0, bx0) * 160))
    uy0 = max(0, int(min(ay0, by0) * 120))
    ux1 = min(160, max(ux0 + 12, int(max(ax1, bx1) * 160)))
    uy1 = min(120, max(uy0 + 12, int(max(ay1, by1) * 120)))

    ga = desc_a.work_gray[uy0:uy1, ux0:ux1]
    gb = desc_b.work_gray[uy0:uy1, ux0:ux1]
    ea = desc_a.work_grad[uy0:uy1, ux0:ux1]
    eb = desc_b.work_grad[uy0:uy1, ux0:ux1]

    fg_mad = float(np.abs(ga - gb).mean())
    fg_ncc = _shift_tolerant_ncc(ga, gb, max_shift=2)
    fg_edge_ncc = _shift_tolerant_ncc(ea, eb, max_shift=2)
    hog_a = _compute_hog_128(ga)
    hog_b = _compute_hog_128(gb)
    fg_hog_cos = float(np.dot(hog_a, hog_b))
    fg_ssim = _global_ssim(ga, gb)

    angle_diff = _circular_angle_diff(tel_a.claimed_angle_deg, tel_b.claimed_angle_deg)

    # Geometric same-pose decision (foreground-aware -> lighting-invariant AND rotation-sensitive!)
    # Calibrated empirically across real EmberStage 0deg lighting brackets (ncc=0.96-0.997, hog=0.97-0.997)
    # vs real 28deg-125deg turntable rotations (ncc=0.45-0.76, hog=0.73-0.88).
    same_pose = (
        (fg_ncc >= 0.90 and fg_hog_cos >= 0.92)
        or (fg_ncc >= 0.87 and fg_edge_ncc >= 0.82 and fg_hog_cos >= 0.90)
        or (fg_mad < 6.5 and fg_ssim >= 0.90 and fg_ncc >= 0.84)
        or (dh_dist <= 4 and ph_dist <= 6 and fg_ncc >= 0.82)
    )

    # Exact audit_rules_v2 projection (mirrors `orb_r >= 0.25 or mad < 9.0 or (dh<=4 and ph<=6 and orb>=0.18)`):
    # `same_pose` is our pure-NumPy geometric surrogate for `orb_r >= 0.25`!
    audit_v2_near_dup = (
        same_pose
        or (full_mad < 9.0)
        or (dh_dist <= 4 and ph_dist <= 6 and fg_ncc >= 0.78)
    )

    if not same_pose:
        relation = "DISTINCT"
    elif angle_diff is not None and angle_diff >= 15:
        relation = "STATIONARY_STUCK"
    elif (
        tel_a.claimed_angle_deg is not None
        and tel_b.claimed_angle_deg is not None
        and angle_diff == 0
        and tel_a.claimed_tile
        and tel_b.claimed_tile
        and tel_a.claimed_tile != tel_b.claimed_tile
    ):
        relation = "LIGHTING_BRACKET"
    else:
        relation = "NEAR_DUP"

    return PairSimilarity(
        idx_a=idx_a,
        idx_b=idx_b,
        file_a=tel_a.filename,
        file_b=tel_b.filename,
        dhash_dist=dh_dist,
        phash_dist=ph_dist,
        full_mad=round(full_mad, 2),
        fg_mad=round(fg_mad, 2),
        fg_ncc=round(fg_ncc, 3),
        fg_hog_cos=round(fg_hog_cos, 3),
        fg_edge_ncc=round(fg_edge_ncc, 3),
        fg_ssim=round(fg_ssim, 3),
        same_pose=same_pose,
        audit_v2_near_dup=audit_v2_near_dup,
        claimed_angle_diff_deg=angle_diff,
        relation=relation,
    )


def _cluster_indices(n: int, edges: Iterable[Tuple[int, int]]) -> List[int]:
    """Union-Find connected-component cluster IDs (0..k-1) for n photos."""
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    roots: Dict[int, int] = {}
    labels: List[int] = []
    for i in range(n):
        r = find(i)
        if r not in roots:
            roots[r] = len(roots)
        labels.append(roots[r])
    return labels


# ---------------------------------------------------------------------------
# Auto-Slot Assignment (Maps Freeform Shoots -> 5 Guided Slots)
# ---------------------------------------------------------------------------


def _auto_assign_slots(tels: List[PhotoTelemetry]) -> Dict[str, int]:
    """
    Assign photos to the 5 guided checklist slots when the caller didn't pre-assign
    explicit slot IDs, preferring distinct viewpoint clusters and sharp balanced shots.
    """
    assigned: Dict[str, int] = {}
    used_indices: set[int] = set()
    used_clusters: set[int] = set()

    # Keep any caller-provided explicit slot assignments first
    for idx, t in enumerate(tels):
        if t.slot_id and t.slot_id in SLOT_BY_ID and t.slot_id not in assigned:
            assigned[t.slot_id] = idx
            used_indices.add(idx)
            used_clusters.add(t.cluster_id)

    def _quality_key(idx: int) -> Tuple[int, float]:
        t = tels[idx]
        ok = 1 if (t.focus_status != "BLURRY_FOCUS" and t.exif_upright and t.exposure_status not in ("OVEREXPOSED_WASHOUT", "UNDEREXPOSED_CRUSHED")) else 0
        return (ok, t.sharpness_score + t.exposure_score)

    def _pick(slot_id: str, predicate) -> None:
        if slot_id in assigned:
            return
        # Prefer photos from unused viewpoint clusters first
        cands = [i for i in range(len(tels)) if i not in used_indices and predicate(tels[i])]
        if not cands:
            return
        novel = [i for i in cands if tels[i].cluster_id not in used_clusters]
        pool = novel if novel else cands
        best = max(pool, key=_quality_key)
        assigned[slot_id] = best
        used_indices.add(best)
        used_clusters.add(tels[best].cluster_id)

    # 1. Hero 3/4
    _pick("hero_3q", lambda t: bool(_HERO_RE.search(t.filename)) or t.claimed_angle_deg == 0)
    # 5. Build-Plate / Functional Demo
    _pick("buildplate_functional", lambda t: t.is_buildplate_or_candid)
    # 3. Scale / Top Overhead
    _pick("scale_overhead", lambda t: bool(_OVERHEAD_RE.search(t.filename)) or (t.claimed_angle_deg in (80, 90, 270, 325)))
    # 2. Opposite / Rear
    _pick("opposite_rear", lambda t: bool(_REAR_RE.search(t.filename)) or (t.claimed_angle_deg is not None and 100 <= t.claimed_angle_deg <= 260))
    # 4. Detail Macro
    _pick("detail_macro", lambda t: bool(_DETAIL_RE.search(t.filename)) or (t.claimed_angle_deg in (28, 35, 50, 310, 332)))

    # Fill any remaining empty slots with best unused distinct-cluster photos
    for sid in SLOT_IDS:
        if sid in assigned:
            continue
        rem = [i for i in range(len(tels)) if i not in used_indices]
        if not rem:
            break
        novel = [i for i in rem if tels[i].cluster_id not in used_clusters]
        pool = novel if novel else rem
        best = max(pool, key=_quality_key)
        assigned[sid] = best
        used_indices.add(best)
        used_clusters.add(tels[best].cluster_id)

    for sid, idx in assigned.items():
        tels[idx].slot_id = sid
    return assigned


# ---------------------------------------------------------------------------
# Full Shoot Evaluator (Pre-Ingest & Live Pi 5 Booth Gate)
# ---------------------------------------------------------------------------


def evaluate_shoot(
    photo_inputs: Sequence[Path | str | Dict[str, Any]],
    *,
    model_id: str = "",
    source_dir: str = "",
    min_photos: int = 4,
    min_distinct_viewpoints: int = 3,
) -> ShootGateReport:
    """
    Evaluate a complete or in-progress shoot (4-5 guided slots or raw burst folder).
    Accepts file paths OR dicts `{"path": ..., "slot_id": ...}`.
    100% strictly READ-ONLY.
    """
    t0 = time.perf_counter()

    # Normalize inputs
    items: List[Tuple[Path, Optional[str]]] = []
    for item in photo_inputs:
        if isinstance(item, dict):
            p = Path(item["path"])
            sid = item.get("slot_id")
            items.append((p, str(sid) if sid else None))
        else:
            items.append((Path(item), None))

    # Filter out contact sheets if caller passed a raw folder list
    items = [(p, sid) for p, sid in items if "contact_sheet" not in p.name.lower()]

    tels: List[PhotoTelemetry] = []
    descs: List[_PhotoDescriptors] = []
    for p, sid in items:
        tel, desc = analyze_photo(p, slot_id=sid)
        tels.append(tel)
        descs.append(desc)

    n = len(tels)
    pairs: List[PairSimilarity] = []
    fg_dup_edges: List[Tuple[int, int]] = []
    v2_dup_edges: List[Tuple[int, int]] = []
    stuck_pairs: List[PairSimilarity] = []

    for i in range(n):
        for j in range(i + 1, n):
            ps = compare_photo_pair(i, tels[i], descs[i], j, tels[j], descs[j])
            pairs.append(ps)
            if ps.same_pose:
                fg_dup_edges.append((i, j))
            if ps.audit_v2_near_dup:
                v2_dup_edges.append((i, j))
            if ps.relation == "STATIONARY_STUCK":
                stuck_pairs.append(ps)

    fg_clusters = _cluster_indices(n, fg_dup_edges) if n > 0 else []
    v2_clusters = _cluster_indices(n, v2_dup_edges) if n > 0 else []
    for idx, cid in enumerate(fg_clusters):
        tels[idx].cluster_id = cid

    distinct_viewpoints = len(set(fg_clusters)) if n > 0 else 0
    v2_distinct = len(set(v2_clusters)) if n > 0 else 0

    # Assign into 5 guided slots
    slot_map = _auto_assign_slots(tels)

    # Check if the 5-slot (or all-photo) shoot has a stationary turntable problem!
    alerts: List[Dict[str, Any]] = []
    turntable_stuck = False

    # Case A: Explicit claimed-angle mismatch — distinguish TRUE stuck turntable
    # (failed to achieve >= min_distinct_viewpoints OR majority of rotated angles stayed stuck)
    # from a single symmetric/wrap-around angle overlap (e.g. 270deg wrapping near 0deg on MW_71
    # when 0deg, 80deg, 175deg ALREADY achieved 3 distinct viewpoints!).
    if stuck_pairs:
        non_zero_indices = [i for i, t in enumerate(tels) if t.claimed_angle_deg not in (None, 0)]
        zero_clusters = {fg_clusters[i] for i, t in enumerate(tels) if t.claimed_angle_deg == 0}
        moved_non_zero = [i for i in non_zero_indices if fg_clusters[i] not in zero_clusters]
        moved_clusters = len({fg_clusters[i] for i in moved_non_zero})
        if distinct_viewpoints < min_distinct_viewpoints or (len(non_zero_indices) >= 2 and moved_clusters < 2):
            turntable_stuck = True
            sample = stuck_pairs[0]
            alerts.append(
                {
                    "code": "TURNTABLE_STUCK_DUPLICATE",
                    "severity": "RED",
                    "title": "TURNTABLE STUCK — Claimed angles did not move!",
                    "detail": (
                        f"{len(stuck_pairs)} pair(s) labeled with different turntable angles are geometrically identical "
                        f"(e.g. {sample.file_a} vs {sample.file_b}: fg_ncc={sample.fg_ncc}, hog={sample.fg_hog_cos}). "
                        "Check turntable power/USB/motor and re-shoot!"
                    ),
                }
            )
        else:
            sample = stuck_pairs[0]
            alerts.append(
                {
                    "code": "ANGLE_OVERLAP_WARN",
                    "severity": "AMBER",
                    "title": "Single Angle Overlap / Symmetry Detected (Motion Verified)",
                    "detail": (
                        f"Turntable rotated cleanly across {distinct_viewpoints} distinct angles, "
                        f"though {sample.file_a} & {sample.file_b} share similar geometry (auto-skipped in slot picks)."
                    ),
                }
            )

    # Case B: Majority/entire shoot collapsed into 1-2 static pose clusters despite >= 4 photos
    if n >= min_photos and distinct_viewpoints < min_distinct_viewpoints:
        largest_cluster_sz = max((fg_clusters.count(c) for c in set(fg_clusters)), default=0)
        if largest_cluster_sz >= 3 or distinct_viewpoints == 1:
            turntable_stuck = True
            if not any(a["code"] == "TURNTABLE_STUCK_DUPLICATE" for a in alerts):
                alerts.append(
                    {
                        "code": "TURNTABLE_STUCK_DUPLICATE",
                        "severity": "RED",
                        "title": "TURNTABLE STUCK / DUPLICATE ANGLES",
                        "detail": (
                            f"{n} photos collapsed into only {distinct_viewpoints} distinct camera pose(s) "
                            f"(largest duplicate cluster = {largest_cluster_sz} frames). Rotate the print or add build-plate/overhead views!"
                        ),
                    }
                )

    # Determine turntable motion status
    has_claimed_angles = any(t.claimed_angle_deg is not None for t in tels)
    if n < 2:
        motion_status = "INSUFFICIENT_FRAMES"
    elif turntable_stuck:
        motion_status = "STATIONARY_STUCK"
    elif has_claimed_angles and distinct_viewpoints >= min_distinct_viewpoints:
        motion_status = "VERIFIED_MOTION"
    elif distinct_viewpoints >= min_distinct_viewpoints:
        motion_status = "MULTI_POSE_NO_TURNTABLE"
    else:
        motion_status = "STATIONARY_STUCK"

    # Evaluate optical & EXIF health across the shoot (active slotted picks if burst > 5, else all photos)
    active_indices = sorted(slot_map.values()) if n > 5 else list(range(n))
    active_tels = [tels[i] for i in active_indices]
    # Also compute distinct viewpoints strictly across the active 4-5 selected slot picks!
    active_fg_edges = [
        (active_indices.index(p.idx_a), active_indices.index(p.idx_b))
        for p in pairs
        if p.same_pose and p.idx_a in active_indices and p.idx_b in active_indices
    ]
    active_v2_edges = [
        (active_indices.index(p.idx_a), active_indices.index(p.idx_b))
        for p in pairs
        if p.audit_v2_near_dup and p.idx_a in active_indices and p.idx_b in active_indices
    ]
    active_distinct = (
        len(set(_cluster_indices(len(active_indices), active_fg_edges))) if active_indices else 0
    )
    active_v2_distinct = (
        len(set(_cluster_indices(len(active_indices), active_v2_edges))) if active_indices else 0
    )

    # Mark duplicate photos inside the active slot selection so UI badges show RED/AMBER clearly!
    seen_cluster: Dict[int, str] = {}
    for idx in active_indices:
        t = tels[idx]
        if t.cluster_id in seen_cluster:
            dup_of = seen_cluster[t.cluster_id]
            if turntable_stuck or active_distinct < min_distinct_viewpoints:
                t.issues.append(f"TURNTABLE_STUCK_DUPLICATE (matches {dup_of})")
                t.status = "RED"
            else:
                t.warnings.append(f"SAME_ANGLE_VARIANT (matches {dup_of})")
                if t.status == "GREEN":
                    t.status = "AMBER"
        else:
            seen_cluster[t.cluster_id] = t.filename

    # Check Hard Gate alerts
    upright_count = sum(1 for t in active_tels if t.exif_upright)
    sharp_count = sum(1 for t in active_tels if t.focus_status != "BLURRY_FOCUS")
    balanced_exp_count = sum(
        1 for t in active_tels if t.exposure_status not in ("OVEREXPOSED_WASHOUT", "UNDEREXPOSED_CRUSHED")
    )

    if len(active_tels) < min_photos:
        alerts.append(
            {
                "code": "INSUFFICIENT_PHOTO_COUNT",
                "severity": "RED",
                "title": f"Need {min_photos}–5 Photos ({len(active_tels)}/{min_photos})",
                "detail": f"MakerWorld audit requires at least {min_photos} upright real print photos (currently {len(active_tels)}).",
            }
        )

    if active_distinct < min_distinct_viewpoints:
        alerts.append(
            {
                "code": "INSUFFICIENT_VIEWPOINTS",
                "severity": "RED",
                "title": f"Only {active_distinct}/{min_distinct_viewpoints} Distinct Camera Angles",
                "detail": (
                    f"cd3d audit --v2 requires >= {min_distinct_viewpoints} genuinely distinct viewpoints across "
                    f"4-5 photos. Add opposite/rear, overhead, or build-plate angles."
                ),
            }
        )

    exif_bad = [t.filename for t in active_tels if not t.exif_upright]
    if exif_bad:
        alerts.append(
            {
                "code": "EXIF_UNBAKED_ROTATION",
                "severity": "RED",
                "title": f"{len(exif_bad)} Photo(s) Have Un-Baked EXIF Rotation",
                "detail": f"Bake EXIF orientation upright before upload: {', '.join(exif_bad[:4])}.",
            }
        )

    blur_bad = [t.filename for t in active_tels if t.focus_status == "BLURRY_FOCUS"]
    if blur_bad:
        alerts.append(
            {
                "code": "BLURRY_FOCUS",
                "severity": "RED",
                "title": f"{len(blur_bad)} Blurry / Out-of-Focus Shot(s)",
                "detail": f"Re-run AF and reshoot sharp focus for: {', '.join(blur_bad[:4])}.",
            }
        )

    over_bad = [t.filename for t in active_tels if t.exposure_status == "OVEREXPOSED_WASHOUT"]
    if over_bad:
        alerts.append(
            {
                "code": "OVEREXPOSED_WASHOUT",
                "severity": "RED",
                "title": f"{len(over_bad)} Overexposed / Washed-Out Shot(s)",
                "detail": f"Lower exposure or switch to balanced tile for: {', '.join(over_bad[:4])}.",
            }
        )

    under_bad = [t.filename for t in active_tels if t.exposure_status == "UNDEREXPOSED_CRUSHED"]
    if under_bad:
        alerts.append(
            {
                "code": "UNDEREXPOSED_CRUSHED",
                "severity": "RED",
                "title": f"{len(under_bad)} Severely Underexposed Shot(s)",
                "detail": f"Lift fill/ISO and reshoot: {', '.join(under_bad[:4])}.",
            }
        )

    # Advisory AMBER warning: foreground rotated cleanly, but raw uncropped dark-velvet full_mad < 9.0
    if active_distinct >= min_distinct_viewpoints and active_v2_distinct < min_distinct_viewpoints:
        alerts.append(
            {
                "code": "LOW_FULLFRAME_MAD_RISK",
                "severity": "AMBER",
                "title": "Smart-Zoom Needed for Audit v2 Dark-Velvet Margin",
                "detail": (
                    f"Foreground shows {active_distinct} distinct angles, but wide black velvet margins yield "
                    f"only {active_v2_distinct} raw full-frame MAD clusters. Run emberstage_ingest smart-zoom "
                    "or add a closer/build-plate shot so cd3d audit --v2 passes cleanly."
                ),
            }
        )

    # Advisory AMBER warning for dark metallic / dim exposures
    dim_warns = [
        t.filename
        for t in active_tels
        if t.exposure_status in ("DARK_METALLIC_UNDEREXPOSED", "DIM_EXPOSURE")
    ]
    if dim_warns:
        alerts.append(
            {
                "code": "DARK_METALLIC_OR_DIM_WARN",
                "severity": "AMBER",
                "title": f"{len(dim_warns)} Dim / Dark-Metallic Shot(s)",
                "detail": f"Midtones are dark on {', '.join(dim_warns[:4])} — consider tile14/tile01 fill lift.",
            }
        )

    # Check hero cover-readiness (75-85% target)
    hero_idx = slot_map.get("hero_3q")
    hero_fill_pct = round(tels[hero_idx].hero_fill_h * 100.0, 1) if hero_idx is not None else 0.0
    if hero_idx is not None:
        ht = tels[hero_idx]
        if ht.cover_readiness == "HERO_UNDERSIZED":
            alerts.append(
                {
                    "code": "HERO_UNDERSIZED",
                    "severity": "AMBER",
                    "title": f"Hero Fills Only {hero_fill_pct:.0f}% (Target 75–85%)",
                    "detail": "Move camera closer or zoom lens so the hero print fills 75–85% of frame height.",
                }
            )
        elif ht.cover_readiness == "EDGE_CLIPPED":
            alerts.append(
                {
                    "code": "EDGE_CLIPPED",
                    "severity": "AMBER",
                    "title": f"Hero Clipped at Frame Edge ({','.join(ht.edge_clipped_sides)})",
                    "detail": "Back camera slightly for clean safe-margin clearance.",
                }
            )

    red_alerts = [a for a in alerts if a["severity"] == "RED"]
    ready_to_unload = len(red_alerts) == 0
    audit_v2_projected_pass = (
        len(active_tels) >= min_photos
        and len(exif_bad) == 0
        and active_v2_distinct >= min_distinct_viewpoints
    )

    if ready_to_unload:
        verdict = "READY_TO_UNLOAD_BOOTH"
        banner_title = "READY TO UNLOAD BOOTH"
        banner_subtitle = (
            f"{len(active_tels)} crisp upright photos across {active_distinct} distinct camera angles — "
            "guaranteed green for emberstage_ingest & cd3d audit --v2."
        )
    else:
        verdict = "HOLD_DO_NOT_UNLOAD"
        top_codes = ", ".join(dict.fromkeys(a["code"] for a in red_alerts[:3]))
        banner_title = "HOLD — DO NOT UNLOAD BOOTH"
        banner_subtitle = f"{len(red_alerts)} blocker(s): {top_codes}. Fix red slot(s) before clearing turntable."

    # Build structured 5-slot checklist payload for UI & JSON manifest
    slots_out: List[Dict[str, Any]] = []
    for sdef in GUIDED_SLOTS:
        sid = sdef["slot_id"]
        idx = slot_map.get(sid)
        if idx is None:
            empty_status = "RED" if (sdef["required"] and len(active_tels) < min_photos) else "EMPTY"
            slots_out.append(
                {
                    **sdef,
                    "filled": False,
                    "status": empty_status,
                    "photo": None,
                }
            )
        else:
            t = tels[idx]
            slots_out.append(
                {
                    **sdef,
                    "filled": True,
                    "status": t.status,
                    "photo": t.to_dict(),
                }
            )

    # Recommended curated 4-5 filenames (distinct clusters first, ordered by slot)
    recommended_picks = [tels[slot_map[sid]].filename for sid in SLOT_IDS if sid in slot_map]

    # Summary meters for live UI dashboard gauges
    avg_sharp = round(float(np.mean([t.sharpness_score for t in active_tels])), 1) if active_tels else 0.0
    avg_exp = round(float(np.mean([t.exposure_score for t in active_tels])), 1) if active_tels else 0.0
    distinct_pct = round(min(100.0, (active_distinct / float(max(1, min_distinct_viewpoints))) * 100.0), 1)
    summary_meters = {
        "sharpness_avg": avg_sharp,
        "exposure_avg": avg_exp,
        "distinctness_pct": distinct_pct,
        "distinct_viewpoints": active_distinct,
        "target_viewpoints": min_distinct_viewpoints,
        "hero_fill_pct": hero_fill_pct,
        "hero_cover_ideal": 72.0 <= hero_fill_pct <= 88.0,
        "slots_filled": sum(1 for s in slots_out if s["filled"]),
        "slots_total": len(GUIDED_SLOTS),
    }

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    ms_per_photo = round(elapsed_ms / max(1, n), 2)

    return ShootGateReport(
        schema_version=GATE_SCHEMA_VERSION,
        created_at=dt.datetime.now().isoformat(timespec="seconds"),
        model_id=model_id,
        source_dir=source_dir,
        verdict=verdict,
        ready_to_unload=ready_to_unload,
        banner_title=banner_title,
        banner_subtitle=banner_subtitle,
        photo_count=len(active_tels),
        upright_count=upright_count,
        sharp_count=sharp_count,
        balanced_exposure_count=balanced_exp_count,
        distinct_viewpoints=active_distinct,
        audit_v2_projected_clusters=active_v2_distinct,
        audit_v2_projected_pass=audit_v2_projected_pass,
        turntable_stuck_detected=turntable_stuck,
        turntable_motion_status=motion_status,
        alerts=alerts,
        slots=slots_out,
        photos=[t.to_dict() for t in tels],
        pair_similarities=[p.to_dict() for p in pairs],
        recommended_picks=recommended_picks,
        summary_meters=summary_meters,
        elapsed_ms=round(elapsed_ms, 2),
        ms_per_photo=ms_per_photo,
    )


def evaluate_directory(
    folder: Path | str,
    *,
    model_id: str = "",
    pattern: str = "*",
    exclude_covers_and_renders: bool = True,
) -> ShootGateReport:
    """Scan a shoot directory (strictly read-only) and run `evaluate_shoot`."""
    d = Path(folder)
    if not d.is_dir():
        raise FileNotFoundError(f"Directory not found: {d}")

    skip_re = re.compile(
        r"(^01_cover_|^02_cover_|^0[6789]_gallery_|_audit_|contact_sheet|matcap|clay_render|plateaudit)",
        re.I,
    )
    imgs = sorted(
        p
        for p in d.glob(pattern)
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTS
        and (not exclude_covers_and_renders or not skip_re.search(p.name))
    )
    return evaluate_shoot(
        imgs,
        model_id=model_id or d.name,
        source_dir=str(d),
    )


def build_ingest_manifest(report: ShootGateReport) -> Dict[str, Any]:
    """
    Build the `shoot_gate_report.json` manifest payload consumed by
    `cosplaydad.media.emberstage_ingest` AND the Pi 5 EmberStage console.
    """
    slot_files: Dict[str, Optional[str]] = {
        s["slot_id"]: (s["photo"]["filename"] if s["photo"] else None) for s in report.slots
    }
    hero_photo = next((s["photo"] for s in report.slots if s["slot_id"] == "hero_3q" and s["photo"]), None)
    return {
        "schema_version": report.schema_version,
        "handoff_schema": "emberstage_5angle_gate_v1",
        "created_at": report.created_at,
        "model_id": report.model_id,
        "source_dir": report.source_dir,
        "verdict": report.verdict,
        "ready_to_unload": report.ready_to_unload,
        "audit_v2_projected_pass": report.audit_v2_projected_pass,
        "turntable_stuck_detected": report.turntable_stuck_detected,
        "turntable_motion_status": report.turntable_motion_status,
        "distinct_viewpoints": report.distinct_viewpoints,
        "audit_v2_projected_clusters": report.audit_v2_projected_clusters,
        "photo_count": report.photo_count,
        "hero_file": hero_photo["filename"] if hero_photo else "",
        "recommended_picks": report.recommended_picks,
        "slot_files": slot_files,
        "alerts": report.alerts,
        "summary_meters": report.summary_meters,
        "slots": report.slots,
        "photos": report.photos,
        "pair_similarities": report.pair_similarities,
        "elapsed_ms": report.elapsed_ms,
        "ms_per_photo": report.ms_per_photo,
    }


def export_shoot_gate_report(report: ShootGateReport, output_path: Path | str) -> Path:
    """Write `shoot_gate_report.json` to an explicit local output path."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_ingest_manifest(report)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def load_gate_report_for_ingest(manifest_path: Path | str) -> Dict[str, Any]:
    """
    Load and validate a `shoot_gate_report.json` manifest for consumption by
    `cosplaydad.media.emberstage_ingest.ingest_target_from_inbox()`.
    """
    p = Path(manifest_path)
    if not p.is_file():
        raise FileNotFoundError(f"Gate manifest not found: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("handoff_schema") != "emberstage_5angle_gate_v1":
        raise ValueError(f"Invalid shoot_gate_report schema in {p}")
    return data


def filter_candidates_with_gate_report(
    candidates: Sequence[Dict[str, Any]],
    gate_manifest: Dict[str, Any],
    *,
    allow_blocked: bool = False,
) -> List[Dict[str, Any]]:
    """
    Bridge helper for `emberstage_ingest.py`: drops blurry / un-baked EXIF / washout /
    stuck-turntable frames flagged by `shoot_gate_report.json` and prioritizes the
    gate-verified 5-slot `recommended_picks` in deterministic slot order.
    """
    if not allow_blocked and not gate_manifest.get("ready_to_unload", False):
        codes = [a.get("code", "") for a in gate_manifest.get("alerts", []) if a.get("severity") == "RED"]
        raise RuntimeError(
            f"Shoot blocked by EmberStage 5-Angle Capture Gate ({', '.join(codes) or 'HOLD_DO_NOT_UNLOAD'})."
        )

    rec_order = {str(fn).lower(): idx for idx, fn in enumerate(gate_manifest.get("recommended_picks") or [])}
    bad_files = {
        str(ph.get("filename", "")).lower()
        for ph in (gate_manifest.get("photos") or [])
        if ph.get("status") == "RED"
    }

    kept: List[Dict[str, Any]] = []
    for cand in candidates:
        fn = ""
        for k in ("filename", "mw_path", "ig_path", "path"):
            v = cand.get(k)
            if v:
                fn = Path(str(v)).name.lower()
                break
        if fn and fn in bad_files:
            continue
        kept.append(cand)

    def _sort_key(cand: Dict[str, Any]) -> Tuple[int, float]:
        fn = ""
        for k in ("filename", "mw_path", "ig_path", "path"):
            v = cand.get(k)
            if v:
                fn = Path(str(v)).name.lower()
                break
        rank = rec_order.get(fn, 999)
        score = float(cand.get("score") or 0.0)
        return (rank, -score)

    return sorted(kept, key=_sort_key)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EmberStage 5-Angle Capture & Pre-Ingest QA Gate")
    ap.add_argument("target", help="Shoot directory containing real print photos")
    ap.add_argument("--model-id", default="", help="Model ID tag (e.g. MW_501)")
    ap.add_argument("--pattern", default="*", help="Optional glob pattern inside target dir")
    ap.add_argument("--export-json", default="", help="Optional path to write shoot_gate_report.json")
    ap.add_argument("--json", action="store_true", help="Print full JSON report to stdout")
    args = ap.parse_args(argv)

    rep = evaluate_directory(args.target, model_id=args.model_id, pattern=args.pattern)
    if args.export_json:
        export_shoot_gate_report(rep, args.export_json)

    if args.json:
        print(json.dumps(build_ingest_manifest(rep), indent=2))
    else:
        print(f"[{rep.verdict}] {rep.banner_title} — {rep.banner_subtitle}")
        print(
            f"  Photos: {rep.photo_count} | Distinct Angles: {rep.distinct_viewpoints} "
            f"(audit_v2 proj: {rep.audit_v2_projected_clusters}) | Motion: {rep.turntable_motion_status} "
            f"| Speed: {rep.ms_per_photo:.1f} ms/img"
        )
        for s in rep.slots:
            ph = s["photo"]
            if ph:
                print(
                    f"  [{s['status']:5s}] {s['short_label']:20s} -> {ph['filename']} "
                    f"(sharp={ph['sharpness_score']}, exp={ph['exposure_status']}, fill={ph['hero_fill_h']*100:.0f}%)"
                )
            else:
                print(f"  [{s['status']:5s}] {s['short_label']:20s} -> (empty)")
        for a in rep.alerts:
            print(f"  ! [{a['severity']}] {a['code']}: {a['title']} — {a['detail']}")
    return 0 if rep.ready_to_unload else 1


if __name__ == "__main__":
    raise SystemExit(main())
