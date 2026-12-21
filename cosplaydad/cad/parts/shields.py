#!/usr/bin/env python3
"""
Reusable Programmatic Cosplay Shield CAD Foundry SDK (`cosplaydad.cad.parts.shields`)
=====================================================================================
AutoLab V4 — Zero-Tripo, pure-analytical `manifold3d` + `numpy` museum-grade shield
engineering module providing:

1. **Right-Handed Doubly-Curved Shield Surface (`ShieldDomeSurface`)**:
   - Coordinate frame matches `cosplaydad.cad.render`:
     `±X` = width, `±Z` = height (grounded at `Z=0` on export),
     `-Y` = outward convex front dome, `+Y` = rear concave forearm side.
   - `P(u, v, h) = S(u, v) + h * N_out(u, v)` with `N_out = normalize(Tu × Tv)` -> `-Y` (`det(J) = +1`).

2. **Reusable Shield Chassis LEGO Parts**:
   - `outline_dwarven_heater`, `outline_gothic_kite`, `outline_round`
   - `lego_shield_dome_shell` (zero-banding isotropic curved grid intersected w/ beveled hull)
   - `lego_shield_riveted_rim_band` (stepped chamfered rim + dome rivets + optional staple clamps)
   - `lego_shield_umbo_boss` (`"viking_fluted"`, `"dwarven_octagonal"`, `"gothic_rose"`)
   - `lego_shield_rear_forearm_straps` (`"forearm_straps"` & `"center_grip"` + Foundry Maker's Mark)

3. **Curved-Surface Ornament Projection Primitives** (projected seamlessly onto doubly-curved domes):
   - `project_knotwork_panel_on_dome` (curved Lissajous plait OR angular 45° Dwarven diamond fretwork)
   - `project_knotwork_ring_on_dome` & `project_knotwork_border_on_dome` (closed over-under braided loops)
   - `project_filigree_on_dome` (tapered Bezier scrollwork, buttress ribs, arches)
   - `project_gothic_arcade_on_dome` & `project_gothic_crocket_course_on_dome`
   - `project_hammered_peen_plate_on_dome` (analytical Voronoi forged strike bowls — zero voxel smoothing!)
   - `project_oak_planks_on_dome` (non-periodic oak fissures, knots & V-seam plank joints)
   - `project_corner_dome_rivets_on_dome` (collar dome, faceted octagon, pyramid, hex-bolt)
   - `project_runic_band_on_dome` (Elder Futhark V-groove engraving cutters or raised runes)
   - `project_heraldic_fleur_on_dome`, `project_dwarven_anvil_crest_on_dome`,
     `project_rose_medallion_on_dome`, `project_norse_cross_straps_on_dome`
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad import maker_mark as mm_mod


# ==============================================================================
# 1. CORE BOOLEAN, GEOMETRY & POLYGON UTILITIES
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


def mirror_z(m: mf.Manifold, z_pivot: float = 0.0) -> mf.Manifold:
    return m.translate([0.0, 0.0, -z_pivot]).mirror([0.0, 0.0, 1.0]).translate([0.0, 0.0, z_pivot])


def sample_bezier_2d(p0, p1, p2, p3, n: int = 28) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0, dtype=np.float64)
        + 3.0 * (omt ** 2) * t * np.asarray(p1, dtype=np.float64)
        + 3.0 * omt * (t ** 2) * np.asarray(p2, dtype=np.float64)
        + (t ** 3) * np.asarray(p3, dtype=np.float64)
    )


def ensure_ccw_2d(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    if len(arr) < 3:
        return [(float(p[0]), float(p[1])) for p in pts]
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area2 < 0.0:
        arr = arr[::-1]
    return [(float(p[0]), float(p[1])) for p in arr]


def resample_closed_polygon(pts: Sequence[Tuple[float, float]], max_step: float = 8.0) -> np.ndarray:
    p = np.asarray(ensure_ccw_2d(pts), dtype=np.float64)
    out = []
    n = len(p)
    for i in range(n):
        a = p[i]
        b = p[(i + 1) % n]
        dist = float(np.linalg.norm(b - a))
        steps = max(1, int(math.ceil(dist / max(max_step, 1.0))))
        for s in range(steps):
            t = s / steps
            out.append(a * (1.0 - t) + b * t)
    return np.asarray(out, dtype=np.float64)


def resample_polyline(pts: np.ndarray, n_out: int, closed: bool = False) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    if closed:
        arr = np.vstack([arr, arr[0:1]])
    d = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(d)])
    tot = max(float(cum[-1]), 1e-6)
    s_new = np.linspace(0.0, tot, n_out, endpoint=not closed)
    return np.column_stack([np.interp(s_new, cum, arr[:, 0]), np.interp(s_new, cum, arr[:, 1])])


def sample_perimeter_points(
    outline_uv: Sequence[Tuple[float, float]],
    n_pts: int,
    inset_mm: float = 0.0,
    phase_frac: float = 0.0,
) -> List[Tuple[float, float]]:
    """Sample `n_pts` evenly spaced points along an inset closed outline."""
    cs = mf.CrossSection([ensure_ccw_2d(outline_uv)])
    if abs(inset_mm) > 0.05:
        cs = cs.offset(-float(inset_mm), mf.JoinType.Miter)
    polys = cs.to_polygons()
    if not polys:
        return []
    # Choose largest outer loop
    poly = max(polys, key=lambda pl: len(pl))
    pts = resample_closed_polygon(poly, max_step=5.0)
    diffs = np.roll(pts, -1, axis=0) - pts
    lens = np.linalg.norm(diffs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    perim = float(cum[-1])
    out: List[Tuple[float, float]] = []
    for k in range(n_pts):
        s = ((k / max(1, n_pts)) + phase_frac) % 1.0 * perim
        idx = int(np.searchsorted(cum, s, side="right") - 1) % len(pts)
        nxt = (idx + 1) % len(pts)
        seg = max(float(lens[idx]), 1e-9)
        t = np.clip((s - cum[idx]) / seg, 0.0, 1.0)
        p = pts[idx] * (1.0 - t) + pts[nxt] * t
        out.append((float(p[0]), float(p[1])))
    return out


def loft_rings_manifold(
    rings_xyz: Sequence[np.ndarray],
    cap_ends: bool = True,
    closed_loop: bool = False,
    name: str = "shield_loft",
) -> mf.Manifold:
    return cp.build_lofted_solid(list(rings_xyz), cap_ends=cap_ends, closed_loop=closed_loop, name=name)


def revolve_profile_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 64,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> mf.Manifold:
    poly = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    cs = mf.CrossSection([poly])
    rev = mf.Manifold.revolve(cs, circular_segments=segs)
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        rev = rev.scale([scale_x, scale_y, 1.0])
    return rev


def _sweep_section_2d(profile: str) -> np.ndarray:
    """Unit CCW cross-section `(b, n)` where `+n` is outward front relief."""
    if profile == "gothic_keel":
        return np.array([
            (0.0, 1.18), (-0.38, 0.68), (-0.92, 0.22), (-1.0, -0.35),
            (-0.82, -0.95), (0.82, -0.95), (1.0, -0.35), (0.92, 0.22), (0.38, 0.68),
        ], dtype=np.float64)
    if profile == "double_grooved":
        return np.array([
            (0.0, 0.50), (-0.28, 0.55), (-0.52, 1.00), (-0.88, 0.96), (-1.0, 0.32),
            (-0.96, -0.95), (0.96, -0.95), (1.0, 0.32), (0.88, 0.96), (0.52, 1.00), (0.28, 0.55),
        ], dtype=np.float64)
    if profile == "single_chased_channel":
        return np.array([
            (0.0, 0.68), (-0.24, 0.72), (-0.42, 1.00), (-0.76, 1.00),
            (-1.00, 0.36), (-1.00, -0.98), (1.00, -0.98), (1.00, 0.36),
            (0.76, 1.00), (0.42, 1.00), (0.24, 0.72),
        ], dtype=np.float64)
    if profile == "beveled_bar":
        return np.array([
            (0.68, 1.00), (-0.68, 1.00), (-1.00, 0.38), (-1.00, -0.98),
            (1.00, -0.98), (1.00, 0.38),
        ], dtype=np.float64)
    if profile == "cnc_chamfer":
        return np.array([
            (0.62, 1.0), (-0.62, 1.0), (-1.0, 0.45), (-1.0, -0.68),
            (-0.70, -1.0), (0.70, -1.0), (1.0, -0.68), (1.0, 0.45),
        ], dtype=np.float64)
    ths = np.linspace(0.0, 2.0 * math.pi, 14, endpoint=False)
    return np.column_stack([np.cos(ths), np.sin(ths)])


# ==============================================================================
# 2. SHIELD SILHOUETTE CONTOUR GENERATORS (HEATER, KITE, ROUND)
# ==============================================================================
def outline_round(radius: float = 300.0, segs: int = 128) -> List[Tuple[float, float]]:
    ths = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    return [(radius * math.cos(t), radius * math.sin(t)) for t in ths]


def outline_dwarven_heater(
    half_w: float = 265.0,
    top_h: float = 310.0,
    bot_h: float = 365.0,
    crown_lift: float = 16.0,
    corner_r: float = 22.0,
    belly_bulge: float = 1.02,
    shoulder_v: float = 180.0,
    n_side: int = 44,
    n_top: int = 24,
) -> List[Tuple[float, float]]:
    """
    Classic flat-topped, broad-shouldered Dwarven Heater Shield with a subtle forged
    brow arch, chamfered/rounded strong upper shoulder corners, and confident convex
    flanks tapering down to a reinforced sharp lower tip.
    """
    top_r = sample_bezier_2d(
        [0.0, top_h + crown_lift],
        [half_w * 0.42, top_h + crown_lift * 0.72],
        [half_w - corner_r * 1.4, top_h + 2.0],
        [half_w - corner_r * 0.55, top_h - corner_r * 0.10],
        n=n_top,
    )
    corner_seg = sample_bezier_2d(
        [half_w - corner_r * 0.55, top_h - corner_r * 0.10],
        [half_w + 1.0, top_h - corner_r * 0.28],
        [half_w * 1.005, top_h - corner_r * 1.15],
        [half_w, shoulder_v],
        n=12,
    )
    side_r = sample_bezier_2d(
        [half_w, shoulder_v],
        [half_w * belly_bulge, -20.0],
        [half_w * 0.72, -bot_h * 0.62],
        [0.0, -bot_h],
        n=n_side,
    )
    right = np.vstack([top_r[:-1], corner_seg[:-1], side_r])
    left = right[-2:0:-1].copy()
    left[:, 0] *= -1.0
    return ensure_ccw_2d(np.vstack([right, left]).tolist())


def outline_gothic_kite(
    half_w: float = 222.0,
    top_h: float = 268.0,
    bot_h: float = 435.0,
    crown_peak: float = 52.0,
    shoulder_z: float = 175.0,
    waist_bulge: float = 1.03,
    n_side: int = 48,
    n_top: int = 28,
) -> List[Tuple[float, float]]:
    """
    Tall graceful medieval Gothic Cathedral Kite Shield with peaked ogival arch crown,
    crisp shoulders, and sweeping tapered flanks meeting at a slender pointed lower tip.
    """
    c_r = sample_bezier_2d(
        [0.0, top_h + crown_peak],
        [half_w * 0.36, top_h + crown_peak * 0.62],
        [half_w * 0.96, top_h * 0.96],
        [half_w, shoulder_z],
        n=n_top,
    )
    s_r = sample_bezier_2d(
        [half_w, shoulder_z],
        [half_w * waist_bulge, shoulder_z * 0.08],
        [half_w * 0.60, -bot_h * 0.60],
        [0.0, -bot_h],
        n=n_side,
    )
    right = np.vstack([c_r[:-1], s_r])
    left = right[-2:0:-1].copy()
    left[:, 0] *= -1.0
    return ensure_ccw_2d(np.vstack([right, left]).tolist())


# ==============================================================================
# 3. RIGHT-HANDED DOUBLY-CURVED SHIELD DOME SURFACE
# ==============================================================================
class ShieldDomeSurface:
    """
    Analytical doubly-curved 3D shield dome `S(u, v) = (u, y_front(u, v), v)`:
      - `dome_x`, `dome_z`: compound convex bow depth (mm) across X and Z
      - `dome_power`: 2.0 = classic paraboloid, 1.55 = fuller historic dish, 2.3 = flatter crown
      - `keel_depth`: central knightly vertical spine keel protruding toward `-Y`
    """

    def __init__(
        self,
        rx: float = 260.0,
        rz: float = 340.0,
        dome_x: float = 42.0,
        dome_z: float = 18.0,
        dome_power: float = 2.0,
        keel_depth: float = 0.0,
        keel_softness: float = 14.0,
        v_center: float = 0.0,
        radial_dome: bool = False,
        custom_y_fn: Optional[Callable[[np.ndarray, np.ndarray], np.ndarray]] = None,
    ) -> None:
        self.rx = float(max(rx, 10.0))
        self.rz = float(max(rz, 10.0))
        self.dome_x = float(dome_x)
        self.dome_z = float(dome_z)
        self.dome_power = float(max(dome_power, 1.1))
        self.keel_depth = float(keel_depth)
        self.keel_softness = float(max(keel_softness, 2.0))
        self.v_center = float(v_center)
        self.radial_dome = bool(radial_dome)
        self.custom_y_fn = custom_y_fn

    def eval_y(self, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        if self.custom_y_fn is not None:
            return np.asarray(self.custom_y_fn(u_a, v_a), dtype=np.float64)
        un = np.abs(u_a) / self.rx
        vn = np.abs(v_a - self.v_center) / self.rz
        if self.radial_dome:
            # True spherical/elliptic dish: entire circular rim (un^2 + vn^2 = 1) sits flush on y = 0!
            r2 = np.clip(1.0 - un * un - vn * vn, 0.0, 1.0)
            y = -self.dome_x * (r2 ** (0.5 * self.dome_power))
        else:
            # Compound armor shield bow: strong lateral wrap (dome_x) + subtle vertical bow (dome_z)
            y = -self.dome_x * (1.0 - un ** self.dome_power) - self.dome_z * (1.0 - vn ** self.dome_power)
        if abs(self.keel_depth) > 1e-6:
            r_abs = np.sqrt(u_a * u_a + self.keel_softness * self.keel_softness) - self.keel_softness
            keel_t = np.clip(1.0 - r_abs / self.rx, 0.0, 1.0)
            y = y - self.keel_depth * (keel_t ** 1.15)
        return y

    def eval_frame(
        self, u: np.ndarray, v: np.ndarray, eps: float = 0.25
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        y0 = self.eval_y(u_a, v_a)
        dy_du = (self.eval_y(u_a + eps, v_a) - self.eval_y(u_a - eps, v_a)) / (2.0 * eps)
        dy_dv = (self.eval_y(u_a, v_a + eps) - self.eval_y(u_a, v_a - eps)) / (2.0 * eps)
        P = np.stack([u_a, y0, v_a], axis=-1)
        Tu = np.stack([np.ones_like(u_a), dy_du, np.zeros_like(u_a)], axis=-1)
        Tu /= np.maximum(np.linalg.norm(Tu, axis=-1, keepdims=True), 1e-12)
        Tv = np.stack([np.zeros_like(u_a), dy_dv, np.ones_like(u_a)], axis=-1)
        Tv /= np.maximum(np.linalg.norm(Tv, axis=-1, keepdims=True), 1e-12)
        N_out = np.cross(Tu, Tv)
        N_out /= np.maximum(np.linalg.norm(N_out, axis=-1, keepdims=True), 1e-12)
        return P, Tu, Tv, N_out

    def eval_point(self, u: float, v: float, h: float = 0.0) -> np.ndarray:
        P, _, _, N = self.eval_frame(np.array([u]), np.array([v]))
        return P[0] + h * N[0]

    def warp_flat(
        self,
        m: mf.Manifold,
        max_edge: float = 5.0,
        h_offset: float = 0.0,
        u_shift: float = 0.0,
        v_shift: float = 0.0,
        scale_uv: float = 1.0,
        scale_h: float = 1.0,
    ) -> mf.Manifold:
        if m is None or m.is_empty():
            return mf.Manifold()
        m_ref = m.refine_to_length(max_edge) if max_edge > 0.0 else m

        def _warp_fn(pts: np.ndarray) -> np.ndarray:
            u_in = pts[:, 0] * scale_uv + u_shift
            v_in = pts[:, 1] * scale_uv + v_shift
            h_in = pts[:, 2] * scale_h + h_offset
            P, _, _, N = self.eval_frame(u_in, v_in)
            return np.ascontiguousarray(P + h_in[:, None] * N, dtype=np.float32)

        return m_ref.warp_batch(_warp_fn)

    def build_smooth_dome_sheet(
        self,
        u_min: float,
        u_max: float,
        v_min: float,
        v_max: float,
        h_back: float = -12.0,
        h_front: float = 0.0,
        nu: int = 56,
        nv: int = 64,
    ) -> mf.Manifold:
        """Isotropic structured grid dome sheet eliminating horizontal ear-clipping bands."""
        us = np.linspace(u_min, u_max, nu)
        vs = np.linspace(v_min, v_max, nv)
        uu, vv = np.meshgrid(us, vs, indexing="ij")
        P, _, _, N = self.eval_frame(uu.ravel(), vv.ravel())
        pts_f = (P + h_front * N).reshape(nu, nv, 3)
        pts_b = (P + h_back * N).reshape(nu, nv, 3)
        n_grid = nu * nv
        verts = np.vstack([pts_f.reshape(-1, 3), pts_b.reshape(-1, 3)]).astype(np.float32)

        def fid(i, j):
            return i * nv + j

        def bid(i, j):
            return n_grid + i * nv + j

        tris: List[Tuple[int, int, int]] = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                a, b, c, d = fid(i, j), fid(i + 1, j), fid(i + 1, j + 1), fid(i, j + 1)
                tris.append((a, b, c))
                tris.append((a, c, d))
                ba, bb, bc, bd = bid(i, j), bid(i + 1, j), bid(i + 1, j + 1), bid(i, j + 1)
                tris.append((ba, bc, bb))
                tris.append((ba, bd, bc))
        for j in range(nv - 1):
            tris.append((fid(0, j), fid(0, j + 1), bid(0, j + 1)))
            tris.append((fid(0, j), bid(0, j + 1), bid(0, j)))
            tris.append((fid(nu - 1, j), bid(nu - 1, j + 1), fid(nu - 1, j + 1)))
            tris.append((fid(nu - 1, j), bid(nu - 1, j), bid(nu - 1, j + 1)))
        for i in range(nu - 1):
            tris.append((fid(i, 0), bid(i + 1, 0), fid(i + 1, 0)))
            tris.append((fid(i, 0), bid(i, 0), bid(i + 1, 0)))
            tris.append((fid(i, nv - 1), fid(i + 1, nv - 1), bid(i + 1, nv - 1)))
            tris.append((fid(i, nv - 1), bid(i + 1, nv - 1), bid(i, nv - 1)))

        t_arr = np.asarray(tris, dtype=np.uint32)
        m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
        if m.volume() < 0.0:
            m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))
        return m

    def build_flat_beveled_slab(
        self,
        outline_uv: Sequence[Tuple[float, float]],
        h_back: float = -12.0,
        h_front: float = 0.0,
        front_bevel_xy: float = 2.6,
        front_bevel_h: float = 2.4,
        back_bevel_xy: float = 2.2,
        back_bevel_h: float = 2.0,
    ) -> mf.Manifold:
        cs_full = mf.CrossSection([ensure_ccw_2d(outline_uv)])
        thick = h_front - h_back
        h_b1 = h_back + min(back_bevel_h, thick * 0.35)
        h_f1 = h_front - min(front_bevel_h, thick * 0.35)
        layers: List[mf.Manifold] = [
            mf.Manifold.extrude(cs_full, max(h_f1 - h_b1 + 0.1, 0.2)).translate([0.0, 0.0, h_b1 - 0.05])
        ]
        for k in range(1, 4):
            frac = k / 3.0
            c_k = cs_full.offset(-front_bevel_xy * frac, mf.JoinType.Miter)
            if not c_k.is_empty():
                z_lo = h_f1 + (frac - 1.0 / 3.0) * (h_front - h_f1) - 0.05
                z_hi = h_f1 + frac * (h_front - h_f1)
                layers.append(mf.Manifold.extrude(c_k, max(z_hi - z_lo, 0.15)).translate([0.0, 0.0, z_lo]))
        for k in range(1, 3):
            frac = k / 2.0
            c_k = cs_full.offset(-back_bevel_xy * frac, mf.JoinType.Miter)
            if not c_k.is_empty():
                z_hi = h_b1 - (frac - 0.5) * (h_b1 - h_back) + 0.05
                z_lo = h_b1 - frac * (h_b1 - h_back)
                layers.append(mf.Manifold.extrude(c_k, max(z_hi - z_lo, 0.15)).translate([0.0, 0.0, z_lo]))
        return batch_union(layers)

    def make_conformal_cutter(
        self,
        poly_uv: Sequence[Tuple[float, float]],
        h_bot: float = -18.0,
        h_top: float = 8.0,
        bevel_out: float = 2.4,
        bevel_h: float = 2.8,
        max_edge: float = 6.5,
    ) -> mf.Manifold:
        cs0 = mf.CrossSection([ensure_ccw_2d(poly_uv)])
        parts = [mf.Manifold.extrude(cs0, h_top - h_bot).translate([0.0, 0.0, h_bot])]
        if bevel_out > 0.05 and bevel_h > 0.05:
            for k in (1, 2):
                frac = k / 2.0
                c_b = cs0.offset(bevel_out * frac, mf.JoinType.Miter)
                if not c_b.is_empty():
                    z_lo = -bevel_h * (1.0 - frac * 0.5)
                    parts.append(mf.Manifold.extrude(c_b, h_top - z_lo).translate([0.0, 0.0, z_lo]))
        return self.warp_flat(batch_union(parts), max_edge=max_edge)

    def carve_conformal_recess_bay(
        self,
        poly_uv: Sequence[Tuple[float, float]],
        depth_mm: float = 6.0,
        bevel_out: float = 3.2,
        bevel_h: float = 3.2,
        through_cut: bool = False,
        h_through_bot: float = -24.0,
        nu: int = 38,
        nv: int = 38,
    ) -> mf.Manifold:
        arr = np.asarray(poly_uv, dtype=np.float64)
        pad = bevel_out + 14.0
        u_min, u_max = float(arr[:, 0].min()) - pad, float(arr[:, 0].max()) + pad
        v_min, v_max = float(arr[:, 1].min()) - pad, float(arr[:, 1].max()) + pad
        h_bot = h_through_bot if through_cut else -abs(depth_mm)
        sheet = self.build_smooth_dome_sheet(u_min, u_max, v_min, v_max, h_back=h_bot, h_front=14.0, nu=nu, nv=nv)
        prism = self.make_conformal_cutter(
            poly_uv, h_bot=h_bot - 4.0, h_top=16.0, bevel_out=bevel_out, bevel_h=bevel_h, max_edge=7.5
        )
        return sheet ^ prism

    def sweep_curve_on_surface(
        self,
        uv_pts: np.ndarray,
        h_vals: float | np.ndarray,
        half_w: float | np.ndarray,
        half_h: float | np.ndarray,
        profile: str = "gothic_keel",
        closed_loop: bool = False,
        taper_ends: bool = False,
    ) -> mf.Manifold:
        """Twist-free direct 3D Darboux sweep riding the exact doubly-curved dome."""
        uv = np.asarray(uv_pts, dtype=np.float64)
        n = len(uv)
        if n < 2:
            return mf.Manifold()
        h_arr = np.full(n, float(h_vals)) if np.ndim(h_vals) == 0 else np.asarray(h_vals, dtype=np.float64)
        hw_arr = np.full(n, float(half_w)) if np.ndim(half_w) == 0 else np.asarray(half_w, dtype=np.float64)
        hh_arr = np.full(n, float(half_h)) if np.ndim(half_h) == 0 else np.asarray(half_h, dtype=np.float64)

        P, _, _, N = self.eval_frame(uv[:, 0], uv[:, 1])
        pts3 = P + h_arr[:, None] * N

        if closed_loop:
            T = np.roll(pts3, -1, axis=0) - np.roll(pts3, 1, axis=0)
        else:
            T = np.zeros_like(pts3)
            T[1:-1] = pts3[2:] - pts3[:-2]
            T[0] = pts3[1] - pts3[0]
            T[-1] = pts3[-1] - pts3[-2]
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)

        N_o = N - np.sum(N * T, axis=1, keepdims=True) * T
        N_o /= np.maximum(np.linalg.norm(N_o, axis=1, keepdims=True), 1e-12)
        B = np.cross(N_o, T)
        B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-12)

        sec = _sweep_section_2d(profile)
        rings: List[np.ndarray] = []
        for i in range(n):
            sc = 1.0
            if taper_ends and not closed_loop:
                t_u = i / max(n - 1, 1)
                sc = max(0.18, min(1.0, min(t_u, 1.0 - t_u) / 0.10))
            w_i = max(float(hw_arr[i]) * sc, 0.25)
            h_i = max(float(hh_arr[i]) * sc, 0.25)
            ring = pts3[i][None, :] + (sec[:, 0:1] * w_i) * B[i][None, :] + (sec[:, 1:2] * h_i) * N_o[i][None, :]
            rings.append(ring)
        return loft_rings_manifold(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=f"dome_sweep_{profile}")


# ==============================================================================
# 4. CURVED-SURFACE ORNAMENT PROJECTION PRIMITIVES
# ==============================================================================
def project_corner_dome_rivets_on_dome(
    surf: ShieldDomeSurface,
    uv_pts: Sequence[Tuple[float, float]],
    h_base: float = 0.0,
    rivet_r: float = 5.2,
    rivet_h: float = 4.5,
    style: str = "dome",
    collar: bool = True,
) -> mf.Manifold:
    """Project crisp forged dome, octagonal faceted, pyramid, or hex-bolt rivets normal to `surf`."""
    if not uv_pts:
        return mf.Manifold()
    if style == "pyramid":
        riv = revolve_profile_rz([(0.0, -3.5), (rivet_r * 1.05, -3.5), (rivet_r, 0.6), (0.0, rivet_h)], segs=4)
    elif style == "octagon":
        riv = revolve_profile_rz(
            [(0.0, -3.5), (rivet_r * 1.15, -3.5), (rivet_r * 1.15, 0.8), (rivet_r * 0.92, rivet_h * 0.55), (rivet_r * 0.45, rivet_h), (0.0, rivet_h)],
            segs=8,
        )
    elif style == "hex_bolt":
        body = revolve_profile_rz(
            [(0.0, -3.5), (rivet_r, -3.5), (rivet_r, rivet_h * 0.72), (rivet_r * 0.76, rivet_h), (0.0, rivet_h)], segs=6
        )
        sock = mf.Manifold.cylinder(rivet_h * 0.55, rivet_r * 0.42, rivet_r * 0.42, circular_segments=6).translate([0.0, 0.0, rivet_h * 0.52])
        riv = body - sock
    else:
        fl = rivet_r * (1.22 if collar else 1.02)
        riv = revolve_profile_rz(
            [
                (0.0, -3.5), (fl, -3.5), (fl, 0.65),
                (rivet_r * 0.96, 1.15), (rivet_r * 0.80, rivet_h * 0.62),
                (rivet_r * 0.46, rivet_h * 0.91), (0.0, rivet_h),
            ],
            segs=14,
        )
    parts = [riv.translate([float(u), float(v), h_base]) for u, v in uv_pts]
    return surf.warp_flat(batch_union(parts), max_edge=0.0)


def eval_voronoi_peen_field(
    u: np.ndarray,
    v: np.ndarray,
    dimple_depth_mm: float = 0.72,
    cell_mm: float = 16.0,
    seed: int = 42,
) -> np.ndarray:
    """Reusable chunked smooth F2-F1 Voronoi ball-peen strike displacement at arbitrary `(u, v)` points."""
    flat_u = np.asarray(u, dtype=np.float64).ravel()
    flat_v = np.asarray(v, dtype=np.float64).ravel()
    u0, u1 = float(flat_u.min()) - cell_mm, float(flat_u.max()) + cell_mm
    v0, v1 = float(flat_v.min()) - cell_mm, float(flat_v.max()) + cell_mm
    rng = np.random.default_rng(seed)
    gu = max(3, int(math.ceil((u1 - u0) / cell_mm)) + 1)
    gv = max(3, int(math.ceil((v1 - v0) / cell_mm)) + 1)
    sx_l, sv_l, sw_l = [], [], []
    for j in range(gv):
        for i in range(gu):
            sx_l.append(u0 + (i + 0.14 + 0.72 * rng.random()) * cell_mm)
            sv_l.append(v0 + (j + 0.14 + 0.72 * rng.random()) * cell_mm)
            sw_l.append(0.76 + 0.48 * rng.random())
    sites_u = np.asarray(sx_l, dtype=np.float64)
    sites_v = np.asarray(sv_l, dtype=np.float64)
    sites_w = np.asarray(sw_l, dtype=np.float64)
    min1 = np.full(flat_u.shape, np.inf, dtype=np.float64)
    min2 = np.full(flat_u.shape, np.inf, dtype=np.float64)
    w_map = np.ones(flat_u.shape, dtype=np.float64)
    for k0 in range(0, len(sites_u), 48):
        su = sites_u[k0 : k0 + 48, None]
        sv = sites_v[k0 : k0 + 48, None]
        sw = sites_w[k0 : k0 + 48]
        d2 = (flat_u[None, :] - su) ** 2 + (flat_v[None, :] - sv) ** 2
        if d2.shape[0] == 1:
            c1, c2, i1 = d2[0], np.full_like(d2[0], np.inf), np.zeros(len(flat_u), dtype=np.int32)
        else:
            p2 = np.argpartition(d2, 1, axis=0)[:2]
            v0d = d2[p2[0], np.arange(len(flat_u))]
            v1d = d2[p2[1], np.arange(len(flat_u))]
            swap = v1d < v0d
            c1 = np.where(swap, v1d, v0d)
            c2 = np.where(swap, v0d, v1d)
            i1 = np.where(swap, p2[1], p2[0])
        b1 = c1 < min1
        min2 = np.where(b1, np.minimum(min1, c2), np.minimum(min2, c1))
        w_map = np.where(b1, sw[i1], w_map)
        min1 = np.where(b1, c1, min1)
    d1 = np.sqrt(min1)
    d2 = np.sqrt(min2)
    edge_crest = np.exp(-(((d2 - d1) / max(0.8, 0.24 * cell_mm)) ** 2))
    bowl = (np.clip(d1 / (0.60 * cell_mm), 0.0, 1.0) ** 1.75) * w_map
    return (dimple_depth_mm * (0.68 * bowl + 0.34 * edge_crest)).reshape(np.shape(u))


def eval_multiscale_forge_peen(
    u: np.ndarray,
    v: np.ndarray,
    amp_mm: float = 0.72,
    seed: int = 42,
) -> np.ndarray:
    """
    Irregular multi-scale hand-forged armor steel planishing displacement (3 incommensurate
    rotated Voronoi hammer-blow grids + gentle organic camber wave).
    ZERO uniform golf-ball dimples, ZERO pixelated square-grid aliasing!
    """
    ua = np.asarray(u, dtype=np.float64)
    va = np.asarray(v, dtype=np.float64)
    # 3 rotated non-aligned scales simulating real overlapping hammer blows!
    c1, s1 = math.cos(0.41), math.sin(0.41)
    c2, s2 = math.cos(-0.67), math.sin(-0.67)
    p1 = eval_voronoi_peen_field(ua, va, dimple_depth_mm=amp_mm * 0.48, cell_mm=12.5, seed=seed)
    p2 = eval_voronoi_peen_field(c1 * ua - s1 * va, s1 * ua + c1 * va, dimple_depth_mm=amp_mm * 0.36, cell_mm=21.0, seed=seed + 17)
    p3 = eval_voronoi_peen_field(c2 * ua - s2 * va, s2 * ua + c2 * va, dimple_depth_mm=amp_mm * 0.24, cell_mm=33.0, seed=seed + 41)
    camber = 0.14 * amp_mm * np.sin(0.031 * ua + 0.022 * va + 0.7) * np.cos(0.027 * va - 0.019 * ua)
    return p1 + p2 + p3 + camber


def project_hammered_peen_plate_on_dome(
    surf: ShieldDomeSurface,
    poly_uv: Sequence[Tuple[float, float]],
    h_back: float = -8.5,
    h_front: float = -3.8,
    dimple_depth_mm: float = 0.80,
    cell_mm: float = 17.5,
    step_mm: float = 3.8,
    seed: int = 42,
    multiscale: bool = False,
) -> mf.Manifold:
    """
    Analytical smooth F2-F1 Voronoi forged ball-peen strike bowls warped seamlessly onto `surf`!
    Eliminates pixelated square-grid aliasing using high-res sampling, smooth Gaussian rounding,
    and alternating checkerboard triangle diagonals. Set `multiscale=True` for irregular
    3-scale hand-forged armor planishing (ZERO golf-ball isotropy!).
    """
    from scipy.ndimage import gaussian_filter

    pts = np.asarray(poly_uv, dtype=np.float64)
    u0, u1 = float(pts[:, 0].min()) - 4.0, float(pts[:, 0].max()) + 4.0
    v0, v1 = float(pts[:, 1].min()) - 4.0, float(pts[:, 1].max()) + 4.0
    nu = max(18, min(124, int(round((u1 - u0) / step_mm)) + 1))
    nv = max(18, min(136, int(round((v1 - v0) / step_mm)) + 1))
    us = np.linspace(u0, u1, nu)
    vs = np.linspace(v0, v1, nv)
    U, V = np.meshgrid(us, vs, indexing="xy")  # (nv, nu)

    if multiscale:
        peen = eval_multiscale_forge_peen(U, V, amp_mm=dimple_depth_mm, seed=seed)
        peen = gaussian_filter(peen, sigma=0.58)
        H_f = h_front - 0.50 * dimple_depth_mm + peen
    else:
        rng = np.random.default_rng(seed)
        gu = max(4, int(math.ceil((u1 - u0) / cell_mm)) + 2)
        gv = max(4, int(math.ceil((v1 - v0) / cell_mm)) + 2)
        sx_l, sv_l, sw_l = [], [], []
        for j in range(gv):
            for i in range(gu):
                sx_l.append(u0 - cell_mm * 0.5 + (i + 0.14 + 0.72 * rng.random()) * cell_mm)
                sv_l.append(v0 - cell_mm * 0.5 + (j + 0.14 + 0.72 * rng.random()) * cell_mm)
                sw_l.append(0.76 + 0.48 * rng.random())
        sites_u = np.asarray(sx_l, dtype=np.float64)
        sites_v = np.asarray(sv_l, dtype=np.float64)
        sites_w = np.asarray(sw_l, dtype=np.float64)

        flat_u = U.ravel()
        flat_v = V.ravel()
        min1 = np.full(flat_u.shape, np.inf, dtype=np.float64)
        min2 = np.full(flat_u.shape, np.inf, dtype=np.float64)
        w_map = np.ones(flat_u.shape, dtype=np.float64)
        for k0 in range(0, len(sites_u), 48):
            su = sites_u[k0 : k0 + 48, None]
            sv = sites_v[k0 : k0 + 48, None]
            sw = sites_w[k0 : k0 + 48]
            d2 = (flat_u[None, :] - su) ** 2 + (flat_v[None, :] - sv) ** 2
            if d2.shape[0] == 1:
                c1, c2, i1 = d2[0], np.full_like(d2[0], np.inf), np.zeros(len(flat_u), dtype=np.int32)
            else:
                p2 = np.argpartition(d2, 1, axis=0)[:2]
                v0d = d2[p2[0], np.arange(len(flat_u))]
                v1d = d2[p2[1], np.arange(len(flat_u))]
                swap = v1d < v0d
                c1 = np.where(swap, v1d, v0d)
                c2 = np.where(swap, v0d, v1d)
                i1 = np.where(swap, p2[1], p2[0])
            b1 = c1 < min1
            min2 = np.where(b1, np.minimum(min1, c2), np.minimum(min2, c1))
            w_map = np.where(b1, sw[i1], w_map)
            min1 = np.where(b1, c1, min1)

        d1 = np.sqrt(min1.reshape(nv, nu))
        d2 = np.sqrt(min2.reshape(nv, nu))
        edge_crest = np.exp(-(((d2 - d1) / max(0.8, 0.24 * cell_mm)) ** 2))
        bowl_r = np.clip(d1 / (0.60 * cell_mm), 0.0, 1.0)
        bowl = (bowl_r ** 1.75) * w_map.reshape(nv, nu)
        peen = dimple_depth_mm * (0.68 * bowl + 0.34 * edge_crest)
        peen = gaussian_filter(peen, sigma=0.72)
        undul = 0.14 * dimple_depth_mm * np.sin(0.036 * U + 0.025 * V + 1.1) * np.cos(0.031 * V - 0.029 * U)
        H_f = h_front - 0.45 * dimple_depth_mm + peen + undul
    H_b = np.full_like(H_f, h_back)

    P, _, _, N = surf.eval_frame(U.ravel(), V.ravel())
    v_front = P + H_f.ravel()[:, None] * N
    v_back = P + H_b.ravel()[:, None] * N
    verts = np.vstack([v_front, v_back]).astype(np.float32)

    n_grid = nu * nv
    tris: List[Tuple[int, int, int]] = []
    for j in range(nv - 1):
        row = j * nu
        nxt = (j + 1) * nu
        for i in range(nu - 1):
            a, b, c, d = row + i, row + i + 1, nxt + i + 1, nxt + i
            ba, bb, bc, bd = n_grid + a, n_grid + b, n_grid + c, n_grid + d
            if (i + j) % 2 == 0:
                tris.append((a, c, b))
                tris.append((a, d, c))
                tris.append((ba, bb, bc))
                tris.append((ba, bc, bd))
            else:
                tris.append((a, d, b))
                tris.append((b, d, c))
                tris.append((ba, bb, bd))
                tris.append((bb, bc, bd))

    def _stitch(idxs: List[int]) -> None:
        for k in range(len(idxs) - 1):
            p0, p1 = idxs[k], idxs[k + 1]
            q0, q1 = n_grid + p0, n_grid + p1
            tris.append((p0, p1, q1))
            tris.append((p0, q1, q0))

    _stitch([i for i in range(nu)])
    _stitch([j * nu + (nu - 1) for j in range(nv)])
    _stitch([(nv - 1) * nu + i for i in range(nu - 1, -1, -1)])
    _stitch([j * nu for j in range(nv - 1, -1, -1)])

    t_arr = np.asarray(tris, dtype=np.uint32)
    slab = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
    if slab.volume() < 0.0:
        slab = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))

    prism = surf.warp_flat(
        mf.Manifold.extrude(mf.CrossSection([ensure_ccw_2d(poly_uv)]), abs(h_front - h_back) + 18.0).translate(
            [0.0, 0.0, min(h_back, h_front) - 8.0]
        ),
        max_edge=8.0,
    )
    return slab ^ prism


def project_oak_planks_on_dome(
    surf: ShieldDomeSurface,
    outline_uv: Sequence[Tuple[float, float]],
    n_planks: int = 7,
    h_back: float = -10.5,
    h_front: float = 0.2,
    seam_depth_mm: float = 2.4,
    grain_depth_mm: float = 1.15,
    step_mm: float = 5.5,
    seed: int = 23,
) -> mf.Manifold:
    """
    Authentic Norse vertical oak-plank board face warped onto `surf`:
      - Crisp V-grooved plank seam channels separating individual boards
      - Slight per-plank height & bow variation (real weathered timbers!)
      - Non-periodic meandering oak grain fissures + subtle timber knots
    """
    pts = np.asarray(outline_uv, dtype=np.float64)
    u0, u1 = float(pts[:, 0].min()) - 6.0, float(pts[:, 0].max()) + 6.0
    v0, v1 = float(pts[:, 1].min()) - 6.0, float(pts[:, 1].max()) + 6.0
    nu = max(36, min(116, int(round((u1 - u0) / step_mm)) + 1))
    nv = max(36, min(116, int(round((v1 - v0) / step_mm)) + 1))
    us = np.linspace(u0, u1, nu)
    vs = np.linspace(v0, v1, nv)
    U, V = np.meshgrid(us, vs, indexing="xy")

    rng = np.random.default_rng(seed)
    span_u = float(pts[:, 0].max() - pts[:, 0].min())
    u_left = float(pts[:, 0].min())
    # Varied authentic timber plank widths (NO sterile uniform CNC slats!)
    raw_w = rng.uniform(0.76, 1.28, size=max(1, n_planks))
    raw_w = raw_w / float(np.sum(raw_w)) * span_u
    edges_u = np.concatenate([[u_left], u_left + np.cumsum(raw_w)])
    seam_us = edges_u[1:-1].tolist()
    plank_offsets = rng.uniform(-0.62, 0.62, size=max(1, n_planks))
    plank_idx = np.clip(np.searchsorted(edges_u[1:-1], U, side="right"), 0, max(1, n_planks) - 1)
    H_f = np.full_like(U, h_front, dtype=np.float64) + plank_offsets[plank_idx]

    # Crisp narrow V-groove plank seam joints (solid abutting oak boards — NEVER deep slotted grills!)
    for su in seam_us:
        du = np.abs(U - su)
        H_f -= seam_depth_mm * np.clip(1.0 - du / 2.2, 0.0, 1.0) ** 1.15

    # Non-periodic meandering fine oak wood-grain checks/fissures per plank
    for p_i in range(n_planks):
        mask = plank_idx == p_i
        if not np.any(mask):
            continue
        pw = float(raw_w[p_i])
        uc_p = float(0.5 * (edges_u[p_i] + edges_u[p_i + 1]))
        um = U[mask] - uc_p
        vm = V[mask]
        phase = float(rng.uniform(0.0, 6.28))
        drift = 3.2 * np.sin(0.0085 * vm + phase) + 1.6 * np.cos(0.017 * vm - phase * 0.7)
        x_rel = um + drift
        fiss = np.zeros_like(um)
        for _ in range(7):
            f_off = float(rng.uniform(-pw * 0.44, pw * 0.44))
            f_w = float(rng.uniform(0.85, 1.55))
            f_d = float(rng.uniform(0.32, 0.72)) * grain_depth_mm
            fiss -= f_d * np.exp(-(np.abs((x_rel - f_off) / f_w) ** 1.5))
        grain = 0.24 * grain_depth_mm * (np.sin(0.30 * x_rel + 0.007 * vm + phase) + 0.45 * np.cos(0.62 * x_rel - 0.004 * vm))
        if rng.random() < 0.55:
            ku = float(rng.uniform(-pw * 0.25, pw * 0.25))
            kv = float(rng.uniform(v0 * 0.45, v1 * 0.45))
            rad = np.sqrt(((um - ku) / 12.0) ** 2 + ((vm - kv) / 24.0) ** 2)
            grain -= 0.45 * grain_depth_mm * np.exp(-((rad - 0.85) / 0.22) ** 2)
            grain += 0.22 * grain_depth_mm * np.exp(-(rad / 0.55) ** 2)
        H_f[mask] += fiss + grain

    H_b = np.full_like(H_f, h_back)
    P, _, _, N = surf.eval_frame(U.ravel(), V.ravel())
    verts = np.vstack([P + H_f.ravel()[:, None] * N, P + H_b.ravel()[:, None] * N]).astype(np.float32)

    n_grid = nu * nv
    tris: List[Tuple[int, int, int]] = []
    for j in range(nv - 1):
        row, nxt = j * nu, (j + 1) * nu
        for i in range(nu - 1):
            a, b, c, d = row + i, row + i + 1, nxt + i + 1, nxt + i
            ba, bb, bc, bd = n_grid + a, n_grid + b, n_grid + c, n_grid + d
            tris.append((a, c, b))
            tris.append((a, d, c))
            tris.append((ba, bb, bc))
            tris.append((ba, bc, bd))

    def _stitch(idxs: List[int]) -> None:
        for k in range(len(idxs) - 1):
            p0, p1 = idxs[k], idxs[k + 1]
            q0, q1 = n_grid + p0, n_grid + p1
            tris.append((p0, p1, q1))
            tris.append((p0, q1, q0))

    _stitch([i for i in range(nu)])
    _stitch([j * nu + (nu - 1) for j in range(nv)])
    _stitch([(nv - 1) * nu + i for i in range(nu - 1, -1, -1)])
    _stitch([j * nu for j in range(nv - 1, -1, -1)])

    t_arr = np.asarray(tris, dtype=np.uint32)
    slab = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
    if slab.volume() < 0.0:
        slab = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))
    prism = surf.warp_flat(
        mf.Manifold.extrude(mf.CrossSection([ensure_ccw_2d(outline_uv)]).offset(-2.0, mf.JoinType.Miter), 32.0).translate(
            [0.0, 0.0, h_back - 6.0]
        ),
        max_edge=8.0,
    )
    return slab ^ prism


def project_knotwork_panel_on_dome(
    surf: ShieldDomeSurface,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    h_floor: float = 0.0,
    n_strands: int = 3,
    n_cycles: float = 3.0,
    weave_amp_mm: float = 2.6,
    ribbon_hw: float = 3.4,
    ribbon_hh: float = 2.6,
    profile: str = "single_chased_channel",
    orientation: str = "horizontal",
    style: str = "plait",
    add_frame_and_rivets: bool = True,
) -> mf.Manifold:
    """
    Wrap TRUE alternating OVER-UNDER flat-bevel knotwork directly onto a doubly-curved
    patch `[u0..u1] x [v0..v1]` of `surf`:
      - `style="plait"` : Smooth Lissajous-Braid `M`-strand over-under ribbon weave
      - `style="angular_fretwork"` : Razor-crisp 45° Dwarven interlocking diamond-X bars
    """
    parts: List[mf.Manifold] = []
    cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    wu, wv = abs(u1 - u0), abs(v1 - v0)

    if style == "angular_fretwork":
        n_cells = max(2, int(round(n_cycles)))
        if orientation == "horizontal":
            hh = max(6.0, 0.5 * wv - ribbon_hw * 1.1)
            cw = (wu - ribbon_hw * 1.8) / n_cells
            xs0 = u0 + ribbon_hw * 0.9
            for i in range(n_cells):
                xa, xm, xb = xs0 + i * cw, xs0 + (i + 0.5) * cw, xs0 + (i + 1) * cw
                ha = h_floor + weave_amp_mm if (i % 2 == 0) else h_floor - weave_amp_mm * 0.35
                hb = h_floor - weave_amp_mm * 0.35 if (i % 2 == 0) else h_floor + weave_amp_mm
                segs = [
                    ([[xa, cv - hh], [xm, cv]], [ha, h_floor + weave_amp_mm]),
                    ([[xm, cv], [xb, cv + hh]], [h_floor + weave_amp_mm, hb]),
                    ([[xa, cv + hh], [xm, cv]], [hb, h_floor - weave_amp_mm * 0.35]),
                    ([[xm, cv], [xb, cv - hh]], [h_floor - weave_amp_mm * 0.35, ha]),
                    ([[xa, cv], [xa + 0.25 * cw, cv - hh * 0.85]], [h_floor + 0.5, h_floor + 0.5]),
                    ([[xa, cv], [xa + 0.25 * cw, cv + hh * 0.85]], [h_floor + 0.5, h_floor + 0.5]),
                ]
                for uv_ab, h_ab in segs:
                    ts = np.linspace(0.0, 1.0, 6)
                    uv_s = np.column_stack([
                        uv_ab[0][0] + ts * (uv_ab[1][0] - uv_ab[0][0]),
                        uv_ab[0][1] + ts * (uv_ab[1][1] - uv_ab[0][1]),
                    ])
                    hs = h_ab[0] + ts * (h_ab[1] - h_ab[0])
                    parts.append(surf.sweep_curve_on_surface(uv_s, hs, ribbon_hw, ribbon_hh, profile="beveled_bar"))
        else:
            hw = max(6.0, 0.5 * wu - ribbon_hw * 1.1)
            ch = (wv - ribbon_hw * 1.8) / n_cells
            vs0 = v0 + ribbon_hw * 0.9
            for i in range(n_cells):
                va, vm, vb = vs0 + i * ch, vs0 + (i + 0.5) * ch, vs0 + (i + 1) * ch
                ha = h_floor + weave_amp_mm if (i % 2 == 0) else h_floor - weave_amp_mm * 0.35
                hb = h_floor - weave_amp_mm * 0.35 if (i % 2 == 0) else h_floor + weave_amp_mm
                segs = [
                    ([[cu - hw, va], [cu, vm]], [ha, h_floor + weave_amp_mm]),
                    ([[cu, vm], [cu + hw, vb]], [h_floor + weave_amp_mm, hb]),
                    ([[cu + hw, va], [cu, vm]], [hb, h_floor - weave_amp_mm * 0.35]),
                    ([[cu, vm], [cu - hw, vb]], [h_floor - weave_amp_mm * 0.35, ha]),
                ]
                for uv_ab, h_ab in segs:
                    ts = np.linspace(0.0, 1.0, 6)
                    uv_s = np.column_stack([
                        uv_ab[0][0] + ts * (uv_ab[1][0] - uv_ab[0][0]),
                        uv_ab[0][1] + ts * (uv_ab[1][1] - uv_ab[0][1]),
                    ])
                    hs = h_ab[0] + ts * (h_ab[1] - h_ab[0])
                    parts.append(surf.sweep_curve_on_surface(uv_s, hs, ribbon_hw, ribbon_hh, profile="beveled_bar"))
    else:
        n_pts = max(72, int(round(n_cycles * 36)))
        ts = np.linspace(0.0, 1.0, n_pts)
        thetas = 2.0 * math.pi * n_cycles * ts
        m_freq = max(2, n_strands - 1) if n_strands != 2 else 1
        use_sin = (m_freq % 2 == 0)
        end_env = np.minimum(1.0, np.minimum(ts, 1.0 - ts) / 0.06)
        for k in range(n_strands):
            th = thetas + (2.0 * math.pi * k) / n_strands
            if n_strands == 2:
                wave_h = np.cos(th)
            elif use_sin:
                wave_h = np.sin(m_freq * th)
            else:
                wave_h = np.cos(m_freq * th)
            if orientation == "horizontal":
                us = u0 + 4.0 + ts * (wu - 8.0)
                vs = cv + (0.37 * wv) * np.sin(th)
            else:
                us = cu + (0.37 * wu) * np.sin(th)
                vs = v0 + 4.0 + ts * (wv - 8.0)
            hs = h_floor + weave_amp_mm * wave_h * end_env
            parts.append(surf.sweep_curve_on_surface(np.column_stack([us, vs]), hs, ribbon_hw, ribbon_hh, profile=profile))

    if add_frame_and_rivets:
        f_pts = np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]])
        f_res = resample_polyline(f_pts, 48, closed=True)
        parts.append(surf.sweep_curve_on_surface(f_res, h_floor + 1.8, ribbon_hw * 0.92, ribbon_hh * 1.45, profile="cnc_chamfer", closed_loop=True))
        parts.append(
            project_corner_dome_rivets_on_dome(
                surf,
                [(u0 + 2.0, v0 + 2.0), (u1 - 2.0, v0 + 2.0), (u1 - 2.0, v1 - 2.0), (u0 + 2.0, v1 - 2.0)],
                h_base=h_floor + ribbon_hh * 1.15,
                rivet_r=4.2,
                rivet_h=3.6,
                style="dome",
            )
        )
    return batch_union(parts)


def project_knotwork_ring_on_dome(
    surf: ShieldDomeSurface,
    r_mid: float = 195.0,
    band_amp: float = 18.0,
    n_waves: int = 12,
    n_strands: int = 3,
    ribbon_hw: float = 3.8,
    ribbon_hh: float = 3.2,
    h_base: float = 3.2,
    weave_amp_mm: float = 2.6,
    profile: str = "single_chased_channel",
    u0: float = 0.0,
    v0: float = 0.0,
    border_rings: bool = True,
) -> mf.Manifold:
    """Wrap a closed continuous `n_strands` over-under braided Norse knotwork ring onto `surf`."""
    n_tot = max(144, int(n_waves * 22))
    ths = np.linspace(0.0, 2.0 * math.pi, n_tot, endpoint=False)
    m_freq = max(2, n_strands - 1) if n_strands != 2 else 1
    use_sin = (m_freq % 2 == 0)
    parts: List[mf.Manifold] = []
    for k in range(n_strands):
        ph = n_waves * ths + (2.0 * math.pi * k) / n_strands
        rs = r_mid + band_amp * np.sin(ph)
        if n_strands == 2:
            wh = np.cos(ph)
        elif use_sin:
            wh = np.sin(m_freq * ph)
        else:
            wh = np.cos(m_freq * ph)
        uv = np.column_stack([u0 + rs * np.cos(ths), v0 + rs * np.sin(ths)])
        parts.append(surf.sweep_curve_on_surface(uv, h_base + weave_amp_mm * wh, ribbon_hw, ribbon_hh, profile=profile, closed_loop=True))
    if border_rings:
        # Solid raised backing bed directly underneath the braids so strands never float over empty troughs!
        r_in_b = r_mid - band_amp - ribbon_hw - 3.0
        r_out_b = r_mid + band_amp + ribbon_hw + 3.0
        tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
        cs_bed = mf.CrossSection([[(u0 + r_out_b * math.cos(t), v0 + r_out_b * math.sin(t)) for t in tb]]) - mf.CrossSection([[(u0 + r_in_b * math.cos(t), v0 + r_in_b * math.sin(t)) for t in tb]])
        bed_m = surf.warp_flat(mf.Manifold.extrude(cs_bed, h_base + 1.8).translate([0.0, 0.0, -2.6]), max_edge=8.0)
        parts.insert(0, bed_m)
        for rb in (r_in_b, r_out_b):
            uv_b = np.column_stack([u0 + rb * np.cos(tb), v0 + rb * np.sin(tb)])
            parts.append(surf.sweep_curve_on_surface(uv_b, h_base + 1.2, 4.0, 4.8, profile="cnc_chamfer", closed_loop=True))
    return batch_union(parts)


def project_knotwork_border_on_dome(
    surf: ShieldDomeSurface,
    outline_uv: Sequence[Tuple[float, float]],
    inset_mm: float = 36.0,
    band_amp: float = 11.5,
    n_waves: int = 18,
    n_strands: int = 3,
    ribbon_hw: float = 3.2,
    ribbon_hh: float = 2.8,
    h_base: float = 3.0,
    weave_amp_mm: float = 2.4,
    profile: str = "single_chased_channel",
    border_rails: bool = True,
) -> mf.Manifold:
    """Wrap continuous alternating over-under knotwork around ANY curved shield contour!"""
    cs_mid = mf.CrossSection([ensure_ccw_2d(outline_uv)]).offset(-float(inset_mm), mf.JoinType.Miter)
    polys = cs_mid.to_polygons()
    if not polys:
        return mf.Manifold()
    loop = max(polys, key=lambda p: len(p))
    n_tot = max(180, int(n_waves * 20))
    pts = resample_polyline(np.asarray(loop, dtype=np.float64), n_tot, closed=True)
    # Local inward normal in UV plane
    t_vec = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    t_vec /= np.maximum(np.linalg.norm(t_vec, axis=1, keepdims=True), 1e-9)
    n_in = np.column_stack([-t_vec[:, 1], t_vec[:, 0]])
    s_frac = np.linspace(0.0, 1.0, n_tot, endpoint=False)
    m_freq = max(2, n_strands - 1) if n_strands != 2 else 1
    use_sin = (m_freq % 2 == 0)

    parts: List[mf.Manifold] = []
    for k in range(n_strands):
        ph = 2.0 * math.pi * n_waves * s_frac + (2.0 * math.pi * k) / n_strands
        off = band_amp * np.sin(ph)
        uv_k = pts + off[:, None] * n_in
        if n_strands == 2:
            wh = np.cos(ph)
        elif use_sin:
            wh = np.sin(m_freq * ph)
        else:
            wh = np.cos(m_freq * ph)
        parts.append(surf.sweep_curve_on_surface(uv_k, h_base + weave_amp_mm * wh, ribbon_hw, ribbon_hh, profile=profile, closed_loop=True))
    if border_rails:
        for d_r in (-(band_amp + ribbon_hw + 3.2), +(band_amp + ribbon_hw + 3.2)):
            cs_r = mf.CrossSection([ensure_ccw_2d(outline_uv)]).offset(-(inset_mm + d_r), mf.JoinType.Miter)
            rp = cs_r.to_polygons()
            if rp:
                rl = resample_polyline(np.asarray(max(rp, key=lambda p: len(p)), dtype=np.float64), 120, closed=True)
                parts.append(surf.sweep_curve_on_surface(rl, h_base + 1.0, 3.4, 4.2, profile="cnc_chamfer", closed_loop=True))
    return batch_union(parts)


def project_filigree_on_dome(
    surf: ShieldDomeSurface,
    beziers_uv: Sequence[Tuple[Sequence[float], Sequence[float], Sequence[float], Sequence[float]]],
    h_base: float = 3.0,
    w0: float = 4.5,
    w1: float = 1.6,
    hh0: float = 4.8,
    hh1: float = 2.2,
    profile: str = "gothic_keel",
    mirror_u: bool = True,
    n_pts: int = 24,
) -> mf.Manifold:
    """Project fluid tapered cubic Bezier filigree scrollwork seamlessly onto `surf`."""
    parts: List[mf.Manifold] = []
    ts = np.linspace(0.0, 1.0, n_pts)
    ws = w0 + (w1 - w0) * (ts ** 0.85)
    hhs = hh0 + (hh1 - hh0) * (ts ** 0.85)
    for p0, p1, p2, p3 in beziers_uv:
        uv = sample_bezier_2d(p0, p1, p2, p3, n=n_pts)
        parts.append(surf.sweep_curve_on_surface(uv, h_base, ws, hhs, profile=profile))
        if mirror_u:
            uv_m = uv.copy()
            uv_m[:, 0] *= -1.0
            parts.append(surf.sweep_curve_on_surface(uv_m, h_base, ws, hhs, profile=profile))
    return batch_union(parts)


def project_gothic_crocket_course_on_dome(
    surf: ShieldDomeSurface,
    outline_uv: Sequence[Tuple[float, float]],
    v_min: float = 165.0,
    height_mm: float = 18.0,
    lean_mm: float = 9.0,
    n_per_side: int = 5,
    h_base: float = 0.0,
) -> mf.Manifold:
    """Place curling sculpted Gothic leaf crockets radiating outward along upper kite crown."""
    pts = resample_closed_polygon(outline_uv, max_step=5.0)
    right = pts[(pts[:, 0] > 18.0) & (pts[:, 1] >= v_min)]
    if len(right) < 4:
        return mf.Manifold()
    right = right[np.argsort(right[:, 1])]
    idxs = np.linspace(0, len(right) - 2, n_per_side, dtype=int)
    parts: List[mf.Manifold] = []
    for idx in idxs:
        p = right[idx]
        t = right[min(idx + 1, len(right) - 1)] - right[max(idx - 1, 0)]
        t /= max(float(np.linalg.norm(t)), 1e-9)
        n_out = np.array([t[1], -t[0]])
        if n_out[0] < 0:
            n_out = -n_out
        for sx in (1.0, -1.0):
            base = np.array([sx * p[0], p[1]]) - np.array([sx * n_out[0], n_out[1]]) * 5.0
            no_s = np.array([sx * n_out[0], n_out[1]])
            ts_s = np.array([sx * t[0], t[1]])
            stem = sample_bezier_2d(
                base,
                base + no_s * (height_mm * 0.45) + ts_s * (lean_mm * 0.3),
                base + no_s * (height_mm * 0.90) + ts_s * (lean_mm * 0.8),
                base + no_s * height_mm + ts_s * (lean_mm * 0.25),
                n=14,
            )
            bud = sample_bezier_2d(
                base + no_s * (height_mm * 0.45) + ts_s * (lean_mm * 0.3),
                base + no_s * (height_mm * 0.65) - ts_s * (lean_mm * 0.65),
                base + no_s * (height_mm * 0.45) - ts_s * (lean_mm * 0.95),
                base + no_s * (height_mm * 0.25) - ts_s * (lean_mm * 0.7),
                n=12,
            )
            parts.append(surf.sweep_curve_on_surface(stem, h_base, np.linspace(5.2, 1.8, 14), np.linspace(5.8, 2.2, 14), profile="gothic_keel"))
            parts.append(surf.sweep_curve_on_surface(bud, h_base, np.linspace(4.0, 1.6, 12), np.linspace(4.4, 1.8, 12), profile="gothic_keel"))
    return batch_union(parts)


def project_gothic_arcade_on_dome(
    surf: ShieldDomeSurface,
    arch_centers_u: Sequence[float],
    v_spring: float = 132.0,
    arch_w: float = 54.0,
    arch_rise: float = 96.0,
    v_base: float = 28.0,
    h_base: float = 3.2,
    rib_hw: float = 4.2,
    rib_hh: float = 5.4,
) -> mf.Manifold:
    """Wrap pointed Gothic cathedral lancet arches + inner cusped trefoils + colonnette piers onto `surf`."""
    parts: List[mf.Manifold] = []
    hw = 0.5 * arch_w
    for uc in arch_centers_u:
        # Left & right pointed ogival arch curves meeting crisply at apex `(uc, v_spring + arch_rise)`
        apex = [uc, v_spring + arch_rise]
        a_l = sample_bezier_2d([uc - hw, v_spring], [uc - hw, v_spring + arch_rise * 0.58], [uc - hw * 0.35, v_spring + arch_rise * 0.88], apex, 18)
        a_r = sample_bezier_2d([uc + hw, v_spring], [uc + hw, v_spring + arch_rise * 0.58], [uc + hw * 0.35, v_spring + arch_rise * 0.88], apex, 18)
        parts.append(surf.sweep_curve_on_surface(a_l, h_base + 1.5, rib_hw, rib_hh, profile="gothic_keel"))
        parts.append(surf.sweep_curve_on_surface(a_r, h_base + 1.5, rib_hw, rib_hh, profile="gothic_keel"))
        # Vertical colonnette piers down to v_base
        for sx in (-1.0, 1.0):
            pier = np.column_stack([np.full(10, uc + sx * hw), np.linspace(v_base, v_spring + 3.0, 10)])
            parts.append(surf.sweep_curve_on_surface(pier, h_base + 1.2, rib_hw * 0.92, rib_hh * 0.96, profile="cnc_chamfer"))
            # Small capital knop at arch springing
            parts.append(
                project_corner_dome_rivets_on_dome(surf, [(uc + sx * hw, v_spring)], h_base=h_base + 1.8, rivet_r=5.8, rivet_h=5.2, style="octagon")
            )
        # Inner pointed cusped lancet tracery bar + hanging trefoil cusp!
        in_hw = hw * 0.56
        in_top = v_spring + arch_rise * 0.62
        in_l = sample_bezier_2d([uc - in_hw, v_base + 6.0], [uc - in_hw, v_spring + arch_rise * 0.36], [uc - in_hw * 0.35, in_top * 0.95], [uc, in_top], 14)
        in_r = sample_bezier_2d([uc + in_hw, v_base + 6.0], [uc + in_hw, v_spring + arch_rise * 0.36], [uc + in_hw * 0.35, in_top * 0.95], [uc, in_top], 14)
        parts.append(surf.sweep_curve_on_surface(in_l, h_base + 0.5, rib_hw * 0.62, rib_hh * 0.72, profile="gothic_keel"))
        parts.append(surf.sweep_curve_on_surface(in_r, h_base + 0.5, rib_hw * 0.62, rib_hh * 0.72, profile="gothic_keel"))
        # Central tiny quatrefoil oculus medallion inside upper arch head
        tb = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        r_oc = min(hw * 0.32, arch_rise * 0.16)
        v_oc = v_spring + arch_rise * 0.68
        uv_oc = np.column_stack([uc + r_oc * np.cos(tb), v_oc + r_oc * np.sin(tb)])
        parts.append(surf.sweep_curve_on_surface(uv_oc, h_base + 1.0, rib_hw * 0.50, rib_hh * 0.65, profile="gothic_keel", closed_loop=True))
    return batch_union(parts)


# ==============================================================================
# 5. RUNES & HERALDIC RELIEF PRIMITIVES ON CURVED DOMES
# ==============================================================================
ELDER_FUTHARK: dict[str, List[Tuple[Tuple[float, float], Tuple[float, float]]]] = {
    "fehu":     [((-0.35, -1.0), (-0.35, 1.0)), ((-0.35, 0.05), (0.55, 0.72)), ((-0.35, -0.42), (0.52, 0.24))],
    "uruz":     [((-0.45, -1.0), (-0.45, 0.95)), ((-0.45, 0.95), (0.45, 0.25)), ((0.45, 0.25), (0.45, -1.0))],
    "thurisaz": [((-0.35, -1.0), (-0.35, 1.0)), ((-0.35, 0.55), (0.52, 0.02)), ((0.52, 0.02), (-0.35, -0.52))],
    "ansuz":    [((-0.35, -1.0), (-0.35, 1.0)), ((-0.35, 0.85), (0.52, 0.32)), ((-0.35, 0.25), (0.52, -0.28))],
    "raido":    [((-0.35, -1.0), (-0.35, 1.0)), ((-0.35, 0.92), (0.48, 0.35)), ((0.48, 0.35), (-0.35, -0.10)), ((-0.12, -0.05), (0.52, -0.95))],
    "kaunan":   [((0.35, 0.85), (-0.42, 0.0)), ((-0.42, 0.0), (0.35, -0.85))],
    "gebo":     [((-0.50, -0.85), (0.50, 0.85)), ((-0.50, 0.85), (0.50, -0.85))],
    "algiz":    [((0.0, -1.0), (0.0, 1.0)), ((0.0, 0.15), (-0.58, 0.88)), ((0.0, 0.15), (0.58, 0.88))],
    "sowilo":   [((-0.45, 0.92), (0.45, 0.15)), ((0.45, 0.15), (-0.45, -0.15)), ((-0.45, -0.15), (0.45, -0.92))],
    "tiwaz":    [((0.0, -1.0), (0.0, 1.0)), ((0.0, 1.0), (-0.58, 0.32)), ((0.0, 1.0), (0.58, 0.32))],
    "berkano":  [((-0.38, -1.0), (-0.38, 1.0)), ((-0.38, 1.0), (0.45, 0.45)), ((0.45, 0.45), (-0.38, 0.0)), ((-0.38, 0.0), (0.45, -0.45)), ((0.45, -0.45), (-0.38, -1.0))],
    "mannaz":   [((-0.48, -1.0), (-0.48, 1.0)), ((0.48, -1.0), (0.48, 1.0)), ((-0.48, 1.0), (0.48, 0.05)), ((0.48, 1.0), (-0.48, 0.05))],
    "ingwaz":   [((0.0, 0.85), (0.52, 0.0)), ((0.52, 0.0), (0.0, -0.85)), ((0.0, -0.85), (-0.52, 0.0)), ((-0.52, 0.0), (0.0, 0.85))],
    "dagaz":    [((-0.52, -0.90), (-0.52, 0.90)), ((0.52, -0.90), (0.52, 0.90)), ((-0.52, 0.90), (0.52, -0.90)), ((-0.52, -0.90), (0.52, 0.90))],
    "othala":   [((0.0, 0.95), (0.55, 0.22)), ((0.55, 0.22), (-0.48, -0.95)), ((0.0, 0.95), (-0.55, 0.22)), ((-0.55, 0.22), (0.48, -0.95))],
}


def _make_flat_glyph_strokes(
    glyph_name: str,
    half_w: float,
    half_h: float,
    stroke_hw: float,
    h_bot: float,
    h_top: float,
    v_cut: bool = False,
) -> List[mf.Manifold]:
    strokes = ELDER_FUTHARK.get(glyph_name.lower(), ELDER_FUTHARK["othala"])
    parts: List[mf.Manifold] = []
    for (ax, az), (bx, bz) in strokes:
        p0 = np.array([ax * half_w, az * half_h], dtype=np.float64)
        p1 = np.array([bx * half_w, bz * half_h], dtype=np.float64)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L < 1e-3:
            continue
        t = d / L
        n_p = np.array([-t[1], t[0]])
        q0 = p0 - t * (stroke_hw * 0.45)
        q1 = p1 + t * (stroke_hw * 0.45)
        w_b = stroke_hw * (0.20 if v_cut else 1.08)
        w_t = stroke_hw * (1.35 if v_cut else 0.72)
        r_b = np.array([
            [q0[0] - n_p[0] * w_b, q0[1] - n_p[1] * w_b, h_bot],
            [q1[0] - n_p[0] * w_b, q1[1] - n_p[1] * w_b, h_bot],
            [q1[0] + n_p[0] * w_b, q1[1] + n_p[1] * w_b, h_bot],
            [q0[0] + n_p[0] * w_b, q0[1] + n_p[1] * w_b, h_bot],
        ])
        r_t = np.array([
            [q0[0] - n_p[0] * w_t, q0[1] - n_p[1] * w_t, h_top],
            [q1[0] - n_p[0] * w_t, q1[1] - n_p[1] * w_t, h_top],
            [q1[0] + n_p[0] * w_t, q1[1] + n_p[1] * w_t, h_top],
            [q0[0] + n_p[0] * w_t, q0[1] + n_p[1] * w_t, h_top],
        ])
        parts.append(loft_rings_manifold([r_b, r_t], cap_ends=True, closed_loop=False, name="rune_stroke"))
    return parts


def project_runic_band_on_dome(
    surf: ShieldDomeSurface,
    rune_names: Sequence[str],
    u_positions: Optional[Sequence[Tuple[float, float, float]]] = None,
    ring_radius: Optional[float] = None,
    u0: float = 0.0,
    v0: float = 0.0,
    half_w: float = 7.5,
    half_h: float = 12.0,
    stroke_hw: float = 1.9,
    h_base: float = 0.0,
    relief_h: float = 3.2,
    cut_mode: bool = False,
) -> mf.Manifold:
    """
    Wrap crisp Elder Futhark runes onto `surf` either as raised beveled reliefs (`cut_mode=False`)
    OR 45° V-groove engraving cutters (`cut_mode=True`).
      - Pass `ring_radius` to arrange runes radially around `(u0, v0)` upright along tangents!
      - Or pass `u_positions = [(u, v, rot_deg), ...]` for arbitrary rim/panel layouts!
    """
    placements: List[Tuple[float, float, float]] = []
    if u_positions is not None:
        placements = list(u_positions)
    elif ring_radius is not None:
        n = len(rune_names)
        for k in range(n):
            ang = 2.0 * math.pi * k / max(1, n) + math.pi * 0.5
            pu = u0 + ring_radius * math.cos(ang)
            pv = v0 + ring_radius * math.sin(ang)
            rot_deg = math.degrees(ang) - 90.0
            placements.append((pu, pv, rot_deg))
    else:
        return mf.Manifold()

    flat_all: List[mf.Manifold] = []
    h_bot = h_base - (abs(relief_h) if cut_mode else 2.0)
    h_top = h_base + (4.2 if cut_mode else abs(relief_h))
    for rname, (pu, pv, rdeg) in zip(rune_names, placements):
        strokes = _make_flat_glyph_strokes(rname, half_w, half_h, stroke_hw, h_bot, h_top, v_cut=cut_mode)
        if not strokes:
            continue
        g = batch_union(strokes)
        if abs(rdeg) > 1e-3:
            g = g.rotate([0.0, 0.0, float(rdeg)])
        flat_all.append(g.translate([float(pu), float(pv), 0.0]))
    if not flat_all:
        return mf.Manifold()
    return surf.warp_flat(batch_union(flat_all), max_edge=4.0)


def project_heraldic_fleur_on_dome(
    surf: ShieldDomeSurface,
    u0: float = 0.0,
    v0: float = 0.0,
    scale: float = 1.0,
    h_base: float = 2.6,
    relief_h: float = 8.5,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    """Sculpted cathedral heraldic fleur-de-lis wrapped seamlessly onto `surf`."""
    s = float(scale)
    # Central lancet spear petal
    center_p = [(0.0, 56.0 * s), (12.0 * s, 26.0 * s), (10.0 * s, -4.0 * s), (4.5 * s, -22.0 * s), (0.0, -34.0 * s),
                (-4.5 * s, -22.0 * s), (-10.0 * s, -4.0 * s), (-12.0 * s, 26.0 * s)]
    c_cs = mf.CrossSection([ensure_ccw_2d(center_p)])
    c_m = batch_union([
        mf.Manifold.extrude(c_cs, relief_h * 0.65).translate([0.0, 0.0, -2.5]),
        mf.Manifold.extrude(c_cs.offset(-2.6 * s, mf.JoinType.Miter), relief_h * 0.35).translate([0.0, 0.0, relief_h * 0.65 - 2.6]),
    ])
    # Side curled acanthus wing petals via curved Bezier sweeps
    parts_f = [c_m]
    for sx in (-1.0, 1.0):
        w_pts = sample_bezier_2d(
            [sx * 4.0 * s, -6.0 * s],
            [sx * 24.0 * s, 28.0 * s],
            [sx * 42.0 * s, 14.0 * s],
            [sx * 28.0 * s, -12.0 * s],
            n=18,
        )
        t_u = np.linspace(0.0, 1.0, 18)
        ws = (7.2 - 3.6 * t_u) * s
        hs = (relief_h * 0.68 - 2.2 * t_u)
        # Build flat-space swept wing
        rings = []
        sec = _sweep_section_2d("gothic_keel")
        for i in range(18):
            tv = w_pts[min(i + 1, 17)] - w_pts[max(i - 1, 0)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            bv = np.array([-tv[1], tv[0], 0.0])
            nv = np.array([0.0, 0.0, 1.0])
            p3 = np.array([w_pts[i, 0], w_pts[i, 1], relief_h * 0.32 - 1.5])
            rings.append(p3[None, :] + (sec[:, 0:1] * ws[i]) * bv[None, :] + (sec[:, 1:2] * hs[i]) * nv[None, :])
        parts_f.append(loft_rings_manifold(rings, cap_ends=True, name="fleur_wing"))
        # Lower curled spur
        sp_pts = np.array([[0.0, -10.0 * s], [sx * 16.0 * s, -28.0 * s], [sx * 11.0 * s, -36.0 * s]])
        sp_b = sample_bezier_2d(sp_pts[0], [sx * 14.0 * s, -16.0 * s], sp_pts[1], sp_pts[2], n=12)
        rings_s = []
        for i in range(12):
            tv = sp_b[min(i + 1, 11)] - sp_b[max(i - 1, 0)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            bv = np.array([-tv[1], tv[0], 0.0])
            p3 = np.array([sp_b[i, 0], sp_b[i, 1], relief_h * 0.25 - 1.5])
            rings_s.append(p3[None, :] + (sec[:, 0:1] * (4.4 - 2.0 * i / 11) * s) * bv[None, :] + (sec[:, 1:2] * (relief_h * 0.5)) * np.array([[0.0, 0.0, 1.0]]))
        parts_f.append(loft_rings_manifold(rings_s, cap_ends=True, name="fleur_spur"))
    # Horizontal binding clasp bar
    band = mf.Manifold.cube([36.0 * s, 9.0 * s, relief_h * 0.85 + 2.5], center=True).translate([0.0, -8.0 * s, relief_h * 0.35 - 1.2])
    parts_f.append(band)
    fleur = batch_union(parts_f)
    if abs(rot_deg) > 1e-3:
        fleur = fleur.rotate([0.0, 0.0, float(rot_deg)])
    return surf.warp_flat(fleur.translate([u0, v0, h_base]), max_edge=5.0)


def project_dwarven_anvil_crest_on_dome(
    surf: ShieldDomeSurface,
    u0: float = 0.0,
    v0: float = -155.0,
    scale: float = 1.0,
    h_base: float = 2.0,
    relief_h: float = 10.5,
) -> mf.Manifold:
    """Bold chiseled angular Dwarven anvil & stepped geometric heraldic crest wrapped onto `surf`."""
    s = float(scale)
    anvil_poly = [
        (-52.0 * s, 32.0 * s), (58.0 * s, 32.0 * s), (82.0 * s, 18.0 * s),
        (46.0 * s, 6.0 * s), (28.0 * s, -6.0 * s), (22.0 * s, -28.0 * s),
        (44.0 * s, -44.0 * s), (44.0 * s, -54.0 * s), (-44.0 * s, -54.0 * s),
        (-44.0 * s, -44.0 * s), (-22.0 * s, -28.0 * s), (-28.0 * s, -6.0 * s),
        (-50.0 * s, 8.0 * s), (-56.0 * s, 26.0 * s),
    ]
    cs = mf.CrossSection([ensure_ccw_2d(anvil_poly)])
    parts = [
        mf.Manifold.extrude(cs, relief_h * 0.58 + 3.0).translate([0.0, 0.0, -3.0]),
        mf.Manifold.extrude(cs.offset(-3.5 * s, mf.JoinType.Miter), relief_h * 0.42).translate([0.0, 0.0, relief_h * 0.58]),
    ]
    # Center recessed diamond & raised brass stud on anvil waist
    stud = revolve_profile_rz([(0.0, -2.0), (11.0 * s, -2.0), (11.0 * s, relief_h + 2.0), (5.5 * s, relief_h + 5.0), (0.0, relief_h + 6.0)], segs=8)
    parts.append(stud.translate([0.0, -8.0 * s, 0.0]))
    return surf.warp_flat(batch_union(parts).translate([u0, v0, h_base]), max_edge=5.5)


def project_rose_medallion_on_dome(
    surf: ShieldDomeSurface,
    u0: float = 0.0,
    v0: float = 20.0,
    outer_r: float = 136.0,
    inner_r: float = 74.0,
    n_petals: int = 12,
    h_base: float = 2.6,
    relief_h: float = 9.0,
) -> mf.Manifold:
    """Concentric sculpted Gothic cathedral rose-window tracery ring wrapped seamlessly onto `surf`."""
    parts: List[mf.Manifold] = []
    tb = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
    for r_ring, hw, hh in (
        (outer_r, 6.2, relief_h * 0.72),
        (outer_r - 11.0, 3.0, relief_h * 0.52),
        (inner_r, 5.4, relief_h * 0.70),
    ):
        uv_r = np.column_stack([u0 + r_ring * np.cos(tb), v0 + r_ring * np.sin(tb)])
        parts.append(surf.sweep_curve_on_surface(uv_r, h_base + 2.0, hw, hh, profile="cnc_chamfer", closed_loop=True))

    # Radial trefoil spokes & pointed Gothic petal lobes
    for k in range(n_petals):
        ang = 2.0 * math.pi * k / n_petals
        ang_next = 2.0 * math.pi * (k + 0.5) / n_petals
        rs = np.linspace(inner_r - 4.0, outer_r - 4.0, 12)
        uv_sp = np.column_stack([u0 + rs * math.cos(ang), v0 + rs * np.sin(ang)])
        parts.append(surf.sweep_curve_on_surface(uv_sp, h_base + 2.0, 3.8, relief_h * 0.58, profile="gothic_keel"))
        # Pointed lancet petal arch bridging each pair of spokes!
        r_mid = 0.5 * (inner_r + outer_r) + 8.0
        p_l = [u0 + (outer_r - 22.0) * math.cos(ang), v0 + (outer_r - 22.0) * math.sin(ang)]
        p_r = [u0 + (outer_r - 22.0) * math.cos(ang + 2.0 * math.pi / n_petals), v0 + (outer_r - 22.0) * math.sin(ang + 2.0 * math.pi / n_petals)]
        p_tip = [u0 + (outer_r - 4.0) * math.cos(ang_next), v0 + (outer_r - 4.0) * math.sin(ang_next)]
        c1 = sample_bezier_2d(p_l, [u0 + r_mid * math.cos(ang + 0.08), v0 + r_mid * math.sin(ang + 0.08)], p_tip, p_tip, 10)
        c2 = sample_bezier_2d(p_r, [u0 + r_mid * math.cos(ang + 2.0 * math.pi / n_petals - 0.08), v0 + r_mid * math.sin(ang + 2.0 * math.pi / n_petals - 0.08)], p_tip, p_tip, 10)
        parts.append(surf.sweep_curve_on_surface(c1, h_base + 1.8, 2.8, relief_h * 0.52, profile="gothic_keel"))
        parts.append(surf.sweep_curve_on_surface(c2, h_base + 1.8, 2.8, relief_h * 0.52, profile="gothic_keel"))

    # Goldsmith beaded halo ring along outer rose rim
    bead_uvs = [(u0 + outer_r * math.cos(2.0 * math.pi * (k + 0.5) / (n_petals * 2)), v0 + outer_r * math.sin(2.0 * math.pi * (k + 0.5) / (n_petals * 2))) for k in range(n_petals * 2)]
    parts.append(project_corner_dome_rivets_on_dome(surf, bead_uvs, h_base=h_base + relief_h * 0.72, rivet_r=3.8, rivet_h=3.6, style="dome"))
    return batch_union(parts)


def project_norse_cross_straps_on_dome(
    surf: ShieldDomeSurface,
    r_inner: float = 82.0,
    r_outer: float = 276.0,
    strap_half_w: float = 19.0,
    strap_h: float = 6.2,
    n_arms: int = 4,
    phase_deg: float = 0.0,
) -> mf.Manifold:
    """Bold forged riveted hammered-iron radiating cross-straps with corner dome rivets."""
    parts: List[mf.Manifold] = []
    riv_pts: List[Tuple[float, float]] = []
    for k in range(n_arms):
        ang = math.radians(phase_deg + 360.0 * k / n_arms)
        ca, sa = math.cos(ang), math.sin(ang)
        na, nb = -sa, ca
        # Tapered trapezoid iron strap widening slightly at outer rim clamp end
        p_poly = [
            (r_inner * ca - strap_half_w * 0.85 * na, r_inner * sa - strap_half_w * 0.85 * nb),
            (r_outer * ca - strap_half_w * 1.12 * na, r_outer * sa - strap_half_w * 1.12 * nb),
            (r_outer * ca + strap_half_w * 1.12 * na, r_outer * sa + strap_half_w * 1.12 * nb),
            (r_inner * ca + strap_half_w * 0.85 * na, r_inner * sa + strap_half_w * 0.85 * nb),
        ]
        cs = mf.CrossSection([ensure_ccw_2d(p_poly)])
        strap = batch_union([
            mf.Manifold.extrude(cs, strap_h * 0.65 + 3.0).translate([0.0, 0.0, -3.0]),
            mf.Manifold.extrude(cs.offset(-2.8, mf.JoinType.Miter), strap_h * 0.35).translate([0.0, 0.0, strap_h * 0.65 - 0.1]),
        ])
        parts.append(surf.warp_flat(strap, max_edge=7.5))
        # Central forged ridge spine down each cross-strap + subtle hammered peen rivets along edges
        rs_s = np.linspace(r_inner + 4.0, r_outer - 6.0, 14)
        uv_s = np.column_stack([rs_s * ca, rs_s * sa])
        parts.append(surf.sweep_curve_on_surface(uv_s, strap_h - 0.1, 4.8, 2.8, profile="beveled_bar", taper_ends=True))
        # Subtle raised twin edge bevel lips framing each strap
        for sgn_e in (-1.0, 1.0):
            uv_e = np.column_stack([rs_s * ca + sgn_e * strap_half_w * 0.80 * na, rs_s * sa + sgn_e * strap_half_w * 0.80 * nb])
            parts.append(surf.sweep_curve_on_surface(uv_e, strap_h - 0.4, 2.4, 2.6, profile="cnc_chamfer", taper_ends=True))
        for rr in (r_inner + 24.0, 0.5 * (r_inner + r_outer), r_outer - 24.0):
            for sgn in (-1.0, 1.0):
                riv_pts.append((rr * ca + sgn * strap_half_w * 0.54 * na, rr * sa + sgn * strap_half_w * 0.54 * nb))
    parts.append(project_corner_dome_rivets_on_dome(surf, riv_pts, h_base=strap_h - 0.6, rivet_r=4.6, rivet_h=4.0, style="dome"))
    return batch_union(parts)


# ==============================================================================
# 6. REUSABLE SHIELD CHASSIS LEGO PARTS
# ==============================================================================
def lego_shield_dome_shell(
    surf: ShieldDomeSurface,
    outline_uv: Sequence[Tuple[float, float]],
    thickness_mm: float = 12.0,
    front_bevel_xy: float = 2.8,
    front_bevel_h: float = 2.6,
    back_bevel_xy: float = 2.4,
    back_bevel_h: float = 2.2,
    nu: int = 56,
    nv: int = 64,
) -> mf.Manifold:
    """Primary watertight doubly-curved shield hull (zero ear-clipping banding!)."""
    arr = np.asarray(outline_uv, dtype=np.float64)
    pad = 26.0
    sheet = surf.build_smooth_dome_sheet(
        float(arr[:, 0].min()) - pad, float(arr[:, 0].max()) + pad,
        float(arr[:, 1].min()) - pad, float(arr[:, 1].max()) + pad,
        h_back=-thickness_mm, h_front=0.0, nu=nu, nv=nv,
    )
    slab = surf.build_flat_beveled_slab(
        outline_uv, h_back=-thickness_mm - 0.2, h_front=0.2,
        front_bevel_xy=front_bevel_xy, front_bevel_h=front_bevel_h,
        back_bevel_xy=back_bevel_xy, back_bevel_h=back_bevel_h,
    )
    return sheet ^ surf.warp_flat(slab, max_edge=10.5)


def lego_shield_riveted_rim_band(
    surf: ShieldDomeSurface,
    outline_uv: Sequence[Tuple[float, float]],
    rim_width: float = 24.0,
    out_flare: float = 4.0,
    h_back: float = -14.0,
    h_front: float = 9.5,
    stepped: bool = True,
    rivet_count: int = 24,
    rivet_r: float = 5.4,
    rivet_h: float = 4.8,
    rivet_style: str = "dome",
    staple_clamps: int = 0,
    clamp_w: float = 26.0,
    clamp_in: float = 42.0,
    max_edge: float = 7.5,
) -> mf.Manifold:
    """Stepped architectural perimeter rim binding + proud rivets + optional forged staple clamps."""
    cs_base = mf.CrossSection([ensure_ccw_2d(outline_uv)])
    ring_main = cs_base.offset(out_flare, mf.JoinType.Miter) - cs_base.offset(-rim_width, mf.JoinType.Miter)
    h_mid = h_front - (3.4 if stepped else 1.8)
    layers: List[mf.Manifold] = [mf.Manifold.extrude(ring_main, h_mid - h_back).translate([0.0, 0.0, h_back])]
    if stepped:
        r_c = cs_base.offset(out_flare - 2.6, mf.JoinType.Miter) - cs_base.offset(-(rim_width - 3.6), mf.JoinType.Miter)
        if not r_c.is_empty():
            layers.append(mf.Manifold.extrude(r_c, (h_front - 1.4) - (h_mid - 0.3)).translate([0.0, 0.0, h_mid - 0.3]))
        r_t = cs_base.offset(out_flare - 5.2, mf.JoinType.Miter) - cs_base.offset(-(rim_width - 6.2), mf.JoinType.Miter)
        if not r_t.is_empty():
            layers.append(mf.Manifold.extrude(r_t, 1.8).translate([0.0, 0.0, h_front - 1.8]))
    parts = [surf.warp_flat(batch_union(layers), max_edge=max_edge)]

    if rivet_count > 0:
        r_uv = sample_perimeter_points(outline_uv, rivet_count, inset_mm=0.5 * (rim_width - out_flare), phase_frac=0.5 / rivet_count)
        parts.append(project_corner_dome_rivets_on_dome(surf, r_uv, h_base=h_front - 0.6, rivet_r=rivet_r, rivet_h=rivet_h, style=rivet_style))

    if staple_clamps > 0:
        poly = resample_closed_polygon(outline_uv, max_step=6.0)
        diffs = np.roll(poly, -1, axis=0) - poly
        lens = np.linalg.norm(diffs, axis=1)
        cum = np.concatenate([[0.0], np.cumsum(lens)])
        perim = float(cum[-1])
        c_parts: List[mf.Manifold] = []
        for k in range(staple_clamps):
            s = (k / staple_clamps) * perim
            idx = int(np.searchsorted(cum, s, side="right") - 1) % len(poly)
            p = poly[idx]
            tv = poly[(idx + 1) % len(poly)] - poly[(idx - 1) % len(poly)]
            tv /= max(float(np.linalg.norm(tv)), 1e-9)
            n_in = np.array([-tv[1], tv[0]])
            hw0, hw1 = clamp_w * 0.56, clamp_w * 0.40
            c_poly = [
                p - (out_flare + 3.5) * n_in - hw0 * tv,
                p - (out_flare + 3.5) * n_in + hw0 * tv,
                p + clamp_in * n_in + hw1 * tv,
                p + (clamp_in + 8.0) * n_in,
                p + clamp_in * n_in - hw1 * tv,
            ]
            cs_c = mf.CrossSection([ensure_ccw_2d(c_poly)])
            c_parts.append(mf.Manifold.extrude(cs_c, (h_front + 2.2) - (h_back - 2.0)).translate([0.0, 0.0, h_back - 2.0]))
            cs_top = cs_c.offset(-2.2, mf.JoinType.Miter)
            if not cs_top.is_empty():
                c_parts.append(mf.Manifold.extrude(cs_top, 2.8).translate([0.0, 0.0, h_front + 1.4]))
            for d_r in (clamp_in * 0.40, clamp_in * 0.78):
                pr = p + d_r * n_in
                riv = revolve_profile_rz([(0.0, h_front), (4.8, h_front), (4.4, h_front + 5.2), (2.5, h_front + 7.6), (0.0, h_front + 8.4)], segs=12)
                c_parts.append(riv.translate([float(pr[0]), float(pr[1]), 0.0]))
        parts.append(surf.warp_flat(batch_union(c_parts), max_edge=6.0))
    return batch_union(parts)


def lego_shield_umbo_boss(
    surf: ShieldDomeSurface,
    style: str = "viking_fluted",
    u0: float = 0.0,
    v0: float = 0.0,
    flange_r: float = 92.0,
    dome_r: float = 64.0,
    dome_h: float = 56.0,
    n_flutes: int = 8,
    n_rivets: int = 8,
    rivet_r: float = 5.6,
    rivet_h: float = 5.2,
    spike_tip: bool = True,
    twist_rad: float = 0.24,
) -> mf.Manifold:
    """
    Reusable Forged Center Shield Umbo Boss (`viking_fluted`, `dwarven_octagonal`, `gothic_rose`).
    Seated `-8.0 mm` deep into the shield dome so unions are 100% solid and watertight.
    """
    if style == "dwarven_octagonal":
        # Flat-front 22.5°-rotated octagonal terraced forge boss + recessed collar + sharp truncated pyramid
        rz_oct = [
            (0.0, -9.0), (flange_r, -9.0), (flange_r, 6.0), (flange_r - 5.0, 10.5),
            (dome_r + 10.0, 11.0), (dome_r + 4.0, 16.5), (dome_r, 24.0),
            (dome_r * 0.68, dome_h - 6.0), (dome_r * 0.34, dome_h), (0.0, dome_h),
        ]
        body = revolve_profile_rz(rz_oct, segs=8).rotate([0.0, 0.0, 22.5])
        # Subtle recessed outer octagonal step bezel between flange & dome
        step_ring = (
            revolve_profile_rz([(0.0, 6.0), (dome_r + 15.0, 6.0), (dome_r + 15.0, 11.2), (dome_r + 6.0, 14.5), (0.0, 14.5)], segs=8)
            - revolve_profile_rz([(0.0, 5.0), (dome_r + 2.0, 5.0), (dome_r + 2.0, 16.0), (0.0, 16.0)], segs=8)
        ).rotate([0.0, 0.0, 22.5])
        parts = [body, step_ring]
        # 8 crisp radial angled corner gusset ribs climbing each octagon arris!
        for k in range(8):
            ang = math.radians(22.5 + 45.0 * k)
            ca, sa = math.cos(ang), math.sin(ang)
            pts = np.column_stack([
                np.linspace(dome_r * 0.28, flange_r - 6.0, 10) * ca,
                np.linspace(dome_r * 0.28, flange_r - 6.0, 10) * sa,
                np.linspace(dome_h - 2.0, 8.0, 10),
            ])
            sec = _sweep_section_2d("beveled_bar")
            rings = []
            for i in range(10):
                tv = pts[min(i + 1, 9)] - pts[max(i - 1, 0)]
                tv /= max(float(np.linalg.norm(tv)), 1e-9)
                bv = np.cross(np.array([0.0, 0.0, 1.0]), tv)
                bv /= max(float(np.linalg.norm(bv)), 1e-9)
                nv = np.cross(tv, bv)
                nv /= max(float(np.linalg.norm(nv)), 1e-9)
                rings.append(pts[i][None, :] + (sec[:, 0:1] * 4.4) * bv[None, :] + (sec[:, 1:2] * 3.8) * nv[None, :])
            parts.append(loft_rings_manifold(rings, cap_ends=True, name=f"oct_rib_{k}"))
        r_riv = 0.5 * (flange_r * 0.92 + dome_r + 8.0)
        for k in range(n_rivets):
            ang = math.radians(45.0 * k)
            riv = revolve_profile_rz([(0.0, 0.0), (rivet_r, 0.0), (rivet_r, 11.5), (rivet_r * 0.5, 14.5), (0.0, 15.2)], segs=8)
            parts.append(riv.translate([r_riv * math.cos(ang), r_riv * math.sin(ang), 0.0]))
        return surf.warp_flat(batch_union(parts).translate([u0, v0, 0.0]), max_edge=6.0)

    if style == "gothic_rose":
        rz_g = [
            (0.0, -9.0), (flange_r, -9.0), (flange_r, 5.5), (flange_r - 5.0, 9.5),
            (dome_r + 4.0, 10.0), (dome_r, 16.5), (dome_r * 0.80, dome_h * 0.58),
            (dome_r * 0.36, dome_h - 4.0), (0.0, dome_h + (8.0 if spike_tip else 0.0)),
        ]
        parts = [revolve_profile_rz(rz_g, segs=12)]
        # Crisp 8-point star-gothic keel ribs radiating down the boss!
        for k in range(n_flutes):
            ang = 2.0 * math.pi * k / n_flutes
            ts = np.linspace(0.0, 1.0, 16)
            rs = (dome_r + 3.0) * (1.0 - 0.86 * ts)
            hs = 10.0 + (dome_h - 9.0) * np.sin(0.5 * math.pi * ts) ** 0.92 + 2.5 * np.sin(math.pi * ts)
            pts = np.column_stack([rs * np.cos(ang), rs * np.sin(ang), hs])
            sec = _sweep_section_2d("gothic_keel")
            rings = []
            for i in range(16):
                tv = pts[min(i + 1, 15)] - pts[max(i - 1, 0)]
                tv /= max(float(np.linalg.norm(tv)), 1e-9)
                bv = np.cross(np.array([0.0, 0.0, 1.0]), tv)
                bl = float(np.linalg.norm(bv))
                bv = bv / bl if bl > 1e-6 else np.array([1.0, 0.0, 0.0])
                nv = np.cross(tv, bv)
                nv /= max(float(np.linalg.norm(nv)), 1e-9)
                rings.append(pts[i][None, :] + (sec[:, 0:1] * (4.6 * (1.0 - 0.52 * ts[i]))) * bv[None, :] + (sec[:, 1:2] * (4.2 * (1.0 - 0.42 * ts[i]))) * nv[None, :])
            parts.append(loft_rings_manifold(rings, cap_ends=True, name=f"goth_boss_rib_{k}"))
        r_riv = 0.5 * (flange_r + dome_r + 2.0)
        for k in range(n_rivets):
            ang = 2.0 * math.pi * (k + 0.5) / n_rivets
            riv = revolve_profile_rz([(0.0, 0.0), (rivet_r, 0.0), (rivet_r * 0.9, 9.2), (rivet_r * 0.45, 12.2), (0.0, 13.0)], segs=12)
            parts.append(riv.translate([r_riv * math.cos(ang), r_riv * math.sin(ang), 0.0]))
        return surf.warp_flat(batch_union(parts).translate([u0, v0, 0.0]), max_edge=6.0)

    # Default: museum-grade softly forged spiral-fluted Viking iron umbo boss (NO sharp turbine shark fins!)
    # Built as a smooth high-resolution revolved hemispherical dome with subtle sinusoidal swirl flutes!
    rz_flange = [
        (0.0, -10.0), (flange_r, -10.0), (flange_r, 5.2), (flange_r - 4.5, 8.8),
        (dome_r + 6.5, 9.6), (dome_r + 2.0, 14.0), (0.0, 14.0),
    ]
    parts = [revolve_profile_rz(rz_flange, segs=72)]
    # Smooth high-resolution hemispherical dome bowl with subtle forged swirl flutes (`amp=2.6mm`)
    n_rad = 26
    n_th = 96
    ths_u = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    rs_norm = np.linspace(0.0, 1.0, n_rad)  # 0 = apex, 1 = dome skirt
    h_base_dome = 9.0
    h_span_dome = dome_h - h_base_dome
    rings_u: List[np.ndarray] = []
    # Top apex cap ring (tiny radius prevents degenerate zero-area pole!)
    for idx_r, rn in enumerate(rs_norm):
        r_ring = max(0.8, dome_r * math.sin(0.5 * math.pi * rn))
        h_ring = h_base_dome + h_span_dome * math.cos(0.5 * math.pi * rn) ** 0.90
        if spike_tip and rn < 0.14:
            h_ring += 11.0 * (1.0 - rn / 0.14) ** 1.3
        # Gentle shallow forged spiral flutes fading cleanly to 0 at BOTH apex and skirt!
        env = math.sin(math.pi * rn) ** 1.25
        phase = n_flutes * (ths_u + twist_rad * (1.0 - rn) * 1.4)
        flute_off = 2.65 * env * (0.55 * np.cos(phase) + 0.15 * np.cos(2.0 * phase)) if n_flutes > 0 else 0.0
        # Subtle organic hand-forged hammer ripple
        hammer = 0.35 * env * np.sin(5.0 * ths_u + 8.0 * rn) * np.cos(3.0 * ths_u - 6.0 * rn)
        rr = r_ring + flute_off + hammer
        rings_u.append(np.column_stack([rr * np.cos(ths_u), rr * np.sin(ths_u), np.full(n_th, h_ring)]))
    # Close bottom slightly inside flange
    rings_u.append(np.column_stack([dome_r * 0.98 * np.cos(ths_u), dome_r * 0.98 * np.sin(ths_u), np.full(n_th, -4.0)]))
    parts.append(loft_rings_manifold(rings_u, cap_ends=True, closed_loop=False, name="viking_soft_fluted_dome"))
    r_riv = 0.5 * (flange_r + dome_r + 3.0)
    for k in range(n_rivets):
        ang = 2.0 * math.pi * (k + 0.5) / n_rivets
        riv = revolve_profile_rz([(0.0, 0.0), (rivet_r, 0.0), (rivet_r * 0.92, 9.5), (rivet_r * 0.50, 13.0), (0.0, 13.8)], segs=14)
        parts.append(riv.translate([r_riv * math.cos(ang), r_riv * math.sin(ang), 0.0]))
    return surf.warp_flat(batch_union(parts).translate([u0, v0, 0.0]), max_edge=6.0)


def _build_foundry_mark_plaque(
    surf: ShieldDomeSurface,
    u0: float,
    v0: float,
    h_rear: float,
    shield_width_mm: float = 38.0,
    plaque_thick: float = 3.0,
    relief_h: float = 1.65,
) -> mf.Manifold:
    """
    Embed the official `COSPLAY / DAD 3D` Armorer's Shield Foundry Maker's Mark (>= 20 mm)
    with mirrored `-u` image X so it reads LEFT-TO-RIGHT upright from the rear view (`+Y`).
    """
    img, _, _ = mm_mod.make_full_stamp_mask(px_per_mm=10.0)
    arr = np.asarray(img, dtype=np.float64) / 255.0
    # Crop tight bounding box around shield mask
    ys, xs = np.where(arr > 0.2)
    if len(ys) == 0:
        return mf.Manifold()
    arr = arr[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    H_i, W_i = arr.shape
    art_w = float(shield_width_mm)
    art_h = art_w * (H_i / max(1.0, float(W_i)))
    cw, ch = art_w + 8.0, art_h + 8.0
    nx, ny = 64, max(48, int(round(64 * ch / cw)))
    xs_g = np.linspace(-0.5 * cw, 0.5 * cw, nx)
    ys_g = np.linspace(-0.5 * ch, 0.5 * ch, ny)
    XX, YY = np.meshgrid(xs_g, ys_g, indexing="ij")

    # Mirrored `-XX` so viewing from rear `+Y` reads left-to-right upright!
    fx = ((0.5 * art_w - XX) / art_w) * (W_i - 1)
    fy = ((0.5 * art_h - YY) / art_h) * (H_i - 1)
    valid = (fx >= 0.0) & (fx < W_i - 1.001) & (fy >= 0.0) & (fy < H_i - 1.001)
    rel = np.zeros_like(XX)
    if np.any(valid):
        x0 = np.floor(fx[valid]).astype(np.int32)
        y0 = np.floor(fy[valid]).astype(np.int32)
        tx = fx[valid] - x0
        ty = fy[valid] - y0
        rel[valid] = (
            (1.0 - tx) * (1.0 - ty) * arr[y0, x0]
            + tx * (1.0 - ty) * arr[y0, x0 + 1]
            + (1.0 - tx) * ty * arr[y0 + 1, x0]
            + tx * ty * arr[y0 + 1, x0 + 1]
        ) * relief_h

    chamf = np.clip(np.minimum(0.5 * cw - np.abs(XX), 0.5 * ch - np.abs(YY)) / 2.2, 0.0, 1.0)
    h_bot = (h_rear + 0.6) - (plaque_thick + 0.6) * chamf - rel * chamf
    h_top = np.full_like(XX, h_rear + 3.4)

    N = nx * ny
    verts = np.vstack([
        np.column_stack([(u0 + XX).ravel(), (v0 + YY).ravel(), h_bot.ravel()]),
        np.column_stack([(u0 + XX).ravel(), (v0 + YY).ravel(), h_top.ravel()]),
    ]).astype(np.float32)

    idx = np.arange(N, dtype=np.uint32).reshape(nx, ny)
    i00, i10, i11, i01 = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    t00, t10, t11, t01 = i00 + N, i10 + N, i11 + N, i01 + N
    tris = [
        np.column_stack([t00, t10, t11]),
        np.column_stack([t00, t11, t01]),
        np.column_stack([i00, i11, i10]),
        np.column_stack([i00, i01, i11]),
    ]

    def _w(bl: np.ndarray, tl: np.ndarray) -> List[np.ndarray]:
        return [np.column_stack([bl[:-1], bl[1:], tl[1:]]), np.column_stack([bl[:-1], tl[1:], tl[:-1]])]

    tris.extend(_w(idx[:, 0], idx[:, 0] + N))
    tris.extend(_w(idx[-1, :], idx[-1, :] + N))
    tris.extend(_w(idx[::-1, -1], idx[::-1, -1] + N))
    tris.extend(_w(idx[0, ::-1], idx[0, ::-1] + N))
    m_flat = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=np.vstack(tris).astype(np.uint32)))
    return surf.warp_flat(m_flat, max_edge=0.0) if not m_flat.is_empty() else mf.Manifold()


def lego_shield_rear_forearm_straps(
    shield_body: mf.Manifold,
    surf: ShieldDomeSurface,
    mode: str = "forearm_straps",
    hull_thickness: float = 12.0,
    u0: float = 0.0,
    v0: float = 0.0,
    span_x: float = 190.0,
    span_z: float = 240.0,
    bowl_depth: float = 28.0,
    mark_uv: Optional[Tuple[float, float]] = None,
    add_foundry_mark: bool = True,
) -> mf.Manifold:
    """
    Adult-wearable rear concave shield ergonomics:
      - `"forearm_straps"` : Dual parallel forearm enarme strap bridges + vertical gloved hand-grip
        bar + non-colliding outer structural ribs + official `COSPLAY / DAD 3D` Mark (`40 mm`).
      - `"center_grip"` : Protected hollowed fist-bowl behind Viking umbo + vertical handle bar +
        4 diagonal bracing battens + optional twin wrist stabilizers + Foundry Mark (`38 mm`).
    """
    body = shield_body
    h_rear = -float(hull_thickness)

    def _strap_bridge(uc: float, vc_b: float, strap_w: float = 50.0, arch_h: float = 19.0) -> mf.Manifold:
        n_s = 26
        ts = np.linspace(-1.0, 1.0, n_s)
        y_loc = ts * (strap_w * 0.5 + 20.0)
        arg = np.clip(0.5 * math.pi * ts / 0.68, -0.5 * math.pi, 0.5 * math.pi)
        lift = np.where(np.abs(ts) < 0.68, np.maximum(0.0, np.cos(arg)) ** 0.62, 0.0)
        h_loc = h_rear + 5.5 - (arch_h + 8.5) * lift
        arch = surf.sweep_curve_on_surface(np.column_stack([np.full(n_s, uc), vc_b + y_loc]), h_loc, half_w=13.0, half_h=5.8, profile="cnc_chamfer")
        feet = []
        for s_end in (-1.0, 1.0):
            fy = vc_b + s_end * (strap_w * 0.5 + 18.0)
            fp_m = revolve_profile_rz([(0.0, h_rear + 5.5), (17.5, h_rear + 5.5), (14.5, h_rear - 6.8), (0.0, h_rear - 8.2)], segs=8)
            feet.append(surf.warp_flat(fp_m.translate([uc, fy, 0.0]), max_edge=7.0))
        return batch_union([arch, *feet])

    if mode == "center_grip":
        bd = max(18.0, min(float(bowl_depth), 38.0))
        # Laterally WIDER rounded gloved-fist hollow (`r_cav=78mm`!) preventing knuckle scraping!
        roof_cap = revolve_profile_rz([
            (0.0, h_rear + bd + 6.5), (66.0, h_rear + bd + 6.5), (86.0, h_rear + bd * 0.42),
            (92.0, h_rear - 4.0), (76.0, h_rear - 4.0), (76.0, h_rear + 3.0),
            (58.0, h_rear + bd - 1.0), (0.0, h_rear + bd - 1.0),
        ], segs=64).translate([u0, v0, 0.0])
        cav_flat = revolve_profile_rz([
            (0.0, h_rear - 24.0), (78.0, h_rear - 24.0), (76.0, h_rear + 1.0),
            (66.0, h_rear + bd * 0.55), (46.0, h_rear + bd * 0.90), (16.0, h_rear + bd), (0.0, h_rear + bd),
        ], segs=64).translate([u0, v0, 0.0])
        body = batch_union([body, surf.warp_flat(roof_cap, max_edge=7.0)]) - surf.warp_flat(cav_flat, max_edge=7.0)
        parts_cg: List[mf.Manifold] = [body]
        r_out = min(span_x, span_z) * 0.92
        for ad in (44.0, 136.0, 224.0, 316.0):
            ar = math.radians(ad)
            rs_r = np.linspace(86.0, r_out, 14)
            parts_cg.append(surf.sweep_curve_on_surface(np.column_stack([u0 + rs_r * math.cos(ar), v0 + rs_r * math.sin(ar)]), h_rear - 3.0, 7.6, 4.4, profile="cnc_chamfer", taper_ends=True))
        tb = np.linspace(0.0, 2.0 * math.pi, 84, endpoint=False)
        rt = r_out * 0.94
        parts_cg.append(surf.sweep_curve_on_surface(np.column_stack([u0 + rt * np.cos(tb), v0 + rt * np.sin(tb)]), h_rear - 2.8, 7.4, 4.2, profile="cnc_chamfer", closed_loop=True))
        # Thick contoured leather-wrapped center-grip handle + tapered forged iron spine tang w/ 6 peened rivets!
        v_top, v_bot = min(span_z * 0.78, 178.0), min(span_z * 0.64, 142.0)
        vs = np.linspace(v0 - v_bot, v0 + v_top, 56)
        grip_arch = np.exp(-((vs - v0) / 68.0) ** 2)
        h_bar = (h_rear - 3.5) - 42.0 * grip_arch
        wrap_mod = 1.35 * grip_arch * np.sin(2.0 * math.pi * (vs - v0) / 14.0)
        parts_cg.append(surf.sweep_curve_on_surface(np.column_stack([np.full(56, u0), vs]), h_bar, 15.6 - 0.8 * grip_arch + 0.55 * wrap_mod, 10.6 + 4.8 * grip_arch + 0.65 * wrap_mod, profile="round"))
        for dv in (-v_bot + 10.0, -96.0, 96.0, v_top - 10.0):
            pc = revolve_profile_rz([(0.0, h_rear + 5.5), (22.0, h_rear + 5.5), (18.5, h_rear - 7.8), (0.0, h_rear - 9.5)], segs=8)
            parts_cg.append(surf.warp_flat(pc.translate([u0, v0 + dv, 0.0]), max_edge=7.0))
        if add_foundry_mark:
            mu, mv = mark_uv if mark_uv is not None else (u0, v0 - min(span_z * 0.78, 182.0))
            parts_cg.append(_build_foundry_mark_plaque(surf, mu, mv, h_rear, shield_width_mm=38.0))
        return batch_union(parts_cg)

    # V4.5 WETA ARMORER ERGONOMIC REAR (`forearm_straps`):
    # True 196-228 mm adult fist-to-elbow enarme span, angled ~22°, chamfered 4-rivet anchor plates,
    # offset leather-wrapped vertical hand grip, upper guige shoulder-sling anchors, ZERO weird horizontal bars!
    parts: List[mf.Manifold] = [body]
    half_span = max(88.0, min(span_x * 0.60, 114.0))
    u_elbow = u0 - half_span
    u_mid = u0 - half_span * 0.14
    u_grip = u0 + half_span * 0.90

    def _angled_enarme(uc: float, vc: float, strap_w: float, arch_h: float, angle_deg: float) -> mf.Manifold:
        n_s = 28
        ts = np.linspace(-1.0, 1.0, n_s)
        ar = math.radians(angle_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        span_l = strap_w * 0.5 + 24.0
        uv_s = np.column_stack([uc + ts * span_l * sa, vc + ts * span_l * ca])
        arg = np.clip(0.5 * math.pi * ts / 0.72, -0.5 * math.pi, 0.5 * math.pi)
        lift = np.where(np.abs(ts) < 0.72, np.maximum(0.0, np.cos(arg)) ** 0.58, 0.0)
        h_loc = h_rear + 5.5 - (arch_h + 9.0) * lift
        arch = surf.sweep_curve_on_surface(uv_s, h_loc, half_w=13.5, half_h=5.2, profile="cnc_chamfer")
        plates = []
        for s_end in (-1.0, 1.0):
            pu = uc + s_end * (strap_w * 0.5 + 20.0) * sa
            pv = vc + s_end * (strap_w * 0.5 + 20.0) * ca
            pl_poly = [(pu - 18.0, pv - 14.0), (pu + 18.0, pv - 14.0), (pu + 18.0, pv + 14.0), (pu - 18.0, pv + 14.0)]
            pl_m = surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([pl_poly]), 10.5).translate([0.0, 0.0, h_rear - 5.5]), max_edge=7.0)
            riv_uv = [(pu - 10.0, pv - 7.5), (pu + 10.0, pv - 7.5), (pu + 10.0, pv + 7.5), (pu - 10.0, pv + 7.5)]
            plates.append(pl_m)
            plates.append(project_corner_dome_rivets_on_dome(surf, riv_uv, h_base=h_rear - 5.2, rivet_r=3.2, rivet_h=-3.2, style="dome"))
        return batch_union([arch, *plates])

    # Angled forearm cuff (~22°) + stabilizing wrist loop (~16°)
    parts.append(_angled_enarme(u_elbow, v0 - 22.0, strap_w=64.0, arch_h=24.0, angle_deg=22.0))
    parts.append(_angled_enarme(u_mid, v0 - 6.0, strap_w=54.0, arch_h=21.0, angle_deg=16.0))

    # Offset leather-wrapped angled hand-grip bar with gusseted 4-rivet anchor brackets!
    ts_g = np.linspace(-1.0, 1.0, 38)
    g_half = 96.0
    ga = math.radians(12.0)
    uv_g = np.column_stack([u_grip + ts_g * g_half * math.sin(ga), v0 + 18.0 + ts_g * g_half * math.cos(ga)])
    arch_g = np.maximum(0.0, np.cos(0.5 * math.pi * ts_g)) ** 0.56
    h_g = h_rear + 5.5 - 56.0 * arch_g
    wrap_g = 0.95 * arch_g * np.sin(2.0 * math.pi * ts_g * 5.0)
    parts.append(surf.sweep_curve_on_surface(uv_g, h_g, 14.5 + 1.5 * arch_g + 0.5 * wrap_g, 11.2 + 2.4 * arch_g + 0.5 * wrap_g, profile="round"))
    for s_end in (-1.0, 1.0):
        pu = u_grip + s_end * g_half * math.sin(ga)
        pv = v0 + 18.0 + s_end * g_half * math.cos(ga)
        pl_poly = [(pu - 20.0, pv - 16.0), (pu + 20.0, pv - 16.0), (pu + 20.0, pv + 16.0), (pu - 20.0, pv + 16.0)]
        parts.append(surf.warp_flat(mf.Manifold.extrude(mf.CrossSection([pl_poly]), 12.0).translate([0.0, 0.0, h_rear - 6.8]), max_edge=7.0))

    # Upper & lower guige shoulder-sling anchor D-loops!
    for gu, gv in ((u0 - half_span * 0.58, v0 + min(span_z * 0.72, 178.0)), (u0 + half_span * 0.42, v0 - min(span_z * 0.58, 138.0))):
        ts_q = np.linspace(-1.0, 1.0, 16)
        uv_q = np.column_stack([gu + ts_q * 20.0, np.full(16, gv)])
        hq = h_rear + 4.0 - 16.0 * (np.maximum(0.0, np.cos(0.5 * math.pi * ts_q)) ** 0.7)
        parts.append(surf.sweep_curve_on_surface(uv_q, hq, 6.2, 4.6, profile="round"))

    if add_foundry_mark:
        mu, mv = mark_uv if mark_uv is not None else (u0, v0 - min(span_z * 0.78, 198.0))
        parts.append(_build_foundry_mark_plaque(surf, mu, mv, h_rear, shield_width_mm=40.0))
    return batch_union(parts)
