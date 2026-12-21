#!/usr/bin/env python3
"""
AutoLab V5 Headless Blender 5.2 Anatomical Subsurf + Multires Micro-Sculpt Engine (`R1` Collector Grade)
========================================================================================================
Zero-Tripo, 100% programmatic ZBrush-class organic anatomy engine.
Builds 6 true anatomical Quad-Loop Subdivision + Weighted Crease + Boolean Osteology +
High-Density Vector-Field Multires micro-sculpted components:

  1. `v5_dragon_head_right.stl`    : Horizontally poised Weta-class draconic head & S-neck,
                                     sleek low-profile rearward-overlapping kite armor scales
                                     (ZERO corn-on-the-cob bumps!), flat-topped muscular
                                     crocodilian snout, flaring nostril curls, deep sculpted
                                     upper/lower eyelid folds + almond eyeball, sweeping gently
                                     upturned ribbed horns, 4 crisp fanned cheek-ruff horns,
                                     and heavy muscular roaring mandible!
  2. `v5_dragon_claw_pommel.stl`   : Sculpted 3-talon knuckled scaly dragon claw grasping the
                                     faceted crystal pommel tightly!
  3. `v5_fenrir_wolf_pommel.stl`   : Domed cranium (ZERO flat top!), tall cupped pointed ears,
                                     knitted V-brow w/ vertical frown crease, sculpted upper &
                                     lower eyelid folds + convex fierce wolf eyes, bold forward-
                                     projecting canine snout w/ flared nose pad & philtrum,
                                     snarling curled lips, projecting hinged lower jaw, & 4 bold
                                     fanning Norse cheek-ruff tufts w/ per-lock tangent hair
                                     grooves (ZERO global box cliffs or radiator stripes!).
  4. `v5_wolf_cheek_medallion.stl` : Regal Viking side-profile snarling wolf relief (squared-off
                                     canine muzzle, curled snarling lip, angled eye, twin ears,
                                     5 sweeping curved mane scrolls — ZERO bird beak or cliff!).
  5. `v5_stag_skull.stl`           : Museum osteology cervid skull — smooth domed cranium,
                                     unbroken postorbital bone rings, sweeping occipital profile,
                                     deep hollow orbits, lacrimal tear fossae, cavernous piriform
                                     nasal cavity w/ wafer-thin septum, open teardrop premaxilla
                                     slits, serrated sagittal & nasofrontal sutures, & foramina!
  6. `v5_stag_antlers.stl`         : Wide majestic asymmetric lyre antlers w/ deep curve-following
                                     longitudinal vascular bone furrows and crisp raised beaded
                                     bone coronet burr necklaces!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def _blender_script_source() -> str:
    return r'''
import json, math, sys, bpy, bmesh, mathutils
import numpy as np
from pathlib import Path

# ==============================================================================
# CORE BLENDER BMESH QUAD-LOFT + SUBSURF + PER-LOCK TANGENT SCULPT KERNEL
# ==============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def loft_quad_rings_bmesh(bm, rings_xyz, cap_start=True, cap_end=True, crease_indices=None, crease_val=0.0):
    M = len(rings_xyz)
    K = len(rings_xyz[0])
    v_grid = []
    for i in range(M):
        row = [bm.verts.new(tuple(float(c) for c in pt)) for pt in rings_xyz[i]]
        v_grid.append(row)
    bm.verts.ensure_lookup_table()
    for i in range(M - 1):
        r0, r1 = v_grid[i], v_grid[i + 1]
        for j in range(K):
            jn = (j + 1) % K
            try:
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                pass
    if cap_start:
        c0 = np.mean(rings_xyz[0], axis=0)
        vc = bm.verts.new((float(c0[0]), float(c0[1]), float(c0[2])))
        r0 = v_grid[0]
        for j in range(K):
            jn = (j + 1) % K
            try:
                bm.faces.new((r0[jn], r0[j], vc))
            except ValueError:
                pass
    if cap_end:
        c1 = np.mean(rings_xyz[-1], axis=0)
        vc = bm.verts.new((float(c1[0]), float(c1[1]), float(c1[2])))
        r1 = v_grid[-1]
        for j in range(K):
            jn = (j + 1) % K
            try:
                bm.faces.new((r1[j], r1[jn], vc))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if crease_indices and crease_val > 0.0:
        crease_layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        cset = set(crease_indices)
        for i in range(M - 1):
            for j in cset:
                e = bm.edges.get((v_grid[i][j], v_grid[i + 1][j]))
                if e is not None:
                    e[crease_layer] = float(crease_val)
    return v_grid

def apply_subsurf(obj, levels=2):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    mod.use_creases = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)

def get_verts_normals(obj):
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    no = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    return co.reshape(n, 3), no.reshape(n, 3)

def set_verts(obj, verts):
    me = obj.data
    v_clean = np.nan_to_num(np.asarray(verts, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    me.vertices.foreach_set("co", np.ascontiguousarray(v_clean).ravel())
    me.update()

def voxel_weld_and_decimate(objs, voxel_mm, smooth_iters=2, target_tris=100000, post_sculpt_fn=None):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    rem = obj.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = float(voxel_mm)
    rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    if smooth_iters > 0:
        sm = obj.modifiers.new("Fair", "CORRECTIVE_SMOOTH")
        sm.factor = 0.40
        sm.iterations = int(smooth_iters)
        sm.smooth_type = "LENGTH_WEIGHTED"
        bpy.ops.object.modifier_apply(modifier=sm.name)
    if post_sculpt_fn is not None:
        post_sculpt_fn(obj)
    tri = obj.modifiers.new("Tri", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    cur = len(obj.data.polygons)
    if target_tris and cur > target_tris:
        dec = obj.modifiers.new("Dec", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = max(0.05, float(target_tris) / float(cur))
        bpy.ops.object.modifier_apply(modifier=dec.name)
    return obj

def export_stl(obj, path_str):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    Path(path_str).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.stl_export(filepath=path_str, export_selected_objects=True, ascii_format=False)

def catmull_rom(arr, n_out):
    arr = np.asarray(arr, dtype=np.float64)
    if len(arr) == 2:
        t = np.linspace(0, 1, n_out)[:, None]
        return arr[0]*(1-t) + arr[1]*t
    P = np.vstack([2*arr[0]-arr[1], arr, 2*arr[-1]-arr[-2]])
    segs = len(arr) - 1
    us = np.linspace(0, segs, n_out)
    out = []
    for u in us:
        i = min(segs - 1, int(u))
        t = u - i
        p0, p1, p2, p3 = P[i], P[i+1], P[i+2], P[i+3]
        q = 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
        out.append(q)
    return np.asarray(out, dtype=np.float64)

def make_spline_tube_obj(name, ctrl_pts, ctrl_rads, n_rings=24, k_circ=16, sy_scale=1.0,
                         crease_top=False, flute_n=0, flute_amp=0.0, twist_turns=0.0,
                         rib_amp=0.0, rib_freq=0.0, subsurf_lvl=2):
    C = catmull_rom(ctrl_pts, n_rings)
    R = np.maximum(0.25, catmull_rom(np.asarray(ctrl_rads, dtype=np.float64)[:, None], n_rings)[:, 0])
    T0 = C[1] - C[0]; T0 /= max(1e-9, np.linalg.norm(T0))
    ref = np.array([0,0,1.0]) if abs(T0[2]) < 0.85 else np.array([1.0,0,0])
    B = np.cross(T0, ref); B /= max(1e-9, np.linalg.norm(B))
    ths = np.linspace(0, 2*math.pi, k_circ, endpoint=False)
    rings = []
    for i in range(n_rings):
        s = i / max(1, n_rings - 1)
        T = C[min(n_rings-1, i+1)] - C[max(0, i-1)]; T /= max(1e-9, np.linalg.norm(T))
        B = B - np.dot(B, T)*T
        bl = np.linalg.norm(B)
        if bl < 1e-6:
            ref = np.array([0,0,1.0]) if abs(T[2]) < 0.85 else np.array([1.0,0,0])
            B = np.cross(T, ref); B /= max(1e-9, np.linalg.norm(B))
        else:
            B /= bl
        N = np.cross(T, B); N /= max(1e-9, np.linalg.norm(N))
        r_b = R[i]
        if rib_amp != 0.0:
            # Asymmetric sawtooth horn growth rings (steep back edge, gentle front slope!)
            ph = (rib_freq * s) % 1.0
            r_b += rib_amp * (1.0 - 2.0 * abs(ph - 0.30)) * min(1.0, (1.0 - s) * 2.4) * min(1.0, s * 6.0)
        rs = np.full(k_circ, max(0.25, r_b))
        if flute_n > 0 and flute_amp > 0.0:
            env = min(1.0, max(0.18, s / 0.10)) * min(1.0, (1.0 - s) / 0.14)
            # Deep organic vascular bone channels following the EXACT spline curve!
            v1 = np.cos(flute_n * ths + 2.0 * math.pi * twist_turns * s)
            v2 = np.cos((flute_n + 5) * ths - 1.3 * math.pi * twist_turns * s + 0.7)
            rs -= flute_amp * (0.65 * (0.5 + 0.5 * v1)**1.8 + 0.35 * (0.5 + 0.5 * v2)**2.0) * env
        ring = C[i][None,:] + (rs*np.cos(ths))[:,None]*B[None,:] + (rs*sy_scale*np.sin(ths))[:,None]*N[None,:]
        rings.append(ring)
    bm = bmesh.new()
    ci = [k_circ//4] if crease_top else None
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=ci, crease_val=0.80 if crease_top else 0.0)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0:
        apply_subsurf(obj, subsurf_lvl)
    return obj

def make_sculpted_tuft(name, ctrl_pts, widths, thicks, keel_dir=(0,-1,0), n_rings=16,
                       strand_grooves=2, groove_depth=0.18, subsurf_lvl=2, crease_val=0.62):
    """
    Sculpted curved organic fur-lock / horn-plate blade with OPTIONAL PER-LOCK TANGENT
    HAIR GROOVES built directly into the cross-section! Every hair groove flows 100% ALONG
    the lock's own spline curve — ZERO global grid stripes or box-mask cliffs!
    """
    C = catmull_rom(ctrl_pts, n_rings)
    W = np.maximum(0.22, catmull_rom(np.asarray(widths, dtype=np.float64)[:, None], n_rings)[:, 0])
    H = np.maximum(0.22, catmull_rom(np.asarray(thicks, dtype=np.float64)[:, None], n_rings)[:, 0])
    Kref = np.asarray(keel_dir, dtype=np.float64); Kref /= max(1e-9, np.linalg.norm(Kref))

    # 16-point high-craft diamond-leaf profile with crisp central ridge & smooth flank hair channels!
    K = 16
    ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    prof_u = np.cos(ths)
    # Front side (`sin > 0`) gets a raised central sculptural keel + gentle longitudinal hair flutes!
    prof_v = np.where(np.sin(ths) >= 0, np.maximum(0.0, np.sin(ths))**0.78, -0.58 * (np.abs(np.sin(ths))**0.85))
    if strand_grooves > 0 and groove_depth > 0.0:
        # Carve fine clean grooves strictly on the front surface along u in (-0.8, 0.8), keeping center ridge proud!
        front = np.sin(ths) > 0.15
        g_wave = np.where(front, np.abs(np.sin(math.pi * strand_grooves * prof_u)), 0.0)
        prof_v = prof_v - groove_depth * (1.0 - g_wave) * np.where(front, np.sin(ths), 0.0)

    rings = []
    for i in range(n_rings):
        s = i / max(1, n_rings - 1)
        T = C[min(n_rings-1, i+1)] - C[max(0, i-1)]; T /= max(1e-9, np.linalg.norm(T))
        B = np.cross(Kref, T)
        if np.linalg.norm(B) < 1e-5:
            B = np.array([1.0, 0.0, 0.0]) if abs(T[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
            B = B - np.dot(B, T)*T; B /= max(1e-9, np.linalg.norm(B))
        else:
            B /= np.linalg.norm(B)
        N = np.cross(T, B); N /= max(1e-9, np.linalg.norm(N))
        # Ensure N aligns with Kref (front/keel outward!)
        if np.dot(N, Kref) < 0:
            N = -N; B = -B
        # Taper tip smoothly to sharp needle point
        ring = C[i][None,:] + (W[i]*prof_u)[:,None]*B[None,:] + (H[i]*prof_v)[:,None]*N[None,:]
        rings.append(ring)
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[0, 4, 8], crease_val=crease_val)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0:
        apply_subsurf(obj, subsurf_lvl)
    return obj


# ==============================================================================
# 1. V5 R1 DRAGON HEAD (RIGHT SIDE, x=10..112, z=160..229)
#    Horizontally poised Weta Smaug draconic head, flat-topped crocodilian snout,
#    sleek low-profile rearward-overlapping kite scales, sculpted eyelid folds,
#    sweeping gently upturned horns, 4 crisp fanned cheek-ruff horns!
# ==============================================================================
def build_dragon_head_v5(out_stl):
    clear_scene()
    objs = []

    # A. Horizontally poised muscular S-neck & chiseled crocodilian draconic skull!
    # Matches O1 concept exact pose: neck leaves hub horizontally (z=182), rises slightly (189),
    # skull sits proud and level (z=191..195) with squared muscular snout (x=108, z=190)!
    neck_stations = [
        # (x, z_c, ry_halfw, rz_top, rz_bot, brow_flat, cheek_tuck)
        ( 10.0, 181.5, 16.5, 16.2, 14.5, 0.10, 0.00),
        ( 24.0, 184.0, 15.8, 15.4, 13.8, 0.12, 0.04),
        ( 40.0, 187.8, 14.6, 14.4, 12.6, 0.16, 0.08),
        ( 55.0, 190.5, 13.8, 13.6, 11.4, 0.22, 0.12),
        ( 66.0, 192.2, 15.2, 13.4,  9.5, 0.34, 0.18),  # Broad angular temporal/cheek flare!
        ( 76.0, 192.8, 13.0, 12.6,  7.2, 0.42, 0.26),  # Deep orbital eye recess waist!
        ( 86.0, 191.6, 11.2, 10.2,  6.2, 0.46, 0.18),  # Heavy muscular reptilian upper snout!
        ( 96.0, 190.5,  9.8,  8.6,  5.6, 0.44, 0.10),  # Flared nostril bosses
        (104.5, 189.8,  8.2,  7.6,  5.4, 0.35, 0.04),  # Squared-off fierce crocodilian muzzle!
        (109.2, 186.8,  4.8,  4.8,  4.4, 0.15, 0.00),  # Subtle hooked upper lip tip (NOT bird beak!)
    ]
    K = 28
    ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (x, zc, ry, rzt, rzb, bflat, ctuck) in neck_stations:
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th)
            r_y = ry * ct
            if st >= 0:
                # Flat-topped angular reptilian snout table + flared lateral supraorbital ridge at ±42 deg!
                brow_ridge = 1.0 + bflat * 0.45 * math.exp(-(((abs(ct) - 0.72) / 0.20)**2))
                r_z = rzt * (st ** (0.85 - 0.15 * bflat)) * brow_ridge
                # Slightly flattened dorsal crown table on snout
                if abs(ct) < 0.48 and x > 64.0:
                    r_z *= (1.0 - 0.12 * (1.0 - (abs(ct)/0.48)**2))
            else:
                # Muscular sinusoidal upper maxilla lip edge + recessed palatal vault
                r_z = -rzb * (abs(st) ** 0.90)
                # Flared muscular lip ridge around outer mouth rim (`|ct| ~ 0.85, st ~ -0.5`)
                if x > 74.0:
                    r_y *= (1.0 + 0.10 * math.exp(-(((st + 0.35)/0.30)**2)) - ctuck * 0.6 * (abs(st)**2))
                else:
                    r_y *= (1.0 - ctuck * (abs(st)**2))
            pts.append((x, r_y, zc + r_z))
        rings.append(np.asarray(pts))
    bm_skull = bmesh.new()
    loft_quad_rings_bmesh(bm_skull, rings, cap_start=True, cap_end=True, crease_indices=[3, 7, 11], crease_val=0.58)
    skull_o = create_mesh_obj("DragonSkull", bm_skull)
    apply_subsurf(skull_o, 2)
    objs.append(skull_o)

    # B. Graceful Swept-Back Slightly Upturned Ribbed Horns + Sculpted Heavy Brow Armor + 4 Crisp Fanned Cheek-Ruff Spikes!
    for sy in (+1.0, -1.0):
        # 1. Primary sweeping dragon horn (exact graceful ~32° backward sweep + subtle upturned tip from O1 concept!)
        objs.append(make_spline_tube_obj(
            f"MainHorn_{sy}",
            [(85.0, sy*7.2, 195.8), (74.5, sy*12.2, 200.6), (62.0, sy*12.8, 206.5),
             (50.5, sy*11.2, 214.0), (41.0, sy*8.5, 222.5), (34.0, sy*6.0, 229.0)],
            [3.2, 5.4, 5.0, 3.8, 2.2, 0.60], n_rings=28, k_circ=16, sy_scale=0.86,
            crease_top=True, rib_amp=0.60, rib_freq=11.0, subsurf_lvl=2,
        ))
        # 2. Secondary temple horn sweeping right behind main horn!
        objs.append(make_spline_tube_obj(
            f"SecHorn_{sy}",
            [(68.0, sy*10.5, 194.2), (56.5, sy*13.0, 200.5), (46.5, sy*11.8, 208.5), (39.5, sy*9.2, 215.2)],
            [4.0, 3.3, 2.1, 0.55], n_rings=18, k_circ=14, rib_amp=0.35, rib_freq=7.0, subsurf_lvl=2,
        ))
        # 3. Sculpted overhanging upper & lower eyelid armor folds flanking recessed eye (`x=77, y=±10.6, z=193.2`)!
        objs.append(make_sculpted_tuft(
            f"UpperLid_{sy}",
            [(85.0, sy*9.8, 194.5), (78.0, sy*13.0, 197.6), (71.5, sy*12.6, 196.4)],
            [3.2, 4.2, 3.2], [2.8, 3.8, 2.6], keel_dir=(0.0, sy*0.85, 0.52), n_rings=10, strand_grooves=0, subsurf_lvl=2,
        ))
        objs.append(make_sculpted_tuft(
            f"LowerLid_{sy}",
            [(83.5, sy*9.8, 190.6), (77.5, sy*12.2, 189.2), (71.5, sy*12.4, 190.8)],
            [2.4, 3.0, 2.6], [2.2, 2.6, 2.2], keel_dir=(0.0, sy*0.92, -0.35), n_rings=10, strand_grooves=0, subsurf_lvl=2,
        ))
        # Sculpted smooth reptilian eyeball tucked INSIDE the eyelid folds!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(77.2, sy*10.0, 193.2))
        ey = bpy.context.active_object; ey.scale = (3.6, 2.5, 2.3); objs.append(ey)

        # 4. Flared muscular scrolled dragon nostril hood (`x=101..106`)!
        objs.append(make_sculpted_tuft(
            f"NostrilHood_{sy}",
            [(97.5, sy*6.8, 193.2), (103.0, sy*7.4, 193.6), (107.0, sy*5.4, 191.4)],
            [3.4, 3.6, 2.0], [3.2, 3.6, 2.0], keel_dir=(0.1, sy*0.85, 0.5), n_rings=10, strand_grooves=0, subsurf_lvl=2,
        ))

        # 5. FOUR CRISP CLEAN FANNED CHEEK-RUFF HORN PLATES (exact iconic dragon ruff behind jaw from O1 concept!)
        ruff_specs = [
            ([(68.0, sy*11.2, 190.5), (57.0, sy*13.8, 190.0), (46.5, sy*12.0, 191.2)], [4.2, 3.2, 0.6]),
            ([(68.5, sy*11.0, 185.5), (56.5, sy*13.6, 182.2), (46.0, sy*11.8, 180.0)], [4.5, 3.4, 0.6]),
            ([(68.0, sy*10.2, 180.2), (57.5, sy*12.2, 174.2), (48.0, sy*10.2, 170.5)], [4.2, 3.0, 0.6]),
            ([(69.0, sy* 8.4, 175.0), (61.0, sy* 9.8, 168.0), (54.0, sy* 8.0, 164.0)], [3.6, 2.5, 0.55]),
        ]
        for ri, (pts, ws) in enumerate(ruff_specs):
            objs.append(make_sculpted_tuft(
                f"CheekRuff_{sy}_{ri}", pts, ws, [w*0.72 for w in ws],
                keel_dir=(0.0, sy, 0.0), n_rings=10, strand_grooves=0, subsurf_lvl=2, crease_val=0.72,
            ))
        # Muscular masseter jaw-hinge tendon connecting upper cheek cleanly into lower mandible (ZERO floating jaw!)
        objs.append(make_spline_tube_obj(
            f"JawMuscle_{sy}",
            [(62.0, sy*9.8, 186.5), (67.5, sy*8.5, 179.0), (74.5, sy*6.6, 172.5)],
            [5.8, 4.8, 3.8], n_rings=10, k_circ=12, subsurf_lvl=1,
        ))

    # C. Heavy Muscular Roaring Lower Mandible + Curved Chin Tip + Staggered Chin Spikes!
    objs.append(make_spline_tube_obj(
        "LowerMandible",
        [(54.0, 0.0, 180.0), (66.0, 0.0, 173.5), (80.0, 0.0, 169.0), (93.5, 0.0, 168.5), (100.5, 0.0, 172.0)],
        [11.4, 9.2, 7.2, 5.4, 2.6], n_rings=20, k_circ=18, sy_scale=0.76, subsurf_lvl=2,
    ))
    objs.append(make_sculpted_tuft(
        "ChinSpur1", [(88.0, 0.0, 167.2), (83.0, 0.0, 161.2), (77.5, 0.0, 158.2)],
        [3.6, 2.5, 0.6], [4.2, 2.8, 0.6], keel_dir=(0.85, 0.0, -0.52), n_rings=8, strand_grooves=0,
    ))
    objs.append(make_sculpted_tuft(
        "ChinSpur2", [(76.0, 0.0, 168.5), (71.5, 0.0, 163.2), (66.5, 0.0, 160.8)],
        [3.2, 2.2, 0.55], [3.6, 2.4, 0.55], keel_dir=(0.85, 0.0, -0.52), n_rings=8, strand_grooves=0,
    ))

    # D. Crisp Dorsal Reptilian Crest Ridges along Neck & Brow!
    for idx_s, (sx, sz, ex, ez, w0) in enumerate([
        (100.5, 193.5, 103.5, 197.2, 2.0),
        ( 70.0, 198.2,  60.0, 205.5, 3.0),
        ( 56.0, 197.8,  45.5, 205.5, 3.4),
        ( 42.0, 195.8,  32.0, 202.8, 3.2),
        ( 28.0, 192.6,  19.0, 198.5, 2.8),
    ]):
        objs.append(make_sculpted_tuft(
            f"DorsalCrest_{idx_s}", [(sx, 0, sz), (0.5*(sx+ex), 0, 0.5*(sz+ez)+1.0), (ex, 0, ez)],
            [w0, w0*0.65, 0.5], [w0*1.15, w0*0.75, 0.5], keel_dir=(0.65, 0.0, 0.76), n_rings=8, strand_grooves=0,
        ))

    # E. High-Res Voxel Weld (0.42 mm) + SLEEK OVERLAPPING DIRECTIONAL KITE ARMOR SCALES + NOSTRIL/PALATE CARVE!
    def micro_sculpt_dragon_r1(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        absY = np.abs(Y)
        disp = np.zeros(len(V), dtype=np.float64)

        # 1. Crisp deep dark nostril pits inside nostril hoods!
        d_nos = np.sqrt(((X - 103.8)/2.4)**2 + ((absY - 5.2)/2.2)**2 + ((Z - 191.2)/1.8)**2)
        disp -= 3.2 * np.exp(-((d_nos / 0.85)**2.4))

        # 2. Clean dark inner-mouth throat channel strictly between upper & lower teeth (preserves heavy jaw hinge!)
        m_mouth = (X > 72.0) & (X < 105.0) & (absY < 7.8)
        if np.any(m_mouth):
            zm = 181.2 - 0.08 * (X[m_mouth] - 72.0)
            dm = np.abs(Z[m_mouth] - zm)
            disp[m_mouth] -= 3.6 * np.exp(-((dm / 3.8)**2.4)) * np.clip((X[m_mouth] - 72.0)/7.0, 0, 1)

        # 3. SLEEK OVERLAPPING REARWARD-POINTING KITE ARMOR SCALES (ZERO puffy pineapple cubes!)
        # Each scale slopes gently UP toward the rear (-X) and drops cleanly at its overlapping trailing edge!
        neck_z = 181.5 + 0.19 * np.clip(X - 10.0, 0.0, 56.0)
        ang = np.arctan2(Z - neck_z, Y)
        d_eye = np.sqrt(((X - 77.2)/7.5)**2 + ((absY - 10.8)/6.5)**2 + ((Z - 193.2)/5.2)**2)
        m_neck = (X >= 11.5) & (X <= 73.0)
        if np.any(m_neck):
            t_g = np.clip((X[m_neck] - 11.5) / 61.5, 0.0, 1.0)
            # Smoothly shrinks scale pitch from 8.2mm near hub to 4.4mm behind cheek!
            u_sc = (X[m_neck] - 11.5) / (8.4 - 2.6 * t_g)
            v_sc = (ang[m_neck] / (2.0 * math.pi)) * (10.5 + 4.5 * t_g)
            # Staggered diamond-kite tiling with asymmetric shingle step (proud at trailing -X edge!)
            a1 = (u_sc + v_sc) % 1.0
            a2 = (u_sc - v_sc) % 1.0
            # Local kite coords: `s_long` goes 0 (front tucked root) -> 1 (proud overlapping rear point!)
            # `s_lat` measures distance from sharp diamond borders
            s_edge = np.minimum(np.minimum(a1, 1.0 - a1), np.minimum(a2, 1.0 - a2)) * 2.0
            # Asymmetric shingle ramp: rises smoothly toward rear tip, crisp thin bevel groove between tiles!
            ramp = np.clip(1.0 - 0.5 * (a1 + a2), 0.0, 1.0)
            tile_h = (0.35 + 0.65 * (ramp ** 0.72)) * (s_edge ** 0.34)
            # Subtle flat bevel crown + sharp hairline shadow groove between plates!
            groove = np.exp(-((s_edge / 0.14)**2))
            # Ventral belly scutes (`sin(ang) < -0.62`, wide smooth armored horizontal bands under throat!)
            is_belly = np.clip((-np.sin(ang[m_neck]) - 0.58) / 0.25, 0.0, 1.0)
            b_ph = (u_sc * 1.15) % 1.0
            belly_h = (0.25 + 0.75 * (1.0 - b_ph)) - 0.85 * np.exp(-((np.minimum(b_ph, 1.0 - b_ph)/0.10)**2))

            env = np.clip((X[m_neck] - 11.5)/3.5, 0, 1) * np.clip((73.0 - X[m_neck])/10.0, 0, 1)
            eye_clr = np.clip((d_eye[m_neck] - 1.15)/0.35, 0, 1)
            amp = 1.62 * (1.0 - 0.35 * t_g)
            sc_val = (1.0 - is_belly) * (amp * tile_h - 0.92 * groove) + is_belly * (1.25 * belly_h)
            disp[m_neck] += env * eye_clr * sc_val

        # 4. Crisp armored snout bridge plates + angular reptile cheek scales + subtle muscular lip creases (`X > 74`)!
        m_sn = (X > 74.0) & (X < 107.0) & (Z > 184.0)
        if np.any(m_sn):
            eye_clr = np.clip((d_eye[m_sn] - 1.02)/0.32, 0, 1)
            # Sculpted overlapping dorsal snout armor plates running along top bridge (`absY < 7.5`)
            u_sn = (X[m_sn] - 74.0) / 5.4
            v_sn = (Y[m_sn] / 5.2)
            a1 = (u_sn + 0.5*v_sn) % 1.0
            a2 = (u_sn - 0.5*v_sn) % 1.0
            se = np.minimum(np.minimum(a1, 1.0-a1), np.minimum(a2, 1.0-a2)) * 2.0
            plate_h = (0.72 * (se**0.35) - 0.58 * np.exp(-((se/0.14)**2))) * np.clip((106.0 - X[m_sn])/6.0, 0, 1)
            # Bold sculpted sinusoidal upper lip margin & jaw-line scutes!
            lip_wr = -0.52 * np.exp(-((np.sin(0.62 * X[m_sn] + 0.18 * Z[m_sn]) / 0.24)**2)) * np.clip((absY[m_sn] - 3.5)/3.5, 0, 1)
            disp[m_sn] += eye_clr * (plate_h + lip_wr)

        set_verts(obj, V + N * disp[:, None])

    hero = voxel_weld_and_decimate(objs, voxel_mm=0.42, smooth_iters=2, target_tris=82000, post_sculpt_fn=micro_sculpt_dragon_r1)
    export_stl(hero, out_stl)


# ==============================================================================
# 1B. V5 R1 SCULPTED KNUCKLED DRAGON CLAW POMMEL (`Z=0..56`)
#     4 muscular scaly articulated reptilian talons gripping faceted quartz gem!
# ==============================================================================
def build_dragon_claw_pommel_v5(out_stl):
    clear_scene()
    objs = []
    # Tapered organic dragon ankle/wrist socket flowing seamlessly down into the 4 arched talons (ZERO flat cylinder!)
    wrist_st = [
        (58.0, 14.2, 12.2),
        (52.0, 16.2, 14.0),
        (45.0, 15.2, 13.0),
        (38.5,  9.5,  8.5),
    ]
    ths_w = np.linspace(0, 2*math.pi, 20, endpoint=False)
    w_rings = [np.column_stack([rx*np.cos(ths_w), ry*np.sin(ths_w), np.full(20, z)]) for (z, rx, ry) in wrist_st]
    bm_w = bmesh.new(); loft_quad_rings_bmesh(bm_w, w_rings, cap_start=True, cap_end=True)
    wo = create_mesh_obj("ClawWrist", bm_w); apply_subsurf(wo, 2); objs.append(wo)

    # 4 articulated muscular knuckled dragon talons hugging the faceted crystal pommel tightly!
    claw_angles = [0.0, 90.0, 180.0, 270.0]
    for ci, ang_d in enumerate(claw_angles):
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        is_side = (ci in (0, 2))
        r_mid = 23.6 if is_side else 18.8
        r_kn = 22.6 if is_side else 18.2
        r_tip = 13.0 if is_side else 10.6
        z_tip = 7.2 if is_side else 11.8
        pts = [
            (ca*11.5, sa*10.0, 51.0),
            (ca*r_mid, sa*r_mid*0.86, 38.5),
            (ca*r_kn,  sa*r_kn*0.86,  23.5),
            (ca*(r_tip+2.0), sa*(r_tip+2.0)*0.86, z_tip+5.5),
            (ca*r_tip, sa*r_tip*0.86, z_tip),
        ]
        objs.append(make_spline_tube_obj(
            f"Talon_{ci}", pts, [6.4, 5.2, 4.0, 2.5, 0.65], n_rings=24, k_circ=14,
            sy_scale=0.88, crease_top=True, rib_amp=0.52, rib_freq=9.0, subsurf_lvl=2,
        ))
        for pk, rk in [(pts[1], 5.8), (pts[2], 4.6)]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=rk, location=pk)
            objs.append(bpy.context.active_object)

    def micro_sculpt_claws(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        # Crisp transverse dorsal reptile toe-scutes wrapping cleanly across knuckles (smooth sharp claw tips below Z=16!)
        ph = (Z / 3.6) % 1.0
        scute = 0.62 * (1.0 - ph) - 0.54 * np.exp(-((np.minimum(ph, 1.0 - ph)/0.12)**2))
        env = np.clip((Z - 16.0)/7.0, 0, 1) * np.clip((54.0 - Z)/6.0, 0, 1)
        set_verts(obj, V + N * (env * scute)[:, None])

    claws = voxel_weld_and_decimate(objs, voxel_mm=0.44, smooth_iters=2, target_tris=38000, post_sculpt_fn=micro_sculpt_claws)
    export_stl(claws, out_stl)


# ==============================================================================
# 2. V5 R1 FENRIR WOLF POMMEL (`Z=0..144`, `W=116`) + VIKING WOLF CHEEK MEDALLION
#    DOMED cranium (ZERO flat top!), bold projecting canine muzzle, knitted V-brow,
#    sculpted eyelids + fierce eyeballs, 4 bold fanning Norse cheek-ruff tufts w/
#    per-lock tangent hair grooves — ZERO box cliffs, ZERO radiator stripes!
# ==============================================================================
def build_fenrir_wolf_v5(out_pommel_stl, out_medallion_stl):
    clear_scene()
    objs = []

    # A. Domed Muscular Canine Skull Core (rounded crown dome at Z=122..136 — ZERO flat tabletop!)
    skull_rings = [
        # (z, rx, ry_front(-Y), ry_back(+Y), y_shift)
        (134.0,  9.5,  7.5,  8.5,  4.0),  # Smoothly domed occipital crown apex!
        (124.0, 23.0, 17.0, 19.5,  2.5),  # Rounded forehead dome between ears
        (110.0, 32.5, 22.5, 24.0,  0.5),  # Upper cranium
        ( 95.0, 37.5, 27.5, 25.0, -1.5),  # Muscular brow & temporal bridge
        ( 78.0, 36.5, 27.0, 24.0, -2.0),  # Cheekbone arch
        ( 60.0, 28.0, 24.0, 21.0, -2.5),  # Mid jaw / cheek base
        ( 40.0, 20.0, 18.0, 17.0, -1.5),  # Throat / lower cheek
        ( 20.0, 14.5, 13.5, 13.0,  0.0),  # Lower chin root
        (  3.0,  5.0,  5.5,  5.0,  1.5),  # Tapered beard root
    ]
    K = 24
    ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (z, rx, ryf, ryb, ys) in skull_rings:
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th)
            x = rx * ct
            y = ys - ryf * (abs(st)**0.92) if st < 0 else ys + ryb * (st**0.95)
            pts.append((x, y, z))
        rings.append(np.asarray(pts))
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True)
    sk = create_mesh_obj("WolfSkullCore", bm)
    apply_subsurf(sk, 2)
    objs.append(sk)

    # B. SLEEK LUPINE FORWARD-PROJECTING CANINE MUZZLE + PROJECTING HINGED LOWER JAW (NO bulldog puffiness!)
    snout_st = [
        # (y, z_c, rx, rz_top, rz_bot)
        (-16.0, 74.5, 18.0, 14.5, 12.2),
        (-28.0, 69.5, 15.2, 11.2, 10.0),
        (-39.0, 64.5, 12.6,  8.8,  8.0),
        (-46.8, 61.5, 10.0,  6.8,  5.8),
        (-50.5, 60.2,  6.4,  4.4,  3.8),  # Sharp proud canine nose leather tip!
    ]
    sn_rings = []
    for (y, zc, rx, rzt, rzb) in snout_st:
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th)
            x = rx * ct
            if st >= 0:
                z = zc + rzt * (st ** 0.80) * (1.0 - 0.14 * (ct**2))
            else:
                z = zc - rzb * (abs(st) ** 0.90)
            pts.append((x, y, z))
        sn_rings.append(np.asarray(pts))
    bm_sn = bmesh.new()
    loft_quad_rings_bmesh(bm_sn, sn_rings, cap_start=True, cap_end=True, crease_indices=[4, 6, 8], crease_val=0.48)
    sn_o = create_mesh_obj("WolfMuzzle", bm_sn)
    apply_subsurf(sn_o, 2)
    objs.append(sn_o)

    # Seamless brow-to-forehead bridge block so V-brow blends organically into forehead (ZERO horizontal gap!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(0.0, -21.0, 94.0))
    fb = bpy.context.active_object; fb.scale = (23.0, 14.0, 13.5); objs.append(fb)

    # Projecting articulated snarling lower canine jaw (`Z=22..36`, projecting cleanly forward to `Y=-37`!)
    objs.append(make_spline_tube_obj(
        "LowerWolfJaw",
        [(0.0, -10.0, 34.0), (0.0, -24.0, 26.5), (0.0, -35.0, 24.5), (0.0, -39.5, 28.0)],
        [14.2, 11.8, 9.4, 5.2], n_rings=16, k_circ=16, sy_scale=0.68, subsurf_lvl=2,
    ))
    # Pointed chin beard fur tuft beneath lower jaw (`Z=0..25`)!
    objs.append(make_sculpted_tuft(
        "ChinBeard", [(0.0, -22.0, 24.0), (0.0, -20.0, 11.5), (0.0, -12.0, 0.0)],
        [12.2, 8.6, 1.2], [8.5, 6.2, 1.0], keel_dir=(0, -1, 0), n_rings=12, strand_grooves=2, groove_depth=0.22,
    ))

    # C. Tall Upright Cupped Wolf Ears + Knitted V-Brow Armor + Sculpted Eyelids + Sleek Snarling Flews + FULL 360° MANE!
    for sx in (+1.0, -1.0):
        # 1. Tall sharp upright pointed wolf ear rising proudly above collar (`Z=100 -> 145`)!
        objs.append(make_sculpted_tuft(
            f"Ear_{sx}",
            [(sx*21.0, 1.0, 102.0), (sx*31.5, -3.5, 123.5), (sx*41.5, -5.5, 145.0)],
            [14.8, 10.5, 1.2], [9.5, 6.2, 1.0], keel_dir=(sx*0.22, -0.96, 0.08),
            n_rings=14, strand_grooves=0, subsurf_lvl=2, crease_val=0.72,
        ))
        # 2. Fierce knitted V-brow integrated smoothly into upper brow ridge!
        objs.append(make_sculpted_tuft(
            f"VBrow_{sx}",
            [(sx*3.0, -30.5, 81.0), (sx*14.5, -33.2, 90.0), (sx*26.5, -24.5, 93.8), (sx*34.5, -12.0, 87.0)],
            [5.4, 7.2, 6.4, 3.8], [5.8, 7.6, 6.0, 3.4], keel_dir=(0.0, -0.88, 0.46),
            n_rings=14, strand_grooves=1, groove_depth=0.14, subsurf_lvl=2,
        ))
        # 3. Sculpted lower eyelid fold & convex gleaming predator eyeball tucked snugly under V-brow!
        objs.append(make_sculpted_tuft(
            f"WolfLowLid_{sx}",
            [(sx*9.0, -30.8, 76.5), (sx*17.2, -28.2, 77.2), (sx*24.0, -22.2, 81.8)],
            [3.0, 3.6, 2.8], [2.8, 3.2, 2.4], keel_dir=(sx*0.30, -0.92, -0.22),
            n_rings=10, strand_grooves=0, subsurf_lvl=2,
        ))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(sx*16.0, -26.8, 81.8))
        we = bpy.context.active_object; we.scale = (5.0, 4.0, 2.9); we.rotation_euler = (0.0, math.radians(sx*24.0), math.radians(sx*-20.0))
        objs.append(we)

        # 4. Sleeker muscular snarling upper lip flews flanking the open fangs (less puffy!)
        objs.append(make_sculpted_tuft(
            f"SnarlLip_{sx}",
            [(sx*6.0, -45.5, 56.5), (sx*12.5, -38.5, 53.8), (sx*18.5, -24.5, 48.5)],
            [4.5, 5.2, 4.4], [4.5, 5.0, 4.0], keel_dir=(sx*0.45, -0.88, 0.10),
            n_rings=12, strand_grooves=0, subsurf_lvl=2,
        ))
        objs.append(make_spline_tube_obj(
            f"CheekMuscle_{sx}",
            [(sx*20.0, -14.0, 54.0), (sx*15.5, -20.0, 38.0), (sx*11.5, -28.0, 27.0)],
            [6.2, 5.4, 4.5], n_rings=10, k_circ=12, subsurf_lvl=1,
        ))

        # 5. FOUR BOLD FANNING CHEEK-RUFF TUFTS + FOREHEAD CROWN + FULL 3D REAR OCCIPITAL MANE (fixes 76° side clay!)
        ruff_locks = [
            ([(sx*24, -10, 93), (sx*42, -6, 94), (sx*55, 0, 90)], [11.2, 8.6, 1.3], [8.0, 6.0, 1.1]),
            ([(sx*26, -12, 80), (sx*46, -8, 76), (sx*58, -1, 68)], [12.2, 9.4, 1.4], [8.6, 6.6, 1.2]),
            ([(sx*24, -11, 66), (sx*42, -7, 57), (sx*51, 0, 46)], [11.4, 8.6, 1.3], [8.2, 6.0, 1.1]),
            ([(sx*18, -10, 48), (sx*31, -6, 35), (sx*35, 1, 22)], [ 9.6, 7.2, 1.2], [7.0, 5.2, 1.0]),
            ([(sx*20, -16, 72), (sx*34, -14, 63), (sx*40, -8, 52)], [8.6, 6.4, 1.2], [6.0, 4.6, 1.0]),
            # Swept forehead crown fur locks
            ([(sx*7, -24, 95), (sx*15, -21, 109), (sx*21, -14, 124)], [8.8, 6.8, 1.6], [6.0, 4.6, 1.3]),
            ([(sx*16, -18, 94), (sx*25, -14, 108), (sx*31, -8, 118)], [8.2, 6.4, 1.5], [5.6, 4.4, 1.2]),
            # FULL 3D SIDE & REAR MANE LOCKS sweeping down the back of the wolf bust (kills egg-back in 76° profile!)
            ([(sx*24,  6, 106), (sx*38, 14, 86), (sx*36, 18, 62)], [11.0, 9.0, 2.0], [8.2, 6.6, 1.6]),
            ([(sx*20, 12,  82), (sx*30, 22, 58), (sx*22, 22, 32)], [11.2, 9.0, 2.0], [8.4, 6.6, 1.6]),
            ([(sx*10, 16, 114), (sx*14, 26, 86), (sx*10, 24, 54)], [11.5, 9.5, 2.2], [8.5, 6.8, 1.8]),
        ]
        for ci, (pts, ws, hs) in enumerate(ruff_locks):
            kd = (sx*0.24, -0.96, 0.10) if ci < 7 else (sx*0.45, 0.85, 0.15)
            objs.append(make_sculpted_tuft(
                f"WolfRuff_{sx}_{ci}", pts, ws, hs, keel_dir=kd,
                n_rings=14, strand_grooves=2, groove_depth=0.22, subsurf_lvl=2, crease_val=0.66,
            ))

    # Central forehead + rear dorsal mane crest locks!
    objs.append(make_sculpted_tuft(
        "CenterForeheadLock", [(0.0, -25.5, 94.0), (0.0, -21.0, 111.0), (0.0, -12.0, 128.0)],
        [9.4, 7.6, 2.2], [6.4, 5.0, 1.5], keel_dir=(0, -1, 0), n_rings=12, strand_grooves=2, groove_depth=0.20,
    ))
    objs.append(make_sculpted_tuft(
        "RearCenterMane", [(0.0, 16.0, 124.0), (0.0, 28.0, 92.0), (0.0, 25.0, 52.0), (0.0, 14.0, 20.0)],
        [12.5, 13.5, 10.5, 2.4], [9.0, 10.0, 7.8, 1.8], keel_dir=(0, 1, 0), n_rings=16, strand_grooves=2, groove_depth=0.24,
    ))

    # D. Clean Local Anatomical Carving ONLY (NO global box-mask fur striping!)
    def micro_sculpt_wolf_r1(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        absX = np.abs(X)
        disp = np.zeros(len(V), dtype=np.float64)

        # 1. Clean cupped inner ear pinna recesses!
        for sx in (+1.0, -1.0):
            # Follow ear axis from (24, -4, 106) -> (37, -7, 134)
            t_e = np.clip((Z - 104.0) / 34.0, 0.0, 1.0)
            cx_e = sx * (23.0 + 15.0 * t_e)
            cy_e = -3.8 - 2.5 * t_e
            d_ear = np.sqrt(((X - cx_e)/(6.2 - 3.2*t_e))**2 + ((Y - cy_e)/5.2)**2)
            m_e = (Z > 103.0) & (Z < 139.0) & (Y < -1.0)
            disp[m_e] -= 4.8 * np.exp(-((d_ear[m_e] / 0.85)**2.4)) * (np.maximum(0.0, np.sin(math.pi * t_e[m_e]))**0.7)

        # 2. Deep fierce vertical frown furrow right between knitted V-brows!
        d_frown = np.sqrt((absX / 2.6)**2 + ((Z - 87.5) / 7.5)**2)
        disp -= np.where(Y < -20.0, 3.4 * np.exp(-((d_frown / 0.90)**2.2)), 0.0)

        # 3. Deep dark orbital shadow crease framing the convex eyeball!
        ang_e = math.radians(24.0)
        ex = absX - 16.2; ez = Z - 82.0
        eu = ex * math.cos(ang_e) + ez * math.sin(ang_e)
        ev = -ex * math.sin(ang_e) + ez * math.cos(ang_e)
        d_eye = np.sqrt((eu / 6.2)**2 + (ev / 3.0)**2 + ((Y + 28.5)/5.5)**2)
        # Carve recessed orbital ring around eye while keeping eyeball center smoothly convex!
        disp -= np.where(Y < -18.0, 2.6 * np.exp(-(((d_eye - 0.88)/0.34)**2)), 0.0)

        # 4. Bold sculpted canine nose leather pad (rhinarium) + crisp philtrum cleft + twin nostrils!
        d_nose = np.sqrt((absX / 9.2)**2 + ((Y + 46.8)/5.5)**2 + ((Z - 60.5)/5.6)**2)
        disp += 2.6 * np.exp(-((d_nose / 0.92)**2.6))
        disp -= np.where(Y < -36.0, 2.4 * np.exp(-((absX/1.5)**2 + ((Z - 54.0)/3.8)**2)), 0.0)
        d_nost = np.sqrt(((absX - 4.8)/2.4)**2 + ((Y + 49.5)/3.8)**2 + ((Z - 60.0)/2.1)**2)
        disp -= 3.6 * np.exp(-((d_nost / 0.85)**2.4))

        # 5. Deep carved open roaring mouth cavity (`Z=28..52`, between projecting upper snout & lower jaw!)
        d_m = np.sqrt((absX / 12.2)**2 + ((Y + 32.0)/16.5)**2 + ((Z - 40.5)/12.0)**2)
        disp -= np.where(Y < -10.0, 12.0 * np.exp(-((d_m / 0.88)**3.0)), 0.0)

        # 6. Subtle fierce diagonal snarling muzzle-bridge wrinkles (smooth Gaussian envelope, ZERO cliff!)
        env_w = np.exp(-((absX / 11.5)**2.4 + (np.abs(Z - 72.5)/8.5)**2.4)) * np.clip((-Y - 26.0)/8.0, 0.0, 1.0)
        disp += 1.05 * env_w * np.sin((Z - 64.0) * 1.10 - absX * 0.25)

        set_verts(obj, V + N * disp[:, None])

    pom = voxel_weld_and_decimate(objs, voxel_mm=0.52, smooth_iters=2, target_tris=88000, post_sculpt_fn=micro_sculpt_wolf_r1)
    export_stl(pom, out_pommel_stl)

    # ---- ALSO BUILD REGAL SHARP VIKING SIDE-PROFILE WOLF CHEEK RELIEF MEDALLION (facing +X on +Y hammer face!) ----
    clear_scene()
    m_objs = []
    # Sleek, fierce, angular forged Viking wolf bas-relief (ZERO droopy bear-snout puffiness!)
    med_skull = [
        # (x, z_c, rz_top, rz_bot, y_relief)
        (40.0, 553.0, 15.0, 14.5, 47.2),
        (52.0, 555.2, 13.0, 11.0, 48.2),
        (61.5, 554.0,  8.8,  7.0, 48.4),  # Crisp canine forehead stop!
        (71.0, 553.2,  6.4,  5.2, 48.0),  # Sleek straight lupine nasal bridge!
        (78.2, 553.6,  5.2,  4.4, 47.4),  # Sharp slightly upturned wolf nose tip!
        (80.2, 552.8,  2.6,  2.4, 46.2),
    ]
    m_rings = []
    ths_m = np.linspace(0, 2*math.pi, 20, endpoint=False)
    for (x, zc, rzt, rzb, yrel) in med_skull:
        pts = []
        ymid = 40.5
        ry = yrel - ymid
        for th in ths_m:
            ct, st = math.cos(th), math.sin(th)
            z = zc + (rzt * st if st >= 0 else rzb * st)
            y = ymid + (ry * (ct**0.82) if ct >= 0 else -4.0 * abs(ct))
            pts.append((x, y, z))
        m_rings.append(np.asarray(pts))
    bm_m = bmesh.new()
    loft_quad_rings_bmesh(bm_m, m_rings, cap_start=True, cap_end=True)
    m_sk = create_mesh_obj("MedSkull", bm_m); apply_subsurf(m_sk, 2); m_objs.append(m_sk)

    # Crisp angular snarling lower jaw + brow + twin sharp ears + 5 sleek fanned Norse mane curls!
    m_objs.append(make_spline_tube_obj(
        "MedLowerJaw", [(48.0, 45.6, 543.0), (60.0, 46.5, 538.8), (72.5, 46.6, 538.2), (76.2, 46.0, 540.5)],
        [6.4, 4.6, 3.4, 1.9], n_rings=14, k_circ=14, sy_scale=0.64, subsurf_lvl=2,
    ))
    m_objs.append(make_sculpted_tuft("MedBrow", [(65.5, 48.6, 558.8), (57.5, 50.2, 562.5), (49.0, 49.0, 560.5)], [3.2, 4.0, 2.8], [2.8, 3.4, 2.4], keel_dir=(0,1,0), strand_grooves=0))
    m_objs.append(make_sculpted_tuft("MedLipCurl", [(75.0, 48.0, 551.2), (66.5, 49.0, 550.2), (58.0, 48.4, 547.8)], [2.8, 3.4, 2.8], [2.4, 2.8, 2.4], keel_dir=(0,1,0), strand_grooves=0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=1.0, location=(58.8, 47.8, 557.6))
    me_o = bpy.context.active_object; me_o.scale = (3.0, 1.8, 1.6); m_objs.append(me_o)
    m_objs.append(make_spline_tube_obj("MedFangUp", [(72.2, 46.8, 549.5), (72.8, 47.0, 545.8), (71.4, 46.8, 542.6)], [1.7, 1.1, 0.3], n_rings=8, k_circ=10, subsurf_lvl=1))
    m_objs.append(make_spline_tube_obj("MedFangDn", [(69.6, 46.6, 540.0), (70.4, 46.8, 543.2), (69.2, 46.6, 545.8)], [1.5, 1.0, 0.3], n_rings=8, k_circ=10, subsurf_lvl=1))
    m_objs.append(make_sculpted_tuft("MedEarFront", [(50.5, 46.4, 563.5), (44.0, 47.6, 574.5), (38.5, 46.8, 584.0)], [6.0, 4.2, 0.9], [4.0, 2.8, 0.7], keel_dir=(0,1,0), strand_grooves=0))
    m_objs.append(make_sculpted_tuft("MedEarBack",  [(56.5, 45.2, 563.0), (51.5, 46.0, 573.8), (47.0, 45.4, 582.0)], [5.0, 3.4, 0.8], [3.4, 2.3, 0.6], keel_dir=(0,1,0), strand_grooves=0))
    for mi, (pts, ws) in enumerate([
        ([(47, 46.2, 564), (36, 47.0, 568), (25, 44.8, 564)], [6.4, 4.6, 1.0]),
        ([(47, 46.8, 556), (34, 47.6, 557), (22, 44.8, 551)], [7.0, 5.2, 1.0]),
        ([(47, 46.8, 547), (34, 47.4, 545), (24, 44.6, 537)], [6.8, 5.0, 1.0]),
        ([(48, 46.4, 539), (38, 46.8, 533), (30, 44.4, 526)], [6.2, 4.4, 0.9]),
        ([(53, 45.8, 535), (46, 46.0, 528), (40, 44.4, 523)], [5.2, 3.8, 0.8]),
    ]):
        m_objs.append(make_sculpted_tuft(f"MedMane_{mi}", pts, ws, [w*0.52 for w in ws], keel_dir=(0,1,0), n_rings=12, strand_grooves=1, groove_depth=0.22))

    def micro_sculpt_med_r1(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        disp = np.zeros(len(V), dtype=np.float64)
        d_eye = np.sqrt(((X - 58.8)/4.0)**2 + ((Z - 557.6)/2.2)**2)
        disp -= np.where(Y > 45.5, 2.0 * np.exp(-(((d_eye - 0.85)/0.34)**2)), 0.0)
        d_nos = np.sqrt(((X - 77.2)/2.0)**2 + ((Z - 554.4)/1.6)**2)
        disp -= np.where(Y > 45.5, 2.2 * np.exp(-((d_nos/0.85)**2.2)), 0.0)
        d_m = np.sqrt(((X - 64.5)/9.0)**2 + ((Z - 544.8)/3.8)**2)
        disp -= np.where((Y > 45.0) & (X > 54.0) & (X < 74.0), 3.8 * np.exp(-((d_m/0.86)**2.4)), 0.0)
        d_e = np.sqrt(((X - 44.5)/2.8)**2 + ((Z - 573.0)/6.0)**2)
        disp -= np.where(Y > 45.0, 2.2 * np.exp(-((d_e/0.85)**2.2)), 0.0)
        set_verts(obj, V + N * disp[:, None])

    med = voxel_weld_and_decimate(m_objs, voxel_mm=0.46, smooth_iters=2, target_tris=34000, post_sculpt_fn=micro_sculpt_med_r1)
    export_stl(med, out_medallion_stl)


# ==============================================================================
# 3. V5 R1 MUSEUM OSTEOLOGY STAG SKULL (`Z=151..295`) & LYRE ANTLERS (`Z=278..546`)
#    Smooth egg-domed cranium, unbroken sculpted postorbital rings, sweeping
#    occipital profile, serrated sagittal/nasofrontal sutures, supraorbital
#    foramina grooves, cavernous nasal chamber w/ thin septum, open teardrop
#    premaxilla slits, AND wide majestic fluted antlers w/ crisp pearled burrs!
# ==============================================================================
def build_stag_skull_and_antlers_v5(out_skull_stl, out_antlers_stl):
    clear_scene()
    objs = []

    # A. True Cervid Osteological Braincase + Angled Brow + Slender Tapered Rostrum!
    # Sweeping occipital cranium dome curving smoothly back (+Y up to +41mm) for museum 78° side profile!
    skull_st = [
        # (z, half_w_x, y_front(-Y), y_back(+Y), brow_flare)
        (294.0, 14.0,   4.0, 28.0, 0.00),  # Smoothly rounded top parietal/occipital crown dome!
        (282.0, 29.5, -14.0, 39.5, 0.04),  # Egg-domed cranium between pedicles (ZERO boxy corners!)
        (266.0, 38.5, -24.0, 41.5, 0.14),  # Forehead vault & occipital bulge
        (248.0, 45.0, -27.5, 34.0, 0.28),  # Projecting razor supraorbital brow eaves!
        (232.0, 44.0, -27.0, 25.0, 0.24),  # Mid eye orbit
        (215.0, 40.5, -26.5, 17.5, 0.14),  # Flared sculpted cheekbone arch under eye!
        (198.0, 29.0, -26.0, 11.0, 0.04),  # Tapered maxilla & lacrimal tear recess
        (182.0, 20.5, -24.5,  5.5, 0.00),  # Slender concave-dished nasal bone roof
        (166.0, 14.5, -21.5,  1.5, 0.00),  # Delicate premaxilla rostrum
        (152.5, 10.2, -18.5, -1.5, 0.00),  # Delicate forked tip
    ]
    K = 28
    ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (z, rx, yf, yb, bf) in skull_st:
        pts = []
        ymid = 0.5 * (yf + yb)
        ry = 0.5 * (yb - yf)
        for th in ths:
            ct, st = math.cos(th), math.sin(th)
            x = rx * ct
            if st < 0:
                flare = 1.0 + bf * math.exp(-(((abs(ct) - 0.85) / 0.18)**2))
                x *= flare
                y = ymid - ry * (abs(st)**0.86)
                if abs(ct) < 0.40 and z < 268.0:
                    y += 1.4 * (1.0 - (abs(ct)/0.40)**2)
            else:
                y = ymid + ry * (st**0.94)
            pts.append((x, y, z))
        rings.append(np.asarray(pts))
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[17, 21, 25], crease_val=0.45)
    sk_base = create_mesh_obj("SkullBase", bm)
    apply_subsurf(sk_base, 2)
    objs.append(sk_base)

    # B. Smooth Pedicles + INTEGRATED FLUSH POSTORBITAL BONE RIM (ZERO pasted-on goggle tubes!!) + TWIN NASAL TIPS!
    for sx in (+1.0, -1.0):
        objs.append(make_spline_tube_obj(
            f"Pedicle_{sx}", [(sx*21.0, 4.0, 266.0), (sx*34.0, 3.0, 286.0)], [16.0, 14.5], n_rings=10, k_circ=16, subsurf_lvl=2,
        ))
        # Flush anatomical zygomatic & lateral postorbital reinforcement tucked cleanly INSIDE the bone profile (ZERO goggle bulge!)
        objs.append(make_spline_tube_obj(
            f"PostOrbBar_{sx}",
            [(sx*36.0, -14.0, 248.0), (sx*48.0, -5.0, 228.5), (sx*45.0, 0.0, 208.0), (sx*28.0, -12.0, 192.0)],
            [7.4, 7.6, 6.8, 5.4], n_rings=14, k_circ=14, sy_scale=0.82, subsurf_lvl=2,
        ))
        # Upper maxillary alveolar molar cheek-ridge curving back along lower jaw base
        objs.append(make_spline_tube_obj(
            f"MaxillaRidge_{sx}",
            [(sx*16.0, -14.0, 184.0), (sx*22.5, -2.0, 198.0), (sx*24.0, 12.0, 212.0)],
            [5.8, 6.8, 6.2], n_rings=10, k_circ=12, subsurf_lvl=2,
        ))
        # Slender curved premaxillary rostrum prongs forming crisp open teardrop slits (`Z=151..184`)
        objs.append(make_spline_tube_obj(
            f"Premax_{sx}",
            [(sx*13.2, -15.5, 185.0), (sx*12.5, -17.0, 165.0), (sx*7.8, -16.0, 152.5), (sx*2.4, -15.2, 156.5)],
            [5.0, 4.2, 3.6, 2.8], n_rings=14, k_circ=12, subsurf_lvl=2,
        ))
    # Wafer-thin central nasal septum bone wall + twin crisp pointed nasal bone tips overhanging piriform opening!
    objs.append(make_sculpted_tuft("NasalSeptum", [(0,-15.5,204),(0,-15.0,178),(0,-14.2,155)], [2.4, 1.9, 1.5], [7.2, 6.0, 4.2], keel_dir=(0,-1,0), n_rings=10, strand_grooves=0))
    for sx in (+1.0, -1.0):
        objs.append(make_sculpted_tuft(f"NasalTip_{sx}", [(sx*4.8, -24.2, 212.0), (sx*3.6, -24.4, 194.0), (sx*2.2, -23.0, 183.0)], [4.5, 3.4, 1.0], [3.6, 2.8, 0.9], keel_dir=(0,-1,0), n_rings=10, strand_grooves=0))

    # C. Exact Boolean Osteology Carving (leaves seamless integrated 5.5mm bone orbit rim intact!)
    def carve_skull_osteology_r1(obj):
        cutters = []
        for sx in (+1.0, -1.0):
            # Deep dark lateral eye orbit carved directly through integrated cranium/postorbital arch!
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0, location=(sx*34.5, -12.5, 229.0))
            eo = bpy.context.active_object; eo.scale = (16.5, 17.5, 16.5); eo.rotation_euler = (math.radians(8), math.radians(sx*-12), math.radians(sx*16))
            cutters.append(eo)
            # Temporal fossa hollow behind zygomatic arch
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(sx*35.0, 15.0, 236.0))
            tf = bpy.context.active_object; tf.scale = (15.5, 15.5, 19.5)
            cutters.append(tf)
            # Deep carved lacrimal tear fossa right ahead of eye!
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(sx*20.5, -23.5, 204.5))
            lf = bpy.context.active_object; lf.scale = (8.4, 9.2, 13.0); lf.rotation_euler = (0, math.radians(sx*12), math.radians(sx*18))
            cutters.append(lf)
            # Sub-zygomatic lower cheek dish
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(sx*31.5, -2.5, 183.0))
            sc_c = bpy.context.active_object; sc_c.scale = (15.5, 16.5, 16.5)
            cutters.append(sc_c)
            # TRUE THROUGH-CUT twin tall open teardrop premaxilla slits (`Z=155..181`)!
            bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=4.3, depth=52.0, location=(sx*6.2, -10.0, 166.5))
            sl1 = bpy.context.active_object; sl1.scale = (0.96, 1.0, 2.65); sl1.rotation_euler = (math.radians(90), 0, 0)
            cutters.append(sl1)
            # Twin crisp supraorbital foramina pinhole pits on forehead!
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(sx*13.8, -26.8, 250.5))
            fm = bpy.context.active_object; fm.scale = (2.2, 6.8, 3.2)
            cutters.append(fm)

        # Deep cavernous piriform nasal chamber (`Z=172..212`)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=12.2, radius2=2.4, depth=44.0, location=(0.0, -25.8, 191.5))
        nc = bpy.context.active_object; nc.scale = (1.02, 0.85, 1.0); nc.rotation_euler = (math.radians(-12), 0, 0)
        cutters.append(nc)

        bpy.context.view_layer.objects.active = obj
        for ci, c in enumerate(cutters):
            bmod = obj.modifiers.new(f"Carve_{ci}", "BOOLEAN")
            bmod.operation = "DIFFERENCE"; bmod.solver = "EXACT"; bmod.object = c
            try:
                bpy.ops.object.modifier_apply(modifier=bmod.name)
            except Exception:
                obj.modifiers.remove(bmod)
            bpy.data.objects.remove(c, do_unlink=True)

        rem = obj.modifiers.new("BoneRemesh", "REMESH")
        rem.mode = "VOXEL"; rem.voxel_size = 0.54; rem.use_smooth_shade = False
        bpy.ops.object.modifier_apply(modifier=rem.name)
        sm = obj.modifiers.new("BoneFair", "CORRECTIVE_SMOOTH")
        sm.factor = 0.44; sm.iterations = 3; sm.smooth_type = "LENGTH_WEIGHTED"
        bpy.ops.object.modifier_apply(modifier=sm.name)

        # HIGH-DENSITY MULTIRES BONE CRAFT: Serrated cranial sutures + supraorbital grooves + aged bone grain!
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        absX = np.abs(X)
        disp = np.zeros(len(V), dtype=np.float64)
        # 1. Zigzag serrated sagittal suture (`Z=226..288`)
        zig_x = 1.8 * np.sin((Z - 226.0) * 1.05) + 0.5 * np.sin((Z - 226.0) * 2.4)
        d_sut = np.abs(X - zig_x)
        m_sut = (Z > 224.0) & (Z < 288.0) & (Y < -6.0) & (d_sut < 2.2)
        disp[m_sut] -= 1.30 * np.exp(-((d_sut[m_sut] / 0.62)**2))
        # 2. Serrated branching nasofrontal V-suture (`Z=210..228`)
        d_nf = np.abs(Z - (226.5 - 0.88 * absX + 1.2 * np.sin(0.85 * X)))
        m_nf = (absX < 18.0) & (Y < -14.0) & (d_nf < 2.0)
        disp[m_nf] -= 0.95 * np.exp(-((d_nf[m_nf] / 0.58)**2))
        # 3. Subtle paired vertical supraorbital vascular grooves leading down from foramina!
        d_sog = np.abs(absX - (13.8 - 0.14 * (250.5 - Z)))
        m_sog = (Z > 222.0) & (Z < 268.0) & (Y < -16.0) & (d_sog < 2.6)
        disp[m_sog] -= 0.80 * np.exp(-((d_sog[m_sog] / 0.95)**2)) * np.sin(math.pi * (Z[m_sog] - 222.0) / 46.0)
        # 4. Delicate fine organic bone micro-porosity (gentle — never lumpy!)
        bone_n = (0.26 * np.sin(0.68*X + 0.34*Z) * np.cos(0.62*Z - 0.29*Y)
                  + 0.16 * np.sin(1.55*X - 1.20*Y) * np.cos(1.45*Z))
        disp += bone_n * np.clip((Z - 170.0)/35.0, 0.22, 1.0)
        set_verts(obj, V + N * disp[:, None])

    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    sk_obj = bpy.context.view_layer.objects.active
    rem0 = sk_obj.modifiers.new("PreRem", "REMESH"); rem0.mode = "VOXEL"; rem0.voxel_size = 0.68
    bpy.ops.object.modifier_apply(modifier=rem0.name)
    carve_skull_osteology_r1(sk_obj)
    tri = sk_obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(sk_obj.data.polygons) > 88000:
        dec = sk_obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 88000.0 / len(sk_obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(sk_obj, out_skull_stl)

    # ---- D. WIDE MAJESTIC LYRE ANTLERS (matching O3 concept exact spread & natural 3D S-sweep!) ----
    clear_scene()
    a_objs = []
    for mir in (+1.0, -1.0):
        # Subtle living organic asymmetry (never rigid CAD mirror, still majestic balanced lyre!)
        dz_a = 0.0 if mir > 0 else 5.0
        dx_a = 0.0 if mir > 0 else -2.5
        def _p(x, y, z):
            f = max(0.0, (z - 330.0) / 210.0)
            return (mir * (x + dx_a * f), y, z + dz_a * f)
        # Sweeping natural lyre beam with graceful forward-back 3D S-curve & deep longitudinal bone furrows!
        main = [
            _p(31, 4, 278), _p(58, 7, 314), _p(92, 10, 344), _p(126, 8, 384),
            _p(134, 2, 428), _p(118, -5, 470), _p(96, -10, 510), _p(74, -12, 544),
        ]
        a_objs.append(make_spline_tube_obj(f"Main_{mir}", main, [16.8, 15.2, 14.0, 12.6, 11.0, 8.8, 5.4, 1.5], n_rings=38, k_circ=22, flute_n=9, flute_amp=2.35, twist_turns=0.55*mir, subsurf_lvl=2))
        # Forward-outward lower brow tine right above coronet burr!
        a_objs.append(make_spline_tube_obj(f"Brow_{mir}", [_p(54, 6, 312), _p(92, -8, 316), _p(126, -16, 336)], [9.2, 6.2, 1.3], n_rings=18, k_circ=16, flute_n=6, flute_amp=0.85, subsurf_lvl=2))
        # Sweeping wide outer mid-tine (`X -> 178mm`, exact dramatic lyre flare from O3 concept!)
        a_objs.append(make_spline_tube_obj(f"LowOut_{mir}", [_p(116, 9, 368), _p(156, 4, 392), _p(174, -2, 424), _p(178, -6, 456)], [10.0, 7.2, 4.4, 1.4], n_rings=22, k_circ=16, flute_n=6, flute_amp=0.85, subsurf_lvl=2))
        # Upper outer crown fork tine
        a_objs.append(make_spline_tube_obj(f"MidOut_{mir}", [_p(132, 2, 434), _p(154, 8, 468), _p(152, 12, 504), _p(144, 14, 534)], [8.2, 5.8, 3.6, 1.3], n_rings=20, k_circ=16, flute_n=5, flute_amp=0.68, subsurf_lvl=2))
        # Graceful inward-pointing inner crown tine framing the suspended emerald crystal!
        a_objs.append(make_spline_tube_obj(f"HiIn_{mir}", [_p(110, -5, 480), _p(82, -11, 496), _p(56, -12, 514)], [6.4, 4.2, 1.2], n_rings=16, k_circ=14, flute_n=4, flute_amp=0.45, subsurf_lvl=2))
        # Secondary inner fork tine
        a_objs.append(make_spline_tube_obj(f"MidIn_{mir}", [_p(126, 0, 444), _p(106, -8, 466), _p(88, -12, 488)], [6.0, 3.8, 1.2], n_rings=14, k_circ=14, subsurf_lvl=2))

        # CRISP PHYSICAL BEADED BONE CORONET BURR NECKLACE (`16` proud individual bone pearls around collar!)
        tilt = math.radians(30.0 * mir)
        # Backing collar band
        bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=12, major_radius=17.2, minor_radius=3.8, location=(mir*35.5, 4.0, 282.5), rotation=(0.0, tilt, 0.0))
        a_objs.append(bpy.context.active_object)
        for k in range(16):
            ang = 2.0 * math.pi * k / 16.0
            pr = 4.6 + 1.1 * ((k * 5) % 3 == 0)
            lx = 19.8 * math.cos(ang); ly = 18.2 * math.sin(ang)
            wx = mir * 35.5 + lx * math.cos(tilt)
            wy = 4.0 + ly
            wz = 282.5 - lx * math.sin(tilt)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=pr, location=(wx, wy, wz))
            a_objs.append(bpy.context.active_object)

    def micro_sculpt_antlers_r1(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        # Rugged longitudinal vascular striations + rough lower pearling (preserving crisp coronet pearls at Z < 294!)
        ang = np.arctan2(Y, np.abs(X) - 34.0)
        g = (1.12 * np.sin(11.0 * ang + 0.042 * Z) + 0.52 * np.cos(21.0 * ang - 0.028 * Z))
        env = np.clip((490.0 - Z) / 140.0, 0.12, 1.0) * np.clip((Z - 294.0) / 16.0, 0.0, 1.0)
        pearls = 0.62 * np.sin(0.62 * X) * np.cos(0.62 * Z) * np.clip((350.0 - Z)/50.0, 0.0, 1.0) * np.clip((Z - 294.0)/12.0, 0.0, 1.0)
        set_verts(obj, V + N * ((g * env + pearls))[:, None])

    ant = voxel_weld_and_decimate(a_objs, voxel_mm=0.68, smooth_iters=1, target_tris=125000, post_sculpt_fn=micro_sculpt_antlers_r1)
    export_stl(ant, out_antlers_stl)


if __name__ == "__main__" and "--" in sys.argv:
    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    out_dir = Path(cfg["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    which = set(cfg.get("only", ["dragon", "claw", "wolf", "stag"]))
    if "dragon" in which:
        build_dragon_head_v5(str(out_dir / "v5_dragon_head_right.stl"))
    if "claw" in which:
        build_dragon_claw_pommel_v5(str(out_dir / "v5_dragon_claw_pommel.stl"))
    if "wolf" in which:
        build_fenrir_wolf_v5(str(out_dir / "v5_fenrir_wolf_pommel.stl"), str(out_dir / "v5_wolf_cheek_medallion.stl"))
    if "stag" in which:
        build_stag_skull_and_antlers_v5(str(out_dir / "v5_stag_skull.stl"), str(out_dir / "v5_stag_antlers.stl"))
    print("[V5_BLENDER_ANATOMY_R1] COMPLETE")
'''


def run_v5_anatomical_sculpts(out_dir: Path, only: Optional[List[str]] = None) -> Dict[str, Path]:
    from cosplaydad.config import find_blender_exe

    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    script_p = out_dir / "_v5_anatomy_driver.py"
    script_p.write_text(_blender_script_source(), encoding="utf-8")
    payload = {"out_dir": str(out_dir), "only": only or ["dragon", "claw", "wolf", "stag"]}
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(script_p), "--", json.dumps(payload)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V5 Blender Anatomy R1 failed:\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
    print(f"[V5_ANATOMY_R1] Built 6 anatomical Multires sculpts in {time.perf_counter()-t0:.1f}s")
    return {
        "dragon": out_dir / "v5_dragon_head_right.stl",
        "claw_pommel": out_dir / "v5_dragon_claw_pommel.stl",
        "wolf_pommel": out_dir / "v5_fenrir_wolf_pommel.stl",
        "wolf_medallion": out_dir / "v5_wolf_cheek_medallion.stl",
        "stag_skull": out_dir / "v5_stag_skull.stl",
        "stag_antlers": out_dir / "v5_stag_antlers.stl",
    }


if __name__ == "__main__":
    from cosplaydad.config import find_drive_root
    from cosplaydad.cad.mesh_qa import audit_stl_watertight

    out_d = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt" / "03_V5_Anatomical_Multires" / "00_Components"
    only_arg = sys.argv[1:] if len(sys.argv) > 1 else None
    paths = run_v5_anatomical_sculpts(out_d, only=only_arg)
    for k, p in paths.items():
        if p.is_file():
            qa = audit_stl_watertight(p)
            print(f"  [COMP QA] {k}: {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} closed={qa['is_closed_manifold']}")
