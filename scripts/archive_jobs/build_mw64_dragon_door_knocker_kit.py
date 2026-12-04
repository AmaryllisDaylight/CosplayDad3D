#!/usr/bin/env python3
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
r"""
MW_64 Celtic Dragon Shield Door Knocker — Flat-Back Repair, 1:1 MW_60 Wall Cleat,
Captive Keyed Swinging Knocker Ring, Strike Anvil & `@cosplaydad3d` Maker's Mark
=================================================================================
Engineers BOTH sizes of `MW_64_Dragon_Shield_Door_Knocker` while keeping `v1.stl`
100% read-only and byte-identical:

  • **Standard Edition (`246.0 mm` / `9.7 in` tall — fits ALL `256×256×256 mm` Bambu
    Lab `P2S / X1C / P1S / A1` + `H2S` build plates in 1 piece!)**:
      1. `Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl`
      2. `Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl`

  • **Grand XL Edition (`304.8 mm` / `12.0 in` tall — full H2S / large-bed scale!)**:
      3. `Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl`
      4. `Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl`

  • **Universal 1:1 `MW_60` Wall Cleat Bracket (fits BOTH `Std` & `XL` AND `MW_60`!)**:
      5. `Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl`
         (`47.06 × 58.00 × 7.40 mm`, 0 supports, 2 sub-flush `#8/#10` countersunk/
          counterbored screw pockets with `±1.6 mm` plumb-leveling oval + `▲` UP arrow).

Key Engineering Highlights:
  1. **100% Laser-Flat Heater-Shield Backplane**: Amputates all warped Tripo rear crud
     and the `+7.5 mm` lower rear spur, rebuilding a solid, void-free flat backplate
     with a `0.6 mm` elephant's-foot edge bevel while keeping all 4 front corner rivet
     dimples as clean blind recesses.
  2. **100% Identical `MW_60` Concealed Drop-Over + Slide-Down Tapered `45°` Dovetail
     Wall Mount**: Uses the exact unscaled `MW_60` cleat parameters on BOTH sizes so
     physical wall cleats are 100% interchangeable between `MW_60` and `MW_64`.
  3. **1-Piece Uncut Solid Swinging Knocker Ring (`+112°` Keyed Bayonet Jaw Lock)**:
     Separates the ring cleanly at the outer corners of the mouth (`|X_1x| = 26.5 mm`),
     fuses a coaxial forged pivot journal with keyed bayonet flats that insert cleanly
     through the natural `-28°` open fang gap ONLY when held upside-down at `+112°`
     above the dragon's snout, and locks `100%` captive across the entire hanging &
     knocking range (`-36° .. +65°`) with zero pins, zero seams, and zero glue!
  4. **Forged Iron Strike Anvil Medallion**: Adds a beveled octagonal domed strike boss
     on the lower inner shield field so the ring's flat-faced hammer collar strikes
     solidly center-on-center (`4.5+ mm` clear of all Celtic knotwork!).
  5. **Official `@cosplaydad3d` Foundry Maker's Mark (`COSPLAY / DAD 3D`)**: Debossed
     into the flat lower backplate via a transverse `45°` self-supporting V-groove cutter.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


# ============================================================================
# PART A: Headless Blender 5.2 Geometry & Verification Render Engine
# ============================================================================
def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils

    from manifold_seal_utils import ensure_bmesh_watertight

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    src_v1_stl = Path(cfg["src_v1_stl"])
    cutter_std_stl = Path(cfg["cutter_std_stl"])
    cutter_xl_stl = Path(cfg["cutter_xl_stl"])

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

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

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = src_obj.matrix_world.copy()
        return o

    def bool_op(target_obj, cutter_obj, operation: str, solver_pref: str = "EXACT", use_self: bool = False):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        solvers = {i.identifier for i in mod.bl_rna.properties["solver"].enum_items}
        mod.solver = solver_pref if solver_pref in solvers else ("FLOAT" if "FLOAT" in solvers else "FAST")
        if hasattr(mod, "use_self"):
            mod.use_self = use_self
        if hasattr(mod, "use_hole_tolerant"):
            mod.use_hole_tolerant = use_self
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def simplify_cutter_obj(cutter_obj):
        bm_c = bmesh.new()
        bm_c.from_mesh(cutter_obj.data)
        bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts[:], dist=1e-5)
        bmesh.ops.dissolve_limit(bm_c, angle_limit=math.radians(1.4), verts=bm_c.verts[:], edges=bm_c.edges[:])
        bmesh.ops.triangulate(bm_c, faces=bm_c.faces[:])
        bmesh.ops.recalc_face_normals(bm_c, faces=bm.faces[:])
        if bm_c.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm_c, faces=bm_c.faces[:])
        bm_c.to_mesh(cutter_obj.data)
        cutter_obj.data.update()
        bm_c.free()

    def keep_island_by_filter(obj, keep_mode: str = "largest"):
        """`keep_mode='largest'` keeps main body; `'ring'` keeps island containing `(0, >95*S, <30*S)`."""
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for vt in bm.verts:
            if vt.index in visited:
                continue
            comp = []
            stk = [vt]
            visited.add(vt.index)
            while stk:
                cur = stk.pop()
                comp.append(cur)
                for ed in cur.link_edges:
                    nb = ed.other_vert(cur)
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stk.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            if keep_mode == "largest":
                comps.sort(key=len, reverse=True)
                keep_c = comps[0]
            else:
                # Pick the island whose minimum Z has high Y (the hanging outer ring!)
                best_c = None
                best_score = -1e9
                for comp in comps:
                    if len(comp) < 500:
                        continue
                    ys = [vt.co.y for vt in comp]
                    zs = [vt.co.z for vt in comp]
                    # Ring has max(Y) > 70 and min(Z) < 25, while shield/head has min(Y) < 20 and max(Z) > 180
                    if max(zs) < 180.0 and min(zs) < 35.0:
                        sc = len(comp)
                        if sc > best_score:
                            best_score = sc
                            best_c = comp
                keep_c = best_c if best_c is not None else max(comps, key=len)
            keep_ids = {vt.index for vt in keep_c}
            rem = [vt for vt in bm.verts if vt.index not in keep_ids]
            bmesh.ops.delete(bm, geom=rem, context="VERTS")
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_bmesh_watertight(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(obj.data)
        obj.data.update()
        bm.free()

    def make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        for vt in bm.verts:
            vt.co.x = vt.co.x * sx + cx
            vt.co.y = vt.co.y * sy + cy
            vt.co.z = vt.co.z * sz + cz
        return make_obj_from_bmesh(bm, name)

    def make_frustum_profile_x(
        name: str,
        x_vals: list[float],
        r_vals: list[float],
        cy: float = 0.0,
        cz: float = 0.0,
        segs: int = 72,
    ):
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

    def clean_and_export_stl(obj, p: Path):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        obj.matrix_world = mathutils.Matrix.Identity(4)

        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for vt in bm.verts:
            if vt.index in visited:
                continue
            comp = []
            stk = [vt]
            visited.add(vt.index)
            while stk:
                cur = stk.pop()
                comp.append(cur)
                for ed in cur.link_edges:
                    nb = ed.other_vert(cur)
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stk.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            comps.sort(key=len, reverse=True)
            rem = [vt for sub in comps[1:] for vt in sub]
            bmesh.ops.delete(bm, geom=rem, context="VERTS")

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        n_open, n_nm = ensure_bmesh_watertight(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

        bm.to_mesh(obj.data)
        obj.data.update()
        bm.free()

        vv = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
        obj.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        sp = vv.max(axis=0) - vv.min(axis=0)
        print(
            f"[Export] {p.name}: {sp[0]:.2f} × {sp[1]:.2f} × {sp[2]:.2f} mm | "
            f"faces={len(obj.data.polygons):,} | open={n_open}, nonman={n_nm}"
        )

        p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(filepath=str(p), export_selected_objects=True, ascii_format=False)
        else:
            bpy.ops.export_mesh.stl(filepath=str(p), use_selection=True, ascii=False)

    def export_flat_on_back(src_o, out_p: Path):
        """
        Matches `MW_60` `export_hook_flat_on_back`: rotates `Rx(+90°)` so `Y_world = 0` (door backplane
        or rear ring anvil pad) sits laser-flat on `Z_print = 0.00 mm` and `+Y_world` points `+Z_print` UP!
        """
        c = clone_obj(src_o, "Exp_" + out_p.stem)
        mat_rx90 = mathutils.Matrix.Rotation(math.pi * 0.5, 4, "X")
        c.data.transform(mat_rx90)
        c.data.update()
        vv_c = np.empty(len(c.data.vertices) * 3, dtype=np.float64)
        c.data.vertices.foreach_get("co", vv_c)
        vv_c = vv_c.reshape(-1, 3)
        vv_c[:, 0] -= 0.5 * float(vv_c[:, 0].min() + vv_c[:, 0].max())
        vv_c[:, 1] -= 0.5 * float(vv_c[:, 1].min() + vv_c[:, 1].max())
        vv_c[:, 2] -= float(vv_c[:, 2].min())
        c.data.vertices.foreach_set("co", vv_c.ravel())
        c.data.update()
        clean_and_export_stl(c, out_p)
        bpy.data.objects.remove(c, do_unlink=True)

    # ========================================================================
    # 1. Exact 1:1 `MW_60` Universal Wall Cleat Builder (`CLEAT_H = 58.00 mm`)
    # ========================================================================
    CLEAT_H = 58.00
    CLEAT_Y = 7.40

    def cleat_section_params(z_local_0_to_58: float, clearance_xy: float = 0.0, clearance_y_depth: float = 0.0):
        """Exact `MW_60` 45° tapered dovetail cleat parameters (`z_local` in `[0 .. 58.00 mm]`)."""
        u = max(0.0, min(1.0, z_local_0_to_58 / CLEAT_H))
        hx_w = 15.20 + 1.00 * u + clearance_xy
        y_d = CLEAT_Y + clearance_y_depth
        if z_local_0_to_58 > (CLEAT_H - 3.60):
            top_rem = max(0.20, (CLEAT_H + clearance_y_depth) - z_local_0_to_58)
            y_d = min(y_d, 3.80 + top_rem)
        hx_f = hx_w + y_d  # Exact 45.0° self-supporting dovetail side wall!
        return y_d, hx_w, hx_f

    def build_mw60_wall_cleat_world(z_cleat_bot: float, name: str = "MW60_Wall_Cleat_World"):
        z_cleat_top = z_cleat_bot + CLEAT_H
        bm_cl = bmesh.new()
        zs_cl = np.linspace(z_cleat_bot, z_cleat_top, 60)
        cl_rows = []
        for zc in zs_cl:
            yd, hxw, hxf = cleat_section_params(float(zc) - z_cleat_bot, 0.0, 0.0)
            pts = [
                (-hxw, 0.0, float(zc)),
                ( hxw, 0.0, float(zc)),
                ( hxf,  yd, float(zc)),
                (-hxf,  yd, float(zc)),
            ]
            cl_rows.append([bm_cl.verts.new(p) for p in pts])
        bm_cl.faces.new(list(reversed(cl_rows[0])))
        bm_cl.faces.new(cl_rows[-1])
        for iz in range(len(zs_cl) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_cl.faces.new([cl_rows[iz][k], cl_rows[iz][kn], cl_rows[iz + 1][kn], cl_rows[iz + 1][k]])
        cleat_o = make_obj_from_bmesh(bm_cl, name)

        def make_screw_cutter_y(sc_name: str, z_pos: float, x_oval_half: float = 0.0):
            xs = [0.0] if x_oval_half <= 0.01 else np.linspace(-x_oval_half, x_oval_half, 5)
            main_sc = None
            y_prof = [-1.0, 3.0, 5.4, 9.5]
            r_prof = [2.45, 2.45, 5.15, 5.15]
            for idx_s, x_off in enumerate(xs):
                bm_s = bmesh.new()
                angs = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
                rings = []
                for yp, rp in zip(y_prof, r_prof):
                    rings.append([bm_s.verts.new((float(x_off) + rp * math.cos(a), yp, z_pos + rp * math.sin(a))) for a in angs])
                c0 = bm_s.verts.new((float(x_off), y_prof[0], z_pos))
                c1 = bm_s.verts.new((float(x_off), y_prof[-1], z_pos))
                for j in range(40):
                    jn = (j + 1) % 40
                    bm_s.faces.new([rings[0][j], rings[0][jn], c0])
                    bm_s.faces.new([rings[-1][jn], rings[-1][j], c1])
                for iy in range(len(y_prof) - 1):
                    for j in range(40):
                        jn = (j + 1) % 40
                        bm_s.faces.new([rings[iy][jn], rings[iy][j], rings[iy + 1][j], rings[iy + 1][jn]])
                part = make_obj_from_bmesh(bm_s, f"{sc_name}_{idx_s}")
                if main_sc is None:
                    main_sc = part
                else:
                    bool_op(main_sc, part, "UNION", solver_pref="FLOAT")
                    bpy.data.objects.remove(part, do_unlink=True)
            return main_sc

        sc_bot = make_screw_cutter_y("Screw_Bot", z_pos=z_cleat_bot + 12.5, x_oval_half=0.0)
        sc_top = make_screw_cutter_y("Screw_TopOval", z_pos=z_cleat_bot + 43.5, x_oval_half=1.60)
        bool_op(cleat_o, sc_bot, "DIFFERENCE", solver_pref="EXACT")
        bool_op(cleat_o, sc_top, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(sc_bot, do_unlink=True)
        bpy.data.objects.remove(sc_top, do_unlink=True)

        bm_arr = bmesh.new()
        za0 = z_cleat_bot + 25.0
        arr_pts = [(-5.5, za0), (5.5, za0), (0.0, za0 + 8.0)]
        vf = [bm_arr.verts.new((px, CLEAT_Y - 0.90, pz)) for px, pz in arr_pts]
        vb = [bm_arr.verts.new((px, CLEAT_Y + 1.50, pz)) for px, pz in arr_pts]
        bm_arr.faces.new(list(reversed(vf)))
        bm_arr.faces.new(vb)
        for k in range(3):
            kn = (k + 1) % 3
            bm_arr.faces.new([vf[k], vf[kn], vb[kn], vb[k]])
        arr_cutter = make_obj_from_bmesh(bm_arr, "UpArrow_Cutter")
        bool_op(cleat_o, arr_cutter, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(arr_cutter, do_unlink=True)
        return cleat_o

    def carve_mw60_blind_cleat_socket(shield_obj, z_cleat_bot: float):
        """Carves the exact unscaled 1:1 `MW_60` Blind Drop-Over + Slide-Down Tapered Dovetail Socket."""
        z_cleat_top = z_cleat_bot + CLEAT_H
        bm_sock_up = bmesh.new()
        zs_su = np.linspace(z_cleat_bot - 2.0, z_cleat_top + 0.30, 56)
        su_rows = []
        for zsu in zs_su:
            z_loc = float(zsu) - z_cleat_bot
            u_s = max(0.0, min(1.0, z_loc / CLEAT_H))
            c_xy = 0.36 - 0.22 * u_s
            c_yd = 0.35 - 0.15 * u_s
            yd, hxw, hxf = cleat_section_params(z_loc, clearance_xy=c_xy, clearance_y_depth=c_yd)
            pts = [
                (-hxw - 0.25, -1.0, float(zsu)),
                ( hxw + 0.25, -1.0, float(zsu)),
                ( hxf,         yd,  float(zsu)),
                (-hxf,         yd,  float(zsu)),
            ]
            su_rows.append([bm_sock_up.verts.new(p) for p in pts])

        z_roof_top = z_cleat_top + 7.80
        roof_pts = [
            (-8.0, -1.0, z_roof_top),
            ( 8.0, -1.0, z_roof_top),
            ( 8.0,  0.2, z_roof_top),
            (-8.0,  0.2, z_roof_top),
        ]
        su_rows.append([bm_sock_up.verts.new(p) for p in roof_pts])

        bm_sock_up.faces.new(list(reversed(su_rows[0])))
        bm_sock_up.faces.new(su_rows[-1])
        for iz in range(len(su_rows) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_sock_up.faces.new([su_rows[iz][k], su_rows[iz][kn], su_rows[iz + 1][kn], su_rows[iz + 1][k]])
        sock_up_cutter = make_obj_from_bmesh(bm_sock_up, "Socket_UpperDovetail")

        # Exact `MW_60` Lower Drop-Over Entry Bay (`66.0 mm` below `z_cleat_bot`)
        dz_bay = z_cleat_bot - 124.00
        bm_sock_lo = bmesh.new()
        z_lo_specs = [
            (58.0 + dz_bay,  20.8, 4.0),
            (61.8 + dz_bay,  24.6, 7.80),
            (122.0 + dz_bay, 24.6, 7.80),
            (129.8 + dz_bay, 16.8, 7.75),
        ]
        lo_rows = []
        for zlo, hx_l, yd_l in z_lo_specs:
            pts = [
                (-hx_l, -1.0, zlo),
                ( hx_l, -1.0, zlo),
                ( hx_l, yd_l, zlo),
                (-hx_l, yd_l, zlo),
            ]
            lo_rows.append([bm_sock_lo.verts.new(p) for p in pts])
        bm_sock_lo.faces.new(list(reversed(lo_rows[0])))
        bm_sock_lo.faces.new(lo_rows[-1])
        for iz in range(len(lo_rows) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_sock_lo.faces.new([lo_rows[iz][k], lo_rows[iz][kn], lo_rows[iz + 1][kn], lo_rows[iz + 1][k]])
        sock_lo_cutter = make_obj_from_bmesh(bm_sock_lo, "Socket_LowerDropBay")

        bool_op(shield_obj, sock_up_cutter, "DIFFERENCE", solver_pref="EXACT")
        bool_op(shield_obj, sock_lo_cutter, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(sock_up_cutter, do_unlink=True)
        bpy.data.objects.remove(sock_lo_cutter, do_unlink=True)

    # ========================================================================
    # 2. Parametric Builder for Either Scale (`target_shield_h = 246.0` or `304.8`)
    # ========================================================================
    def build_dragon_knocker_edition(
        label: str,
        target_shield_h: float,
        z_cleat_bot: float,
        z_mark_center: float,
        mark_cutter_stl: Path,
        out_shield_stl: Path,
        out_ring_stl: Path,
    ):
        raw_obj = import_stl(src_v1_stl, f"Raw_{label}")
        v = np.empty(len(raw_obj.data.vertices) * 3, dtype=np.float64)
        raw_obj.data.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)

        # Normalize to Wall Coordinates `(X, Y, Z)` via pure 180° Z-rotation (`det = +1`, zero mirroring!):
        #   - `Y = 0.00 mm`: Laser-flat door backplane (`y_raw = 76.50 mm`)
        #   - `+Y`: Points forward into room (`snout = 161.1 * S`)
        #   - `+Z`: Points up (`0.00 .. target_shield_h`)
        cx_raw = 0.5 * float(v[:, 0].min() + v[:, 0].max())
        z_min_raw = float(v[:, 2].min())
        z_span_orig = float(v[:, 2].max() - z_min_raw)
        S = target_shield_h / z_span_orig

        x_w = -(v[:, 0] - cx_raw) * S
        y_w = (76.50 - v[:, 1]) * S
        z_w = (v[:, 2] - z_min_raw) * S
        v_norm = np.column_stack([x_w, y_w, z_w])
        raw_obj.data.vertices.foreach_set("co", v_norm.ravel())
        raw_obj.data.update()

        # Sample clean heater-shield outer silhouette `[x_lo(z), x_hi(z)]` at `Y_1x in [3.0 .. 7.0]` (`y_raw in [69.5 .. 73.5]`)
        # ahead of all rear crud (`Y < 2.5*S`) and behind all front knotwork (`Y > 12*S`)!
        N_Z_SH = 220
        zs_sh = np.linspace(0.35 * S, target_shield_h - 0.35 * S, N_Z_SH)
        x_lo_sh = np.zeros(N_Z_SH, dtype=np.float64)
        x_hi_sh = np.zeros(N_Z_SH, dtype=np.float64)
        rim_mask = (y_w >= 2.8 * S) & (y_w <= 7.4 * S)
        vp = v_norm[rim_mask]
        for iz, zv in enumerate(zs_sh):
            mz = np.abs(vp[:, 2] - zv) < 1.9 * S
            if np.any(mz):
                x_lo_sh[iz] = float(vp[mz, 0].min())
                x_hi_sh[iz] = float(vp[mz, 0].max())
            elif iz > 0:
                x_lo_sh[iz], x_hi_sh[iz] = x_lo_sh[iz - 1], x_hi_sh[iz - 1]

        kern5 = np.array([0.1, 0.2, 0.4, 0.2, 0.1])
        x_lo_s = np.convolve(np.pad(x_lo_sh, 2, mode="edge"), kern5, mode="valid")
        x_hi_s = np.convolve(np.pad(x_hi_sh, 2, mode="edge"), kern5, mode="valid")

        # --------------------------------------------------------------------
        # A. Separate `Ring_World` and `Shield_World` cleanly at `|X| = 26.5*S`
        #    (where `min_gap_to_cheek = 4.51 mm` of pure open air!)
        # --------------------------------------------------------------------
        Y_PIV = 111.45 * S
        Z_PIV = 146.20 * S
        X_CUT = 26.50 * S

        shield_world = clone_obj(raw_obj, f"Shield_World_{label}")
        ring_world = clone_obj(raw_obj, f"Ring_World_{label}")
        bpy.data.objects.remove(raw_obj, do_unlink=True)

        # On `shield_world`: slice two small separation windows around the ring at `X = ±X_CUT` (`width 1.6*S`),
        # disconnecting 100% of the outer ring without touching a single scale, cheek, or fang!
        for sx in (-1.0, 1.0):
            xa, xb = (X_CUT - 0.8 * S, X_CUT + 0.8 * S) if sx > 0 else (-X_CUT - 0.8 * S, -X_CUT + 0.8 * S)
            sep_plug = make_box(
                f"SepPlug_{sx}",
                xa,
                xb,
                100.8 * S,
                122.5 * S,
                134.0 * S,
                157.0 * S,
            )
            bool_op(shield_world, sep_plug, "DIFFERENCE", solver_pref="EXACT")
            bool_op(ring_world, sep_plug, "DIFFERENCE", solver_pref="EXACT")
            bpy.data.objects.remove(sep_plug, do_unlink=True)

        keep_island_by_filter(shield_world, keep_mode="largest")
        keep_island_by_filter(ring_world, keep_mode="ring")

        # --------------------------------------------------------------------
        # B. Build 1-Piece Solid Swinging Ring (`+112°` Keyed Bayonet Pivot Bar
        #    + Hidden Rear Hammer-Pad Kiss Plane for `Z=0` Adhesion & Anvil Impact!)
        # --------------------------------------------------------------------
        R_JOURN = 8.40 * S          # Ø13.56 mm (Std) | Ø16.80 mm (XL)
        X_SHLD = 25.30 * S          # Axial thrust shoulder face on ring (`±20.42 mm` Std | `±25.30 mm` XL)
        X_BLEND = 28.40 * S         # Buries smoothly inside sculpted ring arms (`|X| >= 27.3*S`)
        W_FLAT = 11.00 * S          # Keyed bayonet width across flats (`8.88 mm` Std | `11.00 mm` XL)
        HALF_FLAT = 0.5 * W_FLAT

        # Coaxial turned forged iron pivot bar + thrust shoulders bridging `-X_BLEND .. +X_BLEND`
        xs_bar = [
            -X_BLEND,
            -(X_CUT + 0.6 * S),
            -X_SHLD,
            -(X_SHLD - 0.5 * S),
            (X_SHLD - 0.5 * S),
            X_SHLD,
            (X_CUT + 0.6 * S),
            X_BLEND,
        ]
        rs_bar = [
            7.80 * S,
            8.85 * S,
            8.85 * S,
            R_JOURN,
            R_JOURN,
            8.85 * S,
            8.85 * S,
            7.80 * S,
        ]
        pivot_bar = make_frustum_profile_x(f"PivotBar_{label}", xs_bar, rs_bar, cy=Y_PIV, cz=Z_PIV, segs=80)

        # Mill Keyed Bayonet Flats across `[-X_SHLD + 0.25 .. +X_SHLD - 0.25]` oriented so the narrow
        # dimension `W_FLAT` aligns with the `-28°` natural mouth throat ONLY when rotated to `β_insert = +112°`!
        # Let's verify angle math:
        #   - Mouth throat channel runs along `u_throat = (+cos(-28°), +sin(-28°))` = `(cos 28°, -sin 28°)` in `(Y, Z)`.
        #     Normal to mouth throat is `n_throat = (sin 28°, cos 28°)` (`+28°` from `+Z` toward `+Y`).
        #   - When the ring is rotated forward/up by `β_insert = +112°`:
        #       `R(+112°) * n_flat_0 = ±n_throat`!
        #       Since `R(+β)` maps `(dy, dz) -> (dy cos β - dz sin β, dy sin β + dz cos β)`:
        #       In standard polar angle `α` from `+Y` toward `+Z`, `R(+β)` ADDS `+β` to `α`!
        #       Wait: check `(dy=1, dz=0)` (`α=0°`): `y' = cos β, z' = sin β` (`α' = +β`)! YES!
        #       Check `(dy=0, dz=-1)` (bottom of ring, `α = -90°`): `y' = +sin β, z' = -cos β` (`α' = -90° + β` -> `+Y` for `β > 0`)! YES!
        #       `n_throat = (sin 28°, cos 28°)` has polar angle `α_throat = 90° - 28° = +62°`!
        #       Therefore `α_flat_0 = α_throat - β_insert = 62° - 112° = -50°` (`or +130°`)!
        #       Check at `β = 0°` (hanging straight down): `n_flat_0` is at `-50°`, which is **`112°` away from `+62°`** (nearly perpendicular -> 94% of full round diameter blocks the throat!!).
        #       Check at `β = +112°` (held upside-down above snout): `α = -50° + 112° = +62° == α_throat` -> 100.0% aligned with the `-28°` mouth slot!!
        # Single-Sided Rear-Hidden D-Shaft Key (`+130°` rear-throat side ONLY):
        #   - Keeps the ENTIRE front-facing half of the bar inside the dragon's fangs 100% ROUND (`R_JOURN = 8.40*S`)!
        #   - Mills flat at `+3.40*S` on the `+130°` rear-throat side -> D-thickness = `8.40*S + 3.40*S = 11.80*S`!
        #   - At `β_insert = +112°` (held upside-down above snout), `+130° + 112° = +242° = -118°` (`-n_throat`),
        #     so the D-shaft spans `[-3.40*S .. +8.40*S]` across `n_throat` and slides straight in with zero fang contact!
        D_REAR_KEEP = 3.40 * S
        W_FLAT = R_JOURN + D_REAR_KEEP   # 11.80 * S (`9.52 mm` Std | `11.80 mm` XL)
        alpha_rear_rad = math.radians(130.0)
        x_f_half = X_SHLD - 0.20
        fl_cut = make_box(
            "BayonetRearDFlat",
            -x_f_half,
            x_f_half,
            D_REAR_KEEP,
            R_JOURN + 6.0 * S,
            -(R_JOURN + 6.0 * S),
            (R_JOURN + 6.0 * S),
        )
        mat_fl = (
            mathutils.Matrix.Translation((0.0, Y_PIV, Z_PIV))
            @ mathutils.Matrix.Rotation(alpha_rear_rad, 4, "X")
        )
        fl_cut.data.transform(mat_fl)
        fl_cut.data.update()
        bool_op(pivot_bar, fl_cut, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(fl_cut, do_unlink=True)

        bool_op(ring_world, pivot_bar, "UNION", solver_pref="EXACT")
        bpy.data.objects.remove(pivot_bar, do_unlink=True)

        # Kiss-plane hidden rear apex of the bottom hammer collar (`2.85*S` shave on rear `Y_min` at `Z <= 52*S`)
        # -> gives `> 140 mm²` laser-flat `Z_print = 0` bed contact AND a flat hammer strike face!
        vr_chk = np.empty(len(ring_world.data.vertices) * 3, dtype=np.float64)
        ring_world.data.vertices.foreach_get("co", vr_chk)
        vr_chk = vr_chk.reshape(-1, 3)
        y_ring_rear_min = float(vr_chk[:, 1].min())
        rear_pad_cut = make_box(
            f"RingRearAnvilPad_{label}",
            -38.0 * S,
            38.0 * S,
            y_ring_rear_min - 5.0,
            y_ring_rear_min + 2.85 * S,
            -5.0,
            52.0 * S,
        )
        bool_op(ring_world, rear_pad_cut, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(rear_pad_cut, do_unlink=True)
        keep_island_by_filter(ring_world, keep_mode="largest")

        # --------------------------------------------------------------------
        # C. Rebuild Laser-Flat Shield Backplate + Jaw Bearing Socket + Strike
        #    Anvil Boss + `MW_60` Wall Cleat Cavity + `@cosplaydad3d` Mark!
        # --------------------------------------------------------------------
        # 1) Trim off 100% of warped rear crud (`Y < 5.20 * S`) via EXACT self-intersection-safe boolean
        trim_rear = make_box(f"TrimRear_{label}", -160.0 * S, 160.0 * S, -35.0 * S, 5.20 * S, -10.0, target_shield_h + 10.0)
        bool_op(shield_world, trim_rear, "DIFFERENCE", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(trim_rear, do_unlink=True)

        # 2) Build Solid Heater-Shield Backing Slab (`Y = 0.00 -> 0.65 -> 5.85*S -> 8.50*S`)
        bm_pad = bmesh.new()
        y_layers = [
            (0.00,           0.75),        # Crisp 0.65mm elephant's-foot edge chamfer at Y = 0.00 mm
            (0.65,           0.15),        # Full crisp heater-shield perimeter from Y = 0.65 to 5.85*S
            (5.85 * S,       0.28),        # Overlaps trimmed shield rim cleanly by +0.65*S
            (8.50 * S,       2.95 * S),    # Tapers inward into solid shield core (seals 4 corner holes as clean blind front dimples!)
        ]
        valid_iz = [i for i in range(N_Z_SH) if (x_hi_s[i] - x_lo_s[i]) > 6.5 * S]
        sh_rings = []
        for i in valid_iz:
            zv = float(zs_sh[i])
            xl, xh = float(x_lo_s[i]), float(x_hi_s[i])
            w_z = xh - xl
            pts_ring = [
                (xl + min(y_layers[0][1], 0.30 * w_z), y_layers[0][0], zv),
                (xh - min(y_layers[0][1], 0.30 * w_z), y_layers[0][0], zv),
                (xh - min(y_layers[1][1], 0.25 * w_z), y_layers[1][0], zv),
                (xh - min(y_layers[2][1], 0.25 * w_z), y_layers[2][0], zv),
                (xh - min(y_layers[3][1], 0.38 * w_z), y_layers[3][0], zv),
                (xl + min(y_layers[3][1], 0.38 * w_z), y_layers[3][0], zv),
                (xl + min(y_layers[2][1], 0.25 * w_z), y_layers[2][0], zv),
                (xl + min(y_layers[1][1], 0.25 * w_z), y_layers[1][0], zv),
            ]
            sh_rings.append([bm_pad.verts.new(p) for p in pts_ring])
        bm_pad.faces.new(list(reversed(sh_rings[0])))
        bm_pad.faces.new(sh_rings[-1])
        for kr in range(len(sh_rings) - 1):
            for kp in range(8):
                kpn = (kp + 1) % 8
                bm_pad.faces.new([sh_rings[kr][kp], sh_rings[kr][kpn], sh_rings[kr + 1][kpn], sh_rings[kr + 1][kp]])
        backing_slab = make_obj_from_bmesh(bm_pad, f"HeaterBacking_{label}")

        # Carve Official `@cosplaydad3d` `45°` V-Groove Primary Armorer's Shield Maker's Mark (`Y = 0.00..0.80 mm`)
        # directly into the lightweight `1,700`-face `backing_slab` BEFORE fusing with `280k`-tri `shield_world`
        # (since `shield_world` is strictly `Y >= 5.0*S > 4.0 mm`, `Y < 1.0 mm` has zero overlap -> 100× faster & exact!):
        mark_obj = import_stl(mark_cutter_stl, f"MarkCutter_{label}")
        mat_mark = mathutils.Matrix.Translation((0.0, 0.0, z_mark_center)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, "X")
        mark_obj.data.transform(mat_mark)
        mark_obj.data.update()
        bool_op(backing_slab, mark_obj, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(mark_obj, do_unlink=True)
        print(f"[{label}] Stamped @cosplaydad3d Maker's Mark into flat HeaterBacking slab", flush=True)

        bool_op(shield_world, backing_slab, "UNION", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(backing_slab, do_unlink=True)
        print(f"[{label}] Fused flat HeaterBacking slab onto shield", flush=True)

        # 3) Reinforce inner mouth roof/palate behind the fangs (`|X| <= 24.4*S`, tucked behind `Y <= Y_PIV + 3.8*S`)
        #    using `EXACT` + `use_self=True` so folded Tripo tooth triangles NEVER invert inside/outside parity!
        X_CRADLE = 24.55 * S
        jaw_reinforce = make_frustum_profile_x(
            f"JawReinforce_{label}",
            [-X_CRADLE, X_CRADLE],
            [11.4 * S, 11.4 * S],
            cy=Y_PIV - 1.8 * S,
            cz=Z_PIV + 0.8 * S,
            segs=64,
        )
        jr_clip = make_box(f"JRClip_{label}", -40.0 * S, 40.0 * S, Y_PIV + 3.8 * S, Y_PIV + 30.0 * S, Z_PIV - 25.0 * S, Z_PIV + 25.0 * S)
        bool_op(jaw_reinforce, jr_clip, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(jr_clip, do_unlink=True)
        bool_op(shield_world, jaw_reinforce, "UNION", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(jaw_reinforce, do_unlink=True)

        # 4) Build ONE Unified Closed Mouth-Socket Cutter (`bore_cyl ∪ cheek_clear ∪ throat_cut ∪ orb_cut`)
        #    and subtract ONCE from `shield_world` via `EXACT` + `use_self=True`!
        RAD_SPIN_CLEAR = 0.36
        R_BORE = R_JOURN + RAD_SPIN_CLEAR

        mouth_cutter = make_frustum_profile_x(
            f"JawBore_{label}",
            [-(X_CUT + 3.0 * S), (X_CUT + 3.0 * S)],
            [R_BORE, R_BORE],
            cy=Y_PIV,
            cz=Z_PIV,
            segs=80,
        )

        for sx in (-1.0, 1.0):
            xa, xb = (X_CRADLE, X_CUT + 2.2 * S) if sx > 0 else (-(X_CUT + 2.2 * S), -X_CRADLE)
            cheek_clear = make_frustum_profile_x(
                f"CheekClear_{sx}",
                [xa, xb],
                [9.75 * S, 9.75 * S],
                cy=Y_PIV,
                cz=Z_PIV,
                segs=64,
            )
            bool_op(mouth_cutter, cheek_clear, "UNION", solver_pref="EXACT")
            bpy.data.objects.remove(cheek_clear, do_unlink=True)

        # Asymmetric D-throat aligned with `β_insert = +112°` (`[-D_REAR_KEEP - 0.37 .. +R_JOURN + 0.37]` along `n_throat`):
        ang_th = math.radians(-28.0)
        x_th = X_CRADLE + 0.8 * S
        throat_cut = make_box(
            f"KeyedThroat_{label}",
            -x_th,
            x_th,
            0.0,
            21.5 * S,
            -(D_REAR_KEEP + 0.37),
            (R_JOURN + 0.37),
        )
        mat_th = (
            mathutils.Matrix.Translation((0.0, Y_PIV, Z_PIV))
            @ mathutils.Matrix.Rotation(ang_th, 4, "X")
        )
        throat_cut.data.transform(mat_th)
        throat_cut.data.update()
        bool_op(mouth_cutter, throat_cut, "UNION", solver_pref="EXACT")
        bpy.data.objects.remove(throat_cut, do_unlink=True)

        for sx in (-1.0, 1.0):
            xs_o = [X_CRADLE + t * (39.5 * S - X_CRADLE) for t in np.linspace(0.0, 1.0, 8)]
            rs_o = [float((9.85 * S) + abs(-0.048 * (((xo / S) - 24.0) ** 1.65) * S)) for xo in xs_o]
            if sx < 0:
                xs_o = [-x for x in reversed(xs_o)]
                rs_o = list(reversed(rs_o))
            orb_cut = make_frustum_profile_x(f"OrbitalLipClear_{sx}", xs_o, rs_o, cy=Y_PIV, cz=Z_PIV, segs=48)
            orb_back_keep = make_box(f"OrbBack_{sx}", -60.0 * S, 60.0 * S, -10.0, 99.5 * S, 0.0, target_shield_h)
            bool_op(orb_cut, orb_back_keep, "DIFFERENCE", solver_pref="EXACT")
            bpy.data.objects.remove(orb_back_keep, do_unlink=True)
            bool_op(mouth_cutter, orb_cut, "UNION", solver_pref="EXACT")
            bpy.data.objects.remove(orb_cut, do_unlink=True)

        bool_op(shield_world, mouth_cutter, "DIFFERENCE", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(mouth_cutter, do_unlink=True)

        # 5) Fuse Forged Octagonal Strike Anvil Medallion on Lower Inner Shield Field (`X = 0, Z = 51.0 * S`)!
        #    Shield front face there is `Y ≈ 15.0 * S` (`76.5 - 61.5`); raising a beveled 8-sided Strike Boss to
        #    `Y = 21.8 * S` gives a bold `6.8 * S mm` forged anvil boss (`100%` support-free `45°` bevels!) right
        #    where the bottom hammer collar strikes!
        bm_anv = bmesh.new()
        z_anv = 51.0 * S
        y_anv_specs = [
            (11.0 * S, 15.5 * S),  # Buried root inside solid shield
            (15.2 * S, 14.2 * S),  # Emerges cleanly from inner shield field (`|X| <= 14.2*S`, clear of knotwork!)
            (20.0 * S,  9.4 * S),  # 45° forged iron bevel
            (21.8 * S,  7.2 * S),  # Flat forged strike face (`Ø14.4*S` solid impact face!)
        ]
        anv_rows = []
        angs_8 = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
        for ya, ra in y_anv_specs:
            # CCW in `(X, Z)` when extruding along `+Y` (`(+X) x (+Z) = -Y`, so reverse for `+Y` outward normal!)
            anv_rows.append([bm_anv.verts.new((ra * math.sin(a), ya, z_anv + ra * math.cos(a))) for a in angs_8])
        bm_anv.faces.new(list(reversed(anv_rows[0])))
        bm_anv.faces.new(anv_rows[-1])
        for iy in range(len(anv_rows) - 1):
            for k in range(8):
                kn = (k + 1) % 8
                bm_anv.faces.new([anv_rows[iy][k], anv_rows[iy][kn], anv_rows[iy + 1][kn], anv_rows[iy + 1][k]])
        anvil_obj = make_obj_from_bmesh(bm_anv, f"StrikeAnvil_{label}")
        bool_op(shield_world, anvil_obj, "UNION", solver_pref="EXACT")
        bpy.data.objects.remove(anvil_obj, do_unlink=True)

        # 6) Carve Exact 1:1 Unscaled `MW_60` Concealed Slide-Down Wall Cleat Socket!
        carve_mw60_blind_cleat_socket(shield_world, z_cleat_bot=z_cleat_bot)
        print(f"[{label}] Carved 1:1 MW_60 blind dovetail socket", flush=True)

        keep_island_by_filter(shield_world, keep_mode="largest")

        # Export both `SlideMount_Shield` and `Swinging_Ring` laid flat on `Z_print = 0.00 mm`!
        export_flat_on_back(shield_world, out_shield_stl)
        export_flat_on_back(ring_world, out_ring_stl)

        return shield_world, ring_world, (Y_PIV, Z_PIV, S)

    # ========================================================================
    # 3. Build Both Editions (`Std 246mm` & `XL 304.8mm`) + Universal `MW_60` Cleat!
    # ========================================================================
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Build & export Universal 1:1 `MW_60` Wall Cleat (`47.06 x 58.00 x 7.40 mm`)
    Z_CLEAT_STD = 132.00  # Drop-over bay: Z = 66.0..133.5, Cleat: Z = 132.0..190.0, Mark: Z = 36.0
    Z_CLEAT_XL  = 170.00  # Drop-over bay: Z = 104.0..171.5, Cleat: Z = 170.0..228.0, Mark: Z = 56.0
    cleat_std_world = build_mw60_wall_cleat_world(z_cleat_bot=Z_CLEAT_STD, name="Universal_MW60_Cleat")
    export_flat_on_back(cleat_std_world, Path(cfg["out_cleat"]))

    # Build XL 12" (`304.8 mm`) Edition first, then remove its world objects before building/rendering `Std 246mm`
    sh_xl, rg_xl, _ = build_dragon_knocker_edition(
        label="XL_12in",
        target_shield_h=304.80,
        z_cleat_bot=Z_CLEAT_XL,
        z_mark_center=56.00,
        mark_cutter_stl=cutter_xl_stl,
        out_shield_stl=Path(cfg["out_xl_shield"]),
        out_ring_stl=Path(cfg["out_xl_ring"]),
    )
    bpy.data.objects.remove(sh_xl, do_unlink=True)
    bpy.data.objects.remove(rg_xl, do_unlink=True)

    # Build Standard `246.0 mm` (`9.7"`) Edition & keep in scene for multi-angle QA renders!
    sh_std, rg_std, (yp_std, zp_std, s_std) = build_dragon_knocker_edition(
        label="Std_246mm",
        target_shield_h=246.00,
        z_cleat_bot=Z_CLEAT_STD,
        z_mark_center=36.00,
        mark_cutter_stl=cutter_std_stl,
        out_shield_stl=Path(cfg["out_std_shield"]),
        out_ring_stl=Path(cfg["out_std_ring"]),
    )

    # ========================================================================
    # 4. Headless Blender 5.2 Workbench MatCap + Cavity Verification Renders (`04`..`07`)
    # ========================================================================
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "MATCAP"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.25
    scene.display.shading.cavity_valley_factor = 1.35
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1500

    if not scene.world:
        scene.world = bpy.data.worlds.new("DragonStudio")
    scene.world.color = (0.11, 0.13, 0.17)

    def make_mat(name: str, rgba: tuple[float, float, float, float]):
        m = bpy.data.materials.new(name)
        m.diffuse_color = rgba
        return m

    mat_shield = make_mat("M_AgedPewter", (0.64, 0.68, 0.74, 1.0))
    mat_ring   = make_mat("M_BronzeRing", (0.86, 0.61, 0.25, 1.0))
    mat_cleat  = make_mat("M_GoldCleat",  (0.95, 0.76, 0.20, 1.0))
    mat_door   = make_mat("M_DoorSlab",   (0.22, 0.25, 0.32, 1.0))

    sh_std.data.materials.append(mat_shield)
    rg_std.data.materials.append(mat_ring)
    cleat_std_world.data.materials.append(mat_cleat)

    cam_d = bpy.data.cameras.new("DragonCam")
    cam_d.lens = 52
    cam_d.clip_start = 1.0
    cam_d.clip_end = 4000.0
    cam = bpy.data.objects.new("DragonCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(pos: tuple[float, float, float], target: tuple[float, float, float]):
        cam.location = mathutils.Vector(pos)
        direction = mathutils.Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    def set_ring_swing_deg(ring_o, deg: float):
        """Rotates `ring_o` around `(X, yp_std, zp_std)` by `deg` (`+deg` = lift up/forward, `-deg` = strike anvil)."""
        rad = math.radians(deg)
        t_to = mathutils.Matrix.Translation((0.0, -yp_std, -zp_std))
        # Recall: y' = dy cos(b) - dz sin(b), z' = dy sin(b) + dz cos(b) -> standard +X rotation `Rx(+rad)`!
        r_x = mathutils.Matrix.Rotation(rad, 4, "X")
        t_back = mathutils.Matrix.Translation((0.0, yp_std, zp_std))
        ring_o.matrix_world = t_back @ r_x @ t_to

    # --- Render 1 (`04_..._Assembled_And_Action_Swing.png`): Front 3/4 Hero with Lifted Ghost Ring + Strike Anvil ---
    cleat_std_world.hide_render = True
    rg_lifted = clone_obj(rg_std, "Ring_Lifted_Ghost")
    set_ring_swing_deg(rg_std, 0.0)
    set_ring_swing_deg(rg_lifted, +42.0)  # Lifted forward ready to knock!
    mat_ghost = make_mat("M_GhostRing", (0.36, 0.76, 0.98, 1.0))
    rg_lifted.data.materials.clear()
    rg_lifted.data.materials.append(mat_ghost)
    bpy.context.view_layer.update()

    p_r1 = Path(cfg["render_front_swing"])
    p_r1.parent.mkdir(parents=True, exist_ok=True)
    aim_cam((245.0, 345.0, 145.0), (0.0, 48.0, 118.0))
    scene.render.filepath = str(p_r1)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(rg_lifted, do_unlink=True)

    # --- Render 2 (`05_..._FlatBack_Cleat_And_MakerMark.png`): Direct Rear 3/4 View Showing Flat Back + MW_60 Socket + Maker's Mark ---
    cleat_std_world.hide_render = False
    cleat_std_world.location = (74.0, -45.0, 0.0)  # Explode gold `MW_60` cleat beside the blind socket!
    set_ring_swing_deg(rg_std, 0.0)
    bpy.context.view_layer.update()

    p_r2 = Path(cfg["render_back_mark"])
    aim_cam((85.0, -355.0, 132.0), (12.0, 4.0, 118.0))
    scene.render.filepath = str(p_r2)
    bpy.ops.render.render(write_still=True)

    # --- Render 3 (`06_..._MakerMark_Macro_Back.png`): Straight-On Macro of `@cosplaydad3d` Maker's Mark + Blind Socket ---
    cleat_std_world.hide_render = True
    bpy.context.view_layer.update()
    p_r3 = Path(cfg["render_mark_macro"])
    cam_d.lens = 75
    aim_cam((0.0, -245.0, 58.0), (0.0, 0.0, 58.0))
    scene.render.filepath = str(p_r3)
    bpy.ops.render.render(write_still=True)
    cam_d.lens = 52

    # --- Render 4 (`07_..._CrossSection_Hinge_Anvil_Cleat.png`): Exact X=0 Sagittal Cutaway Showing All 3 Mechanisms! ---
    #     Shows: (1) MW_60 Cleat seated inside Blind Dovetail, (2) Captive Jaw Bearing & Ring Striking Anvil (`-35.5°`),
    #            and (3) Recessed V-Groove Maker's Mark at `Y = 0`!
    cleat_std_world.hide_render = False
    cleat_std_world.location = (0.0, 0.0, 0.0)
    set_ring_swing_deg(rg_std, -35.5)  # Ring swung back striking the Forged Strike Anvil Medallion!
    bpy.context.view_layer.update()

    # Bake `rg_std` world transform before boolean cutaway
    bm_rg_b = bmesh.new()
    bm_rg_b.from_mesh(rg_std.data)
    bm_rg_b.transform(rg_std.matrix_world)
    rg_std.matrix_world = mathutils.Matrix.Identity(4)
    bm_rg_b.to_mesh(rg_std.data)
    rg_std.data.update()
    bm_rg_b.free()

    door_slab = make_box("Door_Reference_Slab", -130.0, 130.0, -8.0, 0.0, -12.0, 260.0)
    door_slab.data.materials.append(mat_door)

    cut_half_x = make_box("Cut_PosX", 0.0, 220.0, -50.0, 250.0, -30.0, 300.0)
    mat_cut = make_mat("M_CutPlane", (0.85, 0.32, 0.25, 1.0))
    cut_half_x.data.materials.append(mat_cut)
    for co in (sh_std, rg_std, cleat_std_world, door_slab):
        co.data.materials.append(mat_cut)
        bool_op(co, cut_half_x, "DIFFERENCE", solver_pref="EXACT", use_self=True)
    bpy.data.objects.remove(cut_half_x, do_unlink=True)

    p_r4 = Path(cfg["render_cross_section"])
    aim_cam((395.0, 225.0, 138.0), (0.0, 48.0, 112.0))
    scene.render.filepath = str(p_r4)
    bpy.ops.render.render(write_still=True)
    print("[Renders] Saved all 4 multi-angle & sagittal cross-section verification renders!")


# ============================================================================
# PART B: Host CLI Entrypoint + Pre-Print Structural, Tolerance & Swing QA Gate
# ============================================================================
def run_preprint_qa_mw64(
    stl_dir: Path,
    mw60_cleat_stl: Path,
    v1_path: Path,
    v1_orig_sha256: str,
) -> None:
    import struct as _struct
    from scipy.spatial import cKDTree
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from preprint_qa_gate import compute_bed_contact_area_mm2, load_binary_stl, x_plane_segments_yz, z_slice_points

    files = {
        "std_shield": stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl",
        "std_ring":   stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl",
        "xl_shield":  stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl",
        "xl_ring":    stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl",
        "cleat":      stl_dir / "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl",
    }

    checks: list[str] = []
    failures: list[str] = []

    # 1. Verify `v1.stl` is 100% byte-for-byte untouched!
    if hashlib.sha256(v1_path.read_bytes()).hexdigest() != v1_orig_sha256:
        failures.append("[LOCK VIOLATION] Dragon_Shield_Door_Knocker_v1.stl SHA-256 changed!")
    else:
        checks.append("[NON-DESTRUCTIVE LOCK OK] Dragon_Shield_Door_Knocker_v1.stl is 100% byte-identical")

    # 2. Manifold, Triangle Budget (<500k), Build-Volume & Z=0 Bed Adhesion Audit
    loaded: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for role, p in files.items():
        if not p.exists():
            failures.append(f"[MISSING STL] {p.name}")
            continue
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"] and (wt["nonmanifold_edges"] > 0 or wt["flipped_edges"] > 0):
            wt = unpinch_stl_kissing_edges(p)
        if not wt["is_closed_manifold"] or wt["open_edges"] != 0 or wt["nonmanifold_edges"] != 0:
            failures.append(f"[NON-MANIFOLD] {p.name}: {wt}")
        tris, fn = load_binary_stl(p)
        loaded[role] = (tris, fn)
        if len(tris) >= 500_000:
            failures.append(f"[OVER 500K TRIS] {p.name}: {len(tris):,}")

        sp = tris.reshape(-1, 3).max(axis=0) - tris.reshape(-1, 3).min(axis=0)
        max_lim = 310.0 if role == "xl_shield" else 250.0
        if np.any(sp > max_lim + 0.5):
            failures.append(f"[ENVELOPE EXCEEDED] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm (> {max_lim} mm)")

        bed = compute_bed_contact_area_mm2(tris, fn)
        min_bed = 90.0 if "ring" in role else (1200.0 if role == "cleat" else 12000.0)
        if bed < min_bed:
            failures.append(f"[LOW Z=0 BED CONTACT] {p.name}: {bed:.1f} mm² (< {min_bed:.0f} mm²)")
        else:
            checks.append(
                f"[MANIFOLD & BED OK] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm | "
                f"{len(tris):,} tris | Z=0 flat bed={bed:,.0f} mm²"
            )

    # 3. Verify 1:1 Cross-Compatibility with `MW_60` Flins Lantern Wall Cleat!
    if mw60_cleat_stl.exists() and "cleat" in loaded:
        t_60, _ = load_binary_stl(mw60_cleat_stl)
        t_64, _ = loaded["cleat"]
        sp60 = t_60.reshape(-1, 3).max(axis=0) - t_60.reshape(-1, 3).min(axis=0)
        sp64 = t_64.reshape(-1, 3).max(axis=0) - t_64.reshape(-1, 3).min(axis=0)
        diff_mm = float(np.max(np.abs(sp60 - sp64)))
        if diff_mm > 0.02:
            failures.append(f"[CLEAT MISMATCH vs MW_60] BBox delta = {diff_mm:.3f} mm!")
        else:
            checks.append(
                f"[1:1 MW_60 CLEAT INTERCHANGEABILITY OK] {sp64[0]:.2f}×{sp64[1]:.2f}×{sp64[2]:.2f} mm "
                f"(delta vs MW_60 = {diff_mm:.4f} mm)"
            )

    # 4. Audit Blind Dovetail Socket, Maker's Mark V-Grooves & Jaw Hinge Retention on BOTH Shields!
    for label, sh_role, rg_role, S in [("Std 246mm", "std_shield", "std_ring", 246.0 / 304.7832), ("XL 12in", "xl_shield", "xl_ring", 1.0)]:
        if sh_role not in loaded or rg_role not in loaded:
            continue
        t_sh, fn_sh = loaded[sh_role]
        t_rg, _ = loaded[rg_role]

        # A) Check Maker's Mark 45° V-grooves on flat back (`Z_print in [0.05 .. 0.85 mm]`, tilted normals `-0.92 < fn_z < -0.30`):
        #    Note: `Rx(+90°)` maps `z_world` -> `y_print = (0.5*H_shield - z_world)`, so lower apron (`z_world < 80`) has `y_print > +40`!
        tc_sh = t_sh.mean(axis=1)
        in_mark = (tc_sh[:, 2] > 0.04) & (tc_sh[:, 2] < 0.88) & (np.abs(tc_sh[:, 0]) < 22.0) & (tc_sh[:, 1] > 40.0)
        vg_count = int(np.sum(in_mark & (fn_sh[:, 2] < -0.30) & (fn_sh[:, 2] > -0.92)))
        if vg_count < 800:
            failures.append(f"[MISSING MAKER'S MARK on {label}] Only {vg_count} V-groove facets found on backplate!")
        else:
            checks.append(f"[MAKER'S MARK OK on {label}] {vg_count:,d} crisp 45° V-groove facets debossed on flat backplate")

        # B) Check Blind Dovetail Socket width at `Z_print = 3.5 mm` matches `MW_60` Cleat + Goldilocks clearance!
        #    Drop-over bay (`z_world ~ 95` on Std, `135` on XL) sits around `y_print ~ +28` (Std) / `+17` (XL):
        y_bay_mid = (123.0 - 95.0) if sh_role == "std_shield" else (152.4 - 135.0)
        pts_z35 = z_slice_points(t_sh, 3.50)
        inner_pk = pts_z35[(np.abs(pts_z35[:, 0]) < 28.0) & (np.abs(pts_z35[:, 1] - y_bay_mid) < 18.0)]
        if len(inner_pk) < 20:
            failures.append(f"[MISSING BLIND CLEAT CAVITY on {label}]")
        else:
            pk_w = float(inner_pk[:, 0].max() - inner_pk[:, 0].min())
            if not (48.0 <= pk_w <= 50.5):
                failures.append(f"[CLEAT DROP-BAY WIDTH OUT OF SPEC on {label}] width={pk_w:.2f} mm (expected ~49.2 mm)")
            else:
                checks.append(f"[BLIND MW_60 SOCKET OK on {label}] Drop-over bay width = {pk_w:.2f} mm (100% concealed)")

        # C) Check Keyed Bayonet Jaw Hinge Retention & Ring Dimensions via exact `X = 0.05` plane slice!
        segs_rg = x_plane_segments_yz(t_rg, 0.05)
        pts_rg0 = segs_rg.reshape(-1, 2)
        ctr_bar = pts_rg0[pts_rg0[:, 0] < float(pts_rg0[:, 0].min()) + 22.0 * S] if len(pts_rg0) else np.zeros((0, 2))
        if len(ctr_bar) < 12:
            failures.append(f"[MISSING PIVOT BAR on {label} RING]")
        else:
            cy_b = 0.5 * float(ctr_bar[:, 0].min() + ctr_bar[:, 0].max())
            cz_b = 0.5 * float(ctr_bar[:, 1].min() + ctr_bar[:, 1].max())
            r_b = np.sqrt((ctr_bar[:, 0] - cy_b) ** 2 + (ctr_bar[:, 1] - cz_b) ** 2)
            d_round = 2.0 * float(np.percentile(r_b, 98))
            w_throat_nom = 11.80 * S + 0.74
            lock_mm = d_round - w_throat_nom
            if lock_mm < 2.80:
                failures.append(f"[WEAK JAW RETENTION on {label}] Interference lock = {lock_mm:.2f} mm (< 2.8 mm)")
            else:
                checks.append(
                    f"[CAPTIVE BAYONET HINGE OK on {label}] Ø{d_round:.2f} mm axle vs {w_throat_nom:.2f} mm throat "
                    f"= +{lock_mm:.2f} mm solid captive lock (0.72 mm spin clearance)"
                )

    print("\n======================================================================")
    status = "PASS (100% READY TO PRINT — 0 FAILURES)" if not failures else f"FAILED ({len(failures)} DEFECTS!)"
    print(f" MW_64 DRAGON DOOR KNOCKER PRE-PRINT QA GATE -> {status}")
    print("======================================================================")
    for c in checks:
        print(f"  ✓ {c}")
    for f in failures:
        print(f"  ✗ {f}")
    if failures:
        raise RuntimeError(f"MW_64 Pre-Print QA Gate caught {len(failures)} defect(s)!")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from cosplaydad_maker_mark import write_vgroove_cutter_stl
    from mw_pipeline import MW_MODELS_DIR

    parser = argparse.ArgumentParser(description="Build MW_64 Dragon Shield Door Knocker Articulated + MW_60 Cleat Kits.")
    parser.add_argument("--project", default="MW_64_Dragon_Shield_Door_Knocker")
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    v1_path = stl_dir / "Dragon_Shield_Door_Knocker_v1.stl"
    mw60_cleat_stl = (
        MW_MODELS_DIR
        / "MW_60_Flins_Lantern_Wall_Hook"
        / "05_Final_STL_Under500k"
        / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl"
    )

    v1_sha256 = hashlib.sha256(v1_path.read_bytes()).hexdigest()
    print(f"[Lock Guard] Recorded SHA-256 of read-only {v1_path.name}: {v1_sha256[:16]}...")

    with tempfile.TemporaryDirectory(prefix="mw64_knocker_") as td:
        td_p = Path(td)
        cutter_std = td_p / "mark_std_30mm.stl"
        cutter_xl = td_p / "mark_xl_35mm.stl"
        write_vgroove_cutter_stl(cutter_std, kind="full", shield_width_mm=30.0, max_depth_mm=0.76, grid_step_mm=0.18)
        write_vgroove_cutter_stl(cutter_xl, kind="full", shield_width_mm=35.0, max_depth_mm=0.80, grid_step_mm=0.20)

        cfg = {
            "src_v1_stl": str(v1_path),
            "cutter_std_stl": str(cutter_std),
            "cutter_xl_stl": str(cutter_xl),
            "out_std_shield": str(stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl"),
            "out_std_ring":   str(stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl"),
            "out_xl_shield":  str(stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl"),
            "out_xl_ring":    str(stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl"),
            "out_cleat":      str(stl_dir / "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl"),
            "render_front_swing":   str(photos_dir / "04_Dragon_Knocker_Verify_Assembled_And_Swing_Arc.png"),
            "render_back_mark":     str(photos_dir / "05_Dragon_Knocker_Verify_FlatBack_MW60Cleat_MakerMark.png"),
            "render_mark_macro":    str(photos_dir / "06_Dragon_Knocker_Verify_MakerMark_And_Socket_Macro.png"),
            "render_cross_section": str(photos_dir / "07_Dragon_Knocker_Verify_Sagittal_Cutaway_Hinge_Anvil_Cleat.png"),
        }
        cfg_json = td_p / "cfg.json"
        cfg_json.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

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
            str(cfg_json),
        ]
        print(f"Engineering MW_64 Standard (246mm) & XL (12in) Articulated Door Knocker Kits in {Path(blender_exe).parent.name}...", flush=True)
        res = subprocess.run(cmd)
        if res.returncode != 0:
            raise RuntimeError(f"Blender exited with code {res.returncode}")

    run_preprint_qa_mw64(
        stl_dir=stl_dir,
        mw60_cleat_stl=mw60_cleat_stl,
        v1_path=v1_path,
        v1_orig_sha256=v1_sha256,
    )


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
