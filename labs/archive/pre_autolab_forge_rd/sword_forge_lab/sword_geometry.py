#!/usr/bin/env python3
"""
Programmatic Cosplay Sword CAD Geometry Kernel (`sword_geometry.py`)
====================================================================
Zero-Tripo, pure-analytical `manifold3d` + `numpy` + EmberCore SDK full-scale weapon
geometry primitives for forging museum-grade cosplay swords (`900–1220 mm`, `open=0, nm=0, isl=1`).

Extends proven `@CosplayDad3D` EmberCore CAD laws into full-length sword engineering:
  - True arc-length curved-spine blade lofting (`katana_shinogi`, `single_edge_saber`,
    `khopesh`, `elven_leaf`, `hollow_ground`, `triple_fuller_rapier`, `flamberge`)
  - True 3D swept-hilt rapier cages & Scottish basket-hilt domes
  - Authentic Japanese `tsuka-maki` diamond ito-wrap + pierced `asanoha` kumiko `tsuba` + `habaki`
  - Monumental sword pommels (cathedral spire, armillary sphere, Petersen 5-lobe, scent-stopper,
    fishtail gothic, Egyptian lotus, Ottoman pistol-grip, CNC carabiner)
  - Volumetric SDF `smax` bone/coral/root morphogenesis + post-Taubin razor anatomical ridges
  - Full EmberCore SDK interop (`cap_primitives`, `filigree_primitives`, `gothic_cathedral`,
    `norse_knotwork`, `celtic_knotwork_weave`, `clockwork_horology`, `steampunk_clockwork`,
    `scifi_mecha`, `organic_morphogenesis`)

Coordinate Convention:
  - `+Z` : Pommel bottom (`Z = 0`) -> Grip -> Guard -> Ricasso -> Blade Tip (`Z = L_total`)
  - `±X` : Blade width & Crossguard quillon span (front silhouette plane is XZ)
  - `±Y` : Blade thickness & 3D basket/knuckle-bow relief depth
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


def loft_rings_manifold(
    rings_xyz: Sequence[np.ndarray],
    cap_ends: bool = True,
    closed_loop: bool = False,
    name: str = "loft",
) -> mf.Manifold:
    return cp.build_lofted_solid(list(rings_xyz), cap_ends=cap_ends, closed_loop=closed_loop, name=name)


def revolve_profile_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 96,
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


# ==============================================================================
# 2. SCULPTED SWORD BLADE LOFTING ENGINE (STRAIGHT + TRUE CURVED-SPINE!)
# ==============================================================================
def blade_section_2d(
    section_kind: str,
    x_left: float,
    x_right: float,
    x_ridge: float,
    half_thick: float,
    edge_half_t: float = 1.05,
    fuller_w_frac: float = 0.0,
    fuller_d_frac: float = 0.0,
    hollow_k: float = 0.36,
    twin_fuller: bool = False,
) -> np.ndarray:
    """
    Generate a clean 36-vertex CCW 2D sword cross-section `(x_local, y_thick)` with
    convention-safe rounded edge lands (`~2.0-2.3 mm` thick edges) and razor-crisp bevel arrises.
    Supports:
      `diamond`, `hollow_ground`, `hex_fuller`, `triple_fuller_rapier`,
      `katana_shinogi`, `single_edge_saber`, `lens_leaf`.
    """
    ht = max(half_thick, edge_half_t + 0.45)
    et = min(edge_half_t, ht * 0.65)
    xl = float(x_left)
    xr = float(x_right)
    xc = float(np.clip(x_ridge, xl + 0.14 * (xr - xl), xr - 0.14 * (xr - xl)))
    span_l = max(xc - xl, 0.5)
    span_r = max(xr - xc, 0.5)

    # 17 upper stations from xr -> xl (9 right, 8 left) -> 36-vertex closed ring!
    u_r = np.array([0.0, 0.05, 0.16, 0.30, 0.45, 0.60, 0.74, 0.88, 1.0], dtype=np.float64)
    u_l = np.array([0.12, 0.26, 0.40, 0.55, 0.70, 0.84, 0.95, 1.0], dtype=np.float64)
    xs_top = np.concatenate([xr - u_r * span_r, xc - u_l * span_l])
    d_r = 1.0 - u_r
    d_l = u_l

    def eval_side(d: np.ndarray, is_spine: bool = False) -> np.ndarray:
        if section_kind == "diamond":
            y = ht * (1.0 - d) + et * d
            y = np.where(d >= 0.94, et, y)
        elif section_kind == "hollow_ground":
            concave = (1.0 - d) ** (1.0 + hollow_k * 2.15)
            y = et + (ht - et) * concave
            y = np.where(d >= 0.94, et, y)
        elif section_kind == "hex_fuller":
            y = np.where(d < 0.44, ht, et + (ht - et) * np.maximum(0.0, (1.0 - d) / 0.56))
            y = np.where(d >= 0.94, et, y)
        elif section_kind == "triple_fuller_rapier":
            # Sharp hexagonal rapier spine with proud central ridge + flanking scooped hollows
            y = np.where(d < 0.30, ht * (1.0 - 0.08 * d / 0.30), et + (ht - et) * np.maximum(0.0, (1.0 - d) / 0.70))
            if fuller_w_frac > 0.02 and fuller_d_frac > 0.02:
                # Flanking twin side-fullers leaving crisp center ridge proud!
                scoop_side = np.exp(-(((d - 0.38) / 0.14) ** 2))
                y = np.maximum(et * 0.85, y - (ht * fuller_d_frac) * scoop_side)
            y = np.where(d >= 0.94, et, y)
            return y
        elif section_kind == "katana_shinogi":
            if is_spine:
                # Authentic Japanese shinogi-ji flat + peaked iori-mune spine ridge!
                y = np.where(d < 0.78, ht * (1.0 - 0.14 * d), ht * (0.89 - 0.46 * (d - 0.78) / 0.22))
                # Optional authentic Japanese bo-hi blood groove carved right into shinogi-ji!
                if fuller_w_frac > 0.02 and fuller_d_frac > 0.02:
                    t_bh = np.clip((d - 0.42) / max(fuller_w_frac, 0.18), -1.0, 1.0)
                    scoop = np.maximum(0.0, 1.0 - t_bh * t_bh) ** 1.3
                    y = np.maximum(et * 0.85, y - (ht * fuller_d_frac) * scoop)
                return y
            else:
                # Crisp flat/slightly convex ha bevel from shinogi ridge straight to cutting edge!
                y = et + (ht - et) * ((1.0 - d) ** 0.90)
                y = np.where(d >= 0.94, et, y)
                return y
        elif section_kind == "single_edge_saber":
            if is_spine:
                # Thick squared-bevel dorsal saber spine
                y = np.where(d < 0.76, ht, ht * (1.0 - 0.32 * (d - 0.76) / 0.24))
            else:
                # Broad flat cheek with crisp lower cutting bevel
                y = np.where(d < 0.38, ht, et + (ht - et) * np.maximum(0.0, (1.0 - d) / 0.62))
                y = np.where(d >= 0.94, et, y)
        elif section_kind == "lens_leaf":
            y = et + (ht - et) * (0.76 * np.sqrt(np.maximum(0.0, 1.0 - d * d)) + 0.24 * (1.0 - d))
            y = np.where(d >= 0.94, et, y)
        else:
            y = et + (ht - et) * (1.0 - d)
            y = np.where(d >= 0.94, et, y)

        if fuller_w_frac > 0.02 and fuller_d_frac > 0.02:
            fw = max(fuller_w_frac, 0.08)
            if twin_fuller:
                # Twin parallel fullers flanking a razor proud central spine rib!
                s1 = np.exp(-(((d - 0.46 * fw) / (0.28 * fw)) ** 2))
                y = np.maximum(et * 0.80, y - (ht * fuller_d_frac) * s1)
            else:
                t_f = np.clip(d / fw, 0.0, 1.0)
                scoop = (1.0 - t_f * t_f) ** 1.35
                y = np.maximum(et * 0.80, y - (ht * fuller_d_frac) * scoop)
        return y

    is_se = section_kind in ("katana_shinogi", "single_edge_saber")
    ys_r = eval_side(d_r, is_spine=is_se)
    ys_l = eval_side(d_l, is_spine=False)
    ys_top = np.concatenate([ys_r, ys_l])

    ring_pts = [(xr + 0.28 * et, 0.0)]
    for x, y in zip(xs_top, ys_top):
        ring_pts.append((float(x), float(y)))
    ring_pts.append((xl - 0.28 * et, 0.0))
    for x, y in zip(xs_top[::-1], -ys_top[::-1]):
        ring_pts.append((float(x), float(y)))
    return np.asarray(ring_pts, dtype=np.float64)


def build_sculpted_blade(
    z_base: float,
    length: float,
    profile_fn: Callable[[float], Tuple[float, float, float, float, float, float]],
    section_kind: str = "diamond",
    n_steps: int = 128,
    edge_half_t: float = 1.05,
    hollow_k: float = 0.38,
    twin_fuller: bool = False,
    name: str = "sword_blade",
) -> mf.Manifold:
    """
    Loft a watertight 3D cosplay sword blade from `z_base` to `z_base + length`.
    `profile_fn(u)` returns `(x_left, x_right, x_ridge, half_thick, fuller_w_frac, fuller_d_frac)`.
    """
    us = np.linspace(0.0, 1.0, n_steps)
    us = np.unique(np.concatenate([us, np.linspace(0.92, 1.0, 16)]))
    rings: list[np.ndarray] = []
    for u in us:
        xl, xr, xridge, ht, fw, fd = profile_fn(float(u))
        tip_taper = 1.0 - 0.38 * max(0.0, (float(u) - 0.88) / 0.12)
        sec2d = blade_section_2d(
            section_kind=section_kind,
            x_left=xl,
            x_right=xr,
            x_ridge=xridge,
            half_thick=max(ht, 1.25),
            edge_half_t=edge_half_t * tip_taper,
            fuller_w_frac=fw,
            fuller_d_frac=fd,
            hollow_k=hollow_k,
            twin_fuller=twin_fuller,
        )
        z_cur = z_base + float(u) * length
        rings.append(np.column_stack([sec2d[:, 0], sec2d[:, 1], np.full(len(sec2d), z_cur)]))

    xl_t, xr_t, _, _, _, _ = profile_fn(1.0)
    xc_t = 0.5 * (xl_t + xr_t)
    sec_cap = blade_section_2d(
        section_kind="diamond",
        x_left=xc_t - 0.95,
        x_right=xc_t + 0.95,
        x_ridge=xc_t,
        half_thick=1.05,
        edge_half_t=0.55,
    )
    rings.append(np.column_stack([sec_cap[:, 0], sec_cap[:, 1], np.full(len(sec_cap), z_base + length + 1.6)]))
    return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_curved_spine_blade(
    centerline_xz: np.ndarray,
    profile_fn: Callable[[float], Tuple[float, float, float, float, float, float]],
    section_kind: str = "katana_shinogi",
    edge_half_t: float = 1.05,
    hollow_k: float = 0.36,
    twin_fuller: bool = False,
    name: str = "curved_sword_blade",
) -> mf.Manifold:
    """
    TRUE ARC-LENGTH CURVED-SPINE SWORD LOFTING ENGINE!
    Lofts a sword cross-section perpendicular to ANY 2D spine curve `centerline_xz [N, 2]`
    (Katana sori arc, Kilij saber sweep, Egyptian Khopesh sickle hook, Elven leaf-curve!).
    `profile_fn(u)` returns `(w_neg_normal, w_pos_normal, ridge_offset, half_thick, fw, fd)`
    in the local curve-normal coordinate (`-N` is cutting edge `-X` side, `+N` is dorsal spine `+X` side).
    """
    pts = np.asarray(centerline_xz, dtype=np.float64)
    n = len(pts)
    diffs = np.diff(pts, axis=0)
    ds = np.linalg.norm(diffs, axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    us = s_cum / max(float(s_cum[-1]), 1e-9)

    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)
    # Right-hand outward normal in XZ plane: if tangent = (0, +1) [+Z], normal = (+1, 0) [+X spine]!
    nrm = np.column_stack([tang[:, 1], -tang[:, 0]])

    rings: list[np.ndarray] = []
    for i in range(n):
        u = float(us[i])
        xl, xr, xridge, ht, fw, fd = profile_fn(u)
        tip_taper = 1.0 - 0.38 * max(0.0, (u - 0.88) / 0.12)
        sec2d = blade_section_2d(
            section_kind=section_kind,
            x_left=xl,
            x_right=xr,
            x_ridge=xridge,
            half_thick=max(ht, 1.25),
            edge_half_t=edge_half_t * tip_taper,
            fuller_w_frac=fw,
            fuller_d_frac=fd,
            hollow_k=hollow_k,
            twin_fuller=twin_fuller,
        )
        px, pz = pts[i, 0], pts[i, 1]
        nx, nz = nrm[i, 0], nrm[i, 1]
        ring3 = np.column_stack([px + sec2d[:, 0] * nx, sec2d[:, 1], pz + sec2d[:, 0] * nz])
        rings.append(ring3)

    # Rounded convention-safe tip cap extending +1.6 mm along final tangent
    xl_t, xr_t, _, _, _, _ = profile_fn(1.0)
    xc_t = 0.5 * (xl_t + xr_t)
    sec_cap = blade_section_2d("diamond", xc_t - 0.9, xc_t + 0.9, xc_t, 1.0, 0.55)
    p_end = pts[-1] + 1.6 * tang[-1]
    nx_e, nz_e = nrm[-1, 0], nrm[-1, 1]
    rings.append(np.column_stack([p_end[0] + sec_cap[:, 0] * nx_e, sec_cap[:, 1], p_end[1] + sec_cap[:, 0] * nz_e]))
    return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


# ==============================================================================
# 3. 3D SCULPTED SWEEP ENGINE FOR CROSSGUARDS, SWEPT-HILTS, QUILLONS & RIBS
# ==============================================================================
def _arm_section_2d(kind: str, n_pts: int = 24) -> np.ndarray:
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
    if kind == "folded_ito":
        return np.array([
            [1.00, -0.45], [0.82, 0.50], [0.48, 0.96], [0.22, 1.00], [0.00, 0.56],
            [-0.22, 1.00], [-0.48, 0.96], [-0.82, 0.50], [-1.00, -0.45],
            [-0.50, -0.85], [0.50, -0.85],
        ], dtype=np.float64)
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
    """Twist-free parallel-transport 3D bar sweeper for crossguards, swept-hilts, rings, and scrolls."""
    pts = np.asarray(pts_xyz, dtype=np.float64)
    n = len(pts)
    if n < 3:
        return mf.Manifold()

    hw = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hh = np.broadcast_to(np.asarray(half_h, dtype=np.float64), (n,)).copy()

    if taper_tip and not closed_loop:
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
# 4. ERGONOMIC SWORD GRIP CARRIER (1-HANDED, 2-HANDED, CURVED TSUKA, DARBOUX!)
# ==============================================================================
class SwordGripCarrier:
    """
    Ergonomic oval/waisted/curved sword handle surface `(u_rad, z_mm) -> (x, y, z)`
    with exact outward normal `N_surf` — 100% compatible with `sweep_darboux_celtic_ribbon`,
    diamond `tsuka-maki` wraps, spiral wire, clustered colonnettes, and dragon scales!
    """

    def __init__(
        self,
        z0: float,
        z1: float,
        rx_mid: float = 17.2,
        ry_mid: float = 12.6,
        waist_pinch: float = 0.14,
        curve_x_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
        rx_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
        ry_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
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
        nx = ry * cu
        ny = rx * su
        nl = np.maximum(np.hypot(nx, ny), 1e-12)
        nx /= nl
        ny /= nl
        return np.column_stack([cx + rx * cu + off * nx, ry * su + off * ny, z])

    def eval_frame(self, u_rad: np.ndarray, v_z: np.ndarray):
        u = np.asarray(u_rad, dtype=np.float64)
        z = np.asarray(v_z, dtype=np.float64)
        P = self.eval_xyz(u, z, 0.0)
        Tu = self.eval_xyz(u + 1e-3, z, 0.0) - self.eval_xyz(u - 1e-3, z, 0.0)
        Tu /= np.maximum(np.linalg.norm(Tu, axis=1, keepdims=True), 1e-12)
        Tv = self.eval_xyz(u, z + 0.05, 0.0) - self.eval_xyz(u, z - 0.05, 0.0)
        Tv /= np.maximum(np.linalg.norm(Tv, axis=1, keepdims=True), 1e-12)
        N_surf = np.cross(Tu, Tv)
        N_surf /= np.maximum(np.linalg.norm(N_surf, axis=1, keepdims=True), 1e-12)
        return P, Tu, Tv, N_surf

    def build_core_manifold(
        self,
        n_theta: int = 96,
        n_z: int = 64,
        flute_count: int = 0,
        flute_depth: float = 0.0,
        flute_twist_deg: float = 0.0,
        rib_count: int = 0,
        rib_depth: float = 0.0,
        samegawa_pebble: bool = False,
        name: str = "sword_grip_core",
    ) -> mf.Manifold:
        zs = np.linspace(self.z0, self.z1, n_z)
        ths = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
        rings: list[np.ndarray] = []
        for z in zs:
            s = (z - self.z0) / self.h
            end_env = min(1.0, s / 0.06) * min(1.0, (1.0 - s) / 0.06)
            off = np.zeros(n_theta, dtype=np.float64)
            if flute_count > 0 and abs(flute_depth) > 1e-4:
                tw = math.radians(flute_twist_deg) * s
                wave = np.abs(np.sin(0.5 * flute_count * (ths - tw)))
                off += flute_depth * (1.0 - wave ** 0.85) * end_env
            if rib_count > 0 and abs(rib_depth) > 1e-4:
                r_wave = 0.5 * (1.0 - np.cos(2.0 * math.pi * rib_count * s))
                off += rib_depth * (r_wave ** 1.6) * end_env
            if samegawa_pebble:
                # Subtle organic Japanese rayskin pebble grain on ±Y cheeks!
                peb = 0.32 * (np.sin(26.0 * ths) * np.sin(0.95 * z) + 0.5 * np.cos(19.0 * ths + 0.72 * z))
                off += peb * (np.sin(ths) ** 2) * end_env
            rings.append(self.eval_xyz(ths, np.full(n_theta, z), off))
        return loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_oval_ferrule_collar(
    z_center: float,
    height: float,
    rx: float,
    ry: float,
    style: str = "beaded_molding",
    segs: int = 84,
    cx_offset: float = 0.0,
) -> mf.Manifold:
    hh = 0.5 * height
    if style == "cathedral_stepped":
        rz = [
            (0.0, -hh), (0.94, -hh), (1.03, -0.72 * hh), (1.03, -0.45 * hh),
            (1.13, -0.22 * hh), (1.17, 0.0), (1.13, 0.22 * hh),
            (1.03, 0.45 * hh), (1.03, 0.72 * hh), (0.94, hh), (0.0, hh),
        ]
    elif style == "cnc_chamfer":
        rz = [
            (0.0, -hh), (0.96, -hh), (1.14, -0.68 * hh), (1.14, -0.25 * hh),
            (1.05, -0.10 * hh), (1.05, 0.10 * hh), (1.14, 0.25 * hh),
            (1.14, 0.68 * hh), (0.96, hh), (0.0, hh),
        ]
    elif style == "japanese_fuchi":
        rz = [
            (0.0, -hh), (1.02, -hh), (1.11, -0.76 * hh), (1.13, -0.15 * hh),
            (1.13, 0.35 * hh), (1.17, 0.75 * hh), (1.08, hh), (0.0, hh),
        ]
    else:
        rz = [
            (0.0, -hh), (0.96, -hh), (1.08, -0.80 * hh), (1.02, -0.48 * hh),
            (1.15, -0.18 * hh), (1.18, 0.0), (1.15, 0.18 * hh),
            (1.02, 0.48 * hh), (1.08, 0.80 * hh), (0.96, hh), (0.0, hh),
        ]
    body = revolve_profile_rz(rz, segs=segs, scale_x=rx, scale_y=ry, z_offset=z_center)
    if style == "beaded_molding":
        n_beads = 28
        beads = []
        bead_r = max(1.25, min(rx, ry) * 0.10)
        for k in range(n_beads):
            ang = 2.0 * math.pi * k / n_beads
            beads.append(mf.Manifold.sphere(bead_r, circular_segments=12).translate([rx * 1.15 * math.cos(ang), ry * 1.15 * math.sin(ang), z_center]))
        body = batch_union([body, *beads])
    if abs(cx_offset) > 1e-5:
        body = body.translate([cx_offset, 0.0, 0.0])
    return body


def build_oval_darboux_plait_grip(
    carrier: SwordGripCarrier,
    n_pairs: int = 4,
    turns: float = 1.6,
    width_mm: float = 4.6,
    thk_mm: float = 2.3,
    weave_amp_mm: float = 1.0,
    profile: str = "double_grooved",
    z_margin: float = 6.0,
) -> mf.Manifold:
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon

    z_lo = carrier.z0 + z_margin
    z_hi = carrier.z1 - z_margin
    n_st = 112
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z_lo + ts * (z_hi - z_lo)
    t_env = np.minimum(1.0, np.minimum(ts, 1.0 - ts) / 0.07)
    thk_arr = thk_mm * (0.55 + 0.45 * t_env)

    strands: list[mf.Manifold] = []
    cross_freq = 2.0 * math.pi * n_pairs * turns
    for k in range(n_pairs):
        phi0 = (2.0 * math.pi * k) / n_pairs
        u_cw = phi0 + 2.0 * math.pi * turns * ts
        z_ov_cw = 0.28 + weave_amp_mm * np.cos(cross_freq * ts) * t_env
        strands.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([u_cw, zs, z_ov_cw]), carrier, width_mm=width_mm, thk_mm=thk_arr, profile=profile, closed=False, n_profile=20
            )
        )
        u_ccw = phi0 - 2.0 * math.pi * turns * ts + (math.pi / n_pairs)
        z_ov_ccw = 0.28 - weave_amp_mm * np.cos(cross_freq * ts) * t_env
        strands.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([u_ccw, zs, z_ov_ccw]), carrier, width_mm=width_mm, thk_mm=thk_arr, profile=profile, closed=False, n_profile=20
            )
        )
    return batch_union(strands)


def build_tsuka_maki_grip(
    carrier: SwordGripCarrier,
    n_diamonds: int = 12,
    tape_w: float = 7.4,
    tape_thk: float = 1.65,
    add_menuki: bool = True,
) -> mf.Manifold:
    """
    AUTHENTIC JAPANESE HINERI-MAKI DIAMOND TSUKA-ITO + TRUE PEBBLED SAMEGAWA (R06)!
    Uses smooth `rikko`-waisted oval core studded with REAL 3D staggered pearl `samegawa`
    nodules down the `±Y` diamond panels (kills aliased horizontal ridges!), crisp overlapping
    twisted-fold `beveled_bar` silk ribbons, and low-relief sculpted dragon `menuki` tucked
    cleanly beneath the central diamond crossovers!
    """
    from cosplaydad.cad.libs.celtic_knotwork_weave import sweep_darboux_celtic_ribbon

    # Smooth clean oval core (NO aliased sine ripples!)
    core = carrier.build_core_manifold(n_theta=112, n_z=80, samegawa_pebble=False)
    parts: list[mf.Manifold] = [core]

    z_lo = carrier.z0 + 10.0
    z_hi = carrier.z1 - 10.0
    span_z = max(z_hi - z_lo, 40.0)

    # CLEAN, SPECK-FREE DOMED SAMEGAWA RAYSKIN PEARLS strictly centered inside open ±Y diamonds (ZERO ribbon grazing!)
    peb_sph = mf.Manifold.sphere(1.0, circular_segments=14)
    pitch = span_z / max(n_diamonds, 1)
    for k_d in range(n_diamonds):
        zd = z_lo + (k_d + 0.5) * pitch
        for side_u in (+0.5 * math.pi, -0.5 * math.pi):
            # Neat centerline Emperor's pearl (oyatsubu) + tiny tight flanking pearls strictly clear of silk straps!
            for dz_p, du_p, pr in ((0.0, 0.0, 1.75), (0.0, +0.11, 1.15), (0.0, -0.11, 1.15)):
                p_xyz = carrier.eval_xyz(np.array([side_u + du_p]), np.array([zd + dz_p]), 0.14)[0]
                parts.append(peb_sph.scale([pr, pr * 0.72, pr]).translate(p_xyz.tolist()))

    # Overlapping Hineri-Maki Twisted Silk Ito Diamond Ribbons (crisp folded bevel edges!)
    n_turns = 0.5 * float(n_diamonds)
    n_st = max(200, n_diamonds * 20)
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z_lo + ts * span_z
    end_env = np.minimum(1.0, np.minimum(ts, 1.0 - ts) / 0.04)
    cross_ang = 2.0 * math.pi * float(n_diamonds) * ts

    for k in range(2):
        phi0 = math.pi * k
        u_cw = phi0 + 2.0 * math.pi * n_turns * ts
        z_ov_cw = 0.28 + 0.52 * np.cos(cross_ang) * end_env
        thk_cw = tape_thk * (0.72 + 0.28 * end_env)
        # Subtle width pinch at exact hineri-maki silk fold crossover on ±Y cheeks!
        parts.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([u_cw, zs, z_ov_cw]), carrier,
                width_mm=tape_w, thk_mm=thk_cw, profile="beveled_bar", closed=False, n_profile=20,
            )
        )
        u_ccw = phi0 - 2.0 * math.pi * n_turns * ts + 0.5 * math.pi
        z_ov_ccw = 0.28 - 0.52 * np.cos(cross_ang) * end_env
        parts.append(
            sweep_darboux_celtic_ribbon(
                np.column_stack([u_ccw, zs, z_ov_ccw]), carrier,
                width_mm=tape_w, thk_mm=thk_cw, profile="beveled_bar", closed=False, n_profile=20,
            )
        )

    # Crisp edge-fold pleat ribs along ±X spine edges
    for edge_u in (0.0, math.pi):
        pts_e = carrier.eval_xyz(np.full(64, edge_u), np.linspace(z_lo, z_hi, 64), 0.60)
        parts.append(sweep_3d_sculpted_arm(pts_e, 1.6, 1.0, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    if add_menuki:
        # Crisp low-relief sculpted dragon-cloud menuki medallions nested cleanly inside central ±Y diamonds!
        for frac, side_u in ((0.38, 0.5 * math.pi), (0.62, -0.5 * math.pi)):
            zm = carrier.z0 + frac * carrier.h
            P, Tu, Tv, N = carrier.eval_frame(np.array([side_u]), np.array([zm]))
            p0, nrm = P[0], N[0]
            # Crisp faceted Japanese mon-diamond medallion (`2.2 mm` total relief, zero blobby spheres!)
            plaque = batch_union([
                revolve_profile_rz([(0.0, 0.0), (5.2, 0.0), (4.4, 1.4), (2.2, 2.2), (0.0, 2.2)], segs=6).scale([1.1, 1.75, 1.0]),
                revolve_profile_rz([(0.0, 0.0), (2.6, 0.0), (1.8, 2.6), (0.0, 2.8)], segs=6),
            ])
            ang_x = -90.0 if side_u > 0.0 else +90.0
            parts.append(plaque.rotate([ang_x, 0.0, 0.0]).translate((p0 - 0.15 * nrm).tolist()))
    return batch_union(parts)


def build_clustered_colonnette_grip(
    carrier: SwordGripCarrier,
    n_shafts: int = 8,
    shaft_r: float = 2.6,
    twist_deg: float = 0.0,
    n_annulets: int = 1,
) -> mf.Manifold:
    parts: list[mf.Manifold] = [
        carrier.build_core_manifold(n_theta=96, n_z=64, flute_count=n_shafts, flute_depth=-0.95, flute_twist_deg=twist_deg)
    ]
    z0, z1 = carrier.z0 + 5.0, carrier.z1 - 5.0
    n_st = 64
    ts = np.linspace(0.0, 1.0, n_st)
    zs = z0 + ts * (z1 - z0)
    r_prof = shaft_r * (0.86 + 0.24 * ((2.0 * ts - 1.0) ** 2))
    for k in range(n_shafts):
        th0 = (2.0 * math.pi * k) / n_shafts
        ths = th0 + math.radians(twist_deg) * ts
        pts = carrier.eval_xyz(ths, zs, 0.35)
        parts.append(sweep_3d_sculpted_arm(pts, r_prof * 0.88, r_prof * 0.98, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))
    if n_annulets > 0:
        for i in range(n_annulets):
            frac = (i + 1) / (n_annulets + 1)
            za = carrier.z0 + frac * carrier.h
            rx, ry, cx = carrier.radii_and_cx(np.array([za]))
            parts.append(build_oval_ferrule_collar(za, 10.5, float(rx[0]) + 1.4, float(ry[0]) + 1.4, style="beaded_molding", cx_offset=float(cx[0])))
    return batch_union(parts)


def build_oval_twisted_rope_ring(
    z_center: float,
    rx: float,
    ry: float,
    n_twists: int = 20,
    strand_r: float = 1.65,
    n_strands: int = 2,
    n_steps: int = 128,
    cx_offset: float = 0.0,
) -> mf.Manifold:
    ts = np.linspace(0.0, 1.0, n_steps, endpoint=False)
    ths = 2.0 * math.pi * ts
    strands: list[mf.Manifold] = [
        revolve_profile_rz(
            [(0.0, -strand_r * 1.1), (0.98, -strand_r * 1.1), (1.03, 0.0), (0.98, strand_r * 1.1), (0.0, strand_r * 1.1)],
            segs=64, scale_x=rx, scale_y=ry, z_offset=z_center,
        )
    ]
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
        strands.append(sweep_3d_sculpted_arm(pts, strand_r * 0.92, strand_r * 0.92, profile="round", ref_normal=(0.0, 0.0, 1.0), closed_loop=True))
    res = batch_union(strands)
    return res.translate([cx_offset, 0.0, 0.0]) if abs(cx_offset) > 1e-5 else res


def build_oval_dragon_scale_grip(
    carrier: SwordGripCarrier,
    n_around: int = 8,
    n_rows: int = 14,
    scale_thick: float = 2.2,
    z_margin: float = 6.0,
) -> mf.Manifold:
    z_lo = carrier.z0 + z_margin
    z_hi = carrier.z1 - z_margin
    dz = (z_hi - z_lo) / max(n_rows, 1)
    scales: list[mf.Manifold] = []
    for r in range(n_rows):
        zc = z_lo + (r + 0.5) * dz
        th_shift = (math.pi / n_around) if (r % 2 == 1) else 0.0
        rx, ry, _ = carrier.radii_and_cx(np.array([zc]))
        circ_est = math.pi * (float(rx[0]) + float(ry[0]))
        sw = (circ_est / n_around) * 0.56
        sh = dz * 0.86
        for k in range(n_around):
            th = th_shift + (2.0 * math.pi * k) / n_around
            P, Tu, Tv, N = carrier.eval_frame(np.array([th]), np.array([zc]))
            p0, tu, tv, nrm = P[0], Tu[0], Tv[0], N[0]
            b_ring = np.array([
                p0 - 1.2 * nrm + 0.55 * sh * tv,
                p0 - 1.2 * nrm + sw * tu + 0.12 * sh * tv,
                p0 - 1.2 * nrm - 0.80 * sh * tv,
                p0 - 1.2 * nrm - sw * tu + 0.12 * sh * tv,
            ])
            m_ring = np.array([
                p0 + 0.35 * scale_thick * nrm + 0.46 * sh * tv,
                p0 + 0.55 * scale_thick * nrm + 0.88 * sw * tu + 0.10 * sh * tv,
                p0 + 1.05 * scale_thick * nrm - 0.72 * sh * tv,
                p0 + 0.55 * scale_thick * nrm - 0.88 * sw * tu + 0.10 * sh * tv,
            ])
            k_ring = np.array([
                p0 + 0.60 * scale_thick * nrm + 0.25 * sh * tv,
                p0 + 0.92 * scale_thick * nrm + 0.14 * sw * tu - 0.18 * sh * tv,
                p0 + 1.22 * scale_thick * nrm - 0.62 * sh * tv,
                p0 + 0.92 * scale_thick * nrm - 0.14 * sw * tu - 0.18 * sh * tv,
            ])
            scales.append(loft_rings_manifold([b_ring, m_ring, k_ring], cap_ends=True, name="d_scale"))
    return batch_union(scales)


# ==============================================================================
# 5. THROUGH-PIERCED CUTTERS, FILIGREE ORIENTATION & JAPANESE KUMIKO TSUBA
# ==============================================================================
def make_beveled_xz_cutter(
    poly_xz: Sequence[Tuple[float, float]],
    half_depth_y: float = 16.0,
    bevel_out: float = 1.2,
    bevel_y: float = 2.0,
    name: str = "xz_cut",
) -> mf.Manifold:
    pts = np.asarray(poly_xz, dtype=np.float64)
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
    m = flat_xy_solid
    if abs(scale_x - 1.0) > 1e-4 or abs(scale_z - 1.0) > 1e-4 or abs(scale_y - 1.0) > 1e-4:
        m = m.scale([scale_x, scale_z, scale_y])
    m_neg_y = m.rotate([90.0, 0.0, 0.0]).translate([x_center, -y_offset, z_center])
    if not mirror_both_sides:
        return m_neg_y.mirror([0.0, 1.0, 0.0])
    m_pos_y = m_neg_y.mirror([0.0, 1.0, 0.0])
    return batch_union([m_pos_y, m_neg_y])


def build_kumiko_tsuba(
    z_center: float,
    outer_rx: float = 59.0,
    outer_ry: float = 55.0,
    thick_z: float = 4.6,
    n_petals: int = 12,
    cx_offset: float = 0.0,
    style: str = "asanoha",
) -> mf.Manifold:
    """
    TRUE FINE GEOMETRIC ASANOHA / KIKKO KUMIKO TSUBA + DUAL STEPPED SEPPA (R06 REBUILD)!
    Ultra-crisp slim `4.6 mm` stepped rounded `mimi` outer rim framing an unmistakable
    12-fold delicate geometric Kumiko lattice (`1.7–1.9 mm` precision bars, >55% open light!)
    plus twin stepped fluted `seppa` spacer washers sandwiching the `seppa-dai` cleanly!
    """
    parts: list[mf.Manifold] = []
    n_st = 144
    ths = np.linspace(0.0, 2.0 * math.pi, n_st, endpoint=False)
    if style == "mokko_storm":
        r_mod = 1.0 - 0.13 * (np.cos(2.0 * ths) ** 4) + 0.05 * np.cos(4.0 * ths)
    else:
        r_mod = np.ones(n_st)

    # Slim stepped rounded `mimi` outer rim (`2.6 mm` wide x `4.8 mm` tall) + fine inner molding lip!
    rim_pts = np.column_stack([outer_rx * r_mod * np.cos(ths), outer_ry * r_mod * np.sin(ths), np.full(n_st, z_center)])
    outer_rim = sweep_3d_sculpted_arm(rim_pts, 2.6, 0.56 * thick_z, profile="forged_octagonal", ref_normal=(0.0, 0.0, 1.0), closed_loop=True)
    # 2 delicate concentric Kumiko sub-rings (`0.54` & `0.78` radius) creating true layered Kikko/Asanoha geometry!
    ring_a = sweep_3d_sculpted_arm(
        np.column_stack([outer_rx * 0.54 * np.cos(ths), outer_ry * 0.54 * np.sin(ths), np.full(n_st, z_center)]),
        1.15, 0.44 * thick_z, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0), closed_loop=True,
    )
    ring_b = sweep_3d_sculpted_arm(
        np.column_stack([outer_rx * 0.78 * np.cos(ths), outer_ry * 0.78 * np.sin(ths), np.full(n_st, z_center)]),
        1.15, 0.44 * thick_z, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0), closed_loop=True,
    )
    parts.extend([outer_rim, ring_a, ring_b])

    # Compact `seppa-dai` + prominent twin stepped Japanese `seppa` spacer washers above & below!
    seppa_dai = revolve_profile_rz(
        [(0.0, -0.50 * thick_z), (0.98, -0.50 * thick_z), (1.04, 0.0), (0.98, 0.50 * thick_z), (0.0, 0.50 * thick_z)],
        segs=64, scale_x=22.5, scale_y=14.4, z_offset=z_center,
    )
    seppa_top = revolve_profile_rz(
        [(0.0, 0.0), (1.06, 0.0), (1.12, 1.4), (1.06, 2.8), (0.98, 4.2), (0.0, 4.2)],
        segs=72, scale_x=22.4, scale_y=14.4, z_offset=z_center + 0.48 * thick_z,
    )
    seppa_bot = revolve_profile_rz(
        [(0.0, 0.0), (0.98, 0.0), (1.06, 1.4), (1.12, 2.8), (1.06, 4.2), (0.0, 4.2)],
        segs=72, scale_x=22.4, scale_y=14.4, z_offset=z_center - 0.48 * thick_z - 4.2,
    )
    parts.extend([seppa_dai, seppa_top, seppa_bot])

    # Crisp 12-Fold Fine Interlocking `Asanoha` Hemp-Leaf Star Kumiko Lattice (`1.8 mm` wide x `4.2 mm` tall!)
    lat_h = 0.45 * thick_z
    for k in range(n_petals):
        a0 = 2.0 * math.pi * k / n_petals
        a1 = 2.0 * math.pi * (k + 0.5) / n_petals
        a2 = 2.0 * math.pi * (k + 1.0) / n_petals
        p_in0 = np.array([19.5 * math.cos(a0), 13.0 * math.sin(a0), z_center])
        p_m0 = np.array([outer_rx * 0.54 * math.cos(a0), outer_ry * 0.54 * math.sin(a0), z_center])
        p_m1 = np.array([outer_rx * 0.78 * math.cos(a1), outer_ry * 0.78 * math.sin(a1), z_center])
        p_m2 = np.array([outer_rx * 0.54 * math.cos(a2), outer_ry * 0.54 * math.sin(a2), z_center])
        p_out0 = np.array([outer_rx * 0.98 * math.cos(a0), outer_ry * 0.98 * math.sin(a0), z_center])
        p_out1 = np.array([outer_rx * 0.98 * math.cos(a1), outer_ry * 0.98 * math.sin(a1), z_center])
        p_out2 = np.array([outer_rx * 0.98 * math.cos(a2), outer_ry * 0.98 * math.sin(a2), z_center])
        for pa, pb, hw_b in (
            (p_in0, p_out0, 1.05),   # Primary spoke
            (p_m0, p_m1, 0.95),      # Inner Asanoha star chevron left
            (p_m2, p_m1, 0.95),      # Inner Asanoha star chevron right
            (p_m1, p_out0, 0.92),    # Outer star petal left
            (p_m1, p_out2, 0.92),    # Outer star petal right
            (p_m1, p_out1, 1.00),    # Outer hemp-leaf bisector
        ):
            parts.append(sweep_3d_sculpted_arm(np.array([pa, 0.5 * (pa + pb), pb]), hw_b, lat_h, profile="gothic_keel", ref_normal=(0.0, 0.0, 1.0)))

    tsuba = batch_union(parts)
    return tsuba.translate([cx_offset, 0.0, 0.0]) if abs(cx_offset) > 1e-5 else tsuba


def build_sculpted_habaki(
    z_bot: float,
    height: float = 36.0,
    x_edge: float = -19.5,
    x_spine: float = 18.0,
    half_thick: float = 9.0,
    cx_offset: float = 0.0,
) -> mf.Manifold:
    """Authentic sloped-wedge Japanese `habaki` collar with crisp `machi` base & rain-bevel faces!"""
    rings = []
    for s in np.linspace(0.0, 1.0, 20):
        z = z_bot + s * height
        # Iconic tapered wedge narrowing smoothly up into the exact katana blade profile!
        t = 1.0 - 0.16 * (s ** 0.90)
        xl = cx_offset + x_edge * t
        xr = cx_offset + x_spine * t
        ht = half_thick * (1.0 - 0.22 * (s ** 0.92))
        if s < 0.14:
            # Crisp base flange lip seating flush onto the top seppa!
            fl = 1.0 + 0.10 * (1.0 - s / 0.14)
            xl -= 1.2 * (1.0 - s / 0.14)
            xr += 1.2 * (1.0 - s / 0.14)
            ht *= fl
        xc = cx_offset + 0.22 * (xr - xl)
        # Sharp peaked iori-mune spine + flat shinogi-ji cheeks + narrow edge beak!
        pts = np.array([
            [xr + 1.4, 0.0, z],
            [xr - 2.2, +ht * 0.88, z],
            [xc, +ht, z],
            [xl + 4.5, +ht * 0.62, z],
            [xl - 0.8, 0.0, z],
            [xl + 4.5, -ht * 0.62, z],
            [xc, -ht, z],
            [xr - 2.2, -ht * 0.88, z],
        ], dtype=np.float64)
        rings.append(pts)
    return loft_rings_manifold(rings, cap_ends=True, name="habaki")


# ==============================================================================
# 6. VOLUMETRIC ORGANIC SDF LEVEL-SET ENGINE (BONE / ROOT / CORAL SWORD HILTS)
# ==============================================================================
def build_organic_sdf_part(
    sdf_fn: Callable[[float, float, float], float],
    bounds_min: Tuple[float, float, float],
    bounds_max: Tuple[float, float, float],
    edge_length: float = 1.35,
    taubin_steps: int = 12,
    max_tris: int = 140_000,
) -> mf.Manifold:
    raw = mf.Manifold.level_set(
        sdf_fn,
        [float(bounds_min[0]), float(bounds_min[1]), float(bounds_min[2]), float(bounds_max[0]), float(bounds_max[1]), float(bounds_max[2])],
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
    curves_with_radii: Sequence[Tuple[np.ndarray, np.ndarray]],
    blend_k: float = 7.5,
    pores_xyzr: Optional[Sequence[Tuple[float, ...]]] = None,
    pore_k: float = 2.2,
    flute_amp: float = 0.0,
    flute_freq: float = 0.35,
    edge_length: float = 1.45,
    taubin_steps: int = 12,
    max_tris: int = 140_000,
) -> mf.Manifold:
    """
    Sword-scale ZBrush-smooth volumetric SDF skeleton (`smax` webbed organic bone/root/coral + `smin` marrow windows).
    """
    segs = []
    g_xmin, g_ymin, g_zmin = 1e9, 1e9, 1e9
    g_xmax, g_ymax, g_zmax = -1e9, -1e9, -1e9
    pad = blend_k + 3.0

    for pts, rads in curves_with_radii:
        p = np.asarray(pts, dtype=np.float64)
        r = np.asarray(rads, dtype=np.float64)
        for i in range(len(p) - 1):
            ax, ay, az = float(p[i, 0]), float(p[i, 1]), float(p[i, 2])
            bx, by, bz = float(p[i + 1, 0]), float(p[i + 1, 1]), float(p[i + 1, 2])
            ra, rb = float(r[i]), float(r[i + 1])
            abx, aby, abz = bx - ax, by - ay, bz - az
            inv_ab2 = 1.0 / max(abx * abx + aby * aby + abz * abz, 1e-12)
            rm = max(ra, rb) + pad
            x0, x1 = min(ax, bx) - rm, max(ax, bx) + rm
            y0, y1 = min(ay, by) - rm, max(ay, by) + rm
            z0, z1 = min(az, bz) - rm, max(az, bz) + rm
            segs.append((ax, ay, az, abx, aby, abz, inv_ab2, ra, rb - ra, x0, x1, y0, y1, z0, z1))
            g_xmin, g_xmax = min(g_xmin, x0), max(g_xmax, x1)
            g_ymin, g_ymax = min(g_ymin, y0), max(g_ymax, y1)
            g_zmin, g_zmax = min(g_zmin, z0), max(g_zmax, z1)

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

    z_step = 18.0
    n_zb = max(1, int(math.ceil((g_zmax - g_zmin) / z_step)) + 1)
    buckets: list[list[tuple]] = [[] for _ in range(n_zb)]
    for seg in segs:
        iz0 = max(0, int((seg[13] - g_zmin) / z_step))
        iz1 = min(n_zb - 1, int((seg[14] - g_zmin) / z_step))
        for iz in range(iz0, iz1 + 1):
            buckets[iz].append(seg)
    b_tup = tuple(tuple(b) for b in buckets)
    p_tup = tuple(pores)
    k = float(blend_k); inv_k = 1.0 / max(k, 1e-6)
    pk = float(pore_k); inv_pk = 1.0 / max(pk, 1e-6)
    fa = float(flute_amp); ff = float(flute_freq)

    def eval_sdf(x: float, y: float, z: float) -> float:
        if x < g_xmin or x > g_xmax or y < g_ymin or y > g_ymax or z < g_zmin or z > g_zmax:
            return -12.0
        iz = int((z - g_zmin) / z_step)
        if iz < 0 or iz >= n_zb:
            return -12.0
        b_segs = b_tup[iz]
        if not b_segs:
            return -12.0
        d = -12.0
        for ax, ay, az, abx, aby, abz, inv_ab2, ra, dr, x0, x1, y0, y1, z0, z1 in b_segs:
            if x < x0 or x > x1 or y < y0 or y > y1 or z < z0 or z > z1:
                continue
            px, py, pz = x - ax, y - ay, z - az
            t = (px * abx + py * aby + pz * abz) * inv_ab2
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            dx = px - abx * t; dy = py - aby * t; dz = pz - abz * t
            sd = (ra + dr * t) - math.sqrt(dx * dx + dy * dy + dz * dz)
            if d <= -11.5:
                d = sd
            else:
                h = 0.5 + 0.5 * (sd - d) * inv_k
                if h >= 1.0:
                    d = sd
                elif h > 0.0:
                    d = d + (sd - d) * h + k * h * (1.0 - h)
        if d < -3.0:
            return d
        if fa > 0.0:
            d += fa * math.sin(ff * x + 0.12 * z) * math.cos(ff * 1.15 * y - 0.09 * z)
        if p_tup:
            for cx, cy, cz, rm, sx, sy, sz in p_tup:
                dx = (x - cx) * sx; dy = (y - cy) * sy; dz = (z - cz) * sz
                dp = math.sqrt(dx * dx + dy * dy + dz * dz) - rm
                h = 0.5 + 0.5 * (d - dp) * inv_pk
                if h >= 1.0:
                    d = dp
                elif h > 0.0:
                    d = d + (dp - d) * h - pk * h * (1.0 - h)
        return d

    return build_organic_sdf_part(
        eval_sdf,
        (g_xmin - 2.0, g_ymin - 2.0, g_zmin - 2.0),
        (g_xmax + 2.0, g_ymax + 2.0, g_zmax + 2.0),
        edge_length=edge_length,
        taubin_steps=taubin_steps,
        max_tris=max_tris,
    )


# ==============================================================================
# 7. MONUMENTAL SWORD POMMEL & HARDWARE BUILDERS
# ==============================================================================
def build_cathedral_spire_pommel(z_top: float = 76.0, base_rx: float = 24.0, base_ry: float = 19.0, openwork: bool = True) -> mf.Manifold:
    """Monumental Sword-Scale Openwork Gothic Cathedral Spire Lantern Pommel (`Z = 0..z_top`)."""
    parts: list[mf.Manifold] = []
    collar = revolve_profile_rz(
        [
            (0.0, z_top - 16.0), (19.0, z_top - 16.0), (23.5, z_top - 12.0),
            (21.0, z_top - 8.0), (25.0, z_top - 4.5), (19.5, z_top - 0.5),
            (16.5, z_top + 6.0), (0.0, z_top + 6.0),
        ],
        segs=8, scale_x=base_rx / 22.0, scale_y=base_ry / 22.0,
    ).rotate([0.0, 0.0, 22.5])
    parts.append(collar)

    spire_h = z_top - 12.0
    if openwork:
        inner_spire = revolve_profile_rz(
            [(0.0, 0.0), (2.2, 4.0), (8.0, 18.0), (10.5, 32.0), (9.0, spire_h - 4.0), (15.5, spire_h + 2.0), (0.0, spire_h + 2.0)],
            segs=8, scale_x=1.08, scale_y=0.88,
        ).rotate([0.0, 0.0, 22.5])
        parts.append(inner_spire)
        for ang_deg in (0.0, 90.0, 180.0, 270.0):
            ang = math.radians(ang_deg)
            sx, sy = math.cos(ang), math.sin(ang)
            r_sc = base_rx if abs(sx) > 0.5 else base_ry
            pts = sample_bezier_3d(
                [sx * r_sc * 1.04, sy * r_sc * 1.04, z_top - 13.0],
                [sx * r_sc * 1.24, sy * r_sc * 1.24, z_top - 32.0],
                [sx * r_sc * 0.65, sy * r_sc * 0.65, 18.0],
                [sx * 2.2, sy * 2.2, 3.0],
                n=32,
            )
            parts.append(sweep_3d_sculpted_arm(pts, np.linspace(4.6, 1.8, 32), np.linspace(4.2, 1.7, 32), profile="gothic_keel", ref_normal=(-sy, sx, 0.0)))
            for u_c, c_sz in ((0.28, 5.2), (0.56, 4.0)):
                p_c = pts[int(u_c * 31)]
                barb = mf.Manifold.cylinder(c_sz * 1.7, c_sz * 0.65, 0.55, circular_segments=6).rotate([0.0, 132.0, ang_deg]).translate(p_c.tolist())
                parts.append(barb)
        band_z = z_top - 30.0
        for ang_deg in (45.0, 135.0, 225.0, 315.0):
            a0, a1, am = math.radians(ang_deg - 45.0), math.radians(ang_deg + 45.0), math.radians(ang_deg)
            p0 = [base_rx * 1.06 * math.cos(a0), base_ry * 1.06 * math.sin(a0), band_z + 3.5]
            p1 = [base_rx * 1.06 * math.cos(a1), base_ry * 1.06 * math.sin(a1), band_z + 3.5]
            pm = [base_rx * 0.94 * math.cos(am), base_ry * 0.94 * math.sin(am), band_z - 8.0]
            arc1 = sample_bezier_3d(p0, [0.5 * (p0[0] + pm[0]), 0.5 * (p0[1] + pm[1]), band_z + 1.5], pm, pm, n=12)
            arc2 = sample_bezier_3d(p1, [0.5 * (p1[0] + pm[0]), 0.5 * (p1[1] + pm[1]), band_z + 1.5], pm, pm, n=12)
            parts.append(sweep_3d_sculpted_arm(arc1, 2.8, 2.6, profile="gothic_keel"))
            parts.append(sweep_3d_sculpted_arm(arc2, 2.8, 2.6, profile="gothic_keel"))
    else:
        parts.append(revolve_profile_rz([(0.0, 0.0), (2.8, 4.5), (21.5, 32.0), (23.5, spire_h), (0.0, spire_h)], segs=8, scale_x=base_rx / 22.0, scale_y=base_ry / 22.0))
    parts.append(revolve_profile_rz([(0.0, 0.0), (4.4, 5.5), (2.4, 11.5), (0.0, 11.5)], segs=8))
    return batch_union(parts)


def build_armillary_sphere_pommel(z_center: float = 34.0, outer_r: float = 25.0, z_neck_top: float = 70.0) -> mf.Manifold:
    """High-Res 3D Openwork Gyroscope Armillary Sphere Sword Pommel w/ Internal Gear."""
    def _ring(rm: float, hw: float, hh: float) -> mf.Manifold:
        ths = np.linspace(0.0, 2.0 * math.pi, 112, endpoint=False)
        pts = np.column_stack([rm * np.cos(ths), np.zeros(112), rm * np.sin(ths)])
        return sweep_3d_sculpted_arm(pts, hw, hh, profile="cnc_hex", ref_normal=(0.0, 1.0, 0.0), closed_loop=True)

    cage = batch_union([
        _ring(outer_r, 3.0, 2.8),
        _ring(outer_r - 2.6, 2.4, 2.3).rotate([0.0, 0.0, 56.0]),
        _ring(outer_r - 2.6, 2.4, 2.3).rotate([0.0, 0.0, -56.0]),
        _ring(outer_r - 4.4, 2.2, 2.1).rotate([90.0, 0.0, 0.0]).rotate([18.0, -14.0, 0.0]),
        mf.Manifold.sphere(outer_r * 0.42, circular_segments=36),
        mf.Manifold.cylinder(outer_r * 2.15, 2.9, 2.9, circular_segments=24).translate([0.0, 0.0, -outer_r * 1.05]),
    ]).translate([0.0, 0.0, z_center])

    pom_gear = build_involute_gear_xz(0.0, z_center, module=1.45, n_teeth=14, half_thick_y=3.0, n_spokes=5, rim_width=2.2, hub_r=5.2)
    z_ft = z_center - outer_r + 3.0
    finial = revolve_profile_rz([(0.0, 0.0), (2.2, 2.5), (6.0, 6.2), (3.0, 9.5), (7.5, z_ft - 1.5), (8.5, z_ft + 2.0), (0.0, z_ft + 2.0)], segs=48)
    z_nb = z_center + outer_r - 4.0
    neck = revolve_profile_rz([(0.0, z_nb), (9.5, z_nb), (12.0, z_nb + 4.0), (10.0, z_nb + 7.5), (15.0, z_neck_top - 7.5), (18.2, z_neck_top - 4.0), (16.5, z_neck_top + 4.0), (0.0, z_neck_top + 4.0)], segs=64)
    return batch_union([cage, pom_gear, finial, neck])


def build_trilobe_viking_pommel(z_top: float = 52.0, width_x: float = 84.0, thick_y: float = 28.0) -> mf.Manifold:
    """High-Res Smooth Pillowed 5-Lobe Petersen Type O/S Viking Sword Pommel w/ Beaded Silver-Wire Valleys."""
    parts: list[mf.Manifold] = []
    # Smooth curved upper pommel guard bar tapering gently into rounded ovoid tips (zero harsh squared corners!)
    pts_bar = sample_bezier_3d(
        [-0.48 * width_x, 0.0, z_top - 4.5],
        [-0.22 * width_x, 0.0, z_top - 11.5],
        [+0.22 * width_x, 0.0, z_top - 11.5],
        [+0.48 * width_x, 0.0, z_top - 4.5],
        n=48,
    )
    us = np.linspace(-1.0, 1.0, 48)
    env_b = np.sqrt(np.maximum(0.08, 1.0 - 0.82 * (us ** 2)))
    parts.append(sweep_3d_sculpted_arm(pts_bar, 6.2 * (0.45 + 0.55 * env_b), (0.52 * thick_y) * (0.45 + 0.55 * env_b), profile="round"))
    for sx in (-1.0, +1.0):
        parts.append(mf.Manifold.sphere(4.8, circular_segments=20).scale([1.15, 0.95, 0.85]).translate([sx * 0.48 * width_x, 0.0, z_top - 4.5]))

    def _pillowed_lobe(xc: float, wl: float, hl: float, ty: float, za: float, tilt: float = 0.0) -> mf.Manifold:
        """Smooth high-res 36-seg x 14-ring pillowed domed Viking lobe (ZERO low-poly wedge facets!)."""
        hw, hy = 0.5 * wl, 0.5 * ty
        ths = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        # Super-ellipse horizontal cross-section (softly pillowed oval, crisp shoulders)
        cx_t = np.sign(np.cos(ths)) * (np.abs(np.cos(ths)) ** 0.84)
        sy_t = np.sign(np.sin(ths)) * (np.abs(np.sin(ths)) ** 0.84)
        rings = []
        for s in np.linspace(0.0, 1.0, 14):
            # Smooth rounded dome: wide plump shoulder at s=0..0.35 -> gracefully curving round crest at s=1.0
            rx_s = hw * (0.14 + 0.86 * math.cos(0.5 * math.pi * (s ** 1.45)))
            ry_s = hy * (0.12 + 0.88 * math.cos(0.5 * math.pi * (s ** 1.32)))
            z_s = -hl * (s ** 1.05)
            rings.append(np.column_stack([rx_s * cx_t, ry_s * sy_t, np.full(36, z_s)]))
        m = loft_rings_manifold(rings, cap_ends=True, name="vik_lobe_smooth")
        if abs(tilt) > 0.1:
            m = m.rotate([0.0, tilt, 0.0])
        return m.translate([xc, 0.0, za])

    # 5 richly pillowed domed Petersen Type S lobes seated tightly under the curved upper guard bar!
    parts.append(_pillowed_lobe(0.0, 30.0, z_top - 9.0, thick_y * 1.04, z_top - 9.5, 0.0))
    lm = _pillowed_lobe(20.5, 22.0, (z_top - 11.0) * 0.80, thick_y * 0.92, z_top - 8.5, 9.0)
    lo = _pillowed_lobe(34.5, 16.5, (z_top - 12.0) * 0.58, thick_y * 0.78, z_top - 7.0, 18.0)
    parts.extend([lm, mirror_x(lm), lo, mirror_x(lo)])

    # Crisp beaded silver-wire separator channels nestled tightly in all 4 lobe valleys!
    for x_sep, h_sep, r_w in ((12.5, (z_top - 11.5) * 0.78, 2.0), (28.0, (z_top - 12.5) * 0.56, 1.75)):
        ts_w = np.linspace(0.0, 1.0, 28)
        pts_w = sample_bezier_3d(
            [x_sep, -0.46 * thick_y, z_top - 9.5],
            [x_sep + 0.8, -0.32 * thick_y, z_top - 9.5 - h_sep * 0.92],
            [x_sep + 0.8, +0.32 * thick_y, z_top - 9.5 - h_sep * 0.92],
            [x_sep, +0.46 * thick_y, z_top - 9.5],
            n=28,
        )
        r_bead = r_w * (0.82 + 0.24 * np.sin(24.0 * math.pi * ts_w))
        w = sweep_3d_sculpted_arm(pts_w, r_bead, r_bead, profile="round", ref_normal=(1.0, 0.0, 0.0))
        parts.extend([w, mirror_x(w)])

    neck = revolve_profile_rz([(0.0, z_top - 12.0), (22.0, z_top - 12.0), (20.5, z_top - 3.0), (19.0, z_top + 6.0), (0.0, z_top + 6.0)], segs=64, scale_x=1.18, scale_y=0.76)
    parts.append(neck)
    return batch_union(parts)


def build_scent_stopper_pommel(z_top: float = 68.0, max_r: float = 24.0, n_flutes: int = 10, spiral_deg: float = 70.0) -> mf.Manifold:
    """Monumental Fluted Renaissance/Zweihander Scent-Stopper Counterweight Pear Pommel."""
    core = revolve_profile_rz(
        [(0.0, 0.0), (3.0, 4.5), (6.5, 9.5), (3.8, 14.0), (15.5, 22.0), (max_r, 35.0),
         (max_r * 0.90, 48.0), (14.0, 58.0), (18.5, 63.0), (16.5, z_top + 4.0), (0.0, z_top + 4.0)],
        segs=96, scale_x=1.06, scale_y=0.94,
    )
    ribs = []
    for k in range(n_flutes):
        th0 = 2.0 * math.pi * k / n_flutes
        ts = np.linspace(0.0, 1.0, 32)
        zs = 14.5 + ts * (z_top - 24.0)
        rs = 5.5 + (max_r - 5.0) * np.sin(math.pi * (0.10 + 0.82 * ts))
        ths = th0 + math.radians(spiral_deg) * ts
        pts = np.column_stack([rs * 1.06 * np.cos(ths), rs * 0.94 * np.sin(ths), zs])
        w_r = 1.0 + 2.8 * np.sin(math.pi * ts)
        ribs.append(sweep_3d_sculpted_arm(pts, w_r, w_r, profile="gothic_keel"))
    return batch_union([core, *ribs])


def build_involute_gear_xz(
    x_center: float,
    z_center: float,
    module: float = 1.8,
    n_teeth: int = 18,
    half_thick_y: float = 3.8,
    n_spokes: int = 5,
    rim_width: float = 2.8,
    hub_r: float = 4.5,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    from cosplaydad.cad.libs import steampunk_clockwork as sp

    g_flat = sp.make_involute_spur_gear_flat(
        cx=0.0, cy=0.0, module=module, n_teeth=n_teeth, z_bot=-0.25, z_top=half_thick_y,
        n_spokes=n_spokes, rim_width=rim_width, hub_r=hub_r, hub_z_extra=1.1,
        phase_rad=phase_rad, chamfer=0.40, hollow_spokes=(n_spokes > 0), x_comp=1.0,
    )
    return orient_xy_relief_to_xz_bilateral(g_flat, x_center, z_center, y_offset=0.0, mirror_both_sides=True)


# ==============================================================================
# 8. BLADE SURFACE CRAFT SDK (RUNES, HAMMER-PEEN, PIERCED WINDOWS, SLOTS, SCROLLS)
# ==============================================================================
def build_chiseled_rune_column_xz(
    runes: Sequence[str],
    x_fn: Callable[[float], float],
    z_start: float,
    z_end: float,
    y_surf_fn: Callable[[float], float],
    rune_h: float = 14.0,
    rune_w: float = 8.2,
    stroke_r: float = 1.05,
    depth_y: float = 1.75,
    mode: str = "engrave",
) -> mf.Manifold:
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
            y_bar = depth_y * (1.8 if mode == "engrave" else 1.2)
            bar = (
                mf.Manifold.cylinder(ln, stroke_r, stroke_r, circular_segments=4)
                .rotate([0.0, 0.0, 45.0])
                .scale([1.0, y_bar / max(stroke_r, 0.2), 1.0])
                .translate([0.0, 0.0, -0.5 * ln])
                .rotate([0.0, ang_y, 0.0])
            )
            if mode == "engrave":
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
    n_rows: int = 38,
    n_cols: int = 3,
    dimple_r: float = 5.4,
    dimple_depth: float = 0.55,
    seed: int = 42,
) -> mf.Manifold:
    rng = np.random.default_rng(seed)
    spheres: list[mf.Manifold] = []
    base_sph = mf.Manifold.sphere(1.0, circular_segments=12)
    zs = np.linspace(z_start, z_end, n_rows)
    for r_i, zc in enumerate(zs):
        x0 = float(x_min_fn(float(zc)))
        x1 = float(x_max_fn(float(zc)))
        if x1 - x0 < 2.6:
            continue
        ys = float(y_surf_fn(float(zc)))
        for c_i in range(n_cols):
            fx = (c_i + 0.5 + (0.28 if r_i % 2 else -0.18)) / max(n_cols, 1)
            fx = float(np.clip(fx + rng.uniform(-0.12, 0.12), 0.14, 0.86))
            xc = x0 + fx * (x1 - x0)
            zj = float(zc) + float(rng.uniform(-1.6, 1.6))
            dr = dimple_r * float(rng.uniform(0.80, 1.22))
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
    blade_half_thick: float = 7.4,
    cusp_trefoil: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    h = z_top - z_bot
    z_spr = z_bot + 0.62 * h
    if cusp_trefoil:
        contour = [
            (0.0, z_bot), (half_w * 0.68, z_bot + 0.12 * h), (half_w, z_bot + 0.25 * h),
            (half_w, z_spr), (half_w * 0.72, z_spr + 0.12 * h), (half_w * 0.86, z_spr + 0.20 * h),
            (half_w * 0.45, z_spr + 0.30 * h), (0.0, z_top),
            (-half_w * 0.45, z_spr + 0.30 * h), (-half_w * 0.86, z_spr + 0.20 * h),
            (-half_w * 0.72, z_spr + 0.12 * h), (-half_w, z_spr),
            (-half_w, z_bot + 0.25 * h), (-half_w * 0.68, z_bot + 0.12 * h),
        ]
    else:
        contour = [
            (0.0, z_bot), (half_w * 0.75, z_bot + 0.15 * h), (half_w, z_bot + 0.28 * h),
            (half_w, z_spr), (half_w * 0.58, z_spr + 0.22 * h), (0.0, z_top),
            (-half_w * 0.58, z_spr + 0.22 * h), (-half_w, z_spr),
            (-half_w, z_bot + 0.28 * h), (-half_w * 0.75, z_bot + 0.15 * h),
        ]
    cutter = make_beveled_xz_cutter(contour, half_depth_y=16.0, bevel_out=1.35, bevel_y=max(1.8, blade_half_thick * 0.35))
    r_pts = np.array([
        [0.0, 0.0, z_bot - 1.6], [half_w + 1.6, 0.0, z_bot + 0.22 * h],
        [half_w + 1.8, 0.0, z_spr], [half_w * 0.68 + 1.4, 0.0, z_spr + 0.22 * h], [0.0, 0.0, z_top + 1.8],
    ], dtype=np.float64)
    s_in = np.linspace(0.0, 1.0, len(r_pts))
    s_out = np.linspace(0.0, 1.0, 32)
    r_dense = np.column_stack([np.interp(s_out, s_in, r_pts[:, c]) for c in range(3)])
    frame_r = sweep_3d_sculpted_arm(r_dense, half_w=2.0, half_h=blade_half_thick + 1.2, profile="gothic_keel")
    return cutter, batch_union([frame_r, mirror_x(frame_r)])


def build_skeletonized_slot_cutters(
    slots: Sequence[Tuple[float, float, float, float]],
    half_depth_y: float = 14.0,
    bevel_out: float = 1.15,
) -> mf.Manifold:
    cutters: list[mf.Manifold] = []
    for xc, zb, zt, hw in slots:
        ch = min(hw * 1.15, 0.25 * (zt - zb))
        poly = [(xc, zb), (xc + hw, zb + ch), (xc + hw, zt - ch), (xc, zt), (xc - hw, zt - ch), (xc - hw, zb + ch)]
        cutters.append(make_beveled_xz_cutter(poly, half_depth_y=half_depth_y, bevel_out=bevel_out, bevel_y=1.5))
    return batch_union(cutters)


def build_cnc_hex_bolt_xz(x: float, z: float, y_surf: float, r_head: float = 3.2, depth: float = 2.0, bilateral: bool = True) -> mf.Manifold:
    head = mf.Manifold.cylinder(depth + 1.4, r_head, r_head * 0.88, circular_segments=12)
    hex_sock = mf.Manifold.cylinder(depth + 0.6, r_head * 0.52, r_head * 0.52, circular_segments=6).translate([0.0, 0.0, 0.95])
    bolt = (head - hex_sock).rotate([-90.0, 0.0, 0.0]).translate([x, y_surf - 1.2, z])
    return batch_union([bolt, mirror_y(bolt)]) if bilateral else bolt


def build_living_bronze_scroll_xz(
    p_start_xz: Tuple[float, float],
    theta0_deg: float,
    arc_len: float,
    total_turn_deg: float = 290.0,
    sign: float = 1.0,
    root_hw: float = 3.2,
    tip_hw: float = 0.90,
    half_thick_y: float = 5.6,
    y_offset: float = 0.0,
    add_flame_spur: bool = True,
) -> mf.Manifold:
    bar = fp.build_scroll_volute_bar(
        p_start=p_start_xz, theta0_deg=theta0_deg, arc_len=arc_len,
        total_turn_deg=total_turn_deg, curv_pow=1.35, sign=sign,
        root_hw=root_hw, tip_hw=tip_hw, z_root=half_thick_y,
        z_tip=max(2.0, half_thick_y * 0.56), profile_kind="forged_gothic", n=56,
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
                (bx, bz), (tx, tz), root_hw=root_hw * 0.72, tip_hw=0.22,
                height_z=half_thick_y * 0.82, tip_z=0.85, curve_bend=sign * 2.6,
            )
        )
    return orient_xy_relief_to_xz_bilateral(batch_union(parts), 0.0, 0.0, y_offset=y_offset, mirror_both_sides=True)


def build_flamberge_sword_blade(
    z_base: float,
    length: float = 820.0,
    base_half_w: float = 29.0,
    n_waves: float = 9.5,
    wave_amp: float = 6.2,
    ridge_wave_amp: float = 2.4,
    base_half_thick: float = 8.4,
    ricasso_frac: float = 0.14,
    n_steps: int = 210,
) -> mf.Manifold:
    """True 3D undulating Flame-Wave Zweihander Flamberge blade w/ crisp ricasso + opposing flame waves!"""
    def prof(u: float):
        if u < ricasso_frac:
            # Crisp parallel-sided ricasso forte
            w0 = base_half_w * (0.76 + 0.06 * (u / max(ricasso_frac, 0.01)))
            ht = base_half_thick * (1.0 - 0.08 * (u / max(ricasso_frac, 0.01)))
            return -w0, +w0, 0.0, ht, 0.30, 0.25
        t_w = (u - ricasso_frac) / (1.0 - ricasso_frac)
        w_env = min(1.0, t_w / 0.08) * min(1.0, (1.0 - t_w) / 0.12)
        taper = 1.0 - 0.88 * (t_w ** 1.15)
        hw0 = base_half_w * taper
        ht = base_half_thick * (0.92 - 0.58 * (t_w ** 1.06))
        ang = 2.0 * math.pi * n_waves * t_w
        ew = wave_amp * math.sin(ang) * w_env * (0.36 + 0.64 * taper)
        xr = +(hw0 + ew)
        xl = -(hw0 + ew)
        xridge = ridge_wave_amp * math.sin(ang + 0.5 * math.pi) * w_env * taper
        fw = 0.24 if (0.04 < t_w < 0.70) else 0.0
        fd = 0.26 * math.sin(math.pi * (t_w - 0.04) / 0.66) if (0.04 < t_w < 0.70) else 0.0
        return xl, xr, xridge, ht, fw, fd

    return build_sculpted_blade(z_base, length, prof, section_kind="hollow_ground", n_steps=n_steps, edge_half_t=1.05, hollow_k=0.42)
