#!/usr/bin/env python3
"""
2-Stream Industrial Surface Craft SDK (`cosplaydad.cad.parts.industrial_surface_craft`)
=======================================================================================
Graduated @CosplayDad3D Permanent Industrial Concrete & Cast/Welded Steel Terrain Standard.

Companion to `openvdb_stone_sculpt.py` & `gothic_stone_craft.py` (which handle medieval stone/ruins),
specifically engineered for 28mm–32mm grimdark heavy industrial structures, bunkers, refineries,
and upcycled cylinder terrain:

  Stream 1 — OpenVDB Industrial Substrate (`sculpt_industrial_openvdb`, Blender 5.2 + NumPy):
    - `board_formed_concrete` (`intensity ~ 1.00–1.05`, `voxel ~ 0.22–0.24 mm`):
        Horizontal 4.8 mm timber formwork planks, mortar flash fins, per-board depth variation +
        transferred wood grain, aggregate tooth, trapped-air bug-holes, asymmetric TrimDynamic
        chipped concrete corners, and subtle small-arms spall craters.
    - `cast_steel_armor` (`intensity ~ 0.16–0.35` refined rolled/cast steel, `0.55–0.70` heavy sand-cast;
        `voxel ~ 0.19–0.21 mm`):
        4-pass Taubin anti-facet pre-pass (erases polygon banding on curved domes/collars!),
        sharp-edge silhouette guard (prevents chewing thin truss struts/bevels), fine rolled/cast
        mill-scale micro-pitting, subtle mill roll, and glancing shrapnel score streaks.
    - Strict geometric tolerance preservation (`protect_cylinders`, `protect_z_bands`, `protect_boxes`),
      sacrificial Z<0 bed skirt (guarantees knife-crisp dead-flat Z=0), adaptive QEM decimation,
      and post-sculpt overhang relaxation (`<= 46 deg`, keeping FDM support-free!).

  Stream 2 — Crisp High-Res Forged Steel Hardware (Pure `manifold3d`, 28–48 segs, ZERO VDB blur!):
    - `build_washer_hex_bolt`         : Machined circular washer + chamfered hex nut + threaded stud tip
    - `build_weld_bead_seam` / `build_weld_ring_xy` : Continuous swept root fillet + >=57% overlapping ripples
    - `build_checkerplate_annulus` / `build_checkerplate_rect` : Paired 2-bar alternating 0°/90° raised
                                        tread clusters w/ optional flat steel backing plate (prevents VDB bleed)
    - `build_detailed_pressure_gauge` : 36-seg bezel (X=0 backplate), 6 screws, open dial, subtle outer pips & bold needle
    - `build_hires_valve_wheel`       : 36-seg smooth chamfered torus handwheel + tapered spokes + lock-nut
    - `build_hires_90deg_elbow_pipe` / `build_hires_side_pipe_stub` : 32x36-seg smooth flanged pipes
    - `build_hires_bulkhead_door`     : 28-seg triple-knuckle hinges, 4-bolt louvered upper coffer, 36-seg wheel & weld brow

CLI Entrypoint: `cd3d sculpt-industrial <in.stl> --out <out.stl> --preset board_formed_concrete|cast_steel_armor`
Zero imports from `labs/` or `cosplaydad.labs.autolab` (strict CAD layer purity).
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    extrude_xz_profile,
    extrude_yz_profile,
    slice_above_z,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe


@dataclass
class IndustrialVDBConfig:
    """Configuration for one Headless Blender 5.2 OpenVDB industrial surface sculpting pass."""

    preset: str = "board_formed_concrete"   # "board_formed_concrete" | "cast_steel_armor"
    voxel_size: float = 0.22                # 0.22-0.24 mm concrete, 0.19-0.21 mm cast steel
    target_tris: int = 125_000              # Adaptive QEM collapse target (0 = no decimation)
    intensity: float = 1.0                  # ~1.00-1.05 concrete, ~0.42-0.48 cast steel armor
    protect_cylinders: Sequence[Tuple[float, float, float]] = field(default_factory=tuple)
    protect_z_bands: Sequence[Tuple[float, float]] = field(default_factory=tuple)
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    overhang_relax_iters: int = 10
    ground_z0: bool = True
    seed: int = 404


# ==============================================================================
# STREAM 1: Headless Blender 5.2 OpenVDB Industrial Concrete & Cast-Steel Worker
# ==============================================================================
_BLENDER_INDUSTRIAL_VDB_WORKER = r'''
import bpy
import json
import math
import sys
import time
import numpy as np

t0 = time.perf_counter()
argv = sys.argv
cfg = json.loads(open(argv[argv.index("--") + 1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=cfg["in_stl"])
obj = bpy.context.active_object
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

preset = cfg["preset"]
voxel_size = float(cfg.get("voxel_size", 0.22))
intensity = float(cfg.get("intensity", 1.0))
seed = int(cfg.get("seed", 404))
has_bed_skirt = bool(cfg.get("has_bed_skirt", True))

mod_rm = obj.modifiers.new("VDBRemesh", type="REMESH")
mod_rm.mode = "VOXEL"
mod_rm.voxel_size = voxel_size
mod_rm.adaptivity = 0.0
mod_rm.use_smooth_shade = False
bpy.ops.object.modifier_apply(modifier=mod_rm.name)

mod_tri = obj.modifiers.new("Tri", type="TRIANGULATE")
mod_tri.quad_method = "SHORTEST_DIAGONAL"
bpy.ops.object.modifier_apply(modifier=mod_tri.name)

mesh = obj.data
n_v = len(mesh.vertices)
n_f = len(mesh.polygons)
n_e = len(mesh.edges)

co = np.empty(n_v * 3, dtype=np.float64)
mesh.vertices.foreach_get("co", co)
co = co.reshape((n_v, 3))

edges = np.empty(n_e * 2, dtype=np.int32)
mesh.edges.foreach_get("vertices", edges)
edges = edges.reshape((n_e, 2))

tris = np.empty(n_f * 3, dtype=np.int32)
mesh.polygons.foreach_get("vertices", tris)
tris = tris.reshape((n_f, 3))

co_orig = co.copy()
is_bed = (co_orig[:, 2] <= -1.25) if has_bed_skirt else (co_orig[:, 2] <= 0.22)

def smoothstep(e0, e1, val):
    d = float(e1 - e0)
    if abs(d) < 1e-9:
        return np.zeros_like(val, dtype=np.float64)
    t = np.clip((val - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def compute_vn_fn(V):
    v0, v1, v2 = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
    fn_raw = np.cross(v1 - v0, v2 - v0)
    fn = fn_raw / np.maximum(1e-12, np.linalg.norm(fn_raw, axis=1, keepdims=True))
    vn = np.zeros_like(V)
    np.add.at(vn, tris[:, 0], fn_raw)
    np.add.at(vn, tris[:, 1], fn_raw)
    np.add.at(vn, tris[:, 2], fn_raw)
    vn /= np.maximum(1e-12, np.linalg.norm(vn, axis=1, keepdims=True))
    return vn, fn

def compute_laplacian(V):
    ns = np.zeros_like(V)
    nc = np.zeros(len(V), dtype=np.float64)
    u, v = edges[:, 0], edges[:, 1]
    np.add.at(ns, u, V[v])
    np.add.at(ns, v, V[u])
    np.add.at(nc, u, 1.0)
    np.add.at(nc, v, 1.0)
    return ns / np.maximum(1.0, nc)[:, None] - V

def taubin_smooth(V, weight, iters=4, lam=0.48, mu=-0.46):
    out = V.copy()
    w = np.asarray(weight, dtype=np.float64) * (1.0 - is_bed.astype(np.float64))
    for _ in range(iters):
        out += (lam * w)[:, None] * compute_laplacian(out)
        out += (mu * w)[:, None] * compute_laplacian(out)
    return out

def hash_3d_01(px, py, pz, sd):
    n = (px * 374761393 + py * 668265263 + pz * 2147483647 + int(sd) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n.astype(np.float64) * (1.0 / 4294967295.0)

def value_noise_3d(x, y, z, sd=0):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)
    def _h(px, py, pz):
        return hash_3d_01(px, py, pz, sd) * 2.0 - 1.0
    c00 = _h(ix, iy, iz) + ux * (_h(ix + 1, iy, iz) - _h(ix, iy, iz))
    c10 = _h(ix, iy + 1, iz) + ux * (_h(ix + 1, iy + 1, iz) - _h(ix, iy + 1, iz))
    c01 = _h(ix, iy, iz + 1) + ux * (_h(ix + 1, iy, iz + 1) - _h(ix, iy, iz + 1))
    c11 = _h(ix, iy + 1, iz + 1) + ux * (_h(ix + 1, iy + 1, iz + 1) - _h(ix, iy + 1, iz + 1))
    return (c00 + uy * (c10 - c00)) + uz * ((c01 + uy * (c11 - c01)) - (c00 + uy * (c10 - c00)))

def worley_3d_f1_f2(x, y, z, sd=0):
    ix0 = np.floor(x).astype(np.int64)
    iy0 = np.floor(y).astype(np.int64)
    iz0 = np.floor(z).astype(np.int64)
    d1 = np.full_like(x, 1e9, dtype=np.float64)
    d2 = np.full_like(x, 1e9, dtype=np.float64)
    c_val = np.zeros_like(x, dtype=np.float64)
    for ox in (-1, 0, 1):
        cx = ix0 + ox
        for oy in (-1, 0, 1):
            cy = iy0 + oy
            for oz in (-1, 0, 1):
                cz = iz0 + oz
                fx = cx + 0.14 + 0.72 * hash_3d_01(cx, cy, cz, sd + 11)
                fy = cy + 0.14 + 0.72 * hash_3d_01(cx, cy, cz, sd + 29)
                fz = cz + 0.14 + 0.72 * hash_3d_01(cx, cy, cz, sd + 53)
                dist2 = (x - fx) ** 2 + (y - fy) ** 2 + (z - fz) ** 2
                b1 = dist2 < d1
                b2 = (~b1) & (dist2 < d2)
                d2 = np.where(b1, d1, np.where(b2, dist2, d2))
                d1 = np.where(b1, dist2, d1)
                if np.any(b1):
                    c_val = np.where(b1, hash_3d_01(cx, cy, cz, sd + 97), c_val)
    return np.sqrt(d1), np.sqrt(d2), c_val

prot = np.zeros(n_v, dtype=np.float64)
vx, vy, vz = co[:, 0], co[:, 1], co[:, 2]

for cx, cy, r_prot in cfg.get("protect_cylinders", []):
    r = np.hypot(vx - cx, vy - cy)
    prot = np.maximum(prot, 1.0 - smoothstep(r_prot - 0.8, r_prot + 1.0, r))

for z0, z1 in cfg.get("protect_z_bands", []):
    d = np.maximum(0.0, np.maximum(z0 - vz, vz - z1))
    prot = np.maximum(prot, 1.0 - smoothstep(0.0, 0.9, d))

for x0, x1, y0, y1, z0, z1 in cfg.get("protect_boxes", []):
    dx = np.maximum(0.0, np.maximum(x0 - vx, vx - x1))
    dy = np.maximum(0.0, np.maximum(y0 - vy, vy - y1))
    dz = np.maximum(0.0, np.maximum(z0 - vz, vz - z1))
    prot = np.maximum(prot, 1.0 - smoothstep(0.0, 0.8, np.sqrt(dx*dx + dy*dy + dz*dz)))

bed_fade = smoothstep(0.35, 1.35, vz)
sculpt_w = (1.0 - prot) * bed_fade

co = taubin_smooth(co, sculpt_w * 0.90, iters=4, lam=0.48, mu=-0.46)

vn, _ = compute_vn_fn(co)
lap = compute_laplacian(co)
curv = -np.sum(lap * vn, axis=1)
x, y, z = co[:, 0], co[:, 1], co[:, 2]
theta = np.arctan2(y, x)
r_xy = np.hypot(x, y)

not_overhang = smoothstep(-0.62, -0.25, vn[:, 2])
side_wall_mask = 1.0 - smoothstep(0.65, 0.92, np.abs(vn[:, 2]))
top_face_mask = smoothstep(0.70, 0.95, vn[:, 2])
eff_w = sculpt_w * not_overhang

disp = np.zeros(n_v, dtype=np.float64)

if preset == "board_formed_concrete":
    board_pitch = 4.8
    b_idx = np.floor(z / board_pitch).astype(np.int64)
    b_phase = (z / board_pitch) - b_idx
    b_hash = hash_3d_01(b_idx, np.zeros_like(b_idx), np.full_like(b_idx, 7), seed + 13) * 2.0 - 1.0
    board_step = 0.14 * b_hash * smoothstep(0.0, 0.14, b_phase) * smoothstep(1.0, 0.86, b_phase)
    seam_dist = np.minimum(b_phase, 1.0 - b_phase)
    mortar_fin = 0.25 * (1.0 - smoothstep(0.0, 0.085, seam_dist))
    # Use true world-space horizontal coordinate along face (works on BOTH cylindrical cans AND flat linear walls!)
    u_horiz = np.where(np.abs(vn[:, 1]) >= np.abs(vn[:, 0]), x, y)
    grain = 0.11 * value_noise_3d(u_horiz * 0.16, b_idx.astype(np.float64) * 3.7, z * 1.45, sd=seed + 21)

    agg_med = 0.20 * value_noise_3d(x * 0.34, y * 0.34, z * 0.34, sd=seed + 31)
    agg_fine = 0.12 * value_noise_3d(x * 0.95, y * 0.95, z * 0.95, sd=seed + 37)
    f1_pit, _, _ = worley_3d_f1_f2(x * 0.24, y * 0.24, z * 0.24, sd=seed + 43)
    bugholes = -0.36 * (1.0 - smoothstep(0.08, 0.23, f1_pit)) * smoothstep(0.25, 0.65, value_noise_3d(x * 0.15, y * 0.15, z * 0.15, sd=seed + 49) * 0.5 + 0.5)

    edge_m = smoothstep(0.018, 0.065, curv)
    f1_ch, _, c_ch = worley_3d_f1_f2(x * 0.17, y * 0.17, z * 0.17, sd=seed + 61)
    edge_chip = -0.52 * edge_m * smoothstep(0.56, 0.78, c_ch) * (1.0 - smoothstep(0.0, 0.36, f1_ch))

    # Scatter subtle small-arms spall craters directly onto real side-wall vertices (works on any hull shape!)
    rng = np.random.default_rng(seed + 99)
    craters = np.zeros(n_v, dtype=np.float64)
    side_idx = np.where((eff_w > 0.5) & (side_wall_mask > 0.5) & (vz > 7.0))[0]
    if len(side_idx) > 50:
        for _ in range(5):
            ci = int(rng.choice(side_idx))
            cx_c, cy_c, zc = float(co[ci, 0]), float(co[ci, 1]), float(co[ci, 2])
            cr_r = float(rng.uniform(2.6, 4.2))
            d_cr = np.sqrt((x - cx_c) ** 2 + (y - cy_c) ** 2 + (z - zc) ** 2)
            cr_n = 1.0 + 0.25 * value_noise_3d(x * 0.6, y * 0.6, z * 0.6, sd=seed + 101)
            bowl = -0.78 * (1.0 - smoothstep(0.0, cr_r, d_cr * cr_n))
            rim = 0.16 * np.exp(-((d_cr - cr_r * 1.05) / (cr_r * 0.28)) ** 2)
            craters += (bowl + rim)

    disp = (
        side_wall_mask * (board_step + mortar_fin + grain)
        + (0.85 * side_wall_mask + 0.45 * top_face_mask) * (agg_med + agg_fine + bugholes)
        + edge_chip
        + side_wall_mask * craters
    ) * intensity

elif preset == "cast_steel_armor":
    # Authentic rolled/cast tank-turret steel micro-pitting (fine high-freq metallic tooth,
    # NEVER coarse rocky stucco, with sharp-edge protection so thin truss struts & bevels stay razor-straight!)
    sharp_edge_guard = 1.0 - smoothstep(0.022, 0.080, np.abs(curv))
    mill_med = 0.13 * value_noise_3d(x * 1.05, y * 1.05, z * 1.05, sd=seed + 19)
    mill_fine = 0.09 * value_noise_3d(x * 2.10, y * 2.10, z * 2.10, sd=seed + 29)
    f1_pit, _, _ = worley_3d_f1_f2(x * 0.88, y * 0.88, z * 0.88, sd=seed + 11)
    cast_pits = -0.15 * (1.0 - smoothstep(0.06, 0.28, f1_pit))
    plate_roll = 0.055 * value_noise_3d(x * 0.18, y * 0.18, z * 0.18, sd=seed + 37)

    # Subtle glancing shrapnel/tool score streaks ONLY on broad flat/curved armor plates
    rng = np.random.default_rng(seed + 77)
    gouges = np.zeros(n_v, dtype=np.float64)
    z_max = float(vz.max())
    for _ in range(3):
        ang_g = float(rng.uniform(-2.6, 2.6))
        z0_g = float(rng.uniform(z_max * 0.26, z_max * 0.68))
        d_ang = (theta - ang_g + math.pi) % (2.0 * math.pi) - math.pi
        u_g = d_ang * np.maximum(15.0, r_xy)
        v_g = z - z0_g
        ca, sa = math.cos(0.48), math.sin(0.48)
        s_along = u_g * ca + v_g * sa
        s_perp = -u_g * sa + v_g * ca
        half_len = float(rng.uniform(3.8, 6.2))
        along_m = 1.0 - smoothstep(half_len * 0.55, half_len, np.abs(s_along))
        cut_v = -0.24 * along_m * (1.0 - smoothstep(0.0, 0.75, np.abs(s_perp)))
        burr_v = 0.06 * along_m * np.exp(-((np.abs(s_perp) - 0.95) / 0.35) ** 2)
        gouges += (cut_v + burr_v)

    disp = sharp_edge_guard * (mill_med + mill_fine + cast_pits + plate_roll + gouges) * intensity

disp = np.clip(disp, -1.15, 0.75) * eff_w
co += vn * disp[:, None]
co = taubin_smooth(co, eff_w * 0.35, iters=1, lam=0.35, mu=-0.30)

for _ in range(int(cfg.get("overhang_relax_iters", 10))):
    _, fn = compute_vn_fn(co)
    tz = (co[tris[:, 0], 2] + co[tris[:, 1], 2] + co[tris[:, 2], 2]) / 3.0
    bad = (fn[:, 2] < -0.695) & (tz > 0.35)
    if not np.any(bad):
        break
    bv = np.zeros(n_v, dtype=bool)
    bv[tris[bad].ravel()] = True
    bv &= (~is_bed) & (prot < 0.5)
    if not np.any(bv):
        break
    lap_r = compute_laplacian(co)
    co[bv] += 0.50 * lap_r[bv]
    co[bv, 2] += 0.04

mesh.vertices.foreach_set("co", co.ravel())
mesh.update()

target_tris = int(cfg.get("target_tris", 125000))
if target_tris > 0 and len(obj.data.polygons) > target_tris:
    ratio = max(0.05, min(0.99, float(target_tris) / float(len(obj.data.polygons))))
    mod_dec = obj.modifiers.new("DecimateQEM", type="DECIMATE")
    mod_dec.decimate_type = "COLLAPSE"
    mod_dec.ratio = ratio
    mod_dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod_dec.name)

for p in obj.data.polygons:
    p.use_smooth = False

bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
dt = round(time.perf_counter() - t0, 2)
stats = {
    "preset": preset,
    "voxel_size": voxel_size,
    "vdb_tris": n_f,
    "out_tris": len(obj.data.polygons),
    "elapsed_s": dt,
}
open(cfg["stats_json"], "w", encoding="utf-8").write(json.dumps(stats, indent=2))
print(f"[IndustrialVDB {preset}] vdb={n_f:,} -> out={len(obj.data.polygons):,} tris in {dt}s")
'''


def sculpt_industrial_openvdb(
    m: mf.Manifold,
    *,
    config: Optional[IndustrialVDBConfig] = None,
    preset: str = "board_formed_concrete",
    voxel_size: float = 0.22,
    target_tris: int = 125_000,
    intensity: float = 1.0,
    protect_cylinders: Sequence[Tuple[float, float, float]] = (),
    protect_z_bands: Sequence[Tuple[float, float]] = (),
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    overhang_relax_iters: int = 10,
    ground_z0: bool = True,
    seed: int = 404,
) -> Tuple[mf.Manifold, Dict[str, object]]:
    """Run a heavy industrial CAD shell through Headless Blender 5.2 OpenVDB concrete/cast-steel sculpting."""
    if config is not None:
        preset = config.preset
        voxel_size = config.voxel_size
        target_tris = config.target_tris
        intensity = config.intensity
        protect_cylinders = config.protect_cylinders
        protect_z_bands = config.protect_z_bands
        protect_boxes = config.protect_boxes
        overhang_relax_iters = config.overhang_relax_iters
        ground_z0 = config.ground_z0
        seed = config.seed

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix=f"ind_vdb_{preset}_") as td:
        td_p = Path(td)
        in_stl = td_p / "in.stl"
        out_stl = td_p / "out.stl"
        sc_p = td_p / "worker.py"
        cf_p = td_p / "cfg.json"
        st_p = td_p / "stats.json"

        work_m = m
        skirt_added = False
        if ground_z0:
            bb = m.bounding_box()
            z0_in = float(bb[2])
            base_cs = m.slice(z0_in + 0.16)
            if not base_cs.is_empty():
                skirt = mf.Manifold.extrude(base_cs, 1.85).translate([0.0, 0.0, z0_in - 1.65])
                work_m = m + skirt
                skirt_added = True

        export_watertight_stl(work_m, in_stl, keep_largest_island=False, ground_z=False)
        sc_p.write_text(_BLENDER_INDUSTRIAL_VDB_WORKER, encoding="utf-8")
        cfg = {
            "in_stl": str(in_stl),
            "out_stl": str(out_stl),
            "stats_json": str(st_p),
            "preset": preset,
            "voxel_size": float(voxel_size),
            "target_tris": int(target_tris),
            "intensity": float(intensity),
            "has_bed_skirt": bool(skirt_added),
            "protect_cylinders": [list(c) for c in protect_cylinders],
            "protect_z_bands": [list(b) for b in protect_z_bands],
            "protect_boxes": [list(b) for b in protect_boxes],
            "overhang_relax_iters": int(overhang_relax_iters),
            "seed": int(seed),
        }
        cf_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        with acquire_blender_gpu_lock():
            subprocess.run([str(blender), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

        tm = trimesh.load_mesh(str(out_stl), force="mesh", process=True)
        mesh_mf = mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
        out_m = mf.Manifold(mesh_mf)
        if ground_z0:
            out_m = clamp_z0_flat(slice_above_z(out_m, 0.0))
        stats = json.loads(st_p.read_text(encoding="utf-8")) if st_p.exists() else {}
        return out_m, stats


# ==============================================================================
# STREAM 2: High-Resolution Parametric Forged Steel Hardware (ZERO VDB Blur!)
# ==============================================================================
def build_washer_hex_bolt(
    r_nut: float = 1.15,
    proud_mm: float = 1.0,
    axis: str = "+X",
    anchor_mm: float = 1.2,
) -> mf.Manifold:
    """Machined circular steel washer + chamfered hex bolt head + threaded stud tip."""
    w_r = r_nut * 1.38
    w_h = min(0.42, proud_mm * 0.38)
    anchor = mf.Manifold.cylinder(anchor_mm + w_h, w_r * 0.92, w_r, 20).translate([0.0, 0.0, -anchor_mm])
    washer = mf.Manifold.cylinder(w_h, w_r, w_r * 0.96, 24)
    nut_base = mf.Manifold.cylinder(proud_mm - w_h, r_nut, r_nut * 0.86, 6).translate([0.0, 0.0, w_h])
    stud = mf.Manifold.cylinder(0.28, r_nut * 0.48, r_nut * 0.36, 12).translate([0.0, 0.0, proud_mm - 0.04])
    bolt = batch_union([anchor, washer, nut_base, stud])

    if axis == "+Z":
        return bolt
    if axis == "-Z":
        return bolt.rotate([180.0, 0.0, 0.0])
    if axis == "+X":
        return bolt.rotate([0.0, 90.0, 0.0])
    if axis == "-X":
        return bolt.rotate([0.0, -90.0, 0.0])
    if axis == "+Y":
        return bolt.rotate([-90.0, 0.0, 0.0])
    if axis == "-Y":
        return bolt.rotate([90.0, 0.0, 0.0])
    return bolt


def build_weld_bead_seam(
    points_xyz: Sequence[Tuple[float, float, float]],
    bead_r: float = 0.85,
    pitch_mm: float = 0.72,
    seed: int = 101,
) -> mf.Manifold:
    """Continuous overlapping arc-weld fillet seam (swept root spine + >=55% overlapping flattened ripples)."""
    pts = np.asarray(points_xyz, dtype=np.float64)
    if len(pts) < 2:
        return mf.Manifold()
    rng = np.random.default_rng(seed)
    eff_pitch = min(float(pitch_mm), bead_r * 0.85)
    proto = mf.Manifold.sphere(1.0, 10)
    beads: List[mf.Manifold] = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        dv = p1 - p0
        L = float(np.linalg.norm(dv))
        if L < 0.2:
            continue
        # Continuous root fillet cylinder connecting p0 -> p1 so there are NEVER pearl gaps!
        u = dv / L
        up = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(up, u)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        ang = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
        rc = bead_r * 0.74
        r_start = np.array([p0 + rc * (math.cos(a) * e1 + 0.76 * math.sin(a) * e2) for a in ang], dtype=np.float64)
        r_end = np.array([p1 + rc * (math.cos(a) * e1 + 0.76 * math.sin(a) * e2) for a in ang], dtype=np.float64)
        beads.append(loft_rings_manifold([r_start, r_end], cap_start=True, cap_end=True))

        n_b = max(3, int(round(L / eff_pitch)) + 1)
        for k in range(n_b):
            t = k / max(1, n_b - 1)
            pos = p0 + t * dv
            sc = bead_r * float(rng.uniform(0.92, 1.08))
            beads.append(proto.scale([sc, sc, sc * 0.68]).translate(pos.tolist()))
    return batch_union(beads) if beads else mf.Manifold()


def build_weld_ring_xy(
    r: float,
    z: float,
    bead_r: float = 0.82,
    pitch_mm: float = 0.70,
    n_override: Optional[int] = None,
    seed: int = 202,
) -> mf.Manifold:
    """Full 360-degree continuous overlapping arc-weld collar (torus root fillet + >=55% overlapping ripples)."""
    circ = 2.0 * math.pi * r
    eff_pitch = min(float(pitch_mm), bead_r * 0.88)
    n_min = max(32, int(round(circ / eff_pitch)))
    n_b = max(n_override, n_min) if n_override is not None else n_min
    rng = np.random.default_rng(seed)

    # Continuous smooth flattened torus fillet spine so the weld NEVER reads as detached pearls!
    rc = bead_r * 0.74
    n_v = 10
    prof = [(r + rc * math.cos(2.0 * math.pi * k / n_v), z + rc * 0.68 * math.sin(2.0 * math.pi * k / n_v)) for k in range(n_v)]
    beads: List[mf.Manifold] = [mf.CrossSection([prof]).revolve(max(48, min(96, n_b)))]

    proto = mf.Manifold.sphere(1.0, 8)
    for i in range(n_b):
        ang = i * (2.0 * math.pi / n_b)
        sc = bead_r * float(rng.uniform(0.92, 1.08))
        beads.append(proto.scale([sc, sc, sc * 0.66]).translate([r * math.cos(ang), r * math.sin(ang), z]))
    return batch_union(beads)


def _diamond_lozenge_pair(
    z_top: float,
    stud_len: float,
    stud_w: float,
    stud_h: float,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Authentic paired 2-bar industrial steel checker-plate tread clusters (0° and 90° alternating)."""
    hl = stud_len * 0.48
    hw = stud_w * 0.36
    sep = stud_w * 0.54
    z0 = z_top - 0.25
    z1 = z_top + stud_h

    def _bar(dy: float) -> mf.Manifold:
        r0 = np.asarray([(-hl, dy - hw, z0), (hl, dy - hw, z0), (hl, dy + hw, z0), (-hl, dy + hw, z0)], dtype=np.float64)
        r1 = np.asarray([(-hl * 0.78, dy - hw * 0.52, z1), (hl * 0.78, dy - hw * 0.52, z1), (hl * 0.78, dy + hw * 0.52, z1), (-hl * 0.78, dy + hw * 0.52, z1)], dtype=np.float64)
        return loft_rings_manifold([r0, r1], cap_start=True, cap_end=True)

    sx = batch_union([_bar(-sep), _bar(+sep)])
    return sx, sx.rotate([0.0, 0.0, 90.0])


def build_checkerplate_annulus(
    r_inner: float,
    r_outer: float,
    z_top: float,
    pitch: float = 4.2,
    stud_len: float = 2.8,
    stud_w: float = 1.15,
    stud_h: float = 0.56,
    with_backing_plate: bool = True,
) -> mf.Manifold:
    """Dense paired-bar industrial steel checker-plate ring w/ flat backing plate (prevents VDB deck bleed-through)."""
    z_surf = z_top + (0.18 if with_backing_plate else 0.0)
    stud_x, stud_y = _diamond_lozenge_pair(z_surf, stud_len, stud_w, stud_h)
    parts_list: List[mf.Manifold] = []
    if with_backing_plate and r_outer > r_inner + 1.0:
        back_out = mf.Manifold.cylinder(0.68, r_outer, r_outer, 72).translate([0.0, 0.0, z_top - 0.50])
        if r_inner > 0.4:
            back_in = mf.Manifold.cylinder(1.2, r_inner, r_inner, 72).translate([0.0, 0.0, z_top - 0.75])
            parts_list.append(back_out - back_in)
        else:
            parts_list.append(back_out)

    margin_in = r_inner + stud_len * 0.52
    margin_out = r_outer - stud_len * 0.52
    n_half = int(math.ceil(r_outer / pitch)) + 1
    for ix in range(-n_half, n_half + 1):
        cx = ix * pitch
        for iy in range(-n_half, n_half + 1):
            cy = iy * pitch
            rr = math.hypot(cx, cy)
            if margin_in <= rr <= margin_out:
                parts_list.append((stud_x if ((ix + iy) % 2 == 0) else stud_y).translate([cx, cy, 0.0]))
    return batch_union(parts_list) if parts_list else mf.Manifold()


def build_checkerplate_rect(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_top: float,
    pitch: float = 4.2,
    stud_len: float = 2.8,
    stud_w: float = 1.15,
    stud_h: float = 0.56,
    with_backing_plate: bool = True,
) -> mf.Manifold:
    """Dense paired-bar industrial steel checker-plate rectangle w/ flat backing plate clipped to [x0,x1] x [y0,y1]."""
    z_surf = z_top + (0.18 if with_backing_plate else 0.0)
    stud_x, stud_y = _diamond_lozenge_pair(z_surf, stud_len, stud_w, stud_h)
    parts_list: List[mf.Manifold] = []
    if with_backing_plate and (x1 - x0) > 1.0 and (y1 - y0) > 1.0:
        parts_list.append(box_xyz(x0, x1, y0, y1, z_top - 0.50, z_surf))

    margin = stud_len * 0.56
    xs = np.arange(x0 + margin, x1 - margin + 0.01, pitch)
    ys = np.arange(y0 + margin, y1 - margin + 0.01, pitch)
    for ix, cx in enumerate(xs):
        for iy, cy in enumerate(ys):
            parts_list.append((stud_x if ((ix + iy) % 2 == 0) else stud_y).translate([float(cx), float(cy), 0.0]))
    return batch_union(parts_list) if parts_list else mf.Manifold()


def build_detailed_pressure_gauge(
    bezel_r: float = 4.3,
    depth_x: float = 4.6,
    needle_deg: float = 38.0,
) -> mf.Manifold:
    """High-res 36-seg machined pressure gauge facing +X (X=0 mounting back) w/ unmistakable raised hub, ticks & needle."""
    pts_rz = [
        (bezel_r * 1.06, 0.0),
        (bezel_r * 1.06, 1.0),
        (bezel_r * 0.96, 1.4),
        (bezel_r * 0.96, depth_x - 1.1),
        (bezel_r * 1.04, depth_x - 0.7),
        (bezel_r * 1.04, depth_x - 0.25),
        (bezel_r * 0.94, depth_x),
    ]
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    rings = [np.stack([r * np.cos(ang), r * np.sin(ang), np.full(36, z)], axis=1) for r, z in pts_rz]
    body = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    dial_r = bezel_r * 0.73
    dial_z = depth_x - 1.70
    body = body - mf.Manifold.cylinder(2.6, dial_r, dial_r * 1.05, 36).translate([0.0, 0.0, dial_z])

    adds: List[mf.Manifold] = [body]
    scr = mf.Manifold.cylinder(0.48, 0.44, 0.34, 8).translate([0.0, 0.0, depth_x - 0.14])
    for i in range(6):
        a = math.radians(i * 60.0 + 30.0)
        adds.append(scr.translate([bezel_r * 0.87 * math.cos(a), bezel_r * 0.87 * math.sin(a), 0.0]))

    tick = box_xyz(-0.15, 0.15, dial_r * 0.80, dial_r * 0.96, dial_z - 0.15, dial_z + 0.26)
    for t_ang in (-110.0, -55.0, 0.0, 55.0, 110.0):
        adds.append(tick.rotate([0.0, 0.0, t_ang]))

    pivot = mf.Manifold.cylinder(1.25, 0.92, 0.72, 20).translate([0.0, 0.0, dial_z - 0.15])
    needle = loft_rings_manifold([
        np.asarray([(-0.48, -0.95, dial_z - 0.1), (0.48, -0.95, dial_z - 0.1), (0.16, dial_r * 0.88, dial_z - 0.1), (-0.16, dial_r * 0.88, dial_z - 0.1)], dtype=np.float64),
        np.asarray([(-0.34, -0.82, dial_z + 1.06), (0.34, -0.82, dial_z + 1.06), (0.11, dial_r * 0.84, dial_z + 0.96), (-0.11, dial_r * 0.84, dial_z + 0.96)], dtype=np.float64),
    ], cap_start=True, cap_end=True).rotate([0.0, 0.0, needle_deg])
    adds.extend([pivot, needle])
    return batch_union(adds).rotate([0.0, 90.0, 0.0])


def build_hires_valve_wheel(
    radius_mm: float = 7.6,
    rim_r: float = 1.25,
    n_spokes: int = 5,
) -> mf.Manifold:
    """Smooth 36-segment chamfered-torus industrial handwheel in XY plane + tapered spokes + lock-nut."""
    n_u, n_v = 36, 12
    R = radius_mm - rim_r
    prof = [
        (R + rim_r * math.cos(2.0 * math.pi * k / n_v), rim_r * math.sin(2.0 * math.pi * k / n_v))
        for k in range(n_v)
    ]
    rim = mf.CrossSection([prof]).revolve(n_u)
    hub = mf.Manifold.cylinder(rim_r * 2.1, rim_r * 1.75, rim_r * 1.45, 24, center=True)
    nut = mf.Manifold.cylinder(1.1, rim_r * 0.95, rim_r * 0.85, 6).translate([0.0, 0.0, rim_r * 0.95])
    adds: List[mf.Manifold] = [rim, hub, nut]
    spoke_len = R + 0.4
    for i in range(n_spokes):
        sp = mf.Manifold.cylinder(spoke_len, rim_r * 0.72, rim_r * 0.56, 12).rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, i * (360.0 / n_spokes)])
        adds.append(sp)
    return batch_union(adds)


def build_hires_90deg_elbow_pipe(
    bend_r: float = 10.5,
    pipe_r: float = 3.7,
    z_center: float = 9.8,
    straight_a: float = 3.0,
    straight_b: float = 6.5,
    grounded_to_z0: bool = True,
) -> mf.Manifold:
    """Smooth 32x36-seg swept 90-degree curved industrial pipe w/ 32-seg bolted flanges & grounded 45° cradle."""
    n_seg = 32
    pts: List[Tuple[float, float, float]] = [(0.0, 0.0, 0.0), (straight_a, 0.0, 0.0)]
    cx, cy = straight_a, bend_r
    for i in range(1, n_seg + 1):
        t = i / n_seg
        phi = -math.pi * 0.5 + t * math.pi * 0.5
        pts.append((cx + bend_r * math.cos(phi), cy + bend_r * math.sin(phi), phi + math.pi * 0.5))
    pts.append((cx + bend_r, cy + straight_b, math.pi * 0.5))

    n_ring = 36
    ring_ang = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    rings: List[np.ndarray] = []
    for px, py, tang in pts:
        nx, ny = -math.sin(tang), math.cos(tang)
        ring = np.zeros((n_ring, 3), dtype=np.float64)
        for k, a in enumerate(ring_ang):
            ca, sa = math.cos(float(a)), math.sin(float(a))
            ring[k, 0] = px + pipe_r * ca * nx
            ring[k, 1] = py + pipe_r * ca * ny
            ring[k, 2] = z_center + pipe_r * sa
        rings.append(ring)

    adds: List[mf.Manifold] = [loft_rings_manifold(rings, cap_start=True, cap_end=True)]
    for idx_f in (1, len(pts) // 2, len(pts) - 2):
        px, py, tang = pts[idx_f]
        fl = mf.Manifold.cylinder(3.2, pipe_r + 2.1, pipe_r + 2.1, 28).rotate([0.0, 90.0, 0.0]).translate([-1.6, 0.0, 0.0])
        adds.append(fl.rotate([0.0, 0.0, math.degrees(tang)]).translate([px, py, z_center]))

    if grounded_to_z0 and z_center > 2.0:
        half_w, top_w = pipe_r * 0.54, pipe_r * 0.94
        z_mid, z_grip = max(0.0, z_center - pipe_r * 0.92), z_center - pipe_r * 0.12
        ob, ib, ot, it = [], [], [], []
        for px, py, tang in pts:
            nx, ny = -math.sin(tang), math.cos(tang)
            ob.append((px + half_w * nx, py + half_w * ny))
            ib.append((px - half_w * nx, py - half_w * ny))
            ot.append((px + top_w * nx, py + top_w * ny))
            it.append((px - top_w * nx, py - top_w * ny))
        pb, pt = ob + list(reversed(ib)), ot + list(reversed(it))
        adds.append(loft_rings_manifold([
            np.asarray([(x, y, 0.0) for x, y in pb], dtype=np.float64),
            np.asarray([(x, y, z_mid) for x, y in pb], dtype=np.float64),
            np.asarray([(x, y, z_grip) for x, y in pt], dtype=np.float64),
        ], cap_start=True, cap_end=True))

    return slice_above_z(batch_union(adds), 0.0)


def build_hires_side_pipe_stub(
    length_x: float = 18.5,
    pipe_r: float = 5.5,
    z_center: float = 13.0,
) -> mf.Manifold:
    """High-res 36-seg industrial drain pipe w/ washered 8-bolt octagonal flange & grounded 45° saddle."""
    pipe = mf.Manifold.cylinder(length_x, pipe_r, pipe_r, 36).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, z_center])
    flanges: List[mf.Manifold] = [pipe]
    for fx in (2.8, length_x - 3.0):
        fl = mf.Manifold.cylinder(3.2, pipe_r + 2.9, pipe_r + 2.9, 8).rotate([0.0, 90.0, 0.0]).translate([fx, 0.0, z_center])
        flanges.append(fl)
        for b_ang in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
            ba = math.radians(b_ang)
            flanges.append(
                build_washer_hex_bolt(r_nut=0.82, proud_mm=0.88, axis="+X").translate(
                    [fx + 3.2, (pipe_r + 1.65) * math.cos(ba), z_center + (pipe_r + 1.65) * math.sin(ba)]
                )
            )
    bore = mf.Manifold.cylinder(7.0, pipe_r - 1.9, pipe_r - 1.9, 36).rotate([0.0, 90.0, 0.0]).translate([length_x - 5.2, 0.0, z_center])
    saddle = extrude_xz_profile(
        [(0.0, 0.0), (length_x - 1.0, 0.0), (length_x - 1.0, z_center - pipe_r * 0.35), (0.0, z_center - pipe_r * 0.35)],
        -pipe_r * 0.65, pipe_r * 0.65,
    )
    wing_yz = [
        (-pipe_r * 0.94, z_center - pipe_r * 0.25),
        (pipe_r * 0.94, z_center - pipe_r * 0.25),
        (pipe_r * 0.54, max(0.0, z_center - pipe_r * 0.96)),
        (-pipe_r * 0.54, max(0.0, z_center - pipe_r * 0.96)),
    ]
    wing = extrude_yz_profile(wing_yz, 0.5, length_x - 0.8)
    return slice_above_z(batch_union(flanges + [saddle, wing]) - bore, 0.0)


def build_hires_bulkhead_door(
    width_y: float = 28.5,
    height_z: float = 34.0,
    depth_x: float = 9.8,
    with_brow_visor: bool = True,
    with_wheel: bool = True,
) -> mf.Manifold:
    """High-res Stream-2 welded submarine blast bulkhead facing +X w/ 28-seg hinges, washered bolts & 36-seg wheel."""
    def _dbox(dx: float, dy: float, dz: float, cb: float = 1.0, ct: float = 0.9) -> mf.Manifold:
        hx, hy = dx * 0.5, dy * 0.5
        cb = min(cb, dz * 0.42, hx * 0.6, hy * 0.6)
        ct = min(ct, dz * 0.42, hx * 0.6, hy * 0.6)
        def _r(ax: float, ay: float, z: float) -> np.ndarray:
            return np.asarray([(-ax, -ay, z), (ax, -ay, z), (ax, ay, z), (-ax, ay, z)], dtype=np.float64)
        return loft_rings_manifold([_r(hx - cb, hy - cb, 0.0), _r(hx, hy, cb), _r(hx, hy, dz - ct), _r(hx - ct, hy - ct, dz)], cap_start=True, cap_end=True)

    def _cyl(prof: Sequence[Tuple[float, float]], segs: int = 28) -> mf.Manifold:
        a = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        return loft_rings_manifold([np.stack([r * np.cos(a), r * np.sin(a), np.full(segs, z)], axis=1) for r, z in prof], cap_start=True, cap_end=True)

    frame_outer = chamfered_z_prism(depth_x, width_y, height_z, ch_xy=2.6, ch_top=1.6).translate([depth_x * 0.5, 0.0, 0.0])
    frame_step = chamfered_z_prism(depth_x - 2.2, width_y + 3.4, height_z - 1.5, ch_xy=1.4, ch_top=1.1).translate([(depth_x - 2.2) * 0.5, 0.0, 0.0])
    frame = batch_union([frame_outer, frame_step])

    dw, dh, cham = width_y - 7.4, height_z - 6.2, 4.8
    pts_yz = [(-dw * 0.5, 2.4), (dw * 0.5, 2.4), (dw * 0.5, dh - cham), (dw * 0.5 - cham, dh), (-dw * 0.5 + cham, dh), (-dw * 0.5, dh - cham)]
    frame = frame - extrude_yz_profile(pts_yz, depth_x - 5.0, depth_x + 2.5)

    adds: List[mf.Manifold] = [frame]
    door_x = depth_x - 5.0
    adds.append(box_xyz(door_x - 1.2, door_x + 1.4, -dw * 0.47, dw * 0.47, 2.4, dh - 0.5))
    adds.append(_dbox(2.2, dw * 0.72, dh * 0.24, 0.9, 0.9).translate([door_x + 1.6, 0.0, dh * 0.08]))
    # Detailed upper door inspection coffer: beveled frame + 4 corner micro-bolts + 3 recessed vent ribs!
    up_h = dh * 0.22
    up_w = dw * 0.68
    up_z0 = dh * 0.69
    up_plate = _dbox(2.2, up_w, up_h, 0.9, 0.9).translate([door_x + 1.6, 0.0, up_z0])
    up_recess = box_xyz(door_x + 1.85, door_x + 3.2, -up_w * 0.36, up_w * 0.36, up_z0 + up_h * 0.22, up_z0 + up_h * 0.78)
    adds.append(up_plate - up_recess)
    for k_rib in range(3):
        rz = up_z0 + up_h * (0.30 + k_rib * 0.20)
        adds.append(extrude_xz_profile(
            [(door_x + 1.6, rz - 0.55), (door_x + 2.55, rz - 0.15), (door_x + 2.55, rz + 0.35), (door_x + 1.6, rz + 0.55)],
            -up_w * 0.34, up_w * 0.34,
        ))
    mb = build_washer_hex_bolt(r_nut=0.62, proud_mm=0.62, axis="+X")
    for sy_b in (-1.0, 1.0):
        for sz_b in (up_z0 + 1.4, up_z0 + up_h - 1.4):
            adds.append(mb.translate([door_x + 2.7, sy_b * (up_w * 0.42), sz_b]))
    for z_bar in (dh * 0.34, dh * 0.66):
        bar_pts = [(door_x, z_bar - 1.6), (door_x + 2.9, z_bar - 0.7), (door_x + 2.9, z_bar + 0.7), (door_x, z_bar + 1.6)]
        adds.append(extrude_xz_profile(bar_pts, -dw * 0.44, dw * 0.44))
    adds.append(chamfered_z_prism(2.4, 3.0, dh - 5.2, ch_xy=0.5, ch_top=0.5).translate([door_x + 1.4, 0.0, 3.4]))

    for hz in (dh * 0.26, dh * 0.74):
        hinge = _cyl([
            (0.8, hz - 4.6), (2.7, hz - 2.8), (2.7, hz - 1.4), (2.0, hz - 1.0),
            (2.7, hz - 0.6), (2.7, hz + 0.6), (2.0, hz + 1.0), (2.7, hz + 1.4), (2.7, hz + 2.8), (1.0, hz + 4.2),
        ], segs=28)
        adds.append(hinge.translate([depth_x, -dw * 0.5 - 0.9, 0.0]))

    for lz in (dh * 0.20, dh * 0.42, dh * 0.64, dh * 0.84):
        adds.append(_dbox(3.6, 3.6, 4.0, 1.1, 0.9).translate([depth_x - 0.1, dw * 0.5 + 0.4, lz - 2.0]))

    bolt = build_washer_hex_bolt(r_nut=1.0, proud_mm=1.0, axis="+X")
    for sy in (-1.0, 1.0):
        for bz in np.linspace(4.2, height_z - 4.5, 6):
            adds.append(bolt.translate([depth_x, sy * (width_y * 0.5 - 1.8), float(bz)]))
    for by in (-width_y * 0.28, 0.0, width_y * 0.28):
        adds.append(bolt.translate([depth_x, by, height_z - 2.6]))

    if with_wheel:
        wz = dh * 0.50
        boss = _cyl([(2.2, 0.0), (5.0, 2.4), (4.4, 3.6)], segs=32).rotate([0.0, 90.0, 0.0]).translate([door_x + 0.6, 0.0, wz])
        wheel = build_hires_valve_wheel(radius_mm=6.4, rim_r=1.15, n_spokes=4).rotate([0.0, 90.0, 0.0]).translate([door_x + 4.0, 0.0, wz])
        w_prop = extrude_xz_profile([(door_x, wz - 9.4), (door_x + 4.4, wz - 5.2), (door_x + 4.4, wz - 3.2), (door_x, wz - 3.2)], -1.6, 1.6)
        adds.extend([boss, wheel, w_prop])

    if with_brow_visor:
        visor_pts = [
            (0.0, height_z - 7.5), (depth_x, height_z - 7.5), (depth_x + 6.5, height_z - 0.8),
            (depth_x + 6.5, height_z + 2.8), (depth_x + 2.2, height_z + 4.6), (0.0, height_z + 4.6),
        ]
        adds.append(extrude_xz_profile(visor_pts, -width_y * 0.5 - 2.4, width_y * 0.5 + 2.4))
        for sy in (-1.0, 1.0):
            vg = extrude_xz_profile(
                [(depth_x - 1.0, height_z - 12.0), (depth_x + 6.0, height_z - 1.2), (depth_x + 6.0, height_z + 1.8), (depth_x - 1.0, height_z + 1.8)],
                sy * (width_y * 0.5 - 0.5) if sy > 0 else -(width_y * 0.5 + 2.4),
                sy * (width_y * 0.5 + 2.4) if sy > 0 else -(width_y * 0.5 - 0.5),
            )
            adds.append(vg)
        adds.append(build_weld_bead_seam([(depth_x, -width_y * 0.48, height_z + 4.2), (depth_x, width_y * 0.48, height_z + 4.2)], bead_r=0.82, pitch_mm=0.68, seed=311))

    return slice_above_z(batch_union(adds), 0.0)


__all__ = [
    "IndustrialVDBConfig",
    "build_checkerplate_annulus",
    "build_checkerplate_rect",
    "build_detailed_pressure_gauge",
    "build_hires_90deg_elbow_pipe",
    "build_hires_bulkhead_door",
    "build_hires_side_pipe_stub",
    "build_hires_valve_wheel",
    "build_washer_hex_bolt",
    "build_weld_bead_seam",
    "build_weld_ring_xy",
    "sculpt_industrial_openvdb",
]


def _parse_triples(raw_list: Sequence[str]) -> List[Tuple[float, float, float]]:
    out: List[Tuple[float, float, float]] = []
    for item in raw_list:
        vals = [float(x.strip()) for x in item.split(",")]
        if len(vals) != 3:
            raise ValueError(f"Expected cx,cy,r triple, got {item!r}")
        out.append((vals[0], vals[1], vals[2]))
    return out


def _parse_pairs(raw_list: Sequence[str]) -> List[Tuple[float, float]]:
    out: List[Tuple[float, float]] = []
    for item in raw_list:
        vals = [float(x.strip()) for x in item.split(",")]
        if len(vals) != 2:
            raise ValueError(f"Expected z0,z1 pair, got {item!r}")
        out.append((vals[0], vals[1]))
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="cd3d sculpt-industrial",
        description="Sculpt an STL with 2-Stream OpenVDB board-formed concrete or rolled/cast steel armor.",
    )
    ap.add_argument("in_stl", type=Path, help="Input watertight STL path")
    ap.add_argument("--out", required=True, type=Path, help="Output sculpted watertight STL path")
    ap.add_argument(
        "--preset",
        default="board_formed_concrete",
        choices=["board_formed_concrete", "cast_steel_armor", "fortified_ferrocrete"],
        help="Industrial surface preset (default: board_formed_concrete; fortified_ferrocrete adds FoldForge arris chipping & world-space fracture)",
    )
    ap.add_argument("--voxel", type=float, default=None, help="OpenVDB voxel size in mm (default: 0.20 fortified, 0.23 concrete, 0.19 steel)")
    ap.add_argument("--intensity", type=float, default=None, help="Displacement intensity (default: 1.03 fortified, 1.0 concrete, 0.28 steel)")
    ap.add_argument("--tris", type=int, default=160_000, help="Target QEM decimated triangle budget (0 = no decimation)")
    ap.add_argument("--seed", type=int, default=404, help="Deterministic procedural noise seed")
    ap.add_argument("--no-ground", action="store_true", help="Do not clamp/ground output at Z=0")
    ap.add_argument("--protect-cyl", action="append", default=[], metavar="CX,CY,R", help="Protect vertical cylinder from sculpting")
    ap.add_argument("--protect-z", action="append", default=[], metavar="Z0,Z1", help="Protect Z elevation band from sculpting")
    args = ap.parse_args(argv)

    tm = trimesh.load_mesh(str(args.in_stl), force="mesh", process=True)
    m_in = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    if args.preset == "fortified_ferrocrete":
        from cosplaydad.cad.parts.fortification_craft import IBConcreteVDBConfig, sculpt_ib_concrete_and_fracture

        f_cfg = IBConcreteVDBConfig(
            voxel_size=float(args.voxel) if args.voxel is not None else 0.20,
            target_tris=int(args.tris),
            intensity=float(args.intensity) if args.intensity is not None else 1.03,
            protect_z_bands=_parse_pairs(args.protect_z),
            ground_z0=not bool(args.no_ground),
            seed=int(args.seed),
        )
        m_out, stats = sculpt_ib_concrete_and_fracture(m_in, f_cfg)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        export_watertight_stl(m_out, args.out, keep_largest_island=False, ground_z=f_cfg.ground_z0)
        print(json.dumps({"out": str(args.out), "stats": stats}, indent=2))
        return 0

    voxel = float(args.voxel) if args.voxel is not None else (0.23 if args.preset == "board_formed_concrete" else 0.19)
    intensity = float(args.intensity) if args.intensity is not None else (1.00 if args.preset == "board_formed_concrete" else 0.28)
    cfg = IndustrialVDBConfig(
        preset=args.preset,
        voxel_size=voxel,
        target_tris=int(args.tris),
        intensity=intensity,
        protect_cylinders=_parse_triples(args.protect_cyl),
        protect_z_bands=_parse_pairs(args.protect_z),
        ground_z0=not bool(args.no_ground),
        seed=int(args.seed),
    )
    m_out, stats = sculpt_industrial_openvdb(m_in, config=cfg)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    export_watertight_stl(m_out, args.out, keep_largest_island=False, ground_z=cfg.ground_z0)
    print(json.dumps({"out": str(args.out), "stats": stats}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
