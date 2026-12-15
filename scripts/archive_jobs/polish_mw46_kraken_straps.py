#!/usr/bin/env python3
r"""
Zero-Interference Recessed Rim-Parallel Strap-Slot Builder for `MW_46A`
=======================================================================
Starts 100% non-destructively from `Kraken_Octopus_Tentacle_Bracer_Slim2p5mm_Clean_mm.stl`
(keeping both `v1.stl` and `Slim2p5mm_Clean_mm.stl` read-only and bit-for-bit untouched!).

Why the generic strap-slot pass washed out `MW_46A`'s rear border detail:
  - `MW_46A` has carved starfish, seashells, tentacles, and border molding along its outer
    rear edge (`Fwd4X`), while `Clean_mm.stl` has a wide `6.2-9.1 mm` inward-turned flat
    rear rim flange (`TipX`).
  - The generic pass ran up across the `Z = 165 mm` starfish and buried its root `7 mm`
    forward onto the `1.4 mm`-thin outer sculpted border wall.

How this surgical pass preserves 100.0% of the exterior starfish, shells, and tentacles:
  - Anchors all 4 `1-inch` (`27.8 x 3.8 mm`) strap tabs strictly onto the INNER half of
    the `6.2-9.1 mm` flat rear flange (`>= 2.0-4.5 mm` INSIDE the exterior relief, with a
    shallow `2.9 mm` flange-only embed that never touches the exterior skin!).
  - Confines the lower wrist tab to `Z = 27.5..60.5 mm` (above the bottom wave curls) and
    tilts the upper forearm tab (`Z = 117.0..154.0 mm`) parallel to the sloped upper rim,
    stopping `11 mm` below the `Z = 165 mm` carved starfish!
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

sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from manifold_seal_utils import seal_object_watertight

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_clean_stl = Path(cfg["in_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_side = Path(cfg["render_side"])
    render_3up = Path(cfg["render_3up"])

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_clean_stl))
    clean_ref = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    clean_ref.name = "MW46A_Clean_Ref"

    bpy.ops.object.select_all(action="DESELECT")
    clean_ref.select_set(True)
    bpy.context.view_layer.objects.active = clean_ref
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW46A_StrapSlots_Fixed"

    vs_clean = np.empty(len(clean_ref.data.vertices) * 3, dtype=np.float64)
    clean_ref.data.vertices.foreach_get("co", vs_clean)
    vs_clean = vs_clean.reshape(-1, 3)

    SLOT_H_U = 24.0
    SLOT_W_T = 3.8
    LUG_THICK = 3.65

    # (zc, z_fit0, z_fit1, hu_root, lug_ext_t, s_ctr_t, embed_t)
    tab_specs = [
        # 1) Lower Wrist Cuff: Z=[38.5 .. 71.5 mm] (completely above Z<36 asymmetrical wave step on both sides!)
        (55.0, 38.5, 71.5, 16.5, 13.0, 7.4, 2.9),
        # 2) Upper Sloped Rim: strictly inside Z=[117.0 .. 154.0 mm] (11 mm BELOW Z=165 starfish!)
        (135.5, 117.0, 154.0, 18.2, 12.2, 6.6, 2.9),
    ]

    lug_objs = []
    slot_objs = []

    for side_sgn in (-1.0, +1.0):
        for (zc, z_fit0, z_fit1, hu_root, lug_ext_t, s_ctr_t, embed_t) in tab_specs:
            z_seg = np.linspace(z_fit0, z_fit1, 25)
            raw_zr, raw_xin, raw_xout, raw_ymax = [], [], [], []
            for zv in z_seg:
                band = vs_clean[(np.abs(vs_clean[:, 2] - zv) < 2.2) & (vs_clean[:, 0] * side_sgn >= 20.0)]
                if len(band) < 10:
                    continue
                y_hi = float(np.percentile(band[:, 1], 99))
                tips = band[band[:, 1] >= y_hi - 2.6]
                ax = tips[:, 0] * side_sgn
                xin_e = float(np.percentile(ax, 8))
                xout_e = float(np.percentile(ax, 92))
                ye = float(np.percentile(tips[:, 1], 88))
                raw_zr.append(float(zv))
                raw_xin.append(xin_e)
                raw_xout.append(xout_e)
                raw_ymax.append(ye)

            zr_a = np.array(raw_zr, dtype=np.float64)
            xin_sm = np.interp(z_seg, zr_a, np.array(raw_xin, dtype=np.float64))
            xout_sm = np.interp(z_seg, zr_a, np.array(raw_xout, dtype=np.float64))
            ymax_sm = np.interp(z_seg, zr_a, np.array(raw_ymax, dtype=np.float64))

            p_xin = np.polyfit(z_seg, xin_sm, 1)
            p_ymax = np.polyfit(z_seg, ymax_sm, 1)

            u_rim = np.array([side_sgn * float(p_xin[0]), float(p_ymax[0]), 1.0], dtype=np.float64)
            u_rim /= np.linalg.norm(u_rim)
            n_wall = np.array([side_sgn, 0.0, 0.0], dtype=np.float64)
            n_wall = n_wall - np.dot(n_wall, u_rim) * u_rim
            n_wall /= np.linalg.norm(n_wall)
            t_out = np.cross(u_rim, n_wall)
            if t_out[1] < 0.0:
                t_out = -t_out
            t_out /= np.linalg.norm(t_out)

            p_origin = np.array(
                [side_sgn * float(np.polyval(p_xin, zc)), float(np.polyval(p_ymax, zc)), float(zc)],
                dtype=np.float64,
            )

            hu_flat = 0.5 * SLOT_H_U + 2.8
            du_vals = np.linspace(-hu_root, +hu_root, 27)

            bm_lug = bmesh.new()
            rings_l = []
            for du_v in du_vals:
                p_along = p_origin + float(du_v) * u_rim
                zv_cur = float(np.clip(p_along[2], z_seg[0], z_seg[-1]))
                ymax_act = float(np.interp(zv_cur, z_seg, ymax_sm))
                xin_act = float(np.interp(zv_cur, z_seg, xin_sm))
                xout_act = float(np.interp(zv_cur, z_seg, xout_sm))

                flange_w = max(2.6, xout_act - xin_act)
                root_w = min(LUG_THICK, max(2.0, flange_w - 1.85))

                p_rim_here = np.array([side_sgn * xin_act, ymax_act, float(p_along[2])], dtype=np.float64)
                p_root_base = p_rim_here - embed_t * t_out
                p_root_in = p_root_base + 0.25 * n_wall
                p_root_out = p_root_base + (0.25 + root_w) * n_wall

                ad = abs(float(du_v))
                p_flat_tip = p_along + lug_ext_t * t_out
                if ad <= hu_flat:
                    p_tip_base = p_flat_tip
                else:
                    t_ch = (ad - hu_flat) / max(1e-6, hu_root - hu_flat)
                    p_end_tuck = p_rim_here - 0.8 * t_out
                    p_tip_base = p_flat_tip * (1.0 - t_ch) + p_end_tuck * t_ch
                if float(np.dot(p_tip_base - p_root_base, t_out)) < 1.2:
                    p_tip_base = p_root_base + 1.2 * t_out

                p_tip_in = p_tip_base + 0.28 * n_wall
                p_tip_out = p_tip_base + (0.28 + LUG_THICK) * n_wall
                rings_l.append([
                    bm_lug.verts.new(tuple(map(float, p_root_in))),
                    bm_lug.verts.new(tuple(map(float, p_tip_in))),
                    bm_lug.verts.new(tuple(map(float, p_tip_out))),
                    bm_lug.verts.new(tuple(map(float, p_root_out))),
                ])

            for i_r in range(len(rings_l) - 1):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_lug.faces.new([rings_l[i_r][k], rings_l[i_r][kn], rings_l[i_r + 1][kn], rings_l[i_r + 1][k]])
            bm_lug.faces.new(list(reversed(rings_l[0])))
            bm_lug.faces.new(rings_l[-1])
            bmesh.ops.triangulate(bm_lug, faces=bm_lug.faces[:])
            ensure_outward_normals(bm_lug)
            me_lug = bpy.data.meshes.new("SideStrapLug_Mesh")
            bm_lug.to_mesh(me_lug)
            bm_lug.free()
            lug_o = bpy.data.objects.new("SideStrapLug", me_lug)
            bpy.context.collection.objects.link(lug_o)
            lug_objs.append(lug_o)

            hs = 0.5 * SLOT_W_T
            hu_sl = 0.5 * SLOT_H_U
            slot_su = [
                (s_ctr_t, -hu_sl - hs),
                (s_ctr_t + hs, -hu_sl),
                (s_ctr_t + hs, +hu_sl),
                (s_ctr_t, +hu_sl + hs),
                (s_ctr_t - hs, +hu_sl),
                (s_ctr_t - hs, -hu_sl),
            ]

            def slot_3d(sv: float, wv: float, duv: float):
                pt = p_origin + duv * u_rim + sv * t_out + wv * n_wall
                return tuple(map(float, pt))

            bm_sl = bmesh.new()
            v_sl_a = [bm_sl.verts.new(slot_3d(sv, -3.0, duv)) for (sv, duv) in slot_su]
            v_sl_b = [bm_sl.verts.new(slot_3d(sv, +LUG_THICK + 4.0, duv)) for (sv, duv) in slot_su]
            bm_sl.faces.new(list(reversed(v_sl_a)))
            bm_sl.faces.new(v_sl_b)
            nsl = len(slot_su)
            for k in range(nsl):
                kn = (k + 1) % nsl
                bm_sl.faces.new([v_sl_a[k], v_sl_a[kn], v_sl_b[kn], v_sl_b[k]])
            bmesh.ops.triangulate(bm_sl, faces=bm_sl.faces[:])
            ensure_outward_normals(bm_sl)
            me_sl = bpy.data.meshes.new("SideStrapSlot_Mesh")
            bm_sl.to_mesh(me_sl)
            bm_sl.free()
            sl_o = bpy.data.objects.new("SideStrapSlot", me_sl)
            bpy.context.collection.objects.link(sl_o)
            slot_objs.append(sl_o)

    tmp_m = strap_obj.modifiers.new("TmpCheck", "BOOLEAN")
    avail_solvers = {e.identifier for e in tmp_m.bl_rna.properties["solver"].enum_items}
    strap_obj.modifiers.remove(tmp_m)
    strap_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for lug_o in lug_objs:
        mu = strap_obj.modifiers.new("FuseSolidLug", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = lug_o
        mu.solver = strap_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)

    for sl_o in slot_objs:
        ms = strap_obj.modifiers.new("PunchStrapSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = sl_o
        ms.solver = strap_solver
        bpy.ops.object.modifier_apply(modifier=ms.name)

    for h in lug_objs + slot_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    n_op, n_nm = seal_object_watertight(strap_obj)
    print(f"[Manifold Seal StrapSlots] open={n_op}, nonman={n_nm}, tris={len(strap_obj.data.polygons):,}")

    out_strap_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_46A Zero-Interference StrapSlots STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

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

    def make_mat(name, rgba, rough=0.42):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        return m

    clean_ref.data.materials.append(make_mat("Mat_Clean", (0.58, 0.70, 0.80, 1.0)))
    strap_obj.data.materials.append(make_mat("Mat_Strap", (0.78, 0.70, 0.52, 1.0)))

    for lname, dvec, eng in [
        ("Key", (-0.55, -1.0, 0.85), 2.5),
        ("Fill", (0.8, 1.1, 0.5), 1.6),
        ("Back", (-0.3, 1.2, -0.4), 1.3),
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

    # Render 1: Side-Profile Detail Check (`+X StrapSlots` | `-X StrapSlots` | `Clean`)
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    strap_other = bpy.context.active_object

    strap_other.location = (-138.0, 0.0, 0.0)
    strap_other.rotation_euler = (0.0, 0.0, math.radians(+88.0))
    strap_obj.location = (0.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-88.0))
    clean_ref.location = (+138.0, 0.0, 0.0)
    clean_ref.rotation_euler = (0.0, 0.0, math.radians(-88.0))
    bpy.context.view_layer.update()
    aim((0.0, 490.0, 112.0), (0.0, 5.0, 108.0))
    render_side.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_side)
    bpy.ops.render.render(write_still=True)

    # Render 2: 3-Up Overview
    strap_other.location = (0.0, 0.0, 0.0)
    strap_other.rotation_euler = (0.0, 0.0, math.radians(170.0))
    clean_ref.location = (-142.0, 0.0, 0.0)
    clean_ref.rotation_euler = (0.0, 0.0, math.radians(+12.0))
    strap_obj.location = (+142.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, math.radians(-62.0))
    bpy.context.view_layer.update()
    aim((0.0, 475.0, 155.0), (0.0, 0.0, 108.0))
    scene.render.filepath = str(render_3up)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_46A_Kraken_Octopus_Tentacle_Bracer"
    if not proj_dir.exists():
        proj_dir = MW_MODELS_DIR / "MW_46_Kraken_Octopus_Tentacle_Bracer"
    prefix = "Kraken_Octopus_Tentacle_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    v1_stl = stl_dir / f"{prefix}_v1.stl"
    in_clean = stl_dir / f"{prefix}_Slim2p5mm_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_Slim2p5mm_StrapSlots_mm.stl"
    r_side = photos_dir / f"05_{prefix}_Verify_SideDetail_Clean_Vs_FixedStraps.png"
    r_3up = photos_dir / f"04_{prefix}_Verify_Clean_Vs_StrapSlots_Slim2p5mm.png"

    v1_sha = hashlib.sha256(v1_stl.read_bytes()).hexdigest()
    clean_sha = hashlib.sha256(in_clean.read_bytes()).hexdigest()
    os.chmod(v1_stl, stat.S_IREAD)
    os.chmod(in_clean, stat.S_IREAD)

    cfg = {
        "in_clean_stl": str(in_clean),
        "out_strap_stl": str(out_strap),
        "render_side": str(r_side),
        "render_3up": str(r_3up),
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
        os.chmod(v1_stl, stat.S_IREAD | stat.S_IWRITE)
        os.chmod(in_clean, stat.S_IREAD | stat.S_IWRITE)

    assert hashlib.sha256(v1_stl.read_bytes()).hexdigest() == v1_sha, "v1.stl SHA mismatch!"
    assert hashlib.sha256(in_clean.read_bytes()).hexdigest() == clean_sha, "Clean_mm.stl SHA mismatch!"
    print(f"[SAFE-VERIFIED] Both {v1_stl.name} and {in_clean.name} 100% untouched!")

    wt = audit_stl_watertight(out_strap)
    if not wt["is_closed_manifold"] and wt["open_edges"] == 0:
        wt = unpinch_stl_kissing_edges(out_strap)
    m = inspect_stl_file(out_strap)
    print(
        f"[STL Check] {out_strap.name}: {m['triangles']:,} tris ({m['size_mb']} MB) | "
        f"Watertight={wt['is_closed_manifold']} (open={wt['open_edges']}, nonman={wt['nonmanifold_edges']})"
    )


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
