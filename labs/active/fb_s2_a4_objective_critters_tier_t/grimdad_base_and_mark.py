#!/usr/bin/env python3
"""
GrimDad 32mm Beveled Base, Magnet Pocket & Underside Full Wordmark Engine
=========================================================================
Canonical tabletop base builder for GrimDad Tier-T 32mm supportless minis:
  - Standard beveled 32.0 mm round base (`D_bot = 32.0 mm`, `D_top = 29.4 mm`,
    `H = 3.8 mm`, crisp upper rim micro-chamfer).
  - Centered underside `6.2 mm x 2.2 mm` magnet pocket (fits standard 6x2mm
    round neodymium magnets with 0.2 mm print clearance).
  - Crisp `20–22 mm` wide (default `21.0 mm`), `0.42 mm` deep `45°` chamfered
    V-groove deboss of the FULL **`GrimDad`** gothic wordmark loaded directly
    from the canonical silhouette PNG:
      `G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\02_Simplified_Silhouette\GrimDad_Wordmark_Silhouette_Black_2000w.png`
  - STRICT KEVIN DEC 28 RULE: NEVER uses `GD` monogram on physical 3D prints!
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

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


if __name__ == "__main__":
    import json, tempfile
    from cosplaydad.cad.stl_io import audit_dfam_part, export_watertight_stl
    from cosplaydad.cad.bambu_slice_qa import audit_stl_bambu_warning

    base, info = build_grimdad_32mm_base()
    v = verify_underside_mark_and_pocket(base)
    print("Base info:", json.dumps(info, indent=2))
    print("Verify:", json.dumps(v, indent=2))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "test_base_32mm.stl"
        export_watertight_stl(base, p, keep_largest_island=True, ground_z=True)
        qa = audit_dfam_part(p)
        print("DfAM:", json.dumps(qa, indent=2))
        w = audit_stl_bambu_warning(p, label="test_base_32mm")
        print("Bambu CLI warning:", repr(w))
