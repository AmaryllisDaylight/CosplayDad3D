#!/usr/bin/env python3
"""
AutoLab V5 Round 8 (`V5_R8`) — Empirical Synthesis Apex Champions
=================================================================
Recombines ONLY the empirically proven 2–0 blind-jury winners from `V5_R6` and
`V5_R7` while eliminating every specific surgical bug flagged by Flash + Senior Pro:

  1. **`O1_Dragon_Crossguard_Dagger` (`V5_R8`)**:
     - `V5_R7` dramatic S-arched asymmetric dragon heads (`+6.5mm` L/R pose & jaw
       asymmetry, rooted fluted keratin horns, 1.45x bolder curved fangs) +
       `V5_R7` sleek flush-scuted anatomical dragon claw pommel + upgraded PBR.
     - `V5_R6` crisp individual overlapping 3D reptilian shield scales (sharp shadow
       valleys along necks — kills `V5_R7` over-merged smoothness!) + `V5_R6` 34°
       steep crisscross diamond leather grip (taut flat-skived, ZERO intersection
       rivets!) + razor-sharp flat stepped octagonal bronze medallion + sleek
       chased flat Gothic ricasso V-scrollwork (kills bulky raised chevrons!).

  2. **`O2_Wolf_Pommel_Norse_Hammer` (`V5_R8`)**:
     - `V5_R7` 2–0 champion (`8.0F/7.8P` A/B, `7.8F/7.2P` Cold) PLUS 4 surgical fixes:
       (a) DELETES accidental diagonal strike-face slash artifact (`SIDE 74°` clean
           convex-crowned planished blacksmith anvil + bold outer-rim battle nicks!);
       (b) FLIPS twin hammer-head wolf reliefs **INWARD** facing each other toward
           the central spine (1-to-1 Target Concept match caught by Senior Pro!);
       (c) SLENDERIZES & TALLENS analytical 4-sided hollow-ground diamond crown spire;
       (d) Upgrades lower collar to fine braided Norse interlace (all 3 collars woven
           Viking bronze w/ beaded borders!) + 4° living asymmetric direwolf head cant
           & bolder 2.3mm overlapping diagonal Viking leather wrap!

  3. **`O3_Antler_Bone_Druid_Staff_Head` (`V5_R8`)**:
     - `V5_R7` full `82mm` deep 3D red-deer cranium (rounded occipital dome +
       freestanding zygomatic arches + through-hole temporal fossae + ultra-fine
       serrated sutures + NEW delicate internal nasal turbinate scroll ridges!).
     - `V5_R6` heavy gnarled deeply fluted & pearled wild antlers (`flute_amp=3.35,
       pearls=2.35`) paired with `V5_R7` singularity-free multi-row calcified bone-
       pearl coronet rings (ZERO coronet needles, ZERO smooth plastic tubes!).
     - `V5_R6` substantial bark-textured gnarled bronze vine archway + forged leaf
       buds paired with `V5_R7` lower crystal anchor calyx & **UNOBSTRUCTED FRONT
       EMERALD FACE** (so the luminous glowing emerald quartz shines cleanly!).
     - `V5_R6` 2–0 winning sleek arched Gothic-Druid fluted bronze collar (refined
       sharper w/ crisp bronze dome rivets) + `V5_R6` 34° steep crisscross diamond
       leather wrap (zero rivets) + `V5_R7` crisp split-oak knotted shaft!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _DAGGER_LAB, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m
from cosplaydad.config import find_blender_exe
from v5_foundry import (
    _chased_dagger_collar,
    _sweep_beveled_ribbon_3d,
    _write_raw_stl,
    compose_blind_ab_sheet,
    get_v5_paths,
    run_v5_round,
)
from v5_r3_foundry import _build_crisp_dagger_blade_r3, _true_woven_norse_collar
from v5_r6_foundry import (
    _build_forged_octagonal_druid_ferrule,
    _make_single_shield_scale,
    build_taut_skived_leather_grip,
)
from v5_r7_foundry import (
    _build_fine_3strand_norse_collar,
    _export_raw_hammer_block_no_spike,
)


def _blender_r8_source() -> str:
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

def voxel_weld_and_decimate(objs, voxel_mm, smooth_iters=1, target_tris=82000, post_sculpt_fn=None):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    rem = obj.modifiers.new("Remesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = float(voxel_mm); rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    if smooth_iters > 0:
        sm = obj.modifiers.new("Fair", "CORRECTIVE_SMOOTH"); sm.factor = 0.35; sm.iterations = int(smooth_iters); sm.smooth_type = "LENGTH_WEIGHTED"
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

def voronoi_peen_3d(V, cell_mm=15.0, seed=42):
    P = V / float(cell_mm)
    I = np.floor(P).astype(np.int64)
    d1 = np.full(len(V), 1e9, dtype=np.float64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = I + np.array([dx, dy, dz], dtype=np.int64)
                h1 = np.sin(c[:,0]*127.1 + c[:,1]*311.7 + c[:,2]*74.7 + seed) * 43758.5453
                h2 = np.sin(c[:,0]*269.5 + c[:,1]*183.3 + c[:,2]*246.1 + seed*1.7) * 43758.5453
                h3 = np.sin(c[:,0]*419.2 + c[:,1]*371.9 + c[:,2]*128.5 + seed*2.3) * 43758.5453
                jx = 0.15 + 0.70*(h1 - np.floor(h1))
                jy = 0.15 + 0.70*(h2 - np.floor(h2))
                jz = 0.15 + 0.70*(h3 - np.floor(h3))
                diff = P - (c + np.column_stack([jx, jy, jz]))
                dist = np.sqrt(np.sum(diff*diff, axis=1))
                d1 = np.minimum(d1, dist)
    return np.clip(d1*d1 - 0.28, -0.35, 0.55)

def make_spline_tube_obj(name, ctrl_pts, ctrl_rads, n_rings=24, k_circ=16, sy_scale=1.0,
                         crease_top=False, flute_n=0, flute_amp=0.0, twist_turns=0.0,
                         sharp_flute=False, gnarled_amp=0.0, seed=1.0, subsurf_lvl=2):
    C = catmull_rom(ctrl_pts, n_rings)
    R = np.maximum(0.22, catmull_rom(np.asarray(ctrl_rads, dtype=np.float64)[:, None], n_rings)[:, 0])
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
        if gnarled_amp != 0.0:
            r_b *= (1.0 + gnarled_amp * (0.6*math.sin(13.0*s + seed) + 0.4*math.cos(25.0*s - 0.8*seed)) * min(1.0, s*4.0) * min(1.0, (1.0-s)*4.0))
        rs = np.full(k_circ, max(0.22, r_b))
        if flute_n > 0 and flute_amp > 0.0:
            env = min(1.0, max(0.22, s / 0.06)) * min(1.0, (1.0 - s) / 0.09)
            if sharp_flute:
                v1 = 1.0 - np.abs(np.sin(0.5*flute_n*ths + math.pi*twist_turns*s + 0.35*math.sin(7.0*s + seed)))**0.60
                v2 = 1.0 - np.abs(np.sin(0.5*(flute_n+5)*ths - 0.8*math.pi*twist_turns*s + 0.9))**0.66
                rs -= flute_amp * (0.65*v1 + 0.35*v2) * env
            else:
                v1 = np.cos(flute_n * ths + 2.0*math.pi*twist_turns*s + 0.45*math.sin(8.0*s + seed))
                rs -= flute_amp * ((0.5 + 0.5*v1)**1.5) * env
        rings.append(C[i][None,:] + (rs*np.cos(ths))[:,None]*B[None,:] + (rs*sy_scale*np.sin(ths))[:,None]*N[None,:])
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[k_circ//4] if crease_top else None, crease_val=0.80 if crease_top else 0.0)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0: apply_subsurf(obj, subsurf_lvl)
    return obj

def make_leaf_bud(name, base_pt, tip_pt, normal_dir, width=4.8, thick=1.5):
    p0 = np.asarray(base_pt, dtype=np.float64); p1 = np.asarray(tip_pt, dtype=np.float64)
    pm = 0.5*(p0 + p1) + 0.16*np.linalg.norm(p1 - p0)*np.asarray(normal_dir, dtype=np.float64)
    return make_spline_tube_obj(name, [p0, pm, p1], [0.9, width*0.48, 0.45], n_rings=8, k_circ=10, sy_scale=thick/max(1.0, width*0.48), crease_top=True, subsurf_lvl=1)


# 1. CLEAN SCRATCH-FREE FORGED HAMMER STEEL (NO ACCIDENTAL DIAGONAL SLASH ON STRIKE FACE!!)
def forge_hammer_steel_v5r8(in_steel_stl, out_forged_stl):
    clear_scene()
    bpy.ops.wm.stl_import(filepath=in_steel_stl)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    rem = obj.modifiers.new("FR", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 0.92; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm = obj.modifiers.new("FS", "CORRECTIVE_SMOOTH"); sm.factor = 0.28; sm.iterations = 2; sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    V, N = get_verts_normals(obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX, absY = np.abs(X), np.abs(Y)
    # Convex blacksmith anvil crown + broad polygonal planishing facets (`1.35mm` clearly visible in `SIDE 74°` clay!)
    r_sf = np.sqrt((Y/44.0)**2 + ((Z-551.0)/60.0)**2)
    anvil_crown = np.where(absX > 168.0, 2.0 * np.maximum(0.0, 1.0 - r_sf*r_sf), 0.0)
    peen = 1.35 * voronoi_peen_3d(V, cell_mm=14.5, seed=42)
    fine_forge = 0.35 * fbm3(X, Y, Z, f0=0.35, seed=71.0)
    on_outer = np.clip((absX - 122.0)/6.0, 0, 1) + np.clip((absY - 43.0)/4.0, 0, 1) + np.clip((Z - 612.0)/8.0, 0, 1) + np.clip((490.0 - Z)/8.0, 0, 1)
    on_outer = np.clip(on_outer, 0.14, 1.0)
    # 12 bold battle-worn bevel nicks strictly on outer chamfer rims (ZERO stray slash across flat strike center!)
    nicks = np.zeros(len(V), dtype=np.float64)
    for (nx, ny, nz, nr, dp) in [
        ( 173.0,-34.0,596.0, 6.2, 4.6), ( 173.0,-26.0,512.0, 5.4, 4.2), ( 172.0, 30.0,574.0, 5.8, 4.4),
        ( 173.0, 22.0,504.0, 4.8, 3.8), ( 166.0,-46.0,544.0, 5.2, 4.0), ( 158.0,-48.0,606.0, 5.0, 3.8),
        (-173.0,-36.0,578.0, 6.0, 4.5), (-170.0,-42.0,610.0, 5.4, 4.2), (-172.0, 32.0,526.0, 5.6, 4.2),
        (-173.0,-18.0,496.0, 5.0, 3.8), (-164.0, 46.0,564.0, 5.0, 3.8), ( 136.0,-48.0,618.0, 5.4, 3.8),
    ]:
        dn = np.sqrt(((X-nx)/nr)**2 + ((Y-ny)/nr)**2 + ((Z-nz)/(nr*0.50))**2)
        nicks -= dp * np.exp(-((dn/0.82)**2.8))
    set_verts(obj, V + N * (anvil_crown + on_outer * (peen + fine_forge) + nicks)[:, None])
    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(obj.data.polygons) > 56000:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 56000.0 / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(obj, out_forged_stl)


# 2. O3 V5_R8 HEAVY RUGGED PEARLED/FLUTED ASYMMETRIC ANTLERS + SUBSTANTIAL OPEN-FACE GNARLED DRUID VINES!
def build_o3_antlers_and_vines_v5r8(out_antlers_stl, out_vines_stl):
    clear_scene()
    rng = np.random.default_rng(808)
    a_objs = []
    for mir in (+1.0, -1.0):
        is_L = (mir < 0)
        def _p(x, y, z):
            f = max(0.0, (z - 315.0)/230.0)
            return (mir * (x + (-11.0 if is_L else 6.0)*f), y + (8.5 if is_L else -4.5)*f, z + (14.0 if is_L else -2.0)*f)
        main = [
            _p(29,  6, 290), _p(55, 18, 324), _p(86, 28, 356), _p(116, 24, 394),
            _p(122,  8, 436), _p(105,-12, 480), _p( 83,-25, 518), _p( 64,-32, 552),
        ]
        # Bold rugged deep vascular flutes all the way up main beam & tines (kills smooth plastic tubes!)
        a_objs.append(make_spline_tube_obj(f"Main_{mir}", main, [18.4,16.8,15.6,13.8,11.8,9.0,5.2,1.6], n_rings=50, k_circ=28, flute_n=9, flute_amp=3.85, twist_turns=0.58*mir, sharp_flute=True, gnarled_amp=0.11, seed=mir*3.0, subsurf_lvl=2))
        brow_tip = _p(108, -36, 360) if is_L else _p(124, -40, 338)
        a_objs.append(make_spline_tube_obj(f"Brow_{mir}", [_p(50,15,322), _p(82,-12,328), brow_tip], [10.0,6.8,1.6], n_rings=18, k_circ=18, flute_n=6, flute_amp=1.85, sharp_flute=True, gnarled_amp=0.08, seed=mir*5.0, subsurf_lvl=2))
        lo_pts = [_p(104,24,376), _p(144,12,408), _p(158,-8,448), _p(152,-20,484)] if is_L else [_p(102,24,368), _p(148,10,390), _p(166,-8,422), _p(168,-22,456)]
        a_objs.append(make_spline_tube_obj(f"LowOut_{mir}", lo_pts, [11.0,7.8,4.8,1.6], n_rings=22, k_circ=18, flute_n=6, flute_amp=1.85, sharp_flute=True, gnarled_amp=0.08, seed=mir*7.0, subsurf_lvl=2))
        a_objs.append(make_spline_tube_obj(f"MidOut_{mir}", [_p(117,8,442), _p(138,14,478), _p(134,10,516), _p(122,4,544)], [8.8,6.2,4.0,1.6], n_rings=20, k_circ=16, flute_n=5, flute_amp=1.45, sharp_flute=True, subsurf_lvl=2))
        hi_in = [_p(96,-12,488), _p(66,-22,508), _p(44,-28,528)] if is_L else [_p(98,-12,480), _p(74,-20,494), _p(54,-24,510)]
        a_objs.append(make_spline_tube_obj(f"HiIn_{mir}", hi_in, [7.0,4.6,1.5], n_rings=16, k_circ=14, flute_n=4, flute_amp=1.10, sharp_flute=True, subsurf_lvl=2))
        if is_L:
            a_objs.append(make_spline_tube_obj("MidIn_L", [_p(113,4,452), _p(90,-14,476), _p(72,-24,498)], [6.6,4.4,1.5], n_rings=14, k_circ=14, flute_n=4, flute_amp=1.00, sharp_flute=True, subsurf_lvl=2))

        # SINGULARITY-FREE ORGANIC MULTI-ROW CALCIFIED BONE-PEARL CORONET BURRS (100% clean rounded bone pearls!)
        tilt = math.radians(30.0 * mir)
        bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=12, major_radius=17.8, minor_radius=4.6, location=(mir*33.0, 6.2, 293.0), rotation=(0, tilt, 0))
        a_objs.append(bpy.context.active_object)
        for row_i, (n_p, r_ring, dz_row, pr_min, pr_max) in enumerate([(16, 20.6, 0.0, 3.0, 4.6), (12, 18.8, 4.4, 2.2, 3.5)]):
            for k in range(n_p):
                ang = (2.0*math.pi*k/n_p) + row_i*0.24 + float(rng.uniform(-0.08, 0.08))
                pr = float(rng.uniform(pr_min, pr_max)); rr = r_ring + float(rng.uniform(-1.0, 1.2))
                lx = rr * math.cos(ang); ly = rr * 0.90 * math.sin(ang)
                wx = mir*33.0 + lx*math.cos(tilt) + dz_row*math.sin(tilt); wy = 6.2 + ly; wz = 293.0 - lx*math.sin(tilt) + dz_row*math.cos(tilt)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=1.0, location=(wx, wy, wz))
                pb = bpy.context.active_object
                pb.scale = (pr*float(rng.uniform(0.85,1.15)), pr*float(rng.uniform(0.85,1.15)), pr*float(rng.uniform(0.75,1.05)))
                a_objs.append(pb)

    def micro_sculpt_antlers_r8(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        # Safe singularity-free angular bone furrows + heavy organic cortical osteophyte pearling (`Z > 306`)!
        ang = np.arctan2(Y - 6.0, np.abs(X) - 24.0)
        g = -2.65 * np.exp(-((np.sin(6.5*ang + 0.022*Z)/0.26)**2)) + 1.15 * np.sin(15.0*ang - 0.028*Z)
        env = np.clip((542.0 - Z)/85.0, 0.32, 1.0) * np.clip((Z - 306.0)/10.0, 0.0, 1.0)
        pearls = 2.45 * (np.maximum(0.0, fbm3(X, Y, Z, f0=0.42, seed=21.0))**1.18) * np.clip((465.0 - Z)/90.0, 0.0, 1.0) * np.clip((Z - 305.0)/10.0, 0.0, 1.0)
        set_verts(obj, V + N * (g * env + pearls)[:, None])

    ant = voxel_weld_and_decimate(a_objs, voxel_mm=0.55, smooth_iters=1, target_tris=124000, post_sculpt_fn=micro_sculpt_antlers_r8)
    export_stl(ant, out_antlers_stl)

    # SUBSTANTIAL GNARLED BARK-TEXTURED BOTANICAL BRONZE VINE ARCHWAY + FORGED LEAF BUDS
    # WITH ANCHORED LOWER CRYSTAL CALYX AND **UNOBSTRUCTED FRONT EMERALD FACE** (BEST OF V5_R6 + V5_R7!!)
    clear_scene()
    v_objs = []
    for mir in (+1.0, -1.0):
        is_L = (mir < 0)
        dz_v = 5.0 if is_L else 0.0
        # 1. Substantial gnarled primary root-branch framing the side of the emerald cleanly (NEVER crossing over center front face!)
        v_objs.append(make_spline_tube_obj(
            f"RootMain_{mir}",
            [(mir*86, 24, 358), (mir*64, 14, 386+dz_v*0.5), (mir*40, 4, 404+dz_v*0.7), (mir*21, -4, 396+dz_v*0.4), (mir*16.5, -6, 372), (mir*13, -4, 348)],
            [5.4, 4.2, 3.4, 2.8, 2.5, 2.2], n_rings=26, k_circ=14, flute_n=5, flute_amp=0.48, gnarled_amp=0.14, seed=mir*4.0, subsurf_lvl=2,
        ))
        # 2. Substantial lower structural vine sweeping directly into the LOWER CRYSTAL CALYX (`Z=338..354`) — 100% anchored!
        v_objs.append(make_spline_tube_obj(
            f"RootCalyx_{mir}",
            [(mir*62, 18, 330), (mir*48, 10, 354), (mir*32, 0, 356-dz_v*0.3), (mir*15, -7, 348), (0.0, -9.5, 340), (-mir*10, -6, 348)],
            [4.8, 3.8, 3.2, 2.8, 2.6, 2.0], n_rings=26, k_circ=14, flute_n=5, flute_amp=0.40, gnarled_amp=0.14, seed=mir*6.0, subsurf_lvl=2,
        ))
        # 3. Graceful inner botanical curl scroll + 2 forged bronze leaf buds sprouting along arch!
        v_objs.append(make_spline_tube_obj(
            f"Volute_{mir}",
            [(mir*56, 10, 370), (mir*44, 2, 382+dz_v*0.4), (mir*34, -2, 370), (mir*41, 0, 360), (mir*49, 4, 364)],
            [3.2, 2.5, 2.0, 1.6, 1.1], n_rings=18, k_circ=12, gnarled_amp=0.12, seed=mir*8.0, subsurf_lvl=2,
        ))
        v_objs.append(make_leaf_bud(f"Leaf1_{mir}", (mir*48, 6, 392+dz_v*0.5), (mir*36, -6, 412+dz_v*0.6), (0, -0.8, 0.6), width=5.0, thick=1.6))
        v_objs.append(make_leaf_bud(f"Leaf2_{mir}", (mir*64, 14, 386+dz_v*0.5), (mir*74, 4, 404+dz_v*0.5), (0, -0.8, 0.6), width=4.6, thick=1.5))
        # 4. Rear 3D gnarled root-cage buttress hugging crystal cleanly from behind (`Y=+16`)!
        v_objs.append(make_spline_tube_obj(
            f"RootRear_{mir}",
            [(mir*84, 26, 356), (mir*52, 22, 380), (mir*22, 18, 394+dz_v*0.4), (mir*12, 16, 372), (0.0, 14, 344)],
            [4.4, 3.6, 2.9, 2.4, 2.2], n_rings=22, k_circ=12, gnarled_amp=0.14, seed=mir*13.0, subsurf_lvl=2,
        ))
    # 5. Low & high rear/side prong clasps framing the emerald crystal (LEAVING THE FRONT EMERALD FACETS 100% OPEN & LUMINOUS!!)
    for (zc_r, r_cl) in [(352.0, 15.8), (402.0, 17.0)]:
        # Wraps cleanly around BACK & SIDES (`-35° -> +215°`) stopping neatly at front-side claws (`X=±14, Y=-9`)!
        pts_arc = [(r_cl*math.cos(a), r_cl*math.sin(a), zc_r + 3.0*math.sin(2*a)) for a in np.linspace(math.radians(-30.0), math.radians(210.0), 18)]
        v_objs.append(make_spline_tube_obj(f"SideClaw_{zc_r}", pts_arc, [2.2, 2.9, 3.1, 2.9, 2.2], n_rings=20, k_circ=12, flute_n=4, flute_amp=0.30, gnarled_amp=0.12, seed=zc_r, subsurf_lvl=2))

    def micro_sculpt_vines_r8(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        set_verts(obj, V + N * (0.60 * fbm3(X, Y, Z, f0=0.45, seed=17.0))[:, None])

    vines = voxel_weld_and_decimate(v_objs, voxel_mm=0.46, smooth_iters=1, target_tris=34000, post_sculpt_fn=micro_sculpt_vines_r8)
    export_stl(vines, out_vines_stl)


if __name__ == "__main__" and "--" in sys.argv:
    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    out_dir = Path(cfg["out_dir"]); out_dir.mkdir(parents=True, exist_ok=True)
    if cfg.get("raw_steel_stl"):
        forge_hammer_steel_v5r8(cfg["raw_steel_stl"], str(out_dir / "v5r8_forged_hammer_steel.stl"))
    build_o3_antlers_and_vines_v5r8(
        str(out_dir / "v5r8_stag_antlers.stl"),
        str(out_dir / "v5r8_druid_vines.stl"),
    )
    print("[V5_R8_BLENDER] COMPLETE")
'''


# ==============================================================================
# O1 V5_R8: V5_R7 ASYMMETRIC S-ARCHED DRAGONS + V5_R6 CRISP DEEP-SHADOW SCALES
#           + V5_R6 34° CRISSCROSS LEATHER (NO RIVETS) + FLAT OCTAGON + CHASED RICASSO!
# ==============================================================================
def _build_o1_crisp_scales_on_r7_necks(side_sign: float = 1.0) -> mf.Manifold:
    """Combines `V5_R6`'s crisp individual deep-shadow shield scales w/ `V5_R7`'s dramatic asymmetric S-arched necks!"""
    is_L = (side_sign < 0)
    dz_a = 6.5 if is_L else 0.0
    dip_z = -6.8 if is_L else -10.2
    yaw_y = 2.8 if is_L else -1.8
    xs_st = np.array([10.0, 24.0, 40.0, 55.0, 68.0])
    ys_st = np.array([0.0, yaw_y * 0.10, yaw_y * 0.25, yaw_y * 0.45, yaw_y * 0.65])
    zs_st = np.array([182.0, 182.0 + dip_z, 181.5 + dip_z * 0.32, 190.2 + dz_a * 0.42, 195.8 + dz_a * 0.72])
    ry_st = np.array([14.8, 13.8, 12.8, 12.4, 14.8])
    rzt_st = np.array([14.6, 13.4, 12.6, 12.4, 13.4])
    rzb_st = np.array([13.4, 12.2, 11.2, 10.0,  8.4])

    def _eval(x: float):
        yc = float(np.interp(x, xs_st, ys_st)); zc = float(np.interp(x, xs_st, zs_st))
        ry = float(np.interp(x, xs_st, ry_st)); rzt = float(np.interp(x, xs_st, rzt_st)); rzb = float(np.interp(x, xs_st, rzb_st))
        dydx = float((np.interp(x + 1.0, xs_st, ys_st) - np.interp(x - 1.0, xs_st, ys_st)) * 0.5)
        dzdx = float((np.interp(x + 1.0, xs_st, zs_st) - np.interp(x - 1.0, xs_st, zs_st)) * 0.5)
        t_fwd = np.array([1.0, dydx, dzdx], dtype=np.float64); t_fwd /= max(1e-9, float(np.linalg.norm(t_fwd)))
        return yc, zc, ry, rzt, rzb, t_fwd

    scales: List[mf.Manifold] = []
    # Crisp individual shadow-casting scale rows (proven 2–0 winner in V5_R6!) tapering smoothly at collar & cheek!
    row_specs = [
        (16.5,  8,  9.2, 8.2, 2.55,  0.0),
        (23.5,  9, 10.0, 8.4, 2.50, 13.5),
        (30.2,  9,  9.2, 7.8, 2.35,  0.0),
        (36.6, 10,  8.6, 7.2, 2.20, 12.0),
        (42.5, 10,  7.8, 6.6, 2.05,  0.0),
        (48.0, 11,  7.0, 5.9, 1.90, 10.5),
        (53.2, 11,  6.3, 5.3, 1.75,  0.0),
        (58.0, 10,  5.6, 4.7, 1.58,  9.5),
        (62.4,  8,  4.9, 4.2, 1.42,  0.0),
    ]
    for ri, (xr, n_arc, slen, sw, sthk, aoff) in enumerate(row_specs):
        yc, zc, ry, rzt, rzb, t_fwd = _eval(xr)
        angs = np.linspace(-38.0, 218.0, n_arc) + aoff
        for ai, ang_d in enumerate(angs):
            if ang_d < -44.0 or ang_d > 224.0 or (83.0 < ang_d < 97.0):
                continue
            ang = math.radians(ang_d + 2.0 * math.sin(ri * 2.1 + ai * 1.7 + side_sign))
            ct, st = math.cos(ang), math.sin(ang); rz = rzt if st >= 0 else rzb
            center = np.array([xr, yc + ry * 0.945 * ct, zc + rz * 0.945 * st], dtype=np.float64)
            n_out = np.array([0.0, ct / max(1.0, ry), st / max(1.0, rz)], dtype=np.float64)
            n_out -= np.dot(n_out, t_fwd) * t_fwd; n_out /= max(1e-9, float(np.linalg.norm(n_out)))
            b_side = np.cross(n_out, t_fwd); b_side /= max(1e-9, float(np.linalg.norm(b_side)))
            s_jit = 1.0 + 0.07 * math.sin(ri * 3.7 + ai * 2.9)
            # Tiny 0.03mm alternating radial offset prevents coplanar touching faces between staggered rows!
            center = center + (0.03 * (ri % 2) + 0.015 * (ai % 2)) * n_out
            scales.append(_make_single_shield_scale(center, t_fwd, n_out, b_side, slen * s_jit, sw * s_jit, sthk, lift_back=0.34))

    for vi, xv in enumerate(np.linspace(16.5, 58.0, 9)):
        yc, zc, ry, rzt, rzb, t_fwd = _eval(float(xv))
        v_angs = np.linspace(math.radians(-132.0), math.radians(-48.0), 7)
        s_len = 6.2 - 1.2 * (vi / 8.0)
        ro = 0.008 * (vi % 2)
        sc_rings = []
        for (du, r_sc) in [(0.42 * s_len, 0.96 + ro), (0.05 * s_len, 1.07 + ro), (-0.48 * s_len, 1.13 + ro), (-0.56 * s_len, 0.98 + ro)]:
            xc = float(xv) + du * float(t_fwd[0]); yo = du * float(t_fwd[1]); zo = du * float(t_fwd[2])
            pts_arc = [(xc, yc + yo + ry * r_sc * math.cos(va), zc + zo + rzb * r_sc * math.sin(va)) for va in v_angs]
            pts_arc += [(xc, yc + yo + ry * 0.62 * math.cos(va), zc + zo + rzb * 0.62 * math.sin(va)) for va in reversed(v_angs)]
            sc_rings.append(np.asarray(pts_arc, dtype=np.float64))
        scales.append(dg.loft_rings_manifold(sc_rings, cap_ends=True, closed_loop=False, name="belly_scute"))

    out = dg.batch_union(scales)
    return dg.mirror_x(out) if side_sign < 0 else out


def build_o1_v5r8(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v5r7_dragon_head_right.stl")
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v5r7_dragon_head_left.stl")
    sc_r = _build_o1_crisp_scales_on_r7_necks(+1.0)
    sc_l = _build_o1_crisp_scales_on_r7_necks(-1.0)

    def _add_fangs(head: mf.Manifold, scales: mf.Manifold, sx: float, dz: float, jdrop: float, yc: float) -> mf.Manifold:
        fs = [head, scales]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx * 109.2, yc + sy * 4.4, 187.4 + dz), (sx * 0.04, 0, -1), 11.2, 1.75, curve_dir=(-sx, 0, 0), curve_amt=2.1))
            fs.append(osc.build_analytical_fang((sx * 100.5, yc + sy * 5.2, 187.8 + dz), (-sx * 0.04, 0, -1),  8.0, 1.42, curve_dir=(-sx, 0, 0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx *  92.0, yc + sy * 5.8, 188.2 + dz), (-sx * 0.06, 0, -1),  6.2, 1.20))
            fs.append(osc.build_analytical_fang((sx *  84.2, yc + sy * 6.0, 188.6 + dz), (-sx * 0.08, 0, -1),  5.0, 1.05))
            fs.append(osc.build_analytical_fang((sx * 101.8, yc + sy * 3.4, 172.8 + dz + jdrop), (sx * 0.30, 0, 0.95), 9.4, 1.56, curve_dir=(-sx, 0, 0), curve_amt=1.8))
            fs.append(osc.build_analytical_fang((sx *  92.6, yc + sy * 4.4, 174.0 + dz + jdrop * 0.8), (sx * 0.24, 0, 0.97), 6.5, 1.22))
            fs.append(osc.build_analytical_fang((sx *  84.2, yc + sy * 5.0, 175.8 + dz + jdrop * 0.5), (sx * 0.20, 0, 0.98), 5.2, 1.06))
        return dg.batch_union(fs)

    dragon_r = _add_fangs(d_r_raw, sc_r, +1.0, 0.0,  0.0, -1.8)
    dragon_l = _add_fangs(d_l_raw, sc_l, -1.0, 6.5, -3.8,  2.8)

    claws = osc.load_stl_as_manifold(comp_dir / "v5r7_dragon_claw_pommel.stl")
    gem = dg.revolve_profile_rz([(0, 0), (8.6, 11.0), (15.8, 23.0), (17.0, 31.5), (12.2, 42.0), (0, 49.0)], segs=8)
    col_bot = _chased_dagger_collar(59.0, rx=16.8, ry=14.2, half_h=8.4)
    col_top = _chased_dagger_collar(154.5, rx=19.2, ry=16.2, half_h=8.8)
    tang = dg.revolve_profile_rz([(0, 36), (11.2, 36), (12.4, 208), (0, 208)], segs=24, scale_x=1.0, scale_y=0.72)

    # PROVEN 2–0 WINNER: Taut 34° steep multi-start flat-skived crisscross leather grip (ergonomic swell, ZERO intersection rivets!)
    rx_fn = lambda s: 14.8 + 4.4 * math.sin(math.pi * s) + 1.4 * max(0.0, (s - 0.68) / 0.32)
    ry_fn = lambda s: 12.2 + 3.4 * math.sin(math.pi * s) + 1.0 * max(0.0, (s - 0.68) / 0.32)
    grip = build_taut_skived_leather_grip(64.5, 148.5, rx_fn, ry_fn, style="crisscross", n_turns=1.18, n_starts=3, strap_w=8.4, strap_thk=1.55, seed=11)

    # CONCEPT-EXACT SHARP STEPPED FLAT BEVELED OCTAGONAL BRONZE MEDALLION (deep recessed octagonal groove + crisp bronze centerpiece!)
    zc_hub = 183.0
    hub_outer = dg.revolve_profile_rz([
        (0, -17.6), (21.6, -17.6), (26.6, -12.6),
        (26.6, 12.6), (21.6, 17.6), (0, 17.6),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = dg.revolve_profile_rz([
        (0, 14.0), (18.4, 14.0), (19.6, 21.0), (0, 21.0),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_inner = dg.revolve_profile_rz([
        (0, -18.4), (13.6, -18.4), (16.0, -16.0), (16.0, 16.0), (13.6, 18.4), (0, 18.4),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_orn = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        for sy in (+1.0, -1.0):
            hub_orn.append(_sweep_beveled_ribbon_3d(
                [(15.8 * math.cos(ang), sy * 15.8, zc_hub + 15.8 * math.sin(ang)),
                 (22.2 * math.cos(ang), sy * 17.0, zc_hub + 22.2 * math.sin(ang))],
                [1.8, 1.8], [1.6, 1.6], n_samples=4,
            ))
    hub_shell = dg.batch_union([dg.batch_diff(hub_outer, [hub_rec, dg.mirror_y(hub_rec)]), hub_inner, *hub_orn])
    hub_finial = dg.make_beveled_xz_cutter([(-19.2, 198.0), (19.2, 198.0), (0.0, 232.0)], half_depth_y=12.0, bevel_out=-2.0, bevel_y=2.4)
    finial_rib = _sweep_beveled_ribbon_3d([(0, 11.6, 199.0), (0, 10.8, 215.0), (0, 9.2, 229.0)], [2.6, 2.0, 0.8], [2.2, 1.8, 0.8], n_samples=10)
    hub_finial = dg.batch_union([hub_finial, finial_rib, dg.mirror_y(finial_rib)])

    # SLEEK CHASED FLAT GOTHIC RICASSO V-SCROLLWORK ON STEPPED HOLLOW-GROUND STEEL BLADE (ZERO BULKY CHEVRONS!)
    blade = _build_crisp_dagger_blade_r3(w_fn, z_start=198.0, z_tip=460.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, tang])
    mono = osc.fuse_organic_with_forged_metal(
        [dragon_r, dragon_l, claws],
        [gem, tang, grip, col_bot, col_top, hub_shell, hub_finial, blade],
    )
    parts = {
        "bronze_guard_pommel": ("antique_bronze", bronze_grp, 34.0),
        "dark_leather_grip": ("espresso_leather", grip, 34.0),
        "steel_blade": ("brushed_dark_steel", blade, 16.0),
        "obsidian_gem": ("smoked_quartz", gem, 14.0),
    }
    return mono, parts


# ==============================================================================
# O2 V5_R8: V5_R7 2–0 CHAMPION + SCRATCH-FREE PLANISHED STRIKE FACE + INWARD-FACING
#           CONCEPT WOLF RELIEFS + SLENDER DIAMOND SPIRE + ALL-3 BRAIDED COLLARS!
# ==============================================================================
def _build_slender_diamond_hammer_spike() -> mf.Manifold:
    """Slender, tall, razor-crisp concept-accurate 4-sided hollow-ground Viking spear spire (`Z=612..714`)!"""
    plinth = dg.revolve_profile_rz([(0, 608), (27.0, 608), (27.0, 619), (21.0, 626), (18.5, 631), (0, 631)], segs=4).rotate([0, 0, 45.0])
    zs = np.linspace(626.0, 714.0, 28)
    rings = []
    for z in zs:
        s = (float(z) - 626.0) / 88.0
        # Slight diamond flare at base shoulder (`s=0.14`) tapering razor-slender to Z=714!
        flare = 1.0 + 0.14 * math.exp(-((s - 0.14) / 0.11) ** 2)
        rx = max(0.32, 19.6 * flare * ((1.0 - s) ** 0.96))
        ry = max(0.32, 17.8 * flare * ((1.0 - s) ** 0.96))
        hc = 0.40
        rings.append(np.array([
            ( rx, 0, z), ( rx*hc,  ry*hc, z), (0,  ry, z), (-rx*hc,  ry*hc, z),
            (-rx, 0, z), (-rx*hc, -ry*hc, z), (0, -ry, z), ( rx*hc, -ry*hc, z),
        ], dtype=np.float64))
    return dg.batch_union([plinth, dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="slender_spire")])


def build_o2_v5r8(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. Noble asymmetric V5_R7 direwolf pommel (subtle 3.5° living head cant!) + massive curved fangs!
    w_head = osc.load_stl_as_manifold(comp_dir / "v5r7_fenrir_wolf_pommel.stl")
    w_fangs = []
    for sx in (+1.0, -1.0):
        w_fangs.append(osc.build_analytical_fang((sx * 8.4, -38.0, 53.2), (0, 0.14, -1), 15.2, 2.45, curve_dir=(0, -1, 0), curve_amt=2.2))
        w_fangs.append(osc.build_analytical_fang((sx * 7.2, -34.2, 27.2), (0, -0.10, 1), 12.0, 2.02, curve_dir=(0, -1, 0), curve_amt=1.6))
        for ix in (2.2, 5.0):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -40.2, 52.6), (0, 0.05, -1), 6.2, 1.14))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -35.8, 26.8), (0, -0.05, 1), 5.2, 1.02))
    wolf_pom = dg.batch_union([w_head, *w_fangs]).rotate([0.0, 0.0, 3.5])

    # 2. ALL THREE FINE BRAIDED NORSE BRONZE COLLARS (kills blocky chevron ring — true Viking craft top-to-bottom!)
    col_bot = _true_woven_norse_collar(141.0, rx=25.6, ry=22.4, half_h=12.0, n_waves=5, ribbon_w=3.8, ribbon_thk=2.4)
    col_mid = _true_woven_norse_collar(308.0, rx=27.6, ry=23.8, half_h=16.5, n_waves=5, ribbon_w=4.8, ribbon_thk=2.7)
    col_top = _build_fine_3strand_norse_collar(463.0, rx=28.8, ry=25.0, half_h=19.5)

    # 3. Bold 2.2mm shingled overlapping diagonal Viking leather wrap + crisp split-oak knotted shaft!
    haft_core = dg.revolve_profile_rz([(0, 108), (23.6, 108), (23.6, 495), (0, 495)], segs=36, scale_x=1.0, scale_y=0.88)
    grip_wrap = osc.load_stl_as_manifold(comp_dir / "v5r7_o2_leather_grip.stl", keep_largest=True)
    oak_mid = osc.load_stl_as_manifold(comp_dir / "v5r7_o2_oak_shaft.stl", keep_largest=True)

    # 4. SCRATCH-FREE PLANISHED FORGED HAMMER STEEL + SLENDER ANALYTICAL SPIRE + INWARD-FACING CONCEPT WOLF RELIEFS!!
    zc_h = 551.0
    steel_orn, bronze_orn = [], []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p, 510), (x1_p, 493), (x1_p, 609), (x0_p, 592)] if sx > 0 else [(x1_p, 510), (x0_p, 493), (x0_p, 609), (x1_p, 592)]
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        for sy in (+1.0, -1.0):
            steel_orn.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.2, sy=sy, dimple_depth_mm=1.25, cell_mm=8.5, step_mm=3.2, seed=int(51 + sx * 3 + sy)))
            pts_f = [(x0_p - 1.2 * sx, sy * 47.4, 508.5), (x1_p + 1.2 * sx, sy * 47.4, 491.5), (x1_p + 1.2 * sx, sy * 47.4, 610.5), (x0_p - 1.2 * sx, sy * 47.4, 593.5)]
            pts_f2 = [(x0_p + 2.2 * sx, sy * 45.6, 512.0), (x1_p - 2.2 * sx, sy * 45.6, 495.5), (x1_p - 2.2 * sx, sy * 45.6, 606.5), (x0_p + 2.2 * sx, sy * 45.6, 590.0)]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i + 1) % 4]], [3.0, 3.0], [2.6, 2.6], n_samples=4))
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f2[e_i], pts_f2[(e_i + 1) % 4]], [1.8, 1.8], [1.6, 1.6], n_samples=4))
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.8, xb1 - 1.8, z_center=zc_h, half_h=55.2, y_base=44.55, sy=sy,
                n_strands=3, n_cycles=1.8, weave_amp_mm=2.6, ribbon_w=4.8, ribbon_thk=3.6,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 3.0 * sx, 513.5), (x1_p - 3.0 * sx, 497.5), (x1_p - 3.0 * sx, 604.5), (x0_p + 3.0 * sx, 588.5)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 47.8, rz, sy=sy, radius=3.3, height=2.9, segs=10))

    forged_block = osc.load_stl_as_manifold(comp_dir / "v5r8_forged_hammer_steel.stl", keep_largest=True)
    crisp_spike = _build_slender_diamond_hammer_spike()

    # FLIP TWIN HAMMER-HEAD WOLF RELIEFS **INWARD** SNARLING TOWARD CENTER SPINE (1-TO-1 CONCEPT MATCH!!)
    w_med_raw = osc.load_stl_as_manifold(comp_dir / "v5r7_wolf_cheek_medallion.stl")
    # Original right medallion spans X≈19..82 pointing +X; mirror around X=51 so right panel wolf snarls INWARD (-X) toward spine!
    w_med_inward_r = dg.mirror_x(w_med_raw.translate([-50.5, 0.0, 0.0])).translate([51.0, 0.0, 0.0])
    wolf_meds = [
        w_med_inward_r,
        dg.mirror_x(w_med_inward_r),
        dg.mirror_y(w_med_inward_r),
        dg.mirror_x(dg.mirror_y(w_med_inward_r)),
    ]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal(
        [wolf_pom, *wolf_meds, forged_block, grip_wrap, oak_mid],
        [crisp_spike, col_bot, col_mid, col_top, haft_core, *steel_orn, *bronze_orn],
    )
    parts = {
        "forged_steel_head": ("brushed_dark_steel", dg.batch_union([forged_block, *steel_orn]), 26.0),
        "crisp_steel_spike": ("brushed_dark_steel", crisp_spike, 14.0),
        "bronze_wolf_fittings": ("norse_pewter_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_oak", dg.batch_union([haft_core, oak_mid]), 36.0),
        "dark_leather_grip": ("charcoal_leather", grip_wrap, 36.0),
    }
    return mono, parts


# ==============================================================================
# O3 V5_R8: V5_R7 FULL-DEPTH `82mm` STAG SKULL + V5_R8 HEAVY RUGGED PEARLED ANTLERS
#           + V5_R8 SUBSTANTIAL OPEN-FACE GNARLED VINES + LUMINOUS EMERALD CRYSTAL
#           + V5_R6 2–0 WINNING ARCHED GOTHIC-DRUID FERRULE & 34° CRISSCROSS GRIP!
# ==============================================================================
def build_o3_v5r8(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    skull = osc.load_stl_as_manifold(comp_dir / "v5r7_stag_skull.stl", keep_largest=True)
    antlers = osc.load_stl_as_manifold(comp_dir / "v5r8_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v5r8_druid_vines.stl", keep_largest=False)

    # Crisp split-oak knotted shaft (`V5_R7`) + proven 2–0 winning 34° steep crisscross leather grip (`V5_R6`, NO rivets!)
    oak = osc.load_stl_as_manifold(comp_dir / "v5r7_o3_oak_shaft.stl", keep_largest=True)
    leather = build_taut_skived_leather_grip(
        22.0, 92.0,
        rx_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        ry_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        style="crisscross", n_turns=0.92, n_starts=3, strap_w=9.0, strap_thk=1.60, seed=41,
    )

    # Proven 2–0 winning sleek arched Gothic-Druid fluted bronze ferrule collar (`V5_R6`)!
    ferrule_and_cradle = _build_forged_octagonal_druid_ferrule()

    # Luminous double-terminated emerald quartz crystal anchored inside calyx w/ 100% OPEN FRONT FACETS!
    crystal = dg.revolve_profile_rz([(0, 340), (14.2, 362), (17.2, 374), (17.0, 412), (13.8, 424), (0, 446)], segs=6)

    bronze_grp = dg.batch_union([ferrule_and_cradle, vines])
    mono = osc.fuse_organic_with_forged_metal(
        [skull, antlers, vines, oak],
        [leather, ferrule_and_cradle, crystal],
    )
    parts = {
        "aged_bone_skull_antlers": ("aged_bone", dg.batch_union([skull, antlers]), 38.0),
        "bronze_cuff_vines": ("antique_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_oak", oak, 36.0),
        "dark_leather_grip": ("espresso_leather", leather, 34.0),
        "emerald_crystal": ("emerald_gem", crystal, 12.0),
    }
    return mono, parts


if __name__ == "__main__":
    p = get_v5_paths()
    cdir = p["components"]
    raw_block = cdir / "_raw_hammer_block_nospike_r7.stl"
    if not raw_block.is_file():
        _export_raw_hammer_block_no_spike(raw_block)

    # 1. Run lightweight Blender V5_R8 synthesis (scratch-free forged hammer steel + rugged pearled antlers + open-face gnarled vines!)
    sp = cdir / "_v5r8_driver.py"
    sp.write_text(_blender_r8_source(), encoding="utf-8")
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--",
         json.dumps({"out_dir": str(cdir), "raw_steel_stl": str(raw_block)})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V5_R8 Blender failed:\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
    print(f"[V5_R8_BLENDER] Built clean steel + rugged antlers + open-face gnarled vines in {time.perf_counter()-t0:.1f}s")

    # 2. Build, 100%-watertight QA-verify, render 44-sample Cycles OPTIX & CV!
    results = run_v5_round(
        cand_id="V5_R8",
        samples=44,
        build_overrides={
            "O1_Dragon_Crossguard_Dagger": build_o1_v5r8,
            "O2_Wolf_Pommel_Norse_Hammer": build_o2_v5r8,
            "O3_Antler_Bone_Druid_Staff_Head": build_o3_v5r8,
        },
    )

    # 3. Compose Blind Shuffled A/B Showdowns (`PrevChamp vs V5_R8` AND `V4_R8 vs V5_R8`!)
    prev_champ = {
        "O1_Dragon_Crossguard_Dagger": "V5_R6",
        "O2_Wolf_Pommel_Norse_Hammer": "V5_R7",
        "O3_Antler_Bone_Druid_Staff_Head": "V5_R6",
    }
    for idx, aid in enumerate(results.keys()):
        r8_plate = Path(results[aid]["standalone_plate"])
        pc_id = prev_champ[aid]
        pc_plate = p["props"] / aid / pc_id / f"{aid}_{pc_id}_StandalonePlate.png"
        v4_plate = p["v4_props"] / aid / "V4_R8" / f"{aid}_V4_R8_StandalonePlate.png"
        if pc_plate.is_file():
            compose_blind_ab_sheet(
                pc_plate, r8_plate,
                p["ab"] / f"{aid}_{pc_id}_vs_V5R8_BlindAB.jpg",
                p["ab"] / f"{aid}_{pc_id}_vs_V5R8_key.json",
                pc_id, "V5_R8", seed=1610 + idx,
            )
        if v4_plate.is_file():
            compose_blind_ab_sheet(
                v4_plate, r8_plate,
                p["ab"] / f"{aid}_V4_vs_V5R8_BlindAB.jpg",
                p["ab"] / f"{aid}_V4_vs_V5R8_key.json",
                "V4_R8", "V5_R8", seed=1710 + idx,
            )
    print("[V5_R8_SYNTHESIS] COMPLETE!")
