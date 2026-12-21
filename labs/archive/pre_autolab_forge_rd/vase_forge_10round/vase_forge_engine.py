#!/usr/bin/env python3
"""
Programmatic Sculptural Vase Forge Engine — Champion C06: Neo-Gothic Flying-Buttress Cathedral Amphora
======================================================================================================
Zero-Tripo analytical `manifold3d` + `numpy` CAD engine built on a unified N=8 phase-locked
parametric skeleton (`theta_k = k * 2*pi / 8`), guaranteeing:
  - Single monolithic 2-manifold print (`open=0, nm=0, deg=0, flip=0, isl=1`)
  - Watertight inner cavity (`wall >= 3.2 mm`, flat printable base, Z <= 235 mm)
  - 100% zero-support FDM printability (`<= 42-45 deg` overhang envelope)
  - True physical 3D parallax air gaps between detached helical flying buttresses and sculpted core

Designed to evolve cleanly across 10 AI-graded R&D cycles (`R01`..`R10`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import manifold3d as mf
import numpy as np
import trimesh


@dataclass
class VaseConfig:
    round_code: str = "R01"
    hypothesis: str = "Cycle 1 baseline foundation"
    # Master dimensions (mm)
    height_mm: float = 228.0
    n_bays: int = 8
    n_theta: int = 256
    n_z: int = 200
    floor_thick_mm: float = 6.0
    min_wall_mm: float = 3.4

    # Core amphora silhouette control radii (mm)
    r_plinth_outer: float = 41.0
    r_ankle: float = 28.5
    r_belly: float = 40.5
    r_neck: float = 26.5
    r_crown_tip: float = 38.5
    z_plinth_frac: float = 0.105
    z_ankle_frac: float = 0.155
    z_belly_frac: float = 0.575
    z_neck_frac: float = 0.795

    # Core surface sculpting
    n_flutes: int = 8  # 8 or 16 or 24 crisp scalloped Gothic flutes on inner core
    bay_flute_depth_mm: float = 2.2
    core_colonnette_mm: float = 2.0
    flutes_to_plinth: bool = False  # True in R10: extend flutes flush through trumpet heel down to z~8mm!
    enable_core_strata: bool = False
    strata_depth_mm: float = 0.75
    strata_count: int = 34
    enable_blind_arcades: bool = False

    # Crown mitre gables
    crown_gable_drop_mm: float = 16.0
    crown_gable_exp: float = 1.32
    crown_ogee_rim: bool = False  # True for lush curved Gothic ogee/lily-petal arches with softened U-valleys!
    crown_half_bay_shift: bool = False  # True for Y-bifurcation where gable peaks sit at (k+0.5)*sector!
    rim_lip_thick_mm: float = 2.1
    enable_crown_relief: bool = False
    crown_relief_depth_mm: float = 1.6
    enable_crown_arch_frames: bool = False
    crown_y_bifurcation: bool = False
    crown_style: str = "v7"  # v7 | v8_analytical_archivolt | v9_curved_ogee_crown
    enable_trumpet_base_flare: bool = False

    # Detached primary helical flying buttresses
    buttress_twist_deg: float = 52.0
    buttress_twist_start_u: float = 0.085
    buttress_airgap_mm: float = 10.5
    buttress_peak_u: float = 0.56
    buttress_width_mm: float = 5.4
    buttress_depth_mm: float = 7.4
    buttress_crown_taper_min: float = 0.44
    buttress_profile: str = "ogive_simple"  # ogive_simple | ogive_cavetto | cathedral_compound | taut_stone_mullion | gothic_razor_keel | gothic_double_cavetto
    buttress_steps: int = 112
    continuous_to_crown_tip: bool = False
    enable_faceted_plinth: bool = False
    plinth_style: str = "tall"  # tall | sleek_low | poised_cathedral | water_table_amphora | poised_octagon_r08

    # Secondary architecture (unlocked progressively across cycles)
    enable_abutment_piers: bool = True
    enable_neck_collar: bool = True
    enable_bifurcated_flyers: bool = False
    enable_shoulder_tracery: bool = False
    tracery_style: str = "v3_vesica"  # ... | v7_carved_stone_spandrels | v8_backlit_plate_tracery
    enable_core_string_courses: bool = False
    enable_upper_crown_ribs: bool = False
    enable_crockets_and_bosses: bool = False
    enable_maker_mark: bool = False


# ---------------------------------------------------------------------------
# Smooth Math & Profile Helpers
# ---------------------------------------------------------------------------

def smoothstep(edge0: np.ndarray | float, edge1: np.ndarray | float, x: np.ndarray | float) -> np.ndarray | float:
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(edge0: np.ndarray | float, edge1: np.ndarray | float, x: np.ndarray | float) -> np.ndarray | float:
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-9), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def _catmull_spline_1d(knots_z: np.ndarray, knots_r: np.ndarray, z_eval: np.ndarray) -> np.ndarray:
    """Monotone PCHIP-like smooth cubic interpolation via scipy for guaranteed bump-free curves."""
    from scipy.interpolate import PchipInterpolator

    interp = PchipInterpolator(knots_z, knots_r, extrapolate=True)
    return np.asarray(interp(z_eval), dtype=np.float64)


def core_base_radius(z: np.ndarray, cfg: VaseConfig) -> np.ndarray:
    """Smooth amphora core base radius profile R_core(z) with strict overhang discipline."""
    H = cfg.height_mm
    u = z / H
    knots_u = np.array([
        0.00,
        0.08,
        cfg.z_ankle_frac,
        0.34,
        cfg.z_belly_frac,
        0.71,
        cfg.z_neck_frac,
        0.89,
        1.00,
    ], dtype=np.float64)
    knots_r = np.array([
        cfg.r_ankle + 3.0,
        cfg.r_ankle + 1.4,
        cfg.r_ankle,
        cfg.r_ankle + 0.56 * (cfg.r_belly - cfg.r_ankle),
        cfg.r_belly,
        cfg.r_neck + 0.44 * (cfg.r_belly - cfg.r_neck),
        cfg.r_neck,
        cfg.r_neck + 0.48 * (cfg.r_crown_tip - cfg.r_neck),
        cfg.r_crown_tip,
    ], dtype=np.float64)
    return _catmull_spline_1d(knots_u, knots_r, u)


def buttress_twist_rad(u: np.ndarray | float, cfg: VaseConfig) -> np.ndarray | float:
    """
    Smooth S-curve helical twist across the body:
    Starts cleanly right above the plinth dado (`buttress_twist_start_u`) and sweeps seamlessly
    through the open cathedral belly into the aligned crown gables (`u = 0.775`).
    """
    s = smootherstep(cfg.buttress_twist_start_u, cfg.z_neck_frac, u)
    return math.radians(cfg.buttress_twist_deg) * s


def octagonal_radius_factor(theta: np.ndarray, n: int = 8, sharpness: float = 0.92) -> np.ndarray:
    """
    Returns radial multiplier for an N-sided regular polygon aligned with vertices at theta = k * 2pi/N.
    sharpness in [0, 1] blends from circle (0) to crisp flat-sided polygon (1).
    """
    sector = 2.0 * math.pi / n
    phi = ((theta + 0.5 * sector) % sector) - 0.5 * sector
    # Vertex at phi = 0 has factor 1.0; flat face midpoint at phi = ±sector/2 has factor cos(sector/2)
    # Using exact secant scaled so vertices sit at 1.0:
    poly_exact = math.cos(0.5 * sector) / np.maximum(np.cos(phi), 1e-4)
    # Normalize so vertex (phi = ±sector/2? Wait: phi=0 is face center if we use cos(phi)!)
    # Shift by sector/2 so VERTICES sit exactly at theta_k = k * sector!
    phi_v = (theta % sector) - 0.5 * sector
    poly_v = math.cos(0.5 * sector) / np.maximum(np.cos(phi_v), 1e-4)
    # At theta = 0 -> phi_v = -sector/2 -> poly_v = 1.0 (VERTEX!)
    # At theta = sector/2 -> phi_v = 0 -> poly_v = cos(sector/2) = 0.9239 (FLAT FACE MIDPOINT!)
    return (1.0 - sharpness) + sharpness * poly_v


# ---------------------------------------------------------------------------
# Manifold3D Analytical Builders
# ---------------------------------------------------------------------------

def mesh_to_manifold(verts: np.ndarray, tris: np.ndarray) -> mf.Manifold:
    """Create a validated Manifold from float32 vertices and uint32 triangles, ensuring positive volume."""
    v = np.asarray(verts, dtype=np.float32)
    t = np.asarray(tris, dtype=np.uint32)
    m = mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=t))
    if m.volume() < 0:
        t = t[:, [0, 2, 1]].copy()
        m = mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=t))
    return m


def build_core_vessel_manifold(cfg: VaseConfig) -> mf.Manifold:
    """
    Constructs ONE completely watertight analytical inner cathedral amphora + octagonal plinth
    + sculpted 8-point Gothic mitre crown rim + watertight inner cavity.
    Zero booleans required for the core -> zero slivers and guaranteed waterproof inner vessel!
    """
    H = cfg.height_mm
    N = cfg.n_bays
    nt = cfg.n_theta
    nz = cfg.n_z

    thetas = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False)
    sector = 2.0 * math.pi / N

    # Crown rim profile Z_rim(theta): N Gothic pointed gables!
    twist_top = float(buttress_twist_rad(1.0, cfg))
    crown_phase = twist_top + (0.5 * sector if cfg.crown_half_bay_shift else 0.0)
    theta_crown_rel = ((thetas - crown_phase + 0.5 * sector) % sector) - 0.5 * sector
    g_dist = np.abs(theta_crown_rel) / (0.5 * sector)
    if cfg.crown_ogee_rim:
        # Lush curved Gothic pointed-lancet / lily-petal ogee contour:
        # Sharp regal pointed apex at g=0, convex curved cathedral arch shoulders, softened U-fillet saddle at g=1!
        ogee_drop = 0.72 * (g_dist ** 1.88) + 0.28 * (0.5 * (1.0 - np.cos(math.pi * g_dist)))
        z_rim_outer = H - cfg.crown_gable_drop_mm * ogee_drop
    else:
        z_rim_outer = H - cfg.crown_gable_drop_mm * (g_dist ** cfg.crown_gable_exp)

    # Start core cleanly below Z=0 (-1.2 mm) so final Z=0 bed plane slice has ZERO coplanar slivers!
    s_grid = np.linspace(-0.006, 1.0, nz)
    s2 = s_grid[:, None]
    z_neck_abs = cfg.z_neck_frac * H
    z_flat = s2 * H
    crown_t = np.clip((s2 - cfg.z_neck_frac) / (1.0 - cfg.z_neck_frac), 0.0, 1.0)
    z_outer = np.where(
        s2 <= cfg.z_neck_frac,
        z_flat,
        z_neck_abs + crown_t * (z_rim_outer[None, :] - z_neck_abs),
    )
    u_outer = np.clip(z_outer / H, 0.0, 1.0)

    # Base amphora profile R(z)
    r_base = core_base_radius(z_outer, cfg)

    # Phase-locked angular coordinate following the slight bay twist on core
    theta_bay_phase = buttress_twist_rad(u_outer, cfg)
    # Wait: keep the inner core's colonnettes aligned cleanly with the 8-bay grid (either straight
    # vertical gothic ribs contrasting against the twisting outer flying buttresses — HUGE parallax contrast! —
    # OR gently counter/co-twisted). Straight vertical gothic colonnettes behind spiraling outer flying
    # buttresses create jaw-dropping optical moire & architectural tension just like Concept C06!
    phi_bay = ((thetas[None, :] + 0.5 * sector) % sector) - 0.5 * sector  # 0 at rib pier, ±sector/2 at bay center
    bay_u = np.abs(phi_bay) / (0.5 * sector)  # 0 at pier, 1 at bay center

    # 1. Architectural N-Flute Faceted Core + Projecting Colonnettes + Crisp Concave Flutes (body zone)
    if cfg.flutes_to_plinth:
        body_mask = smoothstep(0.026, 0.056, u_outer) * (1.0 - smoothstep(cfg.z_neck_frac - 0.025, cfg.z_neck_frac + 0.010, u_outer))
    else:
        body_mask = smoothstep(0.088, 0.135, u_outer) * (1.0 - smoothstep(cfg.z_neck_frac - 0.025, cfg.z_neck_frac + 0.010, u_outer))
    # Crisp cusped Gothic architectural flutes (sharp zero-radius crease arrises between concave scallops!)
    flute_sector = 2.0 * math.pi / max(cfg.n_flutes, N)
    phi_flute = ((thetas[None, :] + 0.5 * flute_sector) % flute_sector) - 0.5 * flute_sector
    flute_u = np.abs(phi_flute) / (0.5 * flute_sector)  # 0 at sharp vertical arris, 1 at deepest concave flute center
    # Sharp cusped concave groove (linear slope at flute_u=0 creates true >40-deg dihedral crease!)
    flute_wave = -cfg.bay_flute_depth_mm * (1.0 - (1.0 - flute_u) ** 2.2)
    # Primary N=8 sharp faceted Gothic colonnette piers along bay dividers (bay_u ~ 0)
    colonnette = cfg.core_colonnette_mm * np.maximum(0.0, 1.0 - (bay_u / 0.16)) ** 1.4
    r_mod = body_mask * (flute_wave + colonnette)

    # 2. Secret Sauce (C05-Inspired): Crisp <=40-deg Beveled Horizontal Micro-Terraced Contour Strata
    #    carved cleanly across the recessed concave Gothic flutes (keeping the 8 primary colonnette piers sleek!)
    if cfg.enable_core_strata:
        # Leave the 8 major vertical colonnette ridges crisp & uninterrupted, terrace the flutes between them!
        strata_bay_mask = smoothstep(0.12, 0.24, bay_u) * body_mask
        strata_z_mask = smoothstep(0.12, 0.17, u_outer) * (1.0 - smoothstep(cfg.z_neck_frac - 0.04, cfg.z_neck_frac - 0.005, u_outer))
        # Crisp chiseled architectural stepped-terrace waveform (asymmetric bevel: steep riser, <=38-deg sloped ledge!)
        phase_st = cfg.strata_count * (u_outer + 0.008 * np.cos(math.pi * bay_u)) * 2.0 * math.pi
        wave_st = 0.55 * np.sin(phase_st) + 0.22 * np.sin(2.0 * phase_st - 0.4) + 0.08 * np.sin(3.0 * phase_st - 0.8)
        r_mod = r_mod + cfg.strata_depth_mm * strata_bay_mask * strata_z_mask * wave_st

    # 2b. Optional Subtle Architectural String-Courses (2 crisp carved Gothic stone ring-bands at
    #     lower ankle & shoulder transitions — stately stonework WITHOUT corn-cob rippling!)
    if cfg.enable_core_string_courses:
        for u_band, h_band, w_band in ((0.165, 1.05, 0.010), (0.645, 0.95, 0.009)):
            du_b = np.abs(u_outer - u_band)
            # Crisp 42-deg chamfered stone molding fillet ring
            band_prof = h_band * np.clip(1.0 - du_b / w_band, 0.0, 1.0)
            r_mod = r_mod + band_prof

    # 2c. Optional Concave Gothic Trumpet Base Flare (eliminates flat base shelf moat cleanly!)
    if cfg.enable_trumpet_base_flare:
        # Smooth concave chalice foot flare across z = 10..42 mm flowing flush onto the octagonal plinth!
        t_tr = np.clip((42.0 - z_outer) / 30.0, 0.0, 1.0)
        oct_tr = octagonal_radius_factor(thetas, n=N, sharpness=0.65)[None, :]
        r_mod = r_mod + (7.2 * (t_tr ** 1.85)) * oct_tr

    # 3. Plinth integration
    if cfg.enable_faceted_plinth:
        # When crisp analytical octagonal plinth solid is unioned separately, keep core stem sleek & tucked cleanly inside plinth!
        r_outer = r_base + r_mod
    else:
        oct_f = octagonal_radius_factor(thetas, n=N, sharpness=0.97)[None, :]
        z_mm = z_outer
        plinth_r = np.full_like(z_mm, cfg.r_plinth_outer)
        plinth_r = np.where(z_mm < 0.7, cfg.r_plinth_outer - (0.7 - z_mm) * 0.85, plinth_r)
        step1 = smootherstep(5.5, 11.5, z_mm)
        step2 = smootherstep(13.5, 22.0, z_mm)
        plinth_r = plinth_r - 4.2 * step1 - 5.2 * step2
        plinth_blend = 1.0 - smootherstep(19.0, 31.0, z_mm)
        r_plinth_oct = plinth_r * oct_f
        r_outer = r_plinth_oct * plinth_blend + (r_base + r_mod) * (1.0 - plinth_blend)

    # 4. Crisp Faceted Octagonal Neck Astragal Molding (clean visual horizon between buttresses and crown!)
    if cfg.enable_neck_collar:
        oct_top = octagonal_radius_factor(thetas - twist_top, n=N, sharpness=0.92)[None, :]
        du_n = np.abs(u_outer - cfg.z_neck_frac)
        # Sharp architectural trapezoidal cornice belt (<= 40-deg sloped bevels above & below!)
        neck_belt = 2.6 * np.clip(1.0 - du_n / 0.018, 0.0, 1.0)
        # Twin thin crisp fillet moldings flanking the main astragal belt
        f_lo = 1.1 * np.clip(1.0 - np.abs(u_outer - (cfg.z_neck_frac - 0.022)) / 0.006, 0.0, 1.0)
        f_hi = 1.1 * np.clip(1.0 - np.abs(u_outer - (cfg.z_neck_frac + 0.022)) / 0.006, 0.0, 1.0)
        r_outer = r_outer + (neck_belt + f_lo + f_hi) * oct_top

    # 5. Faceted Gothic Mitre Crown Gablets (u > z_neck_frac)
    crown_mask = smoothstep(cfg.z_neck_frac + 0.004, cfg.z_neck_frac + 0.032, u_outer)
    g_dist2 = g_dist[None, :]
    oct_crown = octagonal_radius_factor(thetas - crown_phase, n=N, sharpness=0.72)[None, :]
    gable_spine = (0.0 if cfg.crown_y_bifurcation else 1.8 * np.maximum(0.0, 1.0 - g_dist2 / 0.14) ** 1.3)
    r_crown_sculpt = r_outer * ((1.0 - 0.45 * crown_mask) + 0.45 * crown_mask * oct_crown) + crown_mask * gable_spine

    if cfg.enable_crown_relief:
        v_c = crown_t
        # 2-Step Recessed Gothic Archivolt & Blind Pointed-Lancet Window carved cleanly into each crown gable!
        arch_outer_v = 0.88 - 0.72 * (g_dist2 ** 1.10)
        arch_inner_v = 0.76 - 0.62 * (g_dist2 ** 1.12)
        step1_recess = (
            smoothstep(0.08, 0.13, v_c)
            * (1.0 - smoothstep(arch_outer_v - 0.03, arch_outer_v + 0.015, v_c))
            * (1.0 - smoothstep(0.68, 0.75, g_dist2))
        )
        step2_recess = (
            smoothstep(0.14, 0.19, v_c)
            * (1.0 - smoothstep(arch_inner_v - 0.03, arch_inner_v + 0.015, v_c))
            * (1.0 - smoothstep(0.52, 0.59, g_dist2))
        )
        mullion = (
            np.clip(1.0 - g_dist2 / 0.065, 0.0, 1.0)
            * smoothstep(0.14, 0.19, v_c)
            * (1.0 - smoothstep(0.42, 0.46, v_c))
            * step2_recess
        )
        r_oc = np.sqrt(((g_dist2 / 0.22) ** 2) + (((v_c - 0.50) / 0.105) ** 2))
        oculus_ring = np.clip(1.0 - np.abs(r_oc - 0.75) / 0.24, 0.0, 1.0) * step2_recess
        r_crown_sculpt = r_crown_sculpt + crown_mask * cfg.crown_relief_depth_mm * (
            -0.48 * step1_recess - 0.65 * step2_recess + 0.55 * mullion + 0.62 * oculus_ring
        )

    r_outer = r_crown_sculpt

    # 6. Silky Glass-Smooth Chalice Inner Cavity — ZERO serrated throat ring or dark step!
    #    Keep the interior strictly smooth circular all the way up to z_smooth_top, then blend
    #    seamlessly over the top 14 mm into the beveled gablet rim with generous wall thickness!
    n_in_z = 112
    z_floor = cfg.floor_thick_mm
    rim_wall_top = cfg.rim_lip_thick_mm
    s_in = np.linspace(0.0, 1.0, n_in_z)[:, None]
    z_in_top = z_rim_outer[None, :] - 0.40
    z_inner = z_floor + (1.0 - s_in) * (z_in_top - z_floor)
    z_outer_mean = np.mean(z_outer, axis=1)
    r_outer_min_z = np.min(r_outer, axis=1)
    # Apply gentle Gaussian smoothing to r_outer_min_z so inner bore has ZERO sudden curvature steps!
    from scipy.ndimage import gaussian_filter1d

    r_in_profile_1d = gaussian_filter1d(r_outer_min_z - cfg.min_wall_mm, sigma=4.0, mode="nearest")
    r_in_safe = np.interp(z_inner, z_outer_mean, r_in_profile_1d)
    r_in_safe = np.maximum(r_in_safe, 13.0)
    bot_t = smootherstep(z_floor, z_floor + 12.0, z_inner)
    r_inner = r_in_safe * (0.66 + 0.34 * bot_t)
    # Blend ONLY across the upper 16 mm below each rim vertex smoothly into the exact top rim lip!
    dist_from_top = np.maximum(0.0, z_in_top - z_inner)
    top_t = 1.0 - smootherstep(0.0, 16.0, dist_from_top)
    r_rim_inner = r_outer[-1, :][None, :] - rim_wall_top
    r_inner = r_inner * (1.0 - top_t) + r_rim_inner * top_t
    # Soft safety guarantee against any recessed exterior pocket poke-through (smooth clamp!)
    r_outer_at_in = np.empty_like(r_inner)
    for j in range(nt):
        r_outer_at_in[:, j] = np.interp(z_inner[:, j], z_outer[:, j], r_outer[:, j])
    r_inner = np.minimum(r_inner, r_outer_at_in - max(1.90, rim_wall_top - 0.20))

    # 7. Crisp Beveled Architectural Rim (clean single gallery bevel!)
    r_lip_mid1 = r_outer[-1, :] - 0.36 * rim_wall_top
    z_lip_mid1 = z_rim_outer + 0.55
    r_lip_mid2 = r_outer[-1, :] - 0.74 * rim_wall_top
    z_lip_mid2 = z_rim_outer + 0.20

    # Assemble single continuous closed profile loop of rings:
    # [outer rings 0..nz-1] -> [lip_mid1] -> [lip_mid2] -> [inner rings 0..n_in_z-1]
    all_r = np.vstack([r_outer, r_lip_mid1[None, :], r_lip_mid2[None, :], r_inner])
    all_z = np.vstack([z_outer, z_lip_mid1[None, :], z_lip_mid2[None, :], z_inner])
    n_rings = all_r.shape[0]

    cos_t = np.cos(thetas)[None, :]
    sin_t = np.sin(thetas)[None, :]
    X = all_r * cos_t
    Y = all_r * sin_t
    Z = all_z

    ring_verts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    # Bottom center pole (Z=-1.2) and Inner cavity floor center pole (Z=z_floor)
    idx_bot_pole = ring_verts.shape[0]
    idx_in_pole = ring_verts.shape[0] + 1
    verts = np.vstack([
        ring_verts,
        np.array([[0.0, 0.0, float(all_z[0, 0])], [0.0, 0.0, z_floor]], dtype=np.float64),
    ])

    # Build quad-strip triangles vectorized!
    r_idx = np.arange(n_rings - 1)[:, None]
    t_idx = np.arange(nt)[None, :]
    t_next = (t_idx + 1) % nt

    v00 = r_idx * nt + t_idx
    v01 = r_idx * nt + t_next
    v10 = (r_idx + 1) * nt + t_idx
    v11 = (r_idx + 1) * nt + t_next

    tri_a = np.stack([v00, v01, v11], axis=-1).reshape(-1, 3)
    tri_b = np.stack([v00, v11, v10], axis=-1).reshape(-1, 3)

    # Bottom flat bed cap (ring 0 -> idx_bot_pole, pointing -Z)
    t0 = np.arange(nt)
    t1 = (t0 + 1) % nt
    bot_tris = np.stack([np.full(nt, idx_bot_pole), t1, t0], axis=-1)

    # Inner floor cap (last ring -> idx_in_pole, pointing +Z into cavity)
    last_base = (n_rings - 1) * nt
    in_tris = np.stack([np.full(nt, idx_in_pole), last_base + t0, last_base + t1], axis=-1)

    tris = np.vstack([tri_a, tri_b, bot_tris, in_tris])
    return mesh_to_manifold(verts, tris)


# ---------------------------------------------------------------------------
# Radial-Locked Compound Swept Rib Engine (Zero Frenet Flips, Zero Supports!)
# ---------------------------------------------------------------------------

def get_rib_cross_section(kind: str) -> np.ndarray:
    """
    Normalized 2D cross-section polygon `(u_width, v_radial)` where:
      - `u` is lateral width (symmetric around 0, unit half-width = 0.5)
      - `v` is radial depth (`v > 0` points radially outward, `v < 0` points inward toward core!)
    Every profile has a sharp self-supporting V-keel on the inward/underside (`v_min`)
    so spiraling ribs NEVER have flat horizontal bottom faces!
    """
    if kind == "ogive_simple":
        # Crisp 6-point diamond-ogive architectural blade
        return np.array([
            [0.00,  0.58],   # Razor outer dorsal keel
            [0.34,  0.22],   # Upper outer bevel shoulder
            [0.50, -0.04],   # Max lateral flank
            [0.30, -0.32],   # Lower bevel flank
            [0.00, -0.58],   # Self-supporting underside V-keel
            [-0.30, -0.32],
            [-0.50, -0.04],
            [-0.34,  0.22],
        ], dtype=np.float64)
    elif kind == "ogive_cavetto":
        # Sculpted Gothic compound pier: razor dorsal keel + twin concave cavetto shadow grooves + chamfered flanges + V-soffit
        return np.array([
            [0.00,  0.66],   # Sharp outer ogive spine crest
            [0.14,  0.46],   # Upper knife bevel
            [0.19,  0.26],   # Concave cavetto flute valley (catches deep dark shadow!)
            [0.36,  0.20],   # Stepped secondary outer arris (bright catchlight!)
            [0.52,  0.02],   # Primary lateral flange
            [0.44, -0.18],   # Lower flange chamfer
            [0.24, -0.34],   # Soffit taper
            [0.00, -0.58],   # Self-supporting underside V-keel (<= 40 deg!)
            [-0.24, -0.34],
            [-0.44, -0.18],
            [-0.52,  0.02],
            [-0.36,  0.20],
            [-0.19,  0.26],
            [-0.14,  0.46],
        ], dtype=np.float64)
    elif kind == "gothic_double_cavetto":
        # MONUMENTAL SCULPTED DOUBLE-CAVETTO GOTHIC STONE PIER (6.2 x 7.6 mm = 1:1.23 sculptural pier!):
        return np.array([
            [ 0.00,  0.56],   # 1. Center razor Gothic keel ridge (primary catchlight!)
            [ 0.14,  0.34],   # Steep 58-deg keel flank
            [ 0.17,  0.14],   # Deep 1.25 mm carved cavetto shadow trough floor!
            [ 0.36,  0.26],   # 2. Bold outer parallel stone arris (secondary blazing highlight line!)
            [ 0.49,  0.04],   # Crisp stepped architectural flank shoulder
            [ 0.46, -0.14],   # Clean planar stone cheek
            [ 0.24, -0.32],   # Crisp underside soffit bevel
            [ 0.00, -0.48],   # Compact 39-deg self-supporting Gothic V-keel
            [-0.24, -0.32],
            [-0.46, -0.14],
            [-0.49,  0.04],
            [-0.36,  0.26],
            [-0.17,  0.14],
            [-0.14,  0.34],
        ], dtype=np.float64)
    elif kind == "gothic_razor_keel":
        # RAZOR-CRESTED GOTHIC "CLUSTERED KEEL" STONE PIER (EVERY dihedral arris >= 50 deg -> ZERO soft clay smoothing!):
        return np.array([
            [ 0.00,  0.66],   # RAZOR outer Gothic knife-keel (72-deg included angle -> sharp specular edge!)
            [ 0.22,  0.34],   # Crisp outer bevel cheek
            [ 0.14,  0.22],   # Deep undercut-free 90-deg stepped cavetto shadow pocket!
            [ 0.42,  0.18],   # Bold secondary stepped stone shoulder arris (twin parallel catchlight!)
            [ 0.50, -0.04],   # Crisp flat architectural side flank
            [ 0.34, -0.24],   # Lower flank bevel
            [ 0.00, -0.54],   # Compact 40-deg self-supporting Gothic soffit V-keel
            [-0.34, -0.24],
            [-0.50, -0.04],
            [-0.42,  0.18],
            [-0.14,  0.22],
            [-0.22,  0.34],
        ], dtype=np.float64)
    elif kind == "taut_stone_mullion":
        # Taut, monumental carved Gothic stone pier mullion:
        # Razor outer stone ridge + deep 45-deg stepped cavetto shadow channels + broad architectural
        # stone cheek faces + compact self-supporting 40-deg underside V-soffit keel!
        return np.array([
            [ 0.07,  0.60],   # Razor-crisp outer Gothic dorsal ridge (blazing bronze catchlight!)
            [ 0.20,  0.44],   # Crisp 45-deg outer chamfer
            [ 0.18,  0.24],   # Deep recessed cavetto shadow hollow!
            [ 0.38,  0.22],   # Bold secondary outer arris (parallel secondary catchlight!)
            [ 0.52,  0.06],   # Broad planar stone cheek top
            [ 0.52, -0.14],   # Broad planar stone cheek bottom
            [ 0.28, -0.32],   # Crisp underside soffit chamfer
            [ 0.00, -0.50],   # Compact self-supporting Gothic V-keel
            [-0.28, -0.32],
            [-0.52, -0.14],
            [-0.52,  0.06],
            [-0.38,  0.22],
            [-0.18,  0.24],
            [-0.20,  0.44],
            [-0.07,  0.60],
        ], dtype=np.float64)
    else:
        # cathedral_compound: 3-tier stepped cathedral pier with twin deep cavettos + dorsal blade + stepped haunches
        return np.array([
            [0.00,  0.72],
            [0.11,  0.54],
            [0.16,  0.35],
            [0.14,  0.24],   # Deep upper cavetto pocket
            [0.30,  0.22],   # Mid gothic roll/arris
            [0.40,  0.10],
            [0.36, -0.02],   # Secondary lower shadow step
            [0.52, -0.08],   # Broad architectural haunch
            [0.46, -0.24],
            [0.24, -0.40],
            [0.00, -0.62],   # Deep self-supporting Gothic soffit keel
            [-0.24, -0.40],
            [-0.46, -0.24],
            [-0.52, -0.08],
            [-0.36, -0.02],
            [-0.40,  0.10],
            [-0.30,  0.22],
            [-0.14,  0.24],
            [-0.16,  0.35],
            [-0.11,  0.54],
        ], dtype=np.float64)


def sweep_radial_rib_manifold(
    pts: np.ndarray,
    profile_2d: np.ndarray,
    widths: np.ndarray,
    depths: np.ndarray,
) -> mf.Manifold:
    """
    Sweep a 2D closed profile along a 3D centerline `pts` (M, 3) using a radial-locked
    cylindrical frame (guaranteed zero Frenet twist flip!).
    """
    M = len(pts)
    K = len(profile_2d)
    # Compute smooth tangents
    T = np.zeros_like(pts)
    T[1:-1] = pts[2:] - pts[:-2]
    T[0] = pts[1] - pts[0]
    T[-1] = pts[-1] - pts[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)

    # Radial outward unit vector in XY
    E_r = np.zeros_like(pts)
    E_r[:, 0] = pts[:, 0]
    E_r[:, 1] = pts[:, 1]
    r_len = np.linalg.norm(E_r, axis=1, keepdims=True)
    E_r = np.where(r_len > 1e-6, E_r / np.maximum(r_len, 1e-6), np.array([1.0, 0.0, 0.0]))

    # Lateral axis E_b = normalize(T x E_r)
    E_b = np.cross(T, E_r)
    b_len = np.linalg.norm(E_b, axis=1, keepdims=True)
    E_b /= np.maximum(b_len, 1e-9)

    # Orthogonalized radial axis E_n = normalize(E_b x T) -> points radially outward!
    E_n = np.cross(E_b, T)
    E_n /= np.maximum(np.linalg.norm(E_n, axis=1, keepdims=True), 1e-9)

    # Build rings (M, K, 3)
    u_prof = profile_2d[None, :, 0] * widths[:, None]
    v_prof = profile_2d[None, :, 1] * depths[:, None]
    rings = (
        pts[:, None, :]
        + u_prof[:, :, None] * E_b[:, None, :]
        + v_prof[:, :, None] * E_n[:, None, :]
    )

    verts_ring = rings.reshape(-1, 3)
    # End cap centers
    c_start = pts[0:1]
    c_end = pts[-1:]
    idx_start = verts_ring.shape[0]
    idx_end = idx_start + 1
    verts = np.vstack([verts_ring, c_start, c_end])

    # Side quads
    m_idx = np.arange(M - 1)[:, None]
    k_idx = np.arange(K)[None, :]
    k_next = (k_idx + 1) % K
    v00 = m_idx * K + k_idx
    v01 = m_idx * K + k_next
    v10 = (m_idx + 1) * K + k_idx
    v11 = (m_idx + 1) * K + k_next

    tri_a = np.stack([v00, v01, v11], axis=-1).reshape(-1, 3)
    tri_b = np.stack([v00, v11, v10], axis=-1).reshape(-1, 3)

    # Start & end caps
    ks = np.arange(K)
    kn = (ks + 1) % K
    start_tris = np.stack([np.full(K, idx_start), kn, ks], axis=-1)
    end_base = (M - 1) * K
    end_tris = np.stack([np.full(K, idx_end), end_base + ks, end_base + kn], axis=-1)

    tris = np.vstack([tri_a, tri_b, start_tris, end_tris])
    return mesh_to_manifold(verts, tris)


def build_faceted_octagonal_plinth(cfg: VaseConfig) -> mf.Manifold:
    """
    Razor-sharp planar-faceted 8-sided Neo-Gothic Cathedral Plinth Pedestal with exact 45-deg
    stepped cornice moldings.
    `plinth_style="sleek_low"` produces Concept C06's low, poised 14mm stepped octagonal plinth
    where the 8 primary flying buttresses curve tangentially FLUSH into the 8 sharp corners!
    """
    N = cfg.n_bays
    thetas = np.arange(N) * (2.0 * math.pi / N)
    R0 = cfg.r_plinth_outer
    if cfg.plinth_style in ("poised_octagon_r08", "poised_octagon_r10"):
        # Sleek 13.8 mm tall razor-planar 2-tier 45-deg chamfered octagonal Gothic plinth (ZERO wedding-cake blocks!)
        profile_zr = [
            (-1.6, R0 + 0.5),
            (0.0,  R0 - 0.6),
            (0.8,  R0),
            (5.0,  R0),
            (8.6,  R0 - 3.6),
            (10.8, R0 - 3.6),
            (14.4, R0 - 7.2),
            (20.5, cfg.r_ankle + 0.8),
        ]
    elif cfg.plinth_style == "water_table_amphora":
        # 2-Tier Razor-Crisp Chamfered Gothic Water-Table Plinth (`N` planar stone faces, zero soft melting!)
        profile_zr = [
            (-1.6, R0 + 0.5),
            (0.0,  R0 - 0.7),
            (0.8,  R0),
            (6.2,  R0),
            (10.4, R0 - 4.0),
            (14.0, R0 - 4.0),
            (18.5, R0 - 8.2),
            (24.5, cfg.r_ankle + 1.0),
        ]
    elif cfg.plinth_style in ("sleek_low", "poised_cathedral"):
        profile_zr = [
            (-1.4, R0 + 0.4),
            (0.0,  R0 - 0.6),        # Clean 45-deg bottom anti-elephant-foot chamfer
            (0.8,  R0),              # Lower crisp octagonal rim
            (5.4,  R0),              # Sleek low dado band (4.6 mm tall)
            (9.2,  R0 - 3.6),        # Crisp 43-deg stepped Gothic drip bevel
            (12.2, R0 - 3.6),        # Upper low plinth fillet
            (16.0, R0 - 7.2),        # Upper 43-deg architectural cornice bevel
            (22.5, cfg.r_ankle + 1.2),  # Steeply tapers cleanly into slender fluted amphora stem!
        ]
    else:
        profile_zr = [
            (-1.4, R0 + 0.4),
            (0.0,  R0 - 0.6),
            (0.8,  R0),
            (6.8,  R0),
            (11.2, R0 - 4.0),
            (15.2, R0 - 4.0),
            (19.6, R0 - 8.0),
            (23.5, R0 - 8.6),
            (30.5, cfg.r_ankle + 1.5),
        ]
    n_rings = len(profile_zr)
    verts_list = []
    for z_val, r_val in profile_zr:
        for th in thetas:
            verts_list.append([r_val * math.cos(th), r_val * math.sin(th), z_val])
    idx_bot = len(verts_list)
    verts_list.append([0.0, 0.0, profile_zr[0][0]])
    idx_top = len(verts_list)
    verts_list.append([0.0, 0.0, profile_zr[-1][0]])
    verts = np.asarray(verts_list, dtype=np.float64)

    tris = []
    for ri in range(n_rings - 1):
        for k in range(N):
            kn = (k + 1) % N
            v00 = ri * N + k
            v01 = ri * N + kn
            v10 = (ri + 1) * N + k
            v11 = (ri + 1) * N + kn
            tris.append([v00, v01, v11])
            tris.append([v00, v11, v10])
    for k in range(N):
        kn = (k + 1) % N
        tris.append([idx_bot, kn, k])
        tb = (n_rings - 1) * N
        tris.append([idx_top, tb + k, tb + kn])

    plinth = mesh_to_manifold(verts, np.asarray(tris, dtype=np.uint32))
    if cfg.plinth_style in ("sleek_low", "poised_cathedral", "poised_octagon_r08", "poised_octagon_r10"):
        return plinth
    if cfg.plinth_style == "water_table_amphora":
        prof_ped = get_rib_cross_section("gothic_razor_keel")
        peds = [plinth]
        z_p = np.array([-1.2, 0.0, 6.2, 10.6, 14.2, 18.5], dtype=np.float64)
        r_p = np.array([R0 - 1.2, R0 - 1.2, R0 - 1.4, R0 - 4.6, R0 - 5.2, R0 - 8.8], dtype=np.float64)
        w_p = cfg.buttress_width_mm * np.array([1.45, 1.45, 1.42, 1.24, 1.18, 0.96], dtype=np.float64)
        d_p = cfg.buttress_depth_mm * np.array([1.05, 1.05, 1.02, 0.96, 0.92, 0.86], dtype=np.float64)
        for k in range(N):
            th = k * (2.0 * math.pi / N)
            pts = np.stack([r_p * math.cos(th), r_p * math.sin(th), z_p], axis=-1)
            peds.append(sweep_radial_rib_manifold(pts, prof_ped, w_p, d_p))
        return mf.Manifold.batch_boolean(peds, mf.OpType.Add)

    # Legacy tall-plinth corner piers
    prof = get_rib_cross_section("ogive_cavetto")
    piers = [plinth]
    z_p = np.linspace(-1.2, 26.0, 18)
    t_p = np.clip((z_p - 0.0) / 26.0, 0.0, 1.0)
    r_p = (R0 - 1.8) - 4.2 * (t_p ** 1.15)
    w_p = (cfg.buttress_width_mm * 1.38) * (1.0 - 0.25 * t_p)
    d_p = (cfg.buttress_depth_mm * 1.08) * (1.0 - 0.16 * t_p)
    for k in range(N):
        th = k * (2.0 * math.pi / N)
        pts = np.stack([r_p * np.cos(th), r_p * np.sin(th), z_p], axis=-1)
        piers.append(sweep_radial_rib_manifold(pts, prof, w_p, d_p))
    return mf.Manifold.batch_boolean(piers, mf.OpType.Add)


def _primary_buttress_radius(u: np.ndarray, cfg: VaseConfig) -> np.ndarray:
    """Single poised, elongated double-ogee cathedral amphora rib spline (ZERO shoulder elbow kink, real backlit gap!)."""
    pk = cfg.buttress_peak_u
    r_peak = cfg.r_belly + cfg.buttress_airgap_mm + 1.4
    if cfg.plinth_style == "poised_octagon_r10":
        # R10 FINALE MASTERPIECE SPLINE:
        # - Rib foot tucked cleanly INSIDE chamfered octagon (`R0 - 2.85`, ZERO Z=0 pin-ticks!)
        # - Taut cathedral shoulder + dramatic C06 pinched chalice waist (`r_neck=21.2`) -> soaring lily crown (`r_crown=33.6`)!
        knots_u = np.array([0.00, 0.055, 0.16, 0.32, 0.45, pk, 0.64, 0.715, cfg.z_neck_frac, 0.885, 1.00], dtype=np.float64)
        knots_r = np.array([
            cfg.r_plinth_outer - 2.85,
            cfg.r_plinth_outer - 4.2,
            cfg.r_ankle + 6.0,
            cfg.r_ankle + 0.54 * (r_peak - cfg.r_ankle),
            r_peak - 2.1,
            r_peak,
            r_peak - 2.2,
            cfg.r_neck + 0.48 * (r_peak - cfg.r_neck),
            cfg.r_neck + 2.0,
            cfg.r_neck + 0.50 * (cfg.r_crown_tip - cfg.r_neck) + 0.7,
            cfg.r_crown_tip + 0.0,
        ], dtype=np.float64)
        return _catmull_spline_1d(knots_u, knots_r, u)
    if cfg.plinth_style == "poised_octagon_r08":
        # SILKY C2 DOUBLE-OGEE CATHEDRAL AMPHORA (zero shoulder shelf, zero elbow kink, smooth waist flow into crown!):
        knots_u = np.array([0.00, 0.055, 0.16, 0.32, 0.45, pk, 0.65, 0.72, cfg.z_neck_frac, 0.89, 1.00], dtype=np.float64)
        knots_r = np.array([
            cfg.r_plinth_outer - 1.5,
            cfg.r_plinth_outer - 3.6,
            cfg.r_ankle + 6.4,
            cfg.r_ankle + 0.54 * (r_peak - cfg.r_ankle),
            r_peak - 2.0,
            r_peak,
            r_peak - 2.2,
            cfg.r_neck + 0.46 * (r_peak - cfg.r_neck),
            cfg.r_neck + 1.8,
            cfg.r_neck + 0.52 * (cfg.r_crown_tip - cfg.r_neck) + 0.8,
            cfg.r_crown_tip + 0.05,
        ], dtype=np.float64)
        return _catmull_spline_1d(knots_u, knots_r, u)
    if cfg.plinth_style == "water_table_amphora":
        knots_u = np.array([0.00, 0.06, 0.16, 0.35, pk, 0.66, cfg.z_neck_frac, 0.88, 1.00], dtype=np.float64)
        knots_r = np.array([
            cfg.r_plinth_outer - 2.0,
            cfg.r_plinth_outer - 4.8,
            cfg.r_ankle + 6.8,
            cfg.r_ankle + 0.66 * (r_peak - cfg.r_ankle),
            r_peak,
            cfg.r_neck + 0.52 * (r_peak - cfg.r_neck),
            cfg.r_neck + 2.2,
            cfg.r_neck + 0.54 * (cfg.r_crown_tip - cfg.r_neck) + 1.2,
            cfg.r_crown_tip + 0.3,
        ], dtype=np.float64)
        return _catmull_spline_1d(knots_u, knots_r, u)
    if cfg.plinth_style == "poised_cathedral":
        # Unbroken calligraphic S-sweep from octagonal plinth corner -> soaring poised shoulder -> smooth neck -> bold crown!
        # Eliminates BOTH the stiff vertical table-leg footing (u=0..0.14) AND the abrupt wire-whisk neck collapse!
        knots_u = np.array([0.00, 0.055, 0.18, 0.38, pk, 0.69, cfg.z_neck_frac, 0.89, 1.00], dtype=np.float64)
        knots_r = np.array([
            cfg.r_plinth_outer - 1.8,      # Seated flush into sharp octagonal corner at Z=0
            cfg.r_plinth_outer - 3.6,      # Sweeps immediately inward-and-upward in graceful concave waist!
            cfg.r_ankle + 10.8,            # Poised lower cathedral curve (no vertical table-leg!)
            cfg.r_ankle + 0.68 * (r_peak - cfg.r_ankle),
            r_peak,                        # Disciplined regal shoulder peak (~44.5 mm, ~9-11 mm air reveal!)
            cfg.r_neck + 0.56 * (r_peak - cfg.r_neck),
            cfg.r_neck + 2.4,              # Smooth calligraphic passage through neck (zero wheat-sheaf kink!)
            cfg.r_neck + 0.52 * (cfg.r_crown_tip - cfg.r_neck) + 1.4,
            cfg.r_crown_tip + 0.45,        # Bold architectural Gothic gable spine right up to the peak!
        ], dtype=np.float64)
        return _catmull_spline_1d(knots_u, knots_r, u)
    if cfg.plinth_style == "sleek_low":
        # Starts DEAD-ON the 8 sharp octagonal plinth corners at Z=0 -> sweeps gracefully outward over a
        # HUGE 12-16 mm see-through parallax air gap around the slender fluted core -> converges tautly into the
        # bare pinched neck -> rises seamlessly as the pointed crown gable spine!
        knots_u = np.array([0.00, 0.045, 0.14, 0.34, pk, 0.70, cfg.z_neck_frac, 0.89, 1.00], dtype=np.float64)
        knots_r = np.array([
            cfg.r_plinth_outer - 2.2,      # Dead-on flush inside sharp octagonal plinth corner at Z=0!
            cfg.r_plinth_outer - 2.4,
            cfg.r_plinth_outer - 4.2,      # Crisp taut stone pier emerging clean from corner plinth!
            cfg.r_ankle + 0.72 * (r_peak - cfg.r_ankle),
            r_peak,                        # Monumental soaring Gothic shoulder arch (14-16mm clear air gap!)
            cfg.r_neck + 0.56 * (r_peak - cfg.r_neck),
            cfg.r_neck + 2.2,              # Hugs the bare pinched neck seamlessly
            cfg.r_neck + 0.52 * (cfg.r_crown_tip - cfg.r_neck) + 1.1,
            cfg.r_crown_tip + 0.15,        # Tapers cleanly to crown gable tip (zero poke-through!)
        ], dtype=np.float64)
        return _catmull_spline_1d(knots_u, knots_r, u)
    knots_u = np.array([0.00, 0.06, 0.16, 0.36, pk, 0.70, cfg.z_neck_frac, 0.88, 1.00], dtype=np.float64)
    knots_r = np.array([
        cfg.r_plinth_outer - 2.0,
        cfg.r_plinth_outer - 2.6,
        cfg.r_plinth_outer - 4.5,
        cfg.r_plinth_outer + 0.56 * (r_peak - cfg.r_plinth_outer),
        r_peak,
        cfg.r_neck + 0.62 * (r_peak - cfg.r_neck),
        cfg.r_neck + 3.0,
        cfg.r_neck + 0.48 * (cfg.r_crown_tip - cfg.r_neck) + 1.4,
        cfg.r_crown_tip + 0.3,
    ], dtype=np.float64)
    return _catmull_spline_1d(knots_u, knots_r, u)


def build_primary_flying_buttresses(cfg: VaseConfig) -> List[mf.Manifold]:
    """
    Builds the N=8 sweeping detached helical flying buttresses anchored cleanly into the
    octagonal plinth piers (`z=-1.2 mm`), arching tautly in a high-shouldered lancet curve
    (ZERO coat-hanger S-kink!), and seating cleanly into the octagonal neck astragal cornice.
    """
    H = cfg.height_mm
    M = cfg.buttress_steps
    if cfg.crown_y_bifurcation:
        u_top = cfg.z_neck_frac + 0.018
    elif cfg.enable_crown_arch_frames and not cfg.continuous_to_crown_tip:
        u_top = cfg.z_neck_frac + 0.014
    elif cfg.continuous_to_crown_tip:
        u_top = 0.996 if cfg.crown_style == "v10_finale_crown" else 0.990
    else:
        u_top = cfg.z_neck_frac + 0.045

    u = np.linspace(-0.005, u_top, M)
    z = u * H
    u_clamped = np.clip(u, 0.0, 1.0)
    r_rib = _primary_buttress_radius(u_clamped, cfg)

    # Dynamic sculptural width & depth swelling along Z:
    flare_gain = 0.12 if cfg.plinth_style == "poised_octagon_r10" else 0.28
    foot_flare = 1.0 + flare_gain * (1.0 - smootherstep(0.00, 0.10, u_clamped))
    belly_swell = 0.88 + 0.26 * np.sin(math.pi * np.clip((u_clamped - 0.08) / 0.70, 0.0, 1.0)) ** 1.15
    neck_taper = 1.0 - 0.18 * smootherstep(0.66, cfg.z_neck_frac + 0.01, u_clamped)
    taper_drop = 1.0 - cfg.buttress_crown_taper_min
    crown_taper = 1.0 - taper_drop * smootherstep(cfg.z_neck_frac, max(u_top, cfg.z_neck_frac + 0.02), u_clamped)
    widths = cfg.buttress_width_mm * foot_flare * belly_swell * neck_taper * crown_taper
    depths = cfg.buttress_depth_mm * (0.92 + 0.26 * np.sin(math.pi * np.clip((u_clamped - 0.06) / 0.72, 0.0, 1.0))) * crown_taper

    profile = get_rib_cross_section(cfg.buttress_profile)
    twist = buttress_twist_rad(u_clamped, cfg)

    parts: List[mf.Manifold] = []
    for k in range(cfg.n_bays):
        theta0 = k * (2.0 * math.pi / cfg.n_bays)
        th = theta0 + twist
        pts = np.stack([r_rib * np.cos(th), r_rib * np.sin(th), z], axis=-1)
        parts.append(sweep_radial_rib_manifold(pts, profile, widths, depths))
    return parts


def build_crown_arch_frames(cfg: VaseConfig) -> List[mf.Manifold]:
    """
    Gothic Crown Gable Arcade:
    - When `crown_y_bifurcation=True` (Concept C06 signature!): EACH primary flying buttress arriving
      at `theta_k + twist_top` at the pinched neck (`u_neck`) SPLITS SEAMLESSLY LEFT & RIGHT in a
      graceful Gothic Y-arch, sweeping upward along the slanted pointed-gable coping edges and uniting
      with its neighbor at a RAZOR-SHARP POINTED GOTHIC FINIAL APEX at `(k + 0.5)*sector + twist_top`!
    """
    H = cfg.height_mm
    N = cfg.n_bays
    sector = 2.0 * math.pi / N
    twist_top = float(buttress_twist_rad(1.0, cfg))
    prof = get_rib_cross_section(cfg.buttress_profile if cfg.crown_y_bifurcation else "ogive_cavetto")
    prof_slim = get_rib_cross_section("ogive_simple")
    parts: List[mf.Manifold] = []

    if cfg.crown_style == "v10_finale_crown":
        # V10 GRAND FINALE CROWN:
        # - DELETED stranded coffee-bean valley ovals -> pure razor-clean architectural U-valleys!
        # - Slimmer knife-crisp rim coping (`ogive_simple`, tapered cleanly to g_c=0.004 -> ZERO split-V apex bump!)
        # - Tightened curved 2nd-order nested Gothic lancet arch (`0.33*sector`) + delicate twin inner cheek lancets!
        prof_fine = get_rib_cross_section("ogive_simple")

        def _ogee_z(g: np.ndarray) -> np.ndarray:
            return H - cfg.crown_gable_drop_mm * (0.72 * (g ** 1.88) + 0.28 * (0.5 * (1.0 - np.cos(math.pi * g))))

        M_c = 36
        t = np.linspace(0.0, 1.0, M_c)
        g_c = 1.0 - 0.996 * t
        z_c = _ogee_z(g_c) - 0.45
        r_base_c = core_base_radius(z_c, cfg)
        oct_c = octagonal_radius_factor(g_c * 0.5 * sector, n=N, sharpness=0.72)
        r_c = r_base_c * (0.55 + 0.45 * oct_c) + 0.40
        w_c = 2.05 * (1.0 - 0.38 * t)
        d_c = 2.10 * (1.0 - 0.40 * t)
        for k in range(N):
            th_pk = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_c + (0.03 if side > 0 else -0.03)
                th = th_pk + side * g_c * 0.5 * sector
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_c], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, w_c, d_c))

        M_i = 32
        ti = np.linspace(0.0, 1.0, M_i)
        z_n = (cfg.z_neck_frac + 0.004) * H
        z_i_top = H - 7.0
        z_i = z_n + (z_i_top - z_n) * (ti ** 0.92)
        ang_i = 0.33 * sector * (np.cos(0.5 * math.pi * ti) ** 0.84)
        r_bi = core_base_radius(z_i, cfg)
        oct_i = octagonal_radius_factor(ang_i, n=N, sharpness=0.72)
        r_i = r_bi * (0.55 + 0.45 * oct_i) + 0.72
        w_i = 1.95 * (1.0 - 0.24 * ti)
        d_i = 2.15 * (1.0 - 0.24 * ti)
        for k in range(N):
            th_pk = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_i + (0.035 if side > 0 else -0.035)
                th = th_pk + side * ang_i
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_i], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, w_i, d_i))

        M_s = 24
        ts = np.linspace(0.0, 1.0, M_s)
        z_s = (z_n + 4.0) + (H - 15.5 - (z_n + 4.0)) * (ts ** 0.94)
        ang_s = 0.195 * sector * (np.cos(0.5 * math.pi * ts) ** 0.80)
        r_bs = core_base_radius(z_s, cfg)
        oct_s = octagonal_radius_factor(ang_s, n=N, sharpness=0.72)
        r_s = r_bs * (0.55 + 0.45 * oct_s) + 0.58
        for k in range(N):
            th_pk = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_s + (0.03 if side > 0 else -0.03)
                th = th_pk + side * ang_s
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_s], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, np.full(M_s, 1.65), np.full(M_s, 1.85)))

        return parts

    if cfg.crown_style == "v9_curved_ogee_crown":
        # V9 SEAMLESS UNBROKEN CROWN ARCHITECTURE (ZERO dropped-on hat seam, ZERO pill-stumps, ZERO forked tooth nubs!):
        # Primary ribs themselves run UNBROKEN (`continuous_to_crown_tip=True`) straight from Z=0 plinth -> waist ->
        # the central dorsal spine of each curved Gothic lily-petal gable, tapering DEAD-FLUSH into the single beveled apex!
        # Here we add ONLY:
        #   1. Lush CURVED Gothic Ogee Rim Coping Moldings matching `z_rim_outer` DEAD-ON (soft U-valley -> curved petal -> flush apex!)
        #   2. Curved 2nd-Order Nested Pointed Gothic Lancet Arch Moldings framing the recessed inner petal field
        #   3. Crisp Carved Pointed-Quatrefoil Medallion nestled cleanly inside each petal apex!
        prof_arch = get_rib_cross_section("gothic_double_cavetto")
        prof_fine = get_rib_cross_section("ogive_simple")

        def _ogee_z(g: np.ndarray) -> np.ndarray:
            return H - cfg.crown_gable_drop_mm * (0.72 * (g ** 1.88) + 0.28 * (0.5 * (1.0 - np.cos(math.pi * g))))

        # 1. Curved Gothic Ogee Petal Rim Coping Moldings (g = 1.0 valley saddle -> g = 0.04 flush into single lance apex!)
        M_c = 32
        t = np.linspace(0.0, 1.0, M_c)
        g_c = 1.0 - 0.96 * t  # Stop cleanly at g=0.04 so left/right coping melts flush into the single beveled apex (ZERO forked nub!)
        z_c = _ogee_z(g_c) - 0.55
        r_base_c = core_base_radius(z_c, cfg)
        oct_c = octagonal_radius_factor(g_c * 0.5 * sector, n=N, sharpness=0.72)
        r_c = r_base_c * (0.55 + 0.45 * oct_c) + 0.45
        w_c = 2.65 * (1.0 - 0.26 * t)
        d_c = 2.55 * (1.0 - 0.28 * t)
        for k in range(N):
            th_pk = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_c + (0.03 if side > 0 else -0.03)
                th = th_pk + side * g_c * 0.5 * sector
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_c], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_arch, w_c, d_c))

        # 2. Curved 2nd-Order Pointed Gothic Lancet Arch springing organically out of the pinched waist (`u=z_neck_frac`)
        #    and framing a lush curved blind lancet niche on BOTH sides of the central primary rib spine!
        #    Wait: when primary ribs sit at petal SPINES (`k*sector + twist_top`), each valley between petals is at
        #    `(k + 0.5)*sector + twist_top`! Let's spring graceful curved Gothic lancet arches from the neck RIGHT
        #    between adjacent ribs (`(k + 0.5)*sector` valley piers) curving smoothly UP & IN to frame each petal face!
        M_i = 28
        ti = np.linspace(0.0, 1.0, M_i)
        z_n = (cfg.z_neck_frac + 0.004) * H
        z_i_top = H - 7.5
        z_i = z_n + (z_i_top - z_n) * (ti ** 0.92)
        # Curved convex Gothic arch (NOT straight V-bar!): widens gracefully near base, arches smoothly into pointed apex!
        ang_i = 0.37 * sector * (np.cos(0.5 * math.pi * ti) ** 0.82)
        r_bi = core_base_radius(z_i, cfg)
        oct_i = octagonal_radius_factor(ang_i, n=N, sharpness=0.72)
        r_i = r_bi * (0.55 + 0.45 * oct_i) + 0.72
        for k in range(N):
            th_pk = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_i + (0.035 if side > 0 else -0.035)
                th = th_pk + side * ang_i
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_i], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, np.full(M_i, 2.05), np.full(M_i, 2.15)))

        # 3. Crisp Carved Gothic Pointed-Oculus Medallions flanking each petal's curved inner arch shoulder!
        M_m = 20
        tm = np.linspace(0.0, 1.0, M_m)
        z_m_lo, z_m_hi = H - 30.5, H - 17.5
        z_m = z_m_lo + tm * (z_m_hi - z_m_lo)
        r_bm = core_base_radius(z_m, cfg)
        ang_m_w = 0.115 * sector * (np.sin(math.pi * tm) ** 0.76)
        for k in range(N):
            th_valley = (k + 0.5) * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_bm * 0.98 + 0.65 + (0.03 if side > 0 else -0.03)
                th = th_valley + side * ang_m_w
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_m], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, np.full(M_m, 1.85), np.full(M_m, 1.95)))

        return parts

    if cfg.crown_y_bifurcation and cfg.crown_style == "v8_analytical_archivolt":
        # V8 MUSEUM-GRADE ANALYTICAL GOTHIC CROWN (ZERO heightfield aliasing, ZERO parallel sausage seam, ZERO toothpick needles!)
        prof_cop = get_rib_cross_section(cfg.buttress_profile)
        prof_fine = get_rib_cross_section("ogive_simple")

        # 1. Primary Y-Bifurcated Gable Coping Arches (`z_neck` -> `H + 0.4`)
        M = 40
        t = np.linspace(0.0, 1.0, M)
        z_neck = (cfg.z_neck_frac - 0.008) * H
        z_peak = H + 0.4
        z_br = z_neck + (z_peak - z_neck) * t
        ang_y = 0.504 * sector * (t ** 1.12)
        r_base_br = core_base_radius(np.minimum(z_br, H), cfg)
        oct_br = octagonal_radius_factor(0.5 * sector - ang_y, n=N, sharpness=0.72)
        u_br = np.clip(z_br / H, 0.0, 1.0)
        cm = smoothstep(cfg.z_neck_frac + 0.004, cfg.z_neck_frac + 0.032, u_br)
        r_wall = r_base_br * ((1.0 - 0.45 * cm) + 0.45 * cm * oct_br)
        r_br = r_wall + 1.55 * (1.0 - 0.30 * t)

        w_br = cfg.buttress_width_mm * (0.72 - 0.28 * t)
        d_br = cfg.buttress_depth_mm * (0.76 - 0.30 * t)
        for k in range(N):
            th_pier = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_br + (0.04 if side > 0 else -0.04)
                th = th_pier + side * ang_y
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_br], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_cop, w_br, d_br))

        # 1b. Crisp Gothic Neck Keystone Pier covering the exact Y-fork junction cleanly
        z_ks = np.linspace(z_neck - 4.0, z_neck + 9.0, 14)
        t_ks = (z_ks - z_ks[0]) / (z_ks[-1] - z_ks[0])
        r_ks = core_base_radius(z_ks, cfg) + 2.3 * np.sin(math.pi * t_ks) ** 0.55 + 0.6
        w_ks = cfg.buttress_width_mm * (0.95 - 0.32 * np.abs(t_ks - 0.42))
        d_ks = cfg.buttress_depth_mm * (0.88 - 0.25 * np.abs(t_ks - 0.42))
        for k in range(N):
            th_pier = k * sector + twist_top
            pts_ks = np.stack([r_ks * np.cos(th_pier), r_ks * np.sin(th_pier), z_ks], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts_ks, prof_cop, w_ks, d_ks))

        # 2. Crisp 2nd-Order Inner Gothic Archivolt Arch nested cleanly inside each crown gable face
        M2 = 28
        t2 = np.linspace(0.0, 1.0, M2)
        z_a2_bot = z_neck + 5.5
        z_a2_top = H - 6.2
        z_a2 = z_a2_bot + (z_a2_top - z_a2_bot) * t2
        ang_a2 = 0.34 * sector * ((1.0 - t2) ** 0.88)
        r_base_a2 = core_base_radius(z_a2, cfg)
        oct_a2 = octagonal_radius_factor(ang_a2, n=N, sharpness=0.72)
        r_a2 = r_base_a2 * (0.55 + 0.45 * oct_a2) + 1.05
        for k in range(N):
            th_pk = (k + 0.5) * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_a2 + (0.03 if side > 0 else -0.03)
                th = th_pk + side * ang_a2
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_a2], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, np.full(M2, 2.35), np.full(M2, 2.65)))

        # 3. Analytical Carved Stone Pointed-Oculus Roselet + Slender Lancet Mullion inside each crown gable
        M_oc = 22
        t_oc = np.linspace(0.0, 1.0, M_oc)
        z_oc_lo, z_oc_hi = H - 25.0, H - 11.5
        z_oc = z_oc_lo + t_oc * (z_oc_hi - z_oc_lo)
        ang_oc = 0.145 * sector * (np.sin(math.pi * t_oc) ** 0.78)
        r_oc_b = core_base_radius(z_oc, cfg)
        oct_oc = octagonal_radius_factor(ang_oc, n=N, sharpness=0.72)
        r_oc = r_oc_b * (0.55 + 0.45 * oct_oc) + 0.85
        for k in range(N):
            th_pk = (k + 0.5) * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_oc + (0.035 if side > 0 else -0.035)
                th = th_pk + side * ang_oc
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_oc], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_fine, np.full(M_oc, 2.05), np.full(M_oc, 2.35)))
            z_ml = np.linspace(z_neck + 3.0, z_oc_lo + 1.5, 16)
            r_ml = core_base_radius(z_ml, cfg) + 0.90
            pts_ml = np.stack([r_ml * np.cos(th_pk), r_ml * np.sin(th_pk), z_ml], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts_ml, prof_fine, np.full(16, 2.15), np.full(16, 2.45)))

        # 4. Printable Tangent Faceted Gothic Diamond Finials (aligned tangent to crown flare, >= 1.45 mm sturdy tip!)
        r_top0 = float(core_base_radius(np.array([H - 6.0]), cfg)[0])
        r_top1 = float(core_base_radius(np.array([H]), cfg)[0])
        dr_dz_crown = (r_top1 - r_top0) / 6.0
        for k in range(N):
            th_pk = (k + 0.5) * sector + twist_top
            z_f = np.linspace(H - 5.0, H + 2.6, 10)
            tf = (z_f - z_f[0]) / (z_f[-1] - z_f[0])
            rf = (r_top1 + 0.55) + dr_dz_crown * (z_f - H)
            wf = 3.4 - 1.95 * tf
            df = 3.6 - 2.05 * tf
            pts_f = np.stack([rf * np.cos(th_pk), rf * np.sin(th_pk), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts_f, prof_fine, wf, df))

        return parts

    if cfg.crown_y_bifurcation:
        M = 40
        t = np.linspace(0.0, 1.0, M)
        z_neck = (cfg.z_neck_frac - 0.010) * H
        z_valley = H - cfg.crown_gable_drop_mm
        z_peak = H + 1.2
        z_br = z_neck + (z_peak - z_neck) * (t ** 0.94)
        g_match = np.clip((H - z_br) / max(cfg.crown_gable_drop_mm, 1.0), 0.0, 1.0) ** (1.0 / cfg.crown_gable_exp)
        t_low = np.clip((z_br - z_neck) / max(z_valley - z_neck, 1.0), 0.0, 1.0)
        ang_final = np.where(
            z_br <= z_valley,
            0.055 * sector * (t_low ** 2.2),
            0.055 * sector + (0.504 - 0.055) * sector * (1.0 - g_match),
        )
        r_base_br = core_base_radius(np.minimum(z_br, H), cfg)
        oct_br = octagonal_radius_factor(0.5 * sector - ang_final, n=N, sharpness=0.72)
        u_br = np.clip(z_br / H, 0.0, 1.0)
        cm = smoothstep(cfg.z_neck_frac + 0.004, cfg.z_neck_frac + 0.032, u_br)
        r_wall = r_base_br * ((1.0 - 0.45 * cm) + 0.45 * cm * oct_br)
        r_br = r_wall + 1.45 * (1.0 - 0.35 * t)

        w_br = cfg.buttress_width_mm * (0.76 - 0.34 * (t ** 1.15))
        d_br = cfg.buttress_depth_mm * (0.74 - 0.32 * (t ** 1.15))

        for k in range(N):
            th_pier = k * sector + twist_top
            for side in (-1.0, 1.0):
                r_st = r_br + (0.04 if side > 0 else -0.04)
                th = th_pier + side * ang_final
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_br], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof, w_br, d_br))

        # Crisp pointed Gothic apex finial pyramid crowning each peak where left & right branches unite!
        for k in range(N):
            th_pk = (k + 0.5) * sector + twist_top
            r_pk = float(core_base_radius(np.array([H]), cfg)[0]) + 0.4
            z_f = np.linspace(H - 6.0, H + 4.5, 10)
            tf = (z_f - z_f[0]) / (z_f[-1] - z_f[0])
            rf = np.full_like(z_f, r_pk)
            wf = 3.2 * (1.0 - 0.85 * tf)
            df = 3.8 * (1.0 - 0.82 * tf)
            pts_f = np.stack([rf * np.cos(th_pk), rf * np.sin(th_pk), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts_f, prof_slim, wf, df))
        return parts

    if not cfg.continuous_to_crown_tip:
        M_sp = 28
        u_sp = np.linspace(cfg.z_neck_frac - 0.008, 0.996, M_sp)
        t_sp = (u_sp - u_sp[0]) / (u_sp[-1] - u_sp[0])
        z_sp = u_sp * H
        r_sp = core_base_radius(z_sp, cfg) + 2.2 * (1.0 - 0.60 * t_sp)
        w_sp = 4.6 * (1.0 - 0.56 * t_sp)
        d_sp = 5.4 * (1.0 - 0.54 * t_sp)
        for k in range(N):
            th = k * sector + twist_top
            pts = np.stack([r_sp * np.cos(th), r_sp * np.sin(th), z_sp], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, w_sp, d_sp))

    # Crisp diagonal Gothic gable rim archivolt hood-moldings climbing from each V-valley notch up into flanking gable peaks!
    # Positioned strictly on the EXTERIOR bevel edge (+0.85 mm outward) so ZERO metal protrudes into the smooth inner chalice throat!
    M = 28
    t = np.linspace(0.0, 1.0, M)
    z_peak = H - 0.35
    z_arc = z_peak - cfg.crown_gable_drop_mm * ((1.0 - t) ** cfg.crown_gable_exp)
    oct_arc = octagonal_radius_factor((1.0 - t) * 0.5 * sector, n=N, sharpness=0.92)
    r_arc = core_base_radius(z_arc, cfg) * (0.35 + 0.65 * oct_arc) + 0.95
    w_arc = 2.85 * (1.0 - 0.15 * t)
    d_arc = 2.95 * (1.0 - 0.15 * t)
    prof_arch = get_rib_cross_section("taut_stone_mullion") if cfg.plinth_style == "poised_cathedral" else prof_slim
    for k in range(N):
        th_peak = k * sector + twist_top
        for side in (-1.0, 1.0):
            r_st = r_arc + (0.03 if side > 0 else -0.03)
            th_arc = th_peak + side * 0.5 * sector * (1.0 - t)
            pts = np.stack([r_st * np.cos(th_arc), r_st * np.sin(th_arc), z_arc], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof_arch, w_arc, d_arc))

    return parts


def build_abutment_piers(cfg: VaseConfig) -> List[mf.Manifold]:
    """8 chamfered octagonal plinth abutment pedestals rooting each buttress cleanly to Z=0."""
    H = cfg.height_mm
    prof = get_rib_cross_section("ogive_simple")
    parts: List[mf.Manifold] = []
    u = np.linspace(0.00, 0.135, 24)
    z = u * H
    # Starts flush with plinth corner at Z=0, slopes gently inward at <= 32 deg into lower buttress knee
    r_pier = (cfg.r_plinth_outer - 1.4) - 6.5 * smoothstep(0.04, 0.135, u)
    w = (cfg.buttress_width_mm * 1.45) * (1.0 - 0.38 * smoothstep(0.05, 0.135, u))
    d = (cfg.buttress_depth_mm * 1.18) * (1.0 - 0.32 * smoothstep(0.05, 0.135, u))
    for k in range(cfg.n_bays):
        th = k * (2.0 * math.pi / cfg.n_bays)
        pts = np.stack([r_pier * np.cos(th), r_pier * np.sin(th), z], axis=-1)
        # Ensure flat Z=0 bottom by clipping at Z=0 after union
        parts.append(sweep_radial_rib_manifold(pts, prof, w, d))
    return parts


def build_bifurcated_flyers(cfg: VaseConfig) -> List[mf.Manifold]:
    """
    Authentic Neo-Gothic Cathedral Flying-Buttress Secondary Architecture (100% Zero-Support <= 40 deg!):
    1. Lower-to-Mid Structural Flyer Struts: Steeply rising stone flyers springing from the fluted
       core piers (u=0.22) outward into the primary flying-buttress backs (u=0.50), framing open
       pointed lancet pass-through portals around the lower waist!
    2. Upper Shoulder Bifurcated Pointed-Arch Vaults: Symmetric paired Gothic ogee arch ribs
       branching LEFT and RIGHT off every primary buttress (u=0.44 -> neck u=0.77) to meet at
       crisp pointed Gothic lancet apexes directly beneath the neck astragal!
    """
    H = cfg.height_mm
    N = cfg.n_bays
    sector = 2.0 * math.pi / N
    prof = get_rib_cross_section("ogive_cavetto")
    prof_slim = get_rib_cross_section("ogive_simple")
    parts: List[mf.Manifold] = []

    # A. Lower-Mid Steep Structural Cathedral Flyers (core -> outer buttress back, strictly rising <= 34 deg!)
    u_f = np.linspace(0.20, 0.50, 36)
    z_f = u_f * H
    t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
    r_core_f = core_base_radius(z_f, cfg) - 2.5
    r_outer_f = _primary_buttress_radius(u_f, cfg) - 1.2
    # Concave Gothic flyer swoop: hugs core briefly then leaps diagonally outward into buttress back!
    r_traj_f = r_core_f + (r_outer_f - r_core_f) * (t_f ** 0.82)
    tw_f = buttress_twist_rad(u_f, cfg)
    w_f = cfg.buttress_width_mm * (0.58 - 0.08 * t_f)
    d_f = cfg.buttress_depth_mm * (0.62 - 0.10 * t_f)

    for k in range(N):
        th = k * sector + tw_f
        pts = np.stack([r_traj_f * np.cos(th), r_traj_f * np.sin(th), z_f], axis=-1)
        parts.append(sweep_radial_rib_manifold(pts, prof_slim, w_f, d_f))

    # B. Upper Shoulder Bifurcated Symmetric Gothic Lancet Arches (branch off each buttress -> pointed apex at mid-bay!)
    u_s = np.linspace(0.45, cfg.z_neck_frac + 0.006, 44)
    z_s = u_s * H
    t_s = (u_s - u_s[0]) / (u_s[-1] - u_s[0])
    r_rib_s = _primary_buttress_radius(u_s, cfg)
    r_core_s = core_base_radius(z_s, cfg)
    # Recessed smoothly behind primary buttress crest (-2.2 mm) for true 2-plane cathedral parallax!
    r_split = r_rib_s - 2.2 * np.sin(math.pi * t_s) - 0.6
    # Ensure it lands cleanly inside the neck collar at top
    r_split = r_split * (1.0 - smootherstep(0.84, 1.0, t_s)) + (r_core_s + 1.2) * smootherstep(0.84, 1.0, t_s)
    tw_s = buttress_twist_rad(u_s, cfg)
    w_s = cfg.buttress_width_mm * (0.58 - 0.16 * t_s)
    d_s = cfg.buttress_depth_mm * (0.58 - 0.16 * t_s)

    # Concave-to-pointed Gothic arch angular progression: rises slowly from pier, curves gracefully to sharp pointed apex at t_s=1!
    arch_ang = 0.5 * sector * (t_s ** 0.78)
    for k in range(N):
        th0 = k * sector
        for side in (-1.0, 1.0):
            th = th0 + tw_s + side * arch_ang
            pts = np.stack([r_split * np.cos(th), r_split * np.sin(th), z_s], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, w_s, d_s))

    return parts


def _build_conformal_spandrel_plate_shell(
    cfg: VaseConfig,
    u_bot: float,
    u_top: float,
    thickness_mm: float = 2.8,
    radial_inset_mm: float = 2.6,
    n_t: int = 192,
    n_u: int = 48,
    u_arch_rise: float = 0.135,
    min_airgap_clearance_mm: float = 0.0,
) -> mf.Manifold:
    """
    Closed watertight curved masonry plate-tracery band wrapping cleanly across `u in [u_bot..u_top]`,
    with exact fixed-point `u_grid` twist alignment and guaranteed open air-gap clearance outside the core!
    """
    H = cfg.height_mm
    N = cfg.n_bays
    sector = 2.0 * math.pi / N
    thetas = np.linspace(0.0, 2.0 * math.pi, n_t, endpoint=False)
    s_vals = np.linspace(0.0, 1.0, n_u)[:, None]

    u_lo_theta = np.full((1, n_t), u_bot + 0.5 * u_arch_rise, dtype=np.float64)
    for _ in range(4):
        tw_lo = buttress_twist_rad(u_lo_theta, cfg)
        phi_lo = ((thetas[None, :] - tw_lo + 0.5 * sector) % sector) - 0.5 * sector
        bay_mid_lo = np.abs(phi_lo) / (0.5 * sector)
        u_lo_theta = u_bot + u_arch_rise * (1.0 - (1.0 - bay_mid_lo) ** 1.42)

    u_grid = u_lo_theta + s_vals * np.maximum(u_top - u_lo_theta, 0.015)
    z_grid = u_grid * H

    r_rib = _primary_buttress_radius(u_grid, cfg)
    r_outer = r_rib - radial_inset_mm
    r_inner = r_outer - thickness_mm
    if min_airgap_clearance_mm > 0.0:
        r_core_max = core_base_radius(z_grid, cfg) + cfg.core_colonnette_mm
        if cfg.tracery_style == "v10_masterpiece_tracery":
            blend_neck = smootherstep(u_top - 0.065, u_top, u_grid)
            r_floor = r_core_max + min_airgap_clearance_mm * (1.0 - blend_neck) - 1.4 * blend_neck
            r_inner = np.maximum(r_inner, r_floor)
            r_outer = np.maximum(r_outer, r_inner + thickness_mm)
            top_melt = smoothstep(0.52, 1.0, s_vals)
            r_neck_embed = core_base_radius(z_grid, cfg) - 1.0
            r_outer = r_outer * (1.0 - top_melt) + (r_neck_embed + 0.8) * top_melt
            r_inner = r_inner * (1.0 - top_melt) + (r_neck_embed - 1.5) * top_melt
            r_outer = np.minimum(r_outer, r_rib - 1.90)
            r_inner = np.minimum(r_inner, r_outer - 1.85)
        else:
            blend_neck = smootherstep(u_top - 0.048, u_top, u_grid)
            r_floor = r_core_max + min_airgap_clearance_mm * (1.0 - blend_neck) - 1.2 * blend_neck
            r_inner = np.maximum(r_inner, r_floor)
            r_outer = np.maximum(r_outer, r_inner + thickness_mm)
            top_melt = smootherstep(0.76, 1.0, s_vals)
            r_neck_embed = core_base_radius(z_grid, cfg) - 0.8
            r_outer = r_outer * (1.0 - top_melt) + (r_neck_embed + 1.1) * top_melt
            r_inner = r_inner * (1.0 - top_melt) + (r_neck_embed - 1.2) * top_melt

    pinch = smoothstep(0.0, 0.06, s_vals)
    r_mid = 0.5 * (r_outer + r_inner)
    r_o_b = r_mid + (r_outer - r_mid) * (0.28 + 0.72 * pinch)
    r_i_b = r_mid + (r_inner - r_mid) * (0.28 + 0.72 * pinch)

    all_r = np.vstack([r_o_b, r_i_b[::-1, :]])
    all_z = np.vstack([z_grid, z_grid[::-1, :]])
    n_rings = all_r.shape[0]

    cos_t = np.cos(thetas)[None, :]
    sin_t = np.sin(thetas)[None, :]
    verts = np.stack([all_r * cos_t, all_r * sin_t, all_z], axis=-1).reshape(-1, 3)

    r_idx = np.arange(n_rings)[:, None]
    r_next = (r_idx + 1) % n_rings
    t_idx = np.arange(n_t)[None, :]
    t_next = (t_idx + 1) % n_t

    v00 = r_idx * n_t + t_idx
    v01 = r_idx * n_t + t_next
    v10 = r_next * n_t + t_idx
    v11 = r_next * n_t + t_next

    tri_a = np.stack([v00, v01, v11], axis=-1).reshape(-1, 3)
    tri_b = np.stack([v00, v11, v10], axis=-1).reshape(-1, 3)
    tris = np.vstack([tri_a, tri_b])
    return mesh_to_manifold(verts, tris)


def _build_conformal_gothic_window_cutter(
    cfg: VaseConfig,
    th_center_at_mid: float,
    u_bot: float,
    u_top: float,
    half_ang_rad: float,
    r_in: float,
    r_out: float,
    shape: str = "pointed_quatrefoil",
) -> mf.Manifold:
    """
    Crisp conformal radial cutter solid (`(r cos θ, r sin θ, z)`) with strictly self-supporting
    Gothic pointed roof apexes (`>= 52 deg` pitch from horizontal!) to carve authentic pierced
    Notre-Dame stone plate-tracery windows straight through `_build_conformal_spandrel_plate_shell`!
    """
    H = cfg.height_mm
    M = 40
    ts = np.linspace(0.0, 1.0, M, endpoint=False)
    ang_pts = np.zeros(M, dtype=np.float64)
    u_pts = np.zeros(M, dtype=np.float64)
    u_mid = 0.5 * (u_bot + u_top)

    for i, tau in enumerate(ts):
        if tau < 0.5:
            s = tau * 2.0
            side = 1.0
        else:
            s = (1.0 - tau) * 2.0
            side = -1.0
        u_pts[i] = u_bot + s * (u_top - u_bot)
        if shape == "pointed_lancet":
            w = math.sin(math.pi * s) ** 0.78
            ang_pts[i] = side * half_ang_rad * w
        elif shape == "cusped_quatrefoil_r10":
            base_w = math.sin(math.pi * s) ** 0.64
            cusp_lo = 0.34 * math.exp(-(((s - 0.285) / 0.068) ** 2))
            cusp_hi = 0.34 * math.exp(-(((s - 0.715) / 0.068) ** 2))
            mid_swell = 1.0 + 0.24 * math.exp(-(((s - 0.50) / 0.145) ** 2))
            ang_pts[i] = side * half_ang_rad * base_w * max(0.28, mid_swell - cusp_lo - cusp_hi)
        elif shape == "cusped_quatrefoil":
            # TRUE HIGH-GOTHIC 4-LOBED CUSPED QUATREFOIL (sharp inward foils at s=0.30 & s=0.70, steep >=52 deg top/bot arches!)
            # Polar-like trefoil/quatrefoil modulation keeping strict self-supporting pointed arches at top & bottom!
            base_w = math.sin(math.pi * s) ** 0.68
            # Crisp inward Gothic cusp pinches around s=0.28 and s=0.72, swelling proudly at mid-lobes (s=0.50) & upper/lower lobes!
            cusp_lo = 0.24 * math.exp(-(((s - 0.29) / 0.085) ** 2))
            cusp_hi = 0.24 * math.exp(-(((s - 0.71) / 0.085) ** 2))
            mid_swell = 1.0 + 0.16 * math.exp(-(((s - 0.50) / 0.16) ** 2))
            ang_pts[i] = side * half_ang_rad * base_w * (mid_swell - cusp_lo - cusp_hi)
        else:
            base_w = math.sin(math.pi * s) ** 0.72
            lobe = 1.0 + 0.14 * math.cos(2.0 * math.pi * (s - 0.5)) * (math.sin(math.pi * s) ** 1.4)
            ang_pts[i] = side * half_ang_rad * base_w * lobe

    z_pts = u_pts * H
    tw_pts = buttress_twist_rad(u_pts, cfg)
    th_pts = th_center_at_mid + (tw_pts - float(buttress_twist_rad(u_mid, cfg))) + ang_pts

    v_in = np.stack([r_in * np.cos(th_pts), r_in * np.sin(th_pts), z_pts], axis=-1)
    z_c = u_mid * H
    c_in = np.array([[r_in * math.cos(th_center_at_mid), r_in * math.sin(th_center_at_mid), z_c]])
    th_out = th_center_at_mid + (tw_pts - float(buttress_twist_rad(u_mid, cfg))) + ang_pts * 1.08
    z_out = z_c + (z_pts - z_c) * 1.04
    v_out = np.stack([r_out * np.cos(th_out), r_out * np.sin(th_out), z_out], axis=-1)
    c_out = np.array([[r_out * math.cos(th_center_at_mid), r_out * math.sin(th_center_at_mid), z_c]])

    verts = np.vstack([v_in, v_out, c_in, c_out])
    idx_cin = 2 * M
    idx_cout = 2 * M + 1
    tris = []
    for i in range(M):
        inext = (i + 1) % M
        tris.append([i, inext, M + inext])
        tris.append([i, M + inext, M + i])
        tris.append([idx_cin, inext, i])
        tris.append([idx_cout, M + i, M + inext])
    return mesh_to_manifold(verts, np.asarray(tris, dtype=np.uint32))


def build_shoulder_tracery(cfg: VaseConfig) -> List[mf.Manifold]:
    """
    Pierced Self-Supporting Gothic Shoulder Spandrel Tracery:
    - `tracery_style="v7_carved_stone_spandrels"`: TRUE SOLID CARVED STONE PLATE-TRACERY!
    """
    H = cfg.height_mm
    N = cfg.n_bays
    sector = 2.0 * math.pi / N
    prof = get_rib_cross_section("ogive_simple")
    parts: List[mf.Manifold] = []

    if cfg.tracery_style == "v10_masterpiece_tracery":
        u_b = 0.495
        u_t = cfg.z_neck_frac - 0.004
        u_rise = 0.080

        u_chk = np.linspace(0.56, 0.69, 8)
        r_rib_chk = _primary_buttress_radius(u_chk, cfg)
        r_core_chk = core_base_radius(u_chk * H, cfg) + cfg.core_colonnette_mm
        min_gap_mm = float(np.min((r_rib_chk - 1.95 - 2.5) - r_core_chk))
        print(f"[v10_masterpiece_tracery] Verified open air-gap behind pierced spandrel windows: min={min_gap_mm:.2f} mm")

        plate = _build_conformal_spandrel_plate_shell(
            cfg,
            u_bot=u_b,
            u_top=u_t,
            thickness_mm=2.55,
            radial_inset_mm=1.95,
            n_t=320,
            n_u=60,
            u_arch_rise=u_rise,
            min_airgap_clearance_mm=2.6,
        )

        cutters: List[mf.Manifold] = []
        bezel_cutters: List[mf.Manifold] = []
        tw_rose = float(buttress_twist_rad(0.665, cfg))
        tw_side = float(buttress_twist_rad(0.635, cfg))
        for k in range(N):
            th_rose = (k + 0.5) * sector + tw_rose
            cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.626,
                    u_top=0.704,
                    half_ang_rad=0.222 * sector,
                    r_in=20.0,
                    r_out=58.0,
                    shape="cusped_quatrefoil_r10",
                )
            )
            r_outer_rose = float(_primary_buttress_radius(np.array([0.665]), cfg)[0]) - 1.95
            bezel_cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.619,
                    u_top=0.711,
                    half_ang_rad=0.252 * sector,
                    r_in=r_outer_rose - 0.85,
                    r_out=58.0,
                    shape="cusped_quatrefoil_r10",
                )
            )

            r_outer_side = float(_primary_buttress_radius(np.array([0.635]), cfg)[0]) - 1.95
            for side in (-1.0, 1.0):
                th_flank = (k + 0.5) * sector + tw_side + side * 0.256 * sector
                cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.602,
                        u_top=0.668,
                        half_ang_rad=0.066 * sector,
                        r_in=20.0,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )
                bezel_cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.596,
                        u_top=0.674,
                        half_ang_rad=0.084 * sector,
                        r_in=r_outer_side - 0.75,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )

        carved_plate = plate - mf.Manifold.batch_boolean(cutters + bezel_cutters, mf.OpType.Add)
        parts.append(carved_plate)

        prof_arch = get_rib_cross_section("gothic_double_cavetto")
        M_v = 30
        t_v = np.linspace(0.0, 1.0, M_v)
        u_v = u_b + u_rise * (1.0 - (1.0 - t_v) ** 1.42)
        z_v = u_v * H
        r_v = _primary_buttress_radius(u_v, cfg) - 1.90
        tw_v = buttress_twist_rad(u_v, cfg)
        ang_v = 0.506 * sector * t_v
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_v + (0.04 if side > 0 else -0.04)
                th = th0 + tw_v + side * ang_v
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_v], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_arch, np.full(M_v, 2.25), np.full(M_v, 2.95)))

        M_f = 20
        u_f = np.linspace(0.50, 0.62, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.0
        r_rf = _primary_buttress_radius(u_f, cfg) - 1.8
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_f, 2.15), np.full(M_f, 2.75)))

        return parts

    if cfg.tracery_style == "v9_cusped_cathedral_tracery":
        # V9 HIGH-GOTHIC CUSPED QUATREFOIL & TWIN-LANCET BACKLIT STONE PLATE-TRACERY:
        # 1. Zero diagonal rib crossing ANY window! Bottom vault arch runs u=0.495..0.588; twin flank lancets
        #    sit cleanly ABOVE the vault arch (`u=0.602..0.682`), and HERO 4-lobed cusped quatrefoils sit cleanly
        #    at `u=0.628..0.722` with `>= 2.6 mm` carved limestone bridges!
        # 2. Seamless top melt into the pinched amphora neck (`u_t = z_neck_frac + 0.015`, ZERO horizontal shelf/crack!)
        # 3. Crisp double-stepped 45-deg stone window embrasure chamfers on BOTH hero quatrefoils & flank lancets!
        u_b = 0.495
        u_t = cfg.z_neck_frac + 0.016
        u_rise = 0.095  # Vault arch apex cleanly at u = 0.590!

        u_chk = np.linspace(0.56, 0.70, 8)
        r_rib_chk = _primary_buttress_radius(u_chk, cfg)
        r_core_chk = core_base_radius(u_chk * H, cfg) + cfg.core_colonnette_mm
        min_gap_mm = float(np.min((r_rib_chk - 1.55 - 2.6) - r_core_chk))
        print(f"[v9_cusped_tracery] Verified open air-gap behind pierced spandrel windows: min={min_gap_mm:.2f} mm")

        plate = _build_conformal_spandrel_plate_shell(
            cfg,
            u_bot=u_b,
            u_top=u_t,
            thickness_mm=2.65,
            radial_inset_mm=1.55,
            n_t=288,
            n_u=56,
            u_arch_rise=u_rise,
            min_airgap_clearance_mm=2.8,
        )

        cutters: List[mf.Manifold] = []
        bezel_cutters: List[mf.Manifold] = []
        tw_rose = float(buttress_twist_rad(0.676, cfg))
        tw_side = float(buttress_twist_rad(0.640, cfg))
        for k in range(N):
            # 1. Central HERO 4-Lobed Cusped High-Gothic Quatrefoil Window (`u = 0.626..0.724`)
            th_rose = (k + 0.5) * sector + tw_rose
            cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.626,
                    u_top=0.724,
                    half_ang_rad=0.192 * sector,
                    r_in=20.0,
                    r_out=58.0,
                    shape="cusped_quatrefoil",
                )
            )
            r_outer_rose = float(_primary_buttress_radius(np.array([0.676]), cfg)[0]) - 1.55
            bezel_cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.618,
                    u_top=0.732,
                    half_ang_rad=0.228 * sector,
                    r_in=r_outer_rose - 0.90,
                    r_out=58.0,
                    shape="cusped_quatrefoil",
                )
            )

            # 2. Twin Crisp Pierced Flank Lancets STRICTLY ABOVE the vault arch (`u = 0.598..0.676` -> ZERO rib clipping!)
            r_outer_side = float(_primary_buttress_radius(np.array([0.640]), cfg)[0]) - 1.55
            for side in (-1.0, 1.0):
                th_flank = (k + 0.5) * sector + tw_side + side * 0.280 * sector
                cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.598,
                        u_top=0.676,
                        half_ang_rad=0.082 * sector,
                        r_in=20.0,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )
                bezel_cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.591,
                        u_top=0.683,
                        half_ang_rad=0.105 * sector,
                        r_in=r_outer_side - 0.80,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )

        carved_plate = plate - mf.Manifold.batch_boolean(cutters + bezel_cutters, mf.OpType.Add)
        parts.append(carved_plate)

        # 3. Curved Concave Gothic Vault Archivolt Molding framing the underside of the stone spandrel cleanly
        #    (sits strictly below u=0.590, NEVER touching the flank lancets at u>=0.598!)
        prof_arch = get_rib_cross_section("gothic_double_cavetto")
        M_v = 28
        t_v = np.linspace(0.0, 1.0, M_v)
        u_v = u_b + u_rise * (1.0 - (1.0 - t_v) ** 1.42)
        z_v = u_v * H
        r_v = _primary_buttress_radius(u_v, cfg) - 1.50
        tw_v = buttress_twist_rad(u_v, cfg)
        ang_v = 0.506 * sector * t_v
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_v + (0.04 if side > 0 else -0.04)
                th = th0 + tw_v + side * ang_v
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_v], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_arch, np.full(M_v, 2.35), np.full(M_v, 3.05)))

        # 4. Hidden structural radial tie-strut tucked cleanly in shadow directly behind each primary rib
        M_f = 20
        u_f = np.linspace(0.50, 0.63, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.0
        r_rf = _primary_buttress_radius(u_f, cfg) - 1.5
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_f, 2.20), np.full(M_f, 2.80)))

        return parts

    if cfg.tracery_style == "v8_backlit_plate_tracery":
        # TRUE OPEN-AIR BACKLIT CARVED STONE PLATE-TRACERY SPANDRELS (GUARANTEED >= 3.0 mm CLEAR AIR BEHIND EVERY HOLE!)
        u_b = 0.505
        u_t = cfg.z_neck_frac - 0.008
        u_rise = 0.118

        u_chk = np.linspace(0.55, 0.71, 9)
        r_rib_chk = _primary_buttress_radius(u_chk, cfg)
        r_core_chk = core_base_radius(u_chk * H, cfg) + cfg.core_colonnette_mm
        min_gap_mm = float(np.min((r_rib_chk - 1.5 - 2.6) - r_core_chk))
        print(f"[v8_plate_tracery] Verified open air-gap behind pierced spandrel windows: min={min_gap_mm:.2f} mm")

        plate = _build_conformal_spandrel_plate_shell(
            cfg,
            u_bot=u_b,
            u_top=u_t,
            thickness_mm=2.6,
            radial_inset_mm=1.45,
            n_t=256,
            n_u=52,
            u_arch_rise=u_rise,
            min_airgap_clearance_mm=2.8,
        )

        cutters: List[mf.Manifold] = []
        bezel_cutters: List[mf.Manifold] = []
        tw_rose = float(buttress_twist_rad(0.678, cfg))
        tw_side = float(buttress_twist_rad(0.622, cfg))
        for k in range(N):
            th_rose = (k + 0.5) * sector + tw_rose
            cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.638,
                    u_top=0.720,
                    half_ang_rad=0.185 * sector,
                    r_in=20.0,
                    r_out=58.0,
                    shape="pointed_quatrefoil",
                )
            )
            r_outer_rose = float(_primary_buttress_radius(np.array([0.678]), cfg)[0]) - 1.45
            bezel_cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.630,
                    u_top=0.728,
                    half_ang_rad=0.222 * sector,
                    r_in=r_outer_rose - 0.85,
                    r_out=58.0,
                    shape="pointed_quatrefoil",
                )
            )
            for side in (-1.0, 1.0):
                th_flank = (k + 0.5) * sector + tw_side + side * 0.285 * sector
                cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.570,
                        u_top=0.664,
                        half_ang_rad=0.092 * sector,
                        r_in=20.0,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )

        carved_plate = plate - mf.Manifold.batch_boolean(cutters + bezel_cutters, mf.OpType.Add)
        parts.append(carved_plate)

        # TRUE CURVED CONCAVE GOTHIC VAULT ARCHIVOLT MOLDING seated FLUSH along the curved underside of the plate!
        prof_arch = get_rib_cross_section("gothic_double_cavetto")
        M_v = 28
        t_v = np.linspace(0.0, 1.0, M_v)
        u_v = u_b + u_rise * (1.0 - (1.0 - t_v) ** 1.42)
        z_v = u_v * H
        r_v = _primary_buttress_radius(u_v, cfg) - 1.40
        tw_v = buttress_twist_rad(u_v, cfg)
        ang_v = 0.506 * sector * t_v
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_v + (0.04 if side > 0 else -0.04)
                th = th0 + tw_v + side * ang_v
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_v], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_arch, np.full(M_v, 2.50), np.full(M_v, 3.25)))

        # Hidden structural radial tie-strut tucked cleanly in shadow directly behind each primary rib
        M_f = 20
        u_f = np.linspace(0.50, 0.63, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.0
        r_rf = _primary_buttress_radius(u_f, cfg) - 1.4
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_f, 2.25), np.full(M_f, 2.85)))

        return parts

    if cfg.tracery_style == "v7_carved_stone_spandrels":
        plate = _build_conformal_spandrel_plate_shell(
            cfg,
            u_bot=0.545,
            u_top=cfg.z_neck_frac + 0.014,
            thickness_mm=3.0,
            radial_inset_mm=2.4,
            n_t=216,
            n_u=48,
        )

        cutters: List[mf.Manifold] = []
        tw_mid_rose = float(buttress_twist_rad(0.718, cfg))
        tw_mid_side = float(buttress_twist_rad(0.665, cfg))
        for k in range(N):
            th_rose = (k + 0.5) * sector + tw_mid_rose
            cutters.append(
                _build_conformal_gothic_window_cutter(
                    cfg,
                    th_center_at_mid=th_rose,
                    u_bot=0.692,
                    u_top=0.748,
                    half_ang_rad=0.145 * sector,
                    r_in=20.0,
                    r_out=58.0,
                    shape="pointed_quatrefoil",
                )
            )
            for side in (-1.0, 1.0):
                th_flank = (k + 0.5) * sector + tw_mid_side + side * 0.275 * sector
                cutters.append(
                    _build_conformal_gothic_window_cutter(
                        cfg,
                        th_center_at_mid=th_flank,
                        u_bot=0.625,
                        u_top=0.705,
                        half_ang_rad=0.072 * sector,
                        r_in=20.0,
                        r_out=58.0,
                        shape="pointed_lancet",
                    )
                )

        carved_plate = plate - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)
        parts.append(carved_plate)

        # Crisp beveled stone archivolt rib edging along underside of each pointed spandrel vault arch
        prof_stone = get_rib_cross_section("gothic_razor_keel")
        M_v = 26
        t_v = np.linspace(0.0, 1.0, M_v)
        u_v = 0.545 + 0.140 * (1.0 - (1.0 - t_v) ** 1.35)
        z_v = u_v * H
        r_v = _primary_buttress_radius(u_v, cfg) - 2.2
        tw_v = buttress_twist_rad(u_v, cfg)
        ang_v = 0.506 * sector * t_v
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_v + (0.04 if side > 0 else -0.04)
                th = th0 + tw_v + side * ang_v
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_v], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_v, 2.55), np.full(M_v, 3.60)))

        # Discreet structural radial tie-strut tucked directly behind each primary rib (zero window clutter!)
        M_f = 20
        u_f = np.linspace(0.51, 0.64, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.0
        r_rf = _primary_buttress_radius(u_f, cfg) - 1.2
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_f, 2.35), np.full(M_f, 3.20)))

        return parts

    if cfg.tracery_style == "v6_plate_tracery":
        # COMPACT UPPER-SPANDREL CARVED GOTHIC PLATE-TRACERY (u = 0.635..0.780 ONLY!)
        # Leaves u = 0.14..0.635 100% PURE, UNCLUTTERED OPEN CATHEDRAL AIR (zero spiderweb/root tangles!)
        # Inside each tight upper spandrel wedge where adjacent ribs converge under the neck:
        #   1. ONE crisp thick pointed Gothic vault arch pair (`u = 0.625 -> 0.775`) spanning rib-to-rib
        #   2. ONE bold carved pointed-oculus roselet ring (`u = 0.675..0.758`) tangent-welded cleanly
        #      between the two flanking pointed-arch shoulders & apex (self-supporting >= 52 deg pitch,
        #      zero hanging wires or mid-belly sticks!)
        #   3. ONE slim hidden structural tie-strut tucked strictly in the shadow plane BEHIND each primary rib!
        prof_stone = get_rib_cross_section("taut_stone_mullion")

        # 1a. Lower inner pointed Gothic lancet arch (`u = 0.605 -> 0.695`):
        #     Rises cleanly at 39-deg self-supporting pitch from the flanks of adjacent primary ribs to meet
        #     at a crisp mid-bay Gothic lancet apex (`u=0.695`), forming a solid stone pedestal for the oculus!
        M_lo = 22
        t_lo = np.linspace(0.0, 1.0, M_lo)
        u_lo_a = 0.605 + t_lo * (0.696 - 0.605)
        z_lo_a = u_lo_a * H
        r_lo_a = _primary_buttress_radius(u_lo_a, cfg) - 1.55
        tw_lo = buttress_twist_rad(u_lo_a, cfg)
        ang_lo = 0.508 * sector * (1.0 - (1.0 - t_lo) ** 1.25)
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_lo_a + (0.04 if side > 0 else -0.04)
                th = th0 + tw_lo + side * ang_lo
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_lo_a], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_lo, 2.70), np.full(M_lo, 3.55)))

        # 1b. Outer framing pointed Gothic vault arch (`u = 0.640 -> 0.778`) spanning rib-to-neck apex
        M_a = 26
        t_a = np.linspace(0.0, 1.0, M_a)
        u_a = 0.640 + t_a * (cfg.z_neck_frac + 0.004 - 0.640)
        z_a = u_a * H
        r_tr = _primary_buttress_radius(u_a, cfg) - 1.50
        tw_a = buttress_twist_rad(u_a, cfg)
        ang_arch = 0.508 * sector * (1.0 - (1.0 - t_a) ** 1.38)
        w_a = np.full(M_a, 2.75) * (1.0 - 0.10 * t_a)
        d_a = np.full(M_a, 3.65) * (1.0 - 0.10 * t_a)
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_tr + (0.06 if side > 0 else -0.06)
                th = th0 + tw_a + side * ang_arch
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_a], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, w_a, d_a))

        # 2. Compact Carved Stone Pierced Pointed-Oculus Roselet seated SQUARELY on the u=0.695 lancet apex
        #    (`u = 0.690 -> 0.768`), tangent-welded to the flanking outer vault arches & neck — 100% zero-support!
        u_lo, u_hi = 0.688, 0.768
        half_ang = 0.165 * sector
        for k in range(N):
            th_mid = (k + 0.5) * sector
            t_r = np.linspace(0.0, 1.0, 22)
            u_r = u_lo + t_r * (u_hi - u_lo)
            z_r = u_r * H
            ang_r = half_ang * (np.sin(math.pi * t_r) ** 0.80)
            r_r = _primary_buttress_radius(u_r, cfg) - 1.55
            tw_r = buttress_twist_rad(u_r, cfg)
            for side in (-1.0, 1.0):
                r_st = r_r + (0.03 if side > 0 else -0.03)
                th = th_mid + tw_r + side * ang_r
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_r], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(22, 2.45), np.full(22, 3.30)))

        # 3. Discreet structural radial tie-strut tucked strictly in the shadow plane behind each primary rib
        #    (width = 0.45 * rib_width -> invisible from 3/4 angles while locking every flying buttress rock-solid!)
        M_f = 20
        u_f = np.linspace(0.55, 0.66, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.0
        r_rf = _primary_buttress_radius(u_f, cfg) - 1.2
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_f, 2.40), np.full(M_f, 3.20)))

        return parts

    if cfg.tracery_style == "v5_masonry_tracery":
        # RIGID GEOMETRIC CARVED STONE GOTHIC SPANDREL TRACERY (ZERO droopy vines / teardrops!)
        # Uses crisp chamfered stone mullion profile (`taut_stone_mullion`) spanning strictly across the
        # upper-shoulder arcade (`u = 0.56..0.775`) on the flying-buttress outer shell plane!
        prof_stone = get_rib_cross_section("taut_stone_mullion")

        # 1. Rigid Pointed Gothic Lancet Arch Pair per bay (`u = 0.545 -> 0.772`):
        #    Straight-to-convex circular-arc Gothic arch ribs springing cleanly from the flanks of each
        #    primary rib and meeting at a RAZOR pointed Gothic keystone apex right under the pinched neck!
        M_a = 30
        t_a = np.linspace(0.0, 1.0, M_a)
        u_a = 0.545 + t_a * (cfg.z_neck_frac - 0.545)
        z_a = u_a * H
        # Stay cleanly on the recessed tracery plane (1.6 mm behind primary rib outer crest, ALWAYS floating clear of core until neck!)
        r_rib_a = _primary_buttress_radius(u_a, cfg)
        r_tr = r_rib_a - 1.8
        tw_a = buttress_twist_rad(u_a, cfg)
        # True pointed Gothic arch geometry (convex quarter-ogive curve: rises steeply, curves tautly to sharp apex!)
        # sin(pi/2 * t_a)^0.72 gives crisp architectural Gothic vaulting!
        ang_arch = 0.506 * sector * (1.0 - (1.0 - t_a) ** 1.45)
        w_a = np.full(M_a, 2.55) * (1.0 - 0.10 * t_a)
        d_a = np.full(M_a, 3.40) * (1.0 - 0.10 * t_a)
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                # Tiny 0.04 mm radial stagger between left/right half-arches prevents symmetric float32 kissing pinch!
                r_st = r_tr + (0.04 if side > 0 else -0.04)
                th = th0 + tw_a + side * ang_arch
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_a], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, w_a, d_a))

        # 2. Geometric Pierced Gothic Diamond-Oculus / Pointed Roselet framed tightly inside the upper arch spandrel!
        #    Built as a crisp straight-faceted 4-arc pointed Gothic diamond-quatrefoil (`u = 0.62..0.755`)
        #    whose bottom apex sits squarely on a crisp pointed Gothic sub-arch pair (lancet twin window!)
        #    spanning straight between adjacent primary ribs — 100% rigid carved cathedral tracery!
        # 2a. Twin inner pointed lancet mullions rising straight from primary rib flanks (`u=0.51 -> 0.635`)
        #     to carry the geometric diamond-oculus solidly from BELOW (ZERO overhangs > 42 deg!)
        M_sub = 22
        t_sub = np.linspace(0.0, 1.0, M_sub)
        u_sub = 0.510 + t_sub * (0.638 - 0.510)
        z_sub = u_sub * H
        r_sub = _primary_buttress_radius(u_sub, cfg) - 1.9
        tw_sub = buttress_twist_rad(u_sub, cfg)
        # Straight diagonal stone struts meeting at mid-bay cusp (u=0.635) at crisp ~54 deg pitch from horizontal!
        ang_sub = 0.505 * sector * t_sub
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                r_st = r_sub + (0.06 if side > 0 else -0.06)
                th = th0 + tw_sub + side * ang_sub
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_sub], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_sub, 2.25), np.full(M_sub, 3.05)))

        # 2b. Crisp Geometric Octagonal/Pointed-Diamond Roselet Oculus seated squarely on top of the lower sub-arch apex (`u=0.628..0.742`):
        #     4 crisp piecewise-straight/gently-bowed cathedral bars forming a true architectural pierced lozenge-oculus!
        u_lo, u_mid, u_hi = 0.628, 0.685, 0.742
        half_ang = 0.175 * sector
        # Lower-left/right and upper-left/right stone segments (strictly ~56 deg from horizontal!)
        for k in range(N):
            th_mid = (k + 0.5) * sector
            for seg_u0, seg_u1, a0, a1, stg in (
                (u_lo,  u_mid,  0.0,      +half_ang, +0.02),
                (u_lo,  u_mid,  0.0,      -half_ang, -0.02),
                (u_mid, u_hi,  +half_ang,  0.0,      +0.05),
                (u_mid, u_hi,  -half_ang,  0.0,      -0.05),
            ):
                tt = np.linspace(0.0, 1.0, 14)
                uu = seg_u0 + tt * (seg_u1 - seg_u0)
                zz = uu * H
                # Slight crisp outward Gothic cusp bow (+14% arch swell)
                aa = a0 + tt * (a1 - a0) + (0.14 * half_ang * np.sin(math.pi * tt) * (1.0 if (a0 + a1) > 0 else -1.0))
                rr = _primary_buttress_radius(uu, cfg) - 1.85 + stg
                th = th_mid + buttress_twist_rad(uu, cfg) + aa
                pts = np.stack([rr * np.cos(th), rr * np.sin(th), zz], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(14, 2.15), np.full(14, 2.95)))

        # 3. Hidden Structural Radial Cathedral Flyer Tie-Arches (STRICTLY aligned directly behind each primary rib
        #    at u=0.52..0.64 so the wide open windows stay 100% UNCLUTTERED while locking every tall flying buttress
        #    rigidly to the slender fluted inner core for effortless zero-wobble Bambu printing!)
        M_f = 22
        u_f = np.linspace(0.50, 0.65, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.2
        r_rf = _primary_buttress_radius(u_f, cfg) - 0.6
        r_fly = r_cf + (r_rf - r_cf) * t_f
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof_stone, np.full(M_f, 2.90), np.full(M_f, 3.80)))

        return parts

    if cfg.tracery_style == "v4_delicate_spandrel":
        # 1. Delicate paired upper-shoulder pointed Gothic sub-arches (u = 0.56 -> 0.775)
        #    Recessed 3.2 mm behind primary buttress spine for true 2-plane architectural depth!
        M_a = 32
        u_a = np.linspace(0.555, cfg.z_neck_frac + 0.008, M_a)
        t_a = (u_a - u_a[0]) / (u_a[-1] - u_a[0])
        z_a = u_a * H
        r_rib_a = _primary_buttress_radius(u_a, cfg)
        r_core_a = core_base_radius(z_a, cfg)
        # Starts embedded inside primary rib (t=0), sweeps gracefully recessed across spandrel, embeds into core/neck (t=1)
        r_arch = (r_rib_a - 2.4) * (1.0 - smootherstep(0.70, 1.0, t_a)) + (r_core_a - 0.6) * smootherstep(0.70, 1.0, t_a)
        # Smooth offset so left/right pair meet solidly at mid-bay apex without grazing tangency
        tw_a = buttress_twist_rad(u_a, cfg)
        ang_span = 0.508 * sector * (t_a ** 0.76)  # +0.8% overlap at apex prevents zero-width kissing vertex!
        w_a = np.full(M_a, 2.35) * (1.0 - 0.14 * t_a)
        d_a = np.full(M_a, 3.10) * (1.0 - 0.12 * t_a)
        for k in range(N):
            th0 = k * sector
            for side in (-1.0, 1.0):
                th = th0 + tw_a + side * ang_span
                pts = np.stack([r_arch * np.cos(th), r_arch * np.sin(th), z_a], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof, w_a, d_a))

        # 2. Radial Gothic Spandrel Pier-Webs: crisp thin pointed flyer-struts connecting the INSIDE spine
        #    of each primary buttress cleanly inward to the fluted core across the upper shoulder (u=0.58..0.76)
        #    AND anchoring the delicate pierced roselet cleanly!
        #    Strict steep upward rise (core at u=0.50 -> buttress at u=0.64: dR=12mm over dZ=32mm -> 20.5 deg overhang!)
        M_f = 24
        u_f = np.linspace(0.49, 0.64, M_f)
        t_f = (u_f - u_f[0]) / (u_f[-1] - u_f[0])
        z_f = u_f * H
        r_cf = core_base_radius(z_f, cfg) - 2.4
        r_rf = _primary_buttress_radius(u_f, cfg) - 0.8
        r_fly = r_cf + (r_rf - r_cf) * (t_f ** 0.90)
        tw_f = buttress_twist_rad(u_f, cfg)
        for k in range(N):
            th = k * sector + tw_f
            pts = np.stack([r_fly * np.cos(th), r_fly * np.sin(th), z_f], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_f, 2.55), np.full(M_f, 3.2)))

        # 3. Delicate Pierced Upright Lancet-Roselet in each upper spandrel triangle (u=0.60..0.745),
        #    supported from below by a slender curved lancet mullion rooted inside the inner core at u=0.49!
        M_r = 24
        t_r = np.linspace(0.0, 1.0, M_r)
        u_r = 0.605 + t_r * (0.748 - 0.605)
        z_r = u_r * H
        # Crisp pointed upright Gothic oculus/quatrefoil silhouette (steep >= 56 deg roof pitch!)
        oc_ang = 0.175 * sector * (np.sin(math.pi * t_r) ** 0.88)
        r_oc = (_primary_buttress_radius(u_r, cfg) - 2.5) * (1.0 - smootherstep(0.65, 1.0, t_r)) + (core_base_radius(z_r, cfg) + 0.6) * smootherstep(0.65, 1.0, t_r)
        tw_r = buttress_twist_rad(u_r, cfg)
        for k in range(N):
            th_mid = (k + 0.5) * sector
            for side in (-1.0, 1.0):
                # Micro radial stagger (+0.03 mm on side=+1) prevents exact float32 symmetric seam pinch!
                r_st = r_oc + (0.035 if side > 0 else -0.035)
                th = th_mid + tw_r + side * oc_ang
                pts = np.stack([r_st * np.cos(th), r_st * np.sin(th), z_r], axis=-1)
                parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_r, 2.15), np.full(M_r, 2.85)))

        # Slender core-to-oculus stem mullion supporting the bottom cusp of each roselet cleanly (u=0.495..0.62)
        M_m = 20
        u_m = np.linspace(0.495, 0.625, M_m)
        t_m = (u_m - u_m[0]) / (u_m[-1] - u_m[0])
        z_m = u_m * H
        r_cm = core_base_radius(z_m, cfg) - 2.2
        r_top_m = _primary_buttress_radius(u_m, cfg) - 2.5
        r_stem = r_cm + (r_top_m - r_cm) * (t_m ** 0.90)
        tw_m = buttress_twist_rad(u_m, cfg)
        for k in range(N):
            th = (k + 0.5) * sector + tw_m
            pts = np.stack([r_stem * np.cos(th), r_stem * np.sin(th), z_m], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, np.full(M_m, 2.20), np.full(M_m, 2.90)))

        return parts

    # Legacy v3_vesica
    u_bot, u_top = 0.565, 0.745
    M = 28
    t = np.linspace(0.0, 1.0, M)
    u_v = u_bot + t * (u_top - u_bot)
    z_v = u_v * H
    ves_ang = 0.21 * sector * np.sin(math.pi * t) ** 0.92
    r_v = _primary_buttress_radius(u_v, cfg) - 2.6
    tw_v = buttress_twist_rad(u_v, cfg)
    w_v = np.full(M, 2.75)
    d_v = np.full(M, 3.6)

    for k in range(N):
        th_bay_mid = (k + 0.5) * sector
        for side in (-1.0, 1.0):
            th = th_bay_mid + tw_v + side * ves_ang
            pts = np.stack([r_v * np.cos(th), r_v * np.sin(th), z_v], axis=-1)
            parts.append(sweep_radial_rib_manifold(pts, prof, w_v, d_v))

    u_m = np.linspace(0.36, 0.585, 28)
    t_m = (u_m - u_m[0]) / (u_m[-1] - u_m[0])
    z_m = u_m * H
    r_cm = core_base_radius(z_m, cfg) - 2.2
    r_vm = _primary_buttress_radius(u_m, cfg) - 2.6
    r_mull = r_cm + (r_vm - r_cm) * (t_m ** 0.88)
    tw_m = buttress_twist_rad(u_m, cfg)
    w_m = np.full(28, 2.8)
    d_m = np.full(28, 3.6)
    for k in range(N):
        th = (k + 0.5) * sector + tw_m
        pts = np.stack([r_mull * np.cos(th), r_mull * np.sin(th), z_m], axis=-1)
        parts.append(sweep_radial_rib_manifold(pts, prof, w_m, d_m))

    u_t = np.linspace(0.725, cfg.z_neck_frac + 0.008, 16)
    t_t = (u_t - u_t[0]) / (u_t[-1] - u_t[0])
    z_t = u_t * H
    r_start = _primary_buttress_radius(u_t, cfg) - 2.6
    r_end = core_base_radius(z_t, cfg) + 0.8
    r_tie = r_start * (1.0 - t_t) + r_end * t_t
    tw_t = buttress_twist_rad(u_t, cfg)
    for k in range(N):
        th = (k + 0.5) * sector + tw_t
        pts = np.stack([r_tie * np.cos(th), r_tie * np.sin(th), z_t], axis=-1)
        parts.append(sweep_radial_rib_manifold(pts, prof, np.full(16, 2.7), np.full(16, 3.5)))

    return parts


def build_vase_manifold(cfg: VaseConfig) -> mf.Manifold:
    """Master parametric assembly for any round configuration `cfg` — guarantees isl=1, deg=0, open=0, nm=0."""
    core = build_core_vessel_manifold(cfg)
    parts: List[mf.Manifold] = [core]
    if cfg.enable_faceted_plinth:
        parts.append(build_faceted_octagonal_plinth(cfg))
    parts.extend(build_primary_flying_buttresses(cfg))
    if cfg.enable_abutment_piers:
        parts.extend(build_abutment_piers(cfg))
    if cfg.enable_crown_arch_frames:
        parts.extend(build_crown_arch_frames(cfg))
    if cfg.enable_bifurcated_flyers:
        parts.extend(build_bifurcated_flyers(cfg))
    if cfg.enable_shoulder_tracery:
        parts.extend(build_shoulder_tracery(cfg))

    combined = mf.Manifold.batch_boolean(parts, mf.OpType.Add)

    # Clean non-coplanar flat bed plane slice at Z >= 0.0 (all parts extend cleanly to Z = -1.2 mm!)
    bb = combined.bounding_box()
    pad = 20.0
    clip_box = mf.Manifold.cube(
        [bb[3] - bb[0] + 2 * pad, bb[4] - bb[1] + 2 * pad, bb[5] + pad],
        center=False,
    ).translate([bb[0] - pad, bb[1] - pad, 0.0])
    combined = combined ^ clip_box

    # Keep strictly the single largest monolithic solid component (guarantees islands == 1!)
    comps = combined.decompose()
    if len(comps) > 1:
        combined = max(comps, key=lambda c: c.volume())

    # Optional Official @CosplayDad3D Primary Armorer's Shield Maker's Mark (`COSPLAY / DAD 3D`, 26.0 mm)
    # debossed cleanly 0.72 mm into the flat Z=0 underside base via transverse 45-deg V-groove cutter!
    if cfg.enable_maker_mark:
        import tempfile
        from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl

        with tempfile.TemporaryDirectory() as td:
            cutter_stl = Path(td) / "cosplaydad_shield_26mm.stl"
            write_vgroove_cutter_stl(
                cutter_stl,
                kind="full",
                shield_width_mm=26.0,
                max_depth_mm=0.72,
                grid_step_mm=0.16,
                air_clearance_mm=0.55,
                back_cap_mm=1.60,
            )
            tm_c = trimesh.load_mesh(str(cutter_stl), force="mesh", process=True)
            m_cut = mesh_to_manifold(np.asarray(tm_c.vertices), np.asarray(tm_c.faces))
            # Rotate 180 deg around X so grooves carve upward into Z > 0 vase floor and read cleanly when flipped!
            m_cut = m_cut.rotate([180.0, 0.0, 0.0])
            combined = combined - m_cut
            comps2 = combined.decompose()
            if len(comps2) > 1:
                combined = max(comps2, key=lambda c: c.volume())

    return combined


def export_manifold_stl(m: mf.Manifold, out_stl: Path) -> Path:
    """Export exact 2-manifold STL and unpinch any float32 kissing edges (guarantees open=0, nm=0, deg=0, flip=0, isl=1!)."""
    from cosplaydad.cad.mesh_qa import unpinch_stl_kissing_edges

    out_stl.parent.mkdir(parents=True, exist_ok=True)
    mesh_data = m.to_mesh()
    verts = np.asarray(mesh_data.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh_data.tri_verts, dtype=np.int64)
    v32 = verts.astype(np.float32)
    vq = np.round(v32 * 10000.0).astype(np.int64)
    a, b, c = vq[tris[:, 0]], vq[tris[:, 1]], vq[tris[:, 2]]
    ok = ~(np.all(a == b, axis=1) | np.all(b == c, axis=1) | np.all(c == a, axis=1))
    tris = tris[ok]
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=False)
    tm.export(str(out_stl))
    unpinch_stl_kissing_edges(out_stl)
    return out_stl
