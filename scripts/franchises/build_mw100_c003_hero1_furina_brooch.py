#!/usr/bin/env python3
"""
MW_100-C003 Furina — Signature Hero #1 (v3 — True Orthographic Bilateral Symmetry!)
==================================================================================
Stacked 90-Degree Orthogonal 4-Point Stars & Concave-Fluted Oval Crescent Teardrop Bow Medallion.

v3 Orthographic De-Skew Master Upgrade:
  - Eliminates all oblique-camera perspective shear from the flat-lay photo by authoring
    the ENTIRE geometry directly in exact orthographic millimeters centered on `X = 0`!
  - Top Star & Mid Sapphire Star are 100% bilaterally symmetric **90-degree right-angle
    orthogonal 4-point compass stars** (`North / South / East / West` perpendicular spikes,
    45-deg crisp concave valleys, razor-sharp 8-facet beveled planes) + tucked 3rd peeking
    horizontal flare star layer between them (matching DokiDoki's straight-on back-bow photo!).
  - Outer Crescent Cradle & Nested Inner Teardrop are 100% bilaterally symmetric **graceful
    ovals** around `X = 0`, featuring `MW_99`'s silky **concave U-fluted lower crescent sweep**
    and a clean symmetric `8.0 mm` open crescent daylight window beneath the teardrop bezel.
  - Inside the gently domed recessed oval basin sit crisp raised 3D **Hydro-wave crescent swirls**
    and a pearl droplet highlight.
  - Exports BOTH strictly watertight `0/0/0/0` 1-island STLs to `C003_Furina_Accessories/05_Final_STL_Under500k/`:
      1. `MW100_C003_H01a_Furina_StarScroll_Bow_Brooch_Flat_Rigged_x1_mm.stl` (Dead-flat Z=0, 0 supports)
      2. `MW100_C003_H01b_Furina_StarScroll_Bow_Brooch_Curved_MW99_x1_mm.stl` (`MW_99` 2-axis dome wrap + bridges)
"""

from __future__ import annotations

import math
import struct
import sys
import time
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
from path_config import find_drive_root


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mirror_x(pts_mm) -> np.ndarray:
    arr = np.asarray(pts_mm, dtype=np.float64).copy()
    arr[..., 0] = -arr[..., 0]
    return arr


def eval_spline_paired(pts_a, pts_b, n_s: int = 140):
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
    PA = np.column_stack([cs_ax(s_vals), cs_ay(s_vals)])
    PB = np.column_stack([cs_bx(s_vals), cs_by(s_vals)])
    return s_vals, PA, PB


# ---------------------------------------------------------------------------
# MW_99 Core Primitives (Direct Millimeter Coordinates!)
# ---------------------------------------------------------------------------
def build_sculpted_ribbon_mm(
    L_mm,
    R_mm,
    profile_fn,
    n_s: int = 140,
    n_u: int = 48,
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
        theta = np.linspace(0.0, math.pi, n_u)
        u_top = 0.5 * (1.0 - np.cos(theta))
    u_top_drafted = draft_inset + (1.0 - 2.0 * draft_inset) * u_top

    K = n_u + 2
    verts = np.zeros((n_s * K, 3), dtype=np.float64)
    for i in range(n_s):
        s = s_vals[i]
        w = w_arr[i]
        pL = PL[i]
        pR = PR[i]
        z_top = np.asarray(profile_fn(s, u_top, w), dtype=np.float64)
        z_top = np.maximum(z_top, z_base + 0.45)

        base = i * K
        verts[base, 0:2] = pL
        verts[base, 2] = z_base
        verts[base + 1 : base + 1 + n_u, 0] = (1.0 - u_top_drafted) * pL[0] + u_top_drafted * pR[0]
        verts[base + 1 : base + 1 + n_u, 1] = (1.0 - u_top_drafted) * pL[1] + u_top_drafted * pR[1]
        verts[base + 1 : base + 1 + n_u, 2] = z_top
        verts[base + K - 1, 0:2] = pR
        verts[base + K - 1, 2] = z_base

    tris = []
    for i in range(n_s - 1):
        b0 = i * K
        b1 = (i + 1) * K
        for k in range(K):
            kn = (k + 1) % K
            tris.append((b0 + k, b1 + k, b1 + kn))
            tris.append((b0 + k, b1 + kn, b0 + kn))

    c_start_idx = len(verts)
    c_start = np.array([0.5 * (PL[0, 0] + PR[0, 0]), 0.5 * (PL[0, 1] + PR[0, 1]), z_base + 0.18])
    c_end_idx = c_start_idx + 1
    c_end = np.array([0.5 * (PL[-1, 0] + PR[-1, 0]), 0.5 * (PL[-1, 1] + PR[-1, 1]), z_base + 0.18])
    verts = np.vstack([verts, c_start, c_end])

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


def make_prism_from_rings(rings_xy, rings_z, close_top_pt=None, close_bot_pt=None, name="ring_solid") -> mf.Manifold:
    n_rings = len(rings_xy)
    N = len(rings_xy[0])
    verts = []
    for r_xy, r_z in zip(rings_xy, rings_z):
        r_xy = np.asarray(r_xy, dtype=np.float64)
        z_col = np.full(N, float(r_z)) if np.ndim(r_z) == 0 else np.asarray(r_z, dtype=np.float64)
        for k in range(N):
            verts.append([r_xy[k, 0], r_xy[k, 1], z_col[k]])

    tris = []
    for r in range(n_rings - 1):
        b0 = r * N
        b1 = (r + 1) * N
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
    last_b = (n_rings - 1) * N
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
    z_base: float = -1.6, z_skirt: float = 2.4, z_valley: float = 4.6, z_apex: float = 10.6,
    name: str = "ortho_star",
) -> mf.Manifold:
    """
    Exact 90-degree orthogonal 4-point faceted compass star!
    Arms strictly along +Y (North), -X (West), -Y (South), +X (East) -> exact right angles!
    Inner valleys symmetric at (±vx_val, cy ± vy_val).
    """
    poly = np.array([
        [cx, cy + ry_top],        # 0: North (90 deg)
        [cx - vx_val, cy + vy_val],  # 1: NW valley
        [cx - rx_arm, cy],        # 2: West (180 deg)
        [cx - vx_val, cy - vy_val],  # 3: SW valley
        [cx, cy - ry_bot],        # 4: South (270 deg)
        [cx + vx_val, cy - vy_val],  # 5: SE valley
        [cx + rx_arm, cy],        # 6: East (0 deg)
        [cx + vx_val, cy + vy_val],  # 7: NE valley
    ], dtype=np.float64)
    c = np.array([cx, cy], dtype=np.float64)
    p_base = c + 1.012 * (poly - c)
    z_ring = np.array([z_skirt if (k % 2 == 0) else z_valley for k in range(8)], dtype=np.float64)
    return make_prism_from_rings(
        [p_base, poly],
        [z_base, z_ring],
        close_top_pt=[cx, cy, z_apex],
        close_bot_pt=[cx, cy, z_base],
        name=name,
    )


def make_beveled_diamond_bezel_mm(
    cx: float, cy: float,
    rx_out: float, ry_out: float,
    rx_rid: float, ry_rid: float,
    rx_grv: float, ry_grv: float,
    z_base=-1.6, z_skirt=2.8, z_ridge=10.2, z_groove=4.6, corner_chamfer=0.032, name="bezel"
) -> mf.Manifold:
    def quad(rx, ry):
        return np.array([[cx, cy + ry], [cx - rx, cy], [cx, cy - ry], [cx + rx, cy]], dtype=np.float64)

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
    o_base = c_mm + 1.01 * (o_mm - c_mm)
    return make_prism_from_rings(
        [o_base, o_mm, r_mm, g_mm],
        [z_base, z_skirt, z_ridge, z_groove],
        close_top_pt=[cx, cy, z_groove - 0.2],
        close_bot_pt=[cx, cy, z_base],
        name=name,
    )


def make_faceted_diamond_gem_mm(
    cx: float, cy: float, rx: float, ry: float,
    z_base=3.8, z_girdle=7.0, z_apex=12.6, name="gem"
) -> mf.Manifold:
    g = np.array([[cx, cy + ry], [cx - rx, cy], [cx, cy - ry], [cx + rx, cy]], dtype=np.float64)
    c = np.array([cx, cy], dtype=np.float64)
    return make_prism_from_rings(
        [c + 1.03 * (g - c), g],
        [z_base, z_girdle],
        close_top_pt=[cx, cy, z_apex],
        close_bot_pt=[cx, cy, z_base],
        name=name,
    )


def make_domed_bead_mm(cx: float, cy: float, rx: float, ry: float, z_base=-1.6, z_foot=2.8, z_peak=8.8, n_ang=40, n_rad=14, name="bead") -> mf.Manifold:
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
def prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, ridge_u=0.50, power=0.68, sharpness=0.40):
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


def prof_fluted_symmetric_oval_cradle():
    """
    MW_99 Signature Fluted Baroque Oval Cradle Profile for ONE CONTINUOUS SYMMETRIC RIBBON!
    s=0 -> top-left apex, s=0.5 -> bottom oval keel (X=0), s=1.0 -> top-right apex!
    """
    def fn(s, u, w_mm):
        # Symmetric arc parameter: 0 at both top apexes, 1.0 dead-center at bottom oval keel!
        ss = 1.0 - abs(2.0 * s - 1.0)
        zf = 2.0
        swell = smoothstep(0.18, 0.72, ss)
        z_in_pk = 6.6 + 3.0 * swell
        z_out_pk = 6.4 + 3.4 * swell

        flute_env = smoothstep(0.32, 0.58, ss)
        u_val = 0.50

        t_in = np.clip(u / u_val, 0.0, 1.0)
        d_in = np.clip(np.abs(t_in - 0.52) / 0.52, 0.0, 1.0)
        lobe_in = 0.72 * np.power(np.maximum(0.0, 1.0 - d_in * d_in), 0.65) + 0.28 * (1.0 - d_in)

        t_out = np.clip((u - u_val) / (1.0 - u_val), 0.0, 1.0)
        d_out = np.clip(np.abs(t_out - 0.48) / 0.52, 0.0, 1.0)
        lobe_out = 0.72 * np.power(np.maximum(0.0, 1.0 - d_out * d_out), 0.65) + 0.28 * (1.0 - d_out)

        z_twin = np.where(u <= u_val, zf + (z_in_pk - zf) * lobe_in, zf + (z_out_pk - zf) * lobe_out)
        z_flute_floor = 4.6 + 1.5 * swell
        edge_env = np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.45)
        z_fluted = np.maximum(z_twin, zf + (z_flute_floor - zf) * np.minimum(1.0, edge_env * 1.45))
        valley_dip = np.exp(-0.5 * np.power((u - u_val) / 0.16, 2))
        z_fluted = z_fluted * (1.0 - 0.34 * valley_dip) + z_flute_floor * (0.34 * valley_dip)

        d_s = np.abs(u - 0.50) / 0.50
        z_single = zf + (0.5 * (z_in_pk + z_out_pk) - zf) * (0.62 * np.power(np.maximum(0.0, 1.0 - d_s * d_s), 0.68) + 0.38 * (1.0 - d_s))
        return flute_env * z_fluted + (1.0 - flute_env) * z_single
    return fn


def _mirror_loop_L_to_R(pts_L: np.ndarray) -> np.ndarray:
    """Turn a Left half-curve ending at X=0 into ONE continuous symmetric curve Left -> Bottom(X=0) -> Right!"""
    pts_R = mirror_x(pts_L[:-1][::-1])
    return np.vstack([pts_L, pts_R])


# ---------------------------------------------------------------------------
# Assemble True-Orthographic Symmetric Furina Hero #1 Relief (`X = 0` Axis!)
# ---------------------------------------------------------------------------
def build_furina_hero1_flat_v3() -> mf.Manifold:
    parts = []

    # =========================================================================
    # 1. TOP 90-DEGREE ORTHOGONAL 4-POINT STAR CROWN (`X = 0, Y = +45.0 mm`)
    # =========================================================================
    m_star1 = make_orthogonal_4pt_star_mm(
        cx=0.0, cy=45.0,
        rx_arm=18.5, ry_top=18.5, ry_bot=16.0,
        vx_val=5.5, vy_val=5.5,
        z_base=-1.35, z_skirt=2.4, z_valley=5.0, z_apex=10.8,
        name="star1_top_ortho",
    )
    # Proud symmetric vertical diamond center facet table right on Star 1
    m_star1_tbl = make_faceted_diamond_gem_mm(
        cx=0.0, cy=45.0, rx=5.2, ry=6.8,
        z_base=4.5, z_girdle=8.8, z_apex=11.6,
        name="star1_table",
    )
    parts.extend([m_star1, m_star1_tbl])

    # =========================================================================
    # 2. SUBTLE DIAGONAL ACCENT RAYS TUCKED BEHIND STAR 1 & STAR 2 (`X = 0, Y = +33.5 mm`)
    #    (Rotates 45 deg so sleek diagonal sunburst flares peek between the two 90-deg stars!)
    # =========================================================================
    diag_r = 12.6
    diag_v = 5.4
    ang_d = np.linspace(math.pi / 4.0, math.pi / 4.0 + 2.0 * math.pi, 8, endpoint=False)
    poly_diag = np.array([
        [diag_r * math.cos(a) if k % 2 == 0 else diag_v * math.cos(a),
         33.5 + (diag_r * math.sin(a) if k % 2 == 0 else diag_v * math.sin(a))]
        for k, a in enumerate(ang_d)
    ], dtype=np.float64)
    c_diag = np.array([0.0, 33.5], dtype=np.float64)
    m_star_diag = make_prism_from_rings(
        [c_diag + 1.012 * (poly_diag - c_diag), poly_diag],
        [-1.50, np.array([2.0 if k % 2 == 0 else 4.0 for k in range(8)])],
        close_top_pt=[0.0, 33.5, 8.2],
        close_bot_pt=[0.0, 33.5, -1.50],
        name="star_diag_rays",
    )
    parts.append(m_star_diag)

    # =========================================================================
    # 3. LOWER 90-DEGREE ORTHOGONAL SAPPHIRE STAR (`X = 0, Y = +23.5 mm`)
    # =========================================================================
    m_star2 = make_orthogonal_4pt_star_mm(
        cx=0.0, cy=23.5,
        rx_arm=20.0, ry_top=14.0, ry_bot=13.5,
        vx_val=6.4, vy_val=6.0,
        z_base=-1.60, z_skirt=2.2, z_valley=4.6, z_apex=8.8,
        name="star2_sapphire_ortho",
    )
    # Central vertical kite-diamond sapphire bezel (deep crisp V-groove!) + 4 corner prongs + 4-facet gem
    m_saph_bez = make_beveled_diamond_bezel_mm(
        cx=0.0, cy=23.5,
        rx_out=6.8, ry_out=9.4,
        rx_rid=5.4, ry_rid=7.8,
        rx_grv=4.0, ry_grv=6.0,
        z_base=-1.65, z_skirt=2.8, z_ridge=10.2, z_groove=4.6,
        name="sapphire_bezel",
    )
    m_saph_gem = make_faceted_diamond_gem_mm(
        cx=0.0, cy=23.5, rx=3.7, ry=5.6,
        z_base=3.8, z_girdle=7.0, z_apex=12.6,
        name="sapphire_gem",
    )
    prongs = [
        make_domed_bead_mm(px, py, rx=1.2, ry=1.2, z_base=3.0, z_foot=6.2, z_peak=10.8, n_ang=20, n_rad=8, name=f"prong_{i}")
        for i, (px, py) in enumerate([(0.0, 31.3), (-5.4, 23.5), (0.0, 15.7), (5.4, 23.5)])
    ]
    parts.extend([m_star2, m_saph_bez, m_saph_gem] + prongs)

    # =========================================================================
    # 4. SYMMETRIC OPENWORK OVAL HALO RING COLLAR (SINGLE UNBROKEN RIBBON — 0 X=0 SEAM!)
    # =========================================================================
    halo_L_in = np.array([
        [-5.2, 21.0],
        [-9.8, 15.0],
        [-10.4, 7.6],
        [-6.8, 1.2],
        [0.0, -1.2],
    ])
    halo_L_out = np.array([
        [-9.8, 22.0],
        [-15.2, 15.2],
        [-15.6, 6.6],
        [-10.6, -1.6],
        [0.0, -4.6],
    ])
    m_halo = build_sculpted_ribbon_mm(
        _mirror_loop_L_to_R(halo_L_in),
        _mirror_loop_L_to_R(halo_L_out),
        prof_baroque_keel(z_foot=1.9, z_peak_fn=lambda s: 7.2 - 0.5 * (1.0 - abs(2.0 * s - 1.0)), ridge_u=0.50, power=0.66, sharpness=0.38),
        n_s=168, n_u=40, z_base=-1.75, name="halo_ring_continuous",
    )

    # Slender centered throat stem linking Star2 bottom into Teardrop top apex + crisp domed collar jewel!
    stem_L = np.array([[-2.8, 14.0], [-2.5, 6.2], [-2.4, -2.5]])
    m_stem = build_sculpted_ribbon_mm(
        stem_L, mirror_x(stem_L),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.4 + 0.6 * math.sin(s * math.pi), ridge_u=0.50, power=0.70, sharpness=0.25),
        n_s=44, n_u=28, z_base=-1.85, name="throat_stem",
    )
    m_throat_stud = make_domed_bead_mm(0.0, 8.6, rx=3.1, ry=3.1, z_base=-1.4, z_foot=3.2, z_peak=8.6, name="throat_stud")
    parts.extend([m_halo, m_stem, m_throat_stud])

    # =========================================================================
    # 5. SYMMETRIC GRAND OUTER OVAL CRESCENT CRADLE (SINGLE UNBROKEN RIBBON — 0 X=0 SEAM!)
    # =========================================================================
    cradle_L_in = np.array([
        [-1.8, 0.2],      # Starts cleanly inside collar keystone (-X), 0 X=0 kissing seam!
        [-9.2, -7.5],
        [-16.2, -19.5],
        [-18.6, -32.5],
        [-15.8, -44.2],
        [-8.8, -50.8],
        [0.0, -52.6],     # Unbroken bottom oval window apex on X=0!
    ])
    cradle_L_out = np.array([
        [-4.2, 1.4],
        [-12.2, -6.8],
        [-20.2, -19.5],
        [-23.6, -34.0],   # Full graceful symmetric oval width (`47.2 mm` total!)
        [-20.8, -48.0],
        [-11.8, -57.6],
        [0.0, -60.4],     # Unbroken bottom oval keel on X=0 (`7.8 mm` wide fluted bottom rim!)
    ])
    m_cradle = build_sculpted_ribbon_mm(
        _mirror_loop_L_to_R(cradle_L_in),
        _mirror_loop_L_to_R(cradle_L_out),
        prof_fluted_symmetric_oval_cradle(),
        n_s=240, n_u=52, z_base=-1.95, uniform_u=True, name="oval_cradle_continuous",
    )
    # Crisp symmetrical top apex spear-keystone closing the top point of the oval cleanly!
    apex_cap = make_faceted_diamond_gem_mm(cx=0.0, cy=-0.8, rx=4.8, ry=5.2, z_base=-1.90, z_girdle=5.2, z_apex=8.2, name="oval_top_keystone")
    parts.extend([m_cradle, apex_cap])

    # =========================================================================
    # 6. SYMMETRIC NESTED POINTED-OVAL INNER BEZEL (SINGLE UNBROKEN RIBBON — 0 X=0 SEAM!)
    # =========================================================================
    td_L_out = np.array([
        [-1.8, 0.4],
        [-8.4, -7.2],
        [-14.8, -19.0],
        [-16.4, -30.5],   # Symmetric oval max width (`32.8 mm`)
        [-12.6, -39.6],
        [-6.2, -43.6],
        [0.0, -44.4],     # Unbroken symmetric rounded oval bottom on X=0!
    ])
    td_L_in = np.array([
        [-1.0, -3.2],
        [-6.2, -10.0],
        [-11.6, -20.0],
        [-13.0, -30.0],
        [-9.6, -37.2],
        [-4.6, -40.4],
        [0.0, -41.0],
    ])
    m_td = build_sculpted_ribbon_mm(
        _mirror_loop_L_to_R(td_L_in),
        _mirror_loop_L_to_R(td_L_out),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.6 + 0.8 * math.sin(s * math.pi), ridge_u=0.48, power=0.64, sharpness=0.42),
        n_s=220, n_u=44, z_base=-2.05, name="oval_bezel_continuous",
    )

    # Gently domed recessed oval enamel basin (embeds cleanly into bezel midline!)
    td_L_mid = 0.55 * td_L_in + 0.45 * td_L_out
    td_L_mid_top = np.vstack([[0.0, -1.2], td_L_mid])
    m_basin = build_sculpted_ribbon_mm(
        td_L_mid_top, mirror_x(td_L_mid_top),
        profile_fn=lambda s, u, w: (
            3.6 + 1.85 * np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.72) * (0.45 + 0.55 * math.sin(s * math.pi))
        ),
        n_s=100, n_u=40, z_base=-2.15, name="oval_enamel_basin",
    )
    parts.extend([m_td, m_basin])

    # =========================================================================
    # 7. TWIN SCULPTED 3D HYDRO-WAVE CRESCENT SWIRLS INSIDE THE OVAL BASIN!
    #    (Graceful iconic Fontaine water-crest sweeps cleanly across lower-left basin!)
    # =========================================================================
    wave1_in = np.array([
        [-12.2, -20.5],
        [-4.5, -24.0],
        [-1.0, -30.5],
        [-4.0, -37.8],
        [-8.8, -40.2],
    ])
    wave1_out = np.array([
        [-11.8, -17.0],
        [-1.0, -21.8],
        [3.4, -30.5],
        [0.4, -39.2],
        [-5.2, -42.0],
    ])
    wave2_in = np.array([
        [-12.4, -27.0],
        [-8.2, -29.2],
        [-7.8, -33.8],
        [-11.0, -36.0],
    ])
    wave2_out = np.array([
        [-12.0, -24.0],
        [-4.6, -28.0],
        [-4.4, -34.8],
        [-8.6, -38.4],
    ])
    prof_w1 = prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 7.4 + 0.6 * math.sin(s * math.pi), ridge_u=0.50, power=0.65, sharpness=0.45)
    prof_w2 = prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 6.9 + 0.4 * math.sin(s * math.pi), ridge_u=0.50, power=0.65, sharpness=0.45)
    m_wave1 = build_sculpted_ribbon_mm(wave1_in, wave1_out, prof_w1, n_s=84, n_u=32, z_base=1.8, name="hydro_wave_outer")
    m_wave2 = build_sculpted_ribbon_mm(wave2_in, wave2_out, prof_w2, n_s=68, n_u=28, z_base=1.8, name="hydro_wave_inner")
    m_wave_dot = make_domed_bead_mm(-10.2, -31.8, rx=1.6, ry=2.0, z_base=1.8, z_foot=3.8, z_peak=6.8, n_ang=28, n_rad=10, name="wave_droplet")
    parts.extend([m_wave1, m_wave2, m_wave_dot])

    # Union all sculpted layers & clip dead-flat to Z = 0!
    m_all = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    clip = mf.Manifold.cube([300.0, 300.0, 60.0], center=False).translate([-150.0, -150.0, 0.0])
    return m_all ^ clip


# ---------------------------------------------------------------------------
# MW_99 Hidden Rear Mounting Rigs (100% Centered on X = 0, 0.0 mm Front Visibility!)
# ---------------------------------------------------------------------------
def add_flat_brooch_rig(m_flat: mf.Manifold) -> mf.Manifold:
    """Dead-flat Z=0 back with 0 supports: 28mm brooch pin bay + dual Ø8x2mm magnets + 3 flush stitch tunnels."""
    pin_bay = mf.Manifold.cube([5.4, 28.0, 2.2], center=True).translate([0.0, -24.5, 0.65])
    mag1 = mf.Manifold.cylinder(2.4, 4.10, 4.10, circular_segments=36).translate([0.0, -24.5, -0.50])
    mag2 = mf.Manifold.cylinder(2.4, 4.10, 4.10, circular_segments=36).translate([0.0, 23.5, -0.50])

    cutters = [pin_bay, mag1, mag2]
    for (px, py) in [(-10.5, -26.0), (10.5, -26.0), (0.0, 45.0)]:
        p1 = mf.Manifold.cube([2.2, 2.0, 2.8], center=True).translate([px - 2.3, py, 0.90])
        p2 = mf.Manifold.cube([2.2, 2.0, 2.8], center=True).translate([px + 2.3, py, 0.90])
        tun = mf.Manifold.cube([6.8, 2.0, 1.35], center=True).translate([px, py, 1.65])
        cutters.extend([p1, p2, tun])

    return m_flat - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)


def build_curved_mw99_variant(m_flat: mf.Manifold) -> mf.Manifold:
    """MW_99 Orthonormal Parallel-Frame 2-Axis Ergonomic Dome Wrap (R_h=135mm, R_v=230mm) + Hidden Bridges & 4 Eyelets."""
    R_H, R_V = 135.0, 230.0

    def warp_dome(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        phi, theta = y / R_V, x / R_H
        cp, sp = math.cos(phi), math.sin(phi)
        ct, st = math.cos(theta), math.sin(theta)
        r_lat = R_H - R_V * (1.0 - cp)
        return [r_lat * st + z * cp * st, R_V * sp + z * sp, r_lat * ct - R_H + z * cp * ct]

    def make_mw99_bridge(cx: float, cy: float, tun_w: float, tun_h: float, length: float) -> mf.Manifold:
        w_out = tun_w + 4.4
        z_bot = -(tun_h + 2.6)
        block = mf.Manifold.cube([w_out, length, abs(z_bot) + 2.2], center=False).translate([-0.5 * w_out, -0.5 * length, z_bot])
        hw, z0, roof = 0.5 * tun_w, z_bot + 1.5, 1.4
        poly = [(-hw, z0), (hw, z0), (hw, z0 + tun_h), (hw - roof, z0 + tun_h + roof), (-hw + roof, z0 + tun_h + roof), (-hw, z0 + tun_h)]
        cut = mf.Manifold.extrude(mf.CrossSection([poly]), length + 4.0).translate([0.0, 0.0, -0.5 * (length + 4.0)]).rotate([90.0, 0.0, 0.0])
        eye = mf.Manifold.cylinder(2.4, 2.3, 2.3, circular_segments=20) - mf.Manifold.cylinder(3.2, 1.08, 1.08, circular_segments=20).translate([0.0, 0.0, -0.4])
        eL = eye.translate([-0.5 * w_out - 1.2, 0.0, z_bot + 1.0])
        eR = eye.translate([0.5 * w_out + 1.2, 0.0, z_bot + 1.0])
        return ((block - cut) + eL + eR).translate([cx, cy, 0.0])

    b1 = make_mw99_bridge(0.0, -25.0, tun_w=10.4, tun_h=2.6, length=13.0)
    b2 = make_mw99_bridge(0.0, 23.5, tun_w=8.4, tun_h=2.4, length=10.0)
    warped = (m_flat + b1 + b2).refine_to_length(1.8).warp(warp_dome)
    bb = warped.bounding_box()
    return warped.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ---------------------------------------------------------------------------
# Strict Watertight Binary STL Export & Audit (`0/0/0/0`, `islands == 1`)
# ---------------------------------------------------------------------------
def weld_submicron_slivers(verts: np.ndarray, faces: np.ndarray):
    v32 = verts.astype(np.float32).astype(np.float64)
    vq = np.round(v32 * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_new = v32[idx_first]
    f_new = inv[faces]
    keep = (f_new[:, 0] != f_new[:, 1]) & (f_new[:, 1] != f_new[:, 2]) & (f_new[:, 2] != f_new[:, 0])
    return v_new, f_new[keep].astype(np.uint32)


def write_binary_stl(stl_path: Path, verts: np.ndarray, faces: np.ndarray, hdr_txt="CosplayDad3D MW100-C003 Hero1 v3"):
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


def export_strict_stl(m: mf.Manifold, out_path: Path) -> dict:
    bb = m.bounding_box()
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    decs = sorted(m.decompose(), key=lambda x: x.volume(), reverse=True)
    if len(decs) > 1 and all((d.volume() / max(decs[0].volume(), 1e-6)) < 0.005 for d in decs[1:]):
        m = decs[0]

    mm = m.to_mesh()
    v_w, f_w = weld_submicron_slivers(np.asarray(mm.vert_properties[:, :3], dtype=np.float64), np.asarray(mm.tri_verts, dtype=np.uint32))
    write_binary_stl(out_path, v_w, f_w)
    audit = audit_stl_watertight(out_path)
    if not audit["is_closed_manifold"]:
        if audit["nonmanifold_edges"] > 0 and audit["open_edges"] == 0:
            audit = unpinch_stl_kissing_edges(out_path)
        if not audit["is_closed_manifold"]:
            m2 = mf.Manifold(mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=f_w.astype(np.uint32)))
            for eps in (0.0, 1e-4, 5e-4, 2e-3):
                mm2 = (m2.simplify(eps) if eps > 0 else m2).to_mesh()
                v2, f2 = weld_submicron_slivers(np.asarray(mm2.vert_properties[:, :3], dtype=np.float64), np.asarray(mm2.tri_verts, dtype=np.uint32))
                write_binary_stl(out_path, v2, f2)
                audit = audit_stl_watertight(out_path)
                if audit["is_closed_manifold"]:
                    break

    tm = trimesh.load(out_path, force="mesh")
    islands = len(tm.split(only_watertight=False))
    dims = tm.bounds[1] - tm.bounds[0]
    pla_g = (abs(tm.volume) / 1000.0) * 1.05
    print(f"  [PASS] {out_path.name}")
    print(f"         Dims: {dims[0]:.2f} x {dims[1]:.2f} x {dims[2]:.2f} mm | Tris: {audit['triangles']:,} | ~{pla_g:.1f} g PLA")
    print(f"         QA:   open={audit['open_edges']} nm={audit['nonmanifold_edges']} deg={audit['degenerate_tris']} flip={audit['flipped_edges']} islands={islands}")
    assert audit["is_closed_manifold"] and islands == 1, f"QA FAILED: {audit} islands={islands}"
    return audit


def main():
    t0 = time.time()
    print("Building MW_99-grade v3 Orthographic Symmetric Furina Hero #1...")
    m_flat = build_furina_hero1_flat_v3()
    m_flat_rigged = add_flat_brooch_rig(m_flat)
    m_curved_mw99 = build_curved_mw99_variant(m_flat)

    out_dir = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories" / "C003_Furina_Accessories" / "05_Final_STL_Under500k"
    export_strict_stl(m_flat_rigged, out_dir / "MW100_C003_H01a_Furina_StarScroll_Bow_Brooch_Flat_Rigged_x1_mm.stl")
    export_strict_stl(m_curved_mw99, out_dir / "MW100_C003_H01b_Furina_StarScroll_Bow_Brooch_Curved_MW99_x1_mm.stl")
    print(f"DONE in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
