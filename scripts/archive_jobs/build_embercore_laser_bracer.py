#!/usr/bin/env python3
"""
EmberCore Cyber-Greeble EVA Foam Bracer v2 — Consolidated Low-Part-Count Laser Generator
========================================================================================
v2 Major Engineering Upgrades:
  1. 46% FEWER PARTS (26 -> 14 foam pieces + 1 diffuser) for effortless ~25-30 min build:
     - Merged 4 loose elbow bars (E3A-D) -> 1 single framed louver grille (E3)
     - Merged 4 loose wrist fins (E7/E8) -> 2 framed twin-blade collars (E7L, E7R)
     - Merged 6 separate side flanks (C2/C3/C4) -> 2 unified contoured side shells (C2L, C2R)
  2. @taldomka_-Inspired Hyper-Detailed Glowing Spine Exoskeleton (1-piece E1!):
     - Sculpted biomechanical pinched-waist vertebrae bridges over the glowing EmberCore
     - Flanking beaded eyelet rails with real cut-through bolt eyelets & scored washer rings
     - Cascading swept articulated Y-linkage mechanical claw arms with triangular relief cutouts
     - Laser-scored cooling-fin rake beds underneath on C1
  3. Rich Functional Laser Scoring (C02 Red) Everywhere:
     - Concentric single-line hex bevel scores around EVERY hex cutout on wrist emitter E4
     - Radial tech spokes, recessed chamfer panel borders, and micro-bolt sockets across C1, E3, E4, E5, E6, E7
  4. Hidden Alignment Score Marks (C01 Blue):
     - Inset strictly underneath the next glued foam layer (100% invisible when finished!)

Outputs:
  - Native LightBurn (.lbrn2) files (02_LightBurn_Files/)
  - 1:1 mm Color-Coded SVGs & DXFs <= 300x240mm (03_MakerWorld_BambuSuite_SVGs/)
  - High-Res Labeled Blueprint PNGs + 3D Manifest JSON (04_Blender_3D_Verification/)
"""

from __future__ import annotations

import json
import math
import xml.sax.saxutils as xml_esc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import svgwrite
from shapely.affinity import rotate as shp_rotate, translate as shp_translate
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union


# ============================================================================
# 1. CONICAL FOREARM ANATOMY & LAYER STACKUP PARAMETERS (1:1 MILLIMETERS)
# ============================================================================
BRACER_LEN = 230.0
R_INNER_WRIST = 32.0
R_INNER_ELBOW = 43.5

T_L0 = 5.0                  # Layer 0: Inner Base Shell (5mm black EVA)
T_L1 = 5.0                  # Layer 1: EmberCore LED Chamber Spacer (5mm black EVA)
T_L2 = 2.0                  # Layer 2: Unified Armor Deck & Side Shells (2mm black EVA)
T_L3 = 2.0                  # Layer 3: Hero Exoskeleton & Framed Greebles (2mm black EVA)

DR_L0 = T_L0 * 0.5                          #  2.5 mm
DR_L1 = T_L0 + T_L1 * 0.5                   #  7.5 mm
DR_DIFF = T_L0 + T_L1 + 0.25                # 10.25 mm
DR_L2 = T_L0 + T_L1 + T_L2 * 0.5            # 11.0 mm
DR_L3 = T_L0 + T_L1 + T_L2 + T_L3 * 0.5     # 13.0 mm

SHEET_W = 300.0
SHEET_H = 240.0
MARGIN = 6.0

SLANT_LEN = math.hypot(BRACER_LEN, R_INNER_ELBOW - R_INNER_WRIST)
SIN_ALPHA = (R_INNER_ELBOW - R_INNER_WRIST) / SLANT_LEN
COS_ALPHA = BRACER_LEN / SLANT_LEN

OUT_ROOT = Path(r"G:\My Drive\!cosplaydad3d\11_Laser_Projects\EmberCore_Greeble_Bracer_v1")
DIR_LB = OUT_ROOT / "02_LightBurn_Files"
DIR_MW = OUT_ROOT / "03_MakerWorld_BambuSuite_SVGs"
DIR_3D = OUT_ROOT / "04_Blender_3D_Verification"
DIR_BP = OUT_ROOT / "04_Blender_3D_Verification" / "sheet_blueprints"


# ============================================================================
# 2. CONICAL UNROLL MATH & GEOMETRY HELPERS
# ============================================================================
def r_inner(v: float) -> float:
    return R_INNER_WRIST + (R_INNER_ELBOW - R_INNER_WRIST) * (v / BRACER_LEN)


def tv_to_flat2d(theta: float, v: float, dr: float) -> Tuple[float, float]:
    r0 = R_INNER_WRIST + dr / COS_ALPHA
    rv = r_inner(v) + dr / COS_ALPHA
    rho0 = r0 / SIN_ALPHA
    rhov = rv / SIN_ALPHA
    phi = theta * SIN_ALPHA
    return (rhov * math.sin(phi), rhov * math.cos(phi) - rho0)


def tv_poly_to_flat2d(poly_tv: Polygon, dr: float, step_mm: float = 1.6) -> Polygon:
    def proj_ring(coords):
        pts_approx = [(th * r_inner(v), v, th) for th, v in coords]
        dense_tv: List[Tuple[float, float]] = []
        for i in range(len(pts_approx) - 1):
            u0, v0, th0 = pts_approx[i]
            u1, v1, th1 = pts_approx[i + 1]
            d = math.hypot(u1 - u0, v1 - v0)
            n = max(1, int(math.ceil(d / step_mm)))
            for k in range(n):
                t = k / n
                dense_tv.append((th0 + (th1 - th0) * t, v0 + (v1 - v0) * t))
        dense_tv.append((pts_approx[-1][2], pts_approx[-1][1]))
        return [tv_to_flat2d(th, v, dr) for th, v in dense_tv]

    ext = proj_ring(list(poly_tv.exterior.coords))
    holes = [proj_ring(list(r.coords)) for r in poly_tv.interiors]
    p = Polygon(ext, holes)
    if not p.is_valid:
        p = p.buffer(0)
    if isinstance(p, MultiPolygon):
        p = max(p.geoms, key=lambda g: g.area)
    return p


def tv_line_to_flat2d(line_tv: LineString, dr: float, step_mm: float = 1.6) -> LineString:
    coords = list(line_tv.coords)
    dense_tv: List[Tuple[float, float]] = []
    for i in range(len(coords) - 1):
        th0, v0 = coords[i]
        th1, v1 = coords[i + 1]
        d = math.hypot((th1 - th0) * r_inner((v0 + v1) * 0.5), v1 - v0)
        n = max(1, int(math.ceil(d / step_mm)))
        for k in range(n):
            t = k / n
            dense_tv.append((th0 + (th1 - th0) * t, v0 + (v1 - v0) * t))
    dense_tv.append(coords[-1])
    return LineString([tv_to_flat2d(th, v, dr) for th, v in dense_tv])


def sym_deg_poly(half_pts_deg_v: Sequence[Tuple[float, float]]) -> Polygon:
    right = [(math.radians(d), float(v)) for d, v in half_pts_deg_v]
    left = [(-math.radians(d), float(v)) for d, v in reversed(half_pts_deg_v) if abs(d) > 1e-6]
    p = Polygon(right + left)
    return p if p.is_valid else p.buffer(0)


def side_deg_poly(pts_deg_v: Sequence[Tuple[float, float]], side: int = 1) -> Polygon:
    pts = [(side * math.radians(d), float(v)) for d, v in pts_deg_v]
    if side < 0:
        pts = list(reversed(pts))
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)


def poly_mm_to_tv(pts_mm: Sequence[Tuple[float, float]]) -> Polygon:
    pts = [(u / r_inner(v), v) for u, v in pts_mm]
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)


def line_mm_to_tv(pts_mm: Sequence[Tuple[float, float]]) -> LineString:
    return LineString([(u / r_inner(v), v) for u, v in pts_mm])


def circle_mm_to_tv(uc: float, vc: float, r_mm: float, n: int = 18) -> Polygon:
    pts = [(uc + r_mm * math.cos(2 * math.pi * i / n), vc + r_mm * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return poly_mm_to_tv(pts)


def circle_tv(theta_deg: float, v: float, radius_mm: float, n: int = 18) -> Polygon:
    th0 = math.radians(theta_deg)
    rv = r_inner(v)
    return Polygon([(th0 + (radius_mm * math.cos(2 * math.pi * i / n)) / rv,
                     v + radius_mm * math.sin(2 * math.pi * i / n)) for i in range(n)])


def rect_tv(theta_deg: float, v: float, w_mm: float, h_mm: float, angle_deg: float = 0.0) -> Polygon:
    th0 = math.radians(theta_deg)
    rv = r_inner(v)
    ca, sa = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    hw, hh = w_mm * 0.5, h_mm * 0.5
    pts = []
    for cx, cy in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]:
        pts.append((th0 + (cx * ca - cy * sa) / rv, v + (cx * sa + cy * ca)))
    return Polygon(pts)


def offset_tv_poly(poly_tv: Polygon, delta_mm: float) -> Optional[Polygon]:
    """Offset a polygon defined in (theta_rad, v_mm) by physical mm (+ expand, - inset)."""
    minx, miny, maxx, maxy = poly_tv.bounds
    rm = r_inner(0.5 * (miny + maxy))
    ext = [(th * rm, v) for th, v in poly_tv.exterior.coords]
    holes = [[(th * rm, v) for th, v in h.coords] for h in poly_tv.interiors]
    p_mm = Polygon(ext, holes).buffer(delta_mm, join_style=2)
    if p_mm.is_empty:
        return None
    if isinstance(p_mm, MultiPolygon):
        p_mm = max(p_mm.geoms, key=lambda g: g.area)
    out = Polygon(
        [(u / rm, v) for u, v in p_mm.exterior.coords],
        [[(u / rm, v) for u, v in h.coords] for h in p_mm.interiors],
    )
    return out if out.is_valid and not out.is_empty else None


def extract_lines(geom) -> List[LineString]:
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom] if geom.length > 0.004 else []
    if isinstance(geom, MultiLineString):
        return [g for g in geom.geoms if g.length > 0.004]
    if hasattr(geom, "geoms"):
        res = []
        for g in geom.geoms:
            res.extend(extract_lines(g))
        return res
    return []


def poly_boundary_lines(poly: Optional[Polygon], outer_only: bool = False) -> List[LineString]:
    if poly is None or poly.is_empty:
        return []
    lines = [LineString(poly.exterior.coords)]
    if not outer_only:
        for h in poly.interiors:
            lines.append(LineString(h.coords))
    return lines


def make_crosshair_tv(theta_deg: float, v: float, arm_mm: float = 3.0) -> List[LineString]:
    th0 = math.radians(theta_deg)
    dth = arm_mm / r_inner(v)
    return [LineString([(th0 - dth, v), (th0 + dth, v)]), LineString([(th0, v - arm_mm), (th0, v + arm_mm)])]


def stroke_text_lines(text: str, cx: float, cy: float, height_mm: float = 3.0) -> List[LineString]:
    GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
        "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.2, 0.35), (0.8, 0.35)]],
        "B": [[(0, 0), (0, 1), (0.75, 1), (0.95, 0.8), (0.95, 0.6), (0.75, 0.5), (0, 0.5)],
              [(0.75, 0.5), (1.0, 0.38), (1.0, 0.15), (0.75, 0), (0, 0)]],
        "C": [[(1, 0.8), (0.75, 1), (0.25, 1), (0, 0.75), (0, 0.25), (0.25, 0), (0.75, 0), (1, 0.2)]],
        "D": [[(0, 0), (0, 1), (0.65, 1), (1, 0.75), (1, 0.25), (0.65, 0), (0, 0)]],
        "E": [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.5), (0.75, 0.5)]],
        "L": [[(0, 1), (0, 0), (1, 0)]],
        "R": [[(0, 0), (0, 1), (0.75, 1), (1, 0.8), (1, 0.6), (0.75, 0.45), (0, 0.45)], [(0.55, 0.45), (1, 0)]],
        "S": [[(1, 0.85), (0.75, 1), (0.2, 1), (0, 0.8), (0, 0.62), (0.25, 0.5), (0.75, 0.45), (1, 0.3), (1, 0.15), (0.75, 0), (0.2, 0), (0, 0.15)]],
        "T": [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]],
        "1": [[(0.25, 0.8), (0.55, 1), (0.55, 0)], [(0.2, 0), (0.9, 0)]],
        "2": [[(0, 0.78), (0.25, 1), (0.75, 1), (1, 0.78), (1, 0.58), (0, 0), (1, 0)]],
        "3": [[(0, 0.85), (0.25, 1), (0.75, 1), (1, 0.78), (0.7, 0.52), (0.35, 0.52)],
              [(0.7, 0.52), (1, 0.32), (1, 0.18), (0.75, 0), (0.25, 0), (0, 0.15)]],
        "4": [[(0.8, 0), (0.8, 1), (0, 0.32), (1, 0.32)]],
        "5": [[(1, 1), (0.1, 1), (0.05, 0.55), (0.75, 0.55), (1, 0.38), (1, 0.15), (0.75, 0), (0.2, 0), (0, 0.15)]],
        "6": [[(0.85, 1), (0.25, 1), (0, 0.7), (0, 0.2), (0.25, 0), (0.75, 0), (1, 0.2), (1, 0.42), (0.75, 0.55), (0, 0.55)]],
        "7": [[(0, 1), (1, 1), (0.35, 0)]],
        "-": [[(0.15, 0.5), (0.85, 0.5)]],
        " ": [],
    }
    w = height_mm * 0.62
    gap = height_mm * 0.28
    total_w = len(text) * (w + gap) - gap
    x0, y0 = cx - total_w * 0.5, cy - height_mm * 0.5
    out: List[LineString] = []
    for idx, ch in enumerate(text.upper()):
        ox = x0 + idx * (w + gap)
        for st in GLYPHS.get(ch, []):
            out.append(LineString([(ox + px * w, y0 + py * height_mm) for px, py in st]))
    return out


# ============================================================================
# 3. PART DATA STRUCTURE
# ============================================================================
@dataclass
class BracerPart:
    part_id: str
    name: str
    layer_idx: int            # 0=5mm Base, 1=5mm Spacer, 2=2mm Armor, 3=2mm Hero Greeble, 9=Diffuser
    material: str
    thickness_mm: float
    dr_mm: float
    step_num: int
    poly_tv: Polygon
    hidden_marks_tv: List[LineString] = field(default_factory=list)   # C01 Blue (100% covered!)
    decor_scores_tv: List[LineString] = field(default_factory=list)   # C02 Red  (visible machined detailing!)
    hidden_labels_tv: List[Tuple[str, float, float, float]] = field(default_factory=list)
    flat_poly: Optional[Polygon] = None
    flat_hidden: List[LineString] = field(default_factory=list)
    flat_decor: List[LineString] = field(default_factory=list)


# ============================================================================
# 4. MICRO-HEX & @TALDOMKA_ BIOMECH SPINE BUILDERS
# ============================================================================
def build_micro_hex_grid_in_poly(poly_tv: Polygon, pitch_mm: float = 4.3, inset_mm: float = 4.5) -> List[LineString]:
    inner = offset_tv_poly(poly_tv, -inset_mm)
    if inner is None:
        return []
    min_th, min_v, max_th, max_v = inner.bounds
    rm = r_inner(0.5 * (min_v + max_v))
    u_min, u_max = min_th * rm - pitch_mm * 2, max_th * rm + pitch_mm * 2
    v_min, v_max = min_v - pitch_mm * 2, max_v + pitch_mm * 2
    rad = pitch_mm / math.sqrt(3.0)
    dx, dy = pitch_mm, 1.5 * rad
    edge_map = {}
    row, vy = 0, v_min
    while vy <= v_max:
        ux = u_min + (0.5 * dx if row % 2 else 0.0)
        while ux <= u_max:
            verts = [( (ux + rad * 0.90 * math.cos(math.radians(60 * k + 30))) / r_inner(vy + rad * 0.90 * math.sin(math.radians(60 * k + 30))),
                       vy + rad * 0.90 * math.sin(math.radians(60 * k + 30)) ) for k in range(6)]
            for k in range(6):
                a, b = verts[k], verts[(k + 1) % 6]
                ka, kb = (round(a[0], 5), round(a[1], 3)), (round(b[0], 5), round(b[1], 3))
                key = (ka, kb) if ka < kb else (kb, ka)
                if key not in edge_map:
                    edge_map[key] = LineString([a, b])
            ux += dx
        vy += dy
        row += 1
    clipped: List[LineString] = []
    for ln in edge_map.values():
        clipped.extend(extract_lines(ln.intersection(inner)))
    return clipped


def build_taldomka_spine_exoskeleton() -> Tuple[Polygon, List[LineString]]:
    """
    1-PIECE HYPER-DETAILED @taldomka_-STYLE CYBER-VERTEBRAE EXOSKELETON (E1)!
    Replaces boring flat slats with:
      - 7 sculpted pinched-waist biomechanical X/Y-vertebrae bridges over the glowing
        EmberCore channel (creating sharp molten diamond/hourglass glowing fissures!)
      - Flanking twin beaded eyelet rails with REAL cut-through 1.9mm pivot holes +
        concentric laser-scored mechanical washer rings
      - Cascading swept articulated Y-claw linkage wings extending symmetrically to both
        sides with triangular micro-cutouts, pivot holes, and scored structural channels
    All engineered as ONE UNBROKEN, STURDY 2mm EVA PIECE (min strut >= 2.1mm)!
    """
    solids: List[Polygon] = []
    holes: List[Polygon] = []
    decor: List[LineString] = []

    # 1. Outer twin carrier spine rails (u = +/- 10.0 .. 14.5 mm) + armored end caps
    for s in (-1, +1):
        solids.append(poly_mm_to_tv([
            (s * 9.8, 72.5), (s * 14.8, 72.5), (s * 14.8, 177.5), (s * 9.8, 177.5),
        ]))
    # Top & bottom sculpted armored end yokes
    solids.append(poly_mm_to_tv([(-16.0, 71.0), (16.0, 71.0), (13.0, 77.5), (-13.0, 77.5)]))
    solids.append(poly_mm_to_tv([(-16.0, 172.5), (16.0, 172.5), (13.0, 179.0), (-13.0, 179.0)]))
    # Laser-scored cooling vents on end yokes (just like bottom of Screenshot 4!)
    for u_bar in [-6.0, -3.0, 0.0, 3.0, 6.0]:
        decor.append(line_mm_to_tv([(u_bar, 72.5), (u_bar, 76.0)]))
        decor.append(line_mm_to_tv([(u_bar, 174.0), (u_bar, 177.5)]))

    # 2. 7 Sculpted Biomechanical Vertebrae Bridges spanning the glowing orange spine!
    #    Each vertebra flares into twin arched claws gripping the eyelet rail, pinching
    #    toward a sharp hexagonal knuckle at center so the glowing embers form fierce
    #    sculpted magma hourglasses/diamonds underneath!
    v_nodes = np.linspace(83.5, 166.5, 7)
    for idx, vc in enumerate(v_nodes):
        vc = float(vc)
        # Sculpted double-swept vertebra bridge (wide clawed roots, angular diamond center knuckle)
        vert_mm = [
            (-11.5, vc + 5.2),
            (-6.5,  vc + 2.8),
            (-2.8,  vc + 4.0),   # Top center knuckle shoulder
            (0.0,   vc + 2.4),   # Sharp V-notch into glowing magma!
            (2.8,   vc + 4.0),
            (6.5,   vc + 2.8),
            (11.5,  vc + 5.2),
            (11.5,  vc - 0.8),
            (6.2,   vc - 3.0),
            (2.6,   vc - 1.5),
            (0.0,   vc - 4.4),   # Lower spear fang pointing down spine!
            (-2.6,  vc - 1.5),
            (-6.2,  vc - 3.0),
            (-11.5, vc - 0.8),
        ]
        solids.append(poly_mm_to_tv(vert_mm))

        # Crisp laser-scored chevron bone ridge + central socket detail on each vertebra!
        decor.append(line_mm_to_tv([(-9.2, vc + 2.2), (0.0, vc - 1.4), (9.2, vc + 2.2)]))
        decor.extend(poly_boundary_lines(circle_mm_to_tv(0.0, vc + 0.6, 1.25, n=10)))

    # 3. Beaded Eyelet Chains (10 articulated round joints per side at u = +/-13.0mm)
    #    Real cut-through 1.8mm circular pivot holes + concentric scored washer rings!
    eye_vs = np.linspace(76.5, 173.5, 10)
    for s in (-1, +1):
        for vc in eye_vs:
            vc = float(vc)
            solids.append(circle_mm_to_tv(s * 13.4, vc, 3.6, n=18))
            holes.append(circle_mm_to_tv(s * 13.4, vc, 1.55, n=14))
            # Concentric single-line score washer ring around every eyelet!
            decor.extend(poly_boundary_lines(circle_mm_to_tv(s * 13.4, vc, 2.55, n=16)))

    # 4. Cascading Articulated Mechanical Wing-Linkage Arms (Screenshot 4 signature!)
    #    7 swept mechanical claw-brackets cascading symmetrically down BOTH flanks
    #    (u = +/-14 .. +/-26.5mm), tied cleanly by a slim outer collector spine so every
    #    finger stays 100% locked in position during cutting & glue-up!
    for s in (-1, +1):
        # Slim inner-outer stepped tie bar connecting all claw elbows cleanly
        solids.append(poly_mm_to_tv([
            (s * 19.5, 81.0), (s * 22.0, 81.0), (s * 22.0, 168.0), (s * 19.5, 168.0),
        ]))
        for idx, vc in enumerate(v_nodes):
            vc = float(vc)
            # Swept angular boomerang Y-bracket wing extending outward & upward!
            arm_mm = [
                (s * 13.0, vc - 2.6),
                (s * 20.5, vc + 1.2),
                (s * 26.8, vc + 7.2),   # Outer swept claw tip!
                (s * 25.0, vc + 9.4),
                (s * 19.8, vc + 5.8),
                (s * 13.0, vc + 3.4),
            ]
            solids.append(poly_mm_to_tv(arm_mm))
            # Outer pivot boss at the claw elbow (u = +/- 22.0, vc + 4.2)
            solids.append(circle_mm_to_tv(s * 21.8, vc + 3.8, 2.9, n=16))
            holes.append(circle_mm_to_tv(s * 21.8, vc + 3.8, 1.25, n=12))
            decor.extend(poly_boundary_lines(circle_mm_to_tv(s * 21.8, vc + 3.8, 2.05, n=14)))

            # Scored mechanical delta triangle / lightening notch on each linkage arm!
            tri_mm = [
                (s * 16.0, vc + 0.6),
                (s * 19.2, vc + 1.8),
                (s * 17.4, vc + 3.6),
                (s * 16.0, vc + 0.6),
            ]
            decor.append(line_mm_to_tv(tri_mm))
            # Crisp scored strut line out to claw tip
            decor.append(line_mm_to_tv([(s * 23.0, vc + 5.2), (s * 25.5, vc + 7.8)]))

    # Union all solid polygons cleanly, then punch all eyelet holes cleanly!
    e1_body = unary_union(solids)
    if holes:
        e1_body = e1_body.difference(unary_union(holes))
    if isinstance(e1_body, MultiPolygon):
        e1_body = max(e1_body.geoms, key=lambda g: g.area)
    # Clean tiny collinear artifacts for flawless Blender & LightBurn paths
    e1_body = e1_body.simplify(0.00025, preserve_topology=True)
    return e1_body, decor


# ============================================================================
# 5. BUILD ALL v2 BRACER PARTS (14 FOAM PIECES + 1 DIFFUSER!)
# ============================================================================
def build_all_bracer_parts() -> List[BracerPart]:
    parts: List[BracerPart] = []

    # ------------------------------------------------------------------------
    # A1 — LAYER 0: 5mm BLACK EVA BASE INNER SHELL (1 piece)
    # ------------------------------------------------------------------------
    a1_half = [
        (0.0,   6.0),
        (16.0,  6.0),
        (22.0,  0.0),
        (62.0,  0.0),
        (76.0, 10.0),
        (102.0, 15.0),
        (107.0, 21.0),
        (107.0, 53.0),
        (95.0,  59.0),
        (82.0,  68.0),
        (80.0, 126.0),
        (95.0, 137.0),
        (107.0, 145.0),
        (107.0, 181.0),
        (94.0, 191.0),
        (74.0, 200.0),
        (54.0, 210.0),
        (30.0, 219.0),
        (0.0,  230.0),
    ]
    a1_poly = sym_deg_poly(a1_half)
    for sl in [
        rect_tv(88.0,  37.0, 4.6, 28.0),
        rect_tv(-88.0, 37.0, 4.6, 28.0),
        rect_tv(88.0, 163.0, 4.6, 28.0),
        rect_tv(-88.0, 163.0, 4.6, 28.0),
    ]:
        a1_poly = a1_poly.difference(sl)

    # A1_BAT (Cordless Battery Option Base Shell): identical to A1 PLUS a clean 26 x 34 mm
    # underside battery/switch access bay (with finger-pull notch) hidden underneath the elbow!
    # The cutout foam rectangle itself doubles as a snug press-fit EVA cover plug!
    a1_bat_hatch_mm = [
        (-13.0, 180.0), (13.0, 180.0),
        (13.0, 211.0),  (4.0, 211.0),
        (3.0, 214.5),   (-3.0, 214.5),  # Small thumb-pull notch!
        (-4.0, 211.0),  (-13.0, 211.0),
    ]
    a1_bat_poly = a1_poly.difference(poly_mm_to_tv(a1_bat_hatch_mm))

    # ------------------------------------------------------------------------
    # B1 — LAYER 1: 5mm BLACK EVA EMBERCORE LED CHAMBER SPACER (1 piece)
    # ------------------------------------------------------------------------
    b1_half = [
        (0.0,   7.5),
        (15.0,  7.5),
        (21.0,  1.5),
        (60.0,  1.5),
        (74.0, 12.0),
        (81.5, 22.0),
        (81.5, 56.0),
        (77.5, 66.0),
        (77.5, 128.0),
        (81.5, 140.0),
        (81.5, 184.0),
        (72.0, 196.0),
        (52.0, 208.0),
        (29.0, 218.0),
        (0.0,  229.0),
    ]
    b1_outer = sym_deg_poly(b1_half)

    wrist_chamber_mm = [
        (-11.0, 18.0), (11.0, 18.0),
        (19.5, 29.0),  (19.5, 45.0),
        (11.0, 56.0),  (-11.0, 56.0),
        (-19.5, 45.0), (-19.5, 29.0),
    ]
    bridge_mm = [(-6.5, 52.0), (6.5, 52.0), (6.5, 78.0), (-6.5, 78.0)]
    spine_chamber_mm = [
        (-10.5, 74.0), (10.5, 74.0),
        (13.2, 81.0),  (13.2, 169.0),
        (10.0, 176.0), (-10.0, 176.0),
        (-13.2, 169.0), (-13.2, 81.0),
    ]
    # --- B1_USB (Corded 5V USB Power Edition — 6mm braided cord exit out elbow flank) ---
    usb_channel_mm = [(-3.0, 172.0), (3.0, 172.0), (3.0, 202.0), (-3.0, 202.0)]
    usb_exit_mm = [(-3.0, 196.0), (3.0, 196.0), (46.0, 213.0), (43.5, 219.5), (-3.0, 202.0)]
    led_cavity_usb = unary_union([
        poly_mm_to_tv(wrist_chamber_mm),
        poly_mm_to_tv(bridge_mm),
        poly_mm_to_tv(spine_chamber_mm),
        poly_mm_to_tv(usb_channel_mm),
        poly_mm_to_tv(usb_exit_mm),
    ])
    b1_poly = b1_outer.difference(led_cavity_usb)

    # --- B1_BAT (Cordless Battery Edition — ZERO cord, 100% UNBROKEN OUTER ARMOR!) ---
    # Fully enclosed 28 x 35 mm recessed battery & micro-switch bay inside the 5mm spacer under
    # the pointed elbow guard (v = 179..214), accessed cleanly from the inside via A1_BAT's hatch!
    # Fits 2xCR2032 6V coin-cell switch holder (~24x34x5mm) OR slim 5V LiPo + slide switch!
    bat_neck_mm = [(-4.5, 172.0), (4.5, 172.0), (4.5, 182.0), (-4.5, 182.0)]
    bat_bay_mm = [
        (-14.0, 179.5), (14.0, 179.5),
        (14.0, 213.5),  (-14.0, 213.5),
    ]
    led_cavity_bat = unary_union([
        poly_mm_to_tv(wrist_chamber_mm),
        poly_mm_to_tv(bridge_mm),
        poly_mm_to_tv(spine_chamber_mm),
        poly_mm_to_tv(bat_neck_mm),
        poly_mm_to_tv(bat_bay_mm),
    ])
    b1_bat_poly = b1_outer.difference(led_cavity_bat)
    if isinstance(b1_bat_poly, MultiPolygon):
        b1_bat_poly = max(b1_bat_poly.geoms, key=lambda g: g.area)

    # Hidden marks on A1 (100% covered once B1 & LED strip are bonded!)
    a1_hidden = poly_boundary_lines(offset_tv_poly(b1_outer, -2.5), outer_only=True)
    a1_hidden.append(LineString([(0.0, 24.0), (0.0, 198.0)]))
    a1_hidden.extend(make_crosshair_tv(0.0, 37.0, 3.5))
    a1_hidden.extend(make_crosshair_tv(0.0, 125.0, 3.5))
    a1_labels = [("A1", 0.0, 12.0, 2.6), ("LED", 0.0, 65.0, 2.6), ("B1", 46.0, 160.0, 3.0), ("B1", -46.0, 160.0, 3.0)]

    # ------------------------------------------------------------------------
    # D1 — FROSTED DIFFUSER STRIP (1 piece)
    # ------------------------------------------------------------------------
    d1_poly = unary_union([
        poly_mm_to_tv([(-14.5, 14.5), (14.5, 14.5), (23.0, 27.0), (23.0, 47.0),
                       (14.5, 59.5), (-14.5, 59.5), (-23.0, 47.0), (-23.0, 27.0)]),
        poly_mm_to_tv([(-10.0, 54.0), (10.0, 54.0), (10.0, 76.0), (-10.0, 76.0)]),
        poly_mm_to_tv([(-14.0, 70.5), (14.0, 70.5), (17.0, 79.0), (17.0, 171.0),
                       (13.5, 179.5), (-13.5, 179.5), (-17.0, 171.0), (-17.0, 79.0)]),
    ])

    # ------------------------------------------------------------------------
    # LAYER 2 (2mm EVA) — CONSOLIDATED FROM 7 PIECES DOWN TO JUST 3 PIECES!!
    #   C1:  Main Dorsal Armor Deck + Elbow Shield (clamps D1 + hosts E1, E3, E4!)
    #   C2L / C2R: UNIFIED Contoured Side Armor Shells (merges upper hex pod +
    #              mid-flank vent zone + lower wrist cheek into 1 clean piece/side!)
    # ------------------------------------------------------------------------
    c1_half = [
        (0.0,   9.0),
        (14.0,  9.0),
        (19.5,  3.0),
        (42.0,  3.0),
        (45.5, 14.0),
        (41.5, 62.0),
        (41.0, 72.0),   # Slightly widened mid-deck so E1's articulated claw-wings seat cleanly!
        (41.0, 134.0),
        (42.0, 184.0),
        (44.5, 198.0),
        (34.0, 212.0),
        (22.0, 219.0),
        (0.0,  228.0),
    ]
    c1_outer = sym_deg_poly(c1_half)
    c1_wrist_win = poly_mm_to_tv([
        (-9.0, 20.5), (9.0, 20.5), (16.5, 30.0), (16.5, 44.0),
        (9.0, 53.5), (-9.0, 53.5), (-16.5, 44.0), (-16.5, 30.0),
    ])
    c1_spine_win = poly_mm_to_tv([
        (-8.6, 76.5), (8.6, 76.5), (10.0, 81.5), (10.0, 168.5),
        (8.4, 173.5), (-8.4, 173.5), (-10.0, 168.5), (-10.0, 81.5),
    ])
    c1_poly = c1_outer.difference(c1_wrist_win).difference(c1_spine_win)

    # Rich decorative laser scoring on C1 (bevels + cooling-fin rake beds like Screenshot 4!)
    c1_decor: List[LineString] = [
        # Elbow double-bevel armor seams
        LineString([(math.radians(-22), 217.0), (math.radians(-34), 196.0), (math.radians(-30), 178.0)]),
        LineString([(math.radians(22),  217.0), (math.radians(34),  196.0), (math.radians(30),  178.0)]),
        # Wrist-to-spine tech divider bevel
        LineString([(math.radians(-38), 64.0), (math.radians(-16), 61.0), (math.radians(16), 61.0), (math.radians(38), 64.0)]),
        LineString([(math.radians(-36), 67.5), (math.radians(-16), 64.8), (math.radians(16), 64.8), (math.radians(36), 67.5)]),
        # Crisp perimeter inset chamfer score along C1 outer edges
    ]
    c1_chamf = offset_tv_poly(c1_outer, -2.2)
    if c1_chamf is not None:
        c1_decor.extend(poly_boundary_lines(c1_chamf, outer_only=True))
    # Parallel horizontal ribbed cooling-rake grooves flanking E1's spine bed (Screenshot 4 detail!)
    for s in (-1, +1):
        for vv in np.arange(80.0, 170.0, 4.5):
            c1_decor.append(line_mm_to_tv([(s * 16.0, float(vv)), (s * 27.5, float(vv))]))
    for bdeg, bv in [(-27, 206), (27, 206), (-29, 13), (29, 13)]:
        c1_decor.extend(poly_boundary_lines(circle_tv(bdeg, bv, 1.5, n=12)))

    # UNIFIED SIDE ARMOR SHELLS (C2L & C2R) — Merges Upper Hex Pod + Mid Flank + Wrist Cheek into 1 piece/side!
    c2_unified_pts = [
        (45.5,   6.0),  # Lower wrist cheek front
        (61.5,   6.0),
        (76.0,  18.0),
        (78.5,  52.0),  # Wrist cuff outer edge
        (73.0,  64.0),  # Sleek waist transition
        (74.5,  75.0),
        (74.5, 125.0),  # Mid-flank outer edge
        (78.0, 144.0),
        (78.0, 184.0),  # Upper hex pod outer crest
        (66.0, 196.0),
        (49.5, 201.0),  # Upper inner tip
        (44.5, 185.0),
        (44.0, 135.0),
        (44.0,  68.0),
        (45.5,  58.0),
    ]
    c2r_poly = side_deg_poly(c2_unified_pts, +1)
    c2l_poly = side_deg_poly(c2_unified_pts, -1)

    # Sub-zone polygons used ONLY to position Layer 3 bezels, micro-hex engraving, and crisp panel score grooves
    hex_zone_pts = [(46.0, 141.0), (68.0, 137.0), (76.0, 146.0), (76.0, 182.0), (65.0, 193.5), (50.5, 197.5), (45.5, 184.0)]
    vent_zone_pts = [(45.5, 70.0), (66.5, 68.5), (72.5, 76.0), (72.5, 123.5), (65.5, 131.0), (45.5, 131.0)]
    fin_zone_pts  = [(47.0,  9.5), (61.5,  9.5), (74.5, 20.5), (76.5, 51.0), (67.0, 59.5), (47.0, 59.5)]

    hex_zone_r, hex_zone_l   = side_deg_poly(hex_zone_pts, +1),  side_deg_poly(hex_zone_pts, -1)
    vent_zone_r, vent_zone_l = side_deg_poly(vent_zone_pts, +1), side_deg_poly(vent_zone_pts, -1)
    fin_zone_r, fin_zone_l   = side_deg_poly(fin_zone_pts, +1),  side_deg_poly(fin_zone_pts, -1)

    # ------------------------------------------------------------------------
    # LAYER 3 (2mm EVA) — CONSOLIDATED & HYPER-DETAILED (9 PIECES TOTAL!)
    #   E1:     1-pc @taldomka_ Cyber-Vertebrae Spine + Eyelet Rails + Articulated Claw Wings!
    #   E3:     1-pc Framed Elbow Louver Grille (replaces 4 separate loose bars!)
    #   E4:     1-pc Laser-Scored Wrist Hex Emitter (concentric hex scores + radial tech lines!)
    #   E5L/R:  2 pcs Raised Micro-Hex Pod Bezels (with scored inner groove + corner bolts)
    #   E6L/R:  2 pcs Framed 4-Slot Angled Louver Vent Plates (with scored slot accent frames!)
    #   E7L/R:  2 pcs Framed Twin Diagonal Wrist Fin Collars (replaces 4 loose fins!)
    # ------------------------------------------------------------------------

    # --- E1: @taldomka_ 1-piece Cyber-Vertebrae + Eyelet Rails + Articulated Claw Wings ---
    e1_poly, e1_decor = build_taldomka_spine_exoskeleton()

    # --- E3: 1-PIECE FRAMED ELBOW LOUVER GRILLE (User Request #1!) ---
    e3_outer_mm = [
        (-16.0, 179.0), (16.0, 179.0),
        (25.5, 204.0),  (22.0, 212.5),
        (0.0,  218.5),  (-22.0, 212.5),
        (-25.5, 204.0),
    ]
    e3_poly = poly_mm_to_tv(e3_outer_mm)
    # Punch 4 crisp curved chevron louver slots INSIDE the unified border frame!
    e3_decor: List[LineString] = []
    e3_slot_specs = [
        (207.0, 13.8, 2.6, 2.3),
        (199.8, 13.6, 2.6, 2.2),
        (192.6, 12.6, 2.6, 2.1),
        (185.4, 11.4, 2.6, 2.0),
    ]
    for vc, hw, hs, drop in e3_slot_specs:
        slot_mm = [
            (-hw, vc + hs * 0.5 + drop), (-hw * 0.35, vc + hs * 0.5), (hw * 0.35, vc + hs * 0.5), (hw, vc + hs * 0.5 + drop),
            (hw - 0.8, vc - hs * 0.5 + drop), (hw * 0.35, vc - hs * 0.5), (-hw * 0.35, vc - hs * 0.5), (-hw + 0.8, vc - hs * 0.5 + drop),
        ]
        sl_tv = poly_mm_to_tv(slot_mm)
        e3_poly = e3_poly.difference(sl_tv)
        sc_tv = offset_tv_poly(sl_tv, 0.9)
        e3_decor.extend(poly_boundary_lines(sc_tv, outer_only=True))
    e3_decor.extend(poly_boundary_lines(offset_tv_poly(poly_mm_to_tv(e3_outer_mm), -1.6), outer_only=True))
    for u_b, v_b in [(-18.5, 206.5), (18.5, 206.5), (-12.5, 182.5), (12.5, 182.5)]:
        e3_decor.extend(poly_boundary_lines(circle_mm_to_tv(u_b, v_b, 1.15, n=12)))

    # --- E4: WRIST HEX EMITTER WITH LASER-SCORED HEX BORDERS & TECH LINES (User Request #2!) ---
    e4_frame_mm = [
        (-12.0, 16.0), (12.0, 16.0),
        (21.0, 28.5),  (21.0, 45.5),
        (12.0, 58.0),  (-12.0, 58.0),
        (-21.0, 45.5), (-21.0, 28.5),
    ]
    e4_outer = poly_mm_to_tv(e4_frame_mm)
    e4_poly = e4_outer
    e4_decor: List[LineString] = []
    # Crisp outer double-bevel laser score border
    e4_decor.extend(poly_boundary_lines(offset_tv_poly(e4_outer, -1.7), outer_only=True))

    hex_pitch = 10.6
    hex_r = 4.05
    hex_centers = [(0.0, 37.0)] + [
        (hex_pitch * math.cos(math.radians(60 * k + 30)), 37.0 + hex_pitch * math.sin(math.radians(60 * k + 30)))
        for k in range(6)
    ]
    e4_inner_clip = poly_mm_to_tv([
        (-9.0, 20.5), (9.0, 20.5), (16.5, 30.0), (16.5, 44.0),
        (9.0, 53.5), (-9.0, 53.5), (-16.5, 44.0), (-16.5, 30.0),
    ])
    for idx_h, (hcx, hcy) in enumerate(hex_centers):
        # Cut-through hex opening
        hverts = [(hcx + hex_r * math.cos(math.radians(60 * k)),
                   hcy + hex_r * math.sin(math.radians(60 * k))) for k in range(6)]
        hcell = poly_mm_to_tv(hverts).intersection(e4_inner_clip)
        if not hcell.is_empty:
            e4_poly = e4_poly.difference(hcell)
            # USER REQUEST: Single-line laser burn (score) halo around EVERY SINGLE HEX!
            hscore_r = hex_r + 1.15
            sverts = [(hcx + hscore_r * math.cos(math.radians(60 * k)),
                       hcy + hscore_r * math.sin(math.radians(60 * k))) for k in range(6)]
            e4_decor.extend(poly_boundary_lines(poly_mm_to_tv(sverts), outer_only=True))
        # Radial tech spoke lines from outer 6 hexes to E4 perimeter!
        if idx_h > 0:
            ang = math.atan2(hcy - 37.0, hcx)
            p_start = (hcx + (hex_r + 1.35) * math.cos(ang), hcy + (hex_r + 1.35) * math.sin(ang))
            p_end   = (hcx + (hex_r + 5.2)  * math.cos(ang), hcy + (hex_r + 5.2)  * math.sin(ang))
            e4_decor.append(line_mm_to_tv([p_start, p_end]))

    # 6 crisp perimeter micro-bolt socket circles neatly inside E4's outer chamfer frame!
    for ub, vb in [(-9.5, 19.6), (9.5, 19.6), (-17.2, 37.0), (17.2, 37.0), (-9.5, 54.4), (9.5, 54.4)]:
        e4_decor.extend(poly_boundary_lines(circle_mm_to_tv(ub, vb, 1.15, n=12)))

    # --- E5L / E5R: Raised Micro-Hex Pod Bezel Frames (with inner laser score bevel!) ---
    def build_hex_pod_bezel(zone_poly: Polygon, side: int) -> Tuple[Polygon, List[LineString]]:
        outer = offset_tv_poly(zone_poly, -0.4)
        hole = offset_tv_poly(zone_poly, -5.6)
        bezel = outer.difference(hole)
        decor = poly_boundary_lines(offset_tv_poly(zone_poly, -2.0), outer_only=True)
        for d, v in [(49.5, 144.5), (69.5, 144.0), (72.0, 179.5), (52.0, 191.5)]:
            decor.extend(poly_boundary_lines(circle_tv(side * d, v, 1.25, n=12)))
        return bezel, decor

    e5r_poly, e5r_decor = build_hex_pod_bezel(hex_zone_r, +1)
    e5l_poly, e5l_decor = build_hex_pod_bezel(hex_zone_l, -1)

    # --- E6L / E6R: Mid-Forearm 4-Slot Angled Louver Plates (with laser-scored slot outlines!) ---
    def build_louver_plate(zone_poly: Polygon, side: int) -> Tuple[Polygon, List[LineString]]:
        plate = offset_tv_poly(zone_poly, -1.2)
        safe_slot_zone = offset_tv_poly(plate, -2.8)
        decor: List[LineString] = poly_boundary_lines(offset_tv_poly(zone_poly, -2.6), outer_only=True)
        for slot_v in [81.5, 93.5, 105.5, 117.5]:
            sl = rect_tv(side * 58.5, slot_v, 13.0, 3.2, angle_deg=side * -25.0).intersection(safe_slot_zone)
            if not sl.is_empty:
                plate = plate.difference(sl)
                decor.extend(poly_boundary_lines(offset_tv_poly(sl, 1.05), outer_only=True))
        for d, v in [(49.0, 74.0), (67.5, 75.5), (67.5, 124.5), (49.0, 126.0)]:
            decor.extend(poly_boundary_lines(circle_tv(side * d, v, 1.2, n=12)))
        return plate, decor

    e6r_poly, e6r_decor = build_louver_plate(vent_zone_r, +1)
    e6l_poly, e6l_decor = build_louver_plate(vent_zone_l, -1)

    # --- E7L / E7R: 1-PIECE FRAMED TWIN DIAGONAL WRIST FIN COLLARS (User Request #3!) ---
    # Merges the 2 loose diagonal wrist fins inside an armored chamfered border frame (>= 2.8mm
    # continuous outer perimeter!) with 3 crisp angled cutaway channels & laser-scored alignment bevels!
    def build_framed_wrist_fins(zone_poly: Polygon, side: int) -> Tuple[Polygon, List[LineString]]:
        frame = offset_tv_poly(zone_poly, -1.0)
        safe_slot_zone = offset_tv_poly(frame, -2.8)
        decor: List[LineString] = poly_boundary_lines(offset_tv_poly(zone_poly, -2.2), outer_only=True)
        # Punch 3 crisp angled cutaway channels strictly inside the outer border frame so TWO bold
        # diagonal raised armor blades stand out inside a 1-piece self-aligning armor collar!
        for slot_v in [22.0, 35.0, 48.0]:
            sl = rect_tv(side * 60.5, slot_v, 11.2, 3.8, angle_deg=side * 24.0).intersection(safe_slot_zone)
            if not sl.is_empty:
                frame = frame.difference(sl)
                decor.extend(poly_boundary_lines(offset_tv_poly(sl, 1.05), outer_only=True))
        # Center spine score line along the two raised diagonal blades!
        for blade_v in [28.5, 41.5]:
            rv = r_inner(blade_v)
            ca, sa = math.cos(math.radians(side * 24.0)), math.sin(math.radians(side * 24.0))
            thc = math.radians(side * 60.5)
            p0 = (thc + (-4.8 * ca) / rv, blade_v + (-4.8 * sa))
            p1 = (thc + (4.8 * ca) / rv,  blade_v + (4.8 * sa))
            decor.append(LineString([p0, p1]))
        # 4 corner micro-bolts seated cleanly inside the chamfered collar border
        for d, v in [(52.5, 15.5), (61.5, 16.5), (68.5, 48.0), (52.5, 53.5)]:
            decor.extend(poly_boundary_lines(circle_tv(side * d, v, 1.05, n=12)))
        return frame, decor

    e7r_poly, e7r_decor = build_framed_wrist_fins(fin_zone_r, +1)
    e7l_poly, e7l_decor = build_framed_wrist_fins(fin_zone_l, -1)

    # Decorative laser scoring + Micro-Hex Engraving on Unified Side Shells C2L / C2R
    def build_side_shell_scores(base_poly: Polygon, hz: Polygon, vz: Polygon, fz: Polygon, side: int):
        decor = build_micro_hex_grid_in_poly(hz, pitch_mm=4.3, inset_mm=4.8)
        # Crisp panel separation grooves between Upper Hex Pod, Mid Vent, and Wrist Fin zones!
        decor.append(LineString([(side * math.radians(44.5), 134.5), (side * math.radians(76.0), 133.0)]))
        decor.append(LineString([(side * math.radians(45.5),  64.5), (side * math.radians(73.5),  63.0)]))
        # Outer chamfer score border around unified side shell
        decor.extend(poly_boundary_lines(offset_tv_poly(base_poly, -1.8), outer_only=True))
        # Hidden alignment outlines (100% covered once E5, E6, E7 drop on!)
        hidden: List[LineString] = []
        hidden.extend(poly_boundary_lines(offset_tv_poly(hz, -2.8), outer_only=True))
        hidden.extend(poly_boundary_lines(offset_tv_poly(vz, -3.5), outer_only=True))
        hidden.extend(poly_boundary_lines(offset_tv_poly(fz, -3.5), outer_only=True))
        tag = "R" if side > 0 else "L"
        labels = [
            (f"E5{tag}", side * 60.0, 168.0, 2.6),
            (f"E6{tag}", side * 59.0,  99.0, 2.6),
            (f"E7{tag}", side * 60.0,  34.5, 2.6),
        ]
        return decor, hidden, labels

    c2r_decor, c2r_hidden, c2r_labels = build_side_shell_scores(c2r_poly, hex_zone_r, vent_zone_r, fin_zone_r, +1)
    c2l_decor, c2l_hidden, c2l_labels = build_side_shell_scores(c2l_poly, hex_zone_l, vent_zone_l, fin_zone_l, -1)

    # Hidden Alignment Marks on B1 (100% covered once D1, C1, C2L, C2R drop on!)
    b1_hidden = poly_boundary_lines(d1_poly, outer_only=True)
    b1_hidden.extend(poly_boundary_lines(offset_tv_poly(c2r_poly, -2.2), outer_only=True))
    b1_hidden.extend(poly_boundary_lines(offset_tv_poly(c2l_poly, -2.2), outer_only=True))
    b1_labels = [("C2R", 60.0, 105.0, 3.2), ("C2L", -60.0, 105.0, 3.2), ("D1", 18.5, 65.0, 2.5)]

    # Hidden Alignment Marks on C1 (100% covered once E1, E3, E4 drop on!)
    c1_hidden: List[LineString] = []
    c1_hidden.extend(make_crosshair_tv(0.0, 74.5, 2.5))
    c1_hidden.extend(make_crosshair_tv(0.0, 175.0, 2.5))
    # Outer guide rails under E1's vertical spine bars + E3 frame + E4 outer border
    c1_hidden.extend(poly_boundary_lines(offset_tv_poly(poly_mm_to_tv(e3_outer_mm), -2.2), outer_only=True))
    c1_hidden.extend(poly_boundary_lines(offset_tv_poly(e4_outer, -1.8), outer_only=True))
    for s in (-1, +1):
        c1_hidden.extend(poly_boundary_lines(poly_mm_to_tv([(s * 11.2, 76.0), (s * 14.0, 76.0), (s * 14.0, 174.0), (s * 11.2, 174.0)]), outer_only=True))
    c1_labels = [("E3", 0.0, 200.0, 3.0)]

    # ------------------------------------------------------------------------
    # REGISTER ALL 14 FOAM PIECES + 1 DIFFUSER + OPTIONAL CORDLESS BATTERY SPACER (B1_BAT)!
    # ------------------------------------------------------------------------
    parts.append(BracerPart("A1",     "Inner Base Shell - USB (5mm)",            0, "5mm_EVA",  T_L0, DR_L0,   1, a1_poly,     a1_hidden, [],        a1_labels))
    parts.append(BracerPart("A1_BAT", "Inner Base Shell - Cordless Hatch (5mm)", 10, "5mm_EVA", T_L0, DR_L0,   1, a1_bat_poly, a1_hidden, [],        a1_labels))
    parts.append(BracerPart("B1",     "EmberCore LED Spacer - USB (5mm)",        1, "5mm_EVA",  T_L1, DR_L1,   2, b1_poly,     b1_hidden, [],        b1_labels))
    parts.append(BracerPart("B1_BAT", "EmberCore LED Spacer - Cordless Battery", 11, "5mm_EVA", T_L1, DR_L1,   2, b1_bat_poly, b1_hidden, [],        b1_labels))
    parts.append(BracerPart("D1",     "Frosted Diffuser Strip",                  9, "Diffuser", 0.5,  DR_DIFF, 3, d1_poly,     [],        [],        []))

    parts.append(BracerPart("C1",  "Main Dorsal Armor Deck (2mm)",         2, "2mm_EVA",  T_L2, DR_L2,   4, c1_poly,  c1_hidden, c1_decor,  c1_labels))
    parts.append(BracerPart("C2L", "Unified Side Armor Shell Left (2mm)",  2, "2mm_EVA",  T_L2, DR_L2,   4, c2l_poly, c2l_hidden, c2l_decor, c2l_labels))
    parts.append(BracerPart("C2R", "Unified Side Armor Shell Right (2mm)", 2, "2mm_EVA",  T_L2, DR_L2,   4, c2r_poly, c2r_hidden, c2r_decor, c2r_labels))

    parts.append(BracerPart("E1",  "Cyber-Vertebrae Spine Exoskeleton",    3, "2mm_EVA",  T_L3, DR_L3,   5, e1_poly,  [],        e1_decor,  []))
    parts.append(BracerPart("E3",  "Framed 1-Pc Elbow Louver Grille",      3, "2mm_EVA",  T_L3, DR_L3,   5, e3_poly,  [],        e3_decor,  []))
    parts.append(BracerPart("E4",  "Scored Wrist Hex Emitter Grille",      3, "2mm_EVA",  T_L3, DR_L3,   5, e4_poly,  [],        e4_decor,  []))
    parts.append(BracerPart("E5L", "Micro-Hex Pod Bezel Left",             3, "2mm_EVA",  T_L3, DR_L3,   5, e5l_poly, [],        e5l_decor, []))
    parts.append(BracerPart("E5R", "Micro-Hex Pod Bezel Right",            3, "2mm_EVA",  T_L3, DR_L3,   5, e5r_poly, [],        e5r_decor, []))
    parts.append(BracerPart("E6L", "4-Slot Angled Vent Left",              3, "2mm_EVA",  T_L3, DR_L3,   5, e6l_poly, [],        e6l_decor, []))
    parts.append(BracerPart("E6R", "4-Slot Angled Vent Right",             3, "2mm_EVA",  T_L3, DR_L3,   5, e6r_poly, [],        e6r_decor, []))
    parts.append(BracerPart("E7L", "Framed Twin Wrist Fin Collar Left",    3, "2mm_EVA",  T_L3, DR_L3,   5, e7l_poly, [],        e7l_decor, []))
    parts.append(BracerPart("E7R", "Framed Twin Wrist Fin Collar Right",   3, "2mm_EVA",  T_L3, DR_L3,   5, e7r_poly, [],        e7r_decor, []))

    # Strictly clip every score & hidden line inside solid foam, then project to curved flat 2D!
    for pt in parts:
        safe_clip_tv = offset_tv_poly(pt.poly_tv, -0.35) or pt.poly_tv
        pt.hidden_marks_tv = [l for ln in pt.hidden_marks_tv for l in extract_lines(ln.intersection(safe_clip_tv))]
        pt.decor_scores_tv = [l for ln in pt.decor_scores_tv for l in extract_lines(ln.intersection(safe_clip_tv))]

        pt.flat_poly = tv_poly_to_flat2d(pt.poly_tv, pt.dr_mm, step_mm=1.6)
        pt.flat_hidden = [tv_line_to_flat2d(ln, pt.dr_mm, step_mm=1.6) for ln in pt.hidden_marks_tv]
        pt.flat_decor = [tv_line_to_flat2d(ln, pt.dr_mm, step_mm=1.6) for ln in pt.decor_scores_tv]
        safe_flat = pt.flat_poly.buffer(-0.4)
        for txt, th_deg, vv, hmm in pt.hidden_labels_tv:
            cx, cy = tv_to_flat2d(math.radians(th_deg), vv, pt.dr_mm)
            for sln in stroke_text_lines(txt, cx, cy, height_mm=hmm):
                pt.flat_hidden.extend(extract_lines(sln.intersection(safe_flat)))

    return parts


def build_kerf_test_swatch() -> BracerPart:
    outer = box(0, 0, 48, 24)
    for idx, w in enumerate([4.8, 5.0, 5.2]):
        outer = outer.difference(box(5.0 + idx * 9.0, 12.0, 5.0 + idx * 9.0 + w, 24.5))
    decor: List[LineString] = []
    rad = 2.4
    for row in range(3):
        for col in range(2):
            cx = 36.0 + col * 4.2 + (2.1 if row % 2 else 0.0)
            cy = 7.0 + row * 3.8
            decor.append(LineString([(cx + rad * math.cos(math.radians(60 * k + 30)),
                                      cy + rad * math.sin(math.radians(60 * k + 30))) for k in range(7)]))
    pt = BracerPart("T1", "Laser Power & Kerf Calibration Swatch", 99, "2mm_EVA", 2.0, 0.0, 0, outer)
    pt.flat_poly = outer
    pt.flat_hidden = stroke_text_lines("TEST", 16.0, 6.0, 3.4)
    pt.flat_decor = decor
    return pt


# ============================================================================
# 6. SHEET NESTING & EXPORTERS (IDENTICAL PROVEN PIPELINE)
# ============================================================================
@dataclass
class PlacedPart:
    part: BracerPart
    poly: Polygon
    hidden: List[LineString]
    decor: List[LineString]
    rot_deg: float = 0.0


def transform_part(part: BracerPart, rot_deg: float = 0.0, tx: float = 0.0, ty: float = 0.0) -> PlacedPart:
    poly, hidden, decor = part.flat_poly, list(part.flat_hidden), list(part.flat_decor)
    if abs(rot_deg) > 1e-6:
        poly = shp_rotate(poly, rot_deg, origin=(0, 0))
        hidden = [shp_rotate(l, rot_deg, origin=(0, 0)) for l in hidden]
        decor = [shp_rotate(l, rot_deg, origin=(0, 0)) for l in decor]
    minx, miny, _, _ = poly.bounds
    dx, dy = tx - minx, ty - miny
    return PlacedPart(
        part,
        shp_translate(poly, dx, dy),
        [shp_translate(l, dx, dy) for l in hidden],
        [shp_translate(l, dx, dy) for l in decor],
        rot_deg,
    )


def shelf_nest_sheet(
    parts_with_rot: List[Tuple[BracerPart, float]],
    sheet_w: float = SHEET_W,
    sheet_h: float = SHEET_H,
    margin: float = MARGIN,
    gap: float = 5.0,
) -> List[PlacedPart]:
    placed: List[PlacedPart] = []
    items = []
    for pt, rdeg in parts_with_rot:
        p0 = shp_rotate(pt.flat_poly, rdeg, origin=(0, 0)) if abs(rdeg) > 1e-6 else pt.flat_poly
        minx, miny, maxx, maxy = p0.bounds
        items.append((maxy - miny, maxx - minx, pt, rdeg))
    items.sort(key=lambda t: (-t[0], -t[1]))

    placed_bufs: List[Polygon] = []
    for h, w, pt, rdeg in items:
        best = None
        for try_rot in [rdeg, (rdeg + 90.0) % 180.0]:
            c0 = transform_part(pt, rot_deg=try_rot, tx=0.0, ty=0.0)
            _, _, cw, ch = c0.poly.bounds
            if cw > sheet_w - 2 * margin or ch > sheet_h - 2 * margin:
                continue
            step = 3.5
            found = None
            y = margin
            while y + ch <= sheet_h - margin + 1e-6:
                x = margin
                while x + cw <= sheet_w - margin + 1e-6:
                    test_p = shp_translate(c0.poly, x, y)
                    if all(not test_p.intersects(pb) for pb in placed_bufs):
                        found = (try_rot, x, y)
                        break
                    x += step
                if found:
                    break
                y += step
            if found:
                best = found
                break
        if best is None:
            raise RuntimeError(f"Could not pack {pt.part_id} ({w:.1f}x{h:.1f}mm) into {sheet_w}x{sheet_h}mm!")
        pp = transform_part(pt, rot_deg=best[0], tx=best[1], ty=best[2])
        placed.append(pp)
        placed_bufs.append(pp.poly.buffer(gap * 0.5))
    return placed


def export_svg(sheet_name: str, placed: List[PlacedPart], out_path: Path, flip_y: bool = True) -> None:
    dwg = svgwrite.Drawing(str(out_path), size=(f"{SHEET_W:.2f}mm", f"{SHEET_H:.2f}mm"), viewBox=f"0 0 {SHEET_W:.2f} {SHEET_H:.2f}")
    fy = (lambda y: SHEET_H - y) if flip_y else (lambda y: y)

    def path_d(coords, close=True):
        pts = list(coords)
        if not pts:
            return ""
        segs = [f"M {pts[0][0]:.3f} {fy(pts[0][1]):.3f}"] + [f"L {x:.3f} {fy(y):.3f}" for x, y in pts[1:]]
        if close:
            segs.append("Z")
        return " ".join(segs)

    dwg.add(dwg.g(id="T1_Sheet_Bounds_300x240mm", stroke="#00C853", fill="none", stroke_width="0.25")).add(
        dwg.rect(insert=(0, 0), size=(SHEET_W, SHEET_H))
    )
    g_hid = dwg.add(dwg.g(id="C01_Hidden_Alignment_Score", stroke="#0000FF", fill="none", stroke_width="0.20"))
    g_dec = dwg.add(dwg.g(id="C02_Decorative_Surface_Score", stroke="#FF0000", fill="none", stroke_width="0.20"))
    g_cut = dwg.add(dwg.g(id="C00_Cut_Through", stroke="#000000", fill="none", stroke_width="0.25"))

    for pp in placed:
        for ln in pp.hidden:
            g_hid.add(dwg.path(d=path_d(ln.coords, False)))
        for ln in pp.decor:
            g_dec.add(dwg.path(d=path_d(ln.coords, False)))
        for hole in pp.poly.interiors:
            g_cut.add(dwg.path(d=path_d(hole.coords, True)))
        g_cut.add(dwg.path(d=path_d(pp.poly.exterior.coords, True)))
    dwg.save(pretty=True)


def export_dxf(placed: List[PlacedPart], out_path: Path) -> None:
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    doc.layers.add("C00_CUT_THROUGH", color=7)
    doc.layers.add("C01_HIDDEN_ALIGN_SCORE", color=5)
    doc.layers.add("C02_DECOR_SURFACE_SCORE", color=1)
    doc.layers.add("T1_SHEET_BOUNDS_300x240", color=3)
    msp.add_lwpolyline([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], close=True, dxfattribs={"layer": "T1_SHEET_BOUNDS_300x240"})
    for pp in placed:
        for ln in pp.hidden:
            msp.add_lwpolyline(list(ln.coords), close=False, dxfattribs={"layer": "C01_HIDDEN_ALIGN_SCORE"})
        for ln in pp.decor:
            msp.add_lwpolyline(list(ln.coords), close=False, dxfattribs={"layer": "C02_DECOR_SURFACE_SCORE"})
        for hole in pp.poly.interiors:
            msp.add_lwpolyline(list(hole.coords)[:-1], close=True, dxfattribs={"layer": "C00_CUT_THROUGH"})
        msp.add_lwpolyline(list(pp.poly.exterior.coords)[:-1], close=True, dxfattribs={"layer": "C00_CUT_THROUGH"})
    doc.saveas(str(out_path))


def export_lbrn2(sheet_title: str, material_tag: str, placed: List[PlacedPart], out_path: Path) -> None:
    if material_tag == "5mm_EVA":
        cut_speed, cut_maxp, cut_minp = 45.0, 32.0, 22.0
    elif material_tag == "2mm_EVA":
        cut_speed, cut_maxp, cut_minp = 75.0, 22.0, 15.0
    else:
        cut_speed, cut_maxp, cut_minp = 90.0, 16.0, 12.0

    def path_xml(coords: Sequence[Tuple[float, float]], cut_idx: int, closed: bool) -> str:
        pts = list(coords)
        if closed and len(pts) > 1 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) < 2:
            return ""
        v_str = "".join(f"V{x:.3f} {SHEET_H - y:.3f}" for x, y in pts)
        p_str = "LineClosed" if closed else "".join(f"L{i} {i+1}" for i in range(len(pts) - 1))
        return (
            f'    <Shape Type="Path" CutIndex="{cut_idx}">\n'
            f'        <XForm>1 0 0 1 0 0</XForm>\n'
            f'        <VertList>{v_str}</VertList>\n'
            f'        <PrimList>{p_str}</PrimList>\n'
            f'    </Shape>'
        )

    cut_settings = f"""    <CutSetting type="Cut">
        <index Value="1"/>
        <name Value="C01 Hidden Align Score (Low Power)"/>
        <minPower Value="10"/>
        <maxPower Value="12"/>
        <speed Value="160"/>
        <priority Value="0"/>
        <airAssist Value="1"/>
    </CutSetting>
    <CutSetting type="Cut">
        <index Value="2"/>
        <name Value="C02 Decor Score + Micro-Hex"/>
        <minPower Value="11"/>
        <maxPower Value="14"/>
        <speed Value="130"/>
        <priority Value="1"/>
        <airAssist Value="1"/>
    </CutSetting>
    <CutSetting type="Cut">
        <index Value="0"/>
        <name Value="C00 Cut Through ({xml_esc.escape(material_tag)})"/>
        <minPower Value="{cut_minp:.0f}"/>
        <maxPower Value="{cut_maxp:.0f}"/>
        <speed Value="{cut_speed:.0f}"/>
        <priority Value="2"/>
        <airAssist Value="1"/>
    </CutSetting>
    <CutSetting type="Tool">
        <index Value="30"/>
        <name Value="T1 Sheet Frame 300x240mm (No Output)"/>
        <doOutput Value="0"/>
        <show Value="1"/>
    </CutSetting>"""

    shapes = [path_xml([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], 30, True)]
    for pp in placed:
        part_shapes = []
        for ln in pp.hidden:
            s = path_xml(ln.coords, 1, False)
            if s: part_shapes.append(s)
        for ln in pp.decor:
            s = path_xml(ln.coords, 2, False)
            if s: part_shapes.append(s)
        for hole in pp.poly.interiors:
            s = path_xml(hole.coords, 0, True)
            if s: part_shapes.append(s)
        s = path_xml(pp.poly.exterior.coords, 0, True)
        if s: part_shapes.append(s)
        if part_shapes:
            shapes.append(
                '    <Shape Type="Group">\n        <XForm>1 0 0 1 0 0</XForm>\n        <Children>\n'
                + "\n".join("        " + line for ps in part_shapes for line in ps.splitlines())
                + "\n        </Children>\n    </Shape>"
            )

    notes = xml_esc.escape(
        f"EmberCore Cyber-Greeble EVA Foam Bracer v2 (Consolidated 14-Piece Edition) - {sheet_title}\n"
        f"Sheet area: 300 x 240 mm. Closed-cell EVA foam ONLY (NEVER PVC). Exhaust + Air Assist ON."
    )
    out_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<LightBurnProject AppVersion="1.6.00" FormatVersion="1" MaterialHeight="0" MirrorX="False" MirrorY="False">\n'
        '    <VariableText><Start Value="0"/><End Value="999"/><Current Value="0"/><Increment Value="1"/><AutoAdvance Value="0"/></VariableText>\n'
        '    <UIPrefs><Optimize_ByLayer Value="1"/><Optimize_InnerShapesFirst Value="1"/></UIPrefs>\n'
        f'{cut_settings}\n' + "\n".join(shapes) + "\n"
        f'    <Notes ShowOnLoad="0" Notes="{notes}"/>\n</LightBurnProject>\n',
        encoding="utf-8",
    )


def export_sheet_blueprint_png(title: str, subtitle: str, placed: List[PlacedPart], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 8.2), dpi=200)
    fig.patch.set_facecolor("#F7F8FA")
    ax.set_facecolor("#FFFFFF")
    for gx in range(0, int(SHEET_W) + 1, 10):
        ax.axvline(gx, color="#ECEFF4" if gx % 50 else "#DCE2EC", lw=0.6 if gx % 50 else 0.9, zorder=0)
    for gy in range(0, int(SHEET_H) + 1, 10):
        ax.axhline(gy, color="#ECEFF4" if gy % 50 else "#DCE2EC", lw=0.6 if gy % 50 else 0.9, zorder=0)
    ax.add_patch(mpatches.Rectangle((0, 0), SHEET_W, SHEET_H, fill=False, ec="#16A34A", lw=1.8, ls="--", zorder=2))

    for pp in placed:
        xs, ys = pp.poly.exterior.xy
        ax.fill(xs, ys, facecolor="#262A33", edgecolor="#000000", lw=1.35, alpha=0.92, zorder=3)
        for hole in pp.poly.interiors:
            hx, hy = hole.xy
            ax.fill(hx, hy, facecolor="#FFFFFF", edgecolor="#000000", lw=0.95, zorder=4)
        for ln in pp.hidden:
            lx, ly = ln.xy
            ax.plot(lx, ly, color="#38BDF8", lw=0.9, ls="--", zorder=5)
        for ln in pp.decor:
            lx, ly = ln.xy
            ax.plot(lx, ly, color="#FB7185", lw=0.72, zorder=6)
        rp = pp.poly.representative_point()
        ax.text(
            rp.x, rp.y, pp.part.part_id,
            fontsize=8.5, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=10,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#EA580C", edgecolor="#FFFFFF", lw=0.9),
        )

    ax.set_xlim(-6, SHEET_W + 6)
    ax.set_ylim(-6, SHEET_H + 6)
    ax.set_aspect("equal")
    ax.set_xlabel("Width (mm) — Fits OMTech 2028 & Bambu H2D / H2C / R1", fontsize=9, color="#334155")
    ax.set_ylabel("Height (mm)", fontsize=9, color="#334155")
    ax.set_title(f"{title}\n{subtitle}", fontsize=11.5, fontweight="bold", color="#0F172A", pad=10)
    handles = [
        mpatches.Patch(facecolor="#262A33", edgecolor="#000000", label="C00 Black: Cut Through"),
        plt.Line2D([0], [0], color="#38BDF8", lw=1.5, ls="--", label="C01 Blue: Hidden Alignment Score (100% Covered)"),
        plt.Line2D([0], [0], color="#FB7185", lw=1.5, label="C02 Red: Surface Detail / Micro-Hex / Hex Halo Score"),
        plt.Line2D([0], [0], color="#16A34A", lw=1.6, ls="--", label="T1 Green: 300 x 240 mm Sheet Boundary"),
    ]
    ax.legend(handles=handles, loc="upper right", fontsize=8.0, frameon=True, facecolor="#FFFFFF", framealpha=0.96)
    plt.tight_layout()
    fig.savefig(str(out_path), dpi=200)
    plt.close(fig)


def export_3d_manifest(parts: List[BracerPart], out_path: Path) -> None:
    payload = {"bracer_len_mm": BRACER_LEN, "r_inner_wrist_mm": R_INNER_WRIST, "r_inner_elbow_mm": R_INNER_ELBOW, "parts": []}
    for pt in parts:
        r_in, r_out = {
            0: (0.0, T_L0),
            10: (0.0, T_L0),
            1: (T_L0, T_L0 + T_L1),
            11: (T_L0, T_L0 + T_L1),
            9: (T_L0 + T_L1 - 0.1, T_L0 + T_L1 + 0.6),
            2: (T_L0 + T_L1, T_L0 + T_L1 + T_L2),
            3: (T_L0 + T_L1 + T_L2, T_L0 + T_L1 + T_L2 + T_L3),
        }[pt.layer_idx]
        polys = [pt.poly_tv] if isinstance(pt.poly_tv, Polygon) else list(pt.poly_tv.geoms)
        payload["parts"].append({
            "part_id": pt.part_id, "name": pt.name, "layer_idx": pt.layer_idx,
            "material": pt.material, "step_num": pt.step_num, "thickness_mm": pt.thickness_mm,
            "r_in_mm": r_in, "r_out_mm": r_out,
            "polygons_tv": [{
                "exterior": [[round(float(th), 6), round(float(v), 3)] for th, v in pg.exterior.coords],
                "interiors": [[[round(float(th), 6), round(float(v), 3)] for th, v in h.coords] for h in pg.interiors],
            } for pg in polys],
            "decor_lines_tv": [[[round(float(th), 6), round(float(v), 3)] for th, v in ln.coords] for ln in pt.decor_scores_tv],
            "hidden_lines_tv": [[[round(float(th), 6), round(float(v), 3)] for th, v in ln.coords] for ln in pt.hidden_marks_tv],
        })
    out_path.write_text(json.dumps(payload, indent=1), encoding="utf-8")


def main() -> None:
    for d in [DIR_LB, DIR_MW, DIR_3D, DIR_BP]:
        d.mkdir(parents=True, exist_ok=True)

    parts = build_all_bracer_parts()
    by_id = {p.part_id: p for p in parts}
    swatch = build_kerf_test_swatch()

    print(f"=== EMBERCORE CYBER-GREEBLE BRACER v2 — CONSOLIDATED ({len(parts)-1} FOAM + 1 DIFFUSER) ===")
    for p in parts:
        minx, miny, maxx, maxy = p.flat_poly.bounds
        print(
            f"  {p.part_id:4s} | L{p.layer_idx} ({p.material:8s}) | "
            f"{maxx-minx:6.1f} x {maxy-miny:6.1f} mm | "
            f"holes={len(p.flat_poly.interiors):2d} | hidden={len(p.flat_hidden):2d} | decor={len(p.flat_decor):3d}"
        )

    sheets = [
        (
            "Sheet1A_5mm_EVA_BaseShell_USB", "5mm_EVA",
            "Sheet 1A (Option A: USB Corded) — 5 mm Black EVA (Layer 0: Inner Base Shell)",
            "300 x 240 mm | Tear-proof 1\" strap slots + hidden Layer 1 alignment & LED centerline",
            [(by_id["A1"], 90.0)],
        ),
        (
            "Sheet1A_5mm_EVA_BaseShell_Battery", "5mm_EVA",
            "Sheet 1A (Option B: Cordless Battery) — 5 mm Black EVA (Layer 0: Base Shell + Underside Hatch)",
            "300 x 240 mm | Cutout 26x34 mm elbow hatch doubles as press-fit battery cover plug (zero external seams!)",
            [(by_id["A1_BAT"], 90.0)],
        ),
        (
            "Sheet1B_5mm_EVA_LEDSpacer_USB", "5mm_EVA",
            "Sheet 1B (Option A: USB Corded) — 5 mm Black EVA (Layer 1: LED Spacer — 1 Piece)",
            "300 x 240 mm | 5 mm LED cavity + 6 mm braided USB cable exit + hidden Layer 2 alignment guides",
            [(by_id["B1"], 90.0)],
        ),
        (
            "Sheet1B_5mm_EVA_LEDSpacer_Battery", "5mm_EVA",
            "Sheet 1B (Option B: Cordless Battery) — 5 mm Black EVA (Layer 1: Enclosed Battery Bay — ZERO CORD!)",
            "300 x 240 mm | 100% solid outer armor + 28x34 mm internal CR2032/LiPo switch bay hidden under elbow crown",
            [(by_id["B1_BAT"], 90.0)],
        ),
        (
            "Sheet2A_2mm_EVA_ArmorDeck", "2mm_EVA",
            "Sheet 2A — 2 mm Black EVA Foam (Layer 2: Consolidated Armor Deck + Unified Side Shells — 3 Pieces!)",
            "300 x 240 mm | C1 (with cooling-rake grooves) + Unified C2L & C2R (with micro-hex mesh & hidden L3 guides)",
            [(by_id["C1"], 90.0), (by_id["C2L"], 90.0), (by_id["C2R"], 90.0)],
        ),
        (
            "Sheet2B_2mm_EVA_HeroGreebles", "2mm_EVA",
            "Sheet 2B — 2 mm Black EVA Foam (Layer 3: Cyber-Vertebrae Exoskeleton & Framed Greebles — 9 Pieces + T1)",
            "300 x 240 mm | 1-Pc Biomech Spine E1, 1-Pc Elbow Grille E3, Scored Hex Emitter E4, Framed Wrist Fins E7L/R",
            [
                (by_id["E1"],  90.0),
                (by_id["E3"],   0.0),
                (by_id["E4"],   0.0),
                (by_id["E5L"],  0.0),
                (by_id["E5R"],  0.0),
                (by_id["E6L"],  0.0),
                (by_id["E6R"],  0.0),
                (by_id["E7L"],  0.0),
                (by_id["E7R"],  0.0),
                (swatch,        0.0),
            ],
        ),
        (
            "Sheet3_Diffuser_Strip", "Diffuser",
            "Sheet 3 — Translucent Frosted Diffuser Insert (1 Piece — D1)",
            "Laser cut OR scissor-cut from exact 1:1 printable template on Page 11 of the PDF manual",
            [(by_id["D1"], 90.0)],
        ),
    ]

    print("\n=== PACKING & EXPORTING v2 SHEETS (<= 300 x 240 mm) ===")
    for fname, mat_tag, title, sub, p_list in sheets:
        placed = shelf_nest_sheet(p_list, SHEET_W, SHEET_H, MARGIN, gap=4.8)
        for i, pp in enumerate(placed):
            minx, miny, maxx, maxy = pp.poly.bounds
            assert minx >= 0 and miny >= 0 and maxx <= SHEET_W and maxy <= SHEET_H, f"OOB {pp.part.part_id}"
            for j in range(i + 1, len(placed)):
                assert not pp.poly.intersects(placed[j].poly), f"OVERLAP {pp.part.part_id} vs {placed[j].part.part_id}"
        all_b = unary_union([pp.poly for pp in placed]).bounds
        export_lbrn2(title, mat_tag, placed, DIR_LB / f"{fname}.lbrn2")
        export_svg(fname, placed, DIR_MW / f"{fname}.svg")
        export_dxf(placed, DIR_MW / f"{fname}.dxf")
        export_sheet_blueprint_png(title, sub, placed, DIR_BP / f"{fname}_Blueprint.png")
        print(f"  OK {fname:32s} | {len(placed):2d} parts | used {all_b[2]-all_b[0]:5.1f} x {all_b[3]-all_b[1]:5.1f} mm")

    export_3d_manifest(parts, DIR_3D / "bracer_3d_manifest.json")
    print("v2 GENERATION COMPLETE: ZERO OVERLAPS, ZERO OUT-OF-BOUNDS!")


if __name__ == "__main__":
    main()
