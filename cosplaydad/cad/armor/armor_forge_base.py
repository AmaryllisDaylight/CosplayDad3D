#!/usr/bin/env python3
"""
EmberCore Programmatic Armor Forge Library (`embercore_armor_forge.py`)
=======================================================================
Modular, zero-Tripo, pure-analytical `manifold3d` + `numpy` + `scipy` CAD toolkit
for breaking down ANY dark-forge cosplay armor render into reusable sections and
compositing them into watertight, adult-wearable, 3-layer illuminated armor STLs.

Six Core Foundational Engines:
  1. `SilhouetteBorderSweeper`   — Arbitrary closed gothic contours (pointed lancets,
                                   gull-wing arches, 5-point dragon-tooth scalloped hems)
                                   with exact mitered corners & crisp forged bevels.
  2. `CoonsBayMorpher`           — Maps normalized `(u, v)` filigree skeletons into ANY
                                   curved 3-sided or 4-sided bay (morph centerlines FIRST,
                                   sweep constant-mm FDM-safe forged ribs AFTER!).
  3. `HollowBubbleDiffuserEngine`— Generates Kevin's 2-layer "Blown-Bubble" air-gap PETG
                                   diffuser directly from the exact 2D aperture SDF
                                   (solid contact on ribs, trapped hollow air pillows
                                   inflated smoothly inside every filigree window!).
  4. `ParametricSurfaceWarper`   — Exact `P(u, v) + z * N(u, v)` warper with adaptive
                                   edge subdivision onto Tapered Elliptical Cones (bracers/
                                   greaves), Compound Elliptical Domes (pauldrons), or
                                   Bicubic Patches (chestplates) — zero radial alignment
                                   drift between Outer Armor, Diffuser, and Inner LED Shell!
  5. `ShingledTierComposer`      — Layered overlapping plate tiers (`3-5 mm` radial shingle
                                   steps), gull-wing divider arches with wing-spurs,
                                   projecting 3D Gothic divider beaks, and medial keels.
  6. `AutoHardwareRig`           — Surface-normal-aligned captive M3 bosses, magnet sockets,
                                   and hidden underside 1-inch strap bridges locked strictly
                                   to non-lit solid divider/frame coordinates (0% light blocked).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
from typing import Callable

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import cap_primitives_lib as cp
import build_flat_filigree_panel_study as ff


# ==============================================================================
# TOOL 1: ARBITRARY CLOSED-CONTOUR GOTHIC SILHOUETTE BORDER SWEEPER
# ==============================================================================
def ensure_ccw_2d(pts_xy: np.ndarray) -> np.ndarray:
    """Ensure a closed 2D polygon loop is ordered Counter-Clockwise (signed area > 0)."""
    p = np.asarray(pts_xy, dtype=np.float64)
    x, y = p[:, 0], p[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return p if area2 >= 0.0 else p[::-1].copy()


def build_closed_piecewise_contour(
    segments: list[tuple[list[tuple[float, float]], int]],
) -> tuple[np.ndarray, list[int]]:
    """
    Build a closed 2D gothic silhouette from smooth spline segments meeting at explicit SHARP CUSPS!
    Each segment is `(ctrl_pts, seg_samples)` where consecutive segments share their endpoint.
    Returns `(pts_xy_ccw, sharp_corner_indices)`.
    """
    chunks: list[np.ndarray] = []
    sharp_indices: list[int] = []
    idx_cursor = 0
    for seg_i, (ctrl, n_seg) in enumerate(segments):
        if len(ctrl) == 2:
            p0, p1 = np.asarray(ctrl[0], dtype=np.float64), np.asarray(ctrl[1], dtype=np.float64)
            t = np.linspace(0.0, 1.0, n_seg, endpoint=False)[:, None]
            c = p0 * (1.0 - t) + p1 * t
        else:
            full = ff.build_catmull_rom_chain(ctrl, seg_samples=max(4, n_seg // max(1, len(ctrl) - 1)))
            c = full[:-1]
        sharp_indices.append(idx_cursor)
        chunks.append(c)
        idx_cursor += len(c)
    pts = np.vstack(chunks)
    # Remove any duplicate adjacent vertices
    diffs = np.linalg.norm(np.roll(pts, -1, axis=0) - pts, axis=1)
    keep = diffs > 1e-5
    pts = pts[keep]
    pts = ensure_ccw_2d(pts)
    return pts, sharp_indices


def build_clipper_bezel_border(
    outer_loop_xy: np.ndarray,
    bezel_w: float = 8.0,
    z_floor: float = 0.0,
    z_skirt: float = 4.5,
    z_peak: float = 7.2,
    ridge_d_out: float = 2.4,
    ridge_land_w: float = 1.0,
    channel_z: float = 5.0,
    inner_bead_z: float = 5.5,
    n_bevel_steps: int = 8,
    miter_limit: float = 2.15,
    name: str = "clipper_gothic_bezel",
) -> mf.Manifold:
    """
    INDUSTRIAL-GRADE TOOL 1 (`SilhouetteBorderSweeper` v2):
    Builds a crisp stepped, 45-degree beveled Gothic armor bezel around ANY arbitrary closed
    2D silhouette (including ultra-acute dragon-tooth spikes & sharp lancet wingtips!) using
    C++ Clipper2 exact polygon offsetting (`mf.CrossSection.offset`).

    Mathematically IMMUNE to inner-corner bowties, flipped faces, and non-manifold edges!
    """
    pts = ensure_ccw_2d(outer_loop_xy)
    cs_out = mf.CrossSection([pts.tolist()])
    cs_in = cs_out.offset(-bezel_w, mf.JoinType.Miter, miter_limit)
    cs_band = cs_out - cs_in

    layers: list[mf.Manifold] = []
    # 1. Sturdy flat-backed vertical skirt (`z_floor -> z_skirt`)
    skirt_h = max(0.5, z_skirt - z_floor)
    layers.append(mf.Manifold.extrude(cs_band, skirt_h, 1).translate([0.0, 0.0, z_floor]))

    # 2. Outer forged bevel rising smoothly from `z_skirt` -> `z_peak` via exact Clipper2 mitered offset slices!
    #    Outer edge steps inward `0 -> ridge_d_out`; inner edge of main ridge steps outward `0.62*bezel_w -> ridge_d_out + ridge_land_w`!
    d_chan_out = min(bezel_w - 2.0, ridge_d_out + ridge_land_w + 1.8)
    dz = (z_peak - z_skirt) / n_bevel_steps
    for s in range(n_bevel_steps):
        t0 = s / n_bevel_steps
        t1 = (s + 1) / n_bevel_steps
        tm = 0.5 * (t0 + t1)
        do = ridge_d_out * tm
        di = d_chan_out + (ridge_d_out + ridge_land_w - d_chan_out) * tm
        if di <= do + 0.15:
            di = do + 0.15
        c_o = cs_out if do < 1e-4 else cs_out.offset(-do, mf.JoinType.Miter, miter_limit)
        c_i = cs_out.offset(-di, mf.JoinType.Miter, miter_limit)
        ring = c_o - c_i
        if ring.area() > 0.1:
            # Tiny 0.06 mm overlap below ensures strictly watertight C++ union across bevel slices!
            layers.append(mf.Manifold.extrude(ring, dz + 0.06, 1).translate([0.0, 0.0, z_skirt + s * dz - 0.04]))

    # 3. Recessed channel floor & raised inner ember-catching bead along the aperture rim!
    if channel_z > z_skirt + 0.1:
        layers.append(mf.Manifold.extrude(cs_band, channel_z - z_skirt + 0.08, 1).translate([0.0, 0.0, z_skirt - 0.05]))
    if inner_bead_z > max(z_skirt, channel_z) + 0.1 and bezel_w >= 6.0:
        d_b0 = max(d_chan_out + 0.4, bezel_w - 2.0)
        d_b1 = bezel_w - 0.4
        if d_b1 > d_b0 + 0.25:
            c_bo = cs_out.offset(-d_b0, mf.JoinType.Miter, miter_limit)
            c_bi = cs_out.offset(-d_b1, mf.JoinType.Miter, miter_limit)
            bead_ring = c_bo - c_bi
            if bead_ring.area() > 0.1:
                z_b0 = max(z_skirt, channel_z) - 0.08
                layers.append(mf.Manifold.extrude(bead_ring, inner_bead_z - z_b0, 1).translate([0.0, 0.0, z_b0]))

    return clean_manifold_components(cp.batch_add(layers), min_vol_mm3=1.0)


def sweep_closed_silhouette_border(
    outer_loop_xy: np.ndarray,
    profile_dz: list[tuple[float, float]],
    miter_limit: float = 2.15,
    z_offset: float = 0.0,
    name: str = "gothic_silhouette_border",
) -> mf.Manifold:
    """
    Sweep an arbitrary stepped forged bezel cross-section `profile_dz = [(d_inward, z), ...]`
    around ANY closed 2D gothic silhouette `outer_loop_xy` (pointed lancets, scalloped hems,
    curved pauldrons, winged gauntlets) using exact angle-bisector miter offsets!

    `d_inward = 0.0` lies directly on `outer_loop_xy`; positive `d_inward` offsets INWARD
    along the interior miter bisector (clamped gracefully by `miter_limit` on acute cusps so
    dragon-tooth tips stay crisp and never self-intersect!).
    """
    pts = ensure_ccw_2d(outer_loop_xy)
    n = len(pts)
    prof = np.asarray(profile_dz, dtype=np.float64)
    k = len(prof)

    # Compute exact inward unit edge normals & angle-bisector miter vectors
    p_prev = np.roll(pts, 1, axis=0)
    p_next = np.roll(pts, -1, axis=0)
    e_in = pts - p_prev
    e_out = p_next - pts
    e_in /= np.maximum(np.linalg.norm(e_in, axis=1, keepdims=True), 1e-12)
    e_out /= np.maximum(np.linalg.norm(e_out, axis=1, keepdims=True), 1e-12)

    # For CCW polygon, left-hand normal (-ty, tx) points INWARD!
    n_in = np.column_stack([-e_in[:, 1], e_in[:, 0]])
    n_out = np.column_stack([-e_out[:, 1], e_out[:, 0]])

    bis = n_in + n_out
    bis_len = np.linalg.norm(bis, axis=1, keepdims=True)
    # Fallback for 180-deg hairline spikes
    bad = bis_len[:, 0] < 1e-6
    bis[bad] = n_out[bad]
    bis /= np.maximum(np.linalg.norm(bis, axis=1, keepdims=True), 1e-12)

    cos_half = np.einsum("ij,ij->i", bis, n_out)
    # Miter scale = 1 / cos(theta/2), safely clamped so ultra-sharp cusps stay solid & watertight
    miter_scale = np.clip(1.0 / np.maximum(cos_half, 0.28), 0.75, miter_limit)
    miter_vec = bis * miter_scale[:, None]

    # Also prevent local inward self-intersection on tightly curved concave scallops by checking local radius!
    max_d = float(np.max(prof[:, 0]))
    if max_d > 1e-4:
        # Check neighbor chord spacing; lightly damp miter_vec if adjacent inner offset points cross
        inner_pts = pts + max_d * miter_vec
        seg_outer = np.roll(pts, -1, axis=0) - pts
        seg_inner = np.roll(inner_pts, -1, axis=0) - inner_pts
        dot_chk = np.einsum("ij,ij->i", seg_outer, seg_inner)
        if np.any(dot_chk < 0.0):
            # Smooth miter_vec only around inverted concave cusps
            for _ in range(4):
                inv_mask = (np.einsum("ij,ij->i", seg_outer, np.roll(pts + max_d * miter_vec, -1, axis=0) - (pts + max_d * miter_vec)) < 0.0)
                if not np.any(inv_mask):
                    break
                grow = inv_mask | np.roll(inv_mask, 1) | np.roll(inv_mask, -1)
                sm = 0.25 * np.roll(miter_vec, 1, axis=0) + 0.50 * miter_vec + 0.25 * np.roll(miter_vec, -1, axis=0)
                miter_vec[grow] = sm[grow]

    rings: list[np.ndarray] = []
    for i in range(n):
        p = pts[i]
        mv = miter_vec[i]
        ring = np.empty((k, 3), dtype=np.float64)
        for j, (d_in, z_val) in enumerate(prof):
            ring[j, 0] = p[0] + d_in * mv[0]
            ring[j, 1] = p[1] + d_in * mv[1]
            ring[j, 2] = z_val + z_offset
        rings.append(ring)

    return cp.build_lofted_solid(rings, cap_ends=False, closed_loop=True, name=name)


def extrude_closed_2d_polygon(
    loop_xy: np.ndarray,
    z_bottom: float,
    z_top: float,
    name: str = "poly_extrude",
) -> mf.Manifold:
    """Exact watertight 2D polygon extrusion via `manifold3d.CrossSection` (zero triangulation bugs!)."""
    pts = ensure_ccw_2d(loop_xy)
    cs = mf.CrossSection([pts.tolist()])
    solid = mf.Manifold.extrude(cs, float(z_top - z_bottom), n_divisions=1)
    if abs(z_bottom) > 1e-9:
        solid = solid.translate([0.0, 0.0, float(z_bottom)])
    return solid


# ==============================================================================
# TOOL 2: COONS-PATCH NON-RECTANGULAR BAY MORPHER (MORPH CURVES FIRST, SWEEP AFTER!)
# ==============================================================================
@dataclass
class CoonsBay2D:
    """
    Curvilinear 4-sided (or degenerate 3-sided Gothic Lancet!) 2D aperture bay parameterized
    by `(u, v) in [0, 1] x [0, 1]`:
      - `bottom_fn(u)`: bottom boundary curve (`v = 0`) from left (`u=0`) to right (`u=1`)
      - `top_fn(u)`:    top boundary curve (`v = 1`) from left (`u=0`) to right (`u=1`)
      - `left_fn(v)`:   left boundary curve (`u = 0`) from bottom (`v=0`) to top (`v=1`)
      - `right_fn(v)`:  right boundary curve (`u = 1`) from bottom (`v=0`) to top (`v=1`)
    """
    bottom_fn: Callable[[np.ndarray], np.ndarray]
    top_fn: Callable[[np.ndarray], np.ndarray]
    left_fn: Callable[[np.ndarray], np.ndarray]
    right_fn: Callable[[np.ndarray], np.ndarray]

    def eval_uv(self, uv: np.ndarray) -> np.ndarray:
        """Evaluate exact bilinearly-blended Coons patch mapping `uv [N, 2] -> xy [N, 2]`."""
        uv = np.asarray(uv, dtype=np.float64)
        u = uv[:, 0]
        v = uv[:, 1]
        u_col = u[:, None]
        v_col = v[:, None]

        b_u = self.bottom_fn(u)
        t_u = self.top_fn(u)
        l_v = self.left_fn(v)
        r_v = self.right_fn(v)

        c00 = self.bottom_fn(np.array([0.0]))[0]
        c10 = self.bottom_fn(np.array([1.0]))[0]
        c01 = self.top_fn(np.array([0.0]))[0]
        c11 = self.top_fn(np.array([1.0]))[0]

        ruled_u = (1.0 - v_col) * b_u + v_col * t_u
        ruled_v = (1.0 - u_col) * l_v + u_col * r_v
        bilinear = (
            (1.0 - u_col) * (1.0 - v_col) * c00
            + u_col * (1.0 - v_col) * c10
            + (1.0 - u_col) * v_col * c01
            + u_col * v_col * c11
        )
        return ruled_u + ruled_v - bilinear


def morph_normalized_filigree_into_bay(
    curves_uv: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, str, str, float, float]],
    bay: CoonsBay2D,
    min_half_w_mm: float = 1.05,
    skirt_z: float = 1.90,
    z_floor: float = 0.0,
    z_scale: float = 1.0,
    prefix: str = "bay",
) -> list[mf.Manifold]:
    """
    KEY PROGRAMMATIC PRINCIPLE:
      1. Morph normalized `(u, v) in [0, 1]^2` curve CENTERLINES through `bay.eval_uv(...)` FIRST.
      2. Re-sample uniformly by physical arc-length in mm.
      3. Sweep CONSTANT-MM FDM-SAFE forged hollow-ground gothic ribs (`half_w >= min_half_w_mm`) AFTER!

    Guarantees that pointed lancet tips, curved crescents, and tapered wings NEVER squish
    filigree walls below 0.4 mm FDM nozzle printability!
    """
    parts: list[mf.Manifold] = []
    for key, (pts_uv, hw, hz, sc, ec, hol, asym) in curves_uv.items():
        pts_xy = bay.eval_uv(pts_uv)
        # Re-sample uniformly in physical mm after morphing so bevel density stays uniform
        n_samp = max(24, len(pts_xy))
        p_u, s_new = ff.resample_polyline_arclen(pts_xy, n_samp)
        s_old = np.linspace(0.0, 1.0, len(hw))
        hw_m = np.maximum(np.interp(s_new, s_old, hw), min_half_w_mm)
        hz_m = z_floor + (np.interp(s_new, s_old, hz) - z_floor) * z_scale
        parts.append(
            ff.sweep_forged_openwork_rib(
                p_u,
                half_w=hw_m,
                height_z=hz_m,
                skirt_z=skirt_z,
                hollow_ground=hol,
                start_cap=sc,
                end_cap=ec,
                z_floor=z_floor,
                asym_bias=asym,
                name=f"{prefix}_{key}",
            )
        )
    return parts


def get_dragon_spine_quadrant_uv() -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, str, str, float, float]]:
    """
    Export our TFC-certified (`9.6/10`) `#03 Dragon Spine & Clothoid S-Scrolls` upper-right quadrant
    in clean normalized `(u, v) in [0, 1]^2` coordinates so it can morph into ANY curved bay!
    """
    hx, hy = 41.6, 66.6
    raw = ff.build_quadrant_scrollwork_ur_v3(inner_hx=hx, inner_hy=hy, z_floor=0.0)
    out = {}
    for k, (pts, hw, hz, sc, ec, hol, asym) in raw.items():
        uv = np.column_stack([pts[:, 0] / hx, pts[:, 1] / hy])
        out[k] = (uv, hw, hz, sc, ec, hol, asym)
    return out


# ==============================================================================
# TOOL 3: PROGRAMMATIC "BLOWN-BUBBLE" DOUBLE-LAYER AIR-GAP DIFFUSER ENGINE
# ==============================================================================
def rasterize_mesh_xy_footprint(
    solid: mf.Manifold,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    px_per_mm: float = 4.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Rasterize the exact solid XY footprint of a flat openwork manifold onto a high-res grid
    (`px_per_mm = 4.0` -> `0.25 mm` precision!). Returns `(solid_mask_bool[ny, nx], xs[nx], ys[ny])`.
    """
    nx = int(round((x_max - x_min) * px_per_mm)) + 1
    ny = int(round((y_max - y_min) * px_per_mm)) + 1
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    # Project upward-facing triangles
    nz = (v1[:, 0] - v0[:, 0]) * (v2[:, 1] - v0[:, 1]) - (v1[:, 1] - v0[:, 1]) * (v2[:, 0] - v0[:, 0])
    up_tris = tris[nz > 1e-6]

    img = Image.new("L", (nx, ny), 0)
    draw = ImageDraw.Draw(img)
    sx = (nx - 1) / (x_max - x_min)
    sy = (ny - 1) / (y_max - y_min)
    for t in up_tris:
        pts_px = [((verts[vi, 0] - x_min) * sx, (verts[vi, 1] - y_min) * sy) for vi in t]
        draw.polygon(pts_px, fill=255)
    mask = np.asarray(img) > 128
    xs = np.linspace(x_min, x_max, nx)
    ys = np.linspace(y_min, y_max, ny)
    return mask, xs, ys


def build_heightfield_slab_manifold(
    xs: np.ndarray,
    ys: np.ndarray,
    z_bot_grid: np.ndarray,
    z_top_grid: np.ndarray,
    name: str = "hf_slab",
) -> mf.Manifold:
    """
    Construct an exact watertight manifold slab between two smooth heightfields `z_bot_grid[ny, nx]`
    and `z_top_grid[ny, nx]` (requires `z_top_grid > z_bot_grid + 1e-4` everywhere!).
    """
    ny, nx = z_top_grid.shape
    xx, yy = np.meshgrid(xs, ys)
    top_v = np.column_stack([xx.ravel(), yy.ravel(), z_top_grid.ravel()])
    bot_v = np.column_stack([xx.ravel(), yy.ravel(), z_bot_grid.ravel()])
    n_pts = nx * ny
    verts = np.vstack([bot_v, top_v])

    # Vectorized top & bottom quad triangulation (blazing fast in numpy!)
    jj, ii = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
    i00 = (jj * nx + ii).ravel()
    i10 = i00 + 1
    i01 = i00 + nx
    i11 = i01 + 1

    # Top face (+Z normal: CCW in XY -> i00, i10, i11 and i00, i11, i01)
    t_top1 = np.column_stack([n_pts + i00, n_pts + i10, n_pts + i11])
    t_top2 = np.column_stack([n_pts + i00, n_pts + i11, n_pts + i01])
    # Bottom face (-Z normal: CW in XY -> i00, i11, i10 and i00, i01, i11)
    t_bot1 = np.column_stack([i00, i11, i10])
    t_bot2 = np.column_stack([i00, i01, i11])

    # 4 perimeter walls (outward normals!)
    sides: list[np.ndarray] = []
    # South (j=0, i=0..nx-2, outward -Y)
    si = np.arange(nx - 1)
    sides.append(np.column_stack([si, si + 1, n_pts + si + 1]))
    sides.append(np.column_stack([si, n_pts + si + 1, n_pts + si]))
    # North (j=ny-1, i=0..nx-2, outward +Y)
    ni = (ny - 1) * nx + np.arange(nx - 1)
    sides.append(np.column_stack([ni, n_pts + ni + 1, ni + 1]))
    sides.append(np.column_stack([ni, n_pts + ni, n_pts + ni + 1]))
    # West (i=0, j=0..ny-2, outward -X)
    wi = np.arange(ny - 1) * nx
    sides.append(np.column_stack([wi, n_pts + wi + nx, wi + nx]))
    sides.append(np.column_stack([wi, n_pts + wi, n_pts + wi + nx]))
    # East (i=nx-1, j=0..ny-2, outward +X)
    ei = np.arange(ny - 1) * nx + (nx - 1)
    sides.append(np.column_stack([ei, ei + nx, n_pts + ei + nx]))
    sides.append(np.column_stack([ei, n_pts + ei + nx, n_pts + ei]))

    tris = np.vstack([t_top1, t_top2, t_bot1, t_bot2] + sides).astype(np.int64)
    return qa.verts_tris_to_manifold(verts, tris, name=name)


def build_blown_bubble_diffuser(
    armor_solid: mf.Manifold,
    outer_w: float,
    outer_h: float,
    frame_seat_inset: float = 3.6,
    xy_clearance_mm: float = 0.42,
    back_wall_mm: float = 0.84,
    front_wall_mm: float = 0.84,
    max_bubble_lift_mm: float = 3.20,
    bubble_rise_slope: float = 0.72,
    z_armor_base: float = 0.0,
    grid_res_mm: float = 0.55,
    outer_clip_poly: np.ndarray | None = None,
) -> tuple[mf.Manifold, dict[str, float]]:
    """
    TOOL 3 — Kevin's 2-Layer "Blown-Bubble" Air-Gap Optical Diffuser Generator!

    Physics & Mechanics:
      - Back continuous optical sheet sits strictly behind the armor (`Z_back = z_armor_base - back_wall_mm - contact_web`).
      - Behind EVERY solid filigree rib (`SDF <= xy_clearance_mm`), front & back PETG sheets fuse solidly
        together (`thickness = back_wall + front_wall = 1.68 mm` rigid optical backing plate touching the
        back of the armor cleanly!).
      - Inside EVERY pierced filigree aperture (`SDF > xy_clearance_mm`), the front PETG skin inflates
        smoothly upward like a soap bubble right INTO the filigree opening (`+max_bubble_lift_mm` above
        `Z = 0` armor bed!), trapping a real enclosed **hollow air cavity (`n = 1.00` air between
        `n = 1.57` PETG walls → 4 optical refractive interfaces!)** inside every glow window!
      - Printable flat face-up with ZERO internal supports (`bubble_rise_slope <= 0.75` ≈ `37°` dome rise!).

    Returns `(diffuser_manifold, telemetry_dict)`.
    """
    hx = 0.5 * outer_w - frame_seat_inset
    hy = 0.5 * outer_h - frame_seat_inset
    px_per_mm = 1.0 / grid_res_mm

    solid_mask, xs, ys = rasterize_mesh_xy_footprint(
        armor_solid, -hx, hx, -hy, hy, px_per_mm=px_per_mm
    )
    # Exact Euclidean distance (in mm) INSIDE open filigree apertures from nearest solid metalwork edge!
    open_mask = ~solid_mask
    dist_px = distance_transform_edt(open_mask)
    dist_mm = dist_px * grid_res_mm

    # Subtract `xy_clearance_mm` + `0.25 mm` filter guard so bubbles stay strictly clear of filigree sidewalls!
    d_clear = np.maximum(0.0, dist_mm - (xy_clearance_mm + 0.25))

    # Smooth soap-bubble inflation profile: `h_lift(d) = H_max * tanh(slope * d / H_max)`
    h_raw = max_bubble_lift_mm * np.tanh((bubble_rise_slope * d_clear) / max(max_bubble_lift_mm, 1e-4))
    h_bubble = gaussian_filter(h_raw, sigma=1.05)
    # Hard mathematical zero-collision guard: bubble skin strictly <= 0 anywhere within `xy_clearance_mm` of metal!
    guard_ramp = np.clip((dist_mm - xy_clearance_mm) / 0.65, 0.0, 1.0)
    guard_ramp = guard_ramp * guard_ramp * (3.0 - 2.0 * guard_ramp)
    h_bubble *= guard_ramp
    # Smooth zero-taper at outer frame seat perimeter (`2.0 mm` rim flange stays flat to seat under frame!)
    xx, yy = np.meshgrid(xs, ys)
    edge_margin = np.minimum(hx - np.abs(xx), hy - np.abs(yy))
    rim_blend = np.clip((edge_margin - 0.8) / 2.2, 0.0, 1.0)
    rim_blend = rim_blend * rim_blend * (3.0 - 2.0 * rim_blend)
    h_bubble *= rim_blend

    # Z-coordinate stack (relative to `z_armor_base = 0.0` where armor sits!):
    #   - Diffuser sits tucked behind armor (`Z_contact = z_armor_base - 0.15 mm` for clean assembly clearance)
    #   - Continuous flat back sheet bottom: `Z_bot = Z_contact - (back_wall_mm + front_wall_mm)`?
    #   - Even better: where solid metal sits (`h_bubble == 0`), front & back sheets touch solidly with
    #     total thickness `t_base = back_wall_mm + 0.60 mm = 1.44 mm` (`Z_bot = -1.60 mm`, `Z_top_base = -0.16 mm`).
    #   - Where a bubble blows upward (`h_bubble > 0`), outer skin rises to `Z_top = Z_top_base + h_bubble`,
    #     while inner air cavity spans from `Z_cav_bot = Z_bot + back_wall_mm` up to `Z_cav_top = Z_top - front_wall_mm`!
    z_top_base = z_armor_base - 0.16
    z_bot_val = z_top_base - (back_wall_mm + 0.60)  # 1.44 mm solid contact plate behind metal ribs!
    z_outer_top = z_top_base + h_bubble
    z_outer_bot = np.full_like(z_outer_top, z_bot_val)

    outer_solid = build_heightfield_slab_manifold(xs, ys, z_outer_bot, z_outer_top, name="bubble_outer_solid")

    # Build enclosed hollow air cavities strictly where `z_cav_top - z_cav_bot >= 0.45 mm`!
    z_cav_bot_val = z_bot_val + back_wall_mm
    z_cav_top = np.maximum(z_cav_bot_val + 0.02, z_outer_top - front_wall_mm)
    has_air = (z_outer_top - front_wall_mm) > (z_cav_bot_val + 0.45)

    # Subtract air cavity ONLY across connected bubble zones using exact C++ boolean difference!
    # Trick for ultra-clean zero-artifact boolean: lower `z_cav_top` below `z_cav_bot_val` where `~has_air`
    # by building a mask-clipped cavity solid or building individual bubble dome cavities!
    # Cleanest mathematically guaranteed watertight method:
    #   For each connected air pocket (`scipy.ndimage.label(has_air)`), crop its tight local bounding box,
    #   build a smooth pillow cavity (pinched shut to zero thickness at its boundary via `min_thk`), and union!
    from scipy.ndimage import label as cc_label
    lbl_grid, n_pockets = cc_label(has_air)
    cavity_parts: list[mf.Manifold] = []
    air_vol_mm3 = 0.0
    max_air_gap_mm = 0.0

    for pid in range(1, n_pockets + 1):
        pmask = lbl_grid == pid
        if int(np.sum(pmask)) < 12:
            continue
        ys_i, xs_i = np.where(pmask)
        j0 = max(0, int(ys_i.min()) - 2)
        j1 = min(len(ys) - 1, int(ys_i.max()) + 2)
        i0 = max(0, int(xs_i.min()) - 2)
        i1 = min(len(xs) - 1, int(xs_i.max()) + 2)

        sub_xs = xs[i0 : i1 + 1]
        sub_ys = ys[j0 : j1 + 1]
        sub_top = z_outer_top[j0 : j1 + 1, i0 : i1 + 1] - front_wall_mm
        # Smooth air gap thickness inside this pocket (`0` outside pocket!)
        sub_gap = np.maximum(0.0, sub_top - z_cav_bot_val)
        # Apply smooth envelope mask so pocket closes gently into a lens/pillow shape (zero sharp slivers!)
        sub_gap = np.where(pmask[j0 : j1 + 1, i0 : i1 + 1], sub_gap, 0.0)
        p_max = float(np.max(sub_gap))
        if p_max < 0.45:
            continue
        max_air_gap_mm = max(max_air_gap_mm, p_max)
        # Build symmetric lens-shaped air cavity around `z_mid` (clamped inside `[z_cav_bot_val, sub_top]`)
        # Using a positive-thickness slab clipped cleanly at `z_cav_bot_val` so it's 100% strictly inside `outer_solid`!
        # Lower non-pocket floor to `z_cav_bot_val - 0.15`, then intersect with half-space `Z >= z_cav_bot_val`!
        cav_top_grid = z_cav_bot_val - 0.15 + np.where(sub_gap > 0.02, sub_gap + 0.15, 0.0)
        cav_bot_grid = np.full_like(cav_top_grid, z_cav_bot_val - 0.55)
        raw_cav = build_heightfield_slab_manifold(sub_xs, sub_ys, cav_bot_grid, cav_top_grid, name=f"air_cav_{pid}")
        clip_hi = mf.Manifold.cube([float(sub_xs[-1] - sub_xs[0] + 4.0), float(sub_ys[-1] - sub_ys[0] + 4.0), 20.0], center=False).translate(
            [float(sub_xs[0] - 2.0), float(sub_ys[0] - 2.0), float(z_cav_bot_val)]
        )
        clean_cav = raw_cav ^ clip_hi
        if not clean_cav.is_empty() and clean_cav.volume() > 0.5:
            air_vol_mm3 += float(clean_cav.volume())
            cavity_parts.append(clean_cav)

    if cavity_parts:
        all_cavities = cp.batch_add(cavity_parts)
        diffuser = outer_solid - all_cavities
    else:
        diffuser = outer_solid

    if outer_clip_poly is not None:
        clip_m = extrude_closed_2d_polygon(outer_clip_poly, z_bottom=z_bot_val - 5.0, z_top=z_armor_base + max_bubble_lift_mm + 5.0)
        diffuser = diffuser ^ clip_m

    telemetry = {
        "n_air_pockets": float(len(cavity_parts)),
        "total_air_volume_mm3": air_vol_mm3,
        "max_air_gap_mm": max_air_gap_mm,
        "max_bubble_top_z_mm": float(np.max(z_outer_top)),
        "back_sheet_z_mm": float(z_bot_val),
        "solid_volume_mm3": float(diffuser.volume()),
    }
    return diffuser, telemetry


# ==============================================================================
# TOOL 4: EXACT PARAMETRIC SURFACE WARPER (`P(u, v) + z * N(u, v)`)
# ==============================================================================
class CarrierSurface:
    """Abstract anatomical carrier surface mapping flat `(u, v)` mm coordinates + normal offset `z` into 3D."""

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Return `(P, T_u, T_v, N)` each `[N, 3]` where `N` is unit outward normal."""
        raise NotImplementedError

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        p, _, _, n = self.eval_frame(u, v)
        return p + z[:, None] * n


@dataclass
class TaperedEllipticalConeCarrier(CarrierSurface):
    """
    Anatomical Forearm Bracer (`MW_01`) & Shin Greave Carrier Surface!
    Maps flat panel coords `(u = arc_mm along circumference, v = axial_mm along forearm, z = radial_mm)`
    onto an exact tapered elliptical half-cone with optional localized bottom wrist flare AND
    upper elbow-coronet bell flare!
    """
    length_mm: float = 220.0
    rx_wrist: float = 36.0       # Half-width at wrist (`>= 66-72 mm` clear inner width!)
    ry_wrist: float = 29.0       # Half-depth at wrist (anatomical oval forearm!)
    rx_elbow: float = 50.0       # Half-width at elbow
    ry_elbow: float = 42.0       # Half-depth at elbow
    wrist_flare_mm: float = 4.5  # Smooth C^inf bottom cuff ergonomic wrist flare
    elbow_flare_mm: float = 0.0  # Optional outward bell-flare across top 30% (for Gothic elbow crowns!)
    arc_ref_radius: float = 43.0 # Reference radius converting flat `u` mm -> wrap angle `theta = u / arc_ref_radius`

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u = np.asarray(u, dtype=np.float64)
        v = np.asarray(v, dtype=np.float64)
        t = np.clip((v + 0.5 * self.length_mm) / self.length_mm, -0.25, 1.25)

        # Smooth wrist flare localized to bottom 22% (`t < 0.22`)
        flare_s = np.clip((0.22 - t) / 0.22, 0.0, 1.0)
        flare = self.wrist_flare_mm * (flare_s ** 3 * (10.0 - 15.0 * flare_s + 6.0 * flare_s ** 2))
        dflare_dv = np.where(
            (t > 0.0) & (t < 0.22),
            -self.wrist_flare_mm * (30.0 * flare_s ** 2 * (1.0 - flare_s) ** 2) / (0.22 * self.length_mm),
            0.0,
        )

        # Smooth upper elbow-coronet flare localized to top 32% (`t > 0.68`)
        ef_s = np.clip((t - 0.68) / 0.32, 0.0, 1.0)
        eflare = self.elbow_flare_mm * (ef_s ** 3 * (10.0 - 15.0 * ef_s + 6.0 * ef_s ** 2))
        deflare_dv = np.where(
            (t > 0.68) & (t < 1.0),
            self.elbow_flare_mm * (30.0 * ef_s ** 2 * (1.0 - ef_s) ** 2) / (0.32 * self.length_mm),
            0.0,
        )

        rx = self.rx_wrist + (self.rx_elbow - self.rx_wrist) * t + flare + 1.15 * eflare
        ry = self.ry_wrist + (self.ry_elbow - self.ry_wrist) * t + 0.75 * flare + 0.85 * eflare
        drx_dv = (self.rx_elbow - self.rx_wrist) / self.length_mm + dflare_dv + 1.15 * deflare_dv
        dry_dv = (self.ry_elbow - self.ry_wrist) / self.length_mm + 0.75 * dflare_dv + 0.85 * deflare_dv

        theta = u / self.arc_ref_radius
        st, ct = np.sin(theta), np.cos(theta)

        # Dorsal centerline at u=0 -> (0, +ry, v); +u wraps clockwise toward +X!
        px = rx * st
        py = ry * ct
        pz = v
        p = np.column_stack([px, py, pz])

        # Exact analytical partial derivatives dP/du and dP/dv
        tu = np.column_stack([(rx * ct) / self.arc_ref_radius, (-ry * st) / self.arc_ref_radius, np.zeros_like(u)])
        tv = np.column_stack([drx_dv * st, dry_dv * ct, np.ones_like(v)])
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-12)
        tv_unit = tv / np.maximum(np.linalg.norm(tv, axis=1, keepdims=True), 1e-12)

        # Outward normal = tv x tu -> check at (u=0): tv=(0, dry, 1), tu=(1, 0, 0) -> tv x tu = (0, 1, -dry) (+Y outward!)
        n = np.cross(tv, tu)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return p, tu, tv_unit, n


@dataclass
class CompoundEllipticalDomeCarrier(CarrierSurface):
    """
    Pole-Free Compound Double-Curved Shoulder Pauldron (`MW_02`) & Knee/Cowl Carrier Surface!
    Curved transversely across the deltoid (`dome_depth_x`) AND strongly longitudinally over the
    acromion (`dome_depth_y` -> `18-24 mm` authentic sagittal shoulder C-curve camber!),
    with ZERO north-pole pinching singularities!
    """
    rx_cap: float = 76.0         # Transverse curvature radius across shoulder
    ry_cap: float = 96.0         # Longitudinal arch radius over shoulder top -> upper arm
    dome_depth_x: float = 56.0   # Transverse wrap depth
    dome_depth_y: float = 64.0   # True sagittal shoulder C-curve camber (~20mm over 145mm span!)

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u = np.asarray(u, dtype=np.float64)
        v = np.asarray(v, dtype=np.float64)
        # Smooth orthogonal toroidal/ellipsoidal chart (pole-free everywhere!)
        phi = u / self.rx_cap
        psi = v / self.ry_cap
        # Scale transverse radius gently inward toward top/bottom poles of dome
        r_lat = self.rx_cap * (0.86 + 0.14 * np.cos(psi))
        dr_lat_dv = -0.14 * (self.rx_cap / self.ry_cap) * np.sin(psi)

        px = r_lat * np.sin(phi)
        py = self.dome_depth_x * np.cos(phi) + self.dome_depth_y * np.cos(psi)
        pz = self.ry_cap * np.sin(psi)
        p = np.column_stack([px, py, pz])

        du_x = (r_lat / self.rx_cap) * np.cos(phi)
        du_y = -(self.dome_depth_x / self.rx_cap) * np.sin(phi)
        tu = np.column_stack([du_x, du_y, np.zeros_like(u)])

        dv_x = dr_lat_dv * np.sin(phi)
        dv_y = -(self.dome_depth_y / self.ry_cap) * np.sin(psi)
        dv_z = np.cos(psi)
        tv = np.column_stack([dv_x, dv_y, dv_z])

        n = np.cross(tv, tu)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-12)
        tv /= np.maximum(np.linalg.norm(tv, axis=1, keepdims=True), 1e-12)
        return p, tu, tv, n


def subdivide_long_edges_manifold(solid: mf.Manifold, max_edge_mm: float = 2.8) -> tuple[np.ndarray, np.ndarray]:
    """
    Clean midpoint subdivision on any triangle with edge > `max_edge_mm` (preserving exact manifold
    connectivity via shared edge-midpoint dictionary!) so long flat frame rails & slabs warp onto
    curved cones/domes with silky smooth curvature and ZERO polygonal faceting!
    """
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)

    for _ in range(5):
        v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
        l01 = np.linalg.norm(v1 - v0, axis=1)
        l12 = np.linalg.norm(v2 - v1, axis=1)
        l20 = np.linalg.norm(v0 - v2, axis=1)
        need = (l01 > max_edge_mm) | (l12 > max_edge_mm) | (l20 > max_edge_mm)
        if not np.any(need):
            break

        # Split ALL edges > max_edge_mm (using longest-edge or full 1-to-4 / red-green conformal split!)
        # Exact conformal 1-to-2 / 1-to-3 / 1-to-4 split keeps 0 T-junctions & 100% watertightness!
        edge_mid: dict[tuple[int, int], int] = {}
        new_verts = verts.tolist()

        def get_mid(a: int, b: int) -> int:
            key = (a, b) if a < b else (b, a)
            mid = edge_mid.get(key)
            if mid is None:
                mid = len(new_verts)
                new_verts.append((0.5 * (verts[a] + verts[b])).tolist())
                edge_mid[key] = mid
            return mid

        # First mark every long edge globally
        long_edges: set[tuple[int, int]] = set()
        for idx in np.where(need)[0]:
            a, b, c = int(tris[idx, 0]), int(tris[idx, 1]), int(tris[idx, 2])
            for u, w, ln in ((a, b, l01[idx]), (b, c, l12[idx]), (c, a, l20[idx])):
                if ln > max_edge_mm:
                    long_edges.add((u, w) if u < w else (w, u))

        new_tris: list[tuple[int, int, int]] = []
        for t in tris:
            a, b, c = int(t[0]), int(t[1]), int(t[2])
            s_ab = ((a, b) if a < b else (b, a)) in long_edges
            s_bc = ((b, c) if b < c else (c, b)) in long_edges
            s_ca = ((c, a) if c < a else (a, c)) in long_edges
            cnt = int(s_ab) + int(s_bc) + int(s_ca)
            if cnt == 0:
                new_tris.append((a, b, c))
            elif cnt == 3:
                mab, mbc, mca = get_mid(a, b), get_mid(b, c), get_mid(c, a)
                new_tris.extend([(a, mab, mca), (mab, b, mbc), (mca, mbc, c), (mab, mbc, mca)])
            elif cnt == 1:
                if s_ab:
                    m = get_mid(a, b)
                    new_tris.extend([(a, m, c), (m, b, c)])
                elif s_bc:
                    m = get_mid(b, c)
                    new_tris.extend([(a, b, m), (a, m, c)])
                else:
                    m = get_mid(c, a)
                    new_tris.extend([(a, b, m), (m, b, c)])
            else:
                # 2 split edges -> clean 3-triangle fan (zero T-junctions!)
                if not s_ab:
                    mbc, mca = get_mid(b, c), get_mid(c, a)
                    new_tris.extend([(c, mca, mbc), (a, b, mbc), (a, mbc, mca)])
                elif not s_bc:
                    mab, mca = get_mid(a, b), get_mid(c, a)
                    new_tris.extend([(a, mab, mca), (mab, b, c), (mab, c, mca)])
                else:
                    mab, mbc = get_mid(a, b), get_mid(b, c)
                    new_tris.extend([(b, mbc, mab), (a, mab, mbc), (a, mbc, c)])

        verts = np.asarray(new_verts, dtype=np.float64)
        tris = np.asarray(new_tris, dtype=np.int64)

    return verts, tris


def warp_manifold_onto_carrier(
    flat_solid: mf.Manifold,
    carrier: CarrierSurface,
    z_offset: float = 0.0,
    max_edge_mm: float = 2.6,
    u_scale: float = 1.0,
    v_scale: float = 1.0,
    v_shift: float = 0.0,
    name: str = "warped_armor",
) -> mf.Manifold:
    """
    TOOL 4 — Exact Analytical Normal-Offset Surface Warper:
      `(x, y, z) -> P(x * u_scale, y * v_scale + v_shift) + (z + z_offset) * N(...)`

    Because Outer Armor, Hollow-Bubble Diffuser, and Inner LED Backing all warp through the
    EXACT SAME `CarrierSurface`, radial arc-length scaling is 100% mathematically exact!
    """
    verts, tris = subdivide_long_edges_manifold(flat_solid, max_edge_mm=max_edge_mm)
    u = verts[:, 0] * u_scale
    v = verts[:, 1] * v_scale + v_shift
    z = verts[:, 2] + z_offset
    warped_v = carrier.eval_xyz(u, v, z)
    return qa.verts_tris_to_manifold(warped_v, tris, name=name)


# ==============================================================================
# TOOL 5: SHINGLED MULTI-TIER COMPOSER & 3D HERO ACCENTS
# ==============================================================================
def build_gullwing_divider_arch(
    half_span_x: float,
    y_center_dip: float,
    y_arch_rise: float,
    y_tip_sweep: float,
    band_half_w: float = 4.4,
    z_base: float = 0.0,
    z_peak: float = 8.2,
    spur_extension_mm: float = 7.0,
    name: str = "gullwing_divider",
) -> tuple[mf.Manifold, list[tuple[float, float]]]:
    """
    Build a sweeping Gothic Gull-Wing Divider Arch (like `MW_02` & `MW_01` tier transitions!)
    with sharp downward central V-cusp at `x = 0`, sweeping double-ogee arches, and flared
    outer lateral wing-spurs!

    ALSO returns `safe_boss_uvs`: exact `(u, v)` coordinates dead-center on the solid non-lit
    divider band where M3 / magnet fastener bosses sit with **0% light blocked!**
    """
    # Build smooth right wing `x in [0, half_span_x + spur_extension_mm]`, then mirror cleanly!
    ctrl_r = [
        (0.0, y_center_dip),
        (0.28 * half_span_x, y_center_dip + 0.62 * y_arch_rise),
        (0.66 * half_span_x, y_center_dip + y_arch_rise),
        (half_span_x, y_center_dip + 0.65 * y_arch_rise),
        (half_span_x + spur_extension_mm, y_center_dip + 0.65 * y_arch_rise + y_tip_sweep),
    ]
    pts_r = ff.build_catmull_rom_chain(ctrl_r, seg_samples=16)
    pts_r, s_r = ff.resample_polyline_arclen(pts_r, 56)
    # Taper width smoothly out into razor-sharp lateral wing-spurs (`s > 0.80`)
    t_spur = np.maximum(0.0, (s_r - 0.78) / 0.22)
    hw_r = np.where(s_r < 0.78, band_half_w, band_half_w * (1.0 - 0.78 * (t_spur ** 1.15)))
    hz_r = np.where(s_r < 0.78, z_peak, z_peak - 2.6 * (t_spur ** 1.2))

    # Mirror left wing cleanly through `x = 0` so central V-cusp is a RAZOR-SHARP forged miter!
    pts_l = pts_r[::-1].copy()
    pts_l[:, 0] *= -1.0
    hw_l = hw_r[::-1]
    hz_l = hz_r[::-1]

    wing_r = ff.sweep_forged_openwork_rib(
        pts_r, half_w=hw_r, height_z=hz_r, skirt_z=max(2.2, z_base + 2.4), hollow_ground=0.05,
        start_cap="blunt", end_cap="chisel_blade", z_floor=z_base, name=f"{name}_R"
    )
    wing_l = ff.sweep_forged_openwork_rib(
        pts_l, half_w=hw_l, height_z=hz_l, skirt_z=max(2.2, z_base + 2.4), hollow_ground=0.05,
        start_cap="chisel_blade", end_cap="blunt", z_floor=z_base, name=f"{name}_L"
    )
    arch_solid = cp.batch_add([wing_l, wing_r])

    # Extract 3 guaranteed non-lit fastener anchor coordinates dead-center on the solid divider band!
    idx_side = int(0.55 * (len(pts_r) - 1))
    px_s, py_s = float(pts_r[idx_side, 0]), float(pts_r[idx_side, 1])
    safe_boss_uvs = [(-px_s, py_s), (0.0, float(y_center_dip + 1.0)), (px_s, py_s)]
    return arch_solid, safe_boss_uvs


def build_projecting_gothic_beak(
    x_center: float,
    y_center: float,
    z_base: float,
    width_mm: float = 11.5,
    length_down_mm: float = 16.0,
    length_up_mm: float = 10.0,
    peak_z_mm: float = 12.8,
    name: str = "gothic_beak",
) -> mf.Manifold:
    """
    Sculpted 3D Projecting Gothic Chevron Beak / Finial Prong (exact `MW_02` side-profile hero accent!)
    jutting boldly `4-6 mm` proud above a divider arch V-cusp with razor-sharp tetrahedral diamond facets!
    """
    hw = 0.5 * width_mm
    # 7-vertex faceted gothic diamond beak sitting flat on `z_base` and rising sharply to `(x, y - 0.18*L, peak_z)`!
    verts = np.array([
        [x_center,      y_center + length_up_mm,   z_base],              # 0: top base
        [x_center + hw, y_center,                  z_base],              # 1: right base
        [x_center,      y_center - length_down_mm, z_base],              # 2: bottom beak point base
        [x_center - hw, y_center,                  z_base],              # 3: left base
        [x_center,      y_center + length_up_mm,   z_base + 2.2],        # 4: top skirt
        [x_center + hw, y_center,                  z_base + 2.8],        # 5: right skirt
        [x_center,      y_center - length_down_mm, z_base + 2.0],        # 6: bottom beak tip skirt
        [x_center - hw, y_center,                  z_base + 2.8],        # 7: left skirt
        [x_center,      y_center - 0.22 * length_down_mm, peak_z_mm],    # 8: PROUD 3D PROJECTING BEAK APEX!
    ], dtype=np.float64)
    tris = np.array([
        # Bottom cap (-Z)
        [0, 3, 2], [0, 2, 1],
        # Vertical base skirt walls
        [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6],
        [3, 0, 4], [3, 4, 7],
        # 4 Razor-sharp projecting pyramid facets converging at proud apex 8!
        [4, 5, 8], [5, 6, 8], [6, 7, 8], [7, 4, 8],
    ], dtype=np.int64)
    return qa.verts_tris_to_manifold(verts, tris, name=name)


# ==============================================================================
# TOOL 6: AUTO-ORIENTED HARDWARE RIG (DIVIDER-LOCKED M3 BOSSES & STRAP BRIDGES)
# ==============================================================================
def place_part_on_carrier(
    local_part: mf.Manifold,
    carrier: CarrierSurface,
    u0: float,
    v0: float,
    z0: float = 0.0,
    rot_in_plane_deg: float = 0.0,
) -> mf.Manifold:
    """
    Place any mechanical CAD primitive (`local_part` authored in local `(x=T_u, y=T_v, z=N)` coordinates)
    cleanly onto `carrier` at `(u0, v0, z0)` aligned with the EXACT local orthonormal surface frame!
    """
    p, tu, tv, n = carrier.eval_frame(np.array([u0]), np.array([v0]))
    origin = p[0] + z0 * n[0]
    ex = tu[0]
    # Re-orthogonalize ey = n x ex for exact right-handed rigid rotation matrix!
    ey = np.cross(n[0], ex)
    ey /= max(float(np.linalg.norm(ey)), 1e-12)
    ez = n[0]

    if abs(rot_in_plane_deg) > 1e-6:
        rad = math.radians(rot_in_plane_deg)
        c, s = math.cos(rad), math.sin(rad)
        ex_r = c * ex + s * ey
        ey_r = -s * ex + c * ey
        ex, ey = ex_r, ey_r

    # 3x4 affine matrix for `manifold3d.transform`
    mat = [
        [float(ex[0]), float(ey[0]), float(ez[0]), float(origin[0])],
        [float(ex[1]), float(ey[1]), float(ez[1]), float(origin[1])],
        [float(ex[2]), float(ey[2]), float(ez[2]), float(origin[2])],
    ]
    return local_part.transform(mat)


def build_local_m3_standoff_boss(
    outer_r: float = 4.5,
    hole_r: float = 1.65,
    height_inward: float = 6.5,
    anchor_embed: float = 2.2,
) -> mf.Manifold:
    """
    Captive M3 heat-set / thread-forming standoff boss projecting INWARD (`-Z`) from the backside
    of a solid divider band (`+Z` embeds `anchor_embed` into the solid armor band!).
    Zero light blocked when placed strictly at `safe_boss_uvs`!
    """
    cyl = mf.Manifold.cylinder(height_inward + anchor_embed, outer_r, outer_r, 32).translate([0.0, 0.0, -height_inward])
    bore = mf.Manifold.cylinder(height_inward + 0.5, hole_r, hole_r, 24).translate([0.0, 0.0, -height_inward - 0.25])
    return cyl - bore


def clean_manifold_components(solid: mf.Manifold, min_vol_mm3: float = 1.0, simplify_eps: float = 0.0) -> mf.Manifold:
    """
    Drop microscopic `< min_vol_mm3` boolean clip slivers AND run topology-preserving `simplify(0.002 mm)`
    so sub-micron float64 sliver edges never collapse into float32 non-manifold edges on binary STL export!
    """
    comps = [c for c in solid.decompose() if c.volume() >= min_vol_mm3]
    out = cp.batch_add(comps) if comps else solid
    if simplify_eps > 0.0 and hasattr(out, "simplify"):
        out = out.simplify(simplify_eps)
    return out


def build_local_hidden_strap_bridge(
    strap_w: float = 26.2,
    slot_clear_z: float = 3.8,
    bridge_bar_w: float = 5.6,
    bridge_bar_t: float = 2.6,
    leg_len: float = 5.4,
    anchor_embed: float = 2.4,
) -> mf.Manifold:
    """
    Sleek, low-profile, 45-degree chamfered underside `1-inch` (`26.2 x 3.8 mm`) Footman Strap Bridge
    projecting INWARD (`-Z`) from the solid inner perimeter of curved armor.
    Sloped outer ramps (`45 deg`) eliminate boxy sharp corners and strap abrasion while leaving
    a generous, crystal-clear open daylight tunnel for 1-inch nylon webbing!
    """
    hy_out = 0.5 * strap_w + leg_len
    hy_in = 0.5 * strap_w
    z_bot = -(slot_clear_z + bridge_bar_t)   # Sleek low-profile ~6.4 mm total inward protrusion!
    z_top = anchor_embed
    z_tun = -slot_clear_z
    cham = 2.6

    # Order BOTH profiles strictly CCW (`ensure_ccw_2d`) so `manifold3d.CrossSection` treats them as positive solids!
    outer_yz = ensure_ccw_2d(np.array([
        [-hy_out, z_top],
        [hy_out, z_top],
        [hy_out, -1.2],
        [hy_out - cham, z_bot],
        [-(hy_out - cham), z_bot],
        [-hy_out, -1.2],
    ], dtype=np.float64)).tolist()
    tunnel_yz = ensure_ccw_2d(np.array([
        [-hy_in, -0.15],
        [hy_in, -0.15],
        [hy_in, z_tun + 0.6],
        [hy_in - 0.6, z_tun],
        [-(hy_in - 0.6), z_tun],
        [-hy_in, z_tun + 0.6],
    ], dtype=np.float64)).tolist()
    cs_out = mf.CrossSection([outer_yz])
    cs_tun = mf.CrossSection([tunnel_yz])
    cs_arch = cs_out - cs_tun
    # Extrude along Z (local extrude axis) then rotate `(x_cs=Y, y_cs=Z, z_ext=X)` -> `(X, Y, Z)`!
    ext = mf.Manifold.extrude(cs_arch, bridge_bar_w, n_divisions=1).translate([0.0, 0.0, -0.5 * bridge_bar_w])
    # Map (y, z, x) -> (x, y, z) using exact right-handed 3x4 rotation matrix:
    # X_new = Z_old, Y_new = X_old, Z_new = Y_old  (det = +1!)
    rot_mat = [
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    bridge = ext.transform(rot_mat)
    return bridge


# ==============================================================================
# TOOL 7: REPOUSSE / FLUTED BAROQUE MOLDINGS, CABOCHON STUDS & ORGANIC FILIGREE WEB
# ==============================================================================
def sweep_repousse_molding(
    pts_xy: np.ndarray,
    half_w: np.ndarray | float,
    height_z: np.ndarray | float,
    z_floor: float = 0.0,
    n_flutes: int = 1,
    flute_depth_frac: float = 0.36,
    skirt_frac: float = 0.34,
    start_cap: str = "round",
    end_cap: str = "round",
    closed_loop: bool = False,
    name: str = "repousse_molding",
) -> mf.Manifold:
    """
    TOOL 7A — Smoothly Crowned Baroque Repousse & Multi-Fluted Armor Molding Sweeper!
      - `n_flutes == 1`: lush softly-rounded chased-metal baroque scroll/cord molding (like MW_01
        Tier 1 apron scrolls & Tier 3 ram's-horn wrist volutes!).
      - `n_flutes == 2` or `3`: crisp double/triple parallel fluted armor vane or bezel trim (like
        MW_01's sweeping Hero Wing-Blades, Teardrop Medallion frame, and Wavy Wrist Collar!).
    """
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    hw_arr = np.broadcast_to(np.asarray(half_w, dtype=np.float64), (n,)).copy()
    hz_arr = np.broadcast_to(np.asarray(height_z, dtype=np.float64), (n,)).copy()
    hw_arr = ff.enforce_non_pinch_width(pts, hw_arr, safety_ratio=0.44)

    if closed_loop:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])

    # Sample top crown profile across `u_norm in [-1 .. +1]` (`13` top points -> silky smooth domes/flutes!)
    u_top = np.linspace(1.0, -1.0, 15)
    # Cosine dome + multi-flute harmonic modulation
    base_dome = np.sqrt(np.maximum(0.0, 1.0 - 0.92 * (u_top ** 2)))
    if n_flutes == 1:
        crest_shape = base_dome
    else:
        # `n_flutes` rounded parallel ridges separated by crisp recessed grooves!
        phase = (u_top + 1.0) * 0.5 * n_flutes * math.pi
        flute_wave = np.abs(np.sin(phase)) ** 0.65
        crest_shape = (0.32 + 0.68 * base_dome) * ((1.0 - flute_depth_frac) + flute_depth_frac * flute_wave)

    def make_ring(p: np.ndarray, nv: np.ndarray, hw: float, hz: float) -> np.ndarray:
        hw = max(float(hw), 0.16)
        hz = max(float(hz), z_floor + 0.6)
        rise = hz - z_floor
        sk = z_floor + skirt_frac * rise
        top_rise = rise * (1.0 - skirt_frac)
        u_vals = [-hw, hw] + (hw * u_top).tolist()
        z_vals = [z_floor, z_floor] + (sk + top_rise * crest_shape).tolist()
        ring = np.empty((len(u_vals), 3), dtype=np.float64)
        for j, (u, zv) in enumerate(zip(u_vals, z_vals)):
            ring[j, 0] = p[0] + u * nv[0]
            ring[j, 1] = p[1] + u * nv[1]
            ring[j, 2] = zv
        return ring

    def end_rings(p_end: np.ndarray, t_out: np.ndarray, nv: np.ndarray, hw: float, hz: float, mode: str) -> list[np.ndarray]:
        out: list[np.ndarray] = []
        if mode == "round":
            for df, ws, hs in [(0.25, 1.02, 1.00), (0.55, 0.92, 0.93), (0.82, 0.70, 0.80), (1.02, 0.40, 0.62), (1.12, 0.16, 0.45)]:
                out.append(make_ring(p_end + (df * hw) * t_out, nv, hw * ws, z_floor + (hz - z_floor) * hs))
        elif mode == "taper":
            for df, ws, hs in [(0.45, 0.80, 0.90), (0.95, 0.55, 0.76), (1.45, 0.30, 0.58), (1.85, 0.14, 0.42)]:
                out.append(make_ring(p_end + (df * hw) * t_out, nv, max(0.25, hw * ws), z_floor + (hz - z_floor) * hs))
        return out

    rings: list[np.ndarray] = []
    if not closed_loop and start_cap != "blunt":
        rings.extend(reversed(end_rings(pts[0], -tang[0], nrm[0], hw_arr[0], hz_arr[0], start_cap)))
    for i in range(n):
        rings.append(make_ring(pts[i], nrm[i], hw_arr[i], hz_arr[i]))
    if not closed_loop and end_cap != "blunt":
        rings.extend(end_rings(pts[-1], tang[-1], nrm[-1], hw_arr[-1], hz_arr[-1], end_cap))

    return cp.build_lofted_solid(rings, cap_ends=not closed_loop, closed_loop=closed_loop, name=name)


def build_domed_cabochon_stud(
    x: float,
    y: float,
    z_floor: float,
    radius_mm: float,
    height_mm: float,
    bezel_ring: bool = False,
    n_seg: int = 24,
) -> mf.Manifold:
    """TOOL 7B — Smoothly domed baroque pearl / cabochon boss stud (with optional recessed collar ring)."""
    # Build exact revolved hemisphere/ellipsoid dome sitting cleanly on `z_floor`!
    sph = mf.Manifold.sphere(radius_mm, n_seg).scale([1.0, 1.0, height_mm / max(radius_mm, 1e-4)])
    clip = mf.Manifold.cube([2.4 * radius_mm, 2.4 * radius_mm, 2.2 * height_mm], center=False).translate(
        [-1.2 * radius_mm, -1.2 * radius_mm, -0.4]
    )
    # Add short vertical embed cylinder below z_floor -> guaranteed watertight fuse into apron plate!
    base = mf.Manifold.cylinder(1.4, radius_mm * 0.98, radius_mm * 0.98, n_seg).translate([0.0, 0.0, -1.2])
    stud = cp.batch_add([(sph ^ clip), base])
    if bezel_ring:
        # Subtle raised concentric collar bezel around cabochon base
        r_out = radius_mm * 1.24
        r_in = radius_mm * 0.88
        cs_r = mf.CrossSection.circle(r_out, n_seg) - mf.CrossSection.circle(r_in, n_seg)
        ring = mf.Manifold.extrude(cs_r, 0.42 * height_mm + 0.8, 1).translate([0.0, 0.0, -0.8])
        stud = cp.batch_add([stud, ring])
    return stud.translate([x, y, z_floor])


def build_organic_web_tracery(
    bay_poly_xy: np.ndarray,
    hole_specs: list[tuple[float, float, float, float, float]],
    z_floor: float = 0.0,
    z_peak: float = 4.6,
    fillet_r: float = 1.15,
    n_crown_layers: int = 5,
    name: str = "organic_web_tracery",
) -> mf.Manifold:
    """
    TOOL 7C — Liquid-Smooth Filleted Organic Gothic Web / Vein Tracery!
    Instead of harsh straight stick intersections, carves smoothly rotated teardrop/oval light
    apertures `(cx, cy, rx, ry, angle_deg)` from a bay using C++ Clipper2 morphological rounding
    (`offset(-fillet_r, Round).offset(+fillet_r, Round)`), producing organically flared web junctions
    like MW_01's pierced teardrop & lower-vambrace filigree — then crowns every web rib with a
    smooth rounded repousse 3D dome profile!
    """
    pts = ensure_ccw_2d(bay_poly_xy)
    cs_bay = mf.CrossSection([pts.tolist()])

    # Build rotated elliptical/teardrop light cutout polygons
    hole_cs_list: list[mf.CrossSection] = []
    angs = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    for cx, cy, rx, ry, ang_deg in hole_specs:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        # Subtle teardrop taper along local +Y for authentic Gothic lancet aperture flow!
        lx = rx * np.cos(angs) * (1.0 - 0.16 * np.sin(angs))
        ly = ry * np.sin(angs)
        wx = cx + ca * lx - sa * ly
        wy = cy + sa * lx + ca * ly
        hole_cs_list.append(mf.CrossSection([np.column_stack([wx, wy]).tolist()]))

    if hole_cs_list:
        cs_holes = mf.CrossSection.batch_boolean(hole_cs_list, mf.OpType.Add)
        cs_raw_web = cs_bay - cs_holes
    else:
        cs_raw_web = cs_bay

    # Morphological smooth fillet on all surviving web ribs (`erode -> dilate` rounds concave corners organically!)
    cs_web = cs_raw_web
    if fillet_r > 0.05:
        cs_closed = cs_raw_web.offset(fillet_r, mf.JoinType.Round).offset(-fillet_r, mf.JoinType.Round)
        cs_web = cs_closed ^ cs_bay

    if cs_web.area() < 1.0:
        raise RuntimeError(f"Empty organic web tracery for '{name}'")

    # Build smoothly crowned 3D repousse relief across the web ribs via Clipper2 concentric dome layers!
    skirt_h = max(1.0, 0.44 * (z_peak - z_floor))
    layers: list[mf.Manifold] = [mf.Manifold.extrude(cs_web, skirt_h, 1).translate([0.0, 0.0, z_floor])]
    rem_h = (z_peak - z_floor) - skirt_h
    dz = rem_h / n_crown_layers
    for i in range(n_crown_layers):
        t = (i + 0.5) / n_crown_layers
        # Smooth semicircular dome inset: narrow at base, tightening toward rounded crest!
        inset = 0.85 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))
        c_slice = cs_web.offset(-inset, mf.JoinType.Round) if inset > 0.02 else cs_web
        if c_slice.area() > 0.2:
            layers.append(mf.Manifold.extrude(c_slice, dz + 0.08, 1).translate([0.0, 0.0, z_floor + skirt_h + i * dz - 0.05]))

    return clean_manifold_components(cp.batch_add(layers), min_vol_mm3=0.8)

