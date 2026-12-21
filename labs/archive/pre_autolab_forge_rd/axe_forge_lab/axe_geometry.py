#!/usr/bin/env python3
"""
Programmatic Cosplay Axe CAD Geometry Kernel (`axe_geometry.py`)
================================================================
Zero-Tripo, pure-analytical `manifold3d` + `numpy` + `scipy` + EmberCore SDK weapon
geometry primitives for forging museum-grade cosplay battle axes (`open=0, nm=0, isl=1`).

Coordinate Convention:
  - `+Z` : Pommel bottom (`Z = 0`) -> Grip -> Curved/Straight Haft -> Socket Eye -> Crown/Horn (`Z = L_total`)
  - `±X` : Primary blade sweep (`+X` bit on single-bit axes, `-X` rear poll/spike, OR symmetric `±X` double-bit Labrys)
  - `±Y` : Blade cheek thickness & bilateral front/back sculptural relief depth (centered on `Y = 0`)
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import organic_morphogenesis as om
from cosplaydad.cad.libs import steampunk_clockwork as sp
from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon


# ==============================================================================
# 1. CORE MESH, BOOLEAN & TRANSFORM HELPERS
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
    return m.mirror([1.0, 0.0, 0.0])


def mirror_y(m: mf.Manifold) -> mf.Manifold:
    return m.mirror([0.0, 1.0, 0.0])


def mirror_xy_quad(m: mf.Manifold) -> mf.Manifold:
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


def sample_bezier_2d(p0, p1, p2, p3, n: int = 48) -> np.ndarray:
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
    return cp.build_lofted_solid(list(rings_xyz), cap_ends=cap_ends, closed_loop=closed_loop, name=name)


def revolve_profile_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 72,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    z_offset: float = 0.0,
) -> mf.Manifold:
    poly = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    cs = mf.CrossSection([poly])
    rev = mf.Manifold.revolve(cs, circular_segments=segs)
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        rev = rev.scale([scale_x, scale_y, 1.0])
    if abs(z_offset) > 1e-6:
        rev = rev.translate([0.0, 0.0, z_offset])
    return rev


def make_beveled_xz_cutter(
    poly_xz: Sequence[Tuple[float, float]],
    half_depth_y: float = 30.0,
    bevel_out: float = 1.4,
    bevel_y: float = 2.4,
) -> mf.Manifold:
    """
    Create a symmetric ±Y beveled solid/cutter from a 2D `(x, z)` polygon.
    - For piercing cutters: positive `bevel_out` flares outward so window edges get crisp chamfers!
    - For solid beveled plates/yokes: negative `bevel_out` chamfers outer rims cleanly!
    """
    pts = np.asarray(poly_xz, dtype=np.float64)
    cs = mf.CrossSection([[(float(p[0]), float(p[1])) for p in pts]])
    # Core slab along +Z in cross-section frame, later rotated to ±Y
    hy = float(half_depth_y)
    by = min(float(bevel_y), hy * 0.45)

    if abs(bevel_out) < 1e-4 or by < 0.05:
        m = mf.Manifold.extrude(cs, 2.0 * hy).translate([0.0, 0.0, -hy])
        return m.rotate([90.0, 0.0, 0.0]).mirror([0.0, 1.0, 0.0])

    # Build 4-slice loft along local Z: -hy -> -(hy-by) -> +(hy-by) -> +hy
    c_mid = pts.mean(axis=0)
    # Approximate outward normal of polygon vertices for robust bevel offset
    d_prev = pts - np.roll(pts, 1, axis=0)
    d_next = np.roll(pts, -1, axis=0) - pts
    # Ensure CCW orientation
    area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    if area2 < 0.0:
        pts = pts[::-1]
        d_prev = pts - np.roll(pts, 1, axis=0)
        d_next = np.roll(pts, -1, axis=0) - pts
    e_prev = d_prev / np.maximum(np.linalg.norm(d_prev, axis=1, keepdims=True), 1e-9)
    e_next = d_next / np.maximum(np.linalg.norm(d_next, axis=1, keepdims=True), 1e-9)
    # Right-hand outward normals for CCW polygon
    n_prev = np.column_stack([e_prev[:, 1], -e_prev[:, 0]])
    n_next = np.column_stack([e_next[:, 1], -e_next[:, 0]])
    n_v = n_prev + n_next
    n_len = np.maximum(np.linalg.norm(n_v, axis=1, keepdims=True), 1e-6)
    n_v = n_v / n_len
    # Limit miter expansion on sharp corners
    cos_h = np.maximum(0.42, np.sum(n_v * n_prev, axis=1, keepdims=True))
    miter = np.minimum(1.8, 1.0 / cos_h)
    pts_bev = pts + (bevel_out * miter) * n_v

    # Prevent inversion if negative bevel overshoots center
    if bevel_out < 0.0:
        to_c = c_mid[None, :] - pts
        max_in = 0.72 * np.linalg.norm(to_c, axis=1, keepdims=True)
        step = np.linalg.norm(pts_bev - pts, axis=1, keepdims=True)
        clamp = np.minimum(1.0, max_in / np.maximum(step, 1e-9))
        pts_bev = pts + (pts_bev - pts) * clamp

    r0 = np.column_stack([pts_bev[:, 0], np.full(len(pts), -hy), pts_bev[:, 1]])
    r1 = np.column_stack([pts[:, 0], np.full(len(pts), -(hy - by)), pts[:, 1]])
    r2 = np.column_stack([pts[:, 0], np.full(len(pts), +(hy - by)), pts[:, 1]])
    r3 = np.column_stack([pts_bev[:, 0], np.full(len(pts), +hy), pts_bev[:, 1]])
    return loft_rings_manifold([r0, r1, r2, r3], cap_ends=True, name="beveled_xz")


def orient_xy_relief_to_xz_bilateral(
    flat_xy_solid: mf.Manifold,
    x_center: float,
    z_center: float,
    y_offset: float = 0.0,
    scale_x: float = 1.0,
    scale_z: float = 1.0,
    scale_y: float = 1.0,
    rot_xz_deg: float = 0.0,
    mirror_both_sides: bool = True,
) -> mf.Manifold:
    """Place a flat `(X, Y, +Z_relief)` EmberCore primitive onto the axe's XZ plane pointing along ±Y."""
    m = flat_xy_solid
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_z - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        m = m.scale([scale_x, scale_z, scale_y])
    if abs(rot_xz_deg) > 1e-3:
        m = m.rotate([0.0, 0.0, rot_xz_deg])
    m_neg_y = m.rotate([90.0, 0.0, 0.0]).translate([x_center, -y_offset, z_center])
    if not mirror_both_sides:
        return m_neg_y.mirror([0.0, 1.0, 0.0])
    return batch_union([m_neg_y.mirror([0.0, 1.0, 0.0]), m_neg_y])


# ==============================================================================
# 2. 3D SCULPTED SWEEP ENGINE (BUTTRESSES, RIMS, SCROLLS, TALONS, LANGETS)
# ==============================================================================
def _arm_section_2d(kind: str, n_pts: int = 20) -> np.ndarray:
    if kind == "gothic_keel":
        return np.array([
            [1.00, 0.00], [0.72, 0.42], [0.35, 0.72], [0.00, 1.00],
            [-0.35, 0.72], [-0.72, 0.42], [-1.00, 0.00],
            [-0.72, -0.42], [-0.35, -0.72], [0.00, -1.00],
            [0.35, -0.72], [0.72, -0.42],
        ], dtype=np.float64)
    if kind == "forged_octagonal":
        return np.array([
            [1.00, -0.42], [1.00, 0.42], [0.42, 1.00], [-0.42, 1.00],
            [-1.00, 0.42], [-1.00, -0.42], [-0.42, -1.00], [0.42, -1.00],
        ], dtype=np.float64)
    if kind == "fluted_rib":
        return np.array([
            [1.00, 0.00], [0.82, 0.65], [0.52, 0.92], [0.30, 0.45],
            [0.00, 1.00], [-0.30, 0.45], [-0.52, 0.92], [-0.82, 0.65],
            [-1.00, 0.00], [-0.82, -0.65], [-0.52, -0.92], [-0.30, -0.45],
            [0.00, -1.00], [0.30, -0.45], [0.52, -0.92], [0.82, -0.65],
        ], dtype=np.float64)
    if kind == "blade_fin":
        return np.array([
            [1.00, 0.00], [0.55, 0.42], [0.00, 1.00], [-0.55, 0.42],
            [-1.00, 0.00], [-0.55, -0.42], [0.00, -1.00], [0.55, -0.42],
        ], dtype=np.float64)
    if kind == "cnc_hex":
        return np.array([
            [1.00, 0.00], [0.58, 0.92], [-0.58, 0.92],
            [-1.00, 0.00], [-0.58, -0.92], [0.58, -0.92],
        ], dtype=np.float64)
    if kind == "bone_rib":
        # Organic slightly flattened asymmetrical bone-rib section
        angs = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
        rx = np.cos(angs) * (1.0 + 0.14 * np.cos(2.0 * angs))
        ry = np.sin(angs) * (0.78 + 0.12 * np.sin(3.0 * angs))
        return np.column_stack([rx, ry])
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    return np.column_stack([np.cos(angs), np.sin(angs)])


def sweep_3d_sculpted_arm(
    pts_xyz: np.ndarray,
    half_w: float | np.ndarray,
    half_h: float | np.ndarray,
    profile: str = "gothic_keel",
    ref_normal: Tuple[float, float, float] = (0.0, 1.0, 0.0),
    taper_tip: bool = False,
    taper_both: bool = False,
    closed_loop: bool = False,
    name: str = "arm_sweep",
) -> mf.Manifold:
    """Twist-free parallel-transport 3D sculpted bar sweeper with crisp architectural profiles."""
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    if n < 3:
        return mf.Manifold()

    hw = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hh = np.broadcast_to(np.asarray(half_h, dtype=np.float64), (n,)).copy()

    if (taper_tip or taper_both) and not closed_loop:
        t_end = pts[-1] - pts[-2]
        t_end /= max(float(np.linalg.norm(t_end)), 1e-9)
        ext_len = max(hw[-1], hh[-1]) * 1.2
        ep, ehw, ehh = [], [], []
        for frac in (0.35, 0.68, 0.90, 1.00):
            s = max(0.14, 1.0 - 0.86 * (frac ** 1.35))
            ep.append(pts[-1] + (frac * ext_len) * t_end)
            ehw.append(hw[-1] * s)
            ehh.append(hh[-1] * s)
        pts = np.vstack([pts, ep])
        hw = np.concatenate([hw, ehw])
        hh = np.concatenate([hh, ehh])
        if taper_both:
            t_st = pts[0] - pts[1]
            t_st /= max(float(np.linalg.norm(t_st)), 1e-9)
            ext0 = max(hw[0], hh[0]) * 1.2
            sp_l, shw_l, shh_l = [], [], []
            for frac in (1.00, 0.90, 0.68, 0.35):
                s = max(0.14, 1.0 - 0.86 * (frac ** 1.35))
                sp_l.append(pts[0] + (frac * ext0) * t_st)
                shw_l.append(hw[0] * s)
                shh_l.append(hh[0] * s)
            pts = np.vstack([sp_l, pts])
            hw = np.concatenate([shw_l, hw])
            hh = np.concatenate([shh_l, hh])
        n = len(pts)

    if closed_loop:
        tang = 0.5 * (np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0))
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    ref = np.asarray(ref_normal, dtype=np.float64)
    ref /= max(float(np.linalg.norm(ref)), 1e-12)

    sec = _arm_section_2d(profile)
    rings: list[np.ndarray] = []
    prev_n = None
    for i in range(n):
        t = tang[i]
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
# 3. TRUE 3D POLAR / CURVILINEAR SCULPTED AXE BLADE + ANALYTICAL CHEEK FIELD
# ==============================================================================
class BladeCheekSurface:
    """
    Analytical heightfield `y_cheek(x, z)` captured directly from a sculpted 3D axe blade.
    Enables true surface-conformal projection of EmberCore reliefs, runes, Celtic weaves,
    Kumiko lattices, gothic tracery, gear pockets, and window rim moldings onto curved
    hollow-ground axe cheeks with ZERO floating edges and ZERO buried details!
    """

    def __init__(self, X: np.ndarray, Z: np.ndarray, Y: np.ndarray):
        self.X = np.asarray(X, dtype=np.float64)
        self.Z = np.asarray(Z, dtype=np.float64)
        self.Y = np.asarray(Y, dtype=np.float64)
        pts = np.column_stack([self.X.ravel(), self.Z.ravel()])
        vals = self.Y.ravel()
        self._lin = LinearNDInterpolator(pts, vals)
        self._near = NearestNDInterpolator(pts, vals)

    def eval_y(self, x: np.ndarray | float, z: np.ndarray | float) -> np.ndarray:
        xa = np.asarray(x, dtype=np.float64)
        za = np.asarray(z, dtype=np.float64)
        scalar = xa.ndim == 0 and za.ndim == 0
        q = np.column_stack([np.atleast_1d(xa).ravel(), np.atleast_1d(za).ravel()])
        out = self._lin(q)
        nan_mask = np.isnan(out)
        if np.any(nan_mask):
            out[nan_mask] = self._near(q[nan_mask])
        if scalar:
            return float(out[0])
        return out.reshape(np.broadcast(xa, za).shape)

    def eval_uv_xyz(self, u: float, v: float, y_off: float = 0.0) -> np.ndarray:
        nu, nv = self.X.shape
        fu = np.clip(u, 0.0, 1.0) * (nu - 1)
        fv = np.clip(v, 0.0, 1.0) * (nv - 1)
        iu, iv = min(int(fu), nu - 2), min(int(fv), nv - 2)
        du, dv = fu - iu, fv - iv
        def _bi(arr):
            return (
                (1 - du) * (1 - dv) * arr[iu, iv]
                + du * (1 - dv) * arr[iu + 1, iv]
                + (1 - du) * dv * arr[iu, iv + 1]
                + du * dv * arr[iu + 1, iv + 1]
            )
        return np.array([_bi(self.X), _bi(self.Y) + y_off, _bi(self.Z)], dtype=np.float64)


def _eval_blade_half_thickness(
    u: np.ndarray,
    v: float,
    profile_kind: str,
    root_ht: float,
    cheek_min_ht: float,
    bevel_shoulder_u: float,
    bevel_shoulder_ht: float,
    edge_ht: float,
) -> np.ndarray:
    """
    Evaluate authentic blacksmith 3D cross-section half-thickness `Y(u)` from socket root (`u=0`)
    to convention-safe cutting bit (`u=1`) across 6 sculptural forging profiles!
    """
    su = float(np.clip(bevel_shoulder_u, 0.45, 0.90))
    if profile_kind == "hollow_forged":
        # Thick forged eye cheek -> dramatic concave hollow-ground waist -> proud hardened-bit
        # transition shoulder arris at `u = su` -> crisp convex-tapered cutting bevel to `edge_ht`!
        t1 = np.clip(u / su, 0.0, 1.0)
        # Concave parabolic scoop between root_ht and bevel_shoulder_ht dipping to cheek_min_ht
        base_blend = root_ht * ((1.0 - t1) ** 1.85) + bevel_shoulder_ht * (t1 ** 1.35)
        dip_env = np.sin(math.pi * t1) ** 1.25
        y_in = np.maximum(cheek_min_ht, base_blend - (0.5 * (root_ht + bevel_shoulder_ht) - cheek_min_ht) * dip_env)
        # Subtle crisp forged ridge lip right at the hardened-bit shoulder (`t1 ~ 0.96..1.0`)
        lip = 0.85 * np.exp(-((u - su) / 0.045) ** 2)
        y_in = y_in + lip
        # Cutting bevel (`u > su`): crisp slight-convex forged bit bevel down to convention-safe edge
        t2 = np.clip((u - su) / max(1.0 - su, 1e-4), 0.0, 1.0)
        y_bevel = edge_ht + (bevel_shoulder_ht + 0.85 - edge_ht) * ((1.0 - t2) ** 0.92)
        y = np.where(u <= su, y_in, y_bevel)
    elif profile_kind == "stepped_bevel":
        # Architectural Dwarven / Gothic tiered cheek: thick socket bolster (`u<0.24`), recessed
        # flat framing panel (`0.24..su`) for crisp relief/tracery, stepped shoulder, razor bevel!
        y = np.where(
            u < 0.22,
            root_ht - (root_ht - cheek_min_ht) * ((u / 0.22) ** 1.4),
            np.where(
                u < su - 0.05,
                cheek_min_ht + 0.55 * (u - 0.22) / max(su - 0.27, 0.1),
                np.where(
                    u <= su,
                    cheek_min_ht + 0.55 + (bevel_shoulder_ht - cheek_min_ht - 0.55) * ((u - (su - 0.05)) / 0.05),
                    edge_ht + (bevel_shoulder_ht - edge_ht) * (1.0 - (u - su) / max(1.0 - su, 1e-4)),
                ),
            ),
        )
    elif profile_kind == "lenticular_convex":
        # Smooth apple-seed convex Norse/Elven forging with subtle raised central spine ridge at v=0.5
        spine_boost = 2.4 * math.exp(-((v - 0.50) / 0.22) ** 2) * (1.0 - 0.65 * u)
        y = edge_ht + (root_ht - edge_ht) * ((1.0 - u) ** 0.72) + spine_boost
        t2 = np.clip((u - su) / max(1.0 - su, 1e-4), 0.0, 1.0)
        y = np.where(u > su, edge_ht + (y - edge_ht) * (1.0 - (t2 ** 1.15)), y)
    elif profile_kind == "cnc_split_plate":
        # Hard-surface aerospace CNC faceted cheek with recessed cooling trench at `u in [0.55, 0.72]`
        y = root_ht * (1.0 - 0.36 * u)
        trench = np.exp(-((u - 0.62) / 0.065) ** 2) * (root_ht * 0.34)
        y = np.maximum(cheek_min_ht, y - trench)
        t2 = np.clip((u - su) / max(1.0 - su, 1e-4), 0.0, 1.0)
        y = np.where(u <= su, y, edge_ht + (bevel_shoulder_ht - edge_ht) * (1.0 - t2))
    elif profile_kind == "cleaver_chisel":
        # Heavy brutal upper-spine cleaver dropping sharply into deep hollow-ground cheek & wide bevel!
        spine_w = 1.0 + 0.35 * (v ** 2.2) * (1.0 - 0.55 * u)
        y_raw = root_ht * spine_w * ((1.0 - u) ** 1.25) + cheek_min_ht * 0.55
        t2 = np.clip((u - su) / max(1.0 - su, 1e-4), 0.0, 1.0)
        y = np.where(u <= su, np.maximum(cheek_min_ht, y_raw), edge_ht + (bevel_shoulder_ht - edge_ht) * ((1.0 - t2) ** 1.1))
    elif profile_kind == "ribbed_dragon_wing":
        # Dramatic scalloped membrane cheek with 4 proud radial bone-membrane ribs fanning outward!
        rib_wave = 0.5 * (1.0 + math.cos(2.0 * math.pi * 3.5 * v))
        rib_h = (2.8 * (rib_wave ** 2.6)) * (0.25 + 0.75 * math.sin(math.pi * min(0.95, max(0.05, v))))
        t1 = np.clip(u / su, 0.0, 1.0)
        y_in = np.maximum(cheek_min_ht, root_ht * ((1.0 - t1) ** 1.4) + bevel_shoulder_ht * (t1 ** 1.4) + rib_h * (1.0 - 0.35 * t1))
        t2 = np.clip((u - su) / max(1.0 - su, 1e-4), 0.0, 1.0)
        y = np.where(u <= su, y_in, edge_ht + (bevel_shoulder_ht + 0.35 * rib_h - edge_ht) * (1.0 - t2))
    else:
        y = edge_ht + (root_ht - edge_ht) * (1.0 - u)

    # Smooth convention-safe blunted edge land at very tip (`u >= 0.96`)
    return np.maximum(edge_ht, y)


def build_sculpted_axe_blade(
    root_curve_fn: Callable[[float], Tuple[float, float]],
    edge_curve_fn: Callable[[float], Tuple[float, float]],
    profile_kind: str = "hollow_forged",
    root_ht: float = 15.5,
    cheek_min_ht: float = 5.4,
    bevel_shoulder_u: float = 0.76,
    bevel_shoulder_ht: float = 7.8,
    edge_ht: float = 0.98,
    bow_fn: Optional[Callable[[float, float], Tuple[float, float]]] = None,
    thickness_mod_fn: Optional[Callable[[float, float], float]] = None,
    nu: int = 38,
    nv: int = 64,
    spine_bevel_drop: float = 0.36,
    name: str = "axe_blade",
) -> Tuple[mf.Manifold, BladeCheekSurface]:
    """
    Forge a 100% watertight 3D curvilinear sculpted axe blade (`mf.Manifold`) AND return
    its exact analytical `BladeCheekSurface` heightfield `y_cheek(x, z)`.

    Parameters:
      - `root_curve_fn(v) -> (x, z)`: socket/neck root curve for `v in [0 (lower beard), 1 (upper horn)]`
      - `edge_curve_fn(v) -> (x, z)`: curved cutting bit edge arc for `v in [0, 1]`
      - `bow_fn(u, v) -> (dx, dz)`: optional non-linear belly/hook displacement for sweeping crescent
        beards, concave Danish necks, or curved bardiche arms!
      - `thickness_mod_fn(u, v) -> dy`: optional additive thickness sculpting (e.g., fuller troughs,
        raised medial ribs, forged swells)!
      - `spine_bevel_drop`: bevel taper ratio on the lower beard (`v=0`) and upper spine (`v=1`)
        rims so edges catch raking highlights like real blacksmith work (never boxy slabs!).
    """
    us = np.linspace(0.0, 1.0, nu)
    # Cluster extra resolution near the bevel shoulder for razor-crisp arris catchlights!
    us = np.unique(np.concatenate([
        us,
        np.array([
            max(0.02, bevel_shoulder_u - 0.04),
            max(0.03, bevel_shoulder_u - 0.015),
            bevel_shoulder_u,
            min(0.97, bevel_shoulder_u + 0.02),
            0.96,
            1.0,
        ]),
    ]))
    nu_eff = len(us)
    vs = np.linspace(0.0, 1.0, nv)

    X_grid = np.zeros((nu_eff, nv), dtype=np.float64)
    Z_grid = np.zeros((nu_eff, nv), dtype=np.float64)
    Y_grid = np.zeros((nu_eff, nv), dtype=np.float64)

    for j, v in enumerate(vs):
        xr, zr = root_curve_fn(float(v))
        xe, ze = edge_curve_fn(float(v))
        y_sec = _eval_blade_half_thickness(
            us, float(v), profile_kind,
            root_ht, cheek_min_ht, bevel_shoulder_u, bevel_shoulder_ht, edge_ht,
        )
        for i, u in enumerate(us):
            bx, bz = bow_fn(float(u), float(v)) if bow_fn is not None else (0.0, 0.0)
            X_grid[i, j] = (1.0 - u) * xr + u * xe + bx
            Z_grid[i, j] = (1.0 - u) * zr + u * ze + bz
            dy = thickness_mod_fn(float(u), float(v)) if thickness_mod_fn is not None else 0.0
            Y_grid[i, j] = max(edge_ht * 0.85, y_sec[i] + dy)

    cheek_surface = BladeCheekSurface(X_grid, Z_grid, Y_grid)

    def _ring_for_station(xs: np.ndarray, zs: np.ndarray, ys: np.ndarray) -> np.ndarray:
        """Closed CCW section loop around blade thickness at fixed `v`."""
        # Direction from root to edge for tiny rounded safety edge nose & root back
        dx_e = xs[-1] - xs[-2]
        dz_e = zs[-1] - zs[-2]
        le = max(math.hypot(dx_e, dz_e), 1e-6)
        ux_e, uz_e = dx_e / le, dz_e / le

        dx_r = xs[0] - xs[1]
        dz_r = zs[0] - zs[1]
        lr = max(math.hypot(dx_r, dz_r), 1e-6)
        ux_r, uz_r = dx_r / lr, dz_r / lr

        pts_ring = []
        # Root midpoint (`y=0`)
        pts_ring.append((xs[0] + 0.30 * ux_r, 0.0, zs[0] + 0.30 * uz_r))
        # Front cheek `+Y` from `u=0..1`
        for x, y, z in zip(xs, ys, zs):
            pts_ring.append((float(x), float(y), float(z)))
        # Convention-safe rounded edge crest (`y=0`, pushed out by `0.45 * edge_ht`)
        pts_ring.append((xs[-1] + 0.45 * ys[-1] * ux_e, 0.0, zs[-1] + 0.45 * ys[-1] * uz_e))
        # Back cheek `-Y` from `u=1..0`
        for x, y, z in zip(xs[::-1], -ys[::-1], zs[::-1]):
            pts_ring.append((float(x), float(y), float(z)))
        return np.asarray(pts_ring, dtype=np.float64)

    rings: list[np.ndarray] = []

    # Add 2 crisp chamfered bevel rings at lower beard (`v=0`) so beard rim catches light cleanly!
    dv_bot_x = X_grid[:, 0] - X_grid[:, 1]
    dv_bot_z = Z_grid[:, 0] - Z_grid[:, 1]
    lb = np.maximum(np.hypot(dv_bot_x, dv_bot_z), 1e-6)
    nx_b, nz_b = dv_bot_x / lb, dv_bot_z / lb
    chamf_d = np.minimum(3.2, Y_grid[:, 0] * 0.45)
    rings.append(_ring_for_station(
        X_grid[:, 0] + chamf_d * nx_b,
        Z_grid[:, 0] + chamf_d * nz_b,
        np.maximum(edge_ht * 0.85, Y_grid[:, 0] * spine_bevel_drop),
    ))
    rings.append(_ring_for_station(
        X_grid[:, 0] + 0.45 * chamf_d * nx_b,
        Z_grid[:, 0] + 0.45 * chamf_d * nz_b,
        np.maximum(edge_ht * 0.90, Y_grid[:, 0] * (0.65 + 0.35 * spine_bevel_drop)),
    ))

    for j in range(nv):
        rings.append(_ring_for_station(X_grid[:, j], Z_grid[:, j], Y_grid[:, j]))

    # Add 2 crisp chamfered bevel rings at upper horn/spine (`v=1`)!
    dv_top_x = X_grid[:, -1] - X_grid[:, -2]
    dv_top_z = Z_grid[:, -1] - Z_grid[:, -2]
    lt = np.maximum(np.hypot(dv_top_x, dv_top_z), 1e-6)
    nx_t, nz_t = dv_top_x / lt, dv_top_z / lt
    chamf_t = np.minimum(3.2, Y_grid[:, -1] * 0.45)
    rings.append(_ring_for_station(
        X_grid[:, -1] + 0.45 * chamf_t * nx_t,
        Z_grid[:, -1] + 0.45 * chamf_t * nz_t,
        np.maximum(edge_ht * 0.90, Y_grid[:, -1] * (0.65 + 0.35 * spine_bevel_drop)),
    ))
    rings.append(_ring_for_station(
        X_grid[:, -1] + chamf_t * nx_t,
        Z_grid[:, -1] + chamf_t * nz_t,
        np.maximum(edge_ht * 0.85, Y_grid[:, -1] * spine_bevel_drop),
    ))

    blade = loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)
    return blade, cheek_surface


# ==============================================================================
# 4. SURFACE-CONFORMAL CHEEK RELIEF & PIERCED ARCHITECTURAL WINDOW ENGINE
# ==============================================================================
def conform_xy_relief_to_cheek(
    flat_xy_solid: mf.Manifold,
    cheek: BladeCheekSurface,
    x_center: float,
    z_center: float,
    scale_x: float = 1.0,
    scale_z: float = 1.0,
    scale_y: float = 1.0,
    rot_xz_deg: float = 0.0,
    y_embed: float = -0.85,
    bilateral: bool = True,
) -> mf.Manifold:
    """
    PROJECT ANY FLAT EMBERCORE SDK RELIEF (`(x, y, z_relief >= 0)`) CONFORMALLY ONTO A
    CURVED HOLLOW-GROUND AXE CHEEK `±(y_cheek(x, z) + y_embed + z_relief)`!

    Guarantees uniform proud relief height across concave/convex forged cheeks with
    deep solid rooting (`y_embed < 0`) so ZERO edges ever float or bury!
    """
    if flat_xy_solid is None or flat_xy_solid.is_empty():
        return mf.Manifold()
    mesh = flat_xy_solid.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.uint32)
    if len(verts) == 0 or len(tris) == 0:
        return mf.Manifold()

    vx = verts[:, 0] * scale_x
    vy_loc = verts[:, 1] * scale_z
    vz_rel = verts[:, 2] * scale_y

    if abs(rot_xz_deg) > 1e-4:
        rad = math.radians(rot_xz_deg)
        c, s = math.cos(rad), math.sin(rad)
        rx = vx * c - vy_loc * s
        rz = vx * s + vy_loc * c
        vx, vy_loc = rx, rz

    x_w = x_center + vx
    z_w = z_center + vy_loc
    y_base = cheek.eval_y(x_w, z_w)

    # Map local (x, y, z) -> world (x_w, y_base + y_embed + vz_rel, z_w)
    # Note: determinant of permutation (x, y, z) -> (x, z, y) is -1, so flip tri winding for +Y side!
    new_v = np.column_stack([x_w, y_base + y_embed + vz_rel, z_w]).astype(np.float32)
    tris_pos = tris[:, [0, 2, 1]].copy()
    m_pos = mf.Manifold(mf.Mesh(vert_properties=new_v, tri_verts=tris_pos))
    if m_pos.volume() < 0.0:
        m_pos = mf.Manifold(mf.Mesh(vert_properties=new_v, tri_verts=tris))
    if not bilateral:
        return m_pos
    return batch_union([m_pos, mirror_y(m_pos)])


def sweep_conformal_cheek_rib(
    pts_xz: Sequence[Tuple[float, float]] | np.ndarray,
    cheek: BladeCheekSurface,
    half_w: float | np.ndarray = 2.6,
    half_h: float | np.ndarray = 2.2,
    y_embed: float = 0.20,
    profile: str = "gothic_keel",
    closed_loop: bool = False,
    taper_tip: bool = False,
    taper_both: bool = False,
    bilateral: bool = True,
    name: str = "cheek_rib",
) -> mf.Manifold:
    """Sweep a crisp 3D molding rib conformally across BOTH ±Y faces of a curved hollow-ground axe cheek!"""
    arr = np.asarray(pts_xz, dtype=np.float64)
    ys = cheek.eval_y(arr[:, 0], arr[:, 1]) + y_embed
    pts3 = np.column_stack([arr[:, 0], ys, arr[:, 1]])
    rib = sweep_3d_sculpted_arm(
        pts3, half_w=half_w, half_h=half_h, profile=profile,
        ref_normal=(0.0, 1.0, 0.0), taper_tip=taper_tip, taper_both=taper_both,
        closed_loop=closed_loop, name=name,
    )
    if not bilateral:
        return rib
    return batch_union([rib, mirror_y(rib)])


def build_pierced_cheek_window(
    poly_xz: Sequence[Tuple[float, float]],
    cheek: BladeCheekSurface,
    bevel_out: float = 1.6,
    bevel_y: float = 2.6,
    add_rim_frame: bool = True,
    rim_hw: float = 2.8,
    rim_hh: float = 2.4,
    rim_profile: str = "gothic_keel",
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Create a matched `(cutter, conformal_rim_frame)` pair for architectural pierced axe windows!
    1. Subtract `cutter` from the axe blade to open a crisp beveled light-void aperture.
    2. Union `conformal_rim_frame` on top so the opening is framed by an authentic 3D forged bezel!
    """
    cutter = make_beveled_xz_cutter(poly_xz, half_depth_y=36.0, bevel_out=bevel_out, bevel_y=bevel_y)
    if not add_rim_frame:
        return cutter, mf.Manifold()
    pts = np.asarray(poly_xz, dtype=np.float64)
    # Slightly expand rim polygon outward by ~0.55 * rim_hw so the rim hugs the cut aperture cleanly
    c = pts.mean(axis=0)
    d = pts - c[None, :]
    dn = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    rim_pts = pts + (0.45 * rim_hw) * (d / dn)
    frame = sweep_conformal_cheek_rib(
        rim_pts, cheek, half_w=rim_hw, half_h=rim_hh, y_embed=0.15,
        profile=rim_profile, closed_loop=True, bilateral=True, name="window_rim",
    )
    return cutter, frame


def build_conformal_hammered_dimples(
    cheek: BladeCheekSurface,
    x_range: Tuple[float, float],
    z_range: Tuple[float, float],
    mask_fn: Optional[Callable[[float, float], bool]] = None,
    pitch_mm: float = 9.5,
    dimple_r: float = 4.2,
    depth_mm: float = 1.15,
    seed: int = 42,
) -> mf.Manifold:
    """
    Generate organic jittered hexagonal-lattice forged hammer-peen dimple cutters projected
    conformally onto BOTH curved ±Y cheeks of a battle axe!
    """
    rng = np.random.default_rng(seed)
    cutters: list[mf.Manifold] = []
    dx = pitch_mm
    dz = pitch_mm * 0.866
    zs = np.arange(z_range[0], z_range[1], dz)
    for row_i, z0 in enumerate(zs):
        x_off = 0.5 * dx if (row_i % 2 == 1) else 0.0
        xs = np.arange(x_range[0] + x_off, x_range[1], dx)
        for x0 in xs:
            jx = float(x0 + rng.uniform(-0.24 * dx, 0.24 * dx))
            jz = float(z0 + rng.uniform(-0.24 * dz, 0.24 * dz))
            if mask_fn is not None and not mask_fn(jx, jz):
                continue
            y_surf = float(cheek.eval_y(jx, jz))
            if y_surf < depth_mm + 2.2:
                continue
            r_cur = dimple_r * float(rng.uniform(0.82, 1.16))
            # Shallow lenticular sphere dome pressed cleanly into cheek surface
            r_sph = (r_cur * r_cur + depth_mm * depth_mm) / (2.0 * depth_mm)
            cy = y_surf + r_sph - depth_mm
            sp_c = mf.Manifold.sphere(r_sph, circular_segments=12).translate([jx, cy, jz])
            cutters.append(sp_c)
            cutters.append(mirror_y(sp_c))
    return batch_union(cutters)


def build_chiseled_rune_arc_on_cheek(
    runes: Sequence[str],
    cheek: BladeCheekSurface,
    center_xz: Tuple[float, float],
    radius: float,
    ang_start_deg: float,
    ang_end_deg: float,
    rune_h: float = 15.0,
    stroke_w: float = 2.0,
    depth_mm: float = 1.5,
    raised: bool = False,
) -> mf.Manifold:
    """
    Place crisp Elder Futhark runes (`norse_knotwork.make_elder_futhark_rune_flat`) along
    a graceful curved arc conformally hugging BOTH ±Y cheeks of the axe blade!
    - `raised=False`: returns boolean chisel-cutters to engrave deep V-grooved runes!
    - `raised=True`: returns embossed proud forged bronze runes!
    """
    cx, cz = center_xz
    n = len(runes)
    angs = np.linspace(ang_start_deg, ang_end_deg, n) if n > 1 else [0.5 * (ang_start_deg + ang_end_deg)]
    parts: list[mf.Manifold] = []
    for ch, ang_d in zip(runes, angs):
        rad = math.radians(ang_d)
        px = cx + radius * math.cos(rad)
        pz = cz + radius * math.sin(rad)
        r_flat = nk.make_elder_futhark_rune_flat(
            ch, cx=0.0, cy=0.0,
            height=rune_h, width=rune_h * 0.62,
            half_w=stroke_w * 0.5, z_bot=0.0, z_top=depth_mm + 1.4,
        )
        if r_flat is None or r_flat.is_empty():
            continue
        # Orient rune radially perpendicular to the arc
        rot_deg = ang_d - 90.0
        y_emb = -depth_mm if not raised else -0.65
        m_conf = conform_xy_relief_to_cheek(
            r_flat, cheek, px, pz,
            scale_x=1.0, scale_z=1.0, scale_y=1.0,
            rot_xz_deg=rot_deg, y_embed=y_emb, bilateral=True,
        )
        parts.append(m_conf)
    return batch_union(parts)


# ==============================================================================
# 5. CURVED 3D ERGONOMIC AXE HAFT CARRIER (DARBOUX EMBERCORE COMPATIBLE!)
# ==============================================================================
class AxeHaftCarrier:
    """
    True 3D Curved S-Bend / Fawn's-Foot Ergonomic Axe Haft Carrier `(u_rad, z_mm) -> (x, y, z)`.
    - Supports curved centerlines `curve_x_fn(s)` for authentic Nordic/Elven/Tomahawk ergonomic sweep
      as well as straight architectural/mecha shafts!
    - Drop-in compatible with `celtic_knotwork_weave.sweep_darboux_celtic_ribbon` for wrapping
      EmberCore braided grips, leather cordage, dragon scales, colonnettes, and copper conduits!
    """

    def __init__(
        self,
        z0: float,
        z1: float,
        rx_mid: float = 17.5,
        ry_mid: float = 13.0,
        curve_x_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
        rx_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
        ry_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
        section_power: float = 2.0,  # 2.0 = ergonomic oval, 2.8 = rounded-octagonal squircle
    ):
        self.z0 = float(z0)
        self.z1 = float(z1)
        self.h = max(self.z1 - self.z0, 10.0)
        self.rx_mid = float(rx_mid)
        self.ry_mid = float(ry_mid)
        self.curve_x_fn = curve_x_fn
        self.rx_fn = rx_fn
        self.ry_fn = ry_fn
        self.section_power = float(section_power)

    def radii_and_cx(self, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        zv = np.asarray(z, dtype=np.float64)
        s = np.clip((zv - self.z0) / self.h, 0.0, 1.0)
        rx = self.rx_fn(s) if self.rx_fn is not None else np.full_like(s, self.rx_mid)
        ry = self.ry_fn(s) if self.ry_fn is not None else np.full_like(s, self.ry_mid)
        cx = self.curve_x_fn(s) if self.curve_x_fn is not None else np.zeros_like(s)
        return np.asarray(rx, dtype=np.float64), np.asarray(ry, dtype=np.float64), np.asarray(cx, dtype=np.float64)

    def center_and_tilt_deg(self, z_val: float) -> Tuple[float, float]:
        """Return `(x_center, tilt_deg_around_Y)` at height `z_val` so collars sit flush on curved hafts!"""
        eps = 1.5
        _, _, cx = self.radii_and_cx(np.array([z_val - eps, z_val, z_val + eps]))
        dx_dz = (cx[2] - cx[0]) / (2.0 * eps)
        return float(cx[1]), math.degrees(math.atan2(dx_dz, 1.0))

    def eval_xyz(self, u_rad: np.ndarray, v_z: np.ndarray, z_norm: np.ndarray | float = 0.0) -> np.ndarray:
        u = np.asarray(u_rad, dtype=np.float64)
        z = np.asarray(v_z, dtype=np.float64)
        off = np.broadcast_to(np.asarray(z_norm, dtype=np.float64), u.shape)
        rx, ry, cx = self.radii_and_cx(z)
        cu, su = np.cos(u), np.sin(u)
        if abs(self.section_power - 2.0) > 0.05:
            p = 2.0 / self.section_power
            cu_s = np.sign(cu) * (np.abs(cu) ** p)
            su_s = np.sign(su) * (np.abs(su) ** p)
        else:
            cu_s, su_s = cu, su
        nx = ry * cu
        ny = rx * su
        nl = np.maximum(np.hypot(nx, ny), 1e-12)
        nx /= nl
        ny /= nl
        x = cx + rx * cu_s + off * nx
        y = ry * su_s + off * ny
        return np.column_stack([x, y, z])

    def eval_frame(self, u_rad: np.ndarray, v_z: np.ndarray):
        u = np.asarray(u_rad, dtype=np.float64)
        z = np.asarray(v_z, dtype=np.float64)
        P = self.eval_xyz(u, z, 0.0)
        eps_u = 1e-3
        eps_z = 0.08
        Tu = self.eval_xyz(u + eps_u, z, 0.0) - self.eval_xyz(u - eps_u, z, 0.0)
        Tu /= np.maximum(np.linalg.norm(Tu, axis=1, keepdims=True), 1e-12)
        Tv = self.eval_xyz(u, z + eps_z, 0.0) - self.eval_xyz(u, z - eps_z, 0.0)
        Tv /= np.maximum(np.linalg.norm(Tv, axis=1, keepdims=True), 1e-12)
        N_surf = np.cross(Tu, Tv)
        N_surf /= np.maximum(np.linalg.norm(N_surf, axis=1, keepdims=True), 1e-12)
        return P, Tu, Tv, N_surf

    def build_haft_manifold(
        self,
        n_theta: int = 72,
        n_z: int = 84,
        flute_count: int = 0,
        flute_depth: float = 0.0,
        flute_twist_deg: float = 0.0,
        grip_z_range: Optional[Tuple[float, float]] = None,
        grip_rib_count: int = 0,
        grip_rib_depth: float = 0.0,
        facets: int = 0,
        name: str = "axe_haft",
    ) -> mf.Manifold:
        """
        Loft the watertight 3D ergonomic curved axe haft with optional:
          - `facets > 0` (e.g. `8` for crisp forged octagonal shaft!)
          - longitudinal or spiral flutes along the upper shaft
          - ribbed leather grip cords localized cleanly inside `grip_z_range`!
        """
        nt = facets if facets >= 6 else n_theta
        zs = np.linspace(self.z0, self.z1, n_z)
        ths = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False) + (math.pi / nt if facets >= 6 else 0.0)
        rings: list[np.ndarray] = []
        for z in zs:
            s = (z - self.z0) / self.h
            end_env = min(1.0, s / 0.06) * min(1.0, (1.0 - s) / 0.06)
            off = np.zeros(nt, dtype=np.float64)
            if flute_count > 0 and abs(flute_depth) > 1e-4:
                tw = math.radians(flute_twist_deg) * s
                wave = np.abs(np.sin(0.5 * flute_count * (ths - tw)))
                off += flute_depth * (1.0 - wave ** 0.85) * end_env
            if grip_rib_count > 0 and abs(grip_rib_depth) > 1e-4:
                gz0, gz1 = grip_z_range if grip_z_range is not None else (self.z0 + 0.08 * self.h, self.z0 + 0.45 * self.h)
                if gz0 <= z <= gz1:
                    sg = (z - gz0) / max(gz1 - gz0, 1.0)
                    genv = min(1.0, sg / 0.08) * min(1.0, (1.0 - sg) / 0.08)
                    r_wave = 0.5 * (1.0 - np.cos(2.0 * math.pi * grip_rib_count * sg))
                    off += grip_rib_depth * (r_wave ** 1.55) * genv
            rings.append(self.eval_xyz(ths, np.full(nt, z), off))
        return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_haft_collar(
    haft: AxeHaftCarrier,
    z_mid: float,
    height: float = 16.0,
    radial_pad: float = 2.6,
    style: str = "beaded_molding",
    segs: int = 64,
) -> mf.Manifold:
    """
    Build a precision turned/faceted ferrule collar seated 100% flush & tangent-aligned
    around ANY straight or S-curved `AxeHaftCarrier`!
    """
    rx_a, ry_a, cx_a = haft.radii_and_cx(np.array([z_mid]))
    rx = float(rx_a[0]) + radial_pad
    ry = float(ry_a[0]) + radial_pad
    cx, tilt_deg = haft.center_and_tilt_deg(z_mid)
    hh = 0.5 * height

    if style == "beaded_molding":
        rz = [
            (0.0, -hh), (0.86, -hh), (1.02, -0.78 * hh), (0.94, -0.45 * hh),
            (1.10, 0.0), (0.94, 0.45 * hh), (1.02, 0.78 * hh), (0.86, hh), (0.0, hh),
        ]
    elif style == "gothic_octagonal":
        segs = 8
        rz = [
            (0.0, -hh), (0.88, -hh), (1.08, -0.60 * hh), (0.96, -0.20 * hh),
            (1.14, 0.0), (0.96, 0.20 * hh), (1.08, 0.60 * hh), (0.88, hh), (0.0, hh),
        ]
    elif style == "cnc_clamp":
        segs = 12
        rz = [
            (0.0, -hh), (0.92, -hh), (1.08, -0.82 * hh), (1.08, -0.28 * hh),
            (0.95, -0.22 * hh), (0.95, 0.22 * hh), (1.08, 0.28 * hh),
            (1.08, 0.82 * hh), (0.92, hh), (0.0, hh),
        ]
    elif style == "twisted_rope":
        # Helical twisted rope ring hugging the curved oval haft!
        n_loop = 160
        ts = np.linspace(0.0, 2.0 * math.pi, n_loop, endpoint=False)
        n_tw = 16
        r_strand = max(1.9, height * 0.24)
        parts_r = []
        for phase in (0.0, math.pi):
            rad_mod = r_strand * 0.58 * np.cos(n_tw * ts + phase)
            z_mod = r_strand * 0.68 * np.sin(n_tw * ts + phase)
            pts = np.column_stack([
                (rx + rad_mod) * np.cos(ts),
                (ry + rad_mod) * np.sin(ts),
                z_mod,
            ])
            parts_r.append(sweep_3d_sculpted_arm(pts, r_strand, r_strand, profile="round", ref_normal=(0.0, 0.0, 1.0), closed_loop=True))
        m = batch_union(parts_r)
        return m.rotate([0.0, tilt_deg, 0.0]).translate([cx, 0.0, z_mid])
    else:
        rz = [
            (0.0, -hh), (0.88, -hh), (1.06, -0.5 * hh), (1.06, 0.5 * hh), (0.88, hh), (0.0, hh),
        ]

    m = revolve_profile_rz(rz, segs=segs, scale_x=rx, scale_y=ry)
    if segs == 8:
        m = m.rotate([0.0, 0.0, 22.5])
    return m.rotate([0.0, tilt_deg, 0.0]).translate([cx, 0.0, z_mid])


def build_darboux_haft_wrap(
    haft: AxeHaftCarrier,
    z0: float,
    z1: float,
    n_strands: int = 4,
    turns: float = 1.6,
    ribbon_w: float = 4.6,
    ribbon_h: float = 1.6,
    over_under_amp: float = 0.72,
    y_embed: float = 0.25,
    profile: str = "stitched_brigandine",
) -> mf.Manifold:
    """
    Wrap an authentic EmberCore Darboux over-under interwoven grip plait (`celtic_knotwork_weave`)
    directly around a curved or straight `AxeHaftCarrier`!
    """
    parts: list[mf.Manifold] = []
    n_pts = 150
    zs = np.linspace(z0, z1, n_pts)
    s = np.linspace(0.0, 1.0, n_pts)
    for k in range(n_strands):
        ph = 2.0 * math.pi * k / n_strands
        for sign in (+1.0, -1.0):
            us = ph + sign * 2.0 * math.pi * turns * s
            # Over-under alternation at every crossing (`n_strands * turns` crossings)
            wave = sign * over_under_amp * np.sin(n_strands * 2.0 * math.pi * turns * s)
            env = np.minimum(1.0, s / 0.06) * np.minimum(1.0, (1.0 - s) / 0.06)
            h_arr = y_embed + wave * env
            pts_uvz = np.column_stack([us, zs, h_arr])
            rib = sweep_darboux_celtic_ribbon(
                pts_uvz, haft,
                width_mm=ribbon_w, thk_mm=ribbon_h, profile=profile, closed=False, n_profile=18,
            )
            parts.append(rib)
    return batch_union(parts)


def build_dragon_scale_haft_grip(
    haft: AxeHaftCarrier,
    z0: float,
    z1: float,
    n_rows: int = 16,
    n_cols: int = 10,
    scale_h: float = 10.5,
    scale_t: float = 2.1,
) -> mf.Manifold:
    """Wrap crisp overlapping diamond armor/dragon scales conformally around an `AxeHaftCarrier`!"""
    parts: list[mf.Manifold] = []
    zs = np.linspace(z0 + 4.0, z1 - 4.0, n_rows)
    for r_i, zc in enumerate(zs):
        off_th = (math.pi / n_cols) if (r_i % 2 == 1) else 0.0
        for c_i in range(n_cols):
            th = off_th + 2.0 * math.pi * c_i / n_cols
            P, Tu, Tv, N = haft.eval_frame(np.array([th]), np.array([zc]))
            p0 = P[0]
            tu = Tu[0]
            tv = Tv[0]
            nn = N[0]
            # Scale width based on local circumference
            rx_a, ry_a, _ = haft.radii_and_cx(np.array([zc]))
            circ = math.pi * (float(rx_a[0]) + float(ry_a[0]))
            sw = 0.56 * (circ / n_cols)
            sh = 0.54 * scale_h
            # 3-station diamond loft (base embedded -> crest -> pointed lower tip proud!)
            r_top = np.array([
                p0 + tv * sh - nn * 0.9,
                p0 + tu * sw - nn * 0.4,
                p0 + nn * (scale_t * 0.55),
                p0 - tu * sw - nn * 0.4,
            ])
            r_mid = np.array([
                p0 + tv * (0.2 * sh) + nn * (scale_t * 0.85),
                p0 + tu * (0.85 * sw) + nn * (scale_t * 0.15),
                p0 - tv * (0.25 * sh) + nn * (scale_t * 1.15),
                p0 - tu * (0.85 * sw) + nn * (scale_t * 0.15),
            ])
            r_tip = np.array([
                p0 - tv * sh + nn * (scale_t * 0.55),
                p0 - tv * (0.82 * sh) + tu * (0.22 * sw) + nn * (scale_t * 0.30),
                p0 - tv * (1.08 * sh) + nn * (scale_t * 0.65),
                p0 - tv * (0.82 * sh) - tu * (0.22 * sw) + nn * (scale_t * 0.30),
            ])
            parts.append(loft_rings_manifold([r_top, r_mid, r_tip], cap_ends=True, name="scale"))
    return batch_union(parts)


# ==============================================================================
# 6. FORGED AXE EYE / SOCKET, RIVETED LANGETS & REAR POLL HARDWARE
# ==============================================================================
def build_forged_axe_eye(
    haft: AxeHaftCarrier,
    z_bot: float,
    z_top: float,
    pad_x: float = 9.0,
    pad_y: float = 8.5,
    lugs_height: float = 16.0,
    style: str = "forged_faceted",
) -> mf.Manifold:
    """
    Sculpt an authentic flared forged Axe Eye / Socket wrapping cleanly around the curved
    haft with upper & lower cheek lugs (eyelets), ending "stick-in-a-block" transitions forever!
    """
    n_z = 30
    zs = np.linspace(z_bot, z_top, n_z)
    nt = 12 if style == "forged_faceted" else (8 if style == "gothic_octagonal" else 40)
    ths = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False) + (math.pi / nt if nt <= 12 else 0.0)
    rings: list[np.ndarray] = []
    for z in zs:
        s = (z - z_bot) / max(z_top - z_bot, 1.0)
        # Flared top & bottom socket lips + broad cheek swell across middle
        lip = 1.0 + 0.14 * math.exp(-((s - 0.08) / 0.07) ** 2) + 0.14 * math.exp(-((s - 0.92) / 0.07) ** 2)
        bell = 0.85 + 0.22 * math.sin(math.pi * s)
        rx_h, ry_h, cx_h = haft.radii_and_cx(np.array([z]))
        rx = (float(rx_h[0]) + pad_x * bell) * lip
        ry = (float(ry_h[0]) + pad_y * bell) * lip
        cx = float(cx_h[0])
        ring = np.column_stack([cx + rx * np.cos(ths), ry * np.sin(ths), np.full(nt, z)])
        rings.append(ring)
    eye = loft_rings_manifold(rings, cap_ends=True, name="axe_eye")

    parts = [eye]
    # Classic triangular forged side cheek lugs (eyelets) extending down/up on ±Y faces!
    if lugs_height > 2.0:
        for z_lug, sgn in ((z_bot, -1.0), (z_top, +1.0)):
            rx_h, ry_h, cx_h = haft.radii_and_cx(np.array([z_lug]))
            cx0 = float(cx_h[0])
            ry0 = float(ry_h[0]) + pad_y * 0.86
            lug_pts = sample_bezier_3d(
                [cx0, ry0, z_lug - sgn * 8.0],
                [cx0, ry0 + 1.2, z_lug + sgn * (0.45 * lugs_height)],
                [cx0, ry0 - 0.8, z_lug + sgn * (0.85 * lugs_height)],
                [cx0, ry0 - 3.0, z_lug + sgn * lugs_height],
                n=16,
            )
            hw = np.linspace(11.5, 2.2, 16)
            hh = np.linspace(4.5, 1.4, 16)
            lug = sweep_3d_sculpted_arm(lug_pts, hw, hh, profile="gothic_keel", ref_normal=(0.0, 1.0, 0.0), taper_tip=True)
            parts.extend([lug, mirror_y(lug)])
    return batch_union(parts)


def build_riveted_langets(
    haft: AxeHaftCarrier,
    z_bot: float,
    z_top: float,
    strap_half_w: float = 7.2,
    strap_thick: float = 3.2,
    n_rivets: int = 5,
    on_xy_faces: str = "Y",  # "Y" = front/back cheeks, "X" = spine/belly, "BOTH" = 4-way armored!
    rivet_style: str = "pyramidal",
) -> mf.Manifold:
    """
    Forged protective steel Langets (side-straps) hugging the curved `AxeHaftCarrier`
    down from the axe eye with beveled profiles, spear-point lower terminals, and 3D rivets!
    """
    parts: list[mf.Manifold] = []
    n_st = 36
    zs = np.linspace(z_bot, z_top, n_st)
    angles = []
    if on_xy_faces in ("Y", "BOTH"):
        angles.extend([0.5 * math.pi, 1.5 * math.pi])
    if on_xy_faces in ("X", "BOTH"):
        angles.extend([0.0, math.pi])

    for th in angles:
        pts_surf = haft.eval_xyz(np.full(n_st, th), zs, strap_thick * 0.45)
        s = np.linspace(0.0, 1.0, n_st)
        hw = strap_half_w * (0.55 + 0.45 * np.minimum(1.0, s / 0.14))
        hh = np.full(n_st, strap_thick * 0.65)
        ref_n = (math.cos(th), math.sin(th), 0.0)
        strap = sweep_3d_sculpted_arm(
            pts_surf[::-1], hw[::-1], hh[::-1],
            profile="forged_octagonal", ref_normal=ref_n, taper_tip=True,
        )
        parts.append(strap)

        # Pyramidal forge rivets or hex bolts spaced cleanly along each langet!
        if n_rivets > 0:
            z_rivs = np.linspace(z_bot + 14.0, z_top - 12.0, n_rivets)
            for zr in z_rivs:
                P, _, _, N = haft.eval_frame(np.array([th]), np.array([zr]))
                pr = P[0] + N[0] * (strap_thick * 0.85)
                if rivet_style == "pyramidal":
                    rv = mf.Manifold.cylinder(3.2, 3.2, 0.55, circular_segments=4)
                elif rivet_style == "hex_bolt":
                    rv = mf.Manifold.cylinder(2.6, 3.0, 2.8, circular_segments=6) - mf.Manifold.cylinder(1.5, 1.5, 1.5, circular_segments=6).translate([0.0, 0.0, 1.3])
                else:
                    rv = mf.Manifold.sphere(2.8, circular_segments=12)
                # Orient +Z of rivet along outward normal N[0]
                nx, ny, nz = float(N[0][0]), float(N[0][1]), float(N[0][2])
                az = math.degrees(math.atan2(ny, nx))
                rv = rv.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, az]).translate(pr.tolist())
                parts.append(rv)
    return batch_union(parts)


def build_warhammer_poll(
    x_root: float,
    z_mid: float,
    length_x: float = 52.0,
    neck_r: float = 12.5,
    face_r: float = 20.5,
    segs: int = 8,
    add_impact_bosses: bool = True,
    direction_x: float = -1.0,
) -> mf.Manifold:
    """Faceted octagonal/rectangular Warhammer Counter-Poll protruding along `direction_x` (`-X` default)!"""
    rz = [
        (0.0, 0.0),
        (neck_r * 1.18, 0.0),
        (neck_r * 0.92, length_x * 0.38),
        (face_r * 0.88, length_x * 0.62),
        (face_r * 1.06, length_x * 0.82),
        (face_r * 0.94, length_x * 0.96),
        (face_r * 0.78, length_x),
        (0.0, length_x),
    ]
    poll = revolve_profile_rz(rz, segs=segs, scale_x=1.08, scale_y=0.94)
    if segs == 8:
        poll = poll.rotate([0.0, 0.0, 22.5])
    rot_y = -90.0 if direction_x < 0 else 90.0
    poll = poll.rotate([0.0, rot_y, 0.0]).translate([x_root, 0.0, z_mid])
    parts = [poll]
    if add_impact_bosses:
        # 4 crisp pyramidal armor-breaker teeth on the hammer impact face!
        x_face = x_root + direction_x * (length_x - 1.2)
        for dy in (-6.8, 6.8):
            for dz in (-7.2, 7.2):
                tooth = mf.Manifold.cylinder(6.5, 4.8, 0.8, circular_segments=4).rotate([0.0, 0.0, 45.0])
                tooth = tooth.rotate([0.0, rot_y, 0.0]).translate([x_face, dy, z_mid + dz])
                parts.append(tooth)
    return batch_union(parts)


def build_beak_spike_poll(
    x_root: float,
    z_mid: float,
    length_x: float = 95.0,
    drop_z: float = -22.0,
    base_hw: float = 11.5,
    base_hh: float = 8.5,
    direction_x: float = -1.0,
    profile: str = "gothic_keel",
) -> mf.Manifold:
    """Wicked curved Lucerne / Gothic Crow's-Beak armor-piercing rear spike poll!"""
    s = float(direction_x)
    pts = sample_bezier_3d(
        [x_root - s * 8.0, 0.0, z_mid],
        [x_root + s * (0.38 * length_x), 0.0, z_mid + 4.0],
        [x_root + s * (0.76 * length_x), 0.0, z_mid + 0.35 * drop_z],
        [x_root + s * length_x, 0.0, z_mid + drop_z],
        n=30,
    )
    t = np.linspace(0.0, 1.0, 30)
    hw = base_hw * ((1.0 - 0.88 * (t ** 1.05)) + 0.12 * np.exp(-((t - 0.14) / 0.10) ** 2))
    hh = base_hh * (1.0 - 0.84 * (t ** 1.08))
    return sweep_3d_sculpted_arm(pts, hw, hh, profile=profile, taper_tip=True)


def build_crown_finial(
    x_center: float,
    z_base: float,
    height: float = 68.0,
    base_r: float = 14.0,
    style: str = "gothic_spire",
) -> mf.Manifold:
    """Top axe-head thrusting finial / cathedral steeple / dwarven spike crowning the socket!"""
    if style == "gothic_spire":
        rz = [
            (0.0, 0.0), (base_r * 1.15, 0.0), (base_r * 1.25, height * 0.10),
            (base_r * 0.72, height * 0.22), (base_r * 0.92, height * 0.32),
            (base_r * 0.50, height * 0.58), (base_r * 0.24, height * 0.86),
            (1.1, height), (0.0, height),
        ]
        m = revolve_profile_rz(rz, segs=8, scale_x=1.06, scale_y=0.92).rotate([0.0, 0.0, 22.5])
    elif style == "clockwork_needle":
        rz = [
            (0.0, 0.0), (base_r * 1.10, 0.0), (base_r * 1.25, height * 0.12),
            (base_r * 0.82, height * 0.22), (base_r * 1.10, height * 0.34),
            (base_r * 0.56, height * 0.44), (base_r * 0.64, height * 0.54),
            (base_r * 0.22, height * 0.88), (1.2, height), (0.0, height),
        ]
        m = revolve_profile_rz(rz, segs=48)
    else:
        rz = [
            (0.0, 0.0), (base_r, 0.0), (base_r * 0.86, height * 0.25),
            (base_r * 0.38, height * 0.75), (1.2, height), (0.0, height),
        ]
        m = revolve_profile_rz(rz, segs=6, scale_x=1.12, scale_y=0.88)
    return m.translate([x_center, 0.0, z_base])


# ==============================================================================
# 7. SIGNATURE SCULPTURAL AXE POMMELS & ORGANIC VOLUMETRIC SDF ENGINE
# ==============================================================================
def build_cathedral_spire_pommel(
    x_center: float = 0.0,
    z_top: float = 64.0,
    base_rx: float = 19.5,
    base_ry: float = 15.5,
    openwork: bool = True,
) -> mf.Manifold:
    """Monumental Openwork Gothic Cathedral Reliquary Spire Pommel (pointing downward to Z=0!)."""
    parts: list[mf.Manifold] = []
    collar = revolve_profile_rz(
        [
            (0.0, z_top - 14.0), (15.5, z_top - 14.0), (19.0, z_top - 10.5),
            (17.0, z_top - 7.0), (20.5, z_top - 3.5), (16.5, z_top),
            (14.5, z_top + 6.0), (0.0, z_top + 6.0),
        ],
        segs=8, scale_x=base_rx / 18.0, scale_y=base_ry / 18.0,
    ).rotate([0.0, 0.0, 22.5])
    parts.append(collar)

    spire_h = z_top - 10.0
    if openwork:
        inner_spire = revolve_profile_rz(
            [
                (0.0, 0.0), (1.6, 3.0), (6.5, 16.0), (8.5, 28.0),
                (7.6, spire_h - 3.0), (12.5, spire_h + 2.0), (0.0, spire_h + 2.0),
            ],
            segs=8, scale_x=1.08, scale_y=0.90,
        ).rotate([0.0, 0.0, 22.5])
        parts.append(inner_spire)

        for ang_deg in (0.0, 90.0, 180.0, 270.0):
            ang = math.radians(ang_deg)
            sx, sy = math.cos(ang), math.sin(ang)
            rs = base_rx if abs(sx) > 0.5 else base_ry
            pts = sample_bezier_3d(
                [sx * rs * 1.04, sy * rs * 1.04, z_top - 10.0],
                [sx * rs * 1.22, sy * rs * 1.22, z_top - 26.0],
                [sx * rs * 0.65, sy * rs * 0.65, 16.0],
                [sx * 2.0, sy * 2.0, 2.5],
                n=26,
            )
            parts.append(sweep_3d_sculpted_arm(
                pts, np.linspace(3.8, 1.5, 26), np.linspace(3.4, 1.4, 26),
                profile="gothic_keel", ref_normal=(-sy, sx, 0.0),
            ))
            for u_c, c_sz in ((0.30, 4.4), (0.58, 3.4)):
                p_c = pts[int(u_c * 25)]
                barb = mf.Manifold.cylinder(c_sz * 1.6, c_sz * 0.65, 0.5, circular_segments=6)
                parts.append(barb.rotate([0.0, 132.0, ang_deg]).translate(p_c.tolist()))

        band_z = z_top - 25.0
        for ang_deg in (45.0, 135.0, 225.0, 315.0):
            a0, a1, am = map(math.radians, (ang_deg - 45.0, ang_deg + 45.0, ang_deg))
            p0 = [base_rx * 1.06 * math.cos(a0), base_ry * 1.06 * math.sin(a0), band_z + 3.0]
            p1 = [base_rx * 1.06 * math.cos(a1), base_ry * 1.06 * math.sin(a1), band_z + 3.0]
            pm = [base_rx * 0.94 * math.cos(am), base_ry * 0.94 * math.sin(am), band_z - 6.5]
            parts.append(sweep_3d_sculpted_arm(sample_bezier_3d(p0, [0.5*(p0[0]+pm[0]), 0.5*(p0[1]+pm[1]), band_z + 1.0], pm, pm, 12), 2.3, 2.2, profile="gothic_keel"))
            parts.append(sweep_3d_sculpted_arm(sample_bezier_3d(p1, [0.5*(p1[0]+pm[0]), 0.5*(p1[1]+pm[1]), band_z + 1.0], pm, pm, 12), 2.3, 2.2, profile="gothic_keel"))
    else:
        parts.append(revolve_profile_rz([(0.0, 0.0), (2.2, 4.0), (17.5, 28.0), (19.0, spire_h), (0.0, spire_h)], segs=8))
    parts.append(revolve_profile_rz([(0.0, 0.0), (3.8, 5.0), (2.0, 10.0), (0.0, 10.0)], segs=8))
    return batch_union(parts).translate([x_center, 0.0, 0.0])


def build_trilobe_viking_pommel(
    x_center: float = 0.0,
    z_top: float = 46.0,
    width_x: float = 68.0,
    thick_y: float = 26.0,
    tilt_deg: float = 0.0,
) -> mf.Manifold:
    """Bi-Axial Faceted Petersen-Style Viking 5-Lobe Pommel with forged silver wire dividers!"""
    parts: list[mf.Manifold] = []
    pts_bar = sample_bezier_3d(
        [-0.50 * width_x, 0.0, z_top - 5.0],
        [-0.22 * width_x, 0.0, z_top - 10.5],
        [+0.22 * width_x, 0.0, z_top - 10.5],
        [+0.50 * width_x, 0.0, z_top - 5.0],
        n=32,
    )
    us = np.linspace(-1.0, 1.0, 32)
    parts.append(sweep_3d_sculpted_arm(pts_bar, 5.6 * (1.0 - 0.18 * us**2), (0.50 * thick_y) * (1.0 - 0.24 * us**2), profile="forged_octagonal"))

    def _lobe(xc: float, wl: float, hl: float, ty: float, za: float, tilt: float = 0.0) -> mf.Manifold:
        hw, hy = 0.5 * wl, 0.5 * ty
        r0 = np.array([[+hw, 0.0, 0.0], [+0.75*hw, +hy, 0.0], [-0.75*hw, +hy, 0.0], [-hw, 0.0, 0.0], [-0.75*hw, -hy, 0.0], [+0.75*hw, -hy, 0.0]])
        r1 = np.array([[+0.92*hw, 0.0, -0.58*hl], [+0.66*hw, +0.86*hy, -0.58*hl], [-0.66*hw, +0.86*hy, -0.58*hl], [-0.92*hw, 0.0, -0.58*hl], [-0.66*hw, -0.86*hy, -0.58*hl], [+0.66*hw, -0.86*hy, -0.58*hl]])
        r2 = np.array([[+0.38*hw, 0.0, -hl], [+0.24*hw, +0.34*hy, -hl], [-0.24*hw, +0.34*hy, -hl], [-0.38*hw, 0.0, -hl], [-0.24*hw, -0.34*hy, -hl], [+0.24*hw, -0.34*hy, -hl]])
        m = loft_rings_manifold([r2, r1, r0], cap_ends=True, name="vik_lobe")
        if abs(tilt) > 0.1:
            m = m.rotate([0.0, tilt, 0.0])
        return m.translate([xc, 0.0, za])

    parts.append(_lobe(0.0, 24.5, z_top - 8.5, thick_y * 1.02, z_top - 8.5, 0.0))
    lm = _lobe(17.5, 17.0, (z_top - 10.0) * 0.78, thick_y * 0.90, z_top - 8.0, 8.0)
    lo = _lobe(27.5, 12.0, (z_top - 11.0) * 0.56, thick_y * 0.76, z_top - 7.0, 16.0)
    parts.extend([lm, mirror_x(lm), lo, mirror_x(lo)])

    for x_sep, h_sep in ((10.8, (z_top - 10.0) * 0.74), (23.2, (z_top - 11.0) * 0.52)):
        pts_w = sample_bezier_3d([x_sep, -0.46*thick_y, z_top - 8.5], [x_sep + 0.8, 0.0, z_top - 8.5 - h_sep*0.95], [x_sep + 0.8, 0.0, z_top - 8.5 - h_sep*0.95], [x_sep, +0.46*thick_y, z_top - 8.5], 18)
        w = sweep_3d_sculpted_arm(pts_w, 1.65, 1.65, profile="round", ref_normal=(1.0, 0.0, 0.0))
        parts.extend([w, mirror_x(w)])

    neck = revolve_profile_rz([(0.0, z_top - 10.0), (19.0, z_top - 10.0), (18.0, z_top - 2.0), (17.0, z_top + 6.0), (0.0, z_top + 6.0)], segs=48, scale_x=1.18, scale_y=0.78)
    parts.append(neck)
    m = batch_union(parts)
    if abs(tilt_deg) > 0.1:
        m = m.translate([0.0, 0.0, -z_top]).rotate([0.0, tilt_deg, 0.0]).translate([0.0, 0.0, z_top])
    return m.translate([x_center, 0.0, 0.0])


def build_armillary_sphere_pommel(
    x_center: float = 0.0,
    z_center: float = 30.0,
    outer_r: float = 24.0,
    z_neck_top: float = 64.0,
) -> mf.Manifold:
    """True 3D Openwork Armillary Sphere / Gyroscope Clockwork Pommel!"""
    parts: list[mf.Manifold] = []
    def _ring(r_mid: float, hw: float, hh: float, segs: int = 56) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        pts = np.column_stack([r_mid * np.cos(ths), np.zeros(segs), r_mid * np.sin(ths)])
        return sweep_3d_sculpted_arm(pts, hw, hh, profile="forged_octagonal", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    r_out = _ring(outer_r, 3.0, 2.8, 60)
    r_m1 = _ring(outer_r - 2.6, 2.4, 2.2, 52).rotate([0.0, 0.0, 56.0])
    r_m2 = _ring(outer_r - 2.6, 2.4, 2.2, 52).rotate([0.0, 0.0, -56.0])
    r_eq = _ring(outer_r - 4.2, 2.4, 2.1, 52).rotate([90.0, 0.0, 0.0]).rotate([18.0, -14.0, 0.0])
    orb = mf.Manifold.sphere(outer_r * 0.44, circular_segments=28)
    spindle = mf.Manifold.cylinder(outer_r * 2.15, 2.8, 2.8, circular_segments=20).translate([0.0, 0.0, -outer_r * 1.05])
    parts.append(batch_union([r_out, r_m1, r_m2, r_eq, orb, spindle]).translate([0.0, 0.0, z_center]))

    z_fin = z_center - outer_r + 3.0
    parts.append(revolve_profile_rz([(0.0, 0.0), (2.2, 2.5), (5.5, 6.0), (3.0, 9.5), (6.5, z_fin - 1.5), (7.8, z_fin + 2.0), (0.0, z_fin + 2.0)], segs=32))
    z_nb = z_center + outer_r - 4.0
    parts.append(revolve_profile_rz([
        (0.0, z_nb), (9.0, z_nb), (11.5, z_nb + 3.5), (9.2, z_nb + 6.5),
        (14.0, z_neck_top - 7.5), (17.5, z_neck_top - 4.0), (16.0, z_neck_top + 4.0), (0.0, z_neck_top + 4.0),
    ], segs=48))
    return batch_union(parts).translate([x_center, 0.0, 0.0])


def build_organic_sdf_part(
    sdf_fn: Callable[[float, float, float], float],
    bounds_min: Tuple[float, float, float],
    bounds_max: Tuple[float, float, float],
    edge_length: float = 1.45,
    taubin_steps: int = 12,
    max_tris: int = 135_000,
) -> mf.Manifold:
    """
    Evaluate a 3D positive-inside SDF (`> 0` solid, `< 0` air) with `manifold3d.level_set`
    BCC marching tetrahedra + PyMeshLab volume-preserving Taubin fairing!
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
    comps = raw.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        raw = comps[0]
    if taubin_steps > 0:
        return om.taubin_fair_and_limit_tris(raw, taubin_steps=taubin_steps, max_tris=max_tris)
    return raw


def build_smax_organic_skeleton(
    capsules: Sequence[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float]],
    spheres: Sequence[Tuple[Tuple[float, float, float], float]] = (),
    neg_spheres: Sequence[Tuple[Tuple[float, float, float], float]] = (),
    k_blend: float = 5.5,
    edge_length: float = 1.65,
    taubin_steps: int = 12,
    max_tris: int = 130_000,
    pad_mm: float = 4.0,
    ridge_amp: float = 0.0,
    ridge_freq: float = 0.20,
) -> mf.Manifold:
    """
    Blazing-fast Z-bucketed & per-segment AABB-pruned smooth-union (`smax`) of tapered 3D
    bone/tendon/coral capsules & spheres evaluated via BCC `level_set` + PyMeshLab Taubin fairing!
    Runs in ~1-3 seconds (50x faster than unpruned NumPy scalar callbacks!).
    """
    kb = float(k_blend)
    inv_k = 1.0 / max(kb, 1e-6)
    seg_pad = kb + 2.5

    segs = []
    g_xmin, g_ymin, g_zmin = 1e9, 1e9, 1e9
    g_xmax, g_ymax, g_zmax = -1e9, -1e9, -1e9

    for p0, p1, r0, r1 in capsules:
        ax, ay, az = float(p0[0]), float(p0[1]), float(p0[2])
        bx, by, bz = float(p1[0]), float(p1[1]), float(p1[2])
        ra, rb = float(r0), float(r1)
        abx, aby, abz = bx - ax, by - ay, bz - az
        inv_ab2 = 1.0 / max(abx * abx + aby * aby + abz * abz, 1e-12)
        rm = max(ra, rb) + seg_pad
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

    sph_list = []
    for c, r in spheres:
        sx, sy, sz, sr = float(c[0]), float(c[1]), float(c[2]), float(r)
        rm = sr + seg_pad
        sph_list.append((sx, sy, sz, sr, sx - rm, sx + rm, sy - rm, sy + rm, sz - rm, sz + rm))
        if sx - rm < g_xmin: g_xmin = sx - rm
        if sx + rm > g_xmax: g_xmax = sx + rm
        if sy - rm < g_ymin: g_ymin = sy - rm
        if sy + rm > g_ymax: g_ymax = sy + rm
        if sz - rm < g_zmin: g_zmin = sz - rm
        if sz + rm > g_zmax: g_zmax = sz + rm

    ns_list = tuple((float(c[0]), float(c[1]), float(c[2]), float(r)) for c, r in neg_spheres)

    z_step = 16.0
    n_zb = max(1, int(math.ceil((g_zmax - g_zmin) / z_step)) + 1)
    buckets: list[list[tuple]] = [[] for _ in range(n_zb)]
    for seg in segs:
        iz0 = max(0, int((seg[13] - g_zmin) / z_step))
        iz1 = min(n_zb - 1, int((seg[14] - g_zmin) / z_step))
        for iz in range(iz0, iz1 + 1):
            buckets[iz].append(seg)
    b_tup = tuple(tuple(b) for b in buckets)
    sph_tup = tuple(sph_list)
    ra_f = float(ridge_amp)
    rf_f = float(ridge_freq)
    nk_b = kb * 0.55
    inv_nk = 1.0 / max(nk_b, 1e-6)

    def sdf(x: float, y: float, z: float) -> float:
        if x < g_xmin or x > g_xmax or y < g_ymin or y > g_ymax or z < g_zmin or z > g_zmax:
            return -10.0
        iz = int((z - g_zmin) / z_step)
        if iz < 0 or iz >= n_zb:
            return -10.0
        b_segs = b_tup[iz]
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
            if d <= -9.5:
                d = sd
            else:
                h = 0.5 + 0.5 * (sd - d) * inv_k
                if h >= 1.0:
                    d = sd
                elif h > 0.0:
                    d = d + (sd - d) * h + kb * h * (1.0 - h)

        if sph_tup:
            for sx, sy, sz, sr, x0, x1, y0, y1, z0, z1 in sph_tup:
                if x < x0 or x > x1 or y < y0 or y > y1 or z < z0 or z > z1:
                    continue
                sd = sr - math.sqrt((x - sx) * (x - sx) + (y - sy) * (y - sy) + (z - sz) * (z - sz))
                if d <= -9.5:
                    d = sd
                else:
                    h = 0.5 + 0.5 * (sd - d) * inv_k
                    if h >= 1.0:
                        d = sd
                    elif h > 0.0:
                        d = d + (sd - d) * h + kb * h * (1.0 - h)

        if d < -2.5:
            return d
        if ra_f > 1e-4:
            d += ra_f * math.sin(rf_f * z + 0.09 * x) * math.cos(rf_f * 0.7 * y)
        if ns_list:
            for nx, ny, nz, nr in ns_list:
                dp = math.sqrt((x - nx) * (x - nx) + (y - ny) * (y - ny) + (z - nz) * (z - nz)) - nr
                h = 0.5 + 0.5 * (d - dp) * inv_nk
                if h >= 1.0:
                    d = dp
                elif h > 0.0:
                    d = d + (dp - d) * h - nk_b * h * (1.0 - h)
        return d

    return build_organic_sdf_part(
        sdf,
        (g_xmin - pad_mm, g_ymin - pad_mm, g_zmin - pad_mm),
        (g_xmax + pad_mm, g_ymax + pad_mm, g_zmax + pad_mm),
        edge_length=edge_length,
        taubin_steps=taubin_steps,
        max_tris=max_tris,
    )


def build_involute_gear_xz(
    x_center: float,
    z_center: float,
    y_center: float,
    n_teeth: int = 16,
    module_mm: float = 1.85,
    thickness_y: float = 6.5,
    n_spokes: int = 5,
    bore_r: float = 3.2,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    """Crisp involute spur gear (`steampunk_clockwork`) oriented 100% circularly on the axe's XZ plane!"""
    g = sp.make_involute_spur_gear_flat(
        cx=0.0,
        cy=0.0,
        module=module_mm,
        n_teeth=n_teeth,
        z_bot=-0.5 * thickness_y,
        z_top=+0.5 * thickness_y,
        n_spokes=n_spokes,
        hub_r=max(bore_r + 1.2, 3.2),
        hub_z_extra=0.8,
        phase_rad=math.radians(rot_deg),
        chamfer=0.35,
        pivot_bore_r=bore_r,
        x_comp=1.0,
    )
    return g.rotate([90.0, 0.0, 0.0]).translate([x_center, y_center, z_center])
