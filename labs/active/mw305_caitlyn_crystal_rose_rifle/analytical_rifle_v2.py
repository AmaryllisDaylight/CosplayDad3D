#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Pure Analytical 3D Swept-Spline CAD (V2)
=============================================================================================
100% hand-coded glass-smooth analytical 3D CAD (ZERO 2D heightmap relief blobs, ZERO lumpy
melted-wax surfaces, ZERO artificial vertical bread-slice color stripes!):
  - Native Horizontal Rifle Coordinates:
      X : 0.0 mm (buttplate rear tip) -> 1320.0 mm (muzzle tip)
      Y : bilateral symmetry midplane at Y = 0.0 mm (±Y front/back faces)
      Z : 0.0 mm along the exact sniper barrel centerline (+Z UP, -Z DOWN)
  - 7 True Color-Separated Layered Assemblies (each its own crisp mathematical 3D geometry):
      1. Sapphire Buttplate Crystal (sharp planar-faceted 3D gemstone prism + cheek gem)
      2. Pearl White Sculpted Body (glass-smooth contoured stock, sweeping dorsal wing-cowl,
         diagonal barrel ribbon wraps & flared baroque petal muzzle crown)
      3. Deep Starry Indigo Core (ergonomic recessed curved pistol grip + trigger spur +
         inner forend spine peeking cleanly between gold/white scrolls!)
      4. Silk Champagne Gold Baroque Scrollwork Rails & Open Circular Star Halo (true 3D
         beveled diamond/oval ribbons framing stock, grip, circular halo, forend hook & collars)
      5. Iridescent Pastel Angelic Feather Wing (9 individual 3D airfoil-lofted overlapping
         curved feather blades with central quill spines & staggered ±Y shingle depth!)
      6. Sky / Ice Blue Machined Tapered Sniper Barrel (72-segment lathe-turned cylinder)
      7. Translucent Ice Cyan 2-Tier 8-Point Faceted Star Core + Dorsal Star Jewel +
         3 Faceted Floating Vertical Crystal Shards!
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root


# ==============================================================================
# Core Smooth 3D Spline & Swept-Loft Primitives
# ==============================================================================
def eval_catmull_rom(ctrl: Sequence[Tuple[float, ...]], n_samples: int = 40) -> np.ndarray:
    """Evaluate a smooth C1 centripetal Catmull-Rom 3D curve through control points."""
    pts = np.asarray(ctrl, dtype=np.float64)
    if pts.shape[1] == 2:
        pts = np.column_stack([pts[:, 0], np.zeros(len(pts)), pts[:, 1]])
    if len(pts) < 2:
        return pts
    # Pad endpoints linearly so curve passes strictly through first and last control points
    p_start = 2.0 * pts[0] - pts[1]
    p_end = 2.0 * pts[-1] - pts[-2]
    ext = np.vstack([p_start, pts, p_end])
    n_seg = len(pts) - 1
    out = []
    for s in range(n_seg):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        k_n = max(4, int(round(n_samples / n_seg)))
        ts = np.linspace(0.0, 1.0, k_n, endpoint=(s == n_seg - 1))
        for t in ts:
            t2, t3 = t * t, t * t * t
            val = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(val)
    return np.asarray(out, dtype=np.float64)


def _resample_closed_catmull_rom(pts_2d: Sequence[Tuple[float, float]], n_out: int) -> Tuple[np.ndarray, np.ndarray]:
    """Smoothly resample a closed 2D profile loop into `n_out` C1-continuous Catmull-Rom vertices."""
    arr = np.asarray(pts_2d, dtype=np.float64)
    k = len(arr)
    # Parameterize proportionally to chord length so dense regions stay evenly smooth!
    diffs = np.roll(arr, -1, axis=0) - arr
    seg_lens = np.maximum(np.hypot(diffs[:, 0], diffs[:, 1]), 1e-6)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    tot = float(cum[-1])
    s_targets = np.linspace(0.0, tot, n_out, endpoint=False)
    out = np.zeros((n_out, 2), dtype=np.float64)
    for idx, s in enumerate(s_targets):
        j = int(np.searchsorted(cum, s, side="right")) - 1
        j = max(0, min(k - 1, j))
        t = (s - cum[j]) / seg_lens[j]
        p0 = arr[(j - 1) % k]
        p1 = arr[j]
        p2 = arr[(j + 1) % k]
        p3 = arr[(j + 2) % k]
        t2, t3 = t * t, t * t * t
        out[idx] = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
    return out[:, 0], out[:, 1]


def profile_points(shape: str, n: int = 64) -> Tuple[np.ndarray, np.ndarray]:
    """
    Return high-resolution smooth normalized 2D section coordinates `(u_inplane, v_outofplane)` in `[-1, 1]`:
      - `oval`: glass-smooth rounded ellipse (`n` vertices, default 64–96)
      - `diamond_bevel`: sleek sculpted rounded-bevel jewelry bar (smooth filleted arrises, zero chunky flat facets!)
      - `airfoil_blade`: high-res C2 sculpted feather blade with smoothly rounded central quill ridge & tapered vane edges
      - `gem_hex`: intentional crisp 8-facet planar gemstone crystal cross-section (Sapphire Buttplate ONLY!)
      - `ribbon_arch`: glass-smooth convex baroque porcelain ribbon (`n` vertices, zero visible flat strips!)
    """
    if shape == "oval":
        th = np.linspace(0.0, 2.0 * math.pi, max(n, 48), endpoint=False)
        return np.cos(th), np.sin(th)
    if shape == "diamond_bevel":
        # Sleek filleted jewelry bevel (squircle-diamond hybrid: catches crisp ridge highlights w/ silky smooth bevel transitions!)
        n_eff = max(n, 56)
        th = np.linspace(0.0, 2.0 * math.pi, n_eff, endpoint=False)
        c, s = np.cos(th), np.sin(th)
        # Exponent 1.38 gives sleek softly-filleted diamond-ridge flanks with zero flat polygon edges!
        u = np.sign(c) * (np.abs(c) ** 1.28)
        v = np.sign(s) * (np.abs(s) ** 1.28)
        return u, v
    if shape == "gem_hex":
        # Intentional crisp cut-gemstone facets for Sapphire crystal heel!
        pts = [
            (1.00, 0.00),
            (0.58, 0.72),
            (0.00, 1.00),
            (-0.58, 0.72),
            (-1.00, 0.00),
            (-0.58, -0.72),
            (0.00, -1.00),
            (0.58, -0.72),
        ]
        a = np.asarray(pts, dtype=np.float64)
        return a[:, 0], a[:, 1]
    if shape == "airfoil_blade":
        # High-resolution smooth sculpted feather vane with rounded central quill ridge (ZERO polygonal strips!)
        ctrl = [
            (1.00, 0.00),
            (0.92, 0.16),
            (0.72, 0.42),
            (0.42, 0.74),
            (0.18, 0.98),
            (0.08, 0.96),
            (-0.10, 0.76),
            (-0.38, 0.50),
            (-0.70, 0.28),
            (-0.92, 0.12),
            (-1.00, 0.00),
            (-0.92, -0.12),
            (-0.70, -0.28),
            (-0.38, -0.50),
            (-0.10, -0.76),
            (0.08, -0.96),
            (0.18, -0.98),
            (0.42, -0.74),
            (0.72, -0.42),
            (0.92, -0.16),
        ]
        return _resample_closed_catmull_rom(ctrl, max(n, 64))
    if shape == "ribbon_arch":
        # Silky smooth fuller porcelain crown (superellipse exp 0.86 -> plump sculpted ribbon, zero flat facets!)
        n_eff = max(n, 56)
        th = np.linspace(0.0, 2.0 * math.pi, n_eff, endpoint=False)
        c, s = np.cos(th), np.sin(th)
        u = np.sign(c) * (np.abs(c) ** 0.88)
        v = np.sign(s) * (np.abs(s) ** 0.88)
        return u, v
    raise ValueError(f"Unknown profile shape: {shape}")


def sweep_ribbon_xz(
    ctrl_xz: Sequence[Tuple[float, float]],
    half_w_ctrl: Sequence[float],
    half_y_ctrl: Sequence[float],
    shape: str = "diamond_bevel",
    n_samples: int = 96,
    n_prof: int = 64,
    y_offset_ctrl: Sequence[float] | None = None,
    taper_tips: Tuple[bool, bool] = (False, False),
) -> mf.Manifold:
    """
    Sweep a glass-smooth high-resolution analytical 2D profile along a C1 3D spline in the (X, Z) plane
    (with smooth multi-ring cosine-eased rounded tip closures — ZERO blunt polygon caps!).
    """
    pts3 = eval_catmull_rom(ctrl_xz, n_samples=n_samples)
    m = len(pts3)
    ts_in = np.linspace(0.0, 1.0, len(half_w_ctrl))
    ts_out = np.linspace(0.0, 1.0, m)
    hw = np.interp(ts_out, ts_in, np.asarray(half_w_ctrl, dtype=np.float64))
    hy = np.interp(ts_out, np.linspace(0.0, 1.0, len(half_y_ctrl)), np.asarray(half_y_ctrl, dtype=np.float64))
    y_off = (
        np.interp(ts_out, np.linspace(0.0, 1.0, len(y_offset_ctrl)), np.asarray(y_offset_ctrl, dtype=np.float64))
        if y_offset_ctrl is not None
        else np.zeros(m, dtype=np.float64)
    )

    u_p, v_p = profile_points(shape, n=n_prof)
    rings: List[np.ndarray] = []

    def _make_ring(cx: float, cy: float, cz: float, nx: float, nz: float, w_i: float, y_i: float) -> np.ndarray:
        ring = np.zeros((len(u_p), 3), dtype=np.float64)
        ring[:, 0] = cx + u_p * w_i * nx
        ring[:, 1] = cy + v_p * y_i
        ring[:, 2] = cz + u_p * w_i * nz
        return ring

    # Smooth 5-ring rounded nose closure at start if taper_tips[0]
    if taper_tips[0]:
        t0 = pts3[1] - pts3[0]
        tlen0 = max(1e-9, math.hypot(float(t0[0]), float(t0[2])))
        tx0, tz0 = float(t0[0]) / tlen0, float(t0[2]) / tlen0
        nx0, nz0 = -tz0, tx0
        tip_len0 = max(2.0, min(14.0, float(hw[0]) * 0.95))
        for frac in (0.94, 0.80, 0.60, 0.38, 0.18):
            scale = math.sqrt(max(0.02, 1.0 - frac * frac))
            cx = float(pts3[0, 0]) - tx0 * tip_len0 * frac
            cz = float(pts3[0, 2]) - tz0 * tip_len0 * frac
            rings.append(_make_ring(cx, float(y_off[0]), cz, nx0, nz0, max(0.25, float(hw[0]) * scale), max(0.25, float(hy[0]) * scale)))

    for i in range(m):
        if i == 0:
            tang = pts3[1] - pts3[0]
        elif i == m - 1:
            tang = pts3[-1] - pts3[-2]
        else:
            tang = pts3[i + 1] - pts3[i - 1]
        tx, tz = float(tang[0]), float(tang[2])
        tlen = max(1e-9, math.hypot(tx, tz))
        tx /= tlen
        tz /= tlen
        nx, nz = -tz, tx
        rings.append(
            _make_ring(
                float(pts3[i, 0]), float(y_off[i]), float(pts3[i, 2]),
                nx, nz, max(0.35, float(hw[i])), max(0.35, float(hy[i])),
            )
        )

    # Smooth 5-ring rounded nose closure at end if taper_tips[1]
    c_start = None
    c_end = None
    if taper_tips[0]:
        t0 = pts3[1] - pts3[0]
        tlen0 = max(1e-9, math.hypot(float(t0[0]), float(t0[2])))
        tip_len0 = max(2.0, min(14.0, float(hw[0]) * 0.95))
        c_start = np.array([float(pts3[0, 0]) - (float(t0[0]) / tlen0) * tip_len0, float(y_off[0]), float(pts3[0, 2]) - (float(t0[2]) / tlen0) * tip_len0])
    if taper_tips[1]:
        t1 = pts3[-1] - pts3[-2]
        tlen1 = max(1e-9, math.hypot(float(t1[0]), float(t1[2])))
        tx1, tz1 = float(t1[0]) / tlen1, float(t1[2]) / tlen1
        nx1, nz1 = -tz1, tx1
        tip_len1 = max(2.0, min(16.0, float(hw[-1]) * 1.15))
        for frac in (0.18, 0.38, 0.60, 0.80, 0.94):
            scale = math.sqrt(max(0.02, 1.0 - frac * frac))
            cx = float(pts3[-1, 0]) + tx1 * tip_len1 * frac
            cz = float(pts3[-1, 2]) + tz1 * tip_len1 * frac
            rings.append(_make_ring(cx, float(y_off[-1]), cz, nx1, nz1, max(0.25, float(hw[-1]) * scale), max(0.25, float(hy[-1]) * scale)))
        c_end = np.array([float(pts3[-1, 0]) + tx1 * tip_len1, float(y_off[-1]), float(pts3[-1, 2]) + tz1 * tip_len1])

    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=c_start, end_center=c_end)


def loft_between_two_curves_xz(
    upper_xz: Sequence[Tuple[float, float]],
    lower_xz: Sequence[Tuple[float, float]],
    half_y_ctrl: Sequence[float],
    shape: str = "oval",
    n_samples: int = 96,
    n_prof: int = 80,
    round_caps: Tuple[bool, bool] = (False, False),
) -> mf.Manifold:
    """
    Loft a glass-smooth high-resolution 3D solid strictly spanning between an `upper_xz(s)` silhouette curve
    and a `lower_xz(s)` silhouette curve with exact bilateral thickness `half_y(s)`.
    Optional `round_caps=(start, end)` adds smooth 5-ring dome closures instead of flat end faces.
    """
    up = eval_catmull_rom(upper_xz, n_samples=n_samples)
    lo = eval_catmull_rom(lower_xz, n_samples=n_samples)
    m = min(len(up), len(lo))
    up, lo = up[:m], lo[:m]
    ts = np.linspace(0.0, 1.0, m)
    hy = np.interp(ts, np.linspace(0.0, 1.0, len(half_y_ctrl)), np.asarray(half_y_ctrl, dtype=np.float64))
    u_p, v_p = profile_points(shape, n=n_prof)

    def _ring_at(mid_p: np.ndarray, hvec: np.ndarray, y_rad: float) -> np.ndarray:
        ring = np.zeros((len(u_p), 3), dtype=np.float64)
        ring[:, 0] = mid_p[0] + u_p * hvec[0]
        ring[:, 1] = v_p * y_rad
        ring[:, 2] = mid_p[2] + u_p * hvec[2]
        return ring

    rings: List[np.ndarray] = []
    c_start = None
    c_end = None

    if round_caps[0]:
        m0 = 0.5 * (up[0] + lo[0])
        m1 = 0.5 * (up[1] + lo[1])
        d0 = m0 - m1
        d0 = d0 / max(1e-9, float(np.linalg.norm(d0)))
        hv0 = 0.5 * (up[0] - lo[0])
        cap_len = min(14.0, max(3.0, float(hy[0]) * 0.75))
        for frac in (0.94, 0.80, 0.60, 0.38, 0.18):
            sc = math.sqrt(max(0.03, 1.0 - frac * frac))
            rings.append(_ring_at(m0 + d0 * (cap_len * frac), hv0 * sc, max(0.3, float(hy[0]) * sc)))
        c_start = m0 + d0 * cap_len

    for i in range(m):
        mid = 0.5 * (up[i] + lo[i])
        half_vec = 0.5 * (up[i] - lo[i])
        y_i = max(0.5, float(hy[i]))
        rings.append(_ring_at(mid, half_vec, y_i))

    if round_caps[1]:
        me = 0.5 * (up[-1] + lo[-1])
        mp = 0.5 * (up[-2] + lo[-2])
        de = me - mp
        de = de / max(1e-9, float(np.linalg.norm(de)))
        hve = 0.5 * (up[-1] - lo[-1])
        cap_len = min(14.0, max(3.0, float(hy[-1]) * 0.75))
        for frac in (0.18, 0.38, 0.60, 0.80, 0.94):
            sc = math.sqrt(max(0.03, 1.0 - frac * frac))
            rings.append(_ring_at(me + de * (cap_len * frac), hve * sc, max(0.3, float(hy[-1]) * sc)))
        c_end = me + de * cap_len

    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=c_start, end_center=c_end)


def build_helical_barrel_ribbon(
    x_start: float,
    x_end: float,
    r_start: float,
    r_end: float,
    theta_start_deg: float,
    theta_end_deg: float,
    ribbon_thick_mm: float = 3.2,
    ribbon_width_deg: float = 42.0,
    n_steps: int = 110,
    symmetric_y: bool = True,
) -> mf.Manifold:
    """
    Wrap a silky-smooth high-resolution 3D sculpted ribbon around the cylindrical sniper barrel
    along X (36-point rounded cosine arch cross-section x 110 axial steps — zero visible facets!).
    """
    def one_ribbon(sign_y: float) -> mf.Manifold:
        xs = np.linspace(x_start, x_end, n_steps)
        rings = []
        # 36-point smooth domed cosine-arch cross-section wrapping along barrel circumference
        th_p = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        u_ang = np.cos(th_p)
        s_p = np.sin(th_p)
        v_rad = np.where(s_p >= 0.0, np.maximum(s_p, 0.0) ** 0.85, 0.55 * s_p)
        for i, x in enumerate(xs):
            t = i / max(1, n_steps - 1)
            r0 = r_start * (1.0 - t) + r_end * t
            env = math.sin(math.pi * t) ** 0.55
            th_c = math.radians(theta_start_deg * (1.0 - t) + theta_end_deg * t)
            dth = math.radians(0.5 * ribbon_width_deg * (0.20 + 0.80 * env))
            dr = ribbon_thick_mm * (0.18 + 0.82 * env)

            ring = np.zeros((len(u_ang), 3), dtype=np.float64)
            for k in range(len(u_ang)):
                ang = th_c + u_ang[k] * dth
                r = r0 + v_rad[k] * dr
                ring[k, 0] = x
                ring[k, 1] = sign_y * r * math.sin(ang)
                ring[k, 2] = r * math.cos(ang)
            rings.append(ring)
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    if symmetric_y:
        return batch_union([one_ribbon(+1.0), one_ribbon(-1.0)])
    return one_ribbon(+1.0)


def build_faceted_star_horiz(
    cx: float = 405.0,
    cz: float = -40.0,
    r_top: float = 69.0,
    r_bot: float = 62.0,
    r_rear: float = 50.0,
    r_front: float = 51.0,
    r_diag: float = 36.5,
    r_waist: float = 23.0,
    peak_y: float = 25.0,
    rim_y: float = 2.4,
    include_spires: bool = True,
) -> mf.Manifold:
    """Razor-sharp 2-tier 8-point faceted diamond crystal star in horizontal (X, Y, Z) coords."""
    # Angles in (X, Z): 0=+X(front), 90=+Z(top), 180=-X(rear), 270=-Z(bottom)
    rays = [
        (0.0, r_front),
        (45.0, r_diag),
        (90.0, r_top),
        (135.0, r_diag),
        (180.0, r_rear),
        (225.0, r_diag),
        (270.0, r_bot),
        (315.0, r_diag),
    ]
    pts = []
    for i in range(len(rays)):
        a0, rt = rays[i]
        a1 = rays[(i + 1) % len(rays)][0]
        if a1 < a0:
            a1 += 360.0
        am = 0.5 * (a0 + a1)
        pts.append((cx + rt * math.cos(math.radians(a0)), cz + rt * math.sin(math.radians(a0))))
        rv = r_waist * (1.04 if i % 2 == 0 else 0.94)
        pts.append((cx + rv * math.cos(math.radians(am)), cz + rv * math.sin(math.radians(am))))

    n = len(pts)
    verts = [[x, +rim_y, z] for x, z in pts] + [[x, -rim_y, z] for x, z in pts] + [[cx, +peak_y, cz], [cx, -peak_y, cz]]
    tris = []
    for i in range(n):
        inext = (i + 1) % n
        tris.append([2 * n, i, inext])
        tris.append([2 * n + 1, n + inext, n + i])
        tris.append([i, n + i, n + inext])
        tris.append([i, n + inext, inext])
    va = np.asarray(verts, dtype=np.float32)
    ta = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = va[ta[:, 0]].astype(np.float64), va[ta[:, 1]].astype(np.float64), va[ta[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        ta = ta[:, [0, 2, 1]]
    outer = mf.Manifold(mf.Mesh(vert_properties=va, tri_verts=ta))

    # Inner raised faceted 4-point diamond jewel core
    ir = r_waist * 0.78
    ipy = peak_y + 3.0
    cpts = [(cx + ir * 1.18, cz), (cx, cz + ir * 1.32), (cx - ir * 1.18, cz), (cx, cz - ir * 1.28)]
    iv = [[x, +rim_y, z] for x, z in cpts] + [[x, -rim_y, z] for x, z in cpts] + [[cx, +ipy, cz], [cx, -ipy, cz]]
    it = []
    for i in range(4):
        inext = (i + 1) % 4
        it.append([8, i, inext])
        it.append([9, 4 + inext, 4 + i])
        it.append([i, 4 + i, 4 + inext])
        it.append([i, 4 + inext, inext])
    iva = np.asarray(iv, dtype=np.float32)
    ita = np.asarray(it, dtype=np.uint32)
    p0, p1, p2 = iva[ita[:, 0]].astype(np.float64), iva[ita[:, 1]].astype(np.float64), iva[ita[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        ita = ita[:, [0, 2, 1]]
    inner = mf.Manifold(mf.Mesh(vert_properties=iva, tri_verts=ita))

    parts = [outer, inner]
    if include_spires:
        # Smooth cylindrical top & bottom structural suspension spires seating cleanly inside Gold Halo sockets
        top_sp = mf.Manifold.cylinder(22.0, 3.2, 3.0, circular_segments=36).translate([cx, 0.0, cz + r_top - 10.0])
        bot_sp = mf.Manifold.cylinder(26.0, 3.2, 3.3, circular_segments=36).translate([cx, 0.0, cz - r_bot - 14.0])
        parts.extend([top_sp, bot_sp])
    return batch_union(parts)


def build_floating_shard_horiz(cx: float, cz: float, height: float, width: float) -> mf.Manifold:
    """Crisp 8-facet vertical floating diamond crystal positioned at (cx, 0, cz)."""
    n = 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    rx = 0.5 * width
    ry = 0.45 * width
    z0 = cz - 0.5 * height
    prof = [
        (z0, 0.6, 0.5),
        (z0 + 0.14 * height, rx * 0.65, ry * 0.65),
        (z0 + 0.46 * height, rx, ry),
        (z0 + 0.86 * height, rx * 0.55, ry * 0.55),
        (z0 + height, 0.6, 0.5),
    ]
    rings = []
    for z, a, b in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = cx + a * np.cos(th)
        ring[:, 1] = b * np.sin(th)
        ring[:, 2] = z
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_beveled_collar_ring_x(x_c: float, r_outer: float, length: float = 14.0, chamfer: float = 2.8) -> mf.Manifold:
    """Silky lathe-turned 144-segment smoothly-beveled collar ring concentric around barrel X axis."""
    hl = 0.5 * length
    r_ch = max(4.0, r_outer - chamfer)
    n = 144
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    # 5-step smooth curved fillet bevel on both edges (zero sharp polygonal kink!)
    c_steps = np.linspace(0.0, 1.0, 5)
    prof = []
    for f in c_steps:
        ang = f * 0.5 * math.pi
        prof.append((x_c - hl + chamfer * (1.0 - math.cos(ang)), r_ch + chamfer * math.sin(ang)))
    for f in c_steps:
        ang = f * 0.5 * math.pi
        prof.append((x_c + hl - chamfer + chamfer * math.sin(ang), r_ch + chamfer * math.cos(ang)))
    rings = []
    for x, r in prof:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = x
        ring[:, 1] = r * np.sin(th)
        ring[:, 2] = r * np.cos(th)
        rings.append(ring)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


# ==============================================================================
# MASTER 7-LAYER PURE ANALYTICAL RIFLE ASSEMBLER (V2)
# ==============================================================================
def build_analytical_rifle_v2() -> Dict[str, mf.Manifold]:
    """
    Assemble ALL 7 true color-separated glass-smooth analytical 3D sub-assemblies
    of Prestige Select Crystal Rose Caitlyn's 1320 mm sniper rifle!
    """
    # --------------------------------------------------------------------------
    # 1. TRANSLUCENT ROYAL SAPPHIRE CRYSTAL (Faceted Buttplate Heel + Stock Gem)
    # --------------------------------------------------------------------------
    # Swept planar-faceted crystal heel blade from upper-rear crystal point down to lower heel spike!
    butt_upper = [(18.0, 32.0), (54.0, 14.0), (88.0, 2.0), (118.0, -8.0)]
    butt_lower = [(0.0, -118.0), (22.0, -128.0), (58.0, -86.0), (96.0, -68.0)]
    sapphire_heel = loft_between_two_curves_xz(
        upper_xz=[(16.0, 32.0), (48.0, 18.0), (82.0, 8.0), (114.0, -4.0)],
        lower_xz=[(4.0, -108.0), (18.0, -128.0), (52.0, -84.0), (88.0, -68.0)],
        half_y_ctrl=[9.5, 22.0, 23.5, 19.0],
        shape="gem_hex",
        n_samples=28,
        n_prof=8,
    )
    # Sharp lower rear crystal dagger point flaring cleanly to (X=2, Z=-134)
    sapphire_spike = sweep_ribbon_xz(
        ctrl_xz=[(24.0, 28.0), (8.0, -28.0), (3.0, -88.0), (14.0, -134.0)],
        half_w_ctrl=[12.0, 16.0, 14.0, 4.5],
        half_y_ctrl=[10.0, 22.0, 19.0, 5.5],
        shape="gem_hex",
        n_samples=28,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Faceted sapphire teardrop crest jewel nestled at upper stock comb (X=68, Z=+6)
    sapphire_gem = build_faceted_star_horiz(
        cx=68.0, cz=4.0, r_top=17.0, r_bot=16.0, r_rear=22.0, r_front=24.0,
        r_diag=14.0, r_waist=10.5, peak_y=24.5, rim_y=3.0, include_spires=False
    )
    sapphire_m = batch_union([sapphire_heel, sapphire_spike, sapphire_gem])

    # --------------------------------------------------------------------------
    # 2. PEARL WHITE SCULPTED CHASSIS (Smooth Stock + Sweeping Forend Cowl + Petal Muzzle)
    # --------------------------------------------------------------------------
    # 2A: Glass-smooth contoured porcelain cheek-rest buttstock (curves cleanly out of Sapphire Heel)
    stock_white = loft_between_two_curves_xz(
        upper_xz=[(52.0, 10.0), (105.0, 2.0), (160.0, -10.0), (205.0, -12.0)],
        lower_xz=[(34.0, -96.0), (96.0, -68.0), (156.0, -72.0), (196.0, -78.0)],
        half_y_ctrl=[18.0, 22.5, 21.5, 15.5],
        shape="oval",
        n_samples=44,
        n_prof=32,
    )
    # Sweeping decorative pearl-white upper comb scroll wing hugging sapphire crest
    stock_comb_crest = sweep_ribbon_xz(
        ctrl_xz=[(34.0, 18.0), (92.0, 14.0), (150.0, -4.0), (195.0, -12.0)],
        half_w_ctrl=[9.0, 12.0, 10.5, 6.0],
        half_y_ctrl=[15.0, 22.5, 21.0, 14.0],
        shape="ribbon_arch",
        n_samples=32,
        n_prof=10,
        taper_tips=(True, False),
    )

    # 2B: Iconic Sweeping Pearl-White Dorsal Wing-Blade Crest & Forend Ribbon Shroud (X=450..855)
    # Primary sweeping upper white blade flaring proudly backward-upward over the circular star halo!
    forend_dorsal_blade = sweep_ribbon_xz(
        ctrl_xz=[(452.0, 76.0), (508.0, 44.0), (585.0, 22.0), (685.0, 16.0), (795.0, 14.0), (858.0, 10.0)],
        half_w_ctrl=[4.0, 15.5, 19.0, 16.5, 12.0, 4.5],
        half_y_ctrl=[5.5, 18.5, 24.5, 23.5, 18.5, 12.0],
        shape="airfoil_blade",
        n_samples=48,
        n_prof=18,
        taper_tips=(True, True),
    )
    # Upper dorsal crown pad cradling the dorsal cyan star emblem at (X=595, Z=+35)
    dorsal_star_cradle = sweep_ribbon_xz(
        ctrl_xz=[(520.0, 38.0), (595.0, 40.0), (675.0, 32.0), (755.0, 20.0)],
        half_w_ctrl=[6.0, 14.0, 12.0, 5.5],
        half_y_ctrl=[12.0, 21.0, 19.0, 14.0],
        shape="ribbon_arch",
        n_samples=36,
        n_prof=10,
        taper_tips=(True, True),
    )
    # Sweeping lower white ribbon blade arching gracefully above the feather wing & around the barrel!
    forend_mid_ribbon = sweep_ribbon_xz(
        ctrl_xz=[(472.0, 10.0), (555.0, -2.0), (648.0, 8.0), (748.0, 12.0), (835.0, 2.0)],
        half_w_ctrl=[11.0, 17.5, 18.5, 15.5, 6.5],
        half_y_ctrl=[18.0, 25.0, 25.5, 22.0, 16.5],
        shape="ribbon_arch",
        n_samples=44,
        n_prof=10,
        taper_tips=(False, True),
    )
    # True 3D helical pearl-white sculptural ribbon wrapping smoothly around the forend barrel cylinder!
    forend_spiral_1 = build_helical_barrel_ribbon(
        x_start=605.0, x_end=842.0, r_start=23.5, r_end=17.2,
        theta_start_deg=25.0, theta_end_deg=140.0, ribbon_thick_mm=4.2, ribbon_width_deg=44.0, n_steps=44
    )
    forend_spiral_2 = build_helical_barrel_ribbon(
        x_start=695.0, x_end=868.0, r_start=20.8, r_end=16.8,
        theta_start_deg=155.0, theta_end_deg=35.0, ribbon_thick_mm=3.6, ribbon_width_deg=38.0, n_steps=38
    )

    # 2C: Sculpted Pearl-White Flared Baroque Lily/Petal Muzzle Crown (X=1115..1320)
    muzzle_spiral = build_helical_barrel_ribbon(
        x_start=1105.0, x_end=1255.0, r_start=15.0, r_end=16.4,
        theta_start_deg=150.0, theta_end_deg=18.0, ribbon_thick_mm=3.8, ribbon_width_deg=46.0, n_steps=40
    )
    # Upper sweeping flared baroque muzzle crest & petal
    muzzle_top_petal = sweep_ribbon_xz(
        ctrl_xz=[(1175.0, 14.0), (1232.0, 22.0), (1278.0, 17.0), (1316.0, 24.0)],
        half_w_ctrl=[4.5, 10.5, 9.5, 5.0],
        half_y_ctrl=[12.0, 19.0, 18.0, 11.0],
        shape="airfoil_blade",
        n_samples=32,
        n_prof=18,
        taper_tips=(True, True),
    )
    # Lower sculpted muzzle scroll lip sweeping cleanly forward-upward
    muzzle_bot_petal = sweep_ribbon_xz(
        ctrl_xz=[(1145.0, -14.0), (1215.0, -17.0), (1272.0, -15.0), (1308.0, -8.0)],
        half_w_ctrl=[4.0, 8.5, 9.0, 5.5],
        half_y_ctrl=[11.0, 17.5, 17.5, 12.0],
        shape="ribbon_arch",
        n_samples=32,
        n_prof=10,
        taper_tips=(True, True),
    )
    # Sculpted flared baroque muzzle bell sleeve (X=1225..1312) concentric with barrel
    n_th = 64
    th_m = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    mz_prof = [(1222.0, 15.6), (1245.0, 18.2), (1275.0, 16.8), (1298.0, 18.6), (1312.0, 16.0)]
    mz_rings = []
    for xm, rm in mz_prof:
        ring = np.zeros((n_th, 3), dtype=np.float64)
        # Subtle 4-petal rose/lily fluting around the muzzle bell!
        fl = 1.0 + 0.08 * np.cos(4.0 * th_m)
        ring[:, 0] = xm
        ring[:, 1] = rm * fl * np.sin(th_m)
        ring[:, 2] = rm * fl * np.cos(th_m)
        mz_rings.append(ring)
    muzzle_bell = loft_rings_manifold(mz_rings, cap_start=True, cap_end=True)

    pearl_white_m = batch_union([
        stock_white, stock_comb_crest,
        forend_dorsal_blade, dorsal_star_cradle, forend_mid_ribbon,
        forend_spiral_1, forend_spiral_2,
        muzzle_spiral, muzzle_top_petal, muzzle_bot_petal, muzzle_bell,
    ])

    # --------------------------------------------------------------------------
    # 3. DEEP STARRY INDIGO / MIDNIGHT NAVY CORE (Ergonomic Grip + Forend Spine)
    # --------------------------------------------------------------------------
    # 3A: Ergonomic curved starry-indigo pistol grip (recessed cleanly inside gold border rails!)
    grip_indigo = sweep_ribbon_xz(
        ctrl_xz=[(168.0, -45.0), (218.0, -18.0), (270.0, 4.0), (318.0, -14.0), (344.0, -48.0)],
        half_w_ctrl=[22.0, 17.5, 17.0, 16.5, 13.0],
        half_y_ctrl=[17.5, 16.0, 15.8, 15.5, 13.5],
        shape="oval",
        n_samples=44,
        n_prof=28,
    )
    # Crisp downward trigger-finger spur under the grip arch (X=246, Z=-32)
    trigger_spur = sweep_ribbon_xz(
        ctrl_xz=[(232.0, -14.0), (248.0, -28.0), (256.0, -38.0)],
        half_w_ctrl=[10.0, 6.5, 2.5],
        half_y_ctrl=[12.0, 8.5, 4.0],
        shape="diamond_bevel",
        n_samples=16,
        n_prof=8,
        taper_tips=(False, True),
    )
    # 3B: Deep Starry Indigo Forend Core (houses the 1/2" rod bore & peeks darkly between white/gold ribbons!)
    forend_indigo_core = loft_between_two_curves_xz(
        upper_xz=[(472.0, 28.0), (565.0, 26.0), (685.0, 22.0), (795.0, 18.0), (885.0, 15.5)],
        lower_xz=[(472.0, -42.0), (565.0, -34.0), (685.0, -24.0), (795.0, -19.0), (885.0, -15.5)],
        half_y_ctrl=[20.5, 22.5, 21.5, 19.0, 16.0],
        shape="oval",
        n_samples=48,
        n_prof=32,
    )
    indigo_core_m = batch_union([grip_indigo, trigger_spur, forend_indigo_core])

    # --------------------------------------------------------------------------
    # 4. SILK CHAMPAGNE GOLD BAROQUE SCROLLWORK RAILS & OPEN CIRCULAR STAR HALO
    # --------------------------------------------------------------------------
    # 4A: Continuous sculpted S-curve gold border rail framing the stock belly, arching OVER the
    #     starry-navy grip, plunging down the left side of the star halo & sweeping under the star!
    gold_stock_lower = sweep_ribbon_xz(
        ctrl_xz=[(48.0, -112.0), (112.0, -70.0), (186.0, -76.0), (212.0, -40.0)],
        half_w_ctrl=[5.5, 7.5, 8.0, 6.0],
        half_y_ctrl=[14.0, 20.5, 20.5, 17.5],
        shape="diamond_bevel",
        n_samples=36,
        n_prof=8,
        taper_tips=(True, False),
    )
    # Dramatic sweeping gold arch rising OVER the pistol grip -> plunging around the LEFT & BOTTOM of the star void!
    gold_grip_to_halo = sweep_ribbon_xz(
        ctrl_xz=[
            (196.0, -14.0),
            (256.0, 20.0),
            (296.0, 22.0),
            (334.0, -8.0),
            (346.0, -48.0),
            (364.0, -90.0),
            (408.0, -108.0),
            (462.0, -94.0),
            (494.0, -48.0),
            (492.0, 6.0),
        ],
        half_w_ctrl=[7.0, 10.5, 12.0, 13.0, 12.5, 12.0, 11.5, 12.5, 14.0, 15.0],
        half_y_ctrl=[18.0, 19.5, 20.5, 20.5, 19.5, 18.5, 18.5, 19.5, 21.5, 22.0],
        shape="diamond_bevel",
        n_samples=72,
        n_prof=8,
        taper_tips=(True, False),
    )
    # Crisp backward-pointing baroque gold spur on the left cheek of the circular halo (X=318, Z=-56)
    gold_halo_rear_spur = sweep_ribbon_xz(
        ctrl_xz=[(344.0, -42.0), (326.0, -52.0), (312.0, -64.0)],
        half_w_ctrl=[10.0, 6.5, 2.5],
        half_y_ctrl=[17.0, 12.5, 6.0],
        shape="diamond_bevel",
        n_samples=16,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Iconic sweeping UPPER GOLD CRESCENT HORN arching dramatically OVER the 4-point cyan star!
    gold_upper_horn = sweep_ribbon_xz(
        ctrl_xz=[
            (306.0, 52.0),
            (336.0, 28.0),
            (374.0, 34.0),
            (408.0, 44.0),
            (452.0, 32.0),
            (488.0, 6.0),
            (532.0, -10.0),
        ],
        half_w_ctrl=[3.5, 11.0, 11.5, 11.5, 12.5, 13.5, 11.0],
        half_y_ctrl=[6.0, 16.5, 18.5, 19.5, 20.5, 22.0, 21.0],
        shape="diamond_bevel",
        n_samples=56,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Sweeping lower-forend gold baroque trim rail & dramatic forward curved gold beak cradling the wing root!
    gold_forend_hook = sweep_ribbon_xz(
        ctrl_xz=[
            (478.0, -48.0),
            (545.0, -24.0),
            (618.0, -24.0),
            (668.0, -34.0),
            (704.0, -56.0),
        ],
        half_w_ctrl=[11.0, 11.5, 11.5, 9.5, 3.5],
        half_y_ctrl=[20.5, 23.0, 23.0, 18.5, 8.0],
        shape="diamond_bevel",
        n_samples=44,
        n_prof=8,
        taper_tips=(False, True),
    )
    # Upper-forend sweeping gold filigree ribbon hugging the Pearl-White dorsal blade!
    gold_forend_upper = sweep_ribbon_xz(
        ctrl_xz=[(472.0, 56.0), (545.0, 24.0), (635.0, 14.0), (745.0, 18.0), (835.0, 14.0)],
        half_w_ctrl=[4.5, 7.5, 8.0, 7.0, 4.0],
        half_y_ctrl=[10.0, 22.5, 24.5, 21.5, 17.5],
        shape="diamond_bevel",
        n_samples=44,
        n_prof=8,
        taper_tips=(True, True),
    )
    # Two crisp lathe-turned chamfered Champagne Gold collar rings framing the straight sniper barrel!
    gold_collar_rear = build_beveled_collar_ring_x(x_c=856.0, r_outer=19.2, length=15.0, chamfer=3.0)
    gold_collar_front = build_beveled_collar_ring_x(x_c=1110.0, r_outer=17.4, length=12.0, chamfer=2.6)
    # Subtle gold filigree accent trim along muzzle scroll
    gold_muzzle_accent = build_helical_barrel_ribbon(
        x_start=1135.0, x_end=1268.0, r_start=15.4, r_end=16.8,
        theta_start_deg=20.0, theta_end_deg=145.0, ribbon_thick_mm=2.8, ribbon_width_deg=24.0, n_steps=34
    )

    silk_gold_m = batch_union([
        gold_stock_lower,
        gold_grip_to_halo,
        gold_halo_rear_spur,
        gold_upper_horn,
        gold_forend_hook,
        gold_forend_upper,
        gold_collar_rear,
        gold_collar_front,
        gold_muzzle_accent,
    ])

    # --------------------------------------------------------------------------
    # 5. IRIDESCENT PASTEL ANGELIC FEATHER WING (9 Individual 3D Airfoil Blades!)
    # --------------------------------------------------------------------------
    # Each feather is a glass-smooth 3D airfoil blade with central quill spine & staggered ±Y shingle depth!
    # Sweeps downward & backward cleanly from the muscular wing root under the gold receiver/forend!
    primary_feathers = [
        # (ctrl_xz from root -> sharp sweeping tip, half_w_ctrl, half_y_ctrl, y_shingle_offset)
        ([(505.0, -68.0), (435.0, -96.0), (355.0, -104.0), (288.0, -96.0)], [15.0, 16.0, 12.0, 2.8], [15.0, 11.5, 7.5, 2.2], 0.0),
        ([(530.0, -56.0), (455.0, -106.0), (365.0, -120.0), (280.0, -114.0)], [16.5, 18.0, 13.5, 3.0], [16.5, 12.5, 8.0, 2.4], 0.0),
        ([(558.0, -46.0), (478.0, -112.0), (382.0, -138.0), (296.0, -138.0)], [18.0, 20.0, 15.0, 3.2], [18.0, 13.5, 8.5, 2.5], 0.0),
        ([(586.0, -38.0), (508.0, -112.0), (415.0, -154.0), (326.0, -162.0)], [19.0, 21.5, 16.0, 3.4], [19.0, 14.5, 9.0, 2.6], 0.0),
        ([(614.0, -34.0), (546.0, -106.0), (464.0, -162.0), (376.0, -178.0)], [19.5, 22.0, 16.5, 3.5], [19.5, 15.0, 9.5, 2.8], 0.0),
        ([(638.0, -32.0), (578.0, -96.0), (512.0, -158.0), (436.0, -184.0)], [18.5, 21.0, 15.5, 3.5], [18.5, 14.0, 9.0, 2.6], 0.0),
    ]
    wing_parts: List[mf.Manifold] = []
    for ctrl, hw, hy, _ in primary_feathers:
        wing_parts.append(
            sweep_ribbon_xz(
                ctrl_xz=ctrl,
                half_w_ctrl=hw,
                half_y_ctrl=hy,
                shape="airfoil_blade",
                n_samples=40,
                n_prof=18,
                taper_tips=(False, True),
            )
        )

    # Secondary sculpted upper covert feathers shingled proudly on BOTH ±Y faces over the wing root!
    covert_feathers = [
        ([(545.0, -46.0), (472.0, -76.0), (392.0, -96.0), (332.0, -98.0)], [13.5, 14.5, 10.5, 2.5], [7.5, 6.5, 4.8, 1.8], 10.5),
        ([(582.0, -38.0), (512.0, -82.0), (435.0, -116.0), (372.0, -124.0)], [14.5, 16.0, 11.5, 2.6], [8.0, 7.0, 5.2, 1.8], 11.5),
        ([(618.0, -34.0), (558.0, -78.0), (492.0, -118.0), (438.0, -132.0)], [14.0, 15.0, 11.0, 2.5], [7.5, 6.5, 4.8, 1.8], 10.5),
    ]
    for ctrl, hw, hy, y_off in covert_feathers:
        for sgn in (+1.0, -1.0):
            wing_parts.append(
                sweep_ribbon_xz(
                    ctrl_xz=ctrl,
                    half_w_ctrl=hw,
                    half_y_ctrl=hy,
                    shape="airfoil_blade",
                    n_samples=32,
                    n_prof=18,
                    y_offset_ctrl=[sgn * y_off * 0.85, sgn * y_off, sgn * y_off * 0.72, sgn * y_off * 0.28],
                    taper_tips=(False, True),
                )
            )

    # Solid muscular wing-root hub tying all 9 individual blades into ONE unified rock-solid wing root
    wing_hub = loft_between_two_curves_xz(
        upper_xz=[(480.0, -68.0), (545.0, -42.0), (618.0, -30.0), (662.0, -36.0)],
        lower_xz=[(455.0, -98.0), (535.0, -96.0), (602.0, -88.0), (645.0, -60.0)],
        half_y_ctrl=[15.0, 20.5, 20.5, 14.0],
        shape="oval",
        n_samples=32,
        n_prof=24,
    )
    wing_parts.append(wing_hub)
    pastel_wing_m = batch_union(wing_parts)

    # --------------------------------------------------------------------------
    # 6. SKY / ICE BLUE MACHINED TAPERED SNIPER BARREL (Lathe-Turned Perfection!)
    # --------------------------------------------------------------------------
    n_b = 72
    th_b = np.linspace(0.0, 2.0 * math.pi, n_b, endpoint=False)
    b_rings = []
    for x_b in np.linspace(785.0, 1255.0, 36):
        t = (x_b - 785.0) / (1255.0 - 785.0)
        r = 16.8 * (1.0 - t) + 14.4 * t
        ring = np.zeros((n_b, 3), dtype=np.float64)
        ring[:, 0] = x_b
        ring[:, 1] = r * np.sin(th_b)
        ring[:, 2] = r * np.cos(th_b)
        b_rings.append(ring)
    ice_blue_barrel_m = loft_rings_manifold(b_rings, cap_start=True, cap_end=True)

    # Authentic dark hollow recessed muzzle bore (Ø14.4 mm x 42 mm deep at muzzle tip!)
    muzzle_bore = (
        mf.Manifold.cylinder(55.0, 7.2, 7.2, circular_segments=48)
        .rotate([0.0, 90.0, 0.0])
        .translate([1272.0, 0.0, 0.0])
    )
    pearl_white_m = pearl_white_m - muzzle_bore
    ice_blue_barrel_m = ice_blue_barrel_m - muzzle_bore

    # --------------------------------------------------------------------------
    # 7. TRANSLUCENT ICE CYAN (2-Tier 8-Point Star Core + Dorsal Star + 3 Shards!)
    # --------------------------------------------------------------------------
    star_core = build_faceted_star_horiz(
        cx=405.0, cz=-36.0,
        r_top=68.0, r_bot=62.0, r_rear=49.0, r_front=50.0,
        r_diag=36.0, r_waist=22.5, peak_y=25.5, rim_y=2.4,
        include_spires=True,
    )
    dorsal_star = build_faceted_star_horiz(
        cx=595.0, cz=35.0,
        r_top=22.0, r_bot=20.0, r_rear=25.0, r_front=25.0,
        r_diag=13.5, r_waist=9.5, peak_y=24.5, rim_y=2.5,
        include_spires=False,
    )
    shard_1 = build_floating_shard_horiz(cx=329.0, cz=101.0, height=71.0, width=14.8)
    shard_2 = build_floating_shard_horiz(cx=510.0, cz=101.0, height=95.0, width=16.4)
    shard_3 = build_floating_shard_horiz(cx=846.0, cz=95.5, height=72.0, width=14.2)

    trans_cyan_m = batch_union([star_core, dorsal_star])
    floating_shards_m = batch_union([shard_1, shard_2, shard_3])

    # Clear acrylic riser pins (visual only for assembled showcase!)
    riser_pins_m = batch_union([
        mf.Manifold.cylinder(42.0, 1.5, 1.5, circular_segments=16).translate([329.0, 0.0, 32.0]),
        mf.Manifold.cylinder(34.0, 1.5, 1.5, circular_segments=16).translate([510.0, 0.0, 34.0]),
        mf.Manifold.cylinder(52.0, 1.5, 1.5, circular_segments=16).translate([846.0, 0.0, 12.0]),
    ])

    return {
        "sapphire": sapphire_m,
        "pearl_white": pearl_white_m,
        "indigo_core": indigo_core_m,
        "silk_gold": silk_gold_m,
        "pastel_wing": pastel_wing_m,
        "ice_blue": ice_blue_barrel_m,
        "trans_cyan": trans_cyan_m,
        "floating_shards": floating_shards_m,
        "riser_pins": riser_pins_m,
    }


def render_v2_full_showcase(
    parts: Dict[str, mf.Manifold],
    out_color_sheet: Path,
    out_clay_sheet: Path,
    title: str = "MW_305 V2 Pure Analytical 3D Swept-Spline Rifle",
    samples: int = 40,
) -> None:
    """
    Render BOTH:
      1. A gorgeous 4-panel Full-Color Assembled Studio Showcase (Side Elevation, 3/4 Hero,
         Receiver/Star/Wing Macro, Stock/Buttplate & Muzzle Macro)
      2. A 4-panel Honest Monochrome Matte-Clay Studio Audit (for zero-trick sculptural judging!)
    """
    out_color_sheet.parent.mkdir(parents=True, exist_ok=True)
    out_clay_sheet.parent.mkdir(parents=True, exist_ok=True)

    # Center entire assembled rifle horizontally around X=0 for clean camera targeting
    all_main = batch_union([v for k, v in parts.items() if k not in ("floating_shards", "riser_pins")])
    bb = all_main.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cz = 0.5 * (bb[2] + bb[5])

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        stl_map: Dict[str, str] = {}
        for name, man in parts.items():
            p = td_p / f"{name}.stl"
            m_c = man.translate([-cx, 0.0, -cz])
            export_binary_stl_from_manifold(m_c, p, keep_largest_island=False, max_tris=220_000)
            stl_map[name] = str(p)

        outs = {
            "c_side": str(td_p / "c_side.png"),
            "c_hero": str(td_p / "c_hero.png"),
            "c_macro": str(td_p / "c_macro.png"),
            "c_stock_muzzle": str(td_p / "c_stock_muzzle.png"),
            "m_side": str(td_p / "m_side.png"),
            "m_hero": str(td_p / "m_hero.png"),
            "m_macro": str(td_p / "m_macro.png"),
            "m_top": str(td_p / "m_top.png"),
        }

        bpy_script = td_p / "render_v2.py"
        bpy_script.write_text(
            f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type != 'CPU')
except Exception:
    scene.cycles.device = 'CPU'
scene.cycles.samples = {int(samples)}
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.042, 0.050, 0.072, 1.0)
bg.inputs[1].default_value = 0.70

color_mats = {{
    'pearl_white':     ((0.93, 0.95, 0.99, 1.0), 0.08, 0.22, 0.0),
    'silk_gold':       ((0.88, 0.70, 0.36, 1.0), 0.88, 0.20, 0.0),
    'indigo_core':     ((0.06, 0.09, 0.32, 1.0), 0.25, 0.28, 0.0),
    'ice_blue':        ((0.24, 0.68, 0.98, 1.0), 0.35, 0.18, 0.0),
    'pastel_wing':     ((0.95, 0.82, 0.92, 1.0), 0.15, 0.24, 0.0),
    'trans_cyan':      ((0.28, 0.92, 1.00, 1.0), 0.10, 0.08, 0.75),
    'floating_shards': ((0.28, 0.92, 1.00, 1.0), 0.10, 0.08, 0.55),
    'sapphire':        ((0.12, 0.36, 0.94, 1.0), 0.18, 0.10, 0.18),
    'riser_pins':      ((0.80, 0.90, 0.98, 1.0), 0.00, 0.05, 0.0),
}}

flat_sharp = {{'sapphire', 'trans_cyan', 'floating_shards', 'silk_gold'}}

stl_map = {stl_map!r}
objs = {{}}
mats_color_obj = {{}}
for name, fp in stl_map.items():
    bpy.ops.wm.stl_import(filepath=fp)
    o = bpy.context.active_object
    o.name = name
    use_sm = (name not in flat_sharp)
    for p in o.data.polygons:
        p.use_smooth = use_sm
    m = bpy.data.materials.new(name + '_col')
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    col, met, rough, em = color_mats[name]
    bsdf.inputs['Base Color'].default_value = col
    bsdf.inputs['Metallic'].default_value = met
    bsdf.inputs['Roughness'].default_value = rough
    if em > 0:
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = em
    if name == 'riser_pins':
        bsdf.inputs['Alpha'].default_value = 0.28
    o.data.materials.append(m)
    objs[name] = o
    mats_color_obj[name] = m

# Clay material for honest monochrome clay audit
clay_mat = bpy.data.materials.new('HonestClay')
clay_mat.use_nodes = True
cb = clay_mat.node_tree.nodes['Principled BSDF']
cb.inputs['Base Color'].default_value = (0.74, 0.75, 0.78, 1.0)
cb.inputs['Metallic'].default_value = 0.0
cb.inputs['Roughness'].default_value = 0.56

# Studio 3-point lighting
def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()

add_area('Key', (-240, -1100, 720), (0, 0, 0), 340000, 620)
add_area('Fill', (620, -950, -240), (0, 0, 0), 140000, 750)
add_area('Rim', (0, 900, 620), (0, 0, 0), 260000, 720)

cam_d = bpy.data.cameras.new('Cam')
cam_d.clip_start = 1.0
cam_d.clip_end = 12000.0
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def look_at(target, loc):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()

outs = {outs!r}

# --- PART 1: FULL-COLOR ASSEMBLED SHOWCASE ---
# 1. Orthographic Side Elevation
scene.render.resolution_x = 1600
scene.render.resolution_y = 640
cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 12), (0, -2000, 12))
scene.render.filepath = outs['c_side']
bpy.ops.render.render(write_still=True)

# 2. Dramatic 3/4 Perspective Hero
cam_d.type = 'PERSP'
cam_d.lens = 58.0
look_at((-20, 0, -5), (-520, -1480, 260))
scene.render.filepath = outs['c_hero']
bpy.ops.render.render(write_still=True)

# 3. Tight Close-Up Macro on Stock + Gold Halo + Cyan Star + Pastel Wing + Forend
cam_d.lens = 75.0
look_at((-200, 0, -20), (-340, -820, 115))
scene.render.filepath = outs['c_macro']
bpy.ops.render.render(write_still=True)

# 4. Rear 3/4 Showcase (Buttplate + Grip + Wing Depth + Barrel)
cam_d.lens = 62.0
look_at((-160, 0, -15), (-820, -1080, 220))
scene.render.filepath = outs['c_stock_muzzle']
bpy.ops.render.render(write_still=True)

# --- PART 2: HONEST MONOCHROME MATTE-CLAY AUDIT ---
bg.inputs[0].default_value = (0.76, 0.77, 0.79, 1.0)
bg.inputs[1].default_value = 0.85
for name, o in objs.items():
    if name in ('floating_shards', 'riser_pins'):
        o.hide_render = True
    else:
        o.data.materials[0] = clay_mat

cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 0), (0, -2000, 0))
scene.render.filepath = outs['m_side']
bpy.ops.render.render(write_still=True)

cam_d.type = 'PERSP'
cam_d.lens = 58.0
look_at((-20, 0, -5), (-520, -1480, 260))
scene.render.filepath = outs['m_hero']
bpy.ops.render.render(write_still=True)

cam_d.lens = 75.0
look_at((-200, 0, -20), (-340, -820, 115))
scene.render.filepath = outs['m_macro']
bpy.ops.render.render(write_still=True)

cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1440.0
look_at((0, 0, 0), (0, -450, 1800))
scene.render.filepath = outs['m_top']
bpy.ops.render.render(write_still=True)
""",
            encoding="utf-8",
        )

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(bpy_script)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        compose_grid_sheet(
            [
                ("1. FULL ASSEMBLED SIDE ELEVATION (True Color Layers)", open_rgb(Path(outs["c_side"]))),
                ("2. 3/4 ASSEMBLED HERO (Pearl, Gold, Indigo, Ice Blue & Wing)", open_rgb(Path(outs["c_hero"]))),
                ("3. RECEIVER, STAR, GOLD HALO & 3D FEATHER WING MACRO", open_rgb(Path(outs["c_macro"]))),
                ("4. REAR 3/4 STOCK, FACETED SAPPHIRE HEEL & WING DEPTH", open_rgb(Path(outs["c_stock_muzzle"]))),
            ],
            out_color_sheet,
            cols=2,
            tile_size=(960, 420),
            title=title + " — FULL-COLOR ASSEMBLED SHOWCASE",
        )
        compose_grid_sheet(
            [
                ("1. SIDE ELEVATION 0° CLAY", open_rgb(Path(outs["m_side"]))),
                ("2. 3/4 RAKING HERO CLAY", open_rgb(Path(outs["m_hero"]))),
                ("3. RECEIVER, STAR & 3D FEATHER WING MACRO", open_rgb(Path(outs["m_macro"]))),
                ("4. TOP/EDGE THICKNESS & BARREL PROFILE", open_rgb(Path(outs["m_top"]))),
            ],
            out_clay_sheet,
            cols=2,
            tile_size=(960, 420),
            title=title + " — HONEST MATTE CLAY AUDIT",
        )


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_305_Caitlyn_Rifle_AutoLab"
    rdir = session_dir / "01_Rounds" / "V2_R01"
    rdir.mkdir(parents=True, exist_ok=True)
    mw_turn_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle" / "01_4Pose_Turnarounds"
    mw_turn_dir.mkdir(parents=True, exist_ok=True)

    print("=== Building MW_305 V2_R01 Pure Analytical 3D Swept-Spline Rifle ===")
    parts = build_analytical_rifle_v2()

    # Combine unified main body (excluding floating shards & riser pins) in VERTICAL AutoLab orientation
    # Map horizontal (X_h, Y_h, Z_h) -> vertical AutoLab (x_v=-Z_h, y_v=Y_h, z_v=X_h)
    main_horiz = batch_union([v for k, v in parts.items() if k not in ("floating_shards", "riser_pins")])
    main_vert = main_horiz.rotate([0.0, -90.0, 0.0])
    bb = main_vert.bounding_box()
    main_vert = main_vert.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    vert_stl = rdir / "MW_305_Rifle_V2_R01.stl"
    export_binary_stl_from_manifold(main_vert, vert_stl, keep_largest_island=True, max_tris=380_000)
    qa = audit_prop_stl(vert_stl)
    print(f"V2_R01 Built in {time.time() - t0:.1f}s | QA:", json.dumps(qa, indent=2))

    # Render Full-Color Assembled Showcase + Honest Matte-Clay Audit!
    color_sheet = rdir / "MW_305_V2_R01_Assembled_Color_Showcase.jpg"
    clay_sheet = rdir / "MW_305_V2_R01_HorizAudit_2x2.jpg"
    print("=== Rendering Full-Color Assembled Showcase & Matte-Clay Audit ===")
    render_v2_full_showcase(parts, color_sheet, clay_sheet, title="MW_305 V2_R01 Pure Analytical CAD", samples=36)

    # Also compute exact Silhouette CV Diff against our locked blueprint!
    from cosplaydad.labs.autolab.vision_diff import compare_stl_to_concept
    concept_vert = session_dir / "00_MW305_Concept_Vertical_MainBody.png"
    diff_sil = rdir / "V2_R01_diff_sil.jpg"
    sil = compare_stl_to_concept(vert_stl, concept_vert, out_diff_img=diff_sil, title="MW_305 V2_R01 — Silhouette Diff")
    print(f"V2_R01 Sil-IoU={sil['silhouette_iou']:.1f}% | Outer-IoU={sil['outer_envelope_iou']:.1f}% | Void={sil['void_match_score']:.1f}% | Chamfer={sil['chamfer_dist_pct']:.2f}%")
    print("Color Showcase:", color_sheet)
    print("Clay Audit    :", clay_sheet)
    print("Sil Diff      :", diff_sil)


if __name__ == "__main__":
    main()
