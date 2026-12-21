#!/usr/bin/env python3
"""
Programmatic Cosplay Dagger CAD Geometry Kernel (`dagger_geometry.py`)
======================================================================
Zero-Tripo, pure-analytical `manifold3d` + `numpy` + `scipy` + EmberCore SDK weapon
geometry primitives for forging museum-grade cosplay daggers (`open=0, nm=0, isl=1`).

Coordinate Convention:
  - `+Z` : Pommel bottom (`Z = 0`) -> Grip -> Crossguard -> Ricasso -> Blade Tip (`Z = L_total`)
  - `±X` : Blade width & Crossguard quillon span (front silhouette plane is XZ)
  - `±Y` : Blade thickness / front-back relief depth (symmetric around Y = 0 by default)
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import organic_morphogenesis as om


# ==============================================================================
# 1. CORE MESH & BOOLEAN HELPERS
# ==============================================================================
def batch_union(parts: Sequence[mf.Manifold]) -> mf.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return mf.Manifold()
    if len(valid) == 1:
        return valid[0]
    return mf.Manifold.batch_boolean(valid, mf.OpType.Add)


def batch_diff(base: mf.Manifold, cutters: Sequence[mf.Manifold]) -> mf.Manifold:
    valid = [c for c in cutters if c is not None and not c.is_empty()]
    if not valid:
        return base
    return base - batch_union(valid)


def mirror_x(m: mf.Manifold) -> mf.Manifold:
    """Orientation-preserving mirror across the X=0 plane."""
    return m.mirror([1.0, 0.0, 0.0])


def mirror_y(m: mf.Manifold) -> mf.Manifold:
    """Orientation-preserving mirror across the Y=0 plane."""
    return m.mirror([0.0, 1.0, 0.0])


def mirror_xy_quad(m: mf.Manifold) -> mf.Manifold:
    """Mirror across both X=0 and Y=0 (4-way bilateral weapon symmetry)."""
    mx = batch_union([m, mirror_x(m)])
    return batch_union([mx, mirror_y(mx)])


def sample_bezier_3d(p0, p1, p2, p3, n: int = 40) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0, dtype=np.float64)
        + 3.0 * (omt ** 2) * t * np.asarray(p1, dtype=np.float64)
        + 3.0 * omt * (t ** 2) * np.asarray(p2, dtype=np.float64)
        + (t ** 3) * np.asarray(p3, dtype=np.float64)
    )


def loft_rings_manifold(
    rings_xyz: Sequence[np.ndarray],
    cap_ends: bool = True,
    closed_loop: bool = False,
    name: str = "loft",
) -> mf.Manifold:
    """Watertight loft across ordered 3D cross-section rings `[N_rings, K, 3]`."""
    return cp.build_lofted_solid(list(rings_xyz), cap_ends=cap_ends, closed_loop=closed_loop, name=name)


def revolve_profile_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 96,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    z_offset: float = 0.0,
) -> mf.Manifold:
    """
    Revolve a 2D `(r >= 0, z)` profile around the Z axis, optionally scaled elliptically
    `(scale_x, scale_y)` to fit oval dagger grips and ferrules cleanly!
    """
    poly = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    cs = mf.CrossSection([poly])
    rev = mf.Manifold.revolve(cs, circular_segments=segs)
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        rev = rev.scale([scale_x, scale_y, 1.0])
    if abs(z_offset) > 1e-6:
        rev = rev.translate([0.0, 0.0, z_offset])
    return rev


# ==============================================================================
# 2. SCULPTED 3D BLADE LOFTING ENGINE (6 CROSS-SECTIONS + ARBITRARY SILHOUETTES)
# ==============================================================================
def _blade_section_2d(
    section_kind: str,
    x_left: float,
    x_right: float,
    x_ridge: float,
    half_thick: float,
    edge_half_t: float = 0.85,
    fuller_w_frac: float = 0.0,
    fuller_d_frac: float = 0.0,
    hollow_k: float = 0.34,
) -> np.ndarray:
    """
    Generate a clean 28-vertex CCW 2D cross-section `(x, y)` for a cosplay dagger blade
    with convention-safe `2 * edge_half_t` (~1.7 mm) edge lands and crisp bevel arrises.
    Constant vertex count (K=28) across ALL sections allows smooth transitions!
    """
    ht = max(half_thick, edge_half_t + 0.35)
    et = min(edge_half_t, ht * 0.65)
    xl = float(x_left)
    xr = float(x_right)
    xc = float(np.clip(x_ridge, xl + 0.15 * (xr - xl), xr - 0.15 * (xr - xl)))
    span_l = max(xc - xl, 0.4)
    span_r = max(xr - xc, 0.4)

    # Sample 13 upper points from x_right -> x_left (positive Y), then mirror for negative Y
    # Parameter s_r in [0..1] from edge (xr) to ridge (xc), s_l in [0..1] from ridge (xc) to edge (xl)
    # 7 stations on right bevel (including xr and xc), 6 more on left bevel (ending at xl) -> 13 upper points
    u_r = np.array([0.0, 0.06, 0.24, 0.48, 0.72, 0.88, 1.0], dtype=np.float64)
    u_l = np.array([0.12, 0.28, 0.52, 0.76, 0.94, 1.0], dtype=np.float64)

    xs_top = np.concatenate([xr - u_r * span_r, xc - u_l * span_l])
    # Normalized distance from ridge in [0 (at ridge), 1 (at edge)]
    d_r = 1.0 - u_r
    d_l = u_l

    def eval_profile_side(d: np.ndarray, is_spine_side: bool = False) -> np.ndarray:
        if section_kind == "diamond":
            # Crisp flat bevel from ridge to safety edge land
            y = ht * (1.0 - d) + et * d
            # Keep crisp flat edge land at very edge (d >= 0.94)
            y = np.where(d >= 0.93, et, y)
        elif section_kind == "hollow_ground":
            # Dramatic concave scooped cheeks rising to a razor central dorsal keel!
            concave = (1.0 - d) ** (1.0 + hollow_k * 2.2)
            y = et + (ht - et) * concave
            y = np.where(d >= 0.93, et, y)
        elif section_kind == "hex_fuller":
            # Broad flat forged mid-flat with recessed fuller trough + crisp outer bevel!
            y = np.where(d < 0.42, ht, et + (ht - et) * np.maximum(0.0, (1.0 - d) / 0.58))
            y = np.where(d >= 0.93, et, y)
        elif section_kind == "single_edge_seax":
            if is_spine_side:
                # Thick squared-bevel dorsal spine (`+X` or `-X` spine)
                y = np.where(d < 0.72, ht, ht * (1.0 - 0.35 * (d - 0.72) / 0.28))
            else:
                # Broad flat upper cheek breaking into crisp lower bevel
                y = np.where(d < 0.35, ht, et + (ht - et) * np.maximum(0.0, (1.0 - d) / 0.65))
                y = np.where(d >= 0.93, et, y)
        elif section_kind == "tanto_chisel":
            if is_spine_side:
                # Crisp Japanese shinogi-ji flat tapering slightly toward dorsal spine
                y = ht * (1.0 - 0.18 * d)
            else:
                # Razor-flat primary bevel from shinogi ridge straight to cutting edge
                y = et + (ht - et) * (1.0 - d)
                y = np.where(d >= 0.93, et, y)
        elif section_kind == "lens_leaf":
            # Convex lenticular elven/baroque cross-section with crisp central rib
            y = et + (ht - et) * (0.78 * np.sqrt(np.maximum(0.0, 1.0 - d * d)) + 0.22 * (1.0 - d))
            y = np.where(d >= 0.93, et, y)
        else:
            y = et + (ht - et) * (1.0 - d)
            y = np.where(d >= 0.93, et, y)

        # Optional central fuller channel carved smoothly into both cheeks
        if fuller_w_frac > 0.02 and fuller_d_frac > 0.02:
            fw = max(fuller_w_frac, 0.08)
            t_f = np.clip(d / fw, 0.0, 1.0)
            # Smooth U-channel fuller with crisp shoulder arris at d = fw
            scoop = (1.0 - t_f * t_f) ** 1.35
            y = np.maximum(et * 0.75, y - (ht * fuller_d_frac) * scoop)
        return y

    ys_r = eval_profile_side(d_r, is_spine_side=(section_kind in ("single_edge_seax", "tanto_chisel")))
    ys_l = eval_profile_side(d_l, is_spine_side=False)
    ys_top = np.concatenate([ys_r, ys_l])

    # Build closed CCW loop: right edge (y=0) -> top surface (xr -> xl) -> left edge (y=0) -> bottom surface (xl -> xr)
    ring_pts = []
    # Right edge rounded tip
    ring_pts.append((xr + 0.30 * et, 0.0))
    for x, y in zip(xs_top, ys_top):
        ring_pts.append((float(x), float(y)))
    # Left edge rounded tip
    ring_pts.append((xl - 0.30 * et, 0.0))
    for x, y in zip(xs_top[::-1], -ys_top[::-1]):
        ring_pts.append((float(x), float(y)))
    return np.asarray(ring_pts, dtype=np.float64)  # shape (28, 2)


def build_sculpted_blade(
    z_base: float,
    length: float,
    profile_fn: Callable[[float], Tuple[float, float, float, float, float, float]],
    section_kind: str = "diamond",
    n_steps: int = 96,
    edge_half_t: float = 0.85,
    hollow_k: float = 0.34,
    name: str = "blade",
) -> mf.Manifold:
    """
    Loft a watertight 3D cosplay blade from `z_base` to `z_base + length`.
    `profile_fn(u)` for `u in [0..1]` returns:
      `(x_left, x_right, x_ridge, half_thick, fuller_w_frac, fuller_d_frac)`.
    Automatically blends cleanly into a convention-safe rounded tip (`~2.2 mm` radius look).
    """
    us = np.linspace(0.0, 1.0, n_steps)
    # Cluster extra stations near tip (u > 0.90) for crisp blunted point convergence
    us = np.unique(np.concatenate([us, np.linspace(0.92, 1.0, 14)]))
    rings: list[np.ndarray] = []
    for u in us:
        xl, xr, xridge, ht, fw, fd = profile_fn(float(u))
        # Taper edge thickness gently near the very tip so tip stays crisp & safe
        tip_taper = 1.0 - 0.42 * max(0.0, (float(u) - 0.88) / 0.12)
        sec2d = _blade_section_2d(
            section_kind=section_kind,
            x_left=xl,
            x_right=xr,
            x_ridge=xridge,
            half_thick=max(ht, 1.05),
            edge_half_t=edge_half_t * tip_taper,
            fuller_w_frac=fw,
            fuller_d_frac=fd,
            hollow_k=hollow_k,
        )
        z_cur = z_base + float(u) * length
        ring3 = np.column_stack([sec2d[:, 0], sec2d[:, 1], np.full(len(sec2d), z_cur)])
        rings.append(ring3)

    # Final tiny rounded safety-point cap ring (+1.2 mm beyond last station)
    xl_t, xr_t, xridge_t, _, _, _ = profile_fn(1.0)
    xc_t = 0.5 * (xl_t + xr_t)
    sec_cap = _blade_section_2d(
        section_kind="diamond",
        x_left=xc_t - 0.75,
        x_right=xc_t + 0.75,
        x_ridge=xc_t,
        half_thick=0.85,
        edge_half_t=0.45,
    )
    rings.append(np.column_stack([sec_cap[:, 0], sec_cap[:, 1], np.full(len(sec_cap), z_base + length + 1.1)]))
    return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


# ==============================================================================
# 3. 3D SCULPTED SWEEP ENGINE FOR CROSSGUARDS, QUILLONS, WINGS & SCROLLS
# ==============================================================================
def _arm_section_2d(kind: str, n_pts: int = 24) -> np.ndarray:
    """Normalized unit cross-section `(b in [-1, 1], n in [-1, 1])` in CCW order."""
    if kind == "gothic_keel":
        # Crisp octagonal-diamond architectural gothic mullion (razor dorsal & ventral keels!)
        return np.array([
            [1.00, 0.00], [0.72, 0.42], [0.35, 0.72], [0.00, 1.00],
            [-0.35, 0.72], [-0.72, 0.42], [-1.00, 0.00],
            [-0.72, -0.42], [-0.35, -0.72], [0.00, -1.00],
            [0.35, -0.72], [0.72, -0.42],
        ], dtype=np.float64)
    if kind == "forged_octagonal":
        # Classic blacksmith chamfered octagonal bar
        return np.array([
            [1.00, -0.42], [1.00, 0.42], [0.42, 1.00], [-0.42, 1.00],
            [-1.00, 0.42], [-1.00, -0.42], [-0.42, -1.00], [0.42, -1.00],
        ], dtype=np.float64)
    if kind == "fluted_rib":
        # 3-ridge baroque / gothic fluted beam with twin recessed channels
        return np.array([
            [1.00, 0.00], [0.82, 0.65], [0.52, 0.92], [0.30, 0.45],
            [0.00, 1.00], [-0.30, 0.45], [-0.52, 0.92], [-0.82, 0.65],
            [-1.00, 0.00], [-0.82, -0.65], [-0.52, -0.92], [-0.30, -0.45],
            [0.00, -1.00], [0.30, -0.45], [0.52, -0.92], [0.82, -0.65],
        ], dtype=np.float64)
    if kind == "blade_fin":
        # Sharp flattened wing-rib / fin blade section
        return np.array([
            [1.00, 0.00], [0.55, 0.42], [0.00, 1.00], [-0.55, 0.42],
            [-1.00, 0.00], [-0.55, -0.42], [0.00, -1.00], [0.55, -0.42],
        ], dtype=np.float64)
    if kind == "cnc_hex":
        # Sharp aerospace CNC 6-sided bevel strut
        return np.array([
            [1.00, 0.00], [0.58, 0.92], [-0.58, 0.92],
            [-1.00, 0.00], [-0.58, -0.92], [0.58, -0.92],
        ], dtype=np.float64)
    # Smooth oval/round
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    return np.column_stack([np.cos(angs), np.sin(angs)])


def sweep_3d_sculpted_arm(
    pts_xyz: np.ndarray,
    half_w: float | np.ndarray,
    half_h: float | np.ndarray,
    profile: str = "gothic_keel",
    ref_normal: Tuple[float, float, float] = (0.0, 1.0, 0.0),
    taper_tip: bool = False,
    closed_loop: bool = False,
    name: str = "arm_sweep",
) -> mf.Manifold:
    """
    Twist-free Bishop/Parallel-Transport 3D sculpted bar sweeper for crossguard quillons,
    flying buttresses, dragon wing bones, knuckle-bows, and baroque S-scrolls!
    - `half_w`: half-width perpendicular to both tangent & `ref_normal` (in XZ plane if ref_normal=+Y)
    - `half_h`: half-thickness along `ref_normal` (front-to-back Y thickness!)
    - `taper_tip=True`: cleanly tapers the final 12% of the sweep into a crisp forged finial point!
    """
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    if n < 3:
        return mf.Manifold()

    hw = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hh = np.broadcast_to(np.asarray(half_h, dtype=np.float64), (n,)).copy()

    if taper_tip and not closed_loop:
        # Append 4 tapered finial stations so ends NEVER look like blunt chopped tubes!
        t_end = pts[-1] - pts[-2]
        t_end /= max(float(np.linalg.norm(t_end)), 1e-9)
        ext_len = max(hw[-1], hh[-1]) * 1.15
        extra_pts, extra_hw, extra_hh = [], [], []
        for frac in (0.35, 0.68, 0.90, 1.00):
            s = max(0.14, 1.0 - 0.86 * (frac ** 1.35))
            extra_pts.append(pts[-1] + (frac * ext_len) * t_end)
            extra_hw.append(hw[-1] * s)
            extra_hh.append(hh[-1] * s)
        pts = np.vstack([pts, extra_pts])
        hw = np.concatenate([hw, extra_hw])
        hh = np.concatenate([hh, extra_hh])
        n = len(pts)

    if closed_loop:
        tang = 0.5 * (np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0))
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    ref = np.asarray(ref_normal, dtype=np.float64)
    ref /= max(float(np.linalg.norm(ref)), 1e-12)

    # Parallel-transported frame locked to `ref_normal` where possible (zero Frenet twists!)
    sec = _arm_section_2d(profile)
    rings: list[np.ndarray] = []
    prev_n = None
    for i in range(n):
        t = tang[i]
        # Project ref perpendicular to t; fallback to parallel transport if t || ref
        n_vec = ref - np.dot(ref, t) * t
        nl = float(np.linalg.norm(n_vec))
        if nl < 0.15 and prev_n is not None:
            n_vec = prev_n - np.dot(prev_n, t) * t
            nl = float(np.linalg.norm(n_vec))
        if nl < 1e-6:
            alt = np.array([1.0, 0.0, 0.0]) if abs(t[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
            n_vec = alt - np.dot(alt, t) * t
            nl = float(np.linalg.norm(n_vec))
        n_vec /= nl
        if prev_n is not None and np.dot(n_vec, prev_n) < 0.0:
            n_vec = -n_vec
        b_vec = np.cross(n_vec, t)
        b_vec /= max(float(np.linalg.norm(b_vec)), 1e-12)
        prev_n = n_vec

        ring = (
            pts[i][None, :]
            + (float(hw[i]) * sec[:, 0])[:, None] * b_vec[None, :]
            + (float(hh[i]) * sec[:, 1])[:, None] * n_vec[None, :]
        )
        rings.append(ring)

    return loft_rings_manifold(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


# ==============================================================================
# 4. ERGONOMIC OVAL / WAISTED DAGGER GRIP CARRIER (DARBOUX WEAVE COMPATIBLE!)
# ==============================================================================
class DaggerGripCarrier:
    """
    Ergonomic anatomical oval/waisted dagger handle surface `(u_rad, z_mm) -> (x, y, z)`
    with exact outward surface normal `N_surf`!
    Drop-in compatible with `cosplaydad.cad.libs.celtic_knotwork_weave.sweep_darboux_celtic_ribbon`
    and custom spiral cords, dragon scales, fluted colonnettes, and knurling!
    """

    def __init__(
        self,
        z0: float,
        z1: float,
        rx_mid: float = 15.8,
        ry_mid: float = 11.8,
        waist_pinch: float = 0.14,
        curve_x_fn: Optional[Callable[[float], float]] = None,
        rx_fn: Optional[Callable[[float], float]] = None,
        ry_fn: Optional[Callable[[float], float]] = None,
    ):
        self.z0 = float(z0)
        self.z1 = float(z1)
        self.h = max(self.z1 - self.z0, 10.0)
        self.rx_mid = float(rx_mid)
        self.ry_mid = float(ry_mid)
        self.waist_pinch = float(waist_pinch)
        self.curve_x_fn = curve_x_fn
        self.rx_fn = rx_fn
        self.ry_fn = ry_fn

    def radii_and_cx(self, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        zv = np.asarray(z, dtype=np.float64)
        s = np.clip((zv - self.z0) / self.h, 0.0, 1.0)
        # Ergonomic palm swell: gently fuller at center (s~0.48), slightly waisted near collars
        swell = 1.0 - self.waist_pinch * ((2.0 * s - 0.96) ** 2)
        rx = self.rx_fn(s) if self.rx_fn is not None else (self.rx_mid * swell)
        ry = self.ry_fn(s) if self.ry_fn is not None else (self.ry_mid * swell)
        cx = self.curve_x_fn(s) if self.curve_x_fn is not None else np.zeros_like(s)
        return np.asarray(rx, dtype=np.float64), np.asarray(ry, dtype=np.float64), np.asarray(cx, dtype=np.float64)

    def eval_xyz(self, u_rad: np.ndarray, v_z: np.ndarray, z_norm: np.ndarray | float = 0.0) -> np.ndarray:
        u = np.asarray(u_rad, dtype=np.float64)
        z = np.asarray(v_z, dtype=np.float64)
        off = np.broadcast_to(np.asarray(z_norm, dtype=np.float64), u.shape)
        rx, ry, cx = self.radii_and_cx(z)
        cu, su = np.cos(u), np.sin(u)
        # Exact outward normal of ellipse (rx*cos(u), ry*sin(u)) is proportional to (ry*cos(u), rx*sin(u))
        nx = ry * cu
        ny = rx * su
        nl = np.maximum(np.hypot(nx, ny), 1e-12)
        nx /= nl
        ny /= nl
        x = cx + rx * cu + off * nx
        y = ry * su + off * ny
        return np.column_stack([x, y, z])

    def eval_frame(self, u_rad: np.ndarray, v_z: np.ndarray):
        u = np.asarray(u_rad, dtype=np.float64)
        z = np.asarray(v_z, dtype=np.float64)
        P = self.eval_xyz(u, z, 0.0)
        eps_u = 1e-3
        eps_z = 0.05
        Tu = self.eval_xyz(u + eps_u, z, 0.0) - self.eval_xyz(u - eps_u, z, 0.0)
        Tu /= np.maximum(np.linalg.norm(Tu, axis=1, keepdims=True), 1e-12)
        Tv = self.eval_xyz(u, z + eps_z, 0.0) - self.eval_xyz(u, z - eps_z, 0.0)
        Tv /= np.maximum(np.linalg.norm(Tv, axis=1, keepdims=True), 1e-12)
        N_surf = np.cross(Tu, Tv)
        N_surf /= np.maximum(np.linalg.norm(N_surf, axis=1, keepdims=True), 1e-12)
        return P, Tu, Tv, N_surf

    def build_core_manifold(
        self,
        n_theta: int = 96,
        n_z: int = 56,
        flute_count: int = 0,
        flute_depth: float = 0.0,
        flute_twist_deg: float = 0.0,
        rib_count: int = 0,
        rib_depth: float = 0.0,
        name: str = "grip_core",
    ) -> mf.Manifold:
        """
        Build the watertight solid inner grip core with optional:
          - `flute_count` longitudinal or helical gadroon flutes (`flute_twist_deg`)
          - `rib_count` ergonomic horizontal leather-wrap / finger-swell cord ribs
        """
        zs = np.linspace(self.z0, self.z1, n_z)
        ths = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
        rings: list[np.ndarray] = []
        for z in zs:
            s = (z - self.z0) / self.h
            # Fade flutes/ribs smoothly into collar lands at s < 0.08 or s > 0.92
            end_env = min(1.0, s / 0.08) * min(1.0, (1.0 - s) / 0.08)
            off = np.zeros(n_theta, dtype=np.float64)
            if flute_count > 0 and abs(flute_depth) > 1e-4:
                tw = math.radians(flute_twist_deg) * s
                # Crisp cathedral/baroque scallop wave (sharp crests, smooth valleys!)
                wave = np.abs(np.sin(0.5 * flute_count * (ths - tw)))
                off += flute_depth * (1.0 - wave ** 0.85) * end_env
            if rib_count > 0 and abs(rib_depth) > 1e-4:
                # Forged leather-wrap risers peaking periodically along Z
                r_wave = 0.5 * (1.0 - np.cos(2.0 * math.pi * rib_count * s))
                off += rib_depth * (r_wave ** 1.6) * end_env
            ring = self.eval_xyz(ths, np.full(n_theta, z), off)
            rings.append(ring)
        return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_oval_darboux_plait_grip(
    carrier: DaggerGripCarrier,
    n_pairs: int = 4,
    turns: float = 1.25,
    width_mm: float = 4.2,
    thk_mm: float = 2.2,
    weave_amp_mm: float = 0.95,
    profile: str = "double_grooved",
    z_margin: float = 5.0,
) -> mf.Manifold:
    """
    Wrap a TRUE 3D alternating OVER-UNDER Darboux Celtic/Norse knotwork interlace
    directly onto an ergonomic oval `DaggerGripCarrier`!
    Zero Frenet twists, crisp 3-cord specular rails, and real depth crossings!
    """
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon

    z_lo = carrier.z0 + z_margin
    z_hi = carrier.z1 - z_margin
    n_st = 92
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z_lo + ts * (z_hi - z_lo)
    # Taper ribbon height gently at very top/bottom so it tucks cleanly inside the collars
    t_env = np.minimum(1.0, np.minimum(ts, 1.0 - ts) / 0.08)
    thk_arr = thk_mm * (0.55 + 0.45 * t_env)

    strands: list[mf.Manifold] = []
    # Exact crossing phase: CW strand k meets CCW strand m at z where 2*turns*t*2pi + (phi_k - phi_m) = 2pi*j
    # Setting phase = 2 * n_pairs * turns * (2*pi*t) makes every crossing alternate cleanly +A / -A!
    cross_freq = 2.0 * math.pi * n_pairs * turns
    for k in range(n_pairs):
        phi0 = (2.0 * math.pi * k) / n_pairs
        # Right-hand helix
        u_cw = phi0 + 2.0 * math.pi * turns * ts
        z_ov_cw = 0.25 + weave_amp_mm * np.cos(cross_freq * ts) * t_env
        pts_cw = np.column_stack([u_cw, zs, z_ov_cw])
        strands.append(
            sweep_darboux_celtic_ribbon(
                pts_cw, carrier, width_mm=width_mm, thk_mm=thk_arr, profile=profile, closed=False, n_profile=20
            )
        )
        # Left-hand opposing helix (phase shifted by pi/2 in crossing wave so OVER meets UNDER!)
        u_ccw = phi0 - 2.0 * math.pi * turns * ts + (math.pi / n_pairs)
        z_ov_ccw = 0.25 - weave_amp_mm * np.cos(cross_freq * ts) * t_env
        pts_ccw = np.column_stack([u_ccw, zs, z_ov_ccw])
        strands.append(
            sweep_darboux_celtic_ribbon(
                pts_ccw, carrier, width_mm=width_mm, thk_mm=thk_arr, profile=profile, closed=False, n_profile=20
            )
        )
    return batch_union(strands)


def build_oval_dragon_scale_grip(
    carrier: DaggerGripCarrier,
    n_around: int = 8,
    n_rows: int = 9,
    scale_thick: float = 2.1,
    z_margin: float = 5.0,
) -> mf.Manifold:
    """
    Array crisp flat-faceted 70/30 kite-shield dragon scales (V7 Martial Family Champion!)
    conformally around an ergonomic oval dagger grip!
    """
    z_lo = carrier.z0 + z_margin
    z_hi = carrier.z1 - z_margin
    dz = (z_hi - z_lo) / max(n_rows, 1)
    scales: list[mf.Manifold] = []
    # Base faceted kite-shield scale aligned on XY plane with keel along +Z_local
    # Built via lofted pyramid/kite in local tangent frame: width `sw`, height `sh`, depth `scale_thick`
    for r in range(n_rows):
        zc = z_lo + (r + 0.5) * dz
        th_shift = (math.pi / n_around) if (r % 2 == 1) else 0.0
        rx, ry, _ = carrier.radii_and_cx(np.array([zc]))
        circ_est = math.pi * (float(rx[0]) + float(ry[0]))
        sw = (circ_est / n_around) * 0.56
        sh = dz * 0.84
        for k in range(n_around):
            th = th_shift + (2.0 * math.pi * k) / n_around
            P, Tu, Tv, N = carrier.eval_frame(np.array([th]), np.array([zc]))
            p0, tu, tv, nrm = P[0], Tu[0], Tv[0], N[0]
            # 70/30 kite shield pointing downward toward pommel (or upward) with proud central keel
            # Inner base buried -1.2 mm inside grip core; outer face proud up to +scale_thick
            b_ring = np.array([
                p0 - 1.2 * nrm + 0.0 * tu + 0.55 * sh * tv,
                p0 - 1.2 * nrm + sw * tu + 0.12 * sh * tv,
                p0 - 1.2 * nrm + 0.0 * tu - 0.80 * sh * tv,
                p0 - 1.2 * nrm - sw * tu + 0.12 * sh * tv,
            ])
            m_ring = np.array([
                p0 + 0.35 * scale_thick * nrm + 0.0 * tu + 0.46 * sh * tv,
                p0 + 0.55 * scale_thick * nrm + 0.88 * sw * tu + 0.10 * sh * tv,
                p0 + 1.05 * scale_thick * nrm + 0.0 * tu - 0.72 * sh * tv,
                p0 + 0.55 * scale_thick * nrm - 0.88 * sw * tu + 0.10 * sh * tv,
            ])
            k_ring = np.array([
                p0 + 0.60 * scale_thick * nrm + 0.0 * tu + 0.25 * sh * tv,
                p0 + 0.92 * scale_thick * nrm + 0.14 * sw * tu - 0.18 * sh * tv,
                p0 + 1.22 * scale_thick * nrm + 0.0 * tu - 0.62 * sh * tv,
                p0 + 0.92 * scale_thick * nrm - 0.14 * sw * tu - 0.18 * sh * tv,
            ])
            scales.append(loft_rings_manifold([b_ring, m_ring, k_ring], cap_ends=True, name="d_scale"))
    return batch_union(scales)


def build_oval_ferrule_collar(
    z_center: float,
    height: float,
    rx: float,
    ry: float,
    style: str = "beaded_molding",
    segs: int = 84,
) -> mf.Manifold:
    """
    Build a museum-grade turned & beaded oval hilt collar/ferrule (`cap_primitives` spirit)
    that bridges cleanly between Pommel <-> Grip and Grip <-> Crossguard!
    """
    hh = 0.5 * height
    if style == "cathedral_stepped":
        rz = [
            (0.0, -hh), (0.94, -hh), (1.02, -0.72 * hh), (1.02, -0.45 * hh),
            (1.12, -0.22 * hh), (1.16, 0.0), (1.12, 0.22 * hh),
            (1.02, 0.45 * hh), (1.02, 0.72 * hh), (0.94, hh), (0.0, hh),
        ]
    elif style == "cnc_chamfer":
        rz = [
            (0.0, -hh), (0.96, -hh), (1.14, -0.68 * hh), (1.14, -0.25 * hh),
            (1.05, -0.10 * hh), (1.05, 0.10 * hh), (1.14, 0.25 * hh),
            (1.14, 0.68 * hh), (0.96, hh), (0.0, hh),
        ]
    else:  # "beaded_molding" (cavetto + central torus + crisp fillets)
        rz = [
            (0.0, -hh), (0.96, -hh), (1.08, -0.80 * hh), (1.02, -0.48 * hh),
            (1.15, -0.18 * hh), (1.18, 0.0), (1.15, 0.18 * hh),
            (1.02, 0.48 * hh), (1.08, 0.80 * hh), (0.96, hh), (0.0, hh),
        ]
    body = revolve_profile_rz(rz, segs=segs, scale_x=rx, scale_y=ry, z_offset=z_center)

    if style == "beaded_molding":
        # Add genuine 3D pearl milgrain beading ring around the central torus!
        n_beads = 24
        beads = []
        bead_r = max(1.15, min(rx, ry) * 0.105)
        for k in range(n_beads):
            ang = 2.0 * math.pi * k / n_beads
            bx = rx * 1.15 * math.cos(ang)
            by = ry * 1.15 * math.sin(ang)
            beads.append(mf.Manifold.sphere(bead_r, circular_segments=12).translate([bx, by, z_center]))
        body = batch_union([body, *beads])
    return body


# ==============================================================================
# 5. THROUGH-PIERCED BEVELED BLADE / GUARD WINDOW CUTTERS & FILIGREE MAPPING
# ==============================================================================
def make_beveled_xz_cutter(
    poly_xz: Sequence[Tuple[float, float]],
    half_depth_y: float = 14.0,
    bevel_out: float = 1.1,
    bevel_y: float = 1.8,
    name: str = "xz_cut",
) -> mf.Manifold:
    """
    Create a symmetric double-sided 45-deg beveled through-cutter in the XZ blade/guard plane
    (cutting through Y = -half_depth_y .. +half_depth_y) so every pierced lancet window,
    moon-phase aperture, or CNC cryo-vent has razor-crisp chamfered edges on BOTH faces!
    """
    pts = np.asarray(poly_xz, dtype=np.float64)
    # Ensure CCW in XZ
    if float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])) < 0.0:
        pts = pts[::-1]
    n = len(pts)
    pts_out = np.zeros_like(pts)
    for i in range(n):
        p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        e1 = p1 - p0; e1 /= max(float(np.linalg.norm(e1)), 1e-8)
        e2 = p2 - p1; e2 /= max(float(np.linalg.norm(e2)), 1e-8)
        n1 = np.array([e1[1], -e1[0]])
        n2 = np.array([e2[1], -e2[0]])
        bis = n1 + n2
        bl = float(np.linalg.norm(bis))
        if bl < 1e-5:
            sh = n1 * bevel_out
        else:
            bis /= bl
            sh = bis * min(bevel_out * 1.9, bevel_out / max(0.45, float(np.dot(bis, n1))))
        pts_out[i] = p1 + sh

    def to_ring(poly2: np.ndarray, yv: float) -> np.ndarray:
        return np.column_stack([poly2[:, 0], np.full(len(poly2), yv), poly2[:, 1]])

    rings = [
        to_ring(pts_out, -half_depth_y),
        to_ring(pts_out, -bevel_y - bevel_out),
        to_ring(pts, -bevel_y),
        to_ring(pts, +bevel_y),
        to_ring(pts_out, +bevel_y + bevel_out),
        to_ring(pts_out, +half_depth_y),
    ]
    return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def orient_xy_relief_to_xz_bilateral(
    flat_xy_solid: mf.Manifold,
    x_center: float,
    z_center: float,
    y_offset: float = 0.0,
    scale_x: float = 1.0,
    scale_z: float = 1.0,
    scale_y: float = 1.0,
    mirror_both_sides: bool = True,
) -> mf.Manifold:
    """
    Take ANY flat-backed `(X, Y, +Z_relief)` EmberCore primitive from `filigree_primitives`,
    `cap_primitives`, `clockwork_horology`, or `norse_knotwork` (which sit on Z=0 pointing +Z),
    reorient it cleanly onto the dagger's XZ plane pointing outward along `+Y` (and mirrored to `-Y`)!
    """
    # Map (x, y, z) -> (x, z, y) via rotation around X by -90 deg: (x, y, z) -> (x, z, -y);
    # Better: rotate X by +90 deg sends (x, y, z) -> (x, -z, y), so +Z_relief points along -Y!
    # Mirror Y then puts +Z_relief along +Y while preserving exact +X and +Z!
    m = flat_xy_solid
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_z - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        m = m.scale([scale_x, scale_z, scale_y])
    # Rotate +90 around X: (x, y_old, z_old) -> (x, -z_old, y_old)
    m_neg_y = m.rotate([90.0, 0.0, 0.0]).translate([x_center, -y_offset, z_center])
    if not mirror_both_sides:
        return m_neg_y.mirror([0.0, 1.0, 0.0])
    m_pos_y = m_neg_y.mirror([0.0, 1.0, 0.0])
    return batch_union([m_pos_y, m_neg_y])


# ==============================================================================
# 6. VOLUMETRIC ORGANIC SDF LEVEL-SET BUILDER (BONE / CORAL / ROOT / CLAW GUARDS)
# ==============================================================================
def build_organic_sdf_part(
    sdf_fn: Callable[[float, float, float], float],
    bounds_min: Tuple[float, float, float],
    bounds_max: Tuple[float, float, float],
    edge_length: float = 1.05,
    taubin_steps: int = 12,
    max_tris: int = 140_000,
) -> mf.Manifold:
    """
    Evaluate a 3D positive-inside SDF (`> 0` inside solid, `< 0` air) with `manifold3d.level_set`
    BCC marching tetrahedra + volume-preserving PyMeshLab Taubin fairing!
    Enables true ZBrush-smooth organic bone, coral, root, and dragon-claw weapon parts
    that merge cleanly with razor-crisp machined/forged metal blades!
    """
    raw = mf.Manifold.level_set(
        sdf_fn,
        [
            float(bounds_min[0]), float(bounds_min[1]), float(bounds_min[2]),
            float(bounds_max[0]), float(bounds_max[1]), float(bounds_max[2]),
        ],
        float(edge_length),
        0.0,
    )
    if raw.is_empty():
        return raw
    # Keep largest connected component if micro-dust formed
    comps = raw.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        raw = comps[0]
    if taubin_steps > 0:
        return om.taubin_fair_and_limit_tris(raw, taubin_steps=taubin_steps, max_tris=max_tris)
    return raw


# ==============================================================================
# 7. SIGNATURE WEAPON POMMEL & GUARD ARCHITECTURES (REUSABLE ACROSS ALL DAGGERS)
# ==============================================================================
def build_cathedral_spire_pommel(
    z_top: float = 52.0,
    base_rx: float = 17.5,
    base_ry: float = 13.5,
    openwork: bool = True,
) -> mf.Manifold:
    """
    Monumental Openwork Gothic Cathedral Reliquary Spire Pommel (pointing downward to Z=0!):
      - Stepped octagonal cornice neck joining the grip at `z_top`
      - 4 corner flying-buttress crocketed ribs framing pierced pointed lancet openings
      - Central inner reliquary lantern core + soaring faceted octagonal spire pinnacle at Z=0!
    """
    parts: list[mf.Manifold] = []
    # Top stepped cornice collar seating into grip (`z = z_top - 12 .. z_top + 4`)
    collar = revolve_profile_rz(
        [
            (0.0, z_top - 12.0), (14.5, z_top - 12.0), (17.5, z_top - 9.0),
            (16.0, z_top - 6.0), (18.5, z_top - 3.5), (15.0, z_top - 0.5),
            (13.0, z_top + 4.0), (0.0, z_top + 4.0),
        ],
        segs=8, scale_x=base_rx / 16.5, scale_y=base_ry / 16.5,
    ).rotate([0.0, 0.0, 22.5])
    parts.append(collar)

    # Inner faceted lantern spire body (`z = 0 .. z_top - 9`)
    spire_h = z_top - 9.0
    if openwork:
        # Slim central reliquary core needle + 4 sweeping external cathedral ribs framing real light voids!
        inner_spire = revolve_profile_rz(
            [
                (0.0, 0.0), (1.4, 2.5), (5.5, 13.0), (7.5, 22.0),
                (6.8, spire_h - 3.0), (11.5, spire_h + 1.0), (0.0, spire_h + 1.0),
            ],
            segs=8, scale_x=1.08, scale_y=0.88,
        ).rotate([0.0, 0.0, 22.5])
        parts.append(inner_spire)

        # 4 soaring gothic buttress ribs sweeping from collar corners -> lantern belly -> spire tip!
        for ang_deg in (0.0, 90.0, 180.0, 270.0):
            ang = math.radians(ang_deg)
            sx = math.cos(ang)
            sy = math.sin(ang)
            r_scale = base_rx if abs(sx) > 0.5 else base_ry
            pts = sample_bezier_3d(
                [sx * r_scale * 1.02, sy * r_scale * 1.02, z_top - 9.5],
                [sx * r_scale * 1.18, sy * r_scale * 1.18, z_top - 22.0],
                [sx * r_scale * 0.62, sy * r_scale * 0.62, 13.0],
                [sx * 1.8, sy * 1.8, 2.0],
                n=28,
            )
            rib = sweep_3d_sculpted_arm(
                pts,
                half_w=np.linspace(3.4, 1.4, 28),
                half_h=np.linspace(3.2, 1.3, 28),
                profile="gothic_keel",
                ref_normal=(-sy, sx, 0.0),
                taper_tip=False,
            )
            parts.append(rib)
            # Crisp Gothic crocket barbs along each rib shoulder
            for u_c, c_sz in ((0.30, 3.8), (0.58, 3.0)):
                idx = int(u_c * 27)
                p_c = pts[idx]
                barb = mf.Manifold.cylinder(c_sz * 1.6, c_sz * 0.65, 0.45, circular_segments=6)
                # Angle outward-downward
                barb = barb.rotate([0.0, 132.0, ang_deg]).translate(p_c.tolist())
                parts.append(barb)

        # Horizontal arched gable crown band linking the 4 ribs at mid-lantern
        band_z = z_top - 21.0
        for ang_deg in (45.0, 135.0, 225.0, 315.0):
            a0 = math.radians(ang_deg - 45.0)
            a1 = math.radians(ang_deg + 45.0)
            am = math.radians(ang_deg)
            p0 = [base_rx * 1.04 * math.cos(a0), base_ry * 1.04 * math.sin(a0), band_z + 2.5]
            p1 = [base_rx * 1.04 * math.cos(a1), base_ry * 1.04 * math.sin(a1), band_z + 2.5]
            pm = [base_rx * 0.92 * math.cos(am), base_ry * 0.92 * math.sin(am), band_z - 5.5]
            arc1 = sample_bezier_3d(p0, [0.5*(p0[0]+pm[0]), 0.5*(p0[1]+pm[1]), band_z + 1.0], pm, pm, n=12)
            arc2 = sample_bezier_3d(p1, [0.5*(p1[0]+pm[0]), 0.5*(p1[1]+pm[1]), band_z + 1.0], pm, pm, n=12)
            parts.append(sweep_3d_sculpted_arm(arc1, 2.1, 2.0, profile="gothic_keel"))
            parts.append(sweep_3d_sculpted_arm(arc2, 2.1, 2.0, profile="gothic_keel"))
    else:
        parts.append(
            revolve_profile_rz(
                [(0.0, 0.0), (2.0, 3.0), (15.5, 22.0), (17.0, spire_h), (0.0, spire_h)],
                segs=8, scale_x=base_rx / 16.5, scale_y=base_ry / 16.5,
            )
        )
    # Sharp diamond finial bead at very bottom Z=0
    finial = revolve_profile_rz([(0.0, 0.0), (3.2, 4.0), (1.8, 8.5), (0.0, 8.5)], segs=8)
    parts.append(finial)
    return batch_union(parts)


def build_trilobe_viking_pommel(
    z_top: float = 38.0,
    width_x: float = 62.0,
    thick_y: float = 22.0,
) -> mf.Manifold:
    """
    Authentic Bi-Axial Faceted Petersen-Style Viking 5-Lobe Pommel (R04 Anti-Muffin Redesign!):
      - Heavy forged arched lower cross-bar (`width_x ~ 62mm`, faceted chamfered bronze)
      - True FLAT-CHEEKED bi-axial (`X` wide, `Y` slim `22mm`!) 5-lobed cocked-hat Viking crown:
        1 tall faceted central peak + 2 distinct stepped shoulder lobes + 2 crisp outer ears,
        divided by deep twisted-wire V-channels (ZERO radial cupcake/muffin roundness!).
    """
    parts: list[mf.Manifold] = []
    # Heavy forged arched lower pommel-guard bar (`Z = z_top - 10 .. z_top - 2`)
    pts_bar = sample_bezier_3d(
        [-0.50 * width_x, 0.0, z_top - 4.5],
        [-0.22 * width_x, 0.0, z_top - 9.0],
        [+0.22 * width_x, 0.0, z_top - 9.0],
        [+0.50 * width_x, 0.0, z_top - 4.5],
        n=36,
    )
    us = np.linspace(-1.0, 1.0, 36)
    hw_bar = 4.8 * (1.0 - 0.20 * (us ** 2))
    hh_bar = (0.50 * thick_y) * (1.0 - 0.25 * (us ** 2))
    parts.append(sweep_3d_sculpted_arm(pts_bar, hw_bar, hh_bar, profile="forged_octagonal"))

    # 5 distinct bi-axial faceted Viking lobes (center peak, twin mid lobes, twin outer ears)
    # Each lobe is a crisp 4-plane beveled architectural wedge lying in the XZ plane!
    def _faceted_lobe(xc: float, w_lobe: float, h_lobe: float, t_y: float, z_anchor: float, tilt_deg: float = 0.0) -> mf.Manifold:
        # 3-slice loft along Z: wide flat chamfered base -> slightly pinched shoulder -> crisp roof crest!
        hw = 0.5 * w_lobe
        hy = 0.5 * t_y
        r0 = np.array([
            [+hw, 0.0, 0.0], [+0.75 * hw, +hy, 0.0], [-0.75 * hw, +hy, 0.0],
            [-hw, 0.0, 0.0], [-0.75 * hw, -hy, 0.0], [+0.75 * hw, -hy, 0.0],
        ])
        r1 = np.array([
            [+0.92 * hw, 0.0, -0.58 * h_lobe], [+0.66 * hw, +0.86 * hy, -0.58 * h_lobe], [-0.66 * hw, +0.86 * hy, -0.58 * h_lobe],
            [-0.92 * hw, 0.0, -0.58 * h_lobe], [-0.66 * hw, -0.86 * hy, -0.58 * h_lobe], [+0.66 * hw, -0.86 * hy, -0.58 * h_lobe],
        ])
        r2 = np.array([
            [+0.38 * hw, 0.0, -h_lobe], [+0.24 * hw, +0.34 * hy, -h_lobe], [-0.24 * hw, +0.34 * hy, -h_lobe],
            [-0.38 * hw, 0.0, -h_lobe], [-0.24 * hw, -0.34 * hy, -h_lobe], [+0.24 * hw, -0.34 * hy, -h_lobe],
        ])
        m = loft_rings_manifold([r2, r1, r0], cap_ends=True, name="vik_lobe")
        if abs(tilt_deg) > 0.1:
            m = m.rotate([0.0, tilt_deg, 0.0])
        return m.translate([xc, 0.0, z_anchor])

    # Central monumental peak (`Z = 0 .. z_top - 8`)
    parts.append(_faceted_lobe(0.0, 22.0, z_top - 7.5, thick_y * 1.02, z_top - 7.5, 0.0))
    # Twin shoulder lobes flanking center (`X = ±16.5`)
    lobe_m = _faceted_lobe(16.0, 15.5, (z_top - 9.0) * 0.78, thick_y * 0.90, z_top - 7.0, 8.0)
    parts.extend([lobe_m, mirror_x(lobe_m)])
    # Twin outer Viking cheek ears (`X = ±25.5`)
    lobe_o = _faceted_lobe(25.2, 11.0, (z_top - 10.0) * 0.56, thick_y * 0.76, z_top - 6.0, 16.0)
    parts.extend([lobe_o, mirror_x(lobe_o)])

    # Forged silver/bronze wire dividers seated cleanly in the valleys between the 5 lobes!
    for x_sep, h_sep in ((9.8, (z_top - 9.0) * 0.74), (21.4, (z_top - 10.0) * 0.52)):
        pts_w = sample_bezier_3d(
            [x_sep, -0.46 * thick_y, z_top - 7.5],
            [x_sep + 0.8, 0.0, z_top - 7.5 - h_sep * 0.96],
            [x_sep + 0.8, 0.0, z_top - 7.5 - h_sep * 0.96],
            [x_sep, +0.46 * thick_y, z_top - 7.5],
            n=20,
        )
        wire = sweep_3d_sculpted_arm(pts_w, 1.45, 1.45, profile="round", ref_normal=(1.0, 0.0, 0.0))
        parts.extend([wire, mirror_x(wire)])

    # Forged bronze upper bolster socket bridging pommel into grip collar
    neck = revolve_profile_rz(
        [(0.0, z_top - 9.0), (17.5, z_top - 9.0), (16.5, z_top - 2.0), (15.5, z_top + 4.5), (0.0, z_top + 4.5)],
        segs=48, scale_x=1.18, scale_y=0.76,
    )
    parts.append(neck)
    return batch_union(parts)


def build_armillary_sphere_pommel(
    z_center: float = 24.0,
    outer_r: float = 19.5,
    z_neck_top: float = 52.0,
) -> mf.Manifold:
    """
    True 3D Openwork Armillary Sphere / Gyroscope Clockwork Pommel:
      - 3 intersecting beveled brass meridian & equatorial rings (`0°, 60°, -60°` + horizontal equator)
      - Smooth central floating/pinned core orb supported by axial spindle pins
      - Stepped mechanical turret collar joining the grip + crisp turned drop finial at Z=0!
    """
    parts: list[mf.Manifold] = []

    def _beveled_ring(r_mid: float, hw: float, hh: float, segs: int = 64) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        pts = np.column_stack([r_mid * np.cos(ths), np.zeros(segs), r_mid * np.sin(ths)])
        return sweep_3d_sculpted_arm(pts, hw, hh, profile="forged_octagonal", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    # Outer primary XZ meridian ring + 2 tilted 3D gyroscope meridian rings + equatorial ring
    r_outer = _beveled_ring(outer_r, 2.5, 2.3, segs=64)
    r_m1 = _beveled_ring(outer_r - 2.2, 2.0, 1.9, segs=56).rotate([0.0, 0.0, 56.0])
    r_m2 = _beveled_ring(outer_r - 2.2, 2.0, 1.9, segs=56).rotate([0.0, 0.0, -56.0])
    r_eq = _beveled_ring(outer_r - 3.6, 2.0, 1.8, segs=56).rotate([90.0, 0.0, 0.0]).rotate([18.0, -14.0, 0.0])

    # Central brass celestial orb + axial spindle connecting bottom finial -> orb -> upper turret
    orb = mf.Manifold.sphere(outer_r * 0.44, circular_segments=32)
    spindle = mf.Manifold.cylinder(outer_r * 2.15, 2.4, 2.4, circular_segments=20).translate([0.0, 0.0, -outer_r * 1.05])

    cage = batch_union([r_outer, r_m1, r_m2, r_eq, orb, spindle]).translate([0.0, 0.0, z_center])
    parts.append(cage)

    # Bottom turned drop finial (`Z = 0 .. z_center - outer_r + 2`)
    z_fin_top = z_center - outer_r + 2.5
    finial = revolve_profile_rz(
        [
            (0.0, 0.0), (1.8, 1.8), (4.6, 4.5), (2.4, 7.2),
            (5.4, z_fin_top - 1.5), (6.5, z_fin_top + 1.5), (0.0, z_fin_top + 1.5),
        ],
        segs=32,
    )
    parts.append(finial)

    # Upper stepped mechanical turret neck bridging sphere to grip (`z_center + outer_r - 3 .. z_neck_top`)
    z_nb = z_center + outer_r - 3.5
    neck = revolve_profile_rz(
        [
            (0.0, z_nb), (7.5, z_nb), (9.5, z_nb + 3.0), (7.8, z_nb + 5.5),
            (11.8, z_neck_top - 6.5), (14.5, z_neck_top - 4.0), (13.2, z_neck_top + 2.0), (0.0, z_neck_top + 2.0),
        ],
        segs=48,
    )
    parts.append(neck)
    return batch_union(parts)


def build_involute_gear_xz(
    x_center: float,
    z_center: float,
    module: float = 1.45,
    n_teeth: int = 16,
    half_thick_y: float = 3.2,
    n_spokes: int = 5,
    rim_width: float = 2.4,
    hub_r: float = 3.6,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    """
    Build a true symmetrical double-sided beveled involute spur gear in the XZ weapon plane
    directly powered by `cosplaydad.cad.libs.steampunk_clockwork.make_involute_spur_gear_flat`!
    """
    from cosplaydad.cad.libs import steampunk_clockwork as sp

    g_flat = sp.make_involute_spur_gear_flat(
        cx=0.0, cy=0.0, module=module, n_teeth=n_teeth,
        z_bot=-0.25, z_top=half_thick_y,
        n_spokes=n_spokes, rim_width=rim_width, hub_r=hub_r,
        hub_z_extra=0.95, phase_rad=phase_rad, chamfer=0.35,
        hollow_spokes=(n_spokes > 0), x_comp=1.0,
    )
    return orient_xy_relief_to_xz_bilateral(g_flat, x_center, z_center, y_offset=0.0, mirror_both_sides=True)


# ==============================================================================
# 8. BLADE SURFACE CRAFT SDK (RUNES, HAMMER-PEEN, PIERCED WINDOWS, SPINE THORNS)
# ==============================================================================
def build_chiseled_rune_column_xz(
    runes: Sequence[str],
    x_fn: Callable[[float], float],
    z_start: float,
    z_end: float,
    y_surf_fn: Callable[[float], float],
    rune_h: float = 8.2,
    rune_w: float = 4.8,
    stroke_r: float = 0.62,
    depth_y: float = 1.15,
    mode: str = "engrave",
) -> mf.Manifold:
    """
    Build a crisp vertical column of V-chiseled Elder Futhark runes symmetrically on BOTH
    faces (`±Y`) of a blade (`mode='engrave'` returns a boolean cutter; `mode='raise'` returns
    proud forged relief!). Follows blade curvature via `x_fn(z)` and thickness via `y_surf_fn(z)`!
    """
    from cosplaydad.cad.libs.norse_knotwork import ELDER_FUTHARK

    n = len(runes)
    if n == 0:
        return mf.Manifold()
    zs = np.linspace(z_start, z_end, n)
    parts: list[mf.Manifold] = []
    for zc, rname in zip(zs, runes):
        segs = ELDER_FUTHARK.get(rname, ELDER_FUTHARK["TIWAZ"])
        xc = float(x_fn(float(zc)))
        ys = float(y_surf_fn(float(zc)))
        for (x0, y0), (x1, y1) in segs:
            p0 = np.array([xc + x0 * rune_w, 0.0, float(zc) + y0 * 0.5 * rune_h])
            p1 = np.array([xc + x1 * rune_w, 0.0, float(zc) + y1 * 0.5 * rune_h])
            v = p1 - p0
            ln = float(np.linalg.norm(v)) + stroke_r * 0.85
            ang_y = math.degrees(math.atan2(v[0], v[2]))
            mid = 0.5 * (p0 + p1)
            # Diamond-chisel V-prism stroke along stroke axis!
            y_bar = depth_y * (1.8 if mode == "engrave" else 1.2)
            bar = (
                mf.Manifold.cylinder(ln, stroke_r, stroke_r, circular_segments=4)
                .rotate([0.0, 0.0, 45.0])
                .scale([1.0, y_bar / max(stroke_r, 0.2), 1.0])
                .translate([0.0, 0.0, -0.5 * ln])
                .rotate([0.0, ang_y, 0.0])
            )
            if mode == "engrave":
                # Seat cutter half-buried at exact blade face `±ys` to chisel crisp V-groove `depth_y` deep!
                parts.append(bar.translate([mid[0], ys + 0.35 * y_bar - depth_y, mid[2]]))
                parts.append(bar.translate([mid[0], -(ys + 0.35 * y_bar - depth_y), mid[2]]))
            else:
                parts.append(bar.translate([mid[0], ys - 0.35 * y_bar + depth_y, mid[2]]))
                parts.append(bar.translate([mid[0], -(ys - 0.35 * y_bar + depth_y), mid[2]]))
    return batch_union(parts)


def build_hammered_forge_dimples_xz(
    z_start: float,
    z_end: float,
    x_min_fn: Callable[[float], float],
    x_max_fn: Callable[[float], float],
    y_surf_fn: Callable[[float], float],
    n_rows: int = 26,
    n_cols: int = 3,
    dimple_r: float = 4.4,
    dimple_depth: float = 0.42,
    seed: int = 42,
) -> mf.Manifold:
    """
    Create a deterministic staggered hand-forged peen-hammer dimple cutter field along a
    blade's flat spine cheek (both `±Y` faces), leaving bevels & runes untouched!
    """
    rng = np.random.default_rng(seed)
    spheres: list[mf.Manifold] = []
    # Ellipsoidal shallow hammer peen lens (radius `dimple_r`, shallow Y depth)
    base_sph = mf.Manifold.sphere(1.0, circular_segments=12)
    zs = np.linspace(z_start, z_end, n_rows)
    for r_i, zc in enumerate(zs):
        x0 = float(x_min_fn(float(zc)))
        x1 = float(x_max_fn(float(zc)))
        if x1 - x0 < 2.2:
            continue
        ys = float(y_surf_fn(float(zc)))
        for c_i in range(n_cols):
            fx = (c_i + 0.5 + (0.28 if r_i % 2 else -0.18)) / max(n_cols, 1)
            fx = float(np.clip(fx + rng.uniform(-0.12, 0.12), 0.14, 0.86))
            xc = x0 + fx * (x1 - x0)
            zj = float(zc) + float(rng.uniform(-1.3, 1.3))
            dr = dimple_r * float(rng.uniform(0.80, 1.22))
            # Sphere centered at `ys + dr - dimple_depth` carves a crisp shallow dimple `dimple_depth` deep!
            r_y = dr * 0.55
            yc = ys + r_y - dimple_depth * float(rng.uniform(0.75, 1.18))
            sph = base_sph.scale([dr * 0.65, r_y, dr * 0.85])
            spheres.append(sph.translate([xc, +yc, zj]))
            spheres.append(sph.translate([xc, -yc, zj]))
    return batch_union(spheres)


def build_pierced_gothic_blade_window(
    z_bot: float,
    z_top: float,
    half_w: float,
    blade_half_thick: float = 5.4,
    cusp_trefoil: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Returns `(cutter, proud_frame)` for a beveled through-pierced Gothic pointed-lancet
    window right in the ricasso/lower blade (with optional interior trefoil cusps and crisp
    raised beveled gothic framing ribs on BOTH faces!).
    """
    h = z_top - z_bot
    z_spr = z_bot + 0.62 * h
    if cusp_trefoil:
        contour = [
            (0.0, z_bot),
            (half_w * 0.68, z_bot + 0.12 * h),
            (half_w, z_bot + 0.25 * h),
            (half_w, z_spr),
            (half_w * 0.72, z_spr + 0.12 * h),
            (half_w * 0.86, z_spr + 0.20 * h),
            (half_w * 0.45, z_spr + 0.30 * h),
            (0.0, z_top),
            (-half_w * 0.45, z_spr + 0.30 * h),
            (-half_w * 0.86, z_spr + 0.20 * h),
            (-half_w * 0.72, z_spr + 0.12 * h),
            (-half_w, z_spr),
            (-half_w, z_bot + 0.25 * h),
            (-half_w * 0.68, z_bot + 0.12 * h),
        ]
    else:
        contour = [
            (0.0, z_bot),
            (half_w * 0.75, z_bot + 0.15 * h),
            (half_w, z_bot + 0.28 * h),
            (half_w, z_spr),
            (half_w * 0.58, z_spr + 0.22 * h),
            (0.0, z_top),
            (-half_w * 0.58, z_spr + 0.22 * h),
            (-half_w, z_spr),
            (-half_w, z_bot + 0.28 * h),
            (-half_w * 0.75, z_bot + 0.15 * h),
        ]
    cutter = make_beveled_xz_cutter(contour, half_depth_y=12.0, bevel_out=1.05, bevel_y=max(1.4, blade_half_thick * 0.35))

    # Crisp raised gothic framing border sweeping cleanly along both left & right pointed arches
    r_pts = np.array([
        [0.0, 0.0, z_bot - 1.2],
        [half_w + 1.3, 0.0, z_bot + 0.22 * h],
        [half_w + 1.5, 0.0, z_spr],
        [half_w * 0.68 + 1.1, 0.0, z_spr + 0.22 * h],
        [0.0, 0.0, z_top + 1.4],
    ], dtype=np.float64)
    # Resample smoothly
    s_in = np.linspace(0.0, 1.0, len(r_pts))
    s_out = np.linspace(0.0, 1.0, 28)
    r_dense = np.column_stack([np.interp(s_out, s_in, r_pts[:, c]) for c in range(3)])
    frame_r = sweep_3d_sculpted_arm(
        r_dense, half_w=1.55, half_h=blade_half_thick + 0.95, profile="gothic_keel", taper_tip=False
    )
    frame = batch_union([frame_r, mirror_x(frame_r)])
    return cutter, frame


def build_skeletonized_slot_cutters(
    slots: Sequence[Tuple[float, float, float, float]],
    half_depth_y: float = 10.0,
    bevel_out: float = 0.85,
) -> mf.Manifold:
    """
    Create crisp beveled pill/hex-ended through-slots along a blade centerline (`slots`: list of
    `(x_center, z_bot, z_top, half_w)`). Zero sharp stress-riser corners, clean light-catching chamfers!
    """
    cutters: list[mf.Manifold] = []
    for xc, zb, zt, hw in slots:
        ch = min(hw * 1.1, 0.25 * (zt - zb))
        poly = [
            (xc, zb),
            (xc + hw, zb + ch),
            (xc + hw, zt - ch),
            (xc, zt),
            (xc - hw, zt - ch),
            (xc - hw, zb + ch),
        ]
        cutters.append(make_beveled_xz_cutter(poly, half_depth_y=half_depth_y, bevel_out=bevel_out, bevel_y=1.2))
    return batch_union(cutters)


def build_living_bronze_scroll_xz(
    p_start_xz: Tuple[float, float],
    theta0_deg: float,
    arc_len: float,
    total_turn_deg: float = 290.0,
    sign: float = 1.0,
    root_hw: float = 2.6,
    tip_hw: float = 0.75,
    half_thick_y: float = 4.6,
    y_offset: float = 0.0,
    add_flame_spur: bool = True,
) -> mf.Manifold:
    """
    Weapon-plane `MW_01` Living-Bronze Calligraphic Clothoid S-Scroll (`>= 3.2:1` width swell +
    3D depth surge + optional tangential razor-tapered acanthus flame spur!), mirrored across ±Y!
    """
    bar = fp.build_scroll_volute_bar(
        p_start=p_start_xz,
        theta0_deg=theta0_deg,
        arc_len=arc_len,
        total_turn_deg=total_turn_deg,
        curv_pow=1.35,
        sign=sign,
        root_hw=root_hw,
        tip_hw=tip_hw,
        z_root=half_thick_y,
        z_tip=max(1.8, half_thick_y * 0.56),
        profile_kind="forged_gothic",
        n=56,
    )
    parts = [bar]
    if add_flame_spur:
        rad = math.radians(theta0_deg + sign * 38.0)
        bx = p_start_xz[0] + math.cos(math.radians(theta0_deg)) * (arc_len * 0.28)
        bz = p_start_xz[1] + math.sin(math.radians(theta0_deg)) * (arc_len * 0.28)
        tx = bx + math.cos(rad) * (arc_len * 0.34)
        tz = bz + math.sin(rad) * (arc_len * 0.34)
        parts.append(
            fp.build_sharp_batwing_cusp(
                (bx, bz), (tx, tz),
                root_hw=root_hw * 0.72, tip_hw=0.18,
                height_z=half_thick_y * 0.82, tip_z=0.75, curve_bend=sign * 2.2,
            )
        )
    comb = batch_union(parts)
    return orient_xy_relief_to_xz_bilateral(comb, 0.0, 0.0, y_offset=y_offset, mirror_both_sides=True)


# ==============================================================================
# 9. EMBERCORE ELLIPTICAL GRIP MASTERY SDK (COLONNETTES, HELICAL WIRE, ROPES)
# ==============================================================================
def build_oval_twisted_rope_ring(
    z_center: float,
    rx: float,
    ry: float,
    n_twists: int = 18,
    strand_r: float = 1.45,
    n_strands: int = 2,
    n_steps: int = 128,
) -> mf.Manifold:
    """
    True 3D multi-strand helical twisted goldsmith/Norse rope ring wrapping seamlessly
    around an elliptical dagger ferrule (`rx, ry`)!
    """
    ts = np.linspace(0.0, 1.0, n_steps, endpoint=False)
    ths = 2.0 * math.pi * ts
    strands: list[mf.Manifold] = []
    # Core backing ring so twisted rope bonds solidly with zero micro-gaps
    core = revolve_profile_rz(
        [(0.0, -strand_r * 1.1), (0.98, -strand_r * 1.1), (1.03, 0.0), (0.98, strand_r * 1.1), (0.0, strand_r * 1.1)],
        segs=64, scale_x=rx, scale_y=ry, z_offset=z_center,
    )
    strands.append(core)
    for k in range(n_strands):
        ph = 2.0 * math.pi * k / n_strands
        tw = 2.0 * math.pi * n_twists * ts + ph
        r_off = strand_r * 0.72 * np.cos(tw)
        z_off = strand_r * 0.72 * np.sin(tw)
        nx = ry * np.cos(ths)
        ny = rx * np.sin(ths)
        nl = np.maximum(np.hypot(nx, ny), 1e-12)
        nx /= nl
        ny /= nl
        pts = np.column_stack([
            rx * np.cos(ths) + (0.35 * strand_r + r_off) * nx,
            ry * np.sin(ths) + (0.35 * strand_r + r_off) * ny,
            z_center + z_off,
        ])
        strands.append(
            sweep_3d_sculpted_arm(
                pts, strand_r * 0.92, strand_r * 0.92, profile="round", ref_normal=(0.0, 0.0, 1.0), closed_loop=True
            )
        )
    return batch_union(strands)


def build_clustered_colonnette_grip(
    carrier: DaggerGripCarrier,
    n_shafts: int = 8,
    shaft_r: float = 2.35,
    twist_deg: float = 0.0,
    n_annulets: int = 1,
) -> mf.Manifold:
    """
    True Gothic Cathedral Clustered-Colonnette Grip (from `gothic_cathedral.py` spirit!):
      - Concave waisted core shaft with proud sculpted cathedral colonnette shafts (`gothic_keel`)
        climbing cleanly from lower stepped plinth to upper capital ferrule!
      - Optional central beaded astragal annulet ring(s) & pearl-beaded gothic fillets.
    """
    parts: list[mf.Manifold] = [
        carrier.build_core_manifold(n_theta=88, n_z=56, flute_count=n_shafts, flute_depth=-0.85, flute_twist_deg=twist_deg)
    ]
    z0, z1 = carrier.z0 + 4.0, carrier.z1 - 4.0
    n_st = 48
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z0 + ts * (z1 - z0)
    # Taper colonnette slightly narrower at mid-waist and flare gently into top/bottom capitals
    r_prof = shaft_r * (0.86 + 0.24 * ((2.0 * ts - 1.0) ** 2))
    for k in range(n_shafts):
        th0 = (2.0 * math.pi * k) / n_shafts
        ths = th0 + math.radians(twist_deg) * ts
        pts = carrier.eval_xyz(ths, zs, 0.35)
        parts.append(
            sweep_3d_sculpted_arm(
                pts, r_prof * 0.88, r_prof * 0.96, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0), taper_tip=False
            )
        )
    if n_annulets > 0:
        for i in range(n_annulets):
            frac = (i + 1) / (n_annulets + 1)
            za = carrier.z0 + frac * carrier.h
            rx, ry, _ = carrier.radii_and_cx(np.array([za]))
            parts.append(build_oval_ferrule_collar(za, 7.8, float(rx[0]) + 1.0, float(ry[0]) + 1.0, style="beaded_molding"))
    return batch_union(parts)


def build_clockwork_helical_grip(
    carrier: DaggerGripCarrier,
    n_turns: float = 4.5,
    n_strands: int = 2,
    cord_r: float = 1.65,
    add_rivet_collars: bool = True,
) -> mf.Manifold:
    """
    Haute-Horology Clockwork Barrel Grip (kills Michelin-man O-rings!):
      - Crisp bi-diamond faceted knurled barrel core (`flute` + diagonal wire-wrap grooves)
      - Bold sculpted diagonal helical braided copper/brass wire ribs climbing cleanly between
        stepped Breguet coin-edge riveted brass socket collars!
    """
    # Sculpted barrelled leather-swell core (gentle longitudinal ribs + diagonal flutes)
    core = carrier.build_core_manifold(n_theta=88, n_z=64, flute_count=16, flute_depth=0.55, flute_twist_deg=180.0)
    parts: list[mf.Manifold] = [core]

    z0, z1 = carrier.z0 + 7.5, carrier.z1 - 7.5
    n_st = 140
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z0 + ts * (z1 - z0)
    env = np.minimum(1.0, np.minimum(ts, 1.0 - ts) / 0.06)

    # Primary diagonal helical wire conduit rib + companion fine twin wire!
    for k in range(n_strands):
        ph = 2.0 * math.pi * k / n_strands
        ths = ph + 2.0 * math.pi * n_turns * ts
        pts = carrier.eval_xyz(ths, zs, 0.55 * env)
        hw = cord_r * (0.55 + 0.45 * env)
        parts.append(
            sweep_3d_sculpted_arm(pts, hw * 0.95, hw * 1.10, profile="forged_octagonal", ref_normal=(0.0, 0.0, 1.0))
        )
        # Fine parallel flanking brass wire beside main spiral
        pts_w = carrier.eval_xyz(ths + 0.34, zs, 0.25 * env)
        parts.append(
            sweep_3d_sculpted_arm(pts_w, hw * 0.48, hw * 0.56, profile="round", ref_normal=(0.0, 0.0, 1.0))
        )

    if add_rivet_collars:
        # Breguet coin-edge fluted brass collars with radial micro-rivet studs at BOTH ends!
        for zc, hh in ((carrier.z0 + 5.5, 11.5), (carrier.z1 - 5.5, 12.0)):
            rx, ry, _ = carrier.radii_and_cx(np.array([zc]))
            rx0, ry0 = float(rx[0]) + 1.0, float(ry[0]) + 1.0
            parts.append(build_oval_ferrule_collar(zc, hh, rx0, ry0, style="cnc_chamfer"))
            # 12 radial brass dome rivets around the collar belly
            for j in range(12):
                a = 2.0 * math.pi * j / 12.0
                parts.append(
                    mf.Manifold.sphere(1.25, circular_segments=10)
                    .translate([rx0 * 1.13 * math.cos(a), ry0 * 1.13 * math.sin(a), zc])
                )
    return batch_union(parts)


# ==============================================================================
# 10. VOLUMETRIC ORGANIC MORPHOGENESIS SDF SKELETON ENGINE (R05 ZBRUSH SMOOTH!)
# ==============================================================================
def build_smax_organic_skeleton(
    curves_with_radii: Sequence[Tuple[np.ndarray, np.ndarray]],
    blend_k: float = 6.5,
    pores_xyzr: Optional[Sequence[Tuple[float, float, float, float]]] = None,
    pore_k: float = 1.8,
    flute_amp: float = 0.45,
    flute_freq: float = 0.45,
    edge_length: float = 1.25,
    taubin_steps: int = 16,
    max_tris: int = 135_000,
) -> mf.Manifold:
    """
    True ZBrush-Smooth Volumetric Organic Weapon Sculpting via `manifold3d.level_set` +
    Inigo Quilez polynomial `smax` smooth-union (`blend_k` mm webbed organic branch crotches!)
    + organic trabecular bone-pore `smin` fenestration + subtle osteo-fluting + Taubin fairing!

    Each item in `curves_with_radii` is `(pts_xyz [M, 3], radii [M])` representing a tapered
    3D bone limb, coral branch, root tendril, or vertebral column segment!
    Zero CAD boolean intersection seams — every fork flows organically like grown bone/coral!
    """
    # Pre-pack tapered 3D capsule segments with tight AABBs for blazing-fast scalar SDF evaluation!
    segs = []
    g_xmin, g_ymin, g_zmin = 1e9, 1e9, 1e9
    g_xmax, g_ymax, g_zmax = -1e9, -1e9, -1e9
    pad = blend_k + 2.5

    for pts, rads in curves_with_radii:
        p = np.asarray(pts, dtype=np.float64)
        r = np.asarray(rads, dtype=np.float64)
        for i in range(len(p) - 1):
            ax, ay, az = float(p[i, 0]), float(p[i, 1]), float(p[i, 2])
            bx, by, bz = float(p[i + 1, 0]), float(p[i + 1, 1]), float(p[i + 1, 2])
            ra, rb = float(r[i]), float(r[i + 1])
            abx, aby, abz = bx - ax, by - ay, bz - az
            ab2 = abx * abx + aby * aby + abz * abz
            inv_ab2 = 1.0 / max(ab2, 1e-12)
            rm = max(ra, rb) + pad
            x0, x1 = min(ax, bx) - rm, max(ax, bx) + rm
            y0, y1 = min(ay, by) - rm, max(ay, by) + rm
            z0, z1 = min(az, bz) - rm, max(az, bz) + rm
            segs.append((ax, ay, az, abx, aby, abz, inv_ab2, ra, rb - ra, x0, x1, y0, y1, z0, z1))
            if x0 < g_xmin: g_xmin = x0
            if x1 > g_xmax: g_xmax = x1
            if y0 < g_ymin: g_ymin = y0
            if y1 > g_ymax: g_ymax = y1
            if z0 < g_zmin: g_zmin = z0
            if z1 > g_zmax: g_zmax = z1

    # Pack pores `(px, py, pz, r_x, r_y, r_z)` -> subtracts smooth elliptical bone fenestrations!
    pores = []
    if pores_xyzr:
        for pr in pores_xyzr:
            if len(pr) == 4:
                px, py, pz, rr = pr
                pores.append((float(px), float(py), float(pz), float(rr), 1.0, 1.0, 1.0))
            else:
                px, py, pz, rx, ry, rz = pr
                rm = max(rx, ry, rz)
                pores.append((float(px), float(py), float(pz), float(rm), rm / max(rx, 0.1), rm / max(ry, 0.1), rm / max(rz, 0.1)))

    # Spatial Z-buckets (slice every 14 mm along Z) so eval_sdf checks only ~6-10 nearby segments!
    z_step = 14.0
    n_zb = max(1, int(math.ceil((g_zmax - g_zmin) / z_step)) + 1)
    buckets: list[list[tuple]] = [[] for _ in range(n_zb)]
    for seg in segs:
        iz0 = max(0, int((seg[13] - g_zmin) / z_step))
        iz1 = min(n_zb - 1, int((seg[14] - g_zmin) / z_step))
        for iz in range(iz0, iz1 + 1):
            buckets[iz].append(seg)
    b_tup = tuple(tuple(b) for b in buckets)
    p_tup = tuple(pores)
    k = float(blend_k)
    inv_k = 1.0 / max(k, 1e-6)
    pk = float(pore_k)
    inv_pk = 1.0 / max(pk, 1e-6)
    fa = float(flute_amp)
    ff = float(flute_freq)

    def eval_sdf(x: float, y: float, z: float) -> float:
        if x < g_xmin or x > g_xmax or y < g_ymin or y > g_ymax or z < g_zmin or z > g_zmax:
            return -10.0
        iz = int((z - g_zmin) / z_step)
        if iz < 0 or iz >= n_zb:
            return -10.0
        b_segs = b_tup[iz]
        if not b_segs:
            return -10.0

        d = -10.0
        for ax, ay, az, abx, aby, abz, inv_ab2, ra, dr, x0, x1, y0, y1, z0, z1 in b_segs:
            if x < x0 or x > x1 or y < y0 or y > y1 or z < z0 or z > z1:
                continue
            px, py, pz = x - ax, y - ay, z - az
            t = (px * abx + py * aby + pz * abz) * inv_ab2
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            dx = px - abx * t
            dy = py - aby * t
            dz = pz - abz * t
            sd = (ra + dr * t) - math.sqrt(dx * dx + dy * dy + dz * dz)
            # Polynomial smax(d, sd, k) in positive-inside convention
            if d <= -9.5:
                d = sd
            else:
                h = 0.5 + 0.5 * (sd - d) * inv_k
                if h <= 0.0:
                    pass
                elif h >= 1.0:
                    d = sd
                else:
                    d = d + (sd - d) * h + k * h * (1.0 - h)

        if d < -2.5:
            return d

        # Subtle organic fibrous osteo-striations along bone surface (breaks smooth Play-Doh look!)
        if fa > 0.0:
            d += fa * math.sin(ff * x + 0.14 * z) * math.cos(ff * 1.15 * y - 0.11 * z)

        # Carve trabecular bone-lace / reef fenestration pores smoothly via smin!
        if p_tup:
            for cx, cy, cz, rm, sx, sy, sz in p_tup:
                dx = (x - cx) * sx
                dy = (y - cy) * sy
                dz = (z - cz) * sz
                # Positive outside pore, negative inside pore -> smooth intersection (`smin`)!
                dp = math.sqrt(dx * dx + dy * dy + dz * dz) - rm
                h = 0.5 + 0.5 * (d - dp) * inv_pk
                if h <= 0.0:
                    pass
                elif h >= 1.0:
                    d = dp
                else:
                    d = d + (dp - d) * h - pk * h * (1.0 - h)
        return d

    return build_organic_sdf_part(
        eval_sdf,
        (g_xmin - 1.5, g_ymin - 1.5, g_zmin - 1.5),
        (g_xmax + 1.5, g_ymax + 1.5, g_zmax + 1.5),
        edge_length=edge_length,
        taubin_steps=taubin_steps,
        max_tris=max_tris,
    )




