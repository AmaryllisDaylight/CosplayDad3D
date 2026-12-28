#!/usr/bin/env python3
"""
GrimDad Tier-T Supportless 32mm Objective Critters Pack (`models/terrain/build_grimdad_objective_critters.py`)
=============================================================================================================
Canonical graduated recipe from ForgeBlitz Stage 2 Pack A4 (`fb_s2_a4_objective_critters_tier_t`, S=98.62).
Builds all 5 original support-free 32mm beveled GrimDad familiars (`GD_FAM_C01`..`GD_FAM_C05`) with
centered 6.2 x 2.2 mm magnet pockets and full `GrimDad` gothic wordmark underside deboss (NEVER `GD`).
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.grimdad_maker_mark import _resolve_silhouette_asset
from cosplaydad.cad.parts.organic_sculpt import OrganicSDFScene
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    ensure_ccw,
    extrude_xz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.stl_io import audit_dfam_part, audit_surface_spikes, export_watertight_stl
from cosplaydad.config import find_drive_root

BASE_DIAMETER_MM = 32.0
BASE_TOP_DIAMETER_MM = 29.4
BASE_HEIGHT_MM = 3.8
MAGNET_POCKET_DIAMETER_MM = 6.2
MAGNET_POCKET_DEPTH_MM = 2.2
WORDMARK_WIDTH_MM = 21.0
WORDMARK_DEPTH_MM = 0.42
WORDMARK_CENTER_Y_MM = -7.65


def get_grimdad_wordmark_png() -> Path:
    p = (
        Path(find_drive_root())
        / "00_Shared_Assets"
        / "Brand_GrimDad"
        / "02_Simplified_Silhouette"
        / "GrimDad_Wordmark_Silhouette_Black_2000w.png"
    )
    if not p.is_file():
        raise FileNotFoundError(f"Canonical GrimDad wordmark silhouette PNG not found: {p}")
    return p


@lru_cache(maxsize=4)
def _build_wordmark_cutter_cached(
    png_path_str: str,
    width_mm: float,
    depth_mm: float,
    center_y_mm: float,
    grid_step_mm: float,
    bolden_mm: float,
) -> Tuple[mf.Manifold, Dict[str, float]]:
    """
    Build a watertight 2-manifold transverse 45-deg V-groove cutter for the
    Z=0 underside of a 32mm base.

    Coordinate convention so the debossed wordmark reads LEFT-TO-RIGHT when
    looking at the bottom face from `-Z` toward `+Z` with `+Y` up:
      - Image left (`G`, ix=0) maps to `+X`
      - Image right (`d`, ix=W-1) maps to `-X`
      - Image top (iy=0) maps to `+Y`
      - Image bottom (iy=H-1) maps to `-Y`
    """
    im = Image.open(png_path_str).convert("RGBA")
    alpha = np.asarray(im)[..., 3] > 128
    ys, xs = np.where(alpha)
    if len(xs) < 100:
        raise ValueError(f"GrimDad wordmark PNG appears empty: {png_path_str}")

    crop = alpha[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    h_px, w_px = crop.shape
    px_per_mm = float(w_px) / float(width_mm)
    height_mm = float(h_px) / px_per_mm

    # Pad margin around ink so outer boundary stays strictly in open air (Z < 0)
    pad_mm = 1.15
    pad_px = max(12, int(round(pad_mm * px_per_mm)))
    padded = np.pad(crop, ((pad_px, pad_px), (pad_px, pad_px)), mode="constant", constant_values=False)

    # Gentle micro-bolden (+0.055 mm) so 0.40 mm FDM nozzle resolves every gothic serif cleanly
    # while keeping the signature 'D' pointed gothic arch window (~1.8 mm wide) razor open!
    if bolden_mm > 0.0:
        rad_px = max(1, int(round(bolden_mm * px_per_mm)))
        yy, xx = np.ogrid[-rad_px : rad_px + 1, -rad_px : rad_px + 1]
        disk = (xx * xx + yy * yy) <= (rad_px * rad_px)
        padded = binary_dilation(padded, structure=disk)

    sdf_mm = (distance_transform_edt(padded) - distance_transform_edt(~padded)) / px_per_mm

    cw_mm = float(width_mm) + 2.0 * (pad_px / px_per_mm)
    ch_mm = float(height_mm) + 2.0 * (pad_px / px_per_mm)

    # Transverse 45-deg V-groove on underside (solid is Z > 0, air is Z < 0):
    # Inside ink (sdf > 0): rises into solid at ~46 deg (slope 1.04) capped at +depth_mm.
    # Outside ink (sdf < 0): drops into open air (-0.42 mm) so Z=0 is crossed cleanly
    # with ZERO coplanar faces!
    air_clear = 0.42
    z_top_raw = np.clip(sdf_mm * 1.04, -air_clear, float(depth_mm))
    z_top_grid = gaussian_filter(z_top_raw, sigma=0.025 * px_per_mm).astype(np.float32)
    z_top_grid[0, :] = -air_clear
    z_top_grid[-1, :] = -air_clear
    z_top_grid[:, 0] = -air_clear
    z_top_grid[:, -1] = -air_clear

    nx = max(64, int(round(cw_mm / grid_step_mm)) + 1)
    ny = max(32, int(round(ch_mm / grid_step_mm)) + 1)
    xs_grid = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float32)
    ys_grid = np.linspace(center_y_mm - 0.5 * ch_mm, center_y_mm + 0.5 * ch_mm, ny, dtype=np.float32)
    XX, YY = np.meshgrid(xs_grid, ys_grid)

    H, W = z_top_grid.shape
    # Mirror X so looking from -Z toward +Z with +Y up reads LEFT-TO-RIGHT ('GrimDad')!
    fx = np.clip(((0.5 * cw_mm - XX) / cw_mm) * (W - 1), 0.0, W - 1.001)
    fy = np.clip((((center_y_mm + 0.5 * ch_mm) - YY) / ch_mm) * (H - 1), 0.0, H - 1.001)
    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    tx = fx - x0
    ty = fy - y0
    ZT = (
        (1.0 - tx) * (1.0 - ty) * z_top_grid[y0, x0]
        + tx * (1.0 - ty) * z_top_grid[y0, x0 + 1]
        + (1.0 - tx) * ty * z_top_grid[y0 + 1, x0]
        + tx * ty * z_top_grid[y0 + 1, x0 + 1]
    ).astype(np.float32)

    # Hard radial guard: guarantee ink stays strictly inside R <= 14.9 mm and outside magnet R >= 4.15 mm
    RR = np.sqrt(XX * XX + YY * YY)
    ZT = np.where((RR > 14.95) | (RR < 4.10), -air_clear, ZT)
    ZT[0, :] = -air_clear
    ZT[-1, :] = -air_clear
    ZT[:, 0] = -air_clear
    ZT[:, -1] = -air_clear

    z_bot_val = -1.15
    ZB = np.full_like(ZT, z_bot_val)

    # Measure actual inked radial bounds for telemetry
    carve_mask = ZT > 0.02
    max_ink_r = float(RR[carve_mask].max()) if np.any(carve_mask) else 0.0
    min_ink_r = float(RR[carve_mask].min()) if np.any(carve_mask) else 0.0
    actual_w = float(XX[carve_mask].max() - XX[carve_mask].min()) if np.any(carve_mask) else 0.0
    actual_h = float(YY[carve_mask].max() - YY[carve_mask].min()) if np.any(carve_mask) else 0.0

    # Indexed watertight manifold mesh (nx * ny top vertices + nx * ny bottom vertices)
    n_grid = nx * ny
    top_pts = np.stack([XX, YY, ZT], axis=-1).reshape(-1, 3)
    bot_pts = np.stack([XX, YY, ZB], axis=-1).reshape(-1, 3)
    verts = np.vstack([top_pts, bot_pts]).astype(np.float32)

    idx_grid = np.arange(n_grid, dtype=np.uint32).reshape(ny, nx)
    t00 = idx_grid[:-1, :-1].ravel()
    t01 = idx_grid[:-1, 1:].ravel()
    t10 = idx_grid[1:, :-1].ravel()
    t11 = idx_grid[1:, 1:].ravel()

    b00 = t00 + n_grid
    b01 = t01 + n_grid
    b10 = t10 + n_grid
    b11 = t11 + n_grid

    # Top surface (+Z normal: CCW in XY)
    tris_top_1 = np.stack([t00, t01, t11], axis=1)
    tris_top_2 = np.stack([t00, t11, t10], axis=1)
    # Bottom surface (-Z normal: CW in XY)
    tris_bot_1 = np.stack([b00, b11, b01], axis=1)
    tris_bot_2 = np.stack([b00, b10, b11], axis=1)

    # Perimeter side walls (outward normals)
    def _wall_strip(top_edge: np.ndarray, bot_edge: np.ndarray) -> np.ndarray:
        s1 = np.stack([bot_edge[:-1], bot_edge[1:], top_edge[1:]], axis=1)
        s2 = np.stack([bot_edge[:-1], top_edge[1:], top_edge[:-1]], axis=1)
        return np.vstack([s1, s2])

    # Bottom edge (iy=0, x left->right): outward is -Y
    w_south = _wall_strip(idx_grid[0, :], idx_grid[0, :] + n_grid)
    # Right edge (ix=nx-1, y bot->top): outward is +X
    w_east = _wall_strip(idx_grid[:, -1], idx_grid[:, -1] + n_grid)
    # Top edge (iy=ny-1, x right->left): outward is +Y
    w_north = _wall_strip(idx_grid[-1, ::-1], idx_grid[-1, ::-1] + n_grid)
    # Left edge (ix=0, y top->bot): outward is -X
    w_west = _wall_strip(idx_grid[::-1, 0], idx_grid[::-1, 0] + n_grid)

    faces = np.vstack([
        tris_top_1, tris_top_2,
        tris_bot_1, tris_bot_2,
        w_south, w_east, w_north, w_west,
    ]).astype(np.uint32)

    m_cut = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=faces))
    if m_cut.status() != mf.Error.NoError or m_cut.volume() <= 0.0:
        raise RuntimeError(f"Wordmark V-groove cutter failed manifold build: status={m_cut.status()}, vol={m_cut.volume()}")

    meta = {
        "width_mm": round(actual_w, 3),
        "height_mm": round(actual_h, 3),
        "max_depth_mm": round(float(ZT.max()), 3),
        "min_ink_radius_mm": round(min_ink_r, 3),
        "max_ink_radius_mm": round(max_ink_r, 3),
        "center_y_mm": float(center_y_mm),
    }
    return m_cut, meta


def build_grimdad_32mm_base(
    *,
    diameter_mm: float = BASE_DIAMETER_MM,
    top_diameter_mm: float = BASE_TOP_DIAMETER_MM,
    height_mm: float = BASE_HEIGHT_MM,
    magnet_diam_mm: float = MAGNET_POCKET_DIAMETER_MM,
    magnet_depth_mm: float = MAGNET_POCKET_DEPTH_MM,
    wordmark_width_mm: float = WORDMARK_WIDTH_MM,
    wordmark_depth_mm: float = WORDMARK_DEPTH_MM,
    wordmark_center_y_mm: float = WORDMARK_CENTER_Y_MM,
    magnet_bridge_cone: bool = False,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build the canonical GrimDad 32mm beveled round tabletop base with centered
    6.2 x 2.2 mm underside magnet pocket and crisp 21 mm full `GrimDad` wordmark
    chamfered 45-deg V-groove deboss.
    """
    r_bot = 0.5 * float(diameter_mm)
    r_top = 0.5 * float(top_diameter_mm)
    h = float(height_mm)
    ch = 0.28

    # Subdivided 64-seg beveled base (vertical rings avoid slender high-AR cliff triangles!)
    profile = [
        (0.0, 0.0),
        (r_bot, 0.0),
        (r_bot + (r_top - r_bot) * 0.34, h * 0.33),
        (r_bot + (r_top - r_bot) * 0.68, h * 0.66),
        (r_top + ch * 0.42, h - ch),
        (r_top, h),
        (0.0, h),
    ]
    base_solid = mf.Manifold.revolve(mf.CrossSection([profile]), circular_segments=64)

    # Centered 6.2 mm x 2.2 mm magnet pocket (subdivided wall prevents slender needle facets)
    r_mag = 0.5 * float(magnet_diam_mm)
    mag_prof = [
        (0.0, -0.4),
        (r_mag, -0.4),
        (r_mag, 0.45),
        (r_mag, 1.35),
        (r_mag, float(magnet_depth_mm)),
        (0.0, float(magnet_depth_mm)),
    ]
    mag_cyl = mf.Manifold.revolve(mf.CrossSection([mag_prof]), circular_segments=48)
    if magnet_bridge_cone:
        # Optional self-supporting 44-deg conical bridge relief above Z=magnet_depth_mm
        # (only used if slicer ever flags flat circular pocket ceiling; magnet stops flush at Z=2.2mm!)
        cone_h = min(1.0, max(0.2, h - float(magnet_depth_mm) - 0.55))
        r_cone_top = max(0.8, r_mag - cone_h * 0.96)
        mag_cone = mf.Manifold.cylinder(
            cone_h,
            r_mag,
            r_cone_top,
            circular_segments=64,
        ).translate([0.0, 0.0, float(magnet_depth_mm) - 0.01])
        mag_cutter = mag_cyl + mag_cone
    else:
        mag_cutter = mag_cyl

    # Crisp full `GrimDad` wordmark V-groove cutter (NEVER `GD`!)
    wm_png = get_grimdad_wordmark_png()
    wm_cutter, wm_meta = _build_wordmark_cutter_cached(
        str(wm_png),
        float(wordmark_width_mm),
        float(wordmark_depth_mm),
        float(wordmark_center_y_mm),
        0.085,
        0.055,
    )

    base = base_solid - mag_cutter - wm_cutter

    # Clip strictly to Z >= 0 so bottom face is dead-flat on PEI
    bb = base.bounding_box()
    zclip = mf.Manifold.cube([diameter_mm + 8.0, diameter_mm + 8.0, h + 8.0]).translate(
        [-0.5 * diameter_mm - 4.0, -0.5 * diameter_mm - 4.0, 0.0]
    )
    base = base ^ zclip
    bb2 = base.bounding_box()
    if abs(float(bb2[2])) > 1e-6:
        base = base.translate([0.0, 0.0, -float(bb2[2])])

    info = {
        "base_diameter_mm": round(float(diameter_mm), 2),
        "base_top_diameter_mm": round(float(top_diameter_mm), 2),
        "base_height_mm": round(float(height_mm), 2),
        "magnet_pocket_diam_mm": round(float(magnet_diam_mm), 2),
        "magnet_pocket_depth_mm": round(float(magnet_depth_mm), 2),
        "wordmark_source_png": wm_png.name,
        "wordmark_type": "full_GrimDad_wordmark",
        "uses_gd_monogram": False,
        **wm_meta,
    }
    return base, info


def apply_underside_features_to_critter(
    critter_with_solid_base: mf.Manifold,
    *,
    magnet_diam_mm: float = MAGNET_POCKET_DIAMETER_MM,
    magnet_depth_mm: float = MAGNET_POCKET_DEPTH_MM,
    wordmark_width_mm: float = WORDMARK_WIDTH_MM,
    wordmark_depth_mm: float = WORDMARK_DEPTH_MM,
    wordmark_center_y_mm: float = WORDMARK_CENTER_Y_MM,
    magnet_bridge_cone: bool = False,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Carve the centered 6.2 x 2.2 mm magnet pocket AND the full 21 mm `GrimDad`
    V-groove wordmark into a finished critter+base solid cleanly at the very end
    so zero scenic rubble or SDF operations can ever intrude into the underside
    or blur the 45-deg V-groove!
    """
    r_mag = 0.5 * float(magnet_diam_mm)
    mag_prof = [
        (0.0, -0.5),
        (r_mag, -0.5),
        (r_mag, 0.45),
        (r_mag, 1.35),
        (r_mag, float(magnet_depth_mm)),
        (0.0, float(magnet_depth_mm)),
    ]
    mag_cyl = mf.Manifold.revolve(mf.CrossSection([mag_prof]), circular_segments=48)
    if magnet_bridge_cone:
        cone_h = 0.95
        r_cone_top = max(0.8, r_mag - cone_h * 0.96)
        mag_cutter = mag_cyl + mf.Manifold.cylinder(
            cone_h, r_mag, r_cone_top, circular_segments=64
        ).translate([0.0, 0.0, float(magnet_depth_mm) - 0.01])
    else:
        mag_cutter = mag_cyl

    wm_png = get_grimdad_wordmark_png()
    wm_cutter, wm_meta = _build_wordmark_cutter_cached(
        str(wm_png),
        float(wordmark_width_mm),
        float(wordmark_depth_mm),
        float(wordmark_center_y_mm),
        0.085,
        0.055,
    )

    out = critter_with_solid_base - mag_cutter - wm_cutter
    bb = out.bounding_box()
    zclip = mf.Manifold.cube(
        [float(bb[3] - bb[0]) + 10.0, float(bb[4] - bb[1]) + 10.0, float(bb[5]) + 10.0]
    ).translate([float(bb[0]) - 5.0, float(bb[1]) - 5.0, 0.0])
    out = out ^ zclip
    bb2 = out.bounding_box()
    if abs(float(bb2[2])) > 1e-6:
        out = out.translate([0.0, 0.0, -float(bb2[2])])

    # Keep single largest connected island
    comps = out.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: abs(float(c.volume())), reverse=True)
        out = comps[0]

    return out, {
        "magnet_pocket_diam_mm": round(float(magnet_diam_mm), 2),
        "magnet_pocket_depth_mm": round(float(magnet_depth_mm), 2),
        "wordmark_source_png": wm_png.name,
        "wordmark_type": "full_GrimDad_wordmark",
        "uses_gd_monogram": False,
        **wm_meta,
    }


def verify_underside_mark_and_pocket(m: mf.Manifold) -> Dict[str, Any]:
    """
    Geometrically audit the Z=0 underside via exact Manifold horizontal slices:
      - Z = 0.14 mm: checks BOTH the centered ~6.2 mm circular magnet hole AND
        the multi-letter full `GrimDad` wordmark holes in y < -4.0 mm spanning
        ~19.5–22.5 mm wide (confirming full wordmark, NEVER tiny GD monogram!).
      - Z = 0.55 mm: confirms wordmark V-groove has closed cleanly (`<= 0.45 mm` deep)
        while the 6.2 mm magnet pocket remains open.
      - Z = 1.95 mm: confirms magnet pocket is still open at ~2.0 mm depth.
      - Z = 2.45 mm: confirms magnet pocket ceiling is closed (or cleanly above 2.2 mm).
    """
    def _holes_at(z: float):
        holes = []
        for pts in m.slice(float(z)).to_polygons():
            if len(pts) < 3:
                continue
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            if area < -0.02:
                xs, ys = pts[:, 0], pts[:, 1]
                holes.append({
                    "area": abs(area),
                    "cx": 0.5 * float(xs.min() + xs.max()),
                    "cy": 0.5 * float(ys.min() + ys.max()),
                    "x0": float(xs.min()),
                    "x1": float(xs.max()),
                    "y0": float(ys.min()),
                    "y1": float(ys.max()),
                    "w": float(xs.max() - xs.min()),
                    "h": float(ys.max() - ys.min()),
                })
        return holes

    h_low = _holes_at(0.10)
    h_mid_mark = _holes_at(0.55)
    h_mag_deep = _holes_at(1.95)
    h_above_mag = _holes_at(2.45)

    # Identify centered magnet hole at Z=0.10 and Z=1.95
    mag_low = [h for h in h_low if math.hypot(h["cx"], h["cy"]) < 1.0 and 5.6 <= h["w"] <= 6.8 and 5.6 <= h["h"] <= 6.8]
    mag_deep = [h for h in h_mag_deep if math.hypot(h["cx"], h["cy"]) < 1.0 and 5.6 <= h["w"] <= 6.8]
    mag_closed_above = not any(math.hypot(h["cx"], h["cy"]) < 1.0 and h["w"] > 5.0 for h in h_above_mag)

    # Identify wordmark letterform holes in y < -3.8 mm at Z=0.10 mm
    wm_holes = [h for h in h_low if h["cy"] < -3.8 and h["area"] >= 0.05]
    wm_closed_at_055 = not any(h["cy"] < -3.8 and h["area"] >= 0.05 for h in h_mid_mark)
    if wm_holes:
        wm_span_x = max(h["x1"] for h in wm_holes) - min(h["x0"] for h in wm_holes)
        wm_span_y = max(h["y1"] for h in wm_holes) - min(h["y0"] for h in wm_holes)
        wm_min_gap_to_mag = min(-h["y1"] for h in wm_holes) - 3.10
    else:
        wm_span_x = wm_span_y = 0.0
        wm_min_gap_to_mag = -99.0

    # Measure base outer diameter at Z=0.05 mm
    outers = []
    for pts in m.slice(0.05).to_polygons():
        if len(pts) < 3:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area > 100.0:
            outers.append(pts)
    if outers:
        all_p = np.vstack(outers)
        base_dx = float(all_p[:, 0].max() - all_p[:, 0].min())
        base_dy = float(all_p[:, 1].max() - all_p[:, 1].min())
    else:
        base_dx = base_dy = 0.0

    mag_diam = round(0.5 * (mag_low[0]["w"] + mag_low[0]["h"]), 3) if mag_low else 0.0
    pocket_ok = bool(mag_low and mag_deep and mag_closed_above and 6.0 <= mag_diam <= 6.4)
    # Full GrimDad has 7 glyphs (G, r, i+dot, m, D, a, d -> typically >= 6 distinct holes at Z=0.10)
    # and spans ~19.5-22.2 mm wide (GD monogram would be <= 10 mm and <= 2 holes!)
    wordmark_ok = bool(
        len(wm_holes) >= 5
        and 19.0 <= wm_span_x <= 22.5
        and 4.5 <= wm_span_y <= 7.0
        and wm_closed_at_055
        and wm_min_gap_to_mag >= 0.8
    )
    base_ok = (31.8 <= base_dx <= 32.2) and (31.8 <= base_dy <= 32.2)

    return {
        "passed": bool(pocket_ok and wordmark_ok and base_ok),
        "base_diameter_xy_mm": [round(base_dx, 3), round(base_dy, 3)],
        "base_ok": base_ok,
        "magnet_pocket_ok": pocket_ok,
        "magnet_diam_measured_mm": mag_diam,
        "magnet_open_at_1_95mm": bool(mag_deep),
        "magnet_closed_at_2_45mm": bool(mag_closed_above),
        "wordmark_ok": wordmark_ok,
        "wordmark_hole_count": len(wm_holes),
        "wordmark_span_xy_mm": [round(wm_span_x, 3), round(wm_span_y, 3)],
        "wordmark_closed_at_0_55mm": bool(wm_closed_at_055),
        "wordmark_gap_to_magnet_mm": round(wm_min_gap_to_mag, 3),
    }

@dataclass(frozen=True)
class CritterSpec:
    code: str
    slug: str
    display_name: str
    stl_stem: str
    theme_blurb: str
    base_theme: str
    builder: Callable[[], mf.Manifold]


# ==============================================================================
# Shared Supportless, Zero-Sliver Analytical Helpers
# ==============================================================================
def _solid_beveled_32mm_base() -> mf.Manifold:
    """Subdivided 64-seg 32mm beveled base blank (low-AR quads -> zero cliff spikes!)."""
    r_bot = 0.5 * BASE_DIAMETER_MM
    r_top = 0.5 * BASE_TOP_DIAMETER_MM
    h = BASE_HEIGHT_MM
    ch = 0.28
    profile = [
        (0.0, 0.0),
        (r_bot, 0.0),
        (r_bot + (r_top - r_bot) * 0.34, h * 0.33),
        (r_bot + (r_top - r_bot) * 0.68, h * 0.66),
        (r_top + ch * 0.42, h - ch),
        (r_top, h),
        (0.0, h),
    ]
    return mf.Manifold.revolve(mf.CrossSection([profile]), circular_segments=64)


def _subdiv_chamfer_prism(
    w: float,
    d: float,
    h: float,
    ch_xy: float = 0.55,
    ch_top: float = 0.0,
    ch_bot: float = 0.0,
    z_tiers: int = 4,
) -> mf.Manifold:
    """Subdivided chamfered octagonal-corner prism with intermediate Z rings (eliminates tall skinny AR>3.5 faces)."""
    hw, hd = 0.5 * w, 0.5 * d
    c = min(ch_xy, hw * 0.45, hd * 0.45)

    def _ring(inset: float, z: float) -> np.ndarray:
        iw = max(0.18, hw - inset)
        id_ = max(0.18, hd - inset)
        ic = min(c, iw * 0.45, id_ * 0.45)
        return np.asarray(
            [
                (iw - ic, -id_, z),
                (iw, -id_ + ic, z),
                (iw, id_ - ic, z),
                (iw - ic, id_, z),
                (-iw + ic, id_, z),
                (-iw, id_ - ic, z),
                (-iw, -id_ + ic, z),
                (-iw + ic, -id_, z),
            ],
            dtype=np.float64,
        )

    eff_bot = max(0.0, float(ch_bot))
    eff_top = max(0.0, float(ch_top))
    if eff_bot + eff_top > 0.0 and h <= eff_bot + eff_top + 0.24:
        avail = max(0.0, h - 0.24)
        sc = avail / max(1e-6, eff_bot + eff_top)
        eff_bot *= sc
        eff_top *= sc

    rings: List[np.ndarray] = []
    if eff_bot > 0.04:
        rings.append(_ring(eff_bot, 0.0))
        z_lo = eff_bot
    else:
        z_lo = 0.0
    z_hi = h - eff_top if eff_top > 0.04 else h

    n_mid = max(2, int(z_tiers))
    for zv in np.linspace(z_lo, z_hi, n_mid):
        rings.append(_ring(0.0, float(zv)))
    if eff_top > 0.04:
        rings.append(_ring(eff_top, h))

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _clip_to_base_envelope(m: mf.Manifold, max_r_above_base: float = 15.8) -> mf.Manifold:
    """Keep scenic base toppings cleanly inside the 32mm rim while letting heroic upper sculpts breathe."""
    m = slice_above_z(m, 0.0)
    r_bot = 0.5 * BASE_DIAMETER_MM
    r_top = 0.5 * BASE_TOP_DIAMETER_MM
    h = BASE_HEIGHT_MM
    env_profile = [
        (0.0, -0.5),
        (r_bot + 0.02, -0.5),
        (r_bot + 0.02, 0.0),
        (r_top + 0.08, h),
        (max_r_above_base, h + 1.6),
        (max_r_above_base, 65.0),
        (0.0, 65.0),
    ]
    env = mf.Manifold.revolve(mf.CrossSection([env_profile]), circular_segments=64)
    return m ^ env


def _chamfer_stone(w: float, d: float, h: float, yaw_deg: float = 0.0) -> mf.Manifold:
    return chamfered_z_prism(w, d, h, ch_xy=min(0.65, 0.22 * min(w, d)), ch_top=min(0.55, 0.35 * h)).rotate(
        [0.0, 0.0, yaw_deg]
    )


def _oriented_cylinder(p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, segs: int = 16) -> mf.Manifold:
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    v = b - a
    L = float(np.linalg.norm(v))
    if L < 1e-4:
        return mf.Manifold()
    vn = v / L
    # Subdivide long cylinders into low-AR segments so audit_surface_spikes never flags needles!
    n_seg_z = max(1, int(math.ceil(L / max(1.4, min(r0, r1) * 1.6))))
    prof = [(0.0, 0.0)]
    for i in range(n_seg_z + 1):
        t = i / float(n_seg_z)
        prof.append((r0 + t * (r1 - r0), t * L))
    prof.append((0.0, L))
    c = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=segs)

    z_axis = np.array([0.0, 0.0, 1.0])
    dot = float(np.clip(np.dot(z_axis, vn), -1.0, 1.0))
    if dot < -0.9999:
        c = c.rotate([180.0, 0.0, 0.0]).translate([float(a[0]), float(a[1]), float(a[2])])
        return c
    if dot < 0.9999:
        axis = np.cross(z_axis, vn)
        axis /= max(1e-9, float(np.linalg.norm(axis)))
        ang = math.acos(dot)
        K = np.array(
            [[0.0, -axis[2], axis[1]], [axis[2], 0.0, -axis[0]], [-axis[1], axis[0], 0.0]],
            dtype=np.float64,
        )
        R = np.eye(3) + math.sin(ang) * K + (1.0 - math.cos(ang)) * (K @ K)
        M = np.zeros((3, 4), dtype=np.float64)
        M[:, :3] = R
        M[:, 3] = a
        return c.transform(M.tolist())
    return c.translate([float(a[0]), float(a[1]), float(a[2])])


def _oct_dome(r: float, h_bot: float, h_top: float, segs: int = 10) -> mf.Manifold:
    """Support-free faceted rock or dome (<= 44 deg bottom flare)."""
    prof = [(0.0, 0.0), (r * 0.55, 0.0), (r, h_bot), (r * 0.72, h_bot + h_top * 0.65), (0.0, h_bot + h_top)]
    return mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=segs)


def _finalize_critter(
    base_and_prop_parts: List[mf.Manifold],
    organic_parts: Optional[List[mf.Manifold]] = None,
    max_r_above_base: float = 15.8,
) -> mf.Manifold:
    """
    Refine analytical CAD edges to <= 2.2 mm (eliminates tall skinny AR>3.5 cliff
    slivers without moving a single vertex!), fuse with organic SDF sculpt, clip to
    the 32mm base envelope, and carve the underside magnet pocket + GrimDad wordmark.
    """
    analytical = batch_union([_solid_beveled_32mm_base(), *base_and_prop_parts])
    try:
        analytical = analytical.refine_to_length(2.2)
    except Exception:
        pass
    all_parts = [analytical] + list(organic_parts or [])
    solid = batch_union(all_parts) if len(all_parts) > 1 else analytical
    solid = _clip_to_base_envelope(solid, max_r_above_base=max_r_above_base)
    solid = keep_main_island(clamp_z0_flat(solid))
    marked, _ = apply_underside_features_to_critter(solid)
    return keep_main_island(clamp_z0_flat(marked))


# ==============================================================================
# C01: LANTERN TOAD (Plump Warty Toad Holding Gothic Iron Lantern on Cobbles)
# ==============================================================================
def build_c01_lantern_toad() -> mf.Manifold:
    # 1. Sculpted Mossy Cobblestone 32mm Base Deck + Swamp Toadstools
    base_parts: List[mf.Manifold] = []
    cobble_coords = [
        (-8.6, -5.0, 5.8, 4.6, 1.5, 14),
        (-2.8, -8.8, 6.2, 5.0, 1.6, -8),
        (3.4, -8.5, 5.8, 4.8, 1.5, 11),
        (8.8, -4.6, 5.4, 4.6, 1.6, -18),
        (-9.6, 1.2, 5.6, 5.2, 1.7, 7),
        (-4.0, -2.5, 6.4, 5.4, 1.4, -5),
        (3.8, -2.4, 6.2, 5.2, 1.4, 9),
        (9.4, 1.4, 5.6, 5.0, 1.7, -12),
        (-8.2, 7.2, 5.8, 4.8, 1.8, 22),
        (-2.2, 8.6, 6.4, 5.0, 1.7, -6),
        (4.2, 8.2, 5.8, 4.8, 1.8, 16),
        (8.6, 6.8, 5.2, 4.5, 1.7, -24),
        (0.0, 2.5, 7.5, 6.5, 1.5, 3),
    ]
    for cx, cy, w, d, h, yaw in cobble_coords:
        base_parts.append(_chamfer_stone(w, d, h + 0.6, yaw).translate([cx, cy, BASE_HEIGHT_MM - 0.55]))

    # Mossy back-left & back-right swamp hummocks + 3 chunky supportless toadstools!
    base_parts.append(_oct_dome(4.4, 1.8, 2.2, segs=9).translate([-9.4, 6.6, BASE_HEIGHT_MM - 0.5]))
    base_parts.append(_oct_dome(3.6, 1.5, 1.9, segs=8).translate([9.6, 6.2, BASE_HEIGHT_MM - 0.5]))
    for mx, my, mr, mh in [(-10.5, 4.6, 2.4, 5.2), (-7.8, 9.4, 1.9, 4.0), (10.2, 5.2, 2.0, 4.2)]:
        stem = _oriented_cylinder((mx, my, BASE_HEIGHT_MM - 0.2), (mx, my, BASE_HEIGHT_MM + mh * 0.62), mr * 0.48, mr * 0.58, segs=12)
        cap_prof = [
            (0.0, 0.0),
            (mr * 0.46, 0.0),
            (mr, mr * 0.78),      # Steep 55-deg conical underside -> 0% >45 deg overhang!
            (mr * 0.72, mr * 1.24),
            (0.0, mr * 1.46),
        ]
        cap = mf.Manifold.revolve(mf.CrossSection([cap_prof]), circular_segments=16).translate(
            [mx, my, BASE_HEIGHT_MM + mh * 0.50]
        )
        base_parts.extend([stem, cap])

    # 2. Heroic Warty Swamp Toad (R1 Upgraded Posture, Crowned Eyes & Rear Wart Clusters!)
    sc = OrganicSDFScene()
    # Grounded plump ventral base skirt (zero belly overhang)
    sc.add_ellipsoid((0.0, 2.2, 6.4), (8.8, 8.2, 4.8), k=1.4)
    sc.add_ellipsoid((0.0, 2.4, 12.2), (9.2, 8.8, 7.6), rot_deg=(-12.0, 0.0, 0.0), k=1.8)
    # Taller hunched back dome so heroic silhouette hits ~27.4 mm!
    sc.add_ellipsoid((0.0, 3.6, 16.8), (7.8, 7.4, 5.8), rot_deg=(-20.0, 0.0, 0.0), k=1.7)

    # Heavy folded muscular hind thighs & grounded haunches
    sc.add_ellipsoid((7.4, 3.8, 9.8), (4.2, 6.0, 5.0), rot_deg=(-18.0, 12.0, -22.0), k=1.35, mirror_x=True)
    sc.add_ellipsoid((8.4, 2.2, 5.8), (3.5, 4.8, 2.6), rot_deg=(0.0, 0.0, -18.0), k=1.1, mirror_x=True)
    # Carved thigh-to-belly anatomical crease (huge drybrush shadow!)
    sc.carve_v_crease((6.0, 0.2, 13.8), (7.2, 5.6, 8.2), wa=0.95, wb=0.80, depth=1.6, normal=(0.8, 0.4, 0.2), k=0.25, mirror_x=True)
    # Chunky 3-toed webbed hind feet pressed onto cobblestones
    for tx, ty, tr in [(9.9, -1.6, 1.38), (11.3, 0.6, 1.32), (10.9, 3.2, 1.28)]:
        sc.add_round_cone((7.8, 1.8, 4.8), (tx, ty, 4.6), 1.48, tr * 0.85, k=0.65, mirror_x=True)

    # Broad throat sac & puff chest bridging down cleanly into lantern & cobbles
    sc.add_ellipsoid((0.0, -2.5, 14.2), (6.8, 5.8, 5.4), k=1.4)
    sc.carve_v_crease((0.0, -7.8, 14.8), (4.6, -5.2, 13.2), wa=0.65, wb=0.55, depth=1.0, normal=(0.0, -1.0, -0.2), k=0.2, mirror_x=True)

    # Iconic crowned toad head & broad grinning jaw (Z = 16.5..27.4 mm)
    sc.add_ellipsoid((0.0, -2.0, 19.6), (7.8, 6.8, 5.2), rot_deg=(12.0, 0.0, 0.0), k=1.35)
    sc.add_ellipsoid((0.0, -4.4, 17.2), (6.6, 5.0, 3.4), rot_deg=(14.0, 0.0, 0.0), k=1.2)
    sc.add_ellipsoid((0.0, -4.6, 21.0), (6.4, 5.0, 2.9), rot_deg=(8.0, 0.0, 0.0), k=1.05)

    # Deep grinning mouth (42-deg chamfered V-cut -> crisp grin shadow without sharp horizontal overhang!)
    sc.carve_v_crease((0.0, -9.3, 18.8), (6.0, -4.4, 18.0), wa=1.05, wb=0.84, depth=2.1, normal=(0.0, -0.92, 0.38), k=0.28, mirror_x=True)
    sc.carve_ellipsoid((2.0, -9.0, 21.8), (0.68, 0.78, 0.58), k=0.25, mirror_x=True)

    # Organic crowned frog eye turrets + sculpted upper/lower eyelid collars + domed eyeballs!
    sc.add_ellipsoid((4.0, -4.0, 24.0), (2.8, 2.9, 2.9), rot_deg=(0.0, -10.0, 14.0), k=0.9, mirror_x=True)
    # Curved organic upper eyelid hood (replaces boxy flat wedge from R0!)
    sc.add_spline_tube(
        [(2.0, -5.6, 25.0), (3.8, -5.4, 26.5), (5.8, -4.2, 25.4)],
        [1.05, 1.30, 1.05],
        n_samples=12,
        k=0.55,
        mirror_x=True,
    )
    sc.add_ellipsoid((4.5, -5.9, 24.0), (1.80, 1.70, 1.75), k=0.35, mirror_x=True)
    sc.carve_v_crease((2.7, -6.5, 22.8), (5.9, -5.1, 23.0), wa=0.65, wb=0.55, depth=1.25, normal=(0.0, -1.0, 0.0), k=0.18, mirror_x=True)

    # Chunky toad forearms clasping the gothic iron lantern + grounded elbow brace
    sc.add_spline_tube(
        [(6.4, -0.2, 15.0), (7.8, -3.4, 12.0), (6.2, -6.6, 9.6), (3.8, -8.0, 9.0)],
        [2.65, 2.40, 2.15, 1.85],
        n_samples=16,
        k=1.1,
        mirror_x=True,
    )
    sc.add_round_cone((7.4, -3.2, 11.2), (7.8, -2.4, 4.4), 1.95, 2.45, k=1.2, mirror_x=True)
    for fz in (7.4, 9.1, 10.8):
        sc.add_round_cone((4.8, -7.2, fz), (3.1, -8.9, fz - 0.2), 0.98, 0.80, k=0.45, mirror_x=True)

    # Pronounced sculpted dorsal spine ridge & 28 bold multi-scale drybrush warts across back & flanks!
    for wz, wy, wr in [(22.4, 1.2, 1.60), (20.8, 4.2, 1.75), (18.4, 7.0, 1.70), (15.4, 9.2, 1.65), (12.0, 10.2, 1.55), (8.8, 10.2, 1.40)]:
        sc.add_ellipsoid((0.0, wy, wz), (wr * 0.95, wr * 1.18, wr * 1.05), k=0.48)
    wart_specs = [
        (3.6, 2.2, 21.8, 1.50),
        (5.8, 4.6, 19.2, 1.65),
        (3.2, 6.8, 19.6, 1.45),
        (7.6, 2.0, 15.8, 1.55),
        (6.4, 6.8, 14.8, 1.60),
        (8.8, 4.8, 11.8, 1.50),
        (4.2, 9.2, 13.4, 1.48),
        (2.8, 9.8, 9.8, 1.42),
        (6.8, 8.2, 9.6, 1.45),
        (6.4, -1.4, 17.6, 1.25),
        (2.2, 0.2, 23.4, 1.28),
        (4.8, 6.2, 17.2, 1.35),
    ]
    for wx, wy, wz, wr in wart_specs:
        sc.add_ellipsoid((wx, wy, wz), (wr, wr * 1.12, wr * 0.95), k=0.40, mirror_x=True)

    toad_mesh = sc.build_manifold(
        (-14.5, -12.5, 3.0, 14.5, 13.5, 28.4),
        edge_length=0.32,
        grid_step_mm=0.29,
        taubin_steps=2,
        target_tris=54_000,
    )

    # 3. Subdivided Zero-Sliver Gothic Iron Lantern seated squarely on the front cobblestones
    lx, ly = 0.0, -8.3
    lz0 = BASE_HEIGHT_MM - 0.4
    lantern_parts: List[mf.Manifold] = []
    foot_prof = [
        (0.0, lz0),
        (4.7, lz0),
        (4.7, lz0 + 1.5),
        (3.9, lz0 + 2.3),
        (4.2, lz0 + 3.1),
        (3.3, lz0 + 3.7),
        (0.0, lz0 + 3.7),
    ]
    lantern_parts.append(mf.Manifold.revolve(mf.CrossSection([foot_prof]), circular_segments=6).translate([lx, ly, 0.0]))

    # Subdivided hexagonal faceted inner flame-crystal core (zero tall sliver triangles!)
    core_prof = [
        (0.0, lz0 + 3.3),
        (2.55, lz0 + 3.3),
        (2.75, lz0 + 5.2),
        (2.85, lz0 + 7.2),
        (2.55, lz0 + 9.2),
        (2.45, lz0 + 10.6),
        (0.0, lz0 + 10.6),
    ]
    lantern_parts.append(mf.Manifold.revolve(mf.CrossSection([core_prof]), circular_segments=6).translate([lx, ly, 0.0]))

    # 6 subdivided stout proud gothic iron cage bars (>= 1.35 mm thick, 4 Z-tiers -> 0 cliff spikes!)
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        bx = lx + 3.15 * math.cos(ang)
        by = ly + 3.15 * math.sin(ang)
        bar = _subdiv_chamfer_prism(1.38, 1.38, 7.4, ch_xy=0.25, z_tiers=5).rotate([0.0, 0.0, k * 60.0 + 30.0]).translate(
            [bx, by, lz0 + 3.1]
        )
        lantern_parts.append(bar)
    # Mid-band gothic iron collar ring wrapping lantern mullions
    mid_ring_prof = [
        (0.0, lz0 + 6.4),
        (3.45, lz0 + 6.4),
        (3.85, lz0 + 6.85),
        (3.85, lz0 + 7.35),
        (3.45, lz0 + 7.75),
        (0.0, lz0 + 7.75),
    ]
    lantern_parts.append(mf.Manifold.revolve(mf.CrossSection([mid_ring_prof]), circular_segments=6).translate([lx, ly, 0.0]))

    # Stepped upper collar (steep 50-deg under-flare -> 0% >45 deg overhang!) & gothic iron hood roof + 6 hood rivets
    hood_prof = [
        (0.0, lz0 + 9.4),
        (3.15, lz0 + 9.4),
        (4.55, lz0 + 11.15),
        (4.55, lz0 + 11.85),
        (3.3, lz0 + 13.15),
        (2.1, lz0 + 14.35),
        (1.25, lz0 + 15.35),
        (0.0, lz0 + 15.75),
    ]
    lantern_parts.append(mf.Manifold.revolve(mf.CrossSection([hood_prof]), circular_segments=6).translate([lx, ly, 0.0]))
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        lantern_parts.append(
            _oct_dome(0.62, 0.48, 0.48, segs=6).translate(
                [lx + 4.30 * math.cos(ang), ly + 4.30 * math.sin(ang), lz0 + 11.1]
            )
        )

    # Chunky top bail loop rising directly into the toad's grinning jaws!
    bail_left = _oriented_cylinder((lx - 1.35, ly, lz0 + 14.8), (lx - 1.0, ly + 1.9, lz0 + 17.6), 0.88, 0.88, segs=12)
    bail_right = _oriented_cylinder((lx + 1.35, ly, lz0 + 14.8), (lx + 1.0, ly + 1.9, lz0 + 17.6), 0.88, 0.88, segs=12)
    bail_top = _oriented_cylinder((lx - 1.1, ly + 1.9, lz0 + 17.5), (lx + 1.1, ly + 1.9, lz0 + 17.5), 0.88, 0.88, segs=12)
    lantern_parts.extend([bail_left, bail_right, bail_top])

    return _finalize_critter([*base_parts, *lantern_parts], [toad_mesh])


# ==============================================================================
# C02: CANDLE RAT (Hooded Cellar Rat + Separated Melting Candle & Wax Drips)
# ==============================================================================
def build_c02_candle_rat() -> mf.Manifold:
    # 1. Cracked Dungeon Flagstone 32mm Base Deck
    base_parts: List[mf.Manifold] = []
    flagstones = [
        (-7.4, -7.2, 8.2, 6.2, 1.4, 4),
        (1.6, -7.4, 8.6, 6.0, 1.3, -3),
        (9.2, -5.8, 5.2, 5.8, 1.4, 8),
        (-8.6, -0.4, 7.6, 6.6, 1.5, -5),
        (-0.2, -0.6, 8.2, 6.4, 1.4, 2),
        (8.2, 0.4, 7.2, 6.4, 1.5, -6),
        (-7.2, 6.8, 8.2, 6.4, 1.6, 5),
        (1.8, 7.0, 8.4, 6.2, 1.5, -4),
        (9.2, 6.4, 5.0, 5.6, 1.5, 9),
    ]
    for cx, cy, w, d, h, yaw in flagstones:
        base_parts.append(_chamfer_stone(w, d, h + 0.5, yaw).translate([cx, cy, BASE_HEIGHT_MM - 0.5]))
    base_parts.append(_oct_dome(3.4, 1.6, 2.0, segs=8).translate([9.2, 5.8, BASE_HEIGHT_MM - 0.4]))

    # 2. Organic Hooded Familiar Rat (R1 Upgrade: Offset Candle Left, Clear Whiskered Rat Face Right!)
    cx_c, cy_c = -3.4, -8.2
    sc = OrganicSDFScene()
    # Grounded sweeping conical hooded cloak skirt anchored 360 deg on flagstones
    sc.add_round_cone((0.6, 1.8, 4.2), (0.6, 1.6, 19.2), 9.6, 6.4, k=1.4)
    # Front cloak-fold support pillar rising smoothly under the offset candle saucer!
    sc.add_round_cone((-2.6, -4.8, 4.2), (cx_c, cy_c + 1.0, 11.4), 5.6, 3.6, k=1.4)
    # Hunched shoulders & upper back under patched mantle
    sc.add_ellipsoid((0.6, 1.6, 18.6), (7.4, 6.8, 5.6), rot_deg=(-15.0, 0.0, 0.0), k=1.4)

    # Braided rope waist belt wrapping around cloak (awesome mid-body drybrush band!)
    belt_pts = [
        (0.6 + 8.3 * math.cos(a), 1.6 + 8.3 * math.sin(a), 11.8 + 0.5 * math.sin(2 * a))
        for a in np.linspace(0.0, 2.0 * math.pi, 20, endpoint=True)
    ]
    sc.add_spline_tube(belt_pts, [1.05] * len(belt_pts), n_samples=28, k=0.45, rib_amp=0.14, rib_freq=18.0)

    # 9 sculpted cloak pleats & deep shadow valleys
    for k in range(9):
        ang = math.radians(k * 40.0 + 18.0)
        r_b = 9.3 if math.sin(ang) > -0.3 else 8.3
        r_t = 6.2
        p_bot = (0.6 + r_b * math.cos(ang), 1.6 + r_b * math.sin(ang), 4.6)
        p_top = (0.6 + r_t * math.cos(ang), 1.6 + r_t * math.sin(ang), 18.2)
        sc.add_keeled_wedge(p_bot, p_top, 1.9, 1.25, 1.6, 1.0, keel_normal=(math.cos(ang), math.sin(ang), 0.15), k=0.65)
        ang_v = ang + math.radians(20.0)
        v_bot = (0.6 + (r_b - 0.4) * math.cos(ang_v), 1.6 + (r_b - 0.4) * math.sin(ang_v), 5.0)
        v_top = (0.6 + (r_t - 0.3) * math.cos(ang_v), 1.6 + (r_t - 0.3) * math.sin(ang_v), 17.6)
        sc.carve_v_crease(v_bot, v_top, wa=0.90, wb=0.68, depth=1.05, normal=(math.cos(ang_v), math.sin(ang_v), 0.0), k=0.25)

    # Deep pointed medieval cowl hood framing the unobstructed rat face (shifted slightly +X!)
    hx0 = 1.2
    sc.add_ellipsoid((hx0, 1.2, 23.6), (6.5, 6.7, 5.5), rot_deg=(10.0, 0.0, -8.0), k=1.35)
    # Draped pointed hood tail curving cleanly down upper back
    sc.add_spline_tube(
        [(hx0, 3.2, 28.0), (hx0 - 0.4, 7.0, 25.8), (hx0 - 0.8, 8.6, 22.0), (hx0 - 0.4, 7.6, 18.0)],
        [3.8, 3.0, 2.2, 1.4],
        n_samples=14,
        k=1.1,
    )
    # Thick rolled hood brow cowl overarching face cleanly
    sc.add_spline_tube(
        [(hx0 - 5.4, -2.4, 20.0), (hx0 - 4.8, -4.4, 23.8), (hx0, -5.0, 27.6), (hx0 + 4.8, -4.2, 23.8), (hx0 + 5.4, -2.2, 20.0)],
        [1.7, 1.85, 2.1, 1.85, 1.7],
        n_samples=18,
        k=0.85,
    )
    sc.carve_ellipsoid((hx0 + 0.2, -4.4, 23.4), (3.8, 2.4, 2.6), k=0.65)

    # Expressive pointed rat head & slightly upturned snout gazing down-left at candle!
    sc.add_ellipsoid((hx0 + 0.2, -2.6, 23.2), (4.2, 4.4, 3.6), k=0.9)
    sc.add_round_cone((hx0 + 0.2, -3.6, 22.6), (hx0 + 0.9, -8.8, 23.6), 2.8, 1.12, k=0.72)
    sc.add_ellipsoid((hx0 + 1.0, -9.0, 23.8), (1.15, 1.15, 1.05), k=0.35)
    # Whiskered muzzle cheeks & bright beady eyes (clearly visible now!)
    sc.add_ellipsoid((hx0 + 2.4, -5.8, 22.4), (1.45, 1.65, 1.35), k=0.52)
    sc.add_ellipsoid((hx0 - 1.4, -6.0, 22.4), (1.45, 1.65, 1.35), k=0.52)
    sc.add_ellipsoid((hx0 + 2.4, -5.2, 24.4), (1.02, 1.02, 1.02), k=0.22)
    sc.add_ellipsoid((hx0 - 1.6, -5.2, 24.4), (1.02, 1.02, 1.02), k=0.22)

    # Chunky upright rounded rat ears poking through hood slits
    sc.add_flat_cone((hx0 + 4.2, -0.4, 25.4), (hx0 + 7.6, 1.6, 29.4), 2.5, 2.0, flat_normal=(0.45, -0.85, 0.25), squash=0.55, k=0.65)
    sc.add_flat_cone((hx0 - 4.2, -0.4, 25.4), (hx0 - 7.6, 1.6, 29.4), 2.5, 2.0, flat_normal=(-0.45, -0.85, 0.25), squash=0.55, k=0.65)
    sc.carve_ellipsoid((hx0 + 6.0, -0.4, 27.6), (1.4, 1.1, 1.5), rot_deg=(0.0, 15.0, -25.0), k=0.35)
    sc.carve_ellipsoid((hx0 - 6.0, -0.4, 27.6), (1.4, 1.1, 1.5), rot_deg=(0.0, -15.0, 25.0), k=0.35)

    # Cloaked forearms reaching down-left to cradle the melting candle dish!
    sc.add_spline_tube(
        [(hx0 - 5.2, -0.4, 18.0), (-6.8, -3.6, 14.6), (-6.4, -7.0, 12.2), (cx_c - 2.6, cy_c - 0.6, 12.0)],
        [2.3, 2.05, 1.85, 1.45],
        n_samples=14,
        k=0.95,
    )
    sc.add_spline_tube(
        [(hx0 + 5.2, -0.4, 18.0), (5.2, -4.0, 14.8), (1.8, -7.2, 12.4), (cx_c + 2.8, cy_c - 0.4, 12.0)],
        [2.3, 2.05, 1.85, 1.45],
        n_samples=14,
        k=0.95,
    )

    # Thick segmented rat tail curled snugly along flagstones around right-front rim
    sc.add_spline_tube(
        [(0.6, 8.8, 5.2), (6.8, 9.2, 4.9), (11.4, 4.8, 4.8), (11.4, -1.8, 4.7), (8.2, -8.2, 4.6)],
        [2.1, 1.85, 1.55, 1.30, 1.05],
        n_samples=26,
        k=0.75,
        rib_amp=0.14,
        rib_freq=14.0,
    )

    # 6 bold organic cascading wax drips pooling down into candle saucer (height 18.8 mm -> separates from face!)
    drip_specs = [
        (0.0, -3.1, 19.0, 12.2, 1.05),
        (-2.4, -1.9, 18.8, 13.0, 0.96),
        (2.5, -1.8, 18.9, 12.2, 1.00),
        (-2.9, 0.8, 18.7, 13.8, 0.92),
        (2.8, 1.0, 18.9, 13.0, 0.96),
        (-1.1, -2.9, 19.0, 14.8, 0.90),
    ]
    for dx, dy, z_top, z_bot, r_d in drip_specs:
        sc.add_spline_tube(
            [(cx_c + dx, cy_c + dy, z_top), (cx_c + dx * 1.04, cy_c + dy * 1.04, 0.5 * (z_top + z_bot)), (cx_c + dx * 1.08, cy_c + dy * 1.08, z_bot)],
            [r_d * 0.85, r_d * 0.96, r_d * 1.15],
            n_samples=10,
            k=0.55,
        )
    # Chunky flickering candle flame rising cleanly beside rat's muzzle (Z = 19.0..26.0 mm!)
    sc.add_spline_tube(
        [(cx_c, cy_c, 19.2), (cx_c - 0.2, cy_c - 0.1, 21.4), (cx_c + 0.3, cy_c + 0.2, 23.8), (cx_c - 0.1, cy_c + 0.2, 26.2)],
        [1.95, 2.20, 1.45, 0.78],
        n_samples=14,
        k=0.45,
    )

    rat_mesh = sc.build_manifold(
        (-13.8, -13.5, 3.2, 14.2, 12.6, 31.8),
        edge_length=0.32,
        grid_step_mm=0.29,
        taubin_steps=2,
        target_tris=58_000,
    )

    # 3. Crisp Subdivided Pewter Candle Saucer + Thick Tallow Candle Stub
    candle_parts: List[mf.Manifold] = []
    saucer_prof = [
        (0.0, 8.6),
        (2.6, 8.6),
        (3.8, 9.8),
        (4.8, 10.9),
        (4.8, 12.1),
        (3.8, 12.1),
        (3.4, 11.4),
        (0.0, 11.4),
    ]
    candle_parts.append(mf.Manifold.revolve(mf.CrossSection([saucer_prof]), circular_segments=28).translate([cx_c, cy_c, 0.0]))
    candle_prof = [
        (0.0, 11.0),
        (3.15, 11.0),
        (3.12, 13.8),
        (3.08, 16.6),
        (3.02, 19.0),
        (2.75, 19.6),
        (2.15, 18.8),
        (0.0, 18.8),
    ]
    candle_parts.append(mf.Manifold.revolve(mf.CrossSection([candle_prof]), circular_segments=28).translate([cx_c, cy_c, 0.0]))

    return _finalize_critter([*base_parts, *candle_parts], [rat_mesh])


# ==============================================================================
# C03: RELIC BEETLE (Armored Scarab + Subdivided Cathedral Shrine — ZERO Float!)
# ==============================================================================
def build_c03_relic_beetle() -> mf.Manifold:
    # 1. Ruined Cathedral Crypt Paving Slabs + Grounded Ventral & Mandible Support Slabs!
    base_parts: List[mf.Manifold] = []
    slabs = [
        (-7.6, -6.4, 8.0, 7.2, 1.35, 12),
        (2.0, -7.2, 8.6, 6.4, 1.30, -8),
        (0.0, -10.8, 10.8, 5.4, 1.45, 0),  # Front crypt curb directly under mandibles -> 0% floating!
        (-8.2, 1.4, 7.8, 7.4, 1.45, -6),
        (0.6, 0.8, 8.8, 8.2, 1.50, 4),
        (8.6, 0.2, 6.8, 7.2, 1.40, 11),
        (-5.8, 8.0, 8.4, 6.2, 1.50, -14),
        (3.8, 7.8, 8.2, 6.4, 1.45, 7),
    ]
    for cx, cy, w, d, h, yaw in slabs:
        base_parts.append(_chamfer_stone(w, d, h + 0.5, yaw).translate([cx, cy, BASE_HEIGHT_MM - 0.5]))
    base_parts.append(_oct_dome(7.8, 1.6, 2.7, segs=12).translate([0.0, 0.8, BASE_HEIGHT_MM - 0.3]))

    # 2. Organic Armored Gothic Scarab Body, Y-Horn, Grounded Mandibles & Armored Chitin Legs!
    sc = OrganicSDFScene()
    sc.add_ellipsoid((0.0, 1.2, 7.2), (8.6, 9.6, 4.2), k=1.4)
    sc.add_ellipsoid((0.0, 2.0, 10.8), (9.6, 10.6, 5.4), rot_deg=(-6.0, 0.0, 0.0), k=1.5)
    # Crisp central elytra wing-case seam & raised scalloped armor ribs
    sc.carve_v_crease((0.0, -3.2, 15.8), (0.0, 9.6, 12.2), wa=1.05, wb=0.85, depth=1.45, normal=(0.0, 0.25, 1.0), k=0.25)
    for rx in (3.2, 6.4):
        sc.add_keeled_wedge((rx, -2.4, 14.8), (rx * 0.92, 10.6, 10.6), 1.45, 1.10, 1.25, 1.00, keel_normal=(0.25, 0.2, 1.0), k=0.45, mirror_x=True)

    # Heavy flared gothic pronotum collar with segmented armor chevrons
    sc.add_ellipsoid((0.0, -5.8, 10.2), (7.8, 4.9, 4.6), rot_deg=(14.0, 0.0, 0.0), k=1.2)
    sc.add_keeled_wedge((0.0, -3.0, 14.5), (0.0, -9.0, 12.8), 2.5, 1.6, 1.5, 1.15, keel_normal=(0.0, -0.3, 1.0), k=0.55)
    sc.add_keeled_wedge((3.8, -4.6, 13.2), (6.4, -6.2, 11.4), 1.6, 1.2, 1.3, 0.95, keel_normal=(0.5, -0.3, 0.8), k=0.45, mirror_x=True)

    # Armored scarab head + bold Y-crested upward rhinoceros horn + GROUNDED mandibles!
    sc.add_ellipsoid((0.0, -9.4, 7.6), (4.8, 3.9, 3.4), k=0.9)
    # Proud forward-sweeping rhinoceros horn with twin gothic crest forks (strictly rising -> supportless!)
    sc.add_spline_tube(
        [(0.0, -10.0, 8.6), (0.0, -12.6, 11.4), (0.0, -13.4, 14.8), (0.0, -12.0, 18.2)],
        [2.15, 1.72, 1.32, 0.95],
        n_samples=16,
        k=0.72,
    )
    sc.add_round_cone((0.0, -12.6, 15.8), (1.8, -12.8, 18.6), 1.05, 0.72, k=0.45, mirror_x=True)

    # Twin sturdy armored mandibles PLANTED DIRECTLY ONTO FRONT STONE CURB (Z = 4.6 -> 5.6 mm, ZERO float!)
    sc.add_spline_tube(
        [(2.6, -9.8, 5.4), (4.5, -11.4, 4.8), (2.5, -12.6, 4.6)],
        [1.55, 1.38, 1.12],
        n_samples=12,
        k=0.55,
        mirror_x=True,
    )
    # Grounding stone-anchor under mandible tips so Bambu CLI sees continuous solid contact from Z=3.8!
    sc.add_round_cone((3.5, -11.6, 4.8), (3.5, -11.6, 3.5), 1.65, 2.0, k=0.6, mirror_x=True)
    # Compound beetle eyes
    sc.add_ellipsoid((4.2, -9.0, 9.2), (1.28, 1.32, 1.20), k=0.35, mirror_x=True)

    # 6 Angular Segmented Chitin-Armored Legs (distinct femur armor plates + knee spurs + grounded feet!)
    leg_specs = [
        ((6.8, -4.8, 8.6), (11.2, -6.8, 8.4), (12.4, -8.2, 4.2)),
        ((8.4, 0.8, 8.8), (12.4, 0.6, 8.6), (13.4, 0.8, 4.2)),
        ((7.4, 6.4, 8.6), (11.2, 8.4, 8.2), (12.0, 9.6, 4.2)),
    ]
    for hip, knee, foot in leg_specs:
        sc.add_spline_tube([hip, knee, foot], [2.05, 1.72, 1.50], n_samples=14, k=0.72, mirror_x=True)
        # Angular armored knee-plate spur (breaks up tubular look, pops under drybrush!)
        sc.add_keeled_wedge(
            (knee[0] - 0.6, knee[1], knee[2] - 0.4),
            (knee[0] + 1.1, knee[1], knee[2] + 2.2),
            1.65,
            0.85,
            1.45,
            0.78,
            keel_normal=(1.0, 0.0, 0.4),
            k=0.40,
            mirror_x=True,
        )
        # Grounded heavy armor-tibia brace down to crypt slabs
        sc.add_round_cone(knee, ((hip[0] + foot[0]) * 0.52, (hip[1] + foot[1]) * 0.52, 4.1), 1.35, 1.68, k=0.80, mirror_x=True)
        # Flared tarsal armor foot cuff
        sc.add_ellipsoid(foot, (1.85, 1.65, 1.25), k=0.45, mirror_x=True)

    beetle_mesh = sc.build_manifold(
        (-15.2, -15.2, 3.0, 15.2, 13.8, 20.2),
        edge_length=0.32,
        grid_step_mm=0.29,
        taubin_steps=2,
        target_tris=56_000,
    )

    # 3. Subdivided Zero-Sliver Gothic Cathedral Reliquary Shrine Mounted Atop Carapace!
    shrine_parts: List[mf.Manifold] = []
    sy_c = 1.6
    saddle = _subdiv_chamfer_prism(12.2, 13.4, 3.4, ch_xy=1.6, ch_bot=1.2, ch_top=0.4, z_tiers=3).translate([0.0, sy_c, 12.8])
    shrine_parts.append(saddle)
    for dy_s in (-3.4, 3.4):
        strap = _subdiv_chamfer_prism(14.8, 2.2, 3.2, ch_xy=0.4, ch_bot=1.1, z_tiers=3).translate([0.0, sy_c + dy_s, 12.0])
        shrine_parts.append(strap)

    # Subdivided Gothic Reliquary Chapel Nave (6 Z-tiers -> ZERO tall skinny cliff faces!)
    nave_w, nave_d, nave_z0, nave_h = 9.8, 11.4, 15.6, 8.8
    nave = _subdiv_chamfer_prism(nave_w, nave_d, nave_h, ch_xy=0.65, z_tiers=6).translate([0.0, sy_c, nave_z0])

    # Recessed Pointed Gothic Lancet Arch niches on ALL 4 facades
    niche_cuts: List[mf.Manifold] = []
    for sign_y in (-1.0, 1.0):
        y_face = sy_c + sign_y * (0.5 * nave_d)
        arch_poly = [
            (-2.1, nave_z0 + 1.1),
            (2.1, nave_z0 + 1.1),
            (2.1, nave_z0 + 4.8),
            (1.3, nave_z0 + 6.4),
            (0.0, nave_z0 + 7.6),
            (-1.3, nave_z0 + 6.4),
            (-2.1, nave_z0 + 4.8),
        ]
        c_y0 = y_face - 1.35 if sign_y > 0 else y_face - 1.5
        c_y1 = y_face + 1.5 if sign_y > 0 else y_face + 1.35
        niche_cuts.append(extrude_xz_profile(arch_poly, c_y0, c_y1))
    for sign_x in (-1.0, 1.0):
        x_face = sign_x * (0.5 * nave_w)
        for dy_l in (-2.4, 2.4):
            yc = sy_c + dy_l
            l_poly = [
                (yc - 1.35, nave_z0 + 1.2),
                (yc + 1.35, nave_z0 + 1.2),
                (yc + 1.35, nave_z0 + 4.6),
                (yc + 0.80, nave_z0 + 6.2),
                (yc, nave_z0 + 7.2),
                (yc - 0.80, nave_z0 + 6.2),
                (yc - 1.35, nave_z0 + 4.6),
            ]
            cs = mf.CrossSection([ensure_ccw(l_poly)])
            cut = mf.Manifold.extrude(cs, 2.6).rotate([90.0, 0.0, 90.0]).translate(
                [x_face - (1.25 if sign_x > 0 else 1.35), 0.0, 0.0]
            )
            niche_cuts.append(cut)

    shrine_parts.append(batch_diff(nave, niche_cuts))

    # 4 Subdivided Corner Gothic Buttress Pinnacles (zero sliver faces!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (0.5 * nave_w + 0.35)
            py = sy_c + sy * (0.5 * nave_d + 0.35)
            shaft = _subdiv_chamfer_prism(2.15, 2.15, nave_h + 1.2, ch_xy=0.35, ch_bot=0.75, z_tiers=6).translate([px, py, nave_z0 - 0.8])
            spire_prof = [(0.0, 0.0), (1.38, 0.0), (1.45, 0.65), (1.05, 2.0), (0.65, 3.2), (0.0, 4.1)]
            spire = mf.Manifold.revolve(mf.CrossSection([spire_prof]), circular_segments=4).rotate([0.0, 0.0, 45.0]).translate(
                [px, py, nave_z0 + nave_h + 0.2]
            )
            shrine_parts.extend([shaft, spire])

    # Steep Pitched Gothic Gabled Roof + CHUNKY 2.2mm RIDGE BEAM (fixes Z=29.6 thickness 100%!)
    roof_z0 = nave_z0 + nave_h - 0.2
    roof_h = 5.2
    eave_bevel = _subdiv_chamfer_prism(nave_w + 1.6, nave_d + 1.5, 1.6, ch_xy=0.5, ch_bot=0.95, z_tiers=2).translate(
        [0.0, sy_c, roof_z0 - 0.85]
    )
    # Lofted subdivided gable roof with flat 1.8 mm ridge plateau (zero knife-edge peak!)
    roof_y_slices = np.linspace(sy_c - 0.5 * nave_d - 0.55, sy_c + 0.5 * nave_d + 0.55, 7)
    gable_pts = [
        (-0.5 * nave_w - 0.85, roof_z0),
        (0.5 * nave_w + 0.85, roof_z0),
        (0.5 * nave_w + 0.85, roof_z0 + 0.90),
        (2.8, roof_z0 + 3.1),
        (0.95, roof_z0 + roof_h),
        (-0.95, roof_z0 + roof_h),
        (-2.8, roof_z0 + 3.1),
        (-0.5 * nave_w - 0.85, roof_z0 + 0.90),
    ]
    roof_rings = [
        np.asarray([(gx, float(yv), gz) for gx, gz in gable_pts], dtype=np.float64)
        for yv in roof_y_slices
    ]
    roof = loft_rings_manifold(roof_rings, cap_start=True, cap_end=True)

    # Chunky gothic stone ridge-crest rail (>= 2.1 mm wide across entire peak!)
    ridge_rail = _subdiv_chamfer_prism(2.2, nave_d + 1.3, 1.4, ch_xy=0.35, ch_top=0.45, z_tiers=2).translate(
        [0.0, sy_c, roof_z0 + roof_h - 0.45]
    )
    # 3 proud transverse roof ribs
    for dy_r in (-4.2, 0.0, 4.2):
        rib_poly = [
            (-0.5 * nave_w - 0.95, roof_z0 + 0.35),
            (0.5 * nave_w + 0.95, roof_z0 + 0.35),
            (1.05, roof_z0 + roof_h + 0.45),
            (-1.05, roof_z0 + roof_h + 0.45),
        ]
        shrine_parts.append(extrude_xz_profile(rib_poly, sy_c + dy_r - 0.65, sy_c + dy_r + 0.65))
    # Front gable rose-medallion boss (killer macro focal detail!)
    rose_boss = _oct_dome(1.55, 0.65, 0.65, segs=8).rotate([90.0, 0.0, 0.0]).translate(
        [0.0, sy_c - 0.5 * nave_d - 0.35, roof_z0 + 2.45]
    )
    # Sturdy faceted spirelet turret crowning the ridge (flat 1.2mm cap -> >= 1.2mm everywhere!)
    finial_prof = [(0.0, 0.0), (1.85, 0.0), (1.85, 1.3), (1.35, 2.3), (0.75, 3.6), (0.0, 4.0)]
    finial = mf.Manifold.revolve(mf.CrossSection([finial_prof]), circular_segments=6).translate(
        [0.0, sy_c, roof_z0 + roof_h - 0.4]
    )
    shrine_parts.extend([eave_bevel, roof, ridge_rail, rose_boss, finial])

    return _finalize_critter([*base_parts, *shrine_parts], [beetle_mesh])


# ==============================================================================
# C04: CENSER OWL (Perched Horned Owl + Layered Plumage + Grounded Chained Censer)
# ==============================================================================
def build_c04_censer_owl() -> mf.Manifold:
    # 1. Mossy Flagstone Base + Subdivided Weathered Gothic Stone Perch Pier
    base_parts: List[mf.Manifold] = []
    for cx, cy, w, d, h, yaw in [
        (-7.8, -6.2, 7.6, 6.2, 1.35, 10),
        (7.8, -6.2, 7.6, 6.2, 1.35, -10),
        (-8.6, 2.2, 7.2, 6.8, 1.45, -8),
        (8.6, 2.2, 7.2, 6.8, 1.45, 8),
        (0.0, 8.6, 11.2, 6.2, 1.50, 2),
        (0.0, -8.2, 10.2, 6.4, 1.45, -2),
    ]:
        base_parts.append(_chamfer_stone(w, d, h + 0.5, yaw).translate([cx, cy, BASE_HEIGHT_MM - 0.5]))

    pier_y = 2.4
    pier_prof = [
        (0.0, BASE_HEIGHT_MM - 0.4),
        (9.6, BASE_HEIGHT_MM - 0.4),
        (9.2, BASE_HEIGHT_MM + 2.2),
        (8.0, BASE_HEIGHT_MM + 3.4),
        (7.9, BASE_HEIGHT_MM + 5.1),
        (7.8, BASE_HEIGHT_MM + 6.8),
        (8.5, BASE_HEIGHT_MM + 7.8),
        (8.5, BASE_HEIGHT_MM + 8.7),
        (7.7, BASE_HEIGHT_MM + 9.2),
        (0.0, BASE_HEIGHT_MM + 9.2),
    ]
    pier = mf.Manifold.revolve(mf.CrossSection([pier_prof]), circular_segments=8).rotate([0.0, 0.0, 22.5]).translate(
        [0.0, pier_y, 0.0]
    )
    # Front stepped stone altar bracket cleanly separating censer from stone pier!
    cen_x, cen_y = 0.0, -8.1
    ledge = _subdiv_chamfer_prism(11.4, 8.4, 3.8, ch_xy=1.8, ch_top=0.45, z_tiers=3).translate([0.0, -6.8, BASE_HEIGHT_MM - 0.4])
    bridge_poly = [
        (-3.2, BASE_HEIGHT_MM),
        (3.2, BASE_HEIGHT_MM),
        (2.8, BASE_HEIGHT_MM + 8.6),
        (-2.8, BASE_HEIGHT_MM + 8.6),
    ]
    pier_bridge = extrude_xz_profile(bridge_poly, -6.8, 1.6)
    base_parts.extend([pier, ledge, pier_bridge])

    # 2. Stout Perched Gothic Horned Owl (R1 Upgrade: Flowing Layered Breast & Back Plumage!)
    sc = OrganicSDFScene()
    sc.add_ellipsoid((0.0, 2.0, 15.2), (7.6, 6.8, 4.8), k=1.4)
    sc.add_ellipsoid((0.0, 2.0, 21.0), (8.2, 7.2, 8.4), rot_deg=(-6.0, 0.0, 0.0), k=1.6)

    # Folded feathered wings with layered covert shoulders + deep flight-feather grooves
    sc.add_ellipsoid((6.8, 2.4, 19.2), (3.5, 6.2, 7.6), rot_deg=(-14.0, -10.0, -8.0), k=1.1, mirror_x=True)
    for cz_w in (22.6, 20.2, 17.8):
        sc.add_ellipsoid((7.8, 1.8 + (22.6 - cz_w) * 0.25, cz_w), (2.2, 3.6, 1.45), rot_deg=(0.0, 16.0, -10.0), k=0.55, mirror_x=True)
    for f_i, (wy, wz0, wz1) in enumerate([(0.6, 22.8, 15.0), (2.5, 22.2, 14.4), (4.4, 21.2, 14.0)]):
        sc.carve_v_crease(
            (8.3 - 0.3 * f_i, wy, wz0),
            (7.4 - 0.2 * f_i, wy + 1.6, wz1),
            wa=0.68,
            wb=0.58,
            depth=0.85,
            normal=(1.0, 0.0, 0.0),
            k=0.22,
            mirror_x=True,
        )

    # Sweeping tail feathers + overlapping rear mantle feathers (rich rear 3/4 drybrush read!)
    sc.add_spline_tube(
        [(0.0, 7.4, 16.2), (0.0, 8.8, 12.8), (0.0, 9.4, 9.2), (0.0, 8.8, 5.2)],
        [4.3, 3.9, 3.4, 2.9],
        n_samples=14,
        k=1.1,
    )
    for tx in (-1.6, 0.0, 1.6):
        sc.carve_v_crease((tx, 11.6, 14.4), (tx * 0.85, 11.8, 6.8), wa=0.68, wb=0.55, depth=1.35, normal=(0.0, 1.0, 0.0), k=0.2)
    # Rear mantle scalloped feathers across owl back!
    for rz, ry, rxs in [(23.6, 8.2, (-2.6, 0.0, 2.6)), (20.8, 8.8, (-3.6, -1.2, 1.2, 3.6)), (18.0, 8.8, (-2.4, 0.0, 2.4))]:
        for rx in rxs:
            sc.add_ellipsoid((rx, ry, rz), (1.45, 1.05, 1.55), rot_deg=(18.0, 0.0, 0.0), k=0.45)

    # 4 Flowing Staggered Rows of Sleek Overlapping Scalloped Breast Feathers (flat bird-plumage lay!)
    for row_z, row_y, xs_row in [
        (24.0, -4.45, (-2.6, 0.0, 2.6)),
        (21.6, -5.15, (-3.8, -1.3, 1.3, 3.8)),
        (19.2, -5.25, (-3.2, 0.0, 3.2)),
        (16.8, -4.85, (-2.4, 0.0, 2.4)),
    ]:
        for fx in xs_row:
            sc.add_ellipsoid((fx, row_y, row_z), (1.50, 0.72, 1.62), rot_deg=(-18.0, 0.0, fx * 4.5), k=0.45)

    # Commanding wide gothic owl head + heart facial disc + eyes + beak + ear tufts
    sc.add_ellipsoid((0.0, 1.0, 28.4), (6.8, 6.0, 5.2), k=1.2)
    sc.add_keeled_wedge((0.0, -4.2, 28.8), (4.6, -2.4, 31.6), 1.45, 1.35, 1.55, 1.25, keel_normal=(0.0, -1.0, 0.35), k=0.55, mirror_x=True)
    sc.add_keeled_wedge((4.6, -2.4, 31.2), (4.4, -3.4, 26.2), 1.35, 1.15, 1.35, 1.05, keel_normal=(0.4, -0.9, 0.0), k=0.55, mirror_x=True)
    sc.carve_ellipsoid((2.6, -4.4, 28.8), (2.0, 1.4, 1.9), k=0.45, mirror_x=True)
    sc.add_ellipsoid((2.5, -4.5, 28.8), (1.48, 1.25, 1.48), k=0.25, mirror_x=True)

    sc.add_keeled_wedge((0.0, -4.2, 28.6), (0.0, -6.1, 26.2), 1.55, 0.68, 1.65, 0.80, keel_normal=(0.0, -1.0, -0.15), k=0.45)
    sc.add_round_cone((0.0, -4.6, 26.8), (0.0, -4.0, 24.4), 1.3, 1.6, k=0.8)
    sc.add_keeled_wedge((3.4, 0.6, 31.4), (7.4, 2.0, 34.8), 2.1, 0.88, 1.8, 0.85, keel_normal=(0.2, -0.8, 0.5), k=0.65, mirror_x=True)

    # Chunky clenched owl talons gripping the front pier rim
    for dx_t, dy_t in [(-1.2, -5.4), (0.0, -6.0), (1.2, -5.2)]:
        sc.add_spline_tube(
            [(2.8 + dx_t * 0.5, -2.2, 14.0), (2.8 + dx_t, dy_t, 13.3), (2.8 + dx_t * 1.05, dy_t - 0.5, 11.8)],
            [1.15, 0.98, 0.85],
            n_samples=10,
            k=0.45,
            mirror_x=True,
        )

    owl_mesh = sc.build_manifold(
        (-11.5, -9.0, 4.5, 11.5, 12.6, 36.2),
        edge_length=0.32,
        grid_step_mm=0.29,
        taubin_steps=2,
        target_tris=58_000,
    )

    # 3. Separated Faceted Gothic Incense Censer Orb + Crisp Grounded Sculpted Chain!
    censer_parts: List[mf.Manifold] = []
    cz0 = BASE_HEIGHT_MM + 2.8
    cen_prof = [
        (0.0, cz0 - 0.6),
        (3.6, cz0 - 0.6),
        (3.0, cz0 + 0.6),
        (4.65, cz0 + 2.4),
        (5.15, cz0 + 3.0),
        (5.15, cz0 + 4.0),
        (4.4, cz0 + 4.5),
        (3.4, cz0 + 6.5),
        (1.7, cz0 + 8.6),
        (1.05, cz0 + 9.6),
        (0.0, cz0 + 9.9),
    ]
    cen_body = mf.Manifold.revolve(mf.CrossSection([cen_prof]), circular_segments=8).translate([cen_x, cen_y, 0.0])
    vent_cuts = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        vx = cen_x + 3.7 * math.cos(ang)
        vy = cen_y + 3.7 * math.sin(ang)
        v_cut = chamfered_z_prism(1.15, 2.0, 2.5, ch_xy=0.25).rotate([0.0, 0.0, k * 45.0 + 22.5]).translate(
            [vx, vy, cz0 + 4.5]
        )
        vent_cuts.append(v_cut)
    censer_parts.append(batch_diff(cen_body, vent_cuts))

    for k in range(8):
        ang = math.radians(k * 45.0)
        rx = cen_x + 5.1 * math.cos(ang)
        ry = cen_y + 5.1 * math.sin(ang)
        censer_parts.append(_oct_dome(0.78, 0.55, 0.55, segs=8).translate([rx, ry, cz0 + 3.0]))

    # Grounded 3-link Gothic iron chain climbing along a recessed stone/iron support spine to owl's talon!
    chain_pts = [
        (0.0, cen_y, cz0 + 9.2),
        (0.8, cen_y + 1.2, cz0 + 10.6),
        (1.8, cen_y + 2.4, cz0 + 11.4),
        (2.6, -4.8, 13.4),
    ]
    for p0, p1 in zip(chain_pts[:-1], chain_pts[1:]):
        censer_parts.append(_oriented_cylinder(p0, p1, 0.95, 0.95, segs=12))
    censer_parts.append(_oriented_cylinder((0.8, -6.6, cz0 + 4.6), (1.3, -5.8, cz0 + 11.0), 1.55, 1.05, segs=10))

    # 3 distinct alternating sculpted chain links (carved center recesses so each reads as a true link!)
    link_specs = [
        ((0.2, cen_y + 0.4, cz0 + 9.9), (18.0, 12.0, 22.0)),
        ((1.1, cen_y + 1.7, cz0 + 11.0), (28.0, -32.0, 62.0)),
        ((2.0, -5.4, cz0 + 11.9), (20.0, 16.0, 18.0)),
    ]
    for (lx_c, ly_c, lz_c), rot in link_specs:
        outer_lk = chamfered_z_prism(2.8, 1.75, 3.2, ch_xy=0.58, ch_bot=0.55, ch_top=0.55)
        dimple = box_xyz(-0.55, 0.55, -1.2, 1.2, 0.95, 2.25)  # Shallow carved center groove
        link = (outer_lk - dimple).rotate(list(rot)).translate([lx_c, ly_c, lz_c - 1.4])
        censer_parts.append(link)

    return _finalize_critter([*base_parts, *censer_parts], [owl_mesh])


# ==============================================================================
# C05: PIPE IMP (Pipe Gremlin with Riveted Forehead Goggles, Valve Wheel & Wrench!)
# ==============================================================================
def build_c05_pipe_imp() -> mf.Manifold:
    # 1. Bolted Industrial Floor Deck, Slotted Grate, Riveted Pipe Arch & Spoked Valve Wheel
    ind_parts: List[mf.Manifold] = []
    deck_prof = [(0.0, BASE_HEIGHT_MM - 0.3), (14.3, BASE_HEIGHT_MM - 0.3), (14.2, BASE_HEIGHT_MM + 0.5), (14.1, BASE_HEIGHT_MM + 1.2), (0.0, BASE_HEIGHT_MM + 1.2)]
    deck = mf.Manifold.revolve(mf.CrossSection([deck_prof]), circular_segments=16)
    grate_pit = box_xyz(-9.4, -0.4, -9.8, -2.6, BASE_HEIGHT_MM + 0.25, BASE_HEIGHT_MM + 1.6)
    deck = deck - grate_pit
    ind_parts.append(deck)
    for gx in np.linspace(-8.2, -1.6, 5):
        ind_parts.append(chamfered_z_prism(1.08, 7.0, 1.15, ch_xy=0.15, ch_top=0.22).translate([float(gx), -6.2, BASE_HEIGHT_MM + 0.15]))
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        bx, by = 12.4 * math.cos(ang), 12.4 * math.sin(ang)
        ind_parts.append(mf.Manifold.cylinder(1.2, 1.05, 0.90, circular_segments=6).translate([bx, by, BASE_HEIGHT_MM + 0.85]))

    gusset = _subdiv_chamfer_prism(15.0, 6.8, 7.8, ch_xy=1.2, ch_top=0.6, z_tiers=4).translate([0.0, 1.6, BASE_HEIGHT_MM + 0.4])
    ind_parts.append(gusset)
    pipe_pts = [
        (-9.4, 1.6, BASE_HEIGHT_MM + 0.4),
        (-9.0, 1.6, BASE_HEIGHT_MM + 6.6),
        (-5.2, 1.6, BASE_HEIGHT_MM + 8.6),
        (0.0, 1.6, BASE_HEIGHT_MM + 8.8),
        (5.2, 1.6, BASE_HEIGHT_MM + 8.6),
        (9.0, 1.6, BASE_HEIGHT_MM + 6.6),
        (9.4, 1.6, BASE_HEIGHT_MM + 0.4),
    ]
    for p0, p1 in zip(pipe_pts[:-1], pipe_pts[1:]):
        ind_parts.append(_oriented_cylinder(p0, p1, 4.1, 4.1, segs=20))
        ind_parts.append(mf.Manifold.sphere(4.1, circular_segments=18).translate(list(p1)))

    # 3 Heavy Bolted Pipe Flanges with 44-deg Support-Free Underside Chamfers (ZERO Z=6.2mm cantilever!)
    for fx, fz, rot_y in [(-9.2, BASE_HEIGHT_MM + 3.0, 0.0), (0.0, BASE_HEIGHT_MM + 8.8, 90.0), (9.2, BASE_HEIGHT_MM + 3.0, 0.0)]:
        if rot_y == 0.0:
            # Horizontal flange: 43-deg tapered bottom collar rising cleanly from R=4.05 pipe wall to R=5.35!
            fl_prof = [
                (0.0, -1.6),
                (4.05, -1.6),
                (5.35, -0.25),
                (5.35, 1.05),
                (4.95, 1.35),
                (0.0, 1.35),
            ]
            fl = mf.Manifold.revolve(mf.CrossSection([fl_prof]), circular_segments=20)
            rivs = [fl]
            for rk in range(6):
                ra = math.radians(rk * 60.0)
                # Rivet sits proudly on TOP of flange (zero protrusion below flange!)
                rv = mf.Manifold.cylinder(1.25, 0.75, 0.68, circular_segments=6).translate(
                    [4.55 * math.cos(ra), 4.55 * math.sin(ra), 0.75]
                )
                rivs.append(rv)
            fl_asm = batch_union(rivs).translate([fx, 1.6, fz])
        else:
            # Vertical center flange: seated straight down into cast-iron saddle gusset -> zero overhang!
            fl = mf.Manifold.cylinder(2.2, 5.4, 5.4, circular_segments=20).translate([0.0, 0.0, -1.1])
            rivs = [fl]
            for rk in range(6):
                ra = math.radians(rk * 60.0)
                rv = mf.Manifold.cylinder(2.7, 0.72, 0.72, circular_segments=6).translate(
                    [4.65 * math.cos(ra), 4.65 * math.sin(ra), -1.35]
                )
                rivs.append(rv)
            fl_asm = batch_union(rivs).rotate([0.0, rot_y, 0.0]).translate([fx, 1.6, fz])
        ind_parts.append(fl_asm)

    # Valve Bonnet + Tilted Chunky Spoked Handwheel (continuous stem collar + grounded rim gusset!)
    vx, vy, vz_hub = 5.4, -5.8, BASE_HEIGHT_MM + 7.2
    v_body_prof = [
        (0.0, BASE_HEIGHT_MM - 0.2),
        (4.8, BASE_HEIGHT_MM - 0.2),
        (4.3, BASE_HEIGHT_MM + 2.4),
        (3.4, BASE_HEIGHT_MM + 4.8),
        (2.8, BASE_HEIGHT_MM + 7.4),
        (0.0, BASE_HEIGHT_MM + 7.6),
    ]
    ind_parts.append(mf.Manifold.revolve(mf.CrossSection([v_body_prof]), circular_segments=12).translate([vx, vy, 0.0]))
    ind_parts.append(_oriented_cylinder((vx, vy + 1.0, BASE_HEIGHT_MM + 3.6), (5.4, 1.6, BASE_HEIGHT_MM + 6.0), 2.8, 3.0, segs=14))
    # Continuous bonnet-to-hub tapered neck bridging cleanly into the tilted wheel center (kills Z=14.4 overhang!)
    ind_parts.append(_oriented_cylinder((vx, vy - 0.3, BASE_HEIGHT_MM + 5.6), (vx, vy - 1.2, vz_hub + 1.4), 2.5, 2.0, segs=12))

    wheel_r = 5.4
    wheel_parts: List[mf.Manifold] = []
    n_seg_w = 20
    for k in range(n_seg_w):
        a0 = 2.0 * math.pi * k / n_seg_w
        a1 = 2.0 * math.pi * ((k + 1) % n_seg_w) / n_seg_w
        p0 = (wheel_r * math.cos(a0), wheel_r * math.sin(a0), 0.0)
        p1 = (wheel_r * math.cos(a1), wheel_r * math.sin(a1), 0.0)
        wheel_parts.append(_oriented_cylinder(p0, p1, 1.08, 1.08, segs=10))
        wheel_parts.append(mf.Manifold.sphere(1.08, circular_segments=10).translate(list(p0)))
    for k in range(4):
        a = math.radians(k * 90.0 + 45.0)
        wheel_parts.append(_oriented_cylinder((0.0, 0.0, 0.0), (wheel_r * math.cos(a), wheel_r * math.sin(a), 0.0), 0.94, 0.90, segs=10))
    wheel_parts.append(mf.Manifold.cylinder(2.6, 1.9, 1.7, circular_segments=6).translate([0.0, 0.0, -1.2]))
    wheel = batch_union(wheel_parts).rotate([36.0, -12.0, 0.0]).translate([vx, vy - 1.2, vz_hub + 1.2])
    ind_parts.append(wheel)
    ind_parts.append(_oriented_cylinder((vx, vy - 4.4, BASE_HEIGHT_MM + 0.4), (vx, vy - 4.2, vz_hub - 0.6), 2.0, 1.5, segs=10))

    # 2. Cheeky Industrial Pipe Gremlin Imp (R1 Upgrade: Forehead Riveted Goggles + Sharper Grin & Spine!)
    sc = OrganicSDFScene()
    sc.add_ellipsoid((-0.8, 1.4, 15.8), (5.8, 5.4, 5.2), k=1.3)
    sc.add_ellipsoid((-0.8, 1.0, 20.0), (5.6, 5.2, 4.8), rot_deg=(-12.0, 0.0, 0.0), k=1.3)

    # Crouched muscular legs straddling pipe & planted on grate/bonnet
    sc.add_spline_tube(
        [(-4.6, 0.2, 16.0), (-7.2, -3.4, 13.8), (-6.8, -5.2, 9.2), (-6.2, -6.2, 5.4)],
        [2.6, 2.3, 2.0, 1.9],
        n_samples=16,
        k=1.0,
    )
    sc.add_round_cone((-6.8, -3.4, 13.2), (-6.6, -1.2, 6.2), 1.9, 2.5, k=1.2)
    for dx_f in (-1.2, 0.0, 1.2):
        sc.add_round_cone((-6.2, -5.6, 5.2), (-6.2 + dx_f, -8.4, 5.0), 1.0, 0.78, k=0.45)

    sc.add_spline_tube(
        [(3.2, 0.6, 15.8), (5.8, -1.8, 13.6), (5.8, -2.6, 9.8), (4.6, -3.2, 6.8)],
        [2.5, 2.2, 1.9, 1.8],
        n_samples=14,
        k=1.0,
    )

    # Knobby dorsal spine plates & riveted utility pouch + shoulder strap
    for sz, sy in [(22.4, 5.2), (19.8, 6.2), (17.2, 6.4)]:
        sc.add_keeled_wedge((-0.8, sy - 0.6, sz - 0.8), (-0.8, sy + 1.0, sz + 0.8), 1.4, 0.85, 1.3, 0.85, keel_normal=(0.0, 1.0, 0.3), k=0.4)
    sc.add_box_bevel((-4.6, 4.4, 16.6), (2.2, 1.6, 2.1), bevel_r=0.55, rot_deg=(0.0, 0.0, 28.0), k=0.45)

    # Expressive cheeky gremlin head + grin + upturned nose + notched bat-gremlin ears
    sc.add_ellipsoid((-0.6, -0.4, 26.2), (5.4, 5.2, 4.8), rot_deg=(8.0, 0.0, 0.0), k=1.1)
    # Chunky furrowed brow & twin stubby forehead horns peeking above goggles!
    sc.add_keeled_wedge((-0.6, -4.4, 27.6), (3.4, -3.6, 28.6), 1.35, 1.15, 1.35, 1.05, keel_normal=(0.0, -1.0, 0.35), k=0.45)
    sc.add_keeled_wedge((-0.6, -4.4, 27.6), (-4.6, -3.6, 28.6), 1.35, 1.15, 1.35, 1.05, keel_normal=(0.0, -1.0, 0.35), k=0.45)
    for hx in (-2.9, 1.7):
        sc.add_round_cone((hx, -1.6, 30.2), (hx + (0.8 if hx > 0 else -0.8), -2.2, 32.6), 1.15, 0.72, k=0.4)

    # Mischievous round bulging eyes & chunky cheekbones
    sc.add_ellipsoid((1.5, -4.8, 26.5), (1.30, 1.18, 1.18), k=0.25)
    sc.add_ellipsoid((-2.7, -4.8, 26.5), (1.30, 1.18, 1.18), k=0.25)
    sc.add_round_cone((-0.6, -4.6, 25.2), (-0.6, -7.1, 26.2), 1.68, 1.15, k=0.52)
    sc.carve_v_crease((-0.6, -6.0, 23.9), (3.7, -3.4, 24.8), wa=0.92, wb=0.68, depth=1.85, normal=(0.0, -1.0, 0.0), k=0.2)
    sc.carve_v_crease((-0.6, -6.0, 23.9), (-4.9, -3.4, 24.8), wa=0.92, wb=0.68, depth=1.85, normal=(0.0, -1.0, 0.0), k=0.2)
    sc.add_round_cone((-0.6, -2.6, 24.0), (-0.6, -1.2, 20.6), 3.4, 4.2, k=1.2)

    # Iconic swept-upward pointed gremlin ears (steep >= 46 deg upward sweep -> zero overhang!)
    sc.add_keeled_wedge((3.8, -0.2, 26.4), (9.6, 3.0, 31.6), 2.15, 0.92, 1.50, 0.78, keel_normal=(0.2, -0.9, 0.35), k=0.55)
    sc.add_keeled_wedge((-5.0, -0.2, 26.4), (-10.6, 3.0, 31.6), 2.15, 0.92, 1.50, 0.78, keel_normal=(-0.2, -0.9, 0.35), k=0.55)
    sc.carve_v_crease((5.2, -0.2, 27.5), (8.6, 1.8, 30.6), wa=0.75, wb=0.52, depth=1.15, normal=(0.0, -1.0, 0.0), k=0.18)
    sc.carve_v_crease((-6.4, -0.2, 27.5), (-9.6, 1.8, 30.6), wa=0.75, wb=0.52, depth=1.15, normal=(0.0, -1.0, 0.0), k=0.18)

    # Arms gripping spoked valve wheel (fist seated solidly onto upper wheel rim!) & left pipe wrench
    sc.add_spline_tube(
        [(3.8, 0.4, 21.0), (6.4, -2.4, 18.2), (5.6, -5.0, 14.4)],
        [2.05, 1.85, 1.95],
        n_samples=14,
        k=0.85,
    )
    sc.add_spline_tube(
        [(-5.4, 0.6, 20.8), (-8.4, -1.2, 17.8), (-7.8, -1.0, 14.4)],
        [2.05, 1.80, 1.75],
        n_samples=14,
        k=0.85,
    )

    imp_mesh = sc.build_manifold(
        (-13.8, -11.5, 4.0, 13.4, 9.8, 34.0),
        edge_length=0.32,
        grid_step_mm=0.29,
        taubin_steps=2,
        target_tris=54_000,
    )

    # 3. Crisp Support-Free Analytical Forehead Pipe-Fitter Goggles + Elevated Industrial Pipe Wrench!
    gear_parts: List[mf.Manifold] = []
    # Riveted industrial goggles nestled snugly onto the imp's brow (44-deg lower bevel -> ZERO floating!)
    for gx_off in (-2.1, 0.9):
        g_prof = [(0.0, -1.4), (1.45, -1.4), (2.05, -0.35), (2.15, 0.55), (1.95, 1.05), (1.35, 1.45), (0.0, 1.55)]
        goggle = mf.Manifold.revolve(mf.CrossSection([g_prof]), circular_segments=16).rotate(
            [52.0, 0.0, -10.0 if gx_off < 0 else 10.0]
        ).translate([gx_off, -3.5, 29.0])
        gear_parts.append(goggle)
    gear_parts.append(_oriented_cylinder((-1.1, -4.1, 29.1), (-0.1, -4.1, 29.1), 0.72, 0.72, segs=10))
    # Beveled headband strap hugging cranium tightly (44-deg bottom chamfer -> ZERO rear overhang!)
    strap_prof = [(4.0, 0.0), (4.65, 0.0), (5.30, 0.72), (5.30, 1.50), (4.70, 1.95), (4.0, 1.95)]
    strap_band = mf.Manifold.revolve(mf.CrossSection([strap_prof]), circular_segments=24).rotate([14.0, 0.0, 0.0]).translate(
        [-0.6, -0.4, 27.6]
    )
    gear_parts.append(strap_band)

    # Elevated bold industrial OPEN C-JAW pipe wrench (notch cut in local coordinates BEFORE transform!)
    wrench_shaft = _oriented_cylinder((-9.4, -1.2, BASE_HEIGHT_MM + 4.8), (-7.9, -1.2, 22.0), 1.15, 1.32, segs=12)
    jaw_local = _subdiv_chamfer_prism(4.6, 2.3, 4.4, ch_xy=0.45, ch_bot=1.55, z_tiers=3)
    notch_local = box_xyz(-0.95, 0.95, -1.8, 1.8, 1.95, 5.2)
    jaw_head = (jaw_local - notch_local).rotate([0.0, -12.0, 8.0]).translate([-7.8, -1.2, 20.6])
    gear_parts.extend([wrench_shaft, jaw_head])

    return _finalize_critter([*ind_parts, *gear_parts], [imp_mesh])


# ==============================================================================
# Canonical Pack Registry & Geometric Audit Suite
# ==============================================================================
CRITTER_SPECS: List[CritterSpec] = [
    CritterSpec(
        code="C01",
        slug="C01_Lantern_Toad",
        display_name="Lantern Toad",
        stl_stem="GD_FAM_C01_Lantern_Toad_32mm",
        theme_blurb="Plump warty swamp toad clutching a gothic iron lantern in its jaws and forelegs on mossy cobblestones.",
        base_theme="Mossy cobblestones & swamp toadstools",
        builder=build_c01_lantern_toad,
    ),
    CritterSpec(
        code="C02",
        slug="C02_Candle_Rat",
        display_name="Candle Rat",
        stl_stem="GD_FAM_C02_Candle_Rat_32mm",
        theme_blurb="Hooded cellar familiar rat carrying a melting tallow candle stub with cascading wax drips on cracked flagstones.",
        base_theme="Cracked dungeon flagstones & masonry rubble",
        builder=build_c02_candle_rat,
    ),
    CritterSpec(
        code="C03",
        slug="C03_Relic_Beetle",
        display_name="Relic Beetle",
        stl_stem="GD_FAM_C03_Relic_Beetle_32mm",
        theme_blurb="Armored gothic scarab carrying a miniature cathedral reliquary shrine with corner pinnacles on ancient crypt slabs.",
        base_theme="Ancient crypt paving slabs & rubble",
        builder=build_c03_relic_beetle,
    ),
    CritterSpec(
        code="C04",
        slug="C04_Censer_Owl",
        display_name="Censer Owl",
        stl_stem="GD_FAM_C04_Censer_Owl_32mm",
        theme_blurb="Stout perched gothic horned owl clutching a grounded chained incense censer orb tucked tightly against its stone pier.",
        base_theme="Weathered octagonal gothic boundary pier & flagstones",
        builder=build_c04_censer_owl,
    ),
    CritterSpec(
        code="C05",
        slug="C05_Pipe_Imp",
        display_name="Pipe Imp",
        stl_stem="GD_FAM_C05_Pipe_Imp_32mm",
        theme_blurb="Cheeky squat industrial pipe gremlin with pushed-up brass goggles perched astride a riveted pipe elbow, spoked valve wheel, and floor grate.",
        base_theme="Bolted industrial deck, slotted drainage grate & pipe manifold",
        builder=build_c05_pipe_imp,
    ),
]


def measure_min_feature_thickness_mm(m: mf.Manifold, z_step: float = 0.60) -> Dict[str, Any]:
    bb = m.bounding_box()
    z0 = max(4.4, float(bb[2]) + 4.4)
    z1 = float(bb[5]) - 1.4
    if z1 <= z0:
        return {"min_surviving_diam_mm": 0.0, "thin_area_frac_at_1_2mm": 1.0, "passed": False}

    zs = np.arange(z0, z1, float(z_step))
    worst_thin_frac = 0.0
    worst_z = z0
    total_area_all = 0.0
    thin_area_all = 0.0

    for z in zs:
        cs = m.slice(float(z))
        a_tot = float(cs.area())
        if a_tot < 2.0:
            continue
        eroded = cs.offset(-0.60, mf.JoinType.Round)
        opened = eroded.offset(0.60, mf.JoinType.Round) if not eroded.is_empty() else mf.CrossSection()
        thin_cs = cs - opened
        a_thin = max(0.0, float(thin_cs.area()))
        frac = a_thin / a_tot
        total_area_all += a_tot
        thin_area_all += a_thin
        if frac > worst_thin_frac:
            worst_thin_frac = frac
            worst_z = float(z)

    avg_thin_frac = thin_area_all / max(1e-6, total_area_all)
    passed = bool(avg_thin_frac <= 0.06 and worst_thin_frac <= 0.25)
    return {
        "target_min_thickness_mm": 1.2,
        "avg_sub_1_2mm_area_pct": round(100.0 * avg_thin_frac, 2),
        "worst_slice_sub_1_2mm_pct": round(100.0 * worst_thin_frac, 2),
        "worst_slice_z_mm": round(worst_z, 2),
        "passed": passed,
    }


def build_and_export_all_critters(out_stl_dir: Path) -> List[Dict[str, Any]]:
    out_stl_dir = Path(out_stl_dir)
    out_stl_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []

    for spec in CRITTER_SPECS:
        m = spec.builder()
        stl_path = out_stl_dir / f"{spec.stl_stem}.stl"
        export_watertight_stl(m, stl_path, keep_largest_island=True, ground_z=True, center_xy=False)

        dfam = audit_dfam_part(stl_path, name=spec.stl_stem, bed_mm=(180.0, 180.0, 180.0))
        spikes = audit_surface_spikes(stl_path)
        underside = verify_underside_mark_and_pocket(m)
        thickness = measure_min_feature_thickness_mm(m)

        rec = {
            "code": spec.code,
            "slug": spec.slug,
            "display_name": spec.display_name,
            "stl_stem": spec.stl_stem,
            "stl_path": str(stl_path),
            "theme_blurb": spec.theme_blurb,
            "base_theme": spec.base_theme,
            "dfam": dfam,
            "surface_spikes": spikes,
            "underside": underside,
            "thickness": thickness,
        }
        results.append(rec)
    return results

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build GrimDad Tier-T 32mm Objective Critters STLs")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for 5 watertight STLs")
    args = ap.parse_args(argv)
    results = build_and_export_all_critters(args.out_dir)
    print(json.dumps([{"code": r["code"], "stl": r["stl_path"], "passed": r["underside"]["passed"]} for r in results], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
