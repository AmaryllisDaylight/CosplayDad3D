#!/usr/bin/env python3
"""
MW_99 Reusable Museum-Grade Hero Sculpting Engine (`@CosplayDad3D`)
===================================================================
Provides 100% orthographic, zero-skew, zero-seam `MW_99` mathematical sculpting
primitives for bespoke Genshin cosplay hero accessories:
  - Continuous C^2 CubicSpline boundary-to-boundary ribbons (`build_sculpted_ribbon_mm`)
  - Continuous zero-seam mirrored loops across X=0 (`mirror_loop_L_to_R`)
  - Exact orthogonal / radial faceted stars (`make_orthogonal_4pt_star_mm`, `make_radial_star_mm`)
  - Deep V-groove jewelry bezels & 4-facet gems (`make_beveled_diamond_bezel_mm`, `make_faceted_diamond_gem_mm`, `make_faceted_polygon_gem_mm`)
  - High-res domed beads, cabochons & prongs (`make_domed_bead_mm`)
  - MW_99 sculpted cross-section profiles (`prof_baroque_keel`, `prof_acanthus_blade`, `prof_fluted_loop`)
  - Curved 2-axis ergonomic dome / limb / mask / visor wrap (`apply_mw99_dome_wrap`)
  - Hidden 0.0mm front-visibility rear rigs (dead-flat Z=0 brooch/magnet/stitch rig & MW_99 diamond-roof clip bridges + closed Ø2.15mm eyelets)
  - Strict 0/0/0/0 watertight 2-manifold STL export + audit (`export_strict_hero_stl`)
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mirror_x(pts_mm) -> np.ndarray:
    arr = np.asarray(pts_mm, dtype=np.float64).copy()
    arr[..., 0] = -arr[..., 0]
    return arr


def mirror_loop_L_to_R(pts_L) -> np.ndarray:
    """Turn a Left half-curve ending at X=0 into ONE unbroken continuous symmetric curve Left -> X=0 -> Right."""
    arr = np.asarray(pts_L, dtype=np.float64)
    pts_R = mirror_x(arr[:-1][::-1])
    return np.vstack([arr, pts_R])


def eval_spline_paired(pts_a, pts_b, n_s: int = 120):
    A = np.asarray(pts_a, dtype=np.float64)
    B = np.asarray(pts_b, dtype=np.float64)
    assert len(A) == len(B), f"Paired curves mismatch: {len(A)} vs {len(B)}"
    mid = 0.5 * (A + B)
    diffs = np.diff(mid, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    t_ctrl = np.concatenate([[0.0], np.cumsum(seg_len)])
    t_ctrl /= max(t_ctrl[-1], 1e-9)

    cs_ax = CubicSpline(t_ctrl, A[:, 0], bc_type="natural")
    cs_ay = CubicSpline(t_ctrl, A[:, 1], bc_type="natural")
    cs_bx = CubicSpline(t_ctrl, B[:, 0], bc_type="natural")
    cs_by = CubicSpline(t_ctrl, B[:, 1], bc_type="natural")

    s_vals = np.linspace(0.0, 1.0, n_s)
    return s_vals, np.column_stack([cs_ax(s_vals), cs_ay(s_vals)]), np.column_stack([cs_bx(s_vals), cs_by(s_vals)])


def build_sculpted_ribbon_mm(
    L_mm,
    R_mm,
    profile_fn,
    n_s: int = 120,
    n_u: int = 40,
    z_base: float = -2.2,
    min_tip_w_mm: float = 0.55,
    draft_inset: float = 0.012,
    uniform_u: bool = False,
    name: str = "ribbon",
) -> mf.Manifold:
    s_vals, PL, PR = eval_spline_paired(L_mm, R_mm, n_s=n_s)
    vec = PR - PL
    w_arr = np.hypot(vec[:, 0], vec[:, 1])
    for i in range(n_s):
        if w_arr[i] < min_tip_w_mm:
            j = i
            while j < n_s - 1 and w_arr[j] < 0.08:
                j += 1
            if w_arr[j] < 0.08:
                j = i
                while j > 0 and w_arr[j] < 0.08:
                    j -= 1
            d = vec[j] / (w_arr[j] + 1e-12)
            mid = 0.5 * (PL[i] + PR[i])
            PL[i] = mid - 0.5 * min_tip_w_mm * d
            PR[i] = mid + 0.5 * min_tip_w_mm * d
            vec[i] = PR[i] - PL[i]
            w_arr[i] = min_tip_w_mm

    if uniform_u:
        u_lin = np.linspace(0.0, 1.0, n_u)
        u_cos = 0.5 * (1.0 - np.cos(u_lin * math.pi))
        u_top = 0.65 * u_lin + 0.35 * u_cos
    else:
        u_top = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_u)))
    u_top_drafted = draft_inset + (1.0 - 2.0 * draft_inset) * u_top

    K = n_u + 2
    verts = np.zeros((n_s * K, 3), dtype=np.float64)
    for i in range(n_s):
        s, w, pL, pR = s_vals[i], w_arr[i], PL[i], PR[i]
        z_top = np.maximum(np.asarray(profile_fn(s, u_top, w), dtype=np.float64), z_base + 0.45)
        base = i * K
        verts[base, 0:2], verts[base, 2] = pL, z_base
        verts[base + 1 : base + 1 + n_u, 0] = (1.0 - u_top_drafted) * pL[0] + u_top_drafted * pR[0]
        verts[base + 1 : base + 1 + n_u, 1] = (1.0 - u_top_drafted) * pL[1] + u_top_drafted * pR[1]
        verts[base + 1 : base + 1 + n_u, 2] = z_top
        verts[base + K - 1, 0:2], verts[base + K - 1, 2] = pR, z_base

    tris = []
    for i in range(n_s - 1):
        b0, b1 = i * K, (i + 1) * K
        for k in range(K):
            kn = (k + 1) % K
            tris.append((b0 + k, b1 + k, b1 + kn))
            tris.append((b0 + k, b1 + kn, b0 + kn))

    c_start_idx = len(verts)
    c_end_idx = c_start_idx + 1
    verts = np.vstack([
        verts,
        [0.5 * (PL[0, 0] + PR[0, 0]), 0.5 * (PL[0, 1] + PR[0, 1]), z_base + 0.18],
        [0.5 * (PL[-1, 0] + PR[-1, 0]), 0.5 * (PL[-1, 1] + PR[-1, 1]), z_base + 0.18],
    ])
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_start_idx, k, kn))
    be = (n_s - 1) * K
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_end_idx, be + kn, be + k))

    tris = np.asarray(tris, dtype=np.int32)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    if np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) < 0:
        tris = tris[:, [0, 2, 1]]

    solid = mf.Manifold(mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32)))
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Ribbon '{name}' failed manifold check: {solid.status()}")
    return solid


def build_closed_ring_ribbon_mm(
    inner_pts: np.ndarray,
    outer_pts: np.ndarray,
    profile_fn,
    n_u: int = 36,
    z_base: float = -2.2,
    draft_inset: float = 0.012,
    name: str = "closed_ring",
) -> mf.Manifold:
    """
    Build a 100% seamless CLOSED ring/frame ribbon (e.g., ship wheel rim, circular sakura halo,
    octagonal bezel, oval mirror frame) from matched closed arrays `inner_pts` and `outer_pts` (N x 2)!
    Zero end caps, zero seam edges!
    """
    PL = np.asarray(inner_pts, dtype=np.float64)
    PR = np.asarray(outer_pts, dtype=np.float64)
    N = len(PL)
    assert len(PR) == N and N >= 12
    u_top = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_u)))
    u_top_d = draft_inset + (1.0 - 2.0 * draft_inset) * u_top

    K = n_u + 2
    verts = np.zeros((N * K, 3), dtype=np.float64)
    for i in range(N):
        s = i / float(N)
        pL, pR = PL[i], PR[i]
        w = float(np.hypot(pR[0] - pL[0], pR[1] - pL[1]))
        z_top = np.maximum(np.asarray(profile_fn(s, u_top, w), dtype=np.float64), z_base + 0.45)
        base = i * K
        verts[base, 0:2], verts[base, 2] = pL, z_base
        verts[base + 1 : base + 1 + n_u, 0] = (1.0 - u_top_d) * pL[0] + u_top_d * pR[0]
        verts[base + 1 : base + 1 + n_u, 1] = (1.0 - u_top_d) * pL[1] + u_top_d * pR[1]
        verts[base + 1 : base + 1 + n_u, 2] = z_top
        verts[base + K - 1, 0:2], verts[base + K - 1, 2] = pR, z_base

    tris = []
    for i in range(N):
        inext = (i + 1) % N
        b0, b1 = i * K, inext * K
        for k in range(K):
            kn = (k + 1) % K
            tris.append((b0 + k, b1 + k, b1 + kn))
            tris.append((b0 + k, b1 + kn, b0 + kn))

    tris = np.asarray(tris, dtype=np.int32)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    if np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) < 0:
        tris = tris[:, [0, 2, 1]]

    solid = mf.Manifold(mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32)))
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Closed ring '{name}' failed manifold check: {solid.status()}")
    return solid


def make_prism_from_rings(rings_xy, rings_z, close_top_pt=None, close_bot_pt=None, name="ring_solid") -> mf.Manifold:
    N = len(rings_xy[0])
    verts = []
    for r_xy, r_z in zip(rings_xy, rings_z):
        r_xy = np.asarray(r_xy, dtype=np.float64)
        z_col = np.full(N, float(r_z)) if np.ndim(r_z) == 0 else np.asarray(r_z, dtype=np.float64)
        for k in range(N):
            verts.append([r_xy[k, 0], r_xy[k, 1], z_col[k]])

    tris = []
    for r in range(len(rings_xy) - 1):
        b0, b1 = r * N, (r + 1) * N
        for k in range(N):
            kn = (k + 1) % N
            tris.append((b0 + k, b0 + kn, b1 + kn))
            tris.append((b0 + k, b1 + kn, b1 + k))

    bot_idx = len(verts)
    c0 = np.mean(rings_xy[0], axis=0)
    verts.append(list(close_bot_pt) if close_bot_pt is not None else [c0[0], c0[1], float(np.mean(rings_z[0]))])
    for k in range(N):
        kn = (k + 1) % N
        tris.append((bot_idx, kn, k))

    top_idx = len(verts)
    last_b = (len(rings_xy) - 1) * N
    c1 = np.mean(rings_xy[-1], axis=0)
    verts.append(list(close_top_pt) if close_top_pt is not None else [c1[0], c1[1], float(np.mean(rings_z[-1]))])
    for k in range(N):
        kn = (k + 1) % N
        tris.append((top_idx, last_b + k, last_b + kn))

    verts = np.asarray(verts, dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int32)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    if np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) < 0:
        tris = tris[:, [0, 2, 1]]

    solid = mf.Manifold(mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32)))
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Ring solid '{name}' failed manifold check: {solid.status()}")
    return solid


def make_orthogonal_4pt_star_mm(
    cx: float, cy: float,
    rx_arm: float, ry_top: float, ry_bot: float,
    vx_val: float, vy_val: float,
    z_base: float = -1.6, z_skirt: float = 2.2, z_valley: float = 4.4, z_apex: float = 9.8,
    rot_deg: float = 0.0,
    name: str = "ortho_star",
) -> mf.Manifold:
    poly = np.array([
        [0.0, ry_top], [-vx_val, vy_val], [-rx_arm, 0.0], [-vx_val, -vy_val],
        [0.0, -ry_bot], [vx_val, -vy_val], [rx_arm, 0.0], [vx_val, vy_val],
    ], dtype=np.float64)
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        poly = np.column_stack([c * poly[:, 0] - s * poly[:, 1], s * poly[:, 0] + c * poly[:, 1]])
    poly[:, 0] += cx
    poly[:, 1] += cy
    center = np.array([cx, cy], dtype=np.float64)
    p_base = center + 1.012 * (poly - center)
    z_ring = np.array([z_skirt if (k % 2 == 0) else z_valley for k in range(8)], dtype=np.float64)
    return make_prism_from_rings([p_base, poly], [z_base, z_ring], close_top_pt=[cx, cy, z_apex], close_bot_pt=[cx, cy, z_base], name=name)


def make_radial_star_mm(
    cx: float, cy: float, n_points: int,
    r_outer_even: float, r_outer_odd: float, r_valley: float,
    z_base: float = -1.6, z_skirt: float = 2.0, z_valley: float = 4.2, z_apex: float = 9.4,
    phase_deg: float = 90.0,
    name: str = "radial_star",
) -> mf.Manifold:
    """Exact radially symmetric faceted star (4, 5, 6, or 8 points, optional alternating long/short rays!)."""
    pts = []
    z_ring = []
    for k in range(2 * n_points):
        ang = math.radians(phase_deg) + k * (math.pi / n_points)
        if k % 2 == 0:
            idx = k // 2
            r = r_outer_even if (idx % 2 == 0) else r_outer_odd
            z_ring.append(z_skirt)
        else:
            r = r_valley
            z_ring.append(z_valley)
        pts.append([cx + r * math.cos(ang), cy + r * math.sin(ang)])
    poly = np.asarray(pts, dtype=np.float64)
    center = np.array([cx, cy], dtype=np.float64)
    return make_prism_from_rings(
        [center + 1.012 * (poly - center), poly],
        [z_base, np.asarray(z_ring, dtype=np.float64)],
        close_top_pt=[cx, cy, z_apex],
        close_bot_pt=[cx, cy, z_base],
        name=name,
    )


def make_beveled_diamond_bezel_mm(
    cx: float, cy: float,
    rx_out: float, ry_out: float,
    rx_rid: float, ry_rid: float,
    rx_grv: float, ry_grv: float,
    z_base=-1.6, z_skirt=2.6, z_ridge=9.6, z_groove=4.4, corner_chamfer=0.032, rot_deg: float = 0.0, name="bezel"
) -> mf.Manifold:
    def quad(rx, ry):
        q = np.array([[0, ry], [-rx, 0], [0, -ry], [rx, 0]], dtype=np.float64)
        if abs(rot_deg) > 1e-6:
            r = math.radians(rot_deg)
            c, s = math.cos(r), math.sin(r)
            q = np.column_stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1]])
        q[:, 0] += cx
        q[:, 1] += cy
        return q

    def expand_quad(pts, frac):
        out = []
        for i in range(4):
            pp, pc, pn = pts[(i - 1) % 4], pts[i], pts[(i + 1) % 4]
            out.append(pc + frac * (pp - pc))
            out.append(pc + frac * (pn - pc))
        return np.asarray(out, dtype=np.float64)

    o_mm = expand_quad(quad(rx_out, ry_out), corner_chamfer)
    r_mm = expand_quad(quad(rx_rid, ry_rid), corner_chamfer * 0.65)
    g_mm = expand_quad(quad(rx_grv, ry_grv), corner_chamfer * 0.45)
    c_mm = np.array([cx, cy], dtype=np.float64)
    return make_prism_from_rings(
        [c_mm + 1.01 * (o_mm - c_mm), o_mm, r_mm, g_mm],
        [z_base, z_skirt, z_ridge, z_groove],
        close_top_pt=[cx, cy, z_groove - 0.2],
        close_bot_pt=[cx, cy, z_base],
        name=name,
    )


def make_faceted_diamond_gem_mm(
    cx: float, cy: float, rx: float, ry: float,
    z_base=3.4, z_girdle=6.6, z_apex=11.8, rot_deg: float = 0.0, name="gem"
) -> mf.Manifold:
    g = np.array([[0, ry], [-rx, 0], [0, -ry], [rx, 0]], dtype=np.float64)
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        g = np.column_stack([c * g[:, 0] - s * g[:, 1], s * g[:, 0] + c * g[:, 1]])
    g[:, 0] += cx
    g[:, 1] += cy
    c = np.array([cx, cy], dtype=np.float64)
    return make_prism_from_rings([c + 1.03 * (g - c), g], [z_base, z_girdle], close_top_pt=[cx, cy, z_apex], close_bot_pt=[cx, cy, z_base], name=name)


def make_domed_bead_mm(cx: float, cy: float, rx: float, ry: float, z_base=-1.6, z_foot=2.4, z_peak=8.2, n_ang=36, n_rad=12, name="bead") -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    rings_xy = [
        np.column_stack([cx + rx * 1.015 * ca, cy + ry * 1.015 * sa]),
        np.column_stack([cx + rx * ca, cy + ry * sa]),
    ]
    rings_z = [z_base, z_foot]
    for k in range(1, n_rad):
        frac = k / float(n_rad)
        rings_xy.append(np.column_stack([cx + rx * math.cos(frac * math.pi * 0.5) * ca,
                                         cy + ry * math.cos(frac * math.pi * 0.5) * sa]))
        rings_z.append(z_foot + (z_peak - z_foot) * (math.sin(frac * math.pi * 0.5) ** 0.80))
    return make_prism_from_rings(rings_xy, rings_z, close_top_pt=[cx, cy, z_peak], close_bot_pt=[cx, cy, z_base], name=name)


# ---------------------------------------------------------------------------
# MW_99 Sculpted Cross-Section Profiles
# ---------------------------------------------------------------------------
def prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, ridge_u=0.50, power=0.68, sharpness=0.40):
    def fn(s, u, w_mm):
        zp = z_peak_fn(s) if callable(z_peak_fn) else z_peak_fn
        zf = z_foot(s) if callable(z_foot) else z_foot
        ru = ridge_u(s) if callable(ridge_u) else ridge_u
        d = np.where(u <= ru, (ru - u) / max(ru, 1e-4), (u - ru) / max(1.0 - ru, 1e-4))
        d = np.clip(d, 0.0, 1.0)
        d_k = np.sqrt(d * d + 0.0025) - math.sqrt(0.0025)
        d_k /= (math.sqrt(1.0 + 0.0025) - math.sqrt(0.0025))
        dome = np.power(np.maximum(0.0, 1.0 - d * d), power)
        keel = np.power(np.maximum(0.0, 1.0 - d_k), 1.12)
        return zf + (zp - zf) * ((1.0 - sharpness) * dome + sharpness * keel)
    return fn


def prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=5.4, u_val=0.50):
    """Velvety MW_99 concave U-flute between proud inner and outer specular lips!"""
    def fn(s, u, w_mm):
        zi = z_rim_in(s) if callable(z_rim_in) else z_rim_in
        zo = z_rim_out(s) if callable(z_rim_out) else z_rim_out
        zfl = z_floor(s) if callable(z_floor) else z_floor
        t_in = np.clip(u / u_val, 0.0, 1.0)
        d_in = np.clip(np.abs(t_in - 0.52) / 0.52, 0.0, 1.0)
        l_in = 0.72 * np.power(np.maximum(0.0, 1.0 - d_in * d_in), 0.65) + 0.28 * (1.0 - d_in)
        t_out = np.clip((u - u_val) / (1.0 - u_val), 0.0, 1.0)
        d_out = np.clip(np.abs(t_out - 0.48) / 0.52, 0.0, 1.0)
        l_out = 0.72 * np.power(np.maximum(0.0, 1.0 - d_out * d_out), 0.65) + 0.28 * (1.0 - d_out)
        z_twin = np.where(u <= u_val, z_foot + (zi - z_foot) * l_in, z_foot + (zo - z_foot) * l_out)
        edge_env = np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.45)
        z_fluted = np.maximum(z_twin, z_foot + (zfl - z_foot) * np.minimum(1.0, edge_env * 1.45))
        valley = np.exp(-0.5 * np.power((u - u_val) / 0.16, 2))
        return z_fluted * (1.0 - 0.34 * valley) + zfl * (0.34 * valley)
    return fn


def prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=8.5, ridge_u=0.44):
    """Swept MW_99 acanthus wing/feather blade with dramatic asymmetrical keel highlight."""
    def fn(s, u, w_mm):
        zp = z_peak_fn(s) if callable(z_peak_fn) else z_peak_fn
        ru = ridge_u(s) if callable(ridge_u) else ridge_u
        is_L = u <= ru
        d = np.where(is_L, (ru - u) / max(ru, 1e-4), (u - ru) / max(1.0 - ru, 1e-4))
        d = np.clip(d, 0.0, 1.0)
        d_k = np.sqrt(d * d + 0.0028) - math.sqrt(0.0028)
        d_k /= (math.sqrt(1.0 + 0.0028) - math.sqrt(0.0028))
        h_u = 0.58 * np.power(np.maximum(0.0, 1.0 - d * d), 0.70) + 0.42 * np.power(np.maximum(0.0, 1.0 - d_k), 1.05)
        h_l = 0.44 * np.power(np.maximum(0.0, 1.0 - d * d), 0.65) + 0.56 * np.power(np.maximum(0.0, 1.0 - d_k), 1.18)
        return np.where(is_L, z_foot_L + (zp - z_foot_L) * h_u, z_foot_R + (zp - z_foot_R) * h_l)
    return fn


def clip_flat_back_mm(m: mf.Manifold) -> mf.Manifold:
    clip = mf.Manifold.cube([600.0, 600.0, 160.0], center=False).translate([-300.0, -300.0, 0.0])
    return m ^ clip


# ---------------------------------------------------------------------------
# MW_99 Rear Mounting Rigs & 2-Axis Ergonomic Dome Wrap
# ---------------------------------------------------------------------------
def add_flat_brooch_rig_mm(
    m_flat: mf.Manifold,
    brooch_xy: tuple[float, float] | None = None,
    brooch_len: float = 26.0,
    brooch_axis: str = "x",
    magnets_xy: list[tuple[float, float, float]] | None = None,
    stitches_xy: list[tuple[float, float]] | None = None,
    hair_clip_xy: tuple[float, float] | None = None,
) -> mf.Manifold:
    """Dead-flat Z=0 hidden rear cosplay mounts (0 supports, 0 front breakthrough!)."""
    cutters = []
    if brooch_xy is not None:
        bx, by = brooch_xy
        sz = [brooch_len, 5.4, 2.2] if brooch_axis == "x" else [5.4, brooch_len, 2.2]
        cutters.append(mf.Manifold.cube(sz, center=True).translate([bx, by, 0.65]))
    if magnets_xy:
        for mx, my, dia in magnets_xy:
            cutters.append(mf.Manifold.cylinder(2.4, 0.5 * dia, 0.5 * dia, circular_segments=32).translate([mx, my, -0.50]))
    if stitches_xy:
        for sx, sy in stitches_xy:
            cutters.append(mf.Manifold.cube([2.2, 2.0, 2.8], center=True).translate([sx - 2.3, sy, 0.90]))
            cutters.append(mf.Manifold.cube([2.2, 2.0, 2.8], center=True).translate([sx + 2.3, sy, 0.90]))
            cutters.append(mf.Manifold.cube([6.8, 2.0, 1.35], center=True).translate([sx, sy, 1.65]))
    if hair_clip_xy is not None:
        hx, hy = hair_clip_xy
        cutters.append(mf.Manifold.cube([3.4, 7.6, 3.0], center=True).translate([hx - 4.4, hy, 1.00]))
        cutters.append(mf.Manifold.cube([3.4, 7.6, 3.0], center=True).translate([hx + 4.4, hy, 1.00]))
        cutters.append(mf.Manifold.cube([12.2, 7.6, 1.9], center=True).translate([hx, hy, 2.15]))
    if not cutters:
        return m_flat
    return m_flat - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)


def make_mw99_rear_bridge_mm(
    cx: float, cy: float,
    tun_w: float = 10.4, tun_h: float = 2.6, length: float = 11.5,
    axis: str = "y", with_eyelets: bool = True,
) -> mf.Manifold:
    """MW_99 45-deg self-supporting diamond-roof clip/strap tunnel + optional closed Ø2.15mm sew-in eyelets."""
    w_out = tun_w + 4.4
    z_bot = -(tun_h + 2.6)
    block = mf.Manifold.cube([w_out, length, abs(z_bot) + 2.2], center=False).translate([-0.5 * w_out, -0.5 * length, z_bot])
    hw, z0, roof = 0.5 * tun_w, z_bot + 1.5, min(1.5, 0.35 * tun_w)
    poly = [(-hw, z0), (hw, z0), (hw, z0 + tun_h), (hw - roof, z0 + tun_h + roof), (-hw + roof, z0 + tun_h + roof), (-hw, z0 + tun_h)]
    cut = mf.Manifold.extrude(mf.CrossSection([poly]), length + 4.0).translate([0.0, 0.0, -0.5 * (length + 4.0)]).rotate([90.0, 0.0, 0.0])
    m = block - cut
    if with_eyelets:
        eye = mf.Manifold.cylinder(2.4, 2.3, 2.3, circular_segments=20) - mf.Manifold.cylinder(3.2, 1.08, 1.08, circular_segments=20).translate([0.0, 0.0, -0.4])
        m = m + eye.translate([-0.5 * w_out - 1.1, 0.0, z_bot + 1.0]) + eye.translate([0.5 * w_out + 1.1, 0.0, z_bot + 1.0])
    if axis == "x":
        m = m.rotate([0.0, 0.0, 90.0])
    return m.translate([cx, cy, 0.0])


def apply_mw99_dome_wrap(
    m_flat: mf.Manifold,
    r_horiz: float = 82.0,
    r_vert: float | None = 130.0,
    bridges: list[tuple[float, float, float, float, float, str]] | None = None,
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """
    Wrap a flat sculpted hero onto an anatomical 2-axis dome (or 1-axis cylinder if r_vert=None)
    using MW_99's exact Orthonormal Parallel-Frame mapping! Always rests Face-UP (+Z) on Z=0!
    """
    base = m_flat
    if bridges:
        brs = [make_mw99_rear_bridge_mm(cx, cy, tw, th, ln, ax, with_eyelets=True) for (cx, cy, tw, th, ln, ax) in bridges]
        base = mf.Manifold.batch_boolean([m_flat] + brs, mf.OpType.Add)

    def warp_fn(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        theta = x / r_horiz
        ct, st = math.cos(theta), math.sin(theta)
        if r_vert is None:
            r = r_horiz + z
            return [r * st, y, r * ct - r_horiz]
        phi = y / r_vert
        cp, sp = math.cos(phi), math.sin(phi)
        r_lat = r_horiz - r_vert * (1.0 - cp)
        return [r_lat * st + z * cp * st, r_vert * sp + z * sp, r_lat * ct - r_horiz + z * cp * ct]

    warped = base.refine_to_length(max_edge_mm).warp(warp_fn)
    bb = warped.bounding_box()
    return warped.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ---------------------------------------------------------------------------
# Strict Watertight Binary STL Export & Audit (`0/0/0/0`, `islands == 1`)
# ---------------------------------------------------------------------------
def _weld_slivers(verts: np.ndarray, faces: np.ndarray):
    v32 = verts.astype(np.float32).astype(np.float64)
    vq = np.round(v32 * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_new = v32[idx_first]
    f_new = inv[faces]
    keep = (f_new[:, 0] != f_new[:, 1]) & (f_new[:, 1] != f_new[:, 2]) & (f_new[:, 2] != f_new[:, 0])
    return v_new, f_new[keep].astype(np.uint32)


def _write_bin_stl(stl_path: Path, verts: np.ndarray, faces: np.ndarray, hdr_txt="CosplayDad3D MW99 Hero"):
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    fn = np.divide(fn, np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12))
    dt = np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("a", "<u2")])
    out = np.zeros(len(faces), dtype=dt)
    out["n"], out["v0"], out["v1"], out["v2"] = fn.astype(np.float32), v0.astype(np.float32), v1.astype(np.float32), v2.astype(np.float32)
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(stl_path, "wb") as fp:
        fp.write(hdr_txt.encode("ascii", errors="ignore")[:79].ljust(80, b"\x00"))
        fp.write(struct.pack("<I", len(faces)))
        fp.write(out.tobytes())


def export_strict_hero_stl(m: mf.Manifold, out_path: Path, expected_islands: int = 1) -> dict:
    bb = m.bounding_box()
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    if expected_islands == 1:
        decs = sorted(m.decompose(), key=lambda x: x.volume(), reverse=True)
        if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.005 for d in decs[1:]):
            m = decs[0]

    mm = m.to_mesh()
    v_w, f_w = _weld_slivers(np.asarray(mm.vert_properties[:, :3], dtype=np.float64), np.asarray(mm.tri_verts, dtype=np.uint32))
    _write_bin_stl(out_path, v_w, f_w)
    audit = audit_stl_watertight(out_path)
    if not audit["is_closed_manifold"]:
        if audit["nonmanifold_edges"] > 0 and audit["open_edges"] == 0:
            audit = unpinch_stl_kissing_edges(out_path)
        if not audit["is_closed_manifold"]:
            m2 = mf.Manifold(mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=f_w.astype(np.uint32)))
            for eps in (0.0, 1e-4, 5e-4, 2e-3, 5e-3, 1.5e-2, 3e-2):
                mm2 = (m2.simplify(eps) if eps > 0 else m2).to_mesh()
                v2, f2 = _weld_slivers(np.asarray(mm2.vert_properties[:, :3], dtype=np.float64), np.asarray(mm2.tri_verts, dtype=np.uint32))
                _write_bin_stl(out_path, v2, f2)
                audit = audit_stl_watertight(out_path)
                if audit["is_closed_manifold"]:
                    break

    tm = trimesh.load(out_path, force="mesh")
    islands = len(tm.split(only_watertight=False))
    dims = tm.bounds[1] - tm.bounds[0]
    pla_g = (abs(tm.volume) / 1000.0) * 1.05
    rep = {
        "file": out_path.name,
        "dims_mm": (round(float(dims[0]), 2), round(float(dims[1]), 2), round(float(dims[2]), 2)),
        "triangles": audit["triangles"],
        "est_pla_g": round(pla_g, 2),
        "open_edges": audit["open_edges"],
        "nonmanifold_edges": audit["nonmanifold_edges"],
        "degenerate_tris": audit["degenerate_tris"],
        "flipped_edges": audit["flipped_edges"],
        "islands": islands,
        "is_closed_manifold": audit["is_closed_manifold"],
    }
    if not audit["is_closed_manifold"] or islands != expected_islands:
        raise RuntimeError(f"HERO QA FAILED on {out_path.name}: {rep} (expected islands={expected_islands})")
    print(f"  [HERO PASS] {out_path.name:62s} | {dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f}mm | {audit['triangles']:7,d} tris | ~{pla_g:5.1f}g | 0/0/0/0")
    return rep
