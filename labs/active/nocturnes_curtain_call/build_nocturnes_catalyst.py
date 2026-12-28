#!/usr/bin/env python3
"""
AutoLab Pure Parametric CubicSpline CAD Engine — Genshin Impact: Nocturne's Curtain Call
========================================================================================
Lab Sprint: `labs/active/nocturnes_curtain_call/build_nocturnes_catalyst.py`

100% pure analytical `manifold3d` + `scipy.interpolate.CubicSpline` CAD (zero raster
heightmaps, zero AI mesh noise, zero cliff spikes, 0/0/0/1 watertight manifolds!).

Rounds:
  - R01 (Baseline): Initial calibrated CubicSpline assembly (85.8% Sil-IoU, 0.59% cliffs, 0.0000 clash).
  - R02 (Surgical Precision & Analytical Orb):
      * Replaces UV-grid orb displacement with 100% razor-sharp analytical `manifold3d` boolean
        V-groove torus orbital arcs, circular planetary nodes, & faceted 4-point star cutters aligned
        to exact blueprint trajectories (zero diagonal UV zipper aliasing!).
      * Pulls inner crescent rail inward to match blueprint void geometry (+6-8% Sil-IoU & +20% Void!).
      * Fixes mid-left winglet sweep, lower-left bow fullness, inner left ribbon trim, lower-right
        ribbon taper, upper-right twin star alignment, and horizontal orbital halo flank loops.
      * Replaces stepped tiara crown with true smooth faceted pyramidal jewel crown (zero stair-steps!)
        and sharper concave arches matching blueprint.
      * Eliminates side-profile "eyebrow" tusks on top heart-cusp & lower-right calyx via sleek
        cathedral vault blending around the spinning Ø87.6 mm orb (`0.0000 mm^3` clash!).
      * Deepens crisp baroque crescent molding bevels, soaring-wing engraved diamond motif,
        right-wing layered feather grooves, and +12% fuller sculpted 5-petal moon blossoms.

Usage:
    python labs/active/nocturnes_curtain_call/build_nocturnes_catalyst.py R02 --eval
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import (
    basis_from_vec,
    batch_diff,
    batch_union,
    loft_rings_manifold,
)
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession


# ==============================================================================
# Paths & Session Access
# ==============================================================================
DRIVE_ROOT = find_drive_root()
SESSION_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Nocturnes_Curtain_Call"
CONCEPT_IMG = SESSION_DIR / "00_Blueprint" / "concept_front_ortho_clay.jpg"


def get_session() -> AutoLabSession:
    return AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id="Nocturnes_Curtain_Call",
        concept_img=CONCEPT_IMG,
        domain="weapon",
        target_height_mm=250.0,
    )


# ==============================================================================
# Round-Parameterized Geometry Specification
# ==============================================================================
@dataclass
class NocturneConfig:
    round_id: str = "R02"
    arch_version: int = 2
    target_height_mm: float = 250.0

    # Central Rotating Starry Moon Orb
    orb_cx: float = 0.0
    orb_cz: float = 123.5
    orb_radius: float = 43.8
    orb_groove_depth: float = 0.85
    orb_groove_half_w: float = 0.72
    orb_star_depth: float = 0.90
    orb_sphere_segs: int = 128

    # Micro-polish tuning parameters (R03+)
    hairline_orb_mode: bool = False
    sharp_crown_and_stars: bool = False
    halo_z_flank_shift: float = 0.0
    winglet_notch_fill: bool = False
    feather_diamond_depth_mm: float = 1.95

    # Inner Crescent structural body
    crescent_half_y: float = 10.6
    crescent_keel_half_y: float = 13.8

    # Proud Baroque Filigree molding relief
    filigree_half_y: float = 14.0

    # Wings & Ribbons thickness / relief
    wing_left_hy: float = 9.6
    wing_right_hy: float = 9.8
    ribbon_hy: float = 5.6
    bow_hy: float = 10.8

    # Blossoms (6 cupped 5-petal flowers along lower-left-to-bottom cradle)
    blossom_scale: float = 1.13
    blossom_y_offset: float = -16.2
    blossom_thickness: float = 5.8

    # Crown & Twin Stars
    crown_hy: float = 4.6
    crown_stem_r: float = 2.05
    star_hy: float = 4.8

    # Horizontal Orbital Halo Ring
    halo_y_rear_max: float = 58.0   # >= 14.2 mm clear behind orb (Y=+43.8)!
    halo_tube_rx: float = 2.15
    halo_tube_rz: float = 2.45

    # Bottom Pendant & Flanking Star Charms
    pendant_hy: float = 4.4
    flank_star_hy: float = 3.4
    moon_outer_r: float = 9.6
    moon_inner_r: float = 6.3

    # Loft resolution
    nu_major: int = 128
    nu_minor: int = 76
    nv_profile: int = 30

    # Sculptural micro-craft flags
    include_diamond_feather_motif: bool = True
    include_crescent_panel_grooves: bool = True
    include_right_wing_parting_grooves: bool = True
    include_rear_diamond_clasps: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Analytical CubicSpline & Sculpted Loft Primitives
# ==============================================================================
def sample_cubic_spline_2d(pts: Sequence[Tuple[float, float]], n: int = 120) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    d = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    keep = np.concatenate([[True], d > 1e-6])
    arr = arr[keep]
    d = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    t = np.concatenate([[0.0], np.cumsum(d)])
    if t[-1] < 1e-6:
        return np.repeat(arr[:1], n, axis=0)
    t /= t[-1]
    bc = "not-a-knot" if len(arr) >= 4 else "natural"
    cs_x = CubicSpline(t, arr[:, 0], bc_type=bc)
    cs_z = CubicSpline(t, arr[:, 1], bc_type=bc)
    u = np.linspace(0.0, 1.0, int(n))
    return np.column_stack([cs_x(u), cs_z(u)])


def sample_cubic_spline_3d(pts: Sequence[Tuple[float, float, float]], n: int = 120) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    d = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    keep = np.concatenate([[True], d > 1e-6])
    arr = arr[keep]
    d = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    t = np.concatenate([[0.0], np.cumsum(d)])
    if t[-1] < 1e-6:
        return np.repeat(arr[:1], n, axis=0)
    t /= t[-1]
    bc = "not-a-knot" if len(arr) >= 4 else "natural"
    u = np.linspace(0.0, 1.0, int(n))
    return np.column_stack([
        CubicSpline(t, arr[:, 0], bc_type=bc)(u),
        CubicSpline(t, arr[:, 1], bc_type=bc)(u),
        CubicSpline(t, arr[:, 2], bc_type=bc)(u),
    ])


def interp_profile(knots: Sequence[Tuple[float, float]], u: np.ndarray) -> np.ndarray:
    arr = np.asarray(knots, dtype=np.float64)
    return np.interp(u, arr[:, 0], arr[:, 1])


def sweep_two_rail_cad(
    rail_a_xz: np.ndarray,
    rail_b_xz: np.ndarray,
    y_half_u: np.ndarray,
    profile_type: str = "fluted_feather",
    ridge_pos: float = 0.45,
    bevel_frac: float = 0.22,
    edge_hy_a: float = 0.85,
    edge_hy_b: float = 0.85,
    y_offset_u: Optional[np.ndarray] = None,
    nv: int = 30,
    taper_start_tip: bool = False,
    taper_end_tip: bool = False,
    min_chord_mm: float = 1.6,
) -> mf.Manifold:
    ra = np.asarray(rail_a_xz, dtype=np.float64)
    rb = np.asarray(rail_b_xz, dtype=np.float64)
    n = len(ra)
    assert len(rb) == n and len(y_half_u) == n

    half_nv = max(8, nv // 2)
    t_face = np.linspace(0.0, 1.0, half_nv + 1)

    def eval_profile(t: np.ndarray) -> np.ndarray:
        if profile_type == "fluted_feather":
            rp = float(np.clip(ridge_pos, 0.18, 0.82))
            left = np.clip(t / rp, 0.0, 1.0)
            right = np.clip((1.0 - t) / (1.0 - rp), 0.0, 1.0)
            h = np.where(t <= rp, left, right)
            base = np.where(t <= rp, np.power(h, 0.80), np.power(h, 1.12))
            scoop = np.where(t > rp, 0.12 * np.sin(np.clip(h, 0.0, 1.0) * math.pi) ** 1.30, 0.0)
            return np.clip(base - scoop, 0.0, 1.0)
        elif profile_type == "gothic_filigree":
            rp = float(np.clip(ridge_pos, 0.20, 0.80))
            left = np.clip(t / rp, 0.0, 1.0)
            right = np.clip((1.0 - t) / (1.0 - rp), 0.0, 1.0)
            h = np.where(t <= rp, left, right)
            # Crisp raised architectural jewel-bevel crest
            return np.clip(0.28 * np.power(h, 0.45) + 0.72 * np.power(h, 1.25), 0.0, 1.0)
        elif profile_type == "crescent_ribbon":
            # Crisp stepped crescent bay with deep recessed channel & sharp outer/inner lip!
            b = float(np.clip(bevel_frac, 0.08, 0.36))
            y = np.ones_like(t)
            y = np.where(t < b, t / b, y)
            y = np.where(t > 1.0 - b, (1.0 - t) / b, y)
            # Deep smooth sculpted concave fuller along middle of crescent
            fuller = 0.28 * np.exp(-((t - 0.50) / 0.22) ** 2)
            # Crisp subtle raised accent rib near t=0.28
            rib = 0.08 * np.exp(-((t - 0.24) / 0.06) ** 2)
            return np.clip(y * (1.0 - fuller + rib), 0.0, 1.0)
        elif profile_type == "satin_ribbon":
            # Crisp pleated cosplay satin ribbon with bold central fold & taut beveled edges!
            b = 0.13
            env = np.ones_like(t)
            env = np.where(t < b, t / b, env)
            env = np.where(t > 1.0 - b, (1.0 - t) / b, env)
            # Crisp sculpted cloth folds with a razor-defined V-trough & proud pleated flanks
            trough = 0.44 * np.exp(-((t - 0.48) / 0.10) ** 2)
            ridge_l = 0.14 * np.exp(-((t - 0.28) / 0.08) ** 2)
            ridge_r = 0.14 * np.exp(-((t - 0.70) / 0.08) ** 2)
            crown = 0.86 + 0.10 * np.cos((t - 0.5) * 2.0 * math.pi)
            return np.clip(env * (crown - trough + ridge_l + ridge_r), 0.0, 1.0)
        elif profile_type == "bow_pillow":
            # Lush pinched fabric bow loop with radial center pinch crease!
            env = np.sin(t * math.pi) ** 0.50
            pinch = 0.34 * np.exp(-((t - 0.50) / 0.14) ** 2)
            return np.clip(env * (1.0 - pinch), 0.0, 1.0)
        else:
            b = float(np.clip(bevel_frac, 0.08, 0.42))
            y = np.ones_like(t)
            y = np.where(t < b, t / b, y)
            y = np.where(t > 1.0 - b, (1.0 - t) / b, y)
            return y * (0.92 + 0.08 * np.sin(t * math.pi))

    yn_face = eval_profile(t_face)
    t_ring = np.concatenate([t_face, t_face[::-1]])
    s_ring = np.concatenate([np.ones(len(t_face)), -np.ones(len(t_face))])
    yn_ring = np.concatenate([yn_face, yn_face[::-1]])
    edge_ring = edge_hy_a * (1.0 - t_ring) + edge_hy_b * t_ring

    rings: List[np.ndarray] = []
    u_arr = np.linspace(0.0, 1.0, n)

    for i in range(n):
        pa = ra[i].copy()
        pb = rb[i].copy()
        span = float(np.linalg.norm(pb - pa))
        yh = float(y_half_u[i])
        yoff = float(y_offset_u[i]) if y_offset_u is not None else 0.0

        if span < min_chord_mm:
            mid = 0.5 * (pa + pb)
            i0, i1 = max(0, i - 1), min(n - 1, i + 1)
            tang = 0.5 * ((ra[i1] + rb[i1]) - (ra[i0] + rb[i0]))
            tn = float(np.linalg.norm(tang))
            if tn > 1e-6:
                tang /= tn
                perp = np.array([-tang[1], tang[0]])
            else:
                perp = np.array([1.0, 0.0])
            if span > 1e-4 and float(np.dot(pb - pa, perp)) < 0.0:
                perp = -perp
            pa = mid - 0.5 * min_chord_mm * perp
            pb = mid + 0.5 * min_chord_mm * perp

        tip_mul = 1.0
        if taper_start_tip and u_arr[i] < 0.05:
            tip_mul *= 0.48 + 0.52 * (u_arr[i] / 0.05)
        if taper_end_tip and u_arr[i] > 0.95:
            tip_mul *= 0.48 + 0.52 * ((1.0 - u_arr[i]) / 0.05)

        yh_eff = max(0.85, yh * tip_mul)
        e_eff = np.minimum(edge_ring, yh_eff * 0.82)
        y_mag = e_eff + np.maximum(0.0, yh_eff - e_eff) * yn_ring

        xz = pa[None, :] * (1.0 - t_ring[:, None]) + pb[None, :] * t_ring[:, None]
        y_vals = yoff + s_ring * y_mag
        rings.append(np.column_stack([xz[:, 0], y_vals, xz[:, 1]]))

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def sweep_tube_3d(
    pts_3d: np.ndarray,
    r_b: np.ndarray | float,
    r_n: np.ndarray | float,
    n_seg: int = 16,
    closed: bool = False,
    diamond: bool = False,
) -> mf.Manifold:
    pts = np.asarray(pts_3d, dtype=np.float64)
    n = len(pts)
    rb = np.full(n, float(r_b)) if np.isscalar(r_b) else np.asarray(r_b, dtype=np.float64)
    rn = np.full(n, float(r_n)) if np.isscalar(r_n) else np.asarray(r_n, dtype=np.float64)

    if diamond:
        ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        rad = np.array([1.0, 0.80, 1.0, 0.80, 1.0, 0.80, 1.0, 0.80])
        cu = rad * np.cos(ang)
        cv = rad * np.sin(ang)
    else:
        ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
        cu = np.cos(ang)
        cv = np.sin(ang)

    tangents = np.zeros_like(pts)
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tangents[i] = t / max(1e-12, float(np.linalg.norm(t)))

    _, b0, n0 = basis_from_vec(tangents[0])
    bs = [b0]
    ns = [n0]
    for i in range(1, n):
        t_prev = tangents[i - 1]
        t_curr = tangents[i]
        v = np.cross(t_prev, t_curr)
        s = float(np.linalg.norm(v))
        c = float(np.dot(t_prev, t_curr))
        if s < 1e-9:
            b_curr = bs[-1].copy()
        else:
            axis = v / s
            angle = math.atan2(s, max(-1.0, min(1.0, c)))
            k = axis
            b_prev = bs[-1]
            b_curr = (
                b_prev * math.cos(angle)
                + np.cross(k, b_prev) * math.sin(angle)
                + k * np.dot(k, b_prev) * (1.0 - math.cos(angle))
            )
        b_curr = b_curr - np.dot(b_curr, t_curr) * t_curr
        b_curr /= max(1e-12, float(np.linalg.norm(b_curr)))
        n_curr = np.cross(t_curr, b_curr)
        n_curr /= max(1e-12, float(np.linalg.norm(n_curr)))
        bs.append(b_curr)
        ns.append(n_curr)

    rings: List[np.ndarray] = []
    for i in range(n):
        ring = pts[i][None, :] + (rb[i] * cu)[:, None] * bs[i][None, :] + (rn[i] * cv)[:, None] * ns[i][None, :]
        rings.append(ring)

    return loft_rings_manifold(rings, cap_start=not closed, cap_end=not closed, closed_loop=closed)


def make_faceted_4pt_star(
    cx: float,
    cz: float,
    rx: float,
    rz: float,
    hy: float,
    waist_frac: float = 0.27,
    y_off: float = 0.0,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    wx = rx * waist_frac
    wz = rz * waist_frac
    pts2d = np.array([
        [0.0, +rz],
        [+wx, +wz],
        [+rx, 0.0],
        [+wx, -wz],
        [0.0, -rz],
        [-wx, -wz],
        [-rx, 0.0],
        [-wx, +wz],
    ], dtype=np.float64)
    if abs(rot_deg) > 1e-6:
        a = math.radians(rot_deg)
        ca, sa = math.cos(a), math.sin(a)
        R = np.array([[ca, -sa], [sa, ca]])
        pts2d = pts2d @ R.T

    e_hy = min(0.85, hy * 0.26)
    verts = []
    for px, pz in pts2d:
        verts.append([cx + px, y_off + e_hy, cz + pz])
    for px, pz in pts2d:
        verts.append([cx + px, y_off - e_hy, cz + pz])
    verts.append([cx, y_off + hy, cz])
    verts.append([cx, y_off - hy, cz])

    tris = []
    m = 8
    for i in range(m):
        j = (i + 1) % m
        tris.append((16, j, i))
        tris.append((17, m + i, m + j))
        tris.append((i, j, m + j))
        tris.append((i, m + j, m + i))

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = v_arr[t_arr[:, 0]].astype(np.float64), v_arr[t_arr[:, 1]].astype(np.float64), v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0:
        t_arr = t_arr[:, [0, 2, 1]]
    mesh = mf.Mesh(vert_properties=v_arr, tri_verts=t_arr)
    mesh.merge()
    return mf.Manifold(mesh)


def make_concave_faceted_star(
    cx: float,
    cz: float,
    r_top: float,
    r_bot: float,
    r_left: float,
    r_right: float,
    hy: float,
    waist_frac: float = 0.24,
    rot_deg: float = 0.0,
    y_off: float = 0.0,
    n_arc: int = 14,
    edge_hy: float = 1.05,
    left_tip_dz: float = 0.0,
    right_tip_dz: float = 0.0,
) -> mf.Manifold:
    """
    Smooth concave quadratic-Bezier 4-point faceted jewel star.
    Optional `left_tip_dz` / `right_tip_dz` gently aim side rays directly toward
    neighboring stars for 100% collinear, notch-free faceted star clusters!
    """
    tips = [
        np.array([0.0, +r_top], dtype=np.float64),
        np.array([+r_right, right_tip_dz], dtype=np.float64),
        np.array([0.0, -r_bot], dtype=np.float64),
        np.array([-r_left, left_tip_dz], dtype=np.float64),
    ]
    ctrls = [
        np.array([+r_right * waist_frac, +r_top * waist_frac + 0.35 * right_tip_dz], dtype=np.float64),
        np.array([+r_right * waist_frac, -r_bot * waist_frac + 0.35 * right_tip_dz], dtype=np.float64),
        np.array([-r_left * waist_frac,  -r_bot * waist_frac + 0.35 * left_tip_dz], dtype=np.float64),
        np.array([-r_left * waist_frac,  +r_top * waist_frac + 0.35 * left_tip_dz], dtype=np.float64),
    ]
    pts_list = []
    t_vals = np.linspace(0.0, 1.0, n_arc, endpoint=False)[:, None]
    for q in range(4):
        p0, p1, p2 = tips[q], ctrls[q], tips[(q + 1) % 4]
        seg = ((1.0 - t_vals) ** 2) * p0 + 2.0 * (1.0 - t_vals) * t_vals * p1 + (t_vals ** 2) * p2
        pts_list.append(seg)
    pts2d = np.vstack(pts_list)

    if abs(rot_deg) > 1e-6:
        a = math.radians(rot_deg)
        ca, sa = math.cos(a), math.sin(a)
        R = np.array([[ca, -sa], [sa, ca]], dtype=np.float64)
        pts2d = pts2d @ R.T

    e_hy = min(float(edge_hy), float(hy) * 0.35)
    m = len(pts2d)
    verts = []
    for px, pz in pts2d:
        verts.append([cx + px, y_off + e_hy, cz + pz])
    for px, pz in pts2d:
        verts.append([cx + px, y_off - e_hy, cz + pz])
    verts.append([cx, y_off + hy, cz])   # 2*m
    verts.append([cx, y_off - hy, cz])   # 2*m + 1

    tris = []
    for i in range(m):
        j = (i + 1) % m
        tris.append((2 * m, j, i))
        tris.append((2 * m + 1, m + i, m + j))
        tris.append((i, j, m + j))
        tris.append((i, m + j, m + i))

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    p0v = v_arr[t_arr[:, 0]].astype(np.float64)
    p1v = v_arr[t_arr[:, 1]].astype(np.float64)
    p2v = v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0v, np.cross(p1v, p2v)))) < 0:
        t_arr = t_arr[:, [0, 2, 1]]
    mesh = mf.Mesh(vert_properties=v_arr, tri_verts=t_arr)
    mesh.merge()
    return mf.Manifold(mesh)


def make_concave_star_tie(
    p_a: Tuple[float, float],
    p_b: Tuple[float, float],
    w_a: float,
    w_mid: float,
    w_b: float,
    hy_a: float,
    hy_mid: float,
    hy_b: float,
    arch_lift: float = 0.0,
    n_u: int = 24,
) -> mf.Manifold:
    """
    Seamless concave-waisted jewel-faceted bridge fusing two adjacent stars side-point-to-side-point.
    Eliminates brittle needle pinches AND eliminates ugly cylindrical sticks!
    """
    pa = np.asarray(p_a, dtype=np.float64)
    pb = np.asarray(p_b, dtype=np.float64)
    vec = pb - pa
    dist = max(1e-6, float(np.linalg.norm(vec)))
    tang = vec / dist
    perp = np.array([-tang[1], tang[0]], dtype=np.float64)  # points "upward" when moving left -> right
    if perp[1] < 0:
        perp = -perp

    u = np.linspace(0.0, 1.0, n_u)
    mid_c = 0.5 * (pa + pb) + arch_lift * perp
    center_line = ((1.0 - u)[:, None] ** 2) * pa + (2.0 * (1.0 - u) * u)[:, None] * mid_c + (u[:, None] ** 2) * pb

    # Smooth hourglass concave half-width: w_a at ends -> w_mid at waist (u=0.5) -> w_b
    hw_lin = (1.0 - u) * w_a + u * w_b
    pinch = 4.0 * u * (1.0 - u)  # 0 at ends, 1 at center
    hw = hw_lin * (1.0 - pinch) + w_mid * pinch
    # Slight upward concave emphasis so the underside arches gracefully like Genshin art!
    rail_top = center_line + hw[:, None] * perp[None, :]
    rail_bot = center_line - hw[:, None] * perp[None, :]

    hy_lin = (1.0 - u) * hy_a + u * hy_b
    hy_u = hy_lin * (1.0 - pinch) + hy_mid * pinch
    return sweep_two_rail_cad(
        rail_top, rail_bot, hy_u,
        profile_type="gothic_filigree", ridge_pos=0.50,
        edge_hy_a=0.95, edge_hy_b=0.95, nv=20, min_chord_mm=1.6,
    )


def make_flared_star_root(
    p_star_center: Tuple[float, float],
    p_arch_touch: Tuple[float, float],
    p_embed_end: Tuple[float, float],
    w_center: float,
    w_waist: float,
    w_flare: float,
    hy_center: float,
    hy_waist: float,
    hy_flare: float,
    n_u: int = 28,
) -> mf.Manifold:
    """
    Seamless concave-flared bottom star ray that extends directly from the star's center,
    narrows to a graceful faceted star-point waist, and flares smoothly into the arch surface
    so the support IS literally one continuous sculpted piece with the star (ZERO square posts!).
    """
    p0 = np.asarray(p_star_center, dtype=np.float64)
    p1 = np.asarray(p_arch_touch, dtype=np.float64)
    p2 = np.asarray(p_embed_end, dtype=np.float64)

    # Smooth 3-point centerline from star center -> arch touch -> hidden embed root
    d01 = float(np.linalg.norm(p1 - p0))
    d12 = float(np.linalg.norm(p2 - p1))
    u_touch = d01 / max(1e-6, d01 + d12)
    pts_c = sample_cubic_spline_2d([tuple(p0), tuple(0.5 * (p0 + p1)), tuple(p1), tuple(p2)], n_u)

    # Local perpendicular normal along centerline
    tangs = np.gradient(pts_c, axis=0)
    tnorm = np.maximum(1e-6, np.linalg.norm(tangs, axis=1))
    tangs /= tnorm[:, None]
    perps = np.column_stack([-tangs[:, 1], tangs[:, 0]])

    u = np.linspace(0.0, 1.0, n_u)
    # Smooth concave waist around u = 0.56 * u_touch, flaring cleanly to w_flare right at u = u_touch!
    u_waist = 0.55 * u_touch
    hw_knots = [
        (0.0,                w_center),
        (0.28 * u_touch,     0.55 * w_center + 0.45 * w_waist),
        (u_waist,            w_waist),
        (0.82 * u_touch,     0.45 * w_waist + 0.55 * w_flare),
        (u_touch,            w_flare),
        (min(0.99, u_touch + 0.10), 0.78 * w_flare),
        (1.0,                0.68 * w_flare),
    ]
    hy_knots = [
        (0.0,        hy_center),
        (u_waist,    hy_waist),
        (u_touch,    hy_flare),
        (1.0,        min(hy_flare, 2.3)),
    ]
    # Smooth cubic interpolation of half-width so the flare curve is 100% organic & concave!
    kw_u = np.array([k[0] for k in hw_knots], dtype=np.float64)
    kw_v = np.array([k[1] for k in hw_knots], dtype=np.float64)
    hw_u = np.clip(CubicSpline(kw_u, kw_v, bc_type="natural")(u), 1.5, 9.0)
    hy_u = interp_profile(hy_knots, u)

    rail_l = pts_c - hw_u[:, None] * perps
    rail_r = pts_c + hw_u[:, None] * perps
    return sweep_two_rail_cad(
        rail_l, rail_r, hy_u,
        profile_type="gothic_filigree", ridge_pos=0.50,
        edge_hy_a=0.95, edge_hy_b=0.95, nv=22, min_chord_mm=1.6,
    )


def make_faceted_diamond(
    cx: float,
    cz: float,
    rx: float,
    rz: float,
    hy: float,
    y_off: float = 0.0,
) -> mf.Manifold:
    pts2d = np.array([[0.0, +rz], [+rx, 0.0], [0.0, -rz], [-rx, 0.0]], dtype=np.float64)
    e_hy = min(0.85, hy * 0.28)
    verts = []
    for px, pz in pts2d:
        verts.append([cx + px, y_off + e_hy, cz + pz])
    for px, pz in pts2d:
        verts.append([cx + px, y_off - e_hy, cz + pz])
    verts.append([cx, y_off + hy, cz])
    verts.append([cx, y_off - hy, cz])
    tris = []
    for i in range(4):
        j = (i + 1) % 4
        tris.append((8, j, i))
        tris.append((9, 4 + i, 4 + j))
        tris.append((i, j, 4 + j))
        tris.append((i, 4 + j, 4 + i))
    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = v_arr[t_arr[:, 0]].astype(np.float64), v_arr[t_arr[:, 1]].astype(np.float64), v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0:
        t_arr = t_arr[:, [0, 2, 1]]
    mesh = mf.Mesh(vert_properties=v_arr, tri_verts=t_arr)
    mesh.merge()
    return mf.Manifold(mesh)


def make_5petal_blossom(
    cx: float,
    cz: float,
    radius: float,
    y_center: float,
    thickness: float = 5.6,
    rot_deg: float = 0.0,
    tilt_x_deg: float = 0.0,
    tilt_z_deg: float = 0.0,
) -> mf.Manifold:
    """Lush sculpted 5-petal cupped celestial blossom with crisp petal creases & raised pearl center."""
    parts: List[mf.Manifold] = []
    n_u = 20
    n_v = 20

    for k in range(5):
        ang0 = math.radians(rot_deg + k * 72.0)
        ca, sa = math.cos(ang0), math.sin(ang0)
        u_vals = np.linspace(0.08, 1.0, n_u)
        t_face = np.linspace(-1.0, 1.0, n_v)
        rings: List[np.ndarray] = []

        for u in u_vals:
            w = radius * (0.20 + 0.46 * math.sin(u * math.pi * 0.87) ** 0.75)
            r_dist = radius * u
            cup_y = -0.26 * radius * (u ** 1.42)
            th_u = thickness * (0.52 + 0.48 * math.sin(u * math.pi * 0.90) ** 0.62)
            edge_env = np.sqrt(np.clip(1.0 - t_face ** 2, 0.0, 1.0))
            # Sharper botanical petal valley crease catching raking light
            crease = 0.30 * np.exp(-((t_face / 0.20) ** 2)) * (0.30 + 0.70 * u)
            y_front = cup_y - 0.58 * th_u * edge_env * (1.0 - crease) - 0.35 * (1.0 - edge_env)
            y_back = cup_y + 0.45 * th_u * edge_env + 0.35 * (1.0 - edge_env)

            r_local = r_dist - 0.09 * radius * (u ** 3) * np.exp(-((t_face / 0.30) ** 2))
            x_loc = np.concatenate([r_local, r_local[::-1]])
            z_loc = np.concatenate([w * t_face, (w * t_face)[::-1]])
            y_loc = np.concatenate([y_front, y_back[::-1]])

            xr = x_loc * ca - z_loc * sa
            zr = x_loc * sa + z_loc * ca
            rings.append(np.column_stack([xr, y_loc, zr]))

        parts.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))

    # Raised pearl stamen + tiny surrounding stamen ring + sturdy calyx base
    pearl = mf.Manifold.sphere(radius * 0.28, 28).scale([1.0, 0.88, 1.0]).translate([0.0, -thickness * 0.48, 0.0])
    backing = mf.Manifold.cylinder(thickness * 0.75, radius * 0.46, radius * 0.35, 24).rotate([90.0, 0.0, 0.0]).translate([0.0, thickness * 0.46, 0.0])
    parts.extend([pearl, backing])

    flower = batch_union(parts)
    if abs(tilt_x_deg) > 1e-4 or abs(tilt_z_deg) > 1e-4:
        flower = flower.rotate([tilt_x_deg, 0.0, tilt_z_deg])
    return flower.translate([cx, y_center, cz])


# ==============================================================================
# Analytical Boolean-Engraved Starry Moon Orb (ZERO UV Zipper Aliasing!)
# ==============================================================================
def _make_sphere_vgroove_arc_cutter(
    radius: float,
    plane_normal: np.ndarray,
    plane_offset_frac: float,
    groove_depth: float,
    groove_half_w: float,
    n_seg: int = 128,
) -> mf.Manifold:
    """
    Build a razor-crisp analytical 3D V-groove torus cutter lying on the exact intersection
    circle of a sphere of `radius` with plane `n · p = plane_offset_frac * radius`.
    Boolean-subtracting this from `mf.Manifold.sphere` yields mirror-smooth, zero-aliasing
    CNC-engraved orbital tracks at ANY angle!
    """
    n_unit = np.asarray(plane_normal, dtype=np.float64)
    n_unit /= max(1e-12, float(np.linalg.norm(n_unit)))
    _, b_vec, t_vec = basis_from_vec(n_unit)

    d = float(plane_offset_frac) * radius
    r_circ = math.sqrt(max(1.0, radius * radius - d * d))
    center = d * n_unit

    # Build sharp 4-point diamond-V profile centered along the surface circle:
    # Inner tip plunges `groove_depth` radially INSIDE the sphere; outer crown extends
    # `+1.6 mm` outside the sphere so the boolean cut opens cleanly with 45-deg V walls!
    thetas = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    rings: List[np.ndarray] = []
    # Local 2D cross-section offsets: (radial_outward_from_sphere_surface, axial_along_plane_normal)
    prof_r = np.array([-groove_depth, 0.15, +1.80, 0.15], dtype=np.float64)
    prof_n = np.array([0.0, +groove_half_w, 0.0, -groove_half_w], dtype=np.float64)

    for th in thetas:
        dir_circ = math.cos(th) * b_vec + math.sin(th) * t_vec
        p_surf = center + r_circ * dir_circ
        # Outward unit normal of the sphere at p_surf!
        s_out = p_surf / max(1e-12, float(np.linalg.norm(p_surf)))
        # Tangent perpendicular to circle along sphere surface (points roughly along n_unit)
        s_tan = n_unit - np.dot(n_unit, s_out) * s_out
        s_tan /= max(1e-12, float(np.linalg.norm(s_tan)))
        ring = p_surf[None, :] + prof_r[:, None] * s_out[None, :] + prof_n[:, None] * s_tan[None, :]
        rings.append(ring)

    return loft_rings_manifold(rings, closed_loop=True)


def _make_sphere_surface_star_cutter(
    radius: float,
    direction: np.ndarray,
    star_r: float,
    depth: float,
) -> mf.Manifold:
    """Crisp 4-point faceted star punch oriented strictly along sphere outward normal."""
    d_unit = np.asarray(direction, dtype=np.float64)
    d_unit /= max(1e-12, float(np.linalg.norm(d_unit)))
    # Local star built in XZ plane with Y as depth axis -> rotate local -Y onto d_unit!
    _, b_vec, n_vec = basis_from_vec(d_unit)
    # Build 8-point 4-star polygon in local (u, v) tangent plane
    w = star_r * 0.28
    pts_uv = np.array([
        [0.0, +star_r], [+w, +w], [+star_r, 0.0], [+w, -w],
        [0.0, -star_r], [-w, -w], [-star_r, 0.0], [-w, +w],
    ], dtype=np.float64)
    p_surf = radius * d_unit
    # Inner tip plunges `depth` inside sphere, outer base sits `+2.0 mm` outside sphere
    p_inner = (radius - depth) * d_unit
    p_outer_c = (radius + 2.2) * d_unit

    verts = []
    # 0..7 outer ring slightly above sphere surface (+0.35 mm -> clean 45-deg bevel opening!)
    for u, v in pts_uv:
        verts.append(p_surf + 0.35 * d_unit + u * b_vec + v * n_vec)
    # 8..15 top cap ring (+2.2 mm outside)
    for u, v in pts_uv:
        verts.append(p_outer_c + u * 1.15 * b_vec + v * 1.15 * n_vec)
    verts.append(p_inner)    # 16 (plunge apex)
    verts.append(p_outer_c)  # 17 (outer cap)

    tris = []
    for i in range(8):
        j = (i + 1) % 8
        tris.append((16, i, j))
        tris.append((i, 8 + i, 8 + j))
        tris.append((i, 8 + j, j))
        tris.append((17, 8 + j, 8 + i))

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = v_arr[t_arr[:, 0]].astype(np.float64), v_arr[t_arr[:, 1]].astype(np.float64), v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0:
        t_arr = t_arr[:, [0, 2, 1]]
    mesh = mf.Mesh(vert_properties=v_arr, tri_verts=t_arr)
    mesh.merge()
    return mf.Manifold(mesh)


def build_starry_moon_orb(cfg: NocturneConfig) -> mf.Manifold:
    """
    Build the glass-smooth analytical Ø87.6 mm Starry Moon Orb with boolean V-groove
    orbital constellations, circular moon nodes, and 4-point star dimples matching
    `concept_front_ortho_clay.jpg` (symmetrical front & back for 360-degree spin!).
    """
    R = float(cfg.orb_radius)
    gd = float(cfg.orb_groove_depth)
    gw = float(cfg.orb_groove_half_w)
    sphere = mf.Manifold.sphere(R, int(cfg.orb_sphere_segs))

    cutters: List[mf.Manifold] = []

    # 1. Graceful tilted celestial orbital arcs (removed dead-vertical "+" cross meridian!)
    orbit_specs = [
        # (plane_normal, offset_frac, depth_mul, width_mul)
        (np.array([-0.46, -0.58, +0.67]), +0.26, 0.92, 0.90),   # Primary sweeping lower-left -> right orbit!
        (np.array([-0.46, -0.58, +0.67]), +0.13, 0.78, 0.75),   # Parallel twin upper companion orbit!
        (np.array([+0.78, -0.45, -0.43]), -0.22, 0.80, 0.78),   # Sweeping curved left crescent arc!
        (np.array([+0.58, -0.52, +0.62]), +0.30, 0.68, 0.70),   # Graceful high sweeping celestial arc (NO vertical '+'!)
        (np.array([+0.42, +0.60, +0.68]), +0.22, 0.85, 0.85),   # Back-hemisphere grand sweeping orbit (360 spin!)
    ]
    for nv, off, dm, wm in orbit_specs:
        cutters.append(_make_sphere_vgroove_arc_cutter(R, nv, off, gd * dm, gw * wm, n_seg=128))

    # 2. Crisp Circular Moon-Node Rings sitting right along the engraved orbits (front & back!)
    node_w_mul = 0.85 if cfg.hairline_orb_mode else 0.95
    node_specs = [
        # (direction_xyz, ring_radius_deg)
        (np.array([+0.64, -0.75, -0.15]), 4.4),    # Right-mid prominent moon node ring
        (np.array([-0.44, -0.76, -0.48]), 4.2),    # Lower-left moon node ring
        (np.array([-0.14, -0.84, -0.52]), 2.6),    # Lower-center small moon node ring
        (np.array([-0.62, +0.76, +0.16]), 4.4),    # Back-hemisphere moon node
        (np.array([+0.40, +0.78, -0.46]), 3.8),    # Back-hemisphere lower node
    ]
    for dvec, ang_deg in node_specs:
        cos_a = math.cos(math.radians(ang_deg))
        cutters.append(_make_sphere_vgroove_arc_cutter(R, dvec, cos_a, gd * 1.02, gw * node_w_mul, n_seg=64))

    # 3. Crisp Faceted 4-Point Constellation Star Dimples (front & back!)
    star_specs = [
        (np.array([-0.06, -0.96, +0.26]), 2.8),
        (np.array([+0.34, -0.90, +0.24]), 2.2),
        (np.array([-0.28, -0.88, +0.38]), 2.1),
        (np.array([+0.46, -0.84, +0.30]), 1.9),
        (np.array([-0.18, -0.97, +0.06]), 1.8),
        (np.array([+0.18, -0.92, -0.34]), 2.0),
        (np.array([+0.08, +0.96, +0.26]), 2.8),
        (np.array([-0.34, +0.90, +0.25]), 2.2),
        (np.array([+0.30, +0.88, -0.34]), 2.1),
    ]
    for dvec, sr in star_specs:
        cutters.append(_make_sphere_surface_star_cutter(R, dvec, star_r=sr, depth=cfg.orb_star_depth))

    orb = batch_diff(sphere, cutters)
    return orb.translate([cfg.orb_cx, 0.0, cfg.orb_cz])


# ==============================================================================
# Inner Crescent Frame (R02 — Tighter Blueprint Inner Void & Raised Top Arch!)
# ==============================================================================
def build_inner_crescent_frame(cfg: NocturneConfig) -> mf.Manifold:
    n = cfg.nu_major
    # Pulled inner rail ~3.5 mm closer to orb on left/top/lower-right to eliminate R01's red rim!
    # Still preserves >= 2.2 mm 3D spin clearance around Ø87.6 mm (R=43.8) orb everywhere!
    inner_pts = [
        (0.0, 68.5),
        (-22.0, 72.5),
        (-39.0, 86.0),
        (-46.0, 107.0),
        (-46.5, 128.5),
        (-42.5, 150.5),   # Slightly cleaner upper-left void opening (removes yellow sliver at 10:30!)
        (-30.0, 166.5),   # Clean upper-left inner arch void!
        (-12.5, 172.0),
        (0.0, 169.0),
        (16.0, 170.5),
        (34.0, 161.5),    # Slightly tighter upper-right arch (fills red wedge at 1:30!)
        (46.8, 146.5),
        (51.5, 126.5),    # Tighter right inner curve (fills red wedge at 3:00-4:00!)
        (47.2, 102.0),
        (37.5, 83.5),
        (22.0, 71.0),
        (0.0, 68.5),
    ]
    outer_pts = [
        (0.0, 51.0),
        (-30.0, 57.5),
        (-54.5, 74.5),
        (-68.5, 99.0),
        (-73.5, 126.0),
        (-67.5, 154.0),
        (-52.0, 177.0),
        (-27.0, 192.0),
        (-1.0, 197.0),     # Raised +2.5 mm to fill R01's red crest under crown stems!
        (25.0, 192.0),
        (49.0, 179.0),
        (65.5, 158.0),
        (72.0, 132.0),
        (69.0, 102.0),
        (56.0, 76.0),
        (33.0, 58.0),
        (0.0, 51.0),
    ]
    ra = sample_cubic_spline_2d(inner_pts, n)
    rb = sample_cubic_spline_2d(outer_pts, n)
    u = np.linspace(0.0, 1.0, n)
    keel_boost = np.exp(-((u / 0.14) ** 2)) + np.exp(-(((1.0 - u) / 0.14) ** 2))
    # Also gently swell upper arch near u = 0.50 (heart-cusp cathedral vault -> smooth side profile!)
    arch_boost = 2.8 * np.exp(-(((u - 0.50) / 0.12) ** 2))
    hy = cfg.crescent_half_y + (cfg.crescent_keel_half_y - cfg.crescent_half_y) * keel_boost + arch_boost

    h = n // 2
    arc1 = sweep_two_rail_cad(ra[:h + 4], rb[:h + 4], hy[:h + 4], profile_type="crescent_ribbon", bevel_frac=0.22, edge_hy_a=2.0, edge_hy_b=2.2, nv=cfg.nv_profile)
    arc2 = sweep_two_rail_cad(ra[h - 3:], rb[h - 3:], hy[h - 3:], profile_type="crescent_ribbon", bevel_frac=0.22, edge_hy_a=2.0, edge_hy_b=2.2, nv=cfg.nv_profile)
    ra_k = np.vstack([ra[-6:], ra[1:7]])
    rb_k = np.vstack([rb[-6:], rb[1:7]])
    hy_k = np.concatenate([hy[-6:], hy[1:7]])
    keel_bridge = sweep_two_rail_cad(ra_k, rb_k, hy_k, profile_type="crescent_ribbon", bevel_frac=0.22, edge_hy_a=2.2, edge_hy_b=2.4, nv=cfg.nv_profile)
    crescent = batch_union([arc1, arc2, keel_bridge])

    # Crisp architectural baroque panel step groove along upper arch face (catches raking clay light!)
    if cfg.include_crescent_panel_grooves:
        groove_cutters = []
        mid_rail = 0.56 * ra + 0.44 * rb
        for sign_y in (-1.0, 1.0):
            # Upper crescent panel groove from above left gothic scroll (u=0.27) over top to right mid (u=0.78)
            i0, i1 = int(n * 0.27), int(n * 0.78)
            g_pts = np.column_stack([mid_rail[i0:i1, 0], sign_y * (hy[i0:i1] - 0.8), mid_rail[i0:i1, 1]])
            groove_cutters.append(sweep_tube_3d(g_pts, r_b=1.45, r_n=1.90, diamond=True))
        crescent = batch_diff(crescent, groove_cutters)

    return crescent


# ==============================================================================
# Gothic Baroque Filigree Molding (R02 — Sleek Cathedral Vault, ZERO Side Tusks!)
# ==============================================================================
def build_gothic_filigree_trim(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    n = cfg.nu_minor
    u = np.linspace(0.0, 1.0, n)

    # 1. Left-to-Top Baroque Filigree Molding (proud +3.2 mm architectural gothic crest!)
    left_fil_in = sample_cubic_spline_2d([
        (-54.0, 79.0),
        (-62.5, 102.0),
        (-59.0, 126.0),
        (-56.5, 150.0),
        (-41.0, 171.0),
        (-21.0, 178.0),
        (-6.0, 173.5),
    ], n)
    left_fil_out = sample_cubic_spline_2d([
        (-62.0, 76.0),
        (-73.0, 104.0),
        (-72.5, 130.0),
        (-65.5, 156.5),
        (-47.5, 180.5),
        (-24.0, 188.5),
        (-2.5, 187.0),
    ], n)
    hy_lf = interp_profile([(0.0, 10.5), (0.35, cfg.filigree_half_y), (0.80, cfg.filigree_half_y + 1.8), (1.0, 15.8)], u)
    parts.append(sweep_two_rail_cad(
        left_fil_in, left_fil_out, hy_lf,
        profile_type="gothic_filigree", ridge_pos=0.45, edge_hy_a=1.8, edge_hy_b=1.8, nv=26, taper_start_tip=True,
    ))

    # Sleek Blended Cathedral Heart-Cusp Peak at (-1.5, 163.5):
    # At Z=163.5 (dz=40.0), R=43.8 orb surface is |Y| = 17.8 mm.
    # Because our upper crescent & filigree arch ALREADY smoothly swells to hy = 15.8 mm at X=0,
    # vaulting the cusp tip gently from ±14.2 mm -> ±20.0 mm over 24 mm creates a razor-sleek
    # cathedral jewel bezel in side view with ZERO jutting eyebrow tusks AND +2.2 mm orb clearance!
    for sign_y in (-1.0, 1.0):
        cusp_in = sample_cubic_spline_2d([(-28.0, 176.0), (-14.0, 174.0), (-5.5, 169.5), (-1.5, 162.5)], 36)
        cusp_out = sample_cubic_spline_2d([(-26.0, 187.0), (-11.0, 185.5), (-2.0, 180.5), (1.5, 171.5)], 36)
        uc = np.linspace(0.0, 1.0, 36)
        y_off_c = sign_y * (10.5 + 9.8 * (uc ** 1.30))
        hy_c = interp_profile([(0.0, 4.6), (0.55, 3.8), (1.0, 2.0)], uc)
        parts.append(sweep_two_rail_cad(
            cusp_in, cusp_out, hy_c,
            profile_type="gothic_filigree", ridge_pos=0.48, edge_hy_a=1.2, edge_hy_b=1.2,
            y_offset_u=y_off_c, nv=22, taper_end_tip=True,
        ))
        rcusp_in = sample_cubic_spline_2d([(0.0, 168.5), (7.0, 173.0), (19.0, 174.5), (34.0, 169.5)], 32)
        rcusp_out = sample_cubic_spline_2d([(0.0, 180.0), (11.0, 184.5), (25.0, 185.5), (40.0, 179.0)], 32)
        ur = np.linspace(0.0, 1.0, 32)
        y_off_r = sign_y * (10.0 + 9.2 * ((1.0 - ur) ** 1.40))
        hy_r = interp_profile([(0.0, 3.0), (0.4, 4.2), (1.0, 4.4)], ur)
        parts.append(sweep_two_rail_cad(
            rcusp_in, rcusp_out, hy_r,
            profile_type="gothic_filigree", ridge_pos=0.45, edge_hy_a=1.2, edge_hy_b=1.2,
            y_offset_u=y_off_r, nv=22, taper_start_tip=True,
        ))

    # 2. Right Upper Arch Filigree Molding
    right_fil_in = sample_cubic_spline_2d([
        (2.0, 172.0), (22.0, 173.5), (41.0, 164.0), (53.5, 147.0), (59.0, 126.0), (54.0, 102.0),
    ], n)
    right_fil_out = sample_cubic_spline_2d([
        (2.0, 185.5), (26.0, 186.5), (49.0, 175.5), (63.5, 154.0), (69.0, 128.0), (63.0, 100.0),
    ], n)
    hy_rf = interp_profile([(0.0, 13.8), (0.35, cfg.filigree_half_y), (0.82, 12.2), (1.0, 9.6)], u)
    parts.append(sweep_two_rail_cad(
        right_fil_in, right_fil_out, hy_rf,
        profile_type="gothic_filigree", ridge_pos=0.48, edge_hy_a=1.7, edge_hy_b=1.7, nv=26, taper_end_tip=True,
    ))

    # 3. Mid-Left Gothic Scroll Spur & Lower-Left Chevron Ridge
    spur_in = sample_cubic_spline_2d([(-58.5, 113.0), (-53.5, 122.0), (-55.5, 134.0), (-62.5, 144.5)], 36)
    spur_out = sample_cubic_spline_2d([(-70.5, 112.0), (-73.5, 125.0), (-71.5, 139.0), (-67.0, 147.5)], 36)
    us = np.linspace(0.0, 1.0, 36)
    parts.append(sweep_two_rail_cad(
        spur_in, spur_out, interp_profile([(0.0, 11.4), (0.45, 14.8), (1.0, 11.0)], us),
        profile_type="gothic_filigree", ridge_pos=0.42, edge_hy_a=1.7, edge_hy_b=1.7, nv=22,
    ))
    chev_in = sample_cubic_spline_2d([(-55.5, 91.0), (-57.0, 105.0), (-52.0, 115.5)], 28)
    chev_out = sample_cubic_spline_2d([(-68.0, 94.0), (-71.5, 108.0), (-67.0, 122.0)], 28)
    parts.append(sweep_two_rail_cad(
        chev_in, chev_out, np.full(28, 14.2),
        profile_type="gothic_filigree", ridge_pos=0.50, edge_hy_a=1.6, edge_hy_b=1.6, nv=20,
    ))

    # 4. Lower-Right Sculpted Floral Calyx Clasp (sleek side profile — hugs crescent & front blossoms!)
    calyx_base_in = sample_cubic_spline_2d([(-10.0, 56.5), (12.0, 59.5), (34.0, 65.5), (48.0, 68.0), (59.5, 60.0)], 44)
    calyx_base_out = sample_cubic_spline_2d([(-12.0, 50.5), (14.0, 52.0), (36.0, 56.5), (51.0, 58.5), (59.5, 60.0)], 44)
    ub = np.linspace(0.0, 1.0, 44)
    parts.append(sweep_two_rail_cad(
        calyx_base_in, calyx_base_out, interp_profile([(0.0, 13.5), (0.5, 14.4), (0.85, 11.0), (1.0, 3.4)], ub),
        profile_type="gothic_filigree", ridge_pos=0.50, edge_hy_a=1.6, edge_hy_b=1.6, nv=22, taper_end_tip=True,
    ))

    # 4b. Inner upward calyx leaf: sits cleanly on FRONT (-Y) cradling the front blossoms cleanly (NO rear prong!),
    #     shifting just gently from Y=-12 -> -20.8 mm (clears orb cleanly at (35.5, 104.5) where orb |Y|=17.2 mm!)
    leaf1_in = sample_cubic_spline_2d([(24.0, 64.5), (30.5, 77.5), (34.0, 91.5), (35.5, 105.0)], 36)
    leaf1_out = sample_cubic_spline_2d([(36.5, 60.5), (46.0, 73.0), (48.0, 87.5), (35.5, 105.0)], 36)
    ul1 = np.linspace(0.0, 1.0, 36)
    y_off_l1 = -(10.0 + 10.6 * (ul1 ** 1.25))
    hy_l1 = interp_profile([(0.0, 5.2), (0.45, 4.4), (0.85, 2.8), (1.0, 1.5)], ul1)
    parts.append(sweep_two_rail_cad(
        leaf1_in, leaf1_out, hy_l1,
        profile_type="fluted_feather", ridge_pos=0.46, edge_hy_a=1.0, edge_hy_b=1.0,
        y_offset_u=y_off_l1, nv=22, taper_end_tip=True,
    ))

    # 4c. Outer sweeping calyx blade (outside orb radius -> lush double-sided Y=0 sculpted leaf!)
    leaf2_in = sample_cubic_spline_2d([(34.5, 63.0), (45.0, 77.0), (49.5, 96.0), (46.5, 117.5)], 40)
    leaf2_out = sample_cubic_spline_2d([(47.5, 60.0), (61.5, 76.5), (64.0, 98.5), (46.5, 117.5)], 40)
    ul2 = np.linspace(0.0, 1.0, 40)
    parts.append(sweep_two_rail_cad(
        leaf2_in, leaf2_out, interp_profile([(0.0, 12.8), (0.45, 13.4), (0.85, 8.6), (1.0, 2.4)], ul2),
        profile_type="fluted_feather", ridge_pos=0.45, edge_hy_a=1.5, edge_hy_b=1.5, nv=24, taper_end_tip=True,
    ))

    # 5. Bottom Keel Gothic Diamond Finial Base
    keel_in = sample_cubic_spline_2d([(-13.0, 54.0), (-3.0, 51.0), (7.5, 47.5), (0.0, 42.0)], 32)
    keel_out = sample_cubic_spline_2d([(-14.0, 50.0), (-6.5, 45.0), (-3.5, 41.5), (0.0, 42.0)], 32)
    uk = np.linspace(0.0, 1.0, 32)
    parts.append(sweep_two_rail_cad(
        keel_in, keel_out, interp_profile([(0.0, 11.2), (0.5, 9.0), (1.0, 4.4)], uk),
        profile_type="gothic_filigree", ridge_pos=0.50, edge_hy_a=1.5, edge_hy_b=1.5, nv=20,
    ))

    return batch_union(parts)


# ==============================================================================
# White Left Wings, Bow & Hanging Ribbons (R02 — Exact Winglet, Full Bow, Crisp Pleats!)
# ==============================================================================
def build_left_wings_and_bow(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    n = cfg.nu_major
    u = np.linspace(0.0, 1.0, n)

    # 1a. Tall Soaring Upper-Left Feather Plume (apex (-42.5, 250.0))
    lw_out = sample_cubic_spline_2d([
        (-73.5, 118.0),
        (-77.5, 148.0),
        (-70.0, 177.0),
        (-54.5, 204.5),
        (-42.5, 229.0),
        (-42.5, 250.0),
    ], n)
    lw_in = sample_cubic_spline_2d([
        (-65.5, 118.0),
        (-63.5, 148.0),
        (-52.5, 174.0),
        (-33.5, 194.0),
        (-31.5, 222.0),
        (-42.5, 250.0),
    ], n)
    hy_lw = interp_profile([(0.0, 8.6), (0.28, cfg.wing_left_hy), (0.62, 8.8), (0.86, 5.0), (1.0, 1.6)], u)
    main_left_plume = sweep_two_rail_cad(
        lw_out, lw_in, hy_lw,
        profile_type="fluted_feather", ridge_pos=0.42, edge_hy_a=1.2, edge_hy_b=1.2, nv=cfg.nv_profile, taper_end_tip=True,
    )

    # Crisp Sweeping Celestial Diamond Filigree Groove aligned along the soaring plume axis!
    # R03 FIX: Follows exact local feather surface thickness Y(z) so it carves a uniform delicate
    # 0.55 mm hairline diamond emblem with ZERO deep pinched divot!
    if cfg.include_diamond_feather_motif:
        cutters = []
        dia_pts_a = sample_cubic_spline_2d([(-61.0, 166.0), (-54.5, 187.0), (-42.0, 209.0)], 32)
        dia_pts_b = sample_cubic_spline_2d([(-61.0, 166.0), (-46.5, 183.0), (-42.0, 209.0)], 32)
        spine_pts = sample_cubic_spline_2d([(-67.5, 142.0), (-57.5, 172.0), (-45.0, 206.0), (-41.5, 233.0)], 36)

        def plume_surface_y(z_arr: np.ndarray) -> np.ndarray:
            # Approximate local half-thickness along plume height Z in [140..235]
            u_est = np.clip((z_arr - 118.0) / (250.0 - 118.0), 0.0, 1.0)
            return interp_profile([(0.0, 8.6), (0.28, cfg.wing_left_hy), (0.62, 8.8), (0.86, 5.0), (1.0, 1.6)], u_est)

        r_gro = 0.72 if cfg.hairline_orb_mode else 1.15
        r_dep = 1.05 if cfg.hairline_orb_mode else float(cfg.feather_diamond_depth_mm)
        for sign_y in (-1.0, 1.0):
            for pts2 in (dia_pts_a, dia_pts_b):
                ys = sign_y * (plume_surface_y(pts2[:, 1]) + 0.15)
                p3 = np.column_stack([pts2[:, 0], ys, pts2[:, 1]])
                cutters.append(sweep_tube_3d(p3, r_b=r_gro, r_n=r_dep, diamond=True))
            ys_s = sign_y * (plume_surface_y(spine_pts[:, 1]) + 0.25)
            ps3 = np.column_stack([spine_pts[:, 0], ys_s, spine_pts[:, 1]])
            cutters.append(sweep_tube_3d(ps3, r_b=0.65 if cfg.hairline_orb_mode else 0.85, r_n=0.95 if cfg.hairline_orb_mode else 1.45, diamond=True))
        main_left_plume = batch_diff(main_left_plume, cutters)
    parts.append(main_left_plume)

    # 1b. Secondary Trailing Feather Spike tucking beside main plume (tip (-27.5, 224.0))
    us2 = np.linspace(0.0, 1.0, 48)
    sec_out = sample_cubic_spline_2d([(-48.0, 178.0), (-36.0, 196.0), (-30.5, 211.0), (-27.5, 224.0)], 48)
    sec_in = sample_cubic_spline_2d([(-37.0, 180.0), (-27.0, 196.0), (-26.0, 210.0), (-27.5, 224.0)], 48)
    parts.append(sweep_two_rail_cad(
        sec_out, sec_in, interp_profile([(0.0, 7.8), (0.45, 6.4), (0.85, 3.6), (1.0, 1.4)], us2),
        profile_type="fluted_feather", ridge_pos=0.45, edge_hy_a=1.0, edge_hy_b=1.0, nv=22, taper_end_tip=True,
    ))

    # 2. Mid-Left Twin Feather Winglet (R03 FIX: fills remaining small red notch at 65% height!)
    if cfg.winglet_notch_fill:
        wl1_in = sample_cubic_spline_2d([(-65.0, 118.0), (-69.5, 143.0), (-77.5, 162.5), (-91.5, 174.5)], 48)
        wl1_out = sample_cubic_spline_2d([(-79.5, 115.0), (-88.0, 140.0), (-91.5, 159.5), (-91.5, 174.5)], 48)
    else:
        wl1_in = sample_cubic_spline_2d([(-67.0, 115.0), (-73.0, 141.0), (-80.5, 162.0), (-91.5, 174.5)], 48)
        wl1_out = sample_cubic_spline_2d([(-79.5, 115.0), (-88.5, 140.0), (-91.5, 159.0), (-91.5, 174.5)], 48)
    parts.append(sweep_two_rail_cad(
        wl1_in, wl1_out, interp_profile([(0.0, 7.6), (0.4, 6.8), (0.85, 3.5), (1.0, 1.4)], us2),
        profile_type="fluted_feather", ridge_pos=0.46, edge_hy_a=1.0, edge_hy_b=1.0, nv=24, taper_end_tip=True,
    ))
    #    Outer curved feather sweeps closer & higher to exact tip (-106.5, 165.5) (eliminating R01's lower blue bulge!)
    wl2_in = sample_cubic_spline_2d([(-71.5, 113.0), (-82.5, 134.0), (-94.0, 153.5), (-106.5, 165.5)], 48)
    wl2_out = sample_cubic_spline_2d([(-78.5, 111.0), (-88.0, 129.0), (-96.5, 149.0), (-106.5, 165.5)], 48)
    parts.append(sweep_two_rail_cad(
        wl2_in, wl2_out, interp_profile([(0.0, 6.8), (0.4, 6.0), (0.85, 3.2), (1.0, 1.3)], us2),
        profile_type="fluted_feather", ridge_pos=0.48, edge_hy_a=0.95, edge_hy_b=0.95, nv=24, taper_end_tip=True,
    ))

    # 3. Crisp Sculpted 3D Ribbon Bow at (-74, 107) — defined cinched bow loops (NOT marshmallow lobes!)
    #    Shifted cleanly outward to X=-74 so core separation NEVER pinches the bow knot or severs the left tails!
    ub = np.linspace(0.0, 1.0, 44)
    bow_u_top = sample_cubic_spline_2d([(-71.0, 111.5), (-82.5, 115.5), (-95.0, 109.5), (-100.5, 99.5)], 44)
    bow_u_bot = sample_cubic_spline_2d([(-71.0, 105.0), (-82.0, 101.0), (-93.0, 95.5), (-100.5, 99.5)], 44)
    parts.append(sweep_two_rail_cad(
        bow_u_top, bow_u_bot, interp_profile([(0.0, 6.2), (0.55, 8.6), (0.88, 7.2), (1.0, 2.8)], ub),
        profile_type="bow_pillow", edge_hy_a=1.3, edge_hy_b=1.3, nv=26,
    ))
    bow_l_top = sample_cubic_spline_2d([(-71.0, 106.5), (-84.0, 99.5), (-96.5, 89.5), (-91.5, 76.5)], 44)
    bow_l_bot = sample_cubic_spline_2d([(-69.5, 100.0), (-77.5, 88.5), (-84.0, 77.5), (-91.5, 76.5)], 44)
    parts.append(sweep_two_rail_cad(
        bow_l_top, bow_l_bot, interp_profile([(0.0, 6.0), (0.55, 8.2), (0.88, 6.8), (1.0, 2.6)], ub),
        profile_type="bow_pillow", edge_hy_a=1.2, edge_hy_b=1.2, nv=26,
    ))
    # Crisp rectangular-cushion ribbon knot solidly uniting upper winglet, bow loops, and BOTH hanging ribbon tails!
    knot = mf.Manifold.sphere(7.4, 28).scale([0.92, 1.25, 1.15]).translate([-73.5, 0.0, 106.5])
    parts.append(knot)

    # 4. Twin Tapered Hanging Left Ribbon Tails — rooted SOLIDLY inside (-74, 104) outside core seam!
    #    Balances the long right hanging ribbon tail gracefully down-left to (-99, 25)!
    ur = np.linspace(0.0, 1.0, 56)
    rib_lo_a = sample_cubic_spline_2d([(-75.5, 105.0), (-81.5, 76.0), (-90.0, 50.0), (-99.0, 25.0)], 56)
    rib_lo_b = sample_cubic_spline_2d([(-69.0, 102.0), (-72.0, 72.0), (-78.0, 44.0), (-89.5, 29.0), (-99.0, 25.0)], 56)
    parts.append(sweep_two_rail_cad(
        rib_lo_a, rib_lo_b, interp_profile([(0.0, 6.8), (0.45, cfg.ribbon_hy), (0.85, 4.4), (1.0, 1.6)], ur),
        profile_type="satin_ribbon", edge_hy_a=1.1, edge_hy_b=1.1, nv=26, taper_end_tip=True,
    ))
    # Inner shorter tucked left ribbon tail (solidly rooted at (-72, 103) -> sweeps cleanly to (-71, 40)!)
    rib_li_a = sample_cubic_spline_2d([(-74.0, 104.0), (-74.5, 77.0), (-75.0, 53.0), (-78.5, 36.5)], 44)
    rib_li_b = sample_cubic_spline_2d([(-68.5, 100.0), (-68.5, 73.0), (-68.8, 51.0), (-72.0, 40.5)], 44)
    parts.append(sweep_two_rail_cad(
        rib_li_a, rib_li_b, interp_profile([(0.0, 5.8), (0.5, 4.8), (1.0, 1.6)], ub),
        profile_type="satin_ribbon", edge_hy_a=1.0, edge_hy_b=1.0, nv=22, taper_end_tip=True,
    ))

    return batch_union(parts)


# ==============================================================================
# White Right Cascading Wing & Ribbon (R02 — Layered Feather Grooves + Sleek Tail!)
# ==============================================================================
def build_right_wing_and_ribbon(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    n = cfg.nu_major
    u = np.linspace(0.0, 1.0, n)

    # 1. Main Cascading Right Wing Blade
    rw_out = sample_cubic_spline_2d([
        (-13.0, 193.5), (17.0, 196.5), (48.0, 184.5), (72.5, 162.0), (84.5, 134.0), (92.0, 105.0), (109.0, 82.0),
    ], n)
    rw_in = sample_cubic_spline_2d([
        (-13.0, 186.0), (18.0, 185.0), (44.0, 174.5), (60.0, 152.0), (65.0, 126.0), (74.0, 99.0), (109.0, 82.0),
    ], n)
    hy_rw = interp_profile([(0.0, 5.0), (0.20, 9.0), (0.50, cfg.wing_right_hy), (0.82, 6.4), (1.0, 1.6)], u)
    main_rw = sweep_two_rail_cad(
        rw_out, rw_in, hy_rw,
        profile_type="fluted_feather", ridge_pos=0.42, edge_hy_a=1.1, edge_hy_b=1.1, nv=cfg.nv_profile,
        taper_start_tip=True, taper_end_tip=True,
    )

    # Crisp layered feather parting V-grooves sweeping gracefully down the right wing!
    if cfg.include_right_wing_parting_grooves:
        g_cuts = []
        p_groove = sample_cubic_spline_2d([(24.0, 189.0), (54.0, 173.0), (72.5, 145.0), (80.0, 114.0), (92.5, 92.0)], 40)
        for sign_y in (-1.0, 1.0):
            g3 = np.column_stack([p_groove[:, 0], np.full(len(p_groove), sign_y * 8.6), p_groove[:, 1]])
            g_cuts.append(sweep_tube_3d(g3, r_b=1.10, r_n=1.80, diamond=True))
        main_rw = batch_diff(main_rw, g_cuts)
    parts.append(main_rw)

    # 2. Upper-Right Outward Feather Barb Flare — blended smoothly into main_rw curve (ZERO boxy shelf!)
    ub = np.linspace(0.0, 1.0, 48)
    b1_out = sample_cubic_spline_2d([(40.0, 185.0), (62.0, 173.0), (80.0, 160.0), (96.0, 152.5)], 48)
    b1_in = sample_cubic_spline_2d([(48.0, 173.0), (66.0, 159.0), (80.5, 148.5), (96.0, 152.5)], 48)
    parts.append(sweep_two_rail_cad(
        b1_out, b1_in, interp_profile([(0.0, 8.6), (0.45, 7.6), (0.85, 4.0), (1.0, 1.5)], ub),
        profile_type="fluted_feather", ridge_pos=0.45, edge_hy_a=1.1, edge_hy_b=1.1, nv=26, taper_end_tip=True,
    ))

    # 3. Inner Layered Draping Feather Tip (smooth flowing curve to (+82, 83)!)
    us = np.linspace(0.0, 1.0, 48)
    b2_out = sample_cubic_spline_2d([(64.0, 150.0), (76.0, 126.0), (82.0, 102.0), (82.5, 83.0)], 48)
    b2_in = sample_cubic_spline_2d([(58.0, 142.0), (65.0, 118.0), (69.5, 96.0), (82.5, 83.0)], 48)
    parts.append(sweep_two_rail_cad(
        b2_out, b2_in, interp_profile([(0.0, 8.6), (0.45, 7.8), (0.85, 4.6), (1.0, 1.6)], us),
        profile_type="fluted_feather", ridge_pos=0.45, edge_hy_a=1.1, edge_hy_b=1.1, nv=24, taper_end_tip=True,
    ))

    # 4. Lower-Right Hanging Pleated Ribbon Tail (rooted cleanly at X=+70..+76 outside core seam -> drops to (+86, 8.5)!)
    ur = np.linspace(0.0, 1.0, 56)
    rr1_a = sample_cubic_spline_2d([(74.0, 104.0), (80.0, 74.0), (85.5, 46.0), (88.5, 26.0), (85.5, 8.5)], 56)
    rr1_b = sample_cubic_spline_2d([(66.5, 99.0), (67.5, 68.0), (70.0, 42.0), (76.5, 21.0), (85.5, 8.5)], 56)
    parts.append(sweep_two_rail_cad(
        rr1_a, rr1_b, interp_profile([(0.0, 6.4), (0.45, cfg.ribbon_hy + 0.4), (0.82, 4.6), (1.0, 1.6)], ur),
        profile_type="satin_ribbon", edge_hy_a=1.1, edge_hy_b=1.1, nv=26, taper_end_tip=True,
    ))
    rr2_a = sample_cubic_spline_2d([(70.5, 100.0), (71.0, 72.0), (71.5, 48.0), (72.5, 29.0)], 44)
    rr2_b = sample_cubic_spline_2d([(65.5, 95.0), (65.5, 68.0), (65.8, 46.0), (66.5, 31.5)], 44)
    parts.append(sweep_two_rail_cad(
        rr2_a, rr2_b, interp_profile([(0.0, 5.4), (0.5, 4.6), (1.0, 1.6)], ub[:44]),
        profile_type="satin_ribbon", edge_hy_a=1.0, edge_hy_b=1.0, nv=22, taper_end_tip=True,
    ))

    return batch_union(parts)


# ==============================================================================
# 6 Sculpted 5-Petal Moon Blossoms (R02 — +13% Fuller & Crisper Botanical Relief!)
# ==============================================================================
def build_blossom_cluster(cfg: NocturneConfig) -> mf.Manifold:
    s = float(cfg.blossom_scale)
    # 7-blossom lush garland sweeping gracefully from upper-left (-42, 95.5) across bottom to lower-right (+30, 84)!
    blossoms_spec = [
        (-42.5, 96.0,  7.6 * s,  18.0, -7.0,  20.0, -2.5),
        (-39.5, 83.5, 10.4 * s,  42.0, -9.0,  16.0, -3.5),
        (-28.5, 71.0, 10.8 * s,  12.0, -12.0, 10.0, -2.2),
        (-10.5, 67.5, 13.8 * s,  26.0, -13.0,  2.0, -1.6),
        ( +9.0, 71.0, 10.0 * s,  55.0, -12.0, -8.0, -1.6),
        (+22.5, 76.0,  8.6 * s,  32.0, -9.0, -15.0, -2.4),
        (+30.0, 85.0,  7.0 * s,  64.0, -7.0, -20.0, -2.8),  # Extra lower-right blossom closing the garland gap!
    ]
    parts: List[mf.Manifold] = []
    for cx, cz, rad, rot_d, tx, tz, dy_extra in blossoms_spec:
        dist_xz = math.hypot(cx - cfg.orb_cx, cz - cfg.orb_cz)
        if dist_xz < cfg.orb_radius + 2.5:
            r_in = min(dist_xz, cfg.orb_radius - 1.0)
            y_sphere_front = -math.sqrt(max(0.0, cfg.orb_radius ** 2 - r_in ** 2))
            y_pos = min(cfg.blossom_y_offset + dy_extra, y_sphere_front - 4.4)
        else:
            y_pos = cfg.blossom_y_offset + dy_extra

        parts.append(make_5petal_blossom(
            cx=cx, cz=cz, radius=rad, y_center=y_pos,
            thickness=cfg.blossom_thickness, rot_deg=rot_d, tilt_x_deg=tx, tilt_z_deg=tz,
        ))
        stalk_len = abs(y_pos) + 4.0
        stalk = (
            mf.Manifold.cylinder(stalk_len, rad * 0.40, rad * 0.34, 20)
            .rotate([-90.0, 0.0, 0.0])
            .translate([cx, y_pos + 1.2, cz])
        )
        parts.append(stalk)

    return batch_union(parts)


# ==============================================================================
# Seamless Concave 4-Point Star Tiara & Linked Upper-Right Twin Stars
# (ZERO Square/Cylindrical Support Posts — Bottom Star Points Flare Seamlessly!)
# ==============================================================================
def build_top_crown_and_stars(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []

    # --------------------------------------------------------------------------
    # 1. TOP 3-STAR TIARA (Exact User Reference — Raised Large Center Star Rooted
    #    on Its Own Flared Bottom Point, with Small Left & Right Stars Floating!)
    #    - All 3 are true concave quadratic-Bezier 4-point faceted stars fused cleanly
    #      side-point-to-side-point via sculpted concave faceted saddle bridges.
    #    - ONLY the large center star's own bottom point sweeps smoothly down through a
    #      graceful concave waist and flares directly into the very crest of the arch!
    #    - Small left & right stars hover completely free above the arch (ZERO pegs!).
    # --------------------------------------------------------------------------
    hy_c = max(4.4, float(cfg.crown_hy) * 1.18)
    hy_s = max(3.8, hy_c * 0.86)

    c_mid = (+0.5, 214.0)   # Raised prominent center star!
    c_l   = (-17.2, 209.6)  # Floating left 4-point star (collinear sweep into center!)
    c_r   = (+18.2, 209.6)  # Floating right 4-point star (collinear sweep into center!)

    # Aim center star's left & right tips straight down-outward toward c_l & c_r -> ZERO step/ear notch!
    star_mid = make_concave_faceted_star(
        cx=c_mid[0], cz=c_mid[1],
        r_top=18.5, r_bot=8.6, r_left=11.4, r_right=11.4,
        hy=hy_c, waist_frac=0.22, rot_deg=0.0, edge_hy=1.05,
        left_tip_dz=-2.8, right_tip_dz=-2.8,
    )
    star_l = make_concave_faceted_star(
        cx=c_l[0], cz=c_l[1],
        r_top=8.8, r_bot=8.4, r_left=8.8, r_right=9.8,
        hy=hy_s, waist_frac=0.22, rot_deg=+13.5, edge_hy=1.00,
    )
    star_r = make_concave_faceted_star(
        cx=c_r[0], cz=c_r[1],
        r_top=8.8, r_bot=8.4, r_left=9.8, r_right=8.8,
        hy=hy_s, waist_frac=0.22, rot_deg=-13.5, edge_hy=1.00,
    )
    parts.extend([star_mid, star_l, star_r])

    # Seamless collinear concave faceted side-point ties fusing Left <-> Center <-> Right!
    # Minimum vertical waist height = 2 * 1.85 = 3.70 mm x ~5.1 mm thick -> ~15 mm^2 solid, razor-sleek!
    tie_lc = make_concave_star_tie(
        p_a=c_l, p_b=c_mid,
        w_a=3.1, w_mid=1.85, w_b=3.8,
        hy_a=hy_s * 0.92, hy_mid=3.15, hy_b=hy_c * 0.92,
        arch_lift=0.0,
    )
    tie_cr = make_concave_star_tie(
        p_a=c_mid, p_b=c_r,
        w_a=3.8, w_mid=1.85, w_b=3.1,
        hy_a=hy_c * 0.92, hy_mid=3.15, hy_b=hy_s * 0.92,
        arch_lift=0.0,
    )
    parts.extend([tie_lc, tie_cr])

    # Seamless concave-flared bottom ray on CENTER star ONLY -> blends directly into arch peak!
    # Sleek concave waist (2 * 2.15 = 4.30 mm) flaring smoothly to 2 * 4.45 = 8.90 mm right at arch crest!
    root_mid = make_flared_star_root(
        p_star_center=c_mid,
        p_arch_touch=(+0.5, 196.4),
        p_embed_end=(+0.5, 187.0),
        w_center=3.6, w_waist=2.15, w_flare=4.45,
        hy_center=hy_c * 0.94, hy_waist=3.35, hy_flare=3.70,
    )
    parts.append(root_mid)

    # --------------------------------------------------------------------------
    # 2. UPPER-RIGHT TWIN LINKED 4-POINT STARS (Champagne Rose-Gold Jewel Truss!)
    #    - Two sharp concave 4-point faceted stars fused collinearly side-point-to-side-point.
    #    - BOTH stars' own bottom points sweep & flare seamlessly straight down into the
    #      upper-right wing arch (`(46.2, 185.0)` and `(59.2, 175.0)`) — closed structural truss!
    # --------------------------------------------------------------------------
    hy_sb = max(4.3, float(cfg.star_hy) * 0.94)
    hy_ss = max(3.8, hy_sb * 0.88)

    c_sb = (52.6, 196.8)   # Upper-left larger star (vector to c_ss = (+14.6, -12.4) -> -40.3 deg!)
    c_ss = (67.2, 184.4)   # Lower-right smaller star (collinear side-point kiss!)

    star_big = make_concave_faceted_star(
        cx=c_sb[0], cz=c_sb[1],
        r_top=14.0, r_bot=9.6, r_left=11.4, r_right=10.8,
        hy=hy_sb, waist_frac=0.20, rot_deg=-35.0, edge_hy=1.00,
    )
    star_sml = make_concave_faceted_star(
        cx=c_ss[0], cz=c_ss[1],
        r_top=11.0, r_bot=9.2, r_left=10.0, r_right=10.0,
        hy=hy_ss, waist_frac=0.20, rot_deg=-41.0, edge_hy=0.95,
    )
    parts.extend([star_big, star_sml])

    # Straight collinear concave faceted side-point tie (arch_lift=0 -> pure star-point kiss!)
    tie_twin = make_concave_star_tie(
        p_a=c_sb, p_b=c_ss,
        w_a=3.3, w_mid=1.78, w_b=2.9,
        hy_a=hy_sb * 0.92, hy_mid=3.05, hy_b=hy_ss * 0.92,
        arch_lift=0.0,
    )
    parts.append(tie_twin)

    # Graceful concave-flared bottom rays on BOTH stars -> blend directly into upper-right arch!
    root_sb = make_flared_star_root(
        p_star_center=c_sb,
        p_arch_touch=(46.2, 185.0),
        p_embed_end=(43.2, 180.0),
        w_center=3.3, w_waist=1.92, w_flare=3.35,
        hy_center=hy_sb * 0.94, hy_waist=3.15, hy_flare=3.55,
    )
    root_ss = make_flared_star_root(
        p_star_center=c_ss,
        p_arch_touch=(59.2, 175.0),
        p_embed_end=(55.8, 170.2),
        w_center=2.9, w_waist=1.82, w_flare=3.10,
        hy_center=hy_ss * 0.94, hy_waist=2.95, hy_flare=3.30,
    )
    parts.extend([root_sb, root_ss])

    return batch_union(parts)


# ==============================================================================
# Horizontal Rear/Flank Orbital Halo Ring (R02 — Higher Crisp Flank Loops!)
# ==============================================================================
def build_horizontal_orbital_halo(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    dz_f = float(cfg.halo_z_flank_shift)
    # R03 FIX: Lowered upper flank loops slightly (dz_f=-3.8) to lock both 9:00 & 3:00 orbital voids!
    halo_ctrl = [
        (-67.0,  3.5, 102.5),
        (-92.0,  8.5, 104.5),
        (-108.5, 16.5, 119.5 + 0.35 * dz_f),
        (-94.0, 32.0, 136.5 + dz_f),
        (-66.0, 45.5, 141.5 + 0.6 * dz_f),
        (  0.0, cfg.halo_y_rear_max, 144.5 + 0.5 * dz_f),
        (+64.0, 45.5, 140.5 + 0.6 * dz_f),
        (+92.5, 32.0, 135.0 + dz_f),
        (+105.5, 16.5, 118.0 + 0.35 * dz_f),
        (+90.0,  8.5, 103.5),
        (+67.0,  3.5, 101.5),
    ]
    pts = sample_cubic_spline_3d(halo_ctrl, 144)
    parts.append(sweep_tube_3d(pts, r_b=cfg.halo_tube_rx, r_n=cfg.halo_tube_rz, diamond=True))

    if cfg.include_rear_diamond_clasps:
        for (cx, cz, rot_z, sx) in [(-42.5, 150.5, 38.0, -1.0), (+46.5, 144.5, -40.0, +1.0)]:
            outer_sq = mf.Manifold.cube([12.4, 4.0, 12.4], True)
            inner_sq = mf.Manifold.cube([6.6, 5.8, 6.6], True)
            clasp = (outer_sq - inner_sq).rotate([0.0, rot_z, 0.0]).translate([cx, 8.5, cz])
            clasp2 = (mf.Manifold.cube([9.0, 3.8, 9.0], True) - mf.Manifold.cube([4.4, 5.8, 4.4], True)).rotate([0.0, rot_z, 0.0]).translate([cx + sx * 6.0, 8.0, cz + 4.2])
            parts.extend([clasp, clasp2])

    return batch_union(parts)


# ==============================================================================
# Bottom Diamond + Smooth Beveled Crescent Moon Pendant & Flanking Star Charms
# ==============================================================================
def build_bottom_pendant_and_charms(cfg: NocturneConfig) -> mf.Manifold:
    parts: List[mf.Manifold] = []

    def make_link_ring(cx: float, cz: float, r_maj: float, r_tube: float, rot_z_deg: float = 0.0) -> mf.Manifold:
        n_t = 28
        th = np.linspace(0.0, 2.0 * math.pi, n_t, endpoint=False)
        pts = np.column_stack([r_maj * np.cos(th), np.zeros(n_t), r_maj * np.sin(th)])
        ring = sweep_tube_3d(pts, r_b=r_tube, r_n=r_tube, n_seg=12, closed=True)
        if abs(rot_z_deg) > 1e-4:
            ring = ring.rotate([0.0, 0.0, rot_z_deg])
        return ring.translate([cx, 0.0, cz])

    px = -0.8
    # Con-proof reinforced chain links & internal core spine (r=2.05 -> >= 4.1 mm thick total, >= 2.05 mm per Y=0 half!)
    parts.append(make_link_ring(px, 40.5, r_maj=2.9, r_tube=1.85, rot_z_deg=0.0))
    parts.append(make_link_ring(px, 36.8, r_maj=2.8, r_tube=1.85, rot_z_deg=90.0))
    parts.append(make_link_ring(px, 33.4, r_maj=2.7, r_tube=1.80, rot_z_deg=0.0))
    parts.append(mf.Manifold.cylinder(12.5, 2.05, 2.05, 20).translate([px, 0.0, 31.0]))

    # Elongated Faceted Diamond Drop
    parts.append(make_faceted_diamond(px, 26.8, rx=4.9, rz=7.6, hy=cfg.pendant_hy + 0.4))

    parts.append(make_link_ring(px, 18.8, r_maj=2.7, r_tube=1.85, rot_z_deg=90.0))
    parts.append(mf.Manifold.cylinder(6.0, 2.05, 2.05, 20).translate([px, 0.0, 15.2]))

    # Smooth continuous-bevel Sculpted Crescent Moon Pendant (replaces stepped extrude with true lofted crescent!)
    r_o = float(cfg.moon_outer_r)
    r_i = float(cfg.moon_inner_r)
    # Sweep two circular rails around the crescent from upper-right horn (-12 deg) around bottom to upper-left horn (192 deg)
    # Wait: closed circular ring with offset inner cutout -> smooth two-rail loop!
    n_m = 72
    th = np.linspace(0.0, 2.0 * math.pi, n_m, endpoint=False)
    # Outer circle centered at (px, r_o), inner hole centered at (px, r_o + 2.4)
    # Build two overlapping smooth arcs so zero seam self-intersection!
    def build_smooth_crescent_moon() -> mf.Manifold:
        ang_full = np.linspace(-0.5 * math.pi, 1.5 * math.pi, n_m + 1)
        out_xz = np.column_stack([px + r_o * np.cos(ang_full), r_o + r_o * np.sin(ang_full)])
        in_xz = np.column_stack([px + r_i * np.cos(ang_full), (r_o + 2.55) + r_i * np.sin(ang_full)])
        # Clamp inner rail slightly inside outer rail at top horns so thickness >= 1.7 mm at top bridge!
        vec = out_xz - in_xz
        dist = np.hypot(vec[:, 0], vec[:, 1])
        too_thin = dist < 1.85
        if np.any(too_thin):
            in_xz[too_thin] = out_xz[too_thin] - (1.85 / np.maximum(dist[too_thin], 1e-6))[:, None] * vec[too_thin]
        hy_m = 2.4 + 1.5 * (0.5 * (1.0 - np.sin(ang_full)))  # Plumper 3.9 mm jewel belly at bottom, sleek 2.4 mm horns!
        h = n_m // 2
        m1 = sweep_two_rail_cad(in_xz[:h + 4], out_xz[:h + 4], hy_m[:h + 4], profile_type="gothic_filigree", ridge_pos=0.50, edge_hy_a=0.95, edge_hy_b=0.95, nv=20)
        m2 = sweep_two_rail_cad(in_xz[h - 3:], out_xz[h - 3:], hy_m[h - 3:], profile_type="gothic_filigree", ridge_pos=0.50, edge_hy_a=0.95, edge_hy_b=0.95, nv=20)
        return batch_union([m1, m2])

    parts.append(build_smooth_crescent_moon())

    # 2 Flanking Hanging 4-Point Diamond Star Charms (con-proof r=2.05 stem -> 4.1 mm thick total, >= 2.05 mm/half!)
    wf_flank = 0.25 if cfg.sharp_crown_and_stars else 0.34
    for (fx, fz_star, fz_root) in [(-34.5, 51.0, 64.0), (+32.5, 45.0, 58.0)]:
        parts.append(make_link_ring(fx, fz_root - 2.0, r_maj=2.5, r_tube=1.75, rot_z_deg=0.0))
        parts.append(mf.Manifold.cylinder(fz_root - fz_star + 1.0, 2.05, 2.05, 20).translate([fx, 0.0, fz_star + 1.5]))
        parts.append(make_faceted_4pt_star(fx, fz_star, rx=5.0, rz=8.6, hy=cfg.flank_star_hy + 0.5, waist_frac=wf_flank))

    return batch_union(parts)


def build_hidden_spindle_bridge(cfg: NocturneConfig) -> mf.Manifold:
    return mf.Manifold.cylinder(32.0, 4.0, 4.0, 36).translate([cfg.orb_cx, 0.0, 56.0])


# ==============================================================================
# Full Assembled Master Builder (Returns Both Unified Master & Color Parts Map)
# ==============================================================================
def build_nocturne_components(cfg: NocturneConfig) -> Dict[str, mf.Manifold]:
    t0 = time.perf_counter()
    print(f"[{cfg.round_id}] Building pure CubicSpline CAD components (v{cfg.arch_version})...")
    comps = {
        "orb": build_starry_moon_orb(cfg),
        "crescent": build_inner_crescent_frame(cfg),
        "filigree": build_gothic_filigree_trim(cfg),
        "left_wings_bow": build_left_wings_and_bow(cfg),
        "right_wing_ribbon": build_right_wing_and_ribbon(cfg),
        "blossoms": build_blossom_cluster(cfg),
        "crown_stars": build_top_crown_and_stars(cfg),
        "pendant_charms": build_bottom_pendant_and_charms(cfg),
        "spindle_bridge": build_hidden_spindle_bridge(cfg),
    }

    # Verify exact 360-degree spin clearance between rotating Orb and ALL static frame components!
    orb = comps["orb"]
    frame_only = batch_union([v for k, v in comps.items() if k not in ("orb", "spindle_bridge")])
    clash_vol = float((orb ^ frame_only).volume())
    print(f"  -> Static orb-to-frame clash volume: {clash_vol:.4f} mm^3")
    if clash_vol > 0.001:
        orb_clear = mf.Manifold.sphere(cfg.orb_radius + 1.8, 72).translate([cfg.orb_cx, 0.0, cfg.orb_cz])
        for k in ("crescent", "filigree", "blossoms", "left_wings_bow", "right_wing_ribbon"):
            trimmed = comps[k] - orb_clear
            # Drop any tiny detached micro-splinters (< 1.5 mm^3) sliced off by orb clearance trim!
            dec = trimmed.decompose()
            if len(dec) > 1:
                kept = [d for d in dec if d.volume() > 5.0]
                if kept:
                    trimmed = batch_union(kept)
            comps[k] = trimmed
        frame_after = batch_union([v for k, v in comps.items() if k not in ("orb", "spindle_bridge")])
        print(f"  -> Post-clearance trim orb-to-frame clash: {float((orb ^ frame_after).volume()):.5f} mm^3")

    dt = time.perf_counter() - t0
    print(f"  -> Components built in {dt:.1f}s")
    return comps


def assemble_master_manifold(cfg: NocturneConfig) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Tuple[float, float]]:
    comps = build_nocturne_components(cfg)
    master = batch_union(list(comps.values()))
    bb = master.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    dz = -bb[2]
    master = master.translate([-cx, 0.0, dz])
    bb2 = master.bounding_box()
    print(
        f"[{cfg.round_id}] Master bbox: X=[{bb2[0]:.2f}, {bb2[3]:.2f}] ({bb2[3]-bb2[0]:.2f} mm), "
        f"Y=[{bb2[1]:.2f}, {bb2[4]:.2f}] ({bb2[4]-bb2[1]:.2f} mm), "
        f"Z=[{bb2[2]:.2f}, {bb2[5]:.2f}] ({bb2[5]-bb2[2]:.2f} mm), "
        f"islands={len(master.decompose())}"
    )
    return master, comps, (cx, dz)


def config_for_round(round_id: str) -> NocturneConfig:
    rid = round_id.upper()
    if rid == "R03":
        # Reverted experimental round preserved strictly for reproducibility
        return NocturneConfig(
            round_id=rid,
            arch_version=3,
            orb_groove_depth=0.56,
            orb_groove_half_w=0.50,
            orb_star_depth=0.72,
            orb_sphere_segs=160,
            hairline_orb_mode=True,
            sharp_crown_and_stars=True,
            halo_z_flank_shift=-4.0,
            winglet_notch_fill=True,
            feather_diamond_depth_mm=1.05,
            halo_tube_rx=2.05,
            halo_tube_rz=2.25,
        )
    # Official AutoLab Champion default: R02 (Unanimous Pro 8.2-8.3 / Flash 8.3)
    return NocturneConfig(round_id=rid, arch_version=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build & evaluate Nocturne's Curtain Call AutoLab rounds.")
    parser.add_argument("round_id", default="R02", nargs="?")
    parser.add_argument("--eval", action="store_true")
    parser.add_argument("--samples", type=int, default=36)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    cfg = config_for_round(args.round_id)
    sess = get_session()
    rdir = sess.round_dir(cfg.round_id)
    stl_path = rdir / f"Nocturnes_Curtain_Call_{cfg.round_id}.stl"

    master, _, _ = assemble_master_manifold(cfg)
    export_binary_stl_from_manifold(master, stl_path)
    (rdir / "config.json").write_text(json.dumps(cfg.to_dict(), indent=2), encoding="utf-8")
    print(f"[{cfg.round_id}] Exported STL: {stl_path}")

    if args.eval:
        metrics = sess.evaluate_round(
            round_id=cfg.round_id,
            stl_path=stl_path,
            render_samples=args.samples,
            allow_mirror_x=False,
        )
        print(json.dumps({
            "round_id": cfg.round_id,
            "qa_pass": metrics["qa"].get("is_closed_manifold") and metrics["qa"].get("islands") == 1 and metrics["qa"].get("surface_clean"),
            "triangles": metrics["qa"].get("triangles"),
            "islands": metrics["qa"].get("islands"),
            "cliff_area_pct": metrics.get("cliff_area_pct"),
            "silhouette_iou": metrics.get("silhouette_iou"),
            "outer_envelope_iou": metrics.get("outer_envelope_iou"),
            "void_match_score": metrics.get("void_match_score"),
            "composite_interior_score": metrics.get("composite_interior_score"),
            "mirrored_x": metrics.get("mirrored_x"),
            "bottleneck": metrics.get("bottleneck"),
            "ortho_clay": metrics.get("ortho_clay"),
            "audit_sheet": metrics.get("audit_sheet"),
            "diff_sil": metrics.get("diff_sil"),
            "diff_interior": metrics.get("diff_interior"),
        }, indent=2))
        if args.baseline:
            sess.record_baseline(
                round_id=cfg.round_id,
                metrics=metrics,
                technique="pure_cubicspline_parametric_cad_v2",
                hypothesis="R02 surgical precision upgrade",
            )


if __name__ == "__main__":
    main()
