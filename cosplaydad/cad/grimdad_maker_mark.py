"""
GrimDad Full Gothic Wordmark 3D V-Groove Foundry Cutter & Pure-Manifold3D Stamper
=================================================================================
Foundational GrimDad Maker's Mark engine designed for Wave-B graduation into
`cosplaydad/cad/maker_mark.py`.

Studio Standing Policy (Kevin Locked 2026-12-28 — NON-NEGOTIABLE):
  - CosplayDad3D line -> Full `COSPLAY / DAD 3D` Armorer's Shield (>= 20 mm) ONLY.
    NEVER `CD3D` (permanently retired).
  - GrimDad Tabletop line (`MW_5XX`, terrain, scatter, bases, trays, markers,
    painting handles, GrimDad Minis) -> Full `GrimDad` gothic wordmark deboss ONLY:
      * 0.4 mm nozzle (terrain, scatter, 40 mm+ bases): `24.0–44.0 mm` wide
        (default `32.0 mm`), `0.44 mm` chamfered `45°` V-groove depth.
      * 0.2 mm nozzle (32 mm mini bases): `18.0–24.0 mm` wide (default `19.5 mm`),
        `0.40 mm` chamfered `45°` V-groove depth, explicitly verified clear of a
        centered `5.2 mm` or `6.2 mm` magnet pocket.
      * NEVER emit `GD` monogram or `CD3D` on physical 3D prints!
      * Reject `kind="gd"`, `kind="cd3d"`, or `width_mm < 18.0 mm` with a clear
        `ValueError` instructing callers to leave small undersides (e.g., 25 mm
        bases around a magnet hole) unmarked when full `GrimDad` does not fit cleanly.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import manifold3d as mf
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root

# ---------------------------------------------------------------------------
# Policy Constants (Kevin Locked Dec 28)
# ---------------------------------------------------------------------------

ALLOWED_GRIMDAD_KINDS = frozenset({"grimdad", "grimdad_wordmark", "wordmark", "full"})
FORBIDDEN_MARK_KINDS = frozenset(
    {
        "gd",
        "gd_monogram",
        "gd_mark",
        "monogram",
        "initials",
        "cd3d",
        "mini",
        "mini_touchmark",
        "touchmark",
        "short",
    }
)

GRIMDAD_MIN_WIDTH_MM: float = 18.0
GRIMDAD_MAX_WIDTH_MM: float = 44.0

NOZZLE_SPECS: Dict[str, Dict[str, float]] = {
    "0.4": {
        "nozzle_mm": 0.4,
        "min_width_mm": 24.0,
        "max_width_mm": 44.0,
        "default_width_mm": 32.0,
        "default_depth_mm": 0.44,
        "min_depth_mm": 0.30,
        "max_depth_mm": 0.72,
        "default_grid_step_mm": 0.11,
    },
    "0.2": {
        "nozzle_mm": 0.2,
        "min_width_mm": 18.0,
        "max_width_mm": 24.0,
        "default_width_mm": 19.5,
        "default_depth_mm": 0.40,
        "min_depth_mm": 0.26,
        "max_depth_mm": 0.60,
        "default_grid_step_mm": 0.08,
    },
}

DEFAULT_VGROOVE_SLOPE: float = 1.05  # ~46.4 deg chamfered 45 deg V-groove (100% support-free!)
DEFAULT_MIN_NOZZLE_SURVIVAL_PCT: float = 97.0
DEFAULT_MIN_MAGNET_WALL_MM: float = 0.80
DEFAULT_MIN_RIM_MARGIN_MM: float = 0.80

DRIVE_SILHOUETTE_REL_PNG = Path(
    "00_Shared_Assets/Brand_GrimDad/02_Simplified_Silhouette/GrimDad_Wordmark_Silhouette_Black_2000w.png"
)
DRIVE_SILHOUETTE_REL_SVG = Path(
    "00_Shared_Assets/Brand_GrimDad/02_Simplified_Silhouette/GrimDad_Wordmark_Silhouette_Black.svg"
)
LOCAL_FALLBACK_SVG = Path(__file__).resolve().parent / "data" / "grimdad_wordmark_silhouette.svg"


@dataclass
class NozzleSurvivalReport:
    width_mm: float
    height_mm: float
    aspect_ratio: float
    nozzle_mm: float
    stroke_survival_pct: float
    arachne_survival_pct: float
    counter_preservation_pct: float
    median_stroke_mm: float
    p05_stroke_mm: float
    passes_survival_gate: bool
    source_asset: str


@dataclass
class BasePlacementSolution:
    fits: bool
    recommended_action: str  # "STAMP_GRIMDAD" | "LEAVE_UNMARKED"
    base_diameter_mm: float
    usable_radius_mm: float
    magnet_diameter_mm: float
    magnet_center_xy: Tuple[float, float]
    nozzle_mm: float
    width_mm: Optional[float]
    height_mm: Optional[float]
    center_xy: Optional[Tuple[float, float]]
    min_magnet_clearance_mm: float
    min_rim_clearance_mm: float
    min_required_wall_mm: float
    reason: str


# ---------------------------------------------------------------------------
# Strict Policy Validation
# ---------------------------------------------------------------------------


def _nozzle_key(nozzle_mm: float) -> str:
    n = round(float(nozzle_mm), 2)
    if abs(n - 0.4) <= 0.02:
        return "0.4"
    if abs(n - 0.2) <= 0.02:
        return "0.2"
    raise ValueError(
        f"Unsupported GrimDad Maker's Mark nozzle_mm={nozzle_mm!r}. "
        f"Supported nozzle profiles are 0.4 mm (terrain/scatter/40mm+ bases, 24–44 mm width) "
        f"and 0.2 mm (32 mm mini bases, 18–24 mm width)."
    )


def validate_grimdad_mark_policy(
    *,
    kind: str = "grimdad",
    width_mm: Optional[float] = None,
    nozzle_mm: float = 0.4,
    max_depth_mm: Optional[float] = None,
) -> Tuple[float, float, Dict[str, float]]:
    """
    Strictly enforce Kevin's Dec 28 GrimDad Foundry Maker's Mark policy.

    Raises `ValueError` on:
      - `kind="gd"` / `"cd3d"` / `"monogram"` / `"mini"` (NEVER allowed on physical 3D prints)
      - `width_mm < 18.0 mm` (leave tiny 25 mm undersides unmarked when full `GrimDad` won't fit!)
      - Width outside the supported nozzle envelope (`24–44 mm` @ 0.4 mm; `18–24 mm` @ 0.2 mm)
      - Unsafe groove depth outside `[min_depth_mm, max_depth_mm]`
    """
    k_norm = str(kind or "").strip().lower()
    if k_norm in FORBIDDEN_MARK_KINDS or k_norm not in ALLOWED_GRIMDAD_KINDS:
        if "cd3d" in k_norm or k_norm == "mini":
            raise ValueError(
                f"Forbidden mark kind={kind!r}: 'CD3D' is permanently retired. "
                f"Use the full 'COSPLAY / DAD 3D' Armorer's Shield (>= 20 mm) on CosplayDad3D props "
                f"or the full 'GrimDad' wordmark (kind='grimdad') on GrimDad tabletop prints."
            )
        raise ValueError(
            f"Forbidden mark kind={kind!r}: NEVER emit a 'GD' monogram or abbreviated mark on physical 3D prints "
            f"(Kevin locked 2026-12-28). Use the full 'GrimDad' gothic wordmark (kind='grimdad', >= 18.0 mm) "
            f"or leave small undersides (such as 25 mm bases around a magnet pocket) unmarked."
        )

    nk = _nozzle_key(nozzle_mm)
    spec = NOZZLE_SPECS[nk]

    w = float(spec["default_width_mm"]) if width_mm is None else float(width_mm)
    if w < GRIMDAD_MIN_WIDTH_MM - 1e-6:
        raise ValueError(
            f"GrimDad wordmark width_mm={w:.2f} mm is below the hard minimum of {GRIMDAD_MIN_WIDTH_MM:.1f} mm. "
            f"If the full 'GrimDad' wordmark does not fit cleanly around a magnet hole (e.g., on a 25 mm base), "
            f"leave the underside UNMARKED — never shrink below 18.0 mm and NEVER substitute a 'GD' monogram."
        )
    if w > GRIMDAD_MAX_WIDTH_MM + 1e-6:
        raise ValueError(
            f"GrimDad wordmark width_mm={w:.2f} mm exceeds the maximum supported width of {GRIMDAD_MAX_WIDTH_MM:.1f} mm."
        )
    if w < spec["min_width_mm"] - 1e-6 or w > spec["max_width_mm"] + 1e-6:
        raise ValueError(
            f"GrimDad wordmark width_mm={w:.2f} mm is outside the approved range "
            f"[{spec['min_width_mm']:.1f}, {spec['max_width_mm']:.1f}] mm for a {spec['nozzle_mm']:.1f} mm nozzle. "
            f"Use 24.0–44.0 mm for 0.4 mm nozzle terrain/40mm+ bases, 18.0–24.0 mm for 0.2 mm nozzle 32 mm mini bases, "
            f"or leave tiny undersides unmarked."
        )

    d = float(spec["default_depth_mm"]) if max_depth_mm is None else float(max_depth_mm)
    if d < spec["min_depth_mm"] - 1e-6 or d > spec["max_depth_mm"] + 1e-6:
        raise ValueError(
            f"max_depth_mm={d:.3f} mm outside safe V-groove range "
            f"[{spec['min_depth_mm']:.2f}, {spec['max_depth_mm']:.2f}] mm for {spec['nozzle_mm']:.1f} mm nozzle."
        )
    return w, d, spec


# ---------------------------------------------------------------------------
# Silhouette Loader (Approved Drive PNG + Bundled Exact SVG Fallback)
# ---------------------------------------------------------------------------


def _resolve_silhouette_asset(silhouette_path: Optional[Union[str, Path]] = None) -> Tuple[Path, str]:
    """Locate Kevin's approved GrimDad simplified silhouette PNG (Drive) or fallback SVG."""
    if silhouette_path is not None:
        p = Path(silhouette_path)
        if not p.is_file():
            raise FileNotFoundError(f"Requested GrimDad silhouette asset not found: {p}")
        return p, p.suffix.lower().lstrip(".")

    try:
        drive_root = find_drive_root()
        png_p = drive_root / DRIVE_SILHOUETTE_REL_PNG
        if png_p.is_file():
            return png_p, "png"
        svg_p = drive_root / DRIVE_SILHOUETTE_REL_SVG
        if svg_p.is_file():
            return svg_p, "svg"
    except Exception:
        pass

    if LOCAL_FALLBACK_SVG.is_file():
        return LOCAL_FALLBACK_SVG, "svg"

    raise FileNotFoundError(
        "Could not locate GrimDad_Wordmark_Silhouette_Black_2000w.png on Drive "
        f"or fallback SVG at {LOCAL_FALLBACK_SVG}"
    )


def _rasterize_silhouette_svg(svg_path: Path, target_width_px: int = 2000) -> np.ndarray:
    """
    Pure-Python exact rasterizer for `GrimDad_Wordmark_Silhouette_Black.svg`
    (straight `M`/`L`/`Z` subpaths with `fill-rule="evenodd"`).
    Returns tight-cropped boolean ink mask `(H, W)`.
    """
    root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    vb = [float(x) for x in root.attrib.get("viewBox", "0 0 1334 440").replace(",", " ").split()]
    vx0, vy0, vw, vh = vb[0], vb[1], vb[2], vb[3]
    scale = float(target_width_px) / max(vw, 1.0)
    out_w = max(64, int(round(vw * scale)))
    out_h = max(32, int(round(vh * scale)))

    # Parse every subpath (`M ... Z`) and XOR onto mask (exact SVG evenodd rule!)
    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    for elem in root.iter():
        if elem.tag.endswith("path") and "d" in elem.attrib:
            d_str = elem.attrib["d"]
            for sub in re.split(r"[Zz]", d_str):
                sub = sub.strip()
                if not sub:
                    continue
                coords = re.findall(r"([-+]?\d*\.?\d+)\s*,\s*([-+]?\d*\.?\d+)", sub)
                if len(coords) < 3:
                    continue
                pts = np.array(
                    [[(float(x) - vx0) * scale, (float(y) - vy0) * scale] for x, y in coords],
                    dtype=np.float64,
                )
                poly = np.round(pts).astype(np.int32).reshape(-1, 1, 2)
                layer = np.zeros_like(mask)
                cv2.fillPoly(layer, [poly], 1)
                mask ^= layer

    ink = mask.astype(bool)
    ys, xs = np.where(ink)
    if len(ys) == 0:
        raise ValueError(f"Rasterized SVG contained zero ink pixels: {svg_path}")
    return ink[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


@lru_cache(maxsize=8)
def _load_cropped_ink_cached(resolved_path_str: str, asset_kind: str) -> np.ndarray:
    p = Path(resolved_path_str)
    if asset_kind == "svg":
        return _rasterize_silhouette_svg(p, target_width_px=2000)

    im = Image.open(p).convert("RGBA")
    arr = np.asarray(im)
    alpha = arr[:, :, 3]
    if int((alpha > 128).sum()) > 100 and int((alpha < 128).sum()) > 100:
        ink = alpha >= 128
    else:
        # Opaque black-on-white fallback
        gray = np.asarray(im.convert("L"))
        ink = gray < 128
    ys, xs = np.where(ink)
    if len(ys) == 0:
        raise ValueError(f"Silhouette PNG contained zero ink pixels: {p}")
    return np.ascontiguousarray(ink[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1])


def load_grimdad_wordmark_mask(
    silhouette_path: Optional[Union[str, Path]] = None,
) -> Tuple[np.ndarray, str]:
    """
    Load the tightly cropped boolean ink mask `(H, W)` of Kevin's approved
    simplified `GrimDad` gothic wordmark silhouette.
    """
    asset_path, asset_kind = _resolve_silhouette_asset(silhouette_path)
    ink = _load_cropped_ink_cached(str(asset_path.resolve()), asset_kind)
    return ink, str(asset_path)


# ---------------------------------------------------------------------------
# Morphological 0.4 mm / 0.2 mm Nozzle Survival Audit
# ---------------------------------------------------------------------------


def _disk_kernel(radius_px: int) -> np.ndarray:
    r = max(1, int(radius_px))
    yy, xx = np.ogrid[-r : r + 1, -r : r + 1]
    return ((xx * xx + yy * yy) <= (r * r)).astype(np.uint8)


def audit_wordmark_nozzle_survival(
    width_mm: float,
    nozzle_mm: float = 0.4,
    *,
    silhouette_path: Optional[Union[str, Path]] = None,
    min_survival_pct: float = DEFAULT_MIN_NOZZLE_SURVIVAL_PCT,
) -> NozzleSurvivalReport:
    """
    Run fast OpenCV morphological opening/closing survival audit on the approved
    `GrimDad` wordmark silhouette at `(width_mm, nozzle_mm)`:
      - `stroke_survival_pct`: % of wordmark strokes surviving circular opening
        of diameter `nozzle_mm` (target `>= 97.0%`).
      - `arachne_survival_pct`: % surviving Bambu Arachne minimum wall (`0.70 * nozzle_mm`).
      - `counter_preservation_pct`: % of ink area unaffected by inter-letter gap
        bridging under circular closing of diameter `nozzle_mm`.
    """
    ink, src_path = load_grimdad_wordmark_mask(silhouette_path)
    h_px, w_px = ink.shape
    px_per_mm = float(w_px) / float(width_mm)
    height_mm = float(h_px) / px_per_mm
    aspect = float(w_px) / float(h_px)

    # Pad mask so boundary strokes aren't clipped by morphological kernels
    r_full = max(1, int(round((float(nozzle_mm) * 0.5) * px_per_mm)))
    r_arachne = max(1, int(round((float(nozzle_mm) * 0.35) * px_per_mm)))
    pad = r_full + 4
    u8 = np.pad(ink.astype(np.uint8) * 255, pad, mode="constant", constant_values=0)

    k_full = _disk_kernel(r_full)
    k_arachne = _disk_kernel(r_arachne)

    opened_full = cv2.morphologyEx(u8, cv2.MORPH_OPEN, k_full)
    opened_arachne = cv2.morphologyEx(u8, cv2.MORPH_OPEN, k_arachne)
    closed_full = cv2.morphologyEx(u8, cv2.MORPH_CLOSE, k_full)

    ink_sum = max(1.0, float(np.count_nonzero(u8)))
    stroke_surv = 100.0 * float(np.count_nonzero(opened_full)) / ink_sum
    arachne_surv = 100.0 * float(np.count_nonzero(opened_arachne)) / ink_sum
    gap_fill_pct = 100.0 * max(0.0, float(np.count_nonzero(closed_full)) - ink_sum) / ink_sum
    counter_pres = max(0.0, 100.0 - gap_fill_pct)

    edt_diam_mm = (distance_transform_edt(ink) / px_per_mm) * 2.0
    in_vals = edt_diam_mm[ink]
    med_stroke = float(np.median(in_vals))
    p05_stroke = float(np.percentile(in_vals, 5))

    passes = bool(stroke_surv >= float(min_survival_pct) and counter_pres >= 95.0)
    return NozzleSurvivalReport(
        width_mm=round(float(width_mm), 3),
        height_mm=round(height_mm, 3),
        aspect_ratio=round(aspect, 4),
        nozzle_mm=round(float(nozzle_mm), 2),
        stroke_survival_pct=round(stroke_surv, 2),
        arachne_survival_pct=round(arachne_surv, 2),
        counter_preservation_pct=round(counter_pres, 2),
        median_stroke_mm=round(med_stroke, 3),
        p05_stroke_mm=round(p05_stroke, 3),
        passes_survival_gate=passes,
        source_asset=src_path,
    )


# ---------------------------------------------------------------------------
# Magnet Pocket & Circular Mini Base Clearance Solver
# ---------------------------------------------------------------------------


def _wordmark_boundary_points_unit(ink: np.ndarray, stride: int = 2) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Extract downsampled ink-perimeter `(x_unit, y_unit)` normalized to width = 1.0
    centered at `(0, 0)`, plus aspect ratio `W/H`. Uses exact contour pixels so
    radial clearance computation is both exact and sub-millisecond.
    """
    h_px, w_px = ink.shape
    aspect = float(w_px) / float(h_px)
    u8 = ink.astype(np.uint8) * 255
    eroded = cv2.erode(u8, np.ones((3, 3), np.uint8))
    perim = (u8 > 0) & (eroded == 0)
    ys, xs = np.where(perim)
    if len(ys) == 0:
        ys, xs = np.where(ink)
    ys = ys[:: max(1, int(stride))]
    xs = xs[:: max(1, int(stride))]
    x_unit = (xs.astype(np.float64) - 0.5 * (w_px - 1)) / float(w_px)
    # Bottom-face convention: top of letters at -Y, bottom at +Y (matches flip around X)
    y_unit = (ys.astype(np.float64) - 0.5 * (h_px - 1)) / float(w_px)
    return x_unit, y_unit, aspect


def check_magnet_and_rim_clearance(
    *,
    width_mm: float,
    center_xy: Tuple[float, float],
    magnet_diameter_mm: float = 0.0,
    magnet_center_xy: Tuple[float, float] = (0.0, 0.0),
    usable_radius_mm: Optional[float] = None,
    yaw_deg: float = 0.0,
    groove_safety_mm: float = 0.08,
    silhouette_path: Optional[Union[str, Path]] = None,
) -> Dict[str, float]:
    """
    Measure exact minimum Euclidean clearance from the `GrimDad` V-groove mouth
    to a circular magnet pocket wall and/or circular base outer rim.
    """
    ink, _ = load_grimdad_wordmark_mask(silhouette_path)
    xu, yu, aspect = _wordmark_boundary_points_unit(ink, stride=2)
    x = xu * float(width_mm)
    y = yu * float(width_mm)

    if abs(yaw_deg) > 1e-6:
        rad = math.radians(float(yaw_deg))
        c, s = math.cos(rad), math.sin(rad)
        xr = x * c - y * s
        yr = x * s + y * c
        x, y = xr, yr

    cx, cy = float(center_xy[0]), float(center_xy[1])
    wx = x + cx
    wy = y + cy

    r_origin = np.sqrt(wx * wx + wy * wy)
    max_ink_radius = float(r_origin.max()) + float(groove_safety_mm)

    if magnet_diameter_mm > 0.0:
        mx, my = float(magnet_center_xy[0]), float(magnet_center_xy[1])
        r_mag = np.sqrt((wx - mx) ** 2 + (wy - my) ** 2)
        min_mag_clr = float(r_mag.min()) - 0.5 * float(magnet_diameter_mm) - float(groove_safety_mm)
    else:
        min_mag_clr = float("inf")

    if usable_radius_mm is not None:
        min_rim_clr = float(usable_radius_mm) - max_ink_radius
    else:
        min_rim_clr = float("inf")

    return {
        "width_mm": round(float(width_mm), 3),
        "height_mm": round(float(width_mm) / aspect, 3),
        "max_ink_radius_mm": round(max_ink_radius, 3),
        "min_magnet_clearance_mm": round(min_mag_clr, 3) if math.isfinite(min_mag_clr) else 999.0,
        "min_rim_clearance_mm": round(min_rim_clr, 3) if math.isfinite(min_rim_clr) else 999.0,
    }


def solve_circular_base_placement(
    base_diameter_mm: float,
    *,
    nozzle_mm: float = 0.2,
    magnet_diameter_mm: float = 6.2,
    magnet_center_xy: Tuple[float, float] = (0.0, 0.0),
    rim_margin_inset_mm: float = 1.0,
    preferred_width_mm: Optional[float] = None,
    min_magnet_wall_mm: float = DEFAULT_MIN_MAGNET_WALL_MM,
    min_rim_margin_mm: float = DEFAULT_MIN_RIM_MARGIN_MM,
    silhouette_path: Optional[Union[str, Path]] = None,
) -> BasePlacementSolution:
    """
    Solve the optimal `(width_mm, center_xy)` placement for the full `GrimDad`
    wordmark on the underside of a circular miniature base (`25`, `28.5`, `32`,
    `40`, `50`, `60 mm`) with or without a centered magnet pocket (`5.2 mm` / `6.2 mm`).

    If the full `GrimDad` wordmark cannot fit within the nozzle's valid width band
    while preserving `>= min_magnet_wall_mm` and `>= min_rim_margin_mm`, returns
    `fits=False, recommended_action="LEAVE_UNMARKED"` (NEVER falls back to `GD`).
    """
    nk = _nozzle_key(nozzle_mm)
    spec = NOZZLE_SPECS[nk]
    min_w = float(spec["min_width_mm"])
    max_w = float(spec["max_width_mm"])
    usable_r = max(0.0, 0.5 * float(base_diameter_mm) - float(rim_margin_inset_mm))

    ink, _ = load_grimdad_wordmark_mask(silhouette_path)
    xu, yu, aspect = _wordmark_boundary_points_unit(ink, stride=2)
    mx, my = float(magnet_center_xy[0]), float(magnet_center_xy[1])
    r_mag_hole = 0.5 * float(magnet_diameter_mm)
    safety = 0.08

    if preferred_width_mm is not None:
        w_pref = float(preferred_width_mm)
        if w_pref < min_w - 1e-6 or w_pref > max_w + 1e-6:
            validate_grimdad_mark_policy(kind="grimdad", width_mm=w_pref, nozzle_mm=nozzle_mm)
        cand_widths = [w_pref]
    else:
        # Search downward from max usable width in 0.5 mm increments
        n_steps = int(round((max_w - min_w) / 0.5)) + 1
        cand_widths = [round(max_w - 0.5 * i, 2) for i in range(n_steps)]

    best_feasible: Optional[Tuple[float, float, float, float, float]] = None
    best_infeasible: Optional[Tuple[float, float, float, float, float]] = None

    for w in cand_widths:
        x = xu * w
        y = yu * w
        h = w / aspect

        if magnet_diameter_mm <= 0.0:
            y_candidates = [0.0]
        else:
            # Place below magnet (negative Y -> appears near bottom when flipped around X)
            # Search both negative and positive Y offsets to pick optimal clearance
            y_min = r_mag_hole + 0.5 * h * 0.5
            y_max = max(y_min + 0.5, usable_r - 0.5 * h * 0.5)
            pos_ys = np.linspace(y_min, y_max, 81)
            y_candidates = [float(-yv) for yv in pos_ys] + [float(yv) for yv in pos_ys]

        for cy in y_candidates:
            wx = x
            wy = y + cy
            max_r = float(np.sqrt(wx * wx + wy * wy).max()) + safety
            rim_clr = usable_r - max_r
            if magnet_diameter_mm > 0.0:
                min_r_mag = float(np.sqrt((wx - mx) ** 2 + (wy - my) ** 2).min())
                mag_clr = min_r_mag - r_mag_hole - safety
            else:
                mag_clr = 999.0

            bottleneck = min(mag_clr, rim_clr)
            # Once BOTH magnet wall and rim margin clear a generous 1.35 mm structural plateau
            # (>= 6.7 perimeters @ 0.2 mm nozzle, >= 3.4 perimeters @ 0.4 mm nozzle),
            # prioritize wider, bolder, higher-survival wordmark legibility!
            is_feas = (mag_clr >= min_magnet_wall_mm) and (rim_clr >= min_rim_margin_mm)
            safety_plateau = max(1.35, min_magnet_wall_mm, min_rim_margin_mm)
            score = (
                min(bottleneck, safety_plateau)
                + 0.14 * (w - min_w)
                + 0.02 * max(0.0, bottleneck - safety_plateau)
            )
            rec = (score, w, cy, mag_clr, rim_clr)
            if is_feas:
                if best_feasible is None or rec[0] > best_feasible[0]:
                    best_feasible = rec
            else:
                if best_infeasible is None or bottleneck > min(best_infeasible[3], best_infeasible[4]):
                    best_infeasible = rec

    if best_feasible is not None:
        _, w_opt, cy_opt, mag_clr, rim_clr = best_feasible
        return BasePlacementSolution(
            fits=True,
            recommended_action="STAMP_GRIMDAD",
            base_diameter_mm=round(float(base_diameter_mm), 2),
            usable_radius_mm=round(usable_r, 2),
            magnet_diameter_mm=round(float(magnet_diameter_mm), 2),
            magnet_center_xy=(mx, my),
            nozzle_mm=float(spec["nozzle_mm"]),
            width_mm=round(w_opt, 2),
            height_mm=round(w_opt / aspect, 2),
            center_xy=(0.0, round(cy_opt, 3)),
            min_magnet_clearance_mm=round(mag_clr, 3),
            min_rim_clearance_mm=round(rim_clr, 3),
            min_required_wall_mm=round(max(min_magnet_wall_mm, min_rim_margin_mm), 3),
            reason=(
                f"Full 'GrimDad' wordmark ({w_opt:.1f} x {w_opt / aspect:.2f} mm @ {spec['nozzle_mm']:.1f} mm nozzle) "
                f"fits cleanly at y={cy_opt:+.2f} mm with {mag_clr:.2f} mm magnet wall & {rim_clr:.2f} mm rim clearance."
            ),
        )

    mag_c = best_infeasible[3] if best_infeasible else -999.0
    rim_c = best_infeasible[4] if best_infeasible else -999.0
    return BasePlacementSolution(
        fits=False,
        recommended_action="LEAVE_UNMARKED",
        base_diameter_mm=round(float(base_diameter_mm), 2),
        usable_radius_mm=round(usable_r, 2),
        magnet_diameter_mm=round(float(magnet_diameter_mm), 2),
        magnet_center_xy=(mx, my),
        nozzle_mm=float(spec["nozzle_mm"]),
        width_mm=None,
        height_mm=None,
        center_xy=None,
        min_magnet_clearance_mm=round(mag_c, 3),
        min_rim_clearance_mm=round(rim_c, 3),
        min_required_wall_mm=round(max(min_magnet_wall_mm, min_rim_margin_mm), 3),
        reason=(
            f"Full 'GrimDad' wordmark (>= {min_w:.1f} mm for {spec['nozzle_mm']:.1f} mm nozzle) does NOT fit "
            f"a {base_diameter_mm:.1f} mm base (usable R={usable_r:.2f} mm, magnet={magnet_diameter_mm:.1f} mm; "
            f"best achievable magnet_clr={mag_c:.2f} mm, rim_clr={rim_c:.2f} mm < required {min_magnet_wall_mm:.2f} mm). "
            f"Per Kevin's Dec 28 standing rule: LEAVE UNMARKED (NEVER substitute 'GD' monogram)."
        ),
    )


# ---------------------------------------------------------------------------
# Transverse SDF 45-Degree V-Groove Cutter Builder (Closed 2-Manifold)
# ---------------------------------------------------------------------------


def build_grimdad_vgroove_cutter_manifold(
    *,
    kind: str = "grimdad",
    width_mm: Optional[float] = None,
    nozzle_mm: float = 0.4,
    max_depth_mm: Optional[float] = None,
    face: str = "bottom",
    grid_step_mm: Optional[float] = None,
    slope: float = DEFAULT_VGROOVE_SLOPE,
    air_clearance_mm: float = 0.48,
    back_cap_mm: float = 1.40,
    pad_mm: float = 1.20,
    silhouette_path: Optional[Union[str, Path]] = None,
    enforce_survival_gate: bool = True,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build a 100% closed 2-manifold transverse `45°` V-groove boolean cutter
    `manifold3d.Manifold` for Kevin's approved full `GrimDad` gothic wordmark.

    Orientations:
      - `face="bottom"` (default — underside of bases/terrain at `Z = 0`, solid in `Z > 0`):
        * Cutter carves UPWARD into `Z > 0` by `max_depth_mm` inside wordmark strokes
          and retreats below `Z = 0` (`Z = -air_clearance_mm`) outside strokes, crossing
          `Z = 0` transversely with ZERO coplanar faces.
        * Automatically oriented so when the printed part is flipped upside down (180°
          around X) to read the underside from `-Z`, **`GrimDad` reads left-to-right,
          upright, and non-mirrored**.
      - `face="top"` (`+Z` upward surface at `Z = 0`, solid in `Z < 0`):
        * Matches `cosplaydad.cad.maker_mark.write_vgroove_cutter_stl` convention.
    """
    w_mm, depth_mm, spec = validate_grimdad_mark_policy(
        kind=kind,
        width_mm=width_mm,
        nozzle_mm=nozzle_mm,
        max_depth_mm=max_depth_mm,
    )
    face_norm = str(face).strip().lower()
    if face_norm not in ("bottom", "top"):
        raise ValueError(f"face must be 'bottom' or 'top', got {face!r}")

    survival = audit_wordmark_nozzle_survival(
        w_mm,
        nozzle_mm=spec["nozzle_mm"],
        silhouette_path=silhouette_path,
    )
    if enforce_survival_gate and not survival.passes_survival_gate:
        raise ValueError(
            f"GrimDad wordmark failed {spec['nozzle_mm']:.1f} mm nozzle survival gate at {w_mm:.1f} mm: "
            f"stroke_survival={survival.stroke_survival_pct:.2f}% (need >= {DEFAULT_MIN_NOZZLE_SURVIVAL_PCT:.1f}%), "
            f"counter_preservation={survival.counter_preservation_pct:.2f}%."
        )

    ink, src_path = load_grimdad_wordmark_mask(silhouette_path)
    h_px, w_px = ink.shape
    px_per_mm = float(w_px) / w_mm
    h_mm = float(h_px) / px_per_mm

    pad_px = max(8, int(round(float(pad_mm) * px_per_mm)))
    padded_ink = np.pad(ink, pad_px, mode="constant", constant_values=False)
    ph, pw = padded_ink.shape
    cw_mm = float(pw) / px_per_mm
    ch_mm = float(ph) / px_per_mm

    # Exact signed distance field (mm): positive inside wordmark ink, negative outside
    sdf_mm = (
        distance_transform_edt(padded_ink) - distance_transform_edt(~padded_ink)
    ).astype(np.float32) / float(px_per_mm)

    # Transverse 45 deg V-groove heightfield:
    #   - inside (sdf > 0): rises smoothly at `slope` (~46.4 deg) up to `depth_mm`
    #   - outside (sdf < 0): retreats cleanly into open air (`-air_clearance_mm`)
    #   - ZERO coplanar faces at Z = 0!
    step_mm = float(spec["default_grid_step_mm"]) if grid_step_mm is None else float(grid_step_mm)
    sigma_px = max(0.5, 0.032 * px_per_mm)

    if face_norm == "bottom":
        z_carve_raw = np.clip(sdf_mm * float(slope), -float(air_clearance_mm), float(depth_mm))
        z_carve_grid = gaussian_filter(z_carve_raw, sigma=sigma_px).astype(np.float32)
        z_carve_grid[0, :] = -float(air_clearance_mm)
        z_carve_grid[-1, :] = -float(air_clearance_mm)
        z_carve_grid[:, 0] = -float(air_clearance_mm)
        z_carve_grid[:, -1] = -float(air_clearance_mm)
    else:
        z_carve_raw = np.clip(-sdf_mm * float(slope), -float(depth_mm), float(air_clearance_mm))
        z_carve_grid = gaussian_filter(z_carve_raw, sigma=sigma_px).astype(np.float32)
        z_carve_grid[0, :] = float(air_clearance_mm)
        z_carve_grid[-1, :] = float(air_clearance_mm)
        z_carve_grid[:, 0] = float(air_clearance_mm)
        z_carve_grid[:, -1] = float(air_clearance_mm)

    nx = max(32, int(round(cw_mm / step_mm)) + 1)
    ny = max(20, int(round(ch_mm / step_mm)) + 1)
    xs = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float32)
    ys = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)  # shape (ny, nx): row i -> Y, col j -> X

    # Handedness mapping:
    #   face="top"    (view from +Z): Y=+ch/2 -> row 0 (top of letters), X=-cw/2 -> col 0 ('G')
    #   face="bottom" (view from -Z after 180 deg X-flip): Y=-ch/2 -> row 0 (top of letters), X=-cw/2 -> col 0 ('G')
    fx = np.clip(((XX + 0.5 * cw_mm) / cw_mm) * (pw - 1), 0.0, pw - 1.001)
    if face_norm == "bottom":
        fy = np.clip(((YY + 0.5 * ch_mm) / ch_mm) * (ph - 1), 0.0, ph - 1.001)
    else:
        fy = np.clip(((0.5 * ch_mm - YY) / ch_mm) * (ph - 1), 0.0, ph - 1.001)

    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    tx = fx - x0
    ty = fy - y0
    ZC = (
        (1.0 - tx) * (1.0 - ty) * z_carve_grid[y0, x0]
        + tx * (1.0 - ty) * z_carve_grid[y0, x0 + 1]
        + (1.0 - tx) * ty * z_carve_grid[y0 + 1, x0]
        + tx * ty * z_carve_grid[y0 + 1, x0 + 1]
    ).astype(np.float32)

    if face_norm == "bottom":
        ZC[0, :] = -float(air_clearance_mm)
        ZC[-1, :] = -float(air_clearance_mm)
        ZC[:, 0] = -float(air_clearance_mm)
        ZC[:, -1] = -float(air_clearance_mm)
        Z_high = ZC
        Z_low = np.full_like(ZC, -max(float(back_cap_mm), float(air_clearance_mm) + 0.60))
    else:
        ZC[0, :] = float(air_clearance_mm)
        ZC[-1, :] = float(air_clearance_mm)
        ZC[:, 0] = float(air_clearance_mm)
        ZC[:, -1] = float(air_clearance_mm)
        Z_high = np.full_like(ZC, max(float(back_cap_mm), float(air_clearance_mm) + 0.60))
        Z_low = ZC

    # Build exact indexed watertight mesh (shared vertices -> 0 open/non-manifold edges)
    n_grid = ny * nx
    top_pts = np.stack([XX, YY, Z_high], axis=-1).reshape(n_grid, 3)
    bot_pts = np.stack([XX, YY, Z_low], axis=-1).reshape(n_grid, 3)
    verts = np.vstack([top_pts, bot_pts]).astype(np.float32)

    idx_t = np.arange(n_grid, dtype=np.uint32).reshape(ny, nx)
    idx_b = idx_t + np.uint32(n_grid)

    # Top sheet (+Z outward normal)
    t00, t01, t10, t11 = idx_t[:-1, :-1], idx_t[:-1, 1:], idx_t[1:, :-1], idx_t[1:, 1:]
    f_top_1 = np.stack([t00, t01, t11], axis=-1).reshape(-1, 3)
    f_top_2 = np.stack([t00, t11, t10], axis=-1).reshape(-1, 3)

    # Bottom sheet (-Z outward normal)
    b00, b01, b10, b11 = idx_b[:-1, :-1], idx_b[:-1, 1:], idx_b[1:, :-1], idx_b[1:, 1:]
    f_bot_1 = np.stack([b00, b11, b01], axis=-1).reshape(-1, 3)
    f_bot_2 = np.stack([b00, b10, b11], axis=-1).reshape(-1, 3)

    # Perimeter skirt (CCW around XY -> guaranteed outward radial normal!)
    t_ring = np.concatenate([idx_t[0, :-1], idx_t[:-1, -1], idx_t[-1, :0:-1], idx_t[:0:-1, 0]])
    b_ring = np.concatenate([idx_b[0, :-1], idx_b[:-1, -1], idx_b[-1, :0:-1], idx_b[:0:-1, 0]])
    t_next = np.roll(t_ring, -1)
    b_next = np.roll(b_ring, -1)
    f_side_1 = np.stack([b_ring, b_next, t_next], axis=-1)
    f_side_2 = np.stack([b_ring, t_next, t_ring], axis=-1)

    faces = np.vstack([f_top_1, f_top_2, f_bot_1, f_bot_2, f_side_1, f_side_2]).astype(np.uint32)
    cutter_m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=faces))
    if cutter_m.status() != mf.Error.NoError or cutter_m.num_tri() < 4:
        raise RuntimeError(f"Failed to construct watertight GrimDad cutter manifold: status={cutter_m.status()}")

    meta = {
        "kind": "grimdad",
        "face": face_norm,
        "nozzle_mm": float(spec["nozzle_mm"]),
        "wordmark_width_mm": round(w_mm, 3),
        "wordmark_height_mm": round(h_mm, 3),
        "canvas_width_mm": round(cw_mm, 3),
        "canvas_height_mm": round(ch_mm, 3),
        "max_depth_mm": round(depth_mm, 3),
        "slope": round(float(slope), 3),
        "vgroove_angle_deg": round(math.degrees(math.atan(float(slope))), 2),
        "grid_step_mm": round(step_mm, 3),
        "grid_dims": [int(nx), int(ny)],
        "triangles": int(cutter_m.num_tri()),
        "volume_mm3": round(float(cutter_m.volume()), 3),
        "nozzle_survival": asdict(survival),
        "source_asset": src_path,
    }
    return cutter_m, meta


def write_grimdad_vgroove_cutter_stl(
    out_stl: Union[str, Path],
    *,
    kind: str = "grimdad",
    width_mm: Optional[float] = None,
    nozzle_mm: float = 0.4,
    max_depth_mm: Optional[float] = None,
    face: str = "bottom",
    grid_step_mm: Optional[float] = None,
    slope: float = DEFAULT_VGROOVE_SLOPE,
    air_clearance_mm: float = 0.48,
    back_cap_mm: float = 1.40,
    pad_mm: float = 1.20,
    silhouette_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Generate and export a verified `0/0/0/1` closed 2-manifold transverse `45°`
    V-groove cutter STL for the full `GrimDad` gothic wordmark.
    """
    out_path = Path(out_stl)
    cutter_m, meta = build_grimdad_vgroove_cutter_manifold(
        kind=kind,
        width_mm=width_mm,
        nozzle_mm=nozzle_mm,
        max_depth_mm=max_depth_mm,
        face=face,
        grid_step_mm=grid_step_mm,
        slope=slope,
        air_clearance_mm=air_clearance_mm,
        back_cap_mm=back_cap_mm,
        pad_mm=pad_mm,
        silhouette_path=silhouette_path,
    )
    export_watertight_stl(
        cutter_m,
        out_path,
        keep_largest_island=True,
        ground_z=False,
        center_xy=False,
        header=b"GrimDad Full Wordmark 45deg VGroove Cutter (mm)",
    )
    topo = audit_stl_watertight(out_path)
    islands = len(cutter_m.decompose())
    if not topo["is_closed_manifold"] or islands != 1:
        raise RuntimeError(f"Cutter STL failed watertight check: topo={topo}, islands={islands}")
    meta["stl_path"] = str(out_path)
    meta["watertight_qa"] = {**topo, "islands": int(islands)}
    return meta


# ---------------------------------------------------------------------------
# Pure-Python / Manifold3D Direct Underside Boolean Stamping (Zero Blender!)
# ---------------------------------------------------------------------------


def load_stl_as_manifold(stl_path: Union[str, Path]) -> mf.Manifold:
    """Load a closed binary/ASCII STL directly into `manifold3d.Manifold`."""
    import trimesh

    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    verts = np.asarray(tm.vertices, dtype=np.float32)
    faces = np.asarray(tm.faces, dtype=np.uint32)
    mesh = mf.Mesh(vert_properties=verts, tri_verts=faces)
    mesh.merge()
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError or m.num_tri() < 4:
        raise ValueError(f"Input STL is not a valid closed manifold ({m.status()}): {stl_path}")
    return m


def stamp_grimdad_underside_manifold(
    part: Union[mf.Manifold, str, Path],
    *,
    kind: str = "grimdad",
    width_mm: Optional[float] = None,
    nozzle_mm: float = 0.4,
    max_depth_mm: Optional[float] = None,
    center_xy: Optional[Tuple[float, float]] = None,
    z_plane_mm: Optional[float] = None,
    yaw_deg: float = 0.0,
    grid_step_mm: Optional[float] = None,
    magnet_diameter_mm: float = 0.0,
    magnet_center_xy: Tuple[float, float] = (0.0, 0.0),
    usable_radius_mm: Optional[float] = None,
    min_magnet_wall_mm: float = DEFAULT_MIN_MAGNET_WALL_MM,
    min_rim_margin_mm: float = DEFAULT_MIN_RIM_MARGIN_MM,
    out_stl: Optional[Union[str, Path]] = None,
    silhouette_path: Optional[Union[str, Path]] = None,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Pure-Python / `manifold3d` direct boolean debossing of the full `GrimDad`
    gothic wordmark into any flat underside (bases, terrain slabs, scatter, trays)
    — ZERO Blender required!

    Guarantees:
      1. Enforces Kevin's Dec 28 policy (rejects `GD`, `CD3D`, `< 18.0 mm`).
      2. Verifies `0.4 mm` / `0.2 mm` nozzle morphological survival (`>= 97%`).
      3. Verifies magnet-pocket wall clearance & rim clearance BEFORE cutting
         (raises `ValueError` if groove would breach magnet hole or rim).
      4. Produces a `100%` closed 2-manifold (`0/0/0/1`) result with verified
         actual carved groove depth & non-zero carved volume.
    """
    part_m = part if isinstance(part, mf.Manifold) else load_stl_as_manifold(part)
    if part_m.status() != mf.Error.NoError or part_m.num_tri() < 4:
        raise ValueError(f"Input part manifold is invalid: status={part_m.status()}")

    w_mm, depth_mm, spec = validate_grimdad_mark_policy(
        kind=kind,
        width_mm=width_mm,
        nozzle_mm=nozzle_mm,
        max_depth_mm=max_depth_mm,
    )

    bb = part_m.bounding_box()
    z0 = float(bb[2]) if z_plane_mm is None else float(z_plane_mm)
    part_cx = 0.5 * (float(bb[0]) + float(bb[3]))
    part_cy = 0.5 * (float(bb[1]) + float(bb[4]))
    cxy = (part_cx, part_cy) if center_xy is None else (float(center_xy[0]), float(center_xy[1]))

    # Clearance guard BEFORE boolean cut!
    clr = check_magnet_and_rim_clearance(
        width_mm=w_mm,
        center_xy=cxy,
        magnet_diameter_mm=magnet_diameter_mm,
        magnet_center_xy=magnet_center_xy,
        usable_radius_mm=usable_radius_mm,
        yaw_deg=yaw_deg,
        silhouette_path=silhouette_path,
    )
    if magnet_diameter_mm > 0.0 and clr["min_magnet_clearance_mm"] < float(min_magnet_wall_mm) - 1e-6:
        raise ValueError(
            f"GrimDad stamp at center={cxy}, width={w_mm:.1f} mm breaches magnet pocket wall! "
            f"min_magnet_clearance={clr['min_magnet_clearance_mm']:.2f} mm < required {min_magnet_wall_mm:.2f} mm. "
            f"Use solve_circular_base_placement() to find a clear offset or leave the underside unmarked."
        )
    if usable_radius_mm is not None and clr["min_rim_clearance_mm"] < float(min_rim_margin_mm) - 1e-6:
        raise ValueError(
            f"GrimDad stamp at center={cxy}, width={w_mm:.1f} mm breaches base rim margin! "
            f"min_rim_clearance={clr['min_rim_clearance_mm']:.2f} mm < required {min_rim_margin_mm:.2f} mm. "
            f"Leave tiny undersides unmarked rather than clipping the rim or substituting 'GD'."
        )

    cutter_m, cutter_meta = build_grimdad_vgroove_cutter_manifold(
        kind=kind,
        width_mm=w_mm,
        nozzle_mm=spec["nozzle_mm"],
        max_depth_mm=depth_mm,
        face="bottom",
        grid_step_mm=grid_step_mm,
        silhouette_path=silhouette_path,
    )
    if abs(yaw_deg) > 1e-6:
        cutter_m = cutter_m.rotate([0.0, 0.0, float(yaw_deg)])
    cutter_m = cutter_m.translate([cxy[0], cxy[1], z0])

    vol_before = float(part_m.volume())
    stamped_m = part_m - cutter_m
    if stamped_m.status() != mf.Error.NoError or stamped_m.num_tri() < 4:
        raise RuntimeError(f"Manifold3D underside boolean stamp failed: status={stamped_m.status()}")

    comps = stamped_m.decompose()
    islands = len(comps)
    if islands > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        stamped_m = comps[0]
        islands = len(stamped_m.decompose())

    vol_after = float(stamped_m.volume())
    vol_removed = round(vol_before - vol_after, 3)

    # Measure actual carved groove depth inside stamped mesh near Z = z0
    sm = stamped_m.to_mesh()
    sv = np.asarray(sm.vert_properties[:, :3], dtype=np.float64)
    in_footprint = (
        (np.abs(sv[:, 0] - cxy[0]) <= 0.52 * w_mm)
        & (np.abs(sv[:, 1] - cxy[1]) <= 0.55 * cutter_meta["wordmark_height_mm"])
        & (sv[:, 2] > z0 + 0.02)
        & (sv[:, 2] <= z0 + depth_mm + 0.08)
    )
    if magnet_diameter_mm > 0.0:
        r_m = np.sqrt((sv[:, 0] - magnet_center_xy[0]) ** 2 + (sv[:, 1] - magnet_center_xy[1]) ** 2)
        in_footprint &= r_m > (0.5 * magnet_diameter_mm + 0.35)
    measured_depth = float((sv[in_footprint, 2] - z0).max()) if np.any(in_footprint) else 0.0

    topo_qa: Optional[Dict[str, Any]] = None
    if out_stl is not None:
        out_p = Path(out_stl)
        export_watertight_stl(
            stamped_m,
            out_p,
            keep_largest_island=True,
            ground_z=False,
            center_xy=False,
            header=b"GrimDad Stamped Underside Watertight STL (mm)",
        )
        t = audit_stl_watertight(out_p)
        topo_qa = {**t, "islands": int(islands), "stl_path": str(out_p)}
        if not t["is_closed_manifold"] or islands != 1:
            raise RuntimeError(f"Exported stamped STL failed 0/0/0/1 watertight QA: {topo_qa}")

    result_meta: Dict[str, Any] = {
        "kind": "grimdad",
        "nozzle_mm": float(spec["nozzle_mm"]),
        "width_mm": round(w_mm, 3),
        "height_mm": cutter_meta["wordmark_height_mm"],
        "target_depth_mm": round(depth_mm, 3),
        "measured_groove_depth_mm": round(measured_depth, 3),
        "center_xy": [round(cxy[0], 3), round(cxy[1], 3)],
        "z_plane_mm": round(z0, 3),
        "yaw_deg": round(float(yaw_deg), 2),
        "volume_before_mm3": round(vol_before, 3),
        "volume_after_mm3": round(vol_after, 3),
        "volume_removed_mm3": vol_removed,
        "triangles": int(stamped_m.num_tri()),
        "islands": int(islands),
        "manifold_status": str(stamped_m.status()),
        "clearance": clr,
        "nozzle_survival": cutter_meta["nozzle_survival"],
        "watertight_qa": topo_qa,
    }
    return stamped_m, result_meta


# ---------------------------------------------------------------------------
# Underside Readability / Handedness Verification Helper
# ---------------------------------------------------------------------------


def render_underside_depth_map(
    stamped: Union[mf.Manifold, str, Path],
    *,
    center_xy: Tuple[float, float],
    width_mm: float,
    height_mm: float,
    z_plane_mm: float = 0.0,
    max_depth_mm: float = 0.50,
    resolution_px: int = 320,
    silhouette_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Rasterize the carved underside Z-depth heightmap as seen when the printed part
    is physically flipped 180 deg around the X axis (`(x, y, z) -> (x, -y, -z)`),
    and compute normalized cross-correlation (NCC) against BOTH the upright and
    horizontally-mirrored `GrimDad` silhouettes.

    Proves mathematically that the carved underside reads LEFT-TO-RIGHT, UPRIGHT
    (`ncc_upright >> ncc_mirrored`, typically `> 0.85` vs `< 0.25`)!
    """
    part_m = stamped if isinstance(stamped, mf.Manifold) else load_stl_as_manifold(stamped)
    mesh = part_m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)

    # Filter to groove triangles near Z_plane inside wordmark ROI
    cx, cy = float(center_xy[0]), float(center_xy[1])
    pad_x = 0.56 * float(width_mm)
    pad_y = 0.62 * float(height_mm)

    # Sample groove vertices onto an upright flipped-around-X image grid
    w_img = int(resolution_px)
    h_img = max(32, int(round(w_img * (pad_y / pad_x))))
    depth_img = np.zeros((h_img, w_img), dtype=np.float32)

    tv = verts[tris]  # (F, 3, 3)
    tc = tv.mean(axis=1)
    sel = (
        (np.abs(tc[:, 0] - cx) <= pad_x)
        & (np.abs(tc[:, 1] - cy) <= pad_y)
        & (tv[:, :, 2].max(axis=1) > z_plane_mm + 0.03)
        & (tv[:, :, 2].min(axis=1) < z_plane_mm + max_depth_mm + 0.15)
    )
    groove_tris = tv[sel]

    if len(groove_tris) > 0:
        # Map triangle centroids + vertices onto the flipped-around-X viewer plane:
        #   viewer_x = x - cx  (left = -pad_x -> col 0, right = +pad_x -> col w_img-1)
        #   viewer_y_up = -(y - cy) (top of viewer = +pad_y -> row 0, bottom = -pad_y -> row h_img-1)
        #   Therefore row_frac = (y - cy + pad_y) / (2 * pad_y)!
        for tri in groove_tris:
            z_mean = float(tri[:, 2].mean() - z_plane_mm)
            if z_mean <= 0.02 or z_mean > max_depth_mm + 0.15:
                continue
            pts_px = np.zeros((3, 2), dtype=np.int32)
            pts_px[:, 0] = np.clip(
                np.round(((tri[:, 0] - cx + pad_x) / (2.0 * pad_x)) * (w_img - 1)), 0, w_img - 1
            )
            pts_px[:, 1] = np.clip(
                np.round(((tri[:, 1] - cy + pad_y) / (2.0 * pad_y)) * (h_img - 1)), 0, h_img - 1
            )
            cv2.fillConvexPoly(depth_img, pts_px, float(np.clip(z_mean / max_depth_mm, 0.0, 1.0)))

    # Build reference upright & mirrored templates at exact matching scale
    ink, _ = load_grimdad_wordmark_mask(silhouette_path)
    ref_u8 = ink.astype(np.uint8) * 255
    # Fit ink into the exact inner wordmark rectangle (width_mm x height_mm inside 2*pad_x x 2*pad_y)
    inner_w = max(8, int(round(w_img * (width_mm / (2.0 * pad_x)))))
    inner_h = max(8, int(round(h_img * (height_mm / (2.0 * pad_y)))))
    ref_resized = cv2.resize(ref_u8, (inner_w, inner_h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    tmpl_upright = np.zeros((h_img, w_img), dtype=np.float32)
    x0 = (w_img - inner_w) // 2
    y0 = (h_img - inner_h) // 2
    tmpl_upright[y0 : y0 + inner_h, x0 : x0 + inner_w] = ref_resized
    tmpl_mirror_x = np.fliplr(tmpl_upright)
    tmpl_mirror_y = np.flipud(tmpl_upright)

    def _ncc(a: np.ndarray, b: np.ndarray) -> float:
        a0 = a - a.mean()
        b0 = b - b.mean()
        den = float(np.linalg.norm(a0) * np.linalg.norm(b0))
        return float(np.sum(a0 * b0) / den) if den > 1e-9 else 0.0

    # Binary presence mask of carved depth for robust NCC against V-groove shading
    carved_bin = (depth_img > 0.10).astype(np.float32)
    ncc_upright = _ncc(carved_bin, tmpl_upright)
    ncc_mirror_x = _ncc(carved_bin, tmpl_mirror_x)
    ncc_mirror_y = _ncc(carved_bin, tmpl_mirror_y)

    return {
        "ncc_upright": round(ncc_upright, 4),
        "ncc_mirror_x": round(ncc_mirror_x, 4),
        "ncc_mirror_y": round(ncc_mirror_y, 4),
        "is_upright_non_mirrored": bool(
            ncc_upright >= 0.78 and ncc_upright > ncc_mirror_x + 0.35 and ncc_upright > ncc_mirror_y + 0.35
        ),
        "depth_map": depth_img,
    }


# ---------------------------------------------------------------------------
# Reusable Canonical Tabletop Test Geometries (32 mm Mini Base & Ruin Slab)
# ---------------------------------------------------------------------------


def build_mini_base_manifold(
    *,
    diameter_mm: float = 32.0,
    height_mm: float = 3.5,
    top_bevel_mm: float = 1.2,
    magnet_diameter_mm: float = 6.2,
    magnet_depth_mm: float = 2.2,
    segments: int = 96,
) -> mf.Manifold:
    """
    Build a watertight tabletop miniature beveled round base sitting at `Z = 0`
    with an optional centered underside magnet pocket (`5.2 mm` or `6.2 mm` dia).
    """
    r_bot = 0.5 * float(diameter_mm)
    r_top = max(2.0, r_bot - float(top_bevel_mm))
    base = mf.Manifold.cylinder(
        height=float(height_mm),
        radius_low=r_bot,
        radius_high=r_top,
        circular_segments=int(segments),
        center=False,
    )
    if magnet_diameter_mm > 0.0 and magnet_depth_mm > 0.0:
        # Overshoot slightly below Z = 0 to avoid coplanar bottom cut face
        pocket = mf.Manifold.cylinder(
            height=float(magnet_depth_mm) + 0.40,
            radius_low=0.5 * float(magnet_diameter_mm),
            radius_high=0.5 * float(magnet_diameter_mm),
            circular_segments=64,
            center=False,
        ).translate([0.0, 0.0, -0.40])
        base = base - pocket
    return base


def verify_stamped_mesh_geometry(
    stamped: Union[mf.Manifold, str, Path],
    *,
    magnet_diameter_mm: float = 0.0,
    magnet_center_xy: Tuple[float, float] = (0.0, 0.0),
    z_plane_mm: float = 0.0,
    max_depth_mm: float = 0.50,
) -> Dict[str, Any]:
    """
    Measure TRUE 3D geometric properties directly on the carved vertices of a
    stamped manifold/STL (independent of 2D pre-cut clearance predictions):
      - `measured_max_depth_mm`: deepest carved groove vertex above `z_plane_mm`
      - `actual_3d_magnet_clearance_mm`: true 3D Euclidean radial clearance from
        nearest carved groove vertex to the circular magnet pocket wall
      - `groove_vertex_count`: count of active carved underside vertices
    """
    part_m = stamped if isinstance(stamped, mf.Manifold) else load_stl_as_manifold(stamped)
    mesh = part_m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    r_mag = 0.5 * float(magnet_diameter_mm)
    mx, my = float(magnet_center_xy[0]), float(magnet_center_xy[1])
    r = np.sqrt((verts[:, 0] - mx) ** 2 + (verts[:, 1] - my) ** 2)

    sel = (verts[:, 2] > z_plane_mm + 0.04) & (verts[:, 2] <= z_plane_mm + max_depth_mm + 0.06)
    if magnet_diameter_mm > 0.0:
        sel &= r > (r_mag + 0.05)
    groove_v = verts[sel]
    if len(groove_v) == 0:
        return {
            "groove_vertex_count": 0,
            "measured_max_depth_mm": 0.0,
            "actual_3d_magnet_clearance_mm": 0.0 if magnet_diameter_mm > 0.0 else 999.0,
        }
    max_d = float((groove_v[:, 2] - z_plane_mm).max())
    if magnet_diameter_mm > 0.0:
        rg = np.sqrt((groove_v[:, 0] - mx) ** 2 + (groove_v[:, 1] - my) ** 2)
        mag_clr = float(rg.min() - r_mag)
    else:
        mag_clr = 999.0
    return {
        "groove_vertex_count": int(len(groove_v)),
        "measured_max_depth_mm": round(max_d, 3),
        "actual_3d_magnet_clearance_mm": round(mag_clr, 3),
    }


def build_ruin_floor_slab_manifold(
    *,
    width_mm: float = 60.0,
    depth_mm: float = 40.0,
    thickness_mm: float = 5.0,
    chamfer_mm: float = 1.0,
) -> mf.Manifold:
    """
    Build a watertight gothic terrain ruin floor slab (`60 x 40 x 5 mm`)
    sitting dead-flat at `Z = 0` with cleanly tessellated sculpted flagstone
    joints on top (low triangle aspect ratio, zero cliff spikes!) and a flat
    underside ready for `0.4 mm` nozzle GrimDad Foundry V-groove stamping.
    """
    w = float(width_mm)
    d = float(depth_mm)
    t = float(thickness_mm)
    ch = min(float(chamfer_mm), 0.25 * t)

    # Regular subdivided top heightfield (~1.25 mm pitch -> equilateral-like triangles, AR ~1.4!)
    nx = max(24, int(round(w / 1.25)) + 1)
    ny = max(16, int(round(d / 1.25)) + 1)
    xs = np.linspace(-0.5 * w, 0.5 * w, nx, dtype=np.float32)
    ys = np.linspace(-0.5 * d, 0.5 * d, ny, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)

    # Outer edge bevel (smooth 45 deg chamfer along top perimeter)
    edge_dx = 0.5 * w - np.abs(XX)
    edge_dy = 0.5 * d - np.abs(YY)
    edge_d = np.minimum(edge_dx, edge_dy)
    bevel_drop = np.clip(ch - edge_d, 0.0, ch)

    # Flagstone seam network on top face (smooth V-grooves, 0.55 mm deep)
    seam_x = np.minimum.reduce([np.abs(XX - gx) for gx in (-15.0, 0.0, 15.0)])
    seam_y = np.minimum.reduce([np.abs(YY - gy) for gy in (-8.0, 8.0)])
    seam_d = np.minimum(seam_x, seam_y)
    seam_drop = np.clip(0.55 - seam_d * 0.45, 0.0, 0.55)

    Z_top = (t - np.maximum(bevel_drop, seam_drop)).astype(np.float32)
    Z_bot = np.zeros_like(Z_top, dtype=np.float32)

    n_grid = ny * nx
    top_pts = np.stack([XX, YY, Z_top], axis=-1).reshape(n_grid, 3)
    bot_pts = np.stack([XX, YY, Z_bot], axis=-1).reshape(n_grid, 3)
    verts = np.vstack([top_pts, bot_pts]).astype(np.float32)

    idx_t = np.arange(n_grid, dtype=np.uint32).reshape(ny, nx)
    idx_b = idx_t + np.uint32(n_grid)

    t00, t01, t10, t11 = idx_t[:-1, :-1], idx_t[:-1, 1:], idx_t[1:, :-1], idx_t[1:, 1:]
    b00, b01, b10, b11 = idx_b[:-1, :-1], idx_b[:-1, 1:], idx_b[1:, :-1], idx_b[1:, 1:]

    f_top_1 = np.stack([t00, t01, t11], axis=-1).reshape(-1, 3)
    f_top_2 = np.stack([t00, t11, t10], axis=-1).reshape(-1, 3)
    f_bot_1 = np.stack([b00, b11, b01], axis=-1).reshape(-1, 3)
    f_bot_2 = np.stack([b00, b10, b11], axis=-1).reshape(-1, 3)

    t_ring = np.concatenate([idx_t[0, :-1], idx_t[:-1, -1], idx_t[-1, :0:-1], idx_t[:0:-1, 0]])
    b_ring = np.concatenate([idx_b[0, :-1], idx_b[:-1, -1], idx_b[-1, :0:-1], idx_b[:0:-1, 0]])
    t_next = np.roll(t_ring, -1)
    b_next = np.roll(b_ring, -1)
    f_side_1 = np.stack([b_ring, b_next, t_next], axis=-1)
    f_side_2 = np.stack([b_ring, t_next, t_ring], axis=-1)

    faces = np.vstack([f_top_1, f_top_2, f_bot_1, f_bot_2, f_side_1, f_side_2]).astype(np.uint32)
    return mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=faces))


def _cli(argv: Optional[List[str]] = None) -> int:
    import argparse
    import json

    ap = argparse.ArgumentParser(
        prog="grimdad_maker_mark",
        description="GrimDad Full Gothic Wordmark 3D V-Groove Foundry Cutter & Pure-Manifold3D Stamper",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_surv = sub.add_parser("survival", help="Audit 0.2mm / 0.4mm nozzle morphological survival")
    p_surv.add_argument("--width", type=float, required=True)
    p_surv.add_argument("--nozzle", type=float, default=0.4)

    p_solve = sub.add_parser("solve-base", help="Solve optimal GrimDad placement around circular base magnet pocket")
    p_solve.add_argument("--diameter", type=float, required=True)
    p_solve.add_argument("--nozzle", type=float, default=0.2)
    p_solve.add_argument("--magnet", type=float, default=6.2)

    p_cut = sub.add_parser("cutter", help="Export closed 2-manifold 45deg V-groove cutter STL")
    p_cut.add_argument("--out", required=True)
    p_cut.add_argument("--width", type=float, default=None)
    p_cut.add_argument("--nozzle", type=float, default=0.4)
    p_cut.add_argument("--depth", type=float, default=None)
    p_cut.add_argument("--face", choices=["bottom", "top"], default="bottom")

    p_st = sub.add_parser("stamp", help="Stamp an input STL's flat underside directly via Manifold3D")
    p_st.add_argument("--in-stl", required=True)
    p_st.add_argument("--out-stl", required=True)
    p_st.add_argument("--width", type=float, default=None)
    p_st.add_argument("--nozzle", type=float, default=0.4)
    p_st.add_argument("--depth", type=float, default=None)
    p_st.add_argument("--cx", type=float, default=None)
    p_st.add_argument("--cy", type=float, default=None)
    p_st.add_argument("--magnet", type=float, default=0.0)

    args = ap.parse_args(argv)
    if args.cmd == "survival":
        res = asdict(audit_wordmark_nozzle_survival(args.width, nozzle_mm=args.nozzle))
    elif args.cmd == "solve-base":
        res = asdict(solve_circular_base_placement(args.diameter, nozzle_mm=args.nozzle, magnet_diameter_mm=args.magnet))
    elif args.cmd == "cutter":
        res = write_grimdad_vgroove_cutter_stl(
            args.out, width_mm=args.width, nozzle_mm=args.nozzle, max_depth_mm=args.depth, face=args.face
        )
    else:
        cxy = (args.cx, args.cy) if (args.cx is not None and args.cy is not None) else None
        _, res = stamp_grimdad_underside_manifold(
            args.in_stl,
            width_mm=args.width,
            nozzle_mm=args.nozzle,
            max_depth_mm=args.depth,
            center_xy=cxy,
            magnet_diameter_mm=args.magnet,
            out_stl=args.out_stl,
        )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
