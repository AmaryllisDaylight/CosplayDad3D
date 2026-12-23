"""
Vectorized Topological Mesh Filters (`cosplaydad.cad.mesh_filters`)
===================================================================
Public, zero-crack, strictly topology-preserving mesh surface filters shared
across relief projection, local 3D sculpt surgery, and volumetric CAD:

  - `compute_vertex_normals`: Area-weighted unit vertex normals.
  - `detect_concave_boolean_junctions`: Masks harsh internal concave boolean
    seams (`> concave_deg`) while leaving crisp convex edges locked.
  - `bilateral_normal_mesh_filter`: SIGGRAPH bilateral face-normal denoising
    (Sun et al. 2007 / Zheng et al. 2011) in vectorized NumPy.
  - `taubin_smooth_masked`: Shrink-free weighted Taubin Laplacian smoothing
    with exact `0.0000 mm` lock where `weight_mask == 0`.
  - `apply_concave_junction_fillet`: Manifold-to-Manifold cast-metal weld
    easing strictly along concave boolean seams.
"""

from __future__ import annotations

import manifold3d as mf
import numpy as np


def compute_vertex_normals(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Compute area-weighted unit vertex normals for an indexed triangle mesh."""
    p0 = verts[faces[:, 0]]
    p1 = verts[faces[:, 1]]
    p2 = verts[faces[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    vn = np.zeros_like(verts, dtype=np.float64)
    np.add.at(vn, faces[:, 0], fn)
    np.add.at(vn, faces[:, 1], fn)
    np.add.at(vn, faces[:, 2], fn)
    lens = np.linalg.norm(vn, axis=1, keepdims=True)
    return (vn / np.maximum(lens, 1e-12)).astype(np.float64)


def detect_concave_boolean_junctions(
    verts: np.ndarray,
    faces: np.ndarray,
    concave_deg: float = 28.0,
) -> np.ndarray:
    """
    Identify vertices lying on harsh concave internal boolean creases (where two joined solids
    meet at an inward angle > `concave_deg`) so targeted cast-metal weld fillets can be applied
    STRICTLY to junctions without touching crisp convex ridges or razor cutting edges.
    """
    p0, p1, p2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
    fn_u = fn / np.maximum(fn_len, 1e-12)
    fc = (p0 + p1 + p2) / 3.0

    n_v = len(verts)
    e0 = np.stack([faces[:, 0], faces[:, 1]], axis=1)
    e1 = np.stack([faces[:, 1], faces[:, 2]], axis=1)
    e2 = np.stack([faces[:, 2], faces[:, 0]], axis=1)
    all_e = np.vstack([e0, e1, e2])
    f_ids = np.concatenate([np.arange(len(faces)), np.arange(len(faces)), np.arange(len(faces))])
    lo = np.minimum(all_e[:, 0], all_e[:, 1]).astype(np.int64)
    hi = np.maximum(all_e[:, 0], all_e[:, 1]).astype(np.int64)
    keys = lo * (n_v + 1) + hi

    order = np.argsort(keys)
    keys_s = keys[order]
    f_s = f_ids[order]
    lo_s = lo[order]
    hi_s = hi[order]

    same = keys_s[:-1] == keys_s[1:]
    idx = np.where(same)[0]
    fa = f_s[idx]
    fb = f_s[idx + 1]

    dots = np.clip(np.sum(fn_u[fa] * fn_u[fb], axis=1), -1.0, 1.0)
    ang_deg = np.degrees(np.arccos(dots))
    vec_ab = fc[fb] - fc[fa]
    is_concave = (np.sum(vec_ab * fn_u[fa], axis=1) > 0.0) & (ang_deg >= concave_deg)

    mask = np.zeros(n_v, dtype=np.float32)
    mask[lo_s[idx[is_concave]]] = 1.0
    mask[hi_s[idx[is_concave]]] = 1.0
    return mask


def bilateral_normal_mesh_filter(
    verts: np.ndarray,
    faces: np.ndarray,
    weight_mask: np.ndarray,
    normal_iters: int = 5,
    vertex_iters: int = 8,
    sigma_s_mm: float = 1.45,
    sigma_n: float = 0.36,
    max_step_mm: float = 0.22,
) -> np.ndarray:
    """
    SIGGRAPH Bilateral Face-Normal Mesh Denoising (Sun et al. 2007 / Zheng et al. 2011)
    in pure vectorized NumPy:
      - Flattens micro-pitting & specular chatter on smooth forged/clay planes
      - Preserves & sharpens crisp architectural ribs, bevels & step corners (`||dn|| > sigma_n`)
      - 100% topologically watertight (vertex positions only, locked edges at exact `0.0000 mm` drift)
    """
    if normal_iters <= 0 or vertex_iters <= 0 or float(weight_mask.max()) <= 1e-4:
        return verts

    v = verts.astype(np.float64, copy=True)
    n_v = len(v)
    n_f = len(faces)
    f0, f1, f2 = faces[:, 0], faces[:, 1], faces[:, 2]

    e_a = np.concatenate([f0, f1, f2])
    e_b = np.concatenate([f1, f2, f0])
    f_ids = np.concatenate([np.arange(n_f), np.arange(n_f), np.arange(n_f)])
    lo = np.minimum(e_a, e_b).astype(np.int64)
    hi = np.maximum(e_a, e_b).astype(np.int64)
    keys = lo * (n_v + 1) + hi
    order = np.argsort(keys)
    keys_s = keys[order]
    f_s = f_ids[order]
    same = keys_s[:-1] == keys_s[1:]
    idx = np.where(same)[0]
    fa = f_s[idx]
    fb = f_s[idx + 1]

    p0, p1, p2 = v[f0], v[f1], v[f2]
    fn_raw = np.cross(p1 - p0, p2 - p0)
    f_area = np.maximum(1e-10, 0.5 * np.linalg.norm(fn_raw, axis=1))
    fn = fn_raw / np.maximum(2.0 * f_area[:, None], 1e-12)
    fc = (p0 + p1 + p2) / 3.0

    dc2 = np.sum((fc[fa] - fc[fb]) ** 2, axis=1)
    ws_edge = np.exp(-dc2 / max(1e-6, 2.0 * sigma_s_mm * sigma_s_mm))
    inv_2sn2 = 1.0 / max(1e-6, 2.0 * sigma_n * sigma_n)

    fn_filt = fn.copy()
    for _ in range(normal_iters):
        dn2 = np.sum((fn_filt[fa] - fn_filt[fb]) ** 2, axis=1)
        wn = np.exp(-dn2 * inv_2sn2)
        w_ab = (ws_edge * wn * f_area[fb])[:, None]
        w_ba = (ws_edge * wn * f_area[fa])[:, None]

        acc = fn_filt * f_area[:, None]
        np.add.at(acc, fa, w_ab * fn_filt[fb])
        np.add.at(acc, fb, w_ba * fn_filt[fa])
        lens = np.linalg.norm(acc, axis=1, keepdims=True)
        fn_filt = acc / np.maximum(lens, 1e-12)

    w_v = np.clip(weight_mask, 0.0, 1.0).astype(np.float64)[:, None]
    v_area_sum = np.zeros(n_v, dtype=np.float64)
    np.add.at(v_area_sum, f0, f_area)
    np.add.at(v_area_sum, f1, f_area)
    np.add.at(v_area_sum, f2, f_area)
    inv_va = (1.0 / np.maximum(v_area_sum, 1e-10))[:, None]

    for _ in range(vertex_iters):
        fc_cur = (v[f0] + v[f1] + v[f2]) / 3.0
        dv = np.zeros_like(v)
        for fi in (f0, f1, f2):
            proj = np.sum((fc_cur - v[fi]) * fn_filt, axis=1, keepdims=True)
            np.add.at(dv, fi, (f_area[:, None] * proj) * fn_filt)
        step = (0.68 * w_v) * (dv * inv_va)
        step_len = np.linalg.norm(step, axis=1, keepdims=True)
        clamp = np.minimum(1.0, max_step_mm / np.maximum(step_len, 1e-12))
        v = v + step * clamp

    return v


def taubin_smooth_masked(
    verts: np.ndarray,
    faces: np.ndarray,
    weight_mask: np.ndarray,
    iters: int = 2,
    lam: float = 0.32,
    mu: float = -0.34,
) -> np.ndarray:
    """
    Shrink-free, strictly topological weighted Taubin Laplacian smoother.
    Vertices with `weight_mask == 0.0` stay locked at exact `0.0000 mm` drift.
    """
    if iters <= 0 or float(weight_mask.max()) <= 1e-4:
        return verts
    v = verts.astype(np.float64, copy=True)
    n_v = len(v)
    i0 = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2]])
    i1 = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0]])
    w = np.clip(weight_mask, 0.0, 1.0).astype(np.float64)[:, None]
    deg = np.zeros(n_v, dtype=np.float64)
    np.add.at(deg, i0, 1.0)
    inv_deg = (1.0 / np.maximum(deg, 1.0))[:, None]

    for _ in range(iters):
        for step in (lam, mu):
            acc = np.zeros_like(v)
            np.add.at(acc, i0, v[i1])
            lap = acc * inv_deg - v
            v = v + (step * w) * lap
    return v


def apply_concave_junction_fillet(
    solid: mf.Manifold,
    concave_deg: float = 28.0,
    taubin_iters: int = 2,
) -> mf.Manifold:
    """
    Smooth ONLY sharp concave boolean seams (e.g., where horn-socket bosses or alveolar fang
    collars meet a cranium) while keeping crisp convex edges 100% locked.
    """
    mesh = solid.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float64, copy=True, order="C")
    f = np.array(mesh.tri_verts, dtype=np.int32, copy=True, order="C")
    mask = detect_concave_boolean_junctions(v, f, concave_deg=concave_deg)
    if float(mask.max()) <= 1e-4:
        return solid
    v_f = taubin_smooth_masked(v, f, mask, iters=taubin_iters, lam=0.35, mu=-0.36)
    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(v_f, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(f, dtype=np.uint32, copy=True, order="C"),
        )
    )
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else solid
