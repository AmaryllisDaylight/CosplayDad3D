#!/usr/bin/env python3
"""
100% Pure Analytical CubicSpline CAD Engine — MW_306 Aphelios Spirit Blossom Chakram
====================================================================================
ZERO pixel contours, ZERO raster heightmaps, ZERO PyMeshLab remeshing, ZERO mottling!

Rebuilds the entire `540 x 390.5 x 23.6 mm` adult-scale Aphelios Spirit Blossom Chakram
(Crescendum) purely from mathematically C2-continuous `CubicSpline` two-rail parametric
CAD lofts (`sweep_two_rail_blade`, proven on Spirit Blossom Soraka Staff R09/R10) +
192-segment analytical revolved stepped Center Ring + analytical lofted wrapped Grip +
exact `manifold3d` boolean CNC-milled recessed crescent fuller bays.

Every blade edge, hollow-ground bevel, dorsal spur hook, sweeping collar cuff, and
recessed crescent fuller is mathematically glass-smooth at ANY zoom level in Bambu Studio.
"""

from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from labs.active.aphelios_spirit_blossom_chakram.build_chakram import (
    extract_chakram_landmarks,
    get_session,
    render_chakram_audit_bundle,
)


@dataclass
class PureCADChakramConfig:
    """100% pure parametric CAD configuration (zero raster heightfields)."""

    target_width_mm: float = 540.0

    # Center Ring (192-segment analytical stepped chamfered annulus)
    ring_r_in_mm: float = 46.8         # 93.6 mm adult hand ID!
    ring_r_out_mm: float = 68.4        # 136.8 mm OD (21.6 mm stout band)
    ring_half_y_mm: float = 11.8       # 23.6 mm total thickness
    ring_inner_chamfer_mm: float = 2.5
    ring_outer_chamfer_mm: float = 2.8
    ring_inner_step_mm: float = 3.2    # Crisp concentric bronze inner bezel terrace
    ring_step_drop_mm: float = 0.70
    ring_step_lip_mm: float = 0.85
    ring_revolve_segs: int = 192

    # Diagonal Wrapped Grip Handle (analytical sleek overlapping flat-band leather loft)
    grip_angle_deg: float = 54.2
    grip_half_w_mm: float = 9.5        # 19.0 mm wide
    grip_half_y_mm: float = 8.8        # 17.6 mm thick
    grip_wrap_count: float = 4.2
    grip_wrap_depth_mm: float = 0.44
    grip_wrap_crown_mm: float = 0.45
    grip_wrap_tilt: float = 0.58
    grip_bolster_flare_mm: float = 1.6

    # Pure CubicSpline Swept Blades & Architectural Layers
    blade_root_hy_mm: float = 10.2     # 20.4 mm thick at ring root (rich meat for crisp fuller & bevels!)
    blade_mid_hy_mm: float = 7.8       # 15.6 mm thick mid-blade spine
    blade_tip_hy_mm: float = 1.8       # Sleek distal tip taper
    blade_edge_hy_mm: float = 0.78     # 1.56 mm sturdy con-safe printable cutting edge
    blade_ridge_pos: float = 0.46      # Crisp continuous sweeping blade ridge separating inner bay & wide outer hollow bevel!

    dorsal_root_hy_mm: float = 9.4
    dorsal_mid_hy_mm: float = 6.5
    dorsal_tip_hy_mm: float = 1.7

    collar_root_hy_mm: float = 10.6    # Proud sweeping Spirit Blossom collar cuff (+2.2mm clear architectural step!)
    collar_end_hy_mm: float = 6.2

    petal_peak_hy_mm: float = 10.8     # Chiseled raised angular dorsal wing petal crest
    fuller_depth_mm: float = 2.65      # Clean CNC-milled boolean crescent fuller recess depth!

    # Loft resolution (glass-smooth C2 surfaces!)
    nu_blade: int = 200
    nu_dorsal: int = 160
    nu_collar: int = 140
    nu_petal: int = 112
    nv_profile: int = 44

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Core Glass-Smooth CubicSpline CAD Primitives (Zero Pixels, Zero Remeshing!)
# ==============================================================================
def sample_cubic_spline_2d(pts: Sequence[Tuple[float, float]], n: int = 160) -> np.ndarray:
    """Arc-length parameterized C2-continuous 2D CubicSpline evaluator."""
    arr = np.asarray(pts, dtype=np.float64)
    d = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    # Guard duplicate consecutive knots
    keep = np.concatenate([[True], d > 1e-6])
    arr = arr[keep]
    d = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    t = np.concatenate([[0.0], np.cumsum(d)])
    if t[-1] < 1e-6:
        return np.repeat(arr[:1], n, axis=0)
    t /= t[-1]
    bc = "not-a-knot" if len(arr) >= 4 else "natural"
    cs_x = CubicSpline(t, arr[:, 0], bc_type=bc)
    cs_z = CubicSpline(t, arr[:, 1], bc_type=bc)
    u = np.linspace(0.0, 1.0, int(n))
    return np.column_stack([cs_x(u), cs_z(u)])


def interp_profile(knots: Sequence[Tuple[float, float]], u: np.ndarray) -> np.ndarray:
    arr = np.asarray(knots, dtype=np.float64)
    return np.interp(u, arr[:, 0], arr[:, 1])


def sweep_two_rail_cad(
    rail_a_xz: np.ndarray,
    rail_b_xz: np.ndarray,
    y_half_u: np.ndarray,
    profile_type: str = "fluted_blade",
    ridge_pos: float = 0.44,
    bevel_frac: float = 0.22,
    edge_hy_a: float = 0.78,
    edge_hy_b: float = 0.78,
    y_offset_u: Optional[np.ndarray] = None,
    nv: int = 36,
    taper_start_tip: bool = False,
    taper_end_tip: bool = False,
) -> mf.Manifold:
    """
    Build a 100% pure analytical, glass-smooth, Y=0 symmetric 3D sculpted CAD solid
    swept between two C2-continuous 2D `(X, Z)` CubicSpline rails (`rail_a` and `rail_b`).

    Zero raster masks, zero remeshing, zero pixel stair-stepping — every edge is a crisp
    ruled CAD spline!
    """
    ra = np.asarray(rail_a_xz, dtype=np.float64)
    rb = np.asarray(rail_b_xz, dtype=np.float64)
    n = len(ra)
    assert len(rb) == n and len(y_half_u) == n

    half_nv = max(8, nv // 2)
    t_face = np.linspace(0.0, 1.0, half_nv + 1)  # 0 = rail_a, 1 = rail_b

    def eval_profile(t: np.ndarray) -> np.ndarray:
        if profile_type == "fluted_blade":
            # Collector-grade concave hollow-ground anime blade:
            # razor-crisp continuous spine crest at `ridge_pos`, flanked by silky concave hollow bevels!
            rp = float(np.clip(ridge_pos, 0.18, 0.82))
            left = np.clip(t / rp, 0.0, 1.0)
            right = np.clip((1.0 - t) / (1.0 - rp), 0.0, 1.0)
            h = np.where(t <= rp, left, right)
            # Subtle hollow-ground scoop on the broad outer cutting bevel (t > rp) + crisp inner slope!
            base = np.where(t <= rp, np.power(h, 0.90), np.power(h, 1.18))
            flute = np.where(t > rp, 0.09 * np.sin(np.clip(h, 0.0, 1.0) * math.pi) ** 1.4, 0.0)
            return np.clip(base - flute, 0.0, 1.0)
        elif profile_type == "diamond_blade":
            rp = float(np.clip(ridge_pos, 0.18, 0.82))
            left = np.clip(t / rp, 0.0, 1.0)
            right = np.clip((1.0 - t) / (1.0 - rp), 0.0, 1.0)
            h = np.where(t <= rp, left, right)
            return np.power(h, 0.86)
        elif profile_type == "beveled_plate":
            # Crisp architectural flat/gently-crowned armor plate with sharp 45-deg side bevels!
            b = float(np.clip(bevel_frac, 0.08, 0.42))
            y = np.ones_like(t)
            y = np.where(t < b, t / b, y)
            y = np.where(t > 1.0 - b, (1.0 - t) / b, y)
            crown = 0.93 + 0.07 * np.sin(t * math.pi)
            return y * crown
        else:  # chamfer_cutter (flat floor with crisp 45-deg angled side walls for boolean fuller cuts!)
            b = float(np.clip(bevel_frac, 0.10, 0.40))
            y = np.ones_like(t)
            y = np.where(t < b, t / b, y)
            y = np.where(t > 1.0 - b, (1.0 - t) / b, y)
            return y

    yn_face = eval_profile(t_face)
    # Build closed cross-section ring around (+Y front face a->b, then -Y back face b->a)
    # Strictly avoid duplicate collapsed vertices at t=0 and t=1 by separating ±edge_hy!
    # Ring order:
    #   Front face (+Y): t_face[0 .. half_nv]
    #   Back face  (-Y): t_face[half_nv .. 0]
    t_ring = np.concatenate([t_face, t_face[::-1]])
    s_ring = np.concatenate([np.ones(len(t_face)), -np.ones(len(t_face))])
    yn_ring = np.concatenate([yn_face, yn_face[::-1]])
    edge_ring = edge_hy_a * (1.0 - t_ring) + edge_hy_b * t_ring

    rings: List[np.ndarray] = []
    u_arr = np.linspace(0.0, 1.0, n)

    for i in range(n):
        pa = ra[i].copy()
        pb = rb[i].copy()
        span = float(np.linalg.norm(pb - pa))
        yh = float(y_half_u[i])
        yoff = float(y_offset_u[i]) if y_offset_u is not None else 0.0

        # Prevent zero-width degenerate tip triangles (keep crisp printable >= 1.6 mm tip chord!)
        if span < 1.6:
            mid = 0.5 * (pa + pb)
            i0, i1 = max(0, i - 1), min(n - 1, i + 1)
            tang = 0.5 * ((ra[i1] + rb[i1]) - (ra[i0] + rb[i0]))
            tn = float(np.linalg.norm(tang))
            if tn > 1e-6:
                tang /= tn
                perp = np.array([-tang[1], tang[0]])
            else:
                perp = np.array([1.0, 0.0])
            # Preserve orientation of (pb - pa) if span > 1e-4
            if span > 1e-4 and float(np.dot(pb - pa, perp)) < 0.0:
                perp = -perp
            pa = mid - 0.80 * perp
            pb = mid + 0.80 * perp

        tip_mul = 1.0
        if taper_start_tip and u_arr[i] < 0.04:
            tip_mul *= 0.45 + 0.55 * (u_arr[i] / 0.04)
        if taper_end_tip and u_arr[i] > 0.96:
            tip_mul *= 0.45 + 0.55 * ((1.0 - u_arr[i]) / 0.04)

        yh_eff = max(0.82, yh * tip_mul)
        e_eff = np.minimum(edge_ring, yh_eff * 0.85)
        y_mag = e_eff + np.maximum(0.0, yh_eff - e_eff) * yn_ring

        xz = pa[None, :] * (1.0 - t_ring[:, None]) + pb[None, :] * t_ring[:, None]
        y_vals = yoff + s_ring * y_mag
        rings.append(np.column_stack([xz[:, 0], y_vals, xz[:, 1]]))

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_pure_ring(cx: float, cz: float, cfg: PureCADChakramConfig) -> mf.Manifold:
    """192-segment pure analytical revolved stepped-bevel Center Ring."""
    r_in = cfg.ring_r_in_mm
    r_out = cfg.ring_r_out_mm
    hy = cfg.ring_half_y_mm
    ci = cfg.ring_inner_chamfer_mm
    co = cfg.ring_outer_chamfer_mm
    step_r = cfg.ring_inner_step_mm
    drop = cfg.ring_step_drop_mm
    lip = cfg.ring_step_lip_mm

    prof = [
        (r_in, -(hy - ci)),
        (r_in + ci, -(hy - drop)),
        (r_in + ci + step_r, -(hy - drop)),
        (r_in + ci + step_r + 0.85, -hy),
        (r_out - co, -hy),
        (r_out, -(hy - co)),
        (r_out + lip, -(hy - co - 0.65 * lip)),
        (r_out + lip, +(hy - co - 0.65 * lip)),
        (r_out, +(hy - co)),
        (r_out - co, +hy),
        (r_in + ci + step_r + 0.85, +hy),
        (r_in + ci + step_r, +(hy - drop)),
        (r_in + ci, +(hy - drop)),
        (r_in, +(hy - ci)),
    ]
    pts = np.asarray(prof, dtype=np.float64)
    area2 = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area2 < 0:
        prof = prof[::-1]

    ring = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=int(cfg.ring_revolve_segs))
    return ring.rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])


def build_pure_grip(gx: float, gz: float, cfg: PureCADChakramConfig) -> mf.Manifold:
    """Analytical sleek diagonal flat-band leather-wrapped grip bar (Y=0 symmetric)."""
    r_in = cfg.ring_r_in_mm
    half_len = r_in + 9.5
    ang = math.radians(cfg.grip_angle_deg)
    u_dir = np.array([math.cos(ang), 0.0, math.sin(ang)], dtype=np.float64)
    v_dir = np.array([-math.sin(ang), 0.0, math.cos(ang)], dtype=np.float64)
    y_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    center = np.array([gx, 0.0, gz], dtype=np.float64)

    n_st, n_th = 160, 80
    thetas = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)
    s_vals = np.linspace(-half_len, half_len, n_st)
    pitch = 2.0 * (r_in - 3.5) / max(1.0, cfg.grip_wrap_count)

    rings: List[np.ndarray] = []
    for s in s_vals:
        t_end = np.clip((abs(s) - (r_in - 12.0)) / 12.0, 0.0, 1.0)
        flare = cfg.grip_bolster_flare_mm * (t_end * t_end * (3.0 - 2.0 * t_end))
        wrap_mask = 1.0 - np.clip((abs(s) - (r_in - 8.5)) / 5.5, 0.0, 1.0)

        phase = ((s + cfg.grip_wrap_tilt * cfg.grip_half_w_mm * cos_t) / pitch) % 1.0
        seam_dist = np.minimum(phase, 1.0 - phase)
        groove = -cfg.grip_wrap_depth_mm * np.clip(1.0 - seam_dist / 0.068, 0.0, 1.0) ** 1.45
        crown = cfg.grip_wrap_crown_mm * (0.45 * (phase - 0.5) + 0.18 * np.sin(math.pi * phase))
        dr = wrap_mask * (groove + crown)

        rw = cfg.grip_half_w_mm + flare + dr
        ry = cfg.grip_half_y_mm + 0.65 * flare + dr * 0.90
        pts = (
            center[None, :]
            + s * u_dir[None, :]
            + (rw * cos_t)[:, None] * v_dir[None, :]
            + (ry * sin_t)[:, None] * y_dir[None, :]
        )
        rings.append(pts)

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_pure_fuller_cutter(
    rail_a: np.ndarray,
    rail_b: np.ndarray,
    y_floor_u: np.ndarray,
    y_top_air: float = 18.0,
) -> mf.Manifold:
    """
    Build a glass-smooth bilateral (±Y) CNC-milled crescent fuller boolean cutter with
    crisp 45-deg beveled side walls and dead-smooth satin floor!
    """
    ra = np.asarray(rail_a, dtype=np.float64)
    rb = np.asarray(rail_b, dtype=np.float64)
    n = len(ra)
    u_arr = np.linspace(0.0, 1.0, n)

    # Cross-section in local (t in [0..1] across fuller width, y_local):
    # At outer air face (y = +y_top_air): full width t in [0..1]
    # At recessed floor (y = y_floor_u[i]): inset by 2.8 mm on each side -> crisp ~45-deg beveled walls!
    def _one_side(sign_y: float) -> mf.Manifold:
        rings: List[np.ndarray] = []
        for i in range(n):
            pa, pb = ra[i], rb[i]
            span = float(np.linalg.norm(pb - pa))
            # Smooth pointed-tip fade at u < 0.08 and u > 0.92 so fuller tapers cleanly out of blade!
            end_fade = min(1.0, u_arr[i] / 0.10, (1.0 - u_arr[i]) / 0.12)
            end_fade = end_fade * end_fade * (3.0 - 2.0 * end_fade)
            yf = float(y_floor_u[i]) + (1.0 - end_fade) * 4.5
            # Keep narrow floor inset proportional so tips stay clean
            in_frac = min(0.32, 2.8 / max(span, 6.0))
            if span < 2.2:
                mid = 0.5 * (pa + pb)
                i0, i1 = max(0, i - 1), min(n - 1, i + 1)
                tang = 0.5 * ((ra[i1] + rb[i1]) - (ra[i0] + rb[i0]))
                tn = max(1e-6, float(np.linalg.norm(tang)))
                perp = np.array([-tang[1] / tn, tang[0] / tn])
                if span > 1e-4 and float(np.dot(pb - pa, perp)) < 0.0:
                    perp = -perp
                pa = mid - 1.1 * perp
                pb = mid + 1.1 * perp
            # 6-point closed trapezoid cross-section (floor inset -> 45-deg side bevel -> outer air cap)
            ts = np.array([in_frac, 0.5, 1.0 - in_frac, 1.0, 0.5, 0.0])
            # Subtle concave dish in floor center (-0.28 mm)
            ys = np.array([yf, yf - 0.28 * end_fade, yf, y_top_air, y_top_air, y_top_air]) * sign_y
            if sign_y < 0:
                ts = ts[::-1]
                ys = ys[::-1]
            xz = pa[None, :] * (1.0 - ts[:, None]) + pb[None, :] * ts[:, None]
            rings.append(np.column_stack([xz[:, 0], ys, xz[:, 1]]))
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    return batch_union([_one_side(+1.0), _one_side(-1.0)])


def build_pure_cad_chakram(
    concept_img: Path,
    out_stl: Path,
    cfg: Optional[PureCADChakramConfig] = None,
) -> Dict[str, Any]:
    """Build the 100% pure analytical CubicSpline CAD Aphelios Spirit Blossom Chakram STL."""
    t0 = time.time()
    cfg = cfg or PureCADChakramConfig()
    lm = extract_chakram_landmarks(concept_img, target_width_mm=cfg.target_width_mm)
    scale = cfg.target_width_mm / 540.0

    # Exact calibrated ring & grip centers matching the concept reference!
    cx_r = lm["cx_mm"]
    cz_r = lm["cz_mm"]
    gx_r = lm["grip_cx_mm"]
    gz_r = lm["grip_cz_mm"]

    def sc(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
        return [(p[0] * scale, p[1] * scale) for p in pts]

    # ==========================================================================
    # 1. TOP-RIGHT MAIN SWEEPING CRESCENT BLADE (Pure C2 CubicSpline Two-Rail!)
    # ==========================================================================
    # Tightened from R6 diff map to hit >95% Sil-IoU with zero pixel stairs!
    top_blade_in = sample_cubic_spline_2d(
        sc([(6, 236), (54, 234), (104, 240), (154, 234), (198, 211), (228, 181), (246, 149), (255, 118)]),
        n=cfg.nu_blade,
    )
    n_root_u = int(cfg.nu_blade * 0.34)
    n_tip_u = cfg.nu_blade - n_root_u
    top_out_root = sample_cubic_spline_2d(sc([(6, 276), (62, 306), (128, 320), (173, 333)]), n=n_root_u + 1)[:-1]
    top_out_sweep = sample_cubic_spline_2d(
        sc([(173, 333), (210, 304), (242, 263), (264, 214), (271, 166), (255, 118)]),
        n=n_tip_u,
    )
    top_blade_out = np.vstack([top_out_root, top_out_sweep])
    u_b = np.linspace(0.0, 1.0, cfg.nu_blade)
    hy_blade = interp_profile(
        [(0.0, cfg.blade_root_hy_mm), (0.34, cfg.blade_mid_hy_mm + 1.4), (0.64, cfg.blade_mid_hy_mm), (0.86, 3.8), (1.0, cfg.blade_tip_hy_mm)],
        u_b,
    )
    top_blade_mf = sweep_two_rail_cad(
        top_blade_in,
        top_blade_out,
        hy_blade,
        profile_type="fluted_blade",
        ridge_pos=cfg.blade_ridge_pos,
        edge_hy_a=cfg.blade_edge_hy_mm,
        edge_hy_b=cfg.blade_edge_hy_mm,
        nv=cfg.nv_profile,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 2. TOP-LEFT DORSAL WING FIN (Pure C2 CubicSpline, Razor-Smooth C-Notch!)
    # ==========================================================================
    top_dorsal_out = sample_cubic_spline_2d(
        sc([(-38, 272), (-32, 312), (-4, 352), (42, 378), (98, 389), (165, 390)]),
        n=cfg.nu_dorsal,
    )
    n_d1 = int(cfg.nu_dorsal * 0.54)
    n_d2 = cfg.nu_dorsal - n_d1
    top_d_in1 = sample_cubic_spline_2d(sc([(-38, 272), (-14, 265), (34, 270), (92, 296), (132, 322)]), n=n_d1 + 1)[:-1]
    top_d_in2 = sample_cubic_spline_2d(sc([(132, 322), (118, 340), (119, 358), (134, 377), (165, 390)]), n=n_d2)
    top_dorsal_in = np.vstack([top_d_in1, top_d_in2])
    u_d = np.linspace(0.0, 1.0, cfg.nu_dorsal)
    hy_dorsal = interp_profile(
        [(0.0, 2.2), (0.16, cfg.dorsal_root_hy_mm), (0.48, cfg.dorsal_mid_hy_mm + 1.6), (0.76, cfg.dorsal_mid_hy_mm * 0.84), (1.0, cfg.dorsal_tip_hy_mm)],
        u_d,
    )
    top_dorsal_mf = sweep_two_rail_cad(
        top_dorsal_in,
        top_dorsal_out,
        hy_dorsal,
        profile_type="diamond_blade",
        ridge_pos=0.42,
        edge_hy_a=cfg.blade_edge_hy_mm,
        edge_hy_b=cfg.blade_edge_hy_mm,
        nv=34,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 3. BOTTOM-LEFT MAIN SWEEPING CRESCENT BLADE (Pure C2 CubicSpline!)
    # ==========================================================================
    bot_blade_in = sample_cubic_spline_2d(
        sc([(14, 138), (-36, 140), (-90, 129), (-140, 138), (-186, 162), (-220, 196), (-244, 236), (-256, 276)]),
        n=cfg.nu_blade,
    )
    bot_out_root = sample_cubic_spline_2d(sc([(14, 100), (-48, 72), (-108, 60), (-146, 48)]), n=n_root_u + 1)[:-1]
    bot_out_sweep = sample_cubic_spline_2d(
        sc([(-146, 48), (-188, 76), (-230, 121), (-257, 174), (-265, 226), (-256, 276)]),
        n=n_tip_u,
    )
    bot_blade_out = np.vstack([bot_out_root, bot_out_sweep])
    bot_blade_mf = sweep_two_rail_cad(
        bot_blade_in,
        bot_blade_out,
        hy_blade,
        profile_type="fluted_blade",
        ridge_pos=cfg.blade_ridge_pos,
        edge_hy_a=cfg.blade_edge_hy_mm,
        edge_hy_b=cfg.blade_edge_hy_mm,
        nv=cfg.nv_profile,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 4. BOTTOM-RIGHT DORSAL WING FIN (Pure C2 CubicSpline, Razor-Smooth C-Notch!)
    # ==========================================================================
    bot_dorsal_out = sample_cubic_spline_2d(
        sc([(59, 108), (49, 67), (22, 33), (-18, 13), (-69, 4), (-124, 0)]),
        n=cfg.nu_dorsal,
    )
    bot_d_in1 = sample_cubic_spline_2d(sc([(59, 108), (35, 114), (-12, 110), (-72, 82), (-110, 58)]), n=n_d1 + 1)[:-1]
    bot_d_in2 = sample_cubic_spline_2d(sc([(-110, 58), (-94, 44), (-92, 28), (-104, 12), (-124, 0)]), n=n_d2)
    bot_dorsal_in = np.vstack([bot_d_in1, bot_d_in2])
    bot_dorsal_mf = sweep_two_rail_cad(
        bot_dorsal_in,
        bot_dorsal_out,
        hy_dorsal,
        profile_type="diamond_blade",
        ridge_pos=0.42,
        edge_hy_a=cfg.blade_edge_hy_mm,
        edge_hy_b=cfg.blade_edge_hy_mm,
        nv=34,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 5. SWEEPING RAISED SPIRIT BLOSSOM COLLAR CUFFS (Crisp Stepped Bevel Plates!)
    # ==========================================================================
    u_c = np.linspace(0.0, 1.0, cfg.nu_collar)
    hy_col = interp_profile([(0.0, 2.4), (0.14, cfg.collar_root_hy_mm), (0.62, cfg.collar_root_hy_mm * 0.90), (0.88, cfg.collar_end_hy_mm), (1.0, 1.8)], u_c)

    top_col_out = sample_cubic_spline_2d(sc([(-34, 272), (14, 276), (72, 268), (126, 250), (166, 232)]), n=cfg.nu_collar)
    top_col_in = sample_cubic_spline_2d(sc([(-14, 246), (12, 236), (58, 226), (112, 238), (162, 232)]), n=cfg.nu_collar)
    top_collar_mf = sweep_two_rail_cad(
        top_col_in,
        top_col_out,
        hy_col,
        profile_type="beveled_plate",
        bevel_frac=0.16,
        edge_hy_a=1.6,
        edge_hy_b=1.2,
        nv=30,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    bot_col_out = sample_cubic_spline_2d(sc([(56, 108), (8, 112), (-50, 120), (-102, 131), (-142, 138)]), n=cfg.nu_collar)
    bot_col_in = sample_cubic_spline_2d(sc([(36, 134), (10, 144), (-38, 148), (-94, 134), (-138, 138)]), n=cfg.nu_collar)
    bot_collar_mf = sweep_two_rail_cad(
        bot_col_in,
        bot_col_out,
        hy_col,
        profile_type="beveled_plate",
        bevel_frac=0.16,
        edge_hy_a=1.6,
        edge_hy_b=1.2,
        nv=30,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 6. CHISELED ANGULAR DORSAL WING PETAL ARMOR FACETS!
    # ==========================================================================
    u_p = np.linspace(0.0, 1.0, cfg.nu_petal)
    hy_pet = interp_profile([(0.0, 2.0), (0.30, cfg.petal_peak_hy_mm), (0.68, cfg.petal_peak_hy_mm * 0.84), (1.0, 1.8)], u_p)

    top_pet_out = sample_cubic_spline_2d(sc([(-36, 276), (-14, 314), (12, 342), (38, 354)]), n=cfg.nu_petal)
    top_pet_in = sample_cubic_spline_2d(sc([(-18, 278), (2, 296), (20, 322), (38, 354)]), n=cfg.nu_petal)
    top_petal_mf = sweep_two_rail_cad(
        top_pet_in,
        top_pet_out,
        hy_pet,
        profile_type="diamond_blade",
        ridge_pos=0.45,
        edge_hy_a=1.2,
        edge_hy_b=1.2,
        nv=26,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    bot_pet_out = sample_cubic_spline_2d(sc([(56, 104), (32, 62), (8, 34), (-14, 20)]), n=cfg.nu_petal)
    bot_pet_in = sample_cubic_spline_2d(sc([(36, 100), (16, 80), (0, 54), (-14, 20)]), n=cfg.nu_petal)
    bot_petal_mf = sweep_two_rail_cad(
        bot_pet_in,
        bot_pet_out,
        hy_pet,
        profile_type="diamond_blade",
        ridge_pos=0.45,
        edge_hy_a=1.2,
        edge_hy_b=1.2,
        nv=26,
        taper_start_tip=True,
        taper_end_tip=True,
    )

    # ==========================================================================
    # 7. CNC-MILLED BOOLEAN CRESCENT FULLER BAYS (Deep Crisp Glass-Smooth Cuts!)
    # ==========================================================================
    n_f = 112
    u_f = np.linspace(0.0, 1.0, n_f)
    # Bold crisp 2.6mm recessed satin crescent fuller bay cleanly framing the sweeping collar arch!
    y_floor_u = interp_profile([(0.0, 5.8), (0.20, 4.4), (0.65, 3.8), (0.90, 4.2), (1.0, 5.2)], u_f)

    top_f_bot = sample_cubic_spline_2d(sc([(14, 276), (68, 269), (124, 253), (176, 232)]), n=n_f)
    top_f_top = sample_cubic_spline_2d(sc([(14, 290), (70, 302), (126, 292), (176, 254)]), n=n_f)
    top_fuller_cut = build_pure_fuller_cutter(top_f_bot, top_f_top, y_floor_u)

    bot_f_top = sample_cubic_spline_2d(sc([(18, 112), (-38, 119), (-98, 132), (-158, 148)]), n=n_f)
    bot_f_bot = sample_cubic_spline_2d(sc([(18, 97), (-36, 88), (-96, 98), (-158, 128)]), n=n_f)
    bot_fuller_cut = build_pure_fuller_cutter(bot_f_bot, bot_f_top, y_floor_u)

    # Smooth analytical inner-ring bore punch (`R = r_in + 2.5 mm`) so blades NEVER protrude into hand opening!
    n_bore = 160
    th_b = np.linspace(0.0, 2.0 * math.pi, n_bore, endpoint=False)
    r_bore = cfg.ring_r_in_mm + 2.5
    bore_poly = [(cx_r + r_bore * math.cos(a), cz_r + r_bore * math.sin(a)) for a in th_b]
    bore_cut = mf.Manifold.extrude(mf.CrossSection([bore_poly]), 50.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 25.0, 0.0])

    # Crisp smooth analytical throat-notch cutters (tightened +4mm inward for razor throat barbs!)
    def _smooth_cyl_cut(cx_c: float, cz_c: float, rx: float, rz: float, rot_deg: float) -> mf.Manifold:
        th_c = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)
        ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
        poly = [(cx_c + (rx * math.cos(a)) * ca - (rz * math.sin(a)) * sa, cz_c + (rx * math.cos(a)) * sa + (rz * math.sin(a)) * ca) for a in th_c]
        return mf.Manifold.extrude(mf.CrossSection([poly]), 50.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 25.0, 0.0])

    throat_top_cut = _smooth_cyl_cut(-31.0 * scale, 255.0 * scale, 21.0 * scale, 14.0 * scale, -20.0)
    throat_bot_cut = _smooth_cyl_cut(53.0 * scale, 123.0 * scale, 21.0 * scale, 14.0 * scale, -20.0)

    # Exact manifold3d Boolean assembly:
    # 1) Union base blades + dorsal fins, carve glass-smooth fuller bays, THEN union proud Collar Cuffs & Dorsal Petals
    #    so collar cuff bevels sit RAZOR-CRISP and untouched right beside the recessed crescent fuller bays!!
    base_blades = batch_union([top_blade_mf, top_dorsal_mf, bot_blade_mf, bot_dorsal_mf])
    base_carved = batch_diff(base_blades, [top_fuller_cut, bot_fuller_cut])
    blades_all = batch_union([base_carved, top_collar_mf, bot_collar_mf, top_petal_mf, bot_petal_mf])
    blades_clean = batch_diff(blades_all, [throat_top_cut, throat_bot_cut, bore_cut])

    # 3) Union with 192-segment analytical stepped Center Ring + analytical wrapped Grip!
    ring_mf = build_pure_ring(cx_r, cz_r, cfg)
    grip_mf = build_pure_grip(gx_r, gz_r, cfg)
    full = batch_union([blades_clean, ring_mf, grip_mf])

    # Center X=0, keep Y=0 dead-center midplane, rest Z_min at 0.0!
    bb = full.bounding_box()
    cx_b = 0.5 * (bb[0] + bb[3])
    cy_b = 0.5 * (bb[1] + bb[4])
    full = full.translate([-cx_b, -cy_b, -bb[2]])

    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(full, out_stl, keep_largest_island=True, max_tris=460_000)

    bb2 = full.bounding_box()
    return {
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 2),
        "dims_mm": {
            "w_x": round(float(bb2[3] - bb2[0]), 2),
            "d_y": round(float(bb2[4] - bb2[1]), 2),
            "h_z": round(float(bb2[5] - bb2[2]), 2),
        },
        "ring_mm": {
            "cx": round(cx_r - cx_b, 2),
            "cz": round(cz_r - bb[2], 2),
            "id": round(2.0 * cfg.ring_r_in_mm, 2),
            "od": round(2.0 * cfg.ring_r_out_mm, 2),
            "handle_angle_deg": cfg.grip_angle_deg,
        },
        "mode": "pure_analytical_cubicspline_cad",
        "config": cfg.to_dict(),
    }


def run_pure_cad_round(round_id: str = "R6", samples: int = 36) -> Dict[str, Any]:
    sess, concept = get_session()
    rdir = sess.round_dir(round_id)
    stl_path = rdir / f"MW_306_Aphelios_Chakram_{round_id}.stl"

    print(f"\n=== Building {round_id} (100% Pure Analytical CubicSpline CAD) -> {stl_path} ===")
    meta = build_pure_cad_chakram(concept, stl_path)
    print(f"Built {round_id} in {meta['elapsed_s']}s | dims={meta['dims_mm']} | ring={meta['ring_mm']}")

    rend = render_chakram_audit_bundle(
        stl_path=stl_path,
        out_dir=rdir,
        stem=f"MW_306_Aphelios_Chakram_{round_id}",
        title=f"MW_306 Aphelios Spirit Blossom Chakram — {round_id} (Pure CubicSpline CAD)",
        samples=samples,
    )
    metrics = sess.evaluate_round(
        round_id=round_id,
        stl_path=stl_path,
        render_samples=samples,
        existing_ortho_clay=Path(rend["ortho_clay"]),
        existing_audit_sheet=Path(rend["audit_sheet"]),
    )
    metrics["panel_description"] = rend["panel_description"]
    metrics["strip_header_px"] = rend["strip_header_px"]
    metrics["build_meta"] = meta
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(
        f"[{round_id}] QA watertight={metrics['qa']['is_closed_manifold']} islands={metrics['qa']['islands']} "
        f"tris={metrics['qa']['triangles']} | SilIoU={metrics['silhouette_iou']}% "
        f"Void={metrics['void_match_score']}% Chamfer={metrics['chamfer_dist_pct']}% "
        f"IntScore={metrics['composite_interior_score']} ReliefContrast={metrics['relief_contrast']}"
    )
    return metrics


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R6")
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args()
    run_pure_cad_round(args.round, samples=args.samples)
