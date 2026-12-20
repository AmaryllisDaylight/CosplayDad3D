#!/usr/bin/env python3
r"""
Custom Surgical Polish for `MW_49_Druid_Living_Bark_Mushroom_Vine_Bracer` (`3.5 mm`)
====================================================================================
1. Shifts the top rim mushrooms (`z > 182 mm`, `y in [-25 .. +3 mm]`) smoothly `7.0 mm`
   forward (`-Y`) and `2.2 mm` onto the solid bark arch BEFORE coring the inner tunnel,
   so the mushrooms perch naturally forward on the rim instead of leaning out the back,
   while keeping the front oak leaves (`y < -28 mm`) 100% untouched!
2. Deletes the two overhanging rear stump-collar bumps (`z > 158 mm`, sticking out past
   the main trunk rear rim line `y_trunk(z)`) so the back top corners are 100% clean and
   flush right above the upper strap slots!
3. Exports updated `3.5 mm` Clean & Strap-Slots STLs (`*_Slim3p5mm_Clean_mm.stl` and
   `*_Slim3p5mm_StrapSlots_mm.stl`) while keeping `*_v1.stl` Read-Only & SHA-256 verified!
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import stat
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
    render_rear34 = Path(cfg["render_rear34"])

    TARGET_LEN_MM = 215.0
    WALL_MM = 3.50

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
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    orig_raw.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    orig_raw.data.update()

    v_nrm0 = np.empty(n_verts * 3, dtype=np.float64)
    orig_raw.data.vertices.foreach_get("normal", v_nrm0)
    v_nrm0 = v_nrm0.reshape(-1, 3)

    # Tag original inner tunnel via topological BFS
    from collections import deque

    z_slices_tag = np.linspace(6.0, TARGET_LEN_MM - 6.0, 42)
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

    has_inner_tunnel = len(z_tag_ok) >= 10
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
        & (v_mm[:, 2] > 25.0)
        & (v_mm[:, 2] < TARGET_LEN_MM - 35.0)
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

    # =========================================================================
    # STEP 1: Smooth Affine `(X, Y)` Wrist Widening + MUSHROOM FORWARD SHIFT!
    # =========================================================================
    s24 = v_mm[np.abs(v_mm[:, 2] - 0.24 * TARGET_LEN_MM) < 5.0]
    s75 = v_mm[np.abs(v_mm[:, 2] - 0.75 * TARGET_LEN_MM) < 5.0]
    raw_rx24 = float(np.percentile(np.abs(s24[:, 0]), 92))
    raw_rx75 = float(np.percentile(np.abs(s75[:, 0]), 92))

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
    poly_yfront = np.polyfit(uf_list, yf_list, 1)

    u_all = np.clip(v_mm[:, 2] / TARGET_LEN_MM, 0.0, 1.0)
    t_taper = np.clip(u_all / 0.75, 0.0, 1.0)
    w_wrist = 0.5 * (1.0 + np.cos(math.pi * t_taper))
    sx_z = sx_elbow + (sx_wrist - sx_elbow) * w_wrist

    raw_yspan = float(v_mm[:, 1].max() - v_mm[:, 1].min())
    y_extra = float(np.clip(80.0 / max(52.0, raw_yspan), 1.00, 1.14))
    sy_z = (1.0 + 0.65 * (sx_z - 1.0)) * y_extra
    yf_v = np.polyval(poly_yfront, u_all)

    v_warped = np.empty_like(v_mm)
    v_warped[:, 0] = v_mm[:, 0] * sx_z
    v_warped[:, 1] = yf_v + (v_mm[:, 1] - yf_v) * sy_z
    v_warped[:, 2] = v_mm[:, 2]

    # -------------------------------------------------------------------------
    # CUSTOM MW_49 MUSHROOM FORWARD NUDGE (`z >= 182.5 mm`):
    # Smoothly shift the rim mushrooms (`y in [-25 .. +2 mm]`, `z > 182.5 mm`)
    # `7.5 mm` forward (`-Y`) and gently onto the front/side bark arch so their
    # stems & caps perch solidly forward on the rim instead of leaning out the back!
    #   - Front oak leaves (`y < -27 mm`) stay untouched (`wy_front = 0`)!
    #   - Center/rear plug mushrooms (`y > +5 mm`) stay unshifted (`wy_back = 0`) so
    #     the arm-tunnel mandrel cores them out cleanly just like before!
    # -------------------------------------------------------------------------
    wz_mush = np.clip((v_warped[:, 2] - 182.5) / (188.5 - 182.5), 0.0, 1.0)
    wz_mush = wz_mush * wz_mush * (3.0 - 2.0 * wz_mush)  # C1 smoothstep in Z

    wy_front = np.clip((v_warped[:, 1] - (-27.5)) / ((-20.5) - (-27.5)), 0.0, 1.0)
    wy_front = wy_front * wy_front * (3.0 - 2.0 * wy_front)

    wy_back = 1.0 - np.clip((v_warped[:, 1] - 0.5) / (6.5 - 0.5), 0.0, 1.0)
    wy_back = wy_back * wy_back * (3.0 - 2.0 * wy_back)

    w_mush = wz_mush * wy_front * wy_back
    # Shift `7.8 mm` forward (`-Y`) + `1.8 mm` outward onto the curved bark shoulder (`sign(X)`)
    x_gentle_out = np.tanh(v_warped[:, 0] / 12.0) * 1.8
    v_warped[:, 1] -= 7.8 * w_mush
    v_warped[:, 0] += x_gentle_out * w_mush

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    slim_obj = bpy.context.active_object
    slim_obj.name = "Bracer_Slim_Clean"

    slim_obj.data.vertices.foreach_set("co", v_warped.astype(np.float32).ravel())
    slim_obj.data.update()

    # =========================================================================
    # STEP 2: Build Smooth `3.50 mm` Inner Mandrel Cutter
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

    # Fit `poly_yc_arm` across the main bark trunk `[18% .. 76%]` (below the flared stump cap!)
    mask_trunk_tag = np.array(z_tag_ok) <= 165.0
    zt_sub = np.array(z_tag_ok)[mask_trunk_tag]
    yct_sub = np.array(yc_tag_list)[mask_trunk_tag]
    u_tag = np.clip(zt_sub / TARGET_LEN_MM, 0.0, 1.0)
    tt = np.clip(u_tag / 0.75, 0.0, 1.0)
    sx_t = sx_elbow + (sx_wrist - sx_elbow) * (0.5 * (1.0 + np.cos(math.pi * tt)))
    sy_t = (1.0 + 0.65 * (sx_t - 1.0)) * y_extra
    yf_t = np.polyval(poly_yfront, u_tag)
    yc_warped_pts = yf_t + (yct_sub - yf_t) * sy_t
    poly_yc_arm = np.polyfit(zt_sub, yc_warped_pts, 1)
    yc_arm_z = np.polyval(poly_yc_arm, zs_grid)

    r_ray_grid = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    phi_left_arr = np.full(N_Z, math.radians(-88.0), dtype=np.float64)
    phi_right_arr = np.full(N_Z, math.radians(+88.0), dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, 3.0, 184.0))  # Sample outer trunk barrel up to stump rim (184mm) so mushrooms above aren't treated as barrel radius!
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
        if len(hits_ip) >= 8:
            phi_left_arr[iz] = float(phis[hits_ip[1]])
            phi_right_arr[iz] = float(phis[hits_ip[-2]])

    r_ext_min = r_ray_grid.copy()
    # Keep exterior bark protection up to `z = 185.5 mm` (below mushroom stems!) so the mandrel cores
    # a clean smooth vertical tunnel up through the stump cap right behind the forward-shifted mushrooms!
    ext_mask = (~is_inner_orig) & (v_warped[:, 2] > 6.0) & (v_warped[:, 2] < 185.0) & (np.abs(v_nrm0[:, 2]) < 0.78)
    v_ext = v_warped[ext_mask]
    nrm_ext = v_nrm0[ext_mask]
    yc_ext = np.polyval(poly_yc_arm, v_ext[:, 2])
    r_ext_v = np.hypot(v_ext[:, 0], v_ext[:, 1] - yc_ext)
    phi_ext_v = np.arctan2(v_ext[:, 0], -(v_ext[:, 1] - yc_ext))

    iz_ext = np.clip(np.round((v_ext[:, 2] - zs_grid[0]) / dz_grid).astype(np.int32), 0, N_Z - 1)
    ip_ext = np.clip(np.round((phi_ext_v - phis[0]) / dphi_grid).astype(np.int32), 0, N_PHI - 1)

    not_rear_rim_shelf = (np.abs(phi_ext_v) <= math.radians(68.0)) | (nrm_ext[:, 1] < 0.18)
    interior_ang = not_rear_rim_shelf & (np.abs(phi_ext_v) <= math.radians(85.0))
    rin_w = np.interp(v_ext[:, 2], z_tag_ok, rin_tag_list) * sx_z[ext_mask]
    valid_ext = interior_ang & (r_ext_v > rin_w + 0.7)

    for iz_i, ip_i, rv_i in zip(iz_ext[valid_ext], ip_ext[valid_ext], r_ext_v[valid_ext]):
        cur = r_ext_min[iz_i, ip_i]
        if np.isnan(cur) or rv_i < cur:
            r_ext_min[iz_i, ip_i] = rv_i

    rf_samples, rs_samples, z_valid_f, z_valid_s = [], [], [], []
    for iz, zv in enumerate(zs_grid):
        if zv < 0.16 * TARGET_LEN_MM or zv > 176.0:
            continue
        row_f = r_ext_min[iz]
        f_vals = row_f[(abs_phis_deg <= 36.0) & (~np.isnan(row_f))]
        if len(f_vals) >= 5:
            z_valid_f.append(float(zv))
            rf_samples.append(float(np.percentile(f_vals, 14)))
        sl_z = v_warped[np.abs(v_warped[:, 2] - zv) < 3.5]
        if len(sl_z) >= 30:
            z_valid_s.append(float(zv))
            rs_samples.append(float(np.clip(np.percentile(np.abs(sl_z[:, 0]), 86), 31.0, 60.0)))

    poly_rf = np.polyfit(z_valid_f, rf_samples, 1)  # Linear trunk cone keeps top rim crisp & wide right behind the mushrooms!
    poly_rs = np.polyfit(z_valid_s, rs_samples, 1)

    r_front_z = np.clip(np.polyval(poly_rf, zs_grid), 28.0, 62.0)
    r_side_z = np.clip(np.polyval(poly_rs, zs_grid), 30.0, 60.0)

    dyc_dz = float(poly_yc_arm[0])
    slope_f = np.sqrt(1.0 + np.clip((np.gradient(r_front_z, dz_grid) - dyc_dz) ** 2, 0.0, 1.2))
    slope_s = np.sqrt(1.0 + np.clip(np.gradient(r_side_z, dz_grid) ** 2, 0.0, 1.0))

    rf_in = np.maximum(21.0, r_front_z - WALL_MM * slope_f)
    rs_in = np.maximum(24.0, r_side_z - WALL_MM * slope_s)

    cos2 = np.cos(phis)[None, :] ** 2
    sin2 = np.sin(phis)[None, :] ** 2
    r_mandrel = rf_in[:, None] * cos2 + rs_in[:, None] * sin2

    MIN_CLEAR_MM = WALL_MM - 0.10
    ceil_grid = np.where(~np.isnan(r_ext_min), r_ext_min - MIN_CLEAR_MM, 999.0)
    ceil_grid[:, abs_phis_deg > 85.0] = 999.0
    ceil_grid[zs_grid > 185.0, :] = 999.0

    ceil_dil = ceil_grid.copy()
    for dz_i in (-1, 0, 1):
        for dp_i in (-1, 0, 1):
            ceil_dil = np.minimum(ceil_dil, np.roll(np.roll(ceil_grid, dz_i, axis=0), dp_i, axis=1))

    deficit = np.clip(r_mandrel - ceil_dil, 0.0, 24.0)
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

    # Build U-Channel Mandrel Cutter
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

    solvers = {"FLOAT", "EXACT"}
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_b = slim_obj.modifiers.new(name="SlimMandrelCut", type="BOOLEAN")
    mod_b.operation = "DIFFERENCE"
    mod_b.object = cut_obj
    avail_solvers = {e.identifier for e in mod_b.bl_rna.properties["solver"].enum_items}
    use_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"
    mod_b.solver = use_solver
    bpy.ops.object.modifier_apply(modifier=mod_b.name)
    keep_largest_island(slim_obj)

    # =========================================================================
    # STEP 3B: DELETE THE TWO OVERHANGING TOP-REAR BUMPS (`z > 152 mm`)!
    # =========================================================================
    # Measure the natural straight rear rim line `y_trunk_rim(z)` along the main bark trunk (`z in [75 .. 154 mm]`),
    # extrapolate it cleanly to the top (`z = 220 mm`), and shave off everything sticking out behind it (`+Y`)!
    vs_tmp = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs_tmp)
    vs_tmp = vs_tmp.reshape(-1, 3)

    zt_samples = np.linspace(75.0, 152.0, 17)
    zt_ok, yt_ok = [], []
    for zt_v in zt_samples:
        sl_t = vs_tmp[np.abs(vs_tmp[:, 2] - zt_v) < 3.0]
        if len(sl_t) >= 20:
            zt_ok.append(float(zt_v))
            yt_ok.append(float(np.percentile(sl_t[:, 1], 98)))
    poly_y_trunk = np.polyfit(zt_ok, yt_ok, 1)

    # Build a clean tilted half-space cutter block starting at `z = 148 mm` that shaves `y > poly_y_trunk(z)` flush!
    bm_bump = bmesh.new()
    z_b0, z_b1 = 148.0, 225.0
    y_b0 = float(np.polyval(poly_y_trunk, z_b0)) - 0.3
    y_b1 = float(np.polyval(poly_y_trunk, z_b1)) - 0.3
    vb = [
        bm_bump.verts.new((-85.0, y_b0, z_b0)),
        bm_bump.verts.new((+85.0, y_b0, z_b0)),
        bm_bump.verts.new((+85.0, +95.0, z_b0)),
        bm_bump.verts.new((-85.0, +95.0, z_b0)),
        bm_bump.verts.new((-85.0, y_b1, z_b1)),
        bm_bump.verts.new((+85.0, y_b1, z_b1)),
        bm_bump.verts.new((+85.0, +95.0, z_b1)),
        bm_bump.verts.new((-85.0, +95.0, z_b1)),
    ]
    for f_idx in [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]:
        bm_bump.faces.new([vb[i] for i in f_idx])
    bmesh.ops.triangulate(bm_bump, faces=bm_bump.faces[:])
    bmesh.ops.recalc_face_normals(bm_bump, faces=bm_bump.faces[:])
    me_bump = bpy.data.meshes.new("RearBumpShaver_Mesh")
    bm_bump.to_mesh(me_bump)
    bm_bump.free()
    bump_obj = bpy.data.objects.new("RearBumpShaver", me_bump)
    bpy.context.collection.objects.link(bump_obj)

    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_shave = slim_obj.modifiers.new("DeleteRearTopBumps", "BOOLEAN")
    mod_shave.operation = "DIFFERENCE"
    mod_shave.object = bump_obj
    mod_shave.solver = use_solver
    bpy.ops.object.modifier_apply(modifier=mod_shave.name)
    keep_largest_island(slim_obj)
    bpy.data.objects.remove(bump_obj, do_unlink=True)

    if len(slim_obj.data.polygons) > 320_000:
        mod_d = slim_obj.modifiers.new("KeepUnder320k", "DECIMATE")
        mod_d.ratio = 290_000.0 / float(len(slim_obj.data.polygons))
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] Clean 3.5mm STL -> {out_clean_stl.name} ({len(slim_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 4: Attach Flush 1-Inch Strap Slots onto Trimmed `slim_obj`!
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
    LUG_EMBED_Y = 6.5
    LUG_EXT_Y = 11.8
    LUG_THICK = float(min(4.20, max(2.80, WALL_MM * 0.94)))

    lug_objs = []
    slot_objs = []
    z_rim_dense = np.linspace(0.10 * TARGET_LEN_MM, 178.0, 61)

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

        zr_arr = np.array(raw_zr, dtype=np.float64)
        xin_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_xin, dtype=np.float64))
        xout_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_xout, dtype=np.float64))
        yr_arr = np.interp(z_rim_dense, zr_arr, np.array(raw_yr, dtype=np.float64))

        k5 = np.array([1.0, 2.0, 3.0, 2.0, 1.0])
        k5 /= k5.sum()
        xin_sm = np.convolve(np.pad(xin_arr, 2, mode="edge"), k5, mode="valid")
        xout_sm = np.convolve(np.pad(xout_arr, 2, mode="edge"), k5, mode="valid")
        yr_sm = np.convolve(np.pad(yr_arr, 2, mode="edge"), k5, mode="valid")

        # Clean upper & lower strap slot centers along the vertical bark rim (`60mm` and `138mm`)
        z_centers = (58.0, 138.0)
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

                y_root = min(yr_act, yr_line) - LUG_EMBED_Y
                sl_root = vs_clean[
                    (np.abs(vs_clean[:, 2] - zv_cur) < 3.8)
                    & (np.abs(vs_clean[:, 1] - y_root) < 3.8)
                    & (vs_clean[:, 0] * side_sgn > 8.0)
                ]
                if len(sl_root) >= 6:
                    ax_r = sl_root[:, 0] * side_sgn
                    xw_in = float(np.percentile(ax_r, 12))
                    xw_out = float(np.percentile(ax_r, 88))
                else:
                    xw_in = float(np.interp(zv_cur, z_rim_dense, xin_sm))
                    xw_out = float(np.interp(zv_cur, z_rim_dense, xout_sm))

                wall_here = max(1.5, xw_out - xw_in)
                pad_each = min(0.55, 0.22 * wall_here)
                w_span = max(0.9, wall_here - 2.0 * pad_each)
                x_mid_root = 0.5 * (xw_in + xw_out)
                r_in_x = side_sgn * (x_mid_root - 0.5 * min(LUG_THICK, w_span))
                r_out_x = side_sgn * (x_mid_root + 0.5 * min(LUG_THICK, w_span))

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
        mu.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)

    for sl_o in slot_objs:
        ms = strap_obj.modifiers.new("PunchStrapSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = sl_o
        ms.solver = use_solver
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
    print(f"[Exported] Strap-Slots 3.5mm STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 5: Render Exact Bambu-Angle Rear 3/4 + Side Profile Verification!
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

    orig_raw.location = (+78.0, 0.0, 0.0)
    slim_obj.location = (-78.0, 0.0, 0.0)
    strap_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 185.0, 455.0), (0.0, 0.0, 95.0))
    render_tunnel.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_tunnel)
    bpy.ops.render.render(write_still=True)

    # Render 2: Exact Rear-3/4 + Side-Profile + Front-3/4 showcase matching user's Bambu screenshot!
    orig_raw.hide_render = True
    strap_obj.hide_render = False

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_show = bpy.context.active_object
    front_show.location = (0.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(155.0))

    slim_obj.location = (+125.0, 0.0, 0.0)
    slim_obj.rotation_euler = (0.0, 0.0, math.radians(+26.0))  # Exact Bambu screenshot rear-3/4 angle!
    strap_obj.location = (-125.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(+26.0))  # Exact Bambu screenshot rear-3/4 angle with Strap Slots!
    bpy.context.view_layer.update()
    aim((0.0, 420.0, 245.0), (0.0, 0.0, 118.0))
    scene.render.filepath = str(render_straps)
    bpy.ops.render.render(write_still=True)

    # Render 3: Pure Side Profile (`90 deg`) of Strap-Slots model so top mushrooms & deleted rear bumps are 100% visible!
    slim_obj.hide_render = True
    front_show.location = (+75.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(+24.0))   # Rear 3/4 view (matches screenshot!)
    strap_obj.location = (-75.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(+86.0))    # Direct side view showing mushroom forward shift & flat rear rim!
    bpy.context.view_layer.update()
    aim((0.0, 395.0, 235.0), (0.0, 0.0, 118.0))
    scene.render.filepath = str(render_rear34)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_49_Druid_Living_Bark_Mushroom_Vine_Bracer"
    prefix = "Druid_Living_Bark_Mushroom_Vine_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_Slim3p5mm_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_Slim3p5mm_StrapSlots_mm.stl"
    r_tunnel = photos_dir / f"03_{prefix}_Verify_Before_After_Tunnel_Slim3p5mm.png"
    r_straps = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots_Slim3p5mm.png"
    r_rear34 = photos_dir / f"05_{prefix}_Verify_Mushrooms_And_RearRim_Slim3p5mm.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_tunnel": str(r_tunnel),
        "render_straps": str(r_straps),
        "render_rear34": str(r_rear34),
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
        print(f"[STL Check] {p.name}: {m['triangles']:,} triangles ({m['size_mb']} MB)")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
