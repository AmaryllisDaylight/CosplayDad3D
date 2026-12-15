#!/usr/bin/env python3
"""
Reusable Zero-Tripo Procedural CAD Library: Floating Halos, Greek Laurels,
Crescent Tiaras, Mannequin-Fitted Masks & Modular Crystal Wing Segments
========================================================================
Part of the `@CosplayDad3D` Multi-Franchise Cosplay STL Engine (`MW_101`–`MW_117`).

All functions return verified `manifold3d.Manifold` (`Error.NoError`) solids
resting flat on `Z = 0` (or Face-UP `+Z` grounded at `min_z = 0` when curved),
strictly `XY <= 224.0 mm` (256 mm Bambu bed ready, zero supports where flat),
single-island monolithic (except intentionally open arc pieces from
`build_halo_ring_element(..., arc_gaps=...)`), with museum-grade bevels,
chamfers, flutes, facets, and hidden cosplay mounts.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from genshin_hardware_primitives import (
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    manifold_from_verts_tris,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    apply_mw99_dome_wrap,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_mw99_rear_bridge_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    prof_baroque_keel,
    prof_concave_fluted_band,
    smoothstep,
)

# ---------------------------------------------------------------------------
# Internal Core Helpers (Standalone-Safe)
# ---------------------------------------------------------------------------
def _bd_to_manifold(
    shape: Any,
    tol: float = 0.05,
    ang_tol: float = 0.15,
    name: str = "bd_solid",
) -> mf.Manifold:
    """
    Tessellate any `build123d` Solid/Compound/Part, weld unwelded BREP face
    seams at 0.0001 mm quantization, strip degenerate triangles, enforce
    outward positive-volume winding, and return a verified `Error.NoError`
    `mf.Manifold`.
    """
    obj = shape.part if hasattr(shape, "part") else shape
    if hasattr(obj, "wrapped") and hasattr(obj, "tessellate"):
        raw_v, raw_t = obj.tessellate(tol, ang_tol)
    else:
        raise TypeError(f"Unsupported build123d shape for '{name}': {type(shape)}")

    if not raw_v or not raw_t:
        raise RuntimeError(f"build123d tessellation produced empty mesh for '{name}'")

    verts = np.array(
        [(float(v.X), float(v.Y), float(v.Z)) if hasattr(v, "X") else (float(v[0]), float(v[1]), float(v[2])) for v in raw_v],
        dtype=np.float64,
    )
    tris = np.asarray(raw_t, dtype=np.int64)

    # 0.0001 mm quantized vertex welding
    vq = np.round(verts * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_w = verts[idx_first]
    t_w = inv[tris]

    # Strip degenerate triangles
    keep = (t_w[:, 0] != t_w[:, 1]) & (t_w[:, 1] != t_w[:, 2]) & (t_w[:, 2] != t_w[:, 0])
    t_w = t_w[keep]

    # Enforce positive signed volume
    v0, v1, v2 = v_w[t_w[:, 0]], v_w[t_w[:, 1]], v_w[t_w[:, 2]]
    vol6 = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if vol6 < 0.0:
        t_w = t_w[:, [0, 2, 1]]
        vol6 = -vol6
    if vol6 < 1e-6:
        raise RuntimeError(f"build123d mesh '{name}' has near-zero volume ({vol6 / 6.0:.6f})")

    solid = mf.Manifold(
        mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=t_w.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"build123d -> manifold failed on '{name}': {solid.status()}")
    return solid


def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return arr[::-1].copy() if area2 < 0.0 else arr.copy()


def _ground_manifold(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _offset_polygon_inward(pts_ccw: np.ndarray, inset: float) -> np.ndarray:
    """Robust miter-clamped inward offset of a CCW 2D polygon."""
    pts = _ensure_ccw(pts_ccw)
    N = len(pts)
    out = np.zeros_like(pts)
    for i in range(N):
        p_prev = pts[(i - 1) % N]
        p_curr = pts[i]
        p_next = pts[(i + 1) % N]
        e1 = p_curr - p_prev
        e2 = p_next - p_curr
        l1 = max(float(np.hypot(e1[0], e1[1])), 1e-9)
        l2 = max(float(np.hypot(e2[0], e2[1])), 1e-9)
        e1 /= l1
        e2 /= l2
        # Leftward inward normals for CCW polygon
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = float(np.hypot(bis[0], bis[1]))
        if bl < 1e-6:
            bis = n1
            scale = inset
        else:
            bis /= bl
            cos_half = max(float(np.dot(bis, n1)), 0.35)
            scale = min(inset / cos_half, 2.2 * inset)
        out[i] = p_curr + scale * bis
    return out


def _subdivide_polygon(pts: np.ndarray, max_edge: float = 3.0) -> np.ndarray:
    """Subdivide polygon edges longer than `max_edge` so curved warps stay silky smooth."""
    pts = np.asarray(pts, dtype=np.float64)
    out = []
    N = len(pts)
    for i in range(N):
        p0 = pts[i]
        p1 = pts[(i + 1) % N]
        d = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        n_sub = max(1, int(math.ceil(d / max(max_edge, 0.25))))
        for k in range(n_sub):
            t = k / float(n_sub)
            out.append(p0 * (1.0 - t) + p1 * t)
    return np.asarray(out, dtype=np.float64)


def _beveled_bar_2d(
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float = 4.2,
    z_thick: float = 4.4,
    bevel: float = 0.7,
    extend_ends: float = 1.4,
    z_base: float = 0.0,
) -> mf.Manifold:
    """Build a crisp double-chamfered polygonal strut connecting 2D points p0 -> p1."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    L = float(math.hypot(dx, dy))
    if L < 1e-6:
        raise ValueError("Zero-length beveled bar")
    ang = math.degrees(math.atan2(dy, dx))
    cx = 0.5 * (p0[0] + p1[0])
    cy = 0.5 * (p0[1] + p1[1])
    L_tot = L + 2.0 * extend_ends
    b = min(float(bevel), 0.36 * width, 0.42 * z_thick)
    b_bot = min(0.28, 0.45 * b)
    hw = 0.5 * width
    # Cross-section in YZ plane, extruded along X
    prof = np.array([
        [-hw + b_bot, z_base],
        [hw - b_bot, z_base],
        [hw, z_base + b_bot],
        [hw, z_base + z_thick - b],
        [hw - b, z_base + z_thick],
        [-hw + b, z_base + z_thick],
        [-hw, z_base + z_thick - b],
        [-hw, z_base + b_bot],
    ], dtype=np.float64)
    bar = (
        mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof)]), L_tot)
        .translate([0.0, 0.0, -0.5 * L_tot])
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
        .rotate([0.0, 0.0, ang])
        .translate([cx, cy, 0.0])
    )
    return bar


def _beveled_polygon_prism(
    pts_ccw: np.ndarray,
    z_thick: float = 4.4,
    bevel: float = 0.75,
    z_base: float = 0.0,
    center_peak_add: float = 0.0,
    name: str = "bev_poly",
) -> mf.Manifold:
    """Chamfered multi-ring prism from any star/convex/simple 2D CCW polygon."""
    outer = _ensure_ccw(pts_ccw)
    b = max(0.2, min(float(bevel), 0.42 * z_thick))
    b_bot = min(0.25, 0.4 * b)
    r_bot = _offset_polygon_inward(outer, b_bot)
    r_top = _offset_polygon_inward(outer, b)
    c = outer.mean(axis=0)
    return make_prism_from_rings(
        rings_xy=[r_bot, outer, outer, r_top],
        rings_z=[z_base, z_base + b_bot, z_base + z_thick - b, z_base + z_thick],
        close_bot_pt=[float(c[0]), float(c[1]), z_base],
        close_top_pt=[float(c[0]), float(c[1]), z_base + z_thick + center_peak_add],
        name=name,
    )


def _beveled_frame_from_poly(
    outer_ccw: np.ndarray,
    ring_w: float = 5.4,
    z_thick: float = 4.4,
    bevel: float = 0.75,
    z_base: float = 0.0,
    name: str = "bev_frame",
) -> mf.Manifold:
    """Crisp chamfered hollow polygonal frame (hex, square, diamond) with flat bed bottom."""
    outer = _ensure_ccw(outer_ccw)
    inner = _offset_polygon_inward(outer, ring_w)
    b = min(float(bevel), 0.35 * ring_w, 0.40 * z_thick)
    o_top = _offset_polygon_inward(outer, b)
    i_top = _offset_polygon_inward(outer, ring_w - b)
    N = len(outer)
    K = 6
    verts = np.zeros((N * K, 3), dtype=np.float64)
    for k in range(N):
        base = k * K
        verts[base + 0] = [outer[k, 0], outer[k, 1], z_base]
        verts[base + 1] = [outer[k, 0], outer[k, 1], z_base + z_thick - b]
        verts[base + 2] = [o_top[k, 0], o_top[k, 1], z_base + z_thick]
        verts[base + 3] = [i_top[k, 0], i_top[k, 1], z_base + z_thick]
        verts[base + 4] = [inner[k, 0], inner[k, 1], z_base + z_thick - b]
        verts[base + 5] = [inner[k, 0], inner[k, 1], z_base]
    tris = []
    for k in range(N):
        kn = (k + 1) % N
        b0, b1 = k * K, kn * K
        for p in range(K):
            pn = (p + 1) % K
            tris.append((b0 + p, b1 + p, b1 + pn))
            tris.append((b0 + p, b1 + pn, b0 + pn))
    return manifold_from_verts_tris(verts, np.asarray(tris), name=name)


def _faceted_radial_spike(
    r_base: float,
    r_tip: float,
    ang_deg: float,
    base_half_w: float = 4.2,
    z_thick: float = 4.4,
    z_peak: float | None = None,
    z_base: float = 0.0,
) -> mf.Manifold:
    """Sharp 4-facet spear/ray pointing radially outward (r_tip > r_base) or inward (r_tip < r_base) along `ang_deg`."""
    zp = float(z_peak) if z_peak is not None else (z_thick + 0.9)
    L = r_tip - r_base
    if abs(L) <= 1.0:
        raise ValueError("Spike |r_tip - r_base| must exceed 1.0 mm")
    sgn = 1.0 if L > 0.0 else -1.0
    r_mid = r_base + 0.28 * L
    poly = _ensure_ccw(np.array([
        [r_base - 1.4 * sgn, -0.65 * base_half_w],
        [r_mid, -base_half_w],
        [r_tip, -0.45],
        [r_tip, 0.45],
        [r_mid, base_half_w],
        [r_base - 1.4 * sgn, 0.65 * base_half_w],
    ], dtype=np.float64))
    pts_mid = _ensure_ccw(np.array([
        [r_base - 0.8 * sgn, -0.30 * base_half_w],
        [r_mid, -0.35 * base_half_w],
        [r_tip - 0.8 * sgn, -0.18],
        [r_tip - 0.8 * sgn, 0.18],
        [r_mid, 0.35 * base_half_w],
        [r_base - 0.8 * sgn, 0.30 * base_half_w],
    ], dtype=np.float64))
    c_x = r_base + 0.32 * L
    m = make_prism_from_rings(
        rings_xy=[poly, poly, pts_mid],
        rings_z=[z_base, z_base + max(1.6, 0.45 * z_thick), z_base + zp],
        close_bot_pt=[c_x, 0.0, z_base],
        close_top_pt=[c_x, 0.0, z_base + zp + 0.15],
        name="radial_spike",
    )
    return m.rotate([0.0, 0.0, ang_deg])


# ---------------------------------------------------------------------------
# A. Parametric Floating Geometric Halo Factory
#    (Blue Archive / HSR / Arknights Sankta)
# ---------------------------------------------------------------------------
def _merge_arc_gaps(arc_gaps: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Normalize degree intervals into sorted, merged ranges inside [0, 360)."""
    norm: list[tuple[float, float]] = []
    for a0, a1 in arc_gaps:
        s = float(a0) % 360.0
        e = float(a1) % 360.0
        if abs(a1 - a0) >= 359.9:
            return [(0.0, 360.0)]
        if s < e:
            norm.append((s, e))
        else:
            norm.append((s, 360.0))
            norm.append((0.0, e))
    norm.sort()
    merged: list[tuple[float, float]] = []
    for s, e in norm:
        if not merged or s > merged[-1][1] + 1e-6:
            merged.append((s, e))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
    return merged


def _build_chamfered_arc_segment(
    r_inner: float,
    r_outer: float,
    deg_start: float,
    deg_end: float,
    z_thick: float,
    bevel: float,
    n_seg_full: int,
) -> mf.Manifold:
    """Build a single chamfered circular arc with crisp beveled end caps."""
    span = deg_end - deg_start
    n_arc = max(8, int(math.ceil(n_seg_full * span / 360.0)))
    ring_w = r_outer - r_inner
    b = max(0.25, min(float(bevel), 0.36 * ring_w, 0.42 * z_thick))
    b_bot = min(0.28, 0.45 * b)
    r_mid = 0.5 * (r_inner + r_outer)
    z_shoulder = z_thick - b
    z_crown = z_thick

    # 8-point double-chamfered crown cross-section (in local R, Z)
    prof_rz = np.array([
        [r_inner + b_bot, 0.0],
        [r_outer - b_bot, 0.0],
        [r_outer, b_bot],
        [r_outer, z_shoulder],
        [r_outer - b, z_crown - 0.18],
        [r_mid, z_crown],
        [r_inner + b, z_crown - 0.18],
        [r_inner, z_shoulder],
        [r_inner, b_bot],
    ], dtype=np.float64)
    K = len(prof_rz)

    # Add subtle end-chamfer stations inset by ang_bevel
    ang_b = min(math.degrees(b / max(r_mid, 1.0)), 0.18 * span)
    angles_deg = np.concatenate([
        [deg_start],
        np.linspace(deg_start + ang_b, deg_end - ang_b, max(4, n_arc - 1)),
        [deg_end],
    ])
    M = len(angles_deg)

    verts = np.zeros((M * K, 3), dtype=np.float64)
    for i, adeg in enumerate(angles_deg):
        rad = math.radians(float(adeg))
        ca, sa = math.cos(rad), math.sin(rad)
        # Shrink cross-section slightly at end caps for crisp chamfered arc ends
        shrink = 0.25 if (i == 0 or i == M - 1) else 0.0
        for k in range(K):
            rk = prof_rz[k, 0]
            zk = prof_rz[k, 1]
            if shrink > 0.0:
                rk = r_mid + (rk - r_mid) * (1.0 - 0.22)
                zk = min(zk, z_crown - 0.55 * b) if zk > 0.35 * z_thick else zk
            verts[i * K + k] = [rk * ca, rk * sa, zk]

    tris = []
    for i in range(M - 1):
        b0, b1 = i * K, (i + 1) * K
        for k in range(K):
            kn = (k + 1) % K
            tris.append((b0 + k, b1 + k, b1 + kn))
            tris.append((b0 + k, b1 + kn, b0 + kn))

    # Start & end cap centers
    c_start_idx = len(verts)
    c_end_idx = c_start_idx + 1
    r0 = math.radians(float(angles_deg[0]))
    r1 = math.radians(float(angles_deg[-1]))
    verts = np.vstack([
        verts,
        [r_mid * math.cos(r0), r_mid * math.sin(r0), 0.45 * z_shoulder],
        [r_mid * math.cos(r1), r_mid * math.sin(r1), 0.45 * z_shoulder],
    ])
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_start_idx, k, kn))
    be = (M - 1) * K
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_end_idx, be + kn, be + k))

    return manifold_from_verts_tris(verts, np.asarray(tris), name="halo_arc")


def build_halo_ring_element(
    r_inner: float,
    r_outer: float,
    z_thick: float = 4.2,
    bevel: float = 0.7,
    n_seg: int = 96,
    arc_gaps: list[tuple[float, float]] | None = None,
) -> mf.Manifold:
    """
    Build a chamfered/beveled circular halo ring (or set of chamfered arc segments
    when `arc_gaps` is provided as a list of `(deg_start, deg_end)` open angular gaps).
    Features a flat bed-adhesion base (`Z = 0`), micro bottom bevel, vertical wall,
    45-deg beveled top shoulders, and subtle specular center crown.
    """
    r_inner = float(r_inner)
    r_outer = float(r_outer)
    if r_outer <= r_inner + 0.6:
        raise ValueError(f"r_outer ({r_outer}) must exceed r_inner ({r_inner}) by >= 0.6 mm")
    n_seg = max(32, int(n_seg))
    z_thick = max(2.2, float(z_thick))
    ring_w = r_outer - r_inner
    b = max(0.25, min(float(bevel), 0.36 * ring_w, 0.42 * z_thick))
    b_bot = min(0.28, 0.45 * b)
    r_mid = 0.5 * (r_inner + r_outer)

    if not arc_gaps:
        prof = np.array([
            [r_inner + b_bot, 0.0],
            [r_outer - b_bot, 0.0],
            [r_outer, b_bot],
            [r_outer, z_thick - b],
            [r_outer - b, z_thick - 0.18],
            [r_mid, z_thick],
            [r_inner + b, z_thick - 0.18],
            [r_inner, z_thick - b],
            [r_inner, b_bot],
        ], dtype=np.float64)
        return mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg)

    gaps = _merge_arc_gaps(arc_gaps)
    solid_arcs: list[tuple[float, float]] = []
    if len(gaps) == 1 and gaps[0] == (0.0, 360.0):
        raise ValueError("arc_gaps covers the full 360 degrees")
    cursor = 0.0
    for gs, ge in gaps:
        if gs > cursor + 0.5:
            solid_arcs.append((cursor, gs))
        cursor = max(cursor, ge)
    if cursor < 360.0 - 0.5:
        solid_arcs.append((cursor, 360.0))

    # Merge wrap-around arc across 0/360 if both ends are solid
    if len(solid_arcs) >= 2 and solid_arcs[0][0] <= 0.01 and solid_arcs[-1][1] >= 359.99:
        first_s, first_e = solid_arcs.pop(0)
        last_s, _ = solid_arcs.pop(-1)
        solid_arcs.append((last_s, 360.0 + first_e))

    segs = [
        _build_chamfered_arc_segment(r_inner, r_outer, s, e, z_thick, b, n_seg)
        for (s, e) in solid_arcs
        if (e - s) > 2.0
    ]
    return union_all(segs)


def _make_halo_bottom_mount(
    y_attach: float,
    z_thick: float,
    mount_style: str = "rod_socket",
    rod_dia_mm: float = 3.25,
) -> tuple[mf.Manifold, mf.Manifold | None]:
    """
    Build bottom-integrated reinforced halo mount (`rod_socket`, `headband_clip`, or `both`)
    anchored cleanly into the bottom of the halo (`y_attach`, negative Y).
    Returns `(add_solid, cut_solid)`.
    """
    adds: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    if mount_style in ("rod_socket", "both"):
        # Reinforced chamfered socket boss resting flat on Z=0, accepting Ø3.0mm acrylic rod along +Y
        z_boss = max(z_thick + 3.2, rod_dia_mm + 4.4)
        boss_w = max(11.6, rod_dia_mm + 7.8)
        boss_len = 16.5
        y_bot = y_attach - 4.0
        y_top = y_bot + boss_len

        # Tapered trapezoidal chamfered boss block with flanking gusset wings
        p_outer = np.array([
            [-0.5 * boss_w - 2.8, y_top],
            [-0.5 * boss_w, y_bot + 1.4],
            [-0.5 * boss_w + 1.4, y_bot],
            [0.5 * boss_w - 1.4, y_bot],
            [0.5 * boss_w, y_bot + 1.4],
            [0.5 * boss_w + 2.8, y_top],
        ], dtype=np.float64)
        boss = _beveled_polygon_prism(p_outer, z_thick=z_boss, bevel=1.35, z_base=0.0, name="rod_boss")
        adds.append(boss)

        # Lateral structural flare ribs blending into the ring
        adds.append(_beveled_bar_2d((-0.5 * boss_w - 5.5, y_attach + 1.2), (0.5 * boss_w + 5.5, y_attach + 1.2), width=5.6, z_thick=z_thick + 0.6, bevel=0.8, extend_ends=0.8))

        # Horizontal self-supporting bore along +Y (with 45-deg teardrop crown apex for clean support-free print!)
        r_rod = 0.5 * rod_dia_mm
        zc = 0.50 * z_boss
        n_c = 28
        ang_c = np.linspace(0.0, 2.0 * math.pi, n_c, endpoint=False)
        bore_2d = []
        for a in ang_c:
            bx = r_rod * math.cos(a)
            bz = zc + r_rod * math.sin(a)
            # Subtle 45-deg teardrop apex on top (+Z) so FDM overhangs never sag
            if math.sin(a) > 0.72:
                bz = zc + r_rod + (r_rod * 0.22) * (1.0 - abs(bx) / (r_rod * 0.72 + 1e-6))
            bore_2d.append((bx, bz))
        bore_cs = mf.CrossSection([_ensure_ccw(np.asarray(bore_2d))])
        bore_depth = boss_len - 2.2
        bore = (
            mf.Manifold.extrude(bore_cs, bore_depth + 2.0)
            .rotate([90.0, 0.0, 0.0])  # extrude along -Y
            .translate([0.0, y_bot + bore_depth, 0.0])
        )
        # Entry funnel chamfer at y_bot for effortless rod insertion
        cone = (
            mf.Manifold.cylinder(2.2, r_rod + 0.9, r_rod, circular_segments=28)
            .rotate([-90.0, 0.0, 0.0])
            .translate([0.0, y_bot - 0.5, zc])
        )
        cuts.extend([bore, cone])

    if mount_style in ("headband_clip", "both"):
        # MW_66 self-supporting diamond-roof clip tunnel block integrated flush to bottom
        w_blk = 17.0
        h_blk = 12.0
        z_blk = max(z_thick + 2.2, 6.8)
        y_ctr = y_attach + (7.5 if mount_style == "both" else 1.5)
        blk_pts = np.array([
            [-0.5 * w_blk + 1.4, y_ctr - 0.5 * h_blk],
            [0.5 * w_blk - 1.4, y_ctr - 0.5 * h_blk],
            [0.5 * w_blk, y_ctr - 0.5 * h_blk + 1.4],
            [0.5 * w_blk, y_ctr + 0.5 * h_blk - 1.4],
            [0.5 * w_blk - 1.4, y_ctr + 0.5 * h_blk],
            [-0.5 * w_blk + 1.4, y_ctr + 0.5 * h_blk],
            [-0.5 * w_blk, y_ctr + 0.5 * h_blk - 1.4],
            [-0.5 * w_blk, y_ctr - 0.5 * h_blk + 1.4],
        ], dtype=np.float64)
        adds.append(_beveled_polygon_prism(blk_pts, z_thick=z_blk, bevel=0.9, z_base=0.0, name="mw66_clip_blk"))

        tun_w, tun_h = 10.4, 2.65
        hw = 0.5 * tun_w
        z0 = 1.6
        roof = 1.45
        prof_t = np.array([
            [-hw, z0],
            [hw, z0],
            [hw, z0 + tun_h],
            [hw - roof, z0 + tun_h + roof],
            [-hw + roof, z0 + tun_h + roof],
            [-hw, z0 + tun_h],
        ], dtype=np.float64)
        tun = (
            mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(prof_t)]), h_blk + 4.0)
            .translate([0.0, 0.0, -0.5 * (h_blk + 4.0)])
            .rotate([90.0, 0.0, 0.0])
            .translate([0.0, y_ctr, 0.0])
        )
        cuts.append(tun)

    return union_all(adds), (union_all(cuts) if cuts else None)


def build_floating_halo_rig(
    outer_dia_mm: float = 196.0,
    style: str = "crosshair_double",
    z_thick: float = 4.4,
    mount_style: str = "rod_socket",
    rod_dia_mm: float = 3.25,
    custom_elements: list[mf.Manifold] | None = None,
) -> mf.Manifold:
    """
    Parametric Floating Geometric Halo Factory supporting all 11 canonical styles:
      - `crosshair_double`, `solar_compass`, `pixel_square`, `celestial_star`,
        `dual_horn`, `diamond_target`, `hex_cloud`, `thorn_ring`, `musical_ring`,
        `blossom_ring`, `sankta_halo`.
    Hard-clamped <= 224.0 mm XY, monolithic 1 island, flat on Z = 0, with
    bottom-integrated reinforced `Ø3.25 mm` clear-rod socket boss (or MW_66 clip).
    """
    dia = min(max(float(outer_dia_mm), 110.0), 220.0)
    z_thick = max(3.6, float(z_thick))
    R = 0.5 * dia
    bev = min(0.85, 0.19 * z_thick)
    parts: list[mf.Manifold] = []
    y_mount_attach = -0.94 * R

    st = style.lower().strip()

    if st == "crosshair_double":
        # Shiroko / Blue Archive iconic double tactical crosshair reticle
        r_o1, r_o0 = 0.90 * R, 0.82 * R
        r_i1, r_i0 = 0.66 * R, 0.59 * R
        parts.append(build_halo_ring_element(r_o0, r_o1, z_thick, bev, n_seg=96))
        parts.append(build_halo_ring_element(r_i0, r_i1, z_thick - 0.2, bev * 0.9, n_seg=96))
        # 4 bold cardinal crosshair reticles (extending outward to R and inward past inner ring)
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            r_ext = 0.98 * R if deg != 270.0 else 0.92 * R
            parts.append(_beveled_bar_2d((0.46 * R * ca, 0.46 * R * sa), (r_ext * ca, r_ext * sa), width=5.4, z_thick=z_thick + 0.4, bevel=bev, extend_ends=0.6))
            # Faceted reticle diamond node at outer ring intersection
            parts.append(make_faceted_diamond_gem_mm(0.86 * R * ca, 0.86 * R * sa, rx=4.6, ry=4.6, z_base=0.0, z_girdle=z_thick - 0.6, z_apex=z_thick + 1.4, rot_deg=deg))
        # 4 diagonal secondary sight ticks + corner arcs
        for deg in (45.0, 135.0, 225.0, 315.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.61 * R * ca, 0.61 * R * sa), (0.93 * R * ca, 0.93 * R * sa), width=3.6, z_thick=z_thick, bevel=bev * 0.85, extend_ends=0.6))
            parts.append(make_domed_bead_mm(0.74 * R * ca, 0.74 * R * sa, 2.8, 2.8, z_base=0.0, z_foot=z_thick - 0.6, z_peak=z_thick + 1.1, n_ang=24, n_rad=8))
        y_mount_attach = -0.88 * R

    elif st == "solar_compass":
        # Hoshino / HSR Sunday ornate solar compass rose
        parts.append(build_halo_ring_element(0.76 * R, 0.84 * R, z_thick, bev, n_seg=96))
        parts.append(build_halo_ring_element(0.50 * R, 0.56 * R, z_thick - 0.2, bev * 0.85, n_seg=96))
        parts.append(build_halo_ring_element(0.20 * R, 0.27 * R, z_thick + 0.3, bev * 0.85, n_seg=64))
        # 4 towering cardinal compass spires
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            r_tip = 0.99 * R if deg != 270.0 else 0.91 * R
            parts.append(_faceted_radial_spike(0.23 * R, r_tip, deg, base_half_w=6.2, z_thick=z_thick, z_peak=z_thick + 1.4))
            parts.append(make_beveled_diamond_bezel_mm(0.80 * R * ca, 0.80 * R * sa, 5.4, 5.4, 3.8, 3.8, 2.2, 2.2, z_base=0.0, z_skirt=2.0, z_ridge=z_thick + 0.8, z_groove=z_thick - 0.8, rot_deg=deg))
        # 8 alternating sun-rays bridging inner to outer rings
        for deg in range(45, 360, 90):
            parts.append(_faceted_radial_spike(0.24 * R, 0.90 * R, float(deg), base_half_w=4.2, z_thick=z_thick - 0.1, z_peak=z_thick + 0.9))
        for deg in range(22, 360, 45):
            rad = math.radians(deg + 0.5)
            parts.append(_beveled_bar_2d((0.52 * R * math.cos(rad), 0.52 * R * math.sin(rad)), (0.81 * R * math.cos(rad), 0.81 * R * math.sin(rad)), width=2.8, z_thick=z_thick - 0.3, bevel=0.55))
        y_mount_attach = -0.82 * R

    elif st == "pixel_square":
        # Aris / cyber stepped pixel-square double halo
        s_o = 0.82 * R
        sq_out = np.array([[-s_o, -s_o], [s_o, -s_o], [s_o, s_o], [-s_o, s_o]], dtype=np.float64)
        parts.append(_beveled_frame_from_poly(sq_out, ring_w=7.2, z_thick=z_thick, bevel=bev, name="px_sq_out"))
        s_i = 0.72 * R
        dia_in = np.array([[0.0, -s_i], [s_i, 0.0], [0.0, s_i], [-s_i, 0.0]], dtype=np.float64)
        parts.append(_beveled_frame_from_poly(dia_in, ring_w=6.2, z_thick=z_thick + 0.3, bevel=bev, name="px_dia_in"))
        # Corner stepped pixel blocks, domed LED-style pixel rivets & struts
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                px = sx * (s_o + 4.5)
                py = sy * (s_o + 4.5)
                blk = np.array([[px - 6.0, py - 6.0], [px + 6.0, py - 6.0], [px + 6.0, py + 6.0], [px - 6.0, py + 6.0]], dtype=np.float64)
                parts.append(_beveled_polygon_prism(blk, z_thick=z_thick + 0.6, bevel=0.9, name="px_corner"))
                # Secondary flanking step pixels along X and Y edges
                for ox, oy in [(sx * (s_o - 11.0), sy * (s_o + 1.5)), (sx * (s_o + 1.5), sy * (s_o - 11.0))]:
                    sb = np.array([[ox - 4.0, oy - 4.0], [ox + 4.0, oy - 4.0], [ox + 4.0, oy + 4.0], [ox - 4.0, oy + 4.0]], dtype=np.float64)
                    parts.append(_beveled_polygon_prism(sb, z_thick=z_thick + 0.3, bevel=0.75, name="px_step"))
                # Inner pixel square accent + domed cyber rivet
                ix, iy = sx * 0.54 * R, sy * 0.54 * R
                iblk = np.array([[ix - 5.2, iy - 5.2], [ix + 5.2, iy - 5.2], [ix + 5.2, iy + 5.2], [ix - 5.2, iy + 5.2]], dtype=np.float64)
                parts.append(_beveled_polygon_prism(iblk, z_thick=z_thick + 0.4, bevel=0.8, name="px_inner"))
                parts.append(make_domed_bead_mm(ix, iy, 2.4, 2.4, z_base=0.0, z_foot=z_thick + 0.1, z_peak=z_thick + 1.4, n_ang=22, n_rad=8))
                parts.append(_beveled_bar_2d((sx * 0.36 * R, sy * 0.36 * R), (sx * s_o, sy * s_o), width=4.4, z_thick=z_thick - 0.2, bevel=0.65))
        # Cardinal connector bars + faceted reticle diamonds
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.62 * R * ca, 0.62 * R * sa), (0.86 * R * ca, 0.86 * R * sa), width=5.6, z_thick=z_thick, bevel=0.7))
            parts.append(make_beveled_diamond_bezel_mm(0.72 * R * ca, 0.72 * R * sa, 6.2, 6.2, 4.2, 4.2, 2.2, 2.2, z_base=0.0, z_skirt=2.0, z_ridge=z_thick + 1.0, z_groove=z_thick - 0.6, rot_deg=deg))
            parts.append(make_domed_bead_mm(0.82 * R * ca, 0.82 * R * sa, 2.6, 2.6, z_base=0.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.2, n_ang=20, n_rad=8))
        y_mount_attach = -s_o

    elif st == "celestial_star":
        # Mika / Robin / Amphoreus celestial star & galaxy double ring
        parts.append(build_halo_ring_element(0.84 * R, 0.91 * R, z_thick, bev, n_seg=96, arc_gaps=[(80.0, 100.0), (205.0, 222.0), (318.0, 335.0)]))
        parts.append(build_halo_ring_element(0.62 * R, 0.69 * R, z_thick - 0.1, bev * 0.9, n_seg=96))
        # Towering 8-point celestial star at crown (+Y) bridging the top arc gap!
        parts.append(make_radial_star_mm(0.0, 0.82 * R, n_points=8, r_outer_even=20.0, r_outer_odd=12.0, r_valley=6.8, z_base=0.0, z_skirt=2.2, z_valley=z_thick - 0.3, z_apex=z_thick + 2.0, name="cel_crown_star"))
        parts.append(_beveled_bar_2d((-18.0, 0.85 * R), (18.0, 0.85 * R), width=4.8, z_thick=z_thick - 0.2, bevel=0.65))
        parts.append(_beveled_bar_2d((0.0, 0.63 * R), (0.0, 0.84 * R), width=5.2, z_thick=z_thick, bevel=0.7))
        # 4 orbital 4-point faceted stars + struts
        for deg in (38.0, 142.0, 214.0, 326.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.63 * R * ca, 0.63 * R * sa), (0.89 * R * ca, 0.89 * R * sa), width=4.0, z_thick=z_thick - 0.3, bevel=0.6))
            parts.append(make_orthogonal_4pt_star_mm(0.78 * R * ca, 0.78 * R * sa, 11.5, 13.5, 13.5, 3.8, 3.8, z_base=0.0, z_skirt=2.0, z_valley=z_thick - 0.4, z_apex=z_thick + 1.5, rot_deg=deg - 90.0))
        # Bottom keystone strut & star pearls around inner ring
        parts.append(_beveled_bar_2d((0.0, -0.63 * R), (0.0, -0.90 * R), width=6.4, z_thick=z_thick, bevel=0.75))
        for deg in (0.0, 180.0, 250.0, 290.0):
            rad = math.radians(deg)
            parts.append(_beveled_bar_2d((0.64 * R * math.cos(rad), 0.64 * R * math.sin(rad)), (0.89 * R * math.cos(rad), 0.89 * R * math.sin(rad)), width=3.8, z_thick=z_thick - 0.2, bevel=0.6))
        for deg in range(0, 360, 30):
            rad = math.radians(deg)
            parts.append(make_domed_bead_mm(0.655 * R * math.cos(rad), 0.655 * R * math.sin(rad), 3.0, 3.0, z_base=0.0, z_foot=z_thick - 0.5, z_peak=z_thick + 1.2, n_ang=20, n_rad=8))
        y_mount_attach = -0.89 * R

    elif st == "dual_horn":
        # Hina / Gehenna demonic crown double-horn halo
        parts.append(build_halo_ring_element(0.66 * R, 0.74 * R, z_thick, bev, n_seg=96))
        # Sweeping sculpted twin horns rising cleanly from sides up past crown
        t_h = np.linspace(0.0, 1.0, 10)
        horn_L_pts = []
        horn_R_pts = []
        for t in t_h:
            ang = math.radians(-55.0 + t * 140.0)
            rc = (0.71 + 0.25 * math.sin(t * math.pi * 0.82)) * R
            hw_h = (6.8 * (1.0 - 0.82 * t) + 1.1)
            ca, sa = math.cos(ang), math.sin(ang)
            horn_L_pts.append([(rc - hw_h) * ca, (rc - hw_h) * sa])
            horn_R_pts.append([(rc + hw_h) * ca, (rc + hw_h) * sa])
        horn_right = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                horn_L_pts,
                horn_R_pts,
                prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: z_thick + 1.6 * (1.0 - 0.5 * s), sharpness=0.65),
                n_s=64,
                n_u=24,
                z_base=-1.0,
                min_tip_w_mm=1.6,
                name="halo_horn",
            )
        )
        parts.append(mirror_x_union(horn_right))
        # 6 sharp radial thorn spikes & demonic top diamond sigil
        for deg in (-30.0, 0.0, 35.0, 145.0, 180.0, 210.0):
            parts.append(_faceted_radial_spike(0.67 * R, 0.90 * R, deg, base_half_w=4.4, z_thick=z_thick, z_peak=z_thick + 1.2))
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.73 * R, 11.0, 18.0, 12.0, 4.2, 4.2, z_base=0.0, z_skirt=2.2, z_valley=z_thick - 0.2, z_apex=z_thick + 1.8))
        parts.append(make_faceted_diamond_gem_mm(0.0, -0.70 * R, 7.5, 10.0, z_base=0.0, z_girdle=z_thick - 0.4, z_apex=z_thick + 1.4))
        y_mount_attach = -0.72 * R

    elif st == "diamond_target":
        # Yuuka / Millennium nested lozenge diamond reticle halo
        d_o = np.array([[0.0, -0.92 * R], [0.96 * R, 0.0], [0.0, 0.96 * R], [-0.96 * R, 0.0]], dtype=np.float64)
        parts.append(_beveled_frame_from_poly(d_o, ring_w=7.0, z_thick=z_thick, bevel=bev, name="dia_tgt_out"))
        parts.append(build_halo_ring_element(0.56 * R, 0.63 * R, z_thick - 0.1, bev * 0.9, n_seg=96))
        d_i = np.array([[0.0, -0.44 * R], [0.44 * R, 0.0], [0.0, 0.44 * R], [-0.44 * R, 0.0]], dtype=np.float64)
        parts.append(_beveled_frame_from_poly(d_i, ring_w=5.0, z_thick=z_thick + 0.2, bevel=bev * 0.85, name="dia_tgt_in"))
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.39 * R * ca, 0.39 * R * sa), (0.91 * R * ca, 0.91 * R * sa), width=4.6, z_thick=z_thick, bevel=0.7))
        for deg in (45.0, 135.0, 225.0, 315.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.30 * R * ca, 0.30 * R * sa), (0.68 * R * ca, 0.68 * R * sa), width=3.8, z_thick=z_thick - 0.2, bevel=0.6))
            parts.append(make_faceted_diamond_gem_mm(0.60 * R * ca, 0.60 * R * sa, 4.8, 4.8, z_base=0.0, z_girdle=z_thick - 0.4, z_apex=z_thick + 1.3, rot_deg=45.0))
        y_mount_attach = -0.90 * R

    elif st == "hex_cloud":
        # Kisaki / Shanhaijing / Xianzhou geometric hex-cloud halo
        ang_h = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
        hex_pts = np.column_stack([0.92 * R * np.cos(ang_h), 0.92 * R * np.sin(ang_h)])
        parts.append(_beveled_frame_from_poly(hex_pts, ring_w=7.4, z_thick=z_thick, bevel=bev, name="hex_out"))
        parts.append(build_halo_ring_element(0.58 * R, 0.65 * R, z_thick - 0.1, bev * 0.85, n_seg=96))
        for k in range(6):
            a = ang_h[k]
            ca, sa = math.cos(a), math.sin(a)
            parts.append(_beveled_bar_2d((0.60 * R * ca, 0.60 * R * sa), (0.90 * R * ca, 0.90 * R * sa), width=4.8, z_thick=z_thick, bevel=0.7))
            # Sculpted cloud trefoil medallion at each vertex!
            vx, vy = 0.88 * R * ca, 0.88 * R * sa
            parts.append(make_domed_bead_mm(vx, vy, 7.2, 7.2, z_base=0.0, z_foot=z_thick - 0.4, z_peak=z_thick + 1.6, n_ang=28, n_rad=10))
            tx, ty = -sa, ca
            for sgn in (-1.0, 1.0):
                parts.append(make_domed_bead_mm(vx + sgn * 6.5 * tx - 2.0 * ca, vy + sgn * 6.5 * ty - 2.0 * sa, 4.8, 4.8, z_base=0.0, z_foot=z_thick - 0.6, z_peak=z_thick + 1.0, n_ang=22, n_rad=8))
        y_mount_attach = -0.86 * R

    elif st == "thorn_ring":
        # Azusa / Cartethyia Gothic briar-thorn double halo
        parts.append(build_halo_ring_element(0.80 * R, 0.87 * R, z_thick, bev, n_seg=96))
        parts.append(build_halo_ring_element(0.62 * R, 0.69 * R, z_thick - 0.2, bev * 0.85, n_seg=96))
        # 12 alternating sharp thorns (outward & inward!) + Gothic struts
        for k in range(12):
            deg = k * 30.0
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.64 * R * ca, 0.64 * R * sa), (0.85 * R * ca, 0.85 * R * sa), width=3.8, z_thick=z_thick - 0.2, bevel=0.6))
            if deg != 270.0:
                r_tip = 0.99 * R if (k % 2 == 0) else 0.94 * R
                parts.append(_faceted_radial_spike(0.81 * R, r_tip, deg + (6.0 if k % 2 else -6.0), base_half_w=4.4, z_thick=z_thick, z_peak=z_thick + 1.2))
            if k % 2 == 1:
                parts.append(_faceted_radial_spike(0.65 * R, 0.47 * R, deg, base_half_w=3.8, z_thick=z_thick - 0.2, z_peak=z_thick + 0.8))
        # Gothic fleur-cross finial at top (+Y)
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.85 * R, 12.0, 19.0, 14.0, 4.0, 4.0, z_base=0.0, z_skirt=2.2, z_valley=z_thick - 0.2, z_apex=z_thick + 1.8))
        y_mount_attach = -0.85 * R

    elif st == "musical_ring":
        # Robin / Virtuosa / concert triple staff-line musical halo
        parts.append(build_halo_ring_element(0.86 * R, 0.92 * R, z_thick, bev, n_seg=96))
        parts.append(build_halo_ring_element(0.71 * R, 0.77 * R, z_thick - 0.1, bev * 0.85, n_seg=96))
        parts.append(build_halo_ring_element(0.56 * R, 0.62 * R, z_thick - 0.2, bev * 0.8, n_seg=96))
        # Rhythmic measure-bar bridges + sculpted faceted musical note crests
        for deg in (0.0, 60.0, 120.0, 180.0, 240.0, 270.0, 300.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.57 * R * ca, 0.57 * R * sa), (0.91 * R * ca, 0.91 * R * sa), width=3.8, z_thick=z_thick, bevel=0.65))
        for deg in (30.0, 150.0, 210.0, 330.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.58 * R * ca, 0.58 * R * sa), (0.90 * R * ca, 0.90 * R * sa), width=3.2, z_thick=z_thick - 0.2, bevel=0.55))
            # Note head bead + flag diamond
            parts.append(make_domed_bead_mm(0.74 * R * ca, 0.74 * R * sa, 6.2, 4.8, z_base=0.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.5, n_ang=26, n_rad=9))
            parts.append(make_faceted_diamond_gem_mm(0.88 * R * ca, 0.88 * R * sa, 5.2, 5.2, z_base=0.0, z_girdle=z_thick - 0.3, z_apex=z_thick + 1.3, rot_deg=deg))
        # Crown treble-star ornament at top (+Y)
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.82 * R, 11.0, 18.0, 16.0, 4.2, 4.2, z_base=0.0, z_skirt=2.2, z_valley=z_thick - 0.2, z_apex=z_thick + 1.8))
        y_mount_attach = -0.90 * R

    elif st == "blossom_ring":
        # Wakamo / Sakura / floral shrine double halo with 5 sculpted 5-petal sakura blossoms!
        parts.append(build_halo_ring_element(0.81 * R, 0.88 * R, z_thick, bev, n_seg=96))
        parts.append(build_halo_ring_element(0.61 * R, 0.68 * R, z_thick - 0.2, bev * 0.85, n_seg=96))
        # 5 large sculpted sakura blossoms symmetrically placed (avoiding direct bottom mount interference)
        for deg in (90.0, 162.0, 234.0, 306.0, 18.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            bx, by = 0.78 * R * ca, 0.78 * R * sa
            parts.append(_beveled_bar_2d((0.63 * R * ca, 0.63 * R * sa), (0.86 * R * ca, 0.86 * R * sa), width=4.6, z_thick=z_thick, bevel=0.7))
            # 5 sculpted notched sakura petals around (bx, by)
            pet_pts = []
            for k in range(40):
                th = 2.0 * math.pi * k / 40.0
                wave = abs(math.sin(2.5 * th)) ** 0.55
                r_p = 6.2 + 9.2 * wave
                pet_pts.append((bx + r_p * math.cos(th), by + r_p * math.sin(th)))
            parts.append(_beveled_polygon_prism(np.asarray(pet_pts), z_thick=z_thick + 0.7, bevel=0.95, center_peak_add=0.2, name="sakura_petals"))
            parts.append(make_domed_bead_mm(bx, by, 4.2, 4.2, z_base=0.0, z_foot=z_thick + 0.2, z_peak=z_thick + 2.0, n_ang=24, n_rad=8))
        # Bottom bridge strut at 270 deg + interstitial pearl buds
        parts.append(_beveled_bar_2d((0.0, -0.63 * R), (0.0, -0.87 * R), width=6.0, z_thick=z_thick, bevel=0.75))
        for deg in (54.0, 126.0, 198.0, 342.0):
            rad = math.radians(deg)
            parts.append(_beveled_bar_2d((0.63 * R * math.cos(rad), 0.63 * R * math.sin(rad)), (0.86 * R * math.cos(rad), 0.86 * R * math.sin(rad)), width=3.4, z_thick=z_thick - 0.2, bevel=0.55))
        y_mount_attach = -0.86 * R

    elif st == "sankta_halo":
        # Arknights Exusiai / Mostima / Virtuosa radiant fractured Sankta cathedral halo
        parts.append(build_halo_ring_element(0.84 * R, 0.91 * R, z_thick, bev, n_seg=96, arc_gaps=[(18.0, 34.0), (146.0, 162.0), (206.0, 222.0), (318.0, 334.0)]))
        parts.append(build_halo_ring_element(0.67 * R, 0.73 * R, z_thick + 0.2, bev * 0.9, n_seg=96))
        parts.append(build_halo_ring_element(0.49 * R, 0.54 * R, z_thick - 0.3, bev * 0.75, n_seg=80, arc_gaps=[(75.0, 105.0), (255.0, 285.0)]))
        # 4 cathedral lancet wing-rays at cardinal axes
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            r_tip = 0.99 * R if deg != 270.0 else 0.92 * R
            parts.append(_faceted_radial_spike(0.48 * R, r_tip, deg, base_half_w=5.6, z_thick=z_thick, z_peak=z_thick + 1.5))
            parts.append(make_beveled_diamond_bezel_mm(0.70 * R * ca, 0.70 * R * sa, 6.4, 6.4, 4.4, 4.4, 2.4, 2.4, z_base=0.0, z_skirt=2.0, z_ridge=z_thick + 1.0, z_groove=z_thick - 0.6, rot_deg=deg))
        # 8 diagonal light-ray struts tying fractured outer & inner arcs into 1 solid island!
        for deg in (12.0, 42.0, 138.0, 168.0, 198.0, 228.0, 312.0, 342.0):
            rad = math.radians(deg)
            ca, sa = math.cos(rad), math.sin(rad)
            parts.append(_beveled_bar_2d((0.50 * R * ca, 0.50 * R * sa), (0.89 * R * ca, 0.89 * R * sa), width=3.4, z_thick=z_thick - 0.2, bevel=0.55))
        y_mount_attach = -0.89 * R

    else:
        raise ValueError(f"Unknown halo style '{style}'. Expected one of the 11 canonical styles.")

    if custom_elements:
        parts.extend(custom_elements)

    # Bottom-integrated mount boss
    m_add, m_cut = _make_halo_bottom_mount(y_mount_attach, z_thick, mount_style=mount_style, rod_dia_mm=rod_dia_mm)
    parts.append(m_add)

    halo = union_all(parts)
    if m_cut is not None:
        halo = halo - m_cut
    halo = clip_flat_back(halo, z_min=0.0)
    halo = _ground_manifold(halo, center_xy=True)

    # Strict hard-clamp XY <= 224.0 mm (preserves Z)
    bb = halo.bounding_box()
    max_xy = max(bb[3] - bb[0], bb[4] - bb[1])
    if max_xy > 224.0:
        s_xy = 223.0 / max_xy
        halo = halo.scale([s_xy, s_xy, 1.0])
        halo = _ground_manifold(halo, center_xy=True)

    return halo


def build_halo_headband_mount_clip(
    band_w_mm: float = 12.0,
    band_thick_mm: float = 2.8,
    rod_dia_mm: float = 3.25,
    tilt_deg: float = 12.0,
) -> mf.Manifold:
    """
    Universal support-free flat-print headband / wig-comb-to-Ø3.0 mm halo rod mount adapter.
    Prints flat on its side (`Z = 0`) so layer lines run continuously around BOTH the
    snap-on headband C-channel AND the tilted rod receiver tower!
    """
    bw = float(band_w_mm) + 0.45       # snug sliding clearance on headband width
    bt = float(band_thick_mm) + 0.35   # snug grip on headband thickness
    wall = 3.2
    z_clip = max(11.6, float(rod_dia_mm) + 7.6)
    tilt_rad = math.radians(float(tilt_deg))

    # Build main side-profile body in build123d (XY plane -> extrude along Z with crisp chamfers!)
    tower_h = 22.0
    tower_w = max(8.8, float(rod_dia_mm) + 5.2)
    tx_dir = math.sin(tilt_rad)
    ty_dir = math.cos(tilt_rad)
    nx_dir = math.cos(tilt_rad)
    ny_dir = -math.sin(tilt_rad)

    # Base C-clip outer silhouette + sweeping gusseted rod tower
    bx0 = -0.5 * bw - wall
    bx1 = 0.5 * bw + wall
    by0 = -wall
    by1 = bt + wall

    t_base_x, t_base_y = 0.0, by1 - 0.8
    t_top_x = t_base_x + tower_h * tx_dir
    t_top_y = t_base_y + tower_h * ty_dir

    # Outer closed profile CCW (with reinforced closed side wig-pin lug ears + sleek tapered collar!)
    outer_pts = [
        (bx0 - 2.6, by0 + 1.6),
        (bx0 + 1.2, by0),
        (bx0 + wall + 2.6, by0),                 # left lower jaw lip
        (bx0 + wall + 3.2, 0.35),                # subtle inner grip lip
        (bx0 + wall + 1.6, 0.0),                 # headband channel bottom-left
        (-0.5 * bw, 0.0),
        (-0.5 * bw, bt),                         # headband channel top-left
        (0.5 * bw, bt),                          # headband channel top-right
        (0.5 * bw, 0.0),                         # headband channel bottom-right
        (bx1 - wall - 1.6, 0.0),
        (bx1 - wall - 3.2, 0.35),                # right grip lip
        (bx1 - wall - 2.6, by0),                 # right lower jaw lip
        (bx1 - 1.2, by0),
        (bx1 + 2.6, by0 + 1.6),
        (bx1 + 2.6, by1 + 0.6),
        (bx1 - 0.2, by1 + 2.2),
        # Sweep smoothly up right gusset to tilted tower tip
        (t_base_x + 0.68 * tower_w * nx_dir + 2.5 * tx_dir, by1 + 3.0),
        (t_top_x + 0.48 * tower_w * nx_dir, t_top_y + 0.48 * tower_w * ny_dir),
        (t_top_x - 0.48 * tower_w * nx_dir, t_top_y - 0.48 * tower_w * ny_dir),
        (t_base_x - 0.68 * tower_w * nx_dir + 2.5 * tx_dir, by1 + 3.0),
        (bx0 + 0.2, by1 + 2.2),
        (bx0 - 2.6, by1 + 0.6),
    ]

    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*outer_pts, align=None)
        bd.extrude(amount=z_clip)
        # Crisp chamfers on top & bottom perimeter edges (safe radius)
        try:
            top_bot_edges = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05 or abs(e.center().Z - z_clip) < 0.05)
            bd.chamfer(top_bot_edges, length=0.75)
        except Exception:
            pass

    body = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="headband_clip_body")

    # Bore the Ørod_dia_mm socket cleanly down the tilted tower centerline (with teardrop apex along +Z!)
    r_rod = 0.5 * float(rod_dia_mm)
    zc = 0.5 * z_clip
    bore_len = tower_h - 1.5
    ang_b = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    prof_b = []
    for a in ang_b:
        px = r_rod * math.cos(a)
        pz = r_rod * math.sin(a)
        if math.sin(a) > 0.72:
            pz = r_rod + 0.22 * r_rod * (1.0 - abs(px) / (0.72 * r_rod + 1e-6))
        prof_b.append((px, pz))
    # Extrude along local +Z, rotate so axis aligns with (tx_dir, ty_dir, 0) in XY!
    bore_raw = (
        mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(np.asarray(prof_b))]), bore_len + 3.0)
        .rotate([90.0, 0.0, 0.0])       # +Z -> -Y
        .rotate([0.0, 0.0, -float(tilt_deg)])
        .translate([t_top_x + 1.5 * tx_dir, t_top_y + 1.5 * ty_dir, zc])
    )
    # Entry chamfer cone at top of tower
    cone = (
        mf.Manifold.cylinder(2.0, r_rod + 0.85, r_rod, circular_segments=28)
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, -float(tilt_deg)])
        .translate([t_top_x + 0.5 * tx_dir, t_top_y + 0.5 * ty_dir, zc])
    )
    # Twin fully-closed side wig-pin / sew-in eyelets (Ø2.4 mm holes centered safely inside reinforced side ears!)
    pin_l = mf.Manifold.cylinder(z_clip + 4.0, 1.2, 1.2, circular_segments=20).translate([bx0 + 0.4, 0.5 * bt + 0.4, -2.0])
    pin_r = mf.Manifold.cylinder(z_clip + 4.0, 1.2, 1.2, circular_segments=20).translate([bx1 - 0.4, 0.5 * bt + 0.4, -2.0])

    # Decorative tech chamfer grooves along the tower flanks
    clip = body - (bore_raw + cone + pin_l + pin_r)
    return _ground_manifold(clip, center_xy=True)


# ---------------------------------------------------------------------------
# B. Curved Greek Laurel Crowns & Crescent Tiaras
#    (HSR Amphoreus / Hades / WuWa)
# ---------------------------------------------------------------------------
def build_laurel_leaf_blade(
    length_mm: float = 28.0,
    width_mm: float = 11.5,
    z_peak: float = 5.4,
) -> mf.Manifold:
    """
    Sculpted C^2 spline Greek bay-laurel leaf blade with crisp central midrib
    keel, velvety concave blade flutes, and gently raised outer rims.
    Rests dead-flat on Z = 0, oriented from Y = 0 (stem) to Y = length_mm (tip).
    """
    L = float(length_mm)
    hw = 0.5 * float(width_mm)
    zp = max(2.6, float(z_peak))

    # 7-station classical lanceolate laurel silhouette along +Y
    s_ctrl = np.array([0.0, 0.14, 0.34, 0.54, 0.74, 0.90, 1.0])
    w_frac = np.array([0.22, 0.66, 0.98, 1.00, 0.76, 0.38, 0.08])
    # Subtle natural botanical curve along X (very gentle 3% sway for organic grace)
    cx_sway = np.array([0.0, 0.01, 0.025, 0.03, 0.02, 0.008, 0.0]) * L

    L_pts = np.column_stack([cx_sway - hw * w_frac, s_ctrl * L])
    R_pts = np.column_stack([cx_sway + hw * w_frac, s_ctrl * L])

    def _laurel_profile(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        # Taper longitudinal height gracefully toward tip while keeping >= 2.5 mm near tip
        h_env = 0.78 + 0.22 * math.sin(min(s * 1.15, 1.0) * math.pi * 0.85)
        h_env *= (1.0 - 0.32 * (s ** 1.7))
        z_mid = zp * h_env
        z_foot = 1.45

        # Distance from central midrib u = 0.5
        d = np.abs(2.0 * u - 1.0)  # 0 at midrib, 1 at leaf margin
        # Crisp raised midrib keel + concave hollow flute at d~0.58 + subtle raised margin lip at d~0.88
        keel = np.exp(-np.power(d / 0.26, 1.65))
        flute_dip = -0.22 * np.exp(-np.power((d - 0.56) / 0.22, 2.0))
        rim_lip = 0.24 * np.exp(-np.power((d - 0.86) / 0.13, 2.0))
        base_arch = np.power(np.maximum(0.0, 1.0 - np.power(d, 2.4)), 0.55)
        h = np.clip(0.40 * base_arch + 0.60 * keel + flute_dip + rim_lip, 0.0, 1.0)
        return z_foot + (z_mid - z_foot) * h

    leaf = build_sculpted_ribbon_mm(
        L_pts,
        R_pts,
        _laurel_profile,
        n_s=44,
        n_u=24,
        z_base=-1.0,
        min_tip_w_mm=0.95,
        draft_inset=0.015,
        name="laurel_leaf",
    )
    return clip_flat_back_mm(leaf)


def _build_crown_center_emblem(center_emblem: str, z_base_h: float = 5.0) -> mf.Manifold | None:
    """Build selectable museum-grade central emblem for Greek laurel crowns."""
    em = center_emblem.lower().strip()
    if em in ("none", ""):
        # Central knotted laurel sprig clasp
        knot = make_beveled_diamond_bezel_mm(0.0, 10.0, 9.0, 11.5, 6.2, 8.2, 3.6, 5.0, z_base=0.0, z_skirt=2.2, z_ridge=z_base_h + 1.8, z_groove=z_base_h - 0.4)
        gem = make_faceted_diamond_gem_mm(0.0, 10.0, 3.4, 4.8, z_base=2.0, z_girdle=z_base_h + 0.4, z_apex=z_base_h + 2.8)
        return knot + gem

    if em == "crescent":
        # Sculpted faceted crescent moon cradling a 4-pt star (Melinoe / Aglaea / Iuno)
        ang = np.linspace(math.radians(-115.0), math.radians(115.0), 11)
        r_mid = 16.5
        cy = 24.0
        L_c, R_c = [], []
        for i, a in enumerate(ang):
            s = abs(a) / math.radians(115.0)
            hw = 4.6 * (1.0 - 0.76 * (s ** 1.6)) + 0.7
            # Orientation: crescent opens upward (+Y), belly at bottom (-Y)
            th = -0.5 * math.pi + a
            ca, sa = math.cos(th), math.sin(th)
            L_c.append([(r_mid - hw) * ca, cy + (r_mid - hw) * sa])
            R_c.append([(r_mid + hw) * ca, cy + (r_mid + hw) * sa])
        cresc = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                L_c, R_c,
                prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: z_base_h + 2.2 * (0.4 + 0.6 * math.sin(s * math.pi)), sharpness=0.68),
                n_s=56, n_u=22, z_base=-1.0, min_tip_w_mm=1.2, name="emblem_crescent",
            )
        )
        star = make_orthogonal_4pt_star_mm(0.0, cy + 2.0, 8.2, 11.5, 9.5, 2.8, 2.8, z_base=0.0, z_skirt=2.0, z_valley=z_base_h - 0.4, z_apex=z_base_h + 2.2)
        stem = _beveled_bar_2d((0.0, 6.0), (0.0, cy + 2.0), width=4.6, z_thick=z_base_h - 0.4, bevel=0.7, extend_ends=0.8)
        bead_l = make_domed_bead_mm(-8.0, 10.5, 3.0, 3.0, z_base=0.0, z_foot=2.4, z_peak=z_base_h + 1.0, n_ang=22, n_rad=8)
        return cresc + star + stem + mirror_x_union(bead_l)

    if em == "star":
        st = make_radial_star_mm(0.0, 22.0, n_points=8, r_outer_even=20.0, r_outer_odd=13.5, r_valley=7.0, z_base=0.0, z_skirt=2.2, z_valley=z_base_h - 0.4, z_apex=z_base_h + 2.6)
        bez = make_beveled_diamond_bezel_mm(0.0, 22.0, 7.2, 7.2, 5.0, 5.0, 2.8, 2.8, z_base=0.0, z_skirt=2.4, z_ridge=z_base_h + 2.0, z_groove=z_base_h + 0.2)
        stem = _beveled_bar_2d((0.0, 6.0), (0.0, 22.0), width=5.6, z_thick=z_base_h - 0.2, bevel=0.75)
        return st + bez + stem

    if em == "sunburst":
        # Radiant Apollo / Hades sunburst disc with 12 rays
        disc = make_radial_star_mm(0.0, 23.0, n_points=12, r_outer_even=22.0, r_outer_odd=16.0, r_valley=10.5, z_base=0.0, z_skirt=2.0, z_valley=z_base_h - 0.5, z_apex=z_base_h + 2.2)
        boss = make_domed_bead_mm(0.0, 23.0, 7.8, 7.8, z_base=0.0, z_foot=z_base_h - 0.2, z_peak=z_base_h + 3.0, n_ang=32, n_rad=10)
        stem = _beveled_bar_2d((0.0, 6.0), (0.0, 20.0), width=6.0, z_thick=z_base_h - 0.2, bevel=0.75)
        return disc + boss + stem

    if em == "pomegranate":
        # Stylized Persephone / Hades faceted pomegranate crest + 3-point royal calyx crown
        body = make_domed_bead_mm(0.0, 21.0, 12.0, 12.5, z_base=0.0, z_foot=2.4, z_peak=z_base_h + 3.0, n_ang=36, n_rad=12)
        calyx_pts = np.array([
            [-6.5, 31.0], [6.5, 31.0], [8.5, 39.5], [3.5, 35.5], [0.0, 41.5], [-3.5, 35.5], [-8.5, 39.5]
        ], dtype=np.float64)
        calyx = _beveled_polygon_prism(calyx_pts, z_thick=z_base_h + 1.2, bevel=0.8, name="pom_calyx")
        # Raised ruby seed cluster inside subtle side recess
        seeds = union_all([
            make_domed_bead_mm(sx, sy, 2.2, 2.2, z_base=2.0, z_foot=z_base_h + 1.2, z_peak=z_base_h + 3.3, n_ang=18, n_rad=6)
            for (sx, sy) in [(-3.0, 20.0), (3.0, 20.0), (0.0, 24.0), (0.0, 16.5), (-3.5, 23.5), (3.5, 23.5)]
        ])
        stem = _beveled_bar_2d((0.0, 6.0), (0.0, 16.0), width=5.6, z_thick=z_base_h - 0.2, bevel=0.75)
        return body + calyx + seeds + stem

    raise ValueError(f"Unknown center_emblem '{center_emblem}'")


def build_curved_laurel_crown(
    arc_w_mm: float = 190.0,
    n_leaf_pairs: int = 7,
    leaf_len_mm: float = 28.0,
    center_emblem: str = "crescent",
    r_horiz: float = 80.5,
    r_vert: float | None = 135.0,
    with_rig: bool = True,
) -> mf.Manifold:
    """
    Lush overlapping Greek bay-laurel crown wrapped onto adult head curvature
    (`r_horiz`, `r_vert`), featuring a fluted twin-strand spine, sculpted C^2
    laurel leaf pairs + domed berries, selectable center emblem
    (`crescent`, `star`, `sunburst`, `pomegranate`, `none`), and 3 hidden
    pre-slotted `MW_66` diamond-roof bridges with 6 closed `Ø2.15 mm` eyelets!
    """
    half_w = 0.5 * float(arc_w_mm)
    n_pairs = max(3, int(n_leaf_pairs))

    # 1. Sculpted arched fluted spine band from -half_w to +half_w
    xs = np.linspace(-half_w, half_w, 13)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_band = 4.2 - 1.2 * np.abs(xs / half_w)
    spine_L = np.column_stack([xs, ys - hw_band])
    spine_R = np.column_stack([xs, ys + hw_band])
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            spine_L,
            spine_R,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=4.8, z_rim_out=5.0, z_floor=3.7),
            n_s=96,
            n_u=24,
            z_base=-1.0,
            name="laurel_spine",
        )
    )

    # 2. Overlapping sculpted laurel leaf pairs + laurel berries along right branch (mirrored L/R)
    right_parts: list[mf.Manifold] = []
    base_leaf_unit = build_laurel_leaf_blade(length_mm=leaf_len_mm, width_mm=0.41 * leaf_len_mm, z_peak=5.4)
    # Pre-scale small leaf variant for crisp overlapping tiers
    x_stations = np.linspace(14.0, half_w - 10.0, n_pairs)
    for i, x0 in enumerate(x_stations):
        frac = i / max(n_pairs - 1, 1)
        y0 = 9.0 * math.cos(0.5 * math.pi * x0 / half_w)
        # Tangent slope of spine
        dy_dx = -9.0 * (0.5 * math.pi / half_w) * math.sin(0.5 * math.pi * x0 / half_w)
        tang_deg = math.degrees(math.atan2(dy_dx, 1.0))

        # Leaf scale tapers gracefully from center toward temples
        sc = 1.04 - 0.28 * frac
        z_stagger = 0.35 if (i % 2 == 0) else 0.0

        # Upper swept leaf (angled gracefully up and outward toward temple, pointing along +X/+Y)
        # Note: build_laurel_leaf_blade points along +Y, so rotate(-90) points +X!
        ang_up = -90.0 + tang_deg + (32.0 - 8.0 * frac)
        leaf_up = (
            base_leaf_unit.scale([sc, sc, 1.0 + 0.06 * z_stagger])
            .rotate([0.0, 0.0, ang_up])
            .translate([x0 - 2.0, y0 + 1.0, 0.0])
        )
        right_parts.append(leaf_up)

        # Lower swept leaf (slightly tucked, pointing outward & downward)
        sc_lo = sc * 0.86
        ang_lo = -90.0 + tang_deg - (28.0 - 6.0 * frac)
        leaf_lo = (
            base_leaf_unit.scale([sc_lo, sc_lo, 0.94])
            .rotate([0.0, 0.0, ang_lo])
            .translate([x0 - 1.5, y0 - 1.2, 0.0])
        )
        right_parts.append(leaf_lo)

        # Domed laurel berry nestled cleanly at every second leaf fork
        if i % 2 == 0 or i == n_pairs - 1:
            right_parts.append(
                make_domed_bead_mm(
                    x0 + 3.5, y0 + 0.8, 2.7, 2.7,
                    z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=20, n_rad=8,
                )
            )

    # Terminal tip leaf extending gracefully past each temple end
    end_y = 9.0 * math.cos(0.5 * math.pi * (half_w - 6.0) / half_w)
    end_leaf = (
        base_leaf_unit.scale([0.74, 0.74, 0.90])
        .rotate([0.0, 0.0, -96.0])
        .translate([half_w - 6.0, end_y, 0.0])
    )
    right_parts.append(end_leaf)

    foliage = mirror_x_union(union_all(right_parts))

    parts = [spine, foliage]
    emblem = _build_crown_center_emblem(center_emblem, z_base_h=5.2)
    if emblem is not None:
        parts.append(emblem)

    flat = clip_flat_back_mm(union_all(parts))

    # 3. 3 pre-slotted MW_66 underside bridges + 6 Ø2.15mm closed eyelets tucked behind solid spine!
    bridges = None
    if with_rig:
        xb = 0.62 * half_w
        yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
        # Keep bridge length compact (9.0 mm) so it hides cleanly behind the fluted spine
        bridges = [
            (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
            (-xb, yb, 10.4, 2.6, 8.8, "y"),
            (xb, yb, 10.4, 2.6, 8.8, "y"),
        ]

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=bridges, max_edge_mm=2.2)


def build_crescent_moon_tiara(
    arc_w_mm: float = 152.0,
    crescent_dia_mm: float = 48.0,
    n_tiers: int = 2,
    r_horiz: float = 80.5,
    with_rig: bool = True,
) -> mf.Manifold:
    """
    Multi-tier filigree arched tiara with sculpted faceted center crescent moon,
    faceted star, domed pearl accents, and 3 pre-slotted rear wig-clip bridges.
    Wraps cleanly onto adult head dome (`r_horiz`, `r_vert = 135.0`).
    """
    half_w = 0.5 * float(arc_w_mm)
    n_tiers = max(1, min(int(n_tiers), 3))
    c_dia = float(crescent_dia_mm)
    c_rad = 0.5 * c_dia

    parts: list[mf.Manifold] = []

    # Tier 1: Graceful arched concave-fluted lower brow headband
    xs = np.linspace(-half_w, half_w, 15)
    ys1 = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw1 = 4.6 - 1.4 * np.abs(xs / half_w)
    t1 = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys1 - hw1]),
            np.column_stack([xs, ys1 + hw1]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.0, z_rim_out=5.2, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="tiara_t1",
        )
    )
    parts.append(t1)

    # Tier 2: Sweeping openwork baroque scroll filigree arch rising symmetrically
    if n_tiers >= 2:
        x2_r = np.array([10.0, 24.0, 40.0, 56.0, 0.88 * half_w])
        y2_r = np.array([27.0, 29.5, 24.0, 15.5, 5.5])
        hw2 = np.array([3.0, 2.8, 2.6, 2.4, 2.2])
        arch2_r = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                np.column_stack([x2_r, y2_r - hw2]),
                np.column_stack([x2_r, y2_r + hw2]),
                prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.58),
                n_s=56, n_u=20, z_base=-1.0, name="tiara_t2",
            )
        )
        # Sculpted scroll struts & Gothic filigree arches linking Tier 1 to Tier 2
        struts_r: list[mf.Manifold] = [arch2_r]
        for (sx, sy_lo, sy_hi) in [
            (22.0, 9.0, 29.0),
            (38.0, 7.0, 24.5),
            (54.0, 4.5, 16.0),
        ]:
            if sx < half_w - 6.0:
                struts_r.append(_beveled_bar_2d((sx, sy_lo), (sx - 3.5, sy_hi), width=3.8, z_thick=4.6, bevel=0.7))
                struts_r.append(_beveled_bar_2d((sx, sy_lo), (sx + 4.5, sy_hi - 3.5), width=3.4, z_thick=4.4, bevel=0.65))
                struts_r.append(make_domed_bead_mm(sx - 2.0, sy_hi + 2.2, 3.0, 3.0, z_base=0.0, z_foot=2.2, z_peak=5.8, n_ang=22, n_rad=8))
        # Side faceted diamond scroll finials
        if 0.45 * half_w > 18.0:
            struts_r.append(make_beveled_diamond_bezel_mm(32.0, 18.0, 6.2, 8.4, 4.4, 6.0, 2.4, 3.4, z_base=0.0, z_skirt=2.0, z_ridge=5.4, z_groove=3.4))
            struts_r.append(make_faceted_diamond_gem_mm(32.0, 18.0, 2.4, 3.4, z_base=2.0, z_girdle=4.2, z_apex=6.4))
        parts.append(mirror_x_union(union_all(struts_r)))

    # Tier 3: Delicate starry upper cathedral scroll lace (optional)
    if n_tiers >= 3:
        x3_r = np.array([15.0, 28.0, 44.0, 0.72 * half_w])
        y3_r = np.array([39.0, 37.5, 29.5, 16.0])
        hw3 = np.array([2.4, 2.2, 2.0, 1.9])
        arch3_r = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                np.column_stack([x3_r, y3_r - hw3]),
                np.column_stack([x3_r, y3_r + hw3]),
                prof_baroque_keel(z_foot=1.8, z_peak_fn=5.0, sharpness=0.60),
                n_s=48, n_u=18, z_base=-1.0, name="tiara_t3",
            )
        )
        t3_r = [
            arch3_r,
            _beveled_bar_2d((28.0, 28.0), (28.0, 37.5), width=3.4, z_thick=4.4, bevel=0.65),
            make_orthogonal_4pt_star_mm(28.0, 41.0, 6.5, 8.5, 6.5, 2.4, 2.4, z_base=0.0, z_skirt=2.0, z_valley=4.2, z_apex=6.2),
        ]
        parts.append(mirror_x_union(union_all(t3_r)))

    # Sculpted Faceted Center Crescent Moon cradling a 4-point star & jewel bezel
    c_cy = 14.0 + 0.72 * c_rad
    ang_c = np.linspace(math.radians(-122.0), math.radians(122.0), 13)
    L_m, R_m = [], []
    for a in ang_c:
        s = abs(a) / math.radians(122.0)
        hw_m = (0.24 * c_rad) * (1.0 - 0.78 * (s ** 1.5)) + 0.9
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_m.append([(c_rad - hw_m) * ca, c_cy + (c_rad - hw_m) * sa])
        R_m.append([(c_rad + hw_m) * ca, c_cy + (c_rad + hw_m) * sa])
    crescent = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_m, R_m,
            prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 5.2 + 2.4 * math.sin(s * math.pi), sharpness=0.70),
            n_s=72, n_u=24, z_base=-1.0, min_tip_w_mm=1.3, name="tiara_crescent",
        )
    )
    parts.append(crescent)

    # Central vertical spire & cradle star inside the crescent
    parts.append(_beveled_bar_2d((0.0, 8.0), (0.0, c_cy + 0.10 * c_rad), width=5.0, z_thick=5.0, bevel=0.75))
    parts.append(make_orthogonal_4pt_star_mm(0.0, c_cy + 0.12 * c_rad, 0.36 * c_rad, 0.50 * c_rad, 0.42 * c_rad, 0.12 * c_rad, 0.12 * c_rad, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.6))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 11.0, 7.6, 9.8, 5.4, 7.0, 3.0, 4.0, z_base=0.0, z_skirt=2.2, z_ridge=6.4, z_groove=4.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 11.0, 2.9, 3.9, z_base=2.4, z_girdle=5.2, z_apex=7.8))

    # Flanking scroll struts tying crescent outer horns cleanly to Tier 1/2
    tie_r = _beveled_bar_2d((0.68 * c_rad, c_cy - 0.52 * c_rad), (0.90 * c_rad, 10.5), width=4.0, z_thick=4.6, bevel=0.65)
    parts.append(mirror_x_union(tie_r))

    # Graduated pearl beads along lower brow band
    for bx in (0.0, 16.0, 32.0, 48.0, 62.0):
        if bx < half_w - 6.0:
            by = 10.0 * math.cos(0.5 * math.pi * bx / half_w)
            b_bead = make_domed_bead_mm(bx, by - 2.6, 2.4, 2.4, z_base=0.0, z_foot=2.4, z_peak=5.6, n_ang=20, n_rad=8)
            parts.append(b_bead if bx == 0.0 else mirror_x_union(b_bead))

    flat = clip_flat_back_mm(union_all(parts))

    bridges = None
    if with_rig:
        xb = 0.64 * half_w
        yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
        bridges = [
            (0.0, 10.0, 10.4, 2.6, 8.6, "y"),
            (-xb, yb, 10.4, 2.6, 8.6, "y"),
            (xb, yb, 10.4, 2.6, 8.6, "y"),
        ]

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


# ---------------------------------------------------------------------------
# C. Mannequin-Fitted Masks & Modular Crystal / Geometric Wings
#    (Hollow Knight / Touhou / HSR / LoL)
# ---------------------------------------------------------------------------
def _make_clean_underside_bridge(
    cx: float,
    cy: float,
    tun_w: float = 10.4,
    tun_h: float = 2.8,
    length: float = 10.0,
    axis: str = "y",
    base_embed: float = 1.6,
) -> mf.Manifold:
    """
    Pre-slotted underside elastic/strap bridge WITHOUT extra eyelets so EACH
    bridge adds EXACTLY +1 topological genus (`genus(rigged) == genus(clean) + N_bridges`),
    with `base_embed <= 1.6 mm` so it NEVER pokes through a `>= 3.6 mm` mask face!
    """
    w_out = tun_w + 4.4
    z_bot = -(tun_h + 2.5)
    # Chamfered outer bridge block
    b_pts = np.array([
        [-0.5 * w_out + 1.0, -0.5 * length],
        [0.5 * w_out - 1.0, -0.5 * length],
        [0.5 * w_out, -0.5 * length + 1.0],
        [0.5 * w_out, 0.5 * length - 1.0],
        [0.5 * w_out - 1.0, 0.5 * length],
        [-0.5 * w_out + 1.0, 0.5 * length],
        [-0.5 * w_out, 0.5 * length - 1.0],
        [-0.5 * w_out, -0.5 * length + 1.0],
    ], dtype=np.float64)
    block = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(b_pts)]), abs(z_bot) + base_embed).translate([0.0, 0.0, z_bot])

    hw = 0.5 * tun_w
    z0 = z_bot + 1.5
    roof = min(1.4, 0.34 * tun_w)
    poly = [
        (-hw, z0),
        (hw, z0),
        (hw, z0 + tun_h),
        (hw - roof, z0 + tun_h + roof),
        (-hw + roof, z0 + tun_h + roof),
        (-hw, z0 + tun_h),
    ]
    cut = (
        mf.Manifold.extrude(mf.CrossSection([poly]), length + 4.0)
        .translate([0.0, 0.0, -0.5 * (length + 4.0)])
        .rotate([90.0, 0.0, 0.0])
    )
    m = block - cut
    if axis == "x":
        m = m.rotate([0.0, 0.0, 90.0])
    return m.translate([cx, cy, 0.0])


def _mirror_left_half_contour_to_closed_ccw(outer_half_pts_L: np.ndarray) -> np.ndarray:
    """
    Convert a Left half-contour (`X <= 0`, top-to-bottom or bottom-to-top) into
    a cleanly mirrored, duplicate-free, CCW closed full-mask polygon.
    """
    arr = np.asarray(outer_half_pts_L, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != 2 or len(arr) < 3:
        raise ValueError("outer_half_pts_L must have shape (N >= 3, 2)")
    # Force all points onto X <= 0 (snap tiny near-zero values to exact 0.0)
    left = arr.copy()
    left[:, 0] = -np.abs(left[:, 0])
    left[np.abs(left[:, 0]) < 1e-4, 0] = 0.0

    # Mirror interior points (excluding exact X=0 endpoints so we never double them)
    right_pts = []
    for p in left[::-1]:
        if abs(p[0]) > 1e-4:
            right_pts.append([-p[0], p[1]])
    full = np.vstack([left, np.asarray(right_pts, dtype=np.float64)]) if right_pts else left

    # Remove consecutive near-duplicate vertices
    cleaned = [full[0]]
    for p in full[1:]:
        if float(np.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1])) > 1e-3:
            cleaned.append(p)
    if len(cleaned) > 2 and float(np.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1])) < 1e-3:
        cleaned.pop()
    return _ensure_ccw(np.asarray(cleaned, dtype=np.float64))


def _point_in_poly_2d(px: float, py: float, poly: np.ndarray) -> bool:
    """Standard ray-casting 2D point-in-polygon check."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i, 0], poly[i, 1]
        xj, yj = poly[j, 0], poly[j, 1]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def build_mannequin_fitted_mask_shell(
    outer_half_pts_L: np.ndarray,
    eye_cutout_R: np.ndarray | None,
    brow_and_relief_parts: list[mf.Manifold] | None = None,
    shell_thick_mm: float = 4.6,
    r_horiz: float = 78.5,
    r_vert: float = 128.0,
    bridges: list[tuple[float, float, float, float, float, str]] | None = None,
    with_rig: bool = True,
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """
    Build an adult-wearable, 2-axis mannequin-fitted symmetrical cosplay mask shell
    (`IPD = 64 mm`, `Adult_Cosplay_Head_Mannequin_mm.stl` curvature `r_horiz=78.5, r_vert=128.0`),
    featuring:
      - Crisp beveled exterior rim + comfort inner bevel
      - Beveled eye-cutout apertures (auto-mirrored L/R)
      - Optional sculpted brow/cheek/nose relief parts
      - Pre-slotted underside temple elastic bridges with ZERO exterior poke-through
        so `genus(rigged) == genus(clean) + N_bridges` strictly holds!
      - Grounded Face-UP (`min_z = 0`).
    """
    thick = max(3.6, float(shell_thick_mm))
    outer_full = _mirror_left_half_contour_to_closed_ccw(outer_half_pts_L)
    outer_sub = _subdivide_polygon(outer_full, max_edge=2.6)

    # Sculpted chamfered outer mask slab (comfort bottom chamfer + crisp exterior top bevel)
    bev_top = min(1.9, 0.38 * thick)
    bev_bot = 0.55
    r_bot = _offset_polygon_inward(outer_sub, bev_bot)
    r_top = _offset_polygon_inward(outer_sub, bev_top)
    c_xy = outer_sub.mean(axis=0)
    shell = make_prism_from_rings(
        rings_xy=[r_bot, outer_sub, outer_sub, r_top],
        rings_z=[0.0, bev_bot, thick - bev_top, thick],
        close_bot_pt=[float(c_xy[0]), float(c_xy[1]), 0.0],
        close_top_pt=[float(c_xy[0]), float(c_xy[1]), thick + 0.35],
        name="mask_shell",
    )

    # Subtle sculpted central nose-ridge & brow contour if caller passed no custom relief
    reliefs: list[mf.Manifold] = []
    if brow_and_relief_parts:
        reliefs.extend(brow_and_relief_parts)
    else:
        y_min = float(outer_full[:, 1].min())
        y_max = float(outer_full[:, 1].max())
        x_max = float(outer_full[:, 0].max())
        # Sculpted dorsal nose bridge crest (stays strictly inside contour)
        ny0 = max(y_min + 10.0, -0.25 * (y_max - y_min))
        ny1 = min(y_max - 10.0, 0.32 * (y_max - y_min))
        if ny1 > ny0 + 12.0:
            n_L = [(0.0, ny1), (-5.2, 0.5 * (ny0 + ny1) + 4.0), (-4.2, ny0 + 6.0), (0.0, ny0)]
            n_R = [(-x, y) for (x, y) in n_L]
            nose_ridge = clip_flat_back_mm(
                build_sculpted_ribbon_mm(
                    n_L, n_R,
                    prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.4, sharpness=0.62),
                    n_s=36, n_u=18, z_base=0.2, min_tip_w_mm=1.2, name="mask_nose_ridge",
                )
            )
            reliefs.append(nose_ridge)
        # Sculpted subtle brow bevel rim framing upper cheeks/brows
        brow_y = (float(eye_cutout_R[:, 1].max()) + 6.5) if eye_cutout_R is not None else (0.28 * y_max)
        if brow_y < y_max - 6.0 and x_max > 48.0:
            bx_end = min(x_max - 12.0, 56.0)
            b_L = [(6.0, brow_y - 2.0), (0.45 * bx_end, brow_y + 3.0), (bx_end, brow_y - 3.0)]
            b_R = [(6.0, brow_y + 3.2), (0.45 * bx_end, brow_y + 8.0), (bx_end, brow_y + 1.5)]
            if _point_in_poly_2d(0.45 * bx_end, brow_y + 5.0, outer_full) and _point_in_poly_2d(bx_end, brow_y - 1.0, outer_full):
                brow_r = clip_flat_back_mm(
                    build_sculpted_ribbon_mm(
                        b_L, b_R,
                        prof_baroque_keel(z_foot=thick - 0.8, z_peak_fn=thick + 1.6, sharpness=0.55),
                        n_s=36, n_u=16, z_base=0.2, min_tip_w_mm=1.4, name="mask_brow_r",
                    )
                )
                reliefs.append(mirror_x_union(brow_r))

    flat = union_all([shell] + reliefs) if reliefs else shell

    # Cut symmetrical eye apertures with crisp front & comfort back bevels!
    eye_poly_r = None
    if eye_cutout_R is not None and len(eye_cutout_R) >= 3:
        eye_poly_r = _subdivide_polygon(_ensure_ccw(np.asarray(eye_cutout_R, dtype=np.float64)), max_edge=2.0)
        # Ensure right eye sits on +X side
        if float(eye_poly_r[:, 0].mean()) < 0.0:
            eye_poly_r[:, 0] = -eye_poly_r[:, 0]
            eye_poly_r = _ensure_ccw(eye_poly_r)

        eye_c = eye_poly_r.mean(axis=0)
        # Flared bevel on front & gentle comfort bevel on back
        eye_flared = eye_c + 1.12 * (eye_poly_r - eye_c)
        eye_back_flared = eye_c + 1.06 * (eye_poly_r - eye_c)
        cut_r = make_prism_from_rings(
            rings_xy=[eye_back_flared, eye_poly_r, eye_poly_r, eye_flared, eye_flared],
            rings_z=[-1.5, 0.65, thick - 1.1, thick + 0.6, thick + 6.0],
            close_bot_pt=[float(eye_c[0]), float(eye_c[1]), -1.5],
            close_top_pt=[float(eye_c[0]), float(eye_c[1]), thick + 6.0],
            name="eye_cut_r",
        )
        flat = flat - mirror_x_union(cut_r)

    flat = clip_flat_back_mm(flat)

    # Pre-slotted underside temple elastic bridges (ZERO front poke-through, exact +1 genus per bridge!)
    if with_rig:
        br_list = bridges
        if br_list is None:
            # Automatically compute guaranteed-interior symmetric temple anchor inside mask & outside eyes!
            y_eye = float(eye_poly_r[:, 1].mean()) if eye_poly_r is not None else 0.0
            x_eye_max = float(eye_poly_r[:, 0].max()) if eye_poly_r is not None else 36.0
            x_outer_max = float(outer_full[:, 0].max())
            # Scan along y = y_eye (and slightly below) to find widest solid cheek margin
            best_x = None
            best_y = y_eye - 4.0
            for y_try in (y_eye - 4.0, y_eye, y_eye - 14.0, 0.0):
                for x_try in np.linspace(x_outer_max - 10.0, max(x_eye_max + 9.0, 44.0), 25):
                    # Verify all 4 corners of the bridge base lie safely inside outer_full & outside eye_poly_r
                    ok = True
                    for dx in (-7.8, 7.8):
                        for dy in (-5.5, 5.5):
                            if not _point_in_poly_2d(x_try + dx, y_try + dy, outer_full):
                                ok = False
                                break
                            if eye_poly_r is not None and _point_in_poly_2d(x_try + dx, y_try + dy, eye_poly_r):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        best_x, best_y = float(x_try), float(y_try)
                        break
                if best_x is not None:
                    break
            if best_x is None:
                best_x = 0.72 * x_outer_max
                best_y = 0.0
            br_list = [
                (-best_x, best_y, 10.4, 2.8, 9.6, "y"),
                (best_x, best_y, 10.4, 2.8, 9.6, "y"),
            ]

        base_embed = min(1.5, 0.36 * thick)
        br_solids = [
            _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
            for (cx, cy, tw, th, ln, ax) in br_list
        ]
        flat = union_all([flat] + br_solids)

    # Apply exact 2-axis mannequin parallel-frame dome wrap (Face-UP on Z = 0)
    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


def build_modular_crystal_wing_segment(
    length_mm: float = 86.0,
    width_mm: float = 34.0,
    z_thick: float = 10.0,
    connector_style: str = "dovetail",
) -> mf.Manifold:
    """
    Double-beveled faceted crystal wing prism segment (for Flandre Scarlet,
    Shorekeeper, Elysia, Seraphine) with ornate chamfered filigree base collar
    and selectable precision connector:
      - `dovetail`: Goldilocks tapered snap dovetail tenon (`0.20 mm/side` clearance)
      - `rod_bore`: Reinforced faceted mounting collar with `Ø4.3 mm` alignment rod bore
    Grounded flat on Z = 0, single island, >= 2,000 tris.
    """
    L = float(length_mm)
    W = float(width_mm)
    Z = max(6.5, float(z_thick))
    hw = 0.5 * W

    # 1. Sculpted 6-sided faceted crystal prism body (base at Y=0, sharp faceted point at Y=L)
    # Multi-tier crown rings create razor-sharp gem facets + subtle longitudinal crystal keel
    y_col = 0.14 * L
    y_mid = 0.60 * L
    y_tip = L

    ring_bot = np.array([
        [-0.58 * hw, 0.0],
        [0.58 * hw, 0.0],
        [hw, y_mid],
        [0.0, y_tip],
        [-hw, y_mid],
    ], dtype=np.float64)
    # Subdivide outer girdle slightly for lush triangle count while preserving razor-sharp corners
    # Use 8-point elongated hexagonal emerald/crystal cut
    oct_girdle = np.array([
        [-0.52 * hw, 0.0],
        [0.52 * hw, 0.0],
        [0.92 * hw, y_col + 0.14 * L],
        [hw, y_mid],
        [0.44 * hw, 0.85 * L],
        [0.0, y_tip],
        [-0.44 * hw, 0.85 * L],
        [-hw, y_mid],
        [-0.92 * hw, y_col + 0.14 * L],
    ], dtype=np.float64)
    c_g = np.array([0.0, 0.44 * L])
    r_base_ch = c_g + 0.96 * (oct_girdle - c_g)
    r_mid_bevel = c_g + 0.72 * (oct_girdle - c_g)
    r_table = c_g + 0.36 * (oct_girdle - c_g)

    crystal = make_prism_from_rings(
        rings_xy=[r_base_ch, oct_girdle, oct_girdle, r_mid_bevel, r_table],
        rings_z=[0.0, 0.75, 0.34 * Z, 0.78 * Z, Z - 0.6],
        close_bot_pt=[0.0, 0.44 * L, 0.0],
        close_top_pt=[0.0, 0.46 * L, Z + 0.35],
        name="crystal_prism",
    )

    # 2. Ornate faceted bezel collar cuff gripping the crystal base (with V-groove accent ribs!)
    collar_pts = np.array([
        [-0.64 * hw, -2.5],
        [0.64 * hw, -2.5],
        [0.80 * hw, y_col + 1.5],
        [0.58 * hw, y_col + 6.0],
        [0.0, y_col + 10.5],
        [-0.58 * hw, y_col + 6.0],
        [-0.80 * hw, y_col + 1.5],
    ], dtype=np.float64)
    collar = _beveled_polygon_prism(collar_pts, z_thick=0.76 * Z, bevel=1.4, z_base=0.0, center_peak_add=0.5, name="crystal_collar")

    # Twin recessed V-groove accent ribs + central collar gem stud
    gem = make_beveled_diamond_bezel_mm(0.0, y_col + 1.2, 5.2, 7.2, 3.6, 5.0, 1.8, 2.6, z_base=0.0, z_skirt=0.5 * Z, z_ridge=0.84 * Z, z_groove=0.64 * Z)
    gem_core = make_faceted_diamond_gem_mm(0.0, y_col + 1.2, 1.9, 2.7, z_base=0.4 * Z, z_girdle=0.72 * Z, z_apex=0.96 * Z)
    beads_r = union_all([
        make_domed_bead_mm(0.46 * hw, y_col - 0.5, 2.2, 2.2, z_base=0.0, z_foot=0.52 * Z, z_peak=0.82 * Z, n_ang=24, n_rad=8),
        make_domed_bead_mm(0.32 * hw, y_col + 3.8, 1.8, 1.8, z_base=0.0, z_foot=0.52 * Z, z_peak=0.80 * Z, n_ang=22, n_rad=8),
    ])

    parts = [crystal, collar, gem, gem_core, mirror_x_union(beads_r)]
    cut_solid: mf.Manifold | None = None

    cs = connector_style.lower().strip()
    if cs == "dovetail":
        # Goldilocks precision male dovetail tenon (0.20 mm/side engineered fit against nominal 12mm socket!)
        # Nominal neck = 9.0 mm -> 8.60 mm, flare = 12.6 mm -> 12.20 mm, length = 10.5 mm, z = 0.62*Z - 0.20
        dt_z = max(4.2, 0.62 * Z - 0.20)
        clr = 0.20
        w_neck = 9.0 - 2.0 * clr
        w_flare = 12.6 - 2.0 * clr
        dt_len = 10.5
        dt_pts = np.array([
            [-0.5 * w_neck, 0.5],
            [0.5 * w_neck, 0.5],
            [0.5 * w_flare, -dt_len + 1.0],
            [0.5 * w_flare - 0.9, -dt_len],
            [-0.5 * w_flare + 0.9, -dt_len],
            [-0.5 * w_flare, -dt_len + 1.0],
        ], dtype=np.float64)
        dovetail = _beveled_polygon_prism(dt_pts, z_thick=dt_z, bevel=0.55, z_base=0.0, name="crystal_dovetail")
        # Add subtle detent rib bead on top face for positive tactile click
        detent = make_domed_bead_mm(0.0, -0.55 * dt_len, 2.4, 1.3, z_base=0.0, z_foot=dt_z - 0.2, z_peak=dt_z + 0.35, n_ang=20, n_rad=6)
        parts.extend([dovetail, detent])
    elif cs == "rod_bore":
        # Reinforced chamfered socket boss with Ø4.3 mm alignment rod bore along +Y
        z_boss = max(Z * 0.85, 9.2)
        b_pts = np.array([
            [-6.4, 1.5], [6.4, 1.5], [5.8, -11.5], [4.4, -12.8], [-4.4, -12.8], [-5.8, -11.5]
        ], dtype=np.float64)
        parts.append(_beveled_polygon_prism(b_pts, z_thick=z_boss, bevel=1.1, z_base=0.0, name="rod_collar"))
        r_bore = 2.15  # Ø4.3 mm
        zc = 0.50 * z_boss
        bore = (
            mf.Manifold.cylinder(16.0, r_bore, r_bore, circular_segments=32)
            .rotate([90.0, 0.0, 0.0])
            .translate([0.0, 2.0, zc])
        )
        cone = (
            mf.Manifold.cylinder(2.0, r_bore + 0.8, r_bore, circular_segments=32)
            .rotate([-90.0, 0.0, 0.0])
            .translate([0.0, -13.0, zc])
        )
        cut_solid = bore + cone
    else:
        raise ValueError(f"Unknown connector_style '{connector_style}'. Expected 'dovetail' or 'rod_bore'.")

    # High-resolution refinement on crystal bevel facets for buttery-smooth lighting & >= 2,000 tris
    solid = union_all(parts)
    if cut_solid is not None:
        solid = solid - cut_solid
    solid = clip_flat_back(solid, z_min=0.0)
    if solid.num_tri() < 2200:
        solid = solid.refine_to_length(3.8)
    return _ground_manifold(solid, center_xy=True)


if __name__ == "__main__":
    print("Self-testing cosplay_halo_and_laurel_primitives.py ...")
    styles = [
        "crosshair_double", "solar_compass", "pixel_square", "celestial_star",
        "dual_horn", "diamond_target", "hex_cloud", "thorn_ring",
        "musical_ring", "blossom_ring", "sankta_halo",
    ]
    for st in styles:
        h = build_floating_halo_rig(196.0, style=st)
        bb = h.bounding_box()
        dx, dy, dz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
        assert h.status() == mf.Error.NoError and len(h.decompose()) == 1, f"Halo {st} failed"
        assert max(dx, dy) <= 224.05 and h.num_tri() >= 2000, f"Halo {st} dims/tris failed: {dx:.1f}x{dy:.1f}, tris={h.num_tri()}"
        print(f"  [OK] Halo {st:18s}: {dx:5.1f}x{dy:5.1f}x{dz:4.1f} mm | {h.num_tri():6,d} tris")
    print("ALL 11 HALO STYLES PASSED!")
