#!/usr/bin/env python3
"""
Crisp Geometric Vector Block-Text Generator (`vector_text.py`)
==============================================================
Generates watertight, 3D-printable raised label solids (`manifold3d.Manifold`)
and 2D Shapely polygons with guaranteed minimum stroke width (`>= 0.55 mm`) so
index labels (`T30`, `T38`, `T45`, `N4`, `N5`, `N6`, `08..22`, `18..32`,
`36..56`, `32MM`, `40MM`) resolve cleanly on both `0.2 mm` and `0.4 mm` nozzles
with zero font-rasterization artifacts.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
from shapely.affinity import translate as shp_translate
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

# Normalized glyph polylines on unit cell X in [0, 1], Y in [0, 1] (Y-up).
_GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
    "0": [[(0.12, 0.08), (0.88, 0.08), (0.88, 0.92), (0.12, 0.92), (0.12, 0.08)]],
    "1": [[(0.28, 0.78), (0.54, 0.92), (0.54, 0.08)], [(0.24, 0.08), (0.84, 0.08)]],
    "2": [[(0.12, 0.78), (0.30, 0.92), (0.76, 0.92), (0.88, 0.76), (0.88, 0.58), (0.12, 0.08), (0.88, 0.08)]],
    "3": [[(0.14, 0.92), (0.84, 0.92), (0.88, 0.74), (0.72, 0.52), (0.38, 0.52)], [(0.72, 0.52), (0.88, 0.34), (0.84, 0.08), (0.14, 0.08)]],
    "4": [[(0.74, 0.08), (0.74, 0.92), (0.12, 0.36), (0.90, 0.36)]],
    "5": [[(0.86, 0.92), (0.16, 0.92), (0.16, 0.54), (0.74, 0.54), (0.88, 0.38), (0.88, 0.20), (0.72, 0.08), (0.14, 0.08)]],
    "6": [[(0.84, 0.88), (0.34, 0.92), (0.14, 0.72), (0.14, 0.20), (0.30, 0.08), (0.74, 0.08), (0.88, 0.22), (0.88, 0.44), (0.72, 0.54), (0.14, 0.54)]],
    "7": [[(0.12, 0.92), (0.88, 0.92), (0.38, 0.08)]],
    "8": [
        [(0.18, 0.52), (0.82, 0.52), (0.86, 0.78), (0.72, 0.92), (0.28, 0.92), (0.14, 0.78), (0.18, 0.52)],
        [(0.18, 0.52), (0.12, 0.24), (0.26, 0.08), (0.74, 0.08), (0.88, 0.24), (0.82, 0.52)],
    ],
    "9": [[(0.16, 0.12), (0.68, 0.08), (0.86, 0.26), (0.86, 0.80), (0.72, 0.92), (0.28, 0.92), (0.14, 0.76), (0.14, 0.56), (0.28, 0.46), (0.86, 0.46)]],
    "A": [[(0.10, 0.08), (0.50, 0.92), (0.90, 0.08)], [(0.26, 0.36), (0.74, 0.36)]],
    "B": [
        [(0.16, 0.08), (0.16, 0.92), (0.70, 0.92), (0.84, 0.78), (0.84, 0.62), (0.68, 0.52), (0.16, 0.52)],
        [(0.68, 0.52), (0.88, 0.40), (0.88, 0.20), (0.72, 0.08), (0.16, 0.08)],
    ],
    "C": [[(0.86, 0.78), (0.72, 0.92), (0.28, 0.92), (0.14, 0.76), (0.14, 0.24), (0.28, 0.08), (0.72, 0.08), (0.86, 0.22)]],
    "D": [[(0.16, 0.08), (0.16, 0.92), (0.62, 0.92), (0.86, 0.70), (0.86, 0.30), (0.62, 0.08), (0.16, 0.08)]],
    "E": [[(0.86, 0.92), (0.16, 0.92), (0.16, 0.08), (0.86, 0.08)], [(0.16, 0.50), (0.72, 0.50)]],
    "F": [[(0.86, 0.92), (0.16, 0.92), (0.16, 0.08)], [(0.16, 0.52), (0.72, 0.52)]],
    "G": [[(0.86, 0.78), (0.72, 0.92), (0.28, 0.92), (0.14, 0.74), (0.14, 0.26), (0.28, 0.08), (0.74, 0.08), (0.86, 0.22), (0.86, 0.46), (0.52, 0.46)]],
    "H": [[(0.16, 0.08), (0.16, 0.92)], [(0.84, 0.08), (0.84, 0.92)], [(0.16, 0.50), (0.84, 0.50)]],
    "I": [[(0.24, 0.92), (0.76, 0.92)], [(0.50, 0.92), (0.50, 0.08)], [(0.24, 0.08), (0.76, 0.08)]],
    "K": [[(0.16, 0.08), (0.16, 0.92)], [(0.86, 0.92), (0.18, 0.48), (0.88, 0.08)]],
    "L": [[(0.18, 0.92), (0.18, 0.08), (0.86, 0.08)]],
    "M": [[(0.10, 0.08), (0.10, 0.92), (0.50, 0.36), (0.90, 0.92), (0.90, 0.08)]],
    "N": [[(0.14, 0.08), (0.14, 0.92), (0.86, 0.08), (0.86, 0.92)]],
    "O": [[(0.26, 0.08), (0.74, 0.08), (0.88, 0.24), (0.88, 0.76), (0.74, 0.92), (0.26, 0.92), (0.12, 0.76), (0.12, 0.24), (0.26, 0.08)]],
    "P": [[(0.16, 0.08), (0.16, 0.92), (0.72, 0.92), (0.86, 0.78), (0.86, 0.58), (0.72, 0.46), (0.16, 0.46)]],
    "R": [[(0.16, 0.08), (0.16, 0.92), (0.72, 0.92), (0.86, 0.78), (0.86, 0.60), (0.72, 0.48), (0.16, 0.48)], [(0.54, 0.48), (0.88, 0.08)]],
    "S": [[(0.84, 0.80), (0.70, 0.92), (0.28, 0.92), (0.14, 0.78), (0.16, 0.60), (0.84, 0.40), (0.86, 0.20), (0.70, 0.08), (0.26, 0.08), (0.14, 0.20)]],
    "T": [[(0.10, 0.92), (0.90, 0.92)], [(0.50, 0.92), (0.50, 0.08)]],
    "U": [[(0.16, 0.92), (0.16, 0.24), (0.30, 0.08), (0.70, 0.08), (0.84, 0.24), (0.84, 0.92)]],
    "V": [[(0.12, 0.92), (0.50, 0.08), (0.88, 0.92)]],
    "W": [[(0.08, 0.92), (0.26, 0.08), (0.50, 0.56), (0.74, 0.08), (0.92, 0.92)]],
    "X": [[(0.14, 0.92), (0.86, 0.08)], [(0.86, 0.92), (0.14, 0.08)]],
    "Y": [[(0.12, 0.92), (0.50, 0.50), (0.88, 0.92)], [(0.50, 0.50), (0.50, 0.08)]],
    "Z": [[(0.14, 0.92), (0.86, 0.92), (0.14, 0.08), (0.86, 0.08)]],
    ".": [[(0.45, 0.08), (0.55, 0.08)]],
    "-": [[(0.20, 0.50), (0.80, 0.50)]],
    " ": [],
}


def shapely_to_cross_section(geom) -> mf.CrossSection:
    """Convert any Shapely Polygon/MultiPolygon cleanly into an oriented `manifold3d.CrossSection`."""
    if geom is None or geom.is_empty:
        return mf.CrossSection()
    polys: List[Polygon] = []
    if isinstance(geom, Polygon):
        polys = [geom]
    elif isinstance(geom, MultiPolygon):
        polys = list(geom.geoms)
    elif hasattr(geom, "geoms"):
        for g in geom.geoms:
            if isinstance(g, Polygon):
                polys.append(g)
            elif isinstance(g, MultiPolygon):
                polys.extend(list(g.geoms))

    parts: List[mf.CrossSection] = []
    for p in polys:
        if p.area < 1e-6:
            continue
        ext = np.asarray(p.exterior.coords[:-1], dtype=np.float64)
        if len(ext) < 3:
            continue
        # Ensure CCW outer ring
        area = 0.5 * float(np.sum(ext[:, 0] * np.roll(ext[:, 1], -1) - np.roll(ext[:, 0], -1) * ext[:, 1]))
        if area < 0.0:
            ext = ext[::-1]
        rings = [ext]
        for hole in p.interiors:
            h = np.asarray(hole.coords[:-1], dtype=np.float64)
            if len(h) < 3:
                continue
            ha = 0.5 * float(np.sum(h[:, 0] * np.roll(h[:, 1], -1) - np.roll(h[:, 0], -1) * h[:, 1]))
            if ha > 0.0:
                h = h[::-1]
            rings.append(h)
        parts.append(mf.CrossSection(rings))
    if not parts:
        return mf.CrossSection()
    if len(parts) == 1:
        return parts[0]
    return mf.CrossSection.batch_boolean(parts, mf.OpType.Add)


def text_to_shapely(
    text: str,
    *,
    char_height_mm: float = 4.2,
    char_width_ratio: float = 0.66,
    spacing_ratio: float = 0.30,
    stroke_width_mm: float = 0.68,
    center_xy: Tuple[float, float] = (0.0, 0.0),
) -> Polygon | MultiPolygon:
    """Build centered 2D vector block-stroke polygon geometry for `text` (strictly NO 'GD' monogram)."""
    up = str(text).upper()
    if up.strip() == "GD":
        raise ValueError("Forbidden 'GD' monogram detected! Use full 'GrimDad' wordmark ONLY or leave unmarked.")
    cw = float(char_height_mm) * float(char_width_ratio)
    ch = float(char_height_mm)
    sp = float(char_height_mm) * float(spacing_ratio)
    rad = 0.5 * float(stroke_width_mm)

    geoms = []
    cur_x = 0.0
    for ch_sym in up:
        strokes = _GLYPHS.get(ch_sym, [])
        if ch_sym == ".":
            adv = cw * 0.42
            for seg in strokes:
                pts = [(cur_x + p[0] * adv, p[1] * ch) for p in seg]
                geoms.append(LineString(pts).buffer(rad * 1.1, cap_style=1, join_style=1, quad_segs=6))
            cur_x += adv + sp
            continue
        for seg in strokes:
            pts = [(cur_x + p[0] * cw, p[1] * ch) for p in seg]
            geoms.append(LineString(pts).buffer(rad, cap_style=1, join_style=1, quad_segs=6))
        cur_x += cw + sp

    if not geoms:
        return Polygon()
    u = unary_union(geoms).buffer(0)
    minx, miny, maxx, maxy = u.bounds
    cx0 = 0.5 * (minx + maxx)
    cy0 = 0.5 * (miny + maxy)
    return shp_translate(u, xoff=float(center_xy[0]) - cx0, yoff=float(center_xy[1]) - cy0)


def build_raised_label_manifold(
    text: str,
    *,
    z_base_mm: float,
    height_mm: float = 0.85,
    embed_mm: float = 0.30,
    char_height_mm: float = 4.2,
    char_width_ratio: float = 0.66,
    spacing_ratio: float = 0.30,
    stroke_width_mm: float = 0.68,
    center_xy: Tuple[float, float] = (0.0, 0.0),
) -> mf.Manifold:
    """Extrude raised block-stroke text cleanly embedded into a top face at `z_base_mm`."""
    poly = text_to_shapely(
        text,
        char_height_mm=char_height_mm,
        char_width_ratio=char_width_ratio,
        spacing_ratio=spacing_ratio,
        stroke_width_mm=stroke_width_mm,
        center_xy=center_xy,
    )
    cs = shapely_to_cross_section(poly)
    if cs.is_empty():
        return mf.Manifold()
    total_h = float(height_mm) + float(embed_mm)
    return mf.Manifold.extrude(cs, total_h).translate([0.0, 0.0, float(z_base_mm) - float(embed_mm)])
