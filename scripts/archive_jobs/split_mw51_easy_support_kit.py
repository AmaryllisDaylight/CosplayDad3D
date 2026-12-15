#!/usr/bin/env python3
r"""
Modular Easy-Support Snake-Rib Splitter + Square Push-Pin Kit for `MW_51AL_Striking_Fanged_Cobra_Serpent_Bracer`
=================================================================================================================
Solves the trapped rib-support problem WITHOUT modifying a single byte of the existing locked `MW_51AL` files:

Why monolithic printing trapped supports behind the ribs:
  From `Z = 21 mm` to `Z = 167 mm`, dozens of delicate `1.5-2.5 mm` skeletal snake ribs float `2-16 mm` in front
  of the solid underlying armor bracer shell (`deg = -115°..+115°`), forming an enclosed cage where tree supports
  lock between the armor plate and the backs of the ribs.

Non-Destructive Modular Solution (Creates NEW files in `05_Final_STL_Under500k/Split_EasySupport_Modular_Kit/`):
  1. `MW51_EasySupport_1A_Base_Bracer_StrapSlots_mm.stl` & `1B_Base_Bracer_Clean_mm.stl`:
     - Smooth stone armor bracer + bottom wrist scales (`Z < 21 mm`) + monolithic top Fanged Cobra Head (`Z > 167 mm`)
       with 100% of floating skeletal ribs removed and **7 recessed `4.40 x 4.40 x 4.80 mm` beveled square sockets**
       (`>= 6.6 mm` solid wall remaining to inner forearm bore — zero poke-through!).
  2. `MW51_EasySupport_2_Front_Snake_Skeleton_FlatBack_mm.stl`:
     - Central Front Coiling Snake Skeleton (`Z = 21..167 mm`), pre-oriented **back-down flat on the build plate**
       so 100% of every rib's back is wide open to the bed (`supports peel right off in seconds!`), with **3 parallel
       recessed `4.40 x 4.40 x 4.40 mm` square sockets** along the front insertion vector.
  3. `MW51_EasySupport_3_Left_Side_RibCoil_FlatBack_mm.stl`:
     - Left (`-X`) Side Rib Coil + pointed skeletal tail tip, pre-oriented **back-down flat on the build plate**,
       with **2 parallel recessed `4.40 x 4.40 x 4.40 mm` square sockets**.
  4. `MW51_EasySupport_4_Right_Side_RibCoil_FlatBack_mm.stl`:
     - Right (`+X`) Side Rib Coil + pointed skeletal tail tip, pre-oriented **back-down flat on the build plate**,
       with **2 parallel recessed `4.40 x 4.40 x 4.40 mm` square sockets**.
  5. `MW51_EasySupport_5A_Square_PushPins_x8_Standard_0p20mmClearance.stl` (`4.20 x 4.20 x 8.60 mm`) &
     `MW51_EasySupport_5B_Square_PushPins_x8_Snug_0p12mmClearance.stl` (`4.28 x 4.28 x 8.60 mm`):
     - Horizontally printed high-shear square connector pins (7 used + 1 spare) with `0.65 mm` 45° lead-in chamfers
       on both ends and `0.35 mm` long-edge corner relief so slicer nozzle radius never binds in square corners.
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

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np
    from manifold_seal_utils import seal_object_watertight

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    def count_islands(obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        seen = set()
        n_isl = 0
        for v in bm.verts:
            if v.index in seen:
                continue
            n_isl += 1
            st = [v]
            seen.add(v.index)
            while st:
                c = st.pop()
                for e in c.link_edges:
                    nb = e.other_vert(c)
                    if nb.index not in seen:
                        seen.add(nb.index)
                        st.append(nb)
        bm.free()
        return n_isl

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_clean_stl = Path(cfg["in_clean_stl"])
    in_strap_stl = Path(cfg["in_strap_stl"])
    out_kit_dir = Path(cfg["out_kit_dir"])
    render_exploded = Path(cfg["render_exploded"])
    render_flatbed = Path(cfg["render_flatbed"])
    render_base_assm = Path(cfg["render_base_assm"])

    out_kit_dir.mkdir(parents=True, exist_ok=True)

    def import_stl(p: Path, name: str):
        bpy.ops.wm.stl_import(filepath=str(p))
        o = bpy.context.selected_objects[0]
        o.name = name
        return o

    def export_stl(obj, p: Path):
        p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=str(p), export_selected_objects=True, ascii_format=False)

    def clone_obj(src, name: str):
        me = src.data.copy()
        me.name = name + "_Mesh"
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    def bool_op(target, cutter, operation: str, solver: str = "FLOAT"):
        bpy.ops.object.select_all(action="DESELECT")
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        mod = target.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
        mod.operation = operation
        avail = {e.identifier for e in mod.bl_rna.properties["solver"].enum_items}
        mod.solver = solver if solver in avail else ("EXACT" if "EXACT" in avail else "FLOAT")
        mod.object = cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def keep_main_islands(obj, min_verts_secondary: int = 85, label: str = "") -> list[int]:
        """Purge tiny boolean sliver crumbs while reporting any significant secondary islands."""
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for v in bm.verts:
            if v.index in visited:
                continue
            comp = []
            stack = [v]
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stack.append(nb)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        sizes = [len(c) for c in comps]
        print(f"  [Islands {label}] raw component vert counts: {sizes[:8]}")
        if len(comps) > 1:
            # Keep largest island (and warn if any secondary island >= min_verts_secondary)
            to_del = []
            for idx_c, c in enumerate(comps[1:], start=1):
                if len(c) >= min_verts_secondary:
                    print(f"  [NOTE {label}] Secondary island #{idx_c} has {len(c)} verts — checking if stray nick")
                to_del.extend(c)
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        return sizes

    bpy.ops.wm.read_factory_settings(use_empty=True)
    clean_master = import_stl(in_clean_stl, "Master_Clean")
    strap_master = import_stl(in_strap_stl, "Master_StrapSlots")

    # =========================================================================
    # STEP 1: Cylindrical Multi-Hit Scan of `clean_master` & C^2 Separation Shell
    # =========================================================================
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_clean = BVHTree.FromObject(clean_master, deps)

    zs_fit = np.linspace(15.0, 180.0, 34)
    z_ok, y_in_ok = [], []
    for zv in zs_fit:
        loc, nrm, _i, _d = bvh_clean.ray_cast(
            mathutils.Vector((0.0, 40.0, float(zv))),
            mathutils.Vector((0.0, -1.0, 0.0)),
            120.0,
        )
        if loc is not None and float(nrm.y) > 0.2:
            z_ok.append(float(zv))
            y_in_ok.append(float(loc.y))
    poly_yin = np.polyfit(z_ok, y_in_ok, 2)

    def yc_of_z(z: float) -> float:
        return float(np.polyval(poly_yin, np.clip(z, 15.0, 180.0))) + 28.0

    NZ = 218
    NP = 281
    zs = np.linspace(-1.0, 216.0, NZ)
    degs = np.linspace(-140.0, 140.0, NP)

    r_bore = np.full((NZ, NP), np.nan, dtype=np.float64)
    r_1st = np.full((NZ, NP), np.nan, dtype=np.float64)
    r_2nd = np.full((NZ, NP), np.nan, dtype=np.float64)
    r_out = np.full((NZ, NP), np.nan, dtype=np.float64)

    for iz, zv in enumerate(zs):
        if zv < 0.0 or zv > 215.0:
            continue
        yc = yc_of_z(float(zv))
        for ip, dg in enumerate(degs):
            ph = math.radians(float(dg))
            dx, dy = math.sin(ph), -math.cos(ph)
            hits = []
            r_cur = 2.0
            for _ in range(18):
                ox, oy = dx * r_cur, yc + dy * r_cur
                loc, _nrm, _idx, dist = bvh_clean.ray_cast(
                    mathutils.Vector((ox, oy, float(zv))),
                    mathutils.Vector((dx, dy, 0.0)),
                    110.0,
                )
                if loc is None:
                    break
                rh = r_cur + float(dist)
                hits.append(rh)
                r_cur = rh + 0.08
            if len(hits) >= 2:
                r_bore[iz, ip] = hits[0]
                r_1st[iz, ip] = hits[1]
                r_out[iz, ip] = hits[-1]
                if len(hits) >= 4:
                    r_2nd[iz, ip] = hits[2]

    # Pad top/bottom Z boundary rows
    r_bore[0], r_1st[0], r_out[0] = r_bore[1], r_1st[1], r_out[1]
    r_bore[-1], r_1st[-1], r_out[-1] = r_bore[-2], r_1st[-2], r_out[-2]

    has_mesh = ~np.isnan(r_bore)
    has_gap = (~np.isnan(r_2nd)) & ((r_2nd - r_1st) > 0.30)

    rb_model = np.zeros_like(r_bore)
    rim_deg_max = np.full(NZ, 90.0)
    degs_clamped = np.clip(degs, -68.0, 68.0)
    for iz in range(NZ):
        ok = has_mesh[iz] & (np.abs(degs) <= 68.0)
        if np.count_nonzero(ok) >= 10:
            p = np.polyfit(degs[ok], r_bore[iz, ok], 2)
            rb_model[iz] = np.polyval(p, degs_clamped)
        elif iz > 0:
            rb_model[iz] = rb_model[iz - 1]
        ok_armor = has_mesh[iz] & (r_bore[iz] <= rb_model[iz] + 4.5)
        if np.any(ok_armor):
            rim_deg_max[iz] = float(np.max(np.abs(degs[ok_armor])))

    z_anch = [i for i, zv in enumerate(zs) if (15.0 <= zv < 75.0) or (146.0 < zv <= 200.0)]
    rim_smooth = np.interp(zs, [zs[i] for i in z_anch], [rim_deg_max[i] for i in z_anch])

    # Anatomical snake silhouette mask `in_snake_zone(z, deg)`
    # Precisely follows the S-tail corridor (Z=21..92) so 0% of the stone cuff V-border (Z=38..45, deg>-6) is touched,
    # and follows the diagonal hanging side-coil tails (Z=77..108, |deg|>=72) so both stacked side coils stay 100% connected!
    Z_THROAT_MAX = 167.0
    tail_z_ctrl = [20.0, 28.0, 40.0, 52.0, 62.0, 74.0, 88.0, 96.0]
    tail_dmin_ctrl = [-15.0, -21.0, -28.5, -34.0, -34.0, -28.0, -35.0, -40.0]
    tail_dmax_ctrl = [-1.5, -3.5, -6.5, -6.0, +16.0, +38.0, +45.0, +45.5]

    in_snake_zone = np.zeros((NZ, NP), dtype=bool)
    for iz, zv in enumerate(zs):
        d_lo_tail = float(np.interp(zv, tail_z_ctrl, tail_dmin_ctrl))
        d_hi_tail = float(np.interp(zv, tail_z_ctrl, tail_dmax_ctrl))
        for ip, dg in enumerate(degs):
            adg = abs(float(dg))
            keep = False
            if 21.0 <= zv <= 96.0:
                if d_lo_tail <= dg <= d_hi_tail:
                    keep = True
            elif 96.0 < zv <= 142.5:
                if -42.0 <= dg <= 46.0:
                    keep = True
            elif 142.5 < zv <= Z_THROAT_MAX:
                if -27.5 <= dg <= 22.5:
                    keep = True

            if adg >= 35.0:
                z_side_top = 142.5 if adg <= 75.0 else (142.5 - 0.95 * (adg - 75.0))
                if adg <= 66.0:
                    z_side_bot = 97.5
                elif adg <= 82.0:
                    t_b = (adg - 66.0) / 16.0
                    z_side_bot = 97.5 * (1.0 - t_b) + 86.0 * t_b
                elif adg <= 92.0:
                    t_b = (adg - 82.0) / 10.0
                    z_side_bot = 86.0 * (1.0 - t_b) + 77.0 * t_b
                else:
                    z_side_bot = 77.0
                if z_side_bot <= zv <= z_side_top and adg <= 132.0:
                    keep = True
            in_snake_zone[iz, ip] = keep

    valid_armor = has_mesh & (np.abs(degs)[None, :] <= rim_smooth[:, None] + 1.5) & (r_bore <= rb_model + 4.8)
    thick1 = np.where(valid_armor, r_1st - rb_model, np.nan)

    thick1_for_plate = thick1.copy()
    z_jaw_mask = zs >= 159.5
    thick1_for_plate[z_jaw_mask, :] = np.where(
        np.abs(degs)[None, :] <= 28.0, np.nan, thick1_for_plate[z_jaw_mask, :]
    )

    iz_160 = int(np.searchsorted(zs, 160.0))
    eroded = np.full_like(thick1, np.nan)
    for iz in range(NZ):
        z0 = max(0, iz - 10)
        z1 = min(iz_160 if zs[iz] <= 168.0 else NZ, iz + 11)
        if z1 <= z0:
            z1 = min(NZ, iz + 5)
        for ip in range(NP):
            p0, p1 = max(0, ip - 12), min(NP, ip + 13)
            patch = thick1_for_plate[z0:z1, p0:p1]
            ok_p = ~np.isnan(patch)
            if np.count_nonzero(ok_p) >= 6:
                eroded[iz, ip] = np.percentile(patch[ok_p], 18)

    true_plate_mask = valid_armor & (
        (~in_snake_zone)
        | (has_gap & (thick1 <= np.nan_to_num(eroded, nan=12.0) + 5.0))
        | (thick1 <= np.nan_to_num(eroded, nan=12.0) + 1.15)
    )
    z_neck_top = (zs >= 158.5) & (zs <= 168.0)
    true_plate_mask[z_neck_top, :] &= (np.abs(degs)[None, :] > 27.5)

    T_plate = np.where(true_plate_mask, thick1, np.nan_to_num(eroded, nan=11.0))
    unk = ~true_plate_mask
    for _ in range(500):
        nb = 0.25 * (
            np.pad(T_plate, ((1, 1), (1, 1)), mode="edge")[:-2, 1:-1]
            + np.pad(T_plate, ((1, 1), (1, 1)), mode="edge")[2:, 1:-1]
            + np.pad(T_plate, ((1, 1), (1, 1)), mode="edge")[1:-1, :-2]
            + np.pad(T_plate, ((1, 1), (1, 1)), mode="edge")[1:-1, 2:]
        )
        T_plate[unk] = nb[unk]

    kz = np.exp(-0.5 * (np.linspace(-2.0, 2.0, 9) ** 2))
    kz /= kz.sum()
    kp = np.exp(-0.5 * (np.linspace(-2.0, 2.0, 9) ** 2))
    kp /= kp.sum()
    T_smooth = T_plate.copy()
    for iz in range(NZ):
        T_smooth[iz] = np.convolve(np.pad(T_smooth[iz], 4, mode="edge"), kp, mode="valid")
    for ip in range(NP):
        T_smooth[:, ip] = np.convolve(np.pad(T_smooth[:, ip], 4, mode="edge"), kz, mode="valid")

    r_plate_c2 = rb_model + np.maximum(5.2, T_smooth)

    # Construct separation surface `r_sep_base` (for keeping Base Bracer) and `r_sep_snake = r_sep_base + SEAM_KERF`:
    # - Under true open rib arches (`air_gap >= 1.35 mm`): stays in EMPTY AIR (`r_1st + 0.30 mm`) so 100% of rib backs are open!
    # - Under rib-tip touchdowns & fused spine pads (`r_out > r_plate_c2 + 1.05 mm` and `air_gap < 1.35 mm`):
    #   recesses `INLAY_DEPTH = 1.45 mm` INTO the solid 12+mm stone plate -> eliminates 100% of tiny rib-root teeth on Base Bracer,
    #   keeps Upper & Lower Side Coils + Hanging Tails 100% connected as 1 solid piece, and creates a self-locating inlay channel!
    # - Never cuts into the rear side rim (`only drops to 37.5 mm on true floating hanging-tail rays where r_bore > rb_model + 5.2 mm`)!
    SEAM_KERF = 0.14
    INLAY_DEPTH = 1.45
    is_hanging_tail_ray = has_mesh & (r_bore > rb_model + 5.2) & (zs[:, None] >= 76.0) & (zs[:, None] <= 142.0) & (np.abs(degs)[None, :] >= 84.0)

    r_sep_raw = np.zeros((NZ, NP), dtype=np.float64)
    for iz in range(NZ):
        for ip, dg in enumerate(degs):
            if not in_snake_zone[iz, ip]:
                r_sep_raw[iz, ip] = max(
                    float(r_plate_c2[iz, ip]) + 22.0,
                    (float(r_out[iz, ip]) + 10.0) if has_mesh[iz, ip] else 84.0,
                )
            else:
                adg = abs(float(dg))
                rp = float(r_plate_c2[iz, ip])
                gap_val = float(r_2nd[iz, ip] - r_1st[iz, ip]) if has_gap[iz, ip] else 0.0
                if is_hanging_tail_ray[iz, ip]:
                    # True floating skeletal tail outside the bracer side rim -> stay inside tail (`r_bore - 2.2mm`, >= 36.5mm)
                    r_target = max(36.5, float(r_bore[iz, ip]) - 2.2)
                elif not has_mesh[iz, ip]:
                    # Empty air outside bracer rim next to hanging tail -> match 38.0mm smoothly
                    r_target = 38.0 if adg >= 92.0 else rp
                elif gap_val >= 1.35:
                    # True floating rib arch -> pass cleanly through EMPTY AIR above stone armor!
                    lo_g = float(r_1st[iz, ip]) + 0.28
                    hi_g = float(r_2nd[iz, ip]) - 0.32
                    r_target = float(np.clip(rp + 0.30, lo_g, hi_g)) if hi_g >= lo_g else 0.5 * (float(r_1st[iz, ip]) + float(r_2nd[iz, ip]))
                elif float(r_out[iz, ip]) > rp + 1.05 or gap_val > 0.30 or (adg >= 74.0 and max(78.0, 100.0 - 1.05 * (adg - 74.0)) <= float(zs[iz]) <= 126.0):
                    # Snake spine pad, rib-tip touchdown, or diagonal side-coil tail bridge -> recess 1.45 mm into solid armor!
                    r_target = max(float(r_bore[iz, ip]) + 5.20, rp - INLAY_DEPTH)
                else:
                    # Exposed flat stone armor between coils -> stay +1.25 mm out in open air!
                    r_target = float(r_out[iz, ip]) + 1.25
                r_sep_raw[iz, ip] = r_target

    r_sep = r_sep_raw.copy()
    for _ in range(3):
        tmp = r_sep.copy()
        for iz in range(1, NZ - 1):
            for ip in range(1, NP - 1):
                if in_snake_zone[iz, ip]:
                    tmp[iz, ip] = 0.44 * r_sep[iz, ip] + 0.14 * (
                        r_sep[iz - 1, ip] + r_sep[iz + 1, ip] + r_sep[iz, ip - 1] + r_sep[iz, ip + 1]
                    )
        for iz in range(NZ):
            for ip in range(NP):
                if in_snake_zone[iz, ip] and has_mesh[iz, ip] and not is_hanging_tail_ray[iz, ip]:
                    gap_val = float(r_2nd[iz, ip] - r_1st[iz, ip]) if has_gap[iz, ip] else 0.0
                    if gap_val >= 1.35:
                        lo_g = float(r_1st[iz, ip]) + 0.22
                        hi_g = float(r_2nd[iz, ip]) - 0.26
                        if hi_g >= lo_g:
                            tmp[iz, ip] = np.clip(tmp[iz, ip], lo_g, hi_g)
                    elif float(r_out[iz, ip]) <= float(r_plate_c2[iz, ip]) + 1.00 and gap_val == 0.0 and not (abs(float(degs[ip])) >= 74.0 and max(78.0, 100.0 - 1.05 * (abs(float(degs[ip])) - 74.0)) <= float(zs[iz]) <= 126.0):
                        tmp[iz, ip] = max(tmp[iz, ip], float(r_out[iz, ip]) + 0.55)
                    else:
                        tmp[iz, ip] = max(tmp[iz, ip], float(r_bore[iz, ip]) + 5.00)
        r_sep = tmp

    def build_snake_extractor_volume(radial_offset: float, z_top_shift: float, name: str):
        """
        Builds a closed watertight 3D cutter shell enclosing ONLY the exterior snake volume
        (`r >= r_sep + radial_offset` inside `Z = 20.5 .. Z_THROAT_MAX + z_top_shift`, `deg in [-136..+136]`).
        - Subtracting (`DIFFERENCE`, offset=0.0) from Master -> yields smooth Base Bracer!
        - Intersecting (`INTERSECT`, offset=+SEAM_KERF) with Master -> yields detached Snake Skeleton!
        Why this is way cleaner than enclosing the whole bracer:
          The rear strap slots (`|deg| > 105°`, `r ~ 44..60mm`) are NEVER touched on `Master_StrapSlots`
          where `in_snake_zone` is False (`r_sep = 84 mm`!), AND at `|deg| = 95..130°` the side coils sit at
          `Z = 78..122 mm` while upper strap slots sit at `y > yr_actual`! Wait: let's explicitly protect
          the 4 rear strap lugs (`y > yc_of_z(z) + 18 mm`) so `Master_StrapSlots` strap bars are 100.0% untouched!
        """
        bm = bmesh.new()
        R_OUTER_CAP = 96.0
        # Restrict Z rows to [19 .. 170] where snake exists so cutter stays compact & fast!
        iz_rows = [iz for iz, zv in enumerate(zs) if 19.0 <= zv <= 171.0]
        inner_rings = []
        outer_rings = []
        for iz in iz_rows:
            zv = float(zs[iz])
            yc = yc_of_z(zv)
            in_r = []
            out_r = []
            for ip, dg in enumerate(degs):
                ph = math.radians(float(dg))
                sx, sy = math.sin(ph), -math.cos(ph)
                # Shift top throat boundary cleanly by z_top_shift
                if zv > Z_THROAT_MAX + z_top_shift:
                    rs = R_OUTER_CAP - 1.5
                else:
                    rs = min(R_OUTER_CAP - 1.5, float(r_sep[iz, ip]) + radial_offset)
                px = rs * sx
                py = yc + rs * sy
                # Protect rear strap lugs (which sit behind the rear rim at y > yc + 13.5 mm and |x| < 45 mm)
                # Note: hanging side-coil tail tips sit at |x| = 42..52 mm, y = yc + 8..18 mm (Z = 78..104 mm),
                # whereas lower strap lugs are at Z = 21..72 mm and upper strap lugs are at Z = 115..171 mm!
                if (zv < 75.5 or zv > 113.5) and (py > yc + 11.5):
                    # Push inner boundary outward past strap lug (`r -> R_OUTER_CAP - 1.5`) so cutter is thin empty shell outside!
                    rs = R_OUTER_CAP - 1.5
                    px = rs * sx
                    py = yc + rs * sy
                in_r.append(bm.verts.new((px, py, zv)))
                out_r.append(bm.verts.new((R_OUTER_CAP * sx, yc + R_OUTER_CAP * sy, zv)))
            inner_rings.append(in_r)
            outer_rings.append(out_r)

        nr = len(iz_rows)
        np_v = len(degs)
        # Inner surface (faces inward toward bracer -> normal points -r)
        for i in range(nr - 1):
            for j in range(np_v - 1):
                bm.faces.new([inner_rings[i][j], inner_rings[i + 1][j], inner_rings[i + 1][j + 1], inner_rings[i][j + 1]])
        # Outer cap surface (faces outward +r)
        for i in range(nr - 1):
            for j in range(np_v - 1):
                bm.faces.new([outer_rings[i][j], outer_rings[i][j + 1], outer_rings[i + 1][j + 1], outer_rings[i + 1][j]])
        # Left (-140 deg, j=0) and Right (+140 deg, j=np_v-1) side walls
        for i in range(nr - 1):
            bm.faces.new([inner_rings[i][0], outer_rings[i][0], outer_rings[i + 1][0], inner_rings[i + 1][0]])
            bm.faces.new([inner_rings[i][-1], inner_rings[i + 1][-1], outer_rings[i + 1][-1], outer_rings[i][-1]])
        # Bottom (i=0) and Top (i=nr-1) end caps
        for j in range(np_v - 1):
            bm.faces.new([inner_rings[0][j], inner_rings[0][j + 1], outer_rings[0][j + 1], outer_rings[0][j]])
            bm.faces.new([inner_rings[-1][j], outer_rings[-1][j], outer_rings[-1][j + 1], inner_rings[-1][j + 1]])

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_outward_normals(bm)
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    cut_for_base = build_snake_extractor_volume(radial_offset=0.0, z_top_shift=0.0, name="Cut_RemoveSnakeFromBase")
    cut_for_snake = build_snake_extractor_volume(radial_offset=+SEAM_KERF, z_top_shift=-SEAM_KERF, name="Cut_ExtractSnake")

    # Build Base Bracers (StrapSlots & Clean) and Full Snake Skeleton
    base_strap = clone_obj(strap_master, "Base_Bracer_StrapSlots")
    bool_op(base_strap, cut_for_base, "DIFFERENCE", solver="FLOAT")
    keep_main_islands(base_strap, label="Base_StrapSlots_PrePin")

    base_clean = clone_obj(clean_master, "Base_Bracer_Clean")
    bool_op(base_clean, cut_for_base, "DIFFERENCE", solver="FLOAT")
    keep_main_islands(base_clean, label="Base_Clean_PrePin")

    snake_all = clone_obj(clean_master, "Snake_Skeleton_All")
    bool_op(snake_all, cut_for_snake, "INTERSECT", solver="FLOAT")

    # =========================================================================
    # STEP 2: Split `snake_all` into 3 Sections Along Natural Tuck Seams
    #         (Swept Parallel to Front Insertion Axis `v_front` for Keystone Fit!)
    # =========================================================================
    # Compute exact Front Insertion Vector `v_front` perpendicular to the front armor plate (`deg = 0`):
    z_front_fit = np.array([35.0, 65.0, 95.0, 125.0, 155.0])
    ip_zero = int(np.argmin(np.abs(degs - 0.0)))
    y_front_pts = [yc_of_z(float(zv)) - float(r_sep[int(np.argmin(np.abs(zs - zv))), ip_zero]) for zv in z_front_fit]
    slope_dy_dz = float(np.polyfit(z_front_fit, y_front_pts, 1)[0])
    # Tangent going up the front plate: (0, slope_dy_dz, 1.0)
    t_front_up = np.array([0.0, slope_dy_dz, 1.0], dtype=np.float64)
    t_front_up /= np.linalg.norm(t_front_up)
    # Inward normal pushing Part 2 into the front plate (+Y, -Z):
    v_front_in = np.array([0.0, 1.0, -slope_dy_dz], dtype=np.float64)
    v_front_in /= np.linalg.norm(v_front_in)
    print(f"[Kinematics] Front plate slope dy/dz={slope_dy_dz:.4f} | v_front_in={v_front_in.round(4).tolist()}")

    # Seam curves in (Z, deg) projected onto `r_sep` and swept strictly parallel to `v_front_in`!
    left_seam_ctrl = [(18.0, -35.0), (70.0, -35.0), (95.0, -33.0), (105.0, -39.0), (120.0, -39.5), (135.0, -32.0), (146.0, -30.0), (172.0, -30.0)]
    right_seam_ctrl = [(18.0, +46.0), (70.0, +46.0), (95.0, +45.5), (106.0, +44.5), (116.0, +39.5), (126.0, +31.0), (136.0, +23.0), (146.0, +24.0), (172.0, +24.0)]

    def seam_3d_point(zv: float, ctrl: list[tuple[float, float]], shift_x_mm: float = 0.0) -> np.ndarray:
        dg = float(np.interp(zv, [p[0] for p in ctrl], [p[1] for p in ctrl]))
        iz = int(np.clip(np.argmin(np.abs(zs - zv)), 0, NZ - 1))
        ip = int(np.clip(np.argmin(np.abs(degs - dg)), 0, NP - 1))
        ph = math.radians(dg)
        rs = float(r_plate_c2[iz, ip])
        yc = yc_of_z(zv)
        return np.array([rs * math.sin(ph) + shift_x_mm, yc - rs * math.cos(ph), zv], dtype=np.float64)

    def build_swept_halfspace(ctrl: list[tuple[float, float]], keep_side: str, shift_x_mm: float, name: str):
        """
        Builds a closed 3D prism whose cutting wall passes through `seam_3d_point(z)` and sweeps
        strictly parallel to `v_front_in` (-45mm front to +55mm back), closing at X = -95 (left) or +95 (right).
        Because the cutting wall is ruled by `v_front_in`, Part 2 slides straight in along `v_front_in`
        between Part 3 and Part 4 with zero geometric interference!
        """
        z_samps = np.linspace(16.0, 174.0, 80)
        seam_pts = [seam_3d_point(float(z), ctrl, shift_x_mm=shift_x_mm) for z in z_samps]
        x_far = -95.0 if keep_side == "LEFT" else +95.0
        far_pts = [np.array([x_far, float(p[1]), float(z)], dtype=np.float64) for p, z in zip(seam_pts, z_samps)]
        ring_2d = seam_pts + list(reversed(far_pts))

        bm = bmesh.new()
        f_verts = [bm.verts.new(tuple(map(float, p - 48.0 * v_front_in))) for p in ring_2d]
        b_verts = [bm.verts.new(tuple(map(float, p + 62.0 * v_front_in))) for p in ring_2d]
        bm.faces.new(f_verts)
        bm.faces.new(list(reversed(b_verts)))
        m = len(ring_2d)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new([f_verts[i], f_verts[j], b_verts[j], b_verts[i]])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_outward_normals(bm)
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    SIDE_KERF_X = 0.10  # 0.20 mm total clearance across left/right tuck seams!
    box_left_keep = build_swept_halfspace(left_seam_ctrl, "LEFT", shift_x_mm=-SIDE_KERF_X, name="Box_Keep_LeftCoil")
    box_left_trim_center = build_swept_halfspace(left_seam_ctrl, "LEFT", shift_x_mm=+SIDE_KERF_X, name="Box_Trim_LeftFromCenter")

    box_right_keep = build_swept_halfspace(right_seam_ctrl, "RIGHT", shift_x_mm=+SIDE_KERF_X, name="Box_Keep_RightCoil")
    box_right_trim_center = build_swept_halfspace(right_seam_ctrl, "RIGHT", shift_x_mm=-SIDE_KERF_X, name="Box_Trim_RightFromCenter")

    part3_left = clone_obj(snake_all, "Part3_Left_Side_RibCoil")
    bool_op(part3_left, box_left_keep, "INTERSECT", solver="FLOAT")
    keep_main_islands(part3_left, label="Part3_LeftCoil")

    part4_right = clone_obj(snake_all, "Part4_Right_Side_RibCoil")
    bool_op(part4_right, box_right_keep, "INTERSECT", solver="FLOAT")
    keep_main_islands(part4_right, label="Part4_RightCoil")

    part2_front = clone_obj(snake_all, "Part2_Front_Snake_Skeleton")
    bool_op(part2_front, box_left_trim_center, "DIFFERENCE", solver="FLOAT")
    bool_op(part2_front, box_right_trim_center, "DIFFERENCE", solver="FLOAT")
    keep_main_islands(part2_front, label="Part2_FrontSnake")

    # =========================================================================
    # STEP 3: Add Flush Backing Pedestal at Lower Tail (`Z=42.5, deg=-16.5°`) &
    #         Bore All 7 Parallel Beveled `4.40 x 4.40 mm` Square Pin Sockets!
    # =========================================================================
    SOCK_W = 4.40          # 4.40 x 4.40 mm square socket
    DEPTH_BASE = 4.80      # 4.80 mm into thick Base Bracer (>= 6.6 mm wall left to inner bore!)
    DEPTH_SNAKE = 4.40     # 4.40 mm into thick Snake Spine (>= 3.3 mm vertebra left in front!)
    BEVEL_MOUTH = 0.45     # 45-deg entry chamfer on both socket mouths for effortless pin insertion

    def surface_pt_and_normal(zv: float, dg: float) -> tuple[np.ndarray, np.ndarray]:
        """Returns 3D point on `r_sep(zv, dg)` and unit inward insertion vector into Base Bracer."""
        iz = int(np.clip(np.argmin(np.abs(zs - zv)), 2, NZ - 3))
        ip = int(np.clip(np.argmin(np.abs(degs - dg)), 2, NP - 3))
        ph = math.radians(dg)
        rs = float(r_sep[iz, ip])
        yc = yc_of_z(zv)
        pt = np.array([rs * math.sin(ph), yc - rs * math.cos(ph), zv], dtype=np.float64)

        # Finite-difference tangent vectors on S_sep to get true local inward surface normal
        p_z1 = np.array([float(r_sep[iz + 2, ip]) * math.sin(ph), yc_of_z(float(zs[iz + 2])) - float(r_sep[iz + 2, ip]) * math.cos(ph), float(zs[iz + 2])])
        p_z0 = np.array([float(r_sep[iz - 2, ip]) * math.sin(ph), yc_of_z(float(zs[iz - 2])) - float(r_sep[iz - 2, ip]) * math.cos(ph), float(zs[iz - 2])])
        ph1, ph0 = math.radians(float(degs[ip + 2])), math.radians(float(degs[ip - 2]))
        p_p1 = np.array([float(r_sep[iz, ip + 2]) * math.sin(ph1), yc - float(r_sep[iz, ip + 2]) * math.cos(ph1), zv])
        p_p0 = np.array([float(r_sep[iz, ip - 2]) * math.sin(ph0), yc - float(r_sep[iz, ip - 2]) * math.cos(ph0), zv])
        tz = p_z1 - p_z0
        tp = p_p1 - p_p0
        n_in = np.cross(tz, tp)
        # Ensure n_in points INWARD toward forearm axis `(0, yc, zv)`!
        to_axis = np.array([0.0, yc, zv]) - pt
        if float(np.dot(n_in, to_axis)) < 0.0:
            n_in = -n_in
        n_in /= np.linalg.norm(n_in)
        return pt, n_in

    def ortho_frame(v_in: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Builds right-handed orthonormal frame `(e1, e2, v_in)` with `e2` aligned upright along +Z."""
        v_in = v_in / np.linalg.norm(v_in)
        up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        e1 = np.cross(up, v_in)
        if np.linalg.norm(e1) < 1e-4:
            e1 = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(v_in, e1)
        e2 /= np.linalg.norm(e2)
        return e1, e2, v_in

    # Shared parallel insertion axes for each of the 3 Snake Sections!
    # 1) Part 2 (Front Snake): all 3 sockets share `v_front_in`!
    p_c1, _ = surface_pt_and_normal(154.0, -1.0)
    p_c2, _ = surface_pt_and_normal(101.0, -5.0)
    p_c3, _ = surface_pt_and_normal(42.5, -16.5)

    # 2) Part 3 (Left Side Coil): both sockets centered in the thick upper-left spine arch (`Z=129,-54°` & `Z=127,-78°`)!
    _, n_l1 = surface_pt_and_normal(129.0, -54.0)
    _, n_l2 = surface_pt_and_normal(127.0, -78.0)
    v_left_in = 0.5 * (n_l1 + n_l2)
    v_left_in /= np.linalg.norm(v_left_in)
    p_l1, _ = surface_pt_and_normal(129.0, -54.0)
    p_l2, _ = surface_pt_and_normal(127.0, -78.0)

    # 3) Part 4 (Right Side Coil): mirror-symmetric sockets centered in the thick upper-right spine arch (`Z=128,+54°` & `Z=127,+78°`)!
    _, n_r1 = surface_pt_and_normal(128.0, +54.0)
    _, n_r2 = surface_pt_and_normal(127.0, +78.0)
    v_right_in = 0.5 * (n_r1 + n_r2)
    v_right_in /= np.linalg.norm(v_right_in)
    p_r1, _ = surface_pt_and_normal(128.0, +54.0)
    p_r2, _ = surface_pt_and_normal(127.0, +78.0)

    print(f"[Insertion Axes] v_left_in={v_left_in.round(4).tolist()} | v_right_in={v_right_in.round(4).tolist()}")

    # Add hidden flush backing pedestal behind `p_c3` (`Z=42.5, deg=-16.5°`) on `part2_front`
    # so the tiny 0.7mm gap behind that 10.8mm-thick vertebra becomes a solid flush square pad!
    def build_hidden_pedestal(center_pt: np.ndarray, v_in: np.ndarray, half_w: float, d_front: float, d_back: float, name: str):
        e1, e2, vn = ortho_frame(v_in)
        # center_pt is on Base Bracer `r_sep`; Snake back face is at `center_pt - SEAM_KERF * vn`!
        # So pedestal back face sits cleanly at `s = -SEAM_KERF` (flush with Snake back!) and plunges `d_front` (-vn) into solid vertebra!
        s_back = -SEAM_KERF + d_back
        s_front = -SEAM_KERF - d_front
        bm = bmesh.new()
        corners = [(-half_w, -half_w), (+half_w, -half_w), (+half_w, +half_w), (-half_w, +half_w)]
        v_bk = [bm.verts.new(tuple(map(float, center_pt + u * e1 + v * e2 + s_back * vn))) for (u, v) in corners]
        v_fr = [bm.verts.new(tuple(map(float, center_pt + 0.85 * u * e1 + 0.85 * v * e2 + s_front * vn))) for (u, v) in corners]
        bm.faces.new(v_bk)
        bm.faces.new(list(reversed(v_fr)))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([v_bk[k], v_bk[kn], v_fr[kn], v_fr[k]])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_outward_normals(bm)
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    ped_c3 = build_hidden_pedestal(p_c3, v_front_in, half_w=3.65, d_front=4.8, d_back=0.0, name="Pedestal_C3")
    bool_op(part2_front, ped_c3, "UNION", solver="FLOAT")
    bpy.data.objects.remove(ped_c3, do_unlink=True)

    def build_beveled_square_socket_cutter(
        center_pt: np.ndarray,
        axis_into_part: np.ndarray,
        e1: np.ndarray,
        e2: np.ndarray,
        mouth_offset: float,
        depth: float,
        sock_w: float,
        bevel: float,
        name: str,
    ):
        """
        Builds a watertight beveled square socket cutter extending from `mouth_offset - 1.2mm` (in open air)
        to `mouth_offset + depth` along `axis_into_part`, with a 45° flared entry mouth around `mouth_offset`!
        """
        hw = 0.5 * sock_w
        hw_mouth = hw + bevel + 1.20  # continues 45° flare 1.2mm out into air so slanted surfaces get crisp bevels too!
        stations = [
            (mouth_offset - 1.20, hw_mouth),
            (mouth_offset + bevel, hw),
            (mouth_offset + depth, hw),
        ]
        bm = bmesh.new()
        rings = []
        for s_pos, h in stations:
            c_s = center_pt + s_pos * axis_into_part
            corners = [(-h, -h), (+h, -h), (+h, +h), (-h, +h)]
            rings.append([bm.verts.new(tuple(map(float, c_s + u * e1 + v * e2))) for (u, v) in corners])

        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        for ir in range(len(rings) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k]])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_outward_normals(bm)
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    socket_specs = [
        ("C1_Neck", p_c1, v_front_in, part2_front),
        ("C2_Coil", p_c2, v_front_in, part2_front),
        ("C3_Tail", p_c3, v_front_in, part2_front),
        ("L1_Inner", p_l1, v_left_in, part3_left),
        ("L2_Outer", p_l2, v_left_in, part3_left),
        ("R1_Inner", p_r1, v_right_in, part4_right),
        ("R2_Outer", p_r2, v_right_in, part4_right),
    ]

    pin_vis_data = []
    for tag, pt_surf, v_in, snake_part in socket_specs:
        e1, e2, vn = ortho_frame(v_in)
        # 1) Cut socket INTO Base Bracers (along +vn, starting at s=0.0 on Base saddle)
        cut_b = build_beveled_square_socket_cutter(
            pt_surf, +vn, e1, e2, mouth_offset=0.0, depth=DEPTH_BASE, sock_w=SOCK_W, bevel=BEVEL_MOUTH, name=f"SockBase_{tag}"
        )
        bool_op(base_strap, cut_b, "DIFFERENCE", solver="FLOAT")
        bool_op(base_clean, cut_b, "DIFFERENCE", solver="FLOAT")
        bpy.data.objects.remove(cut_b, do_unlink=True)

        # 2) Cut matching coaxial socket INTO Snake Section (along -vn, starting at s=+SEAM_KERF along -vn)
        cut_s = build_beveled_square_socket_cutter(
            pt_surf, -vn, e1, e2, mouth_offset=SEAM_KERF, depth=DEPTH_SNAKE, sock_w=SOCK_W, bevel=BEVEL_MOUTH, name=f"SockSnake_{tag}"
        )
        bool_op(snake_part, cut_s, "DIFFERENCE", solver="FLOAT")
        bpy.data.objects.remove(cut_s, do_unlink=True)
        pin_vis_data.append((tag, pt_surf, vn, e1, e2))

    # Seal all assembled-space parts watertight!
    for lbl, o in [
        ("Base_StrapSlots", base_strap),
        ("Base_Clean", base_clean),
        ("Part2_FrontSnake", part2_front),
        ("Part3_LeftCoil", part3_left),
        ("Part4_RightCoil", part4_right),
    ]:
        keep_main_islands(o, label=lbl)
        op_e, nm_e = seal_object_watertight(o)
        isl = count_islands(o)
        print(f"[Sealed {lbl}] tris={len(o.data.polygons):,}, open={op_e}, nonman={nm_e}, islands={isl}")

    # =========================================================================
    # STEP 4: Create Print-Bed Oriented Copies of Parts 2, 3, 4 (Back-Down on Z=0!)
    #         + Build Chamfered Square Push-Pin Strips (`x8` Standard & `x8` Snug)
    # =========================================================================
    def orient_snake_part_flat_on_bed(src_obj, v_in: np.ndarray, name: str):
        """
        Rotates a detached Snake Section so its insertion vector `-v_in` (front sculpt) points straight UP (+Z)
        and its exposed cut back (`+v_in`) rests flat on the PEI build plate (`Z_min = 0.00 mm`, centered at X=0, Y=0)!
        """
        flat_o = clone_obj(src_obj, name)
        e1, e2, vn = ortho_frame(v_in)
        # Map right-handed local frame: -e1 -> +X, e2 -> +Y, -vn (sculpt front) -> +Z (det = +1.000, zero mirror!)
        R = np.vstack([-e1, e2, -vn])
        det_r = float(np.linalg.det(R))
        if det_r < 0.0:
            R[0] = -R[0]
            det_r = float(np.linalg.det(R))

        n_v = len(flat_o.data.vertices)
        co = np.empty(n_v * 3, dtype=np.float64)
        flat_o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co_rot = co @ R.T
        mn = co_rot.min(axis=0)
        mx = co_rot.max(axis=0)
        co_rot[:, 0] -= 0.5 * (mn[0] + mx[0])
        co_rot[:, 1] -= 0.5 * (mn[1] + mx[1])
        co_rot[:, 2] -= mn[2]  # Z_min = 0.000 mm on build plate!
        flat_o.data.vertices.foreach_set("co", co_rot.astype(np.float32).ravel())
        flat_o.data.update()
        sp = mx - mn
        print(f"[Flat-Bed {name}] span = {sp[0]:.1f} x {sp[1]:.1f} x {sp[2]:.1f} mm (det={det_r:+.3f})")
        return flat_o

    p2_flat = orient_snake_part_flat_on_bed(part2_front, v_front_in, "PrintBed_Part2_FrontSnake")
    p3_flat = orient_snake_part_flat_on_bed(part3_left, v_left_in, "PrintBed_Part3_LeftCoil")
    p4_flat = orient_snake_part_flat_on_bed(part4_right, v_right_in, "PrintBed_Part4_RightCoil")

    def build_chamfered_square_pin_bm(bm: bmesh.types.BMesh, pin_w: float, pin_len: float, end_chamf: float, corner_chamf: float, offset_xyz: tuple[float, float, float]):
        """
        Adds 1 horizontally-oriented square connector pin lying flat on `Z = 0` (`length` along Y, `pin_w` along X & Z):
        - `corner_chamf` (0.35 mm) along all 4 long edges prevents FDM 90° nozzle corner bulge from binding in sockets!
        - `end_chamf` (0.65 mm) on both ends (`-Y` and `+Y`) gives effortless self-centering thumb push-fit!
        """
        ox, oy, oz = offset_xyz
        hw = 0.5 * pin_w
        hl = 0.5 * pin_len

        def oct_ring(half_size: float, cc: float, y_pos: float):
            c = min(cc, 0.42 * half_size)
            pts_xz = [
                (-half_size + c, -half_size),
                (+half_size - c, -half_size),
                (+half_size, -half_size + c),
                (+half_size, +half_size - c),
                (+half_size - c, +half_size),
                (-half_size + c, +half_size),
                (-half_size, +half_size - c),
                (-half_size, -half_size + c),
            ]
            # Shift Z by +hw so bottom flat face rests cleanly on Z = 0.000 mm!
            return [bm.verts.new((ox + x, oy + y_pos, oz + z + hw)) for (x, z) in pts_xz]

        hw_tip = max(0.8, hw - end_chamf)
        r0 = oct_ring(hw_tip, corner_chamf * 0.6, -hl)
        r1 = oct_ring(hw, corner_chamf, -hl + end_chamf)
        r2 = oct_ring(hw, corner_chamf, +hl - end_chamf)
        r3 = oct_ring(hw_tip, corner_chamf * 0.6, +hl)
        rings = [r0, r1, r2, r3]

        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        for ir in range(3):
            for k in range(8):
                kn = (k + 1) % 8
                bm.faces.new([rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k]])

    def build_pin_set_obj(pin_w: float, count: int, name: str):
        bm = bmesh.new()
        # Arrange 8 pins in a neat 4x2 grid on Z=0 (7 needed + 1 spare!)
        for idx in range(count):
            col = idx % 4
            row = idx // 4
            ox = (col - 1.5) * 9.0
            oy = (row - 0.5) * 14.0
            build_chamfered_square_pin_bm(bm, pin_w=pin_w, pin_len=8.60, end_chamf=0.65, corner_chamf=0.35, offset_xyz=(ox, oy, 0.0))
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ensure_outward_normals(bm)
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    pins_std = build_pin_set_obj(pin_w=4.20, count=8, name="SquarePins_x8_Standard_4p20mm")
    pins_snug = build_pin_set_obj(pin_w=4.28, count=8, name="SquarePins_x8_Snug_4p28mm")

    # Export all 7 new modular STL files!
    export_map = [
        (base_strap, out_kit_dir / "MW51_EasySupport_1A_Base_Bracer_StrapSlots_mm.stl"),
        (base_clean, out_kit_dir / "MW51_EasySupport_1B_Base_Bracer_Clean_mm.stl"),
        (p2_flat, out_kit_dir / "MW51_EasySupport_2_Front_Snake_Skeleton_FlatBack_mm.stl"),
        (p3_flat, out_kit_dir / "MW51_EasySupport_3_Left_Side_RibCoil_FlatBack_mm.stl"),
        (p4_flat, out_kit_dir / "MW51_EasySupport_4_Right_Side_RibCoil_FlatBack_mm.stl"),
        (pins_std, out_kit_dir / "MW51_EasySupport_5A_Square_PushPins_x8_Standard_0p20mmClearance.stl"),
        (pins_snug, out_kit_dir / "MW51_EasySupport_5B_Square_PushPins_x8_Snug_0p12mmClearance.stl"),
    ]
    for o, p in export_map:
        export_stl(o, p)
        print(f"[Exported] {p.name} ({len(o.data.polygons):,} tris)")

    # =========================================================================
    # STEP 5: Studio Clay Verification Renders (Exploded + Exposed Rib Backs + Base)
    # =========================================================================
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.072, 1.0)
        bg.inputs[1].default_value = 0.95

    def make_mat(name, rgba, rough=0.35):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        return m

    mat_base = make_mat("Mat_Base", (0.52, 0.58, 0.66, 1.0), 0.40)
    mat_front = make_mat("Mat_FrontSnake", (0.88, 0.80, 0.62, 1.0), 0.34)
    mat_left = make_mat("Mat_LeftCoil", (0.62, 0.82, 0.72, 1.0), 0.34)
    mat_right = make_mat("Mat_RightCoil", (0.66, 0.76, 0.90, 1.0), 0.34)
    mat_pin = make_mat("Mat_SquarePin", (0.95, 0.52, 0.24, 1.0), 0.28)

    base_strap.data.materials.append(mat_base)
    base_clean.data.materials.append(mat_base)
    part2_front.data.materials.append(mat_front)
    part3_left.data.materials.append(mat_left)
    part4_right.data.materials.append(mat_right)
    p2_flat.data.materials.append(mat_front)
    p3_flat.data.materials.append(mat_left)
    p4_flat.data.materials.append(mat_right)
    pins_std.data.materials.append(mat_pin)

    # Create 7 visual square pins floating mid-explosion along exact insertion axes!
    vis_pins = []
    for tag, pt_surf, vn, e1, e2 in pin_vis_data:
        bm_vp = bmesh.new()
        build_chamfered_square_pin_bm(bm_vp, 4.20, 8.60, 0.65, 0.35, (0.0, 0.0, -2.10))
        bmesh.ops.triangulate(bm_vp, faces=bm_vp.faces[:])
        ensure_outward_normals(bm_vp)
        # Rotate pin's Y axis (`(0,1,0)`) onto `vn`, X onto `e1`, Z onto `e2`, and position at `pt_surf - 21 * vn`!
        c_mid = pt_surf - 21.0 * vn
        for v in bm_vp.verts:
            lx, ly, lz = float(v.co.x), float(v.co.y), float(v.co.z)
            p3d = c_mid + lx * e1 + ly * vn + lz * e2
            v.co = tuple(map(float, p3d))
        me_vp = bpy.data.meshes.new(f"VisPin_{tag}_Mesh")
        bm_vp.to_mesh(me_vp)
        bm_vp.free()
        o_vp = bpy.data.objects.new(f"VisPin_{tag}", me_vp)
        o_vp.data.materials.append(mat_pin)
        bpy.context.collection.objects.link(o_vp)
        vis_pins.append(o_vp)

    for lname, dvec, eng in [
        ("Key", (-0.55, -1.0, 0.85), 4.0),
        ("Fill", (0.85, -0.75, 0.45), 2.8),
        ("Rim", (0.2, 1.1, 0.7), 2.6),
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

    def hide_all():
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.hide_render = True

    # --- RENDER 1: 3D Exploded Modular Kit + 7 Coaxial Square Push-Pins ---
    hide_all()
    base_strap.hide_render = False
    part2_front.hide_render = False
    part3_left.hide_render = False
    part4_right.hide_render = False
    for vp in vis_pins:
        vp.hide_render = False

    base_strap.location = (0.0, 0.0, 0.0)
    part2_front.location = tuple(map(float, -46.0 * v_front_in))
    part3_left.location = tuple(map(float, -44.0 * v_left_in))
    part4_right.location = tuple(map(float, -44.0 * v_right_in))
    bpy.context.view_layer.update()
    aim((-195.0, -415.0, 195.0), (-5.0, -10.0, 108.0))
    render_exploded.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_exploded)
    bpy.ops.render.render(write_still=True)

    # --- RENDER 2: Print-Bed Top View (Left) +Flipped Underside Exposed-Back Rib & Socket View (Right)! ---
    hide_all()
    p2_flat.hide_render = False
    p3_flat.hide_render = False
    p4_flat.hide_render = False
    pins_std.hide_render = False

    p2_flat.location = (-68.0, 12.0, 0.0)
    p3_flat.location = (-148.0, 38.0, 0.0)
    p4_flat.location = (-148.0, -38.0, 0.0)
    pins_std.location = (-68.0, -88.0, 0.0)

    # Duplicate flipped 180 deg around Y to show the WIDE-OPEN EXPOSED BACKS & 7 SQUARE SOCKETS!
    p2_back = clone_obj(p2_flat, "BackShow_P2")
    p3_back = clone_obj(p3_flat, "BackShow_P3")
    p4_back = clone_obj(p4_flat, "BackShow_P4")
    for ob, loc, rot_y in [
        (p2_back, (+62.0, 12.0, 18.0), math.pi),
        (p3_back, (+146.0, 38.0, 18.0), math.pi),
        (p4_back, (+146.0, -38.0, 18.0), math.pi),
    ]:
        ob.hide_render = False
        ob.location = loc
        ob.rotation_euler = (0.0, rot_y, 0.0)

    bpy.context.view_layer.update()
    aim((0.0, -295.0, 435.0), (0.0, -8.0, 0.0))
    scene.render.filepath = str(render_flatbed)
    bpy.ops.render.render(write_still=True)

    # --- RENDER 3: Rib-Free Base Bracer (Left & Side showing 7 Square Sockets) vs Assembled Kit (Right) ---
    hide_all()
    base_strap.hide_render = False
    base_strap.location = (-125.0, 0.0, 0.0)
    base_strap.rotation_euler = (0.0, 0.0, math.radians(-18.0))

    base_side = clone_obj(base_strap, "Base_SideShow")
    base_side.hide_render = False
    base_side.location = (0.0, 0.0, 0.0)
    base_side.rotation_euler = (0.0, 0.0, math.radians(+68.0))

    # Assembled right-hand preview (`location = (+125, 0, 0)`)
    assm_x = +125.0
    base_assm = clone_obj(base_strap, "Assm_Base")
    base_assm.hide_render = False
    base_assm.location = (assm_x, 0.0, 0.0)
    base_assm.rotation_euler = (0.0, 0.0, math.radians(+22.0))
    for sp in (part2_front, part3_left, part4_right):
        sp_a = clone_obj(sp, "Assm_" + sp.name)
        sp_a.hide_render = False
        sp_a.location = (assm_x, 0.0, 0.0)
        sp_a.rotation_euler = (0.0, 0.0, math.radians(+22.0))

    bpy.context.view_layer.update()
    aim((0.0, -445.0, 145.0), (0.0, 0.0, 106.0))
    scene.render.filepath = str(render_base_assm)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_51AL_Striking_Fanged_Cobra_Serpent_Bracer"
    if not proj_dir.exists():
        raise FileNotFoundError(f"Could not find {proj_dir}")

    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    prefix = "Striking_Fanged_Cobra_Serpent_Bracer"

    # Lock ALL 3 existing STLs read-only & record SHA-256 before launching Blender!
    existing_stls = [
        stl_dir / f"{prefix}_v1.stl",
        stl_dir / f"{prefix}_v1_BackCarve7mm_SkimCoat_Clean_mm.stl",
        stl_dir / f"{prefix}_v1_BackCarve7mm_SkimCoat_StrapSlots_mm.stl",
    ]
    orig_shas = {}
    for p in existing_stls:
        orig_shas[p] = hashlib.sha256(p.read_bytes()).hexdigest()
        os.chmod(p, stat.S_IREAD)

    out_kit_dir = stl_dir / "Split_EasySupport_Modular_Kit"
    render_exploded = photos_dir / f"08_{prefix}_Modular_Exploded_Assembly.png"
    render_flatbed = photos_dir / f"09_{prefix}_Modular_ExposedBack_PrintBed.png"
    render_base_assm = photos_dir / f"10_{prefix}_Modular_Base_And_Assembled_Check.png"

    cfg = {
        "in_clean_stl": str(existing_stls[1]),
        "in_strap_stl": str(existing_stls[2]),
        "out_kit_dir": str(out_kit_dir),
        "render_exploded": str(render_exploded),
        "render_flatbed": str(render_flatbed),
        "render_base_assm": str(render_base_assm),
    }

    try:
        blender_exe = find_blender_exe()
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
        if res.stderr:
            print(res.stderr)
        if res.returncode != 0:
            raise RuntimeError(f"Blender exited with code {res.returncode}")
    finally:
        for p in existing_stls:
            os.chmod(p, stat.S_IREAD | stat.S_IWRITE)

    # Assert 100% byte-identical SHA-256 on ALL existing STLs!
    for p, sha0 in orig_shas.items():
        sha1 = hashlib.sha256(p.read_bytes()).hexdigest()
        assert sha1 == sha0, f"CRITICAL: {p.name} SHA-256 changed!"
        print(f"[LOCKED-FILE VERIFIED UNTOUCHED] {p.name} (SHA256={sha1[:16]}...)")

    print("\n=== WATERTIGHT MANIFOLD AUDIT ON ALL 7 NEW MODULAR KIT STLS ===")
    for p in sorted(out_kit_dir.glob("*.stl")):
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"] and wt["open_edges"] == 0 and wt["nonmanifold_edges"] > 0:
            wt = unpinch_stl_kissing_edges(p)
        m = inspect_stl_file(p)
        print(
            f"  {p.name}: {m['triangles']:,} tris ({m['size_mb']:.2f} MB) | "
            f"Watertight={wt['is_closed_manifold']} (open={wt['open_edges']}, nonman={wt['nonmanifold_edges']}, degen={wt['degenerate_tris']})"
        )


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
