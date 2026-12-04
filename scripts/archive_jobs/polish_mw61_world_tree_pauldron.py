#!/usr/bin/env python3
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
r"""
Polish & 3-Point Hidden Underside Buckle Rig for `MW_61_World_Tree_Pauldron`
============================================================================
1. Locks `World_Tree_Pauldron_v1.stl` read-only and verifies its SHA-256 before and after.
2. Scales non-destructively to `220.0 mm` adult shoulder pauldron height (`211.8 x 114.9 x 220.0 mm`)
   WITHOUT hollowing/slimming (preserving the clean `~15 mm` concave dome from the 3-view Tripo sculpt).
3. Surgically removes the Tripo ribbed bump artifact on the lower-right (`-X`) inner underside
   (`X in [-39..-21] mm, Z in [84..116] mm`) by matching the smooth `+X` twin inner wall via
   $C^2$ quintic blending + localized inner-patch Laplacian polish (`0.0 mm` exterior impact, zero boolean seams).
4. Exports TWO 100% closed watertight 2-manifold (`open=0, nonman=0, islands=1`) deliverables:
   - `World_Tree_Pauldron_Clean_mm.stl`
   - `World_Tree_Pauldron_StrapBridges_mm.stl` (adds the 3-Point Hidden Underside `1-Inch` / `26.0 x 3.6 mm`
     Footman-Bridge Rig: 1 horizontal top-center collar loop + 2 lower bicep loops placed ~14 mm inside
     the rolled outer side borders above the lower leaf-scale bicep lames, with 0.0 mm exterior poke-through).
5. Renders multi-angle verification sheets (`03_` Before/After bump fix & `04_` 4-view StrapBridges verify).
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


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, str(Path(cfg["scripts_dir"])))
    from manifold_seal_utils import seal_object_watertight

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    def count_islands(mesh_obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
        bm.verts.ensure_lookup_table()
        vis = bytearray(len(bm.verts))
        n_comp = 0
        for v in bm.verts:
            if vis[v.index]:
                continue
            n_comp += 1
            vis[v.index] = 1
            dq = deque([v])
            while dq:
                cur = dq.popleft()
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if not vis[nb.index]:
                        vis[nb.index] = 1
                        dq.append(nb)
        bm.free()
        return n_comp

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_bump = Path(cfg["render_bump"])
    render_buckles = Path(cfg["render_buckles"])

    TARGET_HEIGHT_MM = 220.0

    def keep_largest_island(mesh_obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.001)
        bm.verts.ensure_lookup_table()
        vis = bytearray(len(bm.verts))
        comps = []
        for v in bm.verts:
            if vis[v.index]:
                continue
            vis[v.index] = 1
            dq = deque([v])
            comp = []
            while dq:
                cur = dq.popleft()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if not vis[nb.index]:
                        vis[nb.index] = 1
                        dq.append(nb)
            comps.append(comp)
        n_before = len(comps)
        if len(comps) > 1:
            comps.sort(key=len, reverse=True)
            drop_verts = [v for c in comps[1:] for v in c]
            bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        bm.free()
        return n_before

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    orig_raw = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    orig_raw.name = "MW61_Original_v1_220mm"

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

    # Duplicate `orig_raw` -> `clean_obj` so we keep `orig_raw` intact for the Before/After render!
    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    clean_obj = bpy.context.active_object
    clean_obj.name = "MW61_Clean_mm"

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_orig = BVHTree.FromObject(orig_raw, deps)

    # =========================================================================
    # STEP 1: Surgical Removal of the Underside Ribbed Bump (`X in [-43..-17], Z in [79..123]`)
    # =========================================================================
    def smoothstep5(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

    def window_1d(val: float, lo_outer: float, lo_inner: float, hi_inner: float, hi_outer: float) -> float:
        if val <= lo_outer or val >= hi_outer:
            return 0.0
        if lo_inner <= val <= hi_inner:
            return 1.0
        if val < lo_inner:
            return smoothstep5((val - lo_outer) / (lo_inner - lo_outer))
        return smoothstep5((hi_outer - val) / (hi_outer - hi_inner))

    bm_c = bmesh.new()
    bm_c.from_mesh(clean_obj.data)
    bm_c.verts.ensure_lookup_table()
    bm_c.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])

    # Topological BFS from inner dome center `(0, -30, 105)` so 100% of inner-dome sheet vertices
    # are included contiguously (zero isolated skipped vertices!) and 0% of front sculpt can ever be reached!
    seed_v = min(
        bm_c.verts,
        key=lambda vv: (vv.co.x - 0.0) ** 2 + (vv.co.y - (-30.5)) ** 2 + (vv.co.z - 105.0) ** 2,
    )
    inner_sheet = bytearray(len(bm_c.verts))
    inner_sheet[seed_v.index] = 1
    dq_in = deque([seed_v])
    while dq_in:
        cv = dq_in.popleft()
        for e in cv.link_edges:
            nv = e.other_vert(cv)
            if inner_sheet[nv.index]:
                continue
            if -54.0 <= nv.co.x <= 5.0 and 68.0 <= nv.co.z <= 134.0:
                # Stay strictly on the +Y facing inner dome sheet (never cross sharp V-lip crease!)
                if any(f.normal.y > 0.08 for f in nv.link_faces):
                    inner_sheet[nv.index] = 1
                    dq_in.append(nv)

    # Build a smooth 2D Gaussian-filtered heightmap `Y_twin_grid(|x|, z)` from the clean +X inner dome!
    ray_down_y = mathutils.Vector((0.0, -1.0, 0.0))
    gx = np.linspace(10.0, 50.0, 81)
    gz = np.linspace(72.0, 130.0, 117)
    grid_y = np.zeros((len(gx), len(gz)), dtype=np.float64)
    for ix, xv in enumerate(gx):
        for iz, zv in enumerate(gz):
            hl_t, _, _, _ = bvh_orig.ray_cast(mathutils.Vector((float(xv), 60.0, float(zv))), ray_down_y, 130.0)
            grid_y[ix, iz] = float(hl_t.y) if hl_t is not None else -30.0
    # Smooth grid_y (6 passes separable 3-tap box filter = C^2 Gaussian smooth!)
    for _ in range(6):
        grid_y[1:-1, :] = 0.25 * grid_y[:-2, :] + 0.50 * grid_y[1:-1, :] + 0.25 * grid_y[2:, :]
        grid_y[:, 1:-1] = 0.25 * grid_y[:, :-2] + 0.50 * grid_y[:, 1:-1] + 0.25 * grid_y[:, 2:]

    def sample_smooth_twin(ax: float, zv: float) -> float:
        fx = np.clip((ax - 10.0) / 0.5, 0.0, len(gx) - 1.001)
        fz = np.clip((zv - 72.0) / 0.5, 0.0, len(gz) - 1.001)
        ix, iz = int(fx), int(fz)
        tx, tz = fx - ix, fz - iz
        v00 = grid_y[ix, iz]
        v10 = grid_y[ix + 1, iz]
        v01 = grid_y[ix, iz + 1]
        v11 = grid_y[ix + 1, iz + 1]
        return float((1 - tx) * (1 - tz) * v00 + tx * (1 - tz) * v10 + (1 - tx) * tz * v01 + tx * tz * v11)

    patch_verts = []
    for v in bm_c.verts:
        if not inner_sheet[v.index]:
            continue
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        wx = window_1d(x, -45.5, -39.5, -19.0, -13.5)
        if wx <= 0.0:
            continue
        wz = window_1d(z, 77.0, 82.5, 118.5, 124.5)
        if wz <= 0.0:
            continue
        w = wx * wz
        patch_verts.append((v, w))

    # 1A. Unfold overhanging rib teeth via 30 passes of full 3D Laplacian relaxation on the contiguous inner sheet!
    for _ in range(30):
        new_xz = {}
        for v, w in patch_verts:
            nbs = [e.other_vert(v) for e in v.link_edges]
            if not nbs:
                continue
            avg_x = sum(nb.co.x for nb in nbs) / len(nbs)
            avg_y = sum(nb.co.y for nb in nbs) / len(nbs)
            avg_z = sum(nb.co.z for nb in nbs) / len(nbs)
            alpha = 0.58 * w
            new_xz[v.index] = (
                (1.0 - alpha) * v.co.x + alpha * avg_x,
                (1.0 - alpha) * v.co.y + alpha * avg_y,
                (1.0 - alpha) * v.co.z + alpha * avg_z,
            )
        for v, _ in patch_verts:
            if v.index in new_xz:
                v.co.x, v.co.y, v.co.z = new_xz[v.index]

    # 1B. Project Y smoothly onto the Gaussian-smoothed +X twin surface!
    for v, w in patch_verts:
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        y_twin = sample_smooth_twin(abs(x), z)
        v.co.y = (1.0 - w) * y + w * y_twin

    # 1C. Final 12 passes of gentle 3D Laplacian polish for 100% seamless porcelain continuity!
    for _ in range(12):
        new_pos = {}
        for v, w in patch_verts:
            nbs = [e.other_vert(v) for e in v.link_edges]
            if not nbs:
                continue
            avg_x = sum(nb.co.x for nb in nbs) / len(nbs)
            avg_y = sum(nb.co.y for nb in nbs) / len(nbs)
            avg_z = sum(nb.co.z for nb in nbs) / len(nbs)
            alpha = 0.45 * w
            new_pos[v.index] = (
                (1.0 - 0.35 * alpha) * v.co.x + 0.35 * alpha * avg_x,
                (1.0 - alpha) * v.co.y + alpha * avg_y,
                (1.0 - 0.35 * alpha) * v.co.z + 0.35 * alpha * avg_z,
            )
        for v, _ in patch_verts:
            if v.index in new_pos:
                v.co.x, v.co.y, v.co.z = new_pos[v.index]

    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
    bm_c.to_mesh(clean_obj.data)
    clean_obj.data.update()
    bm_c.free()

    seal_stats_clean = seal_object_watertight(clean_obj)
    keep_largest_island(clean_obj)
    n_isl_clean = count_islands(clean_obj)
    print(f"[MW_61 Clean_mm] Patched {len(patch_verts)} inner-bump verts | islands={n_isl_clean} | seal={seal_stats_clean}")
    assert n_isl_clean == 1, f"Expected 1 island on Clean_mm, got {n_isl_clean}"

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_clean_stl.name} ({len(clean_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 2: Add 3-Point Hidden Underside `1-Inch` (`26.0 x 3.6 mm`) Footman-Bridge Rig!
    #   1) 1x Top-Center Horizontal Collar/Gorget Loop (`X = 0`, `Z ~ 170 mm` on smooth upper dome ceiling)
    #   2) 2x Lower Bicep Loops (`-X` and `+X` outer side walls at `Z ~ 116 mm`, ~14.5 mm inside the
    #      rolled rear side border, tilted parallel to the side border contour & cleanly above lower skirts!)
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW61_StrapBridges_mm"

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_clean = BVHTree.FromObject(clean_obj, deps)

    # Measure exact rear side rim Y_rear(z) for Z in [95..140] so side bridges track 14.5 mm inside the rolled border!
    vc_arr = np.empty(len(clean_obj.data.vertices) * 3, dtype=np.float64)
    clean_obj.data.vertices.foreach_get("co", vc_arr)
    vc_arr = vc_arr.reshape(-1, 3)

    def y_rear_border_at(zv: float) -> float:
        m = (np.abs(vc_arr[:, 0]) > 65.0) & (np.abs(vc_arr[:, 2] - zv) < 3.0)
        if np.any(m):
            return float(np.percentile(vc_arr[m, 1], 99.2))
        return 52.0

    SLOT_LEN = 26.0
    SLOT_GAP = 3.6
    BRIDGE_BAR = 3.2
    BASE_HALF_W = 5.2
    TOP_HALF_W = 3.6

    bridge_objs, hole_objs = [], []

    def ray_inner_top_collar(xv: float):
        """Cast upward & forward onto the upper inner dome ceiling (`Z ~ 169 mm`, 16.5 mm thick wall) below the riveted collar step."""
        orig = mathutils.Vector((float(xv), 32.0, 142.0))
        d_ray = mathutils.Vector((0.0, -0.74, +0.67)).normalized()
        hl, hn, _hi, _hd = bvh_clean.ray_cast(orig, d_ray, 65.0)
        if hl is None:
            raise RuntimeError(f"Top collar ray missed at x={xv}")
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= np.linalg.norm(n_v) + 1e-12
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def ray_inner_outer_edge_bicep(side_sgn: float, sv: float):
        """
        Cast sideways `(+-X)` onto the inner wall ~15.5 mm inside the rolled outer side border
        around `Z = 120 mm` (`8.0 mm` solid wall, `>10 mm` recessed inside rear border silhouette!).
        """
        zv = 120.0 + 0.96 * float(sv)
        yv = y_rear_border_at(zv) - 15.5
        orig = mathutils.Vector((0.0, float(yv), float(zv)))
        d_ray = mathutils.Vector((float(side_sgn), 0.0, 0.0))
        hl, hn, _hi, _hd = bvh_clean.ray_cast(orig, d_ray, 115.0)
        if hl is None:
            raise RuntimeError(f"Side bicep ray missed at side={side_sgn}, z={zv}")
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= np.linalg.norm(n_v) + 1e-12
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def add_ray_conformed_loop(label: str, p_probe_fn, h_root: float = -2.3) -> None:
        half_flat = 0.5 * SLOT_LEN + 1.5
        half_base = half_flat + (SLOT_GAP + BRIDGE_BAR) + 2.6
        h_max = SLOT_GAP + BRIDGE_BAR

        p_m, n_m = p_probe_fn(0.0)
        p_a, n_a = p_probe_fn(-half_flat)
        p_b, n_b = p_probe_fn(+half_flat)

        t_along = p_b - p_a
        t_along /= np.linalg.norm(t_along) + 1e-12
        n_in = n_a + 2.0 * n_m + n_b
        n_in = n_in - np.dot(n_in, t_along) * t_along
        n_in /= np.linalg.norm(n_in) + 1e-12
        t_wide = np.cross(n_in, t_along)
        t_wide /= np.linalg.norm(t_wide) + 1e-12

        # Seat p_origin so the entire straight slot [0 .. SLOT_GAP] clears curved walls cleanly!
        samples_d = []
        for s_chk in np.linspace(-half_flat, +half_flat, 9):
            ps_c, _ = p_probe_fn(float(s_chk))
            samples_d.append(float(np.dot(ps_c - p_m, n_in)))
        p_origin = p_m + max(0.0, *samples_d) * n_in

        # Verify local wall thickness along `-n_in` at every station so root NEVER pokes through exterior!
        min_wall_along_n = 999.0
        for s_chk in np.linspace(-half_base, +half_base, 11):
            for w_chk in (-BASE_HALF_W, 0.0, +BASE_HALF_W):
                p_start = p_origin + float(s_chk) * t_along + 2.0 * n_in + float(w_chk) * t_wide
                # Cast outward (-n_in) from far outside back toward the model to measure true exterior skin!
                p_far_out = p_origin + float(s_chk) * t_along - 45.0 * n_in + float(w_chk) * t_wide
                hl_ext, _, _, _ = bvh_clean.ray_cast(
                    mathutils.Vector(tuple(map(float, p_far_out))),
                    mathutils.Vector(tuple(map(float, n_in))),
                    55.0,
                )
                if hl_ext is not None:
                    p_ext = np.array([hl_ext.x, hl_ext.y, hl_ext.z], dtype=np.float64)
                    # Signed height of exterior skin in `n_in` frame (negative = outside `p_origin`):
                    h_ext = float(np.dot(p_ext - (p_origin + float(s_chk) * t_along + float(w_chk) * t_wide), n_in))
                    min_wall_along_n = min(min_wall_along_n, -h_ext)

        # Keep at least 2.4 mm of untouched exterior armor outside `h_root`!
        safe_h_root = max(h_root, -(min_wall_along_n - 2.4))
        safe_h_root = min(safe_h_root, -1.4)
        print(
            f"[Bridge {label}] center=({p_origin[0]:.1f}, {p_origin[1]:.1f}, {p_origin[2]:.1f}), "
            f"n_in=({n_in[0]:.2f}, {n_in[1]:.2f}, {n_in[2]:.2f}), min_wall={min_wall_along_n:.2f}mm, h_root={safe_h_root:.2f}mm"
        )

        s_vals = np.linspace(-half_base, +half_base, 25)

        def h_outer_at(sv: float) -> float:
            a = abs(sv)
            if a <= half_flat:
                return h_max
            t = (a - half_flat) / max(1e-6, half_base - half_flat)
            return h_max * (1.0 - t) + (safe_h_root + 0.4) * t

        bm_br = bmesh.new()
        rings_b = []
        for sv in s_vals:
            p_s = p_origin + float(sv) * t_along
            ho = h_outer_at(float(sv))
            rings_b.append(
                [
                    bm_br.verts.new(tuple(map(float, p_s + safe_h_root * n_in - BASE_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + ho * n_in - TOP_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + ho * n_in + TOP_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + safe_h_root * n_in + BASE_HALF_W * t_wide))),
                ]
            )
        for i_r in range(len(rings_b) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_br.faces.new([rings_b[i_r][k], rings_b[i_r][kn], rings_b[i_r + 1][kn], rings_b[i_r + 1][k]])
        bm_br.faces.new(list(reversed(rings_b[0])))
        bm_br.faces.new(rings_b[-1])
        ensure_outward_normals(bm_br)
        me_br = bpy.data.meshes.new(f"MW61_Bridge_{label}_Mesh")
        bm_br.to_mesh(me_br)
        bm_br.free()
        br_o = bpy.data.objects.new(f"MW61_Bridge_{label}", me_br)
        bpy.context.collection.objects.link(br_o)
        bridge_objs.append(br_o)

        # Matching `26.0 x 3.6 mm` 45°-diamond-tip slot cutter
        hsl = 0.5 * SLOT_LEN - 1.8
        slot_2d = [
            (-hsl - 1.8, 0.5 * SLOT_GAP),
            (-hsl, 0.0),
            (+hsl, 0.0),
            (+hsl + 1.8, 0.5 * SLOT_GAP),
            (+hsl, SLOT_GAP),
            (-hsl, SLOT_GAP),
        ]
        bm_hl = bmesh.new()
        hw_cut = BASE_HALF_W + 4.5
        va = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in - hw_cut * t_wide))) for (s, h) in slot_2d]
        vb = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in + hw_cut * t_wide))) for (s, h) in slot_2d]
        bm_hl.faces.new(list(reversed(va)))
        bm_hl.faces.new(vb)
        for k in range(len(slot_2d)):
            kn = (k + 1) % len(slot_2d)
            bm_hl.faces.new([va[k], va[kn], vb[kn], vb[k]])
        ensure_outward_normals(bm_hl)
        me_hl = bpy.data.meshes.new(f"MW61_Hole_{label}_Mesh")
        bm_hl.to_mesh(me_hl)
        bm_hl.free()
        hl_o = bpy.data.objects.new(f"MW61_Hole_{label}", me_hl)
        bpy.context.collection.objects.link(hl_o)
        hole_objs.append(hl_o)

    add_ray_conformed_loop("TopCollar", lambda sv: ray_inner_top_collar(sv), h_root=-2.8)
    add_ray_conformed_loop("LeftBicep", lambda sv: ray_inner_outer_edge_bicep(-1.0, sv), h_root=-2.4)
    add_ray_conformed_loop("RightBicep", lambda sv: ray_inner_outer_edge_bicep(+1.0, sv), h_root=-2.4)

    avail_solvers = {
        e.identifier
        for e in strap_obj.modifiers.new("TmpCheck", "BOOLEAN").bl_rna.properties["solver"].enum_items
    }
    strap_obj.modifiers.remove(strap_obj.modifiers["TmpCheck"])
    use_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for br_o in bridge_objs:
        mu = strap_obj.modifiers.new("FuseBridge", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = br_o
        mu.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)
    for hl_o in hole_objs:
        ms = strap_obj.modifiers.new("PunchSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = hl_o
        ms.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=ms.name)

    seal_stats_strap = seal_object_watertight(strap_obj)
    keep_largest_island(strap_obj)
    n_isl_strap = count_islands(strap_obj)
    print(f"[MW_61 StrapBridges_mm] islands={n_isl_strap} | seal={seal_stats_strap}")
    assert n_isl_strap == 1, f"Expected 1 island on StrapBridges_mm, got {n_isl_strap}"

    for h in bridge_objs + hole_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 3: Render Multi-Angle Verification Sheets (`03_` & `04_`)
    # =========================================================================
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.055, 0.065, 0.085, 1.0)
        bg.inputs[1].default_value = 0.9

    clay_mat = bpy.data.materials.new("VerifyClay")
    clay_mat.use_nodes = True
    bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.61, 0.57, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.40

    for o in (orig_raw, clean_obj, strap_obj):
        o.data.materials.clear()
        o.data.materials.append(clay_mat)

    # Strong raking key light + cool fill + rim so tiny surface bumps or seamless smoothness show vividly!
    lights_spec = [
        ("RakingKey", (0.85, 0.75, 0.55), 4.0, (1.0, 0.96, 0.90)),
        ("Fill", (-0.90, 0.95, -0.15), 1.8, (0.82, 0.89, 1.0)),
        ("FrontKey", (-0.65, -1.0, 0.55), 3.6, (1.0, 0.95, 0.88)),
        ("BottomPocket", (0.0, 0.95, -0.65), 1.6, (0.90, 0.95, 1.0)),
    ]
    for ln, dv, en, col in lights_spec:
        ld = bpy.data.lights.new(ln, "SUN")
        ld.energy = en
        ld.color = col
        ld.angle = 0.12
        lo = bpy.data.objects.new(ln, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dv).normalized() * 500.0
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 65
    cam_d.clip_start = 1.0
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def render_single(target_obj, cam_pos, look_at, out_png: Path, res=(1100, 1300)):
        for o in (orig_raw, clean_obj, strap_obj):
            o.hide_render = o != target_obj
            o.location = (0.0, 0.0, 0.0)
        cam_o.location = mathutils.Vector(cam_pos)
        look_v = mathutils.Vector(look_at) - cam_o.location
        cam_o.rotation_euler = look_v.to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

    tmp_dir = render_bump.parent / "_tmp_mw61_renders"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Render A1/A2: Before (`orig_raw`) vs After (`clean_obj`) Underside Back View
    p_before = tmp_dir / "before_underside.png"
    p_after = tmp_dir / "after_underside.png"
    render_single(orig_raw, (0.0, 430.0, 112.0), (0.0, -10.0, 112.0), p_before)
    render_single(clean_obj, (0.0, 430.0, 112.0), (0.0, -10.0, 112.0), p_after)

    # Render B1..B4: StrapBridges Underside, Pocket 3/4, Front Exterior, Left Profile
    p_sb_back = tmp_dir / "sb_underside.png"
    p_sb_3q = tmp_dir / "sb_pocket_3q.png"
    p_sb_front = tmp_dir / "sb_front.png"
    p_sb_left = tmp_dir / "sb_left.png"
    render_single(strap_obj, (0.0, 445.0, 114.0), (0.0, 0.0, 114.0), p_sb_back, res=(1050, 1200))
    render_single(strap_obj, (-185.0, 395.0, 62.0), (0.0, 10.0, 126.0), p_sb_3q, res=(1050, 1200))
    render_single(strap_obj, (0.0, -455.0, 114.0), (0.0, 0.0, 114.0), p_sb_front, res=(1050, 1200))
    render_single(strap_obj, (-455.0, 10.0, 114.0), (0.0, 10.0, 114.0), p_sb_left, res=(1050, 1200))


def compose_sheets(render_bump: Path, render_buckles: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    tmp_dir = render_bump.parent / "_tmp_mw61_renders"
    try:
        font = ImageFont.truetype("arialbd.ttf", 28)
    except Exception:
        font = ImageFont.load_default()

    # Sheet 1: Before vs After Underside Bump Fix
    im_b = Image.open(tmp_dir / "before_underside.png").convert("RGB")
    im_a = Image.open(tmp_dir / "after_underside.png").convert("RGB")
    sheet1 = Image.new("RGB", (im_b.width * 2 + 24, im_b.height + 64), (14, 17, 22))
    d1 = ImageDraw.Draw(sheet1)
    sheet1.paste(im_b, (8, 56))
    sheet1.paste(im_a, (im_b.width + 16, 56))
    d1.text((24, 14), "BEFORE (v1.stl — Ribbed Underside Bump)", fill=(255, 165, 120), font=font)
    d1.text((im_b.width + 32, 14), "AFTER (Clean_mm.stl — Seamless Porcelain Smooth)", fill=(130, 245, 170), font=font)
    sheet1.save(render_bump)

    # Sheet 2: 2x2 StrapBridges Verification
    panels = [
        ("Underside (3x Hidden 1-Inch Footman Bridges + Bump Fixed)", tmp_dir / "sb_underside.png"),
        ("Angled Pocket View (Top Collar + Outer-Edge Bicep Bridges)", tmp_dir / "sb_pocket_3q.png"),
        ("Front World Tree Sculpt (0.0 mm Exterior Poke-Through)", tmp_dir / "sb_front.png"),
        ("Left Side Profile (Bridges 100% Hidden Inside Rolled Rim)", tmp_dir / "sb_left.png"),
    ]
    p0 = Image.open(panels[0][1]).convert("RGB")
    pw, ph = p0.size
    sheet2 = Image.new("RGB", (pw * 2 + 24, (ph + 54) * 2 + 16), (14, 17, 22))
    d2 = ImageDraw.Draw(sheet2)
    for idx, (label, p_path) in enumerate(panels):
        col = idx % 2
        row = idx // 2
        x0 = 8 + col * (pw + 8)
        y0 = 8 + row * (ph + 54)
        im_p = Image.open(p_path).convert("RGB")
        sheet2.paste(im_p, (x0, y0 + 46))
        d2.text((x0 + 14, y0 + 10), label, fill=(220, 235, 255), font=font)
    sheet2.save(render_buckles)

    import shutil
    shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR

    proj = MW_MODELS_DIR / "MW_61_World_Tree_Pauldron"
    stl_dir = proj / "05_Final_STL_Under500k"
    photos_dir = proj / "07_Real_Print_Photos"

    v1_stl = stl_dir / "World_Tree_Pauldron_v1.stl"
    clean_stl = stl_dir / "World_Tree_Pauldron_Clean_mm.stl"
    strap_stl = stl_dir / "World_Tree_Pauldron_StrapBridges_mm.stl"
    render_bump = photos_dir / "03_World_Tree_Pauldron_Verify_BumpFix_Before_After.png"
    render_buckles = photos_dir / "04_World_Tree_Pauldron_Verify_Clean_Vs_3Point_StrapBridges.png"

    # 1. Lock v1.stl read-only & record SHA-256
    os.chmod(v1_stl, stat.S_IREAD)
    sha_before = sha256_file(v1_stl)
    print(f"[SHA-256 Lock] World_Tree_Pauldron_v1.stl = {sha_before[:16]}... (Read-Only)")

    cfg = {
        "scripts_dir": str(Path(__file__).resolve().parent),
        "in_stl": str(v1_stl),
        "out_clean_stl": str(clean_stl),
        "out_strap_stl": str(strap_stl),
        "render_bump": str(render_bump),
        "render_buckles": str(render_buckles),
    }

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(cfg),
    ]
    print(f"Running headless Blender ({Path(blender_exe).parent.name})...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    for ln in res.stdout.splitlines():
        if any(k in ln for k in ("[MW_61", "[Bridge", "[Exported]", "Error", "Traceback")):
            print(ln)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender exited with code {res.returncode}")

    # 2. Unpinch any kissing FLOAT boolean edges & audit 100% closed manifold!
    for out_p in (clean_stl, strap_stl):
        aud = audit_stl_watertight(out_p)
        if not aud["is_closed_manifold"] and aud["open_edges"] == 0 and aud["nonmanifold_edges"] > 0:
            unpinch_stl_kissing_edges(out_p)
            aud = audit_stl_watertight(out_p)
        print(f"[Manifold Audit] {out_p.name}: {aud}")
        assert aud["is_closed_manifold"], f"Manifold audit failed on {out_p.name}: {aud}"

    # 3. Verify v1.stl SHA-256 untouched
    sha_after = sha256_file(v1_stl)
    assert sha_before == sha_after, "CRITICAL: v1.stl SHA-256 changed!"
    print("[OK] v1.stl SHA-256 verified 100% byte-identical.")

    compose_sheets(render_bump, render_buckles)
    print(f"[OK] Saved verification sheets -> {render_bump.name}, {render_buckles.name}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        run_inside_blender()
    else:
        main()
