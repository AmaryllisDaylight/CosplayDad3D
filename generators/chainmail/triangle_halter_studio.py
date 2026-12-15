#!/usr/bin/env python3
"""
triangle_halter_studio.py — Large Sculpted Triangle Gothic Rave Halter CAD Engine (@cosplaydad3d)
=================================================================================================
Scales up our universal Hub [H] — Vertical Bridge Ring [V] — Hub [H] print-in-place architecture
into REAL wearable ~170 x 175 mm anatomical triangle halter cups + articulated Gothic choker collar!

Key Mechanical Upgrades:
  1. Large Sculpted Curved-Base Triangle Silhouette (~170 mm W x 175 mm H):
       6-row anatomical triangular lattice (21 hubs + 46 vertical bridges = 67 moving pieces/cup),
       or Openwork Kagome-Star Triangle (18 hubs + 30 bridges + mini-skulls!).
  2. Dual-Bar "Clamp-In" Ribbon Lock Buckles (Z = 0.00..2.80 mm):
       Replaces bulky tied knots with sleek, flat-profile double-slot satin ribbon friction clamps
       at the top neck apex and outer back-strap corner!
  3. Micro Jewelry-Chain Eyelets (Ø 3.2 mm on Z = 0):
       Built into collarbone edges, bottom hem, and choker underside so black/crimson curb chains,
       off-the-shoulder drapes, or satin lacing cords attach cleanly with zero tools!
  4. Optional Print-in-Place Articulated Bottom Hem Fringe (Design 2 — Cathedral Siren):
       5 dangling sculpted gothic teardrop pendulums linked via vertical bridge rings right along
       the underbust edge on Z = 0 (100% print-in-place, zero assembly!).
  5. Piece #4 — 3D-Printed Articulated 7-Link Gothic Collar-Choker (Z = 0):
       Curved articulated neck band with ribbon clamps on both ends + 5 bottom chain-drape eyelets
       + sculpted crimson center ruby drop!
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as m3d
import numpy as np

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from graph_maille_studio import (  # noqa: E402
    GraphEdge,
    GraphNode,
    MailleGraph,
    MailleSpec,
    _extrude_2d_polygon,
    _loft_closed_tube,
    _tapered_prism,
    build_clasp_anchor_loop,
    build_horizontal_petal,
    build_hub_pillar,
    build_topper_astral_medallion,
    build_topper_crown_gem,
    build_topper_gothic_skull,
    build_vertical_bridge_ring,
    compile_graph_maille,
    export_manifold_stl,
)


# =============================================================================
# 1. Dual-Bar "Clamp-In" Satin Ribbon Buckle & Jewelry Chain Eyelets (Z = 0)
# =============================================================================

def build_ribbon_clamp_lug(core_r: float) -> m3d.Manifold:
    """
    Sleek Dual-Bar Friction Ribbon Clamp growing along +X on Z = 0.00 .. 2.80 mm!
    Thread a 15 mm (5/8") satin ribbon UP through Slot 1, over the center gripper bar, and
    DOWN through Slot 2 — locks completely flat, adjustable, skin-smooth, with ZERO bulky knots!
    """
    # Outer rounded frame spanning u = core_r + 1.0 .. core_r + 12.2, v = -9.6 .. +9.6
    u0 = core_r * 0.65
    u1 = core_r + 1.60
    u2 = core_r + 12.00
    v_out = 9.80
    c = 2.60

    outer_poly = [
        (u0, -core_r * 0.72),
        (u1, -v_out + c),
        (u1 + c, -v_out),
        (u2 - c, -v_out),
        (u2, -v_out + c),
        (u2,  v_out - c),
        (u2 - c,  v_out),
        (u1 + c,  v_out),
        (u1,  v_out - c),
        (u0,  core_r * 0.72),
    ]
    body = _extrude_2d_polygon(outer_poly, 0.0, 2.80)

    # Two parallel rounded 14.6 mm wide x 2.3 mm friction-clamp slots separated by a 2.1 mm grip bar!
    def _slot_rect(u_lo, u_hi, half_v):
        cr = 0.85
        return _extrude_2d_polygon([
            (u_lo + cr, -half_v), (u_hi - cr, -half_v), (u_hi, -half_v + cr), (u_hi, half_v - cr),
            (u_hi - cr,  half_v), (u_lo + cr,  half_v), (u_lo,  half_v - cr), (u_lo, -half_v + cr),
        ], -1.0, 4.2)

    slot1 = _slot_rect(core_r + 3.10, core_r + 5.45, 7.35)
    slot2 = _slot_rect(core_r + 7.55, core_r + 9.90, 7.35)
    return body - slot1 - slot2


def build_chain_eyelet_lug(core_r: float) -> m3d.Manifold:
    """
    Discreet Ø 3.2 mm Jewelry Chain / Lacing Cord Eyelet growing along +X on Z = 0.00 .. 2.40 mm.
    Accepts standard jump rings, black/crimson curb chains, off-shoulder drapes, or satin cords!
    """
    def _circ(cx, r, n=18):
        return [(cx + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]

    ring_out = _extrude_2d_polygon(_circ(core_r + 3.2, 3.6, 20), 0.0, 2.45)
    neck = _extrude_2d_polygon([
        (0.0, -2.1), (core_r + 2.7, -2.9), (core_r + 2.7, 2.9), (0.0, 2.1),
    ], 0.0, 2.25)
    hole = _extrude_2d_polygon(_circ(core_r + 3.4, 1.65, 16), -1.0, 4.0)
    return (ring_out + neck) - hole


def build_fringe_teardrop_pillar(core_r: float, spec: MailleSpec, angle_deg: float = -90.0) -> Tuple[m3d.Manifold, m3d.Manifold]:
    """
    Dangling Print-in-Place Gothic Teardrop Fringe Pendulum (for Design 2's optional bottom hem!).
    Returns (chassis_below_swap, crimson_jewel_above_swap).
    Hangs directly off an underbust Vertical Bridge Ring on Z = 0 -> swings freely when dancing!
    """
    z_sw = spec.swap_z

    def _drop_ring(u_min, u_max, max_v, zv):
        pts = [
            (u_min, 0.0),
            (u_min * 0.4 + u_max * 0.2,  max_v * 0.85),
            (u_max * 0.45,               max_v),
            (u_max * 0.82,               max_v * 0.55),
            (u_max,                      0.0),
            (u_max * 0.82,              -max_v * 0.55),
            (u_max * 0.45,              -max_v),
            (u_min * 0.4 + u_max * 0.2, -max_v * 0.85),
        ]
        return np.array([[x, y, zv] for (x, y) in pts], dtype=np.float64)

    # Chassis drop body (Z = 0.00 .. swap_z) — pointed gothic teardrop pointing along +X (rotated to -90 deg)
    chassis = _loft_closed_tube([
        _drop_ring(-4.2,  8.5, 4.6, 0.0),
        _drop_ring(-4.2,  9.2, 4.8, 2.6),
        _drop_ring(-3.8,  8.6, 4.3, 5.4),
        _drop_ring(-3.4,  7.4, 3.8, z_sw),
    ], closed_loop=False).rotate([0.0, 0.0, angle_deg])

    # Raised Crimson Cut-Ruby Teardrop Jewel strictly above Z = swap_z!
    jewel = _loft_closed_tube([
        _drop_ring(-3.2, 7.2, 3.7, z_sw),
        _drop_ring(-2.4, 6.2, 3.1, z_sw + 1.35),
        _drop_ring(-1.0, 3.6, 1.5, z_sw + 2.45),
    ], closed_loop=False).rotate([0.0, 0.0, angle_deg])

    return chassis, jewel


# =============================================================================
# 2. Large Sculpted Triangle Cup Coordinates (168 mm W x 174 mm H!)
# =============================================================================

def _make_triangle_lattice_nodes(
    pitch: float = 29.0, cup_side: str = "left", n_rows: int = 6
) -> Tuple[List[Tuple[int, int, float, float]], Dict[Tuple[int, int], int]]:
    """
    N-Row Anatomical Curved-Base Halter Triangle Lattice (IDENTICAL link size at every cup size!):
      - Standard (S/M, n_rows=6): 21 hubs (1+2+3+4+5+6)       -> ~174 x 159 mm
      - XL       (L/XL, n_rows=7): 28 hubs (1+2+3+4+5+6+7)     -> ~204 x 185 mm (same link size, MORE links!)

    Left Cup has Sternum Clasp on the RIGHT (+X) bottom corner (r=last, c=last) and
    Back Ribbon Clamp on the LEFT (-X) bottom corner (r=last, c=0). Right Cup mirrors X!
    """
    dy = pitch * math.sqrt(3.0) / 2.0
    raw_pts: List[Tuple[int, int, float, float]] = []
    rc_to_idx: Dict[Tuple[int, int], int] = {}
    last_r = n_rows - 1

    # Keep bottom row at the EXACT same Y (~ -58 mm) so Std and XL share identical sternum clasp alignment!
    y_bot_ref = -58.0
    y_top = y_bot_ref + last_r * dy

    for r in range(n_rows):
        for c in range(r + 1):
            s = 0.0 if r == 0 else (2.0 * c / r - 1.0)
            x = (c - 0.5 * r) * pitch
            y = y_top - r * dy

            # Gentle couture outward bow on mid-rows (gives graceful teardrop/gothic triangle fullness)
            if 1 <= r <= last_r - 1:
                bow = math.sin(math.pi * r / float(last_r)) * (5.2 if n_rows == 6 else 6.2)
                x += s * bow
            # Gentle flattering underbust contour on bottom row
            if r == last_r:
                y -= (1.0 - s * s) * (5.5 if n_rows == 6 else 6.5)

            if cup_side == "right":
                x = -x

            idx = len(raw_pts)
            rc_to_idx[(r, c)] = idx
            raw_pts.append((r, c, x, y))

    return raw_pts, rc_to_idx


def _make_triangle_edges(
    rc_to_idx: Dict[Tuple[int, int], int], kagome_hollow: bool = False, n_rows: int = 6
) -> List[Tuple[int, int]]:
    """Connect adjacent nodes in the N-row triangle mesh (optionally carving Kagome star apertures!)."""
    edges: List[Tuple[int, int]] = []
    skip_pairs = set()
    if kagome_hollow:
        # Carve symmetric open hexagonal star apertures while keeping 100% connected triangulation!
        skip_rc = [
            ((2, 1), (3, 1)), ((2, 1), (3, 2)),
            ((4, 1), (4, 2)), ((4, 3), (4, 2)),
            ((3, 1), (4, 2)), ((3, 2), (4, 2)),
        ]
        if n_rows >= 7:
            # Extra symmetric open Kagome windows in the XL lower tier!
            skip_rc.extend([
                ((5, 1), (5, 2)), ((5, 3), (5, 4)),
                ((4, 1), (5, 2)), ((4, 3), (5, 3)),
                ((5, 2), (6, 3)), ((5, 3), (6, 3)),
            ])
        for p1, p2 in skip_rc:
            if p1 in rc_to_idx and p2 in rc_to_idx:
                a, b = rc_to_idx[p1], rc_to_idx[p2]
                skip_pairs.add((min(a, b), max(a, b)))

    for (r, c), i in rc_to_idx.items():
        if (r, c + 1) in rc_to_idx:
            j = rc_to_idx[(r, c + 1)]
            if (min(i, j), max(i, j)) not in skip_pairs:
                edges.append((i, j))
        for dc in (0, 1):
            if (r + 1, c + dc) in rc_to_idx:
                j = rc_to_idx[(r + 1, c + dc)]
                if (min(i, j), max(i, j)) not in skip_pairs:
                    edges.append((i, j))
    return edges


# =============================================================================
# 3. Three Flagship Large-Triangle Halter Cup Builders (Standard 6-Row & XL 7-Row!)
# =============================================================================

def generate_triangle_cup(
    design: str, cup_side: str = "left", pitch: float = 29.0, size: str = "std"
) -> Tuple[MailleGraph, List[int]]:
    """
    Build one of the 3 winning Black & Red Gothic Rave Triangle Halter Cups in Std (6-Row) or XL (7-Row)!
    XL keeps the EXACT same link pitch, tolerances, ribbon clamps & clasp arch — just adds more links!
    """
    n_rows = 7 if size == "xl" else 6
    last_r = n_rows - 1
    raw_pts, rc_to_idx = _make_triangle_lattice_nodes(pitch=pitch, cup_side=cup_side, n_rows=n_rows)
    kagome = (design == "kagome_vixen")
    raw_edges = _make_triangle_edges(rc_to_idx, kagome_hollow=kagome, n_rows=n_rows)

    nodes: List[GraphNode] = []
    for idx, (r, c, x, y) in enumerate(raw_pts):
        is_border = (r == 0 or r == last_r or c == 0 or c == r)
        nodes.append(GraphNode(
            idx=idx, x=x, y=y, core_r=4.55, topper_scale=0.95, topper_sides=8,
            ring_tier=(2 if is_border else 1), role="web_rim",
        ))

    if design == "venom_widow":
        # Dead-center Hero Widow Spider at (4, 2) (exact X=0 heart of BOTH 6-row and 7-row triangles!)
        hero_i = rc_to_idx[(4, 2)]
        nodes[hero_i].role = "spider"
        nodes[hero_i].core_r = 5.35
        nodes[hero_i].topper_scale = 1.24
        nodes[hero_i].topper_sides = 8
        dew_rcs = [(0, 0), (2, 1), (3, 1), (3, 2), (4, 1), (4, 3)]
        if n_rows == 6:
            dew_rcs += [(5, 1), (5, 4)]
        else:
            dew_rcs += [(5, 1), (5, 2), (5, 3), (5, 4), (6, 1), (6, 3), (6, 5)]
        for rc in dew_rcs:
            ni = rc_to_idx[rc]
            nodes[ni].role = "dewdrop"
            nodes[ni].core_r = 4.65
            nodes[ni].topper_scale = 1.00
            nodes[ni].topper_sides = 6

    elif design == "cathedral_siren":
        hero_i = rc_to_idx[(4, 2)]
        nodes[hero_i].role = "cathedral_hero"
        nodes[hero_i].core_r = 5.30
        nodes[hero_i].topper_scale = 1.26
        nodes[hero_i].topper_sides = 8
        mid_rcs = [(0, 0), (2, 1), (3, 1), (3, 2), (4, 1), (4, 3)]
        if n_rows == 6:
            mid_rcs += [(5, 2), (5, 3)]
        else:
            mid_rcs += [(5, 1), (5, 2), (5, 3), (5, 4), (6, 2), (6, 3), (6, 4)]
        for rc in mid_rcs:
            ni = rc_to_idx[rc]
            nodes[ni].role = "cathedral_mid"
            nodes[ni].core_r = 4.65
            nodes[ni].topper_scale = 0.98
            nodes[ni].topper_sides = 6

    elif design == "kagome_vixen":
        skull_rcs = [(2, 1), (3, 1), (3, 2), (4, 1), (4, 2), (4, 3)]
        if n_rows == 6:
            skull_rcs += [(5, 2), (5, 3)]
        else:
            skull_rcs += [(5, 1), (5, 2), (5, 3), (5, 4), (6, 2), (6, 4)]
        for rc in skull_rcs:
            ni = rc_to_idx[rc]
            nodes[ni].role = "mini_skull"
            nodes[ni].core_r = 4.75
            nodes[ni].topper_scale = 1.02
            nodes[ni].topper_sides = 6
        nodes[rc_to_idx[(0, 0)]].role = "dewdrop"
        nodes[rc_to_idx[(0, 0)]].core_r = 4.70
    else:
        raise ValueError(f"Unknown design: {design}")

    # --- ERGONOMIC WEARABLE ATTACHMENTS (IDENTICAL SCALE FOR STD & XL!) ---
    # 1. Top Neck Apex: Dual-Bar Ribbon Clamp Buckle pointing UP (90 deg)
    nodes[rc_to_idx[(0, 0)]].attachments.append(("ribbon_clamp", 90.0))

    # 2. Outer Back-Strap Corner (r=last_r, c=0): Dual-Bar Ribbon Clamp Buckle pointing OUTWARD
    ang_outer = 188.0 if cup_side == "left" else -8.0
    nodes[rc_to_idx[(last_r, 0)]].attachments.append(("ribbon_clamp", ang_outer))

    # 3. Inner Sternum Clasp Corner (r=last_r, c=last_r): Flat-Lying Vertical Sternum Arch pointing INWARD
    ang_inner = 0.0 if cup_side == "left" else 180.0
    nodes[rc_to_idx[(last_r, last_r)]].attachments.append(("clasp", ang_inner))

    # 4. Collarbone Chain / Satin Lacing Eyelets along INNER neckline slope (3 for Std, 4 for XL!)
    ang_in_slope = 32.0 if cup_side == "left" else 148.0
    for r_eye in range(1, last_r - 1):
        nodes[rc_to_idx[(r_eye, r_eye)]].attachments.append(("chain_eyelet", ang_in_slope))
    ang_out_slope = 148.0 if cup_side == "left" else 32.0
    nodes[rc_to_idx[(2, 0)]].attachments.append(("chain_eyelet", ang_out_slope))

    edges: List[GraphEdge] = [GraphEdge(a=a, b=b) for (a, b) in raw_edges]

    # --- OPTIONAL PRINT-IN-PLACE ARTICULATED BOTTOM HEM FRINGE (Design 2 — Cathedral Siren!) ---
    fringe_indices: List[int] = []
    if design == "cathedral_siren":
        # Std (6 rows): 4 swinging teardrops (c=1..4); XL (7 rows): 5 swinging teardrops (c=1..5) in a V-cascade!
        mid_c = 0.5 * last_r
        for c_f in range(1, last_r):
            base_idx = rc_to_idx[(last_r, c_f)]
            bn = nodes[base_idx]
            f_idx = len(nodes)
            dist_from_center = abs(c_f - mid_c)
            drop_len = 29.0 - dist_from_center * 2.2  # Graceful symmetrical V-cascade!
            nodes.append(GraphNode(
                idx=f_idx, x=bn.x, y=bn.y - drop_len,
                core_r=4.20, topper_scale=1.0, topper_sides=6, ring_tier=3,
                role="fringe_teardrop", topper_angle_deg=-90.0,
            ))
            edges.append(GraphEdge(a=base_idx, b=f_idx))
            fringe_indices.append(f_idx)
        nodes[rc_to_idx[(last_r, 0)]].attachments.append(("chain_eyelet", -105.0 if cup_side == "left" else -75.0))
        nodes[rc_to_idx[(last_r, last_r)]].attachments.append(("chain_eyelet", -75.0 if cup_side == "left" else -105.0))
    else:
        for c_drop in (range(2, last_r - 1) if n_rows == 7 else (2, 3)):
            nodes[rc_to_idx[(last_r, c_drop)]].attachments.append(("chain_eyelet", -90.0))

    tag = "XL" if size == "xl" else "Std"
    graph = MailleGraph(
        name=f"tri_{design}_{tag}_{cup_side}",
        title=f"Triangle Halter {tag} ({n_rows}-Row) — {design} ({cup_side})",
        subtitle=f"{len(nodes)} hubs + {len(edges)} bridges = {len(nodes) + len(edges)} moving pieces (identical 29 mm link scale!).",
        nodes=nodes,
        edges=edges,
    )
    return graph, fringe_indices


# =============================================================================
# 4. Piece #4 — 3D-Printed Articulated 7-Link Gothic Collar-Choker (Z = 0!)
# =============================================================================

def generate_gothic_choker(style: str = "cathedral") -> MailleGraph:
    """
    7-Hub Curved Articulated Print-in-Place Gothic Collar-Choker (~162 mm curved span, 13 moving pieces!).
    Sits gracefully around the front & sides of the neck, clamps soft satin back-tie ribbons at both ends,
    and provides 5 built-in underside Ø 3.2 mm eyelets for hanging clavicle chains / crimson lacing cords!
    """
    nodes: List[GraphNode] = []
    edges: List[GraphEdge] = []
    n_links = 7
    r_arc = 155.0
    step_deg = 9.4  # Chord = 2 * 155 * sin(4.7 deg) = 25.4 mm!

    for i in range(n_links):
        k = i - (n_links - 1) / 2.0  # -3, -2, -1, 0, +1, +2, +3
        ang = math.radians(-90.0 + k * step_deg)
        x = r_arc * math.cos(ang)
        y = r_arc * math.sin(ang) + r_arc  # Center link (k=0) sits at (0, 0), ends sweep gently upward!
        is_center = (i == 3)
        role = ("cathedral_hero" if style == "cathedral" else ("spider" if style == "venom" else "mini_skull")) if is_center else "dewdrop"
        cr = 5.10 if is_center else 4.55
        sc = 1.15 if is_center else 0.88
        sides = 8 if is_center else 6
        node = GraphNode(idx=i, x=x, y=y, core_r=cr, topper_scale=sc, topper_sides=sides, role=role)

        # Dual-Bar Satin Ribbon Clamps on Leftmost (0) & Rightmost (6) ends!
        if i == 0:
            node.attachments.append(("ribbon_clamp", 162.0))
        elif i == n_links - 1:
            node.attachments.append(("ribbon_clamp", 18.0))
        # 5 underside chain-drape eyelets along links 1..5 for attaching cascading clavicle chains / lacing!
        if 1 <= i <= 5:
            node.attachments.append(("chain_eyelet", -90.0 + k * step_deg))
        nodes.append(node)

    for i in range(n_links - 1):
        edges.append(GraphEdge(a=i, b=i + 1))

    return MailleGraph(
        name=f"choker_{style}",
        title=f"Articulated Gothic Collar-Choker ({style})",
        subtitle="7 articulated links + 6 vertical bridge rings + ribbon clamps + 5 chain-drape eyelets.",
        nodes=nodes,
        edges=edges,
    )


# =============================================================================
# 5. Specialized Compiler Supporting Ribbon Clamps, Chain Eyelets & Fringe Drops
# =============================================================================

def compile_triangle_piece(graph: MailleGraph, spec: Optional[MailleSpec] = None) -> dict:
    """Compile any Triangle Halter Cup or Gothic Choker into verified watertight STLs + full clearance audit."""
    from scipy.spatial import cKDTree
    from graph_maille_studio import _exact_surface_sample, build_topper_smiley_face

    spec = spec or MailleSpec()
    adj: Dict[int, List[Tuple[int, GraphEdge]]] = {n.idx: [] for n in graph.nodes}
    for e in graph.edges:
        adj[e.a].append((e.b, e))
        adj[e.b].append((e.a, e))

    master_bridge = build_vertical_bridge_ring(spec, with_smile_crest=False)

    hub_chassis_list: List[m3d.Manifold] = []
    hub_topper_list: List[m3d.Manifold] = []
    hub_full_list: List[m3d.Manifold] = []

    for node in graph.nodes:
        if node.role == "fringe_teardrop":
            pillar, top = build_fringe_teardrop_pillar(node.core_r, spec, angle_deg=node.topper_angle_deg)
        else:
            pillar = build_hub_pillar(node.core_r, node.topper_sides, spec, role=("web_rim" if node.role == "web_rim" else "default"))
            top = None
            if node.role == "spider":
                top = build_topper_smiley_face(node, spec)
            elif node.role == "dewdrop":
                top = build_topper_crown_gem(node.core_r, 6, node.topper_scale, spec)
            elif node.role in ("cathedral_hero", "cathedral_mid"):
                top = build_topper_astral_medallion(node.core_r, node.topper_sides, node.topper_scale, spec)
            elif node.role == "mini_skull":
                top = build_topper_gothic_skull(node.core_r, 6, node.topper_scale, spec)

        parts = [pillar]
        for (att_type, att_ang) in node.attachments:
            if att_type == "ribbon_clamp":
                parts.append(build_ribbon_clamp_lug(node.core_r).rotate([0.0, 0.0, att_ang]))
            elif att_type == "clasp":
                parts.append(build_clasp_anchor_loop(node.core_r).rotate([0.0, 0.0, att_ang]))
            elif att_type == "chain_eyelet":
                parts.append(build_chain_eyelet_lug(node.core_r).rotate([0.0, 0.0, att_ang]))

        for (nb_idx, edge) in adj[node.idx]:
            nb = graph.nodes[nb_idx]
            dx, dy = nb.x - node.x, nb.y - node.y
            L = math.hypot(dx, dy)
            ang_deg = math.degrees(math.atan2(dy, dx))
            bias = edge.u_mid_bias if edge.a == node.idx else -edge.u_mid_bias
            d_mid = 0.5 * L + bias
            petal = build_horizontal_petal(d_mid=d_mid, core_r=node.core_r, spec=spec)
            parts.append(petal.rotate([0.0, 0.0, ang_deg]))

        hub_ch = parts[0]
        for p in parts[1:]:
            hub_ch = hub_ch + p
        hub_ch = hub_ch.translate([node.x, node.y, 0.0])
        hub_chassis_list.append(hub_ch)

        if top is not None:
            top_t = top.translate([node.x, node.y, 0.0])
            hub_topper_list.append(top_t)
            hub_full_list.append(hub_ch + top_t)
        else:
            hub_full_list.append(hub_ch)

    bridge_list: List[m3d.Manifold] = []
    for edge in graph.edges:
        na, nb = graph.nodes[edge.a], graph.nodes[edge.b]
        dx, dy = nb.x - na.x, nb.y - na.y
        L = math.hypot(dx, dy)
        ang_deg = math.degrees(math.atan2(dy, dx))
        d_mid = 0.5 * L + edge.u_mid_bias
        mx = na.x + dx / L * d_mid
        my = na.y + dy / L * d_mid
        bridge_list.append(master_bridge.rotate([0.0, 0.0, ang_deg]).translate([mx, my, 0.0]))

    combined_chassis = m3d.Manifold.compose(hub_chassis_list + bridge_list)
    combined_toppers = m3d.Manifold.compose(hub_topper_list)
    combined_full = m3d.Manifold.compose(hub_full_list + bridge_list)

    # Rigorous Clearance & Z=0 Bed Audit!
    intersections = 0
    min_hb, min_hh = 999.0, 999.0
    hub_pts = [_exact_surface_sample(h) for h in hub_full_list]
    br_pts = [_exact_surface_sample(b) for b in bridge_list]
    hub_trees = [cKDTree(p) for p in hub_pts]

    for ei, edge in enumerate(graph.edges):
        for hi in (edge.a, edge.b):
            if not (hub_full_list[hi] ^ bridge_list[ei]).is_empty():
                intersections += 1
            min_hb = min(min_hb, float(hub_trees[hi].query(br_pts[ei])[0].min()))
        if not (hub_full_list[edge.a] ^ hub_full_list[edge.b]).is_empty():
            intersections += 1
        min_hh = min(min_hh, float(hub_trees[edge.a].query(hub_pts[edge.b])[0].min()))

    max_zmin = max(abs(c.bounding_box()[2]) for c in hub_full_list + bridge_list)
    bb = combined_full.bounding_box()
    return {
        "graph": graph,
        "chassis": combined_chassis,
        "toppers": combined_toppers,
        "full": combined_full,
        "audit": {
            "pieces": len(graph.nodes) + len(graph.edges),
            "intersections": intersections,
            "min_hb_mm": round(min_hb, 3),
            "min_hh_mm": round(min_hh, 3),
            "max_z0_err": round(max_zmin, 5),
            "size_xy_mm": (round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1)),
            "size_z_mm": round(bb[5] - bb[2], 2),
        },
    }


def main() -> int:
    _scripts_dir = THIS_DIR.parent.parent / "scripts"
    if str(_scripts_dir) not in sys.path:
        sys.path.insert(0, str(_scripts_dir))
    from path_config import find_drive_root
    _drv = find_drive_root()
    out_dir = (
        _drv / "06_Parametric_Suites" / "02_Octagonal_Chainmail_Exports" / "Local_Studio_Exports" / "triangle_kits"
        if _drv.exists()
        else THIS_DIR / "exports" / "triangle_kits"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    # Export ALL 3 Designs in BOTH Standard (6-Row) AND XL (7-Row, identical link size!) + 3 Chokers!
    all_ok = True
    for size in ("std", "xl"):
        tag = "_XL" if size == "xl" else ""
        for design in ("venom_widow", "cathedral_siren", "kagome_vixen"):
            for side in ("left", "right"):
                g, _ = generate_triangle_cup(design, cup_side=side, size=size)
                res = compile_triangle_piece(g)
                stem = f"TriHalter_{design}{tag}_{side}"
                a_full = export_manifold_stl(res["full"], out_dir / f"{stem}_Full_mm.stl")
                a_ch = export_manifold_stl(res["chassis"], out_dir / f"{stem}_Chassis_mm.stl")
                a_tp = export_manifold_stl(res["toppers"], out_dir / f"{stem}_Toppers_mm.stl")
                ok = (
                    res["audit"]["intersections"] == 0
                    and res["audit"]["min_hb_mm"] >= 0.45
                    and a_full["is_closed_manifold"]
                    and a_ch["is_closed_manifold"]
                    and a_tp["is_closed_manifold"]
                )
                all_ok = all_ok and ok
                print(
                    f"[{'PASS' if ok else 'FAIL'}] {stem}: {res['audit']} | "
                    f"STL(full/ch/tp)={a_full['is_closed_manifold']}/{a_ch['is_closed_manifold']}/{a_tp['is_closed_manifold']} "
                    f"(open={a_full['open_edges']}, nm={a_full['nonmanifold_edges']}, deg={a_full['degenerate_tris']})"
                )

    for c_style in ("venom", "cathedral", "skull"):
        g = generate_gothic_choker(c_style)
        res = compile_triangle_piece(g)
        stem = f"GothicChoker_{c_style}"
        a_full = export_manifold_stl(res["full"], out_dir / f"{stem}_Full_mm.stl")
        a_ch = export_manifold_stl(res["chassis"], out_dir / f"{stem}_Chassis_mm.stl")
        a_tp = export_manifold_stl(res["toppers"], out_dir / f"{stem}_Toppers_mm.stl")
        ok = (res["audit"]["intersections"] == 0 and res["audit"]["min_hb_mm"] >= 0.45 and a_full["is_closed_manifold"])
        all_ok = all_ok and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {stem}: {res['audit']} | STL={a_full['is_closed_manifold']} (deg={a_full['degenerate_tris']})")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
