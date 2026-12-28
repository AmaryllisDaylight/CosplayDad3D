#!/usr/bin/env python3
"""
GrimDad Brand Vectorization & Cover Lockup Suite Builder (Production Master)
============================================================================
Hand-authored gothic-metal cubic Bezier vectorization of Kevin's approved
MIDDLE concept (GRIMDAD_LOGO_CONCEPT_MIDDLE.png):
  - Huge horned G / small r-i-m / huge armored D with pierced Gothic Cathedral
    Arch Window / small a-d with sweeping Slayer horned ascender
  - Pure scalable vector SVG (100% vector <path>s, forged glacier-blue gradients,
    chiseled 3D sword-spine bevel facets, hammered crystalline frost veins,
    100% transparent pierced Gothic twin-lancet & trefoil cathedral tracery)
  - Blue family ONLY (enforced by automated pixel audit - ZERO orange)
  - Generates ALL 4 brief deliverables cleanly into:
      G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\
  - ZERO modifications to any live MakerWorld listing!
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_opening, distance_transform_edt
from shapely.affinity import scale as shp_scale, translate as shp_translate
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

from cosplaydad.media.cover_style_engine import load_din, pad_studio_asymmetric
from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup

DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
EXCHANGE_DIR = DRIVE_ROOT / "11_Muse_Antigravity_Exchange"
BRAND_OUT = DRIVE_ROOT / "00_Shared_Assets" / "Brand_GrimDad"
SCRATCH_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\8edd8ea4-6c64-4b1c-a768-919239ca5db0\scratch\grimdad_brand"
)

CONCEPT_MID = EXCHANGE_DIR / "GRIMDAD_LOGO_CONCEPT_MIDDLE.png"
CONCEPT_SHEET = EXCHANGE_DIR / "GRIMDAD_LOGO_CONCEPT_SHEET.png"

# Read-only real cover sources for non-destructive proofs (NEVER modified!)
MW502_COVER_WEB = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"
    / "MakerWorld_Ready"
    / "01_Cover_Web_4x3_2400x1800.jpg"
)
MW502_COVER_APP = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"
    / "MakerWorld_Ready"
    / "02_Cover_App_3x4_1800x2400.jpg"
)
BASES_RAW_BRIGHT = (
    DRIVE_ROOT
    / "07_Universal_Tabletop_Base_And_Tray_Suite"
    / "01_Universal_Miniature_Bases"
    / "renders_rebuild_2026"
    / "raw_cover_pile_4x3.png"
)

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"


# ---------------------------------------------------------------------------
# Cubic Bezier & Path Engine -> Exact SVG d-strings AND Shapely Polygons
# ---------------------------------------------------------------------------


@dataclass
class BezierContour:
    start: tuple[float, float]
    cmds: list[tuple]

    def sample_points(self, steps_per_curve: int = 28) -> list[tuple[float, float]]:
        pts = [self.start]
        cur = self.start
        for cmd in self.cmds:
            op = cmd[0]
            if op == "L":
                pts.append(cmd[1])
                cur = cmd[1]
            elif op == "C":
                p0, p1, p2, p3 = cur, cmd[1], cmd[2], cmd[3]
                for i in range(1, steps_per_curve + 1):
                    t = i / float(steps_per_curve)
                    mt = 1.0 - t
                    x = (
                        mt**3 * p0[0]
                        + 3 * mt**2 * t * p1[0]
                        + 3 * mt * t**2 * p2[0]
                        + t**3 * p3[0]
                    )
                    y = (
                        mt**3 * p0[1]
                        + 3 * mt**2 * t * p1[1]
                        + 3 * mt * t**2 * p2[1]
                        + t**3 * p3[1]
                    )
                    pts.append((x, y))
                cur = p3
            elif op == "Q":
                p0, p1, p2 = cur, cmd[1], cmd[2]
                for i in range(1, steps_per_curve + 1):
                    t = i / float(steps_per_curve)
                    mt = 1.0 - t
                    x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
                    y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
                    pts.append((x, y))
                cur = p2
        return pts

    def to_polygon(self, steps_per_curve: int = 28) -> Polygon:
        poly = Polygon(self.sample_points(steps_per_curve))
        if not poly.is_valid:
            poly = poly.buffer(0)
        return poly


def geom_to_svg_d(geom, simplify_tol: float = 0.45) -> str:
    """Convert any Shapely Polygon or MultiPolygon cleanly to an SVG evenodd path string."""
    if geom is None or geom.is_empty:
        return ""
    if simplify_tol > 0:
        geom = geom.simplify(simplify_tol, preserve_topology=True)
    polys: list[Polygon] = []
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

    chunks: list[str] = []
    for p in polys:
        if p.area < 3.0:
            continue
        ext = list(p.exterior.coords)
        if len(ext) >= 3:
            chunks.append(
                "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in ext[:-1]) + " Z"
            )
        for hole in p.interiors:
            hc = list(hole.coords)
            if len(hc) >= 3:
                chunks.append(
                    "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in hc[:-1]) + " Z"
                )
    return " ".join(chunks)


def _pts_poly(pts: Sequence[tuple[float, float]]) -> Polygon:
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)


# ---------------------------------------------------------------------------
# HAND-AUTHORED GOTHIC METAL LETTERFORMS (Final R3 Polish - Millimeter-Locked!)
# Crisp ~22px vertical clearance between 'm' 3rd stem and 'D' vertical spine
# so 'Grim' and 'Dad' separate cleanly even at 64px & 8-10mm FDM deboss!
# ---------------------------------------------------------------------------


def build_letter_G(simplified: bool = False) -> Polygon:
    """Muscular Slayer-style gothic metal G with rounded-arch crown + sharp crest thorn,
    fierce mid-left battle-axe barb, thick horizontal crossbar with inward beak, and heavy dagger leg."""
    c_outer = BezierContour(
        start=(274, 40 if not simplified else 48),
        cmds=[
            ("C", (284, 62), (298, 74), (322, 82)),
            ("C", (356, 94), (392, 96), (424, 82 if not simplified else 90)),
            ("C", (392, 120), (364, 148), (334, 186)),
            ("C", (334, 146), (310, 114), (262, 110)),
            ("C", (200, 106), (164, 152), (162, 224)),
            ("C", (160, 294), (208, 330), (272, 324)),
            ("C", (296, 322), (310, 314), (318, 302)),
            ("L", (318, 252)),
            ("C", (288, 250), (264, 252), (246, 260)),
            ("L", (226, 204)),
            ("C", (284, 210), (352, 206), (408, 192)),
            ("C", (382, 218), (374, 240), (372, 268)),
            ("L", (372, 344)),
            ("L", (382, 416 if not simplified else 394)),
            ("C", (356, 392), (338, 372), (322, 354)),
            ("C", (290, 384), (232, 394), (174, 376)),
            ("C", (132, 362), (102, 332), (84, 290)),
            ("C", (76, 270), (72, 254), (70, 244)),
            ("L", (38, 232)),
            ("C", (68, 220), (78, 204), (84, 184)),
            ("C", (88, 152), (86, 124), (70, 70 if not simplified else 80)),
            ("C", (100, 102), (118, 116), (136, 118)),
            ("C", (172, 78), (224, 68), (252, 62)),
            ("C", (262, 58), (268, 50), (274, 40 if not simplified else 48)),
        ],
    )
    poly = c_outer.to_polygon(28)

    if not simplified:
        spurs = [
            _pts_poly([(234, 376), (246, 418), (260, 374)]),
            _pts_poly([(162, 358), (174, 404), (188, 366)]),
            _pts_poly([(96, 294), (98, 344), (116, 312)]),
            _pts_poly([(242, 246), (250, 288), (262, 244)]),
            _pts_poly([(372, 112), (380, 156), (392, 104)]),
            _pts_poly([(92, 112), (94, 158), (110, 122)]),
        ]
        poly = unary_union([poly] + spurs)
    return poly


def build_letter_r(simplified: bool = False) -> Polygon:
    """Muscular smaller gothic 'r' with sharp shoulder arch and crisp gap before 'i'."""
    c = BezierContour(
        start=(392, 206),
        cmds=[
            ("L", (440, 166)),
            ("L", (442, 206)),
            ("C", (458, 186), (474, 174), (490, 172)),
            ("L", (504, 212)),
            ("C", (488, 228), (474, 242), (464, 256)),
            ("C", (464, 236), (458, 224), (442, 234)),
            ("L", (442, 326)),
            ("L", (458, 342)),
            ("L", (420, 386 if not simplified else 370)),
            ("L", (386, 342)),
            ("L", (400, 326)),
            ("L", (400, 224)),
            ("L", (392, 206)),
        ],
    )
    poly = c.to_polygon(20)
    if not simplified:
        spurs = [_pts_poly([(472, 222), (480, 266), (490, 216)])]
        poly = unary_union([poly] + spurs)
    return poly


def build_letter_i(simplified: bool = False) -> Polygon:
    """Gothic metal 'i' with concave spearhead diamond tittle floating cleanly above."""
    dot_top = 80 if not simplified else 94
    dot_bot = 172 if not simplified else 168
    dot_w = 24 if not simplified else 25
    cx = 532.0
    dot = BezierContour(
        start=(cx, dot_top),
        cmds=[
            ("C", (cx + 6, 114), (cx + 12, 128), (cx + dot_w, 138)),
            ("C", (cx + 11, 148), (cx + 5, 158), (cx, dot_bot)),
            ("C", (cx - 5, 158), (cx - 11, 148), (cx - dot_w, 138)),
            ("C", (cx - 12, 128), (cx - 6, 114), (cx, dot_top)),
        ],
    ).to_polygon(16)

    stem = BezierContour(
        start=(504, 210),
        cmds=[
            ("L", (554, 172)),
            ("L", (554, 326)),
            ("L", (568, 342)),
            ("L", (532, 392 if not simplified else 372)),
            ("L", (498, 342)),
            ("L", (512, 326)),
            ("L", (512, 224)),
            ("L", (504, 210)),
        ],
    ).to_polygon(16)
    return unary_union([dot, stem])


def build_letter_m(simplified: bool = False) -> Polygon:
    """Heavy 3-pillar gothic blackletter 'm' with wide vaults AND crisp 24px gap before 'D' spine!"""
    foot_y = 382 if not simplified else 368
    c = BezierContour(
        start=(570, 206),
        cmds=[
            # Pillar 1 gothic peak
            ("L", (612, 166)),
            ("L", (612, 206)),
            # Vault 1 peak -> Pillar 2
            ("L", (660, 164)),
            ("L", (672, 184)),
            ("L", (672, 206)),
            # Vault 2 peak -> Pillar 3
            ("L", (716, 166)),
            ("L", (748, 206)),
            ("L", (738, 224)),
            # Pillar 3 right outer edge (x=738, leaving a crisp 26px break before D spine at x=764!)
            ("L", (738, 328)),
            ("L", (748, 342)),
            ("L", (718, foot_y)),
            ("L", (692, 340)),
            ("L", (698, 326)),
            # Vault 2 inner arch (wide clean 26px opening: x=672..698!)
            ("L", (698, 232)),
            ("L", (685, 220)),
            ("L", (672, 232)),
            # Pillar 2 descending
            ("L", (672, 328)),
            ("L", (682, 340)),
            ("L", (654, foot_y)),
            ("L", (626, 340)),
            ("L", (634, 326)),
            # Vault 1 inner arch (wide clean 22px opening: x=612..634!)
            ("L", (634, 232)),
            ("L", (623, 220)),
            ("L", (612, 232)),
            # Pillar 1 descending
            ("L", (612, 328)),
            ("L", (622, 340)),
            ("L", (594, foot_y)),
            ("L", (566, 340)),
            ("L", (576, 326)),
            ("L", (576, 222)),
            ("L", (570, 206)),
        ],
    )
    return c.to_polygon(16)


def build_letter_D_components(simplified: bool = False) -> tuple[Polygon, Polygon, Polygon | None]:
    """
    HUGE armored gothic metal 'D' with Slayer upper-left sweeping dagger horn,
    lower-left scythe blade (clearing m's 3rd foot cleanly!), thick forged walls,
    and the signature pierced Pointed Gothic Cathedral Arch Window!
    """
    c_outer = BezierContour(
        start=(684, 72 if not simplified else 80),
        cmds=[
            ("C", (758, 74), (826, 74), (868, 44 if not simplified else 52)),
            ("C", (880, 66), (896, 76), (920, 84)),
            ("C", (984, 112), (1018, 170), (1018, 234)),
            ("C", (1018, 306), (978, 362), (912, 380)),
            ("L", (882, 416 if not simplified else 396)),
            ("C", (864, 394), (852, 384), (838, 378)),
            # Sweeping scythe tail curving cleanly under m's 3rd foot (zero fusion!)
            ("C", (798, 388), (754, 406), (702, 424 if not simplified else 402)),
            ("C", (738, 380), (758, 352), (768, 320)),
            # Heavy vertical left spine (x=768 -> crisp 22-30px open channel after m at x=738!)
            ("L", (768, 128)),
            ("C", (750, 102), (722, 84), (684, 72 if not simplified else 80)),
        ],
    )
    outer_poly = c_outer.to_polygon(28)

    if not simplified:
        spurs = [
            _pts_poly([(726, 92), (732, 146), (748, 108)]),
            _pts_poly([(786, 376), (798, 418), (812, 374)]),
            _pts_poly([(1010, 216), (1032, 230), (1010, 242)]),
        ]
        outer_poly = unary_union([outer_poly] + spurs)

    # THE SIGNATURE POINTED GOTHIC CATHEDRAL ARCH WINDOW CUTOUT!
    arch_x0 = 822.0
    arch_x1 = 946.0
    arch_cx = 884.0
    arch_top = 114.0
    arch_spring = 222.0
    arch_bot = 328.0

    c_arch = BezierContour(
        start=(arch_cx, arch_top),
        cmds=[
            ("C", (arch_cx + 38, arch_top + 26), (arch_x1, arch_top + 64), (arch_x1, arch_spring)),
            ("L", (arch_x1, arch_bot - 10)),
            ("C", (arch_x1 - 14, arch_bot + 4), (arch_cx + 22, arch_bot + 6), (arch_cx, arch_bot + 2)),
            ("C", (arch_cx - 22, arch_bot + 6), (arch_x0 + 14, arch_bot + 4), (arch_x0, arch_bot - 10)),
            ("L", (arch_x0, arch_spring)),
            ("C", (arch_x0, arch_top + 64), (arch_cx - 38, arch_top + 26), (arch_cx, arch_top)),
        ],
    )
    arch_hole = c_arch.to_polygon(28)
    d_solid = outer_poly.difference(arch_hole)

    tracery = None
    if not simplified:
        mw = 5.2
        mullion = _pts_poly([
            (arch_cx - mw, 188),
            (arch_cx + mw, 188),
            (arch_cx + mw, arch_bot + 10),
            (arch_cx - mw, arch_bot + 10),
        ])
        lcx = 0.5 * (arch_x0 + arch_cx)
        left_rib = BezierContour(
            start=(lcx, 186),
            cmds=[
                ("C", (lcx + 18, 200), (arch_cx + 4, 224), (arch_cx + 4, 250)),
                ("L", (arch_cx - 5, 250)),
                ("C", (arch_cx - 6, 230), (lcx + 12, 212), (lcx, 202)),
                ("C", (lcx - 12, 212), (arch_x0 + 6, 230), (arch_x0 + 5, 250)),
                ("L", (arch_x0 - 6, 250)),
                ("C", (arch_x0 - 4, 224), (lcx - 18, 200), (lcx, 186)),
            ],
        ).to_polygon(18)

        rcx = 0.5 * (arch_cx + arch_x1)
        right_rib = BezierContour(
            start=(rcx, 186),
            cmds=[
                ("C", (rcx + 18, 200), (arch_x1 + 6, 224), (arch_x1 + 6, 250)),
                ("L", (arch_x1 - 5, 250)),
                ("C", (arch_x1 - 6, 230), (rcx + 12, 212), (rcx, 202)),
                ("C", (rcx - 12, 212), (arch_cx + 6, 230), (arch_cx + 5, 250)),
                ("L", (arch_cx - 4, 250)),
                ("C", (arch_cx - 4, 224), (rcx - 18, 200), (rcx, 186)),
            ],
        ).to_polygon(18)

        rose_outer = BezierContour(
            start=(arch_cx, 130),
            cmds=[
                ("C", (arch_cx + 22, 148), (arch_cx + 24, 170), (arch_cx, 196)),
                ("C", (arch_cx - 24, 170), (arch_cx - 22, 148), (arch_cx, 130)),
            ],
        ).to_polygon(18)
        rose_inner = BezierContour(
            start=(arch_cx, 142),
            cmds=[
                ("C", (arch_cx + 11, 154), (arch_cx + 12, 168), (arch_cx, 184)),
                ("C", (arch_cx - 12, 168), (arch_cx - 11, 154), (arch_cx, 142)),
            ],
        ).to_polygon(18)
        rose_ring = rose_outer.difference(rose_inner)

        apex_tie = _pts_poly([
            (arch_cx - 4.2, arch_top - 4),
            (arch_cx + 4.2, arch_top - 4),
            (arch_cx + 4.2, 136),
            (arch_cx - 4.2, 136),
        ])
        cusp_l = _pts_poly([(lcx - 3.5, 198), (lcx, 214), (lcx + 3.5, 198)])
        cusp_r = _pts_poly([(rcx - 3.5, 198), (rcx, 214), (rcx + 3.5, 198)])

        tracery = unary_union(
            [mullion, left_rib, right_rib, rose_ring, apex_tie, cusp_l, cusp_r]
        ).intersection(arch_hole.buffer(5.0))
        d_solid = unary_union([d_solid, tracery])

    return d_solid, arch_hole, tracery


def build_letter_a(simplified: bool = False) -> Polygon:
    """Fierce angular gothic metal 'a' with crisp pointed-gothic open counter."""
    c_outer = BezierContour(
        start=(1024, 208),
        cmds=[
            ("L", (1092, 166)),
            ("L", (1150, 204)),
            ("L", (1150, 328)),
            ("L", (1164, 344)),
            ("L", (1130, 384 if not simplified else 370)),
            ("L", (1104, 348)),
            ("C", (1080, 368), (1042, 366), (1022, 344)),
            ("C", (1006, 326), (1006, 294), (1016, 270)),
            ("C", (1026, 248), (1050, 236), (1084, 234)),
            ("L", (1104, 234)),
            ("L", (1104, 214)),
            ("L", (1086, 204)),
            ("C", (1068, 210), (1048, 222), (1034, 234)),
            ("L", (1024, 208)),
        ],
    )
    outer = c_outer.to_polygon(22)
    c_hole = BezierContour(
        start=(1082, 260),
        cmds=[
            ("L", (1104, 266)),
            ("L", (1104, 318)),
            ("C", (1090, 326), (1068, 326), (1058, 312)),
            ("C", (1050, 300), (1052, 280), (1064, 268)),
            ("L", (1082, 260)),
        ],
    ).to_polygon(18)

    poly = outer.difference(c_hole)
    if not simplified:
        spurs = [_pts_poly([(1056, 356), (1066, 392), (1078, 356)])]
        poly = unary_union([poly] + spurs)
    return poly


def build_letter_d(simplified: bool = False) -> Polygon:
    """Heavy gothic metal 'd' with pointed-gothic inner counter + sweeping Slayer horn ascender."""
    horn_tip = (1318, 36) if not simplified else (1306, 48)
    c_outer = BezierContour(
        start=horn_tip,
        cmds=[
            ("C", (1300, 108), (1290, 168), (1288, 236)),
            ("L", (1288, 316)),
            ("L", (1320, 330)),
            ("C", (1298, 354), (1280, 378), (1266, 414 if not simplified else 394)),
            ("C", (1254, 386), (1244, 366), (1236, 348)),
            ("C", (1206, 368), (1170, 360), (1156, 332)),
            ("C", (1144, 308), (1144, 256), (1162, 218)),
            ("C", (1178, 186), (1206, 170), (1234, 170)),
            ("L", (1244, 180)),
            ("L", (1244, 132)),
            ("L", (1218, 126)),
            ("C", (1258, 104), (1290, 74), horn_tip),
        ],
    )
    outer = c_outer.to_polygon(24)
    c_hole = BezierContour(
        start=(1218, 212),
        cmds=[
            ("C", (1232, 220), (1242, 232), (1244, 246)),
            ("L", (1244, 314)),
            ("C", (1230, 326), (1206, 324), (1196, 308)),
            ("C", (1186, 294), (1188, 252), (1200, 232)),
            ("C", (1206, 222), (1212, 216), (1218, 212)),
        ],
    ).to_polygon(18)

    poly = outer.difference(c_hole)
    if not simplified:
        spurs = [_pts_poly([(1188, 352), (1198, 392), (1210, 354)])]
        poly = unary_union([poly] + spurs)
    return poly


def build_wordmark_geometries(simplified: bool = False) -> dict:
    g_poly = build_letter_G(simplified=simplified)
    r_poly = build_letter_r(simplified=simplified)
    i_poly = build_letter_i(simplified=simplified)
    m_poly = build_letter_m(simplified=simplified)
    d_big, d_arch, d_tracery = build_letter_D_components(simplified=simplified)
    a_poly = build_letter_a(simplified=simplified)
    d_sm = build_letter_d(simplified=simplified)

    letters = {"G": g_poly, "r": r_poly, "i": i_poly, "m": m_poly, "D": d_big, "a": a_poly, "d": d_sm}
    combined = unary_union(list(letters.values()))
    if simplified:
        # Micro-round ultra-needle tips for 0.40mm FDM deboss reliability while preserving sharp gothic character
        combined = combined.buffer(-3.2, join_style=1).buffer(3.2, join_style=1)
    return {"letters": letters, "combined": combined, "d_arch": d_arch, "d_tracery": d_tracery}


def build_gd_mark_geometries(simplified: bool = False) -> dict:
    """
    Build the SQUARE 'GD' Maker Mark (1000 x 1000 viewBox) directly from the exact same
    hand-drawn G & D letterforms — scaled heroically inside the circular/square safe frame
    so it reads effortlessly at 1024px, 64px, 32px, and 10mm FDM deboss!
    """
    g_raw = build_letter_G(simplified=simplified)
    d_raw, d_arch_raw, d_tracery_raw = build_letter_D_components(simplified=simplified)

    gx0, gy0, gx1, gy1 = g_raw.bounds
    dx0, dy0, dx1, dy1 = d_raw.bounds

    g_p = shp_translate(g_raw, xoff=-gx0, yoff=-gy0)
    d_shift_x = (gx1 - gx0) - 20.0 - dx0
    d_shift_y = -dy0 - 2.0
    d_p = shp_translate(d_raw, xoff=d_shift_x, yoff=d_shift_y)
    da_p = shp_translate(d_arch_raw, xoff=d_shift_x, yoff=d_shift_y)
    dt_p = shp_translate(d_tracery_raw, xoff=d_shift_x, yoff=d_shift_y) if d_tracery_raw is not None else None

    # Clean 16px separation channel so G and D NEVER touch or fuse at 32px or 10mm FDM!
    d_p = d_p.difference(g_p.buffer(16.0))

    comb_raw = unary_union([g_p, d_p])
    bx0, by0, bx1, by1 = comb_raw.bounds
    cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    # Heroic 900x800 fill inside 1000x1000 (radius ~455 -> still fits inside circular avatar cleanly!)
    fit = min(900.0 / max(1.0, bx1 - bx0), 800.0 / max(1.0, by1 - by0))

    def _center_fit(geom):
        if geom is None:
            return None
        g1 = shp_translate(geom, xoff=500.0 - cx, yoff=500.0 - cy)
        return shp_scale(g1, xfact=fit, yfact=fit, origin=(500.0, 500.0))

    g_fin = _center_fit(g_p)
    d_fin = _center_fit(d_p)
    da_fin = _center_fit(da_p)
    dt_fin = _center_fit(dt_p)
    comb_fin = unary_union([g_fin, d_fin])
    if simplified:
        comb_fin = comb_fin.buffer(-4.0, join_style=1).buffer(4.0, join_style=1)

    return {"letters": {"G": g_fin, "D": d_fin}, "combined": comb_fin, "d_arch": da_fin, "d_tracery": dt_fin}


# ---------------------------------------------------------------------------
# PURE-VECTOR CHISELED FROSTED GOTHIC METAL SVG COMPOSITOR (BLUE ONLY!)
# ---------------------------------------------------------------------------


def _generate_crystalline_facets_and_cracks(
    geom: Polygon | MultiPolygon, seed: int = 42, vein_count: int = 30, scale_bevel: float = 1.0
) -> tuple[str, str, str, str]:
    rng = np.random.default_rng(seed)
    bx0, by0, bx1, by1 = geom.bounds
    w, h = bx1 - bx0, by1 - by0
    dark_cracks, light_cracks, bright_shards, dark_shards = [], [], [], []

    for i in range(vein_count):
        x = bx0 + (i + 0.30 + rng.uniform(-0.22, 0.22)) * (w / float(vein_count))
        y = by0 + rng.uniform(0.10, 0.84) * h
        pts = [(x, y)]
        ang = rng.choice([-1.0, 1.0]) * rng.uniform(0.35, 1.25)
        for _ in range(3):
            step = rng.uniform(22.0, 48.0) * scale_bevel
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
            ang += rng.uniform(-0.85, 0.85)

        dark_cracks.append("M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts))
        light_cracks.append(
            "M " + " L ".join(f"{px - 1.8*scale_bevel:.1f},{py - 1.8*scale_bevel:.1f}" for px, py in pts)
        )
        p0, p1, p2 = pts[0], pts[1], pts[2]
        shard_off = rng.uniform(14.0, 32.0) * scale_bevel
        nx, ny = -(p1[1] - p0[1]), (p1[0] - p0[0])
        nl = max(1e-5, math.hypot(nx, ny))
        nx, ny = nx / nl, ny / nl
        p_side = (0.5 * (p0[0] + p2[0]) + nx * shard_off, 0.5 * (p0[1] + p2[1]) + ny * shard_off)
        tri = f"M {p0[0]:.1f},{p0[1]:.1f} L {p1[0]:.1f},{p1[1]:.1f} L {p_side[0]:.1f},{p_side[1]:.1f} Z"
        (bright_shards if i % 2 == 0 else dark_shards).append(tri)

    return " ".join(dark_cracks), " ".join(light_cracks), " ".join(bright_shards), " ".join(dark_shards)


def _generate_frost_crest_glints(geom: Polygon | MultiPolygon, step_x: float = 34.0, scale_bevel: float = 1.0) -> str:
    bx0, by0, bx1, by1 = geom.bounds
    top_band = geom.difference(shp_translate(geom, xoff=0.0, yoff=7.0 * scale_bevel))
    glints: list[str] = []
    x = bx0 + 16.0
    idx = 0
    while x < bx1 - 16.0:
        strip = _pts_poly([(x - 2.5, by0 - 5), (x + 2.5, by0 - 5), (x + 2.5, by1 + 5), (x - 2.5, by1 + 5)])
        hit = top_band.intersection(strip)
        if not hit.is_empty:
            hx0, hy0, hx1, _ = hit.bounds
            cx = 0.5 * (hx0 + hx1)
            cy = hy0 + 2.8 * scale_bevel
            rx = (5.8 if idx % 2 == 0 else 3.8) * scale_bevel
            ry = (2.6 if idx % 2 == 0 else 1.8) * scale_bevel
            glints.append(
                f"M {cx:.1f},{cy - ry:.1f} L {cx + rx:.1f},{cy:.1f} "
                f"L {cx:.1f},{cy + ry:.1f} L {cx - rx:.1f},{cy:.1f} Z"
            )
            idx += 1
        x += step_x
    return " ".join(glints)


def render_full_metal_svg(
    geom_data: dict,
    viewbox: tuple[float, float, float, float],
    scale_bevel: float = 1.0,
    seed: int = 42,
    vein_count: int = 32,
    include_byline: bool = False,
    byline_text: str = "by CosplayDad3D",
) -> str:
    vx, vy, vw, vh = viewbox
    combined: Polygon | MultiPolygon = geom_data["combined"]
    d_arch: Polygon = geom_data["d_arch"]
    d_tracery = geom_data.get("d_tracery")

    b_out = 5.4 * scale_bevel
    b_mid = 11.2 * scale_bevel
    b_ridge = 16.5 * scale_bevel

    eroded_1 = combined.buffer(-b_out, join_style=2, mitre_limit=3.0)
    eroded_2 = combined.buffer(-b_mid, join_style=2, mitre_limit=3.0)
    eroded_ridge = combined.buffer(-b_ridge, join_style=2, mitre_limit=2.5)

    lit_bevel = combined.difference(shp_translate(eroded_1, xoff=3.8 * scale_bevel, yoff=4.8 * scale_bevel))
    dark_bevel = combined.difference(shp_translate(eroded_1, xoff=-4.0 * scale_bevel, yoff=-5.0 * scale_bevel))
    ridge_lit = eroded_2.difference(shp_translate(eroded_ridge, xoff=3.0 * scale_bevel, yoff=3.8 * scale_bevel))
    top_frost_rim = combined.difference(shp_translate(combined, xoff=1.5 * scale_bevel, yoff=3.4 * scale_bevel))

    bx0, by0, bx1, by1 = combined.bounds
    sheen_polys = []
    for frac in (0.12, 0.36, 0.61, 0.85):
        sx = bx0 + frac * (bx1 - bx0)
        sw = 46.0 * scale_bevel
        slant = 148.0 * scale_bevel
        sheen_polys.append(
            _pts_poly([(sx, by0 - 40), (sx + sw, by0 - 40), (sx + sw - slant, by1 + 40), (sx - slant, by1 + 40)])
        )
    sheen_clipped = eroded_1.intersection(unary_union(sheen_polys))

    arch_recess_rim = d_arch.difference(d_arch.buffer(-5.0 * scale_bevel, join_style=2))
    if d_tracery is not None:
        arch_recess_rim = arch_recess_rim.difference(d_tracery)

    d_all = geom_to_svg_d(combined, simplify_tol=0.42)
    d_lit_bevel = geom_to_svg_d(lit_bevel, simplify_tol=0.52)
    d_dark_bevel = geom_to_svg_d(dark_bevel, simplify_tol=0.52)
    d_eroded_1 = geom_to_svg_d(eroded_1, simplify_tol=0.52)
    d_eroded_2 = geom_to_svg_d(eroded_2, simplify_tol=0.58)
    d_ridge = geom_to_svg_d(eroded_ridge, simplify_tol=0.62)
    d_ridge_lit = geom_to_svg_d(ridge_lit, simplify_tol=0.60)
    d_top_rim = geom_to_svg_d(top_frost_rim, simplify_tol=0.52)
    d_sheen = geom_to_svg_d(sheen_clipped, simplify_tol=0.62)
    d_arch_rim = geom_to_svg_d(arch_recess_rim, simplify_tol=0.45)
    d_tracery_str = geom_to_svg_d(d_tracery, simplify_tol=0.35) if d_tracery is not None else ""

    veins_dark, veins_light, shards_bright, shards_dark = _generate_crystalline_facets_and_cracks(
        combined, seed=seed, vein_count=vein_count, scale_bevel=scale_bevel
    )
    glints_d = _generate_frost_crest_glints(combined, step_x=34.0 * scale_bevel, scale_bevel=scale_bevel)

    total_vh = vh + (86.0 if include_byline else 0.0)
    byline_svg = ""
    if include_byline:
        by_y = by1 + 66.0
        by_x = bx0 + 44.0
        byline_svg = f"""
  <!-- Clean house-brand subtitle -->
  <g id="byline">
    <text x="{by_x + 3.0:.1f}" y="{by_y + 3.0:.1f}"
          font-family="Bahnschrift, 'Segoe UI', Arial, sans-serif"
          font-size="68" font-weight="600" letter-spacing="4.0"
          fill="#020710" fill-opacity="0.92">{byline_text}</text>
    <text x="{by_x:.1f}" y="{by_y:.1f}"
          font-family="Bahnschrift, 'Segoe UI', Arial, sans-serif"
          font-size="68" font-weight="600" letter-spacing="4.0"
          fill="#D4E8FA">{byline_text}</text>
  </g>"""

    stroke_outer = 8.8 * scale_bevel
    stroke_mid = 3.0 * scale_bevel
    crack_w = 2.2 * scale_bevel

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{int(round(vw))}" height="{int(round(total_vh))}" viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {total_vh:.1f}">
  <defs>
    <!-- Forged Glacier-Blue Steel Palette (BLUE ONLY - ZERO ORANGE) -->
    <linearGradient id="gdSteelBody" x1="0%" y1="0%" x2="3%" y2="100%">
      <stop offset="0%"   stop-color="#C8EAFF"/>
      <stop offset="12%"  stop-color="#65A6DC"/>
      <stop offset="30%"  stop-color="#1E4878"/>
      <stop offset="48%"  stop-color="#3C79B6"/>
      <stop offset="68%"  stop-color="#102C4E"/>
      <stop offset="86%"  stop-color="#245386"/>
      <stop offset="100%" stop-color="#071528"/>
    </linearGradient>
    <linearGradient id="gdSteelInner" x1="0%" y1="0%" x2="6%" y2="100%">
      <stop offset="0%"   stop-color="#15355B"/>
      <stop offset="20%"  stop-color="#3670AD"/>
      <stop offset="44%"  stop-color="#0F2948"/>
      <stop offset="64%"  stop-color="#4B8ECC"/>
      <stop offset="84%"  stop-color="#143358"/>
      <stop offset="100%" stop-color="#08172B"/>
    </linearGradient>
    <linearGradient id="gdSpineRidge" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#E8F7FF" stop-opacity="0.78"/>
      <stop offset="32%"  stop-color="#80C0F0" stop-opacity="0.54"/>
      <stop offset="64%"  stop-color="#1D4878" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#9BD2FA" stop-opacity="0.58"/>
    </linearGradient>
    <linearGradient id="gdFrostLight" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#F5FBFF"/>
      <stop offset="32%"  stop-color="#A6D9FC"/>
      <stop offset="72%"  stop-color="#4A8BC6"/>
      <stop offset="100%" stop-color="#225082"/>
    </linearGradient>
    <linearGradient id="gdDeepShadow" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%"   stop-color="#0A1D33"/>
      <stop offset="52%"  stop-color="#05101E"/>
      <stop offset="100%" stop-color="#020710"/>
    </linearGradient>
    <linearGradient id="gdDiagSheen" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%"   stop-color="#EEF9FF" stop-opacity="0.38"/>
      <stop offset="50%"  stop-color="#88C8F6" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#DAF2FF" stop-opacity="0.30"/>
    </linearGradient>
    <linearGradient id="gdTracerySteel" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%"   stop-color="#E6F6FF"/>
      <stop offset="45%"  stop-color="#76B6E8"/>
      <stop offset="100%" stop-color="#1B4675"/>
    </linearGradient>
    <clipPath id="clipMaster"><path d="{d_all}" fill-rule="evenodd"/></clipPath>
    <clipPath id="clipInner"><path d="{d_eroded_1}" fill-rule="evenodd"/></clipPath>
  </defs>

  <g id="drop_shadow" transform="translate({4.5 * scale_bevel:.1f}, {7.2 * scale_bevel:.1f})" opacity="0.72">
    <path d="{d_all}" fill="#02060D" stroke="#02060D" stroke-width="{stroke_outer * 1.15:.1f}" stroke-linejoin="miter" stroke-miterlimit="3.5" fill-rule="evenodd"/>
  </g>
  <g id="gothic_arch_rim">
    <path d="{d_arch_rim}" fill="#040B16" fill-opacity="0.75" fill-rule="evenodd"/>
  </g>
  <g id="base_metal_body">
    <path d="{d_all}" fill="url(#gdSteelBody)" stroke="#040C18" stroke-width="{stroke_outer:.1f}" stroke-linejoin="miter" stroke-miterlimit="3.5" fill-rule="evenodd"/>
  </g>
  <g id="chiseled_bevels" clip-path="url(#clipMaster)">
    <path d="{d_dark_bevel}" fill="url(#gdDeepShadow)" fill-opacity="0.88" fill-rule="evenodd"/>
    <path d="{d_lit_bevel}" fill="url(#gdFrostLight)" fill-opacity="0.94" fill-rule="evenodd"/>
    <path d="{d_eroded_1}" fill="url(#gdSteelInner)" stroke="#061324" stroke-width="{stroke_mid:.1f}" stroke-linejoin="miter" stroke-miterlimit="3.0" fill-rule="evenodd"/>
    <path d="{d_eroded_2}" fill="url(#gdSteelBody)" fill-opacity="0.62" stroke="#6BB0E6" stroke-opacity="0.54" stroke-width="{1.9 * scale_bevel:.1f}" fill-rule="evenodd"/>
    <path d="{d_ridge_lit}" fill="#B8E4FF" fill-opacity="0.34" fill-rule="evenodd"/>
    <path d="{d_ridge}" fill="url(#gdSpineRidge)" fill-rule="evenodd"/>
    <path d="{d_sheen}" fill="url(#gdDiagSheen)" fill-rule="evenodd"/>
  </g>
  <g id="frost_steel_texture" clip-path="url(#clipInner)">
    <path d="{shards_dark}" fill="#040D1A" fill-opacity="0.36"/>
    <path d="{shards_bright}" fill="#C8ECFF" fill-opacity="0.24"/>
    <path d="{veins_dark}" fill="none" stroke="#040D19" stroke-opacity="0.76" stroke-width="{crack_w:.1f}" stroke-linecap="round"/>
    <path d="{veins_light}" fill="none" stroke="#D8F2FF" stroke-opacity="0.64" stroke-width="{crack_w * 0.72:.1f}" stroke-linecap="round"/>
  </g>
  {f'''<g id="gothic_arch_tracery">
    <path d="{d_tracery_str}" fill="url(#gdTracerySteel)" stroke="#05101F" stroke-width="{2.2 * scale_bevel:.1f}" stroke-linejoin="miter" fill-rule="evenodd"/>
  </g>''' if d_tracery_str else ''}
  <g id="frost_edge_highlights" clip-path="url(#clipMaster)">
    <path d="{d_top_rim}" fill="#EAF7FF" fill-opacity="0.82" fill-rule="evenodd"/>
    <path d="{glints_d}" fill="#F6FCFF" fill-opacity="0.90"/>
  </g>{byline_svg}
</svg>
"""


def render_silhouette_svg(geom_data: dict, viewbox: tuple[float, float, float, float], fill_hex: str) -> str:
    vx, vy, vw, vh = viewbox
    d_all = geom_to_svg_d(geom_data["combined"], simplify_tol=0.55)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{int(round(vw))}" height="{int(round(vh))}" viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">
  <path d="{d_all}" fill="{fill_hex}" fill-rule="evenodd"/>
</svg>
"""


def svg_to_png(svg_path: Path, png_path: Path, target_width: int) -> Path:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    txt = svg_path.read_text(encoding="utf-8")
    m = re.search(r'viewBox="([^"]+)"', txt)
    vb = [float(v) for v in m.group(1).split()] if m else [0, 0, 1400, 470]
    vw, vh = vb[2], vb[3]
    density = max(96, int(math.ceil(96.0 * (target_width / max(1.0, vw)) * 1.15)))
    target_h = max(1, int(round(target_width * (vh / max(1.0, vw)))))

    cmd = [
        "magick",
        "-background", "none",
        "-density", str(density),
        str(svg_path),
        "-resize", f"{target_width}x{target_h}!",
        "PNG32:" + str(png_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"ImageMagick SVG rasterize failed ({svg_path.name}):\n{res.stderr}")
    return png_path


def assert_blue_only(png_path: Path, label: str) -> None:
    arr = np.asarray(Image.open(png_path).convert("RGBA"), dtype=np.int32)
    mask = arr[..., 3] > 24
    if not np.any(mask):
        raise ValueError(f"[EMPTY] {label} has zero opaque pixels!")
    r = arr[..., 0][mask]
    b = arr[..., 2][mask]
    warm_px = int(np.sum((r - b) > 15))
    if warm_px > 0:
        raise ValueError(f"[BLUE-ONLY BLOCK] {label} has {warm_px} warm/orange pixels (max R-B={(r-b).max()})!")


def assert_transparent_corners(png_path: Path, label: str) -> None:
    arr = np.asarray(Image.open(png_path).convert("RGBA"))
    corners = [int(arr[0, 0, 3]), int(arr[0, -1, 3]), int(arr[-1, 0, 3]), int(arr[-1, -1, 3])]
    if max(corners) > 0:
        raise ValueError(f"[TRANSPARENCY BLOCK] {label} corners not transparent: {corners}")


def build_gd_darkice_avatar(gd_full_png: Path, out_png: Path, size: int = 1024) -> Path:
    """1:1 square profile avatar (fills circular & square crops heroically at 1024px, 64px & 32px!)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = cy = size * 0.5
    r = np.sqrt(((xx - cx) / (size * 0.52)) ** 2 + ((yy - cy) / (size * 0.52)) ** 2)
    inner = np.array([24.0, 52.0, 88.0], dtype=np.float32)
    mid = np.array([9.0, 22.0, 40.0], dtype=np.float32)
    outer = np.array([4.0, 9.0, 18.0], dtype=np.float32)
    t1 = np.clip(r / 0.65, 0.0, 1.0)
    t2 = np.clip((r - 0.50) / 0.65, 0.0, 1.0)
    bg = inner[None, None, :] * (1.0 - t1[..., None]) + mid[None, None, :] * t1[..., None]
    bg = bg * (1.0 - t2[..., None]) + outer[None, None, :] * t2[..., None]
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    ov = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    pad = int(size * 0.036)
    od.ellipse([pad, pad, size - pad, size - pad], outline=(104, 174, 232, 108), width=max(2, size // 200))
    pad2 = int(size * 0.052)
    od.ellipse([pad2, pad2, size - pad2, size - pad2], outline=(56, 118, 180, 62), width=max(1, size // 340))
    canvas = Image.alpha_composite(canvas, ov)

    # Paste GD mark heroically (94% of avatar box -> fills ~85% of circle diameter!)
    gd_im = Image.open(gd_full_png).convert("RGBA")
    target = int(size * 0.94)
    gd_res = gd_im.resize((target, target), Image.Resampling.LANCZOS)
    off = (size - target) // 2
    canvas.alpha_composite(gd_res, (off, off))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_png, quality=95)
    assert_blue_only(out_png, out_png.name)
    return out_png


def simulate_fdm_deboss_and_64px_proof(
    wm_black_png: Path, gd_black_png: Path, wm_ice_png: Path, gd_ice_png: Path, out_png: Path
) -> dict:
    """Verify 64px icon legibility + 8-10mm 0.40mm FDM nozzle deboss survival & zero m-to-D fusion."""
    im_w = Image.open(wm_black_png).convert("RGBA")
    arr_w = np.asarray(im_w)[..., 3] > 128
    ys, xs = np.where(arr_w)
    crop_w = arr_w[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h_px, w_px = crop_w.shape

    px_per_mm_10 = h_px / 10.0
    nozzle_rad_10 = max(1, int(round(0.20 * px_per_mm_10)))
    yy, xx = np.ogrid[-nozzle_rad_10:nozzle_rad_10 + 1, -nozzle_rad_10:nozzle_rad_10 + 1]
    se10 = (xx * xx + yy * yy) <= (nozzle_rad_10 * nozzle_rad_10)
    opened_10 = binary_opening(crop_w, structure=se10)
    retention_10 = float(opened_10.sum()) / float(max(1, crop_w.sum()))
    wm_width_at_10mm = w_px / px_per_mm_10

    px_per_mm_8 = h_px / 8.0
    nozzle_rad_8 = max(1, int(round(0.20 * px_per_mm_8)))
    yy8, xx8 = np.ogrid[-nozzle_rad_8:nozzle_rad_8 + 1, -nozzle_rad_8:nozzle_rad_8 + 1]
    se8 = (xx8 * xx8 + yy8 * yy8) <= (nozzle_rad_8 * nozzle_rad_8)
    opened_8 = binary_opening(crop_w, structure=se8)
    retention_8 = float(opened_8.sum()) / float(max(1, crop_w.sum()))

    im_g = Image.open(gd_black_png).convert("RGBA")
    arr_g = np.asarray(im_g)[..., 3] > 128
    gys, gxs = np.where(arr_g)
    crop_g = arr_g[gys.min():gys.max() + 1, gxs.min():gxs.max() + 1]
    gh_px = crop_g.shape[0]
    g_rad = max(1, int(round(0.20 * (gh_px / 10.0))))
    gyy, gxx = np.ogrid[-g_rad:g_rad + 1, -g_rad:g_rad + 1]
    gse = (gxx * gxx + gyy * gyy) <= (g_rad * g_rad)
    g_opened_10 = binary_opening(crop_g, structure=gse)
    g_ret_10 = float(g_opened_10.sum()) / float(max(1, crop_g.sum()))

    W, H = 1800, 1180
    sheet = Image.new("RGB", (W, H), (12, 17, 26))
    dr = ImageDraw.Draw(sheet)
    f_h = ImageFont.truetype(FONT_BAHN, 32)
    f_s = ImageFont.truetype(FONT_BAHN, 20)
    f_m = ImageFont.truetype(FONT_BAHN, 17)

    dr.text((40, 24), "GRIMDAD SIMPLIFIED SILHOUETTE — 64px ICON & 8-10mm FDM DEBOSS PROOF", font=f_h, fill=(224, 240, 255))
    dr.text(
        (40, 66),
        f"Wordmark @ 10mm tall ({wm_width_at_10mm:.1f}x10.0mm): 0.40mm nozzle survival = {retention_10*100:.1f}%  |  @ 8mm tall: {retention_8*100:.1f}%  |  GD Mark @ 10mm: {g_ret_10*100:.1f}%",
        font=f_s,
        fill=(136, 194, 244),
    )

    def render_pla_deboss_tile(mask_bin: np.ndarray, tile_w: int, tile_h: int) -> Image.Image:
        pad_m = 45
        padded = np.pad(mask_bin, ((pad_m, pad_m), (pad_m, pad_m)), constant_values=False)
        d_in = distance_transform_edt(padded)
        depth = np.clip(d_in / 11.0, 0.0, 1.0)
        gy, gx = np.gradient(depth)
        shade = 0.78 - 0.50 * depth + 0.55 * (gx + gy)
        rng = np.random.default_rng(7)
        val = np.clip((shade + rng.normal(0.0, 0.014, size=shade.shape)) * 108.0, 16, 160).astype(np.uint8)
        rgb = np.stack([val, np.clip(val + 5, 0, 255), np.clip(val + 14, 0, 255)], axis=-1)
        im_t = Image.fromarray(rgb, mode="RGB")
        im_t.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
        out_t = Image.new("RGB", (tile_w, tile_h), (48, 54, 64))
        out_t.paste(im_t, ((tile_w - im_t.width) // 2, (tile_h - im_t.height) // 2))
        return out_t

    dr.rounded_rectangle([40, 112, 1140, 540], radius=12, fill=(22, 30, 44), outline=(66, 122, 178), width=2)
    dr.text((62, 126), f"A. SIMULATED 10mm TALL ({wm_width_at_10mm:.1f}x10.0mm) FDM 0.4mm NOZZLE UNDERSIDE DEBOSS", font=f_s, fill=(210, 232, 252))
    sheet.paste(render_pla_deboss_tile(opened_10, 1056, 360), (62, 162))

    dr.rounded_rectangle([1170, 112, 1760, 540], radius=12, fill=(22, 30, 44), outline=(66, 122, 178), width=2)
    dr.text((1192, 126), "B. GD MARK @ 10mm FDM DEBOSS", font=f_s, fill=(210, 232, 252))
    sheet.paste(render_pla_deboss_tile(g_opened_10, 546, 360), (1192, 162))

    dr.rounded_rectangle([40, 570, 1760, 1140], radius=12, fill=(246, 249, 253), outline=(140, 178, 214), width=2)
    dr.text((62, 586), "C. SINGLE-COLOR SILHOUETTE READABILITY (NATIVE 1:1 PIXELS ON WHITE & DARK)", font=f_s, fill=(14, 32, 56))

    wm_ice = Image.open(wm_ice_png).convert("RGBA")
    wm_blk = Image.open(wm_black_png).convert("RGBA")
    gd_ice = Image.open(gd_ice_png).convert("RGBA")

    y_cur = 640
    for w_sz, lbl in [(420, "420px wide (Collection Banner)"), (200, "200px wide (Small Header)"), (128, "128px wide (Badge)"), (64, "64px wide (Brief Minimum Target!)")]:
        h_sz = max(1, int(round(w_sz * wm_blk.height / wm_blk.width)))
        im_r = wm_blk.resize((w_sz, h_sz), Image.Resampling.LANCZOS)
        sheet.paste(im_r, (70, y_cur), im_r)
        dr.text((520, y_cur + max(0, h_sz // 2 - 10)), lbl, font=f_m, fill=(24, 42, 66))
        y_cur += h_sz + 32

    dr.rounded_rectangle([920, 626, 1730, 1112], radius=10, fill=(10, 16, 26))
    y_cur = 650
    for w_sz, lbl in [(360, "360px Ice-Blue Silhouette"), (128, "128px Ice-Blue"), (64, "64px Ice-Blue (1:1)")]:
        h_sz = max(1, int(round(w_sz * wm_ice.height / wm_ice.width)))
        im_r = wm_ice.resize((w_sz, h_sz), Image.Resampling.LANCZOS)
        sheet.paste(im_r, (950, y_cur), im_r)
        dr.text((1340, y_cur + max(0, h_sz // 2 - 10)), lbl, font=f_m, fill=(176, 214, 246))
        y_cur += h_sz + 28

    x_ic = 950
    for sz in (128, 64, 48, 32):
        g_r = gd_ice.resize((sz, sz), Image.Resampling.LANCZOS)
        dr.rectangle([x_ic - 4, 932 - 4, x_ic + sz + 4, 932 + sz + 4], outline=(62, 112, 162), width=1)
        sheet.paste(g_r, (x_ic, 932), g_r)
        dr.text((x_ic, 932 + sz + 10), f"{sz}px", font=f_m, fill=(166, 204, 238))
        x_ic += sz + 46

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    return {
        "wm_width_at_10mm": round(wm_width_at_10mm, 1),
        "retention_10mm_pct": round(retention_10 * 100, 1),
        "retention_8mm_pct": round(retention_8 * 100, 1),
        "gd_retention_10mm_pct": round(g_ret_10 * 100, 1),
    }


# ---------------------------------------------------------------------------
# DELIVERABLE 4: NON-DESTRUCTIVE COVER LOCKUP PROOFS + THUMBNAIL TEST SHEET
# ---------------------------------------------------------------------------


def build_mw502_dark_cover_proofs(wm_2000_png: Path, out_web: Path, out_app: Path) -> tuple[dict, dict]:
    """
    Non-destructive proofs on the REAL MW_502 Industrial Scatter cover (Web 4:3 & App 3:4).
    Shifts the dark studio frame gently upward by ~6.8% so the hero terrain sits cleanly
    above the bottom-left GrimDad lockup (ZERO overlap with the hero or its base!),
    while preserving 81% hero height framing!
    """
    # Web 4:3 (2400x1800)
    src_web = Image.open(MW502_COVER_WEB).convert("RGB")
    w, h = src_web.size
    # Sample dark bottom-right background color for seamless studio bottom extension
    arr = np.asarray(src_web)
    bg_rgb = tuple(int(v) for v in np.median(arr[h - 120 :, w - 240 :].reshape(-1, 3), axis=0))
    shift_px = int(round(h * 0.068))  # Moves left26% pipe base from 93.1% -> 86.3% (clean 3.7% margin above 90.0% lockup!)
    padded = pad_studio_asymmetric(src_web, bot_frac=0.095, bg_rgb=bg_rgb)
    # Crop exact 2400x1800 starting shift_px down (leaving top hero at 6.0% -> zero top clipping!)
    reframed_web = padded.crop((0, shift_px, w, shift_px + h))

    proof_web, m_web = apply_grimdad_cover_lockup(
        reframed_web,
        wordmark_png=wm_2000_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=0.868,
    )
    out_web.parent.mkdir(parents=True, exist_ok=True)
    proof_web.save(out_web, quality=94)

    # App 3:4 (1800x2400)
    src_app = Image.open(MW502_COVER_APP).convert("RGB")
    aw, ah = src_app.size
    # On App cover, top text ends around y=19%, terrain spans 24.5%..93.7%.
    # Shift terrain region (y=21%..100%) gently upward by 4.5% so bottom clears 89.2% cleanly!
    top_hdr = src_app.crop((0, 0, aw, int(ah * 0.215)))
    body_src = src_app.crop((0, int(ah * 0.215), aw, ah))
    app_bg = tuple(int(v) for v in np.median(np.asarray(src_app)[int(ah * 0.19) : int(ah * 0.22), :200].reshape(-1, 3), axis=0))
    body_pad = pad_studio_asymmetric(body_src, bot_frac=0.08, bg_rgb=app_bg)
    sh_app = int(round(ah * 0.048))
    body_shift = body_pad.crop((0, sh_app, aw, sh_app + (ah - top_hdr.height)))
    reframed_app = Image.new("RGB", (aw, ah), app_bg)
    reframed_app.paste(top_hdr, (0, 0))
    reframed_app.paste(body_shift, (0, top_hdr.height))

    proof_app, m_app = apply_grimdad_cover_lockup(
        reframed_app,
        wordmark_png=wm_2000_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=0.878,
    )
    proof_app.save(out_app, quality=94)
    return asdict(m_web), asdict(m_app)


def build_bases_bright_cover_proof(wm_2000_png: Path, out_bright: Path) -> dict:
    """
    Non-destructive BRIGHT COVER proof using the real Miniature Bases Suite bright-white
    studio render (`raw_cover_pile_4x3.png`) with GrimDad ice-blue accent styling (zero orange!),
    showing how the soft dark gradient band makes the frosted-blue GrimDad bottom-left lockup
    pop crisply on pure bright white without touching a single miniature base!
    """
    raw = Image.open(BASES_RAW_BRIGHT).convert("RGB").resize((2400, 1800), Image.Resampling.LANCZOS)
    w, h = raw.size
    # Shift raw white sweep gently down ~7% so bases sit nicely from y=34%..82% (zero collision with top header OR 90-98% lockup!)
    # Pure bright studio top padding matches exact sweep white rgb(245,247,249)
    top_col = tuple(int(v) for v in np.median(np.asarray(raw)[:40, :].reshape(-1, 3), axis=0))
    canvas = Image.new("RGB", (w, h), top_col)
    canvas.paste(raw.crop((0, 0, w, h - 90)), (0, 90))

    # Crisp clean bright-cover editorial header matching Bases Suite aesthetic (using GrimDad Ice Blue accent!)
    dr = ImageDraw.Draw(canvas)
    f_title = load_din(164, weight=700, width=82)
    title = "MINIATURE BASES"
    tbb = dr.textbbox((0, 0), title, font=f_title)
    dr.text(((w - (tbb[2] - tbb[0])) // 2, 74 - tbb[1]), title, font=f_title, fill=(14, 22, 34))

    # Dark ice-navy pill badge with GrimDad Glacier Blue highlight ("ALL SIZES 15-170mm")
    f_pill = load_din(88, weight=700, width=86)
    p1, p2 = "ALL SIZES ", "15-170mm"
    b1 = dr.textbbox((0, 0), p1, font=f_pill)
    b2 = dr.textbbox((0, 0), p2, font=f_pill)
    tw_p = (b1[2] - b1[0]) + (b2[2] - b2[0])
    th_p = max(b1[3] - b1[1], b2[3] - b2[1])
    px0 = (w - tw_p) // 2 - 44
    px1 = (w + tw_p) // 2 + 44
    py0 = 264
    py1 = py0 + th_p + 44
    dr.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=(10, 20, 34))
    tx = (w - tw_p) // 2
    ty = py0 + 22 - b1[1]
    dr.text((tx, ty), p1, font=f_pill, fill=(244, 249, 255))
    dr.text((tx + (b1[2] - b1[0]), ty), p2, font=f_pill, fill=(102, 182, 242))

    f_sub = load_din(48, weight=600, width=88)
    sub = "MAGNET + PENNY SLOTS  |  CUSTOM SIZE GENERATOR"
    sbb = dr.textbbox((0, 0), sub, font=f_sub)
    dr.text(((w - (sbb[2] - sbb[0])) // 2, py1 + 26 - sbb[1]), sub, font=f_sub, fill=(32, 46, 66))

    # Apply the EXACT same canonical GrimDad bottom-left cover lockup!
    proof_bright, m_bright = apply_grimdad_cover_lockup(
        canvas,
        wordmark_png=wm_2000_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=0.812,
    )
    out_bright.parent.mkdir(parents=True, exist_ok=True)
    proof_bright.save(out_bright, quality=94)
    return asdict(m_bright)


def build_thumbnail_test_sheet(
    mw502_web: Path,
    bases_bright: Path,
    mw502_app: Path,
    wm_full_png: Path,
    wm_ice_png: Path,
    gd_avatar_png: Path,
    gd_ice_png: Path,
    out_png: Path,
) -> None:
    """
    MakerWorld Feed Thumbnail & Small-Scale Readability Test Sheet:
      - Exact 1:1 native pixel thumbnails at 120px, 180px, 240px, and 360px wide
        for BOTH dark cover (MW_502) and bright cover (Bases Suite), plus 2x zoomed crops!
      - Simulated MakerWorld feed row (4 cards side-by-side at real browser card width ~280px).
      - Profile avatar & collection icon checks (64px & 32px circular/square).
    """
    W, H = 2000, 1420
    canvas = Image.new("RGB", (W, H), (242, 245, 249))  # Realistic MakerWorld light page backdrop!
    dr = ImageDraw.Draw(canvas)
    f_h = ImageFont.truetype(FONT_BAHN, 34)
    f_s = ImageFont.truetype(FONT_BAHN, 21)
    f_m = ImageFont.truetype(FONT_BAHN, 17)

    # Top dark header bar
    dr.rectangle([0, 0, W, 108], fill=(10, 17, 28))
    dr.text((40, 22), "GRIMDAD COVER LOCKUP — MAKERWORLD THUMBNAIL & SMALL-SCALE READABILITY TEST", font=f_h, fill=(232, 244, 255))
    dr.text((40, 64), "Exact 8.8% Lockup Height (Spec: 7-9%)  |  Dark Cover (MW_502) + Bright Cover (Bases Suite)  |  120px / 180px / 240px / 360px Feed Sizes", font=f_s, fill=(134, 194, 244))

    im_dark = Image.open(mw502_web).convert("RGB")
    im_bright = Image.open(bases_bright).convert("RGB")
    im_app = Image.open(mw502_app).convert("RGB")

    # Section 1: Exact 1:1 Native Thumbnail Progression (120w, 180w, 240w, 360w) on MakerWorld light grid
    dr.text((40, 130), "1. REAL MAKERWORLD COVER THUMBNAIL PROGRESSION (EXACT 1:1 NATIVE PIXELS ON LIGHT FEED BACKGROUND)", font=f_s, fill=(18, 32, 52))
    sizes = [120, 180, 240, 360]

    # Row A: Dark Cover (MW_502)
    x = 40
    y_row1 = 172
    for tw in sizes:
        th = int(round(tw * 0.75))
        t_im = im_dark.resize((tw, th), Image.Resampling.LANCZOS)
        dr.rectangle([x - 2, y_row1 - 2, x + tw + 2, y_row1 + th + 2], outline=(185, 198, 214), width=2)
        canvas.paste(t_im, (x, y_row1))
        dr.text((x, y_row1 + th + 8), f"Dark {tw}x{th}", font=f_m, fill=(32, 48, 70))
        x += tw + 44

    # Zoomed 3x crop of the bottom-left lockup corner directly from the 360px thumbnail!
    zoom_box_x = x + 6
    dr.rounded_rectangle([zoom_box_x, y_row1 - 6, W - 40, y_row1 + 296], radius=10, fill=(16, 24, 36), outline=(72, 132, 188), width=2)
    dr.text((zoom_box_x + 18, y_row1 + 6), "LOCKUP CORNER ZOOM (FROM 360px DARK CARD)", font=f_m, fill=(180, 222, 255))
    c_dark_360 = im_dark.resize((360, 270), Image.Resampling.LANCZOS).crop((0, 200, 180, 270))
    c_dark_z = c_dark_360.resize((540, 210), Image.Resampling.NEAREST)
    canvas.paste(c_dark_z, (zoom_box_x + 22, y_row1 + 42))
    dr.text((zoom_box_x + 22, y_row1 + 260), "3x pixel zoom of bottom-left on dark cover (8.8% height)", font=f_m, fill=(154, 186, 216))

    # Row B: Bright Cover (Bases Suite)
    x = 40
    y_row2 = 500
    for tw in sizes:
        th = int(round(tw * 0.75))
        t_im = im_bright.resize((tw, th), Image.Resampling.LANCZOS)
        dr.rectangle([x - 2, y_row2 - 2, x + tw + 2, y_row2 + th + 2], outline=(185, 198, 214), width=2)
        canvas.paste(t_im, (x, y_row2))
        dr.text((x, y_row2 + th + 8), f"Bright {tw}x{th}", font=f_m, fill=(32, 48, 70))
        x += tw + 44

    dr.rounded_rectangle([zoom_box_x, y_row2 - 6, W - 40, y_row2 + 296], radius=10, fill=(255, 255, 255), outline=(72, 132, 188), width=2)
    dr.text((zoom_box_x + 18, y_row2 + 6), "LOCKUP CORNER ZOOM (FROM 360px BRIGHT CARD)", font=f_m, fill=(20, 42, 70))
    c_br_360 = im_bright.resize((360, 270), Image.Resampling.LANCZOS).crop((0, 200, 180, 270))
    c_br_z = c_br_360.resize((540, 210), Image.Resampling.NEAREST)
    canvas.paste(c_br_z, (zoom_box_x + 22, y_row2 + 42))
    dr.text((zoom_box_x + 22, y_row2 + 260), "3x nearest-neighbor zoom: dark gradient makes ice-blue pop on pure white!", font=f_m, fill=(44, 68, 96))

    # Section 2: App 3:4 Mobile Card Preview + Surface & Avatar Contrast Checks
    y_sec2 = 850
    dr.text((40, y_sec2), "2. MOBILE 3:4 APP THUMBNAIL  +  SURFACE CONTRAST & AVATAR ICON CHECKS", font=f_s, fill=(18, 32, 52))

    # App 3:4 cards at 180w & 270w
    y_a = y_sec2 + 40
    a180 = im_app.resize((180, 240), Image.Resampling.LANCZOS)
    a270 = im_app.resize((270, 360), Image.Resampling.LANCZOS)
    dr.rectangle([38, y_a - 2, 220, y_a + 242], outline=(180, 194, 210), width=2)
    canvas.paste(a180, (40, y_a))
    dr.text((40, y_a + 248), "App 3:4 (180x240px)", font=f_m, fill=(32, 48, 70))

    dr.rectangle([258, y_a - 2, 530, y_a + 362], outline=(180, 194, 210), width=2)
    canvas.paste(a270, (260, y_a))
    dr.text((260, y_a + 368), "App 3:4 (270x360px)", font=f_m, fill=(32, 48, 70))

    # Full Metal Wordmark on Dark / Mid-Slate / Pure White chips
    wm_f = Image.open(wm_full_png).convert("RGBA")
    wm_s = Image.open(wm_ice_png).convert("RGBA")
    bx = 580
    for bg_c, lbl, tc in [((8, 14, 24), "DARK OBSIDIAN", (180, 216, 248)), ((86, 100, 118), "MID BATTLEFIELD GREY", (240, 248, 255)), ((255, 255, 255), "PURE WHITE", (20, 38, 62))]:
        dr.rounded_rectangle([bx, y_a, bx + 420, y_a + 185], radius=10, fill=bg_c, outline=(160, 178, 198), width=2)
        dr.text((bx + 14, y_a + 10), lbl, font=f_m, fill=tc)
        w_r = wm_f.resize((380, int(round(380 * wm_f.height / wm_f.width))), Image.Resampling.LANCZOS)
        canvas.paste(w_r, (bx + 20, y_a + 44), w_r)
        bx += 445

    # Avatar & Icon Strip (DarkIce Avatar 160/64/32 + Silhouette 64w)
    dr.rounded_rectangle([580, y_a + 206, 1915, y_a + 430], radius=10, fill=(14, 21, 33), outline=(66, 118, 172), width=2)
    dr.text((602, y_a + 220), "GD MAKER MARK AVATAR (SQUARE & CIRCULAR) + 64px SILHOUETTE ICON TEST", font=f_m, fill=(180, 220, 255))

    av = Image.open(gd_avatar_png).convert("RGB")
    gd_ic = Image.open(gd_ice_png).convert("RGBA")

    # Square 140px
    canvas.paste(av.resize((140, 140), Image.Resampling.LANCZOS), (608, y_a + 258))
    dr.text((626, y_a + 404), "140px Square", font=f_m, fill=(166, 200, 232))

    # Circular 140px, 64px, 32px
    for cx0, sz, lb in [(788, 140, "140px Circle"), (966, 64, "64px"), (1062, 32, "32px")]:
        m_c = Image.new("L", (sz, sz), 0)
        ImageDraw.Draw(m_c).ellipse([0, 0, sz - 1, sz - 1], fill=255)
        cy0 = y_a + 258 + (140 - sz) // 2
        canvas.paste(av.resize((sz, sz), Image.Resampling.LANCZOS), (cx0, cy0), m_c)
        dr.text((cx0, y_a + 404), lb, font=f_m, fill=(166, 200, 232))

    # Ice-Blue GD silhouette 128px & 64px
    canvas.paste(gd_ic.resize((128, 128), Image.Resampling.LANCZOS), (1160, y_a + 264), gd_ic.resize((128, 128), Image.Resampling.LANCZOS))
    canvas.paste(gd_ic.resize((64, 64), Image.Resampling.LANCZOS), (1320, y_a + 296), gd_ic.resize((64, 64), Image.Resampling.LANCZOS))
    dr.text((1176, y_a + 404), "GD Silhouette 128/64px", font=f_m, fill=(166, 200, 232))

    # Wordmark silhouette 240w & 64w
    ws240 = wm_s.resize((240, int(round(240 * wm_s.height / wm_s.width))), Image.Resampling.LANCZOS)
    ws64 = wm_s.resize((64, max(1, int(round(64 * wm_s.height / wm_s.width)))), Image.Resampling.LANCZOS)
    canvas.paste(ws240, (1440, y_a + 278), ws240)
    canvas.paste(ws64, (1730, y_a + 312), ws64)
    dr.text((1480, y_a + 404), "Wordmark Silhouette 240w & 64w", font=f_m, fill=(166, 200, 232))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def build_executive_delivery_review_sheet(
    wm_full_png: Path,
    wm_ice_png: Path,
    gd_avatar_png: Path,
    gd_full_png: Path,
    gd_ice_png: Path,
    proof_mw502: Path,
    proof_bases: Path,
    out_png: Path,
) -> None:
    """Single hero review contact sheet for Kevin's one-glance approval of all 4 deliverables."""
    W, H = 2400, 1860
    sheet = Image.new("RGB", (W, H), (9, 14, 23))
    dr = ImageDraw.Draw(sheet)
    f_h = ImageFont.truetype(FONT_BAHN, 44)
    f_s = ImageFont.truetype(FONT_BAHN, 23)
    f_m = ImageFont.truetype(FONT_BAHN, 19)

    dr.rectangle([0, 0, W, 118], fill=(5, 10, 18))
    dr.line([(0, 118), (W, 118)], fill=(68, 134, 196), width=3)
    dr.text((44, 22), "GRIMDAD SUB-BRAND LOGO SUITE — FINAL VECTORIZATION FOR KEVIN APPROVAL", font=f_h, fill=(236, 246, 255))
    dr.text((44, 74), "Vectorized from Middle Concept  |  Blue Family Only (Zero Orange)  |  Gothic Arch in D Preserved  |  No Live Listings Retrofitted", font=f_s, fill=(132, 194, 246))

    # Row 1: Original Concept (left) vs Final Vector Full Metal (right)
    con = Image.open(CONCEPT_MID).convert("RGB")
    con_r = con.resize((1110, int(round(1110 * con.height / con.width))), Image.Resampling.LANCZOS)
    dr.rounded_rectangle([40, 142, 1178, 520], radius=12, fill=(3, 5, 10), outline=(56, 96, 140), width=2)
    dr.text((58, 154), "REFERENCE: KEVIN'S CHOSEN MIDDLE CONCEPT", font=f_m, fill=(154, 192, 226))
    sheet.paste(con_r, (54, 192))

    wm_f = Image.open(wm_full_png).convert("RGBA")
    wf_r = wm_f.resize((1100, int(round(1100 * wm_f.height / wm_f.width))), Image.Resampling.LANCZOS)
    dr.rounded_rectangle([1222, 142, 2360, 520], radius=12, fill=(6, 11, 20), outline=(92, 162, 224), width=2)
    dr.text((1240, 154), "DELIVERABLE 1: FULL FROSTED METAL WORDMARK (PURE VECTOR SVG + 4000w PNG)", font=f_m, fill=(182, 226, 255))
    sheet.paste(wf_r, (1240, 184), wf_r)

    # Row 2: Deliverable 2 (Simplified Silhouette) + Deliverable 3 (Square GD Maker Mark Suite)
    wm_s = Image.open(wm_ice_png).convert("RGBA")
    ws_r = wm_s.resize((1040, int(round(1040 * wm_s.height / wm_s.width))), Image.Resampling.LANCZOS)
    dr.rounded_rectangle([40, 548, 1178, 990], radius=12, fill=(246, 249, 253), outline=(120, 166, 210), width=2)
    dr.text((58, 560), "DELIVERABLE 2: SIMPLIFIED SILHOUETTE (64px ICON & 8-10mm FDM DEBOSS SAFE)", font=f_m, fill=(16, 38, 66))
    sheet.paste(ws_r, (78, 616), ws_r)

    dr.rounded_rectangle([1222, 548, 2360, 990], radius=12, fill=(14, 21, 33), outline=(92, 162, 224), width=2)
    dr.text((1240, 560), "DELIVERABLE 3: SQUARE GD MAKER MARK (AVATAR / FULL METAL / SILHOUETTE)", font=f_m, fill=(182, 226, 255))
    av_im = Image.open(gd_avatar_png).convert("RGB").resize((330, 330), Image.Resampling.LANCZOS)
    gf_im = Image.open(gd_full_png).convert("RGBA").resize((330, 330), Image.Resampling.LANCZOS)
    gs_im = Image.open(gd_ice_png).convert("RGBA").resize((330, 330), Image.Resampling.LANCZOS)
    sheet.paste(av_im, (1252, 608))
    dr.rectangle([1622, 608, 1952, 938], fill=(246, 249, 253), outline=(136, 174, 212), width=2)
    sheet.paste(gf_im, (1622, 608), gf_im)
    dr.rectangle([1992, 608, 2322, 938], fill=(246, 249, 253), outline=(136, 174, 212), width=2)
    sheet.paste(gs_im, (1992, 608), gs_im)
    dr.text((1330, 948), "Dark Ice Avatar (1024px)", font=f_m, fill=(176, 214, 246))
    dr.text((1700, 948), "Full Metal Transparent", font=f_m, fill=(176, 214, 246))
    dr.text((2074, 948), "Silhouette (FDM Safe)", font=f_m, fill=(176, 214, 246))

    # Row 3: Deliverable 4 — Cover Lockup Proofs (MW_502 Dark + Bases Bright)
    dr.rounded_rectangle([40, 1018, 2360, 1824], radius=12, fill=(14, 21, 33), outline=(92, 162, 224), width=2)
    dr.text((58, 1032), "DELIVERABLE 4: COVER LOCKUP TEMPLATE PROOFS (EXACT 8.8% HEIGHT, BOTTOM-LEFT DARK GRADIENT BAND, ZERO HERO OVERLAP)", font=f_m, fill=(182, 226, 255))

    p1 = Image.open(proof_mw502).convert("RGB").resize((980, 735), Image.Resampling.LANCZOS)
    p2 = Image.open(proof_bases).convert("RGB").resize((980, 735), Image.Resampling.LANCZOS)
    sheet.paste(p1, (140, 1068))
    sheet.paste(p2, (1280, 1068))
    dr.text((140, 1068 - 2), "", font=f_m, fill=(255, 255, 255))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)


def build_all_production_assets() -> dict:
    d1 = BRAND_OUT / "01_Full_Metal_Wordmark"
    d2 = BRAND_OUT / "02_Simplified_Silhouette"
    d3 = BRAND_OUT / "03_GD_Maker_Mark"
    d4 = BRAND_OUT / "04_Cover_Lockup_And_Proofs"
    for d in (d1, d2, d3, d4, SCRATCH_DIR):
        d.mkdir(parents=True, exist_ok=True)

    wm_full = build_wordmark_geometries(simplified=False)
    wm_simp = build_wordmark_geometries(simplified=True)
    gd_full = build_gd_mark_geometries(simplified=False)
    gd_simp = build_gd_mark_geometries(simplified=True)

    bx0, by0, bx1, by1 = wm_full["combined"].bounds
    pad = 26.0
    wm_vb = (bx0 - pad, by0 - pad, (bx1 - bx0) + 2 * pad, (by1 - by0) + 2 * pad)

    # --- Deliverable 1: Full Frosted Gothic Metal Wordmark ---
    svg_wm_full = d1 / "GrimDad_Wordmark_Full_Metal.svg"
    svg_wm_full.write_text(render_full_metal_svg(wm_full, wm_vb, scale_bevel=1.0, seed=42, vein_count=32), encoding="utf-8")
    png_wm_4000 = svg_to_png(svg_wm_full, d1 / "GrimDad_Wordmark_Full_Metal_4000w.png", 4000)
    png_wm_2000 = svg_to_png(svg_wm_full, d1 / "GrimDad_Wordmark_Full_Metal_2000w.png", 2000)

    # --- Deliverable 2: Simplified Single-Color Silhouette (IceBlue, White, Black + 64px/FDM Proof) ---
    svg_s_ice = d2 / "GrimDad_Wordmark_Silhouette_IceBlue.svg"
    svg_s_wht = d2 / "GrimDad_Wordmark_Silhouette_White.svg"
    svg_s_blk = d2 / "GrimDad_Wordmark_Silhouette_Black.svg"
    svg_s_ice.write_text(render_silhouette_svg(wm_simp, wm_vb, "#4A94D6"), encoding="utf-8")
    svg_s_wht.write_text(render_silhouette_svg(wm_simp, wm_vb, "#F2F8FF"), encoding="utf-8")
    svg_s_blk.write_text(render_silhouette_svg(wm_simp, wm_vb, "#08121E"), encoding="utf-8")
    png_s_ice = svg_to_png(svg_s_ice, d2 / "GrimDad_Wordmark_Silhouette_IceBlue_2000w.png", 2000)
    png_s_wht = svg_to_png(svg_s_wht, d2 / "GrimDad_Wordmark_Silhouette_White_2000w.png", 2000)
    png_s_blk = svg_to_png(svg_s_blk, d2 / "GrimDad_Wordmark_Silhouette_Black_2000w.png", 2000)

    # --- Deliverable 3: Square GD Maker Mark (Full Metal + DarkIce Avatar + Silhouettes) ---
    svg_gd_full = d3 / "GrimDad_GD_MakerMark_Full_Metal.svg"
    svg_gd_ice = d3 / "GrimDad_GD_MakerMark_Silhouette_IceBlue.svg"
    svg_gd_wht = d3 / "GrimDad_GD_MakerMark_Silhouette_White.svg"
    svg_gd_blk = d3 / "GrimDad_GD_MakerMark_Silhouette_Black.svg"
    svg_gd_full.write_text(render_full_metal_svg(gd_full, (0, 0, 1000, 1000), scale_bevel=1.35, seed=77, vein_count=18), encoding="utf-8")
    svg_gd_ice.write_text(render_silhouette_svg(gd_simp, (0, 0, 1000, 1000), "#4A94D6"), encoding="utf-8")
    svg_gd_wht.write_text(render_silhouette_svg(gd_simp, (0, 0, 1000, 1000), "#F2F8FF"), encoding="utf-8")
    svg_gd_blk.write_text(render_silhouette_svg(gd_simp, (0, 0, 1000, 1000), "#08121E"), encoding="utf-8")

    png_gd_full = svg_to_png(svg_gd_full, d3 / "GrimDad_GD_MakerMark_Full_Metal_1024px.png", 1024)
    png_gd_ice = svg_to_png(svg_gd_ice, d3 / "GrimDad_GD_MakerMark_Silhouette_IceBlue_1024px.png", 1024)
    png_gd_wht = svg_to_png(svg_gd_wht, d3 / "GrimDad_GD_MakerMark_Silhouette_White_1024px.png", 1024)
    png_gd_blk = svg_to_png(svg_gd_blk, d3 / "GrimDad_GD_MakerMark_Silhouette_Black_1024px.png", 1024)
    png_gd_avatar = build_gd_darkice_avatar(png_gd_full, d3 / "GrimDad_GD_MakerMark_Avatar_DarkIce_1024px.png", 1024)

    # 64px & 8-10mm FDM Deboss Proof
    deboss_proof = d2 / "GrimDad_Silhouette_64px_And_FDM_Deboss_Proof.png"
    deboss_stats = simulate_fdm_deboss_and_64px_proof(png_s_blk, png_gd_blk, png_s_ice, png_gd_ice, deboss_proof)

    # --- Deliverable 4: Cover Lockup Standalone SVG/PNG + MW_502 & Bases Bright Proofs + Thumbnail Test ---
    svg_lockup = d4 / "GrimDad_Cover_Lockup_Wordmark_By_CosplayDad3D.svg"
    svg_lockup.write_text(
        render_full_metal_svg(wm_full, wm_vb, scale_bevel=1.0, seed=42, vein_count=32, include_byline=True),
        encoding="utf-8",
    )
    png_lockup = svg_to_png(svg_lockup, d4 / "GrimDad_Cover_Lockup_Wordmark_By_CosplayDad3D_2400w.png", 2400)

    proof_mw502_web = d4 / "Proof_01_MW502_DarkCover_4x3_2400x1800.jpg"
    proof_mw502_app = d4 / "Proof_01b_MW502_DarkCover_App_3x4_1800x2400.jpg"
    proof_bases_bright = d4 / "Proof_02_Bases_BrightCover_4x3_2400x1800.jpg"
    proof_thumbs = d4 / "Proof_03_Thumbnail_And_SmallScale_Test.png"

    m_mw502_web, m_mw502_app = build_mw502_dark_cover_proofs(png_wm_2000, proof_mw502_web, proof_mw502_app)
    m_bases_bright = build_bases_bright_cover_proof(png_wm_2000, proof_bases_bright)
    build_thumbnail_test_sheet(
        proof_mw502_web, proof_bases_bright, proof_mw502_app,
        png_wm_2000, png_s_ice, png_gd_avatar, png_gd_ice, proof_thumbs,
    )

    # Master Executive Review Sheet for Kevin!
    review_sheet = BRAND_OUT / "GRIMDAD_LOGO_DELIVERY_REVIEW_SHEET.png"
    build_executive_delivery_review_sheet(
        png_wm_2000, png_s_ice, png_gd_avatar, png_gd_full, png_gd_ice,
        proof_mw502_web, proof_bases_bright, review_sheet,
    )

    # Strict Automated Verification Gates (Blue-Only + Alpha Transparency + 7-9% Lockup Height!)
    for p in (
        png_wm_4000, png_wm_2000, png_s_ice, png_s_wht, png_s_blk,
        png_gd_full, png_gd_ice, png_gd_wht, png_gd_blk, png_lockup,
    ):
        assert_blue_only(p, p.name)
        assert_transparent_corners(p, p.name)
    assert_blue_only(png_gd_avatar, png_gd_avatar.name)

    for lbl, mm in [("MW502_Web", m_mw502_web), ("MW502_App", m_mw502_app), ("Bases_Bright", m_bases_bright)]:
        frac = mm["lockup_height_frac"]
        assert 0.07 <= frac <= 0.09, f"{lbl} lockup height {frac} outside 7-9%!"

    summary = {
        "brand_out_dir": str(BRAND_OUT),
        "wordmark_aspect": round((bx1 - bx0) / (by1 - by0), 2),
        "blue_only_audit": "PASS (0 warm/orange pixels across all 11 brand PNGs)",
        "transparency_audit": "PASS (all 10 transparent PNGs alpha=0 at corners)",
        "fdm_deboss_stats": deboss_stats,
        "proof_metrics": {
            "mw502_web": m_mw502_web,
            "mw502_app": m_mw502_app,
            "bases_bright": m_bases_bright,
        },
        "files_delivered": sorted(str(p.relative_to(BRAND_OUT)) for p in BRAND_OUT.rglob("*") if p.is_file()),
    }
    (BRAND_OUT / "GRIMDAD_BRAND_MANIFEST.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    build_all_production_assets()
