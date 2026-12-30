#!/usr/bin/env python3
"""
Fortification, Ruin Fracture & Smooth Micro-Hardware Craft SDK
(`cosplaydad.cad.parts.fortification_craft`)
==============================================================
Graduated permanent `@CosplayDad3D` / GrimDad tabletop terrain surface-craft,
shattered-ruin fracture, and ultra-smooth FDM-safe micro-hardware toolkit
(proven through 7 macro-zoom blind cycles on IB04 -> 8.5 Flash / 8.0 Pro /
9.0 Hardware & Curves SHIP, and expanded for Gothic & Cathedral ruins).

Architecture (3-Stream Zero-Support Hybrid):
  - **Stream 1A (`sculpt_ib_concrete_and_fracture`):**
      High-resolution (`0.19-0.21 mm`) Headless Blender 5.2 OpenVDB world-space
      concrete, weathered arris chipping & FoldForge Voronoi 3D shattered-rock
      fracture engine with upward-slope overhang clamps & sacrificial Z<0 skirt.
  - **Stream 1B (`add_steel_battle_scars`, `sculpt_ib_cast_armor_steel`):**
      Proven Steel-vs-Concrete Material Contrast Law: keep rolled steel plates
      razor-crisp pure `manifold3d` with pre-boolean `.refine_to_length(2.4)` +
      exact outward-normal 360-deg bullet craters (with raised forged splash lips)
      and burred V-trough shrapnel gouges — preserving bold material contrast
      against rough OpenVDB concrete/stone!
  - **Stream 1C (Pre-VDB FoldForge Fracture, Skyline & Rubble Builders):**
      * `build_cleaved_rock_chunk`            : Irregular angular cleaved rock/concrete chunk (Z=0)
      * `build_cleaved_rubble_mound`          : Multi-tier grounded cleaved quarry & concrete talus
      * `build_shattered_breach_strata`       : Multi-tiered stepped artillery breach & core blocks
      * `build_torn_armor_plate_remnant`      : Outward blast-curled tapered torn steel plate edge
      * `build_shattered_ruin_skyline_blocks` : Multi-depth sheared stone/masonry skyline fracture core
      * `build_broken_floor_cliff_and_joists` : Fractured balcony cliff rim + broken sub-floor joists
  - **Stream 2 (Post-VDB Ultra-Smooth High-Res Micro-Hardware, 32-80 segs, <=40 deg FDM):**
      * `build_precision_fastener`            : hex_washer | slotted_screw | socket_cap | dome_rivet
      * `build_ribbed_bent_rebar`             : 24-seg constant-core helical-ribbed bent steel rebar
      * `build_weld_bead_ribbon`              : Continuous root fillet + 72%-overlap organic welds
      * `build_smooth_valve_wheel`            : 64x20-seg chamfered-torus spoked valve handwheel
      * `build_bolted_manway_hatch`           : 80-seg circular flanged manway w/ hinges, dogs & wheel
      * `build_flanged_valve_manifold`        : 72x64 curved elbow pipe, escutcheons, valve & tee gauge
      * `build_precision_pressure_gauge`      : 64-seg open bezel, 6 bezel screws, ticks & needle
      * `build_flush_sump_grate`              : 2.6 mm deep drainage sump grate w/ 4 slotted screws
      * `build_lifting_padeye`                : Welded armored lifting shackle lug w/ teardrop eye
      * `build_forged_gothic_tie_strap`       : Forged wrought-iron masonry strap clamp w/ rivets/welds
      * `build_gothic_drainage_scupper`       : Tapered brutalist stone/iron rainwater spout & drainpipe
      * `build_gothic_trefoil_mullion`        : Support-free Gothic Y-tracery + chamfered trefoil oculus

Zero imports from `labs/` or `cosplaydad.labs.autolab` (strict CAD layer purity).
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    slice_above_z,
)
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe


# ==============================================================================
# STREAM 1A & 1B: High-Res World-Space OpenVDB Concrete/Fracture & Cast Steel
# ==============================================================================
@dataclass
class IBConcreteVDBConfig:
    """World-space concrete, weathered-edge, and shattered-fracture OpenVDB configuration."""

    style: str = "fortified_ferrocrete"       # "fortified_ferrocrete" | "fractured_ashlar"
    voxel_size: float = 0.20                  # 0.19-0.21 mm captures macro formwork & arris chips
    target_tris: int = 235_000                # Preserves macro grain, chips & cleaved rock facets
    intensity: float = 1.03                   # Balanced Goldilocks contrast (proven C5/C7!)
    board_pitch_mm: float = 4.4
    arris_chip_gain: float = 1.18             # FoldForge TrimDynamic broken edge intensity
    crumble_gain: float = 1.22                # FoldForge Voronoi rock-cleavage fracture intensity
    tie_hole_xs: Sequence[float] = field(default_factory=tuple)
    tie_hole_zs: Sequence[float] = field(default_factory=tuple)
    crumble_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    crumble_segments_xz: Sequence[Tuple[float, float, float, float]] = field(default_factory=tuple)
    crumble_segments_xy: Sequence[Tuple[float, float, float, float]] = field(default_factory=tuple)
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    protect_z_bands: Sequence[Tuple[float, float]] = field(default_factory=tuple)
    trim_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    overhang_relax_iters: int = 12
    ground_z0: bool = True
    seed: int = 704


@dataclass
class IBArmorSteelVDBConfig:
    """Optional fine rolled/cast steel OpenVDB modifier (use subtle intensity <= 0.30 to preserve steel-vs-stone contrast!)."""

    voxel_size: float = 0.19
    target_tris: int = 115_000
    intensity: float = 0.26
    n_ricochets: int = 7
    n_gouges: int = 5
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    protect_z_bands: Sequence[Tuple[float, float]] = field(default_factory=tuple)
    overhang_relax_iters: int = 10
    ground_z0: bool = False
    seed: int = 812


_BLENDER_IB_VDB_WORKER = r'''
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

mode = cfg["mode"]
voxel_size = float(cfg.get("voxel_size", 0.20))
intensity = float(cfg.get("intensity", 1.03))
seed = int(cfg.get("seed", 704))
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
n_v, n_f, n_e = len(mesh.vertices), len(mesh.polygons), len(mesh.edges)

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
is_bed = (co_orig[:, 2] <= -1.25) if has_bed_skirt else (co_orig[:, 2] <= 0.18)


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


def taubin_smooth(V, weight, iters=4, lam=0.50, mu=-0.48):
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
                fx = cx + 0.13 + 0.74 * hash_3d_01(cx, cy, cz, sd + 11)
                fy = cy + 0.13 + 0.74 * hash_3d_01(cx, cy, cz, sd + 29)
                fz = cz + 0.13 + 0.74 * hash_3d_01(cx, cy, cz, sd + 53)
                dist2 = (x - fx) ** 2 + (y - fy) ** 2 + (z - fz) ** 2
                b1 = dist2 < d1
                b2 = (~b1) & (dist2 < d2)
                d2 = np.where(b1, d1, np.where(b2, dist2, d2))
                d1 = np.where(b1, dist2, d1)
                if np.any(b1):
                    c_val = np.where(b1, hash_3d_01(cx, cy, cz, sd + 97), c_val)
    return np.sqrt(d1), np.sqrt(d2), c_val


def box_mask_3d(V, boxes, feather=0.70):
    m = np.zeros(len(V), dtype=np.float64)
    if not boxes:
        return m
    vx, vy, vz = V[:, 0], V[:, 1], V[:, 2]
    for x0, x1, y0, y1, z0, z1 in boxes:
        dx = np.maximum(0.0, np.maximum(x0 - vx, vx - x1))
        dy = np.maximum(0.0, np.maximum(y0 - vy, vy - y1))
        dz = np.maximum(0.0, np.maximum(z0 - vz, vz - z1))
        m = np.maximum(m, 1.0 - smoothstep(0.0, feather, np.sqrt(dx * dx + dy * dy + dz * dz)))
    return m


def dist_to_segments_2d(va, vb, segs):
    best = np.full_like(va, 1e6, dtype=np.float64)
    for a0, b0, a1, b1 in segs:
        da, db = a1 - a0, b1 - b0
        l2 = da * da + db * db
        if l2 < 1e-9:
            d = np.hypot(va - a0, vb - b0)
        else:
            t = np.clip(((va - a0) * da + (vb - b0) * db) / l2, 0.0, 1.0)
            d = np.hypot(va - (a0 + t * da), vb - (b0 + t * db))
        best = np.minimum(best, d)
    return best


vx, vy, vz = co[:, 0], co[:, 1], co[:, 2]
prot = box_mask_3d(co, cfg.get("protect_boxes", []), feather=0.75)
for z0, z1 in cfg.get("protect_z_bands", []):
    d = np.maximum(0.0, np.maximum(z0 - vz, vz - z1))
    prot = np.maximum(prot, 1.0 - smoothstep(0.0, 0.85, d))

bed_fade = smoothstep(0.30, 1.25, vz) if has_bed_skirt else np.ones(n_v, dtype=np.float64)
keep_m = (1.0 - prot) * bed_fade

vn0, _ = compute_vn_fn(co)
lap0 = compute_laplacian(co)
curv0 = -np.sum(lap0 * vn0, axis=1)
if mode == "concrete_and_fracture":
    anti_w = keep_m * smoothstep(-0.045, -0.008, curv0)
    co = taubin_smooth(co, anti_w, iters=5, lam=0.52, mu=-0.50)
else:
    co = taubin_smooth(co, keep_m * 0.85, iters=4, lam=0.46, mu=-0.44)

vn, _ = compute_vn_fn(co)
lap = compute_laplacian(co)
curv = -np.sum(lap * vn, axis=1)
x, y, z = co[:, 0], co[:, 1], co[:, 2]

edge_mask = smoothstep(0.012, 0.056, curv)
mortar_keep = smoothstep(-0.024, 0.005, curv)
side_wall_mask = 1.0 - smoothstep(0.62, 0.90, np.abs(vn[:, 2]))
top_face_mask = smoothstep(0.62, 0.90, vn[:, 2])

if mode == "concrete_and_fracture":
    board_pitch = float(cfg.get("board_pitch_mm", 4.4))
    arris_gain = float(cfg.get("arris_chip_gain", 1.18))
    crumble_gain = float(cfg.get("crumble_gain", 1.22))
    trim_m = box_mask_3d(co, cfg.get("trim_boxes", []), feather=0.60)
    trim_scale = 1.0 - 0.45 * trim_m

    u_horiz = np.where(np.abs(vn[:, 1]) >= np.abs(vn[:, 0]), x, y)

    b_idx = np.floor(z / board_pitch).astype(np.int64)
    b_phase = (z / board_pitch) - b_idx
    b_hash = hash_3d_01(b_idx, np.zeros_like(b_idx), np.full_like(b_idx, 17), seed + 13) * 2.0 - 1.0
    plank_x_idx = np.floor((u_horiz + b_idx * 11.3) / 26.0).astype(np.int64)
    plank_x_ph = ((u_horiz + b_idx * 11.3) / 26.0) - plank_x_idx
    plank_step_h = hash_3d_01(plank_x_idx, b_idx, np.full_like(b_idx, 5), seed + 19) * 2.0 - 1.0

    board_step = (0.14 * b_hash + 0.09 * plank_step_h) * smoothstep(0.0, 0.12, b_phase) * smoothstep(1.0, 0.88, b_phase)
    seam_h_dist = np.minimum(b_phase, 1.0 - b_phase)
    seam_v_dist = np.minimum(plank_x_ph, 1.0 - plank_x_ph)
    mortar_fin = 0.24 * (1.0 - smoothstep(0.0, 0.075, seam_h_dist)) + 0.12 * (1.0 - smoothstep(0.0, 0.024, seam_v_dist))
    timber_grain = 0.115 * value_noise_3d(u_horiz * 0.14, b_idx.astype(np.float64) * 3.1, z * 1.55, sd=seed + 21)

    tie_cones = np.zeros(n_v, dtype=np.float64)
    txs = cfg.get("tie_hole_xs", [])
    tzs = cfg.get("tie_hole_zs", [])
    if txs and tzs:
        front_back = smoothstep(0.55, 0.88, np.abs(vn[:, 1]))
        for tx in txs:
            for tz in tzs:
                d_tie = np.hypot(x - float(tx), z - float(tz))
                cone = -0.68 * (1.0 - smoothstep(0.35, 1.55, d_tie))
                rim = 0.08 * np.exp(-((d_tie - 1.75) / 0.45) ** 2)
                tie_cones += front_back * (cone + rim)

    _, _, block_cell = worley_3d_f1_f2(x * 0.14, y * 0.14, z * 0.18, sd=seed + 27)
    wear_var = 0.45 + 1.25 * block_cell

    agg_med = 0.16 * value_noise_3d(x * 0.42, y * 0.42, z * 0.42, sd=seed + 31)
    agg_fine = 0.105 * value_noise_3d(x * 1.35, y * 1.35, z * 1.35, sd=seed + 37)
    f1_pit, _, pit_id = worley_3d_f1_f2(x * 0.36, y * 0.36, z * 0.38, sd=seed + 43)
    bugholes = -0.34 * (1.0 - smoothstep(0.06, 0.22, f1_pit)) * smoothstep(0.42, 0.84, pit_id)

    wx = x + 3.2 * value_noise_3d(x * 0.16, y * 0.16, z * 0.16, sd=seed + 45)
    wy = y + 3.2 * value_noise_3d(x * 0.16, y * 0.16, z * 0.16, sd=seed + 46)
    wz = z + 2.6 * value_noise_3d(x * 0.16, y * 0.16, z * 0.16, sd=seed + 48)
    cf1_s, cf2_s, c_sid = worley_3d_f1_f2(wx * 0.095, wy * 0.095, wz * 0.115, sd=seed + 47)
    crack_gate = smoothstep(0.54, 0.86, c_sid) * smoothstep(-0.1, 0.45, value_noise_3d(x * 0.08, y * 0.08, z * 0.08, sd=seed + 49))
    stress_crack = -0.34 * (1.0 - smoothstep(0.0, 0.048, cf2_s - cf1_s)) * crack_gate

    fl1, _, fl_id = worley_3d_f1_f2(x * 0.28, y * 0.28, z * 0.34, sd=seed + 53)
    spall_patch = -0.32 * smoothstep(0.76, 0.93, fl_id) * smoothstep(0.44, 0.12, fl1)

    e_f1, _, _ = worley_3d_f1_f2(x * 0.42, y * 0.42, z * 0.46, sd=seed + 61)
    e_gate = value_noise_3d(x * 0.48, y * 0.48, z * 0.52, sd=seed + 63)
    chip_bite = smoothstep(0.44, 0.08, e_f1) * smoothstep(-0.04, 0.44, e_gate)
    bevel_var = smoothstep(0.24, 0.86, 0.5 + 0.5 * value_noise_3d(x * 0.34, y * 0.34, z * 0.38, sd=seed + 65))
    disp_edge = -(
        (0.05 + 0.13 * bevel_var) * wear_var
        + 0.52 * chip_bite * wear_var
    ) * edge_mask * trim_scale * arris_gain

    crumble_m = np.zeros(n_v, dtype=np.float64)
    if cfg.get("crumble_boxes"):
        crumble_m = np.maximum(crumble_m, box_mask_3d(co, cfg["crumble_boxes"], feather=2.4))
    if cfg.get("crumble_segments_xz"):
        d_xz = dist_to_segments_2d(x, z, cfg["crumble_segments_xz"])
        crumble_m = np.maximum(crumble_m, 1.0 - smoothstep(1.2, 8.8, d_xz))
    if cfg.get("crumble_segments_xy"):
        d_xy = dist_to_segments_2d(x, y, cfg["crumble_segments_xy"])
        crumble_m = np.maximum(crumble_m, 1.0 - smoothstep(1.2, 8.0, d_xy))

    disp_crumble = np.zeros(n_v, dtype=np.float64)
    if np.any(crumble_m > 0.01):
        rim_orient = 0.70 + 0.45 * np.clip(vn[:, 2], 0.0, 1.0) + 0.32 * np.abs(vn[:, 0])
        c_eff = crumble_m * np.minimum(1.28, rim_orient) * crumble_gain

        cf1, cf2, cid = worley_3d_f1_f2(x * 0.15, y * 0.15, z * 0.18, sd=seed + 71)
        crk_fissure = 1.0 - smoothstep(0.0, 0.17, cf2 - cf1)
        crk_slab = (cid - 0.50) * smoothstep(0.04, 0.15, cf2 - cf1)

        cf1b, cf2b, cidb = worley_3d_f1_f2(x * 0.32, y * 0.32, z * 0.36, sd=seed + 75)
        crk_sub = (cidb - 0.50) * smoothstep(0.04, 0.16, cf2b - cf1b)
        crumble_edge_chew = -0.44 * edge_mask * (0.45 + 0.55 * (1.0 - smoothstep(0.0, 0.40, cf1b)))
        disp_crumble = c_eff * (0.92 * crk_slab - 0.62 * crk_fissure + 0.24 * crk_sub + crumble_edge_chew)

    intact_w = 1.0 - 0.82 * crumble_m
    disp_face = (
        intact_w * side_wall_mask * (board_step + mortar_fin + timber_grain)
        + intact_w * tie_cones
        + (0.90 * side_wall_mask + 0.58 * top_face_mask) * (agg_med + agg_fine + bugholes + stress_crack + spall_patch)
    ) * mortar_keep * trim_scale

    raw_disp = keep_m * (disp_face + disp_edge + disp_crumble) * intensity
    out_safe = smoothstep(-0.10, 0.14, vn[:, 2])
    in_safe = smoothstep(-0.42, -0.08, vn[:, 2])
    disp_safe = np.where(raw_disp >= 0.0, raw_disp * out_safe, raw_disp * in_safe)

    e_u, e_v = edges[:, 0], edges[:, 1]
    dz_e = co[e_v, 2] - co[e_u, 2]
    lo_e = np.where(dz_e >= 0.0, e_u, e_v)
    hi_e = np.where(dz_e >= 0.0, e_v, e_u)
    adz = np.abs(dz_e)
    valid_e = adz > 0.015
    lo_v, hi_v = lo_e[valid_e], hi_e[valid_e]
    max_step = 0.58 * adz[valid_e]
    for _ in range(10):
        np.minimum.at(disp_safe, hi_v, disp_safe[lo_v] + max_step)

    co += vn * np.clip(disp_safe, -1.50, 0.95)[:, None]
    if np.any(crumble_m > 0.10):
        co = taubin_smooth(co, keep_m * crumble_m * 0.72, iters=2, lam=0.40, mu=-0.36)

    if np.any(crumble_m > 0.18):
        _, _, cid_z = worley_3d_f1_f2(x * 0.27, y * 0.27, z * 0.27, sd=seed + 89)
        top_rim = crumble_m * smoothstep(0.35, 0.80, vn[:, 2]) * keep_m
        co[:, 2] -= (0.20 + 0.72 * cid_z) * 0.80 * top_rim * crumble_gain

elif mode == "cast_armor_steel":
    sharp_edge_guard = 1.0 - smoothstep(0.020, 0.072, np.abs(curv))
    torch_edge = 0.09 * value_noise_3d(x * 0.85, y * 0.85, z * 0.85, sd=seed + 11) * edge_mask
    mill_med = 0.14 * value_noise_3d(x * 0.95, y * 0.95, z * 0.95, sd=seed + 19)
    mill_fine = 0.10 * value_noise_3d(x * 2.05, y * 2.05, z * 2.05, sd=seed + 29)
    f1_p, _, p_id = worley_3d_f1_f2(x * 0.78, y * 0.78, z * 0.78, sd=seed + 31)
    cast_pits = -0.18 * (1.0 - smoothstep(0.06, 0.26, f1_p)) * smoothstep(0.35, 0.82, p_id)
    plate_roll = 0.07 * value_noise_3d(x * 0.20, y * 0.20, z * 0.20, sd=seed + 37)

    raw_disp = keep_m * (sharp_edge_guard * (mill_med + mill_fine + cast_pits + plate_roll) + torch_edge) * intensity
    out_safe = smoothstep(-0.12, 0.14, vn[:, 2])
    in_safe = smoothstep(-0.42, -0.08, vn[:, 2])
    disp_safe = np.where(raw_disp >= 0.0, raw_disp * out_safe, raw_disp * in_safe)
    co += vn * np.clip(disp_safe, -0.55, 0.35)[:, None]

for _ in range(int(cfg.get("overhang_relax_iters", 12))):
    _, fn = compute_vn_fn(co)
    tz = (co[tris[:, 0], 2] + co[tris[:, 1], 2] + co[tris[:, 2], 2]) / 3.0
    bad = (fn[:, 2] < -0.655) & (tz > 0.35)
    if not np.any(bad):
        break
    bv = np.zeros(n_v, dtype=bool)
    bv[tris[bad].ravel()] = True
    bv &= (~is_bed) & (prot < 0.5)
    if not np.any(bv):
        break
    lap_r = compute_laplacian(co)
    co[bv] += 0.52 * lap_r[bv]
    co[bv, 2] += 0.045

mesh.vertices.foreach_set("co", co.ravel())
mesh.update()

target_tris = int(cfg.get("target_tris", 220000))
if target_tris > 0 and len(obj.data.polygons) > target_tris:
    ratio = max(0.05, min(0.99, float(target_tris) / float(len(obj.data.polygons))))
    mod_dec = obj.modifiers.new("DecimateQEM", type="DECIMATE")
    mod_dec.decimate_type = "COLLAPSE"
    mod_dec.ratio = ratio
    mod_dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod_dec.name)

mesh2 = obj.data
n_v2, n_f2, n_e2 = len(mesh2.vertices), len(mesh2.polygons), len(mesh2.edges)
co2 = np.empty(n_v2 * 3, dtype=np.float64)
mesh2.vertices.foreach_get("co", co2)
co2 = co2.reshape((n_v2, 3))
ed2 = np.empty(n_e2 * 2, dtype=np.int32)
mesh2.edges.foreach_get("vertices", ed2)
ed2 = ed2.reshape((n_e2, 2))
tr2 = np.empty(n_f2 * 3, dtype=np.int32)
mesh2.polygons.foreach_get("vertices", tr2)
tr2 = tr2.reshape((n_f2, 3))
bed2 = (co2[:, 2] <= -1.25) if has_bed_skirt else (co2[:, 2] <= 0.18)
for _ in range(8):
    v0, v1, v2 = co2[tr2[:, 0]], co2[tr2[:, 1]], co2[tr2[:, 2]]
    fn_r = np.cross(v1 - v0, v2 - v0)
    fn2 = fn_r / np.maximum(1e-12, np.linalg.norm(fn_r, axis=1, keepdims=True))
    tz2 = (v0[:, 2] + v1[:, 2] + v2[:, 2]) / 3.0
    bad2 = (fn2[:, 2] < -0.642) & (tz2 > 0.40)
    if not np.any(bad2):
        break
    bv2 = np.zeros(n_v2, dtype=bool)
    bv2[tr2[bad2].ravel()] = True
    bv2 &= (~bed2)
    ns = np.zeros_like(co2)
    nc = np.zeros(n_v2, dtype=np.float64)
    np.add.at(ns, ed2[:, 0], co2[ed2[:, 1]])
    np.add.at(ns, ed2[:, 1], co2[ed2[:, 0]])
    np.add.at(nc, ed2[:, 0], 1.0)
    np.add.at(nc, ed2[:, 1], 1.0)
    lap2 = ns / np.maximum(1.0, nc)[:, None] - co2
    co2[bv2] += 0.50 * lap2[bv2]
    co2[bv2, 2] += 0.04
mesh2.vertices.foreach_set("co", co2.ravel())
mesh2.update()

for p in obj.data.polygons:
    p.use_smooth = False

bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
dt = round(time.perf_counter() - t0, 2)
stats = {
    "mode": mode,
    "voxel_size": voxel_size,
    "vdb_tris": n_f,
    "out_tris": len(obj.data.polygons),
    "elapsed_s": dt,
}
open(cfg["stats_json"], "w", encoding="utf-8").write(json.dumps(stats, indent=2))
print(f"[FortificationVDB {mode}] vdb={n_f:,} -> out={len(obj.data.polygons):,} tris in {dt}s")
'''


def _run_ib_vdb(m: mf.Manifold, cfg_payload: Dict[str, Any], *, ground_z0: bool = True) -> Tuple[mf.Manifold, Dict[str, Any]]:
    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix=f"fort_vdb_{cfg_payload['mode']}_") as td:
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
        sc_p.write_text(_BLENDER_IB_VDB_WORKER, encoding="utf-8")
        payload = dict(cfg_payload)
        payload.update({
            "in_stl": str(in_stl),
            "out_stl": str(out_stl),
            "stats_json": str(st_p),
            "has_bed_skirt": bool(skirt_added),
        })
        cf_p.write_text(json.dumps(payload), encoding="utf-8")

        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True, text=True, timeout=360,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"Fortification VDB worker failed:\n{cp.stderr[-1500:]}\n{cp.stdout[-800:]}")

        tm = trimesh.load(str(out_stl), force="mesh", process=True)
        if not tm.is_watertight:
            trimesh.repair.fill_holes(tm)
            trimesh.repair.fix_normals(tm)
        tm.merge_vertices(digits_vertex=5)
        out_m = mf.Manifold(mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        ))
        if out_m.status() != mf.Error.NoError or out_m.is_empty():
            raise RuntimeError(f"Fortification VDB output failed Manifold check: {out_m.status()}")
        if ground_z0:
            out_m = clamp_z0_flat(slice_above_z(out_m, 0.0))
        stats = json.loads(st_p.read_text(encoding="utf-8")) if st_p.exists() else {}
        return out_m, stats


def sculpt_ib_concrete_and_fracture(
    m: mf.Manifold,
    cfg: Optional[IBConcreteVDBConfig] = None,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """Run concrete/masonry hull + fracture chunks + rubble through high-res world-space OpenVDB."""
    c = cfg or IBConcreteVDBConfig()
    payload = {
        "mode": "concrete_and_fracture",
        "style": c.style,
        "voxel_size": float(c.voxel_size),
        "target_tris": int(c.target_tris),
        "intensity": float(c.intensity),
        "board_pitch_mm": float(c.board_pitch_mm),
        "arris_chip_gain": float(c.arris_chip_gain),
        "crumble_gain": float(c.crumble_gain),
        "tie_hole_xs": [float(v) for v in c.tie_hole_xs],
        "tie_hole_zs": [float(v) for v in c.tie_hole_zs],
        "crumble_boxes": [list(b) for b in c.crumble_boxes],
        "crumble_segments_xz": [list(s) for s in c.crumble_segments_xz],
        "crumble_segments_xy": [list(s) for s in c.crumble_segments_xy],
        "protect_boxes": [list(b) for b in c.protect_boxes],
        "protect_z_bands": [list(b) for b in c.protect_z_bands],
        "trim_boxes": [list(b) for b in c.trim_boxes],
        "overhang_relax_iters": int(c.overhang_relax_iters),
        "seed": int(c.seed),
    }
    return _run_ib_vdb(m, payload, ground_z0=c.ground_z0)


def sculpt_ib_cast_armor_steel(
    m: mf.Manifold,
    cfg: Optional[IBArmorSteelVDBConfig] = None,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """Subtle rolled/cast steel micro-pitting OpenVDB pass (keep intensity <= 0.30)."""
    c = cfg or IBArmorSteelVDBConfig()
    payload = {
        "mode": "cast_armor_steel",
        "voxel_size": float(c.voxel_size),
        "target_tris": int(c.target_tris),
        "intensity": float(c.intensity),
        "protect_boxes": [list(b) for b in c.protect_boxes],
        "protect_z_bands": [list(b) for b in c.protect_z_bands],
        "overhang_relax_iters": int(c.overhang_relax_iters),
        "seed": int(c.seed),
    }
    return _run_ib_vdb(m, payload, ground_z0=c.ground_z0)


# ==============================================================================
# STREAM 1C: FoldForge Shattered Masonry, Skylines, Floor Cliffs & Quarry Rubble
# ==============================================================================
def build_cleaved_rock_chunk(
    rx: float,
    ry: float,
    rz: float,
    *,
    seed: int = 101,
    n_sides: int = 7,
) -> mf.Manifold:
    """Single grounded (`Z = 0`) angular cleaved rock / broken stone block (`<= 38 deg` slopes)."""
    rng = np.random.default_rng(seed)
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + rng.uniform(-0.22, 0.22, size=n_sides)
    rad_scale = rng.uniform(0.68, 1.18, size=n_sides)

    sx_top = float(rng.uniform(-0.22, 0.22)) * rx
    sy_top = float(rng.uniform(-0.22, 0.22)) * ry
    z_mid = rz * float(rng.uniform(0.45, 0.62))

    r0, r1, r2 = [], [], []
    for k in range(n_sides):
        ca, sa = math.cos(float(ang[k])), math.sin(float(ang[k]))
        rs = float(rad_scale[k])
        r0.append((rx * rs * ca, ry * rs * sa, 0.0))
        rs_m = rs * float(rng.uniform(0.76, 0.96))
        r1.append((rx * rs_m * ca + 0.35 * sx_top, ry * rs_m * sa + 0.35 * sy_top, z_mid))
        rs_t = rs * float(rng.uniform(0.32, 0.56))
        zt = rz * (0.82 + 0.22 * (ca * math.cos(seed) + sa * math.sin(seed)))
        r2.append((rx * rs_t * ca + sx_top, ry * rs_t * sa + sy_top, max(z_mid + 0.8, zt)))

    return loft_rings_manifold([
        np.asarray(r0, dtype=np.float64),
        np.asarray(r1, dtype=np.float64),
        np.asarray(r2, dtype=np.float64),
    ], cap_start=True, cap_end=True)


def build_cleaved_rubble_mound(
    cx: float,
    cy: float,
    span_x: float,
    span_y: float,
    max_h: float,
    *,
    n_large: int = 8,
    n_med: int = 12,
    n_small: int = 14,
    y_min_clip: Optional[float] = 0.2,
    seed: int = 303,
) -> mf.Manifold:
    """Dense naturalistic 3-tier grounded mound of angular cleaved concrete & quarry stones."""
    rng = np.random.default_rng(seed)
    chunks: List[mf.Manifold] = []
    ymin_floor = float(y_min_clip) if y_min_clip is not None else -1e6
    xy_scale = min(1.0, max(0.35, min(span_x, span_y) / 10.0))

    for i in range(n_large):
        t = (i + 0.5) / max(1, n_large) - 0.5
        px = cx + t * span_x * 0.88 + float(rng.uniform(-2.2, 2.2)) * xy_scale
        py = max(ymin_floor + 2.6 * xy_scale, cy + float(rng.uniform(-span_y * 0.32, span_y * 0.42)))
        rx = float(rng.uniform(3.8, 6.4)) * xy_scale
        ry = float(rng.uniform(3.2, 5.2)) * xy_scale
        falloff = max(0.38, 1.0 - 1.35 * (t ** 2))
        rz = max(1.2, max_h * falloff * float(rng.uniform(0.55, 1.02)))
        c = build_cleaved_rock_chunk(rx, ry, rz, seed=seed + i * 17, n_sides=int(rng.integers(6, 9)))
        chunks.append(c.rotate([0.0, 0.0, float(rng.uniform(0.0, 360.0))]).translate([px, py, 0.0]))

    med_lo = min(2.4, max(0.9, max_h * 0.34))
    med_hi = max(med_lo + 0.4, max_h * 0.58)
    for i in range(n_med):
        ang = float(rng.uniform(-math.pi * 0.92, math.pi * 0.12))
        rr = float(rng.uniform(0.28, 0.95))
        px = cx + rr * (span_x * 0.55) * math.cos(ang)
        py = max(ymin_floor + 1.6 * xy_scale, cy + rr * (span_y * 0.55) * math.sin(ang))
        rx = float(rng.uniform(2.2, 4.2)) * xy_scale
        ry = float(rng.uniform(1.8, 3.5)) * xy_scale
        rz = float(rng.uniform(med_lo, med_hi))
        c = build_cleaved_rock_chunk(rx, ry, rz, seed=seed + 200 + i * 19, n_sides=int(rng.integers(5, 8)))
        chunks.append(c.rotate([0.0, 0.0, float(rng.uniform(0.0, 360.0))]).translate([px, py, 0.0]))

    sm_lo = min(1.2, max(0.6, max_h * 0.22))
    sm_hi = max(sm_lo + 0.3, min(2.8, max_h * 0.45))
    for i in range(n_small):
        px = cx + float(rng.uniform(-span_x * 0.62, span_x * 0.62))
        py = max(ymin_floor + 0.9 * xy_scale, cy + float(rng.uniform(-span_y * 0.45, span_y * 0.35)))
        rx = float(rng.uniform(1.2, 2.4)) * xy_scale
        ry = float(rng.uniform(1.1, 2.1)) * xy_scale
        rz = float(rng.uniform(sm_lo, sm_hi))
        c = build_cleaved_rock_chunk(rx, ry, rz, seed=seed + 500 + i * 23, n_sides=6)
        chunks.append(c.rotate([0.0, 0.0, float(rng.uniform(0.0, 360.0))]).translate([px, py, 0.0]))

    mound = slice_above_z(batch_union(chunks), 0.0)
    if y_min_clip is not None:
        bb = mound.bounding_box()
        mound = mound ^ box_xyz(float(bb[0]) - 2.0, float(bb[3]) + 2.0, y_min_clip, float(bb[4]) + 2.0, -1.0, float(bb[5]) + 2.0)
    return clamp_z0_flat(mound)


def build_shattered_ruin_skyline_blocks(
    broken_top_lr: Sequence[Tuple[float, float]],
    *,
    y_front: float = 0.0,
    y_back: float = 13.5,
    skip_x_ranges: Sequence[Tuple[float, float]] = (),
    seed: int = 942,
) -> Tuple[mf.Manifold, List[Tuple[float, float, float, float]]]:
    """
    FoldForge-grade multi-depth sheared masonry blocks & protruding interior rubble core chunks
    along any shattered ruin skyline polyline `broken_top_lr` (`<= 38 deg`, ready for OpenVDB crumble!).
    Returns `(sheared_blocks_manifold, crumble_segments_xz)`.
    """
    rng = np.random.default_rng(seed)
    blocks: List[mf.Manifold] = []
    segs: List[Tuple[float, float, float, float]] = []
    y_lo, y_hi = min(y_front, y_back), max(y_front, y_back)
    thick = max(2.4, y_hi - y_lo)

    for i in range(len(broken_top_lr) - 1):
        xa, za = float(broken_top_lr[i][0]), float(broken_top_lr[i][1])
        xb, zb = float(broken_top_lr[i + 1][0]), float(broken_top_lr[i + 1][1])
        seg_dx = abs(xb - xa)
        if seg_dx < 1.2:
            continue
        xm_c = 0.5 * (xa + xb)
        if any(r0 <= xm_c <= r1 for r0, r1 in skip_x_ranges):
            continue
        segs.append((xa, za, xb, zb))
        # Subdivide long broken spans into individual stepped fractured stone courses (~8-12 mm blocks)
        n_sub = max(1, int(round(seg_dx / 9.5)))
        for s_k in range(n_sub):
            t0, t1 = s_k / float(n_sub), (s_k + 1) / float(n_sub)
            sx0, sz0 = xa + t0 * (xb - xa), za + t0 * (zb - za)
            sx1, sz1 = xa + t1 * (xb - xa), za + t1 * (zb - za)
            # 2 staggered depth layers (outer dressed stone face + stepped inner rubble core!)
            for layer_i in range(2):
                if layer_i == 0:
                    ya = y_lo + float(rng.uniform(-0.25, 0.65))
                    yb = min(y_hi, ya + thick * float(rng.uniform(0.42, 0.62)))
                else:
                    ya = y_lo + thick * float(rng.uniform(0.35, 0.58))
                    yb = min(y_hi + 0.25, ya + thick * float(rng.uniform(0.40, 0.62)))
                if yb - ya < 1.8:
                    continue
                z_step = float(rng.uniform(-1.2, 2.4))
                xm = 0.5 * (sx0 + sx1) + float(rng.uniform(-0.22, 0.22)) * (sx1 - sx0)
                z_mid = 0.5 * (sz0 + sz1) + z_step + float(rng.uniform(-0.6, 1.4))
                z_base = min(sz0, sz1) - float(rng.uniform(3.2, 5.4))
                # Slanted stepped fracture block anchored deep into wall top (0% overhang!)
                poly_s = ensure_ccw([
                    (min(sx0, sx1) - 0.35, z_base),
                    (max(sx0, sx1) + 0.35, z_base),
                    (max(sx0, sx1) + 0.15, (sz1 if sx1 >= sx0 else sz0) + z_step * 0.6),
                    (xm, z_mid),
                    (min(sx0, sx1) - 0.15, (sz0 if sx1 >= sx0 else sz1) + z_step * 0.6),
                ])
                try:
                    blocks.append(extrude_xz_profile(poly_s, ya, yb))
                except Exception:
                    pass
    return (batch_union(blocks) if blocks else mf.Manifold()), segs


def build_broken_floor_cliff_and_joists(
    front_pts_xy: Sequence[Tuple[float, float]],
    *,
    deck_t: float = 6.80,
    inward_sign: Tuple[float, float] = (-1.0, -1.0),
    n_joists: int = 4,
    with_edge_rebar: bool = True,
    seed: int = 5611,
) -> Tuple[mf.Manifold, mf.Manifold, List[Tuple[float, float, float, float]]]:
    """
    FoldForge-grade multi-tiered broken stone cliff edge + protruding broken structural I-beam /
    floor joists along an exposed ruined balcony collapse edge (`<= 36 deg` overhangs, dead-flat
    top strictly `<= deck_t` so miniature bases stand dead-flat!).

    Returns `(cliff_rubble_for_vdb, crisp_broken_joists_post_vdb, crumble_segments_xy)`.
    """
    rng = np.random.default_rng(seed)
    chunks: List[mf.Manifold] = []
    segs_xy: List[Tuple[float, float, float, float]] = []
    out_hint = np.asarray([-inward_sign[0], -inward_sign[1]], dtype=np.float64)

    seg_records: List[Tuple[float, float, float, float, float, float, float]] = []
    for i in range(len(front_pts_xy) - 1):
        xa, ya = float(front_pts_xy[i][0]), float(front_pts_xy[i][1])
        xb, yb = float(front_pts_xy[i + 1][0]), float(front_pts_xy[i + 1][1])
        seg_len = math.hypot(xb - xa, yb - ya)
        if seg_len < 1.2:
            continue
        segs_xy.append((xa, ya, xb, yb))
        tx, ty = (xb - xa) / seg_len, (yb - ya) / seg_len
        nx, ny = ty, -tx
        if (nx * out_hint[0] + ny * out_hint[1]) < 0.0:
            nx, ny = -nx, -ny
        seg_records.append((xa, ya, xb, yb, nx, ny, seg_len))

        n_sub = max(1, int(round(seg_len / 6.2)))
        for k in range(n_sub):
            t0, t1 = k / float(n_sub), (k + 1) / float(n_sub)
            p0x, p0y = xa + t0 * (xb - xa), ya + t0 * (yb - ya)
            p1x, p1y = xa + t1 * (xb - xa), ya + t1 * (yb - ya)
            pmx = 0.5 * (p0x + p1x) + float(rng.uniform(-0.32, 0.32)) * tx
            pmy = 0.5 * (p0y + p1y) + float(rng.uniform(-0.32, 0.32)) * ty

            for tier_idx in range(2):
                z_bot = 0.0 if tier_idx == 0 else float(rng.uniform(1.6, 2.8))
                z_mid = float(rng.uniform(3.2, 4.8)) if tier_idx == 0 else float(rng.uniform(4.8, 5.9))
                z_hi = min(deck_t - 0.05, z_mid + float(rng.uniform(0.8, 1.8)))
                if z_hi - z_bot < 1.5:
                    continue
                # Strict <= 35 deg upward overhang rule (`p_out - p_bot <= 0.52 * dz`) -> 0% red heatmap!
                max_p = min(2.0 if tier_idx == 1 else 1.35, 0.52 * max(0.8, z_mid - z_bot))
                p_out = float(rng.uniform(0.40 * max_p, max_p))
                p_bot = max(-1.3, p_out - 0.50 * (z_mid - z_bot))
                p_top = max(0.0, p_out - float(rng.uniform(0.15, 0.65)))
                back_d = float(rng.uniform(3.2, 5.2))

                def _ring(pm: float, sh: float, zv: float) -> np.ndarray:
                    ax, ay = p0x + sh * tx, p0y + sh * ty
                    bx, by = p1x - sh * tx, p1y - sh * ty
                    mx, my = pmx + pm * nx, pmy + pm * ny
                    aox, aoy = ax + pm * 0.72 * nx, ay + pm * 0.72 * ny
                    box_, boy = bx + pm * 0.72 * nx, by + pm * 0.72 * ny
                    bix, biy = bx - back_d * nx, by - back_d * ny
                    aix, aiy = ax - back_d * nx, ay - back_d * ny
                    poly2 = ensure_ccw([(aix, aiy), (bix, biy), (box_, boy), (mx, my), (aox, aoy)])
                    return np.asarray([(px, py, zv) for px, py in poly2], dtype=np.float64)

                try:
                    chunks.append(loft_rings_manifold([
                        _ring(p_bot, 0.30, z_bot),
                        _ring(p_out, 0.12, z_mid),
                        _ring(p_top, 0.38, z_hi),
                    ], cap_start=True, cap_end=True))
                except Exception:
                    pass

    # Precompute joist anchor points along broken polyline so cliff rubble leaves clean spalled exit pockets (ZERO rock-beam mash!)
    joist_anchors: List[Tuple[float, float, float, float, float]] = []
    if seg_records and n_joists > 0:
        total_l = sum(r[6] for r in seg_records)
        for ji in range(n_joists):
            target_s = total_l * ((ji + 0.5) / float(n_joists))
            acc = 0.0
            for xa, ya, xb, yb, nx, ny, sl in seg_records:
                if acc + sl >= target_s or sl == seg_records[-1][6]:
                    frac = max(0.14, min(0.86, (target_s - acc) / max(1e-6, sl)))
                    jx = xa + frac * (xb - xa)
                    jy = ya + frac * (yb - ya)
                    ang_deg = math.degrees(math.atan2(ny, nx))
                    joist_anchors.append((jx, jy, nx, ny, ang_deg))
                    break
                acc += sl

    # Carve clean spalled concrete exit pockets around every I-beam root so cliff rock NEVER mashes into top flanges!
    pocket_cuts: List[mf.Manifold] = []
    for jx, jy, nx, ny, ang_deg in joist_anchors:
        # Pocket stays strictly below `deck_t - 1.35` so the overhanging broken flagstone slab cleanly caps the steel beam!
        p_box = box_xyz(-2.2, 6.0, -3.3, 3.3, -0.5, max(1.0, deck_t - 1.55))
        pocket_cuts.append(p_box.rotate([0.0, 0.0, ang_deg]).translate([jx, jy, 0.0]))

    # Protruding ragged blast-sheared steel I-beam floor-joist ends + web rivets + upward-kinked rebar (`<= 42 deg` -> 0% red!)
    joists: List[mf.Manifold] = []
    for ji, (jx, jy, nx, ny, ang_deg) in enumerate(joist_anchors):
        # True structural steel I-beam seated cleanly beneath the broken slab overhang (`j_h = deck_t - 1.65`)
        protr = float(rng.uniform(5.8, 8.8))
        j_h = min(5.05, deck_t - 1.65)
        fl_hw = 2.02   # 4.04 mm wide structural flange -> crisp dark recessed I-channel!
        web_hw = 0.54  # 1.08 mm crisp center steel web
        fl_t = 0.68    # Realistic thin structural steel flange thickness
        # Support-free underside keel rises cleanly at <= 35 deg from (0, 0) -> (protr, z_tip_bot)
        z_tip_bot = min(j_h * 0.44, protr * 0.52)
        # Dramatic staggered ragged torn-steel shear (oblique XZ + XY cut — NEVER a dead-flat vertical CAD plane!)
        p_top = protr - float(rng.uniform(1.2, 2.5))
        p_bot = protr - float(rng.uniform(0.1, 0.9))
        p_mid = protr + float(rng.uniform(-0.2, 0.7))
        xz_web = ensure_ccw([
            (-5.8, 0.0), (0.0, 0.0), (p_bot, z_tip_bot),
            (p_mid, z_tip_bot + 0.44 * (j_h - z_tip_bot)),
            (p_top + 0.75, j_h - 1.05), (p_top - 0.35, j_h), (-5.8, j_h),
        ])
        web = extrude_xz_profile(xz_web, -web_hw, web_hw)

        # Top flange with strict <= 42 deg underside flare into web (`dz = 1.65 mm` over `1.48 mm` horizontal -> 0% red!)
        # Plus dramatic asymmetric diagonal shear across XY so beam ends look torn, NEVER saw-cut!
        shear_l = float(rng.uniform(-1.5, 1.8))
        shear_r = -shear_l * float(rng.uniform(0.65, 1.15))
        r_t0 = np.asarray([
            (-5.8, -web_hw, j_h - fl_t - 1.65), (p_top - 0.5, -web_hw, j_h - fl_t - 1.65),
            (p_top - 0.5, web_hw, j_h - fl_t - 1.65), (-5.8, web_hw, j_h - fl_t - 1.65),
        ], dtype=np.float64)
        r_t1 = np.asarray([
            (-5.8, -fl_hw, j_h - fl_t), (p_top + shear_l, -fl_hw, j_h - fl_t),
            (p_top + shear_r, fl_hw, j_h - fl_t), (-5.8, fl_hw, j_h - fl_t),
        ], dtype=np.float64)
        r_t2 = np.asarray([
            (-5.8, -fl_hw * 0.94, j_h), (p_top + shear_l - 0.55, -fl_hw * 0.94, j_h),
            (p_top + shear_r - 0.55, fl_hw * 0.94, j_h), (-5.8, fl_hw * 0.94, j_h),
        ], dtype=np.float64)
        fl_top = loft_rings_manifold([r_t0, r_t1, r_t2], cap_start=True, cap_end=True)

        # Bottom flange with strict <= 40 deg trapezoidal support-free underside keel -> 0% red on C4 heatmap!
        dz_b_chamf = (fl_hw * 0.90 - web_hw) * 1.25  # ~1.60 mm rise over 1.28 mm out -> 38.7 deg!
        b0 = np.asarray([
            (-5.8, -web_hw, 0.0), (p_bot * 0.94, -web_hw, z_tip_bot * 0.94),
            (p_bot * 0.94, web_hw, z_tip_bot * 0.94), (-5.8, web_hw, 0.0),
        ], dtype=np.float64)
        b1 = np.asarray([
            (-5.8, -fl_hw * 0.90, dz_b_chamf), (p_bot * 0.88 + shear_r * 0.55, -fl_hw * 0.90, z_tip_bot * 0.88 + dz_b_chamf),
            (p_bot * 0.88 + shear_l * 0.55, fl_hw * 0.90, z_tip_bot * 0.88 + dz_b_chamf), (-5.8, fl_hw * 0.90, dz_b_chamf),
        ], dtype=np.float64)
        b2 = np.asarray([
            (-5.8, -fl_hw * 0.86, dz_b_chamf + 0.52), (p_bot * 0.82 + shear_r * 0.55, -fl_hw * 0.86, z_tip_bot * 0.82 + dz_b_chamf + 0.52),
            (p_bot * 0.82 + shear_l * 0.55, fl_hw * 0.86, z_tip_bot * 0.82 + dz_b_chamf + 0.52), (-5.8, fl_hw * 0.86, dz_b_chamf + 0.52),
        ], dtype=np.float64)
        fl_bot = loft_rings_manifold([b0, b1, b2], cap_start=True, cap_end=True)

        # Crisp bolted steel splice gusset rivets on BOTH sides of exposed web channel!
        j_parts: List[mf.Manifold] = [web, fl_top, fl_bot]
        for rx_b in (protr * 0.25, protr * 0.52):
            rz_b = min(j_h - 1.55, max(1.85, z_tip_bot * (rx_b / max(1.0, protr)) + 1.65))
            for sy_r in (-1.0, 1.0):
                j_parts.append(
                    mf.Manifold.sphere(0.45, 16).translate([rx_b, sy_r * (web_hw + 0.22), rz_b])
                )
        # Upward-climbing (`>= 45 deg` -> 0% red!) blast-kinked ribbed steel rebar beside alternating joists!
        if with_edge_rebar and (ji % 2 == 0):
            rebar_side = 1.0 if (ji % 4 == 0) else -1.0
            ry0 = rebar_side * (fl_hw + 1.75)
            r_mid = protr * 0.36
            r_tip = protr * 0.72
            r_z0 = 0.65
            r_zm = min(deck_t - 2.2, r_z0 + 1.05 * r_mid)
            r_z1 = min(deck_t - 0.85, r_zm + 1.05 * math.hypot(r_tip - r_mid, 1.65))
            j_parts.append(build_ribbed_bent_rebar(
                [(-3.2, ry0, r_z0),
                 (r_mid, ry0 + rebar_side * 0.35, r_zm),
                 (r_tip, ry0 + rebar_side * 2.00, r_z1)],
                radius=0.72, rib_pitch=1.9, rib_proud=0.22, segs=20,
            ))
        jb = batch_union(j_parts).rotate([0.0, 0.0, ang_deg]).translate([jx, jy, 0.0])
        joists.append(jb)

    cliff_m = batch_union(chunks) if chunks else mf.Manifold()
    if (not cliff_m.is_empty()) and pocket_cuts:
        cliff_m = batch_diff(cliff_m, pocket_cuts)
    return (
        cliff_m,
        (batch_union(joists) if joists else mf.Manifold()),
        segs_xy,
    )


def build_shattered_breach_strata(
    cx: float,
    y_front_fn: Callable[[float], float],
    z_bot: float,
    z_top: float,
    half_w: float,
    depth_y: float,
    *,
    seed: int = 415,
) -> Tuple[mf.Manifold, mf.Manifold, List[Tuple[float, float, float, float]]]:
    """FoldForge-grade multi-tiered stepped artillery breach cutter + broken masonry core blocks + crumble segments."""
    rng = np.random.default_rng(seed)
    n_levels = 7
    zs = np.linspace(z_bot, z_top, n_levels)
    left_pts: List[Tuple[float, float]] = []
    right_pts: List[Tuple[float, float]] = []
    for i, zv in enumerate(zs):
        t = i / float(n_levels - 1)
        if t < 0.25:
            w_env = half_w * (0.48 + 1.45 * t)
        elif t < 0.72:
            w_env = half_w * (0.84 + 0.26 * math.sin((t - 0.25) / 0.47 * math.pi))
        else:
            w_env = half_w * (0.96 - 0.12 * (t - 0.72) / 0.28)
        jl = float(rng.uniform(-2.6, 2.2))
        jr = float(rng.uniform(-2.2, 2.6))
        left_pts.append((cx - max(5.0, w_env + jl), float(zv)))
        right_pts.append((cx + max(5.0, w_env + jr), float(zv)))

    y_outer = y_front_fn(0.5 * (z_bot + z_top)) - 8.0
    cut_slices: List[mf.Manifold] = []
    for s_idx, (y_off, w_scale, z_drop) in enumerate([(0.0, 1.08, 0.0), (6.5, 0.86, 1.6), (depth_y, 0.62, 3.2)]):
        poly_xz: List[Tuple[float, float]] = []
        for x_l, z_l in left_pts:
            poly_xz.append((cx + (x_l - cx) * w_scale, max(z_bot + z_drop, z_l + 0.25 * z_drop)))
        poly_xz.append((cx - half_w * 0.48 * w_scale, z_top + 6.0))
        poly_xz.append((cx + half_w * 0.42 * w_scale, z_top + 6.0))
        for x_r, z_r in reversed(right_pts):
            poly_xz.append((cx + (x_r - cx) * w_scale, max(z_bot + z_drop, z_r + 0.25 * z_drop)))
        ya = y_outer + (0.0 if s_idx == 0 else (5.8 if s_idx == 1 else 10.5))
        yb = y_outer + (7.5 if s_idx == 0 else (12.2 if s_idx == 1 else depth_y + 4.0))
        cut_slices.append(extrude_xz_profile(ensure_ccw(poly_xz), ya, yb))

    breach_cutter = batch_union(cut_slices)
    core_blocks: List[mf.Manifold] = []
    segs_xz: List[Tuple[float, float, float, float]] = []

    def _add_cheek_blocks(pts: Sequence[Tuple[float, float]], side_sgn: float) -> None:
        for i in range(len(pts) - 1):
            xa, za = pts[i]
            xb, zb = pts[i + 1]
            segs_xz.append((xa, za, xb, zb))
            xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb)
            yf = y_front_fn(zm)
            for tier in range(2):
                bw = float(rng.uniform(3.4, 5.8))
                bd = float(rng.uniform(3.8, 6.5))
                bh = float(rng.uniform(3.0, 5.0))
                x_in = xm - side_sgn * float(rng.uniform(1.0, 2.8))
                x_out = xm + side_sgn * bw
                y0_b = yf + (1.2 if tier == 0 else 5.2) + float(rng.uniform(-0.8, 1.0))
                y1_b = y0_b + bd
                z0_b = max(4.0, zm - bh * 0.55)
                z1_b = zm + bh * 0.45
                x_in_lo = x_in + side_sgn * min(2.2, bh * 0.65)
                poly_b = ensure_ccw([
                    (min(x_in_lo, x_out), z0_b), (max(x_in_lo, x_out), z0_b),
                    (max(x_in, x_out), z1_b), (min(x_in, x_out), z1_b),
                ])
                try:
                    core_blocks.append(extrude_xz_profile(poly_b, y0_b, y1_b))
                except Exception:
                    pass

    _add_cheek_blocks(left_pts, side_sgn=-1.0)
    _add_cheek_blocks(right_pts, side_sgn=+1.0)
    segs_xz.append((left_pts[0][0], left_pts[0][1], right_pts[0][0], right_pts[0][1]))

    for _ in range(5):
        bx = cx + float(rng.uniform(-half_w * 0.68, half_w * 0.68))
        bz = float(rng.uniform(z_bot + 2.0, z_top - 6.0))
        yf = y_front_fn(bz)
        bw = float(rng.uniform(5.2, 9.2))
        bh = float(rng.uniform(3.2, 5.2))
        y_back = yf + depth_y - 1.2
        y_tip = y_back - float(rng.uniform(1.8, 3.6))
        yz_b = ensure_ccw([
            (y_back + 2.5, bz - bh * 0.6), (y_back, bz - bh * 0.6),
            (y_tip, bz + bh * 0.15), (y_tip + 0.6, bz + bh * 0.55), (y_back + 2.5, bz + bh * 0.55),
        ])
        core_blocks.append(extrude_yz_profile(yz_b, bx - bw * 0.5, bx + bw * 0.5))

    return breach_cutter, (batch_union(core_blocks) if core_blocks else mf.Manifold()), segs_xz


def build_torn_armor_plate_remnant(
    x_intact: float,
    x_tear: float,
    z0: float,
    z1: float,
    y_front_fn: Callable[[float], float],
    *,
    thick: float = 1.65,
    peel_out_mm: float = 3.4,
    seed: int = 609,
) -> mf.Manifold:
    """Blast-torn steel armor plate remnant curling outward right at the actual jagged ripped edge."""
    rng = np.random.default_rng(seed)
    x_lo, x_hi = min(x_intact, x_tear), max(x_intact, x_tear)
    tear_on_right = x_tear > x_intact
    n_z = 11
    zs = np.linspace(z0, z1, n_z)
    span_x = max(2.0, x_hi - x_lo)
    tear_xs: List[float] = []
    for i, _ in enumerate(zs):
        t = i / float(n_z - 1)
        bite = span_x * (0.34 * math.sin(t * math.pi) + float(rng.uniform(0.0, 0.22)))
        tear_xs.append((x_hi - bite) if tear_on_right else (x_lo + bite))

    strips: List[mf.Manifold] = []
    n_u = 7
    for i in range(n_z - 1):
        za, zb = float(zs[i]), float(zs[i + 1])
        za_o = za - (2.4 if i == 0 else 0.18)
        zb_o = zb + (0.0 if i == n_z - 2 else 0.18)
        tx_a, tx_b = tear_xs[i], tear_xs[i + 1]
        ta, tb = i / float(n_z - 1), (i + 1) / float(n_z - 1)
        curl_z_a = math.sin(max(0.05, ta) * math.pi) ** 0.75
        curl_z_b = math.sin(max(0.05, tb) * math.pi) ** 0.75

        rings_strip: List[np.ndarray] = []
        for ku in range(n_u):
            s = ku / float(n_u - 1)
            xa = (x_lo + s * (tx_a - x_lo)) if tear_on_right else (x_hi - s * (x_hi - tx_a))
            xb = (x_lo + s * (tx_b - x_lo)) if tear_on_right else (x_hi - s * (x_hi - tx_b))
            peel_a = peel_out_mm * (s ** 1.65) * curl_z_a
            peel_b = peel_out_mm * (s ** 1.65) * curl_z_b
            th_a = thick * (1.0 - 0.42 * (s ** 1.5))
            th_b = thick * (1.0 - 0.42 * (s ** 1.5))
            ya_f = y_front_fn(za) - th_a - peel_a
            yb_f = y_front_fn(zb) - th_b - peel_b
            ya_bk = y_front_fn(za) + 1.6 - 0.55 * peel_a
            yb_bk = y_front_fn(zb) + 1.6 - 0.55 * peel_b
            if i == 0:
                ya_f = y_front_fn(za_o) - 0.1
                ya_bk = y_front_fn(za_o) + 1.6
            rings_strip.append(np.asarray([
                (xa, ya_bk, za_o), (xa, ya_f, za_o), (xb, yb_f, zb_o), (xb, yb_bk, zb_o),
            ], dtype=np.float64))
        if not tear_on_right:
            rings_strip.reverse()
        strips.append(loft_rings_manifold(rings_strip, cap_start=True, cap_end=True))
    return batch_union(strips)


def add_steel_battle_scars(
    steel_plate: mf.Manifold,
    ricochets: Sequence[Tuple[float, float, float, float]],
    gouges: Sequence[Tuple[float, float, float, float, float]],
    *,
    tilt_x_deg: float = 20.43,
) -> mf.Manifold:
    """
    Carve unique, asymmetric directional ballistic craters (oblique elliptical entry + downrange
    torn steel splash lip — NEVER a repeating radial daisy/rosette stamp!) & tapered glancing
    shrapnel gouges directly into dynamically micro-refined pure-manifold3d rolled armor steel!
    """
    min_r = min([float(r[3]) for r in ricochets], default=2.0)
    refine_mm = min(1.8, max(0.65, min_r * 0.48))
    base = steel_plate.refine_to_length(refine_mm)
    cuts: List[mf.Manifold] = []
    rims: List[mf.Manifold] = []

    rad_t = math.radians(tilt_x_deg)
    ny_out, nz_out = -math.cos(rad_t), math.sin(rad_t)
    rx_out = 90.0 - tilt_x_deg
    rx_in = -90.0 - tilt_x_deg

    for idx, (rx, ry, rz, rad) in enumerate(ricochets):
        # Deterministic unique spatial seed per impact so NO two craters ever look stamped/identical!
        c_seed = int(abs(rx * 137.0 + ry * 53.0 + rz * 211.0 + idx * 997.0)) % 99991
        rng_c = np.random.default_rng(c_seed)
        yaw_deg = float(rng_c.uniform(0.0, 360.0))
        ecc_x = float(rng_c.uniform(1.06, 1.38))  # Oblique ballistic streak stretch!
        ecc_y = float(rng_c.uniform(0.78, 0.96))
        depth_k = float(rng_c.uniform(0.68, 0.92))

        # Oblique asymmetric chipped-steel crater pit (slightly offset deep point along impact vector!)
        pit = (
            mf.Manifold.cylinder(rad * depth_k + 1.2, rad * 0.90, rad * 0.14, 36)
            .translate([0.0, 0.0, -1.2])
            .scale([ecc_x, ecc_y, 1.0])
            .rotate([0.0, 0.0, yaw_deg])
            .rotate([rx_in, 0.0, 0.0])
            .translate([rx, ry, rz])
        )
        cuts.append(pit)

        # Asymmetric directional splash-lip burrs concentrated strictly on downrange crescent (`-70..+75 deg`)!
        # Opposite uprange entry edge stays a crisp razor-sheared steel bevel (zero flower-petal symmetry!).
        n_burrs = int(rng_c.integers(3, 6))
        burr_angs = np.linspace(-1.20, 1.25, n_burrs) + rng_c.uniform(-0.18, 0.18, size=n_burrs)
        for a_loc in burr_angs:
            a_span = float(rng_c.uniform(0.24, 0.44))
            # Tallest displaced metal ridge near downrange nose (`a_loc ~ 0`), tapering off along flanks
            dir_w = max(0.35, math.cos(float(a_loc) * 0.85))
            p_h = rad * dir_w * float(rng_c.uniform(0.22, 0.40))
            r_in = rad * 0.84
            r_pk = rad * float(rng_c.uniform(0.98, 1.12))
            r_out = rad * float(rng_c.uniform(1.22, 1.44))
            ang_p = [float(a_loc) - a_span, float(a_loc), float(a_loc) + a_span]
            rb = np.asarray([
                (r_in * ecc_x * math.cos(ang_p[0]), r_in * ecc_y * math.sin(ang_p[0]), -0.18),
                (r_out * ecc_x * math.cos(ang_p[0]), r_out * ecc_y * math.sin(ang_p[0]), -0.18),
                (r_out * ecc_x * math.cos(ang_p[1]), r_out * ecc_y * math.sin(ang_p[1]), -0.18),
                (r_out * ecc_x * math.cos(ang_p[2]), r_out * ecc_y * math.sin(ang_p[2]), -0.18),
                (r_in * ecc_x * math.cos(ang_p[2]), r_in * ecc_y * math.sin(ang_p[2]), -0.18),
                (r_in * ecc_x * math.cos(ang_p[1]), r_in * ecc_y * math.sin(ang_p[1]), -0.18),
            ], dtype=np.float64)
            rc = np.asarray([
                (r_pk * ecc_x * math.cos(ang_p[0] * 0.65 + a_loc * 0.35), r_pk * ecc_y * math.sin(ang_p[0] * 0.65 + a_loc * 0.35), p_h * 0.22),
                ((r_pk + 0.14) * ecc_x * math.cos(ang_p[0] * 0.65 + a_loc * 0.35), (r_pk + 0.14) * ecc_y * math.sin(ang_p[0] * 0.65 + a_loc * 0.35), p_h * 0.22),
                ((r_pk + 0.18) * ecc_x * math.cos(a_loc), (r_pk + 0.18) * ecc_y * math.sin(a_loc), p_h),
                ((r_pk + 0.14) * ecc_x * math.cos(ang_p[2] * 0.65 + a_loc * 0.35), (r_pk + 0.14) * ecc_y * math.sin(ang_p[2] * 0.65 + a_loc * 0.35), p_h * 0.22),
                (r_pk * ecc_x * math.cos(ang_p[2] * 0.65 + a_loc * 0.35), r_pk * ecc_y * math.sin(ang_p[2] * 0.65 + a_loc * 0.35), p_h * 0.22),
                (r_pk * ecc_x * math.cos(a_loc), r_pk * ecc_y * math.sin(a_loc), p_h),
            ], dtype=np.float64)
            burr = (
                loft_rings_manifold([rb, rc], cap_start=True, cap_end=True)
                .rotate([0.0, 0.0, yaw_deg])
                .rotate([rx_out, 0.0, 0.0])
                .translate([rx, ry + 0.04 * ny_out, rz + 0.04 * nz_out])
            )
            rims.append(burr)

    for g_idx, (gx, gy, gz, glen, gang) in enumerate(gouges):
        # Asymmetric tapering shrapnel ricochet tear (deep wide bite at -0.22*L -> long sharp tapered exit tail!)
        hl = glen * 0.5
        gouge_w = 0.64
        gouge_d = 0.60
        x_peak = -hl * 0.24
        z_kink = 0.32 if (g_idx % 2 == 0) else -0.32
        r_a = np.asarray([(-hl, 0.0, -0.14), (-hl, -0.9, 0.0), (-hl, 0.0, 0.14)], dtype=np.float64)
        r_m1 = np.asarray([(x_peak, gouge_d, z_kink * 0.3), (x_peak, -1.1, -gouge_w + z_kink * 0.3), (x_peak, -1.1, gouge_w + z_kink * 0.3)], dtype=np.float64)
        r_m2 = np.asarray([(hl * 0.35, gouge_d * 0.48, z_kink), (hl * 0.35, -1.0, -gouge_w * 0.55 + z_kink), (hl * 0.35, -1.0, gouge_w * 0.55 + z_kink)], dtype=np.float64)
        r_b = np.asarray([(hl, 0.0, -0.06 + z_kink * 0.5), (hl, -0.9, z_kink * 0.5), (hl, 0.0, 0.06 + z_kink * 0.5)], dtype=np.float64)
        slash = loft_rings_manifold([r_a, r_m1, r_m2, r_b], cap_start=True, cap_end=True)
        slash = slash.rotate([0.0, gang, 0.0]).rotate([-tilt_x_deg, 0.0, 0.0]).translate([gx, gy, gz])
        cuts.append(slash)
        # Displaced steel ridge strictly biased toward the deep gouge flank
        for sgn_b, b_scale in [(-1.0, 1.05), (1.0, 0.72)]:
            ba = np.asarray([(-hl * 0.80, 0.08, sgn_b * 0.25), (-hl * 0.80, -0.05, sgn_b * 0.25), (-hl * 0.80, 0.0, sgn_b * 0.44)], dtype=np.float64)
            bm = np.asarray([(x_peak, 0.18, sgn_b * (gouge_w * 0.88) + z_kink * 0.3), (x_peak, -0.34 * b_scale, sgn_b * (gouge_w * 1.08) + z_kink * 0.3), (x_peak, 0.18, sgn_b * (gouge_w * 1.44) + z_kink * 0.3)], dtype=np.float64)
            bb = np.asarray([(hl * 0.68, 0.08, sgn_b * 0.20 + z_kink * 0.7), (hl * 0.68, -0.05, sgn_b * 0.20 + z_kink * 0.7), (hl * 0.68, 0.0, sgn_b * 0.36 + z_kink * 0.7)], dtype=np.float64)
            burr = loft_rings_manifold([ba, bm, bb], cap_start=True, cap_end=True)
            rims.append(burr.rotate([0.0, gang, 0.0]).rotate([-tilt_x_deg, 0.0, 0.0]).translate([gx, gy, gz]))

    out = batch_diff(base, cuts) if cuts else base
    return batch_union([out] + rims) if rims else out


# ==============================================================================
# STREAM 2: Ultra-Smooth High-Res Micro-Hardware & Gothic Ironwork (32-80 segs!)
# ==============================================================================
def _orient_from_pos_z(m: mf.Manifold, axis: str) -> mf.Manifold:
    if axis == "+Z":
        return m
    if axis == "-Z":
        return m.rotate([180.0, 0.0, 0.0])
    if axis == "+X":
        return m.rotate([0.0, 90.0, 0.0])
    if axis == "-X":
        return m.rotate([0.0, -90.0, 0.0])
    if axis == "+Y":
        return m.rotate([-90.0, 0.0, 0.0])
    if axis == "-Y":
        return m.rotate([90.0, 0.0, 0.0])
    return m


def build_precision_fastener(
    kind: str = "hex_washer",
    *,
    radius: float = 1.25,
    proud: float = 1.10,
    axis: str = "-Y",
    slot_angle_deg: float = 28.0,
    anchor_mm: float = 2.2,
    support_free_cone: bool = True,
) -> mf.Manifold:
    """Ultra-crisp 32-seg mechanical fastener (`hex_washer` | `slotted_screw` | `socket_cap` | `dome_rivet`)."""
    r = float(radius)
    p = float(proud)
    cone_h = (r * 0.42) if support_free_cone else 0.0
    r_base = r * (1.36 if support_free_cone else 1.24)
    anchor = mf.Manifold.cylinder(anchor_mm + 0.3, r_base * 0.92, r_base, 32).translate([0.0, 0.0, -anchor_mm])

    if kind == "hex_washer":
        w_r = r * 1.24
        w_h = max(0.32, p * 0.34)
        skirt = mf.Manifold.cylinder(cone_h + 0.15, r_base, w_r, 32) if cone_h > 0.01 else mf.Manifold()
        washer = mf.Manifold.cylinder(w_h, w_r, w_r * 0.95, 32).translate([0.0, 0.0, cone_h])
        nut_h = max(0.45, p - w_h)
        nut_lo = mf.Manifold.cylinder(nut_h * 0.72, r, r, 6).translate([0.0, 0.0, cone_h + w_h - 0.05])
        nut_hi = mf.Manifold.cylinder(nut_h * 0.36, r, r * 0.78, 6).translate([0.0, 0.0, cone_h + w_h + nut_h * 0.65])
        stud = mf.Manifold.cylinder(0.26, r * 0.44, r * 0.32, 24).translate([0.0, 0.0, cone_h + w_h + nut_h - 0.06])
        parts = [anchor, washer, nut_lo, nut_hi, stud]
        if not skirt.is_empty():
            parts.append(skirt)
        out = batch_union(parts)

    elif kind == "slotted_screw":
        z0 = cone_h
        prof_rz = [
            (r_base, 0.0), (r * 1.18, z0), (r * 1.18, z0 + p * 0.32),
            (r * 1.06, z0 + p * 0.68), (r * 0.80, z0 + p * 0.92), (r * 0.46, z0 + p),
        ]
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        rings = [np.stack([rv * np.cos(ang), rv * np.sin(ang), np.full(32, zv)], axis=1) for rv, zv in prof_rz]
        head = batch_union([anchor, loft_rings_manifold(rings, cap_start=True, cap_end=True)])
        sw = max(0.46, r * 0.44)
        sd = max(0.48, p * 0.52)
        slot_r0 = np.asarray([(-r * 1.35, -sw * 0.42, z0 + p - sd), (r * 1.35, -sw * 0.42, z0 + p - sd),
                              (r * 1.35, sw * 0.42, z0 + p - sd), (-r * 1.35, sw * 0.42, z0 + p - sd)], dtype=np.float64)
        slot_r1 = np.asarray([(-r * 1.35, -sw * 0.72, z0 + p + 0.35), (r * 1.35, -sw * 0.72, z0 + p + 0.35),
                              (r * 1.35, sw * 0.72, z0 + p + 0.35), (-r * 1.35, sw * 0.72, z0 + p + 0.35)], dtype=np.float64)
        slot_cut = loft_rings_manifold([slot_r0, slot_r1], cap_start=True, cap_end=True).rotate([0.0, 0.0, slot_angle_deg])
        out = head - slot_cut

    elif kind == "socket_cap":
        z0 = cone_h
        prof_rz = [(r_base, 0.0), (r * 1.16, z0), (r * 1.16, z0 + p * 0.78), (r * 0.94, z0 + p)]
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        rings = [np.stack([rv * np.cos(ang), rv * np.sin(ang), np.full(32, zv)], axis=1) for rv, zv in prof_rz]
        head = batch_union([anchor, loft_rings_manifold(rings, cap_start=True, cap_end=True)])
        hex_cut = mf.Manifold.cylinder(p * 0.65 + 0.3, r * 0.48, r * 0.60, 6).translate([0.0, 0.0, z0 + p * 0.42])
        out = head - hex_cut

    else:  # "dome_rivet"
        z0 = cone_h
        n_lat = 6
        prof_rz = [(r_base, 0.0)]
        for k in range(n_lat + 1):
            phi = (k / float(n_lat)) * (math.pi * 0.46)
            prof_rz.append((max(0.18, r * 1.12 * math.cos(phi)), z0 + p * math.sin(phi)))
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        rings = [np.stack([rv * np.cos(ang), rv * np.sin(ang), np.full(32, zv)], axis=1) for rv, zv in prof_rz]
        out = batch_union([anchor, loft_rings_manifold(rings, cap_start=True, cap_end=True)])

    return _orient_from_pos_z(out, axis)


def build_ribbed_bent_rebar(
    pts: Sequence[Tuple[float, float, float]],
    *,
    radius: float = 0.80,
    rib_pitch: float = 2.1,
    rib_proud: float = 0.22,
    segs: int = 24,
) -> mf.Manifold:
    """Smooth 24-seg constant-core bent steel reinforcement rod with crisp helical deformation ribs."""
    P = [np.asarray(p, dtype=np.float64) for p in pts]
    dense: List[np.ndarray] = [P[0]]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        p_prev = P[max(0, i - 1)]
        p_next = P[min(len(P) - 1, i + 2)]
        seg_l = float(np.linalg.norm(b - a))
        n_s = max(10, int(round(seg_l / 0.45)))
        for k in range(1, n_s + 1):
            t = k / float(n_s)
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * a)
                + (-p_prev + b) * t
                + (2.0 * p_prev - 5.0 * a + 4.0 * b - p_next) * t2
                + (-p_prev + 3.0 * a - 3.0 * b + p_next) * t3
            )
            dense.append(pt)

    rings: List[np.ndarray] = []
    arc_s = 0.0
    t_prev = dense[1] - dense[0]
    t_prev /= max(1e-9, float(np.linalg.norm(t_prev)))
    ref = np.array([0.0, 0.0, 1.0]) if abs(t_prev[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
    b1 = np.cross(t_prev, ref); b1 /= np.linalg.norm(b1)
    b2 = np.cross(t_prev, b1)
    ang = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)

    for i, cp in enumerate(dense):
        if i > 0:
            arc_s += float(np.linalg.norm(cp - dense[i - 1]))
        if i == 0:
            t_v = dense[1] - dense[0]
        elif i == len(dense) - 1:
            t_v = dense[-1] - dense[-2]
        else:
            t_v = dense[i + 1] - dense[i - 1]
        t_v /= max(1e-9, float(np.linalg.norm(t_v)))
        b1 = b1 - float(np.dot(b1, t_v)) * t_v
        n_b1 = float(np.linalg.norm(b1))
        if n_b1 > 1e-6:
            b1 /= n_b1
        else:
            ref2 = np.array([0.0, 0.0, 1.0]) if abs(t_v[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
            b1 = np.cross(t_v, ref2); b1 /= np.linalg.norm(b1)
        b2 = np.cross(t_v, b1)

        tip_scale = 1.0
        tip_shear = 0.0
        if i >= len(dense) - 4:
            k_end = i - (len(dense) - 4)
            tip_scale = 1.0 - 0.12 * k_end
            tip_shear = 0.28 * k_end
        ring_pts = []
        for a in ang:
            fa = float(a)
            helix_ph = (arc_s / rib_pitch + 0.28 * math.sin(fa)) % 1.0
            d_rib = min(abs(helix_ph - 0.5), 1.0 - abs(helix_ph - 0.5))
            trans_rib = rib_proud * max(0.0, 1.0 - d_rib / 0.16)
            long_spine = (rib_proud * 0.55) * (abs(math.cos(fa)) ** 10.0)
            r_loc = (radius + max(trans_rib, long_spine)) * tip_scale
            ring_pts.append(
                cp + tip_shear * math.cos(fa) * t_v + r_loc * (math.cos(fa) * b1 + math.sin(fa) * b2)
            )
        rings.append(np.asarray(ring_pts, dtype=np.float64))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_weld_bead_ribbon(
    points_xyz: Sequence[Tuple[float, float, float]],
    *,
    bead_r: float = 0.72,
    pitch_mm: float = 0.95,
    seed: int = 101,
) -> mf.Manifold:
    """
    Continuous smooth overlapping scalloped MIG/TIG fillet weld bead aligned strictly along the
    seam tangent (ZERO stacked-pancake zipper rungs `||||||`, 10x faster, crisp drybrush ripples!).
    Use strictly on steel-to-steel joints (armor plates, collars, steel frames).
    """
    pts = np.asarray(points_xyz, dtype=np.float64)
    if len(pts) < 2:
        return mf.Manifold()
    rng = np.random.default_rng(seed)
    wave_p = max(bead_r * 1.25, float(pitch_mm))
    ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    segs_out: List[mf.Manifold] = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        dv = p1 - p0
        L = float(np.linalg.norm(dv))
        if L < 0.3:
            continue
        u = dv / L
        up = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.92 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(up, u); e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        # Sample 5 cross-sections per scallop ripple for silky continuous undulating MIG puddles!
        n_steps = max(8, int(round(L / (wave_p * 0.28))))
        ph0 = float(rng.uniform(0.0, 2.0 * math.pi))
        rings: List[np.ndarray] = []
        for k in range(n_steps + 1):
            t = k / float(n_steps)
            s = t * L
            # Gentle tapered ends + smooth scalloped overlapping MIG bead ripples (`±14%` radius)
            end_env = min(1.0, min(s, L - s) / max(0.5, bead_r * 1.2))
            end_env = 0.45 + 0.55 * end_env
            ripple = 0.92 + 0.14 * math.sin(2.0 * math.pi * s / wave_p + ph0) + 0.04 * math.sin(5.1 * s / wave_p)
            weave = bead_r * 0.08 * math.sin(2.0 * math.pi * s / (wave_p * 2.1) + ph0)
            cp = p0 + t * dv + weave * e1
            r_cur = bead_r * ripple * end_env
            # Skew cross-section slightly forward into seam direction so ripples read as overlapping crescents!
            ring = np.array([
                cp + r_cur * (math.cos(float(a)) * e1 + 0.84 * math.sin(float(a)) * e2)
                + (0.14 * r_cur * math.cos(float(a))) * u
                for a in ang
            ], dtype=np.float64)
            rings.append(ring)
        segs_out.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))
    return batch_union(segs_out) if segs_out else mf.Manifold()


def build_smooth_valve_wheel(
    radius_mm: float = 6.8,
    rim_r: float = 1.15,
    n_spokes: int = 5,
    *,
    segs_u: int = 64,
    segs_v: int = 20,
) -> mf.Manifold:
    """Silky 64x20-segment chamfered-torus industrial gate-valve handwheel w/ tapered spokes & hex locknut."""
    R = radius_mm - rim_r
    prof = [
        (R + rim_r * math.cos(2.0 * math.pi * k / segs_v), rim_r * math.sin(2.0 * math.pi * k / segs_v))
        for k in range(segs_v)
    ]
    rim = mf.CrossSection([prof]).revolve(segs_u)
    hub = mf.Manifold.cylinder(rim_r * 2.2, rim_r * 1.78, rim_r * 1.48, 36, center=True)
    washer = mf.Manifold.cylinder(0.35, rim_r * 1.32, rim_r * 1.24, 36).translate([0.0, 0.0, rim_r * 1.05])
    nut = mf.Manifold.cylinder(1.05, rim_r * 0.96, rim_r * 0.84, 6).translate([0.0, 0.0, rim_r * 1.35])
    stud = mf.Manifold.cylinder(0.32, rim_r * 0.45, rim_r * 0.34, 24).translate([0.0, 0.0, rim_r * 2.34])
    adds: List[mf.Manifold] = [rim, hub, washer, nut, stud]
    spoke_len = R + 0.35
    for i in range(n_spokes):
        sp = mf.Manifold.cylinder(spoke_len, rim_r * 0.72, rim_r * 0.56, 20).rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, i * (360.0 / n_spokes)])
        adds.append(sp)
    return batch_union(adds)


def build_bolted_manway_hatch(
    outer_r: float = 10.2,
    depth_proud: float = 3.6,
    *,
    axis: str = "+Y",
    n_bolts: int = 10,
    with_wheel: bool = True,
    support_free_mount: bool = True,
) -> mf.Manifold:
    """Silky 80-segment circular bolted manway / inspection hatch with triple-knuckle hinges, dogs & wheel."""
    R = float(outer_r)
    d = float(depth_proud)
    ang80 = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)

    def _lathe80(prof_rz: Sequence[Tuple[float, float]]) -> mf.Manifold:
        rings = [np.stack([rv * np.cos(ang80), rv * np.sin(ang80), np.full(80, zv)], axis=1) for rv, zv in prof_rz]
        return loft_rings_manifold(rings, cap_start=True, cap_end=True)

    adds: List[mf.Manifold] = []
    if support_free_mount:
        adds.append(_lathe80([(R * 1.20, -2.8), (R * 1.20, 0.0), (R * 1.06, d * 0.46), (R * 1.00, d * 0.58)]))
        if axis in ("+Y", "-Y"):
            down_sgn = +1.0 if axis == "+Y" else -1.0
            sk_yz = ensure_ccw([
                (down_sgn * (R * 0.30), -2.2), (down_sgn * (R * 1.15 + d * 1.10), -2.2),
                (down_sgn * (R * 0.96), d * 0.86), (down_sgn * (R * 0.30), d * 0.86),
            ])
            adds.append(extrude_yz_profile(sk_yz, -R * 0.95, R * 0.95))

    collar = _lathe80([(R * 1.14, -2.4), (R * 1.14, d * 0.25), (R * 1.00, d * 0.56), (R * 1.00, d * 0.78), (R * 0.94, d * 0.84)])
    collar = collar - mf.Manifold.cylinder(1.4, R * 0.74, R * 0.76, 80).translate([0.0, 0.0, d * 0.60])
    cover = _lathe80([(R * 0.70, d * 0.45), (R * 0.70, d * 0.86), (R * 0.64, d * 1.02), (R * 0.54, d * 1.08), (R * 0.46, d * 0.95), (R * 0.35, d * 0.95)])
    dish_rim = _lathe80([(R * 0.51, d * 0.88), (R * 0.51, d * 1.08), (R * 0.46, d * 1.14), (R * 0.41, d * 1.08), (R * 0.41, d * 0.88)])
    adds.extend([collar, cover, dish_rim])

    bolt_r = R * 0.855
    for i in range(n_bolts):
        deg = (i * (360.0 / n_bolts) + 18.0) % 360.0
        a = math.radians(deg)
        if abs(deg - 180.0) < 12.0 or deg < 10.0 or deg > 350.0:
            continue
        adds.append(
            build_precision_fastener("hex_washer", radius=0.92, proud=1.12, axis="+Z", anchor_mm=1.4, support_free_cone=True)
            .translate([bolt_r * math.cos(a), bolt_r * math.sin(a), d * 0.74])
        )

    ang32 = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    for hy in (-R * 0.36, R * 0.36):
        h_prof = [
            (0.45, -2.8), (1.42, -1.6), (1.42, -0.75), (1.05, -0.55),
            (1.42, -0.35), (1.42, 0.35), (1.05, 0.55), (1.42, 0.75), (1.42, 1.6), (0.45, 2.8),
        ]
        h_rings = [np.stack([rv * np.cos(ang32), rv * np.sin(ang32), np.full(32, zv)], axis=1) for rv, zv in h_prof]
        knuckle = loft_rings_manifold(h_rings, cap_start=True, cap_end=True).rotate([90.0, 0.0, 0.0])
        strap = chamfered_z_prism(R * 0.44, 2.7, d * 0.62, ch_xy=0.4, ch_top=0.3, ch_bot=0.4).translate([-R * 0.78, 0.0, d * 0.44])
        adds.append(batch_union([knuckle.translate([-R * 0.94, 0.0, d * 0.80]), strap]).translate([0.0, hy, 0.0]))

    # Side dog-clamps with <= 38 deg chamfered bottom skirts (ZERO 90-deg underside overhangs when wall-mounted!)
    down_sgn_c = (+1.0 if axis == "+Y" else -1.0) if axis in ("+Y", "-Y") else 1.0
    for dy_c in (-R * 0.36, R * 0.36):
        c_h = d * 0.54
        if support_free_mount and axis in ("+Y", "-Y"):
            # Tapered underside skirt on the world-DOWN face (`local +Y` for `+Y`, `local -Y` for `-Y`)
            c_yz = ensure_ccw([
                (dy_c - 1.25, d * 0.44),
                (dy_c + down_sgn_c * 2.85, d * 0.44),
                (dy_c + down_sgn_c * 1.25, d * 0.44 + c_h),
                (dy_c - down_sgn_c * 1.25, d * 0.44 + c_h),
            ]) if down_sgn_c > 0 else ensure_ccw([
                (dy_c + 1.25, d * 0.44),
                (dy_c - 2.85, d * 0.44),
                (dy_c - 1.25, d * 0.44 + c_h),
                (dy_c + 1.25, d * 0.44 + c_h),
            ])
            clamp = extrude_yz_profile(c_yz, R * 0.58, R * 0.98)
        else:
            clamp = chamfered_z_prism(4.0, 2.5, c_h, ch_xy=0.55, ch_top=0.45, ch_bot=0.65).translate([R * 0.78, dy_c, d * 0.54])
        screw = build_precision_fastener("slotted_screw", radius=0.68, proud=0.54, axis="+Z", slot_angle_deg=35.0, anchor_mm=1.2).translate([R * 0.80, dy_c, d * 0.44 + c_h - 0.04])
        adds.extend([clamp, screw])

    if with_wheel:
        stem = _lathe80([(3.1, d * 0.65), (2.1, d * 1.18), (1.50, d * 1.72)])
        wheel = build_smooth_valve_wheel(radius_mm=R * 0.44, rim_r=0.98, n_spokes=5, segs_u=72, segs_v=20).translate([0.0, 0.0, d * 1.70])
        adds.extend([stem, wheel])
        if support_free_mount and axis in ("+Y", "-Y"):
            down_sgn = +1.0 if axis == "+Y" else -1.0
            r_w = R * 0.44
            rib_yz = ensure_ccw([
                (down_sgn * (r_w + 2.8), d * 0.65), (down_sgn * (r_w - 0.1), d * 1.66),
                (down_sgn * 0.1, d * 1.66), (down_sgn * 0.1, d * 0.65),
            ])
            adds.append(extrude_yz_profile(rib_yz, -1.25, 1.25))

    return _orient_from_pos_z(batch_union(adds), axis)


def build_precision_pressure_gauge(
    bezel_r: float = 4.2,
    depth_proud: float = 3.2,
    *,
    needle_deg: float = 42.0,
    axis: str = "+Y",
) -> mf.Manifold:
    """Silky 64-seg open industrial pressure gauge w/ 6 bezel screws, ticks, needle & lower pedestal collar."""
    R = float(bezel_r)
    d = float(depth_proud)
    ang96 = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    # Silky 96-seg stepped circular brass instrument bezel (smooth clean rim, zero bumpy/notched rim screws!)
    prof_rz = [
        (R * 1.14, -2.0),
        (R * 1.14, 0.0),
        (R * 1.06, d * 0.35),
        (R * 1.06, d * 0.78),
        (R * 1.10, d * 0.86),
        (R * 1.04, d * 0.96),
        (R * 0.96, d),
    ]
    rings = [np.stack([rv * np.cos(ang96), rv * np.sin(ang96), np.full(96, zv)], axis=1) for rv, zv in prof_rz]
    body = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    dial_r = R * 0.74
    dial_z = d - 1.30
    # Crisp stepped dial recess w/ subtle inner glass-retainer chamfer
    body = body - mf.Manifold.cylinder(2.2, dial_r, dial_r * 1.05, 96).translate([0.0, 0.0, dial_z])

    adds: List[mf.Manifold] = [body]
    if axis in ("+Y", "-Y"):
        down_sgn = +1.0 if axis == "+Y" else -1.0
        # Tidy cylindrical lower pipe-stem pedestal cleanly tucked underneath at 6 o'clock (<= 38 deg -> 0% overhang, zero irregular cheek overhang!)
        sk_yz = ensure_ccw([
            (down_sgn * (R * 0.30), -1.8), (down_sgn * (R * 1.04 + d * 0.95), -1.8),
            (down_sgn * (R * 0.88), d * 0.72), (down_sgn * (R * 0.30), d * 0.72),
        ])
        adds.append(extrude_yz_profile(sk_yz, -R * 0.50, R * 0.50))

    # Crisp cleanly-spaced radial dial tick wedges (clearly separated from bezel wall -> zero shadow-chewed gaps!)
    tw = max(0.20, R * 0.058)
    tick = box_xyz(-tw, tw, dial_r * 0.58, dial_r * 0.88, dial_z - 0.15, dial_z + 0.50)
    for t_ang in (-120.0, -80.0, -40.0, 0.0, 40.0, 80.0, 120.0):
        adds.append(tick.rotate([0.0, 0.0, t_ang]))
    pivot = mf.Manifold.cylinder(1.18, max(0.62, R * 0.19), max(0.44, R * 0.14), 48).translate([0.0, 0.0, dial_z - 0.12])
    nw_b = max(0.32, R * 0.095)
    nw_t = max(0.12, R * 0.038)
    needle = loft_rings_manifold([
        np.asarray([(-nw_b, -0.72, dial_z - 0.10), (nw_b, -0.72, dial_z - 0.10), (nw_t, dial_r * 0.84, dial_z - 0.10), (-nw_t, dial_r * 0.84, dial_z - 0.10)], dtype=np.float64),
        np.asarray([(-nw_b * 0.65, -0.60, dial_z + 0.94), (nw_b * 0.65, -0.60, dial_z + 0.94), (nw_t * 0.62, dial_r * 0.80, dial_z + 0.90), (-nw_t * 0.62, dial_r * 0.80, dial_z + 0.90)], dtype=np.float64),
    ], cap_start=True, cap_end=True).rotate([0.0, 0.0, needle_deg])
    adds.extend([pivot, needle])
    return _orient_from_pos_z(batch_union(adds), axis)


def build_flanged_valve_manifold(
    pipe_r: float = 2.5,
    wheel_r: float = 5.2,
    *,
    with_integrated_gauge: bool = True,
    face_axis: str = "+Y",
    mirror_x: bool = False,
    pipe_span_x: float = 13.4,
) -> mf.Manifold:
    """Silky 72x64 curved elbow pipe + 64-seg circular escutcheons + 72x20 5-spoke valve + integrated tee gauge."""
    pr = float(pipe_r)
    span_x = float(pipe_span_x)
    adds: List[mf.Manifold] = []
    bend_r = pr * 1.80
    vy = 0.9 + bend_r

    n_arc = 72
    path: List[Tuple[float, float, float]] = [(-bend_r, -3.0, math.pi * 0.5), (-bend_r, 0.9, math.pi * 0.5)]
    for i in range(1, n_arc + 1):
        t = i / float(n_arc)
        phi = math.pi - t * (math.pi * 0.5)
        path.append((bend_r * math.cos(phi), 0.9 + bend_r * math.sin(phi), phi - math.pi * 0.5))
    path.append((span_x, vy, 0.0))

    n_ring = 64
    r_ang = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    rings: List[np.ndarray] = []
    for px, py, tang in path:
        nx, ny = -math.sin(tang), math.cos(tang)
        ring = np.zeros((n_ring, 3), dtype=np.float64)
        for k, a in enumerate(r_ang):
            ca, sa = math.cos(float(a)), math.sin(float(a))
            ring[k, 0] = px + pr * ca * nx
            ring[k, 1] = py + pr * ca * ny
            ring[k, 2] = pr * sa
        rings.append(ring)
    adds.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))

    fl_r = pr + 2.20
    ang64 = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    for wx in (-bend_r, span_x):
        esc_prof = [(fl_r + 1.3, -2.5), (fl_r + 1.3, 0.0), (fl_r + 0.2, 1.2), (fl_r + 0.2, 2.2), (fl_r - 0.3, 2.5)]
        e_rings = [np.stack([rv * np.cos(ang64), rv * np.sin(ang64), np.full(64, zv)], axis=1) for rv, zv in esc_prof]
        adds.append(loft_rings_manifold(e_rings, cap_start=True, cap_end=True).rotate([-90.0, 0.0, 0.0]).translate([wx, 0.0, 0.0]))
        for i in range(6):
            a = math.radians(i * 60.0 + 30.0)
            adds.append(
                build_precision_fastener("hex_washer", radius=0.58, proud=0.58, axis="+Y", anchor_mm=1.2)
                .translate([wx + (pr + 1.25) * math.cos(a), 2.15, (pr + 1.25) * math.sin(a)])
            )

    end_el = mf.Manifold.sphere(pr * 1.04, 56).translate([span_x, vy, 0.0])
    end_run = mf.Manifold.cylinder(vy + 3.0, pr, pr, 64).rotate([-90.0, 0.0, 0.0]).translate([span_x, -3.0, 0.0])
    adds.extend([end_el, end_run])

    vx = span_x * 0.44
    for fx in (max(0.8, span_x * 0.11), span_x * 0.76):
        fl = mf.Manifold.cylinder(1.8, pr + 1.60, pr + 1.60, 48).rotate([0.0, 90.0, 0.0]).translate([fx - 0.9, vy, 0.0])
        adds.append(fl)
        br_yz = ensure_ccw([(-2.0, -vy - pr * 1.4), (vy + pr * 0.4, -pr * 0.5), (vy + pr * 0.4, 0.0), (-2.0, 0.0)])
        adds.append(extrude_yz_profile(br_yz, fx - 1.0, fx + 1.0))
        for k_b in range(6):
            ab = math.radians(k_b * 60.0 + 30.0)
            adds.append(
                build_precision_fastener("hex_washer", radius=0.52, proud=0.52, axis="+X", anchor_mm=1.0)
                .translate([fx + 0.85, vy + (pr + 0.85) * math.cos(ab), (pr + 0.85) * math.sin(ab)])
            )

    v_body = mf.Manifold.sphere(pr * 1.35, 48).translate([vx, vy, 0.0])
    bonnet_y = mf.Manifold.cylinder(2.1, pr * 1.00, pr * 0.72, 48).rotate([-90.0, 0.0, 0.0]).translate([vx, vy + pr * 0.48, 0.0])
    hex_nut_y = mf.Manifold.cylinder(1.4, pr * 0.88, pr * 0.84, 6).rotate([-90.0, 0.0, 0.0]).translate([vx, vy + pr * 0.48 + 1.7, 0.0])
    stem_y = mf.Manifold.cylinder(1.9, pr * 0.48, pr * 0.40, 40).rotate([-90.0, 0.0, 0.0]).translate([vx, vy + pr * 0.48 + 2.8, 0.0])
    y_wh = vy + pr * 0.48 + 4.3
    wheel_y = build_smooth_valve_wheel(radius_mm=wheel_r, rim_r=0.84, n_spokes=5, segs_u=72, segs_v=20).rotate([-90.0, 0.0, 0.0]).translate([vx, y_wh, 0.0])
    w_gus_yz = ensure_ccw([(vy - 0.8, -wheel_r - 3.6), (y_wh + 0.3, -wheel_r + 0.5), (y_wh + 0.3, -0.2), (vy - 0.8, -0.2)])
    w_gus = extrude_yz_profile(w_gus_yz, vx - 0.95, vx + 0.95)
    # Continuous <= 42 deg wall-tied underside keel along full horizontal pipe run & elbow curve (kills C4 red!)
    keel_yz = ensure_ccw([(-2.0, -pr - vy * 1.08), (vy + pr * 0.86, -pr * 0.48), (vy + pr * 0.86, 0.0), (-2.0, 0.0)])
    keel = extrude_yz_profile(keel_yz, -bend_r * 0.72, span_x)
    adds.extend([v_body, bonnet_y, hex_nut_y, stem_y, wheel_y, w_gus, keel])

    if with_integrated_gauge:
        gx = span_x
        tee_boss = mf.Manifold.cylinder(2.1, pr * 0.92, pr * 0.78, 48).translate([gx, vy, pr * 0.55])
        tee_hex = mf.Manifold.cylinder(1.5, pr * 0.88, pr * 0.84, 6).translate([gx, vy, pr * 0.55 + 1.8])
        stem_up = mf.Manifold.cylinder(4.4, 1.12, 1.12, 36).translate([gx, vy, pr * 0.55 + 3.0])
        gland_top = mf.Manifold.cylinder(1.3, 1.68, 1.68, 6).translate([gx, vy, pr * 0.55 + 5.2])
        gauge = build_precision_pressure_gauge(bezel_r=3.9, depth_proud=3.0, needle_deg=38.0, axis="+Y").translate([gx, vy - 1.0, pr * 0.55 + 9.2])
        g_wall_tie = mf.Manifold.cylinder(vy + 1.4, 2.6, 2.6, 48).rotate([-90.0, 0.0, 0.0]).translate([gx, -2.2, pr * 0.55 + 9.2])
        adds.extend([tee_boss, tee_hex, stem_up, gland_top, gauge, g_wall_tie])

    out = batch_union(adds)
    if mirror_x:
        out = out.mirror([1.0, 0.0, 0.0])
    if face_axis == "-Y":
        out = out.rotate([0.0, 0.0, 180.0])
    return out


def build_flush_sump_grate(
    width_x: float = 20.0,
    depth_y: float = 14.0,
    z_top: float = 9.8,
    *,
    n_slots: int = 4,
    slot_depth: float = 2.6,
    solid_bar_roots: bool = False,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """FDM-robust flush industrial drainage sump grate (`2.6 mm` deep slots, 4 bold bars, 4 slotted screws)."""
    hx, hy = width_x * 0.5, depth_y * 0.5
    recess_cut = box_xyz(-hx + 1.8, hx - 1.8, -hy + 1.8, hy - 1.8, z_top - slot_depth, z_top + 1.5)
    outer = box_xyz(-hx, hx, -hy, hy, z_top - 0.85, z_top + 0.24)
    inner_cut = box_xyz(-hx + 2.2, hx - 2.2, -hy + 2.2, hy - 2.2, z_top - 1.2, z_top + 0.6)
    adds: List[mf.Manifold] = [outer - inner_cut]

    bar_z0 = (z_top - slot_depth - 0.25) if solid_bar_roots else (z_top - 0.80)
    usable_x = width_x - 4.8
    bar_pitch = usable_x / float(n_slots + 1)
    for i in range(1, n_slots + 1):
        bx = -usable_x * 0.5 + i * bar_pitch
        r0 = np.asarray([(bx - 0.92, -hy + 2.0, bar_z0), (bx + 0.92, -hy + 2.0, bar_z0),
                         (bx + 0.92, hy - 2.0, bar_z0), (bx - 0.92, hy - 2.0, bar_z0)], dtype=np.float64)
        r1 = np.asarray([(bx - 0.68, -hy + 2.0, z_top + 0.22), (bx + 0.68, -hy + 2.0, z_top + 0.22),
                         (bx + 0.68, hy - 2.0, z_top + 0.22), (bx - 0.68, hy - 2.0, z_top + 0.22)], dtype=np.float64)
        adds.append(loft_rings_manifold([r0, r1], cap_start=True, cap_end=True))

    adds.append(box_xyz(-hx + 2.0, hx - 2.0, -0.90, 0.90, bar_z0, z_top + 0.16))
    for sx in (-hx + 1.25, hx - 1.25):
        for sy in (-hy + 1.25, hy - 1.25):
            adds.append(
                build_precision_fastener("slotted_screw", radius=0.72, proud=0.34, axis="+Z", slot_angle_deg=40.0, anchor_mm=1.0, support_free_cone=False)
                .translate([sx, sy, z_top + 0.14])
            )
    return recess_cut, batch_union(adds)


def build_lifting_padeye(
    width_x: float = 3.2,
    height_z: float = 5.4,
    proud_y: float = 3.6,
    *,
    axis: str = "-Y",
) -> mf.Manifold:
    """Welded armored crane-lifting padeye lug with <= 38 deg bottom ramp & teardrop arch eye."""
    yz_body = ensure_ccw([
        (2.0, -4.6), (0.0, -4.6), (-proud_y, 0.4),
        (-proud_y, height_z - 1.4), (-proud_y * 0.45, height_z), (2.0, height_z),
    ])
    lug = extrude_yz_profile(yz_body, -width_x * 0.5, width_x * 0.5)
    hole_yz = ensure_ccw([
        (-proud_y * 0.66, 1.4), (-proud_y * 0.28, 1.4), (-proud_y * 0.24, 2.3),
        (-proud_y * 0.47, 3.8), (-proud_y * 0.70, 2.3),
    ])
    hole = extrude_yz_profile(hole_yz, -width_x, width_x)
    pad_yz = ensure_ccw([
        (2.0, -5.2), (0.0, -5.2), (-0.9, -3.6), (-0.9, height_z + 0.6), (0.2, height_z + 1.2), (2.0, height_z + 1.2),
    ])
    base_pad = extrude_yz_profile(pad_yz, -(width_x * 0.5 + 1.3), width_x * 0.5 + 1.3)
    out = batch_union([lug - hole, base_pad])
    return out.rotate([0.0, 0.0, 180.0]) if axis == "+Y" else out


# ==============================================================================
# GOTHIC & CATHEDRAL RUIN MICRO-HARDWARE PRIMITIVES (IB02 & Series-Wide!)
# ==============================================================================
def build_forged_gothic_tie_strap(
    width_x: float = 16.0,
    height_z: float = 5.8,
    proud_mm: float = 1.45,
    *,
    axis: str = "-Y",
    fastener_kind: str = "hex_washer",
    n_bolts: int = 2,
    wrap_depth_mm: float = 0.0,
) -> mf.Manifold:
    """
    Forged wrought-iron architectural masonry reinforcement tie-strap / buttress clamp band!
    Features a `<= 38 deg` self-supporting bottom chamfer skirt, optional side-cheek wrap
    (for wrapping around stepped Gothic buttresses!), and flush precision bolts/rivets!
    Mounted centered at `(0, 0, 0)` with mounting plane `Y = 0` facing `axis` (`-Y` or `+Y`).
    """
    hx = width_x * 0.5
    hz = height_z * 0.5
    p = float(proud_mm)
    # Build facing -Y first: ramp up cleanly at <= 36 deg from bottom (`-hz - p*1.35`)!
    yz_strap = ensure_ccw([
        (2.0, -hz - p * 1.35),
        (0.0, -hz - p * 1.35),
        (-p, -hz),
        (-p, hz - p * 0.5),
        (0.0, hz + p * 0.4),
        (2.0, hz + p * 0.4),
    ])
    # Pointed Gothic arrowhead strap ends along X (`chamfered outer noses`)
    strap = extrude_yz_profile(yz_strap, -hx, hx)
    adds: List[mf.Manifold] = [strap]

    # Optional side-cheek wrap flanges hugging a buttress pier cleanly (`wrap_depth_mm > 0`) + side return rivets!
    if wrap_depth_mm > 0.5:
        for sgn_x in (-1.0, 1.0):
            x_in = sgn_x * (hx - 1.2)
            x_out = sgn_x * (hx + p * 0.95)
            side_xz = ensure_ccw([
                (x_in, -hz - p * 1.45),
                (x_out, -hz),
                (x_out, hz - p * 0.5),
                (x_in, hz + p * 0.4),
            ])
            adds.append(extrude_xz_profile(side_xz, -p * 0.5, wrap_depth_mm))
            side_ax = "+X" if sgn_x > 0 else "-X"
            adds.append(
                build_precision_fastener("dome_rivet", radius=min(0.66, height_z * 0.13), proud=0.58, axis=side_ax, anchor_mm=1.4, support_free_cone=True)
                .translate([x_out - sgn_x * 0.05, wrap_depth_mm * 0.50, 0.0])
            )

    # Goldilocks heroic 28 mm drybrush hex-washer bolt scale (crisp 6-sided faces + washer collar!)
    bolt_rad = min(0.88, max(0.62, height_z * 0.165))
    if n_bolts == 1:
        bxs = [0.0]
    else:
        bxs = list(np.linspace(-hx + 3.0, hx - 3.0, n_bolts))
    for bx in bxs:
        adds.append(
            build_precision_fastener(fastener_kind, radius=bolt_rad, proud=bolt_rad * 0.96, axis="-Y", anchor_mm=1.6, support_free_cone=True)
            .translate([float(bx), -p + 0.05, 0.0])
        )
    if width_x >= 14.0 and n_bolts == 2:
        adds.append(
            build_precision_fastener("dome_rivet", radius=bolt_rad * 0.85, proud=bolt_rad * 0.72, axis="-Y", anchor_mm=1.5, support_free_cone=True)
            .translate([0.0, -p + 0.05, 0.0])
        )

    out = batch_union(adds)
    return out.rotate([0.0, 0.0, 180.0]) if axis == "+Y" else out


def build_gothic_drainage_scupper(
    spout_len: float = 8.5,
    width_x: float = 5.4,
    height_z: float = 6.2,
    *,
    axis: str = "-Y",
) -> mf.Manifold:
    """
    Brutalist Gothic rainwater stone/iron wall scupper spout (`<= 35 deg` tapered underside corbel ->
    0.0% overhang!) with deep open U-channel gutter throat, carved drip mouth & compact 4-rivet wall plate!
    """
    hx = width_x * 0.5
    L = float(spout_len)
    # Steep <= 35 deg corbelled underside rising cleanly from Z = -L*1.38 at wall to open spout lip!
    yz_body = ensure_ccw([
        (2.4, -L * 1.38),
        (0.0, -L * 1.38),
        (-L, -0.3),
        (-L, height_z * 0.86),
        (-L * 0.82, height_z),
        (2.4, height_z),
    ])
    body = extrude_yz_profile(yz_body, -hx, hx)
    # Deep bold open U-channel gutter throat carved cleanly out the front & top so spout ALWAYS reads hollow!
    wall_t = max(0.85, width_x * 0.19)
    ch_yz = ensure_ccw([
        (-L - 1.8, height_z * 0.22),
        (0.6, height_z * 0.28),
        (0.6, height_z + 2.2),
        (-L - 1.8, height_z + 2.2),
    ])
    ch_cut = extrude_yz_profile(ch_yz, -(hx - wall_t), hx - wall_t)
    # Recessed gothic throat arch outlet back into the masonry wall for deep dark interior shadow!
    spout = body - ch_cut

    # Compact bolted forged-iron mounting escutcheon collar (narrow +1.3 mm margins so NEVER clips adjacent arches!)
    collar_extra = 1.35
    collar_yz = ensure_ccw([
        (2.2, -L * 1.44), (0.0, -L * 1.44), (-1.2, -L * 1.12), (-1.2, height_z + 0.9), (0.0, height_z + 1.8), (2.2, height_z + 1.8),
    ])
    collar = extrude_yz_profile(collar_yz, -(hx + collar_extra), hx + collar_extra) - ch_cut
    bolts = [
        build_precision_fastener("hex_washer", radius=0.56, proud=0.52, axis="-Y", anchor_mm=1.3)
        .translate([sx * (hx + collar_extra * 0.55), -1.18, bz_sc])
        for sx in (-1.0, 1.0)
        for bz_sc in (-L * 0.72, height_z * 0.62)
    ]
    out = batch_union([spout, collar] + bolts)
    return out.rotate([0.0, 0.0, 180.0]) if axis == "+Y" else out


def build_gothic_trefoil_mullion(
    cx: float,
    z_sill: float,
    z_spring: float,
    half_w: float,
    rise: float,
    y_center: float,
    *,
    depth_y: float = 5.0,
    with_oculus: bool = True,
    with_glazing_bars: bool = True,
) -> mf.Manifold:
    """
    Upgraded Stream-2 (post-VDB) Gothic Cathedral Lancet Tracery Mullion (`<= 38 deg` support-free!):
      - Chamfered octagonal central mullion pier (`3.0 mm` wide, `5.0 mm` deep) with carved plinth base,
        mid-shaft stone collar ring & molded Gothic springline capital!
      - Stepped bevel-profile Y-tracery arch branches climbing strictly at `<= 36 deg` (`0%` red overhang!)
      - Optional peaked Gothic diamond-trefoil oculus frame nested in the upper apex (`<= 36 deg` inner void!)
      - Optional snapped/forged wrought-iron horizontal glazing saddle-bar stubs anchored into jambs (`<= 35 deg`!)
    """
    mw = 1.50
    y0, y1 = y_center - depth_y * 0.5, y_center + depth_y * 0.5

    # Chamfered octagonal-profile central mullion pier (catches raking light cleanly vs plain square bar!)
    s_poly = ensure_ccw([
        (cx - mw, y0 + 0.72), (cx - mw + 0.72, y0), (cx + mw - 0.72, y0), (cx + mw, y0 + 0.72),
        (cx + mw, y1 - 0.72), (cx + mw - 0.72, y1), (cx - mw + 0.72, y1), (cx - mw, y1 - 0.72),
    ])
    shaft = mf.Manifold.extrude(mf.CrossSection([s_poly]), (z_spring + 2.8) - (z_sill - 1.8)).translate([0.0, 0.0, z_sill - 1.8])

    # Smooth 32-seg revolved Gothic circular shaft annulet collar & springline capital (`<= 35 deg`, ZERO boxy facets!)
    ang32 = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    base_cap = chamfered_z_prism(mw * 2.55, depth_y + 1.3, 3.4, ch_xy=0.72, ch_top=1.0, ch_bot=0.0).translate([cx, y_center, z_sill - 0.6])
    z_mid_shaft = 0.5 * (z_sill + z_spring)
    rx_s, ry_s = mw, depth_y * 0.5
    annulet = loft_rings_manifold([
        np.stack([cx + rx_s * np.cos(ang32), y_center + ry_s * np.sin(ang32), np.full(32, z_mid_shaft - 1.6)], axis=1),
        np.stack([cx + (rx_s + 0.58) * np.cos(ang32), y_center + (ry_s + 0.45) * np.sin(ang32), np.full(32, z_mid_shaft)], axis=1),
        np.stack([cx + rx_s * np.cos(ang32), y_center + ry_s * np.sin(ang32), np.full(32, z_mid_shaft + 1.6)], axis=1),
    ], cap_start=True, cap_end=True)
    mid_ring = loft_rings_manifold([
        np.stack([cx + rx_s * np.cos(ang32), y_center + ry_s * np.sin(ang32), np.full(32, z_spring - 4.0)], axis=1),
        np.stack([cx + (rx_s + 0.72) * np.cos(ang32), y_center + (ry_s + 0.52) * np.sin(ang32), np.full(32, z_spring - 2.3)], axis=1),
        np.stack([cx + (rx_s + 0.92) * np.cos(ang32), y_center + (ry_s + 0.68) * np.sin(ang32), np.full(32, z_spring - 1.1)], axis=1),
        np.stack([cx + rx_s * np.cos(ang32), y_center + ry_s * np.sin(ang32), np.full(32, z_spring + 0.6)], axis=1),
    ], cap_start=True, cap_end=True)

    # Smooth 12-segment curved Gothic Y-tracery arch branches rising strictly at <= 35 deg (`0%` red, graceful cathedral sweep!)
    dx_arm = max(4.0, half_w - mw * 0.4)
    z_top_arm = min(z_spring + rise * 0.88, z_spring + dx_arm * 1.46)
    z_fork_lo = z_spring - 1.6
    parts: List[mf.Manifold] = [shaft, base_cap, annulet, mid_ring]
    n_seg_arm = 12
    for sgn in (-1.0, 1.0):
        p0 = np.array([cx, z_fork_lo], dtype=np.float64)
        p1 = np.array([cx + sgn * (dx_arm * 0.24), z_fork_lo + 0.56 * (z_top_arm - z_fork_lo)], dtype=np.float64)
        p2 = np.array([cx + sgn * (half_w + 0.8), z_top_arm + 0.8], dtype=np.float64)
        ts = np.linspace(0.0, 1.0, n_seg_arm + 1)
        pts_c = np.outer((1.0 - ts) ** 2, p0) + np.outer(2.0 * (1.0 - ts) * ts, p1) + np.outer(ts ** 2, p2)
        dpts = np.gradient(pts_c, axis=0)
        dnorm = np.maximum(1e-6, np.linalg.norm(dpts, axis=1, keepdims=True))
        nrm = np.stack([-dpts[:, 1] / dnorm[:, 0], dpts[:, 0] / dnorm[:, 0]], axis=1)
        for hw_rib, ya_r, yb_r in [(1.28, y0 + 0.90, y1 - 0.90), (0.68, y0 + 0.15, y1 - 0.15)]:
            upper_e = [(float(pts_c[i, 0] + hw_rib * nrm[i, 0]), float(pts_c[i, 1] + hw_rib * nrm[i, 1])) for i in range(n_seg_arm + 1)]
            lower_e = [(float(pts_c[i, 0] - hw_rib * nrm[i, 0]), float(pts_c[i, 1] - hw_rib * nrm[i, 1])) for i in range(n_seg_arm, -1, -1)]
            parts.append(extrude_xz_profile(ensure_ccw(upper_e + lower_e), ya_r, yb_r))

    # Pointed Gothic diamond-trefoil oculus frame nested cleanly between Y-branches (`<= 35 deg` inner roof!)
    if with_oculus and half_w >= 10.5 and rise >= 14.5:
        z_oc = z_spring + rise * 0.58
        rx_o = min(half_w * 0.40, 4.9)
        rz_o = rx_o * 1.44
        outer_o = ensure_ccw([(cx, z_oc - rz_o), (cx + rx_o, z_oc), (cx, z_oc + rz_o), (cx - rx_o, z_oc)])
        inner_o = ensure_ccw([(cx, z_oc - rz_o + 2.3), (cx + rx_o - 1.60, z_oc), (cx, z_oc + rz_o - 2.3), (cx - rx_o + 1.60, z_oc)])
        oc_wide = extrude_xz_profile(outer_o, y0 + 0.8, y1 - 0.8) - extrude_xz_profile(inner_o, y0 - 1.0, y1 + 1.0)
        outer_b = ensure_ccw([(cx, z_oc - rz_o + 0.5), (cx + rx_o - 0.45, z_oc), (cx, z_oc + rz_o - 0.5), (cx - rx_o + 0.45, z_oc)])
        oc_bead = extrude_xz_profile(outer_b, y0 + 0.2, y1 - 0.2) - extrude_xz_profile(inner_o, y0 - 1.0, y1 + 1.0)
        parts.extend([oc_wide, oc_bead])

    # Snapped/ruined wrought-iron horizontal glazing saddle-bar stubs anchored into jambs (strict <= 34 deg underside -> 0% red!)
    if with_glazing_bars and (z_spring - z_sill) >= 16.0:
        for z_bar, stub_l_l, stub_l_r in [
            (z_sill + 0.36 * (z_spring - z_sill), 3.0, 2.2),
            (z_sill + 0.70 * (z_spring - z_sill), 2.2, 3.2),
        ]:
            dz_l = stub_l_l * 1.50
            dz_r = stub_l_r * 1.50
            p_l = ensure_ccw([
                (cx - half_w - 1.8, z_bar - dz_l), (cx - half_w + 0.1, z_bar - dz_l),
                (cx - half_w + stub_l_l, z_bar + 0.2), (cx - half_w + stub_l_l - 0.25, z_bar + 1.15),
                (cx - half_w - 1.8, z_bar + 1.15),
            ])
            p_r = ensure_ccw([
                (cx + half_w + 1.8, z_bar - dz_r), (cx + half_w + 1.8, z_bar + 1.15),
                (cx + half_w - stub_l_r + 0.25, z_bar + 1.15), (cx + half_w - stub_l_r, z_bar + 0.2),
                (cx + half_w - 0.1, z_bar - dz_r),
            ])
            parts.append(extrude_xz_profile(p_l, y_center - 0.78, y_center + 0.78))
            parts.append(extrude_xz_profile(p_r, y_center - 0.78, y_center + 0.78))

    return batch_union(parts)


__all__ = [
    "IBConcreteVDBConfig",
    "IBArmorSteelVDBConfig",
    "sculpt_ib_concrete_and_fracture",
    "sculpt_ib_cast_armor_steel",
    "build_cleaved_rock_chunk",
    "build_cleaved_rubble_mound",
    "build_shattered_ruin_skyline_blocks",
    "build_broken_floor_cliff_and_joists",
    "build_shattered_breach_strata",
    "build_torn_armor_plate_remnant",
    "add_steel_battle_scars",
    "build_precision_fastener",
    "build_ribbed_bent_rebar",
    "build_weld_bead_ribbon",
    "build_smooth_valve_wheel",
    "build_bolted_manway_hatch",
    "build_flanged_valve_manifold",
    "build_precision_pressure_gauge",
    "build_flush_sump_grate",
    "build_lifting_padeye",
    "build_forged_gothic_tie_strap",
    "build_gothic_drainage_scupper",
    "build_gothic_trefoil_mullion",
]
