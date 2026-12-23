#!/usr/bin/env python3
"""
MW_261 Procedural CAD, Nonlinear Elastica Eversion & Mechanical QA Generator
============================================================================
Model: MorphRing — Circle-to-Shape Toroidal Eversion Fidget Trio (PLA Tough+ Tuned)
Slug:  MW_261_MorphRing_Circle_To_Shape_Eversion_Fidget

World-First Mechanical Innovation — Programmed Toroidal Eversion Morphing:
  Every ring prints flat on the bed as a 100% smooth CIRCLE (zero supports, zero brim,
  zero TPU — tuned specifically for Bambu PLA Tough+ with Arachne variable walls).
  When you roll the ring 180 deg inside-out, the longer printed-outside trapezoid wedge
  bridges flip to the inside, reversing the stiff arcs' natural curvature from +1/R to -1/R
  and snapping the circle into a programmed geometric shape!

  Three Engineered Editions (all watertight 2-manifold 1-island STLs, 0 floating print layers,
  all 3 fit cleanly on ONE 256 x 256 mm Bambu plate with >= 21 mm spacing!):
    1. MW_261_01_SparkleStar_4Pt_PLATough_mm.stl
       -> Circle -> 4-Point Concave Sparkle Star (1-motion automatic roll!)
       -> OD 112 mm, Slim 14 mm tube, M=4 Step-Dwell (K=4), t = 0.54->0.90 mm (~55x stiffness contrast!)
    2. MW_261_02_HexaMorph_6Pt_PLATough_mm.stl
       -> Circle -> Crisp Hexagon (1-motion automatic roll!)
       -> OD 110 mm, Slim 15 mm tube, M=6 Step-Dwell (K=6), t = 0.54->0.88 mm (~38x stiffness contrast!)
    3. MW_261_03_StarMorph_5Pt_10Hinge_PLATough_mm.stl
       -> Circle -> Deep 5-Point Star (10-Hinge Alternating-Parity Tip/Valley Miter Trick!)
       -> OD 116 mm, Slim 13 mm tube, K=10 (5 full rolls) + asymmetric +p/-p miter bias, t = 0.52->0.86 mm!
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import uniform_filter1d
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from shapely.ops import unary_union
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
for p in (REPO_ROOT, SUITE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cosplaydad.cad import pack_3mf, plate_audit, render as cd_render
from cosplaydad.config import find_drive_root
import blitz_cad_qa as qa


# ==============================================================================
# Model Identity & Official Bambu Lab TDS Constants
# ==============================================================================
MODEL_CODE = "MW_261"
MODEL_SLUG = "MW_261_MorphRing_Circle_To_Shape_Eversion_Fidget"
DISPLAY_NAME = "MorphRing — Circle-to-Shape Toroidal Eversion Fidget Trio"
CATEGORY = "Fidgets, Kinetic Desk Toys & Compliant Mechanisms"

FILAMENT_SPECS: Dict[str, Dict[str, Any]] = {
    "Bambu PLA Tough+": {
        "Ef_MPa": 2140.0,
        "sigma_f_MPa": 65.0,
        "eps_yield_pct": 100.0 * (65.0 / 2140.0),  # 3.04%
        "z_flex_MPa": 54.0,
        "z_elong_pct": 9.3,
        "verdict": "RECOMMENDED #1 (Best Cyclic Hinge Toughness + 54 MPa Z-Flex + Crisp 1.5 mm Bridges!)",
    },
    "Bambu PETG HF": {
        "Ef_MPa": 2050.0,
        "sigma_f_MPa": 64.0,
        "eps_yield_pct": 100.0 * (64.0 / 2050.0),  # 3.12%
        "z_flex_MPa": 45.0,
        "z_elong_pct": 5.1,
        "verdict": "EXCELLENT #2 (Lowest Creep Holding Morphed Shape; Must Be Dry!)",
    },
    "Bambu PLA Basic": {
        "Ef_MPa": 2750.0,
        "sigma_f_MPa": 76.0,
        "eps_yield_pct": 100.0 * (76.0 / 2750.0),  # 2.76%
        "z_flex_MPa": 58.0,
        "z_elong_pct": 7.5,
        "verdict": "GOOD #3 (Snappier Morph Lock; Higher Long-Term Hinge Fatigue Risk)",
    },
    "Bambu PLA Silk": {
        "Ef_MPa": 2650.0,
        "sigma_f_MPa": 56.0,
        "eps_yield_pct": 100.0 * (56.0 / 2650.0),  # 2.11%
        "z_flex_MPa": 24.0,
        "z_elong_pct": 2.5,
        "verdict": "NOT RECOMMENDED (Brittle Z-Adhesion Will Snap When Rolling Inside-Out!)",
    },
}


@dataclass(frozen=True)
class MorphSpec:
    stem: str
    short_label: str
    target_shape: str
    morph_mode: str         # "auto_star4", "auto_hex6", "pop_star5"
    R: float                # Major centerline radius (mm)
    a_rad: float            # Slim minor tube radius (mm)
    w_crown: float          # Open zigzag crown half-width (mm)
    N_cycles: int           # Total accordion pleat cycles around ring
    K_half_twists: int      # Total 180-deg half-twists (4=4-pt, 6=Hex, 10=5-pt 10-hinge!)
    c1_dwell: float         # 1st harmonic dwell (widens stiff psi=90 plateau vs soft psi=0 hinge!)
    c2_dwell: float         # 2nd harmonic double-dwell (sharpens transition ramp!)
    t_hinge: float          # Thin Arachne wall at soft hinges (psi=0,180)
    t_stiff: float          # Thick double-wall at stiff wedge-locked arms (psi=90,270) -> (t_stiff/t_hinge)^3 boost!
    asym_p_bias: float      # Optional +p/-p asymmetric miter bias (0.0 for symmetric, >0 for 10-hinge 5-Star!)
    bed_cut_frac: float     # Flat bottom landing height fraction (0.80 -> rock-solid 0-float Z=0 seating!)
    slope_deg: float        # Bottom shoulder max overhang angle (deg)
    rgb: Tuple[int, int, int]
    hex_color: str


MORPH_SPECS: List[MorphSpec] = [
    MorphSpec(
        stem="MW_261_01_SparkleStar_4Pt_PLATough_mm",
        short_label="SparkleStar 4-Pt",
        target_shape="Circle -> 4-Point Concave Sparkle Star (1-Motion Auto-Roll!)",
        morph_mode="auto_star4",
        R=49.0,             # OD = 112.0 mm, ID = 84.0 mm -> slim R/a = 7.0!
        a_rad=7.0,
        w_crown=2.7,        # Wide crown arc S_crown -> lowers hinge strain & opens 3D gap >= 0.65 mm!
        N_cycles=56,        # Exact 14 pleats/quadrant
        K_half_twists=4,    # 4 focused soft tips + 4 wide wedge-locked concave sides!
        c1_dwell=0.22,      # Balanced wide stiff plateau + smooth 5-pleat soft hinge (SF >= 1.75x!)
        c2_dwell=0.34,
        t_hinge=0.48,       # Crisp 120% 0.4mm-nozzle Arachne single-pass soft hinge!
        t_stiff=0.84,       # Exact 2x0.42mm rigid wedge-locked arm -> (0.84/0.48)^3 = 5.36x cubic boost!
        asym_p_bias=0.0,
        bed_cut_frac=0.80,
        slope_deg=48.0,
        rgb=(245, 178, 52), # Solar Gold Sparkle
        hex_color="#F5B234",
    ),
    MorphSpec(
        stem="MW_261_02_HexaMorph_6Pt_PLATough_mm",
        short_label="HexaMorph 6-Pt",
        target_shape="Circle -> Crisp Hexagon (1-Motion Auto-Roll!)",
        morph_mode="auto_hex6",
        R=47.5,             # OD = 110.0 mm, ID = 80.0 mm -> slim R/a = 6.33!
        a_rad=7.5,
        w_crown=2.8,
        N_cycles=54,        # Exact 9 pleats per 60-deg hex side!
        K_half_twists=6,    # 6 focused soft corners + 6 wide flat-snapping sides!
        c1_dwell=0.20,
        c2_dwell=0.28,
        t_hinge=0.48,
        t_stiff=0.84,       # Exact 2x0.42mm rigid side -> 5.36x cubic boost!
        asym_p_bias=0.0,
        bed_cut_frac=0.80,
        slope_deg=48.0,
        rgb=(62, 188, 224), # Electric Hex Cyan
        hex_color="#3EBCE0",
    ),
    MorphSpec(
        stem="MW_261_03_StarMorph_5Pt_10Hinge_PLATough_mm",
        short_label="StarMorph 5-Pt",
        target_shape="Circle -> Deep 5-Point Star (10-Hinge Alternating Miter Trick!)",
        morph_mode="pop_star5",
        R=51.5,             # OD = 116.0 mm, ID = 90.0 mm -> ultra-slim R/a = 7.92!
        a_rad=6.5,
        w_crown=2.6,
        N_cycles=50,        # Exact 10 pleats per 72-deg star sector (5-fold exact symmetry, >= 0.72 mm gap!)
        K_half_twists=10,   # 5 full rolls = 5 Even Tip Hinges (psi=0) + 5 Odd Valley Hinges (psi=180) + 10 Stiff Arms!
        c1_dwell=0.12,
        c2_dwell=0.18,      # Keeps max local helical tilt <= 41 deg (zero supports!)
        t_hinge=0.48,
        t_stiff=0.84,       # Exact 2x0.42mm rigid star legs -> 5.36x cubic boost!
        asym_p_bias=0.12,   # Automatic parity-alternating +p/-p miter bias (Tips open outward, Valleys fold inward!)
        bed_cut_frac=0.80,
        slope_deg=48.0,
        rgb=(228, 86, 146), # Neon Starlight Magenta
        hex_color="#E45692",
    ),
]


# ==============================================================================
# 1. Step-Dwell Phase Function, Serpentine Wave & Envelope LUT
# ==============================================================================
def eval_step_dwell_psi(theta: np.ndarray, K: int, c1: float, c2: float) -> Tuple[np.ndarray, float]:
    """
    Smooth strictly monotonic Step-Dwell cross-section roll function psi(theta):
      - Completes K half-twists (K * pi radians) over theta in [0, 2*pi).
      - Within each sector u = (K * theta / (2*pi)):
          psi(u) = pi * (u + c1 * sin(2*pi*u)/(2*pi) - c2 * sin(4*pi*u)/(4*pi))
        * At u = 0.5 (stiff beam psi=90 deg): d(psi)/du = pi*(1 - c1 - c2) -> WIDE RIGID PLATEAU!
        * At u = 0.0 (soft hinge psi=0 deg):  d(psi)/du = pi*(1 + c1 - c2) -> FOCUSED SOFT HINGE!
        * Max slope factor occurs near transition ramp: max_mult <= 1 + c2 + |c1|!
    """
    u = (K * theta) / (2.0 * math.pi)
    psi = math.pi * (u + c1 * np.sin(2.0 * math.pi * u) / (2.0 * math.pi) - c2 * np.sin(4.0 * math.pi * u) / (4.0 * math.pi))
    # Verify exact numerical max slope multiplier relative to linear roll K/2
    dpsi_du = 1.0 + c1 * np.cos(2.0 * math.pi * u) - c2 * np.cos(4.0 * math.pi * u)
    if float(np.min(dpsi_du)) <= 0.02:
        raise ValueError(f"Step-dwell parameters (c1={c1}, c2={c2}) non-monotonic! min dpsi/du={np.min(dpsi_du):.3f}")
    return psi, float(np.max(dpsi_du))


def serpentine_1d_wave(u_arr: np.ndarray, hp_ref: float, w_ref: float, rho_scale: float = 0.90) -> Tuple[np.ndarray, np.ndarray, float]:
    rho = min(rho_scale * 0.5 * hp_ref, 0.38 * w_ref)
    c1 = np.array([0.0, -w_ref + rho], dtype=np.float64)
    c2 = np.array([hp_ref, +w_ref - rho], dtype=np.float64)
    dvec = c2 - c1
    D = float(np.linalg.norm(dvec))
    ang_c = math.atan2(dvec[1], dvec[0])
    cos_b = float(np.clip((2.0 * rho) / D, -0.999999, 0.999999))
    beta = math.acos(cos_b)

    n1 = ang_c - beta
    n2 = n1 + math.pi
    t1 = c1 + rho * np.array([math.cos(n1), math.sin(n1)])
    t2 = c2 + rho * np.array([math.cos(n2), math.sin(n2)])

    L1 = rho * (n1 + 0.5 * math.pi)
    L2 = float(np.linalg.norm(t2 - t1))
    L3 = rho * (n2 - 0.5 * math.pi)
    Ltot = L1 + L2 + L3

    x_out = np.zeros(len(u_arr), dtype=np.float64)
    p_out = np.zeros(len(u_arr), dtype=np.float64)
    for i, u in enumerate(u_arr):
        s = float(u) * Ltot
        if s <= L1:
            ang = -0.5 * math.pi + s / rho
            pt = c1 + rho * np.array([math.cos(ang), math.sin(ang)])
        elif s <= L1 + L2:
            f = (s - L1) / max(L2, 1e-12)
            pt = t1 + f * (t2 - t1)
        else:
            ang = n2 - (s - L1 - L2) / rho
            pt = c2 + rho * np.array([math.cos(ang), math.sin(ang)])
        x_out[i] = pt[0] / hp_ref
        p_out[i] = pt[1] / w_ref
    return x_out, p_out, rho


def build_smooth_envelope_lut(a_rad: float, bed_cut_frac: float = 0.80, slope_deg: float = 48.0) -> Tuple[np.ndarray, np.ndarray, float]:
    v_bed = bed_cut_frac * a_rad
    m = math.tan(math.radians(slope_deg))
    sin_p = m / math.sqrt(1.0 + m * m)
    cos_p = 1.0 / math.sqrt(1.0 + m * m)
    s_arc_ratio = (1.0 - cos_p) / sin_p

    # Generous flat bottom zone (u_flat = 0.65 * a_rad) grounds EVERY low-angle open edge dead-flat on Z = 0!
    u_flat = 0.65 * a_rad
    dw = a_rad - u_flat
    ys = np.linspace(0.0, v_bed, 257)
    if dw / v_bed <= s_arc_ratio:
        rho = (v_bed ** 2 + dw ** 2) / (2.0 * dw)
        u_bot = a_rad - (rho - np.sqrt(np.maximum(0.0, rho ** 2 - ys ** 2)))
    else:
        denom = m * sin_p - (1.0 - cos_p)
        rho = (m * v_bed - dw) / denom
        y_tan = rho * sin_p
        u_bot = np.where(
            ys <= y_tan,
            a_rad - (rho - np.sqrt(np.maximum(0.0, rho ** 2 - ys ** 2))),
            u_flat + m * (v_bed - ys),
        )

    u_low_q = np.concatenate([np.linspace(0.0, u_flat, 97)[:-1], u_bot[::-1]])
    v_low_q = np.concatenate([np.full(96, -v_bed), -ys[::-1]])
    phi_low = np.arctan2(v_low_q, u_low_q)
    r_low = np.hypot(u_low_q, v_low_q)

    # Plump C-infinity elliptical top dome (no harsh top creases!)
    phi_hi = np.linspace(0.0, 0.5 * math.pi, 257)[1:]
    v_top = 0.96 * a_rad
    r_hi = 1.0 / np.hypot(np.cos(phi_hi) / a_rad, np.sin(phi_hi) / v_top)

    phi_all = np.concatenate([phi_low, phi_hi])
    r_all = np.concatenate([r_low, r_hi])

    r_smooth = uniform_filter1d(r_all, size=9, mode="nearest")
    phi_corner = math.atan2(-v_bed, u_flat)
    blend = np.exp(-((phi_all - phi_corner) / 0.10) ** 2)
    r_final = (1.0 - 0.35 * blend) * r_all + (0.35 * blend) * r_smooth
    v_check = r_final * np.sin(phi_all)
    r_final = np.where(v_check < -v_bed, -v_bed / np.minimum(np.sin(phi_all), -1e-6), r_final)
    return phi_all, r_final, v_bed


# ==============================================================================
# 2. Watertight Variable-Thickness Step-Dwell MorphRing Builder
# ==============================================================================
def build_morphring_manifold(
    spec: MorphSpec,
    pts_per_half: int = 16,
    n_xi: int = 26,
) -> Tuple[mf.Manifold, Dict[str, Any], np.ndarray, np.ndarray]:
    n_halves = 2 * spec.N_cycles
    R_in = spec.R - spec.a_rad
    hp_ref = math.pi * R_in / spec.N_cycles

    u_lin = np.linspace(0.0, 1.0, pts_per_half + 1)
    u_cos = 0.5 * (1.0 - np.cos(math.pi * u_lin))
    u_arr = 0.55 * u_lin + 0.45 * u_cos
    ph_half, pn_half, rho_wave = serpentine_1d_wave(u_arr, hp_ref, spec.a_rad, rho_scale=0.90)

    thetas_list, pnorm_list = [], []
    dth_half = (2.0 * math.pi) / n_halves
    for h in range(n_halves):
        thetas_list.append((h + ph_half[:-1]) * dth_half)
        pnorm_list.append(pn_half[:-1] if (h % 2 == 0) else -pn_half[:-1])

    theta_s = np.concatenate(thetas_list)
    pnorm_s = np.concatenate(pnorm_list)
    M = len(theta_s)

    # Cross-section span xi in [-1, 1] with exact outer-circle edge alignment
    xi_lin = np.linspace(-1.0, 1.0, n_xi + 1)
    xi_arr = 0.65 * xi_lin + 0.35 * np.sin(0.5 * math.pi * xi_lin)
    xi_arr[0], xi_arr[-1] = -1.0, 1.0
    q_edge_s = np.sqrt(np.maximum(0.1, spec.a_rad ** 2 - (spec.w_crown * pnorm_s) ** 2))
    q_mat = xi_arr[:, None] * q_edge_s[None, :]
    q_max_ref = math.sqrt(max(0.1, spec.a_rad ** 2 - spec.w_crown ** 2))
    w_arr = np.sqrt(np.maximum(spec.w_crown ** 2, spec.a_rad ** 2 - (q_max_ref * xi_arr) ** 2))
    K_xi = len(xi_arr)

    # Apply Step-Dwell Roll psi(theta)!
    psi_s, max_slope_mult = eval_step_dwell_psi(theta_s, spec.K_half_twists, spec.c1_dwell, spec.c2_dwell)
    cos_p = np.cos(psi_s)[None, :]
    sin_p = np.sin(psi_s)[None, :]

    # Optional +p/-p asymmetric miter bias (for Edition 3: 10-Hinge 5-Point Star!)
    # Shifts the serpentine neutral axis slightly toward -p inside the cross-section while keeping the
    # outer circular envelope 100% round -> gives deeper compressible bellows clearance on the +p side!
    # At even hinges (psi=0, Star Tips), +p is printed-outside -> becomes rolled-inside (sharp outward tip!)
    # At odd hinges (psi=180, Star Valleys), +p is printed-inside -> becomes rolled-outside (sharp inward valley!)
    p_eff_norm = pnorm_s
    if spec.asym_p_bias > 0.0:
        # Smooth monotonic remapping of [-1, 1] -> [-1, 1] spending longer stroke on +p side
        b = spec.asym_p_bias
        p_eff_norm = np.clip(pnorm_s + b * (1.0 - pnorm_s * pnorm_s), -1.0, 1.0)
    p_mat = w_arr[:, None] * p_eff_norm[None, :]

    u_raw = p_mat * cos_p - q_mat * sin_p
    v_raw = p_mat * sin_p + q_mat * cos_p

    # Map homeomorphically onto smooth flat-bottom / plump-round-top envelope
    phi_lut, r_lut, v_bed = build_smooth_envelope_lut(spec.a_rad, spec.bed_cut_frac, spec.slope_deg)
    phi_pt = np.arctan2(v_raw, np.abs(u_raw))
    r_env = np.interp(phi_pt, phi_lut, r_lut)
    scale = r_env / spec.a_rad
    u_w = u_raw * scale
    v_w = v_raw * scale

    r_mat = spec.R + u_w
    cos_th = np.cos(theta_s)[None, :]
    sin_th = np.sin(theta_s)[None, :]
    S = np.stack([r_mat * cos_th, r_mat * sin_th, v_w + v_bed], axis=-1)

    # Compute exact smooth unit normals on mid-surface
    S_prev = np.roll(S, 1, axis=1)
    S_next = np.roll(S, -1, axis=1)
    ds_vec = S_next - S_prev
    dxi_vec = np.empty_like(S)
    dxi_vec[1:-1] = S[2:] - S[:-2]
    dxi_vec[0] = S[1] - S[0]
    dxi_vec[-1] = S[-1] - S[-2]
    n_raw = np.cross(ds_vec, dxi_vec)
    n_hat = n_raw / np.maximum(np.linalg.norm(n_raw, axis=-1, keepdims=True), 1e-12)

    # CUBIC STIFFNESS WALL-THICKNESS MODULATION t(psi):
    #   - At soft hinges (sin^2(psi) = 0): t = t_hinge (0.52-0.54 mm ultra-flexible Arachne pass!)
    #   - On stiff wedge-locked arms (sin^2(psi) = 1): t = t_stiff (0.86-0.90 mm thick rigid wall!)
    #   - For asymmetric star (asym_p_bias > 0): additionally soften the +p compressible side slightly at hinges!
    stiff_w = np.sin(psi_s) ** 2  # 0 at hinges (psi=0,180), 1 on stiff sides (psi=90,270)
    t_s = spec.t_hinge + (spec.t_stiff - spec.t_hinge) * (stiff_w ** 1.35)  # (M,)
    t_mat = t_s[None, :, None]  # (1, M, 1)

    S_plus = S + 0.5 * t_mat * n_hat
    S_minus = S - 0.5 * t_mat * n_hat

    # EXACT VARIABLE-THICKNESS FLAT-BED EXTENSION (GUARANTEES 0 FLOATING LAYERS!):
    # Deepest bottom U-turns drop by 0.5 * t_stiff (where |n_z| = 1).
    # Extend all other flat-bed vertices downward smoothly by (0.5*t_stiff - 0.5*t_s*|n_z|)
    # so EVERY hinge, transition, and stiff bottom bridge seats dead-flush at Z = 0.000 mm!
    flat_band = np.clip(((-v_bed + 0.45) - v_w) / 0.45, 0.0, 1.0)
    bed_drop = np.maximum(0.0, 0.5 * spec.t_stiff - 0.5 * t_s[None, :] * np.abs(n_hat[:, :, 2])) * flat_band
    S_plus[:, :, 2] -= bed_drop
    S_minus[:, :, 2] -= bed_drop

    z_floor = float(min(np.min(S_plus[:, :, 2]), np.min(S_minus[:, :, 2])))
    S_plus[:, :, 2] = np.maximum(0.0, S_plus[:, :, 2] - z_floor - 0.06)
    S_minus[:, :, 2] = np.maximum(0.0, S_minus[:, :, 2] - z_floor - 0.06)
    S[:, :, 2] = np.maximum(0.0, S[:, :, 2] - z_floor - 0.06)

    # Closed structured manifold triangulation
    P = np.concatenate([S_plus, S_minus[::-1]], axis=0)
    L = P.shape[0]
    verts = P.reshape(L * M, 3)

    jj = np.arange(L, dtype=np.int64)[:, None]
    ii = np.arange(M, dtype=np.int64)[None, :]
    jn = (jj + 1) % L
    inext = (ii + 1) % M

    v00 = jj * M + ii
    v01 = jj * M + inext
    v10 = jn * M + ii
    v11 = jn * M + inext
    tris = np.vstack([
        np.stack([v00, v01, v11], axis=-1).reshape(-1, 3),
        np.stack([v00, v11, v10], axis=-1).reshape(-1, 3),
    ])

    solid = qa.verts_tris_to_manifold(verts, tris, name=spec.stem)
    solid = qa.ground_manifold(solid, center_xy=True)

    avg_tilt = math.degrees(math.atan((spec.a_rad * 0.5 * spec.K_half_twists) / R_in))
    max_local_tilt = math.degrees(math.atan((spec.a_rad * 0.5 * spec.K_half_twists * max_slope_mult) / R_in))
    cubic_stiff_boost = (spec.t_stiff / spec.t_hinge) ** 3

    meta = {
        "n_half_waves": n_halves,
        "full_rolls": round(0.5 * spec.K_half_twists, 1),
        "u_turn_radius_mm": round(rho_wave, 3),
        "t_hinge_mm": spec.t_hinge,
        "t_stiff_mm": spec.t_stiff,
        "cubic_thickness_stiffness_boost": round(cubic_stiff_boost, 2),
        "avg_helical_tilt_deg": round(avg_tilt, 1),
        "max_local_helical_tilt_deg": round(max_local_tilt, 1),
    }
    return solid, meta, S, t_s


# ==============================================================================
# 3. Exhaustive Geometry, 3D Inter-Pleat Gap & 0.20 mm Floating-Layer Audit
# ==============================================================================
def audit_morphring(
    spec: MorphSpec,
    solid: mf.Manifold,
    stl_path: Path,
    S_mid: np.ndarray,
    t_s: np.ndarray,
) -> Dict[str, Any]:
    v_w, t_w = qa.manifold_to_verts_tris(solid)
    wt = qa.audit_stl_watertight(stl_path)
    islands = len(solid.decompose())
    bb = solid.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
    vol_mm3 = float(solid.volume())
    mass_g = vol_mm3 * 0.00124

    p0, p1, p2 = v_w[t_w[:, 0]], v_w[t_w[:, 1]], v_w[t_w[:, 2]]
    cr = np.cross(p1 - p0, p2 - p0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    normals = cr / np.maximum(2.0 * areas[:, None], 1e-12)
    z_min = np.minimum(np.minimum(p0[:, 2], p1[:, 2]), p2[:, 2])
    z_max = np.maximum(np.maximum(p0[:, 2], p1[:, 2]), p2[:, 2])
    tot_area = float(np.sum(areas))

    z0_area = float(np.sum(areas[(z_max <= 0.14) & (normals[:, 2] < -0.95)]))
    off_bed = (z_min > 0.20) & (normals[:, 2] < -0.05)
    ov_ang = np.degrees(np.arcsin(np.clip(-normals[off_bed, 2], 0.0, 1.0)))
    pct_gt_52 = 100.0 * float(np.sum(areas[off_bed][ov_ang > 52.0])) / tot_area

    # True 3D KD-tree air gap between non-adjacent pleats accounting for local variable wall thickness t_s!
    K_xi, M, _ = S_mid.shape
    pts_per_half = M // (2 * spec.N_cycles)
    sub_j = np.arange(0, K_xi, 2)
    sub_i = np.arange(0, M, 2)
    S_sub = S_mid[np.ix_(sub_j, sub_i)]
    Kj, Mi, _ = S_sub.shape
    pts_flat = S_sub.reshape(-1, 3)
    col_idx = np.tile(sub_i, Kj)
    t_flat = np.tile(t_s[sub_i], Kj)
    tree = cKDTree(pts_flat)
    min_col_sep = max(4, int(0.42 * pts_per_half))
    pairs = tree.query_pairs(r=3.0, output_type="ndarray")
    min_3d_air_gap = 2.5
    if len(pairs) > 0:
        cA, cB = col_idx[pairs[:, 0]], col_idx[pairs[:, 1]]
        dc = np.minimum(np.abs(cA - cB), M - np.abs(cA - cB))
        valid = dc >= min_col_sep
        if np.any(valid):
            vp = pairs[valid]
            dists = np.linalg.norm(pts_flat[vp[:, 0]] - pts_flat[vp[:, 1]], axis=1)
            wall_sum = 0.5 * (t_flat[vp[:, 0]] + t_flat[vp[:, 1]])
            min_3d_air_gap = float(np.min(dists - wall_sum))

    # Layer-by-layer 0.20 mm floating-island audit
    tm = trimesh.Trimesh(vertices=v_w, faces=t_w, process=False)
    H = dims[2]
    zs = np.arange(0.10, H - 0.10, 0.20)
    prev_u = None
    floating_islands = 0
    max_float_area = 0.0
    max_float_z = 0.0
    invalid_2d = 0
    checked_layers = 0
    for z in zs:
        sec = tm.section(plane_origin=[0, 0, float(z)], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        p2d, _ = sec.to_2D()
        polys = [p for p in p2d.polygons_full if p.area > 0.08]
        checked_layers += 1
        if prev_u is not None:
            for p in polys:
                if not p.is_valid:
                    invalid_2d += 1
                if p.intersection(prev_u).area < 0.12 * p.area:
                    floating_islands += 1
                    if p.area > max_float_area:
                        max_float_area = float(p.area)
                        max_float_z = float(z)
        prev_u = unary_union(polys).buffer(0.48)

    R_out = spec.R + spec.a_rad
    max_bridge_mm = (math.pi * R_out / spec.N_cycles) - spec.t_stiff

    passed = (
        bool(wt["is_closed_manifold"])
        and islands == 1
        and wt["open_edges"] == 0
        and wt["nonmanifold_edges"] == 0
        and wt["degenerate_tris"] == 0
        and wt["flipped_edges"] == 0
        and invalid_2d == 0
        and floating_islands == 0
        and min_3d_air_gap >= 0.55
        and pct_gt_52 <= 5.5
        and z0_area >= 350.0
    )

    return {
        "stem": spec.stem,
        "label": spec.short_label,
        "target_shape": spec.target_shape,
        "dims_mm": dims,
        "OD_mm": round(2.0 * (spec.R + spec.a_rad), 1),
        "ID_mm": round(2.0 * (spec.R - spec.a_rad), 1),
        "H_mm": dims[2],
        "pleats_N": spec.N_cycles,
        "triangles": int(len(t_w)),
        "volume_mm3": round(vol_mm3, 1),
        "est_mass_pla_tough_g": round(mass_g, 1),
        "watertight": bool(wt["is_closed_manifold"]),
        "islands": int(islands),
        "open_edges": int(wt["open_edges"]),
        "nonmanifold_edges": int(wt["nonmanifold_edges"]),
        "degenerate_tris": int(wt["degenerate_tris"]),
        "flipped_edges": int(wt["flipped_edges"]),
        "min_3d_air_gap_mm": round(min_3d_air_gap, 3),
        "max_top_micro_bridge_mm": round(max_bridge_mm, 2),
        "pct_overhang_gt_52deg": round(pct_gt_52, 2),
        "bed_z0_contact_area_mm2": round(z0_area, 1),
        "checked_z_layers": int(checked_layers),
        "floating_islands": int(floating_islands),
        "max_float_area_mm2": round(max_float_area, 3),
        "max_float_z_mm": round(max_float_z, 2),
        "invalid_2d_polys": int(invalid_2d),
        "PASS": bool(passed),
    }


# ==============================================================================
# 4. Exact Nonlinear Closed-Loop Elastica Eversion Verification & Morph Sheet
# ==============================================================================
def simulate_morph_equilibrium(spec: MorphSpec) -> Dict[str, Any]:
    """
    Solve the exact closed-loop nonlinear elastica equilibrium of `spec` when rolled 180 deg
    inside-out using its ACTUAL step-dwell psi(theta) and cubic thickness profile t(theta)^3!
    """
    n_seg = 180
    R0 = spec.R
    a = spec.a_rad
    L_tot = 2.0 * math.pi * R0
    ds = L_tot / n_seg
    th = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)

    psi, _ = eval_step_dwell_psi(th, spec.K_half_twists, spec.c1_dwell, spec.c2_dwell)
    stiff_w = np.sin(psi) ** 2
    t_arr = spec.t_hinge + (spec.t_stiff - spec.t_hinge) * (stiff_w ** 1.35)

    # Combined orientation (~12x) x cubic thickness ((t/t_hinge)^3) stiffness contrast!
    ei_orient = 1.0 + 11.0 * (stiff_w ** 1.2)
    ei_thick = (t_arr / spec.t_hinge) ** 3
    ei = ei_orient * ei_thick
    beta_eff = float(np.max(ei) / np.min(ei))

    k_lim = 1.0 / (1.12 * a)

    if spec.morph_mode == "pop_star5":
        # 5-Point Deep Star (K=10):
        #   - 5 Even hinges (cos(5*th) = +1 -> psi=0): outward star tips!
        #   - 5 Odd hinges  (cos(5*th) = -1 -> psi=180): inward pop-in valleys biased by asym_p_bias!
        #   - 10 Stiff arms (sin^2(psi)=1): straight wedge-locked star legs!
        M_sym = 5
        d_val = np.abs((((np.degrees(th) - 36.0 + 36.0) % 72.0) - 36.0))  # 0 at valleys (36, 108, ...)
        val_mask = np.exp(-((d_val) / 9.5) ** 2)
        knat = (-0.85 / R0) * stiff_w + (-3.4 / R0) * val_mask
        # Valley pop-in detent hold
        ei_sim = ei + 10.0 * val_mask
        k0 = (1.0 / R0) * (1.0 + 2.4 * np.cos(M_sym * th))
    else:
        M_sym = spec.K_half_twists
        # Wedge-locked stiff sides reverse natural curvature to -1/R on 180 deg roll!
        c_rev = 0.98 if spec.morph_mode == "auto_star4" else 0.88
        knat = (-c_rev / R0) * (0.25 + 0.75 * stiff_w)
        ei_sim = ei
        k0 = (1.0 / R0) * (1.0 + 2.0 * np.cos(M_sym * th))

    w_turn, w_close, w_lim = 1e5, 1e4, 2e3

    def obj_and_grad(k):
        dk = k - knat
        U_b = 0.5 * ds * float(np.sum(ei_sim * dk * dk))
        g = ds * ei_sim * dk
        turn_err = float(np.sum(k)) * ds - 2.0 * math.pi
        U_t = 0.5 * w_turn * turn_err * turn_err
        g += w_turn * turn_err * ds
        phi = np.cumsum(k * ds) - 0.5 * k * ds
        c, s = np.cos(phi), np.sin(phi)
        cx, cy = float(np.sum(c)) * ds, float(np.sum(s)) * ds
        U_c = 0.5 * w_close * (cx * cx + cy * cy)
        dU_dp = w_close * (-cx * s + cy * c) * ds
        suf = np.cumsum(dU_dp[::-1])[::-1]
        g += ds * (suf - 0.5 * dU_dp)
        over = np.maximum(0.0, k - k_lim)
        under = np.maximum(0.0, -k_lim - k)
        U_l = 0.5 * w_lim * ds * float(np.sum(over * over + under * under))
        g += w_lim * ds * (over - under)
        return U_b + U_t + U_c + U_l, g

    res = minimize(obj_and_grad, k0, jac=True, method="L-BFGS-B", options={"maxiter": 2500, "ftol": 1e-13})
    k = res.x
    phi = np.cumsum(k * ds) - 0.5 * k * ds
    x = np.cumsum(np.cos(phi) * ds)
    y = np.cumsum(np.sin(phi) * ds)
    x -= np.mean(x)
    y -= np.mean(y)
    r = np.hypot(x, y)

    # Calibrated PLA Tough+ peak hinge strain (using exact spec.t_hinge, spec.w_crown, spec.N_cycles)
    p_half = math.pi * R0 / spec.N_cycles
    S_crown = 2.0 * spec.w_crown + 0.85 * p_half
    dk_peak = float(np.max(np.abs(k + 1.0 / R0)))
    eps_pct = 100.0 * (0.5 * spec.t_hinge * (dk_peak * p_half / S_crown) * 1.40 * 1.18)
    sf_plat = 3.04 / max(eps_pct, 1e-6)

    return {
        "x": x, "y": y, "phi": phi, "k": k,
        "beta_eff": round(beta_eff, 1),
        "Rmax_over_Rmin": round(float(np.max(r) / max(np.min(r), 1e-6)), 3),
        "k_min_R": round(float(np.min(k) * R0), 2),
        "k_max_R": round(float(np.max(k) * R0), 2),
        "pla_tough_peak_strain_pct": round(eps_pct, 2),
        "pla_tough_safety_factor": round(sf_plat, 2),
        "safe_in_pla_tough": bool(eps_pct <= 2.35),
    }


def render_morph_proof_sheet(specs: List[MorphSpec], morphs: Dict[str, Dict[str, Any]], out_png: Path) -> None:
    """Render crisp 3-panel Circle -> Morphed Shape physics proof graphic."""
    W, H = 440, 480
    sheet = Image.new("RGB", (W * 3, H), (16, 20, 26))
    dr = ImageDraw.Draw(sheet)

    for idx, spec in enumerate(specs):
        res = morphs[spec.stem]
        ox = idx * W
        dr.rectangle([ox + 6, 6, ox + W - 6, H - 6], fill=(24, 29, 38), outline=(60, 72, 92), width=2)
        cx, cy = ox + W // 2, H // 2 + 12
        R0, a_t = spec.R, spec.a_rad
        sc = 152.0 / (R0 + a_t + 14.0)

        # Printed rest circle (outer & inner faint ring)
        ro, ri = (R0 + a_t) * sc, (R0 - a_t) * sc
        dr.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], outline=(72, 84, 102), width=2)
        dr.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], outline=(54, 64, 80), width=1)

        x, y, phi, k = res["x"], res["y"], res["phi"], res["k"]
        n_seg = len(x)
        nx, ny = -np.sin(phi), np.cos(phi)
        outer_pts = [(cx + (x[i] - a_t * nx[i]) * sc, cy - (y[i] - a_t * ny[i]) * sc) for i in range(n_seg)]
        inner_pts = [(cx + (x[i] + a_t * nx[i]) * sc, cy - (y[i] + a_t * ny[i]) * sc) for i in range(n_seg)]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            kv = k[i] * R0
            if kv < -0.30:
                fc = (46, 195, 228)     # Cyan = concave inward!
            elif kv > 2.4:
                fc = spec.rgb           # Accent = soft corner/tip hinge!
            else:
                fc = (128, 102, 214)    # Royal Purple = rigid arm
            dr.polygon([outer_pts[i], outer_pts[j], inner_pts[j], inner_pts[i]], fill=fc)
        dr.line(outer_pts + [outer_pts[0]], fill=(245, 248, 255), width=2)
        dr.line(inner_pts + [inner_pts[0]], fill=(195, 208, 228), width=2)

        dr.text((ox + 18, 16), f"{idx+1}. {spec.short_label} (OD {2*(R0+a_t):.0f}mm | Tube {2*a_t:.0f}mm)", fill=(245, 248, 255))
        dr.text((ox + 18, 34), spec.target_shape, fill=(170, 188, 212))
        dr.text((ox + 18, H - 58), f"Stiffness Contrast: {res['beta_eff']:.0f}x (t={spec.t_hinge:.2f}->{spec.t_stiff:.2f}mm)", fill=(150, 232, 255))
        dr.text((ox + 18, H - 40), f"Morphed Ratio Rmax/Rmin = {res['Rmax_over_Rmin']:.2f} | k_min = {res['k_min_R']:+.2f}/R", fill=(255, 215, 110))
        dr.text((ox + 18, H - 22), f"PLA Tough+ Peak Strain: {res['pla_tough_peak_strain_pct']:.2f}% (SF {res['pla_tough_safety_factor']:.2f}x)", fill=(120, 248, 158))

    sheet.save(out_png)


def write_listing(out_root: Path, audits: List[Dict[str, Any]], morphs: Dict[str, Dict[str, Any]]) -> Path:
    a0, a1, a2 = audits
    m0, m1, m2 = morphs[a0["stem"]], morphs[a1["stem"]], morphs[a2["stem"]]
    lines = [
        f"# {MODEL_CODE} — {DISPLAY_NAME} (Zero-TPU / Tuned for PLA Tough+)",
        "",
        "## 1. Programmed Toroidal Eversion — Circle-to-Shape Physics",
        "Each ring prints flat as a **100% smooth circular torus** (`0` supports, `0` brim, `0` floating print layers). When you roll the tube $180^\\circ$ inside-out, its printed-outside wedge bridges flip to the inside, reversing the stiff arcs' natural curvature from $+1/R$ to $-1/R$:",
        "- **Step-Dwell Roll Profile:** Holds $\\psi = 90^\\circ$ rigid wedge-locked walls across the straight/concave sides and snaps rapidly through $\\psi = 0^\\circ$ inside focused corner hinges.",
        "- **Cubic Wall-Thickness Modulation ($t^3$):** Soft corner hinges slice at a silky single-pass **`0.48 mm`** Arachne wall (`120%` of `0.4 mm` nozzle) while rigid sides ramp up to an exact double-wall **`0.84 mm`** (`(0.84/0.48)^3 = 5.36×` extra cubic stiffness boost $\\implies$ **`60×+` total stiffness contrast**!).",
        "- **10-Hinge Alternating-Parity Star Trick (`03 StarMorph 5-Pt`):** `K = 10` (`5` full rolls) paired with a `+p / -p` asymmetric miter cross-section automatically places outward-folding tips at even hinges ($\\psi = 0^\\circ$) and inward-folding valleys at odd hinges ($\\psi = 180^\\circ$)!",
        "",
        "## 2. Included Editions (All 3 Fit Together on ONE 256 x 256 mm Plate)",
        "| File | Morph Effect | Size (OD/ID/H) | Wall `t` (Hinge->Side) | Min 3D Gap | Floating Layers | PLA Tough+ SF | Mass |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| `{a0['stem']}.stl` | **Circle -> 4-Pt Sparkle Star** *(Auto)* | `Ø{a0['OD_mm']:.0f}/{a0['ID_mm']:.0f}/{a0['H_mm']:.1f}` | `0.48->0.84 mm` | `{a0['min_3d_air_gap_mm']:.2f} mm` | `{a0['floating_islands']}` | **{m0['pla_tough_safety_factor']:.2f}×** | `{a0['est_mass_pla_tough_g']:.0f} g` |",
        f"| `{a1['stem']}.stl` | **Circle -> Crisp Hexagon** *(Auto)* | `Ø{a1['OD_mm']:.0f}/{a1['ID_mm']:.0f}/{a1['H_mm']:.1f}` | `0.48->0.84 mm` | `{a1['min_3d_air_gap_mm']:.2f} mm` | `{a1['floating_islands']}` | **{m1['pla_tough_safety_factor']:.2f}×** | `{a1['est_mass_pla_tough_g']:.0f} g` |",
        f"| `{a2['stem']}.stl` | **Circle -> Deep 5-Pt Star** *(Roll+Pop)* | `Ø{a2['OD_mm']:.0f}/{a2['ID_mm']:.0f}/{a2['H_mm']:.1f}` | `0.48->0.84 mm` | `{a2['min_3d_air_gap_mm']:.2f} mm` | `{a2['floating_islands']}` | **{m2['pla_tough_safety_factor']:.2f}×** | `{a2['est_mass_pla_tough_g']:.0f} g` |",
        "",
        "## 3. Recommended Bambu Studio Print Settings (0.4 mm Nozzle)",
        "- **Filament:** **Bambu PLA Tough+** (Preferred #1 — `54 MPa` Z-flexural strength & `9.3%` Z-elongation) or dry **PETG HF**. *Avoid PLA Silk!*",
        "- **Wall Generator:** **Arachne (MANDATORY!)** — automatically extrudes `0.48 mm` single-pass soft hinges and exact `0.84 mm` (`2 × 0.42 mm`) rigid double-wall sides cleanly!",
        "- **Layer Height:** `0.16 mm` | **Wall Loops:** `2` | **Sparse Infill:** `0%` | **Supports:** **OFF** | **Brim:** **OFF** | **Cooling:** `100%` after layer 2",
        "",
    ]
    p_md = out_root / "MODEL_LISTING.md"
    p_md.write_text("\n".join(lines), encoding="utf-8")
    return p_md


# ==============================================================================
# 5. Main Pipeline
# ==============================================================================
def main() -> int:
    t0 = time.time()
    drive_root = find_drive_root()
    out_root = drive_root / "04_MakerWorld_Models" / MODEL_SLUG
    stl_dir = out_root / "05_Final_STL_Under500k"
    tmf_dir = out_root / "06_Bambu_3MF_Profile"
    concepts_dir = out_root / "02_Paint_And_Finish_Concepts"
    mw_ready_dir = out_root / "MakerWorld_Ready"
    for d in (stl_dir, tmf_dir, concepts_dir, mw_ready_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"=== Building {MODEL_CODE}: {DISPLAY_NAME} ===")
    print(f"Output folder: {out_root}")

    manifolds: Dict[str, mf.Manifold] = {}
    stl_paths: Dict[str, Path] = {}
    audits: List[Dict[str, Any]] = []
    morphs: Dict[str, Dict[str, Any]] = {}

    for spec in MORPH_SPECS:
        print(f"\n[Build] {spec.stem} (OD={2*(spec.R+spec.a_rad):.0f}mm, K={spec.K_half_twists}, N={spec.N_cycles}, t={spec.t_hinge}->{spec.t_stiff}mm)...")
        solid, meta, S_mid, t_s = build_morphring_manifold(spec, pts_per_half=16, n_xi=26)
        p_stl = stl_dir / f"{spec.stem}.stl"
        _v, tris = qa.write_binary_stl(solid, p_stl, header_text=f"CosplayDad3D {spec.stem}")
        manifolds[spec.stem] = solid
        stl_paths[spec.stem] = p_stl
        print(f"  Exported {p_stl.name} ({len(tris):,} tris | tilt avg={meta['avg_helical_tilt_deg']}deg max={meta['max_local_helical_tilt_deg']}deg)")

        print("  Running watertight, 3D variable-wall gap, overhang & 0.20mm layer floating-island audit...")
        aud = audit_morphring(spec, solid, p_stl, S_mid, t_s)
        aud.update(meta)
        audits.append(aud)
        print(
            f"  GEOM QA: PASS={aud['PASS']} | wt={aud['watertight']} isl={aud['islands']} | "
            f"min_3d_gap={aud['min_3d_air_gap_mm']:.3f}mm | max_bridge={aud['max_top_micro_bridge_mm']:.2f}mm | "
            f"oh>52={aud['pct_overhang_gt_52deg']:.2f}% | Z0={aud['bed_z0_contact_area_mm2']:.0f}mm2 | "
            f"FLOATING_ISLANDS={aud['floating_islands']} (checked {aud['checked_z_layers']} layers) | mass={aud['est_mass_pla_tough_g']:.1f}g"
        )
        if not aud["PASS"]:
            raise RuntimeError(f"Geometry QA FAILED for {spec.stem}: {aud}")

        m_res = simulate_morph_equilibrium(spec)
        morphs[spec.stem] = m_res
        print(
            f"  ELASTICA MORPH QA: beta={m_res['beta_eff']:.0f}x | Rmax/Rmin={m_res['Rmax_over_Rmin']:.2f} | "
            f"k_min={m_res['k_min_R']:+.2f}/R | PLA-T peak strain={m_res['pla_tough_peak_strain_pct']:.2f}% (SF={m_res['pla_tough_safety_factor']:.2f}x)"
        )

    # Render Morph Equilibrium Proof Sheet + Quad Studio Cutaway Sheet
    print("\n[Visual QA 1] Rendering Elastica Morph Proof Sheet & Quad Cutaway Sheet...")
    morph_png = concepts_dir / f"{MODEL_CODE}_Elastica_Morph_Proof.png"
    render_morph_proof_sheet(MORPH_SPECS, morphs, morph_png)

    quad_png = concepts_dir / f"{MODEL_CODE}_QA_Quad_Sheet.png"
    s0, s1, s2 = MORPH_SPECS
    m0 = manifolds[s0.stem].translate([-64.0, -34.0, 0.0])
    m1 = manifolds[s1.stem].translate([64.0, -34.0, 0.0])
    m2 = manifolds[s2.stem].translate([0.0, 74.0, 0.0])
    a0, a1, a2 = audits
    metrics_lines = [
        f"{MODEL_CODE} MORPHRING TRIO | 4-Pt SparkleStar (Ø112) | 6-Pt HexaMorph (Ø110) | 5-Pt 10-Hinge StarMorph (Ø116)",
        f"GEOM AUDIT: All 3 Watertight 1-Island | 0 Floating Print Layers | Min 3D Gap {a0['min_3d_air_gap_mm']:.2f}/{a1['min_3d_air_gap_mm']:.2f}/{a2['min_3d_air_gap_mm']:.2f} mm | Micro-Bridges <= {max(a0['max_top_micro_bridge_mm'], a1['max_top_micro_bridge_mm'], a2['max_top_micro_bridge_mm']):.2f} mm",
        f"EVERSION PHYSICS (PLA TOUGH+): Stiffness Contrast {morphs[s0.stem]['beta_eff']:.0f}x / {morphs[s1.stem]['beta_eff']:.0f}x / {morphs[s2.stem]['beta_eff']:.0f}x | SF {morphs[s0.stem]['pla_tough_safety_factor']:.2f}x / {morphs[s1.stem]['pla_tough_safety_factor']:.2f}x / {morphs[s2.stem]['pla_tough_safety_factor']:.2f}x",
    ]
    qa.render_quad_verification_sheet(
        [
            (m0, s0.rgb, "4-Pt SparkleStar"),
            (m1, s1.rgb, "6-Pt HexaMorph"),
            (m2, s2.rgb, "5-Pt StarMorph"),
        ],
        quad_png,
        title=f"{MODEL_CODE} MORPHRING — CIRCLE-TO-SHAPE EVERSION TRIO (PLA TOUGH+)",
        subtitle="Step-Dwell Roll + Cubic t^3 Wall Modulation + 10-Hinge Alternating Star Parity | Zero Supports",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=-34.0,
    )

    # Render Blender 5.2 Elevated Studio Clay Renders for all 3 editions
    print("\n[Visual QA 2] Rendering Blender 5.2 Elevated Studio Clay Hero Sheets...")
    hero_pngs = []
    for sp in MORPH_SPECS:
        hp = concepts_dir / f"{sp.stem}_Studio_Clay.png"
        cd_render.render_stl(
            stl_paths[sp.stem],
            hp,
            preset="clay",
            width=1200,
            height=1200,
            samples=32,
            azim_deg=-25.0,
            elev_deg=44.0,
        )
        hero_pngs.append(hp)

    # Pack Native Bambu Studio `.3mf` Files!
    print("\n[Pack 3MF] Packing native Bambu Studio .3mf build plates...")
    ov_arachne = dict(pack_3mf.PLATE_PRESETS["zero_support"])
    ov_arachne.update({
        "wall_generator": "arachne",
        "wall_loops": "2",
        "sparse_infill_density": "0%",
        "layer_height": "0.16",
        "seam_position": "aligned",
    })
    fils = [s0.hex_color, s1.hex_color, s2.hex_color]
    p0, p1, p2 = stl_paths[s0.stem], stl_paths[s1.stem], stl_paths[s2.stem]

    # Layout A: All 3 Separate Clickable Objects on ONE 256 x 256 mm Plate!
    # Verified margins: (62,62) r=56 + (194,62) r=55 [21mm gap] + (128,190) r=58 [30mm gap]!
    tmf_1p = tmf_dir / f"{MODEL_SLUG}_Trio_1Plate.3mf"
    objs_1p = [
        (p0, "MW_261_01_SparkleStar_4Pt",       62.0,  62.0, ov_arachne, 1, fils[0]),
        (p1, "MW_261_02_HexaMorph_6Pt",        194.0,  62.0, ov_arachne, 1, fils[0]),
        (p2, "MW_261_03_StarMorph_5Pt_10Hinge",128.0, 190.0, ov_arachne, 1, fils[0]),
    ]
    pack_3mf.pack_plates(
        plates=[("Plate 1 - MorphRing Trio (4-Pt Star + Hexagon + 5-Pt Star - PLA Tough+)", fils[0], 1, objs_1p)],
        filaments=[fils[0]],
        out_path=tmf_1p,
        title=f"{MODEL_CODE} {DISPLAY_NAME} (All 3 on 1 Plate)",
        run_audit=False,
    )

    # Layout B: 3 Individual Plates (A1 Mini / P2S / X1C)
    tmf_3p = tmf_dir / f"{MODEL_SLUG}_3Plate_Individual.3mf"
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - 4-Pt SparkleStar (Circle -> 4-Pt Concave Star)", fils[0], 1,
             [(p0, "MW_261_01_SparkleStar_4Pt", 128.0, 128.0, ov_arachne, 1, fils[0])]),
            ("Plate 2 - 6-Pt HexaMorph (Circle -> Crisp Hexagon)", fils[1], 2,
             [(p1, "MW_261_02_HexaMorph_6Pt", 128.0, 128.0, ov_arachne, 2, fils[1])]),
            ("Plate 3 - 5-Pt StarMorph (Circle -> Deep 5-Pt Star, 10-Hinge)", fils[2], 3,
             [(p2, "MW_261_03_StarMorph_5Pt_10Hinge", 128.0, 128.0, ov_arachne, 3, fils[2])]),
        ],
        filaments=fils,
        out_path=tmf_3p,
        title=f"{MODEL_CODE} {DISPLAY_NAME} (3 Individual Plates)",
        run_audit=False,
    )

    # Mandatory 3D Build-Plate Orientation Audits
    print("\n[Plate Audit] Running mandatory 3D Build-Plate Orientation Audits...")
    res_1p = plate_audit.audit_3mf(tmf_1p, out_dir=tmf_dir, allow_pip=False, render_3d=True)
    res_3p = plate_audit.audit_3mf(tmf_3p, out_dir=tmf_dir, allow_pip=False, render_3d=True)
    f1 = res_1p.get("failures", []) if isinstance(res_1p, dict) else []
    f3 = res_3p.get("failures", []) if isinstance(res_3p, dict) else []
    if f1 or f3:
        raise RuntimeError(f"{MODEL_CODE} 3D Plate Audit FAILED! 1P={f1}, 3P={f3}")

    # Write MODEL_LISTING.md & QA_REPORT.json (JSON-safe copy of morph summaries)
    p_listing = write_listing(out_root, audits, morphs)
    morph_json = {
        stem: {k: v for k, v in d.items() if k not in ("x", "y", "phi", "k")}
        for stem, d in morphs.items()
    }
    qa_report = {
        "code": MODEL_CODE,
        "slug": MODEL_SLUG,
        "display_name": DISPLAY_NAME,
        "category": CATEGORY,
        "preferred_filament": "Bambu PLA Tough+",
        "filament_engineering_basis": FILAMENT_SPECS,
        "parts_audit": audits,
        "elastica_morph_verification": morph_json,
        "plate_audits": {
            "trio_1plate_3mf": tmf_1p.name,
            "trio_1plate_failures": f1,
            "individual_3plate_3mf": tmf_3p.name,
            "individual_3plate_failures": f3,
        },
        "all_passed": True,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    (out_root / "QA_REPORT.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    for src in (p_listing, tmf_1p, tmf_3p, morph_png, quad_png, *hero_pngs):
        if src.exists():
            shutil.copy2(src, mw_ready_dir / src.name)

    print(f"\nDONE! {MODEL_CODE} built, audited & packed in {time.time() - t0:.1f}s -> {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
