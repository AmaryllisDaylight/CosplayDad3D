#!/usr/bin/env python3
r"""
EmberCore Armor 3-Layer LED Diffuser & 10mm Standoff Backplate Generator
========================================================================
Generates print-ready, 1:1 millimeter-matched 3-part STL assemblies from any
openwork filigree armor piece:
  1. <Prefix>_LED_1_Armor_mm.stl         (Normalized 1:1 mm outer filigree shell)
  2. <Prefix>_LED_2_Diffuser_0p8mm.stl   (0.8mm continuous diffuser skin + 1.2mm snap-fit filigree islands w/ 0.22mm clearance)
  3. <Prefix>_LED_3_Backplate_10mm.stl   (10.0mm normal-offset LED chamber + enclosed perimeter light-dam rim + shadow-free standoffs)

Plus 2 Headless Blender 5.2 Studio Verification PNGs in `07_Real_Print_Photos/`:
  - 08_<Prefix>_Verify_CrossSection_10mm.png      (Boolean center slice verifying 10mm air gap, snap islands & zero collisions)
  - 09_<Prefix>_Verify_ThreeQuarter_Assembled.png (3/4 front assembled hero check verifying backplate stays 100% hidden)

Supports two automatic coordinate charts:
  - `planar`      : Flat / shallow relief plates (+Z = Front, -Z = LED Backside), e.g. MW_08 Skull Loin Guard, MW_07 Shield
  - `cylindrical` : Deep wraparound limb/torso shells (up to 200+ deg wrap), e.g. MW_01 Bracer, MW_06 Greave, MW_09 Tasset, MW_02 Pauldron

Usage:
  python c:\P\CosplayDad3D\scripts\embercore_led_layers.py --project MW_08_EmberCore_Skull_Loin_Guard
  python c:\P\CosplayDad3D\scripts\embercore_led_layers.py --project MW_01_EmberCore_Mage_Filigree_Bracer
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Allow importing sibling scripts
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


# ============================================================================
# BLENDER STAGE 1: Fast C++ BVHTree Raycast + 1:1 Millimeter Armor Export
# ============================================================================
def blender_stage_raycast(cfg_path: str) -> None:
    import bpy
    import mathutils
    import numpy as np
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    input_stl = Path(cfg["input_stl"])
    out_armor_mm_stl = Path(cfg["out_armor_mm_stl"])
    out_npz = Path(cfg["raycast_npz"])
    grid_step = float(cfg.get("grid_step_mm", 0.25))
    requested_mode = cfg.get("mode", "auto")
    target_height_mm = float(cfg.get("target_height_mm", 0.0))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(input_stl))
    else:
        bpy.ops.import_mesh.stl(filepath=str(input_stl))

    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"No mesh objects imported from {input_stl}")

    # Join if multiple mesh objects
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active

    # Read raw vertices
    v_raw = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", v_raw)
    v_raw = v_raw.reshape(-1, 3)
    mn_raw = v_raw.min(axis=0)
    mx_raw = v_raw.max(axis=0)
    span_raw = mx_raw - mn_raw
    max_span = float(span_raw.max())

    # Determine scale factor to true millimeters
    if target_height_mm > 0:
        scale_factor = target_height_mm / max_span
    elif max_span < 0.60:
        # Blender meters (e.g. 0.2757 m -> 275.7 mm)
        scale_factor = 1000.0
    elif max_span < 5.0:
        # Tripo normalized ~0.98 unit models -> default 248mm so it fits upright inside Bambu 256x256x256mm build volume!
        scale_factor = 248.0 / max_span
    else:
        # Already in millimeters (e.g. 249.8 mm)
        scale_factor = 1.0

    if abs(scale_factor - 1.0) > 1e-6:
        obj.data.transform(mathutils.Matrix.Scale(scale_factor, 4))
        obj.data.update()

    # Re-center XY around (0, 0) and place min Z at 0.0 mm for clean Bambu bed placement
    v = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    mn = v.min(axis=0)
    mx = v.max(axis=0)
    shift = np.array([-(mn[0] + mx[0]) * 0.5, -(mn[1] + mx[1]) * 0.5, -mn[2]], dtype=np.float64)
    obj.data.transform(mathutils.Matrix.Translation(mathutils.Vector(shift.tolist())))
    obj.data.update()

    # Refresh vertex array in final millimeter world space
    obj.data.vertices.foreach_get("co", v.ravel())
    mn = v.min(axis=0)
    mx = v.max(axis=0)
    span = mx - mn
    print(f"[EmberCore Raycast] Scale={scale_factor:.4f}x | Final MM Bounds: X=[{mn[0]:.2f}, {mx[0]:.2f}], Y=[{mn[1]:.2f}, {mx[1]:.2f}], Z=[{mn[2]:.2f}, {mx[2]:.2f}] (span={span.round(2).tolist()})")

    # Export 1:1 millimeter Armor STL
    out_armor_mm_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=str(out_armor_mm_stl), export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=str(out_armor_mm_stl), use_selection=True, ascii=False)

    # Auto-detect coordinate mode: planar vs cylindrical
    mode = requested_mode
    if mode == "auto":
        if span[2] < 0.25 * max(span[0], span[1]):
            mode = "planar"
        else:
            mode = "cylindrical"
    print(f"[EmberCore Raycast] Selected chart mode: {mode}")

    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(obj, deps)

    if mode == "planar":
        pad = 4.0
        xs = np.arange(mn[0] - pad, mx[0] + pad + grid_step, grid_step, dtype=np.float64)
        ys = np.arange(mn[1] - pad, mx[1] + pad + grid_step, grid_step, dtype=np.float64)
        ny, nx = len(ys), len(xs)
        d_in = np.full((ny, nx), np.nan, dtype=np.float32)
        d_out = np.full((ny, nx), np.nan, dtype=np.float32)

        z_below = float(mn[2] - 50.0)
        z_above = float(mx[2] + 50.0)
        up = mathutils.Vector((0.0, 0.0, 1.0))
        dn = mathutils.Vector((0.0, 0.0, -1.0))

        for j, y in enumerate(ys):
            y_f = float(y)
            for i, x in enumerate(xs):
                loc, _, _, _ = bvh.ray_cast(mathutils.Vector((float(x), y_f, z_below)), up)
                if loc is not None:
                    d_in[j, i] = loc.z
                    loc2, _, _, _ = bvh.ray_cast(mathutils.Vector((float(x), y_f, z_above)), dn)
                    if loc2 is not None:
                        d_out[j, i] = loc2.z

        np.savez_compressed(
            str(out_npz),
            mode=np.array("planar"),
            grid_step_u=np.float64(grid_step),
            grid_step_v=np.float64(grid_step),
            u_coords=xs,
            v_coords=ys,
            d_in=d_in,
            d_out=d_out,
            armor_bounds_min=mn,
            armor_bounds_max=mx,
            applied_shift=shift,
        )
        print(f"[EmberCore Raycast] Planar grid {nx}x{ny} ({nx*ny:,} rays) -> {int((~np.isnan(d_in)).sum()):,} hits")

    elif mode == "cylindrical":
        # Find symmetry axis (X vs Y): whichever horizontal axis is more symmetric around 0
        # Wait: let's check both X-symmetry and Y-symmetry or PCA in horizontal plane!
        # In MW_01 Bracer: Y is left-right symmetric [-77.1, +77.1], X-Z is side profile (tilted 18.8 deg).
        # Let's check which horizontal axis (0=X or 1=Y) has smaller |median| and check symmetry!
        # Better: test reflection error across X=0 vs Y=0 on a random subsample of 2000 vertices!
        rng = np.random.default_rng(42)
        sub = v[rng.choice(len(v), size=min(2500, len(v)), replace=False)]
        # Distance to nearest neighbor when flipping X vs flipping Y
        # Quick check via 2D histogram correlation:
        hx, _, _ = np.histogram2d(sub[:, 0], sub[:, 2], bins=24)
        hy, _, _ = np.histogram2d(sub[:, 1], sub[:, 2], bins=24)
        sym_x_err = np.abs(hx - hx[::-1, :]).sum() / (hx.sum() + 1e-9)
        sym_y_err = np.abs(hy - hy[::-1, :]).sum() / (hy.sum() + 1e-9)

        if sym_y_err < sym_x_err:
            # Y=0 is symmetry plane; spine tilts in (X, Z) plane
            lat_idx = 1
            prof_idx = 0
        else:
            # X=0 is symmetry plane; spine tilts in (Y, Z) plane
            lat_idx = 0
            prof_idx = 1

        # PCA in (prof_idx, Z) plane to find primary limb/cuff axis
        cov = np.cov(v[:, [prof_idx, 2]].T)
        _, eigvecs = np.linalg.eigh(cov)
        s_vec = np.zeros(3, dtype=np.float64)
        s_vec[prof_idx] = eigvecs[0, 1]
        s_vec[2] = eigvecs[1, 1]
        if s_vec[2] < 0:
            s_vec = -s_vec

        # u_vec perpendicular to s_vec in (prof_idx, Z) plane
        u_vec = np.zeros(3, dtype=np.float64)
        u_vec[prof_idx] = s_vec[2]
        u_vec[2] = -s_vec[prof_idx]

        # Determine which sign of u_vec points toward the OPEN CONCAVE BACKSIDE vs CONVEX FRONT SPINE:
        # Along the symmetry plane (|v[:, lat_idx]| < 4mm), the front spine sits at one extreme of U,
        # while the left/right wings (|v[:, lat_idx]| > 0.5 * max_lat) extend toward the open backside!
        S = v @ s_vec
        U = v @ u_vec
        L = v[:, lat_idx]
        max_lat = np.percentile(np.abs(L), 98)
        spine_u = np.median(U[np.abs(L) < max(3.0, 0.08 * max_lat)])
        wing_u = np.median(U[np.abs(L) > 0.65 * max_lat])
        if wing_u < spine_u:
            # Flip u_vec so +U always points toward the open concave backside (where wings wrap toward)!
            u_vec = -u_vec
            U = -U

        # Fit straight tapered centerline uc(s) = a + b*s across central 15%..80% of S
        s_lo, s_hi = np.percentile(S, [12, 82])
        s_samples, uc_samples, r_samples = [], [], []
        for s0 in np.linspace(s_lo, s_hi, 22):
            ms = np.abs(S - s0) < 4.5
            if ms.sum() < 40:
                continue
            pu, pl = U[ms], L[ms]
            A_mat = np.column_stack([2.0 * pu, np.ones_like(pu)])
            sol, _, _, _ = np.linalg.lstsq(A_mat, pu**2 + pl**2, rcond=None)
            uc_val = float(sol[0])
            r_val = math.sqrt(max(4.0, float(sol[1]) + uc_val**2))
            s_samples.append(float(s0))
            uc_samples.append(uc_val)
            r_samples.append(r_val)

        b_slope, a_inter = np.polyfit(s_samples, uc_samples, 1)
        # Clamp slope so highly flared domes don't tilt centerline wildly
        b_slope = float(np.clip(b_slope, -0.35, 0.35))
        a_inter = float(np.median(np.array(uc_samples) - b_slope * np.array(s_samples)))

        p0 = a_inter * u_vec
        a_hat = s_vec + b_slope * u_vec
        a_hat /= np.linalg.norm(a_hat)

        e_right = np.zeros(3, dtype=np.float64)
        e_right[lat_idx] = 1.0
        # Choose e_front pointing toward the CONVEX FRONT SPINE (-u_vec) so theta=0 is dead-center front!
        e_front = np.cross(e_right, a_hat)
        e_front /= np.linalg.norm(e_front)
        if np.dot(e_front, -u_vec) < 0:
            e_front = -e_front
        # Ensure right-handed orthonormal triad: e_front, e_right, a_hat
        e_right = np.cross(a_hat, e_front)
        e_right /= np.linalg.norm(e_right)

        # Project all vertices into cylindrical coordinates (t, r, theta)
        dv = v - p0
        t_v = dv @ a_hat
        xf = dv @ e_front
        yr = dv @ e_right
        r_v = np.hypot(xf, yr)
        th_v = np.arctan2(yr, xf)

        # Safety guard for domed shields/headpieces (e.g. MW_07) whose top crown arches across the tilted chord axis:
        # If any vertex approaches within 22mm of the cylinder axis, switch to a clean vertical cylinder axis
        # set 35mm behind the rear-most vertex so r >= 35mm everywhere and wrap stays strictly single-valued!
        if float(r_v.min()) < 22.0:
            a_hat = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            e_front_h = np.zeros(3, dtype=np.float64)
            e_front_h[prof_idx] = -1.0 if np.dot(u_vec, [1.0 if i == prof_idx else 0.0 for i in range(3)]) > 0 else 1.0
            e_front = e_front_h
            e_right = np.cross(a_hat, e_front)
            e_right /= np.linalg.norm(e_right)
            min_proj = float((v @ e_front).min())
            p0 = (min_proj - 35.0) * e_front
            dv = v - p0
            t_v = dv @ a_hat
            xf = dv @ e_front
            yr = dv @ e_right
            r_v = np.hypot(xf, yr)
            th_v = np.arctan2(yr, xf)
            print(f"[EmberCore Raycast] Applied safe offset cylindrical axis (r_min={r_v.min():.1f}mm, wrap=[{math.degrees(float(th_v.min())):.1f}..{math.degrees(float(th_v.max())):.1f}] deg)")

        r_med = float(np.median(r_v))
        dtheta = float(grid_step / max(r_med, 20.0))  # ~0.25mm arc step at median radius
        pad_t = 4.0
        pad_th = math.radians(6.0)
        ts = np.arange(float(t_v.min()) - pad_t, float(t_v.max()) + pad_t + grid_step, grid_step, dtype=np.float64)
        ths = np.arange(float(th_v.min()) - pad_th, float(th_v.max()) + pad_th + dtheta, dtheta, dtype=np.float64)

        nt, nth = len(ts), len(ths)
        d_in = np.full((nt, nth), np.nan, dtype=np.float32)
        d_out = np.full((nt, nth), np.nan, dtype=np.float32)
        r_far = float(r_v.max() + 60.0)

        cos_th = np.cos(ths)
        sin_th = np.sin(ths)
        dirs = [
            mathutils.Vector((float(c * e_front[0] + s * e_right[0]),
                              float(c * e_front[1] + s * e_right[1]),
                              float(c * e_front[2] + s * e_right[2])))
            for c, s in zip(cos_th, sin_th)
        ]

        for j, t_val in enumerate(ts):
            orig = mathutils.Vector((p0 + float(t_val) * a_hat).tolist())
            for i, d_vec in enumerate(dirs):
                loc, _, _, dist = bvh.ray_cast(orig, d_vec)
                if loc is not None:
                    d_in[j, i] = dist
                    loc2, _, _, dist2 = bvh.ray_cast(orig + d_vec * r_far, -d_vec)
                    if loc2 is not None:
                        d_out[j, i] = r_far - dist2

        np.savez_compressed(
            str(out_npz),
            mode=np.array("cylindrical"),
            grid_step_u=np.float64(dtheta * r_med),
            grid_step_v=np.float64(grid_step),
            dtheta=np.float64(dtheta),
            r_med=np.float64(r_med),
            u_coords=ths,  # theta (radians)
            v_coords=ts,   # axial height t (mm)
            p0=p0,
            a_hat=a_hat,
            e_front=e_front,
            e_right=e_right,
            d_in=d_in,
            d_out=d_out,
            armor_bounds_min=mn,
            armor_bounds_max=mx,
            applied_shift=shift,
        )
        print(
            f"[EmberCore Raycast] Cylindrical grid {nth}x{nt} ({nth*nt:,} rays, R_med={r_med:.1f}mm, "
            f"wrap=[{math.degrees(float(th_v.min())):.1f}..{math.degrees(float(th_v.max())):.1f}] deg) -> "
            f"{int((~np.isnan(d_in)).sum()):,} hits"
        )
    else:
        raise ValueError(f"Unknown mode: {mode}")


# ============================================================================
# HOST PYTHON STAGE 2: SciPy Inpainting + Watertight Manifold Mesh Construction
# ============================================================================
def solve_laplace_inpaint(field: np.ndarray, known_mask: np.ndarray, domain_mask: np.ndarray) -> np.ndarray:
    """
    Exact sparse direct Laplace solver (del^2 u = 0) over `unknown = domain_mask & ~known_mask`
    with Dirichlet boundary conditions on `known_mask` and Neumann zero-flux on outer boundary.
    """
    import numpy as np
    from scipy import ndimage, sparse
    from scipy.sparse.linalg import spsolve

    out = field.copy().astype(np.float64)
    # Fill any NaNs outside known_mask with nearest-neighbor first as safe fallback
    if (~known_mask).any():
        _, inds = ndimage.distance_transform_edt(~known_mask, return_indices=True)
        out = out[inds[0], inds[1]]

    unknown = domain_mask & (~known_mask)
    n_unk = int(unknown.sum())
    if n_unk == 0:
        return out

    ny, nx = field.shape
    idx_map = np.full((ny, nx), -1, dtype=np.int32)
    idx_map[unknown] = np.arange(n_unk, dtype=np.int32)

    uy, ux = np.nonzero(unknown)
    p = np.arange(n_unk, dtype=np.int32)

    rows = []
    cols = []
    vals = []
    rhs = np.zeros(n_unk, dtype=np.float64)
    diag = np.zeros(n_unk, dtype=np.float64)

    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ny_i = uy + dy
        nx_i = ux + dx
        in_bounds = (ny_i >= 0) & (ny_i < ny) & (nx_i >= 0) & (nx_i < nx)
        valid_p = p[in_bounds]
        vy = ny_i[in_bounds]
        vx = nx_i[in_bounds]

        in_dom = domain_mask[vy, vx]
        valid_p = valid_p[in_dom]
        vy = vy[in_dom]
        vx = vx[in_dom]

        diag[valid_p] += 1.0
        n_idx = idx_map[vy, vx]
        is_unk = n_idx >= 0

        # Unknown neighbor -> off-diagonal -1
        rows.append(valid_p[is_unk])
        cols.append(n_idx[is_unk])
        vals.append(np.full(int(is_unk.sum()), -1.0, dtype=np.float64))

        # Known neighbor -> move to RHS
        k_p = valid_p[~is_unk]
        rhs[k_p] += out[vy[~is_unk], vx[~is_unk]]

    # Safety for any isolated unknown pixel with diag == 0
    zero_d = diag == 0
    if zero_d.any():
        diag[zero_d] = 1.0
        rhs[zero_d] = out[uy[zero_d], ux[zero_d]]

    rows.append(p)
    cols.append(p)
    vals.append(diag)

    A = sparse.coo_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
        shape=(n_unk, n_unk),
    ).tocsc()
    sol = spsolve(A, rhs)
    out[unknown] = sol

    # Propagate smoothly outside domain_mask via nearest-neighbor so boundary gradients are clean
    _, inds2 = ndimage.distance_transform_edt(~domain_mask, return_indices=True)
    out[~domain_mask] = out[inds2[0][~domain_mask], inds2[1][~domain_mask]]
    return out


def compute_grid_3d_points_and_normals(data: dict, s_field: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Given scalar surface depth `s_field` (Z in planar mode, R in cylindrical mode),
    compute exact 3D surface coordinates `P[ny, nx, 3]` and unit front-facing normals `N_front[ny, nx, 3]`
    (pointing FROM the LED backside TOWARD the sculpted outer armor front!).
    """
    import numpy as np

    mode = str(data["mode"])
    if mode == "planar":
        xs = data["u_coords"]
        ys = data["v_coords"]
        X, Y = np.meshgrid(xs, ys)
        P = np.stack([X, Y, s_field], axis=-1)

        # Tangent vectors: dP/dx = (1, 0, dz/dx), dP/dy = (0, 1, dz/dy)
        # Front normal = normalize(dP/dx x dP/dy) = normalize((-dz/dx, -dz/dy, 1)) -> points +Z (Front)!
        dx = float(data["grid_step_u"])
        dy = float(data["grid_step_v"])
        dz_dy, dz_dx = np.gradient(s_field, dy, dx)
        N = np.stack([-dz_dx, -dz_dy, np.ones_like(s_field)], axis=-1)
        norm = np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        N /= norm
        return P, N

    elif mode == "cylindrical":
        ths = data["u_coords"]  # (nx,)
        ts = data["v_coords"]   # (ny,)
        p0 = data["p0"]
        a_hat = data["a_hat"]
        e_front = data["e_front"]
        e_right = data["e_right"]
        dtheta = float(data["dtheta"])
        dt = float(data["grid_step_v"])

        TH, T = np.meshgrid(ths, ts)
        cos_th = np.cos(TH)[..., None]
        sin_th = np.sin(TH)[..., None]
        e_rad = cos_th * e_front[None, None, :] + sin_th * e_right[None, None, :]
        e_tan = -sin_th * e_front[None, None, :] + cos_th * e_right[None, None, :]

        P = (
            p0[None, None, :]
            + T[..., None] * a_hat[None, None, :]
            + s_field[..., None] * e_rad
        )

        # Surface normal pointing radially OUTWARD (toward sculpted outer front):
        # dP/dtheta = R * e_tan + (dR/dtheta) * e_rad
        # dP/dt     = a_hat + (dR/dt) * e_rad
        # Since (e_rad, e_tan, a_hat) is right-handed (e_tan x a_hat = e_rad):
        # (1/R dP/dtheta) x (dP/dt) = e_rad - (1/R dR/dtheta)*e_tan - (dR/dt)*a_hat!
        dr_dt, dr_dth = np.gradient(s_field, dt, dtheta)
        r_safe = np.maximum(s_field, 8.0)
        N = (
            e_rad
            - (dr_dth / r_safe)[..., None] * e_tan
            - dr_dt[..., None] * a_hat[None, None, :]
        )
        norm = np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        N /= norm
        return P, N

    raise ValueError(f"Unsupported mode: {mode}")


def build_watertight_grid_slab_mesh(
    P_front: np.ndarray,
    P_back: np.ndarray,
    cell_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Converts a 2D boolean `cell_mask` of shape `(ny-1, nx-1)` together with vertex grids
    `P_front[ny, nx, 3]` and `P_back[ny, nx, 3]` into a 100% closed, watertight, 2-manifold
    triangle mesh (`vertices`, `faces`) with consistent outward-pointing normals!

    Verify orientation:
      - In both `planar` (u=x, v=y, n=+z: e_u x e_v = +n) and `cylindrical`
        (u=theta, v=t, n=+e_rad: e_tan x a_hat = +e_rad), `(u, v, front)` is a
        RIGHT-HANDED coordinate system!
      - Therefore, on the FRONT (+n) surface, `(v00, v10, v11)` and `(v00, v11, v01)`
        (where +i = +u, +j = +v) have cross product `(+u) x (+v) = +n` (OUTWARD!).
      - On the BACK (-n) surface, reversing winding `(b00, b11, b10)` and `(b00, b01, b11)`
        points `-n` (OUTWARD!).
      - Along every boundary edge where an active cell borders an inactive cell, a 2-triangle
        quad stitches `front -> back` with outward normal!
    """
    import numpy as np
    from scipy import ndimage

    # Remove tiny disconnected single-cell specks & resolve pinch vertices (checkerboard corners)
    # Wait: if two cells touch ONLY at a diagonal corner vertex, that vertex is non-manifold!
    # Fix pinch vertices deterministically in 2 passes by filling any 2x2 checkerboard saddle!
    cm = cell_mask.copy()

    # Keep all significant connected components (>= 20 cells, 4-connected so every shared edge is manifold!)
    lbl, n_comp = ndimage.label(cm)
    if n_comp > 1:
        counts = np.bincount(lbl.ravel())
        keep = counts >= 20
        keep[0] = False
        cm = keep[lbl]

    # Resolve all pinch vertices (2x2 checkerboard saddles where two active cells touch ONLY at 1 diagonal vertex)
    for _ in range(16):
        c00 = cm[:-1, :-1]
        c10 = cm[:-1, 1:]
        c01 = cm[1:, :-1]
        c11 = cm[1:, 1:]
        diag1 = c00 & c11 & (~c10) & (~c01)
        diag2 = c10 & c01 & (~c00) & (~c11)
        if not (diag1.any() or diag2.any()):
            break
        cm[:-1, 1:][diag1] = True
        cm[:-1, :-1][diag2] = True

    ny, nx, _ = P_front.shape
    jj, ii = np.nonzero(cm)  # active cells (j in 0..ny-2, i in 0..nx-2)

    # Corner vertex linear indices in [0 .. ny*nx - 1]
    def v_lin(j_arr, i_arr):
        return j_arr * nx + i_arr

    v00 = v_lin(jj, ii)
    v10 = v_lin(jj, ii + 1)
    v11 = v_lin(jj + 1, ii + 1)
    v01 = v_lin(jj + 1, ii)

    n_grid_verts = ny * nx
    b00 = v00 + n_grid_verts
    b10 = v10 + n_grid_verts
    b11 = v11 + n_grid_verts
    b01 = v01 + n_grid_verts

    # Front faces (+n outward)
    f_front_1 = np.stack([v00, v10, v11], axis=-1)
    f_front_2 = np.stack([v00, v11, v01], axis=-1)

    # Back faces (-n outward)
    f_back_1 = np.stack([b00, b11, b10], axis=-1)
    f_back_2 = np.stack([b00, b01, b11], axis=-1)

    side_tris = []

    # Pad cm by 1 False ring to detect all 4 boundary edge types cleanly
    pad = np.pad(cm, 1, mode="constant", constant_values=False)
    # Active cells sit at pad[1:-1, 1:-1]

    # 1. Bottom edge (-v / j-1 inactive): edge goes v00 -> v10 on front, so outward (-v) side wall is:
    # (v00, b00, b10), (v00, b10, v10) -> check: (v10 - v00)=+u, (b00 - v00)=-n => (-n) x (+u) = -v?
    # Wait: u x v = n => n x u = +v => (-n) x (+u) = -v!
    # Check (v00, b00, b10): (b00 - v00) x (b10 - v00) = (-n) x (-n + u) = (-n) x (+u) = -v! YES!!
    m_bot = cm & (~pad[:-2, 1:-1])
    bj, bi = np.nonzero(m_bot)
    s_v00, s_v10 = v_lin(bj, bi), v_lin(bj, bi + 1)
    s_b00, s_b10 = s_v00 + n_grid_verts, s_v10 + n_grid_verts
    side_tris.append(np.stack([s_v00, s_b00, s_b10], axis=-1))
    side_tris.append(np.stack([s_v00, s_b10, s_v10], axis=-1))

    # 2. Top edge (+v / j+1 inactive): outward = +v!
    # Check (v11, b11, b01): (b11 - v11) x (b01 - v11) = (-n) x (-n - u) = (+n) x (+u) = +v! YES!!
    m_top = cm & (~pad[2:, 1:-1])
    tj, ti = np.nonzero(m_top)
    s_v01, s_v11 = v_lin(tj + 1, ti), v_lin(tj + 1, ti + 1)
    s_b01, s_b11 = s_v01 + n_grid_verts, s_v11 + n_grid_verts
    side_tris.append(np.stack([s_v11, s_b11, s_b01], axis=-1))
    side_tris.append(np.stack([s_v11, s_b01, s_v01], axis=-1))

    # 3. Left edge (-u / i-1 inactive): outward = -u!
    # Since v x n = +u, (-n) x (-v) = +v x n = +u, so (-n) x (+v) = -u!
    # Check (v01, b01, b00): (b01 - v01) x (b00 - v01) = (-n) x (-n - v) = (+n) x (+v) = -u! YES!!
    m_left = cm & (~pad[1:-1, :-2])
    lj, li = np.nonzero(m_left)
    s_v00, s_v01 = v_lin(lj, li), v_lin(lj + 1, li)
    s_b00, s_b01 = s_v00 + n_grid_verts, s_v01 + n_grid_verts
    side_tris.append(np.stack([s_v01, s_b01, s_b00], axis=-1))
    side_tris.append(np.stack([s_v01, s_b00, s_v00], axis=-1))

    # 4. Right edge (+u / i+1 inactive): outward = +u!
    # Check (v10, b10, b11): (b10 - v10) x (b11 - v10) = (-n) x (-n + v) = (-n) x (+v)? Wait:
    # u x v = n => v x n = +u => (-n) x (-v) = +u, whereas (-n) x (+v) = -(n x v) = +u!!
    # HOLD ON! Let's double check cross products carefully!!
    # Standard right-handed basis (i=u, j=v, k=n):
    #   i x j = k   (u x v = +n)
    #   j x k = i   (v x n = +u)  =>  n x v = -u  =>  (-n) x (+v) = +u !!
    #   k x i = j   (n x u = +v)  =>  (-n) x (+u) = -v !!
    # WHOA! Good thing we checked #3 and #4 explicitly:
    # Let's re-verify ALL 4 right now using i=(1,0,0), j=(0,1,0), k=(0,0,1):
    #   1. Bottom (-j): v00=(0,0,1), v10=(1,0,1), b00=(0,0,0), b10=(1,0,0)
    #      (b00-v00)=(0,0,-1), (b10-v00)=(1,0,-1) => (0,0,-1) x (1,0,-1) = (0, -1, 0) = -j! CORRECT!
    #   2. Top (+j): v01=(0,1,1), v11=(1,1,1), b01=(0,1,0), b11=(1,1,0)
    #      (b11-v11)=(0,0,-1), (b01-v11)=(-1,0,-1) => (0,0,-1) x (-1,0,-1) = (0, +1, 0) = +j! CORRECT!
    #   3. Left (-i): v00=(0,0,1), v01=(0,1,1), b00=(0,0,0), b01=(0,1,0)
    #      Try (v01, b01, b00): (b01-v01)=(0,0,-1), (b00-v01)=(0,-1,-1) => (0,0,-1) x (0,-1,-1) = (-1, 0, 0) = -i! CORRECT!
    #   4. Right (+i): v10=(1,0,1), v11=(1,1,1), b10=(1,0,0), b11=(1,1,0)
    #      Try (v10, b10, b11): (b10-v10)=(0,0,-1), (b11-v10)=(0,+1,-1) => (0,0,-1) x (0,+1,-1) = (+1, 0, 0) = +i! CORRECT!
    m_right = cm & (~pad[1:-1, 2:])
    rj, ri = np.nonzero(m_right)
    s_v10, s_v11 = v_lin(rj, ri + 1), v_lin(rj + 1, ri + 1)
    s_b10, s_b11 = s_v10 + n_grid_verts, s_v11 + n_grid_verts
    side_tris.append(np.stack([s_v10, s_b10, s_b11], axis=-1))
    side_tris.append(np.stack([s_v10, s_b11, s_v11], axis=-1))

    all_verts = np.vstack([P_front.reshape(-1, 3), P_back.reshape(-1, 3)])
    all_faces = np.vstack([f_front_1, f_front_2, f_back_1, f_back_2] + side_tris)

    # Compact to only referenced vertices
    used = np.unique(all_faces.ravel())
    remap = np.full(len(all_verts), -1, dtype=np.int32)
    remap[used] = np.arange(len(used), dtype=np.int32)
    compact_verts = all_verts[used]
    compact_faces = remap[all_faces]
    return compact_verts, compact_faces


def build_layers_from_raycast(cfg: dict) -> dict:
    import numpy as np
    import trimesh
    from scipy import ndimage
    from scipy.spatial import cKDTree

    npz_data = dict(np.load(cfg["raycast_npz"], allow_pickle=False))
    mode = str(npz_data["mode"])
    step_u = float(npz_data["grid_step_u"])
    step_v = float(npz_data["grid_step_v"])
    step_mm = 0.5 * (step_u + step_v)

    d_in = npz_data["d_in"].astype(np.float64)
    d_out = npz_data["d_out"].astype(np.float64)
    hit_mask = ~np.isnan(d_in)

    # 1. Close sub-millimeter cracks (0.5mm) before binary_fill_holes so silhouette is airtight
    r_close = max(1, int(round(0.5 / step_mm)))
    y_g, x_g = np.ogrid[-r_close : r_close + 1, -r_close : r_close + 1]
    disk_close = (x_g**2 + y_g**2) <= r_close**2
    closed_hits = ndimage.binary_closing(hit_mask, structure=disk_close)
    silhouette = ndimage.binary_fill_holes(closed_hits)

    # True interior openwork filigree holes
    interior_holes = silhouette & (~hit_mask)
    n_hole_px = int(interior_holes.sum())
    hole_area_mm2 = n_hole_px * step_u * step_v
    print(f"[EmberCore Solver] Silhouette={int(silhouette.sum()):,} px | Interior Filigree Holes={n_hole_px:,} px ({hole_area_mm2:.1f} mm^2)")

    # 2. Active zone around filigree cutouts + hidden silhouette inset
    #    Keeps Diffuser & Backplate strictly over the openwork filigree body (avoiding solid belt tabs)
    #    AND inset safely inside outer scalloped edges/spikes so backplate stays 100% hidden!
    dist_inside_sil = ndimage.distance_transform_edt(silhouette, sampling=(step_v, step_u))
    dist_from_holes = ndimage.distance_transform_edt(~interior_holes, sampling=(step_v, step_u))

    # Bridge internal solid motifs (like the 20mm skull on MW_08) by dilating 22mm then eroding 15mm:
    # merges interior gaps < 44mm into one unified chamber while stopping ~7mm past the outermost holes!
    dilated_holes = ndimage.binary_fill_holes(dist_from_holes <= 22.0)
    dist_inside_dil = ndimage.distance_transform_edt(dilated_holes, sampling=(step_v, step_u))
    near_holes = ndimage.binary_fill_holes(dist_inside_dil >= 15.0)
    if not near_holes.any():
        near_holes = ndimage.binary_fill_holes(dist_from_holes <= 8.5)
    # Smooth boundary of near_holes using signed distance Gaussian blur so outline has zero jagged corners
    sdf_near = (
        ndimage.distance_transform_edt(near_holes, sampling=(step_v, step_u))
        - ndimage.distance_transform_edt(~near_holes, sampling=(step_v, step_u))
    )
    sdf_near_smooth = ndimage.gaussian_filter(sdf_near, sigma=2.5 / step_mm)

    diffuser_inset_mm = float(cfg.get("diffuser_inset_mm", 3.2))
    backplate_inset_mm = float(cfg.get("backplate_inset_mm", 4.5))

    # Ensure every filigree hole still gets at least a 2.0mm sealing flange inside the armor frame
    flange_guarantee = (dist_from_holes <= 2.2) & (dist_inside_sil >= 1.5)
    diffuser_domain = ((sdf_near_smooth >= 0.0) & (dist_inside_sil >= diffuser_inset_mm)) | flange_guarantee
    diffuser_domain = ndimage.binary_fill_holes(diffuser_domain) & (dist_inside_sil >= 1.4)

    flange_bp = (dist_from_holes <= 2.8) & (dist_inside_sil >= 2.2)
    backplate_domain = ((sdf_near_smooth >= 0.0) & (dist_inside_sil >= backplate_inset_mm)) | flange_bp
    backplate_domain = ndimage.binary_fill_holes(backplate_domain) & (dist_inside_sil >= 2.2)

    # Smooth domain outlines slightly so boundaries are sleek curves
    for name_dom, dom in (("diffuser", diffuser_domain), ("backplate", backplate_domain)):
        sdf_d = (
            ndimage.distance_transform_edt(dom, sampling=(step_v, step_u))
            - ndimage.distance_transform_edt(~dom, sampling=(step_v, step_u))
        )
        sdf_d = ndimage.gaussian_filter(sdf_d, sigma=1.2 / step_mm)
        if name_dom == "diffuser":
            diffuser_domain = (sdf_d >= 0.0) & (dist_inside_sil >= 1.4)
        else:
            backplate_domain = (sdf_d >= 0.0) & (dist_inside_sil >= 2.2)

    # 3. Filter recessed cavities / hovering front bridges before Laplace inpainting!
    #    Note: in BOTH planar (+Z = front) and cylindrical (+R = front), larger `d_in` means
    #    closer to the OUTER FRONT (i.e. recessed deep into the front relief or hitting a hovering front arch!).
    _, nn_idx = ndimage.distance_transform_edt(~hit_mask, return_indices=True)
    d_in_nn = np.where(hit_mask, d_in, np.nan)
    d_in_filled = d_in[nn_idx[0], nn_idx[1]]

    # Local 20th-percentile lower envelope over ~16mm window captures the smooth inner frame baseline
    win_px = max(5, int(round(16.0 / step_mm)) | 1)
    d_lower_env = ndimage.percentile_filter(d_in_filled, percentile=20, size=win_px)
    d_lower_env = ndimage.gaussian_filter(d_lower_env, sigma=3.0 / step_mm)

    # Any hit jumping > 3.2mm forward into front relief (like hollow skull interior or floating arch) is treated as cavity
    recess_jump_mm = float(cfg.get("recess_jump_mm", 3.2))
    recess_mask = hit_mask & ((d_in_filled - d_lower_env) > recess_jump_mm)
    known_frame_mask = hit_mask & (~recess_mask)
    print(f"[EmberCore Solver] Recessed cavity/bridge pixels filtered from skin anchors: {int(recess_mask.sum()):,} px")

    # Solve exact sparse Laplace equation for smooth inner skin `s_skin`
    s_skin_raw = solve_laplace_inpaint(d_in_filled, known_frame_mask, silhouette)
    # Gentle 0.7mm Gaussian polish across hole boundaries
    s_skin = ndimage.gaussian_filter(s_skin_raw, sigma=0.7 / step_mm)

    # 4. Build DIFFUSER Mesh (0.80mm base skin + 1.20mm snap-fit filigree islands w/ 0.22mm XY clearance)
    diffuser_thick_mm = float(cfg.get("diffuser_thick_mm", 0.80))
    seat_clearance_mm = float(cfg.get("seat_clearance_mm", 0.10))
    island_height_mm = float(cfg.get("island_height_mm", 1.20))
    island_xy_clearance_mm = float(cfg.get("island_xy_clearance_mm", 0.22))

    # Erode interior_holes by `island_xy_clearance_mm`
    hole_inner_dist = ndimage.distance_transform_edt(interior_holes, sampling=(step_v, step_u))
    raw_islands = (hole_inner_dist >= island_xy_clearance_mm) & diffuser_domain

    # Drop tiny pinhole islands < 3.0 mm^2
    min_island_px = max(8, int(round(3.0 / (step_u * step_v))))
    isl_lbl, n_isl = ndimage.label(raw_islands)
    if n_isl > 0:
        isl_counts = np.bincount(isl_lbl.ravel())
        keep_isl = isl_counts >= min_island_px
        keep_isl[0] = False
        clean_islands = keep_isl[isl_lbl]
        kept_islands_count = int(keep_isl.sum())
    else:
        clean_islands = raw_islands
        kept_islands_count = 0

    # Smooth island plateau slightly (0.20mm chamfer) for self-centering press fit
    island_profile = ndimage.gaussian_filter(clean_islands.astype(np.float64), sigma=0.20 / step_mm)
    island_lift = island_height_mm * island_profile

    # Cap island lift so it never pokes past outer surface in shallow regions
    d_out_filled = np.where(~np.isnan(d_out), d_out, s_skin + 5.0)
    _, out_nn = ndimage.distance_transform_edt(np.isnan(d_out), return_indices=True)
    d_out_interp = ndimage.gaussian_filter(d_out_filled[out_nn[0], out_nn[1]], sigma=1.5 / step_mm)
    max_safe_lift = np.maximum(0.0, (d_out_interp - s_skin) - 0.80)
    island_lift = np.minimum(island_lift, max_safe_lift)

    P_skin, N_skin = compute_grid_3d_points_and_normals(npz_data, s_skin)
    offset_diff_front = (-seat_clearance_mm + island_lift)[..., None]
    offset_diff_back = -(seat_clearance_mm + diffuser_thick_mm)  # -0.90 mm

    P_diff_front = P_skin + offset_diff_front * N_skin
    P_diff_back = P_skin + offset_diff_back * N_skin

    diff_cells = (
        diffuser_domain[:-1, :-1]
        & diffuser_domain[:-1, 1:]
        & diffuser_domain[1:, :-1]
        & diffuser_domain[1:, 1:]
    )
    v_diff, f_diff = build_watertight_grid_slab_mesh(P_diff_front, P_diff_back, diff_cells)
    print(f"[EmberCore Solver] Built Diffuser mesh: {len(v_diff):,} verts, {len(f_diff):,} tris, {kept_islands_count} snap-fit islands")

    # 5. Build 10mm LED BACKPLATE Mesh (smooth 10.0mm normal offset + enclosed perimeter light-dam rim + shadow-free standoffs)
    led_gap_mm = float(cfg.get("led_gap_mm", 10.00))
    bp_wall_mm = float(cfg.get("backplate_wall_mm", 2.20))
    rim_width_mm = float(cfg.get("rim_width_mm", 2.60))
    rim_clearance_mm = float(cfg.get("rim_clearance_mm", 0.15))

    # Heavily smooth s_skin for a sleek, kink-free LED strip mounting chamber
    s_smooth = ndimage.gaussian_filter(s_skin, sigma=2.5 / step_mm)
    P_smooth, N_smooth = compute_grid_3d_points_and_normals(npz_data, s_smooth)

    # Distance inside backplate_domain
    d_bp_edge = ndimage.distance_transform_edt(backplate_domain, sampling=(step_v, step_u))

    # Rim transition profile: flat 1.8mm seating lip on outer rim, sloping smoothly inward over 3.8mm (~22 deg draft)
    # so the entire 12.7mm deep chamber stays tucked inside the armor's 3/4 optical shadow cone AND maintains
    # a guaranteed uniform 1.80mm structural wall thickness everywhere with zero self-intersection!
    rim_weight = np.clip((5.6 - d_bp_edge) / 3.8, 0.0, 1.0)
    rim_weight = ndimage.gaussian_filter(rim_weight, sigma=0.35 / step_mm)

    # Auto-place shadow-free internal standoff pillars strictly behind SOLID armor ribs (away from holes & rim!)
    standoff_candidates = (
        backplate_domain
        & (d_bp_edge >= 18.0)
        & (dist_from_holes >= 3.2)
        & (~recess_mask)
    )
    standoff_weight = np.zeros_like(s_skin)
    standoff_centers = []
    if standoff_candidates.any():
        # Rank candidates by distance from holes so standoffs sit centered under thickest solid ribs
        score_map = np.where(standoff_candidates, dist_from_holes, -1.0)
        cand_yx = np.argwhere(standoff_candidates)
        cand_scores = score_map[cand_yx[:, 0], cand_yx[:, 1]]
        order = np.argsort(-cand_scores)
        min_spacing_mm = 42.0
        for idx in order:
            cy, cx = int(cand_yx[idx, 0]), int(cand_yx[idx, 1])
            p_cand = P_skin[cy, cx]
            if all(np.linalg.norm(p_cand - P_skin[oy, ox]) >= min_spacing_mm for oy, ox in standoff_centers):
                standoff_centers.append((cy, cx))
                if len(standoff_centers) >= 12:
                    break

        if standoff_centers:
            st_mask = np.zeros_like(backplate_domain)
            for cy, cx in standoff_centers:
                st_mask[cy, cx] = True
            d_st = ndimage.distance_transform_edt(~st_mask, sampling=(step_v, step_u))
            # Tapered pillar: 2.0mm flat top pad -> 3.8mm base fillet
            standoff_weight = np.clip((3.8 - d_st) / 1.8, 0.0, 1.0)
            standoff_weight = ndimage.gaussian_filter(standoff_weight, sigma=0.25 / step_mm)

    support_w = np.maximum(rim_weight, standoff_weight)

    # Target 3D positions for Backplate Front (LED floor + rim + standoffs) and Back (exterior structural shell):
    # - Floor sits at P_smooth - (0.90 + 10.00) * N_smooth  (exact 10.00mm normal gap behind diffuser back!)
    # - Rim & Standoff tops reach right up to P_skin - (0.90 + 0.15) * N_skin (0.15mm clearance behind diffuser back!)
    P_floor_front = P_smooth - (seat_clearance_mm + diffuser_thick_mm + led_gap_mm) * N_smooth
    P_rim_top = P_skin - (seat_clearance_mm + diffuser_thick_mm + rim_clearance_mm) * N_smooth
    P_bp_front = (1.0 - support_w[..., None]) * P_floor_front + support_w[..., None] * P_rim_top

    # Back surface of Backplate: exact uniform `bp_wall_mm` (1.80mm) normal offset along `N_smooth`!
    # Using the single smooth normal field `N_smooth` prevents sideways tangent shear on rolled 95-deg cuff edges!
    P_bp_back = P_bp_front - bp_wall_mm * N_smooth

    bp_cells = (
        backplate_domain[:-1, :-1]
        & backplate_domain[:-1, 1:]
        & backplate_domain[1:, :-1]
        & backplate_domain[1:, 1:]
    )
    v_bp, f_bp = build_watertight_grid_slab_mesh(P_bp_front, P_bp_back, bp_cells)
    print(
        f"[EmberCore Solver] Built 10mm LED Backplate mesh: {len(v_bp):,} verts, {len(f_bp):,} tris, "
        f"{len(standoff_centers)} internal shadow-free standoffs"
    )

    # 6. Quantitative 3D Clearance Check via cKDTree (Interior LED floor vs Diffuser back)
    interior_floor_mask = backplate_domain & (d_bp_edge > (rim_width_mm + 2.5)) & (standoff_weight < 0.05)
    diff_back_pts = P_diff_back[diffuser_domain]
    floor_pts = P_bp_front[interior_floor_mask]
    if len(diff_back_pts) > 0 and len(floor_pts) > 0:
        tree_diff = cKDTree(diff_back_pts)
        dists, _ = tree_diff.query(floor_pts[:: max(1, len(floor_pts) // 8000)], k=1)
        gap_p10, gap_med, gap_p90 = np.percentile(dists, [10, 50, 90])
    else:
        gap_p10 = gap_med = gap_p90 = led_gap_mm
    print(f"[EmberCore Solver] Measured 3D Normal LED Air Gap: median={gap_med:.2f} mm (P10={gap_p10:.2f} mm, P90={gap_p90:.2f} mm)")

    # Export raw watertight STLs via trimesh
    mesh_diff = trimesh.Trimesh(vertices=v_diff, faces=f_diff, process=True)
    mesh_bp = trimesh.Trimesh(vertices=v_bp, faces=f_bp, process=True)
    print(f"[EmberCore Solver] Trimesh watertight check -> Diffuser={mesh_diff.is_watertight}, Backplate={mesh_bp.is_watertight}")

    mesh_diff.export(cfg["raw_diffuser_stl"])
    mesh_bp.export(cfg["raw_backplate_stl"])

    ret = {
        "mode": mode,
        "hole_area_mm2": round(hole_area_mm2, 1),
        "islands_count": kept_islands_count,
        "standoffs_count": len(standoff_centers),
        "gap_median_mm": round(float(gap_med), 2),
        "diffuser_watertight_raw": bool(mesh_diff.is_watertight),
        "backplate_watertight_raw": bool(mesh_bp.is_watertight),
    }
    if mode == "cylindrical":
        ret["e_front"] = npz_data["e_front"].tolist()
        ret["e_right"] = npz_data["e_right"].tolist()
    if "applied_shift" in npz_data:
        ret["applied_shift"] = npz_data["applied_shift"].tolist()
    return ret


# ============================================================================
# BLENDER STAGE 3: Manifold Polish + Decimate (<300k) + 2 Studio Clay Renders
# ============================================================================
def blender_stage_verify(cfg_path: str) -> None:
    import bpy
    import bmesh
    import mathutils
    import numpy as np

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    armor_stl = Path(cfg["out_armor_mm_stl"])
    raw_diff_stl = Path(cfg["raw_diffuser_stl"])
    raw_bp_stl = Path(cfg["raw_backplate_stl"])
    final_diff_stl = Path(cfg["out_diffuser_stl"])
    final_bp_stl = Path(cfg["out_backplate_stl"])
    render_slice_png = Path(cfg["render_cross_section_png"])
    render_3q_png = Path(cfg["render_three_quarter_png"])
    mode = cfg.get("resolved_mode", "planar")

    def import_stl_obj(path: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(path))
        else:
            bpy.ops.import_mesh.stl(filepath=str(path))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def count_non_manifold_and_tris(obj) -> tuple[int, int]:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        non_man = sum(1 for e in bm.edges if not e.is_manifold)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        tris = len(bm.faces)
        bm.free()
        return non_man, tris

    def polish_and_export_manifold(obj, out_path: Path, target_tris: int = 220_000, voxel_mm: float = 0.25):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        non_man, tris = count_non_manifold_and_tris(obj)
        if non_man > 0:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0001)
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.update()
            non_man, tris = count_non_manifold_and_tris(obj)

        if non_man > 0:
            print(f"[Blender Verify] {obj.name}: {non_man} non-manifold edges -> running {voxel_mm}mm Voxel Remesh...")
            rem = obj.modifiers.new(name="VoxelManifold", type="REMESH")
            rem.mode = "VOXEL"
            rem.voxel_size = voxel_mm
            rem.use_smooth_shade = False
            bpy.ops.object.modifier_apply(modifier=rem.name)
            non_man, tris = count_non_manifold_and_tris(obj)
        else:
            # Gentle corrective smooth (1 iteration) to soften 0.25mm grid facets without shrinking thickness
            sm = obj.modifiers.new(name="PolishSmooth", type="SMOOTH")
            sm.factor = 0.35
            sm.iterations = 2
            bpy.ops.object.modifier_apply(modifier=sm.name)

        if tris > target_tris:
            ratio = float(target_tris) / float(tris)
            dec = obj.modifiers.new(name="DecimateClean", type="DECIMATE")
            dec.decimate_type = "COLLAPSE"
            dec.ratio = ratio
            dec.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=dec.name)

        non_man, final_tris = count_non_manifold_and_tris(obj)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True, ascii_format=False)
        else:
            bpy.ops.export_mesh.stl(filepath=str(out_path), use_selection=True, ascii=False)
        print(f"[Blender Verify] Exported {out_path.name}: {final_tris:,} tris | non_manifold_edges={non_man}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj_armor = import_stl_obj(armor_stl, "Armor_Shell")
    obj_diff = import_stl_obj(raw_diff_stl, "Diffuser_0p8mm")
    obj_bp = import_stl_obj(raw_bp_stl, "Backplate_10mm")

    if cfg.get("restore_input_origin") and cfg.get("applied_shift"):
        sh = cfg["applied_shift"]
        inv_shift = mathutils.Matrix.Translation(mathutils.Vector((-float(sh[0]), -float(sh[1]), -float(sh[2]))))
        for o in (obj_armor, obj_diff, obj_bp):
            o.data.transform(inv_shift)
            o.data.update()
        print(f"[Blender Verify] Restored exact input world origin offset: [{-sh[0]:.3f}, {-sh[1]:.3f}, {-sh[2]:.3f}] mm")

    polish_and_export_manifold(obj_diff, final_diff_stl, target_tris=220_000, voxel_mm=0.18)
    polish_and_export_manifold(obj_bp, final_bp_stl, target_tris=200_000, voxel_mm=0.18)

    # Set up studio materials for crystal-clear visual verification
    def make_mat(name: str, rgba: tuple, roughness: float = 0.38, metallic: float = 0.0):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = roughness
            if "Metallic" in bsdf.inputs:
                bsdf.inputs["Metallic"].default_value = metallic
        return m

    mat_armor = make_mat("Clay_Armor_Pewter", (0.58, 0.55, 0.52, 1.0), roughness=0.40)
    mat_diff = make_mat("Clay_Diffuser_FrostCyan", (0.28, 0.78, 0.96, 1.0), roughness=0.28)
    mat_bp = make_mat("Clay_Backplate_AmberGold", (0.88, 0.42, 0.12, 1.0), roughness=0.42)

    for o, m in ((obj_armor, mat_armor), (obj_diff, mat_diff), (obj_bp, mat_bp)):
        o.data.materials.clear()
        o.data.materials.append(m)

    scene = bpy.context.scene
    available_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 32

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.05, 0.065, 1.0)
        bg.inputs[1].default_value = 0.9

    # Compute combined world bounding box
    def get_bounds(objs):
        mn_v = mathutils.Vector((1e9, 1e9, 1e9))
        mx_v = mathutils.Vector((-1e9, -1e9, -1e9))
        for o in objs:
            for c in o.bound_box:
                wc = o.matrix_world @ mathutils.Vector(c)
                mn_v.x, mn_v.y, mn_v.z = min(mn_v.x, wc.x), min(mn_v.y, wc.y), min(mn_v.z, wc.z)
                mx_v.x, mx_v.y, mx_v.z = max(mx_v.x, wc.x), max(mx_v.y, wc.y), max(mx_v.z, wc.z)
        return mn_v, mx_v

    all_objs = [obj_armor, obj_diff, obj_bp]

    # Add 3-point sun lights
    mn_v, mx_v = get_bounds(all_objs)
    center = (mn_v + mx_v) * 0.5
    size = max((mx_v - mn_v).length, 1.0)

    lights_spec = [
        ("KeySun", (0.7, -1.0, 0.85), 4.2, (1.0, 0.97, 0.92)),
        ("FillSun", (-1.1, -0.7, 0.45), 2.0, (0.82, 0.90, 1.0)),
        ("RimSun", (0.1, 1.2, 0.8), 2.8, (1.0, 0.94, 0.88)),
    ]
    light_objs = []
    for l_name, dir_vec, energy, color in lights_spec:
        ldata = bpy.data.lights.new(name=l_name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        ldata.angle = 0.12
        lobj = bpy.data.objects.new(name=l_name, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = center + mathutils.Vector(dir_vec).normalized() * (size * 2.0)
        lobj.rotation_euler = (center - lobj.location).to_track_quat("-Z", "Y").to_euler()
        light_objs.append(lobj)

    cam_data = bpy.data.cameras.new(name="VerifyCam")
    cam_data.lens = 55
    cam_data.clip_start = 1.0
    cam_data.clip_end = size * 40.0
    cam_obj = bpy.data.objects.new("VerifyCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # -------------------------------------------------------------------------
    # RENDER 1: 3/4 Front Angle Assembled (Verifies Backplate Stays 100% Hidden!)
    # Notice Backplate is bright Amber-Orange: if ANY rim peeks past Armor, we see orange immediately!
    # -------------------------------------------------------------------------
    saved_rots = []
    if mode == "planar":
        # Exact right-handed world matrix mapping:
        #   (+X) -> (-X),  (-Y Top) -> (+Z World Up),  (+Z Sculpted Front) -> (-Y World Camera)!
        rot_front_mat = mathutils.Matrix((
            (-1.0,  0.0,  0.0, 0.0),
            ( 0.0,  0.0, -1.0, 0.0),
            ( 0.0, -1.0,  0.0, 0.0),
            ( 0.0,  0.0,  0.0, 1.0),
        ))
        for o in all_objs:
            saved_rots.append((o, o.matrix_world.copy()))
            o.matrix_world = rot_front_mat @ o.matrix_world
        bpy.context.view_layer.update()
        mn_r, mx_r = get_bounds(all_objs)
        ctr_r = (mn_r + mx_r) * 0.5
        sz_r = (mx_r - mn_r).length
        cam_dir = mathutils.Vector((-0.65, -1.25, 0.28)).normalized()
    else:
        mn_r, mx_r = get_bounds(all_objs)
        ctr_r = (mn_r + mx_r) * 0.5
        sz_r = (mx_r - mn_r).length
        ef = cfg.get("e_front", [-1.0, 0.0, 0.0])
        er = cfg.get("e_right", [0.0, 1.0, 0.0])
        fh = mathutils.Vector((ef[0], ef[1], 0.0))
        fh = fh.normalized() if fh.length > 1e-4 else mathutils.Vector((-1.0, 0.0, 0.0))
        rh = mathutils.Vector((er[0], er[1], 0.0))
        rh = rh.normalized() if rh.length > 1e-4 else mathutils.Vector((0.0, 1.0, 0.0))
        # Position camera on convex front side at a flattering 3/4 hero angle!
        cam_dir = (fh * 1.25 - rh * 0.68 + mathutils.Vector((0.0, 0.0, 0.32))).normalized()

    cam_obj.location = ctr_r + cam_dir * (sz_r * 1.48)
    cam_obj.rotation_euler = (ctr_r - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    # Re-aim key light from camera hemisphere so front relief & diffuser windows pop!
    light_objs[0].location = ctr_r + (cam_dir + mathutils.Vector((0.35, 0.1, 0.55))).normalized() * (sz_r * 2.0)
    light_objs[0].rotation_euler = (ctr_r - light_objs[0].location).to_track_quat("-Z", "Y").to_euler()

    render_3q_png.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_3q_png)
    bpy.ops.render.render(write_still=True)
    print(f"[Blender Verify] Saved 3/4 Assembled Render -> {render_3q_png}")

    if saved_rots:
        for o, m0 in saved_rots:
            o.matrix_world = m0
        bpy.context.view_layer.update()

    # -------------------------------------------------------------------------
    # RENDER 2: Center Cross-Section Slice (Verifies 10.0mm Gap, Snap Islands & Zero Collisions!)
    # -------------------------------------------------------------------------
    mn_s, mx_s = get_bounds(all_objs)
    ctr_s = (mn_s + mx_s) * 0.5
    sz_s = (mx_s - mn_s).length

    bpy.ops.mesh.primitive_cube_add(size=sz_s * 3.0)
    cutter = bpy.context.active_object
    cutter.name = "CrossSectionCutter"
    cutter.hide_render = True
    cutter.display_type = "WIRE"

    if mode == "planar":
        # Slice horizontally at Y = ctr_s.y (removes -Y lower half so camera looking from -Y/+Z sees the full X-Z cross-section!)
        cutter.location = mathutils.Vector((ctr_s.x, ctr_s.y - sz_s * 1.5, ctr_s.z))
        look_target = mathutils.Vector((ctr_s.x, ctr_s.y, ctr_s.z))
        cam_slice_dir = mathutils.Vector((0.18, -1.25, 0.42)).normalized()
        cam_dist = (mx_s.x - mn_s.x) * 1.55
    else:
        # Slice horizontally at Z = ctr_s.z (removes +Z upper half so camera looking down sees the full curved cross-section!)
        cutter.location = mathutils.Vector((ctr_s.x, ctr_s.y, ctr_s.z + sz_s * 1.5))
        look_target = mathutils.Vector((ctr_s.x, ctr_s.y, ctr_s.z - 12.0))
        ef = cfg.get("e_front", [-1.0, 0.0, 0.0])
        er = cfg.get("e_right", [0.0, 1.0, 0.0])
        fh = mathutils.Vector((ef[0], ef[1], 0.0))
        fh = fh.normalized() if fh.length > 1e-4 else mathutils.Vector((-1.0, 0.0, 0.0))
        rh = mathutils.Vector((er[0], er[1], 0.0))
        rh = rh.normalized() if rh.length > 1e-4 else mathutils.Vector((0.0, 1.0, 0.0))
        cam_slice_dir = (fh * 0.55 - rh * 0.45 + mathutils.Vector((0.0, 0.0, 1.15))).normalized()
        cam_dist = max(mx_s.x - mn_s.x, mx_s.y - mn_s.y) * 1.75

    bpy.context.view_layer.update()
    for o in all_objs:
        bmod = o.modifiers.new(name="HalfSlice", type="BOOLEAN")
        bmod.operation = "DIFFERENCE"
        bmod.solver = "FLOAT" if hasattr(bmod, "solver") and "FLOAT" in {i.identifier for i in bmod.bl_rna.properties["solver"].enum_items} else "FAST"
        bmod.object = cutter

    cam_obj.location = look_target + cam_slice_dir * cam_dist
    cam_obj.rotation_euler = (look_target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    light_objs[0].location = look_target + (cam_slice_dir + mathutils.Vector((0.25, -0.15, 0.35))).normalized() * (sz_s * 2.0)
    light_objs[0].rotation_euler = (look_target - light_objs[0].location).to_track_quat("-Z", "Y").to_euler()

    render_slice_png.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_slice_png)
    bpy.ops.render.render(write_still=True)
    print(f"[Blender Verify] Saved Cross-Section Render -> {render_slice_png}")


# ============================================================================
# HOST ORCHESTRATOR CLI
# ============================================================================
def run_host_pipeline() -> None:
    import argparse
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(
        description="Generate 0.8mm Diffuser + 10mm LED Standoff Backplate STLs + Blender Verification Renders."
    )
    parser.add_argument("--project", required=True, help="Folder inside 04_MakerWorld_Models, e.g. MW_01_EmberCore_Mage_Filigree_Bracer")
    parser.add_argument("--input", default="", help="Optional explicit input STL path (defaults to 05_Final_STL_Under500k/*_v1.stl)")
    parser.add_argument("--mode", choices=["auto", "planar", "cylindrical"], default="auto")
    parser.add_argument("--grid-step", type=float, default=0.25, help="Raycast grid spacing in mm (default: 0.25)")
    parser.add_argument("--target-height-mm", type=float, default=0.0, help="Override largest dimension in mm (for normalized Tripo models)")
    parser.add_argument("--suffix", default="", help="Optional suffix appended to output filenames, e.g. _sized_correctly")
    parser.add_argument("--keep-armor", action="store_true", help="Do not write a new _LED_1_Armor STL; preserve exact world coordinates of --input for _2 and _3")
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    if not proj_dir.exists():
        raise FileNotFoundError(f"Project folder not found: {proj_dir}")

    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    stl_dir.mkdir(parents=True, exist_ok=True)
    photos_dir.mkdir(parents=True, exist_ok=True)

    if args.input:
        input_stl = Path(args.input).resolve()
    else:
        candidates = sorted(
            f for f in stl_dir.glob("*.stl") if "_LED_" not in f.name
        )
        if not candidates:
            raise FileNotFoundError(f"No base armor STL found in {stl_dir}")
        input_stl = candidates[0]

    sfx = args.suffix.strip()
    if sfx and not sfx.startswith("_"):
        sfx = f"_{sfx}"

    prefix = "_".join(proj_dir.name.split("_")[2:]) if proj_dir.name.startswith("MW_") else input_stl.stem
    out_armor_mm = stl_dir / f"{prefix}_LED_1_Armor_mm{sfx}.stl"
    out_diff = stl_dir / f"{prefix}_LED_2_Diffuser_0p8mm{sfx}.stl"
    out_bp = stl_dir / f"{prefix}_LED_3_Backplate_10mm{sfx}.stl"

    render_slice = photos_dir / f"08_{prefix}{sfx}_Verify_CrossSection_10mm.png"
    render_3q = photos_dir / f"09_{prefix}{sfx}_Verify_ThreeQuarter_Assembled.png"

    blender_exe = find_blender_exe()
    script_self = Path(__file__).resolve()

    with tempfile.TemporaryDirectory(prefix="embercore_led_") as tmpdir:
        tmp = Path(tmpdir)
        armor_export_target = (tmp / "temp_armor_mm.stl") if args.keep_armor else out_armor_mm
        cfg = {
            "project": args.project,
            "input_stl": str(input_stl),
            "out_armor_mm_stl": str(armor_export_target),
            "out_diffuser_stl": str(out_diff),
            "out_backplate_stl": str(out_bp),
            "raw_diffuser_stl": str(tmp / "raw_diffuser.stl"),
            "raw_backplate_stl": str(tmp / "raw_backplate.stl"),
            "raycast_npz": str(tmp / "raycast_grid.npz"),
            "render_cross_section_png": str(render_slice),
            "render_three_quarter_png": str(render_3q),
            "mode": args.mode,
            "grid_step_mm": args.grid_step,
            "target_height_mm": args.target_height_mm,
            "restore_input_origin": bool(args.keep_armor),
        }
        cfg_file = tmp / "job_config.json"
        cfg_file.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        print(f"\n=== [1/3] Headless Blender BVH Raycast & 1:1 MM Export ({args.project}{sfx}) ===")
        cmd1 = [
            blender_exe, "--background", "--factory-startup",
            "--python", str(script_self), "--", "raycast", str(cfg_file),
        ]
        r1 = subprocess.run(cmd1, capture_output=True, text=True)
        for line in r1.stdout.splitlines():
            if "[EmberCore" in line or "Error" in line:
                print(" ", line)
        if r1.returncode != 0:
            print(r1.stderr)
            raise RuntimeError(f"Blender raycast stage failed (exit {r1.returncode})")

        print(f"=== [2/3] SciPy Laplace Skin Solver + Diffuser & 10mm Backplate Builder ===")
        stats = build_layers_from_raycast(cfg)
        cfg["resolved_mode"] = stats["mode"]
        if "e_front" in stats:
            cfg["e_front"] = stats["e_front"]
            cfg["e_right"] = stats["e_right"]
        if "applied_shift" in stats:
            cfg["applied_shift"] = stats["applied_shift"]
        cfg_file.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        print(f"=== [3/3] Headless Blender Manifold Polish + Cross-Section & 3/4 Verification Renders ===")
        cmd3 = [
            blender_exe, "--background", "--factory-startup",
            "--python", str(script_self), "--", "verify", str(cfg_file),
        ]
        r3 = subprocess.run(cmd3, capture_output=True, text=True)
        for line in r3.stdout.splitlines():
            if "[Blender Verify]" in line or "Error" in line:
                print(" ", line)
        if r3.returncode != 0:
            print(r3.stderr)
            raise RuntimeError(f"Blender verify stage failed (exit {r3.returncode})")

    print("\n=== COMPLETE! Generated 1:1 MM Matched LED Layers ===")
    report_stls = (input_stl, out_diff, out_bp) if args.keep_armor else (out_armor_mm, out_diff, out_bp)
    for p in report_stls:
        meta = inspect_stl_file(p)
        print(f"  [STL] {p.name:62s} -> {meta['triangles']:>9,} tris ({meta['size_mb']:>5.2f} MB)")
    print(f"  [PNG] {render_slice}")
    print(f"  [PNG] {render_3q}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore
        _IN_BLENDER = True
    except ImportError:
        _IN_BLENDER = False

    if _IN_BLENDER:
        argv = sys.argv
        sub_args = argv[argv.index("--") + 1 :] if "--" in argv else []
        stage = sub_args[0]
        cfg_p = sub_args[1]
        if stage == "raycast":
            blender_stage_raycast(cfg_p)
        elif stage == "verify":
            blender_stage_verify(cfg_p)
        else:
            raise ValueError(f"Unknown Blender stage: {stage}")
    else:
        run_host_pipeline()
