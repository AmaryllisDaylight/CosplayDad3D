#!/usr/bin/env python3
"""
MW_104 Arknights & Arknights: Endfield Cosplay Accessories Engine (`C001`–`C016`)
=================================================================================
Wave 2 Worker 2A — 100% Zero-Tripo, Watertight 2-Manifold Procedural CAD Suite
for `@CosplayDad3D` (`MW_104_Arknights_Endfield_Accessories`).

All 16 canonical character accessory packs:
  C001 Endministrator A & B (Arknights: Endfield)
  C002 Doctor (Rhodes Island)
  C003 Lappland (The Decadenza / Default)
  C004 Texas (Default / Omertosa)
  C005 Wis'adel (W)
  C006 Exusiai (The New Covenant)
  C007 Virtuosa (Arturia Giallo)
  C008 Amiya (Rhodes Island)
  C009 SilverAsh & Pramanix (Karlan Trade)
  C010 Logos (Banshee Lord)
  C011 Młynar (Kazimierz)
  C012 Muelsyse (Rhine Lab)
  C013 Shu, Ling & Dusk (Sui Siblings Hardware Kit)
  C014 Hoshiguma (LGD / The Breacher)
  C015 Perlica & Yvonne (Arknights: Endfield)
  C016 Mizuki
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    build_floating_halo_rig,
    build_halo_headband_mount_clip,
    build_halo_ring_element,
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _bd_to_manifold,
    _beveled_poly as _shared_beveled_poly,
    make_chamfered_faction_badge,
    make_curved_respirator_or_visor,
    make_dog_tag_or_keychain_fob,
    make_tactical_id_card_holder,
    make_tactical_qr_buckle,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    manifold_from_verts_tris,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    add_flat_brooch_rig_mm,
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_104"


# ---------------------------------------------------------------------------
# 1. Local Precision CAD Primitives & Sculpting Helpers
# ---------------------------------------------------------------------------
def _ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return arr[::-1].copy() if area2 < 0.0 else arr.copy()


def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _offset_in(pts_ccw: np.ndarray, inset: float) -> np.ndarray:
    pts = _ccw(pts_ccw)
    N = len(pts)
    out = np.zeros_like(pts)
    for i in range(N):
        p0, p1, p2 = pts[(i - 1) % N], pts[i], pts[(i + 1) % N]
        e1 = p1 - p0
        e2 = p2 - p1
        e1 /= max(float(np.hypot(e1[0], e1[1])), 1e-9)
        e2 /= max(float(np.hypot(e2[0], e2[1])), 1e-9)
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = float(np.hypot(bis[0], bis[1]))
        if bl < 1e-6:
            out[i] = p1 + inset * n1
        else:
            bis /= bl
            cos_h = max(float(np.dot(bis, n1)), 0.35)
            out[i] = p1 + min(inset / cos_h, 2.2 * inset) * bis
    return out


def _subdiv_poly(pts: np.ndarray, max_edge: float = 2.6) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float64)
    out = []
    N = len(pts)
    for i in range(N):
        p0, p1 = pts[i], pts[(i + 1) % N]
        d = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        n = max(1, int(math.ceil(d / max(max_edge, 0.25))))
        for k in range(n):
            t = k / float(n)
            out.append(p0 * (1.0 - t) + p1 * t)
    return np.asarray(out, dtype=np.float64)


def _bev_poly(
    pts: np.ndarray,
    z_thick: float = 5.5,
    bevel: float = 0.95,
    z_base: float = 0.0,
    bot_bevel: float = 0.28,
    peak_add: float = 0.0,
    name: str = "bev_poly",
) -> mf.Manifold:
    return _shared_beveled_poly(
        pts,
        z_thick=z_thick,
        bevel=bevel,
        z_base=z_base,
        bot_bevel=bot_bevel,
        center_peak_add=peak_add,
        name=name,
    )


def _bd_beveled_poly(pts, z_thick: float = 6.2, bevel: float = 1.5, z_base: float = 0.0, name: str = "bd_bev") -> mf.Manifold:
    """True BREP chamfered polygon extrusion via build123d (0.00 mm² SI even after 2-axis dome wrap!)."""
    pts2 = [(float(p[0]), float(p[1])) for p in _ccw(np.asarray(pts, dtype=np.float64))]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(float(z_base))):
            bd.Polygon(*pts2, align=None)
        bd.extrude(amount=float(z_thick))
        top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - (z_base + z_thick)) < 1e-3)
        bd.chamfer(top_edges, length=min(float(bevel), 0.42 * float(z_thick)))
    return _bd_to_manifold(bp.part, tol=0.04, ang_tol=0.15, name=name)


def _cbox(
    sx: float, sy: float, sz: float, bevel: float = 0.8, cx: float = 0.0, cy: float = 0.0, z0: float = 0.0
) -> mf.Manifold:
    hx, hy = 0.5 * sx, 0.5 * sy
    c = min(bevel * 1.15, 0.28 * min(sx, sy))
    pts = np.array([
        [-hx + c, -hy], [hx - c, -hy], [hx, -hy + c], [hx, hy - c],
        [hx - c, hy], [-hx + c, hy], [-hx, hy - c], [-hx, -hy + c],
    ], dtype=np.float64)
    return _bev_poly(pts, z_thick=sz, bevel=bevel, z_base=z0, bot_bevel=min(0.25, 0.35 * bevel)).translate([cx, cy, 0.0])


def _bev_bar(
    p0: tuple[float, float], p1: tuple[float, float],
    width: float = 4.0, z_thick: float = 4.6, bevel: float = 0.75,
    extend: float = 1.2, z_base: float = 0.0,
) -> mf.Manifold:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(float(math.hypot(dx, dy)), 1e-4)
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    L_tot = L + 2.0 * extend
    b = min(bevel, 0.36 * width, 0.42 * z_thick)
    bb = min(0.25, 0.45 * b)
    hw = 0.5 * width
    prof = np.array([
        [-hw + bb, z_base], [hw - bb, z_base], [hw, z_base + bb],
        [hw, z_base + z_thick - b], [hw - b, z_base + z_thick],
        [-hw + b, z_base + z_thick], [-hw, z_base + z_thick - b], [-hw, z_base + bb],
    ], dtype=np.float64)
    return (
        mf.Manifold.extrude(mf.CrossSection([_ccw(prof)]), L_tot)
        .translate([0.0, 0.0, -0.5 * L_tot])
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0 + ang])
        .translate([cx, cy, 0.0])
    )


def _bev_slot(w: float, h: float, z0: float, z1: float, flare: float = 0.8, cx: float = 0.0, cy: float = 0.0) -> mf.Manifold:
    hw, hh = 0.5 * w, 0.5 * h
    c = min(1.2, 0.28 * min(w, h))
    core = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    fl = np.array([
        [-hw - flare + c, -hh - flare], [hw + flare - c, -hh - flare],
        [hw + flare, -hh - flare + c], [hw + flare, hh + flare - c],
        [hw + flare - c, hh + flare], [-hw - flare + c, hh + flare],
        [-hw - flare, hh + flare - c], [-hw - flare, -hh - flare + c],
    ], dtype=np.float64)
    return make_prism_from_rings(
        [fl, core, core, fl],
        [z0 - 0.6, z0 + flare, z1 - flare, z1 + 0.6],
        close_bot_pt=[0.0, 0.0, z0 - 0.6],
        close_top_pt=[0.0, 0.0, z1 + 0.6],
        name="slot_cut",
    ).translate([cx, cy, 0.0])


def _hex_bolt(cx: float, cy: float, r: float = 2.3, z0: float = 0.0, z1: float = 5.5) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    head = mf.Manifold.cylinder(z1 - z0, r, r * 0.86, circular_segments=20).translate([cx, cy, z0])
    sock_pts = np.column_stack([0.46 * r * np.cos(ang), 0.46 * r * np.sin(ang)])
    sock = mf.Manifold.extrude(mf.CrossSection([_ccw(sock_pts)]), 1.5).translate([cx, cy, z1 - 1.05])
    return head - sock


def _clean_bridge(
    cx: float, cy: float, tun_w: float = 12.0, tun_h: float = 2.8, length: float = 10.0, axis: str = "y", embed: float = 1.5
) -> mf.Manifold:
    """Clean underside elastic/strap bridge adding exact +1 genus with 0 front breakthrough."""
    w_out = tun_w + 4.6
    z_bot = -(tun_h + 2.5)
    b_pts = np.array([
        [-0.5 * w_out + 1.0, -0.5 * length], [0.5 * w_out - 1.0, -0.5 * length],
        [0.5 * w_out, -0.5 * length + 1.0], [0.5 * w_out, 0.5 * length - 1.0],
        [0.5 * w_out - 1.0, 0.5 * length], [-0.5 * w_out + 1.0, 0.5 * length],
        [-0.5 * w_out, 0.5 * length - 1.0], [-0.5 * w_out, -0.5 * length + 1.0],
    ], dtype=np.float64)
    blk = mf.Manifold.extrude(mf.CrossSection([_ccw(b_pts)]), abs(z_bot) + embed).translate([0.0, 0.0, z_bot])
    hw = 0.5 * tun_w
    z0 = z_bot + 1.45
    roof = min(1.45, 0.34 * tun_w)
    poly = [(-hw, z0), (hw, z0), (hw, z0 + tun_h), (hw - roof, z0 + tun_h + roof), (-hw + roof, z0 + tun_h + roof), (-hw, z0 + tun_h)]
    cut = mf.Manifold.extrude(mf.CrossSection([poly]), length + 4.0).translate([0.0, 0.0, -0.5 * (length + 4.0)]).rotate([90.0, 0.0, 0.0])
    m = blk - cut
    if axis == "x":
        m = m.rotate([0.0, 0.0, 90.0])
    return m.translate([cx, cy, 0.0])


def _reg_poly(n: int, rx: float, ry: float | None = None, phase_deg: float = 90.0) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ccw(np.column_stack([rx * np.cos(ang), ry_v * np.sin(ang)]))


def _ring_frame_poly(outer_pts: np.ndarray, ring_w: float, z0: float, z_lip: float, z_ridge: float, name: str = "frame") -> mf.Manifold:
    o = _ccw(outer_pts)
    i = _offset_in(o, ring_w)
    m = 0.5 * (o + i)
    return make_beveled_frame_ring(o, m, i, z_base=z0, z_outer_lip=z_lip, z_ridge=z_ridge, z_inner_lip=z_lip, name=name)


def _hair_clip_tunnel(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, wide: bool = True) -> mf.Manifold:
    """Recessed Z=0 MW_66 hair-clip pass-through tunnel (0 supports, guaranteed flat rear cavity!)."""
    return apply_recessed_stitch_tunnel(
        m, cx=cx, cy=cy,
        bar_width=5.6 if wide else 4.0,
        bar_thick=1.25,
        tunnel_w=9.2 if wide else 6.8,
        tunnel_h=2.05,
        pocket_len=3.0,
        axis="x",
    )


def _symmetrize_x(m: mf.Manifold) -> mf.Manifold:
    """Enforce exact 0.000mm X=0 mirror symmetry by cutting X >= 0 and mirroring across X=0."""
    bb = m.bounding_box()
    pad = max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4]), abs(bb[2]), abs(bb[5]), 100.0) + 60.0
    half_pos = mf.Manifold.cube([pad, 2.0 * pad, 2.0 * pad], center=False).translate([0.0, -pad, -pad])
    right = m ^ half_pos
    return _ground(right + right.mirror([1.0, 0.0, 0.0]), True)


# Reusable rich modular hardware builders (parameterized per character for zero generic boxes!)
def _make_webbing_keeper(web_w: float = 25.0, length: float = 15.0, z_h: float = 9.4, style: str = "tactical") -> mf.Manifold:
    w_out = web_w + 10.0
    body = _cbox(w_out, length, z_h, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    # Recessed strap tunnel through underside (open along Y)
    tun_cut = mf.Manifold.cube([web_w + 1.4, length + 4.0, 4.6], center=False).translate([-0.5 * (web_w + 1.4), -0.5 * length - 2.0, 1.8])
    # Top decorative tactical chamfer groove + 2 side hex bolts
    top_g = _cbox(0.55 * web_w, 3.6, 1.6, bevel=0.45, cx=0.0, cy=0.0, z0=z_h - 1.1)
    bolts = _hex_bolt(-0.5 * w_out + 2.8, 0.0, 1.9, z_h - 2.0, z_h + 0.4) + _hex_bolt(0.5 * w_out - 2.8, 0.0, 1.9, z_h - 2.0, z_h + 0.4)
    if style == "rhodes":
        dia = make_faceted_diamond_gem_mm(0.0, 0.0, 3.4, 3.4, z_base=z_h - 2.2, z_girdle=z_h - 0.1, z_apex=z_h + 1.4)
        return _ground(clip_flat_back((body - tun_cut - top_g) + bolts + dia), True)
    return _ground(clip_flat_back((body - tun_cut - top_g) + bolts), True)


def _make_faceted_stud(w: float = 18.0, h: float = 22.0, z: float = 5.4, shape: str = "oct_gem") -> mf.Manifold:
    hw, hh = 0.5 * w, 0.5 * h
    if shape == "oct_gem":
        c = 0.28 * min(w, h)
        pts = np.array([[-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c], [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c]])
        base = _bev_poly(pts, z_thick=z - 1.0, bevel=1.0, name="stud_base")
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 0.72 * hw, 0.72 * hh, 0.50 * hw, 0.50 * hh, 0.28 * hw, 0.28 * hh, z_base=0.0, z_skirt=2.4, z_ridge=z + 0.3, z_groove=z - 1.2)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 0.29 * hw, 0.29 * hh, z_base=1.8, z_girdle=z - 0.3, z_apex=z + 1.5)
        beads = union_all([make_domed_bead_mm(sx * 0.68 * hw, sy * 0.68 * hh, 1.55, 1.55, z_base=1.2, z_foot=z - 1.2, z_peak=z + 0.4, n_ang=16, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
        m = base + bez + gem + beads
    elif shape == "pyramid_spike":
        pts = _reg_poly(4, hw * 1.15, hh * 1.15, phase_deg=45.0)
        base = _bev_poly(pts, z_thick=3.2, bevel=0.7, name="spike_base")
        top = _offset_in(pts, 0.72 * hw)
        cone = make_prism_from_rings([pts * 0.88, top], [2.4, z + 1.4], close_bot_pt=[0.0, 0.0, 2.4], close_top_pt=[0.0, 0.0, z + 2.0], name="spike_cone")
        rivs = union_all([make_domed_bead_mm(sx * 0.65 * hw, sy * 0.65 * hh, 1.5, 1.5, z_base=1.2, z_foot=3.0, z_peak=4.0, n_ang=16, n_rad=5) for sx in (-1, 1) for sy in (-1, 1)])
        m = base + cone + rivs
    elif shape == "diamond_filigree":
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, hw, hh, 0.70 * hw, 0.70 * hh, 0.42 * hw, 0.42 * hh, z_base=0.0, z_skirt=2.2, z_ridge=z, z_groove=z - 1.4)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 0.42 * hw, 0.42 * hh, z_base=1.6, z_girdle=z - 0.3, z_apex=z + 1.6)
        beads = union_all([make_domed_bead_mm(px, py, 1.6, 1.6, z_base=0.0, z_foot=2.6, z_peak=z + 0.3, n_ang=16, n_rad=5) for px, py in [(0, hh * 0.85), (0, -hh * 0.85), (hw * 0.85, 0), (-hw * 0.85, 0)]])
        m = bez + gem + beads
    else:  # star_micro
        pts = _reg_poly(8, hw, hh, phase_deg=22.5)
        base = _bev_poly(pts, z_thick=3.6, bevel=0.85, name="star_stud_base")
        st = make_orthogonal_4pt_star_mm(0.0, 0.0, 0.82 * hw, 0.82 * hh, 0.82 * hh, 0.28 * hw, 0.28 * hh, z_base=1.5, z_skirt=3.2, z_valley=z - 0.6, z_apex=z + 1.4)
        pearl = make_domed_bead_mm(0.0, 0.0, 0.32 * hw, 0.32 * hh, z_base=2.2, z_foot=z - 0.2, z_peak=z + 1.7, n_ang=20, n_rad=7)
        beads = union_all([make_domed_bead_mm(sx * 0.56 * hw, sy * 0.56 * hh, 1.35, 1.35, z_base=1.5, z_foot=3.3, z_peak=4.5, n_ang=14, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
        m = base + st + pearl + beads
    m = clip_flat_back(m, 0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.4, pocket_len=2.1, axis="x")
    return _ground(m, True)


def _make_gothic_chain_link(length: float = 36.0, width: float = 19.0, z: float = 6.0, style: str = "oval") -> mf.Manifold:
    hl, hw = 0.5 * length, 0.5 * width
    if style == "diamond":
        outer = np.array([[0.0, hl], [-hw, 0.25 * hl], [-hw, -0.25 * hl], [0.0, -hl], [hw, -0.25 * hl], [hw, 0.25 * hl]], dtype=np.float64)
        frame = _ring_frame_poly(outer, 4.2, 0.0, 2.2, z, "chain_dia")
        studs = mirror_x_union(make_domed_bead_mm(hw - 2.0, 0.0, 2.4, 2.4, z_base=0.0, z_foot=z - 1.2, z_peak=z + 0.9, n_ang=18, n_rad=6))
        top_b = make_faceted_diamond_gem_mm(0.0, hl - 2.8, 2.8, 3.6, z_base=1.0, z_girdle=z - 0.6, z_apex=z + 1.1)
        bot_b = make_faceted_diamond_gem_mm(0.0, -hl + 2.8, 2.8, 3.6, z_base=1.0, z_girdle=z - 0.6, z_apex=z + 1.1)
        return _ground(clip_flat_back(frame + studs + top_b + bot_b), True)
    # Elongated stadium gothic chain link with raised faceted nodes
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    xs = hw * np.cos(ang)
    ys = np.where(np.sin(ang) >= 0, (hl - hw) + hw * np.sin(ang), -(hl - hw) + hw * np.sin(ang))
    outer = _ccw(np.column_stack([xs, ys]))
    frame = _ring_frame_poly(outer, 4.6, 0.0, 2.2, z, "chain_oval")
    cross = _bev_bar((-hw + 1.6, 0.0), (hw - 1.6, 0.0), width=3.8, z_thick=z - 0.4, bevel=0.65, extend=0.4)
    ctr = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 4.8, z_base=1.5, z_girdle=z - 0.4, z_apex=z + 1.3)
    return _ground(clip_flat_back(frame + cross + ctr), True)


def _make_ornate_coat_button(dia: float = 24.0, z: float = 5.8, motif: str = "star6") -> mf.Manifold:
    R = 0.5 * dia
    prof = np.array([
        [0.0, 0.0], [R - 0.5, 0.0], [R, 0.6], [R, z - 1.6], [R - 1.4, z],
        [0.74 * R, z], [0.68 * R, z - 1.4], [0.0, z - 1.4],
    ], dtype=np.float64)
    body = mf.Manifold.revolve(mf.CrossSection([_ccw(prof)]), circular_segments=48)
    z_fl = z - 1.4
    if motif == "star6":
        em = make_radial_star_mm(0.0, 0.0, 6, 0.62 * R, 0.48 * R, 0.24 * R, z_base=z_fl - 0.5, z_skirt=z_fl + 0.4, z_valley=z - 0.4, z_apex=z + 1.1)
        rivs = union_all([make_domed_bead_mm(0.84 * R * math.cos(math.radians(k * 60)), 0.84 * R * math.sin(math.radians(k * 60)), 1.3, 1.3, z_base=z_fl, z_foot=z - 0.3, z_peak=z + 0.6, n_ang=14, n_rad=5) for k in range(6)])
        m = body + em + rivs
    else:  # knight_star4
        em = make_orthogonal_4pt_star_mm(0.0, 0.0, 0.64 * R, 0.64 * R, 0.64 * R, 0.24 * R, 0.24 * R, z_base=z_fl - 0.5, z_skirt=z_fl + 0.4, z_valley=z - 0.3, z_apex=z + 1.2)
        ring_o = _reg_poly(32, 0.86 * R)
        ring_i = _reg_poly(32, 0.74 * R)
        rim = make_beveled_frame_ring(ring_o, 0.5 * (ring_o + ring_i), ring_i, z_base=z_fl - 0.4, z_outer_lip=z - 0.4, z_ridge=z + 0.5, z_inner_lip=z - 0.4)
        m = body + em + rim
    m = clip_flat_back(m, 0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=3.4, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.6, axis="x")
    return _ground(m, True)


def _make_cuff_clasp(w: float = 42.0, h: float = 22.0, z: float = 5.4, style: str = "tech") -> mf.Manifold:
    hw, hh = 0.5 * w, 0.5 * h
    if style == "tech":
        pts = np.array([[-0.76 * hw, -hh], [0.76 * hw, -hh], [hw, -0.36 * hh], [hw, 0.36 * hh], [0.76 * hw, hh], [-0.76 * hw, hh], [-hw, 0.36 * hh], [-hw, -0.36 * hh]])
        base = _bev_poly(pts, z_thick=z, bevel=1.0, name="cuff_tech")
        recess = _cbox(0.56 * w, 0.50 * h, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=z - 1.2)
        bar = _cbox(0.46 * w, 0.24 * h, 1.6, bevel=0.35, cx=0.0, cy=0.0, z0=z - 1.3)
        bolts = _hex_bolt(-0.76 * hw, 0.0, 2.0, z - 2.0, z + 0.4) + _hex_bolt(0.76 * hw, 0.0, 2.0, z - 2.0, z + 0.4)
        m = (base - recess) + bar + bolts
    elif style == "crystal":
        pts = np.array([[-0.82 * hw, -hh], [0.82 * hw, -hh], [hw, 0.0], [0.82 * hw, hh], [-0.82 * hw, hh], [-hw, 0.0]])
        base = _bev_poly(pts, z_thick=z, bevel=1.1, name="cuff_crys")
        gems = union_all([make_faceted_diamond_gem_mm(gx, 0.0, 4.2, 5.2, z_base=z - 1.8, z_girdle=z - 0.1, z_apex=z + 1.5) for gx in (-0.45 * hw, 0.0, 0.45 * hw)])
        m = base + gems
    elif style == "gothic":
        pts = np.array([[-0.78 * hw, -hh], [0.78 * hw, -hh], [hw, 0.0], [0.78 * hw, hh], [-0.78 * hw, hh], [-hw, 0.0]])
        frame = _ring_frame_poly(_subdiv_poly(pts, 2.4), 4.6, 0.0, 2.0, z, "cuff_goth_f")
        back = _bev_poly(_offset_in(pts, 2.0), z_thick=3.4, bevel=0.4, name="cuff_goth_b")
        star = make_orthogonal_4pt_star_mm(0.0, 0.0, 0.58 * hw, 0.65 * hh, 0.65 * hh, 0.18 * hw, 0.20 * hh, z_base=2.2, z_skirt=3.6, z_valley=z - 0.3, z_apex=z + 1.3)
        m = frame + back + star
    else:  # scalloped_wave
        ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        r_mod = 1.0 + 0.06 * np.cos(8.0 * ang)
        pts = _ccw(np.column_stack([hw * r_mod * np.cos(ang), hh * r_mod * np.sin(ang)]))
        base = _bev_poly(pts, z_thick=z, bevel=1.0, name="cuff_wave")
        beads = union_all([make_domed_bead_mm(bx, 0.0, 3.0 if bx == 0 else 2.2, 3.0 if bx == 0 else 2.2, z_base=2.0, z_foot=z - 0.3, z_peak=z + 1.3, n_ang=20, n_rad=7) for bx in (-0.48 * hw, 0.0, 0.48 * hw)])
        m = base + beads
    m = clip_flat_back(m, 0.0)
    m = apply_recessed_stitch_tunnel(m, -0.32 * hw, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.5, pocket_len=2.2, axis="y")
    m = apply_recessed_stitch_tunnel(m, 0.32 * hw, 0.0, bar_width=3.2, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.5, pocket_len=2.2, axis="y")
    return _ground(m, True)


# ---------------------------------------------------------------------------
# 2. Canonical Reference Queries (C001–C016)
# ---------------------------------------------------------------------------
def build_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001", slug="Endministrator", name="Endministrator A & B (Arknights: Endfield)",
            search_terms=["endministrator"], allow_keywords=["casual"],
            direct_urls=[
                ("endfield_wiki_female", "https://endfield.wiki.gg/images/Endministrator_%28Female%29_Splash_Art.png?520827"),
                ("endfield_wiki_male", "https://endfield.wiki.gg/images/Endministrator_%28Male%29_Splash_Art.png?b5fff7"),
            ],
        ),
        CharacterRefQuery(
            code="C002", slug="Doctor", name="Doctor (Rhodes Island)",
            search_terms=["doctor"], allow_keywords=["halloween"], extra_deny=["endministrator"],
            wiki_titles=["File:Doctor.png", "File:Doctor's_Concept_Art.png"],
        ),
        CharacterRefQuery(
            code="C003", slug="Lappland", name="Lappland (The Decadenza / Default)",
            search_terms=["lappland", "lapland"], extra_deny=["unruly", "humbleness"],
            wiki_titles=["File:Lappland_the_Decadenza.png", "File:Lappland.png"],
        ),
        CharacterRefQuery(
            code="C004", slug="Texas", name="Texas (Default / Omertosa)",
            search_terms=["texas"], allow_keywords=["halloween"],
            wiki_titles=["File:Texas.png", "File:Texas_the_Omertosa.png"],
        ),
        CharacterRefQuery(
            code="C005", slug="Wisadel", name="Wis'adel (W)",
            search_terms=["wisadel"], extra_deny=["dali"],
            wiki_titles=["File:Wiš'adel.png", "File:W.png"],
        ),
        CharacterRefQuery(
            code="C006", slug="Exusiai", name="Exusiai (The New Covenant)",
            search_terms=["exusiai"], extra_deny=["legend seeker"],
            wiki_titles=["File:Exusiai_the_New_Covenant.png", "File:Exusiai.png"],
        ),
        CharacterRefQuery(
            code="C007", slug="Virtuosa", name="Virtuosa (Arturia Giallo)",
            search_terms=["virtuosa", "arturia giallo"], allow_keywords=["shoes"],
            extra_deny=["congregation", "ambience", "synesthesia"],
            wiki_titles=["File:Virtuosa.png", "File:Virtuosa_Elite_2.png"],
        ),
        CharacterRefQuery(
            code="C008", slug="Amiya", name="Amiya (Rhodes Island)",
            search_terms=["amiya"],
            wiki_titles=["File:Amiya.png", "File:Amiya's_Concept_Art_A.png"],
        ),
        CharacterRefQuery(
            code="C009", slug="SilverAsh_Pramanix", name="SilverAsh & Pramanix (Karlan Trade)",
            search_terms=["silverash", "pramanix"],
            wiki_titles=["File:SilverAsh.png", "File:Pramanix.png"],
        ),
        CharacterRefQuery(
            code="C010", slug="Logos", name="Logos (Banshee Lord)",
            search_terms=["logos"],
            wiki_titles=["File:Logos.png", "File:Logos_Elite_2.png"],
        ),
        CharacterRefQuery(
            code="C011", slug="Mlynar", name="Młynar (Kazimierz)",
            search_terms=["mlynar_wiki_only"],
            wiki_titles=["File:Młynar.png", "File:Młynar_Elite_2.png", "File:Młynar_operator_introduction.png"],
        ),
        CharacterRefQuery(
            code="C012", slug="Muelsyse", name="Muelsyse (Rhine Lab)",
            search_terms=["muelsyse"],
            wiki_titles=["File:Muelsyse.png", "File:Muelsyse_Elite_2.png"],
        ),
        CharacterRefQuery(
            code="C013", slug="Sui_Siblings", name="Shu, Ling & Dusk (Sui Siblings Hardware Kit)",
            search_terms=["shu", "ling", "dusk"], allow_keywords=["halloween"],
            wiki_titles=["File:Shu.png", "File:Ling.png", "File:Dusk.png"],
        ),
        CharacterRefQuery(
            code="C014", slug="Hoshiguma", name="Hoshiguma (LGD / The Breacher)",
            search_terms=["hoshiguma"],
            wiki_titles=["File:Hoshiguma.png", "File:Hoshiguma_Concept_Art.png"],
        ),
        CharacterRefQuery(
            code="C015", slug="Perlica_Yvonne", name="Perlica & Yvonne (Arknights: Endfield)",
            search_terms=["perlica", "yvonne"],
            direct_urls=[
                ("perlica_splash", "https://endfield.wiki.gg/images/Perlica_Splash_Art.png?88ef6c"),
                ("perlica_portrait", "https://endfield.wiki.gg/images/Perlica.png?20c157"),
                ("perlica_contract", "https://endfield.wiki.gg/images/Perlica_%28Employment_Contract%29.png?e8afd3"),
                ("yvonne_splash", "https://endfield.wiki.gg/images/Yvonne_Splash_Art.png?48b084"),
                ("yvonne_contract", "https://endfield.wiki.gg/images/Yvonne_%28Employment_Contract%29.png?c3b510"),
            ],
        ),
        CharacterRefQuery(
            code="C016", slug="Mizuki", name="Mizuki",
            search_terms=["mizuki"],
            wiki_titles=["File:Mizuki.png", "File:Mizuki_Elite_2.png"],
        ),
    ]


# ===========================================================================
# C001 — Endministrator A & B (Arknights: Endfield)
# ===========================================================================
def _c001_endfield_mask(with_rig: bool) -> mf.Manifold:
    # Sleek angular Endministrator tactical half-mask silhouette (X <= 0 half-contour)
    outer_L = np.array([
        [0.0, 26.0], [-22.0, 29.0], [-56.0, 26.5], [-79.0, 14.5],
        [-82.0, -4.0], [-66.0, -21.0], [-36.0, -23.5], [-16.0, -14.0],
        [-7.5, -24.0], [0.0, -28.0],
    ], dtype=np.float64)
    # Sharp tactical beveled diamond-almond eye aperture strictly centered at IPD=64mm (X=+32.0mm)!
    eye_R = np.array([
        [17.5, 2.5], [27.0, 11.0], [45.0, 9.5], [50.0, 0.5],
        [43.0, -7.5], [25.0, -6.5],
    ], dtype=np.float64)
    # Sculpted tactical brow armor slash ribs + dorsal nose bridge + temple hex sensor bosses
    brow_L = [(7.0, 15.0), (28.0, 21.5), (56.0, 18.0), (72.0, 9.0)]
    brow_R = [(7.0, 19.5), (29.0, 26.5), (59.0, 23.0), (75.0, 13.5)]
    brow = clip_flat_back_mm(build_sculpted_ribbon_mm(brow_L, brow_R, prof_baroque_keel(z_foot=3.8, z_peak_fn=7.4, sharpness=0.72), n_s=44, n_u=18, z_base=0.4, name="end_brow"))
    cheek_L = [(14.0, -11.5), (36.0, -16.0), (62.0, -12.5)]
    cheek_R = [(14.0, -8.0), (36.0, -12.0), (64.0, -8.5)]
    cheek = clip_flat_back_mm(build_sculpted_ribbon_mm(cheek_L, cheek_R, prof_baroque_keel(z_foot=3.8, z_peak_fn=6.8, sharpness=0.68), n_s=36, n_u=16, z_base=0.4, name="end_cheek"))
    nose_L = [(0.0, 22.0), (-6.2, 4.0), (-5.0, -14.0), (0.0, -24.0)]
    nose = clip_flat_back_mm(build_sculpted_ribbon_mm(nose_L, [(-x, y) for x, y in nose_L], prof_baroque_keel(z_foot=4.0, z_peak_fn=8.2, sharpness=0.76), n_s=44, n_u=18, z_base=0.4, name="end_nose"))
    crest = make_faceted_diamond_gem_mm(0.0, 15.5, 4.2, 6.4, z_base=3.0, z_girdle=6.4, z_apex=8.8)
    bolts = mirror_x_union(_hex_bolt(66.5, 2.0, 2.5, 3.0, 6.2))
    reliefs = [mirror_x_union(brow + cheek), nose, crest, bolts]
    bridges = [(-66.0, -2.0, 11.0, 2.8, 9.6, "y"), (66.0, -2.0, 11.0, 2.8, 9.6, "y")]
    return build_mannequin_fitted_mask_shell(
        outer_half_pts_L=outer_L,
        eye_cutout_R=eye_R,
        brow_and_relief_parts=reliefs,
        shell_thick_mm=4.8,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def _c001_endfield_hex_badge() -> mf.Manifold:
    # Multi-tier Endfield Industries hexagonal chest insignia with split-chevron diamond core
    outer = _reg_poly(6, 33.0, 36.0, phase_deg=90.0)
    plaque = _bev_poly(outer, z_thick=6.8, bevel=1.6, name="ef_hex_plaque")
    inner_bay = _offset_in(outer, 5.4)
    bay_top = _offset_in(outer, 4.2)
    bay_cut = make_prism_from_rings([inner_bay, bay_top, bay_top], [3.8, 6.9, 9.0], close_bot_pt=[0, 0, 3.8], close_top_pt=[0, 0, 9.0])
    body = plaque - bay_cut
    # Sculpted Endfield fractured wing-chevron C^2 ribbons + nested secondary frame ribs inside bay
    w1_L = [(3.5, 16.0), (14.5, 9.0), (21.0, 0.0), (14.5, -9.0), (3.5, -16.0)]
    w1_R = [(7.5, 19.0), (19.5, 11.5), (26.0, 0.0), (19.5, -11.5), (7.5, -19.0)]
    w2_L = [(9.0, 21.5), (19.0, 14.5), (24.5, 5.5)]
    w2_R = [(11.5, 24.0), (22.0, 16.5), (27.5, 6.5)]
    wings = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(w1_L, w1_R, prof_concave_fluted_band(z_foot=3.6, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8), n_s=64, n_u=24, z_base=2.8, name="ef_wing"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(w2_L, w2_R, prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.68), n_s=40, n_u=16, z_base=3.0, name="ef_wing_up"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm([(x, -y) for x, y in w2_L], [(x, -y) for x, y in w2_R], prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.68), n_s=40, n_u=16, z_base=3.0, name="ef_wing_dn"))
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 16.5, 8.6, 12.2, 5.0, 7.6, z_base=2.8, z_skirt=4.4, z_ridge=8.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.4, z_base=4.0, z_girdle=6.8, z_apex=9.4)
    rivs = union_all([make_domed_bead_mm(float(p[0]), float(p[1]), 2.1, 2.1, z_base=4.2, z_foot=6.6, z_peak=8.0, n_ang=24, n_rad=8) for p in _offset_in(outer, 2.7)])
    full = clip_flat_back(body + wings + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 16.0, 8.2), (0.0, -16.0, 8.2)])
    return _symmetrize_x(full)


def _c001_collar_lock_yoke() -> mf.Manifold:
    # Curved Endfield collar-lock tactical neck armor yoke with twin angled latch wings
    pts_L = np.array([
        [0.0, 21.0], [-22.0, 19.5], [-52.0, 13.0], [-74.0, 3.0],
        [-70.0, -13.0], [-44.0, -16.0], [-18.0, -13.0], [0.0, -18.0],
    ], dtype=np.float64)
    pts_full = np.vstack([pts_L, np.column_stack([-pts_L[-2:0:-1, 0], pts_L[-2:0:-1, 1]])])
    base = _bev_poly(_subdiv_poly(pts_full, 2.5), z_thick=5.6, bevel=1.5, name="ef_yoke_base")
    # Twin fluted armor ribs running across collar arch
    r_L = [(-66.0, -6.0), (-36.0, -6.5), (0.0, -4.0)]
    r_R = [(-64.0, 2.0), (-34.0, 4.0), (0.0, 8.0)]
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(r_L), mirror_loop_L_to_R(r_R), prof_concave_fluted_band(z_foot=4.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=6.0), n_s=72, n_u=22, z_base=0.4, name="ef_yoke_band"))
    # Central locking buckle boss & louver cuts
    boss = make_beveled_diamond_bezel_mm(0.0, 1.5, 14.5, 13.5, 10.5, 9.8, 5.5, 5.2, z_base=0.5, z_skirt=5.0, z_ridge=8.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 1.5, 5.4, 5.2, z_base=4.5, z_girdle=7.4, z_apex=9.8)
    bolts = mirror_x_union(_hex_bolt(32.0, 8.0, 2.2, 4.0, 7.0) + _hex_bolt(58.0, -2.5, 2.2, 4.0, 7.0))
    flat = clip_flat_back_mm(base + band + boss + gem + bolts)
    brs = [_clean_bridge(-48.0, -2.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(48.0, -2.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=155.0, bridges=None, max_edge_mm=2.1)


def _c001_cuff_armor_plate() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-34.0, -14.0], [34.0, -14.0], [42.0, -4.0], [42.0, 6.0], [30.0, 16.0], [-30.0, 16.0], [-42.0, 6.0], [-42.0, -4.0]]), 2.4)
    base = _bev_poly(outer, z_thick=5.4, bevel=1.3, name="ef_cuff")
    vents = union_all([_cbox(16.0, 2.6, 2.4, bevel=0.35, cx=0.0, cy=float(vy), z0=3.9) for vy in (-6.0, 0.0, 6.0)])
    bolts = mirror_x_union(_hex_bolt(26.0, 8.0, 2.1, 3.0, 6.0) + _hex_bolt(26.0, -7.0, 2.1, 3.0, 6.0))
    flat = clip_flat_back_mm((base - vents) + bolts)
    brs = [_clean_bridge(-28.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(28.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c001_spec() -> dict:
    return {
        "code": "C001", "slug": "Endministrator", "name": "Endministrator A & B (Arknights: Endfield)",
        "palette": ["#D8DCE2", "#22262E"],
        "plate_groups": [("main", "Endfield Silver/White Hero Hardware", "#D8DCE2", 1), ("accent", "Obsidian Tactical Buckles & Pulls", "#22262E", 2)],
        "notes": "Includes BOTH Rigged (H01a, +2 underside temple bridges) & Clean Display/Adhesive (H01b) mannequin-fitted IPD=64mm Endfield tactical eye-masks!",
        "parts": [
            {"id": "H01a", "slug": "Endfield_Tactical_EyeMask_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "expected_n_bridges": 2, "zone": "Face / Upper Mask", "mount": "2 hidden underside 11mm temple elastic bridges (IPD 64mm)", "plate_group": "accent", "builder": lambda: _c001_endfield_mask(True)},
            {"id": "H01b", "slug": "Endfield_Tactical_EyeMask_Clean", "qty": 1, "hero": True, "curved": True, "optional_clean": True, "symmetric": True, "zone": "Face / Upper Mask (Optional Clean)", "mount": "No rear bridges (spirit-gum / display variant)", "plate_group": "accent", "builder": lambda: _c001_endfield_mask(False)},
            {"id": "H02", "slug": "Endfield_Hex_Chest_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Coat Lapel", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c001_endfield_hex_badge},
            {"id": "H03", "slug": "Curved_Collar_Lock_Yoke", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck / Coat Collar", "mount": "2 pre-slotted 12mm underside collar strap bridges", "plate_group": "main", "builder": _c001_collar_lock_yoke},
            {"id": "P01", "slug": "Cobra_Webbing_Belt_Buckle", "qty": 2, "symmetric": True, "shared_utility": True, "zone": "Waist / Coat Straps", "mount": "Twin beveled 25mm webbing strap slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "cobra", z_thick=8.4, part="frame_onepiece")},
            {"id": "P02", "slug": "Curved_Cuff_Armor_Plate", "qty": 2, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Wrists / Sleeve Cuffs", "mount": "2 pre-slotted 12mm underside elastic cuff bridges", "plate_group": "main", "builder": _c001_cuff_armor_plate},
            {"id": "P03", "slug": "Industrial_Zip_Pulls", "qty": 4, "symmetric": True, "zone": "Jacket & Pocket Zippers", "mount": "Reinforced top keyring eyelet (Ø4.2mm)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(18.0, 38.0, style="zip_pull", z_thick=4.2)},
        ],
    }


# ===========================================================================
# C002 — Doctor (Rhodes Island)
# ===========================================================================
def _c002_doctor_visor_rim() -> mf.Manifold:
    # Curved hooded-visor tactical faceplate rim wrapping across brow & cheeks under Doctor's hood
    pts_L = np.array([
        [0.0, 28.0], [-36.0, 26.0], [-74.0, 17.0], [-82.0, 2.0],
        [-78.0, -18.0], [-60.0, -24.0], [-42.0, -12.0], [-56.0, -6.0],
        [-58.0, 7.0], [-28.0, 13.0], [0.0, 14.0],
    ], dtype=np.float64)
    # Build as solid arched visor hood carapace with recessed dark optical slit bay!
    outer_L = np.array([
        [0.0, 29.0], [-34.0, 27.5], [-72.0, 18.5], [-81.0, 3.0],
        [-76.0, -17.0], [-54.0, -24.0], [-24.0, -19.0], [0.0, -22.0],
    ], dtype=np.float64)
    outer_full = np.vstack([outer_L, np.column_stack([-outer_L[-2:0:-1, 0], outer_L[-2:0:-1, 1]])])
    base = _bev_poly(_subdiv_poly(outer_full, 2.4), z_thick=6.2, bevel=1.7, name="doc_visor_base")
    # Recessed visor slit bay (100% solid FDM painted gloss-black visor glass with glowing cyan rim bevel!)
    slit_L = np.array([[0.0, 10.5], [-56.0, 7.5], [-62.0, -7.5], [-38.0, -13.0], [0.0, -11.5]])
    slit_full = np.vstack([slit_L, np.column_stack([-slit_L[-2:0:-1, 0], slit_L[-2:0:-1, 1]])])
    slit_cut = _bev_poly(_subdiv_poly(slit_full, 2.4), z_thick=3.2, bevel=0.8, z_base=3.8, bot_bevel=0.0, name="doc_slit")
    # Raised angled brow cowl & glowing cyan optical sensor bar + cheek ear-comm lugs
    cowl_L = [(-66.0, 12.0), (-34.0, 19.5), (0.0, 21.0)]
    cowl_R = [(-63.0, 18.0), (-32.0, 25.5), (0.0, 27.0)]
    cowl = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(cowl_L), mirror_loop_L_to_R(cowl_R), prof_concave_fluted_band(z_foot=4.6, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.6), n_s=72, n_u=22, z_base=0.6, name="doc_cowl"))
    optic_bar = _cbox(74.0, 2.8, 2.2, bevel=0.45, cx=0.0, cy=-1.5, z0=3.2)
    lugs = mirror_x_union(_cbox(12.0, 20.0, 7.6, bevel=1.2, cx=68.0, cy=-2.0, z0=0.4) + _hex_bolt(68.0, 4.0, 2.3, 5.0, 8.6) + _hex_bolt(68.0, -8.0, 2.3, 5.0, 8.6))
    flat = clip_flat_back_mm((base - slit_cut) + cowl + optic_bar + lugs)
    brs = [_clean_bridge(-66.0, -2.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(66.0, -2.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=80.0, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def _c002_rhodes_chest_clasp() -> mf.Manifold:
    # Heavy chamfered Rhodes Island chest armor clasp with C^2 fluted shoulder rails & raised Oripathy diamond rook crest
    outer = np.array([
        [-38.0, -20.0], [38.0, -20.0], [44.0, -8.0], [44.0, 8.0],
        [38.0, 20.0], [-38.0, 20.0], [-44.0, 8.0], [-44.0, -8.0],
    ], dtype=np.float64)
    base = _bev_poly(outer, z_thick=7.4, bevel=1.6, name="doc_clasp_base")
    recess = _cbox(62.0, 26.0, 2.6, bevel=0.6, cx=0.0, cy=0.0, z0=5.4)
    # Sculpted C^2 fluted upper & lower tactical shoulder rails (real curved bevel geometry!)
    rail_L = [(-34.0, 14.2), (-18.0, 16.5), (0.0, 17.5)]
    rail_R = [(-34.0, 18.8), (-18.0, 19.6), (0.0, 20.0)]
    rail_top = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(rail_L), mirror_loop_L_to_R(rail_R), prof_concave_fluted_band(z_foot=5.0, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.6), n_s=64, n_u=20, z_base=2.0, name="doc_rail"))
    rails = rail_top + rail_top.mirror([0.0, 1.0, 0.0])
    # Central Rhodes diamond-island bezel & faceted chess-rook silhouette
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.0, 19.0, 14.0, 14.0, 9.0, 9.0, z_base=3.5, z_skirt=5.4, z_ridge=9.2, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.8, 8.8, z_base=4.5, z_girdle=7.6, z_apex=10.4)
    # Flanking interlocking clasp louver ribs & 4 domed titanium rivets
    ribs = mirror_x_union(union_all([_cbox(11.0, 3.2, 2.2, bevel=0.4, cx=24.0, cy=float(ry), z0=5.0) for ry in (-7.5, 0.0, 7.5)]))
    rivs = mirror_x_union(
        make_domed_bead_mm(36.0, 11.5, 2.5, 2.5, z_base=4.5, z_foot=7.2, z_peak=8.8, n_ang=24, n_rad=8)
        + make_domed_bead_mm(36.0, -11.5, 2.5, 2.5, z_base=4.5, z_foot=7.2, z_peak=8.8, n_ang=24, n_rad=8)
    )
    full = clip_flat_back((base - recess) + rails + bez + gem + ribs + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-24.0, 0.0, 8.2), (24.0, 0.0, 8.2)])
    return _ground(full, True)


def _c002_operator_id_holder() -> mf.Manifold:
    holder = make_tactical_id_card_holder(54.0, 86.0, orientation="vertical", bevel_style="hex_tech")
    bb = holder.bounding_box()
    # Sculpted C^2 fluted Rhodes header brow arch + domed titanium lanyard rivets + diamond crests!
    y_top = bb[4] - 6.8
    arch_L = [(-26.0, y_top - 3.6), (-14.0, y_top - 2.4), (0.0, y_top - 2.0)]
    arch_R = [(-26.0, y_top - 0.8), (-14.0, y_top + 0.6), (0.0, y_top + 1.0)]
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(arch_L), mirror_loop_L_to_R(arch_R), prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.62), n_s=64, n_u=20, z_base=2.5, name="doc_id_arch"))
    l_dia = make_faceted_diamond_gem_mm(-20.0, y_top, 3.6, 4.8, z_base=3.0, z_girdle=5.8, z_apex=7.6)
    r_dia = make_faceted_diamond_gem_mm(20.0, y_top, 3.6, 4.8, z_base=3.0, z_girdle=5.8, z_apex=7.6)
    rivs = mirror_x_union(
        make_domed_bead_mm(27.5, bb[4] - 11.0, 2.2, 2.2, z_base=3.5, z_foot=5.8, z_peak=7.2, n_ang=22, n_rad=7)
        + make_domed_bead_mm(27.5, bb[1] + 10.0, 2.2, 2.2, z_base=3.5, z_foot=5.8, z_peak=7.2, n_ang=22, n_rad=7)
    )
    return _ground(clip_flat_back(holder + arch + l_dia + r_dia + rivs, 0.0), True)


def _c002_sleeve_clamp_clip() -> mf.Manifold:
    body = _cbox(38.0, 20.0, 6.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    chan = _cbox(26.0, 10.0, 2.0, bevel=0.4, cx=0.0, cy=0.0, z0=4.8)
    ribs = union_all([_cbox(2.4, 8.6, 1.8, bevel=0.35, cx=float(rx), cy=0.0, z0=4.5) for rx in (-8.0, -2.7, 2.7, 8.0)])
    bolts = _hex_bolt(-15.0, 0.0, 2.0, 3.6, 6.6) + _hex_bolt(15.0, 0.0, 2.0, 3.6, 6.6)
    m = clip_flat_back((body - chan) + ribs + bolts, 0.0)
    m = apply_recessed_stitch_tunnel(m, 0.0, 0.0, bar_width=4.2, bar_thick=1.45, tunnel_w=2.8, tunnel_h=1.7, pocket_len=3.2, axis="x")
    return _ground(m, True)


def build_c002_spec() -> dict:
    return {
        "code": "C002", "slug": "Doctor", "name": "Doctor (Rhodes Island)",
        "palette": ["#3E8EC4", "#1F2430"],
        "plate_groups": [("main", "Rhodes Cyan-Steel Hardware", "#3E8EC4", 1), ("accent", "Tactical Dark Navy Chassis & Buckles", "#1F2430", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Hooded_Visor_Rim", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Face / Under-Hood Visor", "mount": "2 pre-slotted 12mm underside elastic strap bridges", "plate_group": "accent", "builder": _c002_doctor_visor_rim},
            {"id": "H02", "slug": "Rhodes_Chamfered_Chest_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Upper Chest / Coat Closure", "mount": "Rear 32mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c002_rhodes_chest_clasp},
            {"id": "H03", "slug": "Rhodes_Operator_ID_Holder", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Lanyard (CR80 54x86mm)", "mount": "Top beveled 16.5mm lanyard strap slot", "plate_group": "main", "builder": _c002_operator_id_holder},
            {"id": "P01", "slug": "Webbing_Cobra_Buckle_32mm", "qty": 2, "symmetric": True, "zone": "Coat Waist & Cross Straps", "mount": "Twin beveled 32mm webbing strap slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(32.0, "cobra", z_thick=8.8, part="frame_onepiece")},
            {"id": "P02", "slug": "Sleeve_Clamp_Clips", "qty": 4, "symmetric": True, "zone": "Forearms & Hood Drawstring", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent", "builder": _c002_sleeve_clamp_clip},
            {"id": "P03", "slug": "Rhodes_Lanyard_DogTag_Fob", "qty": 2, "symmetric": True, "zone": "Lanyard / Belt Charm", "mount": "Reinforced Ø4.4mm keyring eyelet", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(28.0, 50.0, style="dog_tag", z_thick=4.2)},
        ],
    }


# ===========================================================================
# C003 — Lappland (The Decadenza / Default)
# ===========================================================================
def _c003_wolf_pauldron_crest() -> mf.Manifold:
    # Curved Siracusan gothic wolf-crest shoulder ornament with sweeping acanthus mane blades!
    outer = _subdiv_poly(np.array([
        [0.0, 44.0], [-22.0, 34.0], [-46.0, 14.0], [-52.0, -14.0],
        [-34.0, -34.0], [0.0, -42.0], [34.0, -34.0], [52.0, -14.0],
        [46.0, 14.0], [22.0, 34.0],
    ], dtype=np.float64), 2.5)
    shield = _bev_poly(outer, z_thick=5.2, bevel=1.5, name="lap_shld")
    # Faceted howling wolf-head mask relief + swept pointed ears
    wolf_face = np.array([
        [0.0, 26.0], [-18.0, 14.0], [-14.0, -12.0], [-8.0, -28.0],
        [0.0, -34.0], [8.0, -28.0], [14.0, -12.0], [18.0, 14.0],
    ], dtype=np.float64)
    head = make_prism_from_rings([wolf_face, wolf_face * 0.90, wolf_face * 0.45], [2.0, 6.4, 11.4], close_bot_pt=[0, -4, 2.0], close_top_pt=[0, -6, 12.6])
    ear_r = _bev_poly(np.array([[7.0, 18.0], [22.0, 14.0], [28.0, 44.0], [11.0, 32.0]]), z_thick=10.4, bevel=1.4, z_base=1.5, peak_add=0.8)
    # 3 sweeping baroque acanthus mane blades per side (Lappland Decadenza collar/shoulder silhouette!)
    mane_parts = []
    for y0, x_tip, y_tip, zp in [(14.0, 56.0, 24.0, 9.2), (-2.0, 60.0, -6.0, 9.6), (-18.0, 48.0, -32.0, 8.8)]:
        mL = [(13.0, y0 + 5.5), (34.0, 0.5 * (y0 + y_tip) + 7.5), (x_tip, y_tip + 1.5)]
        mR = [(13.0, y0 - 4.5), (34.0, 0.5 * (y0 + y_tip) - 4.0), (x_tip, y_tip - 1.5)]
        mane_parts.append(clip_flat_back_mm(build_sculpted_ribbon_mm(mL, mR, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.2, z_peak_fn=zp), n_s=44, n_u=18, z_base=0.5, min_tip_w_mm=1.6, name="lap_mane")))
    eye_cut = mirror_x_union(_bev_poly(np.array([[4.5, 4.0], [15.5, 9.5], [13.5, 2.5], [5.5, 0.0]]), z_thick=4.0, bevel=0.5, z_base=7.6, bot_bevel=0.0))
    snout_gem = make_faceted_diamond_gem_mm(0.0, -24.0, 3.8, 4.6, z_base=6.0, z_girdle=9.8, z_apex=12.4)
    flat = clip_flat_back_mm((shield + head + snout_gem + mirror_x_union(ear_r + union_all(mane_parts))) - eye_cut)
    brs = [_clean_bridge(-30.0, -6.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(30.0, -6.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=72.0, r_vert=122.0, bridges=None, max_edge_mm=2.1)


def _c003_saluzzo_chest_brooch() -> mf.Manifold:
    # Ornate gothic Siracusan family chest brooch with continuous C^2 filigree scrolls & faceted crimson diamond
    outer_ring = _reg_poly(48, 28.0, 34.0)
    inner_ring = _reg_poly(48, 21.0, 26.5)
    frame = make_beveled_frame_ring(outer_ring, 0.5 * (outer_ring + inner_ring), inner_ring, z_base=0.0, z_outer_lip=2.4, z_ridge=6.8, z_inner_lip=2.4, name="sal_frame")
    back_disc = _bev_poly(_reg_poly(40, 23.0, 28.5), z_thick=4.2, bevel=0.6, name="sal_back")
    # Swept gothic acanthus side scrolls
    sc_L = [(16.0, 26.0), (36.0, 16.0), (42.0, 0.0), (34.0, -18.0), (14.0, -32.0)]
    sc_R = [(12.0, 22.0), (28.0, 12.0), (33.0, 0.0), (26.0, -14.0), (10.0, -28.0)]
    scroll = clip_flat_back_mm(build_sculpted_ribbon_mm(sc_L, sc_R, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.64), n_s=64, n_u=22, z_base=-0.5, name="sal_scroll"))
    # Top & bottom gothic dagger finials + central faceted bezel & crimson gem
    fin = make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 44.0, 44.0, 7.2, 8.4, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 21.0, 11.8, 15.6, 7.6, 10.6, z_base=0.0, z_skirt=3.6, z_ridge=9.8, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 10.4, z_base=4.2, z_girdle=8.0, z_apex=11.8)
    beads = union_all([make_domed_bead_mm(24.5 * math.cos(math.radians(a)), 30.2 * math.sin(math.radians(a)), 2.2, 2.2, z_base=2.0, z_foot=6.2, z_peak=8.0, n_ang=18, n_rad=6) for a in range(0, 360, 45)])
    eye_bot = make_jump_ring_eyelet(0.0, -45.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.7)
    full = clip_flat_back(frame + back_disc + mirror_x_union(scroll) + fin + bez + gem + beads + eye_bot, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 15.0, 8.2), (0.0, -15.0, 8.2)])
    return _ground(full, True)


def _c003_sword_belt_buckle() -> mf.Manifold:
    # Heavy gothic filigree sword-belt buckle (96 x 62 mm) with sculpted C^2 fluted baroque arches & dagger tongue
    outer = np.array([
        [-38.0, -28.0], [38.0, -28.0], [46.0, -14.0], [46.0, 14.0],
        [38.0, 28.0], [-38.0, 28.0], [-46.0, 14.0], [-46.0, -14.0],
    ], dtype=np.float64)
    frame = _ring_frame_poly(outer, 11.5, 0.0, 3.0, 9.0, "lap_buck_f")
    # Continuous C^2 concave-fluted baroque molding arches along top/bottom rails & sweeping side volutes!
    top_L = [(-36.0, 20.0), (-18.0, 22.0), (0.0, 24.5)]
    top_R = [(-36.0, 27.5), (-18.0, 29.5), (0.0, 31.5)]
    arch_t = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(top_L), mirror_loop_L_to_R(top_R), prof_concave_fluted_band(z_foot=5.4, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.8), n_s=64, n_u=22, z_base=2.0, name="lap_arch_t"))
    arches = arch_t + arch_t.mirror([0.0, 1.0, 0.0])
    side_L = [(37.0, 18.0), (44.0, 10.0), (47.5, 0.0), (44.0, -10.0), (37.0, -18.0)]
    side_R = [(34.0, 14.0), (38.5, 7.5), (41.0, 0.0), (38.5, -7.5), (34.0, -14.0)]
    side_scrolls = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(side_L, side_R, prof_baroque_keel(z_foot=5.4, z_peak_fn=10.2, sharpness=0.66), n_s=48, n_u=18, z_base=2.0, name="lap_side_sc")))
    # Center vertical crossbar + sculpted gothic dagger tongue
    cbar = _cbox(11.0, 52.0, 8.6, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    tongue_L = [(0.0, 26.0), (-4.6, 8.0), (-2.8, -26.0)]
    tongue = clip_flat_back_mm(build_sculpted_ribbon_mm(tongue_L, [(-x, y) for x, y in tongue_L], prof_baroque_keel(z_foot=4.8, z_peak_fn=11.0, sharpness=0.72), n_s=56, n_u=22, z_base=0.5, name="lap_tongue"))
    # Corner gothic acanthus spikes + 8 domed baroque border pearls + central crimson diamond!
    sp = mirror_x_union(union_all([
        make_orthogonal_4pt_star_mm(39.0, sy * 22.0, 8.5, 8.5, 8.5, 3.2, 3.2, z_base=0.0, z_skirt=3.0, z_valley=6.8, z_apex=9.8)
        for sy in (-1.0, 1.0)
    ]))
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 2.5, 2.5, z_base=5.0, z_foot=8.8, z_peak=10.8, n_ang=22, n_rad=8)
        for px, py in [(22.0, 24.5), (22.0, -24.5), (42.5, 9.0), (42.5, -9.0)]
    ]))
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 9.2, z_base=5.0, z_girdle=8.8, z_apex=11.8)
    # Frame + center crossbar already forms twin crisp beveled 29 x 33 mm belt strap slots!
    full = clip_flat_back(frame + arches + side_scrolls + cbar + tongue + sp + pearls + ctr_gem, 0.0)
    return _symmetrize_x(full)


def _c003_boot_buckle() -> mf.Manifold:
    outer = np.array([[-18.0, -15.0], [18.0, -15.0], [22.0, 0.0], [18.0, 15.0], [-18.0, 15.0], [-22.0, 0.0]], dtype=np.float64)
    frame = _ring_frame_poly(outer, 6.0, 0.0, 2.2, 6.8, "lap_boot_f")
    bar = _cbox(5.6, 26.0, 6.2, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
    studs = mirror_x_union(make_faceted_diamond_gem_mm(18.0, 0.0, 3.4, 4.4, z_base=2.0, z_girdle=5.8, z_apex=7.6))
    rivs = mirror_x_union(
        make_domed_bead_mm(15.5, 11.8, 1.9, 1.9, z_base=3.0, z_foot=5.8, z_peak=7.4, n_ang=16, n_rad=5)
        + make_domed_bead_mm(15.5, -11.8, 1.9, 1.9, z_base=3.0, z_foot=5.8, z_peak=7.4, n_ang=16, n_rad=5)
    )
    return _ground(clip_flat_back(frame + bar + studs + rivs, 0.0), True)


def build_c003_spec() -> dict:
    return {
        "code": "C003", "slug": "Lappland", "name": "Lappland (The Decadenza / Default)",
        "palette": ["#C8CFD9", "#8E1E2C"],
        "plate_groups": [("main", "Siracusan Silver Gothic Hardware", "#C8CFD9", 1), ("accent", "Crimson Gems & Chain Accents", "#8E1E2C", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_WolfCrest_Shoulder_Pauldron", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shoulders / Cape Pauldrons", "mount": "2 pre-slotted 12mm underside shoulder strap bridges", "plate_group": "main", "builder": _c003_wolf_pauldron_crest},
            {"id": "H02", "slug": "Saluzzo_Gothic_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Upper Chest / Cravat", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c003_saluzzo_chest_brooch},
            {"id": "H03", "slug": "SwordBelt_Filigree_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist / Heavy Sword Belt", "mount": "Twin beveled 34mm belt pass-through slots", "plate_group": "main", "builder": _c003_sword_belt_buckle},
            {"id": "P01", "slug": "Siracusan_Waist_Chain_Links", "qty": 8, "symmetric": True, "zone": "Waist Decorative Chain", "mount": "Interlocking open gothic link profile", "plate_group": "accent", "builder": lambda: _make_gothic_chain_link(36.0, 19.0, 6.0, "oval")},
            {"id": "P02", "slug": "Gothic_Lapel_Studs", "qty": 6, "symmetric": True, "zone": "Coat Lapels & Collar", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(18.0, 22.0, 5.4, "oct_gem")},
            {"id": "P03", "slug": "Gothic_Boot_Buckles", "qty": 2, "symmetric": True, "zone": "Combat Boot Straps", "mount": "Open double-slot 20mm boot strap frame", "plate_group": "main", "builder": _c003_boot_buckle},
        ],
    }


# ===========================================================================
# C004 — Texas (Default / Omertosa)
# ===========================================================================
def _c004_penguin_lapel_crest() -> mf.Manifold:
    # Sleek WIDE HORIZONTAL aerodynamic Penguin Logistics / Omertosa triple-wing lapel insignia (104 x 50 x 9.6 mm)
    lozenge = np.array([
        [0.0, 23.0], [-18.0, 16.0], [-28.0, 0.0], [-18.0, -16.0],
        [0.0, -23.0], [18.0, -16.0], [28.0, 0.0], [18.0, 16.0],
    ], dtype=np.float64)
    base = _bev_poly(lozenge, z_thick=6.0, bevel=1.4, name="tex_loz")
    # 3 wide razor-swept horizontal aerodynamic speed-wing blades per side (distinct horizontal silhouette!)
    w1_L = [(14.0, 15.0), (34.0, 18.0), (52.0, 11.0)]
    w1_R = [(14.0, 8.0), (33.0, 10.5), (47.0, 5.5)]
    w2_L = [(16.0, 5.0), (36.0, 5.5), (50.0, -1.5)]
    w2_R = [(15.0, -2.0), (33.0, -1.5), (45.0, -6.5)]
    w3_L = [(14.0, -5.0), (30.0, -7.0), (41.0, -13.0)]
    w3_R = [(12.0, -11.5), (26.0, -13.0), (35.0, -17.5)]
    wings = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(w1_L, w1_R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.8), n_s=48, n_u=18, z_base=-0.4, min_tip_w_mm=1.6))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(w2_L, w2_R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.4), n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(w3_L, w3_R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=6.8), n_s=40, n_u=16, z_base=-0.4, min_tip_w_mm=1.6))
    )
    # Horizontal tactical chevron rail + compact split-diamond Omertosa core + domed titanium rivets
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 14.0, 10.8, 10.0, 6.2, 5.8, z_base=0.0, z_skirt=3.6, z_ridge=8.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.1, 5.7, z_base=4.0, z_girdle=7.4, z_apex=10.2)
    rivs = mirror_x_union(
        make_domed_bead_mm(20.0, 10.0, 2.2, 2.2, z_base=3.5, z_foot=6.2, z_peak=7.8, n_ang=22, n_rad=7)
        + make_domed_bead_mm(20.0, -10.0, 2.2, 2.2, z_base=3.5, z_foot=6.2, z_peak=7.8, n_ang=22, n_rad=7)
    )
    full = clip_flat_back(base + wings + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _symmetrize_x(full)


def _c004_curved_shoulder_strap_buckle() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-38.0, -18.0], [38.0, -18.0], [45.0, -6.0], [45.0, 6.0], [38.0, 18.0], [-38.0, 18.0], [-45.0, 6.0], [-45.0, -6.0]]), 2.4)
    plate = _bev_poly(outer, z_thick=6.4, bevel=1.4, name="tex_sh_plt")
    # Raised angled chevron locking tongue across center + twin beveled strap slots
    chev_L = [(-22.0, -10.0), (0.0, 10.0)]
    chev_R = [(-16.0, -14.0), (0.0, 2.0)]
    chev = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(chev_L), mirror_loop_L_to_R(chev_R), prof_baroque_keel(z_foot=4.5, z_peak_fn=8.4, sharpness=0.72), n_s=48, n_u=18, z_base=1.0))
    sl_L = _bev_slot(6.4, 24.0, 0.0, 7.0, flare=0.75, cx=-31.0, cy=0.0)
    sl_R = _bev_slot(6.4, 24.0, 0.0, 7.0, flare=0.75, cx=31.0, cy=0.0)
    bolts = mirror_x_union(_hex_bolt(20.0, 11.5, 2.0, 4.0, 7.0) + _hex_bolt(20.0, -11.5, 2.0, 4.0, 7.0))
    flat = clip_flat_back_mm((plate + chev + bolts) - (sl_L + sl_R))
    brs = [_clean_bridge(-18.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(18.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=135.0, bridges=None, max_edge_mm=2.1)


def _c004_geometric_tie_clip() -> mf.Manifold:
    # Sleek architectural C^2 concave-fluted tie-clip & collar bar (72 x 16 x 8.8 mm) with speed-grooves & Omertosa finial
    pts = np.array([[-36.0, -6.2], [28.0, -8.0], [36.0, 0.0], [28.0, 8.0], [-36.0, 6.2]], dtype=np.float64)
    bar = _bev_poly(pts, z_thick=5.8, bevel=1.2, name="tex_tiebar")
    # Sculpted continuous C^2 concave-fluted upper crown ribbon running the full bar length!
    bL = [(-33.0, -4.8), (-10.0, -5.6), (12.0, -6.2), (26.0, -5.4)]
    bR = [(-33.0, 4.8), (-10.0, 5.6), (12.0, 6.2), (26.0, 5.4)]
    flute_top = clip_flat_back_mm(build_sculpted_ribbon_mm(bL, bR, prof_concave_fluted_band(z_foot=4.2, z_rim_in=7.2, z_rim_out=7.2, z_floor=5.6), n_s=64, n_u=24, z_base=1.5, name="tex_tie_flute"))
    # 3 diagonal precision milled speed-grooves + raised faceted diamond finial + domed end rivet
    grooves = union_all([
        _cbox(2.2, 22.0, 2.0, bevel=0.35, cx=0.0, cy=0.0, z0=5.8).rotate([0, 0, -28.0]).translate([gx, 0.0, 0.0])
        for gx in (-18.0, -10.0, -2.0)
    ])
    fin = make_beveled_diamond_bezel_mm(20.0, 0.0, 7.8, 5.8, 5.4, 4.0, 3.0, 2.2, z_base=2.0, z_skirt=5.2, z_ridge=8.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(20.0, 0.0, 3.0, 2.2, z_base=4.2, z_girdle=7.0, z_apex=8.8)
    end_riv = make_domed_bead_mm(-28.0, 0.0, 2.8, 2.8, z_base=3.5, z_foot=6.2, z_peak=7.8, n_ang=24, n_rad=8)
    full = clip_flat_back(((bar + flute_top) - grooves) + fin + gem + end_riv, 0.0)
    # Recessed Z=0 tie-pin / collar-clip bar channel + Ø6.2mm magnet pocket
    full = apply_brooch_pin_channel(full, cx=-4.0, cy=0.0, length=46.0, width=5.6, depth=1.9)
    full = apply_magnet_pocket(full, cx=20.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(full, True)


def _c004_omertosa_belt_plate() -> mf.Manifold:
    outer = np.array([[-24.0, -16.0], [24.0, -16.0], [30.0, 0.0], [24.0, 16.0], [-24.0, 16.0], [-30.0, 0.0]])
    body = _bev_poly(outer, z_thick=6.4, bevel=1.3, name="tex_belt_p")
    bay = _cbox(34.0, 18.0, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=5.0)
    dia = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 6.2, z_base=3.0, z_girdle=6.4, z_apex=8.8)
    rivs = mirror_x_union(make_domed_bead_mm(20.0, 0.0, 2.6, 2.6, z_base=3.5, z_foot=6.2, z_peak=8.0, n_ang=22, n_rad=7))
    m = clip_flat_back((body - bay) + dia + rivs, 0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(-15.0, 0.0, 8.2), (15.0, 0.0, 8.2)])
    return _symmetrize_x(m)


def build_c004_spec() -> dict:
    return {
        "code": "C004", "slug": "Texas", "name": "Texas (Default / Omertosa)",
        "palette": ["#D0D5DD", "#1E222B"],
        "plate_groups": [("main", "Brushed Steel Hardware & Crest", "#D0D5DD", 1), ("accent", "Omertosa Onyx Buckles & Keepers", "#1E222B", 2)],
        "parts": [
            {"id": "H01", "slug": "Penguin_Siracusa_Lapel_Crest", "qty": 1, "hero": True, "symmetric": True, "zone": "Coat Lapel / Chest", "mount": "Rear 28mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c004_penguin_lapel_crest},
            {"id": "H02", "slug": "Curved_Armored_Shoulder_Buckle", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shoulder Harness Straps", "mount": "Twin 24mm strap slots + 2 underside 12mm elastic bridges", "plate_group": "accent", "builder": _c004_curved_shoulder_strap_buckle},
            {"id": "H03", "slug": "Geometric_TieClip_CollarBar", "qty": 1, "hero": True, "symmetric": False, "zone": "Shirt Tie / Collar Bar", "mount": "Rear 46mm bar-clip channel + Ø6x2mm magnet pocket", "plate_group": "main", "builder": _c004_geometric_tie_clip},
            {"id": "P01", "slug": "Tactical_Jacket_Hex_Buckle", "qty": 2, "symmetric": True, "zone": "Coat Waist & Cross Belts", "mount": "Twin beveled 25mm webbing strap slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "hex_clasp", z_thick=8.2, part="frame_onepiece")},
            {"id": "P02", "slug": "Tactical_Strap_Keepers", "qty": 4, "symmetric": True, "zone": "Belt & Coat Straps", "mount": "25mm webbing pass-through tunnel", "plate_group": "accent", "builder": lambda: _make_webbing_keeper(25.0, 15.0, 9.4, "tactical")},
            {"id": "P03", "slug": "Geometric_Cuff_Clasps", "qty": 2, "symmetric": True, "zone": "Jacket Sleeve Cuffs", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "main", "builder": lambda: _make_cuff_clasp(40.0, 20.0, 5.4, "tech")},
            {"id": "P04", "slug": "Omertosa_Waist_Belt_Plates", "qty": 2, "symmetric": True, "zone": "Coat Waist Belt Trim", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c004_omertosa_belt_plate},
        ],
    }


# ===========================================================================
# C005 — Wis'adel (W)
# ===========================================================================
def _c005_detonator_belt_fob() -> mf.Manifold:
    # Sculpted tactical remote detonator clacker fob (64 x 88 x 15 mm) with trigger guard & switches!
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            pts = [
                (-24.0, -40.0), (24.0, -40.0), (32.0, -30.0), (32.0, 24.0),
                (22.0, 36.0), (-22.0, 36.0), (-32.0, 24.0), (-32.0, -30.0),
            ]
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=11.0)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - 11.0) < 0.05), length=1.8)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.55)
        except Exception:
            pass
    chassis = build123d_to_manifold(bp, name="w_det_chassis")
    # Recessed switch panel bay + revolved knurled rotary dials + collared crimson firing dome + C^2 ergonomic trigger guards!
    bay = _cbox(44.0, 32.0, 3.0, bevel=0.6, cx=0.0, cy=4.0, z0=8.8)
    # Stepped revolved rotary arming dials with domed indicator caps (real curved surface normals!)
    dial_prof = np.array([[0.0, 8.2], [6.6, 8.2], [6.6, 10.6], [5.8, 11.4], [5.8, 12.6], [4.6, 13.4], [0.0, 13.4]], dtype=np.float64)
    dial_unit = (
        mf.Manifold.revolve(mf.CrossSection([_ccw(dial_prof)]), circular_segments=44).translate([13.0, 12.0, 0.0])
        + make_domed_bead_mm(13.0, 12.0, 3.2, 3.2, z_base=11.5, z_foot=13.2, z_peak=14.6, n_ang=24, n_rad=8)
        + _cbox(2.0, 9.6, 1.6, bevel=0.3, cx=13.0, cy=12.0, z0=12.2)
    )
    dials = mirror_x_union(dial_unit)
    # High-res collared crimson firing dome button
    btn_collar_prof = np.array([[0.0, 8.0], [10.4, 8.0], [10.4, 11.4], [9.2, 12.4], [0.0, 12.4]], dtype=np.float64)
    fire_btn = (
        mf.Manifold.revolve(mf.CrossSection([_ccw(btn_collar_prof)]), circular_segments=48).translate([0.0, -4.0, 0.0])
        + make_domed_bead_mm(0.0, -4.0, 8.6, 8.6, z_base=9.0, z_foot=12.0, z_peak=15.4, n_ang=36, n_rad=12)
    )
    # Sculpted C^2 contoured ergonomic armored side guard arches framing the switch bay!
    gL = [(22.0, -14.0), (25.5, -2.0), (26.5, 10.0), (22.0, 21.0)]
    gR = [(27.5, -14.0), (30.5, -2.0), (31.0, 10.0), (27.5, 21.0)]
    rails = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(gL, gR, prof_concave_fluted_band(z_foot=9.2, z_rim_in=14.2, z_rim_out=14.6, z_floor=12.2), n_s=52, n_u=20, z_base=6.0, name="w_guard")))
    # 3 curved C^2 sculpted lower ergonomic finger-grip bolster ribs
    grip_parts = []
    for gy in (-20.0, -26.8, -33.6):
        rL = [(-21.0, gy - 1.9), (0.0, gy - 2.6), (21.0, gy - 1.9)]
        rR = [(-21.0, gy + 1.9), (0.0, gy + 1.2), (21.0, gy + 1.9)]
        grip_parts.append(clip_flat_back_mm(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(z_foot=9.6, z_peak_fn=12.6, sharpness=0.66), n_s=44, n_u=16, z_base=7.0, name="w_grip")))
    grip_ribs = union_all(grip_parts)
    # Heavy top keyring shackle loop + 4 domed armored corner bolts
    shackle = make_jump_ring_eyelet(0.0, 41.0, outer_r=8.6, hole_r=4.2, z_base=0.0, z_top=9.0, bevel=1.1, n_seg=48)
    bolts = mirror_x_union(
        make_domed_bead_mm(24.0, 24.5, 2.8, 2.8, z_base=8.0, z_foot=10.8, z_peak=12.8, n_ang=24, n_rad=8)
        + make_domed_bead_mm(24.0, -33.5, 2.8, 2.8, z_base=8.0, z_foot=10.8, z_peak=12.8, n_ang=24, n_rad=8)
    )
    full = clip_flat_back((chassis - bay) + dials + fire_btn + rails + grip_ribs + shackle + bolts, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, -8.0), brooch_len=32.0, magnets_xy=[(-14.0, 14.0, 8.2), (14.0, 14.0, 8.2)])
    return _symmetrize_x(full)


def _c005_redcross_hairpin() -> mf.Manifold:
    # Sharp iconic W / Wis'adel crimson X-crosshair sculpted C^2 blade hair ornament (50 x 50 x 9.4 mm)
    aL = [(-31.0, 0.0), (-16.0, -5.8), (0.0, -6.4), (16.0, -5.8), (31.0, 0.0)]
    aR = [(-31.0, 0.0), (-16.0, 5.8), (0.0, 6.4), (16.0, 5.8), (31.0, 0.0)]
    arm_h = clip_flat_back_mm(build_sculpted_ribbon_mm(aL, aR, prof_baroque_keel(z_foot=2.2, z_peak_fn=7.2, sharpness=0.72), n_s=64, n_u=22, z_base=-0.4, min_tip_w_mm=2.2, name="w_cross_arm"))
    cross_x = arm_h.rotate([0, 0, 45.0]) + arm_h.rotate([0, 0, -45.0])
    # Secondary inner beveled octagon frame & central faceted diamond bezel + 4 domed tactical rivets
    frame = _ring_frame_poly(_reg_poly(8, 17.5, 17.5, 22.5), 4.4, 0.0, 2.4, 6.8, "w_cross_f")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 11.5, 8.0, 8.0, 4.6, 4.6, z_base=0.0, z_skirt=3.4, z_ridge=8.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=4.0, z_girdle=6.8, z_apex=9.4)
    rivs = union_all([make_domed_bead_mm(20.0 * math.cos(math.radians(a)), 20.0 * math.sin(math.radians(a)), 2.3, 2.3, z_base=3.0, z_foot=6.2, z_peak=7.8, n_ang=22, n_rad=7) for a in (45.0, 135.0, 225.0, 315.0)])
    full = clip_flat_back(cross_x + frame + bez + gem + rivs, 0.0)
    full = _hair_clip_tunnel(full, 0.0, 0.0, wide=True)
    return _ground(full, True)


def _c005_combat_harness_plate() -> mf.Manifold:
    outer = _subdiv_poly(np.array([
        [-44.0, -24.0], [44.0, -24.0], [54.0, -10.0], [54.0, 10.0],
        [44.0, 24.0], [-44.0, 24.0], [-54.0, 10.0], [-54.0, -10.0],
    ], dtype=np.float64), 2.5)
    plate = _bev_poly(outer, z_thick=6.6, bevel=1.6, name="w_harn_plt")
    # Recessed caution-chevron bay + central heavy cross-latch boss
    bay = _cbox(52.0, 28.0, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=5.0)
    boss = make_orthogonal_4pt_star_mm(0.0, 0.0, 22.0, 14.0, 14.0, 6.5, 5.5, z_base=3.0, z_skirt=5.4, z_valley=7.6, z_apex=9.8, rot_deg=45.0)
    sl_L = _bev_slot(6.8, 30.0, 0.0, 7.2, flare=0.8, cx=-38.0, cy=0.0)
    sl_R = _bev_slot(6.8, 30.0, 0.0, 7.2, flare=0.8, cx=38.0, cy=0.0)
    bolts = mirror_x_union(_hex_bolt(25.0, 16.0, 2.2, 4.0, 7.2) + _hex_bolt(25.0, -16.0, 2.2, 4.0, 7.2))
    flat = clip_flat_back_mm((plate - bay - sl_L - sl_R) + boss + bolts)
    brs = [_clean_bridge(-24.0, 0.0, 14.0, 3.0, 10.5, "y"), _clean_bridge(24.0, 0.0, 14.0, 3.0, 10.5, "y")]
    return _symmetrize_x(apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=105.0, r_vert=175.0, bridges=None, max_edge_mm=2.2))


def build_c005_spec() -> dict:
    return {
        "code": "C005", "slug": "Wisadel", "name": "Wis'adel (W)",
        "palette": ["#B8222E", "#23262E"],
        "plate_groups": [("main", "Crimson Cross & Trigger Accents", "#B8222E", 1), ("accent", "Gunmetal Tactical Detonator & Harness", "#23262E", 2)],
        "flagged": [
            {"name": "Curved Sarkaz Horns", "print_qty": 2, "reason": "Organic curved segmented Sarkaz devil horns with fine bone ridges — flagged for manual sculpt / EVA foam rather than geometric approximation (0 Tripo).", "crop_frac": (0.18, 0.02, 0.82, 0.34)},
        ],
        "parts": [
            {"id": "H01", "slug": "Tactical_Detonator_Belt_Fob", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Belt Clacker Prop", "mount": "Rear 32mm brooch bay + twin Ø8x2mm magnets + top shackle", "plate_group": "accent", "builder": _c005_detonator_belt_fob},
            {"id": "H02", "slug": "RedCross_Geometric_Hairpin", "qty": 2, "hero": True, "symmetric": True, "zone": "Wig / Hair Clips", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c005_redcross_hairpin},
            {"id": "H03", "slug": "Curved_Combat_Harness_Buckle", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Chest / Waist Combat Harness", "mount": "Twin 30mm strap slots + 2 underside 14mm harness bridges", "plate_group": "accent", "builder": _c005_combat_harness_plate},
            {"id": "P01", "slug": "Grenade_Pin_Charms", "qty": 4, "symmetric": True, "zone": "Belt & Harness Dangles", "mount": "Integrated chamfered tactical pull-ring", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(30.0, 56.0, style="grenade_pin", z_thick=4.6)},
            {"id": "P02", "slug": "Combat_Zip_Pulls", "qty": 4, "symmetric": True, "zone": "Tactical Jacket Zippers", "mount": "Reinforced top keyring eyelet", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(20.0, 42.0, style="zip_pull", z_thick=4.4)},
            {"id": "P03", "slug": "Sarkaz_Collar_Studs", "qty": 4, "symmetric": True, "zone": "Choker & Collar Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main", "builder": lambda: _make_faceted_stud(16.0, 16.0, 5.8, "pyramid_spike")},
        ],
    }


# ===========================================================================
# C006 — Exusiai (The New Covenant)
# ===========================================================================
def _c006_sankta_halo() -> mf.Manifold:
    # Exusiai radiant geometric Sankta halo (158 mm canonical head-crown scale, <= 224mm!) with cathedral rays & covenant cross!
    R = 78.0
    extra = [
        # Radiant 4-point Covenant cross crowning the top (+Y) of the halo!
        make_orthogonal_4pt_star_mm(0.0, 0.88 * R, 12.0, 16.0, 13.0, 4.0, 4.0, z_base=0.0, z_skirt=2.4, z_valley=4.8, z_apex=6.8),
        # 4 diagonal faceted Sankta prism nodes bridging inner & middle halo rings
        *[
            make_faceted_diamond_gem_mm(0.70 * R * math.cos(math.radians(a)), 0.70 * R * math.sin(math.radians(a)), 6.4, 6.4, z_base=0.0, z_girdle=4.8, z_apex=6.8, rot_deg=a)
            for a in (45.0, 135.0, 225.0, 315.0)
        ],
        # Diagonal bridging bars anchoring the diagonal prism nodes cleanly
        *[
            _bev_bar((0.50 * R * math.cos(math.radians(a)), 0.50 * R * math.sin(math.radians(a))), (0.88 * R * math.cos(math.radians(a)), 0.88 * R * math.sin(math.radians(a))), width=4.4, z_thick=4.8, bevel=0.75)
            for a in (45.0, 135.0, 225.0, 315.0)
        ],
    ]
    return build_floating_halo_rig(outer_dia_mm=158.0, style="sankta_halo", z_thick=5.0, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extra)


def _c006_covenant_shoulder_crest() -> mf.Manifold:
    # Curved Covenant white-and-gold shoulder armor crest plate (102 x 66 mm) seen in DokiDoki-SR ref!
    outer = _subdiv_poly(np.array([
        [0.0, 33.0], [-36.0, 26.0], [-51.0, 6.0], [-44.0, -24.0],
        [-22.0, -32.0], [0.0, -26.0], [22.0, -32.0], [44.0, -24.0],
        [51.0, 6.0], [36.0, 26.0],
    ], dtype=np.float64), 2.5)
    plate = _bev_poly(outer, z_thick=6.2, bevel=1.6, name="exu_shld")
    cross = make_orthogonal_4pt_star_mm(0.0, 2.0, 22.0, 24.0, 22.0, 6.4, 6.4, z_base=3.0, z_skirt=5.8, z_valley=7.6, z_apex=10.2)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.2, 6.2, z_base=5.0, z_girdle=8.4, z_apex=11.0)
    bolts = mirror_x_union(_hex_bolt(34.0, 14.0, 2.4, 4.0, 7.2) + _hex_bolt(32.0, -16.0, 2.4, 4.0, 7.2))
    flat = clip_flat_back_mm(plate + cross + gem + bolts)
    brs = [_clean_bridge(-30.0, 0.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(30.0, 0.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=74.0, r_vert=122.0, bridges=None, max_edge_mm=2.1)


def _c006_covenant_boot_plate() -> mf.Manifold:
    outer = np.array([[-26.0, -16.0], [26.0, -16.0], [32.0, 0.0], [24.0, 16.0], [-24.0, 16.0], [-32.0, 0.0]])
    body = _bev_poly(outer, z_thick=6.2, bevel=1.3, name="exu_boot")
    slot = _bev_slot(22.0, 5.6, 0.0, 6.8, flare=0.8, cx=0.0, cy=-7.5)
    cross = make_orthogonal_4pt_star_mm(0.0, 5.5, 11.0, 7.5, 7.5, 3.0, 2.8, z_base=3.0, z_skirt=5.6, z_valley=6.8, z_apex=8.2)
    bolts = mirror_x_union(_hex_bolt(20.0, 5.5, 2.0, 4.0, 6.8))
    return _ground(clip_flat_back((body - slot) + cross + bolts, 0.0), True)


def _c006_covenant_ribbon_finial() -> mf.Manifold:
    # Iconic Exusiai the New Covenant feathered-sword coat ribbon tip (40 x 96 x 7.8 mm, seen in DokiDoki-SR ref!)
    # Sculpted blunt con-safe diamond blade + fluted crossguard wings + top ribbon-clamp collar!
    bL = [(0.0, -48.0), (-8.5, -24.0), (-11.0, 10.0), (-7.0, 34.0)]
    bR = [(0.0, -48.0), (8.5, -24.0), (11.0, 10.0), (7.0, 34.0)]
    blade = clip_flat_back_mm(build_sculpted_ribbon_mm(bL, bR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.6, sharpness=0.74), n_s=64, n_u=24, z_base=-0.4, min_tip_w_mm=2.6, name="exu_blade"))
    # Flared gold Laterano wing-guard scrolls at Y = +14 mm (smooth non-folding C^2 wing sweep!)
    wL = [(6.0, 23.0), (16.5, 27.5), (24.0, 18.0), (15.5, 5.0)]
    wR = [(6.0, 13.5), (13.0, 17.0), (17.5, 12.0), (9.5, 1.0)]
    wings = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(wL, wR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2), n_s=48, n_u=18, z_base=-0.4, min_tip_w_mm=1.8)))
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 9.0, 12.5, 6.2, 8.8, 3.4, 5.0, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.3, 4.9, z_base=3.8, z_girdle=7.0, z_apex=9.4)
    # Top beveled ribbon pass-through collar slot + domed gold collar studs
    cap = _cbox(24.0, 14.0, 6.8, bevel=1.1, cx=0.0, cy=39.0, z0=0.0)
    r_slot = _bev_slot(16.0, 4.2, 0.0, 7.5, flare=0.7, cx=0.0, cy=40.5)
    cap_studs = mirror_x_union(make_domed_bead_mm(8.0, 35.4, 1.8, 1.8, z_base=3.0, z_foot=6.2, z_peak=7.8, n_ang=22, n_rad=7))
    full = clip_flat_back(blade + wings + bez + gem + (cap - r_slot) + cap_studs, 0.0)
    return _ground(full, True)


def _c006_chest_cobra_buckle() -> mf.Manifold:
    base = make_tactical_qr_buckle(38.0, "cobra", z_thick=9.8, part="frame_onepiece")
    # Elevate with bespoke sculpted C^2 Covenant angel-wing framing scrolls + radiant cross + domed gold bezel rivets!
    wL = [(8.0, 4.0), (18.0, 7.0), (24.0, 2.0), (18.0, -7.0), (8.0, -9.0)]
    wR = [(6.0, 0.5), (14.5, 3.0), (19.5, 0.5), (14.5, -4.5), (6.0, -5.5)]
    wings = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(wL, wR, prof_baroque_keel(z_foot=7.4, z_peak_fn=11.0, sharpness=0.65), n_s=48, n_u=18, z_base=6.0, name="exu_cob_w")))
    cross = make_orthogonal_4pt_star_mm(0.0, -2.0, 13.0, 13.0, 13.0, 4.0, 4.0, z_base=7.2, z_skirt=9.0, z_valley=10.2, z_apex=12.4)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.0, 4.0, z_base=8.8, z_girdle=10.6, z_apex=13.0)
    rivs = mirror_x_union(
        make_domed_bead_mm(20.5, 11.2, 2.5, 2.5, z_base=7.5, z_foot=9.8, z_peak=11.4, n_ang=22, n_rad=7)
        + make_domed_bead_mm(20.5, -10.5, 2.5, 2.5, z_base=7.5, z_foot=9.8, z_peak=11.4, n_ang=22, n_rad=7)
    )
    return _ground(clip_flat_back(base + wings + cross + gem + rivs, 0.0), True)


def _c006_forearm_holster_clasp() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-38.0, -18.0], [38.0, -18.0], [46.0, -6.0], [46.0, 6.0], [38.0, 18.0], [-38.0, 18.0], [-46.0, 6.0], [-46.0, -6.0]]), 2.3)
    body = _bev_poly(outer, z_thick=6.4, bevel=1.4, name="exu_holster")
    bay = _cbox(44.0, 20.0, 2.2, bevel=0.45, cx=0.0, cy=0.0, z0=4.8)
    # Sculpted C^2 fluted upper/lower holster armor rails + 5 tactical grip ribs + Laterano latch + domed rivets!
    rL = [(-32.0, 10.5), (-14.0, 12.0), (0.0, 12.8)]
    rR = [(-32.0, 15.8), (-14.0, 16.8), (0.0, 17.4)]
    rail_t = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(rL), mirror_loop_L_to_R(rR), prof_concave_fluted_band(z_foot=4.6, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.2), n_s=52, n_u=18, z_base=2.0, name="exu_h_rail"))
    rails = rail_t + rail_t.mirror([0.0, 1.0, 0.0])
    ribs = union_all([_cbox(3.4, 16.0, 2.2, bevel=0.4, cx=float(rx), cy=0.0, z0=4.4) for rx in (-15.0, -7.5, 0.0, 7.5, 15.0)])
    latch = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.0, 11.0, 6.2, 7.6, 3.2, 4.2, z_base=3.0, z_skirt=5.6, z_ridge=8.2, z_groove=6.2)
    bolts = mirror_x_union(
        make_domed_bead_mm(31.0, 9.5, 2.5, 2.5, z_base=4.0, z_foot=6.4, z_peak=8.2, n_ang=22, n_rad=7)
        + make_domed_bead_mm(31.0, -9.5, 2.5, 2.5, z_base=4.0, z_foot=6.4, z_peak=8.2, n_ang=22, n_rad=7)
    )
    flat = clip_flat_back_mm((body - bay) + rails + ribs + latch + bolts)
    brs = [_clean_bridge(-28.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(28.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=44.0, r_vert=210.0, bridges=None, max_edge_mm=2.1)


def build_c006_spec() -> dict:
    return {
        "code": "C006", "slug": "Exusiai", "name": "Exusiai (The New Covenant)",
        "palette": ["#F0C048", "#B5252D"],
        "plate_groups": [("main", "Radiant Sankta Halo Gold & Badges", "#F0C048", 1), ("accent", "Covenant Tactical Buckles & Mounts", "#B5252D", 2)],
        "parts": [
            {"id": "H01", "slug": "Floating_Geometric_Sankta_Halo", "qty": 1, "hero": True, "is_halo": True, "infill_override": "100%", "symmetric": True, "zone": "Head Floating Halo (<=224mm)", "mount": "Bottom-integrated Ø3.25mm acrylic rod socket", "plate_group": "main", "builder": _c006_sankta_halo},
            {"id": "H02", "slug": "Tactical_Chest_Cobra_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest Harness Closure", "mount": "Twin beveled 32mm webbing strap slots", "plate_group": "accent", "builder": _c006_chest_cobra_buckle},
            {"id": "H03", "slug": "Curved_Forearm_Holster_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Forearms / Tactical Cuffs", "mount": "2 pre-slotted 12mm underside elastic cuff bridges", "plate_group": "accent", "builder": _c006_forearm_holster_clasp},
            {"id": "H04", "slug": "Covenant_Winged_Ribbon_Finials", "qty": 4, "hero": True, "symmetric": True, "zone": "Coat Tail Ribbon Weights", "mount": "Top beveled 16mm satin ribbon pass-through slot", "plate_group": "main", "builder": _c006_covenant_ribbon_finial},
            {"id": "H05", "slug": "Curved_Covenant_Shoulder_Crest", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Coat Shoulder Armor", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c006_covenant_shoulder_crest},
            {"id": "P01", "slug": "Halo_Headband_Mount_Clip", "qty": 1, "infill_override": "100%", "shared_utility": True, "zone": "Wig Headband Adapter (Ø3mm rod)", "mount": "Snap-on 12mm headband C-clip + 14-deg Ø3.25mm rod tower", "plate_group": "accent", "builder": lambda: build_halo_headband_mount_clip(12.0, 2.8, 3.25, 14.0)},
            {"id": "P02", "slug": "Laterano_DogTag_Fob", "qty": 2, "symmetric": True, "zone": "Necklace / Harness Tag", "mount": "Reinforced top keyring eyelet", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(28.0, 50.0, style="dog_tag", z_thick=4.0)},
            {"id": "P03", "slug": "Penguin_Logistics_Lapel_Badge", "qty": 1, "symmetric": True, "zone": "Jacket Lapel", "mount": "Rear brooch pin channel + Ø8x2mm magnet pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(44.0, 44.0, shape="shield", z_thick=5.6, emblem_style="cross", mount="brooch_magnet")},
            {"id": "P04", "slug": "Harness_Strap_Clips", "qty": 4, "symmetric": True, "zone": "Coat & Holster Straps", "mount": "Twin beveled 20mm strap slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(20.0, "side_release", z_thick=7.4, part="frame_onepiece")},
            {"id": "P05", "slug": "Covenant_Boot_Armor_Plates", "qty": 2, "symmetric": True, "zone": "Combat Boot Straps", "mount": "Beveled 22mm boot strap pass-through slot", "plate_group": "accent", "builder": _c006_covenant_boot_plate},
        ],
    }


# ===========================================================================
# C007 — Virtuosa (Arturia Giallo)
# ===========================================================================
def _c007_virtuosa_baroque_halo() -> mf.Manifold:
    # Ornate baroque filigree Sankta musical halo (162 mm canonical head-crown scale, <= 224mm!) with scroll volutes & treble spire
    R = 80.0
    # Swept symmetric baroque scroll ribbons hugging left & right quadrants of the musical staff rings!
    s_L = [(0.56 * R, 0.34 * R), (0.86 * R, 0.42 * R), (0.98 * R, 0.14 * R), (0.88 * R, -0.22 * R), (0.58 * R, -0.32 * R)]
    s_R = [(0.54 * R, 0.28 * R), (0.81 * R, 0.35 * R), (0.92 * R, 0.12 * R), (0.82 * R, -0.17 * R), (0.55 * R, -0.26 * R)]
    scroll_r = clip_flat_back_mm(build_sculpted_ribbon_mm(s_L, s_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.62), n_s=64, n_u=20, z_base=-0.5, name="virt_scroll"))
    crown_gem = make_beveled_diamond_bezel_mm(0.0, 0.90 * R, 9.5, 13.5, 6.5, 9.5, 3.6, 5.4, z_base=0.0, z_skirt=2.4, z_ridge=6.6, z_groove=4.6)
    extra = [mirror_x_union(scroll_r), crown_gem]
    return build_floating_halo_rig(outer_dia_mm=162.0, style="musical_ring", z_thick=5.0, mount_style="rod_socket", rod_dia_mm=3.25, custom_elements=extra)


def _c007_curved_shoulder_epaulet() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-42.0, -24.0], [42.0, -24.0], [48.0, 0.0], [36.0, 24.0], [0.0, 30.0], [-36.0, 24.0], [-48.0, 0.0]]), 2.4)
    plate = _bev_poly(outer, z_thick=6.0, bevel=1.5, name="virt_ep")
    star = make_orthogonal_4pt_star_mm(0.0, 2.0, 20.0, 22.0, 20.0, 6.0, 6.0, z_base=3.0, z_skirt=5.6, z_valley=7.4, z_apex=9.8)
    beads = union_all([make_domed_bead_mm(bx, -22.0, 3.0, 3.8, z_base=0.0, z_foot=3.2, z_peak=6.6, n_ang=18, n_rad=6) for bx in (-26.0, -13.0, 0.0, 13.0, 26.0)])
    flat = clip_flat_back_mm(plate + star + beads)
    brs = [_clean_bridge(-26.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(26.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=74.0, r_vert=124.0, bridges=None, max_edge_mm=2.1)


def _c007_cello_sash_medallion() -> mf.Manifold:
    # Baroque scalloped musical-crest waist sash medallion (68 x 84 x 9.4 mm)
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_sc = 1.0 + 0.055 * np.cos(12.0 * ang)
    outer = _ccw(np.column_stack([32.0 * r_sc * np.cos(ang), 38.0 * r_sc * np.sin(ang)]))
    base = _bev_poly(outer, z_thick=6.8, bevel=1.5, name="virt_sash_b")
    # Twin sculpted musical scroll arcs + 8-pt Laterano starburst + faceted obsidian gem
    aL = [(8.0, 26.0), (22.0, 14.0), (24.0, -8.0), (10.0, -26.0)]
    aR = [(4.0, 22.0), (16.0, 12.0), (18.0, -6.0), (6.0, -22.0)]
    arcs = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(aL, aR, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.4), n_s=52, n_u=20, z_base=1.5)))
    star = make_radial_star_mm(0.0, 0.0, 8, 20.0, 14.0, 7.2, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.4, z_base=5.0, z_girdle=8.6, z_apex=11.4)
    beads = union_all([make_domed_bead_mm(27.0 * math.cos(math.radians(a)), 32.0 * math.sin(math.radians(a)), 2.2, 2.2, z_base=3.0, z_foot=6.4, z_peak=8.2, n_ang=16, n_rad=6) for a in range(0, 360, 30)])
    eye = make_jump_ring_eyelet(0.0, -40.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.8, bevel=0.7)
    full = clip_flat_back(base + arcs + star + gem + beads + eye, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 16.0, 8.2), (0.0, -16.0, 8.2)])
    return _ground(full, True)


def _c007_cello_scroll_brooch() -> mf.Manifold:
    # Openwork baroque cello-scroll & f-hole lyre chest brooch (76 x 94 x 9.6 mm)
    # Mirrored sculpted C^2 S-volute cello scrolls framing an openwork lyre arch!
    vol_L = [(6.0, 38.0), (24.0, 32.0), (34.0, 14.0), (26.0, -6.0), (36.0, -24.0), (22.0, -40.0), (6.0, -42.0)]
    vol_R = [(3.0, 31.0), (17.0, 26.0), (26.0, 12.0), (18.0, -6.0), (27.0, -22.0), (16.0, -34.0), (3.0, -36.0)]
    volute = clip_flat_back_mm(build_sculpted_ribbon_mm(vol_L, vol_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8), n_s=76, n_u=24, z_base=-0.5, name="cello_vol"))
    # Central cello neck & 3 fine faceted lyre strings + central baroque jewel bezel
    neck = _bev_bar((0.0, -42.5), (0.0, 42.0), width=7.4, z_thick=6.8, bevel=1.1, extend=0.8)
    strings = mirror_x_union(_bev_bar((8.0, -34.0), (8.0, 34.0), width=2.8, z_thick=5.2, bevel=0.55) + _bev_bar((15.0, -26.0), (15.0, 26.0), width=2.6, z_thick=4.8, bevel=0.5))
    # Back support bridge disc strictly behind center bezel for rock-solid brooch/magnet mount
    back_hub = _bev_poly(_reg_poly(32, 18.0, 24.0), z_thick=4.4, bevel=0.6, name="cello_hub")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 20.0, 10.4, 14.6, 6.4, 9.2, z_base=0.0, z_skirt=3.6, z_ridge=9.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.3, 9.0, z_base=4.2, z_girdle=7.8, z_apex=11.4)
    crown = make_orthogonal_4pt_star_mm(0.0, 42.0, 10.5, 14.0, 9.0, 3.4, 3.4, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=8.6)
    beads = mirror_x_union(
        make_domed_bead_mm(30.0, 14.0, 3.2, 3.2, z_base=2.0, z_foot=6.4, z_peak=8.8, n_ang=22, n_rad=8)
        + make_domed_bead_mm(31.0, -23.0, 3.0, 3.0, z_base=2.0, z_foot=6.2, z_peak=8.4, n_ang=22, n_rad=8)
    )
    eye = make_jump_ring_eyelet(0.0, -44.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.7)
    full = clip_flat_back(mirror_x_union(volute) + neck + strings + back_hub + bez + gem + crown + beads + eye, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 2.0), brooch_len=28.0, magnets_xy=[(0.0, 15.0, 8.2), (0.0, -11.0, 8.2)])
    return _ground(full, True)


def _c007_laterano_collar_clasp() -> mf.Manifold:
    # Pointed gothic cathedral-arch collar clasp (46 x 56 x 7.4 mm) with filigree scrolls & click-in collar slot
    outer = np.array([
        [0.0, 28.0], [-18.0, 16.0], [-23.0, -6.0], [-14.0, -24.0],
        [0.0, -28.0], [14.0, -24.0], [23.0, -6.0], [18.0, 16.0],
    ], dtype=np.float64)
    base = _bev_poly(outer, z_thick=5.8, bevel=1.3, name="virt_col_b")
    frame = _ring_frame_poly(outer, 5.2, 0.0, 2.4, 7.2, "virt_col_f")
    # Twin sculpted gothic lancet trefoil scrolls inside arch + domed border pearls
    sL = [(4.0, 20.0), (14.5, 6.0), (12.0, -14.0), (3.0, -20.0)]
    sR = [(1.5, 16.0), (10.5, 4.0), (8.5, -12.0), (1.0, -16.0)]
    scrolls = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(z_foot=3.8, z_peak_fn=7.8, sharpness=0.65), n_s=56, n_u=22, z_base=2.0)))
    bez = make_beveled_diamond_bezel_mm(0.0, -1.0, 9.5, 13.0, 6.6, 9.2, 3.8, 5.4, z_base=2.0, z_skirt=4.8, z_ridge=8.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 3.8, 5.4, z_base=4.2, z_girdle=7.0, z_apex=9.4)
    pearls = (
        make_domed_bead_mm(0.0, 23.0, 2.3, 2.3, z_base=3.5, z_foot=6.8, z_peak=8.6, n_ang=22, n_rad=7)
        + mirror_x_union(
            make_domed_bead_mm(16.0, 12.0, 2.2, 2.2, z_base=3.5, z_foot=6.8, z_peak=8.4, n_ang=22, n_rad=7)
            + make_domed_bead_mm(19.5, -6.0, 2.2, 2.2, z_base=3.5, z_foot=6.8, z_peak=8.4, n_ang=22, n_rad=7)
            + make_domed_bead_mm(12.0, -21.0, 2.0, 2.0, z_base=3.5, z_foot=6.6, z_peak=8.2, n_ang=20, n_rad=7)
        )
    )
    eye = make_jump_ring_eyelet(0.0, -31.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.4, bevel=0.65)
    full = clip_flat_back(base + frame + scrolls + bez + gem + pearls + eye, 0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=4.0, tang_w=6.6, tang_h=2.3, slot_depth_y=14.0, z_floor=1.3, open_dir="+y")
    full = apply_magnet_pocket(full, cx=0.0, cy=-10.0, dia=8.2, depth=2.0)
    return _symmetrize_x(full)


def build_c007_spec() -> dict:
    return {
        "code": "C007", "slug": "Virtuosa", "name": "Virtuosa (Arturia Giallo)",
        "palette": ["#E2C06B", "#1F1D26"],
        "plate_groups": [("main", "Laterano Antique Gold Filigree & Halo", "#E2C06B", 1), ("accent", "Concert Obsidian Studs & Mount", "#1F1D26", 2)],
        "parts": [
            {"id": "H01", "slug": "Floating_Baroque_Sankta_Halo", "qty": 1, "hero": True, "is_halo": True, "infill_override": "100%", "symmetric": True, "zone": "Head Floating Halo (<=224mm)", "mount": "Bottom-integrated Ø3.25mm acrylic rod socket", "plate_group": "main", "builder": _c007_virtuosa_baroque_halo},
            {"id": "H02", "slug": "CelloScroll_Openwork_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Bodice Centerpiece", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c007_cello_scroll_brooch},
            {"id": "H03", "slug": "Gothic_Laterano_Collar_Clasps", "qty": 2, "hero": True, "symmetric": True, "zone": "Coat Collar Tips", "mount": "Hidden rear collar clip slot + Ø8x2mm magnet pocket", "plate_group": "main", "builder": _c007_laterano_collar_clasp},
            {"id": "H04", "slug": "Baroque_CelloClef_Sash_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Concert Sash", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnets + drop eyelet", "plate_group": "main", "builder": _c007_cello_sash_medallion},
            {"id": "H05", "slug": "Curved_Laterano_Shoulder_Epaulets", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Concert Coat Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "main", "builder": _c007_curved_shoulder_epaulet},
            {"id": "P01", "slug": "Halo_Headband_Mount_Clip", "qty": 1, "infill_override": "100%", "shared_utility": True, "zone": "Wig Headband Adapter (Ø3mm rod)", "mount": "Snap-on 12mm headband C-clip + 10-deg Ø3.25mm rod tower", "plate_group": "accent", "builder": lambda: build_halo_headband_mount_clip(12.0, 2.8, 3.25, 10.0)},
            {"id": "P02", "slug": "Baroque_Cello_Cufflinks", "qty": 2, "symmetric": True, "zone": "Shirt / Coat Cuffs", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main", "builder": lambda: _make_faceted_stud(22.0, 28.0, 5.6, "oct_gem")},
            {"id": "P03", "slug": "Dress_Diamond_Studs", "qty": 8, "symmetric": True, "zone": "Dress Bodice & Skirt Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(16.0, 24.0, 5.0, "diamond_filigree")},
            {"id": "P04", "slug": "Laterano_Waist_Chain_Links", "qty": 10, "symmetric": True, "zone": "Waist Decorative Chain", "mount": "Interlocking open baroque diamond link", "plate_group": "main", "builder": lambda: _make_gothic_chain_link(34.0, 20.0, 5.6, "diamond")},
        ],
    }


# ===========================================================================
# C008 — Amiya (Rhodes Island)
# ===========================================================================
def _c008_master_inhibitor_ring() -> mf.Manifold:
    # Hero faceted Rhodes Island Master Oripathy Inhibitor Finger Ring (inner Ø18.6mm, 11.5mm tall band!)
    r_in = 9.3   # Ø18.6 mm adult index/middle finger size
    r_out = 13.0
    h_band = 11.5
    # Stepped chamfered tactical ring shank revolved seamlessly around Z!
    prof = np.array([
        [r_in + 0.6, 0.0], [r_out - 0.9, 0.0], [r_out, 0.9], [r_out, 3.4],
        [r_out + 0.7, 4.1], [r_out + 0.7, h_band - 4.1], [r_out, h_band - 3.4],
        [r_out, h_band - 0.9], [r_out - 0.9, h_band], [r_in + 0.6, h_band],
        [r_in, h_band - 0.7], [r_in, 0.7],
    ], dtype=np.float64)
    shank = mf.Manifold.revolve(mf.CrossSection([_ccw(prof)]), circular_segments=84)
    # 12 precision milled inhibitor notch slots around perimeter + proud hexagonal signet bezel crown at +Y!
    notches = union_all([
        mf.Manifold.cube([2.2, 2.8, h_band + 2.0], center=True).translate([0.0, r_out + 0.6, 0.5 * h_band]).rotate([0, 0, k * 30.0])
        for k in range(12) if k not in (2, 3, 4)  # Keep +Y (90 deg, k=3) solid for signet crest!
    ])
    # Raised hexagonal Oripathy crystal-dampener bezel mounted radially onto +Y crown + flanking sensor micro-domes
    hex_crown = (
        make_beveled_diamond_bezel_mm(0.0, 0.0, 7.6, 6.2, 5.4, 4.4, 3.0, 2.4, z_base=-2.5, z_skirt=0.6, z_ridge=3.8, z_groove=1.8)
        + make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 2.4, z_base=0.4, z_girdle=2.6, z_apex=4.6)
        + mirror_x_union(make_domed_bead_mm(6.4, 0.0, 1.5, 1.5, z_base=-1.8, z_foot=0.8, z_peak=2.2, n_ang=22, n_rad=7))
    ).rotate([-90.0, 0.0, 0.0]).translate([0.0, r_out - 0.4, 0.5 * h_band])
    # Flanking inhibitor clamping lugs on ±X sides of ring
    lugs = mirror_x_union(
        _cbox(3.4, 6.2, 7.6, bevel=0.55, cx=r_out - 0.2, cy=0.0, z0=0.5 * (h_band - 7.6))
        + make_domed_bead_mm(0.0, 0.0, 1.8, 1.8, z_base=-1.0, z_foot=1.4, z_peak=2.6, n_ang=24, n_rad=8).rotate([0, 90.0, 0]).translate([r_out + 0.5, 0.0, 0.5 * h_band])
    )
    ring = (shank - notches) + hex_crown + lugs
    # Ensure interior finger bore stays 100% silky smooth & open!
    bore_clean = mf.Manifold.cylinder(h_band + 4.0, r_in, r_in, circular_segments=84).translate([0.0, 0.0, -2.0])
    ring = ring - bore_clean
    return _ground(ring, True)


def _c008_sizing_inhibitor_ring() -> mf.Manifold:
    # Deduplicated sizing-gap Rhodes Inhibitor Finger Ring (print 9x + 1x H01 = full canonical 10 rings!)
    r_in = 9.0
    r_out = 11.8
    h_band = 7.2
    prof = np.array([
        [r_in + 0.45, 0.0], [r_out - 0.7, 0.0], [r_out, 0.7], [r_out, 2.4],
        [r_out - 0.55, 2.85], [r_out - 0.55, h_band - 2.85], [r_out, h_band - 2.4],
        [r_out, h_band - 0.7], [r_out - 0.7, h_band], [r_in + 0.45, h_band],
        [r_in, h_band - 0.5], [r_in, 0.5],
    ], dtype=np.float64)
    shank = mf.Manifold.revolve(mf.CrossSection([_ccw(prof)]), circular_segments=56)
    # 3.2 mm comfortable bottom sizing gap (-Y) so one STL fits all 9 remaining fingers comfortably!
    gap = mf.Manifold.cube([3.2, 10.0, h_band + 4.0], center=True).translate([0.0, -r_out, 0.5 * h_band])
    # Raised geometric inhibitor node on top (+Y)
    node = _cbox(6.4, 3.2, 5.2, bevel=0.55, cx=0.0, cy=r_out - 0.4, z0=1.0)
    return _ground(shank - gap + node, True)


def _c008_rhodes_collar_badge() -> mf.Manifold:
    # Layered Rhodes Island diamond-shield chest badge (60 x 70 x 7.8 mm) with faceted rook/crystal core
    outer = np.array([
        [0.0, 35.0], [-28.0, 16.0], [-30.0, -8.0], [-18.0, -28.0],
        [0.0, -35.0], [18.0, -28.0], [30.0, -8.0], [28.0, 16.0],
    ], dtype=np.float64)
    base = _bev_poly(outer, z_thick=6.6, bevel=1.5, name="ami_badge_b")
    inner_bay = _offset_in(outer, 5.8)
    bay_top = _offset_in(outer, 4.4)
    bay = make_prism_from_rings([inner_bay, bay_top, bay_top], [3.8, 6.7, 9.0], close_bot_pt=[0, 0, 3.8], close_top_pt=[0, 0, 9.0])
    # Sculpted Rhodes diamond frame + stylized Originium-crown centerpiece
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 18.0, 22.0, 13.0, 16.0, 8.0, 10.5, z_base=3.0, z_skirt=4.8, z_ridge=8.4, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 10.2, z_base=4.2, z_girdle=7.0, z_apex=9.8)
    # Sculpted C^2 concave-fluted Rhodes shield-trim wing chevrons + 8 domed perimeter rivets!
    wL = [(11.0, 22.0), (22.0, 11.0), (24.5, -4.0), (16.0, -20.0)]
    wR = [(7.5, 18.0), (17.5, 9.0), (19.5, -3.5), (12.0, -16.5)]
    stripes = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(wL, wR, prof_concave_fluted_band(z_foot=3.8, z_rim_in=7.4, z_rim_out=7.8, z_floor=5.8), n_s=56, n_u=22, z_base=2.5, name="ami_chev"))
    )
    rivs = union_all([make_domed_bead_mm(float(p[0]), float(p[1]), 2.0, 2.0, z_base=4.0, z_foot=6.4, z_peak=7.8, n_ang=22, n_rad=7) for p in _offset_in(outer, 3.0)])
    full = clip_flat_back((base - bay) + bez + gem + stripes + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 15.0, 8.2), (0.0, -15.0, 8.2)])
    return _symmetrize_x(full)


def _c008_curved_jacket_belt_clasp() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-42.0, -22.0], [42.0, -22.0], [50.0, -8.0], [50.0, 8.0], [42.0, 22.0], [-42.0, 22.0], [-50.0, 8.0], [-50.0, -8.0]]), 2.4)
    body = _bev_poly(outer, z_thick=6.6, bevel=1.5, name="ami_belt")
    bay = _cbox(48.0, 24.0, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=5.0)
    # Sculpted C^2 fluted upper/lower Rhodes belt bumper rails + faceted azure diamond latch + domed rivets!
    rL = [(-26.0, 13.5), (-12.0, 15.0), (0.0, 15.8)]
    rR = [(-26.0, 19.2), (-12.0, 20.4), (0.0, 21.0)]
    rail_t = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(rL), mirror_loop_L_to_R(rR), prof_concave_fluted_band(z_foot=4.8, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.6), n_s=52, n_u=18, z_base=2.0, name="ami_b_rail"))
    rails = rail_t + rail_t.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 14.0, 10.0, 10.0, 5.5, 5.5, z_base=3.0, z_skirt=5.4, z_ridge=8.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=4.5, z_girdle=7.4, z_apex=9.8)
    sl_L = _bev_slot(6.6, 28.0, 0.0, 7.2, flare=0.8, cx=-35.0, cy=0.0)
    sl_R = _bev_slot(6.6, 28.0, 0.0, 7.2, flare=0.8, cx=35.0, cy=0.0)
    bolts = mirror_x_union(
        make_domed_bead_mm(22.0, 13.5, 2.5, 2.5, z_base=4.0, z_foot=6.6, z_peak=8.4, n_ang=22, n_rad=7)
        + make_domed_bead_mm(22.0, -13.5, 2.5, 2.5, z_base=4.0, z_foot=6.6, z_peak=8.4, n_ang=22, n_rad=7)
    )
    flat = clip_flat_back_mm((body - bay - sl_L - sl_R) + rails + bez + gem + bolts)
    brs = [_clean_bridge(-22.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(22.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=118.0, r_vert=240.0, bridges=None, max_edge_mm=2.1)


def build_c008_spec() -> dict:
    return {
        "code": "C008", "slug": "Amiya", "name": "Amiya (Rhodes Island)",
        "palette": ["#50B8E4", "#242A36"],
        "plate_groups": [("main", "Rhodes Azure & Master Ring Set", "#50B8E4", 1), ("accent", "Charcoal Jacket Buckles & Keepers", "#242A36", 2)],
        "notes": "Complete canonical 10-Ring Rhodes Island Oripathy Inhibitor Set: `1x` Hero Faceted Master Ring (`H01`) + `9x` Adjustable Sizing-Gap Inhibitor Rings (`P01`)!",
        "flagged": [
            {"name": "Plush Cautus Rabbit Ears", "print_qty": 2, "reason": "Soft furry Cautus rabbit ears mounted on wig headband — craft in faux fur / plush rather than rigid FDM plastic (0 Tripo).", "ref_file": "05_amiya_dokidoki_sr_flatlay.jpg", "crop_frac": (0.42, 0.42, 0.68, 0.70)},
        ],
        "parts": [
            {"id": "H01", "slug": "Master_Inhibitor_Finger_Ring", "qty": 1, "hero": True, "symmetric": True, "zone": "Hands (Master Ring 1 of 10)", "mount": "Wearable closed finger ring (Ø18.6mm bore)", "plate_group": "main", "builder": _c008_master_inhibitor_ring},
            {"id": "H02", "slug": "Rhodes_Collar_Chest_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Jacket Collar / Chest", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c008_rhodes_collar_badge},
            {"id": "H03", "slug": "Curved_Jacket_Belt_Clasp", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Jacket Waist Belt", "mount": "Twin 28mm strap slots + 2 underside 12mm elastic bridges", "plate_group": "accent", "builder": _c008_curved_jacket_belt_clasp},
            {"id": "P01", "slug": "SizingGap_Inhibitor_Ring_Set", "qty": 9, "symmetric": True, "zone": "Hands (Rings 2-10 of 10)", "mount": "Wearable C-gap adjustable finger ring (Ø18mm)", "plate_group": "main", "builder": _c008_sizing_inhibitor_ring},
            {"id": "P02", "slug": "Rhodes_Strap_Keepers", "qty": 4, "symmetric": True, "zone": "Jacket & Belt Straps", "mount": "25mm webbing pass-through tunnel", "plate_group": "accent", "builder": lambda: _make_webbing_keeper(25.0, 15.0, 9.2, "rhodes")},
            {"id": "P03", "slug": "Rhodes_Zip_Pulls", "qty": 4, "symmetric": True, "zone": "Coat Front & Sleeve Zippers", "mount": "Reinforced top keyring eyelet", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(20.0, 42.0, style="zip_pull", z_thick=4.2)},
            {"id": "P04", "slug": "Jacket_Cuff_Clasps", "qty": 2, "symmetric": True, "zone": "Oversized Sleeve Cuffs", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "accent", "builder": lambda: _make_cuff_clasp(38.0, 22.0, 5.6, "tech")},
        ],
    }


# ===========================================================================
# C009 — SilverAsh & Pramanix (Karlan Trade)
# ===========================================================================
def _c009_karlan_snow_crest_brooch() -> mf.Manifold:
    # Ornate 6-pointed Kjerag Karlan Trade royal snowflake cloak brooch (84 x 84 x 9.8 mm)
    parts: list[mf.Manifold] = []
    # Scalloped inner royal ring tying the 6 crystalline arms
    ang = np.linspace(0.0, 2.0 * math.pi, 60, endpoint=False)
    r_o = np.column_stack([24.5 * np.cos(ang), 24.5 * np.sin(ang)])
    r_i = np.column_stack([18.0 * np.cos(ang), 18.0 * np.sin(ang)])
    parts.append(make_beveled_frame_ring(r_o, 0.5 * (r_o + r_i), r_i, z_base=0.0, z_outer_lip=2.4, z_ridge=7.0, z_inner_lip=2.4, name="karlan_ring"))
    parts.append(_bev_poly(_reg_poly(36, 20.0), z_thick=4.4, bevel=0.5, name="karlan_back"))
    # 6 sculpted crystalline snowflake spires with C^2 ice-keel spine ribbons & domed frost pearls!
    keel_L = [(14.0, -2.4), (26.0, -2.8), (35.0, -1.8), (41.0, 0.0)]
    keel_R = [(14.0, 2.4), (26.0, 2.8), (35.0, 1.8), (41.0, 0.0)]
    keel_0 = clip_flat_back_mm(build_sculpted_ribbon_mm(keel_L, keel_R, prof_baroque_keel(z_foot=5.4, z_peak_fn=8.8, sharpness=0.72), n_s=32, n_u=14, z_base=3.0, min_tip_w_mm=1.6, name="karlan_keel"))
    for k in range(6):
        deg = 90.0 + k * 60.0
        arm_pts = np.array([
            [14.0, -3.4], [27.0, -3.8], [32.0, -9.2], [35.5, -7.2],
            [33.5, -2.6], [42.0, 0.0], [33.5, 2.6], [35.5, 7.2],
            [32.0, 9.2], [27.0, 3.8], [14.0, 3.4],
        ], dtype=np.float64)
        arm = _bev_poly(arm_pts, z_thick=7.4, bevel=1.1, peak_add=0.6, name="karlan_arm").rotate([0, 0, deg])
        keel = keel_0.rotate([0, 0, deg])
        bead = make_domed_bead_mm(21.2 * math.cos(math.radians(deg + 30.0)), 21.2 * math.sin(math.radians(deg + 30.0)), 2.6, 2.6, z_base=2.0, z_foot=6.2, z_peak=8.4, n_ang=22, n_rad=7)
        parts.extend([arm, keel, bead])
    # Central faceted Kjerag glacier star & deep V-groove diamond bezel
    star = make_radial_star_mm(0.0, 0.0, 6, 17.5, 17.5, 8.8, z_base=2.0, z_skirt=4.2, z_valley=6.8, z_apex=9.2, phase_deg=90.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 12.5, 8.8, 8.8, 5.2, 5.2, z_base=2.0, z_skirt=4.8, z_ridge=9.6, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.1, 5.1, z_base=4.5, z_girdle=8.0, z_apex=11.4)
    # Flanking cloak-chain jump-ring eyelets at ±X
    eyes = mirror_x_union(make_jump_ring_eyelet(34.0, -18.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65))
    full = clip_flat_back(union_all(parts) + star + bez + gem + eyes, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 14.0, 8.2), (0.0, -14.0, 8.2)])
    return _ground(full, True)


def _c009_pramanix_sacred_bell_hairpin() -> mf.Manifold:
    # Pramanix sacred Kjerag hand-bell & snow-scroll filigree hair ornament (66 x 96 x 9.6 mm)
    # Sculpted curved bell silhouette built from high-res mirrored C^2 fluted ribbons!
    bL = [(0.0, 32.0), (-9.0, 26.0), (-15.0, 8.0), (-26.0, -18.0), (-28.0, -24.0)]
    bR = [(0.0, 32.0), (9.0, 26.0), (15.0, 8.0), (26.0, -18.0), (28.0, -24.0)]
    bell = clip_flat_back_mm(build_sculpted_ribbon_mm(bL, bR, prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 9.2 - 1.2 * s, sharpness=0.42), n_s=64, n_u=28, z_base=-0.5, min_tip_w_mm=2.4, name="pram_bell"))
    # Ornate bell rim molding band + twin flanking Kjerag sacred cloud scrolls!
    rim = _bev_poly(np.array([[-29.5, -26.0], [29.5, -26.0], [27.0, -17.0], [-27.0, -17.0]]), z_thick=8.2, bevel=1.2, peak_add=0.4)
    scL = [(10.0, 24.0), (26.0, 30.0), (34.0, 18.0), (24.0, 2.0)]
    scR = [(8.0, 18.0), (22.0, 23.0), (28.0, 15.0), (19.0, 0.0)]
    scrolls = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(scL, scR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.62), n_s=48, n_u=18, z_base=-0.4)))
    # Top sacred finial spire + suspended faceted bell clapper drop + 3 frost pearls
    spire = make_orthogonal_4pt_star_mm(0.0, 42.0, 10.0, 16.0, 12.0, 3.6, 3.6, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=8.6)
    clapper_stem = _bev_bar((0.0, -22.0), (0.0, -34.0), width=4.6, z_thick=5.8, bevel=0.8)
    clapper = make_domed_bead_mm(0.0, -38.0, 6.4, 7.6, z_base=0.0, z_foot=3.2, z_peak=9.2, n_ang=28, n_rad=10)
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 10.5, 14.0, 7.2, 9.8, 4.2, 5.8, z_base=3.0, z_skirt=6.6, z_ridge=10.2, z_groove=7.6)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.1, 5.7, z_base=5.8, z_girdle=8.8, z_apex=11.6)
    beads = union_all([make_domed_bead_mm(bx, -21.5, 2.6, 2.6, z_base=4.0, z_foot=7.6, z_peak=9.6, n_ang=18, n_rad=6) for bx in (-16.0, 0.0, 16.0)])
    full = clip_flat_back(bell + rim + scrolls + spire + clapper_stem + clapper + bez + gem + beads, 0.0)
    full = _hair_clip_tunnel(full, 0.0, 0.0, wide=True)
    return _ground(full, True)


def _c009_fur_cloak_epaulet() -> mf.Manifold:
    # Karlan Trade tall imperial fur-cloak braided bullion shoulder epaulet (~76 x 128 mm paddle silhouette!)
    # Circular outboard bullion crescent pad (Y = -28, R = 36mm) + stepped inboard collar strap-tongue (Y = +62mm)!
    pad_ang = np.linspace(-math.pi * 1.05, math.pi * 0.05, 34)
    pad_pts = [(36.0 * math.cos(a), -26.0 + 34.0 * math.sin(a)) for a in pad_ang]
    tongue_pts = [(19.5, 0.0), (17.0, 44.0), (11.5, 58.0), (0.0, 62.0), (-11.5, 58.0), (-17.0, 44.0), (-19.5, 0.0)]
    outer = _ccw(np.asarray(pad_pts + tongue_pts, dtype=np.float64))
    plate = _bev_poly(_subdiv_poly(outer, 2.5), z_thick=5.8, bevel=1.5, name="karlan_ep_b")
    # Tiered upper braided bullion collar strap borders flanking the tongue!
    t_L = [(11.5, 54.0), (16.0, 38.0), (18.5, 10.0), (22.0, -8.0)]
    t_R = [(7.5, 50.0), (11.5, 36.0), (13.5, 10.0), (16.5, -8.0)]
    tongue_trim = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(t_L, t_R, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.0, z_rim_out=8.4, z_floor=6.2), n_s=48, n_u=18, z_base=1.8, name="karlan_t_trim"))
    )
    # Oversized braided bullion crescent roll arching around lower circular pad (-205 deg .. +25 deg)!
    c_ang = np.linspace(math.radians(-205.0), math.radians(25.0), 19)
    c_out = np.column_stack([36.5 * np.cos(c_ang), -26.0 + 34.5 * np.sin(c_ang)])
    c_in = np.column_stack([24.5 * np.cos(c_ang), -26.0 + 23.0 * np.sin(c_ang)])
    bullion_roll = clip_flat_back_mm(build_sculpted_ribbon_mm(c_in, c_out, prof_concave_fluted_band(z_foot=4.0, z_rim_in=10.2, z_rim_out=9.4, z_floor=8.0), n_s=72, n_u=22, z_base=1.5, name="karlan_bullion"))
    # 7 radial braided bullion rope ridges + 7 domed gold fringe pearls around the outboard crescent!
    ropes_and_pearls = []
    for deg in (-180.0, -150.0, -120.0, -90.0, -60.0, -30.0, 0.0):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx, ny = -sa, ca
        rL = [(22.0 * ca - 2.0 * nx, -26.0 + 20.5 * sa - 2.0 * ny), (31.0 * ca - 2.4 * nx, -26.0 + 29.5 * sa - 2.4 * ny), (37.5 * ca - 1.6 * nx, -26.0 + 35.5 * sa - 1.6 * ny)]
        rR = [(22.0 * ca + 2.0 * nx, -26.0 + 20.5 * sa + 2.0 * ny), (31.0 * ca + 2.4 * nx, -26.0 + 29.5 * sa + 2.4 * ny), (37.5 * ca + 1.6 * nx, -26.0 + 35.5 * sa + 1.6 * ny)]
        ropes_and_pearls.append(clip_flat_back_mm(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(z_foot=5.8, z_peak_fn=11.4, sharpness=0.62), n_s=20, n_u=12, z_base=3.0)))
        ropes_and_pearls.append(make_domed_bead_mm(34.5 * ca, -26.0 + 32.5 * sa, 3.0, 3.0, z_base=3.0, z_foot=7.4, z_peak=10.4, n_ang=20, n_rad=7))
    # Carved Kjerag twin mountain-snow crest on tongue + 6-pt snow star on circular pad + collar button!
    mtn_pts = np.array([[-13.0, 4.0], [13.0, 4.0], [9.0, 20.0], [4.0, 14.0], [0.0, 29.0], [-4.0, 14.0], [-9.0, 20.0]], dtype=np.float64)
    mtn = _bev_poly(mtn_pts, z_thick=8.6, bevel=1.1, z_base=3.0, peak_add=0.7, name="karlan_mtn")
    star = make_radial_star_mm(0.0, -24.0, 6, 17.5, 13.0, 7.0, z_base=3.0, z_skirt=5.6, z_valley=7.8, z_apex=10.6, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(0.0, -24.0, 5.0, 5.0, z_base=5.5, z_girdle=9.2, z_apex=12.0)
    col_btn = make_domed_bead_mm(0.0, 46.0, 5.4, 5.4, z_base=3.0, z_foot=5.8, z_peak=9.4, n_ang=26, n_rad=9)
    # Twin hanging bullion cord jump-ring eyelets anchored solidly into outer crescent!
    cord_eyes = mirror_x_union(make_jump_ring_eyelet(34.0, -40.0, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=5.2, bevel=0.7))
    flat = clip_flat_back_mm(plate + tongue_trim + bullion_roll + union_all(ropes_and_pearls) + mtn + star + gem + col_btn + cord_eyes)
    brs = [_clean_bridge(-16.0, -24.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(16.0, -24.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=132.0, bridges=None, max_edge_mm=1.9)


def _c009_waist_tassel_plaque() -> mf.Manifold:
    outer = _reg_poly(6, 15.0, 22.0, phase_deg=90.0)
    body = _bev_poly(outer, z_thick=5.4, bevel=1.1, name="karlan_tas")
    star = make_radial_star_mm(0.0, 0.0, 6, 10.5, 8.2, 4.6, z_base=2.5, z_skirt=4.8, z_valley=5.8, z_apex=7.4)
    e_top = make_jump_ring_eyelet(0.0, 24.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65)
    e_bot = make_jump_ring_eyelet(0.0, -24.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65)
    m = clip_flat_back(body + star + e_top + e_bot, 0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=8.2, depth=2.0)
    return _ground(m, True)


def _c009_snow_collar_pin() -> mf.Manifold:
    star = make_radial_star_mm(0.0, 0.0, 6, 16.5, 13.0, 7.6, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=2.5, z_girdle=5.8, z_apex=7.8)
    m = clip_flat_back(star + gem, 0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground(m, True)


def build_c009_spec() -> dict:
    return {
        "code": "C009", "slug": "SilverAsh_Pramanix", "name": "SilverAsh & Pramanix (Karlan Trade)",
        "palette": ["#E0C16C", "#25344D"],
        "plate_groups": [("main", "Karlan Imperial Gold Crests & Bell", "#E0C16C", 1), ("accent", "Kjerag Navy Epaulets & Plaques", "#25344D", 2)],
        "parts": [
            {"id": "H01", "slug": "Karlan_SnowCrest_Cloak_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Cloak Chest Clasp", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnets + chain eyelets", "plate_group": "main", "builder": _c009_karlan_snow_crest_brooch},
            {"id": "H02", "slug": "Pramanix_SacredBell_Hairpin", "qty": 1, "hero": True, "symmetric": True, "zone": "Hair / Veil Ornament", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c009_pramanix_sacred_bell_hairpin},
            {"id": "H03", "slug": "Curved_FurCloak_Epaulets", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Fur Cloak Shoulders", "mount": "2 pre-slotted 12mm underside elastic shoulder bridges", "plate_group": "accent", "builder": _c009_fur_cloak_epaulet},
            {"id": "P01", "slug": "Karlan_Military_Coat_Buttons", "qty": 6, "symmetric": True, "zone": "Double-Breasted Coat Front", "mount": "Flush Z=0 shank sew-in stitch tunnel", "plate_group": "main", "builder": lambda: _make_ornate_coat_button(24.0, 5.8, "star6")},
            {"id": "P02", "slug": "Waist_Tassel_Plaques", "qty": 4, "symmetric": True, "zone": "Sash & Belt Tassels", "mount": "Top/bottom jump-ring eyelets + rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": _c009_waist_tassel_plaque},
            {"id": "P03", "slug": "Kjerag_Snow_Collar_Pins", "qty": 2, "symmetric": True, "zone": "High Collar Tips", "mount": "Rear Ø6x2mm flush magnet pocket", "plate_group": "main", "builder": _c009_snow_collar_pin},
        ],
    }


# ===========================================================================
# C010 — Logos (Banshee Lord)
# ===========================================================================
def _c010_banshee_bone_crown() -> mf.Manifold:
    # Curved gothic bone-filigree Banshee hair diadem (176 mm arc) wrapped to head dome!
    xs = np.linspace(-88.0, 88.0, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / 88.0)
    hw = 4.6 - 1.3 * np.abs(xs / 88.0)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=96, n_u=24, z_base=-0.8, name="log_band",
    ))
    # Sweeping skeletal rib-filigree arches rising symmetrically toward center spire!
    a1_L = [(8.0, 32.0), (26.0, 34.0), (48.0, 24.0), (68.0, 10.0), (80.0, 3.0)]
    a1_R = [(6.0, 26.0), (24.0, 28.0), (44.0, 19.0), (64.0, 6.0), (77.0, -1.0)]
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(a1_L, a1_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.68), n_s=64, n_u=20, z_base=-0.8, name="log_arch"))
    # Sharp gothic lancet bone-spine struts & towering central Banshee cathedral spire
    struts_r = [arch]
    for sx, sy0, sy1 in [(20.0, 9.0, 34.0), (38.0, 7.5, 29.0), (56.0, 5.0, 18.0)]:
        struts_r.append(_bev_bar((sx, sy0), (sx - 4.0, sy1 + 6.0), width=3.6, z_thick=5.2, bevel=0.7))
        struts_r.append(_bev_bar((sx, sy0), (sx + 5.0, sy1 - 2.0), width=3.2, z_thick=4.8, bevel=0.65))
        struts_r.append(make_faceted_diamond_gem_mm(sx - 4.0, sy1 + 8.0, 2.8, 5.2, z_base=0.0, z_girdle=4.4, z_apex=6.4))
    # Central gothic Banshee spire + faceted obsidian diamond bezel
    spire = make_orthogonal_4pt_star_mm(0.0, 32.0, 12.0, 24.0, 22.0, 4.4, 4.4, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 16.0, 9.0, 13.0, 6.4, 9.2, 3.6, 5.4, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 16.0, 3.5, 5.3, z_base=2.5, z_girdle=5.6, z_apex=8.2)
    flat = clip_flat_back_mm(band + mirror_x_union(union_all(struts_r)) + spire + bez + gem)
    brs = [_clean_bridge(0.0, 9.0, 10.4, 2.6, 8.6, "y"), _clean_bridge(-54.0, 5.0, 10.4, 2.6, 8.6, "y"), _clean_bridge(54.0, 5.0, 10.4, 2.6, 8.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=80.5, r_vert=135.0, bridges=None, max_edge_mm=2.1)


def _c010_quill_seal_brooch() -> mf.Manifold:
    # Sculpted Banshee bone-quill & octagonal incantation wax-seal collar brooch (68 x 96 x 9.6 mm)
    # Twin crossed sculpted C^2 acanthus-feather quills!
    qL = [(-26.0, -40.0), (-12.0, -12.0), (6.0, 14.0), (26.0, 42.0)]
    qR = [(-22.0, -42.0), (-4.0, -16.0), (18.0, 10.0), (30.0, 36.0)]
    quill_r = clip_flat_back_mm(build_sculpted_ribbon_mm(qL, qR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8), n_s=64, n_u=22, z_base=-0.5, min_tip_w_mm=1.6, name="log_quill"))
    # Central octagonal carved incantation seal with deep stepped rim & 8-pt Banshee rune star
    oct_o = _reg_poly(8, 24.0, 26.0, phase_deg=22.5)
    seal = _bev_poly(oct_o, z_thick=7.6, bevel=1.5, name="log_seal")
    ring = _ring_frame_poly(oct_o, 4.8, 0.0, 3.0, 9.0, "log_seal_r")
    star8 = make_radial_star_mm(0.0, 0.0, 8, 17.5, 12.5, 6.2, z_base=4.0, z_skirt=6.6, z_valley=8.0, z_apex=10.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 6.8, z_base=6.0, z_girdle=9.0, z_apex=11.6)
    eye = make_jump_ring_eyelet(0.0, -28.0, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.65)
    full = clip_flat_back(mirror_x_union(quill_r) + seal + ring + star8 + gem + eye, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 14.0, 8.2), (0.0, -14.0, 8.2)])
    return _ground(full, True)


def _c010_gothic_collar_torque() -> mf.Manifold:
    # Curved Banshee gothic lattice torque collar yoke (148 mm arc)
    xs = np.linspace(-74.0, 74.0, 13)
    y_top = 12.0 * np.cos(0.5 * math.pi * xs / 74.0) + 7.5
    y_bot = 10.0 * np.cos(0.5 * math.pi * xs / 74.0) - 9.5
    top_r = clip_flat_back_mm(build_sculpted_ribbon_mm(np.column_stack([xs, y_top - 3.2]), np.column_stack([xs, y_top + 3.2]), prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.65), n_s=72, n_u=20, z_base=-0.6))
    bot_r = clip_flat_back_mm(build_sculpted_ribbon_mm(np.column_stack([xs, y_bot - 3.2]), np.column_stack([xs, y_bot + 3.2]), prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.65), n_s=72, n_u=20, z_base=-0.6))
    # Interlocking diagonal gothic lattice bars between upper & lower torque rails!
    lat = []
    for k in range(-3, 3):
        x0, x1 = k * 22.0, (k + 1) * 22.0
        yt0 = 12.0 * math.cos(0.5 * math.pi * x0 / 74.0) + 7.5
        yb0 = 10.0 * math.cos(0.5 * math.pi * x0 / 74.0) - 9.5
        yt1 = 12.0 * math.cos(0.5 * math.pi * x1 / 74.0) + 7.5
        yb1 = 10.0 * math.cos(0.5 * math.pi * x1 / 74.0) - 9.5
        lat.append(_bev_bar((x0, yb0), (x1, yt1), width=3.4, z_thick=4.8, bevel=0.65))
        lat.append(_bev_bar((x0, yt0), (x1, yb1), width=3.4, z_thick=4.8, bevel=0.65))
    # Central drop diamond bezel
    ctr = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 16.0, 8.4, 11.4, 4.6, 6.4, z_base=0.0, z_skirt=2.4, z_ridge=7.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 6.3, z_base=3.0, z_girdle=6.0, z_apex=8.6)
    flat = clip_flat_back_mm(top_r + bot_r + union_all(lat) + ctr + gem)
    brs = [_clean_bridge(-48.0, 0.0, 10.4, 2.6, 10.0, "y"), _clean_bridge(48.0, 0.0, 10.4, 2.6, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=76.0, r_vert=155.0, bridges=None, max_edge_mm=2.1)


def _c010_banshee_belt_buckle() -> mf.Manifold:
    outer = np.array([[0.0, 24.0], [-28.0, 16.0], [-34.0, 0.0], [-28.0, -16.0], [0.0, -24.0], [28.0, -16.0], [34.0, 0.0], [28.0, 16.0]], dtype=np.float64)
    frame = _ring_frame_poly(outer, 7.6, 0.0, 2.4, 7.4, "log_belt_f")
    bar = _cbox(8.0, 40.0, 6.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 7.6, z_base=3.0, z_girdle=6.8, z_apex=9.2)
    rivs = mirror_x_union(
        make_domed_bead_mm(25.0, 13.0, 2.2, 2.2, z_base=3.0, z_foot=6.4, z_peak=8.0, n_ang=16, n_rad=5)
        + make_domed_bead_mm(25.0, -13.0, 2.2, 2.2, z_base=3.0, z_foot=6.4, z_peak=8.0, n_ang=16, n_rad=5)
    )
    return _ground(clip_flat_back(frame + bar + gem + rivs, 0.0), True)


def _c010_banshee_shoulder_epaulet() -> mf.Manifold:
    # Pierced Banshee gothic skeletal-rib & ink-quill curved shoulder mantle brooch (138 x 114 mm OPENWORK silhouette!)
    # Wide sweeping outer skeletal bone-ribcage arches framing LARGE open gothic lancet voids (NOT a solid trapezoid!)
    arch_oL = [(0.0, 46.0), (24.0, 50.0), (54.0, 38.0), (58.0, 8.0), (42.0, -24.0), (12.0, -42.0)]
    arch_oR = [(0.0, 38.0), (20.0, 41.0), (45.0, 30.0), (49.0, 6.0), (34.0, -19.0), (8.0, -35.0)]
    bone_arch = clip_flat_back_mm(build_sculpted_ribbon_mm(arch_oL, arch_oR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.0), n_s=72, n_u=22, z_base=-0.5, name="log_bone_arch"))
    # Twin soaring gothic acanthus ink-quill plumes sweeping horizontally out to X = ±74 mm!
    q1L = [(28.0, 34.0), (54.0, 44.0), (74.0, 32.0)]
    q1R = [(28.0, 25.0), (50.0, 33.0), (67.0, 23.0)]
    q2L = [(36.0, 14.0), (58.0, 16.0), (72.0, 4.0)]
    q2R = [(34.0, 5.0), (54.0, 7.0), (64.0, -3.0)]
    quills = (
        clip_flat_back_mm(build_sculpted_ribbon_mm(q1L, q1R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.0), n_s=48, n_u=18, z_base=-0.5, min_tip_w_mm=1.6, name="log_q1"))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(q2L, q2R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.4), n_s=44, n_u=18, z_base=-0.5, min_tip_w_mm=1.6, name="log_q2"))
    )
    # 2 curved skeletal rib struts spanning across the pierced gothic arch to the central vertical spine
    rib1 = _bev_bar((6.0, 20.0), (46.0, 28.0), width=4.8, z_thick=6.4, bevel=0.95)
    rib2 = _bev_bar((6.0, -6.0), (48.0, 4.0), width=5.0, z_thick=6.4, bevel=0.95)
    # Bridge anchor pads tucked strictly at the solid outer rib-arch intersections (±44, 6)
    anchor_pad = _bev_poly(_reg_poly(6, 11.5, 11.5, 90.0), z_thick=5.8, bevel=1.0).translate([44.0, 6.0, 0.0])
    # Central vertical gothic spine + elongated downward hanging lancet obsidian rune spire reaching Y = -62 mm!
    spine_L = [(0.0, 52.0), (-6.2, 18.0), (-5.8, -28.0), (0.0, -62.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(spine_L, [(-x, y) for x, y in spine_L], prof_baroque_keel(z_foot=2.4, z_peak_fn=8.6, sharpness=0.72), n_s=68, n_u=20, z_base=-0.5, min_tip_w_mm=2.2, name="log_spine"))
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 13.5, 22.0, 9.6, 15.8, 5.4, 9.4, z_base=0.0, z_skirt=3.6, z_ridge=9.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.3, 9.2, z_base=4.0, z_girdle=7.8, z_apex=11.4)
    pearls = mirror_x_union(
        make_domed_bead_mm(46.0, 32.0, 3.0, 3.0, z_base=2.5, z_foot=6.8, z_peak=9.4, n_ang=22, n_rad=7)
        + make_domed_bead_mm(44.0, 6.0, 3.2, 3.2, z_base=2.5, z_foot=6.6, z_peak=9.2, n_ang=22, n_rad=7)
    )
    flat = clip_flat_back_mm(mirror_x_union(bone_arch + quills + rib1 + rib2 + anchor_pad) + spine + bez + gem + pearls)
    brs = [_clean_bridge(-44.0, 6.0, 11.0, 2.8, 9.6, "y"), _clean_bridge(44.0, 6.0, 11.0, 2.8, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=68.0, r_vert=102.0, bridges=None, max_edge_mm=1.85)


def _c010_incantation_hem_medallion() -> mf.Manifold:
    outer = _reg_poly(8, 28.0, 28.0, phase_deg=22.5)
    body = _bev_poly(outer, z_thick=6.2, bevel=1.4, name="log_hem")
    ring = _ring_frame_poly(_reg_poly(8, 24.0, 24.0, 22.5), 4.2, 2.0, 5.4, 7.6, "log_hem_r")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 18.0, 18.0, 5.2, 5.2, z_base=3.0, z_skirt=5.8, z_valley=7.2, z_apex=9.4)
    m = clip_flat_back(body + ring + star, 0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 13.0, 8.2), (0.0, -13.0, 8.2)])
    return _ground(m, True)


def _c010_cloak_sash_buckle() -> mf.Manifold:
    outer = np.array([[-36.0, -24.0], [36.0, -24.0], [42.0, 0.0], [36.0, 24.0], [-36.0, 24.0], [-42.0, 0.0]])
    body = _bev_poly(outer, z_thick=7.4, bevel=1.5, name="log_sash")
    star = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.0, 7.6, z_base=3.0, z_skirt=6.6, z_valley=8.0, z_apex=10.6)
    sl_L = _bev_slot(6.4, 28.0, 0.0, 8.0, flare=0.8, cx=-31.0, cy=0.0)
    sl_R = _bev_slot(6.4, 28.0, 0.0, 8.0, flare=0.8, cx=31.0, cy=0.0)
    return _ground(clip_flat_back((body - sl_L - sl_R) + star, 0.0), True)


def _c010_bone_sleeve_plate() -> mf.Manifold:
    outer = np.array([[-28.0, -19.0], [28.0, -19.0], [35.0, 0.0], [28.0, 19.0], [-28.0, 19.0], [-35.0, 0.0]])
    body = _bev_poly(outer, z_thick=6.2, bevel=1.3, name="log_slv")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 14.0, 11.2, 9.8, 6.4, 5.6, z_base=2.5, z_skirt=5.4, z_ridge=8.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 5.5, z_base=4.2, z_girdle=7.0, z_apex=9.4)
    m = clip_flat_back(body + bez + gem, 0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground(m, True)


def build_c010_spec() -> dict:
    return {
        "code": "C010", "slug": "Logos", "name": "Logos (Banshee Lord)",
        "palette": ["#D4D8E0", "#1E1F28"],
        "plate_groups": [("main", "Banshee Bone-Silver Filigree & Crown", "#D4D8E0", 1), ("accent", "Midnight Onyx Hardware & Studs", "#1E1F28", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Banshee_Bone_Crown", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head / Wig Diadem", "mount": "3 pre-slotted MW_66 underside wig-clip bridges", "plate_group": "main", "builder": _c010_banshee_bone_crown},
            {"id": "H02", "slug": "Quill_And_Seal_Collar_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Upper Chest / Cloak Clasp", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c010_quill_seal_brooch},
            {"id": "H03", "slug": "Curved_Gothic_Collar_Torque", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Neck / High Gothic Collar", "mount": "2 pre-slotted 10.4mm underside collar bridges", "plate_group": "accent", "builder": _c010_gothic_collar_torque},
            {"id": "H04", "slug": "Curved_Banshee_Shoulder_Epaulets", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Mantle Shoulders", "mount": "2 pre-slotted 12mm underside shoulder strap bridges", "plate_group": "main", "builder": _c010_banshee_shoulder_epaulet},
            {"id": "P01", "slug": "Banshee_Waist_Belt_Buckle", "qty": 2, "symmetric": True, "zone": "Coat Waist Belt", "mount": "Open double-slot gothic belt frame", "plate_group": "accent", "builder": _c010_banshee_belt_buckle},
            {"id": "P02", "slug": "Gothic_Lattice_Cuff_Clasps", "qty": 2, "symmetric": True, "zone": "Coat Sleeve Cuffs", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "main", "builder": lambda: _make_cuff_clasp(44.0, 26.0, 5.4, "gothic")},
            {"id": "P03", "slug": "Geometric_Coat_Studs", "qty": 8, "symmetric": True, "zone": "Long Coat Hem & Lapels", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(18.0, 26.0, 5.0, "diamond_filigree")},
            {"id": "P04", "slug": "Incantation_Hem_Medallions", "qty": 2, "symmetric": True, "zone": "Cloak Tail & Sash Seals", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c010_incantation_hem_medallion},
            {"id": "P05", "slug": "Banshee_Cloak_Sash_Buckle", "qty": 1, "symmetric": True, "zone": "Cloak Front Sash Belt", "mount": "Twin beveled 28mm sash strap slots", "plate_group": "main", "builder": _c010_cloak_sash_buckle},
            {"id": "P06", "slug": "BoneScroll_Sleeve_Plates", "qty": 2, "symmetric": True, "zone": "Upper Sleeve Ornate Armor", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c010_bone_sleeve_plate},
        ],
    }


# ===========================================================================
# C011 — Młynar (Kazimierz)
# ===========================================================================
def _c011_kazimierz_knight_brooch() -> mf.Manifold:
    # Tall VERTICAL aristocratic Nearl tournament heater-shield lapel crest (64 x 100 x 10.6 mm) with high upright soaring Pegasus wings!
    shield = np.array([
        [-18.0, 26.0], [18.0, 26.0], [21.0, 10.0], [17.0, -16.0],
        [8.5, -36.0], [0.0, -46.0], [-8.5, -36.0], [-17.0, -16.0], [-21.0, 10.0],
    ], dtype=np.float64)
    base = _bev_poly(shield, z_thick=6.8, bevel=1.5, name="mly_shld")
    frame = _ring_frame_poly(shield, 4.4, 0.0, 2.6, 8.4, "mly_shld_f")
    # High upright soaring Pegasus wing-tips rising steeply vertically above the tall tournament shield (perpendicular L/R, zero twist!)
    w1L = [(11.5, 11.0), (19.0, 31.0), (26.5, 50.5)]
    w1R = [(19.5, 6.5), (27.0, 26.5), (30.5, 48.0)]
    w2L = [(12.5, -5.0), (21.5, 11.5), (29.0, 28.5)]
    w2R = [(20.0, -9.5), (28.5, 7.0), (32.5, 26.0)]
    wings = mirror_x_union(
        clip_flat_back_mm(build_sculpted_ribbon_mm(w1L, w1R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.2), n_s=48, n_u=18, z_base=-0.4, min_tip_w_mm=1.6))
        + clip_flat_back_mm(build_sculpted_ribbon_mm(w2L, w2R, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.6), n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6))
    )
    # Radiant 12-ray Kazimierz tournament sunburst crowning top of shield + vertical sculpted lance keel + bottom drop finial!
    sun = make_radial_star_mm(0.0, 32.0, 12, 18.0, 11.5, 6.2, z_base=0.0, z_skirt=2.4, z_valley=6.0, z_apex=9.2)
    lance_L = [(0.0, 20.0), (-3.8, -6.0), (0.0, -42.0)]
    lance = clip_flat_back_mm(build_sculpted_ribbon_mm(lance_L, [(-x, y) for x, y in lance_L], prof_baroque_keel(z_foot=5.0, z_peak_fn=10.2, sharpness=0.72), n_s=48, n_u=18, z_base=2.5, min_tip_w_mm=1.8))
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 12.0, 20.0, 8.6, 14.4, 4.8, 8.6, z_base=3.0, z_skirt=5.4, z_ridge=9.8, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.7, 8.4, z_base=5.0, z_girdle=8.4, z_apex=11.6)
    drop = make_domed_bead_mm(0.0, -47.0, 4.2, 5.2, z_base=-0.4, z_foot=2.8, z_peak=7.6, n_ang=24, n_rad=8)
    full = clip_flat_back(base + frame + wings + sun + lance + bez + gem + drop, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, -2.0), brooch_len=30.0, magnets_xy=[(0.0, 14.0, 8.2), (0.0, -20.0, 8.2)])
    return _ground(full, True)


def _c011_trench_ornate_buckle() -> mf.Manifold:
    # Heavy aristocratic Kazimierz trench-coat belt buckle (90 x 60 x 11.2 mm) with C^2 fluted crown rails & Nearl sword tongue
    outer = np.array([
        [-38.0, -28.0], [38.0, -28.0], [44.0, -20.0], [44.0, 20.0],
        [38.0, 28.0], [-38.0, 28.0], [-44.0, 20.0], [-44.0, -20.0],
    ], dtype=np.float64)
    frame = _ring_frame_poly(outer, 11.0, 0.0, 3.0, 9.2, "mly_buck_f")
    # Continuous C^2 concave-fluted Kazimierz architectural crown molding ribbons along top & bottom buckle rails!
    rL = [(-34.0, 19.5), (-16.0, 21.0), (0.0, 22.0)]
    rR = [(-34.0, 27.0), (-16.0, 28.2), (0.0, 29.0)]
    molding_t = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(rL), mirror_loop_L_to_R(rR), prof_concave_fluted_band(z_foot=5.8, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.2), n_s=60, n_u=20, z_base=2.5, name="mly_mold"))
    moldings = molding_t + molding_t.mirror([0.0, 1.0, 0.0])
    # Center crossbar with sculpted C^2 Nearl greatsword blade tongue & 4 corner domed knight rivets
    cbar = _cbox(10.5, 48.0, 8.8, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    bL = [(0.0, 24.0), (-4.0, 4.0), (-2.6, -24.0)]
    blade_t = clip_flat_back_mm(build_sculpted_ribbon_mm(bL, [(-x, y) for x, y in bL], prof_baroque_keel(z_foot=5.6, z_peak_fn=11.0, sharpness=0.72), n_s=52, n_u=20, z_base=2.0, name="mly_blade"))
    hilt = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 20.0, 20.0, 4.6, 5.0, z_base=3.0, z_skirt=6.8, z_valley=8.6, z_apex=11.2)
    rivs = mirror_x_union(
        make_domed_bead_mm(36.0, 20.0, 3.6, 3.6, z_base=4.0, z_foot=8.2, z_peak=10.8, n_ang=26, n_rad=9)
        + make_domed_bead_mm(36.0, -20.0, 3.6, 3.6, z_base=4.0, z_foot=8.2, z_peak=10.8, n_ang=26, n_rad=9)
        + make_domed_bead_mm(39.0, 0.0, 3.0, 3.0, z_base=4.0, z_foot=8.0, z_peak=10.2, n_ang=22, n_rad=7)
    )
    # Frame + center crossbar already forms twin crisp beveled 27 x 34 mm trench-belt slots!
    full = clip_flat_back(frame + moldings + cbar + blade_t + hilt + rivs, 0.0)
    return _symmetrize_x(full)


def _c011_curved_epaulet_clasp() -> mf.Manifold:
    outer = _subdiv_poly(np.array([
        [-46.0, -18.0], [34.0, -22.0], [46.0, -8.0], [46.0, 8.0],
        [34.0, 22.0], [-46.0, 18.0], [-50.0, 0.0],
    ], dtype=np.float64), 2.4)
    # Keep symmetric for clean L/R interchangeable shoulder print!
    outer_sym = _subdiv_poly(np.array([
        [-40.0, -20.0], [40.0, -20.0], [48.0, -8.0], [48.0, 8.0],
        [40.0, 20.0], [-40.0, 20.0], [-48.0, 8.0], [-48.0, -8.0],
    ], dtype=np.float64), 2.4)
    plate = _bev_poly(outer_sym, z_thick=6.2, bevel=1.5, name="mly_ep")
    # Triple longitudinal fluted knight armor ribs + radiant sunburst centerpiece + flanking buttons!
    ribs = union_all([_cbox(64.0, 3.4, 2.2, bevel=0.45, cx=0.0, cy=float(ry), z0=5.4) for ry in (-10.0, 0.0, 10.0)])
    sun = make_radial_star_mm(0.0, 0.0, 8, 13.5, 9.5, 5.2, z_base=3.0, z_skirt=6.0, z_valley=7.6, z_apex=9.8)
    btns = mirror_x_union(make_domed_bead_mm(34.0, 0.0, 4.4, 4.4, z_base=3.0, z_foot=6.2, z_peak=8.4, n_ang=24, n_rad=8))
    flat = clip_flat_back_mm(plate + ribs + sun + btns)
    brs = [_clean_bridge(-28.0, 0.0, 12.0, 2.8, 10.0, "y"), _clean_bridge(28.0, 0.0, 12.0, 2.8, 10.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=78.0, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def _c011_kazimierz_collar_pin() -> mf.Manifold:
    pts = np.array([[-18.0, -4.0], [-12.0, -9.0], [12.0, -9.0], [18.0, -4.0], [21.0, 0.0], [18.0, 4.0], [12.0, 9.0], [-12.0, 9.0], [-18.0, 4.0], [-21.0, 0.0]])
    base = _bev_poly(pts, z_thick=5.4, bevel=1.0, name="mly_col")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 7.2, 7.2, 3.4, 2.6, z_base=2.4, z_skirt=4.8, z_valley=5.8, z_apex=7.2)
    m = clip_flat_back(base + star, 0.0)
    m = apply_magnet_pocket(m, 0.0, 0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, -10.5, 0.0, bar_width=2.6, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.4, pocket_len=2.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, 10.5, 0.0, bar_width=2.6, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.4, pocket_len=2.0, axis="y")
    return _ground(m, True)


def build_c011_spec() -> dict:
    return {
        "code": "C011", "slug": "Mlynar", "name": "Młynar (Kazimierz)",
        "palette": ["#DDB34E", "#2C2E36"],
        "plate_groups": [("main", "Kazimierz Radiant Gold Heraldry", "#DDB34E", 1), ("accent", "Trench Slate Buckles & Epaulets", "#2C2E36", 2)],
        "parts": [
            {"id": "H01", "slug": "Kazimierz_KnightCrest_Lapel_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Trench Coat Lapel", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c011_kazimierz_knight_brooch},
            {"id": "H02", "slug": "TrenchCoat_Ornate_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Trench Coat Waist Belt", "mount": "Twin beveled 36mm trench-belt slots", "plate_group": "main", "builder": _c011_trench_ornate_buckle},
            {"id": "H03", "slug": "Curved_Armored_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Coat Shoulders", "mount": "2 pre-slotted 12mm underside shoulder strap bridges", "plate_group": "accent", "builder": _c011_curved_epaulet_clasp},
            {"id": "P01", "slug": "Kazimierz_Collar_Pins", "qty": 2, "symmetric": True, "zone": "High Coat Collar", "mount": "Rear Ø6x2mm magnet pocket + twin stitch tunnels", "plate_group": "main", "builder": _c011_kazimierz_collar_pin},
            {"id": "P02", "slug": "Kazimierz_Pocket_Crest_Badge", "qty": 1, "symmetric": True, "zone": "Breast Pocket", "mount": "Rear brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(44.0, 50.0, shape="shield", z_thick=5.6, emblem_style="star", mount="brooch_magnet")},
            {"id": "P03", "slug": "Trench_Cuff_Buttons", "qty": 6, "symmetric": True, "zone": "Coat Front & Sleeve Cuffs", "mount": "Flush Z=0 shank sew-in stitch tunnel", "plate_group": "accent", "builder": lambda: _make_ornate_coat_button(22.0, 5.6, "knight_star4")},
        ],
    }


# ===========================================================================
# C012 — Muelsyse (Rhine Lab)
# ===========================================================================
def _c012_rhine_lab_hex_badge() -> mf.Manifold:
    # Precision hexagonal Rhine Lab scientific crest (68 x 76 x 8.8 mm) with molecular ring & crystal core
    outer = _reg_poly(6, 34.0, 38.0, phase_deg=90.0)
    plaque = _bev_poly(outer, z_thick=7.0, bevel=1.6, name="mue_hex")
    inner_bay = _offset_in(outer, 5.6)
    bay_top = _offset_in(outer, 4.4)
    bay = make_prism_from_rings([inner_bay, bay_top, bay_top], [4.0, 7.1, 9.5], close_bot_pt=[0, 0, 4.0], close_top_pt=[0, 0, 9.5])
    # Precision circular orbital science ring + 3 C^2 hydro-orbital arcs + molecular bonds + domed corner rivets!
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ro = np.column_stack([21.5 * np.cos(ang), 21.5 * np.sin(ang)])
    ri = np.column_stack([17.2 * np.cos(ang), 17.2 * np.sin(ang)])
    orb = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=3.0, z_outer_lip=5.2, z_ridge=8.2, z_inner_lip=5.2, name="mue_orb")
    # 3 sweeping C^2 hydro-orbital scientific wave arcs hugging the orbital ring
    arc_t = np.linspace(math.radians(38.0), math.radians(142.0), 11)
    arc_o = np.column_stack([26.2 * np.cos(arc_t), 26.2 * np.sin(arc_t)])
    arc_i = np.column_stack([22.2 * np.cos(arc_t), 22.2 * np.sin(arc_t)])
    arc_0 = clip_flat_back_mm(build_sculpted_ribbon_mm(arc_i, arc_o, prof_concave_fluted_band(z_foot=4.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=6.0), n_s=40, n_u=16, z_base=3.0, name="mue_arc"))
    bonds = union_all([
        arc_0.rotate([0.0, 0.0, k * 120.0])
        + _bev_bar((0.0, 0.0), (20.0 * math.cos(math.radians(a)), 20.0 * math.sin(math.radians(a))), width=3.2, z_thick=7.2, bevel=0.55)
        + make_domed_bead_mm(19.4 * math.cos(math.radians(a)), 19.4 * math.sin(math.radians(a)), 3.4, 3.4, z_base=4.0, z_foot=7.0, z_peak=9.2, n_ang=24, n_rad=8)
        for k, a in enumerate((90.0, 210.0, 330.0))
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.0, 14.0, 7.6, 9.8, 4.2, 5.6, z_base=3.2, z_skirt=5.4, z_ridge=8.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.1, 5.5, z_base=4.6, z_girdle=7.4, z_apex=10.2)
    rivs = union_all([make_domed_bead_mm(float(p[0]), float(p[1]), 2.1, 2.1, z_base=4.6, z_foot=6.8, z_peak=8.2, n_ang=22, n_rad=7) for p in _offset_in(outer, 2.8)])
    full = clip_flat_back((plaque - bay) + orb + bonds + bez + gem + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 16.0, 8.2), (0.0, -16.0, 8.2)])
    return _symmetrize_x(full)


def _c012_curved_water_droplet_hairclip() -> mf.Manifold:
    # Curved crystal water-droplet hairclip (80 x 46 mm) with sculpted C^2 ripple ribbons & faceted hydro-gem!
    # Sweeping mirrored C^2 water-wave framing ribbons
    w1_L = [(-38.0, 0.0), (-20.0, 18.0), (0.0, 22.0)]
    w1_R = [(-34.0, -5.0), (-17.0, 11.0), (0.0, 14.0)]
    w2_L = [(-38.0, 0.0), (-18.0, -12.0), (0.0, -16.0)]
    w2_R = [(-34.0, 5.0), (-15.0, -7.0), (0.0, -10.0)]
    top_wave = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(w1_L), mirror_loop_L_to_R(w1_R), prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.2, z_floor=4.2), n_s=64, n_u=22, z_base=-0.6))
    bot_wave = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(w2_L), mirror_loop_L_to_R(w2_R), prof_baroque_keel(z_foot=1.8, z_peak_fn=5.6, sharpness=0.60), n_s=64, n_u=20, z_base=-0.6))
    # Central backing & faceted translucent-look water-drop jewel bezel
    hub = _bev_poly(_reg_poly(28, 22.0, 15.0), z_thick=4.2, bevel=0.6)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 13.0, 17.5, 9.2, 12.6, 5.2, 7.6, z_base=0.0, z_skirt=2.6, z_ridge=7.6, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.1, 7.5, z_base=3.0, z_girdle=6.4, z_apex=9.2)
    drops = mirror_x_union(make_domed_bead_mm(22.0, 3.0, 4.4, 3.6, z_base=0.0, z_foot=3.2, z_peak=6.8, n_ang=22, n_rad=8) + make_domed_bead_mm(32.0, 0.0, 3.0, 3.0, z_base=0.0, z_foot=2.8, z_peak=5.8, n_ang=18, n_rad=6))
    flat = clip_flat_back_mm(top_wave + bot_wave + hub + bez + gem + drops)
    br = _clean_bridge(0.0, 0.0, 10.4, 2.6, 10.0, "y")
    return apply_mw99_dome_wrap(flat + br, r_horiz=82.0, r_vert=130.0, bridges=None, max_edge_mm=2.1)


def _c012_faceted_crystal_waist_clasp() -> mf.Manifold:
    # Sleek futuristic faceted Rhine Lab waist clasp (84 x 50 x 10.8 mm) with C^2 hydro-ripple ribbons & emerald-cut crystal!
    outer = np.array([
        [-34.0, -24.0], [34.0, -24.0], [42.0, -10.0], [42.0, 10.0],
        [34.0, 24.0], [-34.0, 24.0], [-42.0, 10.0], [-42.0, -10.0],
    ], dtype=np.float64)
    body = _bev_poly(outer, z_thick=7.4, bevel=1.6, name="mue_waist")
    # Sweeping mirrored C^2 hydro-ripple filigree bands framing the emerald-cut crystal!
    rL = [(14.0, 16.0), (24.0, 10.0), (26.0, 0.0), (24.0, -10.0), (14.0, -16.0)]
    rR = [(10.0, 13.0), (19.0, 8.0), (21.0, 0.0), (19.0, -8.0), (10.0, -13.0)]
    ripples = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(rL, rR, prof_concave_fluted_band(z_foot=5.4, z_rim_in=8.6, z_rim_out=8.8, z_floor=7.0), n_s=56, n_u=20, z_base=3.0, name="mue_rip")))
    # Multi-facet emerald-cut crystal centerpiece with deep V-groove border!
    crys_o = _reg_poly(8, 17.5, 15.0, phase_deg=22.5)
    crys_m = crys_o * 0.68
    crys_t = crys_o * 0.40
    crys = make_prism_from_rings([crys_o, crys_m, crys_t], [5.4, 8.8, 10.6], close_bot_pt=[0, 0, 5.4], close_top_pt=[0, 0, 11.0], name="mue_crys")
    sl_L = _bev_slot(6.4, 28.0, 0.0, 8.0, flare=0.8, cx=-31.5, cy=0.0)
    sl_R = _bev_slot(6.4, 28.0, 0.0, 8.0, flare=0.8, cx=31.5, cy=0.0)
    drops = mirror_x_union(
        make_domed_bead_mm(22.0, 16.5, 2.6, 2.6, z_base=5.0, z_foot=7.4, z_peak=9.0, n_ang=22, n_rad=7)
        + make_domed_bead_mm(22.0, -16.5, 2.6, 2.6, z_base=5.0, z_foot=7.4, z_peak=9.0, n_ang=22, n_rad=7)
    )
    full = clip_flat_back((body - sl_L - sl_R) + ripples + crys + drops, 0.0)
    return _symmetrize_x(full)


def _c012_lab_collar_clip() -> mf.Manifold:
    outer = _reg_poly(6, 18.0, 16.0, phase_deg=90.0)
    body = _bev_poly(outer, z_thick=5.6, bevel=1.1, name="mue_col")
    ring = _ring_frame_poly(_reg_poly(6, 14.5, 13.0, 90.0), 2.8, 2.0, 5.0, 6.4, "mue_col_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.6, z_base=2.5, z_girdle=5.6, z_apex=7.6)
    bolts = union_all([_hex_bolt(float(p[0]), float(p[1]), 1.45, 3.2, 6.0) for p in _offset_in(outer, 2.4)])
    m = clip_flat_back(body + ring + gem + bolts, 0.0)
    m = apply_click_in_clip_slot(m, 0.0, 2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    return _ground(m, True)


def build_c012_spec() -> dict:
    return {
        "code": "C012", "slug": "Muelsyse", "name": "Muelsyse (Rhine Lab)",
        "palette": ["#A6E04E", "#E6ECF2"],
        "plate_groups": [("main", "Rhine Lab White Hardware & ID Holder", "#E6ECF2", 1), ("accent", "Bio-Crystal Lime Accents & Hairclips", "#A6E04E", 2)],
        "parts": [
            {"id": "H01", "slug": "RhineLab_Hex_Precision_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Lab Coat Lapel / Chest", "mount": "Rear 30mm brooch pin bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c012_rhine_lab_hex_badge},
            {"id": "H02", "slug": "Curved_WaterDroplet_Hairclips", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Side Hair / Wig", "mount": "Pre-slotted MW_66 underside hair-clip bridge", "plate_group": "accent", "builder": _c012_curved_water_droplet_hairclip},
            {"id": "H03", "slug": "Faceted_Crystal_Waist_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Coat Waist Belt", "mount": "Twin beveled 28mm strap slots", "plate_group": "accent", "builder": _c012_faceted_crystal_waist_clasp},
            {"id": "P01", "slug": "RhineLab_ID_Card_Holder", "qty": 1, "symmetric": True, "shared_utility": True, "zone": "Lab Lanyard (CR80 54x86mm)", "mount": "Top beveled 16.5mm lanyard slot", "plate_group": "main", "builder": lambda: make_tactical_id_card_holder(54.0, 86.0, orientation="vertical", bevel_style="corporate_clean")},
            {"id": "P02", "slug": "RhineLab_Collar_Clips", "qty": 2, "symmetric": True, "zone": "Shirt & Coat Collar Tips", "mount": "Hidden rear collar clip tang slot", "plate_group": "main", "builder": _c012_lab_collar_clip},
            {"id": "P03", "slug": "Lab_Cuff_Trim_Plates", "qty": 2, "symmetric": True, "zone": "Coat Sleeve Cuffs", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "accent", "builder": lambda: _make_cuff_clasp(48.0, 18.0, 5.2, "crystal")},
        ],
    }


# ===========================================================================
# C013 — Shu, Ling & Dusk (Sui Siblings Hardware Kit)
# ===========================================================================
def _c013_sui_jade_cloud_hairpin() -> mf.Manifold:
    # Carved Yan jade ruyi cloud-scroll ceremonial hairpin (60 x 154 x 8.4 mm)
    # Tapered hair-stick shaft (-Y = -92 .. +18 mm) with turned grip rings
    shL = [(-2.0, -92.0), (-3.8, -42.0), (-4.6, 0.0), (-5.2, 20.0)]
    shR = [(2.0, -92.0), (3.8, -42.0), (4.6, 0.0), (5.2, 20.0)]
    shaft = clip_flat_back_mm(build_sculpted_ribbon_mm(shL, shR, prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 4.8 + 2.2 * s, sharpness=0.52), n_s=56, n_u=20, z_base=-0.4, min_tip_w_mm=2.6, name="sui_shaft"))
    # Ornate ruyi auspicious-cloud scroll head centered at Y = +34 mm!
    cl_L = [(0.0, 56.0), (14.0, 58.0), (28.0, 48.0), (26.0, 32.0), (12.0, 26.0)]
    cl_R = [(0.0, 49.0), (11.0, 51.0), (21.0, 44.0), (19.0, 34.0), (10.0, 31.0)]
    cloud = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(cl_L, cl_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4), n_s=56, n_u=22, z_base=-0.5, name="sui_cloud")))
    # Openwork carved jade ring + central faceted diamond seal + flanking tassel bead eyelets!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([19.0 * np.cos(ang), 34.0 + 19.0 * np.sin(ang)])
    ri = np.column_stack([12.5 * np.cos(ang), 34.0 + 12.5 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=7.6, z_inner_lip=2.4, name="sui_jring")
    bez = make_beveled_diamond_bezel_mm(0.0, 34.0, 10.5, 13.0, 7.2, 9.2, 4.0, 5.4, z_base=0.0, z_skirt=2.8, z_ridge=8.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 34.0, 3.9, 5.3, z_base=3.4, z_girdle=7.2, z_apex=10.2)
    collar_b = union_all([make_domed_bead_mm(0.0, cy, 5.6, 2.4, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=22, n_rad=7) for cy in (12.0, 4.0, -4.0)])
    eyes = mirror_x_union(make_jump_ring_eyelet(25.0, 26.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.65))
    return _ground(clip_flat_back(shaft + cloud + ring + bez + gem + collar_b + eyes, 0.0), True)


def _c013_yan_hex_waist_medallion() -> mf.Manifold:
    # Openwork hexagonal Yan Sui waist jade medallion (74 x 96 x 10.6 mm)
    outer = _reg_poly(6, 36.0, 40.0, phase_deg=90.0)
    frame_o = _ring_frame_poly(outer, 6.2, 0.0, 2.6, 8.2, "yan_hex_o")
    inner_hex = _reg_poly(6, 21.0, 24.0, phase_deg=90.0)
    frame_i = _ring_frame_poly(inner_hex, 4.4, 0.0, 2.2, 7.4, "yan_hex_i")
    # 6 Yan geometric fretwork struts + 6 sculpted C^2 ruyi-cloud scroll brackets + 6 domed jade corner pearls!
    r_arc_t = np.linspace(math.radians(42.0), math.radians(78.0), 9)
    r_arc_o = np.column_stack([28.5 * np.cos(r_arc_t), 31.5 * np.sin(r_arc_t)])
    r_arc_i = np.column_stack([24.0 * np.cos(r_arc_t), 26.8 * np.sin(r_arc_t)])
    ruyi_q = clip_flat_back_mm(build_sculpted_ribbon_mm(r_arc_i, r_arc_o, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8), n_s=32, n_u=14, z_base=0.0, name="yan_ruyi"))
    ruyi_scrolls = mirror_x_union(ruyi_q + ruyi_q.mirror([0.0, 1.0, 0.0]))
    struts = union_all([
        _bev_bar((float(inner_hex[k, 0]), float(inner_hex[k, 1])), (float(outer[k, 0]), float(outer[k, 1])), width=4.4, z_thick=7.0, bevel=0.8)
        + make_domed_bead_mm(0.90 * float(outer[k, 0]), 0.90 * float(outer[k, 1]), 3.0, 3.0, z_base=2.5, z_foot=7.2, z_peak=9.6, n_ang=26, n_rad=9)
        for k in range(6)
    ])
    # Central solid backing disc + carved Sui cloud-star medallion
    core_back = _bev_poly(_reg_poly(6, 18.5, 21.0, 90.0), z_thick=4.6, bevel=0.6)
    star = make_radial_star_mm(0.0, 0.0, 6, 15.0, 11.5, 6.2, z_base=2.5, z_skirt=5.0, z_valley=7.0, z_apex=9.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.4, z_base=4.5, z_girdle=7.8, z_apex=10.6)
    # Top & bottom tassel eyelets welded cleanly into hexagonal tips
    e_top = make_jump_ring_eyelet(0.0, 42.0, outer_r=5.6, hole_r=2.6, z_base=0.0, z_top=5.2, bevel=0.75)
    e_bot = make_jump_ring_eyelet(0.0, -42.0, outer_r=5.6, hole_r=2.6, z_base=0.0, z_top=5.2, bevel=0.75)
    full = clip_flat_back(frame_o + frame_i + ruyi_scrolls + struts + core_back + star + gem + e_top + e_bot, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _symmetrize_x(full)


def _c013_curved_collar_frog_clasp() -> mf.Manifold:
    # Curved Chinese ruyi-knot & jade-plaque collar frog-clasp (78 x 44 mm)
    # Continuous mirrored C^2 braided-knot loops!
    k1L = [(-38.0, 0.0), (-26.0, 16.0), (-12.0, 12.0), (0.0, 18.0)]
    k1R = [(-33.0, -4.0), (-22.0, 10.0), (-10.0, 6.0), (0.0, 11.0)]
    k2L = [(-38.0, 0.0), (-26.0, -16.0), (-12.0, -12.0), (0.0, -18.0)]
    k2R = [(-33.0, 4.0), (-22.0, -10.0), (-10.0, -6.0), (0.0, -11.0)]
    top_k = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(k1L), mirror_loop_L_to_R(k1R), prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.2, z_rim_out=6.6, z_floor=4.6), n_s=68, n_u=22, z_base=-0.6))
    bot_k = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(k2L), mirror_loop_L_to_R(k2R), prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.2, z_rim_out=6.6, z_floor=4.6), n_s=68, n_u=22, z_base=-0.6))
    # Central carved jade plaque & domed cabochon button
    plq = _bev_poly(_reg_poly(8, 16.0, 14.0, 22.5), z_thick=5.4, bevel=1.0)
    cab = make_domed_bead_mm(0.0, 0.0, 8.2, 8.2, z_base=2.5, z_foot=5.2, z_peak=9.2, n_ang=32, n_rad=10)
    ends = mirror_x_union(make_domed_bead_mm(25.0, 0.0, 4.6, 4.6, z_base=0.0, z_foot=3.2, z_peak=6.6, n_ang=22, n_rad=7))
    flat = clip_flat_back_mm(top_k + bot_k + plq + cab + ends)
    brs = [_clean_bridge(-24.0, 0.0, 10.4, 2.6, 9.6, "y"), _clean_bridge(24.0, 0.0, 10.4, 2.6, 9.6, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=86.0, r_vert=148.0, bridges=None, max_edge_mm=2.1)


def _c013_jade_scroll_finial() -> mf.Manifold:
    pts = np.array([[-6.5, -20.0], [6.5, -20.0], [9.5, -8.0], [8.5, 10.0], [5.5, 18.0], [-5.5, 18.0], [-8.5, 10.0], [-9.5, -8.0]])
    body = _bev_poly(pts, z_thick=6.2, bevel=1.3, name="sui_fin")
    bands = union_all([_cbox(17.5, 2.8, 2.0, bevel=0.4, cx=0.0, cy=float(by), z0=5.0) for by in (-10.0, 6.0)])
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.4, 6.2, z_base=3.0, z_girdle=6.2, z_apex=8.2)
    eye = make_jump_ring_eyelet(0.0, 21.0, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.65)
    return _ground(clip_flat_back(body + bands + gem + eye, 0.0), True)


def _c013_yan_bell_drop() -> mf.Manifold:
    pts = np.array([[0.0, 14.0], [-7.5, 8.0], [-11.5, -10.0], [-7.0, -14.0], [0.0, -11.5], [7.0, -14.0], [11.5, -10.0], [7.5, 8.0]])
    bell = _bev_poly(pts, z_thick=6.8, bevel=1.4, peak_add=0.6, name="sui_bell")
    clapper = make_domed_bead_mm(0.0, -13.5, 3.6, 3.6, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=22, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 16.5, outer_r=4.4, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.65)
    return _ground(clip_flat_back(bell + clapper + eye, 0.0), True)


def _c013_sui_jade_talisman_plaque() -> mf.Manifold:
    # Carved Sui jade rectangular/octagonal hanging collar-sash plaque (64 x 86 x 8.8 mm, prominent in C013 DokiDoki-SR ref!)
    outer = np.array([[-24.0, -40.0], [24.0, -40.0], [32.0, -30.0], [32.0, 30.0], [24.0, 40.0], [-24.0, 40.0], [-32.0, 30.0], [-32.0, -30.0]], dtype=np.float64)
    base = _bev_poly(outer, z_thick=6.6, bevel=1.5, name="sui_tal_b")
    frame = _ring_frame_poly(outer, 5.2, 0.0, 2.6, 8.2, "sui_tal_f")
    # Twin mirrored C^2 ruyi cloud-scroll brackets inside plaque + central carved jade cabochon
    cL = [(6.0, 28.0), (20.0, 20.0), (22.0, 0.0), (20.0, -20.0), (6.0, -28.0)]
    cR = [(3.0, 22.0), (14.5, 16.0), (16.5, 0.0), (14.5, -16.0), (3.0, -22.0)]
    scrolls = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(cL, cR, prof_concave_fluted_band(z_foot=4.2, z_rim_in=8.0, z_rim_out=8.2, z_floor=6.2), n_s=56, n_u=20, z_base=2.0)))
    cab = make_domed_bead_mm(0.0, 0.0, 10.5, 14.5, z_base=3.0, z_foot=6.2, z_peak=10.2, n_ang=32, n_rad=10)
    e_top = make_jump_ring_eyelet(0.0, 42.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.0, bevel=0.7)
    e_bot = make_jump_ring_eyelet(0.0, -42.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.0, bevel=0.7)
    full = clip_flat_back(base + frame + scrolls + cab + e_top + e_bot, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 18.0, 8.2), (0.0, -18.0, 8.2)])
    return _ground(full, True)


def _c013_yan_sash_clasp() -> mf.Manifold:
    outer = np.array([[-26.0, -16.0], [26.0, -16.0], [32.0, 0.0], [26.0, 16.0], [-26.0, 16.0], [-32.0, 0.0]])
    body = _bev_poly(outer, z_thick=6.0, bevel=1.3, name="sui_sash")
    cab = make_domed_bead_mm(0.0, 0.0, 8.5, 8.5, z_base=3.0, z_foot=5.8, z_peak=8.4, n_ang=28, n_rad=9)
    beads = mirror_x_union(make_domed_bead_mm(18.0, 0.0, 3.6, 3.6, z_base=3.0, z_foot=5.8, z_peak=7.6, n_ang=20, n_rad=7))
    m = clip_flat_back(body + cab + beads, 0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)])
    return _ground(m, True)


def build_c013_spec() -> dict:
    return {
        "code": "C013", "slug": "Sui_Siblings", "name": "Shu, Ling & Dusk (Sui Siblings Hardware Kit)",
        "palette": ["#5BBF98", "#D9B45A"],
        "plate_groups": [("main", "Carved Yan Jade Crests & Hairpin", "#5BBF98", 1), ("accent", "Imperial Gold Plaques & Bell Drops", "#D9B45A", 2)],
        "flagged": [
            {"name": "Sui Dragon Horns", "print_qty": 2, "reason": "Organic curved branching Eastern dragon antlers (Shu/Ling/Dusk) — flagged for manual sculpt / EVA craft (0 Tripo).", "ref_file": "05_sui_siblings_dokidoki_sr_flatlay.jpg", "crop_frac": (0.38, 0.76, 0.66, 0.99)},
            {"name": "Sculpted Sui Dragon Tail", "print_qty": 1, "reason": "Large organic sinuous scaled dragon tail — craft in articulated EVA foam / plush core (0 Tripo).", "ref_file": "01_sui_siblings_dokidoki_sr_gallery.jpg", "crop_frac": (0.22, 0.62, 0.99, 0.98)},
        ],
        "parts": [
            {"id": "H01", "slug": "Sui_Jade_CloudScroll_Hairpin", "qty": 1, "hero": True, "symmetric": True, "zone": "Hair Bun Kanzashi Fork", "mount": "Self-anchoring ceremonial hair-fork + tassel eyelets", "plate_group": "main", "builder": _c013_sui_jade_cloud_hairpin},
            {"id": "H02", "slug": "Yan_Hex_Waist_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Jade Pendant Plaque", "mount": "Rear 28mm brooch bay + Ø8x2mm magnet + top/bottom eyelets", "plate_group": "main", "builder": _c013_yan_hex_waist_medallion},
            {"id": "H03", "slug": "Curved_Collar_Frog_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Hanfu / Robe Collar Closure", "mount": "2 pre-slotted 10.4mm underside collar sew-in bridges", "plate_group": "accent", "builder": _c013_curved_collar_frog_clasp},
            {"id": "H04", "slug": "Sui_Jade_Talisman_Plaque", "qty": 2, "hero": True, "symmetric": True, "zone": "Collar Chain & Hip Hanging Jade", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnets + eyelets", "plate_group": "main", "builder": _c013_sui_jade_talisman_plaque},
            {"id": "P01", "slug": "Jade_Scroll_Finials", "qty": 4, "symmetric": True, "zone": "Sash & Ribbon Finial Weights", "mount": "Reinforced top jump-ring eyelet", "plate_group": "main", "builder": _c013_jade_scroll_finial},
            {"id": "P02", "slug": "Yan_Sacred_Bell_Drops", "qty": 4, "symmetric": True, "zone": "Waist & Hairpin Dangles", "mount": "Reinforced top jump-ring eyelet", "plate_group": "accent", "builder": _c013_yan_bell_drop},
            {"id": "P03", "slug": "Sui_Sleeve_Diamond_Pins", "qty": 4, "symmetric": True, "zone": "Wide Sleeves & Collar Lattice", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(22.0, 22.0, 5.4, "oct_gem")},
            {"id": "P04", "slug": "Yan_CloudKnot_Sash_Clasp", "qty": 2, "symmetric": True, "zone": "Obi & Ribbon Sash Clasp", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c013_yan_sash_clasp},
        ],
    }


# ===========================================================================
# C014 — Hoshiguma (LGD / The Breacher)
# ===========================================================================
def _c014_lgd_shoulder_armor_guard() -> mf.Manifold:
    # Heavy curved LGD riot-guard tactical shoulder pauldron (136 x 96 mm)
    outer = _subdiv_poly(np.array([
        [0.0, 48.0], [-46.0, 38.0], [-68.0, 12.0], [-62.0, -28.0],
        [-34.0, -46.0], [0.0, -48.0], [34.0, -46.0], [62.0, -28.0],
        [68.0, 12.0], [46.0, 38.0],
    ], dtype=np.float64), 2.8)
    base = _bev_poly(outer, z_thick=6.2, bevel=1.8, name="hosh_shld_b")
    # Layered tactical armor chevron ridge + hexagonal LGD riot-shield center boss + 6 socket hex bolts!
    layer2 = _subdiv_poly(np.array([
        [0.0, 34.0], [-44.0, 22.0], [-48.0, -8.0], [-24.0, -24.0],
        [0.0, -18.0], [24.0, -24.0], [48.0, -8.0], [44.0, 22.0],
    ], dtype=np.float64), 2.6)
    armor2 = _bev_poly(layer2, z_thick=8.8, bevel=1.8, z_base=1.0, name="hosh_shld_l2")
    # Raised hexagonal LGD emblem boss & twin angled cooling louvers
    hex_em = _bev_poly(_reg_poly(6, 18.0, 18.0, 90.0), z_thick=10.6, bevel=1.4, z_base=3.0)
    tri_core = make_radial_star_mm(0.0, 0.0, 3, 13.5, 13.5, 6.2, z_base=6.0, z_skirt=9.8, z_valley=10.8, z_apex=12.6, phase_deg=90.0)
    vents = mirror_x_union(union_all([_cbox(16.0, 3.2, 2.4, bevel=0.4, cx=34.0, cy=float(vy), z0=7.4) for vy in (-4.0, 4.0, 12.0)]))
    bolts = mirror_x_union(
        _hex_bolt(48.0, 24.0, 2.8, 4.5, 7.4) + _hex_bolt(52.0, -16.0, 2.8, 4.5, 7.4) + _hex_bolt(24.0, -34.0, 2.8, 4.5, 7.4)
    )
    flat = clip_flat_back_mm((base + armor2 - vents) + hex_em + tri_core + bolts)
    brs = [_clean_bridge(0.0, 26.0, 14.0, 3.0, 11.0, "x"), _clean_bridge(-42.0, -10.0, 14.0, 3.0, 11.0, "y"), _clean_bridge(42.0, -10.0, 14.0, 3.0, 11.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=74.0, r_vert=116.0, bridges=None, max_edge_mm=1.85)


def _c014_oni_triangle_belt_buckle() -> mf.Manifold:
    # Iconic Hoshiguma Hannya triangular-shield belt buckle (86 x 78 x 11.2 mm)
    # 3-bladed beveled rotary shield silhouette + central deep V-groove Oni-eye diamond gem!
    tri_pts = []
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        a_l = a - math.radians(22.0)
        a_r = a + math.radians(22.0)
        a_m = a + math.radians(60.0)
        tri_pts.append((43.0 * math.cos(a), 43.0 * math.sin(a)))
        tri_pts.append((36.0 * math.cos(a_r), 36.0 * math.sin(a_r)))
        tri_pts.append((25.0 * math.cos(a_m), 25.0 * math.sin(a_m)))
        tri_pts.append((36.0 * math.cos(a_l + math.radians(120.0)), 36.0 * math.sin(a_l + math.radians(120.0))))
    outer = _ccw(np.asarray(tri_pts, dtype=np.float64))
    # Build clean symmetrical 9-vertex chamfered Hannya triangle
    hannya_pts = []
    for k in range(3):
        a = math.radians(90.0 + k * 120.0)
        hannya_pts.append((44.0 * math.cos(a - 0.12), 44.0 * math.sin(a - 0.12)))
        hannya_pts.append((44.0 * math.cos(a + 0.12), 44.0 * math.sin(a + 0.12)))
        hannya_pts.append((26.0 * math.cos(a + math.pi / 3.0), 26.0 * math.sin(a + math.pi / 3.0)))
    outer_clean = _ccw(np.asarray(hannya_pts, dtype=np.float64))
    body = _bev_poly(outer_clean, z_thick=9.0, bevel=2.0, name="hosh_hannya")
    frame = _ring_frame_poly(outer_clean, 6.4, 0.0, 3.2, 10.6, "hosh_han_f")
    # 3 sculpted C^2 spinning Hannya shield-blade keels radiating from center + 6 domed armor rivets!
    blade_unit_L = [(0.0, 2.0), (-5.2, 14.0), (-3.8, 28.0), (0.0, 38.0)]
    blade_unit_R = [(0.0, 2.0), (5.2, 14.0), (3.8, 28.0), (0.0, 38.0)]
    blade_0 = clip_flat_back_mm(build_sculpted_ribbon_mm(blade_unit_L, blade_unit_R, prof_baroque_keel(z_foot=7.4, z_peak_fn=11.4, sharpness=0.72), n_s=44, n_u=18, z_base=5.0, min_tip_w_mm=2.0, name="hosh_blade"))
    blades = union_all([
        blade_0.rotate([0.0, 0.0, k * 120.0])
        + make_domed_bead_mm(32.0 * math.cos(math.radians(90.0 + k * 120.0)), 32.0 * math.sin(math.radians(90.0 + k * 120.0)), 3.0, 3.0, z_base=6.0, z_foot=9.8, z_peak=11.8, n_ang=22, n_rad=7)
        + make_domed_bead_mm(22.0 * math.cos(math.radians(150.0 + k * 120.0)), 22.0 * math.sin(math.radians(150.0 + k * 120.0)), 2.5, 2.5, z_base=6.0, z_foot=9.2, z_peak=11.0, n_ang=20, n_rad=6)
        for k in range(3)
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 14.5, 10.2, 10.2, 5.8, 5.8, z_base=2.0, z_skirt=6.6, z_ridge=11.8, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.7, 5.7, z_base=6.0, z_girdle=9.8, z_apex=13.2)
    # Recessed back strap pass-through channel + twin Ø8.2mm magnets for belt lock!
    full = clip_flat_back(body + frame + blades + bez + gem, 0.0)
    full = apply_brooch_pin_channel(full, 0.0, 0.0, length=46.0, width=8.0, depth=2.6)
    full = apply_magnet_pocket(full, -15.0, -8.0, dia=8.2, depth=2.2)
    full = apply_magnet_pocket(full, 15.0, -8.0, dia=8.2, depth=2.2)
    full = apply_magnet_pocket(full, 0.0, 16.0, dia=8.2, depth=2.2)
    return _symmetrize_x(full)


def _c014_curved_forearm_cuff_clamp() -> mf.Manifold:
    outer = _subdiv_poly(np.array([[-42.0, -22.0], [42.0, -22.0], [48.0, -8.0], [48.0, 8.0], [42.0, 22.0], [-42.0, 22.0], [-48.0, 8.0], [-48.0, -8.0]]), 2.4)
    plate = _bev_poly(outer, z_thick=7.2, bevel=1.6, name="hosh_cuff")
    # Heavy raised riot-bar locking spine + 4 louvered coolant vents + 4 corner hex bolts
    spine = _cbox(64.0, 10.0, 3.2, bevel=0.8, cx=0.0, cy=0.0, z0=6.2)
    vents = mirror_x_union(union_all([_cbox(18.0, 3.2, 2.4, bevel=0.4, cx=16.0, cy=float(vy), z0=5.8) for vy in (-13.0, 13.0)]))
    bolts = mirror_x_union(_hex_bolt(36.0, 13.0, 2.6, 4.5, 8.2) + _hex_bolt(36.0, -13.0, 2.6, 4.5, 8.2))
    flat = clip_flat_back_mm((plate - vents) + spine + bolts)
    brs = [_clean_bridge(-30.0, 0.0, 14.0, 3.0, 11.0, "y"), _clean_bridge(30.0, 0.0, 14.0, 3.0, 11.0, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def _c014_tactical_boot_clip() -> mf.Manifold:
    body = _cbox(38.0, 28.0, 6.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    slot = _bev_slot(22.0, 6.2, 0.0, 7.2, flare=0.8, cx=0.0, cy=-6.5)
    bay = _cbox(26.0, 8.0, 1.8, bevel=0.4, cx=0.0, cy=6.5, z0=5.6)
    bolts = _hex_bolt(-14.0, 6.5, 2.1, 4.0, 7.4) + _hex_bolt(14.0, 6.5, 2.1, 4.0, 7.4)
    return _ground(clip_flat_back((body - slot - bay) + bolts, 0.0), True)


def _c014_lgd_chest_plate_badge() -> mf.Manifold:
    # Heavy sculpted LGD armored chest insignia plaque (86 x 68 x 10.2 mm) with C^2 riot-chevron rails & domed bolts!
    outer = np.array([[-34.0, -30.0], [34.0, -30.0], [43.0, -10.0], [43.0, 14.0], [28.0, 34.0], [-28.0, 34.0], [-43.0, 14.0], [-43.0, -10.0]], dtype=np.float64)
    base = _bev_poly(outer, z_thick=7.4, bevel=1.8, name="hosh_chest_b")
    cL = [(-32.0, -14.0), (-16.0, -4.0), (0.0, 10.0)]
    cR = [(-32.0, -6.0), (-16.0, 4.0), (0.0, 18.0)]
    chev = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(cL), mirror_loop_L_to_R(cR), prof_concave_fluted_band(z_foot=5.4, z_rim_in=9.6, z_rim_out=9.8, z_floor=7.6), n_s=64, n_u=20, z_base=2.5))
    star = make_radial_star_mm(0.0, -6.0, 3, 16.0, 16.0, 7.2, z_base=4.0, z_skirt=7.2, z_valley=8.6, z_apex=11.0, phase_deg=90.0)
    rivs = mirror_x_union(make_domed_bead_mm(32.0, 16.0, 3.0, 3.0, z_base=4.5, z_foot=7.4, z_peak=9.4, n_ang=22, n_rad=7) + make_domed_bead_mm(28.0, -20.0, 3.0, 3.0, z_base=4.5, z_foot=7.4, z_peak=9.4, n_ang=22, n_rad=7))
    full = clip_flat_back(base + chev + star + rivs, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(-20.0, 0.0, 8.2), (20.0, 0.0, 8.2)])
    return _ground(full, True)


def _c014_breacher_belt_plate() -> mf.Manifold:
    body = _cbox(56.0, 36.0, 6.8, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    bay = _cbox(38.0, 20.0, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=5.4)
    studs = union_all([make_domed_bead_mm(sx, 0.0, 4.2, 4.2, z_base=3.0, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7) for sx in (-12.0, 0.0, 12.0)])
    m = clip_flat_back((body - bay) + studs, 0.0)
    m = apply_magnet_pocket(m, -14.0, 0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, 14.0, 0.0, dia=8.2, depth=2.0)
    return _ground(m, True)


def build_c014_spec() -> dict:
    return {
        "code": "C014", "slug": "Hoshiguma", "name": "Hoshiguma (LGD / The Breacher)",
        "palette": ["#C9343C", "#2A303B"],
        "plate_groups": [("main", "Oni Crimson Armor & Hannya Buckle", "#C9343C", 1), ("accent", "LGD Gunmetal Badges & Buckles", "#2A303B", 2)],
        "flagged": [
            {"name": "Single Oni Forehead Horn", "print_qty": 1, "reason": "Organic curved grooved crimson Oni horn anchored to forehead/wig — flagged for manual sculpt / lightweight EVA craft (0 Tripo).", "crop_frac": (0.28, 0.02, 0.72, 0.28)},
        ],
        "parts": [
            {"id": "H01", "slug": "Curved_LGD_Shoulder_Armor_Guard", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Shoulder Riot Pauldron", "mount": "3 pre-slotted 14mm underside shoulder strap bridges", "plate_group": "main", "builder": _c014_lgd_shoulder_armor_guard},
            {"id": "H02", "slug": "Oni_Triangle_Shield_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Heavy Waist Belt Centerpiece", "mount": "Rear 46mm belt bar channel + triple Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c014_oni_triangle_belt_buckle},
            {"id": "H03", "slug": "Curved_Industrial_Forearm_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Forearms / Heavy Cuffs", "mount": "2 pre-slotted 14mm underside elastic cuff bridges", "plate_group": "accent", "builder": _c014_curved_forearm_cuff_clamp},
            {"id": "H04", "slug": "LGD_Tactical_Chest_Plate_Badge", "qty": 1, "hero": True, "symmetric": True, "zone": "Upper Chest Armor Plaque", "mount": "Rear 34mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "main", "builder": _c014_lgd_chest_plate_badge},
            {"id": "P01", "slug": "LGD_Hex_Police_Badge", "qty": 1, "symmetric": True, "zone": "Jacket Chest / Lapel", "mount": "Rear brooch pin channel + Ø8x2mm magnet pocket", "plate_group": "accent", "builder": lambda: make_chamfered_faction_badge(48.0, 52.0, shape="hex", z_thick=5.8, emblem_style="chevron", mount="brooch_magnet")},
            {"id": "P02", "slug": "LGD_Harness_Cobra_Buckle", "qty": 2, "symmetric": True, "zone": "Chest & Waist Straps", "mount": "Twin beveled 25mm webbing strap slots", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "cobra", z_thick=8.6, part="frame_onepiece")},
            {"id": "P03", "slug": "Heavy_Tactical_Boot_Clips", "qty": 4, "symmetric": True, "zone": "Combat Boot Straps", "mount": "Beveled 22mm boot strap pass-through slot", "plate_group": "main", "builder": _c014_tactical_boot_clip},
            {"id": "P04", "slug": "Breacher_Studded_Belt_Plates", "qty": 4, "symmetric": True, "zone": "Studded Waist Belt Trim", "mount": "Twin rear Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c014_breacher_belt_plate},
        ],
    }


# ===========================================================================
# C015 — Perlica & Yvonne (Arknights: Endfield)
# ===========================================================================
def _c015_endfield_visor_headset_rim() -> mf.Manifold:
    # Curved Endfield tactical visor/headset brow-comms rim (158 x 48 mm)
    base_visor = make_curved_respirator_or_visor("cyber_visor", arc_w_mm=158.0, h_mm=48.0, r_horiz=80.0, r_vert=130.0, with_rig=True)
    # Add bespoke twin chamfered Endfield comm-antenna crest fins crowning the brow arch!
    bb = base_visor.bounding_box()
    z_top = bb[5]
    crest = make_beveled_diamond_bezel_mm(0.0, 14.0, 11.0, 7.2, 7.6, 5.0, 4.0, 2.8, z_base=z_top - 5.5, z_skirt=z_top - 2.4, z_ridge=z_top + 1.2, z_groove=z_top - 1.2)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.0, 2.7, z_base=z_top - 3.5, z_girdle=z_top - 0.3, z_apex=z_top + 2.0)
    return _ground(base_visor + crest + gem, True)


def _c015_endfield_triangular_hairclip() -> mf.Manifold:
    # Sleek Endfield geometric interlocking twin-triangle sci-fi hairclip (66 x 38 x 8.0 mm) with C^2 hazard-wing ribs
    t_out = np.array([[0.0, 18.0], [-32.0, -16.0], [32.0, -16.0]], dtype=np.float64)
    outer_frame = _ring_frame_poly(t_out, 5.4, 0.0, 2.4, 6.6, "ef_tri_o")
    # Inner inverted hazard triangle + solid center backing bar for hair-clip mount
    t_in = np.array([[0.0, -14.0], [18.0, 4.0], [-18.0, 4.0]], dtype=np.float64)
    inner_plq = _bev_poly(t_in, z_thick=5.8, bevel=1.1, name="ef_tri_in")
    # Mirrored C^2 beveled outer hazard-wing chevron ribbons tracing triangle flanks + domed status crystal & corner studs!
    hL = [(2.5, 16.5), (16.0, 2.0), (29.5, -13.0)]
    hR = [(5.5, 12.5), (19.0, -2.0), (32.5, -16.0)]
    wings = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(hL, hR, prof_concave_fluted_band(z_foot=3.2, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4), n_s=48, n_u=18, z_base=1.5, name="ef_tri_w")))
    dom = make_domed_bead_mm(0.0, -2.0, 4.6, 4.6, z_base=2.5, z_foot=5.4, z_peak=8.2, n_ang=28, n_rad=10)
    studs = (
        make_domed_bead_mm(0.0, 12.5, 2.2, 2.2, z_base=3.6, z_foot=6.4, z_peak=7.8, n_ang=22, n_rad=7)
        + mirror_x_union(make_domed_bead_mm(22.5, -12.8, 2.2, 2.2, z_base=3.6, z_foot=6.4, z_peak=7.8, n_ang=22, n_rad=7))
    )
    full = clip_flat_back(outer_frame + inner_plq + wings + dom + studs, 0.0)
    full = _hair_clip_tunnel(full, 0.0, -4.0, wide=False)
    return _symmetrize_x(full)


def _c015_industrial_waist_buckle() -> mf.Manifold:
    # Heavy Endfield chamfered industrial waist buckle (84 x 56 x 10.6 mm) with C^2 fluted armor rails & domed rivets!
    outer = np.array([
        [-34.0, -27.0], [34.0, -27.0], [42.0, -16.0], [42.0, 16.0],
        [34.0, 27.0], [-34.0, 27.0], [-42.0, 16.0], [-42.0, -16.0],
    ], dtype=np.float64)
    body = _bev_poly(outer, z_thick=8.8, bevel=1.8, name="ef_wbuck")
    bay = _cbox(42.0, 30.0, 2.6, bevel=0.55, cx=0.0, cy=0.0, z0=6.8)
    # Sculpted C^2 concave-fluted upper & lower industrial bumper rails
    rL = [(-26.0, 18.0), (-12.0, 20.0), (0.0, 21.0)]
    rR = [(-26.0, 24.5), (-12.0, 25.5), (0.0, 26.0)]
    rail_t = clip_flat_back_mm(build_sculpted_ribbon_mm(mirror_loop_L_to_R(rL), mirror_loop_L_to_R(rR), prof_concave_fluted_band(z_foot=6.8, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.6), n_s=60, n_u=20, z_base=4.0, name="ef_rail"))
    rails = rail_t + rail_t.mirror([0.0, 1.0, 0.0])
    # Raised industrial hazard-chevron release lever plate inside bay (X-symmetric chevron slots!)
    lever = _cbox(34.0, 14.0, 3.4, bevel=0.7, cx=0.0, cy=0.0, z0=6.4)
    cuts = mirror_x_union(union_all([
        _cbox(2.6, 16.0, 2.0, bevel=0.35, cx=0.0, cy=0.0, z0=8.6).rotate([0, 0, -28.0]).translate([gx, 0.0, 0.0])
        for gx in (5.0, 12.5)
    ]))
    sl_L = _bev_slot(7.2, 34.0, 0.0, 9.5, flare=0.85, cx=-31.0, cy=0.0)
    sl_R = _bev_slot(7.2, 34.0, 0.0, 9.5, flare=0.85, cx=31.0, cy=0.0)
    rivs = mirror_x_union(
        make_domed_bead_mm(20.0, 20.5, 2.8, 2.8, z_base=6.5, z_foot=9.2, z_peak=11.0, n_ang=24, n_rad=8)
        + make_domed_bead_mm(20.0, -20.5, 2.8, 2.8, z_base=6.5, z_foot=9.2, z_peak=11.0, n_ang=24, n_rad=8)
    )
    full = clip_flat_back((body - bay - sl_L - sl_R) + rails + (lever - cuts) + rivs, 0.0)
    return _symmetrize_x(full)


def _c015_collar_lock() -> mf.Manifold:
    body = _cbox(40.0, 24.0, 5.8, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    rib1 = _cbox(28.0, 3.4, 1.8, bevel=0.4, cx=0.0, cy=5.0, z0=4.8)
    rib2 = _cbox(28.0, 3.4, 1.8, bevel=0.4, cx=0.0, cy=-5.0, z0=4.8)
    bolt = _hex_bolt(0.0, 0.0, 2.6, 3.5, 6.6)
    m = clip_flat_back(body + rib1 + rib2 + bolt, 0.0)
    m = apply_click_in_clip_slot(m, 0.0, 2.0, tang_w=6.4, tang_h=2.2, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    m = apply_magnet_pocket(m, 0.0, -5.0, dia=6.2, depth=1.9)
    return _ground(m, True)


def _c015_endfield_shoulder_crest() -> mf.Manifold:
    # Endfield ASYMMETRICAL L-cantilevered industrial-plate shoulder clamp (136 x 64 mm L-bracket) with recessed hex vents & tactical strap bar!
    # Bold asymmetrical L-profile: heavy outboard vertical-fin armor housing (-68..-4, Y=-24..+40) stepping down to narrow inboard strap-bar clamp (-4..+68, Y=-18..+12)!
    outer_pts = np.array([
        [-68.0, -14.0], [-56.0, -24.0], [10.0, -24.0], [18.0, -16.0],
        [62.0, -16.0], [68.0, -8.0], [68.0, 6.0], [60.0, 14.0],
        [36.0, 14.0], [28.0, 10.0], [10.0, 10.0], [-2.0, 22.0],
        [-12.0, 40.0], [-54.0, 40.0], [-68.0, 24.0],
    ], dtype=np.float64)
    plate = _bd_beveled_poly(outer_pts, z_thick=6.6, bevel=1.5, name="ef15_clamp_b")
    # Heavy upper outboard armored louver housing (-60..-6, Y=-18..+34)
    housing = _bd_beveled_poly(np.array([
        [-60.0, -16.0], [-2.0, -16.0], [4.0, -6.0], [-4.0, 16.0],
        [-14.0, 34.0], [-50.0, 34.0], [-60.0, 20.0],
    ], dtype=np.float64), z_thick=9.2, bevel=1.6, z_base=1.5, name="ef15_hous")
    # 3 OPEN-TOP recessed hexagonal industrial cooling vents cleanly cutting through the housing roof (z_base=7.2..13.0 -> ZERO internal cavities!)
    hex_vents = union_all([
        _bev_poly(_reg_poly(6, 6.4, 6.4, phase_deg=30.0), z_thick=5.8, bevel=0.6, z_base=7.2, bot_bevel=0.0).translate([vx, vy, 0.0])
        for vx, vy in [(-46.0, 18.0), (-30.0, 18.0), (-38.0, 2.0)]
    ])
    # Asymmetrical oblique C^2 fluted Endfield hazard rail sweeping diagonally from outboard fin down onto the strap bar!
    hL = [(-56.0, -12.0), (-26.0, -11.0), (8.0, -9.0), (34.0, -9.0)]
    hR = [(-56.0, -5.0), (-26.0, -4.0), (8.0, -2.0), (34.0, -2.0)]
    haz_rail = clip_flat_back_mm(build_sculpted_ribbon_mm(hL, hR, prof_concave_fluted_band(z_foot=6.2, z_rim_in=10.8, z_rim_out=11.0, z_floor=8.8), n_s=64, n_u=22, z_base=3.0, name="ef15_haz"))
    # Upper C^2 fluted armored fin lip crowning the outboard L-fin!
    fL = [(-54.0, 27.0), (-32.0, 28.5), (-14.0, 27.0)]
    fR = [(-54.0, 33.5), (-32.0, 35.0), (-14.0, 33.5)]
    fin_rail = clip_flat_back_mm(build_sculpted_ribbon_mm(fL, fR, prof_concave_fluted_band(z_foot=6.6, z_rim_in=11.2, z_rim_out=11.4, z_floor=9.2), n_s=44, n_u=18, z_base=3.5, name="ef15_fin"))
    # Open beveled tactical webbing strap slot + offset cable-routing clamp boss on the cantilevered right bar!
    strap_slot = _bev_slot(7.6, 18.0, 0.0, 7.6, flare=0.85, cx=52.0, cy=-1.0)
    cable_boss = _cbox(18.0, 8.5, 4.6, bevel=0.9, cx=46.0, cy=10.5, z0=4.2) + make_domed_bead_mm(46.0, 10.5, 3.0, 3.0, z_base=6.0, z_foot=8.6, z_peak=10.4, n_ang=22, n_rad=7)
    rivs = union_all([
        make_domed_bead_mm(rx, ry, 2.8, 2.8, z_base=5.5, z_foot=8.8, z_peak=10.8, n_ang=22, n_rad=7)
        for rx, ry in [(-52.0, 28.0), (-14.0, 28.0), (-50.0, -14.0), (-14.0, -14.0), (24.0, 4.0)]
    ])
    flat = clip_flat_back_mm(((plate + housing) - hex_vents - strap_slot) + haz_rail + fin_rail + cable_boss + rivs)
    brs = [_clean_bridge(-36.0, 2.0, 12.0, 2.8, 10.5, "y"), _clean_bridge(24.0, -2.0, 12.0, 2.8, 10.5, "y")]
    return apply_mw99_dome_wrap(flat + union_all(brs), r_horiz=60.0, r_vert=210.0, bridges=None, max_edge_mm=2.0)


def _c015_comm_belt_pod() -> mf.Manifold:
    body = _cbox(54.0, 68.0, 11.0, bevel=1.6, cx=0.0, cy=0.0, z0=0.0)
    bay = _cbox(38.0, 44.0, 2.6, bevel=0.55, cx=0.0, cy=2.0, z0=9.0)
    grill = union_all([_cbox(32.0, 3.0, 2.0, bevel=0.4, cx=0.0, cy=float(gy), z0=8.8) for gy in (-12.0, -4.0, 4.0, 12.0)])
    dial = make_domed_bead_mm(0.0, 22.0, 6.2, 6.2, z_base=8.0, z_foot=10.4, z_peak=12.8, n_ang=24, n_rad=8)
    m = clip_flat_back((body - bay) + grill + dial, 0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 16.0, 8.2), (0.0, -16.0, 8.2)])
    return _ground(m, True)


def build_c015_spec() -> dict:
    return {
        "code": "C015", "slug": "Perlica_Yvonne", "name": "Perlica & Yvonne (Arknights: Endfield)",
        "palette": ["#E8C64A", "#2C313C"],
        "plate_groups": [("main", "Endfield Hazard Gold Clips & Badges", "#E8C64A", 1), ("accent", "Techwear Slate Visor & Buckles", "#2C313C", 2)],
        "parts": [
            {"id": "H01", "slug": "Curved_Endfield_Visor_Headset_Rim", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True, "zone": "Head / Brow Visor & Headset", "mount": "2 pre-slotted 14mm underside elastic strap bridges", "plate_group": "accent", "builder": _c015_endfield_visor_headset_rim},
            {"id": "H02", "slug": "Endfield_Triangular_Hairclips", "qty": 2, "hero": True, "symmetric": True, "zone": "Hair / Side Wig Clips", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c015_endfield_triangular_hairclip},
            {"id": "H03", "slug": "Industrial_Waist_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Techwear Waist Belt", "mount": "Twin beveled 34mm belt strap slots", "plate_group": "accent", "builder": _c015_industrial_waist_buckle},
            {"id": "H04", "slug": "Curved_Endfield_Shoulder_Crest", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": False, "zone": "Jacket Shoulder Industrial Clamp", "mount": "Beveled 18mm strap slot + 2 pre-slotted 12mm underside clamp bridges", "plate_group": "main", "builder": _c015_endfield_shoulder_crest},
            {"id": "P01", "slug": "Endfield_Hex_Lapel_Badges", "qty": 2, "symmetric": False, "zone": "Jacket Lapels", "mount": "Rear brooch pin channel + Ø8x2mm magnet pocket", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(42.0, 42.0, shape="hex", z_thick=5.4, emblem_style="bars", mount="brooch_magnet")},
            {"id": "P02", "slug": "Endfield_Lanyard_ID_Frame", "qty": 1, "symmetric": True, "zone": "Horizontal Staff ID (86x54mm)", "mount": "Top beveled 16.5mm lanyard strap slot", "plate_group": "accent", "builder": lambda: make_tactical_id_card_holder(54.0, 86.0, orientation="horizontal", bevel_style="hex_tech")},
            {"id": "P03", "slug": "Endfield_Collar_Locks", "qty": 2, "symmetric": True, "zone": "Tech Jacket Collar Tips", "mount": "Hidden rear collar clip slot + Ø6x2mm magnet pocket", "plate_group": "main", "builder": _c015_collar_lock},
            {"id": "P04", "slug": "Endfield_Comm_Belt_Pod", "qty": 1, "symmetric": True, "zone": "Waist Techwear Belt Module", "mount": "Rear 32mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c015_comm_belt_pod},
        ],
    }


# ===========================================================================
# C016 — Mizuki
# ===========================================================================
def _c016_jellyfish_bell_hairpin() -> mf.Manifold:
    # Scalloped bioluminescent jellyfish-bell filigree hairpin (74 x 92 x 9.8 mm)
    # Sculpted domed scalloped jellyfish umbrella bell + 5 radial keel ribs + 3 trailing C^2 tentacle ribbons!
    bell_pts = []
    # Upper smooth dome arc (0 .. pi) + 5-lobe scalloped lower bell margin!
    for a in np.linspace(0.0, math.pi, 36):
        bell_pts.append((35.0 * math.cos(a), 14.0 + 30.0 * math.sin(a)))
    for x in np.linspace(-35.0, 35.0, 41):
        u = (x + 35.0) / 70.0
        scallop = 4.2 * abs(math.sin(u * 5.0 * math.pi))
        bell_pts.append((x, 12.0 - scallop))
    bell_poly = _ccw(np.asarray(bell_pts, dtype=np.float64))
    bell = _bev_poly(bell_poly, z_thick=7.6, bevel=1.6, peak_add=1.2, name="miz_jbell")
    # 5 graceful radial jellyfish dome keel ribs converging at bell crown!
    ribs = []
    for k in range(-2, 3):
        x_end = k * 14.0
        rL = [(0.0, 40.0), (0.55 * x_end - 2.2, 26.0), (x_end - 2.4, 10.0)]
        rR = [(0.0, 40.0), (0.55 * x_end + 2.2, 26.0), (x_end + 2.4, 10.0)]
        ribs.append(clip_flat_back_mm(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(z_foot=5.2, z_peak_fn=9.4, sharpness=0.62), n_s=36, n_u=16, z_base=1.5, min_tip_w_mm=1.6)))
    # 3 flowing C^2 sculpted tentacle-ribbon drops descending gracefully below the bell!
    t_mid_L = [(-3.4, 12.0), (-4.0, -10.0), (-2.6, -28.0), (-1.4, -44.0)]
    t_mid_R = [(3.4, 12.0), (4.0, -10.0), (2.6, -28.0), (1.4, -44.0)]
    t_mid = clip_flat_back_mm(build_sculpted_ribbon_mm(t_mid_L, t_mid_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.58), n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6))
    t_sL = [(14.0, 12.0), (21.0, -6.0), (15.0, -24.0), (20.0, -38.0)]
    t_sR = [(19.5, 12.0), (26.0, -6.0), (19.5, -24.0), (23.0, -38.0)]
    t_sides = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(t_sL, t_sR, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.58), n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.6)))
    # Center faceted ocean crystal gem + pearl tips on tentacles!
    bez = make_beveled_diamond_bezel_mm(0.0, 26.0, 10.0, 12.0, 6.8, 8.4, 3.8, 4.8, z_base=3.0, z_skirt=6.6, z_ridge=10.2, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, 26.0, 3.7, 4.7, z_base=5.5, z_girdle=8.8, z_apex=11.6)
    pearls = (
        make_domed_bead_mm(0.0, -45.0, 3.4, 3.4, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=7)
        + mirror_x_union(make_domed_bead_mm(21.5, -39.0, 3.0, 3.0, z_base=0.0, z_foot=2.6, z_peak=5.8, n_ang=20, n_rad=7))
    )
    full = clip_flat_back(bell + union_all(ribs) + t_mid + t_sides + bez + gem + pearls, 0.0)
    full = _hair_clip_tunnel(full, 0.0, 22.0, wide=True)
    return _ground(full, True)


def _c016_umbrella_crest_collar_clasp() -> mf.Manifold:
    # Ornate scalloped coastal umbrella-crest collar brooch (70 x 56 x 8.6 mm)
    umb_pts = []
    for a in np.linspace(0.0, math.pi, 32):
        umb_pts.append((34.0 * math.cos(a), 4.0 + 24.0 * math.sin(a)))
    for x in np.linspace(-34.0, 34.0, 33):
        u = (x + 34.0) / 68.0
        umb_pts.append((x, 2.0 - 4.5 * abs(math.sin(u * 4.0 * math.pi))))
    canopy = _bev_poly(_ccw(np.asarray(umb_pts)), z_thick=7.0, bevel=1.5, peak_add=0.9, name="miz_umb")
    # Umbrella handle shaft & curved J-hook base + flanking mirrored sea-wave scrolls!
    handle = _bev_bar((0.0, 28.0), (0.0, -22.0), width=5.4, z_thick=7.4, bevel=0.95)
    wL = [(6.0, -6.0), (20.0, -16.0), (30.0, -10.0), (26.0, -2.0)]
    wR = [(4.0, -12.0), (19.0, -22.0), (34.0, -14.0), (30.0, -4.0)]
    waves = mirror_x_union(clip_flat_back_mm(build_sculpted_ribbon_mm(wL, wR, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.60), n_s=44, n_u=18, z_base=-0.4)))
    bez = make_beveled_diamond_bezel_mm(0.0, 12.0, 10.5, 11.5, 7.2, 8.0, 4.0, 4.6, z_base=2.5, z_skirt=5.6, z_ridge=9.2, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 12.0, 3.9, 4.5, z_base=5.0, z_girdle=7.8, z_apex=10.4)
    eye = make_jump_ring_eyelet(0.0, -26.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.65)
    full = clip_flat_back(canopy + handle + waves + bez + gem + eye, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 10.0), brooch_len=28.0, magnets_xy=[(-14.0, 10.0, 8.2), (14.0, 10.0, 8.2)])
    return _ground(full, True)


def _c016_diamond_waist_medallion() -> mf.Manifold:
    # Geometric faceted pelagic diamond waist medallion (72 x 86 x 11.4 mm) with sculpted C^2 fluted wave-crest borders & ocean pearls
    outer = np.array([[0.0, 42.0], [-35.0, 0.0], [0.0, -42.0], [35.0, 0.0]], dtype=np.float64)
    frame = _ring_frame_poly(outer, 7.2, 0.0, 2.6, 8.2, "miz_dia_f")
    back = _bev_poly(_offset_in(outer, 5.0), z_thick=4.6, bevel=0.5)
    # 4 continuous C^2 concave-fluted pelagic wave ribbons sweeping gracefully around all 4 diamond quadrants!
    qL = [(0.0, 39.5), (14.5, 25.5), (27.5, 11.5), (33.5, 0.0)]
    qR = [(0.0, 32.5), (10.5, 20.5), (21.5, 8.5), (26.5, 0.0)]
    q_tr = clip_flat_back_mm(build_sculpted_ribbon_mm(qL, qR, prof_concave_fluted_band(z_foot=5.0, z_rim_in=9.0, z_rim_out=9.4, z_floor=7.2), n_s=48, n_u=20, z_base=2.0, name="miz_wave_q"))
    wave_quads = mirror_x_union(q_tr + q_tr.mirror([0.0, 1.0, 0.0]))
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 26.0, 32.0, 32.0, 7.4, 8.4, z_base=2.5, z_skirt=4.8, z_valley=6.8, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 19.0, 10.6, 13.6, 6.2, 8.2, z_base=2.5, z_skirt=5.4, z_ridge=9.6, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.1, 8.0, z_base=4.8, z_girdle=8.2, z_apex=11.4)
    pearls = (
        union_all([make_domed_bead_mm(px, py, 3.3, 3.3, z_base=2.0, z_foot=7.4, z_peak=10.2, n_ang=28, n_rad=9) for px, py in [(0, 35.5), (0, -35.5), (29.0, 0), (-29.0, 0)]])
        + mirror_x_union(
            make_domed_bead_mm(15.5, 19.0, 2.5, 2.5, z_base=3.0, z_foot=7.6, z_peak=9.8, n_ang=22, n_rad=7)
            + make_domed_bead_mm(15.5, -19.0, 2.5, 2.5, z_base=3.0, z_foot=7.6, z_peak=9.8, n_ang=22, n_rad=7)
        )
    )
    full = clip_flat_back(frame + back + wave_quads + star + bez + gem + pearls, 0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, magnets_xy=[(0.0, 15.0, 8.2), (0.0, -15.0, 8.2)])
    return _symmetrize_x(full)


def _c016_pelagic_ribbon_finial() -> mf.Manifold:
    pts = np.array([[0.0, 18.0], [-10.0, 4.0], [-11.5, -10.0], [-6.5, -18.0], [0.0, -14.0], [6.5, -18.0], [11.5, -10.0], [10.0, 4.0]])
    body = _bev_poly(pts, z_thick=5.4, bevel=1.1, peak_add=0.5, name="miz_fin")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 7.2, z_base=2.5, z_girdle=5.4, z_apex=7.4)
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65)
    return _ground(clip_flat_back(body + gem + eye, 0.0), True)


def build_c016_spec() -> dict:
    return {
        "code": "C016", "slug": "Mizuki", "name": "Mizuki",
        "palette": ["#68C6E8", "#2B3252"],
        "plate_groups": [("main", "Jellyfish Cerulean Hairpin & Gems", "#68C6E8", 1), ("accent", "Abyssal Indigo Clasps & Studs", "#2B3252", 2)],
        "parts": [
            {"id": "H01", "slug": "Scalloped_Jellyfish_Hairpin", "qty": 1, "hero": True, "symmetric": True, "zone": "Hair / Side Wig Ornament", "mount": "Flush Z=0 MW_66 hair-clip pass-through tunnel", "plate_group": "main", "builder": _c016_jellyfish_bell_hairpin},
            {"id": "H02", "slug": "UmbrellaCrest_Collar_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Cape / Collar Clasp", "mount": "Rear 28mm brooch bay + twin Ø8x2mm magnets + drop eyelet", "plate_group": "main", "builder": _c016_umbrella_crest_collar_clasp},
            {"id": "H03", "slug": "Diamond_Waist_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Sash Centerpiece", "mount": "Rear 30mm brooch bay + twin Ø8x2mm magnet pockets", "plate_group": "accent", "builder": _c016_diamond_waist_medallion},
            {"id": "P01", "slug": "Pelagic_Ribbon_Finials", "qty": 4, "symmetric": True, "zone": "Cape & Sash Ribbon Ends", "mount": "Reinforced top jump-ring eyelet", "plate_group": "main", "builder": _c016_pelagic_ribbon_finial},
            {"id": "P02", "slug": "Scalloped_Cuff_Clasps", "qty": 2, "symmetric": True, "zone": "Sleeve Cuffs & Wrist Trim", "mount": "Twin flush Z=0 sew-in stitch tunnels", "plate_group": "accent", "builder": lambda: _make_cuff_clasp(42.0, 24.0, 5.4, "scalloped_wave")},
            {"id": "P03", "slug": "Bioluminescent_Micro_Studs", "qty": 8, "symmetric": True, "zone": "Vest & Cape Trim", "mount": "Flush Z=0 sew-in stitch tunnel", "plate_group": "main", "builder": lambda: _make_faceted_stud(16.0, 16.0, 4.8, "star_micro")},
        ],
    }


# ---------------------------------------------------------------------------
# 3. Complete Character Registry & CLI Entry Point
# ---------------------------------------------------------------------------
CHARACTER_SPEC_BUILDERS: dict[str, Any] = {
    "C001": build_c001_spec,
    "C002": build_c002_spec,
    "C003": build_c003_spec,
    "C004": build_c004_spec,
    "C005": build_c005_spec,
    "C006": build_c006_spec,
    "C007": build_c007_spec,
    "C008": build_c008_spec,
    "C009": build_c009_spec,
    "C010": build_c010_spec,
    "C011": build_c011_spec,
    "C012": build_c012_spec,
    "C013": build_c013_spec,
    "C014": build_c014_spec,
    "C015": build_c015_spec,
    "C016": build_c016_spec,
}


def pull_all_references() -> dict:
    proof_out = Path(tempfile.gettempdir()) / "mw104_arknights_refs_proof.png"
    res = pull_series_references(SERIES_CODE, build_ref_queries(), proof_out=proof_out, max_imgs_per_char=6)
    found = sum(1 for v in res.values() if v.get("status") == "FOUND")
    print(f"\n[REFS DONE] {found}/{len(res)} characters verified | proof: {proof_out}", flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description="MW_104 Arknights & Endfield Cosplay Accessories Builder (C001–C016)")
    ap.add_argument("--pull-refs", action="store_true", help="Download & verify canonical reference photos first")
    ap.add_argument("--only", type=str, default="", help="Comma-separated codes to build (e.g. C001,C006)")
    ap.add_argument("--no-blender", action="store_true", help="Skip Blender renders (fast geometry QA pass)")
    ap.add_argument("--skip-index", action="store_true", help="Do not rebuild MW_104 series MODEL_LISTING.md")
    args = ap.parse_args()

    if args.pull_refs:
        pull_all_references()
        if not args.only:
            return

    codes = [c.strip().upper() for c in args.only.split(",") if c.strip()] if args.only else sorted(CHARACTER_SPEC_BUILDERS.keys())
    t_start = time.time()
    summaries: list[dict] = []

    for code in codes:
        if code not in CHARACTER_SPEC_BUILDERS:
            raise KeyError(f"Unknown character code '{code}'. Valid: {sorted(CHARACTER_SPEC_BUILDERS)}")
        spec = CHARACTER_SPEC_BUILDERS[code]()
        man = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        summaries.append(man)

    series_root = get_series_root(SERIES_CODE)
    dist = audit_series_distinctness(series_root)
    print(
        f"\n[DISTINCTNESS] Scanned {dist['characters_scanned']} chars, {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | PASSED={dist['passed']}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"DUPLICATE HEROES DETECTED IN MW_104: {dist['duplicates']}")

    if not args.skip_index:
        idx_md = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX] Rebuilt {idx_md}", flush=True)

    print(f"\nALL {len(summaries)} MW_104 CHARACTERS BUILT & VERIFIED IN {time.time() - t_start:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
