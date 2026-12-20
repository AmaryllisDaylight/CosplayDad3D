#!/usr/bin/env python3
r"""
EmberCore Chest Armor Rib-Following Multi-Section Splitter (P2S 256mm & H2S 340mm Kits)
=======================================================================================
Splits a unified EmberCore Breastplate / Cuirass assembly (`_LED_1_Armor_mm.stl`,
`_LED_2_Diffuser_0p8mm.stl`, `_LED_3_Backplate_10mm.stl`) strictly along the solid
sculpted structural armor ribs so ZERO delicate filigree curls are sliced in mid-air:

1. `Split_P2S_256mm_Bed_4Piece/` (Fits Bambu Lab P2S / P1S / X1C / A1 256x256x256mm):
   - Part 1: Upper-Right + 100% Uncut Roaring Skull & Flame Halo
   - Part 2: Upper-Left Pectoral & Collar Wing
   - Part 3: Lower-Left Abdominal Plate
   - Part 4: Lower-Right Abdominal Plate
   (Includes hidden contoured backside alignment/glue cleats behind the solid ribs!)

2. `Split_H2S_340mm_Bed_2Piece/` (Fits Bambu Lab H2S / H2D 340x320x340mm):
   - Part 1: Full-Width Upper Chest + Roaring Skull
   - Part 2: Full-Width Lower Abdomen
   (Single V-chevron seam tucked right inside the main pectoral rib bevel!)

Usage:
  python c:\P\CosplayDad3D\scripts\split_chest_armor.py --project MW_34_EmberCore_Roaring_Skull_Breastplate
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# ============================================================================
# Normalized Rib Seam Polylines (u in [-0.55..+0.55], v in [0..1] bottom->top)
# Mapped from 1024x1024 Front Orthographic View (x_px: 190..835, y_px: 979->43)
# ============================================================================
def px_to_uv(x_px: float, y_px: float) -> tuple[float, float]:
    u = (x_px - 512.5) / 645.0
    v = (979.0 - y_px) / 936.0
    return (u, v)


# Primary Pectoral V-Chevron Rib Cut (100% solid pectoral border + flame chin V-tip)
CHEVRON_UV = [
    px_to_uv(140.0, 472.0),  # Far left past outer edge
    px_to_uv(186.0, 476.0),  # Left armpit corner
    px_to_uv(345.0, 500.0),  # Left pectoral rib bend
    px_to_uv(432.0, 488.0),  # Left flame-chin solid corner
    px_to_uv(512.5, 556.0),  # Central skull flame-chin V-point
    px_to_uv(593.0, 488.0),  # Right flame-chin solid corner
    px_to_uv(680.0, 500.0),  # Right pectoral rib bend
    px_to_uv(838.0, 476.0),  # Right armpit corner
    px_to_uv(884.0, 472.0),  # Far right past outer edge
]

# Upper Flame-Halo Bypass Seam (hugs solid collar center -> solid outer left flame-halo border -> V-point)
# Keeps 100% of the central Roaring Skull + Halo uncut inside Part 1!
UPPER_HALO_UV = [
    px_to_uv(512.5, -10.0),  # Above collar scoop
    px_to_uv(512.5, 198.0),  # Solid central collar bridge
    px_to_uv(496.0, 232.0),  # Upper solid yoke junction
    px_to_uv(470.0, 265.0),  # Top-left solid halo shoulder
    px_to_uv(415.0, 295.0),  # Outer left solid flame border upper
    px_to_uv(392.0, 355.0),  # Outer left solid flame border mid
    px_to_uv(402.0, 425.0),  # Outer left solid flame border lower
    px_to_uv(432.0, 488.0),  # Meets chevron at left flame-chin solid corner
    px_to_uv(512.5, 556.0),  # Central skull flame-chin V-point
    px_to_uv(512.5, 620.0),  # Overlap past chevron
]

# Lower Central Spine Seam (100% solid central vertical spine ridge)
LOWER_SPINE_UV = [
    px_to_uv(512.5, 490.0),  # Overlap above V-point
    px_to_uv(512.5, 556.0),  # Central V-point
    px_to_uv(512.5, 1020.0), # Below bottom waist tip
]

# Solid-rib locations (x_px, y_px) where hidden backside alignment cleats are placed
CHEVRON_CLEAT_UV = [
    px_to_uv(285.0, 491.0),  # Left solid pectoral band
    px_to_uv(468.0, 519.0),  # Left solid flame-chin V-edge
    px_to_uv(557.0, 519.0),  # Right solid flame-chin V-edge
    px_to_uv(740.0, 491.0),  # Right solid pectoral band
]

UPPER_CLEAT_UV = [
    px_to_uv(512.5, 184.0),  # Solid collar center bridge
    px_to_uv(400.0, 390.0),  # Solid left flame-halo rib
]

LOWER_CLEAT_UV = [
    px_to_uv(512.5, 675.0),  # Upper abdominal solid V-rib spine junction
    px_to_uv(512.5, 845.0),  # Lower abdominal solid V-rib spine junction
]


def run_blender_split(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    armor_stl = Path(cfg["armor_stl"])
    diffuser_stl = Path(cfg["diffuser_stl"]) if cfg.get("diffuser_stl") else None
    backplate_stl = Path(cfg["backplate_stl"]) if cfg.get("backplate_stl") else None
    out_p2s_dir = Path(cfg["out_p2s_dir"])
    out_h2s_dir = Path(cfg["out_h2s_dir"])
    render_p2s = Path(cfg["render_p2s"])
    render_h2s = Path(cfg["render_h2s"])
    prefix = cfg["prefix"]

    out_p2s_dir.mkdir(parents=True, exist_ok=True)
    out_h2s_dir.mkdir(parents=True, exist_ok=True)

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
            bpy.ops.wm.stl_export(filepath=str(p), export_selected_objects=True, ascii_format=False)
        else:
            bpy.ops.export_mesh.stl(filepath=str(p), use_selection=True, ascii=False)

    def get_bounds(obj):
        v = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
        obj.data.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        mn = v.min(axis=0)
        mx = v.max(axis=0)
        return mn, mx, mx - mn, v

    bpy.ops.wm.read_factory_settings(use_empty=True)
    armor_obj = import_stl(armor_stl, "Armor_Master")
    mn, mx, span, v_arm = get_bounds(armor_obj)

    # Determine which horizontal axis is Width (X vs Y) and which way the front skull faces!
    # Chest armor is wider than it is deep: width ~ 320mm, depth ~ 204mm, height Z ~ 450mm
    if span[0] >= span[1]:
        w_idx, d_idx = 0, 1
    else:
        w_idx, d_idx = 1, 0

    w_center = 0.5 * (mn[w_idx] + mx[w_idx])
    w_span = float(span[w_idx])
    z_min = float(mn[2])
    z_span = float(span[2])

    # Along center spine (|w - w_center| < 0.05 * w_span), the front chest/skull sits at one extreme of d_idx,
    # while the left/right side wings (|w - w_center| > 0.38 * w_span) wrap toward the open backside!
    spine_m = np.abs(v_arm[:, w_idx] - w_center) < 0.05 * w_span
    wing_m = np.abs(v_arm[:, w_idx] - w_center) > 0.38 * w_span
    spine_d = float(np.median(v_arm[spine_m, d_idx]))
    wing_d = float(np.median(v_arm[wing_m, d_idx]))
    front_sign_d = 1.0 if spine_d > wing_d else -1.0

    # Right-handed viewer-right direction when looking AT the front of the chest (-front_dir):
    # Camera looks in direction (0, -front_sign_d, 0) if d_idx==1.
    # If w_idx==0 and d_idx==1:
    #   If front is -Y (front_sign_d = -1), camera looks toward +Y, so viewer's RIGHT is +X (+1).
    #   If front is +Y (front_sign_d = +1), camera looks toward -Y, so viewer's RIGHT is -X (-1).
    if w_idx == 0 and d_idx == 1:
        right_sign_w = -front_sign_d
    else:
        right_sign_w = front_sign_d

    print(
        f"[Chest Splitter] Master Armor Bounds: span={span.round(2).tolist()} mm | "
        f"w_idx={w_idx}, d_idx={d_idx}, front_sign_d={front_sign_d:+.0f}, right_sign_w={right_sign_w:+.0f}"
    )

    d_lo = float(mn[d_idx] - 80.0)
    d_hi = float(mx[d_idx] + 80.0)

    def uv_to_wz(u: float, v: float) -> tuple[float, float]:
        w = w_center + right_sign_w * u * w_span
        z = z_min + v * z_span
        return (w, z)

    def make_halfspace_cutter(poly_uv: list[tuple[float, float]], close_uv: list[tuple[float, float]], name: str, shift_normal_mm: float = 0.0):
        """
        Build a watertight 3D prism extruded across the full depth [d_lo..d_hi] whose boundary
        follows `poly_uv` (optionally shifted by `shift_normal_mm` for kerf clearance) and closes via `close_uv`.
        """
        pts_wz = [uv_to_wz(u, v) for (u, v) in poly_uv]
        if abs(shift_normal_mm) > 1e-6:
            shifted = []
            n_pts = len(pts_wz)
            for i in range(n_pts):
                p_prev = pts_wz[max(0, i - 1)]
                p_next = pts_wz[min(n_pts - 1, i + 1)]
                tw = p_next[0] - p_prev[0]
                tz = p_next[1] - p_prev[1]
                ln = math.hypot(tw, tz) + 1e-9
                # 2D normal (-tz, tw)
                nw, nz = -tz / ln, tw / ln
                shifted.append((pts_wz[i][0] + shift_normal_mm * nw, pts_wz[i][1] + shift_normal_mm * nz))
            pts_wz = shifted

        full_ring = pts_wz + [uv_to_wz(u, v) for (u, v) in close_uv]
        bm = bmesh.new()
        front_verts = []
        back_verts = []
        for w_val, z_val in full_ring:
            c1 = [0.0, 0.0, 0.0]
            c2 = [0.0, 0.0, 0.0]
            c1[w_idx], c1[d_idx], c1[2] = w_val, d_lo, z_val
            c2[w_idx], c2[d_idx], c2[2] = w_val, d_hi, z_val
            front_verts.append(bm.verts.new(c1))
            back_verts.append(bm.verts.new(c2))

        bm.faces.new(front_verts)
        bm.faces.new(list(reversed(back_verts)))
        m = len(full_ring)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new([front_verts[i], front_verts[j], back_verts[j], back_verts[i]])

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj

    def bool_op(target_obj, cutter_obj, operation: str):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        solvers = {i.identifier for i in mod.bl_rna.properties["solver"].enum_items}
        mod.solver = "FLOAT" if "FLOAT" in solvers else ("FAST" if "FAST" in solvers else "EXACT")
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        return o

    # Kerf half-gap = 0.08 mm (total 0.16 mm seam clearance for crisp mating!)
    KERF = 0.08

    # Cutter boxes closing far outside [-0.8..+0.8] in u and [-0.2..+1.25] in v:
    # 1. Chevron Lower Half Box (covers everything BELOW the Pectoral V-Chevron)
    cut_below_chev_for_upper = make_halfspace_cutter(
        CHEVRON_UV, [(0.80, -0.25), (-0.80, -0.25)], "Cut_Below_Chevron_Plus", shift_normal_mm=+KERF
    )
    cut_above_chev_for_lower = make_halfspace_cutter(
        CHEVRON_UV, [(0.80, 1.25), (-0.80, 1.25)], "Cut_Above_Chevron_Minus", shift_normal_mm=-KERF
    )

    # 2. Upper Halo Seam (separates Upper-Left u<seam from Upper-Right+Skull u>seam)
    # Note: UPPER_HALO_UV goes from top (v>1) DOWN to (v~0.35), so tangent points downward (-v),
    # and (-tz, tw) points toward +w (viewer right) or -w depending on right_sign_w.
    # Let's avoid sign ambiguity on kerf by subtracting a thin 0.16mm ribbon cutter directly!
    def make_ribbon_cutter(poly_uv: list[tuple[float, float]], half_thick_mm: float, name: str):
        pts_wz = [uv_to_wz(u, v) for (u, v) in poly_uv]
        left_side = []
        right_side = []
        n_pts = len(pts_wz)
        for i in range(n_pts):
            p_prev = pts_wz[max(0, i - 1)]
            p_next = pts_wz[min(n_pts - 1, i + 1)]
            tw = p_next[0] - p_prev[0]
            tz = p_next[1] - p_prev[1]
            ln = math.hypot(tw, tz) + 1e-9
            nw, nz = -tz / ln, tw / ln
            left_side.append((pts_wz[i][0] + half_thick_mm * nw, pts_wz[i][1] + half_thick_mm * nz))
            right_side.append((pts_wz[i][0] - half_thick_mm * nw, pts_wz[i][1] - half_thick_mm * nz))

        ring = left_side + list(reversed(right_side))
        bm = bmesh.new()
        fv, bv = [], []
        for w_val, z_val in ring:
            c1, c2 = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            c1[w_idx], c1[d_idx], c1[2] = w_val, d_lo, z_val
            c2[w_idx], c2[d_idx], c2[2] = w_val, d_hi, z_val
            fv.append(bm.verts.new(c1))
            bv.append(bm.verts.new(c2))
        bm.faces.new(fv)
        bm.faces.new(list(reversed(bv)))
        m = len(ring)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new([fv[i], fv[j], bv[j], bv[i]])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj

    # Exact zero-shift halfspaces + 0.16mm kerf ribbons = 100% sign-proof!
    hs_below_chev = make_halfspace_cutter(CHEVRON_UV, [(0.85, -0.25), (-0.85, -0.25)], "HS_Below_Chev", 0.0)
    hs_left_upper = make_halfspace_cutter(UPPER_HALO_UV, [(-0.85, 0.30), (-0.85, 1.25)], "HS_Left_Upper", 0.0)
    hs_left_lower = make_halfspace_cutter(LOWER_SPINE_UV, [(-0.85, -0.25), (-0.85, 0.65)], "HS_Left_Lower", 0.0)

    kerf_chev = make_ribbon_cutter(CHEVRON_UV, KERF, "Kerf_Chevron")
    kerf_upper = make_ribbon_cutter(UPPER_HALO_UV, KERF, "Kerf_UpperHalo")
    kerf_lower = make_ribbon_cutter(LOWER_SPINE_UV, KERF, "Kerf_LowerSpine")

    def build_backside_cleat_union(master_armor, cleat_uvs, seam_dir_uv: tuple[float, float], name: str):
        """
        Raycast from inside cavity toward front armor at each solid-rib cleat coordinate,
        orient a smooth 15mm x 16mm x 2.2mm internal backing tab tangent to the inner rib surface,
        recessed 1.6mm behind the inner surface and linked with a 7mm anchor pad on the host side!
        Instead of protruding blindly, we conform each cleat directly to the inner surface normal:
        - Host half fuses into Host part
        - Tongue half sits 0.22mm behind Mating part's inner surface via Boolean Difference with inflated Mating part!
        """
        deps = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(master_armor, deps)
        cleat_objs = []

        for idx, (cu, cv) in enumerate(cleat_uvs):
            cw, cz = uv_to_wz(cu, cv)
            # Shoot ray from open back toward front (+front_sign_d) to hit the INNER face of the solid rib!
            orig = [0.0, 0.0, 0.0]
            orig[w_idx] = cw
            orig[d_idx] = mn[d_idx] - 40.0 if front_sign_d > 0 else mx[d_idx] + 40.0
            orig[2] = cz

            ray_dir = [0.0, 0.0, 0.0]
            ray_dir[d_idx] = front_sign_d
            loc, norm, _, _ = bvh.ray_cast(mathutils.Vector(orig), mathutils.Vector(ray_dir))
            if loc is None:
                print(f"[Chest Splitter] Warning: cleat raycast missed at uv=({cu:.3f}, {cv:.3f})")
                continue

            # Ensure normal points INWARD (toward open chest cavity = -front_sign_d)
            inward_n = norm.copy()
            if inward_n[d_idx] * (-front_sign_d) < 0:
                inward_n = -inward_n
            inward_n.normalize()

            # Build orthonormal frame on inner rib surface
            up_ref = mathutils.Vector((0.0, 0.0, 1.0))
            if abs(inward_n.dot(up_ref)) > 0.92:
                up_ref = mathutils.Vector((1.0, 0.0, 0.0))
            t1 = up_ref.cross(inward_n).normalized()
            t2 = inward_n.cross(t1).normalized()

            # Create chamfered rectangular cleat block: 15mm x 15mm tangent, extending from -1.4mm (inside armor wall)
            # to +2.2mm inward into the chest cavity!
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            c_obj = bpy.context.active_object
            c_obj.name = f"{name}_Cleat_{idx}"
            # Scale local X=7.5mm, Y=7.5mm, Z=1.8mm (total thickness 3.6mm spanning [-1.4..+2.2] along inward_n)
            bm = bmesh.new()
            bm.from_mesh(c_obj.data)
            bmesh.ops.scale(bm, vec=(15.0, 15.0, 3.6), verts=bm.verts[:])
            # Add bevel on edges so cleat has smooth 45-deg print-friendly chamfers!
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=1.1, segments=2, affect="EDGES")
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            # Transform to world coordinates at loc + 0.4mm * inward_n
            rot_mat = mathutils.Matrix((
                (t1.x, t2.x, inward_n.x, 0.0),
                (t1.y, t2.y, inward_n.y, 0.0),
                (t1.z, t2.z, inward_n.z, 0.0),
                (0.0,  0.0,  0.0,        1.0),
            ))
            center_pt = loc + inward_n * 0.4
            xform = mathutils.Matrix.Translation(center_pt) @ rot_mat
            bmesh.ops.transform(bm, matrix=xform, verts=bm.verts[:])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(c_obj.data)
            bm.free()
            cleat_objs.append(c_obj)

        if not cleat_objs:
            return None
        bpy.ops.object.select_all(action="DESELECT")
        for o in cleat_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = cleat_objs[0]
        if len(cleat_objs) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = name
        return joined

    def make_inflated_clearance(src_obj, offset_mm: float, name: str):
        c = clone_obj(src_obj, name)
        bpy.ops.object.select_all(action="DESELECT")
        c.select_set(True)
        bpy.context.view_layer.objects.active = c
        mod = c.modifiers.new(name="ClearanceDisplace", type="DISPLACE")
        mod.direction = "NORMAL"
        mod.mid_level = 0.0
        mod.strength = offset_mm
        bpy.ops.object.modifier_apply(modifier=mod.name)
        return c

    def split_layer_h2s(src_obj, layer_tag: str, add_cleats: bool = False):
        """Split a mesh into 2 Full-Width H2S parts along the Pectoral V-Chevron."""
        upper = clone_obj(src_obj, f"H2S_{layer_tag}_1_Upper")
        lower = clone_obj(src_obj, f"H2S_{layer_tag}_2_Lower")

        bool_op(upper, hs_below_chev, "DIFFERENCE")
        bool_op(upper, kerf_chev, "DIFFERENCE")

        bool_op(lower, hs_below_chev, "INTERSECT")
        bool_op(lower, kerf_chev, "DIFFERENCE")

        if add_cleats:
            cleats_chev = build_backside_cleat_union(src_obj, CHEVRON_CLEAT_UV, (1.0, 0.0), "H2S_Chev_Cleats")
            if cleats_chev is not None:
                lower_clear = make_inflated_clearance(lower, 0.24, "H2S_Lower_Clear")
                bool_op(cleats_chev, lower_clear, "DIFFERENCE")
                bool_op(upper, cleats_chev, "UNION")
                bpy.data.objects.remove(lower_clear, do_unlink=True)
                bpy.data.objects.remove(cleats_chev, do_unlink=True)

        return [
            (upper, f"{prefix}_H2S_{layer_tag}_1_Upper_Chest_FullWidth.stl"),
            (lower, f"{prefix}_H2S_{layer_tag}_2_Lower_Abdomen_FullWidth.stl"),
        ]

    def split_layer_p2s(src_obj, layer_tag: str, add_cleats: bool = False):
        """Split a mesh into 4 P2S (<=256x256x256mm) parts keeping the entire Roaring Skull uncut!"""
        # Start from Upper & Lower
        upper = clone_obj(src_obj, f"P2S_{layer_tag}_UpperTmp")
        lower = clone_obj(src_obj, f"P2S_{layer_tag}_LowerTmp")
        bool_op(upper, hs_below_chev, "DIFFERENCE")
        bool_op(upper, kerf_chev, "DIFFERENCE")
        bool_op(lower, hs_below_chev, "INTERSECT")
        bool_op(lower, kerf_chev, "DIFFERENCE")

        # Split Upper into Part 1 (UpperRight + Whole Skull, OUTSIDE hs_left_upper) and Part 2 (UpperLeft, INSIDE hs_left_upper)
        p1_ur_skull = clone_obj(upper, f"P2S_{layer_tag}_1_UpperRight_And_Skull")
        p2_ul_wing = clone_obj(upper, f"P2S_{layer_tag}_2_UpperLeft_Wing")
        bool_op(p1_ur_skull, hs_left_upper, "DIFFERENCE")
        bool_op(p1_ur_skull, kerf_upper, "DIFFERENCE")
        bool_op(p2_ul_wing, hs_left_upper, "INTERSECT")
        bool_op(p2_ul_wing, kerf_upper, "DIFFERENCE")

        # Split Lower into Part 3 (LowerLeft, INSIDE hs_left_lower) and Part 4 (LowerRight, OUTSIDE hs_left_lower)
        p3_ll = clone_obj(lower, f"P2S_{layer_tag}_3_LowerLeft_Abdomen")
        p4_lr = clone_obj(lower, f"P2S_{layer_tag}_4_LowerRight_Abdomen")
        bool_op(p3_ll, hs_left_lower, "INTERSECT")
        bool_op(p3_ll, kerf_lower, "DIFFERENCE")
        bool_op(p4_lr, hs_left_lower, "DIFFERENCE")
        bool_op(p4_lr, kerf_lower, "DIFFERENCE")

        bpy.data.objects.remove(upper, do_unlink=True)
        bpy.data.objects.remove(lower, do_unlink=True)

        if add_cleats:
            # 1. Upper-Halo cleats attached to Part 1 (Skull piece), cleared against Part 2 (UpperLeft) + Lower parts
            c_up = build_backside_cleat_union(src_obj, UPPER_CLEAT_UV, (0.0, 1.0), "P2S_Upper_Cleats")
            if c_up is not None:
                p2_cl = make_inflated_clearance(p2_ul_wing, 0.24, "P2_Clear")
                bool_op(c_up, p2_cl, "DIFFERENCE")
                bool_op(c_up, hs_below_chev, "DIFFERENCE")
                bool_op(p1_ur_skull, c_up, "UNION")
                bpy.data.objects.remove(p2_cl, do_unlink=True)
                bpy.data.objects.remove(c_up, do_unlink=True)

            # 2. Lower-Spine cleats attached to Part 4 (LowerRight), cleared against Part 3 (LowerLeft)
            c_lo = build_backside_cleat_union(src_obj, LOWER_CLEAT_UV, (0.0, 1.0), "P2S_Lower_Cleats")
            if c_lo is not None:
                p3_cl = make_inflated_clearance(p3_ll, 0.24, "P3_Clear")
                bool_op(c_lo, p3_cl, "DIFFERENCE")
                bool_op(p4_lr, c_lo, "UNION")
                bpy.data.objects.remove(p3_cl, do_unlink=True)
                bpy.data.objects.remove(c_lo, do_unlink=True)

            # 3. Chevron cleats: Left chevron cleats on Part 2 (UpperLeft) & Part 1, Right chevron cleats on Part 1, cleared against Part 3 & Part 4!
            c_ch_l = build_backside_cleat_union(src_obj, [CHEVRON_CLEAT_UV[0]], (1.0, 0.0), "P2S_ChevL_Cleat")
            if c_ch_l is not None:
                p3_cl = make_inflated_clearance(p3_ll, 0.24, "P3_ChevClear")
                bool_op(c_ch_l, p3_cl, "DIFFERENCE")
                bool_op(p2_ul_wing, c_ch_l, "UNION")
                bpy.data.objects.remove(p3_cl, do_unlink=True)
                bpy.data.objects.remove(c_ch_l, do_unlink=True)

            c_ch_r = build_backside_cleat_union(src_obj, CHEVRON_CLEAT_UV[1:], (1.0, 0.0), "P2S_ChevR_Cleats")
            if c_ch_r is not None:
                p3_cl = make_inflated_clearance(p3_ll, 0.24, "P3_ChevClear2")
                p4_cl = make_inflated_clearance(p4_lr, 0.24, "P4_ChevClear2")
                bool_op(c_ch_r, p3_cl, "DIFFERENCE")
                bool_op(c_ch_r, p4_cl, "DIFFERENCE")
                bool_op(p1_ur_skull, c_ch_r, "UNION")
                bpy.data.objects.remove(p3_cl, do_unlink=True)
                bpy.data.objects.remove(p4_cl, do_unlink=True)
                bpy.data.objects.remove(c_ch_r, do_unlink=True)

        return [
            (p1_ur_skull, f"{prefix}_P2S_{layer_tag}_1_UpperRight_And_Skull.stl"),
            (p2_ul_wing, f"{prefix}_P2S_{layer_tag}_2_UpperLeft_Wing.stl"),
            (p3_ll, f"{prefix}_P2S_{layer_tag}_3_LowerLeft_Abdomen.stl"),
            (p4_lr, f"{prefix}_P2S_{layer_tag}_4_LowerRight_Abdomen.stl"),
        ]

    # Split Armor (with hidden backside alignment cleats!) + Diffuser + Backplate!
    layers_to_process = [("Armor", armor_obj, True)]
    if diffuser_stl and diffuser_stl.exists():
        layers_to_process.append(("Diffuser_0p8mm", import_stl(diffuser_stl, "Diffuser_Master"), False))
    if backplate_stl and backplate_stl.exists():
        layers_to_process.append(("Backplate_10mm", import_stl(backplate_stl, "Backplate_Master"), False))

    p2s_armor_parts = []
    h2s_armor_parts = []

    for l_tag, l_obj, use_cleats in layers_to_process:
        p2s_res = split_layer_p2s(l_obj, l_tag, add_cleats=use_cleats)
        for o, fname in p2s_res:
            export_stl(o, out_p2s_dir / fname)
            _, _, sp, _ = get_bounds(o)
            fits_p2s = bool(np.all(sp <= 256.0))
            print(f"  [P2S {l_tag}] {fname:64s} -> span={sp.round(1).tolist()} mm (Fits 256mm P2S: {fits_p2s})")
            if l_tag == "Armor":
                p2s_armor_parts.append(o)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

        h2s_res = split_layer_h2s(l_obj, l_tag, add_cleats=use_cleats)
        for o, fname in h2s_res:
            export_stl(o, out_h2s_dir / fname)
            _, _, sp, _ = get_bounds(o)
            fits_h2s = bool((sp[w_idx] <= 340.0) and (sp[d_idx] <= 320.0) and (sp[2] <= 340.0))
            print(f"  [H2S {l_tag}] {fname:64s} -> span={sp.round(1).tolist()} mm (Fits 340x320x340 H2S: {fits_h2s})")
            if l_tag == "Armor":
                h2s_armor_parts.append(o)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    # Render Exploded Color-Coded Verification Previews for P2S (4-Piece) and H2S (2-Piece)!
    def render_exploded(parts, offsets, colors, out_png: Path):
        # Hide everything first
        for o in bpy.context.scene.objects:
            o.hide_render = True

        mat_list = []
        for idx, (o, off, col) in enumerate(zip(parts, offsets, colors)):
            o.hide_render = False
            loc_vec = [0.0, 0.0, 0.0]
            loc_vec[w_idx] = right_sign_w * off[0]
            loc_vec[d_idx] = front_sign_d * off[1]
            loc_vec[2] = off[2]
            o.location = mathutils.Vector(loc_vec)

            mat = bpy.data.materials.new(name=f"SplitMat_{idx}")
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
                bsdf.inputs["Roughness"].default_value = 0.42
                if "Metallic" in bsdf.inputs:
                    bsdf.inputs["Metallic"].default_value = 0.15
            o.data.materials.clear()
            o.data.materials.append(mat)
            mat_list.append(mat)

        scene = bpy.context.scene
        engine_items = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_items else "BLENDER_EEVEE"
        scene.render.resolution_x = 1400
        scene.render.resolution_y = 1400
        scene.render.film_transparent = False

        world = bpy.data.worlds.new("SplitStudioWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.11, 0.12, 0.14, 1.0)
            bg.inputs[1].default_value = 1.0

        center = mathutils.Vector((0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1]), 0.5 * (mn[2] + mx[2])))
        dist = float(span.max()) * 1.65

        cam_pos = center.copy()
        cam_pos[d_idx] += front_sign_d * dist * 0.92
        cam_pos[w_idx] -= right_sign_w * dist * 0.34
        cam_pos[2] += dist * 0.16

        cam_data = bpy.data.cameras.new("SplitCam")
        cam_data.lens = 52.0
        cam_data.clip_end = 5000.0
        cam_obj = bpy.data.objects.new("SplitCamObj", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = cam_pos
        direction = center - cam_pos
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam_obj

        # Key, Fill, Rim sun lights
        lights = []
        for l_name, energy, col_l, off_f, off_r, off_z in [
            ("KeySun", 4.2, (1.0, 0.97, 0.92), 1.2, -0.9, 1.0),
            ("FillSun", 2.1, (0.82, 0.90, 1.0), 1.1, 1.0, 0.35),
            ("RimSun", 2.8, (1.0, 0.94, 0.88), -0.9, 0.4, 1.0),
        ]:
            ld = bpy.data.lights.new(l_name, type="SUN")
            ld.energy = energy
            ld.color = col_l
            ld.angle = 0.12
            lo = bpy.data.objects.new(l_name, ld)
            bpy.context.collection.objects.link(lo)
            lp = center.copy()
            lp[d_idx] += front_sign_d * dist * off_f
            lp[w_idx] += right_sign_w * dist * off_r
            lp[2] += dist * off_z
            lo.location = lp
            lo.rotation_euler = (center - lp).to_track_quat("-Z", "Y").to_euler()
            lights.append(lo)

        out_png.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(out_png)
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)

        for lo in lights:
            bpy.data.objects.remove(lo, do_unlink=True)
        bpy.data.objects.remove(cam_obj, do_unlink=True)

    # Render P2S 4-piece exploded preview (gentle 18mm separation so rib seams & whole skull are crystal clear!)
    render_exploded(
        p2s_armor_parts,
        offsets=[(+11.0, 0.0, +12.0), (-14.0, 0.0, +12.0), (-11.0, 0.0, -12.0), (+11.0, 0.0, -12.0)],
        colors=[(0.86, 0.48, 0.20), (0.25, 0.68, 0.52), (0.28, 0.56, 0.86), (0.72, 0.64, 0.82)],
        out_png=render_p2s,
    )
    print(f"[Chest Splitter] Saved P2S 4-Piece Exploded Render -> {render_p2s}")

    # Render H2S 2-piece exploded preview
    render_exploded(
        h2s_armor_parts,
        offsets=[(0.0, 0.0, +15.0), (0.0, 0.0, -15.0)],
        colors=[(0.86, 0.48, 0.20), (0.28, 0.58, 0.86)],
        out_png=render_h2s,
    )
    print(f"[Chest Splitter] Saved H2S 2-Piece Exploded Render -> {render_h2s}")


def main() -> None:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Rib-Following EmberCore Chest Armor Splitter (P2S & H2S)")
    parser.add_argument("--project", default="MW_34_EmberCore_Roaring_Skull_Breastplate")
    parser.add_argument("--suffix", default="", help="Optional suffix e.g. _sized_correctly")
    args = parser.parse_args()

    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / args.project
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photo_dir = proj_dir / "07_Real_Print_Photos"

    # Infer prefix
    parts = args.project.split("_", 2)
    prefix = parts[2] if len(parts) >= 3 else args.project
    sfx = args.suffix

    armor_stl = stl_dir / f"{prefix}_LED_1_Armor_mm{sfx}.stl"
    diff_stl = stl_dir / f"{prefix}_LED_2_Diffuser_0p8mm{sfx}.stl"
    bp_stl = stl_dir / f"{prefix}_LED_3_Backplate_10mm{sfx}.stl"

    if not armor_stl.exists():
        raise FileNotFoundError(f"Could not find {armor_stl}. Run embercore_led_layers.py first!")

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        cfg_file = Path(td) / "split_cfg.json"
        cfg = {
            "prefix": f"{prefix}{sfx}",
            "armor_stl": str(armor_stl),
            "diffuser_stl": str(diff_stl) if diff_stl.exists() else "",
            "backplate_stl": str(bp_stl) if bp_stl.exists() else "",
            "out_p2s_dir": str(stl_dir / f"Split_P2S_256mm_Bed_4Piece{sfx}"),
            "out_h2s_dir": str(stl_dir / f"Split_H2S_340mm_Bed_2Piece{sfx}"),
            "render_p2s": str(photo_dir / f"10_{prefix}{sfx}_P2S_4Piece_RibSplit_Exploded.png"),
            "render_h2s": str(photo_dir / f"11_{prefix}{sfx}_H2S_2Piece_RibSplit_Exploded.png"),
        }
        cfg_file.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        cmd = [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "blender_split",
            str(cfg_file),
        ]
        print(f"Launching Headless Blender Rib-Following Chest Splitter for {args.project}{sfx}...")
        res = subprocess.run(cmd, capture_output=True, text=True)
        for line in res.stdout.splitlines():
            if "[Chest Splitter]" in line or "[P2S" in line or "[H2S" in line or "Error" in line:
                print(line)
        if res.returncode != 0:
            print(res.stderr)
            raise RuntimeError(f"Blender chest split failed (exit {res.returncode})")


if __name__ == "__main__":
    if "--" in sys.argv and "blender_split" in sys.argv[sys.argv.index("--") + 1 :]:
        idx = sys.argv.index("--")
        run_blender_split(sys.argv[idx + 2])
    else:
        main()
