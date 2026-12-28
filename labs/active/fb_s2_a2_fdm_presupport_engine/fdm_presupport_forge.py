#!/usr/bin/env python3
"""
Procedural FDM Presupport Generator v1 (`fdm_presupport_forge.py`)
==================================================================
Generates engineered, 2-manifold (`0/0/0/1`), self-supporting (`<= 42 deg`)
sacrificial FDM support trees for 28-32 mm miniatures printed on 0.2 mm (and
0.4 mm) nozzles with Bambu Studio slicer supports turned OFF (`enable_support=0`).

Pipeline Stages:
  1. `optimize_mini_tilt`     : Evaluates backward tilt candidates (0, 30, 35, 40, 45 deg)
                                with automatic/custom Front/Face/Chest keep-out zones.
  2. `detect_overhang_islands`: Exact Z-slice layer-growth simulator catching all local
                                Z-minima floating islands & steep overhangs (>45 deg),
                                strictly respecting keep-out zones and flagging any
                                inescapable front islands for split-kit conversion.
  3. `build_fdm_presupports`  : Synthesizes collision-free tapered trunks (1.6-2.4 mm),
                                merged branching arms (1.1-1.5 mm), Z=0 base pads
                                (3.0-5.0 mm x 0.6 mm), breakaway contact cones/nubs
                                (0.45-0.60 mm tip + micro-neck pinch or Z-gap), and
                                printable diagonal cross-bracing on tall trunks (>18 mm).
  4. `export_dual_outputs`    : Ships BOTH `mini_unsupported.stl` AND `mini_presupported.3mf`
                                (standard `0.20mm Standard @BBL P2S` preset, supports OFF),
                                verifies via real Bambu Studio CLI (`acquire_bambu_cli_lock`),
                                checks mass ratio (<35%) & 0 keep-out contacts, and renders
                                a 4-panel orthographic contact-map diagnostic PNG.
"""

from __future__ import annotations

import json
import math
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon, Rectangle
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.bambu_slice_qa import (
    audit_3mf_bambu_warnings,
    audit_manifold_bambu_warning,
    audit_stl_bambu_warning,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import export_watertight_stl


def safe_audit_3mf_bambu(path_3mf: Path, plate: int = 1, timeout: int = 45, retries: int = 2) -> Dict[str, Any]:
    """Retry-resilient wrapper around `audit_3mf_bambu_warnings` defending against transient Windows CLI hangs."""
    last_err = ""
    for attempt in range(max(1, retries + 1)):
        try:
            return audit_3mf_bambu_warnings(path_3mf, plate=plate, timeout=timeout, retries=1)
        except subprocess.TimeoutExpired as exc:
            last_err = f"SLICER_TIMEOUT({timeout}s): {exc}"
            if attempt < retries:
                time.sleep(1.5)
    return {"ok": False, "slicer_error": True, "warnings": [{"plate": plate, "warning_message": last_err}]}


def safe_audit_stl_bambu(stl_path: Path, label: str, timeout: int = 45, retries: int = 2) -> str:
    """Retry-resilient wrapper around `audit_stl_bambu_warning`."""
    for attempt in range(max(1, retries + 1)):
        try:
            return audit_stl_bambu_warning(stl_path, label=label, verify_runs=1, timeout=timeout)
        except subprocess.TimeoutExpired:
            if attempt < retries:
                time.sleep(1.5)
            else:
                return f"SLICER_TIMEOUT({timeout}s)"
    return ""


def safe_audit_manifold_bambu(
    m: mf.Manifold,
    label: str,
    *,
    keep_largest_island: bool = True,
    timeout: int = 45,
    retries: int = 2,
) -> str:
    """Retry-resilient wrapper around `audit_manifold_bambu_warning`."""
    for attempt in range(max(1, retries + 1)):
        try:
            return audit_manifold_bambu_warning(
                m, label=label, keep_largest_island=keep_largest_island, verify_runs=1, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            if attempt < retries:
                time.sleep(1.5)
            else:
                return f"SLICER_TIMEOUT({timeout}s)"
    return ""


# ---------------------------------------------------------------------------
# 1. Configuration & Structured Data Models
# ---------------------------------------------------------------------------

@dataclass
class NozzleSpec:
    """Nozzle-specific tuning metadata & Bambu Studio print profile notes."""

    nozzle_mm: float = 0.2
    recommended_layer_height_mm: float = 0.08
    bambu_standard_preset: str = "0.20mm Standard @BBL P2S"
    walls: int = 3
    max_volumetric_speed_mm3s: float = 2.0
    notes: str = (
        "Presupported FDM miniature: print with slicer supports OFF (enable_support=0). "
        "Verified on 0.20mm Standard @BBL P2S; for peak 32mm detail switch nozzle to 0.2 mm "
        "(0.06-0.08 mm layer height, 3-4 walls, slow outer wall, max volumetric speed <= 2 mm3/s). "
        "Clip micro-neck nubs with flush cutters in < 5 minutes."
    )

    @classmethod
    def for_nozzle(cls, nozzle_mm: float) -> "NozzleSpec":
        if nozzle_mm <= 0.25:
            return cls(
                nozzle_mm=0.2,
                recommended_layer_height_mm=0.08,
                bambu_standard_preset="0.20mm Standard @BBL P2S",
                walls=4,
                max_volumetric_speed_mm3s=2.0,
            )
        return cls(
            nozzle_mm=0.4,
            recommended_layer_height_mm=0.12,
            bambu_standard_preset="0.20mm Standard @BBL P2S",
            walls=3,
            max_volumetric_speed_mm3s=12.0,
            notes=(
                "Presupported FDM miniature (0.4 mm nozzle profile): print with slicer supports OFF "
                "(enable_support=0) using 0.20mm Standard @BBL P2S (or 0.12 mm High Quality for fine "
                "detail, 3 walls, Arachne enabled). Remove supports with flush cutters in < 5 minutes."
            ),
        )


@dataclass
class PresupportConfig:
    """Master configuration for FDM presupport generation."""

    front_vector: Tuple[float, float, float] = (0.0, -1.0, 0.0)
    tilt_candidates_deg: Tuple[float, ...] = (0.0, 30.0, 35.0, 40.0, 45.0)
    overhang_threshold_deg: float = 45.0
    slice_step_mm: float = 0.20
    nozzle_mm: float = 0.2

    # Breakaway tip / contact geometry
    contact_mode: str = "micro_neck"  # "micro_neck" (default 0/0/0/1) or "z_gap"
    tip_diameter_mm: float = 0.56     # 0.45-0.60 mm spec
    neck_diameter_mm: float = 0.46    # 0.40-0.48 mm micro-neck pinch (0.46 mm verified clean on P2S!)
    neck_offset_mm: float = 0.50      # 0.5 mm below contact
    z_gap_mm: float = 0.10            # 0.08-0.12 mm when contact_mode == "z_gap"

    # Support tree geometry
    pad_diameter_mm: float = 3.80     # 3.0-5.0 mm spec
    pad_height_mm: float = 0.60
    trunk_base_diameter_mm: float = 2.00  # 1.6-2.4 mm spec
    trunk_top_diameter_mm: float = 1.65   # 1.6-2.4 mm spec
    branch_diameter_mm: float = 1.24      # 1.1-1.5 mm spec
    max_tree_angle_deg: float = 39.0      # strictly <= 42 deg!
    brace_height_threshold_mm: float = 18.0
    brace_diameter_mm: float = 0.94

    # Detection & clustering
    min_contact_spacing_mm: float = 3.0
    island_min_spacing_mm: float = 1.4
    min_overhang_patch_area_mm2: float = 0.45
    max_cantilever_mm: float = 1.15
    cluster_radius_mm: float = 7.5
    keepout_margin_mm: float = 1.45

    # Stability & verification
    add_base_cradle: bool = True
    add_pad_tie_bars: bool = True
    verify_bambu: bool = True
    max_adaptive_passes: int = 2
    max_support_mass_ratio: float = 0.35
    cylinder_segments: int = 16


@dataclass
class KeepOutZone:
    """
    Oriented 3D Bounding Box (OBB) protecting hero surfaces (face, chest, front armor)
    from support contact points and support tree branches.
    """

    name: str
    center: Tuple[float, float, float]
    axes: Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]
    half_extents: Tuple[float, float, float]

    def _arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        c = np.asarray(self.center, dtype=np.float64)
        R = np.asarray(self.axes, dtype=np.float64)  # columns are local X, Y, Z unit axes
        h = np.asarray(self.half_extents, dtype=np.float64)
        return c, R, h

    def transformed(self, rot_3x3: np.ndarray, translation: np.ndarray) -> "KeepOutZone":
        c, R, h = self._arrays()
        c_new = rot_3x3 @ c + translation
        R_new = rot_3x3 @ R
        return KeepOutZone(
            name=self.name,
            center=(float(c_new[0]), float(c_new[1]), float(c_new[2])),
            axes=(
                (float(R_new[0, 0]), float(R_new[0, 1]), float(R_new[0, 2])),
                (float(R_new[1, 0]), float(R_new[1, 1]), float(R_new[1, 2])),
                (float(R_new[2, 0]), float(R_new[2, 1]), float(R_new[2, 2])),
            ),
            half_extents=self.half_extents,
        )

    def local_coords(self, points: np.ndarray) -> np.ndarray:
        pts = np.atleast_2d(np.asarray(points, dtype=np.float64))
        c, R, _ = self._arrays()
        return (pts - c) @ R

    def signed_distance(self, points: np.ndarray) -> np.ndarray:
        """Exact signed distance from points to OBB (negative = inside, positive = outside)."""
        _, _, h = self._arrays()
        q = np.abs(self.local_coords(points)) - h
        outside = np.linalg.norm(np.maximum(q, 0.0), axis=1)
        inside = np.minimum(np.max(q, axis=1), 0.0)
        return outside + inside

    def contains(self, points: np.ndarray, margin: float = 0.0) -> np.ndarray:
        return self.signed_distance(points) <= float(margin)

    def corners_3d(self) -> np.ndarray:
        c, R, h = self._arrays()
        signs = np.array(
            [
                [-1, -1, -1],
                [1, -1, -1],
                [1, 1, -1],
                [-1, 1, -1],
                [-1, -1, 1],
                [1, -1, 1],
                [1, 1, 1],
                [-1, 1, 1],
            ],
            dtype=np.float64,
        )
        local = signs * h[None, :]
        return c[None, :] + local @ R.T

    @classmethod
    def auto_from_upright_mini(
        cls,
        tm: trimesh.Trimesh,
        front_vector: Tuple[float, float, float] = (0.0, -1.0, 0.0),
    ) -> List["KeepOutZone"]:
        """
        Derive anatomically grounded Face/Head and Chest/Front-Torso keep-out OBBs
        in upright miniature space (`Z=0` base, facing `front_vector`).
        """
        v = np.asarray(tm.vertices, dtype=np.float64)
        zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
        H = max(zmax - zmin, 1.0)

        f_vec = np.asarray(front_vector, dtype=np.float64)
        f_vec[2] = 0.0
        fn = float(np.linalg.norm(f_vec))
        f_dir = f_vec / fn if fn > 1e-9 else np.array([0.0, -1.0, 0.0])
        up = np.array([0.0, 0.0, 1.0])
        right = np.cross(f_dir, up)
        right = right / max(float(np.linalg.norm(right)), 1e-9)

        # Axes matrix: col0 = right, col1 = front_dir, col2 = up
        R = np.column_stack([right, f_dir, up])
        v_r = v @ right
        v_f = v @ f_dir
        v_z = v[:, 2]

        # Robust torso/head core centerline using upper-body vertices
        core_mask = (v_z >= zmin + 0.35 * H) & (v_z <= zmin + 0.95 * H)
        if not np.any(core_mask):
            core_mask = np.ones(len(v), dtype=bool)
        r_center = float(np.median(v_r[core_mask]))
        f_center = float(np.median(v_f[core_mask]))

        total_w = float(v_r.max() - v_r.min())
        core_strip = np.abs(v_r - r_center) <= min(6.2, 0.28 * total_w)

        zones: List[KeepOutZone] = []

        # 1) Face / Head Front-Surface Keep-Out Box (upper 64%-99% height, front 3.6 mm envelope ONLY!)
        head_mask = core_strip & (v_z >= zmin + 0.64 * H) & (v_z <= zmin + 0.99 * H)
        if np.any(head_mask):
            f_head_max = float(np.percentile(v_f[head_mask], 99))
            r_head_half = min(
                5.4,
                max(3.0, 0.48 * float(np.percentile(v_r[head_mask], 94) - np.percentile(v_r[head_mask], 6))),
            )
        else:
            f_head_max = f_center + 4.5
            r_head_half = 4.2

        f_back_face = f_head_max - 3.6
        f_front_face = f_head_max + 1.2
        z0_face, z1_face = zmin + 0.64 * H, zmin + 0.99 * H
        c_face = (
            r_center * right
            + 0.5 * (f_back_face + f_front_face) * f_dir
            + 0.5 * (z0_face + z1_face) * up
        )
        zones.append(
            cls(
                name="face_front_keepout",
                center=(float(c_face[0]), float(c_face[1]), float(c_face[2])),
                axes=(
                    (float(R[0, 0]), float(R[0, 1]), float(R[0, 2])),
                    (float(R[1, 0]), float(R[1, 1]), float(R[1, 2])),
                    (float(R[2, 0]), float(R[2, 1]), float(R[2, 2])),
                ),
                half_extents=(
                    float(r_head_half),
                    float(0.5 * (f_front_face - f_back_face)),
                    float(0.5 * (z1_face - z0_face)),
                ),
            )
        )

        # 2) Chest / Front-Torso Surface Keep-Out Box (36%-66% height, front 3.0 mm envelope ONLY!)
        chest_mask = core_strip & (v_z >= zmin + 0.36 * H) & (v_z <= zmin + 0.66 * H)
        if np.any(chest_mask):
            f_chest_max = float(np.percentile(v_f[chest_mask], 98))
            r_chest_half = min(
                5.0,
                max(2.8, 0.44 * float(np.percentile(v_r[chest_mask], 92) - np.percentile(v_r[chest_mask], 8))),
            )
        else:
            f_chest_max = f_center + 4.0
            r_chest_half = 4.0

        f_back_chest = f_chest_max - 3.0
        f_front_chest = f_chest_max + 1.0
        z0_chest, z1_chest = zmin + 0.36 * H, zmin + 0.66 * H
        c_chest = (
            r_center * right
            + 0.5 * (f_back_chest + f_front_chest) * f_dir
            + 0.5 * (z0_chest + z1_chest) * up
        )
        zones.append(
            cls(
                name="chest_front_keepout",
                center=(float(c_chest[0]), float(c_chest[1]), float(c_chest[2])),
                axes=(
                    (float(R[0, 0]), float(R[0, 1]), float(R[0, 2])),
                    (float(R[1, 0]), float(R[1, 1]), float(R[1, 2])),
                    (float(R[2, 0]), float(R[2, 1]), float(R[2, 2])),
                ),
                half_extents=(
                    float(r_chest_half),
                    float(0.5 * (f_front_chest - f_back_chest)),
                    float(0.5 * (z1_chest - z0_chest)),
                ),
            )
        )
        return zones


@dataclass
class TiltCandidateMetrics:
    tilt_deg: float
    score: float
    front_overhang_area_mm2: float
    front_island_count: int
    total_steep_overhang_mm2: float
    rear_safe_landing_ratio: float
    tilted_height_mm: float


@dataclass
class TiltOptimizationResult:
    optimal_tilt_deg: float
    candidates: List[TiltCandidateMetrics]
    rotation_matrix: List[List[float]]
    translation: Tuple[float, float, float]
    tilted_manifold: mf.Manifold
    tilted_trimesh: trimesh.Trimesh
    keepout_zones: List[KeepOutZone]
    front_overhang_before_mm2: float
    front_overhang_after_mm2: float
    split_kit_warning: bool = False
    split_kit_reason: str = ""


@dataclass
class SupportContact:
    contact_id: int
    point: Tuple[float, float, float]
    normal: Tuple[float, float, float]
    kind: str  # "island", "overhang", "base_cradle", "adaptive"
    area_mm2: float = 0.0
    local_thickness_mm: float = 2.0
    keepout_clearance_mm: float = 99.0
    in_keepout: bool = False


@dataclass
class OverhangDetectionResult:
    contacts: List[SupportContact]
    inescapable_front_islands: List[Dict[str, Any]]
    split_kit_recommended: bool
    island_count: int
    overhang_contact_count: int
    base_cradle_count: int


@dataclass
class SupportTreeSegment:
    p0: Tuple[float, float, float]
    p1: Tuple[float, float, float]
    r0: float
    r1: float
    kind: str  # "pad", "chamfer", "trunk", "branch", "shoulder", "neck", "nub", "brace", "tie_bar"
    trunk_id: int = -1
    contact_id: int = -1
    angle_from_vertical_deg: float = 0.0


@dataclass
class SupportTree:
    segments: List[SupportTreeSegment]
    contacts: List[SupportContact]
    trunk_heights_mm: Dict[int, float]
    braced_trunk_ids: List[int]
    tall_trunk_ids: List[int]
    support_manifold: mf.Manifold
    combined_manifold: mf.Manifold
    max_tree_angle_deg: float
    support_volume_mm3: float
    mini_volume_mm3: float
    support_mass_ratio: float
    tree_segments_in_keepout: int
    contacts_in_keepout: int
    min_keepout_clearance_mm: float


@dataclass
class PresupportResult:
    name: str
    tilt: TiltOptimizationResult
    detection: OverhangDetectionResult
    tree: SupportTree
    nozzle_spec: NozzleSpec
    unsupported_stl: Optional[Path] = None
    presupported_stl: Optional[Path] = None
    supports_only_stl: Optional[Path] = None
    presupported_3mf: Optional[Path] = None
    contact_map_png: Optional[Path] = None
    report_json: Optional[Path] = None
    bambu_presupported_ok: Optional[bool] = None
    bambu_presupported_warnings: List[str] = field(default_factory=list)
    bambu_supports_only_ok: Optional[bool] = None
    plate_audit_ok: Optional[bool] = None
    plate_audit_failures: List[str] = field(default_factory=list)
    watertight_presupported: Optional[Dict[str, Any]] = None
    watertight_unsupported: Optional[Dict[str, Any]] = None
    support_mesh_overhang_gt45_pct: float = 0.0
    adaptive_passes_used: int = 0


# ---------------------------------------------------------------------------
# 2. Geometry Helpers (Rotations, Mesh Conversion, Keep-Out Math)
# ---------------------------------------------------------------------------

def manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    trimesh.repair.fix_normals(tm)
    return tm


def trimesh_to_manifold(tm: trimesh.Trimesh) -> mf.Manifold:
    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def _rodrigues(axis: np.ndarray, angle_rad: float) -> np.ndarray:
    a = np.asarray(axis, dtype=np.float64)
    a = a / max(float(np.linalg.norm(a)), 1e-12)
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    K = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]], dtype=np.float64)
    return np.eye(3) + s * K + (1.0 - c) * (K @ K)


def backward_tilt_rotation(tilt_deg: float, front_vector: Tuple[float, float, float]) -> np.ndarray:
    """
    Build the 3x3 rotation matrix tilting a miniature backward by `tilt_deg`
    so `front_vector` pitches UPWARD toward +Z and top (+Z) leans toward `-front_vector`.
    """
    f = np.asarray(front_vector, dtype=np.float64)
    f[2] = 0.0
    fn = float(np.linalg.norm(f))
    f_dir = f / fn if fn > 1e-9 else np.array([0.0, -1.0, 0.0])
    up = np.array([0.0, 0.0, 1.0])
    # right_axis = cross(front, up). Rotating +tilt around right_axis pitches front -> +Z!
    # Check: front=(0,-1,0), up=(0,0,1) -> right=(-1,0,0) -> +tilt around -X == -tilt around +X!
    right_axis = np.cross(f_dir, up)
    return _rodrigues(right_axis, math.radians(float(tilt_deg)))


def transform_manifold_affine(m: mf.Manifold, rot_3x3: np.ndarray, translation: np.ndarray) -> mf.Manifold:
    mat3x4 = np.zeros((3, 4), dtype=np.float64)
    mat3x4[:, :3] = rot_3x3
    mat3x4[:, 3] = translation
    return m.transform(mat3x4.tolist())


def min_keepout_distance(points: np.ndarray, zones: Sequence[KeepOutZone]) -> np.ndarray:
    pts = np.atleast_2d(np.asarray(points, dtype=np.float64))
    if not zones:
        return np.full(len(pts), 999.0, dtype=np.float64)
    dists = np.column_stack([z.signed_distance(pts) for z in zones])
    return np.min(dists, axis=1)


def points_in_keepout(points: np.ndarray, zones: Sequence[KeepOutZone], margin: float = 0.0) -> np.ndarray:
    return min_keepout_distance(points, zones) <= float(margin)


def _cs_to_shapely_polys(cs: mf.CrossSection, min_area: float = 0.005) -> List[Polygon]:
    outers: List[Polygon] = []
    holes: List[Polygon] = []
    for pts in cs.to_polygons():
        if len(pts) < 3:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area > min_area:
            p = Polygon(pts).buffer(0)
            if not p.is_empty and p.area > min_area:
                outers.append(p)
        elif area < -min_area:
            h = Polygon(pts[::-1]).buffer(0)
            if not h.is_empty:
                holes.append(h)
    if not outers:
        return []
    u = unary_union(outers)
    if holes:
        u = u.difference(unary_union(holes))
    u = u.buffer(0)
    if u.is_empty:
        return []
    if u.geom_type == "Polygon":
        return [u] if u.area > min_area else []
    return [g for g in getattr(u, "geoms", []) if g.geom_type == "Polygon" and g.area > min_area]


def _polygon_list_union(polys: Sequence[Polygon]):
    if not polys:
        return Polygon()
    return unary_union(list(polys)).buffer(0)


def _segment_angle_from_vertical_deg(p0: np.ndarray, p1: np.ndarray) -> float:
    d = np.asarray(p1, dtype=np.float64) - np.asarray(p0, dtype=np.float64)
    dz = abs(float(d[2]))
    dxy = float(math.hypot(float(d[0]), float(d[1])))
    if dz < 1e-9 and dxy < 1e-9:
        return 0.0
    return math.degrees(math.atan2(dxy, max(dz, 1e-9)))


def _make_frustum(
    p0: np.ndarray,
    p1: np.ndarray,
    r0: float,
    r1: float,
    segs: int = 16,
    cap_start: bool = True,
    cap_end: bool = True,
) -> mf.Manifold:
    """Build an exact oriented tapered cylinder (with optional spherical elbow caps)."""
    p0 = np.asarray(p0, dtype=np.float64)
    p1 = np.asarray(p1, dtype=np.float64)
    vec = p1 - p0
    length = float(np.linalg.norm(vec))
    if length < 1e-5:
        return mf.Manifold.sphere(max(r0, r1), segs).translate(p0.tolist())

    cyl = mf.Manifold.cylinder(length, float(r0), float(r1), segs)
    z_axis = np.array([0.0, 0.0, 1.0])
    d = vec / length
    dot = float(np.clip(np.dot(z_axis, d), -1.0, 1.0))
    if dot > 1.0 - 1e-9:
        R = np.eye(3)
    elif dot < -1.0 + 1e-9:
        R = np.diag([1.0, -1.0, -1.0])
    else:
        axis = np.cross(z_axis, d)
        angle = math.acos(dot)
        R = _rodrigues(axis, angle)

    parts = [transform_manifold_affine(cyl, R, p0)]
    if cap_start and p0[2] > 0.05:
        parts.append(mf.Manifold.sphere(float(r0), max(10, segs - 2)).translate(p0.tolist()))
    if cap_end:
        parts.append(mf.Manifold.sphere(float(r1), max(10, segs - 2)).translate(p1.tolist()))
    if len(parts) == 1:
        return parts[0]
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


# ---------------------------------------------------------------------------
# 3. Step 1 — Orientation Optimizer (`optimize_mini_tilt`)
# ---------------------------------------------------------------------------

def _quick_front_island_count(m: mf.Manifold, zones: Sequence[KeepOutZone], dz: float = 0.45) -> int:
    bb = m.bounding_box()
    z0, z1 = float(bb[2]), float(bb[5])
    if z1 - z0 < dz * 2:
        return 0
    zs = np.arange(z0 + 0.35, z1 - 0.15, dz)
    prev_u = _polygon_list_union(_cs_to_shapely_polys(m.slice(z0 + 0.08)))
    front_islands = 0
    for z in zs:
        polys = _cs_to_shapely_polys(m.slice(float(z)), min_area=0.04)
        for p in polys:
            if prev_u.is_empty or p.intersection(prev_u.buffer(0.06)).is_empty:
                rp = p.representative_point()
                pt = np.array([[rp.x, rp.y, float(z)]])
                if bool(points_in_keepout(pt, zones, margin=0.25)[0]):
                    front_islands += 1
        prev_u = _polygon_list_union(polys)
    return front_islands


def optimize_mini_tilt(
    mini_input: mf.Manifold | trimesh.Trimesh | Path,
    config: Optional[PresupportConfig] = None,
    keepout_zones: Optional[Sequence[KeepOutZone]] = None,
) -> TiltOptimizationResult:
    """
    Step 1: Evaluate backward tilt candidates (`0, 30, 35, 40, 45 deg`) scoring
    front/face overhang elimination vs rear/cape/base support landing quality,
    and return the optimal tilted miniature with transformed keep-out zones.
    """
    cfg = config or PresupportConfig()

    if isinstance(mini_input, Path):
        tm_raw = trimesh.load(str(mini_input), force="mesh")
        m_raw = trimesh_to_manifold(tm_raw)
    elif isinstance(mini_input, trimesh.Trimesh):
        m_raw = trimesh_to_manifold(mini_input)
    else:
        m_raw = mini_input

    # Ground upright mini at Z=0 and center XY before optimization
    bb0 = m_raw.bounding_box()
    m_upright = m_raw.translate(
        [
            -0.5 * (float(bb0[0]) + float(bb0[3])),
            -0.5 * (float(bb0[1]) + float(bb0[4])),
            -float(bb0[2]),
        ]
    )
    tm_upright = manifold_to_trimesh(m_upright)

    zones_upright = (
        list(keepout_zones)
        if keepout_zones is not None
        else KeepOutZone.auto_from_upright_mini(tm_upright, cfg.front_vector)
    )

    sin_oh = math.sin(math.radians(cfg.overhang_threshold_deg))
    sin_steep = math.sin(math.radians(52.0))

    candidates: List[TiltCandidateMetrics] = []
    candidate_states: List[Tuple[float, np.ndarray, np.ndarray, mf.Manifold, trimesh.Trimesh, List[KeepOutZone]]] = []
    front_oh_0 = 0.0

    f_vec = np.asarray(cfg.front_vector, dtype=np.float64)
    f_vec[2] = 0.0
    f_dir = f_vec / max(float(np.linalg.norm(f_vec)), 1e-9)

    for tilt_deg in cfg.tilt_candidates_deg:
        R = backward_tilt_rotation(tilt_deg, cfg.front_vector)
        m_rot = transform_manifold_affine(m_upright, R, np.zeros(3))
        bb = m_rot.bounding_box()
        shift = np.array(
            [
                -0.5 * (float(bb[0]) + float(bb[3])),
                -0.5 * (float(bb[1]) + float(bb[4])),
                -float(bb[2]),
            ],
            dtype=np.float64,
        )
        m_tilted = m_rot.translate(shift.tolist())
        tm_tilted = manifold_to_trimesh(m_tilted)
        zones_tilted = [z.transformed(R, shift) for z in zones_upright]

        ctrs = tm_tilted.triangles_center
        normals = tm_tilted.face_normals
        areas = tm_tilted.area_faces
        tot_area = max(float(areas.sum()), 1e-6)

        # Rotate normals back to upright frame to distinguish true front-facing hero detail
        # from rear/back surfaces & tilted base underside!
        n_orig = (R.T @ normals.T).T
        front_or_down_orig = (n_orig @ f_dir) >= -0.25

        above_bed = ctrs[:, 2] > 0.35
        oh_mask = above_bed & (normals[:, 2] < -sin_oh)
        steep_mask = above_bed & (normals[:, 2] < -sin_steep)

        in_ko = points_in_keepout(ctrs, zones_tilted, margin=0.20) & front_or_down_orig
        front_oh_area = float(areas[oh_mask & in_ko].sum())
        tot_oh_area = float(areas[oh_mask].sum())
        steep_oh_area = float(areas[steep_mask].sum())
        rear_safe_ratio = (
            float(areas[oh_mask & (~in_ko)].sum()) / tot_oh_area
            if tot_oh_area > 1e-6
            else 1.0
        )

        front_islands = _quick_front_island_count(m_tilted, zones_tilted, dz=0.45)
        tilted_h = float(m_tilted.bounding_box()[5] - m_tilted.bounding_box()[2])

        if abs(tilt_deg) < 1e-6:
            front_oh_0 = front_oh_area

        # Objective score (0-100):
        #   - Strongly prioritize zero front islands & eliminating front/face overhangs
        #   - Reward tilting front hero surfaces upward (30-45 deg shifts supports to back/cape/base!)
        #   - Keep severe (>52 deg) overhang area low (naturally favors 40-45 deg where base bottom <= 50 deg!)
        score = 92.0
        score -= 42.0 * front_islands
        score -= min(48.0, 2.8 * front_oh_area)
        score -= 22.0 * (1.0 - rear_safe_ratio)
        score -= 24.0 * (steep_oh_area / tot_area)
        # Front detail pitch-up quality bonus (tilting 35-45 deg pitches face/chest upward away from supports!)
        if tilt_deg >= 30.0 and front_islands == 0:
            pitch_up = math.sin(math.radians(min(45.0, tilt_deg)))
            score += 8.0 * pitch_up
        if tilt_deg > 42.0:
            score -= 0.45 * (tilt_deg - 42.0)
        score = max(0.0, min(100.0, score))

        candidates.append(
            TiltCandidateMetrics(
                tilt_deg=float(tilt_deg),
                score=round(float(score), 3),
                front_overhang_area_mm2=round(front_oh_area, 3),
                front_island_count=int(front_islands),
                total_steep_overhang_mm2=round(steep_oh_area, 3),
                rear_safe_landing_ratio=round(rear_safe_ratio, 4),
                tilted_height_mm=round(tilted_h, 2),
            )
        )
        candidate_states.append((score, R, shift, m_tilted, tm_tilted, zones_tilted))

    best_idx = int(np.argmax([c.score for c in candidates]))
    best_cand = candidates[best_idx]
    _, best_R, best_shift, best_m, best_tm, best_zones = candidate_states[best_idx]

    split_warn = best_cand.front_island_count > 0
    split_reason = (
        f"Optimal tilt ({best_cand.tilt_deg:.0f} deg) still has {best_cand.front_island_count} "
        f"floating island(s) inside front/face keep-out zone; consider split-kit separation."
        if split_warn
        else ""
    )

    return TiltOptimizationResult(
        optimal_tilt_deg=best_cand.tilt_deg,
        candidates=candidates,
        rotation_matrix=[[float(x) for x in row] for row in best_R],
        translation=(float(best_shift[0]), float(best_shift[1]), float(best_shift[2])),
        tilted_manifold=best_m,
        tilted_trimesh=best_tm,
        keepout_zones=best_zones,
        front_overhang_before_mm2=round(front_oh_0, 3),
        front_overhang_after_mm2=best_cand.front_overhang_area_mm2,
        split_kit_warning=split_warn,
        split_kit_reason=split_reason,
    )


# ---------------------------------------------------------------------------
# 4. Step 2 — Overhang & Floating-Island Detector (`detect_overhang_islands`)
# ---------------------------------------------------------------------------

def _raycast_underside_contact(
    tm: trimesh.Trimesh,
    xy: Tuple[float, float],
    z_hint: float,
    z_search_window: float = 0.85,
) -> Optional[Tuple[np.ndarray, np.ndarray, float]]:
    """
    Shoot a vertical ray upward from `(x, y, z_hint - z_search_window)` to snap onto
    the exact downward-facing mesh surface and also measure local vertical thickness
    so contact nub penetration never pokes through thin parts!
    """
    x, y = float(xy[0]), float(xy[1])
    z_origin = max(-1.0, float(z_hint) - z_search_window)
    origins = np.array([[x, y, z_origin]], dtype=np.float64)
    dirs = np.array([[0.0, 0.0, 1.0]], dtype=np.float64)
    locs, _, tri_ids = tm.ray.intersects_location(origins, dirs, multiple_hits=True)
    if len(locs) == 0:
        return None

    # Sort hits by ascending Z
    order = np.argsort(locs[:, 2])
    locs = locs[order]
    tri_ids = tri_ids[order]

    # Pick the lowest downward-facing entry hit near z_hint
    best_i = None
    best_dz = 999.0
    for idx, (loc, tid) in enumerate(zip(locs, tri_ids)):
        nz = float(tm.face_normals[tid][2])
        dz = abs(float(loc[2]) - float(z_hint))
        if nz < -0.05 and dz <= z_search_window + 0.65 and dz < best_dz:
            best_dz = dz
            best_i = idx

    if best_i is None:
        # Fallback: closest hit near z_hint
        dzs = np.abs(locs[:, 2] - float(z_hint))
        ci = int(np.argmin(dzs))
        if dzs[ci] <= z_search_window + 0.65:
            best_i = ci
        else:
            return None

    p_hit = locs[best_i]
    n_hit = tm.face_normals[tri_ids[best_i]]
    # Find the next upward exit hit to estimate exact local Z thickness
    thickness = 3.0
    if best_i + 1 < len(locs):
        thickness = max(0.35, float(locs[best_i + 1, 2] - p_hit[2]))
    return p_hit, n_hit, thickness


def _find_safe_point_in_poly(
    poly: Polygon,
    tm: trimesh.Trimesh,
    z_val: float,
    zones: Sequence[KeepOutZone],
    margin: float,
    preferred_xy: Tuple[float, float],
) -> Optional[Tuple[np.ndarray, np.ndarray, float, float]]:
    """
    Try `preferred_xy` first; if it falls inside a keep-out zone, probe candidate
    points within `poly` to see if the overhang can be supported cleanly outside
    the keep-out zone without leaving any front scar.
    """
    candidates_xy: List[Tuple[float, float]] = [preferred_xy]
    rp = poly.representative_point()
    candidates_xy.append((float(rp.x), float(rp.y)))

    minx, miny, maxx, maxy = poly.bounds
    if maxx - minx > 0.25 or maxy - miny > 0.25:
        for gx in np.linspace(minx, maxx, 5):
            for gy in np.linspace(miny, maxy, 5):
                if poly.contains(Point(float(gx), float(gy))):
                    candidates_xy.append((float(gx), float(gy)))

    best_safe = None
    best_dist_to_pref = 1e9
    for xy in candidates_xy:
        hit = _raycast_underside_contact(tm, xy, z_val)
        if hit is None:
            continue
        p_hit, n_hit, thick = hit
        if p_hit[2] < 0.45:
            continue
        clr = float(min_keepout_distance(p_hit[None, :], zones)[0])
        if clr > margin:
            d_pref = math.hypot(xy[0] - preferred_xy[0], xy[1] - preferred_xy[1])
            if d_pref < best_dist_to_pref:
                best_dist_to_pref = d_pref
                best_safe = (p_hit, n_hit, thick, clr)
    return best_safe


def _is_too_close(
    pt: np.ndarray,
    existing: Sequence[SupportContact],
    xy_thresh: float,
    z_thresh: float,
) -> bool:
    for c in existing:
        dx = float(pt[0]) - c.point[0]
        dy = float(pt[1]) - c.point[1]
        dz = abs(float(pt[2]) - c.point[2])
        if dz <= z_thresh and math.hypot(dx, dy) < xy_thresh:
            return True
    return False


def detect_overhang_islands(
    mini_manifold: mf.Manifold,
    mini_trimesh: trimesh.Trimesh,
    keepout_zones: Sequence[KeepOutZone],
    config: Optional[PresupportConfig] = None,
    *,
    tilt_deg: float = 35.0,
    spacing_scale: float = 1.0,
    overhang_deg_override: Optional[float] = None,
) -> OverhangDetectionResult:
    """
    Step 2: Exact bottom-up `0.20 mm` Z-slice FDM layer-growth simulator detecting:
      - All true local Z-minima floating islands (hands, lanterns, weapon tips, claws, capes, chin)
      - Steep unsupported overhangs & cantilevers (`> 45 deg` from vertical)
      - Tilted-base rear/rim stabilizer cradle anchors (when `tilt_deg >= 15 deg`)
    Strictly enforces zero contacts inside `keepout_zones` and flags any inescapable
    front floating island for split-kit conversion.
    """
    cfg = config or PresupportConfig()
    oh_deg = float(overhang_deg_override if overhang_deg_override is not None else cfg.overhang_threshold_deg)
    dz = float(cfg.slice_step_mm)
    dr = dz * math.tan(math.radians(oh_deg))

    bb = mini_manifold.bounding_box()
    zmin, zmax = float(bb[2]), float(bb[5])
    zs = np.arange(zmin + dz, zmax - 0.12, dz)

    contacts: List[SupportContact] = []
    inescapable_front_islands: List[Dict[str, Any]] = []
    next_cid = 0

    bed_polys = _cs_to_shapely_polys(mini_manifold.slice(zmin + 0.06), min_area=0.005)
    prev_slice_u = _polygon_list_union(bed_polys)
    supported_u = prev_slice_u

    xy_spacing = max(1.5, cfg.min_contact_spacing_mm * spacing_scale)
    isl_spacing = max(0.9, cfg.island_min_spacing_mm * spacing_scale)
    cantilever_lim = max(0.65, cfg.max_cantilever_mm * spacing_scale)
    patch_area_lim = max(0.18, cfg.min_overhang_patch_area_mm2 * (spacing_scale ** 2))

    # Optional Base-Edge Stabilizer Cradle for tilted miniatures:
    # Anchors the underside rim of the tilted base early so Z0 contact & stability are rock solid!
    base_cradle_count = 0
    if cfg.add_base_cradle and tilt_deg >= 15.0:
        # Sample underside triangles belonging to the tilted base bottom (large flat downward slope
        # whose normal matches rotated (0,0,-1), within the lower 45% of height).
        R_expected = backward_tilt_rotation(tilt_deg, cfg.front_vector)
        base_n_expected = R_expected @ np.array([0.0, 0.0, -1.0])
        ctrs = mini_trimesh.triangles_center
        fn = mini_trimesh.face_normals
        dot_base = fn @ base_n_expected
        base_face_mask = (dot_base > 0.92) & (ctrs[:, 2] >= 1.2) & (ctrs[:, 2] <= min(16.0, 0.55 * (zmax - zmin)))
        if np.any(base_face_mask):
            bpts = ctrs[base_face_mask]
            # Pick 4 well-spread perimeter/cradle points on the tilted base underside:
            # left-low, right-low, center-mid, and highest front-underside tip!
            cx_b = float(np.median(bpts[:, 0]))
            z_lo, z_hi = float(bpts[:, 2].min()), float(bpts[:, 2].max())
            target_selectors = [
                # Left mid-lower rim
                lambda p: -p[:, 0] - 0.35 * np.abs(p[:, 2] - (z_lo + 0.40 * (z_hi - z_lo))),
                # Right mid-lower rim
                lambda p: +p[:, 0] - 0.35 * np.abs(p[:, 2] - (z_lo + 0.40 * (z_hi - z_lo))),
                # Highest underside rim (front edge of tilted base!)
                lambda p: +p[:, 2] - 0.20 * np.abs(p[:, 0] - cx_b),
                # Center-upper underside brace
                lambda p: -np.abs(p[:, 0] - cx_b) - 0.6 * np.abs(p[:, 2] - (z_lo + 0.65 * (z_hi - z_lo))),
            ]
            for sel_fn in target_selectors:
                scores = sel_fn(bpts)
                idx = int(np.argmax(scores))
                cand_xy = (float(bpts[idx, 0]), float(bpts[idx, 1]))
                cand_z = float(bpts[idx, 2])
                hit = _raycast_underside_contact(mini_trimesh, cand_xy, cand_z)
                if hit is None:
                    continue
                p_hit, n_hit, thick = hit
                clr = float(min_keepout_distance(p_hit[None, :], keepout_zones)[0])
                if clr <= cfg.keepout_margin_mm:
                    continue
                if _is_too_close(p_hit, contacts, xy_thresh=4.5, z_thresh=4.0):
                    continue
                contacts.append(
                    SupportContact(
                        contact_id=next_cid,
                        point=(float(p_hit[0]), float(p_hit[1]), float(p_hit[2])),
                        normal=(float(n_hit[0]), float(n_hit[1]), float(n_hit[2])),
                        kind="base_cradle",
                        area_mm2=6.0,
                        local_thickness_mm=round(thick, 3),
                        keepout_clearance_mm=round(clr, 3),
                        in_keepout=False,
                    )
                )
                next_cid += 1
                base_cradle_count += 1

    # Also build a lookup of base_cradle disks by Z so the layer simulator knows they support the base!
    cradle_by_layer: Dict[int, List[Point]] = {}
    for c in contacts:
        lk = int(round((c.point[2] - zmin) / dz))
        cradle_by_layer.setdefault(lk, []).append(Point(c.point[0], c.point[1]))

    base_n_expected = (
        backward_tilt_rotation(tilt_deg, cfg.front_vector) @ np.array([0.0, 0.0, -1.0])
        if tilt_deg >= 15.0
        else np.array([0.0, 0.0, -1.0])
    )

    island_count = 0
    overhang_count = 0

    for k, z_val in enumerate(zs, start=1):
        z_f = float(z_val)
        polys_k = _cs_to_shapely_polys(mini_manifold.slice(z_f), min_area=0.008)
        if not polys_k:
            prev_slice_u = Polygon()
            supported_u = Polygon()
            continue

        self_supported_k = supported_u.buffer(dr) if not supported_u.is_empty else Polygon()
        new_support_disks: List[Polygon] = []

        if k in cradle_by_layer:
            for pt in cradle_by_layer[k]:
                new_support_disks.append(pt.buffer(2.2))

        for comp in polys_k:
            # --- Case A: True Local Z-Minimum Floating Island ---
            touches_prev = (not prev_slice_u.is_empty) and (not comp.intersection(prev_slice_u.buffer(0.04)).is_empty)
            if not touches_prev:
                rp = comp.representative_point()
                pref_xy = (float(rp.x), float(rp.y))
                safe = _find_safe_point_in_poly(
                    comp, mini_trimesh, z_f, keepout_zones, cfg.keepout_margin_mm, pref_xy
                )
                if safe is None:
                    # Check if this island actually fell inside keep-out zone -> flag for split-kit!
                    hit_raw = _raycast_underside_contact(mini_trimesh, pref_xy, z_f)
                    if hit_raw is not None:
                        p_raw = hit_raw[0]
                        clr_raw = float(min_keepout_distance(p_raw[None, :], keepout_zones)[0])
                        if clr_raw <= cfg.keepout_margin_mm:
                            inescapable_front_islands.append(
                                {
                                    "point": [round(float(p_raw[0]), 2), round(float(p_raw[1]), 2), round(float(p_raw[2]), 2)],
                                    "area_mm2": round(float(comp.area), 3),
                                    "keepout_signed_dist_mm": round(clr_raw, 3),
                                    "reason": "Inescapable floating island inside front/face keep-out zone (split-kit recommended).",
                                }
                            )
                    continue

                p_hit, n_hit, thick, clr = safe
                if not _is_too_close(p_hit, contacts, xy_thresh=isl_spacing, z_thresh=1.2):
                    contacts.append(
                        SupportContact(
                            contact_id=next_cid,
                            point=(float(p_hit[0]), float(p_hit[1]), float(p_hit[2])),
                            normal=(float(n_hit[0]), float(n_hit[1]), float(n_hit[2])),
                            kind="island",
                            area_mm2=round(float(comp.area), 3),
                            local_thickness_mm=round(thick, 3),
                            keepout_clearance_mm=round(clr, 3),
                            in_keepout=False,
                        )
                    )
                    next_cid += 1
                    island_count += 1
                new_support_disks.append(Point(p_hit[0], p_hit[1]).buffer(1.45))
                continue

            # --- Case B: Steep Unsupported Cantilever / Overhang Lobe ---
            unsup = comp.difference(self_supported_k) if not self_supported_k.is_empty else comp
            if unsup.is_empty or unsup.area < patch_area_lim:
                continue

            lobes = (
                [unsup]
                if unsup.geom_type == "Polygon"
                else [g for g in getattr(unsup, "geoms", []) if g.geom_type == "Polygon"]
            )
            for lobe in lobes:
                if lobe.area < patch_area_lim:
                    continue
                # Measure max cantilever protrusion beyond self_supported_k
                if not self_supported_k.is_empty:
                    # Pick the vertex/point of lobe farthest from self_supported_k
                    coords = np.asarray(lobe.exterior.coords, dtype=np.float64)
                    dists = np.array([Point(c[0], c[1]).distance(self_supported_k) for c in coords])
                    max_d = float(dists.max()) if len(dists) else 0.0
                    if max_d < cantilever_lim and lobe.area < patch_area_lim * 3.0:
                        continue
                    far_xy = coords[int(np.argmax(dists))]
                    # Pull slightly inward toward lobe representative point so the nub sits cleanly inside solid
                    rp = lobe.representative_point()
                    pref_xy = (
                        float(0.55 * far_xy[0] + 0.45 * rp.x),
                        float(0.55 * far_xy[1] + 0.45 * rp.y),
                    )
                    if not lobe.contains(Point(pref_xy)):
                        pref_xy = (float(rp.x), float(rp.y))
                else:
                    rp = lobe.representative_point()
                    pref_xy = (float(rp.x), float(rp.y))

                safe = _find_safe_point_in_poly(
                    lobe, mini_trimesh, z_f, keepout_zones, cfg.keepout_margin_mm, pref_xy
                )
                if safe is None:
                    continue
                p_hit, n_hit, thick, clr = safe
                # For the planar tilted circular base underside (<= 50 deg slope at tilt >= 35 deg),
                # our base_cradle anchors already stabilize the rim; use lean 6.5 mm spacing so we
                # never blanket the base underside with redundant supports!
                is_planar_base_under = (
                    cfg.add_base_cradle
                    and tilt_deg >= 35.0
                    and float(np.dot(n_hit, base_n_expected)) > 0.94
                    and float(p_hit[2]) <= min(20.0, 0.60 * (zmax - zmin))
                )
                eff_xy_spacing = max(6.8, xy_spacing * 2.2) if is_planar_base_under else xy_spacing
                eff_z_spacing = 5.5 if is_planar_base_under else 2.2
                if _is_too_close(p_hit, contacts, xy_thresh=eff_xy_spacing, z_thresh=eff_z_spacing):
                    new_support_disks.append(Point(p_hit[0], p_hit[1]).buffer(2.8 if is_planar_base_under else 1.4))
                    continue

                contacts.append(
                    SupportContact(
                        contact_id=next_cid,
                        point=(float(p_hit[0]), float(p_hit[1]), float(p_hit[2])),
                        normal=(float(n_hit[0]), float(n_hit[1]), float(n_hit[2])),
                        kind="base_cradle" if is_planar_base_under else "overhang",
                        area_mm2=round(float(lobe.area), 3),
                        local_thickness_mm=round(thick, 3),
                        keepout_clearance_mm=round(clr, 3),
                        in_keepout=False,
                    )
                )
                next_cid += 1
                if is_planar_base_under:
                    base_cradle_count += 1
                else:
                    overhang_count += 1
                new_support_disks.append(Point(p_hit[0], p_hit[1]).buffer(3.0 if is_planar_base_under else 1.85))

        slice_u = _polygon_list_union(polys_k)
        if new_support_disks:
            sup_total = unary_union([self_supported_k] + new_support_disks).buffer(0)
        else:
            sup_total = self_supported_k
        supported_u = slice_u.intersection(sup_total).buffer(0) if not sup_total.is_empty else Polygon()
        prev_slice_u = slice_u

    return OverhangDetectionResult(
        contacts=contacts,
        inescapable_front_islands=inescapable_front_islands,
        split_kit_recommended=len(inescapable_front_islands) > 0,
        island_count=island_count,
        overhang_contact_count=overhang_count,
        base_cradle_count=base_cradle_count,
    )


# ---------------------------------------------------------------------------
# 5. Step 3 — Sacrificial FDM Support Tree Router (`build_fdm_presupports`)
# ---------------------------------------------------------------------------

class _SceneObstacleIndex:
    """Fast collision checker against miniature mesh (via 2D Z-slice cache + ray) & keep-out zones."""

    def __init__(self, mini_m: mf.Manifold, mini_tm: trimesh.Trimesh, zones: Sequence[KeepOutZone], cfg: PresupportConfig):
        self.tm = mini_tm
        self.zones = list(zones)
        self.cfg = cfg
        bb = mini_m.bounding_box()
        self.z_min = float(bb[2])
        self.z_max = float(bb[5])
        self.z_step = 0.80
        self.z_levels = np.arange(self.z_min + 0.05, self.z_max + 0.05, self.z_step)
        self.slice_polys: List[Any] = [
            _polygon_list_union(_cs_to_shapely_polys(mini_m.slice(float(z)), min_area=0.01))
            for z in self.z_levels
        ]
        # Z=0 bed contact footprint of the miniature
        self.bed_footprint = _polygon_list_union(_cs_to_shapely_polys(mini_m.slice(self.z_min + 0.08), min_area=0.01))

    def _slice_at_z(self, z: float):
        if z < self.z_min or z > self.z_max:
            return Polygon()
        idx = int(round((z - (self.z_min + 0.05)) / self.z_step))
        idx = max(0, min(len(self.slice_polys) - 1, idx))
        return self.slice_polys[idx]

    def point_clears_mini(self, p: np.ndarray, pad_mm: float = 0.45) -> bool:
        poly = self._slice_at_z(float(p[2]))
        if poly.is_empty:
            return True
        return Point(float(p[0]), float(p[1])).distance(poly) >= pad_mm

    def segment_is_clear(
        self,
        p0: np.ndarray,
        p1: np.ndarray,
        *,
        radius_mm: float = 0.60,
        ignore_near_pt: Optional[np.ndarray] = None,
        ignore_radius_mm: float = 1.60,
        check_mini: bool = True,
    ) -> bool:
        p0 = np.asarray(p0, dtype=np.float64)
        p1 = np.asarray(p1, dtype=np.float64)
        dist = float(np.linalg.norm(p1 - p0))
        n_samp = max(5, int(math.ceil(dist / 0.70)) + 1)
        ts = np.linspace(0.0, 1.0, n_samp)
        pts = p0[None, :] + ts[:, None] * (p1 - p0)[None, :]

        # Strict keep-out check along the ENTIRE segment!
        ko_margin = max(0.20, self.cfg.keepout_margin_mm * 0.65 + radius_mm * 0.5)
        if np.any(points_in_keepout(pts, self.zones, margin=ko_margin)):
            return False

        if not check_mini:
            return True

        for pt in pts:
            if ignore_near_pt is not None and float(np.linalg.norm(pt - ignore_near_pt)) <= ignore_radius_mm:
                continue
            if not self.point_clears_mini(pt, pad_mm=radius_mm + 0.22):
                return False
        return True

    def bed_point_is_clear(self, xy: Tuple[float, float], pad_r: float = 1.6) -> bool:
        pt3 = np.array([[xy[0], xy[1], 0.3]])
        if bool(points_in_keepout(pt3, self.zones, margin=self.cfg.keepout_margin_mm)[0]):
            return False
        if not self.bed_footprint.is_empty:
            if Point(xy[0], xy[1]).distance(self.bed_footprint) < 0.8:
                return False
        return True


def _find_clear_descent_entry(
    p_shoulder: np.ndarray,
    p_contact: np.ndarray,
    obs: _SceneObstacleIndex,
    cfg: PresupportConfig,
) -> Tuple[np.ndarray, Tuple[float, float], Optional[np.ndarray]]:
    """
    Determine whether `p_shoulder` drops straight down to the build plate cleanly,
    or needs an angled clearance elbow (`<= max_tree_angle_deg`) outward away from
    the mini body and front keep-out zone.

    Returns `(entry_pt, landing_xy, elbow_or_None)`.
    """
    r_branch = 0.5 * cfg.branch_diameter_mm
    foot_direct = np.array([p_shoulder[0], p_shoulder[1], 0.60], dtype=np.float64)
    if (
        obs.bed_point_is_clear((float(p_shoulder[0]), float(p_shoulder[1])))
        and obs.segment_is_clear(foot_direct, p_shoulder, radius_mm=r_branch, ignore_near_pt=p_contact, ignore_radius_mm=1.8)
    ):
        return p_shoulder, (float(p_shoulder[0]), float(p_shoulder[1])), None

    # Prefer routing outward radially & toward rear (-front_vector)
    f_dir = np.asarray(cfg.front_vector, dtype=np.float64)[:2]
    fn = float(np.linalg.norm(f_dir))
    rear_dir = -(f_dir / fn) if fn > 1e-9 else np.array([0.0, 1.0])
    rad_dir = np.array([p_shoulder[0], p_shoulder[1]], dtype=np.float64)
    rn = float(np.linalg.norm(rad_dir))
    base_dir = (rad_dir / rn) if rn > 1.0 else rear_dir
    base_ang = math.atan2(float(base_dir[1]), float(base_dir[0]))

    tan_max = math.tan(math.radians(min(38.0, cfg.max_tree_angle_deg - 1.0)))
    z_s = float(p_shoulder[2])

    # Search angles fanning away from base_dir and modest outward offsets
    angle_offsets = [0.0, 25.0, -25.0, 50.0, -50.0, 75.0, -75.0, 105.0, -105.0, 135.0, -135.0, 180.0]
    best_cand = None
    best_cost = 1e9

    for d_out in (2.2, 3.8, 5.5, 7.5, 10.0, 13.0):
        dz_needed = d_out / tan_max
        z_elbow = z_s - dz_needed
        if z_elbow < 0.85:
            continue
        for a_deg in angle_offsets:
            ang = base_ang + math.radians(a_deg)
            ex = float(p_shoulder[0]) + d_out * math.cos(ang)
            ey = float(p_shoulder[1]) + d_out * math.sin(ang)
            p_elbow = np.array([ex, ey, z_elbow], dtype=np.float64)
            p_foot = np.array([ex, ey, 0.60], dtype=np.float64)
            if not obs.bed_point_is_clear((ex, ey)):
                continue
            if not obs.segment_is_clear(p_elbow, p_shoulder, radius_mm=r_branch, ignore_near_pt=p_contact, ignore_radius_mm=1.8):
                continue
            if not obs.segment_is_clear(p_foot, p_elbow, radius_mm=0.5 * cfg.trunk_top_diameter_mm):
                continue
            # Prefer shorter detour and rear-biased routing
            rear_dot = math.cos(ang) * float(rear_dir[0]) + math.sin(ang) * float(rear_dir[1])
            cost = d_out - 0.8 * rear_dot
            if cost < best_cost:
                best_cost = cost
                best_cand = (p_elbow, (ex, ey), p_elbow)
        if best_cand is not None:
            return best_cand

    # Fallback: straight drop to build plate (keep-out still enforced; tiny clearance tolerance)
    return p_shoulder, (float(p_shoulder[0]), float(p_shoulder[1])), None


def build_fdm_presupports(
    mini_manifold: mf.Manifold,
    mini_trimesh: trimesh.Trimesh,
    contacts: Sequence[SupportContact],
    keepout_zones: Sequence[KeepOutZone],
    config: Optional[PresupportConfig] = None,
) -> SupportTree:
    """
    Step 3: Route collision-free, self-supporting (`<= 42 deg`), cross-braced FDM
    support trees with breakaway micro-neck nubs (or Z-gap tips) and Z=0 base pads.
    Synthesizes exact watertight `manifold3d` geometry.
    """
    cfg = config or PresupportConfig()
    obs = _SceneObstacleIndex(mini_manifold, mini_trimesh, keepout_zones, cfg)

    r_tip = 0.5 * cfg.tip_diameter_mm
    r_neck = 0.5 * cfg.neck_diameter_mm
    r_branch = 0.5 * cfg.branch_diameter_mm
    r_trunk_bot = 0.5 * cfg.trunk_base_diameter_mm
    r_trunk_top = 0.5 * cfg.trunk_top_diameter_mm
    r_brace = 0.5 * cfg.brace_diameter_mm
    tan_max = math.tan(math.radians(cfg.max_tree_angle_deg))

    segments: List[SupportTreeSegment] = []
    safe_contacts: List[SupportContact] = []

    # 1. Build per-contact breakaway upper assembly & find unobstructed entry points
    routed_items: List[Dict[str, Any]] = []
    for c in contacts:
        p_c = np.array(c.point, dtype=np.float64)
        # Double-check keep-out invariant (fail-closed!)
        if bool(points_in_keepout(p_c[None, :], keepout_zones, margin=cfg.keepout_margin_mm * 0.5)[0]):
            continue
        safe_contacts.append(c)

        z_c = float(p_c[2])
        pen = min(0.32, max(0.16, 0.36 * float(c.local_thickness_mm)))

        if cfg.contact_mode == "z_gap":
            p_top = np.array([p_c[0], p_c[1], max(0.65, z_c - cfg.z_gap_mm)], dtype=np.float64)
            p_neck = np.array([p_c[0], p_c[1], max(0.60, p_top[2] - cfg.neck_offset_mm)], dtype=np.float64)
            p_shoulder = np.array([p_c[0], p_c[1], max(0.60, p_neck[2] - 0.90)], dtype=np.float64)
            segments.append(SupportTreeSegment(tuple(p_neck), tuple(p_top), r_neck, r_tip, "nub", contact_id=c.contact_id))
        else:
            # micro_neck mode (watertight union into mini + 0.46mm breakaway pinch 0.5mm below contact!)
            p_embed = np.array([p_c[0], p_c[1], z_c + pen], dtype=np.float64)
            p_neck = np.array([p_c[0], p_c[1], max(0.62, z_c - cfg.neck_offset_mm)], dtype=np.float64)
            p_shoulder = np.array([p_c[0], p_c[1], max(0.62, p_neck[2] - 0.95)], dtype=np.float64)
            segments.append(SupportTreeSegment(tuple(p_neck), tuple(p_c), r_neck, r_tip, "nub", contact_id=c.contact_id))
            segments.append(SupportTreeSegment(tuple(p_c), tuple(p_embed), r_tip, r_tip * 0.92, "nub", contact_id=c.contact_id))

        if p_neck[2] - p_shoulder[2] > 0.12:
            segments.append(SupportTreeSegment(tuple(p_shoulder), tuple(p_neck), r_branch, r_neck, "shoulder", contact_id=c.contact_id))

        if p_shoulder[2] <= 1.85:
            # Short direct pedestal to Z=0 pad
            routed_items.append(
                {
                    "contact": c,
                    "p_contact": p_c,
                    "p_shoulder": p_shoulder,
                    "entry_pt": p_shoulder,
                    "landing_xy": (float(p_shoulder[0]), float(p_shoulder[1])),
                    "short_stub": True,
                }
            )
        else:
            entry_pt, landing_xy, elbow_pt = _find_clear_descent_entry(p_shoulder, p_c, obs, cfg)
            if elbow_pt is not None:
                ang = _segment_angle_from_vertical_deg(elbow_pt, p_shoulder)
                segments.append(
                    SupportTreeSegment(
                        tuple(elbow_pt),
                        tuple(p_shoulder),
                        r_branch * 1.05,
                        r_branch,
                        "branch",
                        contact_id=c.contact_id,
                        angle_from_vertical_deg=round(ang, 2),
                    )
                )
            routed_items.append(
                {
                    "contact": c,
                    "p_contact": p_c,
                    "p_shoulder": p_shoulder,
                    "entry_pt": entry_pt,
                    "landing_xy": landing_xy,
                    "short_stub": False,
                }
            )

    # 2. Cluster elevated branches onto shared primary trunks!
    clusters: List[List[Dict[str, Any]]] = []
    # Sort tallest first so tall anchors seed primary trunk locations cleanly
    for item in sorted(routed_items, key=lambda d: -float(d["entry_pt"][2])):
        if item["short_stub"]:
            clusters.append([item])
            continue
        placed = False
        ex, ey = item["landing_xy"]
        ez = float(item["entry_pt"][2])
        best_cl = None
        best_d = 1e9
        for cl in clusters:
            if cl[0]["short_stub"]:
                continue
            cx = float(np.mean([it["landing_xy"][0] for it in cl]))
            cy = float(np.mean([it["landing_xy"][1] for it in cl]))
            d_xy = math.hypot(ex - cx, ey - cy)
            if d_xy > cfg.cluster_radius_mm:
                continue
            # Check printable merge angle <= max_tree_angle_deg and hub >= 1.6 mm
            z_hub_needed = ez - d_xy / tan_max
            if z_hub_needed < 1.65:
                continue
            p_hub = np.array([cx, cy, z_hub_needed], dtype=np.float64)
            if obs.segment_is_clear(
                p_hub,
                item["entry_pt"],
                radius_mm=r_branch,
                ignore_near_pt=item["p_contact"],
                ignore_radius_mm=1.8,
            ):
                if d_xy < best_d:
                    best_d = d_xy
                    best_cl = cl
        if best_cl is not None:
            best_cl.append(item)
            placed = True
        if not placed:
            clusters.append([item])

    # 3. Synthesize primary trunks, tiered branch junctions, and Z=0 base pads
    # Enforce hard angle invariant (<= max_tree_angle_deg) by splitting out any branch whose
    # hub would clamp above max_tree_angle_deg after cluster centroid computation!
    final_clusters: List[Tuple[float, float, List[Dict[str, Any]]]] = []
    for cl in clusters:
        if len(cl) == 1 and cl[0]["short_stub"]:
            tx, ty = cl[0]["landing_xy"]
            final_clusters.append((tx, ty, cl))
            continue

        tx = float(np.mean([it["landing_xy"][0] for it in cl]))
        ty = float(np.mean([it["landing_xy"][1] for it in cl]))
        tallest_it = max(cl, key=lambda d: float(d["entry_pt"][2]))
        test_top = np.array([tx, ty, float(tallest_it["entry_pt"][2]) - 0.5], dtype=np.float64)
        test_bot = np.array([tx, ty, 0.60], dtype=np.float64)
        if not (obs.bed_point_is_clear((tx, ty)) and obs.segment_is_clear(test_bot, test_top, radius_mm=r_trunk_top)):
            tx, ty = tallest_it["landing_xy"]

        accepted: List[Dict[str, Any]] = []
        split_out: List[Dict[str, Any]] = []
        for it in cl:
            ep = it["entry_pt"]
            d_xy = math.hypot(float(ep[0]) - tx, float(ep[1]) - ty)
            if d_xy < 0.25:
                accepted.append(it)
                continue
            z_j_exact = float(ep[2]) - d_xy / tan_max
            p_j = np.array([tx, ty, z_j_exact], dtype=np.float64)
            if z_j_exact >= 1.65 and obs.segment_is_clear(
                p_j, ep, radius_mm=r_branch, ignore_near_pt=it["p_contact"], ignore_radius_mm=1.8
            ):
                accepted.append(it)
            else:
                split_out.append(it)

        if accepted:
            final_clusters.append((tx, ty, accepted))
        for it in split_out:
            sx, sy = it["landing_xy"]
            final_clusters.append((sx, sy, [it]))

    trunk_info: Dict[int, Dict[str, Any]] = {}
    trunk_heights: Dict[int, float] = {}

    for tid, (tx, ty, cl) in enumerate(final_clusters):
        if len(cl) == 1 and cl[0]["short_stub"]:
            it = cl[0]
            ep = it["entry_pt"]
            pad_r = max(1.55, 0.5 * cfg.pad_diameter_mm * 0.85)
            segments.append(SupportTreeSegment((tx, ty, 0.0), (tx, ty, cfg.pad_height_mm), pad_r, pad_r, "pad", trunk_id=tid))
            if ep[2] > cfg.pad_height_mm + 0.08:
                segments.append(
                    SupportTreeSegment(
                        (tx, ty, cfg.pad_height_mm),
                        tuple(ep),
                        min(pad_r * 0.72, r_trunk_bot),
                        r_branch,
                        "chamfer",
                        trunk_id=tid,
                        contact_id=it["contact"].contact_id,
                    )
                )
            trunk_info[tid] = {"xy": (tx, ty), "z_top": float(ep[2]), "pad_r": pad_r, "n_branches": 1}
            trunk_heights[tid] = float(ep[2])
            continue

        # Compute tiered junction heights along this trunk (guaranteed <= max_tree_angle_deg!)
        junctions: List[Tuple[Dict[str, Any], float]] = []
        for it in cl:
            ep = it["entry_pt"]
            d_xy = math.hypot(float(ep[0]) - tx, float(ep[1]) - ty)
            if d_xy < 0.25:
                z_j = float(ep[2])
            else:
                z_j = float(ep[2]) - d_xy / tan_max
            junctions.append((it, z_j))

        z_trunk_top = max(z_j for _, z_j in junctions)
        is_tall = z_trunk_top > cfg.brace_height_threshold_mm
        pad_r = 0.5 * (min(5.0, cfg.pad_diameter_mm + 0.55) if (is_tall or len(cl) >= 3) else cfg.pad_diameter_mm)
        r_t_bot = min(1.20, r_trunk_bot * (1.08 if is_tall else 1.0))
        r_t_top = max(0.80, r_trunk_top)

        # Base pad (Z=0 to 0.6 mm) + self-supporting tapered chamfer collar (Z=0.6 to 1.6 mm)
        segments.append(SupportTreeSegment((tx, ty, 0.0), (tx, ty, cfg.pad_height_mm), pad_r, pad_r, "pad", trunk_id=tid))
        z_collar_top = min(z_trunk_top, cfg.pad_height_mm + 1.05)
        if z_collar_top > cfg.pad_height_mm + 0.05:
            segments.append(
                SupportTreeSegment(
                    (tx, ty, cfg.pad_height_mm),
                    (tx, ty, z_collar_top),
                    pad_r * 0.92,
                    r_t_bot,
                    "chamfer",
                    trunk_id=tid,
                )
            )
        if z_trunk_top > z_collar_top + 0.05:
            segments.append(
                SupportTreeSegment(
                    (tx, ty, z_collar_top),
                    (tx, ty, z_trunk_top),
                    r_t_bot,
                    r_t_top,
                    "trunk",
                    trunk_id=tid,
                    angle_from_vertical_deg=0.0,
                )
            )

        # Attach each branch arm from its tiered junction `(tx, ty, z_j)` up to `entry_pt`
        for it, z_j in junctions:
            ep = it["entry_pt"]
            p_j = np.array([tx, ty, z_j], dtype=np.float64)
            if float(np.linalg.norm(ep - p_j)) > 0.15:
                ang = _segment_angle_from_vertical_deg(p_j, ep)
                # Interpolate trunk radius at z_j for smooth branch root
                frac = (z_j - z_collar_top) / max(z_trunk_top - z_collar_top, 1.0)
                r_start = min(r_branch * 1.15, max(r_branch, r_t_bot + frac * (r_t_top - r_t_bot) * 0.85))
                segments.append(
                    SupportTreeSegment(
                        tuple(p_j),
                        tuple(ep),
                        r_start,
                        r_branch,
                        "branch",
                        trunk_id=tid,
                        contact_id=it["contact"].contact_id,
                        angle_from_vertical_deg=round(ang, 2),
                    )
                )

        trunk_info[tid] = {"xy": (tx, ty), "z_top": z_trunk_top, "pad_r": pad_r, "n_branches": len(cl)}
        trunk_heights[tid] = z_trunk_top

    # 4. Cross-Bracing for ALL Tall Slender Trunks (`> 18 mm` tall) — Printable Diagonal V/X-Struts!
    tall_trunk_ids = sorted([tid for tid, h in trunk_heights.items() if h > cfg.brace_height_threshold_mm])
    braced_set: set[int] = set()
    braced_pairs: set[Tuple[int, int]] = set()
    tan_brace = math.tan(math.radians(min(38.0, cfg.max_tree_angle_deg - 1.0)))

    for ta in tall_trunk_ids:
        xa, ya = trunk_info[ta]["xy"]
        ha = trunk_info[ta]["z_top"]
        # Candidate partner trunks sorted by horizontal proximity
        partners = []
        for tb, tb_info in trunk_info.items():
            if tb == ta or tb_info["z_top"] < 7.0:
                continue
            xb, yb = tb_info["xy"]
            d_xy = math.hypot(xb - xa, yb - ya)
            if 3.2 <= d_xy <= 22.0:
                partners.append((d_xy, tb))
        partners.sort()

        for d_xy, tb in partners:
            pair_key = (min(ta, tb), max(ta, tb))
            if pair_key in braced_pairs:
                braced_set.add(ta)
                break
            xb, yb = trunk_info[tb]["xy"]
            hb = trunk_info[tb]["z_top"]
            dz_b = d_xy / tan_brace
            # Try a diagonal strut rising from tb -> ta (or ta -> tb) at mid-height
            z_lo = max(2.2, min(0.35 * min(ha, hb), ha - dz_b - 1.5))
            z_hi = z_lo + dz_b
            if z_hi <= ha - 0.8 and z_lo <= hb - 0.8:
                p0 = np.array([xb, yb, z_lo], dtype=np.float64)
                p1 = np.array([xa, ya, z_hi], dtype=np.float64)
                if obs.segment_is_clear(p0, p1, radius_mm=r_brace + 0.15):
                    ang = _segment_angle_from_vertical_deg(p0, p1)
                    segments.append(
                        SupportTreeSegment(
                            tuple(p0),
                            tuple(p1),
                            r_brace,
                            r_brace,
                            "brace",
                            trunk_id=ta,
                            angle_from_vertical_deg=round(ang, 2),
                        )
                    )
                    # Add symmetric counter-diagonal if hb is tall enough (rigid X-brace!)
                    if z_hi <= hb - 0.8 and z_lo <= ha - 0.8:
                        q0 = np.array([xa, ya, z_lo], dtype=np.float64)
                        q1 = np.array([xb, yb, z_hi], dtype=np.float64)
                        if obs.segment_is_clear(q0, q1, radius_mm=r_brace + 0.15):
                            segments.append(
                                SupportTreeSegment(
                                    tuple(q0),
                                    tuple(q1),
                                    r_brace,
                                    r_brace,
                                    "brace",
                                    trunk_id=tb,
                                    angle_from_vertical_deg=round(_segment_angle_from_vertical_deg(q0, q1), 2),
                                )
                            )
                    braced_set.add(ta)
                    if tb in tall_trunk_ids:
                        braced_set.add(tb)
                    braced_pairs.add(pair_key)
                    break

        # If isolated tall trunk has no partner trunk, add a printable flying-buttress leg to Z=0!
        if ta not in braced_set:
            rad = math.atan2(ya, xa)
            max_z_join = max(3.5, ha - 1.5)
            d_foot = min(6.5, max(2.8, (max_z_join - cfg.pad_height_mm) * tan_brace * 0.82))
            z_join = cfg.pad_height_mm + d_foot / tan_brace
            for a_off in (0.0, 45.0, -45.0, 90.0, -90.0, 135.0, -135.0, 180.0):
                ang = rad + math.radians(a_off)
                fx = xa + d_foot * math.cos(ang)
                fy = ya + d_foot * math.sin(ang)
                if not obs.bed_point_is_clear((fx, fy)):
                    continue
                p0 = np.array([fx, fy, cfg.pad_height_mm], dtype=np.float64)
                p1 = np.array([xa, ya, z_join], dtype=np.float64)
                if obs.segment_is_clear(p0, p1, radius_mm=r_brace + 0.15):
                    segments.append(SupportTreeSegment((fx, fy, 0.0), (fx, fy, cfg.pad_height_mm), 1.6, 1.6, "pad", trunk_id=ta))
                    segments.append(
                        SupportTreeSegment(
                            tuple(p0),
                            tuple(p1),
                            r_brace * 1.15,
                            r_brace,
                            "brace",
                            trunk_id=ta,
                            angle_from_vertical_deg=round(_segment_angle_from_vertical_deg(p0, p1), 2),
                        )
                    )
                    braced_set.add(ta)
                    break

    # 5. Optional Z=0 Bed-Adhesion Pad Tie-Bars (0.60 mm thick, zero overhang, high PEI grip!)
    if cfg.add_pad_tie_bars and len(trunk_info) >= 2:
        tids = sorted(trunk_info.keys())
        linked: set[Tuple[int, int]] = set()
        for i, ta in enumerate(tids):
            xa, ya = trunk_info[ta]["xy"]
            # Connect to up to 2 nearest unobstructed neighbor pads within 14 mm
            nbrs = []
            for tb in tids:
                if tb == ta:
                    continue
                xb, yb = trunk_info[tb]["xy"]
                d = math.hypot(xb - xa, yb - ya)
                if 2.5 <= d <= 14.0:
                    nbrs.append((d, tb))
            nbrs.sort()
            added_for_ta = 0
            for d, tb in nbrs:
                if added_for_ta >= 2:
                    break
                key = (min(ta, tb), max(ta, tb))
                if key in linked:
                    added_for_ta += 1
                    continue
                xb, yb = trunk_info[tb]["xy"]
                p0 = np.array([xa, ya, 0.30], dtype=np.float64)
                p1 = np.array([xb, yb, 0.30], dtype=np.float64)
                if obs.segment_is_clear(p0, p1, radius_mm=0.75, check_mini=True):
                    segments.append(SupportTreeSegment((xa, ya, 0.0), (xb, yb, 0.0), 0.75, 0.75, "tie_bar", trunk_id=ta, angle_from_vertical_deg=0.0))
                    linked.add(key)
                    added_for_ta += 1

    # 6. Synthesize exact 2-Manifold Support Tree Mesh via manifold3d
    mf_parts: List[mf.Manifold] = []
    segs_n = cfg.cylinder_segments
    for seg in segments:
        p0 = np.array(seg.p0, dtype=np.float64)
        p1 = np.array(seg.p1, dtype=np.float64)
        if seg.kind == "pad":
            h_pad = max(0.2, float(p1[2] - p0[2]))
            mf_parts.append(
                mf.Manifold.cylinder(h_pad, float(seg.r0), float(seg.r1), segs_n + 4).translate(
                    [float(p0[0]), float(p0[1]), float(p0[2])]
                )
            )
        elif seg.kind == "tie_bar":
            # Flat rectangular strip at Z=0..pad_height_mm connecting two pads
            dx, dy = float(p1[0] - p0[0]), float(p1[1] - p0[1])
            length = math.hypot(dx, dy)
            if length > 0.2:
                ang_deg = math.degrees(math.atan2(dy, dx))
                bar = mf.Manifold.cube([length, float(seg.r0) * 2.0, cfg.pad_height_mm], True)
                bar = bar.rotate([0.0, 0.0, ang_deg]).translate(
                    [0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * cfg.pad_height_mm]
                )
                mf_parts.append(bar)
        else:
            cap_start = seg.kind not in ("chamfer",) and p0[2] > cfg.pad_height_mm + 0.05
            cap_end = seg.kind not in ("nub",)
            mf_parts.append(_make_frustum(p0, p1, seg.r0, seg.r1, segs=segs_n, cap_start=cap_start, cap_end=cap_end))

    zclip = mf.Manifold.cube([600.0, 600.0, 600.0]).translate([-300.0, -300.0, 0.0])
    if mf_parts:
        support_m = mf.Manifold.batch_boolean(mf_parts, mf.OpType.Add) ^ zclip
    else:
        support_m = mf.Manifold()

    if support_m.num_tri() > 0:
        combined_m = (mini_manifold + support_m) ^ zclip
    else:
        combined_m = mini_manifold ^ zclip

    # Audit metrics directly on symbolic tree + keep-out zones + volumes
    angled_kinds = {"trunk", "branch", "brace"}
    max_ang = max(
        (seg.angle_from_vertical_deg for seg in segments if seg.kind in angled_kinds),
        default=0.0,
    )

    seg_ko_violations = 0
    for seg in segments:
        if seg.kind == "tie_bar":
            pts = np.linspace(np.array([seg.p0[0], seg.p0[1], 0.3]), np.array([seg.p1[0], seg.p1[1], 0.3]), 6)
        else:
            pts = np.linspace(np.array(seg.p0), np.array(seg.p1), 6)
        if np.any(points_in_keepout(pts, keepout_zones, margin=0.0)):
            seg_ko_violations += 1

    contacts_in_ko = sum(
        1 for c in safe_contacts if bool(points_in_keepout(np.array([c.point]), keepout_zones, margin=0.0)[0])
    )
    min_clr = min((c.keepout_clearance_mm for c in safe_contacts), default=99.0)

    mini_vol = max(1e-6, abs(float(mini_manifold.volume())))
    comb_vol = abs(float(combined_m.volume()))
    # True net added support volume (excluding overlap buried inside mini!)
    sup_vol = max(0.0, comb_vol - mini_vol) if comb_vol >= mini_vol else abs(float(support_m.volume()))
    mass_ratio = sup_vol / max(mini_vol + sup_vol, 1e-6)

    return SupportTree(
        segments=segments,
        contacts=safe_contacts,
        trunk_heights_mm=trunk_heights,
        braced_trunk_ids=sorted(braced_set),
        tall_trunk_ids=tall_trunk_ids,
        support_manifold=support_m,
        combined_manifold=combined_m,
        max_tree_angle_deg=round(float(max_ang), 2),
        support_volume_mm3=round(sup_vol, 2),
        mini_volume_mm3=round(mini_vol, 2),
        support_mass_ratio=round(mass_ratio, 4),
        tree_segments_in_keepout=int(seg_ko_violations),
        contacts_in_keepout=int(contacts_in_ko),
        min_keepout_clearance_mm=round(float(min_clr), 3),
    )


# ---------------------------------------------------------------------------
# 6. Step 4 — Orthographic Contact-Map Diagnostic PNG & Dual-Output Packer
# ---------------------------------------------------------------------------

def _compute_support_mesh_overhang_pct(support_m: mf.Manifold, angle_deg: float = 45.0) -> float:
    if support_m.num_tri() == 0:
        return 0.0
    tm = manifold_to_trimesh(support_m)
    ctrs = tm.triangles_center
    fn = tm.face_normals
    areas = tm.area_faces
    non_bed = ctrs[:, 2] > 0.30
    tot = max(float(areas[non_bed].sum()), 1e-6)
    oh = non_bed & (fn[:, 2] < -math.sin(math.radians(angle_deg)))
    return round(100.0 * float(areas[oh].sum()) / tot, 2)


def render_contact_map_diagnostic(
    result: PresupportResult,
    out_png: Path,
) -> Path:
    """
    Render a crisp 4-panel orthographic contact-map diagnostic PNG:
      1) Side Profile (Y-Z) showing backward tilt, front keep-out zone, trees & contacts
      2) Front View (X-Z) proving 0 contacts / 0 branches inside front/face keep-out zone
      3) Top-Down Build-Plate Map (X-Y) showing pads, tie-bars, trunks & cross-braces
      4) Tilt Optimization Bar Chart + Real Bambu CLI & Watertight QA Telemetry
    """
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    tm = result.tilt.tilted_trimesh
    verts = np.asarray(tm.vertices, dtype=np.float64)
    # Sample vertices for fast scatter silhouette
    stride = max(1, len(verts) // 6500)
    vs = verts[::stride]

    fig = plt.figure(figsize=(16, 10), dpi=130, facecolor="#0D1117")
    gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.22)

    panel_bg = "#141A24"
    text_col = "#E6EDF3"
    mini_col = "#8B9BB4"
    ko_col = "#22D3EE"
    tree_col = "#F59E0B"
    brace_col = "#A855F7"
    pad_col = "#64748B"

    contact_colors = {
        "island": "#10B981",
        "overhang": "#34D399",
        "base_cradle": "#60A5FA",
        "adaptive": "#FBBF24",
    }

    def _style_ax(ax, title: str, xl: str, yl: str):
        ax.set_facecolor(panel_bg)
        ax.set_title(title, color=text_col, fontsize=11.5, fontweight="bold", pad=8)
        ax.set_xlabel(xl, color="#94A3B8", fontsize=9.5)
        ax.set_ylabel(yl, color="#94A3B8", fontsize=9.5)
        ax.tick_params(colors="#94A3B8", labelsize=8.5)
        for sp in ax.spines.values():
            sp.set_color("#2D3748")
        ax.grid(True, color="#1F2937", linestyle="--", linewidth=0.6)
        ax.set_aspect("equal", adjustable="datalim")

    def _draw_ko_projection(ax, ix: int, iy: int):
        from scipy.spatial import ConvexHull

        for z in result.tilt.keepout_zones:
            c2 = z.corners_3d()[:, [ix, iy]]
            hull = ConvexHull(c2)
            poly = MplPolygon(
                c2[hull.vertices],
                closed=True,
                facecolor=ko_col,
                edgecolor=ko_col,
                alpha=0.18,
                linewidth=1.6,
                linestyle="--",
                label=z.name,
            )
            ax.add_patch(poly)

    def _draw_segments_2d(ax, ix: int, iy: int):
        for seg in result.tree.segments:
            p0, p1 = seg.p0, seg.p1
            if seg.kind == "pad":
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color=pad_col, lw=2.8, alpha=0.85)
            elif seg.kind == "tie_bar":
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color="#475569", lw=1.6, alpha=0.75)
            elif seg.kind == "brace":
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color=brace_col, lw=1.5, alpha=0.90)
            elif seg.kind == "trunk":
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color=tree_col, lw=2.4, alpha=0.92)
            elif seg.kind in ("branch", "chamfer", "shoulder"):
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color="#FBBF24", lw=1.4, alpha=0.90)
            elif seg.kind == "nub":
                ax.plot([p0[ix], p1[ix]], [p0[iy], p1[iy]], color="#10B981", lw=1.1, alpha=0.95)

    def _draw_contacts_2d(ax, ix: int, iy: int):
        for c in result.tree.contacts:
            col = "#EF4444" if c.in_keepout else contact_colors.get(c.kind, "#10B981")
            marker = "X" if c.in_keepout else "o"
            ax.scatter([c.point[ix]], [c.point[iy]], c=col, s=28, marker=marker, edgecolors="#0D1117", linewidths=0.6, zorder=6)

    # Panel 1: Side Profile (Y vs Z) — front (-Y) is on the left, back (+Y) on the right
    ax1 = fig.add_subplot(gs[0, 0])
    _style_ax(ax1, f"1. Side Profile (Y-Z) | Tilt = {result.tilt.optimal_tilt_deg:.0f} deg Back", "Y (mm)  [<- Front (-Y) | Back (+Y) ->]", "Z Height (mm)")
    ax1.axhline(0.0, color="#64748B", lw=1.4)
    ax1.scatter(vs[:, 1], vs[:, 2], c=mini_col, s=2.2, alpha=0.45, rasterized=True)
    _draw_ko_projection(ax1, 1, 2)
    _draw_segments_2d(ax1, 1, 2)
    _draw_contacts_2d(ax1, 1, 2)

    # Panel 2: Front Elevation (X vs Z) — looking straight at the protected Face & Chest
    ax2 = fig.add_subplot(gs[0, 1])
    _style_ax(ax2, f"2. Front View (X-Z) | Keep-Out Violations = {result.tree.contacts_in_keepout + result.tree.tree_segments_in_keepout}", "X (mm)", "Z Height (mm)")
    ax2.axhline(0.0, color="#64748B", lw=1.4)
    ax2.scatter(vs[:, 0], vs[:, 2], c=mini_col, s=2.2, alpha=0.45, rasterized=True)
    _draw_ko_projection(ax2, 0, 2)
    _draw_segments_2d(ax2, 0, 2)
    _draw_contacts_2d(ax2, 0, 2)

    # Panel 3: Top-Down Build-Plate Map (X vs Y)
    ax3 = fig.add_subplot(gs[1, 0])
    _style_ax(ax3, f"3. Build-Plate Footprint (X-Y) | {len(result.tree.trunk_heights_mm)} Trunks, {len(result.tree.contacts)} Contacts", "X (mm)", "Y (mm)  [Front = -Y]")
    ax3.scatter(vs[:, 0], vs[:, 1], c=mini_col, s=2.0, alpha=0.32, rasterized=True)
    _draw_ko_projection(ax3, 0, 1)
    # Draw base pads as circles
    for seg in result.tree.segments:
        if seg.kind == "pad":
            circ = plt.Circle((seg.p0[0], seg.p0[1]), seg.r0, facecolor=pad_col, edgecolor="#CBD5E1", alpha=0.45, lw=0.9)
            ax3.add_patch(circ)
    _draw_segments_2d(ax3, 0, 1)
    _draw_contacts_2d(ax3, 0, 1)

    # Panel 4: Tilt Score Chart + Telemetry Summary Card
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.set_facecolor(panel_bg)
    for sp in ax4.spines.values():
        sp.set_color("#2D3748")
    degs = [f"{c.tilt_deg:.0f} deg" for c in result.tilt.candidates]
    scores = [c.score for c in result.tilt.candidates]
    bar_cols = [
        "#10B981" if abs(c.tilt_deg - result.tilt.optimal_tilt_deg) < 1e-3 else "#3B82F6"
        for c in result.tilt.candidates
    ]
    bars = ax4.bar(degs, scores, color=bar_cols, width=0.52, alpha=0.88)
    for b, sc in zip(bars, scores):
        ax4.text(b.get_x() + b.get_width() / 2.0, sc + 1.8, f"{sc:.1f}", ha="center", va="bottom", color=text_col, fontsize=8.5, fontweight="bold")
    ax4.set_ylim(0, 154.0)
    ax4.set_yticks([0, 20, 40, 60, 80, 100])
    ax4.axhline(105.0, color="#2D3748", lw=0.8, linestyle=":")
    ax4.set_title("4. Tilt Optimizer & QA Telemetry", color=text_col, fontsize=11.5, fontweight="bold", pad=8)
    ax4.set_ylabel("Tilt Score (0-100)", color="#94A3B8", fontsize=9.5)
    ax4.tick_params(colors="#94A3B8", labelsize=8.5)
    ax4.grid(True, axis="y", color="#1F2937", linestyle="--", linewidth=0.6)

    bambu_lbl = "PASS (0 warnings, supports OFF)" if result.bambu_presupported_ok else f"CHECK ({result.bambu_presupported_warnings[:1]})"
    wt = result.watertight_presupported or {}
    wt_lbl = f"{wt.get('open_edges', '?')}/{wt.get('nonmanifold_edges', '?')}/{wt.get('degenerate_tris', '?')}/1"
    telem = (
        f"Mini: {result.name}   |   Nozzle: {result.nozzle_spec.nozzle_mm:.1f} mm ({result.nozzle_spec.bambu_standard_preset})\n"
        f"Bambu CLI: {bambu_lbl}   |   Watertight: {wt_lbl}\n"
        f"Support Mass Ratio: {100.0 * result.tree.support_mass_ratio:.1f}% (<35% limit)   |   Max Tree Angle: {result.tree.max_tree_angle_deg:.1f} deg (<=42 deg)\n"
        f"Front Keep-Out: {result.tree.contacts_in_keepout} contacts, {result.tree.tree_segments_in_keepout} segs (min clr {result.tree.min_keepout_clearance_mm:.2f} mm)\n"
        f"Tall Trunks (>18 mm): {len(result.tree.braced_trunk_ids)}/{len(result.tree.tall_trunk_ids)} braced   |   Front OH: {result.tilt.front_overhang_before_mm2:.1f} -> {result.tilt.front_overhang_after_mm2:.1f} mm2"
    )
    ax4.text(
        0.02,
        0.96,
        telem,
        transform=ax4.transAxes,
        va="top",
        ha="left",
        fontsize=8.2,
        color="#E2E8F0",
        family="monospace",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#0B1220", edgecolor="#334155", alpha=0.92),
    )

    fig.suptitle(
        f"FDM Presupport Contact-Map Diagnostic — {result.name} (Cyan = Protected Face/Chest Keep-Out | Green = Breakaway Nubs | Purple = Braces)",
        color=text_col,
        fontsize=13,
        fontweight="bold",
        y=0.985,
    )
    fig.savefig(str(out_png), dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    return out_png


def export_dual_outputs(
    name: str,
    upright_manifold: mf.Manifold,
    result: PresupportResult,
    out_dir: Path,
    config: Optional[PresupportConfig] = None,
    *,
    filament_hex: str = "#6B7280",
) -> PresupportResult:
    """
    Step 4: Export BOTH `mini_unsupported.stl` AND `mini_presupported.3mf` (slicer supports OFF,
    standard `0.20mm Standard @BBL P2S` preset), verify via real Bambu Studio CLI & plate_audit,
    and render the 4-panel contact-map diagnostic PNG + telemetry JSON.
    """
    cfg = config or PresupportConfig()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if (c.isalnum() or c in "_-") else "_" for c in name)

    unsup_stl = out_dir / f"{safe_name}_unsupported.stl"
    presup_stl = out_dir / f"{safe_name}_presupported.stl"
    sup_only_stl = out_dir / f"{safe_name}_supports_only.stl"
    presup_3mf = out_dir / f"{safe_name}_presupported.3mf"
    diag_png = out_dir / f"{safe_name}_contact_map.png"
    rep_json = out_dir / f"{safe_name}_presupport_report.json"

    export_watertight_stl(upright_manifold, unsup_stl, keep_largest_island=True, ground_z=True, center_xy=True)
    export_watertight_stl(result.tree.combined_manifold, presup_stl, keep_largest_island=True, ground_z=True, center_xy=True)
    if result.tree.support_manifold.num_tri() > 0:
        export_watertight_stl(result.tree.support_manifold, sup_only_stl, keep_largest_island=False, ground_z=True, center_xy=False)

    wt_unsup = audit_stl_watertight(unsup_stl)
    wt_presup = audit_stl_watertight(presup_stl)

    # Verify island count == 1 on shipped STLs
    tm_p = trimesh.load(str(presup_stl), force="mesh", process=True)
    wt_presup["islands"] = len(tm_p.split(only_watertight=False))
    tm_u = trimesh.load(str(unsup_stl), force="mesh", process=True)
    wt_unsup["islands"] = len(tm_u.split(only_watertight=False))

    # Pack native Bambu Studio .3mf using canonical `0.20mm Standard @BBL P2S` preset with supports OFF!
    # Supports both single-object unioned watertight export (default, 0/0/0/1) and optional multi-object
    # (mini + separate support object, e.g. for AMS interface workflows with z_gap mode).
    plate_objs = [
        (
            presup_stl,
            f"{safe_name}_Presupported",
            128.0,
            128.0,
            {
                "wall_loops": str(result.nozzle_spec.walls),
                "sparse_infill_density": "15%",
                "sparse_infill_pattern": "gyroid",
                "brim_type": "no_brim",
            },
            1,
            filament_hex,
        )
    ]
    pack_3mf.pack_plates(
        plates=[
            (
                f"Plate 1 - {safe_name} Presupported",
                filament_hex,
                1,
                plate_objs,
            )
        ],
        filaments=[filament_hex],
        out_path=presup_3mf,
        title=f"{safe_name} FDM Presupported",
        run_audit=False,
        project_overrides={"enable_support": "0", "brim_type": "no_brim"},
        quality="standard_020",
    )

    # Run geometric plate_audit (without Blender render to keep headless speed fast)
    pa_rep = plate_audit.audit_3mf(presup_3mf, render_3d=False, run_slicer_qa=False)
    result.plate_audit_ok = bool(pa_rep.get("passed"))
    result.plate_audit_failures = list(pa_rep.get("failures") or [])

    # Real Bambu Studio CLI verification (with cross-process lock inside bambu_slice_qa!)
    if cfg.verify_bambu:
        b_res = safe_audit_3mf_bambu(presup_3mf, plate=1, timeout=45, retries=2)
        result.bambu_presupported_ok = bool(b_res.get("ok"))
        result.bambu_presupported_warnings = [
            str(w.get("warning_message", "")) for w in (b_res.get("warnings") or [])
        ]
        if result.tree.support_manifold.num_tri() > 0:
            w_sup = safe_audit_manifold_bambu(
                result.tree.support_manifold,
                label=f"{safe_name}_suponly",
                keep_largest_island=False,
                timeout=45,
                retries=2,
            )
            result.bambu_supports_only_ok = not bool(w_sup)
        else:
            result.bambu_supports_only_ok = True

    result.unsupported_stl = unsup_stl
    result.presupported_stl = presup_stl
    result.supports_only_stl = sup_only_stl if sup_only_stl.exists() else None
    result.presupported_3mf = presup_3mf
    result.watertight_presupported = wt_presup
    result.watertight_unsupported = wt_unsup
    result.support_mesh_overhang_gt45_pct = _compute_support_mesh_overhang_pct(result.tree.support_manifold, 45.0)

    # Render diagnostic PNG
    result.contact_map_png = render_contact_map_diagnostic(result, diag_png)

    # Export clean structured JSON report (GrimDad IP safe)
    summary_payload = {
        "name": safe_name,
        "nozzle_spec": asdict(result.nozzle_spec),
        "optimal_tilt_deg": result.tilt.optimal_tilt_deg,
        "tilt_candidates": [asdict(c) for c in result.tilt.candidates],
        "front_overhang_before_mm2": result.tilt.front_overhang_before_mm2,
        "front_overhang_after_mm2": result.tilt.front_overhang_after_mm2,
        "split_kit_recommended": bool(result.tilt.split_kit_warning or result.detection.split_kit_recommended),
        "inescapable_front_islands": result.detection.inescapable_front_islands,
        "contacts_total": len(result.tree.contacts),
        "contacts_by_kind": {
            "island": sum(1 for c in result.tree.contacts if c.kind == "island"),
            "overhang": sum(1 for c in result.tree.contacts if c.kind == "overhang"),
            "base_cradle": sum(1 for c in result.tree.contacts if c.kind == "base_cradle"),
        },
        "contacts_in_keepout": result.tree.contacts_in_keepout,
        "tree_segments_in_keepout": result.tree.tree_segments_in_keepout,
        "min_keepout_clearance_mm": result.tree.min_keepout_clearance_mm,
        "max_tree_angle_deg": result.tree.max_tree_angle_deg,
        "support_mesh_overhang_gt45_pct": result.support_mesh_overhang_gt45_pct,
        "support_volume_mm3": result.tree.support_volume_mm3,
        "mini_volume_mm3": result.tree.mini_volume_mm3,
        "support_mass_ratio": result.tree.support_mass_ratio,
        "trunks_total": len(result.tree.trunk_heights_mm),
        "tall_trunks_gt18mm": result.tree.tall_trunk_ids,
        "braced_trunks": result.tree.braced_trunk_ids,
        "watertight_presupported": wt_presup,
        "watertight_unsupported": wt_unsup,
        "plate_audit_ok": result.plate_audit_ok,
        "plate_audit_failures": result.plate_audit_failures,
        "bambu_presupported_ok": result.bambu_presupported_ok,
        "bambu_presupported_warnings": result.bambu_presupported_warnings,
        "bambu_supports_only_ok": result.bambu_supports_only_ok,
        "adaptive_passes_used": result.adaptive_passes_used,
        "outputs": {
            "unsupported_stl": str(unsup_stl),
            "presupported_stl": str(presup_stl),
            "supports_only_stl": str(sup_only_stl) if sup_only_stl.exists() else None,
            "presupported_3mf": str(presup_3mf),
            "contact_map_png": str(diag_png),
        },
    }
    rep_json.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
    result.report_json = rep_json
    return result


# ---------------------------------------------------------------------------
# 7. High-Level Orchestrator (`presupport_miniature`)
# ---------------------------------------------------------------------------

def presupport_miniature(
    mini_input: mf.Manifold | trimesh.Trimesh | Path,
    name: str,
    out_dir: Optional[Path] = None,
    config: Optional[PresupportConfig] = None,
    keepout_zones: Optional[Sequence[KeepOutZone]] = None,
    filament_hex: str = "#6B7280",
) -> PresupportResult:
    """
    End-to-end procedural FDM presupport pipeline:
      1. Optimize backward tilt with front/face keep-out protection
      2. Detect all floating islands & steep overhangs (strictly outside keep-out)
      3. Route self-supporting, cross-braced 2-manifold support trees
      4. Optionally run adaptive densification if real Bambu CLI still warns
      5. Export dual outputs (unsupported STL + presupported 3MF + contact-map PNG)
    """
    cfg = config or PresupportConfig()
    nozzle_spec = NozzleSpec.for_nozzle(cfg.nozzle_mm)

    if isinstance(mini_input, Path):
        upright_m = trimesh_to_manifold(trimesh.load(str(mini_input), force="mesh"))
    elif isinstance(mini_input, trimesh.Trimesh):
        upright_m = trimesh_to_manifold(mini_input)
    else:
        upright_m = mini_input

    bb0 = upright_m.bounding_box()
    upright_m = upright_m.translate(
        [
            -0.5 * (float(bb0[0]) + float(bb0[3])),
            -0.5 * (float(bb0[1]) + float(bb0[4])),
            -float(bb0[2]),
        ]
    )

    tilt_res = optimize_mini_tilt(upright_m, config=cfg, keepout_zones=keepout_zones)

    spacing_scales = [1.0, 0.72, 0.55][: 1 + max(0, int(cfg.max_adaptive_passes))]
    oh_overrides = [cfg.overhang_threshold_deg, max(38.0, cfg.overhang_threshold_deg - 4.0), max(35.0, cfg.overhang_threshold_deg - 8.0)]

    last_result: Optional[PresupportResult] = None
    for pass_idx, (sc, oh_ov) in enumerate(zip(spacing_scales, oh_overrides)):
        det_res = detect_overhang_islands(
            tilt_res.tilted_manifold,
            tilt_res.tilted_trimesh,
            tilt_res.keepout_zones,
            config=cfg,
            tilt_deg=tilt_res.optimal_tilt_deg,
            spacing_scale=sc,
            overhang_deg_override=oh_ov,
        )
        tree_res = build_fdm_presupports(
            tilt_res.tilted_manifold,
            tilt_res.tilted_trimesh,
            det_res.contacts,
            tilt_res.keepout_zones,
            config=cfg,
        )
        res = PresupportResult(
            name=name,
            tilt=tilt_res,
            detection=det_res,
            tree=tree_res,
            nozzle_spec=nozzle_spec,
            adaptive_passes_used=pass_idx,
        )
        if out_dir is not None:
            res = export_dual_outputs(name, upright_m, res, Path(out_dir), config=cfg, filament_hex=filament_hex)
            last_result = res
            if (not cfg.verify_bambu) or res.bambu_presupported_ok:
                return res
        else:
            last_result = res
            if not cfg.verify_bambu:
                return res
            warn = safe_audit_manifold_bambu(
                tree_res.combined_manifold, label=f"{name}_p{pass_idx}", keep_largest_island=True, timeout=45, retries=2
            )
            res.bambu_presupported_ok = not bool(warn)
            res.bambu_presupported_warnings = [warn] if warn else []
            if res.bambu_presupported_ok:
                return res

    assert last_result is not None
    return last_result


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint for `fdm_presupport_forge.py` (ready for `cd3d` graduation)."""
    import argparse

    ap = argparse.ArgumentParser(
        prog="fdm_presupport_forge",
        description="Procedural FDM Presupport Generator v1 for 28-32 mm GrimDad miniatures.",
    )
    ap.add_argument("input_stl", type=Path, help="Input upright miniature STL (grounded on Z=0)")
    ap.add_argument("-o", "--out-dir", type=Path, required=True, help="Output directory for dual STL + 3MF + PNG")
    ap.add_argument("--name", default="", help="Output model prefix (defaults to STL stem)")
    ap.add_argument("--nozzle", type=float, default=0.2, choices=[0.2, 0.4], help="Target nozzle diameter (mm)")
    ap.add_argument("--contact-mode", default="micro_neck", choices=["micro_neck", "z_gap"], help="Breakaway contact style")
    ap.add_argument("--front", default="0,-1,0", help="Comma-separated upright front vector (default: 0,-1,0)")
    ap.add_argument("--no-bambu", action="store_true", help="Skip live Bambu Studio CLI slicer verification")
    args = ap.parse_args(argv)

    fx, fy, fz = [float(x.strip()) for x in args.front.split(",")]
    cfg = PresupportConfig(
        front_vector=(fx, fy, fz),
        nozzle_mm=float(args.nozzle),
        contact_mode=str(args.contact_mode),
        verify_bambu=not bool(args.no_bambu),
    )
    model_name = args.name.strip() or args.input_stl.stem
    res = presupport_miniature(args.input_stl, name=model_name, out_dir=args.out_dir, config=cfg)
    print(
        json.dumps(
            {
                "name": res.name,
                "optimal_tilt_deg": res.tilt.optimal_tilt_deg,
                "contacts": len(res.tree.contacts),
                "contacts_in_keepout": res.tree.contacts_in_keepout,
                "max_tree_angle_deg": res.tree.max_tree_angle_deg,
                "support_mass_ratio": res.tree.support_mass_ratio,
                "bambu_presupported_ok": res.bambu_presupported_ok,
                "presupported_3mf": str(res.presupported_3mf),
                "unsupported_stl": str(res.unsupported_stl),
                "contact_map_png": str(res.contact_map_png),
            },
            indent=2,
        )
    )
    return 0 if (res.bambu_presupported_ok is not False and res.tree.contacts_in_keepout == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

