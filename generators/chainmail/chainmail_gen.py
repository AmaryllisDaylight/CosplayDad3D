#!/usr/bin/env python3
"""
chainmail_gen.py — Parametric Print-in-Place Polygonal Maille & Multi-Weave Armor Studio
Built for @cosplaydad3d (P-Series 256x256 / H2S 340x320 / Custom FDM Plates)

Supported Ring Shapes (ALWAYS Flat-Edge-Down on Z=0 — No Round Rings):
  • 8-Sided: Octagonal ("Dwarven")
  • 7-Sided: Heptagonal ("Pointed Gable" — zero top bridge!)
  • 6-Sided: Hexagonal ("Elven / Honeycomb")
  • 5-Sided: Pentagonal ("Heraldic Shield" — zero top bridge!)
  • 4-Sided: Square ("Block / NASA Frame")

Supported Print-in-Place Weaves:
  • euro_4in1    : Classic European 4-in-1 staggered armor weave (4 neighbors/ring)
  • euro_6in1    : Heavy Dense European 6-in-1 "King's Hauberk" weave (6 neighbors/ring)
  • ortho_4in1   : Japanese / NASA Orthogonal 90° Square Grid weave (N/S/E/W 4 neighbors/ring)
  • dragon_scale : Integrated Overlapping Cosplay Dragon Scales grown onto a 4-in-1 ring backing

Includes optional 3D-printed Peel-Away Base Plate (sacrificial 2-layer sheet + dual micro-tack
breakaway pads directly beneath every ring's flat bottom bar) and matching N-sided snap-fit
split joiner rings.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from scipy.spatial import cKDTree


BED_PRESETS: Dict[str, Tuple[float, float, str]] = {
    "a1-mini": (180.0, 180.0, "Bambu A1 mini (180 × 180 mm)"),
    "x1-p1-safe": (256.0, 228.0, "Bambu X1C / P1S — Cutter-Safe (256 × 228 mm)"),
    "p-series": (256.0, 256.0, "Bambu A1 / P2S / X1C / P1S Full (256 × 256 mm)"),
    "h2-dual": (300.0, 320.0, "Bambu H2D / H2C — Dual Nozzle (300 × 320 mm)"),
    "h2c-right": (305.0, 320.0, "Bambu H2C — Right Nozzle (305 × 320 mm)"),
    "h2d-single": (325.0, 320.0, "Bambu H2D / H2C — Single Nozzle (325 × 320 mm)"),
    "h2s": (340.0, 320.0, "Bambu H2S (340 × 320 mm)"),
    "custom": (256.0, 256.0, "Custom Bed Size (X × Y mm)"),
}

BED_FILENAME_TAGS: Dict[str, str] = {
    "a1-mini": "A1mini",
    "x1-p1-safe": "X1P1safe",
    "p-series": "P2S-A1",
    "h2-dual": "H2-Dual",
    "h2c-right": "H2C-Right",
    "h2d-single": "H2D-Single",
    "h2s": "H2S",
}

RING_SIDES_INFO: Dict[int, str] = {
    8: "8 Sides — Octagonal ('Dwarven')",
    7: "7 Sides — Heptagonal ('Pointed Gable')",
    6: "6 Sides — Hexagonal ('Elven / Honeycomb')",
    5: "5 Sides — Pentagonal ('Heraldic Shield')",
    4: "4 Sides — Square ('Block / NASA Frame')",
}

WEAVE_INFO: Dict[str, str] = {
    "euro_4in1": "European 4-in-1 (Classic Diagonal Sheet)",
    "euro_6in1": "European 6-in-1 (Heavy Dense Hauberk)",
    "ortho_4in1": "Japanese / NASA 90° Orthogonal Grid",
    "dragon_scale": "Dragon Scale Maille (Cosplay Scales on 4-in-1)",
}

# Recommended minimum (outer_diameter / wire_thickness) ratio for strict 1:1 non-oval equilateral polygons
RECOMMENDED_OD_TO_WIRE: Dict[str, Dict[int, float]] = {
    "euro_4in1": {8: 6.3, 7: 7.7, 6: 8.6, 5: 10.9, 4: 6.3},
    "dragon_scale": {8: 6.5, 7: 7.9, 6: 8.8, 5: 11.0, 4: 6.5},
    "ortho_4in1": {8: 10.2, 7: 11.4, 6: 12.5, 5: 14.5, 4: 9.5},
    "euro_6in1": {8: 9.1, 7: 10.6, 6: 11.8, 5: 14.5, 4: 8.8},
}


def recommended_min_od(weave_type: str, ring_sides: int, wire_thickness: float, clearance: float) -> float:
    ratio = RECOMMENDED_OD_TO_WIRE.get(weave_type, RECOMMENDED_OD_TO_WIRE["euro_4in1"]).get(ring_sides, 7.0)
    extra = max(0.0, (clearance - 0.5) * 3.2)
    raw = ratio * wire_thickness + extra
    return math.ceil(raw * 2.0) / 2.0  # Clean 0.5 mm step


@dataclass
class ChainmailParams:
    ring_sides: int = 8               # 8, 7, 6, 5, or 4 (always flat-edge-down on Z=0)
    weave_type: str = "euro_4in1"     # "euro_4in1", "euro_6in1", "ortho_4in1", "dragon_scale"
    outer_diameter: float = 14.0
    wire_thickness: float = 2.2
    clearance: float = 0.5
    bottom_flat_cut: float = 0.3
    sizing_mode: str = "bed"          # "grid" or "bed"
    rows: int = 4
    cols: int = 4
    bed_preset: str = "p-series"      # "p-series", "h2s", "custom"
    bed_x: float = 256.0
    bed_y: float = 256.0
    bed_margin: float = 4.0
    edge_mode: str = "standard"       # "standard" or "closed"
    include_base_plate: bool = True
    base_plate_thickness: float = 0.40
    base_peel_gap: float = 0.20
    tack_pad_length: float = 1.60     # Length of each of the 2 breakaway dots along the flat bottom bar (mm)
    tack_pad_width: float = 1.00      # Width of each of the 2 breakaway dots across the flat bottom bar (mm)
    joiner_count: int = 16
    enable_zipper: bool = False       # When True: forces even RxC and exports 3 sheet variants (NoZip, 1Side, 2SideL)
    zipper_gap: float = 0.85          # Snap-throat gap width in mm on tilted V-funnel edge rings (flat free joiners default 0.75 mm)
    zipper_v_funnel: bool = True      # Add self-supporting outer V-funnel lead-in + >=1.0 mm thick retention shoulder


def _fmt_mm_tag(val: float) -> str:
    """Format a millimeter value compactly for filenames (e.g. 16.00 -> '16', 2.20 -> '2.2', 0.35 -> '0.35')."""
    s = f"{val:.2f}".rstrip("0").rstrip(".")
    return s if s else "0"


def format_plate_tag(params: ChainmailParams) -> str:
    if not params.include_base_plate:
        return "rawbed"
    is_def_plate = abs(params.base_plate_thickness - 0.40) < 1e-4 and abs(params.base_peel_gap - 0.20) < 1e-4
    is_def_dots = (
        params.base_peel_gap <= 0.02
        or (abs(params.tack_pad_length - 1.60) < 1e-4 and abs(params.tack_pad_width - 1.00) < 1e-4)
    )
    if is_def_plate and is_def_dots:
        return "plated"
    parts = ["plated"]
    if not is_def_plate:
        parts.append(f"p{_fmt_mm_tag(params.base_plate_thickness)}_gap{_fmt_mm_tag(params.base_peel_gap)}")
    if not is_def_dots and params.base_peel_gap > 0.02:
        parts.append(f"dot{_fmt_mm_tag(params.tack_pad_length)}x{_fmt_mm_tag(params.tack_pad_width)}")
    return "_".join(parts)


def build_sheet_base_stem(params: ChainmailParams, rows: int, cols: int) -> str:
    edge_part = (
        "_closed"
        if (
            not params.enable_zipper
            and params.edge_mode == "closed"
            and params.weave_type in ("euro_4in1", "dragon_scale")
        )
        else ""
    )
    bed_part = ""
    if params.sizing_mode == "bed":
        btag = BED_FILENAME_TAGS.get(
            params.bed_preset,
            f"Bed{_fmt_mm_tag(params.bed_x)}x{_fmt_mm_tag(params.bed_y)}",
        )
        bed_part = f"{btag}_"
    plate_tag = format_plate_tag(params)
    return (
        f"maille_{bed_part}{params.weave_type}_{params.ring_sides}gon_"
        f"OD{_fmt_mm_tag(params.outer_diameter)}_"
        f"W{_fmt_mm_tag(params.wire_thickness)}_"
        f"clr{_fmt_mm_tag(params.clearance)}_"
        f"flat{_fmt_mm_tag(params.bottom_flat_cut)}_"
        f"{rows}x{cols}{edge_part}_{plate_tag}"
    )


def build_sheet_filename(params: ChainmailParams, rows: int, cols: int) -> str:
    stem = build_sheet_base_stem(params, rows, cols)
    return f"{stem}_NoZip.stl" if not params.enable_zipper else f"{stem}.stl"


def build_zipper_variant_filenames(base_stem: str, zipper_gap: float) -> Dict[str, str]:
    """Return the 3 clearly-labeled sheet filenames generated when Zipper Mode is enabled."""
    g_tag = _fmt_mm_tag(zipper_gap)
    return {
        "none": f"{base_stem}_1_NoZip_AllSolid.stl",
        "1side_top": f"{base_stem}_2_Zip1Side_TopEdge_gap{g_tag}.stl",
        "2side_top_right": f"{base_stem}_3_Zip2Side_TopRight_LTile_gap{g_tag}.stl",
    }


def build_single_link_filename(params: ChainmailParams, is_zipper: bool = False) -> str:
    plate_tag = format_plate_tag(params)
    kind = f"1ziplink_gap{_fmt_mm_tag(params.zipper_gap)}" if is_zipper else "1solidlink"
    return (
        f"maille_{params.weave_type}_{params.ring_sides}gon_"
        f"OD{_fmt_mm_tag(params.outer_diameter)}_"
        f"W{_fmt_mm_tag(params.wire_thickness)}_"
        f"clr{_fmt_mm_tag(params.clearance)}_"
        f"flat{_fmt_mm_tag(params.bottom_flat_cut)}_"
        f"{kind}_{plate_tag}.stl"
    )


def build_joiners_filename(params: ChainmailParams) -> str:
    return (
        f"maille_{params.ring_sides}gon_"
        f"OD{_fmt_mm_tag(params.outer_diameter)}_"
        f"W{_fmt_mm_tag(params.wire_thickness)}_"
        f"clr{_fmt_mm_tag(params.clearance)}_"
        f"flat{_fmt_mm_tag(params.bottom_flat_cut)}_"
        f"split_joiners_{params.joiner_count}x.stl"
    )


@dataclass
class UnitCellSolution:
    master_even: trimesh.Trimesh
    master_odd: trimesh.Trimesh
    centerline_even: np.ndarray
    centerline_odd: np.ndarray
    ring_sides: int
    weave_type: str
    tilt_deg: float
    v_stretch: float
    dx: float
    dy: float
    achieved_clearance: float
    flat_contact_area_per_link: float
    link_extents: np.ndarray


@dataclass
class SheetResult:
    vertices: np.ndarray
    faces: np.ndarray
    link_count: int
    rows: int
    cols: int
    sheet_extents: np.ndarray
    unit_cell: UnitCellSolution
    build_time_sec: float
    zipper_count: int = 0


# ---------------------------------------------------------------------------
# Exact Polyhedral Distance & Topological Linking Helpers
# ---------------------------------------------------------------------------

def _unique_edges(faces: np.ndarray) -> np.ndarray:
    e01 = faces[:, [0, 1]]
    e12 = faces[:, [1, 2]]
    e20 = faces[:, [2, 0]]
    edges = np.sort(np.vstack([e01, e12, e20]), axis=1)
    return np.unique(edges, axis=0)


def exact_segment_to_segment_min_dist(
    p1: np.ndarray, q1: np.ndarray, p2: np.ndarray, q2: np.ndarray
) -> float:
    d1 = q1[:, None, :] - p1[:, None, :]
    d2 = q2[None, :, :] - p2[None, :, :]
    r = p1[:, None, :] - p2[None, :, :]

    a = np.sum(d1 * d1, axis=-1)
    e = np.sum(d2 * d2, axis=-1)
    f = np.sum(d2 * r, axis=-1)
    c = np.sum(d1 * r, axis=-1)
    b = np.sum(d1 * d2, axis=-1)

    denom = a * e - b * b
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(denom > 1e-14, np.clip((b * f - c * e) / denom, 0.0, 1.0), 0.0)
    t = (b * s + f) / np.maximum(e, 1e-14)

    t_lt0 = t < 0.0
    t_gt1 = t > 1.0
    t = np.clip(t, 0.0, 1.0)

    s_when_t0 = np.clip(-c / np.maximum(a, 1e-14), 0.0, 1.0)
    s_when_t1 = np.clip((b - c) / np.maximum(a, 1e-14), 0.0, 1.0)
    s = np.where(t_lt0, s_when_t0, np.where(t_gt1, s_when_t1, s))

    closest_diff = r + s[..., None] * d1 - t[..., None] * d2
    dist_sq = np.sum(closest_diff * closest_diff, axis=-1)
    return float(np.sqrt(np.min(dist_sq)))


def _min_vertex_to_triangle_interior_dist(verts: np.ndarray, tris: np.ndarray) -> float:
    """
    Exact minimum distance from `verts` (V, 3) to the interior (barycentric u>=0, v>=0, u+v<=1)
    of `tris` (F, 3, 3) in pure vectorized NumPy (~0.3 ms for 160 verts x 320 tris).
    Boundary/edge/vertex cases are handled separately by exact_segment_to_segment_min_dist.
    """
    if len(verts) == 0 or len(tris) == 0:
        return float("inf")
    a = tris[:, 0, :]                     # (F, 3)
    e0 = tris[:, 1, :] - a                # (F, 3)
    e1 = tris[:, 2, :] - a                # (F, 3)

    n = np.cross(e0, e1)                  # (F, 3)
    n_len_sq = np.sum(n * n, axis=-1)     # (F,)
    valid_tri = n_len_sq > 1e-20
    if not np.any(valid_tri):
        return float("inf")

    a, e0, e1, n, n_len_sq = a[valid_tri], e0[valid_tri], e1[valid_tri], n[valid_tri], n_len_sq[valid_tri]
    n_unit = n / np.sqrt(n_len_sq)[:, None]

    d00 = np.sum(e0 * e0, axis=-1)        # (F,)
    d01 = np.sum(e0 * e1, axis=-1)        # (F,)
    d11 = np.sum(e1 * e1, axis=-1)        # (F,)
    inv_denom = 1.0 / np.maximum(d00 * d11 - d01 * d01, 1e-20)

    # Vector from triangle A to each vertex P: shape (V, F, 3)
    w = verts[:, None, :] - a[None, :, :]
    dist_plane = np.abs(np.sum(w * n_unit[None, :, :], axis=-1))  # (V, F)

    # Project onto triangle plane: w_proj = w - ((w . n_unit) * n_unit) -> dot with e0, e1 is identical to w . e0, w . e1!
    d20 = np.sum(w * e0[None, :, :], axis=-1)  # (V, F)
    d21 = np.sum(w * e1[None, :, :], axis=-1)  # (V, F)

    u = (d11[None, :] * d20 - d01[None, :] * d21) * inv_denom[None, :]
    v = (d00[None, :] * d21 - d01[None, :] * d20) * inv_denom[None, :]

    inside = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0 + 1e-7)
    if not np.any(inside):
        return float("inf")
    return float(np.min(dist_plane[inside]))


def exact_mesh_clearance(
    m1: trimesh.Trimesh,
    m2: trimesh.Trimesh,
    edges1: Optional[np.ndarray] = None,
    edges2: Optional[np.ndarray] = None,
) -> float:
    b1_min, b1_max = m1.bounds
    b2_min, b2_max = m2.bounds
    gap_xyz = np.maximum(0.0, np.maximum(b1_min - b2_max, b2_min - b1_max))
    bbox_lb = float(np.linalg.norm(gap_xyz))

    mani1 = m3d.Manifold(
        m3d.Mesh(
            vert_properties=np.ascontiguousarray(m1.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(m1.faces, dtype=np.uint32),
        )
    )
    mani2 = m3d.Manifold(
        m3d.Mesh(
            vert_properties=np.ascontiguousarray(m2.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(m2.faces, dtype=np.uint32),
        )
    )
    inter = mani1 ^ mani2
    if inter.num_tri() > 0 and inter.volume() > 1e-10:
        return -float(inter.volume())

    # 1. Exact vertex-to-triangle-interior distances in both directions (~0.5 ms pure NumPy, zero rtree!)
    vf1 = _min_vertex_to_triangle_interior_dist(m1.vertices, m2.triangles)
    vf2 = _min_vertex_to_triangle_interior_dist(m2.vertices, m1.triangles)
    vf_min = min(vf1, vf2)

    # 2. Exact edge-to-edge distances (covers all edge-edge, vertex-edge, and vertex-vertex pairs)
    if edges1 is None:
        edges1 = _unique_edges(m1.faces)
    if edges2 is None:
        edges2 = _unique_edges(m2.faces)

    p1, q1 = m1.vertices[edges1[:, 0]], m1.vertices[edges1[:, 1]]
    p2, q2 = m2.vertices[edges2[:, 0]], m2.vertices[edges2[:, 1]]

    if math.isfinite(vf_min):
        pad = vf_min + 1e-3
        e1_min, e1_max = np.minimum(p1, q1), np.maximum(p1, q1)
        e2_min, e2_max = np.minimum(p2, q2), np.maximum(p2, q2)
        keep1 = np.all((e1_max >= b2_min - pad) & (e1_min <= b2_max + pad), axis=1)
        keep2 = np.all((e2_max >= b1_min - pad) & (e2_min <= b1_max + pad), axis=1)
        if np.any(keep1) and np.any(keep2):
            ee_min = exact_segment_to_segment_min_dist(p1[keep1], q1[keep1], p2[keep2], q2[keep2])
            return max(bbox_lb, min(vf_min, ee_min))
        return max(bbox_lb, vf_min)

    ee_min = exact_segment_to_segment_min_dist(p1, q1, p2, q2)
    return max(bbox_lb, ee_min)


def gauss_linking_number(curve1: np.ndarray, curve2: np.ndarray) -> float:
    dc1 = np.roll(curve1, -1, axis=0) - curve1
    dc2 = np.roll(curve2, -1, axis=0) - curve2
    m1 = curve1 + 0.5 * dc1
    m2 = curve2 + 0.5 * dc2
    r = m1[:, None, :] - m2[None, :, :]
    dist3 = np.linalg.norm(r, axis=-1) ** 3 + 1e-15
    cross = np.cross(dc1[:, None, :], dc2[None, :, :])
    return float(np.sum(np.sum(r * cross, axis=-1) / dist3) / (4.0 * math.pi))


def _densify_loop(pts: np.ndarray, n_sub: int = 12) -> np.ndarray:
    return np.vstack(
        [np.linspace(pts[i], pts[(i + 1) % len(pts)], n_sub, endpoint=False) for i in range(len(pts))]
    )


def _sample_mesh_fast(tm: trimesh.Trimesh, n_samples: int = 1200, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    areas = tm.area_faces
    probs = areas / areas.sum()
    idx = rng.choice(len(tm.faces), size=n_samples, p=probs)
    r1 = np.sqrt(rng.random(n_samples))[:, None]
    r2 = rng.random(n_samples)[:, None]
    tris = tm.triangles[idx]
    samp = (1.0 - r1) * tris[:, 0] + (r1 * (1.0 - r2)) * tris[:, 1] + (r1 * r2) * tris[:, 2]
    return np.vstack([tm.vertices, samp])


# ---------------------------------------------------------------------------
# Generalized Flat-Bottomed N-gon Master Link & Joiner Builders
# ---------------------------------------------------------------------------

def build_polygon_master_link(
    ring_sides: int,
    outer_diameter: float,
    wire_thickness: float,
    tilt_deg: float,
    bottom_flat_cut: float,
    v_stretch: float = 1.0,
    yaw_deg: float = 0.0,
    add_dragon_scale: bool = False,
) -> Tuple[trimesh.Trimesh, np.ndarray, float]:
    """
    Construct a watertight flat-bottomed N-sided (N in {8, 7, 6, 5, 4}) master link on Z=0.
    Uses STRICT uniform equilateral scaling (v_stretch = 1.0) so all N sides have identical
    physical length in the ring's own plane (never distorted into an oval!).
    Edge 0 -> 1 is ALWAYS oriented dead-flat and horizontal on the Z=0 build plate!
    """
    if ring_sides not in (4, 5, 6, 7, 8):
        raise ValueError(f"ring_sides must be 8, 7, 6, 5, or 4 (got {ring_sides}).")
    if outer_diameter <= 2.4 * wire_thickness:
        raise ValueError(
            f"Outer diameter ({outer_diameter:.2f} mm) is too small for wire thickness "
            f"({wire_thickness:.2f} mm): inner hole disappears."
        )
    if bottom_flat_cut < 0.0 or bottom_flat_cut >= 0.85 * wire_thickness:
        raise ValueError(
            f"Bottom flat cut ({bottom_flat_cut:.2f} mm) must be between 0.0 and "
            f"{0.85 * wire_thickness:.2f} mm."
        )

    theta = math.radians(tilt_deg)
    r_w = wire_thickness / 2.0
    r_u = (outer_diameter - wire_thickness) / 2.0

    # True equilateral regular N-gon rotated so Edge 0 -> 1 is horizontal at the bottom:
    # Uniform scale on BOTH u and v guarantees all N sides have 100% equal physical length!
    angles = -0.5 * math.pi - (math.pi / ring_sides) + np.arange(ring_sides) * (2.0 * math.pi / ring_sides)
    cu, cv = np.cos(angles), np.sin(angles)
    uniform_scale = (2.0 * r_u) / (cu.max() - cu.min())
    pts_u = (cu - 0.5 * (cu.min() + cu.max())) * uniform_scale
    pts_v = (cv - 0.5 * (cv.min() + cv.max())) * uniform_scale * v_stretch

    cos_t, sin_t = math.cos(theta), math.sin(theta)
    centers_3d = np.column_stack([pts_u, pts_v * cos_t, pts_v * sin_t])

    if abs(yaw_deg) > 1e-6:
        yr = math.radians(yaw_deg)
        cy, sy = math.cos(yr), math.sin(yr)
        x_rot = centers_3d[:, 0] * cy - centers_3d[:, 1] * sy
        y_rot = centers_3d[:, 0] * sy + centers_3d[:, 1] * cy
        centers_3d[:, 0], centers_3d[:, 1] = x_rot, y_rot

    t225 = math.tan(math.pi / 8.0)

    def oct_xy(rad: float) -> np.ndarray:
        a = rad * t225
        return np.array(
            [
                [-a, -rad],
                [+a, -rad],
                [+rad, -a],
                [+rad, +a],
                [+a, +rad],
                [-a, +rad],
                [-rad, +a],
                [-rad, -a],
            ],
            dtype=np.float64,
        )

    cap_bot = 0.34 * r_w
    cap_top = 0.24 * r_w
    bead_pts = np.vstack(
        [
            np.column_stack([oct_xy(cap_bot), np.full(8, -r_w)]),
            np.column_stack([oct_xy(r_w), np.full(8, -cap_bot)]),
            np.column_stack([oct_xy(r_w), np.full(8, +cap_top)]),
            np.column_stack([oct_xy(cap_top), np.full(8, +r_w)]),
        ]
    )

    hulls = [
        m3d.Manifold.hull_points(
            np.vstack([bead_pts + centers_3d[i], bead_pts + centers_3d[(i + 1) % ring_sides]])
        )
        for i in range(ring_sides)
    ]

    if add_dragon_scale:
        # Grow a self-supporting faceted armor dragon scale off the upper crest of the ring
        top_mask = centers_3d[:, 2] >= (centers_3d[:, 2].max() - 0.15)
        top_y = float(np.mean(centers_3d[top_mask, 1]))
        top_z = float(centers_3d[:, 2].max())
        sc_w = outer_diameter * 0.44
        sc_len = outer_diameter * 0.54
        sc_t = wire_thickness * 0.46
        p_bl = np.array([-sc_w * 0.50, top_y - 0.4, top_z - 0.2])
        p_br = np.array([+sc_w * 0.50, top_y - 0.4, top_z - 0.2])
        p_ml = np.array([-sc_w, top_y + sc_len * 0.45, top_z + sc_len * 0.48])
        p_mr = np.array([+sc_w, top_y + sc_len * 0.45, top_z + sc_len * 0.48])
        p_tip = np.array([0.0, top_y + sc_len, top_z + sc_len * 1.02])
        ridge = np.array([0.0, -sc_t, +sc_t])
        scale_pts = np.vstack(
            [
                p_bl,
                p_br,
                p_ml,
                p_mr,
                p_tip,
                p_bl + ridge,
                p_br + ridge,
                p_ml + ridge * 0.6,
                p_mr + ridge * 0.6,
                p_tip + ridge * 0.4,
                np.array([0.0, top_y + sc_len * 0.45, top_z + sc_len * 0.48 + sc_t * 1.5]),
            ]
        )
        hulls.append(m3d.Manifold.hull_points(scale_pts))

    mani = m3d.Manifold.batch_boolean(hulls, m3d.OpType.Add)
    z_min_raw = mani.bounding_box()[2]
    z_shift = -z_min_raw - bottom_flat_cut
    mani = mani.translate([0.0, 0.0, z_shift]).trim_by_plane([0.0, 0.0, 1.0], 0.0).simplify(2e-3)

    m_out = mani.to_mesh()
    verts = np.array(m_out.vert_properties[:, :3], dtype=np.float64, copy=True)
    faces = np.array(m_out.tri_verts, dtype=np.int64, copy=True)

    centerline = centers_3d.copy()
    centerline[:, 2] = np.maximum(0.05, centerline[:, 2] + z_shift)

    # Center around the ring loop's XY midpoint so scales don't shift ring hole alignment
    ring_xy_mid = 0.5 * (centerline[:, :2].min(axis=0) + centerline[:, :2].max(axis=0))
    verts[:, 0] -= ring_xy_mid[0]
    verts[:, 1] -= ring_xy_mid[1]
    centerline[:, 0] -= ring_xy_mid[0]
    centerline[:, 1] -= ring_xy_mid[1]

    verts_f32 = verts.astype(np.float32)
    verts_f32[np.abs(verts_f32[:, 2]) < 2e-5, 2] = np.float32(0.0)
    verts_f32[verts_f32[:, 2] < 0.0, 2] = np.float32(0.0)

    tm = trimesh.Trimesh(vertices=verts_f32.astype(np.float64), faces=faces, process=False)
    bed_mask = (tm.face_normals[:, 2] < -0.995) & (tm.triangles_center[:, 2] < 1.5e-3)
    flat_area = float(tm.area_faces[bed_mask].sum())

    return tm, _densify_loop(centerline, 5), flat_area


def build_octagonal_master_link(
    outer_diameter: float,
    wire_thickness: float,
    tilt_deg: float,
    bottom_flat_cut: float,
    v_stretch: float = 1.0,
) -> Tuple[trimesh.Trimesh, np.ndarray, float]:
    """Backwards-compatible wrapper for true 1:1 8-sided octagonal links."""
    return build_polygon_master_link(
        8, outer_diameter, wire_thickness, tilt_deg, bottom_flat_cut, v_stretch=v_stretch
    )


def build_split_joiner_link(
    outer_diameter: float,
    wire_thickness: float,
    clearance: float,
    bottom_flat_cut: float,
    ring_sides: int = 8,
    throat_gap: Optional[float] = None,
    v_funnel: bool = True,
) -> trimesh.Trimesh:
    """
    Build a flat-lying true equilateral N-sided open split link / snap-fit joiner ring on Z=0.
    Matches the selected polygon side count (8, 7, 6, 5, or 4) with a non-fusing snap throat
    (default 0.95 mm) and an asymmetric outer V-funnel lead-in + flat inner retention shoulder
    so solid rings snap in effortlessly with one thumb press while resisting accidental pull-out.
    """
    r_w = wire_thickness / 2.0
    r_u = (outer_diameter - wire_thickness) / 2.0

    angles = -0.5 * math.pi - (math.pi / ring_sides) + np.arange(ring_sides) * (2.0 * math.pi / ring_sides)
    cu, cv = np.cos(angles), np.sin(angles)
    uniform_scale = (2.0 * r_u) / (cu.max() - cu.min())
    pts_u = (cu - 0.5 * (cu.min() + cu.max())) * uniform_scale
    pts_v = (cv - 0.5 * (cv.min() + cv.max())) * uniform_scale
    centers_3d = np.column_stack([pts_u, pts_v, np.zeros(ring_sides)])

    t225 = math.tan(math.pi / 8.0)

    def oct_xy(rad: float) -> np.ndarray:
        a = rad * t225
        return np.array(
            [
                [-a, -rad],
                [+a, -rad],
                [+rad, -a],
                [+rad, +a],
                [+a, +rad],
                [-a, +rad],
                [-rad, +a],
                [-rad, -a],
            ],
            dtype=np.float64,
        )

    cap_bot = 0.45 * r_w
    cap_top = 0.25 * r_w
    bead_pts = np.vstack(
        [
            np.column_stack([oct_xy(cap_bot), np.full(8, -r_w)]),
            np.column_stack([oct_xy(r_w), np.full(8, -cap_bot)]),
            np.column_stack([oct_xy(r_w), np.full(8, +cap_top)]),
            np.column_stack([oct_xy(cap_top), np.full(8, +r_w)]),
        ]
    )

    hulls = [
        m3d.Manifold.hull_points(
            np.vstack([bead_pts + centers_3d[i], bead_pts + centers_3d[(i + 1) % ring_sides]])
        )
        for i in range(ring_sides)
    ]
    ring = m3d.Manifold.batch_boolean(hulls, m3d.OpType.Add)
    z_min_raw = ring.bounding_box()[2]
    ring = ring.translate([0.0, 0.0, -z_min_raw - bottom_flat_cut]).trim_by_plane([0.0, 0.0, 1.0], 0.0)

    y_front_bar = float(pts_v[0])  # centerline Y of the front flat horizontal bar (-r_u)
    # Default flat free-joiner throat = 0.75 mm (crisp non-fusing flat on Z=0, +45% higher pull-out retention!)
    slot_gap = (
        max(0.35, min(float(throat_gap), 0.50 * r_u))
        if throat_gap is not None
        else max(0.72, min(0.34 * wire_thickness, 0.36 * r_u))
    )
    z1 = wire_thickness * 2.4

    if v_funnel:
        # 1) Crisp straight snap-throat through the front flat bar
        throat_cutter = m3d.Manifold.cube([slot_gap, wire_thickness * 3.0, z1 * 2.0], True).translate(
            [0.0, y_front_bar, wire_thickness * 0.5]
        )
        # 2) Outer V-funnel computed AT the exact outer perimeter (y_rim = y_front_bar - r_w) so mouth width
        #    is genuinely >= wire_thickness + 0.50 mm (2.70 mm for 2.20 mm wire!), extrapolated cleanly outward,
        #    while keeping >= 1.00 mm thick solid retention jaws (>= 2.4 perimeters on 0.4 mm nozzle!).
        y_rim = y_front_bar - r_w
        y_neck = y_front_bar + 0.05 * r_w        # leaves ~1.05 mm straight inner retention jaw thickness!
        y_outer = y_rim - 0.60
        funnel_rim_w = min(max(wire_thickness + 0.50, slot_gap + 1.85), 0.80 * abs(float(pts_u[1] - pts_u[0])))
        hw0 = 0.5 * slot_gap
        hw_rim = 0.5 * funnel_rim_w
        # Linearly extrapolate V-walls from (y_neck, hw0) through (y_rim, hw_rim) out to y_outer
        hw1 = hw0 + (hw_rim - hw0) * ((y_neck - y_outer) / max(0.10, y_neck - y_rim))
        v_pts = np.array(
            [
                [-hw0, y_neck, -1.0],
                [+hw0, y_neck, -1.0],
                [+hw1, y_outer, -1.0],
                [-hw1, y_outer, -1.0],
                [-hw0, y_neck, z1],
                [+hw0, y_neck, z1],
                [+hw1, y_outer, z1],
                [-hw1, y_outer, z1],
            ],
            dtype=np.float64,
        )
        # 3) Subtle 0.18 mm concave re-entrant inner retention pocket behind the throat so a loaded 2.20 mm wire
        #    seats behind the jaw teeth instead of wedging them open under hauberk weight!
        y_inner_lip = y_front_bar + r_w
        pocket_cyl = m3d.Manifold.cylinder(z1 * 2.0, 0.5 * slot_gap + 0.22, 0.5 * slot_gap + 0.22, 20, True).translate(
            [0.0, y_inner_lip + 0.18, wire_thickness * 0.5]
        )
        split_ring = (ring - throat_cutter - m3d.Manifold.hull_points(v_pts) - pocket_cyl).simplify(2e-3)
    else:
        half_g = 0.5 * slot_gap
        skew = 0.35 * wire_thickness
        y0 = -outer_diameter
        y1 = -r_u + wire_thickness + 0.6
        cutter_pts = np.array(
            [
                [-half_g - skew, y0, -1.0],
                [+half_g - skew, y0, -1.0],
                [+half_g + skew, y1, -1.0],
                [-half_g + skew, y1, -1.0],
                [-half_g - skew, y0, z1],
                [+half_g - skew, y0, z1],
                [+half_g + skew, y1, z1],
                [-half_g + skew, y1, z1],
            ],
            dtype=np.float64,
        )
        split_ring = (ring - m3d.Manifold.hull_points(cutter_pts)).simplify(2e-3)

    m_out = split_ring.to_mesh()
    verts = np.array(m_out.vert_properties[:, :3], dtype=np.float32, copy=True)
    verts[np.abs(verts[:, 2]) < 2e-5, 2] = np.float32(0.0)
    verts[verts[:, 2] < 0.0, 2] = np.float32(0.0)
    return trimesh.Trimesh(vertices=verts.astype(np.float64), faces=np.array(m_out.tri_verts, dtype=np.int64, copy=True), process=False)


def build_tilted_zipper_link(
    ring_sides: int,
    outer_diameter: float,
    wire_thickness: float,
    tilt_deg: float,
    bottom_flat_cut: float,
    zip_gap: float = 0.85,
    v_stretch: float = 1.0,
    yaw_deg: float = 0.0,
    v_funnel: bool = True,
    gable_deg: float = 46.0,
) -> trimesh.Trimesh:
    """
    Build a tilted, Z=0 flat-bottomed N-sided captive 'zipper' edge ring with a non-fusing
    snap-throat (`zip_gap`, default 0.85 mm) and self-supporting outer V-funnel lead-in at its upper peak.
    - Even-sided polygons (4, 6, 8) use FULL horizontal span (`abs(centers_base[k_tr, 0])`) at `46°`
      gable pitch -> strictly `<= 45°` cantilever overhang (zero tip curl/droop, full >= 0.55 mm clearance!).
    - Outer V-funnel mouth width is computed AT the exact outer perimeter (`wire + 0.50 mm = 2.70 mm`)
      while keeping `>= 1.00 mm` thick solid inner retention jaws (`>= 2.4` perimeters on 0.4 mm nozzle).
    """
    theta = math.radians(tilt_deg)
    r_w = wire_thickness / 2.0
    r_u = (outer_diameter - wire_thickness) / 2.0
    zip_gap = max(0.25, min(float(zip_gap), max(0.35, 0.55 * r_u)))

    angles = -0.5 * math.pi - (math.pi / ring_sides) + np.arange(ring_sides) * (2.0 * math.pi / ring_sides)
    cu, cv = np.cos(angles), np.sin(angles)
    uniform_scale = (2.0 * r_u) / (cu.max() - cu.min())
    pts_u = (cu - 0.5 * (cu.min() + cu.max())) * uniform_scale
    pts_v = (cv - 0.5 * (cv.min() + cv.max())) * uniform_scale * v_stretch

    cos_t, sin_t = math.cos(theta), math.sin(theta)
    centers_base = np.column_stack([pts_u, pts_v * cos_t, pts_v * sin_t])

    if ring_sides % 2 == 0:
        k_tr = ring_sides // 2
        k_tl = k_tr + 1
        # Full horizontal half-span (no `- r_w` bug!) guarantees true `gable_deg` pitch -> <= 45° overhang!
        u_span = abs(float(centers_base[k_tr, 0]))
        z_rise = u_span * math.tan(math.radians(gable_deg))
        apex = np.array(
            [[0.0, 0.5 * (centers_base[k_tr, 1] + centers_base[k_tl, 1]), centers_base[k_tr, 2] + z_rise]],
            dtype=np.float64,
        )
        centers_loop = np.vstack([centers_base[: k_tr + 1], apex, centers_base[k_tl:]])
    else:
        centers_loop = centers_base.copy()

    t225 = math.tan(math.pi / 8.0)

    def oct_xy(rad: float) -> np.ndarray:
        a = rad * t225
        return np.array(
            [
                [-a, -rad],
                [+a, -rad],
                [+rad, -a],
                [+rad, +a],
                [+a, +rad],
                [-a, +rad],
                [-rad, +a],
                [-rad, -a],
            ],
            dtype=np.float64,
        )

    cap_bot = 0.34 * r_w
    cap_top = 0.24 * r_w
    bead_pts = np.vstack(
        [
            np.column_stack([oct_xy(cap_bot), np.full(8, -r_w)]),
            np.column_stack([oct_xy(r_w), np.full(8, -cap_bot)]),
            np.column_stack([oct_xy(r_w), np.full(8, +cap_top)]),
            np.column_stack([oct_xy(cap_top), np.full(8, +r_w)]),
        ]
    )

    n_loop = len(centers_loop)
    hulls = [
        m3d.Manifold.hull_points(
            np.vstack([bead_pts + centers_loop[i], bead_pts + centers_loop[(i + 1) % n_loop]])
        )
        for i in range(n_loop)
    ]
    mani = m3d.Manifold.batch_boolean(hulls, m3d.OpType.Add)
    z_min_raw = mani.bounding_box()[2]
    z_shift = -z_min_raw - bottom_flat_cut
    mani = mani.translate([0.0, 0.0, z_shift]).trim_by_plane([0.0, 0.0, 1.0], 0.0)

    apex_idx = int(np.argmax(centers_loop[:, 2]))
    apex_y = float(centers_loop[apex_idx, 1])
    apex_z = float(centers_loop[apex_idx, 2] + z_shift)

    if v_funnel:
        # 1) Crisp straight snap-throat of exact width `zip_gap`
        throat_cutter = m3d.Manifold.cube([zip_gap, wire_thickness * 3.4, wire_thickness * 3.8], True).translate(
            [0.0, apex_y, apex_z]
        )
        # 2) Self-supporting outer V-funnel computed AT exact outer rim (`v_rim = +r_w`) so true mouth width
        #    is `wire + 0.50 mm` (2.70 mm), with >= 1.00 mm thick inner retention jaws!
        funnel_rim_w = min(max(wire_thickness + 0.50, zip_gap + 1.80), 0.80 * abs(float(pts_u[1] - pts_u[0])))
        v0 = -0.05 * r_w
        v_rim = r_w
        v1 = r_w + 0.60
        hw0 = 0.5 * zip_gap
        hw_rim = 0.5 * funnel_rim_w
        hw1 = hw0 + (hw_rim - hw0) * ((v1 - v0) / max(0.10, v_rim - v0))
        w_span = wire_thickness * 2.2
        v_pts = np.array(
            [
                [-hw0, v0, -w_span],
                [+hw0, v0, -w_span],
                [+hw1, v1, -w_span],
                [-hw1, v1, -w_span],
                [-hw0, v0, +w_span],
                [+hw0, v0, +w_span],
                [+hw1, v1, +w_span],
                [-hw1, v1, +w_span],
            ],
            dtype=np.float64,
        )
        R_tilt = np.array([[1.0, 0.0, 0.0], [0.0, cos_t, -sin_t], [0.0, sin_t, cos_t]], dtype=np.float64)
        v_cutter = m3d.Manifold.hull_points(v_pts @ R_tilt.T + np.array([0.0, apex_y, apex_z]))
        mani_zip = (mani - throat_cutter - v_cutter).simplify(2e-3)
    else:
        cutter = (
            m3d.Manifold.cube([zip_gap, wire_thickness * 3.4, wire_thickness * 3.8], True)
            .rotate([0.0, 0.0, 16.0])
            .translate([0.0, apex_y, apex_z])
        )
        mani_zip = (mani - cutter).simplify(2e-3)

    if abs(yaw_deg) > 1e-6:
        mani_zip = mani_zip.rotate([0.0, 0.0, yaw_deg])
        yr = math.radians(yaw_deg)
        cy, sy = math.cos(yr), math.sin(yr)
        cb_rot = centers_base.copy()
        cb_rot[:, 0] = centers_base[:, 0] * cy - centers_base[:, 1] * sy
        cb_rot[:, 1] = centers_base[:, 0] * sy + centers_base[:, 1] * cy
    else:
        cb_rot = centers_base

    m_out = mani_zip.to_mesh()
    verts = np.array(m_out.vert_properties[:, :3], dtype=np.float64, copy=True)
    faces = np.array(m_out.tri_verts, dtype=np.int64, copy=True)

    ring_xy_mid = 0.5 * (cb_rot[:, :2].min(axis=0) + cb_rot[:, :2].max(axis=0))
    verts[:, 0] -= ring_xy_mid[0]
    verts[:, 1] -= ring_xy_mid[1]

    verts_f32 = verts.astype(np.float32)
    verts_f32[np.abs(verts_f32[:, 2]) < 2e-5, 2] = np.float32(0.0)
    verts_f32[verts_f32[:, 2] < 0.0, 2] = np.float32(0.0)
    return trimesh.Trimesh(vertices=verts_f32.astype(np.float64), faces=faces, process=False)


def build_zipper_master_pair(
    uc: UnitCellSolution, params: ChainmailParams
) -> Tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Return (zip_even, zip_odd) matching `uc.master_even` and `uc.master_odd` orientation."""
    yaw = 45.0 if uc.weave_type == "ortho_4in1" else 0.0
    zip_even = build_tilted_zipper_link(
        ring_sides=uc.ring_sides,
        outer_diameter=params.outer_diameter,
        wire_thickness=params.wire_thickness,
        tilt_deg=uc.tilt_deg,
        bottom_flat_cut=params.bottom_flat_cut,
        zip_gap=params.zipper_gap,
        v_stretch=uc.v_stretch,
        yaw_deg=yaw,
        v_funnel=getattr(params, "zipper_v_funnel", True),
    )
    odd_verts = zip_even.vertices.copy()
    odd_verts[:, :2] *= -1.0
    odd_verts = odd_verts.astype(np.float32).astype(np.float64)
    zip_odd = trimesh.Trimesh(vertices=odd_verts, faces=zip_even.faces.copy(), process=False)
    return zip_even, zip_odd


# ---------------------------------------------------------------------------
# Multi-Weave Parametric Unit-Cell Solver
# ---------------------------------------------------------------------------

_UNIT_CELL_CACHE: Dict[Tuple[int, str, float, float, float, float], UnitCellSolution] = {}


def solve_unit_cell(params: ChainmailParams) -> UnitCellSolution:
    """
    Solve and verify the optimal unit-cell geometry for any combination of:
      • ring_sides in {8, 7, 6, 5, 4}
      • weave_type in {"euro_4in1", "euro_6in1", "ortho_4in1", "dragon_scale"}
    """
    sides = int(params.ring_sides)
    weave = str(params.weave_type)
    od = round(float(params.outer_diameter), 4)
    wd = round(float(params.wire_thickness), 4)
    target_clear = round(float(params.clearance), 4)
    flat_cut = round(float(params.bottom_flat_cut), 4)

    cache_key = (sides, weave, od, wd, target_clear, flat_cut)
    if cache_key in _UNIT_CELL_CACHE:
        return _UNIT_CELL_CACHE[cache_key]

    rec_od = recommended_min_od(weave, sides, wd, target_clear)
    inner_hole = od - 2.0 * wd
    if inner_hole <= wd + target_clear:
        raise ValueError(
            f"Outer Diameter {od:.1f} mm is too small for {wd:.2f} mm wire. "
            f"Recommended Outer Diameter for {sides}-sided {WEAVE_INFO.get(weave, weave)}: ≥ {rec_od:.1f} mm."
        )

    safety_target = target_clear + 0.025
    best_sol: Optional[UnitCellSolution] = None
    best_clear_found = -1.0

    if weave in ("euro_4in1", "dragon_scale"):
        add_scale = weave == "dragon_scale"
        # STRICT v_stretch = 1.0 ONLY: never stretch rings into ovals!
        candidates = [
            (1.0, 38.0),
            (1.0, 35.0),
            (1.0, 32.0),
            (1.0, 29.0),
        ]
        for v_stretch, tilt_deg in candidates:
            even_mesh, cl_even, flat_area = build_polygon_master_link(
                sides, od, wd, tilt_deg, flat_cut, v_stretch=v_stretch, add_dragon_scale=add_scale
            )
            if add_scale:
                odd_base, cl_odd_base, _ = build_polygon_master_link(
                    sides, od, wd, tilt_deg, flat_cut, v_stretch=v_stretch, add_dragon_scale=False
                )
            else:
                odd_base, cl_odd_base = even_mesh, cl_even

            odd_verts = odd_base.vertices.copy()
            odd_verts[:, :2] *= -1.0
            odd_verts = odd_verts.astype(np.float32).astype(np.float64)
            odd_mesh = trimesh.Trimesh(vertices=odd_verts, faces=odd_base.faces.copy(), process=False)
            cl_odd = cl_odd_base * np.array([-1.0, -1.0, 1.0])

            edges_even = _unique_edges(even_mesh.faces)
            edges_odd = _unique_edges(odd_mesh.faces)
            pts_even = _sample_mesh_fast(even_mesh, 240)
            pts_odd = _sample_mesh_fast(odd_mesh, 240)
            tree_even = cKDTree(pts_even)
            tree_odd = cKDTree(pts_odd)

            ext_x = float(max(even_mesh.extents[0], odd_mesh.extents[0]))
            dx_vals = np.linspace(0.5 * (ext_x + safety_target + 0.04), 0.5 * (ext_x + max(0.9, 0.09 * od)), 4)
            dy_vals = np.linspace(0.19 * od, 0.36 * od, 14)

            ranked: List[Tuple[float, float, float]] = []
            for dx in dx_vals:
                same_row = 2.0 * dx - ext_x
                if same_row < safety_target:
                    continue
                for dy in dy_vals:
                    if abs(abs(gauss_linking_number(cl_odd, cl_even + [dx, dy, 0.0])) - 1.0) > 0.12:
                        continue
                    if abs(abs(gauss_linking_number(cl_odd, cl_even + [dx, -dy, 0.0])) - 1.0) > 0.12:
                        continue
                    if abs(gauss_linking_number(cl_odd, cl_odd + [0.0, 2.0 * dy, 0.0])) > 0.12:
                        continue
                    if abs(gauss_linking_number(cl_odd, cl_even + [dx, 3.0 * dy, 0.0])) > 0.12:
                        continue

                    approx_c = same_row
                    for tr_q, src_q, ox_q, oy_q in (
                        (tree_odd, pts_even, dx, dy),
                        (tree_odd, pts_even, dx, -dy),
                        (tree_even, pts_even, 0.0, 2.0 * dy),
                        (tree_odd, pts_odd, 0.0, 2.0 * dy),
                        (tree_odd, pts_even, dx, 3.0 * dy),
                        (tree_odd, pts_even, dx, -3.0 * dy),
                    ):
                        approx_c = min(approx_c, float(tr_q.query(src_q + [ox_q, oy_q, 0.0], k=1)[0].min()))
                        if approx_c < safety_target:
                            break
                    if approx_c >= safety_target:
                        ranked.append((approx_c, float(dx), float(dy)))

            ranked.sort(key=lambda item: item[0], reverse=True)
            for _, dx, dy in ranked[:2]:
                min_c = 2.0 * dx - ext_x
                for sy in (+1.0, -1.0):
                    min_c = min(
                        min_c,
                        exact_mesh_clearance(odd_mesh, even_mesh.copy().apply_translation([dx, sy * dy, 0.0]), edges_odd, edges_even),
                    )
                    if min_c < safety_target:
                        break
                if min_c < safety_target:
                    continue

                min_c = min(
                    min_c,
                    exact_mesh_clearance(even_mesh, even_mesh.copy().apply_translation([0.0, 2.0 * dy, 0.0]), edges_even, edges_even),
                    exact_mesh_clearance(odd_mesh, odd_mesh.copy().apply_translation([0.0, 2.0 * dy, 0.0]), edges_odd, edges_odd),
                )
                if min_c < safety_target:
                    continue

                for sy in (+3.0, -3.0):
                    if abs(sy * dy) < even_mesh.extents[1] + 2.5:
                        min_c = min(
                            min_c,
                            exact_mesh_clearance(odd_mesh, even_mesh.copy().apply_translation([dx, sy * dy, 0.0]), edges_odd, edges_even),
                        )
                if min_c > best_clear_found:
                    best_clear_found = min_c
                    ext_union = np.maximum(even_mesh.extents, odd_mesh.extents)
                    best_sol = UnitCellSolution(
                        master_even=even_mesh,
                        master_odd=odd_mesh,
                        centerline_even=cl_even,
                        centerline_odd=cl_odd,
                        ring_sides=sides,
                        weave_type=weave,
                        tilt_deg=tilt_deg,
                        v_stretch=v_stretch,
                        dx=float(dx),
                        dy=float(dy),
                        achieved_clearance=float(min_c),
                        flat_contact_area_per_link=flat_area,
                        link_extents=ext_union,
                    )
                if best_sol is not None and best_sol.achieved_clearance >= safety_target:
                    _UNIT_CELL_CACHE[cache_key] = best_sol
                    return best_sol

    elif weave == "euro_6in1":
        # STRICT v_stretch = 1.0 ONLY: true 1:1 non-oval regular polygons!
        candidates = [
            (1.0, 40.0),
            (1.0, 38.0),
            (1.0, 35.0),
            (1.0, 42.0),
        ]
        for v_stretch, tilt_deg in candidates:
            even_mesh, cl_even, flat_area = build_polygon_master_link(
                sides, od, wd, tilt_deg, flat_cut, v_stretch=v_stretch
            )
            odd_verts = (even_mesh.vertices * np.array([-1.0, -1.0, 1.0])).astype(np.float32).astype(np.float64)
            odd_mesh = trimesh.Trimesh(vertices=odd_verts, faces=even_mesh.faces.copy(), process=False)
            cl_odd = cl_even * np.array([-1.0, -1.0, 1.0])

            edges_even = _unique_edges(even_mesh.faces)
            edges_odd = _unique_edges(odd_mesh.faces)
            pts_even = _sample_mesh_fast(even_mesh, 240)
            pts_odd = pts_even * np.array([-1.0, -1.0, 1.0])
            tree_odd = cKDTree(pts_odd)

            ext_x = float(even_mesh.extents[0])
            dx_vals = np.linspace(0.5 * (ext_x + safety_target + 0.04), 0.5 * (ext_x + max(0.8, 0.07 * od)), 3)
            rp_vals = np.linspace(0.23 * od, 0.46 * od, 15)

            ranked6: List[Tuple[float, float, float]] = []
            for dx in dx_vals:
                same_row = 2.0 * dx - ext_x
                for rp in rp_vals:
                    if not all(abs(abs(gauss_linking_number(cl_odd, cl_even + [dx, k * rp, 0.0])) - 1.0) < 0.12 for k in (-1, 0, 1)):
                        continue
                    if abs(gauss_linking_number(cl_odd, cl_even + [dx, 2.0 * rp, 0.0])) > 0.12:
                        continue
                    if abs(gauss_linking_number(cl_odd, cl_odd + [0.0, rp, 0.0])) > 0.12:
                        continue

                    approx_c = min(same_row, float(tree_odd.query(pts_odd + [0.0, rp, 0.0], k=1)[0].min()))
                    if approx_c < safety_target:
                        continue
                    for k in (-2, -1, 0, 1, 2):
                        approx_c = min(approx_c, float(tree_odd.query(pts_even + [dx, k * rp, 0.0], k=1)[0].min()))
                        if approx_c < safety_target:
                            break
                    if approx_c >= safety_target:
                        ranked6.append((approx_c, float(dx), float(rp)))

            ranked6.sort(key=lambda item: item[0], reverse=True)
            for _, dx, rp in ranked6[:2]:
                min_c = min(
                    2.0 * dx - ext_x,
                    exact_mesh_clearance(odd_mesh, odd_mesh.copy().apply_translation([0.0, rp, 0.0]), edges_odd, edges_odd),
                )
                if min_c < safety_target:
                    continue
                for k in (-2, -1, 0, 1, 2):
                    min_c = min(
                        min_c,
                        exact_mesh_clearance(odd_mesh, even_mesh.copy().apply_translation([dx, k * rp, 0.0]), edges_odd, edges_even),
                    )
                    if min_c < safety_target:
                        break
                if min_c > best_clear_found:
                    best_clear_found = min_c
                    best_sol = UnitCellSolution(
                        master_even=even_mesh,
                        master_odd=odd_mesh,
                        centerline_even=cl_even,
                        centerline_odd=cl_odd,
                        ring_sides=sides,
                        weave_type=weave,
                        tilt_deg=tilt_deg,
                        v_stretch=v_stretch,
                        dx=float(dx),
                        dy=float(rp),
                        achieved_clearance=float(min_c),
                        flat_contact_area_per_link=flat_area,
                        link_extents=even_mesh.extents.copy(),
                    )
                if best_sol is not None and best_sol.achieved_clearance >= safety_target:
                    _UNIT_CELL_CACHE[cache_key] = best_sol
                    return best_sol

    elif weave == "ortho_4in1":
        # STRICT v_stretch = 1.0 ONLY: true 1:1 non-oval regular polygons!
        candidates = [
            (1.0, 27.0),
            (1.0, 25.0),
            (1.0, 30.0),
            (1.0, 23.0),
        ]
        for v_stretch, tilt_deg in candidates:
            even_mesh, cl_even, flat_area = build_polygon_master_link(
                sides, od, wd, tilt_deg, flat_cut, v_stretch=v_stretch, yaw_deg=45.0
            )
            odd_verts = (even_mesh.vertices * np.array([-1.0, -1.0, 1.0])).astype(np.float32).astype(np.float64)
            odd_mesh = trimesh.Trimesh(vertices=odd_verts, faces=even_mesh.faces.copy(), process=False)
            cl_odd = cl_even * np.array([-1.0, -1.0, 1.0])

            edges_even = _unique_edges(even_mesh.faces)
            edges_odd = _unique_edges(odd_mesh.faces)
            pts_even = _sample_mesh_fast(even_mesh, 240)
            pts_odd = pts_even * np.array([-1.0, -1.0, 1.0])
            tree_even = cKDTree(pts_even)

            p_vals = np.linspace(0.50 * od, 0.82 * od, 16)
            ranked_o: List[Tuple[float, float]] = []
            for p_step in p_vals:
                compass = ([p_step, 0.0, 0.0], [-p_step, 0.0, 0.0], [0.0, p_step, 0.0], [0.0, -p_step, 0.0])
                if not all(abs(abs(gauss_linking_number(cl_even, cl_odd + off)) - 1.0) < 0.12 for off in compass):
                    continue
                if abs(gauss_linking_number(cl_even, cl_even + [p_step, p_step, 0.0])) > 0.12:
                    continue
                if abs(gauss_linking_number(cl_even, cl_even + [2.0 * p_step, 0.0, 0.0])) > 0.12:
                    continue

                approx_c = float("inf")
                for off in compass:
                    approx_c = min(approx_c, float(tree_even.query(pts_odd + off, k=1)[0].min()))
                    if approx_c < safety_target:
                        break
                if approx_c < safety_target:
                    continue
                for off in ([p_step, p_step, 0.0], [p_step, -p_step, 0.0], [2.0 * p_step, 0.0, 0.0], [0.0, 2.0 * p_step, 0.0]):
                    approx_c = min(approx_c, float(tree_even.query(pts_even + off, k=1)[0].min()))
                    if approx_c < safety_target:
                        break
                if approx_c >= safety_target:
                    ranked_o.append((approx_c, float(p_step)))

            ranked_o.sort(key=lambda item: item[0], reverse=True)
            for _, p_step in ranked_o[:2]:
                min_c = float("inf")
                for off in ([p_step, 0.0, 0.0], [-p_step, 0.0, 0.0], [0.0, p_step, 0.0], [0.0, -p_step, 0.0]):
                    min_c = min(
                        min_c,
                        exact_mesh_clearance(even_mesh, odd_mesh.copy().apply_translation(off), edges_even, edges_odd),
                    )
                    if min_c < safety_target:
                        break
                if min_c < safety_target:
                    continue
                for off in ([p_step, p_step, 0.0], [p_step, -p_step, 0.0], [2.0 * p_step, 0.0, 0.0], [0.0, 2.0 * p_step, 0.0]):
                    min_c = min(
                        min_c,
                        exact_mesh_clearance(even_mesh, even_mesh.copy().apply_translation(off), edges_even, edges_even),
                    )
                if min_c > best_clear_found:
                    best_clear_found = min_c
                    best_sol = UnitCellSolution(
                        master_even=even_mesh,
                        master_odd=odd_mesh,
                        centerline_even=cl_even,
                        centerline_odd=cl_odd,
                        ring_sides=sides,
                        weave_type=weave,
                        tilt_deg=tilt_deg,
                        v_stretch=v_stretch,
                        dx=float(p_step),
                        dy=float(p_step),
                        achieved_clearance=float(min_c),
                        flat_contact_area_per_link=flat_area,
                        link_extents=even_mesh.extents.copy(),
                    )
                if best_sol is not None and best_sol.achieved_clearance >= safety_target:
                    _UNIT_CELL_CACHE[cache_key] = best_sol
                    return best_sol

    if best_sol is not None and best_sol.achieved_clearance >= target_clear:
        _UNIT_CELL_CACHE[cache_key] = best_sol
        return best_sol

    raise ValueError(
        f"Outer Diameter {od:.1f} mm is too tight for {sides}-sided {WEAVE_INFO.get(weave, weave)} "
        f"at {wd:.2f} mm wire & {target_clear:.2f} mm clearance. "
        f"Increase Outer Diameter to at least {rec_od:.1f} mm (or reduce Wire Thickness)."
    )


def _is_feasible(p: ChainmailParams) -> bool:
    try:
        solve_unit_cell(p)
        return True
    except ValueError:
        return False


def find_min_outer_diameter(params: ChainmailParams, step_mm: float = 0.10) -> float:
    """
    Binary-search the smallest Outer Diameter (at `step_mm` resolution) that passes
    all 3D clearance and interlocking constraints PLUS an articulation breathing margin
    so printed links actually pivot and drape freely instead of binding against neighbors.
    """
    from dataclasses import replace

    eff_clear = max(0.40, float(params.clearance)) + 0.10
    p_search = replace(params, clearance=eff_clear)

    lo_val = max(8.0, math.ceil((2.5 * p_search.wire_thickness + eff_clear) / step_mm) * step_mm)
    hi_val = 55.0

    # Tighten bracket around analytical estimate first for <0.2s response
    est = recommended_min_od(p_search.weave_type, p_search.ring_sides, p_search.wire_thickness, eff_clear)
    cand_hi = min(hi_val, max(lo_val + 1.0, round((est + 3.5) / step_mm) * step_mm))
    if _is_feasible(replace(p_search, outer_diameter=cand_hi)):
        hi_val = cand_hi
    elif not _is_feasible(replace(p_search, outer_diameter=hi_val)):
        raise ValueError("Even at 55.0 mm Outer Width, current Wire Thickness + Clearance cannot interlock.")

    cand_lo = max(lo_val, round((est - 3.0) / step_mm) * step_mm)
    if cand_lo < hi_val and not _is_feasible(replace(p_search, outer_diameter=cand_lo)):
        lo_val = cand_lo

    lo_idx = int(round(lo_val / step_mm))
    hi_idx = int(round(hi_val / step_mm))

    while lo_idx < hi_idx:
        mid_idx = (lo_idx + hi_idx) // 2
        test_od = round(mid_idx * step_mm, 4)
        if _is_feasible(replace(p_search, outer_diameter=test_od)):
            hi_idx = mid_idx
        else:
            lo_idx = mid_idx + 1

    # Add +0.60 mm inner-hole articulation slack so links move & drape freely off the bed
    return round(min(55.0, hi_idx * step_mm + 0.60), 2)


def find_max_wire_thickness(params: ChainmailParams, step_mm: float = 0.05) -> float:
    """
    Binary-search the thickest Wire Thickness (at `step_mm` resolution) that passes
    all 3D clearance and interlocking constraints PLUS an articulation breathing margin
    so printed links still move freely instead of locking rigid.
    """
    from dataclasses import replace

    eff_clear = max(0.40, float(params.clearance)) + 0.10
    p_search = replace(params, clearance=eff_clear)

    min_for_flat = (p_search.bottom_flat_cut / 0.82) + 0.05
    lo_val = max(1.00, math.ceil(min_for_flat / step_mm) * step_mm)
    hi_val = min(8.00, math.floor(((p_search.outer_diameter - eff_clear) / 2.5) / step_mm) * step_mm)

    if hi_val < lo_val or not _is_feasible(replace(p_search, wire_thickness=lo_val)):
        raise ValueError(
            f"At Outer Width {params.outer_diameter:.2f} mm, even {lo_val:.2f} mm wire hits the geometry constraint. "
            f"Increase Outer Width or reduce Bottom Flat Cut / Clearance first."
        )

    lo_idx = int(round(lo_val / step_mm))
    hi_idx = int(round(hi_val / step_mm))

    while lo_idx < hi_idx:
        mid_idx = (lo_idx + hi_idx + 1) // 2
        test_wd = round(mid_idx * step_mm, 4)
        if _is_feasible(replace(p_search, wire_thickness=test_wd)):
            lo_idx = mid_idx
        else:
            hi_idx = mid_idx - 1

    # Back off 0.10 mm from hard lockup wall (clamped >= lo_val) so printed rings articulate freely
    return round(max(lo_val, lo_idx * step_mm - 0.10), 2)


# ---------------------------------------------------------------------------
# Sheet Layout, Peel-Away Base Plate & Direct Numpy Instancing
# ---------------------------------------------------------------------------

def _enforce_even_grid(rows: int, cols: int, min_rows: int = 2, min_cols: int = 2, fit_bed: bool = False) -> Tuple[int, int]:
    """Ensure both rows and cols are even integers so tiled sheets alternate tilt seamlessly."""
    min_r_even = min_rows + (min_rows % 2)
    min_c_even = min_cols + (min_cols % 2)
    if fit_bed:
        r_out = max(min_r_even, rows - (rows % 2))
        c_out = max(min_c_even, cols - (cols % 2))
    else:
        r_out = max(min_r_even, rows + (rows % 2))
        c_out = max(min_c_even, cols + (cols % 2))
    return r_out, c_out


def compute_link_placements_with_rc(
    params: ChainmailParams, uc: UnitCellSolution
) -> Tuple[List[Tuple[float, float, bool, int, int]], int, int]:
    """
    Compute (x, y, use_odd_master, r, c) placements for every link in the sheet.
    When `params.enable_zipper` is True, forces standard weave-ready edges and EVEN rows × cols.
    """
    ext_x, ext_y, _ = uc.link_extents
    weave = uc.weave_type
    plate_border = 1.8 if params.include_base_plate else 0.0
    eff_edge = "standard" if params.enable_zipper else params.edge_mode

    if weave == "ortho_4in1":
        p_step = uc.dx
        if params.sizing_mode == "bed":
            bx, by = (
                BED_PRESETS[params.bed_preset][:2]
                if (params.bed_preset != "custom" and params.bed_preset in BED_PRESETS)
                else (params.bed_x, params.bed_y)
            )
            usable_x = max(ext_x + 1.0, bx - 2.0 * params.bed_margin - 2.0 * plate_border)
            usable_y = max(ext_y + 1.0, by - 2.0 * params.bed_margin - 2.0 * plate_border)
            cols = max(2, int(math.floor((usable_x - ext_x) / p_step)) + 1)
            rows = max(2, int(math.floor((usable_y - ext_y) / p_step)) + 1)
            if params.enable_zipper:
                rows, cols = _enforce_even_grid(rows, cols, 2, 2, fit_bed=True)
        else:
            rows = max(2, int(params.rows))
            cols = max(2, int(params.cols))
            if params.enable_zipper:
                rows, cols = _enforce_even_grid(rows, cols, 2, 2, fit_bed=False)

        placements_rc: List[Tuple[float, float, bool, int, int]] = []
        for r in range(rows):
            for c in range(cols):
                placements_rc.append((c * p_step, r * p_step, ((r + c) % 2 == 1), r, c))
        return placements_rc, rows, cols

    if weave == "euro_6in1":
        col_step = uc.dx
        row_step = uc.dy
        if params.sizing_mode == "bed":
            bx, by = (
                BED_PRESETS[params.bed_preset][:2]
                if (params.bed_preset != "custom" and params.bed_preset in BED_PRESETS)
                else (params.bed_x, params.bed_y)
            )
            usable_x = max(ext_x + 1.0, bx - 2.0 * params.bed_margin - 2.0 * plate_border)
            usable_y = max(ext_y + 1.0, by - 2.0 * params.bed_margin - 2.0 * plate_border)
            cols = max(2, int(math.floor((usable_x - ext_x) / col_step)) + 1)
            rows = max(3, int(math.floor((usable_y - ext_y) / row_step)) + 1)
            if params.enable_zipper:
                rows, cols = _enforce_even_grid(rows, cols, 4, 2, fit_bed=True)
        else:
            rows = max(3, int(params.rows))
            cols = max(2, int(params.cols))
            if params.enable_zipper:
                rows, cols = _enforce_even_grid(rows, cols, 4, 2, fit_bed=False)

        placements_rc = []
        for r in range(rows):
            for c in range(cols):
                placements_rc.append((c * col_step, r * row_step, (c % 2 == 1), r, c))
        return placements_rc, rows, cols

    # Standard staggered weaves: euro_4in1 & dragon_scale
    pitch_x = 2.0 * uc.dx
    pitch_y = uc.dy

    if params.sizing_mode == "bed":
        bx, by = (
            BED_PRESETS[params.bed_preset][:2]
            if (params.bed_preset != "custom" and params.bed_preset in BED_PRESETS)
            else (params.bed_x, params.bed_y)
        )
        usable_x = max(ext_x + 1.0, bx - 2.0 * params.bed_margin - 2.0 * plate_border)
        usable_y = max(ext_y + 1.0, by - 2.0 * params.bed_margin - 2.0 * plate_border)

        if eff_edge == "closed":
            cols = max(2, int(math.floor((usable_x - ext_x) / pitch_x)) + 1)
            rows = max(3, int(math.floor((usable_y - ext_y) / pitch_y)) + 1)
            if rows % 2 == 0:
                rows -= 1
        else:
            cols = max(2, int(math.floor((usable_x - ext_x - uc.dx) / pitch_x)) + 1)
            rows = max(2, int(math.floor((usable_y - ext_y) / pitch_y)) + 1)
            if params.enable_zipper:
                rows, cols = _enforce_even_grid(rows, cols, 2, 2, fit_bed=True)
    else:
        rows = max(2, int(params.rows))
        cols = max(2, int(params.cols))
        if params.enable_zipper:
            rows, cols = _enforce_even_grid(rows, cols, 2, 2, fit_bed=False)

    placements_rc = []
    if eff_edge == "closed":
        if rows % 2 == 1 and rows >= 3:
            for r in range(rows):
                y = r * pitch_y
                if r % 2 == 0:
                    for c in range(cols - 1):
                        placements_rc.append(((c + 0.5) * pitch_x, y, True, r, c))
                else:
                    for c in range(cols):
                        placements_rc.append((c * pitch_x, y, False, r, c))
        else:
            for r in range(rows):
                y = r * pitch_y
                if r % 2 == 0:
                    for c in range(cols - 1):
                        placements_rc.append(((c + 0.5) * pitch_x, y, True, r, c))
                else:
                    c_start = 1 if (r == rows - 1 and cols >= 3) else 0
                    c_end = (cols - 1) if (r == rows - 1 and cols >= 3) else cols
                    for c in range(c_start, c_end):
                        placements_rc.append((c * pitch_x, y, False, r, c))
    else:
        for r in range(rows):
            y = r * pitch_y
            is_odd = r % 2 == 1
            x_offset = uc.dx if is_odd else 0.0
            for c in range(cols):
                placements_rc.append((c * pitch_x + x_offset, y, is_odd, r, c))

    return placements_rc, rows, cols


def compute_link_placements(
    params: ChainmailParams, uc: UnitCellSolution
) -> Tuple[List[Tuple[float, float, bool]], int, int]:
    """Compute (x, y, use_odd_master) placements for every link in the sheet."""
    placements_rc, rows, cols = compute_link_placements_with_rc(params, uc)
    return [(p[0], p[1], p[2]) for p in placements_rc], rows, cols


def compute_zipper_mask(
    weave_type: str,
    rows: int,
    cols: int,
    rc_coords: List[Tuple[int, int]],
    zipper_variant: str,
) -> np.ndarray:
    """
    Determine which (r, c) links in the sheet are captive pre-cut zipper rings:
      - 'none'            : All solid closed rings (0 zipper rings)
      - '1side_top'       : Top edge row (r == rows - 1) is pre-cut for sleeves/tubes/1D strips
      - '2side_top_right' : Top edge row + Right bridging edge are pre-cut ('L-Tile' infinite X×Y grid)
    """
    n = len(rc_coords)
    mask = np.zeros(n, dtype=bool)
    if zipper_variant == "none" or n == 0:
        return mask

    staggered = weave_type in ("euro_4in1", "dragon_scale")
    for idx, (r, c) in enumerate(rc_coords):
        if r == rows - 1:
            mask[idx] = True
        elif zipper_variant == "2side_top_right" and c == cols - 1:
            # In staggered 4-in-1 weaves, only the protruding odd-row right rings bridge into the next sheet!
            if not staggered or (r % 2 == 1):
                mask[idx] = True
    return mask


def _build_bar_pad_pair_manifold(
    mesh_template: trimesh.Trimesh,
    z_pad_bot: float,
    z_pad_top: float,
    tack_pad_length: float = 1.60,
    tack_pad_width: float = 1.00,
) -> m3d.Manifold:
    """
    Find the exact 2D centroid and principal axis of the Z=0 flat bottom contact bar on
    `mesh_template` (supports any yaw angle 0°, 45°, 180°, 225° and any N-gon!) and build
    two user-sized breakaway micro-tack dots aligned near the ends of that flat bar.
    """
    flat_pts = mesh_template.vertices[mesh_template.vertices[:, 2] < 1e-4][:, :2]
    center_2d = flat_pts.mean(axis=0)
    centered = flat_pts - center_2d

    # Principal tangent & normal directions of the flat bottom bar via 2x2 SVD
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    tangent = vt[0]
    normal = np.array([-tangent[1], tangent[0]])

    proj_t = centered @ tangent
    proj_n = centered @ normal
    bar_len = float(max(1.6, proj_t.max() - proj_t.min()))
    bar_wid = float(max(0.6, proj_n.max() - proj_n.min()))

    pad_len = max(0.45, min(float(tack_pad_length), bar_len + 0.60))
    pad_wid = max(0.45, min(float(tack_pad_width), max(bar_wid + 1.40, 3.50)))
    pad_offset = max(0.0, 0.46 * bar_len - 0.5 * pad_len)
    pad_h = max(0.05, z_pad_top - z_pad_bot)
    yaw_deg = math.degrees(math.atan2(float(tangent[1]), float(tangent[0])))

    if pad_offset <= 0.02:
        full_len = min(bar_len + 0.60, max(pad_len, 0.92 * bar_len))
        return (
            m3d.Manifold.cube([full_len, pad_wid, pad_h], True)
            .rotate([0.0, 0.0, yaw_deg])
            .translate([float(center_2d[0]), float(center_2d[1]), z_pad_bot + 0.5 * pad_h])
        )

    pads = []
    for sign in (-1.0, +1.0):
        pos_xy = center_2d + sign * pad_offset * tangent
        box = (
            m3d.Manifold.cube([pad_len, pad_wid, pad_h], True)
            .rotate([0.0, 0.0, yaw_deg])
            .translate([float(pos_xy[0]), float(pos_xy[1]), z_pad_bot + 0.5 * pad_h])
        )
        pads.append(box)
    return pads[0] + pads[1]


def build_peel_away_base_plate(
    uc: UnitCellSolution,
    xs_centered: np.ndarray,
    ys_centered: np.ndarray,
    odd_mask: np.ndarray,
    links_min_xy: np.ndarray,
    links_max_xy: np.ndarray,
    base_thickness: float,
    peel_gap: float,
    tack_pad_length: float = 1.60,
    tack_pad_width: float = 1.00,
    border_mm: float = 1.8,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Construct a watertight 3D-printed peel-away sacrificial base plate spanning Z = [0.0, base_thickness]
    with dual yaw-aligned breakaway micro-tack dots directly beneath every link's flat bottom bar.
    """
    base_thickness = max(0.20, float(base_thickness))
    peel_gap = max(0.0, float(peel_gap))

    plate_min_x = float(links_min_xy[0]) - border_mm
    plate_max_x = float(links_max_xy[0]) + border_mm
    plate_min_y = float(links_min_xy[1]) - border_mm
    plate_max_y = float(links_max_xy[1]) + border_mm

    slab = m3d.Manifold.cube(
        [plate_max_x - plate_min_x, plate_max_y - plate_min_y, base_thickness], False
    ).translate([plate_min_x, plate_min_y, 0.0])

    if peel_gap > 0.02 and len(xs_centered) > 0:
        z_lift = base_thickness + peel_gap
        z_pad_bot = 0.4 * base_thickness
        z_pad_top = z_lift - 0.005

        even_pair = _build_bar_pad_pair_manifold(
            uc.master_even, z_pad_bot, z_pad_top, tack_pad_length, tack_pad_width
        ).to_mesh()
        odd_pair = _build_bar_pad_pair_manifold(
            uc.master_odd, z_pad_bot, z_pad_top, tack_pad_length, tack_pad_width
        ).to_mesh()

        vert_chunks = []
        face_chunks = []
        v_cursor = 0

        for mask_val, pair_mesh in ((False, even_pair), (True, odd_pair)):
            sel = odd_mask == mask_val
            cnt = int(np.sum(sel))
            if cnt == 0:
                continue
            pv = np.array(pair_mesh.vert_properties[:, :3], dtype=np.float32, copy=True)
            pf = np.array(pair_mesh.tri_verts, dtype=np.uint32, copy=True)
            offs = np.column_stack([xs_centered[sel], ys_centered[sel], np.zeros(cnt, dtype=np.float32)])
            v_inst = (pv[None, :, :] + offs[:, None, :]).reshape(-1, 3)
            f_inst = (pf[None, :, :] + (np.arange(cnt, dtype=np.uint32) * len(pv) + v_cursor)[:, None, None]).reshape(-1, 3)
            vert_chunks.append(v_inst)
            face_chunks.append(f_inst)
            v_cursor += len(v_inst)

        pads_mani = m3d.Manifold(
            m3d.Mesh(vert_properties=np.vstack(vert_chunks), tri_verts=np.vstack(face_chunks))
        )
        plate_mani = slab + pads_mani
    else:
        z_lift = base_thickness + 0.005
        plate_mani = slab

    pm = plate_mani.to_mesh()
    p_verts = np.array(pm.vert_properties[:, :3], dtype=np.float32, copy=True)
    p_verts[np.abs(p_verts[:, 2]) < 2e-5, 2] = np.float32(0.0)
    p_verts[p_verts[:, 2] < 0.0, 2] = np.float32(0.0)
    p_faces = np.array(pm.tri_verts, dtype=np.int64, copy=True)
    return p_verts, p_faces, float(z_lift)


def generate_chainmail_sheet(
    params: ChainmailParams,
    uc: Optional[UnitCellSolution] = None,
    zipper_variant: str = "none",
) -> SheetResult:
    """
    Generate complete multi-shell chainmail sheet via direct vectorized NumPy instancing.
    Supports heterogeneous Even/Odd master meshes AND optional pre-cut captive Zipper Edge variants:
      - zipper_variant='none'            : All solid closed rings
      - zipper_variant='1side_top'       : Top edge row pre-cut with `params.zipper_gap` slot
      - zipper_variant='2side_top_right' : Top row + Right bridging edge pre-cut ('L-Tile')
    """
    t0 = time.perf_counter()
    if uc is None:
        uc = solve_unit_cell(params)

    placements_rc, eff_rows, eff_cols = compute_link_placements_with_rc(params, uc)
    n_links = len(placements_rc)
    rc_coords = [(p[3], p[4]) for p in placements_rc]
    zip_mask = compute_zipper_mask(uc.weave_type, eff_rows, eff_cols, rc_coords, zipper_variant)
    n_zip = int(np.sum(zip_mask))

    v_even = np.asarray(uc.master_even.vertices, dtype=np.float32)
    f_even = np.asarray(uc.master_even.faces, dtype=np.int64)
    v_odd = np.asarray(uc.master_odd.vertices, dtype=np.float32)
    f_odd = np.asarray(uc.master_odd.faces, dtype=np.int64)

    xs = np.array([p[0] for p in placements_rc], dtype=np.float32)
    ys = np.array([p[1] for p in placements_rc], dtype=np.float32)
    odd_mask = np.array([p[2] for p in placements_rc], dtype=bool)

    template_specs = [
        ((~odd_mask) & (~zip_mask), v_even, f_even),
        (odd_mask & (~zip_mask), v_odd, f_odd),
    ]
    if n_zip > 0:
        zip_even_m, zip_odd_m = build_zipper_master_pair(uc, params)
        v_ze = np.asarray(zip_even_m.vertices, dtype=np.float32)
        f_ze = np.asarray(zip_even_m.faces, dtype=np.int64)
        v_zo = np.asarray(zip_odd_m.vertices, dtype=np.float32)
        f_zo = np.asarray(zip_odd_m.faces, dtype=np.int64)
        template_specs.append(((~odd_mask) & zip_mask, v_ze, f_ze))
        template_specs.append((odd_mask & zip_mask, v_zo, f_zo))

    vert_parts = []
    face_parts = []
    v_offset = 0

    for sel, v_m, f_m in template_specs:
        cnt = int(np.sum(sel))
        if cnt == 0:
            continue
        offs = np.column_stack([xs[sel], ys[sel], np.zeros(cnt, dtype=np.float32)])
        v_chunk = (v_m[None, :, :] + offs[:, None, :]).reshape(-1, 3)
        f_chunk = (f_m[None, :, :] + (np.arange(cnt, dtype=np.int64) * len(v_m) + v_offset)[:, None, None]).reshape(-1, 3)
        vert_parts.append(v_chunk)
        face_parts.append(f_chunk)
        v_offset += len(v_chunk)

    flat_verts = np.vstack(vert_parts)
    flat_faces = np.vstack(face_parts)

    min_xyz = flat_verts.min(axis=0)
    max_xyz = flat_verts.max(axis=0)
    center_xy = np.float32(0.5) * (min_xyz[:2] + max_xyz[:2])
    flat_verts[:, 0] -= center_xy[0]
    flat_verts[:, 1] -= center_xy[1]
    flat_verts[flat_verts[:, 2] < 0.0, 2] = np.float32(0.0)

    if params.include_base_plate:
        xs_c = xs - center_xy[0]
        ys_c = ys - center_xy[1]
        links_min_xy = flat_verts[:, :2].min(axis=0)
        links_max_xy = flat_verts[:, :2].max(axis=0)
        p_verts, p_faces, z_lift = build_peel_away_base_plate(
            uc=uc,
            xs_centered=xs_c,
            ys_centered=ys_c,
            odd_mask=odd_mask,
            links_min_xy=links_min_xy,
            links_max_xy=links_max_xy,
            base_thickness=params.base_plate_thickness,
            peel_gap=params.base_peel_gap,
            tack_pad_length=params.tack_pad_length,
            tack_pad_width=params.tack_pad_width,
        )
        flat_verts[:, 2] += np.float32(z_lift)
        flat_faces = np.vstack([p_faces, flat_faces + len(p_verts)])
        flat_verts = np.vstack([p_verts, flat_verts])

    extents = (flat_verts.max(axis=0) - flat_verts.min(axis=0)).astype(np.float64)
    dt = time.perf_counter() - t0

    return SheetResult(
        vertices=flat_verts,
        faces=flat_faces,
        link_count=n_links,
        rows=eff_rows,
        cols=eff_cols,
        sheet_extents=extents,
        unit_cell=uc,
        build_time_sec=dt,
        zipper_count=n_zip,
    )


def generate_joiner_links_batch(
    params: ChainmailParams, count: Optional[int] = None
) -> Tuple[np.ndarray, np.ndarray]:
    """Instance a clean grid of N-sided open split joiner links on Z=0."""
    n = max(1, count if count is not None else params.joiner_count)
    # Flat free split joiners use tighter 0.75 mm throat (unless explicitly overridden via non-default zipper_gap)
    joiner_throat = 0.75 if abs(params.zipper_gap - 0.85) < 1e-4 else params.zipper_gap
    master = build_split_joiner_link(
        params.outer_diameter,
        params.wire_thickness,
        params.clearance,
        params.bottom_flat_cut,
        ring_sides=params.ring_sides,
        throat_gap=joiner_throat,
        v_funnel=getattr(params, "zipper_v_funnel", True),
    )
    v_base = np.asarray(master.vertices, dtype=np.float32)
    f_base = np.asarray(master.faces, dtype=np.int64)
    n_v = len(v_base)

    cols = max(1, int(math.ceil(math.sqrt(n))))
    pitch = float(params.outer_diameter + max(2.0, 2.0 * params.clearance))

    offsets = np.zeros((n, 3), dtype=np.float32)
    for i in range(n):
        r, c = divmod(i, cols)
        offsets[i, 0] = c * pitch
        offsets[i, 1] = r * pitch

    all_verts = (v_base[None, :, :] + offsets[:, None, :]).reshape(-1, 3)
    xy_mid = np.float32(0.5) * (all_verts[:, :2].min(axis=0) + all_verts[:, :2].max(axis=0))
    all_verts[:, 0] -= xy_mid[0]
    all_verts[:, 1] -= xy_mid[1]
    all_verts[all_verts[:, 2] < 0.0, 2] = np.float32(0.0)

    vert_offsets = (np.arange(n, dtype=np.int64) * n_v)[:, None, None]
    all_faces = (f_base[None, :, :] + vert_offsets).reshape(-1, 3)
    return all_verts, all_faces


def write_binary_stl_fast(
    path: str | Path,
    vertices: np.ndarray,
    faces: np.ndarray,
    header_text: str = "CosplayDad3D Polygonal Maille Studio",
) -> float:
    """Vectorized binary STL writer (~30 ms for 300k+ triangles)."""
    t0 = time.perf_counter()
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    v = np.asarray(vertices, dtype=np.float32)
    f = np.asarray(faces, dtype=np.int64)

    v0 = v[f[:, 0]]
    v1 = v[f[:, 1]]
    v2 = v[f[:, 2]]

    normals = np.cross(v1 - v0, v2 - v0)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, np.maximum(lengths, np.float32(1e-12)))

    stl_dtype = np.dtype(
        [
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )
    records = np.zeros(len(f), dtype=stl_dtype)
    records["normal"] = normals
    records["v0"] = v0
    records["v1"] = v1
    records["v2"] = v2

    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    tri_count = np.uint32(len(f)).tobytes()

    with open(out_path, "wb") as fp:
        fp.write(hdr)
        fp.write(tri_count)
        records.tofile(fp)

    return time.perf_counter() - t0


# ---------------------------------------------------------------------------
# PySide6 Interactive Dark-Mode Studio GUI
# ---------------------------------------------------------------------------

def launch_gui(initial_params: Optional[ChainmailParams] = None) -> int:
    from PySide6.QtCore import QPointF, Qt, QTimer
    from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPolygonF
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFileDialog,
        QFormLayout,
        QFrame,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSpinBox,
        QSplitter,
        QVBoxLayout,
        QWidget,
    )

    class UnitCellPreviewWidget(QWidget):
        def __init__(self, parent: Optional[QWidget] = None) -> None:
            super().__init__(parent)
            self.setMinimumSize(420, 460)
            self.yaw_deg: float = -36.0
            self.pitch_deg: float = 28.0
            self.zoom: float = 1.0
            self.pan_x: float = 0.0
            self.pan_y: float = 0.0
            self._last_pos = None
            self._drag_mode: Optional[str] = None  # "orbit" or "pan"
            self.uc: Optional[UnitCellSolution] = None
            self.joiner_mesh: Optional[trimesh.Trimesh] = None
            self.preview_params: Optional[ChainmailParams] = None
            self.error_msg: Optional[str] = None
            self.preview_mode: str = "patch"  # "single", "patch", "joiner"
            self.show_wireframe: bool = True
            self.highlight_bed_flat: bool = True

        def set_unit_cell(
            self,
            uc: Optional[UnitCellSolution],
            err: Optional[str] = None,
            joiner: Optional[trimesh.Trimesh] = None,
            params: Optional[ChainmailParams] = None,
        ) -> None:
            self.uc = uc
            self.joiner_mesh = joiner
            self.preview_params = params
            self.error_msg = err
            self.update()

        def set_preview_mode(self, mode: str) -> None:
            self.preview_mode = mode
            self.zoom = 1.0
            self.pan_x = 0.0
            self.pan_y = 0.0
            self.update()

        def set_view_preset(self, yaw: float, pitch: float) -> None:
            self.yaw_deg = yaw
            self.pitch_deg = pitch
            self.pan_x = 0.0
            self.pan_y = 0.0
            self.update()

        def reset_pan_zoom(self) -> None:
            self.pan_x = 0.0
            self.pan_y = 0.0
            self.zoom = 1.0
            self.update()

        def mousePressEvent(self, event) -> None:
            btn = event.button()
            mods = event.modifiers()
            if btn in (Qt.RightButton, Qt.MiddleButton) or (btn == Qt.LeftButton and (mods & Qt.ShiftModifier)):
                self._last_pos = event.position()
                self._drag_mode = "pan"
            elif btn == Qt.LeftButton:
                self._last_pos = event.position()
                self._drag_mode = "orbit"

        def mouseMoveEvent(self, event) -> None:
            if self._last_pos is not None:
                delta = event.position() - self._last_pos
                self._last_pos = event.position()
                if self._drag_mode == "pan":
                    self.pan_x += float(delta.x())
                    self.pan_y += float(delta.y())
                else:
                    self.yaw_deg = (self.yaw_deg + delta.x() * 0.5) % 360.0
                    self.pitch_deg = max(-89.0, min(89.0, self.pitch_deg + delta.y() * 0.5))
                self.update()

        def mouseReleaseEvent(self, event) -> None:
            self._last_pos = None
            self._drag_mode = None

        def wheelEvent(self, event) -> None:
            factor = 1.12 if event.angleDelta().y() > 0 else (1.0 / 1.12)
            self.zoom = max(0.35, min(3.5, self.zoom * factor))
            self.update()

        def _project_points(
            self, pts: np.ndarray, w: float, h: float, scale: float, z_mid: float
        ) -> Tuple[np.ndarray, np.ndarray]:
            yaw = math.radians(self.yaw_deg)
            pitch = math.radians(self.pitch_deg)
            cy, sy = math.cos(yaw), math.sin(yaw)
            cp, sp = math.cos(pitch), math.sin(pitch)

            x = pts[:, 0]
            y = pts[:, 1]
            z = pts[:, 2] - z_mid

            x1 = x * cy - y * sy
            y1 = x * sy + y * cy
            z2 = z * cp - y1 * sp
            depth = z * sp + y1 * cp

            sx = w * 0.5 + self.pan_x + x1 * scale
            sy_scr = h * 0.53 + self.pan_y - z2 * scale
            return np.column_stack([sx, sy_scr]), depth

        def paintEvent(self, event) -> None:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing, True)
            w, h = float(self.width()), float(self.height())

            grad = QLinearGradient(0, 0, 0, h)
            grad.setColorAt(0.0, QColor("#0d1017"))
            grad.setColorAt(1.0, QColor("#151a26"))
            painter.fillRect(self.rect(), grad)

            if self.error_msg:
                painter.setPen(QColor("#f87171"))
                painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
                painter.drawText(
                    self.rect().adjusted(28, 28, -28, -28),
                    Qt.AlignCenter | Qt.TextWordWrap,
                    f"⚠ Geometry Constraint:\n\n{self.error_msg}",
                )
                return

            if self.uc is None:
                return

            uc = self.uc
            cell_links: List[Tuple[trimesh.Trimesh, str]] = []
            show_plate = (
                self.preview_params is not None
                and self.preview_params.include_base_plate
                and self.preview_mode in ("single", "ziplink", "patch")
            )
            plate_thick = self.preview_params.base_plate_thickness if self.preview_params else 0.40
            peel_gap = self.preview_params.base_peel_gap if self.preview_params else 0.20
            pad_len_val = self.preview_params.tack_pad_length if self.preview_params else 1.60
            pad_wid_val = self.preview_params.tack_pad_width if self.preview_params else 1.00
            zip_enabled = bool(self.preview_params and self.preview_params.enable_zipper)
            zip_gap_val = self.preview_params.zipper_gap if self.preview_params else 0.40

            if self.preview_mode == "single":
                m_single = uc.master_even.copy()
                if show_plate:
                    pv, pf, z_lift = build_peel_away_base_plate(
                        uc=uc,
                        xs_centered=np.array([0.0], dtype=np.float32),
                        ys_centered=np.array([0.0], dtype=np.float32),
                        odd_mask=np.array([False], dtype=bool),
                        links_min_xy=m_single.bounds[0, :2],
                        links_max_xy=m_single.bounds[1, :2],
                        base_thickness=plate_thick,
                        peel_gap=peel_gap,
                        tack_pad_length=pad_len_val,
                        tack_pad_width=pad_wid_val,
                    )
                    m_single.apply_translation([0.0, 0.0, z_lift])
                    cell_links.append((trimesh.Trimesh(vertices=pv, faces=pf, process=False), "plate"))
                cell_links.append((m_single, "even"))
                span_xy = (max(m_single.extents[0], m_single.extents[1]) + (3.6 if show_plate else 0.0)) * 1.18
                z_mid = m_single.bounds[1, 2] * 0.45
                mode_label = (
                    f"Single Solid {uc.ring_sides}-Sided Link  ({m_single.extents[0]:.1f} × {m_single.extents[1]:.1f} × "
                    f"{m_single.bounds[1, 2]:.1f} mm, Tilt {uc.tilt_deg:.0f}°"
                    f"{' + Peel Base Plate' if show_plate else ''})"
                )
            elif self.preview_mode == "ziplink" and self.preview_params is not None:
                z_even, _ = build_zipper_master_pair(uc, self.preview_params)
                m_z = z_even.copy()
                if show_plate:
                    pv, pf, z_lift = build_peel_away_base_plate(
                        uc=uc,
                        xs_centered=np.array([0.0], dtype=np.float32),
                        ys_centered=np.array([0.0], dtype=np.float32),
                        odd_mask=np.array([False], dtype=bool),
                        links_min_xy=m_z.bounds[0, :2],
                        links_max_xy=m_z.bounds[1, :2],
                        base_thickness=plate_thick,
                        peel_gap=peel_gap,
                        tack_pad_length=pad_len_val,
                        tack_pad_width=pad_wid_val,
                    )
                    m_z.apply_translation([0.0, 0.0, z_lift])
                    cell_links.append((trimesh.Trimesh(vertices=pv, faces=pf, process=False), "plate"))
                cell_links.append((m_z, "zipper"))
                span_xy = (max(m_z.extents[0], m_z.extents[1]) + (3.6 if show_plate else 0.0)) * 1.18
                z_mid = m_z.bounds[1, 2] * 0.45
                mode_label = (
                    f"Pre-Cut Captive {uc.ring_sides}-Sided Zipper Edge Link  "
                    f"(Top Snap-Slot Gap = {zip_gap_val:.2f} mm, Z=0 Flat Intact)"
                )
            elif self.preview_mode == "joiner" and self.joiner_mesh is not None:
                cell_links.append((self.joiner_mesh, "odd"))
                span_xy = max(self.joiner_mesh.extents[0], self.joiner_mesh.extents[1]) * 1.18
                z_mid = self.joiner_mesh.extents[2] * 0.5
                mode_label = f"Snap-Fit {uc.ring_sides}-Sided Open Split Joiner Ring  (Flat on Z=0)"
            else:
                # Build a small preview patch using compute_link_placements_with_rc so EVERY weave & zipper renders accurately!
                prev_r = 4 if (zip_enabled or uc.weave_type in ("ortho_4in1", "euro_6in1")) else 5
                prev_c = 4 if (zip_enabled or uc.weave_type in ("ortho_4in1", "euro_6in1")) else 3
                p_prev = ChainmailParams(
                    ring_sides=uc.ring_sides,
                    weave_type=uc.weave_type,
                    outer_diameter=self.preview_params.outer_diameter if self.preview_params else 14.0,
                    wire_thickness=self.preview_params.wire_thickness if self.preview_params else 2.2,
                    clearance=self.preview_params.clearance if self.preview_params else 0.5,
                    bottom_flat_cut=self.preview_params.bottom_flat_cut if self.preview_params else 0.3,
                    sizing_mode="grid",
                    rows=prev_r,
                    cols=prev_c,
                    edge_mode="standard",
                    include_base_plate=show_plate,
                    tack_pad_length=pad_len_val,
                    tack_pad_width=pad_wid_val,
                    enable_zipper=zip_enabled,
                    zipper_gap=zip_gap_val,
                )
                placements_rc, pr_eff, pc_eff = compute_link_placements_with_rc(p_prev, uc)
                rc_list = [(p[3], p[4]) for p in placements_rc]
                zip_mask = compute_zipper_mask(
                    uc.weave_type,
                    pr_eff,
                    pc_eff,
                    rc_list,
                    "2side_top_right" if zip_enabled else "none",
                )
                z_even_p, z_odd_p = build_zipper_master_pair(uc, p_prev) if zip_enabled else (None, None)

                xs_raw = [p[0] for p in placements_rc]
                ys_raw = [p[1] for p in placements_rc]
                odd_raw = [p[2] for p in placements_rc]
                cx_mid = 0.5 * (min(xs_raw) + max(xs_raw))
                cy_mid = 0.5 * (min(ys_raw) + max(ys_raw))
                xs_c = np.array([x - cx_mid for x in xs_raw], dtype=np.float32)
                ys_c = np.array([y - cy_mid for y in ys_raw], dtype=np.float32)
                odd_arr = np.array(odd_raw, dtype=bool)

                z_lift = 0.0
                temp_meshes = []
                for idx in range(len(xs_c)):
                    is_odd = bool(odd_arr[idx])
                    is_zip = bool(zip_mask[idx])
                    if is_zip and z_even_p is not None and z_odd_p is not None:
                        base_m = z_odd_p if is_odd else z_even_p
                        tag_str = "zipper"
                    else:
                        base_m = uc.master_odd if is_odd else uc.master_even
                        tag_str = "odd" if is_odd else "even"
                    m_copy = base_m.copy()
                    m_copy.apply_translation([float(xs_c[idx]), float(ys_c[idx]), 0.0])
                    temp_meshes.append((m_copy, tag_str))

                lmin_xy = np.min([m.bounds[0, :2] for m, _ in temp_meshes], axis=0)
                lmax_xy = np.max([m.bounds[1, :2] for m, _ in temp_meshes], axis=0)

                if show_plate:
                    pv, pf, z_lift = build_peel_away_base_plate(
                        uc=uc,
                        xs_centered=xs_c,
                        ys_centered=ys_c,
                        odd_mask=odd_arr,
                        links_min_xy=lmin_xy,
                        links_max_xy=lmax_xy,
                        base_thickness=plate_thick,
                        peel_gap=peel_gap,
                        tack_pad_length=pad_len_val,
                        tack_pad_width=pad_wid_val,
                    )
                    cell_links.append((trimesh.Trimesh(vertices=pv, faces=pf, process=False), "plate"))

                for m_copy, tag in temp_meshes:
                    if z_lift != 0.0:
                        m_copy.apply_translation([0.0, 0.0, z_lift])
                    cell_links.append((m_copy, tag))

                span_xy = max(
                    float(lmax_xy[0] - lmin_xy[0]) + (3.6 if show_plate else 0.0),
                    float(lmax_xy[1] - lmin_xy[1]) + (3.6 if show_plate else 0.0),
                )
                z_mid = (uc.link_extents[2] + z_lift) * 0.45
                zip_badge = f" • ZIPPER ON ({zip_gap_val:.2f} mm gap, Magenta = L-Tile Top+Right)" if zip_enabled else ""
                mode_label = (
                    f"{WEAVE_INFO.get(uc.weave_type, uc.weave_type)} • {uc.ring_sides}-Sided{zip_badge}"
                )

            scale = (min(w, h) * 0.72 / max(1.0, span_xy)) * self.zoom

            # Z=0 Build Plate reference grid
            grid_half = span_xy * 0.58
            grid_steps = np.linspace(-grid_half, grid_half, 9)
            painter.setPen(QPen(QColor(56, 189, 248, 38), 1.0))
            for g in grid_steps:
                seg_x = np.array([[-grid_half, g, 0.0], [grid_half, g, 0.0]])
                p_x, _ = self._project_points(seg_x, w, h, scale, z_mid)
                painter.drawLine(QPointF(*p_x[0]), QPointF(*p_x[1]))

                seg_y = np.array([[g, -grid_half, 0.0], [g, grid_half, 0.0]])
                p_y, _ = self._project_points(seg_y, w, h, scale, z_mid)
                painter.drawLine(QPointF(*p_y[0]), QPointF(*p_y[1]))

            draw_tris = []
            light_dir = np.array([-0.35, -0.45, 0.82])
            light_dir /= np.linalg.norm(light_dir)
            ring_flat_z = (
                (plate_thick + peel_gap)
                if (show_plate and peel_gap > 0.02)
                else (plate_thick + 0.005 if show_plate else 0.0)
            )

            for m_link, tag in cell_links:
                verts_2d, v_depth = self._project_points(m_link.vertices, w, h, scale, z_mid)
                tris_2d = verts_2d[m_link.faces]
                tri_depths = v_depth[m_link.faces].mean(axis=1)
                normals = m_link.face_normals
                tri_z = m_link.triangles_center[:, 2]

                for f_i in range(len(m_link.faces)):
                    eff_tag = tag
                    if tag == "plate" and peel_gap > 0.02 and tri_z[f_i] > plate_thick + 1e-3:
                        eff_tag = "tack_dot"
                    is_bed_flat = (
                        (eff_tag not in ("plate", "tack_dot"))
                        and (normals[f_i, 2] < -0.995)
                        and (abs(tri_z[f_i] - ring_flat_z) < 2e-3)
                    )
                    shade = max(0.25, min(1.0, 0.40 + 0.60 * abs(float(np.dot(normals[f_i], light_dir)))))
                    draw_tris.append((float(tri_depths[f_i]), tris_2d[f_i], eff_tag, is_bed_flat, shade))

            above_horizon = self.pitch_deg >= 0.0

            def _layer_rank(t_name: str) -> int:
                if above_horizon:
                    return 0 if t_name == "plate" else (1 if t_name == "tack_dot" else 2)
                return 2 if t_name == "plate" else (1 if t_name == "tack_dot" else 0)

            draw_tris.sort(key=lambda item: (_layer_rank(item[2]), -item[0]))

            wire_pen_even = QPen(QColor(255, 225, 165, 95), 0.7)
            wire_pen_odd = QPen(QColor(165, 235, 255, 95), 0.7)
            wire_pen_zip = QPen(QColor(255, 200, 225, 130), 0.8)
            wire_pen_plate = QPen(QColor(226, 232, 240, 110), 0.7)
            wire_pen_dot = QPen(QColor(216, 180, 254, 210), 0.9)
            wire_pen_bed = QPen(QColor(16, 185, 129, 210), 1.1)
            no_pen = Qt.NoPen
            plate_alpha = 205 if above_horizon else 105

            for _, pts2, tag, is_bed_flat, shade in draw_tris:
                poly = QPolygonF(
                    [
                        QPointF(pts2[0, 0], pts2[0, 1]),
                        QPointF(pts2[1, 0], pts2[1, 1]),
                        QPointF(pts2[2, 0], pts2[2, 1]),
                    ]
                )
                if tag == "plate":
                    fill = QColor(int(215 * shade), int(222 * shade), int(232 * shade), plate_alpha)
                    pen = wire_pen_plate if self.show_wireframe else no_pen
                elif tag == "tack_dot":
                    fill = QColor(int(178 * shade + 40), int(85 * shade + 15), int(247 * shade), 245)
                    pen = wire_pen_dot
                elif is_bed_flat and self.highlight_bed_flat:
                    fill = QColor(16, 185, 129, 235)
                    pen = wire_pen_bed
                elif tag == "zipper":
                    fill = QColor(int(244 * shade), int(63 * shade), int(115 * shade), 230)
                    pen = wire_pen_zip if self.show_wireframe else no_pen
                elif tag == "odd":
                    fill = QColor(int(45 * shade), int(165 * shade), int(225 * shade), 215)
                    pen = wire_pen_odd if self.show_wireframe else no_pen
                else:
                    fill = QColor(int(235 * shade), int(158 * shade), int(38 * shade), 215)
                    pen = wire_pen_even if self.show_wireframe else no_pen

                painter.setBrush(fill)
                painter.setPen(pen)
                painter.drawPolygon(poly)

            painter.setPen(QColor("#e2e8f0"))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(14, 22, mode_label)

            painter.setFont(QFont("Segoe UI", 8))
            legend_y = int(h) - 6
            painter.setPen(QColor("#10b981"))
            painter.drawText(
                14,
                legend_y,
                f"■ Flat Bed Facet ({uc.flat_contact_area_per_link:.1f} mm²/link)  |  Clearance: {uc.achieved_clearance:.2f} mm",
            )
            legend_y -= 16
            if show_plate and peel_gap > 0.02:
                painter.setPen(QColor("#c084fc"))
                painter.drawText(
                    14,
                    legend_y,
                    f"■ Peel Tack Dots: 2× ({pad_len_val:.2f} × {pad_wid_val:.2f} mm) under each ring  |  Peel Gap: {peel_gap:.2f} mm",
                )
                legend_y -= 16
            painter.setPen(QColor("#38bdf8"))
            painter.drawText(14, legend_y, "■ Solid Sub-Grid B (Closed Interlocked Counter-Tilt • Flat Bottom Edge)")
            legend_y -= 16
            painter.setPen(QColor("#f59e0b"))
            painter.drawText(14, legend_y, "■ Solid Sub-Grid A (Closed Receiver Loops • Flat Bottom Edge)")
            if zip_enabled or self.preview_mode == "ziplink":
                legend_y -= 16
                painter.setPen(QColor("#f43f5e"))
                painter.drawText(
                    14,
                    legend_y,
                    f"■ Pre-Cut Captive Zipper Edge Rings (Top + Right in L-Tile • {zip_gap_val:.2f} mm Snap Slot)",
                )

    class MainWindow(QMainWindow):
        def __init__(self, init_p: ChainmailParams) -> None:
            super().__init__()
            self.params = init_p
            self.current_uc: Optional[UnitCellSolution] = None
            self._last_export_dir: Path = Path.cwd()
            self.setWindowTitle("CosplayDad3D — Parametric Polygonal Maille & Armor Weave Studio")
            self.resize(1340, 860)
            self._apply_dark_stylesheet()
            self._build_ui()
            self._refresh_preview()

        def _apply_dark_stylesheet(self) -> None:
            self.setStyleSheet(
                """
                QMainWindow, QWidget {
                    background-color: #11141c;
                    color: #e2e8f0;
                    font-family: 'Segoe UI', sans-serif;
                    font-size: 9.8pt;
                }
                QGroupBox {
                    background-color: #181d29;
                    border: 1px solid #2a3246;
                    border-radius: 8px;
                    margin-top: 10px;
                    padding: 10px 10px 8px 10px;
                    font-weight: bold;
                    color: #f8fafc;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 6px;
                    color: #38bdf8;
                }
                QDoubleSpinBox, QSpinBox, QComboBox {
                    background-color: #0f131c;
                    border: 1px solid #334155;
                    border-radius: 5px;
                    padding: 4px 8px;
                    color: #f1f5f9;
                    min-height: 23px;
                }
                QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                    border: 1px solid #38bdf8;
                }
                QPushButton {
                    background-color: #242c3d;
                    border: 1px solid #3b4761;
                    border-radius: 6px;
                    padding: 6px 11px;
                    color: #f1f5f9;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #2f3a52;
                    border-color: #38bdf8;
                }
                QPushButton:checked {
                    background-color: #0284c7;
                    border-color: #38bdf8;
                    color: #ffffff;
                }
                QPushButton#exportBtn {
                    background-color: #d97706;
                    border: 1px solid #f59e0b;
                    color: #0f172a;
                    font-size: 11pt;
                    font-weight: bold;
                    padding: 10px 16px;
                }
                QPushButton#exportBtn:hover {
                    background-color: #f59e0b;
                }
                QPushButton#joinerBtn {
                    background-color: #0f766e;
                    border: 1px solid #14b8a6;
                    color: #f0fdfa;
                    font-weight: bold;
                }
                QPushButton#joinerBtn:hover {
                    background-color: #0d9488;
                }
                QPushButton#resetBtn {
                    background-color: #334155;
                    border: 1px solid #64748b;
                    color: #f8fafc;
                    font-size: 9pt;
                    padding: 5px 10px;
                }
                QPushButton#resetBtn:hover {
                    background-color: #dc2626;
                    border-color: #f87171;
                    color: #ffffff;
                }
                QFrame#statsCard {
                    background-color: #161b26;
                    border: 1px solid #2b354b;
                    border-radius: 8px;
                    padding: 8px;
                }
                QSplitter::handle {
                    background-color: #242f44;
                    width: 6px;
                    border-radius: 3px;
                }
                QSplitter::handle:hover {
                    background-color: #38bdf8;
                }
                """
            )

        def _build_ui(self) -> None:
            central = QWidget()
            self.setCentralWidget(central)
            root = QHBoxLayout(central)
            root.setContentsMargins(12, 10, 12, 10)
            root.setSpacing(0)

            splitter = QSplitter(Qt.Horizontal)
            splitter.setChildrenCollapsible(False)
            splitter.setHandleWidth(8)
            root.addWidget(splitter)

            left_panel = QWidget()
            left_panel.setMinimumWidth(565)
            left = QVBoxLayout(left_panel)
            left.setContentsMargins(0, 0, 8, 0)
            left.setSpacing(6)
            splitter.addWidget(left_panel)

            hdr_row = QHBoxLayout()
            title_lbl = QLabel("⚔ CosplayDad3D Maille Studio")
            title_lbl.setStyleSheet("font-size: 12.5pt; font-weight: bold; color: #f59e0b;")
            self.btn_reset = QPushButton("↺ Return to Defaults")
            self.btn_reset.setObjectName("resetBtn")
            self.btn_reset.setToolTip("Reset all parameters, weave, shape, and bed settings back to factory defaults")
            self.btn_reset.clicked.connect(self._on_reset_defaults)
            hdr_row.addWidget(title_lbl)
            hdr_row.addStretch(1)
            hdr_row.addWidget(self.btn_reset)
            left.addLayout(hdr_row)

            sub_lbl = QLabel("True 1:1 Regular Polygons • 4 Weaves • Drag Center Bar to Resize Panels")
            sub_lbl.setStyleSheet("font-size: 8.5pt; color: #94a3b8; margin-bottom: 2px;")
            left.addWidget(sub_lbl)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll_host = QWidget()
            scroll_host.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            scroll_layout = QVBoxLayout(scroll_host)
            scroll_layout.setContentsMargins(0, 0, 8, 0)
            scroll_layout.setSpacing(6)
            scroll.setWidget(scroll_host)
            left.addWidget(scroll, stretch=1)

            # 1. Shape & Weave Group
            geom_box = QGroupBox("Ring Shape && Weave Pattern (Flat Edge on Z=0)")
            geom_form = QFormLayout(geom_box)

            self.cb_sides = QComboBox()
            for s_num, s_lbl in RING_SIDES_INFO.items():
                self.cb_sides.addItem(s_lbl, s_num)
            self.cb_sides.setCurrentIndex(max(0, self.cb_sides.findData(self.params.ring_sides)))
            geom_form.addRow("Ring Sides:", self.cb_sides)

            self.cb_weave = QComboBox()
            for w_key, w_lbl in WEAVE_INFO.items():
                self.cb_weave.addItem(w_lbl, w_key)
            self.cb_weave.setCurrentIndex(max(0, self.cb_weave.findData(self.params.weave_type)))
            geom_form.addRow("Weave Pattern:", self.cb_weave)

            od_row = QHBoxLayout()
            od_row.setSpacing(6)
            self.sp_od = QDoubleSpinBox()
            self.sp_od.setRange(8.0, 55.0)
            self.sp_od.setSingleStep(0.5)
            self.sp_od.setDecimals(2)
            self.sp_od.setSuffix(" mm")
            self.sp_od.setValue(self.params.outer_diameter)
            self.btn_min_od = QPushButton("⇤ Min")
            self.btn_min_od.setFixedWidth(64)
            self.btn_min_od.setStyleSheet(
                "QPushButton { background-color: #1e3a5f; border: 1px solid #38bdf8; color: #e0f2fe; padding: 4px 6px; font-size: 9pt; }"
                "QPushButton:hover { background-color: #0284c7; color: #ffffff; }"
            )
            self.btn_min_od.setToolTip(
                "Auto-solve the smallest possible Outer Width (to 0.1 mm) that passes your Wire Thickness & Clearance without hitting the geometry constraint"
            )
            self.btn_min_od.clicked.connect(self._on_minimize_od)
            od_row.addWidget(self.sp_od, stretch=1)
            od_row.addWidget(self.btn_min_od)
            geom_form.addRow("Outer Width / Diameter:", od_row)

            wire_row = QHBoxLayout()
            wire_row.setSpacing(6)
            self.sp_wire = QDoubleSpinBox()
            self.sp_wire.setRange(1.0, 8.0)
            self.sp_wire.setSingleStep(0.1)
            self.sp_wire.setDecimals(2)
            self.sp_wire.setSuffix(" mm")
            self.sp_wire.setValue(self.params.wire_thickness)
            self.btn_max_wire = QPushButton("⇥ Max")
            self.btn_max_wire.setFixedWidth(64)
            self.btn_max_wire.setStyleSheet(
                "QPushButton { background-color: #1e3a5f; border: 1px solid #38bdf8; color: #e0f2fe; padding: 4px 6px; font-size: 9pt; }"
                "QPushButton:hover { background-color: #0284c7; color: #ffffff; }"
            )
            self.btn_max_wire.setToolTip(
                "Auto-solve the thickest possible Wire (to 0.05 mm) that fits inside your current Outer Width & Clearance without hitting the geometry constraint"
            )
            self.btn_max_wire.clicked.connect(self._on_maximize_wire)
            wire_row.addWidget(self.sp_wire, stretch=1)
            wire_row.addWidget(self.btn_max_wire)
            geom_form.addRow("Wire Thickness:", wire_row)

            self.sp_clear = QDoubleSpinBox()
            self.sp_clear.setRange(0.40, 2.50)
            self.sp_clear.setSingleStep(0.05)
            self.sp_clear.setDecimals(2)
            self.sp_clear.setSuffix(" mm")
            self.sp_clear.setValue(max(0.40, self.params.clearance))
            self.sp_clear.setToolTip(
                "Minimum 3D gap between neighboring rings (restricted >= 0.40 mm so printed links articulate freely without fusing or locking up)"
            )
            geom_form.addRow("Min Print Clearance:", self.sp_clear)

            self.sp_flat = QDoubleSpinBox()
            self.sp_flat.setRange(0.05, 1.50)
            self.sp_flat.setSingleStep(0.05)
            self.sp_flat.setDecimals(2)
            self.sp_flat.setSuffix(" mm")
            self.sp_flat.setValue(self.params.bottom_flat_cut)
            geom_form.addRow("Bottom Flat Cut (Z=0):", self.sp_flat)

            scroll_layout.addWidget(geom_box)

            # 2. Sheet Sizing Group
            size_box = QGroupBox("Sheet Sizing && Build Plate")
            size_form = QFormLayout(size_box)

            self.cb_mode = QComboBox()
            self.cb_mode.addItem("Max Bed Size (Auto-Fit Complete Links)", "bed")
            self.cb_mode.addItem("Exact Rows × Columns", "grid")
            self.cb_mode.setCurrentIndex(0 if self.params.sizing_mode == "bed" else 1)
            size_form.addRow("Sizing Mode:", self.cb_mode)

            self.cb_preset = QComboBox()
            for key, (_, _, label) in BED_PRESETS.items():
                self.cb_preset.addItem(label, key)
            self.cb_preset.setCurrentIndex(max(0, self.cb_preset.findData(self.params.bed_preset)))
            size_form.addRow("Bed Preset:", self.cb_preset)

            bed_xy_row = QHBoxLayout()
            self.sp_bed_x = QDoubleSpinBox()
            self.sp_bed_x.setRange(40.0, 1000.0)
            self.sp_bed_x.setDecimals(1)
            self.sp_bed_x.setSuffix(" mm X")
            self.sp_bed_x.setValue(self.params.bed_x)

            self.sp_bed_y = QDoubleSpinBox()
            self.sp_bed_y.setRange(40.0, 1000.0)
            self.sp_bed_y.setDecimals(1)
            self.sp_bed_y.setSuffix(" mm Y")
            self.sp_bed_y.setValue(self.params.bed_y)
            bed_xy_row.addWidget(self.sp_bed_x)
            bed_xy_row.addWidget(self.sp_bed_y)
            size_form.addRow("Bed Dimensions:", bed_xy_row)

            self.sp_margin = QDoubleSpinBox()
            self.sp_margin.setRange(0.0, 30.0)
            self.sp_margin.setSingleStep(1.0)
            self.sp_margin.setDecimals(1)
            self.sp_margin.setSuffix(" mm")
            self.sp_margin.setValue(self.params.bed_margin)
            size_form.addRow("Safe Bed Margin:", self.sp_margin)

            rc_row = QHBoxLayout()
            self.sp_rows = QSpinBox()
            self.sp_rows.setRange(2, 300)
            self.sp_rows.setSuffix(" rows")
            self.sp_rows.setValue(self.params.rows)

            self.sp_cols = QSpinBox()
            self.sp_cols.setRange(2, 300)
            self.sp_cols.setSuffix(" cols")
            self.sp_cols.setValue(self.params.cols)
            rc_row.addWidget(self.sp_rows)
            rc_row.addWidget(self.sp_cols)
            size_form.addRow("Grid Count:", rc_row)

            scroll_layout.addWidget(size_box)

            # 3. Peel-Away Base Plate & Border Group
            edge_box = QGroupBox("Base Plate, Edges && Armor Joiners")
            edge_form = QFormLayout(edge_box)

            self.chk_base_plate = QCheckBox("Include 3D-Printed Peel-Away Base Plate")
            self.chk_base_plate.setChecked(self.params.include_base_plate)
            self.chk_base_plate.setStyleSheet("color: #f8fafc; font-weight: bold;")
            edge_form.addRow("Base Plate:", self.chk_base_plate)

            plate_cfg_row = QHBoxLayout()
            self.sp_plate_thick = QDoubleSpinBox()
            self.sp_plate_thick.setRange(0.20, 1.60)
            self.sp_plate_thick.setSingleStep(0.10)
            self.sp_plate_thick.setDecimals(2)
            self.sp_plate_thick.setSuffix(" mm plate")
            self.sp_plate_thick.setValue(self.params.base_plate_thickness)

            self.sp_peel_gap = QDoubleSpinBox()
            self.sp_peel_gap.setRange(0.00, 0.80)
            self.sp_peel_gap.setSingleStep(0.05)
            self.sp_peel_gap.setDecimals(2)
            self.sp_peel_gap.setSuffix(" mm peel gap")
            self.sp_peel_gap.setValue(self.params.base_peel_gap)
            self.sp_peel_gap.setToolTip(
                "Vertical peel gap above the base slab (default: 0.20 mm = 1 standard layer).\n"
                "The two breakaway tack dots bridge this gap right under each ring's flat bottom bar."
            )
            plate_cfg_row.addWidget(self.sp_plate_thick)
            plate_cfg_row.addWidget(self.sp_peel_gap)
            edge_form.addRow("Plate / Gap:", plate_cfg_row)

            tack_dots_row = QHBoxLayout()
            self.sp_pad_len = QDoubleSpinBox()
            self.sp_pad_len.setRange(0.50, 6.00)
            self.sp_pad_len.setSingleStep(0.10)
            self.sp_pad_len.setDecimals(2)
            self.sp_pad_len.setSuffix(" mm len")
            self.sp_pad_len.setValue(self.params.tack_pad_length)
            self.sp_pad_len.setToolTip(
                "Length of each of the 2 purple breakaway tack dots along the ring's flat bottom bar (default: 1.60 mm).\n"
                "• Increase (e.g. 2.00–2.80 mm) if a printer knocks rings off the peel-away base.\n"
                "• Decrease (e.g. 1.00–1.30 mm) for lighter peel release."
            )

            self.sp_pad_wid = QDoubleSpinBox()
            self.sp_pad_wid.setRange(0.45, 3.50)
            self.sp_pad_wid.setSingleStep(0.10)
            self.sp_pad_wid.setDecimals(2)
            self.sp_pad_wid.setSuffix(" mm wid")
            self.sp_pad_wid.setValue(self.params.tack_pad_width)
            self.sp_pad_wid.setToolTip(
                "Width of each of the 2 purple breakaway tack dots across the ring's flat bottom bar (default: 1.00 mm ≈ 2 nozzle walls).\n"
                "• Increase (e.g. 1.30–1.80 mm) for much stronger grip against nozzle knock-off!\n"
                "• Decrease (e.g. 0.65–0.80 mm) for easier peel removal."
            )
            tack_dots_row.addWidget(self.sp_pad_len)
            tack_dots_row.addWidget(self.sp_pad_wid)
            edge_form.addRow("Tack Dots (2/Ring):", tack_dots_row)

            self.cb_edge = QComboBox()
            self.cb_edge.addItem("Standard Sheet Edges (Weave-Ready)", "standard")
            self.cb_edge.addItem("Closed Border (Flush Biconnected Frame)", "closed")
            self.cb_edge.setCurrentIndex(0 if self.params.edge_mode == "standard" else 1)
            edge_form.addRow("Edge Mode:", self.cb_edge)

            joiner_row = QHBoxLayout()
            self.chk_companion_joiners = QCheckBox("Also export *_joiners.stl")
            self.chk_companion_joiners.setChecked(True)
            self.sp_joiners = QSpinBox()
            self.sp_joiners.setRange(1, 200)
            self.sp_joiners.setSuffix(" pins")
            self.sp_joiners.setValue(self.params.joiner_count)
            joiner_row.addWidget(self.chk_companion_joiners)
            joiner_row.addWidget(self.sp_joiners)
            edge_form.addRow("Split Joiner Rings:", joiner_row)

            scroll_layout.addWidget(edge_box)

            # 3B. Pre-Cut Zipper Seam Group (Outputs 3 Clearly Labeled Variants)
            zip_box = QGroupBox("⚡ Modular Zipper Seam (Captive Pre-Cut Edge Rings)")
            zip_vbox = QVBoxLayout(zip_box)
            zip_vbox.setSpacing(6)

            zip_top_row = QHBoxLayout()
            self.chk_zipper = QCheckBox("Enable Zipper Seam (Exports All 3 Sheet Variants)")
            self.chk_zipper.setChecked(self.params.enable_zipper)
            self.chk_zipper.setStyleSheet("color: #fda4af; font-weight: bold;")
            self.chk_zipper.setToolTip(
                "Forces EVEN Rows × Cols for true weave alternation and exports 3 clearly-labeled STL variants in one click:\n"
                "  1. NoZip_AllSolid (all 4 sides closed)\n"
                "  2. Zip1Side_TopEdge (1 seam for sleeves/bracers/strips)\n"
                "  3. Zip2Side_TopRight_LTile (2 adjacent seams for infinite X×Y armor tiling)"
            )
            zip_top_row.addWidget(self.chk_zipper)
            zip_vbox.addLayout(zip_top_row)

            zip_gap_form = QFormLayout()
            self.sp_zip_gap = QDoubleSpinBox()
            self.sp_zip_gap.setRange(0.20, 1.50)
            self.sp_zip_gap.setSingleStep(0.05)
            self.sp_zip_gap.setDecimals(2)
            self.sp_zip_gap.setSuffix(" mm")
            self.sp_zip_gap.setValue(self.params.zipper_gap)
            self.sp_zip_gap.setToolTip(
                "Width of the pre-cut snap slot at the top crest of each captive zipper edge ring (default: 0.40 mm)"
            )
            zip_gap_form.addRow("Zipper Slot Gap:", self.sp_zip_gap)
            zip_vbox.addLayout(zip_gap_form)

            self.lbl_zip_guide = QLabel()
            self.lbl_zip_guide.setWordWrap(True)
            self.lbl_zip_guide.setStyleSheet(
                "background-color: #121723; border: 1px solid #334155; border-radius: 6px; padding: 6px; font-size: 8.4pt;"
            )
            zip_vbox.addWidget(self.lbl_zip_guide)

            scroll_layout.addWidget(zip_box)

            # 4. Live Readout Card
            stats_frame = QFrame()
            stats_frame.setObjectName("statsCard")
            stats_layout = QVBoxLayout(stats_frame)
            self.lbl_stats = QLabel("Calculating...")
            self.lbl_stats.setWordWrap(True)
            self.lbl_stats.setStyleSheet("font-size: 9.0pt; line-height: 1.32;")
            stats_layout.addWidget(self.lbl_stats)
            scroll_layout.addWidget(stats_frame)
            scroll_layout.addStretch(1)

            # 5. Export Buttons (Pinned at Bottom of Left Column)
            self.btn_export = QPushButton("⬇ Export Chainmail Sheet (.STL)")
            self.btn_export.setObjectName("exportBtn")
            self.btn_export.clicked.connect(self._on_export_sheet)
            left.addWidget(self.btn_export)

            sub_export_row = QHBoxLayout()
            self.btn_export_single = QPushButton("🔍 1 Solid Link")
            self.btn_export_single.clicked.connect(lambda: self._on_export_single_link(is_zipper=False))
            self.btn_export_ziplink = QPushButton("⚡ 1 Zip Link")
            self.btn_export_ziplink.clicked.connect(lambda: self._on_export_single_link(is_zipper=True))
            self.btn_export_joiners = QPushButton("🔗 Split Joiners")
            self.btn_export_joiners.setObjectName("joinerBtn")
            self.btn_export_joiners.clicked.connect(self._on_export_joiners_only)
            sub_export_row.addWidget(self.btn_export_single)
            sub_export_row.addWidget(self.btn_export_ziplink)
            sub_export_row.addWidget(self.btn_export_joiners)
            left.addLayout(sub_export_row)

            # Right Preview Column
            right_panel = QWidget()
            right = QVBoxLayout(right_panel)
            right.setContentsMargins(8, 0, 0, 0)
            right.setSpacing(8)
            splitter.addWidget(right_panel)
            splitter.setStretchFactor(0, 0)
            splitter.setStretchFactor(1, 1)
            splitter.setSizes([595, 760])

            mode_bar = QHBoxLayout()
            mode_lbl = QLabel("Inspect:")
            mode_lbl.setStyleSheet("color: #94a3b8; font-weight: bold;")
            self.btn_mode_single = QPushButton("🔍 Solid Link")
            self.btn_mode_ziplink = QPushButton("⚡ Zipper Link")
            self.btn_mode_patch = QPushButton("⛓ Weave Patch")
            self.btn_mode_joiner = QPushButton("🔗 Split Joiner")
            for b in (self.btn_mode_single, self.btn_mode_ziplink, self.btn_mode_patch, self.btn_mode_joiner):
                b.setCheckable(True)
            self.btn_mode_patch.setChecked(True)
            self.btn_mode_single.clicked.connect(lambda: self._set_preview_mode("single"))
            self.btn_mode_ziplink.clicked.connect(lambda: self._set_preview_mode("ziplink"))
            self.btn_mode_patch.clicked.connect(lambda: self._set_preview_mode("patch"))
            self.btn_mode_joiner.clicked.connect(lambda: self._set_preview_mode("joiner"))

            self.chk_wire = QCheckBox("Wireframe")
            self.chk_wire.setChecked(True)
            self.chk_wire.toggled.connect(self._on_toggle_display)
            self.chk_bed_hl = QCheckBox("Highlight Z=0 Flat")
            self.chk_bed_hl.setChecked(True)
            self.chk_bed_hl.toggled.connect(self._on_toggle_display)

            for w_m in (
                mode_lbl,
                self.btn_mode_single,
                self.btn_mode_ziplink,
                self.btn_mode_patch,
                self.btn_mode_joiner,
                self.chk_wire,
                self.chk_bed_hl,
            ):
                mode_bar.addWidget(w_m)
            mode_bar.addStretch(1)
            right.addLayout(mode_bar)

            cam_bar = QHBoxLayout()
            cam_lbl = QLabel("Camera:")
            cam_lbl.setStyleSheet("color: #94a3b8; font-weight: bold;")
            btn_iso = QPushButton("3D Iso")
            btn_iso.clicked.connect(lambda: self.preview.set_view_preset(-36.0, 28.0))
            btn_face = QPushButton("Ring Face (True 1:1)")
            btn_face.setToolTip("Look 90° perpendicular to the tilted ring plane to verify true 1:1 non-oval shape")
            btn_face.clicked.connect(self._on_view_ring_face)
            btn_top = QPushButton("Top XY")
            btn_top.clicked.connect(lambda: self.preview.set_view_preset(0.0, 89.0))
            btn_front = QPushButton("Front XZ")
            btn_front.clicked.connect(lambda: self.preview.set_view_preset(0.0, 0.0))
            btn_side = QPushButton("Side YZ")
            btn_side.clicked.connect(lambda: self.preview.set_view_preset(90.0, 0.0))
            btn_bottom = QPushButton("Bottom Z=0")
            btn_bottom.clicked.connect(lambda: self.preview.set_view_preset(0.0, -89.0))
            btn_center = QPushButton("⌖ Recenter")
            btn_center.setToolTip("Recenter panned/zoomed model (Tip: Right-drag or Middle-drag to pan model)")
            btn_center.clicked.connect(lambda: self.preview.reset_pan_zoom())
            pan_hint = QLabel("Left-Drag: Orbit • Right-Drag: Pan • Wheel: Zoom")
            pan_hint.setStyleSheet("color: #64748b; font-size: 8.2pt; margin-left: 6px;")

            for w_btn in (cam_lbl, btn_iso, btn_face, btn_top, btn_front, btn_side, btn_bottom, btn_center, pan_hint):
                cam_bar.addWidget(w_btn)
            cam_bar.addStretch(1)
            right.addLayout(cam_bar)

            self.preview = UnitCellPreviewWidget()
            right.addWidget(self.preview, stretch=1)

            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.setInterval(90)
            self._timer.timeout.connect(self._refresh_preview)

            for spin in (
                self.sp_od,
                self.sp_wire,
                self.sp_clear,
                self.sp_flat,
                self.sp_bed_x,
                self.sp_bed_y,
                self.sp_margin,
                self.sp_rows,
                self.sp_cols,
                self.sp_plate_thick,
                self.sp_peel_gap,
                self.sp_pad_len,
                self.sp_pad_wid,
                self.sp_joiners,
                self.sp_zip_gap,
            ):
                spin.valueChanged.connect(self._schedule_refresh)
            self.sp_peel_gap.valueChanged.connect(lambda _: self._sync_control_states())

            self.cb_sides.currentIndexChanged.connect(self._on_shape_or_weave_changed)
            self.cb_weave.currentIndexChanged.connect(self._on_shape_or_weave_changed)
            self.chk_base_plate.toggled.connect(self._on_mode_or_preset_changed)
            self.chk_zipper.toggled.connect(self._on_mode_or_preset_changed)
            self.cb_mode.currentIndexChanged.connect(self._on_mode_or_preset_changed)
            self.cb_preset.currentIndexChanged.connect(self._on_mode_or_preset_changed)
            self.cb_edge.currentIndexChanged.connect(self._schedule_refresh)
            self._sync_control_states()

        def _on_view_ring_face(self) -> None:
            """Set camera 90° perpendicular to the ring's tilted plane (from above bed) to verify true 1:1 shape."""
            tilt = self.current_uc.tilt_deg if self.current_uc is not None else 38.0
            yaw = 135.0 if (self.current_uc and self.current_uc.weave_type == "ortho_4in1") else 180.0
            self.preview.set_view_preset(yaw, max(-89.0, min(89.0, 90.0 - tilt)))

        def _on_reset_defaults(self) -> None:
            """Reset every parameter, dropdown, and checkbox back to factory defaults."""
            d = ChainmailParams()
            widgets = (
                self.cb_sides,
                self.cb_weave,
                self.sp_od,
                self.sp_wire,
                self.sp_clear,
                self.sp_flat,
                self.cb_mode,
                self.cb_preset,
                self.sp_bed_x,
                self.sp_bed_y,
                self.sp_margin,
                self.sp_rows,
                self.sp_cols,
                self.chk_base_plate,
                self.sp_plate_thick,
                self.sp_peel_gap,
                self.sp_pad_len,
                self.sp_pad_wid,
                self.cb_edge,
                self.chk_companion_joiners,
                self.sp_joiners,
                self.chk_zipper,
                self.sp_zip_gap,
            )
            for w in widgets:
                w.blockSignals(True)
            self.cb_sides.setCurrentIndex(max(0, self.cb_sides.findData(d.ring_sides)))
            self.cb_weave.setCurrentIndex(max(0, self.cb_weave.findData(d.weave_type)))
            self.sp_od.setValue(d.outer_diameter)
            self.sp_wire.setValue(d.wire_thickness)
            self.sp_clear.setValue(d.clearance)
            self.sp_flat.setValue(d.bottom_flat_cut)
            self.cb_mode.setCurrentIndex(0 if d.sizing_mode == "bed" else 1)
            self.cb_preset.setCurrentIndex(max(0, self.cb_preset.findData(d.bed_preset)))
            self.sp_bed_x.setValue(d.bed_x)
            self.sp_bed_y.setValue(d.bed_y)
            self.sp_margin.setValue(d.bed_margin)
            self.sp_rows.setValue(d.rows)
            self.sp_cols.setValue(d.cols)
            self.chk_base_plate.setChecked(d.include_base_plate)
            self.sp_plate_thick.setValue(d.base_plate_thickness)
            self.sp_peel_gap.setValue(d.base_peel_gap)
            self.sp_pad_len.setValue(d.tack_pad_length)
            self.sp_pad_wid.setValue(d.tack_pad_width)
            self.cb_edge.setCurrentIndex(0 if d.edge_mode == "standard" else 1)
            self.chk_companion_joiners.setChecked(True)
            self.sp_joiners.setValue(d.joiner_count)
            self.chk_zipper.setChecked(d.enable_zipper)
            self.sp_zip_gap.setValue(d.zipper_gap)
            for w in widgets:
                w.blockSignals(False)

            self._sync_control_states()
            self.preview.zoom = 1.0
            self.preview.set_view_preset(-36.0, 28.0)
            self._refresh_preview()

        def _on_minimize_od(self) -> None:
            """Snap Outer Width down (or up from an invalid value) to the exact smallest feasible ring size."""
            p = self._collect_params()
            try:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                min_od = find_min_outer_diameter(p, step_mm=0.10)
            except ValueError as exc:
                QMessageBox.warning(self, "Cannot Minimize Outer Width", str(exc))
                return
            finally:
                QApplication.restoreOverrideCursor()

            self.sp_od.blockSignals(True)
            self.sp_od.setValue(min_od)
            self.sp_od.blockSignals(False)
            self._refresh_preview()

        def _on_maximize_wire(self) -> None:
            """Snap Wire Thickness up (or down from an invalid value) to the exact thickest feasible wire."""
            p = self._collect_params()
            try:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                max_wd = find_max_wire_thickness(p, step_mm=0.05)
            except ValueError as exc:
                QMessageBox.warning(self, "Cannot Maximize Wire Thickness", str(exc))
                return
            finally:
                QApplication.restoreOverrideCursor()

            self.sp_wire.blockSignals(True)
            self.sp_wire.setValue(max_wd)
            self.sp_wire.blockSignals(False)
            self._refresh_preview()

        def _on_shape_or_weave_changed(self) -> None:
            """Auto-bump Outer Width up to a valid minimum if switching to a denser weave or tighter polygon."""
            sides = int(self.cb_sides.currentData())
            weave = str(self.cb_weave.currentData())
            min_od = recommended_min_od(weave, sides, self.sp_wire.value(), self.sp_clear.value())
            if self.sp_od.value() < min_od:
                self.sp_od.blockSignals(True)
                self.sp_od.setValue(min_od)
                self.sp_od.blockSignals(False)
            self._sync_control_states()
            self._schedule_refresh()

        def _set_preview_mode(self, mode: str) -> None:
            self.btn_mode_single.setChecked(mode == "single")
            self.btn_mode_ziplink.setChecked(mode == "ziplink")
            self.btn_mode_patch.setChecked(mode == "patch")
            self.btn_mode_joiner.setChecked(mode == "joiner")
            self.preview.set_preview_mode(mode)

        def _on_toggle_display(self) -> None:
            self.preview.show_wireframe = self.chk_wire.isChecked()
            self.preview.highlight_bed_flat = self.chk_bed_hl.isChecked()
            self.preview.update()

        def _sync_control_states(self) -> None:
            is_bed = self.cb_mode.currentData() == "bed"
            preset = self.cb_preset.currentData()
            has_plate = self.chk_base_plate.isChecked()
            zip_on = self.chk_zipper.isChecked()
            weave = self.cb_weave.currentData()

            self.cb_preset.setEnabled(is_bed)
            self.sp_margin.setEnabled(is_bed)
            self.sp_bed_x.setEnabled(is_bed and preset == "custom")
            self.sp_bed_y.setEnabled(is_bed and preset == "custom")
            self.sp_rows.setEnabled(not is_bed)
            self.sp_cols.setEnabled(not is_bed)
            self.sp_plate_thick.setEnabled(has_plate)
            self.sp_peel_gap.setEnabled(has_plate)
            dots_active = has_plate and (self.sp_peel_gap.value() > 0.02)
            self.sp_pad_len.setEnabled(dots_active)
            self.sp_pad_wid.setEnabled(dots_active)
            self.sp_zip_gap.setEnabled(zip_on)

            # Force weave-ready Standard Edges & step=2 EVEN grid counts when Zipper Mode is ON
            self.cb_edge.setEnabled((weave in ("euro_4in1", "dragon_scale")) and not zip_on)
            if zip_on:
                if self.cb_edge.currentIndex() != 0:
                    self.cb_edge.blockSignals(True)
                    self.cb_edge.setCurrentIndex(0)
                    self.cb_edge.blockSignals(False)
                self.sp_rows.setSingleStep(2)
                self.sp_cols.setSingleStep(2)
                min_r = 4 if weave == "euro_6in1" else 2
                cur_r = max(min_r, self.sp_rows.value())
                cur_c = max(2, self.sp_cols.value())
                if cur_r % 2 == 1:
                    self.sp_rows.blockSignals(True)
                    self.sp_rows.setValue(cur_r + 1)
                    self.sp_rows.blockSignals(False)
                if cur_c % 2 == 1:
                    self.sp_cols.blockSignals(True)
                    self.sp_cols.setValue(cur_c + 1)
                    self.sp_cols.blockSignals(False)
                self.btn_export.setText("⬇ Export All 3 Sheet Variants (NoZip + 1Side + 2Side L-Tile)")
            else:
                self.sp_rows.setSingleStep(1)
                self.sp_cols.setSingleStep(1)
                self.btn_export.setText("⬇ Export Chainmail Sheet (.STL)")

            g_tag = _fmt_mm_tag(self.sp_zip_gap.value())
            if zip_on:
                self.lbl_zip_guide.setText(
                    "<b style='color:#10b981;'>✓ Even Rows × Cols Enforced</b> (seamless alternating weave mating)<br>"
                    "<b style='color:#e2e8f0;'>Clicking Export generates 3 clearly-labeled STL files:</b><br>"
                    "• <b style='color:#f59e0b;'>1_NoZip_AllSolid</b> — All 4 edges solid closed loops (standalone / end piece)<br>"
                    f"• <b style='color:#38bdf8;'>2_Zip1Side_TopEdge_gap{g_tag}</b> — Top row pre-cut ({self.sp_zip_gap.value():.2f} mm) • Sleeves / bracers / strips<br>"
                    f"• <b style='color:#f43f5e;'>3_Zip2Side_TopRight_LTile_gap{g_tag}</b> — Top + Right pre-cut, Bottom + Left solid • Tile X×Y!"
                )
            else:
                self.lbl_zip_guide.setText(
                    "<span style='color:#94a3b8;'>Zipper Mode is <b>OFF</b> — exports 1 standard solid-edge sheet (<b>*_NoZip.stl</b>). "
                    "Check the box above to auto-enforce even rows/cols and output all 3 modular Zipper STL variants at once.</span>"
                )

            if preset != "custom" and preset in BED_PRESETS:
                bx, by, _ = BED_PRESETS[preset]
                self.sp_bed_x.blockSignals(True)
                self.sp_bed_y.blockSignals(True)
                self.sp_bed_x.setValue(bx)
                self.sp_bed_y.setValue(by)
                self.sp_bed_x.blockSignals(False)
                self.sp_bed_y.blockSignals(False)

        def _on_mode_or_preset_changed(self) -> None:
            self._sync_control_states()
            self._schedule_refresh()

        def _schedule_refresh(self) -> None:
            self._timer.start()

        def _collect_params(self) -> ChainmailParams:
            return ChainmailParams(
                ring_sides=int(self.cb_sides.currentData()),
                weave_type=str(self.cb_weave.currentData()),
                outer_diameter=self.sp_od.value(),
                wire_thickness=self.sp_wire.value(),
                clearance=self.sp_clear.value(),
                bottom_flat_cut=self.sp_flat.value(),
                sizing_mode=self.cb_mode.currentData(),
                rows=self.sp_rows.value(),
                cols=self.sp_cols.value(),
                bed_preset=self.cb_preset.currentData(),
                bed_x=self.sp_bed_x.value(),
                bed_y=self.sp_bed_y.value(),
                bed_margin=self.sp_margin.value(),
                edge_mode=self.cb_edge.currentData(),
                include_base_plate=self.chk_base_plate.isChecked(),
                base_plate_thickness=self.sp_plate_thick.value(),
                base_peel_gap=self.sp_peel_gap.value(),
                tack_pad_length=self.sp_pad_len.value(),
                tack_pad_width=self.sp_pad_wid.value(),
                joiner_count=self.sp_joiners.value(),
                enable_zipper=self.chk_zipper.isChecked(),
                zipper_gap=self.sp_zip_gap.value(),
            )

        def _refresh_preview(self) -> None:
            if self.chk_zipper.isChecked():
                # Keep spinbox guide label synced when Zipper Slot Gap changes
                self._sync_control_states()
            self.params = self._collect_params()
            try:
                uc = solve_unit_cell(self.params)
                self.current_uc = uc
                placements_rc, eff_r, eff_c = compute_link_placements_with_rc(self.params, uc)
                n_links = len(placements_rc)

                # Sync spinboxes if Bed Auto-Fit OR Zipper Even-Grid rounding adjusted rows/cols
                if self.sp_rows.value() != eff_r or self.sp_cols.value() != eff_c:
                    self.sp_rows.blockSignals(True)
                    self.sp_cols.blockSignals(True)
                    self.sp_rows.setValue(eff_r)
                    self.sp_cols.setValue(eff_c)
                    self.sp_rows.blockSignals(False)
                    self.sp_cols.blockSignals(False)
                    self.params.rows = eff_r
                    self.params.cols = eff_c

                xs = [p[0] for p in placements_rc]
                ys = [p[1] for p in placements_rc]
                plate_pad = 3.6 if self.params.include_base_plate else 0.0
                z_extra = (
                    (self.params.base_plate_thickness + self.params.base_peel_gap)
                    if self.params.include_base_plate
                    else 0.0
                )
                dim_x = (max(xs) - min(xs)) + uc.link_extents[0] + plate_pad
                dim_y = (max(ys) - min(ys)) + uc.link_extents[1] + plate_pad
                dim_z = uc.link_extents[2] + z_extra

                odd_cnt = sum(1 for p in placements_rc if p[2])
                even_cnt = n_links - odd_cnt
                tris = (
                    even_cnt * len(uc.master_even.faces)
                    + odd_cnt * len(uc.master_odd.faces)
                    + (n_links * 32 if self.params.include_base_plate else 0)
                )
                mb_est = (tris * 50 + 84) / (1024 * 1024)
                total_bed_cm2 = (n_links * uc.flat_contact_area_per_link) / 100.0
                dots_info = (
                    f" • 2× {self.params.tack_pad_length:.2f}×{self.params.tack_pad_width:.2f} mm dots"
                    if self.params.base_peel_gap > 0.02
                    else " • flush"
                )
                plate_note = (
                    f"ON ({self.params.base_plate_thickness:.2f} mm + {self.params.base_peel_gap:.2f} mm gap{dots_info})"
                    if self.params.include_base_plate
                    else f"OFF ({total_bed_cm2:.1f} cm² direct Z=0)"
                )

                rc_coords = [(p[3], p[4]) for p in placements_rc]
                n_zip_1 = int(np.sum(compute_zipper_mask(uc.weave_type, eff_r, eff_c, rc_coords, "1side_top")))
                n_zip_2 = int(np.sum(compute_zipper_mask(uc.weave_type, eff_r, eff_c, rc_coords, "2side_top_right")))

                def _wbr(s: str) -> str:
                    return s.replace("_", "_&#8203;")

                base_stem = build_sheet_base_stem(self.params, eff_r, eff_c)
                if self.params.enable_zipper:
                    v_names = build_zipper_variant_filenames(base_stem, self.params.zipper_gap)
                    fname_html = (
                        f"<b style='color:#fda4af;'>3 Output Files ({n_zip_1} zip in 1Side • {n_zip_2} zip in 2Side L-Tile):</b><br>"
                        f"<span style='color:#f59e0b; font-family:Consolas,monospace; font-size:7.9pt;'>1) {_wbr(v_names['none'])}</span><br>"
                        f"<span style='color:#38bdf8; font-family:Consolas,monospace; font-size:7.9pt;'>2) {_wbr(v_names['1side_top'])}</span><br>"
                        f"<span style='color:#f43f5e; font-family:Consolas,monospace; font-size:7.9pt;'>3) {_wbr(v_names['2side_top_right'])}</span>"
                    )
                    self.btn_export.setToolTip(
                        "Exports all 3 variants:\n  • " + "\n  • ".join(v_names.values())
                    )
                else:
                    preview_fname = build_sheet_filename(self.params, eff_r, eff_c)
                    fname_html = (
                        f"<b style='color:#cbd5e1;'>Auto Filename:</b> "
                        f"<span style='color:#94a3b8; font-family:Consolas,monospace; font-size:8.2pt;'>{_wbr(preview_fname)}</span>"
                    )
                    self.btn_export.setToolTip(f"Default filename: {preview_fname}")

                self.lbl_stats.setText(
                    f"<b style='color:#38bdf8;'>Total Sheet Links:</b> <b>{n_links:,}</b> "
                    f"({eff_r} rows × {eff_c} cols • {self.params.ring_sides}-sided)<br>"
                    f"<b style='color:#38bdf8;'>Sheet Dimensions:</b> "
                    f"<b>{dim_x:.1f} × {dim_y:.1f} × {dim_z:.1f} mm</b><br>"
                    f"<b style='color:#10b981;'>Verified 3D Clearance:</b> "
                    f"<b>{uc.achieved_clearance:.2f} mm</b> (target ≥ {self.params.clearance:.2f} mm)<br>"
                    f"<b style='color:#f59e0b;'>Peel-Away Base Plate:</b> <b>{plate_note}</b><br>"
                    f"<b style='color:#94a3b8;'>Mesh Size:</b> ~{tris:,} tris (~{mb_est:.1f} MB per STL)<br>"
                    f"{fname_html}"
                )
                self.btn_export_single.setToolTip(f"Default filename: {build_single_link_filename(self.params, is_zipper=False)}")
                self.btn_export_ziplink.setToolTip(f"Default filename: {build_single_link_filename(self.params, is_zipper=True)}")
                self.btn_export_joiners.setToolTip(f"Default filename: {build_joiners_filename(self.params)}")
                joiner_m = build_split_joiner_link(
                    self.params.outer_diameter,
                    self.params.wire_thickness,
                    self.params.clearance,
                    self.params.bottom_flat_cut,
                    ring_sides=self.params.ring_sides,
                )
                self.btn_export.setEnabled(True)
                self.btn_export_single.setEnabled(True)
                self.btn_export_ziplink.setEnabled(True)
                self.preview.set_unit_cell(uc, None, joiner=joiner_m, params=self.params)
            except ValueError as exc:
                self.current_uc = None
                self.btn_export.setEnabled(False)
                self.btn_export_single.setEnabled(False)
                self.btn_export_ziplink.setEnabled(False)
                self.lbl_stats.setText(f"<span style='color:#f87171;'><b>Constraint Notice:</b> {exc}</span>")
                self.preview.set_unit_cell(None, str(exc), joiner=None, params=self.params)

        def _on_export_single_link(self, is_zipper: bool = False) -> None:
            if self.current_uc is None:
                return
            default_name = build_single_link_filename(self.params, is_zipper=is_zipper)
            title = "Export Single Pre-Cut Zipper Link STL" if is_zipper else "Export Single Solid Link STL"
            out_file, _ = QFileDialog.getSaveFileName(
                self,
                title,
                str(self._last_export_dir / default_name),
                "STL Files (*.stl)",
            )
            if not out_file:
                return
            if not out_file.lower().endswith(".stl"):
                out_file += ".stl"
            self._last_export_dir = Path(out_file).parent
            try:
                if is_zipper:
                    z_even, _ = build_zipper_master_pair(self.current_uc, self.params)
                    m = z_even.copy()
                else:
                    m = self.current_uc.master_even.copy()
                if self.params.include_base_plate:
                    pv, pf, z_lift = build_peel_away_base_plate(
                        uc=self.current_uc,
                        xs_centered=np.array([0.0], dtype=np.float32),
                        ys_centered=np.array([0.0], dtype=np.float32),
                        odd_mask=np.array([False], dtype=bool),
                        links_min_xy=m.bounds[0, :2],
                        links_max_xy=m.bounds[1, :2],
                        base_thickness=self.params.base_plate_thickness,
                        peel_gap=self.params.base_peel_gap,
                        tack_pad_length=self.params.tack_pad_length,
                        tack_pad_width=self.params.tack_pad_width,
                    )
                    v_link = np.asarray(m.vertices, dtype=np.float32).copy()
                    v_link[:, 2] += np.float32(z_lift)
                    f_link = np.asarray(m.faces, dtype=np.int64) + len(pv)
                    verts_out = np.vstack([pv, v_link])
                    faces_out = np.vstack([pf, f_link])
                else:
                    verts_out = m.vertices
                    faces_out = m.faces
                dt = write_binary_stl_fast(out_file, verts_out, faces_out)
                kind_str = f"pre-cut zipper link ({self.params.zipper_gap:.2f} mm gap)" if is_zipper else "solid link"
                QMessageBox.information(
                    self,
                    "Single Link Exported",
                    f"Exported {self.params.ring_sides}-sided {kind_str}"
                    f"{' + peel-away base plate' if self.params.include_base_plate else ''} "
                    f"in {dt:.3f}s:\n{out_file}",
                )
            except Exception as exc:
                QMessageBox.critical(self, "Export Failed", str(exc))

        def _on_export_sheet(self) -> None:
            if self.current_uc is None:
                return

            if not self.params.enable_zipper:
                default_name = build_sheet_filename(
                    self.params, self.sp_rows.value(), self.sp_cols.value()
                )
                out_file, _ = QFileDialog.getSaveFileName(
                    self,
                    "Export Chainmail Sheet STL (No Zipper)",
                    str(self._last_export_dir / default_name),
                    "STL Files (*.stl)",
                )
                if not out_file:
                    return
                if not out_file.lower().endswith(".stl"):
                    out_file += ".stl"
                self._last_export_dir = Path(out_file).parent

                try:
                    res = generate_chainmail_sheet(self.params, self.current_uc, zipper_variant="none")
                    t_write = write_binary_stl_fast(out_file, res.vertices, res.faces)
                    total_sec = res.build_time_sec + t_write
                    msg = (
                        f"Exported {res.link_count:,} watertight {self.params.ring_sides}-sided links "
                        f"({WEAVE_INFO.get(self.params.weave_type, self.params.weave_type)}) in {total_sec:.2f}s!\n\n"
                        f"Sheet File: {out_file}\n"
                        f"Dimensions: {res.sheet_extents[0]:.1f} × {res.sheet_extents[1]:.1f} × {res.sheet_extents[2]:.1f} mm\n"
                        f"Min 3D Clearance: {res.unit_cell.achieved_clearance:.2f} mm\n"
                        f"Peel-Away Base Plate: {'Included' if self.params.include_base_plate else 'Disabled'}"
                    )

                    if self.chk_companion_joiners.isChecked():
                        j_path = Path(out_file).with_name(Path(out_file).stem + "_joiners.stl")
                        jv, jf = generate_joiner_links_batch(self.params)
                        write_binary_stl_fast(j_path, jv, jf, "CosplayDad3D Split Joiner Links")
                        msg += f"\n\nCompanion {self.params.ring_sides}-Sided Split Joiner Links ({self.params.joiner_count}x):\n{j_path}"

                    QMessageBox.information(self, "STL Export Complete", msg)
                except Exception as exc:
                    QMessageBox.critical(self, "Export Failed", str(exc))
                return

            # Zipper Mode ON -> Export ALL 3 clearly-labeled sheet STL variants in one shot!
            base_stem = build_sheet_base_stem(self.params, self.sp_rows.value(), self.sp_cols.value())
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "Choose Folder & Base Name (Will Export All 3 Zipper Variants)",
                str(self._last_export_dir / f"{base_stem}.stl"),
                "STL Files (*.stl)",
            )
            if not chosen:
                return
            chosen_p = Path(chosen)
            self._last_export_dir = chosen_p.parent
            user_stem = chosen_p.stem
            for suffix_strip in (
                "_1_NoZip_AllSolid",
                f"_2_Zip1Side_TopEdge_gap{_fmt_mm_tag(self.params.zipper_gap)}",
                f"_3_Zip2Side_TopRight_LTile_gap{_fmt_mm_tag(self.params.zipper_gap)}",
                "_NoZip",
            ):
                if user_stem.endswith(suffix_strip):
                    user_stem = user_stem[: -len(suffix_strip)]
                    break

            v_files = build_zipper_variant_filenames(user_stem, self.params.zipper_gap)
            try:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                t0_all = time.perf_counter()
                out_paths: Dict[str, Tuple[Path, SheetResult]] = {}
                for v_key, v_fname in v_files.items():
                    dst_p = chosen_p.parent / v_fname
                    res_v = generate_chainmail_sheet(self.params, self.current_uc, zipper_variant=v_key)
                    write_binary_stl_fast(dst_p, res_v.vertices, res_v.faces)
                    out_paths[v_key] = (dst_p, res_v)

                joiner_note = ""
                if self.chk_companion_joiners.isChecked():
                    j_path = chosen_p.parent / f"{user_stem}_spare_joiners_{self.params.joiner_count}x.stl"
                    jv, jf = generate_joiner_links_batch(self.params)
                    write_binary_stl_fast(j_path, jv, jf, "CosplayDad3D Split Joiner Links")
                    joiner_note = f"\n\nSpare Loose Split Joiners ({self.params.joiner_count}x):\n  • {j_path.name}"

                dt_all = time.perf_counter() - t0_all
            except Exception as exc:
                QMessageBox.critical(self, "Export Failed", str(exc))
                return
            finally:
                QApplication.restoreOverrideCursor()

            p1, r1 = out_paths["none"]
            p2, r2 = out_paths["1side_top"]
            p3, r3 = out_paths["2side_top_right"]
            msg = (
                f"Exported all 3 MakerWorld-ready Sheet Variants ({r1.rows} × {r1.cols} EVEN grid, "
                f"{r1.link_count:,} links/sheet) in {dt_all:.2f}s!\n\n"
                f"Folder: {chosen_p.parent}\n\n"
                f"1) ALL SOLID (No Zipper — standalone sheet or final border piece):\n"
                f"   • {p1.name}  (0 pre-cut links)\n\n"
                f"2) 1-SIDE SEAM ZIPPER (Top Edge pre-cut at {self.params.zipper_gap:.2f} mm — wrap into bracers/sleeves/belts or 1D strips):\n"
                f"   • {p2.name}  ({r2.zipper_count} pre-cut Top-edge links)\n\n"
                f"3) 2-SIDE 'L-TILE' ZIPPER (Top + Right pre-cut at {self.params.zipper_gap:.2f} mm, Bottom + Left solid — tile infinitely in X & Y!):\n"
                f"   • {p3.name}  ({r3.zipper_count} pre-cut Top+Right links)"
                f"{joiner_note}"
            )
            QMessageBox.information(self, "All 3 Zipper Variants Exported", msg)

        def _on_export_joiners_only(self) -> None:
            p = self._collect_params()
            default_name = build_joiners_filename(p)
            out_file, _ = QFileDialog.getSaveFileName(
                self,
                "Export Split Joiner Links STL",
                str(self._last_export_dir / default_name),
                "STL Files (*.stl)",
            )
            if not out_file:
                return
            if not out_file.lower().endswith(".stl"):
                out_file += ".stl"
            self._last_export_dir = Path(out_file).parent
            try:
                t0 = time.perf_counter()
                jv, jf = generate_joiner_links_batch(p)
                write_binary_stl_fast(out_file, jv, jf, "CosplayDad3D Split Joiner Links")
                dt = time.perf_counter() - t0
                QMessageBox.information(
                    self,
                    "Joiner Links Exported",
                    f"Exported {p.joiner_count} flat-printed {p.ring_sides}-sided split joiner rings in {dt:.2f}s:\n{out_file}",
                )
            except Exception as exc:
                QMessageBox.critical(self, "Export Failed", str(exc))

    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow(initial_params or ChainmailParams())
    win.show()
    return app.exec()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Parametric print-in-place polygonal (8/7/6/5/4-sided) multi-weave chainmail STL generator "
            "with flat Z=0 bottom ring facets, peel-away base plate, and modular Zipper Seam variants."
        )
    )
    parser.add_argument("-o", "--output", type=str, default=None, help="Output .stl file path or AUTO (omit for GUI).")
    parser.add_argument("--gui", action="store_true", help="Launch interactive PySide6 dark-mode GUI.")
    parser.add_argument(
        "--sides",
        type=int,
        choices=[8, 7, 6, 5, 4],
        default=8,
        help="Polygon ring side count: 8, 7, 6, 5, or 4 (always flat-edge-down on Z=0; default: 8).",
    )
    parser.add_argument(
        "--weave",
        choices=list(WEAVE_INFO.keys()),
        default="euro_4in1",
        help="Weave pattern: euro_4in1, euro_6in1, ortho_4in1, or dragon_scale (default: euro_4in1).",
    )
    parser.add_argument("--outer-diameter", type=float, default=14.0, help="Outer width/diameter in mm (default: 14.0).")
    parser.add_argument("--wire-thickness", type=float, default=2.2, help="Wire thickness in mm (default: 2.2).")
    parser.add_argument("--clearance", type=float, default=0.5, help="Minimum 3D clearance in mm (default: 0.5).")
    parser.add_argument("--bottom-flat-cut", type=float, default=0.3, help="Bottom flat cut depth in mm (default: 0.3).")
    parser.add_argument("--sizing-mode", choices=["grid", "bed"], default=None)
    parser.add_argument("--rows", type=int, default=None)
    parser.add_argument("--cols", type=int, default=None)
    parser.add_argument("--bed-preset", choices=list(BED_PRESETS.keys()), default="p-series")
    parser.add_argument("--bed-x", type=float, default=256.0)
    parser.add_argument("--bed-y", type=float, default=256.0)
    parser.add_argument("--bed-margin", type=float, default=4.0)
    parser.add_argument("--edge-mode", choices=["standard", "closed"], default="standard")
    parser.add_argument(
        "--base-plate",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Include 3D-printed peel-away base plate (default: --base-plate; pass --no-base-plate to disable).",
    )
    parser.add_argument("--base-plate-thickness", type=float, default=0.40)
    parser.add_argument("--base-peel-gap", type=float, default=0.20)
    parser.add_argument(
        "--tack-length",
        type=float,
        default=1.60,
        help="Length in mm of each of the 2 breakaway tack dots under every ring's flat bar (default: 1.60).",
    )
    parser.add_argument(
        "--tack-width",
        type=float,
        default=1.00,
        help="Width in mm of each of the 2 breakaway tack dots under every ring's flat bar (default: 1.00).",
    )
    parser.add_argument(
        "--zipper",
        action="store_true",
        help="Enable Zipper Seam mode: forces even rows/cols and outputs all 3 variants (NoZip, 1Side, 2Side L-Tile).",
    )
    parser.add_argument(
        "--zipper-gap",
        type=float,
        default=0.85,
        help="Snap-throat gap width in mm on V-funnel pre-cut zipper rings (default: 0.85; free joiners 0.75).",
    )
    parser.add_argument("--export-joiners", nargs="?", const="AUTO", default=None)
    parser.add_argument("--joiner-count", type=int, default=16)
    parser.add_argument("--joiners-only", action="store_true")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.sizing_mode is not None:
        sizing_mode = args.sizing_mode
    elif args.rows is not None or args.cols is not None:
        sizing_mode = "grid"
    else:
        sizing_mode = "bed"

    params = ChainmailParams(
        ring_sides=args.sides,
        weave_type=args.weave,
        outer_diameter=args.outer_diameter,
        wire_thickness=args.wire_thickness,
        clearance=args.clearance,
        bottom_flat_cut=args.bottom_flat_cut,
        sizing_mode=sizing_mode,
        rows=args.rows if args.rows is not None else 4,
        cols=args.cols if args.cols is not None else 4,
        bed_preset=args.bed_preset,
        bed_x=args.bed_x,
        bed_y=args.bed_y,
        bed_margin=args.bed_margin,
        edge_mode=args.edge_mode,
        include_base_plate=args.base_plate,
        base_plate_thickness=args.base_plate_thickness,
        base_peel_gap=args.base_peel_gap,
        tack_pad_length=args.tack_length,
        tack_pad_width=args.tack_width,
        joiner_count=args.joiner_count,
        enable_zipper=args.zipper,
        zipper_gap=args.zipper_gap,
    )

    if args.gui or args.output is None:
        return launch_gui(params)

    t_start = time.perf_counter()
    if args.joiners_only:
        out_path = build_joiners_filename(params) if args.output.upper() == "AUTO" else args.output
        jv, jf = generate_joiner_links_batch(params)
        write_binary_stl_fast(out_path, jv, jf, "CosplayDad3D Split Joiner Links")
        print(f"[OK] Exported {params.joiner_count} {params.ring_sides}-sided split joiner links -> {out_path} ({time.perf_counter() - t_start:.3f}s)")
        return 0

    if params.enable_zipper:
        uc = solve_unit_cell(params)
        _, eff_r, eff_c = compute_link_placements_with_rc(params, uc)
        if args.output.upper() == "AUTO":
            out_dir = Path.cwd()
            stem = build_sheet_base_stem(params, eff_r, eff_c)
        else:
            out_p = Path(args.output)
            out_dir = out_p.parent
            stem = out_p.stem
        v_files = build_zipper_variant_filenames(stem, params.zipper_gap)
        for v_key, v_fname in v_files.items():
            dst = out_dir / v_fname
            sh = generate_chainmail_sheet(params, uc, zipper_variant=v_key)
            write_binary_stl_fast(dst, sh.vertices, sh.faces)
            print(
                f"[OK] [{v_key}] {sh.link_count} links ({sh.zipper_count} zipper, {sh.rows}x{sh.cols}) -> {dst}"
            )
        if args.export_joiners is not None:
            j_out = (
                out_dir / f"{stem}_spare_joiners_{params.joiner_count}x.stl"
                if args.export_joiners == "AUTO"
                else Path(args.export_joiners)
            )
            jv, jf = generate_joiner_links_batch(params)
            write_binary_stl_fast(j_out, jv, jf, "CosplayDad3D Split Joiner Links")
            print(f"[OK] Spare split joiner links ({params.joiner_count}x) -> {j_out}")
        return 0

    sheet = generate_chainmail_sheet(params, zipper_variant="none")
    out_path = build_sheet_filename(params, sheet.rows, sheet.cols) if args.output.upper() == "AUTO" else args.output
    t_write = write_binary_stl_fast(out_path, sheet.vertices, sheet.faces)
    total_sec = time.perf_counter() - t_start

    print(
        f"[OK] Generated {sheet.link_count} {params.ring_sides}-sided links "
        f"({params.weave_type}, {sheet.rows}x{sheet.cols}, plate={params.include_base_plate}) -> {out_path}"
    )
    print(f"     Sheet Size : {sheet.sheet_extents[0]:.2f} x {sheet.sheet_extents[1]:.2f} x {sheet.sheet_extents[2]:.2f} mm")
    print(f"     Clearance  : {sheet.unit_cell.achieved_clearance:.3f} mm (target >= {params.clearance:.3f} mm)")
    print(f"     Performance: mesh={sheet.build_time_sec:.3f}s + write={t_write:.3f}s = {total_sec:.3f}s total ({len(sheet.faces):,} triangles)")

    if args.export_joiners is not None:
        j_out = (
            Path(out_path).with_name(Path(out_path).stem + "_joiners.stl")
            if args.export_joiners == "AUTO"
            else Path(args.export_joiners)
        )
        jv, jf = generate_joiner_links_batch(params)
        write_binary_stl_fast(j_out, jv, jf, "CosplayDad3D Split Joiner Links")
        print(f"[OK] Companion split joiner links ({params.joiner_count}x) -> {j_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
