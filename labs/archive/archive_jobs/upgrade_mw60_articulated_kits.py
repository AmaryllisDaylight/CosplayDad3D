#!/usr/bin/env python3
r"""
MW_60 Flinn's Lantern (Regular 13.1" / 333.0 mm & XL 19.0" / 482.6 mm)
Articulated Rotating Bail Handle + Swinging Wishbone Finial + TightFit Diffuser Builder
=======================================================================================
Upgrades BOTH `MW_60_Flinns_Lantern` (Regular `2.220x` / `333.0 mm`) and
`MW_60_Flinns_Lantern_XL_19in` (Grand `3.21733x` / `482.6 mm`) with:

  1. **Functional 180° Rotating Top Bail Handle + Double-Shear Gothic Rivet Pins**
     - Zero visible screws! Two horizontal-printed solid double-shear Gothic Rivet Pins
       pass through reinforced outer shoulder clevis lugs, through concentric cylindrical
       handle knuckles (`0.40–0.44 mm` diametral free-turning clearance), and lock into
       deep blind press-fit sockets inside the solid inner chimney collar.
     - Full 180° (`-90°` forward to `+90°` backward) swing over the vented chimney cap!

  2. **Thumb-Snap Front-to-Back Swinging Bottom Finial (`#1 Swivel` — Zero Extra Pins!)**
     - `LED_3A_Bottom_Shackle_Mount`: 100% flush-molded round pedestal dovetail plug +
       sculpted Center Shackle Tab carrying two `45°` Conical-Domed Snap Trunnions
       (prints upside-down on its flat dovetail roof with **ZERO supports**!).
     - `LED_3B_Swinging_Finial_Pendant`: Sculpted open-diamond wishbone finial laying
       **100% flat on its back at `Z = 0` with ZERO supports**! Flexes ~1.2–1.6 mm by
       thumb along `45°` lead-in ramps to *click* onto `LED_3A` and swing freely `±80°`!

  3. **Zero-Rattle Conformal Unimodal `TightFit` 360° Shiplap Diffusers (XL `19"` + Regular `13.1"`)**
     - Directly sampled against `LED_1` & `LED_2` inner cage geometry (`0.12 mm` radial on
       Regular, `0.14 mm` radial on XL) with deep friction-snap shiplap locks.

Every exported STL is audited via `manifold_seal_utils.audit_stl_watertight`
(`open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`, `is_closed_manifold == True`).
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# ============================================================================
# PART A: Headless Blender 5.2 Geometry & Render Engine
# ============================================================================
def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np

    from manifold_seal_utils import ensure_bmesh_watertight

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    mode = cfg["mode"]  # "regular" or "xl"
    target_h = float(cfg["target_height_mm"])
    S = target_h / 150.0  # 2.2200 (regular) or 3.217333 (xl)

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

    def make_cyl_x(name: str, r: float, x0: float, x1: float, cy: float = 0.0, cz: float = 0.0, segs: int = 64):
        """Cylinder aligned along X (`x0 .. x1`) centered at `(cy, cz)`."""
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
        """Multi-station revolved solid along the X axis (`x_vals` strictly increasing)."""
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
        z_peak = z_shoulder + half_w * 1.05
        pts = [(-half_w, z_bot), (half_w, z_bot), (half_w, z_shoulder), (0.0, z_peak), (-half_w, z_shoulder)]
        v_f = [bm.verts.new((px, y0, pz)) for px, pz in pts]
        v_b = [bm.verts.new((px, y1, pz)) for px, pz in pts]
        bm.faces.new(list(reversed(v_f)))
        bm.faces.new(v_b)
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new([v_f[k], v_f[kn], v_b[kn], v_b[k]])
        return make_obj_from_bmesh(bm, name)

    def export_placed_z0(src_obj, out_path: Path, rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0), seal: bool = True):
        c = clone_obj(src_obj, "Exp_" + out_path.stem)
        if any(abs(a) > 1e-6 for a in rot_euler):
            mat_r = mathutils.Euler(rot_euler, "XYZ").to_matrix().to_4x4()
            c.data.transform(mat_r)
            c.data.update()

        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        n_op, n_nm = (ensure_bmesh_watertight(bm) if seal else (0, 0))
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

    # ========================================================================
    # 1. Load Uncut `master` at Exact World Coordinates (`Z = 0 .. target_h`)
    # ========================================================================
    bpy.ops.wm.read_factory_settings(use_empty=True)
    master = import_stl(Path(cfg["src_1x_stl"]), "Master_Uncut")

    vm = np.empty(len(master.data.vertices) * 3, dtype=np.float64)
    master.data.vertices.foreach_get("co", vm)
    vm = vm.reshape(-1, 3)
    vm[:, 2] -= vm[:, 2].min()
    vm *= target_h / float(vm[:, 2].max() - vm[:, 2].min())
    ax_m = (vm[:, 2] > 40.0 * S) & (vm[:, 2] < 45.0 * S)
    cx_m = 0.5 * float(vm[ax_m, 0].min() + vm[ax_m, 0].max())
    cy_m = 0.5 * float(vm[ax_m, 1].min() + vm[ax_m, 1].max())
    vm[:, 0] -= cx_m
    vm[:, 1] -= cy_m
    vm[:, 2] -= vm[:, 2].min()
    master.data.vertices.foreach_set("co", vm.ravel())
    master.data.update()
    seal_obj_inplace(master)

    # ========================================================================
    # 2. Load & Align Existing Kit Parts in Exact World Space
    # ========================================================================
    Z_PEND_SPLIT = 37.65 * S  # 83.583 mm (Reg) | 121.133 mm (XL)

    frame_obj = import_stl(Path(cfg["in_frame_stl"]), "World_LED_1_Frame")
    vf = np.empty(len(frame_obj.data.vertices) * 3, dtype=np.float64)
    frame_obj.data.vertices.foreach_get("co", vf)
    vf = vf.reshape(-1, 3)
    # Match round pedestal (`Z_loc = 3.0*S .. 4.8*S`) center to `(0, 0)` and shift Z by `Z_PEND_SPLIT`!
    mp_f = (vf[:, 2] > 3.2 * S) & (vf[:, 2] < 4.6 * S) & (np.abs(vf[:, 0]) < 10.5 * S)
    vf[:, 0] -= 0.5 * float(vf[mp_f, 0].min() + vf[mp_f, 0].max())
    vf[:, 1] -= 0.5 * float(vf[mp_f, 1].min() + vf[mp_f, 1].max())
    vf[:, 2] += Z_PEND_SPLIT - float(vf[:, 2].min())
    frame_obj.data.vertices.foreach_set("co", vf.ravel())
    frame_obj.data.update()

    door_obj = import_stl(Path(cfg["in_door_stl"]), "World_LED_2_Door")
    vd = np.empty(len(door_obj.data.vertices) * 3, dtype=np.float64)
    door_obj.data.vertices.foreach_get("co", vd)
    vd = vd.reshape(-1, 3)
    y_split_door = -6.50 if mode == "regular" else -9.40
    z_bot_door = 110.40 if mode == "regular" else 160.00
    vd[:, 0] -= 0.5 * float(vd[:, 0].min() + vd[:, 0].max())
    vd[:, 1] += y_split_door - float(vd[:, 1].max())
    vd[:, 2] += z_bot_door - float(vd[:, 2].min())
    door_obj.data.vertices.foreach_set("co", vd.ravel())
    door_obj.data.update()

    spiral_obj = import_stl(Path(cfg["in_spiral_stl"]), "World_LED_6_Spiral")
    vs = np.empty(len(spiral_obj.data.vertices) * 3, dtype=np.float64)
    spiral_obj.data.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3)
    z_bot_sp = 108.00 if mode == "regular" else 156.50
    vs[:, 0] -= 0.5 * float(vs[:, 0].min() + vs[:, 0].max())
    vs[:, 1] -= 0.5 * float(vs[:, 1].min() + vs[:, 1].max())
    vs[:, 2] += z_bot_sp - float(vs[:, 2].min())
    spiral_obj.data.vertices.foreach_set("co", vs.ravel())
    spiral_obj.data.update()

    # Load existing static `LED_3` Pendant (already has 100% flush-molded round pedestal dovetail tenon!),
    # un-flip `pi` around X, and align to exact `master` diamond finial coordinates!
    pend_src = import_stl(Path(cfg["in_pendant_stl"]), "World_Pendant_Src")
    pend_src.data.transform(mathutils.Euler((math.pi, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
    pend_src.data.update()
    vp = np.empty(len(pend_src.data.vertices) * 3, dtype=np.float64)
    pend_src.data.vertices.foreach_get("co", vp)
    vp = vp.reshape(-1, 3)
    vp[:, 0] -= 0.5 * float(vp[:, 0].min() + vp[:, 0].max())
    vp[:, 2] -= float(vp[:, 2].min())  # Bottom tip of finial is Z = 0.00 in world space!
    # Match Y midpoint of diamond body (`Z_1x = 10..22 * S`) to `master`!
    mp_y = (vp[:, 2] > 10.0 * S) & (vp[:, 2] < 22.0 * S) & (np.abs(vp[:, 0]) > 4.0 * S)
    mm_y = (vm[:, 2] > 10.0 * S) & (vm[:, 2] < 22.0 * S) & (np.abs(vm[:, 0]) > 4.0 * S)
    vp[:, 1] += 0.5 * (float(vm[mm_y, 1].min() + vm[mm_y, 1].max()) - float(vp[mp_y, 1].min() + vp[mp_y, 1].max()))
    pend_src.data.vertices.foreach_set("co", vp.ravel())
    pend_src.data.update()

    # On `regular`, shoulder clevis lives on `frame_obj`; on `xl`, shoulder clevis lives on `crown_obj`!
    if mode == "xl":
        crown_obj = import_stl(Path(cfg["in_crown_stl"]), "World_LED_7_Crown")
        vc = np.empty(len(crown_obj.data.vertices) * 3, dtype=np.float64)
        crown_obj.data.vertices.foreach_get("co", vc)
        vc = vc.reshape(-1, 3)
        vc[:, 0] -= 0.5 * float(vc[:, 0].min() + vc[:, 0].max())
        vc[:, 2] += target_h - float(vc[:, 2].max())  # Top of bail handle was target_h = 482.60 mm!
        mc_y = vc[:, 2] > 134.0 * S
        mm_cy = vm[:, 2] > 134.0 * S
        vc[:, 1] += 0.5 * (float(vm[mm_cy, 1].min() + vm[mm_cy, 1].max()) - float(vc[mc_y, 1].min() + vc[mc_y, 1].max()))
        crown_obj.data.vertices.foreach_set("co", vc.ravel())
        crown_obj.data.update()
        clevis_host = crown_obj
    else:
        crown_obj = None
        clevis_host = frame_obj

    # ========================================================================
    # 3. Engineer Functional 180° Rotating Top Bail Handle + Double-Shear Pins!
    # ========================================================================
    Z_PIV_TOP = 111.40 * S          # 247.31 mm (Reg) | 358.41 mm (XL)
    X_KNUCK_IN = 11.62 * S          # 25.80 mm (Reg)  | 37.39 mm (XL)
    X_KNUCK_OUT = 14.60 * S         # 32.41 mm (Reg)  | 46.97 mm (XL)
    AXIAL_GAP_TOP = 0.34 if mode == "regular" else 0.42
    X_SLOT_IN = X_KNUCK_IN - AXIAL_GAP_TOP
    X_SLOT_OUT = X_KNUCK_OUT + AXIAL_GAP_TOP
    X_LUG_SPOT = 17.02 * S          # Flat spot-face on outer shoulder lug (`37.78 mm` Reg | `54.76 mm` XL)

    R_KNUCK = 2.45 * S              # Ø10.88 mm (Reg) | Ø15.77 mm (XL)
    R_SLOT = R_KNUCK + (0.45 if mode == "regular" else 0.55)
    R_PIN = 2.50 if mode == "regular" else 3.60        # Ø5.00 mm (Reg) | Ø7.20 mm (XL)
    R_BORE_HANDLE = R_PIN + (0.20 if mode == "regular" else 0.22)  # 0.40–0.44 mm diametral spin clearance!
    R_BORE_OUTER = R_PIN + 0.09     # Snug slip guide through outer shoulder lug
    R_BORE_INNER = R_PIN + 0.03     # Snug blind press-fit socket inside solid chimney collar!
    X_BLIND_END = 9.08 * S          # >11 mm of solid chimney collar wall remains inside!

    def make_bail_cut_or_keep_volume(name: str, is_cutter: bool):
        """
        Builds a clean closed 2-manifold volume separating the Rotating Bail Handle from
        BOTH the Vented Chimney Cap (`Z <= 128.9*S`, `|X| <= 11.15*S`) AND the Outer Shoulder
        Clevis Lugs (`Z <= 114.25*S`, `|X| >= 14.85*S`).
        """
        objs = []
        r_use = R_SLOT if is_cutter else R_KNUCK
        xi_lo = X_SLOT_IN if is_cutter else X_KNUCK_IN
        xo_lo = X_SLOT_OUT if is_cutter else X_KNUCK_OUT

        for sx in (-1.0, 1.0):
            xa, xb = (xi_lo, xo_lo) if sx > 0 else (-xo_lo, -xi_lo)
            # 1. Bottom cylindrical cradle / knuckle barrel around `(0, Z_PIV_TOP)`
            cyl_k = make_cyl_x(f"{name}_Cyl_{sx}", r=r_use, x0=xa, x1=xb, cy=0.0, cz=Z_PIV_TOP, segs=64)
            objs.append(cyl_k)
            # 2. Lower vertical slot rising from `Z_PIV_TOP` to `114.45 * S` (clears outer shoulder lug tip!)
            y_w = (r_use + 1.8 * S) if is_cutter else (r_use + 0.8 * S)
            box_lo = make_box(f"{name}_Lo_{sx}", xa, xb, -y_w, y_w, Z_PIV_TOP, 114.60 * S)
            objs.append(box_lo)
            # 3. Mid arm envelope from `114.35 * S` to `129.05 * S` (clears Chimney Cap `|X| <= 11.15 * S`!)
            xm_in = (11.35 * S) if is_cutter else (11.42 * S)
            xm_out = 23.5 * S
            xa_m, xb_m = (xm_in, xm_out) if sx > 0 else (-xm_out, -xm_in)
            box_mid = make_box(f"{name}_Mid_{sx}", xa_m, xb_m, -14.0 * S, 14.0 * S, 114.35 * S, 129.15 * S)
            objs.append(box_mid)

        # 4. Upper full-width arch envelope (`Z >= 128.98 * S`, `0.5+ mm` above top of Vented Chimney Cap!)
        box_hi = make_box(f"{name}_Hi", -24.0 * S, 24.0 * S, -14.0 * S, 14.0 * S, 128.98 * S, 153.0 * S)
        objs.append(box_hi)

        base_o = objs[0]
        for extra_o in objs[1:]:
            bool_op(base_o, extra_o, "UNION")
            bpy.data.objects.remove(extra_o, do_unlink=True)
        base_o.name = name
        return base_o

    # A) Extract Rotating Bail Handle from sealed uncut `master` via pure EXACT complement subtraction!
    keep_bail = make_bail_cut_or_keep_volume("Bail_KeepVol", is_cutter=False)
    bail_outer = make_box("Bail_OuterComp", -45.0 * S, 45.0 * S, -35.0 * S, 35.0 * S, -5.0, target_h + 25.0)
    bool_op(bail_outer, keep_bail, "DIFFERENCE")
    bpy.data.objects.remove(keep_bail, do_unlink=True)

    bail_obj = clone_obj(master, "World_Rotating_Bail_Handle")
    bool_op(bail_obj, bail_outer, "DIFFERENCE")
    bpy.data.objects.remove(bail_outer, do_unlink=True)
    keep_main_island_inplace(bail_obj)
    seal_obj_inplace(bail_obj)

    # Fuse concentric full-cylinder Knuckle Barrels (`R_KNUCK`) onto both handle ends, trim flat print feet,
    # add subtle 45° gothic inner arch vault peak, and drill free-spinning handle pin bores!
    for sx in (-1.0, 1.0):
        xa, xb = (X_KNUCK_IN, X_KNUCK_OUT) if sx > 0 else (-X_KNUCK_OUT, -X_KNUCK_IN)
        knuck_boss = make_cyl_x(f"KnuckBoss_{sx}", r=R_KNUCK, x0=xa, x1=xb, cy=0.0, cz=Z_PIV_TOP, segs=72)
        bool_op(bail_obj, knuck_boss, "UNION")
        bpy.data.objects.remove(knuck_boss, do_unlink=True)
    seal_obj_inplace(bail_obj)

    # Trim bottom `0.32 * S` chord off both knuckles via clean Z-plane bmesh bisect (100% immune to boolean inversion!)
    z_foot_plane = Z_PIV_TOP - 2.13 * S
    bm_ft = bmesh.new()
    bm_ft.from_mesh(bail_obj.data)
    res_ft = bmesh.ops.bisect_plane(
        bm_ft,
        geom=bm_ft.verts[:] + bm_ft.edges[:] + bm_ft.faces[:],
        plane_co=(0.0, 0.0, z_foot_plane),
        plane_no=(0.0, 0.0, 1.0),
        clear_outer=False,
        clear_inner=True,
    )
    cut_ft = [g for g in res_ft["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if cut_ft:
        bmesh.ops.triangle_fill(bm_ft, use_beauty=True, use_dissolve=False, edges=cut_ft)
    bm_ft.to_mesh(bail_obj.data)
    bail_obj.data.update()
    bm_ft.free()
    seal_obj_inplace(bail_obj)

    # Subtle 45° gothic pointed vault inside top center of handle arch (`Z_1x ≈ 144..147.6`) for string-free upright printing!
    arch_vault = make_pointed_arch_cutter_y("Bail_GothicVault", half_w=4.4 * S, z_bot=142.0 * S, z_shoulder=143.4 * S, y0=-6.0 * S, y1=6.0 * S)
    bool_op(bail_obj, arch_vault, "DIFFERENCE")
    bpy.data.objects.remove(arch_vault, do_unlink=True)

    # Drill concentric free-spinning through-bore (`R_BORE_HANDLE`) across both knuckles!
    bail_bore = make_cyl_x("Bail_SpinBore", r=R_BORE_HANDLE, x0=-20.0 * S, x1=20.0 * S, cy=0.0, cz=Z_PIV_TOP, segs=64)
    bool_op(bail_obj, bail_bore, "DIFFERENCE")
    bpy.data.objects.remove(bail_bore, do_unlink=True)
    keep_main_island_inplace(bail_obj)
    seal_obj_inplace(bail_obj)

    # B) Carve Clevis Slots + Reinforce Outer Lugs + Drill Double-Shear Pin Sockets on `clevis_host`!
    cut_bail = make_bail_cut_or_keep_volume("Bail_CutVol", is_cutter=True)
    bool_op(clevis_host, cut_bail, "DIFFERENCE")
    bpy.data.objects.remove(cut_bail, do_unlink=True)

    for sx in (-1.0, 1.0):
        # Coaxial reinforcement boss on outer shoulder ear (`X_SLOT_OUT .. X_LUG_SPOT`)
        xa_l, xb_l = (X_SLOT_OUT, X_LUG_SPOT) if sx > 0 else (-X_LUG_SPOT, -X_SLOT_OUT)
        lug_boss = make_cyl_x(f"LugBoss_{sx}", r=2.52 * S, x0=xa_l, x1=xb_l, cy=0.0, cz=Z_PIV_TOP, segs=64)
        bool_op(clevis_host, lug_boss, "UNION")
        bpy.data.objects.remove(lug_boss, do_unlink=True)

        # Crisp flat outer spot-face (`|X| >= X_LUG_SPOT`) around `(0, Z_PIV_TOP)` so rivet cap seats 100% flush!
        xs0, xs1 = (X_LUG_SPOT, 22.0 * S) if sx > 0 else (-22.0 * S, -X_LUG_SPOT)
        spot_cut = make_cyl_x(f"SpotFace_{sx}", r=2.70 * S, x0=xs0, x1=xs1, cy=0.0, cz=Z_PIV_TOP, segs=64)
        bool_op(clevis_host, spot_cut, "DIFFERENCE")
        bpy.data.objects.remove(spot_cut, do_unlink=True)

        # Outer lug slip bore (`R_BORE_OUTER`)
        xo0, xo1 = (X_KNUCK_OUT, 22.0 * S) if sx > 0 else (-22.0 * S, -X_KNUCK_OUT)
        bore_out = make_cyl_x(f"BoreOuter_{sx}", r=R_BORE_OUTER, x0=xo0, x1=xo1, cy=0.0, cz=Z_PIV_TOP, segs=64)
        bool_op(clevis_host, bore_out, "DIFFERENCE")
        bpy.data.objects.remove(bore_out, do_unlink=True)

        # Deep blind inner chimney-collar press-fit socket (`R_BORE_INNER`, `X_BLIND_END .. X_SLOT_IN + 0.5`)
        xi0, xi1 = (X_BLIND_END, X_SLOT_IN + 0.6) if sx > 0 else (-(X_SLOT_IN + 0.6), -X_BLIND_END)
        bore_in = make_cyl_x(f"BoreInner_{sx}", r=R_BORE_INNER, x0=xi0, x1=xi1, cy=0.0, cz=Z_PIV_TOP, segs=64)
        bool_op(clevis_host, bore_in, "DIFFERENCE")
        bpy.data.objects.remove(bore_in, do_unlink=True)

    keep_main_island_inplace(clevis_host)

    # C) Build Pair of Horizontal-Print Double-Shear Gothic Rivet Hinge Pins (`Pins_x2`)!
    #    Each pin runs along X with a sculpted beveled Gothic Rivet Cap Head + smooth shaft + chamfered tip,
    #    and a flat `-Y` bed-contact chord so 100% of filament perimeters run lengthwise with ZERO supports!
    L_SHAFT = (17.02 - 9.35) * S    # 17.03 mm (Reg) | 24.68 mm (XL) -> stops 0.27*S short of blind floor!
    R_HEAD = 2.15 * S               # Ø9.55 mm (Reg) | Ø13.83 mm (XL)
    H_HEAD = 1.28 * S               # 2.84 mm (Reg)  | 4.12 mm (XL)

    def make_single_gothic_rivet_pin(name: str, y_offset: float):
        # Build along X: head `[0 .. H_HEAD]`, shaft `[H_HEAD .. H_HEAD + L_SHAFT]`
        xs_p = [
            0.0,
            0.42 * H_HEAD,
            H_HEAD,
            H_HEAD + 0.02,
            H_HEAD + L_SHAFT - 0.85,
            H_HEAD + L_SHAFT,
        ]
        rs_p = [
            0.52 * R_HEAD,          # Sculpted beveled gothic crown tip
            R_HEAD,                 # Wide faceted rivet rim
            R_HEAD,                 # Flush seating shoulder against spot-face
            R_PIN,                  # Precision journal shaft
            R_PIN,
            R_PIN - 0.70,           # 45° lead-in chamfer into blind press-fit socket!
        ]
        # Octagonal head? Keep 64-seg silky circular journal (or union an 8-sided gothic head!) —
        # let's make shaft 64-seg circular and head a crisp 8-faceted octagonal gothic rivet!
        shaft_o = make_frustum_profile_x(
            f"{name}_Shaft",
            [H_HEAD - 0.4, H_HEAD + L_SHAFT - 0.85, H_HEAD + L_SHAFT],
            [R_PIN, R_PIN, R_PIN - 0.70],
            cy=y_offset,
            cz=0.0,
            segs=64,
        )
        head_o = make_frustum_profile_x(
            f"{name}_OctHead",
            [0.0, 0.45 * H_HEAD, H_HEAD],
            [0.48 * R_HEAD, R_HEAD, R_HEAD],
            cy=y_offset,
            cz=0.0,
            segs=8,
        )
        bool_op(shaft_o, head_o, "UNION")
        bpy.data.objects.remove(head_o, do_unlink=True)

        # Slice bottom `-Z` at `z_flat = -0.76 * R_PIN` so BOTH shaft & lower facet of rivet head
        # share a single continuous flat bed-adhesion strip at `Z = 0` (`88%` of journal circle intact!)
        z_flat = -0.76 * R_PIN
        flat_cut = make_box(f"{name}_FlatBed", -5.0, H_HEAD + L_SHAFT + 5.0, y_offset - 25.0, y_offset + 25.0, -30.0, z_flat)
        bool_op(shaft_o, flat_cut, "DIFFERENCE")
        bpy.data.objects.remove(flat_cut, do_unlink=True)
        shaft_o.name = name
        return shaft_o

    pin_spacing = 2.6 * R_HEAD
    pins_pair_obj = make_single_gothic_rivet_pin("Pin_A", -0.5 * pin_spacing)
    pin_b = make_single_gothic_rivet_pin("Pin_B", +0.5 * pin_spacing)
    bool_op(pins_pair_obj, pin_b, "UNION")
    bpy.data.objects.remove(pin_b, do_unlink=True)

    # Also build visual world-placed left & right rivet pins for assembled & action renders!
    pin_world_r = make_frustum_profile_x(
        "World_Pin_R",
        [X_BLIND_END + 0.5, X_LUG_SPOT, X_LUG_SPOT + 0.01, X_LUG_SPOT + 0.55 * H_HEAD, X_LUG_SPOT + H_HEAD],
        [R_PIN, R_PIN, R_HEAD, R_HEAD, 0.48 * R_HEAD],
        cy=0.0,
        cz=Z_PIV_TOP,
        segs=8,
    )
    pin_world_l = make_frustum_profile_x(
        "World_Pin_L",
        [-(X_LUG_SPOT + H_HEAD), -(X_LUG_SPOT + 0.55 * H_HEAD), -(X_LUG_SPOT + 0.01), -X_LUG_SPOT, -(X_BLIND_END + 0.5)],
        [0.48 * R_HEAD, R_HEAD, R_HEAD, R_PIN, R_PIN],
        cy=0.0,
        cz=Z_PIV_TOP,
        segs=8,
    )

    # ========================================================================
    # 4. Engineer Thumb-Snap Front-to-Back Swinging Bottom Finial (`#1 Swivel`)!
    # ========================================================================
    Z_PIV_BOT = 31.60 * S           # 70.15 mm (Reg) | 101.67 mm (XL)
    X_SHACKLE = 2.18 * S            # ±4.84 mm (Reg) | ±7.01 mm (XL)
    SHACKLE_GAP = 0.36 if mode == "regular" else 0.42
    X_ARM_INNER = X_SHACKLE + SHACKLE_GAP

    R_TRUN_BASE = 1.72 * S          # Ø7.64 mm (Reg) | Ø11.07 mm (XL)
    H_TRUN = 0.96 * S               # 2.13 mm per side (Reg) | 3.09 mm per side (XL)
    R_TRUN_TIP = R_TRUN_BASE - H_TRUN  # Exact 45.0° support-free cone (`0.76 * S`)!

    # A) `LED_3A_Bottom_Shackle_Mount`: Keep ONLY Center Shackle Tab (`|X| <= X_SHACKLE`, `Z >= 25.48 * S`)
    #    below `Z_PEND_SPLIT - 0.12`, leaving the flush-molded round pedestal dovetail tenon 100% intact!
    shackle_obj = clone_obj(pend_src, "World_LED_3A_Shackle_Mount")
    bpy.data.objects.remove(pend_src, do_unlink=True)

    cut_sh_l = make_box("Cut_Sh_L", -35.0 * S, -X_SHACKLE, -30.0 * S, 30.0 * S, -5.0, Z_PEND_SPLIT - 0.12)
    cut_sh_r = make_box("Cut_Sh_R",  X_SHACKLE,  35.0 * S, -30.0 * S, 30.0 * S, -5.0, Z_PEND_SPLIT - 0.12)
    cut_sh_b = make_box("Cut_Sh_B", -35.0 * S,   35.0 * S, -30.0 * S, 30.0 * S, -5.0, 25.48 * S)
    for cs in (cut_sh_l, cut_sh_r, cut_sh_b):
        bool_op(shackle_obj, cs, "DIFFERENCE")
        bpy.data.objects.remove(cs, do_unlink=True)
    keep_main_island_inplace(shackle_obj)

    # Fuse 2 × `45°` Conical-Domed Snap Trunnions onto `±X` faces of `shackle_obj` at `(0, Z_PIV_BOT)`!
    trun_r = make_frustum_profile_x(
        "Trun_R",
        [X_SHACKLE - 0.35 * S, X_SHACKLE, X_SHACKLE + H_TRUN],
        [R_TRUN_BASE + 0.35 * S, R_TRUN_BASE, R_TRUN_TIP],
        cy=0.0,
        cz=Z_PIV_BOT,
        segs=64,
    )
    trun_l = make_frustum_profile_x(
        "Trun_L",
        [-(X_SHACKLE + H_TRUN), -X_SHACKLE, -(X_SHACKLE - 0.35 * S)],
        [R_TRUN_TIP, R_TRUN_BASE, R_TRUN_BASE + 0.35 * S],
        cy=0.0,
        cz=Z_PIV_BOT,
        segs=64,
    )
    bool_op(shackle_obj, trun_r, "UNION")
    bool_op(shackle_obj, trun_l, "UNION")
    bpy.data.objects.remove(trun_r, do_unlink=True)
    bpy.data.objects.remove(trun_l, do_unlink=True)

    # B) `LED_3B_Swinging_Finial_Pendant`: Extract `Z <= 36.35 * S` from uncut `master`, carve central shackle
    #    clearance slot + matching `45°` conical pivot sockets + `45°` thumb-snap entry ramps, and kiss-plane `-Y`!
    finial_obj = clone_obj(master, "World_LED_3B_Swinging_Finial")
    bpy.data.objects.remove(master, do_unlink=True)

    cut_fin_top = make_box("Cut_FinTop", -40.0 * S, 40.0 * S, -40.0 * S, 40.0 * S, 36.35 * S, target_h + 20.0)
    cut_fin_slot = make_box("Cut_FinSlot", -X_ARM_INNER, X_ARM_INNER, -25.0 * S, 25.0 * S, 25.12 * S, 38.0 * S)
    bool_op(finial_obj, cut_fin_top, "DIFFERENCE")
    bool_op(finial_obj, cut_fin_slot, "DIFFERENCE")
    bpy.data.objects.remove(cut_fin_top, do_unlink=True)
    bpy.data.objects.remove(cut_fin_slot, do_unlink=True)

    # Matching 45° Conical Pivot Sockets (`0.26 mm` radial & axial clearance for effortless swing!)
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

    # Gentle 45°-chamfered Thumb-Snap Lead-In Ramps from top of inner arms down into the socket mouths
    # (cuts required wishbone thumb-flex in HALF to ~1.1 mm Reg / ~1.6 mm XL while keeping full captive lock!)
    ramp_depth = 0.44 * S
    ramp_hw_y = 0.95 * S
    for sx in (-1.0, 1.0):
        bm_rm = bmesh.new()
        z_lo_r = Z_PIV_BOT + 0.35 * S
        z_hi_r = 37.0 * S
        x_in_r = 0.0
        x_out_r = sx * (X_ARM_INNER + ramp_depth)
        x_mid_r = sx * X_ARM_INNER
        # 45° bottom ramp (`z_lo_r - ramp_depth .. z_lo_r`) & 45° front/back Y bevels -> 0 overhangs!
        secs_z = [
            (z_lo_r - ramp_depth, x_mid_r, ramp_hw_y * 0.6),
            (z_lo_r,              x_out_r, ramp_hw_y),
            (z_hi_r,              x_out_r, ramp_hw_y * 1.15),
        ]
        r_rings = []
        for zz, xo, hy in secs_z:
            xa, xb = (x_in_r, xo) if sx > 0 else (xo, x_in_r)
            r_rings.append([
                bm_rm.verts.new((xa, -hy, zz)),
                bm_rm.verts.new((xb, -hy, zz)),
                bm_rm.verts.new((xb,  hy, zz)),
                bm_rm.verts.new((xa,  hy, zz)),
            ])
        bm_rm.faces.new(list(reversed(r_rings[0])))
        bm_rm.faces.new(r_rings[-1])
        for iz in range(len(r_rings) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_rm.faces.new([r_rings[iz][k], r_rings[iz][kn], r_rings[iz + 1][kn], r_rings[iz + 1][k]])
        ramp_o = make_obj_from_bmesh(bm_rm, f"SnapRamp_{sx}")
        bool_op(finial_obj, ramp_o, "DIFFERENCE")
        bpy.data.objects.remove(ramp_o, do_unlink=True)

    # Kiss-plane `-Y` at `Y = -1.58 * S` (`<0.35 mm` shave on the already-flat back, keeping 100% of front & side bevels!)
    # so when rotated `+90°` around X (`z' = +y`), the entire wishbone finial sits 100.0% LASER-FLAT on `Z = 0`!
    back_kiss = make_box("Finial_FlatBack", -35.0 * S, 35.0 * S, -20.0 * S, -1.58 * S, -5.0, 40.0 * S)
    bool_op(finial_obj, back_kiss, "DIFFERENCE")
    bpy.data.objects.remove(back_kiss, do_unlink=True)
    keep_main_island_inplace(finial_obj)

    # ========================================================================
    # 5. Build / Load Conformal Unimodal `TightFit` 360° Shiplap Diffusers!
    # ========================================================================
    if mode == "regular":
        # Regular `TightFit` diffusers are already built & verified — load & align in world space for renders!
        fdiff_obj = import_stl(Path(cfg["out_fdiff"]), "World_LED_4_TightFit")
        rdiff_obj = import_stl(Path(cfg["out_rdiff"]), "World_LED_5_TightFit")
        for do_i, is_front in ((fdiff_obj, True), (rdiff_obj, False)):
            vdi = np.empty(len(do_i.data.vertices) * 3, dtype=np.float64)
            do_i.data.vertices.foreach_get("co", vdi)
            vdi = vdi.reshape(-1, 3)
            vdi[:, 0] -= 0.5 * float(vdi[:, 0].min() + vdi[:, 0].max())
            if is_front:
                # Outer 180° shell has Y_max = max(ro_tf) = 0.5 * X_span!
                r_max_d = 0.5 * float(vdi[:, 0].max() - vdi[:, 0].min())
                vdi[:, 1] += r_max_d - float(vdi[:, 1].max())
            else:
                r_max_d = 0.5 * float(vdi[:, 0].max() - vdi[:, 0].min())
                vdi[:, 1] += (-r_max_d) - float(vdi[:, 1].min())
            vdi[:, 2] += 113.90 - float(vdi[:, 2].min())
            do_i.data.vertices.foreach_set("co", vdi.ravel())
            do_i.data.update()
    else:
        # Build XL 19-Inch Zero-Rattle Unimodal `TightFit` Shiplap Diffusers (`164.10 mm` tall, `0.14 mm` radial clearance)!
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

        Z_TF_BOT_XL = 165.10
        Z_TF_TOP_XL = 329.20  # 164.10 mm tall (+4.90 mm taller -> seats right into both 45° cones!)
        N_Z_XL = 176
        zs_tf = np.linspace(Z_TF_BOT_XL, Z_TF_TOP_XL, N_Z_XL)

        vf_cur = np.empty(len(frame_obj.data.vertices) * 3, dtype=np.float64)
        frame_obj.data.vertices.foreach_get("co", vf_cur)
        vf_cur = vf_cur.reshape(-1, 3)
        rf_xy = np.sqrt(vf_cur[:, 0] ** 2 + vf_cur[:, 1] ** 2)
        rd_xy = np.sqrt(vd[:, 0] ** 2 + vd[:, 1] ** 2)

        r_cage_raw = np.zeros(N_Z_XL, dtype=np.float64)
        for i, zw in enumerate(zs_tf):
            mf = (np.abs(vf_cur[:, 2] - zw) < 1.1) & (vf_cur[:, 1] > 3.0) & (rf_xy > 13.0) & (rf_xy < 50.0)
            md = (np.abs(vd[:, 2] - zw) < 1.1) & (vd[:, 1] < -11.5) & (rd_xy > 13.0) & (rd_xy < 50.0)
            vals = []
            if np.any(mf):
                vals.append(float(rf_xy[mf].min()))
            if np.any(md):
                vals.append(float(rd_xy[md].min()))
            r_cage_raw[i] = min(vals) if vals else (r_cage_raw[i - 1] if i > 0 else 16.0)

        RAD_CLEAR_XL = 0.14   # 0.14 mm per side (`0.28 mm` diametral zero-rattle fit at 19" scale!)
        WALL_XL = 2.30        # 2.30 mm rigid translucent wall
        r_cap = r_cage_raw - RAD_CLEAR_XL
        i_pk = int(np.argmax(r_cap))
        r_mono = r_cap.copy()
        for i in range(i_pk - 1, -1, -1):
            if r_mono[i] > r_mono[i + 1]:
                r_mono[i] = r_mono[i + 1]
        for i in range(i_pk + 1, N_Z_XL):
            if r_mono[i] > r_mono[i - 1]:
                r_mono[i] = r_mono[i - 1]

        k9 = np.array([1, 3, 7, 12, 14, 12, 7, 3, 1], dtype=np.float64)
        k9 /= k9.sum()
        rc_smooth = np.convolve(np.pad(r_mono, 4, mode="edge"), k9, mode="valid")

        ro_tf = np.zeros(N_Z_XL, dtype=np.float64)
        ri_tf = np.zeros(N_Z_XL, dtype=np.float64)
        for i in range(N_Z_XL):
            ro_tf[i] = max(14.0, min(float(rc_smooth[i]), float(r_cap[i])))
            ri_tf[i] = max(11.7, ro_tf[i] - WALL_XL)

        print(
            f"[XL TightFit Profile] Height = {Z_TF_TOP_XL - Z_TF_BOT_XL:.2f} mm (+4.90 mm taller!) | "
            f"Max Outer Diameter = {2.0 * ro_tf.max():.2f} mm | Radial Clearance = {RAD_CLEAR_XL:.2f} mm"
        )

        fdiff_obj = make_sector_shell("World_LED_4_TightFit_XL", zs_tf, ri_tf, ro_tf, 0.04, 179.96, n_ang=152)

        def make_xl_tongue(name: str, is_left_180: bool):
            bm_t = bmesh.new()
            zs_t = np.linspace(Z_TF_BOT_XL + 1.8, Z_TF_TOP_XL - 1.8, 128)
            n_at = 18
            rows_in, rows_out = [], []
            for zt in zs_t:
                ri_t = float(np.interp(zt, zs_tf, ri_tf))
                ro_b = float(np.interp(zt, zs_tf, ro_tf))
                rm_t = ro_b - 1.20  # Inner half of 2.30mm wall (`1.10 mm` thick tongue!)
                d_end = min(zt - (Z_TF_BOT_XL + 1.8), (Z_TF_TOP_XL - 1.8) - zt)
                protrude_deg = min(6.0, max(0.1, (d_end / 4.2) * 6.0))
                a0, a1 = (math.radians(-protrude_deg), math.radians(4.0)) if not is_left_180 else (math.radians(176.0), math.radians(180.0 + protrude_deg))
                angs_t = np.linspace(a0, a1, n_at)
                rows_in.append([bm_t.verts.new((ri_t * math.cos(a), ri_t * math.sin(a), float(zt))) for a in angs_t])
                rows_out.append([bm_t.verts.new((rm_t * math.cos(a), rm_t * math.sin(a), float(zt))) for a in angs_t])
            for iz in range(len(zs_t) - 1):
                for ja in range(n_at - 1):
                    bm_t.faces.new([rows_out[iz][ja], rows_out[iz][ja + 1], rows_out[iz + 1][ja + 1], rows_out[iz + 1][ja]])
                    bm_t.faces.new([rows_in[iz][ja + 1], rows_in[iz][ja], rows_in[iz + 1][ja], rows_in[iz + 1][ja + 1]])
                bm_t.faces.new([rows_in[iz][0], rows_out[iz][0], rows_out[iz + 1][0], rows_in[iz + 1][0]])
                bm_t.faces.new([rows_out[iz][-1], rows_in[iz][-1], rows_in[iz + 1][-1], rows_out[iz + 1][-1]])
            for ja in range(n_at - 1):
                bm_t.faces.new([rows_in[0][ja], rows_in[0][ja + 1], rows_out[0][ja + 1], rows_out[0][ja]])
                bm_t.faces.new([rows_out[-1][ja], rows_out[-1][ja + 1], rows_in[-1][ja + 1], rows_in[-1][ja]])
            return make_obj_from_bmesh(bm_t, name)

        for is_l in (False, True):
            tg = make_xl_tongue(f"XL_TightTongue_{is_l}", is_left_180=is_l)
            bool_op(fdiff_obj, tg, "UNION")
            bpy.data.objects.remove(tg, do_unlink=True)

        rdiff_obj = make_sector_shell("World_LED_5_TightFit_XL", zs_tf, ri_tf, ro_tf, 180.04, 359.96, n_ang=152)

        def make_xl_groove(name: str, is_left_180: bool):
            bm_g = bmesh.new()
            zs_g = np.linspace(Z_TF_BOT_XL - 0.6, Z_TF_TOP_XL - 1.0, 128)
            n_ag = 18
            rows_in, rows_out = [], []
            for zg in zs_g:
                ri_g = float(np.interp(zg, zs_tf, ri_tf)) - 1.40
                ro_b = float(np.interp(zg, zs_tf, ro_tf))
                rm_g = ro_b - 1.12   # `rm_g - rm_t = 0.08 mm` snug friction-lock radial clearance!
                d_top_g = max(0.08, min(1.0, ((Z_TF_TOP_XL - 1.0) - zg) / 4.5))
                depth_deg = 6.5 * d_top_g
                a0, a1 = (math.radians(179.5), math.radians(180.0 + depth_deg)) if is_left_180 else (math.radians(360.0 - depth_deg), math.radians(360.5))
                angs_g = np.linspace(a0, a1, n_ag)
                rows_in.append([bm_g.verts.new((ri_g * math.cos(a), ri_g * math.sin(a), float(zg))) for a in angs_g])
                rows_out.append([bm_g.verts.new((rm_g * math.cos(a), rm_g * math.sin(a), float(zg))) for a in angs_g])
            for iz in range(len(zs_g) - 1):
                for ja in range(n_ag - 1):
                    bm_g.faces.new([rows_out[iz][ja], rows_out[iz][ja + 1], rows_out[iz + 1][ja + 1], rows_out[iz + 1][ja]])
                    bm_g.faces.new([rows_in[iz][ja + 1], rows_in[iz][ja], rows_in[iz + 1][ja], rows_in[iz + 1][ja + 1]])
                bm_g.faces.new([rows_in[iz][0], rows_out[iz][0], rows_out[iz + 1][0], rows_in[iz + 1][0]])
                bm_g.faces.new([rows_out[iz][-1], rows_in[iz][-1], rows_in[iz + 1][-1], rows_out[iz + 1][-1]])
            for ja in range(n_ag - 1):
                bm_g.faces.new([rows_in[0][ja], rows_in[0][ja + 1], rows_out[0][ja + 1], rows_out[0][ja]])
                bm_g.faces.new([rows_out[-1][ja], rows_out[-1][ja + 1], rows_in[-1][ja + 1], rows_in[-1][ja]])
            return make_obj_from_bmesh(bm_g, name)

        for is_l in (True, False):
            gr = make_xl_groove(f"XL_TightGroove_{is_l}", is_left_180=is_l)
            bool_op(rdiff_obj, gr, "DIFFERENCE")
            bpy.data.objects.remove(gr, do_unlink=True)

        # Carve 45° Support-Free Pointed-Arch Rear-Bottom USB-C Cord Pass-Through Notch (`6.00 mm` wide × `7.80 mm` peak)
        # at `(X = 0.0, Y < 0)` on `XL LED_5_TightFit` so the USB-C cable routes cleanly out the XL Rear Door tunnel!
        usbc_notch_xl = make_pointed_arch_cutter_y(
            "XL_TightFit_USBC_Notch",
            half_w=3.00,
            z_bot=Z_TF_BOT_XL - 1.60,
            z_shoulder=Z_TF_BOT_XL + 4.80,
            y0=-40.0,
            y1=-1.5,
        )
        bool_op(rdiff_obj, usbc_notch_xl, "DIFFERENCE")
        bpy.data.objects.remove(usbc_notch_xl, do_unlink=True)

        export_placed_z0(fdiff_obj, Path(cfg["out_fdiff"]))
        export_placed_z0(rdiff_obj, Path(cfg["out_rdiff"]))

    # ========================================================================
    # 6. Export All Newly Articulated STLs at Optimal Zero-Support Bed Orientations!
    # ========================================================================
    if mode == "regular":
        # Regular `LED_1` (`202.4 mm` tall — 1-piece uncut Vented Chimney + Clevis Lugs, flat base at Z=0!)
        export_placed_z0(frame_obj, Path(cfg["out_frame"]))
    else:
        # XL `LED_7_Top_Chimney_Crown` (`~73.5 mm` tall — flat dovetail base at Z=0!)
        export_placed_z0(crown_obj, Path(cfg["out_crown"]))

    # `LED_3A_Bottom_Shackle_Mount`: flipped 180° around X so wide flat dovetail roof sits on Z=0 (0 supports!)
    export_placed_z0(shackle_obj, Path(cfg["out_shackle"]), rot_euler=(math.pi, 0.0, 0.0))
    # `LED_3B_Swinging_Finial_Pendant`: rotated +90° around X (`z' = +y`) so flat `-Y` back sits 100% on Z=0 (0 supports!)
    export_placed_z0(finial_obj, Path(cfg["out_finial"]), rot_euler=(math.pi * 0.5, 0.0, 0.0))
    # `Rotating_Bail_Handle`: upright on flat-chord pivot feet at Z=0!
    export_placed_z0(bail_obj, Path(cfg["out_bail"]))
    # `Bail_Hinge_Pins_x2`: horizontal on flat bottom chord at Z=0 (lengthwise filament grain, 0 supports!)
    export_placed_z0(pins_pair_obj, Path(cfg["out_pins"]))
    bpy.data.objects.remove(pins_pair_obj, do_unlink=True)

    # ========================================================================
    # 7. Render Verification Views:
    #      A) Articulated Action View (Handle swung +48° forward & Finial swung -35° back!)
    #      B) Exploded Modular Kit View
    #      C) XL TightFit Zero-Gap Cutaway (if mode == "xl")
    # ========================================================================
    scene = bpy.context.scene
    avail_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"

    if not scene.world:
        scene.world = bpy.data.worlds.new("ArticWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.05, 0.09, 1.0)
        bg.inputs[1].default_value = 0.90

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.30, metal: float = 0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        return m

    mat_iron = make_mat("M_DarkIron", (0.34, 0.40, 0.50, 1.0), 0.36, 0.25)
    mat_gold_accent = make_mat("M_SilverHighlight", (0.56, 0.66, 0.82, 1.0), 0.30, 0.20)
    mat_pin = make_mat("M_RivetPin", (0.85, 0.72, 0.38, 1.0), 0.28, 0.35)
    mat_glass = make_mat("M_CyanGlass", (0.25, 0.78, 1.00, 1.0), 0.20, 0.0)
    mat_core = make_mat("M_Core", (0.16, 0.18, 0.24, 1.0), 0.42, 0.05)

    for o_m in [frame_obj, door_obj] + ([crown_obj] if crown_obj else []):
        o_m.data.materials.append(mat_iron)
    for o_a in (bail_obj, shackle_obj, finial_obj):
        o_a.data.materials.append(mat_gold_accent)
    for o_p in (pin_world_l, pin_world_r):
        o_p.data.materials.append(mat_pin)
    for o_g in (fdiff_obj, rdiff_obj):
        o_g.data.materials.append(mat_glass)
    spiral_obj.data.materials.append(mat_core)

    for lname, dvec, eng in [("Key", (-0.9, -1.0, 0.75), 3.6), ("Fill", (1.0, -0.7, 0.35), 2.0), ("Rim", (0.3, 1.0, 0.8), 2.2)]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 700.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("ArticCam")
    cam_d.lens = 58
    cam_d.clip_start = 1.0
    cam_d.clip_end = 6000.0
    cam = bpy.data.objects.new("ArticCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def rotate_about_pivot_x(obj_r, z_piv: float, deg_x: float):
        t_dn = mathutils.Matrix.Translation((0.0, 0.0, -z_piv))
        r_mx = mathutils.Matrix.Rotation(math.radians(deg_x), 4, "X")
        t_up = mathutils.Matrix.Translation((0.0, 0.0, z_piv))
        obj_r.matrix_world = t_up @ r_mx @ t_dn

    # --- Render A: Articulated Action Pose (3/4 Side-Hero showing +48° Handle Swing & -35° Finial Swing!) ---
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1800
    rotate_about_pivot_x(bail_obj, Z_PIV_TOP, +48.0)     # Swung 48° forward over chimney with 100% clearance!
    rotate_about_pivot_x(finial_obj, Z_PIV_BOT, -36.0)   # Swung 36° backward in natural walking pendulum arc!

    cam.location = mathutils.Vector((-310.0 * S, -225.0 * S, 76.0 * S))
    cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 74.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    out_r_action = Path(cfg["render_action"])
    out_r_action.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_r_action)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved Articulated Action render -> {out_r_action.name}")

    # Reset rotations to neutral upright (`0°`)
    bail_obj.matrix_world = mathutils.Matrix.Identity(4)
    finial_obj.matrix_world = mathutils.Matrix.Identity(4)

    # --- Render B: Exploded Complete Articulated Kit ---
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1500
    bail_obj.location = (0.0, 0.0, 32.0 * S)
    pin_world_l.location = (-22.0 * S, 0.0, 20.0 * S if crown_obj else 0.0)
    pin_world_r.location = ( 22.0 * S, 0.0, 20.0 * S if crown_obj else 0.0)
    if crown_obj:
        crown_obj.location = (0.0, 0.0, 20.0 * S)
        bail_obj.location = (0.0, 0.0, 48.0 * S)
    door_obj.location = (0.0, -48.0 * S, 0.0)
    rdiff_obj.location = (-36.0 * S, -24.0 * S, 0.0)
    fdiff_obj.location = ( 36.0 * S,  24.0 * S, 0.0)
    spiral_obj.location = (-52.0 * S, 10.0 * S, 0.0)
    shackle_obj.location = (0.0, -18.0 * S, -14.0 * S)
    finial_obj.location = (0.0, -18.0 * S, -34.0 * S)

    cam.location = mathutils.Vector((-340.0 * S, -350.0 * S, 86.0 * S))
    cam.rotation_euler = (mathutils.Vector((-6.0 * S, -8.0 * S, 74.0 * S)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    out_r_exp = Path(cfg["render_exploded"])
    scene.render.filepath = str(out_r_exp)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved Exploded Articulated Kit render -> {out_r_exp.name}")

    # Reset all locations to `(0, 0, 0)` for XL TightFit cutaway!
    for o_rst in [bail_obj, pin_world_l, pin_world_r, door_obj, rdiff_obj, fdiff_obj, spiral_obj, shackle_obj, finial_obj] + ([crown_obj] if crown_obj else []):
        o_rst.location = (0.0, 0.0, 0.0)

    if mode == "xl" and cfg.get("render_tightfit"):
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 1450
        for hide_o in (bail_obj, pin_world_l, pin_world_r, shackle_obj, finial_obj, crown_obj):
            if hide_o:
                hide_o.hide_render = True
        for co in (frame_obj, door_obj, spiral_obj, fdiff_obj, rdiff_obj):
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
            if cut_ed and co is not spiral_obj:
                try:
                    bmesh.ops.triangle_fill(bm_c, use_beauty=True, use_dissolve=False, edges=cut_ed)
                except Exception:
                    pass
            bm_c.to_mesh(co.data)
            co.data.update()
            bm_c.free()
        cam.location = mathutils.Vector((-375.0, -50.0, 250.0))
        cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 246.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        out_r_tf = Path(cfg["render_tightfit"])
        scene.render.filepath = str(out_r_tf)
        bpy.ops.render.render(write_still=True)
        print(f"[Render] Saved XL TightFit cutaway verification -> {out_r_tf.name}")


# ============================================================================
# PART B: Host Orchestration & Watertight Audit
# ============================================================================
def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(description="Upgrade MW_60 Regular & XL 19in with Rotating Handle, Swinging Finial & TightFit Diffusers.")
    parser.add_argument("--mode", choices=["regular", "xl"], required=True)
    args = parser.parse_args()

    src_1x = MW_MODELS_DIR / "MW_60_Flinns_Lantern" / "04_Blender_Working" / "Flinns_Lantern_v1_Original_150mm_Backup.stl"

    if args.mode == "regular":
        proj = MW_MODELS_DIR / "MW_60_Flinns_Lantern"
        work = proj / "04_Blender_Working"
        stl_d = proj / "05_Final_STL_Under500k"
        pic_d = proj / "07_Real_Print_Photos"
        sup_d = work / "_Superseded_Static_Joints"
        sup_d.mkdir(parents=True, exist_ok=True)

        # Stage static `LED_1` & `LED_3` into `_Superseded_Static_Joints` as clean input sources!
        for fn in ("Flinns_Lantern_LED_1_Main_Frame_mm.stl", "Flinns_Lantern_LED_3_Bottom_Finial_Pendant_mm.stl"):
            cur_p = stl_d / fn
            bak_p = sup_d / fn
            if cur_p.exists() and not bak_p.exists():
                shutil.copy2(str(cur_p), str(bak_p))
            if cur_p.exists() and fn.endswith("Pendant_mm.stl"):
                cur_p.unlink()  # Replaced by `LED_3A` + `LED_3B`!

        cfg = {
            "mode": "regular",
            "target_height_mm": 333.00,
            "src_1x_stl": str(src_1x),
            "in_frame_stl": str(sup_d / "Flinns_Lantern_LED_1_Main_Frame_mm.stl"),
            "in_door_stl": str(stl_d / "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
            "in_pendant_stl": str(sup_d / "Flinns_Lantern_LED_3_Bottom_Finial_Pendant_mm.stl"),
            "in_spiral_stl": str(stl_d / "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl"),
            "out_frame": str(stl_d / "Flinns_Lantern_LED_1_Main_Frame_mm.stl"),
            "out_shackle": str(stl_d / "Flinns_Lantern_LED_3A_Bottom_Shackle_Mount_mm.stl"),
            "out_finial": str(stl_d / "Flinns_Lantern_LED_3B_Swinging_Finial_Pendant_mm.stl"),
            "out_fdiff": str(stl_d / "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl"),
            "out_rdiff": str(stl_d / "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl"),
            "out_bail": str(stl_d / "Flinns_Lantern_LED_7_Rotating_Bail_Handle_mm.stl"),
            "out_pins": str(stl_d / "Flinns_Lantern_LED_8_Bail_Hinge_Pins_x2_mm.stl"),
            "render_action": str(pic_d / "15_Flinns_Lantern_Verify_Articulated_Handle_And_Swinging_Finial.png"),
            "render_exploded": str(pic_d / "16_Flinns_Lantern_Verify_Exploded_Articulated_Kit.png"),
        }
        audit_keys = ["out_frame", "out_shackle", "out_finial", "out_fdiff", "out_rdiff", "out_bail", "out_pins"]

    else:
        proj = MW_MODELS_DIR / "MW_60_Flinns_Lantern_XL_19in"
        work = proj / "04_Blender_Working"
        stl_d = proj / "05_Final_STL_Under500k"
        pic_d = proj / "07_Real_Print_Photos"
        sup_d = work / "_Superseded_Static_And_Loose"
        sup_d.mkdir(parents=True, exist_ok=True)

        # Archive superseded XL static pendant, static crown+bail, and loose diffusers!
        for fn in (
            "Flinns_Lantern_XL_19in_LED_3_Bottom_Finial_Pendant_mm.stl",
            "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_And_Bail_mm.stl",
            "Flinns_Lantern_XL_19in_LED_4_Front_Diffuser_Shell_mm.stl",
            "Flinns_Lantern_XL_19in_LED_5_Rear_Diffuser_Shell_mm.stl",
        ):
            cur_p = stl_d / fn
            bak_p = sup_d / fn
            if cur_p.exists():
                if not bak_p.exists():
                    shutil.move(str(cur_p), str(bak_p))
                else:
                    cur_p.unlink()

        cfg = {
            "mode": "xl",
            "target_height_mm": 482.60,
            "src_1x_stl": str(src_1x),
            "in_frame_stl": str(stl_d / "Flinns_Lantern_XL_19in_LED_1_Main_Body_Frame_mm.stl"),
            "in_door_stl": str(stl_d / "Flinns_Lantern_XL_19in_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
            "in_pendant_stl": str(sup_d / "Flinns_Lantern_XL_19in_LED_3_Bottom_Finial_Pendant_mm.stl"),
            "in_crown_stl": str(sup_d / "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_And_Bail_mm.stl"),
            "in_spiral_stl": str(stl_d / "Flinns_Lantern_XL_19in_LED_6_Spiral_8Wrap_60LED_ESP32_Core_mm.stl"),
            "out_shackle": str(stl_d / "Flinns_Lantern_XL_19in_LED_3A_Bottom_Shackle_Mount_mm.stl"),
            "out_finial": str(stl_d / "Flinns_Lantern_XL_19in_LED_3B_Swinging_Finial_Pendant_mm.stl"),
            "out_fdiff": str(stl_d / "Flinns_Lantern_XL_19in_LED_4_TightFit_Front_Diffuser_mm.stl"),
            "out_rdiff": str(stl_d / "Flinns_Lantern_XL_19in_LED_5_TightFit_Rear_Diffuser_mm.stl"),
            "out_crown": str(stl_d / "Flinns_Lantern_XL_19in_LED_7_Top_Chimney_Crown_mm.stl"),
            "out_bail": str(stl_d / "Flinns_Lantern_XL_19in_LED_8_Rotating_Bail_Handle_mm.stl"),
            "out_pins": str(stl_d / "Flinns_Lantern_XL_19in_LED_9_Bail_Hinge_Pins_x2_mm.stl"),
            "render_action": str(pic_d / "14_Flinns_Lantern_XL_19in_Verify_Articulated_Handle_And_Swinging_Finial.png"),
            "render_exploded": str(pic_d / "15_Flinns_Lantern_XL_19in_Verify_Exploded_Articulated_Kit.png"),
            "render_tightfit": str(pic_d / "16_Flinns_Lantern_XL_19in_Verify_TightFit_Diffuser_ZeroGap.png"),
        }
        audit_keys = ["out_shackle", "out_finial", "out_fdiff", "out_rdiff", "out_crown", "out_bail", "out_pins"]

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
    print(f"Building Articulated {args.mode.upper()} Kit in {Path(blender_exe).parent.name}...", flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Blender exited with code {res.returncode}")

    print(f"\n=== {args.mode.upper()} ARTICULATED KIT 2-MANIFOLD & TRIANGLE AUDIT ===")
    for k in audit_keys:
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
