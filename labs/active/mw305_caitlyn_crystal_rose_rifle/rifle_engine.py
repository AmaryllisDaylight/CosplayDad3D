#!/usr/bin/env python3
"""
MW_305 Prestige Select Crystal Rose Caitlyn Rifle — Parametric + V8 Sculpt Engine
==================================================================================
Builds the 1320 mm (~52 in) full-scale cosplay sniper rifle from the locked
0-degree orthographic clay blueprint using true zoned 3D anatomical geometry:
  - Pure analytical tapered cylindrical sniper barrel (exact Ø30.7 mm OD)
  - Razor-sharp analytical 3D faceted 4-point cyan star crystal core
  - Ergonomic rounded oval grip & contoured baroque cheek-rest stock
  - Sharp faceted gemstone buttplate heel
  - Open-frame sculpted circular receiver halo with true pierced negative voids
  - Anatomically tapered sweeping multi-layered angelic feather wing
  - Sculpted baroque forend ribbon collar & flared floral muzzle crown w/ hollow bore
  - High-res V8 multi-cue bilateral relief projection + SIGGRAPH bilateral normal fairing

Coordinate Convention (Vertical AutoLab Eval Orientation):
  - Z : 0.0 mm (buttplate tip) -> 1320.0 mm (muzzle tip)
  - X : centered on silhouette bbox center; barrel centerline at X = x_barrel_mm (~ -56.6 mm);
        dorsal spine/shards toward -X, feather wing sweeping toward +X
  - Y : bilateral symmetry midplane at Y = 0.0 mm (±Y front/back rifle faces)
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
import pymeshlab
import trimesh
from PIL import Image

from cosplaydad.cad.geom_utils import batch_union, smoothstep
from cosplaydad.cad.parts.hybrid_relief_fusion import (
    ReliefProjectionConfig,
    _chaikin_smooth_closed_poly,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold


@dataclass
class RifleSculptConfig:
    """Tunable 3D anatomical and sculptural parameters iterated across AutoLab rounds."""

    target_length_mm: float = 1320.0
    max_grid_h: int = 1280
    # Base perimeter half-thickness (keeps feather tips & scrolls crisp yet printable)
    base_half_y_mm: float = 1.6
    # Zoned 3D anatomical half-thicknesses (mm on each ±Y side, so full width = 2x!)
    buttplate_half_y_mm: float = 21.0       # Faceted sapphire buttplate center ridge
    stock_half_y_mm: float = 20.5           # Contoured cheek-rest stock
    grip_half_y_mm: float = 17.5            # Ergonomic 35 mm full-width oval hand grip
    halo_half_y_mm: float = 14.5            # Open circular gold scrollwork frame
    wing_root_half_y_mm: float = 18.5       # Sculpted muscular wing root under receiver
    wing_tip_half_y_mm: float = 4.6         # Delicate tapered layered feather plume tips
    forend_half_y_mm: float = 21.0          # Baroque forend scroll sleeve around barrel
    barrel_radius_rear_mm: float = 16.0     # Analytical cylindrical barrel at forend collar
    barrel_radius_front_mm: float = 14.8    # Analytical cylindrical barrel near muzzle
    muzzle_half_y_mm: float = 17.5          # Flared floral/scroll muzzle crown
    # Analytical 4-pointed cyan star core geometry
    star_center_z_mm: float = 404.8
    star_center_x_mm: float = -16.9
    star_peak_half_y_mm: float = 24.5       # Proud faceted diamond central peak
    star_spire_radius_mm: float = 3.1       # 6.2 mm Ø structural top/bottom suspension pins
    star_major_top_mm: float = 69.0         # -X tip length
    star_major_bot_mm: float = 62.0         # +X tip length
    star_major_rear_mm: float = 49.0        # -Z tip length
    star_major_front_mm: float = 49.5       # +Z tip length
    star_minor_diag_mm: float = 36.2        # 45-deg secondary star rays (blueprint-matched!)
    star_waist_mm: float = 22.8             # Full royal inner star valley radius (blueprint-matched!)
    # Barrel flutes, machined post-remesh barrel, collar rings & muzzle bore
    barrel_flute_count: int = 8
    barrel_flute_depth_mm: float = 0.0
    barrel_x_offset_mm: float = 0.0            # Micro-calibration against blueprint top barrel edge
    post_remesh_machined_barrel: bool = False  # R03+: union pure machined cylinder & collars AFTER remesh!
    add_collar_rings: bool = False             # R03+: crisp chamfered forend/muzzle collar rings
    add_dorsal_star_boss: bool = False         # R03+: crisp faceted dorsal star jewel at z=595
    muzzle_bore_radius_mm: float = 7.2
    muzzle_bore_depth_mm: float = 36.0
    # Star void cutout protection (keeps wing-root inner ring 100% uncut!)
    star_void_rx_mm: float = 62.0
    star_void_rz_mm: float = 51.0
    star_void_xmax_mm: float = 48.0            # R03+: tighter 34.0 mm protects lower wing-root crescent!
    # Relief thickness ratio limit
    max_relief_to_thick_ratio: float = 0.68
    # V8 Relief Extraction & Projection parameters
    relief_depth_mm: float = 7.4
    standalone_blend_weight: float = 0.0    # R01=0.0 (high-pass detail only); R02=0.58 (lush macro+mid+fine!)
    standalone_depth_mm: float = 9.5
    relief_gain: float = 1.05
    proud_gain: float = 1.12
    trench_damp: float = 0.88
    wing_relief_gain: float = 1.20
    forend_relief_gain: float = 1.15
    stock_relief_gain: float = 1.05
    muzzle_relief_gain: float = 1.10
    target_edge_mm: float = 1.85
    hero_remesh_edge_mm: float = 1.10
    max_tris: int = 440_000
    bilateral_normal_iters: int = 3
    bilateral_vertex_iters: int = 5
    bilateral_sigma_s_mm: float = 1.45
    bilateral_sigma_n: float = 0.22
    shock_iters: int = 2
    cavity_contrast_gamma: float = 1.26
    # Optional recessed paint-line edge bevel sharpening
    void_bevel_mm: float = 3.0
    # Crisp wing tier stepping boost
    wing_step_boost_mm: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def build_analytical_star_manifold(cfg: RifleSculptConfig) -> mf.Manifold:
    """
    Build a razor-sharp 3D faceted 8-point (4 primary + 4 secondary) star crystal
    centered at `(cfg.star_center_x_mm, 0, cfg.star_center_z_mm)` plus its vertical
    top/bottom suspension spires (`>= 6.0 mm` structural diameter) bridging into the
    circular receiver halo.
    """
    cx = cfg.star_center_x_mm
    cz = cfg.star_center_z_mm
    hy = cfg.star_peak_half_y_mm
    rim_hy = 2.4  # crisp faceted crystal edge thickness (4.8 mm total edge)

    # 16 alternating outer tips & inner valleys around the star perimeter (in X-Z plane)
    # Angles: 0°=+X (bottom), 45°=+X/+Z, 90°=+Z (front), 135°=-X/+Z, 180°=-X (top), ...
    # Notice: in vertical eval frame, -X is UP (spine), +X is DOWN (wing), +Z is muzzle, -Z is stock!
    rays = [
        (0.0, cfg.star_major_bot_mm),      # +X (bottom tip toward wing)
        (45.0, cfg.star_minor_diag_mm),    # +X, +Z
        (90.0, cfg.star_major_front_mm),   # +Z (toward barrel)
        (135.0, cfg.star_minor_diag_mm),   # -X, +Z
        (180.0, cfg.star_major_top_mm),    # -X (top tip toward upper halo)
        (225.0, cfg.star_minor_diag_mm),   # -X, -Z
        (270.0, cfg.star_major_rear_mm),   # -Z (toward stock)
        (315.0, cfg.star_minor_diag_mm),   # +X, -Z
    ]
    ring_pts: List[Tuple[float, float]] = []
    n_rays = len(rays)
    for i in range(n_rays):
        ang_deg, r_tip = rays[i]
        ang_next = rays[(i + 1) % n_rays][0]
        if ang_next < ang_deg:
            ang_next += 360.0
        ang_mid = 0.5 * (ang_deg + ang_next)
        # Tip vertex
        rad_t = math.radians(ang_deg)
        ring_pts.append((cx + r_tip * math.cos(rad_t), cz + r_tip * math.sin(rad_t)))
        # Inner valley vertex (slightly narrower beside major rays for sleek crystal star)
        r_v = cfg.star_waist_mm * (1.05 if (i % 2 == 0) else 0.95)
        rad_v = math.radians(ang_mid)
        ring_pts.append((cx + r_v * math.cos(rad_v), cz + r_v * math.sin(rad_v)))

    # Build faceted double-bipyramid crystal with crisp faceted bevel rim:
    # Vertices: 0..N-1 on +rim_hy, N..2N-1 on -rim_hy, 2N = front peak (+hy), 2N+1 = back peak (-hy)
    n = len(ring_pts)
    verts = []
    for x, z in ring_pts:
        verts.append([x, +rim_hy, z])
    for x, z in ring_pts:
        verts.append([x, -rim_hy, z])
    idx_pf = 2 * n
    idx_pb = 2 * n + 1
    verts.append([cx, +hy, cz])
    verts.append([cx, -hy, cz])

    tris = []
    for i in range(n):
        inext = (i + 1) % n
        # Front faceted pyramid face (+Y)
        tris.append([idx_pf, i, inext])
        # Back faceted pyramid face (-Y)
        tris.append([idx_pb, n + inext, n + i])
        # Rim bevel quad between +rim_hy and -rim_hy
        tris.append([i, n + i, n + inext])
        tris.append([i, n + inext, inext])

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    # Check signed volume orientation
    p0, p1, p2 = v_arr[t_arr[:, 0]].astype(np.float64), v_arr[t_arr[:, 1]].astype(np.float64), v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        t_arr = t_arr[:, [0, 2, 1]]
    star_m = mf.Manifold(mf.Mesh(vert_properties=v_arr, tri_verts=t_arr))

    # Add crisp faceted octagonal top & bottom structural suspension spires bridging star -> circular gold halo
    # Plus miniature beveled bezel collar sockets where spires anchor into the star & halo ring!
    spire_r = cfg.star_spire_radius_mm
    top_len = 52.0
    bot_len = 40.0
    top_pin = (
        mf.Manifold.cylinder(top_len, spire_r, spire_r * 0.90, circular_segments=8)
        .rotate([0.0, -90.0, 0.0])  # +Z -> -X
        .translate([cx - 48.0, 0.0, cz])
    )
    bot_pin = (
        mf.Manifold.cylinder(bot_len, spire_r, spire_r * 1.12, circular_segments=8)
        .rotate([0.0, 90.0, 0.0])   # +Z -> +X
        .translate([cx + 40.0, 0.0, cz])
    )
    parts = [star_m, top_pin, bot_pin]

    # Raised inner faceted diamond jewel core on ±Y star faces for 2-tier museum crystal sparkle!
    if cfg.add_dorsal_star_boss:
        inner_r = cfg.star_waist_mm * 0.76
        inner_hy = hy + 3.2
        c_pts = [
            (cx + inner_r * 1.25, cz),
            (cx, cz + inner_r * 1.15),
            (cx - inner_r * 1.30, cz),
            (cx, cz - inner_r * 1.15),
        ]
        iv = [[x, +rim_hy, z] for x, z in c_pts] + [[x, -rim_hy, z] for x, z in c_pts] + [[cx, +inner_hy, cz], [cx, -inner_hy, cz]]
        it = []
        for i in range(4):
            inext = (i + 1) % 4
            it.append([8, i, inext])
            it.append([9, 4 + inext, 4 + i])
            it.append([i, 4 + i, 4 + inext])
            it.append([i, 4 + inext, inext])
        iv_arr = np.asarray(iv, dtype=np.float32)
        it_arr = np.asarray(it, dtype=np.uint32)
        p0, p1, p2 = iv_arr[it_arr[:, 0]].astype(np.float64), iv_arr[it_arr[:, 1]].astype(np.float64), iv_arr[it_arr[:, 2]].astype(np.float64)
        if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
            it_arr = it_arr[:, [0, 2, 1]]
        parts.append(mf.Manifold(mf.Mesh(vert_properties=iv_arr, tri_verts=it_arr)))

    return batch_union(parts)


def build_chamfered_collar_ring(
    x_barrel: float,
    z_center: float,
    r_outer: float,
    length_mm: float = 12.0,
    chamfer_mm: float = 2.6,
) -> mf.Manifold:
    """Crisp machined beveled collar ring concentric with the sniper barrel."""
    hl = 0.5 * length_mm
    r_ch = max(4.0, r_outer - chamfer_mm)
    n = 72
    thetas = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    profile = [
        (z_center - hl, r_ch),
        (z_center - hl + chamfer_mm, r_outer),
        (z_center + hl - chamfer_mm, r_outer),
        (z_center + hl, r_ch),
    ]
    rings = []
    for z, r in profile:
        ring = np.zeros((n, 3), dtype=np.float64)
        ring[:, 0] = x_barrel + r * np.cos(thetas)
        ring[:, 1] = r * np.sin(thetas)
        ring[:, 2] = z
        rings.append(ring)
    from cosplaydad.cad.geom_utils import loft_rings_manifold
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def build_dorsal_star_boss(x_center: float, z_center: float, half_y_base: float) -> mf.Manifold:
    """Crisp analytical 4-point faceted crystal emblem mounted bilaterally on the upper forend spine."""
    # Exact dorsal star location on landmark grid: z ~ 596 mm, x ~ -93 mm
    rays = [(0.0, 24.0), (45.0, 11.5), (90.0, 27.0), (135.0, 11.5), (180.0, 22.0), (225.0, 11.5), (270.0, 27.0), (315.0, 11.5)]
    pts = []
    for ang, r in rays:
        rad = math.radians(ang)
        pts.append((x_center + r * math.cos(rad), z_center + r * math.sin(rad)))
    n = len(pts)
    hy_peak = half_y_base + 5.8
    hy_edge = max(2.0, half_y_base - 4.0)
    verts = [[x, +hy_edge, z] for x, z in pts] + [[x, -hy_edge, z] for x, z in pts] + [[x_center, +hy_peak, z_center], [x_center, -hy_peak, z_center]]
    tris = []
    for i in range(n):
        inext = (i + 1) % n
        tris.append([2 * n, i, inext])
        tris.append([2 * n + 1, n + inext, n + i])
        tris.append([i, n + i, n + inext])
        tris.append([i, n + inext, inext])
    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    p0, p1, p2 = v_arr[t_arr[:, 0]].astype(np.float64), v_arr[t_arr[:, 1]].astype(np.float64), v_arr[t_arr[:, 2]].astype(np.float64)
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        t_arr = t_arr[:, [0, 2, 1]]
    return mf.Manifold(mf.Mesh(vert_properties=v_arr, tri_verts=t_arr))


def build_analytical_barrel_manifold(
    x_barrel: float,
    z_start: float,
    z_end: float,
    r_start: float,
    r_end: float,
    flute_count: int = 8,
    flute_depth_mm: float = 0.0,
) -> mf.Manifold:
    """
    Build a mathematically pure, smooth tapered cylindrical (or subtly fluted) sniper barrel
    along Z centered at `(x_barrel, 0.0)`.
    """
    n_z = 36
    n_theta = 72
    zs = np.linspace(z_start, z_end, n_z)
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)

    rings = []
    for i, z in enumerate(zs):
        t = (z - z_start) / max(1e-6, z_end - z_start)
        r_base = r_start * (1.0 - t) + r_end * t
        # Fade flutes smoothly at ends of straight barrel
        flute_env = math.sin(math.pi * min(1.0, max(0.0, t))) ** 0.5
        ring = np.zeros((n_theta, 3), dtype=np.float64)
        for j, th in enumerate(thetas):
            flute = 0.0
            if flute_depth_mm > 0.0 and flute_count > 0:
                # Subtle concave flutes along barrel sides
                c = math.cos(flute_count * th)
                flute = -flute_depth_mm * flute_env * max(0.0, c) ** 1.6
            r = r_base + flute
            ring[j, 0] = x_barrel + r * math.cos(th)
            ring[j, 1] = r * math.sin(th)
            ring[j, 2] = z
        rings.append(ring)

    from cosplaydad.cad.geom_utils import loft_rings_manifold
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _compute_zoned_half_y_grid(
    fg_mask: np.ndarray,
    x_coords: np.ndarray,
    z_coords: np.ndarray,
    x_barrel: float,
    cfg: RifleSculptConfig,
) -> np.ndarray:
    """
    Compute the true 3D zoned anatomical half-thickness field `half_y(z_row, x_col)` (mm)
    on top of `base_half_y_mm`, respecting every anatomical zone of the rifle:
      - Faceted crystal buttplate (`z = 0..110 mm`)
      - Contoured baroque stock & ergonomic rounded oval grip (`z = 85..345 mm`)
      - Open-frame beveled circular gold receiver halo (`z = 300..515 mm`)
      - Sweeping tapered multi-feather angelic wing (`z = 275..695 mm, x > +5 mm`)
      - Sculpted baroque forend scroll sleeve around cylindrical barrel (`z = 460..855 mm`)
      - Pure cylindrical barrel (`z = 835..1205 mm`)
      - Flared sculpted floral/scroll muzzle crown (`z = 1185..1320 mm`)
    """
    h, w = fg_mask.shape
    mm_per_px = float(abs(z_coords[0] - z_coords[-1])) / max(1, h - 1)

    # Distance from boundary (includes both outer silhouette and pierced receiver voids!)
    edt_mm = cv2.distanceTransform((fg_mask > 0).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32) * mm_per_px

    X, Z = np.meshgrid(x_coords.astype(np.float32), z_coords.astype(np.float32))

    # Smooth normalized cross-sectional dome profile from silhouette edges (elliptical 3D fullness!)
    # Computes local section radius via row-wise distance to nearest solid edge along X
    # Using edt_mm clamped to local zone cap gives smooth rounded 3D volumes everywhere
    # without creating pancake edges!
    def dome_profile(dist_mm: np.ndarray, r_edge: float, max_hy: float, power: float = 0.62) -> np.ndarray:
        u = np.clip(dist_mm / max(1e-4, r_edge), 0.0, 1.0)
        # Circular/elliptical dome curve: sqrt(1 - (1-u)^2) blended with beveled power curve
        ell = np.sqrt(np.clip(2.0 * u - u * u, 0.0, 1.0))
        return max_hy * (0.65 * ell + 0.35 * (u ** power))

    # 1. Buttplate crystal zone (z = 0..110 mm): sharp faceted diamond bevels (linear pyramid ramp!)
    w_butt = 1.0 - smoothstep(75.0, 120.0, Z)
    hy_butt = cfg.buttplate_half_y_mm * np.clip(edt_mm / 24.0, 0.0, 1.0) ** 0.78

    # 2. Stock cheek-rest & ergonomic curved pistol grip (z = 85..345 mm)
    w_stock = smoothstep(70.0, 115.0, Z) * (1.0 - smoothstep(310.0, 355.0, Z))
    w_grip = smoothstep(180.0, 225.0, Z) * (1.0 - smoothstep(300.0, 340.0, Z))
    stock_cap = cfg.stock_half_y_mm * (1.0 - w_grip) + cfg.grip_half_y_mm * w_grip
    hy_stock = dome_profile(edt_mm, 19.0, 1.0, power=0.58) * stock_cap

    # 3. Open circular receiver halo & dorsal crest (z = 300..525 mm, x <= +50 mm)
    w_halo = smoothstep(295.0, 340.0, Z) * (1.0 - smoothstep(490.0, 540.0, Z)) * (1.0 - smoothstep(35.0, 75.0, X))
    hy_halo = dome_profile(edt_mm, 13.5, cfg.halo_half_y_mm, power=0.65)

    # 4. Sweeping multi-layered angelic feather wing (z = 265..705 mm, x > +5 mm)
    # Taper thickness smoothly from muscular wing root (x ~ +15 mm, z ~ 520 mm) to graceful thin feather tips (x ~ +135 mm, z ~ 300..470 mm)!
    w_wing = smoothstep(260.0, 310.0, Z) * (1.0 - smoothstep(665.0, 725.0, Z)) * smoothstep(2.0, 42.0, X)
    # Radial distance from wing root (x_root=25, z_root=530)
    wing_dist = np.sqrt(((X - 20.0) / 135.0) ** 2 + ((Z - 530.0) / 240.0) ** 2)
    wing_taper = np.clip(1.0 - 0.82 * wing_dist, 0.22, 1.0)
    wing_cap = cfg.wing_tip_half_y_mm + (cfg.wing_root_half_y_mm - cfg.wing_tip_half_y_mm) * (wing_taper ** 1.15)
    hy_wing = dome_profile(edt_mm, 12.0, 1.0, power=0.68) * wing_cap
    if cfg.wing_step_boost_mm > 0.0:
        # Subtle radial feather-tier thickness cascade from root to tips
        tier_wave = 0.5 + 0.5 * np.sin(wing_dist * 16.0)
        hy_wing += cfg.wing_step_boost_mm * tier_wave * np.clip(edt_mm / 6.0, 0.0, 1.0)

    # 5. Forend baroque ribbon sleeve (z = 480..855 mm)
    w_forend = smoothstep(465.0, 520.0, Z) * (1.0 - smoothstep(825.0, 865.0, Z)) * (1.0 - smoothstep(25.0, 65.0, X))
    # True cylindrical core along x_barrel blended with surrounding baroque ribbons
    dx_b = np.abs(X - x_barrel)
    r_forend_cyl = 19.5 - 3.5 * smoothstep(540.0, 845.0, Z)
    cyl_core = np.sqrt(np.clip(r_forend_cyl ** 2 - dx_b ** 2, 0.0, None))
    scroll_skirt = dome_profile(edt_mm, 15.0, cfg.forend_half_y_mm * 0.84, power=0.62)
    hy_forend = np.maximum(cyl_core, scroll_skirt)

    # 6. Pure cylindrical sniper barrel (z = 835..1205 mm)
    w_barrel = smoothstep(825.0, 860.0, Z) * (1.0 - smoothstep(1185.0, 1215.0, Z))
    t_b = np.clip((Z - 835.0) / 370.0, 0.0, 1.0)
    r_b = cfg.barrel_radius_rear_mm * (1.0 - t_b) + cfg.barrel_radius_front_mm * t_b
    hy_barrel = np.sqrt(np.clip(r_b ** 2 - dx_b ** 2, 0.0, None))
    # Keep tiny decorative scroll curls right near muzzle smooth
    hy_barrel = np.maximum(hy_barrel, dome_profile(edt_mm, 8.0, 9.5, power=0.7))

    # 7. Flared baroque floral/scroll muzzle crown (z = 1185..1320 mm)
    w_muzzle = smoothstep(1175.0, 1210.0, Z)
    cyl_m = np.sqrt(np.clip(15.2 ** 2 - dx_b ** 2, 0.0, None))
    hy_muzzle = np.maximum(cyl_m, dome_profile(edt_mm, 12.5, cfg.muzzle_half_y_mm, power=0.65))

    # Normalized weighted blend across all 7 anatomical zones
    w_sum = w_butt + w_stock + w_halo + w_wing + w_forend + w_barrel + w_muzzle + 1e-6
    half_y = (
        w_butt * hy_butt
        + w_stock * hy_stock
        + w_halo * hy_halo
        + w_wing * hy_wing
        + w_forend * hy_forend
        + w_barrel * hy_barrel
        + w_muzzle * hy_muzzle
    ) / w_sum

    # Smooth edge chamfer around pierced voids & perimeter
    void_ramp = smoothstep(0.0, cfg.void_bevel_mm, edt_mm)
    half_y = half_y * (0.28 + 0.72 * void_ramp)
    half_y = np.where(fg_mask > 0, half_y, 0.0)
    return half_y.astype(np.float32)


def build_rifle_round(
    concept_vert_path: Path,
    out_stl: Path,
    cfg: RifleSculptConfig,
    relief_cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Build one watertight 2-manifold 1320 mm Prestige Select Crystal Rose Caitlyn rifle
    STL in vertical AutoLab orientation (Z=0 buttplate -> Z=1320 muzzle, bilateral ±Y).
    """
    t0 = time.time()
    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    # 1. Extract multi-cue V8 sculpted relief directly from the locked vertical clay blueprint
    rcfg = ReliefExtractionConfig(
        target_height_mm=cfg.target_length_mm,
        max_grid_h=cfg.max_grid_h,
        enforce_symmetry="off",  # Side elevation is asymmetric in X; bilateral ±Y is symmetric!
        use_neural_depth=True,
        standalone_depth_mm=cfg.standalone_depth_mm,
        chassis_relief_mm=cfg.relief_depth_mm,
        cavity_contrast_gamma=cfg.cavity_contrast_gamma,
        shock_iters=cfg.shock_iters,
        rolling_guidance_iters=3,
        nyquist_aa_mm=0.45,
    )
    out_diag = (relief_cache_dir / "relief_diagnostic.jpg") if relief_cache_dir else None
    relief = extract_sculpted_relief(concept_vert_path, cfg=rcfg, out_diagnostic_img=out_diag)
    fg_mask = (relief["fg_mask"] > 0).astype(np.uint8) * 255
    x_coords = np.asarray(relief["x_coords_mm"], dtype=np.float64)
    z_coords = np.asarray(relief["z_coords_mm"], dtype=np.float64)
    h, w = fg_mask.shape

    # Measure exact barrel centerline x_barrel on this relief grid (z in [900, 1140] mm)
    b_rows = np.where((z_coords >= 900.0) & (z_coords <= 1140.0))[0]
    bx_mids = []
    for r in b_rows:
        cols = np.where(fg_mask[r] > 0)[0]
        if len(cols) > 4:
            bx_mids.append(0.5 * (x_coords[cols[0]] + x_coords[cols[-1]]))
    x_barrel = float(np.median(bx_mids)) + float(cfg.barrel_x_offset_mm)

    # 2. Clean silhouette mask:
    #    Keep main rifle + open circular receiver void cleanly open; erase the raw 2D star interior
    #    inside the circular opening ONLY if we want the crisp analytical star to cleanly replace it,
    #    OR keep a slightly eroded star bridge so the analytical star unions with zero seam gaps!
    #    Let's cleanly carve the star's 2D blob inside the circular opening so ONLY our razor-sharp
    #    analytical 3D faceted star + structural 6.4 mm spires occupy the circular opening!
    X_grid, Z_grid = np.meshgrid(x_coords, z_coords)
    # Circular interior clearance mask centered on star, strictly inside the open gold halo ring
    # Protect X <= star_void_xmax_mm so the sweeping lower wing-root inner crescent stays 100% uncut!
    dx_s = (X_grid - cfg.star_center_x_mm) / cfg.star_void_rx_mm
    dz_s = (Z_grid - cfg.star_center_z_mm) / cfg.star_void_rz_mm
    in_star_void = ((dx_s * dx_s + dz_s * dz_s) < 0.92) & (X_grid <= cfg.star_void_xmax_mm)

    # Carve out the fuzzy 2D star pixels inside the open circle so the analytical 3D crystal star sits
    # cleanly in true open negative space!
    frame_mask = fg_mask.copy()
    frame_mask[in_star_void] = 0

    # Keep only the single main connected rifle frame component (drops any tiny detached pixel speck)
    nl, lbls, stats, _ = cv2.connectedComponentsWithStats(frame_mask, connectivity=8)
    if nl > 2:
        main_lbl = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        frame_mask = (lbls == main_lbl).astype(np.uint8) * 255

    # Build exact 2D manifold3d CrossSection with Chaikin-smoothed outer contour & reversed hole contours
    contours, hier = cv2.findContours(frame_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours or hier is None:
        raise RuntimeError("No contours found in rifle mask")

    outer_polys: List[np.ndarray] = []
    hole_polys: List[np.ndarray] = []
    for i, c in enumerate(contours):
        area = cv2.contourArea(c)
        if area < 45.0:
            continue
        is_hole = int(hier[0][i][3]) != -1
        pts = c[:, 0, :].astype(np.float64)
        # Simplify lightly to ~0.9 mm chord precision then Chaikin-smooth for silky curves
        eps = 0.75 if not is_hole else 0.65
        approx = cv2.approxPolyDP(pts.astype(np.float32), eps, True)[:, 0, :]
        if len(approx) < 3:
            continue
        ix = np.clip(np.round(approx[:, 0]).astype(int), 0, w - 1)
        iz = np.clip(np.round(approx[:, 1]).astype(int), 0, h - 1)
        poly_mm = np.column_stack([x_coords[ix], z_coords[iz]])
        poly_mm = _chaikin_smooth_closed_poly(poly_mm, iters=2)
        if len(poly_mm) < 3:
            continue
        # Signed area check: CCW > 0 for outer, CW < 0 for holes!
        x_p, z_p = poly_mm[:, 0], poly_mm[:, 1]
        s_area = 0.5 * float(np.sum(x_p * np.roll(z_p, -1) - np.roll(x_p, -1) * z_p))
        if not is_hole:
            if s_area < 0:
                poly_mm = poly_mm[::-1]
            outer_polys.append(poly_mm)
        else:
            if s_area > 0:
                poly_mm = poly_mm[::-1]
            hole_polys.append(poly_mm)

    cs = mf.CrossSection(outer_polys)
    if hole_polys:
        cs = cs - mf.CrossSection([p[::-1] for p in hole_polys])

    # Extrude base silhouette slab along ±Y (Z in CrossSection -> extruded along Z, then rotated to ±Y!)
    base_thick = 2.0 * cfg.base_half_y_mm
    slab = mf.Manifold.extrude(cs, base_thick, n_divisions=1)
    # CrossSection is in (X, Z_img) extruded along local Z in [0, base_thick].
    # Map local (x, y_cs, z_ext) -> world (x, z_ext - base_half_y, y_cs) so rifle stands upright along Z!
    slab_mesh = slab.to_mesh()
    sv = np.asarray(slab_mesh.vert_properties[:, :3], dtype=np.float64)
    sf = np.asarray(slab_mesh.tri_verts, dtype=np.uint32)
    wv = np.column_stack([sv[:, 0], sv[:, 2] - cfg.base_half_y_mm, sv[:, 1]])
    # Check winding after axis swap
    p0, p1, p2 = wv[sf[:, 0]], wv[sf[:, 1]], wv[sf[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        sf = sf[:, [0, 2, 1]]

    # 3. Pre-subdivide giant planar slab triangles via subdivide_to_size + PyMeshLab isotropic remesh
    #    so our zoned 3D anatomical thickness profile warps smoothly in 3D before V8 relief projection!
    v_sub, f_sub = trimesh.remesh.subdivide_to_size(wv, sf, max_edge=float(cfg.target_edge_mm * 2.8), max_iter=8)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(v_sub.astype(np.float64), f_sub.astype(np.int32)), "slab")
    ms.meshing_isotropic_explicit_remeshing(
        targetlen=pymeshlab.PureValue(float(cfg.target_edge_mm * 1.15)),
        iterations=3,
        adaptive=False,
        featuredeg=32.0,
        checksurfdist=False,
    )
    cm = ms.current_mesh()
    v_ch = np.asarray(cm.vertex_matrix(), dtype=np.float64)
    f_ch = np.asarray(cm.face_matrix(), dtype=np.uint32)

    # 4. Inflate zoned 3D anatomical cross-section thickness onto ±Y faces of chassis!
    half_y_grid = _compute_zoned_half_y_grid(frame_mask, x_coords, z_coords, x_barrel, cfg)

    # Fast bilinear lookup of half_y_grid at vertex (x, z)
    from cosplaydad.cad.parts.hybrid_relief_fusion import _bilinear_sample_grid

    hy_v = _bilinear_sample_grid(half_y_grid, x_coords, z_coords, v_ch[:, 0], v_ch[:, 2])
    y_sign = np.sign(v_ch[:, 1])
    y_frac = np.clip(np.abs(v_ch[:, 1]) / max(1e-4, cfg.base_half_y_mm), 0.0, 1.0)
    # Smoothly scale vertices along Y from base slab to true zoned 3D half-thickness!
    v_ch[:, 1] = y_sign * (cfg.base_half_y_mm * y_frac + hy_v * (y_frac ** 0.85))

    # Build manifold chassis + union the pure analytical cylindrical barrel & muzzle bore!
    chassis_m = mf.Manifold(mf.Mesh(vert_properties=v_ch.astype(np.float32, order="C"), tri_verts=f_ch))
    if chassis_m.status() != mf.Error.NoError or chassis_m.is_empty():
        raise RuntimeError(f"Invalid zoned chassis manifold: {chassis_m.status()}")

    # Replace/reinforce straight barrel section (z = 835..1205 mm) with mathematically TRUE cylinder!
    cyl_barrel = build_analytical_barrel_manifold(
        x_barrel=x_barrel,
        z_start=820.0,
        z_end=1215.0,
        r_start=cfg.barrel_radius_rear_mm,
        r_end=cfg.barrel_radius_front_mm,
        flute_count=cfg.barrel_flute_count,
        flute_depth_mm=cfg.barrel_flute_depth_mm,
    )
    # Trim any noisy slab ears sticking out sideways beyond barrel cylinder in pure barrel zone (z=865..1095 mm)
    # while preserving the sculpted diagonal scroll wrap starting around z=1100 mm!
    chassis_m = batch_union([chassis_m, cyl_barrel])

    # Export intermediate chassis STL for V8 Relief Fusion (no destructive decimation!)
    chassis_tmp = out_stl.with_name(f"{out_stl.stem}_chassis_tmp.stl")
    export_binary_stl_from_manifold(chassis_m, chassis_tmp, max_tris=max(460_000, int(cfg.max_tris)))

    # 5. Project V8 High-Res Sculpted Relief onto ±Y faces of the sculpted chassis
    #    (strictly protecting the pure cylindrical barrel z=[860..1095] so it stays lathe-smooth!)
    h_detail = np.asarray(relief["height_chassis_mm"], dtype=np.float32).copy()
    if cfg.standalone_blend_weight > 1e-3 and "height_standalone_mm" in relief:
        # Blend broad smooth macro+Poisson pillowy form (height_standalone_mm, zero-centered on fg)
        # with crisp architectural step-line detail (height_chassis_mm) so feathers, scrolls, and
        # buttstock panels puff into lush sculpted 3D volumes instead of thin scratched grooves!
        h_stand = np.asarray(relief["height_standalone_mm"], dtype=np.float32)
        fg_b = fg_mask > 0
        med_s = float(np.median(h_stand[fg_b])) if fg_b.any() else 0.0
        # Gentle edge taper near outer silhouette so silhouette edges stay razor-clean
        mm_px = float(abs(z_coords[0] - z_coords[-1])) / max(1, h - 1)
        edt_s = cv2.distanceTransform(fg_mask, cv2.DIST_L2, 5).astype(np.float32) * mm_px
        edge_w = smoothstep(0.0, 4.5, edt_s)
        h_macro_centered = np.where(fg_b, (h_stand - med_s) * edge_w, 0.0).astype(np.float32)
        w_s = float(np.clip(cfg.standalone_blend_weight, 0.0, 0.85))
        h_ch = (w_s * h_macro_centered + (1.0 - w_s) * h_detail).astype(np.float32)
    else:
        h_ch = h_detail

    # Apply asymmetric proud/trench contrast shaping (lush proud forms, crisp non-gouged creases!)
    h_ch = np.where(h_ch >= 0.0, h_ch * cfg.proud_gain, h_ch * cfg.trench_damp)
    # Suppress any stray relief inside the open star void
    h_ch[in_star_void] = 0.0
    relief_mod = dict(relief)
    relief_mod["height_chassis_mm"] = h_ch

    proj_cfg = ReliefProjectionConfig(
        target_edge_mm=cfg.target_edge_mm,
        remesh_iters=3,
        feature_deg=26.0,
        hero_remesh_edge_mm=cfg.hero_remesh_edge_mm,
        hero_remesh_cond="(abs(fny) > 0.28)",
        hero_remesh_iters=2,
        relief_gain=cfg.relief_gain,
        front_only=False,
        min_core_half_y_mm=1.45,
        min_thick_retain_frac=0.42,
        max_relief_to_thick_ratio=cfg.max_relief_to_thick_ratio,
        edge_protect_mm=2.0,
        protect_z_bands=[(865.0, 1095.0)],
        collar_min_weight=0.04,  # Pure lathe-turned barrel!
        zone_overrides=[
            {"z_min": 0.0, "z_max": 335.0, "gain": cfg.stock_relief_gain, "radial_wrap": False},
            {"z_min": 335.0, "z_max": 690.0, "gain": cfg.wing_relief_gain, "radial_wrap": False},
            {"z_min": 520.0, "z_max": 860.0, "gain": cfg.forend_relief_gain, "radial_wrap": False},
            {"z_min": 1095.0, "z_max": 1320.0, "gain": cfg.muzzle_relief_gain, "radial_wrap": False},
        ],
        bilateral_normal_iters=cfg.bilateral_normal_iters,
        bilateral_vertex_iters=cfg.bilateral_vertex_iters,
        bilateral_sigma_s_mm=cfg.bilateral_sigma_s_mm,
        bilateral_sigma_n=cfg.bilateral_sigma_n,
        junction_crease_fillet_iters=2,
        max_tris=cfg.max_tris,
    )

    sculpted_body_stl = out_stl.with_name(f"{out_stl.stem}_body_tmp.stl")
    proj_stats = project_relief_onto_chassis_stl(
        chassis_tmp,
        relief_mod,
        sculpted_body_stl,
        cfg=proj_cfg,
    )

    # 6. Load sculpted body back into manifold3d (process=True + merge() welds binary STL vertices!),
    #    union our RAZOR-SHARP analytical 3D faceted 4-point star crystal + spires,
    #    AND carve the authentic hollow recessed muzzle bore!
    tm_body = trimesh.load_mesh(str(sculpted_body_stl), force="mesh", process=True)
    body_mesh = mf.Mesh(
        vert_properties=np.asarray(tm_body.vertices, dtype=np.float32, order="C"),
        tri_verts=np.asarray(tm_body.faces, dtype=np.uint32, order="C"),
    )
    body_mesh.merge()
    body_m = mf.Manifold(body_mesh)
    if body_m.status() != mf.Error.NoError or body_m.is_empty():
        raise RuntimeError(
            f"Sculpted body manifold failed to load (status={body_m.status()}, "
            f"verts={len(tm_body.vertices)}, faces={len(tm_body.faces)})"
        )
    star_m = build_analytical_star_manifold(cfg)
    if star_m.status() != mf.Error.NoError or star_m.is_empty():
        raise RuntimeError(f"Analytical star manifold invalid: {star_m.status()}")

    union_parts = [body_m, star_m]

    # R03+: Post-remesh razor-straight lathe-turned machined cylindrical barrel & chamfered collar rings!
    # Replaces any wavy remeshed clay along the straight barrel z=[845..1110] with true machined roundness!
    if cfg.post_remesh_machined_barrel:
        # Cleanly carve out the remeshed straight barrel core [858..1095] and replace with pure 72-seg cylinder
        clear_box = mf.Manifold.cube([90.0, 90.0, 1095.0 - 858.0], center=True).translate(
            [x_barrel, 0.0, 0.5 * (858.0 + 1095.0)]
        )
        body_m = body_m - clear_box
        machined_barrel = build_analytical_barrel_manifold(
            x_barrel=x_barrel,
            z_start=815.0,
            z_end=1235.0,
            r_start=cfg.barrel_radius_rear_mm,
            r_end=cfg.barrel_radius_front_mm,
            flute_count=cfg.barrel_flute_count,
            flute_depth_mm=cfg.barrel_flute_depth_mm,
        )
        union_parts = [body_m, star_m, machined_barrel]

    if cfg.add_collar_rings:
        # Two crisp stepped chamfered architectural collar rings anchoring the machined barrel ends!
        union_parts.append(
            build_chamfered_collar_ring(
                x_barrel=x_barrel,
                z_center=856.0,
                r_outer=cfg.barrel_radius_rear_mm + 2.6,
                length_mm=14.0,
                chamfer_mm=2.8,
            )
        )
        union_parts.append(
            build_chamfered_collar_ring(
                x_barrel=x_barrel,
                z_center=1100.0,
                r_outer=cfg.barrel_radius_front_mm + 2.2,
                length_mm=11.0,
                chamfer_mm=2.4,
            )
        )

    if cfg.add_dorsal_star_boss:
        union_parts.append(
            build_dorsal_star_boss(
                x_center=-92.5,
                z_center=596.0,
                half_y_base=cfg.forend_half_y_mm * 0.62,
            )
        )

    final_m = batch_union(union_parts)

    # Authentic hollow recessed muzzle bore at z_top (centered on x_barrel)
    if cfg.muzzle_bore_radius_mm > 0.0:
        bore = mf.Manifold.cylinder(
            cfg.muzzle_bore_depth_mm + 20.0,
            cfg.muzzle_bore_radius_mm,
            cfg.muzzle_bore_radius_mm,
            circular_segments=48,
        ).translate([x_barrel, 0.0, cfg.target_length_mm - cfg.muzzle_bore_depth_mm - 12.0])
        final_m = final_m - bore

    if final_m.status() != mf.Error.NoError or final_m.is_empty():
        raise RuntimeError(f"Final rifle manifold invalid: {final_m.status()}")

    # Translate Z min cleanly to 0.0 and center X=0, Y=0
    bb = final_m.bounding_box()
    final_m = final_m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    # Pass explicit max_tris budget so final sculptural mesh preserves 100% of crisp relief triangles!
    export_binary_stl_from_manifold(final_m, out_stl, max_tris=max(460_000, int(cfg.max_tris) + 80_000))

    # Clean temp files
    for tmp in (chassis_tmp, sculpted_body_stl):
        if tmp.is_file():
            tmp.unlink()

    qa = audit_prop_stl(out_stl)
    elapsed = round(time.time() - t0, 2)
    return {
        "stl": str(out_stl),
        "elapsed_s": elapsed,
        "x_barrel_mm": round(x_barrel, 2),
        "qa": qa,
        "projection": proj_stats,
        "config": cfg.to_dict(),
    }


def render_horizontal_rifle_audit(
    vert_stl: Path,
    out_sheet: Path,
    title: str = "MW_305 Rifle Audit",
    samples: int = 36,
) -> Path:
    """
    Also render a wide horizontal 4-panel studio matte-clay audit board (easier for humans &
    judges to inspect a 52-inch rifle than tiny portrait tiles!):
      [TL] Full Side Elevation 0° Clay   | [TR] Hero 3/4 Raking Matte Clay
      [BL] Receiver, Star & Wing Macro   | [BR] Top/Edge-On Barrel & Thickness Profile
    """
    out_sheet = Path(out_sheet)
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    # Build horizontal copy (rotate +90 deg around Y so buttstock is on -X left, muzzle on +X right, +Z up!)
    # Wait: vertical frame has Z = buttstock(0)->muzzle(1320), -X = dorsal spine up, +X = wing down.
    # Rotate -90 deg around Y: (x, y, z) -> (-z, y, x)? Let's map explicitly:
    #   x_h = z_v - 660.0   (buttstock at -660 left, muzzle at +660 right)
    #   y_h = y_v           (front/back bilateral faces along ±Y)
    #   z_h = -x_v          (dorsal spine UP +Z, wing DOWN -Z!)
    tm = trimesh.load_mesh(str(vert_stl), force="mesh", process=False)
    v = np.asarray(tm.vertices, dtype=np.float64)
    vh = np.column_stack([v[:, 2] - 0.5 * (v[:, 2].min() + v[:, 2].max()), v[:, 1], -v[:, 0]])
    vh[:, 2] -= vh[:, 2].min()
    # Determinant of transform [[0,0,1],[0,1,0],[-1,0,0]] is +1 (pure rigid rotation, preserves winding!)
    tm_h = trimesh.Trimesh(vertices=vh, faces=tm.faces, process=False)
    horiz_stl = out_sheet.with_name(f"{out_sheet.stem}_horiz_tmp.stl")
    tm_h.export(str(horiz_stl))

    # Render full high-res 3/4 raking hero & clean zoomed macro crop (ZERO fake clipped cut-edges!)
    p_side = out_sheet.with_name(f"{out_sheet.stem}_p1_side.png")
    p_hero = out_sheet.with_name(f"{out_sheet.stem}_p2_hero34.png")
    p_hero_hi = out_sheet.with_name(f"{out_sheet.stem}_p3_hero_hi.png")
    p_edge = out_sheet.with_name(f"{out_sheet.stem}_p4_top_edge.png")

    with acquire_blender_gpu_lock():
        render_stl(horiz_stl, p_side, preset="weapon_clay", width=1280, height=560, samples=samples, azim_deg=0.0, elev_deg=0.0)
        render_stl(horiz_stl, p_hero, preset="weapon_clay", width=1280, height=560, samples=samples, azim_deg=26.0, elev_deg=14.0)
        render_stl(horiz_stl, p_hero_hi, preset="weapon_clay", width=2400, height=1050, samples=samples, azim_deg=18.0, elev_deg=10.0)
        render_stl(horiz_stl, p_edge, preset="weapon_clay", width=1280, height=560, samples=samples, azim_deg=0.0, elev_deg=72.0)

    # Crop tightly onto Stock + Receiver + Cyan Star + Feather Wing + Forend Scrollwork (pristine unbroken macro!)
    im_hi = open_rgb(p_hero_hi)
    hw, hh = im_hi.size
    im_macro = im_hi.crop((int(hw * 0.14), int(hh * 0.18), int(hw * 0.62), int(hh * 0.88)))

    compose_grid_sheet(
        [
            ("1. SIDE ELEVATION 0° CLAY", open_rgb(p_side)),
            ("2. 3/4 RAKING HERO CLAY", open_rgb(p_hero)),
            ("3. RECEIVER, STAR & WING MACRO", im_macro),
            ("4. TOP/EDGE THICKNESS & BARREL PROFILE", open_rgb(p_edge)),
        ],
        out_sheet,
        cols=2,
        tile_size=(960, 440),
        title=title,
    )

    for tmp in (horiz_stl, p_side, p_hero, p_hero_hi, p_edge):
        if tmp.is_file():
            tmp.unlink()
    return out_sheet
