#!/usr/bin/env python3
"""
Programmatic Cosplay Shield CAD Geometry Kernel (`shield_geometry.py`)
======================================================================
Zero-Tripo, pure-analytical `manifold3d` + `numpy` + `scipy` + EmberCore Staff SDK
geometry kernel for forging museum-grade, compound-curved, watertight cosplay shields
(`open=0, nm=0, deg=0, isl=1`).

Coordinate Convention (matches `cosplaydad.cad.render` studio camera):
  - `±X` : Shield horizontal width (`+X` = visual right from front view)
  - `±Z` : Shield vertical height (`+Z` = visual up, grounded at `Z = 0` on export)
  - `-Y` : FRONT / OUTWARD face (convex shield dome bulges toward `-Y`)
  - `+Y` : REAR / CONCAVE face (faces wielder's forearm & hand straps)

Mathematical Foundation (Right-Handed Conformal Surface Warping):
  Any flat 3D EmberCore relief mesh `(u, v, h)` — where `(u, v)` is the flat front plane
  and `+h` is proud outward relief — maps strictly orientation-preservingly (`det(J) = +1`)
  onto an arbitrary 3D curved shield surface `S(u, v) = (u, y_front(u, v), v)` via:
      `P_3d(u, v, h) = S(u, v) + h * N_out(u, v)`
  where `Tu = ∂S/∂u`, `Tv = ∂S/∂v`, and `N_out = normalize(Tu × Tv)` points toward `-Y`!
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import gothic_cathedral as gc
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import organic_morphogenesis as om
from cosplaydad.cad.libs import scifi_mecha as sm
from cosplaydad.cad.libs import steampunk_clockwork as sp
from cosplaydad.cad.libs import clockwork_horology as ch


# ==============================================================================
# 1. CORE BOOLEAN & TRANSFORM UTILITIES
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


def sample_bezier_2d(p0, p1, p2, p3, n: int = 32) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0, dtype=np.float64)
        + 3.0 * (omt ** 2) * t * np.asarray(p1, dtype=np.float64)
        + 3.0 * omt * (t ** 2) * np.asarray(p2, dtype=np.float64)
        + (t ** 3) * np.asarray(p3, dtype=np.float64)
    )


def sample_bezier_3d(p0, p1, p2, p3, n: int = 36) -> np.ndarray:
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
    name: str = "shield_loft",
) -> mf.Manifold:
    return cp.build_lofted_solid(list(rings_xyz), cap_ends=cap_ends, closed_loop=closed_loop, name=name)


def revolve_profile_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 72,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> mf.Manifold:
    """Revolve 2D `(r >= 0, h)` profile around `+Z` (local flat relief axis `+h`)."""
    poly = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    cs = mf.CrossSection([poly])
    rev = mf.Manifold.revolve(cs, circular_segments=segs)
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        rev = rev.scale([scale_x, scale_y, 1.0])
    return rev


def ensure_ccw_2d(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    if len(arr) < 3:
        return [(float(p[0]), float(p[1])) for p in pts]
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area2 < 0.0:
        arr = arr[::-1]
    return [(float(p[0]), float(p[1])) for p in arr]


def resample_closed_polygon(pts: Sequence[Tuple[float, float]], max_step: float = 10.0) -> np.ndarray:
    """Resample a closed 2D polygon so consecutive vertices are spaced <= max_step mm."""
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


# ==============================================================================
# 2. SHIELD SILHOUETTE CONTOUR GENERATORS (WILDLY DIVERSE ARCHETYPES!)
# ==============================================================================
def outline_round(radius: float = 250.0, segs: int = 128) -> List[Tuple[float, float]]:
    ths = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    return [(radius * math.cos(t), radius * math.sin(t)) for t in ths]


def outline_scalloped_buckler(
    radius: float = 210.0,
    lobes: int = 8,
    lobe_amp: float = 14.0,
    cusp_power: float = 1.0,
    segs: int = 192,
) -> List[Tuple[float, float]]:
    ths = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    pts = []
    for t in ths:
        wave = abs(math.cos(0.5 * lobes * t)) ** cusp_power
        r = radius - lobe_amp * (1.0 - wave)
        pts.append((r * math.cos(t), r * math.sin(t)))
    return ensure_ccw_2d(pts)


def outline_gothic_kite(
    half_w: float = 215.0,
    top_h: float = 250.0,
    bot_h: float = 360.0,
    crown_peak: float = 36.0,
    shoulder_z: float = 165.0,
    n_side: int = 44,
    n_top: int = 28,
) -> List[Tuple[float, float]]:
    """
    Classic cathedral Gothic Kite / Heater shield with peaked ogival crown,
    crisp shoulders, and graceful sweeping pointed lower tip!
    Centered vertically near `(0, 0)` spanning `v ∈ [-bot_h, +top_h + crown_peak]`.
    """
    # Right crown arch: from (0, top_h + crown_peak) -> (half_w, shoulder_z)
    c_r = sample_bezier_2d(
        [0.0, top_h + crown_peak],
        [half_w * 0.42, top_h + crown_peak * 0.65],
        [half_w * 0.96, top_h * 0.92],
        [half_w, shoulder_z],
        n=n_top,
    )
    # Right sweeping kite belly down to pointed bottom tip (0, -bot_h)
    s_r = sample_bezier_2d(
        [half_w, shoulder_z],
        [half_w * 1.02, shoulder_z * 0.10],
        [half_w * 0.66, -bot_h * 0.62],
        [0.0, -bot_h],
        n=n_side,
    )
    right = np.vstack([c_r[:-1], s_r])
    left = right[-2:0:-1].copy()
    left[:, 0] *= -1.0
    poly = np.vstack([right, left])
    return ensure_ccw_2d(poly.tolist())


def outline_abyssal_carapace(
    half_w: float = 205.0,
    top_h: float = 285.0,
    bot_h: float = 330.0,
    n_seg: int = 36,
) -> List[Tuple[float, float]]:
    """
    Asymmetric swept organic teardrop/crescent carapace silhouette with
    swept upper horned brow peak, notched lateral pinch, and curved lower fang keel!
    """
    # Right side (swept broad convex shoulder, curving into hooked bottom fang)
    r1 = sample_bezier_2d([-28.0, top_h], [65.0, top_h * 0.98], [half_w * 1.08, top_h * 0.56], [half_w * 0.98, 25.0], n=n_seg)
    r2 = sample_bezier_2d([half_w * 0.98, 25.0], [half_w * 0.90, -110.0], [half_w * 0.46, -245.0], [-22.0, -bot_h], n=n_seg)
    # Left side (asymmetric steeper swept waist + aggressive inward wave + flaring upper horn brow)
    l1 = sample_bezier_2d([-22.0, -bot_h], [-half_w * 0.65, -210.0], [-half_w * 0.98, -75.0], [-half_w * 0.86, 65.0], n=n_seg)
    l2 = sample_bezier_2d([-half_w * 0.86, 65.0], [-half_w * 0.78, 165.0], [-half_w * 0.96, top_h * 0.82], [-28.0, top_h], n=n_seg)
    poly = np.vstack([r1[:-1], r2[:-1], l1[:-1], l2[:-1]])
    return ensure_ccw_2d(poly.tolist())


def outline_tower_pavise(
    half_w: float = 210.0,
    top_h: float = 335.0,
    bot_h: float = 345.0,
    bouche_notch: bool = True,
) -> List[Tuple[float, float]]:
    """Tall knightly / draconic fortress pavise with peaked crown, optional lance-rest bouche, and tapered base."""
    pts: List[Tuple[float, float]] = [
        (0.0, top_h + 28.0),
        (half_w * 0.58, top_h + 10.0),
        (half_w * 0.95, top_h - 24.0),
        (half_w, top_h - 75.0),
    ]
    if bouche_notch:
        # Classic medieval lance-rest shoulder cutout on +X upper flank!
        pts.extend([
            (half_w, 165.0),
            (half_w - 46.0, 142.0),
            (half_w - 50.0, 92.0),
            (half_w - 6.0, 62.0),
        ])
    pts.extend([
        (half_w * 0.94, -120.0),
        (half_w * 0.78, -265.0),
        (half_w * 0.42, -bot_h + 24.0),
        (0.0, -bot_h),
        (-half_w * 0.42, -bot_h + 24.0),
        (-half_w * 0.78, -265.0),
        (-half_w * 0.94, -120.0),
        (-half_w, top_h - 75.0),
        (-half_w * 0.95, top_h - 24.0),
        (-half_w * 0.58, top_h + 10.0),
    ])
    return ensure_ccw_2d(pts)


def outline_mecha_hex_aegis(
    half_w: float = 215.0,
    top_h: float = 330.0,
    bot_h: float = 340.0,
) -> List[Tuple[float, float]]:
    """Angular faceted sci-fi aerospace hexagonal-chevron mecha tower shield."""
    pts = [
        (0.0, top_h),
        (half_w * 0.42, top_h),
        (half_w * 0.54, top_h - 32.0),
        (half_w * 0.92, top_h - 56.0),
        (half_w, top_h - 115.0),
        (half_w * 0.96, 45.0),
        (half_w * 0.76, 10.0),
        (half_w * 0.88, -32.0),
        (half_w * 0.76, -210.0),
        (half_w * 0.34, -bot_h + 40.0),
        (0.0, -bot_h),
        (-half_w * 0.34, -bot_h + 40.0),
        (-half_w * 0.76, -210.0),
        (-half_w * 0.88, -32.0),
        (-half_w * 0.76, 10.0),
        (-half_w * 0.96, 45.0),
        (-half_w, top_h - 115.0),
        (-half_w * 0.92, top_h - 56.0),
        (-half_w * 0.54, top_h - 32.0),
        (-half_w * 0.42, top_h),
    ]
    return ensure_ccw_2d(pts)


def outline_moorish_ogee(
    half_w: float = 215.0,
    top_h: float = 325.0,
    bot_h: float = 305.0,
    n_seg: int = 36,
) -> List[Tuple[float, float]]:
    """Alhambra Moorish horseshoe-ogee architectural shield silhouette."""
    c_r = sample_bezier_2d(
        [0.0, top_h],
        [half_w * 0.14, top_h - 48.0],
        [half_w * 1.12, top_h * 0.64],
        [half_w, 40.0],
        n=n_seg,
    )
    b_r = sample_bezier_2d(
        [half_w, 40.0],
        [half_w * 0.92, -110.0],
        [half_w * 0.68, -bot_h * 0.78],
        [0.0, -bot_h],
        n=n_seg,
    )
    right = np.vstack([c_r[:-1], b_r])
    left = right[-2:0:-1].copy()
    left[:, 0] *= -1.0
    return ensure_ccw_2d(np.vstack([right, left]).tolist())


# ==============================================================================
# 3. PARAMETRIC 3D CURVED SHIELD SURFACE & CONFORMAL WARP ENGINE
# ==============================================================================
class ShieldSurface:
    """
    Analytical 3D compound-curved shield manifold surface `S(u, v) = (u, y_front(u, v), v)`.
    Provides:
      - Vectorized exact `eval_y(u, v)` and right-handed Darboux frame `(P, Tu, Tv, N_out)`
      - `warp_flat(manifold)` : maps ANY flat EmberCore relief/filigree/gear/rune onto the curved dome
      - `build_curved_hull(outline_uv)` : watertight beveled 3D curved shield shell
      - `build_conformal_rim(outline_uv)` : multi-step architectural curved perimeter rim
      - `sweep_curve_on_surface(uv_pts, h_pts, ...)` : direct 3D Darboux surface sweeps (braids, ribs, vines!)
      - `carve_conformal_pocket(poly_uv, ...)` : recessed bays & beveled through-pierced windows
    """

    def __init__(
        self,
        rx: float = 250.0,
        rz: float = 280.0,
        dome_x: float = 44.0,
        dome_z: float = 24.0,
        keel_depth: float = 0.0,
        keel_softness: float = 16.0,
        v_center: float = 0.0,
        custom_y_fn: Optional[Callable[[np.ndarray, np.ndarray], np.ndarray]] = None,
    ) -> None:
        self.rx = float(max(rx, 10.0))
        self.rz = float(max(rz, 10.0))
        self.dome_x = float(dome_x)
        self.dome_z = float(dome_z)
        self.keel_depth = float(keel_depth)
        self.keel_softness = float(max(keel_softness, 2.0))
        self.v_center = float(v_center)
        self.custom_y_fn = custom_y_fn

    def eval_y(self, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        if self.custom_y_fn is not None:
            return np.asarray(self.custom_y_fn(u_a, v_a), dtype=np.float64)
        un = u_a / self.rx
        vn = (v_a - self.v_center) / self.rz
        # Smooth compound paraboloid dome (bulging toward -Y at center, curving back toward 0 at rim)
        y = -self.dome_x * (1.0 - un * un) - self.dome_z * (1.0 - vn * vn)
        if abs(self.keel_depth) > 1e-6:
            # Crisp knightly vertical central keel ridge along u = 0!
            r_abs = np.sqrt(u_a * u_a + self.keel_softness * self.keel_softness) - self.keel_softness
            keel_t = np.clip(1.0 - r_abs / self.rx, 0.0, 1.0)
            y = y - self.keel_depth * keel_t
        return y

    def eval_frame(
        self, u: np.ndarray, v: np.ndarray, eps: float = 0.25
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Return `(P, Tu, Tv, N_out)` each shape `(..., 3)` with `N_out` pointing toward `-Y` (`det = +1`)."""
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
        max_edge: float = 4.5,
        h_offset: float = 0.0,
        u_shift: float = 0.0,
        v_shift: float = 0.0,
        scale_uv: float = 1.0,
        scale_h: float = 1.0,
    ) -> mf.Manifold:
        """
        Warp ANY flat 3D manifold `(u, v, h)` (`+h` = proud relief) strictly right-handedly
        onto this curved 3D shield surface:
            `(u, v, h) -> S(u', v') + (h * scale_h + h_offset) * N_out(u', v')`
        """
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

    def build_flat_beveled_slab(
        self,
        outline_uv: Sequence[Tuple[float, float]],
        h_back: float = -11.0,
        h_front: float = 0.0,
        front_bevel_xy: float = 2.6,
        front_bevel_h: float = 2.4,
        back_bevel_xy: float = 2.0,
        back_bevel_h: float = 2.0,
    ) -> mf.Manifold:
        """Build a watertight flat multi-layer beveled slab in `(u, v, h)` ready to warp onto the dome."""
        poly = ensure_ccw_2d(outline_uv)
        cs_full = mf.CrossSection([poly])
        cs_front = cs_full.offset(-abs(front_bevel_xy), mf.JoinType.Miter) if front_bevel_xy > 0.05 else cs_full
        cs_back = cs_full.offset(-abs(back_bevel_xy), mf.JoinType.Miter) if back_bevel_xy > 0.05 else cs_full

        # Build clean multi-tier loft by stacking flat extruded tiers + chamfered transition?
        # Even cleaner & 100% general for concave polygons: loft ring-by-ring if polygon counts match,
        # OR stack clean beveled offset prisms via hull/extrude!
        # Wait: manifold3d supports CrossSection extrude cleanly; for crisp chamfered outer edge on ANY
        # polygon (including concave notches!), extract the outer contour of cs_full and cs_front:
        polys_full = cs_full.to_polygons()
        polys_front = cs_front.to_polygons()
        polys_back = cs_back.to_polygons()

        # Simple & 100% robust for ANY concave or notched shield silhouette:
        # Build stepped crisp 3-tier bevel slab OR exact perimeter chamfer loft when single loop!
        thick = h_front - h_back
        if len(polys_full) == 1 and len(polys_front) == 1 and len(polys_back) == 1:
            # Sample resampled uniform loop for ultra-clean beveled hull!
            p_mid = resample_closed_polygon(polys_full[0], max_step=8.0)
            n_p = len(p_mid)
            # Compute inward unit normals at each polygon vertex for smooth bevel inset
            prev_p = np.roll(p_mid, 1, axis=0)
            next_p = np.roll(p_mid, -1, axis=0)
            t1 = p_mid - prev_p
            t1 /= np.maximum(np.linalg.norm(t1, axis=1, keepdims=True), 1e-9)
            t2 = next_p - p_mid
            t2 /= np.maximum(np.linalg.norm(t2, axis=1, keepdims=True), 1e-9)
            # For CCW polygon, inward normal of tangent (tx, ty) is (-ty, tx)
            n1 = np.column_stack([-t1[:, 1], t1[:, 0]])
            n2 = np.column_stack([-t2[:, 1], t2[:, 0]])
            n_in = n1 + n2
            n_len = np.linalg.norm(n_in, axis=1, keepdims=True)
            n_in = np.divide(n_in, np.maximum(n_len, 1e-9))
            # Clamp miter factor so sharp tips don't invert
            cos_h = np.clip(np.sum(n1 * n_in, axis=1, keepdims=True), 0.45, 1.0)
            in_vec = n_in / cos_h

            h_b0 = h_back
            h_b1 = h_back + min(back_bevel_h, thick * 0.35)
            h_f1 = h_front - min(front_bevel_h, thick * 0.35)
            h_f0 = h_front

            p_b0 = p_mid + back_bevel_xy * in_vec
            p_f0 = p_mid + front_bevel_xy * in_vec

            # Check orientation safety: if any bevel ring self-intersects, fall back to clean extrude!
            def _to_cs_extrude(cs_poly, z0, z1):
                return mf.Manifold.extrude(cs_poly, max(z1 - z0, 0.2)).translate([0.0, 0.0, z0])

            # Build flat inner core via CrossSection.extrude + chamfered bevel skirt via lofted rings!
            # Even better: build 4 closed rings + cap with polygon triangulation via manifold3d CrossSection!
            # Actually, stacking 4 slightly-overlapping chamfered CrossSection extrusions has ZERO self-intersection risk
            # AND gives crisp 45-deg stepped bevels on ANY concave/star/horned outline!
            steps_f = 3
            layers: List[mf.Manifold] = []
            # Main core band
            layers.append(_to_cs_extrude(cs_full, h_b1 - 0.05, h_f1 + 0.05))
            # Smooth multi-step front chamfer
            for k in range(1, steps_f + 1):
                frac = k / steps_f
                c_k = cs_full.offset(-front_bevel_xy * frac, mf.JoinType.Miter)
                if not c_k.is_empty():
                    z_lo = h_f1 + (frac - 1.0 / steps_f) * (h_f0 - h_f1) - 0.05
                    z_hi = h_f1 + frac * (h_f0 - h_f1)
                    layers.append(_to_cs_extrude(c_k, z_lo, z_hi))
            # Smooth multi-step back chamfer
            for k in range(1, 3):
                frac = k / 2.0
                c_k = cs_full.offset(-back_bevel_xy * frac, mf.JoinType.Miter)
                if not c_k.is_empty():
                    z_hi = h_b1 - (frac - 0.5) * (h_b1 - h_b0) + 0.05
                    z_lo = h_b1 - frac * (h_b1 - h_b0)
                    layers.append(_to_cs_extrude(c_k, z_lo, z_hi))
            return batch_union(layers)

        return mf.Manifold.extrude(cs_full, thick).translate([0.0, 0.0, h_back])

    def build_smooth_dome_sheet(
        self,
        u_min: float,
        u_max: float,
        v_min: float,
        v_max: float,
        h_back: float = -11.0,
        h_front: float = 0.0,
        nu: int = 56,
        nv: int = 64,
    ) -> mf.Manifold:
        """
        Build an isotropic, zero-banding uniform grid curved 3D shell directly on `ShieldSurface`
        (`h ∈ [h_back, h_front]`). Intersecting any outline prism against this smooth sheet yields
        Ferrari-hood-smooth compound curvature with ZERO horizontal ear-clipping shading bands!
        """
        us = np.linspace(u_min, u_max, nu)
        vs = np.linspace(v_min, v_max, nv)
        uu, vv = np.meshgrid(us, vs, indexing="ij")  # (nu, nv)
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
        # Front face (outward normal = N_out = Tu x Tv): (i,j) -> (i+1,j) -> (i+1,j+1) and (i,j) -> (i+1,j+1) -> (i,j+1)
        for i in range(nu - 1):
            for j in range(nv - 1):
                a, b, c, d = fid(i, j), fid(i + 1, j), fid(i + 1, j + 1), fid(i, j + 1)
                tris.append((a, b, c))
                tris.append((a, c, d))
                # Back face (opposite winding so normal points inward/rear = -N_out)
                ba, bb, bc, bd = bid(i, j), bid(i + 1, j), bid(i + 1, j + 1), bid(i, j + 1)
                tris.append((ba, bc, bb))
                tris.append((ba, bd, bc))
        # Perimeter walls closing the grid box watertight
        for j in range(nv - 1):
            # Left wall i=0 (-u)
            tris.append((fid(0, j), fid(0, j + 1), bid(0, j + 1)))
            tris.append((fid(0, j), bid(0, j + 1), bid(0, j)))
            # Right wall i=nu-1 (+u)
            tris.append((fid(nu - 1, j), bid(nu - 1, j + 1), fid(nu - 1, j + 1)))
            tris.append((fid(nu - 1, j), bid(nu - 1, j), bid(nu - 1, j + 1)))
        for i in range(nu - 1):
            # Bottom wall j=0 (-v)
            tris.append((fid(i, 0), bid(i + 1, 0), fid(i + 1, 0)))
            tris.append((fid(i, 0), bid(i, 0), bid(i + 1, 0)))
            # Top wall j=nv-1 (+v)
            tris.append((fid(i, nv - 1), fid(i + 1, nv - 1), bid(i + 1, nv - 1)))
            tris.append((fid(i, nv - 1), bid(i + 1, nv - 1), bid(i, nv - 1)))

        mesh = mf.Mesh(vert_properties=verts, tri_verts=np.asarray(tris, dtype=np.uint32))
        m = mf.Manifold(mesh)
        if m.volume() < 0.0:
            mesh = mf.Mesh(vert_properties=verts, tri_verts=np.asarray(tris, dtype=np.uint32)[:, [0, 2, 1]])
            m = mf.Manifold(mesh)
        return m

    def build_curved_hull(
        self,
        outline_uv: Sequence[Tuple[float, float]],
        thickness_mm: float = 11.0,
        front_bevel_xy: float = 2.6,
        front_bevel_h: float = 2.4,
        back_bevel_xy: float = 2.0,
        back_bevel_h: float = 2.0,
        max_edge: float = 10.0,
    ) -> mf.Manifold:
        """
        Build the primary 3D compound-curved beveled shield hull (`h ∈ [-thickness_mm, 0.0]`)
        using an isotropic smooth curved grid sheet intersected with the beveled silhouette prism
        (100% eliminates horizontal ear-clipping tessellation banding!).
        """
        arr = np.asarray(outline_uv, dtype=np.float64)
        pad = 24.0
        u_min, u_max = float(arr[:, 0].min()) - pad, float(arr[:, 0].max()) + pad
        v_min, v_max = float(arr[:, 1].min()) - pad, float(arr[:, 1].max()) + pad

        sheet = self.build_smooth_dome_sheet(
            u_min, u_max, v_min, v_max, h_back=-thickness_mm, h_front=0.0, nu=54, nv=64
        )
        # Beveled silhouette cookie-cutter extends slightly past `[-thickness, 0]` only on the middle,
        # while bevel tapers cut crisp 45 deg edge chamfers cleanly into the smooth sheet!
        slab_clip = self.build_flat_beveled_slab(
            outline_uv,
            h_back=-thickness_mm - 0.15,
            h_front=0.15,
            front_bevel_xy=front_bevel_xy,
            front_bevel_h=front_bevel_h,
            back_bevel_xy=back_bevel_xy,
            back_bevel_h=back_bevel_h,
        )
        prism = self.warp_flat(slab_clip, max_edge=max_edge)
        return sheet ^ prism

    def carve_smooth_recess_bay(
        self,
        poly_uv: Sequence[Tuple[float, float]],
        depth_mm: float = 5.5,
        bevel_out: float = 3.0,
        bevel_h: float = 3.0,
        through_cut: bool = False,
        h_through_bot: float = -24.0,
    ) -> mf.Manifold:
        """
        Build an isotropic zero-banding conformal pocket/window cutter!
        Uses a smooth curved grid sheet as the floor (`h = -depth_mm`) when carving recessed
        basins so the recessed pocket floor is just as silky-smooth as the main dome!
        """
        arr = np.asarray(poly_uv, dtype=np.float64)
        pad = bevel_out + 14.0
        u_min, u_max = float(arr[:, 0].min()) - pad, float(arr[:, 0].max()) + pad
        v_min, v_max = float(arr[:, 1].min()) - pad, float(arr[:, 1].max()) + pad
        h_bot = h_through_bot if through_cut else -abs(depth_mm)
        sheet = self.build_smooth_dome_sheet(
            u_min, u_max, v_min, v_max, h_back=h_bot, h_front=14.0, nu=44, nv=44
        )
        prism = self.make_conformal_cutter(
            poly_uv, h_bot=h_bot - 4.0, h_top=16.0, bevel_out=bevel_out, bevel_h=bevel_h, max_edge=7.0
        )
        return sheet ^ prism

    def build_conformal_rim_band(
        self,
        outline_uv: Sequence[Tuple[float, float]],
        rim_width: float = 20.0,
        out_flare: float = 3.0,
        h_back: float = -12.5,
        h_front: float = 7.5,
        stepped: bool = True,
        max_edge: float = 6.5,
    ) -> mf.Manifold:
        """
        Build a bold, stepped/chamfered architectural perimeter rim frame riding the exact
        3D curved shield outline (outer steel/bronze binding flange + stepped inner molding).
        """
        cs_base = mf.CrossSection([ensure_ccw_2d(outline_uv)])
        cs_out = cs_base.offset(out_flare, mf.JoinType.Miter)
        cs_in = cs_base.offset(-rim_width, mf.JoinType.Miter)
        ring_main = cs_out - cs_in

        layers: List[mf.Manifold] = []
        # Full-depth outer iron/bronze rim binding
        h_mid = h_front - (2.6 if stepped else 1.5)
        layers.append(mf.Manifold.extrude(ring_main, h_mid - h_back).translate([0.0, 0.0, h_back]))

        # Chamfered raised architectural crest molding on front of rim
        if stepped:
            cs_crest_out = cs_base.offset(out_flare - 2.2, mf.JoinType.Miter)
            cs_crest_in = cs_base.offset(-(rim_width - 3.0), mf.JoinType.Miter)
            ring_crest = cs_crest_out - cs_crest_in
            if not ring_crest.is_empty():
                layers.append(
                    mf.Manifold.extrude(ring_crest, (h_front - 1.1) - (h_mid - 0.3)).translate([0.0, 0.0, h_mid - 0.3])
                )
            cs_top_out = cs_base.offset(out_flare - 4.4, mf.JoinType.Miter)
            cs_top_in = cs_base.offset(-(rim_width - 5.2), mf.JoinType.Miter)
            ring_top = cs_top_out - cs_top_in
            if not ring_top.is_empty():
                layers.append(
                    mf.Manifold.extrude(ring_top, h_front - (h_front - 1.4)).translate([0.0, 0.0, h_front - 1.4])
                )
        else:
            cs_top_out = cs_base.offset(out_flare - 2.2, mf.JoinType.Miter)
            cs_top_in = cs_base.offset(-(rim_width - 2.2), mf.JoinType.Miter)
            ring_top = cs_top_out - cs_top_in
            if not ring_top.is_empty():
                layers.append(mf.Manifold.extrude(ring_top, 1.8).translate([0.0, 0.0, h_mid - 0.3]))

        return self.warp_flat(batch_union(layers), max_edge=max_edge)

    def make_conformal_cutter(
        self,
        poly_uv: Sequence[Tuple[float, float]],
        h_bot: float = -18.0,
        h_top: float = 6.0,
        bevel_out: float = 2.0,
        bevel_h: float = 2.4,
        max_edge: float = 6.0,
    ) -> mf.Manifold:
        """
        Build a beveled conformal cutting prism riding along `N_out` for carving recessed bays,
        shadow panels, or crisp chamfered through-pierced Gothic/Clockwork/Coral windows!
        """
        cs0 = mf.CrossSection([ensure_ccw_2d(poly_uv)])
        parts = [mf.Manifold.extrude(cs0, h_top - h_bot).translate([0.0, 0.0, h_bot])]
        if bevel_out > 0.05 and bevel_h > 0.05:
            # Stepped flared front lip on the cutter so the carved window gets a crisp 45° chamfer!
            for k in (1, 2):
                frac = k / 2.0
                c_b = cs0.offset(bevel_out * frac, mf.JoinType.Miter)
                if not c_b.is_empty():
                    z_lo = -bevel_h * (1.0 - frac * 0.5)
                    parts.append(mf.Manifold.extrude(c_b, h_top - z_lo).translate([0.0, 0.0, z_lo]))
        return self.warp_flat(batch_union(parts), max_edge=max_edge)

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
        """
        Direct 3D Darboux-Frame Surface Sweep along `(u(t), v(t), h(t))` riding the exact
        curved 3D shield dome! Zero flat projection distortion; supports true 3D over-under
        braids, gothic vault ribs, organic vines, twisted rims, and skeletal ribs!
        """
        uv = np.asarray(uv_pts, dtype=np.float64)
        n = len(uv)
        if n < 2:
            return mf.Manifold()

        h_arr = np.full(n, float(h_vals)) if np.ndim(h_vals) == 0 else np.asarray(h_vals, dtype=np.float64)
        hw_arr = np.full(n, float(half_w)) if np.ndim(half_w) == 0 else np.asarray(half_w, dtype=np.float64)
        hh_arr = np.full(n, float(half_h)) if np.ndim(half_h) == 0 else np.asarray(half_h, dtype=np.float64)

        P, _, _, N = self.eval_frame(uv[:, 0], uv[:, 1])
        pts3 = P + h_arr[:, None] * N

        # Tangent along 3D curve
        if closed_loop:
            T = np.roll(pts3, -1, axis=0) - np.roll(pts3, 1, axis=0)
        else:
            T = np.zeros_like(pts3)
            T[1:-1] = pts3[2:] - pts3[:-2]
            T[0] = pts3[1] - pts3[0]
            T[-1] = pts3[-1] - pts3[-2]
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)

        # Orthogonalize surface normal `N` against `T` for rock-solid twist-free Darboux frame `(B, N_o)`
        N_o = N - np.sum(N * T, axis=1, keepdims=True) * T
        N_o /= np.maximum(np.linalg.norm(N_o, axis=1, keepdims=True), 1e-12)
        B = np.cross(N_o, T)
        B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-12)

        sec = _sweep_section_2d(profile)  # (K, 2): col0 = along B (width), col1 = along N_o (height)
        rings: List[np.ndarray] = []
        for i in range(n):
            sc = 1.0
            if taper_ends and not closed_loop:
                t_u = i / max(n - 1, 1)
                sc = min(1.0, min(t_u, 1.0 - t_u) / 0.12)
                sc = max(sc, 0.16)
            w_i = max(float(hw_arr[i]) * sc, 0.25)
            h_i = max(float(hh_arr[i]) * sc, 0.25)
            ring = pts3[i][None, :] + (sec[:, 0:1] * w_i) * B[i][None, :] + (sec[:, 1:2] * h_i) * N_o[i][None, :]
            rings.append(ring)

        return loft_rings_manifold(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=f"surf_sweep_{profile}")


def _sweep_section_2d(profile: str) -> np.ndarray:
    """Unit 16-vertex CCW cross-section `(b, n)` where `+n` is outward front crest."""
    if profile == "gothic_keel":
        return np.array([
            (0.0, 1.15), (-0.42, 0.65), (-0.95, 0.25), (-1.0, -0.35),
            (-0.78, -0.88), (-0.30, -1.0), (0.30, -1.0), (0.78, -0.88),
            (1.0, -0.35), (0.95, 0.25), (0.42, 0.65),
        ], dtype=np.float64)
    if profile == "double_grooved":
        # Authentic Celtic/Norse flat-strapped double-grooved ribbon profile!
        return np.array([
            (0.0, 0.52), (-0.28, 0.56), (-0.52, 1.00), (-0.88, 0.96), (-1.0, 0.35),
            (-0.96, -0.70), (-0.40, -1.0), (0.40, -1.0), (0.96, -0.70),
            (1.0, 0.35), (0.88, 0.96), (0.52, 1.00), (0.28, 0.56),
        ], dtype=np.float64)
    if profile == "flat_bevel_strap":
        # Museum-grade crisp flat-topped, 45-deg trapezoidal beveled Norse/Celtic strapwork (ZERO sausage tubes!)
        return np.array([
            (0.0, 0.72), (-0.22, 0.76), (-0.42, 1.00), (-0.74, 1.00),
            (-1.00, 0.36), (-1.00, -0.95), (1.00, -0.95), (1.00, 0.36),
            (0.74, 1.00), (0.42, 1.00), (0.22, 0.76),
        ], dtype=np.float64)
    if profile == "cnc_chamfer":
        return np.array([
            (0.62, 1.0), (-0.62, 1.0), (-1.0, 0.45), (-1.0, -0.65),
            (-0.70, -1.0), (0.70, -1.0), (1.0, -0.65), (1.0, 0.45),
        ], dtype=np.float64)
    if profile == "bone_rib":
        return np.array([
            (0.0, 1.08), (-0.55, 0.85), (-0.98, 0.15), (-0.88, -0.68),
            (-0.38, -1.0), (0.38, -1.0), (0.88, -0.68), (0.98, 0.15), (0.55, 0.85),
        ], dtype=np.float64)
    # Default smooth round / domed wire
    ths = np.linspace(0.0, 2.0 * math.pi, 14, endpoint=False)
    return np.column_stack([np.cos(ths), np.sin(ths)])


# ==============================================================================
# 4. REUSABLE SHIELD ARCHITECTURAL & EMBERCORE SURFACE PRIMITIVES
# ==============================================================================
def build_rivet_course_on_surface(
    surf: ShieldSurface,
    uv_pts: Sequence[Tuple[float, float]],
    h_base: float = 0.0,
    rivet_r: float = 4.2,
    rivet_h: float = 3.6,
    style: str = "dome",
) -> mf.Manifold:
    """Place crisp forged dome, pyramid, or hex-socket rivets normal to the curved shield surface."""
    if style == "pyramid":
        riv = revolve_profile_rz([(0.0, -2.5), (rivet_r, -2.5), (rivet_r, 0.4), (0.0, rivet_h)], segs=4)
    elif style == "hex_bolt":
        body = revolve_profile_rz(
            [(0.0, -2.5), (rivet_r, -2.5), (rivet_r, rivet_h * 0.72), (rivet_r * 0.78, rivet_h), (0.0, rivet_h)],
            segs=6,
        )
        sock = mf.Manifold.cylinder(rivet_h * 0.65, rivet_r * 0.44, rivet_r * 0.44, circular_segments=6).translate([0.0, 0.0, rivet_h * 0.45])
        riv = body - sock
    else:
        # Forged hemispherical dome rivet with crisp collar flange
        riv = revolve_profile_rz(
            [
                (0.0, -2.5), (rivet_r * 1.15, -2.5), (rivet_r * 1.15, 0.5),
                (rivet_r * 0.96, 1.0), (rivet_r * 0.78, rivet_h * 0.68),
                (rivet_r * 0.42, rivet_h * 0.93), (0.0, rivet_h),
            ],
            segs=16,
        )
    parts = [riv.translate([float(u), float(v), h_base]) for u, v in uv_pts]
    return surf.warp_flat(batch_union(parts), max_edge=0.0)


def build_twisted_rope_on_curve(
    surf: ShieldSurface,
    uv_pts: np.ndarray,
    h_base: float = 4.0,
    n_twists: int = 36,
    strand_r: float = 3.2,
    helix_r: float = 2.2,
    n_strands: int = 2,
    closed_loop: bool = True,
) -> mf.Manifold:
    """Build a crisp 3D twisted Viking / Shimenawa / Baroque rope riding directly on any curved shield contour!"""
    uv = np.asarray(uv_pts, dtype=np.float64)
    # Resample finely enough for smooth twists
    n_tot = max(int(n_twists * 8), len(uv))
    if closed_loop:
        uv_c = np.vstack([uv, uv[0:1]])
    else:
        uv_c = uv
    seg_lens = np.linalg.norm(np.diff(uv_c, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total_len = max(float(cum[-1]), 1.0)
    s_new = np.linspace(0.0, total_len, n_tot, endpoint=not closed_loop)
    u_r = np.interp(s_new, cum, uv_c[:, 0])
    v_r = np.interp(s_new, cum, uv_c[:, 1])

    P, _, _, N = surf.eval_frame(u_r, v_r)
    pts3 = P + h_base * N
    if closed_loop:
        T = np.roll(pts3, -1, axis=0) - np.roll(pts3, 1, axis=0)
    else:
        T = np.gradient(pts3, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    N_o = N - np.sum(N * T, axis=1, keepdims=True) * T
    N_o /= np.maximum(np.linalg.norm(N_o, axis=1, keepdims=True), 1e-12)
    B = np.cross(N_o, T)
    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-12)

    ths_c = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
    circ = np.column_stack([np.cos(ths_c), np.sin(ths_c)])

    strands: List[mf.Manifold] = []
    # Core anchor rod slightly buried below rope so rope merges 100% cleanly with zero gaps
    core_rings = [pts3[i][None, :] + (circ[:, 0:1] * (strand_r * 0.9)) * B[i][None, :] + (circ[:, 1:2] * (strand_r * 0.9) - strand_r * 0.5) * N_o[i][None, :] for i in range(n_tot)]
    strands.append(loft_rings_manifold(core_rings, cap_ends=not closed_loop, closed_loop=closed_loop, name="rope_core"))

    phase_base = 2.0 * math.pi * n_twists * (s_new / total_len)
    for k in range(n_strands):
        ph = phase_base + (2.0 * math.pi * k / n_strands)
        c_pts = pts3 + (helix_r * np.cos(ph))[:, None] * B + (helix_r * np.sin(ph))[:, None] * N_o
        rings = []
        for i in range(n_tot):
            ring = c_pts[i][None, :] + (circ[:, 0:1] * strand_r) * B[i][None, :] + (circ[:, 1:2] * strand_r) * N_o[i][None, :]
            rings.append(ring)
        strands.append(loft_rings_manifold(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=f"rope_s{k}"))
    return batch_union(strands)


def build_rim_staple_clamps(
    surf: ShieldSurface,
    outline_uv: Sequence[Tuple[float, float]],
    n_clamps: int = 8,
    clamp_w: float = 22.0,
    clamp_in: float = 34.0,
    h_front: float = 9.5,
    h_back: float = -14.5,
    phase_deg: float = 0.0,
) -> mf.Manifold:
    """Build authentic forged Viking / medieval riveted iron rim-binding staple clamps wrapping the rim edge."""
    poly = resample_closed_polygon(outline_uv, max_step=6.0)
    diffs = np.roll(poly, -1, axis=0) - poly
    lens = np.linalg.norm(diffs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    perim = float(cum[-1])
    parts: List[mf.Manifold] = []
    for k in range(n_clamps):
        s = ((k / n_clamps) + phase_deg / 360.0) % 1.0 * perim
        idx = int(np.searchsorted(cum, s, side="right") - 1) % len(poly)
        p = poly[idx]
        t_vec = poly[(idx + 1) % len(poly)] - poly[(idx - 1) % len(poly)]
        t_vec /= max(float(np.linalg.norm(t_vec)), 1e-9)
        n_in = np.array([-t_vec[1], t_vec[0]])  # inward for CCW

        # Tapered trapezoid iron strap clip wrapping over outer rim edge (`-6mm` outside to `+clamp_in` inside)
        hw0 = clamp_w * 0.54
        hw1 = clamp_w * 0.38
        c_pts = [
            p - 5.5 * n_in - hw0 * t_vec,
            p - 5.5 * n_in + hw0 * t_vec,
            p + clamp_in * n_in + hw1 * t_vec,
            p + (clamp_in + 6.0) * n_in,
            p + clamp_in * n_in - hw1 * t_vec,
        ]
        cs = mf.CrossSection([ensure_ccw_2d(c_pts)])
        # Main stepped strap body
        parts.append(mf.Manifold.extrude(cs, (h_front - 1.5) - h_back).translate([0.0, 0.0, h_back]))
        cs_top = cs.offset(-1.8, mf.JoinType.Miter)
        if not cs_top.is_empty():
            parts.append(mf.Manifold.extrude(cs_top, 2.2).translate([0.0, 0.0, h_front - 2.0]))
        # Twin forged dome rivets pinning the clamp inward!
        for d_r in (clamp_in * 0.36, clamp_in * 0.72):
            pr = p + d_r * n_in
            riv = revolve_profile_rz([(0.0, h_front - 3.0), (4.2, h_front - 3.0), (3.8, h_front + 0.6), (2.2, h_front + 2.8), (0.0, h_front + 3.4)], segs=14)
            parts.append(riv.translate([float(pr[0]), float(pr[1]), 0.0]))
    return surf.warp_flat(batch_union(parts), max_edge=5.0)


def build_fluted_viking_boss(
    surf: ShieldSurface,
    u0: float = 0.0,
    v0: float = 0.0,
    flange_r: float = 82.0,
    dome_r: float = 58.0,
    dome_h: float = 48.0,
    n_flutes: int = 8,
    n_rivets: int = 8,
    spike_tip: bool = True,
) -> mf.Manifold:
    """
    Build a museum-grade fluted riveted Viking iron umbo (center shield boss) with
    stepped riveted flange collar, deep compound-domed forged bowl, crisp radial flutes,
    and optional faceted central apex finial!
    """
    # 1. Stepped flange collar & main forged dome bowl
    rz_boss = [
        (0.0, -10.0), (flange_r, -10.0), (flange_r, 4.0), (flange_r - 3.5, 6.8),
        (dome_r + 5.0, 7.2), (dome_r + 1.5, 11.5),
        (dome_r * 0.96, 18.0), (dome_r * 0.84, 29.0),
        (dome_r * 0.60, 39.5), (dome_r * 0.28, dome_h - 3.5),
    ]
    if spike_tip:
        rz_boss.extend([(11.0, dome_h - 1.5), (7.5, dome_h + 3.5), (2.2, dome_h + 10.0), (0.0, dome_h + 12.0)])
    else:
        rz_boss.append((0.0, dome_h))
    parts: List[mf.Manifold] = [revolve_profile_rz(rz_boss, segs=80)]

    # 2. Crisp raised spiral/radial forged Gothic-Viking keel ribs climbing up the umbo bowl!
    for k in range(n_flutes):
        ang = 2.0 * math.pi * k / n_flutes
        ts = np.linspace(0.0, 1.0, 22)
        rs = (dome_r + 2.0) * (1.0 - 0.86 * ts)
        hs = 8.5 + (dome_h - 8.5) * np.sin(0.5 * math.pi * ts) ** 0.88 + 2.8 * np.sin(math.pi * ts)
        ang_t = ang + 0.22 * ts  # subtle heroic forge twist!
        pts_rib = np.column_stack([rs * np.cos(ang_t), rs * np.sin(ang_t), hs])
        # Build flat-space 3D swept rib before warping onto shield dome
        rings = []
        sec = _sweep_section_2d("gothic_keel")
        for i in range(len(pts_rib)):
            t_vec = pts_rib[min(i + 1, len(pts_rib) - 1)] - pts_rib[max(i - 1, 0)]
            t_vec /= max(float(np.linalg.norm(t_vec)), 1e-9)
            n_up = np.array([0.0, 0.0, 1.0])
            b_vec = np.cross(n_up, t_vec)
            b_len = float(np.linalg.norm(b_vec))
            b_vec = b_vec / b_len if b_len > 1e-6 else np.array([1.0, 0.0, 0.0])
            n_o = np.cross(t_vec, b_vec)
            n_o /= max(float(np.linalg.norm(n_o)), 1e-9)
            w_r = 3.8 * (1.0 - 0.55 * ts[i])
            h_r = 3.4 * (1.0 - 0.45 * ts[i])
            rings.append(pts_rib[i][None, :] + (sec[:, 0:1] * w_r) * b_vec[None, :] + (sec[:, 1:2] * h_r) * n_o[None, :])
        parts.append(loft_rings_manifold(rings, cap_ends=True, name=f"umbo_rib_{k}"))

    # 3. Bold forged rivets pinning the umbo flange
    r_riv = 0.5 * (flange_r + dome_r + 2.0)
    for k in range(n_rivets):
        ang = 2.0 * math.pi * (k + 0.5) / n_rivets
        riv = revolve_profile_rz([(0.0, 0.0), (5.0, 0.0), (4.6, 7.6), (2.8, 10.6), (0.0, 11.4)], segs=16)
        parts.append(riv.translate([r_riv * math.cos(ang), r_riv * math.sin(ang), 0.0]))

    boss_flat = batch_union(parts).translate([u0, v0, 0.0])
    return surf.warp_flat(boss_flat, max_edge=5.0)


def build_circular_darboux_braid_ring(
    surf: ShieldSurface,
    u0: float = 0.0,
    v0: float = 0.0,
    r_mid: float = 152.0,
    band_amp: float = 20.0,
    n_waves: int = 12,
    n_strands: int = 3,
    h_base: float = 4.2,
    over_amp: float = 2.8,
    ribbon_hw: float = 5.4,
    ribbon_hh: float = 2.8,
    profile: str = "double_grooved",
) -> mf.Manifold:
    """
    True 3D Over-Under Norse/Celtic Circular Darboux Braid Ring riding directly on
    the curved 3D shield dome! (Direct circular generalization of `norse_knotwork` V13!)
    """
    n_pts = max(n_waves * 22, 180)
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    strands: List[mf.Manifold] = []
    for k in range(n_strands):
        ph = 2.0 * math.pi * k / n_strands
        # Radial wave oscillates smoothly while height `h` oscillates 90° out of phase -> TRUE OVER-UNDER crossings!
        r_k = r_mid + band_amp * np.sin(n_waves * ths + ph)
        h_k = h_base + over_amp * np.cos(n_waves * ths + ph)
        uv_k = np.column_stack([u0 + r_k * np.cos(ths), v0 + r_k * np.sin(ths)])
        strands.append(
            surf.sweep_curve_on_surface(
                uv_k, h_k, half_w=ribbon_hw, half_h=ribbon_hh, profile=profile, closed_loop=True
            )
        )
    return batch_union(strands)


def build_wood_plank_grooves_cutter(
    surf: ShieldSurface,
    u_positions: Sequence[float],
    v_min: float = -300.0,
    v_max: float = 300.0,
    groove_w: float = 2.4,
    groove_depth: float = 2.2,
) -> mf.Manifold:
    """Carve crisp medieval/Viking V-grooved vertical wood-plank seams conformally along the shield face!"""
    cutters: List[mf.Manifold] = []
    vs = np.linspace(v_min, v_max, 40)
    for ux in u_positions:
        uv = np.column_stack([np.full(40, float(ux)), vs])
        cutters.append(
            surf.sweep_curve_on_surface(
                uv, h_vals=0.6, half_w=groove_w, half_h=groove_depth + 0.6, profile="gothic_keel", closed_loop=False
            )
        )
    return batch_union(cutters)


def build_hammer_peen_dimples_on_surface(
    surf: ShieldSurface,
    uv_centers: Sequence[Tuple[float, float]],
    dimple_r: float = 11.0,
    dimple_depth: float = 0.85,
    seed: int = 42,
) -> mf.Manifold:
    """Carve organic blacksmith hand-hammered peen facets across selected flat armor cheeks!"""
    rng = np.random.default_rng(seed)
    spheres: List[mf.Manifold] = []
    # Sphere radius R_s such that chord radius dimple_r has sagitta dimple_depth:
    r_s = (dimple_r * dimple_r + dimple_depth * dimple_depth) / (2.0 * dimple_depth)
    base_sph = mf.Manifold.sphere(r_s, circular_segments=14)
    for u, v in uv_centers:
        jitter_s = float(rng.uniform(0.84, 1.16))
        d_j = dimple_depth * float(rng.uniform(0.75, 1.25))
        P, _, _, N = surf.eval_frame(np.array([u]), np.array([v]))
        c_pos = P[0] + (r_s * jitter_s - d_j) * N[0]
        spheres.append(base_sph.scale([jitter_s, jitter_s, jitter_s]).translate(c_pos.tolist()))
    return batch_union(spheres)


def build_elder_futhark_ring_on_surface(
    surf: ShieldSurface,
    runes: Sequence[str],
    r_ring: float = 205.0,
    u0: float = 0.0,
    v0: float = 0.0,
    rune_h: float = 22.0,
    rune_w: float = 13.0,
    stroke_r: float = 1.65,
    h_bot: float = -1.8,
    h_top: float = 4.6,
    start_deg: float = 90.0,
) -> mf.Manifold:
    """Place radially oriented crisp Elder Futhark runes around a circular ring (emboss OR engrave cutter!)."""
    n = len(runes)
    parts: List[mf.Manifold] = []
    for k, rname in enumerate(runes):
        ang_deg = start_deg - (360.0 * k / n)  # clockwise reading order
        ang_r = math.radians(ang_deg)
        rn = nk.make_elder_futhark_rune_flat(
            rname, cx=0.0, cy=0.0, height=rune_h, width=rune_w,
            half_w=stroke_r, z_bot=h_bot, z_top=h_top,
        )
        # Rotate so rune vertical axis points radially outward
        rn = rn.rotate([0.0, 0.0, ang_deg - 90.0]).translate([u0 + r_ring * math.cos(ang_r), v0 + r_ring * math.sin(ang_r), 0.0])
        parts.append(rn)
    return surf.warp_flat(batch_union(parts), max_edge=4.0)


def build_volumetric_coral_web_on_surface(
    surf: ShieldSurface,
    outline_uv: Sequence[Tuple[float, float]],
    inset_mm: float = 28.0,
    h_bot: float = -7.0,
    h_top: float = 2.6,
    n_cells: int = 85,
    wall_half_w: float = 3.8,
    seed: int = 404,
    vox: float = 3.0,
    radial_vary: bool = False,
) -> mf.Manifold:
    """
    True Volumetric Organic Morphogenesis (EmberCore V9/V10 technique transferred to shields!):
    Generates an organic 3D Lloyd-relaxed Voronoi trabecular bone/coral webbing SDF inside the
    shield outline via `manifold3d.Manifold.level_set()`, yielding organically rounded struts,
    smooth trabecular junctions, and deep porous fenestrations warped conformally onto the dome!
    """
    from scipy.spatial import cKDTree
    from matplotlib.path import Path as MplPath

    cs_in = mf.CrossSection([ensure_ccw_2d(outline_uv)]).offset(-inset_mm, mf.JoinType.Miter)
    polys = cs_in.to_polygons()
    if not polys:
        return mf.Manifold()
    poly_in = np.asarray(polys[0], dtype=np.float64)
    u_min, u_max = float(poly_in[:, 0].min()) - 12.0, float(poly_in[:, 0].max()) + 12.0
    v_min, v_max = float(poly_in[:, 1].min()) - 12.0, float(poly_in[:, 1].max()) + 12.0

    # Seed Voronoi centers organically inside the inset shield silhouette with multi-scale bias if requested
    rng = np.random.default_rng(seed)
    mpath = MplPath(poly_in)
    pts_cand = np.column_stack([rng.uniform(u_min, u_max, n_cells * 10), rng.uniform(v_min, v_max, n_cells * 10)])
    inside = pts_cand[mpath.contains_points(pts_cand)]
    if radial_vary and len(inside) > n_cells * 2:
        # Concentrate smaller cells near the central boss and let larger sweeping bone alveoli form near the flanks!
        rad = np.hypot(inside[:, 0], inside[:, 1])
        keep_prob = np.clip(1.0 - 0.58 * (rad / max(float(rad.max()), 1.0)), 0.22, 1.0)
        sel = inside[rng.random(len(inside)) < keep_prob]
        centers = sel[:n_cells].copy() if len(sel) >= n_cells else inside[:n_cells].copy()
    else:
        centers = inside[:n_cells].copy() if len(inside) >= n_cells else inside.copy()

    # Fast 2D grid evaluation (`152 x 184`) for Lloyd relaxation & Voronoi bone-wall distance field
    nu, nv = 152, 184
    us = np.linspace(u_min, u_max, nu)
    vs = np.linspace(v_min, v_max, nv)
    uu, vv = np.meshgrid(us, vs, indexing="ij")
    grid_uv = np.column_stack([uu.ravel(), vv.ravel()])
    mask_in = mpath.contains_points(grid_uv).reshape(nu, nv)

    for _ in range(1 if radial_vary else 2):
        tree = cKDTree(centers)
        _, idx = tree.query(grid_uv[mask_in.ravel()], k=1)
        g_in = grid_uv[mask_in.ravel()]
        for c_i in range(len(centers)):
            sel = g_in[idx == c_i]
            if len(sel) > 0:
                centers[c_i] = sel.mean(axis=0)

    tree = cKDTree(centers)
    dists, _ = tree.query(grid_uv, k=2)
    ridge_d = (0.5 * (dists[:, 1] - dists[:, 0])).reshape(nu, nv)
    # Multi-scale organic thickness modulation: thicker struts toward edges, finer trabeculae inside
    r_norm = np.clip(np.hypot(uu, vv) / max(abs(u_max - u_min) * 0.5, 1.0), 0.0, 1.2)
    ripple = 0.85 * np.sin(0.055 * uu + 0.04 * vv) * np.cos(0.045 * uu - 0.06 * vv) + (0.65 * r_norm if radial_vary else 0.0)
    field_2d = (wall_half_w + ripple) - ridge_d

    from scipy.ndimage import distance_transform_edt
    dx_g = (u_max - u_min) / max(nu - 1, 1)
    dy_g = (v_max - v_min) / max(nv - 1, 1)
    d_in = distance_transform_edt(mask_in, sampling=(dx_g, dy_g))
    d_out = distance_transform_edt(~mask_in, sampling=(dx_g, dy_g))
    poly_sdf = d_in - d_out

    h_lo = h_bot - 2.5
    h_hi = h_top + 2.5
    h_mid = 0.5 * (h_bot + h_top)
    h_half = 0.5 * (h_top - h_bot)

    def _sdf_3d(x: float, y: float, z: float) -> float:
        fu = (x - u_min) / dx_g
        fv = (y - v_min) / dy_g
        if fu < 0.0 or fu >= nu - 1.001 or fv < 0.0 or fv >= nv - 1.001:
            return -10.0
        i0, j0 = int(fu), int(fv)
        du, dv = fu - i0, fv - j0
        f2 = (
            (1.0 - du) * (1.0 - dv) * field_2d[i0, j0]
            + du * (1.0 - dv) * field_2d[i0 + 1, j0]
            + (1.0 - du) * dv * field_2d[i0, j0 + 1]
            + du * dv * field_2d[i0 + 1, j0 + 1]
        )
        p2 = (
            (1.0 - du) * (1.0 - dv) * poly_sdf[i0, j0]
            + du * (1.0 - dv) * poly_sdf[i0 + 1, j0]
            + (1.0 - du) * dv * poly_sdf[i0, j0 + 1]
            + du * dv * poly_sdf[i0 + 1, j0 + 1]
        )
        dz = abs(z - h_mid) - h_half
        rim_weld = 5.2 - abs(p2 - 3.2)
        web = max(f2, rim_weld)
        d_xy = -min(web, p2)
        if d_xy > 0.0 and dz > 0.0:
            dist_out = math.hypot(d_xy, dz)
        else:
            dist_out = max(d_xy, dz)
        return -(dist_out - 0.75)

    m_flat = mf.Manifold.level_set(
        _sdf_3d,
        [u_min, v_min, h_lo, u_max, v_max, h_hi],
        float(vox),
        0.0,
        False,
    )
    if m_flat.is_empty():
        return mf.Manifold()
    return surf.warp_flat(m_flat, max_edge=0.0)


def build_barnacle_cluster_on_surface(
    surf: ShieldSurface,
    centers_uv_r: Sequence[Tuple[float, float, float]],
    h_base: float = 2.0,
) -> mf.Manifold:
    """Build organic volcano-crater barnacle/osteoderm clusters normal to the curved shield dome."""
    parts: List[mf.Manifold] = []
    for u, v, rad in centers_uv_r:
        h_b = rad * 0.92
        b = revolve_profile_rz(
            [
                (0.0, -4.0), (rad * 1.15, -4.0), (rad * 1.05, 1.5),
                (rad * 0.72, h_b * 0.72), (rad * 0.56, h_b),
                (rad * 0.36, h_b), (rad * 0.24, h_b * 0.35), (0.0, h_b * 0.28),
            ],
            segs=10,
        ).translate([float(u), float(v), h_base])
        parts.append(b)
    return surf.warp_flat(batch_union(parts), max_edge=0.0)


def taubin_fair_manifold(
    m: mf.Manifold,
    steps: int = 8,
    lam: float = 0.45,
    mu: float = -0.47,
) -> mf.Manifold:
    """
    Volume-preserving Taubin smoothing (`pymeshlab`) on an organic `manifold3d.Manifold` host
    (Two-Stage Pre/Post-Taubin Organic Forge Law: fair the organic coral/bone host first,
    then boolean-union razor-crisp hero anatomy after!).
    """
    import pymeshlab

    if m is None or m.is_empty():
        return mf.Manifold()
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int32)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(verts, tris))
    ms.apply_coord_taubin_smoothing(lambda_=lam, mu=mu, stepsmoothnum=int(steps))
    ms.meshing_remove_null_faces()
    ms.meshing_repair_non_manifold_edges(method="Remove Faces")
    ms.meshing_repair_non_manifold_vertices(vertdispratio=0.0)
    try:
        ms.meshing_close_holes(maxholesize=100)
    except Exception:
        pass
    cm = ms.current_mesh()
    out_v = np.asarray(cm.vertex_matrix(), dtype=np.float32)
    out_f = np.asarray(cm.face_matrix(), dtype=np.uint32)
    res = mf.Manifold(mf.Mesh(vert_properties=out_v, tri_verts=out_f))
    if res.is_empty():
        return m
    return res


def build_ammonite_spiral_boss(
    surf: ShieldSurface,
    u0: float = 0.0,
    v0: float = 18.0,
    turns: float = 2.35,
    r_start: float = 5.0,
    r_end: float = 68.0,
    h_peak: float = 42.0,
    n_septa: int = 24,
) -> mf.Manifold:
    """
    Build a silky-smooth, high-subdivision mathematical logarithmic-spiral Chambered Ammonite
    / Nautilus focal boss (`260` spine stations × `22`-vertex organic cross-section) with crisp
    sculpted transverse chamber suture ribs and zero low-poly planar faceting!
    """
    n_pts = 260
    ts = np.linspace(0.0, 1.0, n_pts)
    ths = ts * turns * 2.0 * math.pi
    b_rate = math.log(max(r_end / max(r_start, 0.5), 1.5)) / (turns * 2.0 * math.pi)
    rs = r_start * np.exp(b_rate * ths)
    # Smoothly growing coiled whorl tube with crisp harmonic chamber suture corrugations!
    tube_r = np.maximum(3.8, rs * 0.34)
    septa_wave = np.sin(ts * n_septa * 2.0 * math.pi)
    # Sharp forward-swept suture crests + gentle concave chamber troughs
    septa_mod = 1.0 + (0.14 * septa_wave + 0.045 * np.sin(2.0 * ts * n_septa * 2.0 * math.pi)) * (ts ** 0.55)
    hs = 10.0 + (h_peak - 10.0) * (1.0 - 0.50 * ts) * (0.45 + 0.55 * np.sin(math.pi * (0.12 + 0.85 * ts)))

    pts3 = np.column_stack([rs * np.cos(ths), rs * np.sin(ths), hs])
    T = np.gradient(pts3, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    N_up = np.tile(np.array([0.0, 0.0, 1.0]), (n_pts, 1))
    B = np.cross(N_up, T)
    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-12)
    N_o = np.cross(T, B)
    N_o /= np.maximum(np.linalg.norm(N_o, axis=1, keepdims=True), 1e-12)

    # Smooth 22-vertex organic ribbed-whorl section with subtle dorsal keel crest (ZERO low-poly facets!)
    ths_s = np.linspace(0.0, 2.0 * math.pi, 22, endpoint=False)
    sec_b = np.cos(ths_s)
    sec_n = np.sin(ths_s) + 0.14 * np.maximum(0.0, np.sin(ths_s)) ** 3  # subtle crisp dorsal ridge!
    sec = np.column_stack([sec_b, sec_n])

    rings = []
    for i in range(n_pts):
        rw = float(tube_r[i] * septa_mod[i])
        rh = float(tube_r[i] * 0.96 * septa_mod[i])
        ring = pts3[i][None, :] + (sec[:, 0:1] * rw) * B[i][None, :] + (sec[:, 1:2] * rh) * N_o[i][None, :]
        rings.append(ring)

    whorl = loft_rings_manifold(rings, cap_ends=True, name="ammonite_whorl_hi")
    # Smooth high-segment sculpted collar cushion anchoring the ammonite cleanly into the curved dome
    base_pad = revolve_profile_rz(
        [(0.0, -8.0), (r_end * 1.08, -8.0), (r_end * 1.04, 3.5), (r_end * 0.72, 13.0), (0.0, 20.0)], segs=72
    )
    boss_flat = batch_union([base_pad, whorl]).translate([u0, v0, 0.0])
    return surf.warp_flat(boss_flat, max_edge=4.0)


# ==============================================================================
# 5. OFFICIAL FOUNDRY MAKER'S MARK (`COSPLAY / DAD 3D`) + V3 REAR ERGONOMICS
# ==============================================================================
def build_foundry_mark_plaque(
    surf: ShieldSurface,
    u0: float,
    v0: float,
    h_rear: float,
    shield_width_mm: float = 40.0,
    plaque_thick: float = 2.4,
    relief_h: float = 1.45,
) -> mf.Manifold:
    """
    Build a watertight, conformal raised chamfered Foundry Maker's Mark badge carrying the
    official Primary Armorer's Shield (`COSPLAY / DAD 3D`, strictly `>= 20 mm`, NEVER `CD3D`)
    oriented LEFT-TO-RIGHT upright when viewing the rear (`+Y`) of the shield!
    """
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from cosplaydad.cad import maker_mark as mm

    sw = max(float(shield_width_mm), 24.0)
    scale = sw / 30.0
    px_mm = 32.0
    mask_img, cw_base, ch_base = mm.make_full_stamp_mask(px_per_mm=px_mm)
    cw_mm = cw_base * scale + 6.0
    ch_mm = ch_base * scale + 6.0
    art_w = cw_base * scale
    art_h = ch_base * scale
    eff_px = px_mm / scale

    arr = np.asarray(mask_img, dtype=np.float32) / 255.0
    inside = arr >= 0.5
    sdf_mm = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / eff_px
    # Crisp 45-degree beveled raised lettering/shield stroke heightfield (0 outside -> relief_h inside)
    rel_raw = np.clip((sdf_mm + 0.12) * 1.15, 0.0, float(relief_h))
    rel_grid = gaussian_filter(rel_raw, sigma=0.05 * eff_px).astype(np.float32)

    nx, ny = 86, 78
    xs = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float64)
    ys = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny, dtype=np.float64)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")  # shape (nx, ny)

    # Rear-view orientation: viewing from +Y toward -Y, visual RIGHT is -X and visual UP is +Y!
    H_img, W_img = rel_grid.shape
    fx = ((0.5 * art_w - XX) / art_w) * (W_img - 1)
    fy = ((0.5 * art_h - YY) / art_h) * (H_img - 1)
    valid = (fx >= 0.0) & (fx < W_img - 1.001) & (fy >= 0.0) & (fy < H_img - 1.001)

    rel = np.zeros_like(XX, dtype=np.float64)
    if np.any(valid):
        x0 = np.floor(fx[valid]).astype(np.int32)
        y0 = np.floor(fy[valid]).astype(np.int32)
        tx = fx[valid] - x0
        ty = fy[valid] - y0
        rel[valid] = (
            (1.0 - tx) * (1.0 - ty) * rel_grid[y0, x0]
            + tx * (1.0 - ty) * rel_grid[y0, x0 + 1]
            + (1.0 - tx) * ty * rel_grid[y0 + 1, x0]
            + tx * ty * rel_grid[y0 + 1, x0 + 1]
        )

    # Chamfered octagonal-edge badge plinth (sits flush into solid rear wall at +3.2 mm, protrudes -plaque_thick)
    edge_dx = 0.5 * cw_mm - np.abs(XX)
    edge_dy = 0.5 * ch_mm - np.abs(YY)
    chamf = np.clip(np.minimum(edge_dx, edge_dy) / 2.2, 0.0, 1.0)
    h_bot = (h_rear + 0.6) - (plaque_thick + 0.6) * chamf - rel * chamf
    h_top = np.full_like(XX, h_rear + 3.2)

    # Assemble closed right-handed watertight heightfield solid in flat space (u, v, h)
    # Vertex indexing: bottom grid = 0..N-1 (facing -h), top grid = N..2N-1 (facing +h)
    N = nx * ny
    u_g = (u0 + XX).ravel()
    v_g = (v0 + YY).ravel()
    verts_bot = np.column_stack([u_g, v_g, h_bot.ravel()])
    verts_top = np.column_stack([u_g, v_g, h_top.ravel()])
    verts = np.vstack([verts_bot, verts_top]).astype(np.float32)

    idx = np.arange(N, dtype=np.uint32).reshape(nx, ny)
    i00 = idx[:-1, :-1].ravel()
    i10 = idx[1:, :-1].ravel()
    i11 = idx[1:, 1:].ravel()
    i01 = idx[:-1, 1:].ravel()
    t00, t10, t11, t01 = i00 + N, i10 + N, i11 + N, i01 + N

    # +h top cap: (t00, t10, t11) & (t00, t11, t01) -> normal = +X x +Y = +h!
    # -h bottom relief face: reversed -> normal = -h (pointing outward toward rear +Y)!
    tris = [
        np.column_stack([t00, t10, t11]),
        np.column_stack([t00, t11, t01]),
        np.column_stack([i00, i11, i10]),
        np.column_stack([i00, i01, i11]),
    ]
    # 4 perimeter walls stitched CCW
    def _wall(b_line: np.ndarray, t_line: np.ndarray) -> List[np.ndarray]:
        return [
            np.column_stack([b_line[:-1], b_line[1:], t_line[1:]]),
            np.column_stack([b_line[:-1], t_line[1:], t_line[:-1]]),
        ]

    # y=0 (bottom, normal -Y): x increasing
    tris.extend(_wall(idx[:, 0], idx[:, 0] + N))
    # x=nx-1 (right, normal +X): y increasing
    tris.extend(_wall(idx[-1, :], idx[-1, :] + N))
    # y=ny-1 (top, normal +Y): x decreasing
    tris.extend(_wall(idx[::-1, -1], idx[::-1, -1] + N))
    # x=0 (left, normal -X): y decreasing
    tris.extend(_wall(idx[0, ::-1], idx[0, ::-1] + N))

    all_f = np.vstack(tris).astype(np.uint32)
    m_flat = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=all_f))
    if m_flat.is_empty():
        return mf.Manifold()
    return surf.warp_flat(m_flat, max_edge=0.0)


def add_rear_ergonomics(
    shield_body: mf.Manifold,
    surf: ShieldSurface,
    mode: str = "forearm_straps",
    hull_thickness: float = 10.0,
    u0: float = 0.0,
    v0: float = 0.0,
    span_x: float = 180.0,
    span_z: float = 240.0,
    knuckle_cup: bool = False,
    coffer_outline: Optional[Sequence[Tuple[float, float]]] = None,
    coffer_depth: float = 0.0,
    coffer_keepout_r: float = 0.0,
    bowl_depth: float = 26.0,
    n_radial_ribs: int = 8,
    wrist_straps: bool = True,
    mark_uv: Optional[Tuple[float, float]] = None,
    add_foundry_mark: bool = True,
) -> mf.Manifold:
    """
    V3 Collector-Prop Wearable Cosplay Rear Ergonomics (ZERO rib/strap collisions,
    ZERO bleed-through, deep structural coffering for <=1.45kg weight, dual forearm straps
    OR radially ribbed center-grip buckler architecture, + official `COSPLAY / DAD 3D` Mark!):
      - `coffer_keepout_r > 0`: Leaves a sealed circular boss housing behind deeply recessed
        front dials/lanterns (prevents see-through bleed-through like V2 S09!).
      - `mode == "center_grip"` (Bucklers / Viking Rounds / Targes / Chimalli):
          1. Safe contoured rear fist-bowl (`bowl_depth` + protective inner backing shell so
             front carvings NEVER bleed through!).
          2. `n_radial_ribs` architectural radial stiffening ribs radiating from the umbo ring
             to the rear perimeter rim, framing crisp coffered weight-relief sectors!
          3. Contoured vertical oval handle bar (`136 mm` clear gloved bay) + octagonal bolted
             gusset pads + optional twin flanking wrist-stabilizer strap loops (`wrist_straps=True`)!
      - `mode == "forearm_straps"` (Kites / Pavises / Mecha / Elven / Winged / Lanterns):
          1. FULL DUAL-POINT FOREARM HARNESS: TWO parallel heavy-duty `46 mm` webbing strap
             bridges (elbow cuff at `u0 - 82` + mid-forearm cuff at `u0 - 16`) with `20+ mm`
             unobstructed strap tunnel!
          2. Right Contoured Vertical Hand-Grip Bar at `u0 + 70` (`134 mm` clear gloved fist bay).
          3. NON-COLLIDING Outer Structural Rib Frame placed STRICTLY OUTSIDE the `±124 mm`
             arm channel so ZERO stiffening rib ever crosses behind a strap or grip arch!
      - Official Foundry Maker's Mark (`COSPLAY / DAD 3D`, `40 mm` shield width) embedded cleanly
        in an unobstructed rear concave bay!
    """
    body = shield_body
    eff_thick = float(hull_thickness)

    # 1. Rear weight-relief coffering (leaves crisp 26 mm perimeter rim lip + optional center keepout!)
    if coffer_outline is not None and coffer_depth > 0.5:
        cs_cof = mf.CrossSection([ensure_ccw_2d(coffer_outline)]).offset(-26.0, mf.JoinType.Miter)
        if coffer_keepout_r > 8.0:
            ths_k = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
            ko_poly = [(u0 + coffer_keepout_r * math.cos(t), v0 + coffer_keepout_r * math.sin(t)) for t in ths_k]
            cs_cof = cs_cof - mf.CrossSection([ensure_ccw_2d(ko_poly)])
        polys_c = cs_cof.to_polygons()
        if polys_c:
            all_pts = np.vstack([np.asarray(p, dtype=np.float64) for p in polys_c])
            u_min, u_max = float(all_pts[:, 0].min()) - 12.0, float(all_pts[:, 0].max()) + 12.0
            v_min, v_max = float(all_pts[:, 1].min()) - 12.0, float(all_pts[:, 1].max()) + 12.0
            h_cof_top = -hull_thickness + coffer_depth
            sheet_c = surf.build_smooth_dome_sheet(
                u_min, u_max, v_min, v_max, h_back=-hull_thickness - 22.0, h_front=h_cof_top, nu=52, nv=56
            )
            prism_c = surf.warp_flat(
                mf.Manifold.extrude(cs_cof, 36.0).translate([0.0, 0.0, -hull_thickness - 24.0]), max_edge=7.5
            )
            body = body - (sheet_c ^ prism_c)
            eff_thick = hull_thickness - coffer_depth

    h_rear = -eff_thick
    h_arm = -hull_thickness if coffer_keepout_r > 80.0 else h_rear

    def _make_wide_cuff_bridge(uc: float, vc_b: float, h_base: float, strap_w: float = 48.0, arch_h: float = 18.0) -> mf.Manifold:
        n_s = 30
        ts = np.linspace(-1.0, 1.0, n_s)
        y_loc = ts * (strap_w * 0.5 + 20.0)
        arg = np.clip(0.5 * math.pi * ts / 0.68, -0.5 * math.pi, 0.5 * math.pi)
        lift = np.where(np.abs(ts) < 0.68, np.maximum(0.0, np.cos(arg)) ** 0.62, 0.0)
        h_loc = h_base + 5.0 - (arch_h + 8.5) * lift
        uv_s = np.column_stack([np.full(n_s, uc), vc_b + y_loc])
        arch = surf.sweep_curve_on_surface(uv_s, h_loc, half_w=12.5, half_h=5.6, profile="cnc_chamfer", closed_loop=False)
        feet = []
        for s_end in (-1.0, 1.0):
            fy = vc_b + s_end * (strap_w * 0.5 + 18.0)
            fp_m = revolve_profile_rz([(0.0, h_base + 5.5), (17.0, h_base + 5.5), (14.5, h_base - 6.5), (0.0, h_base - 8.0)], segs=8)
            feet.append(surf.warp_flat(fp_m.translate([uc, fy, 0.0]), max_edge=6.0))
        return batch_union([arch, *feet])

    if mode == "center_grip":
        parts_cg: List[mf.Manifold] = []
        if knuckle_cup:
            cup_flat = revolve_profile_rz(
                [
                    (0.0, h_rear + 10.0), (58.0, h_rear + 10.0), (68.0, h_rear - 2.0),
                    (74.0, h_rear - 2.0), (74.0, h_rear + 5.0), (62.0, h_rear + 16.0),
                    (0.0, h_rear + 16.0),
                ],
                segs=56,
            ).translate([u0, v0, 0.0])
            body = batch_union([body, surf.warp_flat(cup_flat, max_edge=5.0)])
        else:
            # Safe contoured rear fist-bowl + protective closed rear dome shell (ZERO front carving bleed!)
            bd = max(14.0, min(float(bowl_depth), 34.0))
            # First ensure a solid backing dome cap (`h_rear + bd .. h_rear + bd + 5.0`) seals the bowl roof!
            roof_cap = revolve_profile_rz(
                [
                    (0.0, h_rear + bd + 5.5), (44.0, h_rear + bd + 5.5), (60.0, h_rear + bd * 0.45),
                    (66.0, h_rear - 4.0), (52.0, h_rear - 4.0), (52.0, h_rear + 3.0),
                    (38.0, h_rear + bd - 1.0), (0.0, h_rear + bd - 1.0),
                ],
                segs=64,
            ).translate([u0, v0, 0.0])
            cav_flat = revolve_profile_rz(
                [
                    (0.0, h_rear - 22.0), (54.0, h_rear - 22.0), (52.0, h_rear + 1.0),
                    (44.0, h_rear + bd * 0.52), (30.0, h_rear + bd * 0.88), (12.0, h_rear + bd),
                    (0.0, h_rear + bd),
                ],
                segs=64,
            ).translate([u0, v0, 0.0])
            body = batch_union([body, surf.warp_flat(roof_cap, max_edge=6.0)]) - surf.warp_flat(cav_flat, max_edge=6.0)
            lip_ring = revolve_profile_rz(
                [(50.0, h_rear - 5.0), (68.0, h_rear - 5.0), (68.0, h_rear + 4.5), (50.0, h_rear + 4.5)], segs=64
            ).translate([u0, v0, 0.0])
            parts_cg.append(surf.warp_flat(lip_ring, max_edge=5.5))

        # Clean 4-diagonal X-rib architecture: 100% clear of 3/9 o'clock wrist straps AND 6 o'clock Maker's Mark bay!
        if n_radial_ribs >= 4:
            r_rib_out = min(span_x, span_z) * 0.90
            diag_angles_deg = [44.0, 136.0, 224.0, 316.0]
            for ad in diag_angles_deg:
                ang_r = math.radians(ad)
                rs_r = np.linspace(64.0, r_rib_out, 18)
                uv_r = np.column_stack([u0 + rs_r * math.cos(ang_r), v0 + rs_r * math.sin(ang_r)])
                parts_cg.append(surf.sweep_curve_on_surface(uv_r, h_rear - 3.2, half_w=7.4, half_h=4.6, profile="cnc_chamfer", taper_ends=True))
            # Outer circular concentric structural tie-ring linking the radial ribs cleanly!
            ths_tie = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
            r_tie = r_rib_out * 0.92
            parts_cg.append(
                surf.sweep_curve_on_surface(
                    np.column_stack([u0 + r_tie * np.cos(ths_tie), v0 + r_tie * np.sin(ths_tie)]),
                    h_rear - 3.0, half_w=7.5, half_h=4.4, profile="cnc_chamfer", closed_loop=True,
                )
            )

        # Contoured vertical oval center-grip handle bar spanning cleanly across the hollow umbo bowl!
        # Shortened slightly at bottom (`v_bot`) so 6 o'clock dead-center showcases the Foundry Mark unobstructed!
        n_b = 52
        v_top = min(span_z * 0.70, 142.0)
        v_bot = min(span_z * 0.56, 108.0)
        vs = np.linspace(v0 - v_bot, v0 + v_top, n_b)
        us = np.full(n_b, u0)
        grip_arch = np.exp(-((vs - v0) / 58.0) ** 2)
        h_bar = (h_rear - 4.0) - 34.0 * grip_arch
        hw_bar = 14.2 - 1.4 * grip_arch
        hh_bar = 8.5 + 4.5 * grip_arch
        parts_cg.append(
            surf.sweep_curve_on_surface(
                np.column_stack([us, vs]), h_bar, half_w=hw_bar, half_h=hh_bar, profile="round", closed_loop=False
            )
        )
        for dv, pw in ((-v_bot + 6.0, 32.0), (-74.0, 32.0), (74.0, 34.0), (v_top - 8.0, 34.0)):
            p_c = revolve_profile_rz(
                [(0.0, h_rear + 5.0), (pw * 0.54, h_rear + 5.0), (pw * 0.42, h_rear - 7.0), (0.0, h_rear - 8.5)], segs=8
            )
            parts_cg.append(surf.warp_flat(p_c.translate([u0, v0 + dv, 0.0]), max_edge=6.0))

        # Optional twin flanking wrist-stabilizer strap loops (`±108 mm` on horizontal axis) so large targes never spin!
        if wrist_straps:
            for sx in (-1.0, 1.0):
                parts_cg.append(_make_wide_cuff_bridge(u0 + sx * min(span_x * 0.54, 108.0), v0, h_rear, strap_w=42.0, arch_h=15.0))

        if add_foundry_mark:
            mu, mv = mark_uv if mark_uv is not None else (u0, v0 - min(span_z * 0.77, 146.0))
            parts_cg.append(build_foundry_mark_plaque(surf, mu, mv, h_rear, shield_width_mm=36.0, plaque_thick=2.8, relief_h=1.60))

        return batch_union([body, *parts_cg])

    # FULL DUAL-POINT FOREARM HARNESS + NON-COLLIDING STRUCTURAL FRAME (`mode == "forearm_straps"` V3)
    parts: List[mf.Manifold] = [body]
    u_elbow = u0 - min(span_x * 0.46, 82.0)
    u_wrist = u0 - min(span_x * 0.08, 16.0)
    u_grip = u0 + min(span_x * 0.40, 72.0)

    # 1. DUAL HEAVY-DUTY FOREARM STRAP BRIDGES (Elbow Cuff + Mid-Forearm Stabilizer — ZERO single-staple look!)
    parts.append(_make_wide_cuff_bridge(u_elbow, v0, h_arm, strap_w=52.0, arch_h=18.0))
    parts.append(_make_wide_cuff_bridge(u_wrist, v0, h_arm, strap_w=46.0, arch_h=16.5))

    # 2. Right Contoured Vertical Hand-Grip Bar (symmetrically balanced opposite the dual forearm straps!)
    n_g = 36
    ts_g = np.linspace(-1.0, 1.0, n_g)
    g_half = 84.0  # Generous `126+ mm` clear inner gloved-hand bay!
    arch_g = np.maximum(0.0, np.cos(0.5 * math.pi * ts_g)) ** 0.58
    h_g = h_arm + 5.0 - 50.0 * arch_g
    uv_g = np.column_stack([np.full(n_g, u_grip), v0 + ts_g * g_half])
    parts.append(
        surf.sweep_curve_on_surface(
            uv_g, h_g, half_w=13.0 + 1.8 * arch_g, half_h=10.5 + 2.2 * arch_g, profile="round", closed_loop=False
        )
    )
    for s_end in (-1.0, 1.0):
        gp_m = revolve_profile_rz([(0.0, h_arm + 5.5), (18.5, h_arm + 5.5), (15.5, h_arm - 7.5), (0.0, h_arm - 9.0)], segs=8)
        parts.append(surf.warp_flat(gp_m.translate([u_grip, v0 + s_end * g_half, 0.0]), max_edge=6.0))

    # 3. NON-COLLIDING OUTER STRUCTURAL STIFFENING RIBS (STRICTLY OUTSIDE `±126 mm` ARM TUNNEL — ZERO OVERLAP!)
    v_rib_off = max(126.0, min(span_z * 0.54, 142.0))
    rib_x = min(span_x * 0.68, 126.0)
    for sv in (-1.0, 1.0):
        vr = v0 + sv * v_rib_off
        uv_h = np.column_stack([np.linspace(u0 - rib_x, u0 + rib_x, 24), np.full(24, vr)])
        parts.append(surf.sweep_curve_on_surface(uv_h, h_rear - 3.2, half_w=8.2, half_h=5.2, profile="cnc_chamfer", taper_ends=True))
    # Upper central structural spine strictly ABOVE top rib; lower bay reserved cleanly for Foundry Mark Cartouche!
    v_u0 = v0 + (v_rib_off + 6.0)
    v_u1 = v0 + min(span_z * 0.86, 206.0)
    if (v_u1 - v_u0) > 22.0:
        uv_v = np.column_stack([np.full(14, u0), np.linspace(v_u0, v_u1, 14)])
        parts.append(surf.sweep_curve_on_surface(uv_v, h_rear - 3.2, half_w=8.2, half_h=5.2, profile="cnc_chamfer", taper_ends=True))

    # 4. OFFICIAL FOUNDRY MAKER'S MARK (`COSPLAY / DAD 3D`, `40 mm` shield badge) in crisp unobstructed lower bay!
    if add_foundry_mark:
        mu, mv = mark_uv if mark_uv is not None else (u0, v0 - (v_rib_off + 38.0))
        parts.append(build_foundry_mark_plaque(surf, mu, mv, h_rear, shield_width_mm=40.0))

    return batch_union(parts)
