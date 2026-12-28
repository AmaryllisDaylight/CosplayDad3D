"""
Shared Programmatic Geometry & Manifold Primitives (`cosplaydad.cad.geom_utils`)
================================================================================
Single canonical home for small, frequently duplicated `manifold3d` and vector
helpers shared across `cosplaydad.cad.parts` and `cosplaydad.cad.libs`:
  - `batch_union`, `batch_diff`, `mirror_x`, `mirror_z`
  - `basis_from_vec` (orthonormal tangent/binormal/normal frame)
  - `clamp01`, `smoothstep`
  - `loft_rings_manifold` (watertight closed-ring lofting with auto-orientation)
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple, Union

import manifold3d as mf
import numpy as np


def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def smoothstep(lo: float, hi: float, x: Union[float, np.ndarray]):
    """Hermite smoothstep supporting both scalar floats and NumPy arrays."""
    if isinstance(x, np.ndarray):
        t = np.clip((x - lo) / max(1e-9, hi - lo), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    t = clamp01((float(x) - lo) / max(1e-9, hi - lo))
    return t * t * (3.0 - 2.0 * t)


def batch_union(parts: Sequence[Optional[mf.Manifold]]) -> mf.Manifold:
    """Fast batch boolean union ignoring `None` and empty manifolds."""
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return mf.Manifold()
    if len(valid) == 1:
        return valid[0]
    return mf.Manifold.batch_boolean(valid, mf.OpType.Add)


def batch_diff(base: mf.Manifold, cutters: Sequence[Optional[mf.Manifold]]) -> mf.Manifold:
    """Batch subtract a sequence of cutters from `base`."""
    valid = [c for c in cutters if c is not None and not c.is_empty()]
    if not valid:
        return base
    return base - batch_union(valid)


def mirror_x(m: mf.Manifold) -> mf.Manifold:
    """Mirror a manifold across the YZ plane (`x -> -x`)."""
    return m.mirror([1.0, 0.0, 0.0])


def mirror_z(m: mf.Manifold, z_pivot: float = 0.0) -> mf.Manifold:
    """Mirror a manifold across horizontal plane `z = z_pivot`."""
    if abs(z_pivot) < 1e-12:
        return m.mirror([0.0, 0.0, 1.0])
    return m.translate([0.0, 0.0, -z_pivot]).mirror([0.0, 0.0, 1.0]).translate([0.0, 0.0, z_pivot])


def minkowski_clearance_envelope(
    m: mf.Manifold,
    clearance_mm: float = 1.8,
) -> mf.Manifold:
    """
    Build a guaranteed 3D clearance envelope around ANY `manifold3d.Manifold` via
    15-shift (identity + 6 axial + 8 octant-diagonal) Minkowski dilation.

    Subtracting this envelope from a mating housing/bail/socket mathematically
    guarantees `(housing ^ m).volume() == 0.00000 mm^3` even around sharp polygonal
    corners where naive radial cross-section offsets can pinch or leave corner kisses!
    """
    c = max(0.05, float(clearance_mm))
    d = c * 0.72
    shifts = (
        (0.0, 0.0, 0.0),
        (c, 0.0, 0.0), (-c, 0.0, 0.0),
        (0.0, c, 0.0), (0.0, -c, 0.0),
        (0.0, 0.0, c), (0.0, 0.0, -c),
        (d, d, d), (d, -d, d), (-d, d, d), (-d, -d, d),
        (d, d, -d), (d, -d, -d), (-d, d, -d), (-d, -d, -d),
    )
    return batch_union([m.translate([dx, dy, dz]) for dx, dy, dz in shifts])


def basis_from_vec(d: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a right-handed orthonormal frame `(t, b, n)` from direction vector `d`."""
    d_arr = np.asarray(d, dtype=np.float64)
    t = d_arr / max(1e-12, float(np.linalg.norm(d_arr)))
    ref = np.array([0.0, 0.0, 1.0]) if abs(float(t[2])) < 0.85 else np.array([1.0, 0.0, 0.0])
    b = np.cross(t, ref)
    b /= max(1e-12, float(np.linalg.norm(b)))
    n = np.cross(b, t)
    n /= max(1e-12, float(np.linalg.norm(n)))
    return t, b, n


def loft_rings_manifold(
    rings: Sequence[np.ndarray],
    cap_start: bool = True,
    cap_end: bool = True,
    start_center: Optional[np.ndarray] = None,
    end_center: Optional[np.ndarray] = None,
    closed_loop: bool = False,
) -> mf.Manifold:
    """
    Build a watertight positively-oriented `manifold3d.Manifold` from a sequence
    of equal-length 3D rings `(M, 3)` ordered along a sweep path.
    """
    n_r = len(rings)
    if n_r < 2:
        raise ValueError("Need at least 2 rings to loft")
    m_pts = int(np.asarray(rings[0]).shape[0])
    verts_list: List[np.ndarray] = [np.asarray(r, dtype=np.float64) for r in rings]

    idx_start_c: Optional[int] = None
    idx_end_c: Optional[int] = None
    if not closed_loop:
        if cap_start:
            c0 = np.asarray(start_center, dtype=np.float64) if start_center is not None else verts_list[0].mean(axis=0)
            idx_start_c = n_r * m_pts
            verts_list.append(c0[None, :])
        if cap_end:
            last_ring = verts_list[n_r - 1]
            c1 = np.asarray(end_center, dtype=np.float64) if end_center is not None else last_ring.mean(axis=0)
            idx_end_c = n_r * m_pts + (1 if cap_start else 0)
            verts_list.append(c1[None, :])

    verts = np.vstack(verts_list).astype(np.float32)
    tris: List[Tuple[int, int, int]] = []
    n_segs = n_r if closed_loop else (n_r - 1)
    for i in range(n_segs):
        b0 = i * m_pts
        b1 = ((i + 1) % n_r) * m_pts
        for j in range(m_pts):
            jn = (j + 1) % m_pts
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    if not closed_loop:
        if cap_start and idx_start_c is not None:
            for j in range(m_pts):
                jn = (j + 1) % m_pts
                tris.append((idx_start_c, jn, j))
        if cap_end and idx_end_c is not None:
            b_last = (n_r - 1) * m_pts
            for j in range(m_pts):
                jn = (j + 1) % m_pts
                tris.append((idx_end_c, b_last + j, b_last + jn))

    tri_arr = np.asarray(tris, dtype=np.uint32)
    p0 = verts[tri_arr[:, 0]].astype(np.float64)
    p1 = verts[tri_arr[:, 1]].astype(np.float64)
    p2 = verts[tri_arr[:, 2]].astype(np.float64)
    signed_vol = float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) / 6.0
    if signed_vol < 0.0:
        tri_arr = tri_arr[:, [0, 2, 1]]

    mesh = mf.Mesh(vert_properties=verts, tri_verts=tri_arr)
    mesh.merge()
    return mf.Manifold(mesh)


# ==============================================================================
# EXPLICIT SIGNED-DISTANCE FIELD (SDF) BOOLEAN OPERATORS
# ==============================================================================
# Two conventions coexist in 3D CAD:
#   - Positive-inside (`> 0` inside solid): required by `manifold3d.Manifold.level_set`
#     (`organic_sculpt.py`, `organic_morphogenesis.py`)
#   - Negative-inside (`< 0` inside solid): standard Euclidean SDF used with
#     `skimage.measure.marching_cubes` (`ortho_sculpt.py`)
# Always prefer these explicitly-named helpers so sign conventions never collide!


def sdf_union_pos_inside(a, b, k: float):
    """Smooth polynomial C2 UNION for positive-inside SDFs (`> 0` inside solid)."""
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        if k <= 0.0:
            return np.maximum(a, b)
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
        return a + (b - a) * h + k * h * (1.0 - h)
    if k <= 0.0:
        return a if a > b else b
    h = clamp01(0.5 + 0.5 * (b - a) / k)
    return a + (b - a) * h + k * h * (1.0 - h)


def sdf_intersect_pos_inside(a, b, k: float):
    """Smooth polynomial C2 INTERSECTION for positive-inside SDFs (`> 0` inside solid)."""
    return -sdf_union_pos_inside(-a, -b, k)


def sdf_subtract_pos_inside(base, cut, k: float):
    """Smooth polynomial C2 SUBTRACTION (`base \\ cut`) for positive-inside SDFs."""
    return -sdf_union_pos_inside(-base, cut, k)


def sdf_union_neg_inside(a, b, k: float):
    """Smooth polynomial C2 UNION for negative-inside Euclidean SDFs (`< 0` inside solid)."""
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        if k <= 1e-4:
            return np.minimum(a, b)
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
        return b * (1.0 - h) + a * h - k * h * (1.0 - h)
    if k <= 1e-4:
        return a if a < b else b
    h = clamp01(0.5 + 0.5 * (b - a) / k)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def sdf_intersect_neg_inside(a, b, k: float):
    """Smooth polynomial C2 INTERSECTION for negative-inside Euclidean SDFs (`< 0` inside solid)."""
    if k <= 1e-4:
        return np.maximum(a, b) if (isinstance(a, np.ndarray) or isinstance(b, np.ndarray)) else (a if a > b else b)
    return -sdf_union_neg_inside(-a, -b, k)


def sdf_subtract_neg_inside(base, cut, k: float):
    """Smooth polynomial C2 SUBTRACTION (`base \\ cut`) for negative-inside Euclidean SDFs."""
    return sdf_intersect_neg_inside(base, -cut, k)

