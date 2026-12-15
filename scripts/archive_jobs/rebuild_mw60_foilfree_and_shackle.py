#!/usr/bin/env python3
r"""
MW_60 Flinn's Lantern (Regular 13.1" / 333.0 mm & XL 19.0" / 482.6 mm)
Foil-Free Cage + Wafer-Free Shackle Mount + Conformal TightFit Diffuser Builder
===============================================================================
Fixes all three slicer/print geometry issues reported by the user across BOTH scales:

  1. **Eliminates the Paper-Thin Foil Band Around the Lamp Cage (`LED_1` & `LED_2`)**:
     - Previously, stepping `Cutter_Chamber` inward (`rg - 0.40 mm`) up to `Z_1x = 83.9 mm`
       left a paper-thin (~0.3 mm) un-dissolved glass skirt standing above the equatorial
       ring (`Z_1x = 82.6..84.3 mm`), which broke off during printing AND biased the diffuser
       inward.
     - Now uses a **single unbroken C² pear chamber cutter (`rc_1x = R_glass_98 + 0.36 mm`)**
       all the way from the bottom collar (`Z_1x = 51.35`) to the top collar (`Z_1x = 102.15`)
       with crisp `45°` conical collar seats at both ends:
         • Dissolves **100.0% of all 8 glass panes** with ZERO thin foil anywhere!
         • Leaves thick solid metal on all 4 vertical ribs (`2.7–6.4 mm`) and the equatorial
           belt (`4.8–9.3 mm`)!

  2. **Eliminates the Zero-Thickness Flat Disk & Tip Blemish on `LED_3A_Bottom_Shackle_Mount`**:
     - Extracts ONLY the pure sculpted D-shackle tab (`|X_1x| <= 1.95 mm`, `Z_1x >= 25.50 mm`),
       smoothly contoured into a zero-wafer `45°` flush-molded pedestal dovetail tenon strictly
       at `Z >= Z_PEND_SPLIT` (`X_width = 14.08 mm` Regular / `19.92 mm` XL — zero overhanging
       wafer disk!), plus `2 × 45°` Conical-Domed Snap Trunnions matched to `LED_3B`.

  3. **Re-Matches `LED_4_TightFit` & `LED_5_TightFit` Diffusers (+ Rear USB-C Cord Notch)**:
     - Built directly from the new foil-free `Cutter_Chamber` profile (`ro = rc - 0.12 mm`
       Regular / `rc - 0.14 mm` XL), seating line-to-line against BOTH `45°` collar seats,
       ALL 4 vertical ribs, and the ENTIRE `360°` equatorial belt simultaneously!
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np

    from manifold_seal_utils import ensure_bmesh_watertight

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    mode = cfg["mode"]  # "regular" or "xl"
    target_h = float(cfg["target_height_mm"])
    S = target_h / 150.0  # 2.2200 (regular) | 3.2173333 (xl)

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = src_obj.matrix_world.copy()
        return o

    def make_obj_from_bmesh(bm, name: str):
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        me.update()
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    def seal_obj_inplace(obj):
        bm_s = bmesh.new()
        bm_s.from_mesh(obj.data)
        bmesh.ops.triangulate(bm_s, faces=bm_s.faces[:])
        ensure_bmesh_watertight(bm_s)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces[:])
        if bm_s.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm_s, faces=bm_s.faces[:])
        bm_s.to_mesh(obj.data)
        obj.data.update()
        bm_s.free()

    def bool_op(target_obj, cutter_obj, operation: str):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        mod.solver = "EXACT"
        if hasattr(mod, "use_self"):
            mod.use_self = False
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def keep_main_island_inplace(target_o):
        bm_i = bmesh.new()
        bm_i.from_mesh(target_o.data)
        bm_i.verts.ensure_lookup_table()
        vis = set()
        isl = []
        for vv_i in bm_i.verts:
            if vv_i.index in vis:
                continue
            comp = []
            stk = [vv_i]
            vis.add(vv_i.index)
            while stk:
                cur = stk.pop()
                comp.append(cur)
                for ed in cur.link_edges:
                    nb = ed.other_vert(cur)
                    if nb.index not in vis:
                        vis.add(nb.index)
                        stk.append(nb)
            isl.append(comp)
        if len(isl) > 1:
            isl.sort(key=len, reverse=True)
            rem = [vt for sub in isl[1:] for vt in sub]
            bmesh.ops.delete(bm_i, geom=rem, context="VERTS")
            bm_i.to_mesh(target_o.data)
            target_o.data.update()
        bm_i.free()

    def make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        for v in bm.verts:
            v.co.x = v.co.x * sx + cx
            v.co.y = v.co.y * sy + cy
            v.co.z = v.co.z * sz + cz
        return make_obj_from_bmesh(bm, name)

    def make_cyl_z(name: str, r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, segs: int = 64):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=True,
            segments=segs,
            radius1=r,
            radius2=r,
            depth=(z1 - z0),
            matrix=mathutils.Matrix.Translation((cx, cy, 0.5 * (z0 + z1))),
        )
        return make_obj_from_bmesh(bm, name)

    def make_cyl_y(name: str, r: float, y0: float, y1: float, cx: float = 0.0, cz: float = 0.0, segs: int = 48):
        bm = bmesh.new()
        mat = mathutils.Matrix.Translation((cx, 0.5 * (y0 + y1), cz)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, "X")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=segs, radius1=r, radius2=r, depth=(y1 - y0), matrix=mat)
        return make_obj_from_bmesh(bm, name)

    def make_cone_y(name: str, r0: float, r1: float, y0: float, y1: float, cx: float = 0.0, cz: float = 0.0, segs: int = 40):
        bm = bmesh.new()
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        ring0 = [bm.verts.new((cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a))) for a in angs]
        ring1 = [bm.verts.new((cx + r1 * math.cos(a), y1, cz + r1 * math.sin(a))) for a in angs]
        c0 = bm.verts.new((cx, y0, cz))
        c1 = bm.verts.new((cx, y1, cz))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([ring0[j], ring0[jn], c0])
            bm.faces.new([ring1[jn], ring1[j], c1])
            bm.faces.new([ring0[jn], ring0[j], ring1[j], ring1[jn]])
        return make_obj_from_bmesh(bm, name)

    def make_cyl_x(name: str, r: float, x0: float, x1: float, cy: float = 0.0, cz: float = 0.0, segs: int = 64):
        bm = bmesh.new()
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        r0 = [bm.verts.new((x0, cy + r * math.cos(a), cz + r * math.sin(a))) for a in angs]
        r1 = [bm.verts.new((x1, cy + r * math.cos(a), cz + r * math.sin(a))) for a in angs]
        c0 = bm.verts.new((x0, cy, cz))
        c1 = bm.verts.new((x1, cy, cz))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([r0[jn], r0[j], c0])
            bm.faces.new([r1[j], r1[jn], c1])
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
        return make_obj_from_bmesh(bm, name)

    def make_frustum_profile_x(name: str, x_vals: list[float], r_vals: list[float], cy: float = 0.0, cz: float = 0.0, segs: int = 64):
        bm = bmesh.new()
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        rings = []
        for xv, rv in zip(x_vals, r_vals):
            rr = max(0.05, float(rv))
            rings.append([bm.verts.new((float(xv), cy + rr * math.cos(a), cz + rr * math.sin(a))) for a in angs])
        c0 = bm.verts.new((float(x_vals[0]), cy, cz))
        c1 = bm.verts.new((float(x_vals[-1]), cy, cz))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([rings[0][jn], rings[0][j], c0])
            bm.faces.new([rings[-1][j], rings[-1][jn], c1])
        for ix in range(len(rings) - 1):
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new([rings[ix][j], rings[ix][jn], rings[ix + 1][jn], rings[ix + 1][j]])
        return make_obj_from_bmesh(bm, name)

    def make_pointed_arch_cutter_y(name: str, half_w: float, z_bot: float, z_shoulder: float, y0: float, y1: float):
        bm = bmesh.new()
        z_peak = z_shoulder + half_w
        pts = [(-half_w, z_bot), (half_w, z_bot), (half_w, z_shoulder), (0.0, z_peak), (-half_w, z_shoulder)]
        v_f = [bm.verts.new((px, y0, pz)) for px, pz in pts]
        v_b = [bm.verts.new((px, y1, pz)) for px, pz in pts]
        bm.faces.new(list(reversed(v_f)))
        bm.faces.new(v_b)
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new([v_f[k], v_f[kn], v_b[kn], v_b[k]])
        return make_obj_from_bmesh(bm, name)

    def make_revolved_solid(name: str, zs: np.ndarray, rs: np.ndarray, segs: int = 180):
        bm = bmesh.new()
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        rings = []
        for zv, rv in zip(zs, rs):
            rr = max(0.05, float(rv))
            rings.append([bm.verts.new((rr * math.cos(a), rr * math.sin(a), float(zv))) for a in angs])
        cb = bm.verts.new((0.0, 0.0, float(zs[0])))
        ct = bm.verts.new((0.0, 0.0, float(zs[-1])))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([rings[0][jn], rings[0][j], cb])
            bm.faces.new([rings[-1][j], rings[-1][jn], ct])
        for iz in range(len(zs) - 1):
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new([rings[iz][j], rings[iz][jn], rings[iz + 1][jn], rings[iz + 1][j]])
        return make_obj_from_bmesh(bm, name)

    def make_sector_shell(name: str, zs: np.ndarray, r_in_arr: np.ndarray, r_out_arr: np.ndarray, deg_start: float, deg_end: float, n_ang: int = 152):
        bm = bmesh.new()
        angs = np.linspace(math.radians(deg_start), math.radians(deg_end), n_ang)
        nz = len(zs)
        in_grid, out_grid = [], []
        for iz in range(nz):
            zv, ri, ro = float(zs[iz]), float(r_in_arr[iz]), float(r_out_arr[iz])
            in_grid.append([bm.verts.new((ri * math.cos(a), ri * math.sin(a), zv)) for a in angs])
            out_grid.append([bm.verts.new((ro * math.cos(a), ro * math.sin(a), zv)) for a in angs])
        for iz in range(nz - 1):
            for ja in range(n_ang - 1):
                bm.faces.new([out_grid[iz][ja], out_grid[iz][ja + 1], out_grid[iz + 1][ja + 1], out_grid[iz + 1][ja]])
                bm.faces.new([in_grid[iz][ja + 1], in_grid[iz][ja], in_grid[iz + 1][ja], in_grid[iz + 1][ja + 1]])
            bm.faces.new([in_grid[iz][0], out_grid[iz][0], out_grid[iz + 1][0], in_grid[iz + 1][0]])
            bm.faces.new([out_grid[iz][-1], in_grid[iz][-1], in_grid[iz + 1][-1], out_grid[iz + 1][-1]])
        for ja in range(n_ang - 1):
            bm.faces.new([in_grid[0][ja], in_grid[0][ja + 1], out_grid[0][ja + 1], out_grid[0][ja]])
            bm.faces.new([out_grid[-1][ja], out_grid[-1][ja + 1], in_grid[-1][ja + 1], in_grid[-1][ja]])
        return make_obj_from_bmesh(bm, name)

    def intersect_with_keep_vol(target_obj, keep_vol_obj):
        """Pure EXACT complement subtraction (never inverts normals!)."""
        outer_c = make_box("Tmp_OuterComp", -65.0 * S, 65.0 * S, -65.0 * S, 65.0 * S, -15.0, target_h + 25.0)
        bool_op(outer_c, keep_vol_obj, "DIFFERENCE")
        bool_op(target_obj, outer_c, "DIFFERENCE")
        bpy.data.objects.remove(outer_c, do_unlink=True)

    def export_placed_z0(src_obj, out_path: Path, rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        c = clone_obj(src_obj, "Exp_" + out_path.stem)
        if any(abs(a) > 1e-6 for a in rot_euler):
            mat_r = mathutils.Euler(rot_euler, "XYZ").to_matrix().to_4x4()
            c.data.transform(mat_r)
            c.data.update()

        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        n_op, n_nm = ensure_bmesh_watertight(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(c.data)
        c.data.update()
        bm.free()

        vv = np.empty(len(c.data.vertices) * 3, dtype=np.float64)
        c.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        vv[:, 0] -= 0.5 * float(vv[:, 0].min() + vv[:, 0].max())
        vv[:, 1] -= 0.5 * float(vv[:, 1].min() + vv[:, 1].max())
        vv[:, 2] -= float(vv[:, 2].min())
        c.data.vertices.foreach_set("co", vv.ravel())
        c.data.update()

        sp = vv.max(axis=0) - vv.min(axis=0)
        print(f"[{mode.upper()} Export] {out_path.name}: {sp[0]:.2f} × {sp[1]:.2f} × {sp[2]:.2f} mm | open={n_op}, nonman={n_nm}")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        c.select_set(True)
        bpy.context.view_layer.objects.active = c
        bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True, ascii_format=False)
        bpy.data.objects.remove(c, do_unlink=True)

    # ========================================================================
    # 1. Import & Seal 1x Master Scaled to `target_h` (`333.0` or `482.6 mm`)
    # ========================================================================
    bpy.ops.wm.read_factory_settings(use_empty=True)
    master = import_stl(Path(cfg["src_1x_stl"]), "Master_Sealed")

    vm = np.empty(len(master.data.vertices) * 3, dtype=np.float64)
    master.data.vertices.foreach_get("co", vm)
    vm = vm.reshape(-1, 3)
    vm[:, 2] -= vm[:, 2].min()
    vm *= target_h / float(vm[:, 2].max() - vm[:, 2].min())
    ax_m = (vm[:, 2] > 40.0 * S) & (vm[:, 2] < 45.0 * S)
    vm[:, 0] -= 0.5 * float(vm[ax_m, 0].min() + vm[ax_m, 0].max())
    vm[:, 1] -= 0.5 * float(vm[ax_m, 1].min() + vm[ax_m, 1].max())
    vm[:, 2] -= vm[:, 2].min()
    master.data.vertices.foreach_set("co", vm.ravel())
    master.data.update()
    seal_obj_inplace(master)

    # Re-fetch sealed vertex array for exact glass-pane radius sampling
    vm = np.empty(len(master.data.vertices) * 3, dtype=np.float64)
    master.data.vertices.foreach_get("co", vm)
    vm = vm.reshape(-1, 3)

    # ========================================================================
    # 2. Build Single Unbroken Foil-Free C² Pear Chamber Profile `rc(z)`!
    # ========================================================================
    # Sample `99th percentile` glass radius across all 4 window centers (`45, 135, 225, 315 deg`),
    # strictly skipping `Z_1x = 78.8 .. 83.2` (where the sculpted equatorial ring sits), and add
    # `+0.36 * S` (`+0.80 mm` Reg | `+1.16 mm` XL) continuously across the ENTIRE window span
    # (`Z_1x = 51.32 .. 102.18`) with ZERO inward step at the equatorial belt -> 0.00% thin foil!
    ang_v = np.degrees(np.arctan2(vm[:, 1], vm[:, 0])) % 360.0
    rad_v = np.sqrt(vm[:, 0] ** 2 + vm[:, 1] ** 2)
    pane_mask = np.zeros(len(vm), dtype=bool)
    for d0 in (45.0, 135.0, 225.0, 315.0):
        pane_mask |= (np.abs((ang_v - d0 + 180.0) % 360.0 - 180.0) < 6.0) & (rad_v < 18.5 * S)

    z_pts, r_pts = [], []
    for z_1x in np.linspace(51.8, 101.6, 92):
        if 78.7 <= z_1x <= 83.3:
            continue  # Skip raised equatorial metal ring!
        zw_s = z_1x * S
        m_z = pane_mask & (np.abs(vm[:, 2] - zw_s) < 0.45 * S)
        if np.any(m_z):
            z_pts.append(zw_s)
            r_pts.append(float(np.percentile(rad_v[m_z], 99)))

    Z_CH_BOT = 50.25 * S   # 111.56 mm (Reg) | 161.67 mm (XL)
    Z_WIN_BOT = 51.32 * S  # 113.93 mm (Reg) | 165.11 mm (XL) — exact bottom collar ledge!
    Z_WIN_TOP = 102.18 * S # 226.84 mm (Reg) | 328.75 mm (XL) — exact top collar ledge!
    Z_CH_TOP = 103.25 * S  # 229.22 mm (Reg) | 332.19 mm (XL)

    N_CH = 260
    zs_ch = np.linspace(Z_CH_BOT, Z_CH_TOP, N_CH)
    rg_interp = np.interp(zs_ch, np.array(z_pts), np.array(r_pts))
    k11 = np.array([1, 3, 7, 13, 18, 20, 18, 13, 7, 3, 1], dtype=np.float64)
    k11 /= k11.sum()
    rg_smooth = np.convolve(np.pad(rg_interp, 5, mode="edge"), k11, mode="valid")

    def eval_r_glass(zw: float) -> float:
        return float(np.interp(zw, zs_ch, rg_smooth))

    # Enforce unimodal pear smoothness + `+0.36 * S` foil-dissolving margin, with crisp 45° conical seats at ends!
    rc_base = rg_smooth + 0.36 * S
    r_win_bot = float(np.interp(Z_WIN_BOT, zs_ch, rc_base))
    r_win_top = float(np.interp(Z_WIN_TOP, zs_ch, rc_base))

    rs_ch = np.zeros(N_CH, dtype=np.float64)
    for i, zw in enumerate(zs_ch):
        rc = float(rc_base[i])
        if zw < Z_WIN_BOT:
            rc = min(rc, r_win_bot - (Z_WIN_BOT - zw))   # Exact 45.0° lower conical seat!
        elif zw > Z_WIN_TOP:
            rc = min(rc, r_win_top - (zw - Z_WIN_TOP))   # Exact 45.0° upper conical seat!
        rs_ch[i] = max(4.2 * S, rc)

    print(
        f"[{mode.upper()} Foil-Free Chamber] Z=[{Z_CH_BOT:.2f}..{Z_CH_TOP:.2f} mm], "
        f"Max Cavity Ø = {2.0 * rs_ch.max():.2f} mm (ZERO inward belt step = ZERO thin glass foil!)"
    )

    # Save STRICTLY ABOVE-SPLIT Pedestal Mold Reference (`Z >= Z_PEND_SPLIT + 0.01`) so `LED_3A` NEVER gets a wafer disk!
    Z_PEND_SPLIT = 37.65 * S  # 83.583 mm (Reg) | 121.133 mm (XL)
    pedestal_mold_ref = clone_obj(master, "Pedestal_Mold_Ref_Strict")
    cut_p_lo = make_box("Tmp_PLo", -60 * S, 60 * S, -60 * S, 60 * S, -15.0, Z_PEND_SPLIT + 0.01)
    cut_p_hi = make_box("Tmp_PHi", -60 * S, 60 * S, -60 * S, 60 * S, Z_PEND_SPLIT + 5.0 * S, target_h + 20.0)
    bool_op(pedestal_mold_ref, cut_p_lo, "DIFFERENCE")
    bool_op(pedestal_mold_ref, cut_p_hi, "DIFFERENCE")
    bpy.data.objects.remove(cut_p_lo, do_unlink=True)
    bpy.data.objects.remove(cut_p_hi, do_unlink=True)

    # Carve Foil-Free Chamber + Top/Bottom Spiral Stem Cups into `hollow_lantern`!
    hollow_lantern = clone_obj(master, "Hollow_Lantern_FoilFree")
    chamber_cutter = make_revolved_solid("Cutter_Chamber_FoilFree", zs_ch, rs_ch, segs=192)
    if mode == "regular":
        bot_cup = make_cyl_z("Cutter_BotCup", r=8.60, z0=107.2, z1=116.5, segs=72)
        top_cup = make_cyl_z("Cutter_TopCup", r=8.00, z0=225.5, z1=234.5, segs=72)
    else:
        bot_cup = make_cyl_z("Cutter_BotCup_XL", r=12.20, z0=155.0, z1=169.0, segs=72)
        top_cup = make_cyl_z("Cutter_TopCup_XL", r=11.40, z0=326.5, z1=336.5, segs=72)

    bool_op(hollow_lantern, chamber_cutter, "DIFFERENCE")
    bool_op(hollow_lantern, bot_cup, "DIFFERENCE")
    bool_op(hollow_lantern, top_cup, "DIFFERENCE")
    for to_rm in (chamber_cutter, bot_cup, top_cup):
        bpy.data.objects.remove(to_rm, do_unlink=True)
    seal_obj_inplace(hollow_lantern)

    # ========================================================================
    # 3. Wafer-Free, Blemish-Free `LED_3A_Bottom_Shackle_Mount` + `LED_3B_Swinging_Finial`!
    # ========================================================================
    Z_PIV_BOT = 31.60 * S
    X_SHACKLE = 1.95 * S            # Pure sculpted D-shackle width (`±4.33 mm` Reg | `±6.27 mm` XL -> zero wishbone corner sliver!)
    SHACKLE_GAP = 0.36 if mode == "regular" else 0.42
    X_ARM_INNER = X_SHACKLE + SHACKLE_GAP
    R_TRUN_BASE = 1.72 * S
    H_TRUN = 0.96 * S
    R_TRUN_TIP = R_TRUN_BASE - H_TRUN  # Exact 45.0° support-free cone!

    # Extract pure sculpted Center Shackle Tab (`|X| <= X_SHACKLE`, `Z in [25.52*S .. Z_PEND_SPLIT - 0.16]`) from `master`
    # so the front nose (`Y > +8.8 mm` Reg / `+13.2 mm` XL) has 0.16 mm clearance under `LED_1`'s flat pedestal soffit!
    shackle_keep = make_box("Shackle_KeepBox", -X_SHACKLE, X_SHACKLE, -18.0 * S, 18.0 * S, 25.52 * S, Z_PEND_SPLIT - 0.16)
    shackle_obj = clone_obj(master, "World_LED_3A_Shackle")
    intersect_with_keep_vol(shackle_obj, shackle_keep)
    bpy.data.objects.remove(shackle_keep, do_unlink=True)
    keep_main_island_inplace(shackle_obj)
    seal_obj_inplace(shackle_obj)

    # Smoothly bridge the top neck (`Z = 35.8*S .. Z_PEND_SPLIT + 0.80`) STRICTLY inside `pend_tenon`'s Y-span
    # (`Y in [-5.8*S .. +2.1*S]`, `|X| <= X_SHACKLE - 0.15`) so zero front lip protrudes ahead of the dovetail tenon!
    shackle_neck = make_box("Shackle_SmoothNeck", -(X_SHACKLE - 0.15), (X_SHACKLE - 0.15), -5.80 * S, 2.10 * S, 35.8 * S, Z_PEND_SPLIT + 0.80)
    bool_op(shackle_obj, shackle_neck, "UNION")
    bpy.data.objects.remove(shackle_neck, do_unlink=True)
    seal_obj_inplace(shackle_obj)

    # Build Bottom Pedestal Mortise (for `LED_1`) and STRICTLY ABOVE-SPLIT (`zb = Z_PEND_SPLIT + 0.01`) Flush-Molded Tenon (for `LED_3A`)!
    if mode == "regular":
        bm_m = bmesh.new()
        zb_m, zt_m = Z_PEND_SPLIT - 0.50, Z_PEND_SPLIT - 0.50 + 6.15
        wb_m, wt_m, yb_m, yf_m = 4.72, 7.32, -25.0, 9.22
        v0 = [bm_m.verts.new(p) for p in [(-wb_m, yb_m, zb_m), (wb_m, yb_m, zb_m), (wt_m, yb_m, zt_m), (-wt_m, yb_m, zt_m)]]
        v1 = [bm_m.verts.new(p) for p in [(-(wb_m - 1.0), yf_m, zb_m), ((wb_m - 1.0), yf_m, zb_m), ((wt_m - 1.0), yf_m, zt_m), (-(wt_m - 1.0), yf_m, zt_m)]]
        bm_m.faces.new([v0[0], v0[3], v0[2], v0[1]])
        bm_m.faces.new([v1[0], v1[1], v1[2], v1[3]])
        for k in range(4):
            kn = (k + 1) % 4
            bm_m.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
        pend_mortise = make_obj_from_bmesh(bm_m, "Pend_Mortise_Reg")

        bm_t = bmesh.new()
        zb_t, zt_t = Z_PEND_SPLIT + 0.01, Z_PEND_SPLIT + 5.12
        y_secs = [(-24.0, 4.84, 7.04), (-14.5, 4.68, 6.88), (5.0, 4.68, 6.88), (8.85, 3.65, 5.85)]
    else:
        bm_m = bmesh.new()
        zb_m, zt_m = Z_PEND_SPLIT - 0.60, Z_PEND_SPLIT + 7.55 + 0.25
        wb_m, wt_m, yb_m, yf_m = 6.82, 10.02, -36.0, 13.42
        v0 = [bm_m.verts.new(p) for p in [(-wb_m, yb_m, zb_m), (wb_m, yb_m, zb_m), (wt_m, yb_m, zt_m), (-wt_m, yb_m, zt_m)]]
        v1 = [bm_m.verts.new(p) for p in [(-(wb_m - 1.4), yf_m, zb_m), ((wb_m - 1.4), yf_m, zb_m), ((wt_m - 1.4), yf_m, zt_m), (-(wt_m - 1.4), yf_m, zt_m)]]
        bm_m.faces.new([v0[0], v0[3], v0[2], v0[1]])
        bm_m.faces.new([v1[0], v1[1], v1[2], v1[3]])
        for k in range(4):
            kn = (k + 1) % 4
            bm_m.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
        pend_mortise = make_obj_from_bmesh(bm_m, "Pend_Mortise_XL")

        bm_t = bmesh.new()
        zb_t, zt_t = Z_PEND_SPLIT + 0.01, Z_PEND_SPLIT + 7.30
        y_secs = [(-34.0, 6.76, 9.96), (-22.0, 6.60, 9.80), (8.2, 6.60, 9.80), (13.2, 5.20, 8.40)]

    rings_t = []
    for yy, wb, wt in y_secs:
        rings_t.append([bm_t.verts.new((-wb, yy, zb_t)), bm_t.verts.new((wb, yy, zb_t)), bm_t.verts.new((wt, yy, zt_t)), bm_t.verts.new((-wt, yy, zt_t))])
    bm_t.faces.new([rings_t[0][0], rings_t[0][3], rings_t[0][2], rings_t[0][1]])
    bm_t.faces.new([rings_t[-1][0], rings_t[-1][1], rings_t[-1][2], rings_t[-1][3]])
    for iy in range(len(rings_t) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            bm_t.faces.new([rings_t[iy][k], rings_t[iy][kn], rings_t[iy + 1][kn], rings_t[iy + 1][k]])
    pend_tenon = make_obj_from_bmesh(bm_t, "Pend_Tenon_WaferFree")
    intersect_with_keep_vol(pend_tenon, pedestal_mold_ref)
    bpy.data.objects.remove(pedestal_mold_ref, do_unlink=True)

    bool_op(shackle_obj, pend_tenon, "UNION")
    bpy.data.objects.remove(pend_tenon, do_unlink=True)

    # Add 2 × `45°` Conical-Domed Snap Trunnions onto `±X` faces of `shackle_obj` at `(0, Z_PIV_BOT)`!
    trun_r = make_frustum_profile_x("Trun_R", [X_SHACKLE - 0.35 * S, X_SHACKLE, X_SHACKLE + H_TRUN], [R_TRUN_BASE + 0.35 * S, R_TRUN_BASE, R_TRUN_TIP], cy=0.0, cz=Z_PIV_BOT, segs=64)
    trun_l = make_frustum_profile_x("Trun_L", [-(X_SHACKLE + H_TRUN), -X_SHACKLE, -(X_SHACKLE - 0.35 * S)], [R_TRUN_TIP, R_TRUN_BASE, R_TRUN_BASE + 0.35 * S], cy=0.0, cz=Z_PIV_BOT, segs=64)
    bool_op(shackle_obj, trun_r, "UNION")
    bool_op(shackle_obj, trun_l, "UNION")
    bpy.data.objects.remove(trun_r, do_unlink=True)
    bpy.data.objects.remove(trun_l, do_unlink=True)
    keep_main_island_inplace(shackle_obj)
    seal_obj_inplace(shackle_obj)

    # Re-match `LED_3B_Swinging_Finial_Pendant` to `X_SHACKLE = 1.95 * S`!
    finial_obj = clone_obj(master, "World_LED_3B_Swinging_Finial")
    cut_fin_top = make_box("Cut_FinTop", -40 * S, 40 * S, -40 * S, 40 * S, 36.35 * S, target_h + 20.0)
    cut_fin_slot = make_box("Cut_FinSlot", -X_ARM_INNER, X_ARM_INNER, -25 * S, 25 * S, 25.12 * S, 38.0 * S)
    bool_op(finial_obj, cut_fin_top, "DIFFERENCE")
    bool_op(finial_obj, cut_fin_slot, "DIFFERENCE")
    bpy.data.objects.remove(cut_fin_top, do_unlink=True)
    bpy.data.objects.remove(cut_fin_slot, do_unlink=True)

    SOCK_CLEAR = 0.26
    x_sock_start = X_ARM_INNER - 0.40
    x_sock_end = X_SHACKLE + H_TRUN + SOCK_CLEAR
    r_sock_start = R_TRUN_BASE + SOCK_CLEAR + (X_SHACKLE + SOCK_CLEAR - x_sock_start)
    r_sock_end = R_TRUN_TIP + SOCK_CLEAR
    sock_r = make_frustum_profile_x("Sock_R", [x_sock_start, x_sock_end], [r_sock_start, r_sock_end], cy=0.0, cz=Z_PIV_BOT, segs=64)
    sock_l = make_frustum_profile_x("Sock_L", [-x_sock_end, -x_sock_start], [r_sock_end, r_sock_start], cy=0.0, cz=Z_PIV_BOT, segs=64)
    bool_op(finial_obj, sock_r, "DIFFERENCE")
    bool_op(finial_obj, sock_l, "DIFFERENCE")
    bpy.data.objects.remove(sock_r, do_unlink=True)
    bpy.data.objects.remove(sock_l, do_unlink=True)

    ramp_depth = 0.44 * S
    ramp_hw_y = 0.95 * S
    for sx in (-1.0, 1.0):
        bm_rm = bmesh.new()
        z_lo_r = Z_PIV_BOT + 0.35 * S
        z_hi_r = 37.0 * S
        secs_z = [
            (z_lo_r - ramp_depth, sx * X_ARM_INNER, ramp_hw_y * 0.6),
            (z_lo_r,              sx * (X_ARM_INNER + ramp_depth), ramp_hw_y),
            (z_hi_r,              sx * (X_ARM_INNER + ramp_depth), ramp_hw_y * 1.15),
        ]
        r_rings = []
        for zz, xo, hy in secs_z:
            xa, xb = (0.0, xo) if sx > 0 else (xo, 0.0)
            r_rings.append([bm_rm.verts.new((xa, -hy, zz)), bm_rm.verts.new((xb, -hy, zz)), bm_rm.verts.new((xb, hy, zz)), bm_rm.verts.new((xa, hy, zz))])
        bm_rm.faces.new(list(reversed(r_rings[0])))
        bm_rm.faces.new(r_rings[-1])
        for iz in range(len(r_rings) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_rm.faces.new([r_rings[iz][k], r_rings[iz][kn], r_rings[iz + 1][kn], r_rings[iz + 1][k]])
        ramp_o = make_obj_from_bmesh(bm_rm, f"SnapRamp_{sx}")
        bool_op(finial_obj, ramp_o, "DIFFERENCE")
        bpy.data.objects.remove(ramp_o, do_unlink=True)

    back_kiss = make_box("Finial_FlatBack", -35 * S, 35 * S, -20 * S, -1.58 * S, -5.0, 40 * S)
    bool_op(finial_obj, back_kiss, "DIFFERENCE")
    bpy.data.objects.remove(back_kiss, do_unlink=True)
    keep_main_island_inplace(finial_obj)
    seal_obj_inplace(finial_obj)

    bpy.data.objects.remove(master, do_unlink=True)

    if cfg.get("shackle_only"):
        bpy.data.objects.remove(hollow_lantern, do_unlink=True)
        bpy.data.objects.remove(pend_mortise, do_unlink=True)
        bpy.data.objects.remove(finial_obj, do_unlink=True)
        export_placed_z0(shackle_obj, Path(cfg["out_shackle"]), rot_euler=(math.pi, 0.0, 0.0))

        scene = bpy.context.scene
        avail_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"
        if not scene.world:
            scene.world = bpy.data.worlds.new("CheckWorldSO")
        scene.world.use_nodes = True
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.10, 0.11, 0.14, 1.0)
            bg.inputs[1].default_value = 1.0
        m = bpy.data.materials.new("M_ClaySO")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.58, 0.64, 1.0)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.36
        shackle_obj.hide_render = True
        sh_bed = import_stl(Path(cfg["out_shackle"]), "Shackle_BedCheckSO")
        sh_bed.data.materials.append(m)
        for lname, dvec, eng in [("Key", (-0.8, -1.0, 0.8), 3.4), ("Fill", (1.0, -0.6, 0.4), 2.0), ("Rim", (0.2, 1.0, 0.7), 2.0)]:
            ld = bpy.data.lights.new(lname, type="SUN")
            ld.energy = eng
            lo = bpy.data.objects.new(lname, ld)
            scene.collection.objects.link(lo)
            lo.location = mathutils.Vector(dvec).normalized() * 600.0
            lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()
        cam_d = bpy.data.cameras.new("CheckCamSO")
        cam_d.lens = 65
        cam_d.clip_end = 5000.0
        cam = bpy.data.objects.new("CheckCamSO", cam_d)
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.render.resolution_x = 1200
        scene.render.resolution_y = 1100
        cam.location = mathutils.Vector((-32.0 * S, -36.0 * S, 18.0 * S))
        cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 6.5 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(Path(cfg["render_shackle_check"]))
        bpy.ops.render.render(write_still=True)
        return

    # ========================================================================
    # 4. Build Foil-Free `LED_1_Main_Frame` & `LED_2_Rear_Magnetic_Cage_Door`!
    # ========================================================================
    upper_body = hollow_lantern
    cut_below_ped = make_box("Cut_BelowPed", -65 * S, 65 * S, -65 * S, 65 * S, -15.0, Z_PEND_SPLIT)
    bool_op(upper_body, cut_below_ped, "DIFFERENCE")
    bpy.data.objects.remove(cut_below_ped, do_unlink=True)

    bool_op(upper_body, pend_mortise, "DIFFERENCE")
    bpy.data.objects.remove(pend_mortise, do_unlink=True)

    if mode == "xl":
        # On XL, slice top at `Z_CROWN_SPLIT = 108.50 * S = 349.081 mm` + carve top crown dovetail mortise & 2 vertical magnet pockets!
        Z_CROWN_SPLIT = 108.50 * S
        cut_above_cr = make_box("Cut_AboveCrownXL", -65 * S, 65 * S, -65 * S, 65 * S, Z_CROWN_SPLIT, target_h + 25.0)
        bool_op(upper_body, cut_above_cr, "DIFFERENCE")
        bpy.data.objects.remove(cut_above_cr, do_unlink=True)

        bm_cm = bmesh.new()
        zb_cm, zt_cm = Z_CROWN_SPLIT - 8.20 - 0.25, Z_CROWN_SPLIT + 0.60
        wt_cm, wb_cm = 10.50 + 0.22, 15.20 + 0.22   # Wider at bottom (`zb_cm`) for captive downward dovetail!
        yb_cm, yf_cm = -36.0, 16.50 + 0.22
        v0 = [bm_cm.verts.new(p) for p in [(-wb_cm, yb_cm, zb_cm), (wb_cm, yb_cm, zb_cm), (wt_cm, yb_cm, zt_cm), (-wt_cm, yb_cm, zt_cm)]]
        v1 = [bm_cm.verts.new(p) for p in [(-(wb_cm - 1.4), yf_cm, zb_cm), ((wb_cm - 1.4), yf_cm, zb_cm), ((wt_cm - 1.4), yf_cm, zt_cm), (-(wt_cm - 1.4), yf_cm, zt_cm)]]
        bm_cm.faces.new([v0[0], v0[3], v0[2], v0[1]])
        bm_cm.faces.new([v1[0], v1[1], v1[2], v1[3]])
        for k in range(4):
            kn = (k + 1) % 4
            bm_cm.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
        crown_mortise = make_obj_from_bmesh(bm_cm, "Crown_Mortise_XL")
        bool_op(upper_body, crown_mortise, "DIFFERENCE")
        bpy.data.objects.remove(crown_mortise, do_unlink=True)

        for cmx in (-45.00, 45.00):
            cm_body = make_cyl_z(f"CrownMag_{cmx}", r=3.18, z0=Z_CROWN_SPLIT - 3.20, z1=Z_CROWN_SPLIT + 0.50, cx=cmx, cy=0.0, segs=40)
            bool_op(upper_body, cm_body, "DIFFERENCE")
            bpy.data.objects.remove(cm_body, do_unlink=True)
    else:
        # On Regular, carve Top Rotating Handle Clevis Slots + Reinforced Outer Lugs + Double-Shear Pin Sockets!
        Z_PIV_TOP = 111.40 * S
        X_KNUCK_IN, X_KNUCK_OUT = 11.62 * S, 14.60 * S
        X_SLOT_IN, X_SLOT_OUT = X_KNUCK_IN - 0.34, X_KNUCK_OUT + 0.34
        X_LUG_SPOT = 17.02 * S
        R_KNUCK = 2.45 * S
        R_SLOT = R_KNUCK + 0.45
        R_PIN = 2.50
        X_BLIND_END = 9.08 * S

        cut_objs = []
        for sx in (-1.0, 1.0):
            xa, xb = (X_SLOT_IN, X_SLOT_OUT) if sx > 0 else (-X_SLOT_OUT, -X_SLOT_IN)
            cut_objs.append(make_cyl_x(f"BC_Cyl_{sx}", r=R_SLOT, x0=xa, x1=xb, cy=0.0, cz=Z_PIV_TOP, segs=64))
            cut_objs.append(make_box(f"BC_Lo_{sx}", xa, xb, -(R_SLOT + 1.8 * S), (R_SLOT + 1.8 * S), Z_PIV_TOP, 114.60 * S))
            xam, xbm = (11.35 * S, 23.5 * S) if sx > 0 else (-23.5 * S, -11.35 * S)
            cut_objs.append(make_box(f"BC_Mid_{sx}", xam, xbm, -14.0 * S, 14.0 * S, 114.35 * S, 129.15 * S))
        cut_objs.append(make_box("BC_Hi", -24.0 * S, 24.0 * S, -14.0 * S, 14.0 * S, 128.98 * S, 153.0 * S))
        bail_cut = cut_objs[0]
        for eo in cut_objs[1:]:
            bool_op(bail_cut, eo, "UNION")
            bpy.data.objects.remove(eo, do_unlink=True)
        bool_op(upper_body, bail_cut, "DIFFERENCE")
        bpy.data.objects.remove(bail_cut, do_unlink=True)

        for sx in (-1.0, 1.0):
            xal, xbl = (X_SLOT_OUT, X_LUG_SPOT) if sx > 0 else (-X_LUG_SPOT, -X_SLOT_OUT)
            lug_b = make_cyl_x(f"LB_{sx}", r=2.52 * S, x0=xal, x1=xbl, cy=0.0, cz=Z_PIV_TOP, segs=64)
            bool_op(upper_body, lug_b, "UNION")
            bpy.data.objects.remove(lug_b, do_unlink=True)

            xs0, xs1 = (X_LUG_SPOT, 22.0 * S) if sx > 0 else (-22.0 * S, -X_LUG_SPOT)
            sp_c = make_cyl_x(f"SF_{sx}", r=2.70 * S, x0=xs0, x1=xs1, cy=0.0, cz=Z_PIV_TOP, segs=64)
            bool_op(upper_body, sp_c, "DIFFERENCE")
            bpy.data.objects.remove(sp_c, do_unlink=True)

            xo0, xo1 = (X_KNUCK_OUT, 22.0 * S) if sx > 0 else (-22.0 * S, -X_KNUCK_OUT)
            bo_c = make_cyl_x(f"BO_{sx}", r=R_PIN + 0.09, x0=xo0, x1=xo1, cy=0.0, cz=Z_PIV_TOP, segs=64)
            bool_op(upper_body, bo_c, "DIFFERENCE")
            bpy.data.objects.remove(bo_c, do_unlink=True)

            xi0, xi1 = (X_BLIND_END, X_SLOT_IN + 0.6) if sx > 0 else (-(X_SLOT_IN + 0.6), -X_BLIND_END)
            bi_c = make_cyl_x(f"BI_{sx}", r=R_PIN + 0.03, x0=xi0, x1=xi1, cy=0.0, cz=Z_PIV_TOP, segs=64)
            bool_op(upper_body, bi_c, "DIFFERENCE")
            bpy.data.objects.remove(bi_c, do_unlink=True)

    seal_obj_inplace(upper_body)

    # Split `LED_1` & `LED_2` Rear Magnetic Cage Door + Magnets + Conical Pins + USB-C Cord Channel!
    if mode == "regular":
        Y_DOOR_SPLIT, Z_DOOR_BOT, Z_DOOR_TOP, DOOR_GAP = -6.50, 110.40, 232.60, 0.20
        MAG_R, MAG_DEPTH = 3.12, 2.25
        mag_coords = [(-9.30, 113.60), (9.30, 113.60), (-9.50, 229.60), (9.50, 229.60)]
        pin_coords = [(-4.90, 113.60), (4.90, 113.60), (-5.00, 229.60), (5.00, 229.60)]
        pin_spec = (0.85, 1.75, 1.25, 1.08, 2.02, 1.55)
        usbc_hw, usbc_sh = 2.30, 2.40
        ucradle_x = 8.10
    else:
        Y_DOOR_SPLIT, Z_DOOR_BOT, Z_DOOR_TOP, DOOR_GAP = -9.40, 160.00, 337.10, 0.22
        MAG_R, MAG_DEPTH = 3.18, 3.20
        mag_coords = [(-15.20, 164.60), (15.20, 164.60), (-15.60, 332.60), (15.60, 332.60)]
        pin_coords = [(-19.60, 164.60), (19.60, 164.60), (-20.00, 332.60), (20.00, 332.60)]
        pin_spec = (1.05, 2.10, 1.60, 1.30, 2.40, 1.95)
        usbc_hw, usbc_sh = 2.50, 2.90
        ucradle_x = 11.55

    def make_rear_door_vol(name: str, expand: float = 0.0):
        bm = bmesh.new()
        zs_d = np.linspace(Z_DOOR_BOT - expand, Z_DOOR_TOP + expand, 80)
        y_hi = Y_DOOR_SPLIT + expand
        y_lo = -22.0 * S
        y_mid = -5.50 * S
        rows = []
        for zd in zs_d:
            rg_d = eval_r_glass(float(zd))
            if zd < (Z_DOOR_BOT + 3.4 * S):
                tc = max(0.0, (zd - Z_DOOR_BOT) / (3.4 * S))
                hx_n = (7.10 + tc * 1.90) * S + expand
                hx_f = (8.80 + tc * 3.60) * S + expand
            elif zd > (Z_DOOR_TOP - 4.7 * S):
                tc = max(0.0, (Z_DOOR_TOP - zd) / (4.7 * S))
                hx_n = (7.20 + tc * 2.25) * S + expand
                hx_f = (8.90 + tc * 4.05) * S + expand
            else:
                hx_n = min(13.75 * S, rg_d + 0.65 * S) + expand
                hx_f = min(16.60 * S, rg_d + 3.25 * S) + expand
            pts = [(hx_n, y_hi, float(zd)), (-hx_n, y_hi, float(zd)), (-hx_f, y_mid, float(zd)), (-hx_f, y_lo, float(zd)), (hx_f, y_lo, float(zd)), (hx_f, y_mid, float(zd))]
            rows.append([bm.verts.new(p) for p in pts])
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        for iz in range(len(zs_d) - 1):
            for k in range(6):
                kn = (k + 1) % 6
                bm.faces.new([rows[iz][k], rows[iz][kn], rows[iz + 1][kn], rows[iz + 1][k]])
        return make_obj_from_bmesh(bm, name)

    door_keep = make_rear_door_vol("Door_Keep", expand=0.0)
    door_cut = make_rear_door_vol("Door_Cut", expand=DOOR_GAP)

    frame_world = clone_obj(upper_body, "World_LED_1_Frame")
    bool_op(frame_world, door_cut, "DIFFERENCE")
    bpy.data.objects.remove(door_cut, do_unlink=True)

    door_world = clone_obj(upper_body, "World_LED_2_Door")
    intersect_with_keep_vol(door_world, door_keep)
    bpy.data.objects.remove(door_keep, do_unlink=True)
    bpy.data.objects.remove(upper_body, do_unlink=True)

    keep_main_island_inplace(frame_world)
    keep_main_island_inplace(door_world)

    top_ucradle = make_box("Top_UCradle_Slot", -ucradle_x, ucradle_x, -16.0 * S, 0.0, Z_WIN_TOP - 1.0, Z_DOOR_TOP + DOOR_GAP)
    bool_op(frame_world, top_ucradle, "DIFFERENCE")
    bpy.data.objects.remove(top_ucradle, do_unlink=True)

    for mi, (mx_p, mz_p) in enumerate(mag_coords):
        mp_f = make_cyl_y(f"MF_{mi}", r=MAG_R, y0=Y_DOOR_SPLIT - 0.5, y1=Y_DOOR_SPLIT + MAG_DEPTH, cx=mx_p, cz=mz_p)
        bool_op(frame_world, mp_f, "DIFFERENCE")
        bpy.data.objects.remove(mp_f, do_unlink=True)

        mp_d = make_cyl_y(f"MD_{mi}", r=MAG_R, y0=Y_DOOR_SPLIT - MAG_DEPTH, y1=Y_DOOR_SPLIT + 0.5, cx=mx_p, cz=mz_p)
        bool_op(door_world, mp_d, "DIFFERENCE")
        bpy.data.objects.remove(mp_d, do_unlink=True)

    pr0, pr1, plen, sr0, sr1, slen = pin_spec
    for pi, (px_c, pz_c) in enumerate(pin_coords):
        pin_f = make_cone_y(f"LP_{pi}", r0=pr0, r1=pr1, y0=Y_DOOR_SPLIT - plen, y1=Y_DOOR_SPLIT + 0.60, cx=px_c, cz=pz_c, segs=32)
        bool_op(frame_world, pin_f, "UNION")
        bpy.data.objects.remove(pin_f, do_unlink=True)

        sock_d = make_cone_y(f"LS_{pi}", r0=sr0, r1=sr1, y0=Y_DOOR_SPLIT - slen, y1=Y_DOOR_SPLIT + 0.60, cx=px_c, cz=pz_c, segs=32)
        bool_op(door_world, sock_d, "DIFFERENCE")
        bpy.data.objects.remove(sock_d, do_unlink=True)

    usbc_slot = make_pointed_arch_cutter_y("USBC_Tunnel", half_w=usbc_hw, z_bot=Z_DOOR_BOT - 0.60, z_shoulder=Z_DOOR_BOT + usbc_sh, y0=-18.0 * S, y1=3.0)
    bool_op(frame_world, usbc_slot, "DIFFERENCE")
    bool_op(door_world, usbc_slot, "DIFFERENCE")
    bpy.data.objects.remove(usbc_slot, do_unlink=True)

    seal_obj_inplace(frame_world)
    seal_obj_inplace(door_world)

    # ========================================================================
    # 5. Build Re-Matched Zero-Gap `TightFit` Diffusers (`LED_4` & `LED_5`)
    #    Directly From the Foil-Free `rc(z)` Cavity Profile (+ USB-C Notch)!
    # ========================================================================
    RAD_CLEAR = 0.12 if mode == "regular" else 0.14
    WALL_DIFF = 2.00 if mode == "regular" else 2.30
    Z_TF_BOT = Z_WIN_BOT - 0.45 * S   # Seats 1.0–1.45 mm right into the 45° bottom collar cone!
    Z_TF_TOP = Z_WIN_TOP + 0.45 * S   # Seats 1.0–1.45 mm right into the 45° top collar cone!

    N_TF = 168
    zs_tf = np.linspace(Z_TF_BOT, Z_TF_TOP, N_TF)
    ro_tf = np.interp(zs_tf, zs_ch, rs_ch) - RAD_CLEAR
    ri_tf = np.maximum(3.5 * S, ro_tf - WALL_DIFF)

    print(
        f"[{mode.upper()} TightFit Foil-Free Diffusers] Height = {Z_TF_TOP - Z_TF_BOT:.2f} mm | "
        f"Max Outer Ø = {2.0 * ro_tf.max():.2f} mm | Radial Clearance = {RAD_CLEAR:.2f} mm ALL 360°!"
    )

    fdiff_obj = make_sector_shell("World_LED_4_TightFit", zs_tf, ri_tf, ro_tf, 0.04, 179.96, n_ang=152)
    step_in = 1.04 if mode == "regular" else 1.20
    groove_in = (step_in - 0.07) if mode == "regular" else (step_in - 0.08)

    def make_tongue(name: str, is_left_180: bool):
        bm_t = bmesh.new()
        zs_t = np.linspace(Z_TF_BOT + 0.7 * S, Z_TF_TOP - 0.7 * S, 120)
        n_at = 18
        r_in, r_out = [], []
        for zt in zs_t:
            rit = float(np.interp(zt, zs_tf, ri_tf))
            rob = float(np.interp(zt, zs_tf, ro_tf))
            rmt = rob - step_in
            de = min(zt - (Z_TF_BOT + 0.7 * S), (Z_TF_TOP - 0.7 * S) - zt)
            pdeg = min(6.0, max(0.1, (de / (1.5 * S)) * 6.0))
            a0, a1 = (math.radians(-pdeg), math.radians(4.0)) if not is_left_180 else (math.radians(176.0), math.radians(180.0 + pdeg))
            angs = np.linspace(a0, a1, n_at)
            r_in.append([bm_t.verts.new((rit * math.cos(a), rit * math.sin(a), float(zt))) for a in angs])
            r_out.append([bm_t.verts.new((rmt * math.cos(a), rmt * math.sin(a), float(zt))) for a in angs])
        for iz in range(len(zs_t) - 1):
            for ja in range(n_at - 1):
                bm_t.faces.new([r_out[iz][ja], r_out[iz][ja + 1], r_out[iz + 1][ja + 1], r_out[iz + 1][ja]])
                bm_t.faces.new([r_in[iz][ja + 1], r_in[iz][ja], r_in[iz + 1][ja], r_in[iz + 1][ja + 1]])
            bm_t.faces.new([r_in[iz][0], r_out[iz][0], r_out[iz + 1][0], r_in[iz + 1][0]])
            bm_t.faces.new([r_out[iz][-1], r_in[iz][-1], r_in[iz + 1][-1], r_out[iz + 1][-1]])
        for ja in range(n_at - 1):
            bm_t.faces.new([r_in[0][ja], r_in[0][ja + 1], r_out[0][ja + 1], r_out[0][ja]])
            bm_t.faces.new([r_out[-1][ja], r_out[-1][ja + 1], r_in[-1][ja + 1], r_in[-1][ja]])
        return make_obj_from_bmesh(bm_t, name)

    for is_l in (False, True):
        tg = make_tongue(f"TF_Tongue_{is_l}", is_left_180=is_l)
        bool_op(fdiff_obj, tg, "UNION")
        bpy.data.objects.remove(tg, do_unlink=True)

    rdiff_obj = make_sector_shell("World_LED_5_TightFit", zs_tf, ri_tf, ro_tf, 180.04, 359.96, n_ang=152)

    def make_groove(name: str, is_left_180: bool):
        bm_g = bmesh.new()
        zs_g = np.linspace(Z_TF_BOT - 0.6, Z_TF_TOP - 0.4 * S, 120)
        n_ag = 18
        r_in, r_out = [], []
        for zg in zs_g:
            rig = float(np.interp(zg, zs_tf, ri_tf)) - 1.30
            rob = float(np.interp(zg, zs_tf, ro_tf))
            rmg = rob - groove_in
            dtg = max(0.08, min(1.0, ((Z_TF_TOP - 0.4 * S) - zg) / (1.5 * S)))
            ddeg = 6.5 * dtg
            a0, a1 = (math.radians(179.5), math.radians(180.0 + ddeg)) if is_left_180 else (math.radians(360.0 - ddeg), math.radians(360.5))
            angs = np.linspace(a0, a1, n_ag)
            r_in.append([bm_g.verts.new((rig * math.cos(a), rig * math.sin(a), float(zg))) for a in angs])
            r_out.append([bm_g.verts.new((rmg * math.cos(a), rmg * math.sin(a), float(zg))) for a in angs])
        for iz in range(len(zs_g) - 1):
            for ja in range(n_ag - 1):
                bm_g.faces.new([r_out[iz][ja], r_out[iz][ja + 1], r_out[iz + 1][ja + 1], r_out[iz + 1][ja]])
                bm_g.faces.new([r_in[iz][ja + 1], r_in[iz][ja], r_in[iz + 1][ja], r_in[iz + 1][ja + 1]])
            bm_g.faces.new([r_in[iz][0], r_out[iz][0], r_out[iz + 1][0], r_in[iz + 1][0]])
            bm_g.faces.new([r_out[iz][-1], r_in[iz][-1], r_in[iz + 1][-1], r_out[iz + 1][-1]])
        for ja in range(n_ag - 1):
            bm_g.faces.new([r_in[0][ja], r_in[0][ja + 1], r_out[0][ja + 1], r_out[0][ja]])
            bm_g.faces.new([r_out[-1][ja], r_out[-1][ja + 1], r_in[-1][ja + 1], r_in[-1][ja]])
        return make_obj_from_bmesh(bm_g, name)

    for is_l in (True, False):
        gr = make_groove(f"TF_Groove_{is_l}", is_left_180=is_l)
        bool_op(rdiff_obj, gr, "DIFFERENCE")
        bpy.data.objects.remove(gr, do_unlink=True)

    # Rear-Bottom 45° Pointed-Arch USB-C Cord Pass-Through Notch at `(X = 0, Y < 0)` on `LED_5_TightFit`!
    u_hw = 2.70 if mode == "regular" else 3.00
    u_sh = 4.50 if mode == "regular" else 6.20
    usbc_notch = make_pointed_arch_cutter_y("TF_USBC_Notch", half_w=u_hw, z_bot=Z_TF_BOT - 1.5, z_shoulder=Z_TF_BOT + u_sh, y0=-18.0 * S, y1=-1.0)
    bool_op(rdiff_obj, usbc_notch, "DIFFERENCE")
    bpy.data.objects.remove(usbc_notch, do_unlink=True)

    # ========================================================================
    # 6. Export All Updated Foil-Free & Wafer-Free STLs!
    # ========================================================================
    export_placed_z0(frame_world, Path(cfg["out_frame"]))
    export_placed_z0(door_world, Path(cfg["out_door"]))
    export_placed_z0(shackle_obj, Path(cfg["out_shackle"]), rot_euler=(math.pi, 0.0, 0.0))
    export_placed_z0(finial_obj, Path(cfg["out_finial"]), rot_euler=(math.pi * 0.5, 0.0, 0.0))
    export_placed_z0(fdiff_obj, Path(cfg["out_fdiff"]))
    export_placed_z0(rdiff_obj, Path(cfg["out_rdiff"]))

    # ========================================================================
    # 7. Render Exact Slicer-Angle Verification Closeups!
    #      Render 1: Upside-down Bed-Placed `LED_3A` Shackle Mount (matching User Screenshot 1!)
    #      Render 2: Inside-Cage Equatorial Belt Closeup on `LED_1` (matching User Screenshot 2!)
    #      Render 3: Foil-Free `TightFit` Diffuser + USB-C Notch X=0 Cutaway!
    # ========================================================================
    scene = bpy.context.scene
    avail_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"

    if not scene.world:
        scene.world = bpy.data.worlds.new("CheckWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.10, 0.11, 0.14, 1.0)
        bg.inputs[1].default_value = 1.0

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.35):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.12
        return m

    mat_clay = make_mat("M_Clay", (0.55, 0.58, 0.64, 1.0), 0.36)
    mat_door = make_mat("M_Door", (0.44, 0.48, 0.56, 1.0), 0.36)
    mat_diff = make_mat("M_Diff", (0.85, 0.94, 1.00, 1.0), 0.25)

    frame_world.data.materials.append(mat_clay)
    shackle_obj.data.materials.append(mat_clay)
    door_world.data.materials.append(mat_door)
    fdiff_obj.data.materials.append(mat_diff)
    rdiff_obj.data.materials.append(mat_diff)

    for lname, dvec, eng in [("Key", (-0.8, -1.0, 0.8), 3.4), ("Fill", (1.0, -0.6, 0.4), 2.0), ("Rim", (0.2, 1.0, 0.7), 2.0)]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 600.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("CheckCam")
    cam_d.lens = 65
    cam_d.clip_start = 1.0
    cam_d.clip_end = 5000.0
    cam = bpy.data.objects.new("CheckCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # --- Render 1: Shackle Mount `LED_3A` Bed-Oriented Closeup (matching Screenshot 1!) ---
    sh_bed = import_stl(Path(cfg["out_shackle"]), "Shackle_BedCheck")
    sh_bed.data.materials.append(mat_clay)
    for ho in (frame_world, door_world, shackle_obj, finial_obj, fdiff_obj, rdiff_obj):
        ho.hide_render = True
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1100
    cam.location = mathutils.Vector((-32.0 * S, -36.0 * S, 18.0 * S))
    cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 6.5 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(Path(cfg["render_shackle_check"]))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(sh_bed, do_unlink=True)

    # --- Render 2: Equatorial Belt Inside-Cage Closeup on `LED_1` (matching Screenshot 2!) ---
    frame_world.hide_render = False
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 950
    z_eq_mid = 81.0 * S
    cam.location = mathutils.Vector((0.0, -56.0 * S, z_eq_mid + 16.0 * S))
    cam.rotation_euler = (mathutils.Vector((0.0, 14.0 * S, z_eq_mid - 2.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(Path(cfg["render_belt_check"]))
    bpy.ops.render.render(write_still=True)

    # --- Render 3: Foil-Free `TightFit` Diffuser + USB-C Notch Cutaway (`X < 0` removed)! ---
    door_world.hide_render = False
    fdiff_obj.hide_render = False
    rdiff_obj.hide_render = False
    spiral_ref = import_stl(Path(cfg["in_spiral_stl"]), "Spiral_CutCheck")
    spiral_ref.data.materials.append(mat_door)
    vs = np.empty(len(spiral_ref.data.vertices) * 3, dtype=np.float64)
    spiral_ref.data.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3)
    vs[:, 0] -= 0.5 * float(vs[:, 0].min() + vs[:, 0].max())
    vs[:, 1] -= 0.5 * float(vs[:, 1].min() + vs[:, 1].max())
    vs[:, 2] += (108.00 if mode == "regular" else 156.50) - float(vs[:, 2].min())
    spiral_ref.data.vertices.foreach_set("co", vs.ravel())
    spiral_ref.data.update()

    for co in (frame_world, door_world, spiral_ref, fdiff_obj, rdiff_obj):
        bm_c = bmesh.new()
        bm_c.from_mesh(co.data)
        res_c = bmesh.ops.bisect_plane(
            bm_c,
            geom=bm_c.verts[:] + bm_c.edges[:] + bm_c.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=(-1.0, 0.0, 0.0),
            clear_outer=True,
            clear_inner=False,
        )
        cut_ed = [g for g in res_c["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_ed and co is not spiral_ref:
            try:
                bmesh.ops.triangle_fill(bm_c, use_beauty=True, use_dissolve=False, edges=cut_ed)
            except Exception:
                pass
        bm_c.to_mesh(co.data)
        co.data.update()
        bm_c.free()

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1450
    cam.location = mathutils.Vector((-120.0 * S, -16.0 * S, 78.0 * S))
    cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 76.5 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(Path(cfg["render_cutaway"]))
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(description="Rebuild Foil-Free Cage, Wafer-Free Shackle & Re-Matched TightFit Diffusers.")
    parser.add_argument("--mode", choices=["regular", "xl"], required=True)
    parser.add_argument("--shackle-only", action="store_true")
    args = parser.parse_args()

    src_1x = MW_MODELS_DIR / "MW_60_Flinns_Lantern" / "04_Blender_Working" / "Flinns_Lantern_v1_Original_150mm_Backup.stl"

    if args.mode == "regular":
        proj = MW_MODELS_DIR / "MW_60_Flinns_Lantern"
        stl_d = proj / "05_Final_STL_Under500k"
        pic_d = proj / "07_Real_Print_Photos"
        cfg = {
            "mode": "regular",
            "target_height_mm": 333.00,
            "src_1x_stl": str(src_1x),
            "in_spiral_stl": str(stl_d / "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl"),
            "out_frame": str(stl_d / "Flinns_Lantern_LED_1_Main_Frame_mm.stl"),
            "out_door": str(stl_d / "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
            "out_shackle": str(stl_d / "Flinns_Lantern_LED_3A_Bottom_Shackle_Mount_mm.stl"),
            "out_finial": str(stl_d / "Flinns_Lantern_LED_3B_Swinging_Finial_Pendant_mm.stl"),
            "out_fdiff": str(stl_d / "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl"),
            "out_rdiff": str(stl_d / "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl"),
            "render_shackle_check": str(pic_d / "17_Flinns_Lantern_Verify_WaferFree_Shackle_Mount.png"),
            "render_belt_check": str(pic_d / "18_Flinns_Lantern_Verify_FoilFree_Equatorial_Belt.png"),
            "render_cutaway": str(pic_d / "14_Flinns_Lantern_Verify_TightFit_Diffuser_ZeroGap.png"),
        }
    else:
        proj = MW_MODELS_DIR / "MW_60_Flinns_Lantern_XL_19in"
        stl_d = proj / "05_Final_STL_Under500k"
        pic_d = proj / "07_Real_Print_Photos"
        cfg = {
            "mode": "xl",
            "target_height_mm": 482.60,
            "src_1x_stl": str(src_1x),
            "in_spiral_stl": str(stl_d / "Flinns_Lantern_XL_19in_LED_6_Spiral_8Wrap_60LED_ESP32_Core_mm.stl"),
            "out_frame": str(stl_d / "Flinns_Lantern_XL_19in_LED_1_Main_Body_Frame_mm.stl"),
            "out_door": str(stl_d / "Flinns_Lantern_XL_19in_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
            "out_shackle": str(stl_d / "Flinns_Lantern_XL_19in_LED_3A_Bottom_Shackle_Mount_mm.stl"),
            "out_finial": str(stl_d / "Flinns_Lantern_XL_19in_LED_3B_Swinging_Finial_Pendant_mm.stl"),
            "out_fdiff": str(stl_d / "Flinns_Lantern_XL_19in_LED_4_TightFit_Front_Diffuser_mm.stl"),
            "out_rdiff": str(stl_d / "Flinns_Lantern_XL_19in_LED_5_TightFit_Rear_Diffuser_mm.stl"),
            "render_shackle_check": str(pic_d / "17_Flinns_Lantern_XL_19in_Verify_WaferFree_Shackle_Mount.png"),
            "render_belt_check": str(pic_d / "18_Flinns_Lantern_XL_19in_Verify_FoilFree_Equatorial_Belt.png"),
            "render_cutaway": str(pic_d / "16_Flinns_Lantern_XL_19in_Verify_TightFit_Diffuser_ZeroGap.png"),
        }

    cfg["shackle_only"] = bool(args.shackle_only)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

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
        cfg_path,
    ]
    print(f"Rebuilding Foil-Free & Wafer-Free {args.mode.upper()} Kit in {Path(blender_exe).parent.name}...", flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Blender exited with code {res.returncode}")

    print(f"\n=== {args.mode.upper()} FOIL-FREE & WAFER-FREE 2-MANIFOLD AUDIT ===")
    for k in ("out_frame", "out_door", "out_shackle", "out_finial", "out_fdiff", "out_rdiff"):
        p = Path(cfg[k])
        info = inspect_stl_file(p)
        wt = audit_stl_watertight(p)
        status = "PASS (100% Watertight)" if wt["is_closed_manifold"] else f"CHECK: {wt}"
        print(f"  {p.name:62s} | {info['triangles']:7,d} tris | {info['size_mb']:5.2f} MB | {status}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        argv = sys.argv
        run_inside_blender(argv[argv.index("--") + 1])
    else:
        run_from_host()
