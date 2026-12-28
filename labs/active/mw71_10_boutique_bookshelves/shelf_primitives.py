#!/usr/bin/env python3
"""
Reusable Zero-Support Sculptural CAD Primitives for MW_71 10 Boutique Bookshelves (R2 Upgraded)
===============================================================================================
Coordinate convention (PRINT-BED SPACE — ready for flat-on-back `Z = 0` FDM printing!):
  - X : Left (-X) to Right (+X), centered at X = 0
  - Y : Bottom (Y = 0, desk standing base) to Top (+Y, crown/arch apex)
  - Z : Back (Z = 0.000 mm, flat PEI bed contact) to Front (+Z, front facade)
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import manifold3d as m3d
import numpy as np
from shapely.affinity import translate as _sh_translate
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union


# ---------------------------------------------------------------------------
# Low-level Manifold3D + Shapely 2D -> 3D helpers
# ---------------------------------------------------------------------------
def _signed_area(pts: Sequence[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _ring_coords_ccw(coords: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    pts = [(float(x), float(y)) for x, y in coords]
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def translate_poly(poly: Polygon, dx: float, dy: float) -> Polygon:
    return _sh_translate(poly, xoff=dx, yoff=dy)


def shapely_to_cross_section(geom) -> m3d.CrossSection:
    if geom is None or geom.is_empty:
        return m3d.CrossSection([])
    geom = geom.buffer(0)
    if geom.is_empty:
        return m3d.CrossSection([])
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    loops: list[list[tuple[float, float]]] = []
    for poly in polys:
        if not isinstance(poly, Polygon) or poly.area < 1e-6:
            continue
        ext = _ring_coords_ccw(poly.exterior.coords)
        if len(ext) >= 3:
            if _signed_area(ext) < 0:
                ext = list(reversed(ext))
            loops.append(ext)
        for hole in poly.interiors:
            h = _ring_coords_ccw(hole.coords)
            if len(h) >= 3:
                if _signed_area(h) > 0:
                    h = list(reversed(h))
                loops.append(h)
    if not loops:
        return m3d.CrossSection([])
    return m3d.CrossSection(loops)


def extrude_geom(geom, height: float, z0: float = 0.0) -> m3d.Manifold:
    cs = shapely_to_cross_section(geom)
    if cs.is_empty() or height <= 1e-5:
        return m3d.Manifold()
    m = m3d.Manifold.extrude(cs, float(height))
    if abs(z0) > 1e-6:
        m = m.translate([0.0, 0.0, float(z0)])
    return m


def extrude_beveled_z(
    geom,
    z0: float,
    z1: float,
    bevel_top: float = 0.0,
    bevel_bot: float = 0.0,
    steps: int = 3,
    top_inset_scale: float = 1.0,
) -> m3d.Manifold:
    """Extrude a 2D Shapely shape along Z with crisp self-supporting chamfers/bevels."""
    h = z1 - z0
    if geom is None or geom.is_empty or h <= 1e-4:
        return m3d.Manifold()
    bt = min(bevel_top, h * 0.48)
    bb = min(bevel_bot, h * 0.45)
    parts: list[m3d.Manifold] = []

    z_core0 = z0 + bb
    z_core1 = z1 - bt
    if z_core1 > z_core0 + 1e-4:
        parts.append(extrude_geom(geom, z_core1 - z_core0, z_core0))

    if bb > 1e-4:
        for i in range(steps):
            t0 = i / steps
            t1 = (i + 1) / steps
            zb0 = z0 + t0 * bb
            zb1 = z0 + t1 * bb
            inset = -bb * (1.0 - t1)
            g_s = geom.buffer(inset, join_style=2)
            if not g_s.is_empty:
                parts.append(extrude_geom(g_s, (zb1 - zb0) + 0.04, zb0 - 0.02))

    if bt > 1e-4:
        for i in range(steps):
            t0 = i / steps
            t1 = (i + 1) / steps
            zt0 = z1 - bt + t0 * bt
            zt1 = z1 - bt + t1 * bt
            inset = -bt * top_inset_scale * t1
            g_s = geom.buffer(inset, join_style=2)
            if not g_s.is_empty:
                parts.append(extrude_geom(g_s, (zt1 - zt0) + 0.04, zt0 - 0.02))

    return batch_union(parts)


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> m3d.Manifold:
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if dx <= 1e-5 or dy <= 1e-5 or dz <= 1e-5:
        return m3d.Manifold()
    return m3d.Manifold.cube([dx, dy, dz]).translate([x0, y0, z0])


def batch_union(parts: Iterable[m3d.Manifold]) -> m3d.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return m3d.Manifold()
    return m3d.Manifold.batch_boolean(valid, m3d.OpType.Add)


def loft_2d_layers_z(layers: Sequence[tuple[float, Polygon]]) -> m3d.Manifold:
    """Build crisp stepped/beveled 3D molding transitions across Z slices using hull pairs."""
    if len(layers) < 2:
        return m3d.Manifold()
    parts: list[m3d.Manifold] = []
    eps = 0.04
    for i in range(len(layers) - 1):
        z0, g0 = layers[i]
        z1, g1 = layers[i + 1]
        if g0.is_empty or g1.is_empty or z1 <= z0 + 1e-5:
            continue
        m0 = extrude_geom(g0, eps, z0)
        m1 = extrude_geom(g1, eps, z1 - eps)
        parts.append(m3d.Manifold.hull(m0 + m1))
    return batch_union(parts)


# ---------------------------------------------------------------------------
# Architectural Shelf & Molding Primitives (100% ZERO-SUPPORT ON Z=0!)
# ---------------------------------------------------------------------------
def shelf_with_hair_lip(
    x0: float,
    x1: float,
    y_bot: float,
    thick: float,
    z_back: float,
    z_front: float,
    lip_h: float = 1.6,
    lip_thick: float = 1.6,
    lip_inset_x: float = 0.0,
    front_chamfer: float = 0.45,
) -> m3d.Manifold:
    """
    Horizontal shelf plate from `y_bot` to `y_bot + thick`, `z_back` to `z_front`,
    with a crisp 45-deg self-supporting front retaining hair-lip AND subtle bottom front chamfer!
    """
    y_top = y_bot + thick
    parts = [box(x0, x1, y_bot, y_top, z_back, z_front - front_chamfer)]
    # Crisp front bullnose/chamfer strip along shelf fascia
    if front_chamfer > 0.05:
        fc_prof = [
            (y_bot + front_chamfer, z_front),
            (y_top, z_front),
            (y_top, z_front - front_chamfer - 0.1),
            (y_bot, z_front - front_chamfer - 0.1),
        ]
        if _signed_area(fc_prof) < 0:
            fc_prof = list(reversed(fc_prof))
        m_fc = m3d.Manifold.extrude(m3d.CrossSection([fc_prof]), x1 - x0)
        mat_fc = np.array([[0.0, 0.0, 1.0, x0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)
        parts.append(m_fc.transform(mat_fc))

    lx0 = x0 + lip_inset_x
    lx1 = x1 - lip_inset_x
    if lip_h > 0.1 and lx1 > lx0 + 1.0:
        z_ramp_start = max(z_back + 0.5, z_front - lip_thick - lip_h)
        z_crest0 = max(z_ramp_start + 0.2, z_front - lip_thick)
        prof_yz = [
            (y_top - 0.35, z_ramp_start),
            (y_top - 0.35, z_front),
            (y_top + lip_h - 0.30, z_front),
            (y_top + lip_h, z_front - 0.30),
            (y_top + lip_h, z_crest0),
            (y_top, z_ramp_start),
        ]
        if _signed_area(prof_yz) < 0:
            prof_yz = list(reversed(prof_yz))
        m = m3d.Manifold.extrude(m3d.CrossSection([prof_yz]), lx1 - lx0)
        mat = np.array([[0.0, 0.0, 1.0, lx0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)
        parts.append(m.transform(mat))
    return batch_union(parts)


def classical_entablature_cornice(
    half_w_body: float,
    y_architrave_bot: float,
    y_top_body: float,
    z_front_body: float,
    flare_x: float = 5.0,
    flare_y_top: float = 3.8,
    flare_z: float = 4.2,
    z0: float = 0.0,
    frieze_h: float = 6.0,
) -> m3d.Manifold:
    """
    TRUE 4-Tier Classical Georgian Entablature wrapping front + both sides seamlessly
    at strictly <= 41 degrees from Z=0 (100% ZERO SUPPORTS!):
      Tier 1: Lower architrave bead fillet (+1.2 mm proud)
      Tier 2: Clean recessed flat frieze band
      Tier 3: Projecting bed molding / cove (+2.6 mm proud)
      Tier 4: Bold projecting flat corona cap (+flare_x / +flare_z proud) with top chamfer!
    """
    def _rect(hw, ya, yb):
        return Polygon([(-hw, ya), (hw, ya), (hw, yb), (-hw, yb)])

    parts: list[m3d.Manifold] = []
    # Main solid frieze backing from z0 -> z_front_body
    parts.append(box(-half_w_body, half_w_body, y_architrave_bot, y_top_body, z0, z_front_body))

    # Tier 1: Lower architrave fillet wrapping front + sides (tapers <= 40 deg from z_front_body - 3.5)
    y_a1 = y_architrave_bot + 2.2
    parts.append(
        loft_2d_layers_z([
            (max(z0, z_front_body - 3.5), _rect(half_w_body, y_architrave_bot, y_a1)),
            (z_front_body + 1.3, _rect(half_w_body + 1.4, y_architrave_bot - 0.2, y_a1)),
            (z_front_body + 1.7, _rect(half_w_body + 1.0, y_architrave_bot + 0.2, y_a1 - 0.3)),
        ])
    )

    # Tier 3 + Tier 4: Upper bed molding -> cove -> bold flat corona cap above the frieze!
    y_bed_bot = min(y_top_body - 4.2, y_a1 + frieze_h)
    y_cap_bot = y_bed_bot + 2.4
    z_start = max(z0 + 4.0, z_front_body - 12.0)
    z_mid1 = max(z_start + 3.5, z_front_body - 5.0)
    z_mid2 = z_front_body + flare_z * 0.48
    z_tip = z_front_body + flare_z

    # Ensure strictly <= 41 deg expansion slope everywhere (dXY / dZ <= 0.80)
    fx1 = min(flare_x * 0.32, (z_mid1 - z_start) * 0.72)
    fx2 = min(flare_x * 0.62, fx1 + (z_mid2 - z_mid1) * 0.72)
    fx3 = min(flare_x, fx2 + (z_tip - z_mid2) * 0.72)

    fy1 = min(flare_y_top * 0.30, (z_mid1 - z_start) * 0.72)
    fy2 = min(flare_y_top * 0.65, fy1 + (z_mid2 - z_mid1) * 0.72)
    fy3 = min(flare_y_top, fy2 + (z_tip - z_mid2) * 0.72)

    # Bed molding tier
    parts.append(
        loft_2d_layers_z([
            (z_start, _rect(half_w_body, y_bed_bot, y_top_body)),
            (z_mid1, _rect(half_w_body + fx1, y_bed_bot, y_top_body + fy1)),
            (z_mid2, _rect(half_w_body + fx2, y_bed_bot - 0.4, y_top_body + fy2)),
        ])
    )
    # Bold flat corona cap tier (proud step above bed molding -> razor-sharp architectural shadow line!)
    parts.append(
        loft_2d_layers_z([
            (z_mid1, _rect(half_w_body + fx1, y_cap_bot, y_top_body + fy1)),
            (z_mid2, _rect(half_w_body + fx2, y_cap_bot, y_top_body + fy2)),
            (z_tip - 0.7, _rect(half_w_body + fx3, y_cap_bot - 0.2, y_top_body + fy3)),
            (z_tip, _rect(half_w_body + fx3 - 0.6, y_cap_bot + 0.4, y_top_body + fy3 - 0.6)),
        ])
    )
    return batch_union(parts)


def stepped_georgian_plinth(
    half_w_body: float,
    y_bot: float,
    y_top: float,
    z_front_body: float,
    flare_x: float = 4.6,
    flare_z: float = 3.8,
    z0: float = 0.0,
) -> m3d.Manifold:
    """
    TRUE 3-Tier Heavy Stepped Classical Plinth Base resting dead-flat at `y = y_bot` (desk plane)
    and flaring cleanly at <= 40 degrees from Z=0 (100% ZERO SUPPORTS!).
    """
    def _rect(hw, ya, yb):
        return Polygon([(-hw, ya), (hw, ya), (hw, yb), (-hw, yb)])

    h = y_top - y_bot
    y_tier1 = y_bot + h * 0.54
    y_tier2 = y_bot + h * 0.80

    z_m1 = max(z0 + 4.0, z_front_body - 8.0)
    z_m2 = z_front_body + flare_z * 0.48
    z_tip = z_front_body + flare_z

    fx1 = min(flare_x * 0.42, (z_m1 - z0) * 0.72)
    fx2 = min(flare_x * 0.72, fx1 + (z_m2 - z_m1) * 0.72)
    fx3 = min(flare_x, fx2 + (z_tip - z_m2) * 0.72)

    parts = [
        # Upper plinth rail
        loft_2d_layers_z([
            (z0, _rect(half_w_body + fx1 * 0.5, y_bot, y_top)),
            (z_m1, _rect(half_w_body + fx1, y_bot, y_top)),
            (z_m2, _rect(half_w_body + fx2 * 0.78, y_bot, y_top - 0.3)),
        ]),
        # Middle ogee/chamfer molding step
        loft_2d_layers_z([
            (z_m1, _rect(half_w_body + fx1, y_bot, y_tier2)),
            (z_m2, _rect(half_w_body + fx2, y_bot, y_tier2)),
            (z_tip - 1.2, _rect(half_w_body + fx2 + 0.4, y_bot, y_tier2 - 0.8)),
        ]),
        # Heavy bottom skirting plinth (widest step!)
        loft_2d_layers_z([
            (z0, _rect(half_w_body + fx1 * 0.7, y_bot, y_tier1)),
            (z_m1, _rect(half_w_body + fx1, y_bot, y_tier1)),
            (z_m2, _rect(half_w_body + fx2, y_bot, y_tier1)),
            (z_tip - 0.7, _rect(half_w_body + fx3, y_bot, y_tier1)),
            (z_tip, _rect(half_w_body + fx3 - 0.65, y_bot, y_tier1 - 0.65)),
        ]),
    ]
    return batch_union(parts)


def fluted_pilaster_column(
    x_center: float,
    width: float,
    y0: float,
    y1: float,
    z_front: float,
    relief: float = 2.4,
    n_flutes: int = 3,
    has_capital: bool = True,
    has_base: bool = True,
) -> m3d.Manifold:
    """Bold FDM-readable fluted pilaster (deep 1.5mm concave flutes + projecting stepped capitals & bases)."""
    hw = width * 0.5
    body = box(x_center - hw, x_center + hw, y0, y1, z_front - 1.0, z_front + relief)

    flute_y0 = y0 + (6.5 if has_base else 1.8)
    flute_y1 = y1 - (6.5 if has_capital else 1.8)
    cuts: list[m3d.Manifold] = []
    if n_flutes > 0 and flute_y1 > flute_y0 + 6.0:
        margin_x = width * 0.14
        avail = width - 2 * margin_x
        pitch = avail / max(1, n_flutes)
        r_f = min(pitch * 0.36, relief * 0.68)
        for i in range(n_flutes):
            fx = (x_center - hw + margin_x) + (i + 0.5) * pitch
            cyl = (
                m3d.Manifold.cylinder(flute_y1 - flute_y0, r_f, r_f, 24)
                .rotate([-90.0, 0.0, 0.0])
                .translate([fx, flute_y0, z_front + relief + r_f * 0.05])
            )
            s0 = m3d.Manifold.sphere(r_f, 18).translate([fx, flute_y0, z_front + relief + r_f * 0.05])
            s1 = m3d.Manifold.sphere(r_f, 18).translate([fx, flute_y1, z_front + relief + r_f * 0.05])
            cuts.append(batch_union([cyl, s0, s1]))

    if cuts:
        body = body - batch_union(cuts)

    extras = [body]
    if has_capital:
        # Bold 3-step projecting horizontal impost capital (+3.4mm proud, <= 41 deg!)
        c0 = Polygon([(x_center - hw - 0.5, y1 - 6.2), (x_center + hw + 0.5, y1 - 6.2),
                      (x_center + hw + 0.5, y1 + 0.6), (x_center - hw - 0.5, y1 + 0.6)])
        c1 = Polygon([(x_center - hw - 2.0, y1 - 4.4), (x_center + hw + 2.0, y1 - 4.4),
                      (x_center + hw + 2.0, y1 + 0.6), (x_center - hw - 2.0, y1 + 0.6)])
        c2 = Polygon([(x_center - hw - 3.2, y1 - 2.6), (x_center + hw + 3.2, y1 - 2.6),
                      (x_center + hw + 3.2, y1 + 0.6), (x_center - hw - 3.2, y1 + 0.6)])
        c3 = Polygon([(x_center - hw - 2.6, y1 - 2.0), (x_center + hw + 2.6, y1 - 2.0),
                      (x_center + hw + 2.6, y1 + 0.1), (x_center - hw - 2.6, y1 + 0.1)])
        extras.append(
            loft_2d_layers_z([
                (z_front - 3.5, c0),
                (z_front + relief + 0.6, c1),
                (z_front + relief + 2.2, c2),
                (z_front + relief + 2.8, c3),
            ])
        )
    if has_base:
        b0 = Polygon([(x_center - hw - 0.5, y0), (x_center + hw + 0.5, y0),
                      (x_center + hw + 0.5, y0 + 6.2), (x_center - hw - 0.5, y0 + 6.2)])
        b1 = Polygon([(x_center - hw - 2.0, y0), (x_center + hw + 2.0, y0),
                      (x_center + hw + 2.0, y0 + 4.4), (x_center - hw - 2.0, y0 + 4.4)])
        b2 = Polygon([(x_center - hw - 3.0, y0), (x_center + hw + 3.0, y0),
                      (x_center + hw + 3.0, y0 + 2.6), (x_center - hw - 3.0, y0 + 2.6)])
        b3 = Polygon([(x_center - hw - 2.4, y0 + 0.3), (x_center + hw + 2.4, y0 + 0.3),
                      (x_center + hw + 2.4, y0 + 2.1), (x_center - hw - 2.4, y0 + 2.1)])
        extras.append(
            loft_2d_layers_z([
                (z_front - 3.5, b0),
                (z_front + relief + 0.6, b1),
                (z_front + relief + 2.0, b2),
                (z_front + relief + 2.6, b3),
            ])
        )
    return batch_union(extras)


# ---------------------------------------------------------------------------
# True Volumetric Half-Relief Organic Tube Sweeper (FOR ENCHANTED TREE #09!)
# ---------------------------------------------------------------------------
def half_relief_organic_tube(
    pts_xy: Sequence[tuple[float, float]],
    radii_xy: Sequence[float],
    z_heights: Sequence[float],
    z_back: float = 0.0,
    n_arc: int = 18,
    bark_amp: float = 0.0,
    bark_freq: float = 5.0,
    bark_phase: float = 0.0,
) -> m3d.Manifold:
    """
    Sweeps a TRUE 3D VOLUMETRIC HALF-CYLINDER / HALF-ELLIPSE ORGANIC LIMB along a 2D curve:
      - Bottom face sits DEAD-FLAT at `z = z_back` (100% zero-support on Z=0!)
      - Front face arches smoothly as a rounded 3D tree trunk/bough/twig up to `z_back + z_heights[i]`
      - Optional continuous directional **bark flute displacement (`bark_amp`)** sculpted right along the tube!
      - Smooth hemispherical rounded end-caps!
    """
    n_s = len(pts_xy)
    assert n_s >= 2 and len(radii_xy) == n_s and len(z_heights) == n_s

    # Compute smooth tangents & normals along polyline
    pts = np.asarray(pts_xy, dtype=np.float64)
    tangs = np.zeros_like(pts)
    for i in range(n_s):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == n_s - 1:
            d = pts[-1] - pts[-2]
        else:
            d = pts[i + 1] - pts[i - 1]
        norm = max(float(np.linalg.norm(d)), 1e-8)
        tangs[i] = d / norm
    norms = np.column_stack([-tangs[:, 1], tangs[:, 0]])  # perpendicular in XY

    # Arc-length parameter s for smooth bark ripples along length
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s_arr = np.concatenate([[0.0], np.cumsum(seg_lens)])

    # Build rings of (n_arc + 1) points:
    # k = 0 -> right base (+norm * r, z_back)
    # k = 1..n_arc-1 -> upper arch (cos(theta)*r along norm, sin(theta)*zh above z_back)
    # k = n_arc -> left base (-norm * r, z_back)
    # Plus flat bottom closing edge from k=n_arc back to k=0!
    n_ring = n_arc + 1
    verts: list[tuple[float, float, float]] = []

    # Add start cap center point (index 0) and end cap center point (last)
    p_start_cap = (float(pts[0, 0] - tangs[0, 0] * radii_xy[0] * 0.25),
                   float(pts[0, 1] - tangs[0, 1] * radii_xy[0] * 0.25),
                   float(z_back + z_heights[0] * 0.35))
    verts.append(p_start_cap)

    for i in range(n_s):
        r = float(radii_xy[i])
        zh = float(z_heights[i])
        cx, cy = float(pts[i, 0]), float(pts[i, 1])
        nx, ny = float(norms[i, 0]), float(norms[i, 1])
        s_val = float(s_arr[i])
        for k in range(n_ring):
            th = (k / n_arc) * math.pi  # 0 (right flat) -> pi/2 (front crest) -> pi (left flat)
            c_th = math.cos(th)
            s_th = math.sin(th)
            # Directional bark flute modulation (fades smoothly to 0 at Z=z_back base edges so flat bed stays crisp!)
            bark = 0.0
            if bark_amp > 1e-4 and 0 < k < n_arc:
                # Sinuous bark grain winding slightly along trunk length
                wiggle = 0.45 * math.sin(s_val * 0.06 + bark_phase)
                flute = math.sin((th / math.pi) * math.pi * bark_freq + wiggle + bark_phase)
                flute2 = 0.4 * math.cos((th / math.pi) * math.pi * (bark_freq * 1.7) - s_val * 0.04)
                bark = bark_amp * (s_th ** 0.7) * (flute + flute2)
            # Keep bark strictly within printable bounds (never below z_back)
            rr = max(0.35, r + bark * 0.55)
            zz = max(z_back, z_back + zh * s_th + bark) if (0 < k < n_arc) else z_back
            verts.append((cx + nx * rr * c_th, cy + ny * rr * c_th, zz))

    p_end_cap = (float(pts[-1, 0] + tangs[-1, 0] * radii_xy[-1] * 0.30),
                 float(pts[-1, 1] + tangs[-1, 1] * radii_xy[-1] * 0.30),
                 float(z_back + z_heights[-1] * 0.35))
    verts.append(p_end_cap)
    end_idx = len(verts) - 1

    def vid(i: int, k: int) -> int:
        return 1 + i * n_ring + k

    faces: list[tuple[int, int, int]] = []
    # Side & top quads + flat bottom quad
    for i in range(n_s - 1):
        for k in range(n_arc):
            a, b = vid(i, k), vid(i, k + 1)
            c, d = vid(i + 1, k + 1), vid(i + 1, k)
            faces.append((a, d, c))
            faces.append((a, c, b))
        # Flat bottom connecting k=n_arc -> k=0
        a, b = vid(i, n_arc), vid(i, 0)
        c, d = vid(i + 1, 0), vid(i + 1, n_arc)
        faces.append((a, d, c))
        faces.append((a, c, b))

    # Start cap fan (around vertex 0)
    for k in range(n_arc):
        faces.append((0, vid(0, k), vid(0, k + 1)))
    faces.append((0, vid(0, n_arc), vid(0, 0)))

    # End cap fan (around end_idx)
    for k in range(n_arc):
        faces.append((end_idx, vid(n_s - 1, k + 1), vid(n_s - 1, k)))
    faces.append((end_idx, vid(n_s - 1, 0), vid(n_s - 1, n_arc)))

    v_arr = np.asarray(verts, dtype=np.float32)
    f_arr = np.asarray(faces, dtype=np.uint32)
    m = m3d.Manifold(m3d.Mesh(vert_properties=v_arr, tri_verts=f_arr))
    if m.volume() < 0:
        m = m3d.Manifold(m3d.Mesh(vert_properties=v_arr, tri_verts=f_arr[:, [0, 2, 1]]))
    return m


# ---------------------------------------------------------------------------
# True Procedural C-Infinity Sculpted Satin Ribbon Bow (R2 UPGRADED — WIDER & DRAPED!)
# ---------------------------------------------------------------------------
def _closed_grid_manifold(top_pts: np.ndarray, bot_pts: np.ndarray) -> m3d.Manifold:
    nu = top_pts.shape[0] - 1
    nv = top_pts.shape[1] - 1
    nt = (nu + 1) * (nv + 1)
    verts = np.vstack([top_pts.reshape(-1, 3), bot_pts.reshape(-1, 3)]).astype(np.float32)

    def T(i, j):
        return i * (nv + 1) + j

    def B(i, j):
        return nt + i * (nv + 1) + j

    faces: list[tuple[int, int, int]] = []
    for i in range(nu):
        for j in range(nv):
            faces.append((T(i, j), T(i + 1, j + 1), T(i, j + 1)))
            faces.append((T(i, j), T(i + 1, j), T(i + 1, j + 1)))
            faces.append((B(i, j), B(i, j + 1), B(i + 1, j + 1)))
            faces.append((B(i, j), B(i + 1, j + 1), B(i + 1, j)))
    for j in range(nv):
        faces.append((T(0, j + 1), B(0, j), T(0, j)))
        faces.append((T(0, j + 1), B(0, j + 1), B(0, j)))
        faces.append((T(nu, j), B(nu, j + 1), T(nu, j + 1)))
        faces.append((T(nu, j), B(nu, j), B(nu, j + 1)))
    for i in range(nu):
        faces.append((T(i, 0), B(i + 1, 0), T(i + 1, 0)))
        faces.append((T(i, 0), B(i, 0), B(i + 1, 0)))
        faces.append((T(i + 1, nv), B(i, nv), T(i, nv)))
        faces.append((T(i + 1, nv), B(i + 1, nv), B(i, nv)))

    mesh = m3d.Mesh(vert_properties=verts, tri_verts=np.asarray(faces, dtype=np.uint32))
    m = m3d.Manifold(mesh)
    if m.volume() < 0:
        f_arr = np.asarray(faces, dtype=np.uint32)[:, [0, 2, 1]]
        m = m3d.Manifold(m3d.Mesh(vert_properties=verts, tri_verts=f_arr))
    return m


def sculpted_satin_bow(scale_f: float = 1.0, z_embed: float = 4.2, arch_r: float = 64.0) -> m3d.Manifold:
    """
    R4 Haute-Couture Pleated Satin Bow:
      - Tight pinched satin center wrap knot (crisp vertical gather, NOT a chunky blob!)
      - Crisp folded ribbon loops with DEEP concave inner pockets (`~3 mm` shadow cavity) & crisp outer folded lips
      - Slender angled V-notched swallowtail tails draping cleanly along the arch molding (`38-44 deg`)
      - Strictly <= 42 deg underside draft -> 0.0% overhangs!
    """
    parts: list[m3d.Manifold] = []

    # 1. Tight pinched center satin wrap knot (7.2mm wide x 8.4mm tall, +4.4mm proud with crisp vertical gather!)
    nu, nv = 24, 24
    kw, kh = 7.2 * scale_f, 8.4 * scale_f
    top = np.zeros((nu + 1, nv + 1, 3))
    bot = np.zeros((nu + 1, nv + 1, 3))
    for i in range(nu + 1):
        su = 2 * (i / nu) - 1
        for j in range(nv + 1):
            sv = 2 * (j / nv) - 1
            # Cinched hourglass waist in X
            wx = 1.0 - 0.14 * (1.0 - sv * sv)
            wy = 1.0 - 0.06 * (1.0 - su * su)
            x = (kw / 2) * su * wx
            y = (kh / 2) * sv * wy
            # Crisp box-pillow ribbon fold with subtle twin gather creases
            ef = (max(0.0, 1.0 - abs(su) ** 3.8) ** 0.36) * (max(0.0, 1.0 - abs(sv) ** 3.2) ** 0.40)
            crease = -0.45 * scale_f * math.exp(-((su / 0.22) ** 2)) * (0.4 + 0.6 * abs(sv))
            gather = 0.28 * scale_f * math.cos(sv * math.radians(360)) * (1.0 - 0.4 * su * su)
            z = (1.5 + 3.1 * ef) * scale_f + (crease + gather) * ef
            top[i, j] = (x, y, z)
            bot[i, j] = ((kw * 0.44) * su, (kh * 0.44) * sv - 0.3 * scale_f, -z_embed)
    parts.append(_closed_grid_manifold(top, bot))

    # 2. Crisp Folded Satin Loops with Deep Hollow Inner Pockets & Sharp Outer Folded Lips!
    nu, nv = 38, 32
    x_in, x_out = 2.4 * scale_f, 22.8 * scale_f
    for sx in (1.0, -1.0):
        top = np.zeros((nu + 1, nv + 1, 3))
        bot = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            u = i / nu
            for j in range(nv + 1):
                sv = 2 * (j / nv) - 1
                # Tailored flared trapezoid-oval bow loop (pinched tight at knot -> clean flared ribbon edge!)
                flare = (0.30 + 0.70 * math.sin((u ** 0.72) * math.radians(102))) * (1.0 - 0.14 * max(0.0, (u - 0.78) / 0.22) ** 2)
                half_h = 7.4 * flare * scale_f
                # Follow arch rim cleanly downward so loops sit INSIDE the smooth arch crown!
                x_raw = x_in + (x_out - x_in) * (0.12 * u + 0.88 * math.sin(u * math.radians(90)))
                arch_drop = -(x_raw * x_raw) / (2.0 * max(42.0, arch_r * 1.02))
                y_mid = (0.55 * math.sin(u * math.radians(120))) * scale_f + arch_drop
                # Slight crisp tuck at outer corners of loop
                c_scale = 1.0 - 0.10 * (abs(sv) ** 3.2)
                x = x_in + (x_raw - x_in) * c_scale
                y = y_mid + sv * half_h

                # TRUE FOLDED RIBBON RELIEF:
                # High crisp folded upper/lower ribbon edges (+3.9mm) enclosing a DEEP dark inner cavity (+0.95mm)!
                edge_wall = math.exp(-((abs(sv) - 0.80) / 0.20) ** 2)
                outer_end_wall = math.exp(-((u - 0.90) / 0.13) ** 2) * (1.0 - 0.25 * (abs(sv) ** 4))
                rim_height = max(edge_wall, outer_end_wall * 0.92) * math.sin((u ** 0.55) * math.radians(165))
                # Deep recessed hollow pocket right inside the satin fold!
                cavity_mask = math.exp(-((abs(sv) / 0.48) ** 2.6)) * (math.sin((u ** 0.75) * math.pi) ** 1.3)
                # Two crisp radiating pinch pleats near the knot (u in 0.05..0.55)
                pleats = 0.65 * scale_f * math.cos(sv * math.radians(380)) * math.sin(u * math.pi) * ((1.0 - u) ** 0.65)
                # Edge roll-off at extreme perimeter so rim is crisp ~0.6mm chamfered ribbon edge
                edge_bevel = max(0.0, 1.0 - abs(sv) ** 10.0) ** 0.25 * max(0.0, 1.0 - max(0.0, (u - 0.94) / 0.06) ** 2) ** 0.3
                z_base_loop = (1.75 + 2.15 * rim_height - 1.35 * cavity_mask) * scale_f + pleats
                z = max(0.65 * scale_f, z_base_loop * (0.45 + 0.55 * edge_bevel))

                xb = (2.0 * scale_f) + (x - 2.0 * scale_f) * 0.86
                yb = y_mid - 0.6 * scale_f + sv * half_h * 0.78
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, -z_embed)
        parts.append(_closed_grid_manifold(top, bot))

    # 3. Sleek Angled Swallowtail Ribbon Tails (crisp lengthwise ridge + sharp 60° V-notch ends hugging arch!)
    nu, nv = 24, 30
    for sx in (1.0, -1.0):
        top = np.zeros((nu + 1, nv + 1, 3))
        bot = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            su = 2 * (i / nu) - 1
            # Sharp 60° swallowtail notch at the tip: outer edges extend +4.2mm further than center!
            notch_ext = 4.4 * (abs(su) ** 1.25)
            for j in range(nv + 1):
                t = 1.0 - (j / nv)
                # Angled 39 -> 45 deg outward hugging the arch rim gracefully!
                ang = math.radians(38.0 + t * 9.0)
                dist_a = t * (16.8 + notch_ext) * scale_f
                cx_t = 2.6 * scale_f + dist_a * math.sin(ang) * 1.10
                cy_t = -2.2 * scale_f - dist_a * math.cos(ang) * 0.78 - 1.2 * (t ** 2) * scale_f
                nx_t, ny_t = math.cos(ang), math.sin(ang)
                # Slender crisp ribbon width
                half_w = (2.0 + 1.35 * (t ** 0.85)) * scale_f
                x = cx_t + (su * half_w) * nx_t
                y = cy_t + (su * half_w) * ny_t
                # Crisp lengthwise satin center ridge + subtle edge fold (2.2-2.7mm slender relief!)
                eu = max(0.0, 1.0 - abs(su) ** 5.0) ** 0.30
                ridge = 0.50 * scale_f * (1.0 - abs(su)) * math.sin(t * math.pi)
                z = max(0.60 * scale_f, (1.15 + 1.15 * math.sin(t * math.radians(150)) * eu) * scale_f + ridge)

                xb = cx_t * 0.90 + (su * half_w * 0.78) * nx_t
                yb = cy_t * 0.90 + (su * half_w * 0.78) * ny_t
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, -z_embed)
        parts.append(_closed_grid_manifold(top, bot))

    return batch_union(parts)


def basket_arch_poly(
    half_w: float,
    y_spring: float,
    arch_rise: float,
    y_bot: float = 0.0,
    n_arc: int = 56,
) -> Polygon:
    """Graceful elliptical low-rise basket/segmental arch with smooth tangent transitions at the springline!"""
    pts: list[tuple[float, float]] = [(-half_w, y_bot), (half_w, y_bot)]
    for i in range(n_arc + 1):
        a = (i / n_arc) * math.pi
        pts.append((half_w * math.cos(a), y_spring + arch_rise * math.sin(a)))
    return Polygon(pts).buffer(0)


def tapered_carved_scroll(
    pts_xy: Sequence[tuple[float, float]],
    widths: Sequence[float],
    z_base: float,
    relief_h: float,
    bevel: float = 0.75,
) -> m3d.Manifold:
    """Variable-width flat-carved baroque acanthus C/S-scroll (tapers gracefully -> zero ropey look!)."""
    assert len(pts_xy) == len(widths) and len(pts_xy) >= 2
    blobs = []
    for i in range(len(pts_xy) - 1):
        p0, p1 = pts_xy[i], pts_xy[i + 1]
        w0, w1 = widths[i] * 0.5, widths[i + 1] * 0.5
        c0 = Point(p0).buffer(max(0.35, w0), resolution=12)
        c1 = Point(p1).buffer(max(0.35, w1), resolution=12)
        blobs.append(c0.union(c1).convex_hull)
    poly = unary_union(blobs).buffer(0)
    return extrude_beveled_z(poly, z_base - 0.5, z_base + relief_h, bevel_top=min(bevel, relief_h * 0.52), steps=4, top_inset_scale=0.65)


# ---------------------------------------------------------------------------
# Sculpted 2D Path -> Peaked Chamfered Relief Ribbon (Bold Baroque Scrolls & Gothic Ribs!)
# ---------------------------------------------------------------------------
def sculpted_ribbon_curve(
    pts_xy: Sequence[tuple[float, float]],
    width: float,
    z_base: float,
    relief_h: float,
    bevel: float = 0.85,
) -> m3d.Manifold:
    """Crisp chamfered-ridge sculpted relief molding rising boldly in +Z from `z_base`."""
    if len(pts_xy) < 2:
        return m3d.Manifold()
    line = LineString(pts_xy)
    poly = line.buffer(width * 0.5, cap_style=1, join_style=1, resolution=12)
    return extrude_beveled_z(
        poly, z_base - 0.5, z_base + relief_h,
        bevel_top=min(bevel, relief_h * 0.55),
        steps=4,
        top_inset_scale=min(1.0, (width * 0.38) / max(bevel, 0.1)),
    )


def gothic_pointed_arch_poly(
    half_w: float,
    y_spring: float,
    arch_h: float,
    y_bot: float = 0.0,
    n_arc: int = 40,
) -> Polygon:
    arch_h_eff = max(arch_h, half_w * 0.96)
    xc = (arch_h_eff * arch_h_eff - half_w * half_w) / (2.0 * half_w)
    R = half_w + xc
    ang_apex = math.atan2(arch_h_eff, xc)
    pts: list[tuple[float, float]] = [(-half_w, y_bot), (half_w, y_bot)]
    for i in range(n_arc + 1):
        a = (i / n_arc) * ang_apex
        pts.append((-xc + R * math.cos(a), y_spring + R * math.sin(a)))
    for i in range(1, n_arc + 1):
        a = (math.pi - ang_apex) + (i / n_arc) * ang_apex
        pts.append((xc + R * math.cos(a), y_spring + R * math.sin(a)))
    return Polygon(pts).buffer(0)


def semi_arch_poly(half_w: float, y_spring: float, y_bot: float = 0.0, n_arc: int = 56) -> Polygon:
    pts: list[tuple[float, float]] = [(-half_w, y_bot), (half_w, y_bot)]
    for i in range(n_arc + 1):
        a = (i / n_arc) * math.pi
        pts.append((half_w * math.cos(a), y_spring + half_w * math.sin(a)))
    return Polygon(pts).buffer(0)
