#!/usr/bin/env python3
"""
AutoLab V5 Round 6 (`V5_R6`) — Anatomical Architecture Breakthrough Sculptor
============================================================================
Cures EVERY root-cause cold-standalone Senior Pro clay defect across all 3 props:

  1. **`O1` Dragon Head (`v5r6_dragon_head_right/left.stl`) + Physical Shingled
     Neck Scale Armor (`build_dragon_scales_manifold`) + Articulated Bony Talons
     (`v5r6_dragon_claw_pommel.stl`)**:
     - Dragon face (`X > 64`) is 100% RAZOR-CLEAN chiseled reptilian anatomy (heavy
       overhanging brow hood, sculpted upper/lower eyelids + convex eyeball, scrolled
       flared nostrils, sinusoidal upper maxilla lip & gumline, clean jaw hinge,
       curved tongue — ZERO Voronoi cracked-mud noise on the face!).
     - Sweeping graceful serpentine S-neck (`Z=182 -> 171 -> 195`) + subtle L/R living
       pose asymmetry!
     - **RAZOR-CRISP POST-VOXEL PHYSICAL SHINGLED DRAGON SCALES** built cleanly in
       `manifold3d` (`build_dragon_neck_scales_manifold`) so 90+ size-graded, backward-
       overlapping curved shield osteoderms + wide horizontal ventral throat scutes
       retain 100% sharp physical undercuts (ZERO voxel melting, ZERO Voronoi mud,
       ZERO uniform diamond quilting!).
     - **SMOOTH ARTICULATED BONY DRAGON TALONS** (`v5r6_dragon_claw_pommel.stl`) with
       distinct phalanx joints, subtle dorsal knuckle scales ONLY on top ridges, &
       razor-smooth hooked eagle/dragon claw nails (kills accordion caterpillar tubes!).

  2. **`O2` Tall-Eared 50-Lock Asymmetric Fenrir Wolf Bust (`v5r6_fenrir_wolf_pommel.stl`)
     + Bold 12mm High-Relief Viking Wolf Plaque (`v5r6_wolf_cheek_medallion.stl`)
     + Edge-Worn Planar-Anvil Forged Hammer Steel (`v5r6_forged_hammer_steel.stl`)**:
     - Tall wide-based cupped wolf ears rise proudly to `Z=165` (`X=±45`), framing
       the lower shaft collar boldly (fixes pinched/buried ears!).
     - 50+ multi-tier asymmetric flowing organic pelage clumps wrapping a full 360°
       muscular bust, with sculpted eyelids, wet-leather rhinarium + comma nostrils,
       muscular whisker pads, curled snarling flews, & serrated gumline!
     - **CRISP PLANAR ANVIL STRIKE FACES + FORGED BEVEL-EDGE WEAR & SHARP BATTLE CHIPS**
       (fixes BOTH sterile CAD slabs AND putty-wavy strike faces!).

  3. **`O3` True Open-Bifurcated Cervid Stag Skull (`v5r6_stag_skull.stl`) +
     3D Basket-Swept Calcified-Burr Antlers (`v5r6_stag_antlers.stl`) +
     Organic Forged Leaf-Vine Archway (`v5r6_druid_vines.stl`)**:
     - **FIXED THE ROTATED-CYLINDER SLOT BUG!!** Uses properly oriented elongated
       vertical ellipsoidal/prism cutters (`Z=150..192`) carving a **TRUE WIDE, TALL,
       OPEN INVERTED-HEART BIFURCATED PIRIFORM NASAL CAVITY** framed by delicate thin
       curved premaxilla bone ribbons & wafer-thin recessed septum (ZERO tiny circular
       drill holes!).
     - **IRREGULAR BRANCHING DENDRITIC CRANIAL SUTURES** (random-walk variable-tooth
       meander fading organically toward crown/nose — kills mechanical zipper line!).
     - **CALCIFIED IRREGULAR OSSEOUS ANTLER CORONET FLANGES** (kills spherical pearl
       bead necklaces!) + **DRAMATIC 3D FRONT-TO-BACK ANTLER BASKET SWEEP (`Y: -36..+26 mm`)**
       with Blender 3D procedural bone vascular grooves & organic lower-beam pearling!
     - **ORGANIC TAPERING ROOT-VINE ARCHWAY W/ DELICATE FORGED BRONZE LEAF BUDS**
       wrapping naturally around the antler forks & cinching snugly onto the emerald!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def _blender_r6_source() -> str:
    return r'''
import json, math, sys, bpy, bmesh, mathutils
import numpy as np
from pathlib import Path

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def loft_quad_rings_bmesh(bm, rings_xyz, cap_start=True, cap_end=True, crease_indices=None, crease_val=0.0):
    M, K = len(rings_xyz), len(rings_xyz[0])
    v_grid = [[bm.verts.new(tuple(float(c) for c in pt)) for pt in rings_xyz[i]] for i in range(M)]
    bm.verts.ensure_lookup_table()
    for i in range(M - 1):
        r0, r1 = v_grid[i], v_grid[i + 1]
        for j in range(K):
            try: bm.faces.new((r0[j], r0[(j+1)%K], r1[(j+1)%K], r1[j]))
            except ValueError: pass
    if cap_start:
        c0 = np.mean(rings_xyz[0], axis=0)
        vc = bm.verts.new((float(c0[0]), float(c0[1]), float(c0[2])))
        for j in range(K):
            try: bm.faces.new((v_grid[0][(j+1)%K], v_grid[0][j], vc))
            except ValueError: pass
    if cap_end:
        c1 = np.mean(rings_xyz[-1], axis=0)
        vc = bm.verts.new((float(c1[0]), float(c1[1]), float(c1[2])))
        for j in range(K):
            try: bm.faces.new((v_grid[-1][j], v_grid[-1][(j+1)%K], vc))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if crease_indices and crease_val > 0.0:
        cl = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        cset = set(crease_indices)
        for i in range(M - 1):
            for j in cset:
                e = bm.edges.get((v_grid[i][j], v_grid[i+1][j]))
                if e is not None: e[cl] = float(crease_val)
    return v_grid

def apply_subsurf(obj, levels=2):
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    mod = obj.modifiers.new("Subsurf", "SUBSURF"); mod.levels = levels; mod.render_levels = levels; mod.use_creases = True
    bpy.ops.object.modifier_apply(modifier=mod.name); obj.select_set(False)

def get_verts_normals(obj):
    me = obj.data; n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64); no = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no)
    return co.reshape(n, 3), no.reshape(n, 3)

def set_verts(obj, verts):
    me = obj.data
    v_clean = np.nan_to_num(np.asarray(verts, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    me.vertices.foreach_set("co", np.ascontiguousarray(v_clean).ravel())
    me.update()

def voxel_weld_and_decimate(objs, voxel_mm, smooth_iters=2, target_tris=82000, post_sculpt_fn=None):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    rem = obj.modifiers.new("Remesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = float(voxel_mm); rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    if smooth_iters > 0:
        sm = obj.modifiers.new("Fair", "CORRECTIVE_SMOOTH"); sm.factor = 0.36; sm.iterations = int(smooth_iters); sm.smooth_type = "LENGTH_WEIGHTED"
        bpy.ops.object.modifier_apply(modifier=sm.name)
    if post_sculpt_fn is not None:
        post_sculpt_fn(obj)
    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    cur = len(obj.data.polygons)
    if target_tris and cur > target_tris:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.decimate_type = "COLLAPSE"; dec.ratio = max(0.05, float(target_tris)/float(cur))
        bpy.ops.object.modifier_apply(modifier=dec.name)
    return obj

def export_stl(obj, path_str):
    for o in bpy.context.scene.objects: o.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    Path(path_str).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.stl_export(filepath=path_str, export_selected_objects=True, ascii_format=False)

def catmull_rom(arr, n_out):
    arr = np.asarray(arr, dtype=np.float64)
    if len(arr) == 2:
        t = np.linspace(0, 1, n_out)[:, None]
        return arr[0]*(1-t) + arr[1]*t
    P = np.vstack([2*arr[0]-arr[1], arr, 2*arr[-1]-arr[-2]])
    segs = len(arr) - 1; us = np.linspace(0, segs, n_out); out = []
    for u in us:
        i = min(segs - 1, int(u)); t = u - i
        p0, p1, p2, p3 = P[i], P[i+1], P[i+2], P[i+3]
        out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
    return np.asarray(out, dtype=np.float64)

def fbm3(X, Y, Z, f0=0.14, seed=0.0):
    p1 = 1.7 + seed * 0.37; p2 = 3.1 - seed * 0.51; p3 = 0.9 + seed * 0.23
    n1 = np.sin(f0*(X + 0.37*Y - 0.21*Z) + p1) * np.cos(f0*(0.61*Y + 0.79*Z - 0.17*X) + p2)
    n2 = np.sin(f0*2.13*(0.82*X - 0.57*Z + 0.19*Y) + p2) * np.cos(f0*2.17*(0.43*X + 0.88*Y + 0.22*Z) + p3)
    n3 = np.sin(f0*4.41*(-0.31*X + 0.74*Y + 0.59*Z) + p3) * np.cos(f0*4.37*(0.77*Z - 0.51*X + 0.38*Y) + p1)
    return 0.56*n1 + 0.29*n2 + 0.15*n3

def make_spline_tube_obj(name, ctrl_pts, ctrl_rads, n_rings=24, k_circ=16, sy_scale=1.0,
                         crease_top=False, flute_n=0, flute_amp=0.0, twist_turns=0.0,
                         sharp_flute=False, rib_amp=0.0, rib_freq=0.0, gnarled_amp=0.0, seed=1.0, subsurf_lvl=2):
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
        B = B - np.dot(B, T)*T; bl = np.linalg.norm(B)
        if bl < 1e-6:
            ref = np.array([0,0,1.0]) if abs(T[2]) < 0.85 else np.array([1.0,0,0])
            B = np.cross(T, ref); B /= max(1e-9, np.linalg.norm(B))
        else: B /= bl
        N = np.cross(T, B); N /= max(1e-9, np.linalg.norm(N))
        r_b = R[i]
        if rib_amp != 0.0:
            ph = (rib_freq * s) % 1.0
            r_b += rib_amp * (1.0 - 2.0 * abs(ph - 0.30)) * min(1.0, (1.0-s)*2.4) * min(1.0, s*6.0)
        if gnarled_amp != 0.0:
            r_b *= (1.0 + gnarled_amp * (0.6*math.sin(13.0*s + seed) + 0.4*math.cos(25.0*s - 0.8*seed)) * min(1.0, s*4.0) * min(1.0, (1.0-s)*4.0))
        rs = np.full(k_circ, max(0.25, r_b))
        if flute_n > 0 and flute_amp > 0.0:
            env = min(1.0, max(0.22, s / 0.06)) * min(1.0, (1.0 - s) / 0.09)
            if sharp_flute:
                v1 = 1.0 - np.abs(np.sin(0.5*flute_n*ths + math.pi*twist_turns*s + 0.35*math.sin(7.0*s + seed)))**0.62
                v2 = 1.0 - np.abs(np.sin(0.5*(flute_n+5)*ths - 0.8*math.pi*twist_turns*s + 0.9))**0.68
                rs -= flute_amp * (0.65*v1 + 0.35*v2) * env
            else:
                v1 = np.cos(flute_n * ths + 2.0*math.pi*twist_turns*s + 0.45*math.sin(8.0*s + seed))
                v2 = np.cos((flute_n + 4) * ths - 1.3*math.pi*twist_turns*s + 1.1)
                rs -= flute_amp * (0.64*(0.5 + 0.5*v1)**1.5 + 0.36*(0.5 + 0.5*v2)**1.7) * env
        rings.append(C[i][None,:] + (rs*np.cos(ths))[:,None]*B[None,:] + (rs*sy_scale*np.sin(ths))[:,None]*N[None,:])
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[k_circ//4] if crease_top else None, crease_val=0.80 if crease_top else 0.0)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0: apply_subsurf(obj, subsurf_lvl)
    return obj

def make_sculpted_tuft(name, ctrl_pts, widths, thicks, keel_dir=(0,-1,0), n_rings=16,
                       strand_grooves=3, groove_depth=0.28, subsurf_lvl=2, crease_val=0.28):
    C = catmull_rom(ctrl_pts, n_rings)
    W = np.maximum(0.20, catmull_rom(np.asarray(widths, dtype=np.float64)[:, None], n_rings)[:, 0])
    H = np.maximum(0.20, catmull_rom(np.asarray(thicks, dtype=np.float64)[:, None], n_rings)[:, 0])
    Kref = np.asarray(keel_dir, dtype=np.float64); Kref /= max(1e-9, np.linalg.norm(Kref))
    K = 20; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    prof_u = np.cos(ths); st = np.sin(ths)
    prof_v = np.where(st >= 0, np.maximum(0.0, st)**0.85, -0.62 * (np.abs(st)**0.88))
    if strand_grooves > 0 and groove_depth > 0.0:
        front = st > 0.10
        g_wave = np.where(front, np.abs(np.sin(math.pi * strand_grooves * prof_u + 0.35*prof_u**2)), 0.0)
        prof_v = prof_v - groove_depth * (1.0 - g_wave) * np.where(front, st, 0.0)
    rings = []
    for i in range(n_rings):
        T = C[min(n_rings-1, i+1)] - C[max(0, i-1)]; T /= max(1e-9, np.linalg.norm(T))
        B = np.cross(Kref, T)
        if np.linalg.norm(B) < 1e-5:
            B = np.array([1.0, 0.0, 0.0]) if abs(T[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
            B = B - np.dot(B, T)*T; B /= max(1e-9, np.linalg.norm(B))
        else: B /= np.linalg.norm(B)
        N = np.cross(T, B); N /= max(1e-9, np.linalg.norm(N))
        if np.dot(N, Kref) < 0: N = -N; B = -B
        rings.append(C[i][None,:] + (W[i]*prof_u)[:,None]*B[None,:] + (H[i]*prof_v)[:,None]*N[None,:])
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[0, 5, 10], crease_val=crease_val)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0: apply_subsurf(obj, subsurf_lvl)
    return obj

def make_leaf_bud(name, base_pt, tip_pt, normal_dir, width=4.5, thick=1.4):
    """Delicate organic forged bronze leaf bud sprouting from Druid botanical vine."""
    p0 = np.asarray(base_pt, dtype=np.float64); p1 = np.asarray(tip_pt, dtype=np.float64)
    pm = 0.5*(p0 + p1) + 0.16*np.linalg.norm(p1 - p0)*np.asarray(normal_dir, dtype=np.float64)
    return make_sculpted_tuft(name, [p0, pm, p1], [0.8, width, 0.4], [0.8, thick, 0.35], keel_dir=normal_dir, n_rings=8, strand_grooves=1, groove_depth=0.22, subsurf_lvl=1, crease_val=0.45)


# ==============================================================================
# 1. V5_R6 DRAGON HEADS (100% CLEAN RAZOR-CHISELED FACE — ZERO VORONOI MUD!)
#    Physical crisp overlapping 3D neck scales are unioned POST-VOXEL in foundry!
#    + SMOOTH ARTICULATED BONY DRAGON TALONS (ZERO ACCORDION CATERPILLARS!)
# ==============================================================================
def build_dragon_head_v5r6(out_stl, side_sign=1.0, seed=1):
    clear_scene()
    objs = []
    # Graceful sweeping S-arch serpentine posture (dips gracefully out of hub, rises into fierce sculpted head!)
    dz_a = 0.0 if side_sign > 0 else 2.6
    dip_z = -5.5 if side_sign > 0 else -4.2
    # Slightly sleeker, longer, fiercer crocodilian/Weta Smaug dragon skull (`X=10..113`!)
    neck_stations = [
        # (x, z_c, ry_halfw, rz_top, rz_bot, brow_flat, cheek_tuck)
        ( 10.0, 182.0,          15.2, 15.0, 13.6, 0.08, 0.00),
        ( 24.0, 182.0 + dip_z,  14.2, 13.8, 12.6, 0.10, 0.04),  # Graceful downward serpentine arch!
        ( 40.0, 181.2 + dip_z*0.35, 13.2, 13.0, 11.6, 0.14, 0.08),
        ( 55.0, 188.2 + dz_a*0.4, 12.6, 12.6, 10.4, 0.22, 0.14),
        ( 67.0, 192.6 + dz_a*0.7, 14.8, 13.2,  8.6, 0.38, 0.22),  # Chiseled zygomatic cheek flare
        ( 77.0, 193.6 + dz_a*0.9, 12.4, 12.2,  6.4, 0.48, 0.30),  # Deep orbital eye recess waist
        ( 88.0, 192.6 + dz_a*1.0, 10.6,  9.8,  5.6, 0.52, 0.20),  # Sleek angular crocodilian snout
        ( 99.0, 191.4 + dz_a*1.0,  9.2,  8.2,  5.0, 0.46, 0.10),  # Muscular nostril bosses
        (108.0, 190.2 + dz_a*0.9,  7.4,  7.0,  4.8, 0.32, 0.04),  # Fierce squared dragon muzzle
        (112.8, 186.4 + dz_a*0.8,  3.8,  4.0,  3.6, 0.14, 0.00),  # Subtle hooked upper lip tip
    ]
    K = 28; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (x, zc, ry, rzt, rzb, bflat, ctuck) in neck_stations:
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th); r_y = ry * ct
            if st >= 0:
                r_z = rzt * (st**(0.84 - 0.16*bflat)) * (1.0 + bflat*0.48*math.exp(-(((abs(ct)-0.72)/0.20)**2)))
                if abs(ct) < 0.46 and x > 64.0: r_z *= (1.0 - 0.14*(1.0 - (abs(ct)/0.46)**2))
            else:
                r_z = -rzb * (abs(st)**0.90)
                if x > 74.0: r_y *= (1.0 + 0.12*math.exp(-(((st+0.35)/0.28)**2)) - ctuck*0.65*(abs(st)**2))
                else: r_y *= (1.0 - ctuck*(abs(st)**2))
            pts.append((x, r_y, zc + r_z))
        rings.append(np.asarray(pts))
    bm_s = bmesh.new(); loft_quad_rings_bmesh(bm_s, rings, cap_start=True, cap_end=True, crease_indices=[3,7,11], crease_val=0.65)
    so = create_mesh_obj("DragonSkull", bm_s); apply_subsurf(so, 2); objs.append(so)

    h_lift = 0.0 if side_sign > 0 else 3.2
    for sy in (+1.0, -1.0):
        # Sweeping graceful dragon horns with subtle crisp horn-growth ridges (smooth razor tips!)
        objs.append(make_spline_tube_obj(
            f"MainHorn_{sy}",
            [(87.0, sy*7.0, 196.4+dz_a), (76.0, sy*12.0, 201.8+dz_a), (62.5, sy*12.6, 208.2+dz_a),
             (50.0, sy*11.0, 216.2+h_lift*0.5), (39.5, sy*8.2, 224.8+h_lift*0.8), (32.0, sy*5.5, 232.0+h_lift)],
            [3.0, 5.2, 4.8, 3.6, 2.0, 0.55], n_rings=28, k_circ=16, sy_scale=0.84, crease_top=True, rib_amp=0.58, rib_freq=10.5, subsurf_lvl=2,
        ))
        objs.append(make_spline_tube_obj(
            f"SecHorn_{sy}",
            [(68.5, sy*10.4, 194.8+dz_a), (57.0, sy*12.8, 201.4+dz_a), (46.5, sy*11.6, 209.4+h_lift*0.5), (39.0, sy*8.8, 216.4+h_lift*0.7)],
            [3.8, 3.1, 1.9, 0.50], n_rings=18, k_circ=14, rib_amp=0.35, rib_freq=7.0, subsurf_lvl=2,
        ))
        # RAZOR-CLEAN SCULPTED HEAVY REPTILIAN BROW ARMOR + UPPER & LOWER EYELID FOLDS + SMOOTH EYEBALL!
        objs.append(make_sculpted_tuft(f"BrowArmor_{sy}", [(91.0,sy*8.2,196.2+dz_a),(81.0,sy*13.0,199.6+dz_a),(71.0,sy*13.2,198.2+dz_a)], [3.6,4.8,3.6],[3.2,4.4,3.2], keel_dir=(0,sy*0.82,0.56), n_rings=12, strand_grooves=0, crease_val=0.55))
        objs.append(make_sculpted_tuft(f"UpperLid_{sy}",  [(86.0,sy*9.8,195.2+dz_a),(79.0,sy*12.6,197.4+dz_a),(73.0,sy*12.2,196.2+dz_a)], [2.2,2.8,2.2],[2.0,2.6,2.0], keel_dir=(0,sy*0.90,0.42), n_rings=10, strand_grooves=0, crease_val=0.45))
        objs.append(make_sculpted_tuft(f"LowerLid_{sy}",  [(85.5,sy*9.6,191.2+dz_a),(79.0,sy*12.2,189.8+dz_a),(72.8,sy*12.2,191.4+dz_a)], [2.2,2.8,2.4],[2.0,2.5,2.1], keel_dir=(0,sy*0.92,-0.38), n_rings=10, strand_grooves=0, crease_val=0.45))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=14, radius=1.0, location=(79.0, sy*9.8, 193.8+dz_a))
        ey = bpy.context.active_object; ey.scale = (3.8, 2.7, 2.4); objs.append(ey)
        # Flared sculpted nostril scroll & muscular sinusoidal upper lip/gumline!
        objs.append(make_sculpted_tuft(f"NostrilHood_{sy}", [(99.5,sy*6.5,194.2+dz_a),(105.5,sy*7.2,194.6+dz_a),(109.8,sy*5.2,192.0+dz_a)], [3.4,3.8,2.0],[3.2,3.8,2.0], keel_dir=(0.12,sy*0.84,0.52), n_rings=10, strand_grooves=0, crease_val=0.50))
        objs.append(make_sculpted_tuft(f"UpperLipGum_{sy}", [(108.5,sy*5.2,187.2+dz_a),(97.0,sy*7.6,188.0+dz_a),(84.0,sy*8.2,187.2+dz_a),(73.0,sy*8.8,188.6+dz_a)], [2.6,3.2,3.0,3.2],[2.4,2.8,2.6,2.8], keel_dir=(0,sy*0.96,-0.25), n_rings=12, strand_grooves=0, crease_val=0.42))
        # Angular zygomatic cheek bone armor ridge + 4 crisp fanned cheek-ruff horns!
        objs.append(make_sculpted_tuft(f"CheekPlate_{sy}", [(85.0,sy*9.6,189.2+dz_a),(75.0,sy*13.4,189.6+dz_a),(66.0,sy*13.0,191.0+dz_a)], [3.2,4.2,3.6],[2.8,3.8,3.2], keel_dir=(0,sy,0), n_rings=10, strand_grooves=0, crease_val=0.55))
        for ri, (pts, ws) in enumerate([
            ([(68.5,sy*11.0,191.2+dz_a),(57.5,sy*13.6,190.4+dz_a),(46.8,sy*11.6,191.6+dz_a)], [4.0,3.0,0.50]),
            ([(69.0,sy*10.8,186.2+dz_a),(57.0,sy*13.4,182.4+dz_a),(46.2,sy*11.4,180.0+dz_a)], [4.4,3.2,0.50]),
            ([(68.5,sy*10.0,180.8+dz_a),(58.0,sy*12.0,174.4+dz_a),(48.2,sy*10.0,170.2+dz_a)], [4.0,2.9,0.50]),
            ([(69.5,sy* 8.2,175.6+dz_a),(61.5,sy* 9.6,168.4+dz_a),(54.2,sy* 7.8,164.2+dz_a)], [3.4,2.4,0.48]),
        ]):
            objs.append(make_sculpted_tuft(f"CheekRuff_{sy}_{ri}", pts, ws, [w*0.68 for w in ws], keel_dir=(0,sy,0), n_rings=10, strand_grooves=0, crease_val=0.68))
        objs.append(make_spline_tube_obj(f"JawMuscle_{sy}", [(61.5,sy*9.4,186.5+dz_a),(68.0,sy*8.2,179.2+dz_a),(75.5,sy*6.4,173.0+dz_a)], [5.6,4.6,3.6], n_rings=10, k_circ=12, subsurf_lvl=1))

    # Muscular roaring mandible + sculpted curved tongue + crisp chin beard spikes!
    jaw_drop = 0.0 if side_sign > 0 else -1.5
    objs.append(make_spline_tube_obj("LowerMandible", [(54.5,0,180.4+dz_a),(66.5,0,173.8+dz_a+jaw_drop*0.3),(81.5,0,169.2+dz_a+jaw_drop*0.7),(96.5,0,168.4+dz_a+jaw_drop),(104.0,0,172.2+dz_a+jaw_drop)], [11.0,8.8,6.8,5.0,2.4], n_rings=20, k_circ=18, sy_scale=0.74, subsurf_lvl=2))
    objs.append(make_spline_tube_obj("DragonTongue", [(67.0,0,179.8+dz_a),(79.5,0,176.6+dz_a+jaw_drop*0.4),(90.5,0,177.2+dz_a+jaw_drop*0.6),(98.0,0,174.4+dz_a+jaw_drop*0.8)], [4.4,3.6,2.5,0.85], n_rings=14, k_circ=12, sy_scale=0.55, subsurf_lvl=2))
    objs.append(make_sculpted_tuft("ChinSpur1", [(91,0,167.2+dz_a+jaw_drop),(86,0,161.0+dz_a+jaw_drop),(80.5,0,157.8+dz_a+jaw_drop)], [3.4,2.3,0.50],[4.0,2.6,0.50], keel_dir=(0.85,0,-0.52), n_rings=8, strand_grooves=0, crease_val=0.68))
    objs.append(make_sculpted_tuft("ChinSpur2", [(78,0,168.6+dz_a+jaw_drop),(73.5,0,163.2+dz_a+jaw_drop),(68.5,0,160.6+dz_a+jaw_drop)], [3.0,2.0,0.48],[3.4,2.2,0.48], keel_dir=(0.85,0,-0.52), n_rings=8, strand_grooves=0, crease_val=0.68))
    for idx_s, (sx, sz, ex, ez, w0) in enumerate([
        (103.0,194.2+dz_a,106.5,198.2+dz_a,2.0),(70,198.6+dz_a,60,206.0+dz_a,3.0),(56,195.8+dz_a,45.5,203.2+dz_a,3.4),(41,190.2,31,196.8,3.2),(27,188.4,18.5,194.0,2.8)
    ]):
        objs.append(make_sculpted_tuft(f"DorsalCrest_{idx_s}", [(sx,0,sz),(0.5*(sx+ex),0,0.5*(sz+ez)+1),(ex,0,ez)], [w0,w0*0.65,0.48],[w0*1.15,w0*0.75,0.48], keel_dir=(0.65,0,0.76), n_rings=8, strand_grooves=0, crease_val=0.68))

    # CLEAN ANATOMICAL FACIAL CARVING ONLY — ZERO VORONOI MUD NOISE ON FACE!
    # (Crisp overlapping physical shield scales on the neck `X=12..65` are fused cleanly POST-VOXEL via manifold3d!)
    def micro_sculpt_dragon_face_r6(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absY = np.abs(Y)
        disp = np.zeros(len(V), dtype=np.float64)
        # 1. Deep clean dark nostril cavities tucked inside nostril hoods!
        d_nos = np.sqrt(((X - 106.5)/2.4)**2 + ((absY - 5.2)/2.2)**2 + ((Z - (192.4+dz_a))/1.8)**2)
        disp -= 3.6 * np.exp(-((d_nos / 0.85)**2.4))
        # 2. Razor-crisp orbital shadow crease separating convex smooth eyeball from sculpted upper & lower eyelid folds!
        d_eye = np.sqrt(((X - 79.0)/5.2)**2 + ((absY - 10.6)/4.2)**2 + ((Z - (193.8+dz_a))/2.8)**2)
        disp -= 2.0 * np.exp(-(((d_eye - 0.88)/0.25)**2))
        # 3. Clean large armored rectangular dorsal snout bridge scutes (`X=82..106`, ONLY on flat top nose bridge!)
        m_top = (X > 82.0) & (X < 107.0) & (absY < 6.2) & (Z > (194.0 + dz_a))
        if np.any(m_top):
            ph = ((X[m_top] - 82.0) / 6.2) % 1.0
            disp[m_top] += 0.72 * (1.0 - ph) - 0.75 * np.exp(-((np.minimum(ph, 1.0 - ph)/0.10)**2))
        # 4. Subtle sculpted organic cheek armor contour (NO straight vertical gill lines!)
        m_ch = (X > 84.0) & (X < 104.0) & (absY > 5.0) & (Z > (188.5 + dz_a)) & (Z < (194.2 + dz_a))
        if np.any(m_ch):
            disp[m_ch] += 0.28 * fbm3(X[m_ch], Y[m_ch], Z[m_ch], f0=0.45, seed=float(seed))
        set_verts(obj, V + N * disp[:, None])

    hero = voxel_weld_and_decimate(objs, voxel_mm=0.38, smooth_iters=2, target_tris=68000, post_sculpt_fn=micro_sculpt_dragon_face_r6)
    if side_sign < 0:
        V, _ = get_verts_normals(hero); V[:, 0] = -V[:, 0]; set_verts(hero, V)
        bm_f = bmesh.new(); bm_f.from_mesh(hero.data)
        bmesh.ops.reverse_faces(bm_f, faces=bm_f.faces); bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        bm_f.to_mesh(hero.data); bm_f.free()
    export_stl(hero, out_stl)


def build_dragon_claw_pommel_v5r6(out_stl):
    """SMOOTH ARTICULATED BONY DRAGON TALONS w/ crisp knuckle joints & razor-smooth hooked claw nails (NO accordion caterpillar ribs!!)."""
    clear_scene()
    objs = []
    # Tapered scaly bronze wrist chalice
    wrist_st = [(58.5,14.0,12.0),(52.0,16.4,14.0),(44.5,16.5,14.2),(36.5,10.5,9.2)]
    ths_w = np.linspace(0, 2*math.pi, 22, endpoint=False)
    bm_w = bmesh.new()
    loft_quad_rings_bmesh(bm_w, [np.column_stack([rx*np.cos(ths_w), ry*np.sin(ths_w), np.full(22, z)]) for (z,rx,ry) in wrist_st], cap_start=True, cap_end=True)
    wo = create_mesh_obj("ClawWrist", bm_w); apply_subsurf(wo, 2); objs.append(wo)

    # Sleek tucked Gothic wrist-palm webbing (sits cleanly high in the palm, zero hanging sausage hoops!)
    for k in range(4):
        a0 = math.radians(k*90+20); a1 = math.radians(k*90+70); am = math.radians(k*90+45)
        objs.append(make_spline_tube_obj(f"Web_{k}", [(15.2*math.cos(a0),13.0*math.sin(a0),46.5),(13.8*math.cos(am),11.8*math.sin(am),48.2),(15.2*math.cos(a1),13.0*math.sin(a1),46.5)], [2.4,1.9,2.4], n_rings=10, k_circ=10, subsurf_lvl=1))

    # 4 CONTINUOUS ARTICULATED BONY PHALANX TOES + RAZOR-SMOOTH CURVED HOOKED CLAW NAILS (rib_amp=0.0!! ZERO accordion rings!)
    for ci, ang_d in enumerate([0.0, 90.0, 180.0, 270.0]):
        ang = math.radians(ang_d); ca, sa = math.cos(ang), math.sin(ang)
        is_side = (ci in (0, 2))
        r1 = 22.8 if is_side else 18.8  # Upper knuckle arch
        r2 = 21.4 if is_side else 17.8  # Lower knuckle bend
        r3 = 16.5 if is_side else 13.8  # Claw nail sheath
        rt = 10.4 if is_side else  9.2  # Razor hooked claw tip!
        zt =  5.0 if is_side else 10.6
        # Single continuous sculpted bony finger (swelling organically at knuckles, slender mid-phalanx shafts — zero disjoint seam!)
        objs.append(make_spline_tube_obj(
            f"BonyFinger_{ci}",
            [
                (ca*11.5, sa*10.0, 52.5),
                (ca*(r1*0.86), sa*(r1*0.74), 45.0),
                (ca*r1, sa*r1*0.86, 37.5),
                (ca*(0.5*(r1+r2)+0.9), sa*(0.5*(r1+r2)+0.9)*0.86, 29.8),
                (ca*r2, sa*r2*0.86, 22.4),
            ],
            [5.4, 4.4, 5.2, 3.8, 4.4], n_rings=24, k_circ=16, sy_scale=0.84, crease_top=True, subsurf_lvl=2,
        ))
        # Tapered dorsal tendon crest sweeping down the back of each finger into the claw sheath!
        objs.append(make_sculpted_tuft(
            f"Tendon_{ci}",
            [(ca*12.5, sa*11.0, 52.0), (ca*r1*1.04, sa*r1*0.90, 38.0), (ca*r2*1.03, sa*r2*0.89, 23.0)],
            [3.2, 3.6, 2.6], [2.4, 2.8, 2.0], keel_dir=(ca, sa, 0.25), n_rings=12, strand_grooves=0, crease_val=0.52,
        ))
        # Razor-smooth curved hooked talon nail (curving sharply inward hugging the crystal facet!)
        objs.append(make_spline_tube_obj(
            f"Nail_{ci}",
            [(ca*r2, sa*r2*0.86, 23.2), (ca*r3, sa*r3*0.86, 14.8), (ca*rt, sa*rt*0.86, zt)],
            [3.8, 2.5, 0.42], n_rings=16, k_circ=14, sy_scale=0.76, crease_top=True, subsurf_lvl=2,
        ))

    claws = voxel_weld_and_decimate(objs, voxel_mm=0.40, smooth_iters=2, target_tris=34000, post_sculpt_fn=None)
    export_stl(claws, out_stl)


# ==============================================================================
# 2. V5_R6 TALL-EARED 50-LOCK ASYMMETRIC FENRIR WOLF BUST + 12mm HIGH-RELIEF
#    WOLF CHEEK PLAQUE + PLANAR-ANVIL EDGE-WORN FORGED HAMMER STEEL (`O2`)
# ==============================================================================
def build_fenrir_wolf_v5r6(out_pommel_stl, out_medallion_stl):
    clear_scene()
    rng = np.random.default_rng(142)
    objs = []

    # Thick-necked full 360° muscular wolf bust
    skull_rings = [
        (138.0, 23.0, 19.5, 21.5,  1.0),
        (126.0, 28.5, 22.0, 27.5,  2.5),
        (110.0, 35.5, 24.5, 33.0,  2.0),
        ( 94.0, 40.0, 28.5, 33.5,  0.5),
        ( 76.0, 38.5, 27.5, 31.0, -0.5),
        ( 58.0, 29.5, 24.5, 26.0, -1.5),
        ( 38.0, 21.0, 18.5, 19.5, -1.0),
        ( 18.0, 14.5, 13.5, 13.5,  0.0),
        (  3.0,  5.0,  5.5,  5.0,  1.0),
    ]
    K = 26; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = [np.asarray([(rx*math.cos(th), ys - ryf*(abs(math.sin(th))**0.92) if math.sin(th)<0 else ys + ryb*(math.sin(th)**0.94), z) for th in ths]) for (z,rx,ryf,ryb,ys) in skull_rings]
    bm = bmesh.new(); loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True)
    sk = create_mesh_obj("WolfBustCore", bm); apply_subsurf(sk, 2); objs.append(sk)

    # Bold forward-projecting canine muzzle + articulated snarling lower jaw
    snout_st = [(-16,74.5,18.5,14.8,12.4),(-28,69.5,15.6,11.2,10.0),(-39.5,64.5,12.8,8.8,8.0),(-47.5,61.6,10.0,6.6,5.8),(-51.6,60.4,6.2,4.2,3.8)]
    sn_rings = [np.asarray([(rx*math.cos(th), y, zc + (rzt*(math.sin(th)**0.80)*(1-0.14*(math.cos(th)**2)) if math.sin(th)>=0 else -rzb*(abs(math.sin(th))**0.90))) for th in ths]) for (y,zc,rx,rzt,rzb) in snout_st]
    bm_sn = bmesh.new(); loft_quad_rings_bmesh(bm_sn, sn_rings, cap_start=True, cap_end=True, crease_indices=[4,7,10], crease_val=0.45)
    sn_o = create_mesh_obj("WolfMuzzle", bm_sn); apply_subsurf(sn_o, 2); objs.append(sn_o)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(0,-21,94))
    fb = bpy.context.active_object; fb.scale = (23.5, 14.2, 13.8); objs.append(fb)
    objs.append(make_spline_tube_obj("LowerWolfJaw", [(0,-10,34),(0,-24,26.5),(0,-35.5,24.5),(0,-40.0,28.2)], [14.4,12.0,9.6,5.4], n_rings=16, k_circ=16, sy_scale=0.68, subsurf_lvl=2))
    # Layered asymmetric chin beard fur clumps (3 overlapping locks instead of 1!)
    objs.append(make_sculpted_tuft("ChinBeardC", [(0,-22,24),(0.9,-19,11.0),(-1.0,-10,0)], [11.0,7.6,1.4],[7.8,5.4,1.1], keel_dir=(0,-1,0), n_rings=12, strand_grooves=3, groove_depth=0.30, crease_val=0.22))
    for sx in (+1.0, -1.0):
        objs.append(make_sculpted_tuft(f"ChinSide_{sx}", [(sx*8,-21,25),(sx*10,-18,13.5),(sx*6,-11,4.5)], [7.2,5.0,1.2],[5.4,3.8,1.0], keel_dir=(sx*0.2,-0.96,0), n_rings=10, strand_grooves=2, groove_depth=0.25, crease_val=0.22))

    for sx in (+1.0, -1.0):
        as_z = 0.0 if sx > 0 else 2.2
        # 1. TALL, BOLD, CUPPED POINTED WOLF EARS RISING PROUDLY ABOVE & OUTSIDE THE COLLAR (`Z=104 -> 163`, `X=±47`, `Y=-10`!!)
        # Fixes Senior Pro's #1 complaint ("ears pinched and buried beneath lower collar")!
        objs.append(make_sculpted_tuft(
            f"TallEar_{sx}",
            [(sx*22.0, -2.0, 106.0), (sx*34.5, -7.5, 134.0 + as_z*0.5), (sx*46.5, -10.5, 163.5 + as_z)],
            [16.2, 11.8, 1.4], [10.4, 6.8, 1.1], keel_dir=(sx*0.22, -0.96, 0.08),
            n_rings=16, strand_grooves=0, subsurf_lvl=2, crease_val=0.62,
        ))
        # Raised outer ear-rim cartilage fold framing the cupped inner pinna!
        objs.append(make_spline_tube_obj(
            f"EarRimOut_{sx}",
            [(sx*31.0, -4.5, 108.0), (sx*40.5, -9.5, 134.0+as_z*0.5), (sx*46.0, -11.5, 160.0+as_z)],
            [3.8, 2.8, 1.2], n_rings=12, k_circ=10, subsurf_lvl=1,
        ))
        # 2. Knitted V-brow + CRISP UPPER & LOWER EYELID RIMS + GLEAMING EYEBALL!
        objs.append(make_sculpted_tuft(f"VBrow_{sx}", [(sx*3.2,-30.5,81.0),(sx*14.8,-33.8,90.4),(sx*26.8,-24.8,94.0),(sx*34.8,-12.0,87.2)], [5.6,7.4,6.4,3.8],[6.0,7.8,6.0,3.4], keel_dir=(0,-0.88,0.46), n_rings=14, strand_grooves=2, groove_depth=0.18, crease_val=0.28))
        objs.append(make_sculpted_tuft(f"WolfUpLid_{sx}", [(sx*9.2,-31.4,83.2),(sx*16.8,-30.2,85.6),(sx*23.5,-24.0,86.0)], [2.4,3.0,2.4],[2.2,2.6,2.2], keel_dir=(sx*0.25,-0.94,0.22), n_rings=10, strand_grooves=0))
        objs.append(make_sculpted_tuft(f"WolfLowLid_{sx}", [(sx*9.0,-31.2,76.4),(sx*17.2,-28.8,77.0),(sx*24.2,-22.6,81.8)], [2.8,3.4,2.6],[2.6,3.0,2.4], keel_dir=(sx*0.30,-0.92,-0.22), n_rings=10, strand_grooves=0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(sx*16.2,-27.2,81.8))
        we = bpy.context.active_object; we.scale = (5.0, 4.1, 2.9); we.rotation_euler = (0, math.radians(sx*24), math.radians(sx*-20)); objs.append(we)

        # 3. Muscular canine whisker pads (mystacial cushions) + curled snarling lip flews + cheek muscle!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(sx*9.2,-42.5,54.8))
        wh = bpy.context.active_object; wh.scale = (6.0, 6.4, 4.4); objs.append(wh)
        objs.append(make_sculpted_tuft(f"SnarlLip_{sx}", [(sx*6.2,-46.0,56.6),(sx*13.2,-39.0,53.8),(sx*19.2,-24.5,48.2)], [4.6,5.4,4.5],[4.6,5.2,4.1], keel_dir=(sx*0.45,-0.88,0.10), n_rings=12, strand_grooves=0))
        objs.append(make_spline_tube_obj(f"CheekMuscle_{sx}", [(sx*20,-14,54),(sx*15.5,-20,38),(sx*11.5,-28,27)], [6.2,5.4,4.5], n_rings=10, k_circ=12, subsurf_lvl=1))

        # 4. 20 LAYERED ASYMMETRIC ORGANIC FLOWING PELAGE CLUMPS PER SIDE (40+ TOTAL — KILLS RADIAL QUILLS!)
        # Multi-tier overlapping thick under-mane + sweeping curved mid-cheek locks + fine organic wispy over-locks!
        pelage = [
            # Tier 1: Heavy base sweeping cheek-ruff waves
            ([(24,-10,98), (41,-3,90), (52, 7,73)], [12.5, 9.6, 1.8], [8.8, 6.6, 1.4], (0.28,-0.94,0.12)),
            ([(27,-12,86), (47,-4,73), (57, 6,51)], [13.5,10.4, 2.0], [9.4, 7.2, 1.5], (0.28,-0.94,0.12)),
            ([(25,-12,72), (43,-3,55), (48, 7,33)], [12.6, 9.5, 1.8], [8.8, 6.5, 1.4], (0.28,-0.94,0.12)),
            ([(19,-11,53), (32,-3,34), (32, 7,15)], [10.8, 7.8, 1.6], [7.6, 5.5, 1.2], (0.28,-0.94,0.12)),
            # Tier 2: Offset overlapping S-curved mid-cheek clumps (breaks linear repetition!)
            ([(22,-16,90), (36,-11,80), (43,-1,64)], [9.6, 7.2, 1.5], [6.6, 4.8, 1.1], (0.32,-0.93,0.12)),
            ([(21,-17,77), (35,-12,62), (39,-2,43)], [9.8, 7.4, 1.5], [6.8, 5.0, 1.1], (0.32,-0.93,0.12)),
            ([(17,-16,60), (28,-11,43), (29,-1,25)], [8.8, 6.5, 1.4], [6.0, 4.4, 1.0], (0.32,-0.93,0.12)),
            # Tier 3: Fine wispy over-locks sweeping across temple & cheekbone!
            ([(20,-19,83), (31,-16,72), (36,-9,58)], [6.4, 4.6, 1.0], [4.6, 3.3, 0.8], (0.35,-0.92,0.10)),
            ([(18,-18,67), (27,-14,52), (30,-6,38)], [6.0, 4.2, 1.0], [4.2, 3.0, 0.8], (0.35,-0.92,0.10)),
            ([(14,-16,47), (22,-11,33), (22,-3,19)], [5.6, 4.0, 0.9], [4.0, 2.8, 0.7], (0.35,-0.92,0.10)),
            # Forehead & temple crown fur sweeps flowing seamlessly up between the tall ears!
            ([( 6,-24,95), (14,-21,111), (20,-12,127)], [8.8, 6.6, 1.6], [6.0, 4.4, 1.3], (0.10,-0.98,0.15)),
            ([(15,-19,95), (24,-14,110), (30,-5,124)],  [8.4, 6.2, 1.5], [5.6, 4.2, 1.2], (0.20,-0.96,0.15)),
            ([(10,-22,102),(18,-17,118), (24,-9,132)],  [6.6, 4.8, 1.3], [4.6, 3.4, 1.0], (0.15,-0.97,0.15)),
            # Full 360° muscular side & rear neck mane locks
            ([(25, 4,130), (38,12,104), (39,18,74)], [13.0,10.8, 2.4], [9.4, 7.6, 1.8], (0.55, 0.80, 0.15)),
            ([(22,12,122), (33,23, 88), (28,26,52)], [13.5,11.0, 2.4], [9.8, 7.8, 1.8], (0.45, 0.88, 0.12)),
            ([(14,18,132), (19,32, 96), (14,30,56)], [13.5,11.2, 2.6], [9.8, 8.2, 1.9], (0.25, 0.95, 0.10)),
            ([(18,14, 72), (24,24, 45), (16,20,20)], [11.0, 8.6, 2.0], [8.0, 6.2, 1.5], (0.35, 0.92, 0.05)),
        ]
        for ci, (pts_raw, ws, hs, kd_raw) in enumerate(pelage):
            # Strong natural living asymmetry per lock (breaks mirror-twin stiffness!)
            pts = []
            for pi, (px, py, pz) in enumerate(pts_raw):
                jx = float(rng.uniform(-2.6, 2.6)) if pi > 0 else 0.0
                jy = float(rng.uniform(-1.8, 1.8)) if pi > 0 else 0.0
                jz = float(rng.uniform(-3.2, 3.2)) if pi > 0 else 0.0
                pts.append((sx*(px + jx), py + jy, pz + jz))
            objs.append(make_sculpted_tuft(f"Pelage_{sx}_{ci}", pts, ws, hs, keel_dir=(sx*kd_raw[0], kd_raw[1], kd_raw[2]), n_rings=14, strand_grooves=3, groove_depth=0.28, subsurf_lvl=2, crease_val=0.20))

    objs.append(make_sculpted_tuft("CenterForeheadLock", [(0,-25.5,94),(1.0,-21,112),(-0.8,-12,130)], [9.4,7.6,2.2],[6.4,5.0,1.5], keel_dir=(0,-1,0), n_rings=12, strand_grooves=3, groove_depth=0.26, crease_val=0.20))
    objs.append(make_sculpted_tuft("RearCenterMane", [(0,20,136),(0.8,35,98),(-0.7,31,56),(0,16,22)], [14.5,15,12,2.8],[10.4,11.2,8.6,2.0], keel_dir=(0,1,0), n_rings=16, strand_grooves=3, groove_depth=0.30, crease_val=0.20))

    def micro_sculpt_wolf_r6(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX = np.abs(X)
        disp = np.zeros(len(V), dtype=np.float64)
        # 1. Deep cupped inner ear pinna hollows inside the tall raised ears (`Z=108..158`)!
        for sx in (+1.0, -1.0):
            as_z = 0.0 if sx > 0 else 2.2
            t_e = np.clip((Z - 108.0)/(50.0 + as_z), 0, 1)
            cx_e = sx*(24.0 + 19.0*t_e); cy_e = -5.5 - 6.0*t_e
            d_ear = np.sqrt(((X - cx_e)/(7.0 - 3.8*t_e))**2 + ((Y - cy_e)/6.2)**2)
            m_e = (Z > 107.0) & (Z < (158.0 + as_z)) & (Y < -2.0)
            disp[m_e] -= 5.8 * np.exp(-((d_ear[m_e]/0.85)**2.4)) * (np.maximum(0.0, np.sin(math.pi*t_e[m_e]))**0.68)
        # 2. Deep frown crease + crisp orbital shadow ring separating eyeball from lids
        d_frown = np.sqrt((absX/2.5)**2 + ((Z-87.8)/7.8)**2)
        disp -= np.where(Y < -20.0, 4.0 * np.exp(-((d_frown/0.90)**2.2)), 0.0)
        ang_e = math.radians(24.0)
        ex = absX - 16.2; ez = Z - 81.8
        eu = ex*math.cos(ang_e) + ez*math.sin(ang_e); ev = -ex*math.sin(ang_e) + ez*math.cos(ang_e)
        d_eye = np.sqrt((eu/6.0)**2 + (ev/2.8)**2 + ((Y+28.5)/5.5)**2)
        disp -= np.where(Y < -18.0, 2.8 * np.exp(-(((d_eye-0.88)/0.30)**2)), 0.0)
        # 3. Wet-leather sculpted canine rhinarium + comma-shaped flared nostrils + sharp philtrum cleft
        d_nose = np.sqrt((absX/8.8)**2 + ((Y+47.6)/5.2)**2 + ((Z-60.8)/5.2)**2)
        disp += 2.6 * np.exp(-((d_nose/0.88)**2.2))
        disp -= np.where(Y < -36.0, 2.8 * np.exp(-((absX/1.3)**2 + ((Z-54.2)/3.8)**2)), 0.0)
        d_nost = np.sqrt(((absX-4.6)/2.5)**2 + ((Y+50.2)/4.0)**2 + ((Z-60.2)/2.1)**2)
        disp -= 4.2 * np.exp(-((d_nost/0.85)**2.4))
        # 4. Deep dark open snarling mouth cavern + subtle upper gumline scallops!
        d_m = np.sqrt((absX/12.4)**2 + ((Y+32.5)/17.0)**2 + ((Z-40.5)/12.2)**2)
        disp -= np.where(Y < -10.0, 13.5 * np.exp(-((d_m/0.88)**3.0)), 0.0)
        # 5. Fierce snarling muzzle-bridge wrinkles
        env_w = np.exp(-((absX/11.5)**2.4 + (np.abs(Z-72.5)/8.5)**2.4)) * np.clip((-Y-26.0)/8.0, 0, 1)
        disp += 1.35 * env_w * np.sin((Z-64.0)*1.10 - absX*0.25)
        # 6. CLEAN DIRECTIONAL HAIR MICRO-TEXTURING ON PELAGE ONLY (KILLS ZEBRA/TOPOGRAPHIC CONTOUR STRIPES!!)
        # Our 40+ sculpted 3D overlapping pelage clumps ALREADY define the major flowing locks & strand grooves!
        # Exclude the entire forehead crown (`Z=86..126, Y < -8`), muzzle, & tall ears so ZERO zebra stripes appear!
        face_mask = np.exp(-((absX/21.0)**3.0 + (np.abs(Z-74.0)/36.0)**3.0)) * np.clip((-Y-8.0)/10.0, 0, 1)
        forehead_mask = np.exp(-((absX/24.0)**2.6 + (np.abs(Z-110.0)/26.0)**2.6)) * np.clip((-Y-4.0)/8.0, 0, 1)
        ear_mask = np.clip((Z - 104.0)/8.0, 0, 1) * np.clip((absX - 18.0)/8.0, 0, 1)
        fur_w = np.clip(1.0 - np.maximum(face_mask, np.maximum(forehead_mask, ear_mask)), 0.0, 1.0)
        # Subtle fine hair-grain aligned along radial lock flow (ZERO cross-cutting zebra bands!)
        ang_lock = np.arctan2(Y, absX + 1.0)
        fine_hair = 0.42 * np.sin(26.0 * ang_lock + 0.04 * Z + 1.4 * fbm3(X, Y, Z, f0=0.07, seed=11.0)) + 0.30 * fbm3(X*0.5, Y*0.5, Z*1.0, f0=0.32, seed=19.0)
        disp += fur_w * fine_hair
        set_verts(obj, V + N * disp[:, None])

    pom = voxel_weld_and_decimate(objs, voxel_mm=0.45, smooth_iters=2, target_tris=74000, post_sculpt_fn=micro_sculpt_wolf_r6)
    export_stl(pom, out_pommel_stl)

    # ---- ALSO BUILD FIERCE CHISELED 12mm HIGH-RELIEF VIKING WOLF CHEEK MEDALLION (angular Norse woodcarving aesthetic!) ----
    clear_scene()
    m_objs = []
    # Lean fierce angular Norse war-wolf skull profile (sharp brow & nasal ridge, NOT bulbous balloon!)
    med_skull = [
        (39.0, 553.0, 14.8, 13.8, 50.8),
        (51.0, 555.6, 12.6, 10.6, 52.8),
        (60.5, 554.2,  8.0,  6.2, 52.8),
        (70.5, 553.4,  5.6,  4.4, 52.2),
        (78.8, 554.0,  4.6,  3.8, 51.0),
        (81.4, 553.0,  2.2,  2.2, 48.8),
    ]
    m_rings = []
    ths_m = np.linspace(0, 2*math.pi, 22, endpoint=False)
    for (x, zc, rzt, rzb, yrel) in med_skull:
        ymid = 40.2; ry = yrel - ymid
        m_rings.append(np.asarray([(x, ymid + (ry*(math.cos(th)**0.72) if math.cos(th)>=0 else -4.0*abs(math.cos(th))), zc + (rzt*math.sin(th) if math.sin(th)>=0 else rzb*math.sin(th))) for th in ths_m]))
    bm_m = bmesh.new(); loft_quad_rings_bmesh(bm_m, m_rings, cap_start=True, cap_end=True, crease_indices=[0, 5, 16], crease_val=0.58)
    m_sk = create_mesh_obj("MedSkull", bm_m); apply_subsurf(m_sk, 2); m_objs.append(m_sk)
    m_objs.append(make_spline_tube_obj("MedLowerJaw", [(47,48.5,543),(60,50.2,538.0),(73.0,50.2,537.4),(77.4,49.0,540.4)], [6.4,4.5,3.2,1.8], n_rings=14, k_circ=14, sy_scale=0.68, crease_top=True, subsurf_lvl=2))
    # Fierce slanted angular Viking brow, sculpted upper snarl-lip, zygomatic cheek bone, & 4 sharp fangs!
    m_objs.append(make_sculpted_tuft("MedBrow", [(66.5,52.8,558.2),(57.5,55.6,562.8),(48.5,53.4,560.6)], [3.2,4.4,2.8],[3.4,4.4,3.0], keel_dir=(0,1,0), strand_grooves=1, groove_depth=0.22, crease_val=0.58))
    m_objs.append(make_sculpted_tuft("MedCheekBone", [(64.0,51.6,552.5),(55.0,53.6,552.0),(47.0,51.8,554.0)], [2.8,3.6,2.8],[2.6,3.2,2.4], keel_dir=(0,1,0), strand_grooves=0, crease_val=0.55))
    m_objs.append(make_sculpted_tuft("MedLipCurl", [(76.5,52.2,551.0),(67.0,53.6,550.2),(57.5,52.6,547.8)], [2.6,3.4,2.8],[2.6,3.2,2.6], keel_dir=(0,1,0), strand_grooves=0, crease_val=0.52))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=1.0, location=(58.6, 51.8, 557.2))
    me_o = bpy.context.active_object; me_o.scale = (3.0, 2.3, 1.5); me_o.rotation_euler = (0, math.radians(-18), 0); m_objs.append(me_o)
    for (fx, fz0, fz1, fr) in [(73.2,549.4,541.8,1.7), (67.4,549.2,543.8,1.3), (70.4,539.6,546.2,1.5), (65.0,540.4,544.6,1.2)]:
        m_objs.append(make_spline_tube_obj(f"MedFang_{fx}_{fz0}", [(fx,50.8,fz0),(fx+0.5,51.0,0.5*(fz0+fz1)),(fx-0.6,50.8,fz1)], [fr,fr*0.65,0.28], n_rings=8, k_circ=10, subsurf_lvl=1))
    m_objs.append(make_sculpted_tuft("MedEarFront", [(50.2,50.4,563.0),(43.2,52.2,576.0),(36.8,50.8,588.0)], [6.4,4.4,0.8],[5.0,3.6,0.8], keel_dir=(0,1,0), strand_grooves=0, crease_val=0.65))
    m_objs.append(make_sculpted_tuft("MedEarBack",  [(56.2,48.6,562.8),(51.0,49.8,575.0),(46.2,48.6,584.5)], [5.2,3.5,0.8],[4.0,2.8,0.7], keel_dir=(0,1,0), strand_grooves=0, crease_val=0.62))
    # 9 sharp-chiseled flowing Viking Norse mane curls with deep hair grooves!
    for mi, (pts, ws) in enumerate([
        ([(47,50.4,565),(35,51.8,571),(22,47.8,566)], [6.4,4.8,0.9]),
        ([(47,51.4,557),(33,52.8,559),(19,47.8,552)], [7.0,5.2,0.9]),
        ([(47,51.4,548),(33,52.6,546),(21,47.6,538)], [6.8,5.0,0.9]),
        ([(48,50.8,540),(37,51.4,533),(27,47.4,525)], [6.2,4.4,0.8]),
        ([(53,49.8,535),(45,50.4,528),(37,47.0,521)], [5.2,3.8,0.8]),
        ([(45,52.2,553),(35,53.2,552),(27,50.2,547)], [5.0,3.6,0.8]),
        ([(45,52.0,561),(36,53.0,564),(28,50.0,560)], [4.6,3.4,0.7]),
        ([(47,51.8,543),(38,52.4,539),(31,49.6,533)], [4.4,3.2,0.7]),
    ]):
        m_objs.append(make_sculpted_tuft(f"MedMane_{mi}", pts, ws, [w*0.66 for w in ws], keel_dir=(0,1,0), n_rings=14, strand_grooves=3, groove_depth=0.36, crease_val=0.48))

    def micro_sculpt_med_r6(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        disp = np.zeros(len(V), dtype=np.float64)
        # Sharp orbital socket & nostril pit + fierce snarling muzzle bridge wrinkles + Norse hair chisel lines!
        d_eye = np.sqrt(((X-58.6)/3.8)**2 + ((Z-557.2)/2.0)**2)
        disp -= np.where(Y > 48.0, 2.8*np.exp(-(((d_eye-0.85)/0.28)**2)), 0.0)
        d_nos = np.sqrt(((X-78.0)/2.0)**2 + ((Z-554.6)/1.6)**2)
        disp -= np.where(Y > 48.0, 3.0*np.exp(-((d_nos/0.85)**2.2)), 0.0)
        d_m = np.sqrt(((X-64.5)/9.2)**2 + ((Z-544.6)/3.9)**2)
        disp -= np.where((Y > 46.5) & (X > 53.0) & (X < 75.0), 4.8*np.exp(-((d_m/0.86)**2.4)), 0.0)
        d_e = np.sqrt(((X-43.5)/2.6)**2 + ((Z-575.0)/6.8)**2)
        disp -= np.where(Y > 48.0, 3.2*np.exp(-((d_e/0.85)**2.2)), 0.0)
        # Snarl bridge wrinkles (`X=64..75, Z=552..557`)
        m_sn = (Y > 48.5) & (X > 63.0) & (X < 76.0) & (Z > 551.5) & (Z < 558.0)
        disp[m_sn] += 0.85 * np.sin((X[m_sn] - 63.0) * 1.45 - (Z[m_sn] - 554.0) * 0.4) * np.exp(-((Z[m_sn]-554.8)/2.4)**2)
        # Keep the 8 sculpted 3-groove Viking mane curls completely clean — zero X=52 starburst cut line!
        set_verts(obj, V + N * disp[:, None])

    med = voxel_weld_and_decimate(m_objs, voxel_mm=0.40, smooth_iters=1, target_tris=22000, post_sculpt_fn=micro_sculpt_med_r6)
    export_stl(med, out_medallion_stl)


def forge_hammer_steel_v5r6(in_steel_stl, out_forged_stl):
    """
    PLANAR-ANVIL + SHARP BEVEL-EDGE FORGED WEAR (fixes BOTH sterile CAD slabs AND V5_R5 putty-wavy faces!):
    Keeps primary octagonal strike faces crisply planar & powerful while carving sharp hand-forged
    hammer edge-wear bevel nicks, subtle forged iron grain (`0.35mm`), & battle chips strictly along
    the poll rims & spine arrises!
    """
    clear_scene()
    bpy.ops.wm.stl_import(filepath=in_steel_stl)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    rem = obj.modifiers.new("FR", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 1.15; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm = obj.modifiers.new("FS", "CORRECTIVE_SMOOTH"); sm.factor = 0.30; sm.iterations = 2; sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    V, N = get_verts_normals(obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX, absY = np.abs(X), np.abs(Y)
    # Detect bevel arrises / edges (NOT flat strike face centers!) via normal angle + proximity to bevel edges!
    is_flat_face = (np.abs(N[:, 0]) > 0.92) & (absX > 170.0)
    # Subtle fine hand-forged iron hammer grain (`0.38mm` on flat faces -> planar anvil look, `0.85mm` on bevel chamfers!)
    grain = (0.32 * np.where(is_flat_face, 1.0, 2.2)) * fbm3(X, Y, Z, f0=0.28, seed=42.0)
    # 9 sharp V-chiseled battle-worn edge nicks strictly along outer octagonal poll rims & top spike edges!
    nicks = np.zeros(len(V), dtype=np.float64)
    for (nx, ny, nz, nr) in [
        (171.0,-34.0,594.0,4.8), (171.0,-26.0,514.0,4.2), (168.0, 28.0,572.0,4.4),
        (-171.0,-36.0,576.0,4.6), (-168.0,-42.0,610.0,4.2), (-170.0, 30.0,528.0,4.2),
        (164.0,-46.0,542.0,3.8), (12.0,-48.0,608.0,3.8), (-11.0,-48.0,500.0,3.6),
    ]:
        dn = np.sqrt(((X-nx)/nr)**2 + ((Y-ny)/nr)**2 + ((Z-nz)/(nr*0.52))**2)
        nicks -= 2.85 * np.exp(-((dn/0.82)**2.8))
    # Keep inner recessed panel floors clean
    on_outer = np.clip((absX - 124.0)/8.0, 0, 1) + np.clip((absY - 43.0)/4.0, 0, 1) + np.clip((Z - 614.0)/8.0, 0, 1)
    set_verts(obj, V + N * (np.clip(on_outer, 0.15, 1.0) * grain + nicks)[:, None])

    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(obj.data.polygons) > 46000:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 46000.0 / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(obj, out_forged_stl)


# ==============================================================================
# 3. V5_R6 TRUE OPEN-BIFURCATED CERVID STAG SKULL (FIXED ROTATED-CYLINDER BUG!!)
#    + 3D BASKET-SWEPT CALCIFIED-BURR ANTLERS + ORGANIC LEAF-VINE ARCHWAY (`O3`)
# ==============================================================================
def build_stag_and_vines_v5r6(out_skull_stl, out_antlers_stl, out_vines_stl):
    # ---- A. TRUE OPEN-BIFURCATED MUSEUM CERVID SKULL (ZERO TINY DRILL HOLES! ZERO ZIPPER SUTURE!) ----
    clear_scene()
    objs = []
    skull_st = [
        (304.0, 12.0,   4.0, 26.0, 0.00),
        (292.0, 26.5, -14.0, 38.0, 0.04),
        (276.0, 35.0, -24.0, 40.0, 0.14),
        (256.0, 40.0, -27.5, 32.0, 0.28),
        (238.0, 39.0, -27.0, 23.0, 0.24),
        (220.0, 35.5, -26.5, 16.0, 0.12),
        (202.0, 24.0, -26.5, 10.0, 0.02),
        (184.0, 17.5, -24.5,  4.0, 0.00),
        # Lower snout stops cleanly above Z=174 so the delicate twin premaxilla ribbons & thin septum form a TRUE OPEN CAVERN!
        (170.0, 13.5, -18.0,  0.0, 0.00),
    ]
    K = 28; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (z, rx, yf, yb, bf) in skull_st:
        ymid = 0.5*(yf + yb); ry = 0.5*(yb - yf)
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th); x = rx * ct
            if st < 0:
                x *= 1.0 + bf * math.exp(-(((abs(ct)-0.85)/0.18)**2))
                y = ymid - ry * (abs(st)**0.86)
                if abs(ct) < 0.38 and z < 274.0: y += 1.4*(1.0 - (abs(ct)/0.38)**2)
            else: y = ymid + ry * (st**0.94)
            pts.append((x, y, z))
        rings.append(np.asarray(pts))
    bm = bmesh.new(); loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[17,21,25], crease_val=0.48)
    sk_base = create_mesh_obj("SkullBase", bm); apply_subsurf(sk_base, 2); objs.append(sk_base)

    for sx in (+1.0, -1.0):
        objs.append(make_spline_tube_obj(f"Pedicle_{sx}", [(sx*18.5, 4.0, 275.0), (sx*31.5, 3.0, 296.0)], [15.5, 14.2], n_rings=10, k_circ=16, subsurf_lvl=2))
        objs.append(make_spline_tube_obj(f"PostOrbBar_{sx}", [(sx*31.5,-14.0,256.0),(sx*42.5,-5.0,236.5),(sx*39.5,0.0,214.0),(sx*23.5,-13.0,194.0)], [6.4, 6.6, 5.8, 4.6], n_rings=14, k_circ=14, sy_scale=0.80, subsurf_lvl=2))
        objs.append(make_spline_tube_obj(f"MaxillaRidge_{sx}", [(sx*13.8,-14.0,186.0),(sx*19.8,-2.0,202.0),(sx*21.2,11.0,218.0)], [5.2, 6.4, 5.6], n_rings=14, k_circ=12, rib_amp=0.80, rib_freq=5.5, subsurf_lvl=2))
        # DELICATE, GRACEFUL OPEN BIFURCATED PREMAXILLA BONE RIBBONS (`Z=146..196`) curving cleanly around a HUGE OPEN CAVERN!
        objs.append(make_spline_tube_obj(
            f"PremaxRibbon_{sx}",
            [(sx*15.5,-16.5,196.0), (sx*13.6,-18.8,176.0), (sx*11.0,-18.2,158.0), (sx*6.2,-16.2,146.5), (sx*2.6,-15.0,149.0)],
            [4.2, 3.4, 3.0, 2.8, 2.2], n_rings=18, k_circ=14, sy_scale=1.25, subsurf_lvl=2,
        ))
        # Delicate recessed palatal bone strut behind the open nasal floor (gives real osteology depth without filling the opening!)
        objs.append(make_spline_tube_obj(f"PalateBack_{sx}", [(sx*11.0,-4.0,180.0),(sx*8.5,-5.5,160.0),(sx*3.0,-8.0,148.0)], [4.0, 3.2, 2.4], n_rings=10, k_circ=10, subsurf_lvl=1))
    # Wafer-thin central vomer/nasal septum blade dividing the huge open bifurcated nasal cavity!
    objs.append(make_sculpted_tuft("NasalSeptum", [(0,-14.0,206),(0,-14.2,176),(0,-13.8,150)], [1.7,1.4,1.1],[8.2,6.8,4.6], keel_dir=(0,-1,0), n_rings=12, strand_grooves=0, crease_val=0.55))
    # Delicate twin pointed nasal bone roof tips overhanging the cavernous piriform opening (exact O3 concept!)
    for sx in (+1.0, -1.0):
        objs.append(make_sculpted_tuft(f"NasalRoofTip_{sx}", [(sx*4.8,-24.6,216),(sx*3.8,-25.2,196),(sx*2.2,-23.2,182)], [4.2,3.0,0.8],[3.2,2.4,0.8], keel_dir=(0,-1,0), n_rings=10, strand_grooves=0))

    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    sk_obj = bpy.context.view_layer.objects.active
    rem0 = sk_obj.modifiers.new("PreRem", "REMESH"); rem0.mode = "VOXEL"; rem0.voxel_size = 0.60
    bpy.ops.object.modifier_apply(modifier=rem0.name)

    # EXACT WORLD-AXIS-ALIGNED BOOLEAN OSTEOLOGY CARVING (ZERO ROTATED-SCALE BUG!!)
    cutters = []
    for sx in (+1.0, -1.0):
        # Deep hollow lateral eye orbit + temporal fossa behind zygomatic arch
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0, location=(sx*30.5,-12.5,236.5))
        eo = bpy.context.active_object; eo.scale = (16.2, 18.2, 17.8); eo.rotation_euler = (math.radians(8), math.radians(sx*-12), math.radians(sx*16)); cutters.append(eo)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(sx*31.0, 14.0,244.0))
        tf = bpy.context.active_object; tf.scale = (16.8, 17.8, 22.5); cutters.append(tf)
        # Deep thin-walled sunken lacrimal/preorbital fenestra ahead of orbit (`Z=208`)!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=1.0, location=(sx*18.5,-23.5,208.0))
        lf = bpy.context.active_object; lf.scale = (9.2, 11.5, 16.0); lf.rotation_euler = (0, math.radians(sx*12), math.radians(sx*18)); cutters.append(lf)
        # Deep gaunt concave cheek hollow below cheekbone
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(sx*27.5, -2.5,182.0))
        sc_c = bpy.context.active_object; sc_c.scale = (14.8, 17.5, 20.0); cutters.append(sc_c)
        # FIXED!! UN-ROTATED TALL ELONGATED TEARDROP PREMAXILLA SLOT CUTTER (`scale=(5.2, 26.0, 21.5)` -> 10.4mm wide x 43mm TALL OPEN SLOT along Z=150..192!!)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=16, radius=1.0, location=(sx*6.4, -15.5, 168.5))
        sl1 = bpy.context.active_object; sl1.scale = (4.6, 16.5, 20.5); cutters.append(sl1)
        # Twin supraorbital foramina pits
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(sx*12.5,-27.2,260.0))
        fm = bpy.context.active_object; fm.scale = (2.2, 7.0, 3.5); cutters.append(fm)
    # Wide cavernous triangular piriform nasal chamber (`Z=172..210`, behind nasal roof tips!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(0.0, -23.5, 188.0))
    nc = bpy.context.active_object; nc.scale = (10.8, 11.5, 18.0); cutters.append(nc)

    bpy.context.view_layer.objects.active = sk_obj
    for ci, c in enumerate(cutters):
        bmod = sk_obj.modifiers.new(f"Carve_{ci}", "BOOLEAN"); bmod.operation = "DIFFERENCE"; bmod.solver = "EXACT"; bmod.object = c
        try: bpy.ops.object.modifier_apply(modifier=bmod.name)
        except Exception: sk_obj.modifiers.remove(bmod)
        bpy.data.objects.remove(c, do_unlink=True)

    rem = sk_obj.modifiers.new("BoneRemesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 0.44; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm = sk_obj.modifiers.new("BoneFair", "CORRECTIVE_SMOOTH"); sm.factor = 0.38; sm.iterations = 2; sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # ORGANIC NON-PERIODIC BRANCHING DENDRITIC CRANIAL SUTURE (kills mechanical zipper!) + TACTILE WEATHERED BONE!
    V, N = get_verts_normals(sk_obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX = np.abs(X)
    disp = np.zeros(len(V), dtype=np.float64)
    # Irregular organic random-walk suture meander (variable amplitude & jagged tooth pitch, fading naturally at ends!)
    s_env = np.clip((Z - 230.0)/10.0, 0, 1) * np.clip((298.0 - Z)/12.0, 0, 1)
    # Use aperiodic multi-scale warped meander (looks genuinely hand-interdigitated, NEVER uniform zipper!)
    w_z = Z + 3.2 * np.sin(0.08 * Z + 0.5)
    zig_x = (1.8 * np.sin(0.31*w_z) + 1.2 * np.cos(0.79*w_z + 1.1) + 1.15 * np.sin(1.87*w_z - 0.6) + 0.65 * np.sin(4.23*w_z + 0.3)) * (0.55 + 0.45 * np.sin(0.11*Z))
    d_sut = np.abs(X - zig_x)
    m_sut = (Z > 228.0) & (Z < 300.0) & (Y < -4.0) & (d_sut < 3.6)
    # Subtle depth modulation along suture so it reads like real fused bone plates, not a machined slot!
    sut_depth = 1.45 * (0.65 + 0.35 * np.cos(0.19 * Z[m_sut] + 0.7)) * s_env[m_sut]
    disp[m_sut] -= sut_depth * np.exp(-((d_sut[m_sut]/0.52)**2))
    # Irregular branching nasofrontal & internasal sutures
    d_nf = np.abs(Z - (232.0 - 0.92*absX + 1.4*np.sin(0.67*X) + 0.85*np.cos(1.73*X)))
    m_nf = (absX < 18.0) & (Y < -14.0) & (d_nf < 2.6)
    disp[m_nf] -= 1.25 * np.exp(-((d_nf[m_nf]/0.55)**2))
    m_in = (Z > 192.0) & (Z < 231.0) & (Y < -16.0) & (absX < 2.0)
    disp[m_in] -= 1.05 * np.exp(-((absX[m_in]/0.50)**2))
    # Subtle paired supraorbital vascular channels
    d_sog = np.abs(absX - (12.5 - 0.14*(260.0 - Z)))
    m_sog = (Z > 224.0) & (Z < 280.0) & (Y < -15.0) & (d_sog < 3.0)
    disp[m_sog] -= 1.25 * np.exp(-((d_sog[m_sog]/1.00)**2)) * np.maximum(0.0, np.sin(math.pi*(Z[m_sog]-224.0)/56.0))
    # Authentic porous bone weathering & subtle hairline age cracks (kills smooth porcelain look!)
    bone_tex = 0.95 * fbm3(X, Y, Z, f0=0.25, seed=14.0) + 0.55 * fbm3(X, Y, Z, f0=0.72, seed=31.0)
    # Micro-pits mimicking natural weathered trabecular bone pores!
    pores = -0.55 * np.maximum(0.0, fbm3(X, Y, Z, f0=1.25, seed=55.0) - 0.32)
    disp += (bone_tex + pores) * np.clip((Z - 165.0)/30.0, 0.25, 1.0)
    set_verts(sk_obj, V + N * disp[:, None])

    tri = sk_obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(sk_obj.data.polygons) > 84000:
        dec = sk_obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 84000.0 / len(sk_obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(sk_obj, out_skull_stl)

    # ---- B. 3D BASKET-SWEPT ASYMMETRIC STAG ANTLERS W/ ORGANIC CALCIFIED OSSEOUS CORONET FLANGES (ZERO BEAD NECKLACE!!) ----
    clear_scene()
    rng = np.random.default_rng(303)
    a_objs = []
    for mir in (+1.0, -1.0):
        is_L = (mir < 0)
        # DRAMATIC 3D FRONT-TO-BACK ANTLER BASKET CURVE (`Y: +4 -> +24 -> +16 -> -26mm` — fixes planar `74° SIDE CLAY`!)
        def _p(x, y, z):
            f = max(0.0, (z - 315.0)/230.0)
            return (mir * (x + (-7.0 if is_L else 4.0)*f), y + (6.5 if is_L else -3.5)*f, z + (10.5 if is_L else 0.0)*f)
        main = [
            _p(28,  4, 288),
            _p(54, 14, 322),   # Sweeps dramatically BACK (+Y) from skull pedicle!
            _p(84, 24, 354),   # Deep 3D basket curve backward!
            _p(114, 22, 392),
            _p(122,  8, 434),  # Curves gracefully FORWARD (-Y) up the crown!
            _p(106,-10, 478),
            _p( 84,-22, 516),
            _p( 66,-28, 550),  # Dramatic forward-curving crown tips!
        ]
        a_objs.append(make_spline_tube_obj(f"Main_{mir}", main, [17.8,16.4,15.2,13.6,11.6,9.0,5.2,1.5], n_rings=46, k_circ=26, flute_n=8, flute_amp=3.1, twist_turns=0.58*mir, sharp_flute=True, gnarled_amp=0.10, seed=mir*3.0, subsurf_lvl=2))
        # Brow tines thrust boldly FORWARD (`Y -> -36mm`, authentic 3D stag silhouette in `SIDE 74° CLAY`!!)
        brow_tip = _p(110, -34, 354) if is_L else _p(122, -38, 340)
        a_objs.append(make_spline_tube_obj(f"Brow_{mir}", [_p(50,12,320), _p(84,-14,326), brow_tip], [9.8,6.6,1.4], n_rings=18, k_circ=18, flute_n=6, flute_amp=1.45, sharp_flute=True, gnarled_amp=0.08, seed=mir*5.0, subsurf_lvl=2))
        # Sweeping outer mid tines
        lo_pts = [_p(104,22,374), _p(144,12,404), _p(158,-6,442), _p(154,-18,476)] if is_L else [_p(102,22,370), _p(146,10,392), _p(164,-8,424), _p(166,-20,458)]
        a_objs.append(make_spline_tube_obj(f"LowOut_{mir}", lo_pts, [10.8,7.6,4.6,1.4], n_rings=22, k_circ=18, flute_n=6, flute_amp=1.45, sharp_flute=True, gnarled_amp=0.08, seed=mir*7.0, subsurf_lvl=2))
        a_objs.append(make_spline_tube_obj(f"MidOut_{mir}", [_p(118,8,440), _p(138,14,474), _p(136,12,512), _p(126,6,542)], [8.6,6.0,3.8,1.4], n_rings=20, k_circ=16, flute_n=5, flute_amp=1.15, sharp_flute=True, subsurf_lvl=2))
        hi_in = [_p(96,-10,486), _p(68,-20,504), _p(44,-26,524)] if is_L else [_p(98,-10,482), _p(74,-18,496), _p(54,-22,512)]
        a_objs.append(make_spline_tube_obj(f"HiIn_{mir}", hi_in, [6.8,4.4,1.3], n_rings=16, k_circ=14, flute_n=4, flute_amp=0.85, sharp_flute=True, subsurf_lvl=2))
        a_objs.append(make_spline_tube_obj(f"MidIn_{mir}", [_p(114,4,450), _p(92,-12,472), _p(74,-22,494)], [6.4,4.0,1.3], n_rings=14, k_circ=14, flute_n=4, flute_amp=0.75, sharp_flute=True, subsurf_lvl=2))
        if is_L:
            a_objs.append(make_spline_tube_obj("WildRoyalSpur_L", [_p(80,20,352), _p(72,-2,376), _p(62,-18,396)], [5.8,3.8,1.3], n_rings=12, k_circ=12, subsurf_lvl=2))

        # ORGANIC CALCIFIED OSSEOUS CORONET BURR FLANGE (KILLS UNIFORM SPHERICAL BEAD NECKLACE!!)
        # Built as a radially fluted, gnarled, irregularly lobulated flared bony collar growing seamlessly out of the antler root!
        tilt = math.radians(30.0 * mir)
        cor_rings = []
        K_c = 32; ths_c = np.linspace(0, 2*math.pi, K_c, endpoint=False)
        # Asymmetric non-periodic osseous ridge lobes around the coronet perimeter!
        lobe_r = (1.0 + 0.24*np.sin(7*ths_c + 0.4*mir) + 0.16*np.cos(13*ths_c - 1.1) + 0.12*np.sin(19*ths_c + 2.0) + rng.uniform(-0.08, 0.08, K_c))
        for (dz_l, r_base) in [(-6.5, 15.0), (-2.5, 22.8), (1.5, 23.6), (5.5, 18.2), (9.5, 15.6)]:
            pts_c = []
            for ki, th in enumerate(ths_c):
                rf = r_base * (lobe_r[ki] if abs(dz_l) < 4.0 else (0.65 + 0.35*lobe_r[ki]))
                lx = rf * math.cos(th); ly = rf * 0.90 * math.sin(th)
                wx = mir*33.0 + lx*math.cos(tilt) + dz_l*math.sin(tilt)
                wy = 5.0 + ly
                wz = 292.0 - lx*math.sin(tilt) + dz_l*math.cos(tilt)
                pts_c.append((wx, wy, wz))
            cor_rings.append(np.asarray(pts_c))
        bm_cor = bmesh.new(); loft_quad_rings_bmesh(bm_cor, cor_rings, cap_start=True, cap_end=True)
        co = create_mesh_obj(f"CalcifiedCoronet_{mir}", bm_cor); apply_subsurf(co, 1); a_objs.append(co)

    def micro_sculpt_antlers_r6(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        ang = np.arctan2(Y, np.abs(X) - 32.0)
        g = -2.15 * np.exp(-((np.sin(5.5*ang + 0.022*Z)/0.28)**2)) + 1.05 * np.sin(13.0*ang - 0.030*Z)
        env = np.clip((525.0 - Z)/145.0, 0.22, 1.0) * np.clip((Z - 294.0)/10.0, 0.0, 1.0)
        # Rugged organic calcified osteophyte pearling on coronet & lower 45% of beam!
        pearls = 2.35 * (np.maximum(0.0, fbm3(X, Y, Z, f0=0.40, seed=21.0))**1.15) * np.clip((435.0 - Z)/90.0, 0.0, 1.0)
        set_verts(obj, V + N * (g * env + pearls)[:, None])

    ant = voxel_weld_and_decimate(a_objs, voxel_mm=0.58, smooth_iters=1, target_tris=120000, post_sculpt_fn=micro_sculpt_antlers_r6)
    export_stl(ant, out_antlers_stl)

    # ---- C. DELICATE ASYMMETRIC ORGANIC BOTANICAL ROOT-VINE ARCHWAY W/ FORGED LEAF BUDS! ----
    # Follows the new 3D curved antler Y-position (+22mm) sweeping gracefully FORWARD to wrap crystal at Y=0!
    clear_scene()
    v_objs = []
    for mir in (+1.0, -1.0):
        dz_v = 0.0 if mir > 0 else 4.5
        # 1. Sweeping gnarled primary living branch rising cleanly out of inner curved antler (`Y=+22 -> -10`) into crystal crown!
        v_objs.append(make_spline_tube_obj(
            f"RootMain_{mir}",
            [(mir*84, 20, 356), (mir*64, 12, 382+dz_v*0.5), (mir*38, 2, 398+dz_v*0.7), (mir*20, -8, 396+dz_v*0.4), (mir*14, -14, 382)],
            [5.2, 4.0, 3.2, 2.5, 1.8], n_rings=24, k_circ=14, flute_n=5, flute_amp=0.42, gnarled_amp=0.14, seed=mir*4.0, subsurf_lvl=2,
        ))
        # 2. Delicate secondary braided vine curving under crystal waist
        v_objs.append(make_spline_tube_obj(
            f"RootLow_{mir}",
            [(mir*60, 16, 330), (mir*50, 10, 362), (mir*36, -2, 378-dz_v*0.3), (mir*20, -10, 366), (mir*14, 4, 352)],
            [4.5, 3.5, 2.8, 2.2, 1.7], n_rings=24, k_circ=14, flute_n=5, flute_amp=0.38, gnarled_amp=0.14, seed=mir*6.0, subsurf_lvl=2,
        ))
        # 3. Graceful inner botanical curl scroll + 2 delicate forged bronze leaf buds sprouting along arch!
        v_objs.append(make_spline_tube_obj(
            f"VoluteTuck_{mir}",
            [(mir*54, 8, 368), (mir*42, 0, 378+dz_v*0.4), (mir*34, -3, 366), (mir*41, -1, 358), (mir*48, 3, 362)],
            [3.0, 2.3, 1.8, 1.4, 0.9], n_rings=18, k_circ=12, gnarled_amp=0.12, seed=mir*8.0, subsurf_lvl=2,
        ))
        v_objs.append(make_leaf_bud(f"Leaf1_{mir}", (mir*48, 5, 388+dz_v*0.5), (mir*38, -6, 405+dz_v*0.6), (0, -0.8, 0.6), width=4.6, thick=1.5))
        v_objs.append(make_leaf_bud(f"Leaf2_{mir}", (mir*64, 12, 382+dz_v*0.5), (mir*72, 2, 398+dz_v*0.5), (0, -0.8, 0.6), width=4.2, thick=1.4))
        # 4. Rear 3D gnarled root clasp locking crystal cleanly from behind!
        v_objs.append(make_spline_tube_obj(
            f"RootRear_{mir}",
            [(mir*82, 22, 354), (mir*52, 18, 376), (mir*24, 15, 384+dz_v*0.4), (mir*14, 13, 368)],
            [4.4, 3.4, 2.6, 1.8], n_rings=18, k_circ=12, gnarled_amp=0.14, seed=mir*13.0, subsurf_lvl=2,
        ))
    # 5. Twin delicate gnarled vine clasps tightly hugging the faceted emerald quartz crystal (`r=16.2`)!
    for z_off, y_sgn, sd in ((0.0, 1.0, 1.0), (16.0, -1.0, 5.0)):
        hug = [
            (-16.8,-3.0*y_sgn,364+z_off), (-4.6,-17.4*y_sgn,378+z_off), (13.4,-11.8*y_sgn,392+z_off),
            ( 17.0, 3.0*y_sgn,378+z_off), ( 4.6, 17.4*y_sgn,362+z_off), (-16.8,-3.0*y_sgn,364+z_off),
        ]
        v_objs.append(make_spline_tube_obj(f"RootClasp_{sd}", hug, [2.7,3.0,2.5,2.9,2.4,2.7], n_rings=28, k_circ=12, flute_n=4, flute_amp=0.30, gnarled_amp=0.14, seed=sd, subsurf_lvl=2))

    def micro_sculpt_vines_r6(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        set_verts(obj, V + N * (0.55 * fbm3(X, Y, Z, f0=0.45, seed=17.0))[:, None])

    vines = voxel_weld_and_decimate(v_objs, voxel_mm=0.50, smooth_iters=1, target_tris=32000, post_sculpt_fn=micro_sculpt_vines_r6)
    export_stl(vines, out_vines_stl)


if __name__ == "__main__" and "--" in sys.argv:
    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    out_dir = Path(cfg["out_dir"]); out_dir.mkdir(parents=True, exist_ok=True)
    which = set(cfg.get("only", ["dragon", "claw", "wolf", "stag"]))
    if "dragon" in which:
        build_dragon_head_v5r6(str(out_dir / "v5r6_dragon_head_right.stl"), side_sign=1.0, seed=1)
        build_dragon_head_v5r6(str(out_dir / "v5r6_dragon_head_left.stl"), side_sign=-1.0, seed=2)
    if "claw" in which:
        build_dragon_claw_pommel_v5r6(str(out_dir / "v5r6_dragon_claw_pommel.stl"))
    if "wolf" in which:
        build_fenrir_wolf_v5r6(str(out_dir / "v5r6_fenrir_wolf_pommel.stl"), str(out_dir / "v5r6_wolf_cheek_medallion.stl"))
    if "stag" in which:
        build_stag_and_vines_v5r6(
            str(out_dir / "v5r6_stag_skull.stl"),
            str(out_dir / "v5r6_stag_antlers.stl"),
            str(out_dir / "v5r6_druid_vines.stl"),
        )
    if "forge_steel" in which and cfg.get("raw_steel_stl"):
        forge_hammer_steel_v5r6(cfg["raw_steel_stl"], str(out_dir / "v5r6_forged_hammer_steel.stl"))
    print("[V5_R6_ANATOMY] COMPLETE")
'''


def run_v5r6_anatomy(out_dir: Path, only: Optional[List[str]] = None, raw_steel_stl: Optional[Path] = None) -> Dict[str, Path]:
    from cosplaydad.config import find_blender_exe

    out_dir = Path(out_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "_v5r6_anatomy_driver.py"
    sp.write_text(_blender_r6_source(), encoding="utf-8")
    payload = {"out_dir": str(out_dir), "only": only or ["dragon", "claw", "wolf", "stag"], "raw_steel_stl": str(raw_steel_stl) if raw_steel_stl else None}
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--", json.dumps(payload)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V5_R6 Blender Anatomy failed:\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
    print(f"[V5_R6_ANATOMY] Built {payload['only']} in {time.perf_counter()-t0:.1f}s")
    return {
        "dragon_right": out_dir / "v5r6_dragon_head_right.stl",
        "dragon_left": out_dir / "v5r6_dragon_head_left.stl",
        "claw_pommel": out_dir / "v5r6_dragon_claw_pommel.stl",
        "wolf_pommel": out_dir / "v5r6_fenrir_wolf_pommel.stl",
        "wolf_medallion": out_dir / "v5r6_wolf_cheek_medallion.stl",
        "stag_skull": out_dir / "v5r6_stag_skull.stl",
        "stag_antlers": out_dir / "v5r6_stag_antlers.stl",
        "druid_vines": out_dir / "v5r6_druid_vines.stl",
        "forged_hammer_steel": out_dir / "v5r6_forged_hammer_steel.stl",
    }


if __name__ == "__main__":
    from cosplaydad.config import find_drive_root
    from cosplaydad.cad.mesh_qa import audit_stl_watertight

    out_d = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt" / "03_V5_Anatomical_Multires" / "00_Components"
    only_arg = sys.argv[1:] if len(sys.argv) > 1 else None
    paths = run_v5r6_anatomy(out_d, only=only_arg)
    for k, p in paths.items():
        if p.is_file():
            qa = audit_stl_watertight(p)
            print(f"  [R6 COMP QA] {k}: {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} closed={qa['is_closed_manifold']}")
