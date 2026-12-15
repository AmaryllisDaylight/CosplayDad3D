#!/usr/bin/env python3
r"""
MW_60 Flinn's Lantern (Regular 333 mm) — Zero-Slop "TightFit" 360° Shiplap Diffuser Builder
===========================================================================================
Directly samples the inner cage ribs, equatorial belt, and top/bottom 45° collar seats of the
physical printed `LED_1_Main_Frame` (`_Printed_V1_LED_1_Reference.stl`) and `LED_2_Rear_Door`,
and generates a zero-rattle, line-to-line (`0.12 mm` radial / `0.24 mm` diametral) 2-half
interlocking shiplap pear diffuser set:

  - `Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl`
  - `Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl`

Upgrades over the previous loose diffuser (`109.6 mm` tall × `59.5 mm` wide):
  1. **+3.40 mm Taller (`113.00 mm`, `Z_world = 113.90 .. 226.90 mm`)**:
       Seats right into BOTH the bottom and top 45° conical collar seats with `0.12 mm` vertical
       clearance -> eliminates all up/down vertical rattle!
  2. **+2.55 mm Wider Conformal Diameter (`62.05 mm` at belly, `cage_inner_R(z) - 0.12 mm` everywhere)**:
       Follows the true inner rib & collar profile from top to bottom (which non-uniform slicer
       scaling cannot do without colliding at the upper cone!) so the opaque cage ribs and
       magnetic rear door clamp the 360° pear bulb shut all the way around!
  3. **3.1 mm Deep Friction-Snap Shiplap Seam (`0.06 mm` outer hairline, `0.07 mm` radial lock)**:
       Holds the two translucent halves firmly together with zero side gap and zero light leak,
       while still printing 100% upright at `Z = 0` on Plate 02 with **ZERO supports**!
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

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


def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np

    from manifold_seal_utils import ensure_bmesh_watertight

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    ref_frame_stl = Path(cfg["ref_frame_stl"])
    door_stl = Path(cfg["door_stl"])
    spiral_stl = Path(cfg["spiral_stl"])
    out_fdiff = Path(cfg["out_fdiff"])
    out_rdiff = Path(cfg["out_rdiff"])
    render_verify = Path(cfg["render_verify"])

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

    def make_sector_shell(name: str, zs: np.ndarray, r_in_arr: np.ndarray, r_out_arr: np.ndarray, deg_start: float, deg_end: float, n_ang: int = 144):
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

    def export_placed_z0(src_obj, out_path: Path):
        c = clone_obj(src_obj, "Exp_" + out_path.stem)
        vv = np.empty(len(c.data.vertices) * 3, dtype=np.float64)
        c.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        vv[:, 0] -= 0.5 * float(vv[:, 0].min() + vv[:, 0].max())
        vv[:, 1] -= 0.5 * float(vv[:, 1].min() + vv[:, 1].max())
        vv[:, 2] -= float(vv[:, 2].min())
        c.data.vertices.foreach_set("co", vv.ravel())
        c.data.update()

        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        n_op, n_nm = ensure_bmesh_watertight(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(c.data)
        c.data.update()
        bm.free()

        sp = vv.max(axis=0) - vv.min(axis=0)
        print(f"[TightFit Export] {out_path.name}: {sp[0]:.2f} × {sp[1]:.2f} × {sp[2]:.2f} mm | open={n_op}, nonman={n_nm}")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        c.select_set(True)
        bpy.context.view_layer.objects.active = c
        bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True, ascii_format=False)
        bpy.data.objects.remove(c, do_unlink=True)

    # ========================================================================
    # 1. Align Printed `LED_1` & `LED_2` in Exact World Space & Sample `cage_inner_R(z)`!
    # ========================================================================
    bpy.ops.wm.read_factory_settings(use_empty=True)
    frame_obj = import_stl(ref_frame_stl, "Printed_LED_1_Frame")
    door_obj  = import_stl(door_stl, "Printed_LED_2_Door")
    spiral_obj = import_stl(spiral_stl, "Printed_LED_6_Spiral")

    vf = np.empty(len(frame_obj.data.vertices) * 3, dtype=np.float64)
    frame_obj.data.vertices.foreach_get("co", vf)
    vf = vf.reshape(-1, 3)

    # Find exact world axis `(cx1, cy1)` from the round pedestal (`Z_loc = 7.5..9.5 mm`) & shift to `Z_world = Z_loc + 83.58`!
    m_ped = (vf[:, 2] > 7.5) & (vf[:, 2] < 9.5) & (np.abs(vf[:, 0]) < 22.0)
    cx1 = 0.5 * float(vf[m_ped, 0].min() + vf[m_ped, 0].max())
    cy1 = 0.5 * float(vf[m_ped, 1].min() + vf[m_ped, 1].max())
    vf[:, 0] -= cx1
    vf[:, 1] -= cy1
    vf[:, 2] += 83.58
    frame_obj.data.vertices.foreach_set("co", vf.ravel())
    frame_obj.data.update()

    # Align `door_obj` to world coordinates (`Z_min_door = 110.40 mm`, `Y_max_door = -6.50 + 0.60 = -5.90 mm` locator socket lip / `-6.50` bulkhead!)
    vd = np.empty(len(door_obj.data.vertices) * 3, dtype=np.float64)
    door_obj.data.vertices.foreach_get("co", vd)
    vd = vd.reshape(-1, 3)
    vd[:, 0] -= 0.5 * float(vd[:, 0].min() + vd[:, 0].max())
    # Bulkhead flat plane of door is at max(Y) (since LocPins were on Frame and LocSocks were subtracted from Door -> max(Y) of Door IS Y_DOOR_SPLIT = -6.50 mm!)
    vd[:, 1] += (-6.50 - float(vd[:, 1].max()))
    vd[:, 2] += (110.40 - float(vd[:, 2].min()))
    door_obj.data.vertices.foreach_set("co", vd.ravel())
    door_obj.data.update()

    # Align `spiral_obj` to world coordinates (`Z_min = 108.00 mm`, centered at 0,0)
    vs = np.empty(len(spiral_obj.data.vertices) * 3, dtype=np.float64)
    spiral_obj.data.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3)
    vs[:, 0] -= 0.5 * float(vs[:, 0].min() + vs[:, 0].max())
    vs[:, 1] -= 0.5 * float(vs[:, 1].min() + vs[:, 1].max())
    vs[:, 2] += (108.00 - float(vs[:, 2].min()))
    spiral_obj.data.vertices.foreach_set("co", vs.ravel())
    spiral_obj.data.update()

    # Sample exact minimum inner cage radius `r_cage_min(z)` across BOTH Front Cage (`vf`, `Y > 1.5`)
    # and Rear Door (`vd`, `Y < -7.5`) from `Z_w = 113.90` to `226.90 mm` (`113.00 mm` tall = +3.40 mm taller!)
    Z_TF_BOT = 113.90
    Z_TF_TOP = 226.90
    N_Z = 160
    zs_tf = np.linspace(Z_TF_BOT, Z_TF_TOP, N_Z)

    rf_xy = np.sqrt(vf[:, 0] ** 2 + vf[:, 1] ** 2)
    rd_xy = np.sqrt(vd[:, 0] ** 2 + vd[:, 1] ** 2)

    r_cage_raw = np.zeros(N_Z, dtype=np.float64)
    for i, zw in enumerate(zs_tf):
        mf = (np.abs(vf[:, 2] - zw) < 0.85) & (vf[:, 1] > 2.0) & (rf_xy > 9.0) & (rf_xy < 34.5)
        md = (np.abs(vd[:, 2] - zw) < 0.85) & (vd[:, 1] < -8.0) & (rd_xy > 9.0) & (rd_xy < 34.5)
        vals = []
        if np.any(mf):
            vals.append(float(rf_xy[mf].min()))
        if np.any(md):
            vals.append(float(rd_xy[md].min()))
        r_cage_raw[i] = min(vals) if vals else (r_cage_raw[i - 1] if i > 0 else 11.5)

    # Enforce unimodal pear smoothness (monotonically increasing up to the Z~192mm belly peak,
    # then monotonically decreasing to Z_TF_TOP) while NEVER exceeding `r_cage_raw(z) - 0.12 mm`!
    # This eliminates the 0.8mm inward step right below the Z=176mm equatorial belt while keeping
    # 0.12 mm zero-rattle contact across the bottom seat, lower ribs, equatorial belt, belly & top seat!
    RADIAL_CLEARANCE = 0.12  # 0.12 mm per side = 0.24 mm total diametral clearance ("damn close to zero"!)
    WALL_THICK = 2.00        # 2.00 mm crisp rigid translucent wall (5 concentric loops)

    r_cap = r_cage_raw - RADIAL_CLEARANCE
    i_peak = int(np.argmax(r_cap))
    r_mono = r_cap.copy()
    # Backward running minimum from peak down to bottom so `r_mono[0..i_peak]` is strictly non-decreasing
    for i in range(i_peak - 1, -1, -1):
        if r_mono[i] > r_mono[i + 1]:
            r_mono[i] = r_mono[i + 1]
    # Forward running minimum from peak up to top so `r_mono[i_peak..N_Z-1]` is strictly non-increasing
    for i in range(i_peak + 1, N_Z):
        if r_mono[i] > r_mono[i - 1]:
            r_mono[i] = r_mono[i - 1]

    k9 = np.array([1, 3, 7, 12, 14, 12, 7, 3, 1], dtype=np.float64)
    k9 /= k9.sum()
    rc_smooth = np.convolve(np.pad(r_mono, 4, mode="edge"), k9, mode="valid")

    ro_tf = np.zeros(N_Z, dtype=np.float64)
    ri_tf = np.zeros(N_Z, dtype=np.float64)
    for i in range(N_Z):
        # Strictly cap at `r_cap[i]` so zero local rib ever interferes while keeping a silky pear curve!
        ro = min(float(rc_smooth[i]), float(r_cap[i]))
        ro_tf[i] = max(9.8, ro)
        ri_tf[i] = max(7.8, ro_tf[i] - WALL_THICK)

    print(
        f"[TightFit Profile] Height = {Z_TF_TOP - Z_TF_BOT:.2f} mm (+3.40 mm taller!) | "
        f"Max Outer Diameter = {2.0 * ro_tf.max():.2f} mm (+{2.0 * ro_tf.max() - 59.50:.2f} mm wider!) | "
        f"Radial Clearance = {RADIAL_CLEARANCE:.2f} mm"
    )

    # ========================================================================
    # 2. Build Full 360° Zero-Gap Friction-Snap Shiplap Shells (`LED_4` & `LED_5`)
    # ========================================================================
    # `0.03°` angular offset at Y=0 -> `0.03 mm` outer seam (virtually 0.00 mm gap!)
    fdiff_tf = make_sector_shell("LED_4_TightFit_World", zs_tf, ri_tf, ro_tf, 0.04, 179.96, n_ang=144)

    # 3.1 mm Deep (`6.2°`) Friction-Snap Inner Shiplap Tongues on `LED_4` (`0.07 mm` tight radial lock!)
    def make_tight_tongue(name: str, is_left_180: bool):
        bm_t = bmesh.new()
        zs_t = np.linspace(Z_TF_BOT + 1.4, Z_TF_TOP - 1.4, 112)
        n_at = 18
        rows_in, rows_out = [], []
        for zt in zs_t:
            ri_t = float(np.interp(zt, zs_tf, ri_tf))
            ro_b = float(np.interp(zt, zs_tf, ro_tf))
            rm_t = ro_b - 1.04   # Inner tongue outer radius (`0.96 mm` thick tongue!)
            d_end = min(zt - (Z_TF_BOT + 1.4), (Z_TF_TOP - 1.4) - zt)
            protrude_deg = min(6.2, max(0.1, (d_end / 3.2) * 6.2))  # Exact 45° top/bottom lead-in!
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
        tg = make_tight_tongue(f"TightTongue_{is_l}", is_left_180=is_l)
        bool_op(fdiff_tf, tg, "UNION")
        bpy.data.objects.remove(tg, do_unlink=True)

    rdiff_tf = make_sector_shell("LED_5_TightFit_World", zs_tf, ri_tf, ro_tf, 180.04, 359.96, n_ang=144)

    def make_tight_groove(name: str, is_left_180: bool):
        bm_g = bmesh.new()
        zs_g = np.linspace(Z_TF_BOT - 0.5, Z_TF_TOP - 0.8, 112)
        n_ag = 18
        rows_in, rows_out = [], []
        for zg in zs_g:
            ri_g = float(np.interp(zg, zs_tf, ri_tf)) - 1.20
            ro_b = float(np.interp(zg, zs_tf, ro_tf))
            rm_g = ro_b - 0.97   # `rm_g - rm_t = 0.07 mm` snug friction-lock radial clearance!
            d_top_g = max(0.08, min(1.0, ((Z_TF_TOP - 0.8) - zg) / 3.4))  # 45° support-free roof taper!
            depth_deg = 6.7 * d_top_g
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
        gr = make_tight_groove(f"TightGroove_{is_l}", is_left_180=is_l)
        bool_op(rdiff_tf, gr, "DIFFERENCE")
        bpy.data.objects.remove(gr, do_unlink=True)

    # Carve 45° Support-Free Pointed-Arch Rear-Bottom USB-C Cord Pass-Through Notch (`5.40 mm` wide × `6.30 mm` peak)
    # at `(X = 0.0, Y < 0)` on `LED_5_TightFit` so the USB-C cable routes cleanly from `LED_6` out the Rear Door tunnel!
    bm_usb = bmesh.new()
    hw_u = 2.70
    zb_u = Z_TF_BOT - 1.50
    zs_u = Z_TF_BOT + 3.60
    zp_u = zs_u + hw_u  # Exact 45° pointed roof (`Z_loc = 6.30 mm`) -> ZERO supports upright!
    pts_u = [(-hw_u, zb_u), (hw_u, zb_u), (hw_u, zs_u), (0.0, zp_u), (-hw_u, zs_u)]
    vf_u = [bm_usb.verts.new((px, -28.0, pz)) for px, pz in pts_u]
    vb_u = [bm_usb.verts.new((px, -1.0, pz)) for px, pz in pts_u]
    bm_usb.faces.new(list(reversed(vf_u)))
    bm_usb.faces.new(vb_u)
    for k in range(5):
        kn = (k + 1) % 5
        bm_usb.faces.new([vf_u[k], vf_u[kn], vb_u[kn], vb_u[k]])
    usbc_notch = make_obj_from_bmesh(bm_usb, "TightFit_USBC_Notch")
    bool_op(rdiff_tf, usbc_notch, "DIFFERENCE")
    bpy.data.objects.remove(usbc_notch, do_unlink=True)

    # Export both TightFit Diffuser STLs upright at Z = 0!
    export_placed_z0(fdiff_tf, out_fdiff)
    export_placed_z0(rdiff_tf, out_rdiff)

    # ========================================================================
    # 3. Render High-Zoom Cutaway Verification Inside Printed `LED_1` + `LED_2`!
    # ========================================================================
    scene = bpy.context.scene
    avail_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1450

    if not scene.world:
        scene.world = bpy.data.worlds.new("TFWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.05, 0.08, 1.0)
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

    frame_obj.data.materials.append(make_mat("M_Frame", (0.50, 0.54, 0.62, 1.0), 0.32, 0.55))
    door_obj.data.materials.append(make_mat("M_Door", (0.38, 0.44, 0.56, 1.0), 0.32, 0.55))
    spiral_obj.data.materials.append(make_mat("M_Spiral", (0.20, 0.22, 0.28, 1.0), 0.38, 0.1))
    mat_tf = make_mat("M_TightDiff", (0.35, 0.85, 1.00, 1.0), 0.22, 0.0)
    fdiff_tf.data.materials.append(mat_tf)
    rdiff_tf.data.materials.append(mat_tf)

    for lname, dvec, eng in [("Key", (-1.0, -0.8, 0.7), 4.2), ("Fill", (-0.8, 1.0, 0.35), 2.6), ("Rim", (0.6, -0.9, 0.8), 2.8)]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 500.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    # Slice removing `X < 0` on all parts to show the exact 0.12 mm zero-gap seat inside the printed cage!
    for co in (frame_obj, door_obj, spiral_obj, fdiff_tf, rdiff_tf):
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

    cam_d = bpy.data.cameras.new("TFCam")
    cam_d.lens = 60
    cam = bpy.data.objects.new("TFCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = mathutils.Vector((-260.0, -35.0, 174.0))
    cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 170.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    render_verify.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_verify)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved TightFit cutaway verification -> {render_verify.name}")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_60_Flinns_Lantern"
    work_dir = proj_dir / "04_Blender_Working"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    sup_dir = work_dir / "_Superseded_Loose_Diffusers"
    sup_dir.mkdir(parents=True, exist_ok=True)

    # Archive previous loose diffusers so `05_Final_STL_Under500k` stays clean!
    for old_name in ("Flinns_Lantern_LED_4_Front_Diffuser_Shell_mm.stl", "Flinns_Lantern_LED_5_Rear_Diffuser_Shell_mm.stl"):
        old_p = stl_dir / old_name
        if old_p.exists():
            shutil.move(str(old_p), str(sup_dir / old_name))
            print(f"[Archive] Moved previous loose diffuser -> _Superseded_Loose_Diffusers/{old_name}")

    ref_frame = work_dir / "_Printed_V1_LED_1_Reference.stl"
    if not ref_frame.exists():
        ref_frame = stl_dir / "Flinns_Lantern_LED_1_Main_Frame_mm.stl"

    cfg = {
        "ref_frame_stl": str(ref_frame),
        "door_stl": str(stl_dir / "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
        "spiral_stl": str(stl_dir / "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl"),
        "out_fdiff": str(stl_dir / "Flinns_Lantern_LED_4_TightFit_Front_Diffuser_mm.stl"),
        "out_rdiff": str(stl_dir / "Flinns_Lantern_LED_5_TightFit_Rear_Diffuser_mm.stl"),
        "render_verify": str(photos_dir / "14_Flinns_Lantern_Verify_TightFit_Diffuser_ZeroGap.png"),
    }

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
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Blender exited with code {res.returncode}")

    print("\n=== TIGHT-FIT DIFFUSER 2-MANIFOLD & DIMENSION AUDIT ===")
    for k in ("out_fdiff", "out_rdiff"):
        p = Path(cfg[k])
        info = inspect_stl_file(p)
        wt = audit_stl_watertight(p)
        print(f"  {p.name:56s} | {info['triangles']:7,d} tris | {info['size_mb']:5.2f} MB | {wt}")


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
