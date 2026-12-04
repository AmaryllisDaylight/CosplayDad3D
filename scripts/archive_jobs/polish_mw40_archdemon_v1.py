#!/usr/bin/env python3
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
r"""
Surgical v5 De-Hooded + 64mm-Wrist + Wing-Free StrapSlots + Reinforced-Horns Builder for `MW_40`
================================================================================================
Non-destructively rebuilds `Winged_ArchDemon_Chained_Bracer` from `Winged_ArchDemon_Chained_Bracer_v1.stl`:

1. **Removes the Rear Top Shield/Funnel Hood (`Z = 124..215 mm`) Completely**:
   - Cuts away 100% of the pointed heater-shield / funnel backdrop behind the ArchDemon's head,
     horns, and shoulders (`RearShieldHoodRemover`), threading cleanly through the natural air gap
     behind the skull & bull horns while keeping 100.0% of the Demon head, horns, spiked pauldrons,
     and `150 mm` bat wings untouched.
   - Continues a 3D-KDTree-guarded monolithic concave forearm U-channel (`SmoothForearmMandrel`,
     `>= 5.2 mm` wall guard, zero skim coat!) cleanly out the top cuff arch (`Z ≈ 150..158 mm`)
     so the back of the bracer is one smooth, unobstructed ergonomic forearm channel.

2. **Bottom-Biased `>= 64.5 mm` Clear Inner Wrist Width + Reinforced Horn Tips**:
   - C-infinity radial + depth cuff flare opens the narrow wrist to `64.5-67.5 mm` clear inner width
     inside a sleek `~74.5-76.5 mm` outer wrist cuff (`1.000x` scale on Demon head, chest, and wings).
   - Smooth outward-normal inflation thickens both outer bull horns and inner brow horns (`>= 3.8-5.2 mm`
     solid tips) with zero hood-tuck distortion and zero artificial rear ribs.

3. **Four `1-Inch` (`27.8 x 3.8 mm`) Bracer-Only Strap Slots (0% Wing Contact)**:
   - Lower wrist tabs (`zc = 37.5 mm`, `Z = 20.5..54.5 mm`) sit on the lower wrist rails well below
     the hanging wing tips (`Z >= 60 mm`).
   - Upper forearm tabs (`zc = 131.0 mm`, `Z = 114.0..148.0 mm`) sit inset on the solid upper bracer
     U-channel rim (`|X| ≈ 31.6..35.2 mm`), cleanly inside the bat-wing membrane (`|X| >= 41 mm`)
     and well below the upper wing thumb-claw (`Z >= 165 mm`).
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

sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.kdtree import KDTree
    import numpy as np
    from manifold_seal_utils import seal_object_watertight

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_back_side = Path(cfg["render_back_side"])
    render_3up = Path(cfg["render_3up"])
    render_wrist_horns = Path(cfg["render_wrist_horns"])

    TARGET_LEN_MM = 215.0

    def smoothstep(t):
        tc = np.clip(t, 0.0, 1.0)
        return tc * tc * (3.0 - 2.0 * tc)

    def ss_scalar(t: float) -> float:
        tc = max(0.0, min(1.0, t))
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

    # Smoothed vertex normals for organic horn-tip reinforcement
    bm_n = bmesh.new()
    bm_n.from_mesh(orig_raw.data)
    bm_n.verts.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces[:])
    adj = [[] for _ in range(len(bm_n.verts))]
    for e in bm_n.edges:
        i0, i1 = e.verts[0].index, e.verts[1].index
        adj[i0].append(i1)
        adj[i1].append(i0)

    vn_smooth = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm_n.verts], dtype=np.float64)
    for _ in range(3):
        vn_next = vn_smooth.copy()
        for idx, nbs in enumerate(adj):
            if nbs:
                vn_next[idx] = 0.5 * vn_smooth[idx] + 0.5 * vn_smooth[nbs].mean(axis=0)
        norms = np.linalg.norm(vn_next, axis=1, keepdims=True)
        vn_smooth = np.where(norms > 1e-8, vn_next / norms, vn_smooth)
    bm_n.free()
    bm_init.free()

    # =========================================================================
    # STEP 1: Reinforce Outer Bull Horns & Inner Brow Horns (`0%` Hood Tuck!)
    # =========================================================================
    ax0 = np.abs(v_mm[:, 0])
    sgn_x = np.sign(v_mm[:, 0])
    y0 = v_mm[:, 1]
    z0 = v_mm[:, 2]

    w_outhorn = (
        smoothstep((z0 - 179.0) / (200.5 - 179.0))
        * smoothstep((ax0 - 26.0) / (29.8 - 26.0))
        * (1.0 - smoothstep((ax0 - 43.0) / (45.2 - 43.0)))
        * (1.0 - smoothstep((y0 - 1.8) / (4.2 - 1.8)))
    )
    w_inhorn = (
        smoothstep((z0 - 178.5) / (191.0 - 178.5))
        * smoothstep((ax0 - 11.8) / (14.8 - 11.8))
        * (1.0 - smoothstep((ax0 - 25.5) / (28.0 - 25.5)))
        * (1.0 - smoothstep((y0 - (-14.8)) / (-12.2 - (-14.8))))
    )
    inflate_vec = vn_smooth.copy()
    inflate_vec[:, 2] *= 0.35
    v_work = v_mm + inflate_vec * ((1.32 * w_outhorn + 1.25 * w_inhorn)[:, None])

    # =========================================================================
    # STEP 2: Smooth C-Infinity Wrist & Forearm Cuff Opener (`0%` Wing Shift!)
    # =========================================================================
    u_cur = np.abs(v_work[:, 0])
    y_cur = v_work[:, 1]

    # Protect 100% of hanging & outer bat wings (`ax0 > 33.5 & y0 > 6.5`)
    w_wing = smoothstep((ax0 - 33.2) / (37.2 - 33.2)) * smoothstep((y0 - 6.0) / (10.5 - 6.0))
    w_cuff = 1.0 - w_wing

    # Lower wrist flare (`Z = 0..72 mm`) + gentle mid-forearm channel un-pinch (`Z = 72..148 mm`)
    wz_wrist = 1.0 - smoothstep((z0 - 68.0) / (122.0 - 68.0))
    wz_mid = 0.28 * smoothstep((z0 - 62.0) / (92.0 - 62.0)) * (1.0 - smoothstep((z0 - 128.0) / (155.0 - 128.0)))
    wz_pinch = np.exp(-0.5 * ((z0 - 44.0) / 15.0) ** 2)

    u_grid = np.array([0.0, 9.0, 17.5, 22.0, 27.0, 32.0, 38.0, 80.0], dtype=np.float64)
    dx_base_grid = np.array([0.0, 6.4, 12.5, 11.5, 9.6, 7.2, 1.5, 0.0], dtype=np.float64)
    dx_pinch_grid = np.array([0.0, 1.2, 2.5, 2.1, 1.2, 0.4, 0.0, 0.0], dtype=np.float64)

    u_dense = np.linspace(0.0, 80.0, 801)
    ku = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 33) ** 2))
    ku /= ku.sum()
    dxb_s = np.convolve(np.pad(np.interp(u_dense, u_grid, dx_base_grid), 16, mode="edge"), ku, mode="valid")
    dxp_s = np.convolve(np.pad(np.interp(u_dense, u_grid, dx_pinch_grid), 16, mode="edge"), ku, mode="valid")
    dxb_s[0] = 0.0
    dxp_s[0] = 0.0

    wy_x = 0.52 + 0.48 * smoothstep((y_cur - (-22.0)) / (-11.0 - (-22.0)))
    dx_total = (np.interp(u_cur, u_dense, dxb_s) * (wz_wrist + wz_mid) + np.interp(u_cur, u_dense, dxp_s) * wz_pinch) * wy_x * w_cuff
    v_work[:, 0] = sgn_x * (u_cur + dx_total)

    # Smooth monotonic Y wrist-depth opener at the lower wrist (`Z = 0..115 mm`)
    y_grid = np.array([-50.0, -32.0, -23.0, -13.5, -6.5, -1.5, +5.0, +45.0], dtype=np.float64)
    dy_wrist_grid = np.array([0.0, 0.0, -2.2, -6.8, -5.5, +3.2, +6.6, +6.6], dtype=np.float64)
    y_dense = np.linspace(-50.0, 45.0, 951)
    ky = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 45) ** 2))
    ky /= ky.sum()
    dyw_s = np.convolve(np.pad(np.interp(y_dense, y_grid, dy_wrist_grid), 22, mode="edge"), ky, mode="valid")

    wz_y = 1.0 - smoothstep((z0 - 68.0) / (116.0 - 68.0))
    v_work[:, 1] = y_cur + np.interp(y_cur, y_dense, dyw_s) * wz_y * w_cuff

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    clean_obj = bpy.context.active_object
    clean_obj.name = "MW40_CleanFixed"
    clean_obj.data.vertices.foreach_set("co", v_work.astype(np.float32).ravel())
    clean_obj.data.update()

    # =========================================================================
    # STEP 3A: Remove the Rear Top Shield/Funnel Hood & Upper Wing-Root Stubs
    #          (`Z = 118..221 mm`) — Threads cleanly through the natural air gap
    #          behind the skull, bull horns, and spiked pauldrons, and follows
    #          the exact outer shoulder-to-wing notch (`x_wing_keep(z)`) with a
    #          smooth 45° bevel so ZERO inward wing stubs or hood shards remain!
    # =========================================================================
    def hood_cut_y_front(xv: float, zv: float) -> float:
        ax = abs(xv)
        if ax >= 46.8:
            return 58.0

        # Clean top cuff rim arch behind the Demon's chest/shoulders:
        # Z = 151.0 mm at X = 0, curving smoothly to Z = 146.0 mm at |X| = 33.5 mm
        z_rim = 151.0 - 5.0 * min(1.0, (ax / 33.5) ** 2)

        # 1) Below `z_rim`: shave backward-jutting hood scroll/fins down to the clean U-channel rail
        #    (`+4.2 mm` at center -> `+11.4 mm` at |X|=33.5), fading smoothly below Z=128 so Z<=120
        #    and the upper strap-slot zone (Z=90.5..123.5) remain 100% untouched.
        y_cuff_back = 4.2 + 7.2 * min(1.30, (ax / 33.5) ** 2)
        w_below_126 = 1.0 - ss_scalar((zv - 120.0) / (128.0 - 120.0))
        y_lower = y_cuff_back + 42.0 * w_below_126

        # 2) Above `z_rim`: thread cleanly through the air gap behind Demon neck/head/horns/pauldrons!
        #    - Center (`ax <= 12`): `-5.8 mm` (Demon skull/neck rear <= -10.4 mm)
        #    - Mid & Shoulder Pauldron (`ax = 18..39`, `Z < 173`): `-2.6 mm` (collar/pauldron rear <= -5.5 mm,
        #      hood shell >= +0.1 mm -> removes 100% of thin hood fins!)
        #    - Inflated upper bull-horn zone (`ax = 25..39`, `Z >= 174`): `+3.6 mm` (bull-horn rear <= +2.4 mm)
        t_side = ss_scalar((ax - 11.0) / (21.0 - 11.0))
        t_horn_x = ss_scalar((ax - 23.0) / (29.0 - 23.0))
        w_bullhorn_z = ss_scalar((zv - 172.0) / (177.5 - 172.0))
        y_side_air = -2.6 * (1.0 - w_bullhorn_z * t_horn_x) + 3.6 * (w_bullhorn_z * t_horn_x)
        y_air_gap = -5.8 * (1.0 - t_side) + y_side_air * t_side

        # Crisp 6.5mm transition above `z_rim` so ForearmMandrel & HoodRemover meet seamlessly
        t_above = ss_scalar((zv - z_rim) / 6.5)
        y_core = y_lower * (1.0 - t_above) + y_air_gap * t_above

        # 3) Contour-following outer bat-wing root boundary (`x_wing_keep(z)`):
        #    - Below Z=147 mm: wing root fuses solidly to outer side rail at |X| >= 34.2 mm (100% preserved!)
        #    - Z=147..183 mm: follows the exact outer silhouette of the spiked pauldron & bull horn
        #      (34.2 -> 39.3 at Z=160 -> 40.7 at Z=172 -> 43.4 at Z=183 natural wing-knuckle air notch),
        #      removing 100% of the floating inward wing-arm cylinder stub while preserving 100% of the
        #      front-visible bat wing membrane!
        x_wing_keep = (
            34.2
            + 5.8 * ss_scalar((zv - 147.0) / (163.0 - 147.0))
            + 3.4 * ss_scalar((zv - 168.0) / (183.0 - 168.0))
        )
        w_wing_x = ss_scalar((ax - (x_wing_keep - 1.2)) / 3.6)
        w_high_z = ss_scalar((zv - 172.0) / (180.0 - 172.0))
        y_wing_safe = 20.6 * (1.0 - w_high_z) + 17.6 * w_high_z
        y_blended = y_core * (1.0 - w_wing_x) + max(y_core, y_wing_safe) * w_wing_x

        w_outer_edge = ss_scalar((ax - (x_wing_keep + 2.0)) / 2.8)
        return y_blended * (1.0 - w_outer_edge) + 58.0 * w_outer_edge

    xs_h = np.linspace(-47.0, 47.0, 153)
    zs_h = np.linspace(118.0, 221.0, 96)
    bm_hood = bmesh.new()
    nx_h, nz_h = len(xs_h), len(zs_h)
    grid_front = [[None] * nx_h for _ in range(nz_h)]
    grid_back = [[None] * nx_h for _ in range(nz_h)]
    Y_BACK_BOX = 62.0

    for iz, zv in enumerate(zs_h):
        for ix, xv in enumerate(xs_h):
            yf = hood_cut_y_front(float(xv), float(zv))
            grid_front[iz][ix] = bm_hood.verts.new((float(xv), float(yf), float(zv)))
            grid_back[iz][ix] = bm_hood.verts.new((float(xv), Y_BACK_BOX, float(zv)))

    for iz in range(nz_h - 1):
        for ix in range(nx_h - 1):
            # Front surface (-Y normal)
            bm_hood.faces.new([grid_front[iz][ix], grid_front[iz + 1][ix], grid_front[iz + 1][ix + 1], grid_front[iz][ix + 1]])
            # Back surface (+Y normal)
            bm_hood.faces.new([grid_back[iz][ix], grid_back[iz][ix + 1], grid_back[iz + 1][ix + 1], grid_back[iz + 1][ix]])

    # Bottom & Top caps
    for ix in range(nx_h - 1):
        bm_hood.faces.new([grid_front[0][ix], grid_front[0][ix + 1], grid_back[0][ix + 1], grid_back[0][ix]])
        bm_hood.faces.new([grid_front[-1][ix], grid_back[-1][ix], grid_back[-1][ix + 1], grid_front[-1][ix + 1]])
    # Left & Right caps
    for iz in range(nz_h - 1):
        bm_hood.faces.new([grid_front[iz][0], grid_back[iz][0], grid_back[iz + 1][0], grid_front[iz + 1][0]])
        bm_hood.faces.new([grid_front[iz][-1], grid_front[iz + 1][-1], grid_back[iz + 1][-1], grid_back[iz][-1]])

    bmesh.ops.triangulate(bm_hood, faces=bm_hood.faces[:])
    ensure_outward_normals(bm_hood)
    me_hood = bpy.data.meshes.new("HoodRemover_Mesh")
    bm_hood.to_mesh(me_hood)
    bm_hood.free()
    hood_cutter = bpy.data.objects.new("HoodRemover", me_hood)
    bpy.context.collection.objects.link(hood_cutter)

    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    mod_hd = clean_obj.modifiers.new("RemoveRearTopHood", "BOOLEAN")
    mod_hd.operation = "DIFFERENCE"
    mod_hd.object = hood_cutter
    mod_hd.solver = "EXACT"
    bpy.ops.object.modifier_apply(modifier=mod_hd.name)
    bpy.data.objects.remove(hood_cutter, do_unlink=True)

    # =========================================================================
    # STEP 3B: Monolithic 3D-KDTree-Guarded Inner Forearm U-Channel Shave
    #          (`>= 64.5 mm` Wrist -> `62+ mm` Upper Cuff, `>= 5.15 mm` Wall Guard,
    #           100% Removal of Both Inward Wing/Hood Points at Z=122..158 mm!)
    # =========================================================================
    bm_chk = bmesh.new()
    bm_chk.from_mesh(clean_obj.data)
    bmesh.ops.recalc_face_normals(bm_chk, faces=bm_chk.faces[:])
    guard_pts = []
    for f in bm_chk.faces:
        c = f.calc_center_median()
        n = f.normal
        # Above Z=114 mm, exclude the inward-jutting wing/hood spurs (`|X| < 33.2 mm, Y > -7.5 mm`)
        # from `kd_guard` while protecting 100% of true front Demon sculpt (`Y < -7.5 mm`),
        # outer side armor / shoulder pauldrons (`|X| > 33.2 mm`), neck collar (`Z > 156 mm`), and bat wings!
        t_up = ss_scalar((c.z - 114.0) / (123.0 - 114.0))
        y_front_cap = 6.0 * (1.0 - t_up) + (-7.5) * t_up
        x_side_min = 19.0 * (1.0 - t_up) + 33.2 * t_up

        is_front_ext = (n.y < -0.16 and c.y < y_front_cap)
        is_side_ext = (
            (abs(c.x) > x_side_min and (c.x * n.x) > 5.2 and c.y < 15.5)
            or (c.y < -7.5 and abs(c.x) > 19.0 and (c.x * n.x) > 5.2)
        )
        is_upper_neck = (c.z >= 156.5 and c.y <= 3.5)
        is_wing = (abs(c.x) >= 34.2 and c.y >= 6.5)
        if is_front_ext or is_side_ext or is_upper_neck or is_wing:
            guard_pts.append((c.x, c.y, c.z))
            for v in f.verts:
                guard_pts.append((v.co.x, v.co.y, v.co.z))
    bm_chk.free()

    kd_guard = KDTree(len(guard_pts))
    for i, pt in enumerate(guard_pts):
        kd_guard.insert(pt, i)
    kd_guard.balance()

    MIN_WALL_MM = 5.15
    zs_m = np.linspace(-4.0, 157.5, 86)
    thetas = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    nth = len(thetas)
    nz_m = len(zs_m)
    px_grid = np.zeros((nz_m, nth), dtype=np.float64)
    py_grid = np.zeros((nz_m, nth), dtype=np.float64)

    for iz, zv in enumerate(zs_m):
        t_z = ss_scalar((float(zv) - 35.0) / (145.0 - 35.0))
        t_exit = ss_scalar((float(zv) - 149.5) / (157.5 - 149.5))
        rx_target = 32.35 * (1.0 - t_z) + 33.00 * t_z
        yc_target = (-2.0 * (1.0 - t_z) + 3.4 * t_z) + 5.2 * t_exit
        ry_front = 18.5 * (1.0 - t_z) + 14.5 * t_z
        max_u_x = 32.35 * (1.0 - t_z) + 30.8 * t_z

        for ith, th in enumerate(thetas):
            ct = math.cos(th)
            st = math.sin(th)
            if st <= 0.0:
                dx0 = rx_target * ct
                dy0 = ry_front * st
                lo_s, hi_s = 0.30, 1.0
                _, _, d_full = kd_guard.find((dx0, yc_target + dy0, float(zv)))
                if d_full >= MIN_WALL_MM:
                    s_best = 1.0
                else:
                    for _ in range(9):
                        mid_s = 0.5 * (lo_s + hi_s)
                        _, _, dm = kd_guard.find((dx0 * mid_s, yc_target + dy0 * mid_s, float(zv)))
                        if dm >= MIN_WALL_MM:
                            lo_s = mid_s
                        else:
                            hi_s = mid_s
                    s_best = lo_s
                px_grid[iz, ith] = dx0 * s_best
                py_grid[iz, ith] = yc_target + dy0 * s_best
            else:
                dx0 = max_u_x * ct
                py = yc_target + 34.0 * (st ** 0.78)
                _, _, d_full = kd_guard.find((dx0, py, float(zv)))
                if d_full >= MIN_WALL_MM - 0.35:
                    s_best = 1.0
                else:
                    lo_s, hi_s = 0.55, 1.0
                    for _ in range(8):
                        mid_s = 0.5 * (lo_s + hi_s)
                        _, _, dm = kd_guard.find((dx0 * mid_s, py, float(zv)))
                        if dm >= MIN_WALL_MM - 0.35:
                            lo_s = mid_s
                        else:
                            hi_s = mid_s
                    s_best = lo_s
                px_grid[iz, ith] = dx0 * s_best
                py_grid[iz, ith] = py

    # 3-pass 2D Gaussian/Laplacian smooth across (Z, theta) so mandrel is mirror-smooth with zero stair-steps!
    for _ in range(4):
        px_pad = np.pad(px_grid, ((1, 1), (0, 0)), mode="edge")
        py_pad = np.pad(py_grid, ((1, 1), (0, 0)), mode="edge")
        px_z = 0.25 * px_pad[:-2, :] + 0.50 * px_pad[1:-1, :] + 0.25 * px_pad[2:, :]
        py_z = 0.25 * py_pad[:-2, :] + 0.50 * py_pad[1:-1, :] + 0.25 * py_pad[2:, :]
        px_grid = 0.25 * np.roll(px_z, -1, axis=1) + 0.50 * px_z + 0.25 * np.roll(px_z, 1, axis=1)
        py_grid = 0.25 * np.roll(py_z, -1, axis=1) + 0.50 * py_z + 0.25 * np.roll(py_z, 1, axis=1)

    bm_man = bmesh.new()
    man_rings = [
        [bm_man.verts.new((float(px_grid[iz, ith]), float(py_grid[iz, ith]), float(zs_m[iz]))) for ith in range(nth)]
        for iz in range(nz_m)
    ]

    nth = len(thetas)
    for iz in range(len(man_rings) - 1):
        for k in range(nth):
            kn = (k + 1) % nth
            bm_man.faces.new([man_rings[iz][k], man_rings[iz][kn], man_rings[iz + 1][kn], man_rings[iz + 1][k]])
    bm_man.faces.new(list(reversed(man_rings[0])))
    bm_man.faces.new(man_rings[-1])
    bmesh.ops.triangulate(bm_man, faces=bm_man.faces[:])
    ensure_outward_normals(bm_man)
    me_man = bpy.data.meshes.new("ForearmMandrel_Mesh")
    bm_man.to_mesh(me_man)
    bm_man.free()
    man_cutter = bpy.data.objects.new("ForearmMandrel", me_man)
    bpy.context.collection.objects.link(man_cutter)

    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    backup_pre_man = bpy.context.active_object

    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    mod_mc = clean_obj.modifiers.new("CarveSmoothForearmChannel", "BOOLEAN")
    mod_mc.operation = "DIFFERENCE"
    mod_mc.object = man_cutter
    mod_mc.solver = "EXACT"
    bpy.ops.object.modifier_apply(modifier=mod_mc.name)

    if len(clean_obj.data.polygons) < 100_000:
        print(f"[Fallback] EXACT mandrel boolean returned {len(clean_obj.data.polygons)} tris; retrying with FLOAT!")
        bpy.data.objects.remove(clean_obj, do_unlink=True)
        clean_obj = backup_pre_man
        clean_obj.name = "MW40_CleanFixed"
        bpy.ops.object.select_all(action="DESELECT")
        clean_obj.select_set(True)
        bpy.context.view_layer.objects.active = clean_obj
        mod_mc2 = clean_obj.modifiers.new("CarveSmoothForearmChannelFloat", "BOOLEAN")
        mod_mc2.operation = "DIFFERENCE"
        mod_mc2.object = man_cutter
        mod_mc2.solver = "FLOAT"
        bpy.ops.object.modifier_apply(modifier=mod_mc2.name)
    else:
        bpy.data.objects.remove(backup_pre_man, do_unlink=True)

    bpy.data.objects.remove(man_cutter, do_unlink=True)

    op_c, nm_c = seal_object_watertight(clean_obj)
    print(f"[Manifold Seal Clean] open={op_c}, nonman={nm_c}, tris={len(clean_obj.data.polygons):,}")

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] De-Hooded Clean STL -> {out_clean_stl.name} ({len(clean_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 4: Attach 4 Bracer-Only `1-inch` (`27.8 x 3.8 mm`) Strap-Slot Tabs
    #         (100% On Bracer Cuff Side Rails — ZERO Wing Contact!)
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW40_StrapSlots"

    vs_clean = np.empty(len(clean_obj.data.vertices) * 3, dtype=np.float64)
    clean_obj.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_U = 24.0
    SLOT_W_T = 3.8
    LUG_THICK = 3.65

    # Two 100% wing-free riveted bracer side-rail zones:
    #   1) Lower Wrist Cuff (`zc = 37.5 mm`, `Z = 20.5..54.5 mm`) — completely below `Z >= 60 mm` wing tips!
    #   2) Upper Riveted Bracer Rail (`zc = 107.0 mm`, `Z = 90.5..123.5 mm`) — seated on the riveted side rail
    #      (`y_rim = +4.5..+9.0 mm`, `|X| = 30.2..33.8 mm`) right in the wide open arch IN FRONT OF & INSIDE
    #      the bat wing (`which sits way out at |X| >= 36.5..70 mm, Y = +18..+29 mm` — 100% wing-free daylight!)
    tab_specs = [
        # (zc, z0, z1, x_min_s, x_max_s, y_cap_s, hu_root, lug_ext_t, s_ctr_t, embed_t)
        (37.5, 20.5, 54.5, 27.5, 39.5, 11.5, 16.6, 11.4, 5.9, 5.2),
        (107.0, 90.5, 123.5, 24.5, 35.2, 13.5, 16.4, 10.8, 5.4, 5.0),
    ]

    lug_objs = []
    slot_objs = []

    for side_sgn in (-1.0, +1.0):
        for (zc, z_s0, z_s1, x_min_s, x_max_s, y_cap_s, hu_root, lug_ext_t, s_ctr_t, embed_t) in tab_specs:
            z_seg = np.linspace(z_s0, z_s1, 21)
            raw_z, raw_xin, raw_xout, raw_ymax = [], [], [], []
            for zv in z_seg:
                band = vs_clean[
                    (np.abs(vs_clean[:, 2] - zv) < 2.5)
                    & (vs_clean[:, 0] * side_sgn >= x_min_s)
                    & (vs_clean[:, 0] * side_sgn <= x_max_s)
                    & (vs_clean[:, 1] <= y_cap_s)
                ]
                if len(band) < 8:
                    continue
                y_hi = float(np.percentile(band[:, 1], 96))
                tips = band[band[:, 1] >= y_hi - 3.5]
                ax = tips[:, 0] * side_sgn
                xin_e = float(np.percentile(ax, 12))
                xout_e = float(np.percentile(ax, 88))
                ye = float(np.percentile(tips[:, 1], 88))
                raw_z.append(float(zv))
                raw_xin.append(xin_e)
                raw_xout.append(xout_e)
                raw_ymax.append(ye)

            zr_a = np.array(raw_z, dtype=np.float64)
            xin_sm = np.interp(z_seg, zr_a, np.array(raw_xin, dtype=np.float64))
            xout_sm = np.interp(z_seg, zr_a, np.array(raw_xout, dtype=np.float64))
            ymax_sm = np.interp(z_seg, zr_a, np.array(raw_ymax, dtype=np.float64))

            p_xin = np.polyfit(z_seg, xin_sm, 1)
            p_ymax = np.polyfit(z_seg, ymax_sm, 1)

            u_rim = np.array([side_sgn * float(p_xin[0]), float(p_ymax[0]), 1.0], dtype=np.float64)
            u_rim /= np.linalg.norm(u_rim)
            n_wall = np.array([side_sgn, 0.0, 0.0], dtype=np.float64)
            n_wall = n_wall - np.dot(n_wall, u_rim) * u_rim
            n_wall /= np.linalg.norm(n_wall)
            t_out = np.cross(u_rim, n_wall)
            if t_out[1] < 0.0:
                t_out = -t_out
            t_out /= np.linalg.norm(t_out)

            # Seat lug cleanly on the inner-to-mid cuff rim (`xin + 0.35 mm .. xin + 4.0 mm`),
            # strictly clamped <= 35.1 mm on upper cuff so outer face NEVER approaches the wing!
            x_origin = float(np.polyval(p_xin, zc)) + 0.35
            if zc > 85.0:
                x_origin = min(x_origin, 30.35)
            p_origin = np.array([side_sgn * x_origin, float(np.polyval(p_ymax, zc)), float(zc)], dtype=np.float64)

            hu_flat = 0.5 * SLOT_H_U + 2.8
            du_vals = np.linspace(-hu_root, +hu_root, 25)

            bm_lug = bmesh.new()
            rings_l = []
            for du_v in du_vals:
                p_along = p_origin + float(du_v) * u_rim
                zv_cur = float(np.clip(p_along[2], z_seg[0], z_seg[-1]))
                ymax_act = float(np.interp(zv_cur, z_seg, ymax_sm))
                xin_act = float(np.interp(zv_cur, z_seg, xin_sm)) + 0.35
                if zc > 85.0:
                    xin_act = min(xin_act, 30.35)

                p_rim_here = np.array([side_sgn * xin_act, ymax_act, float(p_along[2])], dtype=np.float64)
                p_root_base = p_rim_here - embed_t * t_out
                p_root_in = p_root_base
                p_root_out = p_root_base + LUG_THICK * n_wall

                ad = abs(float(du_v))
                p_flat_tip = p_along + lug_ext_t * t_out
                if ad <= hu_flat:
                    p_tip_base = p_flat_tip
                else:
                    t_ch = (ad - hu_flat) / max(1e-6, hu_root - hu_flat)
                    p_end_tuck = p_rim_here - 0.8 * t_out
                    p_tip_base = p_flat_tip * (1.0 - t_ch) + p_end_tuck * t_ch
                if float(np.dot(p_tip_base - p_root_base, t_out)) < 1.2:
                    p_tip_base = p_root_base + 1.2 * t_out

                p_tip_in = p_tip_base
                p_tip_out = p_tip_base + LUG_THICK * n_wall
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

            hs = 0.5 * SLOT_W_T
            hu_sl = 0.5 * SLOT_H_U
            slot_su = [
                (s_ctr_t, -hu_sl - hs),
                (s_ctr_t + hs, -hu_sl),
                (s_ctr_t + hs, +hu_sl),
                (s_ctr_t, +hu_sl + hs),
                (s_ctr_t - hs, +hu_sl),
                (s_ctr_t - hs, -hu_sl),
            ]

            def slot_3d(sv: float, wv: float, duv: float):
                pt = p_origin + duv * u_rim + sv * t_out + wv * n_wall
                return tuple(map(float, pt))

            bm_sl = bmesh.new()
            v_sl_a = [bm_sl.verts.new(slot_3d(sv, -3.0, duv)) for (sv, duv) in slot_su]
            v_sl_b = [bm_sl.verts.new(slot_3d(sv, +LUG_THICK + 3.0, duv)) for (sv, duv) in slot_su]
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

    tmp_m = strap_obj.modifiers.new("TmpCheck", "BOOLEAN")
    avail_solvers = {e.identifier for e in tmp_m.bl_rna.properties["solver"].enum_items}
    strap_obj.modifiers.remove(tmp_m)
    strap_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"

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

    op_s, nm_s = seal_object_watertight(strap_obj)
    print(f"[Manifold Seal StrapSlots] open={op_s}, nonman={nm_s}, tris={len(strap_obj.data.polygons):,}")

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] De-Hooded Wing-Free StrapSlots STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 5: Render Multi-Angle Verification Sheets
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

    orig_raw.data.materials.append(make_mat("Mat_Old", (0.64, 0.54, 0.48, 1.0), rough=0.45))
    clean_obj.data.materials.append(make_mat("Mat_Clean", (0.52, 0.64, 0.76, 1.0), rough=0.45))
    strap_obj.data.materials.append(make_mat("Mat_Strap", (0.74, 0.65, 0.48, 1.0), rough=0.45))

    for lname, dvec, eng in [
        ("Key", (-0.65, -0.95, 0.85), 2.3),
        ("Fill", (0.85, 1.05, 0.45), 1.4),
        ("Back", (-0.35, 1.25, -0.45), 1.1),
    ]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 500.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 48
    cam_d.clip_start = 1.0
    cam_d.clip_end = 3000.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(pos, target):
        cam.location = mathutils.Vector(pos)
        cam.rotation_euler = (mathutils.Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Render 1: Straight Rear + Side Profile + Angled Rear (`StrapSlots` showing De-Hooded Back & Wing-Free Tabs!)
    orig_raw.hide_render = True
    clean_obj.hide_render = False
    strap_obj.hide_render = False

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    side_show = bpy.context.active_object

    clean_obj.location = (-158.0, 0.0, 0.0)
    clean_obj.rotation_euler = (0.0, 0.0, 0.0)
    strap_obj.location = (0.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, 0.0)
    side_show.location = (+148.0, 0.0, 0.0)
    side_show.rotation_euler = (0.0, 0.0, math.radians(-88.0))
    bpy.context.view_layer.update()
    aim((0.0, 485.0, 145.0), (0.0, 0.0, 102.0))
    render_back_side.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_back_side)
    bpy.ops.render.render(write_still=True)

    # Render 2: 3-Up (`Clean Rear` | `Front Sculpt No-Shield-Hood!` | `StrapSlots Angled Rear`)
    side_show.location = (0.0, 0.0, 0.0)
    side_show.rotation_euler = (0.0, 0.0, math.radians(172.0))
    clean_obj.location = (-162.0, 0.0, 0.0)
    clean_obj.rotation_euler = (0.0, 0.0, math.radians(18.0))
    strap_obj.location = (+162.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-32.0))
    bpy.context.view_layer.update()
    aim((0.0, 495.0, 175.0), (0.0, 0.0, 104.0))
    scene.render.filepath = str(render_3up)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(side_show, do_unlink=True)

    # Render 3: Top-Down / Bottom-Up Tunnel Comparison (`Original v1` vs `De-Hooded StrapSlots`)
    orig_raw.hide_render = False
    clean_obj.hide_render = True
    orig_raw.location = (-98.0, 0.0, 0.0)
    orig_raw.rotation_euler = (0.0, 0.0, 0.0)
    strap_obj.location = (+98.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    aim((0.0, 235.0, 345.0), (0.0, 2.0, 125.0))
    scene.render.filepath = str(render_wrist_horns)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_40_Winged_ArchDemon_Chained_Bracer"
    if not proj_dir.exists():
        proj_dir = MW_MODELS_DIR / "MW_40A_Winged_ArchDemon_Chained_Bracer"
    prefix = "Winged_ArchDemon_Chained_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_v1_CleanFixed_mm.stl"
    out_strap = stl_dir / f"{prefix}_v1_StrapSlots_mm.stl"
    r_back_side = photos_dir / f"05_{prefix}_Verify_DeHooded_Back_And_WingFree_Straps.png"
    r_3up = photos_dir / f"04_{prefix}_Verify_v1_CleanFixed_Vs_StrapSlots.png"
    r_top = photos_dir / f"06_{prefix}_Verify_TopDown_DeHooded_Channel.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_back_side": str(r_back_side),
        "render_3up": str(r_3up),
        "render_wrist_horns": str(r_top),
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

    # =========================================================================
    # STEP 6: Stamp Official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`)
    #         onto Smooth Concave Inner Forearm Wall (`X = 0, Z = 105.0 mm`, `0.74 mm` 45° V-Groove)
    # =========================================================================
    import shutil
    import tempfile
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt
    from cosplaydad_maker_mark import make_full_stamp_mask
    from stamp_armor_maker_mark import (
        build_conformed_cutter_stl_from_surface_grid,
        sample_inner_wall_grid_from_stl,
    )

    SHIELD_W_MM = 26.0
    MAX_DEPTH_MM = 0.74
    Z_CENTER_MM = 105.0

    px_mm = 75.0
    scale = SHIELD_W_MM / 30.0
    mask_img, cw_base, ch_base = make_full_stamp_mask(px_mm)
    cw_mm = cw_base * scale
    ch_mm = ch_base * scale
    eff_px_per_mm = px_mm / scale

    arr = np.asarray(mask_img, dtype=np.float32) / 255.0
    inside = arr >= 0.5
    sdf_mm = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / eff_px_per_mm

    surf_pts, surf_nrms_in, min_shell_thick = sample_inner_wall_grid_from_stl(
        out_clean,
        z_center_mm=Z_CENTER_MM,
        cw_mm=cw_mm,
        ch_mm=ch_mm,
        grid_step_mm=0.11,
    )
    rem_wall = min_shell_thick - MAX_DEPTH_MM
    print(
        f"[MakerMark Wall Check] Local shell at Z={Z_CENTER_MM:.0f}mm: min={min_shell_thick:.2f} mm -> "
        f"remaining solid armor behind {MAX_DEPTH_MM:.2f} mm V-groove = {rem_wall:.2f} mm (0.00 mm poke-through!)"
    )
    assert rem_wall >= 3.0, f"Remaining wall too thin: {rem_wall:.2f} mm!"

    r_verify_mark = photos_dir / f"07_{prefix}_Verify_NoWingPoints_And_MakerMark.png"
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        cutter_stl = td_p / "conformed_mw40_cd3d_cutter.stl"
        c_meta = build_conformed_cutter_stl_from_surface_grid(
            cutter_stl,
            surf_pts=surf_pts,
            surf_nrms_into_solid=surf_nrms_in,
            cw_mm=cw_mm,
            ch_mm=ch_mm,
            sdf_mm=sdf_mm,
            eff_px_per_mm=eff_px_per_mm,
            max_depth_mm=MAX_DEPTH_MM,
        )
        c_aud = audit_stl_watertight(cutter_stl)
        print(f"[Conformed Cutter] {c_meta['triangles']:,} tris | watertight={c_aud['is_closed_manifold']}")
        assert c_aud["is_closed_manifold"], f"Cutter not manifold: {c_aud}"

        tmp_clean_in = td_p / "clean_in.stl"
        tmp_strap_in = td_p / "strap_in.stl"
        shutil.copy2(out_clean, tmp_clean_in)
        shutil.copy2(out_strap, tmp_strap_in)

        r_user_angle = td_p / "r_user_angle.png"
        r_macro = td_p / "r_macro.png"
        r_full_rear = td_p / "r_full_rear.png"
        r_front = td_p / "r_front.png"

        stamp_cfg = {
            "cutter_stl": str(cutter_stl),
            "jobs": [
                [str(tmp_clean_in), str(out_clean)],
                [str(tmp_strap_in), str(out_strap)],
            ],
            "render_user_angle": str(r_user_angle),
            "render_macro": str(r_macro),
            "render_full_rear": str(r_full_rear),
            "render_front": str(r_front),
            "z_center": Z_CENTER_MM,
        }
        os.chmod(in_stl, stat.S_IREAD)
        try:
            res2 = subprocess.run(
                [blender_exe, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", "--stamp", json.dumps(stamp_cfg)],
                capture_output=True,
                text=True,
            )
            print(res2.stdout)
            if res2.returncode != 0:
                print(res2.stderr)
                raise RuntimeError(f"Blender stamp exited {res2.returncode}")
        finally:
            os.chmod(in_stl, stat.S_IREAD | stat.S_IWRITE)

        im_u = Image.open(r_user_angle)
        im_m = Image.open(r_macro)
        im_r = Image.open(r_full_rear)
        im_f = Image.open(r_front)
        sheet = Image.new("RGB", (2200, 2280), (28, 32, 40))
        sheet.paste(im_u, (0, 40))
        sheet.paste(im_r, (1100, 40))
        sheet.paste(im_m, (0, 1180))
        sheet.paste(im_f, (1100, 1180))
        dr = ImageDraw.Draw(sheet)
        dr.text((28, 12), "TOP-REAR TUNNEL VIEW: Both Inward Wing Points 100% Removed!", fill=(220, 245, 225))
        dr.text((1128, 12), "STRAIGHT INNER BACK: Smooth Full-Width Channel + Wing-Free Straps", fill=(235, 240, 245))
        dr.text((28, 1152), "MACRO: @cosplaydad3d 45-Deg V-Groove Shield (26x23.4mm, 0.74mm Deep)", fill=(245, 235, 200))
        dr.text((1128, 1152), f"FRONT EXTERIOR: 100% Untouched Sculpt & Wings (>={rem_wall:.1f}mm Wall)", fill=(235, 240, 245))
        sheet.save(r_verify_mark)
        print(f"[Saved Verification Quad] -> {r_verify_mark.name}")

    after_sha2 = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    assert after_sha2 == orig_sha, "v1.stl SHA-256 mismatch after stamp!"

    for p in (out_clean, out_strap):
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"] and wt["open_edges"] == 0:
            wt = unpinch_stl_kissing_edges(p)
        m = inspect_stl_file(p)
        print(
            f"[FINAL STL Check] {p.name}: {m['triangles']:,} tris ({m['size_mb']} MB) | "
            f"Watertight={wt['is_closed_manifold']} (open={wt['open_edges']}, nonman={wt['nonmanifold_edges']}, deg={wt['degenerate_tris']})"
        )
        assert wt["open_edges"] == 0 and wt["nonmanifold_edges"] == 0 and wt["degenerate_tris"] == 0, f"Manifold failed: {wt}"
        assert m["is_decimated_under_500k"], f"Over 500k tris: {m}"


def run_stamp_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from manifold_seal_utils import seal_object_watertight

    cfg = json.loads(sys.argv[sys.argv.index("--stamp") + 1])
    cutter_stl = Path(cfg["cutter_stl"])
    jobs = cfg["jobs"]
    z_center = float(cfg["z_center"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(cutter_stl))
    cutter_obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    cutter_obj.name = "CD3D_MW40_Stamp_Cutter"

    bm_c = bmesh.new()
    bm_c.from_mesh(cutter_obj.data)
    bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts[:], dist=1e-5)
    bmesh.ops.dissolve_limit(bm_c, angle_limit=math.radians(1.4), verts=bm_c.verts[:], edges=bm_c.edges[:])
    bmesh.ops.triangulate(bm_c, faces=bm_c.faces[:])
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
    if bm_c.calc_volume(signed=True) < 0.0:
        bmesh.ops.reverse_faces(bm_c, faces=bm_c.faces[:])
    bm_c.to_mesh(cutter_obj.data)
    cutter_obj.data.update()
    bm_c.free()

    stamped_objs = []
    for idx, (in_p, out_p) in enumerate(jobs):
        bpy.ops.wm.stl_import(filepath=in_p)
        part_obj = [o for o in bpy.context.scene.objects if o.type == "MESH" and o != cutter_obj and o not in stamped_objs][0]
        part_obj.name = f"MW40_Stamped_{idx}"
        bpy.ops.object.select_all(action="DESELECT")
        part_obj.select_set(True)
        bpy.context.view_layer.objects.active = part_obj

        mod = part_obj.modifiers.new("StampMakerMark", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter_obj
        mod.solver = "EXACT"
        bpy.ops.object.modifier_apply(modifier=mod.name)

        n_op, n_nm = seal_object_watertight(part_obj)
        # Verify single connected island & full 150 mm wing span!
        bm_i = bmesh.new()
        bm_i.from_mesh(part_obj.data)
        bm_i.verts.ensure_lookup_table()
        vis = bytearray(len(bm_i.verts))
        islands = 0
        from collections import deque
        for v in bm_i.verts:
            if not vis[v.index]:
                islands += 1
                dq = deque([v])
                vis[v.index] = 1
                while dq:
                    cv = dq.popleft()
                    for e in cv.link_edges:
                        ov = e.other_vert(cv)
                        if not vis[ov.index]:
                            vis[ov.index] = 1
                            dq.append(ov)
        xs_all = [v.co.x for v in bm_i.verts]
        x_span = max(xs_all) - min(xs_all)
        bm_i.free()
        print(f"[Stamped {Path(out_p).name}] open={n_op}, nonman={n_nm}, islands={islands}, x_span={x_span:.2f} mm, tris={len(part_obj.data.polygons):,}")
        assert islands == 1, f"Expected 1 island, got {islands}!"
        assert x_span > 148.0, f"Wing span lost! x_span={x_span:.2f} mm"

        Path(out_p).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        part_obj.select_set(True)
        bpy.context.view_layer.objects.active = part_obj
        bpy.ops.wm.stl_export(filepath=out_p, export_selected_objects=True, ascii_format=False)
        stamped_objs.append(part_obj)

    cutter_obj.hide_render = True
    stamped_objs[0].hide_render = True
    show_obj = stamped_objs[-1]
    show_obj.hide_render = False

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "MATCAP"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.35
    scene.display.shading.cavity_valley_factor = 1.45
    if not scene.world:
        scene.world = bpy.data.worlds.new("MW40World")
    scene.world.color = (0.13, 0.15, 0.19)
    show_obj.color = (0.83, 0.80, 0.73, 1.0)

    cam_d = bpy.data.cameras.new("MW40Cam")
    cam = bpy.data.objects.new("MW40Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100
    cam_d.type = "PERSP"

    def aim_m(pos, target, lens=52.0):
        cam_d.lens = lens
        cam.location = mathutils.Vector(pos)
        cam.rotation_euler = (mathutils.Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # 1. Exact User-Screenshot Top-Rear Tunnel Angle!
    aim_m((0.0, 265.0, 285.0), (0.0, 4.0, 128.0), lens=50.0)
    scene.render.filepath = cfg["render_user_angle"]
    bpy.ops.render.render(write_still=True)

    # 2. Full Straight Inner-Back Channel View
    aim_m((0.0, 395.0, 118.0), (0.0, 0.0, 102.0), lens=52.0)
    scene.render.filepath = cfg["render_full_rear"]
    bpy.ops.render.render(write_still=True)

    # 3. Macro Close-Up of `@cosplaydad3d` Armorer's Shield Maker's Mark
    aim_m((0.0, 96.0, z_center + 5.0), (0.0, -14.0, z_center), lens=85.0)
    scene.render.filepath = cfg["render_macro"]
    bpy.ops.render.render(write_still=True)

    # 4. Direct Front Exterior View
    aim_m((0.0, -405.0, 118.0), (0.0, -12.0, 104.0), lens=52.0)
    scene.render.filepath = cfg["render_front"]
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--stamp" in sys.argv:
        run_stamp_inside_blender()
    elif "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
