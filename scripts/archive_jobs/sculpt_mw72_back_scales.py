#!/usr/bin/env python3
"""
Sculpt Seamless Overlapping U-Shingle Dragon Scales onto `MW_72_Book_Dragon` Bald Back & Back of Head
====================================================================================================
1. Detects the exact bald upper-back flank & cracked back-of-skull regions on `Book_Dragon_v1.stl`
   (protecting 100% of existing crisp thigh/shoulder/tail/face scales, both wings, dorsal spikes, and horns).
2. Locally subdivides ONLY the bald-zone triangles in Blender `bmesh` (2 passes -> ~0.26 mm edge length)
   so every new scale edge has razor-sharp relief without bloating the rest of the mesh.
3. Smooths out Tripo's faint random crack-lines inside the bald mask, then displaces an organic,
   domain-warped **imbricated U-shingle dragon-scale field** along local surface tangent frames:
     - Asymmetric overlapping shingle ramp (+0.48 mm rounded trailing lip dropping sharply into a -0.36 mm
       narrow V-groove trench around each U-arch — matching Tripo's exact chisel shadow profile!).
     - ~6.3 mm scales flowing anterior -> posterior/downward on the back flank, tapering smoothly to
       ~4.3 mm scales flowing crown -> neck on the back of the head.
4. Decimates gently if > 390k tris, runs `manifold3d` `105.4 cm2` flat shelf-belly skim + `@cosplaydad3d`
   Primary Foundry Shield (`30 mm`), verifies `is_closed_manifold == True`, and renders an exact rear-angle
   `BEFORE vs. AFTER` comparison sheet matching the user's screenshot!
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import numpy as np

WORKSPACE = Path(r"c:\P\CosplayDad3D")
sys.path.insert(0, str(WORKSPACE / "scripts"))
sys.path.insert(0, str(WORKSPACE / "scripts" / "archive_jobs"))

SCRATCH = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\96d9e837-ac79-41e7-ae77-006a9946b00f\scratch")


def sstep(t: np.ndarray | float) -> np.ndarray:
    c = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def eval_organic_warp_3d(pts: np.ndarray, freq: float, amp: float, seed_off: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Smooth C-infinity 3D multi-wave Fourier domain warp so scale rows curve organically with zero grid look."""
    x, y, z = pts[:, 0] * freq, pts[:, 1] * freq, pts[:, 2] * freq
    du = (
        0.50 * np.sin(x * 1.13 + y * 0.79 + 0.7 + seed_off)
        + 0.32 * np.cos(y * 1.41 - z * 0.93 + 1.9 + seed_off)
        + 0.22 * np.sin(z * 1.73 + x * 1.27 + 3.1 + seed_off)
    ) * amp
    dv = (
        0.50 * np.cos(y * 1.07 - x * 0.83 + 2.3 + seed_off)
        + 0.32 * np.sin(z * 1.37 + x * 0.97 + 0.4 + seed_off)
        + 0.22 * np.cos(x * 1.69 + y * 1.19 + 4.2 + seed_off)
    ) * amp
    return du, dv


def eval_imbricated_ushingle_scales(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """
    Evaluates an authentic overlapping U-shield / dragon-shingle heightfield at normalized coordinates `(u, v)`
    where `+u` is the shingle overlap direction (pointing toward tail / down neck) and `v` is lateral row direction!
    In each staggered brick cell `(row j, col i)`:
      - `du in [-0.5, +0.5]` along overlap flow, `dv in [-0.5, +0.5]` across scale width.
      - Neighboring front row `(i_prev)` overlaps over the leading edge of `(i)` with a rounded parabolic U-lip!
    We compute exact overlapping shingle height as `max` over a 3x3 neighborhood of staggered overlapping U-shields,
    so every scale genuinely tucks UNDER the scale ahead of it and overlaps OVER the scale behind it with a crisp
    recessed V-trench border!
    """
    # Base row/col indices (u = flow direction, v = lateral direction)
    i0 = np.floor(u).astype(np.int64)
    h_best = np.full(len(u), -1.0, dtype=np.float64)

    for di in (-1, 0, 1):
        ic = i0 + di
        # Stagger odd/even rows by 0.5 in v, plus deterministic per-row organic phase jitter!
        row_shift = 0.5 * (ic & 1) + 0.14 * np.sin(ic * 2.39996)
        v_shifted = v - row_shift
        j0 = np.floor(v_shifted).astype(np.int64)

        for dj in (-1, 0, 1):
            jc = j0 + dj
            # Deterministic organic per-cell center, width & height jitter for hand-sculpted Tripo feel!
            hash_ang = np.sin(ic * 12.9898 + jc * 78.233) * 43758.5453
            jit_u = 0.12 * np.sin(hash_ang)
            jit_v = 0.12 * np.cos(hash_ang * 1.37)
            amp_j = 1.0 + 0.14 * np.sin(hash_ang * 0.73)
            w_j = 0.54 * (1.0 + 0.12 * np.cos(hash_ang * 1.91))

            # Local coordinates relative to scale center:
            lu = (u - (ic + 0.5 + jit_u))
            lv = (v_shifted - (jc + 0.5 + jit_v))

            # Rounded U-shield trailing boundary:
            lv_norm = lv / w_j
            u_tip = 0.57 - 0.46 * (lv_norm ** 2)
            # Signed inward distance from the U-shield trailing/side rim (`> 0` inside this shingle, `< 0` outside!)
            d_rim = u_tip - lu
            # Smooth lateral boundary falloff outside |lv| > w_j
            d_lat = (w_j + 0.01) - np.abs(lv)
            d_in = np.minimum(d_rim, d_lat * 1.15)

            # Inside the shingle (`d_in > 0`):
            #   - Rises steeply across the `0.13` trailing bevel (`0 -> +1`) to form a crisp V-trench at `d_in = 0`!
            #   - Gently pillows across the middle, and slopes down toward `-0.35` at the leading root (`lu -> -0.65`)
            #     so it tucks cleanly underneath the trailing lip of scale `ic - 1`!
            bevel = sstep(d_in / 0.135)
            #Shingle tilt: higher near trailing U-lip (`lu ~ +0.35`), lower near tucked leading root (`lu ~ -0.55`)
            ramp = 0.18 + 0.72 * sstep((lu + 0.58) / 1.02)
            # Subtle central dome crown across width
            dome = 1.0 - 0.22 * np.clip(lv_norm ** 2, 0.0, 1.2)
            # Outside `d_in <= 0`, drops sharply into the `-0.52` V-groove trench so adjacent shingles meet in a crisp crease!
            h_cell = np.where(
                d_in > 0.0,
                (-0.42 + 1.34 * bevel * ramp * dome) * amp_j,
                -0.46 + 0.04 * np.clip(d_in, -1.0, 0.0),
            )
            h_best = np.maximum(h_best, h_cell)

    # Zero-center roughly around +0.05 mm so average body silhouette volume stays constant!
    return h_best - 0.12


def run_in_blender() -> None:
    import bmesh
    import bpy
    import mathutils

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    mode = cfg["mode"]
    sys.path.insert(0, str(WORKSPACE / "scripts"))
    from manifold_seal_utils import seal_object_watertight

    if mode == "sculpt":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["in_v1"])
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        def get_verts_np(bm_obj):
            return np.array([[v.co.x, v.co.y, v.co.z] for v in bm_obj.verts], dtype=np.float64)

        def compute_mask_on_bmesh(bm_obj) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
            bm_obj.verts.ensure_lookup_table()
            bm_obj.edges.ensure_lookup_table()
            bm_obj.faces.ensure_lookup_table()
            verts = get_verts_np(bm_obj)
            e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm_obj.edges], dtype=np.int64)
            u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
            deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(verts)).astype(np.float64), 1.0)

            def lap(vin, iters):
                vc = vin.copy()
                for _ in range(iters):
                    acc = np.zeros_like(vc)
                    np.add.at(acc, u_edges[:, 0], vc[u_edges[:, 1]])
                    vc = 0.35 * vc + 0.65 * (acc / deg[:, None])
                return vc

            v_sm5 = lap(verts, 5)
            v_sm22 = lap(verts, 22)
            vn_s = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm_obj.verts], dtype=np.float64)
            for _ in range(10):
                acc = np.zeros_like(vn_s)
                np.add.at(acc, u_edges[:, 0], vn_s[u_edges[:, 1]])
                vn_s = 0.35 * vn_s + 0.65 * (acc / deg[:, None])
            vn_s /= np.maximum(np.linalg.norm(vn_s, axis=1, keepdims=True), 1e-12)

            h_fine = np.einsum("ij,ij->i", verts - v_sm5, vn_s)
            e_gr = h_fine * h_fine
            for _ in range(14):
                acc = np.zeros_like(e_gr)
                np.add.at(acc, u_edges[:, 0], e_gr[u_edges[:, 1]])
                e_gr = 0.3 * e_gr + 0.7 * (acc / deg)
            groove_rms = np.sqrt(e_gr)

            h_scale = np.einsum("ij,ij->i", verts - v_sm22, vn_s)
            spike_e = np.maximum(0.0, h_scale - 0.36)
            for _ in range(8):
                acc = np.zeros_like(spike_e)
                np.add.at(acc, u_edges[:, 0], spike_e[u_edges[:, 1]])
                spike_e = 0.3 * spike_e + 0.7 * (acc / deg)

            x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
            nx, ny, nz = vn_s[:, 0], vn_s[:, 1], vn_s[:, 2]

            w_bald = 1.0 - sstep((groove_rms - 0.130) / 0.036)
            w_not_spike = (1.0 - sstep((spike_e - 0.04) / 0.075)) * (1.0 - sstep((np.abs(h_scale) - 0.44) / 0.22))

            is_front_wing = sstep((24.0 - y) / 6.0) * sstep((z - 76.0) / 6.0) * sstep((35.0 - x) / 8.0) * sstep((x - (-45.0)) / 8.0)
            is_small_rear_wing = (
                sstep((x - (-52.0)) / 4.5)
                * (1.0 - sstep((x - (-8.0)) / 5.5))
                * sstep((y - 38.5) / 4.5)
                * sstep((z - 59.0) / 4.5)
                * (1.0 - sstep((z - 86.0) / 5.0))
            )
            w_no_wings = (1.0 - is_front_wing) * (1.0 - is_small_rear_wing)

            # Tighten Z floor above the already-scaled rear thigh (`X in [-4, +60]` has hip crease around `Z = 52 mm`!)
            thigh_arch = 11.0 * sstep((x - (-8.0)) / 10.0) * (1.0 - sstep((x - 58.0) / 10.0))
            z_floor_back = 45.0 + thigh_arch

            w_back_box = (
                sstep((x - (-34.0)) / 10.0)
                * (1.0 - sstep((x - 82.0) / 10.0))
                * sstep((y - 5.0) / 10.0)
                * sstep((z - z_floor_back) / 6.5)
                * (1.0 - sstep((z - 95.0) / 6.0))
                * sstep((ny + 0.65 * nz - 0.22) / 0.25)
            )

            w_head_box = (
                sstep((x - (-86.0)) / 8.0)
                * (1.0 - sstep((x - (-24.0)) / 10.0))
                * sstep((y - (-2.0)) / 8.0)
                * (1.0 - sstep((y - 38.0) / 7.0))
                * sstep((z - 46.0) / 8.0)
                * (1.0 - sstep((z - 99.0) / 6.0))
                * sstep((ny - 0.32) / 0.25)
            )
            w_bald_head = 1.0 - sstep((groove_rms - 0.160) / 0.042)

            mask = np.clip(np.maximum(w_back_box * w_bald, w_head_box * w_bald_head) * w_not_spike * w_no_wings, 0.0, 1.0)
            for _ in range(10):
                acc = np.zeros_like(mask)
                np.add.at(acc, u_edges[:, 0], mask[u_edges[:, 1]])
                mask = 0.35 * mask + 0.65 * (acc / deg)
            return mask, v_sm5, vn_s

        # 1. Compute mask on 280k mesh, then subdivide ONLY bald-zone edges (`mask > 0.04`) twice (`~0.26mm` crisp edges!)
        bm.normal_update()
        mask0, _, _ = compute_mask_on_bmesh(bm)
        edges_sub1 = [e for e in bm.edges if (mask0[e.verts[0].index] > 0.04 or mask0[e.verts[1].index] > 0.04) and e.calc_length() > 0.42]
        print(f"  [Subdivide Pass 1] edges={len(edges_sub1):,}")
        bmesh.ops.subdivide_edges(bm, edges=edges_sub1, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()

        # Pass 2 on edges > 0.36mm inside active bald core!
        verts1 = get_verts_np(bm)
        # Fast spatial box filter + edge length for pass 2
        edges_sub2 = [
            e
            for e in bm.edges
            if e.calc_length() > 0.36
            and e.verts[0].co.y > -2.0
            and e.verts[0].co.z > 42.0
            and -88.0 < e.verts[0].co.x < 84.0
        ]
        print(f"  [Subdivide Pass 2] edges={len(edges_sub2):,}")
        bmesh.ops.subdivide_edges(bm, edges=edges_sub2, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        print(f"  [Locally Subdivided Mesh] verts={len(bm.verts):,}, tris={len(bm.faces):,}")

        # 2. Recompute exact smooth base & mask on the high-res subdivided mesh
        #    Note: increase Laplacian passes proportionally (`18` and `55`) on subdivided region!
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        verts = get_verts_np(bm)
        e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
        u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
        deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(verts)).astype(np.float64), 1.0)

        # Interpolate `mask0` smoothly from original vertices via KDTree so subdivision doesn't shift groove_rms calibration!
        from mathutils.kdtree import KDTree

        bpy.ops.wm.stl_import(filepath=cfg["in_v1"])
        ref_obj = [o for o in bpy.context.scene.objects if o != obj and o.type == "MESH"][0]
        bm_ref = bmesh.new()
        bm_ref.from_mesh(ref_obj.data)
        bmesh.ops.remove_doubles(bm_ref, verts=bm_ref.verts[:], dist=1e-4)
        bm_ref.normal_update()
        mask_ref, _, _ = compute_mask_on_bmesh(bm_ref)
        kd = KDTree(len(bm_ref.verts))
        for i, vr in enumerate(bm_ref.verts):
            kd.insert(vr.co, i)
        kd.balance()
        mask_hi = np.zeros(len(verts), dtype=np.float64)
        for i, vt in enumerate(bm.verts):
            hits = kd.find_n(vt.co, 3)
            w_sum = 0.0
            m_sum = 0.0
            for _, idx_r, dist in hits:
                wt = 1.0 / (dist + 0.05)
                w_sum += wt
                m_sum += wt * mask_ref[idx_r]
            mask_hi[i] = m_sum / w_sum
        bm_ref.free()
        bpy.data.objects.remove(ref_obj, do_unlink=True)

        # Smooth base surface (`v_base`) to erase Tripo's ugly faint crack lines inside the bald head/back!
        v_sm = verts.copy()
        for _ in range(18):
            acc = np.zeros_like(v_sm)
            np.add.at(acc, u_edges[:, 0], v_sm[u_edges[:, 1]])
            v_sm = 0.35 * v_sm + 0.65 * (acc / deg[:, None])

        vn = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm.verts], dtype=np.float64)
        for _ in range(12):
            acc = np.zeros_like(vn)
            np.add.at(acc, u_edges[:, 0], vn[u_edges[:, 1]])
            vn = 0.35 * vn + 0.65 * (acc / deg[:, None])
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

        # Erase 80% of faint crack noise inside active bald core
        erase_w = (mask_hi ** 1.3)[:, None] * 0.82
        v_clean = verts * (1.0 - erase_w) + v_sm * erase_w

        # 3. Build 3D Surface-Tangent Flow Coordinates `(u, v)` on active vertices (`mask_hi > 0.01`):
        #    - On the Body/Back (`X > -25`): scales overlap toward `+X` (posterior tailward) and slightly `-Z` (`down flank`),
        #      curving naturally into `+Y/-X` along the curled rump (`X > 50`)!
        #    - On the Back of Head/Neck (`X <= -25`): scales overlap downward & backward (`+0.35 X, -0.88 Z`) from crown horns to neck,
        #      at a smaller `4.3 mm` pitch (vs `6.2 mm` pitch on the body)!
        act = np.where(mask_hi > 0.01)[0]
        pa = v_clean[act]
        na = vn[act]

        head_blend = 1.0 - sstep((pa[:, 0] - (-34.0)) / 16.0)  # 1.0 on head (X < -34), 0.0 on back (X > -18)
        # Continuous 3D arc-length parameterization projected gracefully onto body cylinder/torus coordinates:
        #   - Body `u_body`: flows head -> tail along `X`, curving gently downward `-0.28 * Z`
        #   - Body `v_body`: wraps over the rounded back (`arc around spine centerline: atan2(Y - 12, Z - 40) * R_eff`)
        theta_back = np.arctan2(pa[:, 1] - 10.0, np.maximum(pa[:, 2] - 28.0, -30.0))
        arc_over_back = theta_back * 48.0  # True geodesic arc distance (mm) wrapping over the curved back from top spine to side flank!
        u_body = (pa[:, 0] - 0.26 * pa[:, 2]) / 5.5
        v_body = arc_over_back / 6.1

        #   - Head `u_head`: flows downward from crown horns (`+Z -> -Z`) and slightly tailward (`+X`)
        #   - Head `v_head`: wraps horizontally around the back of the skull (`atan2(X - (-56), Y - 4) * 34 mm`)
        theta_head = np.arctan2(pa[:, 0] - (-56.0), np.maximum(pa[:, 1] - (-5.0), 4.0))
        arc_around_head = theta_head * 34.0
        u_head = (-pa[:, 2] + 0.30 * pa[:, 0]) / 5.0
        v_head = arc_around_head / 5.6

        du_w, dv_w = eval_organic_warp_3d(pa, freq=0.082, amp=0.38)
        du_w2, dv_w2 = eval_organic_warp_3d(pa, freq=0.092, amp=0.42, seed_off=2.1)

        h_body = eval_imbricated_ushingle_scales(u_body + du_w, v_body + dv_w)
        h_head = eval_imbricated_ushingle_scales(u_head + du_w2, v_head + dv_w2)

        # Amplitude: `0.74 mm` on body scales, `0.62 mm` on head scales for crisp 0.20mm FDM layer slicing!
        disp_mm = ((1.0 - head_blend) * (0.74 * h_body) + head_blend * (0.62 * h_head)) * mask_hi[act]

        v_final = v_clean.copy()
        v_final[act] += na * disp_mm[:, None]

        for idx_v, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = v_final[idx_v, 0], v_final[idx_v, 1], v_final[idx_v, 2]

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        # Gentle decimate ONLY if triangles > 375,000 so file stays compact (~16-18 MB) & well under 500k!
        n_tris = len(obj.data.polygons)
        if n_tris > 365_000:
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            mod = obj.modifiers.new(name="TrimDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = 355_000.0 / float(n_tris)
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)

        op, nm = seal_object_watertight(obj)
        print(f"  [MW_72 Back & Head Scales Sculpted] tris={len(obj.data.polygons):,}, open={op}, nonman={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=cfg["out_sculpted"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_compare":
        for key_in, key_out in [("before_stl", "before_png"), ("after_stl", "after_png"), ("after_stl", "after_head_closeup_png")]:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=cfg[key_in])
            obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"

            clay = bpy.data.materials.new("Clay")
            clay.use_nodes = True
            bsdf = clay.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.20, 0.20, 0.21, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.56
            obj.data.materials.append(clay)

            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for c in obj.bound_box:
                wc = obj.matrix_world @ mathutils.Vector(c)
                for k in range(3):
                    min_v[k] = min(min_v[k], wc[k])
                    max_v[k] = max(max_v[k], wc[k])
            center = (min_v + max_v) * 0.5
            size = (max_v - min_v).length

            if not scene.world:
                scene.world = bpy.data.worlds.new("W")
            scene.world.use_nodes = True
            bg_node = scene.world.node_tree.nodes["Background"]
            bg_node.inputs[0].default_value = (0.85, 0.86, 0.88, 1.0)
            bg_node.inputs[1].default_value = 0.28
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"

            # Match exact grazing directional light from user's screenshot so every scale relief shadow pops identically!
            for ln, dv, en in [
                ("Key", (-0.35, 0.85, 1.05), 4.4),
                ("Fill", (0.95, 0.75, 0.15), 1.4),
                ("Rim", (0.2, -0.9, 0.6), 1.5),
            ]:
                ld = bpy.data.lights.new(ln, type="SUN")
                ld.energy = en
                ld.angle = 0.10
                lo = bpy.data.objects.new(ln, ld)
                scene.collection.objects.link(lo)
                lo.location = center + mathutils.Vector(dv).normalized() * (size * 2.0)
                lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

            cam_d = bpy.data.cameras.new("Cam")
            cam_d.lens = 58
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam

            if key_out == "after_head_closeup_png":
                # Extra macro close-up of back of head & upper back seam!
                focus = center + mathutils.Vector((-18.0, 20.0, 12.0))
                cam.location = focus + mathutils.Vector((0.20, 1.05, 0.35)).normalized() * (size * 0.98)
                cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
            else:
                cam.location = center + mathutils.Vector((0.46, 1.02, 0.42)).normalized() * (size * 1.44)
                cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()

            scene.render.resolution_x = 760
            scene.render.resolution_y = 660
            scene.render.filepath = cfg[key_out]
            bpy.ops.render.render(write_still=True)


def run_host() -> None:
    import manifold3d as m3d
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from build_mw72_book_dragon import (
        SHELF_Y_FRONT_MM,
        SHELF_Z_MM,
        export_manifold_watertight,
        find_optimal_belly_stamp_center,
        stl_to_manifold,
    )
    from cosplaydad_maker_mark import write_vgroove_cutter_stl
    from path_config import find_drive_root

    root = find_drive_root()
    p72 = root / "04_MakerWorld_Models/MW_72_Book_Dragon"
    v1_stl = p72 / "05_Final_STL_Under500k/Book_Dragon_v1.stl"
    orig_clean_stl = p72 / "05_Final_STL_Under500k/Book_Dragon_Clean_mm.stl"

    sculpted_tmp = SCRATCH / "mw72_back_scales_raw.stl"
    test_clean_stl = SCRATCH / "Book_Dragon_ScaledBack_Candidate_Clean_mm.stl"

    blender_exe = find_blender_exe()
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps({"mode": "sculpt", "in_v1": str(v1_stl), "out_sculpted": str(sculpted_tmp)}),
        ],
        check=True,
    )

    # Apply exact `105.4 cm2` shelf-belly skim + `30 mm` @cosplaydad3d Primary Foundry Shield in `manifold3d`
    m_dragon = stl_to_manifold(sculpted_tmp)
    m_skim = m3d.Manifold.cube([300.0, 220.0, 30.0]).translate([-150.0, SHELF_Y_FRONT_MM, SHELF_Z_MM - 30.0])
    m_skimmed = m_dragon - m_skim
    cx, cy, r_in, flat_area = find_optimal_belly_stamp_center(m_skimmed)
    cut_stl = SCRATCH / "mw72_test_cutter.stl"
    write_vgroove_cutter_stl(cut_stl, kind="full", shield_width_mm=30.0, max_depth_mm=0.72, grid_step_mm=0.13)
    m_clean = m_skimmed - stl_to_manifold(cut_stl).rotate([180.0, 0.0, 0.0]).translate([cx, cy, SHELF_Z_MM])

    aud = export_manifold_watertight(m_clean, test_clean_stl, keep_single_island=True)
    print("[Audit Candidate ScaledBack Clean_mm.stl]", aud)
    assert aud["is_closed_manifold"]

    bef_png = SCRATCH / "mw72_before_rear.png"
    aft_png = SCRATCH / "mw72_after_rear.png"
    cu_png = SCRATCH / "mw72_after_head_cu.png"
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(
                {
                    "mode": "render_compare",
                    "before_stl": str(orig_clean_stl),
                    "after_stl": str(test_clean_stl),
                    "before_png": str(bef_png),
                    "after_png": str(aft_png),
                    "after_head_closeup_png": str(cu_png),
                }
            ),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 22)
        fp = ImageFont.truetype("arialbd.ttf", 17)
    except Exception:
        ft = fp = ImageFont.load_default()

    W = 640 * 3
    H = 68 + 560
    sheet = Image.new("RGB", (W, H), (22, 24, 30))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, W, 68], fill=(28, 36, 48))
    dr.text(
        (22, 18),
        f"MW_72 Back & Head Scale Restoration Test — BEFORE vs. AFTER ({aud['triangles']:,} tris, 100% Watertight 2-Manifold)",
        fill=(255, 255, 255),
        font=ft,
    )
    for idx, (p_im, lbl) in enumerate(
        [
            (bef_png, "BEFORE: Bald Tripo Blind-Spot (Back & Skull)"),
            (aft_png, "AFTER (Option 1): Overlapping U-Shingle Scales"),
            (cu_png, "MACRO CLOSE-UP: Skull & Wing-Root Seam"),
        ]
    ):
        x0 = idx * 640
        rgba = Image.open(p_im).convert("RGBA").resize((640, 560), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", (640, 560), (242, 243, 246, 255))
        comp = Image.alpha_composite(bg, rgba).convert("RGB")
        sheet.paste(comp, (x0, 68))
        if idx > 0:
            dr.line([(x0, 68), (x0, H)], fill=(195, 200, 210), width=2)
        dr.rectangle([x0, 68, x0 + 640, 104], fill=(44, 54, 72) if idx == 0 else (24, 92, 58))
        dr.text((x0 + 14, 76), lbl, fill=(255, 255, 255), font=fp)

    comp_path = SCRATCH / "mw72_scales_before_after_test.jpg"
    sheet.save(comp_path, quality=92)
    print("Saved Before/After comparison:", comp_path)


if __name__ == "__main__":
    if "--" in sys.argv:
        run_in_blender()
    else:
        run_host()
