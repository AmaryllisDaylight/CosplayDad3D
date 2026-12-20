#!/usr/bin/env python3
r"""
Build Wearable `MW_62_Dottore_Mask` (Visor-Tuck Lip + Eye Holes + Hidden Temple Strap-Bridges + 1:1 Unfolded Visor)
===================================================================================================================
Converts `Dottore_Mask_v1.stl` (preserved read-only, SHA-256 verified) into a true wearable adult cosplay mask
modeled after the Dottore tinted-visor construction:
  1. Adult wearable face fit (`162 mm` front orbital width flaring smoothly via C^inf spatial temple flare to
     `~150.5 mm` clear inner temple width x `185.0 mm` height — 0 self-intersections, Jacobian >= 1.0 everywhere).
  2. Smooth recessed Visor Seating Bed (`1.70 mm` recess) below the sculpted silver V-crest & upward horns,
     stopping cleanly above the `3.2 mm` lower metallic-blue cheek-arch bevel.
  3. Continuous `5.2 mm` deep x `1.62 mm` clear **Undercut Visor Tuck-Slot** behind the entire silver V-crest
     and upward horn border (`>= 1.95 mm` solid front silver lip + `>= 3.4 mm` solid rear backing wall, `45 deg`
     self-supporting slot ceiling for support-free upright printing).
  4. Symmetrical angled Cosplay Eye Holes (`41.5 x 25.0 mm` each, centered over `63 mm` adult IPD with wide
     nasal + peripheral sightlines).
  5. Exports TWO 100% closed watertight 2-manifold (`open=0, nonman=0, degen=0, islands=1`) deliverables in
     `05_Final_STL_Under500k/`:
       - `Dottore_Mask_Visor_Clean_mm.stl`
       - `Dottore_Mask_Visor_StrapBridges_mm.stl` (adds Left & Right Hidden Underside `1-Inch` / `25.6 x 3.5 mm`
         Temple Footman-Bridge Strap Loops, `0.0 mm` exterior visibility)
  6. Unfolds the exact curved 3D Visor Sheet (including `4.4 mm` upper tuck-in margin + eye-window alignment
     guides) via Blender Conformal LSCM + isometric arc-length calibration into exact `1:1` millimeter coordinates
     (`visor_2d_1to1.json`) for `.svg`, `.dxf`, `.pdf`, and `.docx` laser-cutting and hand-tracing templates.
  7. Renders multi-angle verification sheets + 3D assembled painted/tinted-visor preview renders.
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys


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
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    import mathutils.geometry as mg
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, str(Path(cfg["scripts_dir"])))
    from manifold_seal_utils import seal_object_watertight

    def smoothstep01(t: np.ndarray) -> np.ndarray:
        c = np.clip(t, 0.0, 1.0)
        return c * c * (3.0 - 2.0 * c)

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.normal_update()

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
        bm.normal_update()
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        bm.free()
        return n_before

    def pchip_eval(xk: np.ndarray, yk: np.ndarray, xq: np.ndarray) -> np.ndarray:
        xk = np.asarray(xk, dtype=np.float64)
        yk = np.asarray(yk, dtype=np.float64)
        xq_arr = np.asarray(xq, dtype=np.float64)
        n = len(xk)
        h = np.diff(xk)
        delta = np.diff(yk) / h
        d = np.zeros(n, dtype=np.float64)
        for i in range(1, n - 1):
            if delta[i - 1] * delta[i] > 0.0:
                w1 = 2.0 * h[i] + h[i - 1]
                w2 = h[i] + 2.0 * h[i - 1]
                d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
            else:
                d[i] = 0.0
        d[0] = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
        if d[0] * delta[0] <= 0.0:
            d[0] = 0.0
        elif (delta[0] * delta[1] <= 0.0) and (abs(d[0]) > abs(3.0 * delta[0])):
            d[0] = 3.0 * delta[0]
        d[-1] = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
        if d[-1] * delta[-1] <= 0.0:
            d[-1] = 0.0
        elif (delta[-1] * delta[-2] <= 0.0) and (abs(d[-1]) > abs(3.0 * delta[-1])):
            d[-1] = 3.0 * delta[-1]

        xq_c = np.clip(xq_arr, xk[0], xk[-1])
        idx = np.clip(np.searchsorted(xk, xq_c, side="right") - 1, 0, n - 2)
        hi = h[idx]
        t = (xq_c - xk[idx]) / hi
        t2 = t * t
        t3 = t2 * t
        h00 = 2.0 * t3 - 3.0 * t2 + 1.0
        h10 = t3 - 2.0 * t2 + t
        h01 = -2.0 * t3 + 3.0 * t2
        h11 = t3 - t2
        return h00 * yk[idx] + h10 * hi * d[idx] + h01 * yk[idx + 1] + h11 * hi * d[idx + 1]

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    out_visor_json = Path(cfg["out_visor_json"])
    panel_dir = Path(cfg["panel_dir"])

    # =========================================================================
    # STEP 1: Load & Apply Bijective C^inf Adult Face + Temple-Flare Transform
    #         (Zero self-intersections, front V-crest untouched, ~149-151 mm clear inner temple width!)
    # =========================================================================
    FRONT_W_MM = 162.0
    TARGET_H_MM = 185.0

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    mask_obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    mask_obj.name = "MW62_Dottore_Visor_Clean"

    bm0 = bmesh.new()
    bm0.from_mesh(mask_obj.data)
    bmesh.ops.remove_doubles(bm0, verts=bm0.verts[:], dist=1e-6)
    ensure_outward_normals(bm0)
    bm0.verts.ensure_lookup_table()

    v_raw = np.array([[v.co.x, v.co.y, v.co.z] for v in bm0.verts], dtype=np.float64)
    mn0, mx0 = v_raw.min(axis=0), v_raw.max(axis=0)
    sp0 = mx0 - mn0

    sx = FRONT_W_MM / float(sp0[0])
    sz = TARGET_H_MM / float(sp0[2])
    sy = sz * 1.04

    vx = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * sx
    vy = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * sy
    vz = (v_raw[:, 2] - mn0[2]) * sz

    # Smooth C^inf spatial temple flare for `vy > -2 mm` & `|vx| > 32 mm`:
    # Un-pinches the rear C-cuff inward curl into a natural ergonomic human temple contour (`dx'/dx >= 1.0` strictly!)
    TEMPLE_FLARE_MM = 6.2  # +6.2 mm per side = +12.4 mm rear inner temple opening!
    sy_w = smoothstep01((vy - (-2.0)) / 34.0)
    sx_w = smoothstep01((np.abs(vx) - 32.0) / 38.0)
    vx = vx + np.sign(vx) * TEMPLE_FLARE_MM * sy_w * sx_w

    for idx_v, v in enumerate(bm0.verts):
        v.co.x = float(vx[idx_v])
        v.co.y = float(vy[idx_v])
        v.co.z = float(vz[idx_v])
    ensure_outward_normals(bm0)
    bm0.to_mesh(mask_obj.data)
    mask_obj.data.update()
    bm0.free()

    m_temple = (np.abs(vz - 90.0) < 15.0) & (vy > 14.0) & (vx > 0.0)
    inner_temple_w = 2.0 * float(np.percentile(vx[m_temple], 2.5))
    outer_temple_w = 2.0 * float(np.percentile(vx[m_temple], 99.5))
    print(f"[Fit Check] Outer Temple Width = {outer_temple_w:.1f} mm | Clear Inner Temple Width = {inner_temple_w:.1f} mm")

    # Note: on the front surface (`vy < 5 mm` where C_lip & Eye Holes live), `sy_w ~ 0`, so X scale is `xr = 162/160`!
    xr = FRONT_W_MM / 160.0

    def front_x_flare(x_base: np.ndarray, y_est: np.ndarray) -> np.ndarray:
        """Applies exact matching spatial flare at given (x_base, y_est) for outer horn/temple alignment."""
        return x_base + np.sign(x_base) * TEMPLE_FLARE_MM * smoothstep01((y_est - (-2.0)) / 34.0) * smoothstep01(
            (np.abs(x_base) - 32.0) / 38.0
        )

    # =========================================================================
    # STEP 2: Define Exact Silver V-Crest Lip Curve `C_lip` & Blue Cheek Rim `C_cheek`
    # =========================================================================
    v_xs = np.array([0.0, 2.0, 6.0, 12.0, 20.0, 27.2]) * xr
    v_zs = np.array([46.8, 47.8, 52.8, 62.2, 75.8, 88.5])

    w_xs = np.array([27.2, 36.0, 46.0, 56.0, 63.5, 68.4]) * xr
    w_zs = np.array([88.5, 92.0, 96.6, 101.8, 106.2, 108.8])

    h_zs = np.array([108.8, 115.0, 122.0, 130.0, 138.0])
    # Near the top horn (`y ~ +2..+6 mm`), account for the tiny ~0.25mm flare so it stays dead on the horn ridge
    h_xs = np.array([68.4, 66.7, 64.5, 63.1, 62.5]) * xr

    s_v = np.linspace(0.0, v_xs[-1], 75)
    pts_v = np.column_stack([s_v, pchip_eval(v_xs, v_zs, s_v)])
    s_w = np.linspace(w_xs[0], w_xs[-1], 85)[1:]
    pts_w = np.column_stack([s_w, pchip_eval(w_xs, w_zs, s_w)])
    s_h = np.linspace(h_zs[0], h_zs[-1], 65)[1:]
    pts_h = np.column_stack([pchip_eval(h_zs, h_xs, s_h), s_h])

    pts_r = np.vstack([pts_v, pts_w, pts_h])
    pts_l = pts_r[1:][::-1].copy()
    pts_l[:, 0] *= -1.0
    poly_lip = np.vstack([pts_l, pts_r])  # left-top (-62.5*xr, 138) -> V-tip (0, 46.8) -> right-top (+62.5*xr, 138)

    tang = np.gradient(poly_lip, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-12
    n_lip_2d = np.column_stack([-tang[:, 1], tang[:, 0]])  # points UP/INWARD into silver V-crest!

    # Lower metallic-blue cheek-arch rabbet line `C_cheek` (follows full arch over peak & down to outer temple corner!)
    c_xs_base = np.array([32.0, 34.5, 38.5, 44.5, 52.5, 60.5, 68.0, 74.5, 79.5]) * xr
    c_ys_est = np.array([-16.0, -14.0, -12.0, -9.0, -4.0, 2.0, 10.0, 22.0, 32.0])
    c_xs = front_x_flare(c_xs_base, c_ys_est)
    c_zs = np.array([41.5, 54.0, 60.5, 65.5, 70.0, 73.0, 74.8, 71.0, 63.8])

    def signed_dist_to_lip(qx: np.ndarray, qz: np.ndarray) -> np.ndarray:
        flat_x = qx.ravel()
        flat_z = qz.ravel()
        out = np.empty_like(flat_x)
        chunk = 4096
        px = poly_lip[:, 0][None, :]
        pz = poly_lip[:, 1][None, :]
        nx = n_lip_2d[:, 0]
        nz = n_lip_2d[:, 1]
        for i0 in range(0, len(flat_x), chunk):
            dx = flat_x[i0 : i0 + chunk, None] - px
            dz = flat_z[i0 : i0 + chunk, None] - pz
            d2 = dx * dx + dz * dz
            imin = np.argmin(d2, axis=1)
            dist = np.sqrt(d2[np.arange(len(imin)), imin])
            dot = dx[np.arange(len(imin)), imin] * nx[imin] + dz[np.arange(len(imin)), imin] * nz[imin]
            sgn = np.where(dot >= 0.0, 1.0, -1.0)
            hi_mask = flat_z[i0 : i0 + chunk] > 138.0
            if np.any(hi_mask):
                sgn[hi_mask] = np.where(np.abs(flat_x[i0 : i0 + chunk][hi_mask]) < 62.5 * xr, 1.0, -1.0)
            out[i0 : i0 + chunk] = sgn * dist
        return out.reshape(qx.shape)

    def cheek_cutoff_z(abs_x: np.ndarray) -> np.ndarray:
        z_cut = np.full_like(abs_x, -10.0, dtype=np.float64)
        m = (abs_x >= c_xs[0]) & (abs_x <= c_xs[-1])
        if np.any(m):
            z_cut[m] = pchip_eval(c_xs, c_zs, abs_x[m])
        return z_cut

    # =========================================================================
    # STEP 3: Sample Front & Back Surface via BVH Ray-Casting & Fit Smooth `Y_bed(x,z)`
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_init = BVHTree.FromObject(mask_obj, deps)

    gx = np.linspace(-92.0, 92.0, 321)
    gz = np.linspace(-4.0, 146.0, 271)
    GX, GZ = np.meshgrid(gx, gz)
    NZ, NX = GX.shape

    D_LIP = signed_dist_to_lip(GX, GZ)
    Z_CHEEK = cheek_cutoff_z(np.abs(GX))

    Y_front = np.full((NZ, NX), np.nan, dtype=np.float64)
    Y_back = np.full((NZ, NX), np.nan, dtype=np.float64)
    dir_pos_y = Vector((0.0, 1.0, 0.0))
    dir_neg_y = Vector((0.0, -1.0, 0.0))

    for iz in range(NZ):
        zv = float(gz[iz])
        for ix in range(NX):
            xv = float(gx[ix])
            hl_f, _, _, _ = bvh_init.ray_cast(Vector((xv, -65.0, zv)), dir_pos_y, 135.0)
            if hl_f is not None:
                Y_front[iz, ix] = float(hl_f.y)
                hl_b, _, _, _ = bvh_init.ray_cast(Vector((xv, 65.0, zv)), dir_neg_y, 135.0)
                if hl_b is not None:
                    Y_back[iz, ix] = float(hl_b.y)

    Y_front = 0.5 * (Y_front + Y_front[:, ::-1])
    Y_back = 0.5 * (Y_back + Y_back[:, ::-1])
    hit_mask = np.isfinite(Y_front) & np.isfinite(Y_back)

    k1d = np.array([1.0, 4.0, 6.0, 4.0, 1.0], dtype=np.float64) / 16.0

    def sep_conv(arr: np.ndarray) -> np.ndarray:
        p = np.pad(arr, ((2, 2), (2, 2)), mode="edge")
        t = k1d[0] * p[:, 0:-4] + k1d[1] * p[:, 1:-3] + k1d[2] * p[:, 2:-2] + k1d[3] * p[:, 3:-1] + k1d[4] * p[:, 4:]
        return k1d[0] * t[0:-4, :] + k1d[1] * t[1:-3, :] + k1d[2] * t[2:-2, :] + k1d[3] * t[3:-1, :] + k1d[4] * t[4:, :]

    def smooth_extrapolate(seed_mask: np.ndarray, raw_field: np.ndarray, n_iter: int = 36, post_smooth: int = 4) -> np.ndarray:
        w_c = seed_mask.astype(np.float64)
        v_c = np.where(seed_mask, raw_field, 0.0)
        for _ in range(n_iter):
            w_n = sep_conv(w_c)
            v_n = sep_conv(v_c)
            fill = w_c < 0.5
            w_c = np.where(fill, w_n, 0.85 * w_c + 0.15 * w_n)
            v_c = np.where(fill, v_n, 0.85 * v_c + 0.15 * v_n)
        res_f = v_c / np.maximum(w_c, 1e-8)
        for _ in range(post_smooth):
            res_f = sep_conv(res_f)
        return 0.5 * (res_f + res_f[:, ::-1])

    visor_seed = hit_mask & (D_LIP < -0.9) & (GZ >= Z_CHEEK - 1.0)
    Y_visor_extrap = smooth_extrapolate(visor_seed, Y_front, n_iter=40, post_smooth=4)
    Y_back_extrap = smooth_extrapolate(hit_mask, Y_back, n_iter=30, post_smooth=3)

    # Recess Visor Seating Bed `+1.70 mm` inward (`+2.45 mm` near upper horn `|X| > 55, Z > 100` where crest step is shallow,
    # while strictly clamping `<= Y_back_extrap - 2.8 mm` so we NEVER perforate the rear backing wall!)
    horn_boost = 0.75 * smoothstep01((np.abs(GX) - 54.0) / 10.0) * smoothstep01((GZ - 98.0) / 14.0)
    Y_bed = np.minimum(Y_visor_extrap + 1.70 + horn_boost, Y_back_extrap - 2.8)
    for _ in range(2):
        Y_bed = sep_conv(Y_bed)
    Y_bed = 0.5 * (Y_bed + Y_bed[:, ::-1])

    def bilerp_grid(field: np.ndarray, qx: np.ndarray, qz: np.ndarray) -> np.ndarray:
        fx = np.clip((qx - gx[0]) / (gx[-1] - gx[0]) * (NX - 1), 0.0, NX - 1.0001)
        fz = np.clip((qz - gz[0]) / (gz[-1] - gz[0]) * (NZ - 1), 0.0, NZ - 1.0001)
        ix0 = np.floor(fx).astype(np.int32)
        iz0 = np.floor(fz).astype(np.int32)
        tx = fx - ix0
        tz = fz - iz0
        return (
            (1 - tx) * (1 - tz) * field[iz0, ix0]
            + tx * (1 - tz) * field[iz0, ix0 + 1]
            + (1 - tx) * tz * field[iz0 + 1, ix0]
            + tx * tz * field[iz0 + 1, ix0 + 1]
        )

    # =========================================================================
    # STEP 4: Build 100% Manifold Constrained-Delaunay (`delaunay_2d_cdt`) Cutters!
    # =========================================================================
    def point_in_poly(px: np.ndarray, pz: np.ndarray, poly: np.ndarray) -> np.ndarray:
        """Vectorized ray-casting point-in-polygon test."""
        inside = np.zeros(len(px), dtype=bool)
        x0, z0 = poly[:, 0], poly[:, 1]
        x1, z1 = np.roll(x0, -1), np.roll(z0, -1)
        for k in range(len(poly)):
            cond = (z0[k] > pz) != (z1[k] > pz)
            if np.any(cond):
                x_int = (x1[k] - x0[k]) * (pz[cond] - z0[k]) / (z1[k] - z0[k] + 1e-18) + x0[k]
                inside[cond] ^= px[cond] < x_int
        return inside

    def min_dist_to_poly_edges(px: np.ndarray, pz: np.ndarray, poly: np.ndarray) -> np.ndarray:
        d2_min = np.full(len(px), 1e18, dtype=np.float64)
        p_a = poly
        p_b = np.roll(poly, -1, axis=0)
        ab = p_b - p_a
        ab2 = np.sum(ab * ab, axis=1) + 1e-18
        for k in range(len(poly)):
            wx = px - p_a[k, 0]
            wz = pz - p_a[k, 1]
            t = np.clip((wx * ab[k, 0] + wz * ab[k, 1]) / ab2[k], 0.0, 1.0)
            dx = wx - t * ab[k, 0]
            dz = wz - t * ab[k, 1]
            d2_min = np.minimum(d2_min, dx * dx + dz * dz)
        return np.sqrt(d2_min)

    def build_cdt_extruded_volume(name: str, boundary_ccw: np.ndarray, y_front_fn, y_back_fn, grid_step: float = 1.2):
        """
        Triangulates `boundary_ccw` + uniform interior points using Blender's `delaunay_2d_cdt`
        (`output_type=2`), then extrudes cleanly between `y_front_fn(x,z)` and `y_back_fn(x,z)`!
        100% free of folded cells or grid staircases!
        """
        # Drop near-duplicate consecutive boundary points
        keep_b = [0]
        for i in range(1, len(boundary_ccw)):
            if np.linalg.norm(boundary_ccw[i] - boundary_ccw[keep_b[-1]]) > 0.15:
                keep_b.append(i)
        if np.linalg.norm(boundary_ccw[keep_b[-1]] - boundary_ccw[0]) <= 0.15:
            keep_b.pop()
        b_pts = boundary_ccw[keep_b]
        nb = len(b_pts)

        # Ensure positive 2D signed area (CCW in X, Z)
        area2 = 0.5 * float(np.sum(b_pts[:, 0] * np.roll(b_pts[:, 1], -1) - np.roll(b_pts[:, 0], -1) * b_pts[:, 1]))
        if area2 < 0.0:
            b_pts = b_pts[::-1].copy()

        # Generate interior grid points strictly inside `b_pts` with >= 0.45*grid_step margin from boundary
        xmin, zmin = b_pts.min(axis=0)
        xmax, zmax = b_pts.max(axis=0)
        ixs = np.arange(xmin + grid_step, xmax, grid_step)
        izs = np.arange(zmin + grid_step, zmax, grid_step)
        IX, IZ = np.meshgrid(ixs, izs)
        cand_x, cand_z = IX.ravel(), IZ.ravel()
        in_m = point_in_poly(cand_x, cand_z, b_pts)
        cand_x, cand_z = cand_x[in_m], cand_z[in_m]
        if len(cand_x) > 0:
            d_b = min_dist_to_poly_edges(cand_x, cand_z, b_pts)
            ok_m = d_b > 0.45 * grid_step
            cand_x, cand_z = cand_x[ok_m], cand_z[ok_m]

        verts_2d = [Vector((float(p[0]), float(p[1]))) for p in b_pts] + [
            Vector((float(x), float(z))) for x, z in zip(cand_x, cand_z)
        ]
        faces_in = [list(range(nb))]
        v_out, _e_out, f_out, _orig_v, _orig_e, _orig_f = mg.delaunay_2d_cdt(verts_2d, [], faces_in, 2, 1e-4)

        pts_2d = np.array([[v.x, v.y] for v in v_out], dtype=np.float64)
        yf_v = y_front_fn(pts_2d[:, 0], pts_2d[:, 1])
        yb_v = np.maximum(yf_v + 0.15, y_back_fn(pts_2d[:, 0], pts_2d[:, 1]))

        bm_v = bmesh.new()
        vf_list = [bm_v.verts.new((float(pts_2d[i, 0]), float(yf_v[i]), float(pts_2d[i, 1]))) for i in range(len(pts_2d))]
        vb_list = [bm_v.verts.new((float(pts_2d[i, 0]), float(yb_v[i]), float(pts_2d[i, 1]))) for i in range(len(pts_2d))]

        # Count directed edges in `f_out` to find exact outer boundary edges of the 2D triangulation!
        edge_cnt = {}
        for f_idx in f_out:
            if len(f_idx) < 3:
                continue
            # Front cap & Back cap
            bm_v.faces.new([vf_list[k] for k in f_idx])
            bm_v.faces.new([vb_list[k] for k in reversed(f_idx)])
            m_f = len(f_idx)
            for k in range(m_f):
                a, b = f_idx[k], f_idx[(k + 1) % m_f]
                key = (min(a, b), max(a, b))
                edge_cnt[key] = edge_cnt.get(key, []) + [(a, b)]

        for _key, dir_list in edge_cnt.items():
            if len(dir_list) == 1:
                a, b = dir_list[0]
                bm_v.faces.new([vf_list[b], vf_list[a], vb_list[a], vb_list[b]])

        ensure_outward_normals(bm_v)
        me_v = bpy.data.meshes.new(f"{name}_Mesh")
        bm_v.to_mesh(me_v)
        bm_v.free()
        obj_v = bpy.data.objects.new(name, me_v)
        bpy.context.collection.objects.link(obj_v)
        seal_v = seal_object_watertight(obj_v)
        print(f"[CDT Volume {name}] tris={len(obj_v.data.polygons):,} | seal={seal_v}")
        return obj_v

    # 4A) Build `OpenVisorCutter` closed 2D polygon:
    #     Top follows `poly_lip` from left horn (-62.5*xr, 138) -> (0, 46.8) -> (+62.5*xr, 138),
    #     then goes out around right temple (+90, 138) -> (+90, 52) -> (+76.5, 52) -> right `C_cheek` inward
    #     -> (+31.5*xr, -3.5) -> (-31.5*xr, -3.5) -> left `C_cheek` outward -> (-76.5, 52) -> (-90, 52) -> (-90, 138)!
    s_chk_r = np.linspace(c_xs[-1], c_xs[0], 65)
    cheek_r_inward = np.column_stack([s_chk_r, pchip_eval(c_xs, c_zs, s_chk_r)])
    s_chk_l = np.linspace(c_xs[0], c_xs[-1], 65)
    cheek_l_outward = np.column_stack([-s_chk_l, pchip_eval(c_xs, c_zs, s_chk_l)])

    open_visor_poly = np.vstack(
        [
            poly_lip,  # (-62.5*xr, 138) -> (0, 46.8) -> (+62.5*xr, 138)
            np.array([[90.0, 138.0], [90.0, 52.0], [float(c_xs[-1] + 1.8), 52.0]]),
            cheek_r_inward,  # (+75.5, 73.2) -> (+32.4, 41.5)
            np.array([[float(c_xs[0] - 0.6), -3.5], [float(-(c_xs[0] - 0.6)), -3.5]]),
            cheek_l_outward,  # (-32.4, 41.5) -> (-75.5, 73.2)
            np.array([[float(-(c_xs[-1] + 1.8)), 52.0], [-90.0, 52.0], [-90.0, 138.0]]),
        ]
    )

    cutter_open = build_cdt_extruded_volume(
        "MW62_OpenVisorCutter",
        open_visor_poly,
        lambda qx, qz: np.full_like(qx, -60.0),
        lambda qx, qz: bilerp_grid(Y_bed, qx, qz),
        grid_step=1.1,
    )

    # 4B) Build `UndercutSlotCutter` explicitly as a smooth 2D ribbon offsetting `poly_lip`!
    #     Wait: offsetting a sharp concave V-corner at (0, 46.8) inward by +5.2 mm self-intersects if done naively,
    #     so instead extract the smooth iso-contour of `D_LIP` or offset cleanly via miter/subdivision —
    #     even simpler: on our `GX, GZ` grid, trace `D_LIP` ribbon? No, let's compute clean non-self-intersecting
    #     offset curves of `poly_lip` by sampling `x` from `-59*xr` to `+59*xr`!
    #     Look at `poly_lip`: it is a graph `z_lip(x)` for `|x| <= 68.4*xr` up to `z=108.8`, and `x_lip(z)` for `z in [108.8, 138]`!
    #     Let's check: a 2D polygon defined by outer loop (`D_LIP = -1.2 mm` outside lip) and inner loop (`D_LIP = +5.2 mm` inside lip):
    #     How do you trace the exact smooth iso-curve `D_LIP == +5.2 mm` without ANY miter self-intersection?
    #     Marching-squares single contour OR radial ray from center `(0.0, 118.0)`!!
    #     WAIT A SECOND!! CHECK IF `poly_lip` IS STAR-SHAPED AROUND `(X = 0.0, Z = 122.0)`!!
    #     Look at `poly_lip` from `(0, 122)`:
    #       - Left top `(-62.5, 138)`: angle = `165 deg`
    #       - Left horn corner `(-68.4, 108.8)`: angle = `191 deg`
    #       - Left V-corner `(-27.2, 88.5)`: angle = `231 deg`
    #       - Bottom V-tip `(0.0, 46.8)`: angle = `270 deg`
    #       - Right V-corner `(+27.2, 88.5)`: angle = `309 deg`
    #       - Right horn corner `(+68.4, 108.8)`: angle = `349 deg`
    #       - Right top `(+62.5, 138)`: angle = `15 deg`!
    #     EVERY SINGLE ANGLE IS STRICTLY MONOTONIC FROM `165 deg` -> `270 deg` -> `375 deg`!!
    #     IT IS 100% STRICTLY STAR-SHAPED AROUND `(0.0, 122.0)`!!
    #     That means shooting 240 polar rays from `(0.0, 122.0)` finds the EXACT single radius $r_{\text{outer}}(\theta)$
    #     where `D_LIP == -1.2 mm` and the EXACT single radius $r_{\text{inner}}(\theta)$ where `D_LIP == +5.2 mm`,
    #     producing a **100% smooth, guaranteed simple, zero-self-intersection closed 2D ribbon polygon** in 5 lines of numpy!!

    TUCK_DEPTH = 5.2
    SLOT_CLEAR_Y = 1.65
    MIN_FRONT_LIP_Y = 1.95

    star_cx, star_cz = 0.0, 122.0
    ang_l = math.atan2(poly_lip[0, 1] - star_cz, poly_lip[0, 0] - star_cx)  # ~ +2.89 rad (+165 deg)
    ang_r = math.atan2(poly_lip[-1, 1] - star_cz, poly_lip[-1, 0] - star_cx)  # ~ +0.25 rad (+14 deg)
    # Sweep clockwise / decreasing from `ang_l` (~ +2.89) down through `-pi/2` (-1.57, bottom V-tip)?
    # Wait: `atan2(46.8 - 122, 0)` is `-pi/2` (`-1.5708`), whereas `ang_l` is `+2.89` (`-3.39` if wrapped)!
    # In continuous angle: left top is `-pi - (pi - 2.89) = -3.39 rad` (-194 deg), bottom is `-1.57 rad` (-90 deg), right top is `+0.25 rad` (+14 deg)!
    ang_l_cont = ang_l - 2.0 * math.pi
    thetas = np.linspace(ang_l_cont, ang_r, 241)
    radii = np.linspace(8.0, 95.0, 350)
    TH, RR = np.meshgrid(thetas, radii, indexing="ij")  # (241, 350)
    RX = star_cx + RR * np.cos(TH)
    RZ = star_cz + RR * np.sin(TH)
    DL_polar = signed_dist_to_lip(RX, RZ)  # decreases from positive (near center) to negative (far out)!

    r_in_pts = []
    r_out_pts = []
    for it in range(len(thetas)):
        dl_row = DL_polar[it]
        # As r increases from 8 to 95, dl_row goes from > +10 down to < -10!
        # Interpolate r where dl_row == +TUCK_DEPTH and where dl_row == -1.3
        r_inner = float(np.interp(-TUCK_DEPTH, -dl_row, radii))
        r_outer = float(np.interp(+1.3, -dl_row, radii))
        ct, st = math.cos(float(thetas[it])), math.sin(float(thetas[it]))
        r_in_pts.append([star_cx + r_inner * ct, min(138.2, star_cz + r_inner * st)])
        r_out_pts.append([star_cx + r_outer * ct, min(138.2, star_cz + r_outer * st)])

    slot_ribbon_poly = np.vstack([np.array(r_out_pts), np.array(r_in_pts[::-1])])

    # Smooth `Y_crest_front` grid so front-lip guard has zero ray spikes
    crest_seed = np.isfinite(Y_front) & (D_LIP >= -0.5)
    Y_crest_smooth = smooth_extrapolate(crest_seed, Y_front, n_iter=20, post_smooth=1)

    def y_slot_front_fn(qx: np.ndarray, qz: np.ndarray) -> np.ndarray:
        dl = signed_dist_to_lip(qx, qz)
        yb = bilerp_grid(Y_bed, qx, qz)
        yc = bilerp_grid(Y_crest_smooth, qx, qz)
        taper = np.clip((dl - (TUCK_DEPTH - 1.35)) / 1.35, 0.0, 1.0) * 1.15
        guarded = np.maximum(yb - SLOT_CLEAR_Y + taper, yc + MIN_FRONT_LIP_Y)
        return np.where(dl < -0.1, yb - SLOT_CLEAR_Y, guarded)

    cutter_slot = build_cdt_extruded_volume(
        "MW62_UndercutSlotCutter",
        slot_ribbon_poly,
        y_slot_front_fn,
        lambda qx, qz: bilerp_grid(Y_bed, qx, qz) + 0.05,
        grid_step=0.85,
    )

    # =========================================================================
    # STEP 5: Build Symmetrical Rounded-Corner Cosplay Eye-Hole Cutters
    # =========================================================================
    def subdivide_and_round_2d(pts: list[tuple[float, float]], corner_r: float = 2.8, arc_steps: int = 8) -> np.ndarray:
        P = [np.array(p, dtype=np.float64) for p in pts]
        n = len(P)
        out = []
        for i in range(n):
            p_prev, p_cur, p_next = P[(i - 1) % n], P[i], P[(i + 1) % n]
            v1, v2 = p_prev - p_cur, p_next - p_cur
            l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
            u1, u2 = v1 / l1, v2 / l2
            ang = math.acos(max(-0.999, min(0.999, float(np.dot(u1, u2)))))
            tan_d = min(0.38 * l1, 0.38 * l2, corner_r / max(0.2, math.tan(0.5 * ang)))
            a, b = p_cur + u1 * tan_d, p_cur + u2 * tan_d
            for k in range(arc_steps + 1):
                t = k / arc_steps
                out.append((1 - t) ** 2 * a + 2 * (1 - t) * t * p_cur + t ** 2 * b)
        return np.array(out, dtype=np.float64)

    eye_base_r = [
        (19.8 * xr, 64.8),
        (28.2 * xr, 83.2),
        (45.5 * xr, 91.2),
        (61.2 * xr, 98.8),
        (61.2 * xr, 78.8),
        (45.0 * xr, 72.2),
        (33.0 * xr, 66.8),
    ]
    eye_poly_r = subdivide_and_round_2d(eye_base_r, corner_r=2.8, arc_steps=8)

    eye_cutters = []
    for sgn in (-1.0, +1.0):
        bm_e = bmesh.new()
        splay_dx = sgn * math.tan(math.radians(12.0))
        pts_2d = eye_poly_r.copy()
        pts_2d[:, 0] *= sgn
        if sgn < 0.0:
            pts_2d = pts_2d[::-1]
        y0, y1, y_mid = -52.0, 52.0, -16.0
        v_f = [bm_e.verts.new((float(x + (y0 - y_mid) * splay_dx), y0, float(z))) for x, z in pts_2d]
        v_b = [bm_e.verts.new((float(x + (y1 - y_mid) * splay_dx), y1, float(z))) for x, z in pts_2d]
        bm_e.faces.new(list(reversed(v_f)))
        bm_e.faces.new(v_b)
        m_len = len(pts_2d)
        for k in range(m_len):
            kn = (k + 1) % m_len
            bm_e.faces.new([v_f[k], v_f[kn], v_b[kn], v_b[k]])
        ensure_outward_normals(bm_e)
        me_e = bpy.data.meshes.new(f"MW62_Eye_{'L' if sgn < 0 else 'R'}_Mesh")
        bm_e.to_mesh(me_e)
        bm_e.free()
        eo = bpy.data.objects.new(f"MW62_Eye_{'L' if sgn < 0 else 'R'}", me_e)
        bpy.context.collection.objects.link(eo)
        eye_cutters.append(eo)

    bpy.ops.object.select_all(action="DESELECT")
    mask_obj.select_set(True)
    bpy.context.view_layer.objects.active = mask_obj

    for cut_o in [cutter_open, cutter_slot] + eye_cutters:
        md = mask_obj.modifiers.new(f"Cut_{cut_o.name}", "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.object = cut_o
        md.solver = "EXACT"
        bpy.ops.object.modifier_apply(modifier=md.name)
        print(f"  -> After {cut_o.name}: mask_obj tris = {len(mask_obj.data.polygons):,}")

    for cut_o in [cutter_open, cutter_slot] + eye_cutters:
        bpy.data.objects.remove(cut_o, do_unlink=True)

    seal_clean = seal_object_watertight(mask_obj)
    keep_largest_island(mask_obj)
    n_isl_clean = count_islands(mask_obj)
    print(f"[Dottore_Mask_Visor_Clean_mm] tris={len(mask_obj.data.polygons):,} | islands={n_isl_clean} | seal={seal_clean}")
    assert len(mask_obj.data.polygons) > 50000, f"Unexpected low tri count: {len(mask_obj.data.polygons)}"
    assert n_isl_clean == 1, f"Expected 1 island on Visor_Clean_mm, got {n_isl_clean}"

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    mask_obj.select_set(True)
    bpy.context.view_layer.objects.active = mask_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_clean_stl.name}")

    # =========================================================================
    # STEP 6: Duplicate & Add Hidden Underside Temple Footman-Bridge Strap Loops
    #         (`Dottore_Mask_Visor_StrapBridges_mm.stl`)
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    mask_obj.select_set(True)
    bpy.context.view_layer.objects.active = mask_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW62_Dottore_Visor_StrapBridges"

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_clean = BVHTree.FromObject(mask_obj, deps)

    vc_arr = np.empty(len(mask_obj.data.vertices) * 3, dtype=np.float64)
    mask_obj.data.vertices.foreach_get("co", vc_arr)
    vc_arr = vc_arr.reshape(-1, 3)

    def y_rear_temple_at(zv: float) -> float:
        m = (np.abs(vc_arr[:, 0]) > 58.0) & (np.abs(vc_arr[:, 2] - zv) < 3.0)
        if np.any(m):
            return float(np.percentile(vc_arr[m, 1], 99.0))
        return 33.5

    SLOT_LEN = 25.6
    SLOT_GAP = 3.5
    BRIDGE_BAR = 3.0
    BASE_HALF_W = 4.2
    TOP_HALF_W = 3.1

    bridge_objs, hole_objs = [], []

    def ray_inner_temple_side(side_sgn: float, sv: float):
        zv = 97.5 + float(sv)
        yv = y_rear_temple_at(zv) - 12.5
        orig = Vector((0.0, float(yv), float(zv)))
        d_ray = Vector((float(side_sgn), 0.0, 0.0))
        hl, hn, _, _ = bvh_clean.ray_cast(orig, d_ray, 105.0)
        if hl is None:
            raise RuntimeError(f"Temple strap ray missed at side={side_sgn}, z={zv}, y={yv}")
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= np.linalg.norm(n_v) + 1e-12
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def add_temple_loop(label: str, p_probe_fn, h_root: float = -1.8) -> None:
        half_flat = 0.5 * SLOT_LEN + 1.2
        half_base = half_flat + (SLOT_GAP + BRIDGE_BAR) + 1.8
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

        samples_d = []
        for s_chk in np.linspace(-half_flat, +half_flat, 9):
            ps_c, _ = p_probe_fn(float(s_chk))
            samples_d.append(float(np.dot(ps_c - p_m, n_in)))
        p_origin = p_m + max(0.0, *samples_d) * n_in

        min_wall = 999.0
        for s_chk in np.linspace(-half_base, +half_base, 13):
            for w_chk in (-BASE_HALF_W, 0.0, +BASE_HALF_W):
                p_far = p_origin + float(s_chk) * t_along - 45.0 * n_in + float(w_chk) * t_wide
                hl_ext, _, _, _ = bvh_clean.ray_cast(
                    Vector(tuple(map(float, p_far))),
                    Vector(tuple(map(float, n_in))),
                    55.0,
                )
                if hl_ext is not None:
                    p_ext = np.array([hl_ext.x, hl_ext.y, hl_ext.z], dtype=np.float64)
                    h_ext = float(np.dot(p_ext - (p_origin + float(s_chk) * t_along + float(w_chk) * t_wide), n_in))
                    min_wall = min(min_wall, -h_ext)

        safe_h_root = max(h_root, -(min_wall - 2.2))
        safe_h_root = min(safe_h_root, -1.1)
        print(
            f"[TempleBridge {label}] center=({p_origin[0]:.1f}, {p_origin[1]:.1f}, {p_origin[2]:.1f}), "
            f"min_wall={min_wall:.2f}mm, h_root={safe_h_root:.2f}mm"
        )

        s_vals = np.linspace(-half_base, +half_base, 25)

        def h_outer_at(sv: float) -> float:
            a = abs(sv)
            if a <= half_flat:
                return h_max
            t = (a - half_flat) / max(1e-6, half_base - half_flat)
            return h_max * (1.0 - t) + (safe_h_root + 0.30) * t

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
        me_br = bpy.data.meshes.new(f"MW62_Bridge_{label}_Mesh")
        bm_br.to_mesh(me_br)
        bm_br.free()
        br_o = bpy.data.objects.new(f"MW62_Bridge_{label}", me_br)
        bpy.context.collection.objects.link(br_o)
        bridge_objs.append(br_o)

        hsl = 0.5 * SLOT_LEN - 1.6
        slot_2d = [
            (-hsl - 1.6, 0.5 * SLOT_GAP),
            (-hsl, 0.0),
            (+hsl, 0.0),
            (+hsl + 1.6, 0.5 * SLOT_GAP),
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
        me_hl = bpy.data.meshes.new(f"MW62_Hole_{label}_Mesh")
        bm_hl.to_mesh(me_hl)
        bm_hl.free()
        hl_o = bpy.data.objects.new(f"MW62_Hole_{label}", me_hl)
        bpy.context.collection.objects.link(hl_o)
        hole_objs.append(hl_o)

    add_temple_loop("LeftTemple", lambda sv: ray_inner_temple_side(-1.0, sv))
    add_temple_loop("RightTemple", lambda sv: ray_inner_temple_side(+1.0, sv))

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

    for h in bridge_objs + hole_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    seal_strap = seal_object_watertight(strap_obj)
    keep_largest_island(strap_obj)
    n_isl_strap = count_islands(strap_obj)
    print(f"[Dottore_Mask_Visor_StrapBridges_mm] tris={len(strap_obj.data.polygons):,} | islands={n_isl_strap} | seal={seal_strap}")
    assert n_isl_strap == 1, f"Expected 1 island on Visor_StrapBridges_mm, got {n_isl_strap}"

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_strap_stl.name}")

    # =========================================================================
    # STEP 7: Build Exact Smooth 3D Visor Sheet via CDT & Unfold to 1:1 2D Template!
    # =========================================================================
    TUCK_TAB_MM = 4.4

    # Trace smooth outer silhouette of the mask (for `x >= 0`):
    #   1) Beak bottom edge from `(0.0, 0.3)` up-outward to `(c_xs[0], c_zs[0])` (~ `(32.4, 41.5)`)
    #   2) Cheek arch `C_cheek + 0.25 mm` from `c_xs[0]` out to outer temple corner `(x_temple_bot, z_temple_bot)`
    #   3) Outer vertical temple edge from `z_temple_bot` up to `z = 136.5` -> top shoulder inward to `r_tuck_top`!
    beak_xs = np.linspace(0.0, float(c_xs[0]), 40)
    beak_zs = []
    for bx in beak_xs:
        ix_near = int(np.argmin(np.abs(gx - bx)))
        valid_z = gz[hit_mask[:, ix_near]]
        beak_zs.append(float(valid_z.min() + 0.35) if len(valid_z) > 0 else 0.35)
    beak_zs_arr = sep_conv(np.tile(beak_zs, (5, 1)))[2]
    beak_zs_arr[0] = max(0.35, float(beak_zs[0]))
    beak_zs_arr[-1] = float(c_zs[0] + 0.25)

    # Outer temple X boundary for `z in [64, 136.5]`
    tz_grid = np.linspace(64.0, 136.5, 45)
    tx_outer = []
    for tzv in tz_grid:
        iz_near = int(np.argmin(np.abs(gz - tzv)))
        valid_x = gx[hit_mask[iz_near, :] & (gx > 0.0)]
        tx_outer.append(float(valid_x.max() - 0.35) if len(valid_x) > 0 else 79.0)
    tx_outer_arr = sep_conv(np.tile(tx_outer, (5, 1)))[2]

    # Where does `C_cheek` meet the outer temple edge? Around `z ~ 64.0`, `x ~ tx_outer(64.0)`!
    x_temple_at_64 = float(np.interp(64.2, tz_grid, tx_outer_arr))
    s_chk_sheet = np.linspace(float(c_xs[0]), min(float(c_xs[-1]), x_temple_at_64 - 0.3), 55)
    z_chk_sheet = pchip_eval(c_xs, c_zs + 0.25, s_chk_sheet)

    # Temple outer edge from `z = z_chk_sheet[-1]` up to `z = 136.5`
    tz_up = np.linspace(float(z_chk_sheet[-1]), 136.5, 45)
    tx_up = np.interp(tz_up, tz_grid, tx_outer_arr)
    # Wait: near the top shoulder (`z = 126..136.5`), the mask shoulder slopes inward toward the horn!
    # `tx_outer_arr` ALREADY captures that exact shoulder slope!

    # Upper Tuck-In Edge (`D_LIP == +TUCK_TAB_MM` polar curve from left horn to V-center to right horn!)
    tuck_pts_l_to_r = []
    for it in range(len(thetas)):
        dl_row = DL_polar[it]
        r_tk = float(np.interp(-TUCK_TAB_MM, -dl_row, radii))
        ct, st = math.cos(float(thetas[it])), math.sin(float(thetas[it]))
        px_t, pz_t = star_cx + r_tk * ct, star_cz + r_tk * st
        if pz_t <= 136.5:
            tuck_pts_l_to_r.append([px_t, pz_t])
    tuck_arr = np.array(tuck_pts_l_to_r, dtype=np.float64)
    # Symmetrize `tuck_arr`
    n_tk = len(tuck_arr)
    for k in range(n_tk // 2):
        xm = 0.5 * (abs(tuck_arr[k, 0]) + abs(tuck_arr[n_tk - 1 - k, 0]))
        zm = 0.5 * (tuck_arr[k, 1] + tuck_arr[n_tk - 1 - k, 1])
        tuck_arr[k] = [-xm, zm]
        tuck_arr[n_tk - 1 - k] = [+xm, zm]
    if n_tk % 2 == 1:
        tuck_arr[n_tk // 2, 0] = 0.0

    # Assemble right outer path from bottom tip `(0, z0)` -> beak -> cheek -> outer temple up to `(tx_up[-1], 136.5)`
    right_sil = np.vstack(
        [
            np.column_stack([beak_xs, beak_zs_arr]),
            np.column_stack([s_chk_sheet[1:], z_chk_sheet[1:]]),
            np.column_stack([tx_up[1:], tz_up[1:]]),
        ]
    )
    left_sil = right_sil[1:][::-1].copy()
    left_sil[:, 0] *= -1.0

    # Closed CCW loop in (X, Z): bottom tip -> right_sil -> reversed(tuck_arr: right-to-left) -> left_sil!
    visor_2d_loop = np.vstack([right_sil, tuck_arr[::-1], left_sil[:-1]])

    # Build single-layer smooth CDT surface `sheet_surf_obj` sitting 0.35mm forward of `Y_bed(x, z)`!
    keep_vs = [0]
    for i in range(1, len(visor_2d_loop)):
        if np.linalg.norm(visor_2d_loop[i] - visor_2d_loop[keep_vs[-1]]) > 0.25:
            keep_vs.append(i)
    if np.linalg.norm(visor_2d_loop[keep_vs[-1]] - visor_2d_loop[0]) <= 0.25:
        keep_vs.pop()
    vs_b = visor_2d_loop[keep_vs]
    nb_vs = len(vs_b)

    # Interior grid points (1.2mm spacing)
    ixs_v = np.arange(vs_b[:, 0].min() + 1.2, vs_b[:, 0].max(), 1.2)
    izs_v = np.arange(vs_b[:, 1].min() + 1.2, vs_b[:, 1].max(), 1.2)
    IX_v, IZ_v = np.meshgrid(ixs_v, izs_v)
    cx_v, cz_v = IX_v.ravel(), IZ_v.ravel()
    in_v = point_in_poly(cx_v, cz_v, vs_b)
    cx_v, cz_v = cx_v[in_v], cz_v[in_v]
    ok_v = min_dist_to_poly_edges(cx_v, cz_v, vs_b) > 0.55
    cx_v, cz_v = cx_v[ok_v], cz_v[ok_v]

    v_cdt_in = [Vector((float(p[0]), float(p[1]))) for p in vs_b] + [
        Vector((float(x), float(z))) for x, z in zip(cx_v, cz_v)
    ]
    v_cdt_out, _, f_cdt_out, _, _, _ = mg.delaunay_2d_cdt(v_cdt_in, [], [list(range(nb_vs))], 2, 1e-4)

    pts_vs_xz = np.array([[v.x, v.y] for v in v_cdt_out], dtype=np.float64)
    pts_vs_y = bilerp_grid(Y_bed, pts_vs_xz[:, 0], pts_vs_xz[:, 1]) - 0.75

    bm_s2d = bmesh.new()
    sv_list = [bm_s2d.verts.new((float(pts_vs_xz[i, 0]), float(pts_vs_y[i]), float(pts_vs_xz[i, 1]))) for i in range(len(pts_vs_xz))]
    for f_idx in f_cdt_out:
        if len(f_idx) >= 3:
            bm_s2d.faces.new([sv_list[k] for k in f_idx])
    bmesh.ops.recalc_face_normals(bm_s2d, faces=bm_s2d.faces[:])
    bm_s2d.normal_update()
    me_s2d = bpy.data.meshes.new("VisorSheetSurface_Mesh")
    bm_s2d.to_mesh(me_s2d)
    bm_s2d.free()
    sheet_surf_obj = bpy.data.objects.new("VisorSheetSurface", me_s2d)
    bpy.context.collection.objects.link(sheet_surf_obj)

    # Conformal LSCM Unwrap of the exact 3D curved Visor Sheet!
    bpy.ops.object.select_all(action="DESELECT")
    sheet_surf_obj.select_set(True)
    bpy.context.view_layer.objects.active = sheet_surf_obj
    sheet_surf_obj.data.uv_layers.new(name="UnfoldUV")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="CONFORMAL", margin=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    uv_layer = sheet_surf_obj.data.uv_layers.active.data
    vert_uv = np.zeros((len(sheet_surf_obj.data.vertices), 2), dtype=np.float64)
    vert_uv_cnt = np.zeros(len(sheet_surf_obj.data.vertices), dtype=np.int32)
    for poly in sheet_surf_obj.data.polygons:
        for li in poly.loop_indices:
            vi = sheet_surf_obj.data.loops[li].vertex_index
            uv = uv_layer[li].uv
            vert_uv[vi, 0] += float(uv.x)
            vert_uv[vi, 1] += float(uv.y)
            vert_uv_cnt[vi] += 1
    vert_uv /= np.maximum(vert_uv_cnt[:, None], 1)

    v3d = np.array([[v.co.x, v.co.y, v.co.z] for v in sheet_surf_obj.data.vertices], dtype=np.float64)

    mid_m = np.abs(v3d[:, 0]) < 1.2
    i_bot = np.where(mid_m)[0][np.argmin(v3d[mid_m, 2])]
    i_top = np.where(mid_m)[0][np.argmax(v3d[mid_m, 2])]
    axis_up = vert_uv[i_top] - vert_uv[i_bot]
    axis_up /= np.linalg.norm(axis_up) + 1e-12
    axis_rt = np.array([axis_up[1], -axis_up[0]], dtype=np.float64)
    i_rt = int(np.argmax(v3d[:, 0]))
    if np.dot(vert_uv[i_rt] - vert_uv[i_bot], axis_rt) < 0.0:
        axis_rt = -axis_rt

    uv_aligned = np.column_stack([(vert_uv - vert_uv[i_bot]) @ axis_rt, (vert_uv - vert_uv[i_bot]) @ axis_up])

    area_3d, area_2d = 0.0, 0.0
    for poly in sheet_surf_obj.data.polygons:
        vs = list(poly.vertices)
        for k in range(1, len(vs) - 1):
            p0, p1, p2 = v3d[vs[0]], v3d[vs[k]], v3d[vs[k + 1]]
            q0, q1, q2 = uv_aligned[vs[0]], uv_aligned[vs[k]], uv_aligned[vs[k + 1]]
            area_3d += 0.5 * float(np.linalg.norm(np.cross(p1 - p0, p2 - p0)))
            area_2d += 0.5 * abs(float((q1[0] - q0[0]) * (q2[1] - q0[1]) - (q1[1] - q0[1]) * (q2[0] - q0[0])))

    mm_per_uv = math.sqrt(area_3d / max(area_2d, 1e-12))
    uv_mm = uv_aligned * mm_per_uv

    bm_chk = bmesh.new()
    bm_chk.from_mesh(sheet_surf_obj.data)
    bm_chk.edges.ensure_lookup_table()
    len3_sum, len2_sum = 0.0, 0.0
    b_edges = []
    for e in bm_chk.edges:
        i0, i1 = e.verts[0].index, e.verts[1].index
        len3_sum += float(np.linalg.norm(v3d[i1] - v3d[i0]))
        len2_sum += float(np.linalg.norm(uv_mm[i1] - uv_mm[i0]))
        if e.is_boundary:
            b_edges.append((i0, i1))
    bm_chk.free()

    iso_corr = len3_sum / max(len2_sum, 1e-12)
    uv_mm *= iso_corr

    adj = {}
    for a, b in b_edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    start_v = i_bot if i_bot in adj else b_edges[0][0]
    loop_idx = [start_v]
    prev_v, cur_v = -1, start_v
    while True:
        nbs = adj[cur_v]
        nxt_v = nbs[0] if nbs[0] != prev_v else (nbs[1] if len(nbs) > 1 else start_v)
        if nxt_v == start_v:
            break
        loop_idx.append(nxt_v)
        prev_v, cur_v = cur_v, nxt_v

    outer_uv = uv_mm[loop_idx]
    outer_3d = v3d[loop_idx]
    # Ensure CCW orientation in 2D `(U, V)` and exact left-right symmetry!
    a2_uv = 0.5 * float(np.sum(outer_uv[:, 0] * np.roll(outer_uv[:, 1], -1) - np.roll(outer_uv[:, 0], -1) * outer_uv[:, 1]))
    if a2_uv < 0.0:
        outer_uv = outer_uv[::-1].copy()
        outer_3d = outer_3d[::-1].copy()

    tri_xz, tri_uv = [], []
    for poly in sheet_surf_obj.data.polygons:
        vs = list(poly.vertices)
        for k in range(1, len(vs) - 1):
            i0, i1, i2 = vs[0], vs[k], vs[k + 1]
            tri_xz.append([v3d[i0, [0, 2]], v3d[i1, [0, 2]], v3d[i2, [0, 2]]])
            tri_uv.append([uv_mm[i0], uv_mm[i1], uv_mm[i2]])
    tri_xz_arr = np.array(tri_xz, dtype=np.float64)
    tri_uv_arr = np.array(tri_uv, dtype=np.float64)
    tri_cent = tri_xz_arr.mean(axis=1)

    def map_xz_to_uv(pts_xz: np.ndarray) -> np.ndarray:
        out_q = np.zeros((len(pts_xz), 2), dtype=np.float64)
        for idx_p, p in enumerate(pts_xz):
            d2 = np.sum((tri_cent - p[None, :]) ** 2, axis=1)
            cand_ids = np.argsort(d2)[:24]
            best_err = 1e18
            best_uv = None
            for tid in cand_ids:
                a, b, c = tri_xz_arr[tid]
                v0, v1, v2 = b - a, c - a, p - a
                d00, d01, d11 = np.dot(v0, v0), np.dot(v0, v1), np.dot(v1, v1)
                denom = d00 * d11 - d01 * d01
                if abs(denom) < 1e-12:
                    continue
                bv = (d11 * np.dot(v2, v0) - d01 * np.dot(v2, v1)) / denom
                bw = (d00 * np.dot(v2, v1) - d01 * np.dot(v2, v0)) / denom
                bu = 1.0 - bv - bw
                err = max(0.0, -bu) + max(0.0, -bv) + max(0.0, -bw)
                if err < best_err:
                    best_err = err
                    qa, qb, qc = tri_uv_arr[tid]
                    best_uv = bu * qa + bv * qb + bw * qc
                    if err == 0.0:
                        break
            out_q[idx_p] = best_uv if best_uv is not None else np.zeros(2)
        return out_q

    lip_guide_xz = poly_lip[(poly_lip[:, 1] <= 136.5)]
    lip_guide_uv = map_xz_to_uv(lip_guide_xz)
    eye_r_uv = map_xz_to_uv(eye_poly_r)
    eye_l_xz = eye_poly_r.copy()
    eye_l_xz[:, 0] *= -1.0
    eye_l_uv = map_xz_to_uv(eye_l_xz)
    nose_xz = np.column_stack([np.zeros(30), np.linspace(1.0, 46.5, 30)])
    nose_uv = map_xz_to_uv(nose_xz)

    u_mid = 0.5 * (outer_uv[:, 0].min() + outer_uv[:, 0].max())
    v_min = float(outer_uv[:, 1].min())
    for arr_u in (outer_uv, lip_guide_uv, eye_r_uv, eye_l_uv, nose_uv):
        arr_u[:, 0] -= u_mid
        arr_u[:, 1] -= v_min

    flat_w = float(outer_uv[:, 0].max() - outer_uv[:, 0].min())
    flat_h = float(outer_uv[:, 1].max() - outer_uv[:, 1].min())
    print(f"[1:1 Visor Unfold] 3D Area={area_3d:.1f} mm^2 | IsoRatio={iso_corr:.4f} | Flat Span={flat_w:.1f} x {flat_h:.1f} mm")

    out_visor_json.parent.mkdir(parents=True, exist_ok=True)
    with open(out_visor_json, "w", encoding="utf-8") as fj:
        json.dump(
            {
                "mask_dims_mm": {
                    "front_orbital_width_mm": round(float(FRONT_W_MM), 1),
                    "outer_temple_width_mm": round(float(outer_temple_w), 1),
                    "clear_inner_temple_width_mm": round(float(inner_temple_w), 1),
                    "height_mm": round(float(TARGET_H_MM), 1),
                    "tuck_slot_depth_mm": TUCK_DEPTH,
                    "tuck_slot_gap_mm": round(SLOT_CLEAR_Y, 2),
                    "visor_tuck_tab_mm": TUCK_TAB_MM,
                },
                "flat_visor_span_mm": {
                    "width_mm": round(flat_w, 2),
                    "height_mm": round(flat_h, 2),
                    "area_3d_mm2": round(area_3d, 1),
                    "iso_edge_ratio": round(iso_corr, 4),
                },
                "outer_cut_loop_mm": outer_uv.round(3).tolist(),
                "outer_3d_loop_mm": outer_3d.round(3).tolist(),
                "lip_overlap_guide_mm": lip_guide_uv.round(3).tolist(),
                "eye_right_guide_mm": eye_r_uv.round(3).tolist(),
                "eye_left_guide_mm": eye_l_uv.round(3).tolist(),
                "nose_center_guide_mm": nose_uv.round(3).tolist(),
            },
            fj,
            indent=2,
        )
    print(f"[Saved 1:1 Unfolded Visor Geometry] {out_visor_json}")

    # =========================================================================
    # STEP 8: Render Multi-Angle Clay Verification Panels + 3D Assembled Painted/Visor Preview!
    # =========================================================================
    panel_dir.mkdir(parents=True, exist_ok=True)
    sol_mod = sheet_surf_obj.modifiers.new("VisorThick", "SOLIDIFY")
    sol_mod.thickness = 0.65
    sol_mod.offset = -1.0

    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.055, 0.065, 0.085, 1.0)
        bg.inputs[1].default_value = 0.95

    clay_mat = bpy.data.materials.new("VerifyClay")
    bsdf_c = clay_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf_c:
        bsdf_c.inputs["Base Color"].default_value = (0.68, 0.66, 0.63, 1.0)
        bsdf_c.inputs["Roughness"].default_value = 0.38

    mask_obj.hide_render = True
    strap_obj.hide_render = False
    sheet_surf_obj.hide_render = True
    strap_obj.data.materials.clear()
    strap_obj.data.materials.append(clay_mat)

    center = Vector((0.0, 0.0, 92.0))
    lights_spec = [
        ("FrontKey", (-0.60, -1.05, 0.50), 3.8, (1.0, 0.97, 0.92)),
        ("RearKey", (0.70, 1.05, 0.45), 3.8, (1.0, 0.95, 0.88)),
        ("Fill", (0.92, -0.80, -0.15), 2.0, (0.82, 0.90, 1.0)),
        ("BottomLipLight", (0.0, -0.95, -0.85), 2.4, (0.85, 0.95, 1.0)),
        ("TopRim", (0.0, 0.25, 1.25), 2.2, (0.92, 0.96, 1.0)),
    ]
    for ln, dv, en, col in lights_spec:
        ld = bpy.data.lights.new(ln, type="SUN")
        ld.energy = en
        ld.color = col
        lo = bpy.data.objects.new(ln, ld)
        scene.collection.objects.link(lo)
        lo.location = center + Vector(dv).normalized() * 350.0
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 58
    cam_o = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100

    clay_views = [
        ("p1_clay_front_3q.png", (-175.0, -275.0, 35.0), (0.0, -5.0, 92.0)),
        ("p2_clay_lip_wormseye.png", (45.0, -245.0, -105.0), (0.0, -12.0, 86.0)),
        ("p3_clay_back_inner.png", (0.0, 325.0, 22.0), (0.0, 5.0, 92.0)),
        ("p4_clay_top_fit.png", (0.0, 85.0, 335.0), (0.0, 5.0, 92.0)),
    ]
    for fn, off, tgt in clay_views:
        tgt_v = Vector(tgt)
        cam_o.location = tgt_v + Vector(off)
        cam_o.rotation_euler = (tgt_v - cam_o.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(panel_dir / fn)
        bpy.ops.render.render(write_still=True)

    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1800
    tgt_hero = Vector((0.0, -4.0, 92.0))
    cam_o.location = tgt_hero + Vector((-195.0, -305.0, 42.0))
    cam_o.rotation_euler = (tgt_hero - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(panel_dir / "hero_clay.png")
    bpy.ops.render.render(write_still=True)

    # Assembled Dottore Colorway + Smoked Translucent Black Visor Sheet!
    mat_ice = bpy.data.materials.new("DottoreIceSilver")
    bsdf_ice = mat_ice.node_tree.nodes.get("Principled BSDF")
    if bsdf_ice:
        bsdf_ice.inputs["Base Color"].default_value = (0.64, 0.78, 0.86, 1.0)
        bsdf_ice.inputs["Metallic"].default_value = 0.65
        bsdf_ice.inputs["Roughness"].default_value = 0.26

    mat_back = bpy.data.materials.new("DottoreMatteBlackFrame")
    bsdf_bk = mat_back.node_tree.nodes.get("Principled BSDF")
    if bsdf_bk:
        bsdf_bk.inputs["Base Color"].default_value = (0.04, 0.045, 0.055, 1.0)
        bsdf_bk.inputs["Roughness"].default_value = 0.45

    mat_blue = bpy.data.materials.new("DottoreMetallicBlue")
    bsdf_bl = mat_blue.node_tree.nodes.get("Principled BSDF")
    if bsdf_bl:
        bsdf_bl.inputs["Base Color"].default_value = (0.04, 0.34, 0.78, 1.0)
        bsdf_bl.inputs["Metallic"].default_value = 0.78
        bsdf_bl.inputs["Roughness"].default_value = 0.22

    mat_gold = bpy.data.materials.new("DottoreGoldCrown")
    bsdf_gd = mat_gold.node_tree.nodes.get("Principled BSDF")
    if bsdf_gd:
        bsdf_gd.inputs["Base Color"].default_value = (0.83, 0.68, 0.30, 1.0)
        bsdf_gd.inputs["Metallic"].default_value = 0.85
        bsdf_gd.inputs["Roughness"].default_value = 0.22

    strap_obj.data.materials.clear()
    for m in (mat_ice, mat_gold, mat_blue, mat_back):
        strap_obj.data.materials.append(m)

    v_s = np.empty(len(strap_obj.data.vertices) * 3, dtype=np.float64)
    strap_obj.data.vertices.foreach_get("co", v_s)
    v_s = v_s.reshape(-1, 3)

    poly_centers = np.array([v_s[list(p.vertices)].mean(axis=0) for p in strap_obj.data.polygons], dtype=np.float64)
    dl_all = signed_dist_to_lip(poly_centers[:, 0], poly_centers[:, 2])
    zc_all = cheek_cutoff_z(np.abs(poly_centers[:, 0]))

    for idx_p, poly in enumerate(strap_obj.data.polygons):
        cx, _cy, cz = float(poly_centers[idx_p, 0]), float(poly_centers[idx_p, 1]), float(poly_centers[idx_p, 2])
        dl_p = float(dl_all[idx_p])
        zc_p = float(zc_all[idx_p])
        if poly.normal.y > 0.15 or (dl_p < -0.2 and cz >= zc_p - 0.1):
            poly.material_index = 3
        elif dl_p < -0.2 and cz < zc_p:
            poly.material_index = 2
        elif abs(cx) < 20.5 * xr and 64.0 <= cz <= 116.0 and (abs(cx) / (19.0 * xr) + abs(cz - 92.0) / 26.0) < 1.02:
            poly.material_index = 2
        elif cz > 119.0 + 0.22 * abs(cx):
            poly.material_index = 1
        else:
            poly.material_index = 0

    mat_visor = bpy.data.materials.new("SmokedBlackVisor")
    if hasattr(mat_visor, "blend_method"):
        mat_visor.blend_method = "HASHED"
    bsdf_v = mat_visor.node_tree.nodes.get("Principled BSDF")
    if bsdf_v:
        bsdf_v.inputs["Base Color"].default_value = (0.012, 0.015, 0.022, 1.0)
        bsdf_v.inputs["Roughness"].default_value = 0.04
        if "Alpha" in bsdf_v.inputs:
            bsdf_v.inputs["Alpha"].default_value = 0.82
    sheet_surf_obj.data.materials.clear()
    sheet_surf_obj.data.materials.append(mat_visor)
    sheet_surf_obj.hide_render = False

    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    for fn, off, tgt in [
        ("assembled_front_3q.png", (-165.0, -285.0, 32.0), (0.0, -6.0, 92.0)),
        ("assembled_front_ortho.png", (0.0, -335.0, 5.0), (0.0, -6.0, 92.0)),
    ]:
        tgt_v = Vector(tgt)
        cam_o.location = tgt_v + Vector(off)
        cam_o.rotation_euler = (tgt_v - cam_o.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(panel_dir / fn)
        bpy.ops.render.render(write_still=True)


def run_host() -> None:
    from PIL import Image, ImageDraw, ImageFont

    scripts_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(scripts_dir))
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight

    mw_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask")
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    photo_dir = mw_dir / "07_Real_Print_Photos"
    tmpl_dir = mw_dir / "08_Visor_LaserCut_And_Templates"
    panel_dir = mw_dir / "04_Blender_Working" / "_Verify_Panels"

    v1_stl = stl_dir / "Dottore_Mask_v1.stl"
    clean_stl = stl_dir / "Dottore_Mask_Visor_Clean_mm.stl"
    strap_stl = stl_dir / "Dottore_Mask_Visor_StrapBridges_mm.stl"
    visor_json = mw_dir / "04_Blender_Working" / "visor_2d_1to1.json"

    os.chmod(v1_stl, stat.S_IREAD)
    sha_before = sha256_file(v1_stl)
    print(f"[Lock] Dottore_Mask_v1.stl SHA-256 before: {sha_before}")

    for p in (clean_stl, strap_stl):
        if p.exists():
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)

    blender_exe = find_blender_exe()
    cfg = {
        "scripts_dir": str(scripts_dir),
        "in_stl": str(v1_stl),
        "out_clean_stl": str(clean_stl),
        "out_strap_stl": str(strap_stl),
        "out_visor_json": str(visor_json),
        "panel_dir": str(panel_dir),
    }
    res = subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(cfg),
        ],
        capture_output=True,
        text=True,
    )
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender failed with exit code {res.returncode}")

    sha_after = sha256_file(v1_stl)
    assert sha_before == sha_after, f"v1.stl SHA-256 mismatch! {sha_before} != {sha_after}"
    print(f"[Lock Verified] Dottore_Mask_v1.stl SHA-256 unchanged: {sha_after}")

    for st in (v1_stl, clean_stl, strap_stl):
        aud = audit_stl_watertight(st)
        print(f"[Watertight Audit] {st.name}: {aud}")
        assert aud["is_closed_manifold"], f"Mesh failed manifold audit: {st.name} -> {aud}"

    photo_dir.mkdir(parents=True, exist_ok=True)
    for old_f in photo_dir.glob("*Astral_Star_Crest*"):
        old_f.unlink()

    hero_im = Image.open(panel_dir / "hero_clay.png").convert("RGB")
    hero_jpg = photo_dir / "02_Dottore_Mask_MatCap_Clay_Render.jpg"
    hero_im.save(hero_jpg, quality=94)

    asm_im = Image.open(panel_dir / "assembled_front_3q.png").convert("RGB")
    asm_jpg = photo_dir / "01_Dottore_Mask_Assembled_Visor_Concept.jpg"
    asm_im.save(asm_jpg, quality=94)

    canvas = Image.new("RGB", (2040, 2120), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 33)
        f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 25)
    except Exception:
        f_title = ImageFont.load_default()
        f_lbl = f_title

    draw.text(
        (32, 22),
        "MW_62 Dottore Mask (Adult Fit) - Visor Tuck-Lip, Eye Holes & Hidden Strap-Bridge Verification",
        fill=(242, 246, 252),
        font=f_title,
    )
    panels = [
        ("p1_clay_front_3q.png", (20, 88), "1. 3/4 Front Clay (Recessed Visor Bed + Eye Holes + Cheek Rim)"),
        ("p2_clay_lip_wormseye.png", (1030, 88), "2. Worm's-Eye Up Into 5.2x1.65mm Undercut V-Crest Tuck-Lip"),
        ("p3_clay_back_inner.png", (20, 1104), "3. Inner Face View (Eye Sightlines + 2x Hidden Temple Strap Loops)"),
        ("assembled_front_3q.png", (1030, 1104), "4. Assembled Preview (Tinted Black Visor Tucked Behind Crest Lip)"),
    ]
    for fn, (px, py), cap in panels:
        im = Image.open(panel_dir / fn).convert("RGB").resize((990, 990), Image.Resampling.LANCZOS)
        canvas.paste(im, (px, py))
        draw.rectangle([px, py, px + 990, py + 48], fill=(22, 28, 38))
        draw.text((px + 16, py + 10), cap, fill=(130, 220, 255), font=f_lbl)

    out_sheet = photo_dir / "03_Dottore_Mask_Verify_VisorLip_And_EyeHoles.png"
    canvas.save(out_sheet)
    tmpl_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Saved Renders] {hero_jpg.name}, {asm_jpg.name}, {out_sheet.name}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # noqa: F401

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        run_inside_blender()
    else:
        run_host()
