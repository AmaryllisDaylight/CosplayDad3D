#!/usr/bin/env python3
"""
Reusable Genshin & Cosplay Hardware 3D CAD Primitives + Standardized Rear-Mount Library
=======================================================================================
Core geometric sculpting engine (Python + NumPy + SciPy + `manifold3d`) for turning
flat-lay cosplay hardware references into razor-sharp, 100% solid FDM-printable STLs
with dead-flat `Z = 0` backs, faceted relief jewels, and zero-support cosplay mounts.

Design Rules (`@cosplaydad3d`):
  - 100% solid FDM prints on the build plate (no clear/resin parts required).
  - Exact 2-manifold watertight verification (`open == 0`, `nonmanifold == 0`,
    `degenerate == 0`, `flipped == 0`, exact island count).
  - Zero-front-breakthrough hidden rear mounting presets:
      * Recessed flush neodymium magnet pockets (`Ø6x2 mm`, `Ø8x2 mm`)
      * Recessed flush metal brooch bar-pin channels (`25 mm`, `32 mm`)
      * Zero-support `Z = 0` recessed sew-in stitch-bar tunnels (sew on like a shank button!)
      * `MW_66` hair-clip / click-in hair-fork pass-through tunnels (`10.40 x 2.55 mm`)
      * Hidden strap / webbing pass-through bridges
      * Anatomical head-dome Parallel-Frame warp for curved hairpieces
"""

from __future__ import annotations

import math
import os
import struct
import sys
from pathlib import Path
from typing import Callable

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges


# ---------------------------------------------------------------------------
# 1. Core Manifold Mesh Construction & Safe Boolean Helpers
# ---------------------------------------------------------------------------
def smoothstep(edge0: float, edge1: float, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def manifold_from_verts_tris(verts: np.ndarray, tris: np.ndarray, name: str = "solid") -> mf.Manifold:
    """Create a positively-oriented, verified `manifold3d.Manifold` from arrays."""
    verts = np.asarray(verts, dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int32)
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    signed_vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)
    if signed_vol < 0.0:
        tris = tris[:, [0, 2, 1]]
        signed_vol = -signed_vol
    if signed_vol < 1e-6:
        raise RuntimeError(f"Component '{name}' has near-zero volume ({signed_vol:.6f})")

    solid = mf.Manifold(
        mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Component '{name}' failed manifold check: {solid.status()}")
    return solid


def mirror_x_union(m_right: mf.Manifold) -> mf.Manifold:
    """Mirror a half-solid cleanly across X=0 and union with the original."""
    m_left = m_right.mirror([1.0, 0.0, 0.0])
    return m_right + m_left


def clip_flat_back(m: mf.Manifold, z_min: float = 0.0, pad: float = 500.0) -> mf.Manifold:
    """Clip geometry strictly to Z >= z_min for a dead-flat build-plate back."""
    box = mf.Manifold.cube([2.0 * pad, 2.0 * pad, pad], center=False).translate([-pad, -pad, z_min])
    return m ^ box


def union_all(solids: list[mf.Manifold]) -> mf.Manifold:
    """Tree-balanced boolean union of a non-empty list of Manifolds."""
    if not solids:
        raise ValueError("union_all requires at least one Manifold")
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add)


# ---------------------------------------------------------------------------
# 2. Faceted Jewelry & Gothic Hardware Sculpting Primitives
# ---------------------------------------------------------------------------
def make_prism_from_rings(
    rings_xy: list[np.ndarray],
    rings_z: list[float | np.ndarray],
    close_top_pt: list[float] | None = None,
    close_bot_pt: list[float] | None = None,
    name: str = "ring_prism",
) -> mf.Manifold:
    """
    Build a watertight faceted jewelry prism lofted through stacked N-gon rings.
    Ideal for beveled shields, kite diamonds, spearheads, and multi-tier plaques.
    """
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
    if close_bot_pt is None:
        c = np.mean(rings_xy[0], axis=0)
        verts.append([float(c[0]), float(c[1]), float(np.mean(rings_z[0]))])
    else:
        verts.append([float(close_bot_pt[0]), float(close_bot_pt[1]), float(close_bot_pt[2])])
    for k in range(N):
        kn = (k + 1) % N
        tris.append((bot_idx, kn, k))

    top_idx = len(verts)
    last_b = (n_rings - 1) * N
    if close_top_pt is None:
        c = np.mean(rings_xy[-1], axis=0)
        verts.append([float(c[0]), float(c[1]), float(np.mean(rings_z[-1]))])
    else:
        verts.append([float(close_top_pt[0]), float(close_top_pt[1]), float(close_top_pt[2])])
    for k in range(N):
        kn = (k + 1) % N
        tris.append((top_idx, last_b + k, last_b + kn))

    return manifold_from_verts_tris(np.asarray(verts), np.asarray(tris), name=name)


def make_beveled_frame_ring(
    outer_xy: np.ndarray,
    ridge_xy: np.ndarray,
    inner_xy: np.ndarray,
    z_base: float = -0.5,
    z_outer_lip: float = 1.6,
    z_ridge: float = 4.5,
    z_inner_lip: float = 1.4,
    name: str = "beveled_frame",
) -> mf.Manifold:
    """
    Build a watertight HOLLOW Gothic beveled frame (open center window) with a
    continuous crisp peaked bevel ridge running all the way around a closed loop.
    All three vertex loops (`outer_xy`, `ridge_xy`, `inner_xy`) must share length N
    and matching CCW vertex ordering.
    """
    outer_xy = np.asarray(outer_xy, dtype=np.float64)
    ridge_xy = np.asarray(ridge_xy, dtype=np.float64)
    inner_xy = np.asarray(inner_xy, dtype=np.float64)
    N = len(outer_xy)
    assert len(ridge_xy) == N and len(inner_xy) == N

    z_o = np.full(N, float(z_outer_lip)) if np.ndim(z_outer_lip) == 0 else np.asarray(z_outer_lip, dtype=np.float64)
    z_r = np.full(N, float(z_ridge)) if np.ndim(z_ridge) == 0 else np.asarray(z_ridge, dtype=np.float64)
    z_i = np.full(N, float(z_inner_lip)) if np.ndim(z_inner_lip) == 0 else np.asarray(z_inner_lip, dtype=np.float64)

    # 5 cross-section profile nodes around each station k:
    #   0: outer bottom (z_base)
    #   1: outer lip    (z_o)
    #   2: top ridge    (z_r)
    #   3: inner lip    (z_i)
    #   4: inner bottom (z_base)
    K = 5
    verts = np.zeros((N * K, 3), dtype=np.float64)
    for k in range(N):
        b = k * K
        verts[b + 0] = [outer_xy[k, 0], outer_xy[k, 1], z_base]
        verts[b + 1] = [outer_xy[k, 0], outer_xy[k, 1], z_o[k]]
        verts[b + 2] = [ridge_xy[k, 0], ridge_xy[k, 1], z_r[k]]
        verts[b + 3] = [inner_xy[k, 0], inner_xy[k, 1], z_i[k]]
        verts[b + 4] = [inner_xy[k, 0], inner_xy[k, 1], z_base]

    tris = []
    for k in range(N):
        kn = (k + 1) % N
        b0 = k * K
        b1 = kn * K
        for p in range(K):
            pn = (p + 1) % K
            v00 = b0 + p
            v01 = b0 + pn
            v10 = b1 + p
            v11 = b1 + pn
            tris.append((v00, v10, v11))
            tris.append((v00, v11, v01))

    return manifold_from_verts_tris(verts, np.asarray(tris), name=name)


def make_faceted_kite_gem(
    cx: float,
    cy: float,
    rx: float,
    ry_top: float,
    ry_bot: float,
    z_base: float = 0.0,
    z_girdle: float = 3.0,
    z_peak: float = 5.6,
    groove_pad: float = 0.65,
    groove_floor: float = 1.6,
    name: str = "kite_gem",
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build a razor-sharp 4-facet solid kite/diamond gemstone relief plus a matching
    recessed V-groove border cutter so single-color or painted solid FDM prints have
    crisp jewelry shadow lines around the stone.
    Returns `(gem_solid, groove_cutter)`.
    """
    pts = np.array([
        [cx, cy + ry_top],
        [cx - rx, cy],
        [cx, cy - ry_bot],
        [cx + rx, cy],
    ], dtype=np.float64)

    # Subtle 12% inset girdle-to-table bevel or crisp pyramidal apex
    gem = make_prism_from_rings(
        rings_xy=[pts, pts],
        rings_z=[z_base, z_girdle],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_peak],
        name=name,
    )

    # V-groove moat cutter hugging the gem perimeter
    s_out = 1.0 + groove_pad / max(rx, 1.0)
    s_out_y = 1.0 + groove_pad / max(0.5 * (ry_top + ry_bot), 1.0)
    pts_out = np.array([
        [cx, cy + ry_top * s_out_y],
        [cx - rx * s_out, cy],
        [cx, cy - ry_bot * s_out_y],
        [cx + rx * s_out, cy],
    ], dtype=np.float64)
    pts_mid = 0.5 * (pts + pts_out)
    groove = make_prism_from_rings(
        rings_xy=[pts_mid, pts_out, pts_out],
        rings_z=[groove_floor, z_girdle + 1.5, z_peak + 4.0],
        close_bot_pt=[cx, cy, groove_floor],
        close_top_pt=[cx, cy, z_peak + 4.0],
        name=f"{name}_groove",
    )
    return gem, groove


def build_sculpted_ribbon_mm(
    L_mm,
    R_mm,
    profile_fn: Callable,
    n_s: int = 96,
    n_u: int = 36,
    z_base: float = -1.5,
    min_tip_w_mm: float = 0.45,
    draft_inset: float = 0.012,
    name: str = "ribbon",
) -> mf.Manifold:
    """
    C^2 cubic-spline lofted sculpted ribbon directly in millimeter coordinates.
    Directly generalizes the proven `build_baroque_filigree_crest.py` geometry kernel.
    """
    A = np.asarray(L_mm, dtype=np.float64)
    B = np.asarray(R_mm, dtype=np.float64)
    assert len(A) == len(B)
    mid = 0.5 * (A + B)
    diffs = np.diff(mid, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    t_ctrl = np.concatenate([[0.0], np.cumsum(seg_len)])
    t_ctrl /= t_ctrl[-1]

    s_vals = np.linspace(0.0, 1.0, n_s)
    PL = np.column_stack([
        CubicSpline(t_ctrl, A[:, 0], bc_type="natural")(s_vals),
        CubicSpline(t_ctrl, A[:, 1], bc_type="natural")(s_vals),
    ])
    PR = np.column_stack([
        CubicSpline(t_ctrl, B[:, 0], bc_type="natural")(s_vals),
        CubicSpline(t_ctrl, B[:, 1], bc_type="natural")(s_vals),
    ])

    vec = PR - PL
    w_arr = np.hypot(vec[:, 0], vec[:, 1])
    for i in range(n_s):
        if w_arr[i] < min_tip_w_mm:
            j = i
            while j < n_s - 1 and w_arr[j] < 0.05:
                j += 1
            if w_arr[j] < 0.05:
                j = i
                while j > 0 and w_arr[j] < 0.05:
                    j -= 1
            d = vec[j] / (w_arr[j] + 1e-12)
            m_pt = 0.5 * (PL[i] + PR[i])
            PL[i] = m_pt - 0.5 * min_tip_w_mm * d
            PR[i] = m_pt + 0.5 * min_tip_w_mm * d
            vec[i] = PR[i] - PL[i]
            w_arr[i] = min_tip_w_mm

    theta = np.linspace(0.0, math.pi, n_u)
    u_top = 0.5 * (1.0 - np.cos(theta))
    u_drafted = draft_inset + (1.0 - 2.0 * draft_inset) * u_top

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
        verts[base + 1 : base + 1 + n_u, 0] = (1.0 - u_drafted) * pL[0] + u_drafted * pR[0]
        verts[base + 1 : base + 1 + n_u, 1] = (1.0 - u_drafted) * pL[1] + u_drafted * pR[1]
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
    c_start = np.array([0.5 * (PL[0, 0] + PR[0, 0]), 0.5 * (PL[0, 1] + PR[0, 1]), z_base + 0.15])
    c_end_idx = c_start_idx + 1
    c_end = np.array([0.5 * (PL[-1, 0] + PR[-1, 0]), 0.5 * (PL[-1, 1] + PR[-1, 1]), z_base + 0.15])
    verts = np.vstack([verts, c_start, c_end])

    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_start_idx, k, kn))
    be = (n_s - 1) * K
    for k in range(K):
        kn = (k + 1) % K
        tris.append((c_end_idx, be + kn, be + k))

    return manifold_from_verts_tris(verts, np.asarray(tris), name=name)


def make_jump_ring_eyelet(
    cx: float,
    cy: float,
    outer_r: float = 3.8,
    hole_r: float = 1.75,
    z_base: float = 0.0,
    z_top: float = 3.2,
    bevel: float = 0.55,
    n_seg: int = 40,
) -> mf.Manifold:
    """Reinforced jump-ring eyelet (>= 2.0 mm wall) for hanging pendant drops."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    outer_xy = np.column_stack([cx + outer_r * ca, cy + outer_r * sa])
    ridge_xy = np.column_stack([cx + (0.5 * (outer_r + hole_r)) * ca, cy + (0.5 * (outer_r + hole_r)) * sa])
    inner_xy = np.column_stack([cx + hole_r * ca, cy + hole_r * sa])
    return make_beveled_frame_ring(
        outer_xy,
        ridge_xy,
        inner_xy,
        z_base=z_base,
        z_outer_lip=max(z_base + 0.6, z_top - bevel),
        z_ridge=z_top,
        z_inner_lip=max(z_base + 0.6, z_top - bevel),
        name="jump_ring_eyelet",
    )


# ---------------------------------------------------------------------------
# 3. Standardized Cosplay Rear-Attachment Library (0 Supports, 0 Front Marks!)
# ---------------------------------------------------------------------------
def apply_magnet_pocket(
    m: mf.Manifold,
    cx: float,
    cy: float,
    dia: float = 8.2,
    depth: float = 2.2,
    entry_chamfer: float = 0.35,
    n_seg: int = 40,
) -> mf.Manifold:
    """
    Cut a flush rear neodymium magnet pocket (`Ø6x2` -> 6.2 mm, `Ø8x2` -> 8.2 mm)
    opening onto the `Z = 0` backplate with a gentle print-friendly elephant-foot chamfer.
    """
    r = 0.5 * dia
    cyl = mf.Manifold.cylinder(depth + 0.4, r, r, circular_segments=n_seg).translate([cx, cy, -0.4])
    cham = mf.Manifold.cylinder(
        entry_chamfer + 0.3, r + entry_chamfer, r, circular_segments=n_seg
    ).translate([cx, cy, -0.3])
    return m - (cyl + cham)


def apply_brooch_pin_channel(
    m: mf.Manifold,
    cx: float,
    cy: float,
    length: float = 32.5,
    width: float = 5.6,
    depth: float = 1.85,
    angle_deg: float = 0.0,
) -> mf.Manifold:
    """
    Cut a flush recessed glue bay in the `Z = 0` backplate for standard metal
    bar-pins / brooch backs (`25 mm` or `32 mm`) so the brooch sits tight to fabric.
    """
    # Rounded capsule-like slot (cube + end cylinders)
    inner_len = max(1.0, length - width)
    r = 0.5 * width
    bar = mf.Manifold.cube([inner_len, width, depth + 0.4], center=True).translate([0.0, 0.0, 0.5 * depth - 0.2])
    c1 = mf.Manifold.cylinder(depth + 0.4, r, r, circular_segments=24).translate([-0.5 * inner_len, 0.0, -0.4])
    c2 = mf.Manifold.cylinder(depth + 0.4, r, r, circular_segments=24).translate([0.5 * inner_len, 0.0, -0.4])
    slot = (bar + c1 + c2).rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0])
    return m - slot


def apply_recessed_stitch_tunnel(
    m: mf.Manifold,
    cx: float,
    cy: float,
    bar_width: float = 3.6,
    bar_thick: float = 1.45,
    tunnel_w: float = 2.6,
    tunnel_h: float = 1.65,
    pocket_len: float = 3.2,
    axis: str = "x",
) -> mf.Manifold:
    """
    Zero-support, dead-flat `Z = 0` recessed sew-in thread tunnel ("flush shank button"):
      - Leaves a rock-solid `bar_width x bar_thick` stitch bridge resting right on `Z = 0`
      - Cuts two entry pockets flanking the bridge + a 45-degree peaked thread tunnel
        spanning cleanly over the bridge (`Z = bar_thick .. bar_thick + tunnel_h`).
      - Thread passes in one rear pocket, over the flush bridge, and out the other!
      - Total max recess height = `bar_thick + tunnel_h` (~3.1 mm; safe on parts >= 4.2 mm thick).
    """
    half_bar = 0.5 * bar_width
    total_span = bar_width + 2.0 * pocket_len
    z_t0 = bar_thick
    z_t1 = bar_thick + tunnel_h
    z_roof_base = z_t0 + 0.45 * tunnel_h

    # Tunnel cross-section in YZ plane extruded along X over total_span (45-deg roof, guaranteed manifold!)
    hw = 0.5 * tunnel_w
    prof_2d = np.array([
        [-hw, z_t0],
        [hw, z_t0],
        [hw, z_roof_base],
        [0.0, z_t1],
        [-hw, z_roof_base],
    ], dtype=np.float64)
    # Extrude in +Z by total_span, then rotate so cross-section lies in YZ and length runs along X
    tunnel = (
        mf.Manifold.extrude(mf.CrossSection([prof_2d]), total_span)
        .translate([0.0, 0.0, -0.5 * total_span])
        .rotate([90.0, 0.0, 0.0])   # (x,y,z) -> (x,-z,y): profile (y_in, z_in) -> (x_out, z_out), length -> -Y
        .rotate([0.0, 0.0, 90.0])   # rotate length from Y to X -> profile lies in YZ, length in X!
    )

    # Left & Right open entry wells from Z = -0.4 up to z_roof_base
    well_h = z_roof_base + 0.5
    well_l = mf.Manifold.cube([pocket_len + 0.2, tunnel_w, well_h], center=False).translate(
        [-(half_bar + pocket_len + 0.1), -hw, -0.4]
    )
    well_r = mf.Manifold.cube([pocket_len + 0.2, tunnel_w, well_h], center=False).translate(
        [half_bar - 0.1, -hw, -0.4]
    )
    cutter = tunnel + well_l + well_r
    if axis.lower() == "y":
        cutter = cutter.rotate([0.0, 0.0, 90.0])
    return m - cutter.translate([cx, cy, 0.0])


def apply_click_in_clip_slot(
    m: mf.Manifold,
    cx: float,
    cy: float,
    tang_w: float = 6.6,
    tang_h: float = 2.35,
    slot_depth_y: float = 12.0,
    z_floor: float = 1.25,
    open_dir: str = "+y",
) -> mf.Manifold:
    """
    Cut a hidden rear click-in tang tunnel (for our flat-printed Click-In Collar Pinch Clip
    or bobby-pin/mini-clip) leaving a flush `z_floor` bar right on `Z = 0` (0 supports!).
    The clip tang slides in from `open_dir` (`+y` = top entry, `-y` = bottom entry) with a
    self-supporting 45-degree roof ridge.
    """
    hw = 0.5 * tang_w
    z0 = z_floor
    z_mid = z0 + 0.55 * tang_h
    z_peak = z0 + tang_h
    # Cross section in XZ plane extruded cleanly along Y using CrossSection (guaranteed manifold!)
    prof_xz = np.array([
        [-hw, z0],
        [hw, z0],
        [hw, z_mid],
        [0.0, z_peak],
        [-hw, z_mid],
    ], dtype=np.float64)
    y0 = 0.0 if open_dir == "+y" else -slot_depth_y
    y1 = slot_depth_y if open_dir == "+y" else 0.0
    # Extrude along +Z [0..slot_depth_y], rotate +90 deg about X -> (x,y,z) -> (x,-z,y) so length runs -Y, then shift!
    tunnel = (
        mf.Manifold.extrude(mf.CrossSection([prof_xz]), slot_depth_y)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, y1, 0.0])
    )

    # Entry pocket on Z=0 at the open mouth so the clip arm folds straight out against fabric!
    mouth_len = 5.5
    ym = (y1 - mouth_len) if open_dir == "+y" else y0
    mouth = mf.Manifold.cube([tang_w + 0.4, mouth_len + 1.0, z_mid + 0.4], center=False).translate(
        [-(hw + 0.2), ym - (0.0 if open_dir == "+y" else 1.0), -0.4]
    )
    return m - (tunnel + mouth).translate([cx, cy, 0.0])


def build_click_in_collar_pinch_clip(
    tang_w: float = 5.0,
    tang_thick: float = 1.75,
    tang_len: float = 8.2,
    total_len: float = 19.5,
    fabric_gap: float = 1.45,
) -> mf.Manifold:
    """
    Support-free, print-on-its-side (flat on Z=0) spring U-clip that clicks into a
    Collar Tip's `apply_click_in_clip_slot()` tunnel and pinches the shirt collar cleanly
    with ZERO glue and ZERO pinholes!
    Cross-section lies in XY (extruded Z = 0 .. tang_w so layer lines run continuously
    around the U-bend for maximum spring flex!).
    """
    t = tang_thick
    g = fabric_gap
    L_in = tang_len   # length that snaps into the collar tip tunnel
    L_out = total_len # outer pinch arm that grips the backside of the shirt collar

    # Build continuous 2D U-profile in XY, extrude Z = 0..tang_w
    pts = [
        (0.0, t),
        (L_in - 3.2, t),
        (L_in - 2.1, t + 0.25),  # micro click detent
        (L_in - 1.0, t),
        (L_in, t - 0.3),
        (L_in, 0.25),
        (L_in - 0.5, 0.0),
        (0.8, 0.0),
        # Inside of U-bend
        (0.0, -0.45 * g),
        (0.8, -g),
        # Inside gripping face of outer spring jaw (with two gentle fabric grip waves!)
        (5.5, -g),
        (8.8, -g + 0.42),
        (11.5, -g + 0.05),
        (14.5, -g + 0.50),
        (L_out - 2.2, -g + 0.12),
        (L_out, -g - 0.75),       # flared easy-entry collar lead-in lip
        (L_out, -g - t - 0.55),
        (L_out - 2.8, -g - t),
        (0.0, -g - t),
        # Outside of U-bend
        (-t * 0.95, -0.5 * g - 0.4 * t),
        (-t * 0.95, 0.4 * t),
    ]
    pts_arr = np.asarray(pts, dtype=np.float64)
    # Enforce strict CCW winding so manifold3d.CrossSection is always positive area!
    x, y = pts_arr[:, 0], pts_arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area2 < 0.0:
        pts_arr = pts_arr[::-1].copy()
    cs = mf.CrossSection([pts_arr])
    clip = mf.Manifold.extrude(cs, tang_w)
    bb = clip.bounding_box()
    return clip.translate([-bb[0], -bb[1], -bb[2]])


def warp_to_head_dome(
    m: mf.Manifold,
    r_horiz: float = 80.5,
    r_vert: float = 104.0,
) -> mf.Manifold:
    """
    Exact orthonormal Parallel-Frame warp P(X,Y,Z) = S(X,Y) + Z * N(X,Y) onto the
    adult wig-allowanced head dome (`MW_66` / `build_baroque_ponytail_crest.py` spec).
    Ready for curved Genshin hairpieces and crowns.
    """
    def _warp_fn(v):
        x, y, z = float(v[0]), float(v[1]), float(v[2])
        phi = y / r_vert
        theta = x / r_horiz
        cp, sp = math.cos(phi), math.sin(phi)
        ct, st = math.cos(theta), math.sin(theta)
        r_lat = r_horiz - r_vert * (1.0 - cp)
        sx = r_lat * st
        sy = r_vert * sp
        sz = r_lat * ct - r_horiz
        nx, ny, nz = cp * st, sp, cp * ct
        return (sx + z * nx, sy + z * ny, sz + z * nz)

    return m.warp(_warp_fn)


# ---------------------------------------------------------------------------
# 4. Strict Watertight STL Export & QA Audit
# ---------------------------------------------------------------------------
def weld_submicron_slivers(verts: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    v32 = verts.astype(np.float32).astype(np.float64)
    vq = np.round(v32 * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_new = v32[idx_first]
    f_new = inv[faces]
    keep = (f_new[:, 0] != f_new[:, 1]) & (f_new[:, 1] != f_new[:, 2]) & (f_new[:, 2] != f_new[:, 0])
    return v_new, f_new[keep].astype(np.uint32)


def write_binary_stl(
    stl_path: Path, verts: np.ndarray, faces: np.ndarray, header_text: str = "CosplayDad3D Hardware"
) -> None:
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.divide(fn, np.maximum(ln, 1e-12))

    n_tri = len(faces)
    dt = np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("a", "<u2")])
    out = np.zeros(n_tri, dtype=dt)
    out["n"] = fn.astype(np.float32)
    out["v0"] = v0.astype(np.float32)
    out["v1"] = v1.astype(np.float32)
    out["v2"] = v2.astype(np.float32)

    hdr = header_text.encode("ascii", errors="ignore")[:79].ljust(80, b"\x00")
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(stl_path, "wb") as fp:
        fp.write(hdr)
        fp.write(struct.pack("<I", n_tri))
        fp.write(out.tobytes())


def export_verified_stl(
    solid: mf.Manifold,
    out_path: str | Path,
    expected_islands: int = 1,
    center_xy: bool = True,
) -> dict:
    """
    Export `manifold3d.Manifold` to binary STL resting on `Z = 0`, weld sub-micron
    boolean slivers, heal any kissing edges if needed, and strictly assert watertight
    2-manifoldness.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Smart microscopic boolean-dust pruning (ONLY strips sub-0.5% micro-chips; real detached parts still fail QA!)
    if expected_islands == 1:
        decs = sorted(solid.decompose(), key=lambda x: x.volume(), reverse=True)
        if len(decs) > 1:
            main_vol = max(decs[0].volume(), 1e-6)
            dust_only = all((d.volume() / main_vol) < 0.005 for d in decs[1:])
            if dust_only:
                solid = decs[0]

    bb = solid.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    tz = -bb[2]
    solid = solid.translate([tx, ty, tz])

    mesh_out = solid.to_mesh()
    v_w, f_w = weld_submicron_slivers(
        np.asarray(mesh_out.vert_properties[:, :3], dtype=np.float64),
        np.asarray(mesh_out.tri_verts, dtype=np.uint32),
    )
    write_binary_stl(out_path, v_w, f_w)

    audit = audit_stl_watertight(out_path)
    if not audit["is_closed_manifold"]:
        if audit["nonmanifold_edges"] > 0 and audit["open_edges"] == 0:
            audit = unpinch_stl_kissing_edges(out_path)
        if not audit["is_closed_manifold"]:
            m2 = mf.Manifold(mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=f_w.astype(np.uint32)))
            for eps in (0.0, 1e-4, 5e-4, 2e-3, 5e-3):
                m_try = m2.simplify(eps) if eps > 0.0 else m2
                mm2 = m_try.to_mesh()
                v2, f2 = weld_submicron_slivers(
                    np.asarray(mm2.vert_properties[:, :3], dtype=np.float64),
                    np.asarray(mm2.tri_verts, dtype=np.uint32),
                )
                write_binary_stl(out_path, v2, f2)
                audit = audit_stl_watertight(out_path)
                if audit["is_closed_manifold"]:
                    break

    # Measure islands, bbox, volume, PLA mass
    tm_check = trimesh.load_mesh(str(out_path), process=True)
    islands = len(tm_check.split(only_watertight=False))
    ext = tm_check.extents
    vol_cm3 = abs(float(tm_check.volume)) / 1000.0
    # Typical cosplay small hardware at 3 walls + 15% gyroid ~= ~0.85 g/cm3 effective
    pla_g = vol_cm3 * 1.05

    report = {
        "file": out_path.name,
        "path": str(out_path),
        "dims_mm": (round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)),
        "triangles": audit["triangles"],
        "open_edges": audit["open_edges"],
        "nonmanifold_edges": audit["nonmanifold_edges"],
        "degenerate_tris": audit["degenerate_tris"],
        "flipped_edges": audit["flipped_edges"],
        "islands": islands,
        "volume_cm3": round(vol_cm3, 3),
        "est_pla_g": round(pla_g, 2),
        "is_closed_manifold": audit["is_closed_manifold"],
    }
    if not audit["is_closed_manifold"] or islands != expected_islands:
        raise RuntimeError(
            f"QA FAILED on {out_path.name}: {report} (expected islands={expected_islands})"
        )
    return report


if __name__ == "__main__":
    # Quick self-test of primitives and click-in collar clip
    clip = build_click_in_collar_pinch_clip()
    print("genshin_hardware_primitives.py OK | sample collar clip bbox:", [round(x, 2) for x in clip.bounding_box()])
