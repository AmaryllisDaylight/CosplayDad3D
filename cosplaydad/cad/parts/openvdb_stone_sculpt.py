"""
Path A Hybrid OpenVDB Organic Stone & Shattered-Ruin Sculpt SDK
(`cosplaydad.cad.parts.openvdb_stone_sculpt`)
================================================================
Graduated @CosplayDad3D Permanent Terrain & Stonework Sculpting Standard.

Architecture Principle (3-Stream Path A Hybrid):
  - **Stream 1A (`plinth_cobble`, `0.20 mm` OpenVDB):**
      Tightly-fitted multi-size quarry fieldstones on a flat mortar core ->
      axis-aligned pre-VDB + 6-pass volume-preserving Taubin anti-corduroy filter
      + cleaved Worley rock planes & drybrushable stone tooth.
  - **Stream 1B (`masonry_and_crumble`, `0.22–0.24 mm` OpenVDB):**
      Unified cathedral/ruin stonework (ashlar, brick spalls, buttress quoins & caps,
      water-table, radial arch voussoirs, sills, jambs, relieving arches, corbel
      cornice, coping, and obliquely sheared broken ruin margins) ->
      5-pass Taubin anti-corduroy filter + per-stone-cell heterogeneity + crisp
      asymmetric TrimDynamic arris chips + split-stone planes + dramatic Voronoi
      shattered-rock cleavage along broken skyline contours + strict `protect_boxes`
      preserving PIP living hinges, drop-lock corbels, flat balconies & shutter seats!
  - **Stream 2 (`crisp_filigree_and_wood`, Parametric `manifold3d`):**
      Ultra-fine delicate tracery (`r <= 0.6 mm` mullions/colonnettes, shattered rose
      window filigree) and bold-grained oak plank shutters + forged iron rivets.

Zero external packages required inside Headless Blender 5.2 (100% pure `bpy` + `numpy`).
Always runs under `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()` and strictly
enforces post-sculpt `<= 48.5 deg` overhang relaxation (`ov52 ~ 0.25-0.60%`) and
dead-flat `Z = 0` PEI bed clamping!
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.terrain_forge import clamp_z0_flat, slice_above_z
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe


@dataclass
class OpenVDBStoneConfig:
    """Configuration for one Headless Blender 5.2 OpenVDB stone-sculpting pass."""

    preset: str = "masonry_and_crumble"          # "plinth_cobble" | "masonry_and_crumble" | "scatter_stone_360"
    voxel_size: float = 0.23                     # 0.18 mm scatter, 0.20 mm plinth, 0.23-0.25 mm walls
    target_tris: int = 0                         # 0 = no decimation; >0 = collapse to target_tris
    exterior_y_sign: float = -1.0                # -1.0 for -Y exterior, +1.0 for +Y exterior
    y_mortar: float = -4.20                      # Mortar backing Y coordinate (for plinth_cobble)
    y_interior_clamp: Optional[float] = None     # Hard interior flat envelope clamp (foldable walls!)
    z_top_fade_lo: float = 13.6                  # Plinth top fade range (mm)
    z_top_fade_hi: float = 14.8
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    trim_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    crumble_segments_xz: Sequence[Tuple[float, float, float, float]] = field(default_factory=tuple)
    crumble_boxes: Sequence[Tuple[float, float, float, float, float, float]] = field(default_factory=tuple)
    intensity: float = 1.0                       # Overall stone micro-texture amplitude multiplier
    overhang_relax_iters: int = 10
    ground_z0: bool = True
    seed: int = 808


_BLENDER_OPENVDB_WORKER = r'''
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
voxel_size = float(cfg.get("voxel_size", 0.24))
ext_s = float(cfg.get("exterior_y_sign", -1.0))
seed = int(cfg.get("seed", 808))

# 1. OpenVDB Voxel Remesh (guaranteed closed watertight 2-manifold, zero pinch creases!)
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
has_bed_skirt = bool(cfg.get("has_bed_skirt", False))
is_bed = (co_orig[:, 2] <= -1.35) if has_bed_skirt else (co_orig[:, 2] <= 0.22)


def smoothstep(e0, e1, val):
    d = float(e1 - e0)
    if abs(d) < 1e-9:
        return np.zeros_like(val, dtype=np.float64)
    t = np.clip((val - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def compute_vn_fn(V):
    v0 = V[tris[:, 0]]
    v1 = V[tris[:, 1]]
    v2 = V[tris[:, 2]]
    fn_raw = np.cross(v1 - v0, v2 - v0)
    fn_len = np.maximum(1e-12, np.linalg.norm(fn_raw, axis=1, keepdims=True))
    fn = fn_raw / fn_len
    vn = np.zeros_like(V)
    np.add.at(vn, tris[:, 0], fn_raw)
    np.add.at(vn, tris[:, 1], fn_raw)
    np.add.at(vn, tris[:, 2], fn_raw)
    vn /= np.maximum(1e-12, np.linalg.norm(vn, axis=1, keepdims=True))
    return vn, fn


def compute_laplacian(V):
    nbr_sum = np.zeros_like(V)
    nbr_cnt = np.zeros(len(V), dtype=np.float64)
    u, v = edges[:, 0], edges[:, 1]
    np.add.at(nbr_sum, u, V[v])
    np.add.at(nbr_sum, v, V[u])
    np.add.at(nbr_cnt, u, 1.0)
    np.add.at(nbr_cnt, v, 1.0)
    return nbr_sum / np.maximum(1.0, nbr_cnt)[:, None] - V


def taubin_or_lap_smooth(V, weight, iters, factor=0.52, mu=-0.50, taubin=True):
    out = V.copy()
    w = np.asarray(weight, dtype=np.float64) * (1.0 - is_bed.astype(np.float64))
    for _ in range(iters):
        lap = compute_laplacian(out)
        out += (factor * w)[:, None] * lap
        if taubin:
            lap2 = compute_laplacian(out)
            out += (mu * w)[:, None] * lap2
        if not has_bed_skirt:
            out[is_bed, 2] = 0.0
    return out


def value_noise_3d(x, y, z, sd=0):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fy = y - iy
    fz = z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)

    def _h(px, py, pz):
        n = (px * 374761393 + py * 668265263 + pz * 2147483647 + int(sd) * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n = (n ^ (n >> 16)) & 0xFFFFFFFF
        return (n.astype(np.float64) * (2.0 / 4294967295.0)) - 1.0

    c000 = _h(ix, iy, iz)
    c100 = _h(ix + 1, iy, iz)
    c010 = _h(ix, iy + 1, iz)
    c110 = _h(ix + 1, iy + 1, iz)
    c001 = _h(ix, iy, iz + 1)
    c101 = _h(ix + 1, iy, iz + 1)
    c011 = _h(ix, iy + 1, iz + 1)
    c111 = _h(ix + 1, iy + 1, iz + 1)
    c00 = c000 + ux * (c100 - c000)
    c10 = c010 + ux * (c110 - c010)
    c01 = c001 + ux * (c101 - c001)
    c11 = c011 + ux * (c111 - c011)
    c0 = c00 + uy * (c10 - c00)
    c1 = c01 + uy * (c11 - c01)
    return c0 + uz * (c1 - c0)


def worley_3d_f1_f2(x, y, z, sd=0):
    """Fast vectorized 3D Worley Voronoi (returns F1, F2, cell_hash in [0, 1])."""
    ix0 = np.floor(x).astype(np.int64)
    iy0 = np.floor(y).astype(np.int64)
    iz0 = np.floor(z).astype(np.int64)
    d1 = np.full_like(x, 1e9, dtype=np.float64)
    d2 = np.full_like(x, 1e9, dtype=np.float64)
    c_val = np.zeros_like(x, dtype=np.float64)

    def _h01(px, py, pz, salt):
        n = (px * 374761393 + py * 668265263 + pz * 2147483647 + int(salt) * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n = (n ^ (n >> 16)) & 0xFFFFFFFF
        return n.astype(np.float64) * (1.0 / 4294967295.0)

    for ox in (-1, 0, 1):
        cx = ix0 + ox
        for oy in (-1, 0, 1):
            cy = iy0 + oy
            for oz in (-1, 0, 1):
                cz = iz0 + oz
                fx = cx + 0.12 + 0.76 * _h01(cx, cy, cz, sd + 11)
                fy = cy + 0.12 + 0.76 * _h01(cx, cy, cz, sd + 29)
                fz = cz + 0.12 + 0.76 * _h01(cx, cy, cz, sd + 53)
                dist2 = (x - fx) ** 2 + (y - fy) ** 2 + (z - fz) ** 2
                better1 = dist2 < d1
                better2 = (~better1) & (dist2 < d2)
                d2 = np.where(better1, d1, np.where(better2, dist2, d2))
                d1 = np.where(better1, dist2, d1)
                if np.any(better1):
                    hv = _h01(cx, cy, cz, sd + 97)
                    c_val = np.where(better1, hv, c_val)
    return np.sqrt(d1), np.sqrt(d2), c_val


def dist_to_segments_xz(vx, vz, segs):
    best = np.full_like(vx, 1e6, dtype=np.float64)
    for x0, z0, x1, z1 in segs:
        dx, dz = x1 - x0, z1 - z0
        l2 = dx * dx + dz * dz
        if l2 < 1e-9:
            d = np.hypot(vx - x0, vz - z0)
        else:
            t = np.clip(((vx - x0) * dx + (vz - z0) * dz) / l2, 0.0, 1.0)
            px = x0 + t * dx
            pz = z0 + t * dz
            d = np.hypot(vx - px, vz - pz)
        best = np.minimum(best, d)
    return best


def box_mask_3d(V, boxes, feather=0.65):
    m = np.zeros(len(V), dtype=np.float64)
    if not boxes:
        return m
    vx, vy, vz = V[:, 0], V[:, 1], V[:, 2]
    for x0, x1, y0, y1, z0, z1 in boxes:
        dx = np.maximum(0.0, np.maximum(x0 - vx, vx - x1))
        dy = np.maximum(0.0, np.maximum(y0 - vy, vy - y1))
        dz = np.maximum(0.0, np.maximum(z0 - vz, vz - z1))
        d = np.sqrt(dx * dx + dy * dy + dz * dz)
        m = np.maximum(m, 1.0 - smoothstep(0.0, feather, d))
    return m


# ==============================================================================
# PRESET 1: PLINTH COBBLE (Anti-Corduroy Split-Quarry Fieldstones, Any +/-Y!)
# ==============================================================================
if preset == "plinth_cobble":
    y_mortar = float(cfg.get("y_mortar", -4.20))
    z_top_lo = float(cfg.get("z_top_fade_lo", 13.6))
    z_top_hi = float(cfg.get("z_top_fade_hi", 14.8))
    protect_boxes = cfg.get("protect_boxes", [])
    prot_m = box_mask_3d(co, protect_boxes, feather=0.55)
    z_top_fade = 1.0 - smoothstep(z_top_lo, z_top_hi, co[:, 2])
    z_bot_fade = smoothstep(0.35, 1.40, co[:, 2])
    protrude = ext_s * (co[:, 1] - y_mortar)

    # 1) 6-pass volume-preserving Taubin anti-corduroy pre-pass
    vn0, _ = compute_vn_fn(co)
    lap0 = compute_laplacian(co)
    curv0 = -np.sum(lap0 * vn0, axis=1)
    anti_corduroy_w = (1.0 - prot_m) * smoothstep(0.04, 0.25, protrude) * smoothstep(-0.045, -0.010, curv0) * z_top_fade * smoothstep(0.20, 0.80, co[:, 2])
    co = taubin_or_lap_smooth(co, anti_corduroy_w, iters=6, factor=0.52, mu=-0.50, taubin=True)

    # 2) Crisp split-quarry limestone planes + continuous float64 rock tilt + drybrush tooth
    vn, _ = compute_vn_fn(co)
    lap = compute_laplacian(co)
    curv = -np.sum(lap * vn, axis=1)
    mortar_clear = smoothstep(-0.025, 0.005, curv)
    edge_m = smoothstep(0.012, 0.055, curv)
    protrude_post = ext_s * (co[:, 1] - y_mortar)
    boulder_eff = (1.0 - prot_m) * smoothstep(0.08, 0.36, protrude_post) * z_top_fade * z_bot_fade

    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    n_tilt = value_noise_3d(x * 0.16, y * 0.16, z * 0.18, sd=seed + 1)
    f1, f2, c_id = worley_3d_f1_f2(x * 0.26, y * 0.26, z * 0.28, sd=seed + 2)
    cleave_seam = 1.0 - smoothstep(0.0, 0.20, f2 - f1)
    rock_plane = (c_id - 0.5) * smoothstep(0.02, 0.12, f2 - f1)
    f1b, f2b, c_idb = worley_3d_f1_f2(x * 0.58, y * 0.58, z * 0.62, sd=seed + 6)
    sub_plane = (c_idb - 0.5) * smoothstep(0.03, 0.15, f2b - f1b)
    sub_crack = 1.0 - smoothstep(0.0, 0.16, f2b - f1b)
    e_f1, _, _ = worley_3d_f1_f2(x * 0.44, y * 0.44, z * 0.48, sd=seed + 5)
    edge_chip = smoothstep(0.42, 0.10, e_f1) * edge_m
    n_strata = value_noise_3d(x * 0.24, y * 0.26, z * 1.05, sd=seed + 3)
    n_grit = value_noise_3d(x * 1.65, y * 1.65, z * 1.75, sd=seed + 4)

    disp = (
        0.22 * n_tilt
        + 0.34 * rock_plane
        - 0.24 * cleave_seam
        + 0.12 * sub_plane
        - 0.09 * sub_crack
        - 0.30 * edge_chip
        + 0.08 * n_strata
        + 0.068 * n_grit
    ) * boulder_eff * mortar_clear

    out_safe = smoothstep(-0.14, 0.10, vn[:, 2])
    in_safe = smoothstep(-0.46, -0.14, vn[:, 2])
    disp_safe = np.where(disp >= 0.0, disp * out_safe, disp * in_safe)
    co += vn * disp_safe[:, None]


# ==============================================================================
# PRESET 2: UNIFIED MASONRY + CARVED TRIMS + SHATTERED CRUMBLE (Any +/-Y!)
# ==============================================================================
elif preset == "masonry_and_crumble":
    protect_boxes = cfg.get("protect_boxes", [])
    trim_boxes = cfg.get("trim_boxes", [])
    crumble_segs = cfg.get("crumble_segments_xz", [])
    crumble_boxes = cfg.get("crumble_boxes", [])
    prot_m = box_mask_3d(co, protect_boxes, feather=0.65)
    keep_m = (1.0 - prot_m) * smoothstep(0.55, 1.80, co[:, 2])
    trim_m = box_mask_3d(co, trim_boxes, feather=0.55)
    trim_scale = 1.0 - 0.44 * trim_m

    # 1) 5-pass volume-preserving Taubin anti-corduroy pre-pass
    vn0, _ = compute_vn_fn(co)
    lap0 = compute_laplacian(co)
    curv0 = -np.sum(lap0 * vn0, axis=1)
    anti_corduroy_w = keep_m * smoothstep(-0.040, -0.008, curv0)
    co = taubin_or_lap_smooth(co, anti_corduroy_w, iters=5, factor=0.52, mu=-0.50, taubin=True)

    vn, _ = compute_vn_fn(co)
    lap = compute_laplacian(co)
    curv = -np.sum(lap * vn, axis=1)
    edge_mask = smoothstep(0.014, 0.058, curv)
    mortar_keep = smoothstep(-0.022, 0.004, curv)

    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    # Works symmetrically for BOTH -Y exterior (ext_s=-1) AND +Y exterior (ext_s=+1)!
    is_front_or_side = smoothstep(-0.55, 0.15, ext_s * vn[:, 1])
    face_gain = (0.30 + 0.70 * is_front_or_side) * trim_scale

    # A. Per-Stone-Cell Heterogeneity (~8.2 mm spatial cell)
    _, _, stone_cell = worley_3d_f1_f2(x * 0.12, y * 0.12, z * 0.17, sd=seed + 10)
    wear_intensity = 0.40 + 1.30 * stone_cell

    # B. Crisp Asymmetric TrimDynamic Arris Chips
    e_f1, _, _ = worley_3d_f1_f2(x * 0.36, y * 0.36, z * 0.40, sd=seed + 13)
    e_gate = value_noise_3d(x * 0.46, y * 0.46, z * 0.52, sd=seed + 12)
    chip_bite = smoothstep(0.42, 0.08, e_f1) * smoothstep(0.02, 0.48, e_gate)
    bevel_var = smoothstep(0.28, 0.88, 0.5 + 0.5 * value_noise_3d(x * 0.30, y * 0.30, z * 0.36, sd=seed + 11))
    disp_edge = -(
        (0.04 + 0.11 * bevel_var) * wear_intensity
        + 0.48 * chip_bite * wear_intensity
    ) * edge_mask * face_gain

    # C. Crisp Split-Stone Planes + Hairline Cracks + Drybrushable Limestone Tooth
    pf1, pf2, p_cid = worley_3d_f1_f2(x * 0.25, y * 0.27, z * 0.44, sd=seed + 25)
    planar_tool = (p_cid - 0.5) * smoothstep(0.03, 0.12, pf2 - pf1)
    micro_fissure = 1.0 - smoothstep(0.0, 0.14, pf2 - pf1)
    mf1, mf2, m_cid = worley_3d_f1_f2(x * 0.68, y * 0.72, z * 0.85, sd=seed + 26)
    micro_facet = (m_cid - 0.5) * smoothstep(0.03, 0.14, mf2 - mf1)
    micro_pit = smoothstep(0.28, 0.08, mf1) * smoothstep(0.68, 0.90, m_cid)
    n_strata = value_noise_3d(x * 0.18, y * 0.22, z * 1.25, sd=seed + 22)
    fl_f1, _, fl_id = worley_3d_f1_f2(x * 0.34, y * 0.38, z * 0.62, sd=seed + 23)
    flake_step = smoothstep(0.74, 0.92, fl_id) * smoothstep(0.40, 0.14, fl_f1)
    n_grain = value_noise_3d(x * 1.65, y * 1.65, z * 1.75, sd=seed + 24)

    disp_face = (
        0.115 * planar_tool * wear_intensity
        - 0.095 * micro_fissure * smoothstep(0.40, 0.82, stone_cell)
        + 0.075 * micro_facet * wear_intensity
        - 0.145 * micro_pit * wear_intensity
        + 0.065 * n_strata
        - 0.24 * flake_step * wear_intensity
        + 0.062 * n_grain
    ) * mortar_keep * face_gain

    # D. Shattered Gable & Parapet Voronoi Rock-Cleavage Fracture
    crumble_m = np.zeros(n_v, dtype=np.float64)
    if crumble_segs:
        d_seg = dist_to_segments_xz(x, z, crumble_segs)
        crumble_m = np.maximum(crumble_m, 1.0 - smoothstep(1.2, 8.2, d_seg))
    if crumble_boxes:
        crumble_m = np.maximum(crumble_m, box_mask_3d(co, crumble_boxes, feather=2.0))

    disp_crumble = np.zeros(n_v, dtype=np.float64)
    if np.any(crumble_m > 0.01):
        rim_orient = 0.65 + 0.78 * np.clip(vn[:, 2], 0.0, 1.0) + 0.55 * np.abs(vn[:, 0])
        c_eff = crumble_m * np.minimum(1.55, rim_orient)

        cf1, cf2, cid = worley_3d_f1_f2(x * 0.23, y * 0.23, z * 0.25, sd=seed + 31)
        crk_fissure = 1.0 - smoothstep(0.0, 0.20, cf2 - cf1)
        crk_slab = (cid - 0.52) * smoothstep(0.02, 0.11, cf2 - cf1)
        cf1b, cf2b, cidb = worley_3d_f1_f2(x * 0.54, y * 0.54, z * 0.58, sd=seed + 34)
        crk_sub = (cidb - 0.5) * smoothstep(0.02, 0.13, cf2b - cf1b)
        crumble_edge_chew = -0.68 * edge_mask * (0.45 + 0.55 * (1.0 - smoothstep(0.0, 0.42, cf1b)))

        disp_crumble = c_eff * (
            1.02 * crk_slab
            - 0.78 * crk_fissure
            + 0.36 * crk_sub
            + crumble_edge_chew
        )

    raw_disp = keep_m * (disp_edge + disp_face + disp_crumble)
    out_safe = smoothstep(-0.12, 0.10, vn[:, 2])
    in_safe = smoothstep(-0.42, -0.10, vn[:, 2])
    disp_safe = np.where(raw_disp >= 0.0, raw_disp * out_safe, raw_disp * in_safe)
    co += vn * disp_safe[:, None]

    if np.any(crumble_m > 0.15):
        _, _, cid_z = worley_3d_f1_f2(x * 0.25, y * 0.25, z * 0.25, sd=seed + 41)
        top_rim = crumble_m * smoothstep(0.35, 0.80, vn[:, 2]) * keep_m
        co[:, 2] -= (0.25 + 0.75 * cid_z) * 0.90 * top_rim

    co[is_bed, 2] = 0.0


# ==============================================================================
# PRESET 3: 360-DEGREE TABLETOP SCATTER STONE & BRICK (`scatter_stone_360`)
# ==============================================================================
elif preset == "scatter_stone_360":
    protect_boxes = cfg.get("protect_boxes", [])
    trim_boxes = cfg.get("trim_boxes", [])
    crumble_segs = cfg.get("crumble_segments_xz", [])
    crumble_boxes = cfg.get("crumble_boxes", [])
    inten = float(cfg.get("intensity", 1.0))

    prot_m = box_mask_3d(co, protect_boxes, feather=0.55)
    keep_m = (1.0 - prot_m) * smoothstep(0.45, 1.45, co[:, 2])
    trim_m = box_mask_3d(co, trim_boxes, feather=0.55)
    # Carved trims (capitals, slate shingles, stepped pier caps) keep crisp silhouettes with 0.44x stone tooth!
    trim_scale = 1.0 - 0.56 * trim_m

    # 1) 5-pass volume-preserving Taubin anti-corduroy pre-pass (kills marching-cubes stair-stepping 360 deg!)
    vn0, _ = compute_vn_fn(co)
    lap0 = compute_laplacian(co)
    curv0 = -np.sum(lap0 * vn0, axis=1)
    anti_corduroy_w = keep_m * smoothstep(-0.045, -0.008, curv0)
    co = taubin_or_lap_smooth(co, anti_corduroy_w, iters=5, factor=0.52, mu=-0.50, taubin=True)

    vn, _ = compute_vn_fn(co)
    lap = compute_laplacian(co)
    curv = -np.sum(lap * vn, axis=1)
    edge_mask = smoothstep(0.015, 0.062, curv)
    mortar_keep = smoothstep(-0.024, 0.005, curv)

    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    # True 360-degree tabletop scatter gain (equal front/back/left/right; mild top damping on flat pavers)
    top_damp = 1.0 - 0.18 * smoothstep(0.84, 0.96, vn[:, 2])
    face_gain = top_damp * trim_scale * inten

    # A. Per-Stone-Cell Heterogeneity (~5.8 mm spatial cell for compact 40-75 mm scatter pieces)
    _, _, stone_cell = worley_3d_f1_f2(x * 0.17, y * 0.17, z * 0.21, sd=seed + 10)
    wear_intensity = 0.45 + 1.20 * stone_cell

    # B. Crisp Asymmetric TrimDynamic Arris Chips (breaks laser-straight CAD block edges!)
    e_f1, _, _ = worley_3d_f1_f2(x * 0.44, y * 0.44, z * 0.48, sd=seed + 13)
    e_gate = value_noise_3d(x * 0.54, y * 0.54, z * 0.58, sd=seed + 12)
    chip_bite = smoothstep(0.42, 0.08, e_f1) * smoothstep(0.02, 0.46, e_gate)
    bevel_var = smoothstep(0.26, 0.86, 0.5 + 0.5 * value_noise_3d(x * 0.36, y * 0.36, z * 0.42, sd=seed + 11))
    disp_edge = -(
        (0.032 + 0.085 * bevel_var) * wear_intensity
        + 0.34 * chip_bite * wear_intensity
    ) * edge_mask * face_gain

    # C. Cleaved Split-Stone Planes + Micro-Facets + Hairline Fissures + Drybrushable Limestone Tooth
    pf1, pf2, p_cid = worley_3d_f1_f2(x * 0.32, y * 0.32, z * 0.48, sd=seed + 25)
    planar_tool = (p_cid - 0.5) * smoothstep(0.03, 0.12, pf2 - pf1)
    micro_fissure = 1.0 - smoothstep(0.0, 0.14, pf2 - pf1)
    mf1, mf2, m_cid = worley_3d_f1_f2(x * 0.78, y * 0.78, z * 0.92, sd=seed + 26)
    micro_facet = (m_cid - 0.5) * smoothstep(0.03, 0.14, mf2 - mf1)
    micro_pit = smoothstep(0.28, 0.08, mf1) * smoothstep(0.66, 0.90, m_cid)
    n_strata = value_noise_3d(x * 0.24, y * 0.24, z * 1.35, sd=seed + 22)
    fl_f1, _, fl_id = worley_3d_f1_f2(x * 0.40, y * 0.40, z * 0.68, sd=seed + 23)
    flake_step = smoothstep(0.74, 0.92, fl_id) * smoothstep(0.40, 0.14, fl_f1)
    n_grain = value_noise_3d(x * 1.85, y * 1.85, z * 1.95, sd=seed + 24)

    disp_face = (
        0.092 * planar_tool * wear_intensity
        - 0.075 * micro_fissure * smoothstep(0.40, 0.82, stone_cell)
        + 0.062 * micro_facet * wear_intensity
        - 0.118 * micro_pit * wear_intensity
        + 0.052 * n_strata
        - 0.185 * flake_step * wear_intensity
        + 0.052 * n_grain
    ) * mortar_keep * face_gain

    # D. Optional Shattered Masonry Fracture Zones (`crumble_boxes` / `crumble_segments_xz`)
    crumble_m = np.zeros(n_v, dtype=np.float64)
    if crumble_segs:
        d_seg = dist_to_segments_xz(x, z, crumble_segs)
        crumble_m = np.maximum(crumble_m, 1.0 - smoothstep(1.0, 6.2, d_seg))
    if crumble_boxes:
        crumble_m = np.maximum(crumble_m, box_mask_3d(co, crumble_boxes, feather=1.6))

    disp_crumble = np.zeros(n_v, dtype=np.float64)
    if np.any(crumble_m > 0.01):
        rim_orient = 0.65 + 0.65 * np.clip(vn[:, 2], 0.0, 1.0)
        c_eff = crumble_m * np.minimum(1.35, rim_orient) * inten
        cf1, cf2, cid = worley_3d_f1_f2(x * 0.30, y * 0.30, z * 0.32, sd=seed + 31)
        crk_fissure = 1.0 - smoothstep(0.0, 0.20, cf2 - cf1)
        crk_slab = (cid - 0.52) * smoothstep(0.02, 0.11, cf2 - cf1)
        cf1b, cf2b, cidb = worley_3d_f1_f2(x * 0.64, y * 0.64, z * 0.68, sd=seed + 34)
        crk_sub = (cidb - 0.5) * smoothstep(0.02, 0.13, cf2b - cf1b)
        crumble_edge_chew = -0.46 * edge_mask * (0.45 + 0.55 * (1.0 - smoothstep(0.0, 0.42, cf1b)))
        disp_crumble = c_eff * (
            0.72 * crk_slab
            - 0.54 * crk_fissure
            + 0.26 * crk_sub
            + crumble_edge_chew
        )

    raw_disp = keep_m * (disp_edge + disp_face + disp_crumble)
    # Zero outward protrusion on downward normals -> prevents micro-stalactites in Bambu Studio!
    out_safe = smoothstep(-0.08, 0.16, vn[:, 2])
    in_safe = smoothstep(-0.38, -0.06, vn[:, 2])
    disp_safe = np.where(raw_disp >= 0.0, raw_disp * out_safe, raw_disp * in_safe)

    # Vectorized Upward-Slope Monotonicity Clamp (`<= 29 deg` upper pit/chip roofs, razor-sharp lower shelves!)
    e_u, e_v = edges[:, 0], edges[:, 1]
    dz_e = co[e_v, 2] - co[e_u, 2]
    lo_e = np.where(dz_e >= 0.0, e_u, e_v)
    hi_e = np.where(dz_e >= 0.0, e_v, e_u)
    adz = np.abs(dz_e)
    valid_e = adz > 0.015
    lo_v = lo_e[valid_e]
    hi_v = hi_e[valid_e]
    max_step = 0.55 * adz[valid_e]
    for _ in range(10):
        np.minimum.at(disp_safe, hi_v, disp_safe[lo_v] + max_step)

    co += vn * disp_safe[:, None]
    if not has_bed_skirt:
        co[is_bed, 2] = 0.0


# ==============================================================================
# STRICT INTERIOR FOLD-ENVELOPE CLAMP (Optional — Guarantees 0.0000 mm^3 Fold Clash!)
# ==============================================================================
y_int_lim = cfg.get("y_interior_clamp", None)
if y_int_lim is not None:
    y_lim = float(y_int_lim)
    # Interior is strictly on the -ext_s side of y_lim
    if ext_s > 0.0:
        co[:, 1] = np.maximum(co[:, 1], y_lim)
    else:
        co[:, 1] = np.minimum(co[:, 1], y_lim)


# ==============================================================================
# STRICT POST-SCULPT OVERHANG RELAXATION GUARD (`<= 48.5 deg` -> ov52 ~ 0.25%!)
# ==============================================================================
n_relax = int(cfg.get("overhang_relax_iters", 10))
ov_nz_lim = -0.640 if preset == "scatter_stone_360" else -0.662
for _ in range(n_relax):
    _, fn = compute_vn_fn(co)
    tri_z_mid = (co[tris[:, 0], 2] + co[tris[:, 1], 2] + co[tris[:, 2], 2]) / 3.0
    bad_f = (fn[:, 2] < ov_nz_lim) & (tri_z_mid > 0.85)
    if not np.any(bad_f):
        break
    bad_v = np.zeros(n_v, dtype=bool)
    bad_v[tris[bad_f].ravel()] = True
    bad_v &= (~is_bed)
    lap_r = compute_laplacian(co)
    co[bad_v] += 0.58 * lap_r[bad_v]
    co[bad_v, 2] += 0.045
    if not has_bed_skirt:
        co[is_bed, 2] = 0.0

if not has_bed_skirt:
    co[:, 2] = np.maximum(0.0, co[:, 2])
    co[is_bed, 2] = 0.0

mesh.vertices.foreach_set("co", co.ravel())
mesh.update()

target_tris = int(cfg.get("target_tris", 0))
if target_tris > 0 and len(mesh.polygons) > target_tris:
    ratio = max(0.08, min(0.98, float(target_tris) / float(len(mesh.polygons))))
    mod_dec = obj.modifiers.new("Decimate", type="DECIMATE")
    mod_dec.decimate_type = "COLLAPSE"
    mod_dec.ratio = ratio
    mod_dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod_dec.name)

if preset == "scatter_stone_360":
    # Post-decimation overhang relaxation (`<= 38 deg`) eliminates any collapse-induced micro-ledges!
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
    bed2 = (co2[:, 2] <= -1.35) if has_bed_skirt else (co2[:, 2] <= 0.22)
    for _ in range(10):
        v0, v1, v2 = co2[tr2[:, 0]], co2[tr2[:, 1]], co2[tr2[:, 2]]
        fn_raw = np.cross(v1 - v0, v2 - v0)
        fn2 = fn_raw / np.maximum(1e-12, np.linalg.norm(fn_raw, axis=1, keepdims=True))
        tz2 = (v0[:, 2] + v1[:, 2] + v2[:, 2]) / 3.0
        bad2 = (fn2[:, 2] < -0.616) & (tz2 > 0.35)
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
        co2[bv2] += 0.55 * lap2[bv2]
        co2[bv2, 2] += 0.045
        if not has_bed_skirt:
            co2[bed2, 2] = 0.0
    mesh2.vertices.foreach_set("co", co2.ravel())
    mesh2.update()

for p in obj.data.polygons:
    p.use_smooth = False

bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
dt = round(time.perf_counter() - t0, 2)
stats = {
    "preset": preset,
    "voxel_size": voxel_size,
    "vdb_verts": n_v,
    "vdb_tris": n_f,
    "out_verts": len(obj.data.vertices),
    "out_tris": len(obj.data.polygons),
    "elapsed_s": dt,
}
open(cfg["stats_json"], "w", encoding="utf-8").write(json.dumps(stats, indent=2))
print(f"[OpenVDB {preset}] vdb={n_f:,} -> out={len(obj.data.polygons):,} tris in {dt}s")
'''


def sculpt_manifold_openvdb(
    m: mf.Manifold,
    *,
    config: Optional[OpenVDBStoneConfig] = None,
    preset: str = "masonry_and_crumble",
    voxel_size: float = 0.23,
    target_tris: int = 0,
    exterior_y_sign: float = -1.0,
    y_mortar: float = -4.20,
    y_interior_clamp: Optional[float] = None,
    z_top_fade_lo: float = 13.6,
    z_top_fade_hi: float = 14.8,
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    trim_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    crumble_segments_xz: Sequence[Tuple[float, float, float, float]] = (),
    crumble_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    intensity: float = 1.0,
    overhang_relax_iters: int = 10,
    ground_z0: bool = True,
    seed: int = 808,
) -> Tuple[mf.Manifold, Dict[str, object]]:
    """
    Run a `manifold3d.Manifold` through Headless Blender 5.2 OpenVDB Voxel Remesh +
    vectorized anti-corduroy organic stone sculpting, returning a watertight `mf.Manifold`.
    """
    if config is not None:
        preset = config.preset
        voxel_size = config.voxel_size
        target_tris = config.target_tris
        exterior_y_sign = config.exterior_y_sign
        y_mortar = config.y_mortar
        y_interior_clamp = config.y_interior_clamp
        z_top_fade_lo = config.z_top_fade_lo
        z_top_fade_hi = config.z_top_fade_hi
        protect_boxes = config.protect_boxes
        trim_boxes = config.trim_boxes
        crumble_segments_xz = config.crumble_segments_xz
        crumble_boxes = config.crumble_boxes
        intensity = config.intensity
        overhang_relax_iters = config.overhang_relax_iters
        ground_z0 = config.ground_z0
        seed = config.seed

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix=f"vdb_{preset}_") as td:
        td_p = Path(td)
        in_stl = td_p / "in.stl"
        out_stl = td_p / "out.stl"
        sc_p = td_p / "vdb_worker.py"
        cf_p = td_p / "cfg.json"
        st_p = td_p / "stats.json"

        work_m = m
        skirt_added = False
        if ground_z0 and preset == "scatter_stone_360":
            bb = m.bounding_box()
            z0_in = float(bb[2])
            base_cs = m.slice(z0_in + 0.14)
            if not base_cs.is_empty():
                skirt = mf.Manifold.extrude(base_cs, 1.85).translate([0.0, 0.0, z0_in - 1.65])
                work_m = m + skirt
                skirt_added = True

        export_watertight_stl(work_m, in_stl, keep_largest_island=False, ground_z=False)
        sc_p.write_text(_BLENDER_OPENVDB_WORKER, encoding="utf-8")
        cfg_dict = {
            "in_stl": str(in_stl),
            "out_stl": str(out_stl),
            "stats_json": str(st_p),
            "preset": preset,
            "has_bed_skirt": bool(skirt_added),
            "voxel_size": float(voxel_size),
            "target_tris": int(target_tris),
            "exterior_y_sign": float(exterior_y_sign),
            "y_mortar": float(y_mortar),
            "y_interior_clamp": float(y_interior_clamp) if y_interior_clamp is not None else None,
            "z_top_fade_lo": float(z_top_fade_lo),
            "z_top_fade_hi": float(z_top_fade_hi),
            "protect_boxes": [list(b) for b in protect_boxes],
            "trim_boxes": [list(b) for b in trim_boxes],
            "crumble_segments_xz": [list(s) for s in crumble_segments_xz],
            "crumble_boxes": [list(b) for b in crumble_boxes],
            "intensity": float(intensity),
            "overhang_relax_iters": int(overhang_relax_iters),
            "seed": int(seed),
        }
        cf_p.write_text(json.dumps(cfg_dict), encoding="utf-8")

        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True,
                text=True,
                timeout=360,
            )
            if cp.returncode != 0:
                raise RuntimeError(
                    f"Blender OpenVDB sculpt ({preset}) failed:\n{cp.stderr[-1500:]}\n{cp.stdout[-800:]}"
                )

        stats = json.loads(st_p.read_text(encoding="utf-8")) if st_p.exists() else {}
        tm = trimesh.load(str(out_stl), force="mesh")
        if not tm.is_watertight:
            trimesh.repair.fill_holes(tm)
            trimesh.repair.fix_normals(tm)
        tm.merge_vertices(digits_vertex=5)
        out_m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
        if out_m.status() != mf.Error.NoError or out_m.is_empty():
            raise RuntimeError(f"OpenVDB output ({preset}) failed Manifold check: status={out_m.status()}")
        if skirt_added:
            out_m = clamp_z0_flat(slice_above_z(out_m, 0.0))
        return (clamp_z0_flat(out_m) if ground_z0 else out_m), stats


__all__ = [
    "OpenVDBStoneConfig",
    "sculpt_manifold_openvdb",
]
