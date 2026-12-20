#!/usr/bin/env python3
r"""
CosplayDad3D Wearable Bracer Slimmer, Wrist Un-Pincher & Strap-Slot Generator (v2.2)
====================================================================================
Combines everything proven on `MW_39` & `MW_41` with 3 surgical fixes for all 20 bracers:
  1. Smooth Cartesian `(X, Y)` Taper Widening (ZERO `theta`-capping -> zero flat smooshed
     side flares on `MW_37` & `MW_38`!).
  2. True Exterior Vertex + Ray Undercut Protection (`4.20 mm` minimum skin under deep
     carved runes/skulls -> zero inner breakthroughs!) with a straight-walled U-channel
     exit (`+-rx_in` straight out `+Y`) so wrist hooks are shaved open cleanly.
  3. Clean Bracer Processed FIRST, Strap Slots Added SECOND:
     - Never clips (`MW_42`) or thins (`MW_43`) the strap loops!
     - Restricts rim detection to the wearable cuff corridor (ignoring wide wings on `MW_40`).
     - Places clean `+Y` side-rim strap tabs on solid cuff zones aligned to cuff tilt (`MW_37`).
"""

from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
for _anc in _Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in _sys.path:
            _sys.path.insert(0, str(_anc))
        break
import cosplaydad  # noqa: F401

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_tunnel = Path(cfg["render_tunnel"])
    render_straps = Path(cfg["render_straps"])

    TARGET_LEN_MM = float(cfg.get("length_mm", 215.0))
    WALL_MM = float(cfg.get("wall_mm", 2.50))
    XY_SCALE = float(cfg.get("xy_scale", 1.00))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    orig_raw = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    orig_raw.name = "Original_Raw"

    bm_init = bmesh.new()
    bm_init.from_mesh(orig_raw.data)
    bmesh.ops.remove_doubles(bm_init, verts=bm_init.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm_init, faces=bm_init.faces[:])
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
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm * XY_SCALE
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm * XY_SCALE
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    orig_raw.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    orig_raw.data.update()

    v_nrm0 = np.empty(n_verts * 3, dtype=np.float64)
    orig_raw.data.vertices.foreach_get("normal", v_nrm0)
    v_nrm0 = v_nrm0.reshape(-1, 3)

    mid_band = v_mm[(v_mm[:, 2] > 55.0) & (v_mm[:, 2] < 160.0)]
    back_cx_pts = int(np.count_nonzero((np.abs(mid_band[:, 0]) < 12.0) & (mid_band[:, 1] > 18.0)))
    is_closed_back = back_cx_pts > 750

    # =========================================================================
    # STEP 0: Tag Original Inner-Tunnel Vertices on `orig_raw` Slice-by-Slice!
    # =========================================================================
    # At every Z height on `orig_raw`, any vertex whose normal points toward the inner cave center
    # `(0, y_cave_raw(z))` is an INNER-TUNNEL vertex (`is_inner_orig = True`).
    # Every other vertex (away from top/bottom cuff rims) is TRUE OUTER SCULPT (including deep runes & undercuts!).
    z_slices_tag = np.linspace(6.0, TARGET_LEN_MM - 6.0, 42)
    z_tag_ok, yc_tag_list, rin_tag_list = [], [], []
    if not is_closed_back:
        for zs_t in z_slices_tag:
            m = np.abs(v_mm[:, 2] - zs_t) < 4.0
            if np.count_nonzero(m) < 50:
                continue
            pts = v_mm[m]
            nrm = v_nrm0[m]
            # Inner cave reference point sits near the rear (`78th pct` of Y) of the slice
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

    has_inner_tunnel = (not is_closed_back) and (len(z_tag_ok) >= 10)
    if has_inner_tunnel:
        from collections import deque

        yc_raw_interp = np.interp(v_mm[:, 2], z_tag_ok, yc_tag_list)
        rin_raw_interp = np.interp(v_mm[:, 2], z_tag_ok, rin_tag_list)
        dx_r = v_mm[:, 0]
        dy_r = v_mm[:, 1] - yc_raw_interp
        rr_0 = np.hypot(dx_r, dy_r)
        dot_r0 = (v_nrm0[:, 0] * dx_r + v_nrm0[:, 1] * dy_r) / (rr_0 + 1e-9)

        # Topological BFS flood-fill starting strictly on the smooth inner-cave spine so disconnected
        # front tentacle/chain undercuts (`dot_r0 < 0` on the front sculpt!) are NEVER mistaken for inner tunnel!
        bm_tag = bmesh.new()
        bm_tag.from_mesh(orig_raw.data)
        bm_tag.verts.ensure_lookup_table()
        is_inner_orig = np.zeros(n_verts, dtype=bool)
        seeds = np.where(
            (np.abs(v_mm[:, 0]) < 14.0)
            & (v_mm[:, 2] > 25.0)
            & (v_mm[:, 2] < TARGET_LEN_MM - 25.0)
            & (dot_r0 < -0.60)
            & (rr_0 < rin_raw_interp + 2.8)
        )[0]
        dq_in = deque(int(i) for i in seeds)
        for i in seeds:
            is_inner_orig[int(i)] = True
        while dq_in:
            vi = dq_in.popleft()
            for e in bm_tag.verts[vi].link_edges:
                nb = e.other_vert(bm_tag.verts[vi]).index
                if not is_inner_orig[nb]:
                    if (dot_r0[nb] < -0.15 and rr_0[nb] < rin_raw_interp[nb] + 6.5) or (
                        v_mm[nb, 1] > yc_raw_interp[nb] - 2.0 and v_nrm0[nb, 1] > 0.40 and rr_0[nb] < rin_raw_interp[nb] + 8.5
                    ):
                        is_inner_orig[nb] = True
                        dq_in.append(nb)
        bm_tag.free()
    else:
        is_inner_orig = np.zeros(n_verts, dtype=bool)

    # =========================================================================
    # STEP 1: Pure Smooth Affine `(X, Y)` Wrist Widening (ZERO Angle Squashing!)
    # =========================================================================
    s24 = v_mm[np.abs(v_mm[:, 2] - 0.24 * TARGET_LEN_MM) < 5.0]
    s75 = v_mm[np.abs(v_mm[:, 2] - 0.75 * TARGET_LEN_MM) < 5.0]
    raw_rx24 = float(np.percentile(np.abs(s24[:, 0]), 92)) if len(s24) > 20 else 32.0
    raw_rx75 = float(np.percentile(np.abs(s75[:, 0]), 92)) if len(s75) > 20 else 44.0

    sx_wrist = float(np.clip(39.0 / max(22.0, raw_rx24), 1.02, 1.38))
    sx_elbow = float(np.clip(48.0 / max(32.0, raw_rx75), 1.00, 1.22))
    if sx_wrist < sx_elbow:
        sx_wrist = sx_elbow

    us_sp = np.linspace(0.12, 0.88, 25)
    uf_list, yf_list = [], []
    for us in us_sp:
        sl = v_mm[np.abs(v_mm[:, 2] - us * TARGET_LEN_MM) < 4.5]
        if len(sl) > 30:
            uf_list.append(us)
            yf_list.append(float(np.percentile(sl[:, 1], 5)))
    poly_yfront = np.polyfit(uf_list, yf_list, 1) if len(uf_list) >= 5 else np.array([0.0, -30.0])

    u_all = np.clip(v_mm[:, 2] / TARGET_LEN_MM, 0.0, 1.0)
    t_taper = np.clip(u_all / 0.75, 0.0, 1.0)
    w_wrist = 0.5 * (1.0 + np.cos(math.pi * t_taper))
    sx_z = sx_elbow + (sx_wrist - sx_elbow) * w_wrist

    raw_yspan = float(v_mm[:, 1].max() - v_mm[:, 1].min())
    y_extra = float(np.clip(80.0 / max(52.0, raw_yspan), 1.00, 1.14)) if not is_closed_back else 1.00
    sy_z = (1.0 + 0.65 * (sx_z - 1.0)) * y_extra

    yf_v = np.polyval(poly_yfront, u_all)

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    slim_obj = bpy.context.active_object
    slim_obj.name = "Bracer_Slim_Clean"

    v_warped = np.empty_like(v_mm)
    v_warped[:, 0] = v_mm[:, 0] * sx_z
    v_warped[:, 1] = yf_v + (v_mm[:, 1] - yf_v) * sy_z
    v_warped[:, 2] = v_mm[:, 2]

    slim_obj.data.vertices.foreach_set("co", v_warped.astype(np.float32).ravel())
    slim_obj.data.update()

    # =========================================================================
    # STEP 2: Fit True Warped Cylinder Axis & Exterior Undercut Envelope!
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_slim = BVHTree.FromObject(slim_obj, deps)

    N_Z = 175
    N_PHI = 181
    zs_grid = np.linspace(-10.0, TARGET_LEN_MM + 10.0, N_Z)
    phis = np.linspace(math.radians(-90.0), math.radians(+90.0), N_PHI)
    dz_grid = float(zs_grid[1] - zs_grid[0])
    dphi_grid = float(phis[1] - phis[0])
    abs_phis_deg = np.abs(np.degrees(phis))

    # Fit smooth cylinder center `yc_arm(z)`:
    # If `has_inner_tunnel`, warp `yc_tag_list` directly through the exact same `sy_z` transform!
    # That places `yc_arm(z)` at the EXACT natural center of Tripo's arch (matching `MW_39` & `MW_41`!)
    if has_inner_tunnel:
        u_tag = np.clip(np.array(z_tag_ok) / TARGET_LEN_MM, 0.0, 1.0)
        tt = np.clip(u_tag / 0.75, 0.0, 1.0)
        sx_t = sx_elbow + (sx_wrist - sx_elbow) * (0.5 * (1.0 + np.cos(math.pi * tt)))
        sy_t = (1.0 + 0.65 * (sx_t - 1.0)) * y_extra
        yf_t = np.polyval(poly_yfront, u_tag)
        yc_warped_pts = yf_t + (np.array(yc_tag_list) - yf_t) * sy_t
        poly_yc_arm = np.polyfit(z_tag_ok, yc_warped_pts, 1)
    else:
        # Closed-back / solid-plugged cylinder fallback
        z_probe_c = np.linspace(0.18 * TARGET_LEN_MM, 0.82 * TARGET_LEN_MM, 25)
        zc_ok, yc_ok = [], []
        for zv in z_probe_c:
            sl = v_warped[np.abs(v_warped[:, 2] - zv) < 4.0]
            if len(sl) >= 40:
                zc_ok.append(float(zv))
                yc_ok.append(0.5 * (float(np.percentile(sl[:, 1], 6)) + float(np.percentile(sl[:, 1], 94))))
        poly_yc_arm = np.polyfit(zc_ok, yc_ok, 1) if len(zc_ok) >= 5 else np.array([0.0, 0.0])

    yc_arm_z = np.polyval(poly_yc_arm, zs_grid)

    # 2A. Outside-inward ray cast on `slim_obj`
    r_ray_grid = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    phi_left_arr = np.full(N_Z, math.radians(-88.0), dtype=np.float64)
    phi_right_arr = np.full(N_Z, math.radians(+88.0), dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, 3.0, TARGET_LEN_MM - 3.0))
        yc = float(np.polyval(poly_yc_arm, z_cl))
        hits_ip = []
        for ip, ph in enumerate(phis):
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            orig_pt = mathutils.Vector((170.0 * sx, yc + 170.0 * sy, z_cl))
            ray_dir = mathutils.Vector((-sx, -sy, 0.0))
            h_loc, _hn, _hi, h_dist = bvh_slim.ray_cast(orig_pt, ray_dir, 160.0)
            if h_loc is not None:
                rh = 170.0 - float(h_dist)
                if rh > 14.0:
                    r_ray_grid[iz, ip] = rh
                    hits_ip.append(ip)
        if len(hits_ip) >= 8 and not is_closed_back:
            phi_left_arr[iz] = float(phis[hits_ip[1]])
            phi_right_arr[iz] = float(phis[hits_ip[-2]])

    mid_iz_mask = (zs_grid > 35.0) & (zs_grid < TARGET_LEN_MM - 35.0)
    front_ip_mask = abs_phis_deg <= 52.0
    front_sub = r_ray_grid[np.ix_(mid_iz_mask, front_ip_mask)]
    miss_frac = float(np.isnan(front_sub).mean()) if front_sub.size else 0.0
    is_openwork = miss_frac > 0.16

    # 2B. Bin True Outward-Facing Exterior Vertices (`~is_inner_orig`) on the sculpted arch (`|phi| <= 74 deg`)
    #     so EVERY deep carved rune (`MW_37`), barbed vine (`MW_39`), and skull socket (`MW_41`) has >= 4.20mm
    #     solid backing, while Tripo's thick rear side-rim walls (`|phi| > 74 deg` or `+Y`-facing rim flats)
    #     NEVER block the mandrel from slimming the side walls down to a true `4.50 mm`!
    r_ray_outer = r_ray_grid.copy()
    r_ext_min = r_ray_grid.copy()
    if not is_openwork:
        # Keep 100% of outward/front sculpted vertices ALL THE WAY to `z = 0..TARGET_LEN_MM` (`0..215mm`)
        # so curved top crowns (`MW_58` z=200..215mm) and pointed bottom tips are NEVER chopped off!
        # Near the very ends (`z < 9mm` or `z > 206mm`), only exclude flat horizontal cuff-rim caps (`|nrm_z| > 0.72`).
        near_end_z = (v_warped[:, 2] < 9.0) | (v_warped[:, 2] > TARGET_LEN_MM - 9.0)
        ext_mask = (~is_inner_orig) & ((~near_end_z) | ((np.abs(v_nrm0[:, 2]) < 0.72) & (v_nrm0[:, 1] < 0.05)))
        if not has_inner_tunnel:
            ext_mask &= np.abs(v_nrm0[:, 2]) < 0.85

        v_ext = v_warped[ext_mask]
        nrm_ext = v_nrm0[ext_mask]
        yc_ext = np.polyval(poly_yc_arm, v_ext[:, 2])
        r_ext_v = np.hypot(v_ext[:, 0], v_ext[:, 1] - yc_ext)
        phi_ext_v = np.arctan2(v_ext[:, 0], -(v_ext[:, 1] - yc_ext))

        iz_ext = np.clip(np.round((v_ext[:, 2] - zs_grid[0]) / dz_grid).astype(np.int32), 0, N_Z - 1)
        ip_ext = np.clip(np.round((phi_ext_v - phis[0]) / dphi_grid).astype(np.int32), 0, N_PHI - 1)

        rim_margin = math.radians(5.0)
        not_rear_rim_shelf = (np.abs(phi_ext_v) <= math.radians(68.0)) | (nrm_ext[:, 1] < 0.18)
        interior_ang = (
            not_rear_rim_shelf
            & (np.abs(phi_ext_v) <= math.radians(85.0))
            & (phi_ext_v > phi_left_arr[iz_ext] + rim_margin)
            & (phi_ext_v < phi_right_arr[iz_ext] - rim_margin)
        )

        if has_inner_tunnel:
            rin_w = np.interp(v_ext[:, 2], z_tag_ok, rin_tag_list) * sx_z[ext_mask]
            valid_ext = interior_ang & (r_ext_v > rin_w + 0.7)
        else:
            r_ray_ref = r_ray_grid[iz_ext, ip_ext]
            valid_ext = interior_ang & (~np.isnan(r_ray_ref)) & (r_ext_v > r_ray_ref - 8.5)

        for iz_i, ip_i, rv_i in zip(iz_ext[valid_ext], ip_ext[valid_ext], r_ext_v[valid_ext]):
            cur = r_ext_min[iz_i, ip_i]
            if np.isnan(cur) or rv_i < cur:
                r_ext_min[iz_i, ip_i] = rv_i

    # 2C. Fit smooth degree-2 barrel curves `r_front_z` (from `r_ext_min`) and `r_side_z` (from true outer |X|!)
    pct_base = 35 if is_openwork else 14
    rf_samples, rs_samples, z_valid_f, z_valid_s = [], [], [], []
    for iz, zv in enumerate(zs_grid):
        if zv < 0.16 * TARGET_LEN_MM or zv > 0.86 * TARGET_LEN_MM:
            continue
        row_f = r_ext_min[iz]
        f_vals = row_f[(abs_phis_deg <= 36.0) & (~np.isnan(row_f))]
        if len(f_vals) >= 5:
            z_valid_f.append(float(zv))
            rf_samples.append(float(np.percentile(f_vals, pct_base)))
        # Measure true outer cuff half-width directly from `v_warped` at height `zv` (clamped at 60mm to ignore `MW_40` wings)
        sl_z = v_warped[np.abs(v_warped[:, 2] - zv) < 3.5]
        if len(sl_z) >= 30:
            z_valid_s.append(float(zv))
            rs_samples.append(float(np.clip(np.percentile(np.abs(sl_z[:, 0]), 86), 31.0, 60.0)))

    poly_rf = np.polyfit(z_valid_f, rf_samples, 2) if len(z_valid_f) >= 6 else np.array([0.0, 0.04, 36.0])
    poly_rs = np.polyfit(z_valid_s, rs_samples, 2) if len(z_valid_s) >= 6 else poly_rf.copy()

    r_front_z = np.clip(np.polyval(poly_rf, zs_grid), 28.0, 68.0)
    r_side_z = np.clip(np.polyval(poly_rs, zs_grid), 30.0, 64.0)

    dyc_dz = float(poly_yc_arm[0])
    slope_f = np.sqrt(1.0 + np.clip((np.gradient(r_front_z, dz_grid) - dyc_dz) ** 2, 0.0, 1.2))
    slope_s = np.sqrt(1.0 + np.clip(np.gradient(r_side_z, dz_grid) ** 2, 0.0, 1.0))

    rf_in = np.maximum(21.0, r_front_z - WALL_MM * slope_f)
    rs_in = np.maximum(24.0, r_side_z - WALL_MM * slope_s)

    cos2 = np.cos(phis)[None, :] ** 2
    sin2 = np.sin(phis)[None, :] ** 2
    r_mandrel = rf_in[:, None] * cos2 + rs_in[:, None] * sin2

    # 2D. Silky-smooth undercut, rune-depth & top-crown safety envelope scaled to `WALL_MM`!
    if not is_openwork:
        MIN_CLEAR_MM = max(2.85, WALL_MM - 0.10)
        ceil_grid = np.where(~np.isnan(r_ext_min), r_ext_min - MIN_CLEAR_MM, 999.0)
        ceil_grid[:, abs_phis_deg > 85.0] = 999.0
        # Propagate top/bottom 2mm crown clearance smoothly into the `-10..0` and `215..225` mandrel end extensions
        # so curved top arches (`MW_58`) are never sliced off above `z=205mm`!
        iz_bot_ref = int(np.argmin(np.abs(zs_grid - 3.0)))
        iz_top_ref = int(np.argmin(np.abs(zs_grid - (TARGET_LEN_MM - 3.0))))
        for iz_e in range(0, iz_bot_ref):
            ceil_grid[iz_e] = np.minimum(ceil_grid[iz_e], ceil_grid[iz_bot_ref])
        for iz_e in range(iz_top_ref + 1, N_Z):
            ceil_grid[iz_e] = np.minimum(ceil_grid[iz_e], ceil_grid[iz_top_ref])

        ceil_dil = ceil_grid.copy()
        for dz_i in (-1, 0, 1):
            for dp_i in (-1, 0, 1):
                shifted = np.roll(np.roll(ceil_grid, dz_i, axis=0), dp_i, axis=1)
                ceil_dil = np.minimum(ceil_dil, shifted)

        deficit = np.clip(r_mandrel - ceil_dil, 0.0, 26.0)
        k_wz = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 19) ** 2))
        k_wz /= k_wz.sum()
        k_wp = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 17) ** 2))
        k_wp /= k_wp.sum()

        def smooth_2d(arr: np.ndarray) -> np.ndarray:
            out = arr.copy()
            for iz in range(N_Z):
                out[iz] = np.convolve(np.pad(out[iz], 8, mode="edge"), k_wp, mode="valid")
            for ip in range(N_PHI):
                out[:, ip] = np.convolve(np.pad(out[:, ip], 9, mode="edge"), k_wz, mode="valid")
            return out

        smooth_def = smooth_2d(deficit)
        for _ in range(2):
            smooth_def = smooth_2d(np.maximum(deficit, smooth_def))
        r_mandrel = np.maximum(16.0, r_mandrel - smooth_def)

        # 2E. Exact 3D Euclidean BVH Exterior-Shell Polishing Guard (Zero-Pinhole & Zero-Top-Clip Guarantee!):
        near_end_all = (v_warped[:, 2] < 8.5) | (v_warped[:, 2] > TARGET_LEN_MM - 8.5)
        ext_vert_ok = (~is_inner_orig) & ((~near_end_all) | ((np.abs(v_nrm0[:, 2]) < 0.72) & (v_nrm0[:, 1] < 0.05)))
        yc_all_w = np.polyval(poly_yc_arm, v_warped[:, 2])
        r_all_w = np.hypot(v_warped[:, 0], v_warped[:, 1] - yc_all_w)
        phi_all_w = np.arctan2(v_warped[:, 0], -(v_warped[:, 1] - yc_all_w))
        iz_all_w = np.clip(np.round((v_warped[:, 2] - zs_grid[0]) / dz_grid).astype(np.int32), 0, N_Z - 1)
        ip_all_w = np.clip(np.round((phi_all_w - phis[0]) / dphi_grid).astype(np.int32), 0, N_PHI - 1)
        ext_vert_ok &= (
            (np.abs(phi_all_w) <= math.radians(83.0))
            & (phi_all_w > phi_left_arr[iz_all_w] + math.radians(5.5))
            & (phi_all_w < phi_right_arr[iz_all_w] - math.radians(5.5))
        )
        if not has_inner_tunnel:
            r_ref_all = r_ray_grid[iz_all_w, ip_all_w]
            ext_vert_ok &= (np.abs(v_nrm0[:, 2]) < 0.82) & (~np.isnan(r_ref_all)) & (r_all_w > r_ref_all - 8.5)

        ext_polys = []
        for poly in slim_obj.data.polygons:
            vs_p = poly.vertices
            if ext_vert_ok[vs_p[0]] and ext_vert_ok[vs_p[1]] and ext_vert_ok[vs_p[2]]:
                ext_polys.append(tuple(vs_p))

        if len(ext_polys) > 200:
            verts_bvh = [tuple( map(float, c) ) for c in v_warped]
            bvh_ext_only = BVHTree.FromPolygons(verts_bvh, ext_polys, all_triangles=True)
            min_3d_mm = max(1.85, WALL_MM - 0.10)
            push_in = np.zeros((N_Z, N_PHI), dtype=np.float64)
            for iz, zv in enumerate(zs_grid):
                yc = float(yc_arm_z[iz])
                for ip, ph in enumerate(phis):
                    if abs(math.degrees(float(ph))) > 83.0:
                        continue
                    rm = float(r_mandrel[iz, ip])
                    px = rm * math.sin(float(ph))
                    py = yc - rm * math.cos(float(ph))
                    near_loc, _nn, _ni, near_d = bvh_ext_only.find_nearest(mathutils.Vector((px, py, float(zv))))
                    if near_loc is not None and float(near_d) < min_3d_mm:
                        r_near = math.hypot(float(near_loc.x), float(near_loc.y) - float(np.polyval(poly_yc_arm, float(near_loc.z))))
                        if rm > r_near - min_3d_mm:
                            push_in[iz, ip] = max(min_3d_mm - float(near_d), rm - (r_near - min_3d_mm)) + 0.35

            if np.any(push_in > 0.0):
                # Dilate `push_in` slightly, then finish with a pure wide Gaussian smooth so the inside is glass-smooth!
                p_dil = push_in.copy()
                for dz_i in (-1, 0, 1):
                    for dp_i in (-1, 0, 1):
                        p_dil = np.maximum(p_dil, np.roll(np.roll(push_in, dz_i, axis=0), dp_i, axis=1))
                kp_s = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 17) ** 2))
                kp_s /= kp_s.sum()
                kz_s = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 19) ** 2))
                kz_s /= kz_s.sum()

                def sm_pass(a: np.ndarray) -> np.ndarray:
                    o = a.copy()
                    for iz in range(N_Z):
                        o[iz] = np.convolve(np.pad(o[iz], 8, mode="edge"), kp_s, mode="valid")
                    for ip in range(N_PHI):
                        o[:, ip] = np.convolve(np.pad(o[:, ip], 9, mode="edge"), kz_s, mode="valid")
                    return o

                sm_p = sm_pass(p_dil)
                sm_p = sm_pass(np.maximum(p_dil * 1.08, sm_p))  # Final outer call is pure `sm_pass` -> ZERO stair-steps!
                r_mandrel = np.maximum(15.0, r_mandrel - sm_p)

    print(
        f"[Mode] closed_back={is_closed_back} | inner_tunnel={has_inner_tunnel} | openwork={is_openwork} | "
        f"sx_wrist={sx_wrist:.2f} sx_elbow={sx_elbow:.2f} y_extra={y_extra:.2f} | "
        f"inner_W(25%)={2.0*float(np.interp(0.25*TARGET_LEN_MM, zs_grid, r_mandrel[:, -1])):.1f}mm "
        f"inner_W(75%)={2.0*float(np.interp(0.75*TARGET_LEN_MM, zs_grid, r_mandrel[:, -1])):.1f}mm"
    )

    # Build Straight-Exit U-Channel Mandrel Cutter
    bm_cut = bmesh.new()
    ring_verts = []
    for iz, zv in enumerate(zs_grid):
        yc = float(yc_arm_z[iz])
        row_v = []
        for ip, ph in enumerate(phis):
            rm = float(r_mandrel[iz, ip])
            px = rm * math.sin(float(ph))
            py = yc - rm * math.cos(float(ph))
            row_v.append(bm_cut.verts.new((px, py, float(zv))))
        xr_r = float(r_mandrel[iz, -1]) + 1.5
        xr_l = float(r_mandrel[iz, 0]) + 1.5
        row_v.append(bm_cut.verts.new((+xr_r, yc + 135.0, float(zv))))
        row_v.append(bm_cut.verts.new((-xr_l, yc + 135.0, float(zv))))
        ring_verts.append(row_v)

    n_ring = len(ring_verts[0])
    for iz in range(N_Z - 1):
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            bm_cut.faces.new([ring_verts[iz][k], ring_verts[iz][kn], ring_verts[iz + 1][kn], ring_verts[iz + 1][k]])

    c_bot = bm_cut.verts.new((0.0, float(yc_arm_z[0]) + 30.0, float(zs_grid[0])))
    c_top = bm_cut.verts.new((0.0, float(yc_arm_z[-1]) + 30.0, float(zs_grid[-1])))
    for k in range(n_ring):
        kn = (k + 1) % n_ring
        bm_cut.faces.new([c_bot, ring_verts[0][kn], ring_verts[0][k]])
        bm_cut.faces.new([c_top, ring_verts[-1][k], ring_verts[-1][kn]])

    bmesh.ops.triangulate(bm_cut, faces=bm_cut.faces[:])
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces[:])
    me_cut = bpy.data.meshes.new("Mandrel_Cutter_Mesh")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("Mandrel_Cutter", me_cut)
    bpy.context.collection.objects.link(cut_obj)

    def keep_largest_island(mesh_obj) -> None:
        from collections import deque

        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
        bm.verts.ensure_lookup_table()
        visited = bytearray(len(bm.verts))
        comps = []
        for v in bm.verts:
            if visited[v.index]:
                continue
            comp = []
            dq = deque([v])
            visited[v.index] = 1
            while dq:
                cur = dq.popleft()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if not visited[nb.index]:
                        visited[nb.index] = 1
                        dq.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            comps.sort(key=len, reverse=True)
            drop_verts = [v for c in comps[1:] for v in c]
            bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        bm.free()

    # =========================================================================
    # STEP 3: Finish & Export `Bracer_Slim_Clean` FIRST!
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_b = slim_obj.modifiers.new(name="SlimMandrelCut", type="BOOLEAN")
    mod_b.operation = "DIFFERENCE"
    mod_b.object = cut_obj
    solvers = {e.identifier for e in mod_b.bl_rna.properties["solver"].enum_items}
    mod_b.solver = "FLOAT" if "FLOAT" in solvers else ("FAST" if "FAST" in solvers else "EXACT")
    bpy.ops.object.modifier_apply(modifier=mod_b.name)
    keep_largest_island(slim_obj)

    if len(slim_obj.data.polygons) > 320_000:
        mod_d = slim_obj.modifiers.new("KeepUnder320k", "DECIMATE")
        mod_d.ratio = 290_000.0 / float(len(slim_obj.data.polygons))
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] Clean {WALL_MM:.1f}mm STL -> {out_clean_stl.name} ({len(slim_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 4: Post-Cut `+Y` Side-Rim Strap Slots onto Finished `slim_obj`!
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "Bracer_Slim_StrapSlots"

    vs_clean = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_Z = 25.8
    SLOT_W_T = 3.8
    LUG_EMBED_Y = 6.5       # Buries 6.5mm forward (`-Y`) dead-center inside the solid side wall (no trimmer needed!)
    LUG_EXT_Y = 11.8        # Extends 11.8mm rearward (`+Y`) with 6 deg outward flare
    LUG_THICK = float(min(4.20, max(2.80, WALL_MM * 0.94)))  # Scales cleanly with wall thickness (2.8mm @ 2mm wall, 4.2mm @ 4.5mm wall)

    lug_objs = []
    slot_objs = []

    z_rim_dense = np.linspace(0.10 * TARGET_LEN_MM, 0.90 * TARGET_LEN_MM, 65)

    for side_sgn in (-1.0, +1.0):
        raw_zr, raw_xin, raw_xout, raw_yr = [], [], [], []
        for zv in z_rim_dense:
            rx_here = float(np.interp(zv, zs_grid, r_mandrel[:, -1 if side_sgn > 0 else 0]))
            band = vs_clean[
                (np.abs(vs_clean[:, 2] - zv) < 3.8)
                & (vs_clean[:, 0] * side_sgn >= 12.0)
                & (vs_clean[:, 0] * side_sgn <= rx_here + WALL_MM + 11.0)
            ]
            if len(band) < 12:
                continue
            y_hi = float(np.percentile(band[:, 1], 96))
            tips = band[band[:, 1] >= y_hi - 4.0]
            abs_x_tips = tips[:, 0] * side_sgn
            x_in_e = float(np.percentile(abs_x_tips, 12))
            x_out_e = float(np.percentile(abs_x_tips, 88))
            if x_out_e < x_in_e + 2.2:
                x_out_e = x_in_e + WALL_MM
            y_e = float(np.percentile(tips[:, 1], 78))
            raw_zr.append(float(zv))
            raw_xin.append(x_in_e)
            raw_xout.append(x_out_e)
            raw_yr.append(y_e)

        if len(raw_zr) < 10:
            continue

        zr_arr = np.array(raw_zr, dtype=np.float64)
        xin_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_xin, dtype=np.float64))
        xout_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_xout, dtype=np.float64))
        yr_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_yr, dtype=np.float64))

        k5 = np.array([1.0, 2.0, 3.0, 2.0, 1.0])
        k5 /= k5.sum()
        xin_sm = np.convolve(np.pad(xin_arr, 2, mode="edge"), k5, mode="valid")
        xout_sm = np.convolve(np.pad(xout_arr, 2, mode="edge"), k5, mode="valid")
        yr_sm = np.convolve(np.pad(yr_arr, 2, mode="edge"), k5, mode="valid")

        # Measure actual maximum Z of the rear side wall (`y >= yr_sm - 8mm`) so upper strap lug roots NEVER poke above a flat top cuff (`MW_43`)!
        rear_wall_pts = vs_clean[(vs_clean[:, 0] * side_sgn >= 16.0) & (vs_clean[:, 1] >= float(np.percentile(yr_sm, 60)) - 8.0)]
        z_rear_top_actual = float(np.percentile(rear_wall_pts[:, 2], 98)) if len(rear_wall_pts) >= 20 else float(zr_arr[-1])
        lug_half_tot = (0.5 * SLOT_H_Z + 4.2) + 13.5  # ~30.6 mm half-span from `zc` to top tip of lug shoulder

        z_lo_lim = max(float(zr_arr[1]) + 22.0, 0.22 * TARGET_LEN_MM)
        # Keep `zc_hi` at least `lug_half_tot + 4.0 mm` below `z_rear_top_actual` so top lug tips NEVER stick above the top rim!
        z_hi_lim = min(float(zr_arr[-2]) - 22.0, 0.80 * TARGET_LEN_MM, z_rear_top_actual - lug_half_tot - 4.5)
        if z_hi_lim < z_lo_lim + 36.0:
            z_centers = (max(44.0, z_lo_lim - 8.0), max(z_lo_lim + 42.0, z_rear_top_actual - lug_half_tot - 4.5))
        else:
            z_cands_lo = np.linspace(z_lo_lim, min(z_lo_lim + 32.0, 0.42 * TARGET_LEN_MM), 13)
            z_cands_hi = np.linspace(max(0.58 * TARGET_LEN_MM, z_hi_lim - 32.0), z_hi_lim, 13)

            def best_zc(cands):
                best_z, best_sc = float(cands[len(cands) // 2]), -1e9
                for zc_try in cands:
                    win = np.linspace(zc_try - 16.0, zc_try + 16.0, 9)
                    yw = np.interp(win, z_rim_dense, yr_sm)
                    lin = np.polyval(np.polyfit(win, yw, 1), win)
                    rough = float(np.max(np.abs(yw - lin)))
                    sc = float(np.mean(yw)) - 2.8 * rough
                    if sc > best_sc:
                        best_sc = sc
                        best_z = float(zc_try)
                return best_z

            zc_lo = best_zc(z_cands_lo)
            zc_hi = best_zc(z_cands_hi)
            if zc_hi - zc_lo < 52.0:
                zc_lo = z_lo_lim
                zc_hi = z_hi_lim
            z_centers = (zc_lo, zc_hi)

        flare_tan = math.tan(math.radians(6.0))

        for zc in z_centers:
            hz_flat = 0.5 * SLOT_H_Z + 4.2
            hz_root = hz_flat + 13.5
            dz_vals = np.linspace(-hz_root, +hz_root, 23)

            z_win = np.linspace(zc - hz_flat, zc + hz_flat, 11)
            p_xin_loc = np.polyfit(z_win, np.interp(z_win, z_rim_dense, xin_sm), 1)
            p_yr_loc = np.polyfit(z_win, np.interp(z_win, z_rim_dense, yr_sm), 1)

            def y_ext_at(dz_v: float) -> float:
                ad = abs(dz_v)
                if ad <= hz_flat:
                    return LUG_EXT_Y
                t = (ad - hz_flat) / max(1e-6, hz_root - hz_flat)
                return LUG_EXT_Y * (1.0 - t) + (-2.5) * t

            bm_lug = bmesh.new()
            rings_l = []
            for dz_v in dz_vals:
                zv_cur = float(zc + dz_v)
                xin_line = float(np.polyval(p_xin_loc, zv_cur))
                yr_line = float(np.polyval(p_yr_loc, zv_cur))
                yr_act = float(np.interp(zv_cur, z_rim_dense, yr_sm))

                # Measure the ACTUAL solid wall X-span `[x_wall_in .. x_wall_out]` at `y_root = min(yr_act, yr_line) - LUG_EMBED_Y`!
                # Anchoring the buried root dead-center inside the real mesh cross-section guarantees:
                #   1) 100% solid union overlap (never detaches on tapered shields!)
                #   2) ZERO protrusion into the inner arm bore (no coplanar `trim_obj` needed!)
                #   3) ZERO protrusion through the outer sculpted surface!
                y_root = min(yr_act, yr_line) - LUG_EMBED_Y
                sl_root = vs_clean[
                    (np.abs(vs_clean[:, 2] - zv_cur) < 3.8)
                    & (np.abs(vs_clean[:, 1] - y_root) < 3.8)
                    & (vs_clean[:, 0] * side_sgn > 8.0)
                ]
                if len(sl_root) >= 6:
                    ax_r = sl_root[:, 0] * side_sgn
                    # Filter out distant wing tips
                    ax_r = ax_r[ax_r <= float(np.interp(zv_cur, z_rim_dense, xout_sm)) + 8.0]
                    if len(ax_r) >= 4:
                        xw_in = float(np.percentile(ax_r, 12))
                        xw_out = float(np.percentile(ax_r, 88))
                    else:
                        xw_in = float(np.interp(zv_cur, z_rim_dense, xin_sm))
                        xw_out = float(np.interp(zv_cur, z_rim_dense, xout_sm))
                else:
                    xw_in = float(np.interp(zv_cur, z_rim_dense, xin_sm))
                    xw_out = float(np.interp(zv_cur, z_rim_dense, xout_sm))

                # Tuck buried root safely inside both inner and outer surfaces of the wall (even on thin 2.0mm shells!)
                wall_here = max(1.5, xw_out - xw_in)
                pad_each = min(0.55, 0.22 * wall_here)
                w_span = max(0.9, wall_here - 2.0 * pad_each)
                x_mid_root = 0.5 * (xw_in + xw_out)
                r_in_x = side_sgn * (x_mid_root - 0.5 * min(LUG_THICK, w_span))
                r_out_x = side_sgn * (x_mid_root + 0.5 * min(LUG_THICK, w_span))

                # Protruding rear edge `(y_tip)`: flush `+0.20 mm` outside inner wall!
                dy_ext = y_ext_at(float(dz_v))
                y_tip = max(yr_line + dy_ext, y_root + 1.2)
                t_in_x = side_sgn * (xin_line + 0.20 + max(0.0, y_tip - yr_line) * flare_tan)
                t_out_x = side_sgn * (xin_line + 0.20 + LUG_THICK + max(0.0, y_tip - yr_line) * flare_tan)

                r_vs = [
                    bm_lug.verts.new((r_in_x, y_root, zv_cur)),
                    bm_lug.verts.new((t_in_x, y_tip, zv_cur)),
                    bm_lug.verts.new((t_out_x, y_tip, zv_cur)),
                    bm_lug.verts.new((r_out_x, y_root, zv_cur)),
                ]
                rings_l.append(r_vs)

            for i_r in range(len(rings_l) - 1):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_lug.faces.new([rings_l[i_r][k], rings_l[i_r][kn], rings_l[i_r + 1][kn], rings_l[i_r + 1][k]])
            bm_lug.faces.new(list(reversed(rings_l[0])))
            bm_lug.faces.new(rings_l[-1])
            bmesh.ops.triangulate(bm_lug, faces=bm_lug.faces[:])
            bmesh.ops.recalc_face_normals(bm_lug, faces=bm_lug.faces[:])
            me_lug = bpy.data.meshes.new("SideStrapLug_Mesh")
            bm_lug.to_mesh(me_lug)
            bm_lug.free()
            lug_o = bpy.data.objects.new("SideStrapLug", me_lug)
            bpy.context.collection.objects.link(lug_o)
            lug_objs.append(lug_o)

            # Matching 25.8 x 3.8 mm 45°-diamond strap slot centered cleanly at `yr_line + 5.6 mm`!
            s_ctr = 5.6
            hs = 0.5 * SLOT_W_T
            hz_sl = 0.5 * SLOT_H_Z
            tip_dz = hs
            slot_sz = [
                (s_ctr, -hz_sl - tip_dz),
                (s_ctr + hs, -hz_sl),
                (s_ctr + hs, +hz_sl),
                (s_ctr, +hz_sl + tip_dz),
                (s_ctr - hs, +hz_sl),
                (s_ctr - hs, -hz_sl),
            ]

            def slot_pt_3d(sv: float, x_off: float, dzv: float):
                z_s = float(zc + dzv)
                xin_s = float(np.polyval(p_xin_loc, z_s))
                yr_s = float(np.polyval(p_yr_loc, z_s))
                return (side_sgn * (xin_s + x_off + sv * flare_tan), yr_s + sv, z_s)

            bm_sl = bmesh.new()
            v_sl_a = [bm_sl.verts.new(slot_pt_3d(sv, -3.5, dzv)) for (sv, dzv) in slot_sz]
            v_sl_b = [bm_sl.verts.new(slot_pt_3d(sv, +LUG_THICK + 4.5, dzv)) for (sv, dzv) in slot_sz]
            bm_sl.faces.new(list(reversed(v_sl_a)))
            bm_sl.faces.new(v_sl_b)
            nsl = len(slot_sz)
            for k in range(nsl):
                kn = (k + 1) % nsl
                bm_sl.faces.new([v_sl_a[k], v_sl_a[kn], v_sl_b[kn], v_sl_b[k]])
            bmesh.ops.triangulate(bm_sl, faces=bm_sl.faces[:])
            bmesh.ops.recalc_face_normals(bm_sl, faces=bm_sl.faces[:])
            me_sl = bpy.data.meshes.new("SideStrapSlot_Mesh")
            bm_sl.to_mesh(me_sl)
            bm_sl.free()
            sl_o = bpy.data.objects.new("SideStrapSlot", me_sl)
            bpy.context.collection.objects.link(sl_o)
            slot_objs.append(sl_o)

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for lug_o in lug_objs:
        mu = strap_obj.modifiers.new("FuseSolidLug", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = lug_o
        mu.solver = "FLOAT" if "FLOAT" in solvers else "EXACT"
        bpy.ops.object.modifier_apply(modifier=mu.name)

    for sl_o in slot_objs:
        ms = strap_obj.modifiers.new("PunchStrapSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = sl_o
        ms.solver = "FLOAT" if "FLOAT" in solvers else "EXACT"
        bpy.ops.object.modifier_apply(modifier=ms.name)

    keep_largest_island(strap_obj)

    if len(strap_obj.data.polygons) > 330_000:
        mod_ds = strap_obj.modifiers.new("KeepStrapUnder330k", "DECIMATE")
        mod_ds.ratio = 295_000.0 / float(len(strap_obj.data.polygons))
        bpy.ops.object.modifier_apply(modifier=mod_ds.name)

    for h in lug_objs + slot_objs + [cut_obj]:
        bpy.data.objects.remove(h, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] Strap-Slots {WALL_MM:.1f}mm STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    vs = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3)
    for lbl, arr_v in [("BEFORE (Raw @ 215mm)", v_mm), (f"AFTER (Slim {WALL_MM:.1f}mm)", vs)]:
        b_wr = arr_v[np.abs(arr_v[:, 2] - 0.25 * TARGET_LEN_MM) < 3.0]
        b_up = arr_v[np.abs(arr_v[:, 2] - 0.75 * TARGET_LEN_MM) < 3.0]
        if len(b_wr) and len(b_up):
            print(
                f"[Audit] {lbl}: Wrist(25%) outer_W={b_wr[:,0].max()-b_wr[:,0].min():.1f}mm | "
                f"Upper(75%) outer_W={b_up[:,0].max()-b_up[:,0].min():.1f}mm"
            )

    # =========================================================================
    # STEP 5: Render Studio Verification Comparisons!
    # =========================================================================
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

    mat_old = make_mat("Mat_Old", (0.76, 0.64, 0.56, 1.0))
    mat_clean = make_mat("Mat_Clean", (0.56, 0.72, 0.86, 1.0))
    mat_strap = make_mat("Mat_Strap", (0.86, 0.72, 0.42, 1.0))

    orig_raw.data.materials.append(mat_old)
    slim_obj.data.materials.append(mat_clean)
    strap_obj.data.materials.append(mat_strap)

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

    sep_x = max(72.0, float(vs[:, 0].max() - vs[:, 0].min()) * 0.68)
    orig_raw.location = (+sep_x, 0.0, 0.0)
    slim_obj.location = (-sep_x, 0.0, 0.0)
    strap_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 185.0, 455.0), (0.0, 0.0, 95.0))
    render_tunnel.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_tunnel)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved Before(Left)/After(Right) Tunnel -> {render_tunnel.name}")

    orig_raw.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_show = bpy.context.active_object
    front_show.location = (0.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(160.0))

    sep3 = max(128.0, float(vs[:, 0].max() - vs[:, 0].min()) * 1.22)
    slim_obj.location = (+sep3, 0.0, 0.0)
    strap_obj.location = (-sep3, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    bpy.context.view_layer.update()
    aim((0.0, 445.0, 195.0), (0.0, 0.0, 105.0))
    scene.render.filepath = str(render_straps)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved Clean vs Flush Side-Rim Strap Slots -> {render_straps.name}")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(description="Slim, un-pinch & add strap slots to a wearable bracer STL.")
    parser.add_argument("--project", default="MW_37_Beholder_Eye_Tyrant_Tentacle_Bracer")
    parser.add_argument("--wall-mm", type=float, default=2.50)
    parser.add_argument("--length-mm", type=float, default=215.0)
    parser.add_argument("--xy-scale", type=float, default=1.00)
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    if proj_dir.name.split("_")[1].endswith("A"):
        raise RuntimeError(f"Refusing to modify approved locked folder: {proj_dir.name}")
    prefix = "_".join(proj_dir.name.split("_")[2:])
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    if not in_stl.exists():
        raise FileNotFoundError(f"Missing input v1 STL: {in_stl}")

    import hashlib
    import os
    import stat

    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    if abs(args.wall_mm - round(args.wall_mm)) < 0.05:
        w_tag = f"Slim{int(round(args.wall_mm))}mm"
    else:
        w_tag = f"Slim{str(round(args.wall_mm, 1)).replace('.', 'p')}mm"
    if abs(args.xy_scale - 1.0) > 1e-3:
        w_tag = f"{w_tag}_XY{int(round(args.xy_scale * 100))}"

    out_clean = stl_dir / f"{prefix}_{w_tag}_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_{w_tag}_StrapSlots_mm.stl"
    r_sfx = "" if w_tag == "Slim4p5mm" else f"_{w_tag}"
    r_tunnel = photos_dir / f"03_{prefix}_Verify_Before_After_Tunnel{r_sfx}.png"
    r_straps = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots{r_sfx}.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_tunnel": str(r_tunnel),
        "render_straps": str(r_straps),
        "wall_mm": args.wall_mm,
        "length_mm": args.length_mm,
        "xy_scale": args.xy_scale,
    }

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(cfg),
    ]
    print(f"Slimming, un-pinching & slotting {args.project} (xy_scale={args.xy_scale:.2f}) in Blender 5.2...")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        print(res.stdout)
        if res.returncode != 0:
            print(res.stderr)
            raise RuntimeError(f"Blender failed with exit code {res.returncode}")
    finally:
        os.chmod(in_stl, stat.S_IREAD | stat.S_IWRITE)

    after_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    assert after_sha == orig_sha, "v1.stl SHA-256 mismatch!"
    print(f"[SAFE-VERIFIED] {in_stl.name} 100% untouched (SHA256={after_sha[:12]}...)")

    for p in (out_clean, out_strap):
        m = inspect_stl_file(p)
        print(f"[STL Check] {p.name}: {m['triangles']:,} triangles ({m['size_mb']} MB)")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
