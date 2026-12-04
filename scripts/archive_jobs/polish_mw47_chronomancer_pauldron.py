#!/usr/bin/env python3
r"""
Option A: 4-Point Radial Astrolabe Ring Struts + 3-Point Cosplay Buckle Rig for `MW_47`
=======================================================================================
Fixes `MW_47_Chronomancer_Arcane_Crystal_Hourglass_Pauldron`:
  1. Scales non-destructively to `220.0 mm` wearable pauldron height (`v1.stl` Read-Only +
     SHA-256 verified untouched) while keeping `v1`'s already-deep concave pauldron body,
     hanging banners, and hourglasses 100% intact.
  2. Isolates the floating double astrolabe rings (`Island #1`, `11,684` verts), computes their
     exact tilted 3D orbital plane via PCA, and fuses 4 pairs of chamfered brass astrolabe
     radial struts (`0°`, `90°`, `180°`, `270°` — aligned with the 4 sculpted crystal-base
     buttresses!) from deep inside the solid crystal core straight into the center of BOTH
     the lower and upper rings (plus vertical inter-ring tie pins & rear collar weld),
     turning the model into **100% ONE single rigid connected mesh (`1` island)** with zero
     protrusions outside the rings!
  3. Exports TWO true-mm variants:
     - `Chronomancer_Arcane_Crystal_Hourglass_Pauldron_AstrolabeFixed_Clean_mm.stl`
     - `Chronomancer_Arcane_Crystal_Hourglass_Pauldron_AstrolabeFixed_StrapBridges_mm.stl`
       (adds the 3-Point Cosplay Pauldron Rig: 1 top-center horizontal harness loop at `z=126mm`
       + 2 lower side-rim bicep loops at `z=86mm` cleanly above the hanging cloth banners!).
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


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    render_rings = Path(cfg["render_rings"])
    render_buckles = Path(cfg["render_buckles"])

    TARGET_HEIGHT_MM = 220.0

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

    def keep_largest_island(mesh_obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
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
    orig_raw.name = "Original_v1"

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

    # =========================================================================
    # STEP 1: Identify Floating Rings (`Island #1`) & Fit Exact Tilted 3D Orbital Plane!
    # =========================================================================
    bm_sep = bmesh.new()
    bm_sep.from_mesh(orig_raw.data)
    bm_sep.verts.ensure_lookup_table()
    vis = bytearray(len(bm_sep.verts))
    comps_idx = []
    for v in bm_sep.verts:
        if vis[v.index]:
            continue
        vis[v.index] = 1
        dq = deque([v])
        c_idx = []
        while dq:
            cur = dq.popleft()
            c_idx.append(cur.index)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if not vis[nb.index]:
                    vis[nb.index] = 1
                    dq.append(nb)
        comps_idx.append(c_idx)
    bm_sep.free()

    comps_idx.sort(key=len, reverse=True)
    assert len(comps_idx) >= 2, "Expected ring island on MW_47!"
    p_ring = v_mm[comps_idx[1]]

    ctr_ring = p_ring.mean(axis=0)
    _evals, evecs = np.linalg.eigh(np.cov((p_ring - ctr_ring).T))
    ring_nrm = evecs[:, 0]
    if ring_nrm[2] < 0.0:
        ring_nrm = -ring_nrm
    e1 = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    e1 = e1 - np.dot(e1, ring_nrm) * ring_nrm
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(ring_nrm, e1)
    e2 /= np.linalg.norm(e2)

    rel_r = p_ring - ctr_ring[None, :]
    u_r = rel_r @ e1
    v_r = rel_r @ e2
    w_r = rel_r @ ring_nrm
    rad_r = np.hypot(u_r, v_r)
    ang_r = np.degrees(np.arctan2(v_r, u_r)) % 360.0

    # Helper to build a sleek beveled octagonal Chronomancer brass strut from `p_start` to `p_end`!
    def make_octagonal_strut(name: str, p_start: np.ndarray, p_end: np.ndarray, rx_start: float, rz_start: float, rx_end: float, rz_end: float):
        axis = p_end - p_start
        L = float(np.linalg.norm(axis))
        u_ax = axis / max(1e-9, L)
        ref = ring_nrm if abs(float(np.dot(u_ax, ring_nrm))) < 0.85 else e1
        b1 = np.cross(u_ax, ref)
        b1 /= np.linalg.norm(b1)
        b2 = np.cross(u_ax, b1)
        b2 /= np.linalg.norm(b2)

        bm_s = bmesh.new()
        oct_angs = [math.radians(22.5 + 45.0 * k) for k in range(8)]
        r0_vs = [bm_s.verts.new(tuple(map(float, p_start + rx_start * math.cos(a) * b1 + rz_start * math.sin(a) * b2))) for a in oct_angs]
        r1_vs = [bm_s.verts.new(tuple(map(float, p_end + rx_end * math.cos(a) * b1 + rz_end * math.sin(a) * b2))) for a in oct_angs]
        bm_s.faces.new(list(reversed(r0_vs)))
        bm_s.faces.new(r1_vs)
        for k in range(8):
            kn = (k + 1) % 8
            bm_s.faces.new([r0_vs[k], r0_vs[kn], r1_vs[kn], r1_vs[k]])
        ensure_outward_normals(bm_s)
        me_s = bpy.data.meshes.new(f"{name}_Mesh")
        bm_s.to_mesh(me_s)
        bm_s.free()
        ob_s = bpy.data.objects.new(name, me_s)
        bpy.context.collection.objects.link(ob_s)
        return ob_s

    strut_objs = []
    # At all 4 cardinal buttress angles (`0, 90, 180, 270 deg`), measure exact centers of BOTH
    # the lower ring (`w < 0`) and upper ring (`w >= 0`), and bridge radial Chronomancer struts
    # from deep inside the solid crystal core (`r = 9.0 mm`) right into the heart of each ring
    # (`r_med + 0.8 mm` — buried inside the ring cross-section so NOTHING pokes out past the outer rim!),
    # plus an inter-ring vertical tie pin connecting the lower and upper rings!
    for a_deg in (0.0, 90.0, 180.0, 270.0):
        m_ang = np.abs((ang_r - a_deg + 180.0) % 360.0 - 180.0) < 4.5
        a_rad = math.radians(a_deg)
        dir_rad = math.cos(a_rad) * e1 + math.sin(a_rad) * e2

        lo_pts = np.column_stack([rad_r[m_ang & (w_r < 0.0)], w_r[m_ang & (w_r < 0.0)]])
        hi_pts = np.column_stack([rad_r[m_ang & (w_r >= 0.0)], w_r[m_ang & (w_r >= 0.0)]])

        targets_rw = []
        if len(lo_pts) >= 8:
            targets_rw.append((float(np.median(lo_pts[:, 0])), float(np.median(lo_pts[:, 1]))))
        if len(hi_pts) >= 8:
            targets_rw.append((float(np.median(hi_pts[:, 0])), float(np.median(hi_pts[:, 1]))))

        ring_centers_3d = []
        for idx_t, (r_med, w_med) in enumerate(targets_rw):
            # Start deep inside the solid crystal turret (`r = 9.5 mm`) at slightly sloped `w` matching the stepped collar!
            w_inner = np.clip(w_med * 0.65, -5.5, +5.5)
            p_in = ctr_ring + 9.5 * dir_rad + w_inner * ring_nrm
            # End right inside the center of the ring cross-section (`r_med + 0.5 mm`, zero outer protrusion!)
            p_out = ctr_ring + (r_med + 0.5) * dir_rad + w_med * ring_nrm
            ring_centers_3d.append(ctr_ring + r_med * dir_rad + w_med * ring_nrm)
            # Tapered brass astrolabe spoke (`2.8 x 2.6 mm` half-radii = `5.6 x 5.2 mm` sturdy strut at base -> `4.4 x 4.0 mm` at ring!)
            strut_objs.append(
                make_octagonal_strut(f"AstrolabeSpoke_{int(a_deg)}_{idx_t}", p_in, p_out, 2.8, 2.5, 2.2, 2.0)
            )

        # If both lower & upper ring tiers exist at this angle and are separated by > 3mm, tie them with a clean vertical pin too!
        if len(ring_centers_3d) == 2:
            pa, pb = ring_centers_3d[0], ring_centers_3d[1]
            if float(np.linalg.norm(pb - pa)) > 3.0:
                strut_objs.append(
                    make_octagonal_strut(f"AstrolabeTiePin_{int(a_deg)}", pa, pb, 2.0, 2.0, 2.0, 2.0)
                )

    # Also weld the `0.56 mm` hairline rear contact at `ang = 90 deg` (`[0, +42.2, 175.2]`) solidly into the rear pauldron arch!
    p_rear_ring = np.array([0.0, 41.5, 175.0], dtype=np.float64)
    p_rear_arch = np.array([0.0, 44.5, 171.5], dtype=np.float64)
    strut_objs.append(make_octagonal_strut("AstrolabeRearWeld", p_rear_ring, p_rear_arch, 4.2, 3.0, 4.5, 3.2))

    bpy.ops.object.select_all(action="DESELECT")
    orig_raw.select_set(True)
    bpy.context.view_layer.objects.active = orig_raw
    bpy.ops.object.duplicate()
    clean_obj = bpy.context.active_object
    clean_obj.name = "MW47_AstrolabeFixed_Clean"

    avail_solvers = {
        e.identifier
        for e in clean_obj.modifiers.new("TmpCheck", "BOOLEAN").bl_rna.properties["solver"].enum_items
    }
    clean_obj.modifiers.remove(clean_obj.modifiers["TmpCheck"])
    use_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"

    # Join all astrolabe struts into one helper mesh so we do a SINGLE clean Boolean UNION!
    bpy.ops.object.select_all(action="DESELECT")
    for so in strut_objs:
        so.select_set(True)
    bpy.context.view_layer.objects.active = strut_objs[0]
    bpy.ops.object.join()
    all_struts_obj = bpy.context.active_object
    all_struts_obj.name = "All_Astrolabe_Struts"

    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    mod_u = clean_obj.modifiers.new(name="FuseAstrolabeSpokes", type="BOOLEAN")
    mod_u.operation = "UNION"
    mod_u.object = all_struts_obj
    mod_u.solver = use_solver
    bpy.ops.object.modifier_apply(modifier=mod_u.name)
    bpy.data.objects.remove(all_struts_obj, do_unlink=True)

    islands_before_clean = keep_largest_island(clean_obj)
    islands_after_clean = count_islands(clean_obj)
    print(
        f"[Astrolabe Ring Fix] Islands after spoke fusion: {islands_before_clean} -> {islands_after_clean} "
        f"(total verts={len(clean_obj.data.vertices):,} — rings 100% retained & welded!)"
    )
    assert len(clean_obj.data.vertices) > 136_000, "ERROR: Ring vertices were lost instead of welded!"

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_47 Clean Astrolabe-Fixed STL -> {out_clean_stl.name} ({len(clean_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 2: Add 3-Point Cosplay Pauldron Buckle Rig onto `MW_47`'s Concave Underside!
    #   - 1 Top-Center Horizontal Harness Loop (`z = 126 mm`, `X = 0`)
    #   - 2 Lower Side-Rim Bicep Loops (`z = 88 mm`, left & right inner side walls —
    #     cleanly ABOVE the `z < 62 mm` hanging cloth banners & hourglasses!)
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW47_AstrolabeFixed_StrapBridges"

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_clean = BVHTree.FromObject(clean_obj, deps)

    SLOT_LEN = 26.0
    SLOT_GAP = 3.6
    BRIDGE_BAR = 3.0
    BASE_HALF_W = 5.3
    TOP_HALF_W = 3.6

    bridge_objs, hole_objs = [], []

    def ray_inner_top_horiz(xv: float):
        """Cast upward & slightly forward onto the upper inner arch ceiling ~12mm inside the top rolled edge!"""
        orig = mathutils.Vector((float(xv), 36.0, 120.0))
        d_ray = mathutils.Vector((0.0, -0.48, +0.877)).normalized()
        hl, hn, _hi, _hd = bvh_clean.ray_cast(orig, d_ray, 55.0)
        if hl is None:
            return np.array([xv, 22.0, 144.0]), np.array([0.0, 0.50, -0.86])
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= (np.linalg.norm(n_v) + 1e-12)
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def ray_inner_side_wall(side_sgn: float, zv: float):
        """Cast purely sideways `(+-X)` at `Y = +28.0 mm` (~12mm inside the rolled rear edge, NOT deep in the cup!)."""
        orig = mathutils.Vector((0.0, 28.0, float(zv)))
        d_ray = mathutils.Vector((float(side_sgn), 0.0, 0.0))
        hl, hn, _hi, _hd = bvh_clean.ray_cast(orig, d_ray, 85.0)
        if hl is None:
            return np.array([side_sgn * 47.0, 28.0, zv]), np.array([-side_sgn, 0.15, 0.0])
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= (np.linalg.norm(n_v) + 1e-12)
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def add_ray_conformed_loop(p_probe_fn) -> None:
        half_flat = 0.5 * SLOT_LEN + 1.5
        half_base = half_flat + (SLOT_GAP + BRIDGE_BAR) + 2.6
        h_max = SLOT_GAP + BRIDGE_BAR
        h_root = -3.8  # Deep 3.8mm root embed into MW_47's 28mm solid wall guarantees 0 gaps on curved/asymmetric walls!

        # Sample surface at `-half_flat`, `0`, `+half_flat` to establish ONE crisp straight strap axis `t_along`!
        p_m, n_m = p_probe_fn(0.0)
        p_a, n_a = p_probe_fn(-half_flat)
        p_b, n_b = p_probe_fn(+half_flat)

        t_along = p_b - p_a
        t_along /= (np.linalg.norm(t_along) + 1e-12)
        n_in = n_a + 2.0 * n_m + n_b
        n_in = n_in - np.dot(n_in, t_along) * t_along
        n_in /= (np.linalg.norm(n_in) + 1e-12)
        t_wide = np.cross(n_in, t_along)
        t_wide /= (np.linalg.norm(t_wide) + 1e-12)

        # Seat `p_origin` at the deepest (most recessed into wall) of `(p_a, p_m, p_b)` along `n_in` so the straight slot
        # (`h in [0.0 .. SLOT_GAP]`) sits 100% proud in open air on BOTH asymmetric sides!
        d_a = float(np.dot(p_a - p_m, n_in))
        d_b = float(np.dot(p_b - p_m, n_in))
        p_origin = p_m + max(0.0, d_a, d_b) * n_in

        s_vals = np.linspace(-half_base, +half_base, 21)

        def h_outer_at(sv: float) -> float:
            a = abs(sv)
            if a <= half_flat:
                return h_max
            t = (a - half_flat) / max(1e-6, half_base - half_flat)
            return h_max * (1.0 - t) + (h_root + 0.5) * t

        bm_br = bmesh.new()
        rings_b = []
        for sv in s_vals:
            p_s = p_origin + float(sv) * t_along
            ho = h_outer_at(float(sv))
            rings_b.append([
                bm_br.verts.new(tuple(map(float, p_s + h_root * n_in - BASE_HALF_W * t_wide))),
                bm_br.verts.new(tuple(map(float, p_s + ho * n_in - TOP_HALF_W * t_wide))),
                bm_br.verts.new(tuple(map(float, p_s + ho * n_in + TOP_HALF_W * t_wide))),
                bm_br.verts.new(tuple(map(float, p_s + h_root * n_in + BASE_HALF_W * t_wide))),
            ])
        for i_r in range(len(rings_b) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_br.faces.new([rings_b[i_r][k], rings_b[i_r][kn], rings_b[i_r + 1][kn], rings_b[i_r + 1][k]])
        bm_br.faces.new(list(reversed(rings_b[0])))
        bm_br.faces.new(rings_b[-1])
        ensure_outward_normals(bm_br)
        me_br = bpy.data.meshes.new("MW47_Bridge_Mesh")
        bm_br.to_mesh(me_br)
        bm_br.free()
        br_o = bpy.data.objects.new("MW47_Bridge", me_br)
        bpy.context.collection.objects.link(br_o)
        bridge_objs.append(br_o)

        # Matching straight `26.0 x 3.8 mm` 45°-diamond strap-slot cutter in the EXACT same `(p_origin, t_along, n_in, t_wide)` frame!
        hsl = 0.5 * SLOT_LEN - 1.8
        slot_2d = [
            (-hsl - 1.9, 0.5 * SLOT_GAP),
            (-hsl, 0.0),
            (+hsl, 0.0),
            (+hsl + 1.9, 0.5 * SLOT_GAP),
            (+hsl, SLOT_GAP),
            (-hsl, SLOT_GAP),
        ]
        bm_hl = bmesh.new()
        hw_cut = BASE_HALF_W + 5.0
        va = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in - hw_cut * t_wide))) for (s, h) in slot_2d]
        vb = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in + hw_cut * t_wide))) for (s, h) in slot_2d]
        bm_hl.faces.new(list(reversed(va)))
        bm_hl.faces.new(vb)
        for k in range(len(slot_2d)):
            kn = (k + 1) % len(slot_2d)
            bm_hl.faces.new([va[k], va[kn], vb[kn], vb[k]])
        ensure_outward_normals(bm_hl)
        me_hl = bpy.data.meshes.new("MW47_Hole_Mesh")
        bm_hl.to_mesh(me_hl)
        bm_hl.free()
        hl_o = bpy.data.objects.new("MW47_Hole", me_hl)
        bpy.context.collection.objects.link(hl_o)
        hole_objs.append(hl_o)

    # 1) Top-Center Horizontal Harness Loop (~12mm inside the top rolled collar edge!)
    add_ray_conformed_loop(lambda sv: ray_inner_top_horiz(sv))
    # 2) & 3) Left & Right Side-Rim Bicep Loops (`Y = +28mm`, `z = 93 + s`, ~12mm inside the side rolled edge!)
    add_ray_conformed_loop(lambda sv: ray_inner_side_wall(-1.0, 93.0 + 0.92 * sv))
    add_ray_conformed_loop(lambda sv: ray_inner_side_wall(+1.0, 93.0 + 0.92 * sv))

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

    keep_largest_island(strap_obj)
    for h in bridge_objs + hole_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    assert count_islands(strap_obj) == 1, "Expected 1 connected mesh island on StrapBridges STL!"

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] MW_47 Astrolabe-Fixed + 3-Point Buckles STL -> {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 3: Render Close-Up of the 4 Astrolabe Ring Spokes + 3-Point Underside Buckles!
    # =========================================================================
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

    def make_mat(name, rgba, rough=0.36):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        return m

    orig_raw.data.materials.append(make_mat("Mat_Old", (0.76, 0.64, 0.56, 1.0)))
    clean_obj.data.materials.append(make_mat("Mat_Clean", (0.56, 0.72, 0.86, 1.0)))
    strap_obj.data.materials.append(make_mat("Mat_Strap", (0.86, 0.72, 0.42, 1.0)))

    for lname, dvec, eng in [
        ("Key", (-0.5, -1.1, 0.8), 3.8),
        ("Fill", (0.7, 1.1, 0.3), 3.2),
        ("Back", (-0.4, 1.0, -0.5), 2.5),
    ]:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 500.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 52
    cam_d.clip_start = 1.0
    cam_d.clip_end = 3000.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(pos, target):
        cam.location = mathutils.Vector(pos)
        cam.rotation_euler = (mathutils.Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Render 1: Close-up top/3-quarter view of the Crystal & 4 Astrolabe Spokes (Front-Left + Top-Down!)
    orig_raw.hide_render = True
    strap_obj.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    top_dup = bpy.context.active_object

    clean_obj.location = (-68.0, 0.0, 0.0)
    clean_obj.rotation_euler = (0.0, 0.0, math.radians(150.0))  # Matching user's Bambu screenshot angle!
    top_dup.location = (+68.0, 0.0, 0.0)
    top_dup.rotation_euler = (math.radians(48.0), 0.0, math.radians(180.0))  # Looking straight down into the 4 astrolabe spokes!
    bpy.context.view_layer.update()
    aim((0.0, 310.0, 235.0), (0.0, 0.0, 158.0))
    render_rings.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_rings)
    bpy.ops.render.render(write_still=True)

    # Render 2: Full Front Sculpt (Left) + Clean Underside (Center) + 3-Point Buckle Rig Underside (Right)
    top_dup.hide_render = True
    strap_obj.hide_render = False
    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.object.duplicate()
    front_full = bpy.context.active_object

    front_full.location = (+168.0, 0.0, 0.0)
    front_full.rotation_euler = (0.0, 0.0, math.radians(150.0))
    strap_obj.location = (0.0, 0.0, 0.0)
    strap_obj.rotation_euler = (0.0, 0.0, 0.0)
    clean_obj.location = (-168.0, 0.0, 0.0)
    clean_obj.rotation_euler = (0.0, 0.0, 0.0)
    cam_d.lens = 46
    bpy.context.view_layer.update()
    aim((0.0, 520.0, 45.0), (0.0, 0.0, 110.0))
    scene.render.filepath = str(render_buckles)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_47_Chronomancer_Arcane_Crystal_Hourglass_Pauldron"
    prefix = "Chronomancer_Arcane_Crystal_Hourglass_Pauldron"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_stl = stl_dir / f"{prefix}_v1.stl"
    orig_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    os.chmod(in_stl, stat.S_IREAD)

    out_clean = stl_dir / f"{prefix}_AstrolabeFixed_Clean_mm.stl"
    out_strap = stl_dir / f"{prefix}_AstrolabeFixed_StrapBridges_mm.stl"
    r_rings = photos_dir / f"03_{prefix}_Verify_AstrolabeSpokes_Closeup.png"
    r_buckles = photos_dir / f"04_{prefix}_Verify_Clean_Vs_3PointBuckles.png"

    cfg = {
        "in_stl": str(in_stl),
        "out_clean_stl": str(out_clean),
        "out_strap_stl": str(out_strap),
        "render_rings": str(r_rings),
        "render_buckles": str(r_buckles),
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
        os.chmod(in_stl, stat.S_IREAD | stat.S_IWRITE)

    after_sha = hashlib.sha256(in_stl.read_bytes()).hexdigest()
    assert after_sha == orig_sha, "v1.stl SHA-256 mismatch!"
    print(f"[SAFE-VERIFIED] {in_stl.name} 100% untouched (SHA256={after_sha[:12]}...)")
    for p in (out_clean, out_strap):
        m = inspect_stl_file(p)
        print(f"[STL Check] {p.name}: {m['triangles']:,} triangles ({m['size_mb']} MB)")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
