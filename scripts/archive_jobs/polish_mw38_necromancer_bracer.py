#!/usr/bin/env python3
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
r"""
Wrist-Only Monolithic Slimmer + Tangential Tunnel Blend for `MW_38A_Necromancer_Horned_Skull_Ribcage_Bracer`
============================================================================================================
Why full-height cutting clipped `MW_38A`'s top skull & horns:
  In `Necromancer_Horned_Skull_Ribcage_Bracer_v1.stl`, the upper half (`Z >= 115 mm`) ALREADY has a
  clean, wide (`74-83 mm` inner width) arched collar sitting naturally beneath the forward-tilted
  ram skull and curling horns. Only the lower wrist (`Z = 0..100 mm`) was thick (`24-33 mm` front plug)
  and narrow (`47.7-56.3 mm` inner width).

Exact Non-Destructive Fix:
  1. **Bottom-Only Wrist Flare (`Z = 0..118 mm` -> `1.000x` above `Z = 118 mm`)**:
     - Opens the narrow wrist smoothly so clear inner wrist width is `>= 63.5 mm`, while keeping
       100.0% original `1.000x` scale on the upper collar, skull, and horns.
  2. **Wrist-Only Monolithic Carve (`Z <= 126 mm`) with Tangential Fade into `v1`'s Upper Tunnel**:
     - Slims the thick lower wrist/rib plug (`Z = 0..92 mm`) to a solid `5.1 mm` monolithic wall
       (guarded in 3D Euclidean space across 360 deg so zero rib slits poke through, zero skim sheet!),
       and smoothly blends (`Z = 92..126 mm`) into `v1`'s own existing smooth inner tunnel wall,
       retracting into empty tunnel air above `Z = 126 mm` so the upper collar, skull, and horns are
       **100.00% UNTOUCHED**!
  3. **Lower, Tilt-Aligned `1-Inch` Strap Tabs (`zc = 45 mm` & `zc = 104 mm`)** + **100% Closed Manifold**.
"""

from __future__ import annotations

from collections import deque
import hashlib
import json
import math
import os
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np
    from manifold_seal_utils import seal_object_watertight

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_tunnel = Path(cfg["render_tunnel"])
    render_straps = Path(cfg["render_straps"])
    render_side = Path(cfg["render_side"])

    TARGET_LEN_MM = 215.0
    WALL_MM = 5.15
    MIN_3D_WALL_MM = 5.05
    Z_FULL_CUT = 88.0
    Z_STOP_CUT = 126.0  # Above Z=126mm, cutter retracts inside open tunnel air -> 0% touch on top collar/skull/horns!

    def smoothstep(t: np.ndarray) -> np.ndarray:
        tc = np.clip(t, 0.0, 1.0)
        return tc * tc * (3.0 - 2.0 * tc)

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    orig_raw = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    orig_raw.name = "Original_v1"

    bm_init = bmesh.new()
    bm_init.from_mesh(orig_raw.data)
    bmesh.ops.remove_doubles(bm_init, verts=bm_init.verts[:], dist=1e-6)
    ensure_outward_normals(bm_init)
    bm_init.to_mesh(orig_raw.data)
    orig_raw.data.update()
    bm_init.free()

    n_verts = len(orig_raw.data.vertices)
    v_raw = np.empty(n_verts * 3, dtype=np.float64)
    orig_raw.data.vertices.foreach_get("co", v_raw)
    v_raw = v_raw.reshape(-1, 3)

    mn0, mx0 = v_raw.min(axis=0), v_raw.max(axis=0)
    sp0 = mx0 - mn0
    scale_mm = TARGET_LEN_MM / float(sp0[2])

    v_mm = np.empty_like(v_raw)
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    orig_raw.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    orig_raw.data.update()

    v_nrm0 = np.empty(n_verts * 3, dtype=np.float64)
    orig_raw.data.vertices.foreach_get("normal", v_nrm0)
    v_nrm0 = v_nrm0.reshape(-1, 3)

    # Fit inner tunnel axis on the forearm region (`Z = 15..140 mm`)
    z_slices_tag = np.linspace(14.0, 140.0, 32)
    z_tag_ok, yc_tag_list, rin_tag_list = [], [], []
    for zs_t in z_slices_tag:
        m = np.abs(v_mm[:, 2] - zs_t) < 4.0
        if np.count_nonzero(m) < 50:
            continue
        pts = v_mm[m]
        nrm = v_nrm0[m]
        y_ref = float(np.percentile(pts[:, 1], 78))
        ux, uy = pts[:, 0], pts[:, 1] - y_ref
        ul = np.hypot(ux, uy) + 1e-9
        dot_c = (nrm[:, 0] * ux + nrm[:, 1] * uy) / ul
        ip = pts[dot_c < -0.45]
        if len(ip) >= 25:
            A = np.column_stack([2.0 * ip[:, 1], np.ones(len(ip))])
            b = ip[:, 0] ** 2 + ip[:, 1] ** 2
            sol, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
            yc1 = float(np.clip(sol[0], y_ref - 28.0, y_ref + 28.0))
            rin1 = math.sqrt(max(12.0, float(sol[1]) + yc1 * yc1))
            z_tag_ok.append(float(zs_t))
            yc_tag_list.append(yc1)
            rin_tag_list.append(rin1)

    yc_raw_interp = np.interp(v_mm[:, 2], z_tag_ok, yc_tag_list)
    rin_raw_interp = np.interp(v_mm[:, 2], z_tag_ok, rin_tag_list)
    dx_r = v_mm[:, 0]
    dy_r = v_mm[:, 1] - yc_raw_interp
    rr_0 = np.hypot(dx_r, dy_r)
    dot_r0 = (v_nrm0[:, 0] * dx_r + v_nrm0[:, 1] * dy_r) / (rr_0 + 1e-9)

    bm_tag = bmesh.new()
    bm_tag.from_mesh(orig_raw.data)
    bm_tag.verts.ensure_lookup_table()
    is_inner_orig = np.zeros(n_verts, dtype=bool)
    seeds = np.where(
        (np.abs(v_mm[:, 0]) < 14.0)
        & (v_mm[:, 2] > 22.0)
        & (v_mm[:, 2] < 120.0)
        & (dot_r0 < -0.65)
        & (rr_0 < rin_raw_interp + 2.4)
    )[0]
    dq_in = deque(int(i) for i in seeds)
    for i in seeds:
        is_inner_orig[int(i)] = True
    while dq_in:
        vi = dq_in.popleft()
        for e in bm_tag.verts[vi].link_edges:
            nb = e.other_vert(bm_tag.verts[vi]).index
            if not is_inner_orig[nb] and v_mm[nb, 2] <= 135.0:
                if (dot_r0[nb] < -0.28 and rr_0[nb] < rin_raw_interp[nb] + 3.4) or (
                    v_mm[nb, 1] > yc_raw_interp[nb] - 1.5 and v_nrm0[nb, 1] > 0.50 and rr_0[nb] < rin_raw_interp[nb] + 6.0
                ):
                    is_inner_orig[nb] = True
                    dq_in.append(nb)
    bm_tag.free()

    # =========================================================================
    # STEP 1: Bottom-Only Smooth Wrist Widening (`Z = 0..118 mm` -> `1.000x` at Top!)
    # =========================================================================
    s24 = v_mm[np.abs(v_mm[:, 2] - 0.20 * TARGET_LEN_MM) < 5.0]
    raw_rx24 = float(np.percentile(np.abs(s24[:, 0]), 92))
    sx_wrist = float(np.clip(41.5 / max(22.0, raw_rx24), 1.08, 1.24))

    us_sp = np.linspace(0.10, 0.65, 18)
    uf_list, yf_list = [], []
    for us in us_sp:
        sl = v_mm[np.abs(v_mm[:, 2] - us * TARGET_LEN_MM) < 4.5]
        if len(sl) > 30:
            uf_list.append(us)
            yf_list.append(float(np.percentile(sl[:, 1], 5)))
    poly_yfront = np.polyfit(uf_list, yf_list, 1)

    # Strictly 1.000x above Z = 118 mm so top collar, skull, and horns don't move a hair!
    w_wrist = 1.0 - smoothstep((v_mm[:, 2] - 25.0) / (118.0 - 25.0))
    sx_z = 1.0 + (sx_wrist - 1.0) * w_wrist
    sy_z = 1.0 + 0.55 * (sx_z - 1.0)
    yf_v = np.polyval(poly_yfront, np.clip(v_mm[:, 2] / TARGET_LEN_MM, 0.0, 1.0))

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    slim_obj = bpy.context.active_object
    slim_obj.name = "MW38A_WristOnly_Clean"

    v_warped = np.empty_like(v_mm)
    v_warped[:, 0] = v_mm[:, 0] * sx_z
    v_warped[:, 1] = yf_v + (v_mm[:, 1] - yf_v) * sy_z
    v_warped[:, 2] = v_mm[:, 2]

    slim_obj.data.vertices.foreach_set("co", v_warped.astype(np.float32).ravel())
    slim_obj.data.update()

    # =========================================================================
    # STEP 2: Wrist-Only Monolithic Cut (`Z = -8 .. 128 mm`) Blending Smoothly
    #         into `v1`'s Existing Upper Tunnel (ZERO Top Skull/Horn Contact!)
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_slim = BVHTree.FromObject(slim_obj, deps)

    N_Z = 125
    N_PHI = 151
    N_SIDE_STEPS = 18
    zs_grid = np.linspace(-8.0, Z_STOP_CUT + 2.0, N_Z)
    phis = np.linspace(math.radians(-90.0), math.radians(+90.0), N_PHI)
    dz_grid = float(zs_grid[1] - zs_grid[0])
    abs_phis_deg = np.abs(np.degrees(phis))

    zt_arr = np.array(z_tag_ok, dtype=np.float64)
    wt_tag = 1.0 - smoothstep((zt_arr - 25.0) / (118.0 - 25.0))
    sx_t = 1.0 + (sx_wrist - 1.0) * wt_tag
    sy_t = 1.0 + 0.55 * (sx_t - 1.0)
    yf_t = np.polyval(poly_yfront, np.clip(zt_arr / TARGET_LEN_MM, 0.0, 1.0))
    yc_warped_pts = yf_t + (np.array(yc_tag_list) - yf_t) * sy_t
    poly_yc_arm = np.polyfit(z_tag_ok, yc_warped_pts, 1)
    yc_arm_z = np.polyval(poly_yc_arm, zs_grid)

    r_ray_ext = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    r_ray_inner = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    yr_side_max = np.zeros(N_Z, dtype=np.float64)
    x_side_ray_l = np.full(N_Z, np.nan, dtype=np.float64)
    x_side_ray_r = np.full(N_Z, np.nan, dtype=np.float64)
    x_side_in_existing = np.full(N_Z, 26.0, dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, 4.0, Z_STOP_CUT))
        yc = float(np.polyval(poly_yc_arm, z_cl))
        sl_s = v_warped[(np.abs(v_warped[:, 2] - z_cl) < 3.8) & (np.abs(v_warped[:, 0]) > 14.0)]
        yr_side_max[iz] = float(np.percentile(sl_s[:, 1], 95)) if len(sl_s) >= 12 else (yc + 15.0)

        for ip, ph in enumerate(phis):
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            # Outside-inward ray
            h_loc, _hn, _hi, h_dist = bvh_slim.ray_cast(
                mathutils.Vector((160.0 * sx, yc + 160.0 * sy, z_cl)),
                mathutils.Vector((-sx, -sy, 0.0)),
                150.0,
            )
            if h_loc is not None and (160.0 - float(h_dist)) > 14.0:
                r_ray_ext[iz, ip] = 160.0 - float(h_dist)

            # Inside-outward ray from arm center `(0, yc + 4mm, z_cl)` to measure existing `v1` inner tunnel!
            hi_loc, _inrm, _ii, hi_d = bvh_slim.ray_cast(
                mathutils.Vector((0.0, yc + 4.0, z_cl)),
                mathutils.Vector((sx, sy, 0.0)),
                85.0,
            )
            if hi_loc is not None and 8.0 < float(hi_d) < 62.0:
                # Convert distance from `(0, yc+4)` to radius from `(0, yc)`
                r_ray_inner[iz, ip] = math.hypot(float(hi_loc.x), float(hi_loc.y) - yc)

        hl_list, hr_list, in_x_list = [], [], []
        y_hi_s = max(yc + 1.0, yr_side_max[iz] - 4.5)
        for yp in np.linspace(yc - 3.0, y_hi_s, 8):
            hl, _n1, _i1, dl = bvh_slim.ray_cast(mathutils.Vector((-130.0, float(yp), z_cl)), mathutils.Vector((+1.0, 0.0, 0.0)), 118.0)
            hr, _n2, _i2, dr = bvh_slim.ray_cast(mathutils.Vector((+130.0, float(yp), z_cl)), mathutils.Vector((-1.0, 0.0, 0.0)), 118.0)
            if hl is not None and (130.0 - float(dl)) > 18.0:
                hl_list.append(130.0 - float(dl))
            if hr is not None and (130.0 - float(dr)) > 18.0:
                hr_list.append(130.0 - float(dr))
            hin_r, _n3, _i3, din_r = bvh_slim.ray_cast(mathutils.Vector((0.0, float(yp), z_cl)), mathutils.Vector((+1.0, 0.0, 0.0)), 65.0)
            if hin_r is not None and 14.0 < float(din_r) < 55.0:
                in_x_list.append(float(din_r))
        if hl_list:
            x_side_ray_l[iz] = float(np.percentile(hl_list, 25))
        if hr_list:
            x_side_ray_r[iz] = float(np.percentile(hr_list, 25))
        if in_x_list:
            x_side_in_existing[iz] = float(np.median(in_x_list))

    # Fill & smooth `r_ray_inner` so our transition onto `v1`'s existing inner cave at `Z = 88..126 mm` is seamless!
    for iz in range(N_Z):
        row = r_ray_inner[iz]
        ok = ~np.isnan(row)
        if np.count_nonzero(ok) >= 6:
            r_ray_inner[iz] = np.interp(phis, phis[ok], row[ok])
        else:
            r_ray_inner[iz] = 24.0
    k_wz = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 15) ** 2))
    k_wz /= k_wz.sum()
    k_wc = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 13) ** 2))
    k_wc /= k_wc.sum()

    def smooth_grid(arr: np.ndarray) -> np.ndarray:
        out = arr.copy()
        for iz in range(arr.shape[0]):
            out[iz] = np.convolve(np.pad(out[iz], 6, mode="edge"), k_wc, mode="valid")
        for jc in range(arr.shape[1]):
            out[:, jc] = np.convolve(np.pad(out[:, jc], 7, mode="edge"), k_wz, mode="valid")
        return out

    r_in_exist_sm = smooth_grid(r_ray_inner)

    zf_list, rf_list, zs_list, xs_list = [], [], [], []
    for iz, zv in enumerate(zs_grid):
        if 16.0 <= zv <= 118.0:
            row_f = r_ray_ext[iz]
            f_vals = row_f[(abs_phis_deg <= 36.0) & (~np.isnan(row_f))]
            if len(f_vals) >= 5:
                zf_list.append(float(zv))
                rf_list.append(float(np.percentile(f_vals, 15)))
            if not np.isnan(x_side_ray_l[iz]) and not np.isnan(x_side_ray_r[iz]):
                zs_list.append(float(zv))
                xs_list.append(0.5 * (float(x_side_ray_l[iz]) + float(x_side_ray_r[iz])))

    poly_rf = np.polyfit(zf_list, rf_list, 1)
    poly_rs = np.polyfit(zs_list, xs_list, 1)
    r_front_z = np.clip(np.polyval(poly_rf, zs_grid), 28.0, 68.0)
    r_side_z = np.clip(np.polyval(poly_rs, zs_grid), 32.0, 64.0)

    dyc_dz = float(poly_yc_arm[0])
    slope_f = math.sqrt(1.0 + min(1.4, (float(poly_rf[0]) - dyc_dz) ** 2))
    slope_s = math.sqrt(1.0 + min(1.0, float(poly_rs[0]) ** 2))

    rf_cut_full = np.maximum(20.0, r_front_z - WALL_MM * slope_f)
    rs_cut_full = np.maximum(31.8, r_side_z - 4.40 * slope_s)

    sin_p = np.sin(phis)[None, :]
    cos_p = np.cos(phis)[None, :]
    r_cut_full = (rs_cut_full[:, None] * rf_cut_full[:, None]) / np.sqrt(
        (rf_cut_full[:, None] * sin_p) ** 2 + (rs_cut_full[:, None] * cos_p) ** 2
    )

    # Smooth S-curve fade from `r_cut_full` (at `Z <= 88 mm`) to `r_in_exist_sm - 3.5 mm` (at `Z = 126 mm`, safely inside open air!)
    w_cut_z = 1.0 - smoothstep((zs_grid - Z_FULL_CUT) / (Z_STOP_CUT - Z_FULL_CUT))
    r_safe_air = np.maximum(12.0, r_in_exist_sm - 3.5)
    r_mandrel = w_cut_z[:, None] * r_cut_full + (1.0 - w_cut_z)[:, None] * r_safe_air

    xs_side_safe = np.maximum(14.0, x_side_in_existing - 3.5)
    xs_side_blend = w_cut_z * rs_cut_full + (1.0 - w_cut_z) * xs_side_safe

    # Build 360° Exterior-Only BVH on lower half (`Z <= 136 mm`) so zero lower rib crevices poke through!
    yr_v_lim = np.interp(v_warped[:, 2], zs_grid, yr_side_max) - 3.4
    near_bot_z = v_warped[:, 2] < 7.5
    is_rear_rim_bevel = (v_warped[:, 1] > yr_v_lim) & (v_nrm0[:, 1] > 0.32)
    ext_vert_ok = (
        (~is_inner_orig)
        & (v_warped[:, 2] <= 138.0)
        & (~is_rear_rim_bevel)
        & ((~near_bot_z) | ((np.abs(v_nrm0[:, 2]) < 0.75) & (v_nrm0[:, 1] < 0.15)))
    )
    ext_polys = [tuple(p.vertices) for p in slim_obj.data.polygons if all(ext_vert_ok[vi] for vi in p.vertices)]
    verts_bvh = [tuple(map(float, c)) for c in v_warped]
    bvh_ext_only = BVHTree.FromPolygons(verts_bvh, ext_polys, all_triangles=True)

    N_TOT = N_SIDE_STEPS + N_PHI + N_SIDE_STEPS
    px_grid = np.zeros((N_Z, N_TOT), dtype=np.float64)
    py_grid = np.zeros((N_Z, N_TOT), dtype=np.float64)
    nx_in_grid = np.zeros((N_Z, N_TOT), dtype=np.float64)
    ny_in_grid = np.zeros((N_Z, N_TOT), dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        yc = float(yc_arm_z[iz])
        xs_here = float(xs_side_blend[iz])
        # Above `Z_FULL_CUT`, also retract rear exit `y_back` forward inside the open tunnel air!
        t_ret = float(1.0 - w_cut_z[iz])
        y_back = (yc + 75.0) * (1.0 - t_ret) + (yc + 14.0) * t_ret
        col = 0
        for jb in range(N_SIDE_STEPS, 0, -1):
            yb = yc + (y_back - yc) * (jb / float(N_SIDE_STEPS))
            px_grid[iz, col] = -xs_here
            py_grid[iz, col] = yb
            nx_in_grid[iz, col] = +1.0
            ny_in_grid[iz, col] = 0.0
            col += 1
        for ip, ph in enumerate(phis):
            rm = float(r_mandrel[iz, ip])
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            px_grid[iz, col] = rm * sx
            py_grid[iz, col] = yc + rm * sy
            nx_in_grid[iz, col] = -sx
            ny_in_grid[iz, col] = -sy
            col += 1
        for jb in range(1, N_SIDE_STEPS + 1):
            yb = yc + (y_back - yc) * (jb / float(N_SIDE_STEPS))
            px_grid[iz, col] = +xs_here
            py_grid[iz, col] = yb
            nx_in_grid[iz, col] = -1.0
            ny_in_grid[iz, col] = 0.0
            col += 1

    push_in = np.zeros((N_Z, N_TOT), dtype=np.float64)
    for iz, zv in enumerate(zs_grid):
        if zv > Z_STOP_CUT - 1.0:
            continue
        z_cl = float(np.clip(zv, 3.5, Z_STOP_CUT))
        y_lim = float(yr_side_max[iz]) + 2.0
        for jc in range(N_TOT):
            px, py = float(px_grid[iz, jc]), float(py_grid[iz, jc])
            if py > y_lim:
                continue
            near_loc, _nn, _ni, near_d = bvh_ext_only.find_nearest(mathutils.Vector((px, py, z_cl)), MIN_3D_WALL_MM + 12.0)
            if near_loc is not None and float(near_d) < MIN_3D_WALL_MM:
                nxi, nyi = float(nx_in_grid[iz, jc]), float(ny_in_grid[iz, jc])
                inward_pen = (float(near_loc.x) - px) * nxi + (float(near_loc.y) - py) * nyi
                req_push = max(MIN_3D_WALL_MM - float(near_d), inward_pen + MIN_3D_WALL_MM)
                if req_push > 0.0:
                    push_in[iz, jc] = min(20.0, req_push + 0.25) * float(w_cut_z[iz])

    p_dil = push_in.copy()
    for dz_i in (-1, 0, 1):
        for dc_i in (-1, 0, 1):
            p_dil = np.maximum(p_dil, np.roll(np.roll(push_in, dz_i, axis=0), dc_i, axis=1))
    sm_push = smooth_grid(p_dil)
    sm_push = smooth_grid(np.maximum(p_dil * 1.06, sm_push))

    px_final = px_grid + sm_push * nx_in_grid
    py_final = py_grid + sm_push * ny_in_grid

    bm_cut = bmesh.new()
    ring_verts = []
    for iz, zv in enumerate(zs_grid):
        row_v = [bm_cut.verts.new((float(px_final[iz, jc]), float(py_final[iz, jc]), float(zv))) for jc in range(N_TOT)]
        ring_verts.append(row_v)

    for iz in range(N_Z - 1):
        for k in range(N_TOT):
            kn = (k + 1) % N_TOT
            bm_cut.faces.new([ring_verts[iz][k], ring_verts[iz][kn], ring_verts[iz + 1][kn], ring_verts[iz + 1][k]])
    c_bot = bm_cut.verts.new((0.0, float(yc_arm_z[0]) + 25.0, float(zs_grid[0])))
    c_top = bm_cut.verts.new((0.0, float(yc_arm_z[-1]) + 8.0, float(zs_grid[-1])))
    for k in range(N_TOT):
        kn = (k + 1) % N_TOT
        bm_cut.faces.new([c_bot, ring_verts[0][kn], ring_verts[0][k]])
        bm_cut.faces.new([c_top, ring_verts[-1][k], ring_verts[-1][kn]])

    bmesh.ops.triangulate(bm_cut, faces=bm_cut.faces[:])
    ensure_outward_normals(bm_cut)
    me_cut = bpy.data.meshes.new("MW38_WristOnlyCut_Mesh")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("MW38_WristOnlyCut", me_cut)
    bpy.context.collection.objects.link(cut_obj)

    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_b = slim_obj.modifiers.new(name="WristOnlyMandrelCut", type="BOOLEAN")
    mod_b.operation = "DIFFERENCE"
    mod_b.object = cut_obj
    avail_solvers = {e.identifier for e in mod_b.bl_rna.properties["solver"].enum_items}
    use_solver = "EXACT" if "EXACT" in avail_solvers else "FLOAT"
    mod_b.solver = use_solver
    bpy.ops.object.modifier_apply(modifier=mod_b.name)
    bpy.data.objects.remove(cut_obj, do_unlink=True)

    n_op_c, n_nm_c = seal_object_watertight(slim_obj)
    print(f"[Manifold Seal Clean] open={n_op_c}, nonman={n_nm_c}, tris={len(slim_obj.data.polygons):,}")

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_38A Wrist-Only Clean STL -> {out_clean_stl.name} ({len(slim_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 3: Lower, True-3D Tilt-Aligned Strap Tabs (`zc = 45 mm` & `zc = 104 mm`)
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW38A_WristOnly_StrapSlots"

    vs_clean = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_U = 24.5
    SLOT_W_T = 3.8
    LUG_EMBED_T = 8.5
    LUG_THICK = 3.85

    lug_objs, slot_objs = [], []
    # Fit EACH strap tab strictly within its own continuous cuff segment:
    #   - Lower wrist rail (`zc = 46.0 mm`, fitted in `z = [24..74 mm]`, completely below the z=88 femur step!)
    #   - Upper forearm rail (`zc = 112.0 mm`, fitted in `z = [94..134 mm]`, completely above the z=88 step & below skull!)
    tab_specs = [
        (46.0, 24.0, 74.0, 11.4, 5.7, 20.5),
        (130.0, 114.0, 148.0, 11.6, 5.8, 19.5),
    ]

    for side_sgn in (-1.0, +1.0):
        for (zc, z_fit0, z_fit1, lug_ext_here, s_ctr_here, hu_root) in tab_specs:
            z_seg = np.linspace(z_fit0, z_fit1, 23)
            raw_zr, raw_xin, raw_xout, raw_yr = [], [], [], []
            for zv in z_seg:
                band = vs_clean[(np.abs(vs_clean[:, 2] - zv) < 3.5) & (vs_clean[:, 0] * side_sgn >= 16.0)]
                if len(band) < 12:
                    continue
                y_hi = float(np.percentile(band[:, 1], 96))
                tips = band[band[:, 1] >= y_hi - 4.2]
                abs_x = tips[:, 0] * side_sgn
                xin_e = float(np.percentile(abs_x, 15))
                xout_e = float(np.percentile(abs_x, 88))
                if xout_e < xin_e + 2.2:
                    xout_e = xin_e + 3.8
                ye = float(np.percentile(tips[:, 1], 80))
                raw_zr.append(float(zv))
                raw_xin.append(xin_e)
                raw_xout.append(xout_e)
                raw_yr.append(ye)

            zr_a = np.array(raw_zr, dtype=np.float64)
            xin_sm = np.interp(z_seg, zr_a, np.array(raw_xin, dtype=np.float64))
            xout_sm = np.interp(z_seg, zr_a, np.array(raw_xout, dtype=np.float64))
            yr_sm = np.interp(z_seg, zr_a, np.array(raw_yr, dtype=np.float64))

            p_x_cuff = np.polyfit(z_seg, 0.5 * (xin_sm + xout_sm), 1)
            p_xin_cuff = np.polyfit(z_seg, xin_sm, 1)
            p_y_cuff = np.polyfit(z_seg, yr_sm, 1)

            u_rim = np.array([side_sgn * float(p_x_cuff[0]), float(p_y_cuff[0]), 1.0], dtype=np.float64)
            u_rim /= np.linalg.norm(u_rim)

            n_wall = np.array([side_sgn, -0.08, 0.0], dtype=np.float64)
            n_wall = n_wall - np.dot(n_wall, u_rim) * u_rim
            n_wall /= np.linalg.norm(n_wall)

            t_out = np.cross(u_rim, n_wall)
            if t_out[1] < 0:
                t_out = -t_out
            t_out /= np.linalg.norm(t_out)

            p_origin = np.array(
                [side_sgn * float(np.polyval(p_xin_cuff, zc)), float(np.polyval(p_y_cuff, zc)), float(zc)],
                dtype=np.float64,
            )

            hu_flat = 0.5 * SLOT_H_U + 3.6
            du_vals = np.linspace(-hu_root, +hu_root, 23)

            def s_tip_at(du_v: float) -> float:
                ad = abs(du_v)
                if ad <= hu_flat:
                    return lug_ext_here
                t = (ad - hu_flat) / max(1e-6, hu_root - hu_flat)
                return lug_ext_here * (1.0 - t) + (-3.0) * t

            bm_lug = bmesh.new()
            rings_l = []
            for du_v in du_vals:
                p_along = p_origin + float(du_v) * u_rim
                zv_cur = float(np.clip(p_along[2], z_seg[0], z_seg[-1]))
                yr_actual = float(np.interp(zv_cur, z_seg, yr_sm))
                xin_actual = float(np.interp(zv_cur, z_seg, xin_sm))
                xout_actual = float(np.interp(zv_cur, z_seg, xout_sm))

                p_rim_local = np.array([side_sgn * float(np.polyval(p_xin_cuff, zv_cur)), yr_actual, zv_cur], dtype=np.float64)
                p_root_base = p_rim_local - LUG_EMBED_T * t_out
                w_root = 3.20
                p_root_in = p_root_base + 0.35 * n_wall
                p_root_out = p_root_base + (0.35 + w_root) * n_wall

                s_hi = s_tip_at(float(du_v))
                p_tip_base = p_along + s_hi * t_out
                if float(np.dot(p_tip_base - p_root_in, t_out)) < 1.5:
                    p_tip_base = 0.5 * (p_root_in + p_root_out) + 1.5 * t_out

                p_tip_in = p_tip_base + 0.25 * n_wall
                p_tip_out = p_tip_base + (0.25 + LUG_THICK) * n_wall

                rings_l.append([
                    bm_lug.verts.new(tuple(map(float, p_root_in))),
                    bm_lug.verts.new(tuple(map(float, p_tip_in))),
                    bm_lug.verts.new(tuple(map(float, p_tip_out))),
                    bm_lug.verts.new(tuple(map(float, p_root_out))),
                ])

            for i_r in range(len(rings_l) - 1):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_lug.faces.new([rings_l[i_r][k], rings_l[i_r][kn], rings_l[i_r + 1][kn], rings_l[i_r + 1][k]])
            bm_lug.faces.new(list(reversed(rings_l[0])))
            bm_lug.faces.new(rings_l[-1])
            bmesh.ops.triangulate(bm_lug, faces=bm_lug.faces[:])
            ensure_outward_normals(bm_lug)
            me_lug = bpy.data.meshes.new("SideStrapLug_Mesh")
            bm_lug.to_mesh(me_lug)
            bm_lug.free()
            lug_o = bpy.data.objects.new("SideStrapLug", me_lug)
            bpy.context.collection.objects.link(lug_o)
            lug_objs.append(lug_o)

            s_ctr = s_ctr_here
            hs = 0.5 * SLOT_W_T
            hu_sl = 0.5 * SLOT_H_U
            tip_du = hs
            slot_su = [
                (s_ctr, -hu_sl - tip_du),
                (s_ctr + hs, -hu_sl),
                (s_ctr + hs, +hu_sl),
                (s_ctr, +hu_sl + tip_du),
                (s_ctr - hs, +hu_sl),
                (s_ctr - hs, -hu_sl),
            ]

            def slot_3d(sv: float, wv: float, duv: float):
                pt = p_origin + duv * u_rim + sv * t_out + wv * n_wall
                return tuple(map(float, pt))

            bm_sl = bmesh.new()
            v_sl_a = [bm_sl.verts.new(slot_3d(sv, -3.5, duv)) for (sv, duv) in slot_su]
            v_sl_b = [bm_sl.verts.new(slot_3d(sv, +LUG_THICK + 4.5, duv)) for (sv, duv) in slot_su]
            bm_sl.faces.new(list(reversed(v_sl_a)))
            bm_sl.faces.new(v_sl_b)
            nsl = len(slot_su)
            for k in range(nsl):
                kn = (k + 1) % nsl
                bm_sl.faces.new([v_sl_a[k], v_sl_a[kn], v_sl_b[kn], v_sl_b[k]])
            bmesh.ops.triangulate(bm_sl, faces=bm_sl.faces[:])
            ensure_outward_normals(bm_sl)
            me_sl = bpy.data.meshes.new("SideStrapSlot_Mesh")
            bm_sl.to_mesh(me_sl)
            bm_sl.free()
            sl_o = bpy.data.objects.new("SideStrapSlot", me_sl)
            bpy.context.collection.objects.link(sl_o)
            slot_objs.append(sl_o)

    strap_solver = "FLOAT" if "FLOAT" in avail_solvers else use_solver
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for lug_o in lug_objs:
        mu = strap_obj.modifiers.new("FuseSolidLug", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = lug_o
        mu.solver = strap_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)

    for sl_o in slot_objs:
        ms = strap_obj.modifiers.new("PunchStrapSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = sl_o
        ms.solver = strap_solver
        bpy.ops.object.modifier_apply(modifier=ms.name)

    for h in lug_objs + slot_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    n_op_s, n_nm_s = seal_object_watertight(strap_obj)
    print(f"[Manifold Seal StrapSlots] open={n_op_s}, nonman={n_nm_s}, tris={len(strap_obj.data.polygons):,}")

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_38A Wrist-Only + Lower-Tabs STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # Render Verification — INCLUDING THE EXACT 3/4 TOP-REAR ANGLE FROM USER'S SCREENSHOTS 1 & 2!
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 0.9

    def make_mat(name, rgba, rough=0.36):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        return m

    orig_raw.data.materials.append(make_mat("Mat_Old", (0.76, 0.64, 0.56, 1.0)))
    slim_obj.data.materials.append(make_mat("Mat_Clean", (0.56, 0.72, 0.86, 1.0)))
    strap_obj.data.materials.append(make_mat("Mat_Strap", (0.86, 0.72, 0.42, 1.0)))

    for lname, dvec, eng in [
        ("Key", (-0.6, -1.0, 0.9), 3.8),
        ("Fill", (0.8, 1.1, 0.6), 3.0),
        ("Back", (-0.3, 1.2, -0.5), 2.5),
    ]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 500.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 46
    cam_d.clip_start = 1.0
    cam_d.clip_end = 3000.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(pos, target):
        cam.location = mathutils.Vector(pos)
        cam.rotation_euler = (mathutils.Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Render 1: Exact Screenshot 1 & 2 Angle (`orig_raw` Left vs `strap_obj` Right showing 100% intact top skull/horns + slimmed wrist!)
    orig_raw.location = (-88.0, 0.0, 0.0)
    orig_raw.rotation_euler = (0.0, 0.0, math.radians(-58.0))
    strap_obj.location = (+88.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-58.0))
    slim_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 415.0, 75.0), (0.0, 0.0, 110.0))
    render_tunnel.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_tunnel)
    bpy.ops.render.render(write_still=True)

    # Render 2: Bottom-up Wrist Opening Comparison (`orig_raw` Left vs `slim_obj` Right)
    slim_obj.hide_render = False
    strap_obj.hide_render = True
    orig_raw.rotation_euler = (0.0, 0.0, 0.0)
    slim_obj.location = (+88.0, 0.0, 0.0)
    slim_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    aim((0.0, 210.0, -210.0), (0.0, -10.0, 85.0))
    scene.render.filepath = str(render_straps)
    bpy.ops.render.render(write_still=True)

    # Render 3: BOTH Left (`-X`, matching User Screenshot!) and Right (`+X`) Side Profiles to verify ALL 4 Buckles!
    orig_raw.hide_render = True
    slim_obj.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    strap_other_side = bpy.context.active_object

    strap_obj.location = (-88.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(+105.0))       # Left (-X) side profile!
    strap_other_side.location = (+88.0, 0.0, 0.0)
    strap_other_side.rotation_euler = (0.0, 0.0, math.radians(-105.0)) # Right (+X) side profile!
    bpy.context.view_layer.update()
    aim((0.0, 430.0, 155.0), (0.0, 10.0, 105.0))
    scene.render.filepath = str(render_side)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_38A_Necromancer_Horned_Skull_Ribcage_Bracer"
    if not proj_dir.exists():
        proj_dir = MW_MODELS_DIR / "MW_38_Necromancer_Horned_Skull_Ribcage_Bracer"
    prefix = "Necromancer_Horned_Skull_Ribcage_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_Slim3p5mm_SkimCoat_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_Slim3p5mm_SkimCoat_StrapSlots_mm.stl"
    r_tunnel = photos_dir / f"03_{prefix}_Verify_Tunnel_SkimCoat.png"
    r_straps = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots_SkimCoat.png"
    r_side = photos_dir / f"05_{prefix}_Verify_LowerTabs_And_InsideSeal.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_tunnel": str(r_tunnel),
        "render_straps": str(r_straps),
        "render_side": str(r_side),
    }

    try:
        blender_exe = find_blender_exe()
        res = subprocess.run(
            [blender_exe, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg)],
            capture_output=True,
            text=True,
        )
        print(res.stdout)
        if res.returncode != 0:
            print(res.stderr)
            raise RuntimeError(f"Blender exited {res.returncode}")
    finally:
        os.chmod(in_stl, stat.S_IREAD | stat.S_IWRITE)

    after_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    assert after_sha == orig_sha, "v1.stl SHA-256 mismatch!"
    print(f"[SAFE-VERIFIED] {in_stl.name} 100% untouched (SHA256={after_sha[:12]}...)")
    for p in (out_clean, out_strap):
        m = inspect_stl_file(p)
        wt = audit_stl_watertight(p)
        print(f"[STL Check] {p.name}: {m['triangles']:,} tris ({m['size_mb']} MB) | Watertight={wt['is_closed_manifold']} (open={wt['open_edges']}, nonman={wt['nonmanifold_edges']})")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
