#!/usr/bin/env python3
r"""
Wrist-Only Monolithic Carve + Intact Upper Rib-Coil Builder for `MW_51A_Striking_Fanged_Cobra_Serpent_Bracer`
=============================================================================================================
Why cutting above `Z = 80 mm` gutted `MW_51A`'s side plate behind the coiling snake ribs:
  In `Striking_Fanged_Cobra_Serpent_Bracer_v1.stl`:
    - Below `Z = 78 mm` (the wrist cuff): `v1` has a thick `19-27 mm` front plug & `12-14 mm` side walls
      with a narrow `40-44 mm` inner wrist opening.
    - Above `Z = 82 mm` (where the skeletal snake ribs coil around the side up to the cobra hood):
      `v1` ALREADY opens up to `67.5+ mm` inner width (`~80 mm` widened) and has a thin `4.1 mm` side plate
      right behind the ribs! Any back-carve above `Z = 80 mm` slices straight through that `4.1 mm` plate,
      gutting the middle third of the bracer (as seen in User Screenshot 3).

Exact Non-Destructive Fix:
  1. Smooth bottom-focused widening (`1.38x` wrist -> `1.20x` mid-forearm -> `1.04x` cobra head).
  2. **Wrist-Only Monolithic Carve (`Z = 18..80 mm`, `0.00 mm` above `Z = 82 mm`!)**:
     - Carves `5.5 mm` ONLY in the thick solid lower wrist cuff (`Z = 28..62 mm`), smoothly tapering to
       `0.0 mm` below `Z = 17 mm` (protecting bottom wrist scales) AND smoothly retracting into empty
       tunnel air by `Z = 82 mm` — leaving **100.00% of the coiling snake ribs, side plates, and cobra
       hood/skull (`Z = 82..215 mm`) COMPLETELY UNTOUCHED**!
  3. 4 Locally Tilt-Aligned `1-Inch` Strap Tabs + **100% Closed Watertight 2-Manifold**.
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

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
    CARVE_DEPTH_MM = 5.60

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    orig_raw = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    orig_raw.name = "Original_v1"

    seal_object_watertight(orig_raw)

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

    # Step 1: Smooth Bottom-Focused Cuff Widening (`1.38x` Wrist -> `1.20x` Ribs -> `1.04x` Cobra Head)
    z_sx_ctrl = np.array([0.0, 38.0, 82.0, 135.0, 180.0, 215.0], dtype=np.float64)
    sx_ctrl = np.array([1.38, 1.36, 1.24, 1.15, 1.07, 1.04], dtype=np.float64)

    z_dense = np.linspace(0.0, TARGET_LEN_MM, 216)
    sx_dense = np.interp(z_dense, z_sx_ctrl, sx_ctrl)
    k_sm1 = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 25) ** 2))
    k_sm1 /= k_sm1.sum()
    sx_dense = np.convolve(np.pad(sx_dense, 12, mode="edge"), k_sm1, mode="valid")

    sx_z = np.interp(v_mm[:, 2], z_dense, sx_dense)
    sy_z = 1.0 + 0.24 * (sx_z - 1.0)

    z_f_samps = np.linspace(20.0, 155.0, 18)
    zf_ok, yf_ok = [], []
    for zs in z_f_samps:
        sl = v_mm[np.abs(v_mm[:, 2] - zs) < 4.0]
        if len(sl) >= 30:
            zf_ok.append(float(zs))
            yf_ok.append(float(np.percentile(sl[:, 1], 5)))
    poly_yfront = np.polyfit(zf_ok, yf_ok, 1)
    yf_v = np.polyval(poly_yfront, v_mm[:, 2])

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    slim_obj = bpy.context.active_object
    slim_obj.name = "MW51A_WristOnly_Clean"

    v_warped = np.empty_like(v_mm)
    v_warped[:, 0] = v_mm[:, 0] * sx_z
    v_warped[:, 1] = yf_v + (v_mm[:, 1] - yf_v) * sy_z
    v_warped[:, 2] = v_mm[:, 2]

    slim_obj.data.vertices.foreach_set("co", v_warped.astype(np.float32).ravel())
    slim_obj.data.update()

    # =========================================================================
    # STEP 2: Wrist-Only Monolithic Carve (`Z = 16 .. 82 mm` ONLY!)
    #         Completely BELOW the `Z >= 84 mm` Coiling Snake Ribs & Cobra Hood!
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_slim = BVHTree.FromObject(slim_obj, deps)

    z_sp_probe = np.linspace(16.0, 92.0, 22)
    z_sp_ok, y_ap_ok = [], []
    for zp in z_sp_probe:
        sx_here = float(np.interp(zp, z_dense, sx_dense))
        sy_here = 1.0 + 0.24 * (sx_here - 1.0)
        yf_here = float(np.polyval(poly_yfront, zp))
        y_ap_est_raw = -51.3 + 0.505 * zp
        y_ap_est_w = yf_here + (y_ap_est_raw - yf_here) * sy_here
        orig_p = mathutils.Vector((0.0, y_ap_est_w + 20.0, float(zp)))
        h_loc, h_nrm, _hi, _hd = bvh_slim.ray_cast(orig_p, mathutils.Vector((0.0, -1.0, 0.0)), 45.0)
        if h_loc is not None and float(h_nrm.y) > 0.25:
            z_sp_ok.append(float(zp))
            y_ap_ok.append(float(h_loc.y))

    poly_y_apex = np.polyfit(z_sp_ok, y_ap_ok, 1)

    N_Z = 95
    N_PHI = 151
    Z_CUT_BOT = 10.0
    Z_CUT_TOP = 84.0   # Strictly below the Z=85..160mm coiling snake ribs -> 0.0% rib/side-plate gutting!
    zs_grid = np.linspace(Z_CUT_BOT, Z_CUT_TOP, N_Z)
    phis = np.linspace(math.radians(-90.0), math.radians(+90.0), N_PHI)
    yc_arm_z = np.polyval(poly_y_apex, zs_grid) + 21.5

    r_in_orig = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    r_out_side_lim = np.full((N_Z, N_PHI), 999.0, dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, 15.0, 82.0))
        yc = float(np.polyval(poly_y_apex, z_cl) + 21.5)
        sl_z = v_warped[(np.abs(v_warped[:, 2] - z_cl) < 3.5) & (v_warped[:, 1] >= yc - 28.0)]
        x_cuff_outer = float(np.percentile(np.abs(sl_z[:, 0]), 90)) if len(sl_z) >= 20 else 42.0

        for ip, ph in enumerate(phis):
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            orig_pt = mathutils.Vector((0.0, yc, z_cl))
            ray_dir = mathutils.Vector((sx, sy, 0.0))
            h_loc, _hn, _hi, h_dist = bvh_slim.ray_cast(orig_pt, ray_dir, 95.0)
            if h_loc is not None and 8.0 < float(h_dist) < 68.0:
                r_in_orig[iz, ip] = float(h_dist)
            abs_s = abs(sx)
            if abs_s > 0.30:
                # Keep >= 6.8 mm solid side border on the lower wrist plate so zero side cutouts ever occur!
                r_out_side_lim[iz, ip] = max(16.0, (x_cuff_outer - 6.80) / abs_s)

    for iz in range(N_Z):
        row = r_in_orig[iz]
        ok = ~np.isnan(row)
        if np.count_nonzero(ok) >= 8:
            r_in_orig[iz] = np.interp(phis, phis[ok], row[ok])
    ok_rows = np.where(~np.isnan(r_in_orig[:, N_PHI // 2]))[0]
    for iz in range(N_Z):
        if np.isnan(r_in_orig[iz, N_PHI // 2]) and len(ok_rows) > 0:
            near_iz = int(ok_rows[np.argmin(np.abs(ok_rows - iz))])
            r_in_orig[iz] = r_in_orig[near_iz].copy()

    k_wz = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 15) ** 2))
    k_wz /= k_wz.sum()
    k_wp = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 15) ** 2))
    k_wp /= k_wp.sum()

    def smooth_2d(arr: np.ndarray) -> np.ndarray:
        out = arr.copy()
        for iz in range(N_Z):
            out[iz] = np.convolve(np.pad(out[iz], 7, mode="edge"), k_wp, mode="valid")
        for ip in range(N_PHI):
            out[:, ip] = np.convolve(np.pad(out[:, ip], 7, mode="edge"), k_wz, mode="valid")
        return out

    r_in_smooth = smooth_2d(r_in_orig)

    # Smooth wrist-only bell envelope:
    #   - 0.0 below Z = 17 mm (bottom wrist-scale fringe 100% untouched!)
    #   - Full 5.6 mm carve across Z = 30 .. 58 mm (where wrist plug was 21-27mm thick!)
    #   - Smooth cosine fade to 0.0 by Z = 79 mm, then retracts into open air at Z = 79..84 mm!
    t_bot = np.clip((zs_grid - 17.0) / (30.0 - 17.0), 0.0, 1.0)
    w_bot = 0.5 * (1.0 - np.cos(math.pi * t_bot))
    t_top = np.clip((zs_grid - 58.0) / (79.0 - 58.0), 0.0, 1.0)
    w_top = 0.5 * (1.0 + np.cos(math.pi * t_top))
    z_carve_weight = w_bot * w_top

    dy_dz_spine = float(poly_y_apex[0])
    perp_boost = math.sqrt(1.0 + dy_dz_spine * dy_dz_spine)
    ang_profile = (np.cos(phis) ** 2) * (CARVE_DEPTH_MM * perp_boost) + (np.sin(phis) ** 2) * 3.80

    r_carve_raw = r_in_smooth + z_carve_weight[:, None] * ang_profile[None, :]
    r_mandrel = smooth_2d(np.minimum(r_carve_raw, r_out_side_lim))

    # Retract cutter cleanly inside the open tunnel air at both ends (`Z <= 18 mm` and `Z >= 77 mm`)
    for iz, zv in enumerate(zs_grid):
        if zv < 18.5:
            u_b = min(1.0, (18.5 - zv) / (18.5 - Z_CUT_BOT))
            r_mandrel[iz] = r_mandrel[iz] - 5.0 * (u_b ** 2)
        elif zv > 77.0:
            u_cap = min(1.0, (zv - 77.0) / (Z_CUT_TOP - 77.0))
            r_mandrel[iz] = r_mandrel[iz] - 5.5 * (u_cap ** 2)
    r_mandrel = np.maximum(10.0, r_mandrel)

    bm_cut = bmesh.new()
    ring_verts = []
    for iz, zv in enumerate(zs_grid):
        yc = float(yc_arm_z[iz])
        row_v = []
        for ip, ph in enumerate(phis):
            rm = float(r_mandrel[iz, ip])
            row_v.append(bm_cut.verts.new((rm * math.sin(float(ph)), yc - rm * math.cos(float(ph)), float(zv))))
        xr_r = max(10.0, float(r_mandrel[iz, -1]) - 1.2)
        xr_l = max(10.0, float(r_mandrel[iz, 0]) - 1.2)
        row_v.append(bm_cut.verts.new((+xr_r, yc + 65.0, float(zv))))
        row_v.append(bm_cut.verts.new((-xr_l, yc + 65.0, float(zv))))
        ring_verts.append(row_v)

    n_ring = len(ring_verts[0])
    for iz in range(N_Z - 1):
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            bm_cut.faces.new([ring_verts[iz][k], ring_verts[iz][kn], ring_verts[iz + 1][kn], ring_verts[iz + 1][k]])

    c_bot = bm_cut.verts.new((0.0, float(yc_arm_z[0]) + 18.0, float(zs_grid[0])))
    c_top = bm_cut.verts.new((0.0, float(yc_arm_z[-1]) + 18.0, float(zs_grid[-1])))
    for k in range(n_ring):
        kn = (k + 1) % n_ring
        bm_cut.faces.new([c_bot, ring_verts[0][kn], ring_verts[0][k]])
        bm_cut.faces.new([c_top, ring_verts[-1][k], ring_verts[-1][kn]])

    bmesh.ops.triangulate(bm_cut, faces=bm_cut.faces[:])
    ensure_outward_normals(bm_cut)
    me_cut = bpy.data.meshes.new("WristOnlyBackCarve_Mesh")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("WristOnlyBackCarve", me_cut)
    bpy.context.collection.objects.link(cut_obj)

    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_b = slim_obj.modifiers.new(name="CarveWristOnly", type="BOOLEAN")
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
    print(f"[Exported] MW_51A Wrist-Only Clean STL -> {out_clean_stl.name} ({len(slim_obj.data.polygons):,} tris)")

    # Step 3: Attach 4 Locally Tilt-Aligned `1-Inch` Strap Tabs
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW51A_WristOnly_StrapSlots"

    vs_clean = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_U = 24.5
    SLOT_W_T = 3.8
    LUG_EMBED_T = 7.5
    LUG_EXT_T = 11.2
    LUG_THICK = 3.90

    lug_objs, slot_objs = [], []
    tab_specs = [
        (46.5, 21.0, 72.0, 21.5),
        (143.0, 115.0, 171.0, 22.0),
    ]

    for side_sgn in (-1.0, +1.0):
        for (zc, z_fit0, z_fit1, hu_root) in tab_specs:
            z_samples = np.linspace(z_fit0, z_fit1, 23)
            raw_zr, raw_xin, raw_xout, raw_yr = [], [], [], []
            for zv in z_samples:
                band = vs_clean[(np.abs(vs_clean[:, 2] - zv) < 3.5) & (vs_clean[:, 0] * side_sgn >= 18.0)]
                if len(band) < 10:
                    continue
                y_hi = float(np.percentile(band[:, 1], 96))
                tips = band[band[:, 1] >= y_hi - 4.2]
                ax = tips[:, 0] * side_sgn
                xin_e = float(np.percentile(ax, 15))
                xout_e = float(np.percentile(ax, 88))
                if xout_e < xin_e + 2.4:
                    xout_e = xin_e + 4.0
                ye = float(np.percentile(tips[:, 1], 80))
                raw_zr.append(float(zv))
                raw_xin.append(xin_e)
                raw_xout.append(xout_e)
                raw_yr.append(ye)

            zr_a = np.array(raw_zr, dtype=np.float64)
            xin_sm = np.interp(z_samples, zr_a, np.array(raw_xin, dtype=np.float64))
            xout_sm = np.interp(z_samples, zr_a, np.array(raw_xout, dtype=np.float64))
            yr_sm = np.interp(z_samples, zr_a, np.array(raw_yr, dtype=np.float64))

            p_x_loc = np.polyfit(z_samples, 0.5 * (xin_sm + xout_sm), 1)
            p_xin_loc = np.polyfit(z_samples, xin_sm, 1)
            p_y_loc = np.polyfit(z_samples, yr_sm, 1)

            u_rim = np.array([side_sgn * float(p_x_loc[0]), float(p_y_loc[0]), 1.0], dtype=np.float64)
            u_rim /= np.linalg.norm(u_rim)

            n_wall = np.array([side_sgn, -0.06, 0.0], dtype=np.float64)
            n_wall = n_wall - np.dot(n_wall, u_rim) * u_rim
            n_wall /= np.linalg.norm(n_wall)

            t_out = np.cross(u_rim, n_wall)
            if t_out[1] < 0:
                t_out = -t_out
            t_out /= np.linalg.norm(t_out)

            p_origin = np.array(
                [side_sgn * float(np.polyval(p_xin_loc, zc)), float(np.polyval(p_y_loc, zc)), float(zc)],
                dtype=np.float64,
            )

            hu_flat = 0.5 * SLOT_H_U + 3.6
            du_vals = np.linspace(-hu_root, +hu_root, 23)

            def s_tip_at(du_v: float) -> float:
                ad = abs(du_v)
                if ad <= hu_flat:
                    return LUG_EXT_T
                t = (ad - hu_flat) / max(1e-6, hu_root - hu_flat)
                return LUG_EXT_T * (1.0 - t) + (-2.5) * t

            bm_lug = bmesh.new()
            rings_l = []
            for du_v in du_vals:
                p_along = p_origin + float(du_v) * u_rim
                zv_cur = float(np.clip(p_along[2], z_samples[0], z_samples[-1]))
                yr_actual = float(np.interp(zv_cur, z_samples, yr_sm))
                xin_actual = float(np.interp(zv_cur, z_samples, xin_sm))
                xout_actual = float(np.interp(zv_cur, z_samples, xout_sm))

                p_rim_local = np.array([side_sgn * xin_actual, yr_actual, zv_cur], dtype=np.float64)
                p_root_probe = p_rim_local - LUG_EMBED_T * t_out

                sl_root = vs_clean[
                    (np.abs(vs_clean[:, 2] - float(p_root_probe[2])) < 3.8)
                    & (np.abs(vs_clean[:, 1] - float(p_root_probe[1])) < 4.5)
                    & (vs_clean[:, 0] * side_sgn > 14.0)
                ]
                if len(sl_root) >= 6:
                    ax_r = sl_root[:, 0] * side_sgn
                    xw_in = float(np.percentile(ax_r, 15))
                    xw_out = float(np.percentile(ax_r, 85))
                else:
                    xw_in = xin_actual
                    xw_out = xout_actual

                wall_w = max(2.0, xw_out - xw_in)
                w_use = min(LUG_THICK, max(1.3, wall_w - 1.1))
                x_mid = 0.5 * (xw_in + xw_out)

                p_root_in = np.array([side_sgn * (x_mid - 0.5 * w_use), float(p_root_probe[1]), float(p_root_probe[2])])
                p_root_out = np.array([side_sgn * (x_mid + 0.5 * w_use), float(p_root_probe[1]), float(p_root_probe[2])])

                s_hi = s_tip_at(float(du_v))
                p_tip_base = p_along + s_hi * t_out
                if float(np.dot(p_tip_base - p_root_in, t_out)) < 1.2:
                    p_tip_base = 0.5 * (p_root_in + p_root_out) + 1.2 * t_out

                p_tip_in = p_tip_base + 0.30 * n_wall
                p_tip_out = p_tip_base + (0.30 + LUG_THICK) * n_wall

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

            s_ctr = 5.6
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
    print(f"[Exported] MW_51A Wrist-Only + StrapSlots STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # Render Verification — INCLUDING EXACT SIDE PROFILE MATCHING USER'S SCREENSHOT 3!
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

    orig_raw.location = (-82.0, 0.0, 0.0)
    slim_obj.location = (+82.0, 0.0, 0.0)
    strap_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 380.0, 35.0), (0.0, 0.0, 98.0))
    render_tunnel.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_tunnel)
    bpy.ops.render.render(write_still=True)

    orig_raw.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_show = bpy.context.active_object
    front_show.location = (0.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(165.0))

    slim_obj.location = (-138.0, 0.0, 0.0)
    slim_obj.rotation_euler = (0.0, 0.0, math.radians(+16.0))
    strap_obj.location = (+138.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    bpy.context.view_layer.update()
    aim((0.0, 465.0, 145.0), (0.0, 0.0, 105.0))
    scene.render.filepath = str(render_straps)
    bpy.ops.render.render(write_still=True)

    # Render 3: EXACT Side Profile Angle of `slim_obj` (`+92 deg`, matching User Screenshot 3!) + `strap_obj`!
    front_show.hide_render = True
    slim_obj.location = (-85.0, 0.0, 0.0)
    slim_obj.rotation_euler = (0.0, 0.0, math.radians(+92.0))
    strap_obj.location = (+85.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(+92.0))
    bpy.context.view_layer.update()
    aim((0.0, 430.0, 115.0), (0.0, 0.0, 108.0))
    scene.render.filepath = str(render_side)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_51A_Striking_Fanged_Cobra_Serpent_Bracer"
    if not proj_dir.exists():
        proj_dir = MW_MODELS_DIR / "MW_51_Striking_Fanged_Cobra_Serpent_Bracer"
    prefix = "Striking_Fanged_Cobra_Serpent_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_v1_BackCarve7mm_SkimCoat_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_v1_BackCarve7mm_SkimCoat_StrapSlots_mm.stl"
    r_tunnel = photos_dir / f"05_{prefix}_Verify_BackCarve7mm_Tunnel.png"
    r_straps = photos_dir / f"06_{prefix}_Verify_BackCarve7mm_Clean_Vs_StrapSlots.png"
    r_side = photos_dir / f"07_{prefix}_Verify_BackCarve7mm_SideProfile.png"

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
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"] and wt["open_edges"] == 0:
            wt = unpinch_stl_kissing_edges(p)
        m = inspect_stl_file(p)
        print(f"[STL Check] {p.name}: {m['triangles']:,} tris ({m['size_mb']} MB) | Watertight={wt['is_closed_manifold']} (open={wt['open_edges']}, nonman={wt['nonmanifold_edges']})")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
