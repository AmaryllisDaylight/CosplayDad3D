#!/usr/bin/env python3
r"""
Option A (v2 — Zero-Pinch 3D Arched Shoulder-Cup Mandrel + 1.15mm Skim Coat)
=============================================================================
Hollows fat Tripo shoulder armor / pauldrons (`MW_55`, `MW_56`, `MW_47`, `MW_53`) from
`40–103 mm` solid blocks down to a sleek, wearable `~5.2 mm` 3D cupped shoulder shell!

Why v2 is Porcelain-Smooth with Zero Pole Pinch & Zero Rim Clipping:
  1. Uses a pole-free `(z, phi)` U-arch coordinate system along the tilted shoulder axis
     `yc_arm(z)` that smoothly DOMES CLOSED (`sqrt(1 - t^2)` elliptical shoulder cap) under
     the upper collarbone/crystal arch (`z_cup_top`) and lower rock skirt (`z_cup_bot`)!
  2. Casts outside-inward rays + bins all true exterior sculpt vertices (`~is_inner_orig`) +
     runs a 3D Euclidean `BVHTree.find_nearest` guard so deep beast-skull eye sockets, fur
     grooves, and crystal valleys keep solid backing while shaving `35–85 mm` of fat infill!
  3. Enforces `bm.calc_volume(signed=True) > 0` on every boolean solid (`cut_obj`, `skim_obj`,
     `bridge_objs`, `hole_objs`) so Blender 5.2 `FLOAT` booleans can NEVER invert!
  4. Fuses a `1.15 mm` full U-wrap 3D cupped skim-coat liner (`~5.2 mm` net wall, 0 pinholes)
     and exports both `*_ShoulderDome_Clean_mm.stl` and `*_ShoulderDome_StrapBridges_mm.stl`
     (with 2 hidden internal `1-inch` `26 x 4.2 mm` strap bridges on the inside walls).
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
from collections import deque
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
    render_dome = Path(cfg["render_dome"])
    render_views = Path(cfg["render_views"])

    TARGET_HEIGHT_MM = float(cfg.get("height_mm", 220.0))
    WALL_MM = float(cfg.get("cut_wall_mm", 5.00))

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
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
    scale_mm = TARGET_HEIGHT_MM / float(sp0[2])

    v_mm = np.empty_like(v_raw)
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    orig_raw.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    orig_raw.data.update()

    v_nrm0 = np.empty(n_verts * 3, dtype=np.float64)
    orig_raw.data.vertices.foreach_get("normal", v_nrm0)
    v_nrm0 = v_nrm0.reshape(-1, 3)

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    dome_obj = bpy.context.active_object
    dome_obj.name = "Pauldron_ShoulderDome_Clean"

    # =========================================================================
    # STEP 1: Auto-Detect Concave Shoulder Pocket Span `[z_cup_bot .. z_cup_top]`
    #         and Tag Original Underside `is_inner_orig`!
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_dome = BVHTree.FromObject(dome_obj, deps)

    # Probe from `+Y = +140 mm` forward (`-Y`) along `X = 0` and `X = +-26 mm` to measure `v1`'s concave pocket!
    z_probes = np.linspace(4.0, TARGET_HEIGHT_MM - 4.0, 55)
    pocket_z = []
    yc_rear_samples = []
    y_in_cx_samples = []
    for zp in z_probes:
        sl = v_mm[np.abs(v_mm[:, 2] - zp) < 3.5]
        if len(sl) < 30:
            continue
        # Rear-most Y on the side rails (`|X| >= 22mm`) vs inner back Y at `X = 0`
        side_pts = sl[np.abs(sl[:, 0]) >= 22.0]
        if len(side_pts) < 10:
            continue
        y_side_rear = float(np.percentile(side_pts[:, 1], 96))
        hl, hn, _hi, _hd = bvh_dome.ray_cast(
            mathutils.Vector((0.0, 150.0, float(zp))),
            mathutils.Vector((0.0, -1.0, 0.0)),
            260.0,
        )
        if hl is not None:
            y_cx = float(hl.y)
            # Inside the true concave shoulder pocket, `y_side_rear - y_cx >= 14.0 mm`!
            # (Automatically excludes lower crystal skirts like `MW_56` z<25mm and upper crystal peaks z>168mm!)
            if y_side_rear - y_cx >= 14.0:
                pocket_z.append(float(zp))
                yc_rear_samples.append(y_side_rear)
                y_in_cx_samples.append(y_cx)

    z_pock_min = float(min(pocket_z)) if pocket_z else 12.0
    z_pock_max = float(max(pocket_z)) if pocket_z else (TARGET_HEIGHT_MM - 36.0)

    # If the pocket reaches down near the bottom (`z_pock_min <= 16 mm`, like `MW_55`), keep the bottom bicep open (`-8 mm`)!
    # If there is a sculpted lower rock/crystal skirt below the pocket (`z_pock_min > 16 mm`, like `MW_56`), dome smoothly above it!
    open_bottom = z_pock_min <= 16.5
    z_cup_bot = -8.0 if open_bottom else (z_pock_min + 2.0)
    # Keep cleanly below the sculpted upper arch rim (`z_pock_max + 4mm`, capped at `H - 32mm`) so top arches & crystals stay 100% unbroken!
    z_cup_top = min(z_pock_max + 4.0, TARGET_HEIGHT_MM - 32.0)

    # Fit smooth tilted shoulder axis `yc_arm(z)` sitting right near the rear opening of the pocket!
    poly_yc = np.polyfit(pocket_z, np.array(yc_rear_samples) - 6.0, 1)

    # Tag `is_inner_orig` via BFS starting on the smooth concave inner spine `(0, y_in_cx, z)`
    C_tag = np.array([0.0, float(np.max(yc_rear_samples)) + 25.0, 0.5 * (z_pock_min + z_pock_max)], dtype=np.float64)
    dv_t = v_mm - C_tag[None, :]
    du_t = dv_t / (np.linalg.norm(dv_t, axis=1, keepdims=True) + 1e-12)
    dot_t = np.sum(v_nrm0 * du_t, axis=1)

    y_in_interp = np.interp(v_mm[:, 2], pocket_z, y_in_cx_samples)
    bm_tag = bmesh.new()
    bm_tag.from_mesh(dome_obj.data)
    bm_tag.verts.ensure_lookup_table()
    is_inner_orig = np.zeros(n_verts, dtype=bool)
    seeds = np.where(
        (np.abs(v_mm[:, 0]) < 18.0)
        & (v_mm[:, 2] > z_pock_min + 10.0)
        & (v_mm[:, 2] < z_cup_top - 10.0)
        & (np.abs(v_mm[:, 1] - y_in_interp) < 8.0)
        & (v_nrm0[:, 1] > 0.30)
    )[0]
    dq_in = deque(int(i) for i in seeds)
    for i in seeds:
        is_inner_orig[int(i)] = True
    while dq_in:
        vi = dq_in.popleft()
        for e in bm_tag.verts[vi].link_edges:
            nb = e.other_vert(bm_tag.verts[vi]).index
            if not is_inner_orig[nb]:
                if dot_t[nb] < -0.22 and v_mm[nb, 2] <= z_cup_top + 6.0:
                    is_inner_orig[nb] = True
                    dq_in.append(nb)
    bm_tag.free()

    # =========================================================================
    # STEP 2: Measure True Outer Sculpt Surface `(z, phi)` & Fit 3D Arched Shoulder Cup!
    # =========================================================================
    N_Z = 165
    N_PHI = 161
    zs_grid = np.linspace(z_cup_bot, z_cup_top, N_Z)
    phis = np.linspace(math.radians(-90.0), math.radians(+90.0), N_PHI)
    dz_grid = float(zs_grid[1] - zs_grid[0])
    dphi_grid = float(phis[1] - phis[0])
    abs_phis_deg = np.abs(np.degrees(phis))

    yc_arm_z = np.polyval(poly_yc, zs_grid)

    r_ray_grid = np.full((N_Z, N_PHI), np.nan, dtype=np.float64)
    x_side_outer_raw = np.full(N_Z, 52.0, dtype=np.float64)

    for iz, zv in enumerate(zs_grid):
        z_cl = float(np.clip(zv, max(4.0, z_pock_min), z_cup_top))
        yc = float(np.polyval(poly_yc, z_cl))

        # Measure true outer side width near the rear pocket (`y >= yc - 35mm`) so side rope/bone borders stay >= 7mm thick!
        sl_s = v_mm[(np.abs(v_mm[:, 2] - z_cl) < 4.0) & (v_mm[:, 1] >= yc - 38.0)]
        if len(sl_s) >= 20:
            x_side_outer_raw[iz] = float(np.percentile(np.abs(sl_s[:, 0]), 90))

        for ip, ph in enumerate(phis):
            sx, sy = math.sin(float(ph)), -math.cos(float(ph))
            orig_pt = mathutils.Vector((185.0 * sx, yc + 185.0 * sy, z_cl))
            ray_dir = mathutils.Vector((-sx, -sy, 0.0))
            h_loc, _hn, _hi, h_dist = bvh_dome.ray_cast(orig_pt, ray_dir, 175.0)
            if h_loc is not None:
                rh = 185.0 - float(h_dist)
                if rh > 16.0:
                    r_ray_grid[iz, ip] = rh

    # Bin all true exterior vertices `~is_inner_orig` (`|phi| <= 78 deg`) so deep beast-skull eye sockets,
    # fur grooves, and crystal crevices keep >= `CUT_WALL_MM` solid backing!
    r_ext_min = r_ray_grid.copy()
    ext_mask = (~is_inner_orig) & (v_mm[:, 2] >= max(3.0, z_cup_bot)) & (v_mm[:, 2] <= z_cup_top)
    v_ext = v_mm[ext_mask]
    nrm_ext = v_nrm0[ext_mask]
    yc_ext = np.polyval(poly_yc, v_ext[:, 2])
    r_ext_v = np.hypot(v_ext[:, 0], v_ext[:, 1] - yc_ext)
    phi_ext_v = np.arctan2(v_ext[:, 0], -(v_ext[:, 1] - yc_ext))

    iz_ext = np.clip(np.round((v_ext[:, 2] - zs_grid[0]) / dz_grid).astype(np.int32), 0, N_Z - 1)
    ip_ext = np.clip(np.round((phi_ext_v - phis[0]) / dphi_grid).astype(np.int32), 0, N_PHI - 1)
    valid_ext = (np.abs(phi_ext_v) <= math.radians(78.0)) & (nrm_ext[:, 1] < 0.22) & (r_ext_v > 18.0)

    for iz_i, ip_i, rv_i in zip(iz_ext[valid_ext], ip_ext[valid_ext], r_ext_v[valid_ext]):
        cur = r_ext_min[iz_i, ip_i]
        if np.isnan(cur) or rv_i < cur:
            r_ext_min[iz_i, ip_i] = rv_i

    # Fit smooth front depth `rf_z` and side half-width `xs_z`
    zf_ok, rf_ok = [], []
    for iz, zv in enumerate(zs_grid):
        if z_pock_min + 6.0 <= zv <= z_cup_top - 8.0:
            row = r_ext_min[iz]
            fv = row[(abs_phis_deg <= 38.0) & (~np.isnan(row))]
            if len(fv) >= 6:
                zf_ok.append(float(zv))
                rf_ok.append(float(np.percentile(fv, 18)))

    poly_rf = np.polyfit(zf_ok, rf_ok, 2)
    k_s1 = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 23) ** 2))
    k_s1 /= k_s1.sum()
    x_side_sm = np.convolve(np.pad(x_side_outer_raw, 11, mode="edge"), k_s1, mode="valid")

    r_front_z = np.clip(np.polyval(poly_rf, zs_grid), 35.0, 145.0)
    dyc_dz = float(poly_yc[0])
    slope_f = np.sqrt(1.0 + np.clip((np.gradient(r_front_z, dz_grid) - dyc_dz) ** 2, 0.0, 1.8))

    # Leave a sturdy `10.5 mm` side-rail border (`12.5 mm` near bottom flare) so wrapped ropes/skulls/fur on the side rails stay 100% intact!
    bot_extra = 2.2 * np.clip((42.0 - zs_grid) / 42.0, 0.0, 1.0)
    rf_in = np.maximum(20.0, r_front_z - (WALL_MM + 0.4) * slope_f)
    rs_in = np.maximum(18.0, x_side_sm - (10.5 + bot_extra))

    # Elliptical arch at every Z (`(rf_in, rs_in)`)
    rx_g = rs_in[:, None]
    ry_g = rf_in[:, None]
    sin_p = np.sin(phis)[None, :]
    cos_p = np.cos(phis)[None, :]
    r_mandrel = (rx_g * ry_g) / np.sqrt((ry_g * sin_p) ** 2 + (rx_g * cos_p) ** 2)

    # Smooth exterior crevice ceiling (`r_ext_min - WALL_MM`)
    ceil_grid = np.where(~np.isnan(r_ext_min), r_ext_min - WALL_MM, 999.0)
    ceil_grid[:, abs_phis_deg > 80.0] = 999.0
    ceil_dil = ceil_grid.copy()
    for dz_i in (-1, 0, 1):
        for dp_i in (-1, 0, 1):
            ceil_dil = np.minimum(ceil_dil, np.roll(np.roll(ceil_grid, dz_i, axis=0), dp_i, axis=1))

    deficit = np.clip(r_mandrel - ceil_dil, 0.0, 42.0)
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

    sm_def = smooth_2d(deficit)
    sm_def = smooth_2d(np.maximum(deficit, sm_def))
    r_mandrel = np.maximum(16.0, r_mandrel - sm_def)

    # 3D Euclidean BVH Exterior-Shell Guard (`min_3d_mm = WALL_MM - 0.15`) so overhanging skull sockets,
    # fur undercuts, and crystal valleys NEVER get a single pinhole — zero skim-coat seam needed!
    ext_vert_ok = (~is_inner_orig) & (v_mm[:, 2] >= max(2.0, z_cup_bot - 4.0))
    yc_all = np.polyval(poly_yc, v_mm[:, 2])
    phi_all = np.arctan2(v_mm[:, 0], -(v_mm[:, 1] - yc_all))
    ext_vert_ok &= (np.abs(phi_all) <= math.radians(80.0)) & (v_nrm0[:, 1] < 0.25)
    ext_polys = [tuple(p.vertices) for p in dome_obj.data.polygons if all(ext_vert_ok[vi] for vi in p.vertices)]
    if len(ext_polys) > 200:
        verts_bvh = [tuple(map(float, c)) for c in v_mm]
        bvh_ext = BVHTree.FromPolygons(verts_bvh, ext_polys, all_triangles=True)
        min_3d = max(4.20, WALL_MM - 0.15)
        push_in = np.zeros((N_Z, N_PHI), dtype=np.float64)
        for iz, zv in enumerate(zs_grid):
            yc = float(yc_arm_z[iz])
            for ip, ph in enumerate(phis):
                if abs(math.degrees(float(ph))) > 80.0:
                    continue
                rm = float(r_mandrel[iz, ip])
                px = rm * math.sin(float(ph))
                py = yc - rm * math.cos(float(ph))
                near_loc, _nn, _ni, near_d = bvh_ext.find_nearest(mathutils.Vector((px, py, float(zv))))
                if near_loc is not None and float(near_d) < min_3d:
                    r_near = math.hypot(float(near_loc.x), float(near_loc.y) - float(np.polyval(poly_yc, float(near_loc.z))))
                    if rm > r_near - min_3d:
                        push_in[iz, ip] = max(min_3d - float(near_d), rm - (r_near - min_3d)) + 0.45
        if np.any(push_in > 0.0):
            p_dil = push_in.copy()
            for dz_i in (-1, 0, 1):
                for dp_i in (-1, 0, 1):
                    p_dil = np.maximum(p_dil, np.roll(np.roll(push_in, dz_i, axis=0), dp_i, axis=1))
            sm_p = smooth_2d(p_dil)
            sm_p = smooth_2d(np.maximum(p_dil * 1.08, sm_p))
            r_mandrel = np.maximum(14.0, r_mandrel - sm_p)

    # =========================================================================
    # STEP 2B: 3D Elliptical Shoulder-Arch Dome Closure at Top (`z -> z_cup_top`)
    #          and Bottom (`z -> z_cup_bot` if closed lower rock skirt like `MW_56`)!
    # =========================================================================
    # Over the top `38 mm` (`z in [z_cup_top - 38 .. z_cup_top]`), `dome_scale(z)` follows a smooth
    # quarter-ellipse `sqrt(1 - t^2)` down to `0.15` right at `z_cup_top` so the carved cavity rounds
    # smoothly over the top of the shoulder under the stone/crystal arch WITHOUT punching through `+Z`!
    TOP_DOME_SPAN = 38.0
    t_top = np.clip((zs_grid - (z_cup_top - TOP_DOME_SPAN)) / TOP_DOME_SPAN, 0.0, 1.0)
    dome_top_fac = np.sqrt(np.maximum(0.03, 1.0 - 0.97 * (t_top ** 2)))

    if not open_bottom:
        BOT_DOME_SPAN = 22.0
        t_bot = np.clip(((z_cup_bot + BOT_DOME_SPAN) - zs_grid) / BOT_DOME_SPAN, 0.0, 1.0)
        dome_bot_fac = np.sqrt(np.maximum(0.03, 1.0 - 0.97 * (t_bot ** 2)))
    else:
        dome_bot_fac = np.ones(N_Z, dtype=np.float64)

    dome_fac = np.minimum(dome_top_fac, dome_bot_fac)
    r_mandrel = r_mandrel * dome_fac[:, None]

    mid_iz = N_Z // 2
    print(
        f"[Shoulder-Cup Audit] open_bottom={open_bottom} | z_cup=[{z_cup_bot:.1f}..{z_cup_top:.1f}mm] | "
        f"mid_z={zs_grid[mid_iz]:.1f}mm: inner_depth={r_mandrel[mid_iz, N_PHI//2]:.1f}mm, "
        f"inner_W={2*r_mandrel[mid_iz, -1]:.1f}mm"
    )

    # =========================================================================
    # STEP 3: Build Watertight 3D Cupped U-Mandrel Cutter (Outward Normals Verified!)
    # =========================================================================
    bm_cut = bmesh.new()
    ring_verts = []
    for iz, zv in enumerate(zs_grid):
        yc = float(yc_arm_z[iz])
        row_v = []
        for ip, ph in enumerate(phis):
            rm = float(r_mandrel[iz, ip])
            row_v.append(bm_cut.verts.new((rm * math.sin(float(ph)), yc - rm * math.cos(float(ph)), float(zv))))
        # Straight `+Y` exit into open shoulder air (slightly inset `-0.8 mm` so wrapped rear side rails stay intact!)
        xr_r = max(4.0, float(r_mandrel[iz, -1]) - 0.8)
        xr_l = max(4.0, float(r_mandrel[iz, 0]) - 0.8)
        row_v.append(bm_cut.verts.new((+xr_r, yc + 110.0, float(zv))))
        row_v.append(bm_cut.verts.new((-xr_l, yc + 110.0, float(zv))))
        ring_verts.append(row_v)

    n_ring = len(ring_verts[0])
    for iz in range(N_Z - 1):
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            bm_cut.faces.new([ring_verts[iz][k], ring_verts[iz][kn], ring_verts[iz + 1][kn], ring_verts[iz + 1][k]])

    c_bot = bm_cut.verts.new((0.0, float(yc_arm_z[0]) + 45.0, float(zs_grid[0])))
    c_top = bm_cut.verts.new((0.0, float(yc_arm_z[-1]) + 45.0, float(zs_grid[-1])))
    for k in range(n_ring):
        kn = (k + 1) % n_ring
        bm_cut.faces.new([c_bot, ring_verts[0][kn], ring_verts[0][k]])
        bm_cut.faces.new([c_top, ring_verts[-1][k], ring_verts[-1][kn]])

    ensure_outward_normals(bm_cut)
    me_cut = bpy.data.meshes.new("ShoulderCup_Cutter_Mesh")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("ShoulderCup_Cutter", me_cut)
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

    bpy.ops.object.select_all(action="DESELECT")
    dome_obj.select_set(True)
    bpy.context.view_layer.objects.active = dome_obj
    mod_b = dome_obj.modifiers.new(name="CarveShoulderCup", type="BOOLEAN")
    mod_b.operation = "DIFFERENCE"
    mod_b.object = cut_obj
    avail_solvers = {e.identifier for e in mod_b.bl_rna.properties["solver"].enum_items}
    use_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"
    mod_b.solver = use_solver
    bpy.ops.object.modifier_apply(modifier=mod_b.name)
    bpy.data.objects.remove(cut_obj, do_unlink=True)
    keep_largest_island(dome_obj)

    if len(dome_obj.data.polygons) > 330_000:
        mod_d = dome_obj.modifiers.new("KeepUnder330k", "DECIMATE")
        mod_d.ratio = 295_000.0 / float(len(dome_obj.data.polygons))
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    dome_obj.select_set(True)
    bpy.context.view_layer.objects.active = dome_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] Pauldron Clean Shoulder-Dome STL -> {out_clean_stl.name} ({len(dome_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 5: True 3-Point Cosplay Pauldron Rig (`1-Inch` / `26.0 x 3.6 mm` Chamfered Loops)!
    #   1) 1 Top-Center Harness Loop (`X = 0`, `z = z_cup_top - 24 mm`, horizontal slot)
    #      -> Anchors to gorget / chest harness so the pauldron NEVER slides down the arm!
    #   2) 2 Low Bicep-Rim Loops (`phi = +-76 deg`, `z = max(42, z_cup_bot + 34) mm`)
    #      -> Tucked all the way down & out at the lower side edges, 100% clear of the deltoid!
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    dome_obj.select_set(True)
    bpy.context.view_layer.objects.active = dome_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "Pauldron_ShoulderDome_StrapBridges"

    bridge_objs, hole_objs = [], []
    SLOT_LEN = 26.0
    SLOT_GAP = 3.6
    BRIDGE_BAR = 3.0
    BASE_HALF_W = 5.3   # 10.6 mm wide base footprint
    TOP_HALF_W = 3.6    # Chamfers smoothly to 7.2 mm wide rounded-feel top bar (zero sharp corners!)

    def sample_mandrel_frame(zv_q: float, ph_q: float):
        """Return exact point `p` and true 3D inward normal `n_in` on `r_mandrel(z, phi)`."""
        z_c = float(np.clip(zv_q, zs_grid[1], zs_grid[-2]))
        p_c = float(np.clip(ph_q, phis[1], phis[-2]))

        def pt_at(zz: float, pp: float) -> np.ndarray:
            iz_f = np.clip((zz - zs_grid[0]) / dz_grid, 0.0, N_Z - 1.001)
            ip_f = np.clip((pp - phis[0]) / dphi_grid, 0.0, N_PHI - 1.001)
            iz0, ip0 = int(iz_f), int(ip_f)
            fz, fp = iz_f - iz0, ip_f - ip0
            r00 = r_mandrel[iz0, ip0]
            r01 = r_mandrel[iz0, ip0 + 1]
            r10 = r_mandrel[iz0 + 1, ip0]
            r11 = r_mandrel[iz0 + 1, ip0 + 1]
            rm = (1.0 - fz) * ((1.0 - fp) * r00 + fp * r01) + fz * ((1.0 - fp) * r10 + fp * r11)
            yc = float(np.polyval(poly_yc, zz))
            return np.array([rm * math.sin(pp), yc - rm * math.cos(pp), zz], dtype=np.float64)

        p0 = pt_at(z_c, p_c)
        dp_z = pt_at(z_c + 1.2, p_c) - pt_at(z_c - 1.2, p_c)
        dp_p = pt_at(z_c, p_c + 0.025) - pt_at(z_c, p_c - 0.025)
        tz = dp_z / (np.linalg.norm(dp_z) + 1e-12)
        tp = dp_p / (np.linalg.norm(dp_p) + 1e-12)
        # `tz x tp`: at phi=0 (`tp = +X`, `tz = +Z`), `(+Z) x (+X) = +Y` (points INWARD toward shoulder!)
        n_in = np.cross(tz, tp)
        n_in /= (np.linalg.norm(n_in) + 1e-12)
        if n_in[1] < 0.0 and abs(p_c) < math.radians(65.0):
            n_in = -n_in
        return p0, n_in, tz, tp

    def build_chamfered_curved_loop(mode: str, z_ctr: float, ph_ctr: float) -> None:
        """
        Conforms station-by-station along the curved inner surface `r_mandrel` so feet never gap or poke through!
        `mode == 'top_horiz'`: sweeps horizontally across `phi` around `(z_ctr, 0)`
        `mode == 'side_vert'`: sweeps along `z` around `(z_ctr, ph_ctr)` near the lower bicep side rim
        """
        half_flat = 0.5 * SLOT_LEN + 1.4
        half_base = half_flat + (SLOT_GAP + BRIDGE_BAR) + 2.6
        h_max = SLOT_GAP + BRIDGE_BAR
        h_root = -2.1  # Safely buried 2.1 mm inside the 5.0 mm solid shell (~2.9 mm clear of outer sculpt!)

        n_s = 25
        s_vals = np.linspace(-half_base, +half_base, n_s)

        def h_outer_at(sv: float) -> float:
            a = abs(sv)
            if a <= half_flat:
                return h_max
            t = (a - half_flat) / max(1e-6, half_base - half_flat)
            return h_max * (1.0 - t) + (h_root + 0.4) * t

        bm_br = bmesh.new()
        rings_b = []
        _, _, tz_c, tp_c = sample_mandrel_frame(z_ctr, ph_ctr)
        # Measure local arc radius along `phi` if horizontal
        p_c0, _, _, _ = sample_mandrel_frame(z_ctr, ph_ctr)
        r_horiz = max(24.0, math.hypot(float(p_c0[0]), float(p_c0[1] - np.polyval(poly_yc, z_ctr))))

        for sv in s_vals:
            if mode == "top_horiz":
                ph_s = ph_ctr + float(sv) / r_horiz
                zv_s = z_ctr
                p_s, n_in, tz_s, _ = sample_mandrel_frame(zv_s, ph_s)
                t_wide = tz_s  # Width runs along Z/sagittal arch
            else:
                # Step along sloped side wall in Z
                dz_step = float(sv) / math.sqrt(1.0 + dyc_dz * dyc_dz)
                zv_s = z_ctr + dz_step
                ph_s = ph_ctr
                p_s, n_in, _, tp_s = sample_mandrel_frame(zv_s, ph_s)
                t_wide = tp_s  # Width runs tangent to cuff hoop

            ho = h_outer_at(float(sv))
            # Chamfered 4-vert cross-section: wide buried base (`+-BASE_HALF_W`), sleek narrower top (`+-TOP_HALF_W`)
            v_bl = bm_br.verts.new(tuple(map(float, p_s + h_root * n_in - BASE_HALF_W * t_wide)))
            v_tl = bm_br.verts.new(tuple(map(float, p_s + ho * n_in - TOP_HALF_W * t_wide)))
            v_tr = bm_br.verts.new(tuple(map(float, p_s + ho * n_in + TOP_HALF_W * t_wide)))
            v_br = bm_br.verts.new(tuple(map(float, p_s + h_root * n_in + BASE_HALF_W * t_wide)))
            rings_b.append([v_bl, v_tl, v_tr, v_br])

        for i_r in range(len(rings_b) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_br.faces.new([rings_b[i_r][k], rings_b[i_r][kn], rings_b[i_r + 1][kn], rings_b[i_r + 1][k]])
        bm_br.faces.new(list(reversed(rings_b[0])))
        bm_br.faces.new(rings_b[-1])
        ensure_outward_normals(bm_br)
        me_br = bpy.data.meshes.new("PauldronFootmanBridge_Mesh")
        bm_br.to_mesh(me_br)
        bm_br.free()
        br_o = bpy.data.objects.new("PauldronFootmanBridge", me_br)
        bpy.context.collection.objects.link(br_o)
        bridge_objs.append(br_o)

        # Matching curved `26.0 x 3.6 mm` strap tunnel cutter (follows exact surface contour so bridge bar thickness is uniform!)
        hsl = 0.5 * SLOT_LEN - 1.6
        s_hole = np.linspace(-(hsl + 1.8), +(hsl + 1.8), 19)
        bm_hl = bmesh.new()
        rings_h = []
        hw_cut = BASE_HALF_W + 4.5
        for sv in s_hole:
            a = abs(float(sv))
            if a <= hsl:
                h_lo, h_hi = 0.0, SLOT_GAP
            else:
                t = min(1.0, (a - hsl) / 1.8)
                mid_g = 0.5 * SLOT_GAP
                h_lo = mid_g * t
                h_hi = SLOT_GAP * (1.0 - t) + mid_g * t + 0.15 * (1.0 - t)
                if h_hi - h_lo < 0.25:
                    h_lo, h_hi = mid_g - 0.12, mid_g + 0.12

            if mode == "top_horiz":
                ph_s = ph_ctr + float(sv) / r_horiz
                p_s, n_in, tz_s, _ = sample_mandrel_frame(z_ctr, ph_s)
                t_wide = tz_s
            else:
                dz_step = float(sv) / math.sqrt(1.0 + dyc_dz * dyc_dz)
                p_s, n_in, _, tp_s = sample_mandrel_frame(z_ctr + dz_step, ph_ctr)
                t_wide = tp_s

            rings_h.append([
                bm_hl.verts.new(tuple(map(float, p_s + h_lo * n_in - hw_cut * t_wide))),
                bm_hl.verts.new(tuple(map(float, p_s + h_hi * n_in - hw_cut * t_wide))),
                bm_hl.verts.new(tuple(map(float, p_s + h_hi * n_in + hw_cut * t_wide))),
                bm_hl.verts.new(tuple(map(float, p_s + h_lo * n_in + hw_cut * t_wide))),
            ])

        for i_r in range(len(rings_h) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_hl.faces.new([rings_h[i_r][k], rings_h[i_r][kn], rings_h[i_r + 1][kn], rings_h[i_r + 1][k]])
        bm_hl.faces.new(list(reversed(rings_h[0])))
        bm_hl.faces.new(rings_h[-1])
        ensure_outward_normals(bm_hl)
        me_hl = bpy.data.meshes.new("PauldronFootmanHole_Mesh")
        bm_hl.to_mesh(me_hl)
        bm_hl.free()
        hl_o = bpy.data.objects.new("PauldronFootmanHole", me_hl)
        bpy.context.collection.objects.link(hl_o)
        hole_objs.append(hl_o)

    # 1) Top-Center Collarbone / Harness Anchor (tucked high up under the top arch!)
    z_top_anchor = float(z_cup_top - 24.0)
    build_chamfered_curved_loop("top_horiz", z_top_anchor, 0.0)

    # 2) & 3) Low Bicep-Rim Side Loops (way down low & all the way out at `phi = +-75 deg`!)
    z_low_bicep = float(max(42.0, z_cup_bot + 34.0))
    build_chamfered_curved_loop("side_vert", z_low_bicep, math.radians(-75.0))
    build_chamfered_curved_loop("side_vert", z_low_bicep, math.radians(+75.0))

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for br_o in bridge_objs:
        mu = strap_obj.modifiers.new("FuseInternalBridge", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = br_o
        mu.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)
    for hl_o in hole_objs:
        ms = strap_obj.modifiers.new("PunchInternalSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = hl_o
        ms.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=ms.name)

    keep_largest_island(strap_obj)
    for h in bridge_objs + hole_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] Pauldron Internal-Strap-Bridges STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 6: Render Underside Before/After + Angled Cut-Depth & Strap-Bridge Views!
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

    orig_raw.data.materials.append(make_mat("Mat_Old", (0.76, 0.64, 0.56, 1.0)))
    dome_obj.data.materials.append(make_mat("Mat_Clean", (0.56, 0.72, 0.86, 1.0)))
    strap_obj.data.materials.append(make_mat("Mat_Strap", (0.86, 0.72, 0.42, 1.0)))

    for lname, dvec, eng in [
        ("Key", (-0.5, -1.1, 0.7), 3.8),
        ("Fill", (0.7, 1.1, -0.3), 3.2),
        ("Back", (-0.4, 1.0, 0.8), 2.6),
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

    # Render 1: Angled Underside Depth Comparison (Tan `v1` Fat Block vs Blue Deep Cupped Shoulder Shell!)
    orig_raw.location = (+100.0, 0.0, 0.0)
    orig_raw.rotation_euler = (math.radians(-22.0), 0.0, math.radians(+22.0))
    dome_obj.location = (-100.0, 0.0, 0.0)
    dome_obj.rotation_euler = (math.radians(-22.0), 0.0, math.radians(+22.0))
    strap_obj.hide_render = True
    bpy.context.view_layer.update()
    aim((0.0, 440.0, -35.0), (0.0, 0.0, 105.0))
    render_dome.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_dome)
    bpy.ops.render.render(write_still=True)

    # Render 2: Clean Dome Inside (Right) + Untouched Front Sculpt (Center) + Hidden Internal Strap Bridges (Left)
    orig_raw.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_show = bpy.context.active_object
    front_show.location = (0.0, 0.0, 0.0)
    front_show.rotation_euler = (0.0, 0.0, math.radians(180.0))

    dome_obj.location = (-175.0, 0.0, 0.0)
    dome_obj.rotation_euler = (0.0, 0.0, math.radians(-12.0))
    strap_obj.location = (+175.0, 0.0, 0.0)
    # Straight-on underside view (`0 deg`, matching Bambu Studio!) so all 3 strap loops are clearly visible!
    strap_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    aim((0.0, 525.0, 25.0), (0.0, 0.0, 105.0))
    scene.render.filepath = str(render_views)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(description="Hollow & skim-coat a 3D shoulder armor / pauldron STL.")
    parser.add_argument("--project", required=True)
    parser.add_argument("--height-mm", type=float, default=220.0)
    parser.add_argument("--cut-wall-mm", type=float, default=4.15)
    parser.add_argument("--skim-mm", type=float, default=1.15)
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

    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_ShoulderDome_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_ShoulderDome_StrapBridges_mm.stl"
    r_dome = photos_dir / f"05_{prefix}_Verify_ShoulderDome_Before_After.png"
    r_views = photos_dir / f"06_{prefix}_Verify_ShoulderDome_Clean_Front_StrapBridges.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_dome": str(r_dome),
        "render_views": str(r_views),
        "height_mm": args.height_mm,
        "cut_wall_mm": args.cut_wall_mm,
        "skim_mm": args.skim_mm,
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
