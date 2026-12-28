#!/usr/bin/env python3
"""
Sunna "Mischief Meteor Hammer" (Zenless Zone Zero) — Parametric Analytical CAD Engine
=====================================================================================
Lab Sprint: `labs/active/sunna_hammer_autolab/hammer_engine.py`

Pure analytical `manifold3d` + `shapely` + `matplotlib.textpath` parametric geometry kernel
built for AutoLab iterative convergence (`R01` -> `R02` -> `R03` -> Champion) and Stage 6
color-separated multi-plate Bambu P2S `.3mf` kit generation.

World Coordinate System (matches AutoLab `view_axis="Y"` front ortho camera from `-Y`):
  - `X`: Hammer head axis (`X = 0` at shaft centerline, `-X` = Mint 4-horned striking cap LEFT,
         `+X` = Pink rear cap & swept `PUFF` wing tips RIGHT)
  - `Y`: Depth axis (`-Y` = Front ortho face, `+Y` = Back face; bilaterally symmetric across `Y = 0`)
  - `Z`: Vertical height (`Z = 0.0` at bottom of Bubblegum charm -> `Z = 1050.0 mm` at top horn tip;
         Hammer head horizontal centerline at `Z = 900.0 mm`)
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon
from shapely.ops import unary_union

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold, smoothstep

FONT_ARIAL_BLACK = Path(r"C:\Windows\Fonts\ariblk.ttf")
FONT_BAHNSCHRIFT = Path(r"C:\Windows\Fonts\bahnschrift.ttf")


@dataclass
class HammerConfig:
    """Tunable parametric specification for Sunna's Mischief Meteor Hammer."""

    # Global reference scale (1:1 anime/con scale anchored to v2 blueprint metrology)
    total_height_mm: float = 1050.0
    head_z_mm: float = 900.0

    # --- 1. Striking Cap (Mint 4-Horned Toroidal Ring + Pink Funnel + Black Core) ---
    mint_ring_x_front: float = -234.0
    mint_ring_x_back: float = -173.0
    mint_ring_r_outer: float = 104.0
    mint_ring_r_inner: float = 72.0
    horn_tip_radius: float = 150.0        # Top horn tip at Z = 900 + 150 = 1050 mm!
    horn_base_half_w: float = 34.0
    horn_tip_round_r: float = 7.5
    horn_blend_power: float = 1.65        # Higher = sleeker concave horn flare blend into ring
    funnel_x_front: float = -226.0
    funnel_x_back: float = -168.0
    funnel_core_r: float = 29.0
    funnel_bore_depth: float = 24.0

    # --- 2. Matte-Black Scalloped Collar ---
    collar_x_front: float = -178.0
    collar_x_back: float = -144.0
    collar_r_base: float = 91.5
    collar_scallop_count: int = 12
    collar_scallop_amp: float = 6.5

    # --- 3. Chunky Pastel Barrel Body ---
    barrel_x_front: float = -150.0
    barrel_x_back: float = 172.0
    barrel_r_front: float = 90.0
    barrel_r_mid: float = 109.5
    barrel_r_rear: float = 95.5
    barrel_mid_x: float = -22.0           # Peak fullness slightly forward of shaft
    checker_rows: int = 2
    checker_cols: int = 28
    checker_x0: float = -142.0
    checker_x1: float = -112.0
    checker_relief_mm: float = 2.0        # Crisp raised/stepped checkerboard tiles
    groove_depth_mm: float = 1.6          # Wavy squiggle & diagonal pastel sash paint-border grooves
    enable_surface_grooves: bool = True

    # --- 4. Rounded Pink Rear End Cap ---
    rear_cap_x_front: float = 166.0
    rear_cap_x_back: float = 205.0
    rear_cap_r_outer: float = 101.0
    rear_cap_medallion_r: float = 62.0
    rear_cap_medallion_depth: float = 6.0

    # --- 5. Swept-Back 4-Step White Angel Wings + Embossed `PUFF` ---
    wing_thickness_mm: float = 23.0
    wing_bevel_layers: int = 6
    wing_x_shift: float = 0.0
    wing_z_shift: float = 0.0
    wing_scale: float = 1.0
    puff_font_height_mm: float = 48.0
    puff_relief_mm: float = 4.6
    puff_angle_deg: float = 27.0
    puff_x_center: float = 86.0
    puff_z_center: float = 926.0
    wing_4step_feathers: bool = True      # Cleaner 4-step swept feather contour
    wing_feather_valleys: bool = False   # Sculpted feather-lobe crease flutes (R02)
    wing_machined_r03: bool = False      # R03 crisp machined bevel + outward rear feather flare + deep V-notches
    smooth_wave_collars_r04: bool = False # R04 smooth sinusoidal scalloped wave collars (zero spiky gear-studs!) + cantilevered lifted PUFF wing + plump rounded horn tips
    raised_sash_ribbons: bool = False    # R03 crisp proud beveled wavy squiggle + diagonal sash bands
    crisp_collar_undercuts: bool = False # R03 crisp shadow grooves separating collar/device/pommel/charm
    device_top_bow: bool = False         # Cute mini bow collar perched atop mini-device (R02+)
    charm_open_eyelet: bool = False      # Tangent ring kiss preserving open eyelet void (R02+)

    # --- 6. Twin Puffy Sculpted Top Ribbon Bows ---
    bow_x_left: float = -88.0
    bow_x_right: float = -42.0
    bow_z_lift: float = 9.0
    bow_length_mm: float = 40.0
    bow_width_mm: float = 24.0
    bow_height_mm: float = 15.0
    bow_puffy_detail: bool = True

    # --- 7. Neck Collar (Pink Upper + Scalloped Mint Lower) ---
    neck_z_top: float = 804.0
    neck_z_mid: float = 752.0
    neck_z_bot: float = 710.0
    neck_r_top: float = 40.0
    neck_r_waist: float = 32.0
    neck_r_bot: float = 36.5
    neck_scallop_count: int = 10
    neck_scallop_amp: float = 3.5

    # --- 8. Shaft, Triple Chevrons, Guard Rings, Mini-Device Box, & `STAFF♡` ---
    shaft_r: float = 15.4                 # Ø30.8 mm stout cosplay shaft
    shaft_z_top: float = 720.0
    shaft_z_bot: float = 135.0
    chevron_z_top: float = 696.0
    chevron_spacing_mm: float = 15.0
    chevron_relief_mm: float = 2.2
    guard_z_upper: float = 634.0
    guard_z_lower: float = 540.0
    guard_ring_r: float = 23.5
    device_z_center: float = 587.0
    device_w_x: float = 47.0
    device_w_y: float = 44.0
    device_h_z: float = 68.0
    device_corner_r: float = 9.0
    device_screen_detail: bool = True
    staff_text_relief_mm: float = 1.6
    staff_text_z_center: float = 212.0

    # --- 9. Horizontal Twin-Disc Pink Roller Pommel ---
    pommel_z_center: float = 125.0
    pommel_r_outer: float = 24.0
    pommel_half_y: float = 34.0
    pommel_disc_r: float = 24.5
    pommel_disc_thick: float = 12.0
    pommel_rim_recess: float = 3.5
    eyelet_z_center: float = 92.0
    eyelet_r_outer: float = 11.5
    eyelet_r_inner: float = 5.5
    eyelet_thick: float = 7.0

    # --- 10. Smooth Cat-Eared Bubblegum Mascot Charm (`Z = 0 .. 86 mm`) ---
    charm_z_bot: float = 0.0
    charm_skirt_h: float = 37.0
    charm_skirt_r_bot: float = 19.5
    charm_skirt_r_top: float = 13.0
    charm_head_z_center: float = 52.0
    charm_head_rx: float = 21.0
    charm_head_ry: float = 18.5
    charm_head_rz: float = 18.0
    charm_ear_tip_z: float = 79.0
    charm_face_detail: bool = True
    charm_skirt_pleats: int = 10
    charm_pleat_amp: float = 1.4

    # Mesh angular smoothness
    radial_segs: int = 72
    axial_steps: int = 44

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# SHARED ANALYTICAL GEOMETRY PRIMITIVES
# ==============================================================================

def barrel_radius_at_x(x: float, cfg: HammerConfig) -> float:
    """Smooth cosine-blended barrel outer radius profile along X (`barrel_x_front .. barrel_x_back`)."""
    if x <= cfg.barrel_mid_x:
        t = (x - cfg.barrel_x_front) / max(1e-6, cfg.barrel_mid_x - cfg.barrel_x_front)
        t = max(0.0, min(1.0, t))
        # Rounded barrel swell from front collar to mid belly
        s = math.sin(0.5 * math.pi * t) ** 0.78
        return cfg.barrel_r_front + (cfg.barrel_r_mid - cfg.barrel_r_front) * s
    else:
        t = (x - cfg.barrel_mid_x) / max(1e-6, cfg.barrel_x_back - cfg.barrel_mid_x)
        t = max(0.0, min(1.0, t))
        s = 0.5 * (1.0 - math.cos(math.pi * t))
        return cfg.barrel_r_mid + (cfg.barrel_r_rear - cfg.barrel_r_mid) * (s ** 1.15)


def revolve_profile_x(
    xr_points: Sequence[Tuple[float, float]],
    z_center: float,
    segs: int = 72,
    cap_start: bool = True,
    cap_end: bool = True,
) -> mf.Manifold:
    """Revolve an `(x, r)` profile around horizontal axis `(y=0, z=z_center)`."""
    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca = np.cos(angles)
    sa = np.sin(angles)
    rings = []
    for x, r in xr_points:
        rr = max(0.05, float(r))
        pts = np.stack([np.full(segs, float(x)), rr * ca, z_center + rr * sa], axis=1)
        rings.append(pts)
    x0 = float(xr_points[0][0])
    x1 = float(xr_points[-1][0])
    return loft_rings_manifold(
        rings,
        cap_start=cap_start,
        cap_end=cap_end,
        start_center=np.array([x0, 0.0, z_center]),
        end_center=np.array([x1, 0.0, z_center]),
    )


def revolve_profile_z(
    zr_points: Sequence[Tuple[float, float]],
    segs: int = 64,
    cap_start: bool = True,
    cap_end: bool = True,
) -> mf.Manifold:
    """Revolve a `(z, r)` profile around vertical axis `(x=0, y=0)`."""
    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca = np.cos(angles)
    sa = np.sin(angles)
    rings = []
    for z, r in zr_points:
        rr = max(0.05, float(r))
        pts = np.stack([rr * ca, rr * sa, np.full(segs, float(z))], axis=1)
        rings.append(pts)
    return loft_rings_manifold(
        rings,
        cap_start=cap_start,
        cap_end=cap_end,
        start_center=np.array([0.0, 0.0, float(zr_points[0][0])]),
        end_center=np.array([0.0, 0.0, float(zr_points[-1][0])]),
    )


def _shapely_to_cross_section(geom) -> mf.CrossSection:
    """Convert any Shapely Polygon/MultiPolygon (with holes) cleanly into `mf.CrossSection`."""
    polys_ccw: List[List[Tuple[float, float]]] = []
    geoms = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    for g in geoms:
        if g.is_empty or g.area < 1e-4:
            continue
        ext = list(g.exterior.coords)[:-1]
        if len(ext) >= 3:
            # Ensure CCW for outer ring
            if not Polygon(ext).exterior.is_ccw:
                ext = ext[::-1]
            polys_ccw.append([(float(x), float(y)) for x, y in ext])
        for hole in g.interiors:
            hc = list(hole.coords)[:-1]
            if len(hc) >= 3:
                # CW for holes
                if Polygon(hc).exterior.is_ccw:
                    hc = hc[::-1]
                polys_ccw.append([(float(x), float(y)) for x, y in hc])
    if not polys_ccw:
        return mf.CrossSection()
    return mf.CrossSection(polys_ccw, mf.FillRule.NonZero)


def text_to_shapely_polygons(
    text: str,
    font_path: Path,
    target_height_mm: float,
    letter_spacing_extra: float = 0.0,
) -> Any:
    """Convert crisp TrueType font glyphs into centered 2D Shapely geometry (`height = target_height_mm`)."""
    fp = FontProperties(fname=str(font_path))
    tp = TextPath((0, 0), text, size=100.0, prop=fp)
    raw_polys = tp.to_polygons()
    if not raw_polys:
        return Polygon()

    # Build proper outer + hole polygons via winding / containment
    poly_objs = []
    for pts in raw_polys:
        if len(pts) < 3:
            continue
        p = Polygon(pts).buffer(0.0)
        if not p.is_empty and p.area > 1e-3:
            poly_objs.append(p)
    if not poly_objs:
        return Polygon()

    # Sort largest first; subtract interior holes cleanly (handles 'P' counter and 'A' counter!)
    poly_objs.sort(key=lambda p: p.area, reverse=True)
    outers: List[Polygon] = []
    holes: List[Polygon] = []
    for p in poly_objs:
        inside_outer = any(o.contains(p.representative_point()) for o in outers)
        if inside_outer:
            holes.append(p)
        else:
            outers.append(p)

    shape = unary_union(outers)
    if holes:
        shape = shape.difference(unary_union(holes))
    shape = shape.buffer(0.0)

    minx, miny, maxx, maxy = shape.bounds
    h = max(1e-6, maxy - miny)
    s = target_height_mm / h
    cx = 0.5 * (minx + maxx)
    cy = 0.5 * (miny + maxy)

    from shapely.affinity import scale, translate
    shape = translate(shape, -cx, -cy)
    shape = scale(shape, xfact=s, yfact=s, origin=(0.0, 0.0))
    if abs(letter_spacing_extra) > 1e-5:
        shape = shape.buffer(letter_spacing_extra)
    return shape


def build_beveled_2d_extrusion(
    shape_2d: Any,
    depth_mm: float,
    bevel_mm: float = 0.0,
    bevel_layers: int = 4,
) -> mf.Manifold:
    """Extrude a 2D Shapely polygon along `+Z` (`0 .. depth_mm`) with optional smooth domed top bevel."""
    if shape_2d.is_empty:
        return mf.Manifold()
    if bevel_mm <= 0.05 or bevel_layers <= 1:
        cs = _shapely_to_cross_section(shape_2d)
        return cs.extrude(depth_mm)

    bevel_h = min(bevel_mm, depth_mm * 0.65)
    base_h = max(0.2, depth_mm - bevel_h)
    parts: List[mf.Manifold] = []
    # Base slab
    cs0 = _shapely_to_cross_section(shape_2d)
    parts.append(cs0.extrude(base_h + 0.15))

    # Stacked stepped domed bevel slices (elliptical pillow bevel)
    dz = bevel_h / bevel_layers
    for i in range(bevel_layers):
        t = (i + 0.5) / bevel_layers
        # Elliptical inset along top cap
        inset = bevel_mm * (1.0 - math.sqrt(max(0.0, 1.0 - t * t))) * 0.92
        g = shape_2d.buffer(-inset)
        if g.is_empty or g.area < 0.5:
            break
        cs = _shapely_to_cross_section(g)
        z0 = base_h + i * dz
        parts.append(cs.extrude(dz + 0.18).translate([0.0, 0.0, z0]))
    return batch_union(parts)


def warp_manifold_onto_barrel_y(
    m: mf.Manifold,
    cfg: HammerConfig,
    side_sign: float = -1.0,
    radial_embed_mm: float = 5.0,
    rear_flare_mm: float = 0.0,
) -> mf.Manifold:
    """
    Smoothly wrap a flat XY-plane (or XZ-plane) slab built with local `(x, z, depth_out)`
    onto the curved `±Y` flank of the cylindrical hammer barrel!

    Input coordinates of `m`:
      - `u = x`: axial world X along hammer barrel
      - `v = y`: vertical offset `dz` relative to `head_z_mm` (will map to arc along barrel!)
      - `w = z`: outward radial thickness (`0` = inner base -> `thickness` = outer surface)
    """
    mesh = m.to_mesh()
    vp = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64).copy()
    faces = np.asarray(mesh.tri_verts, dtype=np.uint32)

    out_vp = np.zeros_like(vp)
    for i in range(len(vp)):
        x = vp[i, 0]
        dz = vp[i, 1]
        w = vp[i, 2]
        rb = barrel_radius_at_x(max(cfg.barrel_x_front, min(cfg.barrel_x_back, x)), cfg)
        ang = math.atan2(dz, rb * 1.12)
        # Smooth outward aerodynamic wing-tip flare past X=+115mm so rear feathers sweep proudly free!
        flare = 0.0
        if rear_flare_mm > 0.0 and x > 115.0:
            tf = min(1.0, (x - 115.0) / 105.0)
            flare = rear_flare_mm * (tf * tf)
        r_eff = rb - radial_embed_mm + w + flare
        y_surf = side_sign * (r_eff * math.cos(ang))
        z_surf = cfg.head_z_mm + dz * (1.0 + 0.03 * (w / max(1.0, cfg.wing_thickness_mm)))
        out_vp[i, 0] = x
        out_vp[i, 1] = y_surf
        out_vp[i, 2] = z_surf

    # Fix orientation if side_sign flips handedness
    p0 = out_vp[faces[:, 0]]
    p1 = out_vp[faces[:, 1]]
    p2 = out_vp[faces[:, 2]]
    svol = float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) / 6.0
    if svol < 0.0:
        faces = faces[:, [0, 2, 1]]

    m_out = mf.Mesh(
        vert_properties=np.array(out_vp, dtype=np.float32, order="C", copy=True),
        tri_verts=np.array(faces, dtype=np.uint32, order="C", copy=True),
    )
    m_out.merge()
    return mf.Manifold(m_out)


# ==============================================================================
# 10 MODULAR COMPONENT BUILDERS (EXACT WORLD COORDINATES)
# ==============================================================================

def build_striking_cap_mint(cfg: HammerConfig, include_horns: bool = True) -> mf.Manifold:
    """
    Mint-green 4-horned toroidal striking ring (`X = mint_ring_x_front .. mint_ring_x_back`).
    Smooth elliptical-torus cross-section with 4 seamlessly blended radial spikes at 12/3/6/9 o'clock.
    """
    zc = cfg.head_z_mm
    xf = cfg.mint_ring_x_front
    xb = cfg.mint_ring_x_back
    xc = 0.5 * (xf + xb)
    half_x = 0.5 * (xb - xf)
    ro = cfg.mint_ring_r_outer
    ri = cfg.mint_ring_r_inner

    # Smooth rounded-torus solid ring (revolved closed loop profile!)
    n_prof = 32
    rx_p = half_x
    rr_p = 0.5 * (ro - ri)
    r_mid = 0.5 * (ro + ri)

    # Outer & inner rings lofted as a closed torus tube around X axis
    segs = cfg.radial_segs
    phi = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    c_phi, s_phi = np.cos(phi), np.sin(phi)

    torus_rings = []
    for k in range(n_prof):
        th = 2.0 * math.pi * k / n_prof
        # Slightly flatter rear face & plumper bullnose front rim
        ct, st = math.cos(th), math.sin(th)
        # Superellipse exponent 0.82 gives sleek anime plump ring edge!
        ct_s = math.copysign(abs(ct) ** 0.85, ct)
        st_s = math.copysign(abs(st) ** 0.85, st)
        xk = xc + rx_p * ct_s
        rk = r_mid + rr_p * st_s
        pts = np.stack([np.full(segs, xk), rk * c_phi, zc + rk * s_phi], axis=1)
        torus_rings.append(pts)

    ring_m = loft_rings_manifold(torus_rings, closed_loop=True)
    if not include_horns:
        return ring_m

    # 4 smoothly blended radial conical horn spikes at 12, 3, 6, 9 o'clock!
    # Built as smooth spline-tapered revolution cones emerging organically from inside the ring wall.
    r_start = r_mid + 2.0
    r_tip = cfg.horn_tip_radius
    n_h = 20
    horn_zr: List[Tuple[float, float]] = []
    for i in range(n_h):
        t = i / (n_h - 1)
        rr = r_start + (r_tip - r_start) * t
        if t < 0.84:
            u = t / 0.84
            # Concave flare at base smoothly tapering into plump rounded tip
            rad = cfg.horn_tip_round_r + (cfg.horn_base_half_w - cfg.horn_tip_round_r) * ((1.0 - u) ** cfg.horn_blend_power)
        else:
            # Smooth hemispherical dome cap on tip!
            u = (t - 0.84) / 0.16
            rad = cfg.horn_tip_round_r * math.sqrt(max(0.02, 1.0 - u * u))
        horn_zr.append((rr, rad))

    # Build one horn pointing straight +Z from Z=0, translate to (xc, 0, zc), rotate around X axis!
    # Flatten slightly along X so it sits gracefully inside the mint ring width!
    h_base = revolve_profile_z(horn_zr, segs=40, cap_start=True, cap_end=True)
    # Scale X slightly to match ring thickness cleanly (no overhang past mint ring front/rear!)
    scale_x = min(0.92, (half_x * 0.94) / max(1.0, cfg.horn_base_half_w))
    h_base = h_base.scale([scale_x, 1.0, 1.0])

    horns = []
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        h = h_base.rotate([ang_deg, 0.0, 0.0]).translate([xc, 0.0, zc])
        horns.append(h)

    return batch_union([ring_m] + horns)


def build_striking_funnel_pink(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Returns `(pink_concave_funnel, black_center_core)` nesting seamlessly inside the mint striking ring.
    """
    zc = cfg.head_z_mm
    xf = cfg.funnel_x_front
    xb = cfg.funnel_x_back
    r_outer_rim = cfg.mint_ring_r_inner + 6.0
    r_core = cfg.funnel_core_r

    # Concave pink funnel shell (revolved solid with concave front dish + recessed bore cavity!)
    outer_pts = [
        (xf + 4.0, r_outer_rim),
        (xb, r_outer_rim + 4.0),
    ]
    # Build solid disk from xf..xb then carve concave parabolic dish + deep central bore
    solid_disk = revolve_profile_x(
        [
            (xf + 1.0, r_outer_rim - 2.0),
            (xf + 8.0, r_outer_rim + 3.0),
            (xb, r_outer_rim + 4.0),
        ],
        z_center=zc,
        segs=cfg.radial_segs,
    )

    # Concave bell dish cutter (from xf-12 into xb-8)
    n_dish = 20
    dish_pts = [(xf - 15.0, r_outer_rim + 1.0)]
    for i in range(n_dish):
        t = i / (n_dish - 1)
        x = (xf + 0.5) + (xb - 14.0 - (xf + 0.5)) * t
        # Smooth trumpet-like concave curve
        r = r_core + (r_outer_rim - 5.5 - r_core) * ((1.0 - t) ** 1.45)
        dish_pts.append((x, r))
    dish_pts.append((xb - 12.0, r_core))
    dish_cutter = revolve_profile_x(dish_pts, z_center=zc, segs=cfg.radial_segs)

    # Center black recessed bore cutter + matching black core plug
    bore_x0 = xb - 16.0
    bore_x1 = xb + 6.0
    bore_cutter = revolve_profile_x(
        [(xf - 5.0, r_core), (bore_x0 + cfg.funnel_bore_depth, r_core)],
        z_center=zc,
        segs=48,
    )
    pink_funnel = solid_disk - dish_cutter - bore_cutter

    # Deep recessed black core plug (with shallow blind cup opening for deep shadow look!)
    core_outer = revolve_profile_x(
        [(bore_x0 - 2.0, r_core + 2.5), (bore_x1 + 10.0, r_core + 4.0)],
        z_center=zc,
        segs=48,
    )
    core_cup = revolve_profile_x(
        [(xf - 5.0, r_core - 3.5), (bore_x0 + 18.0, r_core - 5.5)],
        z_center=zc,
        segs=48,
    )
    black_core = core_outer - core_cup
    return pink_funnel, black_core


def build_black_scalloped_collar(cfg: HammerConfig) -> mf.Manifold:
    """Matte-black scalloped collar ring sitting directly behind the mint striking ring."""
    zc = cfg.head_z_mm
    xf = cfg.collar_x_front
    xb = cfg.collar_x_back
    if cfg.smooth_wave_collars_r04:
        # Smooth continuous sinusoidal scalloped wave flange (plump anime rubber wave, ZERO spiky cog studs!)
        segs = max(cfg.radial_segs, 96)
        angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        ca, sa = np.cos(angles), np.sin(angles)
        n_sc = cfg.collar_scallop_count
        wave = 0.5 * (1.0 + np.cos(n_sc * angles))  # 0..1 smooth rounded wave
        n_x = 12
        rings = []
        for i in range(n_x):
            t = i / (n_x - 1)
            # Rounded wave-skirt contour along X: tucked in at front, undulating wave edge at rear!
            x_base = xf + (xb - xf) * t
            # Wave projects back gently along X on rear edge and softly swells radially
            x_ring = x_base + (5.0 * wave * (t ** 1.6))
            r_ring = (cfg.collar_r_base - 1.5) + (3.2 * math.sin(math.pi * t)) + (2.6 * wave * math.sin(math.pi * t))
            rings.append(np.stack([x_ring, r_ring * ca, zc + r_ring * sa], axis=1))
        return loft_rings_manifold(
            rings,
            cap_start=True,
            cap_end=True,
            start_center=np.array([xf, 0.0, zc]),
            end_center=np.array([xb, 0.0, zc]),
        )

    base = revolve_profile_x(
        [
            (xf, cfg.collar_r_base - 4.0),
            (xf + 5.0, cfg.collar_r_base + 1.5),
            (xb - 4.0, cfg.collar_r_base + 1.0),
            (xb, cfg.collar_r_base - 3.0),
        ],
        z_center=zc,
        segs=cfg.radial_segs,
    )

    # 12 smooth puffy radial scallop lobes hugging the collar!
    n_sc = cfg.collar_scallop_count
    lobes = []
    lobe_x = 0.5 * (xf + xb)
    lobe_len = (xb - xf) * 0.48
    lobe_r_tang = (2.0 * math.pi * cfg.collar_r_base / n_sc) * 0.44
    lobe_r_rad = cfg.collar_scallop_amp + 5.0
    unit_lobe = mf.Manifold.sphere(1.0, circular_segments=24).scale([lobe_len, lobe_r_rad, lobe_r_tang])
    for k in range(n_sc):
        ang = 2.0 * math.pi * k / n_sc
        r_pos = cfg.collar_r_base - 2.5
        ly = r_pos * math.cos(ang)
        lz = zc + r_pos * math.sin(ang)
        lb = unit_lobe.rotate([math.degrees(ang), 0.0, 0.0]).translate([lobe_x, ly, lz])
        lobes.append(lb)

    return batch_union([base] + lobes)


def build_barrel_body(cfg: HammerConfig) -> mf.Manifold:
    """
    Main white pastel barrel body (`barrel_x_front .. barrel_x_back`) with:
      - Smooth anime capsule-barrel curvature
      - Crisp 2-row raised/stepped checkerboard tiles right behind the black scalloped collar
      - Subtle debossed wavy squiggle & diagonal pastel sash paint-border grooves!
    """
    zc = cfg.head_z_mm
    xs = np.linspace(cfg.barrel_x_front, cfg.barrel_x_back, cfg.axial_steps)
    xr_pts = [(float(x), barrel_radius_at_x(float(x), cfg)) for x in xs]
    barrel = revolve_profile_x(xr_pts, z_center=zc, segs=cfg.radial_segs)

    # 1. Crisp 2-row checkerboard tile band (`checker_x0 .. checker_x1`)
    tiles = []
    dx = (cfg.checker_x1 - cfg.checker_x0) / cfg.checker_rows
    dth = 2.0 * math.pi / cfg.checker_cols
    for r_idx in range(cfg.checker_rows):
        xm = cfg.checker_x0 + (r_idx + 0.5) * dx
        rb = barrel_radius_at_x(xm, cfg)
        tile_w_x = dx * 0.90
        tile_w_t = rb * dth * 0.90
        for c_idx in range(cfg.checker_cols):
            if (r_idx + c_idx) % 2 != 0:
                continue
            th = (c_idx + 0.5) * dth
            # Small smooth chamfered pillow block proud by checker_relief_mm
            blk = mf.Manifold.cube(
                [tile_w_x, cfg.checker_relief_mm + 6.0, tile_w_t], center=True
            )
            r_center = rb + cfg.checker_relief_mm * 0.5 - 2.5
            blk = blk.rotate([math.degrees(th), 0.0, 0.0]).translate(
                [xm, r_center * math.cos(th), zc + r_center * math.sin(th)]
            )
            tiles.append(blk)

    if tiles:
        barrel = batch_union([barrel] + tiles)

    # 2. Crisp V-grooved paint-border seams (wavy squiggle band + diagonal pastel sash + lower belly line)
    if cfg.enable_surface_grooves and cfg.groove_depth_mm > 0.2:
        grooves = []
        # Diagonal pastel sash groove sweeping from upper-front toward lower-rear (both flanks)
        n_g = 56
        ang_s = np.linspace(0.0, 2.0 * math.pi, n_g, endpoint=False)
        for sign_band, x_base, slope, amp_wave, freq_wave in (
            (1.0, -76.0, 18.0, 10.0, 4.0),   # Wavy grey squiggle stripe around front-mid barrel!
            (1.0, 32.0, -42.0, 0.0, 0.0),    # Diagonal pastel mint-pink sash border!
            (1.0, 58.0, -42.0, 0.0, 0.0),    # Second diagonal sash border!
        ):
            g_rings = []
            r_tube = cfg.groove_depth_mm * 1.15
            m_tube = 8
            for k in range(n_g):
                th = float(ang_s[k])
                # Map cos/sin symmetrically across Y=0 (sin(th) = vertical Z!)
                xg = x_base + slope * math.sin(th) + amp_wave * math.sin(freq_wave * th)
                xg = max(cfg.barrel_x_front + 6.0, min(cfg.barrel_x_back - 6.0, xg))
                rb = barrel_radius_at_x(xg, cfg)
                p = np.array([xg, rb * math.cos(th), zc + rb * math.sin(th)])
                # Local ring around radial normal & X
                n_rad = np.array([0.0, math.cos(th), math.sin(th)])
                t_x = np.array([1.0, 0.0, 0.0])
                ring = []
                for j in range(m_tube):
                    a = 2.0 * math.pi * j / m_tube
                    ring.append(p + r_tube * (math.cos(a) * t_x + math.sin(a) * n_rad))
                g_rings.append(np.asarray(ring))
            grooves.append(loft_rings_manifold(g_rings, closed_loop=True))
        barrel = batch_diff(barrel, grooves)

    # 3. R03 Crisp Raised Beveled Wavy Squiggle & Diagonal Pastel Sash Bands (catches dramatic studio light!)
    if cfg.raised_sash_ribbons:
        ribbons = []
        n_g = 64
        ang_s = np.linspace(0.0, 2.0 * math.pi, n_g, endpoint=False)
        for x_base, slope, amp_wave, freq_wave, half_w_x, proud_h in (
            (-78.0, 14.0, 9.5, 4.0, 6.2, 2.2),   # Crisp proud wavy grey squiggle band!
            (42.0, -38.0, 0.0, 0.0, 11.5, 2.0),  # Crisp proud diagonal mint-pink sash band!
        ):
            r_rings = []
            # Clean trapezoidal beveled cross-section embedded 2.5mm inside barrel, rising proud_h outside!
            prof = [
                (-half_w_x - 1.2, -2.5),
                (-half_w_x, 0.2),
                (-half_w_x + 1.4, proud_h),
                (+half_w_x - 1.4, proud_h),
                (+half_w_x, 0.2),
                (+half_w_x + 1.2, -2.5),
            ]
            for k in range(n_g):
                th = float(ang_s[k])
                xg = x_base + slope * math.sin(th) + amp_wave * math.sin(freq_wave * th)
                xg = max(cfg.barrel_x_front + 8.0, min(cfg.barrel_x_back - 8.0, xg))
                rb = barrel_radius_at_x(xg, cfg)
                n_rad = np.array([0.0, math.cos(th), math.sin(th)])
                t_x = np.array([1.0, 0.0, 0.0])
                p0 = np.array([xg, rb * math.cos(th), zc + rb * math.sin(th)])
                ring = [p0 + dx_p * t_x + dr_p * n_rad for dx_p, dr_p in prof]
                r_rings.append(np.asarray(ring))
            ribbons.append(loft_rings_manifold(r_rings, closed_loop=True))
        barrel = batch_union([barrel] + ribbons)

    return barrel


def build_rear_pink_cap(cfg: HammerConfig) -> mf.Manifold:
    """Smooth rounded bubblegum-pink rear drum end cap with recessed circular inner medallion."""
    zc = cfg.head_z_mm
    xf = cfg.rear_cap_x_front
    xb = cfg.rear_cap_x_back
    ro = cfg.rear_cap_r_outer
    rm = cfg.rear_cap_medallion_r

    n_edge = 18
    pts: List[Tuple[float, float]] = [(xf, barrel_radius_at_x(xf, cfg) - 2.0)]
    pts.append((xf + 4.0, ro - 1.5))
    # Smooth rounded outer rim sweeping to flat-chamfered rear face
    for i in range(n_edge):
        t = i / (n_edge - 1)
        th = 0.5 * math.pi * t
        x = (xf + 8.0) + (xb - (xf + 8.0)) * math.sin(th)
        r = (ro - 14.0) + 14.0 * math.cos(th)
        pts.append((x, r))
    pts.append((xb, rm + 8.0))

    cap = revolve_profile_x(pts, z_center=zc, segs=cfg.radial_segs)

    if cfg.crisp_collar_undercuts:
        # Bold rounded torus rim bead on rear pink cap + crisp shadow step groove against white barrel!
        rim_x = xf + 10.0
        rim_bead = revolve_profile_x(
            [
                (xf + 2.0, ro - 4.0),
                (xf + 7.0, ro + 3.5),
                (xf + 16.0, ro + 3.5),
                (xf + 22.0, ro - 1.0),
            ],
            z_center=zc,
            segs=cfg.radial_segs,
        )
        cap = cap + rim_bead

    # Crisp recessed circular medallion dish on rear face + raised concentric lip groove
    dish = revolve_profile_x(
        [
            (xb - cfg.rear_cap_medallion_depth, rm - 4.0),
            (xb - cfg.rear_cap_medallion_depth * 0.3, rm),
            (xb + 4.0, rm + 2.0),
        ],
        z_center=zc,
        segs=cfg.radial_segs,
    )
    inner_boss = revolve_profile_x(
        [
            (xb - cfg.rear_cap_medallion_depth - 2.0, rm - 11.0),
            (xb - 1.5, rm - 13.0),
        ],
        z_center=zc,
        segs=cfg.radial_segs,
    )
    return (cap - dish) + inner_boss


def build_puff_wing_pads(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build the pair of swept-back puffy white angel wing pads (`left_wing_-Y`, `right_wing_+Y`)
    AND the matching crisp bold **`PUFF`** typography reliefs (`left_puff_-Y`, `right_puff_+Y`)
    wrapped smoothly onto the curved barrel flanks!
    """
    # 2D wing contour in `(x, dz)` coordinates (dz relative to head_z_mm = 900.0):
    # Matches the iconic swept-back multi-lobed comic cloud/angel wing hugging the rear barrel!
    if cfg.smooth_wave_collars_r04:
        # R04: Plump cantilevered lifted angel wing with 3-4 wide rounded sweeping plumes & deep open V-notches!
        ctrl = [
            (14.0, -14.0),
            (54.0, -38.0),
            (108.0, -48.0),
            (152.0, -56.0),
            (196.0, -52.0),   # Plume 4 (plump sweeping lower-rear feather)
            (204.0, -34.0),
            (156.0, -18.0),   # Deep open V-notch 3
            (218.0, -2.0),    # Plume 3 (wide rounded middle feather extending boldly past rear cap!)
            (224.0, 18.0),
            (164.0, 28.0),    # Deep open V-notch 2
            (228.0, 56.0),    # Plume 2 (wide upper-mid sweeping feather!)
            (226.0, 76.0),
            (168.0, 76.0),    # Deep open V-notch 1
            (234.0, 114.0),   # Plume 1 (bold cantilevered top sweeping feather!)
            (210.0, 126.0),
            (162.0, 100.0),
            (130.0, 126.0),   # Clean upper-front crest
            (94.0, 118.0),
            (54.0, 72.0),
            (20.0, 22.0),
            (8.0, 2.0),
        ]
    elif cfg.wing_machined_r03:
        # R03: Bold plump rounded-tapered 4-plume swept wing with DEEP crisp V-notches
        # & clean lower-rear contour (eliminates lower-rear blue overshoot & upper-right red deficit!)
        ctrl = [
            (8.0, -24.0),
            (46.0, -50.0),
            (98.0, -58.0),
            (142.0, -68.0),
            (184.0, -68.0),   # Plume 4 (plump rounded tip)
            (196.0, -54.0),
            (154.0, -34.0),   # Deep V-notch 3
            (204.0, -20.0),   # Plume 3 (plump sweeping middle-low tip)
            (214.0, -2.0),
            (164.0, 14.0),    # Deep V-notch 2
            (216.0, 36.0),    # Plume 2 (plump upper-mid sweeping tip)
            (222.0, 56.0),
            (170.0, 68.0),    # Deep V-notch 1
            (224.0, 102.0),   # Plume 1 (bold top sweeping feather tip!)
            (206.0, 118.0),
            (160.0, 96.0),
            (132.0, 124.0),   # Crisp upper-front wing crest!
            (98.0, 118.0),
            (56.0, 72.0),
            (22.0, 24.0),
            (4.0, -4.0),
        ]
    elif cfg.wing_4step_feathers:
        # Crisp 4-step swept feather contour aligned to exact v2 blueprint & 1:1 CAD silhouette!
        ctrl = [
            (6.0, -28.0),
            (38.0, -56.0),
            (84.0, -64.0),
            (132.0, -82.0),
            (178.0, -84.0),   # Lower-rear trailing feather tip 4 (fills lower-rear RED!)
            (194.0, -68.0),
            (162.0, -44.0),
            (206.0, -32.0),   # Lower-mid feather tip 3
            (214.0, -12.0),
            (176.0, 10.0),
            (218.0, 34.0),    # Upper-mid feather tip 2
            (220.0, 52.0),
            (184.0, 62.0),
            (222.0, 96.0),    # Top sweeping feather tip 1 (reaches X=+222, Z=998!)
            (208.0, 112.0),
            (166.0, 96.0),
            (136.0, 126.0),   # Upper-front crest peak (Z=1026!)
            (102.0, 122.0),
            (60.0, 74.0),
            (22.0, 24.0),
            (2.0, -6.0),
        ]
    else:
        ctrl = [
            (24.0, -34.0),
            (60.0, -52.0),
            (132.0, -66.0),
            (176.0, -64.0),
            (158.0, -32.0),
            (204.0, -10.0),
            (174.0, 22.0),
            (212.0, 78.0),
            (196.0, 98.0),
            (136.0, 112.0),
            (74.0, 68.0),
            (24.0, 4.0),
        ]

    # Smooth Catmull-Rom / Chaikin corner rounding so feathers look sculpted & puffy, zero jagged corners!
    pts = np.asarray(ctrl, dtype=np.float64)
    pts[:, 0] = pts[:, 0] * cfg.wing_scale + cfg.wing_x_shift
    pts[:, 1] = pts[:, 1] * cfg.wing_scale + cfg.wing_z_shift
    for _ in range(3):
        n = len(pts)
        new_pts = []
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            new_pts.append(0.75 * p0 + 0.25 * p1)
            new_pts.append(0.25 * p0 + 0.75 * p1)
        pts = np.asarray(new_pts, dtype=np.float64)

    wing_poly = Polygon(pts).buffer(0.0)
    if cfg.wing_machined_r03:
        # Crisp machined step-bevel wing plate (flat architectural face + crisp 4.2mm chamfer border!)
        wing_flat = build_beveled_2d_extrusion(
            wing_poly,
            depth_mm=cfg.wing_thickness_mm,
            bevel_mm=4.2,
            bevel_layers=5,
        )
        # Add clean inset border step groove around the wing perimeter for sharp anime edge definition!
        inner_pad = wing_poly.buffer(-7.5)
        if not inner_pad.is_empty:
            step_pad = build_beveled_2d_extrusion(inner_pad, depth_mm=cfg.wing_thickness_mm + 2.2, bevel_mm=1.6, bevel_layers=3)
            wing_flat = wing_flat + step_pad
    else:
        wing_flat = build_beveled_2d_extrusion(
            wing_poly,
            depth_mm=cfg.wing_thickness_mm,
            bevel_mm=9.5,
            bevel_layers=cfg.wing_bevel_layers,
        )

    if cfg.wing_feather_valleys and not cfg.wing_machined_r03:
        # Carve smooth recessed feather separation flutes between the 4 swept feather lobes!
        from shapely.geometry import LineString
        flutes = []
        for p_a, p_b in (
            ((160.0, -42.0), (112.0, -44.0)),
            ((172.0, 10.0), (126.0, -6.0)),
            ((180.0, 60.0), (138.0, 44.0)),
        ):
            line_buf = LineString([p_a, p_b]).buffer(3.2, cap_style=1)
            flute_3d = build_beveled_2d_extrusion(line_buf, depth_mm=6.5, bevel_mm=2.4, bevel_layers=3)
            flute_3d = flute_3d.mirror([0.0, 0.0, 1.0]).translate([0.0, 0.0, cfg.wing_thickness_mm + 1.2])
            flutes.append(flute_3d)
        wing_flat = batch_diff(wing_flat, flutes)

    # Crisp vector `PUFF` lettering centered & angled cleanly along the swept wing!
    from shapely.affinity import rotate, translate
    puff_2d = text_to_shapely_polygons("PUFF", FONT_ARIAL_BLACK, cfg.puff_font_height_mm)
    # Place on front (-Y) wing: reading left-to-right ("PUFF") tilting upward along wing sweep!
    puff_front_2d = translate(
        rotate(puff_2d, cfg.puff_angle_deg, origin=(0.0, 0.0)),
        cfg.puff_x_center,
        cfg.puff_z_center - cfg.head_z_mm,
    )
    # Clip gently inside wing boundary so letters NEVER hang off wing edge
    puff_front_2d = puff_front_2d.intersection(wing_poly.buffer(-4.0))

    # On back (+Y) wing, mirror X so "PUFF" still reads correctly left-to-right when viewing the back!
    from shapely.affinity import scale as sh_scale
    puff_back_2d = translate(
        rotate(sh_scale(puff_2d, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0)), cfg.puff_angle_deg, origin=(0.0, 0.0)),
        cfg.puff_x_center,
        cfg.puff_z_center - cfg.head_z_mm,
    )
    puff_back_2d = puff_back_2d.intersection(wing_poly.buffer(-4.0))

    puff_depth = cfg.wing_thickness_mm + (2.2 if cfg.wing_machined_r03 else 0.0) + cfg.puff_relief_mm
    puff_bevel = 0.85 if cfg.wing_machined_r03 else 1.2
    puff_front_flat = build_beveled_2d_extrusion(
        puff_front_2d, depth_mm=puff_depth, bevel_mm=puff_bevel, bevel_layers=3
    )
    puff_back_flat = build_beveled_2d_extrusion(
        puff_back_2d, depth_mm=puff_depth, bevel_mm=puff_bevel, bevel_layers=3
    )

    # Wrap wings & PUFF reliefs seamlessly onto curved -Y and +Y flanks!
    rear_flare = 22.0 if cfg.smooth_wave_collars_r04 else (14.0 if cfg.wing_machined_r03 else 0.0)
    embed_mm = 5.5 if cfg.smooth_wave_collars_r04 else 8.5
    wing_front = warp_manifold_onto_barrel_y(wing_flat, cfg, side_sign=-1.0, radial_embed_mm=embed_mm, rear_flare_mm=rear_flare)
    wing_back = warp_manifold_onto_barrel_y(wing_flat, cfg, side_sign=+1.0, radial_embed_mm=embed_mm, rear_flare_mm=rear_flare)
    puff_front = warp_manifold_onto_barrel_y(puff_front_flat, cfg, side_sign=-1.0, radial_embed_mm=embed_mm, rear_flare_mm=rear_flare)
    puff_back = warp_manifold_onto_barrel_y(puff_back_flat, cfg, side_sign=+1.0, radial_embed_mm=embed_mm, rear_flare_mm=rear_flare)

    return wing_front, wing_back, puff_front, puff_back


def _build_single_puffy_bow(length_mm: float, width_mm: float, height_mm: float, puffy: bool = True) -> mf.Manifold:
    """Build one sculpted puffy anime ribbon bow centered at origin (loops along ±Y, pinch along X)."""
    hl = 0.5 * length_mm
    hw = 0.5 * width_mm
    hh = 0.5 * height_mm

    # Smooth puffed hourglass bow wings (left & right puffy pillow lobes + center cinched knot!)
    lobe = mf.Manifold.sphere(1.0, circular_segments=28).scale([hw * 0.92, hl * 0.54, hh * 0.85])
    # Sculpt subtle crease dimple in each bow loop for cute plush toy look!
    lobe_l = lobe.rotate([0.0, 0.0, 6.0]).translate([0.0, -hl * 0.46, 0.0])
    lobe_r = lobe.rotate([0.0, 0.0, -6.0]).translate([0.0, +hl * 0.46, 0.0])

    knot = mf.Manifold.sphere(1.0, circular_segments=24).scale([hw * 0.62, hl * 0.24, hh * 0.96])
    parts = [lobe_l, lobe_r, knot]
    if puffy:
        # Subtle inner pinch folds & rounded pillow ridge
        fold_l = mf.Manifold.sphere(1.0, circular_segments=20).scale([hw * 0.52, hl * 0.34, hh * 0.48]).translate([0.0, -hl * 0.38, hh * 0.36])
        fold_r = mf.Manifold.sphere(1.0, circular_segments=20).scale([hw * 0.52, hl * 0.34, hh * 0.48]).translate([0.0, +hl * 0.38, hh * 0.36])
        parts.extend([fold_l, fold_r])
    return batch_union(parts)


def build_top_bows(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """Two soft puffy pastel ribbon bows sitting side-by-side atop the upper-front barrel crown."""
    bow_unit = _build_single_puffy_bow(cfg.bow_length_mm, cfg.bow_width_mm, cfg.bow_height_mm, puffy=cfg.bow_puffy_detail)

    def place_bow(x_pos: float, y_offset: float) -> mf.Manifold:
        rb = barrel_radius_at_x(x_pos, cfg)
        # Slope of barrel top along X
        rb_p = barrel_radius_at_x(x_pos + 3.0, cfg)
        rb_m = barrel_radius_at_x(x_pos - 3.0, cfg)
        pitch_deg = -math.degrees(math.atan2(rb_p - rb_m, 6.0))
        z_pos = cfg.head_z_mm + rb - 4.0 + cfg.bow_z_lift * 0.55
        # Slight symmetric spread so both bows read boldly in 3/4 AND ortho side profile!
        return bow_unit.rotate([0.0, pitch_deg, 0.0]).translate([x_pos, y_offset, z_pos])

    bow_left = place_bow(cfg.bow_x_left, 0.0)
    bow_right = place_bow(cfg.bow_x_right, 0.0)
    return bow_left, bow_right


def build_neck_collar(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Two-tier flared scalloped neck collar joining barrel underside (`Z ~ 804 mm`) to shaft (`Z ~ 710 mm`):
      - `neck_upper_pink`: concave waist pink collar flaring cleanly into the barrel belly
      - `neck_lower_mint`: chunky scalloped mint cuff ring wrapping the shaft entry
    """
    z_top, z_mid, z_bot = cfg.neck_z_top, cfg.neck_z_mid, cfg.neck_z_bot
    # Upper pink collar (smooth concave hourglass flare into barrel!)
    n_u = 16
    u_pts = []
    for i in range(n_u):
        t = i / (n_u - 1)
        z = z_mid + (z_top - z_mid) * t
        # Slightly pinched waist rising to flared rim into barrel
        r = cfg.neck_r_waist + (cfg.neck_r_top - cfg.neck_r_waist) * (t ** 1.35) + 3.0 * math.sin(math.pi * t)
        u_pts.append((z, r))
    neck_upper_pink = revolve_profile_z(u_pts, segs=cfg.radial_segs)

    # Lower mint scalloped cuff (`z_bot .. z_mid + 4 mm`)
    if cfg.smooth_wave_collars_r04:
        # Smooth continuous anime scalloped lower mint cuff (clean flared sleeve + gentle sinusoidal wave rim, zero busy ribs!)
        segs = max(cfg.radial_segs, 84)
        angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        ca, sa = np.cos(angles), np.sin(angles)
        wave = 0.5 * (1.0 + np.cos(8.0 * angles))
        l_rings = []
        l_prof = [
            (z_bot, cfg.shaft_r + 3.0, 0.0),
            (z_bot + 3.5, cfg.neck_r_bot - 1.0, 0.4),
            (z_bot + 16.0, cfg.neck_r_bot + 1.5, 1.0),
            (z_mid - 4.0, cfg.neck_r_waist + 2.0, 0.8),
            (z_mid + 2.0, cfg.neck_r_waist + 0.5, 0.0),
        ]
        for zp, rp, wf in l_prof:
            rr = rp + 1.8 * wf * wave
            zz = zp + 2.2 * wf * wave
            l_rings.append(np.stack([rr * ca, rr * sa, zz], axis=1))
        neck_lower_mint = loft_rings_manifold(
            l_rings,
            cap_start=True,
            cap_end=True,
            start_center=np.array([0.0, 0.0, z_bot]),
            end_center=np.array([0.0, 0.0, z_mid + 2.0]),
        )
    else:
        l_pts = [
            (z_bot, cfg.shaft_r + 3.5),
            (z_bot + 4.5, cfg.neck_r_bot - 1.5),
            (z_bot + 16.0, cfg.neck_r_bot + 1.0),
            (z_mid - 4.0, cfg.neck_r_waist + 2.5),
            (z_mid + 3.0, cfg.neck_r_waist + 1.0),
        ]
        mint_base = revolve_profile_z(l_pts, segs=cfg.radial_segs)

        # Rounded scallop beads around upper rim of mint cuff
        lobes = []
        n_sc = cfg.neck_scallop_count
        lobe_r = (2.0 * math.pi * cfg.neck_r_bot / n_sc) * 0.44
        lobe_u = mf.Manifold.sphere(1.0, circular_segments=20).scale([cfg.neck_scallop_amp + 5.0, lobe_r, 8.5])
        z_lobe = z_mid - 10.0
        for k in range(n_sc):
            ang = 2.0 * math.pi * k / n_sc
            r_p = cfg.neck_r_bot - 3.0
            lb = lobe_u.rotate([0.0, 0.0, math.degrees(ang)]).translate([r_p * math.cos(ang), r_p * math.sin(ang), z_lobe])
            lobes.append(lb)

        neck_lower_mint = batch_union([mint_base] + lobes)
    if cfg.crisp_collar_undercuts:
        # Sharp horizontal architectural step groove cleanly separating upper pink waist from lower mint cuff!
        sep_groove = revolve_profile_z([(z_mid - 2.0, cfg.neck_r_waist + 12.0), (z_mid + 1.8, cfg.neck_r_waist + 12.0)], segs=cfg.radial_segs)
        sep_core = revolve_profile_z([(z_mid - 4.0, cfg.neck_r_waist - 3.5), (z_mid + 4.0, cfg.neck_r_waist - 3.5)], segs=cfg.radial_segs)
        neck_upper_pink = neck_upper_pink - (sep_groove - sep_core)
        neck_lower_mint = neck_lower_mint - (sep_groove - sep_core)
    return neck_upper_pink, neck_lower_mint


def build_shaft_with_chevrons_and_staff(cfg: HammerConfig) -> mf.Manifold:
    """Matte-black stout cylindrical shaft (`Z = shaft_z_bot .. shaft_z_top`) with triple `>>>` chevrons & `STAFF♡`."""
    shaft = revolve_profile_z(
        [
            (cfg.shaft_z_bot, cfg.shaft_r),
            (cfg.shaft_z_top, cfg.shaft_r),
        ],
        segs=56,
    )

    # 1. Triple V-Chevrons (`v v v` pointing downward on both -Y and +Y faces at upper shaft)
    chev_parts = []
    # Build single crisp V-chevron in XZ plane
    cw = 13.0 if cfg.crisp_collar_undercuts else 11.5
    ch = 8.5 if cfg.crisp_collar_undercuts else 7.5
    cth = 3.2 if cfg.crisp_collar_undercuts else 2.6
    chev_poly = Polygon([
        (-cw, ch), (-cw + cth * 1.15, ch), (0.0, -ch + cth * 1.45),
        (cw - cth * 1.15, ch), (cw, ch), (0.0, -ch),
    ]).buffer(0.0)
    chev_solid = build_beveled_2d_extrusion(chev_poly, depth_mm=cfg.shaft_r * 2.0 + cfg.chevron_relief_mm * 2.0, bevel_mm=0.0)
    # Orient so extrusion spans -Y .. +Y, then intersect with oversized shaft cylinder so chevrons wrap cleanly!
    chev_solid = chev_solid.rotate([90.0, 0.0, 0.0]).translate([0.0, cfg.shaft_r + cfg.chevron_relief_mm, 0.0])
    wrap_cyl = mf.Manifold.cylinder(120.0, cfg.shaft_r + cfg.chevron_relief_mm, cfg.shaft_r + cfg.chevron_relief_mm, circular_segments=56, center=True)
    for idx in range(3):
        zc = cfg.chevron_z_top - idx * cfg.chevron_spacing_mm
        c_wrapped = (chev_solid.translate([0.0, 0.0, zc])) ^ (wrap_cyl.translate([0.0, 0.0, zc]))
        chev_parts.append(c_wrapped)

    # 2. Subtle vertical `STAFF♡` embossing on lower black shaft (`Z ~ 212 mm`, front -Y face)
    if cfg.staff_text_relief_mm > 0.2:
        from shapely.affinity import rotate
        staff_2d = text_to_shapely_polygons("STAFF", FONT_BAHNSCHRIFT, target_height_mm=11.5)
        # Add cute crisp heart beside/below STAFF
        t_h = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        hx = 0.38 * (16.0 * np.sin(t_h) ** 3)
        hy = 0.38 * (13.0 * np.cos(t_h) - 5.0 * np.cos(2 * t_h) - 2.0 * np.cos(3 * t_h) - np.cos(4 * t_h))
        heart = Polygon(np.stack([hx + 34.0, hy], axis=1)).buffer(0.0)
        full_txt = rotate(unary_union([staff_2d, heart]), 90.0, origin=(0.0, 0.0))
        txt_3d = build_beveled_2d_extrusion(full_txt, depth_mm=cfg.shaft_r + cfg.staff_text_relief_mm + 2.0, bevel_mm=0.35, bevel_layers=2)
        # Place on -Y front face of shaft, clipped by outer cylinder (`shaft_r + relief`)
        txt_3d = txt_3d.rotate([90.0, 0.0, 0.0]).translate([0.0, 1.0, cfg.staff_text_z_center])
        wrap_txt = mf.Manifold.cylinder(120.0, cfg.shaft_r + cfg.staff_text_relief_mm, cfg.shaft_r + cfg.staff_text_relief_mm, circular_segments=56, center=True).translate([0.0, 0.0, cfg.staff_text_z_center])
        chev_parts.append(txt_3d ^ wrap_txt)

    return batch_union([shaft] + chev_parts)


def build_grip_guard_and_device(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Returns `(guard_rings_mint, guard_caps_pink, mini_device_yellow)` centered around `device_z_center`:
      - Upper & lower mint/pink ringed guard collars
      - Chunky rounded-square Tamagotchi-style mini-device box with recessed screen & cute center badge!
    """
    # Upper mint ring collar + small decorative crown bow bump above device
    zu = cfg.guard_z_upper
    zl = cfg.guard_z_lower
    ring_u = revolve_profile_z(
        [(zu - 6.0, cfg.shaft_r + 2.5), (zu - 3.5, cfg.guard_ring_r), (zu + 3.5, cfg.guard_ring_r), (zu + 6.0, cfg.shaft_r + 2.5)],
        segs=56,
    )
    ring_l = revolve_profile_z(
        [(zl - 5.5, cfg.shaft_r + 2.5), (zl - 2.5, cfg.guard_ring_r - 1.0), (zl + 2.5, cfg.guard_ring_r - 1.0), (zl + 5.5, cfg.shaft_r + 2.5)],
        segs=56,
    )
    # Pink trim flanges hugging top & bottom of yellow box
    zc = cfg.device_z_center
    hh = 0.5 * cfg.device_h_z
    cap_top = revolve_profile_z(
        [(zc + hh - 6.0, 22.5), (zc + hh + 2.5, 22.0), (zc + hh + 5.5, 18.0)], segs=56
    )
    cap_bot = revolve_profile_z(
        [(zc - hh - 5.5, 18.0), (zc - hh - 2.5, 22.0), (zc - hh + 6.0, 22.5)], segs=56
    )
    guard_caps_pink = batch_union([cap_top, cap_bot])

    # Chunky rounded-square yellow mini-device prism (`device_w_x × device_w_y × device_h_z`)
    hx = 0.5 * cfg.device_w_x - cfg.device_corner_r
    hy = 0.5 * cfg.device_w_y - cfg.device_corner_r
    rect = Polygon([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]).buffer(cfg.device_corner_r, resolution=10)
    box_body = build_beveled_2d_extrusion(rect, depth_mm=cfg.device_h_z, bevel_mm=4.5, bevel_layers=4).translate([0.0, 0.0, zc - hh])
    # Also round bottom cap cleanly by mirroring/beveling symmetrically
    box_top = build_beveled_2d_extrusion(rect, depth_mm=hh + 1.0, bevel_mm=4.5, bevel_layers=4).translate([0.0, 0.0, zc - 1.0])
    box_bot = build_beveled_2d_extrusion(rect, depth_mm=hh + 1.0, bevel_mm=4.5, bevel_layers=4).mirror([0.0, 0.0, 1.0]).translate([0.0, 0.0, zc + 1.0])
    mini_device = batch_union([box_top, box_bot])

    if cfg.device_screen_detail:
        # Recessed circular/rounded screen bezel + cute raised center cat/bow emblem on both -Y and +Y faces!
        scr_r = 14.5
        scr_cut = mf.Manifold.cylinder(cfg.device_w_y + 10.0, scr_r, scr_r, circular_segments=36, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, zc])
        # Cut only 3.2 mm deep on front & back faces (leave solid core inside!)
        core_keep = mf.Manifold.cube([cfg.device_w_x + 4.0, cfg.device_w_y - 6.4, cfg.device_h_z + 4.0], center=True).translate([0.0, 0.0, zc])
        scr_pocket = scr_cut - core_keep
        # Raised outer screen frame ring + tiny cute center heart/cat silhouette inside screen
        bezel_o = mf.Manifold.cylinder(cfg.device_w_y + 2.4, scr_r + 3.2, scr_r + 3.2, circular_segments=36, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, zc])
        bezel_i = mf.Manifold.cylinder(cfg.device_w_y + 6.0, scr_r, scr_r, circular_segments=36, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, zc])
        bezel = bezel_o - bezel_i

        # Cute miniature rounded cat icon inside the screen
        cat_icon = mf.Manifold.sphere(8.5, circular_segments=24).scale([1.0, 0.35, 0.85])
        ear_l = mf.Manifold.cylinder(8.0, 3.8, 1.0, circular_segments=16).rotate([0.0, -18.0, 0.0]).translate([-5.0, 0.0, 5.5])
        ear_r = mf.Manifold.cylinder(8.0, 3.8, 1.0, circular_segments=16).rotate([0.0, 18.0, 0.0]).translate([5.0, 0.0, 5.5])
        icon = batch_union([cat_icon, ear_l, ear_r])
        icon_front = icon.translate([0.0, -(0.5 * cfg.device_w_y - 2.6), zc])
        icon_back = icon.translate([0.0, +(0.5 * cfg.device_w_y - 2.6), zc])

        mini_device = batch_union([(mini_device - scr_pocket), bezel, icon_front, icon_back])

    if cfg.device_top_bow:
        # Cute little collar bow perched atop the mini-device directly below upper mint ring!
        mini_bow = _build_single_puffy_bow(30.0, 14.0, 11.0, puffy=True)
        mini_bow = mini_bow.rotate([0.0, 0.0, 90.0]).translate([0.0, 0.0, zc + hh + 6.5])
        guard_caps_pink = batch_union([guard_caps_pink, mini_bow])

    return batch_union([ring_u, ring_l]), guard_caps_pink, mini_device


def build_pommel_pink(cfg: HammerConfig) -> mf.Manifold:
    """
    Chunky horizontal twin-disc pink roller pommel (`Z = 100 .. 150 mm`, axle along `Y`)
    with recessed concentric circular wheel faces + sturdy bottom hanging eyelet loop!
    """
    zc = cfg.pommel_z_center
    hy = cfg.pommel_half_y
    ro = cfg.pommel_disc_r

    # Central horizontal axle hub (along Y!) + twin slightly proud rounded wheel discs at ±Y!
    axle = mf.Manifold.cylinder(2.0 * (hy - 4.0), ro * 0.78, ro * 0.78, circular_segments=48, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, zc])

    # Rounded pink wheel disc profile along Y
    dt = cfg.pommel_disc_thick
    disc_pts = [
        (0.0, ro - 4.0),
        (2.5, ro),
        (dt - 2.5, ro),
        (dt, ro - 3.5),
    ]
    disc_unit = revolve_profile_z(disc_pts, segs=48).rotate([90.0, 0.0, 0.0])  # spans y = -dt .. 0
    # Wait: rotate([90,0,0]) maps +Z -> -Y! So z=0..dt maps to y=0..-dt.
    disc_front = disc_unit.translate([0.0, -(hy - dt), zc])
    disc_back = disc_front.mirror([0.0, 1.0, 0.0])

    # Recessed concentric wheel ring on outer ±Y faces!
    recess_cut = mf.Manifold.cylinder(cfg.pommel_rim_recess + 3.0, ro - 6.5, ro - 8.0, circular_segments=40, center=True).rotate([90.0, 0.0, 0.0])
    cut_front = recess_cut.translate([0.0, -hy + 0.5 * cfg.pommel_rim_recess, zc])
    cut_back = recess_cut.translate([0.0, +hy - 0.5 * cfg.pommel_rim_recess, zc])

    # Central raised button dot inside wheel recess
    dot = mf.Manifold.sphere(6.2, circular_segments=24).scale([1.0, 0.55, 1.0])
    dot_front = dot.translate([0.0, -(hy - cfg.pommel_rim_recess), zc])
    dot_back = dot.translate([0.0, +(hy - cfg.pommel_rim_recess), zc])

    # Vertical transition collar blending shaft smoothly into horizontal roller hub
    neck = revolve_profile_z([(zc, cfg.shaft_r + 2.5), (zc + 26.0, cfg.shaft_r + 1.5)], segs=48)

    # Bottom sturdy hanging eyelet ring (in XZ plane so hole faces ±Y cleanly!)
    eye_o = mf.Manifold.cylinder(cfg.eyelet_thick, cfg.eyelet_r_outer, cfg.eyelet_r_outer, circular_segments=32, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, cfg.eyelet_z_center])
    eye_i = mf.Manifold.cylinder(cfg.eyelet_thick + 6.0, cfg.eyelet_r_inner, cfg.eyelet_r_inner, circular_segments=32, center=True).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, cfg.eyelet_z_center])
    eye_stem = mf.Manifold.cylinder(18.0, 6.5, 9.0, circular_segments=24).translate([0.0, 0.0, cfg.eyelet_z_center + 4.0])
    eyelet = (eye_o + eye_stem) - eye_i

    pommel = batch_union([axle, disc_front, disc_back, neck, eyelet])
    pommel = batch_diff(pommel, [cut_front, cut_back])
    pommel = batch_union([pommel, dot_front, dot_back])
    return pommel


def build_bubblegum_charm(cfg: HammerConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Adorable canon smooth cat-eared **Bubblegum** mascot charm hanging cleanly at `Z = 0 .. 88 mm`:
      - `charm_head_pink`: smooth chubby cat head + two rounded cat ears + cute eyes/mouth + top bail loop
      - `charm_skirt_mint`: flared smooth pleated bell-skirt body (`Z = 0 .. 39 mm`)
    """
    # 1. Mint flared pleated bell skirt (`Z = charm_z_bot .. charm_skirt_h`)
    n_z = 16
    segs = 48
    angles = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca, sa = np.cos(angles), np.sin(angles)
    rings = []
    for i in range(n_z):
        t = i / (n_z - 1)
        z = cfg.charm_z_bot + cfg.charm_skirt_h * t
        # Soft bottom hem round-in -> flared pleated bell tapering into neck
        if t < 0.12:
            hem = math.sin(0.5 * math.pi * (t / 0.12))
            r_base = cfg.charm_skirt_r_bot * (0.72 + 0.28 * hem)
        else:
            u = (t - 0.12) / 0.88
            r_base = cfg.charm_skirt_r_bot + (cfg.charm_skirt_r_top - cfg.charm_skirt_r_bot) * (u ** 0.92)
        pleat = cfg.charm_pleat_amp * (1.0 - 0.7 * t) * np.cos(cfg.charm_skirt_pleats * angles)
        rr = np.maximum(2.0, r_base + pleat)
        rings.append(np.stack([rr * ca, rr * sa, np.full(segs, z)], axis=1))
    charm_skirt_mint = loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.0, 0.0, cfg.charm_z_bot]),
        end_center=np.array([0.0, 0.0, cfg.charm_z_bot + cfg.charm_skirt_h]),
    )

    # 2. Smooth chubby pastel-pink cat-eared head (`Z ~ 35 .. 79 mm`)
    zh = cfg.charm_head_z_center
    head = mf.Manifold.sphere(1.0, circular_segments=40).scale([cfg.charm_head_rx, cfg.charm_head_ry, cfg.charm_head_rz]).translate([0.0, 0.0, zh])

    # Two cute rounded triangular cat ears (`±X` at top of head, smoothly merged!)
    ear_h = max(14.0, cfg.charm_ear_tip_z - (zh + cfg.charm_head_rz * 0.45))
    ear_pts = []
    for i in range(14):
        t = i / 13.0
        zz = ear_h * t
        if t < 0.80:
            u = t / 0.80
            rr = 3.2 + (8.6 - 3.2) * ((1.0 - u) ** 1.15)
        else:
            u = (t - 0.80) / 0.20
            rr = 3.2 * math.sqrt(max(0.05, 1.0 - u * u))
        ear_pts.append((zz, rr))
    ear_u = revolve_profile_z(ear_pts, segs=28).scale([1.0, 0.72, 1.0])
    ear_l = ear_u.rotate([0.0, -22.0, 0.0]).translate([-10.5, 0.0, zh + cfg.charm_head_rz * 0.42])
    ear_r = ear_u.rotate([0.0, +22.0, 0.0]).translate([+10.5, 0.0, zh + cfg.charm_head_rz * 0.42])

    # Top connector bail ring linking cleanly up into pommel eyelet (`Z = 70 .. 90 mm`)
    bail_o = mf.Manifold.cylinder(6.5, 8.5, 8.5, circular_segments=28, center=True).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 77.0])
    bail_i = mf.Manifold.cylinder(12.0, 3.8, 3.8, circular_segments=24, center=True).rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 77.0])
    bail_stem = mf.Manifold.cylinder(14.0, 4.8, 4.8, circular_segments=20).translate([0.0, 0.0, 65.0])
    bail = (bail_o + bail_stem) - bail_i

    head_parts = [head, ear_l, ear_r, bail]

    if cfg.charm_face_detail:
        # Subtle adorable oval eyes, cat smile & blush puffs on BOTH front (-Y) and back (+Y)
        eye_s = 1.35 if cfg.crisp_collar_undercuts else 1.0
        eye = mf.Manifold.sphere(2.4 * eye_s, circular_segments=18).scale([0.9, 0.72, 1.40])
        cheek = mf.Manifold.sphere(2.8 * eye_s, circular_segments=18).scale([1.35, 0.55, 0.75])
        nose = mf.Manifold.sphere(1.8 * eye_s, circular_segments=14).scale([1.1, 0.65, 0.75])
        for sy in (-1.0, 1.0):
            yf = sy * (cfg.charm_head_ry - 0.5)
            head_parts.append(eye.translate([-7.2, yf, zh + 1.8]))
            head_parts.append(eye.translate([+7.2, yf, zh + 1.8]))
            head_parts.append(cheek.translate([-11.6, yf * 0.88, zh - 2.6]))
            head_parts.append(cheek.translate([+11.6, yf * 0.88, zh - 2.6]))
            if cfg.crisp_collar_undercuts:
                head_parts.append(nose.translate([0.0, yf * 1.02, zh - 1.5]))
        if cfg.crisp_collar_undercuts:
            # Crisp neck collar ring cleanly separating pink cat head from pleated mint skirt!
            neck_belt = revolve_profile_z(
                [(cfg.charm_skirt_h - 3.0, cfg.charm_skirt_r_top + 2.8), (cfg.charm_skirt_h + 2.0, cfg.charm_skirt_r_top + 2.8)],
                segs=36,
            )
            head_parts.append(neck_belt)

    charm_head_pink = batch_union(head_parts)
    return charm_head_pink, charm_skirt_mint


# ==============================================================================
# MASTER ASSEMBLED MANIFOLD (FOR AUTOLAB CV DIFFS, QA & DUAL-TIER BLIND JUDGING)
# ==============================================================================

def build_master_assembled(cfg: HammerConfig) -> mf.Manifold:
    """
    Build a single watertight (`0/0/0/1`) unified AutoLab master `manifold3d.Manifold`
    combining every component of Sunna's Mischief Meteor Hammer in exact world coordinates.
    """
    mint_cap = build_striking_cap_mint(cfg, include_horns=True)
    pink_funnel, black_core = build_striking_funnel_pink(cfg)
    black_collar = build_black_scalloped_collar(cfg)
    barrel = build_barrel_body(cfg)
    rear_cap = build_rear_pink_cap(cfg)
    wing_f, wing_b, puff_f, puff_b = build_puff_wing_pads(cfg)
    bow_l, bow_r = build_top_bows(cfg)
    neck_pink, neck_mint = build_neck_collar(cfg)
    shaft = build_shaft_with_chevrons_and_staff(cfg)
    guard_mint, guard_pink, device_yellow = build_grip_guard_and_device(cfg)
    pommel = build_pommel_pink(cfg)
    charm_head, charm_skirt = build_bubblegum_charm(cfg)

    if cfg.charm_open_eyelet:
        # Keep the pommel eyelet ring cleanly open! Join eyelet bottom lip to bail top lip via thin kiss ring.
        charm_link = mf.Manifold.cylinder(4.5, 4.2, 4.2, circular_segments=20).translate([0.0, 0.0, 81.5])
    else:
        # Small hidden weld link between pommel eyelet and charm bail so assembled master is strictly 1 island!
        charm_link = mf.Manifold.cylinder(12.0, 2.8, 2.8, circular_segments=16).translate([0.0, 0.0, 79.0])

    all_parts = [
        mint_cap,
        pink_funnel,
        black_core,
        black_collar,
        barrel,
        rear_cap,
        wing_f,
        wing_b,
        puff_f,
        puff_b,
        bow_l,
        bow_r,
        neck_pink,
        neck_mint,
        shaft,
        guard_mint,
        guard_pink,
        device_yellow,
        pommel,
        charm_link,
        charm_head,
        charm_skirt,
    ]
    return batch_union(all_parts)
