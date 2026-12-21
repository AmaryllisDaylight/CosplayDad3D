"""
Programmatic 2D Vector Drawing -> 3D Sculpted Domed/Keeled Filigree (`vector_sculpt.py`)
========================================================================================
Turns fluid 2D cubic Bezier strokes (with tapering width & height profiles) into crisp,
collector-grade 3D ornamental metalwork:
  - True curling Gothic leaf crockets (NOT crude cones!)
  - True pointed Gothic cusped trefoil-arch cathedral bays & pinnacles
  - Splayed tapered Gothic filigree wing scrolls for axe cheeks & crossguards
  - Sweeping Baroque / Elven acanthus flourishes
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import dagger_geometry as dg


def draw_bezier_ribbon_xz(
    p0: Sequence[float],
    p1: Sequence[float],
    p2: Sequence[float],
    p3: Sequence[float],
    w0: float,
    w1: float,
    hy0: float,
    hy1: float,
    y_center: float = 0.0,
    y_bow: float = 0.0,
    n: int = 24,
    profile: str = "gothic_keel",
    bilateral: bool = False,
) -> mf.Manifold:
    """
    Draw a single fluid 2D cubic Bezier ornamental stroke in the `(X, Z)` plane and extrude
    it into a tapering 3D keeled/domed metallic ribbon (optionally arched in `Y` & mirrored ±Y).
    """
    ts = np.linspace(0.0, 1.0, n)
    pts = dg.sample_bezier_3d(
        [float(p0[0]), y_center, float(p0[1])],
        [float(p1[0]), y_center + y_bow, float(p1[1])],
        [float(p2[0]), y_center + y_bow * 0.7, float(p2[1])],
        [float(p3[0]), y_center, float(p3[1])],
        n=n,
    )
    ws = w0 + (w1 - w0) * (ts ** 0.85)
    hys = hy0 + (hy1 - hy0) * (ts ** 0.85)
    m = dg.sweep_3d_sculpted_arm(pts, ws, hys, profile=profile)
    if bilateral and abs(y_center) > 0.01:
        return dg.batch_union([m, dg.mirror_y(m)])
    return m


def draw_gothic_crocket_leaf(
    base_x: float,
    base_z: float,
    height_mm: float = 9.5,
    lean_x: float = 2.6,
    scale_y: float = 1.0,
    mirror_dir: float = 1.0,
) -> mf.Manifold:
    """
    True sculptural Gothic Cathedral Crocket (curling organic trefoil leaf + pointed pinnacle stem),
    deeply rooted (`-2.0 mm` below `base_z`) so unions are 100% watertight with zero pinch vertices!
    Replaces crude geometric cones with authentic Notre-Dame / Weta metalwork silhouette!
    """
    s = float(mirror_dir)
    # Main tapered curling gothic leaf-stem rising out of the cornice rail
    stem = dg.sample_bezier_3d(
        [base_x, 0.0, base_z - 2.2],
        [base_x + s * lean_x * 0.35, 0.0, base_z + height_mm * 0.35],
        [base_x + s * lean_x * 0.95, 0.0, base_z + height_mm * 0.72],
        [base_x + s * lean_x * 0.45, 0.0, base_z + height_mm],
        18,
    )
    m_stem = dg.sweep_3d_sculpted_arm(
        stem,
        np.linspace(2.2, 0.65, 18),
        np.linspace(2.5 * scale_y, 0.70 * scale_y, 18),
        profile="gothic_keel",
    )
    # Curling side bud curling back downward like carved Gothic stone/bronze foliage!
    bud = dg.sample_bezier_3d(
        [base_x + s * lean_x * 0.45, 0.0, base_z + height_mm * 0.42],
        [base_x + s * lean_x * 1.45, 0.0, base_z + height_mm * 0.52],
        [base_x + s * lean_x * 1.65, 0.0, base_z + height_mm * 0.24],
        [base_x + s * lean_x * 1.15, 0.0, base_z + height_mm * 0.14],
        14,
    )
    m_bud = dg.sweep_3d_sculpted_arm(
        bud,
        np.linspace(1.65, 0.75, 14),
        np.linspace(1.8 * scale_y, 0.80 * scale_y, 14),
        profile="gothic_keel",
    )
    return dg.batch_union([m_stem, m_bud])


def draw_gothic_hanging_trefoil_cusp(
    top_x: float,
    top_z: float,
    drop_mm: float = 8.5,
    half_span: float = 4.2,
    half_y: float = 2.6,
) -> mf.Manifold:
    """
    Delicate hanging Gothic cusped trefoil pendant dropping gracefully beneath a crossguard arch!
    Deeply rooted `+2.0 mm` above `top_z` so it fuses solidly into the lower crossguard rail.
    """
    p_l = dg.sample_bezier_3d(
        [top_x - half_span, 0.0, top_z + 2.0],
        [top_x - half_span * 0.85, 0.0, top_z - drop_mm * 0.28],
        [top_x - half_span * 0.30, 0.0, top_z - drop_mm * 0.65],
        [top_x, 0.0, top_z - drop_mm],
        14,
    )
    p_r = dg.sample_bezier_3d(
        [top_x + half_span, 0.0, top_z + 2.0],
        [top_x + half_span * 0.85, 0.0, top_z - drop_mm * 0.28],
        [top_x + half_span * 0.30, 0.0, top_z - drop_mm * 0.65],
        [top_x, 0.0, top_z - drop_mm],
        14,
    )
    tip = dg.revolve_profile_rz([(0.0, -drop_mm - 1.5), (0.6, -drop_mm), (1.7, -drop_mm + 2.5), (1.2, -drop_mm + 5.2), (0.0, -drop_mm + 5.5)], segs=8).translate([top_x, 0.0, top_z])
    return dg.batch_union([
        dg.sweep_3d_sculpted_arm(p_l, np.linspace(1.5, 0.7, 14), np.linspace(half_y, 0.9, 14), profile="gothic_keel"),
        dg.sweep_3d_sculpted_arm(p_r, np.linspace(1.5, 0.7, 14), np.linspace(half_y, 0.9, 14), profile="gothic_keel"),
        tip,
    ])


def draw_splayed_gothic_filigree_wing(
    cx: float,
    cz: float,
    y_face: float,
    reach_x: float,
    reach_z: float,
    dir_x: float = 1.0,
    dir_z: float = 1.0,
    thick_start: float = 4.6,
    bilateral: bool = True,
) -> mf.Manifold:
    """
    Splayed, tapered Gothic filigree metalwork arm (central primary keel + twin curling
    acanthus/trefoil scroll tendrils fanning organically outward across an axe cheek or guard!).
    """
    sx, sz = float(dir_x), float(dir_z)
    # Primary sweeping ogival filigree keel
    m1 = draw_bezier_ribbon_xz(
        (cx, cz),
        (cx + sx * reach_x * 0.38, cz + sz * reach_z * 0.52),
        (cx + sx * reach_x * 0.76, cz + sz * reach_z * 0.88),
        (cx + sx * reach_x, cz + sz * reach_z),
        w0=thick_start, w1=1.1, hy0=thick_start * 0.85, hy1=1.0,
        y_center=y_face, y_bow=math.copysign(1.5, y_face) if y_face != 0 else 0.0,
        n=22, bilateral=bilateral,
    )
    # Outer curling Gothic scroll spur branching gracefully at 45% span!
    m2 = draw_bezier_ribbon_xz(
        (cx + sx * reach_x * 0.35, cz + sz * reach_z * 0.42),
        (cx + sx * reach_x * 0.65, cz + sz * reach_z * 0.34),
        (cx + sx * reach_x * 0.84, cz + sz * reach_z * 0.56),
        (cx + sx * reach_x * 0.68, cz + sz * reach_z * 0.70),
        w0=thick_start * 0.62, w1=0.9, hy0=thick_start * 0.58, hy1=0.85,
        y_center=y_face, y_bow=0.0, n=18, bilateral=bilateral,
    )
    # Inner curling counter-tendril hugging the collar transition
    m3 = draw_bezier_ribbon_xz(
        (cx + sx * reach_x * 0.25, cz + sz * reach_z * 0.32),
        (cx + sx * reach_x * 0.16, cz + sz * reach_z * 0.68),
        (cx + sx * reach_x * 0.38, cz + sz * reach_z * 0.86),
        (cx + sx * reach_x * 0.48, cz + sz * reach_z * 0.74),
        w0=thick_start * 0.55, w1=0.85, hy0=thick_start * 0.52, hy1=0.80,
        y_center=y_face, y_bow=0.0, n=16, bilateral=bilateral,
    )
    return dg.batch_union([m1, m2, m3])
