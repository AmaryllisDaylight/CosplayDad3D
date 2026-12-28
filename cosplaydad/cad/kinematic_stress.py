#!/usr/bin/env python3
"""
Kinematic Travel-Envelope Sweeper & Anisotropic FDM Stress Solver (`kinematic_stress_lab.py`)
=============================================================================================
Sprint 02 (`sprint_02_kinematic_stress`) R&D engine for @CosplayDad3D.

Two tightly-integrated engines that operate on pure `manifold3d.Manifold` solids:

1. **Kinematic Travel-Envelope Sweeper** (`sweep_kinematic_envelope`)
   - Takes named sub-bodies + a joint motion function `pose(t)` (4x4 rigid matrices per body)
     sampled at `n_poses >= 21` values of `t in [0, 1]`.
   - Per pose & per declared pair: EXACT boolean interference volume (`(A ^ B).volume()`, must be
     `0.0 mm^3`) AND EXACT surface-to-surface minimum clearance via the manifold3d triangle BVH
     (`Manifold.min_gap`), cross-validated by a dense cKDTree surface-sample witness search that
     returns the worst-pose closest-point coordinates (world mm).
   - Compliant flexures (`FlexSpec`) are solved per pose: the minimum cantilever deflection
     `delta(t)` that keeps the follower at the design running clearance is found by bisection on
     the exact BVH gap, then converted to peak bending strain `eps = 1.5 t delta / L^2`.
   - Flags `FUSE_RISK (< 0.22 mm)`, `GOLDILOCKS (0.25 - 0.45 mm)`, `SLOP_RISK (> 0.65 mm)`.

2. **Anisotropic FDM Beam / Cantilever Cross-Section Stress Solver** (`solve_cantilever_stress`)
   - Slices any prop along its principal load axis every `2 mm` (exact `Manifold.slice`), computes
     exact Green's-theorem polygon area `A(s)`, centroid, `I_xx(s)`, `I_yy(s)`, `I_xy(s)` and the
     direction-swept minimum elastic section modulus `Z_min(s)`.
   - Distinguishes XY-filament fibres (~50 MPa PLA) from Z-layer interlayer tension/shear
     (~18 MPa) with a Tsai-Hill orientation interpolation driven by the angle between the load
     axis and the build plate.
   - Cosplay load model: tip/con-bump load (default 15 N) + dynamic self-weight gravity moment.
   - Returns the exact Safety-Factor profile `SF(s)`, the #1 weakest neck (with Z-layer flag) and
     ranked reinforcement suggestions (re-orientation, internal dowel bore, gusset scaling) that
     can be auto-applied (`apply_dowel_reinforcement`).

3. **Real Drive prop audits** (`audit_drive_stl`, `audit_drive_3mf`) — READ-ONLY: Drive files are
   copied into the sprint staging cache before any processing.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from scipy.spatial import cKDTree

ANALYZER_VERSION = "ks-lab-1.5"

# ----------------------------------------------------------------------------------------------
# Clearance bands (mm) — @CosplayDad3D P2S Goldilocks calibration
# ----------------------------------------------------------------------------------------------
FUSE_RISK_MM = 0.22
GOLDILOCKS_MM = (0.25, 0.45)
SLOP_RISK_MM = 0.65
COLLISION_TOL_MM3 = 1e-4

# ----------------------------------------------------------------------------------------------
# PLA anisotropic FDM material model
# ----------------------------------------------------------------------------------------------
PLA_XY_YIELD_MPA = 50.0       # along-filament (in-plane) tension/compression
PLA_Z_LAYER_MPA = 18.0        # interlayer tension across layer interfaces
PLA_Z_SHEAR_MPA = 18.0        # interlayer shear
PLA_DENSITY_G_MM3 = 1.24e-3
PLA_E_MPA = 3500.0
PLA_SAFE_STRAIN = 0.020       # < 2.0 % bending strain: no creep / no snap
G_ACCEL = 9.81


def classify_clearance(d_mm: float) -> str:
    """Classify a minimum clearance into FUSE_RISK / GOLDILOCKS / SLOP_RISK bands."""
    if d_mm is None or not math.isfinite(d_mm):
        return "UNKNOWN"
    if d_mm < 0.0:
        return "COLLISION"
    if d_mm < FUSE_RISK_MM:
        return "FUSE_RISK"
    if d_mm < GOLDILOCKS_MM[0]:
        return "TIGHT_MARGINAL"
    if d_mm <= GOLDILOCKS_MM[1]:
        return "GOLDILOCKS"
    if d_mm <= SLOP_RISK_MM:
        return "LOOSE_MARGINAL"
    return "SLOP_RISK"


# ==============================================================================================
# 0. Geometry helpers
# ==============================================================================================
def manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=v, faces=f, process=False)


def trimesh_to_manifold(tm: trimesh.Trimesh) -> mf.Manifold:
    v = np.ascontiguousarray(tm.vertices, dtype=np.float32)
    f = np.ascontiguousarray(tm.faces, dtype=np.uint32)
    mesh = mf.Mesh(vert_properties=v, tri_verts=f)
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError or m.is_empty():
        mesh2 = mf.Mesh(vert_properties=v, tri_verts=f)
        mesh2.merge()
        m = mf.Manifold(mesh2)
    return m


def mat_identity() -> np.ndarray:
    return np.eye(4, dtype=np.float64)


def mat_translate(dx: float, dy: float, dz: float) -> np.ndarray:
    M = np.eye(4, dtype=np.float64)
    M[:3, 3] = [dx, dy, dz]
    return M


def mat_rot(axis: Sequence[float], angle_deg: float, pivot: Sequence[float] = (0.0, 0.0, 0.0)) -> np.ndarray:
    """Right-handed rotation about `axis` through `pivot` (4x4)."""
    a = np.asarray(axis, dtype=np.float64)
    n = float(np.linalg.norm(a))
    if n < 1e-12 or abs(angle_deg) < 1e-12:
        return mat_identity()
    ux, uy, uz = a / n
    th = math.radians(angle_deg)
    c, s = math.cos(th), math.sin(th)
    C = 1.0 - c
    R = np.array([
        [c + ux * ux * C, ux * uy * C - uz * s, ux * uz * C + uy * s],
        [uy * ux * C + uz * s, c + uy * uy * C, uy * uz * C - ux * s],
        [uz * ux * C - uy * s, uz * uy * C + ux * s, c + uz * uz * C],
    ])
    p = np.asarray(pivot, dtype=np.float64)
    M = np.eye(4, dtype=np.float64)
    M[:3, :3] = R
    M[:3, 3] = p - R @ p
    return M


def apply_mat(m: mf.Manifold, T: Optional[np.ndarray]) -> mf.Manifold:
    if T is None:
        return m
    return m.transform(np.asarray(T[:3, :4], dtype=np.float64).tolist())


def transform_points(pts: np.ndarray, T: np.ndarray) -> np.ndarray:
    return pts @ T[:3, :3].T + T[:3, 3]


def topology_report(m: mf.Manifold, expected_bodies: int = 1) -> Dict[str, Any]:
    """Exact watertight `open/nonmanifold/bodies` report for a (possibly multi-body PIP) Manifold."""
    tm = manifold_to_trimesh(m)
    edges = tm.edges_sorted
    if len(edges):
        _, counts = np.unique(edges, axis=0, return_counts=True)
        open_e = int(np.sum(counts == 1))
        nm_e = int(np.sum(counts > 2))
    else:
        open_e = nm_e = 0
    n_bodies = len(m.decompose()) if not m.is_empty() else 0
    ok = (
        m.status() == mf.Error.NoError
        and not m.is_empty()
        and open_e == 0
        and nm_e == 0
        and n_bodies == int(expected_bodies)
    )
    return {
        "open_edges": open_e,
        "nonmanifold_edges": nm_e,
        "bodies": n_bodies,
        "expected_bodies": int(expected_bodies),
        "volume_mm3": round(float(m.volume()), 2) if not m.is_empty() else 0.0,
        "triangles": int(m.num_tri()),
        "watertight_pass": bool(ok),
        "signature": f"{open_e}/{nm_e}/{n_bodies}",
    }


# ==============================================================================================
# 1. KINEMATIC TRAVEL-ENVELOPE SWEEPER
# ==============================================================================================
class SurfaceSampler:
    """Dense surface samples + cKDTree in the body's LOCAL frame (built once, reused every pose)."""

    def __init__(self, m: mf.Manifold, spacing_mm: float = 0.22, max_samples: int = 160_000, seed: int = 7):
        tm = manifold_to_trimesh(m)
        area = float(tm.area)
        n = int(min(max_samples, max(3000, area / (spacing_mm ** 2))))
        try:
            pts, _ = trimesh.sample.sample_surface(tm, n, seed=seed)
        except TypeError:  # older trimesh
            pts, _ = trimesh.sample.sample_surface(tm, n)
        self.pts = np.vstack([np.asarray(pts, dtype=np.float64), np.asarray(tm.vertices, dtype=np.float64)])
        self.tree = cKDTree(self.pts)
        self.n = len(self.pts)


def kd_witness(
    sa: SurfaceSampler, sb: SurfaceSampler, TA: np.ndarray, TB: np.ndarray, radius: float = 3.0
) -> Tuple[float, Optional[List[float]], Optional[List[float]]]:
    """Approximate closest point pair (world coords) between two posed bodies via KD-tree samples."""
    T_ab = np.linalg.inv(TB) @ TA  # A local -> B local
    pa_in_b = transform_points(sa.pts, T_ab)
    lo = sb.pts.min(axis=0) - radius
    hi = sb.pts.max(axis=0) + radius
    mask = np.all((pa_in_b >= lo) & (pa_in_b <= hi), axis=1)
    if not np.any(mask):
        return float("inf"), None, None
    cand = pa_in_b[mask]
    d, idx = sb.tree.query(cand, k=1, distance_upper_bound=radius)
    if not np.any(np.isfinite(d)):
        return float("inf"), None, None
    k = int(np.argmin(d))
    pa_w = transform_points(cand[k:k + 1], TB)[0]
    pb_w = transform_points(sb.pts[int(idx[k]):int(idx[k]) + 1], TB)[0]
    return float(d[k]), [round(float(x), 3) for x in pa_w], [round(float(x), 3) for x in pb_w]


def exact_pair_state(
    ma: mf.Manifold, mb: mf.Manifold, TA: np.ndarray, TB: np.ndarray, search_mm: float = 4.0
) -> Tuple[float, float]:
    """Return `(interference_mm3, exact_min_gap_mm)` for two posed bodies (gap = -1 if colliding)."""
    pa = apply_mat(ma, TA)
    pb = apply_mat(mb, TB)
    inter = pa ^ pb
    vol = 0.0 if inter.is_empty() else abs(float(inter.volume()))
    if vol > COLLISION_TOL_MM3:
        return vol, -1.0
    gap = float(pa.min_gap(pb, float(search_mm)))
    return vol, gap


@dataclass
class FlexSpec:
    """A compliant cantilever flexure (finger / beam / prong) belonging to `parent`.

    The finger is a separate *analysis* sub-body (it is unioned into the parent for printing).
    Per pose its deflection angle `delta / length` about `axis_local` through `pivot_local`
    (both in the parent's local frame) is solved so that the follower clearance to `against`
    equals `target_clearance_mm`.
    """

    name: str
    parent: str
    against: str
    pivot_local: Tuple[float, float, float]
    axis_local: Tuple[float, float, float]
    length_mm: float
    thickness_mm: float
    target_clearance_mm: float = 0.30
    max_deflection_mm: float = 2.5
    label: str = ""


@dataclass
class KinematicModel:
    name: str
    bodies: Dict[str, mf.Manifold]
    pose_fn: Callable[[float], Dict[str, np.ndarray]]
    pairs: List[Tuple[str, str]]
    flex: List[FlexSpec] = field(default_factory=list)
    design_clearance_mm: float = 0.30
    notes: str = ""


def _flex_transform(spec: FlexSpec, T_parent: np.ndarray, delta_mm: float) -> np.ndarray:
    ang = math.degrees(delta_mm / max(spec.length_mm, 1e-6))
    return T_parent @ mat_rot(spec.axis_local, ang, spec.pivot_local)


def solve_flex_deflection(
    spec: FlexSpec,
    finger: mf.Manifold,
    against: mf.Manifold,
    T_parent: np.ndarray,
    T_against: np.ndarray,
    iters: int = 14,
) -> Tuple[float, float]:
    """Smallest deflection `delta` (mm) keeping `gap(finger, against) >= target`. Returns (delta, gap)."""
    tgt = float(spec.target_clearance_mm)
    tol = 0.012  # absorbs polygonal faceting of curved bores (r*(1-cos(pi/n)) ~ 0.002-0.007 mm)

    def gap_at(dl: float) -> float:
        _, g = exact_pair_state(finger, against, _flex_transform(spec, T_parent, dl), T_against, search_mm=tgt + 2.0)
        return g

    g0 = gap_at(0.0)
    if g0 >= tgt - tol:
        return 0.0, g0
    lo, hi = 0.0, float(spec.max_deflection_mm)
    g_hi = gap_at(hi)
    if g_hi < tgt - tol:
        return hi, g_hi  # flexure bottoms out -> reported as collision/fuse downstream
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if gap_at(mid) >= tgt - tol:
            hi = mid
        else:
            lo = mid
    return hi, gap_at(hi)


def flex_strain(length_mm: float, thickness_mm: float, delta_mm: float) -> float:
    """Peak surface bending strain of an end-loaded rectangular cantilever: eps = 1.5 t d / L^2."""
    return 1.5 * float(thickness_mm) * float(delta_mm) / max(float(length_mm) ** 2, 1e-9)


def sweep_kinematic_envelope(
    model: KinematicModel,
    n_poses: int = 21,
    with_witness: bool = True,
    heartbeat_fn: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Sweep `t in [0, 1]` over `n_poses` (>= 21) poses. For every declared pair compute exact boolean
    interference volume and exact BVH minimum clearance `d_min(t)`; solve compliant flexures; report
    the worst pose (with world-space closest-point coordinates) and FUSE/GOLDILOCKS/SLOP flags.
    """
    n_poses = max(21, int(n_poses))
    ts = np.linspace(0.0, 1.0, n_poses)
    bodies = model.bodies
    flex_by_name = {f.name: f for f in model.flex}
    samplers: Dict[str, SurfaceSampler] = {}
    if with_witness:
        for nm in {n for p in model.pairs for n in p}:
            samplers[nm] = SurfaceSampler(bodies[nm])

    pair_curves: Dict[str, List[float]] = {f"{a}|{b}": [] for a, b in model.pairs}
    pair_vols: Dict[str, List[float]] = {f"{a}|{b}": [] for a, b in model.pairs}
    flex_curves: Dict[str, List[float]] = {f.name: [] for f in model.flex}
    pose_transforms: List[Dict[str, np.ndarray]] = []
    total_collision = 0.0
    t0 = time.time()

    for k, t in enumerate(ts):
        T = dict(model.pose_fn(float(t)))
        for nm in bodies:
            T.setdefault(nm, mat_identity())
        # Solve flexures (finger rides on its parent's pose + solved deflection)
        for fs in model.flex:
            T_par = T.get(fs.parent, mat_identity())
            dl, _ = solve_flex_deflection(fs, bodies[fs.name], bodies[fs.against], T_par, T[fs.against])
            T[fs.name] = _flex_transform(fs, T_par, dl)
            flex_curves[fs.name].append(round(dl, 4))
        pose_transforms.append(T)
        for a, b in model.pairs:
            vol, gap = exact_pair_state(bodies[a], bodies[b], T[a], T[b], search_mm=6.0)
            key = f"{a}|{b}"
            pair_curves[key].append(round(gap, 4))
            pair_vols[key].append(round(vol, 6))
            total_collision += vol
        if heartbeat_fn and (k % 5 == 0):
            heartbeat_fn(f"{model.name}: pose {k + 1}/{n_poses} ({time.time() - t0:.1f}s)")

    pair_reports: List[Dict[str, Any]] = []
    for a, b in model.pairs:
        key = f"{a}|{b}"
        curve = pair_curves[key]
        vols = pair_vols[key]
        k_w = int(np.argmin(curve))
        d_w = float(curve[k_w])
        witness = {}
        if with_witness and a in samplers and b in samplers:
            T = pose_transforms[k_w]
            d_kd, pa_w, pb_w = kd_witness(samplers[a], samplers[b], T[a], T[b])
            witness = {"kd_sample_gap_mm": round(d_kd, 4), "point_a_mm": pa_w, "point_b_mm": pb_w}
        is_flex = a in flex_by_name or b in flex_by_name
        pair_reports.append({
            "pair": key,
            "flex_pair": bool(is_flex),
            "d_min_curve_mm": curve,
            "interference_curve_mm3": vols,
            "max_interference_mm3": round(float(max(vols)), 6),
            "d_min_mm": round(d_w, 4),
            "d_max_of_min_mm": round(float(max(curve)), 4),
            "worst_t": round(float(ts[k_w]), 4),
            "worst_pose_index": k_w,
            "band": classify_clearance(d_w),
            "fuse_risk_poses": [round(float(ts[i]), 3) for i, d in enumerate(curve) if 0.0 <= d < FUSE_RISK_MM],
            "slop_risk": bool(d_w > SLOP_RISK_MM),
            "witness": witness,
        })

    flex_reports: List[Dict[str, Any]] = []
    for fs in model.flex:
        dmax = float(max(flex_curves[fs.name])) if flex_curves[fs.name] else 0.0
        eps = flex_strain(fs.length_mm, fs.thickness_mm, dmax)
        flex_reports.append({
            "name": fs.name,
            "label": fs.label or fs.name,
            "deflection_curve_mm": flex_curves[fs.name],
            "max_deflection_mm": round(dmax, 4),
            "length_mm": fs.length_mm,
            "thickness_mm": fs.thickness_mm,
            "peak_strain_pct": round(100.0 * eps, 3),
            "strain_pass": bool(eps < PLA_SAFE_STRAIN),
            "bottomed_out": bool(dmax >= fs.max_deflection_mm - 1e-6),
            "peak_stress_mpa": round(eps * PLA_E_MPA, 2),
        })

    global_curve = [min(pair_curves[f"{a}|{b}"][i] for a, b in model.pairs) for i in range(n_poses)] if model.pairs else []
    collisions = sum(1 for p in pair_reports if p["max_interference_mm3"] > COLLISION_TOL_MM3)
    return {
        "model": model.name,
        "n_poses": n_poses,
        "t": [round(float(x), 4) for x in ts],
        "pairs": pair_reports,
        "flex": flex_reports,
        "global_d_min_curve_mm": global_curve,
        "global_d_min_mm": round(float(min(global_curve)), 4) if global_curve else None,
        "total_interference_mm3": round(total_collision, 6),
        "collision_free": bool(collisions == 0 and total_collision <= COLLISION_TOL_MM3 * n_poses),
        "elapsed_s": round(time.time() - t0, 2),
    }


# ==============================================================================================
# 2. ANISOTROPIC FDM CROSS-SECTION STRESS SOLVER
# ==============================================================================================
def polygon_section_properties(contours: Sequence[np.ndarray]) -> Dict[str, float]:
    """
    Exact Green's-theorem section properties for a set of oriented contours
    (outer CCW positive, holes CW negative — manifold3d / shapely-oriented convention).
    Returns area, centroid and centroidal second moments Ixx=∫y², Iyy=∫x², Ixy=∫xy.
    """
    A = Sx = Sy = Ixx = Iyy = Ixy = 0.0
    for c in contours:
        p = np.asarray(c, dtype=np.float64)
        if len(p) < 3:
            continue
        x, y = p[:, 0], p[:, 1]
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        cr = x * y1 - x1 * y
        A += 0.5 * cr.sum()
        Sx += ((x + x1) * cr).sum() / 6.0
        Sy += ((y + y1) * cr).sum() / 6.0
        Ixx += ((y * y + y * y1 + y1 * y1) * cr).sum() / 12.0
        Iyy += ((x * x + x * x1 + x1 * x1) * cr).sum() / 12.0
        Ixy += ((x * y1 + 2 * x * y + 2 * x1 * y1 + x1 * y) * cr).sum() / 24.0
    if abs(A) < 1e-9:
        return {"area": 0.0, "cx": 0.0, "cy": 0.0, "Ixx": 0.0, "Iyy": 0.0, "Ixy": 0.0}
    cx, cy = Sx / A, Sy / A
    return {
        "area": A,
        "cx": cx,
        "cy": cy,
        "Ixx": Ixx - A * cy * cy,
        "Iyy": Iyy - A * cx * cx,
        "Ixy": Ixy - A * cx * cy,
    }


def principal_moments(props: Dict[str, float]) -> Tuple[float, float, float]:
    """Principal second moments (I1 >= I2) and principal angle (rad) of a section."""
    Ixx, Iyy, Ixy = props["Ixx"], props["Iyy"], props["Ixy"]
    avg = 0.5 * (Ixx + Iyy)
    rad = math.sqrt((0.5 * (Ixx - Iyy)) ** 2 + Ixy ** 2)
    th = 0.5 * math.atan2(-2.0 * Ixy, Ixx - Iyy)
    return avg + rad, avg - rad, th


def section_modulus_min(props: Dict[str, float], contours: Sequence[np.ndarray], n_dirs: int = 72) -> Tuple[float, float, float]:
    """
    Worst-case (any lateral load direction) elastic section modulus via the generalized biaxial
    flexure formula in principal axes: for a moment of unit magnitude at angle `beta`,
    `sigma(p, q) = cos(beta) q / I1 - sin(beta) p / I2`, `Z(beta) = 1 / max|sigma|`.
    Returns (Z_min, Z_principal_weak, worst_moment_angle_deg).
    """
    pts = np.vstack([np.asarray(c, dtype=np.float64) for c in contours if len(c) >= 3])
    px = pts[:, 0] - props["cx"]
    py = pts[:, 1] - props["cy"]
    I1, I2, th = principal_moments(props)
    if I2 <= 1e-12:
        return 0.0, 0.0, 0.0
    c0, s0 = math.cos(th), math.sin(th)
    p = px * c0 + py * s0
    q = -px * s0 + py * c0
    # pair q with I1 = integral(q^2)
    Iq = props["Ixx"] * c0 * c0 + props["Iyy"] * s0 * s0 - 2 * props["Ixy"] * s0 * c0
    if abs(Iq - I1) > abs(Iq - I2):
        p, q = q, -p
    z_weak = min(I1 / max(float(np.abs(q).max()), 1e-12), I2 / max(float(np.abs(p).max()), 1e-12))
    best = (float("inf"), z_weak, 0.0)
    for k in range(n_dirs):
        b = math.pi * k / n_dirs
        smax = float(np.abs(math.cos(b) * q / I1 - math.sin(b) * p / I2).max())
        if smax <= 1e-15:
            continue
        Z = 1.0 / smax
        if Z < best[0]:
            best = (Z, z_weak, math.degrees(b))
    return best


def tsai_hill_allowable(phi_deg: float, x_xy: float = PLA_XY_YIELD_MPA, x_z: float = PLA_Z_LAYER_MPA,
                        s12: float = PLA_Z_SHEAR_MPA) -> float:
    """Allowable uniaxial stress for a load axis tilted `phi` above the build plate (0 = flat/XY fibres)."""
    p = math.radians(phi_deg)
    c2, s2 = math.cos(p) ** 2, math.sin(p) ** 2
    inv = c2 * c2 / x_xy ** 2 + (1.0 / s12 ** 2 - 1.0 / x_xy ** 2) * c2 * s2 + s2 * s2 / x_z ** 2
    return 1.0 / math.sqrt(max(inv, 1e-12))


def _rotation_to_z(axis: np.ndarray) -> np.ndarray:
    a = np.asarray(axis, dtype=np.float64)
    a = a / np.linalg.norm(a)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(a, z)
    s = float(np.linalg.norm(v))
    c = float(np.dot(a, z))
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * ((1 - c) / (s * s))


def principal_axis(m: mf.Manifold) -> np.ndarray:
    """Longest principal axis (PCA of surface vertices, area-weighted by triangle centroids)."""
    tm = manifold_to_trimesh(m)
    cen = tm.triangles_center
    w = tm.area_faces
    mu = (cen * w[:, None]).sum(0) / max(w.sum(), 1e-9)
    X = (cen - mu) * np.sqrt(w[:, None])
    _, _, vt = np.linalg.svd(X, full_matrices=False)
    ax = vt[0]
    # canonical sign: largest component positive
    if ax[int(np.argmax(np.abs(ax)))] < 0:
        ax = -ax
    return ax


@dataclass
class StressCase:
    """Cosplay cantilever load case for one printable member (in PRINT orientation, +Z = build up)."""

    name: str
    axis: Optional[Tuple[float, float, float]] = None  # None -> auto principal axis
    root: str = "auto"                                 # "min" | "max" | "auto" (bigger end = root)
    tip_load_n: float = 15.0                           # con-bump / swing load
    lever_mm: float = 0.0                              # extra lever arm beyond the load point
    tip_exclude_mm: float = 6.0                        # load applied this far back from the tip
    clamp_mm: float = 0.0                              # length from root that is clamped/held (excluded)
    auto_clamp: bool = False                           # clamp at the largest root-half section (guard / grip / base)
    gravity_g: float = 3.0                             # dynamic swing factor on self-weight
    infill_factor: float = 0.55                        # effective printed density vs solid
    build_up: Tuple[float, float, float] = (0.0, 0.0, 1.0)
    step_mm: float = 2.0
    target_sf: float = 2.5
    interlayer_shear_mpa: float = PLA_Z_SHEAR_MPA


def _slice_contours(m_rot: mf.Manifold, z: float) -> List[np.ndarray]:
    return [np.asarray(p, dtype=np.float64) for p in m_rot.slice(float(z)).to_polygons() if len(p) >= 3]


def solve_cantilever_stress(m: mf.Manifold, case: StressCase, phi_override_deg: Optional[float] = None) -> Dict[str, Any]:
    """
    Slice `m` every `case.step_mm` along its load axis and compute the exact anisotropic
    Safety-Factor profile `SF(s)` under tip load + dynamic self-weight; locate the weakest neck.
    """
    axis = np.asarray(case.axis, dtype=np.float64) if case.axis is not None else principal_axis(m)
    axis = axis / np.linalg.norm(axis)
    up = np.asarray(case.build_up, dtype=np.float64)
    up = up / np.linalg.norm(up)
    phi = math.degrees(math.asin(min(1.0, abs(float(np.dot(axis, up))))))
    if phi_override_deg is not None:
        phi = float(phi_override_deg)
    sig_allow = tsai_hill_allowable(phi)
    tau_allow = float(case.interlayer_shear_mpa)

    R = _rotation_to_z(axis)
    T = np.eye(4)
    T[:3, :3] = R
    m_rot = apply_mat(m, T)
    bb = m_rot.bounding_box()
    z0, z1 = float(bb[2]), float(bb[5])
    L = z1 - z0
    step = float(case.step_mm)
    zs = np.arange(z0 + 0.5 * step, z1 - 0.25 * step + 1e-9, step)
    secs: List[Dict[str, Any]] = []
    for z in zs:
        cs = _slice_contours(m_rot, z)
        if not cs:
            secs.append({"z": float(z), "area": 0.0})
            continue
        pr = polygon_section_properties(cs)
        if pr["area"] <= 1e-6:
            secs.append({"z": float(z), "area": 0.0})
            continue
        Zmin, Z_weak, na = section_modulus_min(pr, cs)
        secs.append({"z": float(z), "area": pr["area"], "cx": pr["cx"], "cy": pr["cy"], "Ixx": pr["Ixx"],
                     "Iyy": pr["Iyy"], "Ixy": pr["Ixy"], "Zmin": Zmin, "Z_weak_principal": Z_weak, "na_deg": na})

    areas = np.array([s["area"] for s in secs])
    n = len(secs)
    root = case.root
    if root == "auto":
        k20 = max(1, n // 5)
        root = "min" if areas[:k20].mean() >= areas[-k20:].mean() else "max"
    # u = distance from root end
    u = np.array([(s["z"] - z0) if root == "min" else (z1 - s["z"]) for s in secs])
    u_load = L - float(case.tip_exclude_mm)
    clamp_u = float(case.clamp_mm)
    if case.auto_clamp and n:
        root_half = [k for k in range(n) if u[k] <= 0.5 * L and areas[k] > 0]
        if root_half:
            clamp_u = max(clamp_u, float(u[max(root_half, key=lambda k: areas[k])]))
    w = PLA_DENSITY_G_MM3 * 1e-3 * case.infill_factor * areas * step * G_ACCEL * case.gravity_g  # N per slice
    F = float(case.tip_load_n)

    prof: List[Dict[str, Any]] = []
    for k, s in enumerate(secs):
        if s["area"] <= 1e-6 or u[k] < clamp_u or u[k] > u_load:
            continue
        beyond = u > u[k]
        M = F * (u_load - u[k] + case.lever_mm) + float((w[beyond] * (u[beyond] - u[k])).sum())
        V = F + float(w[beyond].sum())
        sigma = M / max(s["Zmin"], 1e-9)
        tau = 1.5 * V / s["area"]
        sf = 1.0 / math.sqrt((sigma / sig_allow) ** 2 + (tau / tau_allow) ** 2 + 1e-18)
        prof.append({
            "s_mm": round(float(u[k]), 2),
            "area_mm2": round(s["area"], 3),
            "Ixx_mm4": round(s["Ixx"], 2),
            "Iyy_mm4": round(s["Iyy"], 2),
            "Ixy_mm4": round(s["Ixy"], 2),
            "Zmin_mm3": round(s["Zmin"], 3),
            "M_Nmm": round(M, 2),
            "V_N": round(V, 3),
            "sigma_mpa": round(sigma, 3),
            "tau_mpa": round(tau, 3),
            "SF": round(sf, 3),
            "_z_rot": s["z"],
            "_cxy": (s["cx"], s["cy"]),
        })

    if not prof:
        return {"case": case.name, "ok": False, "error": "no valid sections", "min_sf": 0.0, "pass": False}
    kmin = int(np.argmin([p["SF"] for p in prof]))
    neck = prof[kmin]
    c_rot = np.array([neck["_cxy"][0], neck["_cxy"][1], neck["_z_rot"]])
    c_world = R.T @ c_rot
    z_layer_governed = phi >= 45.0
    mass_g = float((areas * step).sum() * PLA_DENSITY_G_MM3 * case.infill_factor)
    for p in prof:
        p.pop("_z_rot", None)
        p.pop("_cxy", None)
    return {
        "case": case.name,
        "ok": True,
        "axis": [round(float(x), 4) for x in axis],
        "root_end": root,
        "clamp_u_mm": round(clamp_u, 2),
        "length_mm": round(L, 2),
        "phi_deg_from_bed": round(phi, 2),
        "sigma_allow_mpa": round(sig_allow, 2),
        "tau_allow_mpa": round(tau_allow, 2),
        "governing_mode": "Z_LAYER_INTERLAYER" if z_layer_governed else "XY_FIBRE",
        "n_sections": len(prof),
        "est_mass_g": round(mass_g, 2),
        "min_sf": neck["SF"],
        "pass": bool(neck["SF"] >= case.target_sf),
        "target_sf": case.target_sf,
        "weakest_neck": {
            "s_mm": neck["s_mm"],
            "world_xyz_mm": [round(float(x), 3) for x in c_world],
            "area_mm2": neck["area_mm2"],
            "Zmin_mm3": neck["Zmin_mm3"],
            "sigma_mpa": neck["sigma_mpa"],
            "tau_mpa": neck["tau_mpa"],
            "SF": neck["SF"],
            "z_layer_neck": bool(z_layer_governed),
        },
        "profile": prof,
        "_R": R.tolist(),
        "_neck_z_rot": float(c_rot[2]),
        "_neck_c_rot": [float(c_rot[0]), float(c_rot[1])],
    }


def max_inscribed_radius(contours: Sequence[np.ndarray]) -> Tuple[float, Tuple[float, float]]:
    """Largest inscribed circle (radius, centre) of a slice — used to size internal dowel bores."""
    from shapely.geometry import Polygon
    from shapely.ops import polylabel, unary_union

    outers, holes = [], []
    for c in contours:
        p = np.asarray(c)
        a = 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
        (outers if a > 0 else holes).append(Polygon(p).buffer(0))
    if not outers:
        return 0.0, (0.0, 0.0)
    g = unary_union(outers)
    if holes:
        g = g.difference(unary_union(holes))
    best = (0.0, (0.0, 0.0))
    geoms = list(g.geoms) if hasattr(g, "geoms") else [g]
    for poly in geoms:
        if poly.is_empty or poly.area < 1e-6:
            continue
        pt = polylabel(poly, tolerance=0.02)
        r = float(poly.exterior.distance(pt))
        for h in poly.interiors:
            r = min(r, float(h.distance(pt)))
        if r > best[0]:
            best = (r, (float(pt.x), float(pt.y)))
    return best


STANDARD_DOWELS_MM = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
ROD_ALLOW_MPA = {"carbon_fiber_rod": 600.0, "steel_music_wire": 400.0, "brass_rod": 150.0}


def suggest_reinforcement(m: mf.Manifold, case: StressCase, res: Dict[str, Any], min_wall_mm: float = 1.2) -> Dict[str, Any]:
    """Rank reinforcement fixes for the weakest neck: re-orientation, internal dowel bore, gusset scaling."""
    if not res.get("ok"):
        return {"suggestions": []}
    sf0 = float(res["min_sf"])
    neck = res["weakest_neck"]
    out: List[Dict[str, Any]] = []
    # (a) re-orientation: lay the load axis flat on the bed (XY fibres)
    if res["phi_deg_from_bed"] > 20.0:
        flat = solve_cantilever_stress(m, case, phi_override_deg=0.0)
        out.append({
            "kind": "reorient_flat",
            "action": "Print with the load axis lying flat on the bed (XY filament fibres carry bending).",
            "new_min_sf": flat.get("min_sf"),
            "gain": round(float(flat.get("min_sf", 0.0)) / max(sf0, 1e-9), 3),
        })
    # (b) internal dowel bore at the neck
    R = np.asarray(res["_R"])
    T = np.eye(4)
    T[:3, :3] = R
    m_rot = apply_mat(m, T)
    cs = _slice_contours(m_rot, res["_neck_z_rot"])
    r_in, ctr = max_inscribed_radius(cs) if cs else (0.0, (0.0, 0.0))
    d_fit = [d for d in STANDARD_DOWELS_MM if d / 2.0 + min_wall_mm <= r_in]
    if d_fit:
        d = max(d_fit)
        M = neck["sigma_mpa"] * neck["Zmin_mm3"]
        z_rod = math.pi * d ** 3 / 32.0
        pla_cap = res["sigma_allow_mpa"] * max(neck["Zmin_mm3"] - z_rod, 0.0)
        rod_cap = ROD_ALLOW_MPA["carbon_fiber_rod"] * z_rod
        sf_new = (pla_cap + rod_cap) / max(M, 1e-9)
        out.append({
            "kind": "internal_dowel_bore",
            "action": f"Bore a {d + 0.3:.1f} mm channel along the load axis through the neck and glue in a {d:.0f} mm carbon-fibre rod.",
            "rod_d_mm": d,
            "bore_center_rot_xy": [round(ctr[0], 3), round(ctr[1], 3)],
            "inscribed_r_mm": round(r_in, 3),
            "new_min_sf_at_neck": round(sf_new, 3),
            "gain": round(sf_new / max(sf0, 1e-9), 3),
        })
    # (c) gusset / local thickening
    if sf0 < case.target_sf:
        k = case.target_sf / max(sf0, 1e-9)
        out.append({
            "kind": "gusset_thicken",
            "action": f"Add a gusset / thicken the neck so Z_min grows x{k:.2f} (thickness x{math.sqrt(k):.2f} in the weak bending direction).",
            "required_Z_factor": round(k, 3),
            "new_min_sf": case.target_sf,
            "gain": round(k, 3),
        })
    out.sort(key=lambda s: -float(s.get("gain", 0.0)))
    return {"baseline_sf": sf0, "suggestions": out, "best": out[0]["kind"] if out else None}


def apply_dowel_reinforcement(m: mf.Manifold, res: Dict[str, Any], rod_d_mm: float, span_mm: float = 50.0,
                              min_wall_mm: float = 1.2, bore_clear_mm: float = 0.3) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    AUTO-APPLY: cut an internal blind dowel channel (`rod_d + clearance`) along the load axis centred on
    the weakest neck, trimmed so every slice keeps `>= min_wall_mm` of PLA around the bore.
    """
    R = np.asarray(res["_R"])
    T = np.eye(4)
    T[:3, :3] = R
    m_rot = apply_mat(m, T)
    zc = float(res["_neck_z_rot"])
    cs0 = _slice_contours(m_rot, zc)
    r_in, (cx, cy) = max_inscribed_radius(cs0)
    rb = 0.5 * (rod_d_mm + bore_clear_mm)
    if rb + min_wall_mm > r_in:
        return m, {"applied": False, "reason": "neck too thin for dowel"}
    from shapely.geometry import Point, Polygon

    def ok_at(z: float) -> bool:
        cs = _slice_contours(m_rot, z)
        if not cs:
            return False
        inside = False
        for c in cs:
            pg = Polygon(c)
            a = pg.area if pg.exterior.is_ccw else -pg.area
            if pg.buffer(0).contains(Point(cx, cy)):
                d = pg.exterior.distance(Point(cx, cy))
                if a > 0:
                    inside = d >= rb + min_wall_mm
                else:
                    return False
        return inside

    lo = hi = zc
    while hi - zc < span_mm / 2 and ok_at(hi + 1.0):
        hi += 1.0
    while zc - lo < span_mm / 2 and ok_at(lo - 1.0):
        lo -= 1.0
    if hi - lo < 6.0:
        return m, {"applied": False, "reason": "insufficient bore span"}
    bore = mf.Manifold.cylinder(hi - lo, rb, rb, circular_segments=32).translate([cx, cy, lo])
    Tinv = np.eye(4)
    Tinv[:3, :3] = R.T
    out = m - apply_mat(bore, Tinv)
    return out, {"applied": True, "rod_d_mm": rod_d_mm, "bore_d_mm": round(2 * rb, 3), "span_mm": round(hi - lo, 1),
                 "removed_mm3": round(float(m.volume() - out.volume()), 2)}


def evaluate_with_rod(m_bored: mf.Manifold, case: StressCase, res_bored: Dict[str, Any], rod_d_mm: float,
                      span_rot: Tuple[float, float]) -> float:
    """Composite min-SF of a dowel-reinforced part (rod capacity added to sections inside the bore span)."""
    sf_min = float("inf")
    z_rod = math.pi * rod_d_mm ** 3 / 32.0
    for p in res_bored.get("profile", []):
        M = p["M_Nmm"]
        cap = res_bored["sigma_allow_mpa"] * p["Zmin_mm3"]
        if span_rot[0] <= p["s_mm"] <= span_rot[1]:
            cap += ROD_ALLOW_MPA["carbon_fiber_rod"] * z_rod
        sf_min = min(sf_min, cap / max(M, 1e-9))
    return sf_min


# ==============================================================================================
# 3. REAL DRIVE PROP AUDITS (READ-ONLY: always copy into staging first)
# ==============================================================================================
def _stage_copy(src: Path, cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    dst = cache_dir / src.name
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        shutil.copy2(src, dst)  # read-only on Drive: copy2 only READS the source
    return dst


def _cache_key(src: Path, tag: str) -> str:
    st = src.stat()
    return hashlib.sha1(f"{src.name}|{st.st_size}|{int(st.st_mtime)}|{tag}|{ANALYZER_VERSION}".encode()).hexdigest()[:16]


def static_clearance_audit(bodies: List[mf.Manifold], max_pairs: int = 400, near_mm: float = 2.0) -> Dict[str, Any]:
    """As-printed (t=0) pairwise interference + exact min-gap classification for multi-body PIP meshes."""
    res: List[Dict[str, Any]] = []
    bbs = [b.bounding_box() for b in bodies]
    pairs = []
    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            a, b = bbs[i], bbs[j]
            if (a[3] + near_mm < b[0] or b[3] + near_mm < a[0] or a[4] + near_mm < b[1] or b[4] + near_mm < a[1]
                    or a[5] + near_mm < b[2] or b[5] + near_mm < a[2]):
                continue
            pairs.append((i, j))
    for i, j in pairs[:max_pairs]:
        vol, gap = exact_pair_state(bodies[i], bodies[j], mat_identity(), mat_identity(), search_mm=near_mm)
        res.append({"a": i, "b": j, "interference_mm3": round(vol, 5), "d_min_mm": round(gap, 4),
                    "band": classify_clearance(gap) if gap < near_mm else "SEPARATE"})
    bands: Dict[str, int] = {}
    for r in res:
        bands[r["band"]] = bands.get(r["band"], 0) + 1
    return {"n_bodies": len(bodies), "near_pairs": len(pairs), "checked": len(res), "bands": bands,
            "collisions": sum(1 for r in res if r["interference_mm3"] > COLLISION_TOL_MM3), "pairs": res[:60]}


def infer_hinge_rom(ma: mf.Manifold, mb: mf.Manifold, near_mm: float = 0.8, max_deg: float = 180.0,
                    step_deg: float = 5.0) -> Dict[str, Any]:
    """
    Infer a PIP hinge axis between two near-touching bodies (PCA of the mutual near-contact point cloud)
    and sweep body B around it in both directions to measure the collision-free range of motion.
    """
    sa, sb = SurfaceSampler(ma, spacing_mm=0.35, max_samples=60000), SurfaceSampler(mb, spacing_mm=0.35, max_samples=60000)
    d, _ = sb.tree.query(sa.pts, k=1, distance_upper_bound=near_mm)
    near = sa.pts[np.isfinite(d)]
    if len(near) < 30:
        return {"ok": False, "reason": "no near-contact cloud"}
    mu = near.mean(0)
    _, sv, vt = np.linalg.svd(near - mu, full_matrices=False)
    ax = vt[0]
    lin = float(sv[0] / max(sv[1], 1e-9))
    # snap near-world-aligned axes (CAD PIP pins are almost always axis-aligned; PCA tilt noise ~1 deg)
    k_ax = int(np.argmax(np.abs(ax)))
    snapped = bool(abs(ax[k_ax]) >= math.cos(math.radians(3.0)))
    if snapped:
        ax = np.eye(3)[k_ax] * float(np.sign(ax[k_ax]))
    # R3: robust pivot = trimmed algebraic (Kasa) circle fit of the near-contact cloud projected onto
    # the plane perpendicular to the axis (the PIP pin/bore interface is a cylinder about the axis).
    e1 = np.cross(ax, [1.0, 0.0, 0.0])
    if np.linalg.norm(e1) < 0.3:
        e1 = np.cross(ax, [0.0, 1.0, 0.0])
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(ax, e1)
    P = np.stack([(near - mu) @ e1, (near - mu) @ e2], axis=1)
    keep = np.ones(len(P), dtype=bool)
    cxy, r_fit = np.zeros(2), 0.0
    for _ in range(4):
        Q = P[keep]
        A = np.column_stack([2 * Q[:, 0], 2 * Q[:, 1], np.ones(len(Q))])
        b = (Q ** 2).sum(1)
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        cxy = sol[:2]
        r_fit = float(math.sqrt(max(sol[2] + cxy @ cxy, 1e-12)))
        res = np.abs(np.linalg.norm(P - cxy, axis=1) - r_fit)
        thr = max(0.25, 2.5 * float(np.median(res[keep])))
        new_keep = res <= thr
        if new_keep.sum() < 20 or np.array_equal(new_keep, keep):
            break
        keep = new_keep
    pivot = mu + cxy[0] * e1 + cxy[1] * e2
    fit_rms = float(np.sqrt(np.mean((np.linalg.norm(P[keep] - cxy, axis=1) - r_fit) ** 2)))
    rom = {}
    for sgn in (+1, -1):
        ang = 0.0
        while ang + step_deg <= max_deg:
            T = mat_rot(ax, sgn * (ang + step_deg), pivot)
            inter = ma ^ apply_mat(mb, T)
            v = 0.0 if inter.is_empty() else float(inter.volume())
            if v > 0.5:
                break
            ang += step_deg
        rom["pos" if sgn > 0 else "neg"] = ang
    return {"ok": True, "axis": [round(float(x), 4) for x in ax], "pivot_mm": [round(float(x), 3) for x in pivot],
            "axis_snapped": snapped, "pin_fit_r_mm": round(r_fit, 3), "pin_fit_rms_mm": round(fit_rms, 4), "fit_inliers": int(keep.sum()),
            "axis_linearity": round(lin, 2), "rom_pos_deg": rom["pos"], "rom_neg_deg": rom["neg"],
            "total_rom_deg": rom["pos"] + rom["neg"], "near_points": int(len(near))}


def _strip_private(d: Any) -> Any:
    if isinstance(d, dict):
        return {k: _strip_private(v) for k, v in d.items() if not str(k).startswith("_")}
    if isinstance(d, list):
        return [_strip_private(x) for x in d]
    return d


def audit_drive_stl(src: Path, staging: Path, *, kind: str = "auto", stress: Optional[StressCase] = None,
                    auto_reinforce: bool = True, rom_pairs: int = 2) -> Dict[str, Any]:
    """Full kinematic-static + anisotropic stress audit of a READ-ONLY Drive STL (copied to staging)."""
    src = Path(src)
    cache_dir = staging / "drive_cache"
    key = _cache_key(src, f"stl|{kind}")
    cache_p = cache_dir / f"{src.stem}.{key}.json"
    if cache_p.exists():
        return json.loads(cache_p.read_text(encoding="utf-8"))
    t0 = time.time()
    local = _stage_copy(src, cache_dir)
    tm = trimesh.load(str(local), force="mesh")
    m = trimesh_to_manifold(tm)
    out: Dict[str, Any] = {"file": src.name, "kind": kind, "triangles": int(len(tm.faces)),
                           "manifold_ok": bool(m.status() == mf.Error.NoError and not m.is_empty())}
    bodies = sorted(m.decompose(), key=lambda b: -float(b.volume())) if out["manifold_ok"] else []
    out["topology"] = topology_report(m, expected_bodies=max(1, len(bodies))) if out["manifold_ok"] else {}
    out["bodies"] = len(bodies)
    if len(bodies) > 1:
        out["static_clearance"] = static_clearance_audit(bodies)
        roms = []
        near = [p for p in out["static_clearance"]["pairs"] if 0.0 <= p["d_min_mm"] < 1.0]
        near.sort(key=lambda p: p["d_min_mm"])
        for p in near[:rom_pairs]:
            r = infer_hinge_rom(bodies[p["a"]], bodies[p["b"]])
            r.update({"a": p["a"], "b": p["b"], "as_printed_gap_mm": p["d_min_mm"]})
            roms.append(r)
        out["hinge_rom"] = roms
    if bodies:
        main = bodies[0]
        case = stress or StressCase(name=f"{src.stem}_cantilever", auto_clamp=True)
        res = solve_cantilever_stress(main, case)
        out["stress"] = res
        if res.get("ok"):
            sug = suggest_reinforcement(main, case, res)
            out["reinforcement"] = sug
            if auto_reinforce and not res["pass"]:
                dow = [s for s in sug["suggestions"] if s["kind"] == "internal_dowel_bore"]
                if dow:
                    m2, info = apply_dowel_reinforcement(main, res, dow[0]["rod_d_mm"])
                    if info.get("applied"):
                        from cosplaydad.cad.stl_io import export_watertight_stl

                        rp = staging / "reinforced" / f"{src.stem}_DowelReinforced.stl"
                        export_watertight_stl(m2, rp, keep_largest_island=True)
                        info["stl"] = str(rp)
                    out["auto_reinforcement"] = info
    out["elapsed_s"] = round(time.time() - t0, 2)
    out["audit_ok"] = bool(out["manifold_ok"] and out.get("stress", {}).get("ok"))
    out = _strip_private(out)
    for k in ("stress",):
        if k in out and "profile" in out[k]:
            out[k]["profile"] = out[k]["profile"][:: max(1, len(out[k]["profile"]) // 60)]
    cache_p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def audit_drive_3mf(src: Path, staging: Path, *, slice_check: bool = True, slice_timeout: int = 900) -> Dict[str, Any]:
    """Per-object topology + stress + per-plate interference + REAL Bambu CLI slice of a staged .3mf copy."""
    from cosplaydad.cad.plate_audit import _parse_3mf_plates

    src = Path(src)
    cache_dir = staging / "drive_cache"
    key = _cache_key(src, f"3mf|{slice_check}")
    cache_p = cache_dir / f"{src.stem}.{key}.json"
    if cache_p.exists():
        return json.loads(cache_p.read_text(encoding="utf-8"))
    t0 = time.time()
    local = _stage_copy(src, cache_dir)
    _, plates = _parse_3mf_plates(local)
    objs_out: List[Dict[str, Any]] = []
    plate_out: List[Dict[str, Any]] = []
    for pl in plates:
        ms: List[mf.Manifold] = []
        for ob in pl["objects"]:
            tm = trimesh.Trimesh(vertices=ob["verts"], faces=ob["faces"], process=False)
            m = trimesh_to_manifold(tm)
            ok = m.status() == mf.Error.NoError and not m.is_empty()
            rec: Dict[str, Any] = {"plate": pl["plate_id"], "name": ob["name"], "manifold_ok": bool(ok),
                                   "triangles": int(len(ob["faces"]))}
            if ok:
                ms.append(m)
                rec["bodies"] = len(m.decompose())
                bb = m.bounding_box()
                ext = [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]
                rec["extent_mm"] = [round(float(x), 1) for x in ext]
                if max(ext) >= 40.0:
                    biggest = max(m.decompose(), key=lambda b: float(b.volume()))
                    r = solve_cantilever_stress(biggest, StressCase(name=ob["name"], auto_clamp=True))
                    rec["stress"] = {k: r.get(k) for k in ("min_sf", "pass", "phi_deg_from_bed", "governing_mode",
                                                           "weakest_neck", "length_mm", "root_end")}
            objs_out.append(rec)
        sc = static_clearance_audit(ms, near_mm=1.0) if len(ms) > 1 else {"collisions": 0, "checked": 0}
        plate_out.append({"plate": pl["plate_id"], "name": pl["name"], "objects": len(pl["objects"]),
                          "collisions": sc.get("collisions", 0), "near_pairs_checked": sc.get("checked", 0)})
    out: Dict[str, Any] = {"file": src.name, "plates": plate_out, "objects": objs_out}
    if slice_check:
        from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings

        sl_p = cache_dir / f"{src.stem}.slice.{_cache_key(src, 'slice')[:10]}.json"
        if sl_p.exists():
            sl = json.loads(sl_p.read_text(encoding="utf-8"))
        else:
            try:
                sl = audit_3mf_bambu_warnings(local, plate=0, timeout=slice_timeout, retries=1)
            except Exception as e:  # pragma: no cover - environment dependent
                sl = {"ok": False, "slicer_error": True, "warnings": [{"warning_message": f"EXC: {e}"}]}
            if not sl.get("slicer_error"):
                sl_p.write_text(json.dumps(sl), encoding="utf-8")
        out["bambu_slice"] = sl
    stressed = [o for o in objs_out if "stress" in o]
    out["n_objects"] = len(objs_out)
    out["n_stress_profiles"] = len(stressed)
    out["min_sf_any"] = min((o["stress"]["min_sf"] for o in stressed if o["stress"]["min_sf"] is not None), default=None)
    out["audit_ok"] = bool(objs_out and all(o["manifold_ok"] for o in objs_out) and
                           (not slice_check or not out["bambu_slice"].get("slicer_error", False)))
    out["elapsed_s"] = round(time.time() - t0, 2)
    out = _strip_private(out)
    cache_p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


__all__ = [
    "ANALYZER_VERSION", "FUSE_RISK_MM", "GOLDILOCKS_MM", "SLOP_RISK_MM", "classify_clearance",
    "manifold_to_trimesh", "trimesh_to_manifold", "mat_identity", "mat_translate", "mat_rot", "apply_mat",
    "topology_report", "SurfaceSampler", "kd_witness", "exact_pair_state", "FlexSpec", "KinematicModel",
    "solve_flex_deflection", "flex_strain", "sweep_kinematic_envelope", "polygon_section_properties",
    "section_modulus_min", "tsai_hill_allowable", "principal_axis", "StressCase", "solve_cantilever_stress",
    "max_inscribed_radius", "suggest_reinforcement", "apply_dowel_reinforcement", "evaluate_with_rod",
    "static_clearance_audit", "infer_hinge_rom", "audit_drive_stl", "audit_drive_3mf",
]
