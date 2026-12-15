#!/usr/bin/env python3
r"""
EmberCore Holy Hand Grenade 2-Half Snap-Lock Splitter & Drop-In LED Tray Generator
==================================================================================
Takes `MW_35_EmberCore_Holy_Hand_Grenade`, normalizes to real-world 200.0 mm prop height,
and generates a glue-free, hardware-free 3-part illuminated prop assembly in
`05_Final_STL_Under500k/`:

  1. `EmberCore_Holy_Hand_Grenade_v1.stl`
       Full 1-piece uncut prop scaled to 200.0 mm height (ready for Bambu Studio).
  2. `EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl`
       Upper filigree sphere + 100% uncut Front/Back Skulls & V-Shield Plaques +
       100% uncut Riveted Equatorial Belt + 100% uncut Hanging Spoon Lever +
       Crown & Cross + 4 internal snap-detent receiver grooves inside the solid belt.
  3. `EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl`
       Lower openwork filigree hemisphere + conformal 10.6 mm telescoping spigot collar
       (with Front/Back V-plaque anti-rotation keyways, nose-hole dips so the collar is
       100% invisible from outside, 4 slotted flex snap-detent latches at +-40/+-140 deg,
       and an internal 45-deg support-free shelf ledge).
  4. `EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl`
       Flat-printing removable spoked LED / tea-light / puck-light / WS2812B carrier disk
       that drops onto the internal collar shelf so light shines 360 deg through BOTH
       the upper and lower filigree hemispheres!

Plus 3 Headless Blender 5.2 Verification Renders in `07_Real_Print_Photos/`:
  - `08_EmberCore_Holy_Hand_Grenade_Verify_CrossSection_SnapCollar.png`
  - `09_EmberCore_Holy_Hand_Grenade_Verify_Assembled_Closed.png`
  - `10_EmberCore_Holy_Hand_Grenade_Verify_Exploded_3Part_LED_Kit.png`

Usage:
  python c:\P\CosplayDad3D\scripts\split_holy_hand_grenade.py
"""

from __future__ import annotations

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


# ============================================================================
# PART A: Runs INSIDE Headless Blender (`bpy`)
# ============================================================================
def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    raw_or_dec_stl = Path(cfg["input_stl"])
    out_v1_mm = Path(cfg["out_v1_mm"])
    out_upper = Path(cfg["out_upper"])
    out_lower = Path(cfg["out_lower"])
    out_tray = Path(cfg["out_tray"])
    render_cross = Path(cfg["render_cross"])
    render_closed = Path(cfg["render_closed"])
    render_exploded = Path(cfg["render_exploded"])
    target_height_mm = float(cfg.get("target_height_mm", 200.0))

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def export_stl(obj, p: Path):
        p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(
                filepath=str(p), export_selected_objects=True, ascii_format=False
            )
        else:
            bpy.ops.export_mesh.stl(filepath=str(p), use_selection=True, ascii=False)

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        return o

    def bool_op(target_obj, cutter_obj, operation: str, solver_pref: str = "FLOAT"):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        solvers = {i.identifier for i in mod.bl_rna.properties["solver"].enum_items}
        if solver_pref in solvers:
            mod.solver = solver_pref
        else:
            mod.solver = "FLOAT" if "FLOAT" in solvers else ("FAST" if "FAST" in solvers else "EXACT")
        if hasattr(mod, "use_self"):
            mod.use_self = False
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def keep_significant_islands(obj, min_verts: int = 120):
        """Remove any tiny stray boolean crumbs (< min_verts) while keeping all real geometry."""
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        visited = set()
        to_delete = []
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
            if len(comp) < min_verts:
                to_delete.extend(comp)
        if to_delete:
            print(f"[{obj.name}] Cleaned {len(to_delete)} stray crumb vertices.")
            bmesh.ops.delete(bm, geom=to_delete, context="VERTS")
            bm.to_mesh(obj.data)
            obj.data.update()
        bm.free()

    # 1. Import & normalize scale to 200.0 mm height, centered on the crown/sphere axis!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    master = import_stl(raw_or_dec_stl, "Grenade_Master_200mm")

    v = np.empty(len(master.data.vertices) * 3, dtype=np.float64)
    master.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)

    z_span_raw = float(v[:, 2].max() - v[:, 2].min())
    if abs(z_span_raw - target_height_mm) > 0.5:
        scale_factor = target_height_mm / z_span_raw
        v *= scale_factor
        print(f"[Grenade Split] Scaled mesh by {scale_factor:.4f}x -> {target_height_mm:.1f} mm height")

    v[:, 2] -= v[:, 2].min()
    # Align X, Y origin precisely to the central crown/fuze axis (excluding the +X hanging spoon!)
    crown_mask = (v[:, 2] > 0.715 * target_height_mm) & (v[:, 2] < 0.800 * target_height_mm)
    cx = 0.5 * float(v[crown_mask, 0].min() + v[crown_mask, 0].max())
    cy = 0.5 * float(v[crown_mask, 1].min() + v[crown_mask, 1].max())
    v[:, 0] -= cx
    v[:, 1] -= cy
    v[:, 2] -= v[:, 2].min()

    master.data.vertices.foreach_set("co", v.ravel())
    master.data.update()

    mn = v.min(axis=0)
    mx = v.max(axis=0)
    print(
        f"[Grenade Split] Normalized 1:1mm Master Bounds: "
        f"X=[{mn[0]:.2f}, {mx[0]:.2f}], Y=[{mn[1]:.2f}, {mx[1]:.2f}], Z=[{mn[2]:.2f}, {mx[2]:.2f}]"
    )

    # Export updated 1:1 mm full uncut v1.stl so it opens at real size in Bambu Studio
    export_stl(master, out_v1_mm)

    # 2. Sample exact inner belt wall radius R_belt(theta) across Z = 46.2 .. 57.5 mm!
    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(master, deps)

    N_TH = 360
    thetas = np.linspace(-math.pi, math.pi, N_TH, endpoint=False)
    r_belt_raw = np.full(N_TH, 47.0, dtype=np.float64)

    z_samples = np.linspace(46.2, 57.5, 16)
    for i, th in enumerate(thetas):
        dx, dy = math.cos(th), math.sin(th)
        d_vec = mathutils.Vector((dx, dy, 0.0))
        hits = []
        for zs in z_samples:
            # Skip above Z=52.5 near +-90 deg where the skull's open nose hole begins
            deg = math.degrees(th)
            if (abs(abs(deg) - 90.0) < 22.0) and zs > 52.0:
                continue
            loc, _norm, _idx, dist = bvh.ray_cast(mathutils.Vector((0.0, 0.0, float(zs))), d_vec, 70.0)
            if loc is not None and 42.0 < dist < 56.0:
                hits.append(dist)
        if hits:
            r_belt_raw[i] = min(hits)

    # Conservative min-window (half-width 3 deg) + circular smoothing so spigot never snags
    r_belt_min = np.array(
        [min(r_belt_raw[(i + k) % N_TH] for k in range(-3, 4)) for i in range(N_TH)],
        dtype=np.float64,
    )
    kernel = np.array([1, 2, 3, 4, 3, 2, 1], dtype=np.float64)
    kernel /= kernel.sum()
    padded = np.concatenate([r_belt_min[-3:], r_belt_min, r_belt_min[:3]])
    r_belt = np.convolve(padded, kernel, mode="valid")
    print(
        f"[Grenade Split] Sampled conformal inner belt radius: "
        f"min={r_belt.min():.2f} mm (at Y skulls), max={r_belt.max():.2f} mm (at X sides)"
    )

    # 3. Define the 3D Seam Cutter Surface `z_seam(r, theta)` and Spoon-Safe Outer Boundary `r_cut_outer(theta)`!
    #    - Base seam Z = 45.20 mm (sits dead flush under the lower riveted belt!)
    #    - Front (-Y, -90 deg) & Back (+Y, +90 deg) Skull V-Shield Plaques:
    #      For |x| <= 20.6 mm and |y| > 24.0 mm, z dips smoothly in a crisp V to Z = 37.10 mm at x = 0!
    #    - Spoon side (+X, theta near 0 deg):
    #      Outer boundary stops at R = 53.6 mm within |y| <= 15.5 mm (right inside the empty air gap
    #      between the sphere [r<=52.6mm] and the hanging spoon lever + scroll bracket [x>=54.5mm]!),
    #      and slopes down slightly at the outer rim (r > 51.8 mm) to Z = 42.2 mm so the spoon's upper
    #      scroll bracket stays 100% uncut on the Upper Shell!
    Z_BELT_SEAM = 45.20
    Z_V_TIP = 38.30
    V_HALF_X = 15.20
    KERF_HALF = 0.09  # 0.18 mm total vertical seam gap for crisp paint/print fit

    def seam_z_at(x: float, y: float) -> float:
        z = Z_BELT_SEAM
        # Front & Back Skull Shield Plaque V-Notch (hugs exact 24-deg lower plaque bevel!)
        if abs(y) > 36.0 and abs(x) < V_HALF_X:
            v_z = Z_V_TIP + (Z_BELT_SEAM - Z_V_TIP) * (abs(x) / V_HALF_X)
            w = min(1.0, max(0.0, (abs(y) - 36.0) / 8.0))
            z = (1.0 - w) * z + w * v_z
        # Spoon scroll-bracket relief on +X (x > 51.2 mm, |y| < 15.5 mm)
        if x > 51.2 and abs(y) < 15.5:
            wy = 1.0 - min(1.0, max(0.0, (abs(y) - 11.0) / 4.5))
            wx = min(1.0, (x - 51.2) / 2.4)
            z = min(z, Z_BELT_SEAM - 3.2 * wx * wy)
        return z

    def cutter_outer_r(th: float) -> float:
        # On +X spoon side (|y| < 16.0 mm, cos(th) > 0), cap x at 53.55 mm so we NEVER touch the spoon!
        ct = math.cos(th)
        st = math.sin(th)
        if ct > 0.5:
            # At r=54, |y| = 54 * |st|. Keep x <= 53.55 when |y| <= 15.8 mm, smoothly expanding outside
            y_approx = 56.0 * abs(st)
            if y_approx < 15.2:
                return 53.55 / ct
            elif y_approx < 20.5:
                t = (y_approx - 15.2) / (20.5 - 15.2)
                r_cap = 53.55 / ct
                return (1.0 - t) * r_cap + t * 72.0
        return 72.0

    def build_bowl_cutter_volume(z_shift: float, name: str):
        """
        Watertight polar-grid solid covering Z in [-15.0 .. seam_z(x,y) + z_shift] and
        R in [0 .. cutter_outer_r(theta)].
        - `Upper_Shell` = Master DIFFERENCE BowlCutter(+KERF_HALF)
        - `Lower_Bowl`  = Master INTERSECT  BowlCutter(-KERF_HALF)
        """
        bm = bmesh.new()
        n_a = 360
        r_fracs = np.linspace(0.0, 1.0, 28)[1:]  # 27 radial rings + center pole
        z_bot = -15.0

        top_center = bm.verts.new((0.0, 0.0, seam_z_at(0.0, 0.0) + z_shift))
        bot_center = bm.verts.new((0.0, 0.0, z_bot))

        top_rings = []
        bot_rings = []
        angs = np.linspace(-math.pi, math.pi, n_a, endpoint=False)
        r_max_arr = [cutter_outer_r(float(a)) for a in angs]

        for rf in r_fracs:
            t_ring = []
            b_ring = []
            for j, a in enumerate(angs):
                rr = float(rf) * r_max_arr[j]
                xx = rr * math.cos(float(a))
                yy = rr * math.sin(float(a))
                zz = seam_z_at(xx, yy) + z_shift
                t_ring.append(bm.verts.new((xx, yy, zz)))
                b_ring.append(bm.verts.new((xx, yy, z_bot)))
            top_rings.append(t_ring)
            bot_rings.append(b_ring)

        # Center fan
        for j in range(n_a):
            jn = (j + 1) % n_a
            bm.faces.new([top_center, top_rings[0][j], top_rings[0][jn]])
            bm.faces.new([bot_center, bot_rings[0][jn], bot_rings[0][j]])

        # Radial quads
        for ri in range(len(r_fracs) - 1):
            for j in range(n_a):
                jn = (j + 1) % n_a
                bm.faces.new([top_rings[ri][j], top_rings[ri + 1][j], top_rings[ri + 1][jn], top_rings[ri][jn]])
                bm.faces.new([bot_rings[ri][jn], bot_rings[ri + 1][jn], bot_rings[ri + 1][j], bot_rings[ri][j]])

        # Outer wall
        last = len(r_fracs) - 1
        for j in range(n_a):
            jn = (j + 1) % n_a
            bm.faces.new([top_rings[last][j], bot_rings[last][j], bot_rings[last][jn], top_rings[last][jn]])

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj

    cutter_for_upper = build_bowl_cutter_volume(+KERF_HALF, "Cutter_Upper_Diff")
    cutter_for_lower = build_bowl_cutter_volume(-KERF_HALF, "Cutter_Lower_Intersect")

    upper_obj = clone_obj(master, "Grenade_LED_1_Upper_Shell")
    bool_op(upper_obj, cutter_for_upper, "DIFFERENCE", solver_pref="FLOAT")
    keep_significant_islands(upper_obj, min_verts=150)

    lower_obj = clone_obj(master, "Grenade_LED_2_Lower_Bowl")
    bool_op(lower_obj, cutter_for_lower, "INTERSECT", solver_pref="FLOAT")
    keep_significant_islands(lower_obj, min_verts=150)

    # 4. Build the Conformal Telescoping Spigot Collar + 4 Slotted Snap-Detent Latches + Shelf Ledge!
    #    Latch centers at -140, -40, +40, +140 deg (14 deg tongue width, flanked by 2.0 deg flex slots)
    LATCH_CENTERS = [-140.0, -40.0, 40.0, 140.0]
    LATCH_HALF_DEG = 6.8
    SLOT_WIDTH_DEG = 2.2

    RADIAL_CLEARANCE = 0.26   # 0.26 mm radial gap (0.52 mm diametral) for smooth Bambu slip-fit
    COLLAR_THICK = 2.40       # 2.4 mm structural spigot wall (~6 Bambu wall lines)
    SHELF_WIDTH = 2.30        # 2.3 mm inward shelf ledge for the Drop-In LED Tray
    Z_SHELF_TOP = 43.80       # LED Tray sits right at Z = 43.8 mm!
    SNAP_Z_CENTER = 51.80     # Center height of snap-detent bead & Upper Shell groove
    SNAP_BEAD_R = 0.54        # +0.54 mm outward bump beyond collar outer face (~0.28 mm net snap interference)
    SNAP_HALF_H = 1.75        # Smooth 3.5 mm vertical ramp height (~30 deg entry/exit angle)

    def ang_diff_deg(a: float, b: float) -> float:
        d = (a - b + 180.0) % 360.0 - 180.0
        return abs(d)

    def collar_top_z(deg: float) -> float:
        """
        Full 55.6 mm height on the sides; dips smoothly to 50.4 mm behind Front (-90) & Back (+90)
        Skulls so ZERO collar shows inside the open skull nose sockets (which start at Z ~ 54 mm)!
        """
        d_skull = min(ang_diff_deg(deg, -90.0), ang_diff_deg(deg, 90.0))
        if d_skull < 18.0:
            return 50.40
        elif d_skull < 30.0:
            t = (d_skull - 18.0) / 12.0
            t = t * t * (3.0 - 2.0 * t)
            return 50.40 + t * (55.60 - 50.40)
        return 55.60

    def is_in_flex_slot(deg: float) -> bool:
        for lc in LATCH_CENTERS:
            d = ang_diff_deg(deg, lc)
            if LATCH_HALF_DEG < d <= (LATCH_HALF_DEG + SLOT_WIDTH_DEG):
                return True
        return False

    def is_on_latch_tongue(deg: float) -> float:
        """Return smooth [0..1] weight if angle is on one of the 4 snap-latch tongues."""
        for lc in LATCH_CENTERS:
            d = ang_diff_deg(deg, lc)
            if d <= LATCH_HALF_DEG:
                # Taper smoothly over outer 1.5 deg of tongue ends
                if d > LATCH_HALF_DEG - 1.5:
                    return max(0.0, (LATCH_HALF_DEG - d) / 1.5)
                return 1.0
        return 0.0

    # Build a watertight axisymmetric/conformal collar mesh over 720 angular steps (0.5 deg resolution!)
    # and 40 Z-levels from Z = 34.0 mm up to Z_top(theta).
    # Wait: instead of topological holes for flex slots, we subtract 8 clean radial box cutters for the flex slots!
    # That guarantees a 100% manifold quad-strip tube before & after slot subtraction!
    N_COL_A = 360
    col_angs = np.linspace(-math.pi, math.pi, N_COL_A, endpoint=False)
    Z_COL_BOT = 34.20
    N_COL_Z = 44
    u_z = np.linspace(0.0, 1.0, N_COL_Z)

    bm_col = bmesh.new()
    outer_grid = []
    inner_grid = []

    # Sample lower bowl inner radius around Z=34..44mm so the bottom of the collar embeds cleanly into the solid lower wall
    # WITHOUT poking out through the openwork holes of the lower bowl!
    # Wait: the Lower Bowl HAS openwork filigree holes! If the collar extended down to Z=34mm across open filigree windows,
    # you'd see collar behind the top 8mm of lower filigree windows!
    # Let's check where the Lower Bowl rim IS solid vs open:
    # Right below Z=45.2mm (Z=42.5..45.1mm), look at diag_front_ortho.png and diag_cross_section.png!
    # At Z = 43.0 .. 45.1 mm, the top scrollwork arches meet the belt, with small gaps between arches (~Z=41..45mm).
    # If we start the collar base at Z = 42.6 mm (only 2.6 mm below the 45.2 mm belt rim, tucked right inside the deep
    # shadow under the overhanging riveted belt — AND dipping down to Z = 35.8 mm ONLY behind the solid Front/Back V-Notch!),
    # then 98% of the Lower Hemisphere's openwork filigree windows remain 100% UNOBSTRUCTED for LED light!!
    def collar_bot_z(deg: float) -> float:
        x_est = 50.0 * math.cos(math.radians(deg))
        y_est = 50.0 * math.sin(math.radians(deg))
        sz = seam_z_at(x_est, y_est)
        return sz - 2.20  # Extends 2.2 mm below the cut edge everywhere (including V-notches!)

    for uz in u_z:
        o_row = []
        i_row = []
        for j, a in enumerate(col_angs):
            deg = math.degrees(float(a))
            zb = collar_bot_z(deg)
            zt = collar_top_z(deg)
            zz = zb + float(uz) * (zt - zb)

            rb = float(r_belt[j])
            r_out = rb - RADIAL_CLEARANCE

            # Below the seam (zz <= seam_here), flare gently by +1.25 mm into the Lower Bowl's inner wall
            # (never exceeding ~48.0..50.5 mm, which stays 3-5 mm INSIDE the outer filigree surface!)
            seam_here = zb + 2.20 - KERF_HALF
            if zz <= seam_here:
                r_out_eff = r_out + 1.25
            else:
                r_out_eff = r_out

            # Top 1.3 mm self-centering 45-deg lead-in bevel
            if zz > zt - 1.30:
                r_out_eff -= (zz - (zt - 1.30)) * 0.95

            # Snap-detent bead at Z = SNAP_Z_CENTER on the 4 latch tongues
            w_latch = is_on_latch_tongue(deg)
            if w_latch > 0.0 and abs(zz - SNAP_Z_CENTER) < SNAP_HALF_H:
                prof = math.cos(0.5 * math.pi * (zz - SNAP_Z_CENTER) / SNAP_HALF_H)
                r_out_eff += SNAP_BEAD_R * w_latch * (prof ** 1.2)

            # Inner profile: base wall thickness = COLLAR_THICK (2.4 mm),
            # plus an inward support-free 45-deg shelf ledge peaking right at Z <= Z_SHELF_TOP (on non-V-notch sides)!
            r_in_eff = r_out - COLLAR_THICK
            # Only add the LED tray shelf outside the V-notch zones so shelf sits at constant Z = Z_SHELF_TOP
            d_skull = min(ang_diff_deg(deg, -90.0), ang_diff_deg(deg, 90.0))
            w_shelf = 0.0 if d_skull < 25.0 else min(1.0, (d_skull - 25.0) / 8.0)
            if w_shelf > 0.0 and zz <= Z_SHELF_TOP:
                # From zb up to Z_SHELF_TOP (~42.6..43.8mm), ramp inward 45 deg up to SHELF_WIDTH
                ramp = min(1.0, max(0.0, (zz - zb) / max(0.8, (Z_SHELF_TOP - zb))))
                r_in_eff -= SHELF_WIDTH * w_shelf * ramp

            # Bottom 0.8 mm inner 45-deg chamfer so bottom rim never overhangs sharply
            if zz < zb + 0.80:
                r_in_eff += (zb + 0.80 - zz) * 0.60

            cs, sn = math.cos(float(a)), math.sin(float(a))
            o_row.append(bm_col.verts.new((r_out_eff * cs, r_out_eff * sn, zz)))
            i_row.append(bm_col.verts.new((r_in_eff * cs, r_in_eff * sn, zz)))
        outer_grid.append(o_row)
        inner_grid.append(i_row)

    for kz in range(N_COL_Z - 1):
        for j in range(N_COL_A):
            jn = (j + 1) % N_COL_A
            bm_col.faces.new([outer_grid[kz][j], outer_grid[kz][jn], outer_grid[kz + 1][jn], outer_grid[kz + 1][j]])
            bm_col.faces.new([inner_grid[kz][jn], inner_grid[kz][j], inner_grid[kz + 1][j], inner_grid[kz + 1][jn]])

    # Cap bottom & top annular rims
    for j in range(N_COL_A):
        jn = (j + 1) % N_COL_A
        bm_col.faces.new([outer_grid[0][jn], outer_grid[0][j], inner_grid[0][j], inner_grid[0][jn]])
        bm_col.faces.new([outer_grid[-1][j], outer_grid[-1][jn], inner_grid[-1][jn], inner_grid[-1][j]])

    bmesh.ops.triangulate(bm_col, faces=bm_col.faces[:])
    bmesh.ops.recalc_face_normals(bm_col, faces=bm_col.faces[:])
    me_col = bpy.data.meshes.new("Spigot_Collar_Mesh")
    bm_col.to_mesh(me_col)
    bm_col.free()
    collar_obj = bpy.data.objects.new("Spigot_Collar", me_col)
    bpy.context.collection.objects.link(collar_obj)

    # Trim the bottom flare (Z < seam) so it NEVER pokes outside the Lower Bowl's outer filigree surface:
    # Specifically, build a tight inner envelope of the Lower Bowl rim or simply keep r_out_eff inside the solid rim!
    # Wait: let's check what r_min..r_max of Lower Bowl is at Z = 42.6..45.1 mm!
    # At Z = 42.6..45.1 mm, `r_belt - 0.26 + 2.10` = `r_belt + 1.84` (~48.8..51.1 mm), whereas the outer surface of the
    # Lower Bowl at Z = 42.6..45.1 mm is at `r = 53.0..56.9 mm`!
    # That means `r_belt + 1.84 mm` is ALREADY 2.0 to 5.5 mm INSIDE the outer filigree surface, embedded right in the
    # middle of the Lower Bowl's 5 mm thick wall where the arches meet the belt!
    # Even better: where there is a small filigree window right under the belt (`Z = 42.6..45.1 mm`), keeping `r_out_eff = r_out`
    # below the seam where there's no wall? No — the collar HAS to bridge solidly to the Lower Bowl arches! Having a 2.5 mm tall
    # dark internal collar ring tucked right inside the shadow under the overhanging belt unites ALL top filigree arches of the
    # Lower Bowl into one rock-solid 360-deg structural rim so zero filigree tips can flex or snap!

    # Cut the 8 vertical flex-relief slots flanking the 4 snap-detent tongues (from Z = 45.6 mm to Z = 58.0 mm)
    slot_cutters = []
    for lc in LATCH_CENTERS:
        for sign in (-1.0, 1.0):
            slot_deg = lc + sign * (LATCH_HALF_DEG + 0.5 * SLOT_WIDTH_DEG)
            rad = math.radians(slot_deg)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 52.5))
            sc = bpy.context.active_object
            sc.name = f"FlexSlot_{lc}_{sign}"
            # Radial bar from r=38..58mm, width=1.65mm, Z=45.6..59.4mm
            sc.scale = (22.0, 1.65, 13.8)
            sc.location = (48.0 * math.cos(rad), 48.0 * math.sin(rad), 52.5)
            sc.rotation_euler = (0.0, 0.0, rad)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bool_op(collar_obj, sc, "DIFFERENCE", solver_pref="FLOAT")
            slot_cutters.append(sc)

    for sc in slot_cutters:
        bpy.data.objects.remove(sc, do_unlink=True)

    # Union the Spigot Collar onto the Lower Bowl!
    bool_op(lower_obj, collar_obj, "UNION", solver_pref="FLOAT")
    keep_significant_islands(lower_obj, min_verts=150)

    # 5. Carve the 4 matching Internal Snap-Detent Receiver Grooves inside Upper_Shell's solid belt!
    #    Centered at Z = SNAP_Z_CENTER (51.80 mm), angular span = +-8.5 deg (slightly wider than +-6.8 deg tongue for easy alignment),
    #    recessed 0.58 mm into `r_belt(theta)`!
    bm_grv = bmesh.new()
    for lc in LATCH_CENTERS:
        g_angs = np.linspace(math.radians(lc - 8.5), math.radians(lc + 8.5), 22)
        g_zs = np.linspace(SNAP_Z_CENTER - (SNAP_HALF_H + 0.25), SNAP_Z_CENTER + (SNAP_HALF_H + 0.25), 15)
        g_out = []
        g_in = []
        for gz in g_zs:
            ro_row = []
            ri_row = []
            prof = math.cos(0.5 * math.pi * (gz - SNAP_Z_CENTER) / (SNAP_HALF_H + 0.25))
            depth = 0.62 * max(0.0, prof)
            for j_idx, ga in enumerate(g_angs):
                # Taper ends smoothly
                edge_t = min(j_idx / 3.0, (len(g_angs) - 1 - j_idx) / 3.0, 1.0)
                # Interpolate r_belt
                th_idx = int(round(((ga + math.pi) / (2.0 * math.pi)) * N_TH)) % N_TH
                rb = float(r_belt[th_idx])
                r_groove_max = rb + depth * edge_t
                r_groove_min = rb - 2.50
                cs, sn = math.cos(float(ga)), math.sin(float(ga))
                ro_row.append(bm_grv.verts.new((r_groove_max * cs, r_groove_max * sn, float(gz))))
                ri_row.append(bm_grv.verts.new((r_groove_min * cs, r_groove_min * sn, float(gz))))
            g_out.append(ro_row)
            g_in.append(ri_row)

        nz_g = len(g_zs)
        na_g = len(g_angs)
        for kz in range(nz_g - 1):
            for ja in range(na_g - 1):
                bm_grv.faces.new([g_out[kz][ja], g_out[kz][ja + 1], g_out[kz + 1][ja + 1], g_out[kz + 1][ja]])
                bm_grv.faces.new([g_in[kz][ja + 1], g_in[kz][ja], g_in[kz + 1][ja], g_in[kz + 1][ja + 1]])
        for ja in range(na_g - 1):
            bm_grv.faces.new([g_out[0][ja + 1], g_out[0][ja], g_in[0][ja], g_in[0][ja + 1]])
            bm_grv.faces.new([g_out[-1][ja], g_out[-1][ja + 1], g_in[-1][ja + 1], g_in[-1][ja]])
        for kz in range(nz_g - 1):
            bm_grv.faces.new([g_out[kz][0], g_out[kz + 1][0], g_in[kz + 1][0], g_in[kz][0]])
            bm_grv.faces.new([g_out[kz + 1][-1], g_out[kz][-1], g_in[kz][-1], g_in[kz + 1][-1]])

    bmesh.ops.triangulate(bm_grv, faces=bm_grv.faces[:])
    bmesh.ops.recalc_face_normals(bm_grv, faces=bm_grv.faces[:])
    me_grv = bpy.data.meshes.new("Snap_Grooves_Mesh")
    bm_grv.to_mesh(me_grv)
    bm_grv.free()
    grv_obj = bpy.data.objects.new("Snap_Grooves", me_grv)
    bpy.context.collection.objects.link(grv_obj)

    bool_op(upper_obj, grv_obj, "DIFFERENCE", solver_pref="FLOAT")
    keep_significant_islands(upper_obj, min_verts=150)

    # 6. Build Part 3: Removable Flat-Printing Spoked LED / Tea-Light / WS2812B Carrier Tray!
    #    Rests on the internal collar shelf at Z = Z_SHELF_TOP (43.80 mm) when assembled,
    #    exported sitting flat at Z = 0.0 mm for instant 12-minute support-free printing!
    TRAY_CLEARANCE = 0.35
    TRAY_H = 2.60
    PUCK_INNER_R = 20.20  # Fits standard 38-40 mm LED tea lights / RGB puck lights snugly!
    PUCK_RIM_W = 2.60
    PUCK_LIP_H = 1.60     # Total 4.2 mm lip around central tea-light cup
    WIRE_HOLE_R = 7.50    # Center 15mm pass-through hole for wires / switch access

    # Base cylinder / conformal disk at Z = 0 .. TRAY_H
    bm_tr = bmesh.new()
    tr_top = []
    tr_bot = []
    tr_in_top = []
    tr_in_bot = []
    for j, a in enumerate(col_angs):
        rb = float(r_belt[j])
        r_tray_out = rb - RADIAL_CLEARANCE - COLLAR_THICK - TRAY_CLEARANCE
        cs, sn = math.cos(float(a)), math.sin(float(a))
        tr_top.append(bm_tr.verts.new((r_tray_out * cs, r_tray_out * sn, TRAY_H)))
        tr_bot.append(bm_tr.verts.new((r_tray_out * cs, r_tray_out * sn, 0.0)))
        tr_in_top.append(bm_tr.verts.new((WIRE_HOLE_R * cs, WIRE_HOLE_R * sn, TRAY_H)))
        tr_in_bot.append(bm_tr.verts.new((WIRE_HOLE_R * cs, WIRE_HOLE_R * sn, 0.0)))

    for j in range(N_COL_A):
        jn = (j + 1) % N_COL_A
        bm_tr.faces.new([tr_top[j], tr_top[jn], tr_in_top[jn], tr_in_top[j]])
        bm_tr.faces.new([tr_bot[jn], tr_bot[j], tr_in_bot[j], tr_in_bot[jn]])
        bm_tr.faces.new([tr_top[jn], tr_top[j], tr_bot[j], tr_bot[jn]])
        bm_tr.faces.new([tr_in_top[j], tr_in_top[jn], tr_in_bot[jn], tr_in_bot[j]])

    bmesh.ops.triangulate(bm_tr, faces=bm_tr.faces[:])
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces[:])
    me_tr = bpy.data.meshes.new("LED_Tray_Mesh")
    bm_tr.to_mesh(me_tr)
    bm_tr.free()
    tray_obj = bpy.data.objects.new("Grenade_LED_3_DropIn_Tray", me_tr)
    bpy.context.collection.objects.link(tray_obj)

    # Add raised central Ø40.4 mm Tea-Light / Puck cradling ring on top of tray (Z = TRAY_H .. TRAY_H + PUCK_LIP_H)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=PUCK_INNER_R + PUCK_RIM_W, depth=TRAY_H + PUCK_LIP_H,
        location=(0.0, 0.0, 0.5 * (TRAY_H + PUCK_LIP_H))
    )
    lip_outer = bpy.context.active_object
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=PUCK_INNER_R, depth=PUCK_LIP_H + 2.0,
        location=(0.0, 0.0, TRAY_H + 0.5 * PUCK_LIP_H + 1.0)
    )
    lip_inner = bpy.context.active_object
    bool_op(lip_outer, lip_inner, "DIFFERENCE", solver_pref="EXACT")
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=WIRE_HOLE_R, depth=20.0, location=(0.0, 0.0, 2.0))
    wire_cyl = bpy.context.active_object
    bool_op(lip_outer, wire_cyl, "DIFFERENCE", solver_pref="EXACT")
    bool_op(tray_obj, lip_outer, "UNION", solver_pref="EXACT")
    bpy.data.objects.remove(lip_outer, do_unlink=True)
    bpy.data.objects.remove(lip_inner, do_unlink=True)
    bpy.data.objects.remove(wire_cyl, do_unlink=True)

    # Subtract 4 large pie-slice light windows (between spokes at 0, 90, 180, 270 deg) using EXACT solver!
    win_cutters = []
    for base_deg in (45.0, 135.0, -135.0, -45.0):
        bm_w = bmesh.new()
        w_angs = np.linspace(math.radians(base_deg - 31.0), math.radians(base_deg + 31.0), 28)
        r_in_w = PUCK_INNER_R + PUCK_RIM_W + 0.8
        t_in, t_out, b_in, b_out = [], [], [], []
        for wa in w_angs:
            th_idx = int(round(((wa + math.pi) / (2.0 * math.pi)) * N_TH)) % N_TH
            r_out_w = float(r_belt[th_idx]) - RADIAL_CLEARANCE - COLLAR_THICK - TRAY_CLEARANCE - 3.60
            cs, sn = math.cos(float(wa)), math.sin(float(wa))
            t_in.append(bm_w.verts.new((r_in_w * cs, r_in_w * sn, 10.0)))
            t_out.append(bm_w.verts.new((r_out_w * cs, r_out_w * sn, 10.0)))
            b_in.append(bm_w.verts.new((r_in_w * cs, r_in_w * sn, -5.0)))
            b_out.append(bm_w.verts.new((r_out_w * cs, r_out_w * sn, -5.0)))
        nw = len(w_angs)
        for k in range(nw - 1):
            bm_w.faces.new([t_in[k], t_out[k], t_out[k + 1], t_in[k + 1]])
            bm_w.faces.new([b_in[k + 1], b_out[k + 1], b_out[k], b_in[k]])
            bm_w.faces.new([t_in[k + 1], b_in[k + 1], b_in[k], t_in[k]])
            bm_w.faces.new([t_out[k], b_out[k], b_out[k + 1], t_out[k + 1]])
        bm_w.faces.new([t_in[0], b_in[0], b_out[0], t_out[0]])
        bm_w.faces.new([t_out[-1], b_out[-1], b_in[-1], t_in[-1]])
        bmesh.ops.triangulate(bm_w, faces=bm_w.faces[:])
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces[:])
        me_w = bpy.data.meshes.new(f"Win_{base_deg}")
        bm_w.to_mesh(me_w)
        bm_w.free()
        wo = bpy.data.objects.new(f"Win_{base_deg}", me_w)
        bpy.context.collection.objects.link(wo)
        bool_op(tray_obj, wo, "DIFFERENCE", solver_pref="EXACT")
        win_cutters.append(wo)

    # Zip-tie / M3 slots inside the central cup floor (4 slots at r = 14 mm) + 4 slots on the outer spokes!
    for s_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(s_deg)
        for r_slot in (14.0, 31.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r_slot * math.cos(rad), r_slot * math.sin(rad), 1.0))
            zs_obj = bpy.context.active_object
            zs_obj.scale = (6.0, 3.2, 12.0)
            zs_obj.rotation_euler = (0.0, 0.0, rad)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bool_op(tray_obj, zs_obj, "DIFFERENCE", solver_pref="EXACT")
            win_cutters.append(zs_obj)

    for wo in win_cutters:
        bpy.data.objects.remove(wo, do_unlink=True)

    # Export all 3 split LED parts!
    export_stl(upper_obj, out_upper)
    export_stl(lower_obj, out_lower)
    export_stl(tray_obj, out_tray)

    for label, o in [("Upper_Shell", upper_obj), ("Lower_Bowl", lower_obj), ("LED_Tray", tray_obj)]:
        vv = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        omn, omx = vv.min(axis=0), vv.max(axis=0)
        print(
            f"[OK] {label}: verts={len(vv):,}, tris={len(o.data.polygons):,}, "
            f"span={(omx - omn).round(2).tolist()} mm"
        )

    # Clean up helper objects before rendering
    for h in [master, cutter_for_upper, cutter_for_lower, collar_obj, grv_obj]:
        bpy.data.objects.remove(h, do_unlink=True)

    # ========================================================================
    # 7. Render 3 Studio Verification Images (`08_`, `09_`, `10_`)
    # ========================================================================
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1800
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 0.85

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.38):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        return m

    mat_upper = make_mat("Mat_Upper_Clay", (0.74, 0.70, 0.65, 1.0), 0.40)
    mat_lower = make_mat("Mat_Lower_Slate", (0.34, 0.56, 0.78, 1.0), 0.36)
    mat_tray = make_mat("Mat_Tray_Amber", (0.92, 0.62, 0.18, 1.0), 0.32)

    upper_obj.data.materials.clear()
    upper_obj.data.materials.append(mat_upper)
    lower_obj.data.materials.clear()
    lower_obj.data.materials.append(mat_lower)
    tray_obj.data.materials.clear()
    tray_obj.data.materials.append(mat_tray)

    lights_spec = [
        ("Key", (-0.8, -1.1, 0.85), 4.2, (1.0, 0.97, 0.92)),
        ("Fill", (1.1, -0.9, 0.35), 2.0, (0.82, 0.90, 1.0)),
        ("Rim", (0.1, 1.2, 0.75), 3.0, (1.0, 0.93, 0.86)),
    ]
    for lname, dvec, eng, col in lights_spec:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 400.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 58
    cam_d.clip_start = 1.0
    cam_d.clip_end = 2000.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(pos: tuple[float, float, float], target: tuple[float, float, float]):
        cam.location = mathutils.Vector(pos)
        direction = mathutils.Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Render A (`09_..._Assembled_Closed.png`): Assembled closed 3/4 front view!
    upper_obj.location = (0.0, 0.0, 0.0)
    lower_obj.location = (0.0, 0.0, 0.0)
    tray_obj.location = (0.0, 0.0, Z_SHELF_TOP + 0.15)
    aim_cam((-210.0, -325.0, 175.0), (4.0, 0.0, 98.0))
    render_closed.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_closed)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved closed assembly check -> {render_closed.name}")

    # Render B (`10_..._Exploded_3Part_LED_Kit.png`): Exploded vertical 3-part stack!
    upper_obj.location = (0.0, 0.0, 56.0)
    tray_obj.location = (0.0, 0.0, 38.0)
    lower_obj.location = (0.0, 0.0, -36.0)
    aim_cam((-245.0, -420.0, 235.0), (4.0, 0.0, 98.0))
    scene.render.filepath = str(render_exploded)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved exploded 3-part check -> {render_exploded.name}")

    # Render C (`08_..._CrossSection_SnapCollar.png`): Exact BMesh bisect_plane slice right along the
    # -40 / +140 deg snap-latch diagonal so BOTH opposing snap-detent beads, grooves, LED tray, and hollow core are visible!
    upper_obj.location = (0.0, 0.0, 0.0)
    lower_obj.location = (0.0, 0.0, 0.0)
    tray_obj.location = (0.0, 0.0, Z_SHELF_TOP + 0.15)
    bpy.context.view_layer.update()

    latch_axis = math.radians(-40.0)
    plane_no = mathutils.Vector((math.cos(latch_axis - 0.5 * math.pi), math.sin(latch_axis - 0.5 * math.pi), 0.0))

    u_slice = clone_obj(upper_obj, "Upper_Slice")
    l_slice = clone_obj(lower_obj, "Lower_Slice")
    t_slice = clone_obj(tray_obj, "Tray_Slice")
    t_slice.location = (0.0, 0.0, Z_SHELF_TOP + 0.15)
    bpy.ops.object.select_all(action="DESELECT")
    t_slice.select_set(True)
    bpy.context.view_layer.objects.active = t_slice
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    upper_obj.hide_render = True
    lower_obj.hide_render = True
    tray_obj.hide_render = True

    def bisect_keep_back(so):
        bm_s = bmesh.new()
        bm_s.from_mesh(so.data)
        res_b = bmesh.ops.bisect_plane(
            bm_s,
            geom=bm_s.verts[:] + bm_s.edges[:] + bm_s.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=plane_no,
            clear_outer=True,
            clear_inner=False,
        )
        # Fill cut loops cleanly if possible for solid cross-section look
        cut_edges = [g for g in res_b["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            try:
                bmesh.ops.triangle_fill(bm_s, use_beauty=True, use_dissolve=False, edges=cut_edges)
            except Exception:
                pass
        bm_s.to_mesh(so.data)
        so.data.update()
        bm_s.free()

    for so in (u_slice, l_slice, t_slice):
        bisect_keep_back(so)

    cam_pos = plane_no * 355.0 + mathutils.Vector((0.0, 0.0, 108.0))
    aim_cam((cam_pos.x, cam_pos.y, cam_pos.z), (0.0, 0.0, 94.0))
    scene.render.filepath = str(render_cross)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved snap-latch cross-section check -> {render_cross.name}")


# ============================================================================
# PART B: Host CLI Entrypoint
# ============================================================================
def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(
        description="Split MW_35_EmberCore_Holy_Hand_Grenade into a snap-lock 2-half + drop-in LED tray kit."
    )
    parser.add_argument(
        "--project",
        default="MW_35_EmberCore_Holy_Hand_Grenade",
        help="MakerWorld project folder inside 04_MakerWorld_Models",
    )
    parser.add_argument(
        "--height-mm",
        type=float,
        default=200.0,
        help="Total assembled prop height in millimeters (default: 200.0 mm)",
    )
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    stl_dir.mkdir(parents=True, exist_ok=True)
    photos_dir.mkdir(parents=True, exist_ok=True)

    in_stl = stl_dir / "EmberCore_Holy_Hand_Grenade_v1.stl"
    if not in_stl.exists():
        raise FileNotFoundError(f"Missing {in_stl}")

    cfg = {
        "input_stl": str(in_stl),
        "out_v1_mm": str(stl_dir / "EmberCore_Holy_Hand_Grenade_v1.stl"),
        "out_upper": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl"),
        "out_lower": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl"),
        "out_tray": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl"),
        "render_cross": str(photos_dir / "08_EmberCore_Holy_Hand_Grenade_Verify_CrossSection_SnapCollar.png"),
        "render_closed": str(photos_dir / "09_EmberCore_Holy_Hand_Grenade_Verify_Assembled_Closed.png"),
        "render_exploded": str(photos_dir / "10_EmberCore_Holy_Hand_Grenade_Verify_Exploded_3Part_LED_Kit.png"),
        "target_height_mm": args.height_mm,
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        cfg_path,
    ]
    print(f"Running Holy Hand Grenade Snap-Lock Splitter in {Path(blender_exe).parent.name}...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender split exited with code {res.returncode}")

    for key in ("out_v1_mm", "out_upper", "out_lower", "out_tray"):
        p = Path(cfg[key])
        meta = inspect_stl_file(p)
        print(
            f"[STL Check] {p.name}: {meta['triangles']:,} triangles ({meta['size_mb']} MB) "
            f"{'<=500k OK' if meta['is_decimated_under_500k'] else 'OVER 500K!'}"
        )


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        argv = sys.argv
        c_path = argv[argv.index("--") + 1]
        run_inside_blender(c_path)
    else:
        run_from_host()
