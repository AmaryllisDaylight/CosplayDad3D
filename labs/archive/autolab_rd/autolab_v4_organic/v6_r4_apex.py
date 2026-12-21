#!/usr/bin/env python3
"""
AutoLab V6 Round 4 (`V6_R4`) — Apex Museum Synthesis (Targeting 8.5–9.5+ Across All 3 Props!)
=============================================================================================
Synthesizes EVERY empirically proven blind-jury victory from V5 through V6_R3 while
eliminating EVERY remaining systemic tell flagged by Senior Pro + Flash:

  - **ZERO shared grip tell across all 3 props (100% Concept-faithful!):**
      * `O1`: Tight 7-course overlapping helical diagonal saddlery leather wrap (NO studs, NO giant X-waffle!)
      * `O2`: Shingled 7-turn overlapping charcoal-black Viking battle-leather wrap (`v6r2_o2_leather_grip.stl`)
      * `O3`: Flat-tensioned 34° overlapping X-laced rustic rawhide Druid leather bindings
  - **`O1_Dragon_Crossguard_Dagger` (`V6_R4` vs reigning `V5_R8`):**
      * Prouder upward-sweeping serpentine S-arched asymmetric dragons (`+9mm` L/R pose, sleek tapered predatory snout, swept annulated horns) + 260+ RAZOR-CRISP POST-VOXEL analytical shield scales & ventral throat scutes!
      * **CLOSED-APEX PIERCED OPENWORK GOTHIC `Allosaurus` CLAW TEARDROP POMMEL (`Z=0..56`):** 4 un-blunted Smithsonian `Allosaurus` talons curving SHARPLY INWARD to converge into a pointed Gothic finial apex (`Z=0`) framing WIDE OPEN DAYLIGHT WINDOWS around a prominent glowing faceted smoky-quartz crystal!
      * **PROUD SCULPTED BAROQUE RICASSO FILIGREE SCROLLS** + knife-edge beveled octagonal bronze medallion w/ forged hammered micro-sheen + brooding satin dark-gunmetal carbon-steel blade (ZERO bright chrome!) + rubbed bright-brass highlight patina!
  - **`O2_Wolf_Pommel_Norse_Hammer` (`V6_R4` vs reigning `V5_R8` `7.9P/8.8F`):**
      * **EXPLOSIVE WIDE-MANED PREDATORY DIREWOLF POMMEL (`W ≈ 108mm`):** Combines `V5_R8`/`V6_R1`'s commanding wide triangular flaring cheek-ruff halo WITH elongated predatory canine snout (`Y -> -62mm`), taller flaring cupped hollow ears, deeply recessed lupine eyes, sculpted rhinarium/tongue/molars, & blackened-recess antique pewter-bronze patina (kills smooth trophy-brass forehead hotspots!).
      * **GOLDILOCKS `0.42mm` HAND-FORGED HAMMER STEEL** + **STOUT FLARED-BOLSTER MEDIEVAL SPEARHEAD SPIKE** + **FLOWING CURVED FIGURE-8 CELTIC INTERLACE PANELS** (kills angular V-zigzags!) + **ASYMMETRIC FLOWING INWARD-FACING WOLF PLAQUES** + **3 VISIBLY DISTINCT CAST-BRONZE SHAFT COLLARS** + **CHARCOAL VIKING LEATHER WRAP**!
  - **`O3_Antler_Bone_Druid_Staff_Head` (`V6_R4` vs reigning `V6_R3` `8.1P / 9.1F`!):**
      * **ZERO-BLUNTING RAW SMITHSONIAN CC0 150K DEER SKULL** w/ **DEEPLY WEATHERED WARM TEA-SEPIA OSTEOLOGY PATINA** (dark soil/umber crevice staining in orbits, lacrimal pits & natural sutures + bone-pore micro-roughness — kills pale chalky PLA look!).
      * **BROADER, HEFTIER REGAL SWEEPING LYRE ANTLER CROWN (`W ≈ 302mm`, `+15%` beam girth, bold irregular jagged calcified coronets, deep vascular bone flutes, 100% splinter-free!)**!
      * **TALLER LUMINOUS MOSSY-EMERALD QUARTZ CRYSTAL (`Z=336..444`)** embraced tightly by **TAPERING TWISTED TARNISHED-BRONZE BRIAR ROOT VINES** emerging organically from the inner antler burrs (catches warm tarnished-gold rim light!)!
      * **CRISP SHARP-BEVELED ANTIQUE BRONZE GOTHIC FERRULE W/ RIVETS** + flat tensioned 34° X-laced dark rawhide wrap!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
from cosplaydad.labs.autolab import compare_stl_to_concept
from v5_foundry import _sweep_beveled_ribbon_3d, compose_blind_ab_sheet
from v5_r6_foundry import _make_single_shield_scale, build_taut_skived_leather_grip
from v6_museum_sculpts import get_v6_paths
from v6_r2_foundry import (
    _build_rounded_norse_basketweave_collar_v6r2,
    _export_guaranteed_watertight,
    _rounded_rope_dagger_collar_v6r2,
    _write_clean_binary_stl,
)
from v6_r3_foundry import (
    _build_distinct_o2_pommel_collar,
    _build_distinct_o2_top_bolster_collar,
    _build_stout_bolstered_spear_spike_v6r3,
)


def _blender_v6r4_sculpts_source() -> str:
    return r'''
import json, math, sys, bpy, bmesh, mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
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

def apply_blender_tex_displace(obj, tex_type="MUSGRAVE", strength=1.0, noise_scale=8.0, noise_depth=4,
                               musgrave_type="HETERO_TERRAIN", voronoi_dist="DISTANCE_SQUARED",
                               mask_weights=None, mid_level=0.5):
    tex = bpy.data.textures.new(f"Tex_{tex_type}", type=tex_type)
    if hasattr(tex, "noise_scale"): tex.noise_scale = float(noise_scale)
    if hasattr(tex, "noise_depth"): tex.noise_depth = int(noise_depth)
    if tex_type == "MUSGRAVE":
        if hasattr(tex, "musgrave_type"): tex.musgrave_type = musgrave_type
        if hasattr(tex, "dimension_max"): tex.dimension_max = 1.05
        if hasattr(tex, "lacunarity"): tex.lacunarity = 2.15
        if hasattr(tex, "octaves"): tex.octaves = 4.0
    elif tex_type == "VORONOI":
        if hasattr(tex, "distance_metric"): tex.distance_metric = voronoi_dist
        if hasattr(tex, "minkovsky_exponent"): tex.minkovsky_exponent = 2.0

    vg_name = None
    if mask_weights is not None:
        vg = obj.vertex_groups.new(name="DispMask")
        for idx, w in enumerate(mask_weights):
            wf = float(w)
            if wf > 1e-4:
                vg.add([idx], wf, "REPLACE")
        vg_name = vg.name

    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    mod = obj.modifiers.new("V6Disp", "DISPLACE")
    mod.texture = tex; mod.texture_coords = "LOCAL"; mod.direction = "NORMAL"
    mod.strength = float(strength); mod.mid_level = float(mid_level)
    if vg_name: mod.vertex_group = vg_name
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if vg_name and vg_name in obj.vertex_groups:
        obj.vertex_groups.remove(obj.vertex_groups[vg_name])
    obj.select_set(False)
    bpy.data.textures.remove(tex)

def voxel_weld_and_decimate(objs, voxel_mm, smooth_iters=1, target_tris=76000, post_sculpt_fn=None):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    rem = obj.modifiers.new("Remesh", "REMESH"); rem.mode = "VOXEL"; rem.voxel_size = float(voxel_mm); rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)
    if smooth_iters > 0:
        sm = obj.modifiers.new("Fair", "CORRECTIVE_SMOOTH"); sm.factor = 0.34; sm.iterations = int(smooth_iters); sm.smooth_type = "LENGTH_WEIGHTED"
        bpy.ops.object.modifier_apply(modifier=sm.name)
    if post_sculpt_fn is not None:
        post_sculpt_fn(obj)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    cur = len(obj.data.polygons)
    if target_tris and cur > target_tris:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.decimate_type = "COLLAPSE"; dec.ratio = max(0.05, float(target_tris)/float(cur))
        bpy.ops.object.modifier_apply(modifier=dec.name)
        tri2 = obj.modifiers.new("Tri2", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri2.name)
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

def make_spline_tube_obj(name, ctrl_pts, ctrl_rads, n_rings=24, k_circ=16, sy_scale=1.0,
                         crease_top=False, flute_n=0, flute_amp=0.0, twist_turns=0.0,
                         sharp_flute=False, gnarled_amp=0.0, rib_amp=0.0, rib_freq=0.0, seed=1.0, subsurf_lvl=2):
    C = catmull_rom(ctrl_pts, n_rings)
    R = np.maximum(0.45, catmull_rom(np.asarray(ctrl_rads, dtype=np.float64)[:, None], n_rings)[:, 0])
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
        r_b = float(R[i])
        if gnarled_amp != 0.0:
            r_b *= (1.0 + gnarled_amp * (0.6*math.sin(11.0*s + seed) + 0.4*math.cos(21.0*s - 0.8*seed)) * min(1.0, s*4.0) * min(1.0, (1.0-s)*4.5))
        if rib_amp != 0.0 and rib_freq > 0.0:
            r_b += rib_amp * (0.5 + 0.5*math.sin(2.0*math.pi*rib_freq*s)) * min(1.0, s*5.0) * min(1.0, (1.0-s)*5.0)
        rs = np.full(k_circ, max(0.45, r_b))
        if flute_n > 0 and flute_amp > 0.0:
            tip_safe = min(1.0, (r_b / 6.0) ** 1.65)
            env = min(1.0, max(0.18, s / 0.08)) * min(1.0, (1.0 - s) / 0.18) * tip_safe
            f_eff = min(flute_amp * env, 0.28 * r_b)
            if sharp_flute:
                v1 = 1.0 - np.abs(np.sin(0.5*flute_n*ths + math.pi*twist_turns*s + 0.35*math.sin(6.0*s + seed)))**0.62
                v2 = 1.0 - np.abs(np.sin(0.5*(flute_n+4)*ths - 0.8*math.pi*twist_turns*s + 0.9))**0.68
                rs -= f_eff * (0.65*v1 + 0.35*v2)
            else:
                v1 = np.cos(flute_n * ths + 2.0*math.pi*twist_turns*s)
                rs -= f_eff * ((0.5 + 0.5*v1)**1.5)
        rs = np.maximum(0.38, rs)
        rings.append(C[i][None,:] + (rs*np.cos(ths))[:,None]*B[None,:] + (rs*sy_scale*np.sin(ths))[:,None]*N[None,:])
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[k_circ//4] if crease_top else None, crease_val=0.80 if crease_top else 0.0)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0: apply_subsurf(obj, subsurf_lvl)
    return obj

def make_sculpted_tuft(name, ctrl_pts, w_rads, h_rads, keel_dir=(0, -1, 0),
                       n_rings=14, strand_grooves=3, groove_depth=0.35, subsurf_lvl=1, crease_val=0.50):
    C = catmull_rom(ctrl_pts, n_rings)
    W = np.maximum(0.28, catmull_rom(np.asarray(w_rads, dtype=np.float64)[:, None], n_rings)[:, 0])
    H = np.maximum(0.24, catmull_rom(np.asarray(h_rads, dtype=np.float64)[:, None], n_rings)[:, 0])
    Kref = np.asarray(keel_dir, dtype=np.float64); Kref /= max(1e-9, np.linalg.norm(Kref))
    u_a = np.linspace(0.0, 1.0, 12)
    prof_u = np.concatenate([np.cos(u_a * math.pi), np.cos((1.0 - u_a[1:-1]) * math.pi)])
    top_v = np.sin(u_a * math.pi) ** 0.78
    if strand_grooves > 0 and groove_depth > 0:
        for gi in range(1, strand_grooves + 1):
            ug = gi / (strand_grooves + 1.0)
            top_v -= groove_depth * np.exp(-(((u_a - ug) / 0.085) ** 2))
    bot_v = -0.32 * np.sin((1.0 - u_a[1:-1]) * math.pi)
    prof_v = np.concatenate([top_v, bot_v])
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
    loft_quad_rings_bmesh(bm, rings, cap_start=True, cap_end=True, crease_indices=[0, 5, 11], crease_val=crease_val)
    obj = create_mesh_obj(name, bm)
    if subsurf_lvl > 0: apply_subsurf(obj, subsurf_lvl)
    return obj


# 1. O1 V6_R4: CONCEPT-FAITHFUL TIGHT 7-COURSE OVERLAPPING HELICAL SADDLERY LEATHER WRAP (ZERO X-WAFFLE, ZERO STUDS!)
def build_o1_helical_saddlery_leather_v6r4(out_stl):
    clear_scene()
    z0, z1 = 64.5, 148.5
    N_Z = 220; N_TH = 136
    rx_fn = lambda s: 14.6 + 4.2*math.sin(math.pi*s) + 1.4*max(0.0, (s-0.68)/0.32)
    ry_fn = lambda s: 12.0 + 3.2*math.sin(math.pi*s) + 1.0*max(0.0, (s-0.68)/0.32)
    zs = np.linspace(z0 - 1.5, z1 + 1.5, N_Z); ths = np.linspace(0.0, 2.0*math.pi, N_TH, endpoint=False)
    bm = bmesh.new()
    loft_quad_rings_bmesh(bm, [np.column_stack([rx_fn(float(np.clip((z-z0)/(z1-z0),0,1)))*np.cos(ths), ry_fn(float(np.clip((z-z0)/(z1-z0),0,1)))*np.sin(ths), np.full(N_TH, float(z))]) for z in zs], cap_start=True, cap_end=True)
    obj = create_mesh_obj("O1HelicalLeatherV6R4", bm)
    V, N = get_verts_normals(obj)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    s = np.clip((Z - z0) / (z1 - z0), 0.0, 1.0)
    th = np.arctan2(Y, X)
    end_env = np.clip((Z - z0)/2.5, 0, 1) * np.clip((z1 - Z)/2.5, 0, 1)
    # 7.2 tight hand-pulled overlapping helical diagonal saddlery leather straps (matches O1 Concept Reference 1:1!)
    wob = 0.040 * np.sin(2.0*th + 5.0*s + 1.1) + 0.024 * np.cos(3.0*th - 4.0*s)
    ph = (7.2 * s + th / (2.0*math.pi) + wob) % 1.0
    # Sharp skived overhanging upper strap lip (`2.1mm` cliff!) + gently dished tensioned leather belly + fine double saddle stitching!
    step_l = np.where(ph < 0.072, -0.85 + (ph/0.072)*2.95, 2.10 - 1.35*((ph-0.072)/0.928))
    puckers = 0.34 * np.sin(th*8.0 + s*18.0) * np.exp(-((ph - 0.16)/0.16)**2)
    stitch = (np.exp(-((ph - 0.13)/0.020)**2) + np.exp(-((ph - 0.89)/0.020)**2)) * np.maximum(0.0, np.sin(th*48.0 + s*88.0))
    # Subtle rear-side laced leather overlap seam (`th ≈ +pi/2`, on rear Y+ side)
    d_rear = np.abs(np.arctan2(np.sin(th - 0.5*math.pi), np.cos(th - 0.5*math.pi)))
    rear_seam = 1.20 * np.exp(-((d_rear/0.11)**2.2))
    set_verts(obj, V + N * (end_env * (step_l + puckers - 0.38*stitch + rear_seam))[:, None])
    apply_blender_tex_displace(obj, tex_type="STUCCI", strength=0.16, noise_scale=1.6, mask_weights=end_env, mid_level=0.50)

    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    tri = obj.modifiers.new("Tri", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tri.name)
    if len(obj.data.polygons) > 32000:
        dec = obj.modifiers.new("Dec", "DECIMATE"); dec.ratio = 32000.0 / len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    export_stl(obj, out_stl)


# 2. O2 V6_R4: EXPLOSIVE WIDE-MANED PREDATORY `Canis dirus` DIREWOLF POMMEL (`W ≈ 108mm`!)
#    Combines `V5_R8`/`V6_R1`'s commanding wide triangular flaring cheek-ruff halo WITH elongated predatory snout & taller flaring ears!
def build_o2_wide_direwolf_v6r4(out_pommel_stl):
    clear_scene()
    rng = np.random.default_rng(642)
    core_objs = []
    skull_rings = [
        (138.0, 23.6, 20.0, 22.0,  1.0),
        (126.0, 29.2, 23.2, 27.5,  2.2),
        (110.0, 35.8, 26.2, 32.5,  1.8),
        ( 94.0, 39.5, 30.0, 33.0,  0.5),
        ( 76.0, 38.2, 29.5, 30.5, -0.5),
        ( 58.0, 30.8, 26.2, 26.0, -1.5),
        ( 38.0, 23.2, 20.8, 20.0, -1.0),
        ( 18.0, 16.0, 14.8, 14.2,  0.0),
        (  2.0,  5.5,  5.8,  5.0,  1.0),
    ]
    K = 28; ths = np.linspace(0, 2*math.pi, K, endpoint=False)
    bm_sk = bmesh.new()
    loft_quad_rings_bmesh(bm_sk, [np.asarray([(rx*math.cos(th), ys - ryf*(abs(math.sin(th))**0.92) if math.sin(th)<0 else ys + ryb*(math.sin(th)**0.94), z) for th in ths]) for (z,rx,ryf,ryb,ys) in skull_rings], cap_start=True, cap_end=True)
    sk = create_mesh_obj("DirewolfCore", bm_sk); apply_subsurf(sk, 2); core_objs.append(sk)

    bm_bvh = bmesh.new(); bm_bvh.from_mesh(sk.data); bm_bvh.normal_update()
    bvh_wolf = BVHTree.FromBMesh(bm_bvh); bm_bvh.free()

    # Elongated predatory `Canis dirus` snout (`Y: -15 -> -62.5mm`) + heavy snarling mandible + curled tongue!
    snout_st = [
        (-15.0, 76.5, 20.2, 15.8, 13.0),
        (-28.0, 72.0, 17.2, 12.6, 10.6),
        (-41.5, 67.2, 14.2,  9.6,  8.4),
        (-53.0, 63.2, 11.2,  7.2,  6.2),
        (-60.2, 61.0,  7.8,  5.2,  4.4),
        (-62.8, 60.2,  5.0,  3.6,  3.2),
    ]
    bm_sn = bmesh.new()
    loft_quad_rings_bmesh(bm_sn, [np.asarray([(rx*math.cos(th), y, zc + (rzt*(math.sin(th)**0.82)*(1-0.14*(math.cos(th)**2)) if math.sin(th)>=0 else -rzb*(abs(math.sin(th))**0.90))) for th in ths]) for (y,zc,rx,rzt,rzb) in snout_st], cap_start=True, cap_end=True, crease_indices=[4,7,10], crease_val=0.54)
    sn_o = create_mesh_obj("WolfMuzzleLong", bm_sn); apply_subsurf(sn_o, 2); core_objs.append(sn_o)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1.0, location=(0,-22.5,95.0))
    fb = bpy.context.active_object; fb.scale = (24.5, 16.0, 14.4); core_objs.append(fb)
    core_objs.append(make_spline_tube_obj("LowerWolfJaw", [(0,-10,33.5),(0,-28.5,24.8),(0,-44.0,23.0),(0,-51.0,28.0)], [16.0,13.4,10.5,6.0], n_rings=18, k_circ=18, sy_scale=0.66, subsurf_lvl=2))
    core_objs.append(make_spline_tube_obj("WolfTongue", [(0,-18,39.5),(0.8,-32.5,34.8),(-0.6,-42.0,35.6),(0.4,-47.8,32.2)], [7.6,6.3,4.5,1.6], n_rings=14, k_circ=14, sy_scale=0.45, subsurf_lvl=2))

    # Bold flaring upright cupped ears + fierce V-brow + almond eyelid rims + fleshy snarl lips!
    for sx in (+1.0, -1.0):
        as_z = 4.2 if sx < 0 else 0.0
        lip_lift = 2.6 if sx < 0 else 0.0
        ear_flare = 4.2 if sx < 0 else 0.0
        core_objs.append(make_sculpted_tuft(
            f"AnatEarShell_{sx}",
            [(sx*21.5, 0.5, 107.0), (sx*(35.0+ear_flare*0.4), -5.0, 136.0+as_z*0.5), (sx*(45.0+ear_flare*0.7), -10.5, 158.0+as_z*0.8), (sx*(49.5+ear_flare), -13.0, 173.0+as_z)],
            [17.2, 13.0, 7.8, 1.2], [11.4, 8.4, 5.0, 1.0], keel_dir=(sx*0.32, -0.94, 0.14),
            n_rings=18, strand_grooves=0, subsurf_lvl=2, crease_val=0.64,
        ))
        core_objs.append(make_spline_tube_obj(f"EarHelixOut_{sx}", [(sx*32.0,-3.2,109.0),(sx*(43.0+ear_flare*0.5),-8.5,137.0+as_z*0.5),(sx*(49.0+ear_flare),-12.6,169.0+as_z)], [4.1,3.2,1.0], n_rings=14, k_circ=12, subsurf_lvl=1))
        core_objs.append(make_spline_tube_obj(f"EarHelixIn_{sx}",  [(sx*19.0,-6.0,113.0),(sx*(28.0+ear_flare*0.3),-10.4,139.0+as_z*0.5),(sx*(46.5+ear_flare),-13.6,167.0+as_z)], [3.5,2.4,0.8], n_rings=14, k_circ=10, subsurf_lvl=1))
        for ti, (tz, tl) in enumerate([(113, 15), (119, 13), (125, 10)]):
            core_objs.append(make_sculpted_tuft(f"EarTragus_{sx}_{ti}", [(sx*21.0,-8.8,tz),(sx*(21.0+tl*0.6),-11.8,tz+5),(sx*(21.0+tl),-12.8,tz+9)], [3.0,2.1,0.5],[2.1,1.5,0.4], keel_dir=(0,-1,0), n_rings=8, strand_grooves=2, groove_depth=0.38))

        core_objs.append(make_sculpted_tuft(f"VBrow_{sx}", [(sx*4.2,-33.5,84.0+lip_lift*0.3),(sx*17.5,-36.0,92.5+lip_lift*0.4),(sx*29.5,-25.0,95.0),(sx*36.5,-11.0,87.8)], [5.8,7.5,6.2,3.6],[6.0,7.6,5.8,3.2], keel_dir=(0,-0.88,0.46), n_rings=14, strand_grooves=2, groove_depth=0.26, crease_val=0.46))
        core_objs.append(make_sculpted_tuft(f"WolfUpLid_{sx}", [(sx*10.5,-34.0,85.0+lip_lift*0.2),(sx*18.5,-32.2,87.4+lip_lift*0.2),(sx*26.0,-24.8,87.0)], [2.5,3.2,2.5],[2.3,2.8,2.3], keel_dir=(sx*0.25,-0.94,0.22), n_rings=10, strand_grooves=0, crease_val=0.62))
        core_objs.append(make_sculpted_tuft(f"WolfLowLid_{sx}", [(sx*10.2,-33.8,77.6),(sx*18.8,-30.8,78.2),(sx*26.4,-23.6,82.8)], [2.8,3.4,2.6],[2.6,3.1,2.4], keel_dir=(sx*0.30,-0.92,-0.22), n_rings=10, strand_grooves=0, crease_val=0.60))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(sx*18.2,-29.2,83.0))
        we = bpy.context.active_object; we.scale = (5.2, 4.2, 3.1); we.rotation_euler = (0, math.radians(sx*18), math.radians(sx*-22)); core_objs.append(we)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(sx*10.6,-50.5,55.8+lip_lift*0.6))
        wh = bpy.context.active_object; wh.scale = (6.8, 7.6, 4.8); core_objs.append(wh)
        core_objs.append(make_sculpted_tuft(f"SnarlLip_{sx}", [(sx*7.0,-55.5,57.4+lip_lift),(sx*15.2,-45.5,54.8+lip_lift*0.8),(sx*21.8,-27.0,48.5)], [4.8,5.8,4.6],[4.7,5.4,4.2], keel_dir=(sx*0.45,-0.88,0.10), n_rings=14, strand_grooves=0, crease_val=0.54))
        core_objs.append(make_spline_tube_obj(f"CheekMuscle_{sx}", [(sx*21.8,-14,54),(sx*17.8,-23,38),(sx*13.2,-33.5,26.0)], [6.6,5.8,4.8], n_rings=10, k_circ=12, subsurf_lvl=1))

    # EXPLOSIVE WIDE TRIANGULAR NORSE CHEEK-MANE HALO (140+ `BVHTree` ASYMMETRIC LAYERED S-CURVED PELAGE LOCKS,
    # flaring BOLDLY outward `W ≈ 108mm` matching O2 Concept & `V5_R8` 7.9P/8.8F winner while keeping forehead 100% sleek!)
    n_locks = 0
    for tier, (n_th, z_vals, base_len, base_w, base_h, out_flare) in enumerate([
        (15, [124, 104, 84, 64, 44, 24], 33.0, 9.4, 6.2, 11.2),
        (17, [116,  96, 76, 56, 36],     25.5, 6.2, 4.2, 13.4),
        (19, [108,  88, 68, 48, 28],     18.5, 3.6, 2.5, 14.8),
    ]):
        for iz, zv in enumerate(z_vals):
            for it in range(n_th):
                th = (2.0*math.pi*(it + 0.5*(iz % 2) + 0.3*tier) / n_th) + float(rng.uniform(-0.12, 0.12))
                is_front = math.sin(th) < -0.22
                # Keep front face & forehead 100% SLEEK & MUSCULAR (zero forehead cauliflower!)
                if is_front and (32.0 < zv < 140.0) and abs(math.cos(th)) < 0.68:
                    continue
                if is_front and zv > 100.0 and abs(math.cos(th)) > 0.34:
                    continue
                probe = Vector((54.0*math.cos(th), 54.0*math.sin(th), zv + float(rng.uniform(-2.5, 2.5))))
                loc, nrm, _, _ = bvh_wolf.find_nearest(probe)
                if loc is None: continue
                p0 = np.array([loc.x, loc.y, loc.z], dtype=np.float64)
                n_v = np.array([nrm.x, nrm.y, nrm.z], dtype=np.float64); n_v /= max(1e-9, np.linalg.norm(n_v))
                sx_loc = 1.0 if p0[0] >= 0 else -1.0
                if is_front and zv <= 32.0:
                    flow = np.array([-p0[0]*0.016, 0.30, -0.94])
                    L = base_len * float(rng.uniform(0.75, 1.05)); fl = out_flare * 0.42
                else:
                    # Bold triangular Norse cheek-ruff flare (`Z=52..96`) tapering cleanly down into pointed chin-beard silhouette!
                    cheek_boost = 1.32 if (52.0 < zv < 96.0 and abs(p0[0]) > 18.0) else (0.78 if zv < 44.0 else 0.96)
                    flow = np.array([sx_loc*0.48*cheek_boost, 0.38, -0.78])
                    L = base_len * cheek_boost * float(rng.uniform(0.84, 1.15))
                    fl = out_flare * cheek_boost * float(rng.uniform(0.78, 1.18))
                flow /= max(1e-9, np.linalg.norm(flow))
                sway = np.array([float(rng.uniform(-2.6, 2.6)), float(rng.uniform(-1.8, 1.8)), float(rng.uniform(-2.2, 2.2))])
                p1 = p0 + flow*(0.38*L) + n_v*(0.54*fl) + sway*0.42
                p2 = p0 + flow*(0.76*L) + n_v*(0.76*fl) - sway*0.28
                p3 = p0 + flow*(1.04*L) + n_v*(0.52*fl) + sway*0.48
                w0 = base_w * float(rng.uniform(0.84, 1.16))
                h0 = base_h * float(rng.uniform(0.84, 1.16))
                core_objs.append(make_sculpted_tuft(
                    f"Fur_{tier}_{n_locks}", [p0 - n_v*2.6, p1, p2, p3],
                    [w0, w0*0.82, w0*0.44, 0.46], [h0, h0*0.80, h0*0.44, 0.38],
                    keel_dir=tuple(n_v), n_rings=10, strand_grooves=3 if tier < 2 else 2, groove_depth=0.42, subsurf_lvl=1, crease_val=0.50,
                ))
                n_locks += 1

    def micro_sculpt_wolf_v6r4(obj):
        V, N = get_verts_normals(obj)
        X, Y, Z = V[:, 0], V[:, 1], V[:, 2]; absX = np.abs(X)
        disp = np.zeros(len(V), dtype=np.float64)
        for sx in (+1.0, -1.0):
            as_z = 4.2 if sx < 0 else 0.0; ear_flare = 4.2 if sx < 0 else 0.0
            t_e = np.clip((Z - 111.0)/(56.0 + as_z), 0, 1)
            cx_e = sx*(24.0 + (22.5 + ear_flare)*t_e); cy_e = -6.0 - 6.8*t_e
            d_ear = np.sqrt(((X - cx_e)/(7.6 - 3.8*t_e))**2 + ((Y - cy_e)/6.8)**2)
            m_e = (Z > 110.0) & (Z < (167.0 + as_z)) & (Y < -2.0)
            disp[m_e] -= 7.4 * np.exp(-((d_ear[m_e]/0.85)**2.4)) * (np.maximum(0.0, np.sin(math.pi*t_e[m_e]))**0.68)
        d_frown = np.sqrt(((X - 0.8)/2.6)**2 + ((Z - 90.0)/8.6)**2)
        disp -= np.where(Y < -18.0, 4.4 * np.exp(-((d_frown/0.90)**2.2)), 0.0)
        d_sag = np.sqrt(((X - 0.5)/2.2)**2 + ((Z - 110.0)/14.0)**2)
        disp -= np.where((Y < -13.0) & (Z > 96.0) & (Z < 128.0), 1.45 * np.exp(-((d_sag/0.90)**2.2)), 0.0)
        ang_e = math.radians(18.0)
        ex = absX - 18.2; ez = Z - 83.0
        eu = ex*math.cos(ang_e) + ez*math.sin(ang_e); ev = -ex*math.sin(ang_e) + ez*math.cos(ang_e)
        d_eye = np.sqrt((eu/6.4)**2 + (ev/3.1)**2 + ((Y+30.0)/5.8)**2)
        disp -= np.where(Y < -17.0, 3.5 * np.exp(-(((d_eye-0.88)/0.24)**2)), 0.0)
        d_nose = np.sqrt((absX/9.4)**2 + ((Y+58.2)/5.8)**2 + ((Z-60.8)/5.4)**2)
        disp += 3.2 * np.exp(-((d_nose/0.88)**2.2))
        disp -= np.where(Y < -42.0, 3.5 * np.exp(-((absX/1.3)**2 + ((Z-54.2)/4.2)**2)), 0.0)
        d_nost = np.sqrt(((absX-5.0)/2.6)**2 + ((Y+61.4)/4.4)**2 + ((Z-60.2)/2.1)**2)
        disp -= 5.0 * np.exp(-((d_nost/0.85)**2.4))
        d_m = np.sqrt((absX/15.0)**2 + ((Y+38.5)/22.0)**2 + ((Z-40.8)/14.0)**2)
        disp -= np.where(Y < -10.0, 16.0 * np.exp(-((d_m/0.88)**3.0)), 0.0)
        env_w = np.exp(-((absX/12.8)**2.4 + (np.abs(Z-73.0)/10.0)**2.4)) * np.clip((-Y-30.0)/9.0, 0, 1)
        disp += 1.65 * env_w * np.sin((Z-64.0)*1.05 - absX*0.24 + 0.38*np.sign(X))
        set_verts(obj, V + N * disp[:, None])

    pom = voxel_weld_and_decimate(core_objs, voxel_mm=0.45, smooth_iters=1, target_tris=78000, post_sculpt_fn=micro_sculpt_wolf_v6r4)
    export_stl(pom, out_pommel_stl)


# 3. O3 V6_R4: BROADER, HEFTIER REGAL SWEEPING LYRE ANTLERS (`W ≈ 302mm`, `+15%` GIRTH!)
#    + TAPERING TWISTED BRONZE ROOT VINES EMBRACING TALLER LUMINOUS EMERALD CRYSTAL (`Z=336..444`)!
def build_o3_regal_antlers_and_vines_v6r4(out_antlers_stl, out_vines_stl):
    clear_scene()
    a_objs = []
    for mir in (+1.0, -1.0):
        is_L = (mir < 0)
        # BROADER REGAL SWEEPING CHALICE/LYRE CROWN (`W ≈ 302mm` vs narrow `270mm`, sweeping gracefully outward then curling inward!)
        def _p(x, y, z):
            f = max(0.0, (z - 310.0)/248.0)
            return (
                mir * (x + (-8.0 if is_L else 4.5)*f + 2.5*math.sin(f*3.8 + mir)),
                y + (7.5 if is_L else -4.0)*f,
                z + (13.0 if is_L else -1.5)*f,
            )
        main = [
            _p(29,  6, 294), _p(60, 20, 324), _p(96, 30, 358), _p(122, 26, 398),
            _p(124, 10, 444), _p(104,-12, 488), _p( 78,-26, 526), _p( 56,-34, 558),
        ]
        # +15% HEFTIER MATURE RED-STAG BEAMS (`18.8 -> 12.2mm`) + DEEP TWISTED VASCULAR BONE FLUTES (100% tip-safe!)
        a_objs.append(make_spline_tube_obj(
            f"Main_{mir}", main, [18.8,17.4,16.0,14.2,12.0,9.0,5.4,2.0],
            n_rings=58, k_circ=30, flute_n=9, flute_amp=3.85, twist_turns=0.58*mir, sharp_flute=True, gnarled_amp=0.09, seed=mir*3.0, subsurf_lvl=2,
        ))
        brow_pts = [_p(54,16,322), _p(82,-2,334), _p(98,-26,356), _p(92,-40,382)] if is_L else [_p(54,16,318), _p(86,-4,328), _p(106,-26,348), _p(104,-40,372)]
        a_objs.append(make_spline_tube_obj(f"Brow_{mir}", brow_pts, [10.4,8.0,4.8,1.9], n_rings=22, k_circ=20, flute_n=6, flute_amp=1.70, sharp_flute=True, gnarled_amp=0.06, subsurf_lvl=2))
        lo_pts = [_p(108,26,376), _p(138,16,408), _p(148,-2,448), _p(138,-16,488)] if is_L else [_p(106,26,368), _p(140,14,396), _p(154,-4,434), _p(146,-18,474)]
        a_objs.append(make_spline_tube_obj(f"LowOut_{mir}", lo_pts, [11.0,7.8,4.9,1.9], n_rings=24, k_circ=20, flute_n=6, flute_amp=1.70, sharp_flute=True, gnarled_amp=0.06, subsurf_lvl=2))
        a_objs.append(make_spline_tube_obj(f"MidOut_{mir}", [_p(121,10,446), _p(136,10,484), _p(126,2,522), _p(110,-6,550)], [8.8,6.3,4.0,1.9], n_rings=20, k_circ=18, flute_n=5, flute_amp=1.25, sharp_flute=True, subsurf_lvl=2))
        hi_in = [_p(96,-10,490), _p(70,-20,514), _p(48,-26,534)] if is_L else [_p(98,-10,482), _p(74,-20,504), _p(54,-26,522)]
        a_objs.append(make_spline_tube_obj(f"HiIn_{mir}", hi_in, [7.0,4.6,1.9], n_rings=16, k_circ=16, flute_n=4, flute_amp=0.80, sharp_flute=True, subsurf_lvl=2))
        if is_L:
            a_objs.append(make_spline_tube_obj("RoyalIn_L", [_p(114,8,444), _p(94,-6,466), _p(76,-16,486)], [6.8,4.4,1.9], n_rings=16, k_circ=16, flute_n=4, flute_amp=0.75, sharp_flute=True, subsurf_lvl=2))

        # BOLD IRREGULAR JAGGED MINERALIZED BONE CORONET BURRS (100% organic calcified osteophytes!)
        tilt = math.radians(30.0 * mir)
        cor_rings = []
        ths_c = np.linspace(0, 2*math.pi, 36, endpoint=False)
        for (dz_l, r_b, jag) in [(-5.5, 14.8, 0.05), (-1.5, 23.8, 0.18), (2.2, 25.0, 0.20), (6.2, 20.4, 0.13), (12.0, 17.2, 0.06)]:
            pts_c = []
            for th in ths_c:
                rf = r_b * (1.0 + jag*(0.55*math.sin(7*th + mir*1.4) + 0.45*math.cos(13*th - 0.9*mir) + 0.32*math.sin(19*th + 0.4)))
                lx = rf*math.cos(th); ly = rf*0.92*math.sin(th)
                pts_c.append((mir*31.5 + lx*math.cos(tilt) + dz_l*math.sin(tilt), 6.2 + ly, 297.0 - lx*math.sin(tilt) + dz_l*math.cos(tilt)))
            cor_rings.append(np.asarray(pts_c))
        bm_c = bmesh.new(); loft_quad_rings_bmesh(bm_c, cor_rings, cap_start=True, cap_end=True)
        co = create_mesh_obj(f"JaggedCoronet_{mir}", bm_c); apply_subsurf(co, 2); a_objs.append(co)

    def sculpt_antlers_v6r4(obj):
        V, _ = get_verts_normals(obj)
        Z = V[:, 2]
        w_cor = np.clip((314.0 - Z)/9.0, 0.0, 1.0) * np.clip((Z - 285.0)/5.0, 0.0, 1.0)
        w_low = np.clip((485.0 - Z)/95.0, 0.0, 1.0) * np.clip((Z - 300.0)/8.0, 0.0, 1.0)
        apply_blender_tex_displace(obj, tex_type="VORONOI", strength=2.65, noise_scale=3.2, mask_weights=w_cor, mid_level=0.38)
        apply_blender_tex_displace(obj, tex_type="MUSGRAVE", strength=1.22, noise_scale=6.4, musgrave_type="RIDGED_MULTIFRACTAL", mask_weights=np.maximum(w_cor*0.58, w_low*0.88), mid_level=0.48)

    ant = voxel_weld_and_decimate(a_objs, voxel_mm=0.50, smooth_iters=1, target_tris=120000, post_sculpt_fn=sculpt_antlers_v6r4)
    export_stl(ant, out_antlers_stl)

    # TAPERING TWISTED TARNISHED-BRONZE BRIAR ROOT VINES EMBRACING TALLER LUMINOUS EMERALD (`Z=336..444`, `r=20.6mm`)!
    # Thick gnarly roots flare seamlessly out of the inner antler burrs (`4.8mm`) -> taper organically down to delicate `0.8mm` clasping vine tips!
    clear_scene()
    bm_cr = bmesh.new()
    cr_prof = [(336.0, 0.4), (356.0, 17.5), (370.0, 20.6), (406.0, 20.2), (422.0, 16.2), (444.0, 0.4)]
    ths6 = np.linspace(0, 2*math.pi, 6, endpoint=False)
    loft_quad_rings_bmesh(bm_cr, [np.column_stack([r*np.cos(ths6), r*np.sin(ths6), np.full(6, z)]) for (z, r) in cr_prof], cap_start=True, cap_end=True)
    bvh_cr = BVHTree.FromBMesh(bm_cr); bm_cr.free()

    def proj_cr(pts_in, off=1.15):
        out = []
        for p in pts_in:
            loc, nrm, _, dist = bvh_cr.find_nearest(Vector(p))
            out.append(tuple(loc + nrm.normalized() * off) if (loc is not None and dist < 26.0) else p)
        return out

    v_objs = []
    # Rooted deeply & smoothly INTO the inner antler burrs (`X=±48..76`) -> tapering organically around the taller emerald!
    v_objs.append(make_spline_tube_obj(
        "RootSpiral_R",
        [(62, 18, 326), (48, 12, 348), (32, 4, 358),
         *proj_cr([(20, -9, 360), (7, -21, 376), (-10, -20, 396), (-20, -8, 412), (-14, 15, 424), (0, 16, 414)], 1.15)],
        [4.8, 3.6, 2.8, 2.4, 2.1, 1.85, 1.55, 1.15, 0.72], n_rings=44, k_circ=12, flute_n=4, flute_amp=0.28, gnarled_amp=0.14, seed=1.7, subsurf_lvl=2,
    ))
    v_objs.append(make_spline_tube_obj(
        "RootSpiral_L",
        [(-62, 19, 328), (-46, 13, 352), (-30, 5, 364),
         *proj_cr([(-20, -8, 368), (-7, -21, 386), (11, -19, 404), (19, -7, 418), (12, 15, 426), (-2, 16, 410)], 1.15)],
        [4.8, 3.6, 2.8, 2.4, 2.1, 1.85, 1.55, 1.15, 0.72], n_rings=44, k_circ=12, flute_n=4, flute_amp=0.28, gnarled_amp=0.14, seed=4.2, subsurf_lvl=2,
    ))
    v_objs.append(make_spline_tube_obj(
        "RootHigh_R",
        [(82, 24, 358), (60, 16, 378), (38, 7, 384),
         *proj_cr([(21, -6, 380), (9, -20, 366), (-6, -16, 350), (-14, -4, 344), (-4, 12, 342)], 1.20)],
        [4.4, 3.2, 2.4, 2.0, 1.80, 1.65, 1.45, 1.00], n_rings=40, k_circ=12, gnarled_amp=0.14, seed=7.8, subsurf_lvl=2,
    ))
    v_objs.append(make_spline_tube_obj(
        "RootHigh_L",
        [(-84, 25, 364), (-62, 16, 386), (-38, 7, 392),
         *proj_cr([(-21, -5, 386), (-9, -20, 370), (7, -16, 352), (14, -3, 344), (4, 12, 341)], 1.20)],
        [4.4, 3.2, 2.4, 2.0, 1.80, 1.65, 1.45, 1.00], n_rings=40, k_circ=12, gnarled_amp=0.14, seed=10.5, subsurf_lvl=2,
    ))
    v_objs.append(make_spline_tube_obj(
        "RootRear",
        [(74, 24, 350), (46, 19, 370), *proj_cr([(17, 18, 384), (0, 21, 396), (-17, 18, 380)], 1.20), (-46, 19, 366), (-74, 25, 354)],
        [3.8, 2.9, 2.3, 2.1, 2.3, 2.9, 3.8], n_rings=36, k_circ=10, gnarled_amp=0.14, seed=13.4, subsurf_lvl=2,
    ))
    for ci, pts_c in enumerate([
        [(56,14,366),(42,6,352),(32,3,360),(37,5,370),(45,8,367)],
        [(-54,15,374),(-40,6,360),(-31,3,368),(-36,5,378),(-44,9,375)],
        [(48,11,382),(38,3,398),(46,5,406),(54,11,399)],
        [(-48,12,388),(-38,4,404),(-47,6,412),(-55,12,405)],
    ]):
        v_objs.append(make_spline_tube_obj(f"RootCurl_{ci}", pts_c, [2.2,1.75,1.40,1.05,0.62][:len(pts_c)], n_rings=18, k_circ=10, gnarled_amp=0.10, seed=16.0+ci*2.3, subsurf_lvl=2))

    def sculpt_vines_v6r4(obj):
        apply_blender_tex_displace(obj, tex_type="MUSGRAVE", strength=0.18, noise_scale=4.8, musgrave_type="HETERO_TERRAIN", mid_level=0.50)

    vines = voxel_weld_and_decimate(v_objs, voxel_mm=0.38, smooth_iters=1, target_tris=38000, post_sculpt_fn=sculpt_vines_v6r4)
    export_stl(vines, out_vines_stl)


if __name__ == "__main__" and "--" in sys.argv:
    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    out_dir = Path(cfg["out_dir"]); out_dir.mkdir(parents=True, exist_ok=True)
    build_o1_helical_saddlery_leather_v6r4(str(out_dir / "v6r4_o1_helical_leather.stl"))
    build_o2_wide_direwolf_v6r4(str(out_dir / "v6r4_fenrir_wolf_pommel.stl"))
    build_o3_regal_antlers_and_vines_v6r4(str(out_dir / "v6r4_stag_antlers.stl"), str(out_dir / "v6r4_druid_vines.stl"))
    print("[V6_R4_SCULPTS] COMPLETE")
'''


# ==============================================================================
# 1. O1 V6_R4: CLOSED-APEX PIERCED `ALLOSAURUS` GOTHIC TEARDROP POMMEL
#    + PROUD SCULPTED BAROQUE RICASSO SCROLLS + TIGHT HELICAL LEATHER + 260 SCALES!
# ==============================================================================
def _build_closed_apex_pierced_allosaurus_pommel_v6r4(talon_unit_stl: Path) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    THE HOLY GRAIL O1 POMMEL (solves BOTH V5_R8 solid bud AND V6_R3 open-splayed bottom!):
      - 4 UN-VOXEL-BLUNTED Smithsonian `Allosaurus` talons arching outward around WIDE
        OPEN DAYLIGHT WINDOWS then curving SHARPLY INWARD to converge into a **CLOSED
        POINTED GOTHIC DIAMOND APEX (`Z=0`)** — framing a prominent glowing faceted
        smoky-quartz crystal tightly under tension!
    """
    talon = osc.load_stl_as_manifold(talon_unit_stl, keep_largest=True)
    wrist = dg.revolve_profile_rz([(0, 48.0), (11.5, 48.0), (16.4, 53.5), (15.2, 59.5), (0, 59.5)], segs=24, scale_x=1.0, scale_y=0.86)
    # Sculpted pointed Gothic teardrop finial boss at bottom (`Z=0..10`) uniting all 4 inward-curving claw tips cleanly!
    apex = dg.revolve_profile_rz([(0, 0.0), (4.2, 4.5), (6.5, 9.5), (4.5, 13.0), (0, 14.5)], segs=8)
    parts = [wrist, apex]
    for ci, ang_d in enumerate([0.0, 90.0, 180.0, 270.0]):
        ang = math.radians(ang_d); ca, sa = math.cos(ang), math.sin(ang)
        is_side = (ci in (0, 2))
        r_kn = 18.8 if is_side else 16.2
        # Continuous arched Gothic dragon-claw cage rib arching OUTWARD around crystal then curving INWARD to bottom apex (`Z=2`)!
        p_rib = [
            (ca * 11.4, sa * 10.0, 56.5),
            (ca * (r_kn * 0.94), sa * (r_kn * 0.88), 47.0),
            (ca * (r_kn * 1.04), sa * (r_kn * 0.96), 34.0),
            (ca * (r_kn * 0.86), sa * (r_kn * 0.82), 20.0),
            (ca * 5.2,           sa * 4.8,            8.0),
            (ca * 1.2,           sa * 1.2,            1.5),
        ]
        parts.append(_sweep_beveled_ribbon_3d(p_rib, [4.2, 3.3, 3.6, 3.0, 2.2, 1.0], [3.6, 2.9, 3.2, 2.7, 2.0, 0.9], n_samples=20))
        # UN-VOXEL-BLUNTED Smithsonian `Allosaurus` talon nestled cleanly along the outer-lower arch (adds Jurassic knuckle & vascular ridges!)
        t_i = talon.rotate([0.0, -14.0, 0.0]).scale([0.92 if is_side else 0.84, 0.90, 0.96]).translate([r_kn * 0.98, 0.0, 39.5]).rotate([0.0, 0.0, ang_d])
        parts.append(t_i)

    # Prominent razor-faceted translucent smoky-amber quartz crystal (`Z=11..51`) glowing through the 4 wide pierced windows!
    gem = dg.revolve_profile_rz([
        (0.0, 11.0), (8.6, 20.0), (13.8, 29.5), (14.2, 36.5), (9.8, 44.5), (0.0, 51.0)
    ], segs=8)
    return dg.batch_union(parts), gem


def _build_v6r4_proud_scroll_dagger_blade(w_fn, z_start: float = 196.0, z_tip: float = 474.0) -> mf.Manifold:
    """
    474mm sleek forged carbon-steel blade with **PROUD CHASED BAROQUE FILIGREE SCROLLS**
    integrated seamlessly into the flared ricasso wings (kills disconnected C-slits!).
    """
    zs_bl = np.linspace(z_start, z_tip, 110)

    def _hw_ht(zf: float) -> Tuple[float, float]:
        if zf < 222.0: hw = 18.8 + 0.14 * (zf - z_start)
        elif zf < 242.0: hw = 22.4 + 7.4 * (((zf - 222.0) / 20.0) ** 1.28)
        elif zf < 266.0: hw = 29.8 - 8.8 * (((zf - 242.0) / 24.0) ** 0.74)
        else:
            z_map = 266.0 + (zf - 266.0) * ((460.0 - 266.0) / (z_tip - 266.0))
            hw = max(0.42, 0.48 * w_fn(z_map))
        if zf > z_tip - 16.0:
            hw = max(0.30, hw * (max(0.0, (z_tip - zf) / 16.0) ** 0.80))
        s = (zf - z_start) / (z_tip - z_start)
        ht = 9.4 * (1.0 - 0.74 * (s ** 1.12)) + 0.72
        return hw, ht

    rings_bl = []
    for z in zs_bl:
        zf = float(z); hw, ht = _hw_ht(zf); et = min(0.48, ht * 0.42)
        fu = (math.sin(math.pi * (zf - 248.0) / 168.0) ** 0.92) if 248.0 <= zf <= 416.0 else 0.0
        x_sh, x_in, x_mid = 0.35 * hw, 0.22 * hw, 0.08 * hw
        y_sh = ht * (1.0 - 0.28 * (x_sh / max(1.0, hw)))
        y_tr = max(1.4, y_sh - 0.44 * ht * fu)
        y_ctr = max(y_tr + 0.38, ht * (1.0 - 0.12 * fu))
        pts_2d = np.array([
            ( hw, 0.0), ( hw*0.95, et), ( x_sh, y_sh), ( x_in, y_tr), ( x_mid, y_tr), (0.0, y_ctr),
            (-x_mid, y_tr), (-x_in, y_tr), (-x_sh, y_sh), (-hw*0.95, et), (-hw, 0.0),
            (-hw*0.95,-et), (-x_sh,-y_sh), (-x_in,-y_tr), (-x_mid,-y_tr), (0.0,-y_ctr),
            ( x_mid,-y_tr), ( x_in,-y_tr), ( x_sh,-y_sh), ( hw*0.95,-et),
        ], dtype=np.float64)
        rings_bl.append(np.column_stack([pts_2d[:, 0], pts_2d[:, 1], np.full(len(pts_2d), zf)]))

    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_v6r4")

    def _by(x_abs: float, zf: float) -> float:
        hw, ht = _hw_ht(zf)
        t = min(0.90, x_abs / max(1.0, hw))
        return max(1.9, ht * (1.0 - 0.72 * t))

    # PROUD FLOWING BAROQUE RICASSO FILIGREE SCROLLS sweeping cleanly from langet crown into ricasso wings & fuller border!
    scrolls = [blade]
    for sx in (+1.0, -1.0):
        xz_s = [(2.4, 206.0), (8.5, 217.0), (16.5, 229.0), (22.2, 239.0), (16.8, 248.0), (8.8, 257.0)]
        r1 = _sweep_beveled_ribbon_3d([(sx*x, _by(x,z)+0.15, z) for (x,z) in xz_s], [1.4,1.8,1.9,1.7,1.4,0.8], [1.2,1.4,1.4,1.3,1.1,0.7], n_samples=20)
        xz_v = [(19.5, 237.5), (14.8, 241.2), (11.5, 236.5), (14.0, 232.8), (16.6, 235.0)]
        r2 = _sweep_beveled_ribbon_3d([(sx*x, _by(x,z)+0.15, z) for (x,z) in xz_v], [1.4,1.3,1.15,1.0,0.75], [1.1,1.0,0.9,0.8,0.65], n_samples=16)
        scrolls.extend([r1, dg.mirror_y(r1), r2, dg.mirror_y(r2)])
    return dg.batch_union(scrolls)


def build_o1_v6r4_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    from v6_r3_foundry import _build_o1_v6r3_postvoxel_scales
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. Dramatically S-arched asymmetric dragons (`V6_R3`) + 260+ razor-crisp post-voxel analytical shield scales + fangs!
    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_dragon_head_right.stl", keep_largest=True)
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_dragon_head_left.stl", keep_largest=True)
    sc_r = _build_o1_v6r3_postvoxel_scales(+1.0)
    sc_l = _build_o1_v6r3_postvoxel_scales(-1.0)

    def _add_fangs(head: mf.Manifold, scales: mf.Manifold, sx: float, dz: float, jdrop: float, yc: float) -> mf.Manifold:
        fs = [head, scales]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx * 114.2, yc + sy * 4.2, 189.8 + dz), (sx * 0.04, 0, -1), 11.4, 1.72, curve_dir=(-sx, 0, 0), curve_amt=2.2))
            fs.append(osc.build_analytical_fang((sx * 105.0, yc + sy * 5.0, 190.2 + dz), (-sx * 0.04, 0, -1),  8.2, 1.40, curve_dir=(-sx, 0, 0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx *  96.0, yc + sy * 5.6, 190.6 + dz), (-sx * 0.06, 0, -1),  6.3, 1.18))
            fs.append(osc.build_analytical_fang((sx *  88.0, yc + sy * 5.8, 191.0 + dz), (-sx * 0.08, 0, -1),  5.0, 1.04))
            fs.append(osc.build_analytical_fang((sx * 106.5, yc + sy * 3.2, 174.6 + dz + jdrop), (sx * 0.30, 0, 0.95), 9.6, 1.54, curve_dir=(-sx, 0, 0), curve_amt=1.8))
            fs.append(osc.build_analytical_fang((sx *  97.0, yc + sy * 4.2, 175.8 + dz + jdrop * 0.8), (sx * 0.24, 0, 0.97), 6.6, 1.20))
            fs.append(osc.build_analytical_fang((sx *  88.5, yc + sy * 4.8, 177.6 + dz + jdrop * 0.5), (sx * 0.20, 0, 0.98), 5.2, 1.05))
        return dg.batch_union(fs)

    dragon_r = _add_fangs(d_r_raw, sc_r, +1.0, 0.0,  0.0, -3.4)
    dragon_l = _add_fangs(d_l_raw, sc_l, -1.0, 9.5, -5.0,  5.2)

    # 2. CLOSED-APEX PIERCED OPENWORK GOTHIC `ALLOSAURUS` TEARDROP POMMEL + PROMINENT SMOKY-AMBER QUARTZ!
    claws, gem = _build_closed_apex_pierced_allosaurus_pommel_v6r4(comp_dir / "v6r3_allosaurus_talon_unit.stl")
    col_bot = _rounded_rope_dagger_collar_v6r2(59.0, rx=16.6, ry=14.0, half_h=8.2)
    col_top = _rounded_rope_dagger_collar_v6r2(154.5, rx=19.0, ry=16.0, half_h=8.6)
    tang = dg.revolve_profile_rz([(0, 45), (11.0, 45), (12.2, 208), (0, 208)], segs=24, scale_x=1.0, scale_y=0.72)

    # 3. CONCEPT-FAITHFUL TIGHT 7-COURSE OVERLAPPING HELICAL DIAGONAL SADDLERY LEATHER WRAP (ZERO X-WAFFLE, ZERO STUDS!)
    grip = osc.load_stl_as_manifold(comp_dir / "v6r4_o1_helical_leather.stl", keep_largest=True)

    # 4. KNIFE-EDGE STEPPED OCTAGONAL BRONZE MEDALLION W/ RECESSED INNER SHIELD BOSS + CHASED CORNER SPOKES!
    zc_hub = 183.0
    hub_outer = dg.revolve_profile_rz([(0,-17.6),(21.6,-17.6),(26.6,-12.6),(26.6,12.6),(21.6,17.6),(0,17.6)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_rec = dg.revolve_profile_rz([(0,14.2),(18.4,14.2),(19.6,21.0),(0,21.0)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_inner = dg.revolve_profile_rz([(0,-18.4),(13.4,-18.4),(16.0,-15.8),(16.0,15.8),(13.4,18.4),(0,18.4)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_inner_rec = dg.revolve_profile_rz([(0,17.1),(10.2,17.1),(11.0,20.0),(0,20.0)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_plate = dg.revolve_profile_rz([(0,-18.5),(7.8,-18.5),(9.4,-16.8),(9.4,16.8),(7.8,18.5),(0,18.5)], segs=8).rotate([0,0,22.5]).rotate([90,0,0]).translate([0,0,zc_hub])
    hub_orn = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        for sy in (+1.0, -1.0):
            hub_orn.append(_sweep_beveled_ribbon_3d(
                [(15.8*math.cos(ang), sy*15.8, zc_hub+15.8*math.sin(ang)), (22.2*math.cos(ang), sy*17.0, zc_hub+22.2*math.sin(ang))],
                [1.8, 1.8], [1.6, 1.6], n_samples=4,
            ))
    hub_shell = dg.batch_union([
        dg.batch_diff(hub_outer, [hub_rec, dg.mirror_y(hub_rec)]),
        dg.batch_diff(hub_inner, [hub_inner_rec, dg.mirror_y(hub_inner_rec)]),
        hub_plate, *hub_orn,
    ])
    hub_finial = dg.make_beveled_xz_cutter([(-15.0, 195.0), (15.0, 195.0), (0.0, 218.0)], half_depth_y=10.6, bevel_out=-1.6, bevel_y=2.0)

    # 5. 474MM BROODING SATIN DARK-FORGED CARBON-STEEL BLADE W/ PROUD BAROQUE RICASSO SCROLLS!
    blade = _build_v6r4_proud_scroll_dagger_blade(w_fn, z_start=196.0, z_tip=474.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, tang])
    mono = osc.fuse_organic_with_forged_metal(
        [dragon_r, dragon_l, claws, grip],
        [gem, tang, col_bot, col_top, hub_shell, hub_finial, blade],
    )
    parts = {
        "bronze_guard_pommel": ("weathered_olive_bronze_burnished", bronze_grp, 32.0),
        "dark_leather_grip": ("oiled_saddlery_leather", grip, 34.0),
        "steel_blade": ("forged_satin_gunmetal_o1", blade, 16.0),
        "obsidian_gem": ("smoked_amber_quartz_luminous", gem, 12.0),
    }
    return mono, parts


# ==============================================================================
# 2. O2 V6_R4: WIDE-MANED PREDATORY DIREWOLF POMMEL + CURVED FIGURE-8 CELTIC
#    INTERLACE + CHARCOAL VIKING LEATHER + 3 DISTINCT COLLARS + GOLDILOCKS IRON!
# ==============================================================================
def _build_curved_figure8_norse_interlace(
    x0: float, x1: float, zc: float, half_h: float, y_base: float, sy: float
) -> mf.Manifold:
    """
    TRUE FLOWING CURVED FIGURE-8 DOUBLE-STRAND CELTIC/BORRE INTERLACE PANEL
    with thick softly domed over-under tubular strands (kills angular V-zigzag wireframes!!).
    """
    xc = 0.5 * (x0 + x1)
    amp_x = 0.34 * (x1 - x0)
    n_pts = 96
    ts = np.linspace(0.0, 1.0, n_pts)
    a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    # Softly domed oval tubular cross-section (`w=2.9mm, d=2.1mm`)
    p2 = np.column_stack([2.9 * np.cos(a8), 2.1 * np.sin(a8)])
    parts = []
    # 2 continuous gracefully curving figure-8 loops weaving OVER & UNDER each other cleanly!
    for strand in (0, 1):
        sgn = 1.0 if strand == 0 else -1.0
        # 2.5 smooth figure-8 loops vertically across panel height!
        ang = ts * 2.0 * math.pi * 2.0 + (0.0 if strand == 0 else math.pi)
        xs = xc + amp_x * np.sin(ang)
        zs = zc + (half_h - 6.0) * (2.0 * ts - 1.0)
        # Smooth sinusoidal over-under Y-weave so crossing ribbons visibly pass OVER and UNDER!
        ys = sy * (y_base + 1.85 * np.cos(2.0 * ang + (0.0 if strand == 0 else math.pi)))
        pts = np.column_stack([xs, ys, zs])
        rings = []
        N_face = np.array([0.0, sy, 0.0], dtype=np.float64)
        for i in range(n_pts):
            T = pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)]
            T /= max(1e-9, float(np.linalg.norm(T)))
            B = np.cross(N_face, T); B /= max(1e-9, float(np.linalg.norm(B)))
            N = np.cross(T, B); N /= max(1e-9, float(np.linalg.norm(N)))
            rings.append(pts[i][None, :] + p2[:, 0:1] * B[None, :] + p2[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=f"fig8_knot_{strand}"))
    # Beveled bronze border frame enclosing the curved figure-8 knotwork cleanly!
    pts_b = [(x0, sy*(y_base+2.0), zc-half_h), (x1, sy*(y_base+2.0), zc-half_h), (x1, sy*(y_base+2.0), zc+half_h), (x0, sy*(y_base+2.0), zc+half_h)]
    for e_i in range(4):
        parts.append(_sweep_beveled_ribbon_3d([pts_b[e_i], pts_b[(e_i+1)%4]], [2.8, 2.8], [2.4, 2.4], n_samples=4))
    return dg.batch_union(parts)


def build_o2_v6r4_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. EXPLOSIVE WIDE-MANED PREDATORY DIREWOLF POMMEL (`W ≈ 108mm`) + ALIGNED FANGS + 3.5° LIVING CANT!
    w_head = osc.load_stl_as_manifold(comp_dir / "v6r4_fenrir_wolf_pommel.stl", keep_largest=True)
    w_fangs = []
    for sx in (+1.0, -1.0):
        lip_z = 1.8 if sx < 0 else 0.0
        w_fangs.append(osc.build_analytical_fang((sx * 8.4, -49.5, 55.2 + lip_z), (0, 0.16, -1), 16.0, 2.48, curve_dir=(0, -1, 0), curve_amt=2.3))
        w_fangs.append(osc.build_analytical_fang((sx * 7.2, -44.6, 27.2), (0, -0.10, 1), 12.6, 2.04, curve_dir=(0, -1, 0), curve_amt=1.6))
        for ix in (2.1, 4.9):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -52.2, 54.6 + lip_z * 0.6), (0, 0.05, -1), 6.5, 1.14))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -46.4, 27.0), (0, -0.05, 1), 5.3, 1.02))
    wolf_pom = dg.batch_union([w_head, *w_fangs]).rotate([0.0, 0.0, 3.5])

    # 2. THREE VISIBLY DISTINCT CAST-BRONZE SHAFT COLLARS + CONCEPT-FAITHFUL CHARCOAL VIKING LEATHER WRAP!
    col_bot = _build_distinct_o2_pommel_collar(141.0, rx=25.6, ry=22.4, half_h=12.0)
    col_mid = _build_rounded_norse_basketweave_collar_v6r2(308.0, rx=27.4, ry=23.6, half_h=16.5, n_waves=5, tube_r=2.25)
    col_top = _build_distinct_o2_top_bolster_collar(463.0, rx=28.8, ry=25.0, half_h=20.0)

    haft_core = dg.revolve_profile_rz([(0, 108), (23.6, 108), (23.6, 496), (0, 496)], segs=36, scale_x=1.0, scale_y=0.88)
    # CONCEPT-EXACT 7-turn shingled overlapping charcoal Viking battle-leather wrap (ZERO X-diamond clash!)
    grip_wrap = osc.load_stl_as_manifold(comp_dir / "v6r2_o2_leather_grip.stl", keep_largest=True)
    oak_mid = osc.load_stl_as_manifold(comp_dir / "v6r2_o2_oak_shaft.stl", keep_largest=True)

    # 3. GOLDILOCKS `0.42mm` FORGED IRON + FLOWING CURVED FIGURE-8 INTERLACE + ASYMMETRIC FLOWING WOLF RELIEFS + STOUT BOLSTER SPIKE!
    zc_h = 551.0
    bronze_orn = []
    for sy in (+1.0, -1.0):
        bronze_orn.append(_sweep_beveled_ribbon_3d(
            [(-128.0, sy*47.4, 608.0), (-64.0, sy*48.0, 605.0), (0.0, sy*48.4, 602.0), (64.0, sy*48.0, 605.0), (128.0, sy*47.4, 608.0)],
            [3.6, 3.8, 4.2, 3.8, 3.6], [2.6, 2.8, 3.0, 2.8, 2.6], n_samples=14,
        ))
        bronze_orn.append(_sweep_beveled_ribbon_3d(
            [(-128.0, sy*47.4, 494.0), (-64.0, sy*48.0, 497.0), (0.0, sy*48.4, 500.0), (64.0, sy*48.0, 497.0), (128.0, sy*47.4, 494.0)],
            [3.6, 3.8, 4.2, 3.8, 3.6], [2.6, 2.8, 3.0, 2.8, 2.6], n_samples=14,
        ))
        bronze_orn.append(_sweep_beveled_ribbon_3d([(0.0, sy*48.4, 496.0), (0.0, sy*48.4, 606.0)], [11.0, 11.0], [2.8, 2.8], n_samples=4))

    for sx in (+1.0, -1.0):
        x0_p, x1_p = (17.5, 84.5) if sx > 0 else (-84.5, -17.5)
        xb0, xb1 = (89.0, 127.5) if sx > 0 else (-127.5, -89.0)
        for sy in (+1.0, -1.0):
            pts_f = [(x0_p, sy*47.4, 499.0), (x1_p, sy*47.4, 499.0), (x1_p, sy*47.4, 603.0), (x0_p, sy*47.4, 603.0)]
            pts_f2 = [(x0_p + 3.2*sx, sy*45.8, 503.0), (x1_p - 3.2*sx, sy*45.8, 503.0), (x1_p - 3.2*sx, sy*45.8, 599.0), (x0_p + 3.2*sx, sy*45.8, 599.0)]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i+1)%4]], [3.0, 3.0], [2.5, 2.5], n_samples=4))
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f2[e_i], pts_f2[(e_i+1)%4]], [1.7, 1.7], [1.5, 1.5], n_samples=4))
            # TRUE FLOWING CURVED FIGURE-8 CELTIC INTERLACE (kills angular V-zigzags!)
            bronze_orn.append(_build_curved_figure8_norse_interlace(min(xb0, xb1) + 1.2, max(xb0, xb1) - 1.2, zc=zc_h, half_h=53.5, y_base=45.2, sy=sy))
            for rx, rz in ((x0_p + 2.8*sx, 504.0), (x1_p - 2.8*sx, 504.0), (x1_p - 2.8*sx, 598.0), (x0_p + 2.8*sx, 598.0)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 48.0, rz, sy=sy, radius=3.0, height=2.6, segs=10))

    forged_block = osc.load_stl_as_manifold(comp_dir / "v6r3_forged_hammer_steel.stl", keep_largest=True)
    crisp_spike = _build_stout_bolstered_spear_spike_v6r3()

    wm_r = osc.load_stl_as_manifold(comp_dir / "v6r3_wolf_med_right.stl", keep_largest=True)
    wm_l = osc.load_stl_as_manifold(comp_dir / "v6r3_wolf_med_left.stl", keep_largest=True)
    med_fr = dg.mirror_x(wm_r.translate([-50.5, 0.0, 0.0])).translate([51.0, -0.3, 0.0])
    med_fl = wm_l.translate([-50.5, 0.0, 0.0]).translate([-51.0, -0.3, 0.0])
    wolf_meds = [med_fr, med_fl, dg.mirror_y(med_fr), dg.mirror_y(med_fl)]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal(
        [wolf_pom, *wolf_meds, forged_block, grip_wrap, oak_mid],
        [crisp_spike, col_bot, col_mid, col_top, haft_core, *bronze_orn],
    )
    parts = {
        "forged_steel_head": ("weathered_forged_iron_o2", forged_block, 24.0),
        "crisp_steel_spike": ("weathered_forged_iron_o2", crisp_spike, 14.0),
        "bronze_wolf_fittings": ("norse_matte_burnished_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_ash_wood", dg.batch_union([haft_core, oak_mid]), 36.0),
        "dark_leather_grip": ("viking_charcoal_leather", grip_wrap, 34.0),
    }
    return mono, parts


# ==============================================================================
# 3. O3 V6_R4: ZERO-BLUNTING RAW SMITHSONIAN DEER SKULL W/ DEEP TEA-SEPIA PATINA
#    + BROADER REGAL LYRE ANTLERS (`W ≈ 302mm`) + TALLER LUMINOUS EMERALD CRYSTAL
#    + TAPERING ROOT VINES + CRISP ANTIQUE BRONZE GOTHIC FERRULE + 34° X-LACING!
# ==============================================================================
def _build_tall_luminous_emerald_v6r4() -> mf.Manifold:
    """TALLER, bold razor-faceted raw hexagonal luminous emerald focal crystal (`Z=336..444`, `r=20.6mm`)!"""
    angs = np.radians([8.0, 66.0, 129.0, 186.0, 248.0, 306.0])
    r_w = np.array([1.06, 0.92, 1.05, 0.94, 1.07, 0.95])
    st = [
        (336.0,  0.40,  0.2,  0.0),
        (356.0, 17.50,  0.1, -0.2),
        (370.0, 20.60,  0.0, -0.2),
        (406.0, 20.20, -0.2, -0.1),
        (422.0, 16.20, -0.4,  0.1),
        (444.5,  0.40, -0.6,  0.2),
    ]
    rings = [np.column_stack([ox + (r * r_w) * np.cos(angs), oy + (r * r_w) * np.sin(angs), np.full(6, z)]) for (z, r, ox, oy) in st]
    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="tall_luminous_emerald_v6r4")


def build_o3_v6r4_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v6_r3_foundry import _build_v6r3_sleek_druid_ferrule
    skull_raw = osc.load_stl_as_manifold(comp_dir / "v6r3_stag_skull.stl", keep_largest=True)
    pedicles = osc.load_stl_as_manifold(comp_dir / "v6r3_stag_pedicles.stl", keep_largest=False)
    skull = dg.batch_union([skull_raw, pedicles])

    antlers = osc.load_stl_as_manifold(comp_dir / "v6r4_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v6r4_druid_vines.stl", keep_largest=False)
    oak = osc.load_stl_as_manifold(comp_dir / "v6r2_o3_oak_shaft.stl", keep_largest=True)
    leather = build_taut_skived_leather_grip(
        22.0, 92.0,
        rx_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        ry_fn=lambda s: 20.6 + 0.7 * math.sin(math.pi * s),
        style="crisscross", n_turns=0.95, n_starts=3, strap_w=9.4, strap_thk=1.65, seed=47,
    )
    ferrule = _build_v6r3_sleek_druid_ferrule()
    crystal = _build_tall_luminous_emerald_v6r4()

    bronze_grp = dg.batch_union([ferrule, vines])
    mono = osc.fuse_organic_with_forged_metal(
        [skull, antlers, vines, oak],
        [leather, ferrule, crystal],
    )
    parts = {
        "smithsonian_deer_skull": ("aged_museum_bone_deep_sepia", skull, 38.0),
        "wild_stag_antlers": ("aged_antler_gradient", antlers, 38.0),
        "bronze_cuff_vines": ("tarnished_druid_gold_bronze", bronze_grp, 34.0),
        "dark_oak_shaft": ("charred_ash_wood", oak, 36.0),
        "dark_leather_grip": ("druid_rustic_leather", leather, 34.0),
        "emerald_crystal": ("luminous_moss_emerald_quartz", crystal, 12.0),
    }
    return mono, parts


# ==============================================================================
# 4. V6_R4 MUSEUM COLLECTOR PBR + 100% HONEST NEUTRAL MATTE CLAY RENDERER
# ==============================================================================
def _v6r4_blender_render_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils

def make_mat(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 18.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    def add_micro_roughness(base_r, var_r, scale=0.14, stretch_z=1.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale * stretch_z)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.0
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.05, base_r - var_r)
        mr.inputs["To Max"].default_value = min(0.95, base_r + var_r)
        nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if kind == "weathered_olive_bronze_burnished":
        # Rich blackened bronze crevices + rubbed warm antique olive-brass crests (O1 museum cast bronze!)
        ao.inputs["Distance"].default_value = 20.0
        mix.inputs["A"].default_value = (0.020, 0.015, 0.009, 1.0)
        mix.inputs["B"].default_value = (0.45, 0.36, 0.20, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.86
        add_micro_roughness(0.36, 0.08, scale=0.14)
    elif kind == "tarnished_druid_gold_bronze":
        # Warm tarnished antique gold-bronze catching rim light cleanly around the glowing emerald crystal!
        ao.inputs["Distance"].default_value = 20.0
        mix.inputs["A"].default_value = (0.025, 0.017, 0.010, 1.0)
        mix.inputs["B"].default_value = (0.40, 0.30, 0.16, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        add_micro_roughness(0.40, 0.08, scale=0.14)
    elif kind == "norse_matte_burnished_bronze":
        # Matte blackened-recess antique Viking bronze — kills glossy trophy-brass forehead hotspots while lifting relief edges!
        ao.inputs["Distance"].default_value = 22.0
        mix.inputs["A"].default_value = (0.024, 0.019, 0.014, 1.0)
        mix.inputs["B"].default_value = (0.44, 0.37, 0.25, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        add_micro_roughness(0.44, 0.08, scale=0.16)
    elif kind == "forged_satin_gunmetal_o1":
        # Dark oil-quenched forged carbon steel w/ brushed bevel anisotropy (kills bright mirror-chrome streaks!)
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.014, 0.016, 0.019, 1.0)
        mix.inputs["B"].default_value = (0.17, 0.18, 0.20, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.82
        add_micro_roughness(0.46, 0.07, scale=0.20, stretch_z=0.10)
    elif kind == "weathered_forged_iron_o2":
        # Cold ancient hand-forged gunmetal iron w/ oily hammer-scale crevices & crisp edge burnish!
        ao.inputs["Distance"].default_value = 20.0
        mix.inputs["A"].default_value = (0.022, 0.025, 0.030, 1.0)
        mix.inputs["B"].default_value = (0.27, 0.29, 0.32, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.85
        add_micro_roughness(0.40, 0.08, scale=0.14)
    elif kind == "aged_museum_bone_deep_sepia":
        # Deeply weathered sepia & soil-stained museum skull bone (real noise-mottled bone patina + dark sepia orbits/fenestrae!)
        ao.inputs["Distance"].default_value = 28.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 0.045
        ns.inputs["Detail"].default_value = 8.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        m_bone = nt.nodes.new("ShaderNodeMix"); m_bone.data_type = "RGBA"
        m_bone.inputs["A"].default_value = (0.44, 0.34, 0.20, 1.0)
        m_bone.inputs["B"].default_value = (0.74, 0.64, 0.44, 1.0)
        nt.links.new(ns.outputs["Fac"], m_bone.inputs["Factor"])
        mix.inputs["A"].default_value = (0.045, 0.024, 0.010, 1.0)
        nt.links.new(m_bone.outputs["Result"], mix.inputs["B"])
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.49, 0.11, scale=0.14)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.06
    elif kind == "aged_antler_gradient":
        ao.inputs["Distance"].default_value = 24.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.inputs["From Min"].default_value = 295.0
        mrz.inputs["From Max"].default_value = 548.0
        mrz.inputs["To Min"].default_value = 0.0
        mrz.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], mrz.inputs["Value"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.11, 0.065, 0.032, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.46)
        e_mid.color = (0.30, 0.20, 0.105, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (0.74, 0.64, 0.45, 1.0)
        nt.links.new(mrz.outputs["Result"], ramp.inputs["Fac"])
        mix.inputs["A"].default_value = (0.038, 0.020, 0.009, 1.0)
        nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.48, 0.09, scale=0.12)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.05
    elif kind == "charred_ash_wood":
        mix.inputs["A"].default_value = (0.014, 0.010, 0.007, 1.0)
        mix.inputs["B"].default_value = (0.088, 0.062, 0.039, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.66, 0.07, scale=0.16, stretch_z=0.12)
    elif kind == "oiled_saddlery_leather":
        mix.inputs["A"].default_value = (0.014, 0.007, 0.003, 1.0)
        mix.inputs["B"].default_value = (0.105, 0.050, 0.024, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.48, 0.09, scale=0.22)
    elif kind == "druid_rustic_leather":
        mix.inputs["A"].default_value = (0.016, 0.009, 0.004, 1.0)
        mix.inputs["B"].default_value = (0.115, 0.060, 0.028, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.55, 0.09, scale=0.20)
    elif kind == "viking_charcoal_leather":
        mix.inputs["A"].default_value = (0.012, 0.010, 0.009, 1.0)
        mix.inputs["B"].default_value = (0.062, 0.049, 0.040, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.49, 0.08, scale=0.22)
    elif kind == "luminous_moss_emerald_quartz":
        # Smoky mossy-olive emerald quartz w/ internal cloudy mineral inclusions & gentle focal radiance!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.08; ns.inputs["Detail"].default_value = 7.0
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        m_em = nt.nodes.new("ShaderNodeMix"); m_em.data_type = "RGBA"
        m_em.inputs["A"].default_value = (0.06, 0.22, 0.14, 1.0)
        m_em.inputs["B"].default_value = (0.36, 0.58, 0.42, 1.0)
        nt.links.new(ns.outputs["Fac"], m_em.inputs["Factor"])
        mix.inputs["A"].default_value = (0.03, 0.14, 0.09, 1.0)
        nt.links.new(m_em.outputs["Result"], mix.inputs["B"])
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.14, 0.07, scale=0.18)
        if "IOR" in bsdf.inputs: bsdf.inputs["IOR"].default_value = 1.56
        if "Transmission Weight" in bsdf.inputs: bsdf.inputs["Transmission Weight"].default_value = 0.84
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.34, 0.22, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.18
    elif kind == "smoked_amber_quartz_luminous":
        # Prominent glowing dark smoky-amber quartz clearly visible inside the open pierced dragon-claw cage!
        mix.inputs["A"].default_value = (0.05, 0.036, 0.022, 1.0)
        mix.inputs["B"].default_value = (0.56, 0.44, 0.30, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.03
        bsdf.inputs["Roughness"].default_value = 0.05
        if "IOR" in bsdf.inputs: bsdf.inputs["IOR"].default_value = 1.56
        if "Transmission Weight" in bsdf.inputs: bsdf.inputs["Transmission Weight"].default_value = 0.86
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.36, 0.26, 0.15, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.20
    else:  # 100% HONEST UN-TEXTURED NEUTRAL MATTE CLAY
        ao.inputs["Distance"].default_value = 14.0
        mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.49, 0.50, 0.53, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.57
    return m

def prep(obj, deg=38.0):
    for p in obj.data.polygons: p.use_smooth = True
    es = obj.modifiers.new("ES", "EDGE_SPLIT"); es.use_edge_angle = True; es.split_angle = math.radians(deg)

def setup_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = min(44, int(samples))
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 6
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = "GPU"; break
            except Exception: pass
    except Exception: sc.cycles.device = "CPU"
    try:
        sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass
    sc.view_settings.exposure = 0.18
    return sc

def rig_lights_cam(sc, h_span, x_span, y_span):
    xy = max(x_span, y_span); span = max(h_span, xy)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    tp = mathutils.Vector((0, 0, h_span * 0.5))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return ld
    d = span * 1.9; be = d * d * 4.5
    k = area("K", (-d*0.92, -d*0.92, h_span*0.58), be*2.45, span*0.55, span*1.35, (1.0, 0.96, 0.90))
    f = area("F", ( d*1.15, -d*0.65, h_span*0.44), be*0.84, span*0.85, span*1.25, (0.85, 0.91, 0.99))
    r = area("R", ( d*0.58,  d*1.12, h_span*0.54), be*2.45, span*0.58, span*1.40, (1.0, 0.91, 0.80))
    t = area("T", (0.0,     -d*0.35, h_span+d*0.85), be*0.58, span*0.85, span*0.85, (0.96, 0.98, 1.0))
    cd = bpy.data.cameras.new("C"); cd.lens = 82.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = max(0.1, span*0.002); cd.clip_end = max(12000.0, span*25.0)
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co; sc.render.image_settings.file_format = "PNG"
    def aim(az, el, bh, bw, zc, rw, rh, mg=1.13):
        ar, er = math.radians(az), math.radians(el)
        tv = (cd.sensor_height * 0.5) / cd.lens; th = tv * (rw / max(1.0, rh))
        dist = max((0.5 * bh * mg) / tv, (0.5 * bw * mg) / th) + 0.38 * xy
        lk = mathutils.Vector((0, 0, zc))
        co.location = (dist * math.cos(er) * math.sin(ar), -dist * math.cos(er) * math.cos(ar), lk.z + dist * math.sin(er))
        co.rotation_euler = (lk - co.location).to_track_quat("-Z", "Y").to_euler()
    return bg, (k, f, r, t, be), aim

for j in json.loads(sys.argv[sys.argv.index("--") + 1])["batch"]:
    sc = setup_scene(j["samples"])
    objs = []
    for p in j["parts"]:
        bpy.ops.wm.stl_import(filepath=p["stl"])
        o = [x for x in sc.objects if x.type == "MESH"][-1]
        prep(o, float(p.get("split_deg", 38.0)))
        o.data.materials.clear(); o.data.materials.append(make_mat(p["mat"])); objs.append(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.028, 0.032, 0.040, 1.0); bg.inputs["Strength"].default_value = 0.40
    k.energy = be*2.45; f.energy = be*0.86; r.energy = be*2.55; t.energy = be*0.58
    sc.render.resolution_x = 720; sc.render.resolution_y = 960
    aim(-12.0, 5.0, h_span, x_span*1.06, h_span*0.5, 720, 960, 1.12)
    sc.render.filepath = j["out_prefix"] + "_Hero.png"; bpy.ops.render.render(write_still=True)

    sc = setup_scene(j["samples"])
    bpy.ops.wm.stl_import(filepath=j["mono_stl"])
    mo = [x for x in sc.objects if x.type == "MESH"][0]
    prep(mo, float(j.get("clay_split_deg", 34.0)))
    mo.data.materials.clear(); mo.data.materials.append(make_mat("clay"))
    bpy.context.view_layer.update()
    pts = [mo.matrix_world @ mathutils.Vector(c) for c in mo.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, zmin = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), min(zs)
    mo.location = (-cx, -cy, -zmin)
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0); bg.inputs["Strength"].default_value = 0.48
    k.energy = be*2.1; f.energy = be*0.36; r.energy = be*1.35; t.energy = be*0.38
    mz_c = h_span * 0.5 * (j["macro_z_lo"] + j["macro_z_hi"])
    mz_h = max(h_span * (j["macro_z_hi"] - j["macro_z_lo"]), h_span * 0.24)
    for suf, az, el, bh, bw, zc, rw, rh, mg in [
        ("_c_front", 0.0, 4.0, h_span, x_span*1.04, h_span*0.5, 420, 820, 1.12),
        ("_c_side", 74.0, 8.0, h_span, max(y_span, x_span*0.65), h_span*0.5, 420, 820, 1.12),
        ("_c_macro", j["macro_az"], j["macro_el"], mz_h, x_span*0.92, mz_c, 480, 820, 1.04),
        ("_p1", 32.0, 8.0, h_span, max(x_span, y_span)*1.08, h_span*0.5, 560, 900, 1.13),
    ]:
        sc.render.resolution_x = rw; sc.render.resolution_y = rh
        aim(az, el, bh, bw, zc, rw, rh, mg)
        sc.render.filepath = j["out_prefix"] + suf + ".png"; bpy.ops.render.render(write_still=True)
'''


def run_v6r4_apex(cand_id: str = "V6_R4", samples: int = 44) -> Dict[str, Dict[str, Any]]:
    from PIL import Image, ImageDraw, ImageFont
    from cosplaydad.cad.mesh_qa import audit_stl_watertight
    from v4_foundry import ASSETS

    paths = get_v6_paths()
    cd = paths["components"]

    # 1. Build the 4 upgraded V6_R4 Blender sculpts!
    sp = cd / "_v6r4_sculpts_driver.py"
    sp.write_text(_blender_v6r4_sculpts_source(), encoding="utf-8")
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--", json.dumps({"out_dir": str(cd)})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V6_R4 Blender sculpts failed:\n{res.stderr[-2200:]}\n{res.stdout[-800:]}")
    print(f"[V6_R4_SCULPTS] Built 4 upgraded sculpts in {time.perf_counter()-t0:.1f}s", flush=True)
    for fn in ("v6r4_o1_helical_leather.stl", "v6r4_fenrir_wolf_pommel.stl", "v6r4_stag_antlers.stl", "v6r4_druid_vines.stl"):
        q = audit_stl_watertight(cd / fn)
        print(f"  [V6R4 COMP QA] {fn}: {q['triangles']:,} tris | open={q['open_edges']} nm={q['nonmanifold_edges']} deg={q['degenerate_tris']} closed={q['is_closed_manifold']}", flush=True)

    # 2. Assemble, watertight-QA-verify, render 44-sample OPTIX & compose Blind Shuffled A/B sheets vs ALL reigning Champions!
    builders = {
        "O1_Dragon_Crossguard_Dagger": build_o1_v6r4_prop,
        "O2_Wolf_Pommel_Norse_Hammer": build_o2_v6r4_prop,
        "O3_Antler_Bone_Druid_Staff_Head": build_o3_v6r4_prop,
    }
    champ_plate_map = {
        "O1_Dragon_Crossguard_Dagger": ("V5_R8", paths["v5_props"] / "O1_Dragon_Crossguard_Dagger" / "V5_R8" / "O1_Dragon_Crossguard_Dagger_V5_R8_StandalonePlate.png"),
        "O2_Wolf_Pommel_Norse_Hammer": ("V5_R8", paths["v5_props"] / "O2_Wolf_Pommel_Norse_Hammer" / "V5_R8" / "O2_Wolf_Pommel_Norse_Hammer_V5_R8_StandalonePlate.png"),
        "O3_Antler_Bone_Druid_Staff_Head": ("V6_R3", paths["props"] / "O3_Antler_Bone_Druid_Staff_Head" / "V6_R3" / "O3_Antler_Bone_Druid_Staff_Head_V6_R3_StandalonePlate.png"),
    }

    render_jobs = []
    results: Dict[str, Dict[str, Any]] = {}
    for aid, bfn in builders.items():
        cfg = ASSETS[aid]
        odir = paths["props"] / aid / cand_id
        pdir = odir / "parts"; pdir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{cand_id}.stl"
        ta = time.perf_counter()
        mono, parts_map = bfn(cd)
        hr, mw, md = cfg["qa_bounds"]
        if aid == "O1_Dragon_Crossguard_Dagger": hr = (420.0, 495.0)
        if aid == "O2_Wolf_Pommel_Norse_Hammer": hr = (650.0, 745.0)
        if aid == "O3_Antler_Bone_Druid_Staff_Head": mw = 405.0
        qa, shift = _export_guaranteed_watertight(mono, stl_p, hr=hr, mw=mw, md=md, max_tris=345_000)
        print(f"  [CAD {aid}/{cand_id}] {time.perf_counter()-ta:.1f}s | {qa['dims_mm']} | {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}", flush=True)

        part_entries = []
        for pname, pval in parts_map.items():
            mat_k, pm = pval[0], pval[1]; sdeg = pval[2] if len(pval) > 2 else 38.0
            psp = pdir / f"{pname}.stl"
            _write_clean_binary_stl(pm.translate(shift), psp)
            part_entries.append({"stl": str(psp), "mat": mat_k, "split_deg": sdeg})

        mz_lo, mz_hi = (0.28, 0.56) if aid == "O1_Dragon_Crossguard_Dagger" else cfg["macro_z"]
        render_jobs.append({
            "aid": aid, "mono_stl": str(stl_p), "parts": part_entries,
            "out_prefix": str(odir / f"{aid}_{cand_id}"),
            "concept_img": str(paths["concepts"] / f"{aid}.jpg"),
            "macro_z_lo": mz_lo, "macro_z_hi": mz_hi,
            "macro_az": cfg["macro_az"], "macro_el": cfg["macro_el"],
            "clay_split_deg": 28.0 if aid == "O1_Dragon_Crossguard_Dagger" else 34.0,
            "samples": min(44, samples),
        })
        results[aid] = {"asset_id": aid, "cand_id": cand_id, "stl": str(stl_p), "qa": qa, "out_dir": str(odir)}

    bscript = paths["v6"] / f"_{cand_id}_render.py"
    bscript.write_text(_v6r4_blender_render_source(), encoding="utf-8")
    tr = time.perf_counter()
    print(f"  [Cycles OPTIX {cand_id}] Rendering {len(render_jobs)} V6_R4 Apex Heroes + Honest Matte Clay 3-Angles at {min(44, samples)} samples...", flush=True)
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bscript), "--", json.dumps({"batch": render_jobs})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V6_R4 render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")
    print(f"  [Cycles OPTIX {cand_id}] Done in {time.perf_counter()-tr:.1f}s", flush=True)

    def _fit(im, tw, th, bg=(18, 21, 28)):
        im = im.convert("RGB"); sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (tw, th), bg); t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((tw - nw) // 2, (th - nh) // 2))
        return t

    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    fs = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)

    for idx, j in enumerate(render_jobs):
        aid = j["aid"]; op = Path(j["out_prefix"])
        hp, cf, cs, cm, p1 = [op.with_name(f"{op.name}{s}.png") for s in ("_Hero", "_c_front", "_c_side", "_c_macro", "_p1")]

        plate = Image.new("RGB", (2080, 960), (14, 17, 23))
        d = ImageDraw.Draw(plate)
        d.text((20, 12), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=fh)
        d.text((540, 12), "MULTI-MATERIAL PBR HERO RENDER", fill=(120, 210, 255), font=fh)
        d.text((1060, 12), "3-ANGLE HONEST MATTE CLAY AUDIT (FRONT | SIDE 74 DEG | MACRO)", fill=(220, 226, 236), font=fh)
        plate.paste(_fit(Image.open(j["concept_img"]), 500, 890, (18, 21, 28)), (16, 48))
        plate.paste(_fit(Image.open(hp), 500, 890, (18, 21, 28)), (532, 48))
        plate.paste(_fit(Image.open(cf), 330, 870, (206, 210, 216)), (1052, 58))
        plate.paste(_fit(Image.open(cs), 330, 870, (206, 210, 216)), (1390, 58))
        plate.paste(_fit(Image.open(cm), 336, 870, (206, 210, 216)), (1728, 58))
        d.text((1062, 932), "FRONT CLAY", fill=(178, 188, 204), font=fs)
        d.text((1400, 932), "SIDE PROFILE CLAY", fill=(178, 188, 204), font=fs)
        d.text((1738, 932), "ANATOMY MACRO CLAY", fill=(178, 188, 204), font=fs)
        st_p = op.with_name(f"{op.name}_StandalonePlate.png"); plate.save(st_p)

        aud = Image.new("RGB", (1680, 934), (16, 19, 24))
        da = ImageDraw.Draw(aud)
        for p_i, (ip, lbl) in enumerate([(hp, "1. MULTI-MAT HERO (3/4)"), (p1, "2. HONEST MATTE CLAY (32 DEG)"), (cm, "3. ANATOMICAL MACRO CLAY")]):
            aud.paste(_fit(Image.open(ip), 560, 900, (16, 19, 24) if p_i == 0 else (206, 210, 216)), (p_i * 560, 34))
            da.text((p_i * 560 + 14, 9), lbl, fill=(235, 240, 248), font=fs)
        aud_p = op.with_name(f"{op.name}_Audit3P.png"); aud.save(aud_p)
        for tp in (cf, cs, cm, p1): tp.unlink(missing_ok=True)

        diff_p = op.with_name(f"{op.name}_diff.jpg")
        cv = compare_stl_to_concept(Path(j["mono_stl"]), Path(j["concept_img"]), clay_render_path=aud_p, out_diff_img=diff_p, title=f"AUTOLAB V6 {cand_id} — {aid}", allow_mirror_x=False)
        meta = {**results[aid], "cv": cv, "hero_png": str(hp), "audit_png": str(aud_p), "standalone_plate": str(st_p), "diff_png": str(diff_p)}
        (op.with_name(f"{op.name}_meta.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        results[aid] = meta
        print(f"  [CV {aid}/{cand_id}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']}", flush=True)

        c_lbl, c_plate = champ_plate_map[aid]
        if c_plate.is_file():
            compose_blind_ab_sheet(
                c_plate, st_p,
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_BlindAB.jpg",
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_key.json",
                c_lbl, cand_id, seed=2400 + idx,
            )
    return results


if __name__ == "__main__":
    run_v6r4_apex(cand_id="V6_R4", samples=44)
