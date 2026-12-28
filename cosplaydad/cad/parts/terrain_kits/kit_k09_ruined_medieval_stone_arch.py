#!/usr/bin/env python3
"""
Wave 2 Kit K09 — Forgotten Fieldstone Gateway Arch (`kit_k09_ruined_medieval_stone_arch.py`)
============================================================================================
100% original, IP-safe, MakerWorld-Exclusive-ready Forgotten Medieval Fieldstone Gateway Arch
Ruin built strictly on `manifold3d` via the `@CosplayDad3D` AutoLab Grimdark Terrain SDK.

Round 5 Museum-Grade Master Sculpt Convergence:
  - True All-Over Pitted & Striated Weathered Limestone (`1.50 mm` Native C++ `refine_to_length`
    + Sharp Multi-Scale Fracture & Pitting Sculpt Pass -> ~200k crisp triangles!):
      * Broad ashlar faces, merlons, discrete weathered corbels, radial keystone, two-order
        voussoirs, staggered X+Y Gothic plinths, stepped L-return end-risers, sloped buttress
        weatherings, AND shrine pediment hood/sill all share unified pitted limestone grain,
        horizontal sedimentary bedding, and subtle organic edge wear (ZERO smooth CAD slabs,
        ZERO repetitive corner V-notches, ZERO dark merlon undercut slits, ZERO buttress
        zigzag zipper seams!).
  - Proper Tapered Radial Gothic Keystone + Extrados-Trimmed Two-Order Archivolt:
      * Exact `<= 44.5 deg` shouldered two-centered pointed Gothic arch (`41.6 mm` stone clear,
        `39.4 mm` clear past iron gate pintles >= `38 mm` spec; `71.8 mm` clear apex >= `52 mm`!).
      * True narrow-to-flared tapered radial Gothic wedge keystone (`5.2 -> 10.8 mm` wide,
        matching the two-order archivolt curvature & thickness, flush apex — ZERO giant flat
        triangular apex plate!) with horizontal spandrel stones trimmed cleanly right up to it.
  - 100% Coursed 360-deg Medieval Architecture:
      * ALL exposed stepped `+Y` end-riser faces of the L-return wing are fully stone-coursed
        (eliminating the blank vertical rear monolith!).
      * Staggered running-bond 3-tier Gothic base plinths coursed on BOTH X and Y faces.
      * Full-width flush-wrapped 3-stage battered buttress courses with segmented weathered
        water-table stone caps + individually weathered spaced `<= 37 deg` corbel brackets.
      * Stout weathered multi-block crenellation merlons (zero inward wedge cutout slits!).
  - Rich 360-deg Storytelling & Deep `0.95 mm` Foundry Shield:
      * Cascading front-left & rear-right angular masonry collapse mounds featuring 3 large,
        unmistakably curved & tapered fallen arch voussoir stones!
      * Carved exterior pointed Gothic wall shrine niche (segmented dressed stone hood +
        weathered corbel sill + 2 bold slanted-rim drippy votive candles) on the sunlit outer
        L-return wall beside the narrow splayed medieval arrow-slit.
      * Right-sized heroic-28mm sculpted grimdark skull (`r = 3.45 mm`) + 3 bold exaggerated
        slanted-rim drippy melted tallow pillar candles on the left gatepost ledge.
      * Forged iron gate-hinge pintles (right inner jamb) + deep crisp square draw-bar lock
        socket (opposite left inner jamb) + crisp flat `Z = 2.60 mm` flagstone threshold.
      * Official `25 mm` Primary Armorer's Shield (`COSPLAY / DAD 3D`) debossed `0.95 mm` deep
        into the dead-flat `Z = 0` underside centered beneath the solid stone threshold!
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    embed_underside_foundry_shield,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)


# ==============================================================================
# Configuration
# ==============================================================================
@dataclass
class RuinedStoneArchConfig:
    arch_center_x_mm: float = -11.0
    arch_half_w_mm: float = 20.8          # 41.6 mm stone clear (39.4 mm past pintles >= 38 mm!)
    arch_spring_z_mm: float = 38.0
    arch_theta_start_deg: float = 15.0
    arch_theta_end_deg: float = 44.5      # Strictly <= 44.5 deg intrados EVERYWHERE!
    wall_core_half_y_mm: float = 7.2
    left_pier_x0_mm: float = -46.0
    right_bastion_x1_mm: float = 44.5
    bastion_y0_mm: float = -8.6
    bastion_y1_mm: float = 11.8
    bastion_peak_z_mm: float = 115.0
    return_x0_mm: float = 28.5
    return_x1_mm: float = 43.8
    return_y1_mm: float = 47.0
    buttress_x1_mm: float = 59.0
    buttress_y0_mm: float = -6.6
    buttress_y1_mm: float = 8.4
    threshold_z_mm: float = 2.6
    embed_foundry_mark: bool = True
    seed: int = 959

    @property
    def arch_radius_mm(self) -> float:
        t0 = math.radians(self.arch_theta_start_deg)
        t1 = math.radians(self.arch_theta_end_deg)
        return self.arch_half_w_mm / (math.cos(t0) - math.cos(t1))

    @property
    def arch_xc_offset_mm(self) -> float:
        return self.arch_radius_mm * math.cos(math.radians(self.arch_theta_end_deg))

    @property
    def arch_zc_offset_mm(self) -> float:
        return self.arch_radius_mm * math.sin(math.radians(self.arch_theta_start_deg))

    @property
    def arch_rise_mm(self) -> float:
        t0 = math.radians(self.arch_theta_start_deg)
        t1 = math.radians(self.arch_theta_end_deg)
        return self.arch_radius_mm * (math.sin(t1) - math.sin(t0))

    @property
    def arch_apex_z_mm(self) -> float:
        return self.arch_spring_z_mm + self.arch_rise_mm

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["arch_clear_width_mm"] = round(self.arch_half_w_mm * 2.0, 2)
        d["arch_apex_z_mm"] = round(self.arch_apex_z_mm, 2)
        d["arch_clear_height_mm"] = round(self.arch_apex_z_mm - self.threshold_z_mm, 2)
        return d


# ==============================================================================
# Core Native C++ High-Res Pitted & Striated Weathered Limestone Sculptor
# (Top #1 Candidate for Promotion into `cosplaydad.cad.parts.terrain_primitives`!)
# ==============================================================================
def _apply_weathered_limestone_fracture(
    stone_m: mf.Manifold,
    max_edge_mm: float = 1.52,
    amp_mm: float = 0.62,
    z_flat_protect_mm: float = 3.2,
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
) -> mf.Manifold:
    """
    Universal Support-Free High-Resolution Pitted & Striated Limestone Sculpt Pass:
      - Refines mesh cleanly in C++ (`refine_to_length(1.52)`) -> ~200k crisp stone tris
      - Applies rich all-over drybrushable limestone texture across EVERY stone face
        (broad ashlar centers, merlons, keystone, corbels, plinths, buttress weatherings,
        and shrine hood!):
          1. Sharp cellular/ridged macro quarry rock cleavage (`~8 mm` scale)
          2. Bold horizontal sedimentary limestone bedding strata (`z`-layered striations)
          3. Dense multi-scale negative-biased limestone erosion pits (`2.2–4.5 mm` tooth!)
      - Strictly masks off `Z <= 3.2 mm` (dead-flat Z=0 bed & flat flagstones), downward
        overhang faces (`nz < -0.36`, zero overhang regression!), and prop seating pads!
    """
    refined = stone_m.refine_to_length(float(max_edge_mm))
    mesh = refined.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)

    # Fast vectorized area-weighted vertex normals
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    vn = np.zeros_like(verts)
    np.add.at(vn, tris[:, 0], fn)
    np.add.at(vn, tris[:, 1], fn)
    np.add.at(vn, tris[:, 2], fn)
    vn /= np.maximum(1e-9, np.linalg.norm(vn, axis=1, keepdims=True))

    x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]

    # 1. Sharp non-axis-aligned planar quarry cleavage (`~8 mm` angular rock facets)
    u1 = 0.78 * x + 0.52 * y - 0.34 * z
    v1_c = -0.44 * x + 0.81 * y + 0.39 * z
    w1 = 0.43 * x - 0.28 * y + 0.86 * z
    r1 = 1.0 - 2.0 * np.abs(np.sin(0.38 * u1 + 0.7) * np.cos(0.35 * v1_c - 0.4))
    r2 = 1.0 - 2.0 * np.abs(np.sin(0.31 * w1 + 1.1) * np.sin(0.33 * (u1 - v1_c) + 0.3))
    coarse_cleave = 0.52 * r1 + 0.48 * r2

    # 2. Bold horizontal sedimentary limestone bedding striations (catches vertical drybrushing!)
    z_warp = z + 0.65 * np.sin(0.24 * x + 0.21 * y) + 0.30 * np.cos(0.47 * x - 0.39 * y)
    bed1 = np.abs(np.sin(1.65 * z_warp)) - 0.50
    bed2 = np.abs(np.sin(3.20 * z_warp + 0.9)) - 0.50
    bedding = 0.62 * bed1 + 0.38 * bed2

    # 3. Dense multi-scale limestone erosion pitting & raw stone micro-tooth (`~2.4–4.2 mm`!)
    p_a = np.sin(1.18 * x + 0.86 * y + 0.74 * z + 1.3)
    p_b = np.cos(0.95 * x - 1.12 * y + 0.82 * z - 0.8)
    p_c = np.sin(0.78 * x + 0.63 * y - 1.35 * z + 2.1)
    p_d = np.cos(1.75 * x - 1.42 * y + 1.58 * z + 0.5)
    p_e = np.sin(1.62 * x + 1.88 * y - 1.24 * z - 1.4)

    med_cell = p_a * p_b + 0.55 * p_c
    fine_cell = p_d * p_e
    # Deep negative-biased weathering pits + crisp angular micro-crackle across broad faces!
    pits_med = -1.45 * np.maximum(0.0, med_cell - 0.36) ** 1.25
    pits_fine = -0.95 * np.maximum(0.0, fine_cell - 0.30) ** 1.20 + 0.30 * (1.0 - 2.0 * np.abs(fine_cell))

    disp = amp_mm * (0.34 * coarse_cleave + 0.32 * bedding + 0.44 * pits_med + 0.38 * pits_fine)
    disp = np.clip(disp, -amp_mm * 1.08, amp_mm * 0.72)

    # Strict engineering safety masks:
    z_mask = np.clip((z - z_flat_protect_mm) / 2.2, 0.0, 1.0)
    # Zero displacement on faces tilted > 21 deg downward (`nz < -0.36`) -> zero overhang growth!
    ov_mask = np.clip((vn[:, 2] + 0.36) / 0.26, 0.0, 1.0)
    top_mask = np.where(vn[:, 2] > 0.85, 0.62, 1.0)
    mask = z_mask * ov_mask * top_mask
    for bx0, bx1, by0, by1, bz0, bz1 in exclude_boxes:
        in_box = (x >= bx0) & (x <= bx1) & (y >= by0) & (y <= by1) & (z >= bz0) & (z <= bz1)
        mask = np.where(in_box, 0.0, mask)

    delta = (disp * mask)[:, None] * vn
    new_verts = np.array(verts + delta, dtype=np.float32, order="C", copy=True)
    tri_copy = np.array(mesh.tri_verts, dtype=np.uint32, order="C", copy=True)
    out_m = mf.Manifold(mf.Mesh(vert_properties=new_verts, tri_verts=tri_copy))
    if out_m.status() == mf.Error.NoError and not out_m.is_empty():
        return out_m
    return stone_m


# ==============================================================================
# Arch Geometry & Multi-Faceted Quarry Stone Primitives (`<= 39 deg`)
# ==============================================================================
def _arch_pt(cfg: RuinedStoneArchConfig, side: float, theta_rad: float, radial_offset_mm: float = 0.0) -> Tuple[float, float]:
    R = cfg.arch_radius_mm + radial_offset_mm
    xc_abs = cfg.arch_center_x_mm - side * cfg.arch_xc_offset_mm
    zc_abs = cfg.arch_spring_z_mm - cfg.arch_zc_offset_mm
    return float(xc_abs + side * R * math.cos(theta_rad)), float(zc_abs + R * math.sin(theta_rad))


def _arch_apex_z_offset(cfg: RuinedStoneArchConfig, radial_offset_mm: float = 0.0) -> float:
    R = cfg.arch_radius_mm + radial_offset_mm
    return float((cfg.arch_spring_z_mm - cfg.arch_zc_offset_mm) + math.sqrt(max(1.0, R * R - cfg.arch_xc_offset_mm ** 2)))


def _arch_polygon_xz(cfg: RuinedStoneArchConfig, radial_offset_mm: float = 0.0, z_bottom: float = -3.0, n_arc: int = 22) -> List[Tuple[float, float]]:
    t0 = math.radians(cfg.arch_theta_start_deg)
    t1 = math.radians(cfg.arch_theta_end_deg)
    p_r0 = _arch_pt(cfg, +1.0, t0, radial_offset_mm)
    p_l0 = _arch_pt(cfg, -1.0, t0, radial_offset_mm)
    pts: List[Tuple[float, float]] = [(p_l0[0], z_bottom), (p_r0[0], z_bottom), p_r0]
    for i in range(1, n_arc):
        pts.append(_arch_pt(cfg, +1.0, t0 + (t1 - t0) * (i / float(n_arc)), radial_offset_mm))
    pts.append((cfg.arch_center_x_mm, _arch_apex_z_offset(cfg, radial_offset_mm)))
    for i in range(n_arc - 1, 0, -1):
        pts.append(_arch_pt(cfg, -1.0, t0 + (t1 - t0) * (i / float(n_arc)), radial_offset_mm))
    pts.append(p_l0)
    return pts


def _oriented_mesh_manifold(verts: np.ndarray, tris: np.ndarray) -> mf.Manifold:
    v = np.array(verts, dtype=np.float32, order="C", copy=True)
    t = np.array(tris, dtype=np.uint32, order="C", copy=True)
    p0, p1, p2 = v[t[:, 0]].astype(np.float64), v[t[:, 1]].astype(np.float64), v[t[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        t = np.array(t[:, [0, 2, 1]], dtype=np.uint32, order="C", copy=True)
    mesh = mf.Mesh(vert_properties=v, tri_verts=t)
    mesh.merge()
    m = mf.Manifold(mesh)
    return m if m.status() == mf.Error.NoError else mf.Manifold()


def _craggy_quarry_stone(
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    surf_coord: float,
    proud_mm: float,
    axis: str,
    outward_sign: float,
    rng: np.random.Generator,
    anchor_mm: float = 1.6,
    quoin_mode: bool = False,
    nu: int = 5,
    nz: int = 3,
) -> mf.Manifold:
    """
    Hand-hewn quarry stone block (`<= 38.9 deg` lower bevel!).
    Toned-down subtle corner wear (`16%` gentle chip -> kills repetitive V-notch pattern!),
    letting the unified `1.52 mm` pitted limestone sculpt pass texture every face organically!
    """
    du, dz = u1 - u0, z1 - z0
    if du <= 1.8 or dz <= 1.8 or proud_mm <= 0.15:
        return mf.Manifold()
    max_proud = min(proud_mm, dz * 0.38, du * 0.38)
    if max_proud <= 0.15:
        return mf.Manifold()

    perim_ij: List[Tuple[int, int]] = []
    for i in range(nu):
        perim_ij.append((i, 0))
    for j in range(1, nz):
        perim_ij.append((nu - 1, j))
    for i in range(nu - 2, -1, -1):
        perim_ij.append((i, nz - 1))
    for j in range(nz - 2, 0, -1):
        perim_ij.append((0, j))
    m_per = len(perim_ij)

    slant_l = float(rng.uniform(-0.035, 0.035)) * dz * (0.35 if quoin_mode else 1.0)
    slant_r = float(rng.uniform(-0.035, 0.035)) * dz * (0.35 if quoin_mode else 1.0)

    def _bed_uz(i: int, j: int) -> Tuple[float, float]:
        fu, fz = i / float(nu - 1), j / float(nz - 1)
        return (u0 + slant_l * (fz - 0.5)) + fu * ((u1 + slant_r * (fz - 0.5)) - (u0 + slant_l * (fz - 0.5))), z0 + fz * dz

    dz_bot_base = min(dz * 0.43, max_proud * 1.25)
    dz_top_base = min(dz * 0.17, float(rng.uniform(0.36, 0.58)))
    du_side_base = min(du * 0.13, float(rng.uniform(0.30, 0.50)))

    ang_cl = float(rng.uniform(0.0, math.pi))
    ca, cb = math.cos(ang_cl), math.sin(ang_cl)
    c_off = float(rng.uniform(-0.35, 0.35))
    amp_ridge = max_proud * float(rng.uniform(0.12, 0.24)) * (0.70 if quoin_mode else 1.0)
    tilt_u = float(rng.uniform(-0.15, 0.15)) * max_proud

    # Subtle occasional worn corner (NO repetitive deep V-notches!)
    spall_tl = (not quoin_mode) and (float(rng.random()) < 0.16) and (du >= 6.5)
    spall_tr = (not quoin_mode) and (not spall_tl) and (float(rng.random()) < 0.16) and (du >= 6.5)
    spall_depth = max_proud * float(rng.uniform(0.24, 0.40))
    spall_inset_u = min(du * 0.12, float(rng.uniform(0.45, 0.85)))
    spall_inset_z = min(dz * 0.15, float(rng.uniform(0.40, 0.78)))

    grid_u = np.zeros((nz, nu), dtype=np.float64)
    grid_z = np.zeros((nz, nu), dtype=np.float64)
    grid_p = np.zeros((nz, nu), dtype=np.float64)

    for j in range(nz):
        fz = j / float(nz - 1)
        for i in range(nu):
            fu = i / float(nu - 1)
            u_min_f = u0 + du_side_base + slant_l * (fz - 0.5)
            u_max_f = u1 - du_side_base + slant_r * (fz - 0.5)
            if u_max_f <= u_min_f + 0.8:
                u_min_f, u_max_f = u0 + 0.2, u1 - 0.2
            z_min_f = z0 + dz_bot_base
            z_max_f = z1 - dz_top_base
            if z_max_f <= z_min_f + 0.6:
                z_min_f, z_max_f = z0 + dz * 0.42, z1 - dz * 0.14

            pu = u_min_f + fu * (u_max_f - u_min_f)
            pz = z_min_f + fz * (z_max_f - z_min_f)
            if j == nz - 1:
                pz += float(rng.uniform(-0.14, 0.10)) * min(1.0, (z_max_f - z_min_f) / max(1, nz - 1))

            un, zn = 2.0 * fu - 1.0, 2.0 * fz - 1.0
            ridge = amp_ridge * (0.45 - abs(ca * un + cb * zn - c_off))
            p_val = max_proud * 0.90 + ridge + tilt_u * un + float(rng.uniform(-0.08, 0.10)) * max_proud

            if j == nz - 1 and i == 0 and spall_tl:
                pu += spall_inset_u
                pz -= spall_inset_z
                p_val -= spall_depth
            elif j == nz - 1 and i == nu - 1 and spall_tr:
                pu -= spall_inset_u
                pz -= spall_inset_z
                p_val -= spall_depth

            grid_u[j, i], grid_z[j, i], grid_p[j, i] = pu, pz, max(0.36 * max_proud, min(1.06 * max_proud, p_val))

    for i in range(nu):
        grid_p[0, i] = min(grid_p[0, i], max(0.25, (grid_z[0, i] - z0) / 1.25))
        for j in range(1, nz):
            grid_p[j, i] = min(grid_p[j, i], grid_p[j - 1, i] + 0.72 * max(0.35, grid_z[j, i] - grid_z[j - 1, i]))

    def _to_3d(u: float, z: float, n_c: float) -> Tuple[float, float, float]:
        return (u, n_c, z) if axis == "Y" else (n_c, u, z)

    n_in = surf_coord - outward_sign * anchor_mm
    verts_list: List[Tuple[float, float, float]] = []
    for i, j in perim_ij:
        bu, bz = _bed_uz(i, j)
        verts_list.append(_to_3d(bu, bz, n_in))
    for i, j in perim_ij:
        bu, bz = _bed_uz(i, j)
        verts_list.append(_to_3d(bu, bz, surf_coord))
    gbase = 2 * m_per
    for j in range(nz):
        for i in range(nu):
            verts_list.append(_to_3d(float(grid_u[j, i]), float(grid_z[j, i]), surf_coord + outward_sign * float(grid_p[j, i])))
    back_c_idx = len(verts_list)
    verts_list.append(_to_3d(0.5 * (u0 + u1), 0.5 * (z0 + z1), n_in))

    def _gidx(i: int, j: int) -> int:
        return gbase + j * nu + i

    tris: List[Tuple[int, int, int]] = []
    for k in range(m_per):
        kn = (k + 1) % m_per
        tris.append((back_c_idx, kn, k))
        tris.append((k, kn, m_per + kn))
        tris.append((k, m_per + kn, m_per + k))
        c0, c1 = _gidx(*perim_ij[k]), _gidx(*perim_ij[kn])
        tris.append((m_per + k, m_per + kn, c1))
        tris.append((m_per + k, c1, c0))
    for j in range(nz - 1):
        for i in range(nu - 1):
            v00, v10, v11, v01 = _gidx(i, j), _gidx(i + 1, j), _gidx(i + 1, j + 1), _gidx(i, j + 1)
            if (i + j) % 2 == 0:
                tris.append((v00, v10, v11))
                tris.append((v00, v11, v01))
            else:
                tris.append((v00, v10, v01))
                tris.append((v10, v11, v01))
    return _oriented_mesh_manifold(np.asarray(verts_list, dtype=np.float64), np.asarray(tris, dtype=np.uint32))


def _craggy_3d_course_block(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    rng: np.random.Generator,
    clad_faces: Sequence[str] = ("-Y", "+Y", "-X", "+X"),
    relief_mm: float = 0.78,
) -> mf.Manifold:
    """
    Clean full-thickness weathered 3D medieval ashlar block (ZERO inward horizontal wedge-cut
    slits, ZERO pillowy rounding! Surface pitting & wear come organically from the global
    `1.52 mm` weathered limestone fracture pass!).
    """
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if dx <= 2.0 or dy <= 2.0 or dz <= 1.8:
        return mf.Manifold()
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    core = chamfered_z_prism(dx, dy, dz + 0.55, ch_xy=0.48, ch_bot=min(0.85, dz * 0.24), ch_top=0.58).translate([cx, cy, z0 - 0.55])
    parts: List[mf.Manifold] = [core]
    if "-Y" in clad_faces:
        parts.append(_craggy_quarry_stone(x0 + 0.18, x1 - 0.18, z0 + 0.15, z1 - 0.18, y0, relief_mm, "Y", -1.0, rng, anchor_mm=1.6, nu=5, nz=3))
    if "+Y" in clad_faces:
        parts.append(_craggy_quarry_stone(x0 + 0.18, x1 - 0.18, z0 + 0.15, z1 - 0.18, y1, relief_mm, "Y", +1.0, rng, anchor_mm=1.6, nu=5, nz=3))
    if "-X" in clad_faces:
        parts.append(_craggy_quarry_stone(y0 + 0.18, y1 - 0.18, z0 + 0.15, z1 - 0.18, x0, relief_mm, "X", -1.0, rng, anchor_mm=1.6, nu=5, nz=3))
    if "+X" in clad_faces:
        parts.append(_craggy_quarry_stone(y0 + 0.18, y1 - 0.18, z0 + 0.15, z1 - 0.18, x1, relief_mm, "X", +1.0, rng, anchor_mm=1.6, nu=5, nz=3))
    return batch_union(parts)


def _generate_horizontal_courses(z_start: float, z_end: float, seed: int, heavy_foundation_z: float = 30.0) -> List[Tuple[float, float]]:
    rng = np.random.default_rng(seed)
    courses: List[Tuple[float, float]] = []
    zc, row_i = z_start, 0
    while zc < z_end - 1.5:
        ch = float(rng.uniform(7.2, 8.8)) if zc < heavy_foundation_z else (float(rng.uniform(5.2, 6.3)) if row_i % 3 == 2 else float(rng.uniform(6.4, 8.0)))
        zn = min(z_end, zc + ch)
        if zn - zc >= 3.4:
            courses.append((zc, zn))
        zc = zn
        row_i += 1
    return courses


def _build_craggy_limestone_face(
    u_start: float, u_end: float,
    courses: Sequence[Tuple[float, float]],
    surf_coord: float, axis: str, outward_sign: float,
    skyline_fn: Optional[Callable[[float], float]] = None,
    cutout_skip_fn: Optional[Callable[[float, float], bool]] = None,
    quoin_u0: bool = False, quoin_u1: bool = False,
    relief_range: Tuple[float, float] = (1.40, 2.25),
    mortar_mm: float = 0.44, missing_prob: float = 0.03, seed: int = 100,
) -> mf.Manifold:
    rng = np.random.default_rng(seed)
    stones: List[mf.Manifold] = []
    jumper_spans: List[Tuple[int, float, float]] = []

    for r_idx, (cz0, cz1) in enumerate(courses):
        ch = cz1 - cz0
        u_cur, u_limit = u_start, u_end

        if quoin_u0 and (u_limit - u_cur) > 9.0:
            qw = float(rng.uniform(10.5, 13.0)) if (r_idx % 2 == 0) else float(rng.uniform(6.4, 8.2))
            q_u1 = min(u_limit, u_cur + qw)
            uc_q = 0.5 * (u_cur + q_u1)
            z_lim = float(skyline_fn(uc_q)) if skyline_fn else 999.0
            if 0.5 * (cz0 + cz1) <= z_lim and (cutout_skip_fn is None or not cutout_skip_fn(uc_q, 0.5 * (cz0 + cz1))):
                stones.append(_craggy_quarry_stone(u_cur + 0.15, q_u1 - mortar_mm * 0.5, cz0 + mortar_mm * 0.45, cz1 - mortar_mm * 0.45, surf_coord, float(rng.uniform(relief_range[0] + 0.1, min(2.15, relief_range[1] + 0.1))), axis, outward_sign, rng, anchor_mm=1.8, quoin_mode=True))
            u_cur = q_u1

        if quoin_u1 and (u_limit - u_cur) > 9.0:
            qw = float(rng.uniform(10.5, 13.0)) if (r_idx % 2 == 1) else float(rng.uniform(6.4, 8.2))
            q_u0 = max(u_cur, u_limit - qw)
            uc_q = 0.5 * (q_u0 + u_limit)
            z_lim = float(skyline_fn(uc_q)) if skyline_fn else 999.0
            if 0.5 * (cz0 + cz1) <= z_lim and (cutout_skip_fn is None or not cutout_skip_fn(uc_q, 0.5 * (cz0 + cz1))):
                stones.append(_craggy_quarry_stone(q_u0 + mortar_mm * 0.5, u_limit - 0.15, cz0 + mortar_mm * 0.45, cz1 - mortar_mm * 0.45, surf_coord, float(rng.uniform(relief_range[0] + 0.1, min(2.15, relief_range[1] + 0.1))), axis, outward_sign, rng, anchor_mm=1.8, quoin_mode=True))
            u_limit = q_u0

        u, first_in_row = u_cur, True
        while u < u_limit - 2.4:
            sw = float(rng.uniform(6.2, 10.2)) if (first_in_row and r_idx % 2 == 1) else float(rng.uniform(8.0, 17.5))
            first_in_row = False
            su0, su1 = u + mortar_mm * 0.5, min(u_limit - mortar_mm * 0.5, u + sw - mortar_mm * 0.5)
            u += sw
            if su1 - su0 < 3.4 or any(jr == r_idx and not (su1 <= ja + 0.4 or su0 >= jb - 0.4) for jr, ja, jb in jumper_spans):
                continue
            uc = 0.5 * (su0 + su1)
            z_lim = float(skyline_fn(uc)) if skyline_fn else 999.0
            if 0.5 * (cz0 + cz1) > z_lim:
                continue

            if r_idx + 1 < len(courses) and ch <= 6.5 and 7.5 <= (su1 - su0) <= 14.0 and float(rng.random()) < 0.15:
                nz1 = courses[r_idx + 1][1]
                if 0.5 * (cz1 + nz1) <= z_lim and (cutout_skip_fn is None or (not cutout_skip_fn(uc, 0.5 * (cz0 + cz1)) and not cutout_skip_fn(uc, 0.5 * (cz1 + nz1)))):
                    stones.append(_craggy_quarry_stone(su0, su1, cz0 + mortar_mm * 0.45, nz1 - mortar_mm * 0.45, surf_coord, float(rng.uniform(relief_range[0] + 0.15, relief_range[1] + 0.18)), axis, outward_sign, rng, anchor_mm=1.7))
                    jumper_spans.append((r_idx + 1, su0, su1))
                    continue

            if ch >= 7.6 and (su1 - su0) <= 12.2 and cz1 <= z_lim - 2.0 and float(rng.random()) < 0.22:
                zm = cz0 + ch * float(rng.uniform(0.46, 0.54))
                for za, zb in ((cz0 + mortar_mm * 0.45, zm - mortar_mm * 0.45), (zm + mortar_mm * 0.45, cz1 - mortar_mm * 0.45)):
                    if zb - za >= 2.6 and (cutout_skip_fn is None or not cutout_skip_fn(uc, 0.5 * (za + zb))):
                        stones.append(_craggy_quarry_stone(su0, su1, za, zb, surf_coord, float(rng.uniform(relief_range[0], relief_range[1] - 0.15)), axis, outward_sign, rng, anchor_mm=1.6))
                continue

            if cutout_skip_fn is not None and cutout_skip_fn(uc, 0.5 * (cz0 + cz1)):
                continue
            if r_idx >= 2 and cz1 < z_lim - 6.0 and float(rng.random()) < missing_prob:
                stones.append(_craggy_quarry_stone(su0 + 0.5, su1 - 0.5, cz0 + 0.5, cz1 - 0.5, surf_coord, 0.55, axis, outward_sign, rng, anchor_mm=1.5))
                continue

            stones.append(_craggy_quarry_stone(su0, su1, cz0 + mortar_mm * 0.45, cz1 - mortar_mm * 0.45, surf_coord, float(rng.uniform(relief_range[0], relief_range[1])), axis, outward_sign, rng, anchor_mm=1.7))
    return batch_union(stones)


def _build_horizontal_craggy_crest_course(
    u_start: float, u_end: float, z0: float, z1: float,
    center_n: float, wall_thick: float, axis: str,
    rng: np.random.Generator, block_len_range: Tuple[float, float] = (10.0, 16.5), gap_mm: float = 0.55,
) -> mf.Manifold:
    blocks: List[mf.Manifold] = []
    if (z1 - z0) <= 1.8 or (u_end - u_start) <= 3.0:
        return mf.Manifold()
    u = u_start
    while u < u_end - 2.5:
        bl = float(rng.uniform(block_len_range[0], block_len_range[1]))
        bu0, bu1 = u + gap_mm * 0.5, min(u_end - gap_mm * 0.5, u + bl - gap_mm * 0.5)
        u += bl
        if bu1 - bu0 < 4.0:
            if u_end - bu0 >= 3.4:
                bu1 = u_end - gap_mm * 0.5
            else:
                continue
        bt = wall_thick + float(rng.uniform(-0.45, 0.65))
        n_off = float(rng.uniform(-0.3, 0.3))
        z_top = z1 + float(rng.uniform(-0.35, 0.40))
        if axis == "Y":
            blocks.append(_craggy_3d_course_block(bu0, bu1, center_n + n_off - bt * 0.5, center_n + n_off + bt * 0.5, z0, z_top, rng, ("-Y", "+Y", "-X", "+X"), relief_mm=0.78))
        else:
            blocks.append(_craggy_3d_course_block(center_n + n_off - bt * 0.5, center_n + n_off + bt * 0.5, bu0, bu1, z0, z_top, rng, ("-Y", "+Y", "-X", "+X"), relief_mm=0.78))
    return batch_union(blocks)


def _build_stepped_ruin_core_from_courses(
    u_start: float, u_end: float, courses: Sequence[Tuple[float, float]],
    skyline_fn: Callable[[float], float], n0: float, n1: float, axis: str, step_u: float = 6.0,
) -> mf.Manifold:
    parts: List[mf.Manifold] = []
    n_cols = max(2, int(round((u_end - u_start) / step_u)))
    du = (u_end - u_start) / float(n_cols)
    for c in range(n_cols):
        ua, ub = u_start + c * du, u_start + (c + 1) * du + 0.15
        z_lim = float(skyline_fn(0.5 * (ua + ub)))
        z_top = 0.0
        for cz0, cz1 in courses:
            if 0.5 * (cz0 + cz1) <= z_lim:
                z_top = cz1
        if z_top > 1.5:
            parts.append(box_xyz(ua, ub, n0, n1, 0.0, z_top - 1.0) if axis == "Y" else box_xyz(n0, n1, ua, ub, 0.0, z_top - 1.0))
    return batch_union(parts)


# ==============================================================================
# Concentric Two-Order Gothic Archivolt + TRUE Narrow Tapered Radial Keystone!
# ==============================================================================
def _craggy_concentric_voussoir(
    cfg: RuinedStoneArchConfig, side: float, theta0: float, theta1: float,
    r_in_mm: float, r_out_mm: float, y_surf: float, proud_mm: float, outward_sign: float,
    rng: np.random.Generator, anchor_mm: float = 2.2,
) -> mf.Manifold:
    nr, nt = 4, 3
    perim_ij: List[Tuple[int, int]] = []
    for ir in range(nr):
        perim_ij.append((ir, 0))
    for it in range(1, nt):
        perim_ij.append((nr - 1, it))
    for ir in range(nr - 2, -1, -1):
        perim_ij.append((ir, nt - 1))
    for it in range(nt - 2, 0, -1):
        perim_ij.append((0, it))
    m_per = len(perim_ij)

    R_in = cfg.arch_radius_mm + r_in_mm
    R_mid = cfg.arch_radius_mm + 0.5 * (r_in_mm + r_out_mm)
    dth_low = min((theta1 - theta0) * 0.42, (proud_mm * 1.25) / max(15.0, R_in))
    dth_hi = min((theta1 - theta0) * 0.16, 0.45 / max(15.0, R_mid))
    dr_in, dr_out = min((r_out_mm - r_in_mm) * 0.16, 0.46), min((r_out_mm - r_in_mm) * 0.16, 0.46)
    tf0, tf1 = (theta0 + dth_low, theta1 - dth_hi) if (theta0 + dth_low) < (theta1 - dth_hi) - 0.006 else (0.5 * (theta0 + theta1) - 0.003, 0.5 * (theta0 + theta1) + 0.003)
    rf0, rf1 = r_in_mm + dr_in, max(r_in_mm + dr_in + 1.0, r_out_mm - dr_out)
    tilt_r = float(rng.uniform(-0.15, 0.15)) * proud_mm

    grid_x = np.zeros((nt, nr), dtype=np.float64)
    grid_z = np.zeros((nt, nr), dtype=np.float64)
    grid_p = np.zeros((nt, nr), dtype=np.float64)
    for it in range(nt):
        th_f = tf0 + (it / float(nt - 1)) * (tf1 - tf0)
        for ir in range(nr):
            fr = ir / float(nr - 1)
            px, pz = _arch_pt(cfg, side, th_f, rf0 + fr * (rf1 - rf0))
            p_v = proud_mm * 0.92 + tilt_r * (2.0 * fr - 1.0) + float(rng.uniform(-0.10, 0.10)) * proud_mm
            if it == 0:
                p_v = min(p_v, proud_mm * 0.94)
            grid_x[it, ir], grid_z[it, ir], grid_p[it, ir] = px, pz, max(0.38 * proud_mm, min(1.06 * proud_mm, p_v))

    for ir in range(nr):
        for it in range(1, nt):
            grid_p[it, ir] = min(grid_p[it, ir], grid_p[it - 1, ir] + 0.70 * max(0.35, grid_z[it, ir] - grid_z[it - 1, ir]))

    def _bed_xz(ir: int, it: int) -> Tuple[float, float]:
        return _arch_pt(cfg, side, theta0 + (it / float(nt - 1)) * (theta1 - theta0), r_in_mm + (ir / float(nr - 1)) * (r_out_mm - r_in_mm))

    y_in = y_surf - outward_sign * anchor_mm
    verts: List[Tuple[float, float, float]] = []
    for ir, it in perim_ij:
        bx, bz = _bed_xz(ir, it)
        verts.append((bx, y_in, bz))
    for ir, it in perim_ij:
        bx, bz = _bed_xz(ir, it)
        verts.append((bx, y_surf, bz))
    gbase = 2 * m_per
    for it in range(nt):
        for ir in range(nr):
            verts.append((float(grid_x[it, ir]), y_surf + outward_sign * float(grid_p[it, ir]), float(grid_z[it, ir])))
    bc_x, bc_z = _arch_pt(cfg, side, 0.5 * (theta0 + theta1), 0.5 * (r_in_mm + r_out_mm))
    bc_idx = len(verts)
    verts.append((bc_x, y_in, bc_z))

    def _gi(ir: int, it: int) -> int:
        return gbase + it * nr + ir

    tris: List[Tuple[int, int, int]] = []
    for k in range(m_per):
        kn = (k + 1) % m_per
        tris.append((bc_idx, kn, k))
        tris.append((k, kn, m_per + kn))
        tris.append((k, m_per + kn, m_per + k))
        c0, c1 = _gi(*perim_ij[k]), _gi(*perim_ij[kn])
        tris.append((m_per + k, m_per + kn, c1))
        tris.append((m_per + k, c1, c0))
    for it in range(nt - 1):
        for ir in range(nr - 1):
            v00, v10, v11, v01 = _gi(ir, it), _gi(ir + 1, it), _gi(ir + 1, it + 1), _gi(ir, it + 1)
            if (ir + it) % 2 == 0:
                tris.append((v00, v10, v11))
                tris.append((v00, v11, v01))
            else:
                tris.append((v00, v10, v01))
                tris.append((v10, v11, v01))
    return _oriented_mesh_manifold(np.asarray(verts, dtype=np.float64), np.asarray(tris, dtype=np.uint32))


def _build_concentric_two_order_archivolt_and_keystone(cfg: RuinedStoneArchConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    True Concentric Two-Order Gothic Archivolt + Authentic Narrow Tapered Radial Keystone:
      - Voussoirs curve ALL THE WAY UP to `theta = 42.5 deg` (so the keystone sits tightly
        nested right between the upper wedge voussoirs — COMPLETELY ELIMINATES the giant flat
        triangular apex gable plate from R4!)
      - Returns `(archivolt_manifold, exact_extrados_trimmer_manifold)` so horizontal spandrel
        stones butt RAZOR-CLEAN against the outer extrados AND right up to the keystone cheeks!
    """
    rng = np.random.default_rng(cfg.seed + 77)
    t0 = math.radians(cfg.arch_theta_start_deg)
    t1 = math.radians(cfg.arch_theta_end_deg)
    t_span = t1 - t0
    r_extrados = 11.4
    parts: List[mf.Manifold] = []

    # Order 1: Recessed inner archivolt ring (`r = 0.0..4.6`, reaching 95.5% of apex!)
    n_in = 8
    t_in_end = t0 + t_span * 0.945
    for side in (-1.0, 1.0):
        for i in range(n_in):
            a0 = t0 + (t_in_end - t0) * (i / float(n_in)) + 0.002
            a1 = t0 + (t_in_end - t0) * ((i + 1) / float(n_in)) - 0.002
            parts.append(_craggy_concentric_voussoir(cfg, side, a0, a1, 0.0, 4.6, -cfg.wall_core_half_y_mm, float(rng.uniform(1.25, 1.48)), -1.0, rng))
            parts.append(_craggy_concentric_voussoir(cfg, side, a0, a1, 0.0, 4.6, +cfg.wall_core_half_y_mm, float(rng.uniform(1.15, 1.38)), +1.0, rng))

    # Order 2: Bold concentric outer wedge voussoirs (`r = 4.5..11.4`, reaching 93.5% of apex!)
    # Notice: right at `t_out_end`, the inner arch edge is only ~`2.4 mm` from centerline `cx`!
    n_out = 7
    t_out_end = t0 + t_span * 0.935
    weights = np.array([1.05, 0.95, 1.07, 0.93, 1.06, 0.94, 1.00], dtype=np.float64)
    cum = np.concatenate([[0.0], np.cumsum(weights) / np.sum(weights)])
    for side in (-1.0, 1.0):
        for i in range(n_out):
            a0 = t0 + (t_out_end - t0) * float(cum[i]) + 0.0025
            a1 = t0 + (t_out_end - t0) * float(cum[i + 1]) - 0.0025
            ro = r_extrados + float(rng.uniform(-0.18, 0.22))
            parts.append(_craggy_concentric_voussoir(cfg, side, a0, a1, 4.45, ro, -cfg.wall_core_half_y_mm, float(rng.uniform(2.38, 2.75)), -1.0, rng))
            parts.append(_craggy_concentric_voussoir(cfg, side, a0, a1, 4.45, ro, +cfg.wall_core_half_y_mm, float(rng.uniform(2.15, 2.48)), +1.0, rng))

    # TRUE PROUD TAPERED RADIAL GOTHIC KEYSTONE (`5.4 mm` narrow base -> `10.6 mm` flared top!)
    # Nested tightly between the top pair of Order-2 voussoirs, rising cleanly `+1.8 mm` proud
    # above the extrados curve with crisp beveled stone shoulders & weathered flat top!
    cx = cfg.arch_center_x_mm
    z_ap = cfg.arch_apex_z_mm
    z_ks_top = z_ap + 14.0  # Just +2.0 mm above the outer extrados apex (~86.4 mm)!
    hw_bot = 2.7
    hw_top = 5.4

    # Clean tapered radial wedge polygon (exact flush apex bottom!)
    ks_bed = [
        (cx, z_ap),
        (cx + hw_bot, z_ap - 2.3),
        (cx + hw_top, z_ks_top),
        (cx - hw_top, z_ks_top),
        (cx - hw_bot, z_ap - 2.3),
    ]
    ks_core = extrude_xz_profile(ks_bed, -cfg.wall_core_half_y_mm - 0.4, cfg.wall_core_half_y_mm + 0.4)
    ks_parts: List[mf.Manifold] = [ks_core]

    for out_sign, proud_k in ((-1.0, 3.25), (+1.0, 2.85)):
        y_surf = out_sign * cfg.wall_core_half_y_mm
        dz_up = proud_k * 1.24  # Exact 38.9 deg lower chevron bevel!
        # Subtle recessed inner bevel tier + proud outer tapered keystone face
        ks_face = [
            (cx, z_ap + dz_up),
            (cx + hw_bot - 0.25, z_ap - 2.3 + dz_up * 0.96),
            (cx + hw_top - 0.65, z_ks_top - 0.65),
            (cx - hw_top + 0.65, z_ks_top - 0.65),
            (cx - hw_bot + 0.25, z_ap - 2.3 + dz_up * 0.96),
        ]
        r_in = np.asarray([(x, y_surf - out_sign * 2.4, z) for x, z in ks_bed], dtype=np.float64)
        r_bed = np.asarray([(x, y_surf, z) for x, z in ks_bed], dtype=np.float64)
        r_face = np.asarray([(x, y_surf + out_sign * proud_k, z) for x, z in ks_face], dtype=np.float64)
        ks_parts.append(loft_rings_manifold([r_in, r_bed, r_face], cap_start=True, cap_end=True))

    # Subtle stepped keystone crown molding cap (`+0.5 mm` proud at top of keystone, `38 deg` bevel!)
    ks_cap = chamfered_z_prism(hw_top * 2.0 + 1.0, cfg.wall_core_half_y_mm * 2.0 + 6.8, 2.2, ch_xy=0.55, ch_bot=1.1, ch_top=0.65).translate([cx, 0.0, z_ks_top - 2.2])
    keystone = batch_union([*ks_parts, ks_cap])
    parts.append(keystone)

    # Exact Extrados Trimmer (clips horizontal spandrel stones tightly to the curved outer voussoir
    # arc AND tightly around the `10.8 mm` radial keystone — ZERO giant triangular apex hole!)
    hy_t = cfg.wall_core_half_y_mm + 10.0
    trim_pts: List[Tuple[float, float]] = [
        _arch_pt(cfg, -1.0, t0, r_extrados + 0.35),
        _arch_pt(cfg, +1.0, t0, r_extrados + 0.35),
    ]
    for i in range(1, 18):
        trim_pts.append(_arch_pt(cfg, +1.0, t0 + (t_out_end - t0) * (i / 17.0), r_extrados + 0.35))
    trim_pts.extend([
        (cx + hw_top + 0.25, z_ks_top + 0.2),
        (cx - hw_top - 0.25, z_ks_top + 0.2),
    ])
    for i in range(17, 0, -1):
        trim_pts.append(_arch_pt(cfg, -1.0, t0 + (t_out_end - t0) * (i / 17.0), r_extrados + 0.35))
    extrados_trimmer = extrude_xz_profile(trim_pts, -hy_t, hy_t) ^ box_xyz(-60.0, 40.0, -hy_t, hy_t, cfg.arch_spring_z_mm - 0.1, 105.0)

    return batch_union(parts), extrados_trimmer


# ==============================================================================
# X+Y Staggered Gothic Base Plinths, Individually Weathered Corbels & Hero Props
# ==============================================================================
def _build_staggered_gothic_base_plinth(
    x0: float, x1: float, y0: float, y1: float, z_top: float,
    arch_trim_x: Optional[Tuple[float, float]] = None, seed: int = 1,
) -> mf.Manifold:
    """
    True Staggered Running-Bond 3-Tier Gothic Base Plinth coursed on BOTH X and Y faces!
    Kills long smooth unbroken horizontal bars on side/rear elevations (`side_elev`, `rear_shrine_34`)!
    """
    rng = np.random.default_rng(seed)
    w, d = x1 - x0, y1 - y0
    xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    tiers = [
        (0.0, 6.8, 4.4, 0.0),
        (6.3, 11.2, 3.0, 0.48),
        (10.7, z_top, 1.7, 0.22),
    ]
    parts: List[mf.Manifold] = []
    for tz0, tz1, ex, sh_frac in tiers:
        tw, td = w + 2.0 * ex, d + 2.0 * ex
        # Inner core slightly inset (`0.6 mm`) so discrete staggered exterior plinth stones show crisp block seams on ALL 4 sides!
        parts.append(chamfered_z_prism(max(2.0, tw - 1.2), max(2.0, td - 1.2), tz1 - tz0, ch_xy=0.8, ch_top=1.1).translate([xc, yc, tz0]))

        # Staggered plinth stone blocks along X (Front -Y and Rear +Y faces!)
        bx_min, bx_max = x0 - ex, x1 + ex
        bw_x = max(9.0, min(13.5, tw / max(2.0, round(tw / 11.5))))
        u = bx_min - sh_frac * bw_x
        while u < bx_max - 1.5:
            bw = bw_x * float(rng.uniform(0.86, 1.14))
            ba, bb = max(bx_min, u + 0.30), min(bx_max, u + bw - 0.30)
            u += bw
            if bb - ba >= 3.0:
                parts.append(chamfered_z_prism(bb - ba, td + float(rng.uniform(-0.22, 0.28)), tz1 - tz0, ch_xy=0.60, ch_top=1.25).translate([0.5 * (ba + bb), yc, tz0]))

        # Staggered plinth stone blocks along Y (Side +X and -X faces -> kills smooth side plinth bars!)
        by_min, by_max = y0 - ex, y1 + ex
        bw_y = max(9.0, min(13.5, td / max(2.0, round(td / 11.5))))
        v = by_min - ((sh_frac + 0.35) % 1.0) * bw_y
        while v < by_max - 1.5:
            bv = bw_y * float(rng.uniform(0.86, 1.14))
            va, vb = max(by_min, v + 0.30), min(by_max, v + bv - 0.30)
            v += bv
            if vb - va >= 3.0:
                parts.append(chamfered_z_prism(tw + float(rng.uniform(-0.22, 0.28)), vb - va, tz1 - tz0, ch_xy=0.60, ch_top=1.25).translate([xc, 0.5 * (va + vb), tz0]))

    plinth = batch_union(parts)
    if arch_trim_x is not None:
        plinth = plinth ^ box_xyz(arch_trim_x[0], arch_trim_x[1], y0 - 7.0, y1 + 7.0, 0.0, z_top + 2.0)
    return plinth


def _build_weathered_stepped_impost(
    x0: float, x1: float, y0: float, y1: float, z_top: float, inward_side: float,
) -> mf.Manifold:
    w, d = x1 - x0, y1 - y0
    xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    t1 = chamfered_z_prism(w + 2.2, d + 2.8, 2.2, ch_xy=0.7, ch_bot=1.5, ch_top=0.35).translate([xc, yc, z_top - 6.2])
    t2 = chamfered_z_prism(w + 3.8, d + 4.8, 2.3, ch_xy=0.8, ch_bot=1.5, ch_top=0.35).translate([xc, yc, z_top - 4.2])
    t3 = chamfered_z_prism(w + 5.2, d + 6.6, 2.3, ch_xy=0.9, ch_bot=1.5, ch_top=0.55).translate([xc, yc, z_top - 2.3])
    cap = batch_union([t1, t2, t3])
    if inward_side > 0:
        return cap ^ box_xyz(x0 - 5.0, x1 + 1.1, y0 - 5.0, y1 + 5.0, z_top - 7.5, z_top + 1.5)
    return cap ^ box_xyz(x0 - 1.1, x1 + 5.0, y0 - 5.0, y1 + 5.0, z_top - 7.5, z_top + 1.5)


def _build_discrete_corbel_stringcourse(
    bx0: float, bx1: float, by0: float, by1: float, z0: float, z_top: float, rng: np.random.Generator,
) -> mf.Manifold:
    """
    Individually Weathered Medieval Corbel-Table Stringcourse (`<= 37 deg` support-free!):
      - Each spaced corbel bracket has subtle individual width, depth, and height wear
        (kills identical mechanical peg repetition in Panel 6!), topped by segmented fractured slabs!
    """
    b_w, b_d = bx1 - bx0, by1 - by0
    b_cx, b_cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    parts: List[mf.Manifold] = [
        chamfered_z_prism(b_w + 2.2, b_d + 2.2, 3.0, ch_xy=0.8, ch_bot=1.5, ch_top=0.35).translate([b_cx, b_cy, z0 + 1.6]),
    ]

    def _corbel_y(cx_b: float, y_wall: float, out_s: float) -> mf.Manifold:
        cw = float(rng.uniform(3.5, 4.3))
        dz_v = float(rng.uniform(-0.35, 0.30))
        out_v = float(rng.uniform(-0.20, 0.25))
        s1 = chamfered_z_prism(cw, 4.0 + out_v, 3.6, ch_xy=0.45, ch_bot=2.1, ch_top=0.3).translate([cx_b, y_wall + out_s * 0.9, z0 - 2.2 + dz_v])
        s2 = chamfered_z_prism(cw + 0.3, 5.4 + out_v, 3.4, ch_xy=0.50, ch_bot=2.2, ch_top=0.3).translate([cx_b, y_wall + out_s * (1.85 + out_v * 0.5), z0 + 1.1 + dz_v * 0.5])
        return batch_union([s1, s2])

    def _corbel_x(cy_b: float, x_wall: float, out_s: float) -> mf.Manifold:
        cw = float(rng.uniform(3.5, 4.3))
        dz_v = float(rng.uniform(-0.35, 0.30))
        out_v = float(rng.uniform(-0.20, 0.25))
        s1 = chamfered_z_prism(4.0 + out_v, cw, 3.6, ch_xy=0.45, ch_bot=2.1, ch_top=0.3).translate([x_wall + out_s * 0.9, cy_b, z0 - 2.2 + dz_v])
        s2 = chamfered_z_prism(5.4 + out_v, cw + 0.3, 3.4, ch_xy=0.50, ch_bot=2.2, ch_top=0.3).translate([x_wall + out_s * (1.85 + out_v * 0.5), cy_b, z0 + 1.1 + dz_v * 0.5])
        return batch_union([s1, s2])

    for cx_b in np.linspace(bx0 + 3.2, bx1 - 3.2, 5):
        parts.append(_corbel_y(float(cx_b) + float(rng.uniform(-0.3, 0.3)), by0, -1.0))
        parts.append(_corbel_y(float(cx_b) + float(rng.uniform(-0.3, 0.3)), by1, +1.0))
    for cy_b in np.linspace(by0 + 2.8, by1 - 2.8, 3):
        parts.append(_corbel_x(float(cy_b) + float(rng.uniform(-0.3, 0.3)), bx1, +1.0))

    slab_xs = [bx0 - 2.6, 18.8, 31.6, bx1 + 2.8]
    for k in range(len(slab_xs) - 1):
        xa, xb = slab_xs[k] + 0.32, slab_xs[k + 1] - 0.32
        dh = float(rng.uniform(-0.22, 0.25))
        slab = chamfered_z_prism(xb - xa, b_d + 6.4 + float(rng.uniform(-0.35, 0.35)), (z_top - (z0 + 3.8)) + dh, ch_xy=0.65, ch_bot=1.8, ch_top=0.65).translate([0.5 * (xa + xb), b_cy, z0 + 3.8])
        parts.append(slab)
    return batch_union(parts)


def _build_forged_iron_gate_pintle(
    jamb_x: float, outward_x_sign: float, y_center: float, z_center: float, y_front_wrap: float, bent_strap: bool = False,
) -> mf.Manifold:
    s = outward_x_sign
    parts: List[mf.Manifold] = []
    plate_in = chamfered_z_prism(2.8, 7.6, 8.8, ch_xy=0.5, ch_bot=1.4, ch_top=0.5).translate([jamb_x - s * 0.35, y_center, z_center - 4.4])
    front_len = 5.4
    front_strap = chamfered_z_prism(front_len, 2.6, 4.4, ch_xy=0.45, ch_bot=1.5, ch_top=0.5).translate([jamb_x - s * (front_len * 0.5 - 0.8), y_front_wrap - 0.5, z_center - 2.2])
    rivet = mf.Manifold.cylinder(1.5, 0.95, 0.72, 6).rotate([90.0, 0.0, 0.0]).translate([jamb_x - s * 3.0, y_front_wrap - 1.5, z_center])
    parts.extend([plate_in, front_strap, rivet])

    x_pin = jamb_x + s * 1.45
    corb_xz = [(jamb_x - s * 2.2, z_center - 4.4), (jamb_x + s * 0.3, z_center - 4.4), (jamb_x + s * 2.15, z_center - 1.0), (jamb_x + s * 2.15, z_center + 0.7), (jamb_x - s * 2.2, z_center + 0.7)]
    parts.append(extrude_xz_profile(corb_xz, y_center - 1.7, y_center + 1.7))
    parts.append(mf.Manifold.cylinder(5.2, 1.15, 1.02, 12).translate([x_pin, y_center, z_center - 0.6]))
    parts.append(mf.Manifold.cylinder(2.4, 1.75, 1.65, 14).translate([x_pin, y_center, z_center + 0.5]))
    if bent_strap:
        parts.append(chamfered_z_prism(1.5, 5.2, 2.4, ch_xy=0.35, ch_bot=1.1, ch_top=0.4).rotate([0.0, 0.0, -18.0]).translate([x_pin, y_center + 2.8, z_center + 0.5]))
    return batch_union(parts)


def _build_hero_tabletop_grimdark_skull(radius: float = 3.45) -> mf.Manifold:
    r = float(radius)
    cran = mf.Manifold.sphere(r * 0.96, 26).scale([0.88, 1.04, 1.02]).translate([0.0, r * 0.14, r * 0.32])
    brow = chamfered_z_prism(r * 1.48, r * 0.78, r * 0.34, ch_xy=r * 0.18, ch_bot=r * 0.16, ch_top=r * 0.14).translate([0.0, -r * 0.56, r * 0.34])
    cheeks = [mf.Manifold.sphere(r * 0.38, 16).scale([1.05, 0.95, 0.80]).translate([sx * r * 0.54, -r * 0.56, -r * 0.10]) for sx in (-1.0, 1.0)]
    maxilla = chamfered_z_prism(r * 0.92, r * 1.10, r * 0.76, ch_xy=r * 0.16, ch_bot=r * 0.24).translate([0.0, -r * 0.26, -r * 0.72])
    pedestal = mf.Manifold.cylinder(r * 0.85, r * 0.72, r * 0.58, 16).translate([0.0, r * 0.10, -r * 1.25])
    teeth = [mf.Manifold.cylinder(r * 0.42, r * 0.14, r * 0.12, 10).translate([tx * r * 0.24, -r * 0.76, -r * 0.72]) for tx in (-1.5, -0.5, 0.5, 1.5)]
    skull = batch_union([cran, brow, *cheeks, maxilla, pedestal, *teeth])

    cutters: List[mf.Manifold] = []
    for sx in (-1.0, 1.0):
        cutters.append(mf.Manifold.cylinder(r * 1.20, r * 0.37, r * 0.22, 18).scale([1.08, 1.0, 0.92]).rotate([90.0, 0.0, sx * -12.0]).translate([sx * r * 0.38, -r * 0.20, r * 0.08]))
        cutters.append(mf.Manifold.sphere(r * 0.32, 14).translate([sx * r * 0.86, -r * 0.22, -r * 0.18]))
    cutters.append(extrude_xz_profile([(-r * 0.19, -r * 0.42), (r * 0.19, -r * 0.42), (0.0, -r * 0.02)], -r * 1.35, -r * 0.24))
    for tx in (-1.0, 0.0, 1.0):
        cutters.append(box_xyz(tx * r * 0.24 - 0.22, tx * r * 0.24 + 0.22, -r * 1.2, -r * 0.68, -r * 0.78, -r * 0.32))
    cutters.append(box_xyz(-0.28, 0.28, -r * 1.1, r * 0.2, -r * 0.1, r * 0.95).rotate([0.0, 26.0, 0.0]).translate([r * 0.28, -r * 0.40, r * 0.62]))
    return batch_diff(skull, cutters)


def _build_drippy_melted_candles(scale: float = 1.0, three_candles: bool = True) -> mf.Manifold:
    """
    Exaggerated Tabletop-Legible Slanted-Rim Drippy Melted Tallow Pillar Candles:
      - Bold asymmetric angled/slumped melted tops (`15 deg` slant + deep dished wax pool!),
        chunky bulging melted rim collars, bold stepped teardrop wax drips (`<= 38 deg` support-free!)
        and thick lobate melted wax puddle base!
    """
    s = float(scale)

    def _one_candle(r: float, h: float, slant_deg: float, drips: Sequence[Tuple[float, float]]) -> mf.Manifold:
        body = mf.Manifold.cylinder(h + 1.2 * s, r * 1.12, r * 0.94, 16)
        # Angled slump cut across top rim + deep dished concave wax pool!
        slant_cut = box_xyz(-r * 3, r * 3, -r * 3, r * 3, 0.0, 6.0 * s).rotate([slant_deg, slant_deg * 0.5, 0.0]).translate([0.0, 0.0, h])
        dish = mf.Manifold.sphere(r * 0.88, 14).scale([1.0, 1.0, 0.72]).translate([0.0, 0.0, h - 0.05 * s])
        body = batch_diff(body, [slant_cut, dish])
        c_parts: List[mf.Manifold] = [body]
        # Bold bulging melted wax rim beads & prominent vertical teardrop drips!
        for ang_deg, drip_h in drips:
            rad = math.radians(ang_deg)
            dx, dy = (r * 0.96) * math.cos(rad), (r * 0.96) * math.sin(rad)
            z_rim = h - 0.35 * s - r * math.sin(math.radians(slant_deg)) * math.sin(rad)
            dh = min(z_rim * 0.82, drip_h)
            z0 = max(0.2 * s, z_rim - dh)
            # Chunky 38-deg tapered teardrop wax bead running down candle flank
            c_parts.append(mf.Manifold.cylinder(dh * 0.42, r * 0.16, r * 0.52, 10).translate([dx, dy, z0]))
            c_parts.append(mf.Manifold.cylinder(dh * 0.60, r * 0.52, r * 0.38, 10).translate([dx, dy, z0 + dh * 0.38]))
            c_parts.append(mf.Manifold.sphere(r * 0.46, 10).translate([dx, dy, z_rim - 0.1 * s]))
        c_parts.append(mf.Manifold.cylinder(1.8 * s, 0.50 * s, 0.26 * s, 8).translate([0.0, 0.0, h - 0.75 * s]))
        return batch_union(c_parts)

    parts: List[mf.Manifold] = [
        mf.Manifold.cylinder(2.9 * s, 5.0 * s, 3.8 * s, 16).translate([0.0, 0.0, -1.7 * s]),
        mf.Manifold.cylinder(2.6 * s, 3.5 * s, 2.5 * s, 14).translate([2.3 * s, -0.9 * s, -1.7 * s]),
        mf.Manifold.cylinder(2.4 * s, 3.0 * s, 2.1 * s, 14).translate([-2.0 * s, 1.3 * s, -1.7 * s]),
        _one_candle(2.05 * s, 10.8 * s, 14.0, [(-35, 6.4 * s), (45, 4.6 * s), (-125, 5.2 * s), (135, 3.6 * s)]).translate([-1.3 * s, 0.4 * s, 0.3 * s]),
        _one_candle(1.75 * s, 7.0 * s, -16.0, [(-75, 4.2 * s), (15, 3.2 * s), (140, 3.6 * s)]).translate([2.0 * s, -0.7 * s, 0.3 * s]),
    ]
    if three_candles:
        parts.append(_one_candle(1.55 * s, 4.2 * s, 12.0, [(-110, 2.6 * s), (65, 2.2 * s)]).translate([0.3 * s, 2.3 * s, 0.3 * s]))
    return batch_union(parts)


def _build_curved_fallen_arch_voussoir(
    arc_len: float, r_depth: float, thick: float, rng: np.random.Generator,
) -> mf.Manifold:
    """
    Unmistakable Curved & Tapered Fallen Medieval Arch Voussoir Stone:
      - Genuine curved intrados bottom arc + wider curved extrados top arc + trapezoidal wedge
        end faces (immediately recognizable as a collapsed stone from the broken archway!).
      - Sunk cleanly below Z = 0 and sliced flat so it prints 100% support-free!
    """
    R_in = 32.0
    R_out = R_in + r_depth
    half_ang = 0.5 * (arc_len / R_in)
    n_arc = 7
    angs = np.linspace(-half_ang, half_ang, n_arc)
    # Build curved wedge polygon in XY centered near origin
    pts_xy: List[Tuple[float, float]] = []
    r_mid = 0.5 * (R_in + R_out)
    for a in angs:
        pts_xy.append((R_in * math.sin(a), R_in * math.cos(a) - r_mid))
    for a in reversed(angs):
        pts_xy.append((R_out * math.sin(a), R_out * math.cos(a) - r_mid))
    cs = mf.CrossSection([ensure_ccw(pts_xy)])
    cs_top = cs.offset(-0.75, mf.JoinType.Miter)
    # Extrude deep below Z = 0 (`-5.5 mm`) + crisp chamfered top cap -> zero hovering underside!
    body = mf.Manifold.extrude(cs, thick + 4.8).translate([0.0, 0.0, -5.5])
    cap = mf.Manifold.extrude(cs_top, 0.85).translate([0.0, 0.0, thick - 0.75])
    v = batch_union([body, cap])
    # Subtle weathered fracture bevel on one corner
    nick = box_xyz(-3.6, 3.6, -6.0, 6.0, thick - 2.2, thick + 3.0).rotate([14.0, -30.0, float(rng.uniform(-20, 20))]).translate([arc_len * 0.42, 0.0, 0.0])
    return v - nick


def _build_angular_masonry_rubble_pile(width: float, depth: float, max_h: float, n_blocks: int, seed: int) -> mf.Manifold:
    """Rich cascading angular fractured masonry collapse pile seated dead-flat on Z = 0."""
    rng = np.random.default_rng(seed)
    parts: List[mf.Manifold] = []
    n_p = 10
    angs = np.linspace(0.0, 2.0 * math.pi, n_p, endpoint=False)
    r_bot, r_top = [], []
    scree_h = max(3.2, max_h * 0.28)
    for a in angs:
        rm = float(rng.uniform(0.82, 1.06))
        rx, ry = (width * 0.5) * rm * math.cos(a), (depth * 0.5) * rm * math.sin(a)
        r_bot.append((rx, ry, -2.0))
        r_top.append((rx * 0.72, ry * 0.72, scree_h))
    parts.append(loft_rings_manifold([np.asarray(r_bot), np.asarray(r_top)], cap_start=True, cap_end=True))

    for i in range(n_blocks):
        frac = float(rng.uniform(0.0, 1.0))
        ang_p = float(rng.uniform(0.0, 2.0 * math.pi))
        rad = math.sqrt(frac)
        px, py = rad * (width * 0.40) * math.cos(ang_p), rad * (depth * 0.40) * math.sin(ang_p)
        h_loc = max(4.6, max_h * (1.06 - 0.48 * rad))
        if i % 3 == 0:
            bw, bd, bh = float(rng.uniform(9.2, 14.5)), float(rng.uniform(5.8, 8.6)), float(rng.uniform(5.2, max(5.6, min(10.0, h_loc))))
        else:
            bw, bd, bh = float(rng.uniform(5.5, 9.8)), float(rng.uniform(4.4, 7.2)), float(rng.uniform(4.0, max(4.4, min(7.8, h_loc))))
        st = chamfered_z_prism(bw, bd, bh + 6.0, ch_xy=0.40, ch_top=0.52)
        if float(rng.random()) < 0.60:
            st = st - box_xyz(-bw, bw, -bd, bd, bh + 1.0, bh + 9.0).rotate([float(rng.uniform(-18, 18)), float(rng.uniform(-24, 24)), 0.0])
        st = st.rotate([float(rng.uniform(-16, 16)), float(rng.uniform(-16, 16)), float(rng.uniform(0, 180))])
        st = st.translate([px, py, -4.5 + (1.0 - rad) * 1.8])
        parts.append(st)
    return clamp_z0_flat(slice_above_z(batch_union(parts), 0.0))


# ==============================================================================
# Master Builder: Forgotten Fieldstone Gateway Arch (Kit K09 — Round 5)
# ==============================================================================
def build_ruined_medieval_stone_arch(
    cfg: Optional[RuinedStoneArchConfig] = None,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    cfg = cfg or RuinedStoneArchConfig()
    rng = np.random.default_rng(cfg.seed)
    hy = cfg.wall_core_half_y_mm
    stone_parts: List[mf.Manifold] = []
    crisp_props: List[mf.Manifold] = []

    courses_main = _generate_horizontal_courses(15.6, 98.0, seed=cfg.seed + 1, heavy_foundation_z=30.0)
    courses_stub = _generate_horizontal_courses(7.5, 50.0, seed=cfg.seed + 2, heavy_foundation_z=20.0)
    courses_ret = _generate_horizontal_courses(10.8, 92.0, seed=cfg.seed + 3, heavy_foundation_z=28.0)

    # --------------------------------------------------------------------------
    # 1. CLEAN GROUNDED BASE VERGE & CRISP FLAT FLAGSTONE THRESHOLD (Z = 0..2.6 mm)
    # --------------------------------------------------------------------------
    verge_xy = [
        (-62.5, -16.5), (-54.0, -24.5), (-40.0, -25.0), (-31.0, -21.0),
        (-22.5, -21.5), (-11.0, -20.5), (1.5, -21.0), (13.5, -18.0),
        (26.0, -14.5), (41.5, -14.0), (53.5, -11.5), (60.5, -4.5),
        (60.0, 8.5), (49.5, 14.0), (48.5, 29.0), (48.5, 45.0),
        (39.0, 51.0), (25.0, 49.0), (18.0, 39.5), (16.5, 27.5),
        (13.8, 19.5), (2.0, 21.0), (-12.5, 19.8), (-26.5, 20.8),
        (-37.5, 16.5), (-49.5, 12.0), (-61.5, 6.0),
    ]
    cs_verge = mf.CrossSection([ensure_ccw(verge_xy)])
    cs_verge_top = cs_verge.offset(-1.6, mf.JoinType.Miter)
    verge_clip = mf.Manifold.extrude(cs_verge, 36.0)

    crisp_props.append(mf.Manifold.extrude(cs_verge, 1.20))
    crisp_props.append(mf.Manifold.extrude(cs_verge_top, 0.55).translate([0.0, 0.0, 1.15]))

    # Deeply beveled irregular flagstones (`1.2 mm` crisp stone seams, dead-flat `Z = 2.60 mm` tops!)
    flag_specs = [
        (-28.0, -15.8, -18.6, -10.6), (-14.4, -1.6, -19.2, -10.8), (-0.2, 10.4, -18.2, -10.4),
        (-31.2, -19.2, -9.3, -0.9), (-17.8, -5.2, -9.4, -0.8), (-3.8, 9.8, -9.2, -0.9),
        (-31.0, -15.6, 0.5, 9.1), (-14.2, -2.6, 0.6, 8.9), (-1.2, 10.0, 0.5, 9.3),
        (-29.5, -17.6, 10.5, 18.4), (-16.2, -3.6, 10.5, 18.8), (-2.2, 11.0, 10.6, 18.4),
        (12.6, 26.6, 12.2, 20.2), (15.5, 27.4, 21.6, 29.6), (18.2, 27.8, 31.0, 37.8),
    ]
    flagstones = [
        chamfered_z_prism(fx1 - fx0, fy1 - fy0, 1.65, ch_xy=float(rng.uniform(0.75, 1.35)), ch_top=0.58).translate([0.5 * (fx0 + fx1), 0.5 * (fy0 + fy1), cfg.threshold_z_mm - 1.65])
        for fx0, fx1, fy0, fy1 in flag_specs
    ]
    thresh_core = chamfered_z_prism(48.0, 40.0, 2.00, ch_xy=3.0, ch_top=0.45).translate([cfg.arch_center_x_mm, 0.0, 0.0])
    crisp_props.append(slice_above_z(batch_union([thresh_core, *flagstones]) ^ verge_clip, 0.0))

    # --------------------------------------------------------------------------
    # 2. MAIN ARCHWAY WALL + CONCENTRIC TWO-ORDER ARCH + TRUE RADIAL KEYSTONE!
    # --------------------------------------------------------------------------
    left_x0 = cfg.left_pier_x0_mm
    left_x1 = cfg.arch_center_x_mm - cfg.arch_half_w_mm      # -31.8
    right_jamb_x0 = cfg.arch_center_x_mm + cfg.arch_half_w_mm # +9.8

    def skyline_main(x: float) -> float:
        if x < -40.5:
            return 84.5
        if x < -31.5:
            return 90.5
        if x < -17.0:
            return 93.5
        if x < -3.0:
            return 95.8
        return 97.2

    main_core = _build_stepped_ruin_core_from_courses(left_x0, 11.5, courses_main, skyline_main, -hy, hy, axis="Y", step_u=6.0)
    main_core = batch_union([main_core, box_xyz(left_x0, left_x1 + 0.5, -hy, hy, 0.0, 39.0), box_xyz(right_jamb_x0 - 0.5, 11.5, -hy, hy, 0.0, 39.0)])

    arch_cut_poly = _arch_polygon_xz(cfg, radial_offset_mm=0.0, z_bottom=-3.0, n_arc=22)
    arch_cutter = extrude_xz_profile(arch_cut_poly, -hy - 14.0, hy + 14.0)

    # Exact concentric two-order archivolt + true narrow radial keystone + exact extrados trimmer!
    archivolt, extrados_trimmer = _build_concentric_two_order_archivolt_and_keystone(cfg)

    left_plinth = _build_staggered_gothic_base_plinth(left_x0, left_x1, -hy, hy, 15.6, arch_trim_x=(left_x0 - 6.0, left_x1 + 0.2), seed=cfg.seed + 10)
    left_impost = _build_weathered_stepped_impost(left_x0 - 0.4, left_x1, -hy, hy, cfg.arch_spring_z_mm, inward_side=+1.0)
    right_impost = _build_weathered_stepped_impost(right_jamb_x0, right_jamb_x0 + 16.0, -hy, hy, cfg.arch_spring_z_mm, inward_side=-1.0)

    def _skip_impost_only(u: float, z: float) -> bool:
        return (left_x0 - 1.0 <= u <= left_x1 + 1.0 or right_jamb_x0 - 1.0 <= u <= right_jamb_x0 + 16.0) and (cfg.arch_spring_z_mm - 6.3 <= z <= cfg.arch_spring_z_mm + 0.3)

    main_stones_front = _build_craggy_limestone_face(left_x0, 11.5, courses_main, -hy, "Y", -1.0, skyline_fn=skyline_main, cutout_skip_fn=_skip_impost_only, quoin_u0=True, quoin_u1=False, relief_range=(1.40, 2.25), mortar_mm=0.44, seed=cfg.seed + 11)
    main_stones_rear = _build_craggy_limestone_face(left_x0, 11.5, courses_main, +hy, "Y", +1.0, skyline_fn=skyline_main, cutout_skip_fn=_skip_impost_only, quoin_u0=True, quoin_u1=False, relief_range=(1.35, 2.20), mortar_mm=0.44, seed=cfg.seed + 12)
    main_stones_trimmed = batch_diff(batch_union([main_stones_front, main_stones_rear]), [extrados_trimmer, arch_cutter])

    left_end_stones = _build_craggy_limestone_face(-hy + 0.4, hy - 0.4, courses_main, left_x0, "X", -1.0, skyline_fn=lambda y: 84.5, quoin_u0=True, quoin_u1=True, relief_range=(1.30, 2.05), mortar_mm=0.44, seed=cfg.seed + 13)
    courses_jamb = _generate_horizontal_courses(15.6, cfg.arch_spring_z_mm - 6.2, seed=cfg.seed + 14, heavy_foundation_z=24.0)
    jamb_l_stones = _build_craggy_limestone_face(-hy + 0.3, hy - 0.3, courses_jamb, left_x1 - 0.7, "X", +1.0, relief_range=(0.55, 0.88), mortar_mm=0.44, seed=cfg.seed + 15)
    jamb_r_stones = _build_craggy_limestone_face(-hy + 0.3, hy - 0.3, courses_jamb, right_jamb_x0 + 0.7, "X", -1.0, relief_range=(0.55, 0.88), mortar_mm=0.44, seed=cfg.seed + 16)

    main_top_blocks = batch_union([
        _build_horizontal_craggy_crest_course(left_x0 - 0.4, -40.2, 78.4, 84.8, 0.0, hy * 2.0 + 2.4, "Y", rng, (6.0, 9.0)),
        _build_horizontal_craggy_crest_course(-40.4, -31.2, 84.2, 90.8, 0.0, hy * 2.0 + 2.6, "Y", rng, (9.0, 12.0)),
        _build_horizontal_craggy_crest_course(-31.4, -17.2, 87.8, 93.8, 0.0, hy * 2.0 + 2.4, "Y", rng, (11.0, 15.0)),
        _build_horizontal_craggy_crest_course(-17.4, -3.2, 89.8, 96.0, 0.0, hy * 2.0 + 2.6, "Y", rng, (11.0, 15.0)),
        _build_horizontal_craggy_crest_course(-3.4, 11.2, 91.2, 97.4, 0.0, hy * 2.0 + 2.6, "Y", rng, (11.0, 15.0)),
    ])

    main_wall_raw = batch_union([
        main_core, left_plinth, left_impost, right_impost,
        main_stones_trimmed, left_end_stones, jamb_l_stones, jamb_r_stones,
        main_top_blocks, archivolt,
    ])

    # Crisp Deep SQUARE Medieval Draw-Bar Lock Socket on LEFT VERTICAL JAMB (`Z = 22.8..28.4 mm`)
    db_z0, db_z1, db_y0, db_y1 = 22.8, 28.4, -3.4, 2.2
    r_db_mouth = np.asarray([(left_x1 + 2.5, db_y0, db_z0), (left_x1 + 2.5, db_y1, db_z0), (left_x1 + 2.5, db_y1, db_z1), (left_x1 + 2.5, db_y0, db_z1)], dtype=np.float64)
    r_db_surf = np.asarray([(left_x1, db_y0, db_z0), (left_x1, db_y1, db_z0), (left_x1, db_y1, db_z1), (left_x1, db_y0, db_z1)], dtype=np.float64)
    r_db_back = np.asarray([(left_x1 - 5.8, db_y0 + 0.5, db_z0), (left_x1 - 5.8, db_y1 - 0.5, db_z0), (left_x1 - 5.8, db_y1 - 0.5, db_z0 + 1.4), (left_x1 - 5.8, db_y0 + 0.5, db_z0 + 1.4)], dtype=np.float64)
    drawbar_cut = loft_rings_manifold([r_db_mouth, r_db_surf, r_db_back], cap_start=True, cap_end=True)

    stone_parts.append(batch_diff(main_wall_raw, [arch_cutter, drawbar_cut]))

    # Bold Forged Iron Gate-Hinge Pintles (un-displaced sharp metal!)
    crisp_props.append(_build_forged_iron_gate_pintle(right_jamb_x0, -1.0, y_center=-1.4, z_center=19.2, y_front_wrap=-hy - 1.4, bent_strap=False))
    crisp_props.append(_build_forged_iron_gate_pintle(right_jamb_x0, -1.0, y_center=-1.4, z_center=29.8, y_front_wrap=-hy - 1.4, bent_strap=True))

    # --------------------------------------------------------------------------
    # 3. LEFT SHATTERED RETURN STUB + HERO SKULL & BOLD DRIPPY CANDLES + CASCADING RUBBLE!
    # --------------------------------------------------------------------------
    stub_x0, stub_x1 = -56.2, left_x0 + 2.0
    stub_y0, stub_y1 = -18.5, 4.8
    stub_core = batch_union([
        box_xyz(stub_x0, stub_x1, -6.2, stub_y1, 0.0, 45.0),
        box_xyz(stub_x0, -44.2, stub_y0, -5.8, 0.0, 33.5),
        _build_staggered_gothic_base_plinth(stub_x0, -44.2, stub_y0, stub_y1, 8.2, seed=cfg.seed + 20),
    ])
    stub_sf_f = _build_craggy_limestone_face(stub_x0, -44.2, courses_stub, -6.2, "Y", -1.0, skyline_fn=lambda x: 35.5 if x < -49.0 else 46.5, quoin_u0=True, relief_range=(1.30, 2.15), mortar_mm=0.44, seed=cfg.seed + 21)
    stub_sf_b = _build_craggy_limestone_face(stub_x0, left_x0 + 0.2, courses_stub, stub_y1, "Y", +1.0, skyline_fn=lambda x: 35.5 if x < -49.5 else 46.5, quoin_u0=True, relief_range=(1.30, 2.10), mortar_mm=0.44, seed=cfg.seed + 22)
    stub_sf_ox = _build_craggy_limestone_face(stub_y0 + 0.4, stub_y1 - 0.4, courses_stub, stub_x0, "X", -1.0, skyline_fn=lambda y: 21.5 if y < -13.0 else (35.5 if y < -3.0 else 45.5), quoin_u0=True, quoin_u1=True, relief_range=(1.30, 2.10), mortar_mm=0.44, seed=cfg.seed + 23)
    stub_sf_ix = _build_craggy_limestone_face(stub_y0 + 0.4, -6.0, courses_stub, -44.2, "X", +1.0, skyline_fn=lambda y: 21.5 if y < -13.0 else 35.5, quoin_u0=True, relief_range=(1.25, 2.05), mortar_mm=0.44, seed=cfg.seed + 24)
    stub_tops = batch_union([
        _build_horizontal_craggy_crest_course(stub_x0 - 0.3, left_x0 + 0.6, 40.8, 46.8, -0.7, 13.0, "Y", rng, (8.5, 11.5)),
        _craggy_3d_course_block(stub_x0 - 0.5, -43.6, -14.2, -4.6, 31.4, 35.5, rng, ("-Y", "-X", "+X"), relief_mm=0.70),
        _craggy_3d_course_block(stub_x0 - 0.4, -44.0, stub_y0 - 0.4, -13.6, 17.8, 22.0, rng, ("-Y", "-X", "+X"), relief_mm=0.65),
    ])
    stone_parts.append(batch_union([stub_core, stub_sf_f, stub_sf_b, stub_sf_ox, stub_sf_ix, stub_tops]))

    # HERO STORYTELLING PROP #1: Sculpted Skull (`r = 3.45 mm`) + 3 Bold Slanted-Rim Drippy Candles!
    hero_skull = _build_hero_tabletop_grimdark_skull(radius=3.45).rotate([-5.0, 0.0, -32.0]).translate([-46.8, -10.8, 38.7])
    hero_candles = _build_drippy_melted_candles(scale=1.12, three_candles=True).rotate([0.0, 0.0, 26.0]).translate([-53.2, -9.2, 35.7])
    crisp_props.extend([hero_skull, hero_candles])

    # CASCADING EVOCATIVE LEFT-FOOT RUBBLE COLLAPSE + 2 HUGE UNMISTAKABLY CURVED FALLEN ARCH VOUSSOIRS!
    rubble_left = _build_angular_masonry_rubble_pile(30.0, 28.0, max_h=16.5, n_blocks=24, seed=cfg.seed + 28).translate([-49.5, -13.5, 0.0]) ^ verge_clip
    # Large curved wedge voussoir resting prominently in foreground of Panels 1, 3, & 5!
    fallen_v1 = slice_above_z(_build_curved_fallen_arch_voussoir(15.2, 9.6, 8.2, rng).rotate([12.0, -15.0, 24.0]).translate([-37.5, -17.2, 1.5]), 0.0) ^ verge_clip
    # Second large curved fallen voussoir on outer-left rear flank
    fallen_v2 = slice_above_z(_build_curved_fallen_arch_voussoir(14.0, 8.8, 7.6, rng).rotate([-10.0, 14.0, -42.0]).translate([-51.0, 5.5, 1.4]), 0.0) ^ verge_clip
    stone_parts.extend([rubble_left, fallen_v1, fallen_v2])

    # --------------------------------------------------------------------------
    # 4. TALL RIGHT BASTION + WEATHERED CORBEL CORNICE + CLEAN STOUT CRAGGY MERLONS!
    # --------------------------------------------------------------------------
    bx0, bx1 = right_jamb_x0 + 0.2, cfg.right_bastion_x1_mm
    by0, by1 = cfg.bastion_y0_mm, cfg.bastion_y1_mm
    z_corn0, z_corn_top = 83.4, 89.8

    bastion_core = box_xyz(bx0, bx1, by0, by1, 0.0, z_corn_top)
    bastion_plinth = _build_staggered_gothic_base_plinth(bx0, bx1, by0, by1, 15.6, arch_trim_x=(right_jamb_x0 - 0.1, bx1 + 8.0), seed=cfg.seed + 30)

    courses_bast = [c for c in courses_main if c[1] <= z_corn0 - 1.5]
    def _skip_bastion_front(u: float, z: float) -> bool:
        return u <= right_jamb_x0 + 16.0 and (cfg.arch_spring_z_mm - 6.3 <= z <= cfg.arch_spring_z_mm + 0.3)

    def _skip_bastion_rear(u: float, z: float) -> bool:
        if cfg.return_x0_mm + 0.4 <= u <= cfg.return_x1_mm - 0.4:
            return True
        return _skip_bastion_front(u, z)

    # Skip right bastion face wherever the flush-wrapped buttress sits (`bt_y0 - 0.4 .. bt_y1 + 0.4, z <= 79`) -> ZERO zipper seam!
    def _skip_bastion_right_behind_butt(u: float, z: float) -> bool:
        return (cfg.buttress_y0_mm - 0.4 <= u <= cfg.buttress_y1_mm + 0.4) and (z <= 80.5)

    bast_front = batch_diff(_build_craggy_limestone_face(bx0, bx1 - 0.4, courses_bast, by0, "Y", -1.0, cutout_skip_fn=_skip_bastion_front, quoin_u0=False, quoin_u1=True, relief_range=(1.40, 2.20), mortar_mm=0.44, seed=cfg.seed + 31), [extrados_trimmer, arch_cutter])
    bast_rear = batch_diff(_build_craggy_limestone_face(bx0, bx1 - 0.4, courses_bast, by1, "Y", +1.0, cutout_skip_fn=_skip_bastion_rear, quoin_u0=False, quoin_u1=True, relief_range=(1.35, 2.15), mortar_mm=0.44, seed=cfg.seed + 32), [extrados_trimmer, arch_cutter])
    bast_right = _build_craggy_limestone_face(by0 + 0.5, by1 - 0.5, courses_bast, bx1, "X", +1.0, cutout_skip_fn=_skip_bastion_right_behind_butt, quoin_u0=True, quoin_u1=True, relief_range=(1.30, 2.00), mortar_mm=0.44, seed=cfg.seed + 33)

    cornice = _build_discrete_corbel_stringcourse(bx0, bx1, by0, by1, z_corn0, z_corn_top, rng)

    # STOUT, CRAGGY MEDIEVAL MERLONS (`Z = 89.8 .. 115.0 mm` — ZERO dark horizontal wedge-cut slits!)
    parapet_parts: List[mf.Manifold] = [
        _craggy_3d_course_block(10.5, 26.8, by0 + 0.4, by0 + 11.4, 89.6, 99.6, rng, ("-Y", "+Y", "-X"), relief_mm=0.82),
        _craggy_3d_course_block(27.2, bx1 - 0.2, by0 + 0.4, by1 - 0.4, 89.6, 99.6, rng, ("-Y", "+Y", "+X", "-X"), relief_mm=0.82),
        _craggy_3d_course_block(10.5, 27.0, by1 - 7.0, by1 - 0.4, 89.6, 96.4, rng, ("-Y", "+Y", "-X"), relief_mm=0.76),
        # Stout Hero Corner Merlon 1 (`17.2 x 12.6 x 15.4 mm` above embrasure -> `Z = 115.0 mm`, crisp non-slitted courses!)
        _craggy_3d_course_block(27.2, 35.8, by0 + 0.3, 3.8, 99.4, 106.2, rng, ("-Y", "+Y", "-X"), relief_mm=0.82),
        _craggy_3d_course_block(36.2, bx1 - 0.2, by0 + 0.3, 3.8, 99.4, 106.2, rng, ("-Y", "+Y", "+X"), relief_mm=0.82),
        _craggy_3d_course_block(27.4, bx1 - 0.3, by0 + 0.4, 3.6, 106.0, 112.4, rng, ("-Y", "+Y", "-X", "+X"), relief_mm=0.82),
        # Stout weathered saddle coping slab crowning Merlon 1 (`Z = 112.2 .. 115.0 mm`, shallow outward top bevel ONLY!)
        chamfered_z_prism(17.6, 12.8, 2.8, ch_xy=0.70, ch_bot=0.75, ch_top=1.15).translate([35.8, -2.3, 112.2]),
        # Stout Broken Front-Left Merlon 2 (`Z = 99.4 .. 109.4 mm`)
        _craggy_3d_course_block(10.2, 20.6, by0 + 0.4, 2.4, 99.4, 106.6, rng, ("-Y", "+Y", "-X", "+X"), relief_mm=0.80),
        chamfered_z_prism(10.4, 11.2, 2.8, ch_xy=0.68, ch_bot=0.70, ch_top=1.05).translate([15.6, -3.1, 106.6]),
        # Stout Rear-Right Broken Merlon Stump (`Z = 99.4 .. 107.4 mm`)
        _craggy_3d_course_block(31.2, bx1 - 0.3, 5.6, by1 - 0.4, 99.4, 105.4, rng, ("-Y", "+Y", "-X", "+X"), relief_mm=0.78),
        chamfered_z_prism(13.0, 6.4, 2.2, ch_xy=0.62, ch_bot=0.60, ch_top=0.88).translate([37.7, 8.6, 105.2]),
    ]

    stone_parts.append(batch_diff(
        batch_union([bastion_core, bastion_plinth, bast_front, bast_rear, bast_right, cornice, *parapet_parts]),
        [arch_cutter],
    ))

    # --------------------------------------------------------------------------
    # 5. FULL-WIDTH INTERLOCKING 3-STAGE BATTERED BUTTRESS (ZERO ZIGZAG ZIPPER, COURSED CAPS!)
    # --------------------------------------------------------------------------
    bt_x0 = bx1 - 1.4
    bt_y0, bt_y1 = cfg.buttress_y0_mm, cfg.buttress_y1_mm
    butt_xz = [
        (bt_x0, 0.0), (cfg.buttress_x1_mm, 0.0), (cfg.buttress_x1_mm, 24.5),
        (54.2, 30.0), (54.2, 54.0), (49.4, 59.2), (49.4, 78.5), (bt_x0, 83.8),
    ]
    butt_core = extrude_xz_profile(butt_xz, bt_y0, bt_y1)
    butt_plinth = _build_staggered_gothic_base_plinth(bt_x0, cfg.buttress_x1_mm, bt_y0, bt_y1, 11.4, seed=cfg.seed + 50)

    # Segmented Multi-Slab Sloped Stone Weathering Caps (2-3 discrete beveled slabs per buttress stage -> ZERO smooth flat planes!)
    butt_caps: List[mf.Manifold] = []
    for (xa, za, xb, zb) in [(53.5, 29.4, cfg.buttress_x1_mm + 0.2, 24.2), (48.7, 58.6, 54.4, 53.6), (bt_x0, 83.2, 49.6, 78.2)]:
        ym = 0.5 * (bt_y0 + bt_y1) + float(rng.uniform(-1.0, 1.0))
        for ya, yb in ((bt_y0 - 0.3, ym - 0.25), (ym + 0.25, bt_y1 + 0.3)):
            dz_v = float(rng.uniform(-0.18, 0.22))
            butt_caps.append(extrude_xz_profile([(xa, za + dz_v), (xb, zb + dz_v), (xb, zb + 1.85 + dz_v), (xa, za + 1.85 + dz_v)], ya, yb))

    # Full-width flush-wrapped interlocking buttress masonry courses (ZERO inward corner chips -> ZERO vertical zipper!)
    butt_blocks: List[mf.Manifold] = []
    courses_butt = _generate_horizontal_courses(11.4, 78.5, seed=cfg.seed + 51, heavy_foundation_z=25.0)
    for r_i, (cz0, cz1) in enumerate(courses_butt):
        z_mid = 0.5 * (cz0 + cz1)
        x_lim = cfg.buttress_x1_mm if z_mid < 24.5 else (54.2 if (29.8 <= cz0 and z_mid < 54.0) else (49.4 if (59.0 <= cz0 and z_mid < 78.5) else 0.0))
        if x_lim <= 0.0:
            continue
        if r_i % 2 == 0:
            butt_blocks.append(_craggy_3d_course_block(bt_x0 + 0.2, x_lim, bt_y0, bt_y1, cz0 + 0.2, cz1 - 0.2, rng, ("-Y", "+Y", "+X"), relief_mm=0.85))
        else:
            ym = 0.5 * (bt_y0 + bt_y1) + float(rng.uniform(-1.2, 1.2))
            butt_blocks.append(_craggy_3d_course_block(bt_x0 + 0.2, x_lim, bt_y0, ym - 0.22, cz0 + 0.2, cz1 - 0.2, rng, ("-Y", "+X"), relief_mm=0.85))
            butt_blocks.append(_craggy_3d_course_block(bt_x0 + 0.2, x_lim, ym + 0.22, bt_y1, cz0 + 0.2, cz1 - 0.2, rng, ("+Y", "+X"), relief_mm=0.85))
    stone_parts.append(batch_union([butt_core, butt_plinth, *butt_caps, *butt_blocks]))

    # --------------------------------------------------------------------------
    # 6. RUINED L-RETURN WALL (100% COURSED STEP RISERS + NARROW ARROW-SLIT + COURSED GOTHIC SHRINE!)
    # --------------------------------------------------------------------------
    rx0, rx1 = cfg.return_x0_mm, cfg.return_x1_mm
    ry0, ry1 = by1 - 2.0, cfg.return_y1_mm
    r_cx, r_t = 0.5 * (rx0 + rx1), rx1 - rx0

    def skyline_return(y: float) -> float:
        if y <= 18.5:
            return 88.0
        if y <= 29.5:
            return 72.0
        if y <= 41.5:
            return 49.0
        return 29.0

    ret_core = _build_stepped_ruin_core_from_courses(ry0, ry1, courses_ret, skyline_return, rx0, rx1, axis="X", step_u=5.0)
    ret_core = batch_union([ret_core, box_xyz(rx0, rx1, ry0, ry1, 0.0, 28.0)])
    # Fully coursed X+Y running-bond side/rear plinth (ZERO smooth horizontal bar!)
    ret_plinth = _build_staggered_gothic_base_plinth(rx0, rx1, ry0, ry1, 10.8, seed=cfg.seed + 60)

    # A. Narrow Splayed Medieval Arrow-Slit (`Y = 22.0, Z = 36..54 mm`, `2.6 mm` outer slit!)
    as_yc, as_z0, as_z1 = 22.0, 36.0, 52.5
    hw_in, hw_out = 5.2, 1.32
    pk_in, pk_out = hw_in * 1.24, hw_out * 1.24
    r_as_in = np.asarray([(rx0 - 5.0, as_yc - hw_in, as_z0), (rx0 - 5.0, as_yc + hw_in, as_z0), (rx0 - 5.0, as_yc + hw_in, as_z1), (rx0 - 5.0, as_yc, as_z1 + pk_in), (rx0 - 5.0, as_yc - hw_in, as_z1)], dtype=np.float64)
    r_as_mid = np.asarray([(rx1 - 0.5, as_yc - hw_out, as_z0 + 2.4), (rx1 - 0.5, as_yc + hw_out, as_z0 + 2.4), (rx1 - 0.5, as_yc + hw_out, as_z1 - 0.2), (rx1 - 0.5, as_yc, as_z1 - 0.2 + pk_out), (rx1 - 0.5, as_yc - hw_out, as_z1 - 0.2)], dtype=np.float64)
    hw_ch = hw_out + 1.45
    r_as_out = np.asarray([(rx1 + 4.5, as_yc - hw_ch, as_z0 + 1.2), (rx1 + 4.5, as_yc + hw_ch, as_z0 + 1.2), (rx1 + 4.5, as_yc + hw_ch, as_z1 + 0.5), (rx1 + 4.5, as_yc, as_z1 + 0.5 + hw_ch * 1.24), (rx1 + 4.5, as_yc - hw_ch, as_z1 + 0.5)], dtype=np.float64)
    arrow_slit_cut = loft_rings_manifold([r_as_in, r_as_mid, r_as_out], cap_start=True, cap_end=True)

    as_frame = batch_union([
        _craggy_quarry_stone(as_yc - 5.4, as_yc - 1.2, as_z0 + 1.2, as_z1 + 0.6, rx1, 1.95, "X", +1.0, rng, anchor_mm=2.0, quoin_mode=True),
        _craggy_quarry_stone(as_yc + 1.2, as_yc + 5.4, as_z0 + 1.2, as_z1 + 0.6, rx1, 1.95, "X", +1.0, rng, anchor_mm=2.0, quoin_mode=True),
        _craggy_quarry_stone(as_yc - 5.4, as_yc + 5.4, as_z1 + 0.4, as_z1 + 5.8, rx1, 2.10, "X", +1.0, rng, anchor_mm=2.0, quoin_mode=True),
        _craggy_quarry_stone(as_yc - 5.4, as_yc + 5.4, as_z0 - 3.4, as_z0 + 1.4, rx1, 2.00, "X", +1.0, rng, anchor_mm=2.0, quoin_mode=True),
    ])

    # B. EXTERIOR CARVED POINTED GOTHIC WALL SHRINE NICHE WITH SEGMENTED COURSED STONE HOOD!
    sh_yc, sh_hw, sh_z0, sh_z1 = 34.8, 4.6, 15.8, 25.8
    sh_pk = sh_z1 + sh_hw * 1.24
    sh_yz = [(sh_yc - sh_hw, sh_z0), (sh_yc + sh_hw, sh_z0), (sh_yc + sh_hw, sh_z1), (sh_yc, sh_pk), (sh_yc - sh_hw, sh_z1)]
    shrine_cut = extrude_yz_profile(sh_yz, rx1 - 6.0, rx1 + 6.0)
    # Segmented stone-block Gothic hood surround (discrete jamb stones + angled arch voussoir slabs + split sill -> ZERO smooth CAD hood!)
    sh_hood_out = [(sh_yc - sh_hw - 2.6, sh_z0 - 0.5), (sh_yc + sh_hw + 2.6, sh_z0 - 0.5), (sh_yc + sh_hw + 2.6, sh_z1 + 0.6), (sh_yc, sh_pk + 3.4), (sh_yc - sh_hw - 2.6, sh_z1 + 0.6)]
    shrine_frame_raw = extrude_yz_profile(sh_hood_out, rx1 - 1.5, rx1 + 2.3) - extrude_yz_profile(sh_yz, rx1 - 6.0, rx1 + 6.0)
    # Carve radial mortar joints into the Gothic shrine hood so it reads as discrete hand-cut voussoir stones!
    sh_joints = [
        box_xyz(rx1 + 0.2, rx1 + 4.0, sh_yc - 8.0, sh_yc + 8.0, sh_z0 + 4.8, sh_z0 + 5.3),
        box_xyz(rx1 + 0.2, rx1 + 4.0, sh_yc - 8.0, sh_yc + 8.0, sh_z1 - 0.2, sh_z1 + 0.3),
        box_xyz(rx1 + 0.2, rx1 + 4.0, -0.28, 0.28, -2.0, 5.0).rotate([38.0, 0.0, 0.0]).translate([0.0, sh_yc - 2.6, sh_z1 + 2.4]),
        box_xyz(rx1 + 0.2, rx1 + 4.0, -0.28, 0.28, -2.0, 5.0).rotate([-38.0, 0.0, 0.0]).translate([0.0, sh_yc + 2.6, sh_z1 + 2.4]),
    ]
    shrine_frame = batch_diff(shrine_frame_raw, sh_joints)
    # Two-block weathered corbel sill beneath shrine niche
    shrine_sill = batch_union([
        chamfered_z_prism(7.4, sh_hw + 3.0, 3.6, ch_xy=0.65, ch_bot=2.4, ch_top=0.5).translate([rx1 + 0.4, sh_yc - sh_hw * 0.5 - 1.55, sh_z0 - 3.2]),
        chamfered_z_prism(7.4, sh_hw + 3.0, 3.6, ch_xy=0.65, ch_bot=2.4, ch_top=0.5).translate([rx1 + 0.4, sh_yc + sh_hw * 0.5 + 1.55, sh_z0 - 3.2]),
    ])
    shrine_candles = _build_drippy_melted_candles(scale=0.90, three_candles=False).rotate([0.0, 0.0, -90.0]).translate([rx1 - 1.2, sh_yc, sh_z0 + 0.4])
    crisp_props.append(shrine_candles)

    def _skip_ret_out(u: float, z: float) -> bool:
        if abs(u - as_yc) <= 5.6 and (as_z0 - 3.6 <= z <= as_z1 + 6.0):
            return True
        if abs(u - sh_yc) <= sh_hw + 3.0 and (sh_z0 - 3.4 <= z <= sh_pk + 3.6):
            return True
        return False

    def _skip_ret_in(u: float, z: float) -> bool:
        return abs(u - as_yc) <= 5.6 and (as_z0 - 1.0 <= z <= as_z1 + pk_in + 1.0)

    ret_stones_out = _build_craggy_limestone_face(ry0 + 1.8, ry1 - 0.4, courses_ret, rx1, "X", +1.0, skyline_fn=skyline_return, cutout_skip_fn=_skip_ret_out, quoin_u1=True, relief_range=(1.35, 2.15), mortar_mm=0.44, seed=cfg.seed + 61)
    ret_stones_in = _build_craggy_limestone_face(ry0 + 1.8, ry1 - 0.4, courses_ret, rx0, "X", -1.0, skyline_fn=skyline_return, cutout_skip_fn=_skip_ret_in, quoin_u1=True, relief_range=(1.35, 2.10), mortar_mm=0.44, seed=cfg.seed + 62)

    # CRITICAL FIX #2: FULLY COURSE ALL FOUR EXPOSED `+Y` VERTICAL STEP-END RISERS ON THE L-RETURN WALL!
    # Completely eliminates the giant blank vertical monolith staring at Panel 2 & `rear_shrine_34`!
    ret_step_risers = batch_union([
        _build_craggy_limestone_face(rx0 + 0.3, rx1 - 0.3, [c for c in courses_ret if 71.0 <= c[0] and c[1] <= 88.5], 18.5, "Y", +1.0, quoin_u0=True, quoin_u1=True, relief_range=(1.25, 1.95), mortar_mm=0.44, seed=cfg.seed + 631),
        _build_craggy_limestone_face(rx0 + 0.3, rx1 - 0.3, [c for c in courses_ret if 48.0 <= c[0] and c[1] <= 72.5], 29.5, "Y", +1.0, quoin_u0=True, quoin_u1=True, relief_range=(1.25, 1.95), mortar_mm=0.44, seed=cfg.seed + 632),
        _build_craggy_limestone_face(rx0 + 0.3, rx1 - 0.3, [c for c in courses_ret if 28.0 <= c[0] and c[1] <= 49.5], 41.5, "Y", +1.0, quoin_u0=True, quoin_u1=True, relief_range=(1.25, 1.95), mortar_mm=0.44, seed=cfg.seed + 633),
        _build_craggy_limestone_face(rx0 + 0.3, rx1 - 0.3, [c for c in courses_ret if c[1] <= 30.0], ry1, "Y", +1.0, quoin_u0=True, quoin_u1=True, relief_range=(1.30, 2.00), mortar_mm=0.44, seed=cfg.seed + 634),
    ])

    ret_tops = batch_union([
        _build_horizontal_craggy_crest_course(12.2, 18.6, 82.0, 88.2, r_cx, r_t + 2.0, "X", rng, (5.5, 6.5)),
        _build_horizontal_craggy_crest_course(18.4, 29.6, 66.2, 72.4, r_cx, r_t + 2.0, "X", rng, (10.0, 12.0)),
        _build_horizontal_craggy_crest_course(29.4, 41.6, 43.2, 49.4, r_cx, r_t + 2.0, "X", rng, (10.0, 12.0)),
        _build_horizontal_craggy_crest_course(41.4, ry1 + 0.3, 23.2, 29.2, r_cx, r_t + 1.8, "X", rng, (5.5, 6.5)),
    ])

    ret_wall = batch_union([ret_core, ret_plinth, ret_stones_out, ret_stones_in, ret_step_risers, as_frame, shrine_frame, ret_tops])
    ret_wall = batch_diff(ret_wall, [arrow_slit_cut, shrine_cut])
    ret_wall = batch_union([ret_wall, shrine_sill])
    stone_parts.append(ret_wall)

    # EVOCATIVE REAR & BUTTRESS RUBBLE COLLAPSE + 2 MORE UNMISTAKABLY CURVED FALLEN ARCH VOUSSOIRS!
    rubble_rear = _build_angular_masonry_rubble_pile(27.0, 20.0, max_h=14.0, n_blocks=20, seed=cfg.seed + 68).translate([34.5, 43.0, 0.0]) ^ verge_clip
    fallen_v3 = slice_above_z(_build_curved_fallen_arch_voussoir(14.8, 9.2, 8.0, rng).rotate([10.0, 14.0, -24.0]).translate([22.0, 36.8, 1.5]), 0.0) ^ verge_clip
    fallen_v4 = slice_above_z(_build_curved_fallen_arch_voussoir(13.0, 8.4, 7.2, rng).rotate([-10.0, 12.0, 42.0]).translate([51.5, -8.5, 1.3]), 0.0) ^ verge_clip
    rubble_butt = _build_angular_masonry_rubble_pile(15.0, 17.0, max_h=9.2, n_blocks=14, seed=cfg.seed + 69).translate([55.0, 1.0, 0.0]) ^ verge_clip
    stone_parts.extend([rubble_rear, fallen_v3, fallen_v4, rubble_butt])

    # --------------------------------------------------------------------------
    # 7. UNIFIED `1.52 mm` PITTED LIMESTONE SCULPT + CRISP PROPS + DEEP `0.95 mm` SHIELD!
    # --------------------------------------------------------------------------
    stone_shell = keep_main_island(clamp_z0_flat(slice_above_z(batch_union(stone_parts), 0.0)))

    protect_boxes = [
        (-57.0, -43.0, -14.5, -4.5, 34.5, 37.5),
        (rx1 - 5.0, rx1 + 4.5, sh_yc - 5.0, sh_yc + 5.0, sh_z0 - 1.5, sh_z0 + 2.0),
    ]
    stone_sculpted = _apply_weathered_limestone_fracture(
        stone_shell,
        max_edge_mm=1.52,
        amp_mm=0.62,
        z_flat_protect_mm=3.2,
        exclude_boxes=protect_boxes,
    )

    combined = keep_main_island(clamp_z0_flat(slice_above_z(batch_union([stone_sculpted, *crisp_props]), 0.0)))

    if cfg.embed_foundry_mark:
        combined = embed_underside_foundry_shield(
            combined,
            cx=cfg.arch_center_x_mm,
            cy=0.0,
            shield_width_mm=25.0,
            depth_mm=0.95,
        )

    combined = keep_main_island(clamp_z0_flat(combined))
    bb = combined.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
    meta = {
        "kit_id": "K09",
        "slug": "ruined_medieval_stone_arch",
        "title": "Forgotten Fieldstone Gateway Arch",
        "config": cfg.to_dict(),
        "dims_mm": dims,
        "recommended_reusable_primitives": [
            "_apply_weathered_limestone_fracture (native C++ 1.5mm refine_to_length + overhang-safe pitted & striated limestone sculptor!)",
            "_craggy_quarry_stone (39-deg multi-faceted rock-cleavage limestone block)",
            "_build_discrete_corbel_stringcourse (<= 37 deg individually weathered medieval corbel-table cornice)",
            "_build_staggered_gothic_base_plinth (X+Y running-bond 3-tier Gothic abbey water-table plinth)",
            "_build_concentric_two_order_archivolt_and_keystone (<= 44.5 deg stepped two-order Gothic arch + radial keystone)",
            "_build_curved_fallen_arch_voussoir (unmistakable curved tapered fallen arch voussoir scatter stone)",
            "_build_hero_tabletop_grimdark_skull (heroic-28mm deep-socket drybrush-ready grimdark skull)",
            "_build_drippy_melted_candles (support-free slanted-rim dished-top drippy tallow pillar candles)",
            "_build_forged_iron_gate_pintle (39.5-deg conical-corbel hammered iron gate-hinge pintle)",
        ],
    }
    return combined, meta


def build_kit(
    ref_img: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    cfg = RuinedStoneArchConfig()
    m, meta = build_ruined_medieval_stone_arch(cfg)
    if ref_img is not None:
        meta["ref_img"] = str(ref_img)
    return m, {"ruined_medieval_stone_arch": m}, meta


if __name__ == "__main__":
    m, parts_map, meta = build_kit()
    print(f"K09 built: dims={meta['dims_mm']} mm | tris={m.num_tri()} | vol={m.volume() / 1000.0:.1f} cm3")
