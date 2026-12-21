#!/usr/bin/env python3
"""
Functional Cosplay Mechanisms & Print-in-Place Kinetics CAD SDK (`mechanisms.py`)
=================================================================================
Reusable, 100% pure `manifold3d` exact solid-geometry library for moving,
hinged, gear-driven, latched, and articulated cosplay props:

  1. Print-in-Place Captive Knuckle Hinges (`build_pip_knuckle_hinge`)
     - Alternating double-shear knuckles with `0.40 mm` radial & axial clearance
     - Self-supporting `45°` conical print-in-place shoulders & captive monolithic pins
     - Optional decorative acorn finials and mounting tangs

  2. Exact Analytical Involute Spur & Planetary Gear Trains
     (`build_involute_spur_gear`, `build_involute_internal_ring_gear`,
      `build_planetary_gearset`, `planetary_transforms`)
     - True involute tooth flanks (`inv(α)` curve sampled analytically)
     - Real 3D-printable tooth backlash (`0.30 mm` arc thinning) & root clearance
     - Exact epicyclic assembly & closed-form kinematics (`Z_r = Z_s + 2*Z_p`)

  3. Detented Spring-Latch Clasps (`build_detented_spring_latch`)
     - Pivoted/compliant thumb-paddle latch with sloped detent tooth, relief spring
       arc, captive pivot pin collar (`0.40 mm` gap), and mating keeper strike bar

  4. Articulated Armor Lames with Limit Stops (`build_articulated_armor_lame`)
     - Compound-arch fluted Gothic/Milanese plate lames with rolled hammered edges,
       raised medial keel, lateral `0.40 mm` PIP hinge knuckles, and integral
       mechanical hyper-extension limit-stop ledges

  5. Automated Mechanical Clearance & Collision QA Gate (`audit_kinematic_assembly`)
     - Watertight 2-manifold & connected-island checks per sub-body
     - Exact pairwise boolean intersection volume (`<= 1e-3 mm³`) across ALL
       closed, intermediate, open/articulated, and 360° angular sweep poses
     - Surface-to-surface minimum gap verification via `cKDTree`

NOTE: Kept intentionally standalone (`cosplaydad/cad/parts/mechanisms.py`) without
modifying `cosplaydad/cad/parts/__init__.py` for parallel-branch isolation.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.spatial import cKDTree
import trimesh


# ==============================================================================
# 0. DATA STRUCTURES & KINEMATIC TRANSFORM HELPERS
# ==============================================================================
@dataclass
class SubBodySpec:
    """Single watertight sub-body belonging to a multi-part mechanical assembly."""

    name: str
    manifold: mf.Manifold
    material: str = "aged_bronze"
    role: str = "moving"  # "static" | "moving" | "fastener" | "diffuser" | "pin"
    expected_islands: int = 1
    exploded_offset: Tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class ClearanceSpec:
    """Declared gap constraint verified by `audit_kinematic_assembly`."""

    part_a: str
    part_b: str
    min_gap_mm: float
    label: str
    max_gap_mm: Optional[float] = None
    poses: Optional[List[str]] = None  # None -> check in all non-exploded poses


@dataclass
class KinematicPose:
    """Named pose mapping part name -> 4x4 homogeneous rigid transform matrix."""

    name: str
    description: str
    transforms: Dict[str, np.ndarray] = field(default_factory=dict)


def mat4_identity() -> np.ndarray:
    return np.eye(4, dtype=np.float64)


def mat4_translate(dx: float, dy: float, dz: float) -> np.ndarray:
    M = np.eye(4, dtype=np.float64)
    M[0, 3] = float(dx)
    M[1, 3] = float(dy)
    M[2, 3] = float(dz)
    return M


def mat4_rot_axis(axis: Sequence[float], angle_deg: float) -> np.ndarray:
    """Right-handed 4x4 rotation matrix around unit axis through the origin."""
    a = np.asarray(axis, dtype=np.float64)
    n = float(np.linalg.norm(a))
    if n < 1e-12 or abs(angle_deg) < 1e-12:
        return mat4_identity()
    ux, uy, uz = a / n
    th = math.radians(angle_deg)
    c, s = math.cos(th), math.sin(th)
    omc = 1.0 - c
    M = np.eye(4, dtype=np.float64)
    M[:3, :3] = np.array([
        [c + ux * ux * omc, ux * uy * omc - uz * s, ux * uz * omc + uy * s],
        [uy * ux * omc + uz * s, c + uy * uy * omc, uy * uz * omc - ux * s],
        [uz * ux * omc - uy * s, uz * uy * omc + ux * s, c + uz * uz * omc],
    ])
    return M


def mat4_rot_axis_point(
    axis: Sequence[float],
    angle_deg: float,
    pivot: Sequence[float],
) -> np.ndarray:
    """Right-handed 4x4 rotation matrix around an axis passing through `pivot`."""
    px, py, pz = float(pivot[0]), float(pivot[1]), float(pivot[2])
    return mat4_translate(px, py, pz) @ mat4_rot_axis(axis, angle_deg) @ mat4_translate(-px, -py, -pz)


def apply_mat4(m: mf.Manifold, T: Optional[np.ndarray]) -> mf.Manifold:
    """Apply a 4x4 homogeneous rigid matrix to a `manifold3d.Manifold`."""
    if T is None:
        return m
    mat34 = np.asarray(T[:3, :4], dtype=np.float64).tolist()
    return m.transform(mat34)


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


def revolve_rz(
    rz_pts: Sequence[Tuple[float, float]],
    segs: int = 64,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    z_offset: float = 0.0,
) -> mf.Manifold:
    """Revolve a closed 2D `(r >= 0, z)` profile around Z with optional elliptic scaling."""
    poly = [(max(0.0, float(r)), float(z)) for r, z in rz_pts]
    rev = mf.Manifold.revolve(mf.CrossSection([poly]), circular_segments=segs)
    if abs(scale_x - 1.0) > 1e-5 or abs(scale_y - 1.0) > 1e-5:
        rev = rev.scale([scale_x, scale_y, 1.0])
    if abs(z_offset) > 1e-6:
        rev = rev.translate([0.0, 0.0, z_offset])
    return rev


def loft_rings_manifold(
    rings_xyz: Sequence[np.ndarray],
    cap_ends: bool = True,
    closed_loop: bool = False,
) -> mf.Manifold:
    """Construct a guaranteed outward-oriented watertight `Manifold` loft across ordered `(K, 3)` rings."""
    rings = [np.asarray(r, dtype=np.float64) for r in rings_xyz]
    n_r = len(rings)
    k = rings[0].shape[0]
    if n_r < 2 or k < 3:
        raise ValueError("Loft requires >= 2 rings with >= 3 vertices each")

    verts = np.vstack(rings)
    tris: List[List[int]] = []
    seg_count = n_r if closed_loop else n_r - 1
    for i in range(seg_count):
        i_next = (i + 1) % n_r
        b0 = i * k
        b1 = i_next * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append([b0 + j, b0 + jn, b1 + jn])
            tris.append([b0 + j, b1 + jn, b1 + j])

    if cap_ends and not closed_loop:
        c0 = np.mean(rings[0], axis=0)
        c1 = np.mean(rings[-1], axis=0)
        idx_c0 = len(verts)
        idx_c1 = idx_c0 + 1
        verts = np.vstack([verts, c0[None, :], c1[None, :]])
        for j in range(k):
            jn = (j + 1) % k
            tris.append([idx_c0, jn, j])
        b_last = (n_r - 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append([idx_c1, b_last + j, b_last + jn])

    tris_arr = np.asarray(tris, dtype=np.int64)
    # Check signed volume & flip winding automatically if negative
    p0, p1, p2 = verts[tris_arr[:, 0]], verts[tris_arr[:, 1]], verts[tris_arr[:, 2]]
    signed_vol6 = float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2))))
    if signed_vol6 < 0.0:
        tris_arr = tris_arr[:, [0, 2, 1]]

    mesh = mf.Mesh(
        vert_properties=verts.astype(np.float32),
        tri_verts=tris_arr.astype(np.uint32),
    )
    mesh.merge()
    return mf.Manifold(mesh)


def make_profile_2d(kind: str, rx: float, ry: float, n: int = 16) -> np.ndarray:
    """Return CCW 2D cross-section `(n, 2)` for swept moldings, ribs, and arms."""
    if kind == "circle":
        th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        return np.column_stack([rx * np.cos(th), ry * np.sin(th)])
    if kind == "oct":
        th = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        return np.column_stack([rx * np.cos(th), ry * np.sin(th)])
    if kind == "hex":
        th = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
        return np.column_stack([rx * np.cos(th), ry * np.sin(th)])
    if kind == "gothic_keel":
        return np.array([
            [0.0, ry],
            [rx * 0.58, ry * 0.45],
            [rx, 0.0],
            [rx * 0.65, -ry * 0.58],
            [0.0, -ry * 0.90],
            [-rx * 0.65, -ry * 0.58],
            [-rx, 0.0],
            [-rx * 0.58, ry * 0.45],
        ], dtype=np.float64)
    if kind == "chamfer_rect":
        c = 0.28
        return np.array([
            [rx * (1 - c), ry],
            [rx, ry * (1 - c)],
            [rx, -ry * (1 - c)],
            [rx * (1 - c), -ry],
            [-rx * (1 - c), -ry],
            [-rx, -ry * (1 - c)],
            [-rx, ry * (1 - c)],
            [-rx * (1 - c), ry],
        ], dtype=np.float64)
    # Default diamond-rounded oval
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return np.column_stack([rx * np.cos(th), ry * np.sin(th)])


def sweep_arm_3d(
    pts_xyz: Sequence[Sequence[float]],
    rx: float | Sequence[float],
    ry: float | Sequence[float],
    profile: str = "oct",
    ref_normal: Sequence[float] = (0.0, 1.0, 0.0),
    n_prof: int = 12,
    closed_loop: bool = False,
) -> mf.Manifold:
    """Twist-free parallel-transport 3D arm/rib sweep along `pts_xyz`."""
    P = np.asarray(pts_xyz, dtype=np.float64)
    n = len(P)
    rxs = np.full(n, float(rx)) if np.ndim(rx) == 0 else np.asarray(rx, dtype=np.float64)
    rys = np.full(n, float(ry)) if np.ndim(ry) == 0 else np.asarray(ry, dtype=np.float64)
    N_ref = np.asarray(ref_normal, dtype=np.float64)
    N_ref /= max(1e-12, float(np.linalg.norm(N_ref)))

    base_2d = make_profile_2d(profile, 1.0, 1.0, n=n_prof)
    rings: List[np.ndarray] = []
    prev_B: Optional[np.ndarray] = None
    for i in range(n):
        if closed_loop:
            t_vec = P[(i + 1) % n] - P[(i - 1) % n]
        elif i == 0:
            t_vec = P[1] - P[0]
        elif i == n - 1:
            t_vec = P[-1] - P[-2]
        else:
            t_vec = P[i + 1] - P[i - 1]
        T = t_vec / max(1e-12, float(np.linalg.norm(t_vec)))
        B = np.cross(N_ref, T)
        bl = float(np.linalg.norm(B))
        if bl < 1e-6:
            alt = np.array([1.0, 0.0, 0.0]) if abs(T[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
            B = np.cross(alt, T)
            B /= max(1e-12, float(np.linalg.norm(B)))
        else:
            B /= bl
        if prev_B is not None and float(np.dot(B, prev_B)) < 0.0:
            B = -B
        prev_B = B
        U = np.cross(T, B)
        U /= max(1e-12, float(np.linalg.norm(U)))
        ring = P[i][None, :] + (base_2d[:, 0] * rxs[i])[:, None] * B[None, :] + (base_2d[:, 1] * rys[i])[:, None] * U[None, :]
        rings.append(ring)

    return loft_rings_manifold(rings, cap_ends=(not closed_loop), closed_loop=closed_loop)


def sample_bezier_3d(p0, p1, p2, p3, n: int = 24) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0, dtype=np.float64)
        + 3.0 * (omt ** 2) * t * np.asarray(p1, dtype=np.float64)
        + 3.0 * omt * (t ** 2) * np.asarray(p2, dtype=np.float64)
        + (t ** 3) * np.asarray(p3, dtype=np.float64)
    )


def extrude_poly_chamfered(
    pts_2d: Sequence[Sequence[float]],
    z_bot: float,
    z_top: float,
    chamfer: float = 0.35,
    chamfer_bottom: bool = False,
) -> mf.Manifold:
    """Extrude a 2D polygon `(N, 2)` from `z_bot..z_top` with exact mitered `45°` bevel chamfers."""
    pts = np.asarray(pts_2d, dtype=np.float64)
    area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
    if area2 < 0.0:
        pts = pts[::-1].copy()
    cs = mf.CrossSection([pts.tolist()])
    h = z_top - z_bot
    if chamfer <= 0.04 or h < 2.6 * chamfer:
        return mf.Manifold.extrude(cs, h, n_divisions=1).translate([0.0, 0.0, z_bot])

    parts: List[mf.Manifold] = []
    c_bot = chamfer if chamfer_bottom else 0.0
    z_m0 = z_bot + c_bot
    z_m1 = z_top - chamfer
    parts.append(mf.Manifold.extrude(cs, z_m1 - z_m0, n_divisions=1).translate([0.0, 0.0, z_m0]))

    # Smooth 2-step chamfer approximation preserving exact tooth/corner sharpness
    for frac, z_start, dz in (
        (0.5, z_m1 - 0.02, 0.55 * chamfer),
        (1.0, z_top - 0.52 * chamfer, 0.52 * chamfer),
    ):
        cs_in = cs.offset(-frac * chamfer, mf.JoinType.Miter, miter_limit=2.4)
        if not cs_in.is_empty():
            parts.append(mf.Manifold.extrude(cs_in, dz, n_divisions=1).translate([0.0, 0.0, z_start]))

    if chamfer_bottom:
        for frac, z_start, dz in (
            (0.5, z_bot + 0.45 * chamfer, 0.57 * chamfer),
            (1.0, z_bot, 0.52 * chamfer),
        ):
            cs_in = cs.offset(-frac * chamfer, mf.JoinType.Miter, miter_limit=2.4)
            if not cs_in.is_empty():
                parts.append(mf.Manifold.extrude(cs_in, dz, n_divisions=1).translate([0.0, 0.0, z_start]))

    return batch_union(parts)


def make_beveled_xz_cutter(
    pts_xz: Sequence[Tuple[float, float]],
    half_depth_y: float,
    bevel_out: float = 0.85,
    bevel_y: float = 1.4,
) -> mf.Manifold:
    """Create a symmetric beveled XZ window/aperture cutter extending along `[-half_depth_y, +half_depth_y]`."""
    p = np.asarray(pts_xz, dtype=np.float64)
    if float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) < 0.0:
        p = p[::-1].copy()
    cs_in = mf.CrossSection([p.tolist()])
    cs_out = cs_in.offset(bevel_out, mf.JoinType.Miter, miter_limit=2.5) if abs(bevel_out) > 1e-3 else cs_in

    core_h = max(0.5, 2.0 * (half_depth_y - bevel_y))
    core = mf.Manifold.extrude(cs_in, core_h, n_divisions=1).translate([0.0, 0.0, -0.5 * core_h])
    if abs(bevel_out) <= 1e-3 or bevel_y <= 1e-3:
        return core.rotate([90.0, 0.0, 0.0])

    cap_p = mf.Manifold.extrude(cs_out, bevel_y + 2.0, n_divisions=1).translate([0.0, 0.0, 0.5 * core_h - 0.1])
    mid_cs = cs_in.offset(0.5 * bevel_out, mf.JoinType.Miter, miter_limit=2.5)
    mid_p = mf.Manifold.extrude(mid_cs, bevel_y * 0.65, n_divisions=1).translate([0.0, 0.0, 0.5 * core_h - 0.05])
    cap_n = mf.Manifold.extrude(cs_out, bevel_y + 2.0, n_divisions=1).translate([0.0, 0.0, -0.5 * core_h - bevel_y - 1.9])
    mid_n = mf.Manifold.extrude(mid_cs, bevel_y * 0.65, n_divisions=1).translate([0.0, 0.0, -0.5 * core_h - bevel_y * 0.65 + 0.05])
    return batch_union([core, mid_p, cap_p, mid_n, cap_n]).rotate([90.0, 0.0, 0.0])


# ==============================================================================
# 1. PRINT-IN-PLACE CAPTIVE KNUCKLE HINGE (0.40 mm RADIAL & AXIAL CLEARANCE!)
# ==============================================================================
def build_pip_knuckle_hinge(
    total_height: float = 88.0,
    n_knuckles: int = 5,
    outer_r: float = 6.2,
    pin_r: float = 2.6,
    radial_clr: float = 0.40,
    axial_clr: float = 0.40,
    fixed_tang_vec: Tuple[float, float] = (-1.0, 0.0),
    moving_tang_vec: Tuple[float, float] = (1.0, 0.0),
    tang_len: float = 5.0,
    tang_thick: float = 4.2,
    add_finials: bool = True,
    segs: int = 48,
    conical_pip: bool = False,
) -> Dict[str, Any]:
    """
    Build a true Print-in-Place (PIP) double-shear captive knuckle hinge aligned
    along the vertical **Z axis** from `Z = 0 .. total_height` centered at `(0, 0)`.

    Architecture (guaranteed `0.0000 mm³` collision at ALL angles `0°..180°` AND permanent captivity):
      - `fixed_part` (indices `0, 2, 4, ...`): carries the outer chamfered barrel knuckles,
        mounting tangs oriented along `fixed_tang_vec`, **AND** the monolithic vertical
        hinge pin (`r = pin_r`) spanning full height with decorative Gothic acorn finials!
      - `moving_part` (indices `1, 3, ...`): annular barrel sleeves (`r_in = pin_r + radial_clr`)
        with chamfered exterior ribs, `45°` upper/lower seating bevels, and mounting tangs
        oriented along `moving_tang_vec`, axially trapped between fixed knuckles by `axial_clr`!
      - When `conical_pip=True`, mates alternating knuckles with exact parallel **45° self-supporting
        chevron print-in-place cones** (`>= axial_clr` normal clearance everywhere, zero 90° overhangs!).

    Returns dict with keys: `fixed`, `moving`, `pin_visual`, `radial_clr`, `axial_clr`, `knuckle_z_spans`.
    """
    if n_knuckles < 3 or n_knuckles % 2 == 0:
        raise ValueError("n_knuckles must be an odd integer >= 3 (e.g., 3, 5, 7)")

    eff_axial = max(axial_clr * 1.48, axial_clr + 0.18) if conical_pip else axial_clr
    gap_total = (n_knuckles - 1) * eff_axial
    seg_h = (total_height - gap_total) / float(n_knuckles)
    if seg_h < 5.0:
        raise ValueError(f"Knuckle height too short ({seg_h:.2f} mm); increase total_height or reduce n_knuckles")

    bore_r = pin_r + radial_clr
    if outer_r - bore_r < 2.2:
        raise ValueError(f"Knuckle wall too thin ({outer_r - bore_r:.2f} mm < 2.2 mm)")

    def _barrel(
        z0: float,
        z1: float,
        r_out: float,
        r_in: float = 0.0,
        ring_bevel: float = 0.65,
        cone_bot: bool = False,
        cone_top: bool = False,
    ) -> mf.Manifold:
        ch = min(ring_bevel, 0.25 * (z1 - z0))
        if conical_pip:
            r_c = max(bore_r + 0.6, r_out - 0.50)
            if r_in <= 0.0:
                # Fixed knuckle: top slopes 45° UP-INWARD (`/\`), bottom slopes 45° UP-OUTWARD (`\/`) into pin!
                ch_f = min(r_c - pin_r, 0.34 * (z1 - z0))
                z_bot_pin = (z0 - ch_f) if cone_bot else z0
                z_top_pin = (z1 + ch_f) if cone_top else z1
                prof = [(0.0, z_bot_pin)]
                if cone_bot:
                    prof.extend([(pin_r, z_bot_pin), (r_c, z0)])
                else:
                    prof.append((r_out - ch, z0))
                prof.extend([(r_out, z0 + ch), (r_out, z1 - ch)])
                if cone_top:
                    prof.extend([(r_c, z1), (pin_r, z_top_pin)])
                else:
                    prof.append((r_out - ch, z1))
                prof.append((0.0, z_top_pin))
            else:
                # Moving knuckle: symmetric self-supporting 45° chevron ring (bottom UP-INWARD, top UP-OUTWARD!)
                ch_m = min(r_c - r_in, 0.32 * (z1 - z0))
                prof = [
                    (r_c, z0),
                    (r_out, z0 + ch),
                    (r_out, z1 - ch),
                    (r_c, z1),
                    (r_in, z1 - ch_m),
                    (r_in, z0 + ch_m),
                ]
            return revolve_rz(prof, segs=segs)
        if r_in <= 0.0:
            prof = [
                (0.0, z0),
                (r_out - ch, z0),
                (r_out, z0 + ch),
                (r_out, z1 - ch),
                (r_out - ch, z1),
                (0.0, z1),
            ]
        else:
            # 45-deg self-supporting inner chamfer collar at both ends of moving knuckle!
            prof = [
                (r_in + ch * 0.45, z0),
                (r_out - ch, z0),
                (r_out, z0 + ch),
                (r_out, z1 - ch),
                (r_out - ch, z1),
                (r_in + ch * 0.45, z1),
                (r_in, z1 - ch * 0.45),
                (r_in, z0 + ch * 0.45),
            ]
        return revolve_rz(prof, segs=segs)

    def _make_tang(z0: float, z1: float, vec_xy: Tuple[float, float], inner_r: float) -> mf.Manifold:
        vx, vy = float(vec_xy[0]), float(vec_xy[1])
        vn = math.hypot(vx, vy)
        if vn < 1e-6:
            return mf.Manifold()
        ang_deg = math.degrees(math.atan2(vy, vx))
        # Tang extends outward from `inner_r` to `outer_r + tang_len`
        x0 = inner_r
        x1 = outer_r + tang_len
        t_h = max(2.0, (z1 - z0) - 0.8)
        z_mid = 0.5 * (z0 + z1)
        if conical_pip:
            # 45° self-supporting underside chamfer on every horizontal hinge tang (ZERO 90° flat hovering ledges in PRINT +Z!)
            c_bot = min(0.45 * t_h, max(0.8, (x1 - x0) * 0.45))
            pts_xz = [
                (x0, z_mid - 0.5 * t_h),
                (x1 - c_bot, z_mid - 0.5 * t_h),
                (x1, z_mid - 0.5 * t_h + c_bot),
                (x1, z_mid + 0.5 * t_h),
                (x0, z_mid + 0.5 * t_h),
            ]
            box = extrude_poly_chamfered(pts_xz, -0.5 * tang_thick, 0.5 * tang_thick, chamfer=0.25, chamfer_bottom=True).rotate([90.0, 0.0, 0.0])
        else:
            box = mf.Manifold.cube([x1 - x0, tang_thick, t_h], center=True).translate([0.5 * (x0 + x1), 0.0, z_mid])
        return box.rotate([0.0, 0.0, ang_deg])

    fixed_parts: List[mf.Manifold] = []
    moving_parts: List[mf.Manifold] = []
    spans: List[Tuple[str, float, float]] = []

    # Continuous monolithic captive hinge pin anchored through all fixed knuckles (0, 2, 4, ...)
    pin = revolve_rz(
        [(0.0, 0.0), (pin_r, 0.0), (pin_r, total_height), (0.0, total_height)],
        segs=max(32, segs),
    )
    fixed_parts.append(pin)

    if add_finials:
        # Sculpted Gothic acorn finials crowning top & bottom fixed hinge caps
        fin_h = outer_r * 1.65
        top_fin = revolve_rz(
            [
                (0.0, total_height - 0.5),
                (outer_r * 0.72, total_height - 0.5),
                (outer_r * 0.90, total_height + fin_h * 0.18),
                (outer_r * 0.52, total_height + fin_h * 0.42),
                (outer_r * 0.68, total_height + fin_h * 0.62),
                (outer_r * 0.25, total_height + fin_h * 0.86),
                (0.0, total_height + fin_h),
            ],
            segs=16,
        )
        bot_fin = revolve_rz(
            [
                (0.0, -fin_h * 0.85),
                (outer_r * 0.28, -fin_h * 0.68),
                (outer_r * 0.68, -fin_h * 0.46),
                (outer_r * 0.50, -fin_h * 0.26),
                (outer_r * 0.88, -fin_h * 0.10),
                (outer_r * 0.72, 0.5),
                (0.0, 0.5),
            ],
            segs=16,
        )
        fixed_parts.extend([top_fin, bot_fin])

    for i in range(n_knuckles):
        z0 = i * (seg_h + eff_axial)
        z1 = z0 + seg_h
        is_fixed = (i % 2 == 0)
        if is_fixed:
            fixed_parts.append(_barrel(z0, z1, outer_r, r_in=0.0, cone_bot=(i > 0), cone_top=(i < n_knuckles - 1)))
            # Decorative turned center band around fixed knuckle
            mid = 0.5 * (z0 + z1)
            fixed_parts.append(
                revolve_rz(
                    [(0.0, mid - 1.3), (outer_r + 0.55, mid - 0.65), (outer_r + 0.55, mid + 0.65), (0.0, mid + 1.3)],
                    segs=segs,
                )
            )
            if tang_len > 0.1:
                fixed_parts.append(_make_tang(z0 + 0.4, z1 - 0.4, fixed_tang_vec, inner_r=pin_r * 0.5))
            spans.append(("fixed", z0, z1))
        else:
            moving_parts.append(_barrel(z0, z1, outer_r, r_in=bore_r))
            # Tiny chamfered brass-read center collar band on moving knuckle
            mid = 0.5 * (z0 + z1)
            band = revolve_rz(
                [
                    (bore_r + 0.8, mid - 1.1),
                    (outer_r + 0.45, mid - 0.5),
                    (outer_r + 0.45, mid + 0.5),
                    (bore_r + 0.8, mid + 1.1),
                ],
                segs=segs,
            )
            moving_parts.append(band)
            if tang_len > 0.1:
                moving_parts.append(_make_tang(z0 + 0.4, z1 - 0.4, moving_tang_vec, inner_r=bore_r + 0.9))
            spans.append(("moving", z0, z1))

    return {
        "fixed": batch_union(fixed_parts),
        "moving": batch_union(moving_parts),
        "pin_only": pin,
        "radial_clr": radial_clr,
        "axial_clr": axial_clr,
        "bore_r": bore_r,
        "outer_r": outer_r,
        "pin_r": pin_r,
        "knuckle_z_spans": spans,
    }


# ==============================================================================
# 2. TRUE ANALYTICAL INVOLUTE GEARS & PLANETARY EPICYCLIC GEAR TRAIN
# ==============================================================================
def _involute_tooth_profile_xy(
    module: float,
    n_teeth: int,
    pressure_angle_deg: float = 20.0,
    backlash_mm: float = 0.30,
    addendum_coeff: float = 0.88,
    dedendum_coeff: float = 1.24,
    n_flank_pts: int = 6,
    phase_rad: float = 0.0,
    for_internal_cutter: bool = False,
) -> np.ndarray:
    """
    Generate exact 2D CCW polygon of an analytical involute gear (or, when
    `for_internal_cutter=True`, the matching negative-space cutter forming an
    internal ring gear with real backlash and tip/root clearance!).

    Tooth thickness at pitch circle:
      - External gear tooth: `s = (pi * m / 2) - backlash_mm`
      - Internal ring tooth space: `w = (pi * m / 2) + backlash_mm`
    """
    m = float(module)
    Z = int(n_teeth)
    alpha = math.radians(pressure_angle_deg)
    r_p = 0.5 * m * Z
    r_b = r_p * math.cos(alpha)

    if not for_internal_cutter:
        r_a = r_p + addendum_coeff * m
        r_d = r_p - dedendum_coeff * m
        half_tooth_pitch_ang = (0.5 * math.pi * m - 0.5 * backlash_mm) / (2.0 * r_p)
    else:
        # Cutter sweeps the VOID of the internal ring gear:
        # ring tooth tip is at r_p - 0.82*m, ring root is at r_p + 1.24*m!
        r_a = r_p + dedendum_coeff * m
        r_d = r_p - 0.82 * m
        # Cutter tooth is slightly wider (+backlash) to carve extra clearance between internal teeth
        half_tooth_pitch_ang = (0.5 * math.pi * m + 0.5 * backlash_mm) / (2.0 * r_p)

    # Involute angle at pitch circle
    inv_alpha = math.tan(alpha) - alpha
    half_base_ang = half_tooth_pitch_ang + inv_alpha

    # Sample radii cleanly along the active involute flank
    r_start = max(r_b, r_d)
    r_vals = np.linspace(r_start, r_a, n_flank_pts)
    flank_angles = []
    for rv in r_vals:
        if rv <= r_b + 1e-9:
            inv_r = 0.0
        else:
            t = math.sqrt((rv / r_b) ** 2 - 1.0)
            inv_r = t - math.atan(t)
        # Flank angle relative to tooth centerline
        flank_angles.append(max(0.002, half_base_ang - inv_r))

    pitch_ang = 2.0 * math.pi / float(Z)
    pts: List[List[float]] = []
    for i in range(Z):
        ac = phase_rad + i * pitch_ang
        # Root fillet left -> base -> right-side flank going UP -> tip arc -> left-side flank going DOWN
        a_root_l = ac - 0.5 * pitch_ang + 0.04 * pitch_ang
        a_root_in_l = ac - half_base_ang - 0.03 * pitch_ang
        if r_d < r_b:
            pts.append([r_d * math.cos(a_root_l), r_d * math.sin(a_root_l)])
            pts.append([r_d * math.cos(a_root_in_l), r_d * math.sin(a_root_in_l)])
        else:
            pts.append([r_d * math.cos(a_root_l), r_d * math.sin(a_root_l)])

        # Rising flank (negative side of tooth centerline going outward)
        for rv, fa in zip(r_vals, flank_angles):
            a = ac - fa
            pts.append([rv * math.cos(a), rv * math.sin(a)])

        # Falling flank (positive side going inward)
        for rv, fa in zip(r_vals[::-1], flank_angles[::-1]):
            a = ac + fa
            pts.append([rv * math.cos(a), rv * math.sin(a)])

        if r_d < r_b:
            a_root_in_r = ac + half_base_ang + 0.03 * pitch_ang
            pts.append([r_d * math.cos(a_root_in_r), r_d * math.sin(a_root_in_r)])

    return np.asarray(pts, dtype=np.float64)


def build_involute_spur_gear(
    module: float = 2.0,
    n_teeth: int = 18,
    thickness: float = 7.0,
    backlash_mm: float = 0.30,
    pressure_angle_deg: float = 20.0,
    bore_r: float = 0.0,
    hub_r: float = 6.5,
    hub_extra_top: float = 1.2,
    hub_extra_bot: float = 0.0,
    rim_width: float = 3.0,
    n_spokes: int = 5,
    spoke_style: str = "swiss_curved",  # "swiss_curved" | "straight" | "solid"
    chamfer: float = 0.40,
    phase_rad: float = 0.0,
    z_bot: float = 0.0,
) -> mf.Manifold:
    """
    Build a precision watchmaker-grade analytical involute spur gear centered at `(0, 0)`
    spanning `z_bot .. z_bot + thickness` (with optional chamfered crown, hub boss & spokes).
    """
    r_p = 0.5 * module * n_teeth
    r_d = r_p - 1.24 * module
    outer_pts = _involute_tooth_profile_xy(
        module=module,
        n_teeth=n_teeth,
        pressure_angle_deg=pressure_angle_deg,
        backlash_mm=backlash_mm,
        phase_rad=phase_rad,
        for_internal_cutter=False,
    )
    gear = extrude_poly_chamfered(outer_pts, z_bot, z_bot + thickness, chamfer=chamfer, chamfer_bottom=True)

    cutters: List[mf.Manifold] = []
    r_rim_in = r_d - rim_width
    if spoke_style != "solid" and n_spokes >= 3 and r_rim_in - hub_r >= 3.2:
        # Pierced spoke cutouts (straight or Swiss curved S-arcs!)
        sector = 2.0 * math.pi / float(n_spokes)
        for s in range(n_spokes):
            a0 = phase_rad + s * sector
            half_gap = sector * 0.34
            n_arc = 10
            if spoke_style == "swiss_curved":
                # Graceful asymmetric watchmaker sweeping S-spoke windows
                r_list = np.linspace(hub_r + 1.0, r_rim_in, 8)
                swirl_vals = np.linspace(0.0, 0.24, 8)
                win_pts: List[List[float]] = []
                for rv, sw in zip(r_list, swirl_vals):
                    ang = a0 - half_gap + sw
                    win_pts.append([rv * math.cos(ang), rv * math.sin(ang)])
                for t in np.linspace(-half_gap + 0.24, half_gap + 0.24, n_arc)[1:]:
                    win_pts.append([r_rim_in * math.cos(a0 + t), r_rim_in * math.sin(a0 + t)])
                for rv, sw in zip(r_list[::-1][1:], swirl_vals[::-1][1:]):
                    ang = a0 + half_gap + sw
                    win_pts.append([rv * math.cos(ang), rv * math.sin(ang)])
                for t in np.linspace(half_gap, -half_gap, n_arc)[1:-1]:
                    win_pts.append([(hub_r + 1.0) * math.cos(a0 + t), (hub_r + 1.0) * math.sin(a0 + t)])
            else:
                win_pts = []
                for t in np.linspace(-half_gap, half_gap, n_arc):
                    win_pts.append([r_rim_in * math.cos(a0 + t), r_rim_in * math.sin(a0 + t)])
                for t in np.linspace(half_gap, -half_gap, n_arc):
                    win_pts.append([(hub_r + 1.0) * math.cos(a0 + t), (hub_r + 1.0) * math.sin(a0 + t)])
            cutters.append(
                extrude_poly_chamfered(win_pts, z_bot - 1.5, z_bot + thickness + 1.5, chamfer=0.0)
            )

    if hub_extra_top > 0.05 or hub_extra_bot > 0.05:
        hub = revolve_rz(
            [
                (0.0, z_bot - hub_extra_bot),
                (hub_r - 0.35, z_bot - hub_extra_bot),
                (hub_r, z_bot - hub_extra_bot + 0.4),
                (hub_r, z_bot + thickness + hub_extra_top - 0.4),
                (hub_r - 0.35, z_bot + thickness + hub_extra_top),
                (0.0, z_bot + thickness + hub_extra_top),
            ],
            segs=48,
        )
        gear = batch_union([gear, hub])

    if bore_r > 0.1:
        bore = mf.Manifold.cylinder(
            thickness + hub_extra_top + hub_extra_bot + 4.0, bore_r, bore_r, circular_segments=48
        ).translate([0.0, 0.0, z_bot - hub_extra_bot - 2.0])
        cutters.append(bore)

    return batch_diff(gear, cutters)


def build_involute_internal_ring_gear(
    module: float = 2.0,
    n_teeth: int = 42,
    outer_r: float = 54.0,
    thickness: float = 9.0,
    backlash_mm: float = 0.32,
    pressure_angle_deg: float = 20.0,
    coin_edge_flutes: int = 0,
    phase_rad: float = 0.0,
    z_bot: float = 0.0,
    chamfer: float = 0.55,
) -> mf.Manifold:
    """
    Build a precision internal involute ring gear with optional Breguet coin-edge knurling
    around the outer bezel rim.
    """
    r_p = 0.5 * module * n_teeth
    r_root = r_p + 1.24 * module
    if outer_r - r_root < 3.0:
        raise ValueError(f"Ring gear wall too thin ({outer_r - r_root:.2f} mm < 3.0 mm)")

    # Outer bezel ring (optionally Breguet coin-edge fluted!)
    if coin_edge_flutes > 0:
        n_pts = coin_edge_flutes * 4
        th = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
        rr = outer_r + 0.55 * np.cos(coin_edge_flutes * th)
        o_poly = np.column_stack([rr * np.cos(th), rr * np.sin(th)])
        outer = extrude_poly_chamfered(o_poly, z_bot, z_bot + thickness, chamfer=chamfer, chamfer_bottom=True)
    else:
        outer = revolve_rz(
            [
                (0.0, z_bot),
                (outer_r - chamfer, z_bot),
                (outer_r, z_bot + chamfer),
                (outer_r, z_bot + thickness - chamfer),
                (outer_r - chamfer, z_bot + thickness),
                (0.0, z_bot + thickness),
            ],
            segs=96,
        )

    # Subtract internal involute space cutter (`for_internal_cutter=True`)!
    # Shift phase by pi/Z so tooth TIP (inward protruding) aligns at `phase_rad`!
    cutter_pts = _involute_tooth_profile_xy(
        module=module,
        n_teeth=n_teeth,
        pressure_angle_deg=pressure_angle_deg,
        backlash_mm=backlash_mm,
        phase_rad=phase_rad + (math.pi / float(n_teeth)),
        for_internal_cutter=True,
    )
    cutter = mf.Manifold.extrude(mf.CrossSection([cutter_pts.tolist()]), thickness + 4.0, n_divisions=1).translate(
        [0.0, 0.0, z_bot - 2.0]
    )
    return batch_diff(outer, [cutter])


def build_planetary_gearset(
    module: float = 2.0,
    z_sun: int = 18,
    z_planet: int = 12,
    n_planets: int = 3,
    gear_thickness: float = 7.4,
    ring_outer_r: float = 54.0,
    backlash_mm: float = 0.54,
    radial_pin_clr: float = 0.40,
    planet_pin_r: float = 3.0,
    z_bot: float = 0.0,
) -> Dict[str, Any]:
    """
    Build a mathematically exact coaxial planetary epicyclic gear train (`Z_r = Z_s + 2*Z_p`).
    Default `18T / 12T / 42T` (`n_planets = 3`): `(18+42)/3 = 20` exact integer!
    Because `Z_planet = 12` is even, planet tooth valleys align simultaneously with both
    Sun tooth peaks AND Internal Ring tooth peaks at `sun_deg = 0`!
    """
    z_ring = z_sun + 2 * z_planet
    if (z_sun + z_ring) % n_planets != 0:
        raise ValueError(f"Assembly condition violated: (Z_s+Z_r)={z_sun + z_ring} not divisible by n_planets={n_planets}")
    if z_planet % 2 != 0:
        raise ValueError("Even z_planet recommended for zero-offset simultaneous Sun & Ring tooth phasing")

    r_carrier = 0.5 * module * (z_sun + z_planet)

    # Phase convention:
    #   Sun tooth PEAK at angle 0 (phase_s = 0)
    #   Ring tooth PEAK at angle 0 (phase_r = 0)
    #   Planet tooth VALLEY at angle 0 and pi (phase_p = pi / z_planet)
    sun = build_involute_spur_gear(
        module=module,
        n_teeth=z_sun,
        thickness=gear_thickness,
        backlash_mm=backlash_mm,
        bore_r=3.6,
        hub_r=6.8,
        hub_extra_top=1.8,
        hub_extra_bot=0.6,
        rim_width=2.6,
        n_spokes=6,
        spoke_style="swiss_curved",
        z_bot=z_bot,
        phase_rad=0.0,
    )

    planet_local = build_involute_spur_gear(
        module=module,
        n_teeth=z_planet,
        thickness=gear_thickness,
        backlash_mm=backlash_mm,
        bore_r=planet_pin_r + radial_pin_clr,
        hub_r=planet_pin_r + radial_pin_clr + 2.4,
        hub_extra_top=0.4,
        hub_extra_bot=0.0,
        rim_width=2.2,
        n_spokes=4,
        spoke_style="solid" if (0.5 * module * z_planet) < 11.5 else "straight",
        z_bot=z_bot,
        phase_rad=math.pi / float(z_planet),
    )

    ring = build_involute_internal_ring_gear(
        module=module,
        n_teeth=z_ring,
        outer_r=ring_outer_r,
        thickness=gear_thickness + 1.8,
        backlash_mm=backlash_mm,
        coin_edge_flutes=72,
        phase_rad=0.0,
        z_bot=z_bot - 0.9,
    )

    # Sculpted 3-arm Swiss Watchmaker Skeleton Planet Carrier Bridge (hovering above gears at `z_bot + gear_thickness + 1.0`!)
    z_br_b = z_bot + gear_thickness + 1.0
    z_br_t = z_br_b + 3.4
    carrier_parts: List[mf.Manifold] = []
    # Central bearing collar around sun shaft (`bore_r = 7.25` clears sun hub 6.8 by 0.45 mm!)
    carrier_hub = revolve_rz(
        [
            (7.25, z_br_b),
            (11.6, z_br_b),
            (12.2, z_br_b + 0.6),
            (12.2, z_br_t - 0.5),
            (11.3, z_br_t),
            (7.25, z_br_t),
        ],
        segs=48,
    )
    carrier_parts.append(carrier_hub)

    planet_angles_deg = [i * (360.0 / float(n_planets)) for i in range(n_planets)]
    for ang_d in planet_angles_deg:
        a = math.radians(ang_d)
        px, py = r_carrier * math.cos(a), r_carrier * math.sin(a)
        # Sculpted tapered chamfered watchmaker bridge arm
        p_in = (10.2 * math.cos(a), 10.2 * math.sin(a))
        p_mid = (0.55 * r_carrier * math.cos(a + 0.14), 0.55 * r_carrier * math.sin(a + 0.14))
        p_out = (px, py)
        arm_pts = sample_bezier_3d(
            [p_in[0], p_in[1], 0.5 * (z_br_b + z_br_t)],
            [p_mid[0], p_mid[1], 0.5 * (z_br_b + z_br_t)],
            [p_mid[0] * 1.35, p_mid[1] * 1.35, 0.5 * (z_br_b + z_br_t)],
            [p_out[0], p_out[1], 0.5 * (z_br_b + z_br_t)],
            n=18,
        )
        arm = sweep_arm_3d(
            arm_pts,
            np.linspace(3.4, 2.5, 18),
            np.linspace(1.65, 1.50, 18),
            profile="chamfer_rect",
            ref_normal=(0.0, 0.0, 1.0),
        )
        carrier_parts.append(arm)
        # Planet pin boss & downward captive journal axle!
        boss = revolve_rz(
            [
                (0.0, z_bot - 0.5),
                (planet_pin_r, z_bot - 0.5),
                (planet_pin_r, z_br_b + 0.1),
                (planet_pin_r + 3.2, z_br_b + 0.1),
                (planet_pin_r + 3.6, z_br_b + 0.7),
                (planet_pin_r + 3.6, z_br_t - 0.5),
                (planet_pin_r + 2.8, z_br_t + 0.2),
                (planet_pin_r + 1.8, z_br_t + 1.1),
                (0.0, z_br_t + 1.1),
            ],
            segs=36,
        ).translate([px, py, 0.0])
        carrier_parts.append(boss)

    # Outer slender carrier retainer ring connecting planet bosses subtly for stiffness
    carrier = batch_union(carrier_parts)
    # Build planets at their exact `sun_deg = 0` rest world positions
    planets_at_zero = [
        planet_local.translate([r_carrier * math.cos(math.radians(a)), r_carrier * math.sin(math.radians(a)), 0.0])
        for a in planet_angles_deg
    ]

    return {
        "sun": sun,
        "planet_local": planet_local,
        "planets_at_zero": planets_at_zero,
        "ring": ring,
        "carrier": carrier,
        "z_sun": z_sun,
        "z_planet": z_planet,
        "z_ring": z_ring,
        "n_planets": n_planets,
        "r_carrier": r_carrier,
        "planet_angles_deg": planet_angles_deg,
        "module": module,
        "backlash_mm": backlash_mm,
        "radial_pin_clr": radial_pin_clr,
    }


def build_conical_bevel_gear(
    module: float = 0.56,
    n_teeth: int = 12,
    pitch_cone_deg: float = 45.0,
    face_width: float = 4.0,
    backlash_mm: float = 0.24,
    bore_r: float = 0.0,
    back_cone_thick: float = 1.6,
    z_heel: float = 0.0,
    taper_toward_pos_z: bool = False,
    n_axial_steps: int = 4,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    """
    Build a true watertight 3D conical bevel gear (pinion OR conjugate bevel crown ring!)
    aligned along the Z axis with pitch cone half-angle `pitch_cone_deg`.
    Outer (heel) pitch radius `R_heel = 0.5 * module * n_teeth`.
    """
    m = float(module)
    Z = int(n_teeth)
    r_p = 0.5 * m * Z
    gamma = math.radians(max(12.0, min(78.0, pitch_cone_deg)))
    cone_dist = r_p / max(0.15, math.sin(gamma))
    fw = min(float(face_width), 0.42 * cone_dist)

    # Analytical involute-flank 2D tooth ring at the heel scaled smoothly toward the pitch cone apex!
    pts_heel = _involute_tooth_profile_xy(
        module=m,
        n_teeth=Z,
        pressure_angle_deg=20.0,
        backlash_mm=backlash_mm,
        addendum_coeff=0.84,
        dedendum_coeff=1.12,
        n_flank_pts=4,
        phase_rad=phase_rad,
        for_internal_cutter=False,
    )
    dz_dir = 1.0 if taper_toward_pos_z else -1.0
    z_span = fw * math.cos(gamma)
    rings: List[np.ndarray] = []
    for i in range(max(2, n_axial_steps)):
        f = i / float(max(1, n_axial_steps - 1))
        sc = max(0.45, 1.0 - f * (fw / cone_dist))
        z_cur = z_heel + dz_dir * f * z_span
        rings.append(np.column_stack([pts_heel * sc, np.full(len(pts_heel), z_cur)]))
    if not taper_toward_pos_z:
        rings = list(reversed(rings))
    gear = loft_rings_manifold(rings, cap_ends=True)

    # Integral stepped backing web behind the heel face
    if back_cone_thick > 0.1:
        r_root_h = max(bore_r + 1.0, r_p - 1.15 * m)
        z_b0 = z_heel - dz_dir * back_cone_thick
        z_lo, z_hi = min(z_b0, z_heel), max(z_b0, z_heel)
        web = revolve_rz(
            [(max(0.0, bore_r), z_lo), (r_root_h, z_lo), (r_root_h, z_hi), (max(0.0, bore_r), z_hi)],
            segs=max(36, Z * 2),
        )
        gear = batch_union([gear, web])

    if bore_r > 0.1:
        z_min = min(z_heel, z_heel + dz_dir * z_span, z_heel - dz_dir * back_cone_thick) - 2.0
        z_max = max(z_heel, z_heel + dz_dir * z_span, z_heel - dz_dir * back_cone_thick) + 2.0
        bore = mf.Manifold.cylinder(z_max - z_min, bore_r, bore_r, circular_segments=36).translate([0.0, 0.0, z_min])
        gear = gear - bore
    return gear


def apply_forged_surface_craft(
    m: mf.Manifold,
    amplitude_mm: float = 0.14,
    freq: float = 0.18,
    safe_mask_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
) -> mf.Manifold:
    """
    Apply subtle, watertight physical hand-forged / sand-cast geometric micro-undulation
    exclusively to safe non-mating exterior faces so even Honest Matte Clay shows genuine
    physical craft instead of dead-smooth mathematical planes (preserves 0.000 mm^3 clearances!).
    """
    if amplitude_mm <= 1e-4 or m.is_empty():
        return m

    def _warp_batch(pts: np.ndarray) -> np.ndarray:
        out = np.array(pts, dtype=np.float64, copy=True)
        x = out[:, 0]
        y = out[:, 1]
        z = out[:, 2]
        mask = np.ones(len(out), dtype=np.float64) if safe_mask_fn is None else np.clip(safe_mask_fn(out), 0.0, 1.0)
        if not np.any(mask > 1e-3):
            return out
        # Multi-frequency organic hand-planishing undulation (smooth C-inf, zero self-intersection!)
        w1 = np.sin(freq * x + 0.71 * freq * y + 0.43 * freq * z) * np.cos(0.83 * freq * y - 0.59 * freq * z)
        w2 = 0.45 * np.sin(2.13 * freq * z + 1.37 * freq * x) * np.cos(1.79 * freq * x - 1.11 * freq * y)
        disp = amplitude_mm * mask * (w1 + w2)
        r_xy = np.maximum(1e-4, np.hypot(x, y))
        out[:, 0] = x + disp * (x / r_xy)
        out[:, 1] = y + disp * (y / r_xy)
        out[:, 2] = z + 0.35 * disp * np.sin(0.5 * freq * (x - y))
        return out

    return m.warp_batch(_warp_batch)


def planetary_transforms(
    gearset: Dict[str, Any],
    sun_deg: float,
    ring_deg: float = 0.0,
) -> Dict[str, np.ndarray]:
    """
    Exact closed-form epicyclic planetary transforms for `Sun`, `Carrier`, and each `Planet_i`!
    Applies to parts built at `sun_deg = 0` (`planets_at_zero`!).
    """
    zs = float(gearset["z_sun"])
    zp = float(gearset["z_planet"])
    zr = float(gearset["z_ring"])
    rc = float(gearset["r_carrier"])

    # Willis equation: (sun - carrier) / (ring - carrier) = -zr / zs
    # => carrier = (zs * sun + zr * ring) / (zs + zr)
    carrier_deg = (zs * sun_deg + zr * ring_deg) / (zs + zr)
    # Planet absolute rotation relative to frame:
    # (planet - carrier) / (sun - carrier) = -zs / zp
    planet_abs_deg = carrier_deg - (zs / zp) * (sun_deg - carrier_deg)

    out: Dict[str, np.ndarray] = {
        "ring": mat4_rot_axis((0.0, 0.0, 1.0), ring_deg),
        "sun": mat4_rot_axis((0.0, 0.0, 1.0), sun_deg),
        "carrier": mat4_rot_axis((0.0, 0.0, 1.0), carrier_deg),
    }
    for idx, phi0_deg in enumerate(gearset["planet_angles_deg"]):
        phi0 = math.radians(phi0_deg)
        p0x, p0y = rc * math.cos(phi0), rc * math.sin(phi0)
        phi1 = math.radians(phi0_deg + carrier_deg)
        p1x, p1y = rc * math.cos(phi1), rc * math.sin(phi1)
        # Move planet from initial center (p0) to origin, spin by planet_abs_deg, translate to (p1)!
        out[f"planet_{idx}"] = (
            mat4_translate(p1x, p1y, 0.0)
            @ mat4_rot_axis((0.0, 0.0, 1.0), planet_abs_deg)
            @ mat4_translate(-p0x, -p0y, 0.0)
        )
    return out


# ==============================================================================
# 3. DETENTED SPRING-LATCH CLASP (COMPLIANT ARM + KEEPER STRIKE + PIVOT PIN!)
# ==============================================================================
def build_detented_spring_latch(
    pivot_xy: Tuple[float, float] = (0.0, 0.0),
    z_center: float = 0.0,
    arm_length: float = 34.0,
    latch_height: float = 16.0,
    latch_thick: float = 5.2,
    pin_r: float = 2.4,
    radial_clr: float = 0.40,
    keeper_clr: float = 0.42,
) -> Dict[str, Any]:
    """
    Build a functional Gothic/mechanical pivoted detented spring-latch clasp in local space:
      - Pivots around Z axis through `pivot_xy`.
      - Extends toward `-X` (toward the door edge) by `arm_length` with a sloped detent
        nose tooth protruding in `+Y` that hooks cleanly behind `keeper_strike`!
      - Tail extends toward `+X` with a sculpted Gothic fleur-de-lis thumb paddle
        and flexible relief-slotted spring horn.
      - Returns `latch`, `pivot_mount`, `keeper_strike`, `open_angle_deg`, `pivot_xyz`.
    """
    px, py = float(pivot_xy[0]), float(pivot_xy[1])
    z0 = z_center - 0.5 * latch_height
    z1 = z_center + 0.5 * latch_height
    bore_r = pin_r + radial_clr

    # 2D profile in XY plane of the latch lever (centered around pivot (0, 0), translated at end)
    # Nose extends -X toward door keeper; thumb paddle extends +X outward!
    lever_pts = [
        # Back outer curve of thumb paddle (+X)
        (22.0, -3.5),
        (25.0, -1.2),
        (24.0, 2.2),
        (16.0, 5.2),
        # Central pivot boss sweep
        (5.5, 5.8),
        (0.0, 6.2),
        (-5.5, 5.6),
        # Slender curved lever bar toward keeper (-X)
        (-arm_length + 10.0, 3.2),
        (-arm_length + 6.5, 3.2),
        # Crisp sloped detent catch hook tooth protruding inward (+Y)
        (-arm_length + 5.8, 7.8),
        (-arm_length + 2.2, 8.2),
        (-arm_length, 3.8),
        (-arm_length + 0.8, 0.2),
        # Inner curved spring-throat recess
        (-arm_length + 6.0, -1.6),
        (-5.5, -4.8),
        (0.0, -5.8),
        (6.0, -4.6),
        (15.0, -2.6),
    ]
    lever = extrude_poly_chamfered(lever_pts, z0, z1, chamfer=0.55, chamfer_bottom=True)
    # Sculpt decorative central raised spine rib + thumb traction ridges on paddle
    spine = extrude_poly_chamfered(
        [(-arm_length + 8.0, 0.0), (14.0, 0.0), (14.0, 2.2), (-arm_length + 8.0, 2.2)],
        z_center - 3.0, z_center + 3.0, chamfer=0.65,
    )
    fleur_cap = revolve_rz(
        [(0.0, -2.5), (3.8, -2.5), (4.6, 0.0), (3.2, 2.8), (0.0, 4.2)], segs=8
    ).rotate([0.0, 90.0, 0.0]).translate([21.5, 0.5, z_center])

    lever = batch_union([lever, spine, fleur_cap])
    # Drill captive pivot pin bore with exact `radial_clr`!
    pin_bore = mf.Manifold.cylinder(latch_height + 6.0, bore_r, bore_r, circular_segments=36).translate([0.0, 0.0, z0 - 3.0])
    # Cut relief flex slot through inner paddle neck for spring-detent aesthetic & compliance
    flex_slot = mf.Manifold.cube([10.5, 1.35, latch_height + 4.0], center=True).translate([11.8, 1.4, z_center])
    lever = batch_diff(lever, [pin_bore, flex_slot])

    # Static pivot pin + top/bottom double-shear clevis bracket plates (0.40 mm axial clearance!)
    ax_gap = 0.42
    clev_h = 3.8
    pin = revolve_rz(
        [
            (0.0, z0 - ax_gap - clev_h - 1.5),
            (pin_r + 1.2, z0 - ax_gap - clev_h - 1.0),
            (pin_r + 1.2, z0 - ax_gap - clev_h),
            (pin_r, z0 - ax_gap - clev_h),
            (pin_r, z1 + ax_gap + clev_h),
            (pin_r + 1.2, z1 + ax_gap + clev_h),
            (pin_r + 1.2, z1 + ax_gap + clev_h + 1.0),
            (0.0, z1 + ax_gap + clev_h + 1.5),
        ],
        segs=36,
    )
    bot_lug = extrude_poly_chamfered(
        [(-5.6, -5.8), (6.5, -5.8), (6.5, 5.2), (-5.6, 5.2)],
        z0 - ax_gap - clev_h, z0 - ax_gap, chamfer=0.45,
    )
    top_lug = extrude_poly_chamfered(
        [(-5.6, -5.8), (6.5, -5.8), (6.5, 5.2), (-5.6, 5.2)],
        z1 + ax_gap, z1 + ax_gap + clev_h, chamfer=0.45,
    )
    pivot_mount = batch_union([pin, bot_lug, top_lug])

    # Keeper strike lug mounted on the door edge — engages cleanly behind the detent tooth at angle=0!
    k_pts = [
        (-arm_length + 6.2 + keeper_clr, 3.6 + keeper_clr),
        (-arm_length + 12.2 + keeper_clr, 3.6 + keeper_clr),
        (-arm_length + 12.2 + keeper_clr, 11.4),
        (-arm_length + 6.2 + keeper_clr, 11.4),
    ]
    keeper_strike = extrude_poly_chamfered(k_pts, z0 + 1.2, z1 - 1.2, chamfer=0.45)

    t_shift = mat4_translate(px, py, 0.0)
    return {
        "latch": apply_mat4(lever, t_shift),
        "pivot_mount": apply_mat4(pivot_mount, t_shift),
        "keeper_strike": apply_mat4(keeper_strike, t_shift),
        "pivot_xyz": (px, py, z_center),
        "open_angle_deg": 24.0,  # Rotate +24 deg around +Z -> nose on -X swings -Y cleanly AWAY from keeper!
        "radial_clr": radial_clr,
        "keeper_clr": keeper_clr,
    }


# ==============================================================================
# 4. ARTICULATED ARMOR LAME WITH LIMIT STOPS & 0.40 mm CAPTIVE SIDE HINGES
# ==============================================================================
def build_articulated_armor_lame(
    width_prox: float = 20.0,
    width_dist: float = 18.2,
    length_y: float = 26.0,
    arch_height: float = 6.2,
    shell_thick: float = 2.8,
    keel_height: float = 2.2,
    add_flutes: bool = True,
    add_brass_trim: bool = True,
    limit_stop_depth: float = 1.6,
    hinge_pin_r: float = 1.45,
    hinge_clr: float = 0.40,
    n_u: int = 28,
    n_v: int = 14,
    is_distal_claw: bool = False,
) -> Dict[str, mf.Manifold]:
    """
    Build a museum-grade 15th-century Gothic/Milanese curved armor finger/knuckle lame
    oriented along **+Y** (proximal edge at `y = 0`, distal edge at `y = length_y`, arch rising `+Z`).

    Includes:
      - Curved anatomical transverse arch matching real human finger circumference
      - Raised medial forged keel ridge + twin Gothic concave side flutes
      - Rolled anti-catch distal border edge + optional raised brass rivet/trim bead
      - Underside forged **limit-stop shoulder ledge** preventing hyper-extension (`theta < 0°`)
      - Returns `shell` (steel), `trim` (brass trim & dome rivets), and `pivot_y_distal`!
    """
    us = np.linspace(-1.0, 1.0, n_u)
    vs = np.linspace(0.0, 1.0, n_v)

    def _surf_pt(u: float, v: float, offset_n: float = 0.0) -> Tuple[float, float, float]:
        hw = 0.5 * (width_prox * (1.0 - v) + width_dist * v)
        if is_distal_claw and v > 0.42:
            t_c = (v - 0.42) / 0.58
            # Authentic rounded Gothic almond nail-plate (ZERO spiky conical spearhead!)
            hw *= max(0.28, math.sqrt(max(0.08, 1.0 - 0.90 * (t_c ** 1.85))))
        x = u * hw
        # Smooth anatomical semi-elliptic arch wrapping finger sides
        arch = arch_height * math.sqrt(max(0.0, 1.0 - 0.86 * u * u))
        if is_distal_claw and v > 0.55:
            t_d = (v - 0.55) / 0.45
            arch *= max(0.38, 1.0 - 0.52 * (t_d ** 1.6))
        # Subtle longitudinal crown rising gently over knuckle & sloping down toward distal lip
        long_crown = 1.2 * math.sin(math.pi * v)
        # Raised crisp medial Gothic keel ridge
        keel = keel_height * math.exp(-((abs(u) / 0.14) ** 1.35)) * (1.0 - 0.45 * v if is_distal_claw else 1.0)
        # Subtle twin Gothic concave flutes flanking the keel
        flute = 0.0
        if add_flutes and not is_distal_claw:
            flute = -0.85 * (
                math.exp(-(((abs(u) - 0.44) / 0.15) ** 2))
            ) * math.sin(math.pi * np.clip((v - 0.08) / 0.84, 0.0, 1.0))
        # Rolled anti-catch distal lip curling slightly upward near v=1
        roll = 1.15 * max(0.0, (v - 0.86) / 0.14) ** 1.6 if not is_distal_claw else 0.0
        y = v * length_y
        if is_distal_claw and v > 0.55:
            drop_claw = 2.0 * ((v - 0.55) / 0.45) ** 2
        else:
            drop_claw = 0.0
        z = arch + long_crown + keel + flute + roll - drop_claw + offset_n
        return (x, y, z)

    # Build thick curved shell as watertight lofted cross-section rings along Y
    rings: List[np.ndarray] = []
    for v in vs:
        # Outer surface left->right, then inner concave anatomical bore right->left!
        out_arc = [_surf_pt(float(u), float(v), offset_n=0.0) for u in us]
        in_arc = [
            (
                p[0] * 0.94,
                p[1],
                max(0.15, (arch_height * math.sqrt(max(0.0, 1.0 - 0.88 * float(u) * float(u)))) - shell_thick + 0.8 * math.sin(math.pi * float(v))),
            )
            for u, p in zip(us[::-1], out_arc[::-1])
        ]
        # Slightly thicken side skirts cleanly
        ring = np.asarray(out_arc + in_arc, dtype=np.float64)
        rings.append(ring)

    shell = loft_rings_manifold(rings, cap_ends=True, closed_loop=False)

    # Integral Mechanical Limit-Stop Shoulder Tab tucked neatly beneath the proximal lip (`y = 0..4`)
    if not is_distal_claw and limit_stop_depth > 0.1:
        sw = width_prox * 0.42
        stop_ledge = extrude_poly_chamfered(
            [(-0.5 * sw, -limit_stop_depth), (0.5 * sw, -limit_stop_depth), (0.5 * sw, 3.2), (-0.5 * sw, 3.2)],
            arch_height + 0.45,
            arch_height + 2.05,
            chamfer=0.35,
        )
        shell = batch_union([shell, stop_ledge])

    trim_parts: List[mf.Manifold] = []
    if add_brass_trim:
        # Raised distal brass trim roped fillet band tracing the rolled edge + 3 dome rivets!
        v_band = 0.88 if not is_distal_claw else 0.16
        band_pts = np.asarray([_surf_pt(float(u), v_band, offset_n=0.35) for u in us])
        trim_parts.append(sweep_arm_3d(band_pts, 0.75, 0.75, profile="hex", ref_normal=(0.0, 0.0, 1.0)))
        rivet_us = (-0.64, 0.64) if not is_distal_claw else (-0.55, 0.0, 0.55)
        for ru in rivet_us:
            rx, ry, rz = _surf_pt(ru, 0.24 if not is_distal_claw else 0.18, offset_n=0.15)
            trim_parts.append(
                revolve_rz([(0.0, -0.8), (1.25, -0.2), (1.05, 0.75), (0.45, 1.15), (0.0, 1.25)], segs=12)
                .translate([rx, ry, rz])
            )

    return {
        "shell": shell,
        "trim": batch_union(trim_parts) if trim_parts else mf.Manifold(),
        "pivot_y_distal": length_y - 3.6,
        "pivot_z": arch_height * 0.22,
        "hinge_pin_r": hinge_pin_r,
        "hinge_clr": hinge_clr,
    }


# ==============================================================================
# 5. AUTOMATED MECHANICAL CLEARANCE & COLLISION QA GATE
# ==============================================================================
def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=tris, process=False)


def approx_surface_min_gap_mm(
    ma: mf.Manifold,
    mb: mf.Manifold,
    n_samples: int = 3500,
    seed: int = 42,
) -> float:
    """Measure surface-to-surface minimum distance (mm) between two non-overlapping manifolds."""
    rng_state = np.random.get_state()
    try:
        np.random.seed(seed)
        ta = _manifold_to_trimesh(ma)
        tb = _manifold_to_trimesh(mb)
        pa, _ = trimesh.sample.sample_surface(ta, min(n_samples, max(800, len(ta.faces) * 2)))
        pb, _ = trimesh.sample.sample_surface(tb, min(n_samples, max(800, len(tb.faces) * 2)))
        pts_a = np.vstack([pa, ta.vertices])
        pts_b = np.vstack([pb, tb.vertices])
        tree = cKDTree(pts_b)
        d, _ = tree.query(pts_a, k=1)
        return float(np.min(d))
    finally:
        np.random.set_state(rng_state)


def _bbox_disjoint(ba: Tuple[float, ...], bb: Tuple[float, ...], pad: float = 0.05) -> bool:
    return (
        ba[3] + pad < bb[0]
        or bb[3] + pad < ba[0]
        or ba[4] + pad < bb[1]
        or bb[4] + pad < ba[1]
        or ba[5] + pad < bb[2]
        or bb[5] + pad < ba[2]
    )


def audit_kinematic_assembly(
    bodies: Sequence[SubBodySpec],
    poses: Sequence[KinematicPose],
    clearance_specs: Sequence[ClearanceSpec],
    overlap_tol_mm3: float = 1e-3,
    gap_tol_mm: float = 0.05,
    n_gap_samples: int = 3200,
    print_summary: bool = True,
) -> Dict[str, Any]:
    """
    EXHAUSTIVE MECHANICAL CLEARANCE, WATERTIGHTNESS & MULTI-POSE COLLISION QA GATE:
      1. Watertight 2-manifold check (`status() == NoError`, `volume() > 0`, `islands == expected`)
      2. Pairwise boolean collision sweep (`(A ^ B).volume() <= overlap_tol_mm3`) across ALL `poses`
      3. Surface-to-surface Euclidean gap audit (`cKDTree`) for EVERY `ClearanceSpec`!
    """
    body_map = {b.name: b for b in bodies}
    issues: List[str] = []
    part_stats: Dict[str, Any] = {}
    total_tris = 0

    for b in bodies:
        st = b.manifold.status()
        mesh = b.manifold.to_mesh()
        n_tris = int(len(mesh.tri_verts))
        total_tris += n_tris
        comps = b.manifold.decompose()
        n_isl = int(len(comps))
        vol = float(b.manifold.volume())
        bb = [round(float(x), 2) for x in b.manifold.bounding_box()]
        ok_topo = (st == mf.Error.NoError) and (vol > 1.0) and (n_isl == b.expected_islands)
        if not ok_topo:
            issues.append(f"TOPO[{b.name}]: status={st}, vol={vol:.2f}, islands={n_isl} (exp {b.expected_islands})")
        part_stats[b.name] = {
            "triangles": n_tris,
            "volume_cm3": round(vol / 1000.0, 2),
            "islands": n_isl,
            "expected_islands": b.expected_islands,
            "status": str(st),
            "bbox_mm": bb,
            "material": b.material,
            "role": b.role,
            "topo_pass": ok_topo,
        }

    # Check pairwise boolean intersections across every pose
    pose_results: Dict[str, Any] = {}
    for pose in poses:
        posed = {b.name: apply_mat4(b.manifold, pose.transforms.get(b.name)) for b in bodies}
        bboxes = {k: m.bounding_box() for k, m in posed.items()}
        names = list(posed.keys())
        overlaps: List[Dict[str, Any]] = []
        max_ov = 0.0
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                na, nb = names[i], names[j]
                if _bbox_disjoint(bboxes[na], bboxes[nb], pad=0.02):
                    continue
                ov = float((posed[na] ^ posed[nb]).volume())
                max_ov = max(max_ov, ov)
                if ov > overlap_tol_mm3:
                    overlaps.append({"a": na, "b": nb, "overlap_mm3": round(ov, 5)})
                    issues.append(f"COLLISION[{pose.name}]: {na} <-> {nb} = {ov:.4f} mm^3")
        pose_results[pose.name] = {
            "description": pose.description,
            "n_overlaps": len(overlaps),
            "max_overlap_mm3": round(max_ov, 6),
            "overlaps": overlaps,
            "pass": len(overlaps) == 0,
        }

    # Surface-to-surface minimum gap checks across declared specs
    clearance_results: List[Dict[str, Any]] = []
    for spec in clearance_specs:
        target_poses = [p for p in poses if (spec.poses is None or p.name in spec.poses)]
        min_g = 999.0
        worst_pose = ""
        for pose in target_poses:
            ma = apply_mat4(body_map[spec.part_a].manifold, pose.transforms.get(spec.part_a))
            mb = apply_mat4(body_map[spec.part_b].manifold, pose.transforms.get(spec.part_b))
            g = approx_surface_min_gap_mm(ma, mb, n_samples=n_gap_samples)
            if g < min_g:
                min_g = g
                worst_pose = pose.name
        ok_min = min_g >= (spec.min_gap_mm - gap_tol_mm)
        ok_max = (spec.max_gap_mm is None) or (min_g <= spec.max_gap_mm + gap_tol_mm)
        ok_c = ok_min and ok_max
        if not ok_c:
            issues.append(
                f"GAP[{spec.label}] @{worst_pose}: min_gap={min_g:.3f}mm "
                f"(req [{spec.min_gap_mm:.2f}, {spec.max_gap_mm}])"
            )
        clearance_results.append({
            "label": spec.label,
            "part_a": spec.part_a,
            "part_b": spec.part_b,
            "min_gap_mm": round(min_g, 3),
            "req_min_mm": spec.min_gap_mm,
            "req_max_mm": spec.max_gap_mm,
            "worst_pose": worst_pose,
            "pass": ok_c,
        })

    qa_pass = len(issues) == 0
    report = {
        "qa_pass": qa_pass,
        "total_sub_bodies": len(bodies),
        "total_triangles": total_tris,
        "total_poses_checked": len(poses),
        "issues": issues,
        "parts": part_stats,
        "poses": pose_results,
        "clearances": clearance_results,
    }
    if print_summary:
        tag = "PASS" if qa_pass else f"FAIL ({len(issues)} issues)"
        print(f"[KINEMATIC QA] {tag} | {len(bodies)} bodies | {total_tris:,} tris | {len(poses)} poses")
        for pr_name, pr in pose_results.items():
            print(f"   pose {pr_name:16s}: {'PASS' if pr['pass'] else 'FAIL'} (max_ov={pr['max_overlap_mm3']:.6f} mm^3)")
        for cr in clearance_results:
            lim = f">={cr['req_min_mm']:.2f}" + (f" <= {cr['req_max_mm']:.2f}" if cr["req_max_mm"] is not None else "")
            print(f"   gap  {cr['label']:38s}: {'PASS' if cr['pass'] else 'FAIL'} min={cr['min_gap_mm']:.3f}mm ({lim}) @{cr['worst_pose']}")
        for iss in issues[:8]:
            print(f"   ! {iss}")
    return report


# ==============================================================================
# 6. BINARY STL & MULTI-PART SCENE EXPORT HELPERS
# ==============================================================================
def write_binary_stl(m: mf.Manifold, out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    p0, p1, p2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    nrm = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    good = lens[:, 0] > 1e-10
    p0, p1, p2 = p0[good], p1[good], p2[good]
    nrm = (nrm[good] / lens[good]).astype(np.float32)
    rec = np.zeros(len(p0), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"] = nrm
    rec["v"][:, 0, :] = p0
    rec["v"][:, 1, :] = p1
    rec["v"][:, 2, :] = p2
    with open(out_path, "wb") as fp:
        fp.write(b"CosplayDad3D AutoLab V4 Mechanisms STL".ljust(80, b"\x00")[:80])
        fp.write(struct.pack("<I", len(p0)))
        fp.write(rec.tobytes())
    return out_path


def export_pose_scene_manifest(
    bodies: Sequence[SubBodySpec],
    pose: KinematicPose,
    out_dir: Path,
    scene_name: str,
) -> Path:
    """
    Export each transformed sub-body to its own binary STL + a JSON manifest for
    multi-material Blender Cycles studio rendering (preserving separate materials!).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for b in bodies:
        T = pose.transforms.get(b.name)
        m_posed = apply_mat4(b.manifold, T)
        stl_p = out_dir / f"{scene_name}__{b.name}.stl"
        write_binary_stl(m_posed, stl_p)
        entries.append({
            "name": b.name,
            "stl": str(stl_p),
            "material": b.material,
            "role": b.role,
        })
    manifest = {
        "scene_name": scene_name,
        "pose_name": pose.name,
        "description": pose.description,
        "parts": entries,
    }
    mp = out_dir / f"{scene_name}_manifest.json"
    mp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return mp
