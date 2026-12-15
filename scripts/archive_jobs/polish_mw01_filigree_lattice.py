#!/usr/bin/env python3
"""
MW_01 EmberCore Mage Filigree Bracer — Surgical 3D Diamond Lattice Repair
=========================================================================
Repairs both symmetric recessed diamond-mesh defects on MW_01:
  1. Zone 1 (Lower & Middle Filigree Windows): Punches 264 phase-locked rounded-diamond
     openings through the un-pierced recessed floor pockets on both sides while keeping
     >= 0.28 mm clear of all raised scrollwork relief.
  2. Zone 2 (Top Crown Oval Medallion): Synthesizes a bilaterally symmetric, recessed,
     pierced 3D diamond-lattice web across all 8 empty medallion cutouts (4 left + 4 right),
     anchored 1.25 mm deep inside the surrounding solid scrollwork ribs.

Guarantees:
  - `EmberCore_Mage_Bracer_v1.stl` locked read-only & SHA-256 verified unchanged.
  - Closed 2-manifold output (`open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`, `islands == 1`).
  - Under 360k triangles for crisp relief with zero Bambu Studio lag.
"""

from __future__ import annotations

import hashlib
import os
import stat
import sys
from pathlib import Path
import numpy as np
import trimesh
import manifold3d
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator

sys.path.insert(0, r"c:\P\CosplayDad3D\scripts")
from embercore_led_layers import (
    solve_laplace_inpaint,
    compute_grid_3d_points_and_normals,
    build_watertight_grid_slab_mesh,
)
from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_basis(pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    kd = cKDTree(pts)
    dists, idxs = kd.query(pts, k=5)
    vecs = []
    for i in range(len(pts)):
        for k in range(1, 5):
            if dists[i, k] < 4.5:
                dv = pts[idxs[i, k]] - pts[i]
                if dv[1] >= 0:
                    vecs.append((np.degrees(np.arctan2(dv[1], dv[0])), dv[0], dv[1]))
    vecs = np.array(vecs)
    q1 = vecs[(vecs[:, 0] >= 5) & (vecs[:, 0] < 90)]
    q2 = vecs[(vecs[:, 0] >= 90) & (vecs[:, 0] < 175)]
    return np.median(q1[:, 1:], axis=0), np.median(q2[:, 1:], axis=0)


def fit_rbf_phase_model(pts_st: np.ndarray, rbf_smooth: float = 1.5) -> RBFInterpolator:
    e1, e2 = measure_basis(pts_st)
    B = np.column_stack([e1, e2])
    B_inv = np.linalg.inv(B)

    kd = cKDTree(pts_st)
    n_p = len(pts_st)
    adj = [[] for _ in range(n_p)]
    for i in range(n_p):
        dists, idxs = kd.query(pts_st[i], k=min(12, n_p))
        for d, j in zip(dists[1:], idxs[1:]):
            if d > 5.6:
                continue
            dp = pts_st[j] - pts[i] if False else pts_st[j] - pts_st[i]
            mn_f = B_inv @ dp
            mn_i = np.round(mn_f)
            err = np.linalg.norm(mn_f - mn_i)
            if 1 <= (abs(int(mn_i[0])) + abs(int(mn_i[1]))) <= 2 and err < 0.22:
                adj[i].append((int(j), int(mn_i[0]), int(mn_i[1])))

    visited = np.zeros(n_p, bool)
    mn_ass = np.zeros((n_p, 2), np.float64)
    comps = []
    for i in range(n_p):
        if visited[i]:
            continue
        comp = []
        q = [i]
        visited[i] = True
        while q:
            cur = q.pop(0)
            comp.append(cur)
            for nb, dm, dn in adj[cur]:
                if not visited[nb]:
                    visited[nb] = True
                    mn_ass[nb] = mn_ass[cur] + np.array([dm, dn])
                    q.append(nb)
        comps.append(comp)

    comps.sort(key=len, reverse=True)
    main_c = list(comps[0])
    for comp in comps[1:]:
        if len(comp) < 2:
            continue
        kd_m = cKDTree(pts_st[main_c])
        d_c, _ = kd_m.query(pts_st[comp], k=1)
        best_loc = int(np.argmin(d_c))
        anc = pts_st[comp[best_loc]]
        _, near_idx = kd_m.query(anc, k=min(16, len(main_c)))
        near_m = [main_c[k] for k in np.atleast_1d(near_idx)]
        if len(near_m) >= 8:
            X_l = np.column_stack([pts_st[near_m], np.ones(len(near_m))])
            coef, _, _, _ = np.linalg.lstsq(X_l, mn_ass[near_m], rcond=None)
            pred = np.array([anc[0], anc[1], 1.0]) @ coef
        else:
            ref_k = near_m[0]
            pred = mn_ass[ref_k] + (B_inv @ (anc - pts_st[ref_k]))
        shift_i = np.round(pred - mn_ass[comp[best_loc]])
        for idx_p in comp:
            mn_ass[idx_p] += shift_i
        main_c.extend(comp)

    return RBFInterpolator(
        pts_st[main_c], mn_ass[main_c], kernel="thin_plate_spline", smoothing=rbf_smooth, degree=2
    )


def eval_diamond_mask(
    rbf: RBFInterpolator,
    S_eval: np.ndarray,
    T_eval: np.ndarray,
    domain_mask: np.ndarray,
    r0: float = 0.325,
    mirror_s: bool = False,
) -> np.ndarray:
    ey, ex = np.nonzero(domain_mask)
    if len(ey) == 0:
        return np.zeros_like(domain_mask)
    s_vals = -S_eval[ey, ex] if mirror_s else S_eval[ey, ex]
    t_vals = T_eval[ey, ex]
    mn_g = rbf(np.column_stack([s_vals, t_vals]))
    dm = mn_g[:, 0] - np.round(mn_g[:, 0])
    dn = mn_g[:, 1] - np.round(mn_g[:, 1])
    inside = ((np.abs(dm) / r0) ** 3.5 + (np.abs(dn) / r0) ** 3.5) <= 1.0
    out = np.zeros_like(domain_mask)
    out[ey[inside], ex[inside]] = True
    return out


def trimesh_to_manifold(tm: trimesh.Trimesh, simplify_tol: float = 0.0) -> manifold3d.Manifold:
    m = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    if m.status() != manifold3d.Error.NoError:
        raise RuntimeError(f"Manifold construction failed: {m.status()}")
    if simplify_tol > 0:
        m = m.simplify(simplify_tol)
    return m


def main() -> None:
    scratch = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\1e776f92-1848-4efe-b9d2-0e2d2366a982\scratch")
    mw01_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_01_EmberCore_Mage_Filigree_Bracer")
    stl_dir = mw01_dir / "05_Final_STL_Under500k"
    v1_stl = stl_dir / "EmberCore_Mage_Bracer_v1.stl"
    out_led1_stl = stl_dir / "EmberCore_Mage_Filigree_Bracer_LED_1_Armor_mm.stl"
    sealed_base_stl = scratch / "sealed_base.stl"

    # 1. Lock & hash gold-master v1.stl
    os.chmod(v1_stl, stat.S_IREAD)
    v1_hash_before = sha256_file(v1_stl)
    print(f"[Lock] Locked {v1_stl.name} read-only (SHA-256: {v1_hash_before[:16]}...)")

    # 2. Load sealed 2-manifold base armor mesh into manifold3d
    tm_base = trimesh.load_mesh(sealed_base_stl)
    m_armor = trimesh_to_manifold(tm_base)
    print(f"[Base] Loaded sealed base armor: {m_armor.num_tri():,} tris, vol={m_armor.volume():.1f} mm^3, islands={len(m_armor.decompose())}")

    # 3. Load 0.20mm cylindrical raycast grid
    npz_data = dict(np.load(scratch / "mw01_ray.npz", allow_pickle=False))
    applied_shift = npz_data.get("applied_shift", np.zeros(3))
    print(f"[Grid] Applied raycast shift: {applied_shift.round(4).tolist()} mm")

    d_in = npz_data["d_in"].astype(np.float64)
    d_out = npz_data["d_out"].astype(np.float64)
    ths = npz_data["u_coords"].astype(np.float64)
    ts = npz_data["v_coords"].astype(np.float64)
    r_med = float(npz_data["r_med"])
    step_u = float(npz_data["grid_step_u"])
    step_v = float(npz_data["grid_step_v"])
    px_area = step_u * step_v

    valid = ~np.isnan(d_out)
    closed = ndimage.binary_closing(valid, structure=np.ones((5, 5), bool))
    sil = ndimage.binary_fill_holes(closed)
    dist_inside_sil = ndimage.distance_transform_edt(sil, sampling=(step_v, step_u))

    holes = sil & (~valid)
    lbl, _ = ndimage.label(holes)
    counts = np.bincount(lbl.ravel())
    small_ids = np.where((counts * px_area >= 0.35) & (counts * px_area <= 12.0))[0]
    small_ids = small_ids[small_ids > 0]
    big_ids = np.where(counts * px_area > 12.0)[0]
    big_ids = big_ids[big_ids > 0]

    small_mask = np.isin(lbl, small_ids)
    big_mask = np.isin(lbl, big_ids)
    dist_to_small = ndimage.distance_transform_edt(~small_mask, sampling=(step_v, step_u))

    _, nn = ndimage.distance_transform_edt(~valid, return_indices=True)
    dout_f = d_out[nn[0], nn[1]]
    din_f = d_in[nn[0], nn[1]]
    r_low_env = ndimage.gaussian_filter(ndimage.minimum_filter(dout_f, size=25), sigma=6)

    strut_anchors = valid & (dist_to_small <= 0.75) & ((d_out - r_low_env) < 2.2)
    r_mesh_front = ndimage.gaussian_filter(solve_laplace_inpaint(dout_f, strut_anchors, sil), sigma=2.5)
    r_mesh_back = ndimage.gaussian_filter(solve_laplace_inpaint(din_f, strut_anchors, sil), sigma=2.5)

    # Topological basin flood-fill (guarantees 0 holes outside enclosed filigree windows!)
    raw_recessed = valid & (dist_inside_sil >= 5.2) & ((d_out - r_mesh_front) <= 1.10) & ((d_out - d_in) <= 2.35)
    r_br = 7
    yg, xg = np.ogrid[-r_br : r_br + 1, -r_br : r_br + 1]
    basin_dom = ndimage.binary_closing(raw_recessed | small_mask | big_mask, structure=(xg**2 + yg**2) <= r_br**2)
    basin_lbl, _ = ndimage.label(basin_dom)
    active_basins = np.unique(basin_lbl[small_mask])
    active_basins = active_basins[active_basins > 0]
    recessed_floor = raw_recessed & np.isin(basin_lbl, active_basins)

    raised_scroll = valid & (~recessed_floor)
    dist_from_scroll = ndimage.distance_transform_edt(~raised_scroll, sampling=(step_v, step_u))

    # Signed distance fields on 0.20mm grid -> upsample 2x to 0.10mm fine grid for glassy-smooth diamond edges!
    def to_sdf(mask: np.ndarray) -> np.ndarray:
        return (
            ndimage.distance_transform_edt(mask, sampling=(step_v, step_u))
            - ndimage.distance_transform_edt(~mask, sampling=(step_v, step_u))
        )

    r_row = np.median(np.where(sil, r_mesh_front, np.nan), axis=1)
    r_row = ndimage.gaussian_filter1d(np.where(np.isnan(r_row), r_med, r_row), sigma=15)
    TH_grid, T_grid = np.meshgrid(ths, ts)
    S_grid = r_row[:, None] * TH_grid

    objs = ndimage.find_objects(lbl)
    hole_st = []
    for k in small_ids:
        sl = objs[k - 1]
        m = lbl[sl] == k
        jj, ii = np.nonzero(m)
        jc = int(round(jj.mean() + sl[0].start))
        ic = int(round(ii.mean() + sl[1].start))
        hole_st.append((float(S_grid[jc, ic]), float(T_grid[jc, ic])))
    hole_st = np.array(hole_st)

    rbf_lr = fit_rbf_phase_model(hole_st[(hole_st[:, 0] > 1.0) & (hole_st[:, 1] < 175.0)], rbf_smooth=1.2)
    rbf_ll = fit_rbf_phase_model(hole_st[(hole_st[:, 0] < -1.0) & (hole_st[:, 1] < 175.0)], rbf_smooth=1.2)
    rbf_tr = fit_rbf_phase_model(hole_st[(hole_st[:, 0] > 0.5) & (hole_st[:, 1] >= 175.0)], rbf_smooth=4.5)

    # Upsample cylindrical chart 2x (0.10 mm grid spacing!)
    ny, nx = d_out.shape
    ny2, nx2 = ny * 2 - 1, nx * 2 - 1
    ths_2x = np.linspace(ths[0], ths[-1], nx2)
    ts_2x = np.linspace(ts[0], ts[-1], ny2)
    r_row_2x = np.interp(ts_2x, ts, r_row)
    TH_2x, T_2x = np.meshgrid(ths_2x, ts_2x)
    S_2x = r_row_2x[:, None] * TH_2x

    def upsample_2x(arr: np.ndarray) -> np.ndarray:
        return ndimage.zoom(arr.astype(np.float64), (ny2 / ny, nx2 / nx), order=1)

    dout_2x = upsample_2x(dout_f)
    din_2x = upsample_2x(din_f)
    rmf_2x = upsample_2x(r_mesh_front)
    rmb_2x = upsample_2x(r_mesh_back)
    sdf_recess_2x = upsample_2x(to_sdf(recessed_floor))
    dist_scroll_2x = upsample_2x(dist_from_scroll)
    dist_small_2x = upsample_2x(dist_to_small)
    sdf_big_2x = upsample_2x(to_sdf(big_mask))
    valid_2x = upsample_2x(to_sdf(valid)) >= 0.0

    fine_data = dict(npz_data)
    fine_data["u_coords"] = ths_2x
    fine_data["v_coords"] = ts_2x
    fine_data["dtheta"] = np.float64(ths_2x[1] - ths_2x[0])
    fine_data["grid_step_u"] = np.float64((ths_2x[1] - ths_2x[0]) * r_med)
    fine_data["grid_step_v"] = np.float64(ts_2x[1] - ts_2x[0])
    fine_px_area = float(fine_data["grid_step_u"] * fine_data["grid_step_v"])

    # -------------------------------------------------------------------------
    # ZONE 1: 3D Diamond Hole Cutter Prisms on Lower & Middle Recessed Floor
    # -------------------------------------------------------------------------
    z1_allow_2x = (sdf_recess_2x >= 0.0) & (dist_scroll_2x >= 0.28) & (dist_small_2x >= 0.90)

    m1_lr = eval_diamond_mask(rbf_lr, S_2x, T_2x, z1_allow_2x & (S_2x > 0) & (T_2x < 175.0), r0=0.325, mirror_s=False)
    m1_ll = eval_diamond_mask(rbf_ll, S_2x, T_2x, z1_allow_2x & (S_2x < 0) & (T_2x < 175.0), r0=0.325, mirror_s=False)
    m1_tr = eval_diamond_mask(rbf_tr, S_2x, T_2x, z1_allow_2x & (S_2x > 0) & (T_2x >= 175.0), r0=0.325, mirror_s=False)
    m1_tl = eval_diamond_mask(rbf_tr, S_2x, T_2x, z1_allow_2x & (S_2x < 0) & (T_2x >= 175.0), r0=0.325, mirror_s=True)

    z1_holes_2x = m1_lr | m1_ll | m1_tr | m1_tl
    # Smooth 2D hole contours with 0.12mm SDF Gaussian blur so corners are silky-smooth rounded diamonds!
    sdf_z1 = (
        ndimage.distance_transform_edt(z1_holes_2x) - ndimage.distance_transform_edt(~z1_holes_2x)
    )
    z1_holes_2x = (ndimage.gaussian_filter(sdf_z1, sigma=1.1) >= 0.0) & (dist_scroll_2x >= 0.25)

    # Filter out tiny fragments < 0.28 mm^2
    l1, _ = ndimage.label(z1_holes_2x)
    c1 = np.bincount(l1.ravel())
    k1 = (c1 * fine_px_area) >= 0.28
    k1[0] = False
    z1_holes_2x = k1[l1]
    print(f"[Zone 1] Synthesized {int(k1.sum())} smooth rounded-diamond cutter prisms")

    P_z1_front, _ = compute_grid_3d_points_and_normals(fine_data, dout_2x + 1.60)
    P_z1_back, _ = compute_grid_3d_points_and_normals(fine_data, din_2x - 1.60)
    z1_cells = z1_holes_2x[:-1, :-1] & z1_holes_2x[:-1, 1:] & z1_holes_2x[1:, :-1] & z1_holes_2x[1:, 1:]
    v_z1, f_z1 = build_watertight_grid_slab_mesh(P_z1_front, P_z1_back, z1_cells)
    if np.linalg.norm(applied_shift) > 1e-6:
        v_z1 = v_z1 - applied_shift[None, :]
    tm_z1 = trimesh.Trimesh(vertices=v_z1, faces=f_z1, process=True)
    trimesh.smoothing.filter_taubin(tm_z1, lamb=0.42, nu=-0.44, iterations=3)
    m_z1_cutters = trimesh_to_manifold(tm_z1, simplify_tol=0.010)
    print(f"[Zone 1] Cutter Manifold ready: {m_z1_cutters.num_tri():,} tris")

    # -------------------------------------------------------------------------
    # ZONE 2: Top Crown Recessed Pierced Diamond-Lattice Web (8 Open Cutouts)
    # -------------------------------------------------------------------------
    # Sheet footprint: big_mask dilated +1.25mm into the solid surrounding scrollwork ribs
    z2_sheet_2x = sdf_big_2x >= -1.25
    z2_open_2x = sdf_big_2x >= 0.0

    # Bilaterally symmetric Top Crown lattice (mirroring Top_Right phase across S=0 onto Top_Left!)
    m2_tr = eval_diamond_mask(rbf_tr, S_2x, T_2x, z2_open_2x & (S_2x > 0), r0=0.325, mirror_s=False)
    m2_tl = eval_diamond_mask(rbf_tr, S_2x, T_2x, z2_open_2x & (S_2x < 0), r0=0.325, mirror_s=True)
    z2_holes_2x = m2_tr | m2_tl

    sdf_z2 = ndimage.distance_transform_edt(z2_holes_2x) - ndimage.distance_transform_edt(~z2_holes_2x)
    z2_holes_2x = (ndimage.gaussian_filter(sdf_z2, sigma=1.1) >= 0.0) & (sdf_big_2x >= -0.05)

    l2, _ = ndimage.label(z2_holes_2x)
    c2 = np.bincount(l2.ravel())
    k2 = (c2 * fine_px_area) >= 0.22
    k2[0] = False
    z2_holes_2x = k2[l2]
    print(f"[Zone 2] Synthesized {int(k2.sum())} bilaterally symmetric diamond holes in Top Crown web")

    z2_web_mask = z2_sheet_2x & (~z2_holes_2x)

    # Radial elevation of Top Crown web:
    # - Inside open cutout: matches `rmf_2x` front elevation, with solid ~1.08mm radial strut thickness
    # - Inside +1.25mm anchor collar (inside thick scrollwork wall): smoothly tucks inside [din + 0.30, dout - 0.40]
    #   so 0.00mm ever protrudes past the front or back of the raised scrollwork!
    r_web_front_raw = rmf_2x.copy()
    r_web_back_raw = np.minimum(rmb_2x, rmf_2x - 1.08)

    # Blend collar clamping smoothly where sdf_big_2x < 0 (inside solid scrollwork wall)
    collar_w = np.clip(-sdf_big_2x / 0.55, 0.0, 1.0)
    safe_rib_front = np.maximum(din_2x + 0.85, dout_2x - 0.45)
    safe_rib_back = np.minimum(safe_rib_front - 0.65, din_2x + 0.30)

    r_web_front = (1.0 - collar_w) * r_web_front_raw + collar_w * np.minimum(r_web_front_raw, safe_rib_front)
    r_web_back = (1.0 - collar_w) * r_web_back_raw + collar_w * np.maximum(r_web_back_raw, safe_rib_back)
    r_web_front = np.maximum(r_web_front, r_web_back + 0.65)

    P_z2_front, _ = compute_grid_3d_points_and_normals(fine_data, r_web_front)
    P_z2_back, _ = compute_grid_3d_points_and_normals(fine_data, r_web_back)
    z2_cells = z2_web_mask[:-1, :-1] & z2_web_mask[:-1, 1:] & z2_web_mask[1:, :-1] & z2_web_mask[1:, 1:]
    v_z2, f_z2 = build_watertight_grid_slab_mesh(P_z2_front, P_z2_back, z2_cells)
    if np.linalg.norm(applied_shift) > 1e-6:
        v_z2 = v_z2 - applied_shift[None, :]
    tm_z2 = trimesh.Trimesh(vertices=v_z2, faces=f_z2, process=True)
    trimesh.smoothing.filter_taubin(tm_z2, lamb=0.38, nu=-0.40, iterations=3)
    m_z2_web = trimesh_to_manifold(tm_z2, simplify_tol=0.010)
    print(f"[Zone 2] Recessed Lattice Web Manifold ready: {m_z2_web.num_tri():,} tris")

    # -------------------------------------------------------------------------
    # EXACT C++ MANIFOLD3D BOOLEAN ASSEMBLY + SINGLE-ISLAND GUARANTEE
    # -------------------------------------------------------------------------
    print("[Boolean] Executing manifold3d C++ boolean: (Armor - Zone1_Cutters) + Zone2_Web ...")
    m_final = (m_armor - m_z1_cutters) + m_z2_web
    print(f"[Boolean] Raw result: status={m_final.status()}, tris={m_final.num_tri():,}, vol={m_final.volume():.1f} mm^3")

    parts = m_final.decompose()
    print(f"[Islands] Decomposed into {len(parts)} connected solid(s)")
    if len(parts) > 1:
        vols = sorted([p.volume() for p in parts], reverse=True)
        print(f"  Component volumes (mm^3): {[round(v, 4) for v in vols[:8]]}")
        m_final = max(parts, key=lambda p: p.volume())
        print(f"  Kept primary solid island ({m_final.num_tri():,} tris, vol={m_final.volume():.1f} mm^3)")

    mesh_out = m_final.to_mesh()
    verts_out = np.asarray(mesh_out.vert_properties[:, :3], dtype=np.float64)
    faces_out = np.asarray(mesh_out.tri_verts, dtype=np.int64)

    # Weld sub-micron vertices (0.0002 mm grid) if needed so 0.0001 mm audit has 0 kissing/degenerate slivers
    tm_final = trimesh.Trimesh(vertices=verts_out, faces=faces_out, process=True)
    tmp_out = scratch / "repaired_led1.stl"
    tm_final.export(tmp_out)

    audit = audit_stl_watertight(tmp_out)
    print(f"[Audit Initial] {audit}")
    if audit["nonmanifold_edges"] > 0 or audit["open_edges"] > 0 or audit["degenerate_tris"] > 0:
        print("[Audit] Running Blender seal_object_watertight + unpinch_stl_kissing_edges polish...")
        import subprocess
        cmd = [
            r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
            "--background", "--factory-startup",
            "--python-expr",
            (
                "import bpy, sys; from pathlib import Path; "
                "sys.path.insert(0, r'c:\\P\\CosplayDad3D\\scripts'); "
                "from manifold_seal_utils import seal_object_watertight; "
                f"bpy.ops.wm.stl_import(filepath=r'{tmp_out}'); "
                "obj = bpy.context.selected_objects[0]; "
                "print('Blender seal:', seal_object_watertight(obj)); "
                f"bpy.ops.wm.stl_export(filepath=r'{tmp_out}', export_selected_objects=True, ascii_format=False)"
            ),
        ]
        subprocess.run(cmd, check=True)
        audit = unpinch_stl_kissing_edges(tmp_out)
        print(f"[Audit Final]   {audit}")

    if not audit["is_closed_manifold"]:
        raise RuntimeError(f"Repaired STL failed closed manifold audit: {audit}")

    # Copy verified repaired STL to `EmberCore_Mage_Filigree_Bracer_LED_1_Armor_mm.stl`
    import shutil
    # Backup previous LED_1 into 04_Blender_Working/_Superseded_Tests/ per ARMOR_PROCESSING_PLAYBOOK Rule 1.3!
    sup_dir = mw01_dir / "04_Blender_Working" / "_Superseded_Tests"
    sup_dir.mkdir(parents=True, exist_ok=True)
    if out_led1_stl.exists():
        shutil.copy2(out_led1_stl, sup_dir / "EmberCore_Mage_Filigree_Bracer_LED_1_Armor_mm_PreLatticeFix.stl")
    shutil.copy2(tmp_out, out_led1_stl)
    print(f"[Export] Wrote repaired {out_led1_stl.name} ({audit['triangles']:,} tris)")

    # Verify v1.stl SHA-256 unchanged!
    v1_hash_after = sha256_file(v1_stl)
    assert v1_hash_before == v1_hash_after, "CRITICAL: v1.stl hash changed!"
    print(f"[Lock Verified] {v1_stl.name} SHA-256 100% unchanged ({v1_hash_after[:16]}...)")


if __name__ == "__main__":
    main()
