#!/usr/bin/env python3
"""
Apple Cash $100 Holiday Multicolor Gift Card Generator (@CosplayDad3D)
======================================================================
Generates a print-ready, face-down 4-color Bambu AMS holiday gift card
(95.0 x 60.0 x 2.40 mm) with exact boolean-partitioned smooth vector CAD:
  - Slot 1: Crisp White (#F5F5F7)     — prints FIRST on Layer 1 + Layer 4 reflector core
  - Slot 2: Apple Cash Green (#30D158)— "$" hero sign, Apple Cash waves, holly leaves, border
  - Slot 3: Holiday Red (#D92638)     — "MERRY CHRISTMAS" pill, holly berries, heart accent
  - Slot 4: Matte Black (#18181B)     — sleek card face, solid side rim, chamfered back body

Usage:
  # Default: blank white write-in signature strip after "To:" (2 cards on Plate 1, 1 on Plate 2)
  python labs/active/apple_cash_gift_card/build_apple_cash_card.py

  # Personalized cards for each daughter (all placed on Plate 1 automatically!)
  python labs/active/apple_cash_gift_card/build_apple_cash_card.py --names "Emma,Sophia"

  # Custom amount / sender
  python labs/active/apple_cash_gift_card/build_apple_cash_card.py --names "Maya,Chloe" --amount "$100" --from-name "Dad"
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import math
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import manifold3d as m3d
import numpy as np
import shapely.affinity as sa
import shapely.geometry as sg
import shapely.ops as so
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from PIL import Image, ImageDraw
from scipy import ndimage

from cosplaydad.config import find_bambu_studio_exe, find_blender_exe, find_drive_root

# ---------------------------------------------------------------------------
# Color & AMS Slot Definitions (Ordered Light -> Dark for clean Layer 1!)
# ---------------------------------------------------------------------------
SLOTS = [
    (1, "1_Crisp_White", "#F5F5F7"),
    (2, "2_Apple_Cash_Green", "#30D158"),
    (3, "3_Holiday_Red", "#D92638"),
    (4, "4_Matte_Black_Body", "#18181B"),
]

# Verified P2S template on Drive (cleanly scaled N=2 -> N=4 with exact 4x4 flush matrix!)
TEMPLATE_P2S_REL = (
    Path("04_MakerWorld_Models")
    / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
    / "06_Bambu_3MF_Profile"
    / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
)

# Fixed-length non-filament config lists in Bambu Studio P2S project_settings.config
FIXED_LEN2_KEYS = {
    "counter_coef_1", "counter_coef_2", "counter_coef_3",
    "counter_limit_max", "counter_limit_min", "diameter_limit",
    "extruder_ams_count", "hole_coef_1", "hole_coef_2", "hole_coef_3",
    "hole_limit_max", "hole_limit_min", "impact_strength_z", "start_end_points",
}
FIXED_LEN6_KEYS = {
    "machine_max_acceleration_e", "machine_max_acceleration_extruding",
    "machine_max_acceleration_retracting", "machine_max_acceleration_travel",
    "machine_max_acceleration_x", "machine_max_acceleration_y", "machine_max_acceleration_z",
    "machine_max_jerk_e", "machine_max_jerk_x", "machine_max_jerk_y", "machine_max_jerk_z",
    "machine_max_speed_e", "machine_max_speed_x", "machine_max_speed_y", "machine_max_speed_z",
}

BED_W = 256.0
BED_H = 256.0
PLATE_PITCH = 307.2


# ---------------------------------------------------------------------------
# 2D Smooth Vector Primitives (Shapely, front-facing upright coords (u, v))
# ---------------------------------------------------------------------------
def rounded_rect(cx: float, cy: float, w: float, h: float, r: float, quad_segs: int = 24) -> sg.Polygon:
    r = min(r, 0.49 * min(w, h))
    inner = sg.box(cx - 0.5 * w + r, cy - 0.5 * h + r, cx + 0.5 * w - r, cy + 0.5 * h - r)
    return inner.buffer(r, quad_segs=quad_segs)


def _cubic_bezier(p0, p1, p2, p3, n: int = 28) -> List[Tuple[float, float]]:
    ts = np.linspace(0.0, 1.0, n, endpoint=False)
    pts = []
    for t in ts:
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((float(x), float(y)))
    return pts


def build_apple_logo(cx: float, cy: float, total_height: float = 8.4) -> sg.base.BaseGeometry:
    """
    Constructs a smooth, iconic bitten-apple silhouette with angled leaf,
    centered around (cx, cy) with overall height `total_height` (mm).
    """
    # Normalized body curves (top cleft -> left shoulder -> left flank -> bottom-left lobe
    # -> bottom cleft -> bottom-right lobe -> right flank -> right shoulder -> top cleft)
    segs = [
        ((0.00, 0.44), (-0.16, 0.52), (-0.36, 0.58), (-0.54, 0.53)),
        ((-0.54, 0.53), (-0.78, 0.46), (-0.91, 0.22), (-0.88, -0.08)),
        ((-0.88, -0.08), (-0.84, -0.44), (-0.62, -0.84), (-0.36, -0.85)),
        ((-0.36, -0.85), (-0.21, -0.85), (-0.10, -0.76), (0.00, -0.76)),
        ((0.00, -0.76), (0.10, -0.76), (0.21, -0.85), (0.36, -0.85)),
        ((0.36, -0.85), (0.62, -0.84), (0.84, -0.44), (0.88, -0.08)),
        ((0.88, -0.08), (0.91, 0.22), (0.78, 0.46), (0.54, 0.53)),
        ((0.54, 0.53), (0.36, 0.58), (0.16, 0.52), (0.00, 0.44)),
    ]
    pts: List[Tuple[float, float]] = []
    for p0, p1, p2, p3 in segs:
        pts.extend(_cubic_bezier(p0, p1, p2, p3, n=28))
    body = sg.Polygon(pts).buffer(0)

    # Iconic right-side circular bite
    bite = sg.Point(0.95, 0.08).buffer(0.42, quad_segs=48)
    body = body.difference(bite)

    # Classic angled vesica-piscis leaf tilted ~46 deg up-right, crisp printable gap above cleft
    c1 = sg.Point(-0.02, 1.00).buffer(0.42, quad_segs=48)
    c2 = sg.Point(0.39, 0.65).buffer(0.42, quad_segs=48)
    leaf = c1.intersection(c2)

    icon = so.unary_union([body, leaf]).buffer(0)
    minx, miny, maxx, maxy = icon.bounds
    scale = total_height / (maxy - miny)
    icon = sa.translate(icon, xoff=-0.5 * (minx + maxx), yoff=-0.5 * (miny + maxy))
    icon = sa.scale(icon, xfact=scale, yfact=scale, origin=(0.0, 0.0))
    return sa.translate(icon, xoff=cx, yoff=cy)


def build_text_poly(
    text: str,
    cap_height: float,
    font_path: Optional[str] = None,
    family: str = "Arial",
    weight: str = "bold",
    bold_dilate: float = 0.0,
) -> Tuple[sg.base.BaseGeometry, Tuple[float, float, float, float]]:
    """
    Convert string into exact Shapely MultiPolygon with true interior holes (even-odd / winding),
    scaled so uppercase 'H' equals `cap_height` mm and baseline sits at y=0, left edge at x=0.
    """
    if font_path and Path(font_path).exists():
        fp = FontProperties(fname=font_path)
    else:
        fp = FontProperties(family=family, weight=weight)

    # Measure 'H' cap height at reference size 100
    tp_h = TextPath((0, 0), "H", size=100.0, prop=fp)
    h_ext = tp_h.get_extents()
    ref_h = max(float(h_ext.ymax - h_ext.ymin), 1e-3)
    scale = cap_height / ref_h

    tp = TextPath((0, 0), text, size=100.0 * scale, prop=fp)
    # Use high-precision interpolated polygons (smooth curves!)
    raw_polys = tp.to_polygons(closed_only=True)

    # Reconstruct polygons with holes via containment depth (even-odd rule)
    rings: List[sg.Polygon] = []
    for arr in raw_polys:
        if len(arr) < 3:
            continue
        p = sg.Polygon(arr).buffer(0)
        if not p.is_empty and p.area > 1e-5:
            rings.append(p)

    # Sort largest area first so parent shells come before holes
    rings.sort(key=lambda g: g.area, reverse=True)
    # Build XOR accumulation (standard TrueType even-odd glyph fill!)
    acc = sg.GeometryCollection()
    for r in rings:
        if acc.is_empty:
            acc = r
        else:
            acc = acc.symmetric_difference(r)
    acc = acc.buffer(0)

    if bold_dilate != 0.0 and not acc.is_empty:
        acc = acc.buffer(bold_dilate, quad_segs=12, join_style=1)

    if acc.is_empty:
        return sg.Polygon(), (0.0, 0.0, 0.0, 0.0)

    minx, miny, maxx, maxy = acc.bounds
    # Shift so left edge is x=0 while preserving typographic baseline y=0
    acc = sa.translate(acc, xoff=-minx, yoff=0.0)
    return acc, acc.bounds


def build_nfc_waves(cx: float, cy: float, stroke: float = 0.92, gap: float = 0.92) -> sg.base.BaseGeometry:
    """Crisp contactless payment NFC arcs (3 concentric right-opening arcs)."""
    arcs = []
    radii = [1.85, 1.85 + stroke + gap, 1.85 + 2 * (stroke + gap)]
    for idx, r in enumerate(radii):
        half_ang = math.radians(36.0 + idx * 3.0)
        angs = np.linspace(-half_ang, half_ang, 28)
        line = sg.LineString([(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angs])
        arcs.append(line.buffer(0.5 * stroke, cap_style=1, quad_segs=16))
    return so.unary_union(arcs).buffer(0)


def build_holly_cluster(cx: float, cy: float, scale: float = 1.0) -> Tuple[sg.base.BaseGeometry, sg.base.BaseGeometry]:
    """
    Boutique smooth cubic-Bezier festive holly emblem: 2 gracefully scalloped pointed
    holly leaves (Green) + 3 plump clustered holiday berries (Red).
    """
    def _single_leaf() -> sg.Polygon:
        # Smooth pointed holly leaf along +X from stem (0, 0) to tip (7.2, 0) with 2 classic concave scallops
        upper_segs = [
            ((0.0, 0.0), (0.6, 1.3), (1.3, 2.0), (2.0, 2.25)),   # stem -> 1st spine point
            ((2.0, 2.25), (2.5, 1.45), (3.4, 1.40), (4.3, 1.95)), # concave bay -> 2nd spine point
            ((4.3, 1.95), (4.9, 1.05), (6.0, 0.55), (7.2, 0.0)),  # concave bay -> sharp leaf tip
        ]
        upper_pts: List[Tuple[float, float]] = []
        for p0, p1, p2, p3 in upper_segs:
            upper_pts.extend(_cubic_bezier(p0, p1, p2, p3, n=18))
        upper_pts.append((7.2, 0.0))
        lower_pts = [(x, -y) for x, y in reversed(upper_pts[1:-1])]
        return sg.Polygon(upper_pts + lower_pts).buffer(0.12, quad_segs=10)

    l_base = _single_leaf()
    l1 = sa.rotate(l_base, 142.0, origin=(0.0, 0.0))
    l2 = sa.rotate(l_base, -124.0, origin=(0.0, 0.0))
    leaves = so.unary_union([l1, l2])
    leaves = sa.scale(leaves, xfact=scale, yfact=scale, origin=(0.0, 0.0))
    leaves = sa.translate(leaves, xoff=cx, yoff=cy)

    # 3 crisp berries arranged in a tight festive triangle at the stem junction
    br = 1.28 * scale
    berries = so.unary_union([
        sg.Point(cx + 0.85 * scale, cy + 0.92 * scale).buffer(br, quad_segs=24),
        sg.Point(cx + 1.15 * scale, cy - 0.92 * scale).buffer(br, quad_segs=24),
        sg.Point(cx - 0.85 * scale, cy - 0.05 * scale).buffer(br, quad_segs=24),
    ])
    return leaves, berries


def build_heart(cx: float, cy: float, height: float = 4.6) -> sg.Polygon:
    """Clean plump geometric heart icon (prints super crisp on 0.4 mm nozzle)."""
    ts = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    xs = 16.0 * np.sin(ts) ** 3
    ys = 13.0 * np.cos(ts) - 5.0 * np.cos(2 * ts) - 2.0 * np.cos(3 * ts) - np.cos(4 * ts)
    poly = sg.Polygon(zip(xs, ys)).buffer(0)
    minx, miny, maxx, maxy = poly.bounds
    s = height / (maxy - miny)
    poly = sa.translate(poly, xoff=-0.5 * (minx + maxx), yoff=-0.5 * (miny + maxy))
    poly = sa.scale(poly, xfact=s, yfact=s, origin=(0.0, 0.0))
    return sa.translate(poly, xoff=cx, yoff=cy)


def build_sparkle_star(cx: float, cy: float, radius: float = 2.6, waist: float = 0.42) -> sg.Polygon:
    """Clean 4-point Apple/holiday sparkle star with printable rounded waist."""
    pts = []
    for i in range(8):
        ang = i * math.pi / 4.0
        r = radius if i % 2 == 0 else radius * waist
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return sg.Polygon(pts).buffer(0.18, quad_segs=10)


def build_apple_cash_arcs(
    card_inner: sg.Polygon,
    v_shift: float = 0.0,
    compact: bool = False,
) -> Tuple[sg.base.BaseGeometry, sg.base.BaseGeometry]:
    """
    Signature Apple Cash sweeping concentric wave arcs along the right flank,
    with silky rounded end-caps cleanly floating between the Holly and MERRY CHRISTMAS pill!
    """
    acx, acy = 55.5, (-2.5 + v_shift)
    green_arcs = []
    red_arcs = []
    if compact:
        specs = [
            (21.2, 1.65, 151.0, 177.0, "green"),
            (24.3, 1.70, 151.0, 178.0, "red"),
            (27.4, 1.50, 154.0, 179.0, "green"),
        ]
    else:
        specs = [
            (21.2, 1.70, 141.0, 178.0, "green"),
            (24.3, 1.75, 142.0, 179.0, "red"),
            (27.4, 1.55, 145.0, 180.0, "green"),
        ]
    for r, w, a0, a1, col in specs:
        angs = np.linspace(math.radians(a0), math.radians(a1), 48)
        line = sg.LineString([(acx + r * math.cos(a), acy + r * math.sin(a)) for a in angs])
        arc_poly = line.buffer(0.5 * w, cap_style=1, quad_segs=18).intersection(card_inner)
        if not arc_poly.is_empty:
            if col == "green":
                green_arcs.append(arc_poly)
            else:
                red_arcs.append(arc_poly)
    g_out = so.unary_union(green_arcs).buffer(0) if green_arcs else sg.Polygon()
    r_out = so.unary_union(red_arcs).buffer(0) if red_arcs else sg.Polygon()
    return g_out, r_out


# ---------------------------------------------------------------------------
# Full Front-Face Layout Composer (Upright 2D Front Coords u, v in mm)
# ---------------------------------------------------------------------------
def compose_card_2d(
    width: float = 95.0,
    height: float = 60.0,
    corner_r: float = 4.5,
    recipient_name: Optional[str] = None,
    amount: str = "$100",
    from_name: Optional[str] = "Dad",
    subtitle: str = "MERRY CHRISTMAS",
) -> Dict[str, sg.base.BaseGeometry]:
    """
    Returns exact, disjoint, union-complete 2D Shapely geometries for all 4 filament colors
    in upright front-view coordinates (u in [-W/2, +W/2], v in [-H/2, +H/2]).

    Automatically selects:
      - Sleek 1-row bottom bar for short sender names ("Dad", "Mom")
      - Spacious 2-row bottom block for wide senders ("Mom & Dad") or blank From: write-in (`from_name=""` or `None`)
    """
    arial_bold = r"C:\Windows\Fonts\arialbd.ttf"
    card_outline = rounded_rect(0.0, 0.0, width, height, corner_r, quad_segs=32)

    from_clean = (from_name or "").strip()
    two_row_bottom = (not from_clean) or (len(from_clean) > 6)

    # Inner safe border frame (2.3 mm inset from card edge, 1.05 mm stroke in Apple Cash Green)
    frame_outer = rounded_rect(0.0, 0.0, width - 4.6, height - 4.6, max(corner_r - 2.1, 1.2), quad_segs=28)
    frame_inner = rounded_rect(0.0, 0.0, width - 6.7, height - 6.7, max(corner_r - 3.1, 0.8), quad_segs=28)
    border_frame = frame_outer.difference(frame_inner)
    safe_interior = rounded_rect(0.0, 0.0, width - 9.2, height - 9.2, max(corner_r - 3.5, 0.6), quad_segs=24)

    white_items: List[sg.base.BaseGeometry] = []
    green_items: List[sg.base.BaseGeometry] = [border_frame]
    red_items: List[sg.base.BaseGeometry] = []
    black_knockouts: List[sg.base.BaseGeometry] = []

    # ------------------------------------------------------------------
    # 1. TOP-LEFT: Authentic White Apple Silhouette + "Cash"
    # ------------------------------------------------------------------
    top_baseline_y = 18.6 if two_row_bottom else 17.6
    apple_h = 6.9 if two_row_bottom else 7.5
    cash_h = 6.0 if two_row_bottom else 6.5

    apple_icon = build_apple_logo(cx=-37.4, cy=top_baseline_y + 0.49 * apple_h, total_height=apple_h)
    white_items.append(apple_icon)

    cash_poly, cash_b = build_text_poly("Cash", cap_height=cash_h, font_path=arial_bold, bold_dilate=0.04)
    cash_poly = sa.translate(cash_poly, xoff=-32.4, yoff=top_baseline_y)
    white_items.append(cash_poly)

    # ------------------------------------------------------------------
    # 2. TOP-RIGHT: Contactless NFC Waves (Green) + Festive Holly (Green + Red)
    # ------------------------------------------------------------------
    nfc_y = top_baseline_y + (2.95 if two_row_bottom else 3.25)
    nfc = build_nfc_waves(cx=17.5, cy=nfc_y, stroke=0.88 if two_row_bottom else 0.90, gap=0.90)
    green_items.append(nfc)

    holly_leaves, holly_berries = build_holly_cluster(
        cx=36.2, cy=(21.0 if two_row_bottom else 21.2), scale=(0.88 if two_row_bottom else 1.02)
    )
    holly_halo = so.unary_union([holly_leaves, holly_berries]).buffer(0.82, quad_segs=16)
    black_knockouts.append(holly_halo)
    green_items.append(holly_leaves)
    red_items.append(holly_berries)
    berry_sep = holly_berries.buffer(0.48, quad_segs=16)

    # ------------------------------------------------------------------
    # 3. HERO BAND: Bold "$100" (Green "$" + Crisp White "100")
    # ------------------------------------------------------------------
    hero_baseline_y = 3.2 if two_row_bottom else -0.3
    dollar_h = 11.8 if two_row_bottom else 13.2
    num_h = 12.9 if two_row_bottom else 14.4

    amt_str = amount.strip()
    if amt_str.startswith("$") and len(amt_str) > 1:
        dollar_p, db = build_text_poly("$", cap_height=dollar_h, font_path=arial_bold, bold_dilate=0.06)
        num_p, nb = build_text_poly(amt_str[1:], cap_height=num_h, font_path=arial_bold, bold_dilate=0.06)
        gap_dn = 1.5
        total_w = (db[2] - db[0]) + gap_dn + (nb[2] - nb[0])
        start_x = -0.5 * total_w - 4.2
        dollar_p = sa.translate(dollar_p, xoff=start_x, yoff=hero_baseline_y + 0.55)
        num_p = sa.translate(num_p, xoff=start_x + (db[2] - db[0]) + gap_dn, yoff=hero_baseline_y)
        green_items.append(dollar_p)
        white_items.append(num_p)
    else:
        amt_p, ab = build_text_poly(amt_str, cap_height=num_h, font_path=arial_bold, bold_dilate=0.06)
        start_x = -0.5 * (ab[2] - ab[0]) - 3.5
        white_items.append(sa.translate(amt_p, xoff=start_x, yoff=hero_baseline_y))

    # Sweeping Apple Cash concentric arcs on right flank
    arcs_g, arcs_r = build_apple_cash_arcs(
        safe_interior,
        v_shift=(4.0 if two_row_bottom else 0.0),
        compact=two_row_bottom,
    )
    if not arcs_g.is_empty:
        green_items.append(arcs_g)
    if not arcs_r.is_empty:
        red_items.append(arcs_r)

    # Crisp holiday sparkle stars balancing left of "$100"
    sp_dy = 3.2 if two_row_bottom else 0.0
    red_items.append(build_sparkle_star(cx=-35.8, cy=8.2 + sp_dy, radius=2.65 if two_row_bottom else 2.85, waist=0.38))
    green_items.append(build_sparkle_star(cx=-31.8, cy=2.6 + sp_dy, radius=1.75 if two_row_bottom else 1.85, waist=0.42))

    # ------------------------------------------------------------------
    # 4. FESTIVE SUB-BANNER: Holiday Red Pill + Crisp White "MERRY CHRISTMAS"
    # ------------------------------------------------------------------
    pill_cy = -3.4 if two_row_bottom else -8.4
    pill_h = 6.2 if two_row_bottom else 7.0
    sub_cap = 4.0 if two_row_bottom else 4.4
    sub_text = subtitle.strip().upper()
    sub_poly, sb = build_text_poly(sub_text, cap_height=sub_cap, font_path=arial_bold, bold_dilate=0.09)
    sub_w = sb[2] - sb[0]
    pill_w = max(sub_w + 11.0, 54.0)
    pill_w = min(pill_w, width - 14.0)
    if sub_w > pill_w - 8.0:
        sx_fit = (pill_w - 8.0) / sub_w
        sub_poly = sa.scale(sub_poly, xfact=sx_fit, yfact=1.0, origin=(0.0, 0.0))
        sb = sub_poly.bounds
        sub_w = sb[2] - sb[0]

    sub_cx = 0.5 * (sb[0] + sb[2])
    sub_cy = 0.5 * (sb[1] + sb[3])
    sub_poly = sa.translate(sub_poly, xoff=-sub_cx, yoff=pill_cy - sub_cy)

    red_pill = rounded_rect(0.0, pill_cy, pill_w, pill_h, 0.5 * pill_h, quad_segs=24)
    red_items.append(red_pill)
    pill_white_text = sub_poly

    # ------------------------------------------------------------------
    # 5. BOTTOM PERSONALIZATION ZONE
    # ------------------------------------------------------------------
    if not two_row_bottom:
        # Sleek 1-Row Layout ("To: [white strip]   From: Dad ♥" or "From: Mom ♥")
        row_baseline_y = -21.4
        row_mid_y = row_baseline_y + 2.35

        to_poly, tob = build_text_poly("To:", cap_height=4.6, font_path=arial_bold, bold_dilate=0.09)
        to_x0 = -40.6
        to_poly = sa.translate(to_poly, xoff=to_x0, yoff=row_baseline_y)
        white_items.append(to_poly)
        to_right = to_x0 + (tob[2] - tob[0])

        from_poly, fb = build_text_poly("From:", cap_height=4.6, font_path=arial_bold, bold_dilate=0.09)
        sender_poly, db2 = build_text_poly(from_clean, cap_height=5.0, font_path=arial_bold, bold_dilate=0.08)
        heart_h = 4.6
        heart_w = 4.9
        gap_fd = 1.8
        gap_dh = 1.5
        right_group_w = (fb[2] - fb[0]) + gap_fd + (db2[2] - db2[0]) + gap_dh + heart_w
        right_x0 = 40.6 - right_group_w

        from_poly = sa.translate(from_poly, xoff=right_x0, yoff=row_baseline_y)
        sender_x0 = right_x0 + (fb[2] - fb[0]) + gap_fd
        sender_poly = sa.translate(sender_poly, xoff=sender_x0, yoff=row_baseline_y)
        heart_cx = sender_x0 + (db2[2] - db2[0]) + gap_dh + 0.5 * heart_w
        heart_poly = build_heart(cx=heart_cx, cy=row_mid_y, height=heart_h)

        white_items.append(from_poly)
        white_items.append(sender_poly)
        red_items.append(heart_poly)

        strip_x0 = to_right + 2.2
        strip_x1 = right_x0 - 3.6
        strip_w = strip_x1 - strip_x0
        strip_cx = 0.5 * (strip_x0 + strip_x1)

        if recipient_name and recipient_name.strip():
            nm_poly, nmb = build_text_poly(recipient_name.strip(), cap_height=5.4, font_path=arial_bold, bold_dilate=0.06)
            nm_w = nmb[2] - nmb[0]
            if nm_w > strip_w:
                s_fit = strip_w / nm_w
                nm_poly = sa.scale(nm_poly, xfact=s_fit, yfact=s_fit, origin=(0.0, 0.0))
                nmb = nm_poly.bounds
            nm_poly = sa.translate(nm_poly, xoff=strip_x0 + 0.6, yoff=row_baseline_y)
            green_items.append(nm_poly)
            uline = rounded_rect(strip_cx, row_baseline_y - 1.35, strip_w, 0.90, 0.45, quad_segs=12)
            green_items.append(uline)
        else:
            write_strip = rounded_rect(strip_cx, row_mid_y, strip_w, 7.6, 2.2, quad_segs=20)
            white_items.append(write_strip)
    else:
        # Spacious 2-Row Layout:
        #   Row A (To):   "To:" + wide 67 mm flush white write-in strip (or printed name)
        #   Row B (From): Centered "From: Mom & Dad ♥"  OR  "From:" + wide flush white strip + ♥
        row_a_mid = -12.2
        row_a_base = row_a_mid - 2.25
        row_b_mid = -21.0
        row_b_base = row_b_mid - 2.25

        # Row A: "To:" + wide write-in strip
        to_poly, tob = build_text_poly("To:", cap_height=4.5, font_path=arial_bold, bold_dilate=0.09)
        to_x0 = -40.4
        to_poly = sa.translate(to_poly, xoff=to_x0, yoff=row_a_base)
        white_items.append(to_poly)
        strip_a_x0 = to_x0 + (tob[2] - tob[0]) + 2.4
        strip_a_x1 = 40.4
        strip_a_w = strip_a_x1 - strip_a_x0
        strip_a_cx = 0.5 * (strip_a_x0 + strip_a_x1)

        if recipient_name and recipient_name.strip():
            nm_poly, nmb = build_text_poly(recipient_name.strip(), cap_height=5.2, font_path=arial_bold, bold_dilate=0.06)
            nm_w = nmb[2] - nmb[0]
            if nm_w > strip_a_w:
                s_fit = strip_a_w / nm_w
                nm_poly = sa.scale(nm_poly, xfact=s_fit, yfact=s_fit, origin=(0.0, 0.0))
            nm_poly = sa.translate(nm_poly, xoff=strip_a_x0 + 1.0, yoff=row_a_base)
            green_items.append(nm_poly)
            green_items.append(rounded_rect(strip_a_cx, row_a_base - 1.25, strip_a_w, 0.85, 0.42, quad_segs=12))
        else:
            white_items.append(rounded_rect(strip_a_cx, row_a_mid, strip_a_w, 6.8, 2.0, quad_segs=20))

        # Row B: Either wide printed sender ("From: Mom & Dad ♥") OR blank From: write-in strip + ♥
        if from_clean:
            from_poly, fb = build_text_poly("From:", cap_height=4.5, font_path=arial_bold, bold_dilate=0.09)
            sender_poly, sb2 = build_text_poly(from_clean, cap_height=4.9, font_path=arial_bold, bold_dilate=0.08)
            heart_h = 4.6
            heart_w = 4.9
            gap_fd = 2.0
            gap_dh = 1.8
            grp_w = (fb[2] - fb[0]) + gap_fd + (sb2[2] - sb2[0]) + gap_dh + heart_w
            x_start = -0.5 * grp_w
            from_poly = sa.translate(from_poly, xoff=x_start, yoff=row_b_base)
            s_x0 = x_start + (fb[2] - fb[0]) + gap_fd
            sender_poly = sa.translate(sender_poly, xoff=s_x0, yoff=row_b_base)
            h_cx = s_x0 + (sb2[2] - sb2[0]) + gap_dh + 0.5 * heart_w
            white_items.append(from_poly)
            white_items.append(sender_poly)
            red_items.append(build_heart(cx=h_cx, cy=row_b_mid, height=heart_h))
        else:
            from_poly, fb = build_text_poly("From:", cap_height=4.5, font_path=arial_bold, bold_dilate=0.09)
            from_x0 = -40.4
            from_poly = sa.translate(from_poly, xoff=from_x0, yoff=row_b_base)
            white_items.append(from_poly)
            heart_h = 4.6
            heart_w = 4.9
            h_cx = 40.4 - 0.5 * heart_w
            red_items.append(build_heart(cx=h_cx, cy=row_b_mid, height=heart_h))
            sb_x0 = from_x0 + (fb[2] - fb[0]) + 2.4
            sb_x1 = h_cx - 0.5 * heart_w - 2.2
            white_items.append(rounded_rect(0.5 * (sb_x0 + sb_x1), row_b_mid, sb_x1 - sb_x0, 6.8, 2.0, quad_segs=20))

    # ------------------------------------------------------------------
    # 6. EXACT BOOLEAN COLOR PARTITIONING (0.0000 mm^3 overlap, 0.0000 mm gaps!)
    # ------------------------------------------------------------------
    # Priority order:
    #   1) White text inside the Red pill (pill_white_text) wins over Red
    #   2) Red berries & Red pill & Red heart & Red arcs win over Green
    #   3) Holly knockout removes border frame behind holly, while keeping holly leaves & berries intact
    #   4) White wins over remaining Green; Black fills exact complement inside card_outline
    u_white_raw = so.unary_union(white_items + [pill_white_text]).buffer(0)
    u_red_raw = so.unary_union(red_items).buffer(0)
    u_green_raw = so.unary_union(green_items).buffer(0)

    # Remove border frame under holly halo, then add back holly leaves cleanly
    border_cut = border_frame.difference(so.unary_union(black_knockouts))
    u_green_clean = so.unary_union([border_cut] + green_items[1:]).buffer(0)
    # Also carve clean 0.45 mm black separation ring around red holly berries on green leaves
    u_green_clean = u_green_clean.difference(berry_sep)

    # Exact disjoint partition clipped strictly inside card_outline
    p_white = u_white_raw.intersection(card_outline).buffer(0)
    p_red = u_red_raw.difference(p_white).intersection(card_outline).buffer(0)
    p_green = u_green_clean.difference(so.unary_union([p_white, p_red])).intersection(card_outline).buffer(0)
    p_colored = so.unary_union([p_white, p_green, p_red]).buffer(0)
    p_black_face = card_outline.difference(p_colored).buffer(0)

    # Smart Layer 4 Internal White Reflector Core (Z = 0.60 .. 0.80 mm)
    # Morphological close (+0.48 then -0.26 = net +0.22 mm lock-in flange) eliminates any
    # hairline pinch-points between adjacent glyphs while keeping the outer 2.2 mm rim pure Matte Black!
    reflector_clip = rounded_rect(0.0, 0.0, width - 4.4, height - 4.4, max(corner_r - 2.0, 1.0), quad_segs=24)
    p_white_reflector = (
        p_colored.buffer(0.48, quad_segs=12)
        .buffer(-0.26, quad_segs=12)
        .intersection(reflector_clip)
        .buffer(0)
    )
    p_black_layer4 = card_outline.difference(p_white_reflector).buffer(0)

    # Clean up tiny slivers (< 0.02 mm^2) just in case boolean clipping left microscopic dust
    def _clean_tiny(geom: sg.base.BaseGeometry, min_area: float = 0.02) -> sg.base.BaseGeometry:
        if geom.is_empty:
            return geom
        if isinstance(geom, sg.Polygon):
            return geom if geom.area >= min_area else sg.Polygon()
        if isinstance(geom, (sg.MultiPolygon, sg.GeometryCollection)):
            kept = [g for g in geom.geoms if isinstance(g, sg.Polygon) and g.area >= min_area]
            return so.unary_union(kept).buffer(0) if kept else sg.Polygon()
        return geom

    p_white = _clean_tiny(p_white)
    p_green = _clean_tiny(p_green)
    p_red = _clean_tiny(p_red)
    p_colored = so.unary_union([p_white, p_green, p_red]).buffer(0)
    p_black_face = card_outline.difference(p_colored).buffer(0)

    return {
        "card_outline": card_outline,
        "white_face": p_white,
        "green_face": p_green,
        "red_face": p_red,
        "black_face": p_black_face,
        "white_reflector": p_white_reflector,
        "black_layer4": p_black_layer4,
    }


# ---------------------------------------------------------------------------
# 2D Stroke-Width & Visual Proof Audit (0.05 mm/px)
# ---------------------------------------------------------------------------
def audit_and_render_2d_proof(
    layers_2d: Dict[str, sg.base.BaseGeometry],
    width: float,
    height: float,
    out_png: Path,
) -> Dict[str, float]:
    px_mm = 0.05  # 20 px per mm -> 1900 x 1200 crisp proof!
    pad_mm = 3.0
    gw = int(round((width + 2 * pad_mm) / px_mm))
    gh = int(round((height + 2 * pad_mm) / px_mm))
    x0 = -0.5 * width - pad_mm
    y0 = -0.5 * height - pad_mm

    def _to_px(coords):
        return [((x - x0) / px_mm, gh - 1 - (y - y0) / px_mm) for x, y in coords]

    def _raster_mask(geom: sg.base.BaseGeometry) -> np.ndarray:
        im = Image.new("L", (gw, gh), 0)
        dr = ImageDraw.Draw(im)
        polys = []
        if isinstance(geom, sg.Polygon):
            polys = [geom]
        elif isinstance(geom, (sg.MultiPolygon, sg.GeometryCollection)):
            polys = [g for g in geom.geoms if isinstance(g, sg.Polygon)]
        for p in polys:
            if p.is_empty:
                continue
            dr.polygon(_to_px(p.exterior.coords), fill=255)
            for hole in p.interiors:
                dr.polygon(_to_px(hole.coords), fill=0)
        return np.array(im) > 127

    m_card = _raster_mask(layers_2d["card_outline"])
    m_w = _raster_mask(layers_2d["white_face"])
    m_g = _raster_mask(layers_2d["green_face"])
    m_r = _raster_mask(layers_2d["red_face"])

    # Measure minimum median feature thickness (via Euclidean distance transform on local ridges)
    stats: Dict[str, float] = {}
    for name, mask in [("white", m_w), ("green", m_g), ("red", m_r)]:
        if not np.any(mask):
            stats[f"{name}_area_mm2"] = 0.0
            continue
        dt = ndimage.distance_transform_edt(mask) * px_mm
        lbl, n_cc = ndimage.label(mask)
        min_cc_thick = 999.0
        for cid in range(1, n_cc + 1):
            c_max_r = float(dt[lbl == cid].max())
            if c_max_r * 2.0 < min_cc_thick:
                min_cc_thick = c_max_r * 2.0
        stats[f"{name}_islands"] = float(n_cc)
        stats[f"{name}_min_feature_mm"] = round(min_cc_thick, 3)
        stats[f"{name}_area_mm2"] = round(float(mask.sum()) * px_mm * px_mm, 1)

    # Render crisp RGB preview (upright front face!)
    canvas = np.full((gh, gw, 3), (236, 238, 242), dtype=np.uint8)
    canvas[m_card] = (24, 24, 27)       # Matte Black
    canvas[m_w] = (245, 245, 247)       # Crisp White
    canvas[m_g] = (48, 209, 88)         # Apple Cash Green
    canvas[m_r] = (217, 38, 56)         # Holiday Red

    out_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(out_png)
    return stats


# ---------------------------------------------------------------------------
# 3D Watertight Manifold Extrusion (Face-Down on Z = 0, Mirrored X!)
# ---------------------------------------------------------------------------
def _shapely_to_cross_section(geom: sg.base.BaseGeometry) -> m3d.CrossSection:
    """Convert Shapely Polygon/MultiPolygon (already oriented CCW outer, CW holes) to manifold3d CrossSection."""
    if geom.is_empty:
        return m3d.CrossSection()
    polys = []
    if isinstance(geom, sg.Polygon):
        polys = [geom]
    elif isinstance(geom, (sg.MultiPolygon, sg.GeometryCollection)):
        polys = [g for g in geom.geoms if isinstance(g, sg.Polygon) and not g.is_empty]

    contours: List[List[Tuple[float, float]]] = []
    for p in polys:
        p = sg.polygon.orient(p, sign=1.0)  # CCW exterior, CW holes
        ext = list(p.exterior.coords)[:-1]
        if len(ext) >= 3:
            contours.append([(float(x), float(y)) for x, y in ext])
        for hole in p.interiors:
            hr = list(hole.coords)[:-1]
            if len(hr) >= 3:
                contours.append([(float(x), float(y)) for x, y in hr])
    if not contours:
        return m3d.CrossSection()
    return m3d.CrossSection(contours, m3d.FillRule.Positive)


def _extrude_slab(geom: sg.base.BaseGeometry, z0: float, z1: float) -> m3d.Manifold:
    if geom.is_empty or z1 <= z0:
        return m3d.Manifold()
    cs = _shapely_to_cross_section(geom)
    if cs.is_empty():
        return m3d.Manifold()
    m = m3d.Manifold.extrude(cs, z1 - z0, n_divisions=1)
    if abs(z0) > 1e-9:
        m = m.translate([0.0, 0.0, z0])
    return m


def _extrude_chamfered_top_slab(
    card_outline: sg.Polygon,
    z_start: float,
    z_chamfer_start: float,
    z_top: float,
    chamfer_xy: float = 0.40,
) -> m3d.Manifold:
    """Extrude solid matte-black backing from z_start -> z_top with crisp 45-deg back edge bevel."""
    lower = _extrude_slab(card_outline, z_start, z_chamfer_start)
    # Build smooth 45-deg chamfer loft using exact vertical frustum slices (4 micro-steps -> clean crisp bevel!)
    # Actually 1 linear loft between outer outline at z_chamfer_start and inset outline at z_top using hull/extrude!
    # In manifold3d, we can extrude card_outline with scale_top? No, scale_top scales uniformly rather than uniform XY offset.
    # Instead, build exact uniform-offset frustum mesh directly from the oriented exterior ring!
    p_bot = sg.polygon.orient(card_outline, sign=1.0)
    p_top = sg.polygon.orient(card_outline.buffer(-chamfer_xy, quad_segs=32), sign=1.0)

    # Sample both perimeter rings at matching normalized arc-length so triangles are 100% twist-free!
    n_pts = 256
    ext_b = p_bot.exterior
    ext_t = p_top.exterior
    # Start both rings at closest point to (+X, 0) for exact alignment
    def _sample_aligned(ring: sg.LinearRing, n: int) -> np.ndarray:
        coords = np.array(ring.coords[:-1], dtype=np.float64)
        # Find point closest to (+1000, 0)
        d2 = (coords[:, 0] - 1000.0) ** 2 + coords[:, 1] ** 2
        i0 = int(np.argmin(d2))
        ordered = np.vstack([coords[i0:], coords[:i0], coords[i0 : i0 + 1]])
        lr = sg.LineString(ordered)
        ts = np.linspace(0.0, lr.length, n, endpoint=False)
        pts = np.array([[lr.interpolate(t).x, lr.interpolate(t).y] for t in ts], dtype=np.float64)
        return pts

    vb_xy = _sample_aligned(ext_b, n_pts)
    vt_xy = _sample_aligned(ext_t, n_pts)

    verts = np.zeros((2 * n_pts + 2, 3), dtype=np.float64)
    verts[:n_pts, :2] = vb_xy
    verts[:n_pts, 2] = z_chamfer_start
    verts[n_pts : 2 * n_pts, :2] = vt_xy
    verts[n_pts : 2 * n_pts, 2] = z_top
    verts[2 * n_pts] = [0.0, 0.0, z_chamfer_start]
    verts[2 * n_pts + 1] = [0.0, 0.0, z_top]

    faces = []
    c_bot = 2 * n_pts
    c_top = 2 * n_pts + 1
    for i in range(n_pts):
        j = (i + 1) % n_pts
        # Side quad (CCW outward)
        faces.append([i, j, n_pts + j])
        faces.append([i, n_pts + j, n_pts + i])
        # Bottom cap (normal -Z)
        faces.append([c_bot, j, i])
        # Top cap (normal +Z)
        faces.append([c_top, n_pts + i, n_pts + j])

    chamfer_mesh = m3d.Mesh(
        vert_properties=verts.astype(np.float32),
        tri_verts=np.array(faces, dtype=np.uint32),
    )
    m_chamfer = m3d.Manifold(chamfer_mesh)
    assert m_chamfer.status() == m3d.Error.NoError and m_chamfer.volume() > 0, "Chamfer slab non-manifold!"
    return lower + m_chamfer


def manifold_to_trimesh(m: m3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    trimesh.repair.fix_normals(tm)
    return tm


def build_card_4color_meshes(
    layers_2d: Dict[str, sg.base.BaseGeometry],
    thickness: float = 2.40,
    inlay_z: float = 0.60,
    reflector_z: float = 0.80,
    chamfer_xy: float = 0.40,
) -> Dict[int, trimesh.Trimesh]:
    """
    Mirrors X (`x_bed = -u`, `y_bed = +v`) so the front artwork prints FACE-DOWN on Z=0
    (and reads 100% left-to-right when flipped off the PEI plate!).
    Returns `{slot_1based: trimesh.Trimesh}` for Slots 1..4, verified watertight & 0 clash!
    """
    def _mirror_x(g: sg.base.BaseGeometry) -> sg.base.BaseGeometry:
        return sa.scale(g, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0)).buffer(0)

    card_m = _mirror_x(layers_2d["card_outline"])
    w_face_m = _mirror_x(layers_2d["white_face"])
    g_face_m = _mirror_x(layers_2d["green_face"])
    r_face_m = _mirror_x(layers_2d["red_face"])
    k_face_m = _mirror_x(layers_2d["black_face"])
    w_refl_m = _mirror_x(layers_2d["white_reflector"])
    k_l4_m = _mirror_x(layers_2d["black_layer4"])

    # Slot 2: Apple Cash Green (Z = 0.00..0.60 flush face inlay)
    m_green = _extrude_slab(g_face_m, 0.0, inlay_z)

    # Slot 3: Holiday Red (Z = 0.00..0.60 flush face inlay)
    m_red = _extrude_slab(r_face_m, 0.0, inlay_z)

    # Slot 1: White (Z = 0.00..0.62 fused cleanly into Z = 0.60..0.80 reflector core, minus Green/Red)
    # Using a 0.02 mm internal fusion overlap avoids coplanar grazing seams at Z = 0.60!
    m_white = (_extrude_slab(w_face_m, 0.0, inlay_z + 0.02) + _extrude_slab(w_refl_m, inlay_z, reflector_z)) - (m_green + m_red)

    # Slot 4: Matte Black — exact boolean complement inside the pristine solid chamfered card!
    m_card_full = _extrude_chamfered_top_slab(
        card_m,
        z_start=0.0,
        z_chamfer_start=thickness - chamfer_xy,
        z_top=thickness,
        chamfer_xy=chamfer_xy,
    )
    m_black = m_card_full - (m_white + m_green + m_red)

    # Rigorous Manifold CAD Assertions:
    # 1) All 4 parts must be watertight positive-volume manifolds
    parts_m = {1: m_white, 2: m_green, 3: m_red, 4: m_black}
    tms: Dict[int, trimesh.Trimesh] = {}
    for slot, pm in parts_m.items():
        assert pm.status() == m3d.Error.NoError, f"Slot {slot} manifold status error: {pm.status()}"
        assert pm.volume() > 1.0, f"Slot {slot} empty volume!"
        tm_s = manifold_to_trimesh(pm)
        assert tm_s.is_watertight, f"Slot {slot} mesh is NOT watertight!"
        tms[slot] = tm_s

    # 2) Pairwise boolean intersection clash check == 0.0000 mm^3!
    for i in range(1, 5):
        for j in range(i + 1, 5):
            clash_v = (parts_m[i] ^ parts_m[j]).volume()
            assert clash_v < 1e-3, f"Inter-color clash between Slot {i} and Slot {j}: {clash_v:.4f} mm^3"

    # 3) Union of all 4 parts == 1 single unified watertight card shell with exact volume!
    m_union = m_white + m_green + m_red + m_black
    sum_v = sum(pm.volume() for pm in parts_m.values())
    union_v = m_union.volume()
    assert abs(sum_v - union_v) < 0.05, f"Volume mismatch sum={sum_v:.3f} vs union={union_v:.3f}"
    real_shells = [c for c in m_union.decompose() if abs(c.volume()) > 1e-3]
    union_islands = len(real_shells)
    assert union_islands == 1, f"Combined card has {union_islands} disconnected solid shells (expected 1)!"

    print(
        f"[CAD Verified] 4-Color Card Watertight Manifold OK | "
        f"Total Vol = {union_v:.1f} mm^3 | Inter-color clash = 0.0000 mm^3 | Combined shells = {union_islands}"
    )
    for slot, pm in parts_m.items():
        print(f"    Slot {slot} ({SLOTS[slot-1][1]:20s}): {pm.volume():7.1f} mm^3 | {pm.num_tri():6d} tris | watertight={tms[slot].is_watertight}")

    return tms


# ---------------------------------------------------------------------------
# Native 4-Color Multi-Plate Bambu Studio `.3mf` Packager (Zero Warnings!)
# ---------------------------------------------------------------------------
def _mesh_to_submodel_xml(tm: trimesh.Trimesh, obj_id: int) -> str:
    verts = tm.vertices
    faces = tm.faces
    v_lines = [f'     <vertex x="{v[0]:.6f}" y="{v[1]:.6f}" z="{v[2]:.6f}"/>' for v in verts]
    t_lines = [f'     <triangle v1="{int(f[0])}" v2="{int(f[1])}" v3="{int(f[2])}"/>' for f in faces]
    u_obj = str(uuid.uuid4())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        " <resources>\n"
        f'  <object id="{obj_id}" p:UUID="{u_obj}" type="model">\n'
        "   <mesh>\n"
        "    <vertices>\n"
        + "\n".join(v_lines)
        + "\n    </vertices>\n"
        "    <triangles>\n"
        + "\n".join(t_lines)
        + "\n    </triangles>\n"
        "   </mesh>\n"
        "  </object>\n"
        " </resources>\n"
        "</model>\n"
    )


def _load_4color_p2s_project_settings(plate_mode: str = "hologram", num_plates: int = 1) -> Tuple[bytes, str]:
    tpl = find_drive_root() / TEMPLATE_P2S_REL
    assert tpl.exists(), f"Missing verified P2S template: {tpl}"
    with zipfile.ZipFile(tpl, "r") as zr:
        p_raw = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    # Cleanly scale verified N=2 Bambu Studio P2S schema -> N=4 AMS slots!
    ps = dict(p_raw)
    for k, v in p_raw.items():
        if not isinstance(v, list):
            continue
        if len(v) == 2 and k not in FIXED_LEN2_KEYS:
            ps[k] = [v[0]] * 4
        elif len(v) == 6 and k not in FIXED_LEN6_KEYS:
            ps[k] = [v[0], v[1], v[2]] * 4

    ver = str(ps.get("version", "02.08.02.61"))
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"

    # Match official 0.20mm Standard @BBL P2S system preset so Bambu Studio GUI & MakerWorld
    # display 0.20 mm cleanly and never reset layer_height back to 0.16 mm!
    ps["print_settings_id"] = "0.20mm Standard @BBL P2S"
    ps["inherits"] = "0.20mm Standard @BBL P2S"

    is_holo = plate_mode.lower() == "hologram"
    ps["curr_bed_type"] = "High Temp Plate" if is_holo else "Textured PEI Plate"

    # Face-down multicolor crisp-text tuning for 0.4 mm nozzle on Bambu P2S!
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["initial_layer_line_width"] = "0.46" if is_holo else "0.42"
    ps["initial_layer_flow_ratio"] = "1.04" if is_holo else "1"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["only_one_wall_first_layer"] = "1"
    ps["wall_loops"] = "3"
    ps["bottom_shell_layers"] = "6"
    ps["top_shell_layers"] = "6"
    ps["sparse_infill_density"] = "25%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "0"
    ps["brim_type"] = "no_brim"
    ps["enable_prime_tower"] = "1"
    ps["prime_tower_width"] = "45"
    # CRITICAL: wipe_tower_x and wipe_tower_y MUST have 1 entry per plate!
    # (165.0, 205.0) places the 45 mm tower at X=[165..205], Y=[205..243.4]:
    # 35 mm clear of Plate 5's top cards (Y_max=170) and 12.6 mm clear of the rear bed edge!
    n_p = max(1, int(num_plates))
    ps["wipe_tower_x"] = ["165.0"] * n_p
    ps["wipe_tower_y"] = ["205.0"] * n_p

    # Extra-gentle Layer 1 speeds & acceleration for slick Hologram / Smooth PEO/PEY sheets!
    l1_spd = "20" if is_holo else "35"
    l1_inf = "35" if is_holo else "65"
    l1_acc = "300" if is_holo else "500"
    ps["initial_layer_speed"] = [l1_spd] * len(ps["initial_layer_speed"]) if isinstance(ps.get("initial_layer_speed"), list) else l1_spd
    ps["initial_layer_infill_speed"] = [l1_inf] * len(ps["initial_layer_infill_speed"]) if isinstance(ps.get("initial_layer_infill_speed"), list) else l1_inf
    if isinstance(ps.get("initial_layer_acceleration"), list):
        ps["initial_layer_acceleration"] = [l1_acc] * len(ps["initial_layer_acceleration"])

    # Bed temperatures: 65C on Smooth/Hologram sheets locks down tiny isolated dots like ":"!
    bed_t = "65" if is_holo else "60"
    for tk in ("hot_plate_temp", "hot_plate_temp_initial_layer", "textured_plate_temp", "textured_plate_temp_initial_layer"):
        if isinstance(ps.get(tk), list):
            ps[tk] = [bed_t] * len(ps[tk])

    # Exact 4-slot AMS colors (Light -> Dark!) + asymmetric Black->White flush matrix!
    colors = [c for _, _, c in SLOTS]
    ps["filament_colour"] = colors
    ps["filament_colour_type"] = ["1", "1", "1", "1"]
    ps["filament_settings_id"] = ["Bambu PLA Basic @BBL P2S"] * 4
    ps["nozzle_temperature"] = ["220"] * 12
    ps["nozzle_temperature_initial_layer"] = ["220"] * 12
    ps["flush_volumes_matrix"] = [
        "0", "220", "280", "160",
        "320", "0", "300", "180",
        "360", "280", "0", "180",
        "500", "360", "340", "0",
    ]
    ps["flush_volumes_vector"] = ["140"] * 8
    # CRITICAL: Populate different_settings_to_system ([process, fil1..4, printer]) so Bambu Studio GUI
    # & MakerWorld's cloud slicer NEVER discard our Hologram/Smooth PEI overrides back to system defaults!
    proc_diffs = ";".join([
        "bottom_shell_layers",
        "brim_type",
        "detect_thin_wall",
        "initial_layer_acceleration",
        "initial_layer_flow_ratio",
        "initial_layer_infill_speed",
        "initial_layer_line_width",
        "initial_layer_speed",
        "only_one_wall_first_layer",
        "prime_tower_width",
        "sparse_infill_density",
        "sparse_infill_pattern",
        "top_shell_layers",
        "wall_generator",
        "wall_loops",
    ])
    fil_diffs = "hot_plate_temp;hot_plate_temp_initial_layer;textured_plate_temp;textured_plate_temp_initial_layer"
    ps["different_settings_to_system"] = [proc_diffs, fil_diffs, fil_diffs, fil_diffs, fil_diffs, ""]

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def _render_2d_plate_thumb(
    cards_xy: List[Tuple[str, float, float, float, float]],
    plate_title: str,
    sz: int = 512,
) -> bytes:
    im = Image.new("RGBA", (sz, sz), (24, 27, 33, 255))
    dr = ImageDraw.Draw(im)
    pad = 22.0
    scale = (sz - 2.0 * pad) / BED_W
    bw_px = BED_W * scale
    ox = 0.5 * (sz - bw_px)
    oy = 0.5 * (sz - bw_px)
    dr.rectangle([ox, oy, ox + bw_px, oy + bw_px], fill=(32, 36, 44, 255), outline=(105, 118, 138, 255), width=2)
    for g in range(32, int(BED_W), 32):
        gx = ox + g * scale
        gy = oy + g * scale
        dr.line([(gx, oy), (gx, oy + bw_px)], fill=(44, 49, 60, 255), width=1)
        dr.line([(ox, gy), (ox + bw_px, gy)], fill=(44, 49, 60, 255), width=1)
    for lbl, cx, cy, cw, ch in cards_xy:
        x0 = ox + (cx - 0.5 * cw) * scale
        x1 = ox + (cx + 0.5 * cw) * scale
        y1 = (oy + bw_px) - (cy - 0.5 * ch) * scale
        y0 = (oy + bw_px) - (cy + 0.5 * ch) * scale
        dr.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(24, 24, 27, 255), outline=(48, 209, 88, 255), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def write_4color_multiplate_3mf(
    plates_cards: List[Tuple[str, List[Tuple[str, Dict[int, trimesh.Trimesh], float, float]]]],
    out_3mf: Path,
    title: str,
    card_w: float,
    card_h: float,
    plate_mode: str = "hologram",
) -> dict:
    """
    Writes a 100%-native Bambu Studio 4-Color AMS Multi-Plate `.3mf` where each card
    is a single unified `<object>` assembly with 4 `<component>` sub-parts assigned to
    Extruders 1..4, then normalizes & slice-verifies via `bambu-studio.exe`!
    """
    bambu_bin = Path(find_bambu_studio_exe() or r"C:\Program Files\Bambu Studio\bambu-studio.exe")
    assert bambu_bin.exists(), f"Bambu Studio CLI not found at {bambu_bin}"

    proj_bytes, bbl_ver = _load_4color_p2s_project_settings(plate_mode=plate_mode, num_plates=len(plates_cards))
    today_str = datetime.date.today().isoformat()

    # Sub-model files: one submodel per unique card mesh variant (holds its 4 color parts!)
    # To keep every assembly crystal-clean, give each card instance its own unique submodel object ids
    submodel_files: Dict[str, bytes] = {}
    main_resources: List[str] = []
    main_build_items: List[str] = []
    ms_objects: List[str] = []
    ms_plates: List[str] = []
    ms_assemble: List[str] = []
    plate_thumbs: Dict[int, bytes] = {}
    cut_objs: List[str] = []
    fil_seq: Dict[str, dict] = {}

    next_id = 1
    next_identify = 101
    sub_idx = 0

    # Bambu Studio lays out 1-4 plates on a 2-column grid and 5-9 plates on a 3-column grid!
    n_cols = 3 if len(plates_cards) >= 5 else 2
    for p_idx, (plate_name, card_placements) in enumerate(plates_cards, start=1):
        col = (p_idx - 1) % n_cols
        row = (p_idx - 1) // n_cols
        plate_ox = col * PLATE_PITCH
        plate_oy = -row * PLATE_PITCH

        plate_inst_xml = []
        thumb_items = []
        for card_label, meshes_by_slot, tx, ty in card_placements:
            sub_idx += 1
            sub_path = f"3D/Objects/card_{sub_idx}.model"
            # Build submodel containing all 4 slot meshes with distinct IDs
            sub_objs_xml = []
            part_entries = []
            comp_entries = []
            total_faces = 0

            for slot_num, slot_label, _hex in SLOTS:
                tm = meshes_by_slot[slot_num]
                part_id = next_id
                next_id += 1
                u_part = str(uuid.uuid4())
                n_f = len(tm.faces)
                total_faces += n_f

                verts = tm.vertices
                faces = tm.faces
                v_lines = "\n".join(f'     <vertex x="{v[0]:.6f}" y="{v[1]:.6f}" z="{v[2]:.6f}"/>' for v in verts)
                t_lines = "\n".join(
                    f'     <triangle v1="{int(f[0])}" v2="{int(f[1])}" v3="{int(f[2])}"/>' for f in faces
                )
                sub_objs_xml.append(
                    f'  <object id="{part_id}" p:UUID="{u_part}" type="model">\n'
                    "   <mesh>\n"
                    f"    <vertices>\n{v_lines}\n    </vertices>\n"
                    f"    <triangles>\n{t_lines}\n    </triangles>\n"
                    "   </mesh>\n"
                    "  </object>"
                )
                u_comp = str(uuid.uuid4())
                comp_entries.append(
                    f'    <component p:path="/{sub_path}" objectid="{part_id}" p:UUID="{u_comp}" '
                    'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
                )
                part_entries.append(
                    f'    <part id="{part_id}" subtype="normal_part" uuid="{u_part}">\n'
                    f'      <metadata key="name" value="{xml_escape(slot_label)}"/>\n'
                    f'      <metadata key="extruder" value="{slot_num}"/>\n'
                    '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                    f'      <mesh_stat face_count="{n_f}" edges_fixed="0" degenerate_facets="0" '
                    'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                    "    </part>"
                )

            sub_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                " <resources>\n"
                + "\n".join(sub_objs_xml)
                + "\n </resources>\n</model>\n"
            )
            submodel_files[sub_path] = sub_xml.encode("utf-8")

            asm_id = next_id
            next_id += 1
            u_asm = str(uuid.uuid4())
            u_item = str(uuid.uuid4())
            main_resources.append(
                f'  <object id="{asm_id}" p:UUID="{u_asm}" type="model">\n'
                "   <components>\n"
                + "\n".join(comp_entries)
                + "\n   </components>\n"
                "  </object>"
            )

            wx = plate_ox + tx
            wy = plate_oy + ty
            main_build_items.append(
                f'  <item objectid="{asm_id}" p:UUID="{u_item}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} 0.0000" printable="1"/>'
            )

            ms_objects.append(
                f'  <object id="{asm_id}">\n'
                f'    <metadata key="name" value="{xml_escape(card_label)}"/>\n'
                '    <metadata key="extruder" value="4"/>\n'
                f'    <metadata face_count="{total_faces}"/>\n'
                + "\n".join(part_entries)
                + "\n  </object>"
            )

            plate_inst_xml.append(
                "    <model_instance>\n"
                f'      <metadata key="object_id" value="{asm_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{next_identify}"/>\n'
                "    </model_instance>"
            )
            next_identify += 1
            ms_assemble.append(
                f'   <assemble_item object_id="{asm_id}" instance_id="0" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} 0" offset="0 0 0" />'
            )
            cut_objs.append(
                f' <object id="{asm_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>'
            )
            thumb_items.append((card_label, tx, ty, card_w, card_h))

        # First-layer filament order: 1 (White) -> 2 (Green) -> 3 (Red) -> 4 (Black)
        fil_seq[f"plate_{p_idx}"] = {
            "nozzle_sequence": [],
            "optimal_assignment": [],
            "sequence": [],
        }

        ms_plates.append(
            "  <plate>\n"
            f'    <metadata key="plater_id" value="{p_idx}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(plate_name)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            f'    <metadata key="thumbnail_file" value="Metadata/plate_{p_idx}.png"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_inst_xml)
            + "\n  </plate>"
        )
        plate_thumbs[p_idx] = _render_2d_plate_thumb(thumb_items, plate_name)

    rels_sub = []
    for i, sp in enumerate(sorted(submodel_files.keys()), start=1):
        rels_sub.append(
            f' <Relationship Target="/{sp}" Id="rel-{i}" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
    model_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(rels_sub)
        + "\n</Relationships>\n"
    )

    main_model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(title)}</metadata>\n'
        " <resources>\n"
        + "\n".join(main_resources)
        + "\n </resources>\n"
        f' <build p:UUID="{uuid.uuid4()}">\n'
        + "\n".join(main_build_items)
        + "\n </build>\n"
        "</model>\n"
    )

    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objects)
        + "\n"
        + "\n".join(ms_plates)
        + "\n  <assemble>\n"
        + "\n".join(ms_assemble)
        + "\n  </assemble>\n</config>\n"
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        ' <Default Extension="json" ContentType="application/json"/>\n'
        ' <Default Extension="xml" ContentType="text/xml"/>\n'
        "</Types>\n"
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" '
        'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
        "</Relationships>\n"
    )

    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        "  </header>\n</config>\n"
    )

    cut_info_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_objs) + "\n</objects>\n"

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        raw_3mf = tdir / "raw_stage.3mf"
        with zipfile.ZipFile(raw_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            zout.writestr("[Content_Types].xml", content_types_xml)
            zout.writestr("_rels/.rels", root_rels_xml)
            zout.writestr("3D/3dmodel.model", main_model_xml)
            zout.writestr("3D/_rels/3dmodel.model.rels", model_rels_xml)
            for sp, sb in submodel_files.items():
                zout.writestr(sp, sb)
            zout.writestr("Metadata/project_settings.config", proj_bytes)
            zout.writestr("Metadata/model_settings.config", model_settings_xml)
            zout.writestr("Metadata/slice_info.config", slice_info_xml)
            zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq))
            zout.writestr("Metadata/cut_information.xml", cut_info_xml)
            for pid, png_bytes in plate_thumbs.items():
                zout.writestr(f"Metadata/plate_{pid}.png", png_bytes)

        # Step A: Normalize & verify through real Bambu Studio CLI (--export-3mf)
        norm_3mf = tdir / "normalized.3mf"
        res_exp = subprocess.run(
            [str(bambu_bin), "--export-3mf", str(norm_3mf), str(raw_3mf)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if res_exp.returncode != 0 or not norm_3mf.exists():
            raise RuntimeError(f"Bambu Studio --export-3mf failed ({res_exp.returncode}):\n{res_exp.stderr}\n{res_exp.stdout}")

        # Verify all 4 extruders survived Bambu Studio normalization!
        with zipfile.ZipFile(norm_3mf, "r") as zv:
            ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            for slot_num in (1, 2, 3, 4):
                assert f'key="extruder" value="{slot_num}"' in ms_txt, f"Extruder {slot_num} missing after Bambu export!"

        # Inject crisp plate thumbnails if stripped
        with zipfile.ZipFile(norm_3mf, "r") as zin, zipfile.ZipFile(
            out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            existing = set(zin.namelist())
            for item in zin.infolist():
                zout.writestr(item, zin.read(item.filename))
            for pid, png_bytes in plate_thumbs.items():
                key = f"Metadata/plate_{pid}.png"
                if key not in existing:
                    zout.writestr(key, png_bytes)

        # Step B: Real CLI Slicing (--slice 0) to get exact print times, grams & swap count!
        slice_dir = tdir / "sliced"
        slice_dir.mkdir()
        res_sl = subprocess.run(
            [str(bambu_bin), "--slice", "0", "--outputdir", str(slice_dir), str(out_3mf)],
            capture_output=True,
            text=True,
            timeout=90,
        )
        slice_report: dict = {"returncode": res_sl.returncode, "plates": []}
        if res_sl.returncode == 0:
            # Parse slice_info.config inside output or gcode headers!
            gcodes = sorted(slice_dir.glob("*.gcode"))
            for gc in gcodes:
                head = gc.read_text(encoding="utf-8", errors="ignore")
                import re
                m_time = re.search(r"total estimated time:\s*([^\n;]+)", head)
                m_g = re.search(r"total filament weight \[g\]\s*:\s*([^\n]+)", head)
                m_ch = re.search(r"total filament change\s*:\s*(\d+)", head)
                slice_report["plates"].append({
                    "gcode": gc.name,
                    "time": m_time.group(1).strip() if m_time else "unknown",
                    "filament_g": m_g.group(1).strip() if m_g else "unknown",
                    "filament_changes": int(m_ch.group(1)) if m_ch else -1,
                })
        else:
            slice_report["stderr"] = res_sl.stderr[-800:]
            slice_report["stdout"] = res_sl.stdout[-800:]

    print(f"[Bambu CLI Verified] Exported native 4-color .3mf -> {out_3mf} ({out_3mf.stat().st_size / 1024:.1f} KB)")
    print(f"[Bambu CLI Slice] {json.dumps(slice_report, indent=2)}")
    return slice_report


# ---------------------------------------------------------------------------
# Blender 5.2 Photorealistic 4-View Studio Render (From Actual 3D Meshes!)
# ---------------------------------------------------------------------------
BLENDER_RENDER_SNIPPET = r"""
import bpy, json, math, sys
from pathlib import Path

cfg = json.loads(Path(sys.argv[sys.argv.index("--cfg") + 1]).read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.92, 0.93, 0.95, 1.0)
    bg.inputs[1].default_value = 0.85

def make_mat(name, rgba, rough=0.35, spec=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = rgba
        bs.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bs.inputs:
            bs.inputs["Specular IOR Level"].default_value = spec
    return m

# Linear-adjusted sRGB filament colors
mats = {
    "1": make_mat("CrispWhite", (0.94, 0.94, 0.96, 1.0), rough=0.32),
    "2": make_mat("AppleCashGreen", (0.032, 0.62, 0.095, 1.0), rough=0.30),
    "3": make_mat("HolidayRed", (0.68, 0.022, 0.040, 1.0), rough=0.30),
    "4": make_mat("MatteBlack", (0.014, 0.015, 0.018, 1.0), rough=0.42, spec=0.35),
}

# Import the 4 STL parts (currently face-down at Z=0!)
base_objs = []
for slot_s, stl_p in cfg["stls"].items():
    bpy.ops.wm.stl_import(filepath=stl_p)
    ob = bpy.context.active_object
    ob.name = f"Slot_{slot_s}"
    ob.data.materials.clear()
    ob.data.materials.append(mats[slot_s])
    base_objs.append(ob)

def clone_group(loc_xyz, rot_deg_xyz):
    rx, ry, rz = [math.radians(a) for a in rot_deg_xyz]
    out = []
    for src in base_objs:
        c = src.copy()
        c.data = src.data.copy()
        c.hide_render = False
        c.hide_viewport = False
        scene.collection.objects.link(c)
        c.location = loc_xyz
        c.rotation_euler = (rx, ry, rz)
        out.append(c)
    return out

# Hide original base objects cleanly (so ortho camera never sees them!)
for o in base_objs:
    o.hide_render = True
    o.hide_viewport = True

# Lights
for nm, en, rot in [
    ("Key", 2.8, (28, -18, 18)),
    ("Fill", 1.3, (48, 32, -28)),
    ("Rim", 1.2, (-35, 10, 170)),
]:
    ld = bpy.data.lights.new(nm, "SUN")
    ld.energy = en
    lo = bpy.data.objects.new(nm, ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = tuple(math.radians(a) for a in rot)

cd = bpy.data.cameras.new("Cam")
cd.type = "ORTHO"
cm = bpy.data.objects.new("Cam", cd)
scene.collection.objects.link(cm)
scene.camera = cm

# 1) Hero Front Render (flipped 180 deg around Y -> face UP, reads Left-to-Right!)
hero_clones = clone_group((0.0, 0.0, 2.4), (0.0, 180.0, 0.0))
scene.render.resolution_x = 1800
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 95
cd.ortho_scale = 112.0
cm.location = (0.0, 0.0, 160.0)
cm.rotation_euler = (0.0, 0.0, 0.0)
scene.render.filepath = cfg["out_hero"]
bpy.ops.render.render(write_still=True)

for c in hero_clones:
    bpy.data.objects.remove(c, do_unlink=True)

# 2) 3-View Verification Sheet: Front Upright | 3/4 Luxury Angle | Back Matte Black + Chamfer
clone_group((-112.0, 0.0, 2.4), (0.0, 180.0, 0.0))        # Left: Front Upright
clone_group((0.0, -2.0, 2.4), (24.0, 158.0, 10.0))        # Center: 3/4 Oblique Angle
clone_group((112.0, 0.0, 0.0), (0.0, 0.0, 0.0))           # Right: Back Face (as printed top)

scene.render.resolution_x = 2400
scene.render.resolution_y = 900
cd.ortho_scale = 345.0
cm.location = (0.0, 0.0, 220.0)
cm.rotation_euler = (0.0, 0.0, 0.0)
scene.render.filepath = cfg["out_3view"]
bpy.ops.render.render(write_still=True)
"""


def render_blender_previews(
    stls_by_slot: Dict[int, Path],
    out_hero: Path,
    out_3view: Path,
) -> None:
    blender_exe = find_blender_exe()
    assert blender_exe, "Blender executable not found!"
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        script_p = tdir / "render_card.py"
        script_p.write_text(BLENDER_RENDER_SNIPPET, encoding="utf-8")
        cfg_p = tdir / "cfg.json"
        cfg_p.write_text(
            json.dumps({
                "stls": {str(k): str(v) for k, v in stls_by_slot.items()},
                "out_hero": str(out_hero),
                "out_3view": str(out_3view),
            }),
            encoding="utf-8",
        )
        subprocess.run(
            [str(blender_exe), "-b", "--factory-startup", "--python", str(script_p), "--", "--cfg", str(cfg_p)],
            check=True,
            capture_output=True,
            text=True,
        )
    print(f"[Blender Render] Hero -> {out_hero.name} | 3-View -> {out_3view.name}")


# ---------------------------------------------------------------------------
# Main CLI Entry Point
# ---------------------------------------------------------------------------
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Generate 4-Color Apple Cash $100 Holiday Gift Card (.3mf + STLs)")
    ap.add_argument("--names", default="", help="Comma-separated daughter names (e.g. 'Emma,Sophia'). Omit for blank Sharpie write-in strip.")
    ap.add_argument("--amount", default="$100", help="Gift amount text (default: '$100')")
    ap.add_argument(
        "--from-name",
        default="ALL",
        help="Sender name ('Dad', 'Mom', 'Mom & Dad', '' for blank From strip, or 'ALL' for the complete 4-plate holiday pack!)",
    )
    ap.add_argument("--subtitle", default="MERRY CHRISTMAS", help="Festive pill banner text")
    ap.add_argument("--width", type=float, default=95.0, help="Card width mm (default: 95.0)")
    ap.add_argument("--height", type=float, default=60.0, help="Card height mm (default: 60.0)")
    ap.add_argument("--thickness", type=float, default=2.40, help="Card thickness mm (default: 2.40)")
    ap.add_argument("--plate-mode", choices=["hologram", "textured"], default="hologram", help="hologram=Smooth PEI 65C 20mm/s L1; textured=Textured PEI 60C 35mm/s")
    ap.add_argument("--skip-render", action="store_true", help="Skip Blender preview renders")
    args = ap.parse_args(argv)

    drive_root = find_drive_root()
    out_dir = drive_root / "_Labs" / "apple_cash_gift_card"
    stl_dir = out_dir / "stls"
    out_dir.mkdir(parents=True, exist_ok=True)
    stl_dir.mkdir(parents=True, exist_ok=True)

    names = [n.strip() for n in args.names.split(",") if n.strip()]
    amt_tag = args.amount.replace("$", "").replace(" ", "")

    if not names and args.from_name.strip().upper() == "ALL":
        # Complete 5-Plate Holiday Gift Card Pack (all with blank white write-in "To:" strip!):
        #   Plate 1: 1x From: Mom & Dad ♥
        #   Plate 2: 1x From: Dad ♥
        #   Plate 3: 1x From: Mom ♥
        #   Plate 4: 1x Double Blank (To: & From:)
        #   Plate 5: All 4 Cards Together (2x2 grid on one 256x256 P2S plate!)
        variants = [
            ("Mom_And_Dad", "Mom & Dad", f"Plate 1 - 1x From Mom & Dad ({args.amount})"),
            ("Dad", "Dad", f"Plate 2 - 1x From Dad ({args.amount})"),
            ("Mom", "Mom", f"Plate 3 - 1x From Mom ({args.amount})"),
            ("Blank_To_From", "", f"Plate 4 - 1x Double Blank To & From ({args.amount})"),
        ]
        print("[Build] Mode: Complete 5-Plate Holiday Pack (4 Single Plates + Plate 5 All-4 Combo)")
        plates_spec = []
        preview_imgs: List[Path] = []
        all_variant_stls: Dict[str, Dict[int, Path]] = {}
        all_variant_meshes: Dict[str, Dict[int, trimesh.Trimesh]] = {}

        for tag, sender, plate_title in variants:
            layers_2d = compose_card_2d(
                width=args.width,
                height=args.height,
                recipient_name=None,
                amount=args.amount,
                from_name=sender,
                subtitle=args.subtitle,
            )
            bp_png = out_dir / f"01_Blueprint_{tag}.png"
            stats = audit_and_render_2d_proof(layers_2d, args.width, args.height, bp_png)
            preview_imgs.append(bp_png)
            print(f"[2D Feature Audit: {tag:14s}] {json.dumps(stats)}")
            meshes = build_card_4color_meshes(layers_2d, thickness=args.thickness)
            all_variant_meshes[tag] = meshes

            v_stls: Dict[int, Path] = {}
            for slot_num, slot_label, _hex in SLOTS:
                p_stl = stl_dir / f"AppleCash_{amt_tag}_{tag}_{slot_label}.stl"
                meshes[slot_num].export(p_stl)
                v_stls[slot_num] = p_stl
            all_variant_stls[tag] = v_stls

            # Single centered card on its own plate
            plates_spec.append(
                (
                    plate_title,
                    [
                        (f"AppleCash_{amt_tag}_{tag}", meshes, 128.0, 128.0),
                    ],
                )
            )

        # Plate 5: All 4 Cards Together in a clean 2x2 grid (Y=[36..170] leaves massive 86 mm rear strip Y=[170..256] for wipe tower!)
        plates_spec.append(
            (
                f"Plate 5 - All 4 Cards Pack ({args.amount})",
                [
                    (f"AppleCash_{amt_tag}_Mom_And_Dad_All4", all_variant_meshes["Mom_And_Dad"], 74.0, 66.0),
                    (f"AppleCash_{amt_tag}_Dad_All4", all_variant_meshes["Dad"], 182.0, 66.0),
                    (f"AppleCash_{amt_tag}_Mom_All4", all_variant_meshes["Mom"], 74.0, 140.0),
                    (f"AppleCash_{amt_tag}_Blank_To_From_All4", all_variant_meshes["Blank_To_From"], 182.0, 140.0),
                ],
            )
        )

        # Composite crisp 2x2 Contact Sheet of all 4 front designs!
        ims = [Image.open(p) for p in preview_imgs]
        w0, h0 = ims[0].size
        pad = 40
        grid = Image.new("RGB", (2 * w0 + 3 * pad, 2 * h0 + 3 * pad), (236, 238, 242))
        grid.paste(ims[0], (pad, pad))
        grid.paste(ims[1], (2 * pad + w0, pad))
        grid.paste(ims[2], (pad, 2 * pad + h0))
        grid.paste(ims[3], (2 * pad + w0, 2 * pad + h0))
        grid.thumbnail((2200, 1500), Image.Resampling.LANCZOS)
        grid.save(out_dir / "01_All_4_Variants_Preview_Grid.jpg", quality=95)

        suffix = "Hologram_SmoothPEI" if args.plate_mode == "hologram" else "TexturedPEI"
        out_3mf = out_dir / f"AppleCash_{amt_tag}_Holiday_GiftCard_5Plate_{suffix}_4Color_AMS.3mf"
        title = f"Apple Cash {args.amount} Holiday Gift Card 5-Plate ({suffix})"
        slice_info = write_4color_multiplate_3mf(plates_spec, out_3mf, title, args.width, args.height, plate_mode=args.plate_mode)

        if not args.skip_render:
            # Render 3D Heroes for Mom & Dad, Mom, Dad, and Blank!
            for tag in ("Mom_And_Dad", "Mom", "Dad", "Blank_To_From"):
                render_blender_previews(
                    all_variant_stls[tag],
                    out_dir / f"02_Hero_3D_{tag}.jpg",
                    out_dir / f"03_3View_3D_{tag}.jpg",
                )
            # Combine all 4 3D Hero renders into a single sleek 2x2 studio sheet!
            h_ims = [Image.open(out_dir / f"02_Hero_3D_{t}.jpg") for t in ("Mom_And_Dad", "Dad", "Mom", "Blank_To_From")]
            hw, hh = h_ims[0].size
            h_grid = Image.new("RGB", (2 * hw, 2 * hh), (235, 237, 240))
            h_grid.paste(h_ims[0], (0, 0))
            h_grid.paste(h_ims[1], (hw, 0))
            h_grid.paste(h_ims[2], (0, hh))
            h_grid.paste(h_ims[3], (hw, hh))
            h_grid.thumbnail((2200, 1500), Image.Resampling.LANCZOS)
            h_grid.save(out_dir / "02_All_4_Variants_3D_Hero_Grid.jpg", quality=95)

        (out_dir / "build_summary.json").write_text(
            json.dumps({"out_3mf": str(out_3mf), "slice_info": slice_info, "slots": SLOTS}, indent=2),
            encoding="utf-8",
        )
        print(f"\n[DONE] Ready on Google Drive: {out_dir}")
        return 0

    if not names:
        sender = args.from_name.strip()
        sender_tag = "".join(c if c.isalnum() else "_" for c in sender) or "Blank"
        print(f"[Build] Mode: Single Variant Blank Write-In (From: {sender or 'Blank'})")
        layers_2d = compose_card_2d(
            width=args.width,
            height=args.height,
            recipient_name=None,
            amount=args.amount,
            from_name=sender,
            subtitle=args.subtitle,
        )
        stats = audit_and_render_2d_proof(layers_2d, args.width, args.height, out_dir / f"01_Blueprint_{sender_tag}.png")
        print(f"[2D Feature Audit] {json.dumps(stats)}")
        meshes = build_card_4color_meshes(layers_2d, thickness=args.thickness)

        stls_by_slot: Dict[int, Path] = {}
        for slot_num, slot_label, _hex in SLOTS:
            p_stl = stl_dir / f"AppleCash_{amt_tag}_{sender_tag}_{slot_label}.stl"
            meshes[slot_num].export(p_stl)
            stls_by_slot[slot_num] = p_stl

        plates_spec = [
            (
                f"Plate 1 - 2x Apple Cash {args.amount} ({sender or 'Blank'})",
                [
                    (f"AppleCash_{amt_tag}_{sender_tag}_Card_1", meshes, 128.0, 86.0),
                    (f"AppleCash_{amt_tag}_{sender_tag}_Card_2", meshes, 128.0, 166.0),
                ],
            ),
            (
                f"Plate 2 - 1x Apple Cash {args.amount} ({sender or 'Blank'})",
                [
                    (f"AppleCash_{amt_tag}_{sender_tag}_Card_Single", meshes, 128.0, 128.0),
                ],
            ),
        ]
        out_3mf = out_dir / f"AppleCash_{amt_tag}_{sender_tag}_Holiday_GiftCard_4Color_AMS.3mf"
        title = f"Apple Cash {args.amount} Holiday Gift Card ({sender or 'Blank'})"
    else:
        sender = "Dad" if args.from_name.strip().upper() == "ALL" else args.from_name.strip()
        print(f"[Build] Mode: Personalized cards for {names} (From: {sender or 'Blank'})")
        plate1_cards = []
        first_stls: Dict[int, Path] = {}
        coords_map = {
            1: [(128.0, 128.0)],
            2: [(128.0, 86.0), (128.0, 166.0)],
            3: [(72.0, 86.0), (184.0, 86.0), (128.0, 166.0)],
            4: [(72.0, 86.0), (184.0, 86.0), (72.0, 166.0), (184.0, 166.0)],
        }
        coords = coords_map.get(len(names)) or [(128.0, 86.0 + 75.0 * i) for i in range(len(names))]
        for idx, (nm, (cx, cy)) in enumerate(zip(names, coords)):
            safe_nm = "".join(c if c.isalnum() else "_" for c in nm)
            layers_2d = compose_card_2d(
                width=args.width,
                height=args.height,
                recipient_name=nm,
                amount=args.amount,
                from_name=sender,
                subtitle=args.subtitle,
            )
            stats = audit_and_render_2d_proof(
                layers_2d, args.width, args.height, out_dir / f"01_Blueprint_{safe_nm}.png"
            )
            print(f"[2D Feature Audit: {nm}] {json.dumps(stats)}")
            meshes = build_card_4color_meshes(layers_2d, thickness=args.thickness)
            for slot_num, slot_label, _hex in SLOTS:
                p_stl = stl_dir / f"AppleCash_{amt_tag}_{safe_nm}_{slot_label}.stl"
                meshes[slot_num].export(p_stl)
                if idx == 0:
                    first_stls[slot_num] = p_stl
            plate1_cards.append((f"AppleCash_{amt_tag}_{safe_nm}", meshes, cx, cy))

        stls_by_slot = first_stls
        plates_spec = [(f"Plate 1 - Personalized Apple Cash {args.amount} Cards", plate1_cards)]
        tag = "_".join("".join(c for c in n if c.isalnum()) for n in names)
        out_3mf = out_dir / f"AppleCash_{amt_tag}_Holiday_GiftCard_{tag}_4Color_AMS.3mf"
        title = f"Apple Cash {args.amount} Holiday Gift Cards ({', '.join(names)})"

    slice_info = write_4color_multiplate_3mf(plates_spec, out_3mf, title, args.width, args.height)

    if not args.skip_render:
        render_blender_previews(
            stls_by_slot,
            out_dir / "02_Hero_Front_3D_Render.jpg",
            out_dir / "03_3View_Front_Angle_Back_Render.jpg",
        )

    (out_dir / "build_summary.json").write_text(
        json.dumps({"out_3mf": str(out_3mf), "slice_info": slice_info, "slots": SLOTS}, indent=2),
        encoding="utf-8",
    )
    print(f"\n[DONE] Ready on Google Drive: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
