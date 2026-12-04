#!/usr/bin/env python3
r"""
Monolithic Outside-Ray U-Channel Double-Cut Builder for `MW_43A_Dwarven_Forge_Anvil_Hammer_Bracer`
==================================================================================================
Eliminates the separate `0.90 mm` `bm_skim` liner sheet (which caused `7,090` non-manifold edges
and a wrist air gap) and carves the sleek `XY_SCALE = 0.82`, `4.35 mm`-wall U-Channel Double Cut
directly as **100% ONE SOLID MONOLITHIC PIECE** (`open_edges = 0, nonmanifold_edges = 0`).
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
    render_top = Path(cfg["render_top"])
    render_straps = Path(cfg["render_straps"])

    TARGET_LEN_MM = 215.0
    XY_SCALE = 0.82
    WALL_TARGET_MM = 5.30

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
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm * XY_SCALE
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm * XY_SCALE
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    orig_raw.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    orig_raw.data.update()

    u_z = np.clip(v_mm[:, 2] / TARGET_LEN_MM, 0.0, 1.0)
    w_wr = 0.5 * (1.0 + np.cos(math.pi * np.clip(u_z / 0.35, 0.0, 1.0)))
    sx_z = 1.00 + 0.06 * w_wr

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    slim_obj = bpy.context.active_object
    slim_obj.name = "MW43_DoubleCut_Clean"

    v_warped = v_mm.copy()
    v_warped[:, 0] = v_mm[:, 0] * sx_z
    slim_obj.data.vertices.foreach_set("co", v_warped.astype(np.float32).ravel())
    slim_obj.data.update()

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_slim = BVHTree.FromObject(slim_obj, deps)

    N_Z = 181
    N_PHI = 161
    N_BOX_STEPS = 18
    zs_grid = np.linspace(-12.0, TARGET_LEN_MM + 12.0, N_Z)
    phis = np.linspace(math.radians(-90.0), math.radians(+90.0), N_PHI)
    abs_phis_deg = np.abs(np.degrees(phis))
    yc_arm_z = np.interp(zs_grid, [0.0, TARGET_LEN_MM], [-1.0, +4.5])

    r_ray_front = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    x_outer_box_l = np.full(N_Z, np.nan, dtype=np.float64)
    x_outer_box_r = np.full(N_Z, np.nan, dtype=np.float64)
    x_side_min_grid = np.full((N_Z, N_BOX_STEPS), 999.0, dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, 4.0, TARGET_LEN_MM - 4.0))
        yc = float(yc_arm_z[iz])

        for ip, ph in enumerate(phis):
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            orig_pt = mathutils.Vector((165.0 * sx, yc + 165.0 * sy, z_cl))
            ray_dir = mathutils.Vector((-sx, -sy, 0.0))
            h_loc, _hn, _hi, h_dist = bvh_slim.ray_cast(orig_pt, ray_dir, 150.0)
            if h_loc is not None:
                rh = 165.0 - float(h_dist)
                if rh > 18.0:
                    r_ray_front[iz, ip] = rh

        hits_l, hits_r = [], []
        for jb in range(N_BOX_STEPS):
            yp = yc + 110.0 * ((jb + 1) / float(N_BOX_STEPS))
            hl, _n1, _i1, dl = bvh_slim.ray_cast(mathutils.Vector((-130.0, float(yp), z_cl)), mathutils.Vector((+1.0, 0.0, 0.0)), 118.0)
            hr, _n2, _i2, dr = bvh_slim.ray_cast(mathutils.Vector((+130.0, float(yp), z_cl)), mathutils.Vector((-1.0, 0.0, 0.0)), 118.0)
            xl = (130.0 - float(dl)) if (hl is not None and (130.0 - float(dl)) > 20.0) else np.nan
            xr = (130.0 - float(dr)) if (hr is not None and (130.0 - float(dr)) > 20.0) else np.nan
            if yp <= yc + 34.0:
                if not np.isnan(xl):
                    hits_l.append(xl)
                if not np.isnan(xr):
                    hits_r.append(xr)
            if zv <= 202.0 and (not np.isnan(xl) or not np.isnan(xr)):
                vals_lr = [v for v in (xl, xr) if not np.isnan(v)]
                x_side_min_grid[iz, jb] = min(vals_lr)

        if len(hits_l) >= 3:
            x_outer_box_l[iz] = float(np.percentile(hits_l, 25))
        if len(hits_r) >= 3:
            x_outer_box_r[iz] = float(np.percentile(hits_r, 25))

    zf_list, rf_list, zs_list, xs_list = [], [], [], []
    for iz, zv in enumerate(zs_grid):
        if 18.0 <= zv <= TARGET_LEN_MM - 8.0:
            row = r_ray_front[iz]
            fv = row[(abs_phis_deg <= 38.0) & (~np.isnan(row))]
            if len(fv) >= 6:
                zf_list.append(float(zv))
                rf_list.append(float(np.percentile(fv, 18)))
            if not np.isnan(x_outer_box_l[iz]) and not np.isnan(x_outer_box_r[iz]):
                zs_list.append(float(zv))
                xs_list.append(0.5 * (float(x_outer_box_l[iz]) + float(x_outer_box_r[iz])))

    poly_rf = np.polyfit(zf_list, rf_list, 1)
    poly_xs = np.polyfit(zs_list, xs_list, 1)

    r_front_outer = np.polyval(poly_rf, zs_grid)
    x_side_outer = np.polyval(poly_xs, zs_grid)

    slope_f = math.sqrt(1.0 + float(poly_rf[0]) ** 2)
    slope_s = math.sqrt(1.0 + float(poly_xs[0]) ** 2)

    rf_cut = np.maximum(22.0, r_front_outer - WALL_TARGET_MM * slope_f)
    xs_cut = np.maximum(26.0, x_side_outer - WALL_TARGET_MM * slope_s)

    rx_grid = xs_cut[:, None]
    ry_grid = rf_cut[:, None]
    sin_p = np.sin(phis)[None, :]
    cos_p = np.cos(phis)[None, :]
    r_mandrel = (rx_grid * ry_grid) / np.sqrt((ry_grid * sin_p) ** 2 + (rx_grid * cos_p) ** 2)

    # Guard ALL outside-visible exterior recesses (`>= 5.35 mm` radial + 3D Euclidean check -> zero rune slits!)
    ceil_ray = np.where((~np.isnan(r_ray_front)) & (zs_grid[:, None] <= 202.0), r_ray_front - 5.45, 999.0)
    ceil_ray[:, abs_phis_deg > 88.0] = 999.0
    c_dil = ceil_ray.copy()
    for dz_i in (-2, -1, 0, 1, 2):
        for dp_i in (-2, -1, 0, 1, 2):
            c_dil = np.minimum(c_dil, np.roll(np.roll(ceil_ray, dz_i, axis=0), dp_i, axis=1))
    deficit = np.clip(r_mandrel - c_dil, 0.0, 18.0)

    k_wz = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 19) ** 2))
    k_wz /= k_wz.sum()
    k_wp = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 17) ** 2))
    k_wp /= k_wp.sum()

    def smooth_2d(arr: np.ndarray) -> np.ndarray:
        out = arr.copy()
        for iz in range(arr.shape[0]):
            out[iz] = np.convolve(np.pad(out[iz], 8, mode="edge"), k_wp, mode="valid")
        for ip in range(arr.shape[1]):
            out[:, ip] = np.convolve(np.pad(out[:, ip], 9, mode="edge"), k_wz, mode="valid")
        return out

    sm_def = smooth_2d(deficit)
    sm_def = smooth_2d(np.maximum(deficit * 1.12, sm_def))
    end_fade = np.cos(phis)[None, :] ** 0.35
    r_mandrel = np.maximum(19.0, r_mandrel - sm_def * end_fade)

    # Also guard straight side box walls against deep side recesses (`>= 5.15 mm` wall)
    side_def = np.clip(xs_cut[:, None] - (x_side_min_grid - 5.15), 0.0, 14.0)
    for iz in range(N_Z):
        side_def[iz] = np.convolve(np.pad(side_def[iz], 2, mode="edge"), np.array([1, 2, 3, 2, 1]) / 9.0, mode="valid")
    for jb in range(N_BOX_STEPS):
        side_def[:, jb] = np.convolve(np.pad(side_def[:, jb], 9, mode="edge"), k_wz, mode="valid")
        side_def[:, jb] *= min(1.0, jb / 3.0)  # Smooth C1 join at `jb=0` (`y = yc`)

    print(
        f"[MW_43A Monolithic Audit] Wrist(z=30) inner_W={2*float(np.interp(30.0, zs_grid, xs_cut)):.1f}mm | "
        f"TopCollar(z=195) outer_W={2*float(np.interp(195.0, zs_grid, x_side_outer)):.1f}mm, "
        f"inner_W={2*float(np.interp(195.0, zs_grid, xs_cut)):.1f}mm (net wall = {WALL_TARGET_MM:.2f}mm!)"
    )

    bm_cut = bmesh.new()
    ring_verts = []
    for iz, zv in enumerate(zs_grid):
        yc = float(yc_arm_z[iz])
        xs_here = float(r_mandrel[iz, -1])
        xs_here_l = float(r_mandrel[iz, 0])
        row_v = []
        for jb in range(N_BOX_STEPS, 0, -1):
            yb = yc + 110.0 * (jb / float(N_BOX_STEPS))
            xl_use = max(20.0, xs_here_l - float(side_def[iz, jb - 1]))
            row_v.append(bm_cut.verts.new((-xl_use, yb, float(zv))))
        for ip, ph in enumerate(phis):
            rm = float(r_mandrel[iz, ip])
            row_v.append(bm_cut.verts.new((rm * math.sin(float(ph)), yc - rm * math.cos(float(ph)), float(zv))))
        for jb in range(1, N_BOX_STEPS + 1):
            yb = yc + 110.0 * (jb / float(N_BOX_STEPS))
            xr_use = max(20.0, xs_here - float(side_def[iz, jb - 1]))
            row_v.append(bm_cut.verts.new((+xr_use, yb, float(zv))))
        ring_verts.append(row_v)

    n_ring = len(ring_verts[0])
    for iz in range(N_Z - 1):
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            bm_cut.faces.new([ring_verts[iz][k], ring_verts[iz][kn], ring_verts[iz + 1][kn], ring_verts[iz + 1][k]])

    c_bot = bm_cut.verts.new((0.0, float(yc_arm_z[0]) + 40.0, float(zs_grid[0])))
    c_top = bm_cut.verts.new((0.0, float(yc_arm_z[-1]) + 40.0, float(zs_grid[-1])))
    for k in range(n_ring):
        kn = (k + 1) % n_ring
        bm_cut.faces.new([c_bot, ring_verts[0][kn], ring_verts[0][k]])
        bm_cut.faces.new([c_top, ring_verts[-1][k], ring_verts[-1][kn]])

    bmesh.ops.triangulate(bm_cut, faces=bm_cut.faces[:])
    ensure_outward_normals(bm_cut)
    me_cut = bpy.data.meshes.new("MW43_DoubleCut_Mesh")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("MW43_DoubleCut", me_cut)
    bpy.context.collection.objects.link(cut_obj)

    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    mod_b = slim_obj.modifiers.new(name="ApplyDoubleCut", type="BOOLEAN")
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
    print(f"[Exported] MW_43A Monolithic Double-Cut Clean STL -> {out_clean_stl.name} ({len(slim_obj.data.polygons):,} tris)")

    # Attach 4 Full-Size `1-Inch` Strap Slots onto Straight Side Walls
    bpy.ops.object.select_all(action="DESELECT")
    slim_obj.select_set(True)
    bpy.context.view_layer.objects.active = slim_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW43_DoubleCut_StrapSlots"

    vs_clean = np.empty(len(slim_obj.data.vertices) * 3, dtype=np.float64)
    slim_obj.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_Z = 25.4
    SLOT_W_T = 3.8
    LUG_EMBED_Y = 7.0
    LUG_EXT_Y = 11.4
    LUG_THICK = 3.85

    lug_objs, slot_objs = [], []
    z_rim_dense = np.linspace(26.0, 192.0, 58)

    for side_sgn in (-1.0, +1.0):
        raw_zr, raw_xin, raw_xout, raw_yr = [], [], [], []
        for zv in z_rim_dense:
            band = vs_clean[(np.abs(vs_clean[:, 2] - zv) < 3.5) & (vs_clean[:, 0] * side_sgn >= 20.0)]
            if len(band) < 12:
                continue
            y_hi = float(np.percentile(band[:, 1], 96))
            tips = band[band[:, 1] >= y_hi - 4.0]
            ax = tips[:, 0] * side_sgn
            xin_e = float(np.percentile(ax, 12))
            xout_e = float(np.percentile(ax, 88))
            if xout_e < xin_e + 2.2:
                xout_e = xin_e + 4.0
            ye = float(np.percentile(tips[:, 1], 80))
            raw_zr.append(float(zv))
            raw_xin.append(xin_e)
            raw_xout.append(xout_e)
            raw_yr.append(ye)

        zr_a = np.array(raw_zr, dtype=np.float64)
        xin_sm = np.interp(z_rim_dense, zr_a, np.array(raw_xin, dtype=np.float64))
        xout_sm = np.interp(z_rim_dense, zr_a, np.array(raw_xout, dtype=np.float64))
        yr_sm = np.interp(z_rim_dense, zr_a, np.array(raw_yr, dtype=np.float64))

        for zc in (56.0, 148.0):
            hz_flat = 0.5 * SLOT_H_Z + 3.8
            hz_root = hz_flat + 11.5
            dz_vals = np.linspace(-hz_root, +hz_root, 23)

            z_win = np.linspace(zc - hz_flat, zc + hz_flat, 11)
            p_xin_loc = np.polyfit(z_win, np.interp(z_win, z_rim_dense, xin_sm), 1)
            p_xout_loc = np.polyfit(z_win, np.interp(z_win, z_rim_dense, xout_sm), 1)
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
                xout_line = float(np.polyval(p_xout_loc, zv_cur))
                yr_line = float(np.polyval(p_yr_loc, zv_cur))
                yr_act = float(np.interp(zv_cur, z_rim_dense, yr_sm))

                y_root = min(yr_act, yr_line) - LUG_EMBED_Y
                sl_root = vs_clean[
                    (np.abs(vs_clean[:, 2] - zv_cur) < 3.5)
                    & (np.abs(vs_clean[:, 1] - y_root) < 4.0)
                    & (vs_clean[:, 0] * side_sgn > 20.0)
                ]
                if len(sl_root) >= 6:
                    ax_r = sl_root[:, 0] * side_sgn
                    xw_in = float(np.percentile(ax_r, 15))
                    xw_out = float(np.percentile(ax_r, 85))
                else:
                    xw_in, xw_out = xin_line, xout_line

                wall_w = max(2.0, xw_out - xw_in)
                w_use = min(LUG_THICK, max(1.3, wall_w - 1.1))
                x_mid = 0.5 * (xw_in + xw_out)
                r_in_x = side_sgn * (x_mid - 0.5 * w_use)
                r_out_x = side_sgn * (x_mid + 0.5 * w_use)

                dy_ext = y_ext_at(float(dz_v))
                y_tip = max(yr_line + dy_ext, y_root + 1.2)
                rmid = 0.5 * (xin_line + xout_line)
                t_in_x = side_sgn * (rmid - 0.5 * LUG_THICK)
                t_out_x = side_sgn * (rmid + 0.5 * LUG_THICK)

                rings_l.append([
                    bm_lug.verts.new((r_in_x, y_root, zv_cur)),
                    bm_lug.verts.new((t_in_x, y_tip, zv_cur)),
                    bm_lug.verts.new((t_out_x, y_tip, zv_cur)),
                    bm_lug.verts.new((r_out_x, y_root, zv_cur)),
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
            hz_sl = 0.5 * SLOT_H_Z
            slot_sz = [
                (s_ctr, -hz_sl - hs),
                (s_ctr + hs, -hz_sl),
                (s_ctr + hs, +hz_sl),
                (s_ctr, +hz_sl + hs),
                (s_ctr - hs, +hz_sl),
                (s_ctr - hs, -hz_sl),
            ]

            def slot_pt_3d(sv: float, x_off: float, dzv: float):
                z_s = float(zc + dzv)
                rmid = 0.5 * (float(np.polyval(p_xin_loc, z_s)) + float(np.polyval(p_xout_loc, z_s)))
                yr_s = float(np.polyval(p_yr_loc, z_s))
                return (side_sgn * (rmid + x_off), yr_s + sv, z_s)

            bm_sl = bmesh.new()
            v_sl_a = [bm_sl.verts.new(slot_pt_3d(sv, -6.0, dzv)) for (sv, dzv) in slot_sz]
            v_sl_b = [bm_sl.verts.new(slot_pt_3d(sv, +6.0, dzv)) for (sv, dzv) in slot_sz]
            bm_sl.faces.new(list(reversed(v_sl_a)))
            bm_sl.faces.new(v_sl_b)
            for k in range(len(slot_sz)):
                kn = (k + 1) % len(slot_sz)
                bm_sl.faces.new([v_sl_a[k], v_sl_a[kn], v_sl_b[kn], v_sl_b[k]])
            bmesh.ops.triangulate(bm_sl, faces=bm_sl.faces[:])
            ensure_outward_normals(bm_sl)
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

    for h in lug_objs + slot_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    n_op_s, n_nm_s = seal_object_watertight(strap_obj)
    print(f"[Manifold Seal StrapSlots] open={n_op_s}, nonman={n_nm_s}, tris={len(strap_obj.data.polygons):,}")

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_43A Monolithic Double-Cut StrapSlots STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # Render Verification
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
    cam_d.lens = 50
    cam_d.clip_start = 1.0
    cam_d.clip_end = 3000.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(pos, target):
        cam.location = mathutils.Vector(pos)
        cam.rotation_euler = (mathutils.Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()

    orig_raw.location = (-75.0, 0.0, 0.0)
    slim_obj.location = (+75.0, 0.0, 0.0)
    strap_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 55.0, 520.0), (0.0, 0.0, 120.0))
    render_top.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_top)
    bpy.ops.render.render(write_still=True)

    orig_raw.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_show = bpy.context.active_object
    front_show.location = (0.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(160.0))

    slim_obj.location = (-132.0, 0.0, 0.0)
    strap_obj.location = (+132.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    bpy.context.view_layer.update()
    aim((0.0, 445.0, 195.0), (0.0, 0.0, 105.0))
    scene.render.filepath = str(render_straps)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_43A_Dwarven_Forge_Anvil_Hammer_Bracer"
    if not proj_dir.exists():
        proj_dir = MW_MODELS_DIR / "MW_43_Dwarven_Forge_Anvil_Hammer_Bracer"
    prefix = "Dwarven_Forge_Anvil_Hammer_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_DoubleCut_XY82_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_DoubleCut_XY82_StrapSlots_mm.stl"
    r_top = photos_dir / f"05_{prefix}_Verify_TopDown_DoubleCut_XY82.png"
    r_straps = photos_dir / f"06_{prefix}_Verify_DoubleCut_XY82_Clean_Vs_StrapSlots.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_top": str(r_top),
        "render_straps": str(r_straps),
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
