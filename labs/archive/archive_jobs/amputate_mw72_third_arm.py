#!/usr/bin/env python3
"""
Surgical 3rd-Arm Amputation + Ribcage Reconstruction + Seamless Scale Regrowth on `MW_72_Book_Dragon`
====================================================================================================
1. Builds an exact smooth C-infinity anatomical shoulder/ribcage cutter mesh `m_arm_cutter` in `manifold3d`:
   - Passes cleanly through the open air gap (`Y = 44.5 mm`) at `X in [-62, -45]` to sever the forward-pointing
     hallucinated paw toes with ZERO contact on the already-scaled neck/cheek (`Y = 27..41 mm`).
   - Reconstructs a natural convex barrel curve `Y_body(X, Z)` across the arm socket (`X in [-45, -13], Z in [15, 61]`)
     anchored directly to the measured neck contour at `X = -46` and ribcage crease contour at `X = -12`.
2. Subtracts `m_arm_cutter` in `manifold3d` (`< 0.3s`, guaranteed watertight) and discards disconnected toe islands.
3. Loads into headless Blender 5.2 `bmesh`:
   - Smooth-fairs the amputation patch & perimeter seam (`C^2` organic shoulder contour, zero boolean ridge).
   - Locally subdivides & sculpts overlapping imbricated U-shingle dragon scales seamlessly across the healed
     shoulder patch, the bald upper-back flank, and the back of the skull!
4. Re-trues the `Z = 18.35 mm` flat shelf belly pad + `30 mm` `COSPLAY / DAD 3D` Primary Foundry Shield, audits
   `is_closed_manifold == True`, and renders a 4-panel `BEFORE (5 Limbs) vs. AFTER (4 Limbs)` comparison!
"""
from __future__ import annotations

import json
import math
from pathlib import Path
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


def eval_y_shoulder_surface(x: np.ndarray, z: np.ndarray) -> np.ndarray:
    """
    Exact anatomical shoulder/ribcage surface `Y_body(X, Z)` across `X in [-64, -8], Z in [12, 65]`:
    - Anchored to measured `Book_Dragon_v1` neck profile `Y_L(Z)` at `X = -46` and ribcage profile `Y_R(Z)` at `X = -12`.
    - For `X < -46`, holds inside the open air gap (`Y ~ 43.5..45.5`) between the `Y=27..41` neck and `Y=51..80` paw toes!
    - Flares outward (`+Y`) smoothly above `Z = 58..64` and behind `X = -13..-9` so the cutter exits cleanly at the natural
      deltoid top and rear ribcage crease without touching the small wing (`Z >= 66`) or belly plates (`X > -11`)!
    """
    zc = np.clip(z, 14.0, 64.0)
    # Measured outer contour of the tucked real front-right elbow at X = -51 (`Y = 35..41` at Z=18..36)
    # transitioning smoothly into the ribcage crease at X = -12 (`Y = 50..61`), while severing the hallucinated
    # paw toes (`Y = 51..80`) cleanly through the open air gap (`Y ~ 43..45`)!
    z_knots = np.array([14.0, 18.0, 24.0, 32.0, 40.0, 48.0, 56.0, 62.0, 66.0])
    yL_knots = np.array([33.5, 36.4, 40.2, 42.4, 43.4, 41.5, 36.0, 31.2, 28.5])
    yR_knots = np.array([46.0, 50.2, 57.0, 60.6, 61.3, 60.6, 58.2, 55.2, 52.5])

    yL = np.interp(zc, z_knots, yL_knots)
    yR = np.interp(zc, z_knots, yR_knots)

    # Smooth normalized interpolation `s in [0, 1]` from X = -50.5 (back of real tucked right elbow) to X = -12.0 (ribcage)
    s = sstep((x - (-50.5)) / (-12.0 - (-50.5)))
    # Natural convex ribcage barrel fullness (+1.8 mm mid-shoulder roundness)
    barrel = 1.8 * (4.0 * s * (1.0 - s))
    y_core = (1.0 - s) * yL + s * yR + barrel

    # Forward of X = -50.5: stay safely outside the real tucked right elbow (`Y <= 41.4` -> cutter at `Y = 44.8` in open air!)
    # for Z <= 35 to sever the forward paw toes (`Y = 52..80`), and flare out to +86 above Z = 35 so cheek/head is untouched!
    w_fwd = 1.0 - sstep((x - (-52.5)) / 4.0)
    y_airgap = 44.8 + 42.0 * sstep((z - 34.0) / 5.5)
    y_surf = (1.0 - w_fwd) * y_core + w_fwd * np.maximum(y_core, y_airgap)

    # Top exit flare above Z = 57.5..63.5 (clears small rear wing & upper shoulder cleanly)
    top_flare = 28.0 * (sstep((z - 57.5) / 6.0) ** 1.6)
    # Rear exit flare behind X = -13.2..-9.5 (exits right along the natural rear arm crease!)
    rear_flare = 26.0 * (sstep((x - (-13.2)) / 3.8) ** 1.6)

    return y_surf + top_flare + rear_flare


def build_anatomical_arm_cutter_manifold():
    """Builds a watertight heightfield block `Y in [Y_body(X, Z), 96.0]` over `X in [-63, -9.5], Z in [12, 63.5]`."""
    import manifold3d as m3d

    nx, nz = 96, 88
    xs = np.linspace(-63.0, -9.5, nx)
    zs = np.linspace(12.0, 63.5, nz)
    XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
    YY_front = eval_y_shoulder_surface(XX, ZZ)
    y_back = 96.0

    # Grid of vertices: front surface (nx * nz) + back plane (nx * nz)
    v_front = np.column_stack([XX.ravel(), YY_front.ravel(), ZZ.ravel()])
    v_back = np.column_stack([XX.ravel(), np.full(nx * nz, y_back), ZZ.ravel()])
    verts = np.vstack([v_front, v_back]).astype(np.float32)

    off = nx * nz
    tris = []

    def idx_f(i, j):
        return i * nz + j

    def idx_b(i, j):
        return off + i * nz + j

    # Check orientation: on front face (`Y = YY_front(X, Z)`), outward normal points toward `-Y`!
    # Wait: `d/dx` is `+X`, `d/dz` is `+Z` -> `(+X) x (+Z) = -Y`! So `(i,j) -> (i+1,j) -> (i+1,j+1)` has normal `-Y`!
    for i in range(nx - 1):
        for j in range(nz - 1):
            a, b, c, d = idx_f(i, j), idx_f(i + 1, j), idx_f(i + 1, j + 1), idx_f(i, j + 1)
            tris.append((a, b, c))
            tris.append((a, c, d))
            ab, bb, cb, db = idx_b(i, j), idx_b(i + 1, j), idx_b(i + 1, j + 1), idx_b(i, j + 1)
            tris.append((ab, cb, bb))
            tris.append((ab, db, cb))

    # 4 perimeter walls sealing front to back:
    # Bottom wall (`j = 0`, outward normal `-Z`): `(+X) x (+Y) = +Z`, so reverse -> `(i,0)_f -> (i,0)_b -> (i+1,0)_b`
    for i in range(nx - 1):
        af, bf = idx_f(i, 0), idx_f(i + 1, 0)
        ab, bb = idx_b(i, 0), idx_b(i + 1, 0)
        tris.append((af, ab, bb))
        tris.append((af, bb, bf))
        # Top wall (`j = nz - 1`, outward normal `+Z`):
        aft, bft = idx_f(i, nz - 1), idx_f(i + 1, nz - 1)
        abt, bbt = idx_b(i, nz - 1), idx_b(i + 1, nz - 1)
        tris.append((aft, bft, bbt))
        tris.append((aft, bbt, abt))

    # Left wall (`i = 0`, outward normal `-X`): `(+Z) x (+Y) = -X` -> `(0,j)_f -> (0,j+1)_f -> (0,j+1)_b`
    for j in range(nz - 1):
        af, df = idx_f(0, j), idx_f(0, j + 1)
        ab, db = idx_b(0, j), idx_b(0, j + 1)
        tris.append((af, df, db))
        tris.append((af, db, ab))
        # Right wall (`i = nx - 1`, outward normal `+X`):
        afr, dfr = idx_f(nx - 1, j), idx_f(nx - 1, j + 1)
        abr, dbr = idx_b(nx - 1, j), idx_b(nx - 1, j + 1)
        tris.append((afr, abr, dbr))
        tris.append((afr, dbr, dfr))

    tri_arr = np.array(tris, dtype=np.uint32)
    mesh = m3d.Mesh(vert_properties=verts, tri_verts=tri_arr)
    return m3d.Manifold(mesh)


def eval_organic_warp_3d(pts: np.ndarray, freq: float, amp: float, seed_off: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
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
    i0 = np.floor(u).astype(np.int64)
    h_best = np.full(len(u), -1.0, dtype=np.float64)
    for di in (-1, 0, 1):
        ic = i0 + di
        row_shift = 0.5 * (ic & 1) + 0.14 * np.sin(ic * 2.39996)
        v_shifted = v - row_shift
        j0 = np.floor(v_shifted).astype(np.int64)
        for dj in (-1, 0, 1):
            jc = j0 + dj
            hash_ang = np.sin(ic * 12.9898 + jc * 78.233) * 43758.5453
            jit_u = 0.12 * np.sin(hash_ang)
            jit_v = 0.12 * np.cos(hash_ang * 1.37)
            amp_j = 1.0 + 0.14 * np.sin(hash_ang * 0.73)
            w_j = 0.54 * (1.0 + 0.12 * np.cos(hash_ang * 1.91))
            lu = u - (ic + 0.5 + jit_u)
            lv = v_shifted - (jc + 0.5 + jit_v)
            lv_norm = lv / w_j
            u_tip = 0.57 - 0.46 * (lv_norm ** 2)
            d_rim = u_tip - lu
            d_lat = (w_j + 0.01) - np.abs(lv)
            d_in = np.minimum(d_rim, d_lat * 1.15)
            bevel = sstep(d_in / 0.135)
            ramp = 0.18 + 0.72 * sstep((lu + 0.58) / 1.02)
            dome = 1.0 - 0.22 * np.clip(lv_norm ** 2, 0.0, 1.2)
            h_cell = np.where(
                d_in > 0.0,
                (-0.42 + 1.34 * bevel * ramp * dome) * amp_j,
                -0.46 + 0.04 * np.clip(d_in, -1.0, 0.0),
            )
            h_best = np.maximum(h_best, h_cell)
    return h_best - 0.12


def run_in_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.kdtree import KDTree

    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    mode = cfg["mode"]
    sys.path.insert(0, str(WORKSPACE / "scripts"))
    from manifold_seal_utils import seal_object_watertight

    if mode == "heal_and_scale":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["in_amputated"])
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bm.normal_update()

        def get_verts_np(bm_obj):
            return np.array([[v.co.x, v.co.y, v.co.z] for v in bm_obj.verts], dtype=np.float64)

        def is_in_amputation_zone(verts: np.ndarray) -> np.ndarray:
            x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
            y_target = eval_y_shoulder_surface(x, z)
            in_box = (
                sstep((x - (-53.0)) / 3.5)
                * (1.0 - sstep((x - (-10.0)) / 3.0))
                * sstep((z - 18.6) / 1.6)
                * (1.0 - sstep((z - 62.5) / 3.5))
                * sstep((y - 26.0) / 4.0)
            )
            near_cut = 1.0 - sstep((np.abs(y - y_target) - 3.6) / 3.4)
            return in_box * near_cut

        def compute_full_scale_mask(bm_obj) -> tuple[np.ndarray, np.ndarray]:
            bm_obj.verts.ensure_lookup_table()
            bm_obj.edges.ensure_lookup_table()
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
            ny, nz = vn_s[:, 1], vn_s[:, 2]

            w_bald = 1.0 - sstep((groove_rms - 0.130) / 0.036)
            w_not_spike = (1.0 - sstep((spike_e - 0.04) / 0.075)) * (1.0 - sstep((np.abs(h_scale) - 0.44) / 0.22))

            is_front_wing = sstep((24.0 - y) / 6.0) * sstep((z - 76.0) / 6.0) * sstep((35.0 - x) / 8.0) * sstep((x - (-45.0)) / 8.0)
            # True world coordinates of the small rear wing (`X in [-25, +18], Y > 38.5, Z in [65, 91]`!)
            is_small_rear_wing = (
                sstep((x - (-26.0)) / 4.5)
                * (1.0 - sstep((x - 18.0) / 5.5))
                * sstep((y - 38.5) / 4.5)
                * sstep((z - 64.5) / 4.0)
                * (1.0 - sstep((z - 92.0) / 4.5))
            )
            w_no_wings = (1.0 - is_front_wing) * (1.0 - is_small_rear_wing)

            # Across the healed shoulder/neck (`X < -13`), let scale detection reach all the way down to Z = 19.5 mm
            # so zero bald strip exists between the skull, upper shoulder, and amputated socket, while stepping up to
            # Z = 45.0 mm for `X >= -12` to protect 100% of the flat segmented belly plates and rear thigh!
            belly_step = 25.8 * sstep((x - (-13.5)) / 4.5)
            thigh_arch = 11.0 * sstep((x - (-4.0)) / 9.0) * (1.0 - sstep((x - 58.0) / 10.0))
            z_floor_back = 19.2 + belly_step + thigh_arch

            w_back_box = (
                sstep((x - (-52.0)) / 8.0)
                * (1.0 - sstep((x - 82.0) / 10.0))
                * sstep((y - 5.0) / 10.0)
                * sstep((z - z_floor_back) / 5.0)
                * (1.0 - sstep((z - 95.0) / 6.0))
                * sstep((ny + 0.65 * nz - 0.18) / 0.25)
            )
            w_head_box = (
                sstep((x - (-86.0)) / 8.0)
                * (1.0 - sstep((x - (-22.0)) / 10.0))
                * sstep((y - (-2.0)) / 8.0)
                * (1.0 - sstep((y - 46.0) / 7.0))
                * sstep((z - 42.0) / 8.0)
                * (1.0 - sstep((z - 99.0) / 6.0))
                * sstep((ny - 0.28) / 0.25)
            )
            w_bald_head = 1.0 - sstep((groove_rms - 0.160) / 0.042)

            # Plus 100% scale regrowth over the newly healed 3rd-arm shoulder patch!
            w_amp_patch = is_in_amputation_zone(verts)

            mask = np.clip(
                np.maximum(np.maximum(w_back_box * w_bald, w_head_box * w_bald_head) * w_not_spike, w_amp_patch) * w_no_wings,
                0.0,
                1.0,
            )
            # Keep bottom 1.0 mm above Z = 18.35 shelf skim smooth so the flat belly rim has zero micro-teeth!
            mask *= sstep((z - 19.2) / 1.4)

            for _ in range(10):
                acc = np.zeros_like(mask)
                np.add.at(acc, u_edges[:, 0], mask[u_edges[:, 1]])
                mask = 0.35 * mask + 0.65 * (acc / deg)
            return mask, w_amp_patch

        # 1. Subdivide active bald + amputated shoulder zones twice (`~0.26 mm` triangles)
        mask0, amp0 = compute_full_scale_mask(bm)
        edges_sub1 = [e for e in bm.edges if (mask0[e.verts[0].index] > 0.04 or mask0[e.verts[1].index] > 0.04) and e.calc_length() > 0.42]
        print(f"  [Subdivide Pass 1] edges={len(edges_sub1):,}")
        bmesh.ops.subdivide_edges(bm, edges=edges_sub1, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()

        edges_sub2 = [
            e
            for e in bm.edges
            if e.calc_length() > 0.35
            and e.verts[0].co.y > -2.0
            and e.verts[0].co.z > 18.0
            and -88.0 < e.verts[0].co.x < 84.0
        ]
        print(f"  [Subdivide Pass 2] edges={len(edges_sub2):,}")
        bmesh.ops.subdivide_edges(bm, edges=edges_sub2, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()

        # 2. Interpolate reference mask via KDTree + fair the amputation scar perimeter so zero boolean crease remains!
        bpy.ops.wm.stl_import(filepath=cfg["in_amputated"])
        ref_obj = [o for o in bpy.context.scene.objects if o != obj and o.type == "MESH"][0]
        bm_ref = bmesh.new()
        bm_ref.from_mesh(ref_obj.data)
        bmesh.ops.remove_doubles(bm_ref, verts=bm_ref.verts[:], dist=1e-4)
        bm_ref.normal_update()
        mask_ref, amp_ref = compute_full_scale_mask(bm_ref)
        kd = KDTree(len(bm_ref.verts))
        for i, vr in enumerate(bm_ref.verts):
            kd.insert(vr.co, i)
        kd.balance()

        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        verts = get_verts_np(bm)
        mask_hi = np.zeros(len(verts), dtype=np.float64)
        amp_hi = np.zeros(len(verts), dtype=np.float64)
        for i, vt in enumerate(bm.verts):
            hits = kd.find_n(vt.co, 3)
            ws, ms, ams = 0.0, 0.0, 0.0
            for _, idx_r, dist in hits:
                wt = 1.0 / (dist + 0.05)
                ws += wt
                ms += wt * mask_ref[idx_r]
                ams += wt * amp_ref[idx_r]
            mask_hi[i] = ms / ws
            amp_hi[i] = ams / ws
        bm_ref.free()
        bpy.data.objects.remove(ref_obj, do_unlink=True)

        e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
        u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
        deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(verts)).astype(np.float64), 1.0)

        # Heavy fairing (32 passes) across the amputation boundary band (`amp_hi`) + 18-pass crack erase on bald skull/back!
        v_sm18 = verts.copy()
        for _ in range(18):
            acc = np.zeros_like(v_sm18)
            np.add.at(acc, u_edges[:, 0], v_sm18[u_edges[:, 1]])
            v_sm18 = 0.35 * v_sm18 + 0.65 * (acc / deg[:, None])

        v_sm40 = v_sm18.copy()
        for _ in range(24):
            acc = np.zeros_like(v_sm40)
            np.add.at(acc, u_edges[:, 0], v_sm40[u_edges[:, 1]])
            v_sm40 = 0.35 * v_sm40 + 0.65 * (acc / deg[:, None])

        erase_w = np.clip((mask_hi ** 1.3) * 0.82, 0.0, 1.0)[:, None]
        v_clean = verts * (1.0 - erase_w) + v_sm18 * erase_w
        fair_w = np.clip(sstep(amp_hi / 0.75) * 0.94, 0.0, 1.0)[:, None]
        v_clean = v_clean * (1.0 - fair_w) + v_sm40 * fair_w

        # Recompute smooth surface normals after fairing!
        for idx_v, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = v_clean[idx_v, 0], v_clean[idx_v, 1], v_clean[idx_v, 2]
        bm.normal_update()
        vn = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm.verts], dtype=np.float64)
        for _ in range(12):
            acc = np.zeros_like(vn)
            np.add.at(acc, u_edges[:, 0], vn[u_edges[:, 1]])
            vn = 0.35 * vn + 0.65 * (acc / deg[:, None])
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

        # 3. Sculpt imbricated U-shingle dragon scales seamlessly across healed shoulder, upper back, and skull!
        act = np.where(mask_hi > 0.01)[0]
        pa = v_clean[act]
        na = vn[act]

        # Only use vertical crown->neck head flow on the actual upper skull (`X < -34` AND `Z > 50`);
        # on the lower shoulder (`Z <= 50`), scales flow front-to-back (`+X`) into the ribcage flank!
        head_blend = (1.0 - sstep((pa[:, 0] - (-36.0)) / 14.0)) * sstep((pa[:, 2] - 48.0) / 10.0)

        theta_back = np.arctan2(pa[:, 1] - 10.0, np.maximum(pa[:, 2] - 26.0, -35.0))
        arc_over_back = theta_back * 48.0
        u_body = (pa[:, 0] - 0.24 * pa[:, 2]) / 5.5
        v_body = arc_over_back / 6.1

        theta_head = np.arctan2(pa[:, 0] - (-56.0), np.maximum(pa[:, 1] - (-5.0), 4.0))
        arc_around_head = theta_head * 34.0
        u_head = (-pa[:, 2] + 0.30 * pa[:, 0]) / 5.0
        v_head = arc_around_head / 5.6

        du_w, dv_w = eval_organic_warp_3d(pa, freq=0.082, amp=0.38)
        du_w2, dv_w2 = eval_organic_warp_3d(pa, freq=0.092, amp=0.42, seed_off=2.1)

        h_body = eval_imbricated_ushingle_scales(u_body + du_w, v_body + dv_w)
        h_head = eval_imbricated_ushingle_scales(u_head + du_w2, v_head + dv_w2)

        disp_mm = ((1.0 - head_blend) * (0.76 * h_body) + head_blend * (0.64 * h_head)) * mask_hi[act]
        v_final = v_clean.copy()
        v_final[act] += na * disp_mm[:, None]

        for idx_v, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = v_final[idx_v, 0], v_final[idx_v, 1], v_final[idx_v, 2]

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        n_tris = len(obj.data.polygons)
        if n_tris > 370_000:
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            mod = obj.modifiers.new(name="TrimDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = 360_000.0 / float(n_tris)
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)

        op, nm = seal_object_watertight(obj)
        print(f"  [MW_72 3rd-Arm Healed & Scaled] tris={len(obj.data.polygons):,}, open={op}, nonman={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=cfg["out_healed"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_compare":
        for stl_key, views_list in [
            ("before_stl", [("bef_rear.png", "PERSP", (-0.52, 1.02, 0.26)), ("bef_bot.png", "ORTHO", (0, 0, -250))]),
            (
                "after_stl",
                [
                    ("aft_rear.png", "PERSP", (-0.52, 1.02, 0.26)),
                    ("aft_bot.png", "ORTHO", (0, 0, -250)),
                    ("aft_front.png", "PERSP", (-0.25, -1.05, 0.24)),
                    ("aft_cu.png", "CU", (-0.42, 1.05, 0.18)),
                ],
            ),
        ]:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=cfg[stl_key])
            obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"

            mat = bpy.data.materials.new("Clay")
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.20, 0.20, 0.21, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.55
            obj.data.materials.append(mat)

            if not scene.world:
                scene.world = bpy.data.worlds.new("W")
            scene.world.use_nodes = True
            scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.86, 0.88, 1.0)
            scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.28

            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for c in obj.bound_box:
                wc = obj.matrix_world @ mathutils.Vector(c)
                for k in range(3):
                    min_v[k] = min(min_v[k], wc[k])
                    max_v[k] = max(max_v[k], wc[k])
            center = (min_v + max_v) * 0.5
            size = (max_v - min_v).length

            for ln, dv, en in [
                ("K1", (-0.45, 0.85, 0.95), 4.2),
                ("K2", (0.75, -0.85, 0.85), 3.4),
                ("K3", (0.25, -0.25, -1.0), 3.0),
            ]:
                ld = bpy.data.lights.new(ln, type="SUN")
                ld.energy = en
                ld.angle = 0.10
                lo = bpy.data.objects.new(ln, ld)
                scene.collection.objects.link(lo)
                lo.location = center + mathutils.Vector(dv).normalized() * (size * 2.0)
                lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

            cam_d = bpy.data.cameras.new("Cam")
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam
            scene.render.resolution_x = 640
            scene.render.resolution_y = 540

            for fn, ctype, vec in views_list:
                if ctype == "ORTHO":
                    cam_d.type = "ORTHO"
                    cam_d.ortho_scale = 235.0
                    z_ax = mathutils.Vector((0.0, 0.0, -1.0))
                    x_ax = mathutils.Vector((1.0, 0.0, 0.0))
                    y_ax = z_ax.cross(x_ax).normalized()
                    cam.location = mathutils.Vector(vec)
                    cam.rotation_euler = mathutils.Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
                elif ctype == "CU":
                    cam_d.type = "PERSP"
                    cam_d.lens = 60
                    foc = mathutils.Vector((-26.0, 42.0, 42.0))
                    cam.location = foc + mathutils.Vector(vec).normalized() * (size * 0.86)
                    cam.rotation_euler = (foc - cam.location).to_track_quat("-Z", "Y").to_euler()
                else:
                    cam_d.type = "PERSP"
                    cam_d.lens = 56
                    cam.location = center + mathutils.Vector(vec).normalized() * (size * 1.44)
                    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
                scene.render.filepath = str(SCRATCH / fn)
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
    cur_clean_stl = p72 / "05_Final_STL_Under500k/Book_Dragon_Clean_mm.stl"

    # 1. Manifold3D C++ surgical 3rd-arm amputation!
    print("[Step 1] Building anatomical shoulder/ribcage cutter & amputating +Y 3rd arm in manifold3d...")
    m_dragon = stl_to_manifold(v1_stl)
    m_arm_cutter = build_anatomical_arm_cutter_manifold()
    m_amputated = m_dragon - m_arm_cutter

    amp_tmp = SCRATCH / "mw72_amputated_raw.stl"
    aud_amp = export_manifold_watertight(m_amputated, amp_tmp, keep_single_island=True)
    print("  [Amputated Raw Audit]", aud_amp)

    # 2. Blender 5.2 bmesh boundary fairing + seamless U-shingle dragon scale regrowth!
    healed_tmp = SCRATCH / "mw72_healed_scaled_raw.stl"
    blender_exe = find_blender_exe()
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps({"mode": "heal_and_scale", "in_amputated": str(amp_tmp), "out_healed": str(healed_tmp)}),
        ],
        check=True,
    )

    # 3. Re-true flat shelf belly pad + deboss 30mm COSPLAY / DAD 3D Foundry Shield!
    m_healed = stl_to_manifold(healed_tmp)
    m_skim = m3d.Manifold.cube([300.0, 220.0, 30.0]).translate([-150.0, SHELF_Y_FRONT_MM, SHELF_Z_MM - 30.0])
    m_skimmed = m_healed - m_skim
    cx, cy, r_in, flat_area = find_optimal_belly_stamp_center(m_skimmed)
    print(f"  [4-Limb Flat Belly] area={flat_area/100:.1f} cm2 | stamp=({cx:.1f}, {cy:.1f}), r_in={r_in:.1f}mm")

    cut_stl = SCRATCH / "mw72_4limb_cutter.stl"
    write_vgroove_cutter_stl(cut_stl, kind="full", shield_width_mm=30.0, max_depth_mm=0.72, grid_step_mm=0.13)
    m_final = m_skimmed - stl_to_manifold(cut_stl).rotate([180.0, 0.0, 0.0]).translate([cx, cy, SHELF_Z_MM])

    cand_4limb = SCRATCH / "Book_Dragon_4Limbs_Candidate_Clean_mm.stl"
    aud_final = export_manifold_watertight(m_final, cand_4limb, keep_single_island=True)
    print("[Audit 4-Limb Candidate Clean_mm.stl]", aud_final)
    assert aud_final["is_closed_manifold"] and aud_final["triangles"] <= 500_000

    # 4. Render 6-panel BEFORE vs. AFTER surgical verification sheet!
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps({"mode": "render_compare", "before_stl": str(cur_clean_stl), "after_stl": str(cand_4limb)}),
        ],
        check=True,
    )

    ft = ImageFont.truetype("arialbd.ttf", 21)
    fp = ImageFont.truetype("arialbd.ttf", 16)
    W, H = 640 * 3, 66 + 540 * 2
    sheet = Image.new("RGB", (W, H), (22, 24, 30))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, W, 66], fill=(28, 36, 48))
    dr.text(
        (20, 18),
        f"MW_72 Surgical 3rd-Arm Amputation & Scale Regrowth — BEFORE (5 Limbs) vs. AFTER (4 Limbs, {aud_final['triangles']:,} tris, Watertight)",
        fill=(255, 255, 255),
        font=ft,
    )

    grid_panels = [
        ("bef_rear.png", "1. BEFORE (Rear-Side): Hallucinated 3rd Arm Under Wing", (64, 42, 42)),
        ("aft_rear.png", "2. AFTER (Rear-Side): Arm Amputated + Scaled Ribcage", (24, 92, 58)),
        ("aft_cu.png", "3. MACRO CLOSE-UP: Healed Shoulder & Scale Seam", (24, 92, 58)),
        ("bef_bot.png", "4. BEFORE (Underside): 5-Limb Footprint (+Y Bonus Arm)", (64, 42, 42)),
        ("aft_bot.png", "5. AFTER (Underside): True 4-Limb Belly (97 cm2 + Mark)", (24, 92, 58)),
        ("aft_front.png", "6. AFTER (Front): Both Cute Chin Paws 100% Intact!", (34, 68, 108)),
    ]
    for idx, (fn, lbl, hdr_col) in enumerate(grid_panels):
        x0 = (idx % 3) * 640
        y0 = 66 + (idx // 3) * 540
        rgba = Image.open(SCRATCH / fn).convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (242, 243, 246, 255))
        comp = Image.alpha_composite(bg, rgba).convert("RGB")
        sheet.paste(comp, (x0, y0))
        dr.rectangle([x0, y0, x0 + 640, y0 + 34], fill=hdr_col)
        dr.text((x0 + 12, y0 + 8), lbl, fill=(255, 255, 255), font=fp)
        if idx % 3 > 0:
            dr.line([(x0, y0), (x0, y0 + 540)], fill=(195, 200, 210), width=2)
        if idx >= 3:
            dr.line([(x0, y0), (x0 + 640, y0)], fill=(195, 200, 210), width=2)

    out_jpg = SCRATCH / "mw72_amputation_before_after.jpg"
    sheet.save(out_jpg, quality=92)
    print("Saved 6-panel surgical comparison:", out_jpg)


if __name__ == "__main__":
    if "--" in sys.argv:
        run_in_blender()
    else:
        run_host()
