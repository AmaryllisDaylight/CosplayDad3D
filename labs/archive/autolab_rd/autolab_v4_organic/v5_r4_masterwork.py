#!/usr/bin/env python3
"""
AutoLab V5 Round 4 (`V5_R4`) — Weta 1:4 Polystone Masterwork Sculpt & Hybrid Foundry
====================================================================================
Implements the exact **Resolution-Matched Post-Voxel Sculpting Law (`1.5–3.0 mm` bold
clay relief)** synthesized from both Flash and Senior Pro blind audits of `V5_R2/V5_R3`:

  1. **`O1_Dragon_Crossguard_Dagger` (`V5_R4`)**:
     - Graceful S-arched serpentine necks (subtly asymmetric L/R!) with **RAZOR-DEEP
       `2.4 mm` POST-VOXEL domain-warped biologically size-graded scales** (heavy
       `10.5 mm` collar plates -> sinuous muscle-following neck shingles -> fine `3.4 mm`
       cheek/jaw scales + wide ventral throat scutes — combines `V5_R2`'s crisp shadow
       troughs with `V5_R3`'s graceful S-arch, ZERO uniform grid!).
     - Bold stepped domed faceted octagonal hub centerpiece + deeper `1.8 mm` chased
       Baroque acanthus ricasso scrolls + organically creased & folded leather grip!
  2. **`O2_Wolf_Pommel_Norse_Hammer` (`V5_R4`)**:
     - **Shaggy flowing S-curved Fenrir wolf mane** sweeping backward & down over a full
       360° muscular neck bust (kills radial starburst pinecone spikes!), carved post-voxel
       at `0.44 mm` with bold `1.8 mm` wavy chiseled hair-strand channels, crisp eyelids,
       sculpted nostril cartilage, & deep hollowed gumline!
     - **TRUE BLACKSMITH-FACETED HAMMER STEEL** (`1.6 mm` broad Voronoi hammer-peen facets
       + `3.2 mm` chiseled rim battle-nicks clearly visible in `FRONT` AND `SIDE 74°` CLAY!)
     - Keeps `V5_R3`'s Pro-winning 2-strand woven Norse shaft collars & 3-strand Borre
       interlace panels + organically creased/tucked leather grip!
  3. **`O3_Antler_Bone_Druid_Staff_Head` (`V5_R4`)**:
     - **GAUNT, ELONGATED MUSEUM CERVID SKULL (`H/W ≈ 2.15`, `166 mm` tall x `78 mm` wide!)**
       matching the concept's noble slender deer skull (kills short chubby cranium!) with
       deeper undercut hollow orbits & zygomatic arches, bold `2.2 mm` jagged raised-lip
       cranial sutures, deeply sunken preorbital lacrimal fossae, & weathered bone pitting!
     - **BOLDLY ASYMMETRIC, HEAVILY FLUTED & PEARLED ANTLERS** (`2.8 mm` longitudinal
       vascular bone flutes + `2.2 mm` lower-beam knobby bone pearling + extra crown tine
       & 15° brow/outer sweep asymmetry — kills mirror-twin tubes!).
     - **THICK GNARLED DOUBLE-HELIX LIVING ROOT-BRONZE VINES** (`4.0–7.2 mm` gnarled woody
       branches wrapping physically AROUND the antler beams with bark knots & firm root
       clasps gripping the slender elongated emerald crystal!).
     - Keeps `V5_R3`'s sleek incised forged Druid bronze ferrule collar + organically
       creased leather wrap!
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
from v4_r6_museum_reborn import _oct_ring_x
from v4_r7_bespoke import _build_crisp_forged_strike_face_r7
from v5_foundry import (
    _chased_dagger_collar,
    _sweep_beveled_ribbon_3d,
    _write_raw_stl,
    compose_blind_ab_sheet,
    get_v5_paths,
    run_v5_round,
)
from v5_r3_foundry import _true_woven_norse_collar


# ==============================================================================
# HEADLESS BLENDER 5.2 V5_R4 MASTERWORK SCULPT KERNEL
# ==============================================================================
def _blender_r4_source() -> str:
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

def voxel_weld_and_decimate(objs, voxel_mm, smooth_iters=2, target_tris=88000, post_sculpt_fn=None):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    rem = obj.modifiers.new("Remesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = float(voxel_mm); rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    if smooth_iters > 0:
        sm = obj.modifiers.new("Fair", "CORRECTIVE_SMOOTH"); sm.factor = 0.38; sm.iterations = int(smooth_iters); sm.smooth_type = "LENGTH_WEIGHTED"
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

def voronoi_peen_3d(V, cell_mm=16.0, seed=42):
    """Exact 3D cellular Voronoi hammer-peen facet dish distance (broad real blacksmith hammer blows!)."""
    rng = np.random.default_rng(seed)
    P = V / float(cell_mm)
    I = np.floor(P).astype(np.int64)
    d1 = np.full(len(V), 1e9, dtype=np.float64)
    d2 = np.full(len(V), 1e9, dtype=np.float64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = I + np.array([dx, dy, dz], dtype=np.int64)
                # Fast deterministic vector hash -> jittered cell center in [0.15, 0.85]
                h1 = np.sin(c[:,0]*127.1 + c[:,1]*311.7 + c[:,2]*74.7 + seed) * 43758.5453
                h2 = np.sin(c[:,0]*269.5 + c[:,1]*183.3 + c[:,2]*246.1 + seed*1.7) * 43758.5453
                h3 = np.sin(c[:,0]*419.2 + c[:,1]*371.9 + c[:,2]*128.5 + seed*2.3) * 43758.5453
                jx = 0.15 + 0.70*(h1 - np.floor(h1))
                jy = 0.15 + 0.70*(h2 - np.floor(h2))
                jz = 0.15 + 0.70*(h3 - np.floor(h3))
                diff = P - (c + np.column_stack([jx, jy, jz]))
                dist = np.sqrt(np.sum(diff*diff, axis=1))
                m1 = dist < d1
                d2 = np.where(m1, d1, np.minimum(d2, dist))
                d1 = np.where(m1, dist, d1)
    # Concave blacksmith hammer-peen facet dish (sharp subtle ridge between broad flat hammer blows!)
    return (d1 * d1) - 0.35

def make_spline_tube_obj(name, ctrl_pts, ctrl_rads, n_rings=24, k_circ=16, sy_scale=1.0,
                         crease_top=False, flute_n=0, flute_amp=0.0, twist_turns=0.0,
                         rib_amp=0.0, rib_freq=0.0, gnarled_amp=0.0, seed=1.0, subsurf_lvl=2):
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
            env = min(1.0, max(0.25, s / 0.07)) * min(1.0, (1.0 - s) / 0.10)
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
                       strand_grooves=3, groove_depth=0.28, subsurf_lvl=2, crease_val=0.36):
    C = catmull_rom(ctrl_pts, n_rings)
    W = np.maximum(0.22, catmull_rom(np.asarray(widths, dtype=np.float64)[:, None], n_rings)[:, 0])
    H = np.maximum(0.22, catmull_rom(np.asarray(thicks, dtype=np.float64)[:, None], n_rings)[:, 0])
    Kref = np.asarray(keel_dir, dtype=np.float64); Kref /= max(1e-9, np.linalg.norm(Kref))
    K = 20; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    prof_u = np.cos(ths); st = np.sin(ths)
    prof_v = np.where(st >= 0, np.maximum(0.0, st)**0.84, -0.62 * (np.abs(st)**0.88))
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


# ==============================================================================
# 1. V5_R4 DRAGON HEADS (RIGHT & SUBTLY ASYMMETRIC LEFT!)
#    S-arched serpentine necks + RAZOR-DEEP 2.4mm POST-VOXEL DOMAIN-WARPED
#    BIOLOGICALLY SIZE-GRADED SCALES (giant collar plates -> fine cheek scales +
#    smooth ventral belly scutes!) — BEST OF V5_R2 CRISP TROUGHS + V5_R3 S-ARCH!
# ==============================================================================
def build_dragon_head_v5r4(out_stl, side_sign=1.0, seed=1):
    clear_scene()
    objs = []
    dz_a = 0.0 if side_sign > 0 else 1.5
    # Graceful serpentine S-arch leaving hub (Z=182) -> gentle dip (178.8) -> sweeping rise into fierce head (193.2)!
    neck_stations = [
        ( 10.0, 182.0, 16.5, 16.4, 14.8, 0.08, 0.00),
        ( 23.0, 178.8, 15.8, 15.6, 14.2, 0.10, 0.04),
        ( 37.5, 181.4, 14.8, 14.6, 13.0, 0.15, 0.08),
        ( 52.5, 187.8 + dz_a*0.4, 13.8, 13.8, 11.4, 0.24, 0.12),
        ( 65.5, 192.2 + dz_a*0.7, 15.2, 13.6,  9.4, 0.36, 0.18),
        ( 75.5, 193.4 + dz_a*0.9, 13.0, 12.8,  7.2, 0.44, 0.26),
        ( 86.0, 192.4 + dz_a*1.0, 11.2, 10.4,  6.2, 0.46, 0.18),
        ( 96.0, 191.2 + dz_a*1.0,  9.8,  8.8,  5.6, 0.44, 0.10),
        (104.8, 190.2 + dz_a*0.9,  8.0,  7.6,  5.2, 0.34, 0.04),
        (109.4, 186.6 + dz_a*0.8,  4.4,  4.6,  4.2, 0.14, 0.00),
    ]
    K = 28; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = []
    for (x, zc, ry, rzt, rzb, bflat, ctuck) in neck_stations:
        pts = []
        for th in ths:
            ct, st = math.cos(th), math.sin(th); r_y = ry * ct
            if st >= 0:
                r_z = rzt * (st ** (0.85 - 0.15*bflat)) * (1.0 + bflat*0.46*math.exp(-(((abs(ct)-0.72)/0.20)**2)))
                if abs(ct) < 0.48 and x > 63.0: r_z *= (1.0 - 0.12*(1.0 - (abs(ct)/0.48)**2))
            else:
                r_z = -rzb * (abs(st)**0.90)
                if x > 74.0: r_y *= (1.0 + 0.11*math.exp(-(((st+0.35)/0.30)**2)) - ctuck*0.6*(abs(st)**2))
                else: r_y *= (1.0 - ctuck*(abs(st)**2))
            pts.append((x, r_y, zc + r_z))
        rings.append(np.asarray(pts))
    bm_s = bmesh.new(); loft_quad_rings_bmesh(bm_s, rings, cap_start=True, cap_end=True, crease_indices=[3,7,11], crease_val=0.58)
    so = create_mesh_obj("DragonSkull", bm_s); apply_subsurf(so, 2); objs.append(so)

    h_lift = 0.0 if side_sign > 0 else 2.2
    for sy in (+1.0, -1.0):
        objs.append(make_spline_tube_obj(
            f"MainHorn_{sy}",
            [(85.0, sy*7.2, 196.2+dz_a), (74.5, sy*12.2, 201.4+dz_a), (61.5, sy*12.8, 207.8+dz_a),
             (49.5, sy*11.2, 215.6+h_lift*0.5), (39.5, sy*8.5, 224.2+h_lift*0.8), (32.5, sy*5.8, 231.5+h_lift)],
            [3.2, 5.4, 5.0, 3.8, 2.2, 0.60], n_rings=28, k_circ=16, sy_scale=0.86, crease_top=True, rib_amp=0.68, rib_freq=11.0, subsurf_lvl=2,
        ))
        objs.append(make_spline_tube_obj(
            f"SecHorn_{sy}",
            [(67.5, sy*10.5, 194.6+dz_a), (56.0, sy*13.0, 201.2+dz_a), (46.0, sy*11.8, 209.2+h_lift*0.5), (38.8, sy*9.2, 216.2+h_lift*0.7)],
            [4.0, 3.3, 2.1, 0.55], n_rings=18, k_circ=14, rib_amp=0.40, rib_freq=7.0, subsurf_lvl=2,
        ))
        objs.append(make_sculpted_tuft(f"UpperLid_{sy}", [(85.0,sy*9.8,195.0+dz_a),(78.0,sy*13.0,198.2+dz_a),(71.5,sy*12.6,197.0+dz_a)], [3.2,4.2,3.2],[2.8,3.8,2.6], keel_dir=(0,sy*0.85,0.52), n_rings=10, strand_grooves=0))
        objs.append(make_sculpted_tuft(f"LowerLid_{sy}", [(83.5,sy*9.8,191.2+dz_a),(77.5,sy*12.2,189.8+dz_a),(71.5,sy*12.4,191.4+dz_a)], [2.4,3.0,2.6],[2.2,2.6,2.2], keel_dir=(0,sy*0.92,-0.35), n_rings=10, strand_grooves=0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(77.2, sy*10.0, 193.8+dz_a))
        ey = bpy.context.active_object; ey.scale = (3.6, 2.5, 2.3); objs.append(ey)
        objs.append(make_sculpted_tuft(f"NostrilHood_{sy}", [(97.5,sy*6.8,193.8+dz_a),(103.0,sy*7.4,194.2+dz_a),(107.0,sy*5.4,191.8+dz_a)], [3.4,3.6,2.0],[3.2,3.6,2.0], keel_dir=(0.1,sy*0.85,0.5), n_rings=10, strand_grooves=0))
        for ri, (pts, ws) in enumerate([
            ([(68.0,sy*11.2,191.0+dz_a),(57.0,sy*13.8,190.2+dz_a),(46.2,sy*12.0,191.4+dz_a)], [4.2,3.2,0.55]),
            ([(68.5,sy*11.0,186.0+dz_a),(56.5,sy*13.6,182.2+dz_a),(45.8,sy*11.8,179.8+dz_a)], [4.5,3.4,0.55]),
            ([(68.0,sy*10.2,180.5+dz_a),(57.5,sy*12.2,174.0+dz_a),(47.8,sy*10.2,170.0+dz_a)], [4.2,3.0,0.55]),
            ([(69.0,sy* 8.4,175.2+dz_a),(61.0,sy* 9.8,168.0+dz_a),(53.8,sy* 8.0,163.8+dz_a)], [3.6,2.5,0.50]),
        ]):
            objs.append(make_sculpted_tuft(f"CheekRuff_{sy}_{ri}", pts, ws, [w*0.72 for w in ws], keel_dir=(0,sy,0), n_rings=10, strand_grooves=0, crease_val=0.65))
        objs.append(make_spline_tube_obj(f"JawMuscle_{sy}", [(61.0,sy*9.8,186.5+dz_a),(67.5,sy*8.5,179.2+dz_a),(74.5,sy*6.6,172.8+dz_a)], [5.8,4.8,3.8], n_rings=10, k_circ=12, subsurf_lvl=1))

    objs.append(make_spline_tube_obj("LowerMandible", [(54.0,0,180.2+dz_a),(66.0,0,173.8+dz_a),(80.0,0,169.2+dz_a),(93.5,0,168.6+dz_a),(100.5,0,172.2+dz_a)], [11.4,9.2,7.2,5.4,2.6], n_rings=20, k_circ=18, sy_scale=0.76, subsurf_lvl=2))
    objs.append(make_sculpted_tuft("ChinSpur1", [(88,0,167.4+dz_a),(83,0,161.2+dz_a),(77.5,0,158+dz_a)], [3.6,2.5,0.55],[4.2,2.8,0.55], keel_dir=(0.85,0,-0.52), n_rings=8, strand_grooves=0))
    objs.append(make_sculpted_tuft("ChinSpur2", [(76,0,168.8+dz_a),(71.5,0,163.4+dz_a),(66.5,0,160.8+dz_a)], [3.2,2.2,0.50],[3.6,2.4,0.50], keel_dir=(0.85,0,-0.52), n_rings=8, strand_grooves=0))
    for idx_s, (sx, sz, ex, ez, w0) in enumerate([
        (100.5,194+dz_a,103.5,197.8+dz_a,2.0),(69,198.6+dz_a,59,206+dz_a,3.0),(55,195.8+dz_a,44.5,203.2+dz_a,3.4),(41,191.5,31,198,3.2),(27,190.2,18.5,195.5,2.8)
    ]):
        objs.append(make_sculpted_tuft(f"DorsalCrest_{idx_s}", [(sx,0,sz),(0.5*(sx+ex),0,0.5*(sz+ez)+1),(ex,0,ez)], [w0,w0*0.65,0.5],[w0*1.15,w0*0.75,0.5], keel_dir=(0.65,0,0.76), n_rings=8, strand_grooves=0))

    # POST-VOXEL RAZOR-CRISP DOMAIN-WARPED BIOLOGICALLY SIZE-GRADED REPTILE SCALE SCULPT (2.4mm deep shadow troughs!)
    neck_xs = np.array([10.0, 23.0, 37.5, 52.5, 65.5, 75.5])
    neck_zs = np.array([182.0, 178.8, 181.4, 187.8+dz_a*0.4, 192.2+dz_a*0.7, 193.4+dz_a*0.9])

    def micro_sculpt_dragon_r4(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        absY = np.abs(Y)
        disp = np.zeros(len(V), dtype=np.float64)

        d_nos = np.sqrt(((X - 103.8)/2.4)**2 + ((absY - 5.2)/2.2)**2 + ((Z - (191.8+dz_a))/1.8)**2)
        disp -= 3.4 * np.exp(-((d_nos / 0.85)**2.4))
        m_mouth = (X > 72.0) & (X < 105.0) & (absY < 7.8)
        if np.any(m_mouth):
            zm = (181.5 + dz_a) - 0.08 * (X[m_mouth] - 72.0)
            disp[m_mouth] -= 3.8 * np.exp(-((np.abs(Z[m_mouth] - zm) / 3.8)**2.4)) * np.clip((X[m_mouth] - 72.0)/7.0, 0, 1)

        d_eye = np.sqrt(((X - 77.2)/7.2)**2 + ((absY - 10.6)/6.2)**2 + ((Z - (193.8+dz_a))/5.0)**2)
        # BIOLOGICAL SIZE-GRADED DOMAIN-WARPED KITE SCALES ALONG S-NECK (`X=11..74`)!
        # Pitch shrinks smoothly 2.6x from giant armored collar plates (10.5mm) -> fine cheek scales (4.0mm),
        # PLUS organic FBM domain-warping so scales bend around neck muscles instead of forming a CAD grid!
        m_neck = (X >= 11.0) & (X <= 74.0)
        if np.any(m_neck):
            xn, yn, zn = X[m_neck], Y[m_neck], Z[m_neck]
            nz_c = np.interp(xn, neck_xs, neck_zs)
            ang = np.arctan2(zn - nz_c, yn)
            t_g = np.clip((xn - 11.0) / 63.0, 0.0, 1.0)
            # Non-linear cumulative scale coordinate (exact biological size gradient 10.5mm -> 4.2mm!)
            s_grad = (xn - 11.0) / (10.5 - 5.2 * (t_g ** 0.85))
            # Organic domain warp following neck curvature & sternocleidomastoid muscle bulge!
            warp_u = 0.28 * fbm3(xn, yn, zn, f0=0.07, seed=float(seed)) + 0.22 * np.sin(2.0 * ang)
            warp_v = 0.24 * fbm3(xn, yn, zn, f0=0.08, seed=float(seed + 5))
            u_sc = s_grad + warp_u
            v_sc = (ang / (2.0 * math.pi)) * (8.5 + 6.5 * t_g) + warp_v
            a1 = (u_sc + v_sc) % 1.0; a2 = (u_sc - v_sc) % 1.0
            s_edge = np.minimum(np.minimum(a1, 1.0 - a1), np.minimum(a2, 1.0 - a2)) * 2.0
            ramp = np.clip(1.0 - 0.52 * (a1 + a2), 0.0, 1.0)
            # Crisp raised rearward-pointing kite scale plate + DEEP 1.55mm shadow trough between plates!
            tile_h = (0.32 + 0.68 * (ramp ** 0.70)) * (s_edge ** 0.30)
            groove = np.exp(-((s_edge / 0.16)**2))
            # Wide smooth horizontal ventral belly throat armor scutes underneath (`sin(ang) < -0.58`)!
            is_belly = np.clip((-np.sin(ang) - 0.56) / 0.24, 0.0, 1.0)
            b_ph = (s_grad * 1.15) % 1.0
            belly_h = (0.25 + 0.75 * (1.0 - b_ph)) - 1.15 * np.exp(-((np.minimum(b_ph, 1.0 - b_ph)/0.11)**2))
            # Diagonal cervical sternocleidomastoid muscle swell underneath scales!
            muscle = 1.45 * np.exp(-(((zn - (nz_c - 3.5)) / 6.5)**2)) * np.clip(np.abs(yn) / 10.0, 0, 1)

            env = np.clip((xn - 11.0)/3.0, 0, 1) * np.clip((74.0 - xn)/9.0, 0, 1)
            eye_clr = np.clip((d_eye[m_neck] - 1.12)/0.32, 0, 1)
            amp = 2.35 * (1.0 - 0.42 * t_g)
            sc_val = (1.0 - is_belly) * (amp * tile_h - 1.48 * (1.0 - 0.30*t_g) * groove) + is_belly * (1.65 * belly_h)
            disp[m_neck] += env * eye_clr * (sc_val + muscle)

        # Bold polygonal armored snout scutes & ferocious lip creases (`X > 73`)!
        m_sn = (X > 73.0) & (X < 107.0) & (Z > 183.0)
        if np.any(m_sn):
            e_clr = np.clip((d_eye[m_sn] - 1.02)/0.32, 0, 1)
            u_sn = (X[m_sn] - 73.0) / 5.6 + 0.18 * fbm3(X[m_sn], Y[m_sn], Z[m_sn], f0=0.09, seed=float(seed+2))
            v_sn = Y[m_sn] / 5.4
            a1 = (u_sn + 0.5*v_sn) % 1.0; a2 = (u_sn - 0.5*v_sn) % 1.0
            se = np.minimum(np.minimum(a1, 1.0-a1), np.minimum(a2, 1.0-a2)) * 2.0
            plate = (0.95*(se**0.34) - 0.80*np.exp(-((se/0.15)**2))) * np.clip((106.0 - X[m_sn])/6.0, 0, 1)
            wr = -0.58 * np.exp(-((np.sin(0.60*X[m_sn] + 0.18*Z[m_sn])/0.24)**2)) * np.clip((absY[m_sn] - 3.5)/3.5, 0, 1)
            disp[m_sn] += e_clr * (plate + wr)

        set_verts(obj, V + N * disp[:, None])

    hero = voxel_weld_and_decimate(objs, voxel_mm=0.38, smooth_iters=2, target_tris=82000, post_sculpt_fn=micro_sculpt_dragon_r4)
    if side_sign < 0:
        V, _ = get_verts_normals(hero); V[:, 0] = -V[:, 0]; set_verts(hero, V)
        bm_f = bmesh.new(); bm_f.from_mesh(hero.data)
        bmesh.ops.reverse_faces(bm_f, faces=bm_f.faces); bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        bm_f.to_mesh(hero.data); bm_f.free()
    export_stl(hero, out_stl)


# ==============================================================================
# 2. V5_R4 FLOWING SHAGGY ASYMMETRIC FENRIR WOLF POMMEL (`0.44mm` MULTIRES!)
#    KILLS radial starburst pinecone spikes! Swept-back overlapping S-curved mane
#    waves + bold 1.8mm chiseled post-voxel wavy hair channels + full 360° bust!
# ==============================================================================
def build_fenrir_wolf_v5r4(out_pommel_stl):
    clear_scene()
    rng = np.random.default_rng(91)
    objs = []

    # Thick-necked full 360° muscular wolf bust extending cleanly into Z=138 braided collar!
    skull_rings = [
        (138.0, 23.0, 19.5, 21.5,  1.0),
        (126.0, 28.0, 22.0, 27.0,  2.5),
        (110.0, 35.0, 24.5, 32.0,  2.0),
        ( 94.0, 39.5, 28.0, 32.5,  0.5),
        ( 76.0, 38.0, 27.5, 30.5, -0.5),
        ( 58.0, 29.5, 24.5, 25.5, -1.5),
        ( 38.0, 21.0, 18.5, 19.5, -1.0),
        ( 18.0, 14.5, 13.5, 13.5,  0.0),
        (  3.0,  5.0,  5.5,  5.0,  1.0),
    ]
    K = 26; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    rings = [np.asarray([(rx*math.cos(th), ys - ryf*(abs(math.sin(th))**0.92) if math.sin(th)<0 else ys + ryb*(math.sin(th)**0.94), z) for th in ths]) for (z,rx,ryf,ryb,ys) in skull_rings]
    bm = bmesh.new(); loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True)
    sk = create_mesh_obj("WolfBustCore", bm); apply_subsurf(sk, 2); objs.append(sk)

    # Sleek forward-projecting canine muzzle + hinged snarling lower jaw!
    snout_st = [(-16,74.5,18,14.5,12.2),(-28,69.5,15,11,9.8),(-39.5,64.5,12.2,8.6,7.8),(-47.2,61.6,9.6,6.4,5.6),(-51.0,60.4,5.8,4.0,3.6)]
    sn_rings = [np.asarray([(rx*math.cos(th), y, zc + (rzt*(math.sin(th)**0.80)*(1-0.14*(math.cos(th)**2)) if math.sin(th)>=0 else -rzb*(abs(math.sin(th))**0.90))) for th in ths]) for (y,zc,rx,rzt,rzb) in snout_st]
    bm_sn = bmesh.new(); loft_quad_rings_bmesh(bm_sn, sn_rings, cap_start=True, cap_end=True, crease_indices=[4,7,10], crease_val=0.45)
    sn_o = create_mesh_obj("WolfMuzzle", bm_sn); apply_subsurf(sn_o, 2); objs.append(sn_o)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(0,-21,94))
    fb = bpy.context.active_object; fb.scale = (23, 14, 13.5); objs.append(fb)
    objs.append(make_spline_tube_obj("LowerWolfJaw", [(0,-10,34),(0,-24,26.5),(0,-35,24.5),(0,-39.5,28)], [14.2,11.8,9.4,5.2], n_rings=16, k_circ=16, sy_scale=0.68, subsurf_lvl=2))
    objs.append(make_sculpted_tuft("ChinBeard", [(0,-22,24),(0.7,-19,11.5),(-0.9,-10,0)], [12.5,8.6,1.6],[8.5,6.0,1.3], keel_dir=(0,-1,0), n_rings=12, strand_grooves=3, groove_depth=0.30, crease_val=0.25))

    for sx in (+1.0, -1.0):
        as_z = 0.0 if sx > 0 else 1.8
        objs.append(make_sculpted_tuft(f"Ear_{sx}", [(sx*21,1,102),(sx*31.8,-3.5,123.5+as_z*0.5),(sx*41.2,-5.5,145.5+as_z)], [14.8,10.5,1.2],[9.5,6.2,1.0], keel_dir=(sx*0.22,-0.96,0.08), n_rings=14, strand_grooves=0, crease_val=0.62))
        objs.append(make_sculpted_tuft(f"VBrow_{sx}", [(sx*3,-30.5,81),(sx*14.5,-33.2,90),(sx*26.5,-24.5,93.8),(sx*34.5,-12,87)], [5.4,7.2,6.4,3.8],[5.8,7.6,6.0,3.4], keel_dir=(0,-0.88,0.46), n_rings=14, strand_grooves=2, groove_depth=0.18, crease_val=0.30))
        objs.append(make_sculpted_tuft(f"WolfLowLid_{sx}", [(sx*9,-30.8,76.5),(sx*17.2,-28.2,77.2),(sx*24,-22.2,81.8)], [3.0,3.6,2.8],[2.8,3.2,2.4], keel_dir=(sx*0.3,-0.92,-0.22), n_rings=10, strand_grooves=0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(sx*16.0,-26.8,81.8))
        we = bpy.context.active_object; we.scale = (5.0, 4.0, 2.9); we.rotation_euler = (0, math.radians(sx*24), math.radians(sx*-20)); objs.append(we)
        objs.append(make_sculpted_tuft(f"SnarlLip_{sx}", [(sx*6,-45.5,56.8),(sx*12.5,-38.5,54),(sx*18.5,-24.5,48.5)], [4.5,5.2,4.4],[4.5,5.0,4.0], keel_dir=(sx*0.45,-0.88,0.10), n_rings=12, strand_grooves=0))
        objs.append(make_spline_tube_obj(f"CheekMuscle_{sx}", [(sx*20,-14,54),(sx*15.5,-20,38),(sx*11.5,-28,27)], [6.2,5.4,4.5], n_rings=10, k_circ=12, subsurf_lvl=1))

        # SHAGGY DOWNWARD-AND-BACKWARD FLOWING OVERLAPPING MANE WAVES (ZERO radial pinecone spikes!)
        # Notice how tips sweep GRACEFULLY DOWNWARD (`Z_end` drops 18-30mm!) and hug back toward the neck!
        shag_locks = [
            ([(24,-10,96), (40,-4,88), (50, 6,72)], [12.5, 9.8, 1.8], [8.8, 6.8, 1.4], (0.28,-0.94,0.12)),
            ([(27,-12,84), (46,-5,72), (55, 5,50)], [13.5,10.5, 2.0], [9.4, 7.2, 1.5], (0.28,-0.94,0.12)),
            ([(25,-12,70), (42,-4,54), (47, 6,33)], [12.6, 9.6, 1.8], [8.8, 6.6, 1.4], (0.28,-0.94,0.12)),
            ([(19,-11,52), (31,-4,34), (31, 6,15)], [10.8, 8.0, 1.6], [7.6, 5.6, 1.2], (0.28,-0.94,0.12)),
            # Overlapping inner cheek fur cascades (layered soft wolf ruff volume!)
            ([(21,-17,76), (34,-13,62), (38,-3,44)], [9.8, 7.4, 1.6], [6.8, 5.0, 1.2], (0.32,-0.93,0.12)),
            ([(17,-16,58), (27,-11,42), (28,-2,24)], [8.8, 6.6, 1.4], [6.0, 4.5, 1.1], (0.32,-0.93,0.12)),
            # Flowing forehead crown fur waves
            ([( 7,-24,95), (15,-21,109), (22,-13,124)], [9.0, 6.8, 1.8], [6.2, 4.6, 1.4], (0.10,-0.98,0.15)),
            ([(16,-18,94), (26,-13,108), (32,-5,120)],  [8.6, 6.4, 1.7], [5.8, 4.4, 1.3], (0.20,-0.96,0.15)),
            # Full 360° muscular side & rear neck mane waves flowing down from collar
            ([(25, 4,128), (38,12,102), (39,17,72)], [13.0,10.8, 2.4], [9.4, 7.6, 1.8], (0.55, 0.80, 0.15)),
            ([(22,12,120), (33,22, 88), (28,25,52)], [13.5,11.0, 2.4], [9.8, 7.8, 1.8], (0.45, 0.88, 0.12)),
            ([(14,18,130), (19,31, 96), (14,29,56)], [13.5,11.2, 2.6], [9.8, 8.2, 1.9], (0.25, 0.95, 0.10)),
            ([(18,14, 72), (24,23, 45), (16,19,20)], [11.0, 8.6, 2.0], [8.0, 6.2, 1.5], (0.35, 0.92, 0.05)),
        ]
        for ci, (pts_raw, ws, hs, kd_raw) in enumerate(shag_locks):
            pts = []
            for pi, (px, py, pz) in enumerate(pts_raw):
                jx = float(rng.uniform(-2.0, 2.0)) if pi > 0 else 0.0
                jy = float(rng.uniform(-1.4, 1.4)) if pi > 0 else 0.0
                jz = float(rng.uniform(-2.6, 2.6)) if pi > 0 else 0.0
                pts.append((sx*(px + jx), py + jy, pz + jz))
            # Soft rounded crease_val=0.22 kills geometric sheet-metal sharp crystal edges!
            objs.append(make_sculpted_tuft(f"ShagMane_{sx}_{ci}", pts, ws, hs, keel_dir=(sx*kd_raw[0], kd_raw[1], kd_raw[2]), n_rings=14, strand_grooves=3, groove_depth=0.30, subsurf_lvl=2, crease_val=0.22))

    objs.append(make_sculpted_tuft("CenterForeheadLock", [(0,-25.5,94),(0.9,-21,111),(-0.7,-12,129)], [9.6,7.8,2.4],[6.5,5.2,1.6], keel_dir=(0,-1,0), n_rings=12, strand_grooves=3, groove_depth=0.26, crease_val=0.24))
    objs.append(make_sculpted_tuft("RearCenterMane", [(0,20,135),(0.6,34,98),(-0.6,30,56),(0,16,22)], [14.5,15,12,2.8],[10.4,11.2,8.6,2.0], keel_dir=(0,1,0), n_rings=16, strand_grooves=3, groove_depth=0.30, crease_val=0.24))

    def micro_sculpt_wolf_r4(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        absX = np.abs(X)
        disp = np.zeros(len(V), dtype=np.float64)
        for sx in (+1.0, -1.0):
            t_e = np.clip((Z - 104.0)/35.0, 0, 1)
            d_ear = np.sqrt(((X - sx*(23+15*t_e))/(6.2-3.2*t_e))**2 + ((Y + 3.8 + 2.5*t_e)/5.2)**2)
            m_e = (Z > 103.0) & (Z < 140.0) & (Y < -1.0)
            disp[m_e] -= 4.8 * np.exp(-((d_ear[m_e]/0.85)**2.4)) * (np.maximum(0.0, np.sin(math.pi*t_e[m_e]))**0.7)
        d_frown = np.sqrt((absX/2.5)**2 + ((Z-87.5)/7.5)**2)
        disp -= np.where(Y < -20.0, 3.8 * np.exp(-((d_frown/0.90)**2.2)), 0.0)
        ang_e = math.radians(24.0)
        ex = absX - 16.0; ez = Z - 81.8
        eu = ex*math.cos(ang_e) + ez*math.sin(ang_e); ev = -ex*math.sin(ang_e) + ez*math.cos(ang_e)
        d_eye = np.sqrt((eu/6.2)**2 + (ev/3.0)**2 + ((Y+28.5)/5.5)**2)
        disp -= np.where(Y < -18.0, 3.0 * np.exp(-(((d_eye-0.88)/0.34)**2)), 0.0)
        d_nose = np.sqrt((absX/8.6)**2 + ((Y+47.2)/5.0)**2 + ((Z-60.6)/5.0)**2)
        disp += 2.6 * np.exp(-((d_nose/0.88)**2.2))
        disp -= np.where(Y < -36.0, 2.8 * np.exp(-((absX/1.4)**2 + ((Z-54.0)/3.8)**2)), 0.0)
        d_nost = np.sqrt(((absX-4.6)/2.4)**2 + ((Y+49.8)/3.8)**2 + ((Z-60.0)/2.0)**2)
        disp -= 4.0 * np.exp(-((d_nost/0.85)**2.4))
        d_m = np.sqrt((absX/12.2)**2 + ((Y+32.0)/16.5)**2 + ((Z-40.5)/12.0)**2)
        disp -= np.where(Y < -10.0, 13.0 * np.exp(-((d_m/0.88)**3.0)), 0.0)
        env_w = np.exp(-((absX/11.5)**2.4 + (np.abs(Z-72.5)/8.5)**2.4)) * np.clip((-Y-26.0)/8.0, 0, 1)
        disp += 1.25 * env_w * np.sin((Z-64.0)*1.10 - absX*0.25)

        # BOLD 1.65mm POST-VOXEL FLOWING WAVY HAIR-STRAND CHISEL CHANNELS across mane (visible at macro AND full-hammer scale!)
        face_mask = np.exp(-((absX/18.0)**3.2 + (np.abs(Z-65.0)/26.0)**3.2)) * np.clip((-Y-14.0)/12.0, 0, 1)
        fur_w = 1.0 - face_mask
        # Streamline coordinate curving gracefully down-and-back along the wolf cheek ruff!
        flow = (absX * 0.42 + Z * 0.24) + 3.2 * fbm3(X, Y, Z, f0=0.055, seed=7.0)
        chisel = -1.65 * np.exp(-((np.sin(flow * 1.15) / 0.28)**2)) + 0.72 * fbm3(X*0.6, Y*0.6, Z*1.2, f0=0.35, seed=19.0)
        disp += fur_w * chisel
        set_verts(obj, V + N * disp[:, None])

    pom = voxel_weld_and_decimate(objs, voxel_mm=0.45, smooth_iters=2, target_tris=74000, post_sculpt_fn=micro_sculpt_wolf_r4)
    export_stl(pom, out_pommel_stl)


# ==============================================================================
# 3. V5_R4 TRUE BLACKSMITH-FACETED HAMMER HEAD STEEL (`1.6mm` VORONOI PEEN + NICKS!)
#    Kills pristine mathematically flat CAD hammer slabs in FRONT & SIDE 74° CLAY!
# ==============================================================================
def forge_hammer_steel_v5r4(in_steel_stl, out_forged_stl):
    clear_scene()
    bpy.ops.wm.stl_import(filepath=in_steel_stl)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)

    rem = obj.modifiers.new("ForgeRem", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 0.85; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm = obj.modifiers.new("ForgeSmooth", "CORRECTIVE_SMOOTH"); sm.factor = 0.35; sm.iterations = 2; sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    V, N = get_verts_normals(obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    absX, absY = np.abs(X), np.abs(Y)
    # BROAD 17mm BLACKSMITH VORONOI HAMMER-BLOW FACETS AT 1.65mm DEPTH (UNMISTAKABLE IN 74° SIDE CLAY!!)
    v_peen = 1.65 * voronoi_peen_3d(V, cell_mm=17.5, seed=42) + 0.55 * fbm3(X, Y, Z, f0=0.22, seed=13.0)
    # Stronger authentic blacksmith peening on outer octagonal polls, bevel chamfers, top/bottom faces, & crown spike!
    on_poll = np.clip((absX - 125.0)/8.0, 0.0, 1.0)
    on_outer = np.clip((absY - 43.0)/4.0, 0.0, 1.0) + np.clip((Z - 614.0)/10.0, 0.0, 1.0) + np.clip((485.0 - Z)/8.0, 0.0, 1.0) + on_poll
    w_forge = np.clip(on_outer, 0.15, 1.0)
    # 7 dramatic battle-worn blacksmith edge nicks along the octagonal striking-face bevel rims!
    nicks = np.zeros(len(V), dtype=np.float64)
    for (nx, ny, nz, nr) in [
        (172.0,-32.0,592.0,5.2), (172.0,-24.0,516.0,4.6), (168.0, 26.0,568.0,4.8),
        (-172.0,-34.0,574.0,5.0), (-168.0,-42.0,610.0,4.8), (-170.0, 30.0,528.0,4.5),
        (12.0, -46.0,606.0,4.0),
    ]:
        dn = np.sqrt(((X-nx)/nr)**2 + ((Y-ny)/nr)**2 + ((Z-nz)/(nr*0.62))**2)
        nicks -= 2.85 * np.exp(-((dn/0.85)**2.4))
    set_verts(obj, V + N * (w_forge * v_peen + nicks)[:, None])

    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(obj.data.polygons) > 36000:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 36000.0 / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(obj, out_forged_stl)


# ==============================================================================
# 4. V5_R4 GAUNT ELONGATED MUSEUM STAG SKULL (`H/W = 2.15`) + BOLDLY ASYMMETRIC
#    HEAVILY FLUTED/PEARLED ANTLERS + THICK GNARLED LIVING ROOT-BRONZE VINES!
# ==============================================================================
def build_stag_and_vines_v5r4(out_skull_stl, out_antlers_stl, out_vines_stl):
    # ---- A. GAUNT, ELONGATED, RAZOR-SCULPTED CERVID SKULL (`Z=144..304` = `160mm` tall x `78mm` wide!) ----
    clear_scene()
    objs = []
    # Exact noble red-deer osteology ratio matching O3 concept: slimmer brow (`rx=39` vs `45`),
    # MUCH LONGER slender tapering rostrum (`Z=144..220` = 76mm snout!) & deeply hollowed cheeks!
    skull_st = [
        # (z, half_w_x, y_front(-Y), y_back(+Y), brow_flare)
        (304.0, 12.0,   4.0, 26.0, 0.00),  # Smoothly rounded slender cranial vault apex
        (292.0, 26.0, -14.0, 38.0, 0.04),  # Narrower noble forehead dome between antler pedicles!
        (276.0, 34.5, -24.0, 40.0, 0.14),  # Slender frontal bone vault
        (256.0, 39.5, -27.5, 32.0, 0.28),  # Crisp projecting supraorbital eaves (gaunt, NOT inflated!)
        (238.0, 38.5, -27.0, 23.0, 0.24),  # Deep eye orbit height
        (220.0, 35.0, -26.5, 16.0, 0.12),  # Gaunt cheekbones tapering tightly beneath eyes!
        (202.0, 23.5, -26.5, 10.0, 0.02),  # Deeply concave lacrimal/preorbital waist!
        (184.0, 17.5, -25.0,  5.0, 0.00),  # Long slender knife-edge nasal bridge!
        (164.0, 13.0, -21.5,  1.5, 0.00),  # Long delicate premaxilla rostrum!
        (145.5,  8.8, -18.0, -1.5, 0.00),  # Delicate slender forked premaxilla tip!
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
        objs.append(make_spline_tube_obj(f"Pedicle_{sx}", [(sx*18.5, 4.0, 275.0), (sx*31.5, 3.0, 296.0)], [15.0, 13.8], n_rings=10, k_circ=16, subsurf_lvl=2))
        # Slimmer wafer-thin postorbital & zygomatic bone arch (carved deeply hollow from behind!)
        objs.append(make_spline_tube_obj(f"PostOrbBar_{sx}", [(sx*31.5,-14.0,256.0),(sx*42.5,-5.0,236.5),(sx*39.5,0.0,214.0),(sx*23.5,-13.0,194.0)], [6.4, 6.6, 5.8, 4.6], n_rings=14, k_circ=14, sy_scale=0.80, subsurf_lvl=2))
        # Scalloped maxillary alveolar molar ridge running back along gaunt lower cheek!
        objs.append(make_spline_tube_obj(f"MaxillaRidge_{sx}", [(sx*13.5,-14.0,186.0),(sx*19.5,-2.0,202.0),(sx*21.0,11.0,218.0)], [5.2, 6.4, 5.6], n_rings=14, k_circ=12, rib_amp=0.80, rib_freq=5.5, subsurf_lvl=2))
        # Long, razor-delicate curved twin premaxilla rostrum arcs (`Z=145..186`!)
        objs.append(make_spline_tube_obj(f"Premax_{sx}", [(sx*11.5,-15.5,188.0),(sx*11.2,-17.5,164.0),(sx*6.8,-16.0,145.5),(sx*2.0,-15.0,151.0)], [4.4, 3.8, 3.2, 2.4], n_rings=16, k_circ=12, subsurf_lvl=2))
    objs.append(make_sculpted_tuft("NasalSeptum", [(0,-15.5,208),(0,-15.0,176),(0,-14.0,149)], [2.2,1.7,1.3],[7.5,6.2,4.4], keel_dir=(0,-1,0), n_rings=12, strand_grooves=0))
    for sx in (+1.0, -1.0):
        objs.append(make_sculpted_tuft(f"NasalTip_{sx}", [(sx*4.2,-24.6,216),(sx*3.2,-25.0,196),(sx*1.8,-23.4,182)], [4.0,3.0,0.9],[3.4,2.6,0.8], keel_dir=(0,-1,0), n_rings=10, strand_grooves=0))

    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    sk_obj = bpy.context.view_layer.objects.active
    rem0 = sk_obj.modifiers.new("PreRem", "REMESH"); rem0.mode = "VOXEL"; rem0.voxel_size = 0.62
    bpy.ops.object.modifier_apply(modifier=rem0.name)

    cutters = []
    for sx in (+1.0, -1.0):
        # DEEPER THROUGH-UNDERCUT lateral eye orbits + temporal fossae (true thin-walled hollow bone arches in 74° side clay!)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0, location=(sx*30.0,-12.5,236.5))
        eo = bpy.context.active_object; eo.scale = (15.8, 18.0, 17.5); eo.rotation_euler = (math.radians(8), math.radians(sx*-12), math.radians(sx*16)); cutters.append(eo)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(sx*30.5, 13.5,244.0))
        tf = bpy.context.active_object; tf.scale = (16.5, 17.5, 22.0); cutters.append(tf)
        # Deep sunken gaunt preorbital/lacrimal tear fossae right below eyes (`Z=206`)!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(sx*18.0,-23.5,207.5))
        lf = bpy.context.active_object; lf.scale = (8.8, 10.5, 15.5); lf.rotation_euler = (0, math.radians(sx*12), math.radians(sx*18)); cutters.append(lf)
        # Deep gaunt concave cheek hollow below zygomatic arch (`Z=182`)!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(sx*26.5, -2.5,182.0))
        sc_c = bpy.context.active_object; sc_c.scale = (14.5, 17.5, 19.5); cutters.append(sc_c)
        # TALL, ELEGANT THROUGH-CUT open teardrop premaxilla slits (`Z=149..182`!)
        bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=4.0, depth=54.0, location=(sx*5.4,-10.0,164.5))
        sl1 = bpy.context.active_object; sl1.scale = (0.94, 1.0, 3.35); sl1.rotation_euler = (math.radians(90), 0, 0); cutters.append(sl1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(sx*12.2,-27.2,260.0))
        fm = bpy.context.active_object; fm.scale = (2.3, 7.0, 3.6); cutters.append(fm)
    # Deep cavernous triangular piriform nasal opening (`Z=174..216`)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=11.0, radius2=2.2, depth=48.0, location=(0,-26.0,194.5))
    nc = bpy.context.active_object; nc.scale = (1.0, 0.88, 1.0); nc.rotation_euler = (math.radians(-12), 0, 0); cutters.append(nc)

    bpy.context.view_layer.objects.active = sk_obj
    for ci, c in enumerate(cutters):
        bmod = sk_obj.modifiers.new(f"Carve_{ci}", "BOOLEAN"); bmod.operation = "DIFFERENCE"; bmod.solver = "EXACT"; bmod.object = c
        try: bpy.ops.object.modifier_apply(modifier=bmod.name)
        except Exception: sk_obj.modifiers.remove(bmod)
        bpy.data.objects.remove(c, do_unlink=True)

    rem = sk_obj.modifiers.new("BoneRemesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 0.45; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    sm = sk_obj.modifiers.new("BoneFair", "CORRECTIVE_SMOOTH"); sm.factor = 0.40; sm.iterations = 2; sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # BOLD RESOLUTION-MATCHED MUSEUM MICRO-OSTEOLOGY (pops vividly in FRONT, SIDE 74°, AND MACRO CLAY!)
    V, N = get_verts_normals(sk_obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX = np.abs(X)
    disp = np.zeros(len(V), dtype=np.float64)
    zig_x = 2.2 * np.sin((Z - 232.0)*1.18) + 0.72 * np.sin((Z - 232.0)*2.85)
    d_sut = np.abs(X - zig_x)
    m_sut = (Z > 230.0) & (Z < 300.0) & (Y < -4.0) & (d_sut < 3.8)
    disp[m_sut] += -2.15 * np.exp(-((d_sut[m_sut]/0.68)**2)) + 0.55 * np.exp(-(((d_sut[m_sut]-1.6)/0.68)**2))
    d_nf = np.abs(Z - (232.5 - 0.95*absX + 1.4*np.sin(0.95*X)))
    m_nf = (absX < 18.0) & (Y < -14.0) & (d_nf < 2.8)
    disp[m_nf] -= 1.55 * np.exp(-((d_nf[m_nf]/0.65)**2))
    m_in = (Z > 188.0) & (Z < 231.0) & (Y < -16.0) & (absX < 2.2)
    disp[m_in] -= 1.25 * np.exp(-((absX[m_in]/0.58)**2))
    d_sog = np.abs(absX - (12.2 - 0.14*(260.0 - Z)))
    m_sog = (Z > 224.0) & (Z < 280.0) & (Y < -15.0) & (d_sog < 3.2)
    disp[m_sog] -= 1.35 * np.exp(-((d_sog[m_sog]/1.05)**2)) * np.maximum(0.0, np.sin(math.pi*(Z[m_sog]-224.0)/56.0))
    # Authentic weathered bone porosity & fine cranial hairline weathering!
    bone_tex = 0.85 * fbm3(X, Y, Z, f0=0.26, seed=14.0) + 0.45 * fbm3(X, Y, Z, f0=0.68, seed=31.0)
    disp += bone_tex * np.clip((Z - 165.0)/30.0, 0.25, 1.0)
    set_verts(sk_obj, V + N * disp[:, None])

    tri = sk_obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(sk_obj.data.polygons) > 84000:
        dec = sk_obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 84000.0 / len(sk_obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(sk_obj, out_skull_stl)

    # ---- B. BOLDLY ASYMMETRIC, HEAVILY FLUTED & PEARLED WILD STAG ANTLERS (KILLS MIRROR-TWIN TUBES!!) ----
    clear_scene()
    a_objs = []
    # Right rack (`+X`): wider classic outward lyre arc with sweeping higher brow tine
    # Left rack (`-X`): taller inward-curling crown fork with EXTRA wild royal bez tine & distinct bend angles!
    for mir in (+1.0, -1.0):
        is_L = (mir < 0)
        def _p(x, y, z):
            f = max(0.0, (z - 320.0)/225.0)
            return (mir * (x + (-7.5 if is_L else 4.0)*f), y + (6.0 if is_L else -4.0)*f, z + (11.0 if is_L else 0.0)*f)
        main = [_p(28,4,288), _p(54,7,322), _p(82,9,352), _p(112,7,390), _p(122,2,434), _p(106,-5,478), _p(84,-10,516), _p(66,-12,550)]
        a_objs.append(make_spline_tube_obj(f"Main_{mir}", main, [16.5,15.2,14.2,12.8,11.2,8.8,5.2,1.4], n_rings=44, k_circ=26, flute_n=8, flute_amp=2.95, twist_turns=0.62*mir, gnarled_amp=0.09, seed=mir*3.0, subsurf_lvl=2))
        # Asymmetric Brow Tines (left sweeps steeper up, right curls forward-out!)
        brow_tip = _p(112, -14, 356) if is_L else _p(126, -18, 340)
        a_objs.append(make_spline_tube_obj(f"Brow_{mir}", [_p(50,6,320), _p(86,-8,326), brow_tip], [9.2,6.2,1.3], n_rings=18, k_circ=18, flute_n=6, flute_amp=1.35, gnarled_amp=0.08, seed=mir*5.0, subsurf_lvl=2))
        # Asymmetric Outer Mid Tines
        lo_pts = [_p(104,8,374), _p(144,4,404), _p(160,-4,442), _p(156,-8,476)] if is_L else [_p(102,8,370), _p(146,4,392), _p(164,-2,424), _p(168,-6,458)]
        a_objs.append(make_spline_tube_obj(f"LowOut_{mir}", lo_pts, [10.0,7.0,4.3,1.3], n_rings=22, k_circ=18, flute_n=6, flute_amp=1.35, gnarled_amp=0.08, seed=mir*7.0, subsurf_lvl=2))
        # Upper outer crown fork
        a_objs.append(make_spline_tube_obj(f"MidOut_{mir}", [_p(118,2,440), _p(140,8,474), _p(138,12,512), _p(128,15,542)], [8.2,5.8,3.6,1.3], n_rings=20, k_circ=16, flute_n=5, flute_amp=1.10, subsurf_lvl=2))
        # Asymmetric Inner Crown Forks (left rack grows an extra smaller wild royal tine -> unmistakable organic rack!)
        hi_in = [_p(96,-5,486), _p(68,-12,504), _p(44,-14,524)] if is_L else [_p(98,-5,482), _p(74,-10,496), _p(54,-11,512)]
        a_objs.append(make_spline_tube_obj(f"HiIn_{mir}", hi_in, [6.4,4.2,1.2], n_rings=16, k_circ=14, flute_n=4, flute_amp=0.80, subsurf_lvl=2))
        a_objs.append(make_spline_tube_obj(f"MidIn_{mir}", [_p(114,0,450), _p(92,-8,472), _p(74,-12,494)], [6.0,3.8,1.2], n_rings=14, k_circ=14, flute_n=4, flute_amp=0.70, subsurf_lvl=2))
        if is_L:
            # Extra small wild royal spur tine on left inner beam!
            a_objs.append(make_spline_tube_obj("WildRoyalSpur_L", [_p(80,6,350), _p(74,-6,374), _p(64,-12,394)], [5.5,3.6,1.2], n_rings=12, k_circ=12, subsurf_lvl=2))

        # Crisp raised beaded coronet burr necklace seated directly on slender skull pedicles (`Z=292`)!
        tilt = math.radians(30.0 * mir)
        bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=12, major_radius=16.6, minor_radius=3.9, location=(mir*33.0, 3.8, 292.0), rotation=(0, tilt, 0))
        a_objs.append(bpy.context.active_object)
        for k in range(16):
            ang = 2.0*math.pi*k/16.0; pr = 4.6 + 1.3*((k*5)%3==0)
            lx = 19.0*math.cos(ang); ly = 17.6*math.sin(ang)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=pr, location=(mir*33.0 + lx*math.cos(tilt), 3.8 + ly, 292.0 - lx*math.sin(tilt)))
            a_objs.append(bpy.context.active_object)

    def micro_sculpt_antlers_r4(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        # BOLD 2.2mm LONGITUDINAL VASCULAR BONE FURROWS + 2.0mm ORGANIC LOWER-BEAM PEARLING TUBERCLES!
        ang = np.arctan2(Y, np.abs(X) - 32.0)
        g = 2.15 * np.sin(9.0*ang + 0.045*Z) + 0.95 * np.cos(17.0*ang - 0.032*Z)
        env = np.clip((520.0 - Z)/145.0, 0.22, 1.0) * np.clip((Z - 302.0)/12.0, 0.0, 1.0)
        pearls = 2.10 * np.maximum(0.0, fbm3(X, Y, Z, f0=0.40, seed=21.0))**1.2 * np.clip((425.0 - Z)/75.0, 0.0, 1.0) * np.clip((Z - 302.0)/10.0, 0.0, 1.0)
        set_verts(obj, V + N * (g * env + pearls)[:, None])

    ant = voxel_weld_and_decimate(a_objs, voxel_mm=0.58, smooth_iters=1, target_tris=120000, post_sculpt_fn=micro_sculpt_antlers_r4)
    export_stl(ant, out_antlers_stl)

    # ---- C. THICK GNARLED DOUBLE-HELIX LIVING ROOT-BRONZE VINES WRAPPING PHYSICALLY AROUND ANTLERS! ----
    # Kills hair-thin floating wire arcs! Real thick gnarled twisting bronze root branches (`4.2-7.2mm`)
    # physically coiled around the inner antler shafts (`X=±88`) with bark knots & bold gripping root claws!
    clear_scene()
    v_objs = []
    for mir in (+1.0, -1.0):
        dz_v = 0.0 if mir > 0 else 5.2
        # 1. Physical living root collar wrapping 270° AROUND the inner antler beam anchor (`X=±82..94, Z=350..366`)!
        v_objs.append(make_spline_tube_obj(
            f"AntlerCoil_{mir}",
            [(mir*78, -10, 344), (mir*98, -6, 354), (mir*100, 18, 364), (mir*78, 18, 358), (mir*74, -4, 368)],
            [4.2, 5.2, 5.0, 4.8, 4.5], n_rings=20, k_circ=14, flute_n=5, flute_amp=0.55, gnarled_amp=0.18, seed=mir*2.0, subsurf_lvl=2,
        ))
        # 2. Thick gnarled primary arching root branch surging out of the antler coil to grip crystal upper waist!
        v_objs.append(make_spline_tube_obj(
            f"RootMain_{mir}",
            [(mir*84, 4, 356), (mir*64, -2, 384+dz_v*0.5), (mir*38, -6, 400+dz_v*0.8), (mir*19, -11, 402+dz_v*0.4), (mir*12, -13.5, 388)],
            [6.8, 5.4, 4.4, 3.6, 2.6], n_rings=24, k_circ=14, flute_n=6, flute_amp=0.65, gnarled_amp=0.18, seed=mir*4.0, subsurf_lvl=2,
        ))
        # 3. Intertwined second braided root twisting organically around RootMain (double-helix living vine!)
        v_objs.append(make_spline_tube_obj(
            f"RootBraid_{mir}",
            [(mir*60, 7, 330), (mir*52, 6, 364), (mir*42, -9, 382-dz_v*0.4), (mir*24, 5, 386), (mir*13, -12, 368)],
            [5.8, 4.6, 3.8, 3.2, 2.4], n_rings=24, k_circ=14, flute_n=5, flute_amp=0.55, gnarled_amp=0.18, seed=mir*6.0, subsurf_lvl=2,
        ))
        # 4. Bold gnarled botanical curl volute nested inside the arch spandrel!
        v_objs.append(make_spline_tube_obj(
            f"VoluteIn_{mir}",
            [(mir*54, 1, 368), (mir*40, -5, 378+dz_v*0.5), (mir*32, -6, 365), (mir*39, -5, 356), (mir*47, -2, 361)],
            [4.2, 3.4, 2.8, 2.2, 1.5], n_rings=18, k_circ=12, gnarled_amp=0.16, seed=mir*8.0, subsurf_lvl=2,
        ))
        # 5. Sweeping organic upper tendril claw curling up beside the emerald crystal!
        v_objs.append(make_spline_tube_obj(
            f"TendrilHi_{mir}",
            [(mir*24, -7, 398+dz_v*0.4), (mir*18, -11, 416+dz_v), (mir*27, -10, 426+dz_v), (mir*34, -6, 418+dz_v)],
            [3.4, 2.6, 2.0, 1.2], n_rings=16, k_circ=12, gnarled_amp=0.15, seed=mir*11.0, subsurf_lvl=2,
        ))
        # 6. Thick rear 3D root buttress gripping crystal from behind!
        v_objs.append(make_spline_tube_obj(
            f"RootRear_{mir}",
            [(mir*84, 10, 354), (mir*52, 14, 376), (mir*24, 15, 384+dz_v*0.4), (mir*12, 12.5, 370)],
            [5.4, 4.2, 3.4, 2.5], n_rings=18, k_circ=12, gnarled_amp=0.16, seed=mir*13.0, subsurf_lvl=2,
        ))

    # 7. Thick gnarled living root clasps tightly embracing the elongated emerald crystal waist!
    for z_off, y_sgn, sd in ((0.0, 1.0, 1.0), (18.0, -1.0, 5.0)):
        hug = [
            (-16.0,-3.0*y_sgn,364+z_off), (-4.4,-16.8*y_sgn,378+z_off), (13.0,-11.5*y_sgn,392+z_off),
            (16.2, 3.0*y_sgn,378+z_off), ( 4.4, 16.8*y_sgn,362+z_off), (-16.0,-3.0*y_sgn,364+z_off),
        ]
        v_objs.append(make_spline_tube_obj(f"RootClasp_{sd}", hug, [3.6,3.9,3.3,3.8,3.2,3.6], n_rings=28, k_circ=12, flute_n=5, flute_amp=0.45, gnarled_amp=0.16, seed=sd, subsurf_lvl=2))

    def micro_sculpt_vines_r4(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
        bark = 0.85 * fbm3(X, Y, Z, f0=0.42, seed=17.0)
        set_verts(obj, V + N * bark[:, None])

    vines = voxel_weld_and_decimate(v_objs, voxel_mm=0.52, smooth_iters=1, target_tris=34000, post_sculpt_fn=micro_sculpt_vines_r4)
    export_stl(vines, out_vines_stl)


# ==============================================================================
# 5. ORGANIC LEATHER CREASING & HAND-WRAPPED FOLD PASS (KILLS LATHE-RING GRIPS!)
# ==============================================================================
def crease_leather_grip_v5r4(in_grip_stl, out_grip_stl, seed=7):
    clear_scene()
    bpy.ops.wm.stl_import(filepath=in_grip_stl)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    rem = obj.modifiers.new("LR", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = 0.55; rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    V, N = get_verts_normals(obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    # Hand-wrapped organic leather strap sag, compression creases, & worn grain (breaks exact CAD periodicity!)
    creases = 0.68 * fbm3(X, Y, Z * 1.4, f0=0.20, seed=float(seed)) + 0.35 * fbm3(X, Y, Z, f0=0.55, seed=float(seed+9))
    # Subtle palm swell asymmetry
    set_verts(obj, V + N * creases[:, None])
    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(obj.data.polygons) > 28000:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 28000.0 / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(obj, out_grip_stl)


if __name__ == "__main__" and "--" in sys.argv:
    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    out_dir = Path(cfg["out_dir"]); out_dir.mkdir(parents=True, exist_ok=True)
    which = set(cfg.get("only", ["dragon", "wolf", "stag"]))
    if "dragon" in which:
        build_dragon_head_v5r4(str(out_dir / "v5r4_dragon_head_right.stl"), side_sign=1.0, seed=1)
        build_dragon_head_v5r4(str(out_dir / "v5r4_dragon_head_left.stl"), side_sign=-1.0, seed=2)
    if "wolf" in which:
        build_fenrir_wolf_v5r4(str(out_dir / "v5r4_fenrir_wolf_pommel.stl"))
    if "stag" in which:
        build_stag_and_vines_v5r4(
            str(out_dir / "v5r4_stag_skull.stl"),
            str(out_dir / "v5r4_stag_antlers.stl"),
            str(out_dir / "v5r4_druid_vines.stl"),
        )
    if "forge_steel" in which and cfg.get("raw_steel_stl"):
        forge_hammer_steel_v5r4(cfg["raw_steel_stl"], str(out_dir / "v5r4_forged_hammer_steel.stl"))
    if "crease_grip" in which and cfg.get("in_grip_stl") and cfg.get("out_grip_stl"):
        crease_leather_grip_v5r4(cfg["in_grip_stl"], cfg["out_grip_stl"], seed=int(cfg.get("seed", 7)))
    print("[V5_R4_BLENDER] COMPLETE")
'''


def _run_blender_r4(out_dir: Path, payload_extra: Dict[str, object]) -> None:
    out_dir = Path(out_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "_v5r4_driver.py"
    sp.write_text(_blender_r4_source(), encoding="utf-8")
    payload = {"out_dir": str(out_dir), **payload_extra}
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--", json.dumps(payload)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V5_R4 Blender failed:\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
    print(f"  [V5_R4_BLENDER] {payload_extra.get('only')} built in {time.perf_counter()-t0:.1f}s")


# ==============================================================================
# V5_R4 HYBRID BUILDERS (O1, O2, O3)
# ==============================================================================
def build_o1_v5r4(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    from v5_r3_foundry import _build_crisp_dagger_blade_r3
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v5r4_dragon_head_right.stl")
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v5r4_dragon_head_left.stl")
    def _add_fangs(head: mf.Manifold, sx: float, dz: float) -> mf.Manifold:
        fs = [head]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx*101.2, sy*4.4, 186.2+dz), (sx*0.04,0,-1), 8.8, 1.50, curve_dir=(-sx,0,0), curve_amt=1.7))
            fs.append(osc.build_analytical_fang((sx* 93.2, sy*5.2, 186.4+dz), (-sx*0.04,0,-1), 6.4, 1.24, curve_dir=(-sx,0,0), curve_amt=1.1))
            fs.append(osc.build_analytical_fang((sx* 85.4, sy*5.8, 186.8+dz), (-sx*0.06,0,-1), 4.9, 1.06))
            fs.append(osc.build_analytical_fang((sx* 78.5, sy*6.0, 187.0+dz), (-sx*0.08,0,-1), 4.0, 0.94))
            fs.append(osc.build_analytical_fang((sx* 94.5, sy*3.4, 172.0+dz), (sx*0.30,0,0.95), 7.4, 1.34, curve_dir=(-sx,0,0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx* 86.2, sy*4.4, 173.0+dz), (sx*0.24,0,0.97), 5.1, 1.08))
            fs.append(osc.build_analytical_fang((sx* 78.8, sy*5.0, 174.6+dz), (sx*0.20,0,0.98), 4.1, 0.94))
        return dg.batch_union(fs)
    dragon_r = _add_fangs(d_r_raw, +1.0, 0.0)
    dragon_l = _add_fangs(d_l_raw, -1.0, 1.5)

    claws = osc.load_stl_as_manifold(comp_dir / "v5r3_dragon_claw_pommel.stl")
    gem = dg.revolve_profile_rz([(0,0),(8.6,11),(15.4,23),(16.6,31),(11.8,41.5),(0,48.5)], segs=8)
    col_bot = _chased_dagger_collar(59.0, rx=16.8, ry=14.2, half_h=8.4)
    col_top = _chased_dagger_collar(154.5, rx=19.0, ry=16.0, half_h=8.8)
    tang = dg.revolve_profile_rz([(0,36),(11.2,36),(12.4,208),(0,208)], segs=24, scale_x=1.0, scale_y=0.72)

    # Organically hand-creased & folded crisscrossed dark leather grip (kills uniform CAD lathe rings!)
    gc = dg.DaggerGripCarrier(
        64.5, 148.5, rx_mid=17.4, ry_mid=14.0, waist_pinch=0.0,
        rx_fn=lambda s: 15.2 + 3.8*np.sin(np.pi*s) + 1.2*np.maximum(0.0, (s-0.70)/0.30),
        ry_fn=lambda s: 12.4 + 3.0*np.sin(np.pi*s) + 0.9*np.maximum(0.0, (s-0.70)/0.30),
    )
    grip_raw = v3m.build_analytical_wrapped_leather_grip(gc, style="crisscross", n_wraps=4.5, groove_depth_mm=1.95, strap_crown_mm=0.68, stitch_depth_mm=0.36, n_theta=148, n_z=128, z_margin_mm=1.0)
    g_in = comp_dir / "_o1_grip_raw.stl"; g_out = comp_dir / "v5r4_o1_grip_creased.stl"
    _write_raw_stl(grip_raw, g_in)
    _run_blender_r4(comp_dir, {"only": ["crease_grip"], "in_grip_stl": str(g_in), "out_grip_stl": str(g_out), "seed": 11})
    grip = osc.load_stl_as_manifold(g_out, keep_largest=True)
    grip_rivs = [osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0])+0.6, float(zr), sy=sy, radius=2.1, height=1.8, segs=12) for zr in np.linspace(74.0, 138.0, 6) for sy in (+1.0, -1.0)]

    # BOLD STEPPED DOMED FACETED OCTAGONAL HUB CENTERPIECE + RUNE BEZEL + FINIAL!
    zc_hub = 183.0
    hub_body = dg.revolve_profile_rz([(0,-17.0),(22.4,-17.0),(26.2,-13.0),(26.2,13.0),(22.4,17.0),(0,17.0)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_rec = mf.Manifold.cylinder(4.6, 17.8, 15.6, circular_segments=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,19.2,zc_hub])
    rune_cuts, hub_relief = [], []
    for k in range(8):
        ang = math.radians(22.5 + 45.0*k)
        rcx, rcz = 20.2*math.cos(ang), zc_hub + 20.2*math.sin(ang)
        rc = mf.Manifold.cube([5.0, 4.0, 1.7], center=True).rotate([0,-math.degrees(ang),0]).translate([rcx, 16.8, rcz])
        rc2 = mf.Manifold.cube([1.7, 4.0, 4.6], center=True).rotate([0,-math.degrees(ang),0]).translate([rcx, 16.8, rcz])
        rune_cuts.extend([rc, dg.mirror_y(rc), rc2, dg.mirror_y(rc2)])
        a_cl = math.radians(45.0*k)
        for sy in (+1.0, -1.0):
            hub_relief.append(osc.build_analytical_dome_rivet(15.0*math.cos(a_cl), 17.0, zc_hub + 15.0*math.sin(a_cl), sy=sy, radius=2.1, height=2.5, segs=10))
    hub_shell = dg.batch_union([dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec), *rune_cuts]), *hub_relief])
    # Bold multi-tiered octagonal star-domed boss projecting cleanly (`Y=±21.8`!) so it reads unmistakably in FRONT & MACRO clay!
    hub_gem = dg.revolve_profile_rz([(0,-22.0),(6.0,-20.2),(12.5,-16.8),(14.8,-13.4),(14.8,13.4),(12.5,16.8),(6.0,20.2),(0,22.0)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_finial = dg.make_beveled_xz_cutter([(-19.2,198.0),(19.2,198.0),(0.0,232.0)], half_depth_y=12.6, bevel_out=-2.0, bevel_y=2.4)
    finial_rib = _sweep_beveled_ribbon_3d([(0,12.0,199.0),(0,11.2,215.0),(0,9.6,229.0)], [2.6,2.0,0.8],[2.2,1.8,0.8], n_samples=10)
    hub_finial = dg.batch_union([hub_finial, finial_rib, dg.mirror_y(finial_rib)])

    # Blade w/ deeper chased Baroque acanthus scrollwork!
    blade = _build_crisp_dagger_blade_r3(w_fn, z_start=198.0, z_tip=460.0)
    # Extra deeper second acanthus spiral curl on ricasso cheeks (`1.8mm` bold chased lines!)
    ex_cuts = []
    for sx in (+1.0, -1.0):
        pts_ac = [(sx*8.5, 8.8, 224.0), (sx*14.5, 7.6, 234.0), (sx*18.5, 6.2, 241.0), (sx*14.5, 7.2, 248.0), (sx*9.2, 8.2, 254.0)]
        t_ac = osc.sweep_ribbed_tapered_tube(pts_ac, [1.55, 1.75, 1.65, 1.45, 1.05], n_samples=16, n_circ=10)
        ex_cuts.extend([t_ac, dg.mirror_y(t_ac)])
    blade = dg.batch_diff(blade, ex_cuts)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, *grip_rivs, tang])
    mono = osc.fuse_organic_with_forged_metal([dragon_r, dragon_l, claws, grip], [gem, tang, col_bot, *grip_rivs, col_top, hub_shell, hub_gem, hub_finial, blade])
    parts = {
        "bronze_guard_pommel": ("antique_bronze", bronze_grp, 38.0),
        "dark_leather_grip": ("espresso_leather", grip, 38.0),
        "steel_blade": ("brushed_dark_steel", blade, 16.0),
        "obsidian_gem": ("smoked_quartz", dg.batch_union([gem, hub_gem]), 16.0),
    }
    return mono, parts


def build_o2_v5r4(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    w_head = osc.load_stl_as_manifold(comp_dir / "v5r4_fenrir_wolf_pommel.stl")
    w_fangs = []
    for sx in (+1.0, -1.0):
        w_fangs.append(osc.build_analytical_fang((sx*7.8, -36.5, 52.8), (0, 0.14,-1), 14.0, 2.28, curve_dir=(0,-1,0), curve_amt=2.0))
        w_fangs.append(osc.build_analytical_fang((sx*6.8, -32.8, 27.6), (0,-0.10, 1), 11.0, 1.88, curve_dir=(0,-1,0), curve_amt=1.4))
        for ix in (2.1, 4.6):
            w_fangs.append(osc.build_analytical_fang((sx*ix, -38.5, 52.2), (0, 0.05,-1), 5.6, 1.06))
            w_fangs.append(osc.build_analytical_fang((sx*ix, -34.2, 27.2), (0,-0.05, 1), 4.6, 0.96))
    wolf_pom = dg.batch_union([w_head, *w_fangs])

    # Keeps Pro-winning true 2-strand woven Norse shaft collars!
    col_bot = _true_woven_norse_collar(140.0, rx=26.2, ry=22.8, half_h=12.5, n_waves=5, ribbon_w=4.2, ribbon_thk=2.5)
    col_mid = _true_woven_norse_collar(308.0, rx=27.6, ry=23.8, half_h=16.5, n_waves=5, ribbon_w=4.6, ribbon_thk=2.6)
    col_top = _true_woven_norse_collar(462.0, rx=29.4, ry=25.4, half_h=19.5, n_waves=5, ribbon_w=5.0, ribbon_thk=2.8)

    haft_core = dg.revolve_profile_rz([(0,108),(24,108),(24,495),(0,495)], segs=36, scale_x=1.0, scale_y=0.88)
    grip_raw = v3m.build_taut_diagonal_leather_wrap(151.0, 293.0, rx=25.6, ry=22.2, n_turns=5.5, step_mm=2.35, stitch=True, seed=19)
    g2_in = comp_dir / "_o2_grip_raw.stl"; g2_out = comp_dir / "v5r4_o2_grip_creased.stl"
    _write_raw_stl(grip_raw, g2_in)
    _run_blender_r4(comp_dir, {"only": ["crease_grip"], "in_grip_stl": str(g2_in), "out_grip_stl": str(g2_out), "seed": 23})
    grip_wrap = osc.load_stl_as_manifold(g2_out, keep_largest=True)
    oak_mid = v3m.build_organic_oak_wood_shaft(322.0, 446.0, rx=25.0, ry=22.0, grain_depth_mm=2.85, n_theta=84, n_z=34, seed=29)

    zc_h = 551.0
    head_poly = [(-136,480),(-75,480),(-40,502),(40,502),(75,480),(136,480),(136,622),(75,622),(40,600),(-40,600),(-75,622),(-136,622)]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-1.8, bevel_y=2.9)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5,478),(13.5,478),(13.5,624),(-13.5,624)], half_depth_y=52.0, bevel_out=-2.0, bevel_y=2.4)

    cuts, steel_orn, bronze_orn = [], [], []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p,510),(x1_p,493),(x1_p,609),(x0_p,592)] if sx > 0 else [(x1_p,510),(x0_p,493),(x0_p,609),(x1_p,592)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 10.6).rotate([90,0,0]).translate([0,51,0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        bc = mf.Manifold.cube([39.0, 10.2, 114.0], center=True).translate([0.5*(xb0+xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])
        for sy in (+1.0, -1.0):
            steel_orn.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.0, sy=sy, dimple_depth_mm=1.05, cell_mm=8.5, step_mm=3.2, seed=int(51+sx*3+sy)))
            pts_f = [(x0_p-1.2*sx,sy*47.2,508.5),(x1_p+1.2*sx,sy*47.2,491.5),(x1_p+1.2*sx,sy*47.2,610.5),(x0_p-1.2*sx,sy*47.2,593.5)]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i+1)%4]], [2.8,2.8],[2.4,2.4], n_samples=4))
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0+1.8, xb1-1.8, z_center=zc_h, half_h=55.2, y_base=44.55, sy=sy,
                n_strands=3, n_cycles=1.8, weave_amp_mm=2.6, ribbon_w=4.8, ribbon_thk=3.6,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p+3.0*sx,513.5),(x1_p-3.0*sx,497.5),(x1_p-3.0*sx,604.5),(x0_p+3.0*sx,588.5)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 47.6, rz, sy=sy, radius=3.3, height=2.9, segs=10))

    cap_rings_r = [
        _oct_ring_x(126,45.5,62.5,zc_h,ch=0.25), _oct_ring_x(139,45.5,62.5,zc_h,ch=0.25),
        _oct_ring_x(143,40.5,54.0,zc_h,ch=0.25), _oct_ring_x(150,40.5,54.0,zc_h,ch=0.25),
        _oct_ring_x(154,49.0,70.0,zc_h,ch=0.25), _oct_ring_x(169,49.0,70.0,zc_h,ch=0.25),
        _oct_ring_x(174,42.0,61.5,zc_h,ch=0.25),
    ]
    poll_r = dg.batch_union([dg.loft_rings_manifold(cap_rings_r, cap_ends=True), _build_crisp_forged_strike_face_r7(173.5, 1.0, zc_h)])
    spike_col = dg.revolve_profile_rz([(0,594),(33.5,594),(29.5,606),(25,615),(28,623),(23.5,631),(18,636),(0,636)], segs=8).rotate([0,0,22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5,0,632],[0,-14.8,632],[17.5,0,632],[0,14.8,632]]),
        np.array([[-25.5,0,646],[0,-19.5,646],[25.5,0,646],[0,19.5,646]]),
        np.array([[-12.2,0,678],[0, -9.2,678],[12.2,0,678],[0, 9.2,678]]),
        np.array([[ -0.6,0,710],[0, -0.6,710],[ 0.6,0,710],[0, 0.6,710]]),
    ], cap_ends=True)

    raw_steel = dg.batch_union([dg.batch_diff(head_block, cuts), spine_rib, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade])
    raw_stl = comp_dir / "_raw_hammer_steel_r4.stl"; forged_stl = comp_dir / "v5r4_forged_hammer_steel.stl"
    _write_raw_stl(raw_steel, raw_stl)
    _run_blender_r4(comp_dir, {"only": ["forge_steel"], "raw_steel_stl": str(raw_stl)})
    forged_steel = osc.load_stl_as_manifold(forged_stl, keep_largest=True)
    steel_grp = dg.batch_union([forged_steel, *steel_orn])

    w_med_raw = osc.load_stl_as_manifold(comp_dir / "v5r3_wolf_cheek_medallion.stl")
    w_med_fr = w_med_raw.translate([-50.0,-45.0,-551.0]).scale([1.15,1.12,1.15]).translate([49.5,45.5,551.0])
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal([wolf_pom, *wolf_meds, forged_steel, grip_wrap], [col_bot, col_mid, col_top, haft_core, oak_mid, *steel_orn, *bronze_orn])
    parts = {
        "forged_steel_head": ("brushed_dark_steel", steel_grp, 34.0),
        "bronze_wolf_fittings": ("norse_pewter_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", dg.batch_union([haft_core, oak_mid]), 38.0),
        "dark_leather_grip": ("charcoal_leather", grip_wrap, 38.0),
    }
    return mono, parts


def build_o3_v5r4(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    skull = osc.load_stl_as_manifold(comp_dir / "v5r4_stag_skull.stl", keep_largest=True)
    antlers = osc.load_stl_as_manifold(comp_dir / "v5r4_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v5r4_druid_vines.stl", keep_largest=False)

    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.4, ry=20.4, grain_depth_mm=2.75, n_theta=112, n_z=42, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 93.0, rx_mid=21.2, ry_mid=21.2, waist_pinch=0.0)
    leather_raw = v3m.build_analytical_wrapped_leather_grip(gc, style="crisscross", n_wraps=3.5, groove_depth_mm=1.90, strap_crown_mm=0.62, stitch_depth_mm=0.34, n_theta=124, n_z=104, z_margin_mm=1.0)
    g3_in = comp_dir / "_o3_grip_raw.stl"; g3_out = comp_dir / "v5r4_o3_grip_creased.stl"
    _write_raw_stl(leather_raw, g3_in)
    _run_blender_r4(comp_dir, {"only": ["crease_grip"], "in_grip_stl": str(g3_in), "out_grip_stl": str(g3_out), "seed": 37})
    leather = osc.load_stl_as_manifold(g3_out, keep_largest=True)
    shaft_rivs = [osc.build_analytical_dome_rivet(0.0, 22.0, zr, sy=sy, radius=2.1, height=1.7, segs=12) for zr in (34.0, 56.0, 78.0) for sy in (+1.0, -1.0)]

    # Keeps V5_R3's unanimously praised sleek incised forged Druid bronze ferrule collar!
    cuff_raw = dg.revolve_profile_rz([(0,92),(23.2,92),(26.2,94.5),(26.4,98.5),(24.4,101),(24.6,119),(25.2,137.5),(27.4,140),(27.2,145),(23.2,148.5),(0,148.5)], segs=48)
    incise_cuts = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0*k); ca, sa = math.cos(ang), math.sin(ang); tx, ty = -sa, ca
        for sgn in (+1.0, -1.0):
            pa = (ca*24.4 - tx*10.0, sa*24.4 - ty*10.0, 105.0 if sgn > 0 else 133.5)
            pm = (ca*24.9, sa*24.9, 119.2)
            pb = (ca*24.4 + tx*10.0, sa*24.4 + ty*10.0, 133.5 if sgn > 0 else 105.0)
            incise_cuts.append(osc.sweep_ribbed_tapered_tube([pa, pm, pb], [1.25,1.35,1.25], n_samples=10, n_circ=8))
            incise_cuts.append(osc.sweep_ribbed_tapered_tube([(ca*24.6,sa*24.6,128.0),(ca*24.6,sa*24.6,110.5)], [1.05,1.05], n_samples=6, n_circ=8))
    cuff = dg.batch_diff(cuff_raw, incise_cuts)
    cuff_orn = []
    for k in range(4):
        ang = math.radians(90.0*k)
        cuff_orn.append(_sweep_beveled_ribbon_3d([(25.0*math.cos(ang),25.0*math.sin(ang),94.0),(25.3*math.cos(ang),25.3*math.sin(ang),119.5),(26.0*math.cos(ang),26.0*math.sin(ang),145.5)], [2.6,2.3,2.8],[2.2,2.0,2.4], n_samples=10))
        for zr in (97.0, 142.5):
            cuff_orn.append(mf.Manifold.sphere(1.95, circular_segments=10).translate([27.5*math.cos(ang), 27.5*math.sin(ang), zr]))

    # Sleek tapered Y-bracket cradle arms hugging discreetly under the gaunt skull cheekbones!
    cradle_mid = dg.revolve_profile_rz([(0,142),(16.0,142),(12.5,156),(8.0,172),(0,172)], segs=24)
    cradle_arms = []
    for sx in (+1.0, -1.0):
        pts_arm = [(sx*13.5,-1.0,143.0),(sx*20.0,-3.0,159.0),(sx*27.5,-4.5,176.0),(sx*21.0,-3.5,196.0)]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_arm, [4.6,4.0,3.4,2.5],[3.8,3.4,2.9,2.1], n_samples=14))
        pts_back = [(sx*10.0,10.0,143.0),(sx*15.5,13.5,176.0),(sx*14.5,13.5,208.0)]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_back, [3.8,3.4,2.7],[3.4,3.0,2.4], n_samples=10))

    # Slender elongated double-terminated emerald quartz crystal (`Z=330..452`) embraced by thick gnarled living roots!
    crystal = dg.revolve_profile_rz([(0,330),(13.2,354),(15.0,366),(15.0,410),(12.8,422),(0,452)], segs=6)

    bronze_grp = dg.batch_union([cuff, *cuff_orn, cradle_mid, *cradle_arms, vines, *shaft_rivs])
    mono = osc.fuse_organic_with_forged_metal([skull, antlers, vines, leather], [oak, *shaft_rivs, cuff, *cuff_orn, cradle_mid, *cradle_arms, crystal])
    parts = {
        "aged_bone_skull_antlers": ("aged_bone", dg.batch_union([skull, antlers]), 38.0),
        "bronze_cuff_vines": ("antique_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", oak, 38.0),
        "dark_leather_grip": ("espresso_leather", leather, 38.0),
        "emerald_crystal": ("emerald_gem", crystal, 14.0),
    }
    return mono, parts


if __name__ == "__main__":
    p = get_v5_paths()
    # 1. Build all V5_R4 hero Blender Multires sculpts first!
    _run_blender_r4(p["components"], {"only": ["dragon", "wolf", "stag"]})

    # 2. Run full V5_R4 hybrid assembly, 25um simplify, 100% watertight QA, Cycles OPTIX 44-sample renders & CV!
    results = run_v5_round(
        cand_id="V5_R4",
        samples=44,
        build_overrides={
            "O1_Dragon_Crossguard_Dagger": build_o1_v5r4,
            "O2_Wolf_Pommel_Norse_Hammer": build_o2_v5r4,
            "O3_Antler_Bone_Druid_Staff_Head": build_o3_v5r4,
        },
    )

    # 3. Compose BOTH Blind Shuffled A/B Showdowns:
    #    (a) `Prev Best Champion vs V5_R4` (O1: V5_R2 vs V5_R4; O2: V5_R3 vs V5_R4; O3: V5_R3 vs V5_R4)
    #    (b) `V4_R8 vs V5_R4` Generational Showdown!
    prev_champ = {
        "O1_Dragon_Crossguard_Dagger": "V5_R2",
        "O2_Wolf_Pommel_Norse_Hammer": "V5_R3",
        "O3_Antler_Bone_Druid_Staff_Head": "V5_R3",
    }
    for idx, (aid, prev_id) in enumerate(prev_champ.items()):
        r4_plate = Path(results[aid]["standalone_plate"])
        prev_plate = p["props"] / aid / prev_id / f"{aid}_{prev_id}_StandalonePlate.png"
        v4_plate = p["v4_props"] / aid / "V4_R8" / f"{aid}_V4_R8_StandalonePlate.png"
        if prev_plate.is_file():
            compose_blind_ab_sheet(prev_plate, r4_plate, p["ab"] / f"{aid}_PrevBest_vs_V5R4_BlindAB.jpg", p["ab"] / f"{aid}_PrevBest_vs_V5R4_key.json", prev_id, "V5_R4", seed=810 + idx)
        if v4_plate.is_file():
            compose_blind_ab_sheet(v4_plate, r4_plate, p["ab"] / f"{aid}_V4_vs_V5R4_BlindAB.jpg", p["ab"] / f"{aid}_V4_vs_V5R4_key.json", "V4_R8", "V5_R4", seed=910 + idx)
    print("[V5_R4_MASTERWORK] COMPLETE!")
