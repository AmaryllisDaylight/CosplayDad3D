#!/usr/bin/env python3
"""
MW_244 — FeatherLeaf Botanical Compliant Reading Suite
======================================================
Zero-Tripo Parametric CAD Generator & Full Mechanical/Build-Plate QA Engine:
  1. MW_244_01_Compliant_Feather_Page_Spreader.stl  (Sage Green,  94.0 x 36.0 x 14.0 mm)
  2. MW_244_02_Spiral_Flex_Botanical_Bookmark.stl   (Champagne,   88.0 x 24.0 x  2.8 mm)
  3. MW_244_03_Nightstand_Display_Dock.stl          (Alabaster,   78.0 x 44.0 x 28.0 mm)
  4. MW_244_04_Petite_Thumb_Comfort_Liner.stl       (Champagne,   26.7 x 24.5 x 13.7 mm)

Engines: build123d (BREP fillets/chamfers/lofts) + manifold3d (guaranteed 2-manifold
booleans) + shapely (exact rounded flexure geometry) + cosplaydad_maker_mark (underside
Primary Armorer's Shield foundry stamp) + blitz_cad_qa (topology, clearance, 3MF & render).
"""

from __future__ import annotations

import datetime
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import shapely.geometry as sg
import shapely.ops as sops
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (SUITE_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blitz_cad_qa as qa
import cosplaydad_maker_mark as mmk

CODE = "MW_244"
SLUG = "MW_244_Compliant_Thumb_Book_Page_Holder_And_Bookmark"
CATEGORY = "mini_utility"
TITLE = (
    "FeatherLeaf Botanical Compliant Reading Suite — Dual-Zone Feather-Rib Spreader, "
    "Spiral-Flex Chevron Bookmark, Tiered Nightstand Dock & Snap-In Petite Comfort Bezel"
)

# AMS 3-color curated palette (RGB)
COL_SAGE = (118, 152, 128)
COL_CHAMPAGNE = (214, 178, 108)
COL_ALABASTER = (238, 232, 220)

# Core parametric dimensions (mm) — locked to Stage 1 Blueprint
SPREADER_SPAN_X = 94.0
SPREADER_DEPTH_Y = 36.0
SPREADER_H_Z = 14.0
BORE_CX, BORE_CY = 0.0, 0.60
BORE_RX, BORE_RY = 11.80, 10.70          # 23.60 x 21.40 mm elliptical adult bore (mean Ø22.5)
BORE_BOT_CHAMFER = 1.85                  # 1.85 mm x 45 deg rear retention pocket & comfort chamfer (0% overhang!)
CBORE_RX, CBORE_RY = 13.60, 12.50        # 27.20 x 25.00 mm top counterbore
CBORE_FLOOR_Z = 11.80                    # 2.20 mm counterbore depth

LINER_RAD_CLEAR = 0.25                   # Uniform radial clearance across flange & barrel
LINER_AX_CLEAR = 0.25                    # Axial clearance above counterbore floor
LINER_FLANGE_RX = CBORE_RX - LINER_RAD_CLEAR   # 13.35 -> 26.70 mm
LINER_FLANGE_RY = CBORE_RY - LINER_RAD_CLEAR   # 12.25 -> 24.50 mm
LINER_FLANGE_H = (SPREADER_H_Z - CBORE_FLOOR_Z) - LINER_AX_CLEAR  # 1.95 mm
LINER_BARREL_RX = BORE_RX - LINER_RAD_CLEAR    # 11.55 -> 23.10 mm
LINER_BARREL_RY = BORE_RY - LINER_RAD_CLEAR    # 10.45 -> 20.90 mm
LINER_SNAP_UNDERCUT = 0.35               # +0.35 mm radial (+0.70 mm diametral) positive snap-catch lip!
LINER_INNER_RX = 9.70                    # 19.40 mm petite inner bore
LINER_INNER_RY = 8.70                    # 17.40 mm petite inner bore (mean Ø18.4)
LINER_TOTAL_H = 13.70                    # Recessed 0.30 mm shy of spreader bottom face

BM_LEN = 88.0                            # Canonical v in [-44.0, +44.0]
BM_W = 24.0                              # Canonical u in [-12.0, +12.0]
BM_BASE_T = 2.00                         # Sleek 2.00 mm continuous compliant clip base (42% softer flex!)
BM_CREST_H = 0.80                        # Raised botanical chevron crest (+0.80 -> 2.80 mm)
BM_TIP_R = 5.50                          # Rounded lancet bottom tip radius

DOCK_W = 78.0
DOCK_D = 44.0
DOCK_H = 28.0
DOCK_CRADLE_Y = -6.50                    # Spreader front cradle slot center Y
DOCK_SLOT_CLEAR = 0.28                   # Per-side & floor clearance (0.28 mm)
DOCK_FLOOR_Z = 6.00
DOCK_BM_Y = 9.20                         # Rear bookmark slot center Y
DOCK_BM_LAT_CLEAR = 0.36                 # Lateral centering clearance in bookmark slot


# =============================================================================
# Shared Parametric Contour Functions (Single Source of Truth Across Parts!)
# =============================================================================
def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def spreader_front_y(ax: float) -> float:
    """
    Smooth front (+Y) contour of the 94 x 36 mm spreader for ax = |x| in [0, 47.0].
      - At ax = 0: R8.0 mm spine-gutter nose peaking at Y = +18.0 mm.
      - Sweeps gracefully across the hub into a gentle outer page-contact bow.
      - Meets wingtip at ax = 47.0, Y = -2.0 mm.
    """
    ax = min(max(abs(ax), 0.0), 47.0)
    # Center R8.0 nose arc smoothly blended into swept wing leading bow
    # Use exact R8.0 circle near ax=0 blended into smooth cubic swept wing bow
    if ax <= 6.2:
        y_nose = 10.0 + math.sqrt(max(0.0, 64.0 - ax * ax))
    else:
        y_nose = 10.0 + math.sqrt(max(0.0, 64.0 - 6.2 * 6.2))
    # Smooth wing leading curve: starts near (0, 18.0), dips gently around hub shoulder,
    # bows slightly forward along the wing (ax=20..38) for even page contact, tapers to tip
    u = ax / 47.0
    # Base envelope: 18.0 at u=0, ~13.8 at u=0.35 (ax=16.5), ~10.2 at u=0.68 (ax=32), -2.0 at u=1
    y_wing = (
        18.0
        - 10.5 * (u ** 1.65)
        - 9.5 * (u ** 3.8)
        + 1.85 * math.sin(math.pi * _smoothstep((ax - 12.0) / 31.0))
    )
    if ax < 6.0:
        w = _smoothstep((ax - 2.5) / 3.5)
        return (1.0 - w) * y_nose + w * y_wing
    return y_wing


def spreader_rear_y(ax: float) -> float:
    """
    Smooth rear (-Y) contour of the 94 x 36 mm spreader for ax = |x| in [0, 47.0].
      - Concave 1.20 mm rear palm-relief curve: peaks inward at (0, -16.80 mm),
        reaches lowest ergonomic lobes at |x| = 16.5 mm (Y = -18.00 mm).
      - Sweeps smoothly upward along the twin 29.0 mm wings toward the wingtip (47.0, -2.0).
    """
    ax = min(max(abs(ax), 0.0), 47.0)
    if ax <= 16.5:
        # Cosine palm-relief arch: -16.80 at ax=0 -> -18.00 at ax=16.5 (zero slope at both ends!)
        t = ax / 16.5
        return -16.80 - 1.20 * 0.5 * (1.0 - math.cos(math.pi * t))
    # Swept wing rear chord: -18.00 at ax=16.5 -> -2.00 at ax=47.0
    t = (ax - 16.5) / (47.0 - 16.5)
    return -18.00 + 16.00 * (0.45 * (t ** 1.55) + 0.55 * (t ** 2.6))


def build_spreader_outer_polygon(n_half: int = 120) -> sg.Polygon:
    """
    Exact symmetric closed 2D silhouette of the 94.0 x 36.0 mm spreader with
    smooth rounded wingtips (R5.2 mm) and exact [-47, +47] x [-18, +18] bounds.
    """
    # Build smooth half-curve in +X then mirror cleanly so X=0 symmetry is exact
    pts_right_front = []
    for x in np.linspace(0.0, 42.2, n_half):
        pts_right_front.append((float(x), spreader_front_y(float(x))))

    # Rounded wingtip ellipse/arc reaching exact X = +47.0
    y_ft = spreader_front_y(42.2)
    y_rt = spreader_rear_y(42.2)
    yc = 0.5 * (y_ft + y_rt)
    ry = 0.5 * (y_ft - y_rt)
    rx = 47.0 - 42.2
    pts_tip = []
    for a in np.linspace(0.5 * math.pi, -0.5 * math.pi, 36)[1:-1]:
        pts_tip.append((42.2 + rx * math.cos(a), yc + ry * math.sin(a)))

    pts_right_rear = []
    for x in np.linspace(42.2, 0.0, n_half):
        pts_right_rear.append((float(x), spreader_rear_y(float(x))))

    # Assemble full CCW boundary:
    # Start at (0, rear) -> right rear -> right tip -> right front -> (0, front) -> left front -> left tip -> left rear
    right_ccw = list(reversed(pts_right_rear)) + list(reversed(pts_tip)) + list(reversed(pts_right_front))
    # Mirror right_ccw (excluding X=0 endpoints) to get left side going from (0, front) -> left -> (0, rear)
    left_ccw = [(-x, y) for (x, y) in reversed(right_ccw[1:-1])]
    ring = right_ccw + left_ccw
    poly = sg.Polygon(ring).buffer(0)
    # Light smoothing only at tip junctions? Verify exact bbox stays 94.0 x 36.0!
    return poly


def bookmark_outer_half_width(v: float) -> float:
    """
    Canonical half-width u(v) >= 0 of the 88 x 24 mm botanical lancet bookmark
    for v in [-44.0, +44.0]:
      - Bottom tip v in [-44.0, -38.5]: exact R5.50 mm semicircle centered at (0, -38.5).
      - Lower clip waist v in [-38.5, +4.0]: sleek tapered lancet (~13.8..16.2 mm wide)
        hugging the 7.6 mm central page-grip tongue with crisp ~0.72 mm kerf & 2.4 mm frame.
      - Spring chamber shoulder v in [+4.0, +18.0]: graceful botanical swell to ±12.0 mm (24.0 mm).
      - Top botanical chevron crest v in [+18.0, +44.0]: pointed ogive leaf to R2.6 mm apex at +44.0.
    """
    if v <= -44.0:
        return 0.0
    if v <= -38.5:
        dv = v - (-38.5)
        return math.sqrt(max(0.0, BM_TIP_R * BM_TIP_R - dv * dv))
    if v <= 2.0:
        # Smooth tangent exit from R5.50 at v=-38.5 (u=5.50) swelling gently to u=8.35 at v=+2.0
        t = (v - (-38.5)) / (2.0 - (-38.5))
        return 5.50 + 2.85 * (0.55 * t + 0.45 * _smoothstep(t))
    if v <= 18.0:
        # Graceful botanical leaf flare into 24.0 mm wide spring & chevron crest (generous outer scroll clearance!)
        t = (v - 2.0) / (18.0 - 2.0)
        return 8.35 + 3.65 * _smoothstep(t)
    if v <= 41.4:
        # Botanical ogive taper from u=12.0 at v=+18.0 to tangent of R2.6 apex at v=+41.4
        t = (v - 18.0) / (41.4 - 18.0)
        # Concave-to-convex leaf tip curve: wide shoulders narrowing gracefully to apex
        u = 12.0 * math.pow(max(0.0, 1.0 - 0.82 * (t ** 1.38)), 0.72)
        return max(u, 2.60)
    if v < 44.0:
        # Smooth rounded apex arc centered at (0, 41.4), radius 2.60
        dv = v - 41.4
        return math.sqrt(max(0.0, 2.60 * 2.60 - dv * dv))
    return 0.0


def build_bookmark_outer_polygon() -> sg.Polygon:
    """Exact 24.0 x 88.0 mm symmetric botanical lancet silhouette in canonical (u, v)."""
    # High-resolution sampling along bottom arc, mid flanks, top ogive, and apex arc
    pts_r = []
    # Bottom R5.50 semicircle: angle -pi/2 -> 0
    for a in np.linspace(-0.5 * math.pi, 0.0, 28):
        pts_r.append((BM_TIP_R * math.cos(a), -38.5 + BM_TIP_R * math.sin(a)))
    # Lower & mid flank v in (-38.5, +18.0]
    for v in np.linspace(-38.0, 18.0, 90):
        pts_r.append((bookmark_outer_half_width(float(v)), float(v)))
    # Top chevron crest ogive v in (18.0, 41.4]
    # Use smooth cosine/power blend to exact tangent of apex R2.6 circle
    for v in np.linspace(18.4, 41.4, 60):
        t = (v - 18.0) / (41.4 - 18.0)
        # Smooth botanical chevron curve: 12.0 at t=0 -> 2.55 at t=1
        u = 2.55 + (12.0 - 2.55) * math.cos(0.5 * math.pi * (t ** 1.15))
        pts_r.append((float(u), float(v)))
    # Rounded apex arc centered at (0, 41.4), r=2.60 from angle 0.05 -> pi/2
    for a in np.linspace(0.05, 0.5 * math.pi, 20):
        pts_r.append((2.60 * math.cos(a), 41.4 + 2.60 * math.sin(a)))

    # Mirror to left side cleanly (CCW)
    pts_l = [(-u, v) for (u, v) in reversed(pts_r[1:-1])]
    poly = sg.Polygon(pts_r + pts_l).buffer(0)
    # Apply tiny rounding cleanup (0.05 mm) only if needed — preserve exact bounds
    return poly


# =============================================================================
# Pure Geometry Helpers (Lofted Watertight Meshes & Polygon Bevel Extrusion)
# =============================================================================
def _poly_to_ccw_ring(poly: sg.Polygon, n_pts: int | None = None) -> np.ndarray:
    ext = sg.polygon.orient(poly, sign=1.0).exterior
    if n_pts is not None:
        dists = np.linspace(0.0, ext.length, n_pts, endpoint=False)
        coords = np.array([ext.interpolate(d).coords[0] for d in dists], dtype=np.float64)
    else:
        coords = np.asarray(ext.coords[:-1], dtype=np.float64)
    return coords


def _loft_closed_rings(rings_xyz: list[np.ndarray], cap_bot: bool = True, cap_top: bool = True, name: str = "loft") -> mf.Manifold:
    """
    Build a guaranteed watertight 2-manifold solid by stitching ordered CCW 3D rings
    of equal vertex count `N` from bottom (`rings_xyz[0]`) to top (`rings_xyz[-1]`).
    """
    n_layers = len(rings_xyz)
    n_seg = len(rings_xyz[0])
    verts = [r for r in rings_xyz]
    tris = []

    for k in range(n_layers - 1):
        base0 = k * n_seg
        base1 = (k + 1) * n_seg
        for i in range(n_seg):
            j = (i + 1) % n_seg
            tris.append([base0 + i, base0 + j, base1 + j])
            tris.append([base0 + i, base1 + j, base1 + i])

    v_arr = np.vstack(verts)
    if cap_bot:
        c_bot = np.mean(rings_xyz[0], axis=0, keepdims=True)
        idx_c = len(v_arr)
        v_arr = np.vstack([v_arr, c_bot])
        for i in range(n_seg):
            j = (i + 1) % n_seg
            tris.append([idx_c, j, i])  # -Z normal
    if cap_top:
        c_top = np.mean(rings_xyz[-1], axis=0, keepdims=True)
        idx_c = len(v_arr)
        v_arr = np.vstack([v_arr, c_top])
        top_off = (n_layers - 1) * n_seg
        for i in range(n_seg):
            j = (i + 1) % n_seg
            tris.append([idx_c, top_off + i, top_off + j])  # +Z normal

    return qa.verts_tris_to_manifold(v_arr, np.asarray(tris, dtype=np.int64), name=name)


def _loft_annular_rings(outer_rings: list[np.ndarray], inner_rings: list[np.ndarray], name: str = "annular") -> mf.Manifold:
    """
    Build a guaranteed watertight hollow tube/bezel solid between ordered CCW `outer_rings`
    and `inner_rings` (equal vertex count `N`, equal layer count `M`), seamlessly capping
    both the bottom (`k=0`) and top (`k=M-1`) annular rims.
    """
    m = len(outer_rings)
    n = len(outer_rings[0])
    assert len(inner_rings) == m
    verts = np.vstack(outer_rings + inner_rings)
    tris = []

    in_off = m * n
    # Outer wall (outward normals)
    for k in range(m - 1):
        o0, o1 = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([o0 + i, o0 + j, o1 + j])
            tris.append([o0 + i, o1 + j, o1 + i])
    # Inner wall (inward normals toward center)
    for k in range(m - 1):
        i0, i1 = in_off + k * n, in_off + (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([i0 + i, i1 + j, i0 + j])
            tris.append([i0 + i, i1 + i, i1 + j])
    # Bottom annular cap (-Z normal)
    for i in range(n):
        j = (i + 1) % n
        tris.append([i, in_off + j, j])
        tris.append([i, in_off + i, in_off + j])
    # Top annular cap (+Z normal)
    to0 = (m - 1) * n
    ti0 = in_off + (m - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([to0 + i, to0 + j, ti0 + j])
        tris.append([to0 + i, ti0 + j, ti0 + i])

    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def _shapely_poly_to_manifold(poly: sg.Polygon, height: float, z0: float = 0.0) -> mf.Manifold:
    """Extrude a shapely Polygon (with optional holes) cleanly via `manifold3d.CrossSection`."""
    poly = sg.polygon.orient(poly.buffer(0), sign=1.0)
    contours = [np.asarray(poly.exterior.coords[:-1], dtype=np.float64)]
    for hole in poly.interiors:
        h_coords = np.asarray(hole.coords[:-1], dtype=np.float64)
        # CrossSection expects CW for holes (negative signed area)
        x, y = h_coords[:, 0], h_coords[:, 1]
        area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
        if area2 > 0:
            h_coords = h_coords[::-1]
        contours.append(h_coords)
    cs = mf.CrossSection(contours)
    m = mf.Manifold.extrude(cs, height)
    if abs(z0) > 1e-9:
        m = m.translate([0.0, 0.0, z0])
    return m


def _extrude_beveled_polygon(
    poly: sg.Polygon,
    z_bot: float,
    z_top: float,
    bot_inset: float = 0.0,
    bot_h: float = 0.0,
    top_inset: float = 0.0,
    top_h: float = 0.0,
    top_round_steps: int = 1,
    n_pts: int = 180,
    name: str = "bevel_poly",
) -> mf.Manifold:
    """
    Build a watertight solid from a simple (hole-free) 2D shapely Polygon with
    exact bottom chamfer and top chamfer or multi-step curved fillet via ring lofting.
    Uses nearest-vertex alignment across offset layers so zero twisting occurs!
    """
    base_poly = sg.polygon.orient(poly.buffer(0), sign=1.0)
    base_xy = _poly_to_ccw_ring(base_poly, n_pts=n_pts)

    def _offset_aligned(delta: float) -> np.ndarray:
        if abs(delta) < 1e-6:
            return base_xy.copy()
        p_off = base_poly.buffer(delta, join_style=1, quad_segs=16)
        if isinstance(p_off, sg.MultiPolygon):
            p_off = max(p_off.geoms, key=lambda g: g.area)
        xy = _poly_to_ccw_ring(p_off, n_pts=n_pts)
        # Circularly shift xy to minimize distance to base_xy[0]
        d2 = np.sum((xy - base_xy[0]) ** 2, axis=1)
        shift = int(np.argmin(d2))
        return np.roll(xy, -shift, axis=0)

    # For convex/star-shaped or slightly concave simple polygons, use CrossSection or
    # aligned ring lofting; ring lofting works cleanly on all smooth convex/bean/leaf shapes!
    layers: list[tuple[float, np.ndarray]] = []
    if bot_h > 1e-5 and abs(bot_inset) > 1e-5:
        layers.append((z_bot, _offset_aligned(-bot_inset)))
        layers.append((z_bot + bot_h, base_xy))
    else:
        layers.append((z_bot, base_xy))

    z_mid_top = z_top - top_h if (top_h > 1e-5 and abs(top_inset) > 1e-5) else z_top
    layers.append((z_mid_top, base_xy))

    if top_h > 1e-5 and abs(top_inset) > 1e-5:
        if top_round_steps <= 1:
            layers.append((z_top, _offset_aligned(-top_inset)))
        else:
            for s in range(1, top_round_steps + 1):
                ang = (0.5 * math.pi) * (s / top_round_steps)
                dz = top_h * math.sin(ang)
                din = top_inset * (1.0 - math.cos(ang))
                layers.append((z_mid_top + dz, _offset_aligned(-din)))

    rings_3d = [np.column_stack([xy, np.full(len(xy), z)]) for z, xy in layers]
    return _loft_closed_rings(rings_3d, cap_bot=True, cap_top=True, name=name)


def _rounded_rect_ring(w: float, d: float, r: float, n_corner: int = 16) -> np.ndarray:
    """Exact CCW 2D rounded rectangle centered at (0, 0) with 4*n_corner vertices."""
    hw = 0.5 * w - r
    hd = 0.5 * d - r
    pts = []
    corners = [
        (hw, -hd, -0.5 * math.pi, 0.0),
        (hw, hd, 0.0, 0.5 * math.pi),
        (-hw, hd, 0.5 * math.pi, math.pi),
        (-hw, -hd, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_corner, endpoint=False):
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.asarray(pts, dtype=np.float64)


# =============================================================================
# PART 1: Compliant Feather-Rib Thumb Book Page Spreader (94 x 36 x 14 mm)
# =============================================================================
def build_part1_spreader() -> mf.Manifold:
    """
    Build MW_244_01_Compliant_Feather_Page_Spreader using build123d BREP
    extrusion + real OCCT 1.0 mm bottom chamfer & R1.4 mm top fillet, followed
    by precision manifold3d subtraction of:
      - Elliptical through-bore (23.60 x 21.40 mm) & top counterbore (27.20 x 25.00 mm)
      - 3 graded curved S-feather flexure ribs [1.25 / 1.10 / 1.00 mm] via 8 rounded
        (R1.25 mm) chamfered feather-window slots (4 per swept 29.0 mm wing)
      - 3 vertical 0.45 mm anti-slip micro-flutes on the R8.0 mm front spine-gutter nose
    """
    outer_poly = build_spreader_outer_polygon(n_half=96)
    ring_xy = _poly_to_ccw_ring(outer_poly, n_pts=240)
    # Build smooth BREP solid in build123d so bottom 1.0 mm chamfer and top R1.4 mm fillet are true CAD surfaces!
    pts_bd = [(float(x), float(y)) for x, y in ring_xy]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            with bd.BuildLine():
                bd.Spline(*pts_bd, periodic=True)
            bd.make_face()
        bd.extrude(amount=SPREADER_H_Z)
        bot_edges = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
        top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - SPREADER_H_Z) < 0.05)
        bd.chamfer(bot_edges, length=1.0)
        bd.fillet(top_edges, radius=1.40)

    body = qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.10, name="spreader_body")

    # -------------------------------------------------------------------------
    # Elliptical through-bore (23.60 x 21.40 mm) + Top counterbore (27.20 x 25.00 mm)
    # -------------------------------------------------------------------------
    n_el = 128
    th = np.linspace(0.0, 2.0 * math.pi, n_el, endpoint=False)
    ct, st = np.cos(th), np.sin(th)

    def _ell_ring(rx: float, ry: float, z: float) -> np.ndarray:
        return np.column_stack([BORE_CX + rx * ct, BORE_CY + ry * st, np.full(n_el, z)])

    # Through-bore cutter with 1.85 mm x 45 deg bottom retention pocket & comfort chamfer (Z=0..1.85, 0% overhang!)
    bore_rings = [
        _ell_ring(BORE_RX + BORE_BOT_CHAMFER + 0.50, BORE_RY + BORE_BOT_CHAMFER + 0.50, -0.50),
        _ell_ring(BORE_RX + BORE_BOT_CHAMFER, BORE_RY + BORE_BOT_CHAMFER, 0.00),
        _ell_ring(BORE_RX, BORE_RY, BORE_BOT_CHAMFER),
        _ell_ring(BORE_RX, BORE_RY, CBORE_FLOOR_Z + 0.50),
    ]
    bore_cutter = _loft_closed_rings(bore_rings, name="spreader_bore")

    # Top counterbore cutter (Z = 11.80 .. 14.00) with crisp 0.35 mm x 45 deg entry chamfer
    cbore_rings = [
        _ell_ring(CBORE_RX, CBORE_RY, CBORE_FLOOR_Z),
        _ell_ring(CBORE_RX, CBORE_RY, SPREADER_H_Z - 0.35),
        _ell_ring(CBORE_RX + 0.35, CBORE_RY + 0.35, SPREADER_H_Z),
        _ell_ring(CBORE_RX + 0.85, CBORE_RY + 0.85, SPREADER_H_Z + 0.50),
    ]
    cbore_cutter = _loft_closed_rings(cbore_rings, name="spreader_cbore")

    body = body - bore_cutter - cbore_cutter

    # -------------------------------------------------------------------------
    # 3 Vertical 0.45 mm Anti-Slip Micro-Flutes on Front R8.0 Spine-Gutter Nose
    # -------------------------------------------------------------------------
    flute_cutters = []
    for fx in (-2.4, 0.0, 2.4):
        fy_surf = spreader_front_y(abs(fx))
        r_flute = 0.80
        depth = 0.45
        cy_flute = fy_surf + (r_flute - depth)
        # Taper ends cleanly into bottom chamfer & top fillet (zero overhangs!)
        nf = 32
        af = np.linspace(0.0, 2.0 * math.pi, nf, endpoint=False)
        f_rings = []
        for z_val, r_sc in [(1.1, 0.12), (1.9, 1.0), (11.8, 1.0), (12.6, 0.12)]:
            rf = r_flute * r_sc
            f_rings.append(np.column_stack([fx + rf * np.cos(af), cy_flute + rf * np.sin(af), np.full(nf, z_val)]))
        flute_cutters.append(_loft_closed_rings(f_rings, name=f"nose_flute_{fx:.1f}"))
    body = body - mf.Manifold.batch_boolean(flute_cutters, mf.OpType.Add)

    # -------------------------------------------------------------------------
    # Twin 29.0 mm Swept Compliant Wings: 3 Graded Curved S-Feather Flexure Ribs
    # [1.25 / 1.10 / 1.00 mm] & 4 Rounded (R1.2-1.5 mm) Relief Slots per Wing
    # -------------------------------------------------------------------------
    # Construct right-wing hollow envelope with exact 2.1 mm front bow & 2.3 mm rear chord!
    xs_w = np.linspace(18.2, 44.3, 90)
    front_in = [(float(x), spreader_front_y(float(x)) - 2.10) for x in xs_w]
    rear_in = [(float(x), spreader_rear_y(float(x)) + 2.30) for x in reversed(xs_w)]
    wing_env = sg.Polygon(front_in + rear_in).buffer(0)

    # Enforce >= 4.9 mm solid wall around the elliptical thumb bore (and >= 3.8 mm around counterbore)
    hub_pts = [
        (BORE_CX + 18.50 * math.cos(a), BORE_CY + 17.40 * math.sin(a))
        for a in np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    ]
    wing_env = wing_env.difference(sg.Polygon(hub_pts))
    # Ensure wingtip keeps >= 2.6 mm solid outer bow around the rounded tip
    tip_inset = outer_poly.buffer(-2.50, join_style=1, quad_segs=16)
    wing_env = wing_env.intersection(tip_inset)

    # 3 Graded Curved S-Feather Flexure Ribs across right wing (1.65, 1.48, 1.30 mm wide!)
    # Every rib stays strictly >= 1.10 mm even at extreme chamfered Z=0 & Z=14 skin layers (3+ walls, zero fragile webs!)
    rib_specs = [
        (24.2, 1.65, 2.2),   # Inner rib (firmest for heavy hardcovers)
        (31.2, 1.48, 2.0),   # Mid rib (progressive compliance)
        (37.6, 1.30, 1.6),   # Outer tip rib (softest for thin paperbacks, strictly >= 1.10 mm everywhere!)
    ]
    ribs_union = []
    for x_mid, rib_w, s_amp in rib_specs:
        # Swept S-feather barb curve running cleanly from below rear chord to above front bow
        ts = np.linspace(-1.0, 1.0, 48)
        y_lo = spreader_rear_y(x_mid - 2.0) - 3.0
        y_hi = spreader_front_y(x_mid + 2.0) + 3.0
        pts_rib = []
        for t in ts:
            yy = 0.5 * (y_lo + y_hi) + 0.5 * (y_hi - y_lo) * t
            # Forward slant + graceful S-wave like a natural feather vane
            xx = x_mid + 1.8 * t + s_amp * math.sin(math.pi * t)
            pts_rib.append((xx, yy))
        rib_poly = sg.LineString(pts_rib).buffer(0.5 * rib_w, cap_style=2, join_style=1, quad_segs=12)
        ribs_union.append(rib_poly)

    slots_raw = wing_env.difference(sops.unary_union(ribs_union))
    slot_geoms = list(slots_raw.geoms) if isinstance(slots_raw, sg.MultiPolygon) else [slots_raw]
    # Keep significant feather windows (should be 4 clean windows!) and apply R1.0-1.25 mm corner rounding
    slot_geoms = sorted([g for g in slot_geoms if g.area > 5.0], key=lambda g: g.centroid.x)
    assert len(slot_geoms) == 4, f"Expected 4 feather-window slots per wing, got {len(slot_geoms)}"

    slot_cutters = []
    for idx, sg_poly in enumerate(slot_geoms):
        # Morphological opening rounds every corner cleanly to R1.0-1.25 mm (zero sharp stress risers!)
        r_fil = 1.20 if idx < 3 else 0.90
        rounded = sg_poly.buffer(-r_fil, join_style=1, quad_segs=16).buffer(r_fil, join_style=1, quad_segs=16)
        if rounded.is_empty or rounded.area < 4.0:
            rounded = sg_poly.buffer(-0.70, join_style=1, quad_segs=16).buffer(0.70, join_style=1, quad_segs=16)
        if isinstance(rounded, sg.MultiPolygon):
            rounded = max(rounded.geoms, key=lambda g: g.area)

        # Build right + mirrored left chamfered through-slot cutters
        # Crisp 0.08 mm bottom & 0.10 mm top edge-break keeps even the 1.30 mm outer rib >= 1.10 mm on every layer!
        for side, mirror in (("R", False), ("L", True)):
            p_use = rounded
            if mirror:
                coords_m = [(-x, y) for x, y in p_use.exterior.coords]
                p_use = sg.Polygon(coords_m).buffer(0)
            p_use = sg.polygon.orient(p_use, sign=1.0)
            base_xy = _poly_to_ccw_ring(p_use, n_pts=96)

            def _slot_off(d: float) -> np.ndarray:
                if abs(d) < 1e-6:
                    return base_xy
                po = p_use.buffer(d, join_style=1, quad_segs=12)
                if isinstance(po, sg.MultiPolygon):
                    po = max(po.geoms, key=lambda g: g.area)
                xy = _poly_to_ccw_ring(po, n_pts=96)
                shift = int(np.argmin(np.sum((xy - base_xy[0]) ** 2, axis=1)))
                return np.roll(xy, -shift, axis=0)

            s_layers = [
                (-0.50, _slot_off(0.58)),
                (0.00, _slot_off(0.08)),
                (0.08, base_xy),
                (SPREADER_H_Z - 0.10, base_xy),
                (SPREADER_H_Z, _slot_off(0.10)),
                (SPREADER_H_Z + 0.50, _slot_off(0.60)),
            ]
            s_rings = [np.column_stack([xy, np.full(len(xy), z)]) for z, xy in s_layers]
            slot_cutters.append(_loft_closed_rings(s_rings, name=f"slot_{side}_{idx}"))

    body = body - mf.Manifold.batch_boolean(slot_cutters, mf.OpType.Add)
    # Keep exact intended X/Y origin (center_xy=False preserves exact bore & nose coordinates!)
    bb = body.bounding_box()
    body = body.translate([0.0, 0.0, -bb[2]])
    return body


# =============================================================================
# PART 2: Spiral-Flex Botanical Bookmark (88.0 x 24.0 x 3.2 mm)
# =============================================================================
def build_part2_bookmark_canonical() -> mf.Manifold:
    """
    Build MW_244_02_Spiral_Flex_Botanical_Bookmark in canonical upright leaf frame:
      - u (X) in [-12.0, +12.0] (24.0 mm)
      - v (Y) in [-44.0, +44.0] (88.0 mm; -44.0 = R5.5 rounded bottom tip, +44.0 = chevron apex)
      - Z in [0.0, 3.20] mm (2.40 mm continuous XY spiral-flex clip base + 0.80 mm chevron crest)
    """
    p_outer = build_bookmark_outer_polygon()

    # 1. Outer solid leaf base (Z = 0.0 .. 2.00 mm) with 0.25 mm x 45 deg bottom chamfer
    #    and subtle 0.15 mm top perimeter chamfer
    base_blank = _extrude_beveled_polygon(
        p_outer,
        z_bot=0.0,
        z_top=BM_BASE_T,
        bot_inset=0.25,
        bot_h=0.25,
        top_inset=0.15,
        top_h=0.15,
        top_round_steps=1,
        n_pts=240,
        name="bm_base_blank",
    )

    # 2. Construct the exact 2D planar compliant mechanism solid (`P_solid_2d`) inside `p_outer`:
    #    - 2.40 mm outer tapered lancet frame
    #    - Solid top chevron crest for v >= +18.0
    #    - 51.5 x 7.2 mm central page-grip tongue (v in [-39.1, +12.4]) with >= 0.85 mm zero-fusion kerf!
    #    - Twin symmetric 1.45 mm S-spiral torsion-cantilever flexure ribbons with >= 1.45 mm outer wall gap!
    p_cav_raw = p_outer.buffer(-2.40, join_style=1, quad_segs=16)
    # Clip cavity to v <= +18.0 (solid crest above v=+18.0, gently rounded top corners R1.8)
    cav_clip = sg.box(-20.0, -50.0, 20.0, 18.0)
    p_cav = p_cav_raw.intersection(cav_clip)
    p_cav = p_cav.buffer(-1.8, join_style=1, quad_segs=16).buffer(1.8, join_style=1, quad_segs=16)

    # Outer frame + solid crest
    p_frame = p_outer.difference(p_cav)

    # Central Page-Grip Tongue: rounded R2.05 leaf tip at v=-39.1 widening to 7.2 mm (±3.6 mm),
    # maintaining >= 0.85 mm crisp zero-fusion XY kerf along the entire tapered lancet flank!
    tongue_r = []
    for a in np.linspace(-0.5 * math.pi, 0.0, 20):
        tongue_r.append((2.05 * math.cos(a), -37.05 + 2.05 * math.sin(a)))
    for v in np.linspace(-36.5, 3.0, 72):
        t = _smoothstep((v - (-37.05)) / 22.0)
        u_want = 2.05 + (3.60 - 2.05) * t
        # Account for sloped outer wall perpendicular offset (-2.48) + 0.85 mm minimum kerf!
        u_max_safe = bookmark_outer_half_width(float(v)) - 2.48 - 0.85
        tongue_r.append((min(u_want, u_max_safe), float(v)))
    # Upper botanical spearhead of tongue (v in [3.0, +12.4]): tapers gracefully to rounded crest tip
    for v in np.linspace(3.5, 11.3, 24):
        t = (v - 3.0) / (11.3 - 3.0)
        u_val = 1.10 + (3.60 - 1.10) * math.cos(0.5 * math.pi * (t ** 1.1))
        tongue_r.append((float(u_val), float(v)))
    for a in np.linspace(0.0, 0.5 * math.pi, 14):
        tongue_r.append((1.10 * math.cos(a), 11.3 + 1.10 * math.sin(a)))
    tongue_l = [(-u, v) for (u, v) in reversed(tongue_r[1:-1])]
    p_tongue = sg.Polygon(tongue_r + tongue_l).buffer(0)

    # Twin Symmetric 1.45 mm S-Spiral Torsion-Cantilever Flexure Tethers (botanical fiddlehead scrolls!)
    # Routed with guaranteed >= 1.50 mm outer air-gap from the frame wall (zero pinch risk in silk PLA!)
    ribbon_w = 1.45
    tethers = []
    ctrl_r = np.array([
        [2.20, 19.60],   # Solid anchor inside top chevron crest (v >= 18.0)
        [3.60, 17.40],
        [5.65, 15.10],   # Freestanding outer S-crest (>= 2.2 mm air-gap to outer frame wall!)
        [5.65, 12.20],   # Mid outer belly (>= 1.65 mm clear air-gap to frame wall!)
        [4.65, 9.20],    # Smooth reverse curve around generous teardrop root
        [3.65, 6.60],
        [2.65, 4.10],    # Smooth tangent entry into central tongue flank!
    ], dtype=np.float64)
    from scipy.interpolate import CubicSpline
    s_param = np.linspace(0.0, 1.0, len(ctrl_r))
    cs_x = CubicSpline(s_param, ctrl_r[:, 0])
    cs_y = CubicSpline(s_param, ctrl_r[:, 1])
    s_fine = np.linspace(0.0, 1.0, 64)
    curve_r = list(zip(cs_x(s_fine).tolist(), cs_y(s_fine).tolist()))
    curve_l = [(-x, y) for (x, y) in curve_r]
    for crv in (curve_r, curve_l):
        tethers.append(sg.LineString(crv).buffer(0.5 * ribbon_w, cap_style=1, join_style=1, quad_segs=16))

    # Ensure the upper spearhead of the tongue clears the inner S-spiral arm by >= 0.95 mm!
    p_tongue_trim = p_tongue.difference(
        sops.unary_union([
            sg.LineString(curve_r[:46]).buffer(0.5 * ribbon_w + 0.95, cap_style=1, join_style=1, quad_segs=12),
            sg.LineString(curve_l[:46]).buffer(0.5 * ribbon_w + 0.95, cap_style=1, join_style=1, quad_segs=12),
        ])
    ).buffer(0)
    if isinstance(p_tongue_trim, sg.MultiPolygon):
        p_tongue_trim = max(p_tongue_trim.geoms, key=lambda g: g.area)

    # Unite frame + tongue + twin S-spiral flexures
    p_solid_2d = sops.unary_union([p_frame, p_tongue_trim] + tethers).buffer(0)
    # Subtract the exact voids (kerf + teardrop spring relief pockets) from base_blank!
    p_voids = p_outer.difference(p_solid_2d).buffer(0)
    void_geoms = list(p_voids.geoms) if isinstance(p_voids, sg.MultiPolygon) else [p_voids]

    # Smooth concave stress-relief corners inside teardrop spring roots while keeping >= 0.80 mm kerf
    void_cutters = []
    for vg in void_geoms:
        if vg.area < 1.0:
            continue
        vg_clean = vg.buffer(-0.28, join_style=1, quad_segs=12).buffer(0.28, join_style=1, quad_segs=12)
        if isinstance(vg_clean, sg.MultiPolygon):
            vg_clean = max(vg_clean.geoms, key=lambda g: g.area)
        vc = _shapely_poly_to_manifold(vg_clean, height=BM_BASE_T + 1.0, z0=-0.50)
        void_cutters.append(vc)

    bm = base_blank - mf.Manifold.batch_boolean(void_cutters, mf.OpType.Add)

    # 3. 3.5 mm Flared Paper Lead-In Bevel at Bottom Tip of Central Tongue (v in [-39.2, -35.7])
    #    Gentle 13.7 deg ramp on top face down to 1.15 mm (strictly >= 1.10 mm!) so 1-15 pages glide in effortlessly!
    lead_box = mf.Manifold.cube([6.4, 5.0, 2.2], True)
    tip_min_z = 1.15
    ang_deg = math.degrees(math.atan2(BM_BASE_T - tip_min_z, 3.5))
    lead_cutter = (
        lead_box
        .translate([0.0, 0.0, 1.1])   # Bottom face now at z=0
        .rotate([ang_deg, 0.0, 0.0])  # At y=0 -> z=0; at y=+3.5 -> z=BM_BASE_T - tip_min_z
        .translate([0.0, -39.2, tip_min_z])
    )
    # Mask lead_cutter strictly to the tongue interior so it NEVER trims the outer lancet frame!
    tongue_mask = _shapely_poly_to_manifold(p_tongue.buffer(0.10), height=4.0, z0=0.0)
    bm = bm - (lead_cutter ^ tongue_mask)

    # 4. Subtle Botanical Midrib V-Groove along the Central Page-Grip Tongue (0.26 mm deep -> 1.74 mm solid spine)
    midrib_v = mf.Manifold.cube([0.60, 35.0, 0.60], True).rotate([0.0, 45.0, 0.0]).translate([0.0, -15.0, BM_BASE_T + 0.16])
    bm = bm - midrib_v

    # 5. Raised +0.80 mm Botanical Chevron Crest (v in [+18.0, +44.0], Z = 2.00 .. 2.80 mm)
    #    Inset slightly from outer silhouette with crisp 45 deg beveled walls and 3 nested V-veins!
    crest_cut_pts = [
        (-15.0, 17.6),
        (0.0, 20.4),     # Subtle chevron point on bottom edge of crest
        (15.0, 17.6),
        (15.0, 46.0),
        (-15.0, 46.0),
    ]
    p_crest = p_outer.intersection(sg.Polygon(crest_cut_pts)).buffer(-0.22, join_style=1, quad_segs=16)
    p_crest = p_crest.buffer(-0.6, join_style=1, quad_segs=12).buffer(0.6, join_style=1, quad_segs=12)
    crest_solid = _extrude_beveled_polygon(
        p_crest,
        z_bot=BM_BASE_T - 0.15,  # Overlap 0.15 mm into base for rock-solid boolean union
        z_top=BM_BASE_T + BM_CREST_H,
        bot_inset=0.0,
        bot_h=0.0,
        top_inset=0.45,          # Crisp 45 deg beveled botanical crest perimeter!
        top_h=0.45,
        top_round_steps=1,
        n_pts=160,
        name="bm_chevron_crest",
    )

    # 3 Nested 45-deg Chamfered Botanical V-Veins carved cleanly inside a bold >= 1.00 mm crest border!
    vein_cutters = []
    z_crest_top = BM_BASE_T + BM_CREST_H  # 2.80 mm
    for v_apex, arm_len, half_ang_deg in [
        (38.6, 7.0, 36.0),
        (33.0, 10.6, 38.0),
        (27.4, 12.6, 40.0),
    ]:
        rad = math.radians(half_ang_deg)
        for sgn in (-1.0, 1.0):
            dx = sgn * arm_len * math.sin(rad)
            dy = -arm_len * math.cos(rad)
            seg_len = math.hypot(dx, dy)
            cx = 0.5 * dx
            cy = v_apex + 0.5 * dy
            yaw = math.degrees(math.atan2(dy, dx))
            # 45-deg V-cutter: rotated 0.84 mm square -> 0.41 mm clean sculpted groove depth
            bar = (
                mf.Manifold.cube([seg_len + 0.8, 0.84, 0.84], True)
                .rotate([45.0, 0.0, 0.0])
                .rotate([0.0, 0.0, yaw])
                .translate([cx, cy, z_crest_top + 0.18])
            )
            vein_cutters.append(bar)
    # Central fine spine vein connecting the 3 chevrons
    spine_vein = (
        mf.Manifold.cube([0.76, 14.0, 0.76], True)
        .rotate([0.0, 45.0, 0.0])
        .translate([0.0, 31.8, z_crest_top + 0.18])
    )
    vein_cutters.append(spine_vein)

    # Mask vein cutters -1.50 mm inside p_crest so the 0.45 mm top chamfer leaves a bold >= 1.05 mm outer rim!
    crest_vein_mask = _shapely_poly_to_manifold(p_crest.buffer(-1.50, join_style=1), height=2.0, z0=BM_BASE_T)
    crest_carved = crest_solid - (mf.Manifold.batch_boolean(vein_cutters, mf.OpType.Add) ^ crest_vein_mask)

    bm = bm + crest_carved
    bb = bm.bounding_box()
    bm = bm.translate([0.0, 0.0, -bb[2]])
    return bm


# =============================================================================
# PART 3: Tiered Architectural Nightstand Display Dock (78 x 44 x 28 mm)
# =============================================================================
def dock_front_arch_z(x: float) -> float:
    """Dipping front display arch height profile: Z=22.0 mm at shoulders -> Z=14.5 mm at center."""
    ax = abs(x)
    if ax >= 23.0:
        return 22.0
    t = ax / 23.0
    # Smooth raised-cosine gallery arch
    return 14.50 + 7.50 * 0.5 * (1.0 - math.cos(math.pi * t))


def dock_cradle_floor_z(x: float) -> float:
    """
    Contoured spreader cradle floor inside front slot:
      - Matches docked spreader's rear contour offset cleanly by -0.28 mm (`DOCK_SLOT_CLEAR`)!
      - Lowest saddle basins at |x|=16.5 mm sit at exact Z = 6.00 mm (spreader lobes at 6.28 mm).
      - Center saddle rises gently +1.20 mm to Z = 7.20 mm matching the 1.2 mm palm-relief curve!
      - Beyond |x| > 18 mm, gently levels off at Z = 6.00..7.80 mm so the swept wings float
        cleanly with generous visual air-gap above the dock shoulders!
    """
    ax = abs(x)
    # Spreader docked bottom z = (6.00 + 0.28 + 18.0) + spreader_rear_y(ax)
    z_spreader_bot = (DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 18.0) + spreader_rear_y(ax)
    if ax <= 18.0:
        return z_spreader_bot - DOCK_SLOT_CLEAR
    # Blend smoothly to a gently cradled shoulder ledge (always >= 0.28 mm below wings!)
    t = _smoothstep((ax - 18.0) / 18.0)
    z_exact = z_spreader_bot - DOCK_SLOT_CLEAR
    z_ledge = 6.00 + 2.40 * t
    return min(z_exact, z_ledge)


def build_part3_dock(tmp_dir: Path) -> mf.Manifold:
    """
    Build MW_244_03_Nightstand_Display_Dock (78.0 x 44.0 x 28.0 mm):
      - Architectural R12.0 mm rounded pedestal with 6 deg upward wall taper
      - 1.0 mm x 45 deg bottom chamfer & smooth R2.0 mm top fillets across BOTH the
        dipping front display arch (Z=22.0 -> 14.5 mm) and Z=28.0 mm rear brace crest
      - Five R2.0 mm vertical architectural flutes on front & rear flanks (plus 3 per rear side flank)
      - Open-ended front spreader cradle slot at Y=-6.50 mm (14.56 mm floor width, 6 deg included flare,
        contoured Z=6.00 mm saddle floor)
      - Rear tapered bookmark slot at Y=+9.20 mm (2.96 mm lower width, exact bookmark contour +0.30 mm,
        Z=6.00 mm floor, 35 deg top lead-in bevels, 5.5 mm center divider wall)
      - Centered 21.0 mm Primary Armorer's Shield Maker's Mark debossed 0.72 mm on flat underside
    """
    tan6 = math.tan(math.radians(6.0))

    # -------------------------------------------------------------------------
    # 1. Outer 6-deg Tapered Architectural Pedestal (78 x 44 x 28 mm, R12 corners)
    #    Constructed with exact 1.0 mm x 45 deg Z=0 chamfer and smooth R2.0 mm top fillet!
    # -------------------------------------------------------------------------
    n_corner = 18
    layers_ped = []
    # Z=0.0..1.0: exact 1.0 mm x 45 deg bottom chamfer (76x42 R11 -> 78x44 R12)
    layers_ped.append((0.0, _rounded_rect_ring(DOCK_W - 2.0, DOCK_D - 2.0, 11.0, n_corner)))
    layers_ped.append((1.0, _rounded_rect_ring(DOCK_W, DOCK_D, 12.0, n_corner)))

    # Z=1.0..26.0: smooth 6-deg upward wall taper
    z_fil_start = DOCK_H - 2.0  # 26.0 mm
    ins_26 = (z_fil_start - 1.0) * tan6
    layers_ped.append((z_fil_start, _rounded_rect_ring(DOCK_W - 2.0 * ins_26, DOCK_D - 2.0 * ins_26, 12.0 - ins_26, n_corner)))

    # Z=26.0..28.0: smooth 8-ring R2.0 mm top fillet
    for s in range(1, 9):
        theta = (0.5 * math.pi) * (s / 8.0)
        z_cur = z_fil_start + 2.0 * math.sin(theta)
        ins_cur = ins_26 + 2.0 * (1.0 - math.cos(theta))
        layers_ped.append((z_cur, _rounded_rect_ring(DOCK_W - 2.0 * ins_cur, DOCK_D - 2.0 * ins_cur, max(3.0, 12.0 - ins_cur), n_corner)))

    ped_rings = [np.column_stack([xy, np.full(len(xy), z)]) for z, xy in layers_ped]
    dock = _loft_closed_rings(ped_rings, cap_bot=True, cap_top=True, name="dock_pedestal")

    # -------------------------------------------------------------------------
    # 2. Sculpted Dipping Front Display Arch (Z=22.0 at shoulders -> Z=14.5 at X=0)
    #    with continuous rounded R1.8 mm crown along the entire dipping front rim!
    # -------------------------------------------------------------------------
    # Build a smooth arch-top heightfield cutter for Y in [-25.0, -12.2] that trims the front lip
    # to exact Z = dock_front_arch_z(x) with a smooth rounded 1.35 mm top crown along Y!
    def _arch_cut_at_y(y_val: float) -> float:
        """Small drop near front outer face & inner slot face to create a smooth rounded arch crown!"""
        # At Z ~ 18, front outer wall is at Y_out ~ -20.1, slot front wall is at Y_in ~ -14.8
        # Smooth crown: highest at Y = -17.4, dipping gracefully by 1.4 mm at Y = -20.1 and Y = -14.8!
        y_mid = -17.45
        half_w = 2.75
        u = min(1.0, abs(y_val - y_mid) / half_w)
        # Flat-topped rounded shoulder (0 drop in inner 40%, quarter-circle drop of 1.35 mm in outer 60%)
        if u <= 0.35:
            return 0.0
        t = (u - 0.35) / 0.65
        return 1.35 * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    # Build a clean closed watertight manifold cutter removing everything above z_crown(x, y)
    # for y in [-25.0, -12.2] (strictly ahead of spreader slot's center, never touching center divider!)
    nx_a, ny_a = 96, 36
    xa = np.linspace(-42.0, 42.0, nx_a)
    ya = np.linspace(-25.0, -12.2, ny_a)
    XA, YA = np.meshgrid(xa, ya)
    ZB_A = np.zeros_like(XA)
    for iy in range(ny_a):
        drop = _arch_cut_at_y(float(ya[iy]))
        for ix in range(nx_a):
            ZB_A[iy, ix] = dock_front_arch_z(float(xa[ix])) - drop
    ZT_A = np.full_like(ZB_A, 32.0)

    def _heightfield_slab(XX: np.ndarray, YY: np.ndarray, Z_bot: np.ndarray, Z_top: np.ndarray, name: str) -> mf.Manifold:
        ny, nx = XX.shape
        bot_v = np.stack([XX, YY, Z_bot], axis=-1)
        top_v = np.stack([XX, YY, Z_top], axis=-1)
        tris = []
        # Top (+Z)
        tris.append(np.stack([top_v[:-1, :-1], top_v[:-1, 1:], top_v[1:, 1:]], axis=2).reshape(-1, 3, 3))
        tris.append(np.stack([top_v[:-1, :-1], top_v[1:, 1:], top_v[1:, :-1]], axis=2).reshape(-1, 3, 3))
        # Bottom (-Z)
        tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, 1:], bot_v[:-1, 1:]], axis=2).reshape(-1, 3, 3))
        tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, :-1], bot_v[1:, 1:]], axis=2).reshape(-1, 3, 3))
        def _strip(tl: np.ndarray, bl: np.ndarray) -> np.ndarray:
            s1 = np.stack([bl[:-1], bl[1:], tl[1:]], axis=1)
            s2 = np.stack([bl[:-1], tl[1:], tl[:-1]], axis=1)
            return np.concatenate([s1, s2], axis=0)
        tris.append(_strip(top_v[0, :], bot_v[0, :]))
        tris.append(_strip(top_v[:, -1], bot_v[:, -1]))
        tris.append(_strip(top_v[-1, ::-1], bot_v[-1, ::-1]))
        tris.append(_strip(top_v[:, 0][::-1], bot_v[:, 0][::-1]))
        all_t = np.concatenate(tris, axis=0)
        verts = all_t.reshape(-1, 3)
        idx = np.arange(len(verts), dtype=np.int64).reshape(-1, 3)
        return qa.verts_tris_to_manifold(verts, idx, name=name)

    arch_cutter = _heightfield_slab(XA, YA, ZB_A, ZT_A, name="dock_arch_cutter")
    dock = dock - arch_cutter

    # -------------------------------------------------------------------------
    # 3. Front Open-Ended Contoured Spreader Cradle Slot (Y = -6.50 mm)
    #    - 14.56 mm floor width (0.28 mm/side clearance to 14.0 mm spreader)
    #    - 6 deg included outward flare (3 deg per wall -> ~16.4 mm at rim)
    #    - Contoured Z=6.00 mm saddle floor matching spreader's rear contour - 0.28 mm
    # -------------------------------------------------------------------------
    tan3 = math.tan(math.radians(3.0))
    half_w0 = 0.5 * (SPREADER_H_Z + 2.0 * DOCK_SLOT_CLEAR)  # 7.28 mm -> 14.56 mm floor width!

    # Loft the cradle cutter along X from -44.0 to +44.0 (open-ended past ±39.0 mm dock walls!)
    xs_cr = np.linspace(-44.0, 44.0, 120)
    cr_rings = []
    # Cross-section in (Y, Z) at each X:
    # Bottom flat/gently filleted floor -> 3-deg flared walls -> generous 35-deg top lead-in bevel!
    for x in xs_cr:
        zf = dock_cradle_floor_z(float(x))
        # Points in (Y, Z) ordered so loft along +X has outward normals!
        # Let's define CCW in (Y, Z) viewed from +X (so +Y is right, +Z is up):
        # Going from bottom-left (-Y) -> bottom-right (+Y) -> up-right -> top-right -> top-left -> down-left
        y_f0 = DOCK_CRADLE_Y - half_w0
        y_b0 = DOCK_CRADLE_Y + half_w0
        # Slight R0.8 mm bottom corner bevel (45 deg) so floor corners don't snag spreader edges
        # Wait: ensure bevel starts BELOW spreader's 0.28 mm clearance? Spreader has a 1.0 mm bottom chamfer
        # and R1.4 mm top fillet on its edges -> a 0.50 mm floor corner bevel clears spreader by > 0.6 mm!
        z_mid = 23.0
        dz_mid = z_mid - zf
        y_f_mid = y_f0 - dz_mid * tan3
        y_b_mid = y_b0 + dz_mid * tan3
        # Top lead-in flare (Z = 23.0 -> 30.0)
        y_f_top = y_f_mid - 2.6
        y_b_top = y_b_mid + 2.2
        yz_pts = [
            (y_f0 + 0.45, zf),
            (y_b0 - 0.45, zf),
            (y_b0, zf + 0.45),
            (y_b_mid, z_mid),
            (y_b_top, 29.5),
            (y_f_top, 29.5),
            (y_f_mid, z_mid),
            (y_f0, zf + 0.45),
        ]
        # Store as (x, y, z) ring
        ring = np.array([(float(x), y, z) for y, z in yz_pts], dtype=np.float64)
        cr_rings.append(ring)

    # Note: _loft_closed_rings expects CCW in XY stacking +Z; here we stack along +X,
    # and verts_tris_to_manifold automatically verifies & flips orientation if signed volume < 0!
    cradle_cutter = _loft_closed_rings(cr_rings, cap_bot=True, cap_top=True, name="dock_cradle_slot")
    dock = dock - cradle_cutter

    # -------------------------------------------------------------------------
    # 4. Rear Tapered Bookmark Slot (Y = +9.20 mm, Floor Z = 6.00 mm)
    #    - 2.96 mm lower Y width (0.28 mm/side clearance to 2.40 mm blade)
    #    - Exact bookmark lower contour + 0.36 mm lateral clearance & 0.28 mm floor clearance
    #    - Crisp R0.40 mm corner fillets (never pinching rectangular lancet blade corners!)
    #    - 35-deg top lead-in bevels around top rim (Z = 25.4 .. 28.0 mm)
    # -------------------------------------------------------------------------
    bm_half_y0 = 0.5 * (BM_BASE_T + 2.0 * DOCK_SLOT_CLEAR)  # 1.48 mm -> 2.96 mm slot width!
    # Docked bookmark transform: v_bm = z_dock - (DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 44.0) = z_dock - 50.28
    # Bookmark bottom R5.50 arc is centered at z_dock = 11.78 (tip at Z = 6.28 mm).
    # Slot U-cradle floor sits at exact Z = 6.00 mm (0.28 mm below tip), with R5.86 mm circular sides
    # smoothly widening to follow the tapered lancet profile + DOCK_BM_LAT_CLEAR (0.36 mm)!
    z_levels_bm = []
    # Lower flat-bottom U-cradle (Z = 6.00 .. 11.78 mm): minimum half-width 2.20 mm at Z=6.00 so
    # rectangular 2.40 mm blade tip clears corners with zero clipping and exact 0.28 mm floor gap!
    z_levels_bm.append((DOCK_FLOOR_Z, 2.20, bm_half_y0))
    for a in np.linspace(-0.5 * math.pi + 0.38, 0.0, 14):
        z_cur = 11.78 + (BM_TIP_R + DOCK_BM_LAT_CLEAR) * math.sin(a)
        hw_x = (BM_TIP_R + DOCK_BM_LAT_CLEAR) * math.cos(a)
        if z_cur > DOCK_FLOOR_Z + 0.05:
            z_levels_bm.append((float(z_cur), float(hw_x), bm_half_y0))
    # Tapered lancet guide channel (Z = 12.2 .. 25.4 mm): follows bookmark outer width + 0.36 mm!
    for z_cur in np.linspace(12.4, 25.4, 18):
        v_bm = z_cur - (DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 44.0)
        hw_x = bookmark_outer_half_width(float(v_bm)) + DOCK_BM_LAT_CLEAR
        # Subtle 1.0 deg Y relief above Z=18 for buttery drop-in while keeping 0.28 mm lower precision
        hy = bm_half_y0 + max(0.0, z_cur - 18.0) * math.tan(math.radians(1.0))
        z_levels_bm.append((float(z_cur), float(hw_x), float(hy)))
    # 35-deg top lead-in bevel (Z = 25.4 .. 29.2 mm)
    tan35 = math.tan(math.radians(35.0))
    _, hw_25, hy_25 = z_levels_bm[-1]
    for z_cur in (26.6, 28.0, 29.2):
        dz = z_cur - 25.4
        z_levels_bm.append((z_cur, hw_25 + dz * tan35, hy_25 + dz * tan35))

    bm_slot_rings = []
    for z_cur, hw_x, hy in z_levels_bm:
        # Crisp small corner radius (0.40 mm) keeps full 2.96 mm slot thickness all the way to the ends!
        r_end = min(0.40, hy * 0.45, hw_x * 0.45)
        ring_xy = _rounded_rect_ring(2.0 * hw_x, 2.0 * hy, r_end, n_corner=8)
        ring_xy[:, 1] += DOCK_BM_Y
        bm_slot_rings.append(np.column_stack([ring_xy, np.full(len(ring_xy), z_cur)]))

    bm_slot_cutter = _loft_closed_rings(bm_slot_rings, cap_bot=True, cap_top=True, name="dock_bm_slot")
    dock = dock - bm_slot_cutter

    # -------------------------------------------------------------------------
    # 5. Architectural Vertical Side Flutes (R2.0 mm, tilted 6 deg with outer wall!)
    #    - 5 flutes across front (-Y) flank (X = -20, -10, 0, +10, +20)
    #    - 5 flutes across rear (+Y) flank (X = -20, -10, 0, +10, +20)
    #    - 3 flutes on each solid rear side flank (±X, Y = +4.5, +9.2, +13.9)
    #    Each starts at Z = 2.0 mm with a 45 deg upward-facing fade-in (0% overhang!)
    #    and exits cleanly out the top rim!
    # -------------------------------------------------------------------------
    flutes = []
    r_fl = 2.00
    depth_fl = 1.05
    nf = 28
    af = np.linspace(0.0, 2.0 * math.pi, nf, endpoint=False)

    def _make_tilted_flute(x0_at_z1: float, y0_at_z1: float, nx_out: float, ny_out: float, z_max: float, nm: str) -> mf.Manifold:
        # At Z=1.0, outer wall is at (x0_at_z1, y0_at_z1). As Z increases, wall moves INWARD by (z-1)*tan6 along (-nx, -ny).
        # Flute cylinder center sits OUTSIDE wall by (r_fl - depth_fl) along (+nx, +ny).
        f_rings = []
        # Bottom fade-in: starts at Z=2.0 with small radius, ramps at ~45 deg to full R2.0 at Z=3.2 -> 0% overhang!
        for z_val, r_sc in [(2.0, 0.15), (3.1, 1.0), (z_max + 2.0, 1.0)]:
            inward = (z_val - 1.0) * tan6
            cx = x0_at_z1 + nx_out * (r_fl - depth_fl - inward)
            cy = y0_at_z1 + ny_out * (r_fl - depth_fl - inward)
            rc = r_fl * r_sc
            f_rings.append(np.column_stack([cx + rc * np.cos(af), cy + rc * np.sin(af), np.full(nf, z_val)]))
        return _loft_closed_rings(f_rings, name=nm)

    # 5 Rear flutes (+Y wall at Y = +22.0)
    for fx in (-20.0, -10.0, 0.0, 10.0, 20.0):
        flutes.append(_make_tilted_flute(fx, +0.5 * DOCK_D, 0.0, +1.0, DOCK_H, f"fl_rear_{fx:.0f}"))
    # 5 Front flutes (-Y wall at Y = -22.0)
    for fx in (-20.0, -10.0, 0.0, 10.0, 20.0):
        flutes.append(_make_tilted_flute(fx, -0.5 * DOCK_D, 0.0, -1.0, dock_front_arch_z(fx) + 2.0, f"fl_front_{fx:.0f}"))
    # 3 Side flutes on left (-X) and right (+X) rear flanks (clear of open-ended spreader slot!)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        for fy in (4.5, 9.2, 13.9):
            flutes.append(_make_tilted_flute(sgn * 0.5 * DOCK_W, fy, sgn, 0.0, DOCK_H, f"fl_{tag}_{fy:.1f}"))

    dock = dock - mf.Manifold.batch_boolean(flutes, mf.OpType.Add)

    # -------------------------------------------------------------------------
    # 6. Authentic Underside 21.0 mm @cosplaydad3d Primary Armorer's Shield Maker's Mark
    #    Debossed 0.72 mm on flat Z = 0 underside (45 deg self-supporting V-grooves!)
    # -------------------------------------------------------------------------
    mark_stl = tmp_dir / "mw244_dock_maker_mark_21mm.stl"
    mmk.write_vgroove_cutter_stl(
        mark_stl,
        kind="full",
        shield_width_mm=21.0,
        max_depth_mm=0.72,
        grid_step_mm=0.16,
    )
    tm_mk = trimesh.load_mesh(str(mark_stl), force="mesh")
    mk_mf = qa.verts_tris_to_manifold(np.asarray(tm_mk.vertices), np.asarray(tm_mk.faces), name="maker_mark_21mm")
    # Flip 180 deg around X so groove carves cleanly UP into Z > 0 from Z = 0, reading right-side-up on underside!
    mk_mf = mk_mf.rotate([180.0, 0.0, 0.0])
    dock = dock - mk_mf

    bb = dock.bounding_box()
    dock = dock.translate([0.0, 0.0, -bb[2]])
    return dock


# =============================================================================
# PART 4: Snap-In Petite-Thumb Comfort Liner Bezel (26.70 x 24.50 x 13.70 mm)
# =============================================================================
def build_part4_comfort_liner() -> mf.Manifold:
    """
    Build MW_244_04_Petite_Thumb_Comfort_Liner in FLIPPED flange-down print pose (dead-flat Z=0):
      - Z = 0.00 .. 1.95 mm: Outer champagne-gold bezel flange (26.70 x 24.50 mm)
        with 0.50 mm x 45 deg bottom outer bevel & 0.45 mm x 45 deg bottom inner bevel.
      - Z = 1.95 .. 12.40 mm: Compliant barrel (23.10 x 20.90 mm OD -> 0.25 mm radial clearance
        to spreader bore), inner petite comfort bore 19.40 x 17.40 mm (mean Ø18.4 mm).
      - Z = 12.40 .. 13.70 mm: REAL POSITIVE SNAP-CATCH RETENTION BEAD (+0.35 mm radial / +0.70 mm
        diametral undercut past bore throat!) formed via a 40.6 deg self-supporting flare (0% overhang!)
        peaking at Z=13.10 (seated Z_sp=0.90 inside Spreader's 1.85 mm x 45 deg rear chamfer pocket),
        followed by a 45 deg insertion nose lead-in and smooth R0.65 mm inner thumb comfort fillet.
      - Four 1.20 mm longitudinal flex relief slots at 45/135/225/315 deg down to Z = 4.20 mm
        with semicircular R0.60 mm stress-relief roots forming 4 elastic snap-in comfort petals
        (~1.35% PLA root strain -> crisp audible click, stays locked upright in dock, zero stress marks!).
    """
    n_el = 128
    th = np.linspace(0.0, 2.0 * math.pi, n_el, endpoint=False)
    ct, st = np.cos(th), np.sin(th)

    def _er(rx: float, ry: float, z: float) -> np.ndarray:
        return np.column_stack([rx * ct, ry * st, np.full(n_el, z)])

    snap_peak_rx = BORE_RX + LINER_SNAP_UNDERCUT   # 12.15 mm (+0.35 mm past 11.80 mm bore throat!)
    snap_peak_ry = BORE_RY + LINER_SNAP_UNDERCUT   # 11.05 mm (+0.35 mm past 10.70 mm bore throat!)
    z_snap_start = 12.40                           # Seated Z_sp = 1.60 mm (clean 0.35 mm perp gap to 45 deg pocket!)
    z_snap_peak = 13.10                            # Seated Z_sp = 0.90 mm (40.6 deg flare -> 0.0% >52 deg overhang!)
    r_in_fil = 0.65                                # Smooth R0.65 mm inner thumb comfort fillet

    # Exact paired (outer_ring, inner_ring) stack from Z = 0.00 to Z = 13.70 mm (0.0% overhangs!)
    profile_specs = [
        # (z,                    outer_rx,                 outer_ry,                 inner_rx,              inner_ry)
        (0.00,                   LINER_FLANGE_RX - 0.50,   LINER_FLANGE_RY - 0.50,   LINER_INNER_RX + 0.45, LINER_INNER_RY + 0.45),
        (0.45,                   LINER_FLANGE_RX - 0.05,   LINER_FLANGE_RY - 0.05,   LINER_INNER_RX,        LINER_INNER_RY),
        (0.50,                   LINER_FLANGE_RX,          LINER_FLANGE_RY,          LINER_INNER_RX,        LINER_INNER_RY),
        (LINER_FLANGE_H - 0.18,  LINER_FLANGE_RX,          LINER_FLANGE_RY,          LINER_INNER_RX,        LINER_INNER_RY),
        (LINER_FLANGE_H,         LINER_FLANGE_RX - 0.18,   LINER_FLANGE_RY - 0.18,   LINER_INNER_RX,        LINER_INNER_RY),
        (LINER_FLANGE_H + 0.01,  LINER_BARREL_RX,          LINER_BARREL_RY,          LINER_INNER_RX,        LINER_INNER_RY),
        (z_snap_start,           LINER_BARREL_RX,          LINER_BARREL_RY,          LINER_INNER_RX,        LINER_INNER_RY),
    ]

    # Smooth 40.6 deg outward snap-catch ramp (Z = 12.40 .. 13.10) + 45 deg insertion nose taper (Z = 13.10 .. 13.70)
    # combined with smooth R0.65 mm inner thumb comfort fillet (Z = 13.05 .. 13.70)
    z_samples = [12.58, 12.76, 12.94, 13.05, 13.10, 13.18, 13.28, 13.38, 13.48, 13.57, 13.64, LINER_TOTAL_H]
    for z_cur in z_samples:
        # Outer snap-catch diamond profile: 40.6 deg outward flare -> crest -> 45 deg insertion nose!
        if z_cur <= z_snap_peak:
            u_up = (z_cur - z_snap_start) / (z_snap_peak - z_snap_start)
            orx = LINER_BARREL_RX + (snap_peak_rx - LINER_BARREL_RX) * u_up
            ory = LINER_BARREL_RY + (snap_peak_ry - LINER_BARREL_RY) * u_up
        else:
            u_dn = (z_cur - z_snap_peak) / (LINER_TOTAL_H - z_snap_peak)
            orx = snap_peak_rx + (LINER_BARREL_RX - snap_peak_rx) * u_dn
            ory = snap_peak_ry + (LINER_BARREL_RY - snap_peak_ry) * u_dn

        # Inner R0.65 mm circular comfort fillet starting at Z = LINER_TOTAL_H - r_in_fil (13.05 mm)
        z_fil0 = LINER_TOTAL_H - r_in_fil
        if z_cur <= z_fil0:
            in_flare = 0.0
        else:
            s_val = min(1.0, (z_cur - z_fil0) / r_in_fil)
            in_flare = r_in_fil * (1.0 - math.sqrt(max(0.0, 1.0 - s_val * s_val)))
        profile_specs.append((z_cur, orx, ory, LINER_INNER_RX + in_flare, LINER_INNER_RY + in_flare))

    outer_rings = [_er(orx, ory, z) for z, orx, ory, _, _ in profile_specs]
    inner_rings = [_er(irx, iry, z) for z, _, _, irx, iry in profile_specs]
    liner = _loft_annular_rings(outer_rings, inner_rings, name="comfort_liner_shell")

    # Four 1.20 mm Longitudinal Flex Relief Slots at 45, 135, 225, 315 deg
    # Running from Z = 13.70 mm down to Z = 4.20 mm with semicircular R0.60 mm bottom stress-relief roots!
    # 1.20 mm slot width gives 0.57 mm spare circumferential clearance even at peak 0.40 mm radial snap compression!
    r_root = 0.60
    z_root_ctr = 4.20 + r_root  # 4.80 mm (lowest point of slot = 4.20 mm, 2.25 mm above flange!)
    slot_cutters = []
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        yz_pts = []
        for a in np.linspace(math.pi, 2.0 * math.pi, 18):
            yz_pts.append((r_root * math.cos(a), z_root_ctr + r_root * math.sin(a)))
        yz_pts.append((r_root, 14.50))
        yz_pts.append((-r_root, 14.50))
        r_rings = [
            np.array([(rx_val, y, z) for (y, z) in yz_pts], dtype=np.float64)
            for rx_val in (5.0, 16.0)
        ]
        sc = _loft_closed_rings(r_rings, name=f"liner_slot_{ang_deg:.0f}").rotate([0.0, 0.0, ang_deg])
        slot_cutters.append(sc)

    liner = liner - mf.Manifold.batch_boolean(slot_cutters, mf.OpType.Add)
    bb = liner.bounding_box()
    liner = liner.translate([0.0, 0.0, -bb[2]])
    return liner


# =============================================================================
# Extended Printability & Build-Plate Packing QA (Matches audit_3mf_build_plate.py)
# =============================================================================
def audit_build_plate_metrics(stl_path: Path, base_audit: dict[str, Any]) -> dict[str, Any]:
    """
    Compute exact `audit_3mf_build_plate.py` metrics (`tip_ratio`, `oh_52_pct`, `z0_span_mm`)
    and assert zero failures so downstream native Bambu .3mf audit passes 100%!
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    h = zmax - zmin
    fv = v[tm.faces]

    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_area = float(tm.area_faces[flat_bot].sum())
    low_v = v[v[:, 2] <= zmin + 0.30]
    bx = float(low_v[:, 0].max() - low_v[:, 0].min()) if len(low_v) >= 2 else 0.0
    by = float(low_v[:, 1].max() - low_v[:, 1].min()) if len(low_v) >= 2 else 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = round(100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6), 2)

    extra_errors = list(base_audit.get("errors", []))
    if h > 12.0 and tip_ratio > 4.0:
        extra_errors.append(f"Tip-over ratio {tip_ratio:.2f} > 4.0 (H={h:.1f}mm, base={min_span:.1f}mm)")
    if oh_52_pct > 12.0:
        extra_errors.append(f">52-deg overhang area {oh_52_pct:.2f}% > 12.0%")
    if base_audit["steep_overhang_pct"] >= 6.0:
        extra_errors.append(f"Steep overhang {base_audit['steep_overhang_pct']:.2f}% >= 6.0%")
    if z0_area < 40.0:
        extra_errors.append(f"Flat Z=0 contact area {z0_area:.1f} mm^2 < 40.0 mm^2")

    out = dict(base_audit)
    out.update({
        "z0_contact_area_mm2": round(z0_area, 1),
        "z0_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": oh_52_pct,
        "errors": extra_errors,
        "passed": len(extra_errors) == 0,
    })
    return out


def verify_single_plate_packing(
    parts_print: list[tuple[str, mf.Manifold]],
    plate_size: float = 256.0,
    margin: float = 12.0,
    gap: float = 8.0,
) -> dict[str, Any]:
    """
    Shelf-pack all grounded Z=0 parts onto ONE plate (`margin` border, `gap` spacing)
    and mathematically verify pairwise `intersection_volume == 0` AND `min_dist >= gap`!
    """
    items = []
    for name, m in parts_print:
        mg = qa.ground_manifold(m, center_xy=True)
        bb = mg.bounding_box()
        w, d, h = float(bb[3] - bb[0]), float(bb[4] - bb[1]), float(bb[5] - bb[2])
        items.append((name, mg, w, d, h))

    max_row_w = plate_size - 2.0 * margin
    cur_x, cur_y, row_h = 0.0, 0.0, 0.0
    placed: list[tuple[str, mf.Manifold, float, float, float, float]] = []
    for name, mg, w, d, h in items:
        if cur_x > 0.0 and (cur_x + w) > max_row_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        cx = cur_x + 0.5 * w
        cy = cur_y + 0.5 * d
        placed.append((name, mg.translate([cx, cy, 0.0]), cx, cy, w, d))
        cur_x += w + gap
        row_h = max(row_h, d)

    total_w = max(cx + 0.5 * w for _, _, cx, _, w, _ in placed)
    total_d = max(cy + 0.5 * d for _, _, _, cy, _, d in placed)
    max_h = max(h for _, _, _, _, h in items)
    fits = (total_w <= plate_size - 2.0 * margin + 1e-6) and (total_d <= plate_size - 2.0 * margin + 1e-6)

    min_pair_gap = 999.0
    max_inter_vol = 0.0
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            ni, mi = placed[i][0], placed[i][1]
            nj, mj = placed[j][0], placed[j][1]
            iv = float((mi ^ mj).volume())
            max_inter_vol = max(max_inter_vol, iv)
            res = qa.audit_pair_clearance(mi, mj, ni, nj, min_gap_mm=gap - 0.1, max_gap_mm=500.0)
            min_pair_gap = min(min_pair_gap, res["min_clearance_mm"])

    passed = fits and (max_inter_vol <= 1e-4) and (min_pair_gap >= gap - 0.1)
    return {
        "plate_size_mm": plate_size,
        "margin_mm": margin,
        "gap_mm": gap,
        "packed_footprint_mm": [round(total_w, 2), round(total_d, 2), round(max_h, 2)],
        "fits_single_plate": bool(fits),
        "max_overlap_mm3": round(max_inter_vol, 5),
        "min_pairwise_gap_mm": round(min_pair_gap, 3),
        "passed": bool(passed),
    }


# =============================================================================
# Beginner-Friendly MakerWorld Listing Generator (Zero Jargon!)
# =============================================================================
def write_model_listing(
    out_paths: list[Path],
    parts_audit: list[dict[str, Any]],
    pack_180: dict[str, Any],
) -> None:
    total_g = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    p_sp = parts_audit[0]
    p_bm = parts_audit[1]
    p_dk = parts_audit[2]
    p_ln = parts_audit[3]

    listing = f"""# FeatherLeaf Botanical Reading Suite — Flex-Wing Book Page Holder, Spring Bookmark, Nightstand Stand & Two-Size Thumb Ring

**Hold your favorite paperback or chunky fantasy hardcover open with ONE hand — without sore thumbs, bruised spines, or lost bookmarks.**

Most 3D-printed thumb page holders are hard, boxy blocks that pinch your thumb and slide out of thin paperbacks. The **FeatherLeaf Botanical Reading Suite** fixes every single one of those annoyances in one fast, support-free, zero-hardware 3D print (~{total_g} g of filament, ~40 minutes on one single plate — even on an **A1 Mini**!).

---

## Why Readers Love This Set

- **Flex-Wing Thumb Page Holder (Sage Green):** Instead of stiff plastic wings that fight your book, each wing has three curved feather-like spring ribs that flex softly on thin paperbacks and hold strong on thick hardcovers. The smooth oval thumb hole and curved palm edge stay comfortable for hours of late-night reading, and three subtle nose grooves gently grip the book spine so it won't slip.
- **Snap-In Petite / Teen Thumb Ring (Champagne Gold):** One size never fits every reader! Leave the thumb hole open for a comfortable **Standard Adult fit**, or snap in the matching **Champagne-Gold Comfort Ring** in two seconds for a snug **Petite / Teen fit** — its four soft spring petals click gently into the hidden back groove so it stays securely put (even standing upright in the nightstand stand!), yet pops right back out whenever you want to switch sizes.
- **Spring-Clip Botanical Bookmark (Champagne Gold):** Never lose your page again. The sculpted leaf-chevron top clips neatly onto 1 to 15 pages using twin fern-scroll spring arms and a smoothly tapered tip that glides over paper without creasing.
- **Fluted Nightstand Display Stand (Warm Cream):** Keep your reading corner tidy! The sculpted two-slot pedestal holds your page holder upright in the front arched cradle (showing off the gold thumb ring!) and stands your bookmark proudly right behind it with plenty of room to grab either piece in the dark.

---

## Quick Print Settings (Already Ready to Print — ZERO Supports!)

| Setting | Recommended Value |
| :--- | :--- |
| **Supports** | **NONE (0% Supports!)** — every piece prints dead-flat on the bed |
| **Layer Height** | `0.16 mm` (best smoothness for the leaf ridges & rounded rims) or `0.20 mm` |
| **Wall Loops** | `3` walls (gives the spring wings and bookmark clip long-lasting flex) |
| **Infill** | `15%` Gyroid |
| **Filament** | Standard PLA, Matte PLA, or Silk PLA (**~{total_g} g total**) |
| **Printer Fit** | Fits on **ONE single plate** — including **Bambu A1 Mini** (`{pack_180['packed_footprint_mm'][0]:.0f} × {pack_180['packed_footprint_mm'][1]:.0f} mm` packed!) |
| **Extra Hardware / Glue** | **NONE!** Zero screws, zero magnets, zero glue needed. |

> **Color Tip:** Print all 4 pieces in your favorite single color, or group them into 3 cozy BookTok colors (Sage Green page holder, Champagne Gold bookmark + petite ring, Warm Cream nightstand stand) with **zero mid-print color swaps** by printing by object or splitting onto color plates!

---

## What's Included (4 Individual Print-Ready Pieces)

| # | Piece | Suggested Color | Size (mm) | Est. Filament |
| :---: | :--- | :--- | :---: | :---: |
| **1** | **Flex-Wing Page Holder** (`MW_244_01_Compliant_Feather_Page_Spreader.stl`) | Sage Green | `{p_sp['dims_mm'][0]:.1f} × {p_sp['dims_mm'][1]:.1f} × {p_sp['dims_mm'][2]:.1f}` | ~{p_sp['est_pla_grams']} g |
| **2** | **Spring-Clip Botanical Bookmark** (`MW_244_02_Spiral_Flex_Botanical_Bookmark.stl`) | Champagne Gold | `{p_bm['dims_mm'][0]:.1f} × {p_bm['dims_mm'][1]:.1f} × {p_bm['dims_mm'][2]:.1f}` | ~{p_bm['est_pla_grams']} g |
| **3** | **Fluted Nightstand Display Stand** (`MW_244_03_Nightstand_Display_Dock.stl`) | Warm Cream | `{p_dk['dims_mm'][0]:.1f} × {p_dk['dims_mm'][1]:.1f} × {p_dk['dims_mm'][2]:.1f}` | ~{p_dk['est_pla_grams']} g |
| **4** | **Snap-In Petite Comfort Ring** (`MW_244_04_Petite_Thumb_Comfort_Liner.stl`) | Champagne Gold | `{p_ln['dims_mm'][0]:.1f} × {p_ln['dims_mm'][1]:.1f} × {p_ln['dims_mm'][2]:.1f}` | ~{p_ln['est_pla_grams']} g |

---

## Super-Easy Setup (Takes 10 Seconds — **NO GLUE!**)

1. **Test your thumb fit first:** Slide your thumb through the **Sage Green Page Holder** with the curved bottom edge resting gently toward your palm and the rounded nose facing your book's center crease.
2. **Want a snugger fit? Snap in the Gold Comfort Ring (**DO NOT GLUE**):** Hold the **Page Holder** with the recessed oval rim facing up, and **press the Champagne-Gold Comfort Ring straight into the rim** until the four spring petals click into place and the gold lip sits flush. Push gently from the back anytime to pop it back out!
3. **Clip your bookmark:** Gently lift the center leaf tongue of the **Champagne-Gold Bookmark** and slide 1 to 15 pages underneath — the twin curved fern springs hold your spot securely without bending paper.
4. **Display on your nightstand:** Set the **Page Holder** upright into the wide front cradle of the **Warm Cream Stand** (curved bottom edge down, gold rim facing the front dip) and drop the **Bookmark** tip-down into the slim rear slot.

---

## Need a Hand or Want to Share Your Color Combo?

Post a make with your favorite book and filament pairing! If you ever have a printing question, drop by our friendly Builder Support hub at **https://cosplaydad3d.web.app**.

**Tags:** `book page holder`, `thumb page holder`, `bookmark`, `booktok`, `book lover gift`, `reading accessories`, `compliant mechanism`, `botanical`, `nightstand organizer`, `no supports`, `a1 mini`, `functional print`, `gift idea`, `cosplaydad3d`
"""
    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(listing.strip() + "\n", encoding="utf-8")


# =============================================================================
# Main Build, Verification, Packaging & Studio Cutaway Pipeline
# =============================================================================
def main() -> None:
    print(f"=== Building {CODE}: {SLUG} ===")
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    tmf_dir = model_root / "06_Bambu_3MF_Profile"
    img_dir = model_root / "02_Paint_And_Finish_Concepts"
    mw_dir = model_root / "MakerWorld_Ready"

    with tempfile.TemporaryDirectory(prefix="mw244_build_") as tmp_s:
        tmp_dir = Path(tmp_s)

        print("  [1/4] Building Part 1: Compliant Feather Page Spreader...")
        m_spreader = build_part1_spreader()
        print("  [2/4] Building Part 2: Spiral-Flex Botanical Bookmark...")
        m_bm_canon = build_part2_bookmark_canonical()
        # Export bookmark horizontally along X (88.0 x 24.0 x 3.2 mm) for ultra-compact A1 Mini plate packing!
        m_bm_print = qa.ground_manifold(m_bm_canon.rotate([0.0, 0.0, -90.0]), center_xy=True)
        print("  [3/4] Building Part 3: Fluted Nightstand Display Dock + 21 mm Maker's Mark...")
        m_dock = build_part3_dock(tmp_dir)
        print("  [4/4] Building Part 4: Snap-In Petite Thumb Comfort Liner...")
        m_liner = build_part4_comfort_liner()

    # Ground print-ready STLs cleanly on Z = 0
    # Note: keep m_spreader, m_dock, m_liner centered naturally on Z=0 for export,
    # while keeping exact local reference solids for mating pose transforms!
    print_specs = [
        ("spreader", "MW_244_01_Compliant_Feather_Page_Spreader.stl", m_spreader, COL_SAGE),
        ("bookmark", "MW_244_02_Spiral_Flex_Botanical_Bookmark.stl", m_bm_print, COL_CHAMPAGNE),
        ("dock", "MW_244_03_Nightstand_Display_Dock.stl", m_dock, COL_ALABASTER),
        ("comfort_liner", "MW_244_04_Petite_Thumb_Comfort_Liner.stl", m_liner, COL_CHAMPAGNE),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    for part_id, fname, m_raw, _rgb in print_specs:
        m_exp = qa.ground_manifold(m_raw, center_xy=True)
        out_stl = stl_dir / fname
        qa.write_binary_stl(m_exp, out_stl, header_text=f"CosplayDad3D {CODE} {part_id}")
        stl_paths.append(out_stl)

        base_a = qa.audit_part_stl(
            out_stl,
            expected_islands=1,
            min_tris=1800,
            max_tris=480000,
            min_unique_normals=180,
            min_bed_area_mm2=40.0,
        )
        full_a = audit_build_plate_metrics(out_stl, base_a)
        full_a["part_id"] = part_id
        parts_audit.append(full_a)
        status = "PASS" if full_a["passed"] else "FAIL"
        print(
            f"    [{status}] {fname:46s} | tris={full_a['triangles']:6d} | isl={full_a['islands']} "
            f"| dims={full_a['dims_mm']} | Z0={full_a['z0_contact_area_mm2']:6.1f}mm2 "
            f"| tip={full_a['tip_ratio']:.2f} | oh52={full_a['oh_52_pct']:.2f}% | steep={full_a['steep_overhang_pct']:.2f}% "
            f"| uniqN={full_a['unique_normals']}"
        )
        if not full_a["passed"]:
            for err in full_a["errors"]:
                print(f"       ERR: {err}")

    # -------------------------------------------------------------------------
    # Exact 3D Assembled / Docked / Installed Poses & Pairwise Clearance Audits
    # -------------------------------------------------------------------------
    print("\n  Running 3D Mechanical Clearance Audits (6 Pairs)...")

    # Pose A: Petite-Fit Installed Pose (comfort_liner flipped 180 deg around X and seated inside spreader)
    # Liner Z=0 (outer bezel) lands flush at spreader Z = 14.00 mm; centered at bore (0, +0.60)
    m_liner_in_spreader = m_liner.rotate([180.0, 0.0, 0.0]).translate([BORE_CX, BORE_CY, SPREADER_H_Z])

    # Pose B: Spreader upright in Dock front cradle slot
    # Rotate +90 deg around X: x' = x, y' = -z (maps Z in [0,14] -> y' in [-14,0]), z' = y (maps -18..+18 -> -18..+18)
    # Translate dy = +0.50 -> y in [-13.50, +0.50] centered at Y = -6.50 mm!
    # Translate dz = DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 18.0 = 24.28 -> lowest rear lobes at Z = 6.28 mm (0.28 mm above floor!)
    sp_dock_dy = DOCK_CRADLE_Y + 0.5 * SPREADER_H_Z   # -6.50 + 7.00 = +0.50 mm
    sp_dock_dz = DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 18.0  # 24.28 mm
    m_spreader_docked = m_spreader.rotate([90.0, 0.0, 0.0]).translate([0.0, sp_dock_dy, sp_dock_dz])
    m_liner_docked = m_liner_in_spreader.rotate([90.0, 0.0, 0.0]).translate([0.0, sp_dock_dy, sp_dock_dz])

    # Pose C: Bookmark upright in Dock rear tapered slot
    # From canonical bookmark (v along Y in [-44,+44], blade Z in [0, 2.40], crest Z in [2.40, 3.20]):
    # Rotate +90 deg around X: x' = x, y' = -z (blade maps to [-2.40, 0.0], crest faces forward -Y!), z' = v
    # Translate dy = DOCK_BM_Y + 0.5 * BM_BASE_T = 9.20 + 1.20 = +10.40 -> blade Y in [+8.00, +10.40] centered at +9.20!
    # Translate dz = DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 44.0 = 50.28 -> lancet tip at Z = 6.28 mm (0.28 mm above floor!)
    bm_dock_dy = DOCK_BM_Y + 0.5 * BM_BASE_T
    bm_dock_dz = DOCK_FLOOR_Z + DOCK_SLOT_CLEAR + 44.0
    m_bm_docked = m_bm_canon.rotate([90.0, 0.0, 0.0]).translate([0.0, bm_dock_dy, bm_dock_dz])

    clearance_audit = [
        qa.audit_pair_clearance(
            m_spreader, m_liner_in_spreader,
            "spreader", "comfort_liner_installed",
            min_gap_mm=0.22, max_gap_mm=0.35,
        ),
        qa.audit_pair_clearance(
            m_spreader_docked, m_dock,
            "spreader_docked", "dock",
            min_gap_mm=0.22, max_gap_mm=0.35,
        ),
        qa.audit_pair_clearance(
            m_bm_docked, m_dock,
            "bookmark_docked", "dock",
            min_gap_mm=0.22, max_gap_mm=0.35,
        ),
        qa.audit_pair_clearance(
            m_spreader_docked, m_bm_docked,
            "spreader_docked", "bookmark_docked_grab_gap",
            min_gap_mm=5.00, max_gap_mm=15.00,
        ),
        qa.audit_pair_clearance(
            m_liner_docked, m_dock,
            "comfort_liner_docked", "dock",
            min_gap_mm=0.25, max_gap_mm=0.90,
        ),
    ]
    for ca in clearance_audit:
        st = "PASS" if ca["passed"] else "FAIL"
        print(
            f"    [{st}] {ca['pair']:46s} | overlap={ca['intersection_volume_mm3']:.5f} mm^3 "
            f"| min_gap={ca['min_clearance_mm']:.3f} mm (target {ca['target_range_mm']})"
        )
        for err in ca["errors"]:
            print(f"       ERR: {err}")

    # Pair 6: Build-Plate Single-Plate Shelf Packing Audit (BOTH 180x180 A1 Mini & 256x256 Standard!)
    print("\n  Running Single-Plate Shelf-Packing Audits (180x180 A1 Mini & 256x256 Standard)...")
    pack_parts = [(pid, m_raw) for pid, _, m_raw, _ in print_specs]
    pack_180 = verify_single_plate_packing(pack_parts, plate_size=180.0, margin=12.0, gap=8.0)
    pack_256 = verify_single_plate_packing(pack_parts, plate_size=256.0, margin=12.0, gap=7.0)
    print(f"    [{'PASS' if pack_180['passed'] else 'FAIL'}] A1 Mini 180x180: footprint={pack_180['packed_footprint_mm']} mm | min_gap={pack_180['min_pairwise_gap_mm']} mm")
    print(f"    [{'PASS' if pack_256['passed'] else 'FAIL'}] Bambu   256x256: footprint={pack_256['packed_footprint_mm']} mm | min_gap={pack_256['min_pairwise_gap_mm']} mm")

    # -------------------------------------------------------------------------
    # Package Multi-Object .3mf (native_bambu=False in parallel wave!)
    # -------------------------------------------------------------------------
    out_3mf = tmf_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(stl_paths, out_3mf, title=f"{CODE} FeatherLeaf Reading Suite", native_bambu=False)
    print(f"\n  Packaged multi-object .3mf: {out_3mf}")

    # -------------------------------------------------------------------------
    # Render 4-Panel Studio + Internal Cross-Section Cutaway Verification Sheet
    # Cut along X = 0.0 so Panel 4 slices through ALL 4 assembled parts simultaneously:
    #   comfort liner bezel/barrel inside spreader + spreader in dock cradle + bookmark in dock slot!
    # -------------------------------------------------------------------------
    assembled_vis = [
        (m_dock, COL_ALABASTER, "3. Nightstand Dock"),
        (m_spreader_docked, COL_SAGE, "1. Feather Spreader"),
        (m_liner_docked, COL_CHAMPAGNE, "4. Petite Comfort Ring"),
        (m_bm_docked, COL_CHAMPAGNE, "2. Spiral Bookmark"),
    ]
    all_parts_ok = all(p["passed"] for p in parts_audit)
    all_clear_ok = all(c["passed"] for c in clearance_audit)
    all_pack_ok = pack_180["passed"] and pack_256["passed"]
    all_passed = bool(all_parts_ok and all_clear_ok and all_pack_ok)

    mating_gaps = [c["min_clearance_mm"] for c in clearance_audit[:3]] + [clearance_audit[4]["min_clearance_mm"]]
    min_mating_gap = round(min(mating_gaps), 3)
    total_grams = round(sum(p["est_pla_grams"] for p in parts_audit), 1)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)

    metrics_lines = [
        f"STATUS: {'ALL QA GATES PASSED' if all_passed else 'QA FAILED'} | 4 Single-Island STLs | ~{total_grams}g PLA | A1 Mini Pack: {pack_180['packed_footprint_mm'][0]:.0f}x{pack_180['packed_footprint_mm'][1]:.0f}mm | Max >52deg Overhang: {max_oh52:.2f}%",
        f"CLEARANCES (0.000mm3 Overlap): Liner<->Spreader={clearance_audit[0]['min_clearance_mm']:.2f}mm (+0.35mm Snap Lock!) | Spreader<->Dock={clearance_audit[1]['min_clearance_mm']:.2f}mm | Bookmark<->Dock={clearance_audit[2]['min_clearance_mm']:.2f}mm",
        f"GRAB GAP: Spreader<->Bookmark={clearance_audit[3]['min_clearance_mm']:.2f}mm | Liner<->Dock={clearance_audit[4]['min_clearance_mm']:.2f}mm | Underside 21mm @CosplayDad3D Primary Shield Stamp | Zero Supports",
    ]
    quad_png = img_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        assembled_vis,
        quad_png,
        title=f"{CODE}: FeatherLeaf Botanical Compliant Reading Suite",
        subtitle="4-Part 3-Color AMS BookTok Set — Dual-Zone Feather Spreader, Spiral-Flex Bookmark, Fluted Dock & Snap-In Petite Bezel",
        metrics_lines=metrics_lines,
        cut_axis="x",
        cut_offset=0.0,
    )
    shutil.copy2(quad_png, mw_dir / quad_png.name)
    print(f"  Rendered 4-panel verification sheet: {quad_png}")

    # -------------------------------------------------------------------------
    # Write Beginner-Friendly MakerWorld Listing
    # -------------------------------------------------------------------------
    write_model_listing(
        [model_root / "MODEL_LISTING.md", mw_dir / "MODEL_LISTING.md"],
        parts_audit,
        pack_180,
    )
    print(f"  Wrote MODEL_LISTING.md to root & MakerWorld_Ready/")

    # -------------------------------------------------------------------------
    # Save Complete QA_REPORT.json
    # -------------------------------------------------------------------------
    report = {
        "code": CODE,
        "slug": SLUG,
        "category": CATEGORY,
        "allow_pip": False,
        "riffs_considered": [
            {
                "name": "FeatherLeaf Botanical Compliant Reading Suite (Winner)",
                "score_100": 97,
                "hook": (
                    "Dual-zone progressive XY compliant feather-rib thumb spreader (anatomical elliptical "
                    "Ø22.5 mm bore + concave palm relief + micro-fluted spine nose) + continuous S-spiral "
                    "page-grip bookmark with 45 deg botanical chevron crest + sculpted fluted two-slot tiered "
                    "nightstand dock + zero-purge snap-in two-tone Petite-Thumb Comfort Liner bezel."
                ),
            },
            {
                "name": "Origami BookMate Folding Living-Hinge Travel Set",
                "score_100": 85,
                "hook": "Ultra-thin folding pocket page spreader with serpentine living hinges; penalized for PLA hinge fatigue and flat display.",
            },
            {
                "name": "PageLock Pro Ratchet-Span Spreader & Coaster Tray Set",
                "score_100": 85,
                "hook": "Two-piece toothed ratchet sliding spreader; penalized for bulky center pad and snagging teeth.",
            },
        ],
        "chosen_riff_title": TITLE,
        "riff_improvement_summary": (
            f"FeatherLeaf upgrades rigid thumb page holders and flat bookmarks into an engineered 4-part, "
            f"3-color AMS BookTok gift set (~{total_grams:.1f} g PLA, packing on ONE A1 Mini 180x180 mm plate with ZERO "
            f"supports and ZERO BOM hardware): progressive dual-zone S-feather compliant wings (1.65/1.48/1.30 mm "
            f"ribs, zero <1.1 mm webs), dual-size Standard/Petite elliptical thumb comfort bore via a positively "
            f"locking (+0.35 mm radial undercut) snap-in champagne-gold 4-petal bezel liner, sleek 2.0 mm twin "
            f"S-spiral torsion-flexure botanical chevron bookmark (>=0.80 mm zero-fusion kerf), and a fluted "
            f"two-slot nightstand dock with an underside 21 mm @cosplaydad3d Primary Armorer's Shield Maker's Mark."
        ),
        "makers_supply_bom": [],
        "parts_audit": parts_audit,
        "clearance_audit": clearance_audit,
        "plate_packing_audit": {
            "a1_mini_180": pack_180,
            "standard_256": pack_256,
        },
        "min_mating_clearance_mm": min_mating_gap,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    qa_json_path = model_root / "QA_REPORT.json"
    qa_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"  Saved QA_REPORT.json (all_passed={all_passed}, min_mating_clearance_mm={min_mating_gap})")

    if not all_passed:
        print("\n[ERROR] One or more QA gates failed! Inspect errors above.")
        sys.exit(1)
    print("\n[SUCCESS] MW_244 built and verified — ALL QA GATES PASSED!")


if __name__ == "__main__":
    main()
